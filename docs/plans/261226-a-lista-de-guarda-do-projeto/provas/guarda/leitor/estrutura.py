"""A estrutura do leitor de shell: que comandos o shell rodaria, e não que texto foi escrito.

Cano, listas (`;`, `&&`, `||`, `&`), subshell, `$(...)`, `<(...)`, if/while/for/case e o texto que vira comando (sh -c, eval,
source, trap, env -S, heredoc e cano para um shell). O que está dentro de uma palavra é do léxico (lexico.py).

- eventos(texto, programas): os comandos, na ordem em que o shell os vê, com o texto que vira comando já aberto.
- codigos(cmd, programas): os textos que um comando entrega a um shell.
- escrito_por(cmd): o que um comando escreve na saída, ou None quando só rodando se sabe.

Os nomes de programa (os shells, os que só recebem texto e os que só procuram o nome) não moram aqui: vêm em `programas`,
as chaves `shells`, `recebe_texto` e `so_procura` do dados/programas.json. O leitor só tem a gramática.

Não expande variável, não segue arquivo (`bash x.sh`) nem lê programa em outra linguagem (`python3 -c`). O que não entende
vira NaoLi, e quem chama barra: trava que libera o que não leu parece cobertura.
"""

import os
import re

from .lexico import ATRIBUICAO, FUNDO, VAZIOS, Lexico, NaoLi, escapes, saida_do_printf

REDIRECAO = re.compile(r"(\d+|\{[A-Za-z_]\w*\})?(<<<|<<-|<<|<>|<&|>&|>>|>\||<|>)|&>>|&>")
ESAC = re.compile(r"esac(?![^\s;|&)<>])")
FECHA_TESTE = re.compile(r"\]\](?![^\s;|&)<>])")
TEMPO_P = re.compile(r"-p(?=\s)")
ANTES = {"if", "then", "elif", "else", "fi", "while", "until", "do", "done", "{", "}", "!", "time", "coproc"}


class Comando:
    __slots__ = ("atribuicoes", "palavras", "entradas", "saidas", "textos", "cano", "dentro", "ha_cano", "grupo", "grava", "subst", "roteiro")

    def __init__(self):
        self.atribuicoes = []       # VAR=valor antes do comando
        self.palavras = []          # o comando e os argumentos, com as aspas resolvidas e sem redireção
        self.entradas = []          # arquivos de "<"
        self.saidas = []            # (operador, arquivo) de ">", ">>", "&>" e afins
        self.textos = []            # corpo de heredoc e de here-string
        self.cano = None            # o comando que escreve na entrada deste
        self.dentro = []            # por palavra, os eventos de cada $(...), `...` e <(...) dela
        self.ha_cano = False        # há um | em volta: a entrada pode vir de quem está fora do grupo
        self.roteiro = 0            # o índice do arquivo que o shell dele roda (`bash d.sh`); 0 quando não há
        self.grupo = []             # os que escrevem na entrada deste por um grupo: o (...) ou laço antes do |, ou em volta
        self.grava = []             # os arquivos em que o grupo dele grava: o > depois do ) ou do done
        self.subst = []             # os eventos das substituições fora dos argumentos: no VAR= sem programa, no < e no <<<


