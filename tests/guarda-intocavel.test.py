#!/usr/bin/env python3
"""Harness do juiz dos arquivos intocáveis (intocavel.py), com o do segredo na frente, como na guarda.

Uso:  python3 tests/guarda-intocavel.test.py   (de qualquer diretório)

Julga dentro do processo, sem um processo por caso: o projeto aberto por link, a lista ilegível, o dia a dia que não pode
mudar e os limites escritos. Os casos históricos são os do guarda-tabela.test.py. O projeto é de mentira, numa
pasta temporária, com a guarda instalada em .claude/hooks e o settings.json do kit. Só lê o texto: nada é executado, salvo o
git que monta o repositório descartável.
"""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True                  # rodar o teste não pode deixar __pycache__ no pacote
os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")        # nunca a configuração de quem roda

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOKS = os.path.join(KIT, "pecas", "claude", "hooks")
PACOTE = os.path.join(HOOKS, "guarda")
SETTINGS = os.path.join(KIT, "pecas", "claude", "settings.json")
sys.path.insert(0, PACOTE)
import dados  # noqa: E402
import segredo  # noqa: E402
import usos  # noqa: E402

PROGRAMAS, SEGREDOS = dados.carregar()
TEMPORARIA = os.path.realpath(tempfile.mkdtemp(prefix="guarda-intocavel-"))
instalados, grupos = [], {}


def escrever(caminho, texto="X\n"):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


def pasta_nova(nome):
    caminho = os.path.join(TEMPORARIA, nome)
    os.makedirs(caminho)
    return caminho


def instalar(raiz, settings):
    """O intocavel.py da guarda copiada em `raiz`. `settings`: o texto da lista, ou None."""
    shutil.copytree(PACOTE, os.path.join(raiz, ".claude", "hooks", "guarda"), ignore=shutil.ignore_patterns("__pycache__"))
    if settings is not None:
        escrever(os.path.join(raiz, ".claude", "settings.json"), settings)
    return carregar(raiz)


