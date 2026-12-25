#!/bin/sh
# O índice do commit contra a frente da sessão (D6a, AC-918, AC-926). Chamado pela casca frentes.sh,
# que passa o subcomando ("indice") como primeiro argumento; o pecas/hooks/frente-commit o chama no
# pre-commit. É também a biblioteca da regra: o faixa.sh a carrega (`.`) e usa as mesmas funções.
#
#   indice   confere o índice do git (`git diff --cached --name-only --no-renames --diff-filter=ACMRD`:
#            o renomeado conta como apagado e criado) contra a frente gravada. Sai 0, em silêncio,
#            quando todo arquivo é da frente gravada, compartilhado, sem dono ou do próprio plano;
#            sai 1, com uma linha por arquivo, quando algum é dono de outra frente aberta, ou quando
#            não há frente gravada, há duas ou mais frentes em execução e algum arquivo tem dono.
#
# A regra (a mesma da `trava-frente`, item 7 de ## Contratos):
#   <arquivo> é da frente X (plano P, T-NNN). Não edite: registre em ## Comunicados → X, no seu
#   arquivo vivo.   (com " mesmo caso: <id>" quando um caso aberto já fala do arquivo)
#   <arquivo> tem dono (frente X, plano P, T-NNN) e não há frente gravada. Grave a sua: frentes.sh
#   frente <plano> [<n>].
#   <arquivo> é da frente X (plano P, T-NNN). Integre com git merge, não com merge --squash.
# As mensagens saem no stderr, como as da trava.
#
# Sai 0 sem conferir durante merge (MERGE_HEAD), rebase (rebase-merge, rebase-apply) e cherry-pick
# (CHERRY_PICK_HEAD), e quando nenhum plano em execução tem tarefa aberta. Com `merge --squash`
# (SQUASH_MSG, sem MERGE_HEAD) confere como commit e a mensagem manda integrar com `git merge`.
#
# A frente da sessão se lê por `frentes.sh frente` (item 3), de modo que o registro de plano fechado
# e o de ex-dono valem como sem frente gravada. Os donos vêm de um só `verificar-plano.sh --donos`
# por pasta de plano; a cópia do servidor do ambiente que o faixa.sh deixa em $TMP/servidor vale no
# lugar da pasta. Todo git roda com `git -C <raiz>`, e o comando vale de qualquer subpasta.
#
# Portabilidade (Linux e macOS): POSIX sh e awk, LC_ALL=C, sem `sed -i`, sem `readlink -f`, sem
# `mktemp` sem molde, caminhos físicos (`pwd -P`: no macOS /var é /private/var), nomes de arquivo
# lidos com `-z` (sem aspas do git para nome acentuado), o registro do git por `--git-path` (por
# worktree: absoluto num worktree, relativo à raiz no checkout comum) e nada de `git diff`
# específico do GNU: a renomeação é desligada com --no-renames, e a leitura de renomeado como
# apagado e criado não depende da versão.
set -u
LC_ALL=C
export LC_ALL

AQUI=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
SCRIPTS=$(CDPATH= cd -- "$AQUI/.." && pwd -P)
[ -f "$AQUI/comum.sh" ] || {
  echo "indice.sh: falta o comum.sh ao lado dele; atualize o prumo por inteiro." >&2
  exit 2
}
# shellcheck source=comum.sh
. "$AQUI/comum.sh"
VALIDADOR="$SCRIPTS/verificar-plano.sh"
CASCA="$SCRIPTS/frentes.sh"
TMP=""
RAIZ=""
INTEG=desenv
ATUAL=""
ATUAL_LIDA=0
NFR=0
UNICA=""
trap '[ -n "$TMP" ] && rm -rf "$TMP"' EXIT
trap 'exit 1' HUP INT TERM

# A raiz do checkout, a pasta temporária e a branch de integração. Fora de um repositório git, sai 0.
preparar() {
  RAIZ=$(git rev-parse --show-toplevel 2> /dev/null) && RAIZ=$(CDPATH= cd -- "$RAIZ" && pwd -P) || exit 0
  cd "$RAIZ" || exit 0
  TMP=$(mktemp -d "${TMPDIR:-/tmp}/prumo-indice.XXXXXX") || exit 1
  # INTEG é lido por quem carrega este arquivo (faixa.sh, ci.sh, pode-sair.sh).
  # shellcheck disable=SC2034
  INTEG=$(integracao_de "$RAIZ")
}

