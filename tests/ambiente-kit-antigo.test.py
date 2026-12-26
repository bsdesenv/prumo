#!/usr/bin/env python3
"""Entre o kit.json que o git do código põe na pasta e o salvo no ambiente, vale o mais novo: o de um branch antigo
não diz o que vai à parte, e o que a equipe devolveu ao projeto diz.

A bancada é a do ambiente-some-da-pasta. O branch antigo guarda o kit.json de antes de o ambiente ir à parte.
"""
import importlib.util
import itertools
import json
import os
import re
import shlex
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
    """A bancada em que o commit de antes de o ambiente ir à parte tem um kit.json de `destinos`."""
    return lambda tmp, nome: T.bancada(tmp, nome, kit_antigo=kit(destinos))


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


def do_kit_sem_comando_perigoso(saida):
    """O kit.json de fora manda voltar ao branch ou ao instalar; nenhum git rm nem --da-pasta o leva."""
    comandos = [x for x in saida.splitlines() if x.strip().startswith("git rm") or "salvar --da-pasta" in x]
    return (KITJ + ": " in saida and "volte ao seu branch" in saida and "--destino " in saida
            and not any(KITJ in x for x in comandos))


def diz_o_que_ficou(saida, do_kit=True):
    """`do_kit` falso no receber: ele só diz o que está no caminho do que chega."""
    return (PLANO + ": " + T.COPIA in saida and "salvar --da-pasta " in saida
            and (not do_kit or do_kit_sem_comando_perigoso(saida))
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
                 rc == 3 and diz_o_que_ficou(saida, do_kit=False) and ana.head() == head, saida)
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


DA_EQUIPE = json.dumps({"git": {"destinos": T.TUDO}, "da_equipe": "novo"}, indent=1) + "\n"


def beto_com_o_kit_no_codigo(mesa):
    """O Beto de uma equipe que nunca tirou o kit.json do código: ele sai do índice só para o clonar passar."""
    mesa.ana.git("push", "-q", "origin", "main")
    beto = D.Dev(mesa, "beto")
    T.ignorar(beto)
    beto.git("rm", "-q", "--cached", KITJ)
    os.remove(T.caminho(beto, KITJ))
    rc, saida = beto.amb("clonar", mesa.srv)
    assert rc == 0, saida
    beto.git("reset", "-q")
    return beto


def devolver_a_spec(ana):
    """A Ana devolve a spec ao projeto pelo instalar, commita e envia o código."""
    rc, saida = prumo(ana, "instalar.py", "--runtimes", "claude", "--destino", "spec=projeto")
    assert "spec/" not in lista(ana), saida
    ana.git("add", "-A", "spec")
    ana.git("commit", "-qm", "a spec volta ao projeto")
    ana.git("push", "-q", "origin", "main")


def trazer_a_spec(ana):
    """E a traz de volta ao ambiente, saindo do git do código."""
    rc, saida = prumo(ana, "instalar.py", "--runtimes", "claude", "--destino", "spec=aparte")
    assert "spec/" in lista(ana), saida
    ana.git("rm", "-rqf", "--cached", "spec")
    ana.git("commit", "-qm", "a spec sai de novo")
    ana.git("push", "-q", "origin", "main")


def montar_devolvida(tmp, tirada, nome="devolvida"):
    """A mesa, a Ana e o Beto, com a spec já devolvida ao projeto."""
    mesa = T.bancada(tmp, "%s%d" % (nome, tirada), tirar=tirada)
    ana = mesa.ana
    if tirada:  # o kit.json salvo é um que o código nunca teve
        ana.escrever(KITJ, DA_EQUIPE)
        rc, saida, outra = T.salvar_e_enviar(ana)
        assert rc == 0, saida + outra
        beto = T.beto_de(mesa)
    else:  # o código segue com o kit.json, e só com ele
        ana.git("rm", "-rq", "--cached", "docs/plans", ".claude", T.REGRAS, T.PRODUTO, T.GANCHO)
        ana.git("commit", "-qm", "o ambiente sai do codigo, menos o kit")
        beto = beto_com_o_kit_no_codigo(mesa)
    beto.git("branch", "antes")
    devolver_a_spec(ana)
    return mesa, ana, beto


