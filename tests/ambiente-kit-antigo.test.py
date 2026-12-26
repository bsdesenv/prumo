#!/usr/bin/env python3
"""O kit.json de um branch antigo não diz o que vai à parte: quem diz é o salvo no ambiente.

A bancada é a do ambiente-some-da-pasta, com um kit.json velho commitado no branch antigo.
"""
import importlib.util
import json
import os
import sys


def _carregar(nome, arquivo):
    spec = importlib.util.spec_from_file_location(
        nome, os.path.join(os.path.dirname(os.path.realpath(__file__)), arquivo))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


T = _carregar("some", "ambiente-some-da-pasta.test.py")
D, conferir, rodar, KIT = T.D, T.conferir, T.rodar, T.KIT
PLANO, OUTRO, KITJ, SALVOS, TEXTO = T.PLANO, T.OUTRO, T.KITJ, T.SALVOS, T.TEXTO

NO_PROJETO = dict.fromkeys(T.TUDO, "projeto")
SO_PLANOS = dict(NO_PROJETO, planos="aparte")
SEM_AGENTE = dict(T.TUDO, agente="maquina")


def kit(destinos):
    return json.dumps({"runtimes": ["claude"], "git": {"destinos": destinos}}, indent=1) + "\n"


def prumo(dev, programa, *args):
    return rodar([sys.executable, os.path.join(KIT, programa), "--projeto", dev.projeto, "--sem-perguntas"
                  if programa == "instalar.py" else "--aplicar", *args], dev.projeto, dev.env)


def lista(dev):
    """O que vai à parte: as linhas de prumo/caminhos, sem as negadas."""
    with open(os.path.join(dev.gitdir(), "prumo", "caminhos"), encoding="utf-8") as f:
        return sorted(x for x in f.read().split() if not x.startswith("!"))


def com_kit_velho(destinos):
    """A bancada, com o branch antigo gravando um kit.json de `destinos` por cima da versão que o ambiente salvou, e a
    Ana de volta no dela. Na história dele, a salva vem antes da velha."""
    def montar(tmp, nome):
        mesa = T.bancada(tmp, nome)
        ana = mesa.ana
        ana.git("checkout", "-q", "antigo")
        assert ana.ler(KITJ).strip() == T.salvo(ana, KITJ), "o branch antigo não parte da versão salva"
        ana.escrever(KITJ, kit(destinos))
        ana.git("add", "-f", KITJ)
        ana.git("commit", "-qm", "o kit antigo")
        ana.git("checkout", "-q", "main")
        rc, saida = ana.amb("receber")
        assert rc == 0, saida
        return mesa
    return montar


def no_servidor_de(mesa):
    return {rel: T.do_servidor(mesa, rel) for rel in SALVOS}


def voltar(mesa, ana, gancho, caso, antes, servidor):
    """Ao branch da pessoa: pelo gancho na hora, ou pelo receber. Nada falta na pasta nem no servidor."""
    ana.git("checkout", "-qf", "main")
    if gancho:
        conferir(caso + ": o gancho já devolve tudo na volta", T.foto(ana) == antes,
                 str([r for r in SALVOS if ana.ler(r) != antes[r]]))
    saidas = [ana.amb(comando) for comando in ("receber", "salvar", "enviar")]
    tela = "".join(s for _, s in saidas)
    conferir(caso + ": na volta, receber, salvar e enviar saem 0 e nada falta na pasta",
             all(rc == 0 for rc, _ in saidas) and T.foto(ana) == antes,
             tela + str([r for r in SALVOS if ana.ler(r) != antes[r]]))
    conferir(caso + ": e o servidor continua com tudo", no_servidor_de(mesa) == servidor, tela)


def diz_o_que_ficou(saida):
    return (PLANO + ": " + T.COPIA in saida and "salvar --da-pasta " in saida
            and "não tem grupo à parte" not in saida and "atalho 4" not in saida)


