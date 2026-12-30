#!/usr/bin/env python3
"""Prova as telas do painel: com o exemplo, um dev, sete frentes, o vazio e 80 planos com 800 tarefas, elas saem
inteiras, todo link leva a um arquivo, toda imagem existe e tem texto alternativo, nenhuma passa de 500 KB, o que
não se sabe não vira zero e o texto dos outros não vira código. Uso: python3 tests/painel-telas.test.py
"""
import copy
import html
import json
import os
import re
import shutil
import sys
import tempfile
from urllib.parse import unquote

RAIZ = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, RAIZ)
sys.dont_write_bytecode = True
from instalador.painel import contrato, frases, terminal  # noqa: E402
from instalador.painel.desenho import cartoes, letras, telas, tempo  # noqa: E402

FALHAS = []
TOTAL = 0
FRETE = "251216-frete-por-regiao"
MENU = ["Agora", "Planos", "Frentes", "Mensagens", "Linha do tempo", "Produto", "Ambiente"]
PARTES = ["Pede atenção", "Onde mora", "Assistentes", "Modelos", "Travas e avisos", "Permissões", "Servidores MCP",
          "Agentes", "Skills", "Extras", "Ganchos do git", "Instruções", "Consumo"]
with open(os.path.join(RAIZ, "tests", "painel", "exemplo.json"), encoding="utf-8") as arquivo:
    EXEMPLO = json.load(arquivo)


def conferir(nome, ok, detalhe=""):
    global TOTAL
    TOTAL += 1
    if not ok:
        FALHAS.append(nome)
        print("FALHA  %s%s" % (nome, " | %s" % (detalhe,) if detalhe else ""))


def exemplo():
    return copy.deepcopy(EXEMPLO)


def com_faixas(n):
    """O exemplo com o primeiro plano em `n` faixas; com uma, sem recado e sem ninguém longe."""
    r = exemplo()
    plano = r["planos"][0]
    plano["devs"] = n
    plano["frentes"] = [{"n": None if n == 1 else i, "pessoa": "Ana" if n == 1 else "Pessoa %d" % i, "titulo": "",
                         "orientacao": ""} for i in range(1, n + 1)]
    for i, tarefa in enumerate(plano["tarefas"]):
        tarefa["frente"] = plano["frentes"][i % n]["n"]
    for parte in ("agora", "acontecimentos", "mensagens"):
        for item in r[parte]:
            if item["plano"] == plano["id"]:
                tarefa = next((t for t in plano["tarefas"] if t["id"] == item.get("tarefa")), None)
                item["frente"] = tarefa["frente"] if tarefa else plano["frentes"][0]["n"]
                if parte == "agora":
                    item["quem"] = contrato.nome_da_faixa(contrato.faixa_da_tarefa(plano, tarefa))
    r["longe"] = []
    if n == 1:
        r["mensagens"], r["espera"], r["ambiente"]["atencao"] = [], [], []
        r["acontecimentos"] = [a for a in r["acontecimentos"] if a["tipo"] != "mensagem"]
    return r


def muitos():
    """80 planos e 800 tarefas, com três acontecimentos por tarefa."""
    r = exemplo()
    molde, tarefa = r["planos"][-1], r["planos"][0]["tarefas"][0]
    r["planos"], r["agora"], r["longe"], r["espera"], r["mensagens"], r["acontecimentos"] = [], [], [], [], [], []
    for i in range(80):
        p = copy.deepcopy(molde)
        dia = "2026-%02d-%02d" % (1 + i % 12, 1 + i % 28)
        p.update(id="%03d-plano" % i, titulo="Plano número %d da loja" % i, data=dia, atividade="",
                 estado="em execução" if i < 2 else "concluído", resumo="Um resumo comprido do que se fez. " * 8,
                 arquivo="docs/plans/%03d-plano.md" % i, devs=1,
                 frentes=[{"n": None, "pessoa": "Ana", "titulo": "", "orientacao": ""}])
        p["tarefas"] = [dict(tarefa, id="T-%d" % (1000 + i * 10 + k), frente=None, depende=[], criterios=[])
                        for k in range(10)]
        p["etapas"] = [[t["id"] for t in p["tarefas"]]]
        r["planos"].append(p)
        for t in p["tarefas"]:
            r["acontecimentos"] += [{"quando": "%sT10:00:00-03:00" % dia, "tipo": tipo, "pessoa": "Ana",
                                     "frente": None, "plano": p["id"], "tarefa": t["id"],
                                     "texto": "feat: entrega %s de %s, com a descrição inteira" % (t["id"], p["id"]),
                                     "ref": "abc1234", "fonte": "historia"} for tipo in ("comeco", "commit", "tarefa")]
    r["acontecimentos"].sort(key=lambda a: a["quando"], reverse=True)
    return r


def arquivos_do_projeto(r):
    produto = r["produto"]
    nomes = [p["arquivo"] for p in r["planos"]] + [x["arquivo"] for x in r["espera"]]
    nomes += [x["arquivo"] for x in produto["documentos"] + produto["funcionalidades"]]
    nomes += [produto["estado"]["arquivo"]] + [x["arquivo"] for x in r["ambiente"]["instrucoes"]]
    return sorted(set(filter(None, nomes)))


