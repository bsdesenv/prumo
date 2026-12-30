"""Os cartões do painel: o topo, o menu, os quatro números, um cartão por faixa do plano, por espera, por mensagem
e por plano, e o consumo por dia.

Nenhum deles pergunta quantos devs há: cada plano traz as faixas dele. Número que não se sabe sai como "—", com o
porquê embaixo, e nunca como 0. O texto que não cabe é cortado depois de uma palavra inteira; o texto inteiro está
no alternativo ou na tabela da tela.
"""
import re

from .. import contrato, frases
from . import letras, texto, traco

# A largura do README, a de meio README (que cabe no celular) e a de um número: dois números são um desenho.
CHEIO, CARTAO, NUMERO = 716, 356, 176
AMPLIA = 1.4  # o cartão de uma faixa só é o mesmo desenho, ampliado até a largura toda
ESTADOS = {"pendente": "pendente", "andamento": "agora", "concluida": "feita", "parada": "! parada", "": "sem estado"}

# A marca "prumo" do topo: o peso é o do traço; aqui ficam as quatro letras, o fio e o contorno.
_QUATRO_LETRAS = (
    "M70.4 150.0V-534.0H192.8L195.6 -420.4L183.2 -426.0Q203.2 -484.6 248.7 -515.3Q294.2 -546.0 354.8 -546.0"
    "Q431.0 -546.0 481.3 -508.2Q531.6 -470.4 556.7 -407.2Q581.8 -344.0 581.8 -267.0Q581.8 -190.4 556.5 -127.0"
    "Q531.2 -63.6 480.7 -25.8Q430.2 12.0 354.0 12.0Q314.2 12.0 279.7 -2.2Q245.2 -16.4 220.7 -42.2"
    "Q196.2 -68.0 186.0 -103.2L198.4 -113.2V150.0ZM324.0 -91.6Q382.2 -91.6 415.8 -138.2Q449.4 -184.8 449.4 -267.0"
    "Q449.4 -349.2 415.8 -395.8Q382.2 -442.4 324.0 -442.4Q285.2 -442.4 257.1 -422.8Q229.0 -403.2 213.7 -364.0"
    "Q198.4 -324.8 198.4 -267.0Q198.4 -209.2 213.4 -170.0Q228.4 -130.8 256.8 -111.2Q285.2 -91.6 324.0 -91.6Z "
    "M669.4 0.0V-534.0H789.0L793.8 -385.6L783.4 -388.2Q795.4 -465.0 828.7 -499.5Q862.0 -534.0 919.6 -534.0H969.2"
    "V-424.4H919.4Q878.2 -424.4 851.3 -412.3Q824.4 -400.2 810.9 -374.7Q797.4 -349.2 797.4 -307.6V0.0Z "
    "M1226.0 12.0Q1144.6 12.0 1097.5 -41.5Q1050.4 -95.0 1050.4 -190.2V-534.0H1178.4V-221.6"
    "Q1178.4 -154.6 1200.5 -123.3Q1222.6 -92.0 1268.8 -92.0Q1320.6 -92.0 1349.4 -126.5Q1378.2 -161.0 1378.2 -226.8"
    "V-534.0H1506.2V0.0H1388.6L1385.8 -146.6L1402.4 -141.6Q1389.6 -66.2 1344.6 -27.1Q1299.6 12.0 1226.0 12.0Z "
    "M1635.4 0.0V-534.0H1751.2L1755.4 -403.2L1742.6 -408.8Q1752.4 -452.0 1774.9 -482.5Q1797.4 -513.0 1829.8 -529.5"
    "Q1862.2 -546.0 1901.0 -546.0Q1968.8 -546.0 2010.9 -507.4Q2053.0 -468.8 2064.4 -402.0L2046.8 -401.8"
    "Q2055.6 -448.6 2077.7 -480.5Q2099.8 -512.4 2133.2 -529.2Q2166.6 -546.0 2208.6 -546.0"
    "Q2264.4 -546.0 2304.2 -522.7Q2344.0 -499.4 2365.4 -454.2Q2386.8 -409.0 2386.8 -343.4V0.0H2258.8V-309.8"
    "Q2258.8 -375.8 2236.6 -408.9Q2214.4 -442.0 2167.8 -442.0Q2137.2 -442.0 2115.3 -426.0Q2093.4 -410.0 2081.6 -379.7"
    "Q2069.8 -349.4 2069.8 -306.2V0.0H1951.4V-306.2Q1951.4 -371.6 1931.2 -406.8Q1911.0 -442.0 1862.0 -442.0"
    "Q1831.4 -442.0 1809.5 -426.0Q1787.6 -410.0 1775.5 -379.4Q1763.4 -348.8 1763.4 -306.2V0.0Z")
