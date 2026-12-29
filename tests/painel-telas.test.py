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
from instalador.painel import contrato, frases  # noqa: E402
from instalador.painel.desenho import telas  # noqa: E402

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
                 and ("Última busca no servidor" if r["projeto"]["servidor"] else "Sem servidor") in t)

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
conferir("a legenda só explica a seta quando há recado",
         "A seta é o recado" in SAIDAS["exemplo"]["README.md"] and "A seta é o recado" not in um["README.md"])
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
         and "Sem desenho: não houve nada com hora nos últimos 7 dias." in tarde["README.md"])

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
