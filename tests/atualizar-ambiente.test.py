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
import json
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
    sobrepor = ["atualizar.py", "maquina.json", os.path.join("pecas", "claude", "settings.json"),
                os.path.join("pecas", "scripts", "segredos.py")]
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
    for nome in ("pre-commit", "pre-push", "varredura.py", "segredos.py"):
        os.remove(os.path.join(gitdir, "hooks", nome))
    for rel in ("info/exclude", C.ARQ_CAMINHOS):
        with open(os.path.join(gitdir, rel), "w", encoding="utf-8") as f:
            f.write("velho\n")


def regravado(proj, gitdir):
    """Os ganchos, a varredura, o exclude e os caminhos voltaram, como o regravar do sobreposto os escreve."""
    destinos = D.ATALHOS["aparte"]
    try:
        hooks = {n: (S.GANCHOS if n != S.VARREDURA else S.AQUI) for n in (*S.GANCHOS_COPIADOS, S.VARREDURA)}
        hooks["segredos.py"] = os.path.dirname(S.SEGREDOS)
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


def gravar(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


def blob_de(texto):
    dados = texto.encode()
    return hashlib.sha1(b"blob %d\0" % len(dados) + dados).hexdigest()


def aposentar_no_kit(destinos):
    """No clone do kit, o manifesto declara estes destinos aposentados, cada um como o kit o entregou."""
    caminho = os.path.join(KIT, "maquina.json")
    dados = json.loads(ler(caminho))
    dados["aposentadas"] = [{"destino": d, "entregues": [blob_de(t)], "motivo": "saiu do kit"} for d, t in destinos]
    gravar(caminho, json.dumps(dados, ensure_ascii=False) + "\n")
    rodar("git", "-C", KIT, "commit", "-qam", "aposenta")


def no_ambiente(gitdir):
    return rodar("git", "--git-dir", gitdir, "ls-tree", "-r", "--name-only", "HEAD").stdout.split()


def aposentada_fica_fora(nome):
    """Um projeto com uma peça do ambiente que o kit aposentou e outra, só do código, que também saiu: o atualizar
    --aplicar tira as duas da pasta, e o salvar seguinte registra a saída. Devolve (a peça fica fora, a saída)."""
    proj, gitdir = projeto(nome, "aparte")
    velha, codigo = os.path.join(proj, "spec", "velha.md"), os.path.join(proj, "docs", "velho-do-codigo.md")
    gravar(velha, "velha\n")
    gravar(codigo, "do codigo\n")
    rodar(sys.executable, os.path.join(AQUI, "ambiente.py"), "salvar", cwd=proj)
    antes = no_ambiente(gitdir)
    aposentar_no_kit([("spec/velha.md", "velha\n"), ("docs/velho-do-codigo.md", "do codigo\n")])
    r = atualizar(proj, "--aplicar")
    r2 = rodar(sys.executable, os.path.join(AQUI, "ambiente.py"), "salvar", cwd=proj)
    depois = no_ambiente(gitdir)
    fora = "spec/velha.md" in antes and "spec/velha.md" not in depois and not os.path.exists(velha)
    return fora and r2.returncode == 0 and not os.path.exists(velha), r.stdout + r.stderr + r2.stdout + r2.stderr


# a peça que o atualizar tira da pasta sai do índice do ambiente, e o salvar registra a saída
ok, saida = aposentada_fica_fora("aposentada")
conferir("a peça aposentada continua fora depois do salvar", ok)
if not ok:
    print(saida[-800:])

# o atualizar sem --aplicar só avisa: a peça sumida volta no receber, e nada é escrito
p7, g7 = projeto("sumida", "aparte")
gravar(os.path.join(p7, "spec", "nota.md"), "nota\n")  # só do ambiente: o código não tem este arquivo
rodar(sys.executable, os.path.join(AQUI, "ambiente.py"), "salvar", cwd=p7)
os.remove(os.path.join(p7, "spec", "nota.md"))
sobre7, projf7 = foto(g7), foto(p7)
r = atualizar(p7)
ok = foto(g7) == sobre7 and foto(p7) == projf7 and "não está na pasta" in r.stdout and "receber`" in r.stdout
conferir("o atualizar sem aplicar só avisa", ok)
if not ok:
    print(foto(g7) == sobre7, foto(p7) == projf7, r.stdout[:400], r.stderr[-300:])

# o --aplicar na pasta esvaziada traz de volta o que falta, kit.json incluso, antes de ler o kit.json
p8, g8 = projeto("esvaziada", "aparte")
kit8, a8 = os.path.join(p8, "spec", "_fontes", "kit.json"), os.path.join(p8, "spec", "nota.md")
gravar(a8, "nota\n")  # só do ambiente: o código não tem este arquivo
rodar(sys.executable, os.path.join(AQUI, "ambiente.py"), "salvar", cwd=p8)
kit8_antes, a8_antes = ler(kit8), ler(a8)
os.remove(kit8)
os.remove(a8)
r = atualizar(p8, "--aplicar")
voltou = r.stdout.find("do ambiente não estav")  # um arquivo ou mais: "estava" ou "estavam"
ok = json.loads(ler(kit8)).get("git") == json.loads(kit8_antes).get("git") and ler(a8) == a8_antes \
    and 0 <= voltou < r.stdout.find("atualizar: kit")
conferir("o --aplicar na pasta esvaziada, kit.json incluso, traz tudo de volta antes de ler o kit.json", ok)
if not ok:
    print(r.stdout[-600:], r.stderr[-300:])

# a worktree do ambiente recusa o atualizar antes de escrever, com e sem --aplicar
p9, g9 = projeto("worktree", "aparte")
wt = os.path.join(TMP, "worktree-de-worktree")
rodar("git", "worktree", "add", "-q", wt, "-b", "wt", cwd=p9)
sobre9, projf9 = foto(g9), foto(wt)
oks = []
for modo in ((), ("--aplicar",)):
    r = atualizar(wt, *modo)
    oks.append(r.returncode == 1 and "obedece a uma pasta só" in r.stderr and foto(g9) == sobre9 and foto(wt) == projf9)
    if not oks[-1]:
        print(modo, r.returncode, r.stdout[-400:], r.stderr[-400:])
conferir("a worktree do ambiente recusa o atualizar antes de escrever, com e sem --aplicar", all(oks))

# mutações: o trecho trocado no clone do kit reprova a prova; o arquivo volta ao que era depois de cada uma
ESCOLHAS_KIT = os.path.join(KIT, "instalador", "tela", "escolhas.py")


def fica_fora_com_mutante(nome, de, para):
    src = ler(ESCOLHAS_KIT)
    if src.count(de) != 1:
        return False, "trecho da mutação não achado"
    gravar(ESCOLHAS_KIT, src.replace(de, para, 1))
    try:
        return aposentada_fica_fora(nome)
    finally:
        gravar(ESCOLHAS_KIT, src)


ok, saida = fica_fora_com_mutante("aposentada-sem-tirar", "    _tirar_do_ambiente(gitdir, proj, itens, avisos, ui_mod)\n", "")
conferir("mutação: sem tirar do índice, a peça aposentada volta no salvar", not ok and "trecho" not in saida)
ok, saida = fica_fora_com_mutante("aposentada-segura-a-lista",
                                  "    saem = [c for c in caminhos if c in no_indice]\n",
                                  "    saem = caminhos if all(c in no_indice for c in caminhos) else []\n")
conferir("mutação: uma peça que não está no índice segura a lista inteira (a prova reprova)", not ok and "trecho" not in saida)

# mutação 1: a função que ignora o --aplicar muda o sobreposto sem ele (a checagem do diagnóstico falha)
p5, g5 = projeto("mutacao-funcao", "aparte")
estragar(g5)
fonte_escolhas = os.path.join(AQUI, "instalador", "tela", "escolhas.py")
src = ler(fonte_escolhas)
trecho = "    if not aplicar or not gitdir:"
mutante = types.ModuleType("escolhas_mutante")
mutante.__file__ = fonte_escolhas
if src.count(trecho) == 1:
    exec(compile(src.replace(trecho, "    if not gitdir:", 1), fonte_escolhas, "exec"), mutante.__dict__)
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
chamada = "    regravar_ambiente(proj, gravado, a.aplicar, avisos, ui_mod, saidas)"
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
