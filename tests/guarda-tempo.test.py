#!/usr/bin/env python3
"""Harness do tempo da busca recursiva (T-2412): a guarda, como processo, pela entrada, no `grep -r SENHA .` de uma pasta
de 10 mil arquivos.

Mede a mediana de 20 chamadas (`python3 -I -B guarda.py`, com o JSON do hook na entrada padrão) e confere que fica abaixo
do teto de 60 ms do AC-2409, que não se afrouxa. Depois põe um `.env` no fundo da pasta: a busca tem de barrar, e sem ele
tem de passar. As pastas de prova ficam em tempfile e saem no fim.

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
TETO_MS = 60                                    # o teto de tempo do AC-2409; não se afrouxa
RAIZ = tempfile.mkdtemp(prefix="guarda-tempo-")
GRANDE = os.path.join(RAIZ, "grande")
casos = []


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


def hook_claude(comando, cwd):
    """O JSON que o Claude Code manda ao PreToolUse."""
    return json.dumps({"session_id": "prova", "hook_event_name": "PreToolUse", "tool_name": "Bash",
                       "tool_input": {"command": comando}, "cwd": cwd})


def guarda(entrada, cwd):
    """Roda a guarda como processo, do jeito que a trava roda."""
    return subprocess.run(["python3", "-I", "-B", GUARDA], input=entrada, cwd=cwd, capture_output=True, encoding="utf-8")


def mediana_ms(entrada, cwd, n=20):
    """A mediana de n chamadas, em milissegundos, e os códigos de saída."""
    tempos, codigos = [], set()
    for _ in range(n):
        inicio = time.perf_counter()
        codigos.add(guarda(entrada, cwd).returncode)
        tempos.append((time.perf_counter() - inicio) * 1000)
    return statistics.median(tempos), codigos


# 100 pastas de 100 arquivos: 10 mil arquivos, sem segredo
for d in range(100):
    os.makedirs(os.path.join(GRANDE, "d%d" % d))
    for f in range(100):
        open(os.path.join(GRANDE, "d%d" % d, "f%d.txt" % f), "w").close()

ENTRADA = hook_claude("grep -r SENHA .", GRANDE)
mediana, codigos = mediana_ms(ENTRADA, GRANDE)
conferir("grep -r SENHA . numa pasta de 10 mil arquivos sem .env: mediana de 20 chamadas abaixo de %d ms, passa (%.1f ms)"
         % (TETO_MS, mediana), mediana < TETO_MS and codigos == {0})
print("  mediana grep -r SENHA . (10 mil arquivos, sem .env): %.1f ms" % mediana)

FUNDO = os.path.join(GRANDE, "d99", ".env")
open(FUNDO, "w").close()
com = guarda(ENTRADA, GRANDE)
conferir("com o .env no fundo da pasta grande, a busca barra: sai 2 com a mensagem na saída de erro",
         com.returncode == 2 and com.stderr.startswith("safety-net: comando bloqueado\n") and com.stdout == "")
os.remove(FUNDO)
sem = guarda(ENTRADA, GRANDE)
conferir("sem o .env, a mesma busca passa: sai 0 e não diz nada", sem.returncode == 0 and sem.stderr == "")

shutil.rmtree(RAIZ, ignore_errors=True)
falhas = [n for n, ok in casos if not ok]
for n, ok in casos:
    print(("ok     " if ok else "FALHA  ") + n)
print("guarda-tempo: %d caso(s), %d falha(s)" % (len(casos), len(falhas)))
sys.exit(1 if falhas else 0)
