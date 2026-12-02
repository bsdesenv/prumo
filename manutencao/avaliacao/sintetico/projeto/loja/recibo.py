"""Recibo do pedido em texto."""

from loja.pedido import calc_total


def recibo(itens, cep, cupom=0):
    """Uma linha com o total em reais."""
    total = calc_total(itens, cep, cupom)
    return f"Total: R$ {total // 100},{total % 100:02d}"