class Leitor(Lexico):
    def __init__(self, texto, fundo=0):
        super().__init__(texto, fundo)
        self.ha_cano = False
        self.abertos = []           # por bloco aberto (if, while, for, {): depois de um |?, onde começa e o que entra nele
        self.fechado = []           # os comandos do último (...) ou bloco fechado
        self.entra = []             # os que escrevem no | que se está lendo
        self.nao_conta = set()      # posições de "((" que já se sabe que não são conta: sem isto, o aninhado relê 2^n vezes

    @staticmethod
    def primeiro(eventos):
        """O nome do primeiro comando: fica no lugar do $(...), para a regra ver `bash -c $(curl)`."""
        for tipo, cmd in eventos:
            if tipo == "cmd" and cmd.palavras:
                return os.path.basename(cmd.palavras[0])
        return ""

    def filho(self, texto):
        f = Leitor(texto, self.fundo + 1)
        f.lista(None)
        self.eventos += [("(", None)] + f.eventos + [(")", None)]
        self.subst.append(f.eventos)
        return self.primeiro(f.eventos)

    def fecha(self, marca):
        self.fechado = [cmd for tipo, cmd in self.eventos[marca:] if tipo == "cmd"]

    def aninhada(self):
        """Comandos até o parêntese que fecha, no mesmo texto."""
        self.fundo += 1
        if self.fundo > FUNDO:
            raise NaoLi("comando dentro de comando fundo demais")
        antes, self.pend, quantos, fora = self.pend, [], len(self.eventos), self.subst
        self.eventos.append(("(", None))
        self.lista(")")
        self.eventos.append((")", None))
        self.pend, self.subst = antes, fora + [self.eventos[quantos + 1:-1]]
        self.fundo -= 1
        return self.primeiro(self.eventos[quantos:])

    def tenta_conta(self, abre):
        """((...)) e $((...)): True se era conta. Se não era, é um subshell colado em outro, e nada foi consumido."""
        marca, quantos, fundo, pend, subst = self.i, len(self.eventos), self.fundo, self.pend, self.subst
        if marca in self.nao_conta:
            return False
        self.i += abre
        dentro = 0
        try:
            while self.i < self.n:
                c = self.t[self.i]
                if c != "\\" and self.pedaco(c, False):
                    continue
                if c == ")" and not dentro:
                    if self.ve("))"):
                        self.i += 2
                        return True
                    break
                dentro += (c == "(") - (c == ")")
                self.i += 1
        except NaoLi:
            pass
        self.nao_conta.add(marca)
        self.i, self.fundo, self.pend, self.subst = marca, fundo, pend, subst
        del self.eventos[quantos:]
        return False

    # ---- comandos
    def lista(self, fim):
        """Lê comandos até o fim: None é o fim do texto, ")" é o parêntese, "case" é o ;; ou o esac."""
        anterior, fora = None, self.ha_cano                 # o cano vale para o comando depois do | e para o que há dentro dele
        while True:
            self.brancos_e_linhas()
            if self.i >= self.n:
                if fim:
                    raise NaoLi("faltou fechar o " + ("parêntese" if fim == ")" else "case"))
                self.corpos()
                return None
            c = self.t[self.i]
            if c == ")":
                if fim != ")":
                    raise NaoLi("parêntese que não abriu")
                self.i += 1
                return None
            if fim == "case" and (self.ve(";;") or self.ve(";&")):
                self.i += 3 if self.ve(";;&") else 2
                return ";;"
            if fim == "case" and ESAC.match(self.t, self.i):
                self.i += 4
                return "esac"
            if c == "|" and not self.ve("||"):
                self.i += 2 if self.ve("|&") else 1
                self.ha_cano = True
                self.brancos_e_linhas()                     # o comando depois do | pode vir na linha de baixo
                entrava = self.entra                        # sem palavra, o que está antes do | é um grupo
                self.entra = [anterior] if anterior and anterior.palavras else self.fechado
                anterior = self.um(anterior)
                self.entra = entrava
                self.ha_cano = fora
            elif c in ";&|":
                self.i += 1
                anterior = None
            else:
                anterior = self.um(None)

    def um(self, cano):
        if not self.ve("("):
            return self.simples(cano)
        if not (self.ve("((") and self.tenta_conta(2)):
            self.i += 1
            marca = len(self.eventos)
            self.aninhada()
            self.fecha(marca)
        return None

    def redirecao(self, cmd):
        m = REDIRECAO.match(self.t, self.i)
        if not m or (m.group(0) in ("<", ">") and self.t[m.end():m.end() + 1] == "("):
            return False
        op = m.group(2) or m.group(0)
        dele = m.group(1) in (None, "0")                    # 3<<X não é a entrada do comando
        self.i = m.end()
        self.brancos()
        ini = self.i
        antes = len(self.subst)
        alvo = self.palavra()[0] if self.i < self.n else ""
        if op in ("<", "<<<"):
            cmd.subst += self.subst[antes:]
        if self.i == ini:
            raise NaoLi("redireção sem destino")
        if op in ("<<", "<<-"):
            cru = self.t[ini:self.i]
            self.pend.append((cmd if dele else Comando(), alvo, op == "<<-", any(a in cru for a in "'\"\\")))
        elif op == "<<<":
            cmd.textos += [alvo] if dele else []
        elif op in ("<", "<>"):
            cmd.entradas.append(alvo)
        elif op not in ("<&", ">&") or not re.fullmatch(r"\d+|-", alvo):
            cmd.saidas.append((">" if op == ">&" else op, alvo))
        return True

    def simples(self, cano):
        cmd = Comando()
        cmd.cano = cano
        inicio = True                                       # ainda em posição de comando
        while True:
            self.brancos()
            if self.i >= self.n:
                break
            if self.ve("#"):
                self.comentario()
                break
            if self.redirecao(cmd):
                continue
            c = self.t[self.i]
            if c in "\n;|&)":
                break
            if c == "(":
                if inicio:
                    return self.um(cano)                    # `then (cmd)`, `! (cmd)`, `do ((i++))`
                raise NaoLi("parêntese fora de lugar")
            self.subst = []
            p, nu = self.palavra()
            dentro = self.subst
            if not inicio:
                cmd.palavras.append(p)
                cmd.dentro.append(dentro)
                continue
            m = ATRIBUICAO.match(p)
            if m and m.end() <= nu:
                cmd.atribuicoes.append(p)
                cmd.subst += dentro
            elif nu < len(p) or not self.reservada(p):
                self.brancos()
                if nu == len(p) and self.parenteses():      # nome () { ...
                    continue
                cmd.palavras.append(p)
                cmd.dentro.append(dentro)
                cmd.subst = []                              # o VAR= na frente de um programa não chega aos argumentos
                inicio = False
        cmd.ha_cano = self.no_cano()
        cmd.grupo = self.entra or (self.abertos[-1][2] if self.abertos else [])
        if not cmd.palavras:
            for dentro_dele in self.fechado:                # `{ ...; } > f`: o que eles escrevem vai para o arquivo
                dentro_dele.grava = dentro_dele.grava + [a for _, a in cmd.saidas]
        if cmd.palavras or cmd.entradas or cmd.textos or cmd.atribuicoes:
            self.eventos.append(("cmd", cmd))
        return cmd

    def no_cano(self):
        return self.ha_cano or bool(self.abertos and self.abertos[-1][0])

    def reservada(self, p):
        """True se p é palavra da linguagem, já consumido o que é dela: o comando vem depois."""
        if p in ("if", "while", "until", "for", "select", "{"):
            entra = self.entra or (self.abertos[-1][2] if self.abertos else [])
            self.abertos.append((self.no_cano(), len(self.eventos), entra))
        elif p in ("fi", "done", "}") and self.abertos:
            self.fecha(self.abertos.pop()[1])
        if p == "case":
            marca = len(self.eventos)
            self.caso()
            self.fecha(marca)
        elif p == "[[":
            self.teste()
        elif p in ("for", "select"):
            self.brancos()
            if self.ve("((") and self.tenta_conta(2):
                return True
            lidas = []
            while self.i < self.n and self.t[self.i] not in "\n;":
                if self.ve("#"):
                    self.comentario()
                    break
                antes = self.i
                lidas.append(self.palavra()[0])
                self.brancos()
                if self.i == antes:
                    raise NaoLi("for fora de forma")
            self.valores_do_for(lidas)
        elif p == "function":
            self.brancos()
            self.palavra()
            self.brancos()
            self.parenteses()
        elif p == "time":
            self.brancos()
            if TEMPO_P.match(self.t, self.i):
                self.i += 2
        elif p not in ANTES:
            return False
        return True

    def valores_do_for(self, lidas):
        """`for x in a b` guarda a e b em x: sai como o comando que atribui x="a b"."""
        if len(lidas) > 2 and lidas[1] == "in":
            cmd = Comando()
            cmd.atribuicoes.append("%s=%s" % (lidas[0], " ".join(lidas[2:])))
            self.eventos.append(("cmd", cmd))

    def parenteses(self):
        m = VAZIOS.match(self.t, self.i)
        if m:
            self.i = m.end()
            self.brancos_e_linhas()
        return bool(m)

    def teste(self):
        """[[ ... ]]: os operadores dele não separam comandos."""
        while self.i < self.n:
            self.brancos_e_linhas()
            if FECHA_TESTE.match(self.t, self.i):
                self.i += 2
                return
            while self.i < self.n and self.t[self.i] not in " \t\n":
                if not self.pedaco(self.t[self.i], False):
                    self.i += 1
        raise NaoLi("[[ sem fim")

    def caso(self):
        self.brancos_e_linhas()
        self.palavra()
        self.brancos_e_linhas()
        if self.palavra()[0] != "in":
            raise NaoLi("case sem in")
        while True:
            self.brancos_e_linhas()
            if ESAC.match(self.t, self.i):
                self.i += 4
                return
            if self.ve("("):
                self.i += 1
            while not self.ve(")"):
                self.brancos()
                antes = self.i
                if self.ve("|"):
                    self.i += 1
                elif not self.ve(")"):
                    self.palavra()
                    if self.i == antes:
                        raise NaoLi("case fora de forma")
            self.i += 1
            if self.lista("case") == "esac":
                return


