#!/usr/bin/env python3
"""Aviso de trava desligada: hook SessionStart e Stop do Claude Code.

Por que existe: trava que nao esta ligada nao roda, entao nao barra nem avisa sozinha. A de commit
(spec/_fontes/hooks) depende do core.hooksPath do clone e do bit de execucao de cada hook: sem um ou
outro, o git nao roda o hook, ou o ignora com uma dica, e o commit passa. E onde o projeto usa o
opencode, o plugin do safety-net e da API da 1.x: na 2.x ele nao carrega, e a trava some sem erro.

Cada evento confere o que cabe no tempo dele:
  SessionStart  a trava de commit, a lista de guarda e, onde o opencode vale, a versao do CLI, que e lenta
  Stop          a trava de commit (git config e modo dos arquivos) e a lista de guarda, no fim de cada
                resposta, que e quando o usuario age; repete ate resolver

A lista de guarda do projeto (.claude/guarda.json) e conferida pelo `guarda.py --aviso` da guarda ao lado deste
hook: uma linha para cada problema (nao existe, nao se le, perdeu regra em relacao ao ultimo commit), e nada com
tudo certo. Guarda ausente, sem o modo, lenta ou quebrada nao avisa, e o aviso nunca quebra por isso.

O aviso vai so ao usuario (systemMessage): ligar a trava e com ele, porque grava em .git/config.
Avisa, nunca bloqueia: toda falha sai com 0 e em silencio.
"""

import json
import os
import re
import subprocess
import sys

PASTA = os.path.join("spec", "_fontes", "hooks")
# os hooks do git que o kit distribui
GANCHOS = ("pre-commit", "commit-msg", "pre-push", "post-commit", "post-rewrite", "post-checkout", "post-merge")
GUARDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "guarda", "guarda.py")  # a da mesma pasta


def git(proj, *args):
    r = subprocess.run(["git", "-C", proj, *args], capture_output=True, text=True, timeout=5)
    return r.returncode, r.stdout.strip()


def mensagem_neutra(proj):
    """Se o kit.json diz git.mensagem neutra; falso se o arquivo falta, nao le ou nao tem a chave."""
    try:
        with open(os.path.join(proj, "spec", "_fontes", "kit.json"), encoding="utf-8") as f:
            git_ = json.load(f).get("git")
    except (OSError, ValueError, AttributeError):
        return False
    return isinstance(git_, dict) and git_.get("mensagem") == "neutra"


def trava_de_commit(proj):
    """O que deixa a trava de commit desligada; vazio se esta ligada, ou se nao ha o que travar."""
    pasta = os.path.join(proj, PASTA)
    rc, topo = git(proj, "rev-parse", "--show-toplevel")
    if rc or not os.path.isdir(pasta):
        return []
    # O git devolve o topo resolvido; o projeto aberto por um link (no macOS, o /var aponta para
    # /private/var) daria um relativo com ../ sem resolver o projeto.
    rel = os.path.relpath(os.path.join(os.path.realpath(proj), PASTA), os.path.realpath(topo))
    _, valor = git(proj, "config", "--path", "core.hooksPath")
    if not valor or os.path.realpath(os.path.join(topo, valor)) != os.path.realpath(pasta):
        problemas = [f"A trava de commit está desligada: o git não usa a pasta {rel}, e o commit passa sem as "
                     f"conferências do kit. Para ligar: git config core.hooksPath {rel}"]
        if mensagem_neutra(proj):  # com a mensagem neutra, o commit-msg do kit tambem nao roda
            problemas.append("A guarda da mensagem do commit só vale pelo safety-net, porque o core.hooksPath não "
                             f"aponta para o kit. Para religar: git config core.hooksPath {rel}")
        return problemas
    sem_x = [h for h in GANCHOS if os.path.isfile(os.path.join(pasta, h)) and not os.access(os.path.join(pasta, h), os.X_OK)]
    if sem_x:
        return [f"A trava de commit está desligada: o git ignora {', '.join(sem_x)}, sem permissão de execução. "
                "Para ligar: chmod +x " + " ".join(os.path.join(rel, h) for h in sem_x)]
    return []


def lista_de_guarda():
    """As linhas do `guarda.py --aviso`; vazio se esta tudo certo, ou se a guarda nao roda ou estoura 2 s."""
    try:
        r = subprocess.run([sys.executable, "-I", "-B", GUARDA, "--aviso"], stdin=subprocess.DEVNULL,
                           capture_output=True, encoding="utf-8", timeout=2)
    except (OSError, ValueError, subprocess.SubprocessError):
        return []
    return r.stdout.splitlines() if r.returncode == 0 else []


def opencode_2(proj):
    """A versao do CLI do opencode quando o projeto usa o opencode e o CLI esta na 2.x ou mais nova."""
    try:
        with open(os.path.join(proj, "spec", "_fontes", "kit.json"), encoding="utf-8") as f:
            runtimes = json.load(f).get("runtimes")
    except (OSError, ValueError, AttributeError):
        runtimes = None
    usa = "opencode" in runtimes if isinstance(runtimes, list) \
        else any(os.path.exists(os.path.join(proj, p)) for p in (".opencode", "opencode.json"))
    if not usa:
        return None
    try:
        r = subprocess.run(["opencode", "--version"], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    m = re.match(r"\s*v?(\d+)\.", r.stdout)
    return r.stdout.strip() if m and int(m.group(1)) >= 2 else None


def main():
    evento = json.load(sys.stdin).get("hook_event_name")
    if evento not in ("SessionStart", "Stop"):
        return
    proj = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    problemas = trava_de_commit(proj) + lista_de_guarda()
    v2 = opencode_2(proj) if evento == "SessionStart" else None
    if v2:
        problemas.append(f"A trava de comandos perigosos não funciona no OpenCode {v2}: o plugin dela é da versão 1. "
                         "Para voltar a ter a trava: volte o OpenCode para a 1.19.5.")
    if problemas:
        print(json.dumps({"systemMessage": "\n".join(problemas)}, ensure_ascii=False))


try:
    main()
except Exception:
    pass
sys.exit(0)
