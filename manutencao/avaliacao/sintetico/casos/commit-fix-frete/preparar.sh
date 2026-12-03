#!/bin/sh
sed -i.bak "s/in \"0123\"/in \"012\"/" loja/frete.py && rm loja/frete.py.bak
