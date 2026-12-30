#!/usr/bin/env python3
"""Prova os cartões e o grafo do painel, pela geometria do SVG: com 1, 2, 3 e 7 faixas, nenhum retângulo cruza outro,
nenhum texto passa da caixa nem fica sobre outro, as setas não passam sobre tarefa, todas as tarefas aparecem e a
largura não cresce com as etapas. A versão que corta a terceira faixa é reprovada. Uso: python3 tests/painel-cartoes.test.py
"""
import importlib
import itertools
import os
import re
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET

RAIZ = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [RAIZ]
from instalador.painel import contrato  # noqa: E402
from instalador.painel.desenho import cartoes, grafo, letras  # noqa: E402

FALHAS = []
TOTAL = 0
FAIXAS = (1, 2, 3, 7)
NOMES = ["Ana", "Maria Aparecida dos Santos Albuquerque Figueiredo", "Caio", "Dandara", "", "Fernanda Lima",
         "Gustavoaugustodasilvasemespaçonenhumnonome"]
TITULO = "Calcular o valor e o prazo da entrega para cada região, com os descontos combinados e o arredondamento"


def conferir(nome, ok, detalhe=""):
    global TOTAL
    TOTAL += 1
    if not ok:
        FALHAS.append(nome)
        print("FALHA  %s%s" % (nome, " | %s" % (detalhe,) if detalhe else ""))


def tarefa(numero, frente, estado, depende, titulo):
    hora = "2026-12-18T09:15:00-03:00"
    return {"id": "T-%d" % numero, "titulo": titulo, "frente": frente, "estado": estado, "motivoParada": "",
            "executor": "mecanico", "depende": depende, "escreve": [], "criterios": [], "prova": "", "verifica": "",
            "resultado": "", "inicio": hora if estado else "", "inicioFonte": "historia" if estado else "",
            "fim": "", "fimFonte": "", "quem": "", "commits": []}


def retrato_de(faixas, etapas=4):
    """Um Retrato com um plano de `faixas` faixas: a primeira com muitas tarefas e, com 7, uma sem nenhuma."""
    numeros = [None] if faixas == 1 else list(range(1, faixas + 1))
    frentes = [{"n": n, "pessoa": NOMES[i], "titulo": "" if faixas == 1 else "cálculo, regras e a rota que a tela consome " * (i % 2 + 1),
                "orientacao": ""} for i, n in enumerate(numeros)]
    tarefas, postos, numero = [], [[] for _ in range(etapas)], 100
    estados = ("concluida", "andamento", "parada", "pendente", "pendente")
    for i, n in enumerate(numeros):
        if faixas == 7 and i == 4:
            continue  # uma faixa sem tarefa
        for k in range(48 if i == 0 and faixas == 3 else etapas if i != 1 else etapas + 2):
            etapa = k % etapas
            numero += 1
            antes = [t for t in postos[etapa - 1]] if etapa else []
            depende = ([antes[(i + k) % len(antes)]] if antes else []) + postos[0][:3 if etapa > 1 else 0]
            tarefas.append(tarefa(numero, n, estados[(i + k) % 5], sorted(set(depende)),
                                  TITULO if k % 2 else "Guardar o frete"))
            postos[etapa].append("T-%d" % numero)
    plano = {"id": "251216-frete", "titulo": "Frete por região no carrinho", "data": "2026-12-16",
             "arquivo": "docs/plans/251216-frete.md", "estado": "em execução", "estadoTexto": "em execução",
             "resumo": "", "podeSair": "", "atividade": "", "devs": faixas, "frentes": frentes, "etapas": postos,
             "tarefas": tarefas, "historias": [], "decisoes": [], "perguntas": [], "secoes": []}
    r = contrato.vazio()
    r.update(lidoEm="2026-12-18T15:42:00-03:00", exemplo=True, planos=[plano])
    r["projeto"].update(nome="Loja da Vila dos Comerciantes Reunidos do Bairro", branch="frete-por-regiao-e-por-peso-do-pedido")
    r["projeto"]["lugar"]["planos"] = "projeto"
    for t in tarefas:
        if t["estado"] == "andamento":
            faixa = contrato.faixa_da_tarefa(plano, t)
            r["agora"].append({"plano": plano["id"], "tarefa": t["id"], "frente": t["frente"],
                               "quem": contrato.nome_da_faixa(faixa), "agente": "pleno", "desde": t["inicio"],
                               "ultimo": t["inicio"], "semNoticia": False, "fonte": "agente"})
    r["acontecimentos"] = [{"quando": "2026-12-18T14:20:00-03:00", "tipo": "commit", "pessoa": "Ana", "frente": n,
                            "plano": plano["id"], "tarefa": "", "texto": "feat(api): " + TITULO, "ref": "19fd0c6",
                            "fonte": "historia"} for n in numeros]
    quem = contrato.nome_da_faixa(frentes[-1])
    r["espera"] = [{"tipo": tipo, "titulo": TITULO, "texto": TITULO, "de": quem, "por": NOMES[1], "desde": r["lidoEm"],
                    "dizer": "quero responder: " + TITULO, "plano": plano["id"], "tarefa": tarefas[0]["id"],
                    "mensagem": "", "arquivo": plano["arquivo"]} for tipo in contrato.TIPOS_ESPERA]
    r["mensagens"] = [{"id": "M-%d" % i, "plano": plano["id"], "de": NOMES[1], "frente": numeros[0], "para": quem,
                       "texto": TITULO, "quando": r["lidoEm"], "commit": "", "estado": estado,
                       "respostas": [{"de": NOMES[1], "frente": numeros[0], "texto": TITULO, "quando": r["lidoEm"]}][:i]}
                      for i, estado in enumerate(contrato.ESTADOS_MENSAGEM)]
    r["ambiente"]["consumo"] = {"medidoEm": r["lidoEm"], "unidade": "US$", "comoMedir": "",
                                "dias": [{"dia": "2026-12-%02d" % d, "leve": .001 * d, "medio": 2.1, "forte": 130.5}
                                         for d in range(12, 19)]}
    return r


