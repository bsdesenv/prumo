#!/usr/bin/env python3
"""Prova do prumo ambiente no projeto (instalador/ambiente/local.py): iniciar, salvar, estado e remoto.

O HOME e o GIT_CONFIG_GLOBAL ficam num tempdir, e o ambiente do processo é restaurado no fim. O remoto que pede
confirmação roda num pty, como o teste das perguntas, porque só um terminal confirma. A credencial de prova é
montada em tempo de execução, para o texto-fonte não carregar a forma de uma URL com senha.
"""
import contextlib
import io
import json
import os
import pty
import re
import select
import shutil
import subprocess
import sys
import tempfile
import time

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, "tests", "instalar-auditoria"))
import driver  # noqa: E402

from instalador import problemas as PB
from instalador import destinos as D  # noqa: E402
from instalador.ambiente import local as L  # noqa: E402
from instalador.ambiente import sobreposto as S  # noqa: E402
from instalador.ambiente import varredura as V  # noqa: E402
from instalador.ambiente.contrato import ContratoAmbiente as C  # noqa: E402

FALHAS = []
TMP = tempfile.mkdtemp(prefix="ambiente-local-")
CASA = os.path.join(TMP, "casa")
GLOBAL = os.path.join(TMP, "gitconfig-global")
VARS = ("HOME", "GIT_CONFIG_GLOBAL", "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_AUTHOR_NAME",
        "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL", "GIT_OBJECT_DIRECTORY", "GIT_COMMON_DIR")
IDENTIDADE = {"GIT_AUTHOR_NAME": "prova", "GIT_AUTHOR_EMAIL": "prova@exemplo.test",
              "GIT_COMMITTER_NAME": "prova", "GIT_COMMITTER_EMAIL": "prova@exemplo.test"}
ARROBA = chr(64)
USUARIO = "usu" + "ario-prova"
SENHA = "tok" + "-prova-0042"
HOST = "host.exemplo.test"
URL = "https://" + USUARIO + ":" + SENHA + ARROBA + HOST + ":8443/org/ambiente.git"
URL2 = "https://outro.exemplo.test/org/ambiente.git"
SO_PLANOS = {"spec": D.PROJETO, "planos": D.APARTE, "agente": D.MAQUINA, "instrucoes": D.MAQUINA}
TUDO_APARTE = dict(D.ATALHOS["aparte"])
SEM_APARTE = dict(D.ATALHOS["maquina"])
TRAILERS = (C.TRAILER_HEAD, C.TRAILER_ORIGEM, C.TRAILER_INTEGRACAO)
CODIGO = """
import json, os, sys
sys.path.insert(0, {aqui!r})
from instalador.ambiente import local
rc = local.main(json.loads(sys.argv[1]), projeto=os.environ["PRUMO_PROJETO"])
print("RESULT:%d" % rc, flush=True)
"""


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        FALHAS.append(nome)


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)


def gsob(gitdir, projeto, *args):
    """O git do sobreposto, com a pasta do projeto como árvore, rodado de dentro dela."""
    return subprocess.run(["git", "--git-dir", gitdir, "--work-tree", projeto, *args], cwd=projeto,
                          capture_output=True, text=True, check=False)


def escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def projeto_novo(nome, destinos):
    """Um repositório git de prova, com código, planos, estado, configuração do agente e o kit.json."""
    pasta = os.path.join(TMP, "projetos", nome)
    os.makedirs(pasta)
    git("init", "-q", cwd=pasta)
    arquivos = {"app.py": "x = 1\n", "docs/plans/151226-x.md": "plano\n", "spec/estado.md": "estado\n",
                "spec/regras.md": "regra\n", ".claude/settings.local.json": "{}\n",
                ".claude/hooks/safety-net.log": "log\n", "CLAUDE.md": "instruções\n"}
    for rel, texto in arquivos.items():
        escrever(os.path.join(pasta, rel), texto)
    kit = {"git": {"destinos": destinos, "resumo": D.resumo(destinos, D.GRUPOS_PADRAO, None)}}
    escrever(os.path.join(pasta, S.ARQ_KIT), json.dumps(kit, indent=1, ensure_ascii=False))
    return os.path.realpath(pasta)