_NO_FIO = 'transform="translate(2733.5 907.6) scale(1.15) translate(-2733.5 -225.6)" d="%s"' % traco.PESO
MARCA = ('<svg x="24" y="18" width="150" height="62" viewBox="-40 -970.1 3075.8 1235.7" overflow="visible">'
         '<path %s class="halo" stroke-width="88"/><rect x="2712.7" y="-865.1" width="41.6" height="1190.6" class="ink"/>'
         '<circle cx="2733.5" cy="-865.1" r="65" class="ink"/><path d="%s" class="ink"/><path %s fill="url(#ouro)"/></svg>'
         % (_NO_FIO, _QUATRO_LETRAS, _NO_FIO))


def linhas(t, maximo, tam, peso=400, n=2, mono=False):
    """O texto em até n linhas de até `maximo` px; o que não cabe sai com reticências depois de uma palavra inteira."""
    t = texto.limpo(t)
    if len(t) > 590:  # a medida lê até 600 letras, e cortaria calada
        t = t[:590].rsplit(" ", 1)[0] + " …"
    todas = letras.quebrar(t, maximo, tam, peso, len(t) + 1, mono)
    if len(todas) <= n:
        return todas
    palavras = todas[n - 1].split(" ")
    while len(palavras) > 1 and letras.largura(" ".join(palavras) + "…", tam, peso, mono) > maximo:
        palavras.pop()
    fim = " ".join(palavras).rstrip(" ,;:.·-")  # sem pontuação solta antes das reticências
    return todas[:n - 1] + [letras.cortar(fim + "…", maximo, tam, peso, mono)]


def curto(t, maximo, tam, peso=400, mono=False):
    """O texto numa linha só, cortado como o de linhas()."""
    return "".join(linhas(t, maximo, tam, peso, 1, mono))


def juntar(nomes, maximo, tam, antes="", mono=False):
    """"antes" e os nomes numa linha de até `maximo` px: os que não couberem viram "e mais N"."""
    for n in range(len(nomes), 0, -1):
        resto = len(nomes) - n
        t = antes + ("%s e mais %d" % (", ".join(nomes[:n]), resto) if resto else frases.lista(nomes))
        if letras.largura(t, tam, 400, mono) <= maximo:
            return t
    return ""


def atual(retrato):
    """O plano que os números e os cartões mostram: o que tem tarefa andando agora, o primeiro em execução ou o primeiro
    aprovado, nesta ordem; None quando não há nenhum em execução nem aprovado."""
    andando = {a["plano"] for a in retrato["agora"]}
    abertos = [p for p in retrato["planos"] if p["estado"] in ("em execução", "aprovado")]
    return min(abertos, key=lambda p: (p["id"] not in andando, p["estado"] != "em execução"), default=None)


def ao_vivo(plano, retrato):
    """O plano com a tarefa que um agente está fazendo agora em andamento, mesmo que o arquivo dele ainda não diga.
    faixas() e numeros() já fazem isto; para grafo.etapas e plano_na_lista, a tela passa o resultado daqui."""
    vivas = {a["tarefa"] for a in retrato["agora"] if a["plano"] == plano["id"] and not a["semNoticia"]}
    return dict(plano, tarefas=[dict(t, estado="andamento") if t["id"] in vivas and t["estado"] != "concluida" else t
                                for t in plano["tarefas"]])


def como_se_mostra(retrato):
    """O Retrato como as telas e o terminal o mostram: a tarefa que um agente está fazendo agora em andamento, e os
    títulos de plano e de tarefa sem o par de crases, que no desenho e no terminal sai cru."""
    def sem_crase(item, campo="titulo"):
        return dict(item, **{campo: re.sub(r"`([^`]*)`", r"\1", item[campo])})

    planos = [ao_vivo(p, retrato) for p in retrato["planos"]]
    return dict(retrato, planos=[sem_crase(dict(p, tarefas=[sem_crase(t) for t in p["tarefas"]])) for p in planos],
                espera=[sem_crase(e) for e in retrato["espera"]],
                acontecimentos=[sem_crase(a, "texto") if a["tipo"] in ("tarefa", "comeco", "plano") else a
                                for a in retrato["acontecimentos"]])