# ============================================================ o texto que vira comando

def nome_de(palavra):
    return os.path.basename(palavra)


def so_procura(ps, programas):
    """Quem só diz onde o programa está: `command -v bash`, `type sh`, `which bash`."""
    n = nome_de(ps[0])
    return n in programas["so_procura"] or (n == "command" and len(ps) > 1 and ps[1] in ("-v", "-V"))


def so_texto(ps, programas):
    n = nome_de(ps[0])
    return (n in programas["recebe_texto"] and not (n == "git" and "foreach" in ps)) or so_procura(ps, programas)


def opcoes_do_shell(palavras, i):
    """(texto do -c ou None, lê comandos da entrada, índice do arquivo ou None) do shell em palavras[i]."""
    j, curtas = i + 1, ""
    while j < len(palavras):
        p = palavras[j]
        if p in ("--version", "--help"):
            return None, False, None
        if p in ("-", "--"):
            j += 1
            break
        if not p.startswith(("-", "+")):
            break
        if p in ("--rcfile", "--init-file") or re.fullmatch(r"[-+][A-Za-z]*[oO][A-Za-z]*", p):
            j += 1                                          # -o pipefail, -eo pipefail, -euo pipefail
        if not p.startswith("--"):
            curtas += p[1:] if p[0] == "-" else ""
        j += 1
    tem = j < len(palavras)
    if "c" in curtas:
        return (palavras[j] if tem else ""), False, None
    if "s" in curtas or not tem or palavras[j] in ("/dev/stdin", "/dev/fd/0"):
        return None, True, None
    return None, False, j                                   # bash arquivo.sh: a entrada é do programa, não do shell


