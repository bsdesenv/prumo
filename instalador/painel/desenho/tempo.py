"""A linha do tempo em desenho: blocos de 7 dias, uma linha por pessoa e uma coluna por dia, com quantas tarefas
ficaram prontas, o número de cada uma e quantos commits e recados houve. No celular, um dia por linha.

Só o dia conta: o que não traz a hora entra como o resto. A tarefa pronta ou parada sem dia não tem coluna e sai na
frase que acompanha o desenho. A que está em andamento fica no dia da leitura.
"""
from datetime import date, timedelta

from .. import contrato, frases
from . import cartoes, letras, traco

SEMANA = "seg ter qua qui sex sáb dom".split()
ESQ, DATA = 14, 106  # a margem e, no celular, onde acaba a coluna da data
LINHAS_DE_ETIQUETAS, PASSO, VAO = 3, 23, 3  # o que não couber nas linhas vira "e mais N"
# Na ordem em que as etiquetas saem: o que pede atenção vem antes do que está pronto.
ESTADOS = {"parada": ("tracoerro", "erro"), "andamento": ("amarelo", "preto"), "concluida": ("ink", "inv")}
CORES = (("concluida", "cheia: pronta"), ("andamento", "amarela: em andamento"),
         ("parada", "contorno vermelho com “!”: parada"))
# O que se conta de uma semana: (chave, um, vários).
CONTAS = (("concluida", "tarefa pronta", "tarefas prontas"), ("andamento", "em andamento", "em andamento"),
          ("parada", "parada", "paradas"), ("commit", "commit", "commits"), ("mensagem", "recado", "recados"))
SEM_DIA = (("concluida", "tarefa pronta", "tarefas prontas"), ("parada", "tarefa parada", "tarefas paradas"),
           ("andamento", "tarefa em andamento", "tarefas em andamento"))


class _Dia:
    """O que uma pessoa fez num dia."""

    def __init__(self):
        self.tarefas = []  # (estado, número)
        self.conta = {"commit": 0, "mensagem": 0}

    def quantas(self, estado):
        return sum(t[0] == estado for t in self.tarefas)


def _dia(hora):
    return date.fromisoformat(hora[:10]) if hora else None


def _colher(retrato):
    """({nome: {dia: _Dia}}, o estado de cada tarefa que não tem dia)."""
    nomes = {(p["id"], f["n"]): contrato.nome_da_faixa(f) for p in retrato["planos"] for f in p["frentes"]}
    pessoas, sem_dia = {}, []

    def de(quem, dia):
        return pessoas.setdefault(quem, {}).setdefault(dia, _Dia())

    for p in retrato["planos"]:
        for t in cartoes.ao_vivo(p, retrato)["tarefas"]:
            estado = t["estado"]
            if estado not in ESTADOS:
                continue
            hora = {"concluida": t["fim"], "parada": t["fim"] or t["inicio"],
                    "andamento": retrato["lidoEm"] or t["inicio"]}[estado]
            if hora:
                de(nomes[p["id"], t["frente"]], _dia(hora)).tarefas.append((estado, t["id"]))
            else:
                sem_dia.append(estado)
    for a in retrato["acontecimentos"]:
        if a["tipo"] in ("commit", "mensagem") and a["quando"]:
            quem = nomes.get((a["plano"], a["frente"])) or a["pessoa"] or "Sem nome"
            de(quem, _dia(a["quando"])).conta[a["tipo"]] += 1
    for dias in pessoas.values():
        for dia in dias.values():
            dia.tarefas.sort(key=lambda t: (list(ESTADOS).index(t[0]), len(t[1]), t[1]))  # T-999 antes de T-1000
    return pessoas, sem_dia


def _etiquetas(tarefas, largura):
    """([(x, linha, largura, rótulo, estado)], quantas ficaram de fora, a altura que ocupam)."""
    postas, x, linha = [], 0, 0
    for estado, ident in tarefas:
        rotulo = letras.cortar(("! " if estado == "parada" else "") + ident, largura - 8, 9.5, 500, True)
        w = max(41, letras.largura(rotulo, 9.5, 500, True) + 8)
        if x + w > largura:
            x, linha = 0, linha + 1
        if linha >= LINHAS_DE_ETIQUETAS:
            break
        postas.append((x, linha, w, rotulo, estado))
        x += w + VAO
    fora = len(tarefas) - len(postas)
    return postas, fora, (postas[-1][1] + 1 if postas else 0) * PASSO + (16 if fora else 0)


