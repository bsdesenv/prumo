#!/usr/bin/env python3
"""Os comandos do item 7 do roteiro dão, num projeto instalado, as saídas que o item diz.

Instala o kit só com cada assistente, tira o bloco do COMO-REPLICAR.md, roda linha por linha e confere
também que a trava do projeto deixa o assistente digitar cada uma. A documentação repete o mesmo bloco.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
FALHAS = []


def conferir(nome, ok, detalhe=""):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        FALHAS.append(nome)
        if detalhe:
            print("       " + detalhe.strip().replace("\n", "\n       ")[-600:])


def ler(rel):
    with open(os.path.join(AQUI, rel), encoding="utf-8") as f:
        return f.read()


item = re.search(r"(?ms)^7\. \*\*Travas testadas:\*\*(.*?)^8\. ", ler("COMO-REPLICAR.md"))
bloco = re.search(r"(?ms)^ *```sh\n(.*?)^ *```", item.group(1) if item else "")
LINHAS = [ln.strip() for ln in bloco.group(1).splitlines()] if bloco else []
conferir("o item 7 tem um bloco de quatro comandos", len(LINHAS) == 4)
doc = ler("docs/DOCUMENTACAO.md").splitlines()
conferir("a seção 5.5 da documentação repete os mesmos comandos", all(ln in doc for ln in LINHAS))

LIGA = {"claude": ".claude/settings.json", "opencode": ".opencode/plugins/safety-net.js"}
for runtime in ("claude", "opencode") if len(LINHAS) == 4 else ():
    with tempfile.TemporaryDirectory() as base:
        proj = os.path.join(os.path.realpath(base), "p")
        cfg = os.path.join(base, "gitconfig")
        open(cfg, "w").close()
        env = {**os.environ, "HOME": base, "GIT_CONFIG_GLOBAL": cfg, "GIT_CONFIG_NOSYSTEM": "1",
               "PRUMO_SEM_DETECCAO": "1"}
        subprocess.run(["git", "init", "-q", proj], env=env, check=True, capture_output=True)
        r = subprocess.run([sys.executable, os.path.join(AQUI, "instalar.py"), "--projeto", proj, "--runtimes",
                            runtime, "--ignorar", "nao", "--versionar", "nenhum", "--trava", "nao",
                            "--sem-perguntas"], env=env, capture_output=True, text=True, cwd=proj,
                           stdin=subprocess.DEVNULL)
        conferir(f"{runtime}: o preparo instalou", r.returncode == 0, r.stdout + r.stderr)

        def rodar(comando):
            return subprocess.run(["sh", "-c", comando], cwd=proj, env=env, capture_output=True, text=True,
                                  stdin=subprocess.DEVNULL, timeout=120)

        inicio = time.monotonic()
        liga, barra, passa, outras = [rodar(ln) for ln in LINHAS]
        gasto = time.monotonic() - inicio
        conferir(f"{runtime}: o primeiro mostra o que liga a trava", LIGA[runtime] in liga.stdout.split(),
                 liga.stdout)
        conferir(f"{runtime}: o segundo é barrado, saída 2, pela lista de arquivo intocável",
                 barra.stdout.strip() == "saída 2" and "arquivo intocavel" in barra.stderr,
                 barra.stdout + barra.stderr)
        conferir(f"{runtime}: o terceiro passa, saída 0", passa.stdout.strip() == "saída 0",
                 passa.stdout + passa.stderr)
        linhas = outras.stdout.splitlines()
        conferir(f"{runtime}: o quarto testa as travas instaladas, todas ok",
                 len(linhas) >= 2 and all(ln.endswith(" ok") for ln in linhas), outras.stdout)
        print(f"       {runtime}: os quatro em {gasto:.1f} s")
        for n, ln in enumerate(LINHAS, 1):
            hook = subprocess.run(["bash", os.path.join(proj, ".claude", "hooks", "safety-net.sh")], cwd=proj,
                                  env=env, capture_output=True, text=True, timeout=60,
                                  input=json.dumps({"tool_name": "Bash", "tool_input": {"command": ln},
                                                    "cwd": proj}))
            conferir(f"{runtime}: a trava deixa o assistente digitar o comando {n}", hook.returncode == 0,
                     hook.stderr)

print(f"roteiro-travas: {len(FALHAS)} falha(s)")
sys.exit(1 if FALHAS else 0)