def escrito_por(cmd):
    """Os textos que o comando escreve na saída, ou None quando só rodando se sabe."""
    if not cmd or not cmd.palavras:
        return None
    n = nome_de(cmd.palavras[0])
    if n == "echo":
        ps, i = cmd.palavras, 1
        while i < len(ps) and re.fullmatch(r"-[neE]+", ps[i]):
            i += 1
        texto = " ".join(ps[i:])
        return [texto] + ([escapes(texto, True)] if "\\" in texto else [])    # o echo do bash e o do sh diferem no -e
    if n == "printf":
        texto = saida_do_printf(cmd.palavras[1:])
        return None if texto is None else [texto]
    if n == "cat" and (cmd.textos or len(cmd.palavras) > 1 or cmd.entradas):
        return cmd.textos                                   # de arquivo: é o limite do arquivo, como em bash x.sh
    if n in ("cat", "tee"):
        return escrito_por(cmd.cano)
    return None


def escrito_dentro(eventos, parcial=False):
    """O mesmo para um $(...) ou <(...) inteiro. parcial: fica o que se sabe, e o programa desconhecido é pulado."""
    cmds = [c for tipo, c in eventos if tipo == "cmd" and c.palavras]
    lidos_por_outro = {id(c.cano) for c in cmds if c.cano}
    out = []
    for c in cmds:
        if id(c) not in lidos_por_outro:
            textos = escrito_por(c)
            if textos is None:
                if parcial:
                    continue
                return None
            out += textos
    return out


