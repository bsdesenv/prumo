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
  sem .claude/skills/*-qa/SKILL.md; custo, com claude, sem um .claude/precos.json que o medidor leia
  (o atualizar cobra o mesmo, por precos_pendente).
- lacuna de modelo (<MODELO_PRINCIPAL>, <MODELO_LEVE>, <MODELO_PLENO>): uma pendencia por papel e runtime, com o comando do instalar que responde e
  grava; quem grava e o instalador, nunca a IA.
- servidor: o marcador que uma versao velha do kit instalou e ainda esta no .mcp.json ou no opencode.json do
  projeto (chave lacunas_aposentadas do manifesto); e passo do dev, o kit nao mexe no arquivo.
"""
import glob
import json
import os

from instalador import modelos as modelos_mod
from instalador import problemas as problemas_mod
from instalador.respostas import ler_kit_json, OPC

RUNTIMES = ("claude", "opencode")
SOBRA_FLAG = "--opcional {c}=sim"
# o marcador de modelo, e o papel que ele pede; a origem do runtime vem do sinal da instancia
MARCADOR_MODELO = {"<MODELO_PRINCIPAL>": "principal", "<MODELO_LEVE>": "leve",
                   "<MODELO_PLENO>": "pleno"}
PRECOS = ".claude/precos.json"


def precos_invalido(proj):
    """Por que o .claude/precos.json não dá preço a modelo nenhum, ou None quando dá. A régua é a do
    medidor (carregar_precos): JSON com os multiplicadores da gravação e um objeto modelos."""
    try:
        with open(os.path.join(proj, PRECOS), encoding="utf-8") as f:
            dados = json.load(f)
    except FileNotFoundError:
        return "ausente"
    except (OSError, ValueError):
        return "ilegível"
    try:
        float(dados["gravacao"]["5m"])
        float(dados["gravacao"]["1h"])
        modelos = dados["modelos"]
    except (KeyError, TypeError, ValueError):
        return "fora do formato"
    if not isinstance(modelos, dict) or not modelos:
        return "sem modelo nenhum"
    return None


def precos_pendente(proj):
    """A pendência do precos.json, ou None. Quem chama decide se o custo vale ali: o instalar pela
    resposta, o atualizar pelo medidor no projeto. Sem a tabela, o medidor não compara custo."""
    motivo = precos_invalido(proj)
    if motivo is None:
        return None
    return {"categoria": "agente", "onde": PRECOS,
            "texto": "%s, com o custo ligado; escreva o preço de cada modelo pela página do provedor, "
                     "na seção 0 da skill consumo" % motivo}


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


def lacunas_aposentadas(manifesto, proj):
    """Uma pendência (categoria servidor) por arquivo do projeto que ainda traz um marcador que uma versão
    velha do kit instalou. A chave lacunas_aposentadas do manifesto guarda o marcador, os arquivos onde
    procurá-lo, o nome da entrada, a frase (com {destino}, {entrada} e {marcador}) e, opcional, o rótulo com que o
    atualizar a imprime (o padrão é "servidor"). O kit não mexe no arquivo:
    quem decide é o dev. A entrada malformada não conta, e o arquivo ilegível ou sem o marcador fica de fora."""
    declaradas = (manifesto or {}).get("lacunas_aposentadas")
    out = []
    for dado in declaradas if isinstance(declaradas, list) else []:
        if not isinstance(dado, dict) or not all(isinstance(dado.get(k), str) for k in ("marcador", "entrada", "frase")) \
                or not isinstance(dado.get("arquivos"), list):
            continue
        for destino in dado["arquivos"]:
            texto = _ler(os.path.join(proj, destino)) if isinstance(destino, str) else None
            if texto is not None and dado["marcador"] in texto:
                out.append({"categoria": "servidor", "onde": destino,
                            "rotulo": dado["rotulo"] if isinstance(dado.get("rotulo"), str) else "servidor",
                            "texto": dado["frase"].format(destino=destino, entrada=dado["entrada"],
                                                          marcador=dado["marcador"])})
    return out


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

    out.extend(lacunas_aposentadas(man, proj))

    for chave in man.get("opcionais", {}):
        if origem.get(OPC + chave) == "pendente":
            desc = man["opcionais"][chave].get("descricao", "")
            add("módulo", None, f"decida o opcional {chave} ({desc}): rode com --opcional {chave}=sim ou {chave}=nao")

    if valor.get(OPC + "release") is True and not existe("spec/_fontes/hooks/pre-push"):
        add("módulo", "spec/_fontes/hooks/pre-push", "release ligado: instale o pre-push")
    if valor.get(OPC + "navegador") is True and "claude" in runtimes \
            and not glob.glob(os.path.join(proj, ".claude", "skills", "*-qa", "SKILL.md")):
        add("agente", ".claude/skills/", "navegador ligado: escreva a skill de QA .claude/skills/<projeto>-qa/SKILL.md")
    if valor.get(OPC + "custo") is True and "claude" in runtimes:
        precos = precos_pendente(proj)
        if precos:
            out.append(precos)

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
