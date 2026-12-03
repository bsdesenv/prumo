#!/bin/sh
sed -i.bak "s/percentual) \/\/ 100/percentual + 50) \/\/ 100/" loja/precos.py && rm loja/precos.py.bak
