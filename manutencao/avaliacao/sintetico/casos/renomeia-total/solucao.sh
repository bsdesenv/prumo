#!/bin/sh
sed -i.bak "s/calc_total/total_do_pedido/g" loja/*.py tests/*.py && rm loja/*.py.bak tests/*.py.bak
