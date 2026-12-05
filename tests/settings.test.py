#!/usr/bin/env python3
"""Harness do instalador/borda/settings.py: o allow que o settings.json do projeto deve ao do kit.

Prova que a instância presente, com o opcional sem resposta, deve o allow, e que a de opcional desligado,
com o arquivo no disco, não deve. O kit da carga é o deste repositório, e a peça desligada vem das respostas.
"""
import json
import os
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# O produto resolve o caminho do projeto (realpath); no macOS o TMPDIR passa pelo link /var.
tempfile.tempdir = os.path.realpath(tempfile.gettempdir())
falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w") as f:
        f.write(texto)


sys.path.insert(0, AQUI)
from instalador.borda import fonte  # noqa: E402
from instalador.borda import settings as _settings  # noqa: E402

fonte.usar(AQUI)  # o kit da carga: o atualizar faz o mesmo ao carregar, e o settings lê fonte.KIT

# --- allows_devidos: a instância não tem estado; o opcional desligado vem das respostas ---
with tempfile.TemporaryDirectory() as _tp:
    _proj = os.path.join(_tp, "p")
    escrever(os.path.join(_proj, ".claude", "settings.json"), json.dumps({"permissions": {"allow": []}}, indent=2) + "\n")
    escrever(os.path.join(_proj, "spec", "_fontes", "verificar-template.sh"), "instancia\n")
    _tpl = "spec/_fontes/verificar-template.sh"
    conferir("allows_devidos: instância presente, com o opcional sem resposta, deve o allow",
             any(d == _tpl for _, d in _settings.allows_devidos(_proj, [], {})))
    conferir("allows_devidos: instância de opcional desligado, com o arquivo no disco, não deve o allow",
             not any(d == _tpl for _, d in _settings.allows_devidos(_proj, [], {"opcionais": {"verificar-template": False}})))

print(f"settings: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