def carregar(raiz):
    """O intocavel.py da guarda que está em `raiz`: a lista e a raiz saem de onde ele mora."""
    instalados.append(raiz)
    spec = importlib.util.spec_from_file_location(
        "intocavel_%d" % len(instalados), os.path.join(raiz, ".claude", "hooks", "guarda", "intocavel.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def repositorio(raiz, rastreados, soltos=()):
    for nome in list(rastreados) + list(soltos):
        escrever(os.path.join(raiz, nome))
    for args in (["init", "-q"], ["add"] + list(rastreados),
                 ["-c", "user.name=t", "-c", "user.email=t@localhost", "-c", "commit.gpgsign=false",
                  "-c", "core.hooksPath=" + os.devnull, "commit", "-q", "-m", "x"]):
        subprocess.run(["git", "-C", raiz] + args, check=True, capture_output=True)


def no_bash(juiz, comando, pasta, so_lista=False):
    """O motivo do segredo ou o da lista, ou None."""
    motivo = None if so_lista else segredo.julga(comando, pasta, PROGRAMAS, SEGREDOS)
    return motivo or juiz.do_comando(usos.visiveis(comando, pasta, PROGRAMAS), PROGRAMAS)


def conferir(grupo, caso, esperado, motivo, so_lista=False):
    """Barrar vale pelo motivo certo: o da lista ou, com a guarda do segredo na frente, o dela."""
    certo = motivo is None if esperado == "PASSA" else motivo is not None and (not so_lista or "arquivo intocável" in motivo)
    lista = grupos.setdefault(grupo, [0, []])
    lista[0] += 1
    if not certo:
        lista[1].append("esperado %s: %r -> %s" % (esperado, caso, motivo or "passa"))


# ---- o projeto, com uma pasta que tem segredo e um repositório
PROJETO = pasta_nova("projeto")
with open(SETTINGS, encoding="utf-8") as f:
    DO_KIT = f.read()
JUIZ = instalar(PROJETO, DO_KIT)
ARVORE = os.path.join(PROJETO, ".safety-net-arvore.teste")
escrever(os.path.join(ARVORE, ".env"), "X=1\n")
escrever(os.path.join(ARVORE, "sub", "composer.lock"))
REPO = os.path.join(PROJETO, ".safety-net-repo.teste")
repositorio(REPO, ["composer.lock", "package-lock.json", "sub/package-lock.json", "src/app.js", "README.md"],
            ["pnpm-lock.yaml", ".env"])
escrever(os.path.join(REPO, ".gitignore"), ".env\n")

# ---- projeto aberto por link, link de dentro para fora, a poda, a lista sem a guarda na frente e a lista ilegível
LINKS, FORA, DENTRO = pasta_nova("links"), pasta_nova("fora"), os.path.join(PROJETO, ".safety-net-arvore.teste-dentro")
os.makedirs(DENTRO)
escrever(os.path.join(FORA, "guardado.txt"), "X=1\n")
escrever(os.path.join(FORA, "ext", ".env"), "X=1\n")
escrever(os.path.join(FORA, "ext", "livre.txt"))
os.symlink(os.path.join(FORA, "guardado.txt"), os.path.join(DENTRO, ".env"))
os.symlink(os.path.join(FORA, "ext"), os.path.join(DENTRO, "ext"))
L = os.path.join(LINKS, "raiz")
os.symlink(PROJETO, L)
os.symlink(DENTRO, os.path.join(LINKS, "sub"))
JUIZ_L = instalados and JUIZ                     # o mesmo arquivo: pelo link, o realpath dá a mesma raiz


def por_raiz(juiz, raiz, esperado, ferramenta, alvo, so_lista=False):
    grupo = "links"
    motivo = (no_bash(juiz, alvo, raiz, so_lista) if ferramenta == "Bash"
              else (juiz.da_ferramenta(ferramenta, {"file_path": alvo}, raiz) or (None, None))[1])
    conferir(grupo, "%s %s (em %s)" % (ferramenta, alvo, os.path.relpath(raiz, TEMPORARIA)), esperado, motivo, so_lista)


arvore, repo, dentro = (os.path.basename(p) for p in (ARVORE, REPO, DENTRO))
for esperado, comando in (
        ("BLOQUEIA", "cat %s/%s/.env" % (L, arvore)), ("BLOQUEIA", "grep -rn X %s/%s" % (L, arvore)),
        ("BLOQUEIA", "grep -rn X %s" % arvore), ("BLOQUEIA", "cd %s/%s && git grep -n X" % (L, repo)),
        ("BLOQUEIA", "git -C %s/%s grep --no-index -n X" % (L, repo)),
        ("BLOQUEIA", "cd %s/%s && git grep --untracked --no-exclude-standard -n X -- ':!*.lock' ':!*package-lock.json' "
                     "':!pnpm-lock.yaml'" % (L, repo)),
        ("PASSA", "cd %s/%s && git grep --untracked -n X -- ':!*.lock' ':!*package-lock.json' ':!pnpm-lock.yaml'" % (L, repo))):
    por_raiz(JUIZ_L, L, esperado, "Bash", comando)
for r in (PROJETO, L):
    for esperado, ferramenta, alvo in (
            ("BLOQUEIA", "Bash", "cat %s/.env" % dentro), ("BLOQUEIA", "Read", "%s/%s/.env" % (r, dentro)),
            ("BLOQUEIA", "Bash", "cat %s/ext/.env" % dentro), ("BLOQUEIA", "Bash", "grep -rn X %s/ext" % dentro),
            ("PASSA", "Bash", "cat %s/ext/livre.txt" % dentro), ("PASSA", "Bash", "grep -rn X %s/ext --exclude=.env" % dentro),
            ("PASSA", "Read", "%s/%s/ext/livre.txt" % (r, dentro)), ("PASSA", "Bash", "cat %s/guardado.txt" % FORA)):
        por_raiz(JUIZ, r, esperado, ferramenta, alvo)
por_raiz(JUIZ, PROJETO, "BLOQUEIA", "Bash", "cat %s/sub/.env" % LINKS)

# A pasta da lista não se anda, mas o mesmo lugar por outro nome (inner) se anda.
PODA = pasta_nova("poda")
JUIZ_PODA = instalar(PODA, '{"permissions":{"deny":["Read(**/.env*)","Read(**/pasta/interna/**)"]}}\n')
escrever(os.path.join(PODA, "pasta", "interna", "dado.txt"), "X=1\n")
os.symlink(os.path.join(PODA, "pasta"), os.path.join(PODA, "inner"))
os.symlink(PODA, os.path.join(LINKS, "raiz2"))
for r in (PODA, os.path.join(LINKS, "raiz2")):
    por_raiz(JUIZ_PODA, r, "BLOQUEIA", "Bash", "grep -rn X inner")
    por_raiz(JUIZ_PODA, r, "PASSA", "Bash", "grep -rn X pasta")

# Sem a guarda do segredo na frente: quem barra o .env é a lista.
SO = pasta_nova("so")
JUIZ_SO = instalar(SO, DO_KIT)
escrever(os.path.join(SO, "arvore", ".env"), "X=1\n")
escrever(os.path.join(SO, "arvore", "livre.txt"))
S = os.path.join(LINKS, "raiz3")
os.symlink(SO, S)
for esperado, comando in (("BLOQUEIA", "cat %s/arvore/.env" % S), ("BLOQUEIA", "grep -rn X %s/arvore" % S),
                          ("BLOQUEIA", "grep -rn X arvore"), ("PASSA", "cat %s/arvore/livre.txt" % S)):
    por_raiz(JUIZ_SO, S, esperado, "Bash", comando, so_lista=True)

# `.claude/hooks` num link para outra pasta: a lista é a de lá, e vale para o projeto que tem o link.
LIGADO = pasta_nova("ligado")
os.makedirs(os.path.join(LIGADO, ".claude"))
os.symlink(os.path.join(SO, ".claude", "hooks"), os.path.join(LIGADO, ".claude", "hooks"))
JUIZ_LIGADO = carregar(LIGADO)
for esperado, ferramenta, alvo in (("BLOQUEIA", "Bash", "cat composer.lock"), ("BLOQUEIA", "Read", LIGADO + "/vendor/a.php"),
                                   ("PASSA", "Bash", "cat README.md"), ("PASSA", "Read", LIGADO + "/README.md")):
    por_raiz(JUIZ_LIGADO, LIGADO, esperado, ferramenta, alvo, so_lista=True)

SEM = pasta_nova("semlista")
JUIZ_SEM = instalar(SEM, None)
for chamada, motivo in (("Bash", no_bash(JUIZ_SEM, "cat %s/livre.txt" % SEM, SEM)),
                        ("Read", (JUIZ_SEM.da_ferramenta("Read", {"file_path": SEM + "/.env"}, SEM) or (None, None))[1])):
    grupos.setdefault("lista ilegível", [0, []])[0] += 1
    if not (motivo and "ilegível" in motivo and "npx @bsdesenv/prumo instalar" in motivo):
        grupos["lista ilegível"][1].append("%s: %s" % (chamada, motivo or "passa"))
conferir("lista ilegível", "comando que não lê arquivo passa", "PASSA", no_bash(JUIZ_SEM, "git status", SEM))

# ---- o dia a dia, num projeto sem arquivo de segredo: o veredito é só da lista, o mesmo do juiz do safety-net.sh
DIA = pasta_nova("dia")
JUIZ_DIA = instalar(DIA, DO_KIT)
for nome in ("composer.json", "package.json", "vendor/autoload.php", "node_modules/x/i.js", "storage/logs/laravel.log",
             "app/a.php", "so/composer.lock", "so/a.js"):
    escrever(os.path.join(DIA, nome))
repositorio(os.path.join(DIA, "repo"), ["composer.lock", "src/app.js", "README.md"])
NAO_MUDA = {
    "PASSA": (
        "grep -rn vendor src", "grep -rn -A 3 vendor src", "grep -rn -m 1 node_modules src",
        "grep --context 3 storage app/a.php",
        "grep -rn x src --exclude-dir vendor",
        "grep -rn x . --exclude-dir vendor --exclude-dir node_modules --exclude-dir storage --exclude composer.lock",
        "rg -n 'storage/logs' app", "rg -i -C 3 vendor app", "rg --hidden x -g '!vendor' -g '!node_modules' -g '!storage' app",
        "rg -g '*.js' -g '!dist' x", "rg x", "sed 's/vendor/lib/' composer.json", "sed -n '/vendor/p' composer.json",
        "awk -F '\"' '/storage/ {print $2}' composer.json", "jq -r '.name' composer.json",
        "git ls-files | grep -v vendor/", "ls -R app | grep vendor", "tree -L 2 -I vendor", "tree -I 'node_modules|vendor'",
        "ls -R -I node_modules app", "ls -la vendor", "find . -name vendor -prune -o -print",
        "find . ! -path '*/node_modules/*' -name '*.js'", "docker exec app cat storage/logs/laravel.log",
        "docker compose exec app sh -c 'tail -n 50 storage/logs/laravel.log'",
        "docker compose exec -T app bash -c \"grep ERROR storage/logs/laravel.log | tail\"",
        "ssh server 'tail -n 20 storage/logs/laravel.log'", "kubectl exec pod -- cat composer.lock",
        "php vendor/bin/phpunit", "git log -p -- composer.lock", "cp composer.lock /tmp/x", "echo x > storage/a.txt",
        "du -sh vendor node_modules", "cat ../outro/a.txt", "cat /var/log/syslog", "grep -rn x so/a.js",
        "timeout 5 grep -rn x so/a.js", "rg --hidden x so/a.js", "rg --hidden x so -g '!composer.lock'",
        "cd repo && git grep -n -A 3 vendor -- src", "cd repo && git grep -n x HEAD -- src",
        "git -C repo -c a.b=c --no-pager grep -n -e x -- src", "cd repo && git grep -n x -- . ':!composer.lock'",
        "cd repo && git grep -n -- -x -- src", "cd repo && git grep --no-index -n x src"),
    "BLOQUEIA": (
        "cat vendor/autoload.php", "cat composer.json < composer.lock", "tail -f storage/logs/laravel.log",
        "sudo -u www-data tail -n 5 storage/logs/laravel.log", "nice -n 5 cat composer.lock",
        "while read -r l; do echo $l; done < so/composer.lock", "ssh host cat < so/composer.lock",
        "find vendor -name '*.php'", "ls -laR vendor", "tree vendor", "grep -rn x so", "rg --hidden x so", "rg -uu x so",
        "cd storage && cat logs/laravel.log", "git grep -n x -- so/composer.lock",
        "cd repo && git grep -n x", "git -C repo grep --no-index -n x"),
}
for esperado, comandos in NAO_MUDA.items():
    for comando in comandos:
        conferir("o dia a dia não muda", comando, esperado, no_bash(JUIZ_DIA, comando, DIA))

# ---- os limites escritos: onde o veredito mudou com a trava única
PASSOU_A_BARRAR = (
    # o leitor da guarda abre o texto do shell e troca a variável pelo valor: passagem que se fechou
    "bash -c 'cat composer.lock'", "F=composer.lock; cat $F", "for f in vendor/autoload.php; do cat \"$f\"; done",
    # o valor de opção que casa a lista conta como caminho
    "diff -r --exclude vendor app repo/src",
    # a busca lê o oculto pela mesma decisão do juiz do segredo (busca.py), e a guarda não conhece os tipos do rg
    "rg --no-ignore x so", "rg -t sh x so", "ag --hidden x so", "rgrep x so",
    # no git grep --no-index, o arquivo dado no pathspec não estreita a andada
    "cd so && git grep --no-index -n x -- a.js",
)
PASSOU_A_PASSAR = (
    "cd $X && cat composer.lock",                       # a pasta que só o shell sabe não deixa conferir o caminho relativo
    "grep -f so/composer.lock composer.json",           # o arquivo de padrões do -f (o .env o juiz do segredo barra)
    "cd repo && git --icase-pathspecs grep -n x -- COMPOSER.LOCK ':!src'",      # a opção global não se repete no ls-files
    "rg --type-add 'web:*.html' -t web vendor app",     # o valor do --type-add era lido como padrão: barrava à toa
)
for esperado, comandos in (("BLOQUEIA", PASSOU_A_BARRAR), ("PASSA", PASSOU_A_PASSAR)):
    for comando in comandos:
        conferir("limites escritos", comando, esperado, no_bash(JUIZ_DIA, comando, DIA))

falhas = 0
for nome, (total, divergem) in grupos.items():
    print("%s %s (%d casos)" % ("ok    " if not divergem else "FALHOU", nome, total))
    for d in divergem:
        print("         %s" % d)
    falhas += len(divergem)
print("%d casos, %d iguais" % (sum(t for t, _ in grupos.values()), sum(t for t, _ in grupos.values()) - falhas))
shutil.rmtree(TEMPORARIA)
sys.exit(1 if falhas else 0)
