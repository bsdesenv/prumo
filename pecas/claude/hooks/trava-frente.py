#!/usr/bin/env python3
"""Lançador da trava-frente: hook PreToolUse das ferramentas de escrita e do Bash no Claude Code.

A regra mora em prumo_frente/regra.py, na pasta deste arquivo. O lançador repassa a entrada e a
saída dela, e só repassa 0 ou 2: qualquer outra saída, erro ou falha do próprio lançador barra com 2,
porque trava que libera quando falha parece cobertura.

Sem o regra.py, o lançador cala só de dentro do kit (a pasta termina em pecas/claude/hooks): sai 0,
sem nada no stdout nem no stderr, porque aviso de hook só sai no Stop. Num projeto instalado
(.claude/hooks), sai 2 com o comando que reinstala o miolo.
"""

import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
MIOLO = os.path.join(AQUI, "prumo_frente", "regra.py")
DENTRO_DO_KIT = AQUI.replace(os.sep, "/").endswith("pecas/claude/hooks")
SEM_MIOLO = ("prumo: o miolo da trava-frente não está instalado em .claude/hooks/prumo_frente/regra.py."
             " Para usar a trava neste projeto, rode npx @bsdesenv/prumo instalar.")


def main():
    if not os.path.isfile(MIOLO):
        if DENTRO_DO_KIT:
            return 0
        sys.stderr.write(SEM_MIOLO + "\n")
        return 2
    entrada = sys.stdin.buffer.read()
    p = subprocess.run([sys.executable, "-B", MIOLO], input=entrada, capture_output=True)
    if p.returncode not in (0, 2):
        sys.stderr.write(f"trava-frente: o miolo saiu com {p.returncode}, e a trava só repassa 0 ou 2;"
                         " a chamada fica barrada.\n")
        return 2
    sys.stdout.buffer.write(p.stdout)
    sys.stderr.buffer.write(p.stderr)
    return p.returncode


try:
    codigo = main()
except Exception as erro:
    sys.stderr.write(f"trava-frente: a trava falhou ({type(erro).__name__}: {erro}) e a chamada fica barrada;"
                     " rodar o harness dela e levar a correção ao prumo.\n")
    codigo = 2
sys.exit(codigo)
