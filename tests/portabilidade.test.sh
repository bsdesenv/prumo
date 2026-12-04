#!/bin/sh
# Nenhum comando que só o GNU tem. O kit roda no macOS, onde o `find` não tem -printf, o `readlink` não
# tem -f (antes do 12.3), o `sed` e o `grep` não têm -r e -P, o `stat` não tem -c e o `date` não tem -d.
# O teste varre as peças (pecas/), os modelos (que moram em pecas/spec/templates) e os roteiros
# (ATUALIZAR.md e COMO-REPLICAR.md) e reprova o uso sem alternativa.
#
# O que conta como uso: a linha de código. Fora dela, nada é lido:
#   - arquivo .md: só o que está dentro de cerca (``` ou ~~~); a prosa e a tabela são ignoradas;
#   - os demais: a linha que começa com # ou // (comentário) é ignorada;
#   - a linha que termina em \ junta com a seguinte, e o achado aponta a primeira.
# Alternativa declarada: a MESMA linha (já juntada) tem um `||` e o equivalente do macOS, antes ou depois
# dele, como em `stat -c %Y "$1" || stat -f %m "$1"`. Quem precisa citar o comando num padrão de busca
# escreve de um jeito que a regra não casa: `grep 'stat -[c] '`.
# A opção que leva argumento (-c do stat, -d do date) fecha o agrupamento de letras: `date -Iseconds` não é -d.
# O próprio teste mora em tests/, fora da varredura, e só usa o que o macOS tem.
#
# Para estender: uma linha a mais em REGRAS (nome, o que reprova, a alternativa que libera) e uma a mais
# em CASOS (linha que reprova, linha que passa). O caso confere sozinho que a regra nova pega e libera.
#
# Uso: sh portabilidade.test.sh
#      PORTABILIDADE_RAIZ=/caminho/do/kit sh portabilidade.test.sh   # para a mutação

set -u
KIT=$(cd "$(dirname "$0")/.." && pwd)
RAIZ=${PORTABILIDADE_RAIZ:-$KIT}
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
ok=0
falhas=0
conferir() {
  if [ "$2" = "$3" ]; then
    ok=$((ok + 1))
    printf 'ok     %s\n' "$1"
  else
    falhas=$((falhas + 1))
    printf 'FALHA  %s (esperado %s, veio %s)\n' "$1" "$2" "$3"
  fi
}

# Os arquivos que a varredura lê: as peças e os dois roteiros. Binário e log ficam de fora.
arquivos() {
  find "$1/pecas" -type f ! -name '*.log' ! -name '*.pyc' ! -path '*/__pycache__/*' 2>/dev/null
  for d in ATUALIZAR.md COMO-REPLICAR.md; do [ -f "$1/$d" ] && echo "$1/$d"; done
}

