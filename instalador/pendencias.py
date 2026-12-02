"""Pendencias deduzidas do estado do projeto, as que nao sao de git (tabela 4.7 do plano).

deduzir(ctx, acoes) so le: nao escreve nada e nao guarda progresso. Progresso guardado fica
velho e mente quando alguem mexe a mao; o estado do projeto e a unica fonte.

ctx: {"kit", "proj", "manifesto", "respostas", "git", "mem"} (forma do respostas.py).
acoes: as acoes planejadas; so as "copia" entram, para o --simular achar a lacuna na origem.
Devolve [{"categoria", "onde", "texto"}], onde = "arquivo:linha", caminho ou None. A categoria
diz, em palavra de quem usa, de quem é o trabalho: agente, memória, modelo, módulo, sobra.

Como cada pendencia sai do estado:
- sobra: o arquivo de opcional desligado (resposta False) ou de runtime que saiu da lista, ainda
  no projeto. Com runtimes ainda sem resposta (None) nao se acusa sobra de runtime: nao ha
  decisao contra a qual comparar.
- opcional ligado sem o trabalho do agente: release sem hooks/pre-push; navegador, com claude,
  sem .claude/skills/*-qa/SKILL.md.
- lacuna de modelo (<MODELO_PRINCIPAL>, <MODELO_LEVE>, <MODELO_PLENO>): uma pendencia por papel e runtime, com o comando do instalar que responde e
  grava; quem grava e o instalador, nunca a IA.
"""
import glob
import os

from instalador import modelos as modelos_mod
from instalador import problemas as problemas_mod
from instalador.respostas import ler_kit_json, OPC

RUNTIMES = ("claude", "opencode")
SOBRA_FLAG = "--opcional {c}=sim"
# o marcador de modelo, e o papel que ele pede; a origem do runtime vem do sinal da instancia
MARCADOR_MODELO = {"<MODELO_PRINCIPAL>": "principal", "<MODELO_LEVE>": "leve",
                   "<MODELO_PLENO>": "pleno"}