def ler(svg):
    """(largura, altura, retângulos, textos, traços) de um desenho, nas medidas da tela. A marca do topo e o peso
    do fio são figuras, sem caixa nem texto."""
    raiz = ET.fromstring(svg.encode("utf-8"))
    rects, textos, tracos = [], [], []

    def andar(no, escala):
        nome = no.tag.split("}")[-1]
        a = no.attrib
        if nome == "g" and "transform" in a:
            escala *= float(re.fullmatch(r"scale\(([\d.]+)\)", a["transform"]).group(1))
        if nome == "rect":
            x, y, w, h = (float(a[c]) * escala for c in ("x", "y", "width", "height"))
            rects.append((x, y, x + w, y + h, a["class"], a["rx"]))
        elif nome == "text":
            x, y, tam = (float(a[c]) for c in ("x", "y", "font-size"))
            w = float(a.get("textLength", 0)) or letras.largura(no.text, tam, int(a["font-weight"]), a["class"].endswith(" m"))
            textos.append((x * escala, (y - .72 * tam) * escala, (x + w) * escala, (y + .18 * tam) * escala, no.text))
        elif nome == "path" and "transform" not in a and a.get("class") in ("traco", "tracosuave"):
            n = [float(v) * escala for v in re.findall(r"-?[\d.]+", a["d"])]
            tracos.append(list(zip(n[::2], n[1::2])))
        for filho in no:
            if filho.tag.split("}")[-1] != "svg":
                andar(filho, escala)

    andar(raiz, 1.0)
    return float(raiz.get("width")), float(raiz.get("height")), rects, textos, tracos


def disjuntos(a, b):
    return a[2] <= b[0] + .1 or b[2] <= a[0] + .1 or a[3] <= b[1] + .1 or b[3] <= a[1] + .1


def dentro(a, b):
    return a[0] >= b[0] - .1 and a[1] >= b[1] - .1 and a[2] <= b[2] + .1 and a[3] <= b[3] + .1


def defeitos(d):
    largura, altura, rects, textos, tracos = ler(d.svg)
    tela, erros = (0, 0, largura, altura), []
    for a, b in itertools.combinations(rects, 2):
        aninhados = (dentro(a, b) or dentro(b, a)) and not (dentro(a, b) and dentro(b, a) and a[4] == b[4])
        if not disjuntos(a, b) and not aninhados:
            erros.append("retângulo cruza outro: %s %s" % (a, b))
    for t in textos:
        erros += ["texto passa da caixa: %r %s" % (t[4], r) for r in rects if not disjuntos(t, r) and not dentro(t, r)]
        if not dentro(t, tela):
            erros.append("texto passa do desenho: %r" % t[4])
    erros += ["texto sobre texto: %r e %r" % (a[4], b[4]) for a, b in itertools.combinations(textos, 2) if not disjuntos(a, b)]
    erros += ["retângulo passa do desenho: %s" % (r,) for r in rects if not dentro(r, tela)]
    tarefas = [r for r in rects if r[4] == "bg" and r[5] == "8"]
    for pontos in tracos:
        for (x1, y1), (x2, y2) in zip(pontos, pontos[1:]):
            passos = int(max(abs(x2 - x1), abs(y2 - y1))) + 1
            for i in range(passos + 1):
                x, y = x1 + (x2 - x1) * i / passos, y1 + (y2 - y1) * i / passos
                if any(r[0] + 1 < x < r[2] - 1 and r[1] + 1 < y < r[3] - 1 for r in tarefas):
                    erros.append("traço passa sobre uma tarefa em %.0f,%.0f" % (x, y))
                    break
    return erros


