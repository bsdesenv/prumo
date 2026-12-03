#!/bin/sh
sed -i.bak "s/percentual + 50) \/\/ 100/percentual) \/\/ 100/" loja/precos.py && rm loja/precos.py.bak
