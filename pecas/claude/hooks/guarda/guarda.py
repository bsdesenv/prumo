#!/usr/bin/env python3
"""A entrada da guarda: o hook, as duas formas de conferir um comando à mão e os três modos da lista do projeto.

Sem argumento, lê o JSON do hook na entrada padrão: sai 0 (passa) ou 2 (barra, com o motivo na saída de erro). O Bash passa
por todos os juízes, e a ferramenta de arquivo, pelo dos intocáveis; a que escreve, também pelo do kit. As outras passam. O
que a guarda não consegue julgar (JSON quebrado, erro inesperado) barra, porque a trava que falha não libera.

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
import intocavel  # noqa: E402
import kit  # noqa: E402
import lista  # noqa: E402
import neutra  # noqa: E402
import pecas  # noqa: E402
import segredo  # noqa: E402
import usos  # noqa: E402

PRAZO = 5                       # segundos: o comando que a guarda não confere nesse tempo barra
DEMOROU = destrutivo.Motivo(
    "não deu para conferir o comando em %d segundos: diga uma pasta menor, ou um comando mais curto" % PRAZO)
USO = ('uso: guarda.py                                  (o hook: o JSON na entrada padrão)\n'
       '     guarda.py --explicar "<comando>" [--pasta P]\n'
       '     guarda.py --casos <arquivo> [--pasta P]\n'
       '     guarda.py --conferir | --somar | --aviso      (a lista de guarda do projeto)\n')


class PassouDoPrazo(Exception):
    """Não é um TimeoutError: esse é um OSError, e o os.walk e o glob o engolem."""


def do_comando(comando, pasta, tabelas=None):
    """O motivo do primeiro juiz que barra o comando, ou None. O segredo lê o comando por conta própria, porque nele o que
    não se lê barra; os outros dividem uma leitura."""
    programas, segredos = tabelas or dados.carregar()
    motivo = segredo.julga(comando, pasta, programas, segredos)
    if motivo is None:
        lidos = usos.visiveis(comando, pasta, programas)
        motivo = (lista.do_comando(lidos, comando, pasta, programas) or pecas.do_comando(lidos, pasta)
                  or intocavel.do_comando(lidos, programas) or kit.do_comando(lidos, pasta)
                  or neutra.do_comando(lidos))
    return motivo


def _da_chamada(ferramenta, entrada, pasta):
    if ferramenta == "Bash":
        comando = entrada.get("command") or ""
        return comando, do_comando(comando, pasta) if comando else None
    achado = intocavel.da_ferramenta(ferramenta, entrada, pasta)
    if achado is None and ferramenta in ("Edit", "Write"):
        achado = kit.da_escrita(ferramenta, entrada, pasta)
    return achado or (ferramenta, None)


def julgar(ferramenta, entrada, pasta):
    """(o que a mensagem mostra, o motivo ou None) de uma chamada, dentro do PRAZO. Passado o prazo, é DEMOROU, mesmo que um
    trecho engula o sinal; e o sinal se repete a cada segundo, para a guarda sair logo do trecho que o engoliu."""
    estourou, alvo, motivo = [], entrada.get("command") or ferramenta, None

    def passou(*_):
        estourou.append(True)
        raise PassouDoPrazo()

    signal.signal(signal.SIGALRM, passou)
    signal.setitimer(signal.ITIMER_REAL, PRAZO, 1)
    try:
        alvo, motivo = _da_chamada(ferramenta, entrada, pasta)
    except PassouDoPrazo:
        pass
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
    return alvo, DEMOROU if estourou else motivo


def hook():
    """O veredito do JSON do hook: 0 passa, 2 barra com a mensagem na saída de erro."""
    try:
        alvo, motivo = julgar(*adaptador.ler(sys.stdin.read()))
    except Exception as erro:
        sys.stderr.write(adaptador.falha(erro))
        return adaptador.BARRA
    if motivo is not None:
        sys.stderr.write(adaptador.bloqueio(motivo, alvo))
    return adaptador.codigo(motivo)


def explicar(comando, pasta):
    """Diz se o comando barra (com o motivo e o que fazer em vez disso) ou passa. Não roda o comando."""
    motivo = julgar("Bash", {"command": comando}, pasta)[1]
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
    tabelas = dados.carregar()
    divergencias = 0
    for sentido, comando, linha in lidos:
        if sentido == "L":
            continue
        motivo = do_comando(comando, pasta, tabelas)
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
