import sys, json
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from base import *
from ptyrun import ptyrun
t, env, novo = preparar()
tar = next(S + "/pub/" + f for f in sorted(__import__("os").listdir(S + "/pub")) if f.endswith("-prumo-1.5.1.tgz"))  # <escopo>-prumo-<versao>.tgz
p = projeto(t, env, "p3", tar, extra=("--opcional", "custo=nao", "--opcional", "rodape=nao", "--opcional", "navegador=nao", "--sem-perguntas", "--recomendado"))
prumo(t, env, novo, "atualizar", p, ["--aplicar"], entrada="")
cmd = ["npm", "exec", "--offline", "--yes", "--package=" + novo, "--", "prumo", "atualizar", "--projeto", p, "--aplicar", "--escolhas"]
rc, o, f = ptyrun(cmd, t, env, [("Mudar alguma escolha anterior", b"\x1b[B\r"), ("2 de 2 · ↑↓ mover", b"\r")], timeout=40)
print(rc, f); i=o.index("Quais assistentes"); print(o[i:][-4500:])
open(S + "/inst3/q3-proj.txt", "w", encoding="utf-8").write(p + "\n" + t + "\n")
