#!/usr/bin/env python3
"""Harness do leitor de casos do portão (casos.py): o formato do CasosDoPortao, em arquivos temporários.

Uso:  python3 tests/guarda-casos.test.py   (de qualquer diretório)

Confere que a continuação junta as linhas com quebra, que o comentário e a linha vazia são ignorados sem encerrar o
caso, que a barra invertida, o `\\n` escrito e a continuação `\\` de fim de linha ficam como estão, e que linha fora
do formato para com o caminho e o número da linha. Os casos mexem em arquivos de pasta temporária.
"""
import os
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUARDA = os.path.join(AQUI, "pecas", "claude", "hooks", "guarda")
sys.path.insert(0, GUARDA)

import casos  # noqa: E402

resultados = []
temporarias = []


def conferir(nome, condicao):
    resultados.append((nome, bool(condicao)))


def arquivo(texto):
    """Um arquivo de casos temporário com o `texto`, e o caminho dele."""
    pasta = tempfile.mkdtemp()
    temporarias.append(pasta)
    caminho = os.path.join(pasta, "casos.txt")
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        f.write(texto)
    return caminho


def le(nome, texto, esperado):
    conferir(nome, casos.ler(arquivo(texto)) == esperado)


def recusa(nome, texto, linha):
    caminho = arquivo(texto)
    try:
        casos.ler(caminho)
    except casos.ErroFormato as e:
        conferir("%s: %s" % (nome, e), str(e).startswith("%s:%d:" % (caminho, linha)))
        return
    conferir("%s: a leitura aceitou" % nome, False)


try:
    le("continuação junta as linhas com quebra", "B a\n  b\n  c\n", [("B", "a\nb\nc", 1)])
    le("continuação vazia dá linha vazia dentro do comando", "P a\n  \n  b\n", [("P", "a\n\nb", 1)])
    le("continuação mantém o recuo depois dos dois espaços", "P a\n    b\n", [("P", "a\n  b", 1)])
    le("continuação que começa com # não é comentário", "B a\n  # b\n", [("B", "a\n# b", 1)])
    le("comentário e linha vazia não encerram o caso", "# cabeçalho\n\nP x\n# no meio\n\n  y\n", [("P", "x\ny", 3)])
    le("barra invertida e \\n escrito ficam como estão", "P printf 'A=1\\n' > .env\nB echo a\\\\b\n",
       [("P", "printf 'A=1\\n' > .env", 1), ("B", "echo a\\\\b", 2)])
    le("continuação \\ de fim de linha fica como está", "B docker run \\\n  -v x\n",
       [("B", "docker run \\\n-v x", 1)])
    recusa("linha fora do formato", "P x\nxyz\n", 2)
    recusa("continuação sem caso antes", "  x\n", 1)
    recusa("tag desconhecida", "P x\nQ y\n", 2)
    recusa("tag sem espaço", "P x\nB\n", 2)
finally:
    for pasta in temporarias:
        shutil.rmtree(pasta, ignore_errors=True)

falhas = [nome for nome, ok in resultados if not ok]
for nome, ok in resultados:
    print(f"  ok     {nome}" if ok else f"  falhou: {nome}")
print(f"guarda-casos: {len(resultados) - len(falhas)} passaram, {len(falhas)} falharam")
sys.exit(1 if falhas else 0)
