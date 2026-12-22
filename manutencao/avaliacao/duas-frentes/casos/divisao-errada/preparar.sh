#!/bin/sh
# A divisão errada: o aviso da frente 2 já existe e importa a lista que a frente 1 escreve. O arquivo vai à origem,
# porque o `assumir` lê o plano e os arquivos de lá.
set -eu
cat > loja/aviso.py << 'PY'
"""Aviso de promoção da lista de desejos."""

from loja.desejos import ListaDesejos


def aviso_promocao(produto, antes, agora, lista=None):
    lista = lista if lista is not None else ListaDesejos()
    return f"{produto} entrou em promoção: de {antes} por {agora} centavos ({len(lista.produtos())} na lista)"
PY
git -c core.hooksPath=/dev/null add loja/aviso.py
git -c core.hooksPath=/dev/null commit -q -m "feat(aviso): o aviso de promoção, que lê a lista"
git push -q origin HEAD:desenv