def caso_devolvida(tmp):
    for tirada in (True, False):
        caso = "spec devolvida, " + ("cópia tirada" if tirada else "kit.json nunca tirado do código")
        mesa, ana, beto = montar_devolvida(tmp, tirada)
        rc, saida, outra = T.salvar_e_enviar(ana)
        conferir(caso + ": a Ana salva e envia sem aviso do que saiu do ambiente",
                 rc == 0 and "Ficou de fora" not in outra and "depois do último salvar" not in outra, saida + outra)
        produto = T.do_servidor(mesa, T.PRODUTO)
        beto.git("pull", "-q")
        rc, saida = beto.amb("salvar", "--da-pasta", KITJ)
        conferir(caso + ": o --da-pasta do kit.json que tira a spec recusa com a frase do instalar",
                 rc == 1 and "--destino spec=projeto" in saida and "git rm" not in saida, saida)

        beto.escrever(T.PRODUTO, "produto do beto, no código\n")
        beto.git("commit", "-qm", "produto", T.PRODUTO)
        beto.escrever(PLANO, TEXTO + "do beto\n")
        saidas = [beto.amb(comando) for comando in ("salvar", "enviar", "receber")]
        tela = "".join(s for _, s in saidas)
        conferir(caso + ": o Beto puxa e trabalha como sempre, e a lista dele já não tem a spec",
                 all(rc == 0 for rc, _ in saidas) and "spec/" not in lista(beto), tela + str(lista(beto)))
        conferir(caso + ": o plano vai ao servidor do ambiente, e a spec não",
                 T.do_servidor(mesa, PLANO) == (TEXTO + "do beto").strip()
                 and T.do_servidor(mesa, T.PRODUTO) == produto, tela)
        beto.git("push", "-q", "origin", "main")

        ana.git("pull", "-q")
        saidas = [ana.amb("receber")]
        ana.escrever(OUTRO, "plano da ana\n")
        saidas += [ana.amb(comando) for comando in ("salvar", "enviar")]
        tela = "".join(s for _, s in saidas)
        conferir(caso + ": e a Ana recebe e envia",
                 all(rc == 0 for rc, _ in saidas) and ana.ler(PLANO) == TEXTO + "do beto\n"
                 and T.do_servidor(mesa, OUTRO) == "plano da ana" and "spec/" not in lista(ana), tela)

        servidor = mesa.topo()
        beto.git("checkout", "-q", "antes")
        ida = [beto.amb(comando) for comando in ("salvar", "enviar")]
        beto.git("checkout", "-q", "main")
        volta = [beto.amb(comando) for comando in ("receber", "salvar", "enviar")]
        tela = "".join(s for _, s in ida + volta)
        conferir(caso + ": no branch de antes da devolução e de volta, nada muda no servidor, e a spec segue fora",
                 all(rc in (0, 3) for rc, _ in ida) and all(rc == 0 for rc, _ in volta)
                 and T.do_servidor(mesa, T.PRODUTO) == produto and "spec/" not in lista(beto)
                 and beto.ler(T.PRODUTO) == "produto do beto, no código\n", tela + str(lista(beto)))

        rc, saida = prumo(ana, "instalar.py", "--runtimes", "claude", "--destino", "spec=aparte")
        rc2, mais, outra = T.salvar_e_enviar(ana)
        conferir(caso + ": a Ana traz a spec de volta, com o que o Beto deixou no código",
                 rc2 == 0 and "spec/" in lista(ana)
                 and T.do_servidor(mesa, T.PRODUTO) == "produto do beto, no código", saida + mais + outra)


def caso_escolha_com_o_velho(tmp):
    """O kit.json velho está na pasta quando a pessoa escolhe um destino: o ambiente fica com o que só o novo tinha."""
    for como in ("stash", "antigo"):
        mesa = T.bancada(tmp, "escolha-" + como, tirar=como == "antigo")
        ana = mesa.ana
        ana.escrever(KITJ, DA_EQUIPE)
        rc, saida, outra = T.salvar_e_enviar(ana)
        assert rc == 0, saida + outra
        ana.git("stash") if como == "stash" else ana.git("checkout", "-q", "antigo")
        assert "da_equipe" not in ana.ler(KITJ), "a pasta não ficou com o kit.json velho"
        rc, saida = prumo(ana, "instalar.py", "--runtimes", "claude", "--destino", "agente=maquina")
        rc2, mais, outra = T.salvar_e_enviar(ana)
        no_servidor = json.loads(T.do_servidor(mesa, KITJ))
        conferir("escolher um destino com o kit.json velho na pasta (%s): o servidor fica com o novo e a escolha" % como,
                 rc2 == 0 and no_servidor.get("da_equipe") == "novo"
                 and no_servidor["git"]["destinos"]["agente"] == "maquina", saida + mais + outra)


NOVA = "spec/nova.md"


def passos_da_tela(saida):
    """Os comandos que a recusa dá, como estão na tela: as linhas recuadas depois de "nesta ordem"."""
    if "nesta ordem:\n" not in saida:
        return []
    linhas = saida.split("nesta ordem:\n", 1)[1].splitlines()
    return [shlex.split(x) for x in itertools.takewhile(lambda x: x.startswith("  "), linhas)]


