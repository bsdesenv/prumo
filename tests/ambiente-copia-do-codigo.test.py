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
TIRAR_DO_CODIGO = "git rm --cached "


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

    saida = edita_a_copia(mesa, ana, "add desfeito", add_e_reset)
    comando = [x.strip() for x in saida.splitlines() if x.strip().startswith(TIRAR_DO_CODIGO)]
    for linha in comando[:1]:
        ana.git(*shlex.split(linha)[1:])
    ana.git("commit", "-qm", "o ambiente sai do codigo")
    ana.escrever(PLANO, "a minha versao\n")
    rc, saida, outra = T.salvar_e_enviar(ana)
    conferir("o comando que a tela dá, com o commit, acaba com isso",
             rc == 0 and T.do_servidor(mesa, PLANO) == "a minha versao", saida + outra)

    mesa = T.bancada(tmp, "autostash", tirar=False)
    ana = mesa.ana
    ana.git("push", "-q", "-u", "origin", "main")
    colega, n = D.Dev(mesa, "colega"), iter(range(9))

    def pull_com_autostash():
        colega_commita(mesa, colega, next(n))
        ana.git("pull", "-q", "--rebase", "--autostash")

    edita_a_copia(mesa, ana, "pull com autostash", pull_com_autostash)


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


if __name__ == "__main__":
    sys.exit(D.provar("ambiente-copia-do-codigo", (caso_hora_zerada, caso_marcado, caso_fim_de_linha,
                                                   caso_comando_com_nome_estranho)))
