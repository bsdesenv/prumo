#!/usr/bin/env python3
"""O segredo que já saiu do arquivo não trava o envio: os commits não enviados viram um só, sem ele.

A mesa é a de ambiente-dois-devs.test.py.
"""
import importlib.util
import os
import sys

_spec = importlib.util.spec_from_file_location(
    "dois_devs", os.path.join(os.path.dirname(os.path.realpath(__file__)), "ambiente-dois-devs.test.py"))
D = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(D)
KIT, PRODUTO, ESTADO, PLANO, TEXTO, AWS = D.KIT, D.PRODUTO, D.ESTADO, D.PLANO, D.TEXTO, D.AWS
Mesa, conferir, rodar = D.Mesa, D.conferir, D.rodar

FRASE = ("Um commit que ainda não tinha saído trazia um segredo que você já tirou do arquivo. Refiz os commits não "
         "enviados num só, sem ele.")
TERMO = "ZEBRA-SA"


def salvo(dev, rel, texto):
    dev.escrever(rel, texto)
    rc, saida = dev.amb("salvar")
    assert rc == 0, saida
    return dev.head()


def no_servidor(mesa):
    """Tudo o que o servidor já recebeu, com o histórico."""
    return mesa.no_servidor("log", "--all", "-p", "--format=%B")


def termos(dev):
    with open(os.path.join(dev.gitdir(), "prumo", "termos"), "w", encoding="utf-8") as f:
        f.write(TERMO + "\n")


def limpo(dev):
    return dev.sob("status", "--porcelain", "-uno") == ""


def com_terminal(dev, respostas, preparo=""):
    """O enviar --aceitar, com o terminal de mentira e as respostas em ordem."""
    codigo = ("import builtins, sys; sys.path.insert(0, %r); import ambiente\n"
              "from instalador.ambiente import troca\n"
              "r = iter(%r)\n"
              "sys.stdin.isatty = lambda: True; builtins.input = lambda p='': (print(p), next(r))[1]\n"
              "%s\n"
              "sys.exit(ambiente.main(['enviar', '--aceitar']))\n") % (KIT, list(respostas), preparo)
    return rodar([sys.executable, "-c", codigo], dev.projeto, dev.env)


def caso_tirado_do_arquivo(tmp):
    for nome, rel, ruim in (("segredo", ESTADO, "chave " + AWS), ("termo", PLANO, "cliente " + TERMO)):
        mesa = Mesa(tmp, nome, ("ana",))
        ana = mesa.devs[0]
        termos(ana)
        antes = mesa.topo()
        salvo(ana, PRODUTO, "trabalho bom\n")
        com_ele = salvo(ana, rel, ruim + "\n")
        rc, saida = ana.amb("enviar")
        conferir("%s no arquivo: recusa, e a frase diz o que resolve" % nome,
                 rc == 1 and mesa.topo() == antes and ana.head() == com_ele
                 and all(p in saida for p in ("tire do arquivo", " salvar`", " enviar`", "Só se for alarme falso"))
                 and FRASE not in saida, saida)
        salvo(ana, rel, "limpo\n")
        conteudo = ana.conteudo()
        rc, saida = ana.amb("enviar")
        conferir("%s tirado e salvo: o enviar refaz num commit só e manda" % nome,
                 rc == 0 and FRASE in saida and mesa.topo() == ana.head()
                 and mesa.no_servidor("log", "-1", "--format=%P") == antes, saida)
        conferir("%s: não chega ao servidor, em nenhum commit" % nome,
                 AWS not in no_servidor(mesa) and TERMO not in no_servidor(mesa), no_servidor(mesa)[-400:])
        conferir("%s: o conteúdo de agora não muda, e o commit leva a ponte e o nome de quem salvou" % nome,
                 ana.conteudo() == conteudo and limpo(ana)
                 and mesa.no_servidor("log", "-1", "--format=%an") == "ana"
                 and "ambiente: salvar" in mesa.no_servidor("log", "-1", "--format=%B")
                 and "Codigo-HEAD: " in mesa.no_servidor("log", "-1", "--format=%B"), saida)


