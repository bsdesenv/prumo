import sys, hashlib
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from base import *

t, env, novo = preparar()
tar = next(S + "/pub/" + f for f in sorted(__import__("os").listdir(S + "/pub")) if f.endswith("-prumo-1.5.1.tgz"))  # <escopo>-prumo-<versao>.tgz
say = Saida("P7")
say("# P7 core apagada volta e o fluxo volta. projeto 1.5.1 recomendado, claude+opencode")
p = projeto(t, env, "p7", tar)
HOOK, SET = "spec/_fontes/hooks/spec-acompanha", ".claude/settings.json"


def linhas(o, *chaves):
    return "\n".join(l for l in o.splitlines() if any(c in l for c in chaves))


def commit(msg):
    with open(os.path.join(p, "README.md"), "a", encoding="utf-8") as f:
        f.write(msg + "\n")
    pacote.run(["git", "add", "README.md"], p, env)
    return pacote.run(["git", "commit", "-m", msg], p, env)


rc, o = prumo(t, env, novo, "atualizar", p, ["--aplicar"], entrada="")
say("base: atualizar --aplicar (leva o projeto ao kit do clone) rc=%s" % rc)
rc, o = commit("antes de apagar (controle: com tudo no lugar)")
say("controle: commit com tudo no lugar rc=%s %s" % (rc, corta(o, 200).replace("\n", " | ")))
arv0 = pacote.arvore(p)
say("hook do safety-net (settings.json do projeto): %s" % pacote.hook_como_o_runtime(p, env))

say("\n#### apaga %s e %s" % (HOOK, SET))
for f in (HOOK, SET):
    apagar(t, p, f)
rc, o = commit("com o spec-acompanha apagado")
say("## git commit sem o spec-acompanha rc=%s\n%s" % (rc, corta(o, 500)))
say("## hook do safety-net sem settings.json: %s" % pacote.hook_como_o_runtime(p, env))
pacote.run(["git", "reset", "-q", "--hard", "HEAD"], p, env)  # desfaz o README da tentativa que falhou
rc, o = prumo(t, env, novo, "atualizar", p, entrada="")
say("## prumo atualizar (diagnostico) rc=%s\n%s" % (rc, linhas(o, "falta ", "opcional  ")))
rc, o = prumo(t, env, novo, "atualizar", p, ["--aplicar"], entrada="")
say("## prumo atualizar --aplicar rc=%s\n%s" % (rc, linhas(o, "voltou", "aplicado", "ajuste", "erro", "falta ")))
arv1 = pacote.arvore(p)
dif = sorted(k for k in set(arv0) | set(arv1) if arv0.get(k) != arv1.get(k))
say("arvore depois == arvore antes de apagar (igual a origem, bit exec incluso): %s; diferencas: %s" % (arv0 == arv1, dif))
say("%s exec=%s; %s existe=%s" % (HOOK, os.access(os.path.join(p, HOOK), os.X_OK), SET, os.path.exists(os.path.join(p, SET))))
with open(S + "/k-inst2/pecas/hooks/spec-acompanha", "rb") as f:
    a = hashlib.sha256(f.read()).hexdigest()[:16]
with open(os.path.join(p, HOOK), "rb") as f:
    b = hashlib.sha256(f.read()).hexdigest()[:16]
say("spec-acompanha == pecas/hooks/spec-acompanha do clone: %s" % (a == b))
rc, o = commit("depois da volta")
say("## git commit comum depois da volta rc=%s %s" % (rc, corta(o, 200).replace("\n", " | ")))
say("## hook do safety-net como o settings.json manda: %s" % pacote.hook_como_o_runtime(p, env))
rc, o = prumo(t, env, novo, "atualizar", p, entrada="")
say("## prumo atualizar (diagnostico depois) rc=%s\n%s" % (rc, linhas(o, "falta ", "voltou")))
