#!/usr/bin/env python3
"""Harness da mensagem neutra (neutra.py): o commit do agente não leva a marca do plano.

Uso:  python3 tests/guarda-neutra.test.py   (de qualquer diretório)

Monta numa pasta temporária um projeto por forma de kit.json, com HOME e config global próprios, e julga os casos dentro do
processo, pelo usos.visiveis: o kit.py, o neutra.py e o destrutivo.py, que é quem barra os casos de regra. O git roda de
verdade nos repositórios de mentira, e nenhum comando dos casos é executado. O caso é (trecho do motivo, ou None quando
passa; pasta da sessão; comando).
"""
import os
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True                  # rodar o teste não pode deixar __pycache__ no pacote

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KIT, "pecas", "claude", "hooks", "guarda"))
import dados  # noqa: E402
import destrutivo  # noqa: E402
import disco  # noqa: E402
import kit  # noqa: E402
import neutra  # noqa: E402
from usos import visiveis  # noqa: E402

TEMPORARIA = tempfile.TemporaryDirectory(prefix="guarda-neutra-")
RAIZ = os.path.realpath(TEMPORARIA.name)
CASA = os.path.join(RAIZ, "home")
PROJETOS = {
    "neutra": '{"git":{"mensagem":"neutra"}}',
    "kit": '{"git":{"mensagem":"kit"}}',
    "sem": None,
    "ilegivel": '{"git":{"mensagem":',
    "tipo": '["git"]',
    "tipo2": '{"git":"neutra"}',
}
NOMES = {"NEU": "neutra", "NK": "fora", "KN": "kit-neutro", "BASE": "."}
PASTAS = {nome: os.path.normpath(os.path.join(RAIZ, pasta)) for nome, pasta in NOMES.items()}
for variavel in [v for v in os.environ if v.startswith("GIT_")]:
    del os.environ[variavel]
os.environ.update(HOME=CASA, GIT_CONFIG_GLOBAL=os.path.join(CASA, ".gitconfig"), GIT_CONFIG_NOSYSTEM="1")
PROGRAMAS = dados.carregar()[0]
TABELA = destrutivo.carregar()


def git(pasta, *args):
    subprocess.run(["git", "-C", pasta, *args], check=True, capture_output=True)


def escreve(pasta, nome, texto):
    alvo = os.path.join(pasta, nome)
    os.makedirs(os.path.dirname(alvo), exist_ok=True)
    with open(alvo, "w", encoding="utf-8") as f:
        f.write(texto)


def projeto(nome, kit_json):
    pasta = os.path.join(RAIZ, nome)
    os.makedirs(pasta)
    git(pasta, "init", "-q")
    if kit_json is not None:
        escreve(pasta, "spec/_fontes/kit.json", kit_json)
    escreve(pasta, "com-marca.txt", "feat: x\n\nPlano: p\n")
    escreve(pasta, "limpa.txt", "feat: x\n\nsem marca nenhuma\n")


os.makedirs(CASA)
for nome, conteudo in PROJETOS.items():
    projeto(nome, conteudo)
projeto("fora", None)
# a cópia do kit com mensagem neutra: a regra da cópia vale, a da marca não
projeto("kit-neutro", PROJETOS["neutra"])
escreve(PASTAS["KN"], "manutencao/verificar-generico.sh", "")
git(PASTAS["KN"], "config", "core.hooksPath", ".githooks")


def real(texto):
    """O $NEU, $NK... do caso trocado pela pasta de mentira."""
    return re.sub(r"\$(NEU|NK|KN|BASE)\b", lambda m: PASTAS[m.group(1)], texto)


def julgar(comando, pasta):
    lidos = visiveis(comando, pasta, PROGRAMAS)
    return (kit.do_comando(lidos, pasta) or neutra.do_comando(lidos)
            or destrutivo.do_comando(lidos, TABELA, PROGRAMAS))


def marca(trecho, comandos, pasta="$NEU"):
    return [(trecho, pasta, c) for c in comandos]


def passa(comandos, pasta="$NEU"):
    return marca(None, comandos, pasta)


RESET = "regra git-reset-hard"
COM_ESCAPES = 'PRUMO_TAREFA=T-2100 SPEC_OK="motivo longo" '

