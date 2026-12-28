#!/usr/bin/env python3
"""Harness do juiz das peças (pecas.py): no terminal, quem cita uma peça da trava só lê.

Uso:  python3 tests/guarda-pecas.test.py   (de qualquer diretório)

Monta numa pasta temporária um projeto com a guarda instalada em `.claude/hooks/guarda`, que é o que liga o juiz, e roda os
casos de tests/guarda/casos/pecas.txt: cada B barra pelo juiz das peças, com a mensagem que ensina, e cada P passa pela
guarda instalada inteira. Os L são limite escrito e não contam. Confere também que cada peça do `deny` do settings.json do
kit está na tabela. A guarda só lê o texto: nenhum comando é executado.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True                  # rodar o teste não pode deixar __pycache__ no pacote

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACOTE = os.path.join(KIT, "pecas", "claude", "hooks", "guarda")
CASOS = os.path.join(KIT, "tests", "guarda", "casos", "pecas.txt")
sys.path.insert(0, PACOTE)
import casos as portao  # noqa: E402
import dados  # noqa: E402
import pecas  # noqa: E402
import usos  # noqa: E402

RAIZ = os.path.realpath(tempfile.mkdtemp(prefix="guarda-pecas-"))
PROGRAMAS = dados.carregar()[0]
PROJETO, OUTRA = os.path.join(RAIZ, "projeto"), os.path.join(RAIZ, "outra")
GUARDA = os.path.join(PROJETO, ".claude", "hooks", "guarda", "guarda.py")
resultados = []


def conferir(nome, condicao):
    resultados.append((nome, bool(condicao)))


def arquivos(raiz, *nomes):
    for nome in nomes:
        alvo = os.path.join(raiz, nome)
        os.makedirs(os.path.dirname(alvo), exist_ok=True)
        open(alvo, "a", encoding="utf-8").close()


def guarda(args, entrada=None):
    """A guarda instalada no projeto, como processo."""
    return subprocess.run(["python3", "-I", "-B", GUARDA, *args], input=entrada, cwd=PROJETO, capture_output=True,
                          encoding="utf-8", env=dict(os.environ, CLAUDE_PROJECT_DIR=PROJETO))


def hook(comando):
    return guarda([], json.dumps({"tool_name": "Bash", "tool_input": {"command": comando}, "cwd": PROJETO}))


def barra(comando, pasta=PROJETO):
    return pecas.do_comando(usos.visiveis(comando, pasta, PROGRAMAS), pasta, PROJETO)


def ensina(motivo):
    return bool(motivo) and "peça da trava, e quem muda é a pessoa" in motivo and "guarda.py --somar" in motivo.em_vez \
        and "edição, que pergunta" in motivo.em_vez and "só a pessoa" in motivo.em_vez


def mostrar(titulo, comandos):
    for c in comandos[:10]:
        print("  %s: %r" % (titulo, c))
    return not comandos


shutil.copytree(PACOTE, os.path.dirname(GUARDA), ignore=shutil.ignore_patterns("__pycache__"))
for raiz in (PROJETO, OUTRA):
    arquivos(raiz, ".claude/guarda.json", ".claude/settings.json", ".claude/settings.local.json",
             ".claude/hooks/safety-net.sh", ".claude/hooks/trava-escrita.py", ".opencode/plugins/safety-net.js", ".mcp.json",
             "opencode.json", "opencode.jsonc", ".claude/agents/pleno.md", "docs/a.md")
    with open(os.path.join(raiz, ".claude", "guarda.json"), "w", encoding="utf-8") as f:     # a vazia não se lê, e barraria tudo
        f.write('{"regras": []}\n')
    with open(os.path.join(raiz, ".claude", "settings.json"), "w", encoding="utf-8") as f:   # idem: a lista dos intocáveis
        f.write('{"permissions": {"deny": ["Read(**/*.log)"]}}\n')
os.environ["CLAUDE_PROJECT_DIR"] = PROJETO      # o Claude Code a entrega ao gancho, e o caso que a usa a lê daqui

LIDOS = [(s, c) for s, c, _ in portao.ler(CASOS)]
BARRAM = [c for s, c in LIDOS if s == "B"]
PASSAM = [c for s, c in LIDOS if s == "P"]
conferir("os casos são 60 que barram e 68 que passam, ou mais (%d e %d)" % (len(BARRAM), len(PASSAM)),
         len(BARRAM) >= 60 and len(PASSAM) >= 68)

# as formas comuns que os casos não trazem: o `tar` que extrai com a letra no meio, e o projeto dito pelo git de uma subpasta
COMUNS = BARRAM + [
    "tar -zxf /tmp/x.tgz -C .claude/hooks",
    "tar zxf /tmp/x.tgz -C .claude/hooks",
    'cd "$(git rev-parse --show-toplevel)/.claude" && sed -i s/a/b/ settings.json',
]
caladas = [c for c in COMUNS if not ensina(barra(c))]
pela_guarda = hook("cp /tmp/x.json .claude/guarda.json")
conferir("cada jeito comum de mudar uma peça barra e a mensagem ensina",
         mostrar("sem a mensagem", caladas) and pela_guarda.returncode == 2
         and "\nMotivo: cp pode mudar .claude/guarda.json, que é peça da trava, e quem muda é a pessoa\nEm vez disso: "
         in pela_guarda.stderr and "guarda.py --somar" in pela_guarda.stderr)

r = guarda(["--casos", CASOS, "--pasta", PROJETO])
print(r.stdout + r.stderr, end="")
conferir("ler, copiar para fora e os comandos do prumo passam", r.returncode == 0 and r.stdout == "")
explicado = guarda(["--explicar", "sed -i s/a/b/ opencode.json"])
conferir("o --explicar da guarda instalada diz o motivo das peças",
         explicado.stdout.startswith("barra: sed pode mudar opencode.json, que é peça da trava"))

conferir("a peça citada depois de um cd",
         barra("cd .claude && rm guarda.json") and barra("cd .claude/hooks/guarda && touch x.py")
         and barra('cd "$(git rev-parse --show-toplevel)" && rm -r .claude/hooks', os.path.join(PROJETO, "docs")))
conferir("a cópia noutra pasta não é peça",
         barra("rm %s/.claude/guarda.json" % OUTRA) is None and barra("rm .claude/guarda.json", OUTRA) is None
         and barra("cd %s && rm .claude/guarda.json" % PROJETO, OUTRA) is not None)
conferir("a cópia para a pasta das peças barra",
         all(barra(c) for c in ("cp /tmp/guarda.json .claude/", "cp -r /tmp/novo/hooks .claude/", "cp x .claude/hooks"))
         and barra("cp a.md .claude/a.md") is None)
conferir("os comandos do prumo passam",
         mostrar("barrou", [c for c in PASSAM if "prumo" in c or "atualizar.py" in c or "guarda.py" in c if barra(c)]))
conferir("a guarda que não está numa .claude/hooks/guarda não julga as peças",
         pecas.PROJETO is None and pecas.do_comando(usos.visiveis("rm .claude/guarda.json", PROJETO, PROGRAMAS), PROJETO) is None)

# ---- o settings.json do kit: cada peça que a edição recusa está na tabela, e os dois settings pedem o sim
with open(os.path.join(KIT, "pecas", "claude", "settings.json"), encoding="utf-8") as f:
    PERMISSOES = json.load(f)["permissions"]
NEGADAS = [r[len("Edit(**/"):-1].replace("**", "x.py").replace("*", "x") for r in PERMISSOES["deny"]
           if r.startswith("Edit(") and ("/.claude/" in r or "/.opencode/" in r)]
tabela = pecas.Pecas(PROJETO)
conferir("cada linha Edit de peça no deny cai numa peça da tabela (%d)" % len(NEGADAS),
         len(NEGADAS) >= 6 and all(tabela.cita(p, [PROJETO]) for p in NEGADAS))
SETTINGS = (".claude/settings.json", ".claude/settings.local.json")
conferir("os dois settings estão no ask e na tabela",
         all("Edit(**/%s)" % s in PERMISSOES["ask"] and tabela.cita(s, [PROJETO]) for s in SETTINGS))

shutil.rmtree(RAIZ, ignore_errors=True)
conferir("rodar o teste nao deixa __pycache__ no pacote",
         not [r for r, ds, _ in os.walk(PACOTE) if "__pycache__" in ds])
falhas = [n for n, ok in resultados if not ok]
for n, ok in resultados:
    print(("ok     " if ok else "FALHA  ") + n)
print("guarda-pecas: %d caso(s), %d falha(s)" % (len(resultados), len(falhas)))
sys.exit(1 if falhas else 0)
