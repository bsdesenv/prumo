#!/usr/bin/env python3
"""Aviso de delegacao: hook PreToolUse do Claude Code, so para ferramentas do chrome-devtools.

Por que existe: tela e trabalho do subagente `navegador` (haiku), e a sessao principal dirigindo
o Chrome paga o contexto caro em cada snapshot. Texto lido e nao obedecido nao se conserta
reescrevendo o texto, entao o hook poe uma linha no contexto na 1a chamada e depois a cada
CADENCIA chamadas do chrome na mesma sessao.

Avisa, nunca bloqueia: sem permissionDecision, e toda falha sai com 0 e em silencio. Chamada com
agent_id vem de subagente e nao avisa: ali o trabalho ja esta delegado.
"""

import json
import os
import re
import sys
import tempfile

CADENCIA = 3  # depois da 1a chamada, avisa de novo a cada tantas
PREFIXO = "mcp__chrome-devtools-mcp__"
ESTADO = os.path.join(tempfile.gettempdir(), "claude-aviso-delegacao")
AVISO = ("Tela é trabalho do subagente `navegador` (haiku): delegue o roteiro de verificação em vez"
         " de dirigir o Chrome pela sessão principal. Tabela em spec/roteamento.md.")


def main():
    e = json.load(sys.stdin)
    if e.get("agent_id") or not str(e.get("tool_name", "")).startswith(PREFIXO):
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
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": AVISO}}))


try:
    main()
except Exception:
    pass
sys.exit(0)
