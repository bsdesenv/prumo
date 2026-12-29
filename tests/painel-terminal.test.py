#!/usr/bin/env python3
"""Prova o painel no terminal: nenhuma linha passa da largura e nenhuma tarefa some, com 1, 2 e 7 faixas; a tela
Agora abre com a frase de todos; não sai cor quando ninguém a vê; e o texto dos outros sai como texto.

Uso: python3 tests/painel-terminal.test.py
"""
import copy
import html
import json
import os
import re
import sys
import unicodedata

RAIZ = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, RAIZ)
sys.dont_write_bytecode = True
from instalador.painel import contrato, frases, terminal  # noqa: E402
from instalador.painel.desenho import telas as telas_md  # noqa: E402

FALHAS = []
TOTAL = 0
LARGURAS = (60, 80, 120)
COR = re.compile(r"\x1b\[([0-9;]*)m")
PERIGO = re.compile("[\x00-\x09\x0b-\x1f\x7f-\x9f\u061c\u200e\u200f\u2028\u2029\u202a-\u202e\u2066-\u2069"
                    "\ud800-\udfff]")
HOSTIL = ("\x1b[31mvermelho\x1b[0m\x1b]0;titulo\x07\x9b2J\u202eao contrario\u2066\x00\x08\x7f\x85\ud800"
          "\r\nLINHA-PLANTADA\u2028OUTRA-LINHA\tfim")
SEM_QUEBRA = HOSTIL.replace("\r\n", " ").replace("\u2028", " ").replace("\t", " ")
# Letra larga, acento que se soma, emoji e uma palavra maior que qualquer linha: o que desalinha um terminal.
COMPRIDO = " frete " + "漢字" * 40 + " e\u0301" * 30 + " " + "🚀" * 40 + " " + "semespaco" * 30 + " fim"


def conferir(nome, ok, detalhe=""):
    global TOTAL
    TOTAL += 1
    if not ok:
        FALHAS.append(nome)
        print("FALHA  %s%s" % (nome, " | %s" % (detalhe,) if detalhe else ""))


def casas(linha):
    """As colunas que a linha ocupa num terminal, contadas aqui e sem a cor."""
    return sum(0 if unicodedata.category(c) in ("Mn", "Me", "Cf")
               else 2 if unicodedata.east_asian_width(c) in ("W", "F") else 1 for c in COR.sub("", linha))


def junto(t):
    """O texto sem espaço nem quebra: a palavra dividida em duas linhas volta a ser uma."""
    return "".join(t.split())


def telas(retrato, largura=80, cor=False):
    return {nome: terminal.tela(nome, retrato, largura, cor) for nome in terminal.TELAS}


with open(os.path.join(RAIZ, "tests", "painel", "exemplo.json"), encoding="utf-8") as arquivo:
    EXEMPLO = json.load(arquivo)


def com_faixas(n):
    """O exemplo com o primeiro plano em `n` faixas e com texto comprido no título, no nome e nas mensagens."""
    r = copy.deepcopy(EXEMPLO)
    plano = r["planos"][0]
    plano["devs"] = n
    plano["frentes"] = [{"n": None if n == 1 else i, "pessoa": "Ana" if n == 1 else "Pessoa %d" % i, "titulo": "",
                         "orientacao": ""} for i in range(1, n + 1)]
    if n > 1:
        plano["frentes"][-1]["pessoa"] += COMPRIDO
    for i, tarefa in enumerate(plano["tarefas"]):
        tarefa["frente"] = plano["frentes"][i % n]["n"]
        tarefa["titulo"] += COMPRIDO if i % 3 == 0 else ""
    r["agora"][0].update(frente=plano["tarefas"][5]["frente"], quem=contrato.nome_da_faixa(plano["frentes"][5 % n]))
    r["longe"] = [] if n == 1 else [dict(r["longe"][0], frente=2)]
    if n == 1:
        r["mensagens"], r["espera"], r["ambiente"]["atencao"] = [], [], []
        r["acontecimentos"] = [a for a in r["acontecimentos"] if a["tipo"] != "mensagem"]
    else:
        r["mensagens"][1]["texto"] += COMPRIDO
    r["projeto"]["nome"] += COMPRIDO
    conferir("o Retrato de %d faixas é um Retrato" % n, contrato.conferir(r) == [], contrato.conferir(r)[:3])
    return r


