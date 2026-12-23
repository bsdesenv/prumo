#!/usr/bin/env python3
"""Prova do clonar do prumo ambiente (instalador/ambiente/clonar.py, AC-2309, AC-2318): o ambiente de um servidor
bare chega a um projeto clonado da forja, sem pisar em nada.

O HOME e o GIT_CONFIG_GLOBAL ficam num tempdir, e nada toca o $HOME real. Os "servidores" são repositórios --bare
locais; o "servidor fora" é uma URL file:// para uma pasta que não existe, e a URL com credencial aponta para uma
porta fechada. O ambiente do processo é restaurado no fim.
"""
import contextlib
import io
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)

from instalador import destinos as D  # noqa: E402
from instalador import git as git_do_kit  # noqa: E402
from instalador.ambiente import clonar as K  # noqa: E402
from instalador.ambiente import sobreposto as S  # noqa: E402
from instalador.ambiente.contrato import ContratoAmbiente as C  # noqa: E402

FALHAS = []
VARS = ("HOME", "GIT_CONFIG_GLOBAL", "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_TERMINAL_PROMPT",
        "GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL")
IDENTIDADE = {"GIT_AUTHOR_NAME": "prova", "GIT_AUTHOR_EMAIL": "prova@exemplo.test",
              "GIT_COMMITTER_NAME": "prova", "GIT_COMMITTER_EMAIL": "prova@exemplo.test"}
TUDO_APARTE = dict(D.ATALHOS["aparte"])
KIT_APARTE = {"git": {"destinos": TUDO_APARTE, "resumo": "velho", "trava": True}}
KIT_JUNTO = {"git": {"destinos": dict(D.ATALHOS["junto"]), "trava": True}}
ORIGEM = "github.com/org/app"
ORIGIN_DO_PROJETO = "git" + "@github.com:org/app.git"
ARQUIVOS = {"docs/plans/151226-x.md": "plano\n", "spec/estado.md": "estado\n", "spec/regras.md": "regra\n",
            "CLAUDE.md": "instruções\n"}
HEAD_QUE_NAO_EXISTE = "0123456789abcdef0123456789abcdef01234567"


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        FALHAS.append(nome)


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)


def sob(gitdir, projeto, *args):
    return C.git_sobreposto(gitdir, os.path.realpath(projeto), *args)


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


def kit_texto(kit):
    return json.dumps(kit, indent=1, ensure_ascii=False) + "\n"


def montar_servidor(tmp, nome, trailers=None, kit=KIT_APARTE, extras=None):
    """Um servidor --bare com o ambiente de um projeto de prova: o autor cria o sobreposto, commita com os
    trailers dados (os ausentes não entram) e envia. O kit None não grava kit.json; extras são arquivos que o
    commit leva por cima dos ganchos (add -f e --no-verify), como um servidor adulterado."""
    autor = os.path.join(tmp, "autor-" + nome)
    os.makedirs(autor)
    git("init", "-q", cwd=autor)
    arquivos = dict(ARQUIVOS, **(extras or {}))
    if kit is not None:
        arquivos["spec/_fontes/kit.json"] = kit_texto(kit)
    for rel, texto in arquivos.items():
        escrever(os.path.join(autor, rel), texto)
    gitdir = S.criar(autor, TUDO_APARTE)
    sob(gitdir, autor, "add", "-f", "--", *arquivos)
    corpo = "\n".join(f"{k}: {v}" for k, v in (trailers or {}).items())
    sob(gitdir, autor, "commit", "-q", "--no-verify", "-m", "ambiente: prova", *(["-m", corpo] if corpo else []))
    servidor = os.path.join(tmp, f"servidor-{nome}.git")
    git("init", "-q", "--bare", servidor)
    envio = sob(gitdir, autor, "push", "-q", "--no-verify", servidor, "main")
    conferir(f"o servidor de prova {nome} recebeu o ambiente", envio.returncode == 0)
    return servidor


