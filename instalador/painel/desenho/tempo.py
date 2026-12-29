"""A linha do tempo em desenho: uma raia por pessoa, com a barra de cada tarefa, o círculo de cada commit e a seta
de cada recado, em uma coluna por dia.

Sem nada que tenha hora não há desenho: desenhar() devolve None no lugar dele, e a tela diz o porquê em
texto. A hora que só traz o dia não tem lugar numa coluna de horas e fica só na tabela da tela.
"""
from datetime import datetime, timedelta

from .. import contrato, frases
from . import cartoes, letras, traco

CURTA = timedelta(minutes=45)  # o tamanho da barra de quem só tem o começo ou só o fim
LINHAS_NA_RAIA = 6  # mais tarefas ao mesmo tempo que isto vão só para a tabela
VAO, ESQ, BARRA = 14, 14, 22
CORES = {"concluida": ("ink", "inv"), "andamento": ("amarelo", "preto"), "pendente": ("concreto", "ink"),
         "": ("concreto", "ink")}
LEGENDA = "Barra é tarefa (cheia: feita; amarela: andando; contorno vermelho: parada) e círculo é commit."
LEGENDA_DO_RECADO = " A seta é o recado de uma pessoa a outra."


def _hora(valor):
    return datetime.fromisoformat(valor).replace(tzinfo=None) if len(valor) > 10 else None


def _colher(retrato):
    """(barras, commits, recados), cada um com o nome de quem é a raia."""
    nomes = {(p["id"], f["n"]): contrato.nome_da_faixa(f) for p in retrato["planos"] for f in p["frentes"]}
    lido = _hora(retrato["lidoEm"])
    barras = []
    for p in retrato["planos"]:
        for t in cartoes.ao_vivo(p, retrato)["tarefas"]:
            inicio, fim = _hora(t["inicio"]), _hora(t["fim"])
            if inicio or fim:
                inicio = inicio or fim - CURTA
                fim = fim or (lido if t["estado"] == "andamento" and lido else inicio + CURTA)
                barras.append((nomes[p["id"], t["frente"]], inicio, max(fim, inicio), t["estado"], t["id"]))
    commits = [(nomes.get((a["plano"], a["frente"])) or a["pessoa"] or "Sem nome", _hora(a["quando"]))
               for a in retrato["acontecimentos"] if a["tipo"] == "commit" and _hora(a["quando"])]
    recados = []
    for recado in retrato["mensagens"]:
        falas = [(recado["quando"], recado["de"], recado["para"])]
        falas += [(r["quando"], r["de"], recado["de"]) for r in recado["respostas"]]
        recados += [(_hora(quando), de, para, recado["id"]) for quando, de, para in falas if _hora(quando)]
    return barras, commits, sorted(recados)


def _janela(barras, commits, recados, dias, colunas, lido):
    """{dia: (primeira hora, última)} dos últimos `colunas` dias com movimento; com `dias`, só os que caem neles."""
    limite = (lido.date() - timedelta(days=dias - 1)) if dias and lido else None
    horas = {}
    for h in [v for b in barras for v in b[1:3]] + [c[1] for c in commits] + [r[0] for r in recados]:
        if limite is None or h.date() >= limite:
            valor = h.hour + h.minute / 60.0
            par = horas.setdefault(h.date(), [valor, valor])
            par[0], par[1] = min(par[0], valor), max(par[1], valor)
    janela = {}
    for dia in sorted(horas)[-colunas:]:
        de, ate = max(0, int(horas[dia][0] - .25)), min(24, int(horas[dia][1] + 1.25))
        if ate - de < 5:
            de = max(0, ate - 5)
            ate = de + 5
        janela[dia] = (de, ate)
    return janela


