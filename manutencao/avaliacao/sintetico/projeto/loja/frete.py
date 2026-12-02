"""Frete por região do CEP, em centavos."""

SUDESTE = 1500
DEMAIS = 2500


def calcular(cep):
    """Frete do CEP: o primeiro dígito de 0 a 3 é Sudeste."""
    return SUDESTE if cep[0] in "0123" else DEMAIS
