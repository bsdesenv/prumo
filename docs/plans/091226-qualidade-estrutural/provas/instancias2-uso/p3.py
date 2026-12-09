import sys
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from base import *

t, env, novo = preparar()
tar = next(S + "/pub/" + f for f in sorted(__import__("os").listdir(S + "/pub")) if f.endswith("-prumo-1.5.1.tgz"))  # <escopo>-prumo-<versao>.tgz
p = projeto(t, env, "p3", tar)
say = Saida("P3")
say("# P3 sem terminal nao trava. projeto 1.5.1 (recomendado, claude+opencode):", p)
say("# 'apagar' = mv para %s/lixeira (a trava do ambiente barra o apagar direto)" % t)
FALTAS = ("spec/_fontes/juiz.md", "spec/_fontes/backup.sh")


def tira():
    for f in FALTAS:
        if os.path.exists(os.path.join(p, f)):
            apagar(t, p, f)


regimes = (("stdin=/dev/null", lambda e: prumo(t, env, novo, "atualizar", p, e, entrada="", timeout=60)),
           ("stdin=pipe que nunca fecha", lambda e: prumo_pipe_aberto(t, env, novo, "atualizar", p, e, 60)))
for nome, fn in regimes:
    tira()
    say("\n##### regime %s; apagados: %s" % (nome, ", ".join(FALTAS)))
    for rotulo, extra in (("diagnostico", []), ("--aplicar", ["--aplicar"]), ("diagnostico depois do aplicar", [])):
        rc, o = fn(extra)
        say("\n## [%s] prumo atualizar %s -> rc=%s" % (nome, " ".join(extra), rc))
        say(corta(o))
        say("   juiz.md existe: %s | backup.sh existe: %s" % tuple(os.path.exists(os.path.join(p, f)) for f in FALTAS))