def caso_sem_nada_tirado(tmp):
    """Sem achado, ou com o achado ainda no arquivo, os commits ficam como estão."""
    mesa = Mesa(tmp, "inteiros", ("ana",))
    ana = mesa.devs[0]
    antes = mesa.topo()
    um = salvo(ana, PRODUTO, "um\n")
    dois = salvo(ana, PRODUTO, "dois\n")
    rc, saida = ana.amb("enviar")
    conferir("sem achado, os commits saem como foram salvos",
             rc == 0 and mesa.no_servidor("log", "--format=%H", antes + "..main").split() == [dois, um], saida)
    salvo(ana, ESTADO, "chave " + AWS + "\n")
    fica = salvo(ana, PRODUTO, "tres\n")
    rc, saida = ana.amb("enviar")
    conferir("segredo ainda no arquivo: nada é refeito", rc == 1 and ana.head() == fica and FRASE not in saida, saida)


def caso_barrado_pelo_nome(tmp):
    mesa = Mesa(tmp, "nome", ("ana",))
    ana = mesa.devs[0]
    antes = mesa.topo()
    ana.escrever("fora.txt", "não é do ambiente\n")

    def cru(*args):
        ana.sob("-c", "core.hooksPath=" + os.devnull, *args)

    cru("add", "-f", "fora.txt")
    cru("commit", "-qm", "por engano")
    rc, saida = ana.amb("enviar")
    conferir("arquivo barrado pelo nome, ainda no ambiente: recusa", rc == 1 and "fora.txt" in saida
             and mesa.topo() == antes and FRASE not in saida, saida)
    cru("rm", "-q", "--cached", "fora.txt")
    cru("commit", "-qm", "tirei")
    rc, saida = ana.amb("enviar")
    conferir("tirado, o enviar refaz sem ele",
             rc == 0 and FRASE in saida and mesa.topo() == ana.head()
             and "fora.txt" not in mesa.no_servidor("log", "--all", "--name-only", "--format=")
             and ana.ler("fora.txt") == "não é do ambiente\n", saida)


def caso_com_juncao_no_meio(tmp):
    mesa = Mesa(tmp, "juncao")
    ana, beto = mesa.devs
    beto.manda(PRODUTO, TEXTO.replace("primeiro", "do beto"))
    salvo(ana, ESTADO, "chave " + AWS + "\n")
    ana.escrever(PRODUTO, TEXTO.replace("primeiro", "da ana"))
    ana.amb("salvar")
    ana.amb("receber")
    ana.escrever(PRODUTO, "os dois\n")
    rc, saida = ana.amb("salvar")
    conferir("há uma junção concluída entre os commits não enviados",
             rc == 0 and len(ana.sob("log", "-1", "--format=%P").split()) == 2, saida)
    salvo(ana, ESTADO, "limpo\n")
    dele = mesa.topo()
    rc, saida = ana.amb("enviar")
    conferir("com junção no meio: refaz sobre o que o servidor tem, num commit de um pai só",
             rc == 0 and FRASE in saida and mesa.no_servidor("log", "-1", "--format=%P") == dele
             and mesa.topo() == ana.head() and ana.ler(PRODUTO) == "os dois\n" and AWS not in no_servidor(mesa), saida)
    rc, saida = beto.amb("receber")
    conferir("e o outro dev recebe", rc == 0 and beto.ler(PRODUTO) == "os dois\n", saida)

    # a junção feita pelo próprio enviar
    beto.manda(PLANO, "plano do beto\n")
    salvo(ana, ESTADO, "chave " + AWS + "\n")
    salvo(ana, ESTADO, "limpo de novo\n")
    dele = mesa.topo()
    rc, saida = ana.amb("enviar")
    conferir("o enviar que junta também refaz",
             rc == 0 and "Juntei" in saida and FRASE in saida and mesa.no_servidor("log", "-1", "--format=%P") == dele
             and ana.ler(PLANO) == "plano do beto\n" and AWS not in no_servidor(mesa), saida)


def caso_primeiro_envio(tmp):
    mesa = Mesa(tmp, "primeiro", ("ana",))
    ana = mesa.devs[0]
    vazio = os.path.join(mesa.raiz, "vazio.git")
    ana.git("init", "-q", "--bare", vazio)
    ana.sob("remote", "set-url", "ambiente", vazio)
    mesa.srv = vazio
    salvo(ana, ESTADO, "chave " + AWS + "\n")
    salvo(ana, ESTADO, "limpo\n")
    rc, saida = ana.amb("enviar")
    conferir("no primeiro envio, o histórico todo vira um commit, sem pai",
             rc == 0 and FRASE in saida and mesa.no_servidor("rev-list", "--count", "main") == "1"
             and mesa.topo() == ana.head() and AWS not in no_servidor(mesa), saida)


