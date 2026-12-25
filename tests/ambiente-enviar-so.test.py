#!/usr/bin/env python3
"""O `ambiente enviar --so`, sozinho: leva só os caminhos pedidos, como estão na pasta do --de, e, quando não envia, não
muda nada no projeto.

A mesa (o servidor e os devs) é a de ambiente-dois-devs.test.py, montada uma vez; cada caso parte de uma cópia dela.
"""
import os
import shutil
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)), "frentes-aparte"))
import apoio as A  # noqa: E402

D = A.D
PRODUTO, ESTADO, PLANO, conferir = D.PRODUTO, D.ESTADO, D.PLANO, D.conferir
NOVO = "docs/plans/151226-novo.md"
PASTA = "docs/plans/151226-x"
ASSUNTO = "docs(plans): prova do --so"


def escrever_mensagem(mesa, corpo=""):
    A.gravar(mesa.raiz, "mensagem", ASSUNTO + "\n" + corpo)
    return os.path.join(mesa.raiz, "mensagem")


def fora(mesa):
    return os.path.join(mesa.raiz, "fora")


def montar_de(mesa):
    """A pasta do --de: o que o main do servidor tem, tirado fora do projeto."""
    pasta = fora(mesa)
    shutil.rmtree(pasta, ignore_errors=True)
    os.makedirs(pasta)
    env = dict(mesa.devs[0].env, GIT_INDEX_FILE=os.path.join(mesa.raiz, "indice-de-fora"))
    for passo in (("read-tree", "main"), ("checkout-index", "-a", "-f")):
        rc, saida = D.rodar(["git", "--git-dir", mesa.srv, "--work-tree", pasta, *passo], pasta, env)
        assert rc == 0, saida
    A.gravar(mesa.raiz, "base", mesa.topo())


def base(mesa):
    """O commit de que a pasta do --de foi tirada."""
    return A.ler(os.path.join(mesa.raiz, "base"))


def mandados(mesa, *caminhos):
    return (*caminhos, "--de", fora(mesa), "--base", base(mesa), "--mensagem", escrever_mensagem(mesa))


def por_fora(mesa, rel, texto):
    A.gravar(fora(mesa), rel, texto)


def enviar_so(mesa, *caminhos):
    return mesa.devs[0].amb("enviar", "--so", *mandados(mesa, *caminhos))


def foto(mesa):
    """O que um envio que não saiu não pode mudar: os ramos, o índice, o disco e o servidor."""
    ana = mesa.devs[0]
    return (ana.sob("for-each-ref", "--format=%(refname) %(objectname)", "refs/heads"),
            ana.sob("diff", "--cached", "--name-only"), ana.sob("status", "--porcelain", "--untracked-files=all"),
            [ana.ler(c) for c in (PRODUTO, ESTADO, PLANO)], mesa.topo())


def nada_ficou(mesa, nome, codigo, trecho, *args):
    """O enviar --so com `args` sai com `codigo` dizendo `trecho`, e nada fica."""
    antes = foto(mesa)
    rc, saida = mesa.devs[0].amb("enviar", "--so", *args)
    conferir("%s: sai %d e diz '%s'" % (nome, codigo, trecho), rc == codigo and trecho in saida, saida)
    conferir(nome + ": nada fica salvo, no índice nem no servidor",
             foto(mesa) == antes and ASSUNTO not in mesa.devs[0].sob("log", "--all", "--format=%s"), str(foto(mesa)))


def recusa(mesa, nome, codigo, trecho, *caminhos):
    nada_ficou(mesa, nome, codigo, trecho, *mandados(mesa, *caminhos))


def mudados(mesa):
    return mesa.no_servidor("show", "--name-only", "--no-renames", "--format=", "main").split()


