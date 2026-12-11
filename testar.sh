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

ok=0
falhas=""
for t in $(git ls-files --cached --others --exclude-standard '*.test.py' '*.test.sh' '*.test.mjs'); do
  case $t in
    *.py) cmd=python3 ;;
    *.mjs) cmd=node ;;
    *) case $(head -1 "$t") in *bash*) cmd=bash ;; *) cmd=sh ;; esac ;;
  esac
  saida=$($cmd "$t" 2>&1); cod=$?
  if [ "$cod" -eq 0 ]; then
    ok=$((ok + 1))
    [ "$VERBOSO" -eq 1 ] && printf 'ok     %s: %s\n' "$t" "$(printf '%s\n' "$saida" | grep . | tail -1)"
  else
    falhas="$falhas $t"
    # Os casos que falharam vêm antes do fim da saída: o harness que segue imprimindo os verdes
    # empurra a falha para fora das últimas linhas.
    printf 'FALHA  %s%s\n' "$t" "$(codigo "$cod")"
    if [ -z "$saida" ]; then
      echo "       (saída vazia)"
    else
      printf '%s\n' "$saida" | grep -E 'FALHA|falhou|Traceback' | head -20 | sed 's/^/     ! /'
      printf '%s\n' "$saida" | tail -15 | sed 's/^/       /'
    fi
  fi
done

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
echo "testar: $ok harnesses verdes"