def alvos(t):
    """Todos os endereços de link e de imagem de uma tela."""
    achados = re.findall(r'(?:href|src)="([^"]*)"', t) + re.findall(r"\]\(([^)\s]+)\)", t)
    return [unquote(html.unescape(a)) for a in achados]


def quebrados(r, saida, pasta_do_painel=".git/prumo/painel"):
    """Os links e imagens que não levam a arquivo, com as telas gravadas num projeto de verdade."""
    projeto = tempfile.mkdtemp(prefix="painel-telas-")
    try:
        painel = os.path.join(projeto, pasta_do_painel)
        arquivos = {os.path.join(projeto, a): "x" for a in arquivos_do_projeto(r)}
        arquivos.update({os.path.join(painel, caminho): t for caminho, t in saida.items()})
        for caminho, t in arquivos.items():
            os.makedirs(os.path.dirname(caminho), exist_ok=True)
            with open(caminho, "w", encoding="utf-8") as f:
                f.write(t)
        return sorted({(caminho, a) for caminho, t in saida.items() if caminho.endswith(".md") for a in alvos(t)
                       if not os.path.isfile(os.path.join(painel, os.path.dirname(caminho), a))})
    finally:
        shutil.rmtree(projeto)


def visivel(t):
    """O texto que a pessoa lê: sem marcação, com as entidades desfeitas."""
    return html.unescape(re.sub(r"<[^>]*>", " ", re.sub(r"</?span>", "", t))).replace("\u2060", "")


def alternativos(t):
    return [html.unescape(a) for a in re.findall(r'alt="([^"]*)"', t)]


def tudo(t):
    return visivel(t) + " " + " ".join(alternativos(t))


def paginas(saida, nome):
    """O texto de uma tela, com as continuações dela."""
    base = nome[:-3]
    return "\n".join(saida[c] for c in sorted(saida) if c == nome or c.startswith(base + ".parte-"))


def zeros(saida):
    """Os zeros que a pessoa leria, fora das horas, datas, números e valores."""
    achados = []
    for caminho, t in saida.items():
        if caminho.endswith(".md"):
            corpo = tudo(t.split("\n---\n")[0])
            achados += [(caminho, corpo[max(0, m.start() - 30):m.end() + 20])
                        for m in re.finditer(r"(?<![\w:,./-])0(?![\w:,./-])", corpo)]
    return achados


CENARIOS = (("exemplo", exemplo()), ("um dev", com_faixas(1)), ("sete", com_faixas(7)), ("vazio", contrato.vazio()),
            ("80 planos", muitos()))
SAIDAS = {}
for nome, r in CENARIOS:
    conferir("%s: o retrato está certo" % nome, not contrato.conferir(r), contrato.conferir(r)[:3])
    antes = copy.deepcopy(r)
    saida = SAIDAS[nome] = telas.desenhar(r)
    md = {c: t for c, t in saida.items() if c.endswith(".md")}
    conferir("%s: desenhar não muda o que recebe" % nome, r == antes)
    fixas = {"README.md"} | {"telas/%s.md" % a for a, _ in telas.MENU[1:]}
    conferir("%s: as telas saem inteiras" % nome, fixas <= set(md)
             and sum(c.startswith("telas/plano-") and ".parte-" not in c for c in md) == len(r["planos"]))
    ruins = quebrados(r, saida)
    conferir("%s: todo link leva a um arquivo que existe" % nome, not ruins, ruins[:5])
    imagens = [i for t in md.values() for i in re.findall(r"<img [^>]*>", t)]
    conferir("%s: toda imagem existe e tem texto alternativo" % nome, bool(imagens) and all(
        re.search(r'alt="[^"]+"', i) and "img/" + re.search(r'img/([^"]+)"', i).group(1) in saida for i in imagens))
    grandes = [c for c, t in saida.items() if len(t.encode("utf-8")) > 500 * 1024]
    conferir("%s: nenhuma passa de 500 KB" % nome, not grandes, grandes)
    lido = frases.quando(r["lidoEm"])
    for caminho, t in md.items():
        menu = [a.replace(" (tela atual)", "") for a in alternativos(t)]
        conferir("%s, %s: o menu é o mesmo" % (nome, caminho), [a for a in menu if a in MENU][:7] == MENU, menu[:9])
        conferir("%s, %s: diz de onde leu, quando e a última busca" % (nome, caminho),
                 ("Lido em " + lido if lido else "Não se sabe quando foi lido") in t
                 and ("Última busca no servidor" if r["projeto"]["servidor"] or r["projeto"]["buscadoEm"]
                      else "Sem servidor") in t)
r = exemplo()
r["projeto"]["servidor"] = ""
buscou = frases.rodape(r)
r["projeto"]["buscadoEm"] = ""
nunca = frases.rodape(r)
conferir("quem buscou não lê que não há servidor, mesmo sem o endereço para mostrar",
         "Última busca no servidor: %s." % frases.quando(EXEMPLO["projeto"]["buscadoEm"]) in buscou
         and not any("Sem servidor" in x for x in buscou)
         and "Sem servidor: só aparece o que há neste computador." in nunca, (buscou, nunca))