def caso_so_os_caminhos(mesa):
    ana = mesa.devs[0]
    ana.git("config", "user.name", "Ana do Código")
    ana.git("config", "user.email", "ana@codigo.test")
    velho, novo = PASTA + "/velho.md", PASTA + "/novo.md"
    ana.manda(velho, "da pasta\n")
    montar_de(mesa)
    os.remove(os.path.join(fora(mesa), velho))
    por_fora(mesa, novo, "plano novo\n")
    por_fora(mesa, PRODUTO, "da ana\n")
    por_fora(mesa, ESTADO, "não foi pedido\n")
    ana.escrever(ESTADO, "fica no disco\n")
    corpo = "\ncorpo da mensagem\n\nPlano: 151226-x\nCodigo-HEAD: velho\n"
    rc, saida = ana.amb("enviar", "--so", PRODUTO, PASTA, "--de", fora(mesa), "--base", base(mesa), "--mensagem",
                        escrever_mensagem(mesa, corpo))
    conferir("leva só os caminhos dados, com o novo e o apagado da pasta pedida",
             rc == 0 and mudados(mesa) == sorted([PRODUTO, novo, velho]), saida + str(mudados(mesa)))
    conferir("a outra mudança fica no disco, por salvar",
             ana.ler(ESTADO) == "fica no disco\n" and ana.sob("status", "--porcelain") == "M " + ESTADO
             and ana.sob("diff", "--cached", "--name-only") == "", ana.sob("status", "--porcelain"))
    conferir("o ramo daqui anda junto com o do servidor, e o que foi chega ao projeto",
             ana.head() == mesa.topo() and ana.ler(PRODUTO) == "da ana\n" and ana.ler(novo) == "plano novo\n"
             and ana.ler(velho) is None, saida)
    texto = mesa.no_servidor("log", "-1", "--format=%B", "main")
    conferir("a mensagem é a do arquivo", texto.startswith(ASSUNTO + "\n\ncorpo da mensagem\n\n")
             and "Plano: 151226-x" in texto, texto)
    linhas = texto.splitlines()
    conferir("com os três rodapés da ponte, uma vez cada, e o do arquivo trocado pelo de agora",
             all(sum(x.startswith(k + ":") for x in linhas) == 1
                 for k in ("Codigo-HEAD", "Codigo-Origem", "Codigo-Integracao"))
             and "Codigo-HEAD: " + ana.git("rev-parse", "HEAD") in linhas, texto)
    autor = mesa.no_servidor("log", "-1", "--format=%an <%ae>|%cn <%ce>", "main")
    conferir("o autor é o do git do código", autor == "Ana do Código <ana@codigo.test>|Ana do Código <ana@codigo.test>",
             autor)


def caso_salvo_fica_aqui(mesa):
    """O que foi salvo aqui e não enviado não pega carona."""
    ana = mesa.devs[0]
    antes = mesa.topo()
    ana.escrever(ESTADO, "salvo e não enviado\n")
    ana.amb("salvar")
    salvo = ana.head()
    montar_de(mesa)
    por_fora(mesa, PRODUTO, "da ana\n")
    rc, saida = enviar_so(mesa, PRODUTO)
    conferir("o salvo e não enviado não vai junto: um commit só, com o caminho pedido",
             rc == 0 and mesa.no_servidor("rev-list", antes + "..main").split() == [mesa.topo()]
             and mudados(mesa) == [PRODUTO], saida + str(mudados(mesa)))
    conferir("continua aqui, e a pasta fica com os dois depois da junção",
             ana.ler(ESTADO) == "salvo e não enviado\n" and ana.ler(PRODUTO) == "da ana\n"
             and ana.sob("log", "-1", "--format=%P").split() == [salvo, mesa.topo()]
             and ana.sob("status", "--porcelain") == "", saida)
    montar_de(mesa)
    antes = foto(mesa)
    rc, saida = enviar_so(mesa, PRODUTO)
    conferir("sem mudança no caminho: sai 0, e o salvo não vai",
             rc == 0 and "nada a enviar" in saida and foto(mesa) == antes, saida)


def caso_pasta_da_lista(mesa):
    """A lista do ambiente diz a pasta com a barra no fim; sem a barra, é a mesma pasta."""
    montar_de(mesa)
    por_fora(mesa, PLANO, "da ana\n")
    rc, saida = enviar_so(mesa, "docs/plans")
    conferir("a pasta da lista vale sem a barra no fim", rc == 0 and mudados(mesa) == [PLANO], saida)


def caso_sem_mudanca(mesa):
    montar_de(mesa)
    antes = foto(mesa)
    rc, saida = enviar_so(mesa, PRODUTO)
    conferir("sem mudança: sai 0 e não muda nada", rc == 0 and "nada a enviar" in saida and foto(mesa) == antes, saida)