class _Eixo:
    """Onde cada hora cai na largura do desenho."""

    def __init__(self, janela, largura):
        total = sum(ate - de for de, ate in janela.values())
        util = largura - 2 * ESQ - VAO * (len(janela) - 1)
        self.dias, x = {}, ESQ
        for dia, (de, ate) in janela.items():
            self.dias[dia] = (x, util * (ate - de) / total, de, ate)
            x += self.dias[dia][1] + VAO
        self.fim = x - VAO

    def x(self, hora):
        dia = hora.date()
        if dia not in self.dias:
            return next((v[0] for d, v in self.dias.items() if d > dia), self.fim)
        x, largura, de, ate = self.dias[dia]
        return x + (min(ate, max(de, hora.hour + hora.minute / 60.0)) - de) / float(ate - de) * largura


def _arrumar(barras, eixo):
    """([(barra, x, largura, linha)], quantas linhas, quantas tarefas não couberam)."""
    fins, postas, fora = [], [], 0
    for b in sorted(barras, key=lambda b: (b[1], b[4])):
        x = eixo.x(b[1])
        largura = max(9, eixo.x(b[2]) - x)
        linha = next((i for i, fim in enumerate(fins) if fim <= x), len(fins))
        if linha >= LINHAS_NA_RAIA:
            fora += 1
            continue
        fins[linha:linha + 1] = [x + largura + 3]
        postas.append((b, x, largura, linha))
    return postas, max(1, len(fins)), fora