# Nenhuma linha passa da largura, e nenhuma tarefa some nem perde o fim do título
for n in (1, 2, 7):
    r = com_faixas(n)
    abertos = [p for p in r["planos"] if p["estado"] in contrato.ABERTOS]
    for largura in LARGURAS:
        saidas = telas(r, largura)
        for nome, saida in list(saidas.items()) + list(telas(r, largura, cor=True).items()):
            passam = [x for x in saida.split("\n") if casas(x) > largura]
            conferir("%d faixas, %d colunas, tela %s: nenhuma linha passa" % (n, largura, nome), not passam, passam[:2])
        for nome, planos in (("agora", abertos[:1]), ("plano", abertos[:1]), ("frentes", abertos)):
            faltam = [t["id"] for p in planos for t in p["tarefas"]
                      if junto("%s %s" % (t["id"], t["titulo"])) not in junto(saidas[nome])]
            conferir("%d faixas, %d colunas, tela %s: todas as tarefas, com o título inteiro" % (n, largura, nome),
                     not faltam, faltam)
        faltam = [p["id"] for p in r["planos"] if junto(p["titulo"]) not in junto(saidas["planos"])]
        conferir("%d faixas, %d colunas: todos os planos" % (n, largura), not faltam, faltam)
        conferir("%d faixas, %d colunas: o comando para copiar sai inteiro" % (n, largura),
                 "npx @bsdesenv/prumo painel plano --plano ID\n" in saidas["planos"])
    if n == 1:
        tudo = " ".join(telas(r).values()).lower()
        conferir("com uma faixa, o terminal não fala em frente 1", "frente 1" not in tudo and "ana" in tudo)

# o terminal abre com a mesma frase da tela Agora
parado = copy.deepcopy(EXEMPLO)
parado["agora"] = []
for nome, r in (("exemplo", EXEMPLO), ("sete", com_faixas(7)), ("parado", parado), ("vazio", contrato.vazio())):
    for largura in LARGURAS:
        saida = terminal.tela("agora", r, largura)
        depois_do_titulo = saida.split("\n\n", 1)[1]
        conferir("o terminal abre com a mesma frase da tela Agora (%s, %d)" % (nome, largura),
                 junto(depois_do_titulo).startswith(junto(frases.agora(r))), depois_do_titulo[:200])


# Sem terminal, com NO_COLOR e em TERM=dumb, nenhum código de cor sai
class Saida:
    def __init__(self, terminal_):
        self.terminal = terminal_

    def isatty(self):
        return self.terminal


def ambiente(**valores):
    for nome in ("NO_COLOR", "TERM", "COLORTERM", "COLUMNS", "LINES"):
        os.environ.pop(nome, None)
    os.environ.update(valores)


for caso, tty, variaveis, ve in (("no terminal", True, {"TERM": "xterm-256color"}, True),
                                 ("sem terminal", False, {"TERM": "xterm-256color"}, False),
                                 ("com NO_COLOR", True, {"TERM": "xterm-256color", "NO_COLOR": "1"}, False),
                                 ("em TERM=dumb", True, {"TERM": "dumb", "COLORTERM": "truecolor"}, False)):
    ambiente(**variaveis)
    cor = terminal.com_cor(Saida(tty))
    pintadas = [nome for nome, saida in telas(EXEMPLO, cor=cor).items() if "\x1b" in saida]
    conferir("%s, %s cor" % (caso, "sai" if ve else "não sai"),
             cor == ve and pintadas == (list(terminal.TELAS) if ve else []), (cor, pintadas))
for colunas, tty, sai in (("97", True, 97), ("200", True, 120), ("40", True, 60), ("200", False, 80)):
    ambiente(COLUMNS=colunas)
    conferir("janela de %s colunas, %s terminal: escreve em %d" % (colunas, "com" if tty else "sem", sai),
             terminal.colunas(Saida(tty)) == sai, terminal.colunas(Saida(tty)))


# texto hostil em todo campo sai como texto
def amostra(forma):
    if isinstance(forma, dict):
        return {k: amostra(v) for k, v in forma.items()}
    if isinstance(forma, list):
        return [amostra(forma[0])]
    if isinstance(forma, contrato.Um):
        return forma.valores[0]
    if isinstance(forma, contrato.Hora):
        return ""
    if isinstance(forma, contrato.Ou):
        return None if type(None) in forma.tipos else 1
    return forma()


PLANTADOS = set()


def plantar(valor, forma, texto, onde="retrato"):
    """O mesmo texto no fim de todo campo de texto do FORMATO; a lista vazia ganha um item para ter onde plantar."""
    if isinstance(forma, dict):
        return {k: plantar(valor[k], forma[k], texto, "%s.%s" % (onde, k)) for k in forma}
    if isinstance(forma, list):
        return [plantar(v, forma[0], texto, onde) for v in valor or [amostra(forma[0])]]
    if forma is str:
        PLANTADOS.add(onde)
        return valor + texto
    return valor


hostil = plantar(EXEMPLO, contrato.FORMATO, HOSTIL)
conferir("o FORMATO foi percorrido", len(PLANTADOS) > 90 and "retrato.planos.tarefas.titulo" in PLANTADOS,
         len(PLANTADOS))
