"""O que a trava da 1.9.1 faz com os comandos do Contexto do plano. Roda a trava com o comando como texto; nenhum é executado."""
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
ANTIGA = os.path.join(AQUI, "base/pecas/claude/hooks/safety-net.sh")
PASTA = os.path.join(AQUI, "tmp")
AMB = {"PATH": os.environ["PATH"], "HOME": PASTA, "GIT_CONFIG_GLOBAL": os.devnull, "LANG": "C.UTF-8", "CLAUDE_PROJECT_DIR": PASTA}


def antiga(c):
    r = subprocess.run(["bash", ANTIGA], input=json.dumps({"tool_name": "Bash", "tool_input": {"command": c}, "cwd": PASTA}),
                       capture_output=True, text=True, cwd=PASTA, env=AMB)
    m = re.search(r"Motivo: (.*)", r.stderr)
    return r.returncode, m.group(1) if m else ""


casos = [l.rstrip("\n") for l in open(os.path.join(AQUI, sys.argv[1]), encoding="utf-8") if l.strip() and not l.startswith("#")]
if casos[0][:2] in ("B ", "P "):
    casos = [c[2:] for c in casos if c.startswith("B ")]
with cf.ThreadPoolExecutor(8) as ex:
    r = list(ex.map(lambda c: antiga(c.replace("\\n", "\n")), casos))
print("%d comandos: %d passam, %d barram" % (len(casos), sum(x[0] == 0 for x in r), sum(x[0] == 2 for x in r)))
if "--todos" in sys.argv:
    for c, (cod, m) in zip(casos, r):
        print("  %s %s %s" % ("passa" if cod == 0 else "BARRA", c[:110], "-> " + m if m else ""))
