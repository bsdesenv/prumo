import unittest

from loja.pedido import calc_total


class T(unittest.TestCase):
    def test_a_partir_de_300(self):
        self.assertEqual(calc_total([(30000, 1)], "70000-000"), 30000)
        self.assertEqual(calc_total([(29999, 1)], "70000-000"), 29999 + 2500)

    def test_depois_do_cupom(self):
        self.assertEqual(calc_total([(40000, 1)], "01000-000", 25), 30000)
        self.assertEqual(calc_total([(39000, 1)], "01000-000", 25), 29250 + 1500)
