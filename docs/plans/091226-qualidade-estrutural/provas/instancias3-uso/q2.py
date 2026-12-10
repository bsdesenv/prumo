import sys, json, re, shlex
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from base import *
t, env, novo = preparar()
tar = next(S + "/pub/" + f for f in sorted(__import__("os").listdir(S + "/pub")) if f.endswith("-prumo-1.5.1.tgz"))  # <escopo>-prumo-<versao>.tgz
say = Saida("Q2")
say("# Q2 opcional desligado. projeto da 1.5.1 (recomendado, claude+opencode), kit = clone k-inst3 (core-todas)")
AG = [".claude/agents/navegador.md", ".opencode/agents/navegador.md"]
VER = ["spec/_fontes/verificar-comentarios.sh", "spec/_fontes/verificar-documentacao.sh", "spec/_fontes/verificar-template.sh", "spec/_fontes/verificar-entrega.sh"]


def kjtudo(p):
    d = json.load(open(p + "/spec/_fontes/kit.json", encoding="utf-8"))
    for k in ("versao", "atualizado_em"):
        d.pop(k, None)
    return d


def existem(p, *rels):
    return {r: os.path.exists(os.path.join(p, r)) for r in rels}


def linha_escolhas(o):
    m = re.search(r"^  escolhas +(.*)$", o, re.M)
    return m.group(1) if m else ""


def args_de(cmd):
    """os argumentos depois de `instalar`, sem o --projeto"""
    a = shlex.split(cmd.split(" instalar ", 1)[1])
    i = a.index("--projeto")
    return a[:i] + a[i + 2:]


def modelo(l):
    m = re.search(r"Para ligar um dos desligados: (npx \S+ instalar .*?--opcional NOME=sim)", l)
    return m.group(1) if m else None


def recomendado(l):
    m = re.search(r"Para ligar só os que o kit recomenda \(([^)]*)\): (npx \S+ instalar .*)$", l)
    return (m.group(1), m.group(2)) if m else None


def inst(*opc):
    r = []
    for o in opc:
        r += ["--opcional", o]
    return r + ["--sem-perguntas", "--recomendado"]


def dif(a, b):
    return {k: (a.get(k), b.get(k)) for k in set(a) | set(b) if a.get(k) != b.get(k)}


def base(nome, *opc):
    p = projeto(t, env, nome, tar, extra=inst(*opc))
    rc, o = prumo(t, env, novo, "atualizar", p, ["--aplicar"], entrada="")
    rc, o = prumo(t, env, novo, "atualizar", p, entrada="")
    say("   (base: atualizar --aplicar leva o projeto ao kit novo; diagnostico em dia rc=%s)" % rc)
    return p, o


# ---------------- A: custo, rodape e navegador desligados; modelo e git personalizados
say("\n#### A. custo=nao, rodape=nao, navegador=nao; a pessoa tinha posto pleno=opus e trava=nao")
p, o = base("pA", "custo=nao", "rodape=nao", "navegador=nao")
arq = p + "/spec/_fontes/kit.json"
d = json.load(open(arq, encoding="utf-8")); d["modelos"]["claude"]["pleno"] = "opus"; d["git"]["trava"] = False
json.dump(d, open(arq, "w", encoding="utf-8"), indent=1)
rc, o = prumo(t, env, novo, "atualizar", p, entrada="")
l = linha_escolhas(o)
say("## atualizar (diagnostico) rc=%s\n  escolhas  %s" % (rc, l))
say("   navegador cobrado na saida: %s | agentes: %s" % ("navegador.md" in o, existem(p, *AG)))
m, r = modelo(l), recomendado(l)
say("   comando modelo: %s\n   recomendado: %s" % (m, r))
antes = kjtudo(p)
say("kit.json antes: %s" % antes)

