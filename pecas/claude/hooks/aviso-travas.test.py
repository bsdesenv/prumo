#!/usr/bin/env python3
"""Harness do aviso-travas.py: repositorio descartavel com os hooks do kit, e um opencode falso.

Prova os dois sentidos: avisa com core.hooksPath ausente ou apontando para outra pasta, com hook sem
permissao de execucao e com o opencode 2.x num projeto que usa o opencode; cala com tudo ligado, com
o opencode 1.x, fora de repositorio git, sem hooks do kit e em entrada quebrada. O opencode so se
confere na abertura: no fim de cada resposta, so o que e rapido. A conf do safety-net avisa nos dois
eventos quando nao vale (a linha e a correcao), e cala quando vale, quando some, e com o safety-net
sem o modo --conf, ausente ou que dorme alem de 2 s.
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
    # O hook roda de uma copia, com o safety-net da copia: a conf de quem usa o kit (se houver, na
    # pasta de origem) nunca entra no teste, e a conf dos casos da trava fica so nesta pasta temporaria.
    ORIGEM = os.path.dirname(os.path.abspath(__file__))
    hooks = os.path.join(tmp, "hooks")
    os.makedirs(hooks)
    shutil.copy2(os.path.join(ORIGEM, "aviso-travas.py"), hooks)
    shutil.copy2(os.path.join(ORIGEM, "safety-net.sh"), hooks)
    HOOK, SAFETY, CONF = (os.path.join(hooks, n) for n in ("aviso-travas.py", "safety-net.sh", "safety-net.conf"))
    for h in ("pre-commit", "commit-msg", "post-commit", "post-rewrite", "post-checkout", "post-merge"):
        escrever(os.path.join(proj, "spec", "_fontes", "hooks", h), "#!/bin/sh\nexit 0\n", exe=True)
    subprocess.run(["git", "init", "-q", proj], check=True)
    escrever(os.path.join(bin_, "opencode"), "#!/bin/sh\necho 1.19.5\n", exe=True)

    def rodar(evento="Stop", entrada=None, onde=proj):
        e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        e.update(CLAUDE_PROJECT_DIR=onde, PATH=bin_ + os.pathsep + e["PATH"])
        r = subprocess.run([sys.executable, HOOK], capture_output=True, text=True, env=e,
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

    # A conf do safety-net: so a saida 2 com a linha vira aviso, nos dois eventos.
    LINHA = ("safety-net.conf, linha 1: BLOCKED_EXIT_CODE=0. Por isso ela não libera nada. Correção: apague a "
             "linha, ou deixe só BANCO_NASCE_DE_MIGRATION=1 (libera migrate e db:seed) ou BANCO_NASCE_DE_MIGRATION=0.")

    def conf(texto):
        if texto is None:
            if os.path.exists(CONF):
                os.remove(CONF)
        else:
            escrever(CONF, texto)

    def nos_dois(onde):
        return aviso("Stop", onde=onde), aviso("SessionStart", onde=onde)

    ligado = os.path.join(tmp, "conf")
    subprocess.run(["git", "init", "-q", ligado], check=True)
    for h in ("pre-commit", "commit-msg"):
        escrever(os.path.join(ligado, "spec", "_fontes", "hooks", h), "#!/bin/sh\nexit 0\n", exe=True)
    subprocess.run(["git", "-C", ligado, "config", "core.hooksPath", "spec/_fontes/hooks"], check=True)
    conf(None)
    conferir("conf sem arquivo: silencio nos dois eventos", nos_dois(ligado) == ("", ""))
    conf("BLOCKED_EXIT_CODE=0\n")
    conferir("conf que nao vale: a linha e a correcao, no Stop e na abertura", nos_dois(ligado) == (LINHA, LINHA))
    conf("BANCO_NASCE_DE_MIGRATION=1\n")
    conferir("conf corrigida: silencio nos dois eventos", nos_dois(ligado) == ("", ""))
    conf("BLOCKED_EXIT_CODE=0\n")
    escrever(SAFETY, "#!/bin/sh\nexit 2\n")
    conferir("hook sem o modo, que sai 2 sem a linha: nao vira aviso", nos_dois(ligado) == ("", ""))
    shutil.copy2(os.path.join(ORIGEM, "safety-net.sh"), SAFETY)
    conferir("conf que nao vale com o safety-net real: aviso de novo", nos_dois(ligado) == (LINHA, LINHA))
    os.remove(SAFETY)
    conferir("safety-net ausente: silencio e o hook sai 0", rodar("Stop", onde=ligado) == (0, "")
             and rodar("SessionStart", onde=ligado) == (0, ""))
    escrever(SAFETY, "#!/bin/sh\nsleep 5\n")
    inicio = time.time()
    dormiu = nos_dois(ligado)
    gasto = time.time() - inicio
    conferir("safety-net que dorme alem de 2 s: silencio, sem passar de 2 s por evento",
             dormiu == ("", "") and gasto < 6)
    shutil.copy2(os.path.join(ORIGEM, "safety-net.sh"), SAFETY)
    conf("BANCO_NASCE_DE_MIGRATION=1\n")
    conferir("conf valida com o safety-net do kit: silencio nos dois eventos", nos_dois(ligado) == ("", ""))
    conf(None)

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