def _tarefas(s, x, y, largura, dia, vistos):
    """Quantas ficaram prontas, com a base do número em y, e embaixo as etiquetas. `vistos` recebe os estados que
    foram para o desenho."""
    prontas = dia.quantas("concluida")
    if prontas:
        w = s.texto(x, y, str(prontas), 24, 500)
        s.texto(x + w + 5, y, "pronta" if prontas == 1 else "prontas", 11, 500, "suave", maximo=largura - w - 5)
    postas, fora, _ = _etiquetas(dia.tarefas, largura)
    for dx, linha, w, rotulo, estado in postas:
        fundo, cor = ESTADOS[estado]
        topo = y + 12 + linha * PASSO
        s.rect(x + dx, topo, w, 18, fundo, 4, ' stroke-width="1.5"' if estado == "parada" else "")
        s.texto(x + dx + w / 2, topo + 12.7, rotulo, 9.5, 500, cor, mono=True, ancora="middle")
        vistos.add(estado)
    if fora:
        s.texto(x, y + 12 + (postas[-1][1] + 1) * PASSO + 11, "e mais %d" % fora, 10.5, 500, "suave")


def _pe(dia):
    return [frases.plural(dia.conta[chave], um, varios) for chave, um, varios in CONTAS if dia.conta.get(chave)]


def _titulo(s, y, nome, rotulos):
    titulo = " · ".join(v for v in (nome, rotulos.get(nome, "")) if v)
    s.texto(ESQ, y, cartoes.curto(titulo, s.w - 2 * ESQ, 13, 700), 13, 700)


def _largo(semana, quem, rotulos, vistos):
    """As 7 colunas na largura do README."""
    col = (cartoes.CHEIO - 2 * ESQ) / 7.0
    dentro = col - 10
    alturas = {n: 74 + max(_etiquetas(d.tarefas, dentro)[2] + 14 * len(_pe(d)) for d in dias if d)
               for n, dias in quem.items()}
    alto = 40 + sum(alturas.values()) + 2
    s = traco.Svg(cartoes.CHEIO, alto)
    s.rect(1, 1, cartoes.CHEIO - 2, alto - 2, "moldura", 14)
    for i, data in enumerate(semana):
        x = ESQ + i * col + 8
        w = s.texto(x, 25, SEMANA[data.weekday()], 12, 700)
        s.texto(x + w + 6, 25, frases.dia(data.isoformat()), 11, cls="suave", mono=True)
    y = 40
    for nome, dias in quem.items():
        s.linha(1, y - 4, cartoes.CHEIO - 1, y - 4, "tracosuave")
        _titulo(s, y + 15, nome, rotulos)
        for i, dia in enumerate(dias):
            x = ESQ + i * col
            if i:
                s.linha(x, y + 26, x, y + alturas[nome] - 10, "tracosuave", ' stroke-dasharray="3 4"')
            if not dia:
                s.texto(x + 8, y + 50, "–", 15, cls="suave")
                continue
            _tarefas(s, x + 7, y + 50, dentro, dia, vistos)
            pe = _pe(dia)
            for j, dito in enumerate(pe):
                base = y + alturas[nome] - 10 - 14 * (len(pe) - 1 - j)
                s.texto(x + 7, base, dito, 10.5, cls="suave", mono=True, maximo=dentro)
        y += alturas[nome]
    return s


def _linhas_do_celular(semana, dias):
    """[(dia ou None, datas)], do mais novo ao mais antigo; os dias seguidos sem nada são uma linha só."""
    linhas = []
    for data, dia in zip(reversed(semana), reversed(dias)):
        if not dia and linhas and not linhas[-1][0]:
            linhas[-1][1].append(data)
        else:
            linhas.append((dia, [data]))
    return linhas


def _altura_no_celular(dia, largura):
    if not dia:
        return 28
    _, _, etiquetas = _etiquetas(dia.tarefas, largura)
    tarefas = etiquetas + (36 if dia.quantas("concluida") else 13) if dia.tarefas else 30
    return max(tarefas, 30 + 14 * len(_pe(dia)))


