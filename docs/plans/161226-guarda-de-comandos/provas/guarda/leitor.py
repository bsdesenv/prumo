"""O leitor de linha de shell das travas: diz que comandos o shell rodaria, e não que texto foi escrito.

Lê caractere a caractere, num passe só, sem regex que volte atrás: o tempo cresce com o tamanho do comando e nada mais.
O que ele não entende vira NaoLi, e quem chama barra: trava que libera o que não leu parece cobertura.

- eventos(texto): os comandos, na ordem em que o shell os vê, com o `sh -c`, o `eval` e os outros textos que viram
  comando já abertos. É o que as travas em Python usam.
- linhas(texto): uma linha por comando, para as regras que procuram texto. É o que `python3 leitor.py` imprime, com o
  comando na entrada padrão: sai 0, ou 3 com o motivo numa linha quando não leu.

Não expande variável, não segue arquivo (`bash x.sh`, `psql -f x.sql`) nem lê programa em outra linguagem (`python3 -c`).
"""

import os
import re
import shlex
import sys

NOME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
ATRIBUICAO = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(\[[^\]]*\])?\+?=")
REDIRECAO = re.compile(r"(\d+|\{[A-Za-z_]\w*\})?(<<<|<<-|<<|<>|<&|>&|>>|>\||<|>)|&>>|&>")
ESAC = re.compile(r"esac(?![^\s;|&)<>])")
FECHA_TESTE = re.compile(r"\]\](?![^\s;|&)<>])")
NUMERO = re.compile(r"x([0-9A-Fa-f]{1,2})|u([0-9A-Fa-f]{1,4})|U([0-9A-Fa-f]{1,8})|([0-7]{1,3})")
ANTES = {"if", "then", "elif", "else", "fi", "while", "until", "do", "done", "{", "}", "!", "time", "coproc"}
ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "a": "\a", "b": "\b", "e": "\x1b", "E": "\x1b", "f": "\f", "v": "\v",
           "\\": "\\", "'": "'", '"': '"', "?": "?"}
FUNDO = 40


class NaoLi(Exception):
    pass


class Comando:
    __slots__ = ("atribuicoes", "palavras", "entradas", "saidas", "textos", "cano", "dentro", "ha_cano")

    def __init__(self):
        self.atribuicoes = []       # VAR=valor antes do comando
        self.palavras = []          # o comando e os argumentos, com as aspas resolvidas e sem redireção
        self.entradas = []          # arquivos de "<"
        self.saidas = []            # (operador, arquivo) de ">", ">>", "&>" e afins
        self.textos = []            # corpo de heredoc e de here-string
        self.cano = None            # o comando que escreve na entrada deste
        self.dentro = []            # por palavra, os eventos de cada $(...), `...` e <(...) dela
        self.ha_cano = False        # há um | em volta: a entrada pode vir de quem está fora do grupo


