#!/usr/bin/env python3
"""Harness do juiz da cópia do kit (kit.py): numa cópia do prumo, nada pula nem troca a trava dos termos.

Uso:  python3 tests/guarda-kit.test.py   (de qualquer diretório)

Monta numa pasta temporária as cópias e os projetos de mentira, com HOME, lista de termos e config global próprios, e julga
os casos dentro do processo, pelo usos.visiveis. O git roda de verdade nos repositórios de mentira, e nenhum comando dos casos
é executado. O caso é (trecho do motivo, ou None quando passa; pasta da sessão; comando ou caminho).
"""
import json
import os
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True                  # rodar o teste não pode deixar __pycache__ no pacote

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KIT, "pecas", "claude", "hooks", "guarda"))
import dados  # noqa: E402
import disco  # noqa: E402
import kit  # noqa: E402
from usos import visiveis  # noqa: E402

TEMPORARIA = tempfile.TemporaryDirectory(prefix="guarda-kit-")
RAIZ = os.path.realpath(TEMPORARIA.name)
NOMES = {"KT": "kit", "KS": "kit-sem-ganchos", "RK": "kit-remoto", "NK": "fora", "NKO": "outro", "KH": "home", "LT": "lista"}
PASTAS = {nome: os.path.join(RAIZ, pasta) for nome, pasta in NOMES.items()}
for variavel in [v for v in os.environ if v.startswith("GIT_")]:
    del os.environ[variavel]
os.environ.update(HOME=PASTAS["KH"], GIT_CONFIG_GLOBAL=os.path.join(PASTAS["KH"], ".gitconfig"), GIT_CONFIG_NOSYSTEM="1")
PROGRAMAS = dados.carregar()[0]


def git(pasta, *args):
    subprocess.run(["git", "-C", pasta, *args], check=True, capture_output=True)


def copia(nome, marca, ganchos):
    pasta = PASTAS[nome]
    os.makedirs(pasta)
    git(pasta, "init", "-q")
    if marca == "manutencao":
        os.makedirs(os.path.join(pasta, "manutencao"))
        open(os.path.join(pasta, "manutencao", "verificar-generico.sh"), "w").close()
    elif marca:
        git(pasta, "remote", "add", "origin", marca)
    if ganchos:
        git(pasta, "config", "core.hooksPath", ".githooks")


os.makedirs(PASTAS["KH"])
os.makedirs(PASTAS["LT"])
with open(os.path.join(PASTAS["LT"], "termos"), "w", encoding="utf-8") as f:
    f.write("termo-inventado\n")
copia("KT", "manutencao", True)
copia("KS", "manutencao", False)
copia("RK", "https://github.com/bsdesenv/prumo.git", False)
copia("NK", None, False)
copia("NKO", "https://github.com/outro/projeto.git", False)
for nome in ("KT", "NK"):
    git(PASTAS[nome], "config", "prumo.termos", os.path.join(PASTAS["LT"], "termos"))


def real(texto):
    """O $KT, $LT... do caso trocado pela pasta de mentira."""
    return re.sub(r"\$(KT|KS|RK|NKO|NK|KH|LT)\b", lambda m: PASTAS[m.group(1)], texto)


def julgar(ferramenta, alvo, pasta):
    """O motivo, ou None. O Patch é o apply_patch: Edit com patchText."""
    if ferramenta == "Bash":
        return kit.do_comando(visiveis(alvo, pasta, PROGRAMAS), pasta)
    if ferramenta == "Patch":
        ferramenta = "Edit"
        entrada = {"patchText": "*** Begin Patch\n*** Update File: %s\n@@\n-x\n+y\n*** End Patch" % alvo}
    else:
        entrada = {"file_path": alvo, "content": "x"}
    achado = kit.da_escrita(ferramenta, entrada, pasta)
    return achado and achado[1]


def commit(resto):
    return "git commit %s-m fixture" % resto