def _ler(caminho):
    try:
        with open(caminho, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return None


def _vale(item, runtimes, valor):
    """O item do manifesto vale neste projeto: sinal presente, opcional e requer nao desligados."""
    sinal = item.get("sinal")
    if sinal in RUNTIMES and sinal not in runtimes:
        return False
    if item.get("opcional") and valor.get(OPC + item["opcional"]) is False:
        return False
    req = item.get("requer") or []
    return not (req and all(valor.get(OPC + k) is False for k in req))


def _caminho(item, ctx):
    d = item["destino"]
    if d.startswith("$MEM/"):
        return os.path.join(ctx["mem"], d[5:])
    return os.path.join(ctx["proj"], d)



def _lacuna(inst, ctx, copias):
    """(onde, achados) da primeira linha com marcador, ou None. Sem o destino, usa a origem da copia."""
    destino = inst["destino"]
    caminho = os.path.join(ctx["proj"], destino)
    texto = _ler(caminho) if os.path.exists(caminho) else None
    if texto is None and destino in copias:
        texto = _ler(os.path.join(ctx["kit"], copias[destino]))
    if texto is None:
        return None
    marcadores = list(inst.get("lacunas", []))
    primeira, achados = None, []
    for n, linha in enumerate(texto.splitlines(), 1):
        for m in marcadores:
            if m in linha:
                primeira = primeira or n
                if m not in achados:
                    achados.append(m)
    if primeira is None:
        return None
    return f"{destino}:{primeira}", achados


def deduzir(ctx, acoes):
    proj, mem, man = ctx["proj"], ctx["mem"], ctx["manifesto"]
    valor = ctx["respostas"]["valor"]
    origem = ctx["respostas"]["origem"]
    rts = valor.get("runtimes")
    runtimes = rts or []
    out = []

    def add(categoria, onde, texto):
        out.append({"categoria": categoria, "onde": onde, "texto": texto})

    def existe(rel):
        return os.path.exists(os.path.join(proj, rel))

    if isinstance(ler_kit_json(proj).get("anterior"), list):
        add("kit", "spec/_fontes/kit.json",
            "o projeto já tinha material de IA antes do kit: redistribua o que há em anterior "
            "e rode de novo com --anterior resolvido")

    # julgamento: o arquivo que o agente escreve e ainda falta; a frase do fim leva o agente ao roteiro
    julgamento = [("spec/produto.md", True), ("spec/_fontes/review.md", True), ("CLAUDE.md", True),
                  ("AGENTS.md", "opencode" in runtimes), ("spec/_IAdoc/AMBIENTE-IA.md", True)]
    for rel, vale in julgamento:
        if vale and not existe(rel):
            add("agente", rel, f"escreva {rel} com o que é do projeto")
    if "claude" in runtimes:
        for nome in ("spec-e-a-fonte-de-verdade.md", "MEMORY.md"):
            if not os.path.exists(os.path.join(mem, nome)):
                add("memória", os.path.join(mem, nome), f"escreva {nome} na memória do projeto")

    # lacuna: só nas instâncias que valem para este projeto
    copias = {a["destino"]: a["origem"] for a in acoes if a.get("tipo") == "copia"}
    modelo_pendente = {}
    for inst in man.get("instancias", []):
        if not _vale(inst, runtimes, valor):
            continue
        achou = _lacuna(inst, ctx, copias)
        if not achou:
            continue
        onde, achados = achou
        nomes = [m for m in achados if m not in MARCADOR_MODELO]
        if nomes:
            add("agente", onde, "preencha " + ", ".join(nomes) + " com o que é do projeto")
        sinal = inst.get("sinal")
        if sinal in RUNTIMES:
            for m in achados:
                papel = MARCADOR_MODELO.get(m)
                if papel:
                    modelo_pendente.setdefault((sinal, papel), onde)
    for (sinal, papel), onde in modelo_pendente.items():
        add("modelo", onde, "modelo %s do %s sem resposta: rode %s instalar --etapa modelos "
                       "--modelo %s:%s=ID" % (papel, sinal, problemas_mod.NPX, sinal, papel))

    for chave in man.get("opcionais", {}):
        if origem.get(OPC + chave) == "pendente":
            desc = man["opcionais"][chave].get("descricao", "")
            add("módulo", None, f"decida o opcional {chave} ({desc}): rode com --opcional {chave}=sim ou {chave}=nao")

    if valor.get(OPC + "release") is True and not existe("spec/_fontes/hooks/pre-push"):
        add("módulo", "spec/_fontes/hooks/pre-push", "release ligado: instale o pre-push")
    if valor.get(OPC + "navegador") is True and "claude" in runtimes \
            and not glob.glob(os.path.join(proj, ".claude", "skills", "*-qa", "SKILL.md")):
        add("agente", ".claude/skills/", "navegador ligado: escreva a skill de QA .claude/skills/<projeto>-qa/SKILL.md")

    if "opencode" in runtimes and not os.path.isdir(os.path.join(proj, ".opencode", "node_modules")):
        add("opencode", ".opencode/node_modules", "rode npm install em .opencode (dependência do plugin do OpenCode)")

    # sobra: o que a resposta desligou e ainda está no projeto
    for item in list(man.get("pecas", [])) + list(man.get("instancias", [])):
        caminho = _caminho(item, ctx)
        if not os.path.lexists(caminho):
            continue
        chave = item.get("opcional")
        req = item.get("requer") or []
        if req and all(valor.get(OPC + k) is False for k in req):
            add("sobra", caminho, f"{item['destino']} é dos módulos {', '.join(req)}, desligados: "
                              f"apague o arquivo ou religue um deles")
        elif chave and valor.get(OPC + chave) is False:
            add("sobra", caminho, f"{item['destino']} é do opcional {chave}, desligado: apague o arquivo "
                              f"ou religue com {SOBRA_FLAG.format(c=chave)}")
        elif rts is not None and item.get("sinal") in RUNTIMES and item["sinal"] not in runtimes:
            add("sobra", caminho, f"{item['destino']} é do runtime {item['sinal']}, fora de --runtimes: "
                              f"apague o arquivo ou inclua {item['sinal']} em --runtimes")
    return out
