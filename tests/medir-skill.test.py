#!/usr/bin/env python3
"""A linha SKILLS do medir-consumo.py: conta as cargas pela ferramenta Skill, por skill, na principal e
nos subagentes, e nunca um Read de SKILL.md.

Monta uma transcricao sintetica num diretorio temporario (a sessao principal e um subagente em
<sessao>/subagents/), aponta o medidor para ela e confere a contagem e a linha impressa. Sem carga, a
linha sai com 0; no opencode, que nao mede a ferramenta Skill, a linha nao sai.
"""
import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(AQUI)

falhas = []


def conferir(nome, ok, detalhe=None):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)
        if detalhe:
            print("         " + str(detalhe))


def carregar():
    spec = importlib.util.spec_from_file_location("medir_consumo", os.path.join(KIT, "pecas", "claude", "medir-consumo.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def resposta(mid, blocos, lateral=False):
    """Uma linha de assistant com usage: a chamada conta, e os blocos entram no contexto dela."""
    return {"type": "assistant", "timestamp": "2026-12-10T10:00:00Z", "isSidechain": lateral,
            "message": {"id": mid, "model": "modelo-de-teste", "content": blocos,
                        "usage": {"input_tokens": 100, "cache_read_input_tokens": 1000,
                                  "cache_creation_input_tokens": 0, "output_tokens": 10}}}


def skill(tid, nome):
    return {"type": "tool_use", "id": tid, "name": "Skill", "input": {"skill": nome}}


def gravar(caminho, linhas):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        for o in linhas:
            f.write(json.dumps(o) + "\n")


def medir(m, base):
    m.DIR = m.DIR_ANTIGO = base
    d = m.medir_claude("0000-00-00")
    saida = io.StringIO()
    with contextlib.redirect_stdout(saida):
        m.resumir("Claude Code", d, None)
    return d, [l for l in saida.getvalue().splitlines() if l.startswith("SKILLS")]


m = carregar()

with tempfile.TemporaryDirectory() as tmp:
    base = os.path.join(tmp, "com-carga")
    sessao = "11111111-aaaa-bbbb-cccc-000000000000"
    # Principal: duas cargas (claude-api e docs), a de claude-api repetida em outra linha da mesma
    # resposta, como o transcript grava; e um Read de SKILL.md, que nao e carga pela ferramenta
    principal = [
        resposta("msg_1", [skill("tu_1", "claude-api")]),
        resposta("msg_1", [skill("tu_1", "claude-api")]),
        resposta("msg_2", [skill("tu_2", "anthropic-skills:docs")]),
        resposta("msg_3", [{"type": "tool_use", "id": "tu_3", "name": "Read",
                             "input": {"file_path": "/x/.claude/skills/spec/SKILL.md"}}]),
    ]
    gravar(os.path.join(base, sessao + ".jsonl"), principal)
    sub = os.path.join(base, sessao, "subagents", "agent-abc.jsonl")
    gravar(sub, [resposta("msg_4", [skill("tu_4", "claude-api")], lateral=True)])
    with open(sub[: -len(".jsonl")] + ".meta.json", "w", encoding="utf-8") as f:
        json.dump({"agentType": "pleno"}, f)

    d, linhas = medir(m, base)
    esperado = {("claude-api", "principal"): 1, ("claude-api", "subagentes"): 1,
                ("anthropic-skills:docs", "principal"): 1}
    conferir("conta a ferramenta Skill por skill e por grupo, sem repetir o bloco", dict(d["skills"]) == esperado,
             dict(d["skills"]))
    conferir("o Read de SKILL.md nao conta como carga", "SKILL.md" not in json.dumps(list(d["skills"])))
    linha = ("SKILLS 3 cargas pela ferramenta Skill (principal 2, subagentes 1): "
             "claude-api 2 (principal 1, subagentes 1) | anthropic-skills:docs 1 (principal 1)")
    conferir("a linha SKILLS sai uma vez, com o total, a divisao e cada skill", linhas == [linha], linhas)

    # Sem nenhuma carga: a linha sai com 0, para nao se confundir com o runtime que nao mede
    base0 = os.path.join(tmp, "sem-carga")
    gravar(os.path.join(base0, sessao + ".jsonl"), [principal[3]])
    d0, linhas0 = medir(m, base0)
    conferir("sem carga, a contagem e vazia", not d0["skills"], dict(d0["skills"]))
    conferir("sem carga, a linha SKILLS diz 0", linhas0 == ["SKILLS 0 cargas pela ferramenta Skill"], linhas0)

# O opencode nao mede a ferramenta Skill: a linha nao sai, em vez de um 0 que seria falso
d_oc = m.novo("bytes gravados por tipo de parte")
m.contar(d_oc, "modelo-de-teste", 1000, 0, 100, 10, "sessao01", False, "build", 0.0)
saida = io.StringIO()
with contextlib.redirect_stdout(saida):
    m.resumir("opencode", d_oc, None)
conferir("no runtime que nao mede, a linha SKILLS nao sai", "SKILLS" not in saida.getvalue())

if falhas:
    print(f"medir-skill: {len(falhas)} FALHA(s)")
    sys.exit(1)
print("medir-skill: todos verdes")
