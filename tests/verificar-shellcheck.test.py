#!/usr/bin/env python3
"""Harness do verificar-shellcheck.py. Monta um repositorio temporario por caso, com um shellcheck falso no
PATH que imprime o json1 que o caso escolheu: assim roda sem o shellcheck instalado e sem tocar na base do kit.

Reprova: aviso novo que nao sai 1 com arquivo:linha, codigo e o que fazer; linha que so anda ou aviso que some
que nao sai 0; e a falta do shellcheck que nao sai 2.
Passa: a base gravada com o aviso de hoje (sai 0), e o aviso novo barrado logo depois da base.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(AQUI, "manutencao", "verificar-shellcheck.py")
FALSO = """#!/bin/sh
# shellcheck falso do harness: com --version, a versao; sem ela, o json1 que o caso deixou em FAKE_JSON.
if [ "$1" = "--version" ]; then
  echo "ShellCheck - shell script analysis tool"
  echo "version: 0.11.0"
  exit 0
fi
cat "$FAKE_JSON"
"""
CD = 'cd "$1"\n'
CORPO = "#!/bin/sh\n# teste\n" + CD + "echo ok\n"
MSG_CD = "Use 'cd ... || exit' or 'cd ... || return' in case cd fails."
MSG_ASPAS = "Double quote to prevent globbing and word splitting."
falhas = []


def conferir(nome, ok, detalhe=""):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)
        if detalhe:
            print("       " + detalhe)


def aviso(linha, codigo, mensagem):
    return {"file": "a.sh", "line": linha, "endLine": linha, "column": 1, "endColumn": 2,
            "level": "warning", "code": codigo, "message": mensagem}


def escrever(raiz, nome, texto):
    caminho = os.path.join(raiz, nome)
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


def json_de(caminho, comentarios):
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump({"comments": comentarios}, f)


def rodar(raiz, json_path, bin_dir, *args, path=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["PATH"] = path if path is not None else bin_dir + os.pathsep + os.environ.get("PATH", "")
    env["FAKE_JSON"] = json_path
    return subprocess.run([sys.executable, SCRIPT, "--raiz", raiz] + list(args), capture_output=True,
                          text=True, encoding="utf-8", errors="replace", env=env)


def main():
    tmp = tempfile.mkdtemp(prefix="verificar-shellcheck-")
    try:
        bin_dir = os.path.join(tmp, "bin")
        vazio = os.path.join(tmp, "vazio")
        os.makedirs(bin_dir)
        os.makedirs(vazio)
        falso = os.path.join(bin_dir, "shellcheck")
        with open(falso, "w", encoding="utf-8") as f:
            f.write(FALSO)
        os.chmod(falso, 0o755)
        json_path = os.path.join(tmp, "saida.json")
        raiz = os.path.join(tmp, "repo")
        os.makedirs(raiz)
        subprocess.run(["git", "-C", raiz, "init", "-q"], check=True)
        os.makedirs(os.path.join(raiz, "manutencao"))

        # Base de hoje: o aviso que ja existe vira a linha de base, e o relatorio dela sai 0.
        escrever(raiz, "a.sh", CORPO)
        subprocess.run(["git", "-C", raiz, "add", "-A"], check=True)
        json_de(json_path, [aviso(3, 2164, MSG_CD)])
        r = rodar(raiz, json_path, bin_dir, "--gravar")
        conferir("grava a base com a versao do shellcheck", r.returncode == 0 and os.path.exists(
            os.path.join(raiz, "manutencao", "shellcheck.base")) and "shellcheck 0.11.0" in open(
            os.path.join(raiz, "manutencao", "shellcheck.base"), encoding="utf-8").read(), r.stdout + r.stderr)
        r = rodar(raiz, json_path, bin_dir)
        conferir("a base de hoje sai 0", r.returncode == 0 and "nenhum aviso novo" in r.stdout, r.stdout + r.stderr)

        # Aviso novo: uma linha nova com SC2086 sai 1, com arquivo:linha, codigo e o que fazer.
        escrever(raiz, "a.sh", CORPO + "cp $1 $2\n")
        subprocess.run(["git", "-C", raiz, "add", "-A"], check=True)
        json_de(json_path, [aviso(3, 2164, MSG_CD), aviso(5, 2086, MSG_ASPAS)])
        r = rodar(raiz, json_path, bin_dir)
        conferir("aviso novo sai 1 com arquivo:linha e codigo", r.returncode == 1 and "a.sh:5: SC2086" in r.stdout,
                 r.stdout + r.stderr)
        conferir("aviso novo diz o que fazer", "disable=SCnnnn" in r.stdout and "Corrija" in r.stdout, r.stdout)
        conferir("aviso da base nao volta como novo", r.returncode == 1 and "a.sh:3" not in r.stdout, r.stdout)

        # Linha que so anda: duas linhas de comentario no topo empurram o aviso antigo; sai 0.
        escrever(raiz, "a.sh", "#!/bin/sh\n# teste\n# comentario novo\n# outro\n" + CD + "echo ok\n")
        subprocess.run(["git", "-C", raiz, "add", "-A"], check=True)
        json_de(json_path, [aviso(5, 2164, MSG_CD)])
        r = rodar(raiz, json_path, bin_dir)
        conferir("linha que so anda sai 0", r.returncode == 0 and "nenhum aviso novo" in r.stdout, r.stdout + r.stderr)

        # Aviso que some: sem nenhum aviso, sai 0 com a nota para enxugar a base.
        escrever(raiz, "a.sh", CORPO)
        json_de(json_path, [])
        r = rodar(raiz, json_path, bin_dir)
        conferir("aviso que some sai 0 com a nota", r.returncode == 0 and "sumiram" in r.stdout, r.stdout + r.stderr)

        # Sem shellcheck no PATH: sai 2 e diz como instalar.
        r = rodar(raiz, json_path, bin_dir, path=vazio)
        conferir("sem shellcheck sai 2", r.returncode == 2 and "não está no PATH" in r.stderr, r.stdout + r.stderr)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if falhas:
        print("verificar-shellcheck: %d falha(s)" % len(falhas))
        return 1
    print("verificar-shellcheck: ok, %d casos" % 8)
    return 0


if __name__ == "__main__":
    sys.exit(main())
