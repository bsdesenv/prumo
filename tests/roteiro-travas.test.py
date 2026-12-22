#!/usr/bin/env python3
"""A conferência da trava, feita na conversa (item 7 do roteiro), dá o que o texto diz.

Lê os comandos dos três documentos e, num projeto instalado com cada assistente, passa cada um pela trava como
o assistente passa: no Claude Code, pelos hooks PreToolUse do settings.json instalado; no OpenCode, pelo plugin
instalado. Uso: python3 tests/roteiro-travas.test.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
DOCUMENTOS = ("COMO-REPLICAR.md", "docs/DOCUMENTACAO.md", "ATUALIZAR.md")
# o que os três repetem: os dois comandos, o que fazer quando não sai assim e o laço das outras travas
COMUNS = ("- `cat conferencia-da-trava.log`", "- `git status --short`", "- O primeiro respondeu",
          "- O segundo foi barrado", "for t in trava-pleno")
MOTIVO = "casa com Read(**/*.log)"
PLUGIN = """
const { SafetyNet } = await import(process.argv[1])
const trava = await SafetyNet({ directory: process.argv[2] })
try { await trava["tool.execute.before"]({ tool: "bash" }, { args: { command: process.argv[3] } }) }
catch (erro) { console.error(erro.message); process.exit(2) }
"""
FALHAS = []


def conferir(nome, ok, detalhe=""):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        FALHAS.append(nome)
        if detalhe:
            print("       " + detalhe.strip().replace("\n", "\n       ")[-600:])


def comuns(rel):
    with open(os.path.join(AQUI, rel), encoding="utf-8") as f:
        linhas = [ln.strip() for ln in f]
    return [ln for comeco in COMUNS for ln in linhas if ln.startswith(comeco)]


TEXTO = comuns(DOCUMENTOS[0])
conferir("o roteiro traz os dois comandos, o que fazer e o laço", len(TEXTO) == len(COMUNS))
for rel in DOCUMENTOS[1:]:
    conferir(f"{rel} repete o mesmo texto", comuns(rel) == TEXTO)
for trecho in (MOTIVO, "disableAllHooks", "começando por 1"):
    conferir(f"o texto diz {trecho}", trecho in "\n".join(TEXTO))


def claude(proj, env, comando):
    """(saída, mensagem) dos hooks PreToolUse do Bash, como o Claude Code os roda: a 2 de um deles barra."""
    with open(os.path.join(proj, ".claude", "settings.json"), encoding="utf-8") as f:
        grupos = json.load(f)["hooks"]["PreToolUse"]
    entrada = json.dumps({"tool_name": "Bash", "tool_input": {"command": comando}, "cwd": proj})
    rodados = [subprocess.run(["sh", "-c", h["command"]], input=entrada, capture_output=True, text=True, cwd=proj,
                              env={**env, "CLAUDE_PROJECT_DIR": proj}, timeout=60)
               for g in grupos if re.fullmatch(g.get("matcher") or ".*", "Bash") for h in g["hooks"]]
    saidas = [r.returncode for r in rodados]
    return (2 if 2 in saidas else max(saidas, default=0)), "".join(r.stderr for r in rodados)


def opencode(proj, env, comando):
    """(saída, mensagem) do plugin instalado antes de o OpenCode rodar o comando."""
    plugin = os.path.join(proj, ".opencode", "plugins", "safety-net.js")
    r = subprocess.run(["node", "--input-type=module", "-e", PLUGIN, plugin, proj, comando], capture_output=True,
                       text=True, cwd=proj, env=env, timeout=60)
    return r.returncode, r.stderr


for runtime, passar in (("claude", claude), ("opencode", opencode)) if len(TEXTO) == len(COMUNS) else ():
    barrado, livre = [re.match(r"- `([^`]+)`", ln).group(1) for ln in TEXTO[:2]]
    with tempfile.TemporaryDirectory() as base:
        proj = os.path.join(os.path.realpath(base), "p")
        cfg = os.path.join(base, "gitconfig")
        open(cfg, "w").close()
        env = {**os.environ, "HOME": base, "GIT_CONFIG_GLOBAL": cfg, "GIT_CONFIG_NOSYSTEM": "1",
               "PRUMO_SEM_DETECCAO": "1"}
        subprocess.run(["git", "init", "-q", proj], env=env, check=True, capture_output=True)
        r = subprocess.run([sys.executable, os.path.join(AQUI, "instalar.py"), "--projeto", proj, "--runtimes",
                            runtime, "--ignorar", "nao", "--versionar", "nenhum", "--trava", "nao",
                            "--sem-perguntas"], env=env, capture_output=True, text=True, cwd=proj,
                           stdin=subprocess.DEVNULL)
        conferir(f"{runtime}: o preparo instalou", r.returncode == 0, r.stdout + r.stderr)
        codigo, erro = passar(proj, env, barrado)
        conferir(f"{runtime}: o primeiro comando é barrado, com o motivo do texto", codigo == 2 and MOTIVO in erro,
                 f"saída {codigo}: {erro}")
        codigo, erro = passar(proj, env, livre)
        conferir(f"{runtime}: o segundo passa pela trava", codigo == 0, f"saída {codigo}: {erro}")
        codigo, erro = passar(proj, env, TEXTO[-1])
        conferir(f"{runtime}: a trava deixa o assistente rodar o laço", codigo == 0, f"saída {codigo}: {erro}")
        laco = subprocess.run(["sh", "-c", TEXTO[-1]], cwd=proj, env=env, capture_output=True, text=True,
                              stdin=subprocess.DEVNULL, timeout=120)
        linhas = laco.stdout.splitlines()
        conferir(f"{runtime}: o laço testa as travas instaladas, todas ok",
                 len(linhas) >= 2 and all(ln.endswith(" ok") for ln in linhas), laco.stdout)

print(f"roteiro-travas: {len(FALHAS)} falha(s)")
sys.exit(1 if FALHAS else 0)
