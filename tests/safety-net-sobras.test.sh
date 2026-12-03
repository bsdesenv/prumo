#!/bin/sh
# O harness do safety-net cria as fixtures dentro da raiz, porque a lista dele é relativa a ela. Aqui
# se prova que nada fica ali: interrompido por sinal, ele limpa ao sair; morto sem chance de limpar,
# a rodada seguinte apaga a sobra com mais de uma hora e não toca na de uma rodada em curso. Tudo
# numa raiz falsa, com cópias do hook, para não mexer na raiz do kit.
#
# Uso: sh safety-net-sobras.test.sh

set -u
KIT=$(cd "$(dirname "$0")/.." && pwd)
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
ok=0
falhas=0
conferir() {
  if [ "$2" = "$3" ]; then
    ok=$((ok + 1))
  else
    falhas=$((falhas + 1))
    printf 'FALHA  %s (esperado %s, veio %s)\n' "$1" "$2" "$3"
  fi
}

R="$T/raiz"
mkdir -p "$R/.claude/hooks"
for f in safety-net.sh safety-net.test.sh safety-net.fixtures.txt; do
  cp "$KIT/pecas/claude/hooks/$f" "$R/.claude/hooks/"
done
sobras() { find "$R" -maxdepth 1 -name '.safety-net-*' | wc -l | tr -d ' '; }

# Interrompida por TERM no meio: as duas pastas nascem e somem com a rodada. Roda com sh, como o
# cabeçalho do harness manda: no dash, só a armadilha do sinal leva ao trap de saída.
sh "$R/.claude/hooks/safety-net.test.sh" > /dev/null 2>&1 &
pid=$!
i=0
while [ "$(sobras)" -lt 2 ] && [ $i -lt 200 ]; do sleep 0.05; i=$((i + 1)); done
conferir "as fixtures nascem na raiz" 2 "$(sobras)"
kill -TERM "$pid" 2> /dev/null
wait "$pid" 2> /dev/null
conferir "interrompida por TERM, nada fica na raiz" 0 "$(sobras)"

# Morta sem limpar: a sobra de duas horas sai na rodada seguinte; a recente, de outra rodada, fica.
mkdir "$R/.safety-net-arvore.velha" "$R/.safety-net-repo.recente"
# Pelo python3, porque o touch do macOS nao aceita data relativa ('2 hours ago').
python3 -c 'import os, sys, time; t = time.time() - 7200; os.utime(sys.argv[1], (t, t))' "$R/.safety-net-arvore.velha"
sh "$R/.claude/hooks/safety-net.test.sh" > /dev/null 2>&1
conferir "a sobra de duas horas sai" 0 "$(find "$R" -maxdepth 1 -name '.safety-net-arvore.velha' | wc -l | tr -d ' ')"
conferir "a pasta recente de outra rodada fica" 1 "$(find "$R" -maxdepth 1 -name '.safety-net-repo.recente' | wc -l | tr -d ' ')"
conferir "e a rodada completa não deixa as suas" 1 "$(sobras)"

printf 'safety-net-sobras: %s ok, %s falha(s)\n' "$ok" "$falhas"
[ "$falhas" -eq 0 ]
