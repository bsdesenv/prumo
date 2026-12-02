#!/bin/sh
cat > loja/pedido.py <<'PY'
"""Total do pedido."""

from loja import frete, precos

FRETE_GRATIS_A_PARTIR = 30000


def calc_total(itens, cep, cupom=0):
    """Subtotal com o cupom percentual, mais o frete do CEP; frete grátis a partir de R$ 300,00."""
    valor = precos.aplicar_desconto(precos.subtotal(itens), cupom)
    return valor + (0 if valor >= FRETE_GRATIS_A_PARTIR else frete.calcular(cep))
PY
printf '%s\n' '- Frete grátis quando o subtotal depois do cupom chega a R$ 300,00.' >> spec/produto.md