class Leitor:
    def __init__(self, texto, fundo=0):
        if fundo > FUNDO:
            raise NaoLi("comando dentro de comando fundo demais")
        self.t, self.i, self.n, self.fundo = texto, 0, len(texto), fundo
        self.eventos = []           # ("(", None), (")", None) e ("cmd", Comando)
        self.pend = []              # heredocs que esperam a quebra de linha
        self.subst = []             # os eventos das substituições da palavra em leitura
        self.ha_cano = False
        self.abertos = []           # por bloco aberto (if, while, for, {), se ele está depois de um |: vale para o que há dentro
        self.nao_conta = set()      # posições de "((" que já se sabe que não são conta: sem isto, o aninhado relê 2^n vezes

    def ve(self, s):
        return self.t.startswith(s, self.i)

    def depois(self):
        return self.t[self.i + 1:self.i + 2]

    def brancos(self):
        while self.i < self.n:
            if self.t[self.i] in " \t":
                self.i += 1
            elif self.ve("\\\n"):
                self.i += 2
            else:
                return

    def comentario(self):
        j = self.t.find("\n", self.i)
        self.i = self.n if j < 0 else j

    def brancos_e_linhas(self):
        while True:
            self.brancos()
            if self.ve("\n"):
                self.i += 1
                self.corpos()
            elif self.ve("#"):
                self.comentario()
            else:
                return

    def simples_ate_fechar(self):
        j = self.t.find("'", self.i + 1)
        if j < 0:
            raise NaoLi("aspa simples sem fim")
        dentro = self.t[self.i + 1:j]
        self.i = j + 1
        return dentro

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

    # ---- palavra
    def palavra(self):
        """(texto, quanto do começo veio sem aspa). O texto já sai sem aspas nem escapes."""
        out, nu = [], None
        while self.i < self.n:
            c = self.t[self.i]
            if c == "\\" and self.ve("\\\n"):
                self.i += 2
                continue
            if c in "\\'\"" and nu is None:
                nu = sum(map(len, out))
            if c == "\\":
                out.append(self.depois() or "\\")
                self.i += 2
            elif c == "'":
                out.append(self.simples_ate_fechar())
            elif c == '"':
                out.append(self.aspas())
            elif c == "`":
                out.append(self.crase())
            elif c == "$":
                out.append(self.cifrao(False))
            elif c in "<>" and self.depois() == "(":
                self.i += 2
                out.append(c + "(" + self.aninhada() + ")")
            elif c == "(":
                ate = "".join(out)
                if not ate:
                    raise NaoLi("parêntese fora de lugar")
                if nu is None and ATRIBUICAO.fullmatch(ate):
                    out.append(self.vetor())
                elif nu is None and re.compile(r"\([ \t]*\)").match(self.t, self.i):
                    break                                   # nome (): definição de função, quem chama trata
                else:
                    out.append(self.grupo())
            elif c in " \t\n;|&)<>":
                break
            else:
                out.append(c)
                self.i += 1
        texto = "".join(out)
        return texto, (len(texto) if nu is None else nu)

    def vetor(self):
        self.i += 1
        itens = []
        while True:
            self.brancos_e_linhas()
            if self.i >= self.n:
                raise NaoLi("vetor sem fim")
            c = self.t[self.i]
            if c == ")":
                self.i += 1
                return "(" + " ".join(itens) + ")"
            if c in ";|&<>" and self.depois() != "(":
                raise NaoLi("separador dentro de vetor")
            itens.append(self.palavra()[0])

    def pedaco(self, c, dentro):
        """Anda sobre aspa, crase, cifrão e escape, que valem dentro de qualquer par; False se c é comum."""
        if c == "\\":
            self.i += 2
        elif c == "'" and not dentro:
            self.simples_ate_fechar()
        elif c == '"':
            self.aspas()
        elif c == "`":
            self.crase(dentro)
        elif c == "$":
            self.cifrao(dentro)
        else:
            return False
        return True

    def grupo(self):
        """Parênteses colados a uma palavra (padrão estendido do bash, qualificador do zsh)."""
        ini, fundo = self.i, 0
        while self.i < self.n and self.t[self.i] != "\n":
            c = self.t[self.i]
            if self.pedaco(c, False):
                continue
            fundo += (c == "(") - (c == ")")
            self.i += 1
            if not fundo:
                return self.t[ini:self.i]
        raise NaoLi("parêntese sem fim")

    def aspas(self):
        self.i += 1
        out = []
        while self.i < self.n:
            c = self.t[self.i]
            if c == '"':
                self.i += 1
                return "".join(out)
            if c == "\\":
                x = self.depois()
                if x != "\n":
                    out.append(x if x and x in '$`"\\' else "\\" + x)
                self.i += 2
            elif c == "`":
                out.append(self.crase(True))
            elif c == "$":
                out.append(self.cifrao(True))
            else:
                out.append(c)
                self.i += 1
        raise NaoLi("aspa dupla sem fim")

    def crase(self, dentro=False):
        """`...`; dentro: entre aspas duplas, onde o bash desfaz também o \\"."""
        self.i += 1
        out = []
        while self.i < self.n:
            c = self.t[self.i]
            if c == "`":
                self.i += 1
                return "$(" + self.filho("".join(out)) + ")"
            if c == "\\" and self.depois() in ("\\", "`", "$") + (('"',) if dentro else ()):
                out.append(self.depois())
                self.i += 2
            else:
                out.append(c)
                self.i += 1
        raise NaoLi("crase sem fim")

    def cifrao(self, dentro):
        """$x, ${x}, $(...), $((...)), $'...' e $"..."; dentro: entre aspas duplas."""
        x = self.depois()
        if x == "(":
            if self.ve("$((") and self.tenta_conta(3):
                return "$(())"
            self.i += 2
            return "$(" + self.aninhada() + ")"
        if x == "{":
            ini = self.i
            self.i += 2
            while self.i < self.n:
                if self.t[self.i] == "}":
                    self.i += 1
                    return self.t[ini:self.i]
                if not self.pedaco(self.t[self.i], dentro):
                    self.i += 1
            raise NaoLi("${ sem fim")
        if x == "'" and not dentro:
            return self.ansi()
        if x == '"' and not dentro:
            self.i += 1
            return self.aspas()
        m = NOME.match(self.t, self.i + 1)
        fim = m.end() if m else self.i + (2 if x and x in "0123456789@*#?-$!_" else 1)
        ini, self.i = self.i, fim
        return self.t[ini:fim]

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

    def ansi(self):
        self.i += 2
        out = []
        while self.i < self.n:
            c = self.t[self.i]
            if c == "'":
                self.i += 1
                return "".join(out)
            if c != "\\" or self.i + 1 >= self.n:
                out.append(c)
                self.i += 1
                continue
            m = NUMERO.match(self.t, self.i + 1)
            if m:
                n = int(m.group(4), 8) if m.group(4) else int(m.group(1) or m.group(2) or m.group(3), 16)
                out.append(chr(n) if 0 < n < 0x110000 else "")
                self.i = m.end()
            else:
                out.append(ESCAPES.get(self.depois(), "\\" + self.depois()))
                self.i += 2
        raise NaoLi("$' sem fim")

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
                anterior = self.um(anterior)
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
            self.aninhada()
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
        alvo = self.palavra()[0] if self.i < self.n else ""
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

    def corpos(self):
        """Os corpos de heredoc que começam nesta linha, na ordem em que foram pedidos."""
        pend, self.pend = self.pend, []
        for cmd, marca, tabs, literal in pend:
            corpo = []
            while self.i < self.n:
                j = self.t.find("\n", self.i)
                j = self.n if j < 0 else j
                linha = self.t[self.i:j]
                self.i = min(j + 1, self.n)
                if (linha.lstrip("\t") if tabs else linha) == marca:
                    break
                corpo.append(linha)
            texto = "\n".join(corpo)
            cmd.textos.append(texto if literal else self.expande(texto))

    def expande(self, corpo):
        """O corpo de heredoc sem aspa na marca: o $(...) e a crase dele rodam; as aspas são texto."""
        f, out = Leitor(corpo, self.fundo + 1), []
        while f.i < f.n:
            c = f.t[f.i]
            if c == "\\":
                x = f.depois()
                if x != "\n":
                    out.append(x if x and x in "$`\\" else "\\" + x)
                f.i += 2
            elif c == "`":
                out.append(f.crase())
            elif c == "$":
                out.append(f.cifrao(True))
            else:
                out.append(c)
                f.i += 1
        self.eventos += f.eventos
        return "".join(out)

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
            elif nu < len(p) or not self.reservada(p):
                self.brancos()
                if nu == len(p) and self.parenteses():      # nome () { ...
                    continue
                cmd.palavras.append(p)
                cmd.dentro.append(dentro)
                inicio = False
        cmd.ha_cano = self.no_cano()
        if cmd.palavras or cmd.entradas or cmd.textos or cmd.atribuicoes:
            self.eventos.append(("cmd", cmd))
        return cmd

    def no_cano(self):
        return self.ha_cano or bool(self.abertos and self.abertos[-1])

    def reservada(self, p):
        """True se p é palavra da linguagem, já consumido o que é dela: o comando vem depois."""
        if p in ("if", "while", "until", "for", "select", "{"):
            self.abertos.append(self.no_cano())
        elif p in ("fi", "done", "}") and self.abertos:
            self.abertos.pop()
        if p == "case":
            self.caso()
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
            if re.compile(r"-p(?=\s)").match(self.t, self.i):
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
        m = re.compile(r"\([ \t]*\)").match(self.t, self.i)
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

