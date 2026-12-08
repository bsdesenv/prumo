#!/bin/sh
# Move as exceções de termo do arquivo público para a lista privada de termos (git config prumo.termos),
# como `permitido:<linha>`, e as tira do público. Exceção de termo é a linha `<glob>:<ERE>` que a camada de
# termos casa (grep -qiE -f, o mesmo teste da trava); as de padrão, os comentários e as linhas vazias ficam
# no arquivo, na ordem. Imprime só as contagens, nunca linha de exceção nem de termo. Rodado de novo, move 0.
#
# Uso: sh manutencao/mover-excecoes-de-termo.sh [ARQUIVO]
#   ARQUIVO padrão: verificar-generico.permitidos na raiz do kit.

set -u

falhar() {
  printf 'mover-excecoes-de-termo: %s\n' "$1" >&2
  exit 2
}

KIT=$(cd "$(dirname "$0")/.." && pwd)
publico=${1:-$KIT/verificar-generico.permitidos}
novo=
tmp=$(mktemp -d) || falhar 'sem pasta temporária'
trap 'rm -rf "$tmp"; [ -z "$novo" ] || rm -f "$novo"' EXIT

lista=$(git config --type=path --get prumo.termos 2>/dev/null)
if [ -z "$lista" ] || [ ! -f "$lista" ] || [ ! -r "$lista" ]; then
  falhar 'sem a lista de termos; pare e peça ao dono para configurar (git config --global prumo.termos <arquivo>)'
fi
grep -v -e '^[[:space:]]*#' -e '^[[:space:]]*$' -e '^[[:space:]]*permitido:' "$lista" > "$tmp/termos"
[ -s "$tmp/termos" ] || falhar 'sem a lista de termos; pare e peça ao dono para configurar (git config --global prumo.termos <arquivo>)'
[ -f "$publico" ] && [ -r "$publico" ] || falhar "o arquivo público não existe ou não se lê: $publico"

: > "$tmp/ficam"
: > "$tmp/mover"
movidas=0
mantidas=0
while IFS= read -r linha || [ -n "$linha" ]; do
  aparado=$(printf '%s\n' "$linha" | sed 's/^[[:space:]]*//')
  case $aparado in
    ''|'#'*)
      printf '%s\n' "$linha" >> "$tmp/ficam"
      continue ;;
  esac
  printf '%s\n' "$linha" | grep -qiE -f "$tmp/termos" 2> /dev/null
  st=$?
  [ "$st" -le 1 ] || falhar 'a lista de termos não compila como ERE'
  if [ "$st" -eq 0 ]; then
    printf '%s\n' "$linha" >> "$tmp/mover"
    movidas=$((movidas + 1))
  else
    printf '%s\n' "$linha" >> "$tmp/ficam"
    mantidas=$((mantidas + 1))
  fi
done < "$publico"

if [ "$movidas" -gt 0 ]; then
  if [ -s "$lista" ] && [ -n "$(tail -c 1 "$lista")" ]; then
    printf '\n' >> "$lista"
  fi
  while IFS= read -r linha; do
    entrada="permitido:$linha"
    grep -qxF -e "$entrada" "$lista" || printf '%s\n' "$entrada" >> "$lista"
  done < "$tmp/mover"
  novo="$publico.$$.novo"
  cat "$tmp/ficam" > "$novo" && mv "$novo" "$publico" || falhar 'não se regravou o arquivo público'
  novo=
fi

printf 'mover-excecoes-de-termo: movidas %s, mantidas %s\n' "$movidas" "$mantidas"
