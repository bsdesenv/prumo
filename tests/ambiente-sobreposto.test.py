#!/usr/bin/env python3
"""Prova do sobreposto do prumo ambiente (instalador/ambiente/sobreposto.py, AC-2303, AC-2311, AC-2318): a criação,
a ligação, os ganchos, o info/exclude, o prumo/caminhos, a recusa do pre-commit, o regravar, o projeto movido e
copiado, o desligar e o gravar_resumo do kit.json.

O HOME e o GIT_CONFIG_GLOBAL ficam num tempdir, e nada toca o $HOME real. O git de verdade roda só em projetos de
prova dentro desse mesmo tempdir. O ambiente do processo é restaurado no fim.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)

from instalador import destinos as D  # noqa: E402
from instalador import problemas as P  # noqa: E402
from instalador.ambiente import sobreposto as S  # noqa: E402
from instalador.ambiente.contrato import ContratoAmbiente as C  # noqa: E402

FALHAS = []
VARS = ("HOME", "GIT_CONFIG_GLOBAL", "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE",
        "GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL")
IDENTIDADE = {"GIT_AUTHOR_NAME": "prova", "GIT_AUTHOR_EMAIL": "prova@exemplo.test",
              "GIT_COMMITTER_NAME": "prova", "GIT_COMMITTER_EMAIL": "prova@exemplo.test"}
# Spec junto com o código, os planos à parte, o agente e as instruções só nesta máquina (o "Personalizado").
SPEC_PROJETO = {"spec": D.PROJETO, "planos": D.APARTE, "agente": D.MAQUINA, "instrucoes": D.MAQUINA}
TUDO_APARTE = dict(D.ATALHOS["aparte"])
HOST = "github.com/org/ambiente"
ARQUIVOS_DO_PLANO = ("docs/plans/151226-x.md", "spec/estado.md")
GANCHOS = ("pre-commit", "pre-push", "varredura.py")


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        FALHAS.append(nome)


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)


def sob(gitdir, projeto, *args):
    """O git do sobreposto, com a pasta do projeto como árvore de trabalho."""
    return C.git_sobreposto(gitdir, os.path.realpath(projeto), *args)


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


def lista_local(pasta):
    """As linhas do git config --local do projeto: o que a ligação acrescenta é a diferença."""
    return set(git("config", "--local", "--list", cwd=pasta).stdout.splitlines())


def gits_na_arvore(pasta):
    """Os .git que existem dentro da árvore: a prova de que nenhum .git novo entrou no projeto."""
    return sorted(os.path.join(r, ".git") for r, dirs, arqs in os.walk(os.path.realpath(pasta))
                  if ".git" in dirs or ".git" in arqs)


def pathspec_de(gitdir):
    """O pathspec do prumo/caminhos: a linha com ! vira exclusão do git (a grafia do git, não a do arquivo)."""
    linhas = ler(os.path.join(gitdir, C.ARQ_CAMINHOS)).split()
    return [":(exclude)" + linha[1:] if linha.startswith("!") else linha for linha in linhas]


def novo_projeto(pasta):
    """Um repositório git de prova: código, o ambiente (docs/plans, spec/estado.md) e a configuração do agente."""
    os.makedirs(pasta)
    git("init", "-q", cwd=pasta)
    arquivos = {"app.py": "x = 1\n", "docs/plans/151226-x.md": "plano\n", "spec/estado.md": "estado\n",
                "spec/regras.md": "regra\n", ".claude/settings.local.json": "{}\n",
                ".claude/hooks/safety-net.log": "log\n", "CLAUDE.md": "instruções\n"}
    for rel, texto in arquivos.items():
        escrever(os.path.join(pasta, rel), texto)
    return pasta


def provas_de_criacao(tmp, home):
    """A recusa, o git-dir, a ligação, os ganchos, o info/exclude e a ASM-2303."""
    fora = os.path.join(tmp, "casa", "solta")
    os.makedirs(fora)
    try:
        S.criar(fora, SPEC_PROJETO)
        motivo = ""
    except S.ErroSobreposto as e:
        motivo = str(e)
    conferir("criar recusa projeto fora de repositório git, com o motivo (o git init)", "git init" in motivo)
    conferir("a recusa não cria sobreposto nem ligação", S.ligado(fora) is None
             and (not os.path.isdir(C.BASE) or not os.listdir(C.BASE)))

    try:
        S.criar(fora, {"spec": D.MAQUINA, "planos": D.PROJETO, "agente": D.MAQUINA, "instrucoes": D.MAQUINA})
        recusou_destino = False
    except D.ErroDestinos:
        recusou_destino = True
    conferir("criar recusa a combinação de destinos recusada, antes de tocar no disco", recusou_destino)

    projeto = novo_projeto(os.path.join(tmp, "casa", "app"))
    real = os.path.realpath(projeto)
    topo_antes = git("rev-parse", "--show-toplevel", cwd=projeto).stdout.strip()
    lista_antes = lista_local(projeto)
    gitdir = S.criar(projeto, SPEC_PROJETO)

    conferir("o git-dir fica em HOME/.prumo/ambientes/<nome do sobreposto>",
             gitdir == os.path.join(home, ".prumo", "ambientes", C.nome_do_sobreposto(projeto)))
    cfg = {k: sob(gitdir, projeto, "config", "--get", k).stdout.strip()
           for k in ("core.worktree", "core.bare", "status.showUntrackedFiles", C.CHAVE_PROJETO)}
    conferir("o git-dir traz core.worktree, core.bare=false, status.showUntrackedFiles=no e prumo.projeto",
             cfg == {"core.worktree": real, "core.bare": "false", "status.showUntrackedFiles": "no",
                     C.CHAVE_PROJETO: real})
    conferir("o projeto ganha só prumo.ambiente no .git/config local, com o git-dir",
             S.ligado(projeto) == gitdir and lista_local(projeto) - lista_antes == {f"{C.CHAVE_AMBIENTE}={gitdir}"}
             and lista_antes - lista_local(projeto) == set())
    conferir("nenhum .git novo dentro do projeto (só o original)", gits_na_arvore(projeto) == [os.path.join(real, ".git")])
    conferir("git rev-parse --show-toplevel no projeto não muda",
             git("rev-parse", "--show-toplevel", cwd=projeto).stdout.strip() == topo_antes == real)

    conferir("prumo/caminhos traz o que o destino manda aparte, com as negadas depois",
             ler(os.path.join(gitdir, C.ARQ_CAMINHOS)) == "\n".join(D.caminhos_aparte(SPEC_PROJETO, D.GRUPOS_PADRAO)) + "\n")
    conferir("o info/exclude traz as negações do sobreposto, com a /* na frente",
             ler(os.path.join(gitdir, "info", "exclude")) == "\n".join(D.negacoes_sobreposto(SPEC_PROJETO, D.GRUPOS_PADRAO)) + "\n")
    origem = os.path.join(AQUI, "instalador", "ambiente")
    copias = {"pre-commit": os.path.join(origem, "ganchos", "pre-commit"),
              "pre-push": os.path.join(origem, "ganchos", "pre-push"), "varredura.py": os.path.join(origem, "varredura.py")}
    conferir("os ganchos e a varredura estão em hooks/, executáveis e iguais ao pacote",
             all(os.access(os.path.join(gitdir, "hooks", n), os.X_OK)
                 and ler(os.path.join(gitdir, "hooks", n)) == ler(copias[n]) for n in GANCHOS))

    return projeto, gitdir


def provas_de_commit(projeto, gitdir):
    """ASM-2303: o git do sobreposto (add, commit, status) vale na pasta do projeto."""
    sob(gitdir, projeto, "add", ARQUIVOS_DO_PLANO[0])
    commit = sob(gitdir, projeto, "-c", f"core.hooksPath={gitdir}/hooks", "commit", "-q", "-m", "plano: prova")
    conferir("o commit pelo sobreposto passa pelo pre-commit (o caminho aparte entra)", commit.returncode == 0)
    conferir("o arquivo fica no sobreposto e não no git do projeto",
             ARQUIVOS_DO_PLANO[0] in sob(gitdir, projeto, "ls-files").stdout.split()
             and git("ls-files", cwd=projeto).stdout.strip() == "")
    escrever(os.path.join(projeto, ARQUIVOS_DO_PLANO[0]), "plano 2\n")
    st = sob(gitdir, projeto, "status", "--porcelain").stdout
    conferir("o status do sobreposto vê a mudança do arquivo na pasta do projeto",
             "M docs/plans/151226-x.md" in st and ler(os.path.join(projeto, ARQUIVOS_DO_PLANO[0])) == "plano 2\n")


def listagem(projeto, gitdir, *pathspec):
    """O ls-files -o do sobreposto pelo info/exclude do git-dir. Não é o --exclude-standard: esse lê o .gitignore
    do projeto, e um .gitignore em lista branca esconderia o plano."""
    exclude = os.path.join(gitdir, "info", "exclude")
    r = sob(gitdir, projeto, "ls-files", "-z", "-o", "-X", exclude, "--", *pathspec)
    return [n for n in r.stdout.split("\0") if n]


def provas_de_listagem(projeto, gitdir):
    """O ls-files -o -X <git-dir>/info/exclude, com o pathspec de prumo/caminhos, lista só o ambiente, também com o
    .gitignore do projeto em lista branca."""
    conferir("sem pathspec, o ls-files -o pelo info/exclude só mostra o ambiente",
             sorted(listagem(projeto, gitdir)) == sorted(ARQUIVOS_DO_PLANO))
    conferir("com o pathspec de prumo/caminhos, o ls-files -o lista os arquivos do ambiente e não o código",
             sorted(listagem(projeto, gitdir, *pathspec_de(gitdir))) == sorted(ARQUIVOS_DO_PLANO))

    escrever(os.path.join(projeto, ".gitignore"), "*\n!*.py\n")
    armadilha = sob(gitdir, projeto, "ls-files", "-o", "--exclude-standard", "--", *pathspec_de(gitdir)).stdout.split()
    conferir("controle: com --exclude-standard, o .gitignore em lista branca esconde o plano (por isso o -X)",
             "docs/plans/151226-x.md" not in armadilha)
    branca = listagem(projeto, gitdir, *pathspec_de(gitdir))
    conferir("com .gitignore em lista branca, o pathspec ainda deixa o código (app.py) de fora",
             "app.py" not in branca)
    conferir("com .gitignore em lista branca, o ls-files -o com o pathspec lista o ambiente (a prova do plano)",
             sorted(branca) == sorted(ARQUIVOS_DO_PLANO))
    os.remove(os.path.join(projeto, ".gitignore"))


def provas_de_recusa(projeto, gitdir):
    """O pre-commit recusa o git add -f de um caminho fora, do settings.local.json e do safety-net.log."""
    recusados = []
    for rel in ("app.py", ".claude/settings.local.json", ".claude/hooks/safety-net.log"):
        sob(gitdir, projeto, "add", "-f", rel)
        r = sob(gitdir, projeto, "-c", f"core.hooksPath={gitdir}/hooks", "commit", "-q", "-m", "prova: recusa")
        recusados.append(r.returncode != 0 and "não pode entrar no repositório do ambiente" in r.stdout + r.stderr)
        sob(gitdir, projeto, "rm", "-q", "--cached", rel)
    conferir("o pre-commit recusa o add -f de app.py, de settings.local.json e de safety-net.log",
             recusados == [True, True, True])
    conferir("depois das recusas, o sobreposto segue com o commit do plano",
             sob(gitdir, projeto, "log", "--oneline").returncode == 0)


def provas_de_reuso(projeto, gitdir, tmp):
    """Criar de novo é idempotente; o regravar estragado volta; o projeto movido religa; a cópia não rouba."""
    lista_antes = lista_local(projeto)
    gitdir2 = S.criar(projeto, SPEC_PROJETO)
    conferir("criar de novo é idempotente: o mesmo git-dir, sem erro, e a ligação não muda",
             gitdir2 == gitdir and lista_local(projeto) == lista_antes)

    origem = os.path.join(AQUI, "instalador", "ambiente")
    pares = [(os.path.join(gitdir, "hooks", n), os.path.join(origem, "ganchos", n)) for n in GANCHOS[:2]]
    pares.append((os.path.join(gitdir, "hooks", "varredura.py"), os.path.join(origem, "varredura.py")))
    exclude = os.path.join(gitdir, "info", "exclude")
    caminhos = os.path.join(gitdir, C.ARQ_CAMINHOS)
    certos = {p: ler(p) for p, _ in pares}
    for p, _ in pares:
        escrever(p, "quebrado\n")
        os.chmod(p, 0o644)
    escrever(exclude, "lixo\n")
    escrever(caminhos, "lixo\n")
    S.regravar(gitdir, SPEC_PROJETO)
    conferir("regravar põe de volta os ganchos e a varredura, executáveis e iguais ao pacote",
             all(ler(p) == ler(fonte) == certos[p] and os.access(p, os.X_OK) for p, fonte in pares))
    conferir("regravar põe de volta o info/exclude e o prumo/caminhos",
             ler(exclude) == "\n".join(D.negacoes_sobreposto(SPEC_PROJETO, D.GRUPOS_PADRAO)) + "\n"
             and ler(caminhos) == "\n".join(D.caminhos_aparte(SPEC_PROJETO, D.GRUPOS_PADRAO)) + "\n")

    nova = os.path.join(tmp, "casa", "movido")
    os.rename(projeto, nova)
    conferir("a pasta movida, antes de criar de novo, não é de outra pasta: outra_pasta dá None",
             S.outra_pasta(gitdir, os.path.realpath(nova)) is None)
    g_nova = S.criar(nova, SPEC_PROJETO)
    conferir("o projeto movido religa ao mesmo git-dir, sem criar outro",
             g_nova == gitdir and S.ligado(nova) == gitdir and os.path.isfile(os.path.join(gitdir, "HEAD")))
    conferir("o projeto movido tem o core.worktree e o prumo.projeto consertados para a pasta nova",
             sob(gitdir, nova, "config", "--get", "core.worktree").stdout.strip() == os.path.realpath(nova)
             and sob(gitdir, nova, "config", "--get", C.CHAVE_PROJETO).stdout.strip() == os.path.realpath(nova))
    conferir("o projeto movido vê o sobreposto pela pasta nova (o commit do plano continua)",
             sob(gitdir, nova, "log", "--oneline").returncode == 0)

    copia = os.path.join(tmp, "casa", "copia")
    shutil.copytree(nova, copia)
    conferir("a cópia, antes de criar o ambiente dela, obedece à pasta do original",
             S.outra_pasta(gitdir, os.path.realpath(copia)) == os.path.realpath(nova))
    g_copia = S.criar(copia, SPEC_PROJETO)
    conferir("uma cópia do projeto (com o mesmo .git/config) ganha outro git-dir e não rouba o original",
             g_copia != gitdir and sob(gitdir, nova, "config", "--get", "core.worktree").stdout.strip()
             == os.path.realpath(nova) and S.ligado(nova) == gitdir and S.ligado(copia) == g_copia)
    provas_de_worktree_do_bare(tmp)
    return nova


def provas_de_worktree_do_bare(tmp):
    """Um repositório bare com duas worktrees do mesmo ambiente: a dona apagada não deixa a outra com dona."""
    base = novo_projeto(os.path.join(tmp, "casa", "base"))
    git("add", "-A", cwd=base)
    git("commit", "-qm", "inicio", cwd=base)
    bare = os.path.join(tmp, "casa", "bare.git")
    git("clone", "-q", "--bare", base, bare, cwd=tmp)
    w1, w2 = os.path.join(tmp, "casa", "w1"), os.path.join(tmp, "casa", "w2")
    git("--git-dir", bare, "worktree", "add", "-q", "--detach", w1, cwd=tmp)
    git("--git-dir", bare, "worktree", "add", "-q", "--detach", w2, cwd=tmp)
    gitdir = S.criar(w1, SPEC_PROJETO)
    conferir("na worktree, a outra worktree do mesmo ambiente é a dona da pasta",
             S.outra_pasta(gitdir, os.path.realpath(w2)) == os.path.realpath(w1))
    shutil.rmtree(w1)
    conferir("com a worktree dona apagada, a outra não tem dona no bare: None",
             S.outra_pasta(gitdir, os.path.realpath(w2)) is None)


def provas_de_desligar(tmp):
    """O desligar tira só a ligação; o git-dir segue existindo."""
    projeto = novo_projeto(os.path.join(tmp, "casa", "desliga"))
    gitdir = S.criar(projeto, SPEC_PROJETO)
    S.desligar(projeto)
    S.desligar(projeto)  # de novo, sem erro
    conferir("desligar tira só a ligação do projeto: o git-dir segue existindo",
             S.ligado(projeto) is None and os.path.isfile(os.path.join(gitdir, "HEAD"))
             and not any(l.startswith(C.CHAVE_AMBIENTE) for l in lista_local(projeto)))


def _kit(destinos, resumo="antigo"):
    """Um kit.json de prova: o bloco git com destinos, fora, mensagem e um resumo antigo, e uma chave alheia."""
    return {"nome": "app", "git": {"destinos": dict(destinos), "fora": [], "mensagem": "neutra", "resumo": resumo},
            "opcionais": {"x": True}}


def _gravar_kit(projeto, dados):
    escrever(os.path.join(projeto, S.ARQ_KIT), json.dumps(dados, indent=1, ensure_ascii=False) + "\n")


def _resumo(projeto):
    return json.loads(ler(os.path.join(projeto, S.ARQ_KIT)))["git"]["resumo"]


def provas_de_resumo(tmp, home):
    """O gravar_resumo reescreve só git.resumo, a partir dos destinos e do remoto confirmado, e não toca o kit sem
    git.destinos."""
    rp = novo_projeto(os.path.join(tmp, "casa", "resumo"))
    gitdir = S.criar(rp, SPEC_PROJETO)
    _gravar_kit(rp, _kit(SPEC_PROJETO))
    antes = json.loads(ler(os.path.join(rp, S.ARQ_KIT)))
    conferir("gravar_resumo com spec no projeto e sem o remoto diz sem remoto, e só mexe no git.resumo",
             S.gravar_resumo(rp) and "sem remoto" in _resumo(rp)
             and [k for k in json.loads(ler(os.path.join(rp, S.ARQ_KIT)))["git"]] == ["destinos", "fora", "mensagem", "resumo"]
             and json.loads(ler(os.path.join(rp, S.ARQ_KIT)))["git"]["destinos"] == antes["git"]["destinos"]
             and json.loads(ler(os.path.join(rp, S.ARQ_KIT)))["opcionais"] == antes["opcionais"])

    escrever(os.path.join(gitdir, C.ARQ_REMOTO_CONFIRMADO), HOST + "\n")
    S.gravar_resumo(rp)
    frase = _resumo(rp)
    conferir("com o remoto confirmado e spec no projeto, diz com remoto (veja `prumo ambiente estado`), sem o host",
             frase.startswith("Personalizado: ") and "com remoto (veja `prumo ambiente estado`)" in frase
             and HOST not in frase)

    _gravar_kit(rp, _kit(TUDO_APARTE))
    os.remove(os.path.join(gitdir, C.ARQ_REMOTO_CONFIRMADO))
    S.gravar_resumo(rp)
    conferir("spec aparte sem o remoto confirmado diz sem remoto", "sem remoto" in _resumo(rp))

    escrever(os.path.join(gitdir, C.ARQ_REMOTO_CONFIRMADO), HOST + "\n")
    _gravar_kit(rp, _kit(TUDO_APARTE))
    S.gravar_resumo(rp)
    frase = _resumo(rp)
    conferir("spec aparte com o remoto confirmado diz enviado ao host, sem caminho local nem credencial",
             f"enviado a {HOST}" in frase and home not in frase and "@" not in frase)

    sem_destinos = {"nome": "app", "git": {"fora": ["a"]}}
    _gravar_kit(rp, sem_destinos)
    caminho_kit = os.path.join(rp, S.ARQ_KIT)
    with open(caminho_kit, "rb") as f:
        bruto = f.read()
    conferir("o kit sem git.destinos (o legado) não é tocado: bytes iguais, gravar_resumo devolve False",
             S.gravar_resumo(rp) is False and open(caminho_kit, "rb").read() == bruto)

    sem_arquivo = novo_projeto(os.path.join(tmp, "casa", "sem-kit"))
    conferir("sem kit.json, gravar_resumo não cria o arquivo", S.gravar_resumo(sem_arquivo) is False
             and not os.path.exists(os.path.join(sem_arquivo, S.ARQ_KIT)))

    escrever(os.path.join(rp, S.ARQ_KIT), "{ quebrado")
    try:
        S.gravar_resumo(rp)
        recusou = False
    except S.ErroSobreposto:
        recusou = True
    conferir("um kit.json que não lê é recusado e não é sobrescrito",
             recusou and ler(os.path.join(rp, S.ARQ_KIT)) == "{ quebrado")


def provas_do_aviso_de_link(tmp):
    pasta, rel = os.path.join(tmp, "aviso"), "docs/com espaco.md"
    escrever(os.path.join(pasta, rel), "x\n")
    git("init", "-q", pasta)
    gitdir = os.path.join(pasta, ".git")
    antes = (rel + " é um link para docs/alvo.md, que não existe mais. Aponte-o para o arquivo certo, ou apague-o, e "
             "rode `%s salvar`." % P.AMBIENTE)
    dica = " Para tirar do ambiente, rode `%s salvar --apagar 'docs/com espaco.md'`." % P.AMBIENTE

    def aviso(**mais):
        return S.aviso_de_link(rel, "docs/alvo.md", pasta, gitdir, **mais)

    conferir("fora do índice, o aviso do link é o de antes", aviso() == antes)
    conferir("o link que vem do servidor leva o comando antes de estar no índice", aviso(chega=True) == antes + dica)
    sob(gitdir, pasta, "add", "--", rel)
    conferir("no índice, o aviso do link leva o comando, com o nome entre aspas", aviso() == antes + dica)


def provas(tmp, home):
    provas_do_aviso_de_link(tmp)
    projeto, gitdir = provas_de_criacao(tmp, home)
    provas_de_listagem(projeto, gitdir)  # antes do commit: o ls-files -o só vê o que ainda não é rastreado
    provas_de_commit(projeto, gitdir)
    provas_de_recusa(projeto, gitdir)
    provas_de_reuso(projeto, gitdir, tmp)
    provas_de_desligar(tmp)
    provas_de_resumo(tmp, home)


def main():
    tmp = tempfile.mkdtemp(prefix="ambiente-sobreposto-")
    antes = {k: os.environ.get(k) for k in VARS}
    try:
        home = os.path.join(tmp, "home")
        os.makedirs(home)
        os.environ["HOME"] = home
        os.environ["GIT_CONFIG_GLOBAL"] = os.devnull
        for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
            os.environ.pop(k, None)
        os.environ.update(IDENTIDADE)
        provas(tmp, home)
    finally:
        for k, v in antes.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(tmp, ignore_errors=True)


main()
print(f"ambiente-sobreposto: {len(FALHAS)} falha(s)")
sys.exit(1 if FALHAS else 0)
