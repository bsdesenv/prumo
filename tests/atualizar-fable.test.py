#!/usr/bin/env python3
"""Atualizar o kit preserva a escolha do fable e a queda (aviso-fable).

O kit do teste é uma cópia da árvore de trabalho num repositório temporário, com duas versões (v1.0.0 e v1.0.1, a
segunda com o aviso-fable.py mudado). O projeto instala a v1.0.0 com o fable no pleno, e o atualizar leva à v1.0.1.
Prova: o `model: fable` do agente e o `fable` do kit.json seguem como a pessoa escolheu (o atualizar não toca
instância nem resposta), o hook novo chega, a fiação dele nos cinco eventos segue no settings.json, e a queda
funciona depois da atualização com o hook que o projeto passou a ter.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
casos = []
ERRO = ("Agent terminated early due to an API error: Claude stopped here because Fable 5.2 now requires usage "
        "credits. To keep this agent going, switch models or continue with usage credits. (error type rate_limit)")


def conferir(nome, ok):
    casos.append((nome, bool(ok)))
    print(("ok     " if ok else "FALHA  ") + nome)


with tempfile.TemporaryDirectory() as tmp:
    casa = os.path.join(tmp, "casa")
    os.makedirs(casa)
    env = dict(os.environ, HOME=casa, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@t", TMPDIR=os.path.join(tmp, "tmp"), PRUMO_SEM_REDE="1")
    os.makedirs(env["TMPDIR"])

    def git(cwd, *a):
        return subprocess.run(["git", "-C", cwd, *a], capture_output=True, text=True, env=env, check=True)

    kit = os.path.join(tmp, "kit")
    arquivos = subprocess.run(["git", "-C", RAIZ, "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
                              capture_output=True, text=True, env=env, check=True).stdout.split("\0")
    for rel in filter(None, arquivos):
        origem = os.path.join(RAIZ, rel)
        if os.path.isfile(origem):
            os.makedirs(os.path.dirname(os.path.join(kit, rel)) or kit, exist_ok=True)
            shutil.copy2(origem, os.path.join(kit, rel))
    git(kit, "init", "-q")
    git(kit, "config", "core.hooksPath", "/dev/null")
    git(kit, "add", "-A")
    git(kit, "commit", "-qm", "v1.0.0")
    git(kit, "tag", "v1.0.0")

    proj = os.path.join(tmp, "proj")
    os.makedirs(proj)
    git(proj, "init", "-q")
    inst = subprocess.run([sys.executable, os.path.join(kit, "instalar.py"), "--projeto", proj, "--runtimes", "claude",
                           "--sem-perguntas", "--modelo", "claude:pleno=fable", "--modelo", "claude:leve=haiku",
                           "--modelo", "claude:principal=opus"],
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env)
    hook = os.path.join(proj, ".claude", "hooks", "aviso-fable.py")
    pleno = os.path.join(proj, ".claude", "agents", "pleno.md")
    kj = os.path.join(proj, "spec", "_fontes", "kit.json")

    def modelo_do_agente(caminho):
        with open(caminho, encoding="utf-8") as f:
            return [l.split(":", 1)[1].strip() for l in f if l.startswith("model:")][0]

    def fiado():
        with open(os.path.join(proj, ".claude", "settings.json"), encoding="utf-8") as f:
            h = json.load(f)["hooks"]
        return sorted(ev for ev, grupos in h.items()
                      if any("aviso-fable.py" in x.get("command", "") for g in grupos for x in g.get("hooks", [])))

    conferir("a instalação com o fable no pleno funciona e traz o hook",
             inst.returncode == 0 and os.path.isfile(hook))
    conferir("o fable foi o que a pessoa escolheu (agente e kit.json) e o padrão não o escolheu para os outros",
             modelo_do_agente(pleno) == "fable" and modelo_do_agente(os.path.join(proj, ".claude", "agents", "mecanico.md")) == "haiku"
             and json.load(open(kj, encoding="utf-8"))["modelos"]["claude"]["pleno"] == "fable")
    eventos = ["PostToolUse", "PostToolUseFailure", "PreToolUse", "StopFailure", "SubagentStop"]
    conferir("o settings.json liga o aviso-fable nos cinco eventos", fiado() == eventos)

    # a v1.0.1: o hook muda no kit, o projeto atualiza
    with open(os.path.join(kit, "pecas", "claude", "hooks", "aviso-fable.py"), "a", encoding="utf-8") as f:
        f.write("# v1.0.1\n")
    git(kit, "commit", "-qam", "v1.0.1")
    git(kit, "tag", "v1.0.1")
    antes = open(hook, encoding="utf-8").read()
    r = subprocess.run([sys.executable, os.path.join(kit, "atualizar.py"), "--projeto", proj, "--aplicar"],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env, cwd=proj)
    depois = open(hook, encoding="utf-8").read()
    conferir("o atualizar leva o aviso-fable novo ao projeto",
             depois != antes and depois.endswith("# v1.0.1\n"))
    conferir("depois de atualizar, o agente segue em fable e o kit.json também",
             modelo_do_agente(pleno) == "fable"
             and json.load(open(kj, encoding="utf-8"))["modelos"]["claude"] == {"principal": "opus", "leve": "haiku", "pleno": "fable"})
    conferir("depois de atualizar, a fiação do aviso-fable segue nos cinco eventos", fiado() == eventos)

    # a queda, com o hook atualizado, no projeto atualizado: erro do fable, depois a chamada vai ao opus
    envh = dict(env, CLAUDE_PROJECT_DIR=proj)

    def hook_roda(evento):
        s = subprocess.run([sys.executable, hook], input=json.dumps(evento), capture_output=True, text=True, env=envh)
        return s.returncode, (json.loads(s.stdout)["hookSpecificOutput"] if s.stdout.strip() else None)

    chamada = {"subagent_type": "pleno", "prompt": "Decidir: onde fica a query\nfaça", "description": "d"}
    pre = {"session_id": "a1", "hook_event_name": "PreToolUse", "tool_name": "Agent", "tool_input": chamada}
    conferir("projeto atualizado: sem marca, o pleno em fable vai ao fable", hook_roda(pre) == (0, None))
    c, h = hook_roda({"session_id": "a1", "hook_event_name": "PostToolUseFailure", "tool_name": "Agent", "error": ERRO})
    conferir("projeto atualizado: o erro do fable orienta e fixa o opus pelo papel do kit.json",
             c == 0 and "--modelo claude:pleno=opus" in h["additionalContext"])
    c, h = hook_roda(pre)
    conferir("projeto atualizado: com a marca, a chamada do pleno (fable no frontmatter) sai com model opus",
             c == 0 and h["updatedInput"] == dict(chamada, model="opus"))

falhas = [n for n, ok in casos if not ok]
print("atualizar-fable: %d falha(s)" % len(falhas))
sys.exit(1 if falhas else 0)