# O caminho de uma entrada do git deste checkout (por worktree), sempre absoluto.
caminho_git() {
  p=$(git -C "$RAIZ" rev-parse --git-path "$1" 2> /dev/null) || p=""
  case $p in
    "") return 1 ;;
    /*) ;;
    *) p="$RAIZ/$p" ;;
  esac
  printf '%s\n' "$p"
}

# 0 durante merge, rebase ou cherry-pick: o que entra é integração, não escrita da frente.
em_integracao() {
  for m in MERGE_HEAD CHERRY_PICK_HEAD rebase-merge rebase-apply; do
    p=$(caminho_git "$m") || continue
    [ -e "$p" ] && return 0
  done
  return 1
}

# 0 com `merge --squash` em andamento: SQUASH_MSG e nenhum MERGE_HEAD (quem chama já tirou a integração).
em_squash() {
  p=$(caminho_git SQUASH_MSG) || return 1
  [ -f "$p" ]
}

# Os donos (D3) em $TMP/donos, um por linha: <arquivo>\t<plano>\t<T-NNN>\t<frente>, com a frente
# completa (<plano> com devs 1, <plano>.<n> com 2 ou mais) e "compartilhado" no lugar do plano
# quando o arquivo é dos dois lados. Define NFR (frentes em execução com arquivo) e UNICA (a frente,
# quando é uma só). Sai 1 quando não há dono nenhum: nada a conferir.
ler_donos() {
  : > "$TMP/donos.bruto"
  for d in docs/plans spec/features; do
    od="$RAIZ/$d"
    [ ! -d "$TMP/servidor/$d" ] || od="$TMP/servidor/$d"
    [ -d "$od" ] || continue
    sh "$VALIDADOR" --donos "$od" >> "$TMP/donos.bruto" 2> /dev/null || {
      echo "indice: não consegui ler os donos (verificar-plano.sh --donos saiu com erro em $d)." >&2
      exit 1
    }
  done
  awk -F'\t' '
    NF < 4 { next }
    {
      a = $1; sub(/^\.\//, "", a)
      p = $2; f = $4
      if (p != "compartilhado") {
        if (f ~ /^[0-9]+$/) f = p "." f
        else if (f == "" || f == "-") f = p
      }
      print a "\t" p "\t" $3 "\t" f
    }' "$TMP/donos.bruto" > "$TMP/donos"
  [ -s "$TMP/donos" ] || return 1
  NFR=$(awk -F'\t' '$2 != "compartilhado" && !v[$4]++ { n++ } END { print n + 0 }' "$TMP/donos")
  UNICA=$(awk -F'\t' '$2 != "compartilhado" { print $4; exit }' "$TMP/donos")
  return 0
}

# A frente da sessão, por `frentes.sh frente` (item 3): ATUAL, vazio sem frente gravada (o registro
# de plano fechado e o de ex-dono já voltam como sem frente). Lê uma vez.
frente_da_sessao() {
  [ "$ATUAL_LIDA" -eq 0 ] || return 0
  ATUAL_LIDA=1
  ATUAL=""
  [ -f "$CASCA" ] || return 0
  s=$(sh "$CASCA" frente 2> /dev/null) || return 0
  ATUAL=$(printf '%s\n' "$s" | sed -n 's/^frente:[ ]*//p' | head -1)
}

# 0 quando só há a frente da sessão (ou nenhuma gravada) em execução: um dev só, nada de outra frente.
so_a_propria() {
  [ "$NFR" -lt 2 ] || return 1
  [ -z "$ATUAL" ] || [ "$ATUAL" = "$UNICA" ]
}

# O caso aberto, endereçado a <frente> ou a `todas`, que já fala do <arquivo> (na entrada ou num
# "mesmo caso"); imprime o id, ou nada. Lê `## Comunicados` de todos os planos, fora de bloco de
# código, e o `fechado:` tira o caso da lista.
caso_aberto() {
  c_rel=$1
  c_dono=$2
  if [ ! -f "$TMP/casos.tsv" ]; then
    : > "$TMP/casos.tsv"
    set --
    for f in "$RAIZ"/docs/plans/*.md "$RAIZ"/spec/features/*.md; do
      [ -f "$f" ] && set -- "$@" "$f"
    done
    if [ $# -gt 0 ]; then
      awk '
        FNR == 1 { fence = 0; sec = 0 }
        /^```/ { fence = !fence; next }
        fence { next }
        /^##? / { sec = ($0 ~ /^## Comunicados[ \t\r]*$/); next }
        !sec { next }
        /^- \*\*/ {
          l = $0; sub(/\r$/, "", l)
          i = index(l, ":**"); if (!i) next
          cab = substr(l, 5, i - 5)
          corpo = substr(l, i + 3); sub(/^[ \t]+/, "", corpo); gsub(/\t/, " ", corpo)
          if (cab ~ /^C-/) {
            j = index(cab, " → "); if (!j) next
            print "E\t" substr(cab, 1, j - 1) "\t" substr(cab, j + length(" → ")) "\t" corpo
          } else if (cab ~ /^mesmo caso: /) {
            r = substr(cab, 13); j = index(r, " · "); if (!j) next
            print "M\t" substr(r, 1, j - 1) "\t" substr(r, j + length(" · ")) "\t" corpo
          } else if (cab ~ /^fechado: /) {
            r = substr(cab, 10); j = index(r, " · "); if (!j) next
            print "F\t" substr(r, 1, j - 1) "\t" substr(r, j + length(" · ")) "\t" corpo
          }
        }' "$@" > "$TMP/casos.tsv"
    fi
  fi
  awk -F'\t' -v rel="$c_rel" -v dono="$c_dono" '
    $1 == "F" { fech[$2] = 1; next }
    $1 == "M" { mesmo[$2] = mesmo[$2] "\n" $4; next }
    $1 == "E" { n++; id[n] = $2; dest[n] = $3; txt[n] = $4 }
    END {
      for (i = 1; i <= n; i++) {
        if (id[i] in fech) continue
        if (dest[i] != dono && dest[i] != "todas") continue
        if (index(txt[i], rel) || index(mesmo[id[i]], rel)) { print id[i]; exit }
      }
    }' "$TMP/casos.tsv"
}

