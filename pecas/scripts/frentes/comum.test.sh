#!/bin/sh
# Harness da biblioteca comum.sh do frentes.sh: a branch de integração e o caminho a partir da raiz.
#
# Parte 1: integracao_de nos quatro casos (com valor, com `-`, sem a linha, sem o arquivo) e nas bordas
# (linha sem valor, espaço e CR nas pontas, a primeira linha vale). Parte 2: carregar o comum.sh não
# muda o ambiente de quem o carrega (variáveis, traps, opções). Parte 3: todo módulo que usa a regra
# a carrega e não guarda cópia dela, e a falta do comum.sh sai 2 com a ordem de atualizar. Nomes
# fictícios, nada de rede, pasta mktemp.
#
# Uso: sh pecas/scripts/frentes/comum.test.sh

set -u
DIR=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
COMUM=$DIR/comum.sh

T=$(mktemp -d "${TMPDIR:-/tmp}/prumo-comum-test.XXXXXX") || exit 1
T=$(CDPATH='' cd -- "$T" && pwd -P)
trap 'rm -rf "$T"' EXIT
trap 'exit 1' HUP INT TERM

passou=0
falhou=0
falhas=""
ok() { passou=$((passou + 1)); }
falha() {
  falhou=$((falhou + 1))
  falhas="${falhas}  FALHA $1: $2
"
}
confere() {
  if [ "$2" = "$3" ]; then ok; else falha "$1" "esperado [$2], obtido [$3]"; fi
}

# integ <raiz>: o que o integracao_de imprime, lido num sh novo.
integ() {
  sh -c '. "$1"; integracao_de "$2"' sh "$COMUM" "$1"
}
# com_linha <caso> <conteúdo do convencoes.md> <esperado>
com_conteudo() {
  d=$T/$1
  mkdir -p "$d/spec"
  printf '%b' "$2" > "$d/spec/convencoes.md"
  confere "integracao-$1" "$3" "$(integ "$d")"
}

# ---- os quatro casos ----
com_conteudo valor '## Commit e release\n\nintegracao: main\n' main
com_conteudo traco '## Commit e release\n\nintegracao: -\n' desenv
com_conteudo sem-linha '## Commit e release\n\nci: verde\n' desenv
mkdir -p "$T/sem-arquivo"
confere integracao-sem-arquivo desenv "$(integ "$T/sem-arquivo")"
mkdir -p "$T/sem-spec"
confere integracao-sem-spec desenv "$(integ "$T/sem-spec")"

# ---- as bordas ----
com_conteudo sem-valor 'integracao:\n' desenv
com_conteudo so-espaco 'integracao:   \n' desenv
com_conteudo pontas 'integracao:   producao \t \n' producao
com_conteudo cr 'integracao: main\r\n' main
com_conteudo primeira 'integracao: main\nintegracao: producao\n' main
com_conteudo traco-e-depois 'integracao: -\nintegracao: main\n' desenv
com_conteudo recuada '  integracao: main\n' desenv
com_conteudo com-barra 'integracao: release/1.0\n' release/1.0

# ---- rel ----
r=$(sh -c '. "$1"; RAIZ=/a/b; rel /a/b/c/d; printf "|"; rel /a/bc/d; printf "|"; rel /a/b' sh "$COMUM")
confere rel-sob-a-raiz-e-fora "c/d|/a/bc/d|/a/b" "$r"

