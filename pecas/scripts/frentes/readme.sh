#!/bin/sh
# O README da pasta do plano (D19, D20, item 15 de ## Contratos): a tabela das frentes, o diagrama
# Mermaid do plano, "qual arquivo é de quem" e o comando dos commits de cada frente (este só com o plano
# no git do projeto).
# Chamado só pelo prompts.sh (o prompts grava e confere o README junto dos prompts).
#
#   readme.sh <plano.md>      imprime o README do plano; com devs 1 não imprime nada (saída 0);
#                             1 quando o validador não lê o plano
#
# Entrada, e só ela: o `verificar-plano.sh --dados` (devs, compartilhados, `dev <n>` e as tarefas com
# etapa, frente, depende e escreve) e onde o plano mora. Status, comunicados e relógio não entram: a mesma
# entrada dá o mesmo byte, e só o `quem pegou` muda quando o `dev_<n>` muda.
#
# Portabilidade (Linux e macOS): POSIX sh e awk, LC_ALL=C (sort, awk e sed do BSD dão o mesmo byte),
# valores passados ao awk por ENVIRON e por arquivo (o -v interpreta barras), sem gsub com & ou \ no
# texto de troca (o escape do nome de dev troca por index, literal), sem `sed -i`, sem `readlink -f`,
# `mktemp` com molde e caminhos físicos (`pwd -P`). O nome de dev com `|`, `\` ou aspas sai escapado na
# tabela (`\|`, `\\`) e não entra no diagrama; o título da tarefa com aspas, `#`, `<` ou `>` sai em
# entidade do Mermaid.
set -u
LC_ALL=C
export LC_ALL

AQUI=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
SCRIPTS=$(CDPATH= cd -- "$AQUI/.." && pwd -P)
[ -f "$AQUI/comum.sh" ] || {
  echo "readme.sh: falta o comum.sh ao lado dele; atualize o prumo por inteiro." >&2
  exit 2
}
# shellcheck source=comum.sh
. "$AQUI/comum.sh"
VALIDADOR="$SCRIPTS/verificar-plano.sh"
TMP=""
trap '[ -n "$TMP" ] && rm -rf "$TMP"' EXIT
trap 'exit 1' HUP INT TERM

uso() {
  echo "uso: readme.sh <plano.md>   (chamado pelo frentes.sh prompts)" >&2
  exit 2
}

[ $# -eq 1 ] || uso
case $1 in -*) uso ;; esac
[ -f "$1" ] || {
  echo "readme: plano não encontrado: $1" >&2
  exit 2
}
PLANO_ABS="$(CDPATH= cd -- "$(dirname -- "$1")" && pwd -P)/$(basename -- "$1")"
RAIZ=$(git -C "$(dirname -- "$PLANO_ABS")" rev-parse --show-toplevel 2> /dev/null) && RAIZ=$(CDPATH= cd -- "$RAIZ" && pwd -P) || RAIZ=""
if [ -z "$RAIZ" ]; then
  echo "readme: fora de um repositório git." >&2
  exit 2
fi

TMP=$(mktemp -d "${TMPDIR:-/tmp}/prumo-readme.XXXXXX") || exit 1

FRENTES_REL=$(rel "$SCRIPTS/frentes.sh")
PLANO_REL=$(rel "$PLANO_ABS")
PLANO=$(basename -- "$PLANO_ABS")
PLANO=${PLANO%.md}

sh "$VALIDADOR" --dados "$PLANO_ABS" > "$TMP/dados" 2> /dev/null || {
  echo "readme: $PLANO_REL não tem bloco plano legível: rode sh $(rel "$VALIDADOR") $PLANO_REL." >&2
  exit 1
}
DEVS=$(awk -F'\t' '$1 == "devs" { print $2 }' "$TMP/dados")
case $DEVS in "" | *[!0-9]*) DEVS=1 ;; esac
[ "$DEVS" -ge 2 ] || exit 0
COMPART=$(awk -F'\t' '$1 == "compartilhados" { print $2 }' "$TMP/dados")
[ -n "$COMPART" ] || COMPART="-"

# As tarefas na ordem do grafo (etapa, depois id): id, título, etapa, frente, refs, depende, escreve.
awk -F'\t' '$1 == "tarefa" {
    printf "%08d\t%08d\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n", $4, substr($2, 3), $2, $3, $4, $5, $6, $7, $8
  }' "$TMP/dados" | sort | cut -f3- > "$TMP/ord"
# Os nomes de dev: dev, <n>, nome.
awk -F'\t' '$1 == "dev"' "$TMP/dados" > "$TMP/devs"

IDS=$(awk -F'\t' '{ printf "%s%s", (c++ ? ", " : ""), $1 }' "$TMP/ord")

