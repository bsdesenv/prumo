#!/usr/bin/env python3
"""Aviso de kit novo: hook SessionStart do Claude Code.
Por que existe: o projeto so atualiza quando alguem lembra, e a correcao que o kit ja fez continua
custando aqui. A versao instalada fica em spec/_fontes/kit.json, gravada pelo atualizar.py do kit
quando todas as copias diretas ficam em dia. Se a maior tag do kit e mais nova, o usuario ve uma
linha (systemMessage); o modelo nao recebe nada, porque a decisao de atualizar e do usuario.
O kit se acha por PRUMO; depois subindo a partir do projeto ate uma pasta com prumo/ (ou .prumo/)
dentro, que e o kit clonado na raiz da pasta dos projetos. Uma vez por dia busca as tags do remoto, com tempo curto e sem pedir senha:
sem isso, so saberia de versao nova quem fizesse git pull no kit. A marca da busca vai antes dela,
para remoto fora do ar nao atrasar toda abertura de sessao.
Projeto do npx (porta npm) nao tem kit clonado: ali a versao vem do registro do npm, perguntado uma vez
por dia e guardado na marca do git do projeto.
Avisa, nunca bloqueia: toda falha sai com 0 e em silencio.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time

VERSAO = re.compile(r"^v(\d+)\.(\d+)\.(\d+)")
DIA = 86400
PACOTE = "@bsdesenv/prumo"


def numero(versao):
    m = VERSAO.match(versao or "")
    return tuple(int(x) for x in m.groups()) if m else None


def achar_kit(proj):
    if os.environ.get("PRUMO"):
        return os.environ["PRUMO"]
    d = os.path.abspath(proj)
    while os.path.dirname(d) != d:
        d = os.path.dirname(d)
        for nome in ("prumo", ".prumo"):
            kit = os.path.join(d, nome)
            if os.path.isfile(os.path.join(kit, "COMO-REPLICAR.md")):
                return kit
    return None


def marca(repo):
    # O git devolve o caminho relativo ao repo; sem git, sai vazio.
    caminho = subprocess.run(["git", "-C", repo, "rev-parse", "--git-path", "prumo-busca"], capture_output=True,
                             text=True, timeout=5).stdout.strip()
    return os.path.join(repo, caminho) if caminho else ""


def recente(caminho):
    try:
        return time.time() - os.path.getmtime(caminho) < DIA
    except OSError:
        return False


def buscar_tags(kit):
    m = marca(kit)
    if not m or recente(m):
        return
    with open(m, "w", encoding="utf-8"):
        pass
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_SSH_COMMAND="ssh -o BatchMode=yes -o ConnectTimeout=3")
    try:
        subprocess.run(["git", "-C", kit, "fetch", "--tags", "--quiet"], capture_output=True, timeout=5, env=env)
    except subprocess.TimeoutExpired:
        pass


def aviso_npm(proj, gravado):
    # A marca vai antes da busca: registro fora do ar nao pode atrasar toda abertura de sessao.
    m = marca(proj)
    if not m:
        return
    if recente(m):
        with open(m, encoding="utf-8") as f:
            versao = f.read().strip()
    else:
        # Sem npm nao ha busca, e o dia nao deve ficar gasto por isso.
        if not shutil.which("npm"):
            return
        with open(m, "a", encoding="utf-8"):
            pass
        os.utime(m)
        try:
            r = subprocess.run(["npm", "view", PACOTE, "version"], capture_output=True, text=True, timeout=5,
                               cwd=proj, stdin=subprocess.DEVNULL,
                               env=dict(os.environ, npm_config_update_notifier="false"))
        except (OSError, subprocess.TimeoutExpired):
            return
        versao = r.stdout.strip()
        if r.returncode or numero("v" + versao) is None:
            return
        with open(m, "w", encoding="utf-8") as f:
            f.write(versao)
    avisar(gravado, "v" + versao, npm=True)


def avisar(gravado, ultima, npm=False):
    """Na porta npm não há kit clonado: o caminho é o comando do npx, e o CHANGELOG é o do pacote."""
    instalada = gravado.get("versao") or ""
    if numero(ultima) is None:
        return
    if numero(instalada) is None or numero(ultima) > numero(instalada):
        if npm:
            fixa = "npx %s@%s" % (PACOTE, ultima.lstrip("v"))
            como = (f"Para atualizar: {fixa} atualizar mostra o que muda, e {fixa} atualizar --aplicar "
                    f"aplica. O que mudou: o CHANGELOG.md do pacote, na pasta que {fixa} caminho mostra.")
        else:
            como = "O que mudou: CHANGELOG.md do kit. Para atualizar: ATUALIZAR.md do kit."
        print(json.dumps({"systemMessage": f"Kit {ultima} disponível; este projeto está em "
                                           f"{instalada or 'versão desconhecida'}. " + como}))


def main():
    proj = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    with open(os.path.join(proj, "spec", "_fontes", "kit.json"), encoding="utf-8") as f:
        gravado = json.load(f)
    kit = achar_kit(proj)
    if not kit or not os.path.isdir(kit):
        # Projeto do npx: sem kit clonado, so o registro diz a versao, e so na porta npm.
        if gravado.get("porta") == "npm":
            aviso_npm(proj, gravado)
        return
    buscar_tags(kit)
    r = subprocess.run(["git", "-C", kit, "tag", "--list", "v*", "--sort=-v:refname"], capture_output=True,
                       text=True, timeout=5)
    ultima = next((t for t in r.stdout.split() if numero(t)), "")
    if r.returncode or not ultima:
        return
    avisar(gravado, ultima)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