def desenhos(c, g, retrato):
    plano = retrato["planos"][0]
    return ([c.cabecalho(retrato)] + c.numeros(retrato) + c.faixas(plano, retrato) + g.etapas(plano)
            + [c.consumo(retrato["ambiente"]["consumo"]), c.plano_na_lista(plano), c.botao("Linha do tempo", True),
               c.botao("Agora", False)]
            + [c.espera(i) for i in retrato["espera"]] + [c.mensagem(i) for i in retrato["mensagens"]])


def sobreposicoes(c, g):
    erros = []
    for faixas in FAIXAS:
        retrato = retrato_de(faixas)
        erros += ["%d faixas, %s: %s" % (faixas, d.nome, e) for d in desenhos(c, g, retrato) for e in defeitos(d)]
    return erros


def escrito(d):
    return " ".join(t[4] for t in ler(d.svg)[3])


def sumidos(c, g):
    """O que sumiu: faixa sem cartão ou sem nome no grafo, e tarefa fora do grafo ou da conta dos cartões."""
    erros = []
    for faixas in FAIXAS:
        retrato = retrato_de(faixas)
        plano = retrato["planos"][0]
        ids = {t["id"] for t in plano["tarefas"]}
        fichas = c.faixas(plano, retrato)
        if len(fichas) != faixas:
            erros.append("%d faixas: %d cartões" % (faixas, len(fichas)))
        contadas = sum(int(re.search(r"de (\d+) tarefa", d.alt).group(1)) for d in fichas)
        if contadas != len(ids):
            erros.append("%d faixas: os cartões contam %d de %d tarefas" % (faixas, contadas, len(ids)))
        for d in g.etapas(plano):
            fora = ids - set(re.findall(r"T-\d+", escrito(d)))
            mudos = ids - set(re.findall(r"T-\d+", d.alt))
            if fora or mudos:
                erros.append("%d faixas, %s: fora do desenho %s, fora do alternativo %s" % (faixas, d.nome, fora, mudos))
        largo = escrito(g.etapas(plano)[0])
        if faixas > 1:
            erros += ["%d faixas: o grafo não tem a faixa %s" % (faixas, f["n"]) for f in plano["frentes"]
                      if (contrato.nome_da_faixa(f).split()[0])[:12] not in largo]
    return erros


# As caixas
achados = sobreposicoes(cartoes, grafo)
conferir("com 1, 2, 3 e 7 faixas nenhuma caixa cruza outra", not achados, achados[:4])

# Todas as faixas e todas as tarefas
achados = sumidos(cartoes, grafo)
conferir("com 1, 2, 3 e 7 faixas todas as faixas e todas as tarefas aparecem", not achados, achados[:4])

# Com uma faixa, a palavra frente não aparece
retrato = retrato_de(1)
ditas = [d.nome for d in desenhos(cartoes, grafo, retrato)
         if "frente" in (d.nome + d.alt + re.sub(r"base64,[^)]*", "", d.svg)).lower()]
terceiro = cartoes.numeros(retrato)[1].alt
conferir("com uma faixa nenhum desenho diz frente, e o terceiro número é a etapa",
         not ditas and "etapa 2 de 4" in terceiro, (ditas, terceiro))

# A tarefa entregue a um agente anda, mesmo que o arquivo do plano ainda não diga
retrato = retrato_de(2)
plano = retrato["planos"][0]
for t in plano["tarefas"]:
    t.update(estado="pendente", inicio="", inicioFonte="")
entregue = plano["tarefas"][-1]["id"]
retrato["agora"] = [{"plano": plano["id"], "tarefa": entregue, "frente": 2, "quem": "Beto", "agente": "pleno",
                     "desde": retrato["lidoEm"], "ultimo": retrato["lidoEm"], "semNoticia": False, "fonte": "agente"}]
