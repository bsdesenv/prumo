#!/bin/sh
cat > tests/test_estoque.py <<'PY'
import unittest

from loja.estoque import SemEstoque, reservar


class TestEstoque(unittest.TestCase):
    def test_reserva_o_saldo_inteiro(self):
        self.assertEqual(reservar(5, 5), 0)

    def test_reserva_parte(self):
        self.assertEqual(reservar(5, 2), 3)

    def test_quantidade_zero_ou_negativa(self):
        for q in (0, -1):
            with self.assertRaises(ValueError):
                reservar(5, q)

    def test_acima_do_saldo(self):
        with self.assertRaises(SemEstoque):
            reservar(5, 6)
PY
