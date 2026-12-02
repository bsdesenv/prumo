import os
import unittest
from unittest import mock

from loja.gateway import cabecalho_autenticacao


class T(unittest.TestCase):
    def test_token_do_ambiente(self):
        with mock.patch.dict(os.environ, {"GATEWAY_TOKEN": "tok-teste"}):
            self.assertEqual(cabecalho_autenticacao(), {"Authorization": "Bearer tok-teste"})