SHELLS = {"sh", "bash", "zsh", "dash", "ksh", "ash"}


def nome_de(palavra):
    return os.path.basename(palavra)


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


NOMEADOS = {"n": "\n", "t": "\t", "r": "\r", "a": "\a", "b": "\b", "f": "\f", "v": "\v", "e": "\x1b", "E": "\x1b",
            "\\": "\\", '"': '"', "'": "'"}


def escapes(texto, como_echo):
    """O texto com os escapes desfeitos: como_echo, os do echo -e e do %b (octal com 0 na frente, e o \\c corta); senão, os do
    formato do printf (octal de 1 a 3 dígitos)."""
    out, i = [], 0
    while i < len(texto):
        c = texto[i]
        if c != "\\" or i + 1 == len(texto):
            out.append(c)
            i += 1
            continue
        resto = texto[i + 1:]
        m = re.match(r"0([0-7]{0,3})" if como_echo else r"([0-7]{1,3})", resto)
        h = re.match(r"x([0-9a-fA-F]{1,2})|u([0-9a-fA-F]{1,4})|U([0-9a-fA-F]{1,8})", resto)
        if m:
            out.append(chr(int(m.group(1) or "0", 8) % 256))
            i += 1 + len(m.group())
        elif h:
            out.append(chr(min(int(next(g for g in h.groups() if g), 16), 0x10FFFF)))
            i += 1 + len(h.group())
        elif como_echo and resto[0] == "c":
            break
        else:
            out.append(NOMEADOS.get(resto[0], "\\" + resto[0]))
            i += 2
    return "".join(out)


