#!/usr/bin/env python3
"""Harness do instalador/borda/settings.py: o allow que o settings.json do projeto deve ao do kit.

Prova que a instância presente, com o opcional sem resposta, deve o allow, e que a de opcional desligado,
com o arquivo no disco, não deve. O kit da carga é o deste repositório, e a peça desligada vem das respostas.
"""
import json
import os
import re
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
             any(d == _tpl for _, d, _ in _settings.allows_devidos(_proj, [], {})))
    conferir("allows_devidos: instância de opcional desligado, com o arquivo no disco, não deve o allow",
             not any(d == _tpl for _, d, _ in _settings.allows_devidos(_proj, [], {"opcionais": {"verificar-template": False}})))

# --- o ambiente à parte: os quatro comandos do dia a dia sem pedir licença; o remoto e o --aceitar pedem a pessoa ---
with open(os.path.join(AQUI, "pecas", "claude", "settings.json"), encoding="utf-8") as f:
    _allow = json.load(f)["permissions"]["allow"]
_npx = "npx @bsdesenv/prumo ambiente "
conferir("allow do kit: do ambiente, só receber, salvar, enviar e estado, o comando exato",
         sorted(r for r in _allow if "ambiente" in r)
         == sorted("Bash(%s%s)" % (_npx, c) for c in ("receber", "salvar", "enviar", "estado")))
with open(os.path.join(AQUI, "COMO-REPLICAR.md"), encoding="utf-8") as f:
    _bloco = re.search(r"^```markdown\n(## Ambiente à parte\n.*?)^```$", f.read(), re.M | re.S)
_citados = set(re.findall("`(%s[^`]+)`" % _npx, _bloco.group(1) if _bloco else ""))
conferir("todo comando que o bloco do Passo 8 manda rodar está no allow",
         len(_citados) == 3 and all("Bash(%s)" % c in _allow for c in _citados))

# quem instalou antes e tem grupo à parte recebe os quatro pelo atualizar, e a escolha que o projeto já fez fica
with tempfile.TemporaryDirectory() as _tp:
    _proj = os.path.join(_tp, "p")
    _cfg = os.path.join(_proj, ".claude", "settings.json")
    _destinos = {"git": {"destinos": {"planos": "aparte"}}}
    _do_ambiente = lambda respostas=_destinos: [r for r, _, _ in _settings.allows_devidos(_proj, [], respostas)
                                                if "ambiente" in r]
    escrever(_cfg, json.dumps({"permissions": {"allow": []}}))
    conferir("allows_devidos: o projeto à parte sem as regras do ambiente deve as quatro", len(_do_ambiente()) == 4)
    conferir("allows_devidos: sem grupo à parte, nenhuma regra do ambiente",
             all(_do_ambiente(r) == [] for r in ({}, {"git": {"destinos": {"planos": "maquina"}}}, {"git": "x"})))
    escrever(_cfg, json.dumps({"permissions": {"allow": ["Bash(%sreceber)" % _npx], "ask": ["Bash(%senviar)" % _npx]}}))
    conferir("allows_devidos: a que o projeto já tem, no allow ou no ask, não é devida",
             sorted(_do_ambiente()) == ["Bash(%sestado)" % _npx, "Bash(%ssalvar)" % _npx])

# --- o aviso do painel chega a quem já tinha o settings.json: o atualizar o liga nos dois eventos, com o prazo ---
with tempfile.TemporaryDirectory() as _tp:
    _proj = os.path.join(_tp, "p")
    _peca = os.path.join(_proj, ".claude", "hooks", "aviso-painel.sh")
    escrever(_peca, "#!/bin/sh\n")
    _cfg = os.path.join(_proj, ".claude", "settings.json")
    with open(os.path.join(AQUI, "pecas", "claude", "settings.json"), encoding="utf-8") as f:
        _antigo = json.load(f)
    for _grupos in _antigo["hooks"].values():
        for _grupo in _grupos:
            _grupo["hooks"] = [h for h in _grupo["hooks"] if "aviso-painel" not in h["command"]]
    escrever(_cfg, json.dumps(_antigo, indent=2, ensure_ascii=False) + "\n")
    _devidos = _settings.hooks_devidos(_proj, [{"destino": _peca, "estado": "ok"}])
    _settings.aplicar_hooks(_proj, _settings.detectar_hooks(_proj, _devidos))
    with open(_cfg, encoding="utf-8") as f:
        _ligados = [(ev, g.get("matcher", ""), h.get("timeout")) for ev, gs in json.load(f)["hooks"].items()
                    for g in gs for h in g["hooks"] if "aviso-painel" in h["command"]]
    conferir("o atualizar liga o aviso-painel em PreToolUse Agent|Task e em Stop, com timeout 5",
             sorted(_ligados) == [("PreToolUse", "Agent|Task", 5), ("Stop", "", 5)])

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