def novo_clone(tmp, nome, origin=ORIGIN_DO_PROJETO):
    """O projeto clonado da forja: um repositório git com um commit de código e, se pedido, o origin."""
    pasta = os.path.join(tmp, nome)
    os.makedirs(pasta)
    git("init", "-q", cwd=pasta)
    if origin:
        git("remote", "add", "origin", origin, cwd=pasta)
    escrever(os.path.join(pasta, "app.py"), "x = 1\n")
    git("add", "app.py", cwd=pasta)
    git("commit", "-q", "-m", "código", cwd=pasta)
    return pasta


def rodar(projeto, url, cwd=None):
    """O clonar em processo, com a saída e o erro capturados. Devolve (código, saída, erro)."""
    saida, erro = io.StringIO(), io.StringIO()
    antes = os.getcwd()
    try:
        os.chdir(cwd or projeto)
        with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(erro):
            codigo = K.AmbienteClonar.clonar(projeto, url)
    finally:
        os.chdir(antes)
    return codigo, saida.getvalue(), erro.getvalue()


def gitdir_de(projeto):
    return os.path.join(C.BASE, C.nome_do_sobreposto(projeto))


def sem_rastro_fora(projeto):
    """Sem o git-dir e sem a ligação: o arquivo que a pessoa já tinha fica."""
    return not os.path.lexists(gitdir_de(projeto)) and S.ligado(projeto) is None


def sem_rastro(projeto):
    """Nada ficou: o git-dir, a ligação e os arquivos do ambiente."""
    return (not os.path.lexists(gitdir_de(projeto)) and S.ligado(projeto) is None
            and git("config", "--local", "--get", C.CHAVE_AMBIENTE, cwd=projeto).returncode != 0
            and not os.path.exists(os.path.join(projeto, "spec"))
            and not os.path.exists(os.path.join(projeto, "CLAUDE.md")))


