"""O grafo das etapas de um plano: as colunas são etapas, as linhas são faixas e a seta vai da tarefa à que depende
dela. As setas andam só nos vãos, nunca sobre uma caixa.

Mais etapas do que cabem na largura do README se dividem em blocos, um embaixo do outro, com a mesma letra: nada se
encolhe até não se ler. A dependência que não vira seta fica escrita na caixa.
"""
from .. import contrato, frases
from . import cartoes, letras, traco

GAP, PAD, BH, VR = 22, 10, 92, 18
ETAPAS_POR_BLOCO = 5
MAIOR_CAIXA = 330
ESTREITO = 356
CONTAGEM = (("concluida", "feita", "feitas"), ("andamento", "andando", "andando"), ("parada", "parada", "paradas"),
            ("pendente", "pendente", "pendentes"), ("", "sem estado", "sem estado"))


def _caixa(s, x, y, w, h, estado):
    cls = {"parada": "tracoerro", "pendente": "tracosuave", "": "tracosuave"}.get(estado, "traco")
    extra = {"andamento": ' stroke-width="3"', "parada": ' stroke-width="2.4"',
             "concluida": ' stroke-width="1.4"'}.get(estado, ' stroke-width="1.4" stroke-dasharray="5 4"')
    s.rect(x, y, w, h, "bg", 8)
    s.rect(x, y, w, h, cls, 8, extra)


def _diretas(plano, etapa):
    """{tarefa: as dependências dela que nenhuma outra dependência já traz}."""
    deps = {t["id"]: [d for d in t["depende"] if d in etapa and d != t["id"]] for t in plano["tarefas"]}
    antes = {}
    for ident in sorted(deps, key=lambda i: etapa[i]):
        antes[ident] = set()
        for d in deps[ident]:
            antes[ident] |= antes.get(d, set()) | {d}
    return {ident: [d for d in ds if not any(d != o and d in antes.get(o, ()) for o in ds)]
            for ident, ds in deps.items()}


def _depois(deps, maximo, tam):
    """A linha "depois de ...", com quantas tarefas couberem."""
    return cartoes.juntar(deps, maximo, tam, "depois de ", True) or "após " + frases.plural(len(deps), "tarefa", "tarefas")


def _curva(pontos):
    u = [q for i, q in enumerate(pontos) if i == 0 or q != pontos[i - 1]]
    d = "M%s %s" % (traco.f(u[0][0]), traco.f(u[0][1]))
    for a, b, c in zip(u, u[1:], u[2:]):
        r = min(7, ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** .5 / 2,
                ((c[0] - b[0]) ** 2 + (c[1] - b[1]) ** 2) ** .5 / 2)

        def rumo(n):
            t = ((n[0] - b[0]) ** 2 + (n[1] - b[1]) ** 2) ** .5 or 1
            return b[0] + (n[0] - b[0]) / t * r, b[1] + (n[1] - b[1]) / t * r

        p, q = rumo(a), rumo(c)
        d += "L%s %sQ%s %s %s %s" % tuple(traco.f(v) for v in (p + b + q))
    return d + "L%s %s" % (traco.f(u[-1][0]), traco.f(u[-1][1]))


def _setas(s, ligas, caixas, largura):
    """`caixas` é {tarefa: (x, y, coluna, a tarefa)} de um bloco; `ligas`, os pares (de, para) dele."""
    trilho = {}
    for c in {caixa[2] for caixa in caixas.values()}:
        origens = sorted({de for de, para in ligas if caixas[de][2] == c and caixas[de][1] != caixas[para][1]},
                         key=lambda i: caixas[i][1])
        for i, de in enumerate(origens):
            trilho[de] = caixas[de][0] + largura + GAP * (i + 1) / (len(origens) + 1)

    def livre(y, c1, c2):
        return not any(c1 < k[2] < c2 and k[1] - 4 < y < k[1] + BH + 4 for k in caixas.values())

    for de, para in ligas:
        a, b = caixas[de], caixas[para]
        sx, sy, tx, ty = a[0] + largura, a[1] + BH / 2, b[0], b[1] + BH / 2
        g1, g2 = trilho.get(de, sx + GAP / 2), tx - GAP / 2
        if b[2] - a[2] == 1 or livre(ty, a[2], b[2]):
            pontos = [(sx, sy), (g1, sy), (g1, ty), (tx, ty)]
        elif livre(sy, a[2], b[2]):
            pontos = [(sx, sy), (g2, sy), (g2, ty), (tx, ty)]
        else:
            vao = a[1] + BH + VR / 2
            pontos = [(sx, sy), (g1, sy), (g1, vao), (g2, vao), (g2, ty), (tx, ty)]
        feita = a[3]["estado"] == "concluida"
        s.p.append('<path class="%s" stroke-width="%s" d="%s"/>'
                   % ("traco" if feita else "tracosuave", "2" if feita else "1.4", _curva(pontos)))
        s.p.append('<path class="%s" d="M%s %sL%s %sL%s %sZ"/>'
                   % (("ink" if feita else "suave",) + tuple(traco.f(v) for v in (tx - 6, ty - 4, tx, ty, tx - 6, ty + 4))))


