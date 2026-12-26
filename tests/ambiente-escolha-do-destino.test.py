#!/usr/bin/env python3
"""A escolha do instalar sobre onde vai cada grupo vale, para mais e para menos: o kit.json que o ambiente ainda guarda
não traz de volta o grupo que saiu, e o que a cópia no código deixaria de fora fica gravado.

A bancada é a do ambiente-some-da-pasta.
"""
import importlib.util
import json
import os
import sys

spec = importlib.util.spec_from_file_location(
    "some", os.path.join(os.path.dirname(os.path.realpath(__file__)), "ambiente-some-da-pasta.test.py"))
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)

D, conferir, rodar, KIT = T.D, T.conferir, T.rodar, T.KIT
PRODUTO, KITJ = T.PRODUTO, T.KITJ
# o atualizar --escolhas, com o seletor e o sim respondidos, e o instalar sem terminal
TROCAR = """import json, os, subprocess, sys
sys.path.insert(0, {kit!r})
from instalador.tela import escolhas
escolhas.pergunta_ambiente = lambda atual: "junto"
escolhas.perguntar_sim_nao = lambda *a: True
escolhas.chamar_instalar = lambda proj, *args: not subprocess.run(
    [sys.executable, os.path.join({kit!r}, "instalar.py"), "--projeto", proj, "--sem-perguntas", "--runtimes",
     "claude", *args]).returncode
with open("spec/_fontes/kit.json") as f:
    print("trocou", escolhas.trocar_ambiente(os.getcwd(), json.load(f)))
"""


def prumo(dev, programa, *args):
    fixos = ["--sem-perguntas", "--runtimes", "claude"] if programa == "instalar.py" else ["--aplicar"]
    return rodar([sys.executable, os.path.join(KIT, programa), "--projeto", dev.projeto, *fixos, *args],
                 dev.projeto, dev.env)


def lista(dev):
    with open(os.path.join(dev.gitdir(), "prumo", "caminhos"), encoding="utf-8") as f:
        return f.read().split()


def a_spec_no_projeto(mesa, ana, caso):
    """Depois de a spec voltar ao projeto: nada dela vai ao servidor do ambiente, e a lista não a retoma."""
    ana.git("add", "-A")
    ana.git("commit", "-qm", "a spec volta ao projeto")
    antes = T.do_servidor(mesa, PRODUTO)
    ana.escrever(PRODUTO, "produto do projeto\n")
    ana.git("commit", "-qam", "o produto")
    for comando in ("salvar", "enviar", "receber", "iniciar"):
        ana.amb(comando)
    prumo(ana, "atualizar.py")
    rc, saida, outra = T.salvar_e_enviar(ana)
    conferir(caso + ": o kit.json antigo no ambiente não devolve a spec a ele",
             "spec/" not in lista(ana) and T.do_servidor(mesa, PRODUTO) == antes, saida + outra + str(lista(ana)))


def caso_spec_volta(tmp):
    mesa = T.bancada(tmp, "volta")
    ana = mesa.ana
    rc, saida = prumo(ana, "instalar.py", "--destino", "spec=projeto")
    conferir("devolver a spec ao projeto pelo instalar: a lista a solta, e o kit.json antigo fica no índice",
             rc in (0, 2) and "spec/" not in lista(ana)
             and json.loads(ana.sob("show", ":" + KITJ))["git"]["destinos"]["spec"] == "aparte", saida)
    a_spec_no_projeto(mesa, ana, "instalar --destino")

    mesa = T.bancada(tmp, "escolhas")
    ana = mesa.ana
    rc, saida = rodar([sys.executable, "-c", TROCAR.format(kit=KIT)], ana.projeto, ana.env)
    assert "trocou True" in saida, saida
    antes = mesa.topo()
    ana.git("add", "-A")
    ana.git("commit", "-qm", "tudo junto de novo")
    for comando in ("salvar", "enviar", "iniciar"):
        ana.amb(comando)
    conferir("atualizar --escolhas para tudo junto: nada mais vai ao servidor do ambiente", mesa.topo() == antes, saida)


def caso_escolha_gravada(tmp):
    """Com a cópia do kit.json no código e a hora zerada, o salvar o deixaria de fora."""
    mesa = T.bancada(tmp, "escolha", tirar=False)
    ana = mesa.ana
    prumo(ana, "atualizar.py")
    ana.amb("salvar")
    rc, saida = ana.amb("enviar")  # o enviar recusa o commit antigo com o que sai da lista
    assert rc == 0, saida
    ana.git("stash")
    ana.git("stash", "pop")

    def destino(onde):
        return json.loads(ana.sob("show", onde + ":" + KITJ))["git"]["destinos"]["agente"]

    rc, saida = prumo(ana, "instalar.py", "--destino", "agente=maquina")
    ana.amb("salvar")
    ana.amb("iniciar")
    prumo(ana, "atualizar.py")
    rc2, outra, mais = T.salvar_e_enviar(ana)
    conferir("o destino escolhido no instalar fica no ambiente, e os comandos seguintes não o desfazem",
             ".claude" not in lista(ana) and destino("HEAD") == "maquina"
             and '"agente": "maquina"' in T.do_servidor(mesa, KITJ), saida + outra + mais + str(lista(ana)))

    salvo = ana.sob("rev-parse", "HEAD:" + KITJ)
    ana.escrever(KITJ, ana.ler(KITJ) + "\n")  # difere do salvo sem mudar destino
    prumo(ana, "instalar.py")
    prumo(ana, "atualizar.py")
    conferir("o instalar que só repete a resposta, e o atualizar, não põem o kit.json no índice",
             ana.sob("rev-parse", ":" + KITJ) == salvo, ana.sob("diff", "--cached", "--stat"))


if __name__ == "__main__":
    sys.exit(D.provar("ambiente-escolha-do-destino", (caso_spec_volta, caso_escolha_gravada)))