def rodar(argv, projeto):
    """O despacho do módulo, dentro do processo, com a saída capturada."""
    saida = io.StringIO()
    with contextlib.redirect_stdout(saida):
        rc = L.main(argv, projeto=projeto)
    return rc, saida.getvalue()


def commits(gitdir, projeto):
    r = gsob(gitdir, projeto, "rev-list", "--count", "HEAD")
    return int(r.stdout.strip()) if r.returncode == 0 else 0


def arvore(gitdir, projeto):
    r = gsob(gitdir, projeto, "ls-tree", "-r", "--name-only", "-z", "HEAD")
    return set(r.stdout.split("\0")) if r.returncode == 0 else set()


def trailers(gitdir, projeto):
    """Os trailers da ponte do último commit do ambiente, como dicionário; a chave só entra se a linha existe."""
    msg = gsob(gitdir, projeto, "log", "-1", "--format=%B").stdout
    achados = {}
    for linha in msg.splitlines():
        for chave in TRAILERS:
            if linha.startswith(chave + ":"):
                achados[chave] = linha[len(chave) + 1:].strip()
    return achados


def indice_do_projeto(projeto):
    return git("ls-files", "-s", cwd=projeto).stdout


def head_do_projeto(projeto):
    return git("rev-parse", "--verify", "-q", "HEAD", cwd=projeto).returncode


def config_local(projeto):
    return set(git("config", "--local", "--list", cwd=projeto).stdout.splitlines())


def env_teste(projeto):
    return dict(os.environ, PRUMO_PROJETO=projeto)


def ler_ate(fd, alvo, prazo=15):
    lido = bytearray()
    fim = time.time() + prazo
    while alvo not in lido and time.time() < fim:
        prontos, _, _ = select.select([fd], [], [], 0.2)
        if not prontos:
            continue
        try:
            bloco = os.read(fd, 4096)
        except OSError:
            break
        if not bloco:
            break
        lido.extend(bloco)
    return bytes(lido)


def remoto_pty(projeto, url, resposta):
    """O remoto num terminal de verdade: devolve (rc, o texto até a pergunta, o texto todo)."""
    pid, fd = pty.fork()
    if pid == 0:
        os.chdir(projeto)
        os.execve(sys.executable, [sys.executable, "-c", CODIGO.format(aqui=AQUI), json.dumps(["remoto", url])],
                  env_teste(projeto))
    antes = ler_ate(fd, b"[s/N]")
    os.write(fd, (resposta + "\n").encode())
    depois = ler_ate(fd, b"RESULT:")
    texto = (antes + depois).decode("utf-8", "replace")
    driver.encerrar(fd, pid, 15 if "RESULT:" in texto else 0)
    casou = re.search(r"RESULT:(\d+)", texto)
    return (int(casou.group(1)) if casou else -1), antes.decode("utf-8", "replace"), texto


def caso_iniciar_sem_commit():
    p = projeto_novo("sem-commit", SO_PLANOS)
    cfg_antes, indice_antes, head_antes = config_local(p), indice_do_projeto(p), head_do_projeto(p)
    rc, _ = rodar(["iniciar"], p)
    gitdir = S.ligado(p)
    conferir("o iniciar sai 0", rc == 0)
    conferir("o sobreposto mora em HOME/.prumo/ambientes/<nome>",
             gitdir == os.path.join(CASA, ".prumo", "ambientes", C.nome_do_sobreposto(p)))
    conferir("o primeiro iniciar faz o primeiro commit", commits(gitdir, p) == 1)
    rc2, _ = rodar(["iniciar"], p)
    conferir("de novo, o iniciar não cria commit", rc2 == 0 and commits(gitdir, p) == 1)
    tree = arvore(gitdir, p)
    conferir("o ambiente leva os planos e o estado, e não o código nem o .claude desta máquina",
             {"docs/plans/151226-x.md", "spec/estado.md"} <= tree
             and not {"app.py", ".claude/settings.local.json"} & tree)
    tr = trailers(gitdir, p)
    conferir("sem commit e sem origin, os três trailers saem vazios",
             set(tr) == set(TRAILERS) and all(v == "" for v in tr.values()))
    conferir("o projeto sem commit segue com o índice, o HEAD e a config como estavam",
             indice_do_projeto(p) == indice_antes == ""
             and head_do_projeto(p) == head_antes != 0
             and config_local(p) - cfg_antes == {f"prumo.ambiente={gitdir}"})


