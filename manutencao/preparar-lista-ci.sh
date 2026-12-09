#!/bin/sh
# Preparo da lista de termos no CI: lê o segredo PRUMO_TERMOS, grava a lista num arquivo fora do
# repositório e a aponta em `git config --global prumo.termos`, para a trava rodar com ela. Cada linha
# útil sai mascarada (::add-mask::) antes de qualquer outra saída, para o log não mostrar termo. Sem o
# segredo, ou fora do CI, sai 1: sem a lista não se publica.
#
# Uso, no passo do CI que tem env PRUMO_TERMOS: ${{ secrets.PRUMO_TERMOS }}:
#   sh manutencao/preparar-lista-ci.sh

set -u
umask 077

[ "${GITHUB_ACTIONS:-}" = true ] && [ -n "${PRUMO_TERMOS:-}" ] || { printf 'preparar-lista-ci: segredo PRUMO_TERMOS ausente; sem a lista não se publica\n' >&2; exit 1; }

arq="${RUNNER_TEMP:-${TMPDIR:-/tmp}}/prumo-termos"
printf '%s\n' "$PRUMO_TERMOS" > "$arq" || { printf 'preparar-lista-ci: não gravou o arquivo da lista\n' >&2; exit 1; }

N=0
while IFS= read -r linha; do
  case "$linha" in ''|'#'*) continue ;; esac
  printf '::add-mask::%s\n' "$linha"
  N=$((N + 1))
done < "$arq"

git config --global prumo.termos "$arq" || { printf 'preparar-lista-ci: não gravou prumo.termos na configuração global\n' >&2; exit 1; }
printf 'preparar-lista-ci: lista pronta, %s linhas\n' "$N"
