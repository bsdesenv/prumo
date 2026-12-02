#!/usr/bin/env python3
"""Harness do aviso-delegacao.py: alimenta o hook como o PreToolUse alimenta e confere o aviso.

Uso:  python3 .claude/hooks/aviso-delegacao.test.py   (de qualquer diretório)

Confere os dois sentidos: avisa na cadência certa para o chrome na sessão principal, e cala para
subagente, para outra ferramenta e para entrada quebrada. E o que não pode acontecer nunca: sair
com código diferente de zero, ou trazer permissionDecision (o aviso não barra).
"""

import json
import os
import subprocess
import sys
import tempfile

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aviso-delegacao.py")
CHROME = "mcp__chrome-devtools-mcp__take_snapshot"
casos = []


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


def chamada(tmp, ferramenta=CHROME, sessao="s1", agente=None, entrada=None):
    e = {"session_id": sessao, "hook_event_name": "PreToolUse", "tool_name": ferramenta, "tool_input": {}}
    if agente:
        e["agent_id"] = agente
    p = subprocess.run([sys.executable, HOOK], input=entrada if entrada is not None else json.dumps(e),
                       capture_output=True, text=True, env={**os.environ, "TMPDIR": tmp})
    return p.returncode, p.stdout


with tempfile.TemporaryDirectory() as tmp:
    c1, c2, c3, c4 = (chamada(tmp) for _ in range(4))
    conferir("a 1ª chamada avisa", c1[0] == 0 and "navegador" in c1[1])
    conferir("a 2ª e a 3ª não avisam", c2 == (0, "") and c3 == (0, ""))
    conferir("a 4ª avisa de novo", c4[0] == 0 and "navegador" in c4[1])
    saida = json.loads(c1[1]).get("hookSpecificOutput", {})
    conferir("o aviso é JSON no evento certo", saida.get("hookEventName") == "PreToolUse"
             and "additionalContext" in saida)
    conferir("o aviso não traz permissionDecision", "permissionDecision" not in saida
             and "permissionDecision" not in json.loads(c1[1]))
    conferir("a 5ª e a 6ª calam, a 7ª avisa", [chamada(tmp)[1] != "" for _ in range(3)] == [False, False, True])
    conferir("subagente nunca avisa", all(chamada(tmp, sessao="s2", agente="a1") == (0, "") for _ in range(5)))
    conferir("subagente não gasta a cadência da sessão", "navegador" in chamada(tmp, sessao="s2")[1])
    conferir("outra ferramenta nunca avisa",
             all(chamada(tmp, ferramenta="Bash", sessao="s3") == (0, "") for _ in range(5)))
    conferir("ferramenta de outro MCP nunca avisa",
             chamada(tmp, ferramenta="mcp__context7__query-docs", sessao="s3") == (0, ""))
    conferir("sessão nova tem a própria cadência", "navegador" in chamada(tmp, sessao="s4")[1])
    conferir("entrada quebrada sai com zero e calada", chamada(tmp, entrada="{") == (0, ""))
    conferir("entrada vazia sai com zero e calada", chamada(tmp, entrada="") == (0, ""))
    conferir("entrada que não é objeto sai com zero e calada", chamada(tmp, entrada="[1]") == (0, ""))

falhas = [nome for nome, ok in casos if not ok]
for nome in falhas:
    print(f"  falhou: {nome}")
print(f"aviso-delegacao: {len(casos) - len(falhas)} passaram, {len(falhas)} falharam")
sys.exit(1 if falhas else 0)
