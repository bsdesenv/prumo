#!/usr/bin/env python3
"""A entrada da guarda: o hook do Bash, as duas formas de conferir um comando à mão e os três modos da lista do projeto.

Sem argumento, lê o JSON do hook na entrada padrão: sai 0 (passa) ou 2 (barra, com o motivo na saída de erro). Ferramenta
que não é Bash passa. O que a guarda não consegue julgar (JSON quebrado, erro inesperado) barra, porque a trava que falha
não libera.

- `--explicar "<comando>" [--pasta P]`: diz se o comando barra ou passa, com o motivo e o que fazer, sem rodá-lo.
- `--casos <arquivo> [--pasta P]`: julga os casos B e P do arquivo e mostra só o que diverge (sai 1 se houver).
- `--conferir`, `--somar` e `--aviso`: a lista de guarda do projeto (lista.py).

Este arquivo é o ponto de entrada, rodado como arquivo e não como pasta, para não gerar __pycache__. Antes de importar o
resto, ele põe a própria pasta no sys.path: do Python 3.11 em diante, o `-I` não a põe sozinho.

Sem cache, cada chamada compila o pacote: o que só um modo usa é importado dentro dele, e o processo de um comando só não
paga a coleta de lixo.
"""
import gc
import os
import signal
import sys

if __name__ == "__main__":
    gc.disable()
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import adaptador  # noqa: E402
import dados  # noqa: E402
import destrutivo  # noqa: E402
import lista  # noqa: E402
import pecas  # noqa: E402
import segredo  # noqa: E402

PRAZO = 5                       # segundos: o comando que a guarda não confere nesse tempo barra
DEMOROU = destrutivo.Motivo(
    "não deu para conferir o comando em %d segundos: diga uma pasta menor, ou um comando mais curto" % PRAZO)
USO = ('uso: guarda.py                                  (o hook: o JSON na entrada padrão)\n'
       '     guarda.py --explicar "<comando>" [--pasta P]\n'
       '     guarda.py --casos <arquivo> [--pasta P]\n'
       '     guarda.py --conferir | --somar | --aviso      (a lista de guarda do projeto)\n')


class PassouDoPrazo(Exception):
    """Não é um TimeoutError: esse é um OSError, e o os.walk e o glob o engolem."""


def julgar(comando, pasta):
    """O veredito dos três juízes, o segredo, o destrutivo e o das peças, dentro do PRAZO. Passado o prazo, é DEMOROU,
    mesmo que um trecho engula o sinal; e o sinal se repete a cada segundo, para a guarda sair logo do trecho que o engoliu."""
    estourou = []

    def passou(*_):
        estourou.append(True)
        raise PassouDoPrazo()

    signal.signal(signal.SIGALRM, passou)
    signal.setitimer(signal.ITIMER_REAL, PRAZO, 1)
    try:
        motivo = segredo.julga(comando, pasta) or lista.julga(comando, pasta) or pecas.julga(comando, pasta)
    except PassouDoPrazo:
        return DEMOROU
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
    return DEMOROU if estourou else motivo


def hook():
    """O veredito do JSON do hook: 0 passa, 2 barra com a mensagem na saída de erro."""
    try:
        ferramenta, comando, pasta = adaptador.ler(sys.stdin.read())
        if ferramenta != "Bash" or not comando:
            return 0
        motivo = julgar(comando, pasta)
    except Exception as erro:
        sys.stderr.write(adaptador.falha(erro))
        return adaptador.BARRA
    if motivo is not None:
        sys.stderr.write(adaptador.bloqueio(motivo, comando))
    return adaptador.codigo(motivo)


def explicar(comando, pasta):
    """Diz se o comando barra (com o motivo e o que fazer em vez disso) ou passa. Não roda o comando."""
    motivo = julgar(comando, pasta)
    print("passa" if motivo is None else adaptador.explicacao(motivo))
    return 0


def conferir_casos(arquivo, pasta):
    """Julga os casos B (tem de barrar) e P (tem de passar) e mostra só o que diverge. L só informa, e não conta."""
    import casos
    try:
        lidos = casos.ler(arquivo)
    except (casos.ErroFormato, OSError) as erro:
        sys.stderr.write("%s\n" % erro)
        return 1
    programas, segredos = dados.carregar()
    divergencias = 0
    for sentido, comando, linha in lidos:
        if sentido == "L":
            continue
        motivo = (segredo.julga(comando, pasta, programas, segredos)
                  or lista.julga(comando, pasta, programas)
                  or pecas.julga(comando, pasta, programas=programas))
        if (motivo is not None) != (sentido == "B"):
            print("%s:%d esperado %s, deu %s: %s" % (arquivo, linha, sentido, motivo or "passa", comando))
            divergencias += 1
    return 1 if divergencias else 0


MODOS = {"--explicar": explicar, "--casos": conferir_casos}
DA_LISTA = {"--conferir": lista.conferir, "--somar": lista.somar, "--aviso": lista.aviso}


def main(argv):
    if not argv:
        return hook()
    if len(argv) == 1 and argv[0] in DA_LISTA:
        return DA_LISTA[argv[0]]()
    if argv[0] not in MODOS or len(argv) not in (2, 4) or (len(argv) == 4 and argv[2] != "--pasta"):
        sys.stderr.write(USO)
        return 1
    pasta = os.path.abspath(argv[3]) if len(argv) == 4 else os.getcwd()
    return MODOS[argv[0]](argv[1], pasta)


if __name__ == "__main__":
    codigo = main(sys.argv[1:])
    gc.freeze()                 # a coleta do fim do processo pula o que já está carregado
    sys.exit(codigo)