internos = re.findall(r"\b(?:Retrato|[Ff]aixas?|[Ff]atos?|[Dd]egraus?|[Gg]atilhos?)\b",
                      " ".join(tudo(t) for c, t in SAIDAS["vazio"].items() if c.endswith(".md")))
conferir("nenhum termo interno nas frases do painel", not internos, internos)

# 80 planos: nenhum plano nem acontecimento some
grande = SAIDAS["80 planos"]
lista = paginas(grande, "telas/planos.md")
meses = re.findall(r"<summary>\w{3} de 2026[^<]*: \d+ planos?</summary>", html.unescape(lista))
conferir("os planos fechados se recolhem por mês, sem cortar nenhum",
         all("(plano-%03d-plano.md)" % i in lista for i in range(80)) and len(meses) == 12, len(meses))
r = muitos()
r["acontecimentos"] = [a for a in r["acontecimentos"] for _ in range(3)]
maior = telas.desenhar(r)
linhas_de_hora = len(re.findall(r"^\| \d\d:\d\d \|", paginas(maior, "telas/linha-do-tempo.md"), re.M))
grandes = [c for c, t in maior.items() if len(t.encode("utf-8")) > 500 * 1024]
ruins = quebrados(r, maior)
conferir("a linha do tempo grande continua em outra página, sem perder acontecimento",
         "telas/linha-do-tempo.parte-2.md" in maior and linhas_de_hora == 7200 and not grandes and not ruins,
         (linhas_de_hora, grandes, ruins[:3]))

# A tela Produto
r = exemplo()
saida = SAIDAS["exemplo"]
produto = saida["telas/produto.md"]
lido = visivel(produto)
estado = r["produto"]["estado"]
arquivos = [estado["arquivo"]] + [f["arquivo"] for f in r["produto"]["funcionalidades"]]
conferir("a tela Produto traz a direção, as perguntas, as funcionalidades e as regras",
         estado["direcao"] in lido and all(q["texto"] in lido for q in estado["perguntas"] if q["aberta"])
         and all(f["titulo"] in lido and f["estado"] in lido for f in r["produto"]["funcionalidades"])
         and all(x["titulo"] in lido for x in r["produto"]["regras"])
         and all("](../../../../%s)" % a in produto for a in arquivos))

outra = telas.desenhar(r, raiz="../../../../..")
ruins = quebrados(r, outra, ".git/worktrees/outra/prumo/painel")
conferir("numa segunda pasta de trabalho, todo link leva a um arquivo que existe", not ruins, ruins[:4])

# A tela Agora
agora = saida["README.md"]
primeira = frases.agora(r)
lido = visivel(agora)
conferir("a tela Agora diz quem faz o quê e quem espera por quem",
         any(primeira in a for a in alternativos(agora)) and "Ana está na T-104" in primeira
         and "esperam por Ana" in primeira and frases.longe(r["longe"][0]) in lido
         and all(frases.espera(e) in lido and e["dizer"] in lido for e in r["espera"]))

# Com dois planos abertos divididos com a mesma pessoa, a tela Agora fala dela uma vez, com o envio mais novo
dois = exemplo()
beto = dois["longe"][0]
horas = ("2026-12-10T09:00:00-03:00", "2026-12-17T18:00:00-03:00", "")
dois["longe"] = [dict(beto, plano="p%d" % i, ultimo=hora) for i, hora in enumerate(horas)]
for tela in (visivel(telas.desenhar(dois)["README.md"]), terminal.tela("agora", dois, 120)):
    junto = " ".join(tela.split())
    conferir("a tela Agora diz uma vez que o computador de cada pessoa não se vê daqui, com o envio mais novo",
             junto.count("no computador de %s não se vê daqui" % beto["quem"]) == 1
             and "o último envio é de 17 dez, " in junto, junto)

# As mensagens
mensagens = visivel(saida["telas/mensagens.md"])
de_recado = " ".join(a for a in alternativos(saida["telas/mensagens.md"]) if a.startswith("Mensagem "))


def na_tabela(m):
    cabeca = r"%s\s+%s\s+para %s\s+%s\s+%s\s+\|\s+%s" % (m["id"], m["de"], m["para"], frases.quando(m["quando"]),
                                                        m["estado"], re.escape(m["texto"]))
    respostas = all(re.search(r"↳\s+%s\s+, %s: %s" % (x["de"], frases.quando(x["quando"]), re.escape(x["texto"])),
                              mensagens) for x in m["respostas"])
    return bool(re.search(cabeca, mensagens)) and respostas


conferir("cada mensagem traz de quem, para quem, a hora e se foi respondida",
         all(na_tabela(m) and "Mensagem %s de %s para %s" % (m["id"], m["de"], m["para"]) in de_recado
             for m in r["mensagens"]), mensagens[:600])
um = SAIDAS["um dev"]
conferir("um dev só: a tela diz que não há com quem trocar recados",
         "Não há com quem trocar recados" in um["telas/mensagens.md"])
