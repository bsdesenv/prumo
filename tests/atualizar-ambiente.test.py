#!/usr/bin/env python3
"""Prova do atualizar sobre o sobreposto do ambiente (AC-2304): o --aplicar regrava os ganchos, a varredura e o
info/exclude de quem continua no atalho 4, e sem --aplicar o sobreposto não muda um byte.

O projeto é instalado pelo instalar do kit (só a etapa ignorar), num HOME e num git global só desta prova, e o
atualizar roda como processo, de um clone do HEAD com os módulos da árvore por cima (ele recusa kit sujo, e o
teste não depende da árvore de quem roda). O estrago do sobreposto (ganchos apagados, exclude e
caminhos trocados) é feito à mão, para a regravação ter o que consertar. Duas mutações (o --aplicar ignorado na
função, e a chamada tirada do atualizar.py) têm de fazer a checagem falhar.
"""
import atexit
import contextlib
import hashlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import types

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tempfile.tempdir = os.path.realpath(tempfile.gettempdir())  # o macOS passa pelo link /var
TMP = tempfile.mkdtemp(prefix="atualizar-ambiente-")
atexit.register(shutil.rmtree, TMP, True)
CASA = os.path.join(TMP, "casa")
os.makedirs(CASA)
with open(os.path.join(TMP, "gitconfig"), "w"):
    pass
