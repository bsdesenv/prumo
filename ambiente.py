#!/usr/bin/env python3
"""prumo ambiente: a entrada do comando do sobreposto, na raiz do kit, como a dos outros comandos.

Sete subcomandos: iniciar, clonar, estado, salvar, enviar, receber e remoto. Esta entrada só confere a forma
dos argumentos e manda cada um à função do seu módulo em instalador/ambiente/. Não tem regra própria.

Uso (da raiz do projeto, pelo prumo): prumo ambiente <subcomando> [argumentos]
Saídas, do contrato: 0 feito, ou nada a fazer; 1 recusado, com o motivo; 2 uso inválido; 3 o outro lado
andou; 4 o servidor não respondeu.
"""

import os
import sys

KIT = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, KIT)  # o instalador/ é do kit, mesmo quando o script é chamado por link
from instalador import destinos as D  # noqa: E402
from instalador import problemas as P  # noqa: E402
from instalador.ambiente import local as L  # noqa: E402
from instalador.ambiente import sobreposto as S  # noqa: E402
from instalador.ambiente.clonar import AmbienteClonar  # noqa: E402
from instalador.ambiente.contrato import ContratoAmbiente as C  # noqa: E402
from instalador.ambiente.troca import AmbienteTroca  # noqa: E402
from instalador.ambiente.varredura import endereco_colado  # noqa: E402

SUBCOMANDOS = ("iniciar", "clonar", "estado", "salvar", "enviar", "receber", "remoto")
USO = (f"uso: {P.AMBIENTE} iniciar | clonar <url> | estado | salvar | enviar [--aceitar] | receber | "
       "remoto <url>")


AJUDA = f"""Uso: {P.NPX} ambiente <ação>

Guarda o ambiente de IA deste projeto num repositório à parte,
fora do código.
Rode os comandos na raiz do projeto.

  iniciar             cria o repositório do ambiente e liga o projeto a ele.
  clonar <url>        traz o ambiente de um servidor, num segundo computador.
                      Num terminal, o caminho é o instalar do prumo: escolha
                      "Usar o ambiente da equipe".
  estado              mostra a ligação, o servidor, o que falta salvar ou
                      enviar, e o próximo passo.
  salvar              grava no repositório as mudanças dos arquivos do
                      ambiente.
  enviar [--aceitar]  leva ao servidor o que já foi salvo. Antes, procura
                      segredos e termos proibidos. --aceitar deixa passar um
                      achado, só num terminal e com a sua confirmação.
  receber [--desistir]
                      traz do servidor o que chegou lá, sem enviar nada, e junta
                      com o que você mudou. --desistir volta atrás uma junção
                      não terminada.
  remoto <url>        escolhe o servidor do ambiente, com aviso e a sua
                      confirmação num terminal."""


def _forma_ok(cmd, resto):
    """Se os argumentos depois do subcomando são os que ele aceita."""
    if cmd in ("iniciar", "estado", "salvar"):
        return not resto
    if cmd == "receber":
        return resto in ([], ["--desistir"])
    if cmd in ("clonar", "remoto"):
        return len(resto) == 1
    return resto in ([], ["--aceitar"])  # enviar


def _por_terminar(projeto):
    import instalar  # só quando a mensagem da equipe pode sair: o instalador inteiro não se carrega à toa
    return instalar.por_terminar(projeto)


def despachar(argv, projeto):
    """Manda o subcomando à função dele e devolve o código. argv são os argumentos depois de `prumo ambiente`."""
    cmd, resto = (argv[0], argv[1:]) if argv else ("", [])
    if cmd in ("--help", "-h") or resto in (["--help"], ["-h"]):
        print(AJUDA)
        return C.SAIDA_FEITO
    if cmd not in SUBCOMANDOS or not _forma_ok(cmd, resto):
        print(USO, file=sys.stderr)
        return C.SAIDA_USO
    if cmd == "remoto":  # o clonar tira as aspas e o `git clone` por dentro dele
        resto = [endereco_colado(resto[0])]
    try:
        if cmd in ("iniciar", "salvar", "estado", "remoto"):
            return L.main([cmd, *resto], projeto=projeto, por_terminar=lambda: _por_terminar(projeto))
        if cmd == "clonar":
            return AmbienteClonar.clonar(projeto, resto[0])
        if cmd == "enviar":
            return AmbienteTroca.enviar(projeto, aceitar=bool(resto), por_terminar=lambda: _por_terminar(projeto))
        return AmbienteTroca.desistir(projeto) if resto else AmbienteTroca.receber(projeto)
    except (S.ErroSobreposto, D.ErroDestinos) as erro:
        print(f"recusado: {erro}")
        return C.SAIDA_RECUSADO


def main(argv):
    return despachar(argv, os.path.realpath(os.getcwd()))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
