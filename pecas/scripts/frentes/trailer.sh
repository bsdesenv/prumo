#!/bin/sh
# O miolo do rodapé do commit (D21, item 16): grava `Plano:` e, com `devs` 2 ou mais, `Frente:` na
# mensagem do commit. Chamado pela casca frentes.sh, que passa o subcomando ("trailer") como
# primeiro argumento, e a casca pecas/hooks/frente-trailer chama o frentes.sh pelo commit-msg.
#
#   trailer <arquivo da mensagem>
#
# (1) lê o assunto (a primeira linha que não é comentário) e acha os `T-NNN` com fronteira à
#     esquerda: `CHAT-905`, chave de ticket de outro sistema, não é `T-905`; a fronteira só olha
#     para trás, porque uma à direita consumiria o separador e perderia o `T-906` de `T-905 T-906`.
#     Sem nenhum, sai 0 sem mexer.
# (2) para cada um, o `verificar-plano.sh --dados` dos planos da pasta (docs/plans e spec/features)
#     com `aberto sim` diz o plano, o `devs` e a frente (`<plano>` com devs 1, `<plano>.<n>` com 2
#     ou mais). `T-NNN` sem plano aberto não muda nada. `T-NNN` em mais de um plano aberto, ou de
#     frentes diferentes no mesmo assunto (um commit por tarefa), sai 1 e diz quais.
# (3) com frente gravada que vale (`frentes.sh frente`, item 3) diferente da do `T-NNN`, sai 1 com
#     `T-NNN é da frente X; esta pasta está na frente Y`. Sem frente gravada não recusa: a recusa
#     de arquivo é do `indice`.
# (4) grava `Plano: <plano>` e, com devs 2 ou mais, `Frente: <frente>` por
#     `git interpret-trailers --in-place --if-exists replace --if-missing add`: a mensagem refeita
#     (--amend) não duplica, e a mensagem do editor, com comentários, passa. Cada trailer sai
#     sozinho na linha, para o `git log --grep '^Frente: <id>$'` achá-lo.
# (5) sai 0. O miolo sai só 0 ou 1.
#
# Portabilidade (Linux e macOS): POSIX sh e awk, LC_ALL=C, sem `sed -i`, sem `readlink -f`, sem
# `mktemp` sem molde, caminhos físicos (`pwd -P`: no macOS /var é /private/var). A fonte da frente
# é o --dados do plano pelo `T-NNN`, e o registro da sessão só serve de conferência.
set -u
LC_ALL=C
export LC_ALL

AQUI=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
SCRIPTS=$(CDPATH= cd -- "$AQUI/.." && pwd -P)
VALIDADOR="$SCRIPTS/verificar-plano.sh"
FRENTES="$SCRIPTS/frentes.sh"
TMP=""
trap '[ -n "$TMP" ] && rm -rf "$TMP"' EXIT
trap 'exit 1' HUP INT TERM

sub=${1:-}
[ $# -gt 0 ] && shift
[ "$sub" = "trailer" ] || {
  echo "trailer.sh: só atende o subcomando trailer." >&2
  exit 1
}
if [ $# -ne 1 ] || [ ! -f "$1" ]; then
  echo "uso: frentes.sh trailer <arquivo da mensagem>" >&2
  exit 1
fi
MSG=$1
case $MSG in /*) ;; *) MSG="$(pwd -P)/$MSG" ;; esac

# (1) O assunto e os T-NNN. Sem nenhum, nada muda.
assunto=$(grep -v '^#' "$MSG" | sed -n '1p')
tarefas=$(printf '%s\n' "$assunto" | grep -oE '(^|[^[:alnum:]_-])T-[0-9]+' | grep -oE 'T-[0-9]+' | awk '!visto[$0]++')
[ -n "$tarefas" ] || exit 0

RAIZ=$(git rev-parse --show-toplevel 2> /dev/null) && RAIZ=$(CDPATH= cd -- "$RAIZ" && pwd -P) || exit 0
cd "$RAIZ" || exit 1
TMP=$(mktemp -d "${TMPDIR:-/tmp}/prumo-trailer.XXXXXX") || exit 1

# (2) Os planos abertos da pasta que têm o título de alguma das tarefas. O grep poupa o --dados dos
# planos que não citam nenhuma. Cada achado: <T-NNN> <plano> <frente> <com Frente: 1 ou 0>.
: > "$TMP/achados"
for t in $tarefas; do
  for f in docs/plans/*.md spec/features/*.md; do
    [ -f "$f" ] || continue
    grep -qE "^### $t( |\$)" "$f" || continue
    sh "$VALIDADOR" --dados "$f" > "$TMP/dados" 2> /dev/null || continue
    awk -F'\t' -v t="$t" -v f="$f" '
      $1 == "devs" { devs = $2 }
      $1 == "aberto" { aberto = $2 }
      $1 == "tarefa" && $2 == t { achou = 1; fr = $5 }
      END {
        if (aberto != "sim" || !achou) exit
        plano = f; sub(/^.*\//, "", plano); sub(/\.md$/, "", plano)
        if (devs + 0 >= 2 && fr ~ /^[0-9]+$/) print t "\t" plano "\t" plano "." fr "\t1"
        else print t "\t" plano "\t" plano "\t0"
      }' "$TMP/dados" >> "$TMP/achados"
  done
done
[ -s "$TMP/achados" ] || exit 0

# T-NNN em mais de um plano aberto.
dup=$(awk -F'\t' '{ n[$1]++; p[$1] = p[$1] (n[$1] > 1 ? ", " : "") $2 } END { for (t in n) if (n[t] > 1) print t ": " p[t] }' "$TMP/achados" | sed -n '1p')
if [ -n "$dup" ]; then
  echo "trailer: $dup está em mais de um plano aberto (<T-NNN>: planos). Um commit por tarefa; resolva o id repetido." >&2
  exit 1
fi

# Frentes diferentes no mesmo assunto.
lista=$(awk -F'\t' '{ s = s (s == "" ? "" : ", ") $1 " (frente " $3 ")" } END { print s }' "$TMP/achados")
distintas=$(awk -F'\t' '{ print $3 }' "$TMP/achados" | awk '!visto[$0]++' | awk 'END { print NR }')
if [ "$distintas" -gt 1 ]; then
  echo "trailer: o assunto tem T-NNN de frentes diferentes: $lista. Um commit por tarefa." >&2
  exit 1
fi
IFS='	' read -r tarefa plano frente com_frente < "$TMP/achados"

# (3) A frente gravada que vale, conferida contra a do T-NNN.
if [ -f "$FRENTES" ]; then
  gravada=$(sh "$FRENTES" frente 2> /dev/null | sed -n 's/^frente:[ ]*//p' | sed -n '1p')
  if [ -n "$gravada" ] && [ "$gravada" != "$frente" ]; then
    echo "$tarefa é da frente $frente; esta pasta está na frente $gravada" >&2
    exit 1
  fi
fi

# (4) Grava. Cada trailer sozinho na linha; replace evita duplicar no --amend.
if [ "$com_frente" = 1 ]; then
  git interpret-trailers --in-place --if-exists replace --if-missing add \
    --trailer "Plano: $plano" --trailer "Frente: $frente" "$MSG" || exit 1
else
  git interpret-trailers --in-place --if-exists replace --if-missing add \
    --trailer "Plano: $plano" "$MSG" || exit 1
fi
exit 0