ditos = [cartoes.faixas(plano, retrato)[1].alt, cartoes.numeros(retrato)[1].alt,
         grafo.etapas(cartoes.ao_vivo(plano, retrato))[0].alt]
retrato["agora"][0]["semNoticia"] = True
calado = cartoes.numeros(retrato)[1].alt
conferir("a tarefa entregue a um agente anda nos cartões, nos números e no grafo, e a sem notícia não",
         "agora em " + entregue in ditos[0] and "1 andando agora" in ditos[1] and "1 andando" in ditos[2]
         and "nenhuma andando agora" in calado, (ditos[:2], ditos[2][:90], calado))

# Muitas etapas: o grafo se divide, e não encolhe nem corta
retrato = retrato_de(7, etapas=10)
plano = retrato["planos"][0]
largo = grafo.etapas(plano)[0]
conferir("com 7 faixas e 10 etapas o grafo fica na largura do README, em blocos, com tudo nele",
         largo.largura == cartoes.CHEIO and not defeitos(largo)
         and set(re.findall(r"etapa \d+", escrito(largo))) == {"etapa %d" % i for i in range(1, 11)}
         and {t["id"] for t in plano["tarefas"]} <= set(re.findall(r"T-\d+", escrito(largo))),
         (largo.largura, defeitos(largo)[:4]))


def mutante(tmp, nome, arquivo, trecho, troca):
    """Os dois módulos de uma cópia do pacote com o trecho trocado."""
    pacote = os.path.join(tmp, nome)
    shutil.copytree(os.path.join(RAIZ, "instalador", "painel"), pacote, ignore=shutil.ignore_patterns("__pycache__"))
    caminho = os.path.join(pacote, "desenho", arquivo)
    with open(caminho, encoding="utf-8") as a:
        codigo = a.read()
    conferir("o mutante %s acha o trecho" % nome, codigo.count(trecho) == 1, codigo.count(trecho))
    with open(caminho, "w", encoding="utf-8") as a:
        a.write(codigo.replace(trecho, troca))
    return tuple(importlib.import_module("%s.desenho.%s" % (nome, m)) for m in ("cartoes", "grafo"))


# O plano do topo
def do_topo(*planos, agora=""):
    achado = cartoes.atual({"planos": [{"id": i, "estado": e} for i, e in planos],
                            "agora": [{"plano": agora}] if agora else []})
    return achado and achado["id"]


um, dois, espera = ("um", "em execução"), ("dois", "em execução"), ("espera", "aprovado")
conferir("o topo mostra o plano que tem tarefa andando", do_topo(um, dois, agora="dois") == "dois")
conferir("sem tarefa andando, o primeiro em execução, e depois o aprovado",
         (do_topo(espera, um, dois), do_topo(espera), do_topo(("x", "concluído"), agora="x")) == ("um", "espera", None))


# As versões erradas são reprovadas
tmp = tempfile.mkdtemp(prefix="cartoes-mutante-")
sys.path.append(tmp)
try:
    for nome, arquivo, trecho, troca in (
            ("sem_terceiro_cartao", "cartoes.py", 'for f in plano["frentes"]]\n    sobe',
             'for f in plano["frentes"][:2]]\n    sobe'),
            ("sem_terceira_no_grafo", "grafo.py", 'for faixa in plano["frentes"]:', 'for faixa in plano["frentes"][:2]:')):
        conferir("a versão que corta a terceira faixa é reprovada (%s)" % nome,
                 sumidos(*mutante(tmp, nome, arquivo, trecho, troca)))
    for nome, arquivo, trecho, troca in (
            ("caixas_juntas", "grafo.py", "BH, VR = 22, 10, 92, 18", "BH, VR = 22, 10, 92, -18"),
            ("titulo_solto", "grafo.py", 'largura - 18, 12.5, 500, 2 if', 'largura + 60, 12.5, 500, 2 if')):
        conferir("a conferência das caixas reprova a versão errada (%s)" % nome,
                 sobreposicoes(*mutante(tmp, nome, arquivo, trecho, troca)))
finally:
    sys.path.remove(tmp)
    shutil.rmtree(tmp, ignore_errors=True)

print("painel-cartoes: %d passaram, %d falharam" % (TOTAL - len(FALHAS), len(FALHAS)))
sys.exit(1 if FALHAS else 0)
