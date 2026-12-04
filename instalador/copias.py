"""Etapa maquina: planeja as acoes das copias diretas do kit, sem escrever nada.

Ordem das acoes: as pastas vazias do Passo 6, as instancias (copiadas uma vez e nunca atualizadas),
e por ultimo o atualizar, que cuida das pecas do manifesto. Quem aplica e o acoes.executar.
"""
import os


RUNTIMES = ("claude", "opencode")


def _vale(sinal, runtimes):
    """A regra do sinal: spec e hooks valem em qualquer projeto; runtime vale com ao menos um runtime na
    lista (o que o plugin do OpenCode usa: a trava e a lista de casos); claude e opencode so com o
    proprio runtime na lista. O atualizar.sinais chama esta funcao, sem regra propria."""
    if sinal == "runtime":
        return any(r in RUNTIMES for r in runtimes)
    return sinal in ("spec", "hooks") or sinal in runtimes


def _requer_vale(p, valor):
    """Peça com requer entra quando qualquer chave exigida não está explicitamente desligada."""
    req = p.get("requer") or []
    return not req or any(valor.get("opcionais." + k) is not False for k in req)


def _arquivos(origem):
    """Quantos arquivos a origem dá: pasta abre em arquivos, sem __pycache__, como no atualizar.py."""
    if not os.path.isdir(origem):
        return 1
    total = 0
    for _, dirs, arqs in os.walk(origem):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        total += len(arqs)
    return total


def planejar(ctx):
    valor = ctx["respostas"]["valor"]
    runtimes = valor.get("runtimes") or []  # None vale como lista vazia
    manifesto = ctx["manifesto"]
    acoes = []

    for p in manifesto["pastas"]:
        if _vale(p["sinal"], runtimes):
            acoes.append({"tipo": "pasta", "destino": p["destino"]})

    for i in manifesto["instancias"]:
        if not _vale(i["sinal"], runtimes):
            continue
        # a instancia so entra com o opcional ligado: False e pendente (None) nao copiam
        if i.get("opcional") and valor.get("opcionais." + i["opcional"]) is not True:
            continue
        acoes.append({"tipo": "copia", "origem": os.path.join(ctx["kit"], i["origem"]),
                      "destino": i["destino"], "executavel": i["executavel"]})

    # a peca so sai com o opcional False: None e True entram, como no atualizar.py
    previstas, arquivos, contagens = [], 0, {}
    for p in manifesto["pecas"]:
        if not _vale(p["sinal"], runtimes):
            continue
        if p.get("opcional") and valor.get("opcionais." + p["opcional"]) is False:
            continue
        if not _requer_vale(p, valor):
            continue
        destino = p["destino"]
        if destino.startswith("$MEM/"):  # a memoria do Claude Code fica fora do projeto
            destino = ctx["mem"] + "/" + destino[len("$MEM/"):]
        previstas.append(destino)
        contagens[destino] = _arquivos(os.path.join(ctx["kit"], p["origem"]))
        arquivos += contagens[destino]

    # arquivos: a mesma unidade do resumo, que conta o que o atualizar aplicou arquivo por arquivo; a
    # peça que é pasta conta os arquivos dela, e contagens diz quantos por peça
    acoes.append({"tipo": "atualizar", "kit": ctx["kit"], "previstas": previstas, "arquivos": arquivos,
                  "contagens": contagens})
    return acoes
