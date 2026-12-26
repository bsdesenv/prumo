"""O que a tela diz do que o salvar deixa de fora e do que some da pasta: as listas curtas e os comandos prontos.

Os nomes chegam em bytes, relativos à raiz do projeto, como na pasta.py.
"""
import os

from instalador import problemas as P
from instalador.ambiente import do_codigo as G
from instalador.ambiente import sobreposto as S

MAX_LISTA = 20  # as linhas de uma lista na tela, e os nomes que cabem num comando
# Por que um arquivo fica de fora, dito na tela ao lado do nome.
COPIA = "é igual a uma versão que o git do código guarda"
OUTRA = "foi editado em cima de outra cópia do git do código"
FALTA = "não está na pasta, e o git do código o rastreia"


def listar(linhas):
    for linha in linhas[:MAX_LISTA]:
        print("  " + linha)
    if len(linhas) > MAX_LISTA:
        print(f"  mais {len(linhas) - MAX_LISTA}")


def pronto(opcao, caminhos):
    """O salvar com a opção, pronto para copiar, ou a forma dele."""
    args = S.FORMA if len(caminhos) > MAX_LISTA else S.argumentos([os.fsdecode(c) for c in caminhos])
    return f"{P.AMBIENTE} salvar {opcao} {args}"


def _tirar_do_codigo(caminhos):
    """O git rm desses arquivos, pronto para copiar, ou a forma dele."""
    if len(caminhos) > MAX_LISTA:
        return "git rm -r -f --cached " + S.FORMA
    return G.comando([os.fsdecode(c) for c in caminhos])


def para_a_pasta(caminhos):
    return pronto("--da-pasta", caminhos)


def linha_do_kit(gitdir, projeto, motivo):
    """O kit.json que ficou de fora, com o que fazer: nem git rm, nem --da-pasta."""
    nome = S.ARQ_KIT.replace(os.sep, "/")
    return f"{nome}: {motivo}. {S.o_que_fazer_com_o_kit(projeto, gitdir)}"


def dizer_do_codigo(gitdir, projeto, fora, titulo="Ficou de fora, por causa do git do código:"):
    """Os que ficam de fora, cada um com o motivo, e o que fazer em cada caso, na ordem em que se faz. `fora` é o
    do_codigo da Pasta, ou parte dele."""
    if not fora:
        return
    print(titulo)
    kit = os.fsencode(S.ARQ_KIT.replace(os.sep, "/"))
    if kit in fora and fora[kit][1] is not None:  # o que o ambiente não tem segue como os outros
        print("  " + linha_do_kit(gitdir, projeto, fora[kit][0]))
        fora = {c: v for c, v in fora.items() if c != kit}
    for rastreado in (True, False, None):
        grupo = sorted(c for c, (_, r) in fora.items() if r is rastreado)
        if not grupo:
            continue
        listar([f"{S.legivel(c)}: {fora[c][0]}" for c in grupo])
        if rastreado:
            print("O git do código guarda uma cópia disso neste branch. Num branch antigo está certo assim: volte ao "
                  "seu branch, e o que é do ambiente volta.")
            copias = [c for c in grupo if fora[c][0] != FALTA]
            if copias:
                print("Se este já é o seu branch:")
                print("1. Se a versão certa é a da pasta:")
                print("  " + para_a_pasta(copias))
                print("2. Tire a cópia do git do código, para não se repetir (o arquivo fica no disco), e faça um "
                      "commit:")
                print("  " + _tirar_do_codigo(copias))
                print(f"Se a versão certa é a salva, apague então o arquivo da pasta e rode `{P.AMBIENTE} receber`.")
        elif rastreado is False:
            print("O git do código já não guarda isso. Se a versão certa é a da pasta:")
            print("  " + para_a_pasta(grupo))
            print(f"Se é a salva, apague da pasta e rode `{P.AMBIENTE} receber`.")
        else:
            print("O ambiente não tem estes arquivos, e tirá-los da pasta não traz nada de volta: ele só os guarda se "
                  "você pedir:")
            print("  " + para_a_pasta(grupo))
