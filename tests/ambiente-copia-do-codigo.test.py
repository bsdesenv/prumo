#!/usr/bin/env python3
"""O que o git do código deixa na pasta não passa por edição da pessoa: a hora zerada, o marcado de uma junção, o fim
de linha do Windows. E o comando pronto não aponta para outro arquivo.

A bancada é a do ambiente-some-da-pasta.
"""
import importlib.util
import os
import shlex
import sys

spec = importlib.util.spec_from_file_location(
    "some", os.path.join(os.path.dirname(os.path.realpath(__file__)), "ambiente-some-da-pasta.test.py"))
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)

D, conferir = T.D, T.conferir
PLANO, TEXTO, EDITADA, COPIA = T.PLANO, T.TEXTO, T.EDITADA, T.COPIA
# o nome que a tela não mostra como é: copiado dela, o comando pegaria outro arquivo
ESTRANHO = "docs/plans/l\nn.md"
TIRAR_DO_CODIGO = "git rm -f --cached "
OUTRO = T.OUTRO


def bytes_na_pasta(dev, rel, dados):
    with open(T.caminho(dev, rel), "wb") as f:
        f.write(dados)


def colega_commita(mesa, colega, n):
    colega.git("pull", "-q")
    colega.escrever("outro%d.py" % n, "x\n")
    colega.git("add", "outro%d.py" % n)
    colega.git("commit", "-qm", "o colega %d" % n)
    colega.git("push", "-q")


def edita_a_copia(mesa, ana, caso, zerar):
    """`zerar` deixa a hora da cópia zerada; com o salvar no meio, a zerada é a anotada. O git reescreve a cópia velha,
    a pessoa a edita, e a hora volta a zerar."""
    zerar()
    rc, saida = ana.amb("salvar")
    assert rc == 0, saida
    ana.git("reset", "-q", "--hard")
    servidor = mesa.topo()
    ana.escrever(PLANO, ana.ler(PLANO) + "minha linha\n")
    zerar()
    rc, saida, outra = T.salvar_e_enviar(ana)
    conferir(caso + ": a cópia velha editada não entra, e a tela diz como tirá-la do código",
             rc == 0 and mesa.topo() == servidor and T.do_servidor(mesa, PLANO) == TEXTO.strip()
             and PLANO + ": " + EDITADA in saida and TIRAR_DO_CODIGO in saida, saida + outra)
    return saida


def caso_hora_zerada(tmp):
    mesa = T.bancada(tmp, "add", tirar=False)
    ana = mesa.ana

    def add_e_reset():
        ana.git("add", "-A")
        ana.git("reset", "-q")

    edita_a_copia(mesa, ana, "add desfeito", add_e_reset)

    mesa = T.bancada(tmp, "autostash", tirar=False)
    ana = mesa.ana
    ana.git("push", "-q", "-u", "origin", "main")
    colega, n = D.Dev(mesa, "colega"), iter(range(9))

    def pull_com_autostash():
        colega_commita(mesa, colega, next(n))
        ana.git("pull", "-q", "--rebase", "--autostash")

    edita_a_copia(mesa, ana, "pull com autostash", pull_com_autostash)


def tirar_como_a_tela_diz(ana, saida):
    """Roda o git rm que a tela deu e commita. Devolve se ele foi aceito."""
    comandos = [x.strip() for x in saida.splitlines() if x.strip().startswith(TIRAR_DO_CODIGO)]
    for linha in comandos[:1]:
        ana.git(*shlex.split(linha)[1:])
    ana.git("commit", "-qm", "o ambiente sai do codigo")
    return bool(comandos) and not ana.git("ls-files", "--", *shlex.split(comandos[0])[4:])


def continua_de_fora(mesa, ana, caso, saida, servidor):
    """Seguido o passo 2 antes do 1, o que foi recusado continua recusado; o passo 1 decide."""
    tirou = tirar_como_a_tela_diz(ana, saida)
    rc, mais, outra = T.salvar_e_enviar(ana)
    conferir(caso + ": o comando que a tela dá é aceito, e o recusado continua de fora depois do commit",
             tirou and rc == 0 and mesa.topo() == servidor and OUTRO + ": " + EDITADA in mais
             and "salvar --da-pasta " in mais, saida + mais + outra)
    os.remove(T.caminho(ana, OUTRO))
    rc, mais = ana.amb("receber")
    ana.escrever(OUTRO, "editada em cima da salva\n")
    rc2, outra, _ = T.salvar_e_enviar(ana)
    conferir(caso + ": apagado da pasta, volta o salvo, e a edição em cima dele entra",
             rc == rc2 == 0 and T.do_servidor(mesa, OUTRO) == "editada em cima da salva", mais + outra)