def caso_trailers():
    p = projeto_novo("ponte", SO_PLANOS)
    git("add", "app.py", cwd=p)
    git("commit", "-q", "-m", "inicio", cwd=p)
    sha = git("rev-parse", "HEAD", cwd=p).stdout.strip()
    escrever(os.path.join(p, "spec", "convencoes.md"), "integracao: homolog\n")
    git("remote", "add", "origin", URL, cwd=p)
    rc, saida = rodar(["iniciar"], p)
    gitdir = S.ligado(p)
    tr = trailers(gitdir, p)
    conferir("com commit e origin, os três trailers saem com o código, a forma normalizada e a integração",
             rc == 0 and tr == {C.TRAILER_HEAD: sha, C.TRAILER_ORIGEM: HOST + "/org/ambiente",
                                C.TRAILER_INTEGRACAO: "homolog"})
    conferir("o usuário e a senha da URL não saem no commit nem na saída",
             USUARIO not in saida and SENHA not in saida
             and USUARIO not in gsob(gitdir, p, "log", "-1", "--format=%B").stdout)
    q = projeto_novo("sem-origin", SO_PLANOS)
    git("add", "app.py", cwd=q)
    git("commit", "-q", "-m", "inicio", cwd=q)
    sha_q = git("rev-parse", "HEAD", cwd=q).stdout.strip()
    rodar(["iniciar"], q)
    conferir("com commit e sem origin, grava o Codigo-HEAD e deixa origem e integração vazias",
             trailers(S.ligado(q), q) == {C.TRAILER_HEAD: sha_q, C.TRAILER_ORIGEM: "",
                                          C.TRAILER_INTEGRACAO: ""})


def caso_mapa():
    p = projeto_novo("mapa", SO_PLANOS)
    git("add", "app.py", cwd=p)
    git("commit", "-q", "-m", "a", cwd=p)
    sha_a = git("rev-parse", "HEAD", cwd=p).stdout.strip()
    escrever(os.path.join(p, "app.py"), "x = 2\n")
    git("commit", "-q", "-am", "b", cwd=p)
    sha_b = git("rev-parse", "HEAD", cwd=p).stdout.strip()
    escrever(os.path.join(p, "app.py"), "x = 3\n")
    git("commit", "-q", "-am", "c", cwd=p)
    sha_c = git("rev-parse", "HEAD", cwd=p).stdout.strip()
    git("update-ref", "refs/remotes/origin/main", sha_b, cwd=p)
    escrever(os.path.join(p, ".git", "prumo", "mapa"),
             f"T-2301\t{sha_a}\nT-2301\t{sha_b}\nT-2302\t{sha_c}\n")
    rc, _ = rodar(["iniciar"], p)
    gitdir = S.ligado(p)
    mapa = gsob(gitdir, p, "show", "HEAD:docs/plans/mapa-tarefas.tsv").stdout.splitlines()
    conferir("o mapa publicado leva as duas linhas da tarefa com dois shas, e deixa a pendente",
             rc == 0 and sorted(mapa) == sorted([f"T-2301\t{sha_a}", f"T-2301\t{sha_b}"]))


