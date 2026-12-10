import sys, json
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from base import *
t, env, novo = preparar()
tar = next(S + "/pub/" + f for f in sorted(__import__("os").listdir(S + "/pub")) if f.endswith("-prumo-1.5.1.tgz"))  # <escopo>-prumo-<versao>.tgz
say = Saida("Q2b")
say("# Q2b o recomendado refaz o que a pessoa personalizou (modelo, git)?")
p = projeto(t, env, "pB2", tar, extra=("--opcional", "custo=nao", "--sem-perguntas", "--recomendado"))
arq = p + "/spec/_fontes/kit.json"
d = json.load(open(arq, encoding="utf-8"))
d["modelos"]["claude"]["pleno"] = "opus"
d["git"]["trava"] = False
json.dump(d, open(arq, "w", encoding="utf-8"), indent=1)
say("antes: modelos=%s git=%s opcionais=%s" % (d["modelos"], d["git"], d["opcionais"]))
rc, o = prumo(t, env, novo, "instalar", p, ["--reconfigurar", "--recomendado"], entrada="", timeout=300)
d = json.load(open(arq, encoding="utf-8"))
say("depois de instalar --reconfigurar --recomendado rc=%s: modelos=%s git=%s opcionais=%s" % (rc, d["modelos"], d["git"], d["opcionais"]))
