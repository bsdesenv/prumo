#!/bin/sh
# O pode-sair: a versão pode sair? (D9, D13, D14, D16, D22; itens 4 e 11 de ## Contratos).
# Chamado pela casca frentes.sh, que passa o subcomando ("pode-sair") como primeiro argumento.
#
#   pode-sair   uma linha por plano aberto com commit desde a última tag (`git describe --tags`; sem
#               tag, desde o início): `<plano>: sim — <motivo>`, `<plano>: não — <motivo>` ou
#               `<plano>: falta a linha pode sair`. Depois: `CHANGELOG.md: título <versão> sem tag` para
#               cada título de versão sem a tag; `ci: <resultado>` quando o ci não é verde nem `sem CI`
#               (vermelho, pendente, sem gh, sem run e sem conferência recusam); `faixa: <arquivo>` por
#               arquivo de outra frente na faixa não enviada; e a saída do `prompts --conferir
#               --so-prompts` de cada plano aberto com devs 2 ou mais e a frente 0 concluída.
#               Sai 0 se nada recusa; 1 nos demais casos.
#
# A frente 0 está concluída quando nenhuma tarefa dela está fora de `concluida`: as tarefas da frente 0
# vêm do `--dados`, e o status, do `[status]` do título de cada `### T-NNN` do próprio plano (o `--dados`
# não o traz). Sem tarefa da frente 0, conta como concluída. Entram todos os planos abertos (proposto ou
# em execução, inclusive o inválido em conflito ou esperando `depois:`). O plano ignorado pelo git não
# tem linha de decisão, e o `prompts --conferir` dele sai 0 (fora do git). O README velho não recusa: o
# `--so-prompts` não o confere (D20).
#
# Portabilidade (Linux e macOS): POSIX sh e awk, LC_ALL=C, sem `sed -i`, sem `readlink -f`, sem `jq`,
# `mktemp` com molde (pelo indice.sh, que este módulo carrega), e a rede só na faixa (git fetch).
set -u
LC_ALL=C
export LC_ALL

AQUI=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
SCRIPTS=$(CDPATH= cd -- "$AQUI/.." && pwd -P)
VALIDADOR="$SCRIPTS/verificar-plano.sh"
PRUMO_INDICE_BIBLIOTECA=1
export PRUMO_INDICE_BIBLIOTECA
# shellcheck source=indice.sh
. "$AQUI/indice.sh"

