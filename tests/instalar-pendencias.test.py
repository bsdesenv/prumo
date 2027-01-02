"""Prova instalador/pendencias.py: cada linha da tabela 4.7 que e do modulo, uma por cenario.

Kit e projeto falsos em pasta temporaria; deduzir() so le. Sai 1 se alguma prova falhou.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ORIGEM = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ORIGEM)
from instalador import pendencias  # noqa: E402
from instalador import passos  # noqa: E402
from instalador import problemas as P  # noqa: E402

falhas = []
total = [0]


def conferir(nome, ok):
    total[0] += 1
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def escrever(caminho, texto=""):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w") as f:
        f.write(texto)


TMP = tempfile.mkdtemp()
os.environ["HOME"] = TMP
os.environ["GIT_CONFIG_GLOBAL"] = os.path.join(TMP, "gitconfig")
KIT = os.path.join(TMP, "kit")
PROJ = os.path.join(TMP, "proj")
MEM = os.path.join(TMP, "mem")
MANIFESTO = {
    "pecas": [
        {"origem": "a.py", "destino": ".claude/medir.py", "sinal": "claude", "opcional": "custo"},
        {"origem": "b.js", "destino": ".opencode/plugins/x.js", "sinal": "opencode"},
        {"origem": "m.md", "destino": "$MEM/m.md", "sinal": "claude"},
        {"origem": "p.json", "destino": ".claude/precos.json", "sinal": "claude",
         "requer": ["custo", "rodape"]},
    ],
    "instancias": [
        {"origem": "ag.md", "destino": ".claude/agents/pleno.md", "sinal": "claude",
         "lacunas": ["<MODELO>", "<NOME>"]},
        {"origem": "levant.md", "destino": ".claude/agents/levantamento.md", "sinal": "claude",
         "lacunas": ["<NOME DO PROJETO>", "<MODELO_LEVE>"]},
        {"origem": "oc.md", "destino": ".opencode/agents/pleno.md", "sinal": "opencode",
         "lacunas": ["<MODELO>"]},
        {"origem": "oc2.json", "destino": "opencode.json", "sinal": "opencode",
         "lacunas": ["<CAMINHO_DO_SERVIDOR>", "<MODELO_PRINCIPAL>", "<MODELO_LEVE>"]},
        {"origem": "v.sh", "destino": "spec/_fontes/verificar-x.sh", "sinal": "spec",
         "opcional": "verificar-x", "lacunas": ["<ext>"]},
    ],
    "opcionais": {
        "custo": {"padrao": True, "descricao": "medidor do consumo"},
        "rodape": {"padrao": True, "descricao": "rodape com custo, contexto e cache"},
        "release": {"padrao": "sinal", "descricao": "pre-push e CI"},
        "verificar-x": {"padrao": None, "descricao": "verificador x"},
        "navegador": {"padrao": None, "descricao": "agente navegador"},
    },
}
BASE = {"runtimes": ["claude"], "opcionais.custo": True, "opcionais.rodape": True,
        "opcionais.release": False,
        "opcionais.verificar-x": False, "opcionais.navegador": False}


def novo():
    """Projeto completo: nada pendente com as respostas BASE."""
    for d in (PROJ, MEM, KIT):
        shutil.rmtree(d, ignore_errors=True)
    for rel in ("spec/produto.md", "spec/_fontes/review.md", "CLAUDE.md", "spec/_IAdoc/AMBIENTE-IA.md"):
        escrever(os.path.join(PROJ, rel))
    escrever(os.path.join(MEM, "spec-e-a-fonte-de-verdade.md"))
    escrever(os.path.join(MEM, "MEMORY.md"))
    escrever(os.path.join(PROJ, ".claude/agents/pleno.md"), "pronto\n")
    escrever(os.path.join(PROJ, ".claude/agents/levantamento.md"), "pronto\n")
    escrever(os.path.join(PROJ, ".claude/medir.py"))
    escrever(os.path.join(PROJ, ".claude/precos.json"), PRECOS_OK)
    os.makedirs(os.path.join(KIT, "x"))


# A tabela mínima que o medidor lê: os multiplicadores da gravação e um modelo com preço.
PRECOS_OK = json.dumps({"gravacao": {"5m": 1.25, "1h": 2.0},
                        "modelos": {"claude-x": {"entrada": 1, "saida": 5, "leitura": 0.1}}})


def deduzir(valor=None, origem=None, acoes=(), manifesto=None):
    v = dict(BASE)
    v.update(valor or {})
    o = {k: "flag" for k in v}
    o.update(origem or {})
    ctx = {"kit": KIT, "proj": PROJ, "manifesto": manifesto or MANIFESTO, "git": None, "mem": MEM,
           "respostas": {"valor": v, "origem": o}}
    return pendencias.deduzir(ctx, list(acoes))


def com(lista, categoria=None, onde=None, texto=None):
    return [p for p in lista if (categoria is None or p["categoria"] == categoria)
            and (onde is None or p["onde"] == onde) and (texto is None or texto in p["texto"])]


novo()
conferir("sem nada pendente, a lista e vazia", deduzir() == [])
conferir("a pendencia traz categoria, onde e texto", all(set(p) == {"categoria", "onde", "texto"} for p in deduzir({"runtimes": []})))

# 1B: anterior e lista no kit.json
escrever(os.path.join(PROJ, "spec/_fontes/kit.json"), json.dumps({"anterior": ["CLAUDE.md"]}))
conferir("anterior em lista: pendencia do kit", len(com(deduzir(), "kit", texto="--anterior resolvido")) == 1)
escrever(os.path.join(PROJ, "spec/_fontes/kit.json"), json.dumps({"anterior": "resolvido"}))
conferir("anterior resolvido: sem a do kit", com(deduzir(), "kit") == [])

# o que o agente escreve, sem arquivo, e resolver tira a linha
for rel, passo, extra in (("spec/produto.md", "agente", {}), ("spec/_fontes/review.md", "agente", {}),
                          ("CLAUDE.md", "agente", {}), ("spec/_IAdoc/AMBIENTE-IA.md", "agente", {})):
    novo()
    os.remove(os.path.join(PROJ, rel))
    conferir(f"sem {rel}: pendencia do {passo}", len(com(deduzir(), passo, rel)) == 1)
    escrever(os.path.join(PROJ, rel))
    conferir(f"com {rel}: some", com(deduzir(), onde=rel) == [])
for nome in ("spec-e-a-fonte-de-verdade.md", "MEMORY.md"):
    novo()
    os.remove(os.path.join(MEM, nome))
    conferir(f"sem {nome} em MEM, com claude: pendencia de memória", len(com(deduzir(), "memória", os.path.join(MEM, nome))) == 1)
    conferir(f"sem {nome} em MEM e sem claude: nada",
             com(deduzir({"runtimes": []}), onde=os.path.join(MEM, nome)) == [])
    escrever(os.path.join(MEM, nome))
    conferir(f"com {nome} em MEM: some", com(deduzir(), onde=os.path.join(MEM, nome)) == [])
# o ambiente à parte: o CLAUDE.md leva a seção que manda receber e enviar (Passo 8 do roteiro)
SECAO = "a seção do ambiente à parte (Passo 8)"
NO_PROJETO = {g: "projeto" for g in ("spec", "planos", "agente", "instrucoes")}
APARTE = {g: "aparte" for g in NO_PROJETO}
with open(os.path.join(ORIGEM, "COMO-REPLICAR.md"), encoding="utf-8") as f:
    achado = re.search(r"^```markdown\n(## Ambiente à parte\n.*?)^```$", f.read(), re.M | re.S)
BLOCO = achado.group(1) if achado else ""
conferir("o Passo 8 traz o bloco do ambiente à parte", bool(BLOCO))


def secao(destinos):
    return com(deduzir({"destinos": destinos}), "agente", texto=SECAO)


novo()
conferir("à parte, CLAUDE.md sem a seção: pendencia do agente no CLAUDE.md",
         [(p["onde"], p["texto"]) for p in secao(APARTE)] == [("CLAUDE.md", "escreva em CLAUDE.md " + SECAO)])
conferir("um grupo à parte só já cobra", len(secao(dict(NO_PROJETO, planos="aparte"))) == 1)
conferir("sem grupo à parte: nada", secao(NO_PROJETO) == [] and secao({g: "maquina" for g in NO_PROJETO}) == [])
conferir("sem escolha por grupo: nada", com(deduzir(), texto=SECAO) == [])
for forma, texto in (("o bloco do Passo 8", BLOCO),
                     ("a forma do kit clonado", "rode `python3 /opt/prumo/ambiente.py receber`\n"),
                     ("o caminho entre aspas", 'python3 "$K/ambiente.py" receber\n')):
    escrever(os.path.join(PROJ, "CLAUDE.md"), texto)
    conferir(f"com {forma}: some", secao(APARTE) == [])
os.remove(os.path.join(PROJ, "CLAUDE.md"))
conferir("sem CLAUDE.md nem AGENTS.md: só o pedido de escrever o arquivo", secao(APARTE) == [])
escrever(os.path.join(PROJ, "AGENTS.md"), "regras\n")
conferir("só o AGENTS.md, sem a seção: a pendencia aponta para ele", [p["onde"] for p in secao(APARTE)] == ["AGENTS.md"])
escrever(os.path.join(PROJ, "AGENTS.md"), BLOCO)
conferir("só o AGENTS.md, com a seção: nada", secao(APARTE) == [])
novo()
OC = {"runtimes": ["claude", "opencode"]}
os.makedirs(os.path.join(PROJ, ".opencode/node_modules"))
escrever(os.path.join(PROJ, ".opencode/agents/pleno.md"), "pronto\n")
conferir("AGENTS.md falta com opencode", len(com(deduzir(OC), "agente", "AGENTS.md")) == 1)
conferir("AGENTS.md so e cobrado com opencode", com(deduzir(), onde="AGENTS.md") == [])

os.symlink("CLAUDE.md", os.path.join(PROJ, "AGENTS.md"))
conferir("AGENTS.md presente: some", com(deduzir(OC), onde="AGENTS.md") == [])

# lacuna: arquivo:linha na instancia, so nas instancias que valem
novo()
escrever(os.path.join(PROJ, ".claude/agents/pleno.md"), "a\nb\nmodelo: <MODELO>\nnome <NOME>\n")
r = com(deduzir(), "agente", ".claude/agents/pleno.md:3")
conferir("lacuna na instancia: arquivo:linha da primeira", len(r) == 1 and "<NOME>" in r[0]["texto"])
escrever(os.path.join(PROJ, ".claude/agents/pleno.md"), "tudo preenchido\n")
conferir("lacuna preenchida: some", com(deduzir(), onde=".claude/agents/pleno.md:3") == [] and deduzir() == [])
novo()
escrever(os.path.join(PROJ, ".opencode/agents/pleno.md"), "<MODELO>\n")
os.makedirs(os.path.join(PROJ, ".opencode/node_modules"))
conferir("instancia de runtime fora da lista nao entra na busca",
         com(deduzir(), onde=".opencode/agents/pleno.md:1") == [])
conferir("instancia de runtime na lista entra", len(com(deduzir(OC), onde=".opencode/agents/pleno.md:1")) == 1)
novo()
escrever(os.path.join(PROJ, "spec/_fontes/verificar-x.sh"), "EXT=<ext>\n")
conferir("instancia de opcional desligado nao entra na busca",
         com(deduzir(), onde="spec/_fontes/verificar-x.sh:1") == [])
conferir("instancia de opcional ligado entra",
         len(com(deduzir({"opcionais.verificar-x": True}), onde="spec/_fontes/verificar-x.sh:1")) == 1)
# --simular: sem destino, a cópia por fazer mostra a linha da origem
novo()
os.remove(os.path.join(PROJ, ".claude/agents/pleno.md"))
escrever(os.path.join(KIT, "ag.md"), "x\ny\n<MODELO>\n")
cp = {"tipo": "copia", "origem": os.path.join(KIT, "ag.md"), "destino": ".claude/agents/pleno.md",
      "executavel": False}
conferir("copia por fazer: lacuna na linha da origem, com o destino",
         len(com(deduzir(acoes=[cp]), onde=".claude/agents/pleno.md:3")) == 1)
conferir("sem a copia e sem destino: nada a procurar", com(deduzir(), "agente", texto="<MODELO>") == [])

# opcional sem decisao
novo()
r = com(deduzir({"opcionais.release": None}, {"opcionais.release": "pendente"}), "módulo", texto="--opcional release=sim")
conferir("opcional pendente: descricao e flag no texto", len(r) == 1 and "pre-push e CI" in r[0]["texto"]
         and "release=nao" in r[0]["texto"])
conferir("opcional decidido: some", com(deduzir(), texto="--opcional release") == [])

# opcional ligado sem o trabalho do agente
novo()
conferir("release ligado sem pre-push", len(com(deduzir({"opcionais.release": True}), "módulo", "spec/_fontes/hooks/pre-push")) == 1)
escrever(os.path.join(PROJ, "spec/_fontes/hooks/pre-push"))
conferir("release com pre-push: some", com(deduzir({"opcionais.release": True}), onde="spec/_fontes/hooks/pre-push") == [])
novo()
escrever(os.path.join(PROJ, ".claude/agents/navegador.md"))
NAV = {"opcionais.navegador": True}
conferir("navegador com claude e sem skill de QA", len(com(deduzir(NAV), "agente", texto="QA")) == 1)
conferir("navegador sem claude: sem a cobranca da skill", com(deduzir({"runtimes": [], **NAV}), texto="QA") == [])
escrever(os.path.join(PROJ, ".claude/skills/loja-qa/SKILL.md"))
conferir("navegador com a skill de QA: some", com(deduzir(NAV), texto="QA") == [])

# a tabela de preço não é da instalação: quem a escreve é o aviso-consumo, na primeira conversa depois dela
novo()
os.remove(os.path.join(PROJ, ".claude/precos.json"))
conferir("custo ligado sem precos.json: nenhuma pendência", deduzir() == [])

# o npm install do OpenCode não é pedido: ele cria o .opencode/node_modules sozinho
novo()
escrever(os.path.join(PROJ, ".opencode/agents/pleno.md"), "pronto\n")
escrever(os.path.join(PROJ, "AGENTS.md"))
conferir("opencode sem node_modules: nenhuma pendência", deduzir(OC) == [])

# sobra de resposta que desligou
novo()
escrever(os.path.join(PROJ, ".claude/medir.py"))
r = com(deduzir({"opcionais.custo": False}), "sobra", os.path.join(PROJ, ".claude/medir.py"))
conferir("peca de opcional desligado ainda no projeto: sobra", len(r) == 1 and "--opcional custo=sim" in r[0]["texto"])
os.remove(os.path.join(PROJ, ".claude/medir.py"))
conferir("sobra apagada: some", deduzir({"opcionais.custo": False}) == [])

# requer: a peça vale enquanto um dos módulos exigidos estiver ligado
r = com(deduzir({"opcionais.custo": False}), "sobra", os.path.join(PROJ, ".claude/precos.json"))
conferir("requer com um módulo ligado: sem sobra", r == [])
r = com(deduzir({"opcionais.custo": False, "opcionais.rodape": False}), "sobra",
        os.path.join(PROJ, ".claude/precos.json"))
conferir("requer com os dois desligados: sobra com o texto dos módulos",
         len(r) == 1 and "desligados" in r[0]["texto"])
novo()
escrever(os.path.join(PROJ, "spec/_fontes/verificar-x.sh"), "pronto\n")
conferir("instancia de opcional desligado ainda no projeto: sobra",
         len(com(deduzir(), texto="opcional verificar-x")) == 1)
novo()
escrever(os.path.join(PROJ, ".opencode/plugins/x.js"))
r = com(deduzir(), "sobra", os.path.join(PROJ, ".opencode/plugins/x.js"))
conferir("peca de runtime que saiu: sobra", len(r) == 1 and "--runtimes" in r[0]["texto"])
conferir("runtime sem resposta nao acusa sobra", com(deduzir({"runtimes": None}), texto="--runtimes") == [])
os.remove(os.path.join(PROJ, ".opencode/plugins/x.js"))
conferir("sobra de runtime apagada: some", deduzir() == [])
novo()
os.remove(os.path.join(MEM, "MEMORY.md"))
escrever(os.path.join(MEM, "m.md"))
conferir("peca de $MEM de runtime que saiu: sobra",
         len(com(deduzir({"runtimes": ["opencode"]}), onde=os.path.join(MEM, "m.md"))) == 1)

# sobra num projeto ligado ao ambiente: o comando só vem para o arquivo que está no índice dele
SOBRAS = (".claude/medir.py", ".claude/precos.json", ".opencode/plugins/x.js")
DESLIGADO = {"opcionais.custo": False, "opcionais.rodape": False}


def textos_de_sobra():
    achadas = {p["onde"]: p["texto"] for p in com(deduzir(DESLIGADO), "sobra")}
    return [achadas.get(os.path.join(PROJ, rel), "") for rel in SOBRAS]


def git(*args):
    subprocess.run(["git", *args], check=True, capture_output=True)


novo()
escrever(os.path.join(PROJ, ".opencode/plugins/x.js"))
antes = textos_de_sobra()
conferir("sem ambiente, a sobra manda apagar o arquivo, sem comando",
         all("apague o arquivo" in t and "salvar --apagar" not in t for t in antes))
git("init", "-q", PROJ)
git("init", "-q", os.path.join(TMP, "amb"))
git("-C", PROJ, "config", "prumo.ambiente", os.path.join(TMP, "amb", ".git"))
conferir("fora do indice do ambiente, o texto da sobra e o de antes", textos_de_sobra() == antes)
git("--git-dir", os.path.join(TMP, "amb", ".git"), "--work-tree", PROJ, "add", "-f", "--", *SOBRAS)
conferir("no indice do ambiente, a sobra traz o comando depois do texto de antes",
         textos_de_sobra() == [t + ". Para tirar do ambiente, rode `%s salvar --apagar %s`." % (P.AMBIENTE, rel)
                               for t, rel in zip(antes, SOBRAS)])

# lacuna de modelo: a pendência aponta para o comando do instalar, nunca para a mão
novo()
escrever(os.path.join(PROJ, "opencode.json"), '{"model": "<MODELO_PRINCIPAL>"}\n')
conferir("modelo do opencode sem resposta não é pendência: a etapa modelos tira a linha",
         com(deduzir(OC), "modelo") == [])

novo()
escrever(os.path.join(PROJ, ".claude/agents/levantamento.md"),
         "nome <NOME DO PROJETO>\nmodel: <MODELO_LEVE>\n")
r = com(deduzir(), "modelo", texto="--modelo claude:leve=ID")
conferir("modelo do claude sem resposta: a pendência traz o comando do papel",
         len(r) == 1 and "--etapa modelos" in r[0]["texto"])
r = com(deduzir(), "agente", texto="preencha")
conferir("a lacuna de projeto continua mandando preencher à mão",
         len(r) == 1 and "<NOME DO PROJETO>" in r[0]["texto"])
escrever(os.path.join(PROJ, ".claude/agents/levantamento.md"), "tudo preenchido\n")
conferir("modelo e nome preenchidos: as duas pendências somem", deduzir() == [])

# O inventario e o verificar-template sao instancias e nao atualizam: a lacuna que o manifesto ganha (ou
# perde) tem de aparecer (ou sumir) na copia que o projeto ja tem. O manifesto aqui e o real.
with open(os.path.join(ORIGEM, "maquina.json"), encoding="utf-8") as f:
    REAL = json.load(f)
SHELL = {i["origem"]: i for i in REAL["instancias"] if i["origem"].endswith(".sh")}
INV = SHELL["pecas/scripts/verificar-inventario.sh"]
TPL = SHELL["pecas/scripts/verificar-template.sh"]
SO = {"pecas": [], "instancias": [INV, TPL], "opcionais": REAL["opcionais"]}
SO_BASE = {"opcionais.verificar-template": True}
for k in REAL["opcionais"]:
    SO_BASE.setdefault("opcionais." + k, False)


def lido(rel):
    with open(os.path.join(ORIGEM, rel), encoding="utf-8") as f:
        return f.read()


# a lista de guarda: a instancia do manifesto real, respondida pelo --somar da guarda instalada no projeto
novo()
LISTA = {"pecas": [], "opcionais": REAL["opcionais"],
         "instancias": [i for i in REAL["instancias"] if i["destino"] == ".claude/guarda.json"]}
escrever(os.path.join(PROJ, ".claude", "guarda.json"), lido("pecas/claude/guarda.json"))
shutil.copytree(os.path.join(ORIGEM, "pecas", "claude", "hooks", "guarda"), os.path.join(PROJ, ".claude", "hooks", "guarda"),
                ignore=shutil.ignore_patterns("__pycache__"))


def da_lista():
    return [p for p in deduzir(manifesto=LISTA) if p["onde"] and p["onde"].startswith(".claude/guarda.json:")]


def somar(assuntos):
    escrever(os.path.join(PROJ, ".claude", "guarda.novas.json"), json.dumps({"assuntos": dict.fromkeys(assuntos, "x")}))
    return subprocess.run(["python3", "-I", "-B", os.path.join(PROJ, ".claude", "hooks", "guarda", "guarda.py"), "--somar"],
                          capture_output=True).returncode


antes = da_lista()
parcial = somar(["banco", "conteiner", "nuvem", "publicacao"])
com_quatro = da_lista()
resto = somar(["atalhos"])
conferir("a pendencia da lista cita o conferir e some com os cinco respondidos",
         len(antes) == 1 and antes[0]["categoria"] == "agente" and "guarda.py --conferir" in antes[0]["texto"]
         and "preencha" not in antes[0]["texto"] and parcial == 0 and com_quatro != [] and resto == 0 and da_lista() == [])


def copia_do_projeto(rel, trocas):
    """A copia que o projeto tem: a origem com as lacunas antigas preenchidas, e as que `trocas` deixa."""
    texto = lido(rel)
    for lacuna in trocas:
        texto = texto.replace(lacuna, "preenchido")
    return texto


novo()
SKILL = "<caminho da skill de inventário, ex.: .claude/skills/meu-projeto>"
antigas = [l for l in INV["lacunas"] if l != SKILL]
escrever(os.path.join(PROJ, "spec/_fontes/verificar-inventario.sh"),
         copia_do_projeto("pecas/scripts/verificar-inventario.sh", antigas))
VT = "spec/_fontes/verificar-template.sh"
escrever(os.path.join(PROJ, VT), copia_do_projeto("pecas/scripts/verificar-template.sh", TPL["lacunas"]))
r = com(deduzir(SO_BASE, manifesto=SO), "agente", "spec/_fontes/verificar-inventario.sh:37")
conferir("copia do inventario que ainda tem a lacuna da skill: pendencia na linha dela",
         len(r) == 1 and SKILL in r[0]["texto"])
conferir("a copia do verificar-template, preenchida, nao ganha pendencia pelo comentario que sobra",
         com(deduzir(SO_BASE, manifesto=SO), onde=VT + ":60") == []
         and "<lista das globais do framework" in lido("pecas/scripts/verificar-template.sh"))
escrever(os.path.join(PROJ, "spec/_fontes/verificar-inventario.sh"),
         copia_do_projeto("pecas/scripts/verificar-inventario.sh", INV["lacunas"]))
conferir("lacuna da skill preenchida: as duas copias somem da lista", deduzir(SO_BASE, manifesto=SO) == [])

# O roteiro manda preencher so o lugar da lacuna: as duas entradas do settings.json e os comandos das
# checagens do spec-analyze. Citado fora dali, o marcador fica na copia, e o instalador nunca diz que terminou.
def da_peca(origem):
    return next(i for i in REAL["instancias"] if i["origem"] == origem)


def cobradas(inst, texto):
    novo()
    escrever(os.path.join(PROJ, inst["destino"]), texto)
    return deduzir(manifesto={"pecas": [], "instancias": [inst], "opcionais": {}})


SET = da_peca("pecas/claude/settings.json")
conferir("settings.json como veio: uma pendencia de lacuna", len(com(cobradas(SET, lido(SET["origem"])), "agente")) == 1)
trocado = (lido(SET["origem"]).replace('"__FRONT_BUILD_DIRS__"', '"Read(dist/**)"')
           .replace('"__COMANDOS_DE_VERIFICACAO__"', '"Bash(make test:*)"'))
r = cobradas(SET, trocado)
conferir("settings.json com so as duas entradas trocadas: a pendencia some" + (f" ({r[0]['onde']})" if r else ""), r == [])

AN = da_peca("pecas/spec/analyze/SKILL.md")


def preencher_bloco(achado):
    bloco = achado.group(0)
    for lacuna in AN["lacunas"]:
        bloco = bloco.replace(lacuna, "preenchido")
    return bloco


r = cobradas(AN, re.sub(r"(?ms)^```bash$.*?^```$", preencher_bloco, lido(AN["origem"])))
conferir("spec-analyze com so os comandos preenchidos: a pendencia some" + (f" ({r[0]['onde']})" if r else ""), r == [])


# Quem instalou ate a 1.6.2 guarda a copia com o marcador citado na explicacao, sem as aspas do lugar de
# preencher: a copia e do projeto, o atualizar nao a troca, e a citacao nao pode segurar a instalacao.
antigo = trocado.replace('"_comentario": "', '"_comentario": "Entram no marcador __FRONT_BUILD_DIRS__ e no __COMANDOS_DE_VERIFICACAO__. ', 1)
conferir("a copia antiga do settings.json cita os marcadores", antigo.count("__FRONT_BUILD_DIRS__") == 1)
r = cobradas(SET, antigo)
conferir("settings.json antigo, preenchido: a citacao do comentario nao conta" + (f" ({r[0]['onde']})" if r else ""), r == [])
r = cobradas(AN, re.sub(r"(?ms)^```bash$.*?^```$", preencher_bloco, lido(AN["origem"]))
             + "\nNa linguagem do projeto, `<DECLARACAO_SEM_TABELA>` acha a declaracao.\n")
conferir("spec-analyze antigo, preenchido: a citacao do texto nao conta" + (f" ({r[0]['onde']})" if r else ""), r == [])

# lacunas_aposentadas: o marcador que uma versao velha instalou e nunca foi preenchido. O manifesto aqui
# e o real: o dado mora na chave dele, e o codigo so le a chave.
MARCADOR = "<CAMINHO_ABSOLUTO_ARTISAN>"
FRASE = ("O `%s` ainda tem o servidor `laravel-boost` com o marcador `" + MARCADOR + "`, que nunca foi "
         "preenchido: apague a entrada ou ponha o caminho certo.")
DADO = REAL.get("lacunas_aposentadas")
conferir("o maquina.json tem a chave lacunas_aposentadas, com o servidor, a etapa antiga, a etapa e o condutor de 20 minutos, o Write, o gancho da spec, o registro antigo da trava e a linha que aprova todo servidor",
         isinstance(DADO, list) and [d.get("entrada") for d in DADO] == ["laravel-boost", "etapa", "etapa", "condutor", "Write",
                                          "spec-acompanha", "enableAllProjectMcpServers", "safety-net.log"]
         and "rotulo" not in DADO[0] and [d.get("rotulo") for d in DADO[1:4]] == ["etapa", "etapa", "condutor"])
ENTRADA = DADO[0] if isinstance(DADO, list) and DADO else {}
conferir("a entrada guarda o marcador, os arquivos, o nome da entrada e a frase com {destino}",
         ENTRADA.get("marcador") == MARCADOR and ENTRADA.get("arquivos") == [".mcp.json", "opencode.json"]
         and ENTRADA.get("entrada") == "laravel-boost" and "{destino}" in ENTRADA.get("frase", ""))
sem_chave = {k: v for k, v in REAL.items() if k != "lacunas_aposentadas"}
with open(os.path.join(ORIGEM, "maquina.json"), encoding="utf-8") as f:
    fora_da_chave = json.dumps(sem_chave, ensure_ascii=False).lower()
conferir("fora dessa chave, o maquina.json nao cita o nome do servidor nem do artisan",
         "laravel" not in fora_da_chave and "artisan" not in fora_da_chave)
pecas_do_instalador = [os.path.join(raiz, a) for raiz, _, arqs in os.walk(os.path.join(ORIGEM, "instalador"))
                       for a in arqs if a.endswith(".py")] + [os.path.join(ORIGEM, "instalar.py"),
                                                              os.path.join(ORIGEM, "atualizar.py")]
conferir("nenhum arquivo do instalador cita o nome: ele so vem do dado",
         not [p for p in pecas_do_instalador
              if re.search("laravel|artisan", open(p, encoding="utf-8").read(), re.IGNORECASE)])
conferir("o kit nao entrega mais o marcador: nenhuma origem do mcp o traz",
         not any(MARCADOR in lido(o) for o in ("pecas/mcp/mcp.json", "pecas/mcp/opencode.json")))

COM_MARCADOR = '{"mcpServers": {"laravel-boost": {"command": "php", "args": ["%s", "boost:mcp"]}}}\n' % MARCADOR
PREENCHIDO = COM_MARCADOR.replace(MARCADOR, "/srv/app/artisan")
com_real = {"lacunas_aposentadas": DADO[:1]}


def servidor(manifesto=None):
    return com(deduzir(manifesto=manifesto or com_real), "servidor")


for arquivo in ENTRADA.get("arquivos", []):
    novo()
    escrever(os.path.join(PROJ, arquivo), COM_MARCADOR)
    antes = open(os.path.join(PROJ, arquivo), "rb").read()
    r = servidor()
    conferir(f"{arquivo} com o marcador: uma pendencia do servidor, com a frase exata",
             len(r) == 1 and r[0]["onde"] == arquivo and r[0]["texto"] == FRASE % arquivo)
    conferir(f"{arquivo}: a frase tem 25 palavras ou menos",
             len(r[0]["texto"].replace("`", "").split()) <= 25)
    contagem, lista = passos.separar(r, {}, "npx x", None)
    conferir(f"{arquivo}: o 'Falta voce' ganha um passo com a frase, sem comando, e nada vai ao agente",
             [p["titulo"] for p in lista] == [FRASE % arquivo] and lista[0]["comando"] is None
             and sum(contagem.values()) == 0)
    conferir(f"{arquivo}: o kit nao mexe no arquivo (igual antes e depois)",
             open(os.path.join(PROJ, arquivo), "rb").read() == antes)
    escrever(os.path.join(PROJ, arquivo), PREENCHIDO)
    conferir(f"{arquivo} com o servidor preenchido: nada", servidor() == [])
    # mutacao: o teste nao passa no vazio
    escrever(os.path.join(PROJ, arquivo), COM_MARCADOR)
    conferir(f"mutacao: sem a chave no manifesto, o passo de {arquivo} some",
             servidor({"opcionais": {}}) == []
             and passos.separar(servidor({"opcionais": {}}), {}, "npx x", None)[1] == [])
    outra = [dict(ENTRADA, marcador="<OUTRO>")]
    conferir(f"mutacao: com outro marcador no dado, {arquivo} nao recebe nada",
             servidor({"lacunas_aposentadas": outra}) == [])
    conferir(f"mutacao: a entrada malformada nao quebra e nao avisa",
             servidor({"lacunas_aposentadas": [{"marcador": MARCADOR}, "x", None]}) == []
             and servidor({"lacunas_aposentadas": "x"}) == [])
novo()
conferir("projeto sem o .mcp.json nem o opencode.json: nada", servidor() == [])
escrever(os.path.join(PROJ, ".mcp.json"), COM_MARCADOR)
escrever(os.path.join(PROJ, "opencode.json"), COM_MARCADOR)
conferir("os dois runtimes com o marcador: um passo por arquivo, o .mcp.json primeiro",
         [p["onde"] for p in servidor()] == [".mcp.json", "opencode.json"])
conferir("o deduzir do manifesto real tambem traz a pendencia (um codigo so)",
         len(com(deduzir(manifesto=REAL), "servidor")) == 2)


# de ponta a ponta: o instalar e o atualizar de verdade, num projeto que ficou com o marcador
def rodar(env, *comando):
    return subprocess.run([sys.executable, *comando], env=env, capture_output=True, text=True,
                          cwd=env["HOME"], stdin=subprocess.DEVNULL)


E2E = os.path.join(TMP, "e2e")
HOME_E2E = os.path.join(E2E, "home")
os.makedirs(HOME_E2E)
CFG = os.path.join(E2E, "gitconfig")
open(CFG, "w").close()
ENV = {**os.environ, "HOME": HOME_E2E, "GIT_CONFIG_GLOBAL": CFG, "GIT_CONFIG_NOSYSTEM": "1", "PRUMO_SEM_DETECCAO": "1"}
for var in ("PRUMO_SO_PADROES", "GITHUB_ACTIONS", "GITHUB_EVENT_NAME", "NO_COLOR"):
    ENV.pop(var, None)
PROJ_E2E = os.path.join(E2E, "proj")
os.makedirs(PROJ_E2E)
subprocess.run(["git", "init", "-q", PROJ_E2E], env=ENV, check=True, capture_output=True)
ARGS_INSTALAR = ["--projeto", PROJ_E2E, "--runtimes", "claude,opencode", "--ignorar", "nao", "--versionar",
                 "nenhum", "--trava", "nao", "--sem-perguntas"]
primeira = rodar(ENV, os.path.join(ORIGEM, "instalar.py"), *ARGS_INSTALAR)
conferir("o preparo do projeto de ponta a ponta instalou", primeira.returncode == 0)


def uma_linha(texto):
    return " ".join(texto.split())


limpo = uma_linha(rodar(ENV, os.path.join(ORIGEM, "atualizar.py"), "--projeto", PROJ_E2E).stdout
                  + rodar(ENV, os.path.join(ORIGEM, "instalar.py"), *ARGS_INSTALAR).stdout)
conferir("projeto novo, sem marcador: nem o atualizar nem o instalar falam do servidor",
         MARCADOR not in limpo and "nunca foi preenchido" not in limpo)
escrever(os.path.join(PROJ_E2E, ".mcp.json"), COM_MARCADOR)
escrever(os.path.join(PROJ_E2E, "opencode.json"), COM_MARCADOR)
antes = {a: open(os.path.join(PROJ_E2E, a), "rb").read() for a in (".mcp.json", "opencode.json")}
saida_atualizar = uma_linha(rodar(ENV, os.path.join(ORIGEM, "atualizar.py"), "--projeto", PROJ_E2E).stdout)
saida_aplicar = uma_linha(rodar(ENV, os.path.join(ORIGEM, "atualizar.py"), "--projeto", PROJ_E2E, "--aplicar").stdout)
saida_instalar = uma_linha(rodar(ENV, os.path.join(ORIGEM, "instalar.py"), *ARGS_INSTALAR).stdout)
for arquivo in (".mcp.json", "opencode.json"):
    frase = FRASE % arquivo
    conferir(f"o atualizar (diagnostico) diz a frase do {arquivo}", frase in saida_atualizar)
    conferir(f"o atualizar --aplicar diz a frase do {arquivo}", frase in saida_aplicar)
    conferir(f"o 'Falta voce' do instalar traz a frase do {arquivo}",
             frase in saida_instalar.split("Falta você", 1)[-1])
conferir("depois do instalar e do atualizar --aplicar, os dois arquivos ficam como estavam",
         all(open(os.path.join(PROJ_E2E, a), "rb").read() == b for a, b in antes.items()))
for arquivo in (".mcp.json", "opencode.json"):
    escrever(os.path.join(PROJ_E2E, arquivo), PREENCHIDO)
preenchido = uma_linha(rodar(ENV, os.path.join(ORIGEM, "atualizar.py"), "--projeto", PROJ_E2E).stdout
                       + rodar(ENV, os.path.join(ORIGEM, "instalar.py"), *ARGS_INSTALAR).stdout)
conferir("servidor preenchido nos dois arquivos: nem o atualizar nem o instalar avisam",
         "nunca foi preenchido" not in preenchido)


# de ponta a ponta: o projeto instalado com o ambiente à parte só fica sem a pendencia com a seção colada
PROJ_AP = os.path.join(E2E, "aparte")
os.makedirs(PROJ_AP)
subprocess.run(["git", "init", "-q", PROJ_AP], env=ENV, check=True, capture_output=True)
# o ambiente à parte faz um commit próprio, e o ENV isolado não tem identidade
ENV_AP = dict(ENV, **{"GIT_%s_%s" % (p, c): "t@t" for p in ("AUTHOR", "COMMITTER") for c in ("NAME", "EMAIL")})
ARGS_AP = ["--projeto", PROJ_AP, "--runtimes", "claude,opencode", "--ambiente", "aparte", "--sem-perguntas"]
conferir("o preparo do projeto à parte instalou",
         rodar(ENV_AP, os.path.join(ORIGEM, "instalar.py"), *ARGS_AP).returncode == 0)


def simulado():
    return uma_linha(rodar(ENV_AP, os.path.join(ORIGEM, "instalar.py"), "--projeto", PROJ_AP, "--simular").stdout)


escrever(os.path.join(PROJ_AP, "CLAUDE.md"), "# Projeto\n")
conferir("à parte, sem a seção: o --simular mostra a pendencia", "escreva em CLAUDE.md " + SECAO in simulado())
escrever(os.path.join(PROJ_AP, "CLAUDE.md"), "# Projeto\n\n" + BLOCO)
com_a_secao = simulado()
conferir("com o bloco do Passo 8 colado, o --simular deixa de mostrar",
         SECAO not in com_a_secao and "spec/produto.md" in com_a_secao)


# de ponta a ponta: o OpenCode sem modelo escolhido funciona, sem lacuna e sem npm install
from instalador import modelos as modelos_oc  # noqa: E402

FALSO = os.path.join(E2E, "opencode-falso")
escrever(FALSO, "#!/bin/sh\necho p/principal\necho p/leve\necho p/pleno\necho p/outro\n")
os.chmod(FALSO, 0o755)
ENV_OC = dict(ENV, PRUMO_OPENCODE=FALSO)
AGENTES_OC = sorted(modelos_oc.AGENTES_POR_PAPEL["opencode"])


def projeto_oc(nome):
    pasta = os.path.join(E2E, nome)
    os.makedirs(pasta)
    subprocess.run(["git", "init", "-q", pasta], env=ENV, check=True, capture_output=True)
    return pasta


def instalar_oc(pasta, *extra):
    r = rodar(ENV_OC, os.path.join(ORIGEM, "instalar.py"), "--projeto", pasta, "--runtimes", "opencode", "--ignorar",
              "nao", "--versionar", "nenhum", "--trava", "nao", "--sem-perguntas", *extra)
    return r.returncode, r.stdout + r.stderr


def lidos(pasta):
    """Os agentes do OpenCode e o opencode.json do projeto, por caminho."""
    out = {}
    for rel in AGENTES_OC + ["opencode.json"]:
        caminho = os.path.join(pasta, rel)
        if os.path.isfile(caminho):
            with open(caminho, encoding="utf-8") as f:
                out[rel] = f.read()
    return out


def modelos_de(pasta):
    """{arquivo: modelo} só dos arquivos com linha ou chave de modelo."""
    out = {}
    for rel, texto in lidos(pasta).items():
        if rel == "opencode.json":
            dados = json.loads(texto)
            achados = (dados.get("model"), dados.get("small_model"),
                       ((dados.get("agent") or {}).get("explore") or {}).get("model"))
            if any(achados):
                out[rel] = achados
        elif modelos_oc.modelo_do_cabecalho(texto):
            out[rel] = modelos_oc.modelo_do_cabecalho(texto)
    return out


def sem_pedido(saida):
    texto = uma_linha(saida)
    return not any(t in texto for t in ("npm install", "modelo recomendado", "sem resposta", "<MODELO",
                                        "Escolher os modelos"))


def arvore(pasta):
    return sorted(os.path.join(r, n) for r, ds, ns in os.walk(pasta) if ".git" not in r.split(os.sep) for n in ns)


with open(os.path.join(ORIGEM, "pecas", "mcp", "opencode.json"), encoding="utf-8") as f:
    KIT_OC = json.load(f)
SEM_MODELO_OC = {k: v for k, v in KIT_OC.items() if k not in ("model", "small_model", "agent")}

NOVO_OC = projeto_oc("oc")
codigo, saida = instalar_oc(NOVO_OC, "--simular")
conferir("oc --simular: não escreve nada e não pede modelo nem npm install",
         codigo == 0 and arvore(NOVO_OC) == [] and sem_pedido(saida))
codigo, saida = instalar_oc(NOVO_OC)
feitos = lidos(NOVO_OC)
conferir("oc sem modelo: instala, sem lacuna e sem linha de modelo",
         codigo == 0 and len(feitos) >= 7 and modelos_de(NOVO_OC) == {}
         and not any("<MODELO_" in t for t in feitos.values()))
conferir("oc sem modelo: o opencode.json é o do kit sem as chaves de modelo, sem objeto vazio",
         json.loads(feitos.get("opencode.json", "{}")) == SEM_MODELO_OC)
conferir("oc sem modelo: o fim não pede modelo nem npm install", sem_pedido(saida))
codigo, saida = instalar_oc(NOVO_OC)
conferir("oc rodar de novo: nada muda e nada é pedido",
         codigo == 0 and lidos(NOVO_OC) == feitos and sem_pedido(saida) and "linha do modelo" not in saida)

codigo, saida = instalar_oc(NOVO_OC, "--etapa", "modelos", "--modelo", "opencode:leve=p/leve")
conferir("oc escolher o leve depois: a linha entra só nos arquivos do leve",
         codigo == 0 and modelos_de(NOVO_OC) == {".opencode/agents/mecanico.md": "p/leve",
                                                 "opencode.json": (None, "p/leve", None)})
leve = lidos(NOVO_OC)
instalar_oc(NOVO_OC, "--etapa", "modelos", "--modelo", "opencode:leve=p/leve")
conferir("oc a mesma escolha de novo não muda nada", lidos(NOVO_OC) == leve)
instalar_oc(NOVO_OC, "--etapa", "modelos", "--modelo", "opencode:leve=p/outro")
conferir("oc trocar o modelo já escolhido segue funcionando",
         modelos_de(NOVO_OC).get(".opencode/agents/mecanico.md") == "p/outro")
instalar_oc(NOVO_OC, "--etapa", "modelos", "--modelo", "opencode:principal=p/principal")
conferir("oc o principal depois: etapa, juiz-medio, model e explore; o pleno segue sem linha e sem lacuna",
         modelos_de(NOVO_OC) == {".opencode/agents/mecanico.md": "p/outro",
                                 ".opencode/agents/etapa.md": "p/principal",
                                 ".opencode/agents/juiz-medio.md": "p/principal",
                                 "opencode.json": ("p/principal", "p/outro", "p/principal")}
         and not any("<MODELO_" in t for t in lidos(NOVO_OC).values()))


def removidos(pasta):
    """O que o remover --simular diz que apaga, dentre os arquivos do OpenCode."""
    texto = rodar(ENV_OC, os.path.join(ORIGEM, "remover.py"), "--projeto", pasta, "--simular").stdout
    from instalador import remocao, respostas  # noqa: E402
    with open(os.path.join(ORIGEM, "maquina.json"), encoding="utf-8") as f:
        ctx = {"kit": ORIGEM, "proj": pasta, "manifesto": json.load(f), "mem": os.path.join(E2E, "mem"),
               "git": respostas.raiz_git(pasta)}
    acoes = remocao.planejar(ctx, {"spec": False, "memoria": False})[0]
    return texto, {a["destino"] for a in acoes if a["tipo"] == "apaga"}


_, apaga = removidos(NOVO_OC)
conferir("oc remover: os arquivos com e sem a linha são do kit", set(lidos(NOVO_OC)) <= apaga)
MEXIDO = os.path.join(NOVO_OC, ".opencode/agents/pleno.md")
original = lidos(NOVO_OC)[".opencode/agents/pleno.md"]
escrever(MEXIDO, original + "regra do projeto\n")
_, apaga = removidos(NOVO_OC)
conferir("oc remover: o agente editado pelo dev segue editado", ".opencode/agents/pleno.md" not in apaga)

os.remove(MEXIDO)
os.remove(os.path.join(NOVO_OC, ".opencode/agents/mecanico.md"))
r = rodar(ENV_OC, os.path.join(ORIGEM, "atualizar.py"), "--projeto", NOVO_OC, "--aplicar")
voltaram = lidos(NOVO_OC)
conferir("oc atualizar: a instância que volta vem sem lacuna, e com o modelo escolhido para o papel dela",
         ".opencode/agents/pleno.md" in voltaram and "<MODELO_" not in voltaram[".opencode/agents/pleno.md"]
         and voltaram[".opencode/agents/pleno.md"] == original
         and modelos_de(NOVO_OC).get(".opencode/agents/mecanico.md") == "p/outro")
_, apaga = removidos(NOVO_OC)
conferir("oc depois do atualizar, o remover os trata como do kit", set(voltaram) <= apaga)

VELHO_OC = projeto_oc("oc-velho")
instalar_oc(VELHO_OC)
for rel in AGENTES_OC:
    if os.path.isfile(os.path.join(VELHO_OC, rel)):
        with open(os.path.join(ORIGEM, "pecas", "opencode", "agents", os.path.basename(rel)), encoding="utf-8") as f:
            escrever(os.path.join(VELHO_OC, rel), f.read())
escrever(os.path.join(VELHO_OC, "opencode.json"), json.dumps(KIT_OC))
proprio = os.path.join(VELHO_OC, ".opencode/agents/pleno.md")
escrever(proprio, lidos(VELHO_OC)[".opencode/agents/pleno.md"].replace("<MODELO_PLENO>", "meu/modelo"))
codigo, saida = instalar_oc(VELHO_OC, "--etapa", "modelos")
conferir("oc projeto antigo com a lacuna: a etapa modelos a tira, e o modelo da pessoa fica",
         codigo == 0 and modelos_de(VELHO_OC) == {".opencode/agents/pleno.md": "meu/modelo"}
         and not any("<MODELO_" in t for t in lidos(VELHO_OC).values())
         and json.loads(lidos(VELHO_OC)["opencode.json"]) == SEM_MODELO_OC)

SO_MAQUINA = projeto_oc("oc-maquina")
instalar_oc(SO_MAQUINA, "--etapa", "maquina")
conferir("oc só a etapa maquina: os arquivos também não ficam com a lacuna",
         len(lidos(SO_MAQUINA)) >= 7 and not any("<MODELO_" in t for t in lidos(SO_MAQUINA).values()))

# As duas pendências do git dizem que a trava de commit para o commit que inclui o arquivo (AC-3603). A sonda tem o git
# isolado: a config global é um arquivo vazio, e a identidade fica só no repositório temporário.
escrever(os.path.join(TMP, "gitconfig"))


def repo_git(nome):
    pasta = os.path.join(TMP, nome)
    shutil.rmtree(pasta, ignore_errors=True)
    os.makedirs(pasta)
    git("-C", pasta, "init", "-q")
    git("-C", pasta, "config", "user.email", "prova@exemplo.invalid")
    git("-C", pasta, "config", "user.name", "prova")
    return pasta


TRAVA = "a trava de commit, ligada, recusa o commit que o leva"
pasta = repo_git("no-git")
escrever(os.path.join(pasta, ".claude/settings.local.json"), "{}\n")
git("-C", pasta, "add", "-f", ".claude/settings.local.json")
textos_git = [p["texto"] for p in pendencias.da_maquina_no_git(pasta)]
conferir("settings.local.json no git: a pendência diz que a trava de commit para",
         len(textos_git) == 1 and TRAVA in textos_git[0] and "git rm --cached .claude/settings.local.json" in textos_git[0])

pasta = repo_git("fora-do-gitignore")
escrever(os.path.join(pasta, ".claude/settings.local.json"), "{}\n")
escrever(os.path.join(pasta, ".claude/.gitignore"), "# o meu\nhooks/meu.log\n")
textos_disco = [p["texto"] for p in pendencias.da_maquina_no_git(pasta)]
conferir("settings.local.json fora do .claude/.gitignore: a pendência diz que a trava de commit para",
         len(textos_disco) == 1 and TRAVA in textos_disco[0] and "`settings.local.json` no `.claude/.gitignore`" in textos_disco[0])

shutil.rmtree(TMP, ignore_errors=True)
print(f"\n{total[0] - len(falhas)}/{total[0]} provas ok" + (f"; falharam: {', '.join(falhas)}" if falhas else ""))
sys.exit(1 if falhas else 0)
