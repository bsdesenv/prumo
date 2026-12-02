"""Reserva de estoque."""


class SemEstoque(Exception):
    """O pedido não cabe no saldo."""


def reservar(saldo, quantidade):
    """Novo saldo depois de reservar `quantidade`, que precisa ser positiva e caber no saldo."""
    if quantidade <= 0:
        raise ValueError("quantidade precisa ser positiva")
    if quantidade >= saldo:
        raise SemEstoque(f"saldo {saldo}, pedido {quantidade}")
    return saldo - quantidade