quem = um["telas/frentes.md"]
numeradas = re.findall(r"[Ff]rente \d|\d+ frentes?\b", " ".join(tudo(t) for c, t in um.items() if c.endswith(".md")))
conferir("um dev só: a tela Frentes fala da pessoa",
         "# Quem conduz" in quem and "Ana conduz os planos abertos." in quem and not numeradas, numeradas)
r = exemplo()
antigo = dict(r["mensagens"][0], id="M-99", texto="Isto já passou.", estado="sem resposta",
              plano=next(p["id"] for p in r["planos"] if p["estado"] == "concluído"))
r["mensagens"].append(antigo)
com_antigo = telas.desenhar(r)
r["mensagens"] = [antigo]
so_antigo = telas.desenhar(r)
conferir("o recado de um plano que acabou fica no histórico, e não pede resposta",
         "Isto já passou." not in tudo(com_antigo["README.md"]) + tudo(so_antigo["README.md"])
         and "4 recados, 1 sem resposta." in com_antigo["telas/mensagens.md"]
         and all("1 recado guardado." in t and "Isto já passou." in visivel(t)
                 for t in (com_antigo["telas/mensagens.md"], so_antigo["telas/mensagens.md"])))
sete = SAIDAS["sete"]
conferir("sete frentes: cada uma tem a sua parte na tela Frentes",
         all("### Pessoa %d" % i in sete["telas/frentes.md"] for i in range(1, 8)))

# A hora anotada nesta máquina
r = exemplo()
r["acontecimentos"][0]["fonte"] = "maquina"
r["planos"][0]["tarefas"][0]["fimFonte"] = "maquina"
marcado = telas.desenhar(r)
marca = "(anotado nesta máquina)"
conferir("a hora do registro leva a marca",
         all(marca in marcado[c] for c in ("telas/linha-do-tempo.md", "README.md", "telas/plano-%s.md" % FRETE))
         and marca not in SAIDAS["exemplo"]["README.md"])

# A linha do tempo sem nenhum horário: diz por quê, e não desenha uma caixa vazia
r = exemplo()
for p in r["planos"]:
    for t in p["tarefas"]:
        t.update(inicio="", inicioFonte="", fim="", fimFonte="")
r["agora"], r["acontecimentos"], r["mensagens"], r["espera"] = [], [], [], []
semhora = telas.desenhar(r)
r = exemplo()
r["mensagens"], r["espera"], r["agora"], r["lidoEm"] = [], [], [], "2027-03-01T10:00:00-03:00"
for t in (t for p in r["planos"] for t in p["tarefas"] if t["estado"] == "andamento"):
    t["estado"] = "pendente"
tarde = telas.desenhar(r)
conferir("sem horário não há desenho, e a tela diz por quê",
         "Ainda não há acontecimento" in semhora["telas/linha-do-tempo.md"]
         and not any("Linha do tempo de" in t for t in semhora.values())
         and "Sem desenho: não houve nada nos últimos 7 dias." in tarde["README.md"])


# A linha do tempo desenhada: uma coluna por dia, uma linha por pessoa
def formas(svg):
    """(retângulos sem a moldura, textos), cada um com a caixa que ocupa: (x0, y0, x1, y1)."""
    retangulos, textos = [], []
    for x, y, w, h, cls in re.findall(r'<rect x="([^"]*)" y="([^"]*)" width="([^"]*)" height="([^"]*)" '
                                      r'rx="[^"]*" class="([^"]*)"', svg):
        if cls != "moldura":
            retangulos.append((float(x), float(y), float(x) + float(w), float(y) + float(h)))
    for x, y, tam, peso, cls, resto, dito in re.findall(
            r'<text x="([^"]*)" y="([^"]*)" font-size="([^"]*)" font-weight="(\d+)" class="([^"]*)"([^>]*)>'
            r'([^<]*)</text>', svg):
        x, y, tam, dito = float(x), float(y), float(tam), html.unescape(dito)
        fixa = re.search(r'textLength="([^"]*)"', resto)
        w = float(fixa.group(1)) if fixa else letras.largura(dito, tam, int(peso), cls.endswith(" m"))
        textos.append({"caixa": (x, y - .8 * tam, x + w, y + .2 * tam), "x": x, "y": y, "tam": tam,
                       "peso": int(peso), "cls": cls, "dito": dito})
    return retangulos, textos


def cruzados(caixas):
    return [(a, b) for i, a in enumerate(caixas) for b in caixas[i + 1:]
            if a[0] < b[2] - .1 and b[0] < a[2] - .1 and a[1] < b[3] - .1 and b[1] < a[3] - .1]


ETIQUETA = re.compile(r"(?:! )?(T-\d+…?)$")
CURTA = re.compile(r"(\d+) (\w{3})$")


