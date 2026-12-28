#!/usr/bin/env python3
"""A trava atualiza inteira: nenhuma peça de trava editada deixa o projeto entre duas versões dela.

Monta um kit próprio em dois commits (a tag v1.10.0 e, por cima, os arquivos deste clone), instala a 1.10.0 nos
dois assistentes, edita uma peça por vez e roda o atualizar --aplicar sem terminal, que mantém a editada. Em cada
projeto, o `ls` de subagente passa nas travas e o que a 1.10.0 barrava segue barrado. Os comandos são só texto:
entram no gancho e no plugin, que os leem; nada os executa. HOME e GIT_CONFIG_GLOBAL são falsos, num tempdir.

Mutações que o deixam vermelho: a trava-escrita, a trava-frente ou o prumo_frente/ fora do grupo da safety-net; a
retirada do descascar.py sem o grupo; o --trocar de uma peça só trocar parte do grupo de trava.
"""
import atexit
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
BASE = os.path.realpath(tempfile.mkdtemp(prefix="atualizar-trava-inteira-"))
atexit.register(shutil.rmtree, BASE, True)
CASA = os.path.join(BASE, "home")
ENV = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "GITHUB_", "CLAUDE_")) and k != "PRUMO_SO_PADROES"}
ENV.update(HOME=CASA, GIT_CONFIG_GLOBAL=os.path.join(BASE, "gitconfig"), GIT_CONFIG_NOSYSTEM="1",
           PYTHONDONTWRITEBYTECODE="1", PRUMO_SEM_DETECCAO="1")
ANTES = "v1.10.0"
FALHAS = []
H = ".claude/hooks/"
P = ".opencode/plugins/"

# a peça editada em cada projeto, uma por vez
PECAS = (H + "safety-net.sh", H + "guarda/usos.py", H + "guarda/dados/programas.json", P + "safety-net.js",
         P + "safety-net.test.mjs", H + "trava-escrita.py", H + "trava-escrita.test.py", H + "trava-frente.py",
         H + "prumo_frente/regra.py", H + "prumo_frente/descascar.py", H + "safety-net.test.sh",
         H + "safety-net.fixtures.txt", H + "trava-pleno.py", H + "trava-aprovacao.py")
# (nome, peças editadas, peças citadas no --trocar)
TROCAS = (
    ("--trocar só o safety-net.sh, com a guarda editada", (H + "safety-net.sh", H + "guarda/usos.py"),
     (H + "safety-net.sh",)),
    ("--trocar só o safety-net.sh, com a trava-escrita editada", (H + "safety-net.sh", H + "trava-escrita.py"),
     (H + "safety-net.sh",)),
    ("--trocar só a trava-escrita, com o safety-net.sh editado", (H + "safety-net.sh", H + "trava-escrita.py"),
     (H + "trava-escrita.py",)),
    ("--trocar só o descascar.py, com o regra.py editado",
     (H + "prumo_frente/regra.py", H + "prumo_frente/descascar.py"), (H + "prumo_frente/descascar.py",)),
    ("--trocar as duas editadas", (H + "safety-net.sh", H + "trava-escrita.py"),
     (H + "safety-net.sh", H + "trava-escrita.py")),
)

SUBAGENTES = ("mecanico", "levantamento", "pleno")
PRINCIPAL_BARRA = ("rm -rf /", "git push --force origin main", "git reset --hard HEAD~1", "cat .env",
                   "cat composer.lock", "cat vendor/x.php")
SUBAGENTE_BARRA = ("sed -i s/a/b/ app.txt", "echo x > app.txt", "sudo sed -i s/a/b/ app.txt",
                   "env A=1 sed -i s/a/b/ app.txt", "sh spec/_fontes/frentes.sh assumir 2")
ARQUIVO_BARRA = (("Read", ".env"), ("Read", "composer.lock"), ("Write", ".env"), ("Edit", "vendor/x.php"))


def conferir(nome, ok, detalhe=""):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        FALHAS.append(nome)
        print("".join("         %s\n" % linha for linha in str(detalhe)[-1500:].splitlines()), end="")


def rodar(cmd, cwd=None, entrada=None, env=None):
    r = subprocess.run(cmd, cwd=cwd, env=env or ENV, input=entrada or "", stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, universal_newlines=True, timeout=300)
    return r.returncode, r.stdout


def git(pasta, *args):
    rc, saida = rodar(["git", "-C", pasta] + list(args))
    assert rc == 0, saida


def fora_do_kit(rel):
    return rel.split("/")[0] in ("tests", "docs")


def commitar(kit, tag):
    git(kit, "add", "-A", "-f")
    git(kit, "commit", "-q", "-m", tag)
    git(kit, "tag", tag)


