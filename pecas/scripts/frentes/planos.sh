#!/bin/sh
# O portão dos planos: plano em execução não sai do computador com erro novo.
# Chamado pela casca frentes.sh, que passa o subcomando ("planos") como primeiro argumento.
#
#   planos [--ambiente] <antes> <depois>
#       dois commits ou duas árvores do git do projeto; com --ambiente, do git do ambiente à parte. Confere os planos
#       de docs/plans e spec/features que mudaram de uma para a outra: sai 0 em silêncio, 1 com a recusa no stderr e
#       2 no uso errado. O lado que não vira árvore (o primeiro commit, o primeiro envio) não tem com que se comparar,
#       e sai 0.
#
# Só o erro novo barra: a FALHA que o plano já tinha, em execução, na árvore de antes passa, senão quem tem um plano
# antigo reprovado não marcaria mais tarefa nenhuma. O plano em execução que deixa de se ler também barra: ele sairia
# dos donos sem ninguém ver. O que o git não entrega, ou o validador não sabe responder, sai 1: não se liberou nada.
# Só se confere o plano com bloco `plano` antes ou depois, também o trocado por link. A FALHA é a mesma quando só muda
# a contagem dela (`com 1 item(ns) para 3`). Quem está entrando em execução lê também a outra saída: voltar o status
# para proposto.
#
# Portabilidade (Linux e macOS): POSIX sh e awk, LC_ALL=C, sem `mktemp` sem molde, caminhos físicos, nomes de
# arquivo lidos com `-z` (sem aspas do git).
set -u
LC_ALL=C
export LC_ALL

AQUI=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
SCRIPTS=$(CDPATH='' cd -- "$AQUI/.." && pwd -P)
[ -f "$AQUI/comum.sh" ] || {
  echo "planos.sh: falta o comum.sh ao lado dele; atualize o prumo por inteiro." >&2
  exit 2
}
# shellcheck source=comum.sh
. "$AQUI/comum.sh"
VALIDADOR="$SCRIPTS/verificar-plano.sh"

sub=${1:-}
[ $# -gt 0 ] && shift
[ "$sub" = "planos" ] || {
  echo "planos.sh: só atende o subcomando planos." >&2
  exit 2
}
git_de=do_projeto
if [ "${1:-}" = "--ambiente" ]; then
  git_de=do_ambiente
  shift
fi
[ $# -eq 2 ] || {
  echo "uso: frentes.sh planos [--ambiente] <antes> <depois>" >&2
  exit 2
}

RAIZ=$(git rev-parse --show-toplevel 2> /dev/null) && RAIZ=$(CDPATH='' cd -- "$RAIZ" && pwd -P) || exit 0
ANTES=$("$git_de" rev-parse -q --verify "$1^{tree}" 2> /dev/null) || exit 0
DEPOIS=$("$git_de" rev-parse -q --verify "$2^{tree}" 2> /dev/null) || exit 0

TMP=""
trap '[ -n "$TMP" ] && rm -rf "$TMP"' EXIT
trap 'exit 1' HUP INT TERM
TMP=$(mktemp -d "${TMPDIR:-/tmp}/prumo-planos.XXXXXX") || exit 1

nao_li() {
  echo "planos: não consegui ler os planos no git; nada foi conferido." >&2
  exit 1
}

# Para um arquivo, e não para um pipe: o erro do git se perderia, e "nada mudou" passaria.
"$git_de" diff --name-only --no-renames --diff-filter=ACMT -z "$ANTES" "$DEPOIS" -- docs/plans spec/features \
  > "$TMP/diff" 2> /dev/null || nao_li
tr '\0' '\n' < "$TMP/diff" | awk -F / 'NF == 3 && /\.md$/' > "$TMP/mudaram"
[ -s "$TMP/mudaram" ] || exit 0

for pasta in docs/plans spec/features; do
  copiar_planos "$git_de" "$ANTES" "$pasta" "$TMP/antes" || nao_li
  copiar_planos "$git_de" "$DEPOIS" "$pasta" "$TMP/depois" || nao_li
done

# quebrou <plano>: o validador não respondeu. Mostra o começo do que ele disse e sai 1.
quebrou() {
  echo "planos: não consegui conferir o plano $1: o verificar-plano.sh não respondeu. Nada foi liberado; atualize o prumo por inteiro." >&2
  sed -n '1,5p' "$TMP/saida" >&2
  exit 1
}

# A situação do plano numa das duas cópias, em $situacao; `sem` quando ele não está lá. 1 quando o validador não a diz.
ler_situacao() {
  situacao=sem
  [ -f "$TMP/$1/$2" ] || return 0
  situacao=$(sh "$VALIDADOR" --situacao "$TMP/$1/$2" < /dev/null 2> "$TMP/saida") || return 1
  case $situacao in proposto | execucao | concluido | fora | sem) ;; *) return 1 ;; esac
}

