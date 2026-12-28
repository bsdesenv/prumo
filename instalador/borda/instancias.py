"""Instâncias do kit que o projeto não tem: o filtro é o da instalação, e o atualizar traz a que falta.

Instância é arquivo que o kit copia uma vez e nunca troca, porque o conteúdo é do projeto. A existência é do
kit: a que a instalação traria para as escolhas do projeto (o sinal vale, e o opcional dela, se tem, está
ligado) e não está no projeto volta sempre. A lista de guarda que a herança cria nesta rodada sai marcada `herdada`: a
tela a diz na linha da guarda, e não como a que falta ou voltou. A que a trava lê (o settings.json e a lista do projeto, de sinal
runtime e fora de skills/) só conta com a trava instalada. O opcional desligado, ou ainda pendente, não volta e não é cobrado.

Lê o projeto e o kit. O kit vem de `fonte.KIT` na hora da chamada, nunca por import de nome.
"""
import json
import os

from instalador import copias as copias_mod
from instalador.borda import fonte
from instalador.borda import heranca
from instalador.borda.projeto import sinais


def _trava_instalada(itens, parados, aplicando):
    """A trava está instalada quando uma peça com `trava` que o sinal deixa entrar existe no disco: só então
    o settings.json e a lista do projeto, que ela e o plugin do OpenCode leem, fazem falta. Aplicando, a peça
    que falta e o --aplicar traz agora (o grupo dela não está parado) já conta: ela chega na mesma volta."""
    return any(i.get("trava") and i["estado"] != "fora"
               and (os.path.exists(i["destino"])
                    or (aplicando and i["estado"] == "falta" and i["grupo"] not in parados)) for i in itens)


def faltantes(proj, itens, parados, kit_json, aplicando):
    """As instâncias que a instalação traria para as escolhas do projeto e que não estão nele, como itens da
    diagnosticar (destino absoluto, estado falta). O opcional conta como a instalação o conta: só ligado
    (true no kit.json); desligado ou ainda sem resposta não volta."""
    tem = sinais(proj, kit_json)
    with open(os.path.join(fonte.KIT, "maquina.json"), encoding="utf-8") as f:
        manifesto = json.load(f)
    opcionais = kit_json.get("opcionais") if isinstance(kit_json.get("opcionais"), dict) else {}
    trava = _trava_instalada(itens, parados, aplicando)
    faltam = []
    for i in copias_mod.instancias_que_valem(manifesto, lambda s: tem[s], opcionais):
        destino = os.path.join(proj, i["destino"])
        da_trava = i["sinal"] == "runtime" and "/skills/" not in i["destino"]
        if os.path.lexists(destino) or (da_trava and not trava):
            continue
        herdada = i["destino"] == heranca.LISTA and heranca.deve(proj)  # visto agora: criada a lista, já não herda
        faltam.append(dict(i, destino=destino, grupo=None, sozinha=True, instancia=True, estado="falta", herdada=herdada,
                           porque="o kit instala este arquivo, e ele não está no projeto"))
    return faltam
