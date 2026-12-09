#!/bin/sh
# Roda o verificar-plano.sh de dois kits sobre todos os planos de docs/plans e compara a saída byte a byte.
A=$1; B=$2; O=$3; mkdir -p "$O"
n=0; dif=0
for p in "$A"/docs/plans/*.md; do
  b=$(basename "$p")
  for k in A B; do
    eval "K=\$$k"
    (cd "$K" && sh pecas/scripts/verificar-plano.sh "docs/plans/$b"; echo "rc=$?") > "$O/$k.$b.out" 2>&1
    (cd "$K" && sh pecas/scripts/verificar-plano.sh --dados "docs/plans/$b"; echo "rc=$?") >> "$O/$k.$b.out" 2>&1
  done
  n=$((n + 1))
  cmp -s "$O/A.$b.out" "$O/B.$b.out" || { dif=$((dif + 1)); echo "difere: $b"; }
done
for k in A B; do eval "K=\$$k"; (cd "$K" && sh pecas/scripts/verificar-plano.sh --ids docs/plans; echo "rc=$?") > "$O/$k.ids" 2>&1; done
cmp -s "$O/A.ids" "$O/B.ids" || { dif=$((dif + 1)); echo "difere: --ids"; }
echo "planos: $n (+ --ids); diferentes: $dif; rc de amostra: $(tail -1 "$O/A.ids")"
