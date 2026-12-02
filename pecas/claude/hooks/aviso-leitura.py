#!/usr/bin/env python3
"""Aviso de leitura grande: hook PostToolUse do Claude Code, para Bash e Read.

Por que existe: resultado grande na sessao principal e relido em toda chamada seguinte. Leitura
desse porte e do subagente `levantamento` (haiku). O hook poe uma linha no contexto na 1a
ocorrencia da sessao e depois a cada CADENCIA ocorrencias.

Avisa, nunca bloqueia: sem decision, e toda falha sai com 0 e em silencio. Chamada com agent_id
vem de subagente e nao avisa: ali o trabalho ja esta delegado.
"""

import json
import os
import re
import sys
import tempfile

LIMITE = 8000  # caracteres do tool_response serializado
CADENCIA = 3  # depois da 1a ocorrencia, avisa de novo a cada tantas
ESTADO = os.path.join(tempfile.gettempdir(), "claude-aviso-leitura")


def main():
    e = json.load(sys.stdin)
    if e.get("agent_id") or e.get("tool_name") not in ("Bash", "Read"):
        return
    r = e.get("tool_response")
    tamanho = len(r if isinstance(r, str) else json.dumps(r, ensure_ascii=False))
    if tamanho <= LIMITE:
        return
    arquivo = os.path.join(ESTADO, re.sub(r"[^\w-]", "_", str(e.get("session_id", ""))))
    try:
        n = int(open(arquivo, encoding="utf-8").read())
    except (OSError, ValueError):
        n = 0
    os.makedirs(ESTADO, exist_ok=True)
    with open(arquivo, "w", encoding="utf-8") as f:
        f.write(str(n + 1))
    if n % CADENCIA == 0:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": (
            f"Resultado de {e['tool_name']} com {tamanho // 1000} KB entrou na sessão principal e será"
            " relido em toda chamada seguinte. Leitura desse porte é do `levantamento` (haiku): delegue"
            " a próxima, ou estreite com grep -n, sed -n, head.")}}))


try:
    main()
except Exception:
    pass
sys.exit(0)
