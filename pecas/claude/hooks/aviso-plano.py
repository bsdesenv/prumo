#!/usr/bin/env python3
"""Aviso de plano: hook PostToolUse do Claude Code, para Write, Edit e MultiEdit.

Por que existe: o grafo da feature so vale validado, e "rodar o validador antes de apresentar"
dependia de o modelo lembrar. A cada gravacao de spec/features/*.md com bloco plano, o hook roda
spec/_fontes/verificar-plano.sh e poe o resultado no contexto: as etapas e a linha `retomar` quando
verde, as falhas quando vermelho. Poupa a ida ao servidor so para rodar o validador.

Avisa, nunca bloqueia: sem decision, e toda falha do proprio hook sai com 0 e em silencio. Roda
tambem em subagente, porque quem grava o grafo e quem precisa da correcao.
"""

import json
import os
import re
import subprocess
import sys

FERRAMENTAS = ("Write", "Edit", "MultiEdit")
LINHAS = 15  # teto de linhas do validador que entram no contexto


def main():
    e = json.load(sys.stdin)
    if e.get("tool_name") not in FERRAMENTAS:
        return
    raiz = os.path.realpath(os.environ.get("CLAUDE_PROJECT_DIR") or e.get("cwd") or os.getcwd())
    caminho = e.get("tool_input", {}).get("file_path") or ""
    caminho = os.path.realpath(os.path.join(raiz, caminho))
    rel = os.path.relpath(caminho, raiz)
    # Mesmo alcance do validador sem argumento: so o primeiro nivel de spec/features/.
    if os.path.dirname(rel) != os.path.join("spec", "features") or not rel.endswith(".md"):
        return
    validador = os.path.join(raiz, "spec", "_fontes", "verificar-plano.sh")
    if not os.path.isfile(validador):
        return
    with open(caminho, encoding="utf-8") as f:
        if not re.search(r"^```plano[ \t\r]*$", f.read(), re.M):
            return
    p = subprocess.run(["sh", validador, caminho], capture_output=True, text=True, timeout=60)
    linhas = p.stdout.strip().splitlines()
    corte = ["..."] if len(linhas) > LINHAS else []
    if p.returncode == 0:
        cabeca = f"Grafo de {rel} validado pelo verificar-plano.sh:"
    else:
        cabeca = f"Grafo de {rel} vermelho: corrigir antes de apresentar ou de executar a etapa."
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                             "additionalContext": "\n".join([cabeca] + linhas[:LINHAS] + corte)}}))


try:
    main()
except Exception:
    pass
sys.exit(0)
