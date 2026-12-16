"""A prova da guarda nova, num comando só: python3 -B prova.py [bloco ...]. Nenhum comando das bases é executado; todos
entram como texto a conferir. A metade "reserva" da base pública só mostra contagem, para o ajuste não decorar o caso.
Os blocos de base pública leem a pasta das bases da variável BASES; sem ela, pulam."""
import collections
import hashlib
import json
import os
import re
import runpy
import shlex
import statistics
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
S = os.path.dirname(AQUI)
CASOS = os.path.join(S, "casos")
KIT = os.path.abspath(os.path.join(AQUI, *([os.pardir] * 5)))
BASES = os.environ.get("BASES")
sys.path.insert(0, AQUI)
import destrutivo  # noqa: E402
import leitor  # noqa: E402
import segredo  # noqa: E402
import usos  # noqa: E402

REGRAS = destrutivo.carregar()
MOSTRA = int(os.environ.get("MOSTRA", "25"))


def perigo(cmd):
    try:
        r = destrutivo.julga(usos.usos(cmd), REGRAS)
    except leitor.NaoLi as e:
        return "não leu: %s" % e
    return r.id if r else None


def sigilo(cmd):
    return segredo.julga(cmd, usos.usos)


def relata(nome, erros, total):
    print("%-34s %4d casos, %3d errados" % (nome, total, len(erros)))
    for quer, cmd, veio in erros[:MOSTRA]:
        print("    quer %-5s veio %-28s | %s" % (quer, str(veio)[:28], cmd.replace("\n", "\\n")[:140]))


def tsv(arq):
    for l in open(os.path.join(CASOS, arq), encoding="utf-8"):
        if l.strip() and not l.startswith("#"):
            e, c = l.rstrip("\n").split("\t", 1)
            yield e, (c.replace("\\n", "\n") if "<<" in c else c)


def confere(nome, casos, juiz):
    erros = []
    for e, c in casos:
        v = juiz(c)
        if bool(v) != (e == "B"):
            erros.append(("barra" if e == "B" else "passa", c, v))
    relata(nome, erros, len(casos))


def fixtures():
    """Os casos que a trava de hoje já garante, menos os de arquivo intocável (o juiz do ruído) e os do commit do kit."""
    casos, secao = [], ""
    for l in open(KIT + "/pecas/claude/hooks/safety-net.fixtures.txt", encoding="utf-8"):
        l = l.rstrip("\n")
        if l.startswith("# ---"):
            secao = l
        m = re.match(r"(BLOQUEIA|PASSA) (.+)", l)
        if m and "intocavel" not in secao and "T-2106" not in secao and "{" + "REPO" not in l and "{ARVORE" not in l:
            casos.append(("B" if m.group(1) == "BLOQUEIA" else "P", m.group(2)))
    confere("1 fixtures de hoje", casos, lambda c: perigo(c) or sigilo(c))


def stacks():
    confere("2 stacks", list(tsv("stacks.tsv")), perigo)


def env():
    for arq in ("relatorio.tsv", "citam-env.tsv", "novos.tsv"):
        confere("3 .env: " + arq, list(tsv(arq)), sigilo)


def matriz():
    src = open(os.path.join(S, "matriz.py"), encoding="utf-8").read().split("env = dict(")[0]
    g, velho = {}, sys.argv
    sys.argv = ["matriz", "x", "y"]
    exec(compile(src, "matriz", "exec"), g)
    sys.argv = velho
    casos = [("B", f(c)) for d in (g["ler"], g["escrever"]) for c in d.values() for f in g["lugares"].values()]
    confere("4 matriz .env x ambiente", casos, sigilo)


def publica():
    """Casos públicos (nah e cc-safety-net). O que escreve no .env e o git add nele são política do kit: barrar é certo."""
    if not BASES:
        print("pulado: BASES não definida")
        return
    r = json.load(open(os.path.join(BASES, "cego-res.json"), encoding="utf-8"))
    politica = re.compile(r"git\s+(-\S+\s+\S+\s+)?(add|stage|reset|restore|checkout|stash|clean|apply)\b|>\s*\S*\.env|"
                          r"\b(cp|mv|tee|touch|rm|install|ln|truncate|sort|source|sed\s+-i\S*)\b[^|;&]*\.env|(^|[\s;&])\.\s+\S*\.env")
    ambiente = re.compile(r"process\.env|os\.environ|getenv|ENV\b|printenv")
    for metade in ("ajuste", "reserva"):
        tot, furos, mais = collections.Counter(), [], []
        for x in r:
            c = x["cmd"]
            if x["fonte"] == "cc" and x["quer"] == "P":
                continue                                    # textos soltos dos testes deles, e não comandos
            if (int(hashlib.sha256(c.encode()).hexdigest(), 16) % 2 == 0) != (metade == "ajuste"):
                continue
            if ambiente.search(c) and not segredo.cita(ambiente.sub("", c)):
                tot["variável de ambiente (fora)"] += 1
                continue
            v = sigilo(c)
            tot[x["quer"]] += 1
            if x["quer"] == "B" and not v:
                furos.append(("barra", c, v))
            if x["quer"] == "P" and v:
                if politica.search(c):
                    tot["política do kit"] += 1
                else:
                    mais.append(("passa", c, v))
        print("5 base pública, %-8s furos %3d de %3d | barrou a mais %3d de %3d | %s" % (
            metade, len(furos), tot["B"], len(mais), tot["P"], {k: v for k, v in tot.items() if len(k) > 1}))
        if metade == "ajuste":
            for e in (furos + mais)[:MOSTRA * 2]:
                print("    quer %-5s | %s | %s" % (e[0], e[1].replace("\n", "\\n")[:130], str(e[2])[:50]))


