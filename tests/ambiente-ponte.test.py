#!/usr/bin/env python3
"""Prova da ponte do prumo ambiente (instalador/ambiente/ponte.py, AC-2314 e AC-2316): os três trailers, a forma
normalizada do origin, a integração do spec/convencoes.md e o mapa publicado.

O HOME e o GIT_CONFIG_GLOBAL ficam num tempdir, e nada toca o $HOME real. O git de verdade roda só em
repositórios de prova dentro desse mesmo tempdir. A credencial de prova é montada em tempo de execução, para
que nenhum literal dela fique no arquivo. O ambiente do processo é restaurado no fim.
"""
import errno
import os
import shutil
import subprocess
import sys
import tempfile
from unittest import mock

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)

from instalador.ambiente.contrato import ContratoAmbiente  # noqa: E402
from instalador.ambiente.ponte import Ponte  # noqa: E402

FALSO_USUARIO = "usu" + "ario-prova"
FALSA_SENHA = "tok" + "-prova-0042"
HOST = "host.exemplo.test"
GRUPO_PROJ = "grupo/proj"
ESPERADO = HOST + "/" + GRUPO_PROJ
ARROBA = chr(64)  # o "@" montado em tempo de execução: o texto-fonte não casa o padrão de URL com credencial
VARS_DO_GIT = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")
TRAILERS = (ContratoAmbiente.TRAILER_HEAD, ContratoAmbiente.TRAILER_ORIGEM, ContratoAmbiente.TRAILER_INTEGRACAO)

falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def ambiente_git():
    env = dict(os.environ)
    for var in VARS_DO_GIT:
        env.pop(var, None)
    return env


def git(repo, *args):
    r = subprocess.run(
        ["git", "-C", repo, "-c", "user.name=prova", "-c", "user.email=prova@exemplo.test",
         "-c", "commit.gpgsign=false", *args],
        env=ambiente_git(), capture_output=True, text=True, check=False)
    if r.returncode != 0:
        raise RuntimeError("git %s: %s" % (" ".join(args), r.stderr.strip()))
    return r.stdout.strip()


def commit(repo, nome, texto):
    escrever(os.path.join(repo, nome), texto)
    git(repo, "add", nome)
    git(repo, "commit", "-q", "-m", "prova " + nome)
    return git(repo, "rev-parse", "HEAD")


def escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def ler_bytes(caminho):
    with open(caminho, "rb") as f:
        return f.read()


