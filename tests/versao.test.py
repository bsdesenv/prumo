#!/usr/bin/env python3
"""Prova a regra única da versão do kit (instalador/versao.py) e a ajuda do atualizar.

- Num clone, vale o git describe, também quando o package.json já traz a versão que não saiu.
- No pacote, sem .git, vale o version do package.json.
- Numa pasta dentro de outro repositório, o git não responde pelo kit: vale o package.json.
- O instalar, o atualizar e o remover não calculam versão por conta própria.
- `prumo atualizar --help` se apresenta pelo nome do comando, com acento.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KIT)
from instalador import versao  # noqa: E402

FALHAS = []
TOTAL = 0
ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
           GIT_COMMITTER_EMAIL="t@t", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")


def conferir(nome, ok):
    global TOTAL
    TOTAL += 1
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        FALHAS.append(nome)


def git(pasta, *args):
    subprocess.run(["git", "-C", pasta, *args], check=True, capture_output=True, env=ENV)


def package(pasta, v):
    with open(os.path.join(pasta, "package.json"), "w", encoding="utf-8") as f:
        json.dump({"name": "x", "version": v}, f)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        clone = os.path.join(tmp, "clone")
        os.makedirs(clone)
        package(clone, "9.9.9")
        git(clone, "init", "-q")
        git(clone, "add", "-A")
        git(clone, "commit", "-qm", "um")
        git(clone, "tag", "v0.1.0")
        conferir("clone na tag: vale o describe, não o package.json",
                 versao.em_clone(clone) and versao.do_kit(clone) == "v0.1.0")
        with open(os.path.join(clone, "outro.txt"), "w", encoding="utf-8") as f:
            f.write("x\n")
        git(clone, "add", "-A")
        git(clone, "commit", "-qm", "dois")
        conferir("clone depois da tag: o describe diz o commit exato",
                 versao.do_kit(clone).startswith("v0.1.0-1-g"))

        pacote = os.path.join(tmp, "pacote")
        shutil.copytree(clone, pacote, ignore=shutil.ignore_patterns(".git"))
        conferir("pacote sem .git: vale o package.json",
                 not versao.em_clone(pacote) and versao.do_kit(pacote) == "v9.9.9")

        dentro = os.path.join(clone, "vendor", "kit")
        os.makedirs(dentro)
        package(dentro, "2.0.0")
        conferir("kit dentro de outro repositório: o git do outro não responde pelo kit",
                 not versao.em_clone(dentro) and versao.do_kit(dentro) == "v2.0.0")

        vazio = os.path.join(tmp, "vazio")
        os.makedirs(vazio)
        conferir("sem git e sem package.json: string vazia", versao.do_kit(vazio) == "")

    # Os três comandos usam a regra única: nenhum chama o git describe por conta própria
    proprios = [p for p in ("instalar.py", "atualizar.py", "remover.py")
                if "describe" in open(os.path.join(KIT, p), encoding="utf-8").read()]
    conferir("instalar, atualizar e remover não calculam a versão por conta própria", proprios == [])

    r = subprocess.run([sys.executable, os.path.join(KIT, "atualizar.py"), "--help"],
                       capture_output=True, text=True)
    conferir("atualizar --help se apresenta como prumo atualizar, com acento",
             r.returncode == 0 and r.stdout.startswith("Uso: ") and " atualizar [opções]" in r.stdout
             and "você editou" in r.stdout and "atualizar.py" not in r.stdout)

    print("versao: %d falha(s)   (%d ok)" % (len(FALHAS), TOTAL - len(FALHAS)))
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
