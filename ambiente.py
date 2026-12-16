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
from instalador.ambiente import local as L  # noqa: E402
from instalador.ambiente import sobreposto as S  # noqa: E402
from instalador.ambiente.clonar import AmbienteClonar  # noqa: E402
from instalador.ambiente.contrato import ContratoAmbiente as C  # noqa: E402
from instalador.ambiente.troca import AmbienteTroca  # noqa: E402

SUBCOMANDOS = ("iniciar", "clonar", "estado", "salvar", "enviar", "receber", "remoto")
USO = ("uso: prumo ambiente iniciar | clonar <url> | estado | salvar | enviar [--aceitar] | receber | "
       "remoto <url>")


def _forma_ok(cmd, resto):
    """Se os argumentos depois do subcomando são os que ele aceita."""
    if cmd in ("iniciar", "estado", "salvar", "receber"):
        return not resto
    if cmd in ("clonar", "remoto"):
        return len(resto) == 1
    return resto in ([], ["--aceitar"])  # enviar


def despachar(argv, projeto):
    """Manda o subcomando à função dele e devolve o código. argv são os argumentos depois de `prumo ambiente`."""
    cmd, resto = (argv[0], argv[1:]) if argv else ("", [])
    if cmd not in SUBCOMANDOS or not _forma_ok(cmd, resto):
        print(USO, file=sys.stderr)
        return C.SAIDA_USO
    try:
        if cmd in ("iniciar", "salvar", "estado", "remoto"):
            return L.main([cmd, *resto], projeto=projeto)
        if cmd == "clonar":
            return AmbienteClonar.clonar(projeto, resto[0])
        if cmd == "enviar":
            return AmbienteTroca.enviar(projeto, aceitar=bool(resto))
        return AmbienteTroca.receber(projeto)
    except (S.ErroSobreposto, D.ErroDestinos) as erro:
        print(f"recusado: {erro}")
        return C.SAIDA_RECUSADO


def main(argv):
    return despachar(argv, os.path.realpath(os.getcwd()))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