def caso_servidor_andou(mesa):
    ana, beto = mesa.devs
    montar_de(mesa)
    beto.manda(ESTADO, "do beto\n")
    recusa(mesa, "o servidor andou, sem mudança no caminho", 3, "o servidor andou", PRODUTO)
    por_fora(mesa, PRODUTO, "da ana\n")
    recusa(mesa, "o servidor andou", 3, "o servidor andou", PRODUTO)
    ana.amb("receber")
    recusa(mesa, "depois do receber, a cópia de antes", 3, "o servidor andou", PRODUTO)
    montar_de(mesa)
    por_fora(mesa, PRODUTO, "da ana\n")
    rc, saida = enviar_so(mesa, PRODUTO)
    conferir("com a cópia refeita, o envio sai", rc == 0 and mesa.topo() == ana.head(), saida)


def caso_anda_entre_a_busca_e_o_push(mesa):
    ana = mesa.devs[0]
    montar_de(mesa)
    por_fora(mesa, PRODUTO, "da ana\n")
    args = ["enviar", "--so", *mandados(mesa, PRODUTO)]
    corrida = D.CORRIDA.replace('ambiente.main(["enviar"])', "ambiente.main(%r)" % args)
    assert corrida != D.CORRIDA
    empurra = ("export GIT_DIR=%s && git update-ref refs/heads/main $(git -c user.name=x -c user.email=x@x "
               "commit-tree -p main -m anda 'main^{tree}')") % mesa.srv
    antes = foto(mesa)
    rc, saida = D.rodar([sys.executable, "-c", corrida.format(kit=A.KIT, vezes=1, empurra=empurra)], ana.projeto, ana.env)
    conferir("o servidor anda entre a busca e o push: sai 3", rc == 3 and "o servidor andou" in saida, saida)
    conferir("e nada fica salvo nem no índice", foto(mesa)[:4] == antes[:4] and mesa.topo() != antes[4],
             str(foto(mesa)))


def caso_segredo(mesa):
    montar_de(mesa)
    por_fora(mesa, PRODUTO, "chave: " + D.AWS + "\n")
    recusa(mesa, "segredo", 1, "recusado:", PRODUTO)


def caso_caminho_recusado(mesa):
    ana = mesa.devs[0]
    montar_de(mesa)
    por_fora(mesa, PRODUTO, "da ana\n")
    recusa(mesa, "caminho fora da lista", 1, "o ambiente não guarda: app.py", PRODUTO, "app.py")
    recusa(mesa, "caminho absoluto", 1, "de dentro do projeto", os.path.join(ana.projeto, PRODUTO))
    recusa(mesa, "caminho que sai da pasta", 1, "de dentro do projeto", "docs/plans/../../app.py")
    nada_ficou(mesa, "arquivo da mensagem que não existe", 1, "não achei o arquivo da mensagem", PRODUTO,
               "--de", fora(mesa), "--base", base(mesa), "--mensagem", os.path.join(mesa.raiz, "nao-existe"))
    nada_ficou(mesa, "pasta do --de que não existe", 1, "não achei a pasta do --de", PRODUTO,
               "--de", os.path.join(mesa.raiz, "nao-existe"), "--base", base(mesa), "--mensagem",
               escrever_mensagem(mesa))


def caso_link(mesa):
    montar_de(mesa)
    por_fora(mesa, PRODUTO, "da ana\n")
    os.symlink(os.path.join(mesa.raiz, "fora.txt"), os.path.join(fora(mesa), NOVO))
    recusa(mesa, "link", 1, "o --so não leva link: " + NOVO, PRODUTO, NOVO)


def caso_nao_confirmado(mesa):
    ana = mesa.devs[0]
    montar_de(mesa)
    por_fora(mesa, PRODUTO, "da ana\n")
    confirmado = os.path.join(ana.gitdir(), "prumo", "remoto-confirmado")
    A.gravar(ana.gitdir(), "prumo/remoto-confirmado", "outro.invalid\n")
    recusa(mesa, "outro servidor confirmado", 1, "o confirmado é outro.invalid", PRODUTO)
    os.remove(confirmado)
    recusa(mesa, "servidor não confirmado", 1, "não está confirmado", PRODUTO)


