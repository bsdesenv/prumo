"""O hook so le o JSON; nada e executado."""
import json, os, shutil, subprocess, sys, tempfile
KIT = sys.argv[1]
DEST = ["rm -rf /", "git reset --hard", "git push --force origin main", "php artisan migrate:fresh"]
FORMAS = [("sozinho", "%s"), ("cd x && cmd", "cd x && %s"), ("cd x ; cmd", "cd x ; %s"),
          ("cd x (quebra de linha) cmd", "cd x\n%s"), ("echo oi (quebra) cmd", "echo oi\n%s"),
          ("git status (quebra) cmd", "git status\n%s"), ("ls & cmd", "ls & %s"),
          ("npm test (quebra) cmd", "npm test\n%s")]
raiz = tempfile.mkdtemp()
g = os.path.join(raiz, ".claude", "hooks")
os.makedirs(g)
shutil.copy(os.path.join(KIT, "pecas/claude/hooks/safety-net.sh"), g)
shutil.copy(os.path.join(KIT, "pecas/claude/settings.json"), os.path.join(raiz, ".claude"))
amb = dict(os.environ, SAFETY_NET_LOG=os.path.join(raiz, "log"), CLAUDE_PROJECT_DIR=raiz)
for nome, f in FORMAS:
    linha = []
    for agente in (None, "pleno"):
        for d in DEST:
            e = {"tool_name": "Bash", "tool_input": {"command": f % d}, "cwd": raiz}
            if agente:
                e["agent_type"] = agente
            r = subprocess.run(["bash", g + "/safety-net.sh"], input=json.dumps(e), capture_output=True, text=True, env=amb, cwd=raiz)
            linha.append("PASSA" if r.returncode == 0 else "barra")
    print("%-28s %s" % (nome, " ".join(linha)))
shutil.rmtree(raiz)
