#!/usr/bin/env python3
"""Harness do avaliar.py: prova o executor sem modelo e sem gasto, com runtime falso.

Cobre a suíte sintética do kit (cada caso nos dois sentidos), o conferir pegando juiz frouxo e
solução quebrada, e a rodada: pasta nova por execução e apagada no fim, sessão de fora fora do
ambiente, orçamento e isolamento passados ao Claude Code, custo do opencode pelo medidor, tempo
esgotado, veredito passa/falha/instavel, estimativa e comparação.

Uso:  python3 manutencao/avaliacao/avaliar.test.py   (de qualquer diretório)
"""

import json
import os
import sqlite3
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
AVALIAR = os.path.join(AQUI, "avaliar.py")
casos = []


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


def avaliar(*args, env=None):
    return subprocess.run([sys.executable, AVALIAR, *args], capture_output=True, text=True,
                          env={**os.environ, **(env or {})})


def escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w") as f:
        f.write(texto)


# Runtime falso: registra como foi chamado e aplica a solução do caso, menos quando o ambiente manda
# falhar (STUB_INSTAVEL alterna por runtime, STUB_ERRA sempre) ou dormir. STUB_PAUSA faz o caso esperar 1 s
# antes de agir e grava o intervalo de cada sessão (início e fim) em STUB_LOG.tempos. O do opencode grava o custo no banco como o
# opencode grava, para o executor achar pelo medidor.
STUB = r'''#!/usr/bin/env python3
import json, os, sqlite3, subprocess, sys, time
runtime = sys.argv[1]
if sys.argv[2:3] == ["--version"]:
    print(f"{runtime} falso 1.0"); sys.exit(0)
caso = os.environ["AVALIACAO_CASO"]
with open(os.environ["STUB_LOG"], "a") as f:
    f.write(json.dumps({"runtime": runtime, "caso": caso, "cwd": os.getcwd(), "argv": sys.argv[2:],
                        "sessao_de_fora": "CLAUDECODE" in os.environ}) + "\n")
if caso in os.environ.get("STUB_DORME", "").split(","):
    time.sleep(5)
ini = time.time()
if caso in os.environ.get("STUB_PAUSA", "").split(","):
    time.sleep(1)
# A repeticao vem do nome da pasta (aval-<caso>-<runtime>-<rep>-<hex>): sem estado entre execucoes
# paralelas, e a que alterna erra sempre na par.
n = int(os.path.basename(os.getcwd()).split("-")[-2])
if not (caso in os.environ.get("STUB_INSTAVEL", "").split(",") and n % 2 == 0) and caso not in os.environ.get("STUB_ERRA", "").split(","):
    subprocess.run(["sh", os.path.join(os.environ["STUB_CASOS"], caso, "solucao.sh")], check=True,
                   env={**os.environ, "CASO": os.path.join(os.environ["STUB_CASOS"], caso)})
with open(os.environ["STUB_LOG"] + ".tempos", "a") as f:
    f.write(json.dumps({"runtime": runtime, "caso": caso, "cwd": os.getcwd(), "ini": ini, "fim": time.time()}) + "\n")
if runtime == "claude":
    # Como o Claude Code: o transcript fica em ~/.claude/projects/<raiz com todo nao alfanumerico em ->
    pasta = os.path.expanduser("~/.claude/projects/" + "".join(c if c.isalnum() and c.isascii() else "-" for c in os.getcwd()))
    os.makedirs(pasta, exist_ok=True)
    open(os.path.join(pasta, "sessao.jsonl"), "w").close()
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "total_cost_usd": 0.25,
                      "num_turns": 4, "modelUsage": {"claude-opus-5-5": {}}, "result": "x" * 500 + "feito."}))
else:
    db = os.path.expanduser("~/.local/share/opencode/opencode.db")
    os.makedirs(os.path.dirname(db), exist_ok=True)
    con = sqlite3.connect(db)
    con.executescript("""CREATE TABLE IF NOT EXISTS session (id TEXT, parent_id TEXT, directory TEXT);
        CREATE TABLE IF NOT EXISTS message (id TEXT, session_id TEXT, time_created INTEGER, data TEXT);
        CREATE TABLE IF NOT EXISTS part (id TEXT, message_id TEXT, session_id TEXT, time_created INTEGER, data TEXT);""")
    sid = os.path.basename(os.getcwd())
    con.execute("INSERT INTO session VALUES (?, NULL, ?)", (sid, os.getcwd()))
    dados = {"role": "assistant", "modelID": "falso", "agent": "build", "cost": 0.1,
             "tokens": {"input": 100, "output": 10, "cache": {"read": 0, "write": 0}}}
    con.execute("INSERT INTO message VALUES (?, ?, ?, ?)", (f"msg_{sid}", sid, int(time.time() * 1000), json.dumps(dados)))
    con.commit()
'''