# conferir <lista de arquivos, um por linha> <commit|squash>: a regra. Imprime uma linha por arquivo
# barrado no stderr e devolve 1; devolve 0 quando nada é de outra frente. Pede ler_donos antes.
conferir() {
  lista=$1
  modo=$2
  # Os donos de cada arquivo da lista (o arquivo exato ou a pasta que o contém); o arquivo
  # compartilhado, o sem dono e o do próprio plano (que nunca tem dono) não ficam.
  awk -F'\t' '
    NR == FNR { n++; da[n] = $1; dp[n] = $2; dt[n] = $3; df[n] = $4; next }
    $0 == "" || vista[$0]++ { next }
    {
      rel = $0; k = 0; comp = 0
      for (i = 1; i <= n; i++) {
        p = da[i]; sub(/\/+$/, "", p)
        if (p == "") continue
        if (rel == p || index(rel, p "/") == 1) {
          if (dp[i] == "compartilhado") comp = 1
          else { k++; lp[k] = dp[i]; lt[k] = dt[i]; lf[k] = df[i] }
        }
      }
      if (comp) next
      for (j = 1; j <= k; j++) print rel "\t" lp[j] "\t" lt[j] "\t" lf[j]
    }' "$TMP/donos" "$lista" > "$TMP/candidatos"
  [ -s "$TMP/candidatos" ] || return 0

  frente_da_sessao
  if [ -z "$ATUAL" ] && [ "$NFR" -lt 2 ]; then
    return 0
  fi

  awk -F'\t' -v atual="$ATUAL" -v nfr="$NFR" '
    function fim() {
      if (cur == "") return
      if (atual != "") { if (!mine) print cur "\t" f "\t" p "\t" t "\tda" }
      else if (nfr >= 2) print cur "\t" f "\t" p "\t" t "\tsem"
    }
    $1 != cur { fim(); cur = $1; k = 0; mine = 0 }
    { k++; if (k == 1) { p = $2; t = $3; f = $4 } if ($4 == atual) mine = 1 }
    END { fim() }' "$TMP/candidatos" > "$TMP/barrados"
  [ -s "$TMP/barrados" ] || return 0

  : > "$TMP/mensagens"
  tab=$(printf '\t')
  while IFS=$tab read -r arq fr pl tf tipo; do
    if [ "$tipo" = "da" ] && [ "$modo" = "squash" ]; then
      printf '%s é da frente %s (plano %s, %s). Integre com git merge, não com merge --squash.\n' \
        "$arq" "$fr" "$pl" "$tf" >> "$TMP/mensagens"
      continue
    fi
    if [ "$tipo" = "da" ]; then
      msg="$arq é da frente $fr (plano $pl, $tf). Não edite: registre em ## Comunicados → $fr, no seu arquivo vivo."
    else
      msg="$arq tem dono (frente $fr, plano $pl, $tf) e não há frente gravada. Grave a sua: frentes.sh frente <plano> [<n>]."
    fi
    caso=$(caso_aberto "$arq" "$fr")
    [ -n "$caso" ] && msg="$msg mesmo caso: $caso"
    printf '%s\n' "$msg" >> "$TMP/mensagens"
  done < "$TMP/barrados"
  cat "$TMP/mensagens" >&2
  return 1
}

principal() {
  sub=${1:-}
  [ $# -gt 0 ] && shift
  [ "$sub" = "indice" ] || {
    echo "indice.sh: só atende o subcomando indice." >&2
    exit 2
  }
  [ $# -eq 0 ] || {
    echo "uso: frentes.sh indice" >&2
    exit 2
  }
  preparar
  em_integracao && exit 0
  modo=commit
  em_squash && modo=squash
  ler_donos || exit 0
  git -C "$RAIZ" diff --cached --name-only --no-renames --diff-filter=ACMRD -z 2> /dev/null | tr '\0' '\n' > "$TMP/lista"
  conferir "$TMP/lista" "$modo" || exit 1
  exit 0
}

[ -n "${PRUMO_INDICE_BIBLIOTECA:-}" ] || principal "$@"