# ---- do_projeto e copiar_planos ----
(
  export HOME="$T/home" GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
  mkdir -p "$HOME" "$T/repo/docs/plans/sub"
  cd "$T/repo" || exit 1
  git init -q .
  echo um > docs/plans/um.md
  echo acento > "docs/plans/plano de férias.md"
  echo fundo > docs/plans/sub/fundo.md
  echo nota > docs/plans/nota.txt
  git add -A
)
# copiar <função do git> <árvore> <destino>: roda o copiar_planos num sh novo, com a raiz no repositório.
copiar() {
  HOME="$T/home" GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null sh -c '
    . "$1"; RAIZ=$2
    falso() {
      case $1 in
        ls-tree) printf "docs/plans/../fora.md\0docs/plans/some.md\0" ;;
        show) case $2 in *some.md) return 1 ;; *) echo x ;; esac ;;
      esac
    }
    copiar_planos "$3" "$4" docs/plans "$5"' sh "$COMUM" "$T/repo" "$1" "$2" "$3"
}
ARV=$(HOME="$T/home" GIT_CONFIG_GLOBAL=/dev/null git -C "$T/repo" write-tree)
echo mudado > "$T/repo/docs/plans/um.md"
mkdir -p "$T/copia/docs/plans"
echo velho > "$T/copia/docs/plans/velho.md"
copiar do_projeto "$ARV" "$T/copia"
confere copiar-planos-sai 0 "$?"
confere copiar-planos-so-o-primeiro-nivel "plano de férias.md|um.md|" "$(cd "$T/copia/docs/plans" && LC_ALL=C ls | tr '\n' '|')"
confere copiar-planos-da-arvore-e-nao-da-pasta um "$(cat "$T/copia/docs/plans/um.md" 2> /dev/null)"
copiar do_projeto nao-existe "$T/sem-lista" 2> /dev/null
confere copiar-planos-sem-lista 1 "$?"
copiar falso qualquer "$T/falso/copia"
confere copiar-planos-arquivo-que-nao-se-leu 2 "$?"
confere copiar-planos-nome-com-barra-recusado "" "$(find "$T/falso" -name '*.md')"

# ---- carregar não muda o ambiente ----
amb=$(sh -c '
  RAIZ=/x; INTEG=abc; TMP=/t; AQUI=/q; v=vv; p=pp; sub=ss
  trap "echo saiu" EXIT
  set -u
  . "$1"
  integracao_de "$2" > /dev/null
  [ "$RAIZ$INTEG$TMP$AQUI$v$p$sub" = "/xabc/t/qvvppss" ] && echo variaveis-iguais
' sh "$COMUM" "$T/valor")
visto=$(printf '%s\n' "$amb" | tr '\n' ' ')
confere carregar-nao-muda-variaveis-nem-trap "variaveis-iguais saiu " "$visto"
# o corpo só tem definições: nada executável fora das duas funções
fora=$(awk '/^[a-z_]+\(\) \{$/ { dentro = 1; next } dentro && /^}$/ { dentro = 0; next } !dentro && !/^#/ && !/^$/ { print }' "$COMUM")
confere comum-so-define-funcoes "" "$fora"

# ---- cada módulo carrega a biblioteca e não guarda cópia da regra ----
for m in assumir comunicados prompts readme registro indice planos; do
  grep -q '^\. "\$AQUI/comum.sh"$' "$DIR/$m.sh" && ok || falha "usa-comum-$m" "não carrega o comum.sh"
  if grep -q '\^integracao:' "$DIR/$m.sh"; then falha "sem-copia-$m" "ainda lê a linha integracao: por conta própria"; else ok; fi
done
for m in prompts readme; do
  if grep -q '^rel() {' "$DIR/$m.sh"; then falha "sem-rel-$m" "ainda define o rel"; else ok; fi
done

# ---- sem o comum.sh ao lado: sai 2, com a ordem de atualizar ----
mkdir -p "$T/sem-comum"
for m in assumir comunicados prompts readme registro indice planos; do
  cp "$DIR/$m.sh" "$T/sem-comum/$m.sh"
  saida=$(cd "$T" && sh "$T/sem-comum/$m.sh" x 2>&1)
  confere "sem-comum-$m" 2 "$?"
  case $saida in *"falta o comum.sh ao lado dele; atualize o prumo por inteiro."*) ok ;; *) falha "sem-comum-$m" "sem a ordem: [$saida]" ;; esac
done

printf '%d caso(s): %d passaram, %d falharam\n' "$((passou + falhou))" "$passou" "$falhou"
[ "$falhou" -eq 0 ] && exit 0
printf '%s' "$falhas"
exit 1
