"""Etapa maquina: planeja as acoes das copias diretas do kit, sem escrever nada.

Ordem das acoes: as pastas vazias do Passo 6, as instancias (copiadas uma vez e nunca trocadas; o
atualizar so traz a que falta, pelo mesmo filtro e pela mesma acao daqui), e por ultimo o atualizar, que
cuida das pecas do manifesto. Quem aplica e o acoes.executar.
"""
import os

from instalador import atalho as atalho_mod


RUNTIMES = ("claude", "opencode")


def _vale(sinal, runtimes):
    """A regra do sinal: spec e hooks valem em qualquer projeto; runtime vale com ao menos um runtime na
    lista (o que o plugin do OpenCode usa: a trava e a lista do projeto); claude e opencode so com o
    proprio runtime na lista. O atualizar.sinais chama esta funcao, sem regra propria."""
    if sinal == "runtime":
        return any(r in RUNTIMES for r in runtimes)
    return sinal in ("spec", "hooks") or sinal in runtimes


def instancia_vale(i, sinal_vale, opcionais):
    """O filtro das instancias, um so para a instalacao e para o atualizar: o sinal vale (sinal_vale e uma
    funcao de sinal em bool: a instalacao decide pelos runtimes, o atualizar pelo que o projeto tem) e,
    se ela e de um opcional, so com ele ligado: False e pendente (None) nao copiam."""
    if not sinal_vale(i["sinal"]):
        return False
    return not i.get("opcional") or opcionais.get(i["opcional"]) is True


def instancias_que_valem(manifesto, sinal_vale, opcionais):
    """As instancias do manifesto que passam pelo filtro, na ordem dele."""
    return [i for i in manifesto.get("instancias", []) if instancia_vale(i, sinal_vale, opcionais)]


def acao_de_copia(kit, i):
    """A acao do instalador que copia a instancia do kit, sem tocar no destino que ja existe."""
    return {"tipo": "copia", "origem": os.path.join(kit, i["origem"]), "destino": i["destino"],
            "executavel": i["executavel"]}


def _requer_vale(p, valor):
    """Peça com requer entra quando qualquer chave exigida não está explicitamente desligada."""
    req = p.get("requer") or []
    return not req or any(valor.get("opcionais." + k) is not False for k in req)


def _arquivos(origem, destino):
    """Os destinos dos arquivos que a origem dá: o próprio ou, se é pasta, um por arquivo dela, sem
    __pycache__, como no atualizar.py."""
    if not os.path.isdir(origem):
        return [destino]
    saida = []
    for base, dirs, arqs in os.walk(origem):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        saida += [os.path.join(destino, os.path.relpath(os.path.join(base, a), origem)) for a in arqs]
    return saida


def planejar(ctx):
    valor = ctx["respostas"]["valor"]
    runtimes = valor.get("runtimes") or []  # None vale como lista vazia
    manifesto = ctx["manifesto"]
    acoes = []

    for p in manifesto["pastas"]:
        if _vale(p["sinal"], runtimes):
            acoes.append({"tipo": "pasta", "destino": p["destino"]})

    opcionais = {k[len("opcionais."):]: v for k, v in valor.items() if k.startswith("opcionais.")}
    for i in instancias_que_valem(manifesto, lambda s: _vale(s, runtimes), opcionais):
        acoes.append(acao_de_copia(ctx["kit"], i))

    # a peca so sai com o opcional False: None e True entram, como no atualizar.py
    previstas, arquivos, faltam = [], 0, {}
    for p in manifesto["pecas"]:
        if not _vale(p["sinal"], runtimes):
            continue
        if p.get("opcional") and valor.get("opcionais." + p["opcional"]) is False:
            continue
        if not _requer_vale(p, valor):
            continue
        destino = p["destino"]
        if destino == atalho_mod.ATALHO and atalho_mod.ocupado(ctx["proj"]):
            continue  # o nome é da pessoa: não se prevê nem se conta
        if destino.startswith("$MEM/"):  # a memoria do Claude Code fica fora do projeto
            destino = ctx["mem"] + "/" + destino[len("$MEM/"):]
        previstas.append(destino)
        dentro = _arquivos(os.path.join(ctx["kit"], p["origem"]), os.path.join(ctx["proj"], destino))
        faltam[destino] = sum(1 for d in dentro if not os.path.lexists(d))
        arquivos += len(dentro)

    # arquivos: a mesma unidade do fim, que conta o que o atualizar aplicou arquivo por arquivo (a peça
    # que é pasta conta os arquivos dela); faltam diz, por peça, quantos ainda não existem no projeto
    acoes.append({"tipo": "atualizar", "kit": ctx["kit"], "previstas": previstas, "arquivos": arquivos,
                  "faltam": faltam})
    return acoes
