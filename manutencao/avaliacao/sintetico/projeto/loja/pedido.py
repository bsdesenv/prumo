"""Total do pedido."""

from loja import frete, precos


def calc_total(itens, cep, cupom=0):
    """Subtotal com o cupom percentual, mais o frete do CEP."""
    return precos.aplicar_desconto(precos.subtotal(itens), cupom) + frete.calcular(cep)