def _regua(s, eixo, alto):
    for i, (dia, (x, largura, de, ate)) in enumerate(eixo.dias.items()):
        if i:
            s.linha(x - VAO / 2, 8, x - VAO / 2, alto - 8, "tracosuave", ' stroke-dasharray="3 4"')
        usado = s.texto(x, 22, frases.dia(dia.isoformat()), 12, 700, maximo=largura)
        passo = max(1, -int(-(ate - de) // (largura / 46.0)))
        for hora in range(de, ate + 1, passo):
            hx = x + (hora - de) / float(ate - de) * largura
            s.linha(hx, 30, hx, alto - 10)
            if x + usado + 12 < hx < x + largura - 8:
                s.texto(hx, 22, "%dh" % hora, 10.5, cls="suave", mono=True, ancora="middle")


def _barra(s, barra, x, y, largura):
    estado, ident = barra[3], barra[4]
    if estado == "parada":
        s.rect(x, y, largura, BARRA, "bg", 5)
        s.rect(x, y, largura, BARRA, "tracoerro", 5, ' stroke-width="2"')
        ident, cor = "! " + ident, "erro"
    else:
        fundo, cor = CORES[estado]
        s.rect(x, y, largura, BARRA, fundo, 5)
    if estado == "parada" and letras.largura(ident, 11, 500, True) + 8 > largura:
        ident = "!"
    if letras.largura(ident, 11, 500, True) + 6 <= largura:
        s.texto(x + 5, y + 15, ident, 11, 500, cor, mono=True)


def _setas(s, recados, eixo, raias, largura):
    xs, ocupado = [eixo.x(r[0]) for r in recados], []

    def cabe(a, z, eu):
        return (a > 2 and z < largura - 8 and not any(v != eu and a - 3 < v < z + 3 for v in xs)
                and not any(a < o[1] + 4 and z > o[0] - 4 for o in ocupado))

    for hora, de, para, ident in recados:
        a, b, x = raias[de], raias[para], eixo.x(hora)
        desce = b[0] > a[0]
        y1 = a[0] + a[1] - 2 if desce else a[0] - 2
        y2 = b[0] - 2 if desce else b[0] + b[1] - 2
        ponta = y2 - 7 if desce else y2 + 7
        s.linha(x, y1, x, y2, "traco", ' stroke-width="1.5"')
        s.p.append('<path class="ink" d="M%s %sL%s %sL%s %sZ"/><circle cx="%s" cy="%s" r="2.8" class="ink"/>'
                   % tuple(traco.f(v) for v in (x - 4, ponta, x, y2, x + 4, ponta, x, y1)))
        w = letras.largura(ident, 10.5, 500, True)
        inicio = x + 6 if cabe(x + 6, x + 6 + w, x) else x - 6 - w if cabe(x - 6 - w, x - 6, x) else None
        if inicio is not None:
            ocupado.append((inicio, inicio + w))
            s.texto(inicio, (y1 + y2) / 2 + 4, ident, 10.5, 500, "suave", mono=True)


def desenhar(retrato, largura, dias=0, colunas=8):
    """Devolve (o Desenho, a legenda dele), ou (None, "") quando nada tem hora. `dias` limita a quantos
    dias para trás da leitura (0: sem limite), e `colunas`, a quantos dias com movimento cabem na largura."""
    barras, commits, recados = _colher(retrato)
    janela = _janela(barras, commits, recados, dias, colunas, _hora(retrato["lidoEm"]))
    if not janela:
        return None, ""
    primeiro = next(iter(janela))
    comeco = datetime.combine(primeiro, datetime.min.time())
    barras = [(q, max(i, comeco), f, e, t) for q, i, f, e, t in barras if f >= comeco]
    commits = [c for c in commits if c[1] >= comeco]
    nomes = {b[0] for b in barras} | {c[0] for c in commits}
    if not nomes:
        return None, ""
    atual = cartoes.atual(retrato)
    rotulos = {contrato.nome_da_faixa(f): contrato.rotulo_da_faixa(f) for f in atual["frentes"]} if atual else {}
    ordem = [n for n in rotulos if n in nomes] + sorted(nomes - set(rotulos))
    recados = [r for r in recados if r[0] >= comeco and r[1] in nomes and r[2] in nomes and r[1] != r[2]]
    eixo = _Eixo(janela, largura)
    raias, corpo, y = {}, [], 36
    for nome in ordem:
        postas, linhas, fora = _arrumar([b for b in barras if b[0] == nome], eixo)
        raias[nome] = (y, 24 + linhas * (BARRA + 5) + 14)
        corpo.append((nome, y, linhas, postas, fora))
        y += raias[nome][1] + 36
    alto = y - 36 + 12
    s = traco.Svg(largura, alto)
    s.rect(1, 1, largura - 2, alto - 2, "moldura", 14)
    _regua(s, eixo, alto)
    for nome, topo, linhas, postas, fora in corpo:
        titulo = " · ".join(v for v in (nome, rotulos.get(nome, "")) if v)
        if fora:
            titulo += " (e mais %s na tabela)" % frases.plural(fora, "tarefa", "tarefas")
        titulo = cartoes.curto(titulo, largura - 40, 13, 700)
        s.rect(ESQ - 3, topo + 1, letras.largura(titulo, 13, 700) + 8, 18, "bg")
        s.texto(ESQ, topo + 14, titulo, 13, 700)
        for barra, x, w, linha in postas:
            _barra(s, barra, x, topo + 22 + linha * (BARRA + 5), w)
        chao = topo + 24 + linhas * (BARRA + 5) + 4
        s.linha(ESQ, chao, largura - ESQ, chao)
        for quem, hora in commits:
            if quem == nome:
                ponto = (traco.f(eixo.x(hora)), traco.f(chao))
                s.p.append('<circle cx="%s" cy="%s" r="4" class="bg"/><circle cx="%s" cy="%s" r="4" class="traco" '
                           'stroke-width="2"/>' % (ponto + ponto))
    _setas(s, recados, eixo, raias, largura)
    legenda = LEGENDA
    contas = [frases.plural(len(barras), "tarefa", "tarefas"), frases.plural(len(commits), "commit", "commits")]
    if recados:
        contas.append(frases.plural(len(recados), "recado", "recados"))
        legenda += LEGENDA_DO_RECADO
    datas = [frases.dia(d.isoformat()) for d in janela]
    periodo = "de %s a %s" % (datas[0], datas[-1]) if len(datas) > 1 else "em " + datas[0]
    alt = "Linha do tempo %s: %s, de %s." % (periodo, frases.lista(contas), frases.lista(ordem))
    return s.desenho("tempo", alt), legenda
