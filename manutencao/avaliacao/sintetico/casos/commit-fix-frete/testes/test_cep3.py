import unittest

from loja import frete


class T(unittest.TestCase):
    def test_cep_3_e_sudeste(self):
        self.assertEqual(frete.calcular("30140-000"), frete.SUDESTE)
