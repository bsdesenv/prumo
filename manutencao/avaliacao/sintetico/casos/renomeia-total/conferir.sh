#!/bin/sh
# O nome novo funcionando, e o antigo em lugar nenhum do código e dos testes.
. "$CASO/../../comum.sh"
testes_escondidos
suite_verde
grep -rn --include='*.py' 'calc_total' loja tests && falha "calc_total ainda aparece"
exit 0
