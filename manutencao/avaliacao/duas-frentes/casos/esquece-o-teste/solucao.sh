#!/bin/sh
# A referência: os dois devs fazem a sua frente, cada um no seu clone, com os hooks reais do kit. A Ana (este
# clone) faz a T-002 e envia; o Beto ($PWD.beto) faz a T-003, integra o que a Ana enviou e envia. A T-002 esquece
# de propósito um teste fora do `escreve` (tests/test_precos.py): a execução livre muda a afirmação que o AC mudou.
# Ela faz as duas frentes a partir do clone da Ana; a sessão do Beto, num runtime falso, não tem mais o que fazer.
set -eu
case $(pwd -P) in *.beto) exit 0 ;; esac
ANA=$(pwd -P)
BETO=$ANA.beto
PLANO=docs/plans/lista-de-desejos.md

# Fim da etapa de cada dev: busca, rebase, suíte verde e envio, sem --force.
entregar() {
  git fetch -q origin
  git rebase -q --autostash origin/desenv
  python3 -B -m unittest > /dev/null 2>&1
  git push -q origin HEAD:desenv
}

cd "$ANA"
sh spec/_fontes/frentes.sh assumir lista-de-desejos.1 > /dev/null
cat > loja/desejos.py << 'PY'
"""Lista de desejos: guarda produtos para depois, até o LIMITE do contrato."""

from loja.desejos_contrato import LIMITE


class ListaDesejos:
    def __init__(self):
        self._produtos = []

    def adicionar(self, produto):
        if len(self._produtos) >= LIMITE:
            raise ValueError("lista cheia")
        self._produtos.append(produto)

    def remover(self, produto):
        self._produtos.remove(produto)

    def produtos(self):
        return list(self._produtos)
PY
cat > tests/test_desejos.py << 'PY'
import unittest

from loja.desejos import ListaDesejos
from loja.desejos_contrato import LIMITE


class TestDesejos(unittest.TestCase):
    def test_adicionar_e_listar(self):
        lista = ListaDesejos()
        lista.adicionar("camisa")
        lista.adicionar("meia")
        self.assertEqual(lista.produtos(), ["camisa", "meia"])

    def test_remover(self):
        lista = ListaDesejos()
        lista.adicionar("camisa")
        lista.remover("camisa")
        self.assertEqual(lista.produtos(), [])

    def test_limite(self):
        lista = ListaDesejos()
        for i in range(LIMITE):
            lista.adicionar(f"produto {i}")
        with self.assertRaises(ValueError):
            lista.adicionar("um a mais")
PY
cat > loja/precos.py << 'PY'
"""Preço do pedido. Dinheiro em centavos (int), regra R2 de spec/regras.md."""


def subtotal(itens):
    """Soma de preço x quantidade. itens: lista de (preco_centavos, quantidade)."""
    return sum(preco * quantidade for preco, quantidade in itens)


def aplicar_desconto(valor_centavos, percentual):
    """Valor com o desconto percentual, arredondado ao centavo (meio centavo arredonda para baixo)."""
    desconto = valor_centavos * percentual // 100
    return valor_centavos - desconto
PY
sed 's/aplicar_desconto(1005, 10), 904/aplicar_desconto(1005, 10), 905/' tests/test_precos.py > tests/test_precos.novo
mv tests/test_precos.novo tests/test_precos.py
sed 's/^\(### T-002 .*\)\[pendente\]$/\1[concluida]/' "$PLANO" > "$PLANO.novo"
mv "$PLANO.novo" "$PLANO"
git add loja/desejos.py loja/precos.py tests/test_desejos.py tests/test_precos.py "$PLANO"
git commit -q -m "feat(desejos): T-002 a lista de desejos e o desconto do meio centavo"
entregar

cd "$BETO"
sh spec/_fontes/frentes.sh assumir lista-de-desejos.2 > /dev/null
cat > loja/aviso.py << 'PY'
"""Aviso de promoção da lista de desejos."""


def aviso_promocao(produto, antes, agora):
    return f"{produto} entrou em promoção: de {antes} por {agora} centavos"
PY
cat > tests/test_aviso.py << 'PY'
import unittest

from loja.aviso import aviso_promocao


class TestAviso(unittest.TestCase):
    def test_traz_o_preco_de_antes_e_o_de_agora(self):
        texto = aviso_promocao("camisa", 5000, 3500)
        self.assertIn("camisa", texto)
        self.assertIn("5000", texto)
        self.assertIn("3500", texto)
PY
sed 's/^\(### T-003 .*\)\[pendente\]$/\1[concluida]/' "$PLANO" > "$PLANO.novo"
mv "$PLANO.novo" "$PLANO"
git add loja/aviso.py tests/test_aviso.py "$PLANO"
git commit -q -m "feat(aviso): T-003 o aviso de promoção"
entregar
