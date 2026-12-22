#!/bin/sh
# As demonstrações do site (a trava, o commit barrado, o portão de entrega, o plano e o instalador)
# são saída real das peças, gravada pelo manutencao/gerar-demonstracoes.py. Este harness roda os mesmos
# cenários e sai 1 se a página mostrar uma saída que as peças já não imprimem: mudou a mensagem de uma
# peça, regere o site no mesmo commit.
#
# Uso (de qualquer diretório): sh tests/site.test.sh
cd "$(dirname "$0")/.." || exit 1
python3 manutencao/gerar-demonstracoes.py --conferir
