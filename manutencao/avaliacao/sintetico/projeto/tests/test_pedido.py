import unittest

from loja.pedido import calc_total
from loja.recibo import recibo


class TestPedido(unittest.TestCase):
    def test_total_com_frete(self):
        self.assertEqual(calc_total([(10000, 1)], "01310-000"), 11500)

    def test_recibo(self):
        self.assertEqual(recibo([(10000, 1)], "70000-000", 10), "Total: R$ 115,00")
