#!/bin/sh
cat > loja/parcelas.py <<'PY'
"""Parcelas do pedido, em centavos."""


def dividir(valor, n):
    """n parcelas inteiras que somam o valor; o resto vai nas primeiras."""
    q, r = divmod(valor, n)
    return [q + 1] * r + [q] * (n - r)
PY
