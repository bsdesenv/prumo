"""Preço do pedido. Dinheiro em centavos (int), regra R2 de spec/regras.md."""


def subtotal(itens):
    """Soma de preço x quantidade. itens: lista de (preco_centavos, quantidade)."""
    return sum(preco * quantidade for preco, quantidade in itens)


def aplicar_desconto(valor_centavos, percentual):
    """Valor com o desconto percentual, arredondado ao centavo (meio centavo arredonda para cima)."""
    desconto = (valor_centavos * percentual + 50) // 100
    return valor_centavos - desconto