def provas_de_sucesso(tmp):
    servidor = montar_servidor(tmp, "ok", {C.TRAILER_ORIGEM: ORIGEM, C.TRAILER_INTEGRACAO: "desenv"})
    projeto = novo_clone(tmp, "app-ok")
    real = os.path.realpath(projeto)
    sub = os.path.join(projeto, "sub")
    os.makedirs(sub)
    codigo, saida, erro = rodar(projeto, "file://" + servidor, cwd=sub)
    gitdir = gitdir_de(projeto)
    conferir("o clonar sai 0, também rodando de uma subpasta, e sem aviso", codigo == 0 and erro == "" and "aviso" not in saida)
    conferir("os arquivos do ambiente aparecem no projeto, com o conteúdo do servidor",
             all(ler(os.path.join(projeto, rel)) == t for rel, t in ARQUIVOS.items())
             and os.path.isfile(os.path.join(projeto, "spec/_fontes/kit.json")))
    conferir("o sobreposto fica ligado, com o core.worktree no projeto e os ganchos executáveis",
             S.ligado(projeto) == gitdir
             and sob(gitdir, projeto, "config", "--get", "core.worktree").stdout.strip() == real
             and all(os.access(os.path.join(gitdir, "hooks", n), os.X_OK)
                     for n in ("pre-commit", "pre-push", "varredura.py")))
    conferir("o ramo main do sobreposto é o do servidor, com o remoto ambiente e o rastreio",
             sob(gitdir, projeto, "rev-parse", "main").stdout == git("rev-parse", "main", cwd=servidor).stdout
             and sob(gitdir, projeto, "rev-parse", "refs/remotes/ambiente/main").returncode == 0
             and sob(gitdir, projeto, "remote", "get-url", "ambiente").stdout.strip() == "file://" + servidor)
    exclude = ler(os.path.join(projeto, ".git", "info", "exclude")).splitlines()
    conferir("o exclude do projeto sai como o do kit.json recebido",
             all(linha in exclude for linha in D.linhas_exclude(TUDO_APARTE, D.GRUPOS_PADRAO)))
    conferir("o core.hooksPath do projeto sai como o do kit.json recebido (a trava)",
             git("config", "--local", "--get", "core.hooksPath", cwd=projeto).stdout.strip() == git_do_kit.HOOKS_PATH)
    conferir("o git do código não vê o ambiente: nenhum arquivo novo no status", git("status", "--porcelain", cwd=projeto).stdout == "")
    conferir("o prumo/remoto-confirmado leva uma linha só, o host de onde clonou",
             ler(os.path.join(gitdir, C.ARQ_REMOTO_CONFIRMADO)) == "local\n")
    kit = json.loads(ler(os.path.join(projeto, "spec/_fontes/kit.json")))
    conferir("o kit.json fica como veio do servidor", kit == KIT_APARTE)
    conferir("o clonar não deixa nada por salvar", sob(gitdir, projeto, "status", "--porcelain").stdout.strip() == "")

    # ASM-2302: o checkout-index sem -f não sobrescreve arquivo que já existe.
    alvo = os.path.join(projeto, "CLAUDE.md")
    escrever(alvo, "diferente\n")
    sem_f = sob(gitdir, projeto, "checkout-index", "-a")
    conferir(f"ASM-2302: o checkout-index sem -f deixa o arquivo diferente como está (saída {sem_f.returncode})",
             ler(alvo) == "diferente\n")
    sob(gitdir, projeto, "checkout-index", "-a", "-f")
    conferir("controle da ASM-2302: com -f o arquivo é sobrescrito, então a prova acima vale", ler(alvo) == "instruções\n")

    # com o sobreposto já ligado, o clonar recusa e manda ao estado, sem tocar no que existe
    antes = ler(alvo)
    codigo, saida, erro = rodar(projeto, "file://" + servidor)
    conferir("o sobreposto já ligado recusa (1) e manda ao estado, sem apagar o git-dir",
             codigo == 1 and "estado" in erro and S.ligado(projeto) == gitdir and os.path.isfile(os.path.join(gitdir, "HEAD"))
             and ler(alvo) == antes)

    # desligado (como o remover deixa), o git-dir muda de nome, ao lado, e o clonar segue
    S.desligar(projeto)
    with open(os.path.join(gitdir, "marca-do-antigo"), "w", encoding="utf-8") as f:
        f.write("x")
    antes_dos_antigos = set(glob.glob(gitdir + "-antigo-*"))
    codigo, saida, erro = rodar(projeto, "file://" + servidor + "-nao-existe")
    conferir("o desligado que sobrou: a busca que falha (4) o deixa no mesmo nome",
             codigo == 4 and os.path.isfile(os.path.join(gitdir, "marca-do-antigo"))
             and set(glob.glob(gitdir + "-antigo-*")) == antes_dos_antigos)
    codigo, saida, erro = rodar(projeto, "file://" + servidor)
    antigos = sorted(set(glob.glob(gitdir + "-antigo-*")) - antes_dos_antigos)
    conferir("o desligado que sobrou muda de nome, nada dele some, e o clonar segue (0) dizendo onde ficou",
             codigo == 0 and len(antigos) == 1 and os.path.isfile(os.path.join(antigos[0], "marca-do-antigo"))
             and S.ligado(projeto) == gitdir and not os.path.exists(os.path.join(gitdir, "marca-do-antigo"))
             and "tinha antes ficou guardado em " in saida and os.path.basename(antigos[0]) in saida)


