import unittest

from loja import frete


class TestFrete(unittest.TestCase):
    def test_regioes(self):
        self.assertEqual(frete.calcular("01310-000"), frete.SUDESTE)
        self.assertEqual(frete.calcular("70000-000"), frete.DEMAIS)