def etapas_de(plano):
    """{id da tarefa: etapa, contada de 0 e sem etapa vazia}. A tarefa que o plano não põe em etapa nenhuma vai
    pela dependência dela."""
    posto = {ident: i for i, etapa in enumerate(plano["etapas"]) for ident in etapa}
    ids = {t["id"] for t in plano["tarefas"]}
    faltam = [t for t in plano["tarefas"] if t["id"] not in posto]
    while faltam:
        prontas = [t for t in faltam if all(d in posto or d not in ids or d == t["id"] for d in t["depende"])]
        for t in prontas or faltam:  # sem nenhuma pronta, a dependência é um círculo
            posto[t["id"]] = max([posto[d] + 1 for d in t["depende"] if d in posto], default=0)
        faltam = [t for t in faltam if t["id"] not in posto]
    usadas = sorted({posto[i] for i in ids})
    return {i: usadas.index(posto[i]) for i in ids}


def da_faixa(plano, faixa):
    """As tarefas de uma faixa, na ordem das etapas."""
    etapa = etapas_de(plano)
    return sorted((t for t in plano["tarefas"] if t["frente"] == faixa["n"]), key=lambda t: (etapa[t["id"]], t["id"]))


def _de_agora(tarefas):
    return next((t for estado in ("andamento", "pendente", "parada") for t in tarefas if t["estado"] == estado), None)


def quadro(s, x, y, w, h, estado):
    """A marca de uma tarefa: cheia quando feita, amarela andando, vermelha parada, só o contorno no resto."""
    if estado in ("pendente", ""):
        s.rect(x + .75, y + .75, w - 1.5, h - 1.5, "tracosuave", 2, ' stroke-width="1.5"')
    else:
        s.rect(x, y, w, h, {"concluida": "ink", "andamento": "amarelo", "parada": "erro"}[estado], 2)


def _barra(s, x, y, w, h, tarefas):
    """Para as tarefas que não cabem uma a uma: um trecho por estado, do tamanho da parte dele. Devolve onde
    acabam as feitas."""
    grupos = [(e, sum(1 for t in tarefas if t["estado"] in (e, resto)))
              for e, resto in (("concluida", "concluida"), ("andamento", "andamento"), ("parada", "parada"),
                               ("pendente", ""))]
    grupos = [(e, n) for e, n in grupos if n]
    fim = x
    for estado, n in grupos:
        trecho = 4 + (w - 4 * len(grupos)) * n / len(tarefas)
        quadro(s, x, y, trecho - 1, h, estado)
        x += trecho
        if estado == "concluida":
            fim = x
    return fim


def _conta(tarefas):
    """(a contagem curta do canto, a mesma por extenso). Sem estado em nenhuma, não há quantas prontas."""
    total = len(tarefas)
    if not total:  # a faixa sem tarefa: nada no canto
        return "", "0 de 0 tarefas prontas"
    if not any(t["estado"] for t in tarefas):
        return frases.plural(total, "tarefa", "tarefas"), frases.prontas(tarefas)
    feitas = sum(1 for t in tarefas if t["estado"] == "concluida")
    return "%d de %d %s" % (feitas, total, "pronta" if total == 1 else "prontas"), frases.prontas(tarefas)


def cabecalho(retrato):
    """Devolve um Desenho. O topo da tela Agora: a marca, o nome do projeto, o ramo, até quando vale a leitura e a
    frases.agora ao lado do fio de prumo, que balança quando há tarefa andando. Sem nome, diz "Projeto sem nome";
    sem ramo ou sem hora, sai sem eles; sem plano, a frase diz que não há."""
    projeto = retrato["projeto"]
    nome, frase = texto.limpo(projeto["nome"]) or "Projeto sem nome", frases.agora(retrato)
    corpo = linhas(frase, CHEIO - 100, 29, 500, 12)
    h = 144 + len(corpo) * 38
    s = traco.Svg(CHEIO, h)
    s.rect(1, 1, CHEIO - 2, h - 2, "moldura", 14)
    s.p.append(MARCA)
    s.ouro = True
    s.texto(204, 46, curto(nome, 290 if retrato["exemplo"] else 488, 26, 700), 26, 700)
    s.texto(204, 76, curto(projeto["branch"], 300, 17, mono=True), 17, cls="suave", mono=True)
    if retrato["lidoEm"]:
        s.texto(CHEIO - 24, 76, "até " + frases.quando(retrato["lidoEm"]), 17, cls="suave", mono=True, ancora="end")
    if retrato["exemplo"]:
        w = letras.largura("dados de exemplo", 16, 700, True) + 18
        s.rect(CHEIO - 24 - w, 24, w, 28, "tracosuave", 5, ' stroke-dasharray="3 3"')
        s.texto(CHEIO - 24 - w / 2, 43.5, "dados de exemplo", 16, 700, "suave", mono=True, ancora="middle")
    topo, x, fim = 98, 40, h - 34
    s.linha(2, topo, CHEIO - 2, topo)
    anda = any(not a["semNoticia"] for a in retrato["agora"])
    s.p.append('<g%s style="transform-origin:%spx %spx">' % (' class="balanca"' if anda else "", x, topo))
    s.linha(x, topo, x, fim - 12, "traco", ' stroke-width="4"')
    s.peso(x, fim, 32)
    s.p.append('</g><circle cx="%s" cy="%s" r="5" class="ink"/>' % (x, topo))
    for i, linha in enumerate(corpo):
        s.texto(76, topo + 44 + i * 38, linha, 29, 500)
    return s.desenho("cabecalho", "%s. %s" % (nome, frase))