def _titulo_da_faixa(s, faixa, y, vazia):
    """O nome no alto da faixa, por cima das setas que passam por ali."""
    nome = cartoes.curto(contrato.nome_da_faixa(faixa), cartoes.CHEIO / 2, 14, 700)
    w = letras.largura(nome, 14, 700)
    rotulo = " · ".join(v for v in (contrato.rotulo_da_faixa(faixa), "sem tarefas" if vazia else "") if v)
    rotulo = cartoes.curto(rotulo, cartoes.CHEIO - w - 60, 11, mono=True)
    resto = letras.largura(rotulo, 11, 400, True) + 8 if rotulo else 0
    s.rect(PAD + 2, y + 7, w + 14 + resto, 20, "bg")
    s.texto(PAD + 6, y + 22, nome, 14, 700)
    s.texto(PAD + w + 16, y + 22, rotulo, 11, cls="suave", mono=True)


def _na_caixa(s, x, y, largura, tarefa, fora):
    _caixa(s, x, y, largura, BH, tarefa["estado"])
    w = s.etiqueta(x + largura - 6, y + 7, cartoes.ESTADOS[tarefa["estado"]], tarefa["estado"], direita=True)
    s.texto(x + 8, y + 19.5, cartoes.curto(tarefa["id"], largura - w - 18, 11, 700, True), 11, 700, "suave", mono=True)
    for i, linha in enumerate(cartoes.linhas(tarefa["titulo"], largura - 18, 12.5, 500, 2 if fora else 3)):
        s.texto(x + 9, y + 43 + i * 16.5, linha, 12.5, 500)
    if fora:
        s.texto(x + 9, y + BH - 10, _depois(fora, largura - 18, 10), 10, cls="suave", mono=True)


