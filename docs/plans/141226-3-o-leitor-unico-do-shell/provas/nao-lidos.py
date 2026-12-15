#!/usr/bin/env python3
"""Dos comandos das docs e do dia a dia que o leitor nao le, quantos o bash aceitaria? So `bash -n`: nada e executado.
Uso: nao-lidos.py <pasta do leitor_shell.py> <raiz do kit>"""
import os
import subprocess
import sys

HOOKS, RAIZ = sys.argv[1:3]
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.argv = ["x", "a", "b", RAIZ]
sys.dont_write_bytecode = True
sys.path.insert(0, HOOKS)
import leitor_shell as leitor  # noqa: E402

fonte = open(os.path.join(AQUI, "inofensivos.py"), encoding="utf-8").read().split("\nfor nome, lista in")[0]
g = {}
exec(compile(fonte, "inofensivos.py", "exec"), g)
nao, aceitos, todos = 0, [], g["das_docs"]() + g["DIA"]
for c in todos:
    try:
        leitor.linhas(c)
    except leitor.NaoLi as e:
        nao += 1
        if subprocess.run(["bash", "-n", "-c", c], capture_output=True).returncode == 0:
            aceitos.append((str(e), c))
print("comandos:", len(todos), "| nao lidos:", nao, "| desses, o bash aceita a sintaxe:", len(aceitos))
for e, c in aceitos:
    print("  ", e, "|", c[:160].replace("\n", "\\n"))