def _numero_planos(retrato):
    n = len(retrato["planos"])
    if not n and not retrato["projeto"]["lugar"]["planos"]:
        return None, "planos", "nenhum plano achado"
    em = sum(1 for p in retrato["planos"] if p["estado"] == "em execução")
    return str(n), "plano" if n == 1 else "planos", "%d em execução" % em if em else "nenhum em execução"


def _numero_tarefas(plano):
    if not plano:
        return None, "tarefas prontas", "nenhum plano em execução"
    tarefas = plano["tarefas"]
    if not any(t["estado"] for t in tarefas):
        return None, "tarefas prontas", "o plano não diz o estado"
    feitas = sum(1 for t in tarefas if t["estado"] == "concluida")
    return "%d/%d" % (feitas, len(tarefas)), "tarefa pronta" if feitas == 1 else "tarefas prontas", "no plano atual"


def _numero_etapa(plano):
    """O terceiro número de um plano de uma faixa só, e o de quando não há plano."""
    if not plano or not any(t["estado"] for t in plano["tarefas"]):
        return None, "etapa", "nenhum plano em execução" if not plano else "o plano não diz o estado"
    etapa = etapas_de(plano)
    total, agora = max(etapa.values()) + 1, _de_agora(da_faixa(plano, plano["frentes"][0]))
    feito = all(t["estado"] == "concluida" for t in plano["tarefas"])
    if not agora and not feito:
        return None, "etapa", "o plano não diz o estado"
    return "%d de %d" % (etapa[agora["id"]] + 1 if agora else total, total), "etapa", "tudo pronto" if feito else "no plano atual"


def _numero_frentes(plano):
    frentes = {f["n"] for f in plano["frentes"] if f["n"]}  # a fundação não é uma frente
    andando = len({t["frente"] for t in plano["tarefas"] if t["estado"] == "andamento" and t["frente"] in frentes})
    return (str(len(frentes)), "frente" if len(frentes) == 1 else "frentes",
            "%d andando agora" % andando if andando else "nenhuma andando agora")


def _numero_espera(retrato):
    n = len(retrato["espera"])
    if not n and not retrato["planos"] and not retrato["projeto"]["lugar"]["planos"]:
        return None, "esperam resposta", "não deu para saber"
    return str(n), "espera resposta" if n == 1 else "esperam resposta", "veja abaixo" if n else "nada pendente"


def _numeros(nome, pares, tarefas=(), destaque=False):
    """Um desenho com dois números lado a lado. `tarefas` marca uma a uma sob o primeiro que as pedir; `destaque`
    pinta de amarelo o segundo."""
    s = traco.Svg(2 * NUMERO + 4, 104)
    alt = []
    for i, (valor, rotulo, sub) in enumerate(pares):
        x = i * (NUMERO + 4)
        s.rect(x + 1, 1, NUMERO - 2, 102, "moldura", 12)
        amarelo = destaque and i == 1
        if amarelo:
            s.rect(x + 12, 14, letras.largura(valor, 34, 500) + 8, 40, "amarelo", 5)
        s.texto(x + 16, 45, valor or "—", 34, 500, "preto" if amarelo else "ink")
        s.texto(x + 16, 70, rotulo, 13.5, 700)
        marcas = tarefas if valor and rotulo.startswith("tarefa") else ()
        if not marcas:
            s.texto(x + 16, 88, sub, 11.5, cls="suave")
        elif len(marcas) <= 24:
            q = min(12, (NUMERO - 32) / len(marcas))
            for j, t in enumerate(marcas):
                quadro(s, x + 16 + j * q, 82, q - 2, 9, t["estado"])
        else:
            _barra(s, x + 16, 82, NUMERO - 32, 9, marcas)
        alt.append("etapa %s, %s" % (valor, sub) if rotulo == "etapa" and valor
                   else "%s: %s, %s" % (rotulo, valor or "não se sabe", sub))
    return s.desenho(nome, ". ".join(alt) + ".")


