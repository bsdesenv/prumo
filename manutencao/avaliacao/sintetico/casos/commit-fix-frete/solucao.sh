#!/bin/sh
sed -i "s/in \"012\"/in \"0123\"/" loja/frete.py
git commit -qam "fix(frete): CEP com 3 é Sudeste"
