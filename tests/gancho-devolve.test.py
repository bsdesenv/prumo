#!/usr/bin/env python3
"""Prova do gancho que devolve na hora (D7, AC-3200): o post-checkout e o post-merge de pecas/hooks/.

Cada caso monta um projeto cujo branch antigo ainda rastreia a cópia do código, e um ambiente à parte
(prumo.ambiente no projeto, prumo.projeto no ambiente). Depois roda o git de verdade (checkout, switch, pull,
checkout -b, worktree, clone raso, rebase) e confere a pasta. Os ganchos ficam numa pasta fora do projeto
(core.hooksPath), como manda o limite declarado: o branch antigo não leva o gancho embora. Tudo fica numa
pasta temporária, que sai no fim.
"""
import os
import shutil
import signal
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)

from instalador import destinos as D  # noqa: E402

ORIGEM = os.path.join(AQUI, "pecas", "hooks")
NULO = "0" * 40
AVISO_FALTA = ("prumo: {} arquivo(s) do ambiente não voltaram à pasta. Rode `npx @bsdesenv/prumo ambiente receber`, "
               "que os traz um a um e diz o motivo.\n")
AVISO_VOLTA = "prumo: voltaram {} arquivo(s) do ambiente à pasta, com o conteúdo salvo.\n"
FALHAS = []
LABS = []

# O que o branch antigo rastreia (a cópia do código) e o que o ambiente guarda (o salvo, o mais novo).
ANTIGO = {
    "docs/plans/x.md": ("velho", False),
    "docs/plans/plano é.md": ("velho com acento", False),
    "CLAUDE.md": ("velhas", False),
    ".claude/hooks/safety-net.sh": ("velha", True),
    "spec/_fontes/hooks/pre-commit": ("#!/bin/sh\nexit 0\n", True),
}
# so-amb.md é do ambiente e o código nunca rastreou: o git não o tira, e o gancho não o devolve.
SALVO = {
    "docs/plans/x.md": ("novo", False),
    "docs/plans/plano é.md": ("novo com acento", False),
    "CLAUDE.md": ("novas", False),
    ".claude/hooks/safety-net.sh": ("nova", True),
    "spec/_fontes/hooks/pre-commit": ("#!/bin/sh\nexit 1\n", True),
    "docs/plans/so-amb.md": ("so do ambiente", False),
}


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        FALHAS.append(nome)


def escrever(caminho, texto, exe=False):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)
    if exe:
        os.chmod(caminho, 0o755)


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


