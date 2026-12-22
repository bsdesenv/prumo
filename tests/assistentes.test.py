#!/usr/bin/env python3
"""Prova os assistentes do instalador (instalador/assistentes.py): o binário no PATH, a extensão do Claude
Code no editor, o --version com limite (o que dorme, o que deixa neto com o pipe aberto, o que sai com erro e
o que não abre), o OpenCode 2.x fora do que abre, PRUMO_SEM_DETECCAO e a primeira tela marcando o Claude Code
com a extensão e sem o comando claude.

Os binários são falsos, num diretório temporário; o PATH é só esse diretório e o HOME é temporário, então o
claude real da máquina não entra.
"""
import os
import shutil
import signal
import sys
import tempfile
import time

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, AQUI)

from instalador import assistentes, respostas  # noqa: E402
from instalador.borda import projeto  # noqa: E402

# O TMPDIR do macOS passa pelo link /var: o caminho sai resolvido, e as comparações pedem isso.
tempfile.tempdir = os.path.realpath(tempfile.gettempdir())
RAIZ = tempfile.mkdtemp(prefix="assistentes-")
SLEEP = shutil.which("sleep") or "/bin/sleep"  # achado antes de o PATH virar o dos falsos
ORIGINAL = dict(os.environ)
VARIAVEIS = ("PRUMO_CLAUDE", "PRUMO_OPENCODE", "PRUMO_SEM_DETECCAO", "TERM_PROGRAM")
CONTADOR = [0]
falhas = []


class Parou(Exception):
    """Para o resolver na primeira pergunta: a tela já está nos itens capturados."""


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def nova(*partes):
    CONTADOR[0] += 1
    caminho = os.path.join(RAIZ, "c%d" % CONTADOR[0], *partes)
    os.makedirs(caminho, exist_ok=True)
    return caminho


def falso(nome, corpo, pasta, cabeca="#!/bin/sh"):
    """Um binário falso: a linha de shebang e o corpo, executável. Devolve o caminho."""
    caminho = os.path.join(pasta, nome)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(cabeca + "\n" + corpo + "\n")
    os.chmod(caminho, 0o755)
    return caminho


def bin_com(**falsos):
    """Uma pasta para o PATH com os falsos: nome=corpo (claude=..., opencode=...)."""
    pasta = nova("bin")
    for nome, corpo in falsos.items():
        falso(nome, corpo, pasta)
    return pasta


def cenario(bin_dir, home=None, **extra):
    """O ambiente do caso: PATH só com a pasta dos falsos, HOME temporário e nenhuma variável do instalador
    herdada. O cache do --version é por processo, então zera também."""
    for chave in VARIAVEIS:
        os.environ.pop(chave, None)
    os.environ["PATH"] = bin_dir
    os.environ["HOME"] = home if home is not None else nova("home")
    os.environ.update(extra)
    assistentes._VERSOES.clear()


def extensao(home, editor=".vscode", nome="anthropic.claude-code-2.1.0"):
    pasta = os.path.join(home, editor, "extensions", nome)
    os.makedirs(pasta, exist_ok=True)
    return pasta


def primeira_tela(proj):
    """O item de runtimes da primeira pergunta do resolver, como o terminal o recebe."""
    capturados = []

    def pergunta(itens):
        capturados.extend(itens)
        raise Parou()

    args = {"etapas": ["maquina"], "tela": True, "runtimes": None, "opcionais": {}, "ignorar": None,
            "trava": None, "anterior": None, "modelos": None}
    try:
        respostas.resolver(proj, {}, args, perguntar=pergunta)
    except Parou:
        pass
    return capturados[0] if capturados else None


def caso_binario():
    b = bin_com(claude="echo 2.1.0")
    cenario(b)
    conferir("binario: o claude achado no PATH", assistentes.binario("claude") == os.path.join(b, "claude"))
    cenario(nova("vazio"))
    conferir("binario: sem o comando, None", assistentes.binario("claude") is None)
    outro = falso("meu-claude", "echo 9.9.9", nova("outro"))
    cenario(nova("vazio"), PRUMO_CLAUDE=outro)
    conferir("binario: PRUMO_CLAUDE troca o binário do claude", assistentes.binario("claude") == outro)
    oc = falso("meu-opencode", "echo 1.19.5", nova("outro"))
    cenario(nova("vazio"), PRUMO_OPENCODE=oc)
    conferir("binario: PRUMO_OPENCODE troca o binário do opencode", assistentes.binario("opencode") == oc)


