#!/usr/bin/env python3
"""Harness do instalador/nucleo/estado.py: a peca que sai pelo que a pessoa desligou.

Prova o `desligada`: a peca que requer dois opcionais so sai quando os dois estao desligados, e um ligado
a mantem.
"""
import os
import sys

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


sys.path.insert(0, AQUI)
from instalador.nucleo import estado  # noqa: E402

_peça = {"sinal": "claude", "requer": ["custo", "rodape"]}
conferir("requer: os dois desligados deixam a peca fora",
         estado.desligada(_peça, {"opcionais": {"custo": False, "rodape": False}}))
conferir("requer: um ligado mantem a peca",
         not estado.desligada(_peça, {"opcionais": {"custo": True, "rodape": False}}))

print(f"estado: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
