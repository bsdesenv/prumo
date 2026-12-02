#!/usr/bin/env python3
"""Todo open() de texto do kit diz encoding="utf-8".

Sem o encoding, o Python usa o do locale. Num locale latin-1, o kit.json que o atualizar grava com
acento sai em latin-1, e o instalar, que lê em UTF-8, não o lê mais. O mesmo vale para os hooks e
o medidor, que rodam no projeto de quem instalou. A prova lê o código, não roda num locale latin-1:
a máquina de teste nem sempre tem um, e o Python 3.7+ força UTF-8 no locale C.

Fica de fora: os harnesses (montam os próprios arquivos ASCII) e o open() binário.
"""
import ast
import os
import subprocess
import sys

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FALHAS = []


def modo(chamada):
    if len(chamada.args) > 1:
        return chamada.args[1]
    return next((k.value for k in chamada.keywords if k.arg == "mode"), None)


def sem_encoding(caminho):
    with open(caminho, encoding="utf-8") as f:
        arvore = ast.parse(f.read(), caminho)
    achados = []
    for no in ast.walk(arvore):
        if not (isinstance(no, ast.Call) and isinstance(no.func, ast.Name) and no.func.id == "open"):
            continue
        m = modo(no)
        if isinstance(m, ast.Constant) and isinstance(m.value, str) and "b" in m.value:
            continue
        if not any(k.arg == "encoding" for k in no.keywords):
            achados.append(no.lineno)
    return achados


def main():
    arquivos = subprocess.run(["git", "ls-files", "*.py"], cwd=KIT, capture_output=True, text=True,
                              check=True).stdout.split()
    codigo = [a for a in arquivos if not a.endswith(".test.py") and not a.startswith("tests/")]
    for rel in codigo:
        for linha in sem_encoding(os.path.join(KIT, rel)):
            FALHAS.append("%s:%d" % (rel, linha))
    for f in FALHAS:
        print("FALHA  open() de texto sem encoding em %s" % f)
    print("codificacao: %d arquivo(s) lidos, %d open() sem encoding" % (len(codigo), len(FALHAS)))
    return 1 if FALHAS or not codigo else 0


if __name__ == "__main__":
    sys.exit(main())
