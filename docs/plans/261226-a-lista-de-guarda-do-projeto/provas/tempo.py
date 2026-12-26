"""O tempo de uma chamada da guarda, com e sem o protótipo, em pares alternados. Rode com a máquina livre (uns 25 segundos)."""
import json
import os
import statistics
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
COMANDOS = ["ls -la", "git status --short", "cd app && npm test -- --watch=false", "grep -rn 'x' src | head -5",
            "python3 -m json.tool .claude/settings.json", "docker compose up -d && docker compose logs --tail=20 app",
            "for f in a b c; do wc -l \"$f\"; done", "sh -c 'cd x && make build'"]


def chamada(arvore, comando):
    entrada = json.dumps({"tool_name": "Bash", "tool_input": {"command": comando}, "cwd": AQUI})
    t = time.perf_counter()
    r = subprocess.run([sys.executable, "-I", "-B", os.path.join(AQUI, arvore, "pecas/claude/hooks/guarda/guarda.py")],
                       input=entrada, capture_output=True, text=True)
    if r.returncode:
        sys.exit("a guarda barrou ou falhou em %s: %s" % (comando, r.stderr[:200]))
    return (time.perf_counter() - t) * 1000


pares = []
for n in range(240):
    c, ordem = COMANDOS[n % len(COMANDOS)], ("base", "clone") if n % 2 else ("clone", "base")
    medido = {a: chamada(a, c) for a in ordem}
    pares.append((medido["base"], medido["clone"]))
dif = sorted(b - a for a, b in pares)
print("%d pares: sem %.1f ms, com %.1f ms (medianas); a mais, em pares: %.1f ms (de cada 10, 8 entre %.1f e %.1f)" % (
    len(pares), statistics.median(a for a, _ in pares), statistics.median(b for _, b in pares), statistics.median(dif),
    dif[len(dif) // 10], dif[len(dif) * 9 // 10]))
