#!/usr/bin/env python3
"""A sessão espera o limite de uso e retoma sozinha? Prova com um modelo falso local, sem gastar cota.

Uso: python3 espera.py [settings.json]   (sem argumento, lê o pecas/claude/settings.json do kit)
Abre o Claude Code como a extensão do VS Code o abre, num projeto temporário que leva só as chaves CLAUDE_CODE_RETRY_WATCHDOG*
do settings lido. O servidor responde 429 com a hora em que o limite libera. Sai 0 se os seis casos dão o esperado, 1 se não
(ou se faltam chaves), e 2 sem o Claude Code na máquina. Leva cerca de 30 s. O binário sai de CLAUDE_BIN, da extensão ou do PATH."""
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KIT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 4))
CORTE = 28  # segundos até dizer "esperando"
MODELO = "claude-sonnet-5-6"


def binario():
    achados = glob.glob(os.path.expanduser("~/.vscode*/extensions/anthropic.claude-code-*/resources/native-binary/claude"))
    return os.environ.get("CLAUDE_BIN") or (max(achados, key=os.path.getmtime) if achados else shutil.which("claude"))


def servidor(libera_em):
    """O modelo falso: 429 do limite de 5 horas até a hora de liberar, e depois a resposta RETOMEI."""
    fim = time.time() + libera_em

    class Falso(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def enviar(self, codigo, tipo, corpo, extra=()):
            self.send_response(codigo)
            for k, v in (("content-type", tipo), ("content-length", str(len(corpo))), *extra):
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(corpo)

        def do_GET(self):
            self.enviar(404, "application/json", b"{}")
        do_HEAD = do_GET

        def do_POST(self):
            pedido = self.rfile.read(int(self.headers.get("content-length") or 0)).replace(b" ", b"")
            if "messages" not in self.path or "count_tokens" in self.path:
                return self.enviar(200, "application/json", b'{"input_tokens":1}')
            if time.time() < fim:
                u, hora = "anthropic-ratelimit-unified-", str(int(fim) + 1)
                erro = {"type": "error", "error": {"type": "rate_limit_error", "message": "limite de uso"}}
                return self.enviar(429, "application/json", json.dumps(erro).encode(), (
                    (u + "status", "rejected"), (u + "reset", hora), (u + "representative-claim", "five_hour"),
                    (u + "5h-status", "rejected"), (u + "5h-reset", hora), (u + "5h-utilization", "1.0"),
                    ("retry-after", str(int(fim - time.time()) + 1))))
            m = {"id": "msg_1", "type": "message", "role": "assistant", "model": MODELO, "content": [], "stop_reason": None,
                 "stop_sequence": None, "usage": {"input_tokens": 5, "output_tokens": 1}}
            texto = {"type": "text", "text": "RETOMEI"}
            if b'"stream":true' not in pedido:
                return self.enviar(200, "application/json", json.dumps({**m, "content": [texto], "stop_reason": "end_turn"}).encode())
            partes = (("message_start", {"message": m}),
                      ("content_block_start", {"index": 0, "content_block": {"type": "text", "text": ""}}),
                      ("content_block_delta", {"index": 0, "delta": {"type": "text_delta", "text": "RETOMEI"}}),
                      ("content_block_stop", {"index": 0}),
                      ("message_delta", {"delta": {"stop_reason": "end_turn", "stop_sequence": None}, "usage": {"output_tokens": 3}}),
                      ("message_stop", {}))
            self.enviar(200, "text/event-stream", "".join(
                f"event: {t}\ndata: {json.dumps({'type': t, **d})}\n\n" for t, d in partes).encode())

    s = ThreadingHTTPServer(("127.0.0.1", 0), Falso)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def rodar(claude, chaves, libera_em, interromper=False):
    """retomou, esperando ou parou: o que a sessão faz com estas chaves no settings do projeto. Com interromper, o pedido de
    parar, o mesmo do botão da extensão, vai assim que a espera começa."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        proj, casa = d + "/proj", d + "/casa"
        os.makedirs(proj + "/.claude")
        os.makedirs(casa)
        with open(proj + "/.claude/settings.json", "w", encoding="utf-8") as f:
            json.dump({"env": chaves}, f)
        s = servidor(libera_em)
        amb = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC", "GIT_", "XDG_", "AI_AGENT"))}
        amb.update(HOME=casa, CLAUDE_CONFIG_DIR=casa + "/.claude", GIT_CONFIG_GLOBAL=os.devnull, ANTHROPIC_AUTH_TOKEN="falsa",
                   ANTHROPIC_BASE_URL=f"http://127.0.0.1:{s.server_port}", CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1",
                   CLAUDE_CODE_ENTRYPOINT="claude-vscode")
        p = subprocess.Popen([claude, "--output-format", "stream-json", "--input-format", "stream-json", "--verbose",
                              "--permission-prompt-tool", "stdio", "--setting-sources", "user,project,local", "--model", MODELO],
                             cwd=proj, env=amb, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        corte = threading.Timer(CORTE, p.kill)
        corte.start()
        p.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": "oi"}]},
                                  "parent_tool_use_id": None, "session_id": ""}) + "\n")
        p.stdin.flush()
        fim, avisou = None, False
        for linha in p.stdout:
            try:
                o = json.loads(linha)
            except ValueError:
                continue
            if o.get("subtype") == "api_retry" and not avisou:
                avisou = True
                if interromper:
                    p.stdin.write('{"type":"control_request","request_id":"1","request":{"subtype":"interrupt"}}\n')
                    p.stdin.flush()
            if o.get("type") == "result":
                fim = "retomou" if "RETOMEI" in str(o.get("result")) else "parou"
                break
        corte.cancel()
        p.kill()
        p.wait()
        s.shutdown()
        return fim or ("esperando" if avisou else "sem resposta")


def main(argv):
    claude = binario()
    if not claude:
        print("sem o Claude Code nesta máquina: nada foi provado")
        return 2
    with open(argv[0] if argv else os.path.join(KIT, "pecas", "claude", "settings.json"), encoding="utf-8") as f:
        kit = {k: v for k, v in (json.load(f).get("env") or {}).items() if k.startswith("CLAUDE_CODE_RETRY_WATCHDOG")}
    if len(kit) != 3:
        print(f"FALHA o settings traz {len(kit)} das três chaves da espera: sem elas, nenhum caso prova nada")
        return 1
    horas, dias = 2 * 3600, 3 * 86400
    casos = (("sem as chaves, libera em 2 horas", {}, horas, "parou"),
             ("com as chaves, libera em 12 s", kit, 12, "retomou"),
             ("com as chaves, libera em 2 horas", kit, horas, "esperando"),
             ("com as chaves, libera em 3 dias", kit, dias, "parou"),
             ("desligada com 0, libera em 2 horas", {**kit, "CLAUDE_CODE_RETRY_WATCHDOG": "0"}, horas, "parou"),
             ("com as chaves, e a pessoa manda parar", kit, horas, "parou", True))
    with ThreadPoolExecutor(len(casos)) as ex:
        feitos = list(ex.map(lambda c: rodar(claude, c[1], c[2], len(c) > 4), casos))
    for (nome, _, _, esperado, *_), veio in zip(casos, feitos):
        print(f"{'ok  ' if veio == esperado else 'FALHA'} {nome}: {veio}" + ("" if veio == esperado else f", e o esperado é {esperado}"))
    return int(any(veio != c[3] for c, veio in zip(casos, feitos)))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
