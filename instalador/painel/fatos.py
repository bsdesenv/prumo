"""Os fatos desta máquina, uma linha de JSON por fato, e quem está em qual tarefa agora.

Um fato é "comeca" (a tarefa foi entregue a um agente) ou "muda" (a leitura viu o estado dela mudar). O arquivo só
cresce. O "muda" sem `quando` é o estado visto pela primeira vez: serve para comparar, e não diz hora nenhuma.
Nenhum campo aceita texto livre, e nada aqui lança: o que não se pôde gravar ou ler fica de fora.
"""
import glob
import json
import os
import re
import time
from datetime import datetime, timedelta

from . import contrato

SEM_NOTICIA = timedelta(hours=2)
CAMPOS = ("tipo", "quando", "plano", "tarefa", "agente", "estado")
FIM = ("concluida", "parada")
TAREFA = re.compile(r"T-[0-9]{1,9}[a-z]?")
# Nome de plano ou de agente: pedaços curtos ligados por traço, ponto e afins. Uma chave é um pedaço comprido e uma
# frase tem espaço, e nenhuma das duas passa.
NOME = re.compile(r"(?:[^\W_]{1,28}(?:[-_.:]+[^\W_]{1,28})*)?")
ILEGIVEL = {"onde": "registro desta máquina",
            "texto": "O registro do que os agentes começaram não pôde ser lido: o que está andando pode faltar."}


def _vale(fato):
    if not isinstance(fato, dict) or set(fato) != set(CAMPOS) or not all(isinstance(v, str) for v in fato.values()):
        return False
    muda, quando = fato["tipo"] == "muda", fato["quando"]
    if muda:
        if not (fato["plano"] and fato["estado"]):
            return False
    elif fato["tipo"] != "comeca":
        return False
    return (fato["estado"] in contrato.ESTADOS_TAREFA and bool(TAREFA.fullmatch(fato["tarefa"]))
            and all(len(fato[c]) <= 120 and NOME.fullmatch(fato[c]) for c in ("plano", "agente"))
            and contrato.HORA.aceita(quando) and (len(quando) > 10 or (muda and not quando)))


def _somar(lugar, fato):
    """Uma escrita só, no fim do arquivo: dois agentes ao mesmo tempo não se misturam."""
    if not lugar.fatos or not _vale(fato):
        return False
    linha = (json.dumps(fato, separators=(",", ":")) + "\n").encode("ascii")
    try:
        os.makedirs(os.path.dirname(lugar.fatos), exist_ok=True)
        arquivo = os.open(lugar.fatos, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o666)
        try:
            return os.write(arquivo, linha) == len(linha)
        finally:
            os.close(arquivo)
    except OSError:
        return False


def anotar(lugar, tipo, tarefa, plano="", agente="", estado="", quando=""):
    """Soma um fato; sem `quando`, é agora. Devolve se gravou: o que foge do formato é recusado."""
    quando = contrato.hora(quando or time.time())
    return bool(quando) and _somar(lugar, dict(zip(CAMPOS, (tipo, quando, plano, tarefa, agente, estado))))


def ler(lugar):
    """Os fatos, na ordem em que foram somados. A linha quebrada ou fora do formato se pula."""
    if not lugar.fatos:
        return []
    try:
        with open(lugar.fatos, encoding="utf-8", errors="replace") as f:
            linhas = f.read().split("\n")
    except FileNotFoundError:
        return []
    except OSError:
        if ILEGIVEL not in lugar.limites:
            lugar.limites.append(dict(ILEGIVEL))
        return []
    fatos = []
    for linha in linhas:
        try:
            # a escrita interrompida deixa a linha sem o fim, e o fato seguinte vem colado nela
            fato = json.loads(linha[max(linha.rfind('{"tipo":'), 0):])
        except (ValueError, RecursionError):
            continue
        if _vale(fato):
            fatos.append(fato)
    return fatos


def assumidas(lugar):
    """{(plano, frente, nome sem caixa)} das frentes que as pastas de trabalho deste computador têm registradas pelo
    frentes.sh; a frente é None no plano de um dev. O registro que não se lê fica de fora."""
    achadas = set()
    if not lugar.comum:
        return achadas
    comum = glob.escape(lugar.comum)
    for padrao in (("prumo-frente",), ("worktrees", "*", "prumo-frente")):
        for arquivo in glob.glob(os.path.join(comum, *padrao)):
            try:
                with open(arquivo, encoding="utf-8") as f:
                    campos = dict(re.findall(r"(?m)^(\w+):[ \t]*(.*?)[ \t\r]*$", f.read()))
            except (OSError, ValueError):
                continue
            plano = os.path.splitext(os.path.basename(campos.get("plano", "")))[0]
            n = campos.get("frente", "")[len(plano) + 1:]
            achadas.add((plano, int(n) if n.isdigit() else None, campos.get("dev", "").casefold()))
    return achadas


