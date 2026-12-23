#!/usr/bin/env python3
"""O caminho inteiro do ambiente à parte, como o assistente o oferece: instalar com o kit de verdade, ligar o
servidor, enviar e clonar noutro computador. Só o kit inteiro mostra o arquivo dele que a varredura do envio barra.

O servidor é um repositório bare local, e HOME e GIT_CONFIG_GLOBAL ficam num tempdir.
"""
import json
import os
import pty
import select
import subprocess
import sys
import tempfile
import time

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(AQUI, "tests", "instalar-auditoria"))
import driver  # noqa: E402

FALHAS = []


def conferir(nome, ok, saida=""):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        FALHAS.append(nome)
        print("\n".join("       | " + linha for linha in saida.splitlines()[-30:]))


def montar_maquina(tmp):
    """O ambiente do processo: casa e configuração do git próprias, e um opencode de mentira, sem rede."""
    casa, caixa, config = (os.path.join(tmp, n) for n in ("home", "bin", "gitconfig"))
    os.makedirs(casa)
    os.makedirs(caixa)
    with open(config, "w", encoding="utf-8") as f:
        f.write("[user]\n\tname = prova\n\temail = prova@exemplo.test\n[init]\n\tdefaultBranch = main\n")
    falso = os.path.join(caixa, "opencode")
    with open(falso, "w", encoding="utf-8") as f:
        f.write("#!/bin/sh\n[ \"$1\" = --version ] && echo 1.0.0\nexit 0\n")
    os.chmod(falso, 0o755)
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(HOME=casa, GIT_CONFIG_GLOBAL=config, GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0",
               PATH=caixa + os.pathsep + env["PATH"])
    return env


def rodar(env, pasta, *args):
    r = subprocess.run(args, cwd=pasta, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT)
    return r.returncode, r.stdout.decode("utf-8", "replace")


def responder_sim(env, pasta, *args):
    """O comando num terminal de verdade, com "s" na pergunta. Devolve (código, tela)."""
    pid, fd = pty.fork()
    if pid == 0:
        os.chdir(pasta)
        os.execve(args[0], list(args), env)
    lido, respondeu, fim = b"", False, time.time() + 30
    while time.time() < fim:
        if not select.select([fd], [], [], 0.2)[0]:
            continue
        try:
            bloco = os.read(fd, 4096)
        except OSError:
            break
        if not bloco:
            break
        lido += bloco
        if not respondeu and b"[s/N]" in lido:
            os.write(fd, b"s\n")
            respondeu = True
    status, _, _ = driver.encerrar(fd, pid, 15 if time.time() < fim else 0)
    return (os.WEXITSTATUS(status) if os.WIFEXITED(status) else -1), lido.decode("utf-8", "replace")


def instalar_aparte(env, projeto):
    """Um projeto com um commit de código e o kit inteiro, com o ambiente à parte."""
    os.makedirs(projeto)
    with open(os.path.join(projeto, "app.py"), "w", encoding="utf-8") as f:
        f.write("x = 1\n")
    for args in (("init", "-q"), ("add", "app.py"), ("commit", "-q", "-m", "código"),
                 ("remote", "add", "origin", "https://github.com/org/app.git")):
        rodar(env, projeto, "git", *args)
    return rodar(env, projeto, sys.executable, os.path.join(AQUI, "instalar.py"), "--projeto", projeto,
                 "--runtimes", "claude,opencode", "--ambiente", "aparte", "--sem-perguntas")


def outra_mudanca(env, tmp):
    """O que a pessoa mudou e não salvou, até o que já está no índice, o remoto não leva junto."""
    projeto, servidor = os.path.join(tmp, "app-mudado"), os.path.join(tmp, "mudado.git")
    instalar_aparte(env, projeto)
    rodar(env, tmp, "git", "init", "-q", "--bare", servidor)
    for rel in ("CLAUDE.md", os.path.join(".claude", "agents", "pleno.md")):
        with open(os.path.join(projeto, rel), "a", encoding="utf-8") as f:
            f.write("\nnota minha\n")
    gitdir = rodar(env, projeto, "git", "config", "--local", "--get", "prumo.ambiente")[1].strip()
    sob = ("git", "--git-dir", gitdir, "--work-tree", projeto)
    rodar(env, projeto, *sob, "add", "-f", "CLAUDE.md")
    ambiente = (sys.executable, os.path.join(AQUI, "ambiente.py"))
    responder_sim(env, projeto, *ambiente, "remoto", servidor)
    saida = rodar(env, projeto, *sob, "show", "--name-only", "--format=", "HEAD")[1]
    conferir("o commit do remoto leva só o kit.json", saida.split() == ["spec/_fontes/kit.json"], saida)
    saida = rodar(env, projeto, *ambiente, "enviar")[1]
    conferir("o enviar diz quantos arquivos não vão e como levar",
             "2 arquivos mudaram depois do último salvar e não vão agora. Para levar, rode `" in saida, saida)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = os.path.realpath(tmp)
        env = montar_maquina(tmp)
        projeto, servidor, outro = (os.path.join(tmp, n) for n in ("app", "ambiente.git", "app-no-outro"))
        ambiente = (sys.executable, os.path.join(AQUI, "ambiente.py"))

        codigo, saida = instalar_aparte(env, projeto)
        conferir("instala os dois assistentes com o ambiente à parte", codigo == 0, saida)
        rodar(env, tmp, "git", "init", "-q", "--bare", servidor)
        codigo, saida = responder_sim(env, projeto, *ambiente, "remoto", servidor)
        conferir("o remoto, respondido com s, liga o servidor", codigo == 0, saida)
        codigo, saida = rodar(env, projeto, *ambiente, "enviar")
        print(saida, end="")
        conferir("o primeiro envio sai 0, sem nada a aceitar", codigo == 0, saida)
        conferir("e não fala em arquivo deixado para trás", "salvar" not in saida, saida)
        kit = rodar(env, tmp, "git", "--git-dir", servidor, "show", "main:spec/_fontes/kit.json")[1]
        conferir("o kit.json que o clonar traz já diz o servidor",
                 "sem remoto" not in json.loads(kit)["git"]["resumo"], kit)
        codigo, saida = rodar(env, tmp, "git", "--git-dir", servidor, "rev-list", "--count", "main")
        conferir("o servidor recebeu o commit", codigo == 0 and int(saida) >= 1, saida)

        rodar(env, tmp, "git", "clone", "-q", projeto, outro)
        rodar(env, outro, "git", "remote", "set-url", "origin", "https://github.com/org/app.git")
        codigo, saida = rodar(env, outro, *ambiente, "clonar", servidor)
        conferir("o clonar noutro clone do projeto sai 0", codigo == 0, saida)
        for pasta in ("spec", ".claude", ".opencode"):
            conferir("o outro clone tem a %s/ que o primeiro tem" % pasta,
                     os.path.isdir(os.path.join(projeto, pasta)) and os.path.isdir(os.path.join(outro, pasta)), saida)
        outra_mudanca(env, tmp)

    print("ambiente-aparte-inteiro: %d falha(s)" % len(FALHAS))
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
