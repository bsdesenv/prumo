#!/usr/bin/env python3
"""Harness do aviso-leitura.py: alimenta o hook como o PostToolUse alimenta e confere o aviso.

Uso:  python3 .claude/hooks/aviso-leitura.test.py   (de qualquer diretório)

Dois sentidos: avisa na cadência (1ª sim, 2ª e 3ª não, 4ª sim) para leitura grande na sessão
principal; cala para subagente, leitura pequena, outra ferramenta e entrada quebrada. Nunca:
código diferente de zero, decision ou permissionDecision.
"""

import json
import os
import subprocess
import sys
import tempfile

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aviso-leitura.py")
casos = []


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


def chamada(tmp, ferramenta="Bash", sessao="s1", agente=None, tamanho=9000, entrada=None, objeto=False):
    resp = {"stdout": "x" * tamanho} if objeto else "x" * tamanho
    e = {"session_id": sessao, "hook_event_name": "PostToolUse", "tool_name": ferramenta,
         "tool_input": {}, "tool_response": resp}
    if agente:
        e["agent_id"] = agente
    p = subprocess.run([sys.executable, HOOK], input=entrada if entrada is not None else json.dumps(e),
                       capture_output=True, text=True, env={**os.environ, "TMPDIR": tmp})
    return p.returncode, p.stdout


with tempfile.TemporaryDirectory() as tmp:
    c1, c2, c3, c4 = (chamada(tmp) for _ in range(4))
    conferir("a 1ª leitura grande avisa", c1[0] == 0 and "levantamento" in c1[1] and "Bash com 9 KB" in c1[1])
    conferir("a 2ª e a 3ª não avisam", c2 == (0, "") and c3 == (0, ""))
    conferir("a 4ª avisa de novo", c4[0] == 0 and "levantamento" in c4[1])
    j = json.loads(c1[1])
    h = j["hookSpecificOutput"]
    conferir("o aviso é JSON no evento certo", h["hookEventName"] == "PostToolUse" and "additionalContext" in h)
    conferir("não traz decision nem permissionDecision",
             all(k not in s for s in (j, h) for k in ("decision", "permissionDecision")))
    conferir("Read também avisa", "Read com" in chamada(tmp, ferramenta="Read", sessao="s5")[1])
    conferir("tool_response objeto é medido serializado", "levantamento" in chamada(tmp, sessao="s6", objeto=True)[1])
    conferir("subagente nunca avisa", all(chamada(tmp, sessao="s2", agente="a1") == (0, "") for _ in range(5)))
    conferir("subagente não gasta a cadência", "levantamento" in chamada(tmp, sessao="s2")[1])
    conferir("leitura pequena nunca avisa", all(chamada(tmp, sessao="s3", tamanho=500) == (0, "") for _ in range(5)))
    conferir("exatamente 8000 cala", chamada(tmp, sessao="s3", tamanho=8000) == (0, ""))
    conferir("leitura pequena não gasta a cadência", "levantamento" in chamada(tmp, sessao="s3")[1])
    conferir("outra ferramenta nunca avisa", chamada(tmp, ferramenta="Grep", sessao="s7") == (0, ""))
    conferir("sessão nova tem a própria cadência", "levantamento" in chamada(tmp, sessao="s4")[1])
    conferir("entrada quebrada sai com zero e calada", chamada(tmp, entrada="{") == (0, ""))
    conferir("entrada vazia sai com zero e calada", chamada(tmp, entrada="") == (0, ""))
    conferir("entrada que não é objeto sai com zero e calada", chamada(tmp, entrada="[1]") == (0, ""))

falhas = [nome for nome, ok in casos if not ok]
for nome in falhas:
    print(f"  falhou: {nome}")
print(f"aviso-leitura: {len(casos) - len(falhas)} passaram, {len(falhas)} falharam")
sys.exit(1 if falhas else 0)