# --- o deny das peças da trava: quem já tem o settings.json recebe as seis; o que o projeto tirou do deny do kit não volta ---
SEIS = ["Edit(**/.claude/guarda.json)", "Edit(**/.claude/hooks/guarda/**)", "Edit(**/.claude/hooks/safety-net.sh)",
        "Edit(**/.claude/hooks/trava-*.py)", "Edit(**/.claude/hooks/prumo_frente/**)", "Edit(**/.opencode/plugins/safety-net.js)"]
with tempfile.TemporaryDirectory() as _tp:
    _proj = os.path.join(_tp, "p")
    _cfg = os.path.join(_proj, ".claude", "settings.json")
    _do_deny = lambda: sorted(r for r, _, lista in _settings.allows_devidos(_proj, [], {}) if lista == "deny")
    escrever(_cfg, json.dumps({"permissions": {"deny": ["Read(**/vendor/**)"]}}))
    conferir("o deny das peças chega a quem já tem o settings.json", _do_deny() == sorted(SEIS))
    escrever(_cfg, json.dumps({"permissions": {"deny": []}}))
    conferir("o deny que o projeto tirou não volta", _do_deny() == sorted(SEIS))
    escrever(_cfg, json.dumps({"permissions": {"deny": ["Edit(**/.claude/**)"]}}))
    conferir("o deny que o projeto já cobre não se repõe", _do_deny() == ["Edit(**/.opencode/plugins/safety-net.js)"])

# --- o deny do *.env: a linha chega a quem manteve a do .env, e só a ele ---
with tempfile.TemporaryDirectory() as _tp:
    _proj = os.path.join(_tp, "p")
    _cfg = os.path.join(_proj, ".claude", "settings.json")
    _do_env = lambda: sorted(r for r, _, lista in _settings.allows_devidos(_proj, [], {})
                             if lista == "deny" and r in ("Read(**/*.env)", "Edit(**/*.env)"))
    escrever(_cfg, json.dumps({"permissions": {"deny": ["Read(**/.env*)", "Edit(**/.env*)"]}}))
    _com_as_duas = _do_env()
    escrever(_cfg, json.dumps({"permissions": {"deny": ["Read(**/vendor/**)"]}}))
    _sem_nenhuma = _do_env()
    escrever(_cfg, json.dumps({"permissions": {"deny": ["Read(**/.env*)", "Edit(**/.env*)", "Edit(**/*.env)"]}}))
    _ja_tem_edit = _do_env()
    conferir("o deny do *.env chega a quem manteve o do .env, e só a ele",
             _com_as_duas == ["Edit(**/*.env)", "Read(**/*.env)"] and _sem_nenhuma == []
             and _ja_tem_edit == ["Read(**/*.env)"])

# --- env_devido: a espera do limite. As três chaves que faltam entram; a que o projeto tem, com qualquer valor, é dele ---
ESPERA = {"CLAUDE_CODE_RETRY_WATCHDOG": "1", "CLAUDE_CODE_RETRY_WATCHDOG_MAX_USAGE_LIMIT_WAIT_MS": "19800000",
          "CLAUDE_CODE_RETRY_WATCHDOG_USAGE_LIMIT_RECHECK_MS": "600000"}


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


