"""Estado: a peça que sai da instalação pelo que a pessoa desligou nas respostas.

Decide sobre dado: um opcional desligado tira a peça, e a peça que requer opcionais sai quando todos eles
estão desligados. Não lê o disco nem fala com a tela: recebe o dict da peça e as respostas.
"""


def desligada(p, respostas):
    """A peca esta fora por opcional desligado ou por todos os requisitos desligados."""
    opc = respostas.get("opcionais") if isinstance(respostas.get("opcionais"), dict) else {}
    if p.get("opcional") and opc.get(p["opcional"]) is False:
        return True
    req = p.get("requer") or []
    return bool(req) and all(opc.get(k) is False for k in req)
