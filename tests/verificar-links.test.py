#!/usr/bin/env python3
"""Harness do verificar-links.py. Monta a doc de cada caso numa pasta temporaria, em tempo de
execucao: fixture com link quebrado de proposito, versionada, faria a propria doc do kit reprovar.

Reprova: arquivo que nao existe, secao que nao existe, ancora de titulo repetido alem da conta.
Passa: arquivo e secao que existem (com acento, crase e numero), ancora de titulo repetido, link
externo, link dentro de bloco de codigo e de crase.
"""
import os
import subprocess
import sys
import tempfile

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "manutencao", "verificar-links.py")
ALVO = """# Alvo

## 5.1. Requisitos e instalação

## A pasta `spec/`, arquivo por arquivo

## Repetido

## Repetido
"""
CASOS = {
    "reprova-arquivo": "[x](nao-existe.md)\n",
    "reprova-secao": "[x](alvo.md#secao-que-nao-existe)\n",
    "reprova-repetido": "[x](alvo.md#repetido-2)\n",
    "reprova-propria": "# Titulo\n\n[x](#outro-titulo)\n",
    "passa-arquivo": "[x](alvo.md) e [y](sub/dentro.md)\n",
    "passa-secao": "[x](alvo.md#51-requisitos-e-instalação) e [y](alvo.md#a-pasta-spec-arquivo-por-arquivo)\n",
    "passa-repetido": "[x](alvo.md#repetido) e [y](alvo.md#repetido-1)\n",
    "passa-propria": "# Titulo\n\n[x](#titulo)\n",
    "passa-ignorados": "[x](https://exemplo.com/a.md) `[y](nao-existe.md)`\n\n```\n[z](nao-existe.md)\n```\n",
}

falhas = 0
with tempfile.TemporaryDirectory() as raiz:
    os.makedirs(os.path.join(raiz, "sub"))
    with open(os.path.join(raiz, "sub", "dentro.md"), "w", encoding="utf-8") as f:
        f.write("# Dentro\n")
    with open(os.path.join(raiz, "alvo.md"), "w", encoding="utf-8") as f:
        f.write(ALVO)
    for nome, texto in sorted(CASOS.items()):
        caso = os.path.join(raiz, nome + ".md")
        with open(caso, "w", encoding="utf-8") as f:
            f.write(texto)
        r = subprocess.run([sys.executable, SCRIPT, caso], stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, universal_newlines=True)
        esperado = 1 if nome.startswith("reprova-") else 0
        if r.returncode != esperado:
            falhas += 1
            print("FALHA  %s: saiu %d, esperado %d\n%s" % (nome, r.returncode, esperado, r.stdout))

if falhas:
    print("verificar-links: %d de %d casos falharam" % (falhas, len(CASOS)))
    sys.exit(1)
print("verificar-links: %d casos ok" % len(CASOS))
