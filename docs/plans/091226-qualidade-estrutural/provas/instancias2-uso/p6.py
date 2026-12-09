import sys, hashlib, json
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from base import *
from ptyrun import ptyrun

t, env, novo = preparar()
tar = next(S + "/pub/" + f for f in sorted(__import__("os").listdir(S + "/pub")) if f.endswith("-prumo-1.5.1.tgz"))  # <escopo>-prumo-<versao>.tgz
say = Saida("P6")
say("# P6 projeto instalado com escolhas (um opcional desligado, outro ligado)")
KJ = "spec/_fontes/kit.json"
BK = "spec/_fontes/backup.sh"


def linhas(o, *chaves):
    return "\n".join(l for l in o.splitlines() if any(c in l for c in chaves))


def cenario(titulo, nome, opcoes, ligado_core, desligados):
    """ligado_core: instancia core do opcional ligado, que se apaga; desligados: arquivos que NAO podem aparecer"""
    say("\n##### %s: instalar com %s" % (titulo, " ".join(opcoes)))
    extra = ["--recomendado", "--sem-perguntas"]
    for o in opcoes:
        extra += ["--opcional", o]
    p = projeto(t, env, nome, tar, extra=tuple(extra))
    rc, o = prumo(t, env, novo, "atualizar", p, ["--aplicar"], entrada="")
    say("base: atualizar --aplicar rc=%s" % rc)
    kj0 = open(os.path.join(p, KJ), "rb").read()
    say("desligados ausentes no projeto: %s" % {d: os.path.exists(os.path.join(p, d)) for d in desligados})
    for f in (ligado_core, BK):
        apagar(t, p, f)
    say("apagados: %s (core do opcional ligado) e %s (opcional)" % (ligado_core, BK))
    rc, o = prumo(t, env, novo, "atualizar", p, entrada="")
    say("## diagnostico rc=%s\n%s" % (rc, linhas(o, "falta ", "opcional", "voltou") + "\n(nenhuma linha sobre os desligados: %s)" % (not any(d in o for d in desligados))))
    # a tela, num terminal: Recomendado
    cmd = ["npm", "exec", "--offline", "--yes", "--package=" + novo, "--", "prumo", "atualizar", "--aplicar", "--projeto", p]
    rc, o, faltou = ptyrun(cmd, t, env, [("Mudar alguma escolha anterior", b"\r"), ("Trazer de volta?", b"\r")], timeout=120)
    say("## --aplicar no pty, Recomendado: rc=%s, passo sem aparecer=%s\n%s" % (rc, faltou, linhas(o, "O recomendado traz", "│  spec/", "│  .claude/", "│  .mcp", "│  .opencode", "voltou", "opcional  ")))
    say("existem: %s=%s %s=%s" % (ligado_core, os.path.exists(os.path.join(p, ligado_core)), BK, os.path.exists(os.path.join(p, BK))))
    # agora --trazer recomendado (sem terminal), com tudo de novo apagado: o recomendado nao traz o desligado
    apagar(t, p, BK)
    rc, o = prumo(t, env, novo, "atualizar", p, ["--aplicar", "--trazer", "recomendado"], entrada="")
    say("## --aplicar --trazer recomendado rc=%s\n%s" % (rc, linhas(o, "voltou", "opcional  ", "erro")))
    say("desligados seguem ausentes: %s" % {d: os.path.exists(os.path.join(p, d)) for d in desligados})
    kj1 = open(os.path.join(p, KJ), "rb").read()
    say("kit.json igual antes/depois (opcionais intactos): %s" % (kj0 == kj1))
    say("kit.json opcionais: %s" % json.dumps({k: v for k, v in json.loads(kj1).items() if "opcion" in k or "escolh" in k or k == "modulos"}, ensure_ascii=False)[:400])
    return p


cenario("A", "pa", ["navegador=nao", "verificar-comentarios=sim"], "spec/_fontes/verificar-comentarios.sh",
        [".claude/agents/navegador.md", ".opencode/agents/navegador.md"])
cenario("B", "pb", ["navegador=sim", "verificar-comentarios=nao", "verificar-documentacao=nao"], ".claude/agents/navegador.md",
        ["spec/_fontes/verificar-comentarios.sh", "spec/_fontes/verificar-documentacao.sh"])