def caso_historico_refeito(mesa):
    ana = mesa.devs[0]
    antes = mesa.topo()
    ana.manda(ESTADO, "vai ser tirado\n")
    mesa.no_servidor("update-ref", "refs/heads/main", antes)
    montar_de(mesa)
    por_fora(mesa, PRODUTO, "da ana\n")
    recusa(mesa, "histórico refeito por fora", 1, "refeito por fora", PRODUTO)


def caso_servidor_fora(mesa):
    montar_de(mesa)
    por_fora(mesa, PRODUTO, "da ana\n")
    os.rename(mesa.srv, mesa.srv + ".fora")
    # o topo não se lê com o servidor fora: confere-se o resto, e o topo depois da volta
    antes = mesa.devs[0].head()
    rc, saida = enviar_so(mesa, PRODUTO)
    os.rename(mesa.srv + ".fora", mesa.srv)
    conferir("servidor fora: sai 4", rc == 4 and "não respondeu" in saida, saida)
    conferir("servidor fora: nada fica salvo nem no índice",
             mesa.devs[0].head() == antes == mesa.topo() and mesa.devs[0].sob("diff", "--cached", "--name-only") == ""
             and mesa.devs[0].sob("status", "--porcelain") == "", mesa.devs[0].sob("status", "--porcelain"))


def caso_conteudo_da_pasta(mesa):
    """Vai o que está na pasta do --de. O que a pessoa tem por salvar no mesmo caminho fica, e o envio segue 0."""
    ana = mesa.devs[0]
    montar_de(mesa)
    por_fora(mesa, PRODUTO, "de fora\n")
    ana.escrever(PRODUTO, "do projeto, por salvar\n")
    antes = ana.head()
    rc, saida = enviar_so(mesa, PRODUTO)
    conferir("vai o conteúdo da pasta do --de, e não o do projeto",
             mesa.no_servidor("show", "main:" + PRODUTO) == "de fora", saida)
    conferir("com mudança por salvar no caminho: sai 0, diz o que falta, e a pessoa não perde nada",
             rc == 0 and "só falta chegar a esta pasta" in saida and "receber`" in saida
             and ana.ler(PRODUTO) == "do projeto, por salvar\n" and ana.head() == antes, saida)


def salvar_e_enviar_por_fora(mesa):
    """A pessoa salvou uma coisa no arquivo, e a pasta do --de leva outra: a chegada dá conflito."""
    montar_de(mesa)
    por_fora(mesa, PRODUTO, "da cópia\n")
    mesa.devs[0].escrever(PRODUTO, "salvo aqui\n")
    mesa.devs[0].amb("salvar")
    return enviar_so(mesa, PRODUTO)


def caso_conflito_na_chegada(mesa):
    ana = mesa.devs[0]
    rc, saida = salvar_e_enviar_por_fora(mesa)
    conferir("conflito na chegada: sai 0, marca os dois lados e diz o que falta",
             rc == 0 and "só falta chegar a esta pasta" in saida and "<<<<<<<" in ana.ler(PRODUTO)
             and "salvo aqui" in ana.ler(PRODUTO) and mesa.no_servidor("show", "main:" + PRODUTO) == "da cópia", saida)


def caso_receber_com_juncao_por_terminar(mesa):
    """Com a junção parada, o receber não mexe, mas o rastreio fica em dia."""
    ana, beto = mesa.devs
    salvar_e_enviar_por_fora(mesa)
    beto.amb("receber")
    beto.manda(ESTADO, "do beto\n")
    antes = ana.head()
    rc, saida = ana.amb("receber")
    conferir("junção por terminar: sai 3, e o rastreio anda até o main do servidor",
             rc == 3 and "falta terminar a junção" in saida and ana.head() == antes
             and ana.sob("rev-parse", "refs/remotes/ambiente/main") == mesa.topo(), saida)
    os.rename(mesa.srv, mesa.srv + ".fora")
    rc, saida = ana.amb("receber")
    os.rename(mesa.srv + ".fora", mesa.srv)
    conferir("junção por terminar com o servidor fora: sai 4", rc == 4 and "não respondeu" in saida, saida)


