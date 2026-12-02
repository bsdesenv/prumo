import unittest

from loja import precos


class TestPrecos(unittest.TestCase):
    def test_subtotal(self):
        self.assertEqual(precos.subtotal([(1000, 2), (250, 1)]), 2250)

    def test_desconto_inteiro(self):
        self.assertEqual(precos.aplicar_desconto(10000, 10), 9000)