def _blocos(total, maior_id):
    """As etapas de cada bloco, em partes parecidas. A caixa não fica mais estreita que o número da tarefa e a
    marca do estado."""
    preciso = 62.5 + letras.largura(maior_id, 11, 700, True) + 18
    cabem = max(1, min(ETAPAS_POR_BLOCO, int((cartoes.CHEIO - 2 * PAD + GAP) // (preciso + GAP))))
    n = -(-total // cabem)
    base, sobra = divmod(total, n)
    partes, inicio = [], 0
    for i in range(n):
        partes.append(range(inicio, inicio + base + (i < sobra)))
        inicio = partes[-1].stop
    return partes


def _deitado(plano, etapa, diretas, alt):
    blocos = _blocos(max(etapa.values()) + 1, max((t["id"] for t in plano["tarefas"]), key=len))
    colunas = max(len(b) for b in blocos)
    largura = min(MAIOR_CAIXA, (cartoes.CHEIO - 2 * PAD - (colunas - 1) * GAP) // colunas)
    uma = len(plano["frentes"]) == 1
    acima = 12 if uma else 34  # o vão da faixa sobre a primeira caixa, com o título quando há
    com_tarefa = {t["frente"] for t in plano["tarefas"]}
    linha_de, y, pintar = {}, 0, []
    for numero, bloco in enumerate(blocos):
        caixas, raias = {}, []
        topo, y = y, y + 26
        for faixa in plano["frentes"]:
            celulas = [[t for t in plano["tarefas"] if t["frente"] == faixa["n"] and etapa[t["id"]] == c] for c in bloco]
            vazia = faixa["n"] not in com_tarefa and numero == 0  # a faixa sem tarefa nenhuma aparece uma vez
            if not any(celulas) and not vazia:
                continue
            for i, celula in enumerate(celulas):
                def altura(t):
                    v = [linha_de[d] for d in t["depende"] if d in linha_de]
                    return (sum(v) / len(v) if v else 0, t["id"])

                celula.sort(key=altura)
                for linha, t in enumerate(celula):
                    linha_de[t["id"]] = linha
                    caixas[t["id"]] = (PAD + i * (largura + GAP), y + acima + linha * (BH + VR), i, t)
            linhas = max(len(c) for c in celulas)
            alto = acima + linhas * (BH + VR) - VR + 12 if linhas else 34
            raias.append((faixa, y, alto, vazia))
            y += alto + 12
        pintar.append((bloco, topo, raias, caixas))
        y += 8
    s = traco.Svg(cartoes.CHEIO, int(y - 18))
    s.rect(0, 0, cartoes.CHEIO, s.h, "bg", 14)
    for bloco, topo, raias, caixas in pintar:
        for i, c in enumerate(bloco):
            s.texto(PAD + i * (largura + GAP), topo + 15, "etapa %d" % (c + 1), 11, 500, "suave", mono=True)
        for _, ry, alto, _ in raias:
            s.rect(1, ry, cartoes.CHEIO - 2, alto, "moldura", 12)
        ligas = [(d, para) for para in caixas for d in diretas[para] if d in caixas and etapa[d] < etapa[para]]
        _setas(s, ligas, caixas, largura)
        if not uma:
            for faixa, ry, _, vazia in raias:
                _titulo_da_faixa(s, faixa, ry, vazia)
        for ident, (x, cy, _, t) in caixas.items():
            _na_caixa(s, x, cy, largura, t, [d for d in diretas[ident] if (d, ident) not in ligas])
    return s.desenho("grafo", alt)


def _em_pe(plano, etapa, diretas, alt):
    """No celular as etapas descem, uma tarefa por linha."""
    uma = len(plano["frentes"]) == 1
    y, partes = 16, []
    for c in range(max(etapa.values()) + 1):
        partes.append((y, c, None))
        y += 24
        for t in sorted((t for t in plano["tarefas"] if etapa[t["id"]] == c), key=lambda t: (t["frente"] or 0, t["id"])):
            linhas = cartoes.linhas(t["titulo"], ESTREITO - 72, 13.5, 500, 3)
            h = 40 + len(linhas) * 18 + (17 if diretas[t["id"]] else 0)
            partes.append((y, None, (t, linhas, h)))
            y += h + 8
        y += 10
    s = traco.Svg(ESTREITO, y - 4)
    s.rect(1, 1, ESTREITO - 2, s.h - 2, "moldura", 14)
    s.linha(20, 24, 20, s.h - 20, "traco", ' stroke-width="3"')
    for y, c, tarefa in partes:
        if tarefa is None:
            s.rect(14, y + 2, 12, 12, "ink", 6)
            s.texto(36, y + 13, "etapa %d" % (c + 1), 12, 700, mono=True)
            continue
        t, linhas, h = tarefa
        _caixa(s, 36, y, ESTREITO - 50, h, t["estado"])
        w = s.etiqueta(ESTREITO - 22, y + 9, cartoes.ESTADOS[t["estado"]], t["estado"], direita=True)
        quem = "" if uma else contrato.nome_da_faixa(contrato.faixa_da_tarefa(plano, t))
        cabeca = " · ".join(v for v in (t["id"], quem) if v)
        s.texto(46, y + 21, cartoes.curto(cabeca, ESTREITO - 80 - w, 11.5, 700, True), 11.5, 700, "suave", mono=True)
        for i, linha in enumerate(linhas):
            s.texto(46, y + 43 + i * 18, linha, 13.5, 500)
        if diretas[t["id"]]:
            s.texto(46, y + h - 10, _depois(diretas[t["id"]], ESTREITO - 72, 11), 11, cls="suave", mono=True)
    return s.desenho("grafo-estreito", alt)


def _alternativo(plano, etapa, diretas):
    """O grafo em texto: a contagem e, etapa por etapa, cada tarefa com o que vem antes dela."""
    contagem = []
    for estado, um, varios in CONTAGEM:
        n = sum(1 for t in plano["tarefas"] if t["estado"] == estado)
        if n:
            contagem.append(frases.plural(n, um, varios))
    total = max(etapa.values()) + 1
    partes = ["Grafo de %s: %s em %s; %s." % (plano["titulo"], frases.plural(len(plano["tarefas"]), "tarefa", "tarefas"),
                                              frases.plural(total, "etapa", "etapas"), ", ".join(contagem))]
    for c in range(total):
        nomes = ["%s (depois de %s)" % (i, frases.lista(diretas[i])) if diretas[i] else i
                 for i in sorted(i for i in etapa if etapa[i] == c)]
        partes.append("Etapa %d: %s." % (c + 1, ", ".join(nomes)))
    return " ".join(partes)


def etapas(plano):
    """Devolve a lista de dois Desenho: o grafo deitado, na largura do README, e o grafo em pé, para o celular.
    Todas as tarefas estão nos dois e no texto alternativo. Plano sem tarefa devolve [], e a tela diz que não há.
    A tela passa cartoes.ao_vivo(plano, retrato), para a tarefa entregue a um agente aparecer como "agora"."""
    if not plano["tarefas"]:
        return []
    etapa = cartoes.etapas_de(plano)
    diretas = _diretas(plano, etapa)
    alt = _alternativo(plano, etapa, diretas)
    return [_deitado(plano, etapa, diretas, alt), _em_pe(plano, etapa, diretas, alt)]
