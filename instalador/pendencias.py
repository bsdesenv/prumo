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
- lacuna de modelo do Claude Code (<MODELO_PRINCIPAL>, <MODELO_LEVE>, <MODELO_PLENO>): uma pendencia por papel,
  com o comando do instalar que responde e grava; quem grava e o instalador, nunca a IA. No OpenCode a lacuna
  não é pendência: a etapa modelos a tira, e sem modelo escolhido ele usa o que a pessoa já usa.
- servidor: o marcador que uma versao velha do kit instalou e ainda esta no .mcp.json ou no opencode.json do
  projeto (chave lacunas_aposentadas do manifesto); e passo do dev, o kit nao mexe no arquivo.
- git: o .claude/settings.local.json (de cada pessoa) já no git, ou fora do .claude/.gitignore do projeto (da_maquina_no_git):
  o comando ou a linha, num repositório git; e passo do dev.
"""
import glob
import os
import re

from instalador import modelos as modelos_mod
from instalador.ambiente import sobreposto as sobreposto_mod
from instalador import problemas as problemas_mod
from instalador.passos_ambiente import ha_aparte
from instalador.respostas import descricao_do_extra, ler_kit_json, OPC
from instalador.respostas import git as _git

RUNTIMES = ("claude", "opencode")
SOBRA_FLAG = "--opcional {c}=sim"
# o marcador de modelo, e o papel que ele pede; a origem do runtime vem do sinal da instancia
MARCADOR_MODELO = {"<MODELO_PRINCIPAL>": "principal", "<MODELO_LEVE>": "leve",
                   "<MODELO_PLENO>": "pleno"}
# o marcador da lista de guarda: quem o responde é o --somar, e a pendência diz o comando em vez de mandar preencher à mão
MARCADOR_LISTA = "__O_QUE_O_PROJETO_USA__"
# o sinal da seção do ambiente à parte: o receber, pelo npx ou pelo ambiente.py do kit clonado
RECEBE_AMBIENTE = re.compile(r"""ambiente(\.py["']?)?\s+receber""")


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


SETTINGS_LOCAL = ".claude/settings.local.json"
CLAUDE_GITIGNORE = ".claude/.gitignore"


def da_maquina_no_git(proj):
    """A pendência git do que é desta máquina: o .claude/settings.local.json já no git, ou que o
    .claude/.gitignore do projeto não cobre. Só num repositório git. Sem o .claude/.gitignore, cala: o kit o traz
    na instalação ou no atualizar --aplicar. Devolve o formato de lacunas_aposentadas, com o rótulo git."""
    if _git(proj, "rev-parse", "--is-inside-work-tree")[0] != 0:
        return []
    if _git(proj, "ls-files", "--", SETTINGS_LOCAL)[1]:
        texto = ("O `.claude/settings.local.json` está no git, e é de cada pessoa: a trava de commit, ligada, recusa "
                 "o commit que o leva. Rode `git rm --cached .claude/settings.local.json` e faça o commit. O seu "
                 "continua no disco. Avise a equipe: o próximo `git pull` tira o arquivo dos outros, e quem mexeu no "
                 "dele guarda uma cópia antes.")
    elif os.path.exists(os.path.join(proj, SETTINGS_LOCAL)) \
            and os.path.exists(os.path.join(proj, CLAUDE_GITIGNORE)) \
            and _git(proj, "check-ignore", "-q", "--", SETTINGS_LOCAL)[0] == 1:
        texto = ("O `.claude/settings.local.json` é de cada pessoa e iria no próximo `git add -A`, e a trava de "
                 "commit, ligada, recusa o commit que o leva: ponha a linha `settings.local.json` no "
                 "`.claude/.gitignore`.")
    else:
        return []
    return [{"categoria": "git", "onde": SETTINGS_LOCAL, "rotulo": "git", "texto": texto}]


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
    instrucao = "CLAUDE.md" if existe("CLAUDE.md") else "AGENTS.md"
    texto = _ler(os.path.join(proj, instrucao)) if ha_aparte(valor.get("destinos") or {}) else None
    if texto is not None and not RECEBE_AMBIENTE.search(texto):
        add("agente", instrucao, f"escreva em {instrucao} a seção do ambiente à parte (Passo 8)")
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
        if MARCADOR_LISTA in nomes:
            nomes.remove(MARCADOR_LISTA)
            add("agente", onde, "responda o que o projeto usa em cada assunto da lista de guarda: rode "
                                "`python3 .claude/hooks/guarda/guarda.py --conferir`, que diz o que procurar e como somar")
        if nomes:
            add("agente", onde, "preencha " + ", ".join(nomes) + " com o que é do projeto")
        if inst.get("sinal") == "claude":
            for m in achados:
                papel = MARCADOR_MODELO.get(m)
                if papel:
                    modelo_pendente.setdefault(papel, onde)
    for papel in modelos_mod.ESCADA["claude"]:
        if papel not in modelo_pendente:
            continue
        degrau = modelos_mod.nome_degrau("claude", papel)
        nome = degrau if degrau == papel else "%s (%s)" % (degrau, papel)
        add("modelo", modelo_pendente[papel], "modelo %s do claude sem resposta: rode %s instalar --etapa modelos "
                       "--modelo claude:%s=ID" % (nome, problemas_mod.NPX, papel))

    out.extend(lacunas_aposentadas(man, proj))
    out.extend(da_maquina_no_git(proj))

    for chave in man.get("opcionais", {}):
        if origem.get(OPC + chave) == "pendente":
            desc = descricao_do_extra(man["opcionais"][chave], runtimes)
            add("módulo", None, f"decida o opcional {chave} ({desc}): rode com --opcional {chave}=sim ou {chave}=nao")

    if valor.get(OPC + "release") is True and not existe("spec/_fontes/hooks/pre-push"):
        add("módulo", "spec/_fontes/hooks/pre-push", "release ligado: instale o pre-push")
    if valor.get(OPC + "navegador") is True and "claude" in runtimes \
            and not glob.glob(os.path.join(proj, ".claude", "skills", "*-qa", "SKILL.md")):
        add("agente", ".claude/skills/", "navegador ligado: escreva a skill de QA .claude/skills/<projeto>-qa/SKILL.md")

    def dica(item):
        """A frase que manda apagar o arquivo do ambiente, quando ele está no índice dele; '' fora disso."""
        gitdir = sobreposto_mod.ligado(proj)
        d = sobreposto_mod.dica_de_apagar(item["destino"], proj, gitdir) if gitdir else ""
        return "." + d if d else ""

    # sobra: o que a resposta desligou e ainda está no projeto
    for item in list(man.get("pecas", [])) + list(man.get("instancias", [])):
        caminho = _caminho(item, ctx)
        if not os.path.lexists(caminho):
            continue
        chave = item.get("opcional")
        req = item.get("requer") or []
        if req and all(valor.get(OPC + k) is False for k in req):
            add("sobra", caminho, f"{item['destino']} é dos módulos {', '.join(req)}, desligados: "
                              f"apague o arquivo ou religue um deles" + dica(item))
        elif chave and valor.get(OPC + chave) is False:
            add("sobra", caminho, f"{item['destino']} é do opcional {chave}, desligado: apague o arquivo "
                              f"ou religue com {SOBRA_FLAG.format(c=chave)}" + dica(item))
        elif rts is not None and item.get("sinal") in RUNTIMES and item["sinal"] not in runtimes:
            add("sobra", caminho, f"{item['destino']} é do runtime {item['sinal']}, fora de --runtimes: "
                              f"apague o arquivo ou inclua {item['sinal']} em --runtimes" + dica(item))
    return out
