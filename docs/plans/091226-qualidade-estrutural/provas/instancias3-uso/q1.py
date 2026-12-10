import sys, hashlib
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from base import *
t, env, novo = preparar()
tar = next(S + "/pub/" + f for f in sorted(__import__("os").listdir(S + "/pub")) if f.endswith("-prumo-1.5.1.tgz"))  # <escopo>-prumo-<versao>.tgz
say = Saida("Q1")
say("# Q1 as quatro instancias apagadas. projeto da 1.5.1 publicada (recomendado, claude+opencode); o kit e o clone core-todas")
say("# 'apagar' = mv para %s/lixeira (a trava do ambiente barra o apagar direto)" % t)
p = projeto(t, env, "p1", tar)
QUATRO = {"spec/_fontes/backup.sh": "backup.sh", ".claude/settings.local.json": "pecas/claude/settings.local.json",
          ".mcp.json": "pecas/mcp/mcp.json", "opencode.json": "pecas/mcp/opencode.json"}


def sha(caminho):
    with open(caminho, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:12]


def linhas(o, *chaves):
    return "\n".join(l for l in o.splitlines() if any(c in l for c in chaves))


rc, o = prumo(t, env, novo, "atualizar", p, ["--aplicar"], entrada="")
say("\n## base: atualizar --aplicar leva o projeto ao kit novo rc=%s" % rc)
rc, o = prumo(t, env, novo, "atualizar", p, entrada="")
say("## diagnostico do projeto em dia rc=%s (esperado 0)\n%s" % (rc, linhas(o, "falta", "voltou", "opcional ", "escolhas")[:600]))
orig = {d: (sha(os.path.join(p, d)), os.access(os.path.join(p, d), os.X_OK)) for d in QUATRO}
for d, o_ in QUATRO.items():
    say("origem %-28s sha=%s exec=%s | == %s do clone: %s" % (d, orig[d][0], orig[d][1], o_, sha(os.path.join(S, "k-inst3", o_)) == orig[d][0]))


def ciclo(titulo, destinos):
    say("\n#### %s" % titulo)
    for d in destinos:
        apagar(t, p, d)
    rc, o = prumo(t, env, novo, "atualizar", p, entrada="")
    say("## diagnostico (apagados: %s) rc=%s (esperado 1)\n%s" % (", ".join(destinos), rc, linhas(o, "falta")))
    nao = [d for d in destinos if os.path.exists(os.path.join(p, d))]
    say("   o diagnostico nao escreveu (existem apos: %s)" % (nao or "nenhum"))
    rc2, o2 = prumo(t, env, novo, "atualizar", p, ["--aplicar"], entrada="")
    say("## --aplicar rc=%s\n%s" % (rc2, linhas(o2, "voltou", "falta", "lacunas", "Continue")))
    for d in destinos:
        caminho = os.path.join(p, d)
        say("   %-28s existe=%s igual a origem=%s exec=%s (origem exec=%s)" % (d, os.path.exists(caminho), os.path.exists(caminho) and sha(caminho) == orig[d][0], os.access(caminho, os.X_OK), orig[d][1]))
    rc3, o3 = prumo(t, env, novo, "atualizar", p, entrada="")
    say("## diagnostico seguinte rc=%s (esperado 0)\n%s" % (rc3, linhas(o3, "falta", "voltou")))


ciclo("as quatro juntas", list(QUATRO))
for d in QUATRO:
    ciclo("uma por vez: " + d, [d])
r = subprocess.run(["./spec/_fontes/backup.sh"], cwd=p, env=env, capture_output=True, text=True)
say("\n## backup.sh depois de voltar: rc=%s\n%s" % (r.returncode, (r.stdout + r.stderr).strip()[-600:]))
say("   pacote gerado: %s" % sorted(os.listdir(os.path.join(env["HOME"], "backups-ia")))[-3:] if os.path.isdir(os.path.join(env["HOME"], "backups-ia")) else "   (sem pasta backups-ia; ver a saida acima)")