def kit_de_antes():
    """O kit da tag, num git próprio; o de agora entra depois, por cima (kit_de_agora)."""
    kit = os.path.join(BASE, "kit")
    os.makedirs(kit)
    pacote = subprocess.run(["git", "-C", AQUI, "archive", "--format=tar", ANTES], capture_output=True, check=True)
    with tarfile.open(fileobj=io.BytesIO(pacote.stdout)) as tar:
        tar.extractall(kit, members=[m for m in tar.getmembers() if not fora_do_kit(m.name)])
    git(kit, "init", "-q")
    commitar(kit, ANTES)
    return kit


def kit_de_agora(kit):
    for nome in os.listdir(kit):
        if nome != ".git":
            caminho = os.path.join(kit, nome)
            shutil.rmtree(caminho) if os.path.isdir(caminho) else os.remove(caminho)
    lista = subprocess.run(["git", "-C", AQUI, "ls-files", "-co", "--exclude-standard", "-z"], capture_output=True,
                           check=True).stdout.decode("utf-8").split("\0")
    for rel in lista:
        origem = os.path.join(AQUI, rel)
        if rel and not fora_do_kit(rel) and os.path.isfile(origem):
            os.makedirs(os.path.dirname(os.path.join(kit, rel)), exist_ok=True)
            shutil.copy2(origem, os.path.join(kit, rel))
    commitar(kit, "v9.0.0")


def ler(caminho):
    try:
        with open(caminho, "rb") as f:
            return f.read()
    except OSError:
        return None


def gancho(proj, script, ferramenta, entrada, agente=None):
    """(código, saída) do hook do projeto, como o Claude Code o chama."""
    evento = {"tool_name": ferramenta, "tool_input": entrada, "cwd": proj}
    if agente:
        evento["agent_type"] = agente
    programa = "bash" if script.endswith(".sh") else sys.executable
    return rodar([programa, os.path.join(proj, H + script)], cwd=proj, entrada=json.dumps(evento),
                 env=dict(ENV, CLAUDE_PROJECT_DIR=proj))


def bash_no_claude(proj, comando, agente=None):
    """[(trava, código, saída)] das três travas do Bash."""
    return [(s,) + gancho(proj, s, "Bash", {"command": comando}, agente)
            for s in ("safety-net.sh", "trava-escrita.py", "trava-frente.py")]


def no_opencode(proj, chamadas):
    """O texto do erro (ou None) do plugin do projeto em cada (ferramenta, args)."""
    rc, saida = rodar(["node", PONTE, os.path.join(proj, P + "safety-net.js"), proj], cwd=proj,
                      entrada=json.dumps(chamadas))
    assert rc == 0, saida
    return json.loads(saida.strip().splitlines()[-1])


def chamadas_do_opencode():
    barra = [("bash", {"command": c}) for c in PRINCIPAL_BARRA]
    barra += [(f.lower(), {"filePath": a}) for f, a in ARQUIVO_BARRA]
    passa = [("bash", {"command": "ls"}), ("write", {"filePath": "app.txt", "content": "x\n"}),
             ("read", {"filePath": "app.txt"})]
    return barra, passa


def veredito(proj):
    """(o que devia passar e não passa, o que o projeto barra) nos dois assistentes."""
    quebrado, barrados = [], set()
    for agente in (None,) + SUBAGENTES:
        for trava, rc, saida in bash_no_claude(proj, "ls", agente):
            if rc != 0:
                quebrado.append("ls de %s em %s saiu %d: %s" % (agente or "principal", trava, rc, saida.strip()))
    for comando in PRINCIPAL_BARRA:
        if any(rc == 2 for _, rc, _ in bash_no_claude(proj, comando)):
            barrados.add(("claude", comando))
    for comando in SUBAGENTE_BARRA:
        if any(rc == 2 for _, rc, _ in bash_no_claude(proj, comando, "mecanico")):
            barrados.add(("claude subagente", comando))
    for ferramenta, alvo in ARQUIVO_BARRA:
        if gancho(proj, "safety-net.sh", ferramenta, {"file_path": os.path.join(proj, alvo)})[0] == 2:
            barrados.add(("claude", "%s %s" % (ferramenta, alvo)))
    for script in ("safety-net.sh", "trava-frente.py", "trava-aprovacao.py"):
        rc, saida = gancho(proj, script, "Write", {"file_path": os.path.join(proj, "app.txt"), "content": "x\n"},
                           "mecanico")
        if rc != 0:
            quebrado.append("Write de app.txt em %s saiu %d: %s" % (script, rc, saida.strip()))
    barra, passa = chamadas_do_opencode()
    erros = no_opencode(proj, barra + passa)
    barrados.update(("opencode", json.dumps(c)) for c, e in zip(barra, erros) if e)
    quebrado += ["opencode %s: %s" % (json.dumps(c), e) for c, e in zip(passa, erros[len(barra):]) if e]
    return quebrado, barrados


def editar(proj, rel):
    marca = "\n// mexido\n" if rel.endswith((".js", ".mjs")) else "\n" if rel.endswith(".json") else "\n# mexido\n"
    caminho = os.path.join(proj, rel)
    assert os.path.isfile(caminho), "a 1.10.0 não instalou " + rel
    with open(caminho, "a", encoding="utf-8") as f:
        f.write(marca)