def _salvo(lugar, arquivo):
    try:
        return contrato.hora(os.path.getmtime(os.path.join(lugar.principal, arquivo)))
    except OSError:
        return ""


def notar_mudancas(lugar, planos):
    """Anota cada estado de tarefa diferente do último visto, com a hora em que o arquivo do plano foi salvo. O da
    primeira vez se guarda sem hora: não se sabe quando ele mudou. Duas pastas de trabalho dividem o registro e podem ter
    a mesma tarefa em estados diferentes: a mudança que já está nele não se soma de novo a cada leitura."""
    if not lugar.fatos:
        return
    mudas = [f for f in ler(lugar) if f["tipo"] == "muda"]
    visto = {(f["plano"], f["tarefa"]): f["estado"] for f in mudas}
    anotadas = {(f["plano"], f["tarefa"], f["estado"], f["quando"]) for f in mudas}
    for plano in planos:
        salvo = _salvo(lugar, plano["arquivo"])
        for tarefa in plano["tarefas"]:
            antes, estado = visto.get((plano["id"], tarefa["id"])), tarefa["estado"]
            quando = salvo if antes else ""
            if estado and estado != antes and (plano["id"], tarefa["id"], estado, quando) not in anotadas:
                _somar(lugar, dict(zip(CAMPOS, ("muda", quando, plano["id"], tarefa["id"], "", estado))))


def _entregues(planos, fatos):
    """{(plano, tarefa): (plano, tarefa, começo)} do que foi entregue a um agente e não acabou. O fato sem o plano
    é da tarefa que só um plano aberto tem; na dúvida, de nenhum."""
    abertos = [p for p in planos if p["estado"] not in ("concluído", "arquivado")]
    entregues = {}
    for fato in fatos:
        if fato["tipo"] == "comeca":
            achadas = [(p, t) for p in abertos for t in p["tarefas"]
                       if t["id"] == fato["tarefa"] and fato["plano"] in ("", p["id"])]
            if len(achadas) == 1 and achadas[0][1]["estado"] not in FIM:
                entregues[(achadas[0][0]["id"], fato["tarefa"])] = achadas[0] + (fato,)
        elif fato["quando"] and fato["estado"] in FIM:
            entregues.pop((fato["plano"], fato["tarefa"]), None)
    return entregues


def _escreve(tarefa, arquivo):
    """O arquivo é um dos que a tarefa escreve, ou está numa pasta deles."""
    return any(arquivo == e or arquivo.startswith(e + "/") for e in (x.rstrip("/") for x in tarefa["escreve"]))


def _item(plano, tarefa, fonte, agente="", desde="", sem_noticia=False):
    return {"plano": plano["id"], "tarefa": tarefa["id"], "frente": tarefa["frente"],
            "quem": contrato.nome_da_faixa(contrato.faixa_da_tarefa(plano, tarefa)), "agente": agente,
            "desde": desde, "ultimo": desde, "semNoticia": sem_noticia, "fonte": fonte}


def agora(planos, fatos, mudados, quando):
    """A lista `agora` do Retrato: o que foi entregue a um agente e não acabou e, fora disso, a única tarefa pronta
    que explica os arquivos mudados. De dois começos da mesma tarefa vale o último, que é o que está rodando."""
    entregues = _entregues(planos, fatos)
    itens = [_item(p, t, "agente", f["agente"], f["quando"],
                   datetime.fromisoformat(quando) - datetime.fromisoformat(f["quando"]) > SEM_NOTICIA)
             for p, t, f in entregues.values()]
    sobra = [m for m in mudados if not any(_escreve(t, m) for _, t, _ in entregues.values())]
    prontas = []
    for plano in planos:
        if plano["estado"] in ("aprovado", "em execução"):
            feitas = {t["id"] for t in plano["tarefas"] if t["estado"] == "concluida"}
            prontas += [(plano, t) for t in plano["tarefas"]
                        if t["estado"] in ("pendente", "andamento") and set(t["depende"]) <= feitas
                        and any(_escreve(t, m) for m in sobra)]
    if len(prontas) == 1:
        itens.append(_item(*prontas[0], "arquivos"))
    return itens