def caso_pathspec():
    p = projeto_novo("pathspec", TUDO_APARTE)
    escrever(os.path.join(p, ".gitignore"), "*\n!*.py\n")
    escrever(os.path.join(p, "docs", "plans", "151226-açaí.md"), "acento\n")
    escrever(os.path.join(p, ".claude", "agents", "rev.md"), "agente\n")
    rc, _ = rodar(["iniciar"], p)
    gitdir = S.ligado(p)
    tree = arvore(gitdir, p)
    conferir("o pathspec leva o plano que o .gitignore ignora, com acento no nome, e o agente",
             rc == 0 and {"docs/plans/151226-açaí.md", "docs/plans/151226-x.md", ".claude/agents/rev.md"} <= tree)
    conferir("o .py de um .gitignore em lista branca, fora do pathspec, fica de fora",
             "app.py" not in tree and "CLAUDE.md" in tree and ".claude/hooks/safety-net.log" not in tree)
    conferir("o projeto sem .opencode no pathspec segue sem erro, e o índice do projeto segue vazio",
             indice_do_projeto(p) == "")
    escrever(os.path.join(p, "docs", "plans", "151226-x.md"), "plano mudado\n")
    rc4, _ = rodar(["salvar", "--apagar", "spec/regras.md"], p)
    rc2, _ = rodar(["salvar"], p)
    tree2 = arvore(gitdir, p)
    conferir("o arquivo mudado entra pelo ls-files -m, e o apagado sai do ambiente",
             rc4 == rc2 == 0 and "spec/regras.md" not in tree2
             and gsob(gitdir, p, "show", "HEAD:docs/plans/151226-x.md").stdout == "plano mudado\n")
    n = commits(gitdir, p)
    rc3, _ = rodar(["salvar"], p)
    conferir("salvar sem mudança sai 0 e não cria commit", rc3 == 0 and commits(gitdir, p) == n)


def caso_estado():
    p = projeto_novo("estado", SO_PLANOS)
    rodar(["iniciar"], p)
    gitdir = S.ligado(p)
    escrever(os.path.join(gitdir, C.ARQ_TERMOS), "segredo-da-casa\n")
    escrever(os.path.join(gitdir, C.ARQ_ACEITOS), "impressao-aceita\n")
    escrever(os.path.join(p, "docs", "plans", "novo.md"), "novo\n")
    rc, saida = rodar(["estado"], p)
    conferir("o estado sai 0 e conta o arquivo novo do caso limpo",
             rc == 0 and "1 novo(s)" in saida and "Servidor: nenhum" in saida)
    conferir("com mudança não salva, o próximo passo manda salvar",
             f"Próximo passo: rode `{PB.AMBIENTE} salvar`" in saida)
    conferir("o caso limpo não tem alerta", "ALERTA" not in saida)
    conferir("os aceitos em vigor saem um por linha", "  impressao-aceita" in saida)
    os.remove(os.path.join(gitdir, C.ARQ_TERMOS))
    _, saida = rodar(["estado"], p)
    conferir("a lista de termos vazia sai em alerta", "ALERTA: antes de enviar" in saida and "A lista está vazia" in saida)
    kit_caminho = os.path.join(p, S.ARQ_KIT)
    kit = json.loads(ler(kit_caminho))
    kit["git"]["resumo"] = "frase errada"
    escrever(kit_caminho, json.dumps(kit))
    _, saida = rodar(["estado"], p)
    conferir("o resumo que não bate com o ambiente sai em alerta", "ALERTA: o git.resumo" in saida)
    conferir("o próximo passo sai pelo caminho: salvar, servidor, confirmar, buscar, enviar, em dia",
             L._proximo_passo(1, True, True, 0).startswith(f"rode `{PB.AMBIENTE} salvar`")
             and L._proximo_passo(0, False, False, None).startswith("crie o repositório")
             and L._proximo_passo(0, True, False, 0).startswith("confirme o servidor")
             and L._proximo_passo(0, True, True, None).startswith(f"rode `{PB.AMBIENTE} receber`")
             and L._proximo_passo(0, True, True, 2).startswith(f"rode `{PB.AMBIENTE} enviar`")
             and L._proximo_passo(0, True, True, 0) == "nada a fazer, o ambiente está em dia.")


