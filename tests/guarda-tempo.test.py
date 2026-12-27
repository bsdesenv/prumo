#!/usr/bin/env python3
"""Harness do tempo da guarda (AC-2409): a guarda, como processo, pela entrada, contra o Python vazio da mesma máquina.

Cada caso alterna 20 chamadas da guarda (`python3 -I -B guarda.py`, com o JSON do hook na entrada padrão) com 20 do Python
vazio (`python3 -I -B -c pass`), na mesma rodada, e a mediana da guarda tem de ficar até 6x a mediana do vazio: os três
comandos de tempo e o `grep -r SENHA .` numa pasta de 10 mil arquivos, com e sem o `.env`. O teste imprime os ms e a razão de
cada caso. O teto não muda para uma máquina passar: as medidas voltam ao dono. As pastas de prova ficam em tempfile e saem no
fim.

Uso:  python3 tests/guarda-tempo.test.py   (de qualquer diretório)
"""
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True                  # rodar o teste não pode deixar __pycache__ no pacote

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUARDA = os.path.join(KIT, "pecas", "claude", "hooks", "guarda", "guarda.py")
RAZAO = 6                                       # o teto do AC-2409: vezes a mediana do Python vazio
CHAMADAS = 20
RAIZ = tempfile.mkdtemp(prefix="guarda-tempo-")
casos = []


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


def hook_claude(comando, cwd):
    """O JSON que o Claude Code manda ao PreToolUse."""
    return json.dumps({"session_id": "prova", "hook_event_name": "PreToolUse", "tool_name": "Bash",
                       "tool_input": {"command": comando}, "cwd": cwd})


def cronometrar(args, entrada, cwd):
    """(milissegundos, processo terminado) de uma chamada."""
    inicio = time.perf_counter()
    processo = subprocess.run(["python3", "-I", "-B", *args], input=entrada, cwd=cwd, capture_output=True, encoding="utf-8")
    return (time.perf_counter() - inicio) * 1000, processo


def medir(rotulo, comando, cwd, quer):
    """A razão entre as medianas, com a guarda e o vazio alternados; confere o teto e o código de saída. Devolve a guarda."""
    entrada = hook_claude(comando, cwd)
    da_guarda, do_vazio, codigos = [], [], set()
    for _ in range(CHAMADAS):
        ms, processo = cronometrar([GUARDA], entrada, cwd)
        da_guarda.append(ms)
        codigos.add(processo.returncode)
        do_vazio.append(cronometrar(["-c", "pass"], entrada, cwd)[0])
    guarda, vazio = statistics.median(da_guarda), statistics.median(do_vazio)
    medida = "guarda %.1f ms, vazio %.1f ms, razão %.2f" % (guarda, vazio, guarda / vazio)
    print("  %-52s %s" % (rotulo, medida))
    conferir("%s: razão até %dx e sai %d (%s; saiu %s)" % (rotulo, RAZAO, quer, medida, sorted(codigos)),
             guarda / vazio <= RAZAO and codigos == {quer})
    return processo


# os três comandos de tempo, numa pasta pequena sem segredo
LIMPA = os.path.join(RAIZ, "limpa")
for arquivo in ("README.md", ".env.example", "src/app.php", ".git/objects/ab/cd"):
    os.makedirs(os.path.dirname(os.path.join(LIMPA, arquivo)), exist_ok=True)
    open(os.path.join(LIMPA, arquivo), "w").close()
for comando in ("npm test", "git status && git log -3", "docker compose exec app test -f .env"):
    medir(comando, comando, LIMPA, 0)

# o que o destrutivo barra paga a leitura dos dois juízes e das regras
medir("git push origin +main", "git push origin +main", LIMPA, 2)

# a busca recursiva em 10 mil arquivos: 100 pastas de 100
GRANDE = os.path.join(RAIZ, "grande")
for d in range(100):
    os.makedirs(os.path.join(GRANDE, "d%d" % d))
    for f in range(100):
        open(os.path.join(GRANDE, "d%d" % d, "f%d.txt" % f), "w").close()
sem = medir("grep -r SENHA . (10 mil arquivos, sem .env)", "grep -r SENHA .", GRANDE, 0)
conferir("sem o .env, a mesma busca passa e não diz nada, nem na saída de erro nem na padrão",
         sem.stderr == "" and sem.stdout == "")
open(os.path.join(GRANDE, "d99", ".env"), "w").close()
com = medir("grep -r SENHA . (10 mil arquivos, com .env)", "grep -r SENHA .", GRANDE, 2)
conferir("com o .env no fundo, o bloqueio sai com a mensagem na saída de erro e nada na padrão",
         com.stderr.startswith("safety-net: comando bloqueado\n") and com.stdout == "")

shutil.rmtree(RAIZ, ignore_errors=True)
falhas = [n for n, ok in casos if not ok]
for n, ok in casos:
    print(("ok     " if ok else "FALHA  ") + n)
print("guarda-tempo: %d caso(s), %d falha(s)" % (len(casos), len(falhas)))
sys.exit(1 if falhas else 0)
