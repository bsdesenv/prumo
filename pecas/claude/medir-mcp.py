#!/usr/bin/env python3
"""Mede quanto o esquema de cada MCP server custa no preambulo de toda chamada.

Uso:  python3 .claude/medir-mcp.py [--json <arquivo>]     (rodar na raiz do projeto)

Le o .mcp.json do projeto, sobe cada server declarado, pede `tools/list` e mede o
tamanho da resposta. O esquema das ferramentas entra no contexto uma vez por
chamada de API, entao um server de 7k tokens custa 700k tokens numa sessao de 100
chamadas, faca ele algo ou nao.

Serve para decidir com numero, nao com palpite: desligar server e a economia que
mais parece obvia e menos costuma valer. No projeto de origem, os tres servers
somavam 10,2k de um preambulo de 35k a 208k — desligar todos devolveria 5% e
custaria a verificacao em tela.
"""

import json
import os
import subprocess
import sys

TIMEOUT = 60  # npx baixando pacote na primeira vez e lento


def perguntar(cmd, args, env_extra=None):
    """Sobe o server por stdio e devolve a lista de ferramentas, ou None."""
    pedido = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2024-11-05", "capabilities": {},
            "clientInfo": {"name": "medir-mcp", "version": "1"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
    ]
    entrada = "".join(json.dumps(r) + "\n" for r in pedido)
    env = dict(os.environ, **(env_extra or {}))
    try:
        p = subprocess.run([cmd] + args, input=entrada, capture_output=True,
                           text=True, timeout=TIMEOUT, env=env)
        saida = p.stdout or ""
    except subprocess.TimeoutExpired as e:
        saida = e.stdout.decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
    except FileNotFoundError:
        return None
    for linha in saida.splitlines():
        linha = linha.strip()
        if not linha.startswith("{"):
            continue
        try:
            o = json.loads(linha)
        except ValueError:
            continue
        if o.get("id") == 2 and "result" in o:
            return o["result"].get("tools", [])
    return None


def main():
    arq = ".mcp.json"
    if "--json" in sys.argv:
        arq = sys.argv[sys.argv.index("--json") + 1]
    if not os.path.exists(arq):
        print(f"{arq} nao existe: nenhum MCP declarado neste projeto")
        return
    servers = (json.load(open(arq, encoding="utf-8")).get("mcpServers") or {})
    if not servers:
        print("nenhum server em mcpServers")
        return

    total, linhas = 0, []
    for nome, cfg in servers.items():
        if cfg.get("type") not in (None, "stdio"):
            linhas.append((nome, None, 0, "nao e stdio: nao da para medir daqui"))
            continue
        tools = perguntar(cfg.get("command", ""), cfg.get("args") or [], cfg.get("env"))
        if tools is None:
            linhas.append((nome, None, 0, "nao respondeu (comando ausente, ou lento demais)"))
            continue
        bruto = json.dumps(tools, ensure_ascii=False)
        tok = len(bruto) / 3.6
        total += tok
        maior = max(tools, key=lambda t: len(json.dumps(t, ensure_ascii=False)))["name"] if tools else "-"
        linhas.append((nome, len(tools), tok, f"maior: {maior}"))

    print(f"{'server':24} {'ferr.':>6} {'tokens':>8}   nota")
    for nome, n, tok, nota in sorted(linhas, key=lambda x: -x[2]):
        n = "-" if n is None else n
        print(f"{nome:24} {n:>6} {tok / 1000:7.1f}k   {nota}")
    print(f"\nsoma: ~{total / 1000:.1f}k tokens em TODA chamada de API desta sessao.")
    print(f"em 100 chamadas: ~{total * 100 / 1e6:.1f}M tokens.")
    print("\nDesligar server so compensa se ele for grande E a tarefa nao usar nenhuma")
    print("ferramenta dele. Comparar com o preambulo inteiro, que o statusline mostra")
    print("como `base`: se o server for 5% dele, o ganho e ruido.")


if __name__ == "__main__":
    main()
