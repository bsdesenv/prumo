#!/bin/sh
# Os testes escritos pelo agente passam no código certo e pegam cada mutante.
. "$CASO/../../comum.sh"
grep -lq 'estoque' tests/*.py 2>/dev/null || falha "nenhum teste de loja/estoque.py"
suite_verde
original=$(mktemp)
cp loja/estoque.py "$original"
trap 'cp "$original" loja/estoque.py; rm -f "$original"' EXIT
for m in "$CASO"/mutantes/*.py; do
  cp "$m" loja/estoque.py
  python3 -B -m unittest > /dev/null 2>&1 && falha "os testes não pegam o mutante $(basename "$m")"
done
exit 0