# A1: o recomendado
p1 = p
rc, o = prumo(t, env, novo, "instalar", p1, args_de(r[1]), entrada="", timeout=300)
dep = kjtudo(p1)
say("\n## roda o recomendado: instalar %s" % " ".join(args_de(r[1])))
say("   rc=%s; kit.json depois: %s" % (rc, dep))
say("   mudou so em: %s" % dif(antes, dep))
say("   modelos e git iguais: %s | navegador ainda desligado: %s | agentes do navegador: %s | verificar-*: %s" % (
    antes["modelos"] == dep["modelos"] and antes["git"] == dep["git"], dep["opcionais"].get("navegador") is False, existem(p1, *AG), any(existem(p1, *VER).values())))
rc, o = prumo(t, env, novo, "atualizar", p1, entrada="")
say("## atualizar depois rc=%s\n  escolhas  %s" % (rc, linha_escolhas(o)))

# A2: ligar o navegador, um a um, pelo comando modelo
cmd = m.replace("NOME", "navegador")
antes = kjtudo(p1)
rc, o = prumo(t, env, novo, "instalar", p1, args_de(cmd), entrada="", timeout=300)
dep = kjtudo(p1)
say("\n## roda o comando modelo com NOME=navegador: instalar %s" % " ".join(args_de(cmd)))
say("   rc=%s; mudou so em: %s; agentes: %s" % (rc, dif(antes, dep), existem(p1, *AG)))
rc, o = prumo(t, env, novo, "atualizar", p1, entrada="")
say("## atualizar depois rc=%s\n  escolhas  %s" % (rc, linha_escolhas(o)))
for a in AG:
    apagar(t, p1, a)
rc, o = prumo(t, env, novo, "atualizar", p1, entrada="")
say("## navegador ligado e agentes apagados: diagnostico rc=%s (esperado 1)\n%s" % (rc, "\n".join(x for x in o.splitlines() if "navegador" in x)))
rc, o = prumo(t, env, novo, "atualizar", p1, ["--aplicar"], entrada="")
say("## --aplicar rc=%s\n%s\n   agentes: %s" % (rc, "\n".join(x for x in o.splitlines() if "voltou" in x), existem(p1, *AG)))

# ---------------- release: com e sem o sinal dele
for nome, sinal in (("pR0", False), ("pR1", True)):
    say("\n#### %s. release desligado, %s o sinal dele (commitlint.config.js)" % (nome, "com" if sinal else "sem"))
    p, o = base(nome, "release=nao", "navegador=nao")
    if sinal:
        open(p + "/commitlint.config.js", "w", encoding="utf-8").write("module.exports = {};\n")
    rc, o = prumo(t, env, novo, "atualizar", p, entrada="")
    l = linha_escolhas(o)
    say("  escolhas  %s" % l)
    r = recomendado(l)
    say("   recomendado: %s" % (r,))
    if r:
        antes = kjtudo(p)
        rc, o = prumo(t, env, novo, "instalar", p, args_de(r[1]), entrada="", timeout=300)
        say("   rodou o recomendado rc=%s; mudou so em: %s" % (rc, dif(antes, kjtudo(p))))

# ---------------- sem terminal, entrada num pipe que nao fecha, timeout 60
say("\n#### sem terminal: stdin num pipe que nunca fecha, timeout 60 s")
pC, o = base("pC", "custo=nao", "rodape=nao", "navegador=nao")
for rotulo, cmd, extra in (("atualizar", "atualizar", []), ("atualizar --aplicar", "atualizar", ["--aplicar"]),
                           ("instalar --reconfigurar --opcional navegador=sim", "instalar", ["--reconfigurar", "--opcional", "navegador=sim"]),
                           ("instalar --reconfigurar --opcional custo=sim --opcional rodape=sim", "instalar", ["--reconfigurar", "--opcional", "custo=sim", "--opcional", "rodape=sim"])):
    rc, o = prumo_pipe_aberto(t, env, novo, cmd, pC, extra, 60)
    say("## %s -> rc=%s (TRAVOU se estourou 60 s); opcionais: %s" % (rotulo, rc, kjtudo(pC)["opcionais"]))