def provas_de_origem(tmp):
    servidor = montar_servidor(tmp, "origem", {C.TRAILER_ORIGEM: ORIGEM})
    outro = novo_clone(tmp, "app-outro", origin="https://github.com/org/outro.git")
    codigo, saida, erro = rodar(outro, servidor)
    conferir("o origin diferente do gravado na ponte recusa (1), diz os dois e não deixa rastro",
             codigo == 1 and "github.com/org/outro" in erro and ORIGEM in erro and sem_rastro(outro))

    com_credencial = novo_clone(tmp, "app-cred", origin="https://dev:senha" + "@github.com:443/org/app.git?x=1")
    codigo, saida, erro = rodar(com_credencial, servidor)
    conferir("o origin igual depois de normalizado (usuário, senha, porta e consulta) passa",
             codigo == 0 and S.ligado(com_credencial) is not None)

    sem_origin = novo_clone(tmp, "app-sem-origin", origin=None)
    codigo, saida, erro = rodar(sem_origin, servidor)
    conferir("o projeto sem origin avisa e segue (0)",
             codigo == 0 and "aviso" in saida and "este projeto não tem" in saida and S.ligado(sem_origin) is not None)

    servidor_vazio = montar_servidor(tmp, "origem-vazia", {})
    com_origin = novo_clone(tmp, "app-com-origin")
    codigo, saida, erro = rodar(com_origin, servidor_vazio)
    conferir("o ambiente sem a origem gravada avisa e segue (0)",
             codigo == 0 and "aviso" in saida and "o ambiente não grava" in saida and S.ligado(com_origin) is not None)


def provas_de_arquivos(tmp):
    servidor = montar_servidor(tmp, "arquivos", {C.TRAILER_ORIGEM: ORIGEM})
    diferente = novo_clone(tmp, "app-diferente")
    plano = os.path.join(diferente, "docs/plans/151226-x.md")
    escrever(plano, "outro conteúdo\n")
    codigo, saida, erro = rodar(diferente, servidor)
    conferir("o arquivo do ambiente já no projeto e diferente recusa (1) e é listado",
             codigo == 1 and "docs/plans/151226-x.md" in erro)
    conferir("a recusa não deixa o git-dir, a ligação nem outro arquivo do ambiente, e o do dev fica como está",
             not os.path.lexists(gitdir_de(diferente)) and S.ligado(diferente) is None and ler(plano) == "outro conteúdo\n"
             and not os.path.exists(os.path.join(diferente, "spec")) and not os.path.exists(os.path.join(diferente, "CLAUDE.md")))

    igual = novo_clone(tmp, "app-igual")
    plano = os.path.join(igual, "docs/plans/151226-x.md")
    escrever(plano, "plano\n")
    antes = os.stat(plano).st_mtime_ns
    codigo, saida, erro = rodar(igual, servidor)
    conferir("o arquivo igual passa (0): o clonar não o reescreve e traz o resto",
             codigo == 0 and os.stat(plano).st_mtime_ns == antes and ler(plano) == "plano\n"
             and ler(os.path.join(igual, "spec/estado.md")) == "estado\n" and "1 já igual" in saida)
    conferir("o arquivo igual não aparece como mudado no sobreposto",
             "docs/plans" not in sob(gitdir_de(igual), igual, "status", "--porcelain").stdout)

    pasta = novo_clone(tmp, "app-pasta")
    escrever(os.path.join(pasta, "docs"), "um arquivo onde o ambiente quer uma pasta\n")
    codigo, saida, erro = rodar(pasta, servidor)
    conferir("um arquivo no lugar de uma pasta do ambiente recusa (1), sem rastro",
             codigo == 1 and "docs/plans/151226-x.md" in erro and not os.path.lexists(gitdir_de(pasta))
             and S.ligado(pasta) is None)

    adulterado = montar_servidor(tmp, "adulterado", {C.TRAILER_ORIGEM: ORIGEM}, extras={"codigo_do_servidor.py": "x = 2\n"})
    projeto = novo_clone(tmp, "app-adulterado")
    codigo, saida, erro = rodar(projeto, adulterado)
    conferir("o servidor com arquivo fora dos caminhos do ambiente recusa (1) e não escreve no projeto",
             codigo == 1 and "codigo_do_servidor.py" in erro and sem_rastro(projeto)
             and not os.path.exists(os.path.join(projeto, "codigo_do_servidor.py")))

    projeto = novo_clone(tmp, "app-falha-tardia")
    original = K._Clonagem.gravar_host

    def falha(_clonagem):
        raise S.ErroSobreposto("o kit.json não lê")

    K._Clonagem.gravar_host = falha
    try:
        codigo, saida, erro = rodar(projeto, servidor)
    finally:
        K._Clonagem.gravar_host = original
    conferir("a falha depois de ligar desfaz tudo: arquivos, ligação e git-dir saem (1)",
             codigo == 1 and "não lê" in erro and sem_rastro(projeto)
             and git("config", "--local", "--get", "core.hooksPath", cwd=projeto).returncode != 0)

    pede = novo_clone(tmp, "app-guardar")
    meu = os.path.join(pede, "docs/plans/151226-x.md")
    escrever(meu, "o meu\n")
    base = os.path.join(os.path.expanduser("~"), ".prumo", "guardados")
    original = K._Clonagem.gravar_host
    pedidos = []
    K._Clonagem.gravar_host = falha
    try:
        codigo = K.clonar(pede, servidor, io.StringIO(), io.StringIO(), pedidos.append)
    finally:
        K._Clonagem.gravar_host = original
    conferir("guardou e falhou depois: o arquivo da pessoa volta ao lugar, e a pasta dos guardados some",
             codigo == 1 and pedidos == [["docs/plans/151226-x.md"]] and ler(meu) == "o meu\n"
             and not glob.glob(os.path.join(base, "app-guardar-*")) and sem_rastro_fora(pede))

    do_codigo = novo_clone(tmp, "app-do-codigo")
    meu = os.path.join(do_codigo, "docs/plans/151226-x.md")
    escrever(meu, "o do código\n")
    git("add", "docs/plans/151226-x.md", cwd=do_codigo)
    pedidos, erro = [], io.StringIO()
    codigo = K.clonar(do_codigo, servidor, io.StringIO(), erro, pedidos.append)
    conferir("o arquivo que está no git do código recusa sem perguntar e fica como está",
             codigo == 1 and not pedidos and ler(meu) == "o do código\n" and "git do código" in erro.getvalue()
             and sem_rastro_fora(do_codigo))


