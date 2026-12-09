import sys
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from base import *
from ptyrun import ptyrun

t, env, novo = preparar()
tar = next(S + "/pub/" + f for f in sorted(__import__("os").listdir(S + "/pub")) if f.endswith("-prumo-1.5.1.tgz"))  # <escopo>-prumo-<versao>.tgz
opc = []
for o in ("navegador", "verificar-comentarios"):
    opc += ["--opcional", o + "=sim"]
say = Saida("P4")
FALTAS = ("spec/_fontes/backup.sh", ".claude/settings.local.json", ".mcp.json")
say("# P4 com terminal (pty da stdlib). projeto 1.5.1 recomendado, navegador e verificar-comentarios ligados")
ENTER, BAIXO, ESPACO = b"\r", b"\x1b[B", b" "
CMD = ["npm", "exec", "--offline", "--yes", "--package=" + novo, "--", "prumo", "atualizar", "--aplicar"]


def rodada(titulo, nome, passos):
    p = projeto(t, env, nome, tar, extra=("--recomendado", "--sem-perguntas") + tuple(opc))
    for f in FALTAS:
        assert os.path.exists(os.path.join(p, f)), f
        apagar(t, p, f)
    say("\n##### %s\n# apagados: %s" % (titulo, ", ".join(FALTAS)))
    rc, o, faltou = ptyrun(CMD + ["--projeto", p], t, env, passos, timeout=120)
    say("# prumo atualizar --aplicar (no pty) -> rc=%s; passo que nao apareceu: %s" % (rc, faltou))
    say(corta(o, 3500))
    say("# existe depois: " + " | ".join("%s=%s" % (f, os.path.exists(os.path.join(p, f))) for f in FALTAS))
    rc2, o2 = prumo(t, env, novo, "atualizar", p, entrada="")
    say("# diagnostico depois (sem terminal) rc=%s; linhas opcional:" % rc2)
    say("\n".join(l for l in o2.splitlines() if "opcional" in l and "para trazer todos" not in l))
    return p


rodada("rodada 1: Recomendado (Enter)", "r1", [("Mudar alguma escolha anterior", ENTER), ("Trazer de volta?", ENTER)])
rodada("rodada 2: Personalizar, desmarca a primeira (backup.sh)", "r2",
       [("Mudar alguma escolha anterior", ENTER), ("Trazer de volta?", BAIXO), ("escolher arquivo por arquivo", ENTER), ("Quais arquivos trazer de volta?", ESPACO), ("backup.sh", ENTER)])