def caso_recusado(tmp):
    """A versão velha do código na pasta, editada: tirar a cópia do código não a solta."""
    def add_e_editar(ana):
        ana.git("add", "-A")
        ana.git("reset", "-q")
        ana.escrever(OUTRO, "um\n")
        ana.git("add", "-A")

    for n, (caso, por_a_velha) in enumerate((
            ("reset --hard", lambda ana: ana.git("reset", "-q", "--hard")),
            ("checkout dos arquivos", lambda ana: ana.git("checkout", "--", ".")),
            ("stash", lambda ana: ana.git("stash", "-q")),
            ("índice com uma terceira versão", add_e_editar))):
        mesa = T.bancada(tmp, "recusado%d" % n, tirar=False)
        ana = mesa.ana
        por_a_velha(ana)
        servidor = mesa.topo()
        ana.escrever(OUTRO, ana.ler(OUTRO) + "minha linha\n")
        rc, saida, _ = T.salvar_e_enviar(ana)
        continua_de_fora(mesa, ana, caso, saida, servidor)

    mesa = T.bancada(tmp, "recusado-antigo")
    ana = mesa.ana
    servidor = mesa.topo()
    ana.git("checkout", "-q", "antigo")
    ana.escrever(OUTRO, ana.ler(OUTRO) + "minha linha\n")
    rc, saida, _ = T.salvar_e_enviar(ana)
    continua_de_fora(mesa, ana, "branch antigo", saida, servidor)

    # a ida e a volta não deixam marca no que o git tirou e o ambiente devolveu
    for mesa, ana, _, como in T.com_e_sem_gancho(tmp, "recusado-volta", T.bancada):
        ana.git("checkout", "-q", "antigo")
        rc, saida = ana.amb("salvar")
        ana.git("checkout", "-q", "main")
        if ana.ler(OUTRO) is None:
            ana.amb("receber")
        ana.escrever(OUTRO, "de volta\n")
        rc2, outra, _ = T.salvar_e_enviar(ana)
        conferir("salvar no branch antigo, voltar e editar entra, " + como,
                 rc == rc2 == 0 and T.do_servidor(mesa, OUTRO) == "de volta", saida + outra)

    mesa = T.bancada(tmp, "recusado-stash")
    ana = mesa.ana
    servidor = mesa.topo()
    ana.git("checkout", "-q", "antigo")
    ana.escrever(OUTRO, "velho y\nminha linha\n")
    ana.git("stash", "-q")
    ana.git("checkout", "-q", "main")
    ana.git("stash", "pop")  # com conflito: o main apagou o que o stash mudou
    ana.git("rm", "-q", "--cached", OUTRO)
    rc, saida, _ = T.salvar_e_enviar(ana)
    ana.git("stash", "drop", "-q")
    rc2, outra, _ = T.salvar_e_enviar(ana)
    conferir("o que o salvar recusou com o stash ainda ali continua de fora sem ele",
             rc == rc2 == 0 and mesa.topo() == servidor and OUTRO + ": " in outra, saida + outra)


