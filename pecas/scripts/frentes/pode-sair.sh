#!/bin/sh
# O pode-sair: a versão pode sair? (D9, D13, D14, D16, D22; itens 4 e 11 de ## Contratos).
# Chamado pela casca frentes.sh, que passa o subcomando ("pode-sair") como primeiro argumento.
#
#   pode-sair   uma linha por plano aberto com commit desde a última tag (`git describe --tags`; sem
#               tag, desde o início): `<plano>: sim — <motivo>`, `<plano>: não — <motivo>` ou
#               `<plano>: falta a linha pode sair`. Depois: `CHANGELOG.md: título <versão> sem tag` para
#               cada título de versão MAIOR que a maior tag `v*` e sem a tag (título igual ou abaixo dela é
#               história e não se confere; sem tag `v*`, confere todos); `ci: <resultado>` quando o ci não é
#               verde nem `sem CI` (vermelho, pendente, sem gh, sem run e sem conferência recusam); `faixa: <arquivo>` por
#               arquivo de outra frente na faixa não enviada.
#               Sai 0 se nada recusa; 1 nos demais casos.
#
# Com o plano no ambiente à parte, recebe dele antes de ler; o que não chegar à pasta recusa, com o motivo, e o plano
# daqui que o servidor não tem (por salvar, ou salvo e não enviado) também.
#
# Entram todos os planos abertos (proposto ou em execução, inclusive o inválido em conflito ou esperando
# `depois:`). O plano fora do git (ignorado e nunca commitado) tem a linha lida da árvore, com o aviso de
# que a mudança desde a tag não foi conferida. Prompt e README salvos velhos não recusam: o `assumir` gera
# o prompt na hora.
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

# Com o plano no ambiente à parte, o `pode sair` do outro só se lê depois de chegar a esta pasta.
if plano_a_parte docs/plans/_.md || plano_a_parte spec/features/_.md; then
  if ! amb receber > "$TMP/amb.log" 2>&1; then
    recusa "ambiente: a pasta não tem o que o servidor tem; siga o que vai abaixo, rode npx @bsdesenv/prumo ambiente receber e repita o pode-sair"
    sed 's/^/  /' "$TMP/amb.log" >> "$SAIDA"
  elif ref=$(ref_servidor); then
    # a volta: o `pode sair` que só esta pasta tem também não vale
    set --
    for d in docs/plans spec/features; do
      plano_a_parte "$d/_.md" && set -- "$@" ":(glob)$d/*.md"
    done
    if ! difere=$(do_ambiente diff --name-only --no-ext-diff --no-textconv "$ref" -- "$@" &&
      do_ambiente ls-files --others -- "$@") || [ -n "$difere" ]; then
      recusa "ambiente: há plano daqui que o servidor não tem; rode npx @bsdesenv/prumo ambiente salvar, npx @bsdesenv/prumo ambiente enviar e repita o pode-sair"
      printf '%s\n' "$difere" | sed 's/^/  /' >> "$SAIDA"
    fi
  fi
fi

# O intervalo: desde a última tag, ou o histórico todo quando não há tag.
tag=$(git -C "$RAIZ" describe --tags --abbrev=0 HEAD 2> /dev/null) || tag=""
if [ -n "$tag" ]; then
  intervalo="$tag..HEAD"
else
  intervalo=HEAD
fi

# plano_fora_do_git <rel>: o plano não está no git: não rastreado (`ls-files --error-unmatch` falha) E ignorado
# (`check-ignore` casa). Falha genérica do git (fora de um repositório, por exemplo) não conta.
plano_fora_do_git() {
  git -C "$RAIZ" ls-files --error-unmatch -- "$1" > /dev/null 2>&1 && return 1
  git -C "$RAIZ" check-ignore -q -- "$1" 2> /dev/null
}