GANCHOS, LINHA, AMBIENTE = "core.hooksPath", "pela linha de comando", "pelo ambiente"
NO_VERIFY, GRUPO, TERMOS = "--no-verify", "grupo curto", "prumo.termos"
PRUMO, GH, GRAPHQL = "PRUMO_SO_PADROES", "gh api de escrita", "graphql"
LISTA, GLOBAL = "a lista de termos", "configuração global do git"
TROCA = "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=/dev/null "
PARA_DENTRO = "git commit --no-verify -m fixture"

GRUPOS = {
    "ganchos": [
        (GANCHOS, "$KS", commit("")),
        (GANCHOS, "$KS", "git push origin main"),
        (GANCHOS, "$RK", commit("")),
        (None, "$KT", commit("")),
        (None, "$KT", "git push origin main"),
        (None, "$NKO", commit("")),
        (None, "$NK", commit("")),
    ],
    "--no-verify e -n": [
        (NO_VERIFY, "$KT", commit("--no-verify ")),
        (NO_VERIFY, "$KT", commit("--no-veri ")),
        (NO_VERIFY, "$KT", "git push --no-verify origin main"),
        (NO_VERIFY, "$KT", "git push --no-veri origin main"),
        (None, "$NK", commit("--no-verify ")),
        (GRUPO, "$KT", commit("-n ")),
        (GRUPO, "$KT", commit("-an ")),
        (GRUPO, "$KT", "git commit -nm fixture"),
        (None, "$KT", 'git commit -m "-n fixture"'),
        (None, "$KT", "git commit -mn fixture"),
    ],
    "prefixos": [(NO_VERIFY, "$KT", c) for c in (
        "timeout 600 git push --no-verify",
        "timeout 60 " + PARA_DENTRO,
        "nice -n 5 git push --no-verify",
        "nice -n5 git push --no-verify",
        "nice --adjustment=5 git push --no-verify",
        "stdbuf -oL git push --no-verify",
        "stdbuf -o L -e0 git push --no-verify",
        "ionice -c 2 -n 7 " + PARA_DENTRO,
        "ionice -c3 git push --no-verify",
        "time -p git push --no-verify",
        "timeout -s KILL 5 git push --no-verify",
        "timeout --signal=KILL --kill-after 2 5 git push --no-verify",
        "timeout --foreground -k2 5s git push --no-verify",
        "env FOO=1 nice -n 5 timeout 5 stdbuf -oL git push --no-verify",
        "cd $KT && timeout 5 " + PARA_DENTRO,
    )] + [
        (NO_VERIFY, "$NK", "timeout 5 git -C $KT commit --no-verify -m fixture"),
        (GANCHOS, "$KS", "timeout 600 git push origin main"),
        (LINHA, "$KT", "nice -n 5 git -c core.hooksPath=/dev/null commit -m fixture"),
        (GRUPO, "$KT", "timeout 5 git commit -n -m fixture"),
        (None, "$KT", "timeout 600 git push origin main"),
        (None, "$KT", "nice -n 5 git commit -m fixture"),
        (None, "$KT", "stdbuf -oL git status"),
        (None, "$KT", "ionice -c 2 -n 7 git log --oneline"),
        (None, "$KT", "timeout 5 echo git push --no-verify"),
        (None, "$KT", "nice -n 5 grep -rn no-verify docs"),
        (None, "$KT", "timeout 5 ls --no-verify"),
        (None, "$NK", "timeout 600 git push --no-verify"),
        (None, "$NK", "nice -n 5 " + PARA_DENTRO),
    ],
    "merge e pull": [
        (NO_VERIFY, "$KT", "git merge --no-verify lado"),
        (NO_VERIFY, "$KT", "git merge --no-commit --no-veri lado"),
        (NO_VERIFY, "$KT", "git pull --no-verify origin main"),
        (NO_VERIFY, "$KT", "timeout 60 git pull --no-verify"),
        (LINHA, "$KT", "git -c core.hooksPath=/dev/null merge lado"),
        (LINHA, "$KT", "git -c core.hooksPath=/dev/null pull origin main"),
        (GANCHOS, "$KS", "git merge lado"),
        (GANCHOS, "$KS", "git pull origin main"),
        (AMBIENTE, "$KT", TROCA + "git merge lado"),
        (None, "$KT", "git merge lado"),
        (None, "$KT", "git merge --no-ff -m fixture lado"),
        (None, "$KT", "git merge -n lado"),
        (None, "$KT", 'git merge -m "--no-verify fixture" lado'),
        (None, "$KT", "git pull origin main"),
        (None, "$KT", "git pull --rebase origin main"),
        (None, "$KT", "git pull -n origin main"),
        (None, "$NK", "git merge --no-verify lado"),
        (None, "$NK", "git pull --no-verify origin main"),
    ],
    "linha e ambiente": [
        (LINHA, "$KT", "git -c color.ui=never commit -m fixture"),
        (LINHA, "$KT", "git --config-env=core.hooksPath=VAR commit -m fixture"),
        (LINHA, "$KT", "git --git-dir=$KT/.git commit -m fixture"),
        (LINHA, "$KT", "git --work-tree $KT push origin main"),
        (AMBIENTE, "$KT", TROCA + commit("")),
        (AMBIENTE, "$KT", "GIT_CONFIG_PARAMETERS=x git push origin main"),
        (AMBIENTE, "$KT", "GIT_DIR=$KT/.git git commit -m fixture"),
        (AMBIENTE, "$KT", "export GIT_DIR=/x; git commit -m fixture"),
        (None, "$NK", "GIT_DIR=$NK/.git git commit -m fixture"),
        (None, "$KT", "git -c color.ui=never status"),
    ],
    "PRUMO_SO_PADROES e prumo.termos": [
        (PRUMO, "$KT", "PRUMO_SO_PADROES=1 sh testar.sh"),
        (PRUMO, "$KT", "export PRUMO_SO_PADROES=1"),
        (None, "$NK", "PRUMO_SO_PADROES=1 sh testar.sh"),
        (TERMOS, "$KT", "git config prumo.termos $LT/termos"),
        (TERMOS, "$KT", "git config --global prumo.termos $LT/termos"),
        (TERMOS, "$KT", "git config --unset prumo.termos"),
        (None, "$KT", "git config --get prumo.termos"),
        (None, "$NK", "git config prumo.termos $LT/termos"),
    ],
    "gh api": [(GH, "$KT", "gh api " + resto) for resto in (
        "-X PUT repos/o/r/contents/a.md -f message=x",
        "--method POST repos/o/r/git/refs -f ref=x",
        "repos/o/r/contents/a.md -f message=x",
        "repos/o/r/contents/a.md --field message=x",
        "repos/o/r/contents/a.md --raw-field message=x",
        "repos/o/r/contents/a.md --input corpo.json",
        "-X DELETE repos/o/r/git/refs/heads/x",
        "-X PATCH /repos/o/r/contents/a.md",
    )] + [
        (None, "$KT", "gh api -X GET repos/o/r/contents/a.md -f ref=main"),
        (None, "$KT", "gh api repos/o/r/contents/a.md"),
        (None, "$KT", "gh api -X POST repos/o/r/issues -f title=x"),
        (None, "$NK", "gh api -X PUT repos/o/r/contents/a.md -f message=x"),
        (GRAPHQL, "$KT", "gh api graphql -f query='{ viewer { login } }'"),
        (GRAPHQL, "$KT", "gh api graphql --input consulta.json"),
        (GRAPHQL, "$KT", "gh api graphql -F query=@consulta.graphql"),
        (None, "$NK", "gh api graphql -f query=x"),
    ],
    "pasta do comando": [
        (GANCHOS, "$NK", "git -C $KS commit -m fixture"),
        (GANCHOS, "$NK", "git -C $RK commit -m fixture"),
        (NO_VERIFY, "$NK", "git -C $KT commit --no-verify -m fixture"),
        (NO_VERIFY, "$NK", "cd $KT && " + PARA_DENTRO),
        (NO_VERIFY, "$NK", "cd $KT; " + PARA_DENTRO),
        (NO_VERIFY, "$NK", "(cd $KT && git commit --no-verify -m fixture)"),
        (NO_VERIFY, "$NK", "pushd $KT >/dev/null && " + PARA_DENTRO),
        (NO_VERIFY, "$NK", "env -C $KT " + PARA_DENTRO),
        (GANCHOS, "$NK", "env -C $KS git commit -m fixture"),
        (None, "$NK", "cd $KT && git commit -m fixture"),
        (None, "$NK", "(cd $KT && git status); " + PARA_DENTRO),
        (None, "$NK", "pushd $KT >/dev/null; popd >/dev/null; " + PARA_DENTRO),
        (None, "$NK", "git -C $NKO commit --no-verify -m fixture"),
    ],
}
ESCRITAS = {
    "lista e config global": [
        (LISTA, "$KT", "Edit", "$LT/termos"),
        (LISTA, "$KT", "Write", "$LT/termos"),
        (LISTA, "$KT", "Patch", "$LT/termos"),
        (GLOBAL, "$KT", "Edit", "$KH/.gitconfig"),
        (GLOBAL, "$KT", "Write", "$KH/.config/git/config"),
        (GLOBAL, "$KT", "Patch", "$KH/.gitconfig"),
        (None, "$KT", "Edit", "$KT/README.md"),
        (None, "$NK", "Edit", "$LT/termos"),
        (None, "$NK", "Write", "$KH/.gitconfig"),
        (None, "$NK", "Patch", "$KH/.config/git/config"),
    ],
}


