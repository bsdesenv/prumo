#!/usr/bin/env python3
"""Harness do aviso-travas.py: repositorio descartavel com os hooks do kit, e um opencode falso.

Prova os dois sentidos: avisa com core.hooksPath ausente ou apontando para outra pasta, com hook sem
permissao de execucao e com o opencode 2.x num projeto que usa o opencode; cala com tudo ligado, com
o opencode 1.x, fora de repositorio git, sem hooks do kit e em entrada quebrada. O opencode so se
confere na abertura: no fim de cada resposta, so o que e rapido. A lista de guarda avisa nos dois
eventos, uma linha por problema (nao existe, nao se le, perdeu regra do ultimo commit), e cala quando
esta certa, e com a guarda ausente, sem o modo --aviso ou que dorme alem de 2 s.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

falhas = []
saidas = []  # cada saida do hook, para conferir as palavras proibidas em toda mensagem


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def escrever(caminho, texto, exe=False):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w") as f:
        f.write(texto)
    os.chmod(caminho, 0o755 if exe else 0o644)


with tempfile.TemporaryDirectory() as tmp:
    proj, bin_ = os.path.join(tmp, "proj"), os.path.join(tmp, "bin")
    # O hook roda de uma copia sem a guarda ao lado: a lista de quem usa o kit nunca entra no teste. Os
    # casos da lista rodam numa copia propria, mais abaixo.
    ORIGEM = os.path.dirname(os.path.abspath(__file__))
    hooks = os.path.join(tmp, "hooks")
    os.makedirs(hooks)
    shutil.copy2(os.path.join(ORIGEM, "aviso-travas.py"), hooks)
    HOOK = os.path.join(hooks, "aviso-travas.py")
    for h in ("pre-commit", "commit-msg", "post-commit", "post-rewrite", "post-checkout", "post-merge"):
        escrever(os.path.join(proj, "spec", "_fontes", "hooks", h), "#!/bin/sh\nexit 0\n", exe=True)
    subprocess.run(["git", "init", "-q", proj], check=True)
    escrever(os.path.join(bin_, "opencode"), "#!/bin/sh\necho 1.19.5\n", exe=True)

    def rodar(evento="Stop", entrada=None, onde=proj, hook=HOOK):
        e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        e.update(CLAUDE_PROJECT_DIR=onde, PATH=bin_ + os.pathsep + e["PATH"])
        r = subprocess.run([sys.executable, hook], capture_output=True, text=True, env=e,
                           input=entrada if entrada is not None else json.dumps({"hook_event_name": evento}))
        saidas.append(r.stdout.strip())
        return r.returncode, r.stdout.strip()

    def aviso(*args, **kw):
        rc, out = rodar(*args, **kw)
        return json.loads(out).get("systemMessage", "") if rc == 0 and out else ""

    def hooks_path(valor):
        subprocess.run(["git", "-C", proj, "config", "--unset", "core.hooksPath"], capture_output=True)
        if valor:
            subprocess.run(["git", "-C", proj, "config", "core.hooksPath", valor], check=True)

    NAO_USA = ("A trava de commit está desligada: o git não usa a pasta spec/_fontes/hooks, e o commit passa "
               "sem as conferências do kit. Para ligar: git config core.hooksPath spec/_fontes/hooks")
    SEM_X = ("A trava de commit está desligada: o git ignora commit-msg, sem permissão de execução. "
             "Para ligar: chmod +x spec/_fontes/hooks/commit-msg")
    OPENCODE_2 = ("A trava de comandos perigosos não funciona no OpenCode 2.3.0: o plugin dela é da versão 1. "
                  "Para voltar a ter a trava: volte o OpenCode para a 1.19.5.")
    msg = aviso()
    conferir("core.hooksPath ausente: avisa no Stop, com a mensagem inteira", msg == NAO_USA)
    conferir("core.hooksPath ausente: avisa tambem na abertura", aviso("SessionStart") == NAO_USA)
    # Projeto aberto por um link (no macOS o TMPDIR passa pelo /var): o comando que liga continua
    # relativo ao topo do repositorio, sem o ../ do caminho do link.
    atalho = os.path.join(tmp, "atalho")
    os.symlink(proj, atalho)
    conferir("projeto aberto por link: o comando que liga sai relativo ao topo",
             aviso(onde=atalho) == NAO_USA)
    rc, out = rodar()
    conferir("o aviso vai so ao usuario e nao bloqueia", rc == 0 and "additionalContext" not in out
             and "decision" not in out)
    hooks_path(".git/hooks")
    conferir("core.hooksPath em outra pasta: avisa com a mensagem inteira", aviso() == NAO_USA)
    hooks_path("spec/_fontes/hooks")
    conferir("tudo ligado: silencio no Stop", rodar() == (0, ""))
    conferir("tudo ligado e opencode 1.x: silencio na abertura", rodar("SessionStart") == (0, ""))
    hooks_path(os.path.join(proj, "spec", "_fontes", "hooks"))
    conferir("core.hooksPath absoluto para a mesma pasta conta como ligado", rodar() == (0, ""))
    os.chmod(os.path.join(proj, "spec", "_fontes", "hooks", "commit-msg"), 0o644)
    msg = aviso()
    conferir("hook sem permissao de execucao: avisa com a mensagem inteira", msg == SEM_X)
    os.chmod(os.path.join(proj, "spec", "_fontes", "hooks", "commit-msg"), 0o755)
    HOOKS = os.path.join(proj, "spec", "_fontes", "hooks")
    for h in ("pre-commit", "commit-msg"):
        os.chmod(os.path.join(HOOKS, h), 0o644)
    SEM_X_DOIS = ("A trava de commit está desligada: o git ignora pre-commit, commit-msg, sem permissão de execução. "
                  "Para ligar: chmod +x spec/_fontes/hooks/pre-commit spec/_fontes/hooks/commit-msg")
    conferir("dois hooks sem permissao de execucao: a mensagem inteira, com o chmod dos dois",
             aviso() == SEM_X_DOIS)
    for h in ("pre-commit", "commit-msg"):
        os.chmod(os.path.join(HOOKS, h), 0o755)
    escrever(os.path.join(bin_, "opencode"), "#!/bin/sh\necho 2.3.0\n", exe=True)
    conferir("opencode 2.x sem o opencode no projeto: silencio", rodar("SessionStart") == (0, ""))
    os.makedirs(os.path.join(proj, ".opencode"))
    conferir("opencode 2.x num projeto com opencode: avisa na abertura", aviso("SessionStart") == OPENCODE_2)
    hooks_path(None)
    conferir("commit sem trava e opencode 2.x: as duas mensagens, uma por linha, na abertura",
             aviso("SessionStart") == NAO_USA + "\n" + OPENCODE_2)
    hooks_path("spec/_fontes/hooks")
    conferir("opencode 2.x: no Stop nao confere, porque o CLI e lento", rodar() == (0, ""))
    escrever(os.path.join(proj, "spec", "_fontes", "kit.json"), json.dumps({"runtimes": ["claude"]}))
    conferir("a resposta runtimes vence a pasta .opencode", rodar("SessionStart") == (0, ""))
    os.remove(os.path.join(proj, "spec", "_fontes", "kit.json"))
    conferir("outro evento: silencio", rodar("UserPromptSubmit") == (0, ""))
    conferir("entrada quebrada: silencio, sem bloquear", rodar(entrada="{") == (0, ""))
    fora = os.path.join(tmp, "fora")
    escrever(os.path.join(fora, "spec", "_fontes", "hooks", "pre-commit"), "#!/bin/sh\n", exe=True)
    conferir("fora de repositorio git: silencio", rodar(onde=fora) == (0, ""))
    sem = os.path.join(tmp, "sem")
    subprocess.run(["git", "init", "-q", sem], check=True)
    conferir("repositorio sem os hooks do kit: silencio", rodar(onde=sem) == (0, ""))

    def nos_dois(onde, hook=HOOK):
        return aviso("Stop", onde=onde, hook=hook), aviso("SessionStart", onde=onde, hook=hook)

    # A lista de guarda: o projeto com o aviso e a guarda instalados, e a lista ao lado, como a guarda a procura.
    com_lista = os.path.join(tmp, "com-lista")
    hooks_l = os.path.join(com_lista, ".claude", "hooks")
    shutil.copytree(os.path.join(ORIGEM, "guarda"), os.path.join(hooks_l, "guarda"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy2(os.path.join(ORIGEM, "aviso-travas.py"), hooks_l)
    subprocess.run(["git", "init", "-q", com_lista], check=True)
    LISTA = os.path.join(com_lista, ".claude", "guarda.json")
    GUARDA_PY = os.path.join(hooks_l, "guarda", "guarda.py")
    REGRA = {"id": "x-zera", "programa": ["x"], "motivo": "m", "barra": ["x a"], "passa": ["x b"]}

    def lista(texto):
        if texto is None:
            if os.path.exists(LISTA):
                os.remove(LISTA)
        else:
            escrever(LISTA, texto)

    def na_lista():
        return nos_dois(com_lista, os.path.join(hooks_l, "aviso-travas.py"))

    def git_l(*args):
        subprocess.run(["git", "-C", com_lista, "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                        "-c", "commit.gpgsign=false", *args], check=True, capture_output=True)

    lista(None)
    ausente = na_lista()
    lista("{")
    quebrada = na_lista()
    lista(json.dumps({"regras": [REGRA]}))
    git_l("add", ".claude/guarda.json")
    git_l("commit", "-q", "-m", "lista")
    certa = na_lista()
    lista(json.dumps({"regras": []}))
    sem_regra = na_lista()
    lista(None)
    apagada = na_lista()
    PERDEU = "a lista de guarda perdeu regra em relação ao último commit: x-zera"
    NAO_EXISTE = "a lista de guarda não existe (.claude/guarda.json): valem só as regras do kit"
    conferir("a lista com problema avisa uma linha por problema, e a certa nada",
             ausente == (NAO_EXISTE,) * 2 and certa == ("", "") and sem_regra == (PERDEU,) * 2
             and apagada == (NAO_EXISTE + "\n" + PERDEU,) * 2 and quebrada[0] == quebrada[1]
             and quebrada[0].startswith("a lista de guarda não se lê") and "\n" not in quebrada[0])
    with open(GUARDA_PY, encoding="utf-8") as f:
        guarda_real = f.read()
    escrever(GUARDA_PY, "import sys\nprint('uso')\nsys.exit(1)\n")
    conferir("guarda sem o modo, que sai 1: nao vira aviso", na_lista() == ("", ""))
    os.remove(GUARDA_PY)
    conferir("guarda ausente: silencio e o hook sai 0",
             all(rodar(e, onde=com_lista, hook=os.path.join(hooks_l, "aviso-travas.py")) == (0, "")
                 for e in ("Stop", "SessionStart")))
    escrever(GUARDA_PY, "import time\ntime.sleep(5)\n")
    inicio = time.time()
    dormiu = na_lista()
    gasto = time.time() - inicio
    conferir("guarda que dorme alem de 2 s: silencio, sem passar de 2 s por evento",
             dormiu == ("", "") and gasto < 6)
    escrever(GUARDA_PY, guarda_real)

    # A mensagem neutra com o core.hooksPath de fora do kit (o husky): a frase da guarda soma a da trava,
    # so nesse caso. Com o hooksPath do kit, ou sem neutra, nada novo aparece.
    GUARDA = ("A guarda da mensagem do commit só vale pelo safety-net, porque o core.hooksPath não aponta para "
              "o kit. Para religar: git config core.hooksPath spec/_fontes/hooks")
    neutro = os.path.join(tmp, "neutro")
    subprocess.run(["git", "init", "-q", neutro], check=True)
    for h in ("pre-commit", "commit-msg", "post-commit", "post-rewrite", "post-checkout", "post-merge"):
        escrever(os.path.join(neutro, "spec", "_fontes", "hooks", h), "#!/bin/sh\nexit 0\n", exe=True)
    KIT_JSON = os.path.join(neutro, "spec", "_fontes", "kit.json")

    def hooks_path_do_neutro(valor):
        subprocess.run(["git", "-C", neutro, "config", "--unset", "core.hooksPath"], capture_output=True)
        if valor:
            subprocess.run(["git", "-C", neutro, "config", "core.hooksPath", valor], check=True)

    escrever(KIT_JSON, json.dumps({"git": {"mensagem": "neutra"}}))
    hooks_path_do_neutro(".husky/_")
    conferir("mensagem neutra com hooksPath de fora (husky): a frase da guarda soma a da trava, nos dois eventos",
             nos_dois(neutro) == (NAO_USA + "\n" + GUARDA, NAO_USA + "\n" + GUARDA))
    hooks_path_do_neutro("spec/_fontes/hooks")
    conferir("mensagem neutra com o hooksPath do kit: silencio nos dois eventos", nos_dois(neutro) == ("", ""))
    hooks_path_do_neutro(None)
    conferir("mensagem neutra sem hooksPath: a trava e a guarda, uma por linha",
             nos_dois(neutro) == (NAO_USA + "\n" + GUARDA, NAO_USA + "\n" + GUARDA))
    hooks_path_do_neutro(".husky/_")
    escrever(KIT_JSON, json.dumps({"git": {"mensagem": "kit"}}))
    conferir("mensagem kit com hooksPath de fora: so a trava, sem a frase da guarda",
             nos_dois(neutro) == (NAO_USA, NAO_USA))
    os.remove(KIT_JSON)
    conferir("kit.json ausente com hooksPath de fora: so a trava", nos_dois(neutro) == (NAO_USA, NAO_USA))
    escrever(KIT_JSON, "{")
    conferir("kit.json ilegivel com hooksPath de fora: so a trava", nos_dois(neutro) == (NAO_USA, NAO_USA))
    escrever(KIT_JSON, json.dumps({"git": {"mensagem": "neutra"}}))
    hooks_path_do_neutro("spec/_fontes/hooks")
    for h in ("post-commit", "post-rewrite"):
        os.chmod(os.path.join(neutro, "spec", "_fontes", "hooks", h), 0o644)
    conferir("post-commit e post-rewrite sem permissao: avisa os dois, com o chmod dos dois",
             aviso("Stop", onde=neutro) == "A trava de commit está desligada: o git ignora post-commit, post-rewrite, "
                                           "sem permissão de execução. Para ligar: chmod +x spec/_fontes/hooks/"
                                           "post-commit spec/_fontes/hooks/post-rewrite")
    for h in ("post-commit", "post-rewrite"):
        os.chmod(os.path.join(neutro, "spec", "_fontes", "hooks", h), 0o755)
    for h in ("post-checkout", "post-merge"):
        os.chmod(os.path.join(neutro, "spec", "_fontes", "hooks", h), 0o644)
    conferir("post-checkout e post-merge sem permissao: avisa os dois, com o chmod dos dois",
             aviso("Stop", onde=neutro) == "A trava de commit está desligada: o git ignora post-checkout, post-merge, "
                                           "sem permissão de execução. Para ligar: chmod +x spec/_fontes/hooks/"
                                           "post-checkout spec/_fontes/hooks/post-merge")
    for h in ("post-checkout", "post-merge"):
        os.chmod(os.path.join(neutro, "spec", "_fontes", "hooks", h), 0o755)

    mensagens = [json.loads(s)["systemMessage"] for s in saidas if s]
    conferir("nenhuma mensagem ao usuario fala em vermelho, amarelo, regrava ou TTL",
             bool(mensagens) and not any(p in m.lower() for m in mensagens
                                         for p in ("vermelho", "amarelo", "regrava", "ttl")))

print(f"aviso-travas: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