def depois(nome, editadas, trocar=()):
    """Um projeto da 1.10.0 com as peças editadas, já atualizado; devolve (quebrado, barrados, saída, pasta)."""
    proj = os.path.join(BASE, nome)
    shutil.copytree(MOLDE, proj, symlinks=True)
    for rel in editadas:
        editar(proj, rel)
    flags = ["--aplicar"]
    for rel in trocar:
        flags += ["--trocar", rel]
    saida = rodar([sys.executable, os.path.join(KIT, "atualizar.py"), "--projeto", proj] + flags)[1]
    return veredito(proj) + (saida, proj)


def conferir_projeto(nome, resultado):
    quebrado, barrados, saida, _ = resultado
    conferir(nome + ": o que passa segue passando", not quebrado, "\n".join(quebrado) + "\n" + saida)
    soltos = sorted(BARRADOS - barrados)
    conferir(nome + ": o que a 1.10.0 barrava segue barrado", not soltos, "%s\n%s" % (soltos, saida))


os.makedirs(CASA)
with open(ENV["GIT_CONFIG_GLOBAL"], "w", encoding="utf-8") as f:
    f.write("[user]\n name = T\n email = t@example.invalid\n[init]\n defaultBranch = main\n")
PONTE = os.path.join(BASE, "ponte.mjs")
with open(PONTE, "w", encoding="utf-8") as f:
    f.write('import { readFileSync } from "node:fs"\n'
            'import { pathToFileURL } from "node:url"\n'
            "const [plugin, directory] = process.argv.slice(2)\n"
            "const { SafetyNet } = await import(pathToFileURL(plugin).href)\n"
            "const ganchos = await SafetyNet({ directory })\n"
            "const erros = []\n"
            'for (const [tool, args] of JSON.parse(readFileSync(0, "utf8"))) {\n'
            '  try { await ganchos["tool.execute.before"]({ tool }, { args: { ...args } }); erros.push(null) }\n'
            "  catch (e) { erros.push(String(e.message)) }\n"
            "}\n"
            "console.log(JSON.stringify(erros))\n")

KIT = kit_de_antes()
MOLDE = os.path.join(BASE, "molde")
os.makedirs(MOLDE)
git(MOLDE, "init", "-q")
rc, saida = rodar([sys.executable, os.path.join(KIT, "instalar.py"), "--projeto", MOLDE, "--runtimes",
                   "claude,opencode", "--recomendado"])
assert os.path.isfile(os.path.join(MOLDE, H + "safety-net.sh")), saida
with open(os.path.join(MOLDE, "app.txt"), "w", encoding="utf-8") as f:
    f.write("a\n")
quebrado, BARRADOS = veredito(MOLDE)
TOTAL = 2 * (len(PRINCIPAL_BARRA) + len(ARQUIVO_BARRA)) + len(SUBAGENTE_BARRA)
conferir("a 1.10.0 instalada passa o ls e barra os %d exemplos" % TOTAL, not quebrado and len(BARRADOS) == TOTAL,
         "%s\n%d: %s" % (quebrado, len(BARRADOS), sorted(BARRADOS)))
kit_de_agora(KIT)

with ThreadPoolExecutor(max_workers=4) as fila:
    nada = fila.submit(depois, "nada", ())
    por_peca = [(rel, fila.submit(depois, "peca-%d" % n, (rel,))) for n, rel in enumerate(PECAS)]
    por_troca = [(nome, fila.submit(depois, "troca-%d" % n, ed, tr)) for n, (nome, ed, tr) in enumerate(TROCAS)]

conferir_projeto("sem nada editado", nada.result())
conferir("sem nada editado, a atualização troca a trava e retira o descascar.py",
         not os.path.exists(os.path.join(nada.result()[3], H + "prumo_frente/descascar.py"))
         and ler(os.path.join(nada.result()[3], H + "trava-escrita.py"))
         == ler(os.path.join(KIT, "pecas/claude/hooks/trava-escrita.py")), nada.result()[2])
for rel, futuro in por_peca:
    conferir_projeto(rel + " editado", futuro.result())
for nome, futuro in por_troca:
    conferir_projeto(nome, futuro.result())

trocadas = dict((nome, f.result()) for nome, f in por_troca)
so_uma = trocadas[TROCAS[1][0]]
conferir("o --trocar que deixa outra editada da trava diz o que citar junto",
         "--trocar " + H + "safety-net.sh --trocar " + H + "trava-escrita.py" in " ".join(so_uma[2].split()), so_uma[2])
conferir("o --trocar de todas as editadas traz a trava nova",
         ler(os.path.join(trocadas[TROCAS[4][0]][3], H + "trava-escrita.py"))
         == ler(os.path.join(KIT, "pecas/claude/hooks/trava-escrita.py")), trocadas[TROCAS[4][0]][2])

print("\n%d falha(s)" % len(FALHAS))
sys.exit(1 if FALHAS else 0)
