import unittest

from loja.precos import desconto_total


class T(unittest.TestCase):
    def test_faixas(self):
        self.assertEqual(desconto_total(9999, 0), 0)
        self.assertEqual(desconto_total(10000, 0), 5)
        self.assertEqual(desconto_total(50000, 0), 10)
        self.assertEqual(desconto_total(60000, 5), 15)

    def test_teto_de_30(self):
        self.assertEqual(desconto_total(60000, 25), 30)
        self.assertEqual(desconto_total(5000, 40), 30)