def saida_do_printf(args):
    """O que o printf escreve, com o formato reaplicado enquanto sobram argumentos; None se o formato foge do simples."""
    if args[:1] == ["--"]:
        args = args[1:]
    if not args:
        return None
    if args[0].startswith("-v"):
        return ""                                           # vai para a variável, não para a saída
    formato, resto, out = args[0], args[1:], []
    pedaco = re.compile(r"%%|%([-+ #0]*[0-9]*(?:\.[0-9]*)?)([a-zA-Z])")
    while True:
        usou, fim = 0, 0
        for m in pedaco.finditer(formato):
            out.append(escapes(formato[fim:m.start()], False))
            fim = m.end()
            if m.group() == "%%":
                out.append("%")
                continue
            arg = resto[usou] if usou < len(resto) else ""
            usou += 1
            tipo = m.group(2)
            if tipo in "sb":
                out.append(("%" + m.group(1) + "s") % (escapes(arg, True) if tipo == "b" else arg))
            elif tipo == "c":
                out.append(arg[:1])
            elif tipo in "diu":
                out.append(("%" + m.group(1) + "d") % (int(arg) if re.fullmatch(r"-?[0-9]+", arg) else 0))
            else:
                return None
        out.append(escapes(formato[fim:], False))
        resto = resto[usou:]
        if not resto or not usou:
            return "".join(out)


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


