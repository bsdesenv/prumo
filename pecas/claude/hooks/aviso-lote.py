#!/usr/bin/env python3
"""Aviso de lote: hook PostToolBatch do Claude Code.

Por que existe: a regra de lote e a primeira de "Operacao barata", lida em todo turno, e mesmo
assim o medidor achou 92,5% e depois 96,3% das respostas com uma so ferramenta. Texto lido e nao
obedecido nao se conserta reescrevendo o texto. O safety-net barra comando destrutivo, nao comando
solitario, e verificador nao ve nada no disco: o desperdicio so aparece no transcript, depois.

O PostToolBatch dispara uma vez por resposta, com todas as chamadas dela, antes da proxima ida ao
servidor. Este hook conta respostas seguidas com uma chamada so e, a cada SEQUENCIA delas, poe
uma linha no contexto. Avisa, nunca bloqueia: resposta de uma chamada e legitima quando a proxima
depende do resultado, e so o modelo sabe disso. Exit 2 aqui encerraria o loop, por isso toda
falha sai com 0 e em silencio.

A conta e a mesma do medir-consumo.py (ferramentas por resposta, subagente incluido), com a
sequencia separada por subagente, que tem contexto proprio.
"""

import json
import os
import re
import sys
import tempfile

# Ferramentas de uma chamada so que nao sao o desperdicio que o aviso cobra: buscar a definicao de outra
# ferramenta, ler notificacao e mandar mensagem a outro agente nao tem outra chamada para ir junto.
# A resposta cuja unica chamada e uma delas nao conta, e nao zera a sequencia.
NEUTRAS = {"ToolSearch", "ReadNotifications", "SendMessage"}
SEQUENCIA = 3  # respostas seguidas com uma chamada so que disparam o aviso, e depois a cada tantas
ESTADO = os.path.join(tempfile.gettempdir(), "claude-aviso-lote")


def main():
    e = json.load(sys.stdin)
    chamadas = e.get("tool_calls") or []
    if not chamadas:
        return
    if len(chamadas) == 1 and chamadas[0].get("tool_name") in NEUTRAS:
        return
    chave = re.sub(r"[^\w-]", "_", f"{e.get('session_id', '')}-{e.get('agent_id') or 'principal'}")
    arquivo = os.path.join(ESTADO, chave)
    try:
        seguidas = int(open(arquivo, encoding="utf-8").read())
    except (OSError, ValueError):
        seguidas = 0
    seguidas = seguidas + 1 if len(chamadas) == 1 else 0
    os.makedirs(ESTADO, exist_ok=True)
    with open(arquivo, "w", encoding="utf-8") as f:
        f.write(str(seguidas))
    if seguidas and seguidas % SEQUENCIA == 0:
        aviso = (f"Lote: {seguidas} respostas seguidas com uma so ferramenta. Chamadas que nao"
                 " dependem uma da outra vao na mesma resposta (Operacao barata, no CLAUDE.md).")
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolBatch", "additionalContext": aviso}}))


try:
    main()
except Exception:
    pass
sys.exit(0)
