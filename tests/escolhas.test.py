#!/usr/bin/env python3
"""Harness do instalador/tela/escolhas.py: as escolhas da atualização num worktree, com a pergunta trocada.

Prova que a escolha nova de versionar é oferecida num worktree (o .git é arquivo), e que o instalar chamado
pelo atualizar recebe --pelo-atualizar. A pergunta de sim ou não e o subprocess são trocados no módulo
escolhas, e o kit da carga é o deste repositório.
"""
import os
import subprocess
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


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=cwd, check=True,
                   capture_output=True)


sys.path.insert(0, AQUI)
from instalador.borda import fonte  # noqa: E402
from instalador.tela import escolhas as _esc  # noqa: E402

fonte.usar(AQUI)  # o kit da carga: o atualizar faz o mesmo ao carregar, e o escolhas lê fonte.KIT

# --- escolhas: num worktree, o .git é arquivo, e a escolha nova de versionar sai igual ---
with tempfile.TemporaryDirectory() as _tw:
    _base = os.path.join(_tw, "base")
    os.makedirs(_base)
    git(_base, "init", "-q")
    git(_base, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--allow-empty", "-m", "i")
    _wt = os.path.join(_tw, "wt")
    git(_base, "worktree", "add", "-q", _wt, "-b", "ramo")
    _perguntas = []
    _sn = _esc.perguntar_sim_nao
    _esc.perguntar_sim_nao = lambda texto, padrao: _perguntas.append(texto) or False  # não: nada roda
    try:
        _esc.escolhas_na_atualizacao(_wt, {})
    finally:
        _esc.perguntar_sim_nao = _sn
    _chamadas = []
    _sn, _run = _esc.perguntar_sim_nao, _esc.subprocess.run
    _esc.perguntar_sim_nao = lambda texto, padrao: True
    _esc.subprocess.run = lambda cmd, *a, **k: _chamadas.append(cmd) if cmd[0] != "git" else _run(cmd, *a, **k)
    try:
        _esc.escolhas_na_atualizacao(_wt, {})
    finally:
        _esc.perguntar_sim_nao, _esc.subprocess.run = _sn, _run
    conferir("escolhas: o instalar chamado pelo atualizar recebe --pelo-atualizar, que cala a frase do agente",
             len(_chamadas) == 2 and all("--pelo-atualizar" in c for c in _chamadas))
    conferir("escolhas: num worktree, a escolha nova de versionar é oferecida",
             os.path.isfile(os.path.join(_wt, ".git")) and any(t.startswith("Escolha nova do kit: versionar") for t in _perguntas))

print(f"escolhas: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
