"""Prova instalador/pendencias.py: cada linha da tabela 4.7 que e do modulo, uma por cenario.

Kit e projeto falsos em pasta temporaria; deduzir() so le. Sai 1 se alguma prova falhou.
"""
import importlib.util
import json
import os
import shutil
import sys
import tempfile

ORIGEM = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ORIGEM)
from instalador import pendencias  # noqa: E402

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
         "lacunas": ["<CAMINHO_ABSOLUTO_ARTISAN>", "<MODELO_PRINCIPAL>", "<MODELO_LEVE>"]},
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

# custo ligado sem a tabela de preço: o medidor não compara custo, e nada cobrava o arquivo
novo()
PRECOS = os.path.join(PROJ, ".claude/precos.json")
os.remove(PRECOS)
r = com(deduzir(), "agente", ".claude/precos.json")
conferir("custo ligado sem precos.json: pendência do agente, que diz o que escrever",
         len(r) == 1 and "ausente" in r[0]["texto"] and "preço de cada modelo" in r[0]["texto"])
conferir("custo desligado: sem a cobrança do precos.json",
         com(deduzir({"opcionais.custo": False}), onde=".claude/precos.json") == [])
conferir("sem claude: sem a cobrança do precos.json",
         com(deduzir({"runtimes": ["opencode"]}), onde=".claude/precos.json") == [])
for conteudo, motivo in (("{", "ilegível"), ('{"modelos": {}}', "fora do formato"),
                         ('{"gravacao": {"5m": 1.25, "1h": 2}, "modelos": {}}', "sem modelo"),
                         ('{"gravacao": {"5m": 1.25, "1h": 2}, "modelos": []}', "sem modelo")):
    escrever(PRECOS, conteudo)
    r = com(deduzir(), "agente", ".claude/precos.json")
    conferir(f"precos.json {motivo} ({conteudo}): a mesma pendência, com o motivo",
             len(r) == 1 and motivo in r[0]["texto"])
_spec = importlib.util.spec_from_file_location("instalar_kit", os.path.join(ORIGEM, "instalar.py"))
instalar_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(instalar_mod)
conferir("o fim do instalar aponta o roteiro precos-ausente",
         instalar_mod.dica_pendencias(com(deduzir(), onde=".claude/precos.json")).endswith(" precos-ausente"))
escrever(PRECOS, PRECOS_OK)
conferir("precos.json escrito: some", com(deduzir(), onde=".claude/precos.json") == [] and deduzir() == [])

# dependencia do opencode
novo()
escrever(os.path.join(PROJ, ".opencode/agents/pleno.md"), "pronto\n")
escrever(os.path.join(PROJ, "AGENTS.md"))
conferir("opencode sem node_modules", len(com(deduzir(OC), "opencode", ".opencode/node_modules")) == 1)
os.makedirs(os.path.join(PROJ, ".opencode/node_modules"))
conferir("opencode com node_modules: some", deduzir(OC) == [])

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

# lacuna de modelo: a pendência aponta para o comando do instalar, nunca para a mão
novo()
os.makedirs(os.path.join(PROJ, ".opencode/node_modules"))
escrever(os.path.join(PROJ, "opencode.json"), '{"model": "<MODELO_PRINCIPAL>"}\n')
r = com(deduzir(OC), "modelo", texto="--etapa modelos")
conferir("modelo do opencode sem resposta: a pendência traz o comando do papel",
         len(r) == 1 and "--modelo opencode:principal=ID" in r[0]["texto"]
         and r[0]["onde"] == "opencode.json:1")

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

shutil.rmtree(TMP, ignore_errors=True)
print(f"\n{total[0] - len(falhas)}/{total[0]} provas ok" + (f"; falharam: {', '.join(falhas)}" if falhas else ""))
sys.exit(1 if falhas else 0)
