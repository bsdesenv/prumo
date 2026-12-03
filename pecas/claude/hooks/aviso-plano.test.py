#!/usr/bin/env python3
"""Harness do aviso-plano.py: alimenta o hook como o PostToolUse alimenta e confere o aviso.

Uso:  python3 .claude/hooks/aviso-plano.test.py   (de qualquer diretório)

Dois sentidos: grafo verde põe as etapas e a linha `retomar` no contexto, grafo vermelho põe as
falhas, cortadas no teto; cala para arquivo fora de spec/features/, feature sem bloco, subpasta,
outra ferramenta, projeto sem validador e entrada quebrada. Nunca: código diferente de zero,
decision ou permissionDecision. Roda no kit e no projeto: acha o validador nos dois lugares.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(AQUI, "aviso-plano.py")
VALIDADOR = next((c for c in (os.path.join(AQUI, "..", "..", "spec", "_fontes", "verificar-plano.sh"),
                              os.path.join(AQUI, "..", "..", "scripts", "verificar-plano.sh")) if os.path.isfile(c)), None)
casos = []


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


def tarefa(tid, st, escreve):
    return (f"\n### {tid} — {tid} [{st}]\n- refs: AC-001\n- depende: -\n- escreve: {escreve}\n- possui: -\n"
            f"- le: -\n- contexto: -\n- prova: aparece\n- verifica: npm test -- {tid}\n- executor: mecanico\n")


def feature(*tarefas):
    return ("# Feature: x\n\n#### AC-001 — A\n\n## Grafo de execução\n\n```plano\nlimite: 2\ndevs: 1\n"
            "justificativa: tarefas independentes\n" + "".join(tarefas) + "```\n")


VERDE = feature(tarefa("T-001", "concluida", "src/a.ts"), tarefa("T-002", "pendente", "src/b.ts"))
VERMELHO = feature(tarefa("T-001", "pendente", "src/a.ts"), tarefa("T-002", "pendente", "src/a.ts"))
LONGO = feature(*(tarefa(f"T-{n:03}", "pendente", "-") for n in range(1, 21)))


def chamada(raiz, caminho, ferramenta="Write", agente=None, entrada=None):
    e = {"session_id": "s1", "hook_event_name": "PostToolUse", "tool_name": ferramenta,
         "tool_input": {"file_path": caminho}, "tool_response": {}}
    if agente:
        e["agent_id"] = agente
    p = subprocess.run([sys.executable, HOOK], input=entrada if entrada is not None else json.dumps(e),
                       capture_output=True, text=True, env={**os.environ, "CLAUDE_PROJECT_DIR": raiz})
    return p.returncode, p.stdout


def contexto(saida):
    return json.loads(saida[1])["hookSpecificOutput"]["additionalContext"] if saida[1] else ""


if not VALIDADOR:
    print("aviso-plano: verificar-plano.sh não encontrado em spec/_fontes/ nem na raiz do kit")
    sys.exit(1)

with tempfile.TemporaryDirectory() as raiz, tempfile.TemporaryDirectory() as vazio:
    os.makedirs(os.path.join(raiz, "spec", "_fontes"))
    os.makedirs(os.path.join(raiz, "spec", "features", "arquivo"))
    shutil.copy(VALIDADOR, os.path.join(raiz, "spec", "_fontes", "verificar-plano.sh"))
    arquivos = {"verde.md": VERDE, "vermelho.md": VERMELHO, "longo.md": LONGO, "sem-bloco.md": "# Feature: y\n",
                "arquivo/velho.md": VERMELHO}
    for nome, texto in arquivos.items():
        with open(os.path.join(raiz, "spec", "features", nome), "w", encoding="utf-8") as f:
            f.write(texto)
    feat = os.path.join(raiz, "spec", "features")

    verde = chamada(raiz, os.path.join(feat, "verde.md"))
    conferir("grafo verde sai com zero e põe as etapas", verde[0] == 0 and "plano ok" in contexto(verde)
             and "etapa 1: T-001 T-002" in contexto(verde))
    conferir("grafo verde traz a linha retomar", "retomar na etapa 1: T-002" in contexto(verde))
    conferir("o aviso nomeia a feature pelo caminho relativo", "spec/features/verde.md" in contexto(verde))
    j = json.loads(verde[1])
    h = j["hookSpecificOutput"]
    conferir("o aviso é JSON no evento certo", h["hookEventName"] == "PostToolUse" and "additionalContext" in h)
    conferir("não traz decision nem permissionDecision",
             all(k not in s for s in (j, h) for k in ("decision", "permissionDecision")))
    vermelho = chamada(raiz, os.path.join(feat, "vermelho.md"), ferramenta="Edit")
    conferir("grafo vermelho sai com zero e põe a falha", vermelho[0] == 0 and "vermelho" in contexto(vermelho)
             and "escrevem src/a.ts sem dependencia" in contexto(vermelho))
    longo = contexto(chamada(raiz, os.path.join(feat, "longo.md")))
    conferir("falha longa é cortada no teto", len(longo.splitlines()) == 17 and longo.endswith("..."))
    conferir("MultiEdit também valida", "plano ok" in contexto(chamada(raiz, os.path.join(feat, "verde.md"), "MultiEdit")))
    conferir("subagente também recebe", "plano ok" in contexto(chamada(raiz, os.path.join(feat, "verde.md"), agente="a1")))
    conferir("caminho relativo à raiz vale", "plano ok" in contexto(chamada(raiz, "spec/features/verde.md")))
    conferir("arquivo fora de spec/features cala", chamada(raiz, os.path.join(raiz, "src", "a.ts")) == (0, ""))
    conferir("feature sem bloco plano cala", chamada(raiz, os.path.join(feat, "sem-bloco.md")) == (0, ""))
    conferir("subpasta de spec/features cala", chamada(raiz, os.path.join(feat, "arquivo", "velho.md")) == (0, ""))
    conferir("outra ferramenta cala", chamada(raiz, os.path.join(feat, "verde.md"), "Read") == (0, ""))
    os.makedirs(os.path.join(vazio, "spec", "features"))
    shutil.copy(os.path.join(feat, "verde.md"), os.path.join(vazio, "spec", "features", "verde.md"))
    conferir("projeto sem validador cala", chamada(vazio, os.path.join(vazio, "spec", "features", "verde.md")) == (0, ""))
    conferir("entrada quebrada sai com zero e calada", chamada(raiz, "", entrada="{") == (0, ""))
    conferir("entrada vazia sai com zero e calada", chamada(raiz, "", entrada="") == (0, ""))
    conferir("entrada que não é objeto sai com zero e calada", chamada(raiz, "", entrada="[1]") == (0, ""))

falhas = [nome for nome, ok in casos if not ok]
for nome in falhas:
    print(f"  falhou: {nome}")
print(f"aviso-plano: {len(casos) - len(falhas)} passaram, {len(falhas)} falharam")
sys.exit(1 if falhas else 0)