class Lab:
    """Um projeto, o ambiente à parte e a pasta dos ganchos, numa pasta temporária."""

    def __init__(self, extra=None):
        """`extra` junta arquivos aos dois lados: {caminho: conteúdo salvo}, com "velho" no branch antigo."""
        antigo = {**ANTIGO, **{c: ("velho", False) for c in extra or {}}}
        salvo = {**SALVO, **{c: (texto, False) for c, texto in (extra or {}).items()}}
        self.T = tempfile.mkdtemp(prefix="gancho-devolve-")
        LABS.append(self.T)
        self.proj = os.path.join(self.T, "projeto com espaço e acento é")
        self.amb = os.path.join(self.T, "ambiente à parte.git")
        self.gh = os.path.join(self.T, "ganchos")
        gc = os.path.join(self.T, "gitconfig")
        escrever(gc, "[user]\n\tname = p\n\temail = p@exemplo.test\n[init]\n\tdefaultBranch = main\n")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(HOME=self.T, GIT_CONFIG_GLOBAL=gc, GIT_CONFIG_NOSYSTEM="1")
        os.makedirs(self.gh)
        for n in ("post-checkout", "post-merge"):
            shutil.copy2(os.path.join(ORIGEM, n), self.gh)
            os.chmod(os.path.join(self.gh, n), 0o755)
        os.makedirs(self.proj)
        self.g("init", "-q")
        self.g("config", "core.hooksPath", self.gh)
        for c, (texto, exe) in antigo.items():
            escrever(os.path.join(self.proj, c), texto, exe)
        escrever(os.path.join(self.proj, "app.py"), "print('app')\n")
        self.g("add", "-A")
        self.g("commit", "-qm", "antigo")
        self.g("branch", "antigo")
        self.g("rm", "-rq", "--cached", "docs", "spec", ".claude", "CLAUDE.md")
        self.g("commit", "-qm", "sai do codigo")
        for c, (texto, exe) in salvo.items():
            escrever(os.path.join(self.proj, c), texto, exe)
        subprocess.run(["git", "init", "-q", "--bare", self.amb], env=self.env, check=True)
        self.ga("config", "core.bare", "false")
        aparte = {g: D.APARTE for g in D.GRUPOS_PADRAO}
        escrever(os.path.join(self.amb, "info", "exclude"),
                 "\n".join(D.negacoes_sobreposto(aparte, D.GRUPOS_PADRAO)) + "\n")
        escrever(os.path.join(self.amb, "prumo", "caminhos"),
                 "\n".join(D.caminhos_aparte(aparte, D.GRUPOS_PADRAO)) + "\n")
        self.ga("add", "-f", "--", *salvo)
        self.ga("commit", "-qm", "ambiente")
        for pasta in ("docs", "spec", ".claude"):
            shutil.rmtree(os.path.join(self.proj, pasta), ignore_errors=True)
        os.remove(os.path.join(self.proj, "CLAUDE.md"))
        self.g("config", "--local", "prumo.ambiente", self.amb)
        self.ga("config", "--local", "prumo.projeto", os.path.realpath(self.proj))

    def run(self, *args, cwd=None, mais=None, prazo=None):
        """`mais` junta variáveis ao ambiente. Passado o `prazo`, encerra o grupo que abriu, e o código é None."""
        p = subprocess.Popen(args, cwd=cwd or self.proj, env={**self.env, **(mais or {})}, text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        try:
            saida, erro = p.communicate(timeout=prazo)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            saida, erro = p.communicate()
            return subprocess.CompletedProcess(args, None, saida, erro)
        return subprocess.CompletedProcess(args, p.returncode, saida, erro)

    def g(self, *args, cwd=None):
        return self.run("git", *args, cwd=cwd)

    def ga(self, *args):
        return self.run("git", "--git-dir=" + self.amb, "--work-tree=" + self.proj, *args)

    def gancho(self, nome):
        return os.path.join(self.gh, nome)

    def existe(self, c, raiz=None):
        return os.path.lexists(os.path.join(raiz or self.proj, c))

    def conteudo(self, c, raiz=None):
        p = os.path.join(raiz or self.proj, c)
        return ler(p) if os.path.isfile(p) else None

    def exe(self, c):
        return os.access(os.path.join(self.proj, c), os.X_OK)


def caso_ida_e_volta(verbo):
    lab = Lab()
    ida = lab.g(verbo, "-q", "antigo")
    conferir(f"{verbo} ida ao branch antigo: sai 0 e nao imprime", ida.returncode == 0 and "prumo:" not in ida.stderr)
    volta = lab.g(verbo, "-q", "main")
    conferir(f"{verbo} volta ao main: sai 0 e diz quantos voltaram",
             volta.returncode == 0 and "prumo: voltaram 5 arquivo(s)" in volta.stderr)
    conferir(f"{verbo} volta: o conteudo salvo volta, com espaco e acento no nome",
             lab.conteudo("docs/plans/x.md") == "novo" and lab.conteudo("docs/plans/plano é.md") == "novo com acento"
             and lab.conteudo("CLAUDE.md") == "novas")
    conferir(f"{verbo} volta: o bit de execucao volta, e o que o codigo nao rastreou nao volta",
             lab.exe(".claude/hooks/safety-net.sh") and lab.exe("spec/_fontes/hooks/pre-commit")
             and lab.conteudo(".claude/hooks/safety-net.sh") == "nova" and not lab.existe("docs/plans/so-amb.md"))


def caso_pull():
    lab = Lab()
    origem = os.path.join(lab.T, "origem.git")
    subprocess.run(["git", "init", "-q", "--bare", origem], env=lab.env, check=True)
    lab.g("remote", "add", "origem", origem)
    lab.g("push", "-q", "origem", "main", "antigo")
    lab.g("checkout", "-q", "antigo")
    pull = lab.g("pull", "-q", "--no-rebase", "origem", "main")
    conferir("git pull que tira a copia do codigo: sai 0 e diz quantos voltaram",
             pull.returncode == 0 and "prumo: voltaram 5 arquivo(s)" in pull.stderr)
    conferir("git pull: o conteudo salvo e o bit de execucao voltam",
             lab.conteudo("docs/plans/x.md") == "novo" and lab.exe(".claude/hooks/safety-net.sh"))


def caso_renomeado_nao_volta():
    lab = Lab()
    escrever(os.path.join(lab.proj, "docs/plans/novo-nome.md"), "novo")
    b = lab.g("checkout", "-q", "-b", "novo-ramo")
    conferir("o plano renomeado e por salvar não volta num checkout -b: sai 0, nada volta, nada impresso",
             b.returncode == 0 and not lab.existe("docs/plans/x.md") and lab.existe("docs/plans/novo-nome.md")
             and "prumo:" not in b.stderr)
    lab.g("branch", "igual")
    c = lab.g("checkout", "-q", "igual")
    conferir("o plano renomeado e por salvar não volta entre dois branches iguais: sai 0, nada impresso",
             c.returncode == 0 and not lab.existe("docs/plans/x.md") and "prumo:" not in c.stderr)


def caso_renomeado_ida_e_volta():
    estranho = 'docs/plans/é\n"estranho".md'
    outro = 'docs/plans/outro é\ncom "aspas".md'
    lab = Lab({estranho: "salvo estranho"})
    # como no projeto real, o git do código ignora o que foi à parte, e por isso o troca sem perguntar
    escrever(os.path.join(lab.proj, ".git", "info", "exclude"), "/docs/\n/spec/\n/.claude/\n/CLAUDE.md\n")
    lab.g("checkout", "-q", "antigo")
    lab.g("checkout", "-q", "main")
    for de, para in (("docs/plans/x.md", "docs/plans/y.md"), ("docs/plans/plano é.md", outro)):
        os.rename(os.path.join(lab.proj, de), os.path.join(lab.proj, para))
    ida = lab.g("checkout", "-q", "antigo")
    volta = lab.g("checkout", "-q", "main")
    conferir("renome por salvar, ida e volta: o nome antigo volta com o salvo, e o novo continua la",
             ida.returncode == 0 and volta.returncode == 0 and volta.stderr == AVISO_VOLTA.format(6)
             and lab.conteudo("docs/plans/x.md") == "novo" and lab.conteudo("docs/plans/plano é.md") == "novo com acento"
             and lab.conteudo("docs/plans/y.md") == "novo" and lab.conteudo(outro) == "novo com acento")
    conferir("o nome com quebra de linha e aspas volta", lab.conteudo(estranho) == "salvo estranho")


def ida_e_volta_com_novos(montar, extra=None, **kw):
    """No branch antigo, `montar` põe na pasta arquivos que o ambiente não tem. Devolve o lab e a volta."""
    lab = Lab(extra)
    lab.g("checkout", "-q", "antigo")
    montar(lab)
    return lab, lab.run("git", "checkout", "-q", "main", **kw)


def tudo_voltou(lab, volta, quantos=5):
    return (volta.returncode == 0 and volta.stderr == AVISO_VOLTA.format(quantos)
            and lab.conteudo("docs/plans/x.md") == "novo" and lab.conteudo("docs/plans/plano é.md") == "novo com acento"
            and lab.conteudo("CLAUDE.md") == "novas" and lab.exe(".claude/hooks/safety-net.sh"))


def link_para_fifo(lab):
    cano = os.path.join(lab.T, "cano")
    os.mkfifo(cano)
    os.symlink(cano, os.path.join(lab.proj, "docs/plans/a-link"))


def link_quebrado(lab):
    escrever(os.path.join(lab.proj, "docs/plans/a-copia.md"), "novo")
    os.symlink("nada", os.path.join(lab.proj, "docs/plans/b-quebrado"))


def repositorio_dentro(lab):
    escrever(os.path.join(lab.proj, "docs/plans/a-copia.md"), "novo")
    dentro = os.path.join(lab.proj, "docs/plans/b-repo")
    lab.g("init", "-q", dentro)
    lab.g("commit", "-q", "--allow-empty", "-m", "a", cwd=dentro)


def caso_arquivo_novo(nome, montar):
    lab, volta = ida_e_volta_com_novos(montar, prazo=30)
    conferir(f"com {nome} entre os arquivos novos, o gancho termina e devolve tudo", tudo_voltou(lab, volta))


def muitos():
    """3.000 arquivos de nome comprido: a lista passa do que cabe num argumento e num cano."""
    return {f"docs/plans/pasta-de-nome-comprido/arquivo-de-plano-com-nome-comprido-{i:04d}.md": f"conteudo {i}"
            for i in range(3000)}


def caso_muitos_iguais():
    extra = muitos()

    def copiar(lab):
        for c, texto in extra.items():
            escrever(os.path.join(lab.proj, "docs/plans/copias", os.path.basename(c)), texto)

    lab, volta = ida_e_volta_com_novos(copiar, extra, prazo=120)
    conferir("3.000 arquivos novos iguais aos que sumiram: todos voltam, e o shell nao reclama",
             tudo_voltou(lab, volta, 3005) and all(lab.conteudo(c) == texto for c, texto in extra.items()))


def caso_fsmonitor():
    lab = Lab()
    marcas = os.path.join(lab.T, "marcas")
    script = os.path.join(lab.T, "fsmonitor.sh")
    # o que responde "nada mudou", e anota de que repositório o chamaram
    escrever(script, f"#!/bin/sh\necho \"$GIT_DIR\" >> '{marcas}'\nprintf 'x\\0'\n", True)
    lab.g("config", "--global", "core.fsmonitor", script)
    lab.g("checkout", "-q", "antigo")
    lab.g("-c", "core.hooksPath=/dev/null", "checkout", "-q", "main")
    escrever(marcas, "")
    r = lab.run("sh", lab.gancho("post-checkout"), "antigo", "main", "1")
    conferir("core.fsmonitor da pessoa: nao roda sobre o ambiente, e tudo volta",
             lab.amb not in ler(marcas) and tudo_voltou(lab, r))


def caso_variavel_do_git(variavel, onde):
    lab = Lab()
    lab.g("checkout", "-q", "antigo")
    volta = lab.run("git", "checkout", "-q", "main", mais={variavel: os.path.join(lab.proj, onde)})
    conferir(f"com {variavel} no ambiente: volta", tudo_voltou(lab, volta))


def caso_caminho_bloqueado():
    lab = Lab(muitos())
    lab.g("checkout", "-q", "antigo")
    lab.g("-c", "core.hooksPath=/dev/null", "checkout", "-q", "main")
    fora = os.path.join(lab.T, "fora")
    os.makedirs(fora)
    os.symlink(fora, os.path.join(lab.proj, ".claude"))
    escrever(os.path.join(lab.proj, "docs"), "meu")
    r = lab.run("sh", lab.gancho("post-checkout"), "antigo", "main", "1")
    conferir(".claude trocada por link e um arquivo no lugar de docs: nada escrito atraves do link nem por cima",
             os.listdir(fora) == [] and os.path.islink(os.path.join(lab.proj, ".claude"))
             and lab.conteudo("docs") == "meu")
    conferir("e uma linha so diz quantos faltam e o comando, sem mensagem do shell",
             r.returncode == 0 and r.stdout == "" and r.stderr == AVISO_FALTA.format(3005))


def com_leitor_fechado(lab, *args):
    """O código de saída com o stderr num cano que já não tem leitor: não depende de corrida."""
    r, w = os.pipe()
    os.close(r)
    try:
        return subprocess.run(args, cwd=lab.proj, env=lab.env, stdout=subprocess.DEVNULL, stderr=w).returncode
    finally:
        os.close(w)


def caso_leitor_fechado(verbo, rotulo):
    lab = Lab()
    lab.g("checkout", "-q", "antigo")
    rc = com_leitor_fechado(lab, "git", verbo, "-q", "main")
    conferir(f"{rotulo} com o leitor do stderr fechado: sai 0 e o salvo volta",
             rc == 0 and lab.conteudo("CLAUDE.md") == "novas" and lab.conteudo("docs/plans/x.md") == "novo")


def caso_nome_que_vira_argumento():
    lab = Lab()
    lab.g("checkout", "-q", "antigo")
    for nome in ("HEAD", "ORIG_HEAD"):
        escrever(os.path.join(lab.proj, nome), "um arquivo qualquer\n")
    m = lab.g("merge", "-q", "main")
    conferir("arquivos HEAD e ORIG_HEAD na raiz: o merge sai 0, o salvo volta e e dito",
             m.returncode == 0 and "prumo: voltaram 5 arquivo(s)" in m.stderr and lab.conteudo("CLAUDE.md") == "novas")


def caso_edicao_nao_e_escrita_por_cima():
    lab = Lab()
    lab.g("checkout", "-q", "antigo")
    escrever(os.path.join(lab.proj, "docs/plans/x.md"), "editado por salvar")
    r = lab.run("sh", lab.gancho("post-checkout"), "antigo", "main", "1")
    conferir("edicao por salvar nao e escrita por cima: o editado fica, sai 0, nada impresso",
             r.returncode == 0 and lab.conteudo("docs/plans/x.md") == "editado por salvar" and "prumo:" not in r.stderr)


def sem_ambiente(lab):
    lab.g("config", "--unset", "prumo.ambiente")


def ambiente_que_nao_existe(lab):
    lab.g("config", "prumo.ambiente", os.path.join(lab.T, "nao-existe.git"))


def projeto_de_outra_pasta(lab):
    outra = os.path.join(lab.T, "outra pasta")
    os.makedirs(outra)
    lab.ga("config", "--local", "prumo.projeto", outra)


def caso_sem_ambiente(nome, ajuste):
    lab = Lab()
    ajuste(lab)
    ida = lab.g("checkout", "-q", "antigo")
    volta = lab.g("checkout", "-q", "main")
    conferir(f"{nome}: sai 0 e nao imprime",
             ida.returncode == 0 and volta.returncode == 0 and "prumo:" not in ida.stderr + volta.stderr)
    conferir(f"{nome}: nada volta a pasta", not lab.existe("docs/plans/x.md") and not lab.existe("CLAUDE.md"))


def caso_worktree():
    lab = Lab()
    wt = os.path.join(lab.T, "worktree a parte")
    w = lab.g("worktree", "add", "-q", wt, "-b", "fora", "antigo")
    v = lab.g("checkout", "-q", "--detach", "main", cwd=wt)
    conferir("worktree: sai 0, nada impresso, nada volta na worktree",
             w.returncode == 0 and v.returncode == 0 and "prumo:" not in w.stderr + v.stderr
             and not lab.existe("docs/plans/x.md", wt))


def caso_clone_raso():
    lab = Lab()
    clone = os.path.join(lab.T, "clone raso")
    c = lab.run("git", "clone", "-q", "--depth", "1", "file://" + lab.proj, clone)
    conferir("clone raso: o clone sai 0", c.returncode == 0)
    lab.run("git", "config", "--local", "prumo.ambiente", lab.amb, cwd=clone)
    lab.run("git", "--git-dir=" + lab.amb, "config", "--local", "prumo.projeto", os.path.realpath(clone))
    n = lab.run("git", "checkout", "-q", "-b", "novo", cwd=clone)
    h1 = lab.run("sh", lab.gancho("post-checkout"), NULO, "HEAD", "1", cwd=clone)
    h2 = lab.run("sh", lab.gancho("post-checkout"), "1" * 40, "HEAD", "1", cwd=clone)
    conferir("clone raso, commit nulo e commit desconhecido: sai 0 e nao imprime",
             n.returncode == 0 and h1.returncode == 0 and h2.returncode == 0 and "prumo:" not in n.stderr
             and h1.stdout + h1.stderr + h2.stdout + h2.stderr == "")


def caso_rebase():
    lab = Lab()
    escrever(os.path.join(lab.proj, "c.txt"), "principal\n")
    lab.g("add", "c.txt")
    lab.g("commit", "-qm", "principal")
    lab.g("checkout", "-q", "-b", "feat", "HEAD~1")
    escrever(os.path.join(lab.proj, "c.txt"), "feat\n")
    lab.g("add", "c.txt")
    lab.g("commit", "-qm", "feat")
    parado = lab.g("rebase", "main")
    r = lab.run("sh", lab.gancho("post-checkout"), "antigo", "main", "1")
    aborta = lab.g("rebase", "--abort")
    conferir("no meio de um rebase: o gancho sai 0, e o rebase para no conflito e aborta",
             parado.returncode != 0 and r.returncode == 0 and aborta.returncode == 0)


def caso_link_para_fora():
    lab = Lab()
    lab.g("checkout", "-q", "antigo")
    shutil.rmtree(os.path.join(lab.proj, "docs"))
    os.remove(os.path.join(lab.proj, "CLAUDE.md"))
    fora = os.path.join(lab.T, "fora")
    os.makedirs(fora)
    os.symlink(fora, os.path.join(lab.proj, "docs"))
    r = lab.run("sh", lab.gancho("post-checkout"), "antigo", "main", "1")
    conferir("docs virou link para fora: nada escrito fora do projeto, sai 0, e o que cabe volta",
             r.returncode == 0 and os.listdir(fora) == [] and lab.conteudo("CLAUDE.md") == "novas")
    conferir("docs virou link: diz o que voltou e o que ficou", r.stderr == AVISO_VOLTA.format(1) + AVISO_FALTA.format(2))


def caso_checkout_de_arquivo():
    lab = Lab()
    lab.g("checkout", "-q", "antigo")
    os.remove(os.path.join(lab.proj, "docs/plans/x.md"))
    r = lab.run("sh", lab.gancho("post-checkout"), "antigo", "main", "0")
    conferir("checkout de arquivo ($3 = 0): nada volta, sai 0, nada impresso",
             r.returncode == 0 and not lab.existe("docs/plans/x.md") and "prumo:" not in r.stderr)


def caso_post_merge_sem_argumento():
    lab = Lab()
    solo = os.path.join(lab.T, "solo")
    os.makedirs(solo)
    shutil.copy2(lab.gancho("post-merge"), solo)
    a = lab.run("sh", lab.gancho("post-merge"))
    b = lab.run("sh", os.path.join(solo, "post-merge"), "x")
    conferir("post-merge sem ORIG_HEAD e sem o vizinho: sai 0",
             a.returncode == 0 and b.returncode == 0 and "prumo:" not in a.stderr + b.stderr)


def main():
    try:
        caso_ida_e_volta("checkout")
        caso_ida_e_volta("switch")
        caso_pull()
        caso_renomeado_nao_volta()
        caso_renomeado_ida_e_volta()
        caso_arquivo_novo("um link para um FIFO", link_para_fifo)
        caso_arquivo_novo("um link quebrado", link_quebrado)
        caso_arquivo_novo("um repositorio git", repositorio_dentro)
        caso_muitos_iguais()
        caso_fsmonitor()
        caso_variavel_do_git("GIT_OBJECT_DIRECTORY", ".git/objects")
        caso_variavel_do_git("GIT_COMMON_DIR", ".git")
        caso_caminho_bloqueado()
        caso_leitor_fechado("checkout", "checkout")
        caso_leitor_fechado("switch", "switch")
        caso_leitor_fechado("merge", "merge (post-merge)")
        caso_nome_que_vira_argumento()
        caso_edicao_nao_e_escrita_por_cima()
        caso_sem_ambiente("projeto sem ambiente", sem_ambiente)
        caso_sem_ambiente("ambiente apontado que nao existe", ambiente_que_nao_existe)
        caso_sem_ambiente("prumo.projeto de outra pasta", projeto_de_outra_pasta)
        caso_worktree()
        caso_clone_raso()
        caso_rebase()
        caso_link_para_fora()
        caso_checkout_de_arquivo()
        caso_post_merge_sem_argumento()
    finally:
        for t in LABS:
            shutil.rmtree(t, ignore_errors=True)
    print(f"gancho-devolve: {len(FALHAS)} falha(s)")
    sys.exit(1 if FALHAS else 0)


if __name__ == "__main__":
    main()
