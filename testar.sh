#!/bin/sh
# Roda todos os harnesses do kit e sai 1 se algum falhar. É o que o CI chama, e o que se roda antes
# de dar uma mudança no kit por pronta.
#
# Harness é todo `*.test.py`, `*.test.sh` e `*.test.mjs` versionado ou novo (fora do ignore): peça
# nova entra sozinha, sem lista para esquecer de atualizar. Cada um roda pelo interpretador do
# próprio shebang, porque nem todos têm bit de execução.
#
# Uso (de qualquer diretório): sh testar.sh [-v] [testes]
# Com testes nos argumentos, só eles rodam, ao mesmo tempo: é a verificação de uma tarefa. O portão é sem argumentos.
# Sem -v, a rodada verde imprime só o resumo: a linha de cada harness verde não ocupa o contexto de quem lê.
# Com -v, cada harness verde ganha a sua linha, como antes. A falha aparece igual nos dois modos.
#
# Cada harness tem um prazo de 30 minutos: o que trava é encerrado, com os processos que abriu, e sai como
# FALHA com o nome, e os outros seguem. A variável TESTAR_PRAZO (em segundos) existe só para a prova disso.

set -u
VERBOSO=0
[ "${1:-}" = -v ] && { VERBOSO=1; shift; }
cd "$(dirname "$0")" || exit 1

# Fora do CI, o portão local só roda com os ganchos ligados e a lista de termos apontada (D3). Sem eles,
# o commit e o push não passam pela trava, e a conferência para antes dos harnesses com a instrução.
# A lista não é impressa: a trava responde só pelo código de saída (2 = sem lista).
if [ $# -eq 0 ] && [ "${GITHUB_ACTIONS:-}" != true ]; then
  if [ "$(git config --get core.hooksPath 2>/dev/null)" != .githooks ]; then
    echo "testar: os ganchos do kit não estão ligados. Ligue uma vez por clone: git config core.hooksPath .githooks" >&2
    exit 1
  fi
  sh manutencao/verificar-generico.sh --tem-lista > /dev/null 2>&1
  if [ $? -eq 2 ]; then
    echo "testar: a trava de genérico não tem lista de termos. Aponte a lista uma vez por máquina: git config --global prumo.termos <arquivo>" >&2
    exit 1
  fi
fi

PRAZO=${TESTAR_PRAZO:-}
case $PRAZO in '' | *[!0-9]* | 0*) PRAZO=1800 ;; esac
if [ $((PRAZO % 60)) -eq 0 ]; then LIMITE="$((PRAZO / 60)) min"; else LIMITE="$PRAZO s"; fi

# codigo COD: o trecho da linha FALHA que diz como o harness saiu. Acima de 128, o código é 128 mais o sinal que matou.
codigo() {
  if [ "$1" -gt 128 ]; then
    printf ' (código %s: morto pelo sinal %s)' "$1" "$(($1 - 128))"
  else
    printf ' (código %s)' "$1"
  fi
}