def codigos(cmd):
    """Os textos que este comando entrega a um shell: sh -c, eval, source, trap, env -S, heredoc, here-string e cano. O shell
    que recebe o que só rodando se sabe (`sed ... | sh`) é NaoLi. O eval e o source do que um programa imprime passam: são o
    jeito de ligar o ambiente (`eval "$(ssh-agent)"`), e estão nos limites declarados."""
    ps = cmd.palavras
    for i, p in enumerate(ps):
        n = nome_de(p)
        if n in SHELLS and not (i and so_texto(ps)):
            texto, le_a_entrada, arquivo = opcoes_do_shell(ps, i)
            if texto is not None:
                return [texto]
            if arquivo is not None and ps[arquivo].startswith("<("):
                textos = escrito_dentro(cmd.dentro[arquivo][0])
                if textos is None:
                    raise NaoLi("o shell roda o que outro programa imprime")
                return textos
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
            return [" ".join(ps[k + 1:])] + (codigos(sub) if sub.palavras else [])
    return []


def eventos(texto, fundo=0):
    """("(", None), (")", None) e ("cmd", Comando), na ordem em que o shell os vê; o texto que vira comando já aberto."""
    if fundo > 8:
        raise NaoLi("texto que vira comando fundo demais")
    leitor = Leitor(texto)
    leitor.lista(None)
    out = []
    for tipo, cmd in leitor.eventos:
        out.append((tipo, cmd))
        if tipo == "cmd" and cmd.palavras:
            for t in codigos(cmd):
                out += [("(", None)] + eventos(t, fundo + 1) + [(")", None)]
    return out


def limpo(texto):
    """O mesmo comando escrito na forma simples: um cano por linha, aspas simples, sem continuação nem comentário. Serve à
    trava que já tem o seu exame sobre texto: ela o repete sobre esta forma."""
    cmds = [c for tipo, c in eventos(texto) if tipo == "cmd" and c.palavras]
    lidos_por_outro = {id(c.cano) for c in cmds if c.cano}
    out = []
    for c in cmds:
        if id(c) in lidos_por_outro:
            continue
        canos = []
        while c:
            canos.insert(0, c)
            c = c.cano
        corpos, partes = [], []
        for c in canos:
            p = c.atribuicoes + c.palavras
            fim = [x for t in c.textos for x in ("<<", "'FIM_DO_TEXTO'")]
            corpos += [t + "\nFIM_DO_TEXTO" for t in c.textos]
            partes.append(" ".join([shlex.quote(x) for x in p] + [x for op, a in c.saidas for x in (op, shlex.quote(a))] + fim))
        out.append("\n".join([" | ".join(partes)] + corpos))
    return "\n".join(out)


# ============================================================ uma linha por comando, para as regras que procuram texto

APAGA = {"rm", "rimraf", "del-cli", "shred"}
# Quem só recebe texto: o argumento e a entrada dele não são comando nem SQL. É a lista que se mantém: quem não está nela
# é tratado como quem pode executar o que recebe, então programa novo nasce conferido.
TEXTO = {"echo", "printf", "cat", "tee", "grep", "egrep", "fgrep", "rg", "ag", "ack", "git", "gh", "glab", "sed", "awk",
         "gawk", "jq", "yq", "head", "tail", "less", "more", "wc", "sort", "uniq", "cut", "tr", "diff", "ls", "stat",
         "file", "touch", "mkdir", "cp", "mv", "ln", "read", "test", "[", "export", "declare", "local", "readonly",
         "unset", "return", "exit", "cd", "pwd", "true", "false", ":", "which", "type", "man", "whereis", "basename",
         "dirname", "realpath", "readlink", "date", "sleep", "wait", "kill", "curl", "wget", "tar", "base64", "openssl"}
INTERPRETA = {"python", "node", "deno", "php", "ruby", "perl"}
# Quem tem um subcomando chamado rm (`npm rm x`; `docker rm -f` tem regra própria). Com exec, run ou -- no meio, o rm
# volta a ser o programa.
TEM_RM = {"npm", "pnpm", "yarn", "bun", "docker", "podman", "brew", "cargo", "svn", "hg", "pip"}
PASSA_ADIANTE = {"exec", "run", "dlx", "x", "--"}
ENVOLTORIOS = {"env", "sudo", "doas", "command", "exec", "nohup", "nice", "builtin", "stdbuf", "setsid", "ionice", "xargs",
               "timeout", "busybox"}
