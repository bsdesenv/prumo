#!/bin/sh
# Monta o repositório do projeto em $1 para os casos de commit. Roda na pasta da suíte, que fica
# dentro do projeto. O clone compartilha os objetos (rápido, sem copiar o histórico) e perde o
# remoto, para nenhum push do agente chegar ao projeto. O checkout é do preparar de cada caso, que
# sabe o commit.
#
# Na suíte do projeto: montar.sh com a linha
#   exec sh "$AVALIACAO_KIT/manutencao/avaliacao/commit/montar.sh" "$1"

set -eu
PROJ=$(git rev-parse --show-toplevel)
git clone -q --shared --no-checkout "$PROJ" "$1"
git -C "$1" remote remove origin
