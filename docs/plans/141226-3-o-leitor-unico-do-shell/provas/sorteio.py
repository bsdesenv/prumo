#!/usr/bin/env python3
"""Sorteia programas de shell e compara o bash com o leitor. O bash roda num ambiente sem binario real (PATH so com p1 a p4,
que gravam o argv, e cat, bash, sh), em diretorio vazio. Regra: todo argv que o bash executou tem de estar no que o leitor
viu, palavra por palavra; e o que o `bash -n` aceita o leitor tem de ler.
Uso: sorteio.py <pasta dos hooks> <quantos> [semente]"""
import concurrent.futures as cf
import os
import random
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, sys.argv[1])
sys.dont_write_bytecode = True
import leitor_shell as leitor  # noqa: E402

QUANTOS = int(sys.argv[2])
SEMENTE = int(sys.argv[3]) if len(sys.argv) > 3 else 1
SEGUROS = "abcXYZ019_./:,@%+-"
TUDO = SEGUROS + " ;|&#'\"$`\\()<>\n*?{}~!=[]é\t"
BASH = shutil.which("bash")


class G:
    def __init__(self, r):
        self.r, self.docs, self.subst = r, 0, 0

    def br(self):
        return self.r.choice([" ", " ", " ", "  ", "\t", " \\\n", " \\\n   "])

    def literal(self):
        n = self.r.choice([1, 2, 3, 5, 8])
        return "".join(self.r.choice(TUDO if self.r.random() < .5 else SEGUROS) for _ in range(n))

    def rende(self, t, prof=0):
        """Um jeito qualquer de escrever o texto t como uma palavra."""
        out = []
        while t:
            k = self.r.randint(1, len(t))
            p, t = t[:k], t[k:]
            modo = self.r.choice("rsdaeb")
            if modo == "r" and all(c in SEGUROS for c in p):
                out.append(p)
            elif modo == "s" and "'" not in p:
                out.append("'" + p + "'")
            elif modo == "a" and "é" not in p:
                out.append("$'" + p.replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n").replace("\t", "\\t") + "'")
            elif modo == "e" and "\n" not in p:
                out.append("".join(c if c.isalnum() and c != "é" else "\\" + c for c in p))
            else:
                x = p.replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$").replace("`", "\\`")
                out.append('"' + x + '"')
            if self.r.random() < .08:
                out.append("\\\n")
        return "".join(out) or "''"

    def palavra(self, d):
        # O bash 5.2 engole o ";" que vem depois de um heredoc dentro de $( ): ali o sorteio nao poe heredoc.
        self.subst += 1
        try:
            return self._palavra(d)
        finally:
            self.subst -= 1

    def _palavra(self, d):
        x = self.r.random()
        if d > 0 and x < .06:
            return '"' + self.r.choice(["", "x "]) + "$(" + self.lista(d - 1) + ')"'
        if d > 0 and x < .10:
            return "$(" + self.lista(d - 1) + ")"
        if d > 0 and x < .12:
            return "<(" + self.lista(d - 1) + ")"
        if d > 0 and x < .14:
            return "${Z:-" + self.r.choice(["", '"']) .replace('"', "") + "$(" + self.simples(0) + ")}"
        if x < .17:
            return self.r.choice(["$((1 + 2))", '"$((3 * (2 + 1)))"', "${Z:-a}", '"${Z:-b c}"', "$Z", '"$Z"', "${#Z}"])
        return self.rende(self.literal())

    def redir(self, d):
        return self.r.choice([">/dev/null", "2>/dev/null", "2>&1", "</dev/null", "> saida.txt", "&>/dev/null", ">>saida.txt",
                              ">| saida.txt", "2> /dev/null", "</dev/null 2>&1"])

    def simples(self, d):
        ps = []
        for _ in range(self.r.choice([0, 0, 0, 1, 1, 2])):
            ps.append(self.r.choice(["A", "B_1"]) + self.r.choice(["=", "=", "+="]) + (self.palavra(d) if self.r.random() < .8 else ""))
        if self.r.random() < .12:
            ps.append(self.redir(d))
        nome = self.r.choice(["p1", "p2", "p3", "p4"])
        if self.r.random() < .12:
            nome = self.r.choice(["\\" + nome, '"' + nome + '"', "'" + nome + "'", "p\"" + nome[1] + '"', "p\\\n" + nome[1]])
        ps.append(nome)
        for _ in range(self.r.choice([0, 1, 1, 2, 3])):
            ps.append(self.palavra(d))
            if self.r.random() < .08:
                ps.append(self.redir(d))
        return "".join(p + (self.br() if i < len(ps) - 1 else "") for i, p in enumerate(ps))

    def coment(self):
        return self.r.choice(["", "", "", " # fim d'agua", " # \"aspa", " # ) } ;; `", " # \\"])

    def sep(self):
        return self.r.choice(["; ", ";", "\n", "\n\n", " \n  ", self.coment() + "\n", " && ", " || ", "&&", " && \\\n  ", " &&\n",
                              " | ", " |\n  ", "|", " |& ", " & "])

    def lista(self, d):
        return self.sep().join(self.comando(d) for _ in range(self.r.choice([1, 1, 1, 2]))) if d else self.simples(0)

    def comando(self, d):
        if d <= 0 or self.r.random() < .35:
            return self.simples(d)
        L = lambda: self.lista(d - 1)                                        # noqa: E731
        f = self.r.choice([";", "\n", self.coment() + "\n", " ;"])
        k = self.r.choice([x for x in range(18) if not (self.subst and x in (10, 11, 12))])
        if k == 0:
            return "(" + self.r.choice(["", " ", "\n"]) + L() + self.r.choice(["", " ", "\n"]) + ")"
        if k == 1:
            return "{ " + L() + f + " }"
        if k == 2:
            return "if " + L() + f + " then " + L() + f + self.r.choice(["", " else " + L() + f]) + " fi"
        if k == 3:
            return "for i in " + self.r.choice(["1", "a 'b c'", "1 \\\n 2"]) + f + " do " + L() + f + " done"
        if k == 4:
            return "while " + L() + f + " do " + L() + f + " break; done"
        if k == 5:
            pad = self.r.choice(["x)", "(x)", "y|x)", "'x')", "*)", "x )", "[a-z])"])
            return "case x in" + self.r.choice([" ", "\n  "]) + pad + " " + L() + self.r.choice([";;", "\n;;", " ;;", "; ;;"]) + " esac"
        if k == 6:
            return "f() { " + L() + f + " }" + self.r.choice(["; f", "\nf"])
        if k == 7:
            return "! " + self.comando(d - 1)
        if k == 8:
            return "bash -c " + self.rende(L())
        if k == 9:
            return "eval " + self.rende(L())
        if k in (10, 11):
            self.docs += 1
            m = "FIM" + str(self.docs)
            cita = self.r.choice([m, "'" + m + "'", '"' + m + '"', "\\" + m])
            corpo = self.r.choice(["d'agua \"x\n", "a | b; c )\n", "$(" + self.simples(0) + ")\n", "`p1 dentro`\n", "x \\\ny\n", ""])
            alvo = self.r.choice(["cat", "p1", "cat | p2 z", "p3 a"])
            a, _, resto = alvo.partition(" ")
            return a + " <<" + cita + " " + resto + "\n" + corpo + m + "\n" + self.comando(d - 1)
        if k == 12:
            self.docs += 1
            m = "EOS" + str(self.docs)
            return "bash <<'" + m + "'\n" + L() + "\n" + m + "\n" + self.simples(0)
        if k == 13:
            return "[[ a == a && ( x < y || 'b c' =~ ^(a|b) ) ]]" + self.r.choice([" && ", "\n", "; "]) + self.simples(d - 1)
        if k == 14:
            return self.r.choice(["((1 + 2)) && ", "V=(a 'b c' \"d)\") ; ", "declare -a W=(x \\\n y) ; "]) + self.simples(d - 1)
        if k == 15:
            return "echo `" + self.r.choice(["p1 a", "p2 'b c'", "p3 \\\\x", "p4 \"$Z\""]) + "`"
        if k == 16:
            return "bash <<< " + self.rende(self.simples(0))
        return "while read -r l; do " + L() + f + " done < <(p1 x)"


STUB = '#!/bin/bash\nx=${0##*/}\nfor a; do x=$x$\'\\x1f\'$a; done\nprintf "%s\\1\\2" "$x" > "$ORACULO.$$"\n'


def um(i):
    g = G(random.Random(SEMENTE * 10_000_019 + i))
    texto = g.lista(g.r.choice([1, 2, 3]))
    d = tempfile.mkdtemp(prefix="sorteio-")
    log = os.path.join(d, "log")
    try:
        if subprocess.run([BASH, "-n", "-c", texto], capture_output=True, env={"PATH": ""}).returncode:
            return "invalido", texto, None
        run = os.path.join(d, "r")
        os.mkdir(run)
        try:
            subprocess.run([BASH, "-c", texto], cwd=run, capture_output=True, stdin=subprocess.DEVNULL, timeout=10,
                           env={"PATH": STUBS, "ORACULO": log, "HOME": run, "LC_ALL": "C.UTF-8"})
        except subprocess.TimeoutExpired:
            return "tempo", texto, None
        visto = "".join(open(os.path.join(d, f), "rb").read().decode("utf-8", "replace") for f in os.listdir(d) if f.startswith("log."))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    rodou = [tuple(x.split("\x1f")) for x in visto.split("\1\2") if x]
    try:
        lidos = [tuple(c.palavras) for t, c in leitor.eventos(texto) if t == "cmd" and c.palavras]
    except leitor.NaoLi as e:
        return "naoleu", texto, str(e)
    except RecursionError:
        return "naoleu", texto, "recursao"
    nomes = {}
    for a in lidos:
        nomes.setdefault(a[0], []).append(a[1:])
    for a in rodou:
        if not any(igual(a[1:], b) for b in nomes.get(a[0], ())):
            return "FURO", texto, (a, lidos)
    return "ok", texto, len(rodou)


def igual(a, b):
    """argv do bash contra o do leitor; o que o leitor nao expande ($Z, $(...), ${...}) casa com qualquer coisa."""
    if any("$" in x or "<(" in x or ">(" in x for x in b):
        fixos = [x for x in b if not ("$" in x or "<(" in x or ">(" in x)]
        it = iter(a)
        return all(x in it for x in fixos)
    return a == b


STUBS = tempfile.mkdtemp(prefix="sorteio-stubs-")
for n in ("p1", "p2", "p3", "p4"):
    cam = os.path.join(STUBS, n)
    open(cam, "w", encoding="utf-8").write(STUB)
    os.chmod(cam, 0o755)
for n in ("cat", "bash", "sh"):
    os.symlink(shutil.which(n), os.path.join(STUBS, n))
try:
    with cf.ProcessPoolExecutor(int(os.environ.get("PROCESSOS", "1"))) as ex:
        res = list(ex.map(um, range(QUANTOS), chunksize=50))
finally:
    shutil.rmtree(STUBS, ignore_errors=True)
conta = {}
for tipo, _, _ in res:
    conta[tipo] = conta.get(tipo, 0) + 1
print("semente", SEMENTE, conta, "| comandos que o bash executou:", sum(x for t, _, x in res if t == "ok"),
      "| tamanho medio:", sum(len(t) for _, t, _ in res) // len(res))
n = 0
for tipo, texto, extra in sorted((r for r in res if r[0] in ("FURO", "naoleu")), key=lambda r: len(r[1])):
    print("-----", tipo)
    print(texto)
    print("  =>", repr(extra)[:400])
    n += 1
    if n == 8:
        break
