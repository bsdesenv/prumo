import sys, json
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from base import *
t, env, novo = preparar()
p = projeto(t, env, "p", novo, extra=("--opcional", "custo=nao", "--opcional", "rodape=nao", "--opcional", "release=nao", "--opcional", "navegador=sim", "--sem-perguntas", "--recomendado"))
kj = lambda: json.load(open(p + "/spec/_fontes/kit.json", encoding="utf-8"))["opcionais"]
print("inicial", kj())
for cmd in (["--reconfigurar", "--recomendado"],):
    rc, o = prumo(t, env, novo, "instalar", p, cmd, entrada="", timeout=120)
    print(cmd, rc); print(corta(o, 1500)); print("depois", kj())
