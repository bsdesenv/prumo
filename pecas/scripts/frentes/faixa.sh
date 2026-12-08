#!/bin/sh
# A faixa não enviada (D13, AC-924): os commits que ainda não subiram, contra a frente da sessão.
# Chamado pela casca frentes.sh, que passa o subcomando ("faixa") como primeiro argumento.
#
#   faixa   faz `git fetch` da branch de integração e confere os arquivos dos commits de
#           `HEAD --not origin/<integracao>` (a branch da linha `integracao:` do convencoes.md,
#           ou `desenv` sem a linha; nunca `@{u}` nem a branch local) com a regra e as mensagens
#           do `indice` (indice.sh, que este módulo carrega). Sai 0 em silêncio quando nenhum
#           arquivo é de outra frente aberta, e 1 com uma linha por arquivo.
#
# Com um dev só (uma frente em execução, ou nenhuma gravada) sai 0 em silêncio antes do fetch: não
# há outra frente a conferir e nem se pede a ref. Com duas ou mais, a ref `origin/<integracao>`
# que não existe depois do fetch sai 1 com `escreva integracao: no convencoes.md`. O commit que o
# `--no-verify` deixou passar no pre-commit é pego aqui. Commit de merge não traz arquivo próprio:
# o `git log` o mostra sem diff, e o que ele integrou entra pelos commits da faixa.
#
# Portabilidade (Linux e macOS): POSIX sh e awk, LC_ALL=C, sem `mktemp` sem molde, caminhos
# físicos, nomes lidos com `-z`, e a rede só no `git fetch` (sem prompt: GIT_TERMINAL_PROMPT=0).
set -u
AQUI=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
PRUMO_INDICE_BIBLIOTECA=1
export PRUMO_INDICE_BIBLIOTECA
# shellcheck source=indice.sh
. "$AQUI/indice.sh"

sub=${1:-}
[ $# -gt 0 ] && shift
[ "$sub" = "faixa" ] || {
  echo "faixa.sh: só atende o subcomando faixa." >&2
  exit 2
}
[ $# -eq 0 ] || {
  echo "uso: frentes.sh faixa" >&2
  exit 2
}

preparar
ler_donos || exit 0
frente_da_sessao
so_a_propria && exit 0

GIT_TERMINAL_PROMPT=0 git -C "$RAIZ" fetch -q origin "$INTEG" > /dev/null 2>&1 < /dev/null || true
REF="refs/remotes/origin/$INTEG"
git -C "$RAIZ" rev-parse -q --verify "$REF^{commit}" > /dev/null 2>&1 || {
  echo "escreva integracao: no convencoes.md" >&2
  exit 1
}

git -C "$RAIZ" log --format= --name-only --no-renames --diff-filter=ACMRD -z HEAD --not "$REF" 2> /dev/null \
  | tr '\0' '\n' | sort -u > "$TMP/lista"
conferir "$TMP/lista" commit || exit 1
exit 0
