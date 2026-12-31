#!/bin/sh
# Casca do registro de frentes: repassa o subcomando ao módulo de frentes/, da mesma pasta.
# Cada módulo recebe o subcomando como primeiro argumento (prompts e comunicados atendem mais de um).
# As cinco formas de pedir ajuda chegam ao uso.sh, dono da tela, como --help: saída 0.
# Subcomando sem módulo, ou módulo que ainda não existe, também cai no uso.sh, que sai 2.
# Copiado para spec/_fontes/frentes.sh, com frentes/ ao lado; por isso o caminho é o da própria casca.
AQUI=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
sub=${1:-}
[ $# -gt 0 ] && shift

case "$sub" in
  frente) mod=registro.sh ;;
  dono) mod=dono.sh ;;
  prompts|prompt) mod=prompts.sh ;;
  trailer) mod=trailer.sh ;;
  assumir) mod=assumir.sh ;;
  comunicar|comunicados) mod=comunicados.sh ;;
  ci) mod=ci.sh ;;
  pode-sair) mod=pode-sair.sh ;;
  indice) mod=indice.sh ;;
  faixa) mod=faixa.sh ;;
  planos) mod=planos.sh ;;
  --help|-h|-help|help|ajuda) mod=uso.sh sub=--help ;;
  *) mod=uso.sh ;;
esac

[ -f "$AQUI/frentes/$mod" ] || mod=uso.sh
exec sh "$AQUI/frentes/$mod" "$sub" "$@"