def _celular(semana, quem, rotulos, vistos):
    """Um dia por linha: a data e as contagens à esquerda, as tarefas à direita."""
    dentro = cartoes.CARTAO - ESQ - DATA
    linhas = {n: _linhas_do_celular(semana, dias) for n, dias in quem.items()}
    alto = 6 + sum(28 + sum(_altura_no_celular(d, dentro) for d, _ in ls) for ls in linhas.values())
    s = traco.Svg(cartoes.CARTAO, alto)
    s.rect(1, 1, cartoes.CARTAO - 2, alto - 2, "moldura", 12)
    y = 4
    for i, (nome, do_nome) in enumerate(linhas.items()):
        if i:
            s.linha(1, y, cartoes.CARTAO - 1, y, "tracosuave")
        _titulo(s, y + 19, nome, rotulos)
        y += 28
        for dia, datas in do_nome:
            s.linha(ESQ, y, cartoes.CARTAO - ESQ, y, "fina")
            primeira, ultima = frases.dia(datas[-1].isoformat()), frases.dia(datas[0].isoformat())
            if len(datas) > 1:
                if primeira.split()[1] == ultima.split()[1]:
                    primeira = primeira.split()[0]
                s.texto(ESQ, y + 18, "%s a %s" % (primeira, ultima), 10.5, cls="suave", mono=True)
            else:
                w = s.texto(ESQ, y + 19, SEMANA[datas[0].weekday()], 12, 700)
                s.texto(ESQ + w + 6, y + 19, ultima, 11, cls="suave", mono=True)
            if not dia:
                s.texto(DATA, y + 19, "–", 15, cls="suave")
            else:
                _tarefas(s, DATA, y + (24 if dia.quantas("concluida") else -5), dentro, dia, vistos)
                for j, dito in enumerate(_pe(dia)):
                    s.texto(ESQ, y + 36 + 14 * j, dito, 10.5, cls="suave", mono=True, maximo=DATA - ESQ - 4)
            y += _altura_no_celular(dia, dentro)
    return s


def _contas(dias):
    """ "3 tarefas prontas, 1 parada e 2 commits": o que a semana, ou a de uma pessoa, soma."""
    somas = {chave: sum(d.conta.get(chave, d.quantas(chave)) for d in dias if d) for chave, _, _ in CONTAS}
    return frases.lista([frases.plural(somas[chave], um, varios) for chave, um, varios in CONTAS if somas[chave]])


def _alternativo(semana, quem):
    primeiro, ultimo = frases.dia(semana[0].isoformat()), frases.dia(semana[-1].isoformat())
    ditos = ["Linha do tempo de %s a %s: %s." % (primeiro, ultimo, _contas([d for ds in quem.values() for d in ds]))]
    if len(quem) > 1:
        ditos += ["%s: %s." % (nome, _contas(dias)) for nome, dias in quem.items()]
    return " ".join(ditos)


def desenhar(retrato, estreito=False, semanas=0):
    """Devolve (os desenhos, a legenda, a frase das tarefas sem dia). Há um desenho por bloco de 7 dias com alguma
    coisa, do mais novo ao mais antigo, contados para trás a partir do dia da leitura; `semanas` fica só com os
    blocos mais novos (0: todos). `estreito` é a forma do celular."""
    pessoas, sem_dia = _colher(retrato)
    datas = {d for dias in pessoas.values() for d in dias}
    ultimo = max(datas | ({_dia(retrato["lidoEm"])} if retrato["lidoEm"] else set()), default=None)
    atual = cartoes.atual(retrato)
    rotulos = {contrato.nome_da_faixa(f): contrato.rotulo_da_faixa(f) for f in atual["frentes"]} if atual else {}
    ordem = [n for n in rotulos if n in pessoas] + sorted(set(pessoas) - set(rotulos))
    desenhos, vistos = [], set()
    for bloco in sorted({(ultimo - d).days // 7 for d in datas}):
        if semanas and bloco >= semanas:
            break
        semana = [ultimo - timedelta(days=7 * bloco + i) for i in range(6, -1, -1)]
        quem = {n: [pessoas[n].get(d) for d in semana] for n in ordem if any(d in pessoas[n] for d in semana)}
        s = (_celular if estreito else _largo)(semana, quem, rotulos, vistos)
        desenhos.append(s.desenho("tempo", _alternativo(semana, quem)))
    cores = "; ".join(dito for estado, dito in CORES if estado in vistos)
    fora = frases.lista([frases.plural(sem_dia.count(e), um, varios) for e, um, varios in SEM_DIA if e in sem_dia])
    return (desenhos, "Cada etiqueta é uma tarefa (%s)." % cores if cores else "",
            "Fora do desenho, sem o dia anotado: %s." % fora if fora else "")
