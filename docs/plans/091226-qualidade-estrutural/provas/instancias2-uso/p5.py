import sys, hashlib
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from base import *

t, env, novo = preparar()
tar = next(S + "/pub/" + f for f in sorted(__import__("os").listdir(S + "/pub")) if f.endswith("-prumo-1.5.1.tgz"))  # <escopo>-prumo-<versao>.tgz
say = Saida("P5")
say("# P5 arrependimento. projeto 1.5.1 recomendado, claude+opencode, navegador ligado")
p = projeto(t, env, "p5", tar, extra=("--recomendado", "--sem-perguntas", "--opcional", "navegador=sim"))
BK, MCP = "spec/_fontes/backup.sh", ".mcp.json"


def sha(rel):
    with open(os.path.join(p, rel), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def x(rel):
    return os.access(os.path.join(p, rel), os.X_OK)


def linhas(o, *chaves):
    return "\n".join(l for l in o.splitlines() if any(c in l for c in chaves))


# primeiro leva o projeto ao kit novo, para que a volta seja a unica diferenca
rc, o = prumo(t, env, novo, "atualizar", p, ["--aplicar"], entrada="")
say("\n## base: prumo atualizar --aplicar (leva o projeto ao kit do clone) rc=%s" % rc)
orig = {BK: (sha(BK), x(BK)), MCP: (sha(MCP), x(MCP))}
say("origem antes de apagar: backup.sh sha=%s exec=%s | .mcp.json sha=%s exec=%s" % (orig[BK] + orig[MCP]))
with open(S + "/k-inst2/pecas/mcp/mcp.json", "rb") as f:
    say(".mcp.json == pecas/mcp/mcp.json do clone: %s" % (hashlib.sha256(f.read()).hexdigest()[:16] == orig[MCP][0]))
with open(S + "/k-inst2/backup.sh", "rb") as f:
    say("backup.sh == backup.sh do clone: %s" % (hashlib.sha256(f.read()).hexdigest()[:16] == orig[BK][0]))
arv0 = pacote.arvore(p)

say("\n#### 1. apaga backup.sh; atualizar mostra o aviso; traz pelo --trazer CAMINHO")
apagar(t, p, BK)
rc, o = prumo(t, env, novo, "atualizar", p, entrada="")
say("## prumo atualizar (diagnostico) rc=%s\n%s" % (rc, linhas(o, "opcional", "falta")))
rc, o = prumo(t, env, novo, "atualizar", p, ["--aplicar", "--trazer", BK], entrada="")
say("## prumo atualizar --aplicar --trazer %s rc=%s\n%s" % (BK, rc, linhas(o, "voltou", "opcional", "aplicado", "erro")))
say("backup.sh: existe=%s exec=%s sha_igual_origem=%s" % (os.path.exists(os.path.join(p, BK)), x(BK), sha(BK) == orig[BK][0]))
rc, o = pacote.run([os.path.join(p, BK)], p, dict(env, SPEC_BACKUP_DIR=t + "/bk"))
say("## ./spec/_fontes/backup.sh (uso normal, SPEC_BACKUP_DIR=<t>/bk) rc=%s\n%s" % (rc, corta(o, 600)))
say("pacote criado: %s" % sorted(os.listdir(t + "/bk")) if os.path.isdir(t + "/bk") else "sem pasta de backup")
d = pacote.arvore(p)
say("arvore igual a de antes da apagada (so a volta): %s" % (d == arv0))

say("\n#### 2. de novo apagado, volta pelo --trazer recomendado")
apagar(t, p, BK)
rc, o = prumo(t, env, novo, "atualizar", p, ["--aplicar", "--trazer", "recomendado"], entrada="")
say("## prumo atualizar --aplicar --trazer recomendado rc=%s\n%s" % (rc, linhas(o, "voltou", "opcional", "aplicado", "erro")))
say("backup.sh: existe=%s exec=%s sha_igual_origem=%s" % (os.path.exists(os.path.join(p, BK)), x(BK), sha(BK) == orig[BK][0]))
say("arvore igual a de antes da apagada: %s" % (pacote.arvore(p) == arv0))

say("\n#### 3. .mcp.json")
apagar(t, p, MCP)
rc, o = prumo(t, env, novo, "atualizar", p, entrada="")
say("## diagnostico rc=%s\n%s" % (rc, linhas(o, "opcional", "falta")))
rc, o = prumo(t, env, novo, "atualizar", p, ["--aplicar", "--trazer", MCP], entrada="")
say("## --trazer .mcp.json rc=%s\n%s" % (rc, linhas(o, "voltou", "opcional", "aplicado", "erro")))
say(".mcp.json: existe=%s sha_igual_origem=%s; arvore igual a de antes: %s" % (os.path.exists(os.path.join(p, MCP)), sha(MCP) == orig[MCP][0], pacote.arvore(p) == arv0))
apagar(t, p, MCP)
rc, o = prumo(t, env, novo, "atualizar", p, ["--aplicar", "--trazer", "recomendado"], entrada="")
say("## --trazer recomendado (so .mcp.json faltando) rc=%s\n%s" % (rc, linhas(o, "voltou", "opcional", "aplicado", "erro")))
say(".mcp.json: existe=%s sha_igual_origem=%s; arvore igual a de antes: %s" % (os.path.exists(os.path.join(p, MCP)), sha(MCP) == orig[MCP][0], pacote.arvore(p) == arv0))

say("\n#### 4. caminho que nao e opcional do kit que falte")
rc, o = prumo(t, env, novo, "atualizar", p, ["--aplicar", "--trazer", "README.md"], entrada="")
say("## --trazer README.md rc=%s\n%s" % (rc, linhas(o, "erro", "trazer")))