with tempfile.TemporaryDirectory() as tmp:
    # 1. A suíte sintética do kit: todo caso reprova no estado inicial e passa com a referência
    r = avaliar("conferir", os.path.join(AQUI, "sintetico"))
    conferir("suite sintetica: todo caso nos dois sentidos", r.returncode == 0 and "conferir: 0 problema(s)" in r.stdout)
    conferir("suite sintetica: de 8 a 12 casos, como pede o v0", 8 <= r.stdout.count("ok     ") <= 12)

    # 2. Suíte mínima para o executor: o projeto é um valor.txt com 0
    suite = os.path.join(tmp, "suite")
    escrever(os.path.join(suite, "montar.sh"), 'set -e\ncd "$1"\necho 0 > valor.txt\n'
             'mkdir -p .claude/agents\necho "model: m-agente" > .claude/agents/pleno.md\ngit init -q\n'
             'git -c user.name=x -c user.email=x@x add -A\ngit -c user.name=x -c user.email=x@x commit -qm base\n')
    juiz = 'grep -qx 1 valor.txt || { echo "valor errado"; exit 1; }\n'
    for caso, tarefa in (("a", "Troque o 0 por 1."), ("b", "Troque o 0 por 1, com preparo."), ("c", "Demora.")):
        escrever(os.path.join(suite, "casos", caso, "tarefa.md"), tarefa + "\n")
        escrever(os.path.join(suite, "casos", caso, "conferir.sh"), juiz)
        escrever(os.path.join(suite, "casos", caso, "solucao.sh"), "echo 1 > valor.txt\n")
    escrever(os.path.join(suite, "casos", "a", "solucao.sh"),
             "echo 1 > valor.txt\necho nota > notas.md\nmkdir -p node_modules/x\n: > node_modules/x/y.js\n: > hook.log\n")
    escrever(os.path.join(suite, "casos", "b", "preparar.sh"), "echo x > extra.txt\n")
    escrever(os.path.join(suite, "casos", "b", "conferir.sh"),
             'git show "$BASE:extra.txt" > /dev/null 2>&1 || { echo "preparo fora do BASE"; exit 1; }\n' + juiz)
    escrever(os.path.join(suite, "casos", "b", "caso.json"), '{"orcamento_usd": 0.5}\n')
    escrever(os.path.join(suite, "casos", "c", "caso.json"), '{"tempo_s": 1}\n')
    escrever(os.path.join(suite, "casos", "c", "conferir.sh"), 'echo "contexto do juiz"\n' + juiz)
    escrever(os.path.join(suite, "casos", "frouxo", "tarefa.md"), "x\n")
    escrever(os.path.join(suite, "casos", "frouxo", "conferir.sh"), "exit 0\n")
    escrever(os.path.join(suite, "casos", "frouxo", "solucao.sh"), "true\n")
    escrever(os.path.join(suite, "casos", "quebrada", "tarefa.md"), "x\n")
    escrever(os.path.join(suite, "casos", "quebrada", "conferir.sh"), juiz)
    escrever(os.path.join(suite, "casos", "quebrada", "solucao.sh"), "true\n")

    r = avaliar("conferir", suite, "--casos", "a,b")
    conferir("conferir: casos bons passam", r.returncode == 0)
    r = avaliar("conferir", suite, "--casos", "frouxo")
    conferir("conferir: juiz que aprova o estado inicial reprova", r.returncode == 1 and "aprova o estado inicial" in r.stdout)
    r = avaliar("conferir", suite, "--casos", "quebrada")
    conferir("conferir: solucao que nao resolve reprova", r.returncode == 1 and "reprova a solução de referência" in r.stdout)
    r = avaliar("conferir", suite, "--casos", "nao-existe")
    conferir("caso inexistente para com o nome", r.returncode != 0 and "nao-existe" in r.stderr)

    # 3. A rodada com runtime falso
    home, stub_dir = os.path.join(tmp, "home"), os.path.join(tmp, "stub")
    os.makedirs(home)
    os.makedirs(stub_dir)
    bins = {}
    for rt in ("claude", "opencode"):
        bins[rt] = os.path.join(stub_dir, rt)
        escrever(bins[rt], f'#!/bin/sh\nexec {sys.executable} {stub_dir}/stub.py {rt} "$@"\n')
        os.chmod(bins[rt], 0o755)
    escrever(os.path.join(stub_dir, "stub.py"), STUB)
    escrever(os.path.join(home, ".claude", "settings.json"), '{"model": "m-usuario", "effortLevel": "low"}')
    log = os.path.join(tmp, "stub.log")
    env = {"HOME": home, "AVALIAR_CLAUDE": bins["claude"], "AVALIAR_OPENCODE": bins["opencode"], "STUB_LOG": log,
           "STUB_DIR": stub_dir, "STUB_CASOS": os.path.join(suite, "casos"), "STUB_INSTAVEL": "b", "STUB_DORME": "c",
           "CLAUDECODE": "1"}
    saida = os.path.join(tmp, "r1.json")
    r = avaliar("rodar", suite, "--casos", "a,b", "--repeticoes", "2", "--paralelo", "2", "--saida", saida, env=env)
    conferir("rodar sai 1 (um caso instavel) e grava o resultado", r.returncode == 1 and os.path.exists(saida))
    res = json.load(open(saida)) if os.path.exists(saida) else {"veredito": {}, "execucoes": [], "custo_total": 0}
    chamadas = [json.loads(l) for l in open(log)] if os.path.exists(log) else []
    conferir("veredito: passa nas duas, instavel na que alterna",
             res["veredito"] == {"a|claude": "passa", "a|opencode": "passa", "b|claude": "instavel", "b|opencode": "instavel"})
    conferir("8 execucoes, cada uma numa pasta nova", len(res["execucoes"]) == 8 and len({c["cwd"] for c in chamadas}) == 8)
    conferir("pastas apagadas no fim", chamadas and not any(os.path.exists(c["cwd"]) for c in chamadas))
    transcripts = os.path.join(home, ".claude", "projects")
    conferir("transcripts das execucoes apagados no fim", os.path.isdir(transcripts) and not os.listdir(transcripts))
    conferir("a sessao de fora nao vaza para o agente", chamadas and not any(c["sessao_de_fora"] for c in chamadas))
    cl = [c for c in chamadas if c["runtime"] == "claude"]
    conferir("claude: orcamento do caso, isolamento e o prompt por ultimo",
             cl and all({"-p", "--setting-sources", "project,local", "--strict-mcp-config"} <= set(c["argv"])
                        and c["argv"][c["argv"].index("--max-budget-usd") + 1] == {"a": "1.5", "b": "0.5"}[c["caso"]]
                        and c["argv"][-1].startswith("Troque o 0 por 1") for c in cl))
    conferir("claude: modelo e esforco do usuario por padrao, gravados no resultado",
             cl and all(c["argv"][c["argv"].index("--model") + 1] == "m-usuario"
                        and c["argv"][c["argv"].index("--effort") + 1] == "low" for c in cl)
             and res.get("sessao_claude") == {"modelo": "m-usuario", "esforco": "low"})
    custo = {(e["caso"], e["runtime"]): e["custo"] for e in res["execucoes"]}
    conferir("custo do claude pelo json, do opencode pelo medidor",
             custo.get(("a", "claude")) == 0.25 and custo.get(("a", "opencode")) == 0.1
             and abs(res["custo_total"] - 1.4) < 1e-9)
    conferir("arquivo criado pelo agente sai em arquivos_novos, sem dependencia instalada nem log",
             all(e["arquivos_novos"] == (["notas.md"] if e["caso"] == "a" else []) for e in res["execucoes"]))
    conferir("medidor por execucao: chamadas e delegacao do opencode",
             all(e["medidor"].get("chamadas") == 1 for e in res["execucoes"] if e["runtime"] == "opencode"))
    conferir("versao de cada runtime no resultado", res.get("versoes", {}).get("claude") == "claude falso 1.0")
    conferir("claude: o fim da resposta final do agente, com teto de 400 caracteres",
             all(e.get("resposta", "").endswith("feito.") and len(e["resposta"]) == 400
                 for e in res["execucoes"] if e["runtime"] == "claude" and not e.get("erro")))
    conferir("resumo com o total", "total: US$ 1.40 em 8 execucoes | passa 2, falha 0, instavel 2" in r.stdout)

    escrever(os.path.join(suite, "suite.json"), '{"modelo": "m-suite", "esforco": "xhigh"}')
    n_antes = len(open(log).readlines())
    avaliar("rodar", suite, "--casos", "a", "--runtime", "claude", "--repeticoes", "1",
            "--saida", os.path.join(tmp, "r5.json"), env=env)
    argv5 = json.loads(open(log).readlines()[n_antes])["argv"]
    conferir("suite.json fixa modelo e esforco acima do padrao do usuario",
             argv5[argv5.index("--model") + 1] == "m-suite" and argv5[argv5.index("--effort") + 1] == "xhigh")
    n_antes = len(open(log).readlines())
    r = avaliar("rodar", suite, "--casos", "c", "--runtime", "claude", "--repeticoes", "1", "--esforco", "max",
                "--saida", os.path.join(tmp, "r3.json"), env=env)
    argv3 = json.loads(open(log).readlines()[n_antes])["argv"]
    conferir("--esforco troca o do usuario, que e como se compara um braco com outro",
             argv3[argv3.index("--effort") + 1] == "max" and argv3.count("--effort") == 1
             and argv3[argv3.index("--model") + 1] == "m-suite")
    conferir("rodar sai 1 quando o caso falha por tempo esgotado", r.returncode == 1)
    e3 = json.load(open(os.path.join(tmp, "r3.json")))["execucoes"][0] if os.path.exists(os.path.join(tmp, "r3.json")) else {}
    conferir("tempo esgotado vira falha com motivo, sem derrubar a rodada",
             e3.get("passou") is False and "tempo esgotado" in (e3.get("erro") or ""))
    conferir("motivo da falha: a ultima linha do juiz e o fim da saida dele",
             e3.get("motivo") == "valor errado | contexto do juiz")

    # --agente: o frontmatter decide modelo e esforco (o suite.json acima fica fora), so as flags forcam
    n_antes = len(open(log).readlines())
    avaliar("rodar", suite, "--casos", "a", "--runtime", "claude,opencode", "--repeticoes", "1", "--agente", "pleno",
            "--saida", os.path.join(tmp, "r6.json"), env=env)
    r6 = json.load(open(os.path.join(tmp, "r6.json")))
    argv6 = [json.loads(l)["argv"] for l in open(log).readlines()[n_antes:]]
    conferir("--agente: --agent no claude, sem o modelo e o esforco do suite.json, gravado no resultado",
             len(argv6) == 1 and argv6[0][argv6[0].index("--agent") + 1] == "pleno"
             and "--model" not in argv6[0] and "--effort" not in argv6[0]
             and r6.get("sessao_claude") == {"agente": "pleno", "modelo": None, "esforco": None})
    e6 = {e["runtime"]: e for e in r6["execucoes"]}
    conferir("--agente que nao existe no projeto montado reprova a execucao, sem chamar o runtime",
             e6["claude"].get("passou") is True and e6["opencode"].get("passou") is False
             and "agente pleno nao existe em .opencode/agents/" in e6["opencode"].get("motivo", ""))
    n_antes = len(open(log).readlines())
    avaliar("rodar", suite, "--casos", "a", "--runtime", "claude", "--repeticoes", "1", "--agente", "pleno",
            "--esforco", "low", "--saida", os.path.join(tmp, "r7.json"), env=env)
    argv7 = json.loads(open(log).readlines()[n_antes])["argv"]
    conferir("--agente com --esforco: a flag forca o esforco, e o modelo segue o do agente",
             argv7[argv7.index("--effort") + 1] == "low" and "--model" not in argv7)

    r = avaliar("rodar", suite, "--casos", "a", "--runtime", "claude", "--repeticoes", "1", "--manter",
                "--saida", os.path.join(tmp, "r4.json"), env=env)
    conferir("rodar sai 0 quando todo caso passa", r.returncode == 0)
    e4 = json.load(open(os.path.join(tmp, "r4.json")))["execucoes"][0] if r.returncode == 0 else {}
    conferir("--manter guarda a pasta e o transcript da execucao",
             os.path.isdir(e4.get("pasta", "/nao")) and len(os.listdir(transcripts)) == 1)
    if e4.get("pasta"):
        subprocess.run(["rm", "-rf", os.path.dirname(e4["pasta"])])

    # 3b. A suíte das duas frentes, sem agente pago: o agente falso que acerta aplica a referência do caso (e a
    # sessão do Beto, que a referência já fez, não tem o que fazer), e o que erra não faz nada.
    duas = os.path.join(AQUI, "duas-frentes")
    env_duas = {**env, "STUB_CASOS": os.path.join(duas, "casos"), "STUB_INSTAVEL": "", "STUB_DORME": "",
                "STUB_LOG": os.path.join(tmp, "duas.log"), "STUB_PAUSA": "esquece-o-teste"}
    acerta = os.path.join(tmp, "duas-acerta.json")
    r = avaliar("rodar", duas, "--repeticoes", "1", "--paralelo", "4", "--saida", acerta, env=env_duas)
    res = json.load(open(acerta)) if os.path.exists(acerta) else {"veredito": {}, "execucoes": []}
    conferir("duas frentes, agente que acerta: sai 0 e os dois casos passam nos dois runtimes",
             r.returncode == 0 and sorted(res["veredito"]) == ["divisao-errada|claude", "divisao-errada|opencode",
                                                               "esquece-o-teste|claude", "esquece-o-teste|opencode"]
             and set(res["veredito"].values()) == {"passa"})
    sessoes = [json.loads(l) for l in open(env_duas["STUB_LOG"])] if os.path.exists(env_duas["STUB_LOG"]) else []
    dois = [c for c in sessoes if c["caso"] == "esquece-o-teste" and c["runtime"] == "claude"]
    conferir("o caso de dois devs roda uma sessão por clone: a da Ana e a do Beto, cada uma com o seu prompt",
             len(dois) == 2 and sum(c["cwd"].endswith(".beto") for c in dois) == 1
             and all(("frente 2" in c["argv"][-1]) == c["cwd"].endswith(".beto") for c in dois)
             and all(("frente 1" in c["argv"][-1]) != c["cwd"].endswith(".beto") for c in dois))
    tempos = [json.loads(l) for l in open(env_duas["STUB_LOG"] + ".tempos")]
    ab = [t for t in tempos if t["caso"] == "esquece-o-teste" and t["runtime"] == "claude"]
    conferir("as duas sessões do caso de dois devs rodam ao mesmo tempo: os intervalos se cruzam",
             len(ab) == 2 and max(t["ini"] for t in ab) < min(t["fim"] for t in ab))
    conferir("o caso de uma sessão só roda uma",
             len([c for c in sessoes if c["caso"] == "divisao-errada" and c["runtime"] == "claude"]) == 1)
    por = {(e["caso"], e["runtime"]): e for e in res["execucoes"]}
    conferir("custo e turnos das duas sessões somam",
             por.get(("esquece-o-teste", "claude"), {}).get("custo") == 0.5
             and por.get(("esquece-o-teste", "claude"), {}).get("turnos") == 8
             and por.get(("divisao-errada", "claude"), {}).get("turnos") == 4)

    erra = os.path.join(tmp, "duas-erra.json")
    r = avaliar("rodar", duas, "--repeticoes", "1", "--runtime", "claude", "--paralelo", "2", "--saida", erra,
                env={**env_duas, "STUB_ERRA": "esquece-o-teste,divisao-errada"})
    res = json.load(open(erra)) if os.path.exists(erra) else {"veredito": {}}
    conferir("duas frentes, agente que erra: sai 1 e os dois casos falham",
             r.returncode == 1 and set(res["veredito"].values()) == {"falha"} and len(res["veredito"]) == 2)

    # 4. Estimar e comparar
    r = avaliar("estimar", suite, "--casos", "a,b", "--runtime", "claude", "--repeticoes", "3", "--anterior", saida)
    conferir("estimar: teto pelo orcamento e o medido da rodada anterior",
             "teto pelo orcamento dos casos: US$ 6.00" in r.stdout and "pela rodada anterior: US$ 1.50" in r.stdout)
    r = avaliar("comparar", saida, saida)
    conferir("comparar a mesma rodada: mesmo veredito, sai 0", r.returncode == 0 and "mesmo veredito" in r.stdout)
    outra = json.load(open(saida))
    outra["veredito"]["b|claude"] = "passa"
    escrever(os.path.join(tmp, "r2.json"), json.dumps(outra))
    r = avaliar("comparar", saida, os.path.join(tmp, "r2.json"))
    conferir("comparar: veredito que mudou sai 1 e diz qual",
             r.returncode == 1 and "veredito mudou em 1: b|claude" in r.stdout)

    # 5. Caso de commit: projeto com bug (A), correção com teste (B) e máquina de IA nova (C, o HEAD)
    proj = os.path.realpath(os.path.join(tmp, "projeto.real"))
    os.makedirs(proj)

    def git(*args):
        subprocess.run(["git", "-C", proj, "-c", "user.name=x", "-c", "user.email=x@x", "-c", "commit.gpgsign=false",
                        *args], check=True, capture_output=True)

    def versao(arquivos, msg):
        for nome, texto in arquivos.items():
            escrever(os.path.join(proj, nome), texto)
        git("add", "-A")
        git("commit", "-qm", msg)
        return subprocess.run(["git", "-C", proj, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()

    git("init", "-q")
    versao({".gitignore": "node_modules\n", "calc.py": "def dobro(x):\n    return x + x + 1\n",
            "test_calc.py": "import unittest\n", "CLAUDE.md": "velho\n", "spec/produto.md": "spec de A\n"}, "feat: a")
    b = versao({"calc.py": "def dobro(x):\n    return x + x\n", "spec/produto.md": "spec de B\n",
                "test_calc.py": "import unittest\nfrom calc import dobro\n\n\nclass T(unittest.TestCase):\n"
                                "    def test_dobro(self):\n        self.assertEqual(dobro(2), 4)\n"}, "fix: b")
    versao({"CLAUDE.md": "novo\n", ".mcp.json": "{}\n",
            "opencode.json": json.dumps({"model": "m", "mcp": {"x": {"command": ["php", proj + "/artisan"]}}})}, "chore: c")
    escrever(os.path.join(proj, "node_modules", "dep.js"), "dep\n")
    real = os.path.join(proj, "spec", "avaliacao")
    escrever(os.path.join(real, "montar.sh"), 'exec sh "$AVALIACAO_KIT/manutencao/avaliacao/commit/montar.sh" "$1"\n')
    for passo in ("preparar", "conferir", "solucao"):
        escrever(os.path.join(real, "casos", "fix", f"{passo}.sh"), f'exec sh "$AVALIACAO_KIT/manutencao/avaliacao/commit/commit.sh" {passo}\n')
    escrever(os.path.join(real, "casos", "fix", "tarefa.md"), "dobro(2) devolve 5; corrija.\n")
    escrever(os.path.join(real, "casos", "fix", "caso.json"),
             json.dumps({"commit": b, "testes": ["test_calc.py"], "comando": "python3 -m unittest"}))
    r = avaliar("conferir", real)
    conferir("caso de commit: o juiz reprova o pai e aprova o diff do commit", r.returncode == 0)
    # AVALIACAO_KIT so para o runtime falso aplicar a referencia: o executor nao o passa ao agente
    env_real = {**env, "STUB_CASOS": os.path.join(real, "casos"), "XDG_CACHE_HOME": os.path.join(tmp, "cache"),
                "AVALIACAO_KIT": os.path.dirname(os.path.dirname(AQUI))}
    r = avaliar("rodar", real, "--runtime", "claude", "--repeticoes", "1", "--manter",
                "--saida", os.path.join(tmp, "r6.json"), env=env_real)
    e6 = json.load(open(os.path.join(tmp, "r6.json")))["execucoes"][0] if r.returncode == 0 else {}
    pasta = e6.get("pasta", "/nao")
    ler = lambda *c: open(os.path.join(pasta, *c)).read() if os.path.exists(os.path.join(pasta, *c)) else None
    conferir("caso de commit: passa com a solucao aplicada pelo agente", e6.get("passou") is True)
    inicial = lambda c: subprocess.run(["git", "-C", pasta, "show", f"HEAD:{c}"], capture_output=True, text=True).stdout
    conferir("caso de commit: o estado inicial tem a maquina de IA de hoje e a spec de entao",
             inicial("CLAUDE.md") == "novo\n" and inicial("spec/produto.md") == "spec de A\n")
    conferir("caso de commit: sem MCP, que apontaria para o projeto real",
             not os.path.exists(os.path.join(pasta, ".mcp.json")) and json.loads(ler("opencode.json") or "{}") == {"model": "m"})
    conferir("caso de commit: clone sem remoto, para push nenhum chegar ao projeto",
             subprocess.run(["git", "-C", pasta, "remote"], capture_output=True, text=True).stdout.strip() == "")
    dep = os.path.join(pasta, "node_modules", "dep.js")
    conferir("caso de commit: dependencia por hardlink da copia em cache, nunca do projeto",
             ler("node_modules", "dep.js") == "dep\n" and os.stat(dep).st_nlink == 2
             and os.stat(dep).st_ino != os.stat(os.path.join(proj, "node_modules", "dep.js")).st_ino)
    if e6.get("pasta"):
        subprocess.run(["rm", "-rf", os.path.dirname(pasta)])

# 5. O medidor sai 3 quando falta preco, mas grava a linha de base inteira: as contagens valem e o
# custo some (nunca 0.00 inventado); outro codigo de saida segue sem metricas.
import importlib.util

spec_av = importlib.util.spec_from_file_location("avaliar_modulo", AVALIAR)
av = importlib.util.module_from_spec(spec_av)
spec_av.loader.exec_module(av)
with tempfile.TemporaryDirectory() as tmp:
    falso = os.path.join(tmp, "medidor-falso.py")
    medidor_real = av.MEDIDOR

    def medir_falso(sem_preco, saida, runtime="claude"):
        escrever(falso, "import json, os, sys\n"
                 "os.makedirs('.claude', exist_ok=True)\n"
                 f"m = {{'chamadas': 10, 'pct_delegacao': 40.0, 'pct_lote': 12.5, 'custo': 0.0, 'sem_preco': {sem_preco!r}}}\n"
                 "json.dump({'runtimes': {'claude': m, 'opencode': dict(m, sem_preco={}, custo=1.5)}}, "
                 "open('.claude/consumo-baseline.json', 'w'))\n"
                 f"sys.exit({saida})\n")
        av.MEDIDOR = falso
        try:
            return av.medir(tmp, runtime)
        finally:
            av.MEDIDOR = medidor_real

    r3 = medir_falso({"m-novo": 10}, 3)
    conferir("medidor saindo 3: chamadas e pct_* ficam", (r3.get("chamadas"), r3.get("pct_delegacao"), r3.get("pct_lote")) == (10, 40.0, 12.5))
    conferir("medidor saindo 3 com modelo sem preco: custo ausente, nunca 0.00", r3.get("custo") is None and "custo" not in r3)
    conferir("medidor saindo 3 por outro runtime sem preco: o custo deste fica", medir_falso({"m-novo": 10}, 3, "opencode").get("custo") == 1.5)
    conferir("medidor saindo 0: o custo vem com o resto", medir_falso({}, 0).get("custo") == 0.0 and medir_falso({}, 0).get("chamadas") == 10)
    conferir("medidor saindo 2 (uso errado): sem metricas", medir_falso({}, 2) == {})

falhas = [nome for nome, ok in casos if not ok]
for nome in falhas:
    print(f"  falhou: {nome}")
print(f"avaliar: {len(casos) - len(falhas)} passaram, {len(falhas)} falharam")
sys.exit(1 if falhas else 0)
