#!/bin/sh
# Roda todos os harnesses do kit e sai 1 se algum falhar. É o que o CI chama, e o que se roda antes
# de dar uma mudança no kit por pronta.
#
# Harness é todo `*.test.py`, `*.test.sh` e `*.test.mjs` versionado ou novo (fora do ignore): peça
# nova entra sozinha, sem lista para esquecer de atualizar. Cada um roda pelo interpretador do
# próprio shebang, porque nem todos têm bit de execução.
#
# Uso (de qualquer diretório): sh testar.sh
# Com TESTAR_SEM_MANUTENCAO=1, os harnesses de manutencao/ ficam de fora: é a ferramenta do
# mantenedor, que não vai no pacote. A rodada do macOS no CI prova o que se instala, e a
# manutenção roda no Linux, como o passo da trava de genérico.

set -u
cd "$(dirname "$0")" || exit 1

ok=0
fora=0
falhas=""
for t in $(git ls-files --cached --others --exclude-standard '*.test.py' '*.test.sh' '*.test.mjs'); do
  case $t in
    manutencao/*) if [ -n "${TESTAR_SEM_MANUTENCAO:-}" ]; then fora=$((fora + 1)); continue; fi ;;
  esac
  case $t in
    *.py) cmd=python3 ;;
    *.mjs) cmd=node ;;
    *) case $(head -1 "$t") in *bash*) cmd=bash ;; *) cmd=sh ;; esac ;;
  esac
  saida=$($cmd "$t" 2>&1)
  if [ $? -eq 0 ]; then
    ok=$((ok + 1))
    printf 'ok     %s: %s\n' "$t" "$(printf '%s\n' "$saida" | grep . | tail -1)"
  else
    falhas="$falhas $t"
    # Os casos que falharam vêm antes do fim da saída: o harness que segue imprimindo os verdes
    # empurra a falha para fora das últimas linhas.
    printf 'FALHA  %s\n' "$t"
    printf '%s\n' "$saida" | grep -E 'FALHA|falhou|Traceback' | head -20 | sed 's/^/     ! /'
    printf '%s\n' "$saida" | tail -15 | sed 's/^/       /'
  fi
done

if [ "$fora" -gt 0 ]; then
  echo "testar: $fora harness(es) de manutencao/ fora, pelo TESTAR_SEM_MANUTENCAO"
fi
if [ -n "$falhas" ]; then
  echo "testar: $ok verdes, falharam:$falhas"
  exit 1
fi
echo "testar: $ok harnesses verdes"