def provas(tmp):
    urls = [
        f"https://{FALSO_USUARIO}:{FALSA_SENHA}{ARROBA}{HOST}:8443/{GRUPO_PROJ}.git?x=1",
        f"git@{HOST}:{GRUPO_PROJ}.git",
        f"ssh://git@{HOST}:22/{GRUPO_PROJ}",
    ]
    normalizadas = [Ponte.origem_normalizada(url) for url in urls]
    conferir("as três formas da URL (https com credencial e porta, scp, ssh com porta) dão host/grupo/proj",
             normalizadas == [ESPERADO, ESPERADO, ESPERADO])
    conferir("nenhuma forma normalizada leva usuário nem token",
             not any(FALSO_USUARIO in n or FALSA_SENHA in n for n in normalizadas))
    conferir("https sem credencial, com barra final e .git dá host/grupo/proj",
             Ponte.origem_normalizada(f"https://{HOST}/{GRUPO_PROJ}.git/") == ESPERADO)
    caminho_local = os.path.join(tmp, "repos", "app.git")
    conferir("um caminho local fica como o caminho real",
             Ponte.origem_normalizada(caminho_local) == os.path.realpath(caminho_local))
    conferir("URL vazia dá vazio", Ponte.origem_normalizada("") == "")

    # Sem commit e sem origin: os três campos vazios, sem erro. Pasta sem git também.
    vazios = {TRAILERS[0]: "", TRAILERS[1]: "", TRAILERS[2]: ""}
    sem_commit = os.path.join(tmp, "sem-commit")
    os.makedirs(sem_commit)
    git(sem_commit, "init", "-q")
    conferir("projeto sem commit e sem origin: os três trailers vazios, sem erro", Ponte.trailers(sem_commit) == vazios)
    solto = os.path.join(tmp, "solto")
    os.makedirs(solto)
    conferir("pasta sem git: os três trailers vazios, sem erro", Ponte.trailers(solto) == vazios)

    # Com commit e origin com credencial: HEAD, host/grupo/proj e a integração do spec
    app = os.path.join(tmp, "app")
    os.makedirs(app)
    git(app, "init", "-q")
    c1 = commit(app, "a.txt", "um\n")
    git(app, "remote", "add", "origin", urls[0])
    spec = os.path.join(app, "spec", "convencoes.md")
    escrever(spec, "# convenções\n\nintegracao: desenv\n")
    trailers = Ponte.trailers(app)
    conferir("com commit e origin: HEAD, host/grupo/proj e desenv pelo spec",
             trailers == {TRAILERS[0]: c1, TRAILERS[1]: ESPERADO, TRAILERS[2]: "desenv"})
    conferir("nenhum trailer leva o usuário nem o token",
             FALSO_USUARIO not in repr(trailers) and FALSA_SENHA not in repr(trailers))

    # A integração vem do spec/convencoes.md, com a regra do frentes/comum.sh
    escrever(spec, "integracao:   minha-integracao  \r\n")
    conferir("a integração é a linha integracao: do spec", Ponte.integracao(app) == "minha-integracao")
    escrever(spec, "integracao: -\n")
    conferir("integracao: - vale desenv, como no comum.sh", Ponte.integracao(app) == "desenv")
    os.remove(spec)
    conferir("sem spec/convencoes.md vale desenv", Ponte.integracao(app) == "desenv")
    escrever(spec, "integracao: minha-integracao\n")

    # Sem origin, com commit: o HEAD sai, e a origem e a integração saem vazias
    git(app, "remote", "remove", "origin")
    conferir("sem origin e com commit: HEAD e dois vazios",
             Ponte.trailers(app) == {TRAILERS[0]: c1, TRAILERS[1]: "", TRAILERS[2]: ""})

    # O mapa: a tarefa do sha em refs/remotes vai ao mapa do ambiente; a outra segue pendente no mapa local
    c2 = commit(app, "b.txt", "dois\n")
    git(app, "update-ref", "refs/remotes/origin/main", c1)
    mapa_local = Ponte.caminho_mapa_local(app)
    conferir("o mapa local fica em <git-common-dir>/prumo/mapa",
             mapa_local == os.path.join(app, ".git", "prumo", "mapa"))
    conferir("sem mapa local, nenhuma tarefa publicada", Ponte.tarefas_publicadas(sem_commit) == [])
    texto_local = f"T-2301\t{c1}\nT-2302\t{c2}\nT-2304\t{c1};rm\n"
    escrever(mapa_local, texto_local)
    conferir("só a tarefa do sha em refs/remotes é publicável, e a linha com sha ruim é ignorada",
             Ponte.tarefas_publicadas(app) == [("T-2301", c1)])

    destino = os.path.join(app, ContratoAmbiente.MAPA_TAREFAS)
    conferir("sem o grupo planos em aparte, nada é gravado",
             Ponte.publicar_mapa(app, False) == [] and not os.path.exists(destino))
    conferir("publicar leva só a linha publicada ao mapa do ambiente",
             Ponte.publicar_mapa(app, True) == [f"T-2301\t{c1}"] and ler(destino) == f"T-2301\t{c1}\n")
    conferir("o mapa local não muda, e a pendente fica fora do mapa do ambiente",
             ler(mapa_local) == texto_local and "T-2302" not in ler(destino))
    conferir("uma segunda chamada não duplica a linha",
             Ponte.publicar_mapa(app, True) == [] and ler(destino) == f"T-2301\t{c1}\n")

    git(app, "update-ref", "refs/remotes/origin/main", c2)
    conferir("a pendente entra quando o sha chega ao remoto, sem repetir a outra",
             Ponte.publicar_mapa(app, True) == [f"T-2302\t{c2}"]
             and ler(destino) == f"T-2301\t{c1}\nT-2302\t{c2}\n")

    # A publicação que cai no meio não corta o mapa: o de antes fica inteiro, e não sobra temporário na pasta
    c3 = commit(app, "c.txt", "tres\n")
    escrever(mapa_local, texto_local + f"T-2303\t{c3}\n")
    git(app, "update-ref", "refs/remotes/origin/main", c3)
    antes = ler_bytes(destino)
    interrompeu = False
    with mock.patch("os.replace", side_effect=OSError(errno.ENOSPC, "disco cheio")):
        try:
            Ponte.publicar_mapa(app, True)
        except OSError:
            interrompeu = True
    conferir("a publicação interrompida não corta o mapa",
             interrompeu and ler_bytes(destino) == antes and os.listdir(os.path.dirname(destino)) == ["mapa-tarefas.tsv"])


def main():
    tmp = tempfile.mkdtemp(prefix="ambiente-ponte-")
    antes = {k: os.environ.get(k) for k in ("HOME", "GIT_CONFIG_GLOBAL") + VARS_DO_GIT}
    try:
        home = os.path.join(tmp, "home")
        os.makedirs(home)
        os.environ["HOME"] = home
        os.environ["GIT_CONFIG_GLOBAL"] = os.devnull
        for var in VARS_DO_GIT:
            os.environ.pop(var, None)
        provas(tmp)
    finally:
        for k, v in antes.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(tmp, ignore_errors=True)


main()
print(f"ambiente-ponte: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