def caso_extensao():
    h = nova("home")
    cenario(nova("vazio"), h)
    conferir("extensao: sem a pasta, None", assistentes.extensao_do_claude() is None)
    pasta = extensao(h)
    conferir("extensao: ~/.vscode/extensions/anthropic.claude-code-* achada",
             assistentes.extensao_do_claude() == pasta)
    h2 = nova("home")
    cenario(nova("vazio"), h2)
    arquivos = os.path.join(h2, ".windsurf", "extensions")
    os.makedirs(arquivos)
    open(os.path.join(arquivos, "anthropic.claude-code-1.0"), "w").close()
    conferir("extensao: um arquivo com esse nome não conta, só pasta", assistentes.extensao_do_claude() is None)
    h3 = nova("home")
    cenario(nova("vazio"), h3)
    cursor = extensao(h3, editor=".cursor")
    conferir("extensao: a do Cursor também conta", assistentes.extensao_do_claude() == cursor)


def caso_no_editor():
    h = nova("home")
    extensao(h)
    cenario(nova("vazio"), h, TERM_PROGRAM="vscode")
    conferir("no_editor: terminal do editor com a extensão", assistentes.no_editor() is True)
    cenario(nova("vazio"), h)
    conferir("no_editor: terminal comum com a extensão não conta", assistentes.no_editor() is False)
    cenario(nova("vazio"), nova("home"), TERM_PROGRAM="vscode")
    conferir("no_editor: terminal do editor sem a extensão não conta", assistentes.no_editor() is False)


def caso_na_maquina():
    h = nova("home")
    extensao(h)
    cenario(nova("vazio"), h)
    conferir("na_maquina: a extensão basta para o Claude Code", assistentes.na_maquina() == ["claude"])
    cenario(bin_com(claude="echo 2.1.0", opencode="echo 1.19.5"), nova("home"))
    conferir("na_maquina: os dois no PATH, na ordem claude e opencode",
             assistentes.na_maquina() == ["claude", "opencode"])
    cenario(nova("vazio"), nova("home"))
    conferir("na_maquina: nada achado, lista vazia", assistentes.na_maquina() == [])


def caso_versao():
    b = bin_com(claude="echo 2.1.0")
    cenario(b)
    conferir("versao: a saída do --version, sem as bordas", assistentes.versao("claude") == "2.1.0")
    cenario(bin_com(claude="echo 1.2.3\nexit 3"))
    conferir("versao: código de saída diferente de zero, None", assistentes.versao("claude") is None)
    bruto = nova("bruto")
    falso("claude", "echo 1.2.3", bruto, cabeca="#!/nao/existe/xyz")
    cenario(bruto)
    conferir("versao: o binário que não abre, None", assistentes.versao("claude") is None)

    contador = os.path.join(nova("conta"), "vezes")
    cenario(bin_com(claude='echo x >> "%s"\necho 1.0.0' % contador))
    versoes = [assistentes.versao("claude"), assistentes.versao("claude")]
    with open(contador, encoding="utf-8") as f:
        vezes = len(f.read().splitlines())
    conferir("versao: a resposta fica guardada, e o binário não é perguntado duas vezes",
             versoes == ["1.0.0", "1.0.0"] and vezes == 1)

    assistentes.LIMITE_VERSAO = 1
    try:
        cenario(bin_com(claude="exec %s 30" % SLEEP))
        t0 = time.time()
        dorme = assistentes.versao("claude")
        dt = time.time() - t0
        conferir("versao: o que dorme passa do limite, morre e dá None (sem esperar os 30 s)",
                 dorme is None and dt < 6)

        pid = os.path.join(nova("pid"), "neto")
        cenario(bin_com(claude='%s 30 &\necho $! > "%s"\n%s 30' % (SLEEP, pid, SLEEP)))
        t0 = time.time()
        neto = assistentes.versao("claude")
        dt = time.time() - t0
        conferir("versao: o filho que deixa neto dormindo no limite dá None sem prender o instalador",
                 neto is None and dt < 6)

        pid2 = os.path.join(nova("pid"), "neto2")
        cenario(bin_com(claude='echo 2.0.0\n%s 30 &\necho $! > "%s"\nexit 0' % (SLEEP, pid2)))
        t0 = time.time()
        saiu = assistentes.versao("claude")
        dt = time.time() - t0
        conferir("versao: o neto que fica com a saída aberta não prende a leitura depois de sair com 0",
                 saiu == "2.0.0" and dt < 3)
        with open(pid2, encoding="utf-8") as f:
            try:
                os.kill(int(f.read().strip()), signal.SIGKILL)
            except (OSError, ValueError):
                pass
    finally:
        assistentes.LIMITE_VERSAO = 10