{
  printf '%s\n' "> id $PLANO · plano [$PLANO.md](../$PLANO.md) · tarefas $IDS · gerado por \`$FRENTES_REL prompts $PLANO\`: não edite"
  printf '\n# Frentes do plano %s\n' "$PLANO"

  # (a) a tabela, uma linha por frente de 0 a devs.
  printf '\n## As frentes\n\n'
  P_DEVS=$DEVS P_PLANO=$PLANO P_DEVSF="$TMP/devs" awk -F'\t' '
    function troca(s, de, para,   r, i) {
      r = ""
      while ((i = index(s, de)) > 0) { r = r substr(s, 1, i - 1) para; s = substr(s, i + length(de)) }
      return r s
    }
    function celula(s) { return troca(troca(s, "\\", "\\\\"), "|", "\\|") }
    FILENAME == ENVIRON["P_DEVSF"] { if ($1 == "dev") nome[$2 + 0] = $3; next }
    {
      N++
      id[N] = $1
      f = ($4 ~ /^[0-9]+$/) ? $4 + 0 : 0
      fr[N] = f
    }
    END {
      devs = ENVIRON["P_DEVS"] + 0
      print "| frente | id | quem pegou | tarefas | prompt | guia |"
      print "| --- | --- | --- | --- | --- | --- |"
      for (f = 0; f <= devs; f++) {
        ts = ""
        for (i = 1; i <= N; i++) if (fr[i] == f) ts = ts (ts == "" ? "" : ", ") id[i]
        if (ts == "") ts = "-"
        q = "-"
        if (f > 0 && (f in nome) && nome[f] != "" && nome[f] != "-") q = celula(nome[f])
        pr = "-"
        gu = "-"
        if (f > 0) {
          pr = "[prompt](frente-" f "/prompt.md)"
          gu = "[guia](frente-" f "/guia.md)"
        }
        print "| " f " | " ENVIRON["P_PLANO"] "." f " | " q " | " ts " | " pr " | " gu " |"
      }
    }' "$TMP/devs" "$TMP/ord"

  # (b) o diagrama: um subgrafo por frente (a 0 é a fundação), cada tarefa uma vez, uma seta por dependência.
  printf '\n## O grafo\n\n```mermaid\n'
  P_DEVS=$DEVS awk -F'\t' '
    function nid(s) { gsub(/[^A-Za-z0-9]/, "_", s); return s }
    function limpa(s) {
      gsub(/#/, "#35;", s)
      gsub(/"/, "#quot;", s)
      gsub(/</, "#lt;", s)
      gsub(/>/, "#gt;", s)
      return s
    }
    {
      N++
      id[N] = $1
      ti[N] = $2
      dp[N] = $6
      fr[N] = ($4 ~ /^[0-9]+$/) ? $4 + 0 : 0
      existe[$1] = 1
    }
    END {
      devs = ENVIRON["P_DEVS"] + 0
      print "flowchart TD"
      for (f = 0; f <= devs; f++) {
        print "  subgraph F" f "[\"" (f == 0 ? "Fundação" : "Frente " f) "\"]"
        for (i = 1; i <= N; i++) if (fr[i] == f)
          print "    " nid(id[i]) "[\"" id[i] " · " limpa(ti[i]) "\"]"
        print "  end"
      }
      for (i = 1; i <= N; i++) {
        if (dp[i] == "-" || dp[i] == "") continue
        m = split(dp[i], ds, /,[ \t]*/)
        for (k = 1; k <= m; k++) if (ds[k] in existe) print "  " nid(ds[k]) " --> " nid(id[i])
      }
    }' "$TMP/ord"
  printf '```\n'

  # (c) qual arquivo é de quem: os arquivos do escreve agrupados por pasta (alfabética), sem o do plano.
  printf '\n## Qual arquivo é de quem\n'
  P_PLANO_REL=$PLANO_REL awk -F'\t' '
    {
      m = split($7, es, /,[ \t]*/)
      for (k = 1; k <= m; k++) {
        x = es[k]
        sub(/^[ \t]+/, "", x)
        sub(/[ \t]+$/, "", x)
        if (x == "" || x == "-" || x == ENVIRON["P_PLANO_REL"]) continue
        d = "."
        for (p = length(x); p > 0; p--) if (substr(x, p, 1) == "/") { d = substr(x, 1, p - 1); break }
        f = ($4 ~ /^[0-9]+$/) ? $4 + 0 : 0
        printf "%s\t%s\t%08d\t%08d\t%s\n", d, x, f, NR, $1
      }
    }' "$TMP/ord" | sort > "$TMP/arquivos"
  if [ -s "$TMP/arquivos" ]; then
    P_COMP=$COMPART awk -F'\t' '
      function solta() {
        if (arq == "") return
        print "- `" arq "` · " donos (comp[arq] ? " · compartilhado" : "")
        arq = ""
      }
      BEGIN {
        n = split(ENVIRON["P_COMP"], cs, /,[ \t]*/)
        for (i = 1; i <= n; i++) if (cs[i] != "-" && cs[i] != "") comp[cs[i]] = 1
        arq = ""
        pasta = "\001"
      }
      {
        if ($0 == antes) next
        antes = $0
        if ($2 != arq) {
          solta()
          if ($1 != pasta) {
            pasta = $1
            print ""
            print "### `" pasta "/`"
            print ""
          }
          arq = $2
          donos = ""
          ult = ""
        }
        f = $3 + 0
        if (f != ult) {
          donos = donos (donos == "" ? "" : " · ") "frente " f ": " $5
          ult = f
        } else donos = donos ", " $5
      }
      END { solta() }' "$TMP/arquivos"
  else
    printf '\n-\n'
  fi

  # (d) os commits de cada frente, de 1 a devs. Com o plano no ambiente à parte a mensagem é neutra, sem o
  # rodapé `Frente:`: não há o que procurar, e a seção não sai.
  if ! plano_a_parte "$PLANO_REL"; then
    printf '\n## Commits de uma frente\n\n'
    printf '%s\n\n' "O rodapé \`Frente: <id>\` marca cada commit; este é o comando que lista os de uma frente:"
    i=1
    while [ "$i" -le "$DEVS" ]; do
      printf '%s\n' "- frente $i: \`git log --grep '^Frente: $PLANO.$i\$'\`"
      i=$((i + 1))
    done
  fi
} > "$TMP/readme" || exit 1

cat "$TMP/readme"
exit 0