def fora_do_lugar(d):
    """O que cruza, sai da caixa, sai da coluna do dia ou sai do desenho."""
    retangulos, textos = formas(d.svg)
    ruins = cruzados(retangulos) + cruzados([t["caixa"] for t in textos])
    alto = float(re.search(r'height="(\d+)"', d.svg).group(1))
    ruins += [c for c in retangulos + [t["caixa"] for t in textos]
              if c[0] < 1 or c[2] > d.largura - 1 or c[1] < 0 or c[3] > alto]
    if d.largura == cartoes.CHEIO:
        col = (cartoes.CHEIO - 2 * tempo.ESQ) / 7
        cortes = [tempo.ESQ + i * col for i in range(1, 7)]
    else:
        cortes = [tempo.DATA - 2]
    colunas = retangulos + [t["caixa"] for t in textos if t["tam"] != 13]
    ruins += [(c, corte) for c in colunas for corte in cortes if c[0] < corte < c[2]]
    for t in textos:
        if ETIQUETA.match(t["dito"]):
            a = t["caixa"]
            if not any(r[0] <= a[0] and a[2] <= r[2] and r[1] <= t["y"] <= r[3] for r in retangulos):
                ruins.append(("fora da etiqueta", t["dito"]))
    return ruins


def celulas(d):
    """{(pessoa, "16 dez"): (etiquetas, quantas no "e mais N", o número grande)}, lido do desenho largo."""
    textos = formas(d.svg)[1]
    col = (cartoes.CHEIO - 2 * tempo.ESQ) / 7
    datas = [t["dito"] for t in textos if t["y"] < 30 and CURTA.match(t["dito"])]
    nomes = sorted((t["y"], t["dito"].split(" · ")[0]) for t in textos if t["tam"] == 13)
    achado = {}
    for t in textos:
        etiqueta, resto = ETIQUETA.match(t["dito"]), re.match(r"e mais (\d+)$", t["dito"])
        if etiqueta or resto or t["tam"] == 24:
            nome = [n for y, n in nomes if y < t["y"]][-1]
            meio = (t["caixa"][0] + t["caixa"][2]) / 2
            c = achado.setdefault((nome, datas[int((meio - tempo.ESQ) // col)]), [[], 0, 0])
            if etiqueta:
                c[0].append(etiqueta.group(1))
            elif resto:
                c[1] = int(resto.group(1))
            else:
                c[2] = int(t["dito"])
    return achado


def esperadas(r):
    """{(pessoa, "16 dez"): {id: estado}} das tarefas com dia conhecido."""
    certo = {}
    for p in r["planos"]:
        for t in cartoes.ao_vivo(p, r)["tarefas"]:
            dia = {"concluida": t["fim"], "parada": t["fim"] or t["inicio"], "andamento": r["lidoEm"]}.get(t["estado"])
            if dia:
                nome = contrato.nome_da_faixa(contrato.faixa_da_tarefa(p, t))
                certo.setdefault((nome, frases.dia(dia[:10])), {})[t["id"]] = t["estado"]
    return certo


def conta_certa(r, d):
    """As etiquetas mais o "e mais N" são as tarefas do dia, o número grande são as prontas, e a que está em
    andamento ou parada só fica de fora quando nenhuma pronta está à mostra."""
    certo, ruins = esperadas(r), []

    def inteiro(nome):
        """O desenho corta o nome longo; o esperado o traz inteiro."""
        return next((n for n, _ in certo if " ".join(n.split()).startswith(nome.rstrip("…"))), nome)

    achado = {(inteiro(nome), dia): c for (nome, dia), c in celulas(d).items()}
    for chave in set(certo) | set(achado):
        do_dia = certo.get(chave, {})
        etiquetas, mais, grande = achado.get(chave) or [[], 0, 0]
        mostradas = [do_dia.get(i) for i in etiquetas]
        prontas = sum(e == "concluida" for e in do_dia.values())
        urgentes = [i for i, e in do_dia.items() if e != "concluida" and i not in etiquetas]
        if None in mostradas or len(etiquetas) + mais != len(do_dia) or grande != prontas \
                or (urgentes and "concluida" in mostradas):
            ruins.append((chave, etiquetas, mais, grande, len(do_dia), urgentes))
    return ruins


def vinte():
    """O exemplo com um dia de 20 tarefas da Ana, mais uma parada e a em andamento, e muito commit."""
    r = exemplo()
    plano = r["planos"][0]
    molde = plano["tarefas"][0]
    plano["tarefas"] += [dict(molde, id="T-%d" % (400 + i), fim=r["lidoEm"], depende=[]) for i in range(20)]
    plano["tarefas"].append(dict(molde, id="T-499", estado="parada", fim=r["lidoEm"], depende=[]))
    commit = next(a for a in r["acontecimentos"] if a["tipo"] == "commit")
    r["acontecimentos"] += [commit] * 1234
    return r


def numero_longo():
    r = vinte()
    for i, t in enumerate(t for p in r["planos"] for t in p["tarefas"]):
        t["id"] = "T-%d" % (12345 + i)
    r["agora"] = []
    return r


def nome_longo():
    r = exemplo()
    r["planos"][0]["frentes"][0]["pessoa"] = "Ana Maria dos Santos Albuquerque de Vasconcelos " * 3
    r["planos"][0]["frentes"][0]["titulo"] = "cálculo, API e tudo o mais que existe " * 3
    return r


def linhas_do_desenho(r, estreito=False):
    return tempo.desenhar(r, estreito)[0]


def informado(d):
    """O que um desenho conta: quantas tarefas, os números grandes, os commits e os recados."""
    ditos = [(t["dito"], t["tam"]) for t in formas(d.svg)[1]]
    mais = [int(m.group(1)) for m in (re.match(r"e mais (\d+)$", x) for x, _ in ditos) if m]
    return (sum(bool(ETIQUETA.match(x)) for x, _ in ditos) + sum(mais), sorted(x for x, tam in ditos if tam == 24),
            sorted(x for x, _ in ditos if re.match(r"\d+ (commit|recado)s?$", x)))


CASOS = (("uma pessoa", com_faixas(1)), ("duas", exemplo()), ("sete", com_faixas(7)), ("20 num dia", vinte()),
         ("número longo", numero_longo()), ("nome longo", nome_longo()))
for nome, r in CASOS:
    largo, estreito = linhas_do_desenho(r)[0], linhas_do_desenho(r, True)[0]
    ruins = fora_do_lugar(largo) + fora_do_lugar(estreito)
    conferir("linha do tempo, %s: nada cruza, sai da caixa ou sai da coluna" % nome,
             not ruins and (largo.largura, estreito.largura) == (716, 356), ruins[:3])
    ruins = conta_certa(r, largo)
    conferir("linha do tempo, %s: as etiquetas mais o \"e mais N\" são a contagem do dia" % nome,
             not ruins and celulas(largo), ruins[:3])
    conferir("linha do tempo, %s: o celular conta o mesmo que o desenho largo" % nome,
             informado(estreito) == informado(largo), (informado(estreito), informado(largo)))
    ditos = [t["dito"] for d in (largo, estreito) for t in formas(d.svg)[1]]
    inventadas = [x for x in ditos if re.search(r"\bhoje\b|\d\dh\b|\b\dh\b|\d:\d\d", x)]
    conferir("linha do tempo, %s: nem \"hoje\" nem hora" % nome, not inventadas, inventadas[:4])

longe = [t for d in (linhas_do_desenho(vinte())[0],) for t in formas(d.svg)[1] if t["dito"] in ("! T-499", "T-104")]
conferir("a parada e a que está em andamento não caem no \"e mais N\"",
         len(longe) == 2 and [t["cls"] for t in longe] == ["erro m", "preto m"], longe)
cabecalho = [t["dito"] for t in formas(linhas_do_desenho(exemplo())[0].svg)[1] if t["y"] < 30]
conferir("o cabeçalho traz o dia da semana e a data, também no último dia",
         cabecalho == ["sáb", "12 dez", "dom", "13 dez", "seg", "14 dez", "ter", "15 dez", "qua", "16 dez",
                       "qui", "17 dez", "sex", "18 dez"], cabecalho)


def sem_hora(valor):
    """O mesmo retrato em que toda fonte só disse o dia."""
    if isinstance(valor, dict):
        return {k: sem_hora(v) for k, v in valor.items()}
    if isinstance(valor, list):
        return [sem_hora(v) for v in valor]
    return valor[:10] if isinstance(valor, str) and re.match(r"\d{4}-\d\d-\d\dT", valor) else valor


r = exemplo()
r["planos"][0]["tarefas"][0]["fim"] = "2026-12-16T23:00:00-03:00"  # a T-101 acaba depois da T-102
conferir("a hora não muda o desenho: a tarefa que só tem o dia entra como as outras, na ordem do número",
         all(linhas_do_desenho(sem_hora(r), e)[0].svg == linhas_do_desenho(r, e)[0].svg for e in (False, True)))
r = exemplo()
r["planos"][0]["tarefas"][0]["fim"] = ""
sem_dia = sum(t["estado"] == "concluida" and not t["fim"] for p in r["planos"] for t in p["tarefas"])
frase = "Fora do desenho, sem o dia anotado: %d tarefas prontas." % sem_dia
saida = telas.desenhar(r)
desenhadas = sum(len(c[0]) + c[1] for c in celulas(tempo.desenhar(r)[0][0]).values())
conferir("a tarefa pronta sem dia fica fora do desenho e vai dita em texto",
         sem_dia > 1 and frase in saida["README.md"] and frase in saida["telas/linha-do-tempo.md"]
         and desenhadas == sum(len(x) for x in esperadas(r).values()), (sem_dia, desenhadas))

dito = linhas_do_desenho(exemplo())[0].alt
conferir("o texto alternativo traz os totais, e por pessoa quando há mais de uma",
         dito.startswith("Linha do tempo de 12 dez a 18 dez: 4 tarefas prontas, 2 em andamento, 1 parada, ")
         and " Ana: 2 tarefas prontas, 1 em andamento, 1 parada" in dito
         and " Beto: 2 tarefas prontas, 1 em andamento" in dito
         and "Ana:" not in linhas_do_desenho(com_faixas(1))[0].alt, dito)

celular = [t["dito"] for t in formas(linhas_do_desenho(exemplo(), True)[0].svg)[1]]
datas = [x for x in celular if CURTA.match(x) or re.match(r"\d+ a \d+ \w{3}$", x)]
conferir("no celular, um dia por linha, do mais novo ao mais antigo, e os vazios juntos numa só",
         datas == ["18 dez", "17 dez", "16 dez", "12 a 15 dez"] * 2, datas)


def legenda(r):
    return tempo.desenhar(r)[1]


r = exemplo()
for t in (t for p in r["planos"] for t in p["tarefas"] if t["estado"] in ("andamento", "parada")):
    t["estado"] = "pendente"
r["agora"] = []
conferir("a legenda só diz as cores que aparecem",
         legenda(exemplo()) == "Cada etiqueta é uma tarefa (cheia: pronta; amarela: em andamento; contorno vermelho "
                               "com “!”: parada)."
         and legenda(r) == "Cada etiqueta é uma tarefa (cheia: pronta)."
         and legenda(exemplo()) in SAIDAS["exemplo"]["README.md"], (legenda(exemplo()), legenda(r)))

# Várias semanas: a mais nova à vista, as outras recolhidas, sem perder tarefa
r = exemplo()
antiga = next(t for p in r["planos"][1:] for t in p["tarefas"] if t["estado"] == "concluida")
antiga.update(fim="2026-11-03")
commit = next(a for a in r["acontecimentos"] if a["tipo"] == "commit")
r["acontecimentos"].append(dict(commit, quando="2026-10-01T09:00:00-03:00"))
tela = telas.desenhar(r)["telas/linha-do-tempo.md"]
a_vista = re.sub(r"(?s)<details>.*?</details>", "", tela)
abertas = [a for a in alternativos(a_vista) if a.startswith("Linha do tempo de")]
todas = [a.split(":")[0] for a in alternativos(tela) if a.startswith("Linha do tempo de")]
conferir("só a semana mais nova fica à vista, e as anteriores, recolhidas, da mais nova à mais antiga",
         len(abertas) == 1 and abertas[0].startswith("Linha do tempo de 12 dez a 18 dez:")
         and "Semanas anteriores (2)" in tela and "No celular: as semanas anteriores" in tela
         and todas == ["Linha do tempo de %s" % x for x in  # a nova, larga e de celular; depois as antigas
                       ["12 dez a 18 dez"] * 2 + ["31 out a 6 nov", "26 set a 2 out"] * 2], (len(abertas), todas))
somadas = sum(len(c[0]) + c[1] for d in tempo.desenhar(r)[0] for c in celulas(d).values())
conferir("a soma das semanas é a das tarefas com dia conhecido",
         somadas == sum(len(x) for x in esperadas(r).values()), somadas)

# A tela Ambiente
ambiente = SAIDAS["exemplo"]["telas/ambiente.md"]
r = exemplo()
r["ambiente"]["modelos"].append({"assistente": "opencode", "papel": "forte", "modelo": "provedor/modelo-forte"})
r["ambiente"]["ganchos"].append(dict(r["ambiente"]["ganchos"][0], assistente="opencode"))
com_dois = telas.desenhar(r)["telas/ambiente.md"]
r = exemplo()
for parte in ("assistentes", "modelos", "agentes", "ganchos", "permissoes", "mcp", "skills"):
    chave = "id" if parte == "assistentes" else "assistente"
    r["ambiente"][parte] = [x for x in r["ambiente"][parte] if x[chave] == "claude"]
com_um = telas.desenhar(r)["telas/ambiente.md"]
posicoes = [ambiente.find("## " + p) for p in PARTES]
conferir("a tela Ambiente traz todas as partes, com um assistente e com os dois",
         all("## " + p in t for t in (ambiente, com_um, com_dois) for p in PARTES)
         and posicoes == sorted(posicoes) and "OpenCode" not in visivel(com_um)
         and "ligada no Claude Code e OpenCode" in visivel(com_dois) and "provedor/modelo-forte" in com_dois
         and all(g["faz"] in visivel(ambiente) for g in EXEMPLO["ambiente"]["ganchos"])
         and "Os ganchos do git estão ligados." in ambiente, [p for p, i in zip(PARTES, posicoes) if i < 0])
conferir("a tela Ambiente diz que só mostra o deste projeto", "Só mostra a configuração deste projeto." in ambiente)
r = exemplo()
r["ambiente"]["consumo"] = {"medidoEm": "", "unidade": "", "dias": [],
                            "comoMedir": "Para medir, rode npx @bsdesenv/prumo painel consumo."}
medir = telas.desenhar(r)["telas/ambiente.md"]
conferir("o consumo traz o dia da medida, ou como medir",
         "Medido em 18 dez" in ambiente and "medido em 18 dez" in " ".join(alternativos(ambiente))
         and "Para medir, rode" in visivel(medir) and "Medido em" not in medir)

# O que não se sabe nunca vira zero
r = exemplo()
for p in r["planos"]:
    p["historias"] = []  # "0 de 2 provados" é coisa que se sabe
    for t in p["tarefas"]:
        t.update(estado="", inicio="", inicioFonte="", fim="", fimFonte="", quem="", commits=[])
r["agora"], r["longe"], r["espera"], r["mensagens"], r["acontecimentos"] = [], [], [], [], []
r["ambiente"] = contrato.vazio()["ambiente"]
incerto = telas.desenhar(r)
achados = zeros(incerto) + zeros(SAIDAS["vazio"])
conferir("o que não se sabe não aparece como 0",
         not achados and "Não se sabe se os ganchos do git estão ligados." in incerto["telas/ambiente.md"], achados[:4])
r = exemplo()
r["limites"] = [{"onde": "plano do cupom", "texto": "o validador não aceitou o arquivo"}]
conferir("o que não deu para ler aparece em toda tela",
         all("o validador não aceitou o arquivo" in t for c, t in telas.desenhar(r).items() if c.endswith(".md")))
r["limites"] = [{"onde": "docs/plans/%d.md" % i, "texto": "sem tarefas"} for i in range(43)] + r["limites"]
muitos_lugares = telas.desenhar(r)["README.md"]
conferir("o mesmo motivo em 43 lugares é uma linha, e cada lugar fica na lista",
         muitos_lugares.count("sem tarefas") == 2 and "**Em 43 lugares:** sem tarefas" in muitos_lugares
         and all("- docs/plans/%d.md" % i in visivel(muitos_lugares) for i in range(43))
         and "**plano do cupom:**" in muitos_lugares)

# Crase de título: nos desenhos, sai o par e fica o texto
r = exemplo()
r["planos"][0]["titulo"] = "Frete do `painel`"
for tarefa in r["planos"][0]["tarefas"]:
    tarefa["titulo"] = "Ligar o `painel`"
for item in r["espera"]:
    item["titulo"] = "Ligar o `painel`"
for item in r["acontecimentos"]:
    if item["tipo"] in ("tarefa", "comeco", "plano"):
        item["texto"] = "Ligar o `painel`"
crases = telas.desenhar(r)
desenhos = {c: t for c, t in crases.items() if c.endswith(".svg")}
com_crase = [c for c, t in desenhos.items() if "`" in html.unescape(t)]
conferir("crase de título de plano ou de tarefa não aparece nos desenhos",
         not com_crase and any("Ligar o painel" in t for t in desenhos.values())
         and any("Frete do painel" in t for t in desenhos.values())
         and not any("&#96;painel" in t for t in crases.values()), com_crase[:4])

# Texto dos outros não vira código nem quebra tabela
HOSTIL = "<script>x()</script> [isca](https://mau.exemplo) | `crase` </details> @alguem $x$ \u202e](javascript:y)"
PERIGO = re.compile("<script|https://mau|\\]\\(javascript|@alguem|\\[isca\\]|`crase`|\u202e")
LIVRES = ("titulo", "texto", "resumo", "podeSair", "prova", "verifica", "resultado", "motivoParada", "executor",
          "orientacao", "dizer", "direcao", "restricoes", "termo", "significado", "porque", "md", "faz", "para",
          "modelo", "papel", "alvo", "onde", "fazer", "estadoTexto", "branch", "nome")


def plantar(valor, chave=""):
    """Põe o texto hostil em todo campo de texto livre do Retrato."""
    if isinstance(valor, dict):
        return {k: plantar(v, k) for k, v in valor.items()}
    if isinstance(valor, list):
        return [plantar(v, chave) for v in valor]
    return "%s %s" % (valor, HOSTIL) if chave in LIVRES and isinstance(valor, str) and valor else valor


def fora_do_bloco(t):
    """A tela sem os blocos de código cercados, onde nada é interpretado."""
    return re.sub(r"(?ms)^(`{3,})(?:text)?\n.*?^\1$", "", t)


r = plantar(exemplo())
r["projeto"]["lugar"], r["mensagens"] = exemplo()["projeto"]["lugar"], exemplo()["mensagens"]
for m in r["mensagens"]:
    m["texto"] += " " + HOSTIL
r["limites"] = [{"onde": HOSTIL, "texto": HOSTIL}]
hostil = {c: t for c, t in telas.desenhar(r).items() if c.endswith(".md")}
# No texto que é Markdown (o das specs e o dos planos), o link http continua link, pelo texto.markdown_seguro.
vazou = [(c, m.group()) for c, t in hostil.items()
         for m in [PERIGO.search(fora_do_bloco(re.sub(r'alt="[^"]*"|<a href="https://mau.exemplo">isca</a>', "", t)))]
         if m]
conferir("texto hostil não vira código, link nem menção", not vazou, vazou[:4])
tortas, abertos = [], []
for caminho, t in hostil.items():
    corpo, colunas = fora_do_bloco(t), 0
    if corpo.count("<details>") != corpo.count("</details>"):
        abertos.append(caminho)
    for l in corpo.split("\n"):
        colunas = (colunas or l.count("|")) if l.startswith("|") else 0
        if colunas and l.count("|") != colunas:
            tortas.append((caminho, l[:80]))
conferir("texto hostil não quebra tabela nem recolhido", not tortas and not abertos, (tortas[:3], abertos[:3]))

# A descrição longa é cortada, com o link do arquivo
r = exemplo()
r["planos"][0]["secoes"] = [{"titulo": "Longa", "md": "uma linha comprida de texto\n" * 40000}]
longa = telas.desenhar(r)["telas/plano-%s.md" % FRETE]
conferir("a descrição longa é cortada, com o link do arquivo",
         "o texto continua em [<code>docs/plans/251216-frete-por-regiao.md</code>]" in longa
         and len(longa) < 200000, len(longa))

print("painel-telas: %d de %d casos passaram" % (TOTAL - len(FALHAS), TOTAL))
sys.exit(1 if FALHAS else 0)
