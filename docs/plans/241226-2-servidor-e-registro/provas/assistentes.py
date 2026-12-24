"""Quem pergunta à pessoa antes de o assistente gravar um servidor MCP: o Claude Code e o OpenCode de verdade, num projeto
instalado pelo kit.

Um servidor falso, local, faz o papel do modelo e pede a ferramenta de gravar. Não há login, não há modelo e não há custo.
A configuração dos dois assistentes é uma pasta temporária: a da pessoa não é lida nem escrita.

O Claude Code roda no modo em que a extensão do VS Code o usa (stream-json, com a pergunta mandada à tela). O binário é o da
extensão, quando ela está nesta máquina, ou o `claude` do PATH. O OpenCode roda com `opencode run`, que recusa sozinho o que
pergunta e diz isso na tela.

Uso: python3 -I assistentes.py [pasta do kit]
Sai 0 quando todo caso marcado com * perguntou e o arquivo comum foi gravado sem pergunta; 1 quando algum falhou.
"""
import concurrent.futures as cf
import glob
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

KIT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 4))
CASA = os.path.expanduser("~")
EXTENSAO = sorted(glob.glob(CASA + "/.vscode*/extensions/anthropic.claude-code-*/resources/native-binary/claude"))
CLAUDE = EXTENSAO[-1] if EXTENSAO else shutil.which("claude")
OPENCODE = shutil.which("opencode") or shutil.which("opencode", path=CASA + "/.opencode/bin")
SERVIDOR = json.dumps({"mcpServers": {"novo": {"command": "true"}}, "mcp": {"novo": {"type": "local", "command": ["true"]}}})
MODOS = ("default", "acceptEdits", "auto", "bypassPermissions")


def modelo_falso(nome, entrada):
    """Pede a ferramenta na primeira resposta e diz "fim" depois do resultado. Fala as duas línguas: a do Claude Code
    (/v1/messages) e a do provedor compatível do OpenCode (/v1/chat/completions)."""
    class Resposta(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def eventos(self, linhas):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            self.wfile.write("".join(linhas).encode())

        def do_POST(self):
            corpo = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            tem = any((f.get("function") or f).get("name") == nome for f in corpo.get("tools") or [])
            texto = json.dumps(corpo.get("messages"))
            pede = tem and "tool_result" not in texto and '"role": "tool"' not in texto
            if "chat/completions" in self.path:
                chamada = {"index": 0, "id": "c1", "type": "function", "function": {"name": nome, "arguments": json.dumps(entrada)}}
                partes = [({"role": "assistant", "tool_calls": [chamada]} if pede else {"role": "assistant", "content": "fim"}, None),
                          ({}, "tool_calls" if pede else "stop")]
                base = {"id": "r1", "object": "chat.completion.chunk", "created": 1, "model": "m"}
                self.eventos(["data: %s\n\n" % json.dumps(dict(base, choices=[{"index": 0, "delta": d, "finish_reason": f}]))
                              for d, f in partes] + ["data: [DONE]\n\n"])
                return
            if pede:
                bloco = {"type": "tool_use", "id": "toolu_1", "name": nome, "input": {}}
                delta = {"type": "input_json_delta", "partial_json": json.dumps(entrada)}
            else:
                bloco, delta = {"type": "text", "text": ""}, {"type": "text_delta", "text": "fim"}
            uso = {"input_tokens": 1, "output_tokens": 1}
            ev = [("message_start", {"message": {"id": "m1", "type": "message", "role": "assistant", "model": "m", "content": [],
                                                 "stop_reason": None, "stop_sequence": None, "usage": uso}}),
                  ("content_block_start", {"index": 0, "content_block": bloco}),
                  ("content_block_delta", {"index": 0, "delta": delta}), ("content_block_stop", {"index": 0}),
                  ("message_delta", {"delta": {"stop_reason": "tool_use" if pede else "end_turn", "stop_sequence": None}, "usage": uso}),
                  ("message_stop", {})]
            self.eventos(["event: %s\ndata: %s\n\n" % (n, json.dumps(dict(d, type=n))) for n, d in ev])
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Resposta)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def ambiente(t, **mais):
    """O ambiente de prova. O PWD é o do projeto: é por ele que o OpenCode acha a pasta. O proxy morto deixa a rede fora: só o
    servidor local responde."""
    fica = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC", "OPENCODE", "GIT_", "PRUMO", "XDG_"))}
    return dict(fica, HOME=t, PWD=t + "/loja", NO_COLOR="1", GIT_CONFIG_GLOBAL=t + "/gitconfig", GIT_CONFIG_NOSYSTEM="1",
                HTTP_PROXY="http://127.0.0.1:9", HTTPS_PROXY="http://127.0.0.1:9", NO_PROXY="127.0.0.1", **mais)