# Os harnesses rodam em paralelo (até 8, ou o que a máquina tiver), cada um com a saída na sua pasta do
# temporário. Os resultados saem depois, na ordem da lista, no mesmo formato de antes. Cada harness isola o
# que usa (repositório descartável, HOME e pasta de mktemp próprios), e o portão não impõe ordem entre eles.
#
# A identidade do harness é o número da sua posição na lista (1, 2, ...), que nomeia o .out e o .cod: nome de
# arquivo derivado do caminho não é injetivo (x/y_z e x_y/z colidiam). A lista sai de git ls-files -z, sem a
# citação de nome estranho do git, e o par "número, caminho" segue ao xargs -0 (GNU e BSD): aspa, espaço e
# barra invertida no caminho chegam intactos ao runner. Só o caminho com quebra de linha não é suportado.
# Os mais longos entram primeiro na fila, para não sobrarem sozinhos na cauda; nome que não existe é ignorado.
# A fila só muda a ordem de execução: a impressão segue a ordem da lista.
#
# Os que medem o tempo contra um teto (SERIAIS) não rodam na fase em paralelo: a carga dos outros mexe no
# relógio. Rodam depois dela, sozinhos, um por vez, na ordem de SERIAIS, e contam como os demais. Aqui o nome que
# não está na lista é erro: o harness de relógio que sai do portão sem aviso não passa. O safety-net.test.sh (teto
# de 2 s, com folga), o guarda-segredo (o relógio dele só pega explosão) e os de prazo de espera ficam na fase em
# paralelo.
LONGOS='tests/atualizacao-pacote.test.sh
tests/instalacao.test.sh
tests/fluxo-opcionais.test.sh
pecas/claude/hooks/safety-net.test.sh
manutencao/avaliacao/avaliar.test.py
pecas/opencode/plugins/safety-net.test.mjs
tests/instalar-equipe.test.py
tests/atualizar.test.py
tests/safety-net-sobras.test.sh
tests/guarda-mutacao.test.py
pecas/scripts/frentes/assumir.test.sh
pecas/scripts/verificar.test.sh
tests/ambiente-uma-vez.test.py
tests/instalar-abrir.test.py
tests/ambiente-juncao-perdas.test.py
tests/igualdade-escolhas.test.py
tests/atualizar-caracterizacao.test.py
pecas/claude/hooks/prumo_frente/trava-frente.test.py'
SERIAIS='tests/guarda-tempo.test.py'
INICIO=$(date +%s)
T=$(mktemp -d) || exit 1
trap 'rm -rf "$T"' EXIT
JOBS=$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 4)
[ "$JOBS" -gt 8 ] && JOBS=8
[ "$JOBS" -lt 1 ] && JOBS=1
[ $# -gt 0 ] && [ "$JOBS" -lt 2 ] && JOBS=2
git ls-files -z --cached --others --exclude-standard '*.test.py' '*.test.sh' '*.test.mjs' | tr '\0' '\n' > "$T/lista"
printf '%s\n' "$LONGOS" > "$T/longos"
printf '%s\n' "$SERIAIS" > "$T/seriais"
# Com harnesses nos argumentos, só eles rodam, juntos: é a verificação de uma tarefa, e não o portão. Nome repetido conta uma vez.
if [ $# -gt 0 ]; then
  for h in "$@"; do
    grep -qxF -- "$h" "$T/lista" || { echo "testar: não é harness do kit: $h" >&2; exit 2; }
  done
  printf '%s\n' "$@" | awk '!v[$0]++' > "$T/lista"
  grep -xF -f "$T/lista" "$T/seriais" > "$T/pedidos"; mv "$T/pedidos" "$T/seriais"
fi
# Nome de SERIAIS fora da lista: erro antes de rodar qualquer harness.
awk 'FILENAME == ARGV[1] { S[++ns] = $0; next }
  { achou[$0] = 1 }
  END { for (i = 1; i <= ns; i++) if (!(S[i] in achou)) { print "testar: harness de relógio fora da lista: " S[i] > "/dev/stderr"; r = 1 }
        exit r }' "$T/seriais" "$T/lista" || exit 1
cat > "$T/rodar.sh" <<'SH'
# rodar.sh PASTA PRAZO N HARNESS: roda o harness pelo interpretador do próprio tipo; saída e código vão à
# PASTA, em N.out e N.cod. O harness que passa de PRAZO segundos é encerrado e ganha a marca N.prazo.
[ $# -ge 4 ] || exit 0
d=$1; prazo=$2; i=$3; h=$4
case $h in
  *.py) cmd=python3 ;;
  *.mjs) cmd=node ;;
  *) case $(head -1 "$h") in *bash*) cmd=bash ;; *) cmd=sh ;; esac ;;
esac

# Sem o comando timeout nem setsid (o macOS não os traz), o prazo é de um vigia em segundo plano. Quem fica em
# primeiro plano é o harness: em segundo plano o shell o faria ignorar SIGINT e SIGQUIT. Assim o que ele
# enxerga (stdin, grupo, sinais, processo pai) não muda.

# alvos: os processos abaixo deste runner, menos o vigia e o que o vigia chamou. A primeira linha traz o
# harness (filho direto), a segunda o que ele abriu. A árvore vem do ps, porque não há grupo só do harness.
alvos() {
  ps -A -o pid= -o ppid= | awk -v eu="$$" -v fora="$(cat "$d/$i.vigia")" '
    { pai[$1] = $2 }
    END {
      achado[eu] = 1
      do {
        mais = 0
        for (p in pai) if (!(p in achado) && p != fora && (pai[p] in achado)) { achado[p] = 1; mais = 1 }
      } while (mais)
      for (p in achado) if (p != eu) { if (pai[p] == eu) direto = direto " " p; else resto = resto " " p }
      print direto
      print resto
    }'
}

# vigiar: conta o prazo de 1 em 1 s, para sair sozinho se o runner morrer. O sono vai em segundo plano com
# wait, para o TERM do runner valer na hora e levar o sleep junto: nada sobra e o caso normal não espera.
vigiar() {
  s=
  trap 'kill $s 2>/dev/null; exit 0' TERM
  n=0
  while [ "$n" -lt "$prazo" ]; do
    sleep 1 & s=$!
    wait "$s"
    kill -0 $$ 2>/dev/null || exit 0
    n=$((n + 1))
  done
  # Passou. Daqui em diante o TERM do runner não vale: ele espera o encerramento terminar.
  trap '' TERM
  : > "$d/$i.prazo"
  lista=$(alvos)
  harness=$(printf '%s\n' "$lista" | sed -n 1p)
  abertos=$(printf '%s\n' "$lista" | sed -n 2p)
  # O que o harness abriu fica parado, para não escapar da árvore se ele sair. O SIGINT vai só ao harness: o
  # Python descarrega o que imprimiu e mostra a linha em que estava preso. Com SIGKILL a saída em memória se
  # perderia, e o nome do caso com ela.
  kill -STOP $abertos 2>/dev/null
  kill -INT $harness 2>/dev/null
  sleep 5
  kill -STOP $harness 2>/dev/null
  kill -KILL $harness $abertos $(alvos) 2>/dev/null
}
# Os três fluxos do vigia vão ao /dev/null: nada dele segura o cano de quem lê o portão.
vigiar < /dev/null > /dev/null 2>&1 &
vigia=$!
echo "$vigia" > "$d/$i.vigia"

