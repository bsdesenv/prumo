"""As frases que o README e o terminal dizem igual: a primeira da tela Agora, a de cada espera, a de cada
acontecimento, a das horas, as contagens e o que cada tela responde.

Sai texto puro, sem Markdown e sem cor, e o que é lista sai em partes: quem destaca e monta é cada lado.
O gênero de ninguém se adivinha: as frases falam da pessoa pelo nome, sem "o" nem "a" antes dele.
"""
from datetime import datetime

from . import contrato

MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
COMANDO = "npx @bsdesenv/prumo painel"
INSTALAR = "npx @bsdesenv/prumo instalar"
# Do plano aberto mais adiantado ao que ainda se escreve: é a ordem em que aparecem.
ORDEM = ("em execução", "aprovado", "proposto", "rascunho")
SITUACAO = {
    "rascunho": "é um rascunho", "proposto": "espera o sim", "aprovado": "está aprovado",
    "em execução": "está em execução", "concluído": "está concluído", "arquivado": "foi arquivado",
}
ONDE = {"projeto": "no projeto", "maquina": "só neste computador", "aparte": "no repositório à parte", "": "não há"}
PARTES = {"spec": "Spec", "planos": "Planos", "agente": "Configuração do assistente", "instrucoes": "Instruções"}
# O que o resumo de um plano conta além das prontas: (estado, um, vários).
CONTADOS = (("andamento", "em andamento", "em andamento"), ("parada", "parada", "paradas"),
            ("", "sem estado que se leia", "sem estado que se leia"))
NIVEIS = (("leve", "Leve"), ("medio", "Médio"), ("forte", "Forte"))
DE_OUTRA = "gancho de outra ferramenta"  # o que se diz do gancho do git que não é do prumo
# Os arquivos da spec que o painel espera, e como a pessoa os chama.
DA_SPEC = (("spec/produto.md", "a descrição do produto"), ("spec/regras.md", "as regras"),
           ("spec/estado.md", "o estado do projeto"), ("spec/glossario.md", "o glossário"))


def plural(n, um, varios):
    return "%d %s" % (n, um if n == 1 else varios)


def lista(nomes):
    """Ana; Ana e Beto; Ana, Beto e Caio."""
    nomes = [n for n in nomes if n]
    if len(nomes) < 2:
        return "".join(nomes)
    return "%s e %s" % (", ".join(nomes[:-1]), nomes[-1])


def _data(hora):
    try:
        return datetime.fromisoformat(hora)
    except ValueError:
        return None


def dia(hora):
    """28 dez."""
    d = _data(hora)
    return "%d %s" % (d.day, MESES[d.month - 1]) if d else ""


def quando(hora):
    """28 dez, 17:40; só o dia quando não há hora. É sempre a data: o README pode ser lido amanhã."""
    d = _data(hora)
    if not d:
        return ""
    return dia(hora) if len(hora) == 10 else "%s, %02d:%02d" % (dia(hora), d.hour, d.minute)