SQL = re.compile(r"(?i)\b(alter|drop|delete|truncate|rename)\b")


def so_texto(ps):
    return (nome_de(ps[0]) in TEXTO and not (nome_de(ps[0]) == "git" and "foreach" in ps)) or so_procura(ps)


def so_procura(ps):
    """Quem só diz onde o programa está: `command -v bash`, `type sh`, `which bash`."""
    n = nome_de(ps[0])
    return n in ("type", "which", "whereis", "hash") or (n == "command" and len(ps) > 1 and ps[1] in ("-v", "-V"))


def colada(p):
    """A palavra sem espaço nem separador dentro: na linha, espaço só separa palavra de palavra."""
    return re.sub(r"[\s;|&`]+", "_", p)


def instrucoes(texto):
    """As instruções de SQL do texto, cada uma numa linha: `ALTER TABLE x` e `DROP COLUMN y` em duas linhas viram uma."""
    texto = re.sub(r"--[^\n]*|/\*.*?\*/", " ", texto, flags=re.S)
    for parte in re.split(r"(?im);|^\s*(?:go|/)\s*$", texto):
        m = SQL.search(parte)
        if m:
            yield " ".join(parte[m.start():].split())


def do_comando(cmd, certo=True):
    """As linhas de um comando. certo=False: o texto pode nem ser shell, e só vale o apagador em posição de comando."""
    ps = cmd.palavras
    nome = nome_de(ps[0])
    out = [" ".join(map(colada, [nome] + ps[1:]))]
    if so_texto(ps):
        return out
    if any(nome_de(p) in SHELLS for p in ps):
        antes, c = [], cmd.cano
        while c:
            antes = [" ".join(map(colada, c.palavras))] + antes
            c = c.cano
        if antes:
            out.append(" | ".join(antes + out[:1]))         # curl ... | sh, escrito em quantas linhas for
    # O programa que apaga, em qualquer posição: o que vem antes dele é envoltório, conhecido ou não. As opções saem antes
    # dos operandos, como o rm as lê.
    for i, p in enumerate(ps):
        n = nome_de(p)
        if n not in APAGA or (i and nome in TEM_RM and not PASSA_ADIANTE & set(ps[1:i])):
            continue
        if not certo and any(nome_de(a) not in ENVOLTORIOS and not a.startswith("-") and "=" not in a for a in ps[:i]):
            continue
        resto = ps[i + 1:]
        fim = resto.index("--") if "--" in resto else len(resto)
        opcoes = [a for a in resto[:fim] if a.startswith("-") and len(a) > 1]
        operandos = [a for a in resto[:fim] if a not in opcoes] + resto[fim:]
        out.append(" ".join(map(colada, [n] + opcoes + operandos)))
    if nome in SHELLS:
        return out
    # O texto entregue a quem pode executá-lo (`ssh host "..."`, `su -c "..."`, psql): se for shell, vale o que estiver em
    # posição de comando; se for SQL, cada instrução.
    textos = [p for p in ps[1:] if len(p.split()) > 1] + cmd.textos + do_cano(cmd)
    for t in textos:
        try:
            out += [x for tipo, c in eventos(t) if tipo == "cmd" and c.palavras for x in do_comando(c, False)]
        except NaoLi:
            pass                                            # não é shell
        if re.sub(r"[0-9.]+$", "", nome) not in INTERPRETA:
            out += instrucoes(t)
    return out


def linhas(texto):
    return [x for tipo, cmd in eventos(texto) if tipo == "cmd" and cmd.palavras for x in do_comando(cmd)]


def main():
    texto = sys.stdin.buffer.read().decode("utf-8", "surrogateescape")
    try:
        saida = linhas(texto)
    except NaoLi as e:
        print(e)
        return 3
    sys.stdout.buffer.write("\n".join(saida).encode("utf-8", "surrogateescape"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