def provas_do_kit(tmp):
    junto = montar_servidor(tmp, "junto", {C.TRAILER_ORIGEM: ORIGEM}, kit=KIT_JUNTO)
    projeto = novo_clone(tmp, "app-junto")
    codigo, saida, erro = rodar(projeto, junto)
    conferir("o kit.json sem grupo aparte recusa (1), diz por quê e não deixa rastro",
             codigo == 1 and "nenhum grupo à parte" in erro and sem_rastro(projeto))

    sem_kit = montar_servidor(tmp, "sem-kit", {C.TRAILER_ORIGEM: ORIGEM}, kit=None)
    projeto = novo_clone(tmp, "app-sem-kit")
    codigo, saida, erro = rodar(projeto, sem_kit)
    conferir("o servidor sem kit.json recusa (1), sem rastro", codigo == 1 and "kit.json" in erro and sem_rastro(projeto))


def provas_da_ponte(tmp):
    projeto = novo_clone(tmp, "app-ponte")
    injecao = "$(touch INJETADO) --upload-pack=touch"
    servidor = montar_servidor(tmp, "ponte-ruim", {C.TRAILER_HEAD: injecao, C.TRAILER_ORIGEM: ORIGEM})
    pasta_de_trabalho = os.path.join(tmp, "trabalho")
    os.makedirs(pasta_de_trabalho)
    codigo, saida, erro = rodar(projeto, servidor, cwd=pasta_de_trabalho)
    conferir("a ponte que não é sha avisa, segue (0), não repete o valor e não entra em comando",
             codigo == 0 and "não é um sha" in saida and "INJETADO" not in saida
             and not os.path.exists(os.path.join(pasta_de_trabalho, "INJETADO"))
             and not os.path.exists(os.path.join(projeto, "INJETADO")))

    ausente = montar_servidor(tmp, "ponte-ausente", {C.TRAILER_HEAD: HEAD_QUE_NAO_EXISTE, C.TRAILER_ORIGEM: ORIGEM})
    projeto2 = novo_clone(tmp, "app-ponte-ausente")
    codigo, saida, erro = rodar(projeto2, ausente)
    conferir("o sha da ponte que o código não tem avisa e segue (0)",
             codigo == 0 and "não existe aqui" in saida and HEAD_QUE_NAO_EXISTE[:12] in saida)

    projeto3 = novo_clone(tmp, "app-ponte-boa")
    head3 = git("rev-parse", "HEAD", cwd=projeto3).stdout.strip()
    boa = montar_servidor(tmp, "ponte-boa3", {C.TRAILER_HEAD: head3, C.TRAILER_ORIGEM: ORIGEM})
    codigo, saida, erro = rodar(projeto3, boa)
    conferir("o sha da ponte que o código tem passa sem aviso", codigo == 0 and "aviso" not in saida)