with tempfile.TemporaryDirectory() as _tp:
    _proj = os.path.join(_tp, "p")
    _cfg = os.path.join(_proj, ".claude", "settings.json")
    escrever(_cfg, json.dumps({"env": {"BASH_MAX_OUTPUT_LENGTH": "15000"}}, indent=2) + "\n")
    _devidos = _settings.env_devido(_proj)
    _linhas, _pendentes = _settings.ligar_env(_proj, _devidos, True)
    conferir("env_devido: as três chaves que faltam entram",
             dict(_devidos) == ESPERA and _pendentes == [] and json.loads(ler(_cfg))["env"] == {**ESPERA, "BASH_MAX_OUTPUT_LENGTH": "15000"})
    escrever(_cfg, json.dumps({"env": {"CLAUDE_CODE_RETRY_WATCHDOG": "0"}}, indent=2) + "\n")
    _devidos = _settings.env_devido(_proj)
    _settings.ligar_env(_proj, _devidos, True)
    conferir("env_devido: a chave do projeto fica com o valor dele",
             dict(_devidos) == {k: v for k, v in ESPERA.items() if k != "CLAUDE_CODE_RETRY_WATCHDOG"}
             and json.loads(ler(_cfg))["env"] == {"CLAUDE_CODE_RETRY_WATCHDOG": "0", **{k: v for k, v in ESPERA.items() if k != "CLAUDE_CODE_RETRY_WATCHDOG"}})
    # as três com valor próprio ficam, e não só a primeira
    _tres = {"CLAUDE_CODE_RETRY_WATCHDOG": "0", "CLAUDE_CODE_RETRY_WATCHDOG_MAX_USAGE_LIMIT_WAIT_MS": "1",
             "CLAUDE_CODE_RETRY_WATCHDOG_USAGE_LIMIT_RECHECK_MS": "2"}
    escrever(_cfg, json.dumps({"env": _tres}, indent=2) + "\n")
    _devidos = _settings.env_devido(_proj)
    _settings.ligar_env(_proj, _devidos, True)
    conferir("env_devido: as três chaves com valor do projeto ficam, e nenhuma volta ao valor do kit",
             dict(_devidos) == {} and json.loads(ler(_cfg))["env"] == _tres)
    _antes = json.dumps({"env": {"BASH_MAX_OUTPUT_LENGTH": "15000"}}, indent=4) + "\n"
    escrever(_cfg, _antes)
    _linhas, _pendentes = _settings.ligar_env(_proj, _settings.env_devido(_proj), True)
    conferir("env_devido: formato próprio vira trecho a colar",
             ler(_cfg) == _antes and len(_pendentes) == 3
             and all(any(f"colar em env: {json.dumps(k)}: {json.dumps(v)}" in linha for linha in _linhas) for k, v in ESPERA.items()))
    escrever(_cfg, json.dumps({"permissions": {"allow": []}}, indent=2) + "\n")
    _settings.ligar_env(_proj, _settings.env_devido(_proj), True)
    conferir("env_devido: env ausente nasce com as três", json.loads(ler(_cfg)) == {"permissions": {"allow": []}, "env": ESPERA})
    _antes = json.dumps({"env": ["BASH_MAX_OUTPUT_LENGTH"]}, indent=2) + "\n"
    escrever(_cfg, _antes)
    _linhas, _pendentes = _settings.ligar_env(_proj, _settings.env_devido(_proj), True)
    conferir("env_devido: env que não é objeto vira pendência", ler(_cfg) == _antes and len(_linhas) == 3 and len(_pendentes) == 3)

with tempfile.TemporaryDirectory() as _tp:
    _kit, _proj = os.path.join(_tp, "kit"), os.path.join(_tp, "p")
    escrever(os.path.join(_kit, "pecas", "claude", "settings.json"), json.dumps({"permissions": {"allow": []}}) + "\n")
    escrever(os.path.join(_proj, ".claude", "settings.json"), "{}\n")
    fonte.usar(_kit)
    _sem_env = _settings.env_devido(_proj)
    fonte.usar(AQUI)
    conferir("env_devido: kit sem env não deve nada", _sem_env == [])

print(f"settings: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
