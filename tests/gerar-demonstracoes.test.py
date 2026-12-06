#!/usr/bin/env python3
"""Harness dos argumentos do manutencao/gerar-demonstracoes.py: o --help e o argumento desconhecido não gravam.

A prova é por subprocesso numa cópia do kit com o site desatualizado (uma demonstração com saída antiga):
se o script gravasse, o docs/site/index.html da cópia mudaria. O controle vem antes: o --conferir da cópia
sai 1 (o site diverge) e o script sem argumento regrava, então "nada gravado" nos outros casos tem valor.
As demonstrações em si (que o site bate com as peças) são do tests/site.test.sh.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def foto(pasta):
    """{caminho relativo: bytes} de tudo na pasta, para provar que nada mudou."""
    saida = {}
    for d, _, fs in os.walk(pasta):
        for f in fs:
            with open(os.path.join(d, f), "rb") as g:
                saida[os.path.relpath(os.path.join(d, f), pasta)] = g.read()
    return saida


with tempfile.TemporaryDirectory() as tmp:
    kit = os.path.join(tmp, "kit")
    os.makedirs(os.path.join(kit, "manutencao"))
    os.makedirs(os.path.join(kit, "docs", "site"))
    shutil.copy(os.path.join(RAIZ, "manutencao", "gerar-demonstracoes.py"), os.path.join(kit, "manutencao"))
    shutil.copytree(os.path.join(RAIZ, "pecas"), os.path.join(kit, "pecas"), ignore=shutil.ignore_patterns("__pycache__"))
    site = os.path.join(kit, "docs", "site", "index.html")
    shutil.copy(os.path.join(RAIZ, "docs", "site", "index.html"), site)
    copia = os.path.join(kit, "manutencao", "gerar-demonstracoes.py")
    with open(site, encoding="utf-8") as f:
        pagina = f.read()
    velha, n = re.subn(r'(<pre data-demo="[^"]+"[^>]*>)(.*?)(</pre>)', r"\1saida antiga\3", pagina, count=1, flags=re.S)
    with open(site, "w", encoding="utf-8") as f:
        f.write(velha)
    antes = foto(kit)

    def na_copia(*args):
        return subprocess.run([sys.executable, copia, *args], capture_output=True, text=True, cwd=tmp)

    def intacto():
        return foto(kit) == antes

    controle = na_copia("--conferir")
    conferir("controle: o site da cópia está desatualizado e o --conferir sai 1 sem gravar",
             n == 1 and controle.returncode == 1 and intacto())

    ajuda = [na_copia(*a) for a in (("--help",), ("-h",), ("--conferir", "--help"), ("--help", "--zzz"))]
    conferir("help-nao-grava: --help e -h saem 0, imprimem o uso e não gravam nada",
             all(p.returncode == 0 and "Uso: python3 manutencao/gerar-demonstracoes.py" in p.stdout
                 and "--conferir" in p.stdout and "gravadas em" not in p.stdout and p.stderr == "" for p in ajuda)
             and intacto())

    recusas = [na_copia(*a) for a in (("--zzz",), ("zzz",), ("--conferir", "--zzz"), ("--verificar",))]
    conferir("argumento-desconhecido-sai-2: sai 2, diz o argumento e o uso, sem traceback e sem gravar",
             all(p.returncode == 2 and "argumento desconhecido" in p.stderr
                 and "Uso: python3 manutencao/gerar-demonstracoes.py" in p.stderr
                 and "Traceback" not in p.stderr and p.stdout == "" for p in recusas) and intacto())

    gravou = na_copia()
    conferir("as opções de hoje seguem: sem argumento regrava o site e o --conferir passa a sair 0",
             gravou.returncode == 0 and "demonstrações gravadas em" in gravou.stdout and foto(kit) != antes
             and na_copia("--conferir").returncode == 0)

print(f"gerar-demonstracoes: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
