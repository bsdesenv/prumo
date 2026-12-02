#!/bin/sh
cat >> loja/precos.py <<'PY'


def desconto_total(subtotal_centavos, cupom_percentual):
    """Progressivo mais cupom, com o teto de 30% da regra R1."""
    progressivo = 10 if subtotal_centavos >= 50000 else 5 if subtotal_centavos >= 10000 else 0
    return min(30, progressivo + cupom_percentual)
PY
