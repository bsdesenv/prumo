import sys, json
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from base import *
from ptyrun import ptyrun
t, env, novo = preparar()
tar = next(S + "/pub/" + f for f in sorted(__import__("os").listdir(S + "/pub")) if f.endswith("-prumo-1.5.1.tgz"))  # <escopo>-prumo-<versao>.tgz
say = Saida("Q3")
say("# Q3 com terminal (pty): atualizar --aplicar --escolhas mostra o reconfigurar de hoje; liga custo ali")
p = projeto(t, env, "p3", tar, extra=("--opcional", "custo=nao", "--opcional", "rodape=nao", "--opcional", "navegador=nao", "--sem-perguntas", "--recomendado"))
prumo(t, env, novo, "atualizar", p, ["--aplicar"], entrada="")
kj = lambda: json.load(open(p + "/spec/_fontes/kit.json", encoding="utf-8"))
say("kit.json antes: opcionais=%s modelos=%s git=%s" % (kj()["opcionais"], kj()["modelos"], kj()["git"]))
cmd = ["npm", "exec", "--offline", "--yes", "--package=" + novo, "--", "prumo", "atualizar", "--projeto", p, "--aplicar", "--escolhas"]
passos = [("Mudar alguma escolha anterior", b"\x1b[B\r"), ("2 de 2 · ↑↓ mover", b"\r"), ("0 de 3 · ↑↓ mover", b" ")]
passos += [("1 de 3 · ↑↓ mover", b"\r")] + [("enter confirmar", b"\r")] * 10
rc, o, faltou = ptyrun(cmd, t, env, passos, timeout=240)
i = o.index("Mudar alguma escolha anterior")
say("## roteiro: Mudar escolha=sim; agentes Enter; extras: espaco em custo (so ele), Enter; demais telas Enter")
say("rc=%s; passo que nao apareceu: %s (os passos a mais sao so de folga)" % (rc, faltou))
say("--- tela dos extras (custo desmarcado de partida, depois marcado):")
j = o.index("Quais extras ligar?")
say("\n".join(l for l in o[j:].splitlines() if "[" in l or "de 3" in l)[:900])
say("--- resto da saida:")
say("\n".join(l for l in o[j:].splitlines() if l.strip())[-2200:])
d = kj()
say("kit.json depois: opcionais=%s modelos=%s git=%s" % (d["opcionais"], d["modelos"], d["git"]))
say("custo ligado ali: %s" % (d["opcionais"].get("custo") is True))