def caso_marcado(tmp):
    mesa = T.juncao_pendente(tmp, "intacta")
    ana = mesa.ana
    servidor = mesa.topo()
    ana.git("checkout", "-q", "antigo")
    ana.git(*T.TIRAR)
    ana.git("commit", "-qm", "sai no antigo")
    rc, saida = ana.amb("salvar")
    rc2, outra = ana.amb("enviar")
    conferir("a junção não termina com a cópia velha intacta, já fora do git neste branch",
             rc == 1 and rc2 == 3 and mesa.topo() == servidor and ana.ler(PLANO) == T.VELHO
             and "salvar --da-pasta " + PLANO in saida, saida + outra)
    ana.git("checkout", "-q", "main")
    os.remove(T.caminho(ana, PLANO))
    rc, saida = ana.amb("salvar")
    conferir("de volta, apagado o que ficou, o marcado volta com as marcas",
             rc == 1 and "<<<<<<<" in (ana.ler(PLANO) or ""), saida)

    # o lado escolhido é também uma versão que o código guarda
    for caso, do_beto, da_ana in (("do servidor", T.VELHO, "da ana\n"), ("daqui", "do beto\n", T.VELHO)):
        mesa = T.bancada(tmp, "lado-" + caso[:5].strip())
        ana, beto = mesa.ana, T.beto_de(mesa)
        for dev, texto in ((beto, do_beto), (ana, da_ana)):
            dev.escrever(PLANO, texto)
            dev.amb("salvar", "--da-pasta", PLANO)
        beto.amb("enviar")
        rc, saida = ana.amb("receber")
        assert rc == 3, saida
        ana.escrever(PLANO, T.VELHO)
        rc, saida = ana.amb("salvar")
        conferir("escolher o lado %s resolve, mesmo sendo um texto que o código já teve" % caso,
                 rc == 0 and "junção terminada" in saida and T.salvo(ana, PLANO) == T.VELHO.strip(), saida)

    # o lado que é também o que o git do código tem ali pode ter sido ele
    daqui = T.TEXTO.replace("b\n", "b da Ana\n")
    for n, comando in enumerate((("stash", "-q"), ("checkout", "--", "."), ("reset", "-q", "--hard"))):
        mesa = T.bancada(tmp, "lado-no-codigo%d" % n, tirar=False)
        ana, beto = mesa.ana, T.beto_de(mesa)
        ana.escrever(PLANO, daqui)
        ana.amb("salvar")
        ana.git("commit", "-qm", "o plano da ana", PLANO)
        beto.manda(PLANO, T.TEXTO.replace("b\n", "b do Beto\n"))
        rc, saida = ana.amb("receber")
        assert rc == 3 and "<<<<<<<" in ana.ler(PLANO), saida
        ana.git(*comando)
        servidor = mesa.topo()
        rc, saida = ana.amb("salvar")
        conferir("o git pôs o lado de cá por cima das marcas (%s): a junção não termina calada" % comando[0],
                 ana.ler(PLANO) == daqui and rc == 1 and mesa.topo() == servidor
                 and "salvar --da-pasta " + PLANO in saida, saida)


def caso_fim_de_linha(tmp):
    """O código guarda o arquivo com o fim de linha do Windows no próprio blob, e a pessoa tem o autocrlf."""
    def com_crlf_no_codigo(mesa):
        ana = mesa.ana
        ana.git("checkout", "-q", "antigo")
        bytes_na_pasta(ana, PLANO, b"velho\r\nlinha\r\n")
        ana.git("add", "-f", PLANO)
        ana.git("commit", "-qm", "com crlf")
        ana.git("checkout", "-q", "main")
        rc, saida = ana.amb("receber")
        assert rc == 0, saida
        ana.git("config", "core.autocrlf", "true")
        return ana

    mesa = T.bancada(tmp, "crlf")
    ana = com_crlf_no_codigo(mesa)
    servidor = mesa.topo()
    ana.git("checkout", "antigo", "--", PLANO)
    ana.git("reset", "-q", "--", PLANO)
    rc, saida, outra = T.salvar_e_enviar(ana)
    conferir("a versão velha que o código guarda com CRLF é reconhecida e fica de fora",
             rc == 0 and mesa.topo() == servidor and PLANO + ": " + COPIA in saida, saida + outra)

    mesa = T.juncao_pendente(tmp, "crlf-marcado")
    ana = mesa.ana
    ana.git("checkout", "-q", "antigo")
    bytes_na_pasta(ana, PLANO, b"velho\r\nlinha\r\n")
    ana.git("add", "-f", PLANO)
    ana.git("commit", "-qm", "com crlf")
    ana.git("rm", "-q", "--cached", PLANO)
    ana.git("commit", "-qm", "e sai")
    ana.git("config", "core.autocrlf", "true")
    rc, saida = ana.amb("salvar")
    conferir("e no marcado também: a junção não termina com ela",
             rc == 1 and "salvar --da-pasta " + PLANO in saida, saida)

    mesa = T.bancada(tmp, "crlf-ciclo", tirar=False)
    ana = mesa.ana
    bytes_na_pasta(ana, PLANO, b"um\r\n")
    ana.git("add", "-f", PLANO)
    ana.git("commit", "-qm", "com crlf")
    rc, saida = ana.amb("salvar", "--da-pasta", PLANO)
    assert rc == 0, saida
    ana.git("config", "core.autocrlf", "true")
    bytes_na_pasta(ana, PLANO, b"um\r\ndois\r\n")
    ana.git("add", "-f", PLANO)
    ana.git("commit", "-qm", "editado e commitado")
    rc, saida = ana.amb("salvar")
    conferir("e a edição commitada no código antes do salvar entra, sem o --da-pasta",
             rc == 0 and T.salvo(ana, PLANO).split() == ["um", "dois"], saida)