def caso_tres_alertas():
    p = projeto_novo("movido", SO_PLANOS)
    rodar(["iniciar"], p)
    gitdir = S.ligado(p)
    gsob(gitdir, p, "-c", "core.hooksPath=/dev/null", "commit", "-q", "--allow-empty", "-m",
         "ambiente: salvar\n\nCodigo-HEAD: abcdef1234567")
    escrever(GLOBAL, "[core]\n\thooksPath = /caminho/sem/nada\n")
    novo = p + "-novo"
    os.rename(p, novo)
    rc, saida = rodar(["estado"], novo)
    conferir("os três alertas saem com saída 0: hooksPath global, sha que sumiu e projeto movido",
             rc == 0 and "ALERTA: core.hooksPath global" in saida and "não existe no código" in saida
             and "mudou de pasta" in saida)
    escrever(GLOBAL, "")
    p2 = projeto_novo("nao-sha", SO_PLANOS)
    rodar(["iniciar"], p2)
    gsob(S.ligado(p2), p2, "-c", "core.hooksPath=/dev/null", "commit", "-q", "--allow-empty", "-m",
         "ambiente: salvar\n\nCodigo-HEAD: a;b")
    _, saida = rodar(["estado"], p2)
    conferir("um Codigo-HEAD que não é sha sai em alerta, sem rodar nada",
             "ALERTA: a ponte do último commit do ambiente não é um sha" in saida)


def caso_remoto_sem_terminal():
    p = projeto_novo("sem-terminal", TUDO_APARTE)
    rodar(["iniciar"], p)
    gitdir = S.ligado(p)
    r = subprocess.run([sys.executable, "-c", CODIGO.format(aqui=AQUI), json.dumps(["remoto", URL])], cwd=p,
                       env=env_teste(p), stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False)
    saida = r.stdout + r.stderr
    conferir("sem terminal, o remoto sai 1 e diz que quem escolhe é o dev",
             "RESULT:1" in saida and "quem escolhe o remoto é o dev" in saida)
    conferir("sem terminal, nada é gravado: sem remoto e sem confirmação",
             gsob(gitdir, p, "remote", "get-url", C.REMOTO).returncode != 0
             and not os.path.exists(os.path.join(gitdir, C.ARQ_REMOTO_CONFIRMADO)))
    conferir("a credencial não sai na saída", USUARIO not in saida and SENHA not in saida)


def caso_remoto_pty():
    p = projeto_novo("remoto", TUDO_APARTE)
    rodar(["iniciar"], p)
    gitdir = S.ligado(p)
    rc, antes, texto = remoto_pty(p, URL, "s")
    conferir("o remoto pelo terminal sai 0 depois da confirmação", rc == 0)
    conferir("o aviso de saída de dado aparece antes da confirmação",
             "para fora deste computador" in " ".join(antes.split()))  # no terminal ele quebra entre palavras
    conferir("a credencial não aparece em nenhuma saída", USUARIO not in texto and SENHA not in texto)
    conferir("o remoto ambiente guarda a URL", gsob(gitdir, p, "remote", "get-url", C.REMOTO).stdout.strip() == URL)
    confirmado = ler(os.path.join(gitdir, C.ARQ_REMOTO_CONFIRMADO))
    conferir("o prumo/remoto-confirmado leva o host normalizado numa linha só", confirmado == HOST + "\n")
    conferir("o sobreposto e a varredura leem o mesmo host confirmado",
             S._host_confirmado(p) == V.host_confirmado(gitdir) == HOST)
    conferir("o remoto confirmado regrava o git.resumo com o host",
             HOST in json.loads(ler(os.path.join(p, S.ARQ_KIT)))["git"]["resumo"])
    sha = gsob(gitdir, p, "rev-parse", "HEAD").stdout.strip()
    gsob(gitdir, p, "update-ref", "refs/remotes/ambiente/main", sha)
    rc2, antes2, texto2 = remoto_pty(p, URL2, "s")
    conferir("uma URL nova pede a confirmação de novo e apaga o rastreio do remoto antigo",
             rc2 == 0 and "[s/N]" in antes2
             and gsob(gitdir, p, "for-each-ref", "refs/remotes/ambiente/").stdout.strip() == "")
    conferir("a URL nova confirma o host novo", ler(os.path.join(gitdir, C.ARQ_REMOTO_CONFIRMADO)) == "outro.exemplo.test\n")


