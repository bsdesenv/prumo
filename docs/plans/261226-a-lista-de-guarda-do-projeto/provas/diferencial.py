"""O diferencial do que sai da trava antiga na F2 (docker, kubectl, ORM e Laravel), e do SQL, que segue nela até a F3.

Cada exemplo das 12 regras herdadas e das 6 de SQL, mais os casos de stack da tabela de hoje, em 20 formas de escrever um
comando. A trava antiga (base/) é rodada de verdade, com o comando como texto na entrada; nenhum comando é executado. A nova é
o protótipo, dentro deste processo, com as regras do kit e as herdadas. Lista o que a antiga barra por stack e a nova solta, e
o contrário. Uso: python3 -I -B diferencial.py (menos de dois minutos).
"""
import collections
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys
import tempfile
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
GUARDA = os.path.join(AQUI, "clone/pecas/claude/hooks/guarda")
ANTIGA = os.path.join(AQUI, "base/pecas/claude/hooks/safety-net.sh")
sys.path.insert(0, GUARDA)
import dados  # noqa: E402
import destrutivo  # noqa: E402

HERDADAS = {"container-prune", "container-rm-forca", "container-apaga-imagem", "container-volume-rede", "kubectl-apaga",
            "kubectl-em-massa", "orm-remove", "orm-schema", "tinker-factory", "artisan-migrate", "artisan-semeia", "artisan-zera"}
STACK = re.compile(r"docker|podman|kubectl|artisan|tinker|migrate|db:seed|->|Schema::|DB::|\bdrop\b|\btruncate\b|delete\s+from|"
                   r"alter\s+table|\brename\b", re.I)
POR_STACK = re.compile(r"docker|kubectl|DROP|TRUNCATE|DELETE|ALTER|RENAME|ORM|Schema|DB::|artisan|migrate|seed|wipe|tinker|banco|tabela|estrutura", re.I)
FORMAS = collections.OrderedDict([
    ("direto", "{c}"), ("sudo", "sudo {c}"), ("env", "A=1 {c}"), ("env-programa", "env A=1 {c}"), ("cd", "cd x && {c}"),
    ("ponto-e-vírgula", "ls; {c}"), ("ou", "false || {c}"), ("subshell", "( {c} )"), ("chaves", "{{ {c}; }}"),
    ("se", "if true; then {c}; fi"), ("para", "for i in 1 2; do {c}; done"), ("fundo", "{c} &"), ("timeout", "timeout 5 {c}"),
    ("sh -c", "sh -c {a}"), ("bash -lc", "bash -lc {a}"), ("ssh", "ssh h {a}"), ("docker exec", "docker exec app sh -c {a}"),
    ("compose exec", "docker compose exec -T app sh -c {a}"), ("substituição", "x=$({c})"), ("heredoc sh", "sh <<'EOF'\n{c}\nEOF"),
])


def aspas(c):
    return "'" + c.replace("'", "'\\''") + "'"


def comandos():
    out = collections.OrderedDict()
    for r in REGRAS:
        for c in r["barra"]:
            if r["id"] in HERDADAS or r["id"].startswith("sql-"):
                out[c] = "regra " + r["id"]
    with open(os.path.join(AQUI, "base/pecas/claude/hooks/safety-net.fixtures.txt"), encoding="utf-8") as f:
        for linha in f:
            m = re.match(r"BLOQUEIA (.*)", linha.rstrip("\n"))
            if m and STACK.search(m.group(1)) and not m.group(1).startswith("{"):
                out.setdefault(m.group(1).replace("\\n", "\n"), "tabela")
    return out


def antiga(c):
    """(barra?, motivo). A trava só lê o texto do comando."""
    entrada = json.dumps({"tool_name": "Bash", "tool_input": {"command": c}, "cwd": PASTA})
    r = subprocess.run(["bash", ANTIGA], input=entrada, capture_output=True, text=True, cwd=PASTA, env=AMBIENTE)
    m = re.search(r"Motivo: (.*)", r.stderr)
    return r.returncode == 2, m.group(1) if m else ""


REGRAS = destrutivo.carregar()
USADAS = [r for r in REGRAS if r["lista"] == "kit" or r["id"] in HERDADAS]
PROGRAMAS = dados.carregar()[0]
PASTA = tempfile.mkdtemp(prefix="dif-", dir=os.path.join(AQUI, "tmp"))
AMBIENTE = {"PATH": os.environ["PATH"], "HOME": PASTA, "GIT_CONFIG_GLOBAL": os.devnull, "LANG": "C.UTF-8"}

inicio = time.time()
casos = [(n, f, FORMAS[f].format(c=c, a=aspas(c)), origem) for n, (c, origem) in enumerate(comandos().items()) for f in FORMAS]
CACHE = os.path.join(AQUI, "diferencial-antiga.json")
sabidos = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
faltam = [x[2] for x in casos if x[2] not in sabidos]
with cf.ThreadPoolExecutor(min(16, os.cpu_count() or 4)) as ex:
    sabidos.update(zip(faltam, ex.map(antiga, faltam)))
json.dump(sabidos, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False)
velhos = [sabidos[x[2]] for x in casos]
soltos, amais, iguais = [], [], collections.Counter()
for (n, forma, c, origem), (barra, motivo) in zip(casos, velhos):
    novo = destrutivo.julga(c, PASTA, USADAS, PROGRAMAS)
    if barra and novo is None and POR_STACK.search(motivo):
        soltos.append((forma, c, motivo))
    elif not barra and novo:
        amais.append((forma, c, novo))
    iguais[(barra, novo is not None)] += 1
print("%d comandos em %d formas: %d casos, %.0f s" % (len(casos) // len(FORMAS), len(FORMAS), len(casos), time.time() - inicio))
print("antiga barra e nova barra %d; as duas passam %d; antiga barra e nova passa %d (por stack: %d); só a nova barra %d" % (
    iguais[(True, True)], iguais[(False, False)], iguais[(True, False)], len(soltos), len(amais)))
with open(os.path.join(AQUI, "diferencial.txt"), "w", encoding="utf-8") as f:
    for nome, lista in (("A ANTIGA BARRA E A NOVA SOLTA", soltos), ("SÓ A NOVA BARRA", amais)):
        f.write("# %s (%d)\n" % (nome, len(lista)))
        for forma, c, m in lista:
            f.write("[%s] %s   -> %s\n" % (forma, c.replace("\n", "\\n"), m))
for nome, lista in (("soltos", soltos), ("a mais", amais)):
    print(nome, collections.Counter(f for f, _, _ in lista).most_common(12))