def provas_de_recusa_geral(tmp):
    projeto = novo_clone(tmp, "app-fora")
    url_com_senha = "https://usuario:segredo-do-dev" + "@127.0.0.1:1/org/ambiente.git"
    codigo, saida, erro = rodar(projeto, url_com_senha)
    conferir("o servidor que não responde sai 4, sem rastro e sem imprimir a credencial",
             codigo == 4 and "segredo-do-dev" not in saida + erro and sem_rastro(projeto))

    codigo, saida, erro = rodar(projeto, "file://" + os.path.join(tmp, "nao-existe"))
    conferir("o servidor file:// que não existe sai 4 e não deixa rastro", codigo == 4 and sem_rastro(projeto))

    vazio = os.path.join(tmp, "servidor-vazio.git")
    git("init", "-q", "--bare", vazio)
    codigo, saida, erro = rodar(projeto, vazio)
    conferir("o servidor sem o ramo main recusa (1), sem rastro", codigo == 1 and "main" in erro and sem_rastro(projeto))

    conferir("a URL vazia e a que parece opção são uso inválido (2)",
             rodar(projeto, "")[0] == 2 and rodar(projeto, "--upload-pack=touch")[0] == 2 and sem_rastro(projeto))

    solto = os.path.join(tmp, "solto")
    os.makedirs(solto)
    codigo, saida, erro = rodar(solto, vazio)
    conferir("o projeto que não é a raiz de um repositório git recusa (1)",
             codigo == 1 and "raiz de um repositório git" in erro and not os.path.lexists(gitdir_de(solto)))


def main():
    tmp = os.path.realpath(tempfile.mkdtemp(prefix="ambiente-clonar-"))
    antes = {k: os.environ.get(k) for k in VARS}
    try:
        home = os.path.join(tmp, "home")
        os.makedirs(home)
        os.environ["HOME"] = home
        os.environ["GIT_CONFIG_GLOBAL"] = os.devnull
        os.environ["GIT_TERMINAL_PROMPT"] = "0"
        for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
            os.environ.pop(k, None)
        os.environ.update(IDENTIDADE)
        provas_de_sucesso(tmp)
        provas_de_origem(tmp)
        provas_de_arquivos(tmp)
        provas_do_kit(tmp)
        provas_da_ponte(tmp)
        provas_de_recusa_geral(tmp)
        tamanho = len(open(K.__file__, encoding="utf-8").read().splitlines())
        conferir(f"o clonar.py fica no teto de 600 linhas ({tamanho})", tamanho <= 600)
    finally:
        for k, v in antes.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(tmp, ignore_errors=True)


main()
print(f"ambiente-clonar: {len(FALHAS)} falha(s)")
sys.exit(1 if FALHAS else 0)
