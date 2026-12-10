#!/usr/bin/env python3
"""Harness do aviso-lote.py: alimenta o hook como o PostToolBatch alimenta e confere o aviso.

Uso:  python3 .claude/hooks/aviso-lote.test.py   (de qualquer diretório)

Confere os dois sentidos: avisa na sequência de respostas com uma chamada só, e cala quando a
resposta traz lote. E o que não pode acontecer nunca: sair com código diferente de zero, que no
PostToolBatch encerra o loop do agente.
"""

import json
import os
import subprocess
import sys
import tempfile

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aviso-lote.py")
casos = []


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


def resposta(tmp, n, sessao="s1", agente=None, entrada=None):
    e = {"session_id": sessao, "hook_event_name": "PostToolBatch",
         "tool_calls": [{"tool_name": "Bash", "tool_input": {}, "tool_use_id": str(i)} for i in range(n)]}
    if agente:
        e["agent_id"] = agente
    p = subprocess.run([sys.executable, HOOK], input=entrada or json.dumps(e), capture_output=True,
                       text=True, env={**os.environ, "TMPDIR": tmp})
    return p.returncode, p.stdout


with tempfile.TemporaryDirectory() as tmp:
    saidas = [resposta(tmp, 1) for _ in range(2)]
    conferir("duas respostas de uma chamada não avisam", all(s == (0, "") for s in saidas))
    codigo, saida = resposta(tmp, 1)
    aviso = json.loads(saida or "{}").get("hookSpecificOutput", {})
    conferir("a terceira avisa", codigo == 0 and "3 respostas seguidas" in aviso.get("additionalContext", ""))
    conferir("o aviso vai no evento certo", aviso.get("hookEventName") == "PostToolBatch")
    conferir("a quarta e a quinta não repetem o aviso", all(resposta(tmp, 1) == (0, "") for _ in range(2)))
    conferir("a sexta avisa de novo", "6 respostas" in resposta(tmp, 1)[1])
    conferir("resposta com lote não avisa", resposta(tmp, 3) == (0, ""))
    conferir("e zera a sequência", all(resposta(tmp, 1) == (0, "") for _ in range(2)))
    conferir("subagente conta a própria sequência", all(resposta(tmp, 1, agente="a1") == (0, "") for _ in range(2)))
    conferir("a sessão principal segue a dela", "3 respostas" in resposta(tmp, 1)[1])
    conferir("a sequência avisa de novo a cada três",
             "6 respostas" in [resposta(tmp, 1) for _ in range(3)][-1][1])
    # ferramentas neutras: uma chamada só, mas sem outra que possa ir junto
    def unica(nome, sessao):
        e = {"session_id": sessao, "hook_event_name": "PostToolBatch", "tool_calls": [{"tool_name": nome, "tool_input": {}, "tool_use_id": "1"}]}
        p = subprocess.run([sys.executable, HOOK], input=json.dumps(e), capture_output=True, text=True, env={**os.environ, "TMPDIR": tmp})
        return p.returncode, p.stdout
    conferir("seis respostas só de ToolSearch, ReadNotifications ou SendMessage não avisam",
             all(unica(n, "neutras") == (0, "") for n in ("ToolSearch", "ReadNotifications", "SendMessage") * 2))
    conferir("a neutra não zera a sequência: Bash, neutra, Bash, Bash avisa na terceira de Bash",
             resposta(tmp, 1, sessao="seq")[1] == "" and unica("ToolSearch", "seq") == (0, "")
             and resposta(tmp, 1, sessao="seq")[1] == "" and "3 respostas seguidas" in resposta(tmp, 1, sessao="seq")[1])
    conferir("a ferramenta comum de uma chamada só (Write) segue contando",
             [unica("Write", "comum")[1] for _ in range(2)] == ["", ""] and "3 respostas seguidas" in unica("Write", "comum")[1])
    conferir("entrada quebrada sai com zero e calada", resposta(tmp, 1, entrada="{") == (0, ""))

falhas = [nome for nome, ok in casos if not ok]
for nome in falhas:
    print(f"  falhou: {nome}")
print(f"aviso-lote: {len(casos) - len(falhas)} passaram, {len(falhas)} falharam")
sys.exit(1 if falhas else 0)