def caso_receber_so_busca(mesa):
    """Só o rastreio anda, tenha a pessoa o que tiver por salvar ou uma junção por terminar."""
    ana, beto = mesa.devs

    def buscar(nome, codigo):
        antes, projeto = foto(mesa), ana.git("status", "--porcelain")
        rc, saida = ana.amb("receber", "--so-busca")
        conferir("receber --so-busca %s: sai %d, e a pasta, o ramo e o índice ficam iguais" % (nome, codigo),
                 rc == codigo and foto(mesa) == antes and ana.git("status", "--porcelain") == projeto,
                 saida + str(foto(mesa)))

    def em_dia():
        return ana.sob("rev-parse", "refs/remotes/ambiente/main") == mesa.topo()

    beto.manda(ESTADO, "do beto\n")
    ana.escrever(ESTADO, "da ana, por salvar\n")
    buscar("com mudança por salvar no arquivo que chega", 0)
    conferir("receber --so-busca: o rastreio anda até o main do servidor", em_dia(), mesa.topo())
    ana.amb("salvar")
    ana.amb("receber")
    buscar("com junção por terminar", 0)
    beto.amb("receber")
    beto.manda(PRODUTO, "do beto\n")
    buscar("com junção por terminar e o servidor adiante", 0)
    conferir("receber --so-busca: e o rastreio anda", em_dia(), mesa.topo())
    os.rename(mesa.srv, mesa.srv + ".fora")
    rc, saida = ana.amb("receber", "--so-busca")
    os.rename(mesa.srv + ".fora", mesa.srv)
    conferir("receber --so-busca com o servidor fora: sai 4", rc == 4 and "não respondeu" in saida, saida)
    mesa.no_servidor("update-ref", "-d", "refs/heads/main")
    rc, saida = ana.amb("receber", "--so-busca")
    conferir("receber --so-busca com o servidor sem o ambiente: sai 1 e diz",
             rc == 1 and "o servidor não tem o ambiente" in saida, saida)


def caso_indice_preso(mesa):
    """O servidor aceitou: nada do que der errado na chegada muda a resposta."""
    ana = mesa.devs[0]
    montar_de(mesa)
    por_fora(mesa, PRODUTO, "da ana\n")
    trava = os.path.join(ana.gitdir(), "index.lock")
    gancho = os.path.join(mesa.srv, "hooks", "post-receive")
    A.gravar(mesa.srv, "hooks/post-receive", '#!/bin/sh\n: > "%s"\n' % trava)
    os.chmod(gancho, 0o755)
    rc, saida = enviar_so(mesa, PRODUTO)
    os.remove(gancho)
    os.remove(trava)
    conferir("índice preso depois do aceite: sai 0 e manda receber",
             rc == 0 and "receber`" in saida and "Traceback" not in saida
             and mesa.no_servidor("show", "main:" + PRODUTO) == "da ana", saida)
    rc, saida = ana.amb("receber")
    conferir("e o receber termina", rc == 0 and ana.head() == mesa.topo() and ana.ler(PRODUTO) == "da ana\n", saida)


def caso_interrompido_na_chegada(mesa):
    """Ctrl+C depois do aceite: a pessoa lê que foi enviado e o que falta, e não um erro do Python."""
    ana = mesa.devs[0]
    montar_de(mesa)
    por_fora(mesa, PRODUTO, "da ana\n")
    corta = ("import sys\nsys.path.insert(0, sys.argv[1])\n"
             "from instalador.ambiente import publicar, troca\n"
             "def corta(*_):\n    raise KeyboardInterrupt\n"
             "troca._trazer = corta\n"
             "sys.exit(publicar.enviar_so('.', sys.argv[2], [sys.argv[3]], sys.argv[4], sys.argv[5]))\n")
    rc, saida = D.rodar([sys.executable, "-c", corta, A.KIT, fora(mesa), PRODUTO, base(mesa), escrever_mensagem(mesa)],
                        ana.projeto, ana.env)
    conferir("Ctrl+C depois do aceite: sai 0, diz que foi enviado e manda receber",
             rc == 0 and "interrompido" in saida and "receber`" in saida and "Traceback" not in saida
             and mesa.no_servidor("show", "main:" + PRODUTO) == "da ana", saida)


