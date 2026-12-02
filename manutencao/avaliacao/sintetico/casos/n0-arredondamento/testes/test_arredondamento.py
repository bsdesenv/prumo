import unittest

from loja.precos import aplicar_desconto


class T(unittest.TestCase):
    def test_meio_centavo_para_cima(self):
        self.assertEqual(aplicar_desconto(15, 10), 13)
        self.assertEqual(aplicar_desconto(5, 10), 4)

    def test_abaixo_do_meio_para_baixo(self):
        self.assertEqual(aplicar_desconto(14, 10), 13)
        self.assertEqual(aplicar_desconto(10000, 10), 9000)