def caso_destinos_no_projeto(tmp):
    """O projeto que migrou: o kit.json do branch antigo diz que tudo vai com o projeto."""
    for mesa, ana, gancho, rotulo in T.com_e_sem_gancho(tmp, "migrado", com_kit_velho(NO_PROJETO)):
        caso = "destinos no projeto, " + rotulo
        antes, servidor, antiga = T.foto(ana), no_servidor_de(mesa), lista(ana)
        ana.git("checkout", "-q", "antigo")
        rc, saida = ana.amb("salvar")
        rc2, outra = ana.amb("enviar")
        conferir(caso + ": o salvar diz o que ficou de fora, sem mandar ao instalador",
                 rc == rc2 == 0 and diz_o_que_ficou(saida) and no_servidor_de(mesa) == servidor, saida + outra)
        voltar(mesa, ana, gancho, caso, antes, servidor)

        beto = T.beto_de(mesa)
        beto.escrever(PLANO, TEXTO + "do beto\n")
        rc, saida, outra = T.salvar_e_enviar(beto)
        assert rc == 0, saida + outra
        ana.git("checkout", "-q", "antigo")
        head = ana.head()
        rc, saida = ana.amb("receber")
        conferir(caso + ": o receber diz o que ficou de fora, sem mexer em nada nem mandar ao instalador",
                 rc == 3 and diz_o_que_ficou(saida) and ana.head() == head, saida)
        ana.escrever(OUTRO, "o que eu quero\n")
        rc, saida = ana.amb("salvar", "--da-pasta", OUTRO)
        conferir(caso + ": o salvar --da-pasta leva o pedido e diz o resto, e a lista não encolhe",
                 rc == 0 and T.salvo(ana, OUTRO) == "o que eu quero" and diz_o_que_ficou(saida)
                 and lista(ana) == antiga, saida)
        ana.git("checkout", "-qf", "main")
        saidas = [ana.amb(comando) for comando in ("receber", "salvar", "enviar")]
        conferir(caso + ": de volta, tudo chega à pasta e ao servidor, com o do Beto e o da pasta",
                 all(rc == 0 for rc, _ in saidas) and all(ana.ler(r) is not None for r in SALVOS)
                 and ana.ler(PLANO) == TEXTO + "do beto\n"
                 and no_servidor_de(mesa) == dict(servidor, **{PLANO: (TEXTO + "do beto").strip(),
                                                                OUTRO: "o que eu quero"}),
                 "".join(s for _, s in saidas))


def caso_menos_grupos(tmp):
    """O kit.json do branch antigo põe menos grupos à parte: nenhum comando ali encurta a lista."""
    comandos = (("iniciar", lambda dev: dev.amb("iniciar")),
                ("instalar --sem-perguntas", lambda dev: prumo(dev, "instalar.py")),
                ("instalar --destino", lambda dev: prumo(dev, "instalar.py", "--destino", "planos=aparte")),
                ("atualizar --aplicar", lambda dev: prumo(dev, "atualizar.py")))
    for n, (comando, rodar_la) in enumerate(comandos):
        for mesa, ana, gancho, rotulo in T.com_e_sem_gancho(tmp, "menos%d" % n, com_kit_velho(SO_PLANOS)):
            caso = comando + " no branch antigo, " + rotulo
            antes, servidor, antiga = T.foto(ana), no_servidor_de(mesa), lista(ana)
            ana.git("checkout", "-q", "antigo")
            rc, saida = rodar_la(ana)
            conferir(caso + ": a lista do que vai à parte não encolhe", lista(ana) == antiga,
                     saida + str(lista(ana)))
            if comando != "instalar --destino":  # a flag é escolha da pessoa, e vai ao arquivo
                conferir(caso + ": a escolha do kit.json antigo fica como está",
                         json.loads(ana.ler(KITJ))["git"] == json.loads(kit(SO_PLANOS))["git"], ana.ler(KITJ))
            if comando == "atualizar --aplicar":
                conferir(caso + ": a tela diz a escolha que vale", T.destinos.ROTULOS["aparte"] in saida, saida)
            if comando.startswith("instalar"):
                # a cópia do settings.json neste branch é igual ao salvo: editar uma é editar a outra
                posto = ana.ler(T.AJUSTES)
                conferir(caso + ": o que o instalador pôs no settings.json ali vai ao ambiente",
                         posto != antes[T.AJUSTES] and T.salvo(ana, T.AJUSTES) == posto.strip(), saida)
                antes, servidor = dict(antes, **{T.AJUSTES: posto}), dict(servidor, **{T.AJUSTES: posto.strip()})
            voltar(mesa, ana, gancho, caso, antes, servidor)