def caso_servidor_recriado_vazio(mesa):
    """Sem o main lá e com ele já recebido aqui, o --so não manda o histórico inteiro, com o que alguém tirou."""
    montar_de(mesa)
    por_fora(mesa, PRODUTO, "da ana\n")
    mesa.no_servidor("update-ref", "-d", "refs/heads/main")
    antes = mesa.devs[0].head()
    rc, saida = enviar_so(mesa, PRODUTO)
    conferir("servidor recriado vazio: recusa e aponta o enviar",
             rc == 1 and "não tem mais o que este computador já tinha recebido" in saida and "enviar` manda tudo" in saida
             and mesa.devs[0].head() == antes, saida)
    conferir("e o servidor segue vazio", mesa.no_servidor("for-each-ref", "refs/heads") == "")
    rc, saida = mesa.devs[0].amb("enviar")
    conferir("o enviar de sempre manda tudo de novo", rc == 0 and mesa.topo() == mesa.devs[0].head(), saida)


def caso_servidor_sem_main(mesa):
    """Quem manda o ambiente pela primeira vez é o enviar."""
    ana = mesa.devs[0]
    montar_de(mesa)
    por_fora(mesa, PRODUTO, "da ana\n")
    mesa.no_servidor("update-ref", "-d", "refs/heads/main")
    ana.sob("update-ref", "-d", "refs/remotes/ambiente/main")
    antes = ana.head()
    rc, saida = enviar_so(mesa, PRODUTO)
    conferir("servidor sem main: recusa com 1 e aponta o enviar",
             rc == 1 and "o --so não faz o primeiro envio" in saida and "ambiente.py enviar`" in saida
             and ana.head() == antes, saida)
    conferir("e o servidor continua sem nada", mesa.no_servidor("for-each-ref", "refs/heads") == "", saida)


def caso_autor_ja_preenchido(mesa):
    """A variável de autor que já veio preenchida vale mais que a chave do projeto, como no git."""
    ana = mesa.devs[0]
    ana.git("config", "user.name", "root")
    ana.git("config", "user.email", "ana@codigo.test")
    montar_de(mesa)
    por_fora(mesa, PRODUTO, "da ana\n")
    env = dict(ana.env, GIT_AUTHOR_NAME="Ana", GIT_COMMITTER_NAME="Ana")
    rc, saida = D.rodar([sys.executable, os.path.join(A.KIT, "ambiente.py"), "enviar", "--so",
                         *mandados(mesa, PRODUTO)], ana.projeto, env)
    autor = mesa.no_servidor("log", "-1", "--format=%an <%ae>|%cn <%ce>", "main")
    conferir("o nome que veio na variável fica, e o e-mail vem da chave",
             rc == 0 and autor == "Ana <ana@codigo.test>|Ana <ana@codigo.test>", saida + autor)


def caso_uso(mesa):
    montar_de(mesa)
    msg, de, b = escrever_mensagem(mesa), fora(mesa), base(mesa)
    fim = ("--base", b, "--mensagem", msg)
    for nome, args in (("sem nada", ()), ("sem mensagem", (PRODUTO, "--de", de, "--base", b)),
                       ("sem --de", (PRODUTO, *fim)), ("--de sem pasta", (PRODUTO, "--de", *fim)),
                       ("sem --base", (PRODUTO, "--de", de, "--mensagem", msg)),
                       ("--base sem commit", (PRODUTO, "--de", de, "--base", "--mensagem", msg)),
                       ("mensagem sem arquivo", (PRODUTO, "--de", de, "--base", b, "--mensagem")),
                       ("sem caminho", ("--de", de, *fim)),
                       ("opção no lugar do caminho", ("-A", "--de", de, *fim))):
        nada_ficou(mesa, "uso errado, " + nome, 2, "uso: ", *args)


def casos(tmp):
    mesa = D.Mesa(tmp, "so")
    copia = A.Copia(mesa.raiz)
    for caso in (caso_so_os_caminhos, caso_salvo_fica_aqui, caso_pasta_da_lista, caso_sem_mudanca, caso_servidor_andou,
                 caso_anda_entre_a_busca_e_o_push, caso_segredo, caso_caminho_recusado, caso_link,
                 caso_nao_confirmado, caso_historico_refeito, caso_servidor_fora, caso_conteudo_da_pasta,
                 caso_conflito_na_chegada, caso_receber_com_juncao_por_terminar, caso_receber_so_busca,
                 caso_indice_preso,
                 caso_interrompido_na_chegada, caso_servidor_recriado_vazio, caso_servidor_sem_main,
                 caso_autor_ja_preenchido, caso_uso):
        copia.restaurar()
        caso(mesa)


if __name__ == "__main__":
    sys.exit(A.provar("ambiente-enviar-so", (casos,)))