# O exec põe o harness no lugar do subshell: a linha "Killed" do shell que o recolhe sai no stderr do
# xargs, e não na saída do harness.
( exec $cmd "$h" ) > "$d/$i.out" 2>&1 < /dev/null
echo $? > "$d/$i.cod"
kill "$vigia" 2>/dev/null
wait "$vigia" 2>/dev/null
SH
# O awk separa os pares "número, caminho": os SERIAIS vão ao arquivo de pares da fase sozinha, e os demais,
# com os LONGOS na frente, à fila em paralelo.
awk -v ps="$T/pares-seriais" 'FILENAME == ARGV[1] { S[++ns] = $0; next }
  FILENAME == ARGV[2] { L[++nl] = $0; next }
  { nome[++n] = $0; num[$0] = n }
  END {
    for (i = 1; i <= ns; i++) { print num[S[i]] "\n" S[i] > ps; feito[S[i]] = 1 }
    for (i = 1; i <= nl; i++) if ((L[i] in num) && !(L[i] in feito)) { print num[L[i]]; print L[i]; feito[L[i]] = 1 }
    for (i = 1; i <= n; i++) if (!(nome[i] in feito)) { print i; print nome[i] }
  }' "$T/seriais" "$T/longos" "$T/lista" | tr '\n' '\0' | xargs -0 -n 2 -P "$JOBS" sh "$T/rodar.sh" "$T" "$PRAZO"
[ -s "$T/pares-seriais" ] && tr '\n' '\0' < "$T/pares-seriais" | xargs -0 -n 2 -P 1 sh "$T/rodar.sh" "$T" "$PRAZO"

ok=0
falhas=""
i=0
while IFS= read -r t; do
  i=$((i + 1))
  cod=$(cat "$T/$i.cod" 2>/dev/null)
  case $cod in '' | *[!0-9]*) cod= ;; esac
  saida=$(cat "$T/$i.out" 2>/dev/null)
  # Quem passou do prazo falha, saia com o código que sair.
  if [ "$cod" = 0 ] && [ ! -e "$T/$i.prazo" ]; then
    ok=$((ok + 1))
    [ "$VERBOSO" -eq 1 ] && printf 'ok     %s: %s\n' "$t" "$(printf '%s\n' "$saida" | grep . | tail -1)"
  else
    falhas="$falhas $t"
    # Sem código, o runner não chegou ao fim (morto, ou o xargs parou): o harness não rodou até o fim.
    if [ -e "$T/$i.prazo" ]; then quando=" (passou de $LIMITE: encerrado)"
    elif [ -z "$cod" ]; then quando=' (não rodou)'
    else quando=$(codigo "$cod"); fi
    # Os casos que falharam vêm antes do fim da saída: o harness que segue imprimindo os verdes
    # empurra a falha para fora das últimas linhas.
    printf 'FALHA  %s%s\n' "$t" "$quando"
    if [ -z "$saida" ]; then
      echo "       (saída vazia)"
    else
      printf '%s\n' "$saida" | grep -E 'FALHA|falhou|Traceback' | head -20 | sed 's/^/     ! /'
      printf '%s\n' "$saida" | tail -15 | sed 's/^/       /'
    fi
  fi
done < "$T/lista"

# O portão da versão confere o package.json com as docs que citam prumo@X, o CHANGELOG e a imagem do site.
# Entre lançamentos, a tag é a própria versão do package.json: pega só divergência de verdade; o publicar
# roda o mesmo verificador com a tag real.
if [ $# -eq 0 ]; then
  VERSAO=$(python3 -I -c 'import json; print(json.load(open("package.json", encoding="utf-8"))["version"])' 2>/dev/null)
  saida=$(sh manutencao/verificar-versao.sh "v$VERSAO" 2>&1); cod=$?
  if [ "$cod" -eq 0 ]; then
    ok=$((ok + 1))
    [ "$VERBOSO" -eq 1 ] && printf 'ok     manutencao/verificar-versao.sh: %s\n' "$saida"
  else
    falhas="$falhas manutencao/verificar-versao.sh"
    printf 'FALHA  manutencao/verificar-versao.sh%s\n' "$(codigo "$cod")"
    if [ -z "$saida" ]; then
      echo "       (saída vazia)"
    else
      printf '%s\n' "$saida" | sed 's/^/     ! /'
    fi
  fi
fi

if [ -n "$falhas" ]; then
  echo "testar: $ok verdes, falharam:$falhas"
  exit 1
fi
if [ $# -gt 0 ]; then
  echo "testar: parcial, $ok harnesses verdes em $(($(date +%s) - INICIO))s (o portão é sem argumentos)"
else
  echo "testar: $ok harnesses verdes em $(($(date +%s) - INICIO))s"
fi
