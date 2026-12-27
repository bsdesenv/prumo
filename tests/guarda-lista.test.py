#!/usr/bin/env python3
"""Harness da lista de guarda do projeto (lista.py): conferir, somar, barrar e avisar.

Cada prova monta um projeto em pasta temporária, com a guarda copiada para `.claude/hooks/guarda` (a lista é a que está ao
lado da pasta `hooks`), e roda a guarda como processo. Os comandos destrutivos são só texto: a trava lê, nada os executa. O
git das provas usa HOME e GIT_CONFIG_GLOBAL falsos. O `estoquectl` é uma ferramenta inventada.

Uso:  python3 tests/guarda-lista.test.py   (de qualquer diretório)
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PECAS = os.path.join(KIT, "pecas", "claude")
PACOTE = os.path.join(PECAS, "hooks", "guarda")
RAIZ = os.path.realpath(tempfile.mkdtemp(prefix="guarda-lista-"))
ASSUNTOS = ("banco", "conteiner", "nuvem", "publicacao", "atalhos")
RESPOSTAS = {a: "não usa" for a in ASSUNTOS}
ZERA = {"id": "estoquectl-zera", "programa": ["estoquectl"], "subcomando": ["zerar"],
        "motivo": "apaga todos os dados do banco", "em_vez": "estoquectl exportar, e peça à pessoa",
        "barra": ["estoquectl zerar", "sudo estoquectl zerar --tudo"], "passa": ["estoquectl listar"]}
SOLTA = {"id": "estoquectl-solta", "programa": ["estoquectl"], "subcomando": ["soltar"], "motivo": "solta o volume",
         "barra": ["estoquectl soltar"], "passa": ["estoquectl listar"]}

for _v in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"):
    os.environ.pop(_v, None)
os.environ["HOME"] = RAIZ
os.environ["GIT_CONFIG_GLOBAL"] = os.path.join(RAIZ, "gitconfig")
with open(os.environ["GIT_CONFIG_GLOBAL"], "w", encoding="utf-8") as _f:
    _f.write("[user]\n\tname = Prova\n\temail = prova@exemplo.invalid\n[init]\n\tdefaultBranch = main\n")

provas = {}                                     # nome -> os detalhes do que falhou (cada nome sai numa linha só)


def conferir(nome, condicao, detalhe=""):
    falhas = provas.setdefault(nome, [])
    if not condicao:
        falhas.append(str(detalhe)[:600])


def escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


def ler(caminho):
    with open(caminho, "rb") as f:
        return f.read()


def como_lista(regras=(), assuntos=None):
    return json.dumps({"leia": "quem muda é a pessoa", "assuntos": RESPOSTAS if assuntos is None else assuntos,
                       "regras": list(regras)}, indent=1, ensure_ascii=False) + "\n"


class Projeto:
    """Um projeto de prova com a trava instalada. `lista` é o texto do .claude/guarda.json, ou None sem o arquivo."""

    def __init__(self, nome, lista=None, onde=None):
        self.raiz = onde or os.path.join(RAIZ, nome)
        self.claude = os.path.join(self.raiz, ".claude")
        self.lista = os.path.join(self.claude, "guarda.json")
        self.rascunho = os.path.join(self.claude, "guarda.novas.json")
        self.guarda = os.path.join(self.claude, "hooks", "guarda", "guarda.py")
        shutil.copytree(PACOTE, os.path.dirname(self.guarda), ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(os.path.join(PECAS, "hooks", "safety-net.sh"), os.path.join(self.claude, "hooks", "safety-net.sh"))
        shutil.copy(os.path.join(PECAS, "settings.json"), os.path.join(self.claude, "settings.json"))
        if lista is not None:
            escrever(self.lista, lista)

    def modo(self, modo, cwd=None):
        return subprocess.run(["python3", "-I", "-B", self.guarda, modo], cwd=cwd or self.raiz, capture_output=True,
                              encoding="utf-8")

    def hook(self, comando, cwd=None, trava=False, plugin=False):
        """O veredito do comando: pela guarda, ou pelo safety-net.sh, que é o que os dois assistentes chamam."""
        entrada = {"tool_name": "Bash", "tool_input": {"command": comando}, "cwd": cwd or self.raiz}
        if not plugin:
            entrada.update(session_id="prova", hook_event_name="PreToolUse")
        chamada = (["bash", os.path.join(self.claude, "hooks", "safety-net.sh")] if trava
                   else ["python3", "-I", "-B", self.guarda])
        return subprocess.run(chamada, input=json.dumps(entrada), cwd=cwd or self.raiz, capture_output=True,
                              encoding="utf-8")

    def somar(self, rascunho):
        escrever(self.rascunho, rascunho if isinstance(rascunho, str) else json.dumps(rascunho, ensure_ascii=False))
        return self.modo("--somar")

    def regras(self):
        with open(self.lista, encoding="utf-8") as f:
            return json.load(f)["regras"]


with open(os.path.join(PECAS, "guarda.json"), encoding="utf-8") as _f:
    MODELO = _f.read()


# ---- conferir
N = "conferir diz o que falta, o formato e o comando que soma"
p = Projeto("conferir", MODELO)
r = p.modo("--conferir")
conferir(N, r.returncode == 1, r.stdout + r.stderr)
for assunto in ASSUNTOS:
    conferir(N, "  %s: falta responder" % assunto in r.stdout, "sem a situação de %s" % assunto)
for trecho in ("O que procurar no projeto", "o que sobe, para ou apaga contêiner", "a linha de comando do provedor de nuvem",
               "Formato de .claude/guarda.novas.json", '"id": "estoquectl-zera"', "não usa",
               "python3 .claude/hooks/guarda/guarda.py --somar", "0 problema(s)"):
    conferir(N, trecho in r.stdout, "sem %r em:\n%s" % (trecho, r.stdout))
parcial = dict.fromkeys(ASSUNTOS, "__O_QUE_O_PROJETO_USA__")
parcial.update(banco="estoquectl", nuvem=3, atalhos="  ")
r = Projeto("conferir-parcial", como_lista(assuntos=parcial)).modo("--conferir")
conferir(N, r.returncode == 1 and "  banco: estoquectl" in r.stdout and "  nuvem: falta responder" in r.stdout
         and "  atalhos: falta responder" in r.stdout, "o que não é texto conta como sem resposta:\n" + r.stdout + r.stderr)
r = Projeto("conferir-sem-assuntos", '{"regras": []}').modo("--conferir")
conferir(N, r.returncode == 1 and r.stdout.count(": falta responder") == 5, "sem a chave assuntos:\n" + r.stdout + r.stderr)
r = Projeto("conferir-pronto", como_lista([ZERA])).modo("--conferir")
conferir(N, r.returncode == 0 and "Formato de" not in r.stdout and "problema:" not in r.stdout,
         "com tudo respondido sai 0:\n" + r.stdout + r.stderr)
r = Projeto("conferir-mao", como_lista([dict(ZERA, id="git-reset-hard"),
                                        dict(SOLTA, barra=["estoquectl listar"], passa=["ls"])])).modo("--conferir")
conferir(N, r.returncode == 1 and "o id é de uma regra do kit" in r.stdout
         and "regra estoquectl-solta: o exemplo devia barrar e não barra por ela" in r.stdout,
         "a lista mexida à mão tem os problemas ditos:\n" + r.stdout + r.stderr)


# ---- somar
N = "somar põe tudo de uma vez e tira o rascunho"
p = Projeto("somar", MODELO)
antes = p.hook("estoquectl zerar")
conferir(N, antes.returncode == 0, "antes de somar, o comando passa: " + antes.stderr)
r = p.somar({"assuntos": RESPOSTAS, "regras": [ZERA, SOLTA]})
conferir(N, r.returncode == 0, r.stdout + r.stderr)
with open(p.lista, encoding="utf-8") as f:
    somada = json.load(f)
conferir(N, [x["id"] for x in somada["regras"]] == ["estoquectl-solta", "estoquectl-zera"] and somada["assuntos"] == RESPOSTAS
         and somada["leia"] == json.loads(MODELO)["leia"], somada)
conferir(N, not os.path.lexists(p.rascunho), "o rascunho ficou")
conferir(N, not [a for a in os.listdir(p.claude) if a.endswith(".tmp")], os.listdir(p.claude))
conferir(N, p.modo("--conferir").returncode == 0, "a lista somada passa no --conferir")
r = p.somar({"regras": [ZERA]})
conferir(N, r.returncode == 0 and len(p.regras()) == 2, "a regra igual não se repete: " + r.stdout + r.stderr)
p = Projeto("somar-sem-lista")
r = p.somar({"assuntos": {"banco": "estoquectl"}, "regras": [ZERA]})
conferir(N, r.returncode == 0 and [x["id"] for x in p.regras()] == ["estoquectl-zera"], "sem lista, ela nasce: " + r.stderr)
r = p.modo("--conferir")
conferir(N, r.returncode == 1 and "  banco: estoquectl" in r.stdout and r.stdout.count(": falta responder") == 4,
         r.stdout + r.stderr)

N = "somar não segue link, nem ao gravar nem ao tirar o rascunho"
fora, fora_rascunho = os.path.join(RAIZ, "fora.json"), os.path.join(RAIZ, "fora-rascunho.json")
escrever(fora, como_lista())
escrever(fora_rascunho, json.dumps({"regras": [ZERA]}))
p = Projeto("somar-link")
os.symlink(fora, p.lista)
os.symlink(fora_rascunho, p.rascunho)
r = p.modo("--somar")
conferir(N, r.returncode == 0, r.stderr)
conferir(N, ler(fora) == como_lista().encode("utf-8") and not os.path.islink(p.lista)
         and [x["id"] for x in p.regras()] == ["estoquectl-zera"], "o alvo do link da lista mudou")
conferir(N, not os.path.lexists(p.rascunho) and os.path.exists(fora_rascunho), "o alvo do link do rascunho saiu")
p = Projeto("somar-rascunho-quebrado", como_lista())
os.symlink(os.path.join(RAIZ, "nao-existe.json"), p.rascunho)
r = p.modo("--somar")
conferir(N, r.returncode == 1 and "não lê" in r.stderr and ler(p.lista) == como_lista().encode("utf-8"), r.stderr)


# ---- as recusas
N = "a lista recusada fica byte a byte igual"
BASE = como_lista([ZERA], assuntos=dict(dict.fromkeys(ASSUNTOS, "__O_QUE_O_PROJETO_USA__"), banco="estoquectl"))
p = Projeto("recusas", BASE)


def nova(**mais):
    """A regra SOLTA com o que se muda nela; o valor None tira o campo."""
    regra = dict(SOLTA, **mais)
    return {"regras": [{k: v for k, v in regra.items() if v is not None}]}


RECUSAS = [
    ("o exemplo que devia barrar e não barra por ela", nova(barra=["estoquectl zerar"]), "não barra por ela"),
    ("o exemplo que devia passar e é barrado por ela", nova(passa=["estoquectl soltar"]), "deixa passar é barrado"),
    ("o exemplo que devia passar e é barrado por outra", nova(passa=["estoquectl zerar"]), "regra estoquectl-zera"),
    ("a nova barra o que a antiga deixa passar", nova(subcomando=None, barra=["estoquectl soltar"], passa=["ls"]),
     "a regra estoquectl-zera deixa passar é barrado: estoquectl listar"),
    ("a nova barra o que uma do kit deixa passar",
     nova(programa=["git"], subcomando=None, barra=["git push"], passa=["ls"]), "deixa passar é barrado: git "),
    ("sem exemplo que barra", nova(barra=None), "campo barra faltando"),
    ("sem exemplo que passa", nova(passa=None), "campo passa faltando"),
    ("com campo que não existe", nova(programas=["x"]), "campo programas não existe"),
    ("com o id de uma do kit", nova(id="git-reset-hard"), "o id é de uma regra do kit"),
    ("com o id da lista e outro conteúdo", nova(id="estoquectl-zera"), "já existe com outro conteúdo"),
    ("o id repetido no rascunho, com outro conteúdo", {"regras": [SOLTA, dict(SOLTA, motivo="outro")]},
     "já existe com outro conteúdo"),
    ("a regra que não é objeto", {"regras": ["estoquectl"]}, "não é um objeto"),
    ("a regra sem id", nova(id=None), "campo id faltando"),
    ("o assunto que não existe", {"assuntos": {"fila": "x"}}, "o assunto fila não existe"),
    ("o assunto sem texto", {"assuntos": {"nuvem": ["x"]}}, "o assunto nuvem pede um texto"),
    ("o assunto com o marcador", {"assuntos": {"nuvem": "__O_QUE_O_PROJETO_USA__"}}, "o assunto nuvem pede um texto"),
    ("o assunto já respondido com outra resposta", {"assuntos": {"banco": "outro"}}, "o assunto banco já tem outra resposta"),
    ("a chave que não existe", {"leia": "x", "regras": [SOLTA]}, "o rascunho tem a chave leia"),
    ("o rascunho vazio", {}, "não traz resposta nem regra"),
    ("o rascunho que não é JSON", '{"regras": [\n {"id": }]}', "guarda.novas.json, linha 2: JSON quebrado"),
    ("o rascunho com regras que não são lista", {"regras": {}}, "guarda.novas.json, linha 1"),
]
for nome, rascunho, esperado in RECUSAS:
    r = p.somar(rascunho)
    conferir(N, r.returncode == 1 and esperado in r.stderr and "nada entrou na lista" in r.stderr,
             "%s: %d %s%s" % (nome, r.returncode, r.stderr, r.stdout))
    conferir(N, ler(p.lista) == BASE.encode("utf-8"), nome + ": a lista mudou")
    conferir(N, os.path.exists(p.rascunho), nome + ": o rascunho saiu")
os.remove(p.rascunho)
r = p.modo("--somar")
conferir(N, r.returncode == 1 and "não há .claude/guarda.novas.json" in r.stderr and "--conferir" in r.stderr, r.stderr)
p = Projeto("recusa-quebrada", "{quebrada")
r = p.somar({"regras": [ZERA]})
conferir(N, r.returncode == 1 and ".claude/guarda.json, linha 1" in r.stderr and ler(p.lista) == b"{quebrada", r.stderr)

N = "os erros saem todos de uma vez"
p = Projeto("todos", BASE)
r = p.somar({"assuntos": {"fila": "x", "banco": "outro"}, "extra": 1, "regras": [
    "solta", dict(SOLTA, id="um", barra=["ls"]), dict(SOLTA, id="git-reset-hard"),
    {k: v for k, v in SOLTA.items() if k != "motivo"}]})
for esperado in ("o assunto fila não existe", "o assunto banco já tem outra resposta", "a chave extra", "não é um objeto",
                 "regra um: o exemplo devia barrar", "regra git-reset-hard: o id é de uma regra do kit",
                 "campo motivo faltando"):
    conferir(N, esperado in r.stderr, "sem %r em:\n%s" % (esperado, r.stderr))
conferir(N, r.stderr.count("problema: ") == 7 and ler(p.lista) == BASE.encode("utf-8"), r.stderr)


# ---- a regra somada barra
N = "a regra somada barra nos dois assistentes e a mensagem ensina"
p = Projeto("barra", MODELO)
r = p.somar({"regras": [ZERA]})
conferir(N, r.returncode == 0, r.stderr)
for comando in ("estoquectl zerar", "sudo estoquectl zerar", "sh -c 'estoquectl zerar'", "docker exec app estoquectl zerar",
                "ssh servidor 'estoquectl zerar'"):
    for plugin in (False, True):
        r = p.hook(comando, trava=True, plugin=plugin)
        conferir(N, r.returncode == 2 and "Motivo: apaga todos os dados do banco (regra estoquectl-zera, lista do projeto)"
                 in r.stderr and "Em vez disso: estoquectl exportar, e peça à pessoa" in r.stderr,
                 "%s (%s): %d %s" % (comando, "plugin" if plugin else "Claude Code", r.returncode, r.stderr))
r = p.hook("estoquectl listar", trava=True)
conferir(N, r.returncode == 0, r.stderr)


# ---- a lista quebrada
N = "a lista quebrada barra e diz a linha"
CONFERE = "python3 .claude/hooks/guarda/guarda.py --conferir"
BOA = json.dumps(SOLTA)
QUEBRADAS = [
    ("JSON quebrado", '{\n "regras": [\n  {"id": }\n ]\n}\n', "linha 3: JSON quebrado"),
    ("marcas de junção", '{\n "regras": [\n<<<<<<< meu\n=======\n>>>>>>> outro\n ]\n}\n', "linha 3: marcas de junção"),
    ("a terceira regra fora do formato", '{\n "regras": [\n  %s,\n  %s,\n  {"id": "torta",\n   "motivo": "m"}\n ]\n}\n'
     % (BOA, BOA), "linha 5: regra torta: campo barra faltando"),
    ("a regra sem id", '{"assuntos": {},\n "regras": [\n  %s,\n\n  {"motivo": "m"}]}' % BOA, "linha 5: regra sem id"),
    ("tudo numa linha", '{"regras": [%s, 7]}' % BOA, "linha 1: a regra 7 não é um objeto"),
    ("a chave regras repetida, vale a última", '{"regras": [],\n "regras": [\n  7]}', "linha 3: a regra 7"),
    ("com BOM", '\ufeff{\n"regras": [\n7]}', "linha 3: a regra 7"),
    ("sem a chave regras", '{"assuntos": {}}', "linha 1: falta a chave `regras`"),
    ("regras que não é lista", '{"regras": {}}', "linha 1: deve ser um objeto"),
    ("que não é objeto", "[]", "linha 1: deve ser um objeto"),
    ("vazia", "", "linha 1: JSON quebrado"),
]
for i, (nome, texto, esperado) in enumerate(QUEBRADAS):
    p = Projeto("quebrada-%d" % i, texto)
    r = p.hook("ls")
    conferir(N, r.returncode == 2 and ".claude/guarda.json, " + esperado in r.stderr
             and "a pessoa conserta o arquivo no editor" in r.stderr, "%s: %d %s" % (nome, r.returncode, r.stderr))
    r = p.hook(CONFERE)
    conferir(N, r.returncode == 0, "%s: o --conferir não passou: %s" % (nome, r.stderr))
    r = p.modo("--conferir")
    conferir(N, r.returncode == 1 and ".claude/guarda.json, " + esperado in r.stdout,
             "%s: o --conferir não diz: %s%s" % (nome, r.stdout, r.stderr))
p = Projeto("quebrada", "{")
outra = Projeto("outra-guarda")
os.makedirs(os.path.join(p.raiz, "src"))
for comando, cwd in ((CONFERE, None), ("python3 -I -B %s --conferir" % p.guarda, None),
                     ("python3 ../.claude/hooks/guarda/guarda.py --conferir", os.path.join(p.raiz, "src"))):
    r = p.hook(comando, cwd=cwd, trava=True)
    conferir(N, r.returncode == 0, "devia passar: %s: %s" % (comando, r.stderr))
for comando, cwd in ((CONFERE + "; ls", None), (CONFERE + " && ls", None), (CONFERE + "\nls", None),
                     (CONFERE + " > saida", None), (CONFERE + " | sh", None), (CONFERE + " $(ls)", None),
                     ("python3 %s --conferir" % outra.guarda, None), (CONFERE, outra.raiz), (CONFERE.replace(
                         "--conferir", "--somar"), None), ("ls", None)):
    r = p.hook(comando, cwd=cwd)
    conferir(N, r.returncode == 2 and "não se lê" in r.stderr, "devia barrar: %r: %d %s" % (comando, r.returncode, r.stderr))
p = Projeto("quebrada-link")
os.symlink(os.path.join(RAIZ, "nao-existe.json"), p.lista)
r = p.hook("ls")
conferir(N, r.returncode == 2 and ".claude/guarda.json: não lê" in r.stderr, "o link quebrado: " + r.stderr)


# ---- a lista ausente
N = "a lista ausente vale as do kit"
p = Projeto("ausente")
for comando, esperado in (("ls", 0), ("estoquectl zerar", 0), ("git push --force", 2)):
    r = p.hook(comando, trava=True)
    conferir(N, r.returncode == esperado and (esperado == 0 or "lista do kit" in r.stderr), "%s: %s" % (comando, r.stderr))
r = p.modo("--conferir")
conferir(N, r.returncode == 1 and "não existe: valem só as regras do kit" in r.stdout, r.stdout + r.stderr)
r = p.modo("--aviso")
conferir(N, r.returncode == 0 and r.stdout.count("\n") == 1 and "não existe" in r.stdout, r.stdout + r.stderr)


# ---- o aviso
N = "o aviso diz uma linha por problema, e nada quando está tudo certo"


def git(pasta, *args):
    subprocess.run(["git", *args], cwd=pasta, check=True, capture_output=True)


def aviso(projeto, esperadas, caso):
    r = projeto.modo("--aviso")
    linhas = r.stdout.splitlines()
    conferir(N, r.returncode == 0 and r.stderr == "" and len(linhas) == len(esperadas)
             and all(e in linha for e, linha in zip(esperadas, linhas)),
             "%s: %d %r %s" % (caso, r.returncode, linhas, r.stderr))


PERDEU = "perdeu regra em relação ao último commit: "
aviso(Projeto("aviso-sem-git", como_lista([ZERA])), [], "sem git")
aviso(Projeto("aviso-quebrada", "{"), ["não se lê, e o terminal fica barrado até a pessoa consertar"], "quebrada")
# a lista commitada, com o projeto na raiz do repositório e numa subpasta dele
for caso, sub in (("na raiz", ""), ("numa subpasta", "app")):
    repo = os.path.join(RAIZ, "aviso-git-" + (sub or "raiz"))
    p = Projeto(None, como_lista([ZERA, SOLTA]), onde=os.path.join(repo, sub) if sub else repo)
    git(repo, "init", "-q")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "lista")
    aviso(p, [], caso + ", tudo certo")
    escrever(p.lista, como_lista([SOLTA]))
    aviso(p, [PERDEU + "estoquectl-zera"], caso + ", sem uma regra")
    os.remove(p.lista)
    aviso(p, ["a lista de guarda não existe", PERDEU + "estoquectl-solta, estoquectl-zera"], caso + ", sem a lista")
# o ambiente à parte: a lista mora no git do ambiente, e o do código não a vê
p = Projeto("aviso-aparte", como_lista([ZERA, SOLTA]))
git(p.raiz, "init", "-q")
escrever(os.path.join(p.raiz, ".git", "info", "exclude"), ".claude\n")
ambiente = os.path.join(RAIZ, "ambiente.git")
git(RAIZ, "init", "-q", "--bare", ambiente)
do_ambiente = ["--git-dir", ambiente, "--work-tree", p.raiz]
git(p.raiz, *do_ambiente, "-c", "core.bare=false", "add", "-f", ".claude/guarda.json")
git(p.raiz, *do_ambiente, "-c", "core.bare=false", "commit", "-qm", "lista")
git(p.raiz, "config", "prumo.ambiente", ambiente)
escrever(p.lista, como_lista([SOLTA]))
for bare in ("false", "true"):
    git(p.raiz, "--git-dir", ambiente, "config", "core.bare", bare)
    aviso(p, [PERDEU + "estoquectl-zera"], "no ambiente à parte, core.bare " + bare)


# ---- neste repositório a guarda roda de pecas/, e a lista ao lado é o próprio modelo, com as lacunas
N = "a guarda que roda de pecas/ lê o modelo, sem barrar nem avisar"
CASA = os.path.join(PACOTE, "guarda.py")
antes = sorted(os.listdir(PECAS))
r = subprocess.run(["python3", "-I", "-B", CASA, "--aviso"], cwd=KIT, capture_output=True, encoding="utf-8")
conferir(N, r.returncode == 0 and r.stdout == "" and r.stderr == "", r.stdout + r.stderr)
r = subprocess.run(["python3", "-I", "-B", CASA], cwd=KIT, capture_output=True, encoding="utf-8",
                   input=json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}, "cwd": KIT}))
conferir(N, r.returncode == 0, r.stderr)
conferir(N, sorted(os.listdir(PECAS)) == antes, "algo apareceu em pecas/claude")


shutil.rmtree(RAIZ, ignore_errors=True)
for nome, falhas in provas.items():
    print(("FALHA  " if falhas else "ok     ") + nome)
    for detalhe in falhas:
        print("       " + detalhe.replace("\n", "\n       "))
ruins = sum(bool(f) for f in provas.values())
print("\n%d prova(s), %d falha(s)" % (len(provas), ruins))
sys.exit(1 if ruins else 0)
