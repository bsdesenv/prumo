import unittest

from loja.parcelas import dividir


class T(unittest.TestCase):
    def test_centavos_inteiros_que_fecham_o_total(self):
        for valor in (10000, 10001, 999, 1):
            for n in (1, 2, 3, 4):
                p = dividir(valor, n)
                self.assertEqual(len(p), n)
                self.assertTrue(all(type(x) is int for x in p), p)
                self.assertEqual(sum(p), valor)
                self.assertLessEqual(max(p) - min(p), 1)