def aceito(dev, rel):
    """Aceita, como o --aceitar, o achado que o enviar mostra para o arquivo."""
    rc, saida = com_terminal(dev, ("s", "alarme falso"),
                             "troca._g = (lambda g: lambda gd, pr, *a: g(gd, pr, *a) if a[0] != 'push' else "
                             "__import__('subprocess').CompletedProcess(a, 1, 'fora', ''))(troca._g)")
    assert rc == 4 and rel in saida, saida


def caso_ja_aceito(tmp):
    mesa = Mesa(tmp, "aceito", ("ana",))
    ana = mesa.devs[0]
    salvo(ana, PLANO, "exemplo de chave " + AWS + "\n")
    aceito(ana, PLANO)  # aceito e não enviado: o servidor não respondeu
    token = "ghp_" + "a1B2" * 9
    salvo(ana, ESTADO, "senha: " + token + "\n")
    salvo(ana, ESTADO, "limpo\n")
    rc, saida = ana.amb("enviar")
    conferir("o que já tinha sido aceito não é perguntado de novo, e o que saiu do arquivo não vai",
             rc == 0 and FRASE in saida and "recusado" not in saida and token not in no_servidor(mesa)
             and AWS in no_servidor(mesa) and mesa.topo() == ana.head(), saida)


def caso_aceitar_com_um_que_saiu(tmp):
    mesa = Mesa(tmp, "misto", ("ana",))
    ana = mesa.devs[0]
    antes = mesa.topo()
    token = "ghp_" + "a1B2" * 9
    salvo(ana, ESTADO, "senha: " + token + "\n")
    salvo(ana, ESTADO, "limpo\n")
    ficou = salvo(ana, PLANO, "exemplo de chave " + AWS + "\n")
    rc, saida = ana.amb("enviar")
    conferir("um saiu e outro continua no arquivo: sem --aceitar, recusa e nada é refeito",
             rc == 1 and ana.head() == ficou and mesa.topo() == antes and FRASE not in saida
             and "Aceitar estes achados?" not in saida and "recusado: " in saida and PLANO in saida, saida)
    rc, saida = com_terminal(ana, ("n",))
    conferir("com --aceitar e o aceite recusado, nada é refeito nem enviado",
             rc == 1 and ana.head() == ficou and mesa.topo() == antes, saida)
    rc, saida = com_terminal(ana, ("s", "alarme falso"))
    pedido = saida.split("Aceitar estes achados?")[0]
    conferir("o --aceitar pergunta só pelo que ainda está no arquivo, e o que saiu não vai junto",
             rc == 0 and PLANO in pedido and ESTADO not in pedido and token not in no_servidor(mesa)
             and AWS in no_servidor(mesa) and mesa.topo() == ana.head(), saida)


def caso_interrompido(tmp):
    """Morto antes ou depois de o ramo andar, o projeto fica inteiro e o enviar seguinte manda sem o segredo."""
    for onde in ("_gravar_aceite", "_aviso"):
        mesa = Mesa(tmp, "morto" + onde, ("ana",))
        ana = mesa.devs[0]
        salvo(ana, ESTADO, "chave " + AWS + "\n")
        com_ele = salvo(ana, ESTADO, "limpo\n")
        conteudo, antes = ana.conteudo(), mesa.topo()
        codigo = ("import os, sys; sys.path.insert(0, %r); import ambiente\n"
                  "from instalador.ambiente import troca\n"
                  "troca.%s = lambda *a, **k: os._exit(9)\n"
                  "ambiente.main(['enviar'])\n") % (KIT, onde)
        rc, saida = rodar([sys.executable, "-c", codigo], ana.projeto, ana.env)
        conferir("morto em %s: nada saiu, e o ambiente está inteiro" % onde,
                 rc == 9 and mesa.topo() == antes and ana.conteudo() == conteudo and limpo(ana)
                 and (ana.head() == com_ele) == (onde == "_gravar_aceite"), saida)
        rc, saida = ana.amb("enviar")
        conferir("morto em %s: o enviar seguinte manda, sem o segredo" % onde,
                 rc == 0 and mesa.topo() == ana.head() and AWS not in no_servidor(mesa), saida)


if __name__ == "__main__":
    sys.exit(D.provar("ambiente-segredo-que-saiu", (
        caso_tirado_do_arquivo, caso_sem_nada_tirado, caso_barrado_pelo_nome, caso_com_juncao_no_meio,
        caso_primeiro_envio, caso_ja_aceito, caso_aceitar_com_um_que_saiu, caso_interrompido)))
