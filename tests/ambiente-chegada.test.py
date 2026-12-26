#!/usr/bin/env python3
"""A chegada que aumenta a lista, o link cujo alvo saiu e a vez onde o disco não trava.

A mesa é a de ambiente-dois-devs.test.py.
"""
import importlib.util
import json
import os
import sys

_spec = importlib.util.spec_from_file_location(
    "uma_vez", os.path.join(os.path.dirname(os.path.realpath(__file__)), "ambiente-uma-vez.test.py"))
U = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(U)
D, KIT_JSON, PRODUTO, ESTADO, TEXTO = U.D, U.KIT_JSON, U.PRODUTO, U.ESTADO, U.TEXTO
Mesa, Dev, conferir, remendado = U.Mesa, U.Dev, U.conferir, U.remendado
GANCHO = ".claude/settings.json"


def cresce(ana, grupo, arquivos):
    """A Ana põe mais um grupo no repositório à parte, e envia."""
    kit = json.loads(ana.ler(KIT_JSON))
    kit["git"]["destinos"][grupo] = "aparte"
    ana.escrever(KIT_JSON, json.dumps(kit, indent=1) + "\n")
    for rel, texto in arquivos.items():
        ana.escrever(rel, texto)
    for comando in ("iniciar", "enviar"):
        rc, saida = ana.amb(comando)
        assert rc == 0, saida


def na_lista(dev, rel):
    with open(os.path.join(dev.gitdir(), "prumo", "caminhos")) as f:
        return rel in f.read().split()


def caso_lista_que_parou_no_meio(tmp):
    for nome, remendo in (("nos-arquivos", "J._levar = lambda *a: os._exit(9)"),
                          ("antes-da-lista", "from instalador.ambiente import clonar as K\n"
                                             "K.aplicar_lista = lambda *a: os._exit(9)")):
        mesa = Mesa(tmp, nome)
        ana, beto = mesa.devs
        cresce(ana, "instrucoes", {"CLAUDE.md": "da ana\n"})
        rc, saida = remendado(beto, remendo, "receber")
        assert rc == 9, saida
        rc, saida = beto.amb("receber")
        conferir("%s: o comando seguinte aplica a lista, com o exclude do código" % nome,
                 rc == 0 and na_lista(beto, "CLAUDE.md") and beto.git("status", "--porcelain") == ""
                 and "A equipe passou a guardar também as instruções." in saida, saida)
        beto.escrever("CLAUDE.md", "do beto\n")
        rc, saida = beto.amb("salvar")
        conferir("%s: e o que era do grupo novo passa a ser salvo" % nome,
                 rc == 0 and U.no_historico(beto, "CLAUDE.md") == b"do beto\n" and "A equipe" not in saida, saida)


def caso_grupo_tirado_por_quem_esta_aqui(tmp):
    """A pessoa tirou o grupo do kit.json: o que o último commit ainda diz não o traz de volta."""
    mesa = Mesa(tmp, "tirado", ("ana",))
    ana = mesa.devs[0]
    cresce(ana, "instrucoes", {"CLAUDE.md": "da ana\n"})
    kit = json.loads(ana.ler(KIT_JSON))
    kit["git"]["destinos"]["instrucoes"] = "maquina"
    ana.escrever(KIT_JSON, json.dumps(kit, indent=1) + "\n")
    linhas = os.path.join(ana.gitdir(), "prumo", "caminhos")
    with open(linhas) as f:
        sem = [x for x in f.read().splitlines() if x not in ("CLAUDE.md", "AGENTS.md")]
    with open(linhas, "w") as f:
        f.write("\n".join(sem) + "\n")
    rc, saida = ana.amb("salvar")
    conferir("o grupo que a pessoa tirou não volta sozinho",
             rc == 0 and not na_lista(ana, "CLAUDE.md") and "A equipe" not in saida and "aviso:" not in saida, saida)


def caso_grupo_novo_dito(tmp):
    mesa = Mesa(tmp, "ganchos")
    ana, beto = mesa.devs
    cresce(ana, "agente", {GANCHO: "{}\n"})
    rc, saida = beto.amb("receber")
    conferir("o gancho que chega num grupo novo não chega calado",
             rc == 0 and beto.ler(GANCHO) == "{}\n" and "A equipe passou a guardar também a configuração do agente, "
             "com ganchos e configurações que o assistente roda." in saida, saida)


