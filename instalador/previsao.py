"""O que o instalar faria num projeto que já tem o prumo, sem escrever nada.

Sobre as peças do kit quem decide é o atualizar, rodado em modo diagnóstico com o kit.json que as
respostas desta rodada deixariam. Sobre o resto, quem decide é o executor das ações, perguntado se
escreveria. Assim os números da tela são os do atualizar, e a regra mora num lugar só.
"""
import os

from instalador import acoes as acoes_mod
from instalador import destinos as D
from instalador import respostas, versao
from instalador.ambiente import sobreposto
from instalador.borda import heranca
from instalador.borda.projeto import opencode_2, sinais
from instalador.nucleo.caminhos import nome

# O estado da peça no diagnóstico, pelo que o --aplicar faz com ela.
MUDA = ("defasada", "modo", "migrar")
FICA = ("editada", "sobra")


def prever(kit, proj, acoes, destinos_escolhidos):
    """{"de", "para": as versões; "mudam", "novos", "saem", "esperam", "ficam": quantos arquivos do kit;
    "arquivos": os caminhos de mudam, novos e saem; "anota": a versão será anotada no kit.json;
    "atualiza": é atualização; "escreve": a instalação gravaria algo}. None quando o diagnóstico não roda."""
    gravado = respostas.ler_kit_json(proj)
    novo = gravado
    for a in acoes:
        if a["tipo"] == "kitjson":
            novo = acoes_mod.kitjson_novo(novo, a["dados"])
    d = acoes_mod.diagnosticar_kit(kit, proj, novo)
    if d["motivo"]:
        return None
    esperam = set(d["esperam"])
    por = {}
    for p in d["pendentes"]:
        estado = "espera" if p["caminho"] in esperam else p["estado"]
        por.setdefault(estado, set()).add(p["caminho"])
    novos = por.get("falta", set()) | {nome(proj, os.path.join(proj, a["destino"])) for a in acoes
                                       if a["tipo"] == "copia" and acoes_mod.escreveria(a, proj)}
    arquivos = {"mudam": sorted(set().union(*(por.get(e, set()) for e in MUDA))), "novos": sorted(novos),
                "saem": sorted(por.get("aposentada", set()) | set(heranca.sai(proj)))}  # os mesmos das contas: a lista nunca diverge delas
    conta = {**{chave: len(lista) for chave, lista in arquivos.items()}, "esperam": len(por.get("espera", ())),
             "ficam": sum(len(por.get(e, ())) for e in FICA)}
    de, para = gravado.get("versao") or "", versao.do_kit(kit)
    # a versão só é anotada quando nenhuma peça fica para trás
    anota = de != para and not (conta["ficam"] or conta["esperam"])
    do_opencode = str(opencode_2(sinais(proj, novo)))  # o OpenCode 2.x vira aviso, e nada se escreve por ele
    ajustes = [x for x in d["avisos"] if x != do_opencode]
    escreve = bool(conta["mudam"] or conta["novos"] or conta["saem"] or anota or ajustes
                   or any(acoes_mod.escreveria(a, proj) for a in acoes if a["tipo"] not in ("atualizar", "copia"))
                   or (acoes_mod.aparte_pedido(None, destinos_escolhidos) and not sobreposto.ligado(proj)))
    atualiza = bool(conta["mudam"] or conta["saem"] or (de and de != para and escreve))
    return dict(conta, arquivos=arquivos, de=de, para=para, anota=anota, atualiza=atualiza, escreve=escreve)
