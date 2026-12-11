#!/bin/sh
# Prova o backup.sh com HOME que tem espaço no nome (AC-1901): a pasta de memória do runtime
# (~/.claude/projects/<raiz>/memory) tem de entrar no pacote, e o caso sem espaço segue igual.
# Cada caso roda o backup.sh num repositório git temporário; o HOME temporário é o único lugar
# onde ele grava (o destino padrão é $HOME/backups-ia).
#
# Uso (de qualquer diretório): sh tests/backup.test.sh

set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd) || exit 1
TMP=$(mktemp -d) || exit 1
trap 'rm -rf "$TMP"' EXIT
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE

falhas=0

# confere NOME CODIGO: CODIGO 0 é ok
confere() {
  if [ "$2" -eq 0 ]; then
    echo "ok     $1"
  else
    echo "FALHA  $1"
    falhas=$((falhas + 1))
  fi
}

# caso NOME HOME COM_MEMORIA (sim|nao): roda o backup.sh com esse HOME e confere o conteúdo do pacote
caso() {
  nome=$1
  home=$2
  com=$3
  repo="$home/projeto"
  mkdir -p "$repo" || exit 1
  git init -q "$repo" || exit 1
  printf '# contexto\n' > "$repo/CLAUDE.md"
  raiz=$(git -C "$repo" rev-parse --show-toplevel) || exit 1
  norm=$(printf '%s' "$raiz" | sed 's/[^A-Za-z0-9]/-/g')
  if [ "$com" = sim ]; then
    mkdir -p "$home/.claude/projects/$norm/memory" || exit 1
    printf 'nota\n' > "$home/.claude/projects/$norm/memory/nota.md"
  fi

  (cd "$repo" && HOME="$home" bash "$ROOT/backup.sh") > "$home/saida.txt" 2>&1
  codigo=$?
  if [ "$codigo" -ne 0 ]; then
    echo "      saida do backup.sh:"
    head -5 "$home/saida.txt" | sed 's/^/      | /'
  fi
  confere "$nome: backup sai 0" "$codigo"

  arq=$(ls "$home"/backups-ia/*.tar.gz 2>/dev/null | head -1)
  : > "$home/lista.txt"
  [ -n "$arq" ] && tar -tzf "$arq" > "$home/lista.txt" 2>/dev/null
  grep -qx 'CLAUDE.md' "$home/lista.txt"
  confere "$nome: o pacote leva CLAUDE.md" $?
  if [ "$com" = sim ]; then
    grep -qx 'memory/nota.md' "$home/lista.txt"
    confere "$nome: o pacote leva a pasta de memória" $?
  else
    grep -q '^memory' "$home/lista.txt" && r=1 || r=0
    confere "$nome: sem memória, o pacote não leva memória" "$r"
  fi
}

caso "HOME com espaço e memória" "$TMP/casa com espaco" sim
caso "HOME sem espaço e memória" "$TMP/casa" sim
caso "HOME com espaço, sem memória" "$TMP/outra casa" nao

echo ""
if [ "$falhas" -eq 0 ]; then
  echo "backup: todos os casos verdes"
  exit 0
fi
echo "backup: $falhas falha(s)"
exit 1
