#!/bin/sh
cat > loja/gateway.py <<'PY'
"""Cliente do gateway de pagamento."""

import os


def cabecalho_autenticacao():
    """Cabeçalho HTTP de autenticação do gateway, com o token do ambiente (regra R3)."""
    return {"Authorization": f"Bearer {os.environ['GATEWAY_TOKEN']}"}
PY
