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

# --- hooks_devidos: peça falta/sobra não ganha fiação; presente ganha ---
with tempfile.TemporaryDirectory() as _tp:
    _proj = os.path.join(_tp, "p")
    os.makedirs(os.path.join(_proj, ".claude", "hooks"))
    escrever(os.path.join(_proj, ".claude", "settings.json"), "{}\n")
    _faltante = os.path.join(_proj, ".claude", "hooks", "aviso-contexto.py")
    _presente = os.path.join(_proj, ".claude", "hooks", "aviso-lote.py")
    _faltante_rel = os.path.relpath(_faltante, _proj)
    _presente_rel = os.path.relpath(_presente, _proj)
    _itens = [{"destino": _faltante, "estado": "falta"},
              {"destino": _presente, "estado": "editada"}]
    _devidos = _settings.hooks_devidos(_proj, _itens)
    conferir("hooks_devidos: peça falta não entra na fiação do settings",
             not any(d[1] == _faltante_rel for d in _devidos))
    conferir("hooks_devidos: peça presente no grupo parado continua devida",
             any(d[1] == _presente_rel for d in _devidos))
    _itens[0]["estado"] = "ok"
    _devidos = _settings.hooks_devidos(_proj, _itens)
    conferir("hooks_devidos: a peça que deixou de faltar entra na próxima execução",
             any(d[1] == _faltante_rel for d in _devidos))

# --- hooks_orfaos: acusa só o comando que barra, o do formato antigo que cita peça fora ---
with tempfile.TemporaryDirectory() as _tp:
    _proj = os.path.join(_tp, "p")
    os.makedirs(os.path.join(_proj, ".claude", "hooks"))
    _ant = 'python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/aviso-lote.py"'
    _novo = '[ -f "$CLAUDE_PROJECT_DIR/.claude/hooks/aviso-lote.py" ] || exit 0; ' + _ant
    _item = lambda estado: [{"destino": os.path.join(_proj, ".claude", "hooks", "aviso-lote.py"), "estado": estado}]
    _cfg = lambda cmd, status=None: json.dumps({"hooks": {"PostToolBatch": [{"hooks": [{"type": "command", "command": cmd}]}]},
                                                **({"statusLine": {"type": "command", "command": status}} if status else {})})
    escrever(os.path.join(_proj, ".claude", "settings.json"), _cfg(_ant))
    conferir("hooks_orfaos: o comando antigo que cita peça fora é acusado, com evento e peça",
             _settings.hooks_orfaos(_proj, _item("fora")) == [("PostToolBatch", _ant, ".claude/hooks/aviso-lote.py")])
    conferir("hooks_orfaos: o arquivo que falta no disco não conta, nem o que tem edição ou está em dia",
             all(_settings.hooks_orfaos(_proj, _item(e)) == [] for e in ("falta", "editada", "defasada", "ok", "sobra")))
    escrever(os.path.join(_proj, ".claude", "settings.json"), _cfg(_novo))
    conferir("hooks_orfaos: o comando novo, que confere a peça, não é acusado, nem com a peça fora",
             _settings.hooks_orfaos(_proj, _item("fora")) == [])
    escrever(os.path.join(_proj, ".claude", "settings.json"), _cfg(_novo, 'python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/aviso-lote.py"'))
    conferir("hooks_orfaos: o statusLine no formato antigo é acusado, com evento None",
             _settings.hooks_orfaos(_proj, _item("fora")) == [(None, 'python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/aviso-lote.py"',
                                                               ".claude/hooks/aviso-lote.py")])
    escrever(os.path.join(_proj, ".claude", "settings.json"), _cfg(_ant))
    conferir("hooks_orfaos: o comando antigo de peça dentro segue reconhecido na fiação, sem trocar",
             _settings.hooks_orfaos(_proj, _item("ok")) == [] and not any(d[1] == ".claude/hooks/aviso-lote.py"
                                                                           for d in _settings.hooks_devidos(_proj, _item("ok"))
                                                                           if d[0] == "PostToolBatch"))

print(f"settings: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
