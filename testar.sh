#!/bin/sh
# Roda todos os harnesses do kit e sai 1 se algum falhar. É o que o CI chama, e o que se roda antes
# de dar uma mudança no kit por pronta.
#
# Harness é todo `*.test.py`, `*.test.sh` e `*.test.mjs` versionado ou novo (fora do ignore): peça
# nova entra sozinha, sem lista para esquecer de atualizar. Cada um roda pelo interpretador do
# próprio shebang, porque nem todos têm bit de execução.
#
# Uso (de qualquer diretório): sh testar.sh [-v]
# Sem -v, a rodada verde imprime só o resumo: a linha de cada harness verde não ocupa o contexto de quem lê.
# Com -v, cada harness verde ganha a sua linha, como antes. A falha aparece igual nos dois modos.

set -u
VERBOSO=0
[ "${1:-}" = -v ] && VERBOSO=1
cd "$(dirname "$0")" || exit 1

# Fora do CI, o portão local só roda com os ganchos ligados e a lista de termos apontada (D3). Sem eles,
# o commit e o push não passam pela trava, e a conferência para antes dos harnesses com a instrução.
# A lista não é impressa: a trava responde só pelo código de saída (2 = sem lista).
if [ "${GITHUB_ACTIONS:-}" != true ]; then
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
# Os que medem o relógio com teto de 60 ms (SERIAIS) não rodam na fase em paralelo: sob a carga de 8 harnesses
# o relógio passa do teto. Rodam depois dela, sozinhos, um por vez, na ordem de SERIAIS, e contam como os
# demais. Aqui o nome que não está na lista é erro: o harness de relógio que sai do portão sem aviso não passa.
# O safety-net.test.sh (teto de 2 s, com folga) e os de prazo de espera ficam na fase em paralelo.
LONGOS='tests/instalacao.test.sh
tests/guarda-mutacao.test.py
pecas/claude/hooks/safety-net.test.sh
tests/safety-net-sobras.test.sh
pecas/opencode/plugins/safety-net.test.mjs'
SERIAIS='tests/guarda-tempo.test.py
tests/guarda-entrada.test.py
tests/guarda-segredo.test.py'
INICIO=$(date +%s)
T=$(mktemp -d) || exit 1
trap 'rm -rf "$T"' EXIT
JOBS=$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 4)
[ "$JOBS" -gt 8 ] && JOBS=8
[ "$JOBS" -lt 1 ] && JOBS=1
git ls-files -z --cached --others --exclude-standard '*.test.py' '*.test.sh' '*.test.mjs' | tr '\0' '\n' > "$T/lista"
printf '%s\n' "$LONGOS" > "$T/longos"
printf '%s\n' "$SERIAIS" > "$T/seriais"
# Nome de SERIAIS fora da lista: erro antes de rodar qualquer harness.
awk 'FILENAME == ARGV[1] { S[++ns] = $0; next }
  { achou[$0] = 1 }
  END { for (i = 1; i <= ns; i++) if (!(S[i] in achou)) { print "testar: harness de relógio fora da lista: " S[i] > "/dev/stderr"; r = 1 }
        exit r }' "$T/seriais" "$T/lista" || exit 1
cat > "$T/rodar.sh" <<'SH'
# rodar.sh PASTA N HARNESS: roda o harness pelo interpretador do próprio tipo; saída e código vão à PASTA,
# em N.out e N.cod
[ $# -ge 3 ] || exit 0
d=$1; i=$2; h=$3
case $h in
  *.py) cmd=python3 ;;
  *.mjs) cmd=node ;;
  *) case $(head -1 "$h") in *bash*) cmd=bash ;; *) cmd=sh ;; esac ;;
esac
# O exec põe o harness no lugar do subshell: a linha "Killed" do shell que o recolhe sai no stderr do
# xargs, e não na saída do harness.
( exec $cmd "$h" ) > "$d/$i.out" 2>&1 < /dev/null
echo $? > "$d/$i.cod"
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
  }' "$T/seriais" "$T/longos" "$T/lista" | tr '\n' '\0' | xargs -0 -n 2 -P "$JOBS" sh "$T/rodar.sh" "$T"
tr '\n' '\0' < "$T/pares-seriais" | xargs -0 -n 2 -P 1 sh "$T/rodar.sh" "$T"

ok=0
falhas=""
i=0
while IFS= read -r t; do
  i=$((i + 1))
  cod=$(cat "$T/$i.cod" 2>/dev/null)
  case $cod in '' | *[!0-9]*) cod= ;; esac
  saida=$(cat "$T/$i.out" 2>/dev/null)
  if [ "$cod" = 0 ]; then
    ok=$((ok + 1))
    [ "$VERBOSO" -eq 1 ] && printf 'ok     %s: %s\n' "$t" "$(printf '%s\n' "$saida" | grep . | tail -1)"
  else
    falhas="$falhas $t"
    # Sem código, o runner não chegou ao fim (morto, ou o xargs parou): o harness não rodou até o fim.
    if [ -z "$cod" ]; then quando=' (não rodou)'; else quando=$(codigo "$cod"); fi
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

if [ -n "$falhas" ]; then
  echo "testar: $ok verdes, falharam:$falhas"
  exit 1
fi
echo "testar: $ok harnesses verdes em $(($(date +%s) - INICIO))s"