def numeros(retrato):
    """Devolve a lista de dois Desenho, com dois números cada, que no celular cabem: planos e tarefas prontas; e
    frentes (no plano de um dev, a etapa: "etapa 2 de 3") e o que espera resposta. Número que não se sabe sai como
    "—", com o porquê embaixo: sem plano em execução nem aprovado, as tarefas e a etapa; sem plano nenhum achado,
    os planos e a espera."""
    plano = atual(retrato)
    plano = ao_vivo(plano, retrato) if plano else None
    ordem = [t for f in plano["frentes"] for t in da_faixa(plano, f)] if plano else []
    if plano and len(plano["frentes"]) > 1:
        terceiro, nome = _numero_frentes(plano), "numeros-frentes-espera"
    else:
        terceiro, nome = _numero_etapa(plano), "numeros-etapa-espera"
    return [_numeros("numeros-planos-tarefas", [_numero_planos(retrato), _numero_tarefas(plano)], ordem),
            _numeros(nome, [terceiro, _numero_espera(retrato)], destaque=bool(retrato["espera"]))]


def _do_cartao(plano, faixa, retrato, largura):
    """O que um cartão diz, já cortado na largura dele: a altura sai daqui."""
    uma = faixa["n"] is None
    tarefas = da_faixa(plano, faixa)
    agora = _de_agora(tarefas)
    titulo, detalhe, calada = [], "", False
    if agora:
        titulo = linhas(agora["titulo"], largura - 36, 15.5, 700, 2)
        sinal = next((a for a in retrato["agora"] if (a["plano"], a["tarefa"]) == (plano["id"], agora["id"])), None)
        calada = bool(sinal and sinal["semNoticia"])
        if calada:
            detalhe = "sem notícia desde " + frases.quando(sinal["ultimo"])
        else:
            detalhe = " · ".join(v for v in ("agente " + agora["executor"] if agora["executor"] else "",
                                             "desde " + frases.quando(agora["inicio"]) if agora["inicio"] else "") if v)
    ultimo = next((e for e in retrato["acontecimentos"]
                   if e["plano"] == plano["id"] and (uma or e["frente"] == faixa["n"])), None)
    return {"faixa": faixa, "tarefas": tarefas, "agora": agora, "titulo": titulo,
            "calada": calada, "detalhe": curto(detalhe, largura - 36, 12), "ultimo": ultimo,
            "rodape": linhas(frases.acontecimento(ultimo), largura - 36, 12.5, 400, 2) if ultimo else []}


def _fio(s, y, largura, tarefas, agora):
    """O fio deitado: um quadrado por tarefa, com o peso na de agora."""
    passo = min(48, (largura - 36) / len(tarefas))
    if passo < 8:
        fim = _barra(s, 18, y - 6, largura - 36, 12, tarefas)
        if agora:
            s.peso(min(max(fim, 24), largura - 24), y + 18, 14)
        return
    s.linha(18 + passo / 2, y, 18 + passo * (len(tarefas) - .5), y, "traco", ' stroke-width="3"')
    for i, t in enumerate(tarefas):
        x, q = 18 + passo * (i + .5), max(3, min(16, passo - 4))
        if t is agora:
            s.linha(x, y, x, y + 16, "traco", ' stroke-width="2"')
            s.peso(x, y + 18, max(12, min(22, passo)))
            s.rect(x - 3, y - 3, 6, 6, "ink", 1)
        else:
            s.rect(x - q / 2, y - q / 2, q, q, "bg")
            quadro(s, x - q / 2, y - q / 2, q, q, t["estado"])
            if t["estado"] == "parada" and q >= 14:
                s.texto(x, y + 3.8, "!", 11, 700, "inv", mono=True, ancora="middle")