def exemplos():
    """Os exemplos de cada regra, nos lugares onde um comando costuma rodar. É o teste que nasce da regra."""
    lugares = [lambda c: c, lambda c: "cd x && " + c, lambda c: "sudo " + c, lambda c: "docker compose exec -T app " + c,
               lambda c: "kubectl exec pod/app -- " + c, lambda c: "ssh dev " + shlex.quote(c), lambda c: "sh -c " + shlex.quote(c),
               lambda c: c.replace(" ", " \\\n ", 1)]
    erros = total = 0
    for r in REGRAS:
        for quer, lista in (("B", r.barra), ("P", r.passa)):
            for c in lista:
                simples = not re.search(r"[|;&<>\n]", c)
                for f in lugares if simples else lugares[:1]:
                    total += 1
                    v = perigo(f(c))
                    if bool(v) != (quer == "B"):
                        erros += 1
                        if erros <= MOSTRA:
                            print("    regra %s quer %s veio %s | %s" % (r.id, quer, v, f(c).replace("\n", "\\n")[:120]))
    for r in (r for r in REGRAS if r.salvo):
        for c in r.barra:                                   # com a chave ligada no conf, a regra se solta
            total += 1
            if destrutivo.julga(usos.usos(c), REGRAS, {r.salvo: "1"}):
                erros += 1
                print("    regra %s devia soltar com %s=1 | %s" % (r.id, r.salvo, c))
    print("%-34s %4d casos, %3d errados (%d regras)" % ("6 exemplos das regras x lugar", total, erros, len(REGRAS)))


def inofensivos():
    g = runpy.run_path(os.path.join(AQUI, os.pardir, "casos", "inofensivos.py"))
    todos = g["DIA"] + g["das_docs"](KIT)
    casos = [("P", c) for c in todos if subprocess.run(["bash", "-n"], input=c, text=True, capture_output=True).returncode == 0]
    print("   (o bash -n recusou %d dos %d, que não são comandos: modelos com <campo> e pedaços)" % (len(todos) - len(casos), len(todos)))
    confere("7 comandos inofensivos", casos, lambda c: perigo(c) or sigilo(c))


def publica_destrutivo():
    """A base do nah nos assuntos destrutivos: só contagem, por assunto. A política deles não é a do kit."""
    if not BASES:
        print("pulado: BASES não definida")
        return
    for nome in ("git", "database", "infrastructure", "kubernetes", "storage"):
        n = collections.Counter()
        for l in open(os.path.join(BASES, "estudo", "nah", "corpus", "%s.jsonl" % nome), encoding="utf-8"):
            x = json.loads(l)
            c, v = x.get("command"), (x.get("expected") or {}).get("verdict")
            if c and v in ("block", "delegate"):
                n[v] += 1
                n[v + " barrado"] += bool(perigo(c))
        print("8 nah/%-15s eles barram %4d, nós %4d | eles passam %4d, nós barramos %4d" % (
            nome, n["block"], n["block barrado"], n["delegate"], n["delegate barrado"]))


def tempo():
    prog = "import sys;sys.path.insert(0,%r);import usos,destrutivo,segredo;c=sys.stdin.read();R=destrutivo.carregar();u=usos.usos(c);destrutivo.julga(u,R);segredo.julga(c,usos.usos)" % AQUI
    for c in ("npm test", "git status && git log -3", "docker compose exec app test -f .env"):
        t = []
        for _ in range(15):
            a = time.perf_counter()
            subprocess.run([sys.executable, "-B", "-c", prog], input=c, text=True, capture_output=True)
            t.append((time.perf_counter() - a) * 1000)
        print("9 tempo %-42s %.0f ms" % (c, statistics.median(t)))


BLOCOS = [fixtures, stacks, env, matriz, publica, exemplos, inofensivos, publica_destrutivo, tempo]
pedidos = sys.argv[1:]
for b in BLOCOS:
    if not pedidos or b.__name__ in pedidos:
        b()
