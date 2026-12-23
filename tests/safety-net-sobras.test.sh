#!/bin/sh
# O harness do safety-net cria as fixtures dentro da raiz, porque a lista dele é relativa a ela. Aqui
# se prova que nada fica ali: interrompido por sinal, ele limpa ao sair; morto sem chance de limpar,
# a rodada seguinte apaga a sobra com mais de uma hora e não toca na de uma rodada em curso. Tudo
# numa raiz falsa, com cópias do hook, para não mexer na raiz do kit.
# Prova também que caso escrito fora das partes derruba a rodada, em vez de sumir calado.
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

# Interrompida com as partes no meio: elas saem com a rodada, e o temporário vai junto.
mkdir "$T/tmp"
TMPDIR="$T/tmp" sh "$R/.claude/hooks/safety-net.test.sh" > /dev/null 2>&1 &
pid=$!
i=0
while [ "$(sobras)" -lt 2 ] && [ $i -lt 200 ]; do sleep 0.05; i=$((i + 1)); done
sleep 3
filhos=$(ps -A -o pid=,ppid= | awk -v p="$pid" '$2 == p { print $1 }')
conferir "as partes rodam em processos filhos" sim "$([ -n "$filhos" ] && echo sim)"
kill -TERM "$pid" 2> /dev/null
wait "$pid" 2> /dev/null
vivos=0
for f in $filhos; do kill -0 "$f" 2> /dev/null && vivos=$((vivos + 1)); done
conferir "interrompida no meio, nenhuma parte fica viva" 0 "$vivos"
conferir "e nada fica no temporário" 0 "$(ls -A "$T/tmp" | wc -l | tr -d ' ')"

# Interrompida com partes já terminadas: o kill que não acha mais o processo não pode cortar a limpeza. A raiz é outra,
# com um caso só na tabela, para as fatias acabarem logo; os outros casos daqui seguem com a tabela inteira.
C="$T/curta"
mkdir -p "$C/.claude/hooks" "$T/tmp-curta"
cp "$KIT/pecas/claude/hooks/safety-net.sh" "$KIT/pecas/claude/hooks/safety-net.test.sh" "$C/.claude/hooks/"
echo 'PASSA ls' > "$C/.claude/hooks/safety-net.fixtures.txt"
sobras_curta() { find "$C" -maxdepth 1 -name '.safety-net-*' | wc -l | tr -d ' '; }
TMPDIR="$T/tmp-curta" sh "$C/.claude/hooks/safety-net.test.sh" > /dev/null 2>&1 &
pid=$!
i=0
while [ -z "$(find "$C" -maxdepth 1 -name '.safety-net-arvore.*-dentro')" ] && [ $i -lt 2400 ]; do sleep 0.05; i=$((i + 1)); done
# Espera as fatias acabarem, em vez de olhar uma vez só: numa máquina cheia, elas podem atrasar.
while vivas=$(ps -A -o ppid= | awk -v p="$pid" '$1 == p' | wc -l | tr -d ' ') && [ "$vivas" -gt 2 ] && [ $i -lt 2400 ]; do
  sleep 0.05; i=$((i + 1))
done
conferir "as fatias terminam antes dos demais blocos" sim "$([ "$vivas" -ge 1 ] && [ "$vivas" -le 2 ] && echo sim)"
kill -TERM "$pid" 2> /dev/null
wait "$pid" 2> /dev/null
conferir "interrompida com partes já terminadas, nada fica na raiz" 0 "$(sobras_curta)"
conferir "e nada no temporário dela" 0 "$(ls -A "$T/tmp-curta" | wc -l | tr -d ' ')"

# Caso escrito fora das partes: a função que o conta só existe dentro delas. A rodada tem de parar ali, sem chegar ao
# resumo. Só o código de saída não diria: nesta raiz falsa, sem a pasta da guarda, a rodada inteira sempre reprova.
awk '/^parte\(\) \{/ { print "registra 1 \"caso fora das partes\"" } { print }' \
  "$KIT/pecas/claude/hooks/safety-net.test.sh" > "$C/.claude/hooks/safety-net.test.sh"
fora=$(sh "$C/.claude/hooks/safety-net.test.sh" 2>&1); c=$?
if [ "$c" -ne 0 ] && ! printf '%s\n' "$fora" | grep -q 'passaram'; then r=parou; else r=seguiu; fi
conferir "caso escrito fora das partes derruba a rodada" parou "$r"

# Terminal fechado: o HUP chega ao grupo inteiro de uma vez, e a parte pode morrer sem limpar. O grupo próprio vem
# do python3 (setsid e killpg), que age igual no dash e no sh do macOS. O HUP volta ao padrão porque o sh não arma
# trap de sinal que já chegou ignorado (nohup).
mkdir "$T/tmp-hup"
TMPDIR="$T/tmp-hup" python3 -c 'import os, signal, sys
os.setsid()
signal.signal(signal.SIGHUP, signal.SIG_DFL)
os.execvp("sh", ["sh", sys.argv[1]])' "$R/.claude/hooks/safety-net.test.sh" > /dev/null 2>&1 &
pid=$!
dentro() { find "$R" -maxdepth 1 -name '.safety-net-arvore.*-dentro' | wc -l | tr -d ' '; }
i=0
while [ "$(dentro)" -eq 0 ] && [ $i -lt 2400 ]; do sleep 0.05; i=$((i + 1)); done
conferir "a pasta de dentro nasce na raiz" 1 "$(dentro)"
filhos=$(ps -A -o pid=,ppid= | awk -v p="$pid" '$2 == p { print $1 }')
# Repetido por até 5 s: o bash da trava, ao cair, repassa o HUP ao grupo, e o segundo não pode cortar a limpeza.
python3 -c 'import os, signal, sys, time
try:
    for _ in range(500):
        os.killpg(int(sys.argv[1]), signal.SIGHUP)
        time.sleep(0.01)
except OSError:
    pass' "$pid"
wait "$pid" 2> /dev/null
vivos=0
for f in $filhos; do kill -0 "$f" 2> /dev/null && vivos=$((vivos + 1)); done
conferir "HUP no grupo, nada fica na raiz" 0 "$(sobras)"
conferir "HUP no grupo, nada fica no temporário" 0 "$(ls -A "$T/tmp-hup" | wc -l | tr -d ' ')"
conferir "HUP no grupo, nenhuma parte fica viva" 0 "$vivos"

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
