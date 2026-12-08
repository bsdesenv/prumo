#!/bin/sh
# Dono de um arquivo (D3): de qual plano, tarefa e frente é o arquivo.
# Chamado pela casca frentes.sh, que passa o subcomando ("dono") como primeiro argumento.
#
#   dono <arquivo>   imprime "<plano> <T-NNN> <frente>" e sai 0; "compartilhado" e sai 3;
#                    "sem dono" e sai 1. A frente é a do item 2 de ## Contratos: <plano> com
#                    devs 1 e <plano>.<n> com 2 ou mais.
#
# Lê `verificar-plano.sh --donos` das duas pastas de plano (docs/plans e spec/features): só o
# arquivo de tarefa não concluída de plano em execução tem dono, e o do próprio plano nunca.
# O caminho vale a partir da raiz do checkout; relativo, a partir de quem chamou.
#
# Portabilidade (Linux e macOS): POSIX sh e awk, LC_ALL=C, sem `readlink -f`, caminhos físicos.
set -u
LC_ALL=C
export LC_ALL

AQUI=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
SCRIPTS=$(CDPATH= cd -- "$AQUI/.." && pwd -P)
VALIDADOR="$SCRIPTS/verificar-plano.sh"

sub=${1:-}
[ $# -gt 0 ] && shift
[ "$sub" = "dono" ] || {
  echo "dono.sh: só atende o subcomando dono." >&2
  exit 2
}
if [ $# -ne 1 ] || [ -z "$1" ]; then
  echo "uso: frentes.sh dono <arquivo>" >&2
  exit 2
fi

RAIZ=$(git rev-parse --show-toplevel 2> /dev/null) && RAIZ=$(CDPATH= cd -- "$RAIZ" && pwd -P) || RAIZ=$(pwd -P)

# O caminho do argumento a partir da raiz: absoluto como veio, relativo contra o cwd, e então sem
# `.`, `..` e barras repetidas.
arq=$1
case $arq in
  /*) ;;
  *) arq="$(pwd -P)/$arq" ;;
esac
arq=$(printf '%s\n' "$arq" | awk '{
  n = split($0, a, "/"); m = 0
  for (i = 1; i <= n; i++) {
    if (a[i] == "" || a[i] == ".") continue
    if (a[i] == "..") { if (m > 0) m--; continue }
    m++; b[m] = a[i]
  }
  out = ""
  for (i = 1; i <= m; i++) out = out "/" b[i]
  print out
}')
case $arq in
  "$RAIZ"/*) arq=${arq#"$RAIZ"/} ;;
esac

donos=""
for d in docs/plans spec/features; do
  [ -d "$RAIZ/$d" ] || continue
  donos="$donos$(sh "$VALIDADOR" --donos "$RAIZ/$d" 2> /dev/null)
"
done

achou=$(printf '%s\n' "$donos" | awk -F'\t' -v a="$arq" '
  $1 == a {
    if ($2 == "compartilhado") comp = 1
    else if (!n) {
      # O validador já imprime a frente completa (<plano>.<n>); com devs 1 vem "-" e a frente é o plano.
      f = $4
      if ($4 ~ /^[0-9]+$/) f = $2 "." $4
      else if ($4 == "" || $4 == "-") f = $2
      linha = $2 " " $3 " " f
      n = 1
    }
  }
  END {
    if (comp) print "compartilhado"
    else if (n) print linha
  }')

case $achou in
  "") echo "sem dono"; exit 1 ;;
  compartilhado) echo "compartilhado"; exit 3 ;;
  *) echo "$achou"; exit 0 ;;
esac
