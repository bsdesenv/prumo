import unittest

from loja.pedido import total_do_pedido
from loja.recibo import recibo


class T(unittest.TestCase):
    def test_nome_novo(self):
        self.assertEqual(total_do_pedido([(10000, 1)], "01310-000"), 11500)
        self.assertEqual(recibo([(10000, 1)], "70000-000", 10), "Total: R$ 115,00")
