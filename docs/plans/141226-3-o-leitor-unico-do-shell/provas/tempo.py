"""Compara o tempo da trava em dois hooks. Uso: tempo.py <hook de antes> <hook novo> [teto em ms, 60]. Sai 1 acima do teto.
As medidas dos dois se intercalam, para a carga da maquina pesar igual. So o texto do comando vai a trava."""
import json
import os
import subprocess
import sys
import time

ANTES, NOVO = sys.argv[1:3]
TETO = int(sys.argv[3]) if len(sys.argv) > 3 else 60
passou = False
for comando in ("ls", "npm test", "git status && git log"):
    e = json.dumps({"tool_name": "Bash", "tool_input": {"command": comando}, "cwd": "/tmp"})
    t = {ANTES: [], NOVO: []}
    for _ in range(25):
        for hook in t:
            a = time.time()
            subprocess.run(["bash", hook], input=e, text=True, capture_output=True,
                           env=dict(os.environ, SAFETY_NET_LOG=os.devnull))
            t[hook].append((time.time() - a) * 1000)
    a, n = (sorted(t[h])[12] for h in (ANTES, NOVO))
    passou |= n - a > TETO
    print(f"{comando:24} antes {a:4.0f} ms  novo {n:4.0f} ms  diferenca {n - a:+4.0f} ms  (teto {TETO})")
sys.exit(1 if passou else 0)