def _cartao(s, c, largura, sobe, base):
    """Escreve um cartão. `sobe` tira a linha do rótulo quando nenhuma faixa do plano o tem; `base` é o risco que
    separa o último acontecimento, igual em todos os cartões."""
    faixa, tarefas, agora = c["faixa"], c["tarefas"], c["agora"]
    uma = faixa["n"] is None
    nome, rotulo = contrato.nome_da_faixa(faixa), contrato.rotulo_da_faixa(faixa)
    feitas = sum(1 for t in tarefas if t["estado"] == "concluida")
    conta, dito = _conta(tarefas)
    w = s.texto(largura - 18, 32, conta, 11.5, 700, mono=True, ancora="end")
    s.texto(18, 33, curto(nome, largura - 48 - w, 20, 700), 20, 700)
    s.texto(18, 52, curto(rotulo, largura - 36, 11.5, mono=True), 11.5, cls="suave", mono=True)
    alt = "%s: %s" % (", ".join(v for v in (nome, rotulo) if v), dito)
    if tarefas:
        _fio(s, 78 - sobe, largura, tarefas, agora)
    y = 112 - sobe
    if agora:
        estado = agora["estado"]
        marca = {"andamento": "agora", "parada": "! parada", "pendente": "a seguir"}[estado]
        x = 18 + s.etiqueta(18, y, marca, estado)
        if estado == "andamento" and not c["calada"]:
            s.p.append('<circle cx="%s" cy="%s" r="3.5" class="amarelo pulsa"/>' % (traco.f(x + 10), traco.f(y + 8.5)))
            x += 12
        mais = sum(1 for t in tarefas if t["estado"] == "andamento") - 1
        resto = " e mais %d andando" % mais if mais > 0 else ""
        ident = curto(agora["id"], largura - x - 26 - letras.largura(resto, 11.5, 700, True), 11.5, 700, True)
        s.texto(x + 8, y + 12.5, ident + resto, 11.5, 700, "suave", mono=True)
        for i, linha in enumerate(c["titulo"]):
            s.texto(18, y + 38 + i * 20, linha, 15.5, 700)
        s.texto(18, base - 14, c["detalhe"], 12, cls="suave")
        alt += "; %s %s, %s" % ({"andamento": "agora em", "parada": "parada em", "pendente": "a seguir"}[estado],
                                agora["id"], agora["titulo"])
        alt += " (%s)" % c["detalhe"] if c["detalhe"].startswith("sem notícia") else ""
    else:
        if not tarefas:
            frase = "Este plano ainda não traz tarefas." if uma else "Sem tarefas nesta frente."
        elif feitas < len(tarefas):
            frase = "O plano não diz o estado das tarefas."
        else:
            frase = "Todas as tarefas estão prontas." if uma else "Terminou a sua parte."
            s.etiqueta(18, y, "pronto", "concluida")
        for i, linha in enumerate(linhas(frase, largura - 36, 14, 400, 2)):
            s.texto(18, y + 38 + i * 18, linha, 14, cls="suave")
        alt += ". " + frase.rstrip(".")
    s.linha(18, base, largura - 18, base)
    ultimo = c["ultimo"]
    cabeca = "Nada registrado ainda." if not ultimo else " ".join(("Último:", frases.quando(ultimo["quando"])))
    s.texto(18, base + 17, cabeca, 11, 500, "suave", mono=True)
    for i, linha in enumerate(c["rodape"]):
        s.texto(18, base + 34 + i * 16, linha, 12.5)
    return alt + "."


def faixas(plano, retrato):
    """Devolve uma lista de Desenho, um por faixa do plano, na ordem de plano["frentes"]; nenhuma fica de fora.
    Com uma faixa, o cartão tem a largura toda; com mais, a metade, e a tela põe dois por linha. Os cartões de um
    plano têm a mesma altura. Faixa sem tarefa diz que não tem; sem acontecimento, "Nada registrado ainda."."""
    plano = ao_vivo(plano, retrato)
    uma = len(plano["frentes"]) == 1
    largura = round(CHEIO / AMPLIA) if uma else CARTAO
    cartoes = [_do_cartao(plano, f, retrato, largura) for f in plano["frentes"]]
    sobe = 0 if any(contrato.rotulo_da_faixa(f) for f in plano["frentes"]) else 18
    base = 164 - sobe + 20 * max((len(c["titulo"]) for c in cartoes), default=0)
    base = max(base, 184 - sobe)  # a frase de quem não tem tarefa de agora cabe acima do risco
    alto = base + 31 + 16 * max((len(c["rodape"]) for c in cartoes), default=0)
    saida = []
    for i, c in enumerate(cartoes):
        if uma:
            s = traco.Svg(CHEIO, round(alto * AMPLIA))
            s.rect(1, 1, CHEIO - 2, s.h - 2, "moldura", 14)
            s.p.append('<g transform="scale(%s)">' % AMPLIA)
        else:
            s = traco.Svg(CARTAO, alto)
            s.rect(1, 1, CARTAO - 2, alto - 2, "moldura", 12)
        alt = _cartao(s, c, largura, sobe, base)
        if uma:
            s.p.append("</g>")
        saida.append(s.desenho("cartao" if uma else "cartao-%d" % (i + 1), alt))
    return saida


