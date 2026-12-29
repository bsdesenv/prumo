"""As frases que o README e o terminal dizem igual: a primeira da tela Agora, a de cada espera, a de cada
acontecimento e a das horas.

O gênero de ninguém se adivinha: as frases falam da pessoa pelo nome, sem "o" nem "a" antes dele.
"""
from datetime import datetime

from . import contrato

MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()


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
    """há 12 min, há 3 h, há 2 dias: para o terminal, que se lê na hora."""
    a, b = _data(hora), _data(agora)
    if not a or not b or len(hora) == 10:
        return quando(hora)
    minutos = max(0, int((b - a).total_seconds() // 60))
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