ambiente(TERM="xterm-256color")
do_painel = {codigo for perfis in terminal.CORES.values() for codigo in perfis} | {"0"}
for largura in LARGURAS:
    lisas = telas(plantar(EXEMPLO, contrato.FORMATO, SEM_QUEBRA), largura)
    for nome, saida in telas(hostil, largura).items():
        onde = "texto hostil em todo campo sai como texto (%s, %d)" % (nome, largura)
        conferir(onde + ": nenhuma sequência", not PERIGO.search(saida), PERIGO.findall(saida)[:3])
        conferir(onde + ": nenhuma quebra de linha plantada", saida == lisas[nome])
        conferir(onde + ": nenhuma linha passa", all(casas(x) <= largura for x in saida.split("\n")))
        conferir(onde + ": o texto aparece", "[31mvermelho" in junto(saida))
    for nome, saida in telas(hostil, largura, cor=True).items():
        estranhas = set(COR.findall(saida)) - do_painel
        conferir("com cor, só as sequências do painel (%s, %d)" % (nome, largura),
                 not estranhas and not PERIGO.search(COR.sub("", saida)), estranhas)

ambiente()


# O terminal e as telas contam igual, no exemplo e num projeto com plano fechado com recado
def com_fechado():
    """O exemplo com um recado num plano que acabou, um motivo em três lugares e um plano sem estado nas tarefas."""
    r = copy.deepcopy(EXEMPLO)
    fechado = next(p for p in r["planos"] if p["estado"] == "concluído")
    r["mensagens"].append(dict(r["mensagens"][0], id="M-99", texto="Isto já passou.", estado="sem resposta",
                               plano=fechado["id"]))
    for tarefa in fechado["tarefas"]:
        tarefa["estado"] = ""
    r["limites"] = [{"onde": "docs/plans/%d.md" % i, "texto": "sem tarefas"} for i in range(3)]
    r["limites"].append({"onde": "plano do cupom", "texto": "o validador não aceitou o arquivo"})
    return r


def corrido(t):
    """O texto numa linha só, sem a marcação das telas."""
    return " ".join(html.unescape(re.sub(r"<[^>]*>", " ", t)).replace("**", "").split())


CONTAS = (("tarefas", "planos", r"\d+ de \d+ tarefas? \w+|\d+ tarefas?, e o plano não traz o estado delas?"),
          ("recados sem resposta", "mensagens", r"\d+ recados?, (?:\d+|nenhum) sem resposta|\d+ recados? guardados?"),
          ("não deu para ler", "planos", r"Em \d+ lugares:|plano do cupom:"))
for nome, r in (("exemplo", EXEMPLO), ("com plano fechado", com_fechado())):
    md = telas_md.desenhar(r)
    for o_que, tela, forma in CONTAS:
        no_terminal = sorted(re.findall(forma, corrido(terminal.tela(tela, r))))
        no_readme = sorted(re.findall(forma, corrido(md["telas/%s.md" % tela])))
        vazio = o_que == "não deu para ler" and not r["limites"]
        conferir("o terminal e as telas contam igual: %s (%s)" % (o_que, nome),
                 no_terminal == no_readme and (vazio or bool(no_terminal)), (no_terminal, no_readme))

r = copy.deepcopy(EXEMPLO)
r["agora"] = []
for tarefa in (t for p in r["planos"] for t in p["tarefas"]):
    tarefa["estado"] = ""
for nome in ("planos", "plano", "agora"):
    dito = corrido(terminal.tela(nome, r))
    conferir("plano sem o estado das tarefas não diz 0 de N (%s)" % nome,
             "o plano não traz o estado delas" in dito and not re.search(r"\b0 de \d", dito)
             and "sem estado que se leia" not in dito, dito)
r = com_fechado()
dito = corrido(terminal.tela("mensagens", r))
vivos, _, antigos = dito.partition("Nos planos que já fecharam")
conferir("a tela Mensagens separa o recado de plano fechado, que não pede resposta",
         "4 recados, 1 sem resposta." in vivos and "Isto já passou." not in vivos
         and "1 recado guardado." in antigos and "Isto já passou." in antigos and "! M-99" not in antigos, dito)
dito = corrido(terminal.tela("agora", r))
conferir("não deu para ler sai agrupado, com cada lugar na lista",
         "! Em 3 lugares: sem tarefas" in dito and dito.count("sem tarefas") == 1
         and all("docs/plans/%d.md" % i in dito for i in range(3))
         and "! plano do cupom: o validador não aceitou o arquivo" in dito, dito)

r = copy.deepcopy(EXEMPLO)
r["planos"][0]["titulo"] = "Frete do `prumo painel`"
for tarefa in r["planos"][0]["tarefas"]:
    tarefa["titulo"] = "Ligar o `painel` " + tarefa["id"]
for item in r["acontecimentos"]:
    if item["tipo"] != "commit" and item["tipo"] != "mensagem":
        item["texto"] = "Ligar o `painel`"
for item in r["espera"]:
    item["titulo"] = "Ligar o `painel`"
saidas = telas(r)
conferir("crase de título de plano ou de tarefa não aparece no terminal",
         not [n for n, s in saidas.items() if "`" in s] and "Frete do prumo painel" in corrido(saidas["planos"])
         and "Ligar o painel T-104" in corrido(saidas["plano"]),
         [(n, s[s.index("`") - 40:][:80]) for n, s in saidas.items() if "`" in s][:3])

print("painel-terminal: %d passaram, %d falharam" % (TOTAL - len(FALHAS), len(FALHAS)))
sys.exit(1 if FALHAS else 0)