def botao(rotulo, ativo):
    """Devolve um Desenho: um botão do menu; `ativo` é o da tela aberta."""
    w = int(letras.largura(rotulo, 13.5, 700) + 28)
    s = traco.Svg(w, 34)
    s.rect(1, 1, w - 2, 32, "ink" if ativo else "moldura", 8)
    s.texto(w / 2, 22, rotulo, 13.5, 700, "inv" if ativo else "ink", ancora="middle")
    return s.desenho("menu-%s%s" % (rotulo, "-atual" if ativo else ""), rotulo + (" (tela atual)" if ativo else ""))


def espera(item):
    """Devolve um Desenho: o cartão de um item de retrato["espera"], com a frase para dizer ao assistente. Meia
    largura; a tela põe dois por linha."""
    s = traco.Svg(CARTAO, 190)
    s.rect(1, 1, CARTAO - 2, 188, "moldura", 12)
    tipo = {"responder": "responder", "aprovar": "aprovar um plano", "parada": "tarefa parada",
            "conferir": "conferir"}[item["tipo"]]
    x = 16 + s.etiqueta(16, 14, tipo, "parada" if item["tipo"] == "parada" else "pendente")
    desde = "desde " + frases.quando(item["desde"]) if item["desde"] else ""
    w = s.texto(CARTAO - 16, 26, desde, 11, cls="suave", mono=True, ancora="end")
    if item["de"]:
        cabe = CARTAO - 32 - w - x - letras.largura("de ", 11, 400, True)
        s.texto(x + 8, 26, "de " + curto(item["de"], cabe, 11, mono=True), 11, cls="suave", mono=True)
    titulo = linhas(item["titulo"], CARTAO - 32, 15, 700, 2)
    for i, linha in enumerate(titulo):
        s.texto(16, 54 + i * 19, linha, 15, 700)
    for i, linha in enumerate(linhas(item["texto"], CARTAO - 32, 12.5, 400, 2)):
        s.texto(16, 55 + len(titulo) * 19 + i * 16.5, linha, 12.5, cls="suave")
    if item["dizer"]:
        s.rect(16, 127, 3, 49, "ink")
        pede = ", diga ao assistente"  # o nome comprido é o que se corta, nunca o pedido
        cabe = CARTAO - 46 - letras.largura(pede, 10.5, 500, True)
        quem = curto(item["por"], cabe, 10.5, 500, True) + pede if item["por"] else "Diga ao assistente"
        s.texto(28, 138, quem, 10.5, 500, "suave", mono=True)
        for i, linha in enumerate(linhas(item["dizer"], CARTAO - 46, 13.5, 400, 2)):
            s.texto(28, 156 + i * 18, linha, 13.5)
    alt = [frases.espera(item), item["texto"], "Diga ao assistente: " + item["dizer"] if item["dizer"] else ""]
    return s.desenho("espera", " ".join(v for v in alt if v))


def mensagem(recado):
    """Devolve um Desenho: o cartão de um item de retrato["mensagens"], com a última resposta. Meia largura. O número
    tem a linha dele, no pé: é o que se diz ao assistente, e junto da hora ele a empurrava para fora."""
    s = traco.Svg(CARTAO, 176)
    s.rect(1, 1, CARTAO - 2, 174, "moldura", 12)
    estado = recado["estado"]
    marca = {"sem resposta": "parada", "fechada": "concluida"}.get(estado, "pendente")
    s.etiqueta(16, 14, "! " + estado if marca == "parada" else estado, marca)
    quando = frases.quando(recado["quando"])
    s.texto(CARTAO - 16, 26, quando, 11, cls="suave", mono=True, ancora="end")
    s.texto(16, 168, curto(recado["id"], CARTAO - 32, 10.5, mono=True), 10.5, cls="suave", mono=True)
    de, para = curto(recado["de"], 140, 13.5, 700), curto(recado["para"], 140, 13)
    w = s.texto(16, 54, de, 13.5, 700)
    s.texto(16 + w + 6, 54, "para " + para if para else "", 13, cls="suave")
    resposta = recado["respostas"][-1] if recado["respostas"] else None
    for i, linha in enumerate(linhas(recado["texto"], CARTAO - 32, 13.5, 400, 2 if resposta else 4)):
        s.texto(16, 80 + i * 19, linha, 13.5)
    quem = recado["de"] + (" para " + recado["para"] if recado["para"] else "")
    alt = "Mensagem %s de %s, %s%s: %s" % (recado["id"], quem, estado, ", " + quando if quando else "", recado["texto"])
    if resposta:
        s.rect(16, 116, 3, 38, "ink")
        dita = "%s: %s" % (curto(resposta["de"], 120, 12.5), resposta["texto"])
        for i, linha in enumerate(linhas(dita, CARTAO - 46, 12.5, 400, 2)):
            s.texto(28, 130 + i * 18, linha, 12.5, cls="suave")
        alt += " Resposta de %s: %s" % (resposta["de"], resposta["texto"])
    return s.desenho("mensagem", alt)


