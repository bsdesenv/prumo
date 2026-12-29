#!/usr/bin/env python3
"""prumo painel: a entrada do comando, na raiz do kit, como a dos outros. O miolo é instalador/painel/comando.py.

Uso (numa pasta do projeto, pelo prumo): prumo painel [tela] [opções]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))  # o instalador/ é do kit, mesmo por link
from instalador.painel import comando  # noqa: E402

if __name__ == "__main__":
    sys.exit(comando.principal(sys.argv[1:]))