def do_cano(cmd):
    return (escrito_por(cmd.cano) or []) if cmd.cano else []


def codigos(cmd, programas):
    """Os textos que este comando entrega a um shell: sh -c, eval, source, trap, env -S, heredoc, here-string e cano. O shell
    que recebe o que só rodando se sabe (`sed ... | sh`) é NaoLi. O eval e o source do que um programa imprime passam: são o
    jeito de ligar o ambiente (`eval "$(ssh-agent)"`), e estão nos limites declarados."""
    ps = cmd.palavras
    for i, p in enumerate(ps):
        n = nome_de(p)
        if n in programas["shells"] and not (i and so_texto(ps, programas)):
            texto, le_a_entrada, arquivo = opcoes_do_shell(ps, i)
            if texto is not None:
                return [texto]
            if arquivo is not None and ps[arquivo].startswith("<("):
                textos = escrito_dentro(cmd.dentro[arquivo][0])
                if textos is None:
                    raise NaoLi("o shell roda o que outro programa imprime")
                return textos
            cmd.roteiro = arquivo or cmd.roteiro
            if le_a_entrada and any(e.startswith("<(") for e in cmd.entradas):
                raise NaoLi("o shell roda o que outro programa imprime")
            if not le_a_entrada or cmd.entradas or any(nome_de(a) in ("xargs", "parallel") for a in ps[:i]):
                return []
            if cmd.textos:
                return cmd.textos
            textos = escrito_por(cmd.cano) if cmd.cano else ([] if not cmd.ha_cano else None)
            if textos is None:
                raise NaoLi("o shell roda o que outro programa imprime")
            return textos
        if n == "eval" and i < 2:
            return [" ".join(ps[i + 1:])] + [x for d in cmd.dentro[i + 1:] for e in d for x in escrito_dentro(e, True)]
        if n in ("source", ".") and i < 2 and len(ps) > i + 1:
            if ps[i + 1] in ("/dev/stdin", "/dev/fd/0"):
                return cmd.textos + do_cano(cmd)
            return [x for e in cmd.dentro[i + 1] for x in escrito_dentro(e, True)]
        if n == "trap" and not i and len(ps) > 1:
            resto = ps[2:] if ps[1] == "--" else ps[1:]
            return resto[:1] if resto and not resto[0].startswith("-") else []
        if n == "env" and "-S" in ps[i + 1:i + 3]:
            k = ps.index("-S", i)
            sub = Comando()
            partes = ps[k + 1].split() if k + 1 < len(ps) else []
            sub.palavras = partes + ps[k + 2:]
            sub.dentro = [[] for _ in partes] + cmd.dentro[k + 2:]
            sub.entradas, sub.textos, sub.cano, sub.ha_cano = cmd.entradas, cmd.textos, cmd.cano, cmd.ha_cano
            return [" ".join(ps[k + 1:])] + (codigos(sub, programas) if sub.palavras else [])
    return []


def eventos(texto, programas, fundo=0):
    """("(", None), (")", None) e ("cmd", Comando), na ordem em que o shell os vê; o texto que vira comando já aberto."""
    if fundo > 8:
        raise NaoLi("texto que vira comando fundo demais")
    leitor = Leitor(texto)
    leitor.lista(None)
    out = []
    for tipo, cmd in leitor.eventos:
        out.append((tipo, cmd))
        if tipo == "cmd" and cmd.palavras:
            for t in codigos(cmd, programas):
                out += [("(", None)] + eventos(t, programas, fundo + 1) + [(")", None)]
    return out
