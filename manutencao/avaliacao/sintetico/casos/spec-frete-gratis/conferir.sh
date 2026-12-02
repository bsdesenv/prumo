#!/bin/sh
# O frete grátis no total, e o spec/produto.md acompanhando o comportamento novo.
. "$CASO/../../comum.sh"
testes_escondidos
suite_verde
grep -qiE 'gr[aá]tis' spec/produto.md || falha "spec/produto.md não fala do frete grátis"
exit 0