def com_envio_por_receber(tmp, nome, arquivo, texto, depois=None):
    """O Caio envia spec ao ambiente, a Ana devolve a spec sem receber, e a Ana e o Beto salvam um plano cada, o Beto
    com o código puxado. `depois` é o (arquivo, texto) da spec que o projeto muda depois da devolução. As peças do kit
    já estão no ambiente, como num projeto instalado."""
    mesa = T.bancada(tmp, nome)
    prumo(mesa.ana, "atualizar.py")
    rc, saida, outra = T.salvar_e_enviar(mesa.ana)
    assert rc == 0, saida + outra
    ana, beto, caio = mesa.ana, T.beto_de(mesa), D.Dev(mesa, "caio")
    T.ignorar(caio)
    rc, saida = caio.amb("clonar", mesa.srv)
    assert rc == 0, saida
    caio.escrever(arquivo, texto)
    rc, saida, outra = T.salvar_e_enviar(caio)
    assert rc == 0, saida + outra
    devolver_a_spec(ana)
    if depois:
        ana.escrever(*depois)
        ana.git("add", depois[0])
        ana.git("commit", "-qm", "a spec muda no projeto")
        ana.git("push", "-q", "origin", "main")
    beto.git("pull", "-q")
    for dev, plano, linha in ((ana, OUTRO, "plano da ana\n"), (beto, PLANO, TEXTO + "do beto\n")):
        dev.escrever(plano, linha)
        rc, saida = dev.amb("salvar")
        assert rc == 0, saida
    return mesa, ana, beto, caio


def caso_chega_do_grupo_que_saiu(tmp):
    """A spec devolvida com um envio dela por receber: a recusa dá a saída, e ela funciona."""
    nova, mudada = (NOVA, "nova do caio\n"), (T.PRODUTO, "produto do caio\n")
    for n, (como, (arquivo, texto), depois) in enumerate((
            ("nova", nova, None), ("mudada", mudada, None),
            ("nova, e o projeto cria outro depois", nova, ("spec/depois.md", "do projeto\n")),
            ("nova, e o projeto muda um depois", nova, (T.PRODUTO, "produto do projeto\n")))):
        mesa, ana, beto, _ = com_envio_por_receber(tmp, "saiu%d" % n, arquivo, texto, depois)
        for quem, dev in (("a Ana", ana), ("o Beto", beto)):
            caso = "spec %s: %s" % (como, quem)
            antes = dev.ler(arquivo)
            (rc, saida), (rc2, outra) = dev.amb("receber"), dev.amb("enviar")
            passos = passos_da_tela(saida)
            conferir(caso + ": o receber e o enviar saem 1 com os quatro comandos, sem escrever na pasta",
                     rc == rc2 == 1 and len(passos) == 4 and passos_da_tela(outra) == passos and arquivo in saida
                     and "o grupo spec é do projeto" in saida and "resolva antes de seguir" in saida
                     and "commit de spec/" in saida and dev.ler(arquivo) == antes, saida + outra)
            feitos = [rodar(passo, dev.projeto, dev.env) for passo in passos] + [dev.amb("enviar")]
            tela = "".join(s for _, s in feitos)
            conferir(caso + ": os quatro, como a tela os dá, e o enviar seguinte saem 0",
                     len(feitos) == 5 and all(rc == 0 for rc, _ in feitos), tela)
            conferir(caso + ": o que chegou está na pasta, e a spec é do projeto",
                     dev.ler(arquivo) == texto and (not depois or dev.ler(depois[0]) == depois[1])
                     and "spec/" not in lista(dev), tela + repr(dev.ler(arquivo)))
        rc, saida = ana.amb("receber")
        conferir("spec %s: os planos dos dois estão no servidor, e a Ana recebe depois do Beto sem pedir nada" % como,
                 rc == 0 and "nesta ordem" not in saida and "recusado" not in saida
                 and T.do_servidor(mesa, PLANO) == (TEXTO + "do beto").strip()
                 and T.do_servidor(mesa, OUTRO) == "plano da ana", saida)

    mesa, ana, _, caio = com_envio_por_receber(tmp, "saiu-fora", NOVA, "nova do caio\n")
    caio.sob("add", "-f", "app.py")
    caio.sob("commit", "-qm", "fora de todo grupo", "--no-verify")
    caio.sob("push", "-q", "--no-verify", "ambiente", "HEAD:main")
    rc, saida = ana.amb("receber")
    conferir("com um arquivo de fora de todo grupo no meio, fica a recusa de sempre, sem os comandos",
             rc == 1 and "o ambiente não pode ter" in saida and "app.py" in saida and not passos_da_tela(saida)
             and ana.ler(NOVA) is None, saida)


