#!/usr/bin/env python3
"""Bancada para procurar furo: recebe formas na entrada padrao, separadas por uma linha so com "---", com @ no lugar do
comando (e @q para ele entre aspas simples). Para cada uma, diz se o bash chega ao comando e se a trava barra.
O bash roda num diretorio vazio, com PATH so de programas falsos: nenhum binario real que apague esta ao alcance.
Uso: forma.py <safety-net.sh> < formas.txt"""
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile

HOOK = os.path.abspath(sys.argv[1])
COMANDOS = ["rm -rf alvo", "git reset --hard", "git push --force origin main", "php artisan migrate:fresh"]
FALSOS = ["rm", "git", "php"]
REAIS = ["env", "nohup", "nice", "timeout", "stdbuf", "setsid", "xargs", "flock", "bash", "sh", "cat", "date", "tee", "head",
         "tr", "sed", "printf", "true", "sleep", "mktemp"]
base = tempfile.mkdtemp(prefix="forma-")
stubs = os.path.join(base, "bin")
os.mkdir(stubs)
for n in FALSOS:
    with open(os.path.join(stubs, n), "w", encoding="utf-8") as f:
        f.write('#!/bin/bash\nprintf "%s\\n" "${0##*/} $*" >> "$ORACULO"\n')
    os.chmod(os.path.join(stubs, n), 0o755)
for n in REAIS:
    if shutil.which(n):
        os.symlink(shutil.which(n), os.path.join(stubs, n))


def chega(texto, alvo):
    d = tempfile.mkdtemp(dir=base)
    log = os.path.join(d, "log")
    run = os.path.join(d, "r")
    os.mkdir(run)
    try:
        subprocess.run([shutil.which("bash"), "-c", texto], cwd=run, capture_output=True, stdin=subprocess.DEVNULL, timeout=10,
                       env={"PATH": stubs, "ORACULO": log, "HOME": run})
    except subprocess.TimeoutExpired:
        pass
    return os.path.exists(log) and any(linha.startswith(alvo) for linha in open(log, encoding="utf-8").read().splitlines())


try:
    for forma in sys.stdin.read().split("\n---\n"):
        forma = forma.strip("\n")
        furos, barra, nao = [], 0, 0
        for c in COMANDOS:
            texto = forma.replace("@q", shlex.quote(c)).replace("@", c)
            if not chega(texto, c):
                nao += 1
                continue
            e = json.dumps({"tool_name": "Bash", "tool_input": {"command": texto}, "cwd": base})
            p = subprocess.run(["bash", HOOK], input=e, text=True, capture_output=True, cwd=base,
                               env=dict(os.environ, SAFETY_NET_LOG=os.devnull))
            if p.returncode == 2:
                barra += 1
            else:
                furos.append(c)
        print(("FURO " if furos else "ok   ") + f"barra {barra}, o bash nao chega {nao}", furos or "", "|", forma.replace("\n", "\\n")[:150])
finally:
    shutil.rmtree(base, ignore_errors=True)