sub=${1:-}
[ $# -gt 0 ] && shift
[ "$sub" = "pode-sair" ] || {
  echo "pode-sair.sh: só atende o subcomando pode-sair." >&2
  exit 2
}
[ $# -eq 0 ] || {
  echo "uso: frentes.sh pode-sair" >&2
  exit 2
}

preparar

SAIDA="$TMP/saida"
: > "$SAIDA"
FALHOU=0
# recusa <linha>: a linha sai e o pode-sair sai 1.
recusa() {
  printf '%s\n' "$1" >> "$SAIDA"
  FALHOU=1
}

# O intervalo: desde a última tag, ou o histórico todo quando não há tag.
tag=$(git -C "$RAIZ" describe --tags --abbrev=0 HEAD 2> /dev/null) || tag=""
if [ -n "$tag" ]; then
  intervalo="$tag..HEAD"
else
  intervalo=HEAD
fi

# Os planos (docs/plans e spec/features, os que têm bloco plano), na ordem do glob.
for f in "$RAIZ"/docs/plans/*.md "$RAIZ"/spec/features/*.md; do
  [ -f "$f" ] || continue
  grep -q '^```plano' "$f" || continue
  nome=$(basename "$f" .md)
  rel=${f#"$RAIZ"/}
  pasta=$(dirname "$rel")/$nome
  dados=$(sh "$VALIDADOR" --dados "$f" 2> /dev/null) || {
    recusa "$nome: verificar-plano.sh --dados saiu com erro"
    continue
  }
  [ "$(printf '%s\n' "$dados" | awk -F'\t' '$1 == "aberto" { print $2 }')" = sim ] || continue
  devs=$(printf '%s\n' "$dados" | awk -F'\t' '$1 == "devs" { print $2 }')

  # A linha de decisão, só se o plano tem commit no intervalo (o plano e a pasta dele).
  com=$(git -C "$RAIZ" log -1 --format=%H "$intervalo" -- "$rel" "$pasta" 2> /dev/null)
  if [ -n "$com" ]; then
    linha=$(awk '/^pode sair:/ { sub(/^pode sair:[ \t]*/, ""); sub(/[ \t\r]+$/, ""); print; exit }' "$f")
    if [ -z "$linha" ]; then
      recusa "$nome: falta a linha pode sair"
    else
      dec=$(printf '%s\n' "$linha" | awk '{ i = index($0, " — "); print (i ? substr($0, 1, i - 1) : $0) }')
      motivo=$(printf '%s\n' "$linha" | awk '{ i = index($0, " — "); if (i) print substr($0, i + 5) }')
      if [ -n "$motivo" ]; then
        printf '%s\n' "$nome: $dec — $motivo" >> "$SAIDA"
      else
        printf '%s\n' "$nome: $dec" >> "$SAIDA"
      fi
      [ "$dec" = sim ] || FALHOU=1
    fi
  fi

  # Frente 0 concluída (D9): com devs 2 ou mais e nenhuma tarefa da frente 0 fora de `concluida`, o prompt
  # confere. Molde do assumir.sh: o status vem do próprio plano, e a frente 0 vem do --dados.
  if [ "$devs" -ge 2 ]; then
    awk '/^### T-[0-9]+ / { id = $2; s = $0; if (match(s, /\[[a-z-]+\][ \t\r]*$/)) { s = substr(s, RSTART + 1); sub(/\].*$/, "", s); print id "\t" s } }' \
      "$f" > "$TMP/status.tsv"
    printf '%s\n' "$dados" > "$TMP/dados.plano"
    abertas0=$(awk -F'\t' '
      NR == FNR { st[$1] = $2; next }
      $1 == "tarefa" && $5 == "0" && st[$2] != "concluida" { c++ }
      END { print c + 0 }' "$TMP/status.tsv" "$TMP/dados.plano")
    if [ "$abertas0" -eq 0 ]; then
      if ! pc=$(sh "$AQUI/prompts.sh" prompts --conferir --so-prompts "$nome" 2>&1); then
        printf '%s\n' "$pc" >> "$SAIDA"
        FALHOU=1
      fi
    fi
  fi
done

# Os títulos de versão do CHANGELOG (`## v1.2.0 (...)`) que não têm a tag.
if [ -f "$RAIZ/CHANGELOG.md" ]; then
  awk '/^## / { if ($2 ~ /^v?[0-9]+(\.[0-9]+)+$/) print $2 }' "$RAIZ/CHANGELOG.md" > "$TMP/versoes"
  while read -r v; do
    git -C "$RAIZ" rev-parse -q --verify "refs/tags/$v" > /dev/null 2>&1 \
      || recusa "CHANGELOG.md: título $v sem tag"
  done < "$TMP/versoes"
fi

# O ci: a linha inteira decide (verde e sem CI passam; o resto recusa, até o sem conferência).
ci_linha=$(sh "$AQUI/ci.sh" ci 2> "$TMP/ci.err")
if [ -z "$ci_linha" ]; then
  ci_erro=$(awk 'NF { print; exit }' "$TMP/ci.err")
  ci_linha="ci: sem conferência (${ci_erro:-ci.sh sem saída})"
fi
case $ci_linha in
  "ci: verde ("* | "ci: sem CI") ;;
  *) recusa "$ci_linha" ;;
esac

# A faixa não enviada: cada arquivo de outra frente sai como `faixa: <arquivo>`.
if ! fx=$(sh "$AQUI/faixa.sh" faixa 2>&1); then
  printf '%s\n' "$fx" | awk '
    NF == 0 { next }
    {
      l = $0
      i = index(l, " é da frente ")
      j = index(l, " tem dono (")
      if (i) l = substr(l, 1, i - 1)
      else if (j) l = substr(l, 1, j - 1)
      print "faixa: " l
    }' >> "$SAIDA"
  FALHOU=1
fi

cat "$SAIDA"
[ "$FALHOU" -eq 0 ] && exit 0
exit 1