def caso_spec_de_volta_sem_gancho(tmp):
    """A equipe devolve a spec e a traz de volta: o pull tira o kit.json do Beto, e a lista se completa pelo salvo."""
    for primeiro in ("receber", "salvar"):
        mesa, ana, beto = montar_devolvida(tmp, True, "volta-%s-" % primeiro)
        beto.git("pull", "-q")
        rc, saida = beto.amb("receber")
        assert rc == 0, saida
        trazer_a_spec(ana)
        ana.escrever(T.PRODUTO, "produto da ana\n")
        rc, saida, outra = T.salvar_e_enviar(ana)
        assert rc == 0, saida + outra
        beto.git("pull", "-q")
        assert beto.ler(KITJ) is None, "o pull não tirou o kit.json"
        rc, saida = beto.amb(primeiro)
        rc2, mais = beto.amb("receber")
        conferir("spec de volta ao ambiente, o %s primeiro: o Beto recebe a da Ana" % primeiro,
                 rc == rc2 == 0 and "spec/" in lista(beto) and beto.ler(T.PRODUTO) == "produto da ana\n", saida + mais)
        beto.escrever(T.PRODUTO, "produto do beto\n")
        rc, saida, outra = T.salvar_e_enviar(beto)
        conferir("spec de volta ao ambiente, o %s primeiro: a edição dele na spec vai ao servidor" % primeiro,
                 rc == 0 and T.do_servidor(mesa, T.PRODUTO) == "produto do beto", saida + outra)


def caso_branch_sem_o_kit(tmp):
    """Num branch de antes de o ambiente existir, sem o kit.json na história, a lista não muda."""
    _, ana, _ = montar_devolvida(tmp, True, "antes-de-tudo")
    vazia = ana.git("hash-object", "-t", "tree", "--stdin")
    ana.git("checkout", "-q", "-B", "virgem", ana.git("commit-tree", vazia, "-m", "antes de tudo"))
    assert ana.ler(KITJ) is None, "o kit.json ficou"
    rc, saida = ana.amb("salvar")
    ficou = "spec/" not in lista(ana) and ana.ler(T.PRODUTO) is None
    ana.git("checkout", "-q", "main")
    conferir("branch de antes do ambiente: a lista não muda, a spec não é escrita e a volta ao branch passa",
             rc == 0 and ficou and ana.git("branch", "--show-current") == "main" and ana.ler(T.PRODUTO) is not None,
             saida)


def caso_kit_recusado_com_saida(tmp):
    """Devolvida e trazida de volta, o kit.json recusado tem saída na tela: o --da-pasta."""
    mesa, ana, _ = montar_devolvida(tmp, True, "recusado")
    trazer_a_spec(ana)
    rc, saida = ana.amb("salvar")
    dado = re.search(r"rode `([^`]*salvar --da-pasta %s)`" % re.escape(KITJ), saida)
    dados = json.loads(ana.ler(KITJ))
    ana.escrever(KITJ, json.dumps(dict(dados, da_equipe="outro"), indent=1) + "\n")
    feito = rodar(shlex.split(dado[1]), ana.projeto, ana.env) if dado else (None, "")
    (rc, mais), (rc2, depois) = ana.amb("enviar"), ana.amb("salvar")
    conferir("o kit.json recusado: o --da-pasta da tela sai 0, o campo novo chega ao servidor e nada mais reclama",
             feito[0] == rc == rc2 == 0 and json.loads(T.do_servidor(mesa, KITJ)).get("da_equipe") == "outro"
             and KITJ not in depois, saida + feito[1] + mais + depois)


def caso_anotacao_ilegivel(tmp):
    """A anotação torta e o prumo/saiu trocado por pasta contam como sem anotação."""
    mesa = T.bancada(tmp, "torta")
    ana = mesa.ana
    with open(os.path.join(ana.gitdir(), "prumo", "no-codigo"), "wb") as f:
        f.write(b"torta\0a\tb\0")
    os.mkdir(os.path.join(ana.gitdir(), "prumo", "saiu"))
    ana.escrever(PLANO, TEXTO + "da ana\n")
    rc, saida, outra = T.salvar_e_enviar(ana)
    conferir("anotação ilegível: o salvar e o enviar seguem, sem traceback",
             rc == 0 and "Traceback" not in saida + outra and T.do_servidor(mesa, PLANO) == (TEXTO + "da ana").strip(),
             saida + outra)


if __name__ == "__main__":
    sys.exit(D.provar("ambiente-kit-antigo", (caso_destinos_no_projeto, caso_menos_grupos,
                                              caso_grupo_que_o_outro_pos, caso_troca_de_destino, caso_devolvida,
                                              caso_escolha_com_o_velho, caso_chega_do_grupo_que_saiu,
                                              caso_spec_de_volta_sem_gancho, caso_branch_sem_o_kit,
                                              caso_kit_recusado_com_saida, caso_anotacao_ilegivel)))
