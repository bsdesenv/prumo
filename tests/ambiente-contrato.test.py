#!/usr/bin/env python3
"""Prova do contrato do prumo ambiente (instalador/ambiente/contrato.py, AC-2306): o nome do sobreposto, a BASE,
as chaves, os trailers, os códigos de saída, os arquivos do git-dir e o git do sobreposto.

O HOME e o GIT_CONFIG_GLOBAL ficam num tempdir, e nada toca o $HOME real. O git de verdade roda só em
repositórios de teste dentro desse mesmo tempdir. O ambiente do processo é restaurado no fim.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from unittest import mock

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)

from instalador.ambiente import contrato  # noqa: E402
from instalador.ambiente import varredura as V  # noqa: E402

C = contrato.ContratoAmbiente

falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def provas(tmp, home):
    projeto_a = os.path.join(tmp, "a", "app")
    projeto_b = os.path.join(tmp, "b", "app")
    os.makedirs(projeto_a)
    os.makedirs(projeto_b)
    link = os.path.join(tmp, "link-app")
    os.symlink(projeto_a, link)

    # O nome: pasta, hífen e 8 hex do sha1 do caminho real
    na = C.nome_do_sobreposto(projeto_a)
    esperado = "app-" + hashlib.sha1(os.path.realpath(projeto_a).encode("utf-8")).hexdigest()[:8]
    conferir("o nome é a pasta, um hífen e 8 hexadecimais", re.fullmatch(r"app-[0-9a-f]{8}", na) is not None)
    conferir("o nome segue o sha1 do caminho real", na == esperado)
    conferir("o mesmo caminho dá o mesmo nome, com barra final ou pelo link simbólico",
             C.nome_do_sobreposto(projeto_a) == na and C.nome_do_sobreposto(projeto_a + os.sep) == na
             and C.nome_do_sobreposto(link) == na)
    conferir("duas pastas de mesmo nome dão nomes diferentes", C.nome_do_sobreposto(projeto_b) != na)

    # A BASE segue o HOME do momento da leitura
    conferir("BASE é $HOME/.prumo/ambientes", C.BASE == os.path.join(home, ".prumo", "ambientes"))
    outro_home = os.path.join(tmp, "outro-home")
    os.environ["HOME"] = outro_home
    conferir("BASE segue o HOME quando ele muda", C.BASE == os.path.join(outro_home, ".prumo", "ambientes"))
    os.environ["HOME"] = home

    # As chaves, os trailers, as saídas e os arquivos
    conferir("as chaves são prumo.ambiente e prumo.projeto",
             (C.CHAVE_AMBIENTE, C.CHAVE_PROJETO) == ("prumo.ambiente", "prumo.projeto"))
    conferir("REMOTO é ambiente e RAMO é main", (C.REMOTO, C.RAMO) == ("ambiente", "main"))
    conferir("os trailers são Codigo-HEAD, Codigo-Origem e Codigo-Integracao",
             (C.TRAILER_HEAD, C.TRAILER_ORIGEM, C.TRAILER_INTEGRACAO)
             == ("Codigo-HEAD", "Codigo-Origem", "Codigo-Integracao"))
    conferir("as saídas são 0 feito, 1 recusado, 2 uso, 3 o outro lado andou, 4 o servidor não respondeu",
             [C.SAIDA_FEITO, C.SAIDA_RECUSADO, C.SAIDA_USO, C.SAIDA_OUTRO_ANDOU, C.SAIDA_SERVIDOR_FORA]
             == [0, 1, 2, 3, 4])
    conferir("os arquivos do git-dir são prumo/caminhos, termos, aceitos e escapes",
             (C.ARQ_CAMINHOS, C.ARQ_TERMOS, C.ARQ_ACEITOS, C.ARQ_ESCAPES)
             == ("prumo/caminhos", "prumo/termos", "prumo/aceitos", "prumo/escapes"))
    conferir("o remoto confirmado do git-dir é prumo/remoto-confirmado",
             C.ARQ_REMOTO_CONFIRMADO == "prumo/remoto-confirmado")
    conferir("o remoto confirmado da varredura.py é o mesmo literal do contrato",
             V.ARQ_REMOTO_CONFIRMADO == C.ARQ_REMOTO_CONFIRMADO)
    conferir("o mapa de tarefas no ambiente é docs/plans/mapa-tarefas.tsv",
             C.MAPA_TAREFAS == "docs/plans/mapa-tarefas.tsv")

    # As variáveis do git que saem do processo: a varredura roda sozinha no gancho, e as frentes são de shell; as duas
    # repetem a lista do contrato
    conferir("a lista de variáveis do git da varredura.py é a mesma do contrato",
             V.VARIAVEIS_DO_PROJETO == contrato.VARIAVEIS_DO_PROJETO)
    with open(os.path.join(AQUI, "pecas", "scripts", "frentes", "comum.sh"), encoding="utf-8") as f:
        no_shell = re.search(r"^sem_git_do_projeto\(\) \{(.*?)^\}", f.read(), re.M | re.S)
    conferir("a lista de variáveis do git do comum.sh das frentes é a mesma do contrato",
             no_shell and set(re.findall(r"GIT_[A-Z_]+", no_shell.group(1))) == set(contrato.VARIAVEIS_DO_PROJETO))
    do_git = set(subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True,
                                check=True).stdout.split())
    faltam = sorted(do_git - {"GIT_CONFIG", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT"}
                    - set(contrato.VARIAVEIS_DO_PROJETO))
    conferir("nenhuma variável de `git rev-parse --local-env-vars` falta, fora as de configuração %s" % faltam,
             do_git and not faltam)

    # O git do sobreposto: o comando monta --git-dir e --work-tree; o ambiente do filho sai limpo
    gitdir = os.path.join(tmp, "sob.git")
    os.environ["GIT_DIR"] = "/do/projeto/.git"
    os.environ["GIT_WORK_TREE"] = "/do/projeto"
    os.environ["GIT_INDEX_FILE"] = "/do/projeto/.git/index"
    os.environ["PRUMO_TESTE_MARCA"] = "1"
    with mock.patch.object(contrato.subprocess, "run",
                           return_value=subprocess.CompletedProcess([], 0, "", "")) as roda:
        C.git_sobreposto(gitdir, projeto_a, "status", "--short")
    argv = roda.call_args.args[0]
    env = roda.call_args.kwargs.get("env")
    conferir("o comando leva --git-dir e --work-tree do sobreposto antes do subcomando",
             argv == ["git", "--git-dir", gitdir, "--work-tree", projeto_a, "-c", "core.fsmonitor=false",
                      "status", "--short"])
    conferir("o ambiente do processo filho não traz GIT_DIR, GIT_WORK_TREE nem GIT_INDEX_FILE",
             env is not None and not any(v in env for v in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")))
    conferir("o ambiente do processo filho mantém as outras variáveis",
             env is not None and env.get("PRUMO_TESTE_MARCA") == "1")
    conferir("o os.environ do processo segue com GIT_DIR (só o filho sai limpo)",
             os.environ.get("GIT_DIR") == "/do/projeto/.git")

    # O git de verdade: o sobreposto com o projeto como work-tree, mesmo com GIT_DIR apontando para outro lado
    sob = os.path.join(tmp, "sob-real.git")
    for var in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        os.environ.pop(var, None)
    subprocess.run(["git", "init", "-q", "--bare", sob], check=True, capture_output=True)
    subprocess.run(["git", "--git-dir", sob, "config", "core.bare", "false"], check=True, capture_output=True)
    with open(os.path.join(projeto_a, "arquivo.txt"), "w", encoding="utf-8") as f:
        f.write("x\n")
    os.environ["GIT_DIR"] = os.path.join(tmp, "nao-existe.git")
    r = C.git_sobreposto(sob, projeto_a, "status", "--porcelain")
    conferir("de verdade, o status do sobreposto vê o arquivo do projeto e ignora o GIT_DIR do processo",
             r.returncode == 0 and "?? arquivo.txt" in r.stdout)


def main():
    tmp = tempfile.mkdtemp(prefix="ambiente-contrato-")
    antes = {k: os.environ.get(k) for k in ("HOME", "GIT_CONFIG_GLOBAL", "GIT_DIR", "GIT_WORK_TREE",
                                           "GIT_INDEX_FILE", "PRUMO_TESTE_MARCA")}
    try:
        home = os.path.join(tmp, "home")
        os.makedirs(home)
        os.environ["HOME"] = home
        os.environ["GIT_CONFIG_GLOBAL"] = os.devnull
        provas(tmp, home)
    finally:
        for k, v in antes.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(tmp, ignore_errors=True)


main()
print(f"ambiente-contrato: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