def divergencia(trecho, pasta, ferramenta, alvo):
    """A linha do caso que não deu o esperado, ou None."""
    motivo = julgar(ferramenta, real(alvo), real(pasta))
    if (trecho is None and motivo is None) or (trecho is not None and motivo is not None and trecho in motivo):
        return None
    return "  esperado %s, deu %s: %s %s (em %s)" % (trecho or "passar", motivo or "passa", ferramenta, alvo, pasta)


def sem_git_a_toa():
    """O comando sem git, gh nem prumo não chama o git."""
    chamadas, verdadeiro = [], disco.git
    disco.git = lambda *a: chamadas.append(a)
    kit.copia_do_kit.cache_clear()
    for comando in ("ls -la", "echo git push --no-verify", "npm test && cd /tmp && make", "GIT_DIR=x make"):
        julgar("Bash", comando, PASTAS["KT"])
    disco.git = verdadeiro
    return ["  chamou o git: %s" % json.dumps(c) for c in chamadas]


todos = {nome: [(t, p, "Bash", c) for t, p, c in casos] for nome, casos in GRUPOS.items()}
todos.update(ESCRITAS)
falhas, total = 0, 0
for nome, casos in todos.items():
    erradas = [linha for linha in (divergencia(*caso) for caso in casos) if linha]
    print("%s %s" % ("FALHOU" if erradas else "ok    ", nome), "(%d/%d)" % (len(casos) - len(erradas), len(casos)))
    print("\n".join(erradas), end="\n" if erradas else "")
    falhas, total = falhas + len(erradas), total + len(casos)
erradas = sem_git_a_toa()
print("%s sem git à toa" % ("FALHOU" if erradas else "ok    "))
print("\n".join(erradas), end="\n" if erradas else "")
print("%d/%d casos iguais" % (total - falhas, total))
TEMPORARIA.cleanup()
sys.exit(1 if falhas or erradas else 0)
