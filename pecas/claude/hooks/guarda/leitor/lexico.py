"""O léxico do leitor de shell: o que há dentro de uma palavra.

Aspas simples e duplas, escapes, crase, `$x`, `${x}`, `$'..'`, a palavra colada a parênteses e o corpo de heredoc. Lê
caractere a caractere, num passe só, sem regex que volte atrás. O que não entende vira NaoLi.

A classe Lexico é a base de quem lê a estrutura (estrutura.py): ela chama, em quem herda, o `filho` (texto de uma crase), o
`aninhada` ($(...) e <(...)) e o `tenta_conta` (conta aritmética ou subshell colado), que só a estrutura sabe fazer.
"""

import re

NOME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
ATRIBUICAO = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(\[[^\]]*\])?\+?=")
NUMERO = re.compile(r"x([0-9A-Fa-f]{1,2})|u([0-9A-Fa-f]{1,4})|U([0-9A-Fa-f]{1,8})|([0-7]{1,3})")
VAZIOS = re.compile(r"\([ \t]*\)")
ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "a": "\a", "b": "\b", "e": "\x1b", "E": "\x1b", "f": "\f", "v": "\v",
           "\\": "\\", "'": "'", '"': '"', "?": "?"}
NOMEADOS = {"n": "\n", "t": "\t", "r": "\r", "a": "\a", "b": "\b", "f": "\f", "v": "\v", "e": "\x1b", "E": "\x1b",
            "\\": "\\", '"': '"', "'": "'"}
FORMATO = re.compile(r"%%|%([-+ #0]*[0-9]*(?:\.[0-9]*)?)([a-zA-Z])")
FUNDO = 40


class NaoLi(Exception):
    pass


class Lexico:
    def __init__(self, texto, fundo=0):
        if fundo > FUNDO:
            raise NaoLi("comando dentro de comando fundo demais")
        self.t, self.i, self.n, self.fundo = texto, 0, len(texto), fundo
        self.eventos = []           # ("(", None), (")", None) e ("cmd", Comando)
        self.pend = []              # heredocs que esperam a quebra de linha
        self.subst = []             # os eventos das substituições da palavra em leitura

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
                elif nu is None and VAZIOS.match(self.t, self.i):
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

    # ---- heredoc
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
        f, out = type(self)(corpo, self.fundo + 1), []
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


# ---- os escapes do echo e do printf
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
    while True:
        usou, fim = 0, 0
        for m in FORMATO.finditer(formato):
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
