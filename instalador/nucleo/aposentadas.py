"""Aposentadas: o arquivo que o kit já entregou aos projetos e deixou de ter, ou ficou com outro nome.

O kit declara cada um no maquina.json, em "aposentadas": o destino no projeto e as "entregues", os hashes de
blob (os do git) de todo conteúdo que o kit chegou a dar àquele caminho. O arquivo do projeto só é do kit
quando o blob dele é um desses: aí a atualização o apaga. Qualquer outro é da pessoa e fica.

Decide sobre dado: lê o dict do manifesto e o blob de quem chama. Não lê o disco nem fala com a tela.
"""
import os
import re

BLOB = re.compile(r"[0-9a-f]{40}")


def _declaracao_valida(entrada):
    """Destino relativo que não sai do projeto e ao menos um blob, todos de 40 hexadecimais."""
    if not isinstance(entrada, dict):
        return False
    destino, entregues = entrada.get("destino"), entrada.get("entregues")
    if not isinstance(destino, str) or not destino or os.path.isabs(destino) \
            or os.path.normpath(destino).split(os.sep)[0] == "..":
        return False
    return isinstance(entregues, list) and bool(entregues) \
        and all(isinstance(h, str) and BLOB.fullmatch(h) for h in entregues)


def declaradas(manifesto):
    """{destino: blobs entregues} das aposentadas do manifesto. A entrada malformada não entra: uma
    declaração que não se entende nunca apaga nada."""
    if not isinstance(manifesto, dict) or not isinstance(manifesto.get("aposentadas"), list):
        return {}
    return {os.path.normpath(e["destino"]): frozenset(e["entregues"])
            for e in manifesto["aposentadas"] if _declaracao_valida(e)}


def grupos(manifesto):
    """{destino: grupo} das declaradas que têm grupo: a retirada delas espera o grupo parado."""
    validas = declaradas(manifesto)
    if not validas:
        return {}
    pares = ((e, os.path.normpath(e["destino"])) for e in manifesto["aposentadas"] if _declaracao_valida(e))
    return {destino: e["grupo"] for e, destino in pares if isinstance(e.get("grupo"), str)}


def estado_de(blob_do_arquivo, entregues):
    """"aposentada" quando o arquivo é o que o kit entregou (a atualização o apaga); "sobra" quando é outra
    coisa (a pessoa o editou, ou não é arquivo comum: fica, e quem decide é ela). Sem blob, não é arquivo comum."""
    return "aposentada" if blob_do_arquivo in entregues else "sobra"