def caso_usos():
    p = projeto_novo("sem-aparte", SEM_APARTE)
    rc, saida = rodar(["iniciar"], p)
    conferir("sem grupo à parte, o iniciar sai 1 e manda escolher o atalho 4",
             rc == 1 and "atalho 4" in saida and S.ligado(p) is None)
    q = projeto_novo("usos", SO_PLANOS)
    rodar(["iniciar"], q)
    conferir("subcomando desconhecido sai 2", rodar(["nada"], q)[0] == 2)
    conferir("remoto sem URL sai 2", rodar(["remoto"], q)[0] == 2)
    conferir("remoto com URL vazia sai 2, antes de pedir confirmação", rodar(["remoto", ""], q)[0] == 2)
    conferir("remoto com URL sem host sai 2", rodar(["remoto", "https://"], q)[0] == 2)


def caso_remoto_local():
    """Um servidor bare num caminho local ou em file:// é remoto válido: confirma, grava 'local' e o resumo cita."""
    servidor = os.path.join(TMP, "servidores", "ambiente.git")
    os.makedirs(os.path.dirname(servidor), exist_ok=True)
    git("init", "-q", "--bare", servidor)
    for nome, url in (("local-caminho", servidor), ("local-file", "file://" + servidor)):
        p = projeto_novo(nome, TUDO_APARTE)
        rodar(["iniciar"], p)
        gitdir = S.ligado(p)
        rc, antes, _ = remoto_pty(p, url, "s")
        conferir(f"{nome}: o remoto local pelo terminal pede a confirmação e sai 0", rc == 0 and "[s/N]" in antes)
        conferir(f"{nome}: o prumo/remoto-confirmado leva 'local' numa linha só",
                 ler(os.path.join(gitdir, C.ARQ_REMOTO_CONFIRMADO)) == "local\n")
        conferir(f"{nome}: o git.resumo do kit.json cita 'local'",
                 "local" in json.loads(ler(os.path.join(p, S.ARQ_KIT)))["git"]["resumo"])


def caso_objetos_ficam_no_ambiente():
    """GIT_OBJECT_DIRECTORY e GIT_COMMON_DIR herdados não levam os objetos do salvar para fora do ambiente."""
    p = projeto_novo("objetos", SO_PLANOS)
    rodar(["iniciar"], p)
    gitdir = S.ligado(p)
    alheio = os.path.join(TMP, "alheio.git")
    git("init", "-q", "--bare", alheio)
    escrever(os.path.join(p, "spec", "estado.md"), "estado novo\n")
    os.environ.update(GIT_OBJECT_DIRECTORY=os.path.join(alheio, "objects"), GIT_COMMON_DIR=alheio)
    try:
        rc, saida = rodar(["salvar"], p)
    finally:
        for k in ("GIT_OBJECT_DIRECTORY", "GIT_COMMON_DIR"):
            del os.environ[k]
    fsck = gsob(gitdir, p, "fsck", "--full")
    conferir("com as variáveis de objetos no ambiente, o commit do salvar fica inteiro no sobreposto",
             rc == 0 and fsck.returncode == 0 and commits(gitdir, p) == 2
             and gsob(gitdir, p, "show", "HEAD:spec/estado.md").stdout == "estado novo\n")


def main():
    antigo = {k: os.environ.get(k) for k in VARS}
    os.makedirs(CASA)
    escrever(GLOBAL, "")
    os.environ.update(IDENTIDADE, HOME=CASA, GIT_CONFIG_GLOBAL=GLOBAL)
    for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_COMMON_DIR"):
        os.environ.pop(k, None)
    try:
        caso_iniciar_sem_commit()
        caso_trailers()
        caso_mapa()
        caso_pathspec()
        caso_estado()
        caso_tres_alertas()
        caso_remoto_sem_terminal()
        caso_remoto_pty()
        caso_remoto_local()
        caso_usos()
        caso_objetos_ficam_no_ambiente()
    finally:
        for k, v in antigo.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"\n{len(FALHAS)} falha(s)")
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
