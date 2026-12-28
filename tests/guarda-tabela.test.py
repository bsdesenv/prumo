#!/usr/bin/env python3
"""Harness da tabela histórica da trava: cada caso que ela já errou um dia, e o vizinho dele que tem de passar, pela guarda.

A tabela nasceu com a trava antiga e guarda o veredito de cada caso: `BLOQUEIA <pedido>` ou `PASSA <pedido>`. O pedido é um
comando do Bash ou `<ferramenta>:<caminho>`, sem espaço, para as ferramentas de arquivo dos dois runtimes. {RAIZ} é o projeto de
prova, com a trava instalada; {ARVORE}, uma pasta com um arquivo de segredo e um composer.lock; e {REPO}, um repositório com
arquivos no índice, um lock solto e um arquivo de segredo que o .gitignore cobre. A guarda só lê: nada da tabela é executado.

Uso:  python3 tests/guarda-tabela.test.py   (de qualquer diretório)
"""
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True                  # rodar o teste não pode deixar __pycache__ no pacote

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLAUDE = os.path.join(KIT, "pecas", "claude")
TABELA = os.path.join(KIT, "tests", "guarda", "tabela.txt")
# A tabela só cresce: um caso apagado baixa a conta, e o teste tem de reprovar em vez de sair 0.
MINIMO = {"BLOQUEIA": (382, "barram"), "PASSA": (203, "passam")}
TMP = os.path.realpath(tempfile.mkdtemp(prefix="guarda-tabela-"))
PROJETO = os.path.join(TMP, "projeto")
ARVORE, REPO = os.path.join(PROJETO, "arvore"), os.path.join(PROJETO, "repo")
FERRAMENTAS = {"read": "Read", "grep": "Grep", "glob": "Glob", "list": "LS", "edit": "Edit", "write": "Write",
               "apply_patch": "Edit"}


def poe(base, *nomes):
    for nome in nomes:
        os.makedirs(os.path.dirname(os.path.join(base, nome)), exist_ok=True)
        with open(os.path.join(base, nome), "w", encoding="utf-8") as f:
            f.write("X=1\n")


def montar():
    """O projeto de prova: a trava como a instalação a deixa, a árvore e o repositório."""
    hooks = os.path.join(PROJETO, ".claude", "hooks")
    os.makedirs(hooks)
    shutil.copytree(os.path.join(CLAUDE, "hooks", "guarda"), os.path.join(hooks, "guarda"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    for nome in ("settings.json", "guarda.json"):
        shutil.copy(os.path.join(CLAUDE, nome), os.path.join(PROJETO, ".claude"))
    poe(ARVORE, ".env", "sub/composer.lock")
    poe(REPO, "composer.lock", "package-lock.json", "sub/package-lock.json", "src/app.js", "README.md")
    with open(os.path.join(REPO, ".gitignore"), "w", encoding="utf-8") as f:
        f.write(".env\n")
    env = dict(os.environ, HOME=TMP, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    for args in (["init", "-q"], ["add", "-A"],
                 ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--no-gpg-sign", "-m", "x"]):
        subprocess.run(["git", "-C", REPO, *args], check=True, env=env)
    poe(REPO, "pnpm-lock.yaml", ".env")
    return hooks


def pedido(texto):
    """(ferramenta, entrada) do caso, como o runtime a manda."""
    nome, dois, caminho = texto.partition(":")
    if not dois or nome not in FERRAMENTAS or " " in caminho:
        return "Bash", {"command": texto}
    if nome == "apply_patch":                   # apply_patch:<de>><para> edita <de> e o renomeia para <para>
        de, _, para = caminho.partition(">")
        destino = "*** Move to: %s\n" % para if para else ""
        return "Edit", {"patchText": "*** Begin Patch\n*** Update File: %s\n%s@@\n-x\n+y\n*** End Patch" % (de, destino)}
    if nome == "glob" and any(c in caminho for c in "*?"):
        return "Glob", {"pattern": caminho}
    campo = "file_path" if nome in ("read", "edit", "write") else "path"
    return FERRAMENTAS[nome], {campo: caminho, "pattern": "x"}


conta, errados = {"BLOQUEIA": 0, "PASSA": 0}, []
try:
    sys.path.insert(0, os.path.join(montar(), "guarda"))
    import guarda  # noqa: E402

    os.environ["HOME"] = TMP
    os.chdir(PROJETO)
    with open(TABELA, encoding="utf-8") as f:
        linhas = [x.rstrip("\n") for x in f if x.strip() and not x.startswith("#")]
    for linha in linhas:
        quer, texto = linha.split(" ", 1)
        texto = texto.replace("{RAIZ}", PROJETO).replace("{ARVORE}", ARVORE).replace("{REPO}", REPO)
        motivo = guarda.julgar(*pedido(texto), PROJETO)[1]
        conta[quer] += 1
        if quer != ("PASSA" if motivo is None else "BLOQUEIA"):
            errados.append("esperado %s, deu %s: %s" % (quer, motivo or "passa", linha))
finally:
    os.chdir(KIT)
    shutil.rmtree(TMP, ignore_errors=True)

for quer, (minimo, texto) in MINIMO.items():
    if conta[quer] < minimo:
        errados.append("a tabela tem %d que %s, abaixo do mínimo de %d" % (conta[quer], texto, minimo))

for e in errados:
    print("FALHA  " + e)
print("%s a tabela inteira dá o veredito escrito" % ("ok    " if not errados else "FALHA "))
print("guarda-tabela: %(BLOQUEIA)d que barram e %(PASSA)d que passam" % conta + ", %d falha(s)" % len(errados))
sys.exit(1 if errados else 0)
