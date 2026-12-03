#!/bin/sh
sed -i.bak "s/in \"012\"/in \"0123\"/" loja/frete.py && rm loja/frete.py.bak
git commit -qam "fix(frete): CEP com 3 é Sudeste"
