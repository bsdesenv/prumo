"""Estado: a peça que sai da instalação pelo que a pessoa desligou nas respostas.

Decide sobre dado: um opcional desligado tira a peça, e a peça que requer opcionais sai quando todos eles
estão desligados. O problema_de, pelo estado da peça e dos grupos parados, diz o id do roteiro que a
resolve, ou None quando não há o que resolver. O grupo de trava não se parte pela escolha. Não lê o disco
nem fala com a tela: recebe o dict da peça e as respostas.
"""


def desligada(p, respostas):
    """A peca esta fora por opcional desligado ou por todos os requisitos desligados."""
    opc = respostas.get("opcionais") if isinstance(respostas.get("opcionais"), dict) else {}
    if p.get("opcional") and opc.get(p["opcional"]) is False:
        return True
    req = p.get("requer") or []
    return bool(req) and all(opc.get(k) is False for k in req)


def segurar_a_trava(itens):
    """O grupo com peça de trava troca inteiro ou não troca: com uma editada mantida, a escolha de outra peça
    dele volta a manter e fica marcada em i["segura"]. Meio grupo trocado mistura duas versões da trava."""
    travas = {i["grupo"] for i in itens if i.get("trava")}
    presos = travas & {i["grupo"] for i in itens if i["estado"] == "editada" and i.get("decisao") != "trocar"}
    for i in itens:
        if i.get("grupo") in presos and i.get("decisao") == "trocar":
            i.update(decisao="manter", segura=True)


def problema_de(item, parados):
    """O id do roteiro para o estado da peça; None quando não há o que resolver."""
    estado = item["estado"]
    if estado in ("defasada", "falta", "modo", "aposentada") and item.get("grupo") in parados:
        return "grupo-parado"
    if estado in ("defasada", "falta", "modo", "aposentada"):
        return "atualizar-aplicar"
    if estado == "editada":
        return "editada"
    if estado == "migrar":
        return "migrar"
    if estado == "sobra":
        return "sobra"
    return None