def caso_link_com_alvo_que_saiu(tmp):
    mesa = Mesa(tmp, "quebrado")
    ana, beto = mesa.devs
    beto.escrever("spec/outro-nome.md", TEXTO)
    beto.manda(PRODUTO, None)
    os.symlink("produto.md", os.path.join(ana.projeto, "spec", "l.md"))
    ana.amb("salvar")
    rc, saida = ana.amb("enviar")  # junta: o link dela e o nome novo dele
    assert rc == 0, saida
    aviso = "spec/l.md é um link para spec/produto.md, que não existe mais. Aponte-o para o arquivo certo"
    rc, saida = beto.amb("receber")
    conferir("o link cujo alvo o outro renomeou é recebido, com o aviso",
             rc == 0 and os.path.islink(os.path.join(beto.projeto, "spec", "l.md")) and aviso in saida, saida)
    tirar = "salvar --apagar spec/l.md`."  # o link está no ambiente de quem lê o aviso: o comando vem junto
    conferir("o link que chega traz o comando de tirar do ambiente", tirar in saida, saida)
    beto.escrever(ESTADO, "segue\n")
    rc, saida = beto.amb("salvar")
    conferir("e o salvar segue, repetindo o aviso",
             rc == 0 and aviso in saida and tirar in saida and "commit feito" in saida, saida)
    caio = Dev(mesa, "caio")
    rc, saida = caio.amb("clonar", mesa.srv)
    conferir("e o clonar também", rc == 0 and aviso.split(". ")[0] in saida and tirar in saida, saida)

    os.remove(os.path.join(ana.projeto, "spec", "l.md"))
    os.symlink("estado.md", os.path.join(ana.projeto, "spec", "l.md"))
    ana.amb("salvar")
    os.rename(os.path.join(ana.projeto, ESTADO), os.path.join(ana.projeto, "spec", "situacao.md"))
    rc, saida = ana.amb("salvar")
    conferir("quem renomeia o alvo do próprio link salva, e é avisado",
             rc == 0 and "spec/l.md é um link para spec/estado.md, que não existe mais" in saida, saida)


def caso_vez(tmp):
    mesa = Mesa(tmp, "sem-trava", ("ana",))
    ana = mesa.devs[0]
    ana.escrever(PRODUTO, "novo\n")
    remendo = ("import errno, fcntl\n"
               "def sem(*a):\n"
               "    raise OSError(errno.ENOLCK, 'No locks available')\n"
               "fcntl.flock = sem")
    rc, saida = remendado(ana, remendo, "salvar")
    conferir("onde o disco não trava, o comando diz e segue",
             rc == 0 and "não deixa travar o ambiente" in saida and "commit feito" in saida, saida)
    arquivo = U.segurar(ana)
    arquivo.truncate(0)
    arquivo.write("4321\n")
    arquivo.flush()
    rc, saida = remendado(ana, "V.AVISA_APOS, V.DESISTE_APOS = 0.2, 0.4", "salvar")
    arquivo.close()
    conferir("a recusa diz qual processo está com a vez", rc == 1 and "(processo 4321)" in saida, saida)
    ana.amb("salvar")
    with open(os.path.join(ana.gitdir(), "prumo", "vez")) as f:
        dono = f.read().strip()
    conferir("e quem toma a vez grava o próprio número", dono.isdigit() and dono != "4321", dono)


def caso_recusa_ao_aplicar(tmp):
    mesa = Mesa(tmp, "recusa")
    ana, beto = mesa.devs
    cresce(ana, "instrucoes", {"CLAUDE.md": "da ana\n"})
    remendo = ("from instalador.ambiente import clonar as K\n"
               "def falha(*a):\n"
               "    raise K._Recusa(1, 'o exclude não gravou')\n"
               "K.aplicar_no_projeto = falha")
    rc, saida = remendado(beto, remendo, "receber")
    conferir("a recusa do exclude, fora do clonar, sai em palavras",
             rc == 1 and "recusado: o exclude não gravou" in saida and "Traceback" not in saida, saida)


if __name__ == "__main__":
    sys.exit(D.provar("ambiente-chegada", (
        caso_lista_que_parou_no_meio, caso_grupo_tirado_por_quem_esta_aqui, caso_grupo_novo_dito,
        caso_link_com_alvo_que_saiu, caso_vez, caso_recusa_ao_aplicar)))