# Um achado por linha: arquivo:linha: [regra] texto. Sem achado, sem saída.
achados() {
  arquivos "$1" | while IFS= read -r f; do
    grep -Iq . "$f" 2>/dev/null || continue
    md=0
    case $f in *.md) md=1 ;; esac
    awk -v md=$md -v raiz="$1/" '
      function confere(texto, ini,    i) {
        for (i = 1; i <= n; i++)
          if (texto ~ pat[i] && !(texto ~ /[|][|]/ && texto ~ alt[i]))
            printf "%s:%d: [%s] %s\n", nomearq, ini, nome[i], texto
      }
      BEGIN {
        # REGRAS: nome | o que reprova | a alternativa que libera (com || na mesma linha)
        n = 0
        n++; nome[n] = "find -printf"; pat[n] = "(^|[^[:alnum:]_.-])find[ \t].*-printf"
                                       alt[n] = "-exec"
        n++; nome[n] = "readlink -f";  pat[n] = "(^|[^[:alnum:]_.-])readlink[ \t]+(-[a-zA-Z]+[ \t]+)*-[a-zA-Z]*f"
                                       alt[n] = "realpath|pwd -P"
        n++; nome[n] = "sed -r";       pat[n] = "(^|[^[:alnum:]_.-])sed[ \t]+(-[a-zA-Z]+[ \t]+)*(-[a-zA-Z]*r|--regexp-extended)"
                                       alt[n] = "sed[ \t]+(-[a-zA-Z]+[ \t]+)*-[a-zA-Z]*E"
        n++; nome[n] = "grep -P";      pat[n] = "(^|[^[:alnum:]_.-])grep[ \t]+(-[a-zA-Z]+[ \t]+)*-[a-zA-Z]*P"
                                       alt[n] = "grep[ \t]+(-[a-zA-Z]+[ \t]+)*-[a-zA-Z]*E"
        n++; nome[n] = "stat -c";      pat[n] = "(^|[^[:alnum:]_.-])stat[ \t]+(-[a-zA-Z]+[ \t]+)*-[a-zA-Z]*c([^a-zA-Z]|$)"
                                       alt[n] = "stat[ \t]+(-[a-zA-Z]+[ \t]+)*-[a-zA-Z]*f"
        n++; nome[n] = "date -d";      pat[n] = "(^|[^[:alnum:]_.-])date[ \t]+(-[a-zA-Z]+[ \t]+)*-[a-zA-Z]*d([^a-zA-Z]|$)"
                                       alt[n] = "date[ \t]+(-[a-zA-Z]+[ \t]+)*-[a-zA-Z]*v"
      }
      FNR == 1 { nomearq = FILENAME; sub("^" raiz, "", nomearq) }
      {
        if (md) {
          if ($0 ~ /^[ \t]*(```|~~~)/) { cerca = !cerca; next }
          if (!cerca) next
        } else if ($0 ~ /^[ \t]*(#|\/\/)/) next
        linha = $0
        if (acum == "") ini = FNR
        if (linha ~ /\\$/) { sub(/\\$/, "", linha); acum = acum linha " "; next }
        confere(acum linha, ini)
        acum = ""
      }
      END { if (acum != "") confere(acum, ini) }
    ' "$f"
  done
}

# Cada caso roda numa árvore nova, com um arquivo só, e conta os achados da regra.
N=0
novo() {
  N=$((N + 1))
  R="$T/c$N"
  mkdir -p "$R/pecas/scripts" "$R/pecas/spec/templates"
}
contar() { achados "$R" | grep -c "\[$1\]"; }
cercado() { printf 'texto\n\n```bash\n%s\n```\n' "$1"; }

caso() { # nome, linha que reprova, linha que passa
  nome=$1 mau=$2 bom=$3
  novo; printf '%s\n' "$mau" >"$R/pecas/scripts/x.sh"
  conferir "$nome: reprova em script de peça" 1 "$(contar "$nome")"
  novo; cercado "$mau" >"$R/pecas/spec/templates/x.md"
  conferir "$nome: reprova em modelo, dentro da cerca" 1 "$(contar "$nome")"
  novo; cercado "$mau" >"$R/COMO-REPLICAR.md"
  conferir "$nome: reprova em roteiro, dentro da cerca" 1 "$(contar "$nome")"
  novo; printf '%s\n' "$bom" >"$R/pecas/scripts/x.sh"
  conferir "$nome: passa com a alternativa declarada, em peça" 0 "$(contar "$nome")"
  novo; cercado "$bom" >"$R/ATUALIZAR.md"
  conferir "$nome: passa com a alternativa declarada, em roteiro" 0 "$(contar "$nome")"
  novo; printf '# %s\n' "$mau" >"$R/pecas/scripts/x.sh"
  conferir "$nome: comentário não conta" 0 "$(contar "$nome")"
  novo; printf 'Prosa que cita `%s` e\n\n| tabela | %s |\n' "$mau" "$mau" >"$R/pecas/spec/templates/x.md"
  conferir "$nome: prosa e tabela não contam" 0 "$(contar "$nome")"
  novo; printf 'true\n%s \\\n  && true\n' "$mau" >"$R/pecas/scripts/x.sh"
  conferir "$nome: continuação com \\ conta, na primeira linha" "pecas/scripts/x.sh:2" "$(achados "$R" | sed 's/: \[.*//')"
}

# CASOS: o comando, a linha que reprova e a que passa.
caso "find -printf" "find . -name '*.php' -printf '%f\\n'" "find . -name '*.php' -printf '%f\\n' || find . -name '*.php' -exec basename {} \\;"
caso "readlink -f" 'd=$(readlink -f "$0")' 'd=$(readlink -f "$0" || realpath "$0")'
caso "sed -r" "sed -r 's/(a)/\\1/' x" "sed -r 's/(a)/\\1/' x || sed -E 's/(a)/\\1/' x"
caso "grep -P" "grep -oP 'a\\Kb' x" "grep -oP 'a\\Kb' x || grep -oE 'ab' x"
caso "stat -c" 'm=$(stat -c %Y "$f")' 'm=$(stat -c %Y "$f" 2>/dev/null || stat -f %m "$f")'
caso "date -d" "d=\$(date -d '-14 days' +%F)" "d=\$(date -d '-14 days' +%F 2>/dev/null || date -v-14d +%F)"

# A alternativa precisa estar na mesma linha e com um ||: a que vem solta não libera.
novo; printf '%s\n%s\n' 'm=$(stat -c %Y "$f")' 'm=$(stat -f %m "$f")' >"$R/pecas/x.sh"
conferir "alternativa em outra linha não libera" 1 "$(achados "$R" | grep -c .)"
novo; printf '%s\n' 'm=$(stat -c %Y "$f"; stat -f %m "$f")' >"$R/pecas/x.sh"
conferir "alternativa sem || não libera" 1 "$(achados "$R" | grep -c .)"
novo; printf '%s\n' "grep 'stat -[c] ' x | grep -v 'find -[p]rintf'" >"$R/pecas/x.sh"
conferir "o padrão de busca escrito com [c] não casa" 0 "$(achados "$R" | grep -c .)"
novo; printf '%s\n' 'git diff --stat -c x; sed -n 1p y; sed -E s/a/b/ y; grep -E a y; date +%s; date -u +%F' >"$R/pecas/x.sh"
conferir "o que o macOS tem não reprova" 0 "$(achados "$R" | grep -c .)"

# O kit: nada reprovado, e a varredura leu algo (para o verde não ser varredura vazia).
conferir "a varredura achou as peças" sim "$([ "$(arquivos "$RAIZ" | grep -c '/pecas/')" -gt 20 ] && echo sim || echo nao)"
conferir "a varredura achou os dois roteiros" 2 "$(arquivos "$RAIZ" | grep -c -e '/ATUALIZAR.md$' -e '/COMO-REPLICAR.md$')"
kit=$(achados "$RAIZ")
conferir "o kit não usa comando que só o GNU tem" 0 "$(printf '%s' "$kit" | grep -c .)"
[ -n "$kit" ] && printf '%s\n' "$kit" | sed 's/^/       /'

printf '\n%s verdes, %s falhas\n' "$ok" "$falhas"
[ "$falhas" -eq 0 ]