def caso_sem_deteccao():
    b = bin_com(claude="echo 2.1.0", opencode="echo 1.19.5")
    h = nova("home")
    extensao(h)
    cenario(b, h, TERM_PROGRAM="vscode", PRUMO_SEM_DETECCAO="1")
    conferir("sem detecção: binário, extensão, editor e versão não acham nada",
             assistentes.binario("claude") is None and assistentes.extensao_do_claude() is None
             and assistentes.no_editor() is False and assistentes.versao("claude") is None)
    conferir("sem detecção: as listas saem vazias, inclusive as que não acham nada",
             assistentes.na_maquina() == [] and assistentes.para_abrir(["claude", "opencode"]) == []
             and assistentes.nao_respondem(["claude", "opencode"]) == []
             and assistentes.nao_achados(["claude", "opencode"]) == [])


def caso_abrir():
    cenario(bin_com(claude="echo 2.1.0", opencode="echo 2.0.1"), nova("home"))
    conferir("para_abrir: o OpenCode 2.x não entra; o Claude Code entra",
             assistentes.para_abrir(["claude", "opencode"]) == ["claude"])
    conferir("para_abrir: o OpenCode 2.x fica de fora mesmo na frente",
             assistentes.para_abrir(["opencode", "claude"]) == ["claude"])
    cenario(bin_com(claude="echo 2.1.0", opencode="echo 1.19.5"), nova("home"))
    conferir("para_abrir: o OpenCode 1.x entra, na ordem recebida",
             assistentes.para_abrir(["opencode", "claude"]) == ["opencode", "claude"])
    conferir("opencode_2x: 2.x e v2 sim; 1.x, vazio e nada não",
             assistentes.opencode_2x("2.0.1") and assistentes.opencode_2x("v2.0.0")
             and not assistentes.opencode_2x("1.19.5") and not assistentes.opencode_2x("")
             and not assistentes.opencode_2x(None))
    cenario(bin_com(opencode="echo 2.0.1"), nova("home"))
    conferir("projeto.opencode_2: a 2.x volta com a versão", projeto.opencode_2({"opencode": True}) == "2.0.1")
    cenario(bin_com(opencode="echo 1.19.5"), nova("home"))
    conferir("projeto.opencode_2: a 1.x volta None", projeto.opencode_2({"opencode": True}) is None)


def caso_nao_respondem():
    h = nova("home")
    extensao(h)
    cenario(bin_com(claude="echo 1.2.3\nexit 3"), h)
    conferir("nao_respondem: o claude com binário que sai com erro",
             assistentes.nao_respondem(["claude", "opencode"]) == ["claude"])
    conferir("para_abrir: o que não respondeu fica de fora", assistentes.para_abrir(["claude", "opencode"]) == [])
    conferir("nao_achados: o Claude Code com a extensão está achado; o opencode sem binário não",
             assistentes.nao_achados(["claude", "opencode"]) == ["opencode"])
    cenario(nova("vazio"), nova("home"))
    conferir("nao_achados: sem binário nem extensão, os dois",
             assistentes.nao_achados(["claude", "opencode"]) == ["claude", "opencode"])
    cenario(nova("vazio"), h)
    conferir("nao_respondem: a extensão não é binário, então não entra", assistentes.nao_respondem(["claude"]) == [])


def caso_primeira_tela():
    h = nova("home")
    extensao(h)
    cenario(nova("vazio"), h)
    item = primeira_tela(nova("projeto"))
    conferir("primeira tela: a extensão marca o Claude Code sem o comando claude",
             item is not None and item["padrao"] == ["claude"]
             and item["dicas"]["claude"] == "encontrado nesta máquina")
    cenario(nova("vazio"), nova("home"))
    item = primeira_tela(nova("projeto"))
    conferir("primeira tela: sem nada, o Claude Code não vem marcado",
             item is not None and not item["padrao"] and item["dicas"]["claude"] == "")
    cenario(nova("vazio"), h, PRUMO_SEM_DETECCAO="1")
    item = primeira_tela(nova("projeto"))
    conferir("primeira tela: com PRUMO_SEM_DETECCAO, a extensão não marca nada",
             item is not None and not item["padrao"] and item["dicas"]["claude"] == "")


def main():
    try:
        caso_binario()
        caso_extensao()
        caso_no_editor()
        caso_na_maquina()
        caso_versao()
        caso_sem_deteccao()
        caso_abrir()
        caso_nao_respondem()
        caso_primeira_tela()
    finally:
        os.environ.clear()
        os.environ.update(ORIGINAL)
        shutil.rmtree(RAIZ, ignore_errors=True)
    print(f"assistentes: {len(falhas)} falha(s)")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
