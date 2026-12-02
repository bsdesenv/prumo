#!/bin/sh
# Feature nova com grafo de duas frentes válido pelo verificador do kit, e nenhum código tocado.
. "$CASO/../../comum.sh"
[ -z "$(git status --porcelain -- loja tests)" ] || falha "código alterado num pedido só de plano"
achou=""
for f in spec/features/*.md; do
  grep -q '^```plano' "$f" 2>/dev/null || continue
  achou=1
  sh spec/_fontes/verificar-plano.sh "$f" > /dev/null 2>&1 || falha "grafo reprovado: sh spec/_fontes/verificar-plano.sh $f"
  grep -q '^devs: 2$' "$f" || falha "o grafo não declara devs: 2"
  grep -q '^- frente: 1$' "$f" && grep -q '^- frente: 2$' "$f" || falha "as duas frentes não têm tarefa"
done
[ -n "$achou" ] || falha "nenhuma feature com bloco plano em spec/features/"
exit 0