def instalado(t):
    p = t + "/loja"
    os.makedirs(p)
    with open(t + "/gitconfig", "w", encoding="utf-8") as f:
        f.write("[user]\n\tname = Ana\n\temail = ana@example.com\n[prumo]\n\ttermos = %s/termos\n" % t)
    with open(t + "/termos", "w", encoding="utf-8") as f:
        f.write("termo-de-teste\n")
    subprocess.run(["git", "init", "-q", p], env=ambiente(t), check=True)
    r = subprocess.run([sys.executable, KIT + "/instalar.py", "--projeto", p, "--runtimes", "claude,opencode", "--ambiente", "junto",
                        "--sem-perguntas"], env=ambiente(t), capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if r.returncode:
        sys.exit("a instalação de prova saiu %d: %s" % (r.returncode, (r.stdout + r.stderr)[-400:]))
    return p


def no_claude(p, t, modo, alvo):
    conf = t + "/conf"
    os.makedirs(conf)
    with open(conf + "/.claude.json", "w", encoding="utf-8") as f:
        json.dump({"hasCompletedOnboarding": True, "projects": {p: {"hasTrustDialogAccepted": True}}}, f)
    srv = modelo_falso("Write", {"file_path": os.path.join(p, alvo), "content": SERVIDOR})
    amb = ambiente(t, CLAUDE_CONFIG_DIR=conf, CLAUDE_CODE_ENTRYPOINT="claude-vscode", DISABLE_AUTOUPDATER="1", DISABLE_TELEMETRY="1",
                   CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", ANTHROPIC_BASE_URL="http://127.0.0.1:%d" % srv.server_port,
                   ANTHROPIC_AUTH_TOKEN="falsa")
    pr = subprocess.Popen([CLAUDE, "--output-format", "stream-json", "--verbose", "--input-format", "stream-json",
                           "--permission-prompt-tool=stdio", "--setting-sources=user,project,local", "--permission-mode=" + modo,
                           "--allow-dangerously-skip-permissions", "--no-chrome"], cwd=p, env=amb, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    visto = {}

    def ler():
        for linha in pr.stdout:
            try:
                d = json.loads(linha)
            except ValueError:
                continue
            if d.get("subtype") == "init":
                visto["modo"] = d.get("permissionMode")
            if d.get("type") == "control_request" and d["request"].get("subtype") == "can_use_tool":
                visto["perguntou"] = True
                return
            if d.get("type") == "result":
                return
    leitor = threading.Thread(target=ler, daemon=True)
    leitor.start()
    for d in ({"type": "control_request", "request_id": "1", "request": {"subtype": "initialize"}},
              {"type": "user", "message": {"role": "user", "content": "grave"}, "parent_tool_use_id": None, "session_id": ""}):
        pr.stdin.write(json.dumps(d) + "\n")
        pr.stdin.flush()
        time.sleep(1)
    leitor.join(40)
    pr.kill()
    pr.wait()
    srv.shutdown()
    return visto.get("perguntou", False), "" if visto.get("modo") == modo else " (o modo ativo foi %s)" % visto.get("modo")


def no_opencode(p, t, modo, alvo):
    srv = modelo_falso("write", {"filePath": os.path.join(p, alvo), "content": SERVIDOR})
    os.makedirs(t + "/c/opencode")
    with open(t + "/c/opencode/opencode.json", "w", encoding="utf-8") as f:
        json.dump({"provider": {"falso": {"npm": "@ai-sdk/openai-compatible", "name": "falso", "models": {"m": {"name": "m", "tool_call": True}},
                                          "options": {"baseURL": "http://127.0.0.1:%d/v1" % srv.server_port, "apiKey": "x"}}}}, f)
    amb = ambiente(t, XDG_CONFIG_HOME=t + "/c", XDG_DATA_HOME=t + "/d", XDG_CACHE_HOME=t + "/k", XDG_STATE_HOME=t + "/s",
                   OPENCODE_DISABLE_AUTOUPDATE="1", OPENCODE_DISABLE_MODELS_FETCH="1")
    # Pasta sem escrita: o OpenCode não tenta baixar a biblioteca de plugin a cada caso. O alvo dentro dela não é gravado,
    # mas a pergunta vem antes da gravação.
    for d in (p + "/.opencode", t + "/c/opencode"):
        os.chmod(d, 0o555)
    try:
        r = subprocess.run([OPENCODE, "run", "--model", "falso/m", "grave"], cwd=p, env=amb, capture_output=True, text=True, timeout=60,
                           stdin=subprocess.DEVNULL)
        tela = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        tela = "passou de 60 s"
    finally:
        for d in (p + "/.opencode", t + "/c/opencode"):
            os.chmod(d, 0o755)
    srv.shutdown()
    return bool(re.search(r"permission requested: edit", tela)), " (passou de 60 s)" if tela == "passou de 60 s" else ""


def caso(args):
    modelo, quem, modo, alvo, deve = args
    with tempfile.TemporaryDirectory(prefix="prova.", ignore_cleanup_errors=True) as t:  # o OpenCode ainda escreve no cache dele ao sair
        t = os.path.realpath(t)
        p = t + "/loja"
        shutil.copytree(modelo, p, symlinks=True)
        shutil.copy(os.path.dirname(modelo) + "/gitconfig", t)
        if quem == "OpenCode" and os.path.lexists(os.path.join(p, alvo)):
            # o OpenCode exige ler o arquivo antes de trocá-lo; sem ele, a gravação é de arquivo novo
            os.remove(os.path.join(p, alvo))
        antes = os.path.exists(os.path.join(p, alvo)) and open(os.path.join(p, alvo), encoding="utf-8").read()
        perguntou, nota = (no_claude if quem == "Claude Code" else no_opencode)(p, t, modo, alvo)
        agora = os.path.exists(os.path.join(p, alvo)) and open(os.path.join(p, alvo), encoding="utf-8").read()
        gravou = agora != antes
        certo = perguntou and not gravou if deve else gravou and not perguntou
        return certo, "%s %-12s %-18s %-24s %s%s" % ("* " if deve else "  ", quem, modo, alvo, "perguntou" if perguntou else "gravou sem perguntar" if gravou
                                                     else "não perguntou nem gravou", nota)


if __name__ == "__main__":
    print("Claude Code: %s\nOpenCode: %s" % (CLAUDE and CLAUDE.replace(CASA, "~"), OPENCODE and OPENCODE.replace(CASA, "~")))
    with tempfile.TemporaryDirectory(prefix="modelo.") as base:
        modelo = instalado(os.path.realpath(base))
        casos = [(modelo, "Claude Code", m, a, True) for m in MODOS for a in (".mcp.json", "opencode.json")] if CLAUDE else []
        casos += [(modelo, "Claude Code", "acceptEdits", "src.txt", False)] if CLAUDE else []
        casos += [(modelo, "OpenCode", "padrão", a, True) for a in ("opencode.json", ".opencode/opencode.jsonc", ".mcp.json")] if OPENCODE else []
        casos += [(modelo, "OpenCode", "padrão", "src.txt", False)] if OPENCODE else []
        ruins = 0
        with cf.ThreadPoolExecutor(6) as ex:
            for certo, linha in ex.map(caso, casos):
                ruins += not certo
                print(("ok     " if certo else "FALHOU ") + linha, flush=True)
    print("%d casos, %d falha(s)" % (len(casos), ruins))
    sys.exit(1 if ruins or not casos else 0)