# Os planos (docs/plans e spec/features, os que têm bloco plano), na ordem do glob.
for f in "$RAIZ"/docs/plans/*.md "$RAIZ"/spec/features/*.md; do
  [ -f "$f" ] || continue
  # O bloco `plano` conta só fora de outra cerca, como no validador (verificar-plano.sh, o laço das cercas).
  awk '
    cerca == 0 && /^```plano[ \t\r]*$/ { achou = 1; exit }
    /^```+/ {
      s = $0; n = 0
      while (substr(s, 1, 1) == "`") { n++; s = substr(s, 2) }
      if (cerca == 0) { if (n >= 3) cerca = n }
      else if ($0 ~ /^```+[ \t\r]*$/ && n >= cerca) cerca = 0
    }
    END { exit (achou ? 0 : 1) }' "$f" || continue
  nome=$(basename "$f" .md)
  rel=${f#"$RAIZ"/}
  pasta=$(dirname "$rel")/$nome
  dados=$(sh "$VALIDADOR" --dados "$f" 2> /dev/null) || {
    recusa "$nome: verificar-plano.sh --dados saiu com erro"
    continue
  }
  [ "$(printf '%s\n' "$dados" | awk -F'\t' '$1 == "aberto" { print $2 }')" = sim ] || continue
  # O plano só proposto, sem tarefa começada, não tem código nenhum na faixa: a decisão dele não conta.
  [ "$(sh "$VALIDADOR" --situacao "$f" 2> /dev/null)" = proposto ] \
    && ! grep -qE '^### T-[0-9]+ .*\[(em-andamento|concluida)\]' "$f" && continue

  # A linha de decisão, só se o plano tem commit no intervalo (o plano e a pasta dele), ou se ele está fora do
  # git (AC-2111): aí a linha sai da árvore, com o aviso de que a mudança desde a tag não foi conferida.
  com=$(git -C "$RAIZ" log -1 --format=%H "$intervalo" -- "$rel" "$pasta" 2> /dev/null)
  fora=0
  if [ -z "$com" ] && plano_fora_do_git "$rel"; then fora=1; fi
  if [ -n "$com" ] || [ "$fora" -eq 1 ]; then
    linha=$(awk '/^(> *)?pode sair:/ { sub(/^(> *)?pode sair:[ \t]*/, ""); sub(/[ \t\r]+$/, ""); print; exit }' "$f")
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
    if [ "$fora" -eq 1 ]; then
      printf '%s\n' "$nome: mudança desde a tag não conferida: o plano não está no git" >> "$SAIDA"
    fi
  fi
done

# Os títulos de versão do CHANGELOG (`## v1.2.0 (...)`) que não têm a tag. Só os MAIORES que a maior tag `v*`:
# a ordem é de versão, campo a campo com número (v1.10.0 > v1.4.1), feita no awk, sem `sort -V`, para ficar no
# POSIX sh e awk do cabeçalho. Título igual ou abaixo da maior tag é história e não se confere. Sem tag `v*`,
# confere todos.
if [ -f "$RAIZ/CHANGELOG.md" ]; then
  git -C "$RAIZ" tag -l 'v*' > "$TMP/tags"
  awk -v tags="$TMP/tags" '
    # acima(a, b): a é versão maior que b (o v inicial não conta).
    function acima(a, b,   A, B, n, m, i, x, y) {
      sub(/^v/, "", a); sub(/^v/, "", b)
      n = split(a, A, "."); m = split(b, B, ".")
      for (i = 1; i <= (n > m ? n : m); i++) {
        x = (i <= n ? A[i] + 0 : 0); y = (i <= m ? B[i] + 0 : 0)
        if (x != y) return x > y
      }
      return 0
    }
    FILENAME == tags { if ($0 ~ /^v[0-9]+(\.[0-9]+)+$/ && (maior == "" || acima($0, maior))) maior = $0; next }
    /^## / { if ($2 ~ /^v?[0-9]+(\.[0-9]+)+$/ && (maior == "" || acima($2, maior))) print $2 }' \
    "$TMP/tags" "$RAIZ/CHANGELOG.md" > "$TMP/versoes"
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
