#!/usr/bin/env python3
"""Harness do instalador/borda/fonte.py: o kit e o git dele valem por carga.

Prova o `usar` (põe o KIT, recalcula o GIT, zera o cache do pacote), um kit de pacote carregado depois
de um clone no mesmo processo (e o inverso), e, pelo AST, que nenhum módulo de camada fora o `fonte` lê
KIT ou GIT soltos, importa os dois por nome ou usa __file__.
"""
import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# O produto resolve o caminho do projeto (realpath); no macOS o TMPDIR passa pelo link /var.
tempfile.tempdir = os.path.realpath(tempfile.gettempdir())
falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w") as f:
        f.write(texto)


sys.path.insert(0, AQUI)
from instalador.borda import fonte  # noqa: E402

AMBIENTE = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=cwd, check=True,
                   capture_output=True, env=AMBIENTE)


V1 = "peca v1\n"
MANIFESTO = json.dumps({"pecas": [{"origem": "a.txt", "destino": "spec/_fontes/a.txt", "sinal": "spec",
                                   "grupo": "a.txt"}]})
tmp = tempfile.mkdtemp()
try:
    # O clone: o toplevel do git é o próprio kit.
    clone = os.path.join(tmp, "clone")
    escrever(os.path.join(clone, "maquina.json"), MANIFESTO)
    escrever(os.path.join(clone, "a.txt"), V1)
    escrever(os.path.join(clone, "package.json"), json.dumps({"name": "k", "version": "9.9.9"}))
    git(clone, "init", "-q")
    git(clone, "add", "-A")
    git(clone, "commit", "-qm", "v1")
    h1 = fonte.blob(os.path.join(clone, "a.txt"))

    def pacote_em(pasta, versao, atual):
        """O kit do npm: sem .git, com o historico/pecas.json, o historico/objetos/ e o package.json."""
        escrever(os.path.join(pasta, "maquina.json"), MANIFESTO)
        escrever(os.path.join(pasta, "a.txt"), V1)
        escrever(os.path.join(pasta, "package.json"), json.dumps({"name": "k", "version": versao}))
        escrever(os.path.join(pasta, "historico", "pecas.json"),
                 json.dumps({"pecas": {"a.txt": {"atual": atual, "historico": [h1]}}}))
        escrever(os.path.join(pasta, "historico", "objetos", h1), V1)
        return pasta

    npm1 = pacote_em(os.path.join(tmp, "npm1"), "1.2.3", h1)
    npm2 = pacote_em(os.path.join(tmp, "npm2"), "2.0.0", h1)

    # --- usar ---
    conferir("blob: o hash de blob do git, sem chamar o git",
             h1 == subprocess.run(["git", "-C", clone, "rev-parse", "HEAD:a.txt"], capture_output=True,
                                  text=True, env=AMBIENTE).stdout.strip())
    devolvido = fonte.usar(clone)
    conferir("usar: põe o KIT e devolve o GIT, que é o do kit (clone: git vale)",
             fonte.KIT == clone and fonte.GIT is True and devolvido is fonte.GIT)
    conferir("usar: o kit de pacote (sem .git) tem GIT falso, e o devolve",
             fonte.usar(npm1) is False and fonte.KIT == npm1 and fonte.GIT is False)
    fonte.usar(clone)
    conferir("usar: o clone volta a ter GIT verdadeiro depois de um kit sem git",
             fonte.KIT == clone and fonte.GIT is True)

    # --- um kit de pacote carregado depois de um clone ---
    fonte.usar(clone)
    conferir("clone: o histórico da peça sai do git do kit",
             fonte.historico("a.txt") == {h1} and fonte.texto_do_blob(h1) == V1)
    conferir("clone: o kit limpo não tem peça suja",
             fonte.sujas() == [])
    escrever(os.path.join(clone, "a.txt"), "editada\n")
    conferir("clone: a peça editada no kit sai em sujas",
             fonte.sujas() == ["a.txt"])
    escrever(os.path.join(clone, "a.txt"), V1)
    conferir("clone: sem historico/, o pacote não existe", fonte.pacote() is None)

    fonte.usar(npm1)
    conferir("pacote depois do clone: o pacote lê o historico/pecas.json e o version do package.json",
             fonte.pacote() == ({"a.txt": {"atual": h1, "historico": [h1]}}, "v1.2.3"))
    conferir("pacote depois do clone: o histórico e o texto do blob saem do historico/ do pacote",
             fonte.historico("a.txt") == {h1} and fonte.texto_do_blob(h1) == V1)
    conferir("pacote depois do clone: o blob que o kit não teve não tem texto, e o que não é hash também não",
             fonte.texto_do_blob("0" * 40) is None and fonte.texto_do_blob("../x") is None)
    conferir("pacote depois do clone: kit em dia não tem peça alterada", fonte.alteradas() == [])
    escrever(os.path.join(npm1, "a.txt"), "editada\n")
    conferir("pacote depois do clone: a peça que não bate com o atual do historico sai em alteradas",
             fonte.alteradas() == ["a.txt"])
    escrever(os.path.join(npm1, "a.txt"), V1)

    # --- o cache do pacote vale por carga ---
    fonte.usar(npm1)
    antes = fonte.pacote()
    fonte.usar(npm2)
    conferir("usar: o pacote do segundo kit não é o do primeiro (o cache zera)",
             antes[1] == "v1.2.3" and fonte.pacote()[1] == "v2.0.0" and fonte.KIT == npm2)
    fonte.usar(clone)
    conferir("usar: o clone carregado depois de um pacote não herda o pacote",
             fonte.pacote() is None and fonte.GIT is True)
    escrever(os.path.join(npm2, "historico", "pecas.json"), json.dumps({"pecas": []}))
    fonte.usar(npm2)
    conferir("pacote: historico/pecas.json com pecas que não é objeto é pacote incompleto (None)",
             fonte.pacote() is None)
    shutil.rmtree(os.path.join(npm2, "historico"))
    fonte.usar(npm2)
    conferir("pacote: sem historico/ o pacote é None", fonte.pacote() is None)

    # --- nenhum módulo de camada, fora o fonte, lê KIT ou GIT soltos, importa por nome ou usa __file__ ---
    def soltos(texto):
        """Os usos proibidos num módulo de camada: KIT ou GIT como nome, import deles por nome, __file__."""
        achados = []
        for no in ast.walk(ast.parse(texto)):
            if isinstance(no, ast.Name) and no.id in ("KIT", "GIT", "__file__"):
                achados.append(("nome solto", no.id, no.lineno))
            elif isinstance(no, ast.ImportFrom) and any(a.name in ("KIT", "GIT") for a in no.names):
                achados.append(("import por nome", no.module, no.lineno))
            elif isinstance(no, ast.Attribute) and no.attr == "__file__":
                achados.append(("__file__", no.attr, no.lineno))
        return achados

    def modulos_de_camada():
        saida = []
        for camada in ("nucleo", "borda", "tela"):
            pasta = os.path.join(AQUI, "instalador", camada)
            if not os.path.isdir(pasta):
                continue
            for m in sorted(os.listdir(pasta)):
                if m.endswith(".py") and not (camada == "borda" and m == "fonte.py"):
                    saida.append(os.path.join(pasta, m))
        return saida

    for caminho in modulos_de_camada():
        with open(caminho, encoding="utf-8") as f:
            conferir("nomes soltos: " + os.path.relpath(caminho, AQUI) + " lê fonte.KIT e fonte.GIT, não KIT nem GIT",
                     soltos(f.read()) == [])
    base = "from instalador.borda import fonte\n\n\ndef le():\n    return fonte.KIT, fonte.GIT\n"
    conferir("nomes soltos: a leitura por fonte.KIT e fonte.GIT passa", soltos(base) == [])
    conferir("mutante: KIT como nome solto reprova",
             any(a[0] == "nome solto" for a in soltos(base + "\n\ndef kit():\n    return KIT\n")))
    conferir("mutante: GIT como nome solto reprova",
             any(a[0] == "nome solto" for a in soltos(base + "\n\ndef git():\n    return GIT\n")))
    conferir("mutante: import do KIT por nome reprova",
             any(a[0] == "import por nome" for a in soltos("from instalador.borda.fonte import KIT\n" + base)))
    conferir("mutante: import do GIT por nome reprova",
             any(a[0] == "import por nome" for a in soltos("from instalador.borda.fonte import GIT\n" + base)))
    conferir("mutante: __file__ reprova",
             any(a[0] == "nome solto" for a in soltos(base + "\nAQUI = __file__\n")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"fonte: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