ENV = {k: v for k, v in os.environ.items() if k not in ("PRUMO", "PRUMO_SO_PADROES", "GITHUB_ACTIONS", "GITHUB_EVENT_NAME",
                                                        "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
ENV.update(HOME=CASA, GIT_CONFIG_GLOBAL=os.path.join(TMP, "gitconfig"), GIT_CONFIG_NOSYSTEM="1",
           GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com", GIT_COMMITTER_NAME="t",
           GIT_COMMITTER_EMAIL="t@example.com", PYTHONDONTWRITEBYTECODE="1")
falhas = []
KIT = os.path.join(TMP, "kit")

sys.path.insert(0, AQUI)
from instalador import destinos as D  # noqa: E402
from instalador.ambiente import sobreposto as S  # noqa: E402
from instalador.ambiente.contrato import ContratoAmbiente as C  # noqa: E402


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def rodar(*cmd, cwd=None):
    return subprocess.run(list(cmd), cwd=cwd, env=ENV, stdin=subprocess.DEVNULL, capture_output=True, text=True)


def clonar_o_kit():
    """Um clone do HEAD com o atualizar.py e os módulos do instalador/ de agora por cima (nenhum é peça do manifesto)."""
    r = rodar("git", "clone", "-q", AQUI, KIT)
    conferir("clone do kit para o atualizar", r.returncode == 0)
    sobrepor = ["atualizar.py", "maquina.json", os.path.join("pecas", "claude", "settings.json")]
    for raiz, dirs, arqs in os.walk(os.path.join(AQUI, "instalador")):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        sobrepor += [os.path.relpath(os.path.join(raiz, a), AQUI) for a in arqs if a.endswith((".py", "pre-commit", "pre-push"))]
    for rel in sobrepor:
        os.makedirs(os.path.dirname(os.path.join(KIT, rel)) or KIT, exist_ok=True)
        shutil.copy(os.path.join(AQUI, rel), os.path.join(KIT, rel))


def atualizar(proj, *args):
    return rodar(sys.executable, os.path.join(KIT, "atualizar.py"), "--projeto", proj, *args)


def foto(raiz):
    """Caminho, modo e sha256 de todo arquivo da árvore."""
    saida = {}
    for d, _, arqs in os.walk(raiz):
        for a in arqs:
            c = os.path.join(d, a)
            with open(c, "rb") as f:
                saida[os.path.relpath(c, raiz)] = (os.stat(c).st_mode & 0o777, hashlib.sha256(f.read()).hexdigest())
    return saida


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def projeto(nome, ambiente):
    """Um projeto git com um commit, instalado no ambiente pedido; devolve (pasta, git-dir do sobreposto)."""
    proj = os.path.join(TMP, nome)
    os.makedirs(os.path.join(proj, "spec"))
    for rel in ("spec/a.md", "CLAUDE.md"):
        with open(os.path.join(proj, rel), "w", encoding="utf-8") as f:
            f.write("conteúdo de " + rel + "\n")
    rodar("git", "init", "-q", cwd=proj)
    rodar("git", "add", "-A", cwd=proj)
    rodar("git", "commit", "-q", "-m", "i", cwd=proj)
    r = rodar(sys.executable, os.path.join(AQUI, "instalar.py"), "--projeto", proj, "--etapa", "ignorar",
              "--sem-perguntas", "--ambiente", ambiente)
    conferir(f"{nome}: instalado no atalho {ambiente}", r.returncode == 0)
    return proj, os.path.join(CASA, ".prumo", "ambientes", C.nome_do_sobreposto(proj))


def estragar(gitdir):
    """O sobreposto de uma versão antiga: sem os ganchos, com o exclude e os caminhos trocados."""
    for nome in ("pre-commit", "pre-push", "varredura.py"):
        os.remove(os.path.join(gitdir, "hooks", nome))
    for rel in ("info/exclude", C.ARQ_CAMINHOS):
        with open(os.path.join(gitdir, rel), "w", encoding="utf-8") as f:
            f.write("velho\n")


def regravado(proj, gitdir):
    """Os ganchos, a varredura, o exclude e os caminhos voltaram, como o regravar do sobreposto os escreve."""
    destinos = D.ATALHOS["aparte"]
    try:
        hooks = {n: (S.GANCHOS if n != S.VARREDURA else S.AQUI) for n in (*S.GANCHOS_COPIADOS, S.VARREDURA)}
        for nome, origem in hooks.items():
            alvo = os.path.join(gitdir, "hooks", nome)
            if not os.path.isfile(alvo) or not os.access(alvo, os.X_OK) \
                    or open(alvo, "rb").read() != open(os.path.join(origem, nome), "rb").read():
                return False
        return (ler(os.path.join(gitdir, "info", "exclude")) == "\n".join(D.negacoes_sobreposto(destinos, D.GRUPOS_PADRAO)) + "\n"
                and ler(os.path.join(gitdir, C.ARQ_CAMINHOS))
                == "\n".join(D.caminhos_aparte(destinos, D.GRUPOS_PADRAO)) + "\n")
    except OSError:
        return False


clonar_o_kit()
p4, g4 = projeto("no-quatro", "aparte")
conferir("o sobreposto nasceu ligado ao projeto no atalho 4", S.ligado(p4) == g4 and os.path.isfile(os.path.join(g4, "HEAD")))
conferir("o sobreposto recém-criado já tem os ganchos, o exclude e os caminhos", regravado(p4, g4))

# sem --aplicar: o sobreposto e o projeto não mudam um byte, nem o que está estragado
estragar(g4)
conferir("o sobreposto estragado não bate com o que o regravar escreve (a prova não passa no vazio)", not regravado(p4, g4))
sobre, projf = foto(g4), foto(p4)
r = atualizar(p4)
conferir("sem --aplicar, o atualizar não muda nenhum byte do sobreposto nem do projeto",
         foto(g4) == sobre and foto(p4) == projf and "atualizar: kit" in r.stdout)
conferir("sem --aplicar, o atualizar não diz que regravou o sobreposto", "repositório do ambiente" not in r.stdout)

# com --aplicar: quem continua no 4 tem os ganchos, a varredura, o exclude e os caminhos de volta
r = atualizar(p4, "--aplicar")
conferir("com --aplicar, o atualizar regrava os ganchos, a varredura, o exclude e os caminhos do sobreposto",
         regravado(p4, g4) and "ambiente: ganchos, varredura e info/exclude do repositório do ambiente regravados" in r.stdout)
conferir("com --aplicar, a ligação e o histórico do sobreposto ficam como estavam",
         S.ligado(p4) == g4 and rodar("git", "--git-dir", g4, "rev-list", "--count", "HEAD").stdout.strip() == "1")

# um projeto que saiu do 4: o sobreposto desligado não é tocado nem religado pelo atualizar
S.desligar(p4)
estragar(g4)
sobre = foto(g4)
r = atualizar(p4, "--aplicar")
conferir("o sobreposto desligado não é regravado nem religado pelo atualizar --aplicar",
         foto(g4) == sobre and S.ligado(p4) is None and "repositório do ambiente" not in r.stdout)

# um projeto fora do 4 não ganha sobreposto nem linha
p3, g3 = projeto("no-tres", "maquina")
r = atualizar(p3, "--aplicar")
conferir("um projeto sem grupo à parte não ganha sobreposto nem linha do ambiente",
         not os.path.exists(g3) and S.ligado(p3) is None and "repositório do ambiente" not in r.stdout)

# mutação 1: a função que ignora o --aplicar muda o sobreposto sem ele (a checagem do diagnóstico falha)
p5, g5 = projeto("mutacao-funcao", "aparte")
estragar(g5)
fonte_escolhas = os.path.join(AQUI, "instalador", "tela", "escolhas.py")
src = ler(fonte_escolhas)
trecho = "    if not aplicar or destinos is None"
mutante = types.ModuleType("escolhas_mutante")
mutante.__file__ = fonte_escolhas
if src.count(trecho) == 1:
    exec(compile(src.replace(trecho, "    if destinos is None", 1), fonte_escolhas, "exec"), mutante.__dict__)
    os.environ["HOME"] = CASA
    gravado = {"git": {"destinos": dict(D.ATALHOS["aparte"])}}
    with contextlib.redirect_stdout(io.StringIO()):
        mutante.regravar_ambiente(p5, gravado, False, [], None)
    conferir("mutação: a função que ignora o --aplicar regrava o sobreposto sem ele (a checagem do diagnóstico falha)",
             regravado(p5, g5))
else:
    conferir("mutação: o trecho do --aplicar existe uma vez só no escolhas.py", False)

# mutação 2: o atualizar.py sem a chamada não regrava nada (a checagem do --aplicar falha)
estragar(g5)
chamada = "    regravar_ambiente(proj, gravado, a.aplicar, avisos, ui_mod)"
src = ler(os.path.join(AQUI, "atualizar.py"))
if src.count(chamada) == 1:
    atualizar(p5, "--aplicar")
    conferir("mutação: com o atualizar.py inteiro, o sobreposto estragado volta (a prova não passa no vazio)",
             regravado(p5, g5))
    estragar(g5)
    with open(os.path.join(KIT, "atualizar.py"), "w", encoding="utf-8") as f:
        f.write(src.replace(chamada, "    pass", 1))
    atualizar(p5, "--aplicar")
    conferir("mutação: o atualizar.py sem a chamada deixa o sobreposto como estava (a checagem do --aplicar falha)",
             not regravado(p5, g5))
else:
    conferir("mutação: a chamada existe uma vez só no atualizar.py", False)

print(f"atualizar-ambiente: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