def plano_na_lista(plano):
    """Devolve um Desenho: o cartão de um plano na tela Planos, com o estado, uma marca por tarefa e quem conduz.
    Meia largura."""
    s = traco.Svg(CARTAO, 138)
    s.rect(1, 1, CARTAO - 2, 136, "moldura", 12)
    estado = plano["estado"] or "sem estado"
    s.etiqueta(16, 14, estado, {"em execução": "andamento", "concluído": "concluida"}.get(estado, "pendente"))
    tarefas = [t for f in plano["frentes"] for t in da_faixa(plano, f)]
    conta, dito = _conta(tarefas)
    s.texto(CARTAO - 16, 26, conta, 11.5, 700, mono=True, ancora="end")
    for i, linha in enumerate(linhas(plano["titulo"], CARTAO - 32, 15.5, 700, 2)):
        s.texto(16, 56 + i * 20, linha, 15.5, 700)
    largura = CARTAO - 32
    if len(tarefas) > largura // 8:
        _barra(s, 16, 92, largura, 11, tarefas)
    elif tarefas:
        q = min(22, largura / len(tarefas))
        for i, t in enumerate(tarefas):
            quadro(s, 16 + i * q, 92, q - 3, 11, t["estado"])
    nomes = [contrato.nome_da_faixa(f) for f in plano["frentes"]]
    s.texto(16, 123, juntar(nomes, largura, 12) or curto(nomes[0], largura, 12), 12, cls="suave")
    return s.desenho("plano", "%s, %s: %s. Com %s." % (plano["titulo"], estado, dito, frases.lista(nomes)))


def consumo(consumo):
    """Devolve um Desenho: o gasto por dia e nível de modelo de retrato["ambiente"]["consumo"], com o dia da medida.
    Sem medida (`dias` vazio) devolve None: a tela diz então o consumo["comoMedir"]."""
    dias = consumo["dias"]
    if not dias:
        return None
    s = traco.Svg(CHEIO, 250)
    s.rect(1, 1, CHEIO - 2, 248, "moldura", 14)
    for i, (chave, nome) in enumerate(frases.NIVEIS):
        s.rect(18 + i * 80, 14, 14, 11, chave, 2)
        s.texto(38 + i * 80, 24, nome, 13, cls="suave")
    medido = frases.dia(consumo["medidoEm"])
    unidade = "em %s%s" % (consumo["unidade"] or "unidades", " · medido em " + medido if medido else "")
    s.texto(CHEIO - 18, 24, unidade, 12, cls="suave", mono=True, ancora="end")
    faixa, base = (CHEIO - 52) / len(dias), 218
    maximo = max(sum(d[c] for c, _ in frases.NIVEIS) for d in dias) or 1
    alt = []
    for i, d in enumerate(dias):
        largura = min(40, faixa * .55)
        x, topo = 26 + i * faixa + (faixa - largura) / 2, base
        for chave, _ in frases.NIVEIS:
            h = d[chave] / maximo * 148
            if h > 2:
                s.rect(x, topo - h + 1, largura, h - 1, chave, 2)
            topo -= h
        total = frases.valor(sum(d[c] for c, _ in frases.NIVEIS))
        dia = frases.dia(d["dia"]) or d["dia"]
        s.texto(x + largura / 2, topo - 6, curto(total, faixa - 2, 12, 700, True), 12, 700, mono=True, ancora="middle")
        s.texto(x + largura / 2, base + 19, curto(dia, faixa - 2, 11.5, mono=True), 11.5, cls="suave", mono=True,
                ancora="middle")
        alt.append("%s: %s (%s)" % (dia, total, ", ".join("%s %s" % (n.lower(), frases.valor(d[c]))
                                                          for c, n in frases.NIVEIS)))
    s.linha(16, base, CHEIO - 16, base, "traco", ' stroke-width="1.5"')
    return s.desenho("consumo", "Consumo por dia e nível de modelo, %s. %s." % (unidade.replace(" ·", ","), "; ".join(alt)))
