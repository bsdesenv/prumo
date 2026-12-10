#!/usr/bin/env python3
"""Prova o índice de planos (docs/plans/README.md) contra o topo de cada plano.

Confere: todo plano em docs/plans tem uma linha na tabela; o link de cada linha aponta para um plano
que existe; e o status da linha bate com o status do topo do plano (a linha "· status: X" nas primeiras
25 linhas). Bate pela palavra inicial, sem acento nem gênero: "concluído" e "concluida" são o mesmo;
o resto do texto da linha (datas, notas) não conta. Um plano novo entra junto com a sua linha.
Uso: python3 tests/indice-planos.test.py [RAIZ]; sem RAIZ, testa o kit em que o teste está.
"""
import os
import re
import sys
import unicodedata

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
RAIZ = os.path.realpath(sys.argv[1]) if len(sys.argv) > 1 else AQUI
PLANOS = os.path.join(RAIZ, "docs", "plans")
INDICE = os.path.join(PLANOS, "README.md")

LINHA = re.compile(r"^\| (\d{2}/\d{2}/\d{4}) \| \[[^\]]*\]\(([^)]+\.md)\) \| (.+?) \|$")
STATUS = re.compile(r"(?:^|·)\s*status:\s*(.+)")

FALHAS = []
TOTAL = 0


def conferir(nome, ok):
    global TOTAL
    TOTAL += 1
    if not ok:
        FALHAS.append(nome)
        print("FALHA  " + nome)


def palavra(texto):
    """A palavra que diz o estado: sem acento, minúscula, e concluida vale como concluido."""
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower().strip()
    m = re.match(r"[a-z-]+", t)
    p = m.group(0) if m else ""
    return "concluido" if p == "concluida" else p


def status_do_topo(caminho):
    with open(caminho, encoding="utf-8") as f:
        for linha in list(f)[:25]:
            m = STATUS.search(linha)
            if m:
                return palavra(m.group(1))
    return None


planos = sorted(f for f in os.listdir(PLANOS) if f.endswith(".md") and f != "README.md")
conferir(f"há planos em docs/plans (o teste não é vazio): {len(planos)}", len(planos) > 0)

linhas = {}
with open(INDICE, encoding="utf-8") as f:
    for n, texto in enumerate(f, 1):
        m = LINHA.match(texto.rstrip("\n"))
        if m:
            linhas.setdefault(m.group(2), []).append((n, m.group(3)))

for arq, rows in sorted(linhas.items()):
    for n, _ in rows:
        conferir(f"índice:{n} aponta para um plano que existe ({arq})", arq in planos)

for arq in planos:
    topo = status_do_topo(os.path.join(PLANOS, arq))
    conferir(f"{arq} tem status no topo", topo is not None)
    conferir(f"{arq} tem linha no índice", arq in linhas)
    for n, status in linhas.get(arq, []):
        conferir(f"índice:{n} {arq}: status '{palavra(status)}' bate com o topo '{topo}'",
                 topo is not None and palavra(status) == topo)

print(f"indice-planos: {TOTAL - len(FALHAS)} passaram, {len(FALHAS)} falharam")
sys.exit(1 if FALHAS else 0)