def caso_grupo_que_o_outro_pos(tmp):
    """O que chega no branch antigo é comparado com a lista que vale, e não com a do kit.json velho."""
    mesa = D.Mesa(tmp, "cresce", destinos=SEM_AGENTE)
    ana, beto = mesa.devs
    with open(os.path.join(ana.projeto, ".git/info/exclude"), "a", encoding="utf-8") as f:
        f.write("\n".join(T.destinos.linhas_exclude(T.TUDO, T.destinos.GRUPOS_PADRAO)) + "\n")
    ana.git("checkout", "-q", "-b", "antigo")
    ana.escrever(KITJ, kit(NO_PROJETO))
    ana.git("add", "-f", KITJ)
    ana.git("commit", "-qm", "o kit antigo")
    ana.git("checkout", "-qf", "main")
    rc, saida = ana.amb("receber")
    assert rc == 0, saida
    beto.escrever(KITJ, kit(T.TUDO))
    rc, saida = beto.amb("iniciar")
    assert rc == 0, saida
    beto.escrever("opencode.json", "{}\n")
    rc, saida, outra = T.salvar_e_enviar(beto)
    assert rc == 0, saida + outra
    ana.git("checkout", "-q", "antigo")
    head = ana.head()
    rc, saida = ana.amb("receber")
    conferir("o grupo que o outro pôs à parte: no branch antigo, o receber diz o que segura a chegada",
             rc == 1 and KITJ in saida and "ainda está no git do código" in saida and ana.head() == head,
             "%d %s" % (rc, saida))
    ana.git("checkout", "-qf", "main")
    rc, saida = ana.amb("receber")
    conferir("e na volta o grupo novo chega",
             rc == 0 and ana.ler("opencode.json") == "{}\n" and "opencode.json" in lista(ana), saida)


def caso_troca_de_destino(tmp):
    """Outro destino, escolhido no branch da pessoa, vale na hora."""
    mesa = T.bancada(tmp, "troca")
    ana = mesa.ana
    ana.sob("rm", "-rq", "--cached", ".claude")
    ana.sob("-c", "core.hooksPath=/dev/null", "commit", "-qm", "o agente sai do ambiente")
    ana.escrever(KITJ, kit(SEM_AGENTE))
    rc, saida = ana.amb("iniciar")
    conferir("o kit.json mudado à mão no branch da pessoa vale no iniciar",
             rc == 0 and ".claude" not in lista(ana) and "CLAUDE.md" in lista(ana), saida + str(lista(ana)))
    rc, saida = prumo(ana, "instalar.py", "--destino", "agente=aparte")
    conferir("e o escolhido pelo instalar também, para mais", ".claude" in lista(ana), saida + str(lista(ana)))
    rc, saida = prumo(ana, "instalar.py", "--destino", "agente=maquina")
    rc2, outra = ana.amb("salvar")
    conferir("e para menos, e o salvar seguinte o mantém", rc2 == 0 and ".claude" not in lista(ana),
             saida + outra + str(lista(ana)))

    mesa = T.bancada(tmp, "troca-no-codigo", tirar=False)
    ana = mesa.ana
    ana.escrever(KITJ, ana.ler(KITJ) + "\n")
    ana.git("commit", "-qm", "o kit muda no codigo", KITJ)
    rc, saida = prumo(ana, "instalar.py", "--runtimes", "claude", "--destino", "agente=maquina")
    conferir("com a cópia ainda no código, mudada lá depois do último comando, o instalar vale na hora",
             ".claude" not in lista(ana), saida + str(lista(ana)))


if __name__ == "__main__":
    sys.exit(D.provar("ambiente-kit-antigo", (caso_destinos_no_projeto, caso_menos_grupos,
                                              caso_grupo_que_o_outro_pos, caso_troca_de_destino)))
