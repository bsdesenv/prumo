import sys
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from base import *
t, env, novo = preparar()
print(t, novo)
opc = []
for o in ("navegador", "verificar-comentarios"):
    opc += ["--opcional", o + "=sim"]
p = projeto(t, env, "sonda", novo, extra=("--recomendado", "--sem-perguntas") + tuple(opc))
for f in ("spec/_fontes/backup.sh", ".mcp.json", ".claude/settings.local.json", "opencode.json"):
    print(f, os.path.exists(p + "/" + f), os.access(p + "/" + f, os.X_OK))
