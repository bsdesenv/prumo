#!/bin/sh
# TEMPLATE. Copiar para spec/_fontes/verificar-inventario.sh e preencher os <...>.
#
# Confronta cada nome citado na skill de inventário com o disco. É a trava que impede o arquivo
# cuja única função é dar o nome exato de dar o nome errado. Divergência de nome é o defeito mais
# barato de detectar e o mais caro de consumir: um agente que pergunta "o nome exato" e recebe o
# errado gasta o turno inteiro atrás de um arquivo que não existe.
#
# Uso: sh spec/_fontes/verificar-inventario.sh
# Sai 1 se achar qualquer citação sem lastro. Chamado pela checagem 3 da skill `spec-analyze`.
#
# ------------------------------------------------------------------------------------------------
# O QUE PRECISA SER PREENCHIDO
#
#   skill=          o diretório da skill de inventário deste projeto
#   os conferir()   um por categoria de nome que o inventário cita: cada um recebe um rótulo,
#                   o padrão que reconhece a citação, e o comando que lista o que existe no disco
#
# Apagar as categorias que não existem neste stack. Categoria que sobra sem alvo real não reprova
# nada e dá falsa sensação de cobertura.
#
# TRÊS DECISÕES QUE NÃO SE MEXEM SEM MOTIVO:
#
#   1. O recorte das linhas que afirmam ausência. Inventário costuma ter uma seção listando o que
#      NÃO existe (rota comentada, classe removida), para ninguém reintroduzir achando que faltava.
#      Citar o nome ali é o conteúdo, não uma referência a resolver.
#   2. POSIX puro, rodado com `sh`. Nada de `<(...)`, que não existe em dash.
#   3. Dois `mktemp` nomeados, e não um diretório temporário apagado em bloco na saída. O
#      `safety-net` bloqueia remoção recursiva e forçada justamente para que ela não exista no
#      projeto, e script que carrega uma internamente é um buraco na trava, ainda que o alvo seja
#      um temporário próprio.
# ------------------------------------------------------------------------------------------------

set -eu
raiz=$(cd "$(dirname "$0")/../.." && pwd)
cd "$raiz"
skill="<caminho da skill de inventário, ex.: .claude/skills/meu-projeto>"
falhas=0

# Falha fechada: sem a skill não há citação para conferir, e "nada citado" não pode passar por "tudo ok".
if [ ! -f "$skill/SKILL.md" ]; then
  printf 'FALHA  %s/SKILL.md nao existe: sem ele o inventario nao confere nada. Corrigir a variavel skill.\n' "$skill"
  exit 1
fi
corpo=$( { cat "$skill/SKILL.md"; for ref in "$skill/references/"*.md; do [ -f "$ref" ] && cat "$ref"; done; } \
  | sed '/[Nn]ão existe/,/^$/d')

citados=$(mktemp); reais=$(mktemp); erros=$(mktemp)
trap 'rm -f "$citados" "$reais" "$erros"' EXIT INT TERM

conferir() {
  rotulo=$1; padrao=$2; achador=$3
  printf '%s' "$corpo" | grep -oE "$padrao" | tr -d '`' | sort -u > "$citados"
  # O achador que falha não pode virar "nada existe no disco" calado: a saída dele é lida só se ele saiu 0
  # e não escreveu em stderr. O segundo corte cobre o pipeline (`find | sed`), onde o sh POSIX não tem
  # pipefail e o status é o do último comando: o find que erra no caminho sai 0 pelo sed. Achador que
  # funciona não escreve em stderr; o que escreveu falhou, e a mensagem dele aparece abaixo.
  if ! ( eval "$achador" ) > "$reais" 2> "$erros" || [ -s "$erros" ]; then
    printf 'FALHA  %s: o achador falhou, sem ele nada foi conferido\n' "$rotulo"
    sed 's/^/         /' "$erros"
    falhas=$((falhas + 1))
    return 0
  fi
  sort -u -o "$reais" "$reais"
  mortos=$(comm -23 "$citados" "$reais")
  if [ -n "$mortos" ]; then
    printf 'FALHA  %s citado(s) e inexistente(s):\n' "$rotulo"
    printf '%s\n' "$mortos" | sed 's/^/         /'
    falhas=$((falhas + 1))
  else
    printf 'ok     %s\n' "$rotulo"
  fi
}

# Exemplos. Trocar caminho, extensão e sufixo pelos deste stack.
conferir "controller" '`[A-Z][A-Za-z]*Controller`' \
  "find <caminho dos controllers> -name '*.<ext>' | sed 's#.*/##' | sed 's/\.<ext>//'"
conferir "form request" '`[A-Z][A-Za-z]*Request`' \
  "find <caminho das validações> -name '*.<ext>' | sed 's#.*/##' | sed 's/\.<ext>//'"

# Arquivo de view ou componente, citado com extensão. Nome com `*` (família comprimida) não casa o
# padrão e sai de fora sozinho, que é o certo: curinga não é citação de nome exato.
conferir "arquivo de view" '[A-Za-z][A-Za-z0-9_]*\.<ext do front>' \
  "find <caminho do front> -name '*.<ext do front>' | sed 's#.*/##'"

# Rota do front, se houver roteador declarativo. Só linha de tabela conta: a nota que explica a
# própria convenção cita um nome de exemplo, e lê-la como citação faz a checagem reprovar por causa
# da instrução que a sustenta.
sed -n '/^## <seção de rotas>/,$p' "$skill/references/frontend.md" 2>/dev/null | grep '^|' \
  | grep -oE "\`'[a-z_0-9]+'\`" | tr -d "\`'" | sort -u > "$citados"
arquivo_de_rotas="<arquivo de rotas do front>"
grep -vE "^[[:space:]]*//" "$arquivo_de_rotas" \
  | grep -oE "name: *'[a-z_0-9]+'" | sed "s/name: *'//; s/'//" | sort -u > "$reais"
mortas=$(comm -23 "$citados" "$reais")
if [ -n "$mortas" ]; then
  printf 'FALHA  rota do front citada e inexistente:\n'
  printf '%s\n' "$mortas" | sed 's/^/         /'
  falhas=$((falhas + 1))
else
  printf 'ok     rota do front\n'
fi

printf '\n'
[ "$falhas" -eq 0 ] && { printf 'Inventário sem citação morta.\n'; exit 0; }
printf '%d categoria(s) com citação morta. O código manda: corrigir a skill.\n' "$falhas"
exit 1
