"""Leitura do precos.json: uma so, usada pelo aviso-contexto, o medidor (medir-consumo) e a statusline.

Fica ao lado do precos.json (.claude/ no projeto, pecas/claude/ no kit) e quem a usa a acha pelo proprio
caminho. Nao tem preco: a tabela e do projeto, escrita pelo agente, a pedido do aviso-consumo, depois da instalacao.
"""
import json
import os
import sys

GRAVACAO_PADRAO = {"5m": 1.25, "1h": 2.0}


def caminho_precos(pasta):
    """A tabela: PRUMO_PRECOS (so o harness usa) ou o precos.json em `pasta`."""
    return os.environ.get("PRUMO_PRECOS") or os.path.join(pasta, "precos.json")


def ler_precos(caminho):
    """O precos.json depois da regua unica: modelos e um objeto, e a gravacao tem 5m e 1h que viram float.
    Qualquer defeito levanta; quem chama decide o que sai (tabela vazia, 'ausente', ...)."""
    with open(caminho, encoding="utf-8") as f:
        dados = json.load(f)
    if not isinstance(dados["modelos"], dict):
        raise ValueError("modelos")
    float(dados["gravacao"]["5m"])
    float(dados["gravacao"]["1h"])
    return dados


def carregar_precos(caminho, avisar=False):
    """(modelos, gravacao) do precos.json. Ausente ou invalido, de qualquer jeito: sem modelos (todo modelo
    fica sem custo) e a gravacao padrao. Quem tem onde falar (`avisar`) diz o caminho no stderr."""
    try:
        dados = ler_precos(caminho)
        gravacao = {"5m": float(dados["gravacao"]["5m"]), "1h": float(dados["gravacao"]["1h"])}
        return dados["modelos"], gravacao
    except Exception:  # hook e rodape que falham saem calados: qualquer defeito da tabela e tabela sem preco
        if avisar:
            print(f"precos.json ausente ou invalido: {caminho}", file=sys.stderr)
        return {}, dict(GRAVACAO_PADRAO)