# As FALHA do plano numa das duas cópias, conferido contra os planos dela e contra os arquivos deste projeto, em
# $TMP/falhas.<lado>. 1 quando o validador reprova sem dizer por quê.
falhas() {
  PRUMO_RAIZ="$RAIZ" sh "$VALIDADOR" "$TMP/$1/$2" < /dev/null > "$TMP/saida" 2>&1
  codigo=$?
  grep '^FALHA' "$TMP/saida" > "$TMP/falhas.$1" || [ "$codigo" -eq 0 ]
}

# 0 quando o plano tem o bloco numa das duas cópias. É a regra da trava-aprovacao: o plano datado sem ele só conta o
# porquê (o grafo mora na feature, ou nem existe), e quem perde o bloco o tinha em `antes`.
tem_bloco() {
  for copia in "$TMP/antes/$1" "$TMP/depois/$1"; do
    if [ -f "$copia" ] && grep -q '^```plano[[:space:]]*$' "$copia"; then return 0; fi
  done
  return 1
}

# 0 quando o plano pode sair daqui como está em `depois`; senão, a recusa no stderr.
pode_sair() {
  tem_bloco "$1" || return 0
  ler_situacao antes "$1" || quebrou "$1"
  era=$situacao
  ler_situacao depois "$1" || quebrou "$1"
  case $era:$situacao in
    execucao:sem)
      echo "o plano $1 estava em execução, e o cabeçalho não diz mais um status que o prumo conhece: aprovado, em-implementacao, proposto, concluido ou arquivado." >&2
      return 1
      ;;
    *:execucao | execucao:proposto) ;;
    *) return 0 ;;
  esac
  falhas depois "$1" || quebrou "$1"
  : > "$TMP/falhas.antes"
  [ "$era" != execucao ] || falhas antes "$1" || quebrou "$1"
  # `getline`, e não `NR == FNR`: com o arquivo de antes vazio, o de depois seria lido como se fosse ele.
  JA="$TMP/falhas.antes" awk 'function chave(l) { gsub(/ com [0-9]+ /, " com # ", l); gsub(/ para [0-9]+ /, " para # ", l); return l }
    BEGIN { while ((getline l < ENVIRON["JA"]) > 0) ja[chave(l)] = 1 } !(chave($0) in ja)' \
    "$TMP/falhas.depois" > "$TMP/novas" || quebrou "$1"
  [ -s "$TMP/novas" ] || return 0
  [ "$era" = execucao ] || volta=", ou volte o status dele para proposto,"
  {
    echo "o plano $1 traz erro novo, e plano em execução não sai assim:"
    awk 'NR <= 5 { print } END { if (NR > 5) print "(mais " (NR - 5) " falha(s))" }' "$TMP/novas"
  } >&2
  return 1
}

saida=0
volta=""
while IFS= read -r plano; do
  pode_sair "$plano" || saida=1
done < "$TMP/mudaram"
[ "$saida" -eq 0 ] || echo "Conserte o plano$volta e repita." >&2
exit "$saida"
