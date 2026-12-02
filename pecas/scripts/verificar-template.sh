#!/bin/sh
# Reprova expressao de template que so funciona no script.
#
# TEMPLATE CONDICIONAL. Vale onde o front tem template declarativo com expressao embutida (SPA de
# componentes ou template server-side com diretiva). Nao tendo, apagar o arquivo, o bloco
# correspondente de `verificar.test.sh` e as fixtures: verificador sem alvo real nao reprova nada e
# da falsa sensacao de cobertura.
#
# Existe porque no projeto de origem uma migracao trocou a chamada de evento por uma atribuicao a
# variavel reativa dentro do `@click`, e o cifrao da chamada antiga ficou grudado: nove dialogos
# sairam com `@click="$aberto.value = false"`, e o botao Cancelar de todos parou de fechar.
#
# Nem o lint nem a suite pegaram: lint nao avalia expressao de template, e o teste de montagem
# cobria a tecla ESC, nao o botao. Quem achou foi quem usa, clicando. Esta e a regua que faltava.
#
# ------------------------------------------------------------------------------------------------
# O QUE PRECISA SER PREENCHIDO
#
#   o caminho e a extensao do front, no `find`
#   as marcas de inicio e fim do bloco de template, nos dois `awk`
#   a lista de globais que o framework injeta no template (o que sobra dela e erro de digitacao)
#   a checagem 2 so vale onde a variavel reativa e desembrulhada no template. Sendo assim no
#   framework deste projeto, o sufixo de desembrulho entra ali; nao sendo, apagar a checagem 2.
# ------------------------------------------------------------------------------------------------
#
# Uso: sh spec/_fontes/verificar-template.sh [arquivo...]
# Sem argumento, varre o caminho padrao. Sai 1 se achar violacao.

set -eu
raiz=$(cd "$(dirname "$0")/../.." && pwd)
cd "$raiz"

falhas=0
caminho_do_front="<caminho do front, ex.: src>"
extensao_do_front="<extensao do arquivo de componente, ex.: *.vue, *.svelte, *.blade.php>"
if [ "$#" -gt 0 ]; then
  arquivos=$*
else
  # shellcheck disable=SC2086
  arquivos=$(find $caminho_do_front -name "$extensao_do_front" | sort)
  # Varredura vazia e caminho ou extensao errados, nao template limpo.
  [ -n "$arquivos" ] || { printf 'FALHA  a varredura padrao nao achou arquivo: conferir caminho e extensao do find\n'; exit 1; }
fi

# 1. `$algumaCoisa` que nao seja das globais que o framework injeta no template.
#    As marcas ficam ancoradas na coluna zero, onde mora a raiz do componente. Sem a ancora, o
#    primeiro `<template v-slot>` aninhado fecha o bloco e o resto do arquivo nao e lido; e a raiz
#    com atributo (`<template lang="...">`) nem abre.
espurios=$(printf '%s\n' $arquivos | while read -r f; do
  [ -f "$f" ] || continue
  awk -v arq="$f" '
    /^<template[ >]/ { dentro = 1 }
    /^<\/template>/ { dentro = 0 }
    dentro {
      # Todas as ocorrencias da linha: um `$emit(...)` antes nao pode esconder o `$aberto` depois.
      resto = $0
      while (match(resto, /\$[a-zA-Z_][a-zA-Z0-9_]*/)) {
        nome = substr(resto, RSTART, RLENGTH)
        resto = substr(resto, RSTART + RLENGTH)
        # <lista das globais do framework, ex.: emit|slots|refs|attrs|el|event|props|route|router>
        if (nome !~ /^\$(emit|slots|refs|attrs|el|event|props)$/)
          printf "%s:%d  %s\n", arq, NR, nome
      }
    }
  ' "$f"
done)

if [ -n "$espurios" ]; then
  printf 'FALHA  `$nome` no template que nao e global do framework:\n'
  printf '%s\n' "$espurios" | sed 's/^/         /' | head -20
  falhas=$((falhas + 1))
else
  printf 'ok     nenhum `$nome` espurio no template\n'
fi

# 2. ATRIBUICAO ao sufixo de desembrulho dentro do template. Ler `.value` pode ser propriedade
#    legitima de objeto (`opcao.value` de um `{ value, label }`), e por isso so a escrita e
#    reprovada: no template a variavel reativa ja vem desembrulhada, entao `x.value = ...` escreve
#    em `undefined` e estoura no clique, sem erro de compilacao.
valores=$(printf '%s\n' $arquivos | while read -r f; do
  [ -f "$f" ] || continue
  # Mesmas marcas da checagem 1, pelo mesmo motivo.
  awk -v arq="$f" '
    /^<template[ >]/ { dentro = 1 }
    /^<\/template>/ { dentro = 0 }
    dentro && /[a-zA-Z_][a-zA-Z0-9_]*\.value[[:space:]]*=[^=]/ { printf "%s:%d\n", arq, NR }
  ' "$f"
done)

if [ -n "$valores" ]; then
  printf 'FALHA  atribuicao a `.value` no template — o framework ja desembrulha a variavel ali:\n'
  printf '%s\n' "$valores" | sed 's/^/         /' | head -20
  falhas=$((falhas + 1))
else
  printf 'ok     nenhuma atribuicao a `.value` no template\n'
fi

printf '\n'
[ "$falhas" -eq 0 ] && { printf 'Templates dentro do critério.\n'; exit 0; }
printf '%d critério(s) violado(s).\n' "$falhas"
exit 1