def caso_comando_com_nome_estranho(tmp):
    mesa = T.bancada(tmp, "nome", tirar=False)
    ana = mesa.ana
    bytes_na_pasta(ana, ESTRANHO, b"um\n")
    ana.git("add", "-f", "docs/plans")
    ana.git("commit", "-qm", "o nome estranho")
    ana.amb("salvar", "--da-pasta", "docs/plans")
    bytes_na_pasta(ana, ESTRANHO, b"dois\n")
    ana.amb("salvar")
    ana.git("add", "-A")
    ana.git("reset", "-q")  # a hora zera, e a cópia do código é outra que a salva
    bytes_na_pasta(ana, ESTRANHO, b"tres\n")
    rc, saida = ana.amb("salvar")
    prontos = [x.strip() for x in saida.splitlines() if TIRAR_DO_CODIGO[:6] in x or "--da-pasta" in x]
    conferir("o nome que a tela mostra diferente não vai num comando pronto: sai a forma dele",
             len(prontos) >= 2 and all("<arquivo ou pasta>" in x for x in prontos), saida)


GEMEO = "docs/plans/l\\nn.md"  # o nome que o ESTRANHO escapado é: outro arquivo
A_FORMA = "<arquivo ou pasta>"
# o aviso do primeiro envio e do estado, sem a instalação pronta que a mensagem da equipe pede
ANTES_DE_CHAMAR = """import sys
sys.path.insert(0, {kit!r})
from instalador.ambiente import troca
troca._avisar_do_codigo(sys.argv[1], ".")
"""


def com_o_gemeo(tmp, nome):
    """A Ana com o ESTRANHO e o gêmeo dele salvos e no servidor."""
    mesa = T.bancada(tmp, nome)
    ana = mesa.ana
    ana.escrever(ESTRANHO, "um\n")
    ana.escrever(GEMEO, "o gemeo\n")
    rc, saida, outra = T.salvar_e_enviar(ana)
    assert rc == 0, saida + outra
    return mesa, ana


def caso_outros_comandos_prontos(tmp):
    """Toda tela que dá um comando com o nome segue a mesma regra."""
    mesa, ana = com_o_gemeo(tmp, "pronto-juncao")
    beto = T.beto_de(mesa)
    beto.amb("salvar", "--apagar", ESTRANHO)
    beto.amb("enviar")
    ana.escrever(ESTRANHO, "mudado aqui\n")
    ana.amb("salvar")
    rc, saida = ana.amb("receber")
    conferir("um lado apagou e o outro mudou: o --apagar do receber não aponta para o gêmeo",
             "salvar --apagar " + A_FORMA in saida and "salvar --apagar 'docs" not in saida, saida)

    mesa, ana = com_o_gemeo(tmp, "pronto-envio")
    ana.amb("salvar", "--apagar", GEMEO)
    ana.escrever(GEMEO, "do codigo\n")
    ana.git("add", "-f", GEMEO, ESTRANHO)
    ana.git("commit", "-qm", "os dois no codigo")
    rc, saida = D.rodar([sys.executable, "-c", ANTES_DE_CHAMAR.format(kit=T.KIT), ana.gitdir()], ana.projeto, ana.env)
    conferir("antes de chamar a equipe: o git rm não tira o gêmeo do git do código",
             "git rm -r -f --cached " + A_FORMA in saida, saida)

    mesa = T.bancada(tmp, "pronto-clone", tirar=False)
    ana = mesa.ana
    estranho = ".claude/l\nn.md"
    ana.escrever(estranho, "um\n")
    ana.escrever(".claude/settings.local.json", "{}\n")
    ana.git("add", "-f", ".claude")
    ana.git("commit", "-qm", "no codigo")
    rc, saida, outra = T.salvar_e_enviar(ana)
    assert rc == 0, saida + outra
    ana.git("push", "-q", "origin", "main")
    beto = D.Dev(mesa, "beto")
    T.ignorar(beto)
    rc, saida = beto.amb("clonar", mesa.srv)
    conferir("o clonar com os arquivos no código: o git rm sai na forma",
             rc != 0 and "git rm -r -f --cached " + A_FORMA in saida, saida)


if __name__ == "__main__":
    sys.exit(D.provar("ambiente-copia-do-codigo", (caso_hora_zerada, caso_recusado, caso_marcado, caso_fim_de_linha,
                                                   caso_comando_com_nome_estranho, caso_outros_comandos_prontos)))
