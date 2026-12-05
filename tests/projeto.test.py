#!/usr/bin/env python3
"""Harness do instalador/borda/projeto.py: o que o projeto tem para cada sinal valer.

Prova o `sinais`: a marca do Claude Code (o CLAUDE.md da raiz, ou arquivo sob .claude/ que nao seja de sinal
runtime nem artefato da trava), o runtime que so vale com a peca de runtime, e a resposta que vence a
deteccao. O kit da carga e o deste repositorio, pela `fonte.usar`, como o atualizar faz ao carregar.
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
from instalador.borda import projeto  # noqa: E402

fonte.usar(AQUI)  # o sinais lê o maquina.json do kit pela fonte.KIT, como o atualizar faz na carga
with open(os.path.join(AQUI, "maquina.json")) as f:
    reais = json.load(f)["pecas"]
TRAVA_RT = [p["destino"] for p in reais if p["sinal"] == "runtime" and p.get("trava")]
INST_RT = [".claude/settings.json", ".claude/hooks/safety-net.fixtures.txt"]

# Quem usa o Claude Code continua detectado: o CLAUDE.md da raiz, ou arquivo sob .claude/ que nao seja de sinal
# runtime nem artefato da trava, com marca do kit ou sem ela; o settings.json e a trava, de sinal runtime, nao contam
with tempfile.TemporaryDirectory() as t:
    sem_marca = os.path.join(t, "a")
    for d in INST_RT + TRAVA_RT + [".claude/hooks/safety-net.log", ".claude/hooks/__pycache__/x.pyc"]:
        escrever(os.path.join(sem_marca, d), "x\n")
    com_peca = os.path.join(t, "b")
    escrever(os.path.join(com_peca, ".claude/hooks/aviso-plano.py"), "x\n")
    do_time = os.path.join(t, "c")  # o clone do time: settings.json e commands/ no git, sem peca do kit
    escrever(os.path.join(do_time, ".claude/settings.json"), "{}\n")
    escrever(os.path.join(do_time, ".claude/commands/deploy.md"), "x\n")
    com_md = os.path.join(t, "d")
    escrever(os.path.join(com_md, "CLAUDE.md"), "x\n")
    escrever(os.path.join(com_md, INST_RT[0]), "{}\n")
    sn = {k: projeto.sinais(v, {}) for k, v in (("a", sem_marca), ("b", com_peca), ("c", do_time), ("d", com_md))}
    conferir("sinais: .claude/ so com o settings.json, a trava e os artefatos dela nao e Claude Code, e o runtime nao vale sem runtime",
             sn["a"]["claude"] is False and sn["a"]["runtime"] is False)
    conferir("sinais: o projeto que usa o Claude Code continua detectado, com marca do kit ou sem ela",
             sn["b"]["claude"] and sn["b"]["runtime"] and sn["c"]["claude"] and sn["c"]["runtime"])
    conferir("sinais: o CLAUDE.md da raiz marca o Claude", sn["d"]["claude"] and sn["d"]["runtime"])
    conferir("sinais: a resposta vence a deteccao, e runtime vale com qualquer um dos dois",
             projeto.sinais(sem_marca, {"runtimes": ["opencode"]}) == dict(sn["a"], opencode=True, runtime=True)
             and projeto.sinais(com_peca, {"runtimes": ["opencode"]})["claude"] is False
             and projeto.sinais(com_peca, {"runtimes": []})["runtime"] is False)


print(f"projeto: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