def ha(hora, agora):
    """há 12 min, há 3 h, há 2 dias: para o terminal, que se lê na hora. O que foi neste minuto sai "há 1 min"."""
    a, b = _data(hora), _data(agora)
    if not a or not b or len(hora) == 10:
        return quando(hora)
    minutos = max(1, int((b - a).total_seconds() // 60))
    if minutos < 60:
        return "há %d min" % minutos
    return "há %d h" % (minutos // 60) if minutos < 48 * 60 else "há %d dias" % (minutos // 1440)


def _tarefa(retrato, plano, ident):
    for p in retrato["planos"]:
        if p["id"] == plano:
            return next((t for t in p["tarefas"] if t["id"] == ident), None)
    return None


def proxima(retrato):
    """A próxima tarefa pronta para começar: (plano, tarefa), ou None. O plano em execução vem antes do aprovado, e o
    que ainda espera o sim não tem próxima."""
    for p in sorted(retrato["planos"], key=lambda p: p["estado"] != "em execução"):
        if p["estado"] not in ("em execução", "aprovado"):
            continue
        prontas = {t["id"] for t in p["tarefas"] if t["estado"] == "concluida"}
        for t in p["tarefas"]:
            if t["estado"] == "pendente" and set(t["depende"]) <= prontas:
                return p, t
    return None


def agora(retrato):
    """A primeira frase do painel: quem está em qual tarefa, e o que espera por quem."""
    partes, pessoas = [], {}
    for a in retrato["agora"]:
        if not a["semNoticia"]:
            pessoas.setdefault(a["quem"], []).append(a)
    for quem, tarefas in list(pessoas.items())[:3]:
        if len(tarefas) > 1:
            partes.append("%s está em %d tarefas: %s." % (quem, len(tarefas), lista([a["tarefa"] for a in tarefas])))
        else:
            t = _tarefa(retrato, tarefas[0]["plano"], tarefas[0]["tarefa"])
            partes.append("%s está na %s, “%s”." % (quem, tarefas[0]["tarefa"], t["titulo"] if t else ""))
    if len(pessoas) > 3:
        partes.append("Mais %s." % plural(len(pessoas) - 3, "pessoa está trabalhando", "pessoas estão trabalhando"))
    if not pessoas:
        partes.append(_parado(retrato))
    por = {}
    for e in retrato["espera"]:
        por[e["por"]] = por.get(e["por"], 0) + 1
    if len(por) == 1:
        nome, n = next(iter(por.items()))
        partes.append("%s por %s." % (plural(n, "coisa espera", "coisas esperam"), nome or "resposta"))
    elif por:
        partes.append("%s por %s." % (plural(sum(por.values()), "coisa espera", "coisas esperam"), lista(list(por))))
    return " ".join(partes)


def _parado(retrato):
    """Ninguém está trabalhando, ao que se sabe: o que dizer sem inventar."""
    if not retrato["planos"]:
        return "Ainda não há plano neste projeto."
    calada = next((a for a in retrato["agora"]), None)
    if calada:
        return "Sem notícia da %s, com %s, desde %s." % (calada["tarefa"], calada["quem"], quando(calada["ultimo"]))
    seguinte = proxima(retrato)
    if seguinte:
        return "Nenhuma tarefa em andamento. A próxima é a %s, “%s”." % (seguinte[1]["id"], seguinte[1]["titulo"])
    if any(p["estado"] in contrato.ABERTOS for p in retrato["planos"]):
        return "Nenhuma tarefa em andamento."
    return "Nenhum plano aberto: %s." % plural(len(retrato["planos"]), "plano no histórico", "planos no histórico")


def espera(item):
    """Uma linha para cada coisa que espera por alguém."""
    titulo, por = item["titulo"], item["por"] or "alguém"
    frase = {
        "responder": "%s espera a resposta de %s: “%s”" % (item["de"] or "Uma pergunta", por, titulo),
        "aprovar": "O plano “%s” espera o sim de %s" % (titulo, por),
        "parada": "A %s, “%s”, parou e espera por %s" % (item["tarefa"], titulo, por),
        "conferir": "“%s” espera a conferência de %s" % (titulo, por),
    }[item["tipo"]]
    return "%s, desde %s." % (frase, quando(item["desde"])) if item["desde"] else frase + "."


def acontecimento(item):
    """O que aconteceu, sem dizer quem: a pessoa e a hora têm a coluna delas."""
    return {"commit": "%(texto)s", "tarefa": "%(tarefa)s concluída: “%(texto)s”", "comeco": "%(tarefa)s começou: “%(texto)s”",
            "plano": "Plano novo: “%(texto)s”", "mensagem": "Recado: “%(texto)s”"}[item["tipo"]] % item


def longe(item):
    """De quem trabalha em outra máquina só se vê o que foi enviado."""
    ultimo = "; o último envio é de %s" % quando(item["ultimo"]) if item["ultimo"] else ""
    return "O que está em andamento no computador de %s não se vê daqui%s." % (item["quem"], ultimo)


def um_por_pessoa(itens):
    """Para a tela Agora, que não separa por plano: um item do retrato["longe"] por pessoa, o do envio mais novo."""
    def instante(item):
        d = _data(item["ultimo"])
        return d.astimezone().timestamp() if d else 0

    pessoas = {}
    for x in itens:
        antes = pessoas.get(x["quem"].casefold())
        if not antes or instante(x) > instante(antes):
            pessoas[x["quem"].casefold()] = x
    return list(pessoas.values())


def valor(v):
    return "<0,01" if 0 < v < 0.005 else ("%.2f" % v).replace(".", ",")


def gasto(consumo):
    """O total medido e de que dias é; `consumo` tem ao menos um dia."""
    dias = consumo["dias"]
    total = valor(sum(d[n] for d in dias for n, _ in NIVEIS))
    primeiro, ultimo = dia(dias[0]["dia"]), dia(dias[-1]["dia"])
    de_quando = "de %s a %s" % (primeiro, ultimo) if len(dias) > 1 else "em " + primeiro
    return "Gasto %s: %s %s." % (de_quando, consumo["unidade"], total)


def abertos(retrato):
    """Os planos abertos, do mais adiantado ao que ainda se escreve."""
    return sorted((p for p in retrato["planos"] if p["estado"] in contrato.ABERTOS),
                  key=lambda p: ORDEM.index(p["estado"]))


def desde(formata, hora, antes="em "):
    """ "há 3 h", ou `antes` e a data, quando não há horas a contar. `formata` é como o lado diz uma hora."""
    dito = formata(hora)
    return dito if dito.startswith("há ") else antes + dito


def sinal(item, formata):
    """O que se sabe do agente que está com a tarefa, em partes. `item` é um do retrato["agora"]."""
    calado = "sem notícia " + desde(formata, item["ultimo"], "desde ") if item["ultimo"] else "sem notícia"
    return [x for x in ("com o agente " + item["agente"] if item["agente"] else "",
                        "pelos arquivos mudados" if item["fonte"] == "arquivos" else "",
                        calado if item["semNoticia"] else "") if x]


def prontas(tarefas):
    """Quantas tarefas estão prontas. Sem estado em nenhuma, o plano não traz essa conta, e zero seria invenção."""
    total = len(tarefas)
    if not total:
        return "sem tarefa que se leia"
    if not any(t["estado"] for t in tarefas):
        return "%s, e o plano não traz o estado %s" % (plural(total, "tarefa", "tarefas"),
                                                      "dela" if total == 1 else "delas")
    feitas = sum(t["estado"] == "concluida" for t in tarefas)
    return "%d de %d %s" % (feitas, total, "tarefa pronta" if total == 1 else "tarefas prontas")


def contagem(tarefas):
    """O resumo de um plano em partes: as prontas e, quando ele traz estado, o que anda, o que parou e o que não diz."""
    estados = [t["estado"] for t in tarefas]
    return [prontas(tarefas)] + [plural(estados.count(e), um, varios) for e, um, varios in CONTADOS
                                 if e in estados and any(estados)]


def falta_na_spec(retrato):
    """O que a spec ainda não tem e o que fazer para ter, numa frase; "" quando nada falta ou não se sabe. O arquivo
    que existe e não se lê não falta: está nos limites."""
    nao_lidos = {x["onde"] for x in retrato["limites"]}
    ha = nao_lidos | {d["arquivo"] for d in retrato["produto"]["documentos"]}
    faltam = [nome for arquivo, nome in DA_SPEC if arquivo not in ha]
    if not faltam or "spec" in nao_lidos:
        return ""
    if not retrato["projeto"]["kit"]:
        fazer = "rode " + INSTALAR
    elif "spec/produto.md" not in ha:  # é o que a instalação escreve por último
        fazer = "escreva ao assistente “continue a instalação do prumo”"
    else:
        fazer = "peça ao assistente que escreva"
    return "Este projeto ainda não tem %s: para ter, %s." % (lista(faltam), fazer)


def nao_leu(limites):
    """Um (onde, motivo, lugares) por motivo; com mais de um lugar, `onde` diz quantos são."""
    por_motivo = {}
    for x in limites:
        por_motivo.setdefault(x["texto"], []).append(x["onde"])
    return [(lugares[0] if len(lugares) == 1 else "Em %d lugares" % len(lugares), motivo, lugares)
            for motivo, lugares in por_motivo.items()]


def recados(retrato):
    """(os que ainda valem, os dos planos que já fecharam), cada lista na ordem em que se mostra. O recado de um
    plano que acabou é histórico, e não espera por ninguém."""
    fechados = {p["id"] for p in retrato["planos"] if p["estado"] not in contrato.ABERTOS}
    vivos = sorted((m for m in retrato["mensagens"] if m["plano"] not in fechados),
                   key=lambda m: (m["estado"] == "sem resposta", m["quando"]), reverse=True)
    antigos = sorted((m for m in retrato["mensagens"] if m["plano"] in fechados), key=lambda m: m["quando"],
                     reverse=True)
    return vivos, antigos


def para_quem(recado):
    return "todas as frentes" if recado["para"] == "todas" else recado["para"] or "não se sabe quem"


def resumo_dos_recados(retrato, vivos):
    """A resposta da tela Mensagens sobre os recados que ainda valem."""
    if vivos:
        sem = sum(m["estado"] == "sem resposta" for m in vivos)
        return "%s, %s sem resposta." % (plural(len(vivos), "recado", "recados"), sem or "nenhum")
    if any(len(p["frentes"]) > 1 for p in abertos(retrato)):
        return "Nenhum recado até agora."
    return "Não há com quem trocar recados: nenhum plano aberto é dividido entre pessoas."


def rodape(retrato):
    """De onde se leu e quando, e a última busca no servidor: uma linha em cada item."""
    projeto = retrato["projeto"]
    lido, onde = quando(retrato["lidoEm"]), projeto["lugar"]["planos"]
    partes = ("Lido em " + lido if lido else "Não se sabe quando foi lido",
              "branch " + projeto["branch"] if projeto["branch"] else "", "planos " + ONDE[onde] if onde else "")
    busca = "Sem servidor: só aparece o que há neste computador."
    if projeto["servidor"] or projeto["buscadoEm"]:
        busca = ("Última busca no servidor: %s." % quando(projeto["buscadoEm"]) if projeto["buscadoEm"]
                 else "Ainda não houve busca no servidor: só aparece o que já está neste computador.")
    return [x for x in (" · ".join(x for x in partes if x),
                        "Os planos foram lidos da pasta principal do projeto." if projeto["outraPasta"] else "",
                        busca, "Dados de exemplo." if retrato["exemplo"] else "") if x]


def assistentes(retrato):
    """Os que a tela Ambiente lista. Sem o prumo e sem nenhum ligado, nenhum: "desligado" pareceria defeito, e a
    primeira frase da tela já diz o que falta."""
    todos = retrato["ambiente"]["assistentes"]
    return todos if retrato["projeto"]["kit"] or any(x["ligado"] for x in todos) else []


def ambiente(retrato):
    """A primeira frase da tela Ambiente."""
    a = retrato["ambiente"]
    ligados = [x["nome"] for x in a["assistentes"] if x["ligado"]]
    if ligados:
        frase = "%s %s neste projeto." % (lista(ligados), "ligado" if len(ligados) == 1 else "ligados")
    elif not retrato["projeto"]["kit"]:
        frase = "O prumo não está instalado neste projeto. O primeiro passo: %s." % INSTALAR
    else:
        frase = "Não se achou assistente ligado neste projeto."
    if a["atencao"]:
        frase += " %s atenção." % plural(len(a["atencao"]), "ponto pede", "pontos pedem")
    return frase


def ganchos_do_git(git):
    """O estado dos ganchos do prumo no git, sem desmentir o que a tela pede atenção no alto."""
    if git["ligados"] is None:
        return "Não se sabe se os ganchos do git estão ligados."
    if git["ligados"]:
        return "Os ganchos do git estão ligados."
    if git["ganchos"] and all(x["faz"] == DE_OUTRA for x in git["ganchos"]):
        return "Os ganchos do git são de outra ferramenta: os do prumo não rodam."
    return "Os ganchos do git do prumo não rodam neste projeto."