GRUPOS = {
    "a marca no -m": marca("T-2100", [
        'git commit -m "feat: x (T-2100)"',
        'git commit -m "T-2100 feat: x"',
        'git commit -m "feat(T-2100): x"',
        'git commit -m "feat: x [T-2100]"',
    ]) + [(m, "$NEU", 'git commit -m "feat: x" -m "%s %s"' % (m, v))
          for m, v in (("Plano:", "p"), ("Frente:", "2"), ("Spec-OK:", "motivo longo"), ("Doc-OK:", "motivo longo"))]
    + marca("Plano:", ['git commit -m "feat: o Plano: x"'])
    + marca("T-9", [
        'git commit --message "feat: x T-9"',
        'git commit --message="feat: x T-9"',
        'git commit --mess="feat: x T-9"',
        "git commit -mT-9",
        'git commit -m"feat: x T-9"',
        'git commit -am "feat: x T-9"',
        "git commit -amT-9",
        'git commit --amend -m "feat: x T-9"',
    ]),
    "a marca no -F": marca("Plano:", [
        "git commit -F com-marca.txt",
        "git commit -a -F com-marca.txt",
        "git commit -Fcom-marca.txt",
        "git commit --file=com-marca.txt",
        "git commit --file com-marca.txt",
        "git commit --fil com-marca.txt",
        "git commit -F $NEU/com-marca.txt",
    ]),
    "citação e quebra de linha": marca("T-2100", [
        "git commit -m 'feat: x T-2100'",
        'git commit -m "feat: x T-""2100"',
        "git commit -m 'T-'2100",
        "git commit -m T\\-2100",
        'git commit -m "feat: x\n\nT-2100"',
    ]) + marca("Frente:", ['git commit -m "feat: x" -m "corpo\nFrente: 1"'])
    + marca("T-2100", ["git commit -m 'feat: x'\ngit commit -m 'T-2100'"]),
    "pasta e prefixo": marca("T-9", ['git -C $NEU commit -m "feat: T-9"', 'cd $NEU && git commit -m "feat: T-9"'], "$NK")
    + marca("T-9", [
        'git add a && git commit -m "feat: T-9"',
        'PRUMO_TAREFA=T-2100 git commit -m "feat: T-9"',
        COM_ESCAPES + 'git commit -m "feat: T-9"',
        "bash -c 'git commit -m \"feat: T-9\"'",
    ]),
    "o que passa": passa([
        'PRUMO_TAREFA=T-2100 git commit -m "feat: x"',
        COM_ESCAPES + 'git commit -m "feat: x"',
        COM_ESCAPES + "DOC_OK='outro motivo' MENSAGEM_OK=motivo-longo git commit -m \"feat: x\"",
        'MENSAGEM_OK="motivo longo" git commit -am "fix: x"',
        'DOC_OK="motivo longo" git commit -m "fix: x"',
        'git commit -m "feat: x"',
        'git commit -m "docs: explica o shred e o shredder"',
        'PRUMO_TAREFA=T-2100 git commit -m "docs: explica o shred e o shredder"',
        'git add a && git commit -m "feat: trava barra shred em posicao de comando"',
        'git commit -m "docs: explica git grep sem lock"',
        'PRUMO_TAREFA=T-2100 git commit -m "docs: explica git grep sem lock"',
        'git commit -m "fix: MT-103 e AT-9"',
        'git commit -m "feat: o plano e a frente: sem marca"',
        'git commit -m "feat: x" -m "corpo sem marca"',
        "git commit --amend --no-edit",
        "git commit -F limpa.txt",
        "git commit -F -",
        "git commit -F nao-existe.txt",
        'git log --grep "T-2100"',
        'git tag -m "T-2100" v1',
    ]),
    "heredoc fica com o gancho": passa([
        "git commit -m \"$(cat <<'EOF'\nfeat: x\n\nT-2100\nEOF\n)\"",
        "PRUMO_TAREFA=T-2100 git commit -m \"$(cat <<'EOF'\nfeat: x\nEOF\n)\"",
    ]),
    "o prefixo não esconde o destrutivo": marca(RESET, [
        "PRUMO_TAREFA=T-2100 git reset --hard git commit -m x",
        'SPEC_OK="motivo longo" git reset --hard',
        "PRUMO_TAREFA=T-2100 git reset --hard && git commit -m x",
        "PRUMO_TAREFA=T-2100 git commit -m x && git reset --hard",
        'PRUMO_TAREFA="a\\" git commit -m \\"b" git reset --hard',
        "SPEC_OK='a\\' git reset --hard git commit -m x",
        "PRUMO_TAREFA=$'a\\' git commit -m \\'b' git reset --hard",
        "PRUMO_TAREFA=$(true) git commit -m x; git reset --hard",
        "PRUMO_TAREFA=a`true` git reset --hard git commit -m x",
        "OUTRA=1 PRUMO_TAREFA=T-1 git reset --hard git commit -m x",
    ]) + marca("regra git-push-forca", ["PRUMO_TAREFA=T-2100 git push origin main --force"]),
    "sem neutra nada muda": [caso for nome in ("kit", "sem", "ilegivel", "tipo", "tipo2") for caso in passa([
        'git commit -m "feat: x (T-2100)"',
        'git commit -m "feat: x" -m "Plano: p"',
        "git commit -F com-marca.txt",
        'PRUMO_TAREFA=T-2100 git commit -m "feat: x"',
    ], "$BASE/" + nome) + marca(RESET, ["PRUMO_TAREFA=T-2100 git reset --hard git commit -m x"], "$BASE/" + nome)],
    "cópia do kit": passa(['git commit -m "feat: x (T-2100)"', "git commit -F spec/_fontes/kit.json"], "$KN")
    + marca("--no-verify", ['git commit --no-verify -m "feat: x"'], "$KN")
    + passa(['git commit -m "feat: x (T-2100)"'], "$BASE"),
}


def divergencia(trecho, pasta, comando):
    """A linha do caso que não deu o esperado, ou None."""
    motivo = julgar(real(comando), real(pasta))
    if (trecho is None and motivo is None) or (trecho is not None and motivo is not None and trecho in motivo):
        return None
    return "  esperado %s, deu %s: %r (em %s)" % (trecho or "passar", motivo or "passa", comando, pasta)


def sem_git_a_toa():
    """O commit sem a marca, e o comando que não é commit, não chamam o git."""
    chamadas, verdadeiro = [], disco.git
    disco.git = lambda *a: chamadas.append(a)
    for comando in ("ls -la", "git status", 'git commit -m "feat: x"', "git commit -F limpa.txt", 'git tag -m "T-1" v1'):
        neutra.do_comando(visiveis(comando, PASTAS["NEU"], PROGRAMAS))
    disco.git = verdadeiro
    return ["  chamou o git: %r" % (c,) for c in chamadas]


falhas, total = 0, 0
for nome, casos in GRUPOS.items():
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
