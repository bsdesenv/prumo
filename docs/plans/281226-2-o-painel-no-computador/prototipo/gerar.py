#!/usr/bin/env python3
"""Gera o painel do projeto: README.md, telas/*.md e img/*.svg.

Uso: python3 gerar.py dados.json saida/ [--fonte sistema|embutida] [--fontes PASTA]
Só a biblioteca padrão. O mesmo dado gera os mesmos bytes: nenhuma hora de geração entra.
A pasta de saída deve ser nova a cada publicação: o gerador não apaga imagem antiga.
"""
import argparse
import base64
import hashlib
import json
import os
import re
import struct
import zlib
from datetime import datetime, timedelta
from urllib.parse import quote

LARGURAS = {"letras":" !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~\u00a1\u00a2\u00a3\u00a4\u00a5\u00a6\u00a7\u00a8\u00a9\u00aa\u00ab\u00ac\u00ad\u00ae\u00af\u00b0\u00b1\u00b2\u00b3\u00b4\u00b5\u00b6\u00b7\u00b8\u00b9\u00ba\u00bb\u00bc\u00bd\u00be\u00bf\u00c0\u00c1\u00c2\u00c3\u00c4\u00c5\u00c6\u00c7\u00c8\u00c9\u00ca\u00cb\u00cc\u00cd\u00ce\u00cf\u00d0\u00d1\u00d2\u00d3\u00d4\u00d5\u00d6\u00d7\u00d8\u00d9\u00da\u00db\u00dc\u00dd\u00de\u00df\u00e0\u00e1\u00e2\u00e3\u00e4\u00e5\u00e6\u00e7\u00e8\u00e9\u00ea\u00eb\u00ec\u00ed\u00ee\u00ef\u00f0\u00f1\u00f2\u00f3\u00f4\u00f5\u00f6\u00f7\u00f8\u00f9\u00fa\u00fb\u00fc\u00fd\u00fe\u00ff\u2026\u201c\u201d\u2018\u2019\u2013\u2014\u2022\u2713\u2715","400":[260,240,338,699,560,747,686,174,222,222,398,560,240,327,240,418,560,560,560,560,560,560,560,560,560,560,240,240,560,560,560,516,874,637,601,704,682,585,565,731,678,246,552,634,495,839,676,748,554,774,598,564,587,656,656,957,641,602,582,258,448,258,552,405,292,540,587,518,587,540,335,514,547,226,226,532,265,828,547,577,587,587,407,470,346,547,521,748,520,521,472,239,258,239,560,240,560,560,613,560,258,577,383,827,499,469,560,0,626,369,418,560,418,413,298,547,573,334,299,271,526,467,714,751,795,340,637,637,637,637,637,637,896,704,585,585,585,585,246,246,246,246,682,676,748,748,748,748,748,560,748,656,656,656,656,602,631,634,540,540,540,540,540,540,867,518,540,540,540,540,226,226,226,226,619,547,577,577,577,577,577,560,577,547,547,547,547,521,627,521,668,436,438,263,263,412,1058,353,838,838],"500":[260,244,347,697,560,743,691,180,240,240,398,560,240,327,240,419,560,560,560,560,560,560,560,560,560,560,240,240,560,560,560,516,874,649,604,706,679,583,563,732,683,252,553,644,498,845,680,748,557,778,603,568,586,656,661,964,651,610,590,272,454,272,577,434,299,542,583,519,583,540,339,517,553,232,232,541,269,833,553,575,583,583,413,471,353,553,526,750,527,526,472,254,262,254,560,244,560,560,612,560,262,587,390,819,490,493,560,0,621,363,419,560,414,409,306,553,587,325,295,267,516,464,731,769,811,365,649,649,649,649,649,649,907,706,583,583,583,583,252,252,252,252,679,680,748,748,748,748,748,560,748,656,656,656,656,610,626,640,542,542,542,542,542,542,864,519,540,540,540,540,232,232,232,232,613,553,575,575,575,575,575,560,575,553,553,553,553,526,622,526,676,445,446,265,265,417,1058,363,838,838],"700":[260,252,366,694,560,735,700,193,277,277,399,560,240,327,240,420,560,560,560,560,560,560,560,560,560,560,240,240,560,560,560,515,873,674,611,709,674,578,558,735,693,263,556,663,504,856,689,747,562,785,612,575,584,657,672,979,670,625,605,299,467,299,627,493,312,546,574,522,574,541,348,522,564,245,245,560,278,843,564,572,574,574,426,472,367,564,535,755,542,535,471,283,271,283,560,252,560,560,611,560,271,606,405,804,473,541,560,0,610,352,422,560,407,400,321,564,615,308,287,260,497,459,764,804,842,414,674,674,674,674,674,674,928,709,578,578,578,578,263,263,263,263,674,689,747,747,747,747,747,560,747,657,657,657,657,625,616,651,546,546,546,546,546,546,857,522,541,541,541,541,245,245,245,245,602,564,572,572,572,572,572,560,572,564,564,564,564,535,611,535,692,462,463,270,270,428,1058,384,838,838]}
LOGO = r'''<path transform="translate(2733.5 907.6) scale(1.15) translate(-2733.5 -225.6)" d="M2733.8 225.6Q2654.8 225.6 2595.6 191.2Q2536.4 156.8 2503.8 93.9Q2471.2 31.0 2471.2 -53.4Q2471.2 -138.4 2503.8 -200.8Q2536.4 -263.2 2595.6 -297.8Q2654.8 -332.4 2733.8 -332.4Q2812.8 -332.4 2871.7 -297.8Q2930.6 -263.2 2963.2 -200.8Q2995.8 -138.4 2995.8 -53.4Q2995.8 31.0 2963.2 93.9Q2930.6 156.8 2871.7 191.2Q2812.8 225.6 2733.8 225.6Z" class="halo" stroke-width="88"/><rect x="2712.7" y="-865.1" width="41.6" height="1190.6" class="ink"/><circle cx="2733.5" cy="-865.1" r="65.0" class="ink"/><path d="M70.4 150.0V-534.0H192.8L195.6 -420.4L183.2 -426.0Q203.2 -484.6 248.7 -515.3Q294.2 -546.0 354.8 -546.0Q431.0 -546.0 481.3 -508.2Q531.6 -470.4 556.7 -407.2Q581.8 -344.0 581.8 -267.0Q581.8 -190.4 556.5 -127.0Q531.2 -63.6 480.7 -25.8Q430.2 12.0 354.0 12.0Q314.2 12.0 279.7 -2.2Q245.2 -16.4 220.7 -42.2Q196.2 -68.0 186.0 -103.2L198.4 -113.2V150.0ZM324.0 -91.6Q382.2 -91.6 415.8 -138.2Q449.4 -184.8 449.4 -267.0Q449.4 -349.2 415.8 -395.8Q382.2 -442.4 324.0 -442.4Q285.2 -442.4 257.1 -422.8Q229.0 -403.2 213.7 -364.0Q198.4 -324.8 198.4 -267.0Q198.4 -209.2 213.4 -170.0Q228.4 -130.8 256.8 -111.2Q285.2 -91.6 324.0 -91.6Z M669.4 0.0V-534.0H789.0L793.8 -385.6L783.4 -388.2Q795.4 -465.0 828.7 -499.5Q862.0 -534.0 919.6 -534.0H969.2V-424.4H919.4Q878.2 -424.4 851.3 -412.3Q824.4 -400.2 810.9 -374.7Q797.4 -349.2 797.4 -307.6V0.0Z M1226.0 12.0Q1144.6 12.0 1097.5 -41.5Q1050.4 -95.0 1050.4 -190.2V-534.0H1178.4V-221.6Q1178.4 -154.6 1200.5 -123.3Q1222.6 -92.0 1268.8 -92.0Q1320.6 -92.0 1349.4 -126.5Q1378.2 -161.0 1378.2 -226.8V-534.0H1506.2V0.0H1388.6L1385.8 -146.6L1402.4 -141.6Q1389.6 -66.2 1344.6 -27.1Q1299.6 12.0 1226.0 12.0Z M1635.4 0.0V-534.0H1751.2L1755.4 -403.2L1742.6 -408.8Q1752.4 -452.0 1774.9 -482.5Q1797.4 -513.0 1829.8 -529.5Q1862.2 -546.0 1901.0 -546.0Q1968.8 -546.0 2010.9 -507.4Q2053.0 -468.8 2064.4 -402.0L2046.8 -401.8Q2055.6 -448.6 2077.7 -480.5Q2099.8 -512.4 2133.2 -529.2Q2166.6 -546.0 2208.6 -546.0Q2264.4 -546.0 2304.2 -522.7Q2344.0 -499.4 2365.4 -454.2Q2386.8 -409.0 2386.8 -343.4V0.0H2258.8V-309.8Q2258.8 -375.8 2236.6 -408.9Q2214.4 -442.0 2167.8 -442.0Q2137.2 -442.0 2115.3 -426.0Q2093.4 -410.0 2081.6 -379.7Q2069.8 -349.4 2069.8 -306.2V0.0H1951.4V-306.2Q1951.4 -371.6 1931.2 -406.8Q1911.0 -442.0 1862.0 -442.0Q1831.4 -442.0 1809.5 -426.0Q1787.6 -410.0 1775.5 -379.4Q1763.4 -348.8 1763.4 -306.2V0.0Z" class="ink"/><path transform="translate(2733.5 907.6) scale(1.15) translate(-2733.5 -225.6)" d="M2733.8 225.6Q2654.8 225.6 2595.6 191.2Q2536.4 156.8 2503.8 93.9Q2471.2 31.0 2471.2 -53.4Q2471.2 -138.4 2503.8 -200.8Q2536.4 -263.2 2595.6 -297.8Q2654.8 -332.4 2733.8 -332.4Q2812.8 -332.4 2871.7 -297.8Q2930.6 -263.2 2963.2 -200.8Q2995.8 -138.4 2995.8 -53.4Q2995.8 31.0 2963.2 93.9Q2930.6 156.8 2871.7 191.2Q2812.8 225.6 2733.8 225.6ZM2733.8 122.0Q2795.6 122.0 2829.5 75.7Q2863.4 29.4 2863.4 -53.4Q2863.4 -135.8 2829.5 -182.3Q2795.6 -228.8 2733.8 -228.8Q2672.0 -228.8 2637.8 -182.3Q2603.6 -135.8 2603.6 -53.4Q2603.6 29.4 2637.8 75.7Q2672.0 122.0 2733.8 122.0Z" fill="url(#ouro)"/>'''
PESO = ("M2733.8 225.6Q2654.8 225.6 2595.6 191.2Q2536.4 156.8 2503.8 93.9Q2471.2 31.0 2471.2 -53.4Q2471.2 -138.4 2503.8 -200.8"
        "Q2536.4 -263.2 2595.6 -297.8Q2654.8 -332.4 2733.8 -332.4Q2812.8 -332.4 2871.7 -297.8Q2930.6 -263.2 2963.2 -200.8"
        "Q2995.8 -138.4 2995.8 -53.4Q2995.8 31.0 2963.2 93.9Q2930.6 156.8 2871.7 191.2Q2812.8 225.6 2733.8 225.6ZM2733.8 122.0"
        "Q2795.6 122.0 2829.5 75.7Q2863.4 29.4 2863.4 -53.4Q2863.4 -135.8 2829.5 -182.3Q2795.6 -228.8 2733.8 -228.8"
        "Q2672.0 -228.8 2637.8 -182.3Q2603.6 -135.8 2603.6 -53.4Q2603.6 29.4 2637.8 75.7Q2672.0 122.0 2733.8 122.0Z")

# grade: 4 números = 2 cartões = 1 bloco inteiro, com 4 px entre imagens
CHEIO, CARTAO, NUMERO, ESTREITO = 716, 356, 176, 356
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
EXTENSO = ["Nenhuma", "Uma", "Duas", "Três", "Quatro", "Cinco", "Seis"]
ESTADOS = {"pendente": "pendente", "andamento": "agora", "concluida": "feita", "parada": "! parada"}
MENU = [("README", "Agora"), ("planos", "Planos"), ("frentes", "Frentes"), ("mensagens", "Mensagens"),
        ("linha-do-tempo", "Linha do tempo"), ("produto", "Produto"), ("ambiente", "Ambiente")]

CSS = """
.bg{fill:#fff}.halo{fill:#fff;stroke:#fff}.moldura{fill:#fff;stroke:#111110;stroke-width:2}.ink{fill:#111110}.suave{fill:#55554f}.inv{fill:#fff}
.amarelo{fill:#ffe600}.preto{fill:#111}.erro{fill:#b3261e}.concreto{fill:#ececea}
.fina{stroke:#c9c9c4;stroke-width:1;fill:none}.traco{stroke:#111110;fill:none}.tracosuave{stroke:#55554f;fill:none}
.tracoerro{stroke:#b3261e;fill:none}.leve{fill:#c9c9c4}.medio{fill:#85857e}.forte{fill:#2f2f2c}
@media (prefers-color-scheme:dark){
.bg{fill:#1a1a19}.halo{fill:#1a1a19;stroke:#1a1a19}.moldura{fill:#1a1a19;stroke:#ecece6}.ink{fill:#ecece6}.suave{fill:#a6a69f}.inv{fill:#1a1a19}
.erro{fill:#ff8a7a}.concreto{fill:#2a2a28}.fina{stroke:#3a3a37}.traco{stroke:#ecece6}.tracosuave{stroke:#a6a69f}
.tracoerro{stroke:#ff8a7a}.leve{fill:#55554f}.medio{fill:#8c8c85}.forte{fill:#ecece6}}
.pulsa{animation:p 2.4s ease-in-out infinite}@keyframes p{50%{opacity:.45}}
.balanca{animation:b 5s ease-in-out infinite}@keyframes b{0%,100%{transform:rotate(2.5deg)}50%{transform:rotate(-2.5deg)}}
@media (prefers-reduced-motion:reduce){.pulsa,.balanca{animation:none}}
"""


# ---------- dados ----------
def lista(v):
    return [x for x in v if x is not None] if isinstance(v, list) else []


def obj(v):
    return v if isinstance(v, dict) else {}


def limpo(v):
    """texto de uma linha, sem caractere de controle, de direção ou inválido em XML"""
    t = "" if v is None else str(v)
    t = re.sub(r"[\t\r\n ]+", " ", t)
    return re.sub("[\x00-\x1f\x7f-\x9f\u200e\u200f\u202a-\u202e\u2066-\u2069\ud800-\udfff\ufffe\uffff]", "", t).strip()


def num(v):
    try:
        n = float(v)
        return n if n == n and abs(n) < 1e12 else 0.0
    except (TypeError, ValueError):
        return 0.0


def data(v):
    try:
        d = datetime.fromisoformat(limpo(v).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d.replace(tzinfo=None)  # mostra a hora como foi escrita nos dados


def dia(d):
    return "%d %s" % (d.day, MESES[d.month - 1]) if d else ""


def hm(d):
    return "%02d:%02d" % (d.hour, d.minute) if d else ""


def quando(v):
    d = data(v)
    if not d:
        return ""
    return dia(d) if len(limpo(v)) == 10 else "%s, %s" % (dia(d), hm(d))


def plural(n, um, varios):
    return "%d %s" % (n, um if n == 1 else varios)


def normalizar(bruto):
    b = obj(bruto)
    d = {"projeto": obj(b.get("projeto")), "pessoas": [obj(v) for v in lista(b.get("pessoas"))], "planos": []}
    usados = set()
    for p in map(obj, lista(b.get("planos"))):
        tarefas = []
        for t in map(obj, lista(p.get("tarefas"))):
            t = dict(t)
            t["id"] = limpo(t.get("id")) or "?"
            t["titulo"] = limpo(t.get("titulo")) or t["id"]
            t["frente"] = int(num(t.get("frente"))) or 1
            t["estado"] = t.get("estado") if t.get("estado") in ESTADOS else "pendente"
            for k in ("depende", "criterios", "escreve"):
                t[k] = [limpo(v) for v in lista(t.get(k))]
            tarefas.append(t)
        frentes = [dict(obj(fr), n=int(num(obj(fr).get("n"))) or 1) for fr in lista(p.get("frentes"))]
        for t in tarefas:
            if not any(fr["n"] == t["frente"] for fr in frentes):
                frentes.append({"n": t["frente"]})
        frentes.sort(key=lambda fr: fr["n"])
        p = dict(p, tarefas=tarefas, frentes=frentes)
        p["id"] = limpo(p.get("id"))
        p["titulo"] = limpo(p.get("titulo")) or p["id"] or "Plano sem título"
        p["estado"] = limpo(p.get("estado"))
        base = re.sub(r"[^A-Za-z0-9_-]+", "-", p["id"]).strip("-")[:60] or "sem-nome"
        nome, i = base, 2
        while nome.lower() in usados:
            nome, i = "%s-%d" % (base, i), i + 1
        usados.add(nome.lower())
        p["arquivo"] = nome
        d["planos"].append(p)
    d["mensagens"] = [dict(obj(v), respostas=[obj(r) for r in lista(obj(v).get("respostas"))]) for v in lista(b.get("mensagens"))]
    d["acontecimentos"] = sorted((obj(a) for a in lista(b.get("acontecimentos"))), key=lambda a: data(a.get("quando")) or datetime.min, reverse=True)
    sp, am = obj(b.get("spec")), obj(b.get("ambiente"))
    d["spec"] = {k: [obj(v) for v in lista(sp.get(k))] for k in ("documentos", "regras", "perguntas", "funcionalidades", "glossario")}
    d["ambiente"] = {k: [obj(v) for v in lista(am.get(k))] for k in ("agentes", "travas", "saude")}
    d["consumo"] = [obj(v) for v in lista(obj(am.get("consumo")).get("dias"))]
    d["unidade"] = limpo(obj(am.get("consumo")).get("unidade"))
    d["precisa"] = [obj(v) for v in lista(b.get("precisaDeVoce"))]
    horas = [data(a.get("quando")) for a in d["acontecimentos"]] + [data(v.get("quando")) for v in d["mensagens"]]
    d["agora"] = max([h for h in horas if h], default=data(b.get("lidoEm")) or datetime(2000, 1, 1))
    d["exemplo"] = bool(b.get("exemplo"))
    return d


# ---------- letras ----------
TABELA = {peso: dict(zip(LARGURAS["letras"], LARGURAS[peso])) for peso in ("400", "500", "700")}


def largura(t, tam, peso=400, mono=False):
    if mono:
        return len(t) * tam * 0.6
    tab = TABELA[str(peso)]
    return sum(tab.get(c, 1000) for c in t) * tam / 1000.0


def cortar(t, maximo, tam, peso=400, mono=False):
    t = limpo(t)
    if largura(t, tam, peso, mono) <= maximo:
        return t
    t = t[:400]
    while t and largura(t + "…", tam, peso, mono) > maximo:
        t = t[:-1]
    return t.rstrip() + "…"


def quebrar(t, maximo, tam, peso=400, linhas=2, mono=False):
    palavras = [v for v in limpo(t)[:600].replace("R$ ", "R$\u00a0").split(" ") if v]
    sai, atual = [], ""
    for p in palavras:
        junto = (atual + " " + p) if atual else p
        if largura(junto, tam, peso, mono) <= maximo:
            atual = junto
            continue
        if atual:
            sai.append(atual)
        atual = p
        while largura(atual, tam, peso, mono) > maximo and len(atual) > 1:  # palavra maior que a linha
            i = len(atual) - 1
            while i > 1 and largura(atual[:i], tam, peso, mono) > maximo:
                i -= 1
            sai.append(atual[:i])
            atual = atual[i:]
        if len(sai) > linhas:
            break
    if atual:
        sai.append(atual)
    if len(sai) > linhas:
        sai = sai[:linhas]
        sai[-1] = cortar(sai[-1] + " …", maximo, tam, peso, mono)
    return sai


# ---------- fonte recortada ----------
class Recorte:
    """TTF estática: zera no glyf as letras que o desenho não usa e embrulha em WOFF (zlib)"""

    def __init__(self, caminho):
        with open(caminho + ".ttf", "rb") as a:
            b = a.read()
        with open(caminho + ".json", encoding="utf-8") as a:
            self.mapa = json.load(a)
        self.sabor, n = struct.unpack(">4sH", b[:6])
        self.tabelas = {}
        for i in range(n):
            tag, _, ini, tam = struct.unpack(">4sIII", b[12 + 16 * i:28 + 16 * i])
            self.tabelas[tag] = b[ini:ini + tam]
        longa = struct.unpack(">h", self.tabelas[b"head"][50:52])[0]
        total = struct.unpack(">H", self.tabelas[b"maxp"][4:6])[0]
        loca = struct.unpack(">%d%s" % (total + 1, "I" if longa else "H"), self.tabelas[b"loca"])
        k = 1 if longa else 2
        self.desenhos = [self.tabelas[b"glyf"][loca[i] * k:loca[i + 1] * k] for i in range(total)]
        self.cache = {}

    def partes(self, g):
        """os desenhos de que um desenho composto depende"""
        d = self.desenhos[g]
        if len(d) < 10 or struct.unpack(">h", d[:2])[0] >= 0:
            return
        i, mais = 10, True
        while mais:
            marcas, filho = struct.unpack(">HH", d[i:i + 4])
            yield filho
            i += 4 + (4 if marcas & 1 else 2) + (2 if marcas & 8 else 4 if marcas & 64 else 8 if marcas & 128 else 0)
            mais = marcas & 32

    def woff(self, letras):
        usados, fila = set(), [0] + [self.mapa[c] for c in sorted(set(letras) | {" "}) if c in self.mapa]
        while fila:
            g = fila.pop()
            if g not in usados:
                usados.add(g)
                fila.extend(self.partes(g))
        chave = tuple(sorted(usados))
        if chave not in self.cache:
            glyf, loca = bytearray(), [0]
            for g, d in enumerate(self.desenhos):
                if g in usados:
                    glyf += d + bytes(len(d) % 2)
                loca.append(len(glyf))
            t = dict(self.tabelas)
            t[b"glyf"], t[b"loca"] = bytes(glyf), struct.pack(">%dI" % len(loca), *loca)
            t[b"head"] = t[b"head"][:8] + bytes(4) + t[b"head"][12:50] + struct.pack(">h", 1) + t[b"head"][52:]
            ini, pasta, corpo = 44 + 20 * len(t), b"", b""
            for tag in sorted(t):
                d = t[tag]
                c = zlib.compress(d, 8)
                c = c if len(c) < len(d) else d
                cheio = d + bytes(-len(d) % 4)
                soma = sum(struct.unpack(">%dI" % (len(cheio) // 4), cheio)) & 0xffffffff
                pasta += struct.pack(">4sIIII", tag, ini + len(corpo), len(c), len(d), soma)
                corpo += c + bytes(-len(c) % 4)
            sfnt = 12 + 16 * len(t) + sum(len(d) + (-len(d) % 4) for d in t.values())
            cabeca = struct.pack(">4s4sIHHIHHIIIII", b"wOFF", self.sabor, ini + len(corpo), len(t), 0, sfnt, 1, 0, 0, 0, 0, 0, 0)
            self.cache[chave] = base64.b64encode(cabeca + pasta + corpo).decode("ascii")
        return self.cache[chave]


# ---------- SVG ----------
def x(t):
    return limpo(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def f(n):
    return ("%.1f" % n).rstrip("0").rstrip(".")


class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.p = w, h, []
        self.usa = set()
        self.letras = {}

    def raw(self, s):
        self.p.append(s)

    def rect(self, x0, y0, w, h, cls, rx=0, extra=""):
        self.p.append('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" class="%s"%s/>' % (f(x0), f(y0), f(w), f(h), f(rx), cls, extra))

    def linha(self, x1, y1, x2, y2, cls="fina", extra=""):
        self.p.append('<path d="M%s %sL%s %s" class="%s"%s/>' % (f(x1), f(y1), f(x2), f(y2), cls, extra))

    def texto(self, x0, y0, t, tam=13, peso=400, cls="ink", maximo=None, mono=False, ancora="start"):
        """textLength fixa a largura medida: com qualquer fonte, o texto ocupa o mesmo lugar"""
        t = cortar(t, maximo, tam, peso, mono) if maximo else limpo(t)
        if not t:
            return 0
        w = largura(t, tam, peso, mono)
        self.usa.add("mono" if mono else "texto")
        if not mono:
            self.letras.setdefault(peso, set()).update(t)
        x0 -= w / 2 if ancora == "middle" else w if ancora == "end" else 0
        fixa = ' textLength="%s" lengthAdjust="spacingAndGlyphs"' % f(w) if len(t) > 1 else ""
        self.p.append('<text x="%s" y="%s" font-size="%s" font-weight="%d" class="%s %s"%s>%s</text>' % (f(x0), f(y0), f(tam), peso, cls, "m" if mono else "s", fixa, x(t)))
        return w

    def etiqueta(self, x0, y0, rotulo, estado, direita=False):
        """y0 é o topo da etiqueta; devolve a largura"""
        w = largura(rotulo, 10.5, 700, True) + 12
        if direita:
            x0 -= w
        fundo, cor = {"concluida": ("ink", "inv"), "andamento": ("amarelo", "preto"), "parada": ("erro", "inv")}.get(estado, ("", "suave"))
        if fundo:
            self.rect(x0, y0, w, 17, fundo, 4)
        else:
            self.rect(x0 + .5, y0 + .5, w - 1, 16, "tracosuave", 4)
        self.texto(x0 + 6, y0 + 12.3, rotulo, 10.5, 700, cor, mono=True)
        return w

    def peso(self, cx, cy, tam=24):
        """o peso do prumo, centrado em cx,cy"""
        self.raw('<circle cx="%s" cy="%s" r="%s" class="bg"/>' % (f(cx), f(cy), f(tam * .3)))
        self.raw('<path transform="translate(%s %s) scale(%.5f) translate(-2733.5 53.4)" d="%s" fill="url(#ouro)" class="traco" style="fill:url(#ouro)" stroke-width="18"/>' % (f(cx), f(cy), tam / 545.0, PESO))
        self.usa.add("ouro")


class Saida:
    def __init__(self, pasta, fonte, fontes):
        self.pasta, self.fonte, self.fontes = pasta, fonte, fontes
        self.cache = {}
        self.recortes = {}

    def grava(self, caminho, conteudo):
        destino = os.path.join(self.pasta, caminho)
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        with open(destino, "w", encoding="utf-8", newline="\n") as a:
            a.write(conteudo)

    def face(self, familia, arquivo):
        if arquivo not in self.cache:
            with open(os.path.join(self.fontes, arquivo), "rb") as a:
                self.cache[arquivo] = base64.b64encode(a.read()).decode("ascii")
        return '@font-face{font-family:%s;font-weight:400 700;src:url(data:font/woff2;base64,%s) format("woff2")}' % (familia, self.cache[arquivo])

    def svg(self, nome, s, rotulo, fixo=None):
        """o nome leva o resumo do conteúdo: imagem nova, endereço novo"""
        faces, sans = "", ""
        if self.fonte == "embutida":
            if "texto" in s.usa:
                faces += self.face("PH", "hanken-grotesk-latin.woff2")
                sans = "PH,"
        if self.fonte == "recortada":
            aqui = os.path.dirname(os.path.abspath(__file__))
            for peso in sorted(s.letras):
                if peso not in self.recortes:
                    self.recortes[peso] = Recorte(os.path.join(aqui, "fontes", "hanken-%d" % peso))
                faces += '@font-face{font-family:PH;font-weight:%d;src:url(data:font/woff;base64,%s) format("woff")}' % (peso, self.recortes[peso].woff(s.letras[peso]))
                sans = "PH,"
        estilo = faces + ('.s{font-family:%s"Hanken Grotesk",system-ui,-apple-system,"Segoe UI",Helvetica,Arial,sans-serif}'
                          '.m{font-family:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}' % sans) + CSS.replace("\n", "")
        defs = ('<defs><linearGradient id="ouro" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffd600"/><stop offset="1" stop-color="#f2a900"/></linearGradient></defs>'
                if "ouro" in s.usa else "")
        conteudo = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img" aria-label="%s"><style>%s</style>%s%s</svg>\n'
                    % (s.w, s.h, s.w, s.h, x(rotulo), estilo, defs, "".join(s.p)))
        arquivo = "%s.%s.svg" % (nome, hashlib.sha256(conteudo.encode("utf-8")).hexdigest()[:8])
        self.grava("img/" + arquivo, conteudo)
        if fixo:
            self.grava("img/" + fixo, conteudo)
        return (arquivo, s.w, rotulo)


# ---------- Markdown ----------
def m(t):
    """texto alheio virando Markdown ou HTML inofensivo, sem menção, referência, link ou fórmula"""
    t = limpo(t)
    t = re.sub(r"([@#])(?=\w)", "\\1\u2060", t)
    t = re.sub(r"(?i)(www)\.", "\\1\u2060.", t).replace("://", ":\u2060//")
    t = re.sub(r":(?=[A-Za-z0-9_+-]+:)", ":\u2060", t)
    t = re.sub(r"[&<>\"'`*_\[\]|~\\]", lambda c: "&#%d;" % ord(c.group()), t)
    return t.replace("$", "<span>&#36;</span>")


def atributo(t):
    return x(t).replace("'", "&#39;")


def codigo(t):
    return "<code>%s</code>" % m(t)


def cerca(t):
    t = limpo(t)
    n = max([len(c) for c in re.findall(r"`+", t)] + [2]) + 1
    return "%stext\n%s\n%s" % ("`" * n, t, "`" * n)


def em_linha(t):
    sai = []
    for parte in re.split(r"(`[^`]+`|\*\*[^*]+\*\*|\[[^\]]+\]\(https?://[^)\s]+\))", t):
        link = re.match(r"\[([^\]]+)\]\((https?://[^)\s]+)\)$", parte)
        if link:
            sai.append('<a href="%s">%s</a>' % (quote(limpo(link.group(2)), safe=":/?=&%#.-_~"), m(link.group(1))))
        elif len(parte) > 2 and parte[0] == parte[-1] == "`":
            sai.append(codigo(parte[1:-1]))
        elif parte.startswith("**") and parte.endswith("**") and len(parte) > 4:
            sai.append("<strong>%s</strong>" % m(parte[2:-2]))
        else:
            antes = " " if parte[:1].isspace() else ""
            depois = " " if parte[-1:].isspace() and parte.strip() else ""
            sai.append(antes + m(parte) + depois)
    return "".join(sai)


def markdown_seguro(texto):
    sai, linhas, i = [], str(texto or "").replace("\r", "").split("\n"), 0
    while i < len(linhas):
        l = linhas[i].strip()
        partes = l.split(None, 1) + [""]
        if l.startswith("```"):
            bloco = []
            i += 1
            while i < len(linhas) and not linhas[i].strip().startswith("```"):
                bloco.append(re.sub("[\x00-\x08\x0b-\x1f]", "", linhas[i]))
                i += 1
            n = max([len(c) for b in bloco for c in re.findall(r"`+", b)] + [2]) + 1
            sai += ["`" * n] + bloco + ["`" * n]
        elif re.match(r"#{1,6}\s", l):
            sai += ["", "#" * min(6, len(partes[0]) + 1) + " " + em_linha(partes[1]), ""]
        elif re.match(r"([-*]|\d+\.)\s", l):
            sai.append(("- " if partes[0] in "-*" else partes[0] + " ") + em_linha(partes[1]))
        elif l.startswith("|"):
            celulas = l.strip("|").split("|")
            if all(re.match(r"^\s*:?-+:?\s*$", c) for c in celulas):
                sai.append("|" + "---|" * len(celulas))
            else:
                sai.append("| " + " | ".join(em_linha(c.strip()) for c in celulas) + " |")
        elif l.startswith(">"):
            sai.append("> " + em_linha(l[1:].strip()))
        else:
            sai.append(em_linha(l) if l else "")
        i += 1
    return "\n".join(sai)


def tabela(cabecalho, linhas, vazio="Nada aqui ainda."):
    if not linhas:
        return vazio + "\n"
    return "\n".join(["| " + " | ".join(cabecalho) + " |", "|" + "---|" * len(cabecalho)] + ["| " + " | ".join(c or " " for c in l) + " |" for l in linhas]) + "\n"


def dobra(resumo, corpo):
    return "<details>\n<summary>%s</summary>\n\n%s\n</details>\n" % (resumo, corpo)


def centro(partes):
    return '<p>\n' + "\n".join(partes) + "\n</p>\n" if partes else ""


def img(ref, href="", base=""):
    arquivo, w, rotulo = ref
    t = '<img src="%simg/%s" width="%d" alt="%s">' % (base, arquivo, w, atributo(rotulo))
    return '<a href="%s">%s</a>' % (atributo(href), t) if href else t


# ---------- o projeto ----------
class Painel:
    def __init__(self, d, s):
        self.d, self.s = d, s
        planos = d["planos"]
        self.ativo = next((p for p in planos if p["estado"] == "em execução"), None) or next((p for p in planos if p["estado"] == "aprovado"), None)

    def pessoa(self, v):
        return next((limpo(p.get("nome")) for p in self.d["pessoas"] if p.get("id") == v and p.get("nome")), limpo(v))

    def quem(self, p, fr):
        return self.pessoa(fr.get("pessoa")) or "Frente %d" % fr["n"]

    def ordem(self, p):
        pos = {}
        for i, e in enumerate(lista(p.get("etapas"))):
            for t in lista(e):
                pos[limpo(t)] = i
        por_id = {t["id"]: t for t in p["tarefas"]}
        for _ in range(len(por_id) + 1):  # o que não está nas etapas vai pela dependência
            for t in p["tarefas"]:
                if t["id"] not in pos and all(d in pos or d not in por_id or d == t["id"] for d in t["depende"]):
                    pos[t["id"]] = max([pos[d] + 1 for d in t["depende"] if d in pos], default=0)
        for t in p["tarefas"]:
            pos.setdefault(t["id"], 0)
        return pos

    def da_frente(self, p, n):
        o = self.ordem(p)
        return sorted((t for t in p["tarefas"] if t["frente"] == n), key=lambda t: (o[t["id"]], t["id"]))

    @staticmethod
    def de_agora(ts):
        return next((t for e in ("andamento", "pendente", "parada") for t in ts if t["estado"] == e), None)

    def frase(self):
        p, n, partes = self.ativo, len(self.d["precisa"]), []
        if p:
            vivas = sum(1 for fr in p["frentes"] if any(t["frente"] == fr["n"] and t["estado"] == "andamento" for t in p["tarefas"]))
            partes.append("%s %s em andamento." % (EXTENSO[vivas] if vivas < 7 else vivas, "frente" if vivas == 1 else "frentes") if vivas else "Nenhuma tarefa está andando agora.")
            quem = []
            for fr in p["frentes"][:3]:
                ts = self.da_frente(p, fr["n"])
                a = next((t for t in ts if t["estado"] == "andamento"), None)
                nome = cortar(self.quem(p, fr), 180, 22, 500)
                if a:
                    quem.append("%s está em “%s”" % (nome, cortar(a["titulo"], 420, 22, 500)))
                elif ts:
                    quem.append("%s %s" % (nome, "terminou a sua parte" if all(t["estado"] == "concluida" for t in ts) else "aguarda para seguir"))
            if quem:
                partes.append(", e ".join(quem) + ".")
        else:
            partes.append("Nenhum plano em execução.")
        partes.append("%s %s resposta." % (EXTENSO[n] if n < 7 else n, "coisa espera" if n == 1 else "coisas esperam") if n else "Nada espera resposta.")
        return " ".join(partes)

    # ----- imagens -----
    def cabecalho(self):
        """uma imagem só, com letra grande: no celular ela cai à metade e ainda se lê"""
        W = CHEIO
        linhas = quebrar(self.frase(), W - 100, 29, 500, 7)
        h = int(98 + 30 + len(linhas) * 38 + 16)
        s = Svg(W, h)
        s.rect(1, 1, W - 2, h - 2, "moldura", 14)
        s.raw('<svg x="24" y="18" width="150" height="62" viewBox="-40 -970.1 3075.8 1235.7" overflow="visible">%s</svg>' % LOGO)
        pr = self.d["projeto"]
        nome = limpo(pr.get("nome")) or "Projeto sem nome"
        s.texto(204, 46, nome, 26, 700, maximo=290 if self.d["exemplo"] else 488)
        s.texto(204, 76, pr.get("branch"), 17, 400, "suave", maximo=300, mono=True)
        s.texto(W - 24, 76, "até %s, %s" % (dia(self.d["agora"]), hm(self.d["agora"])), 17, 400, "suave", mono=True, ancora="end")
        if self.d["exemplo"]:
            lw = largura("dados de exemplo", 16, 700, True) + 18
            s.rect(W - 24 - lw, 24, lw, 28, "tracosuave", 5, ' stroke-dasharray="3 3"')
            s.texto(W - 24 - lw / 2, 43.5, "dados de exemplo", 16, 700, "suave", mono=True, ancora="middle")
        topo, fx, fim = 98, 40, h - 34
        s.linha(2, topo, W - 2, topo)
        anda = bool(self.ativo and any(t["estado"] == "andamento" for t in self.ativo["tarefas"]))
        # o fio de prumo: desce da régua até o peso, e balança enquanto há tarefa andando
        s.raw('<g%s style="transform-origin:%spx %spx">' % (' class="balanca"' if anda else "", f(fx), f(topo)))
        s.linha(fx, topo, fx, fim - 12, "traco", ' stroke-width="4"')
        s.peso(fx, fim, 32)
        s.raw("</g>")
        s.raw('<circle cx="%s" cy="%s" r="5" class="ink"/>' % (f(fx), f(topo)))
        for i, l in enumerate(linhas):
            s.texto(76, topo + 44 + i * 38, l, 29, 500)
        return self.s.svg("cabecalho", s, "%s. %s" % (nome, self.frase()), "topo.svg")

    def botao(self, rotulo, ativo):
        w = int(largura(rotulo, 13.5, 700) + 28)
        s = Svg(w, 34)
        s.rect(1, 1, w - 2, 32, "ink" if ativo else "moldura", 8)
        s.texto(w / 2, 22, rotulo, 13.5, 700, "inv" if ativo else "ink", ancora="middle")
        return self.s.svg("menu-%s%s" % (re.sub(r"\W+", "-", rotulo.lower()), "-atual" if ativo else ""), s, rotulo + (" (tela atual)" if ativo else ""))

    def menu(self, atual, raiz=False):
        def destino(a):
            if a == "README":
                return "README.md" if raiz else "../README.md"
            return ("telas/" if raiz else "") + a + ".md"
        return centro([img(self.botao(r, a == atual), destino(a), "" if raiz else "../") for a, r in MENU])

    def numero(self, nome, valor, rotulo, sub, destaque=False, quadros=None):
        s = Svg(NUMERO, 104)
        s.rect(1, 1, NUMERO - 2, 102, "moldura", 12)
        if destaque:
            s.rect(12, 14, largura(valor, 34, 500) + 8, 36, "amarelo", 5)
        s.texto(16, 45, valor, 34, 500, "preto" if destaque else "ink", maximo=NUMERO - 32)
        s.texto(16, 70, rotulo, 13.5, 700, maximo=NUMERO - 28)
        if quadros:
            q = min(12, (NUMERO - 32) / len(quadros))
            for i, e in enumerate(quadros):
                self.quadro(s, 16 + i * q, 82, q - 2, 9, e)
        else:
            s.texto(16, 88, sub, 11.5, 400, "suave", maximo=NUMERO - 28)
        return self.s.svg(nome, s, "%s: %s. %s" % (rotulo, valor, sub))

    @staticmethod
    def quadro(s, x0, y0, w, h, estado):
        if estado == "pendente":
            s.rect(x0 + .75, y0 + .75, w - 1.5, h - 1.5, "tracosuave", 2, ' stroke-width="1.5"')
        else:
            s.rect(x0, y0, w, h, {"concluida": "ink", "andamento": "amarelo", "parada": "erro"}[estado], 2)

    def numeros(self):
        d, p = self.d, self.ativo
        ts = p["tarefas"] if p else []
        exe = sum(1 for q in d["planos"] if q["estado"] == "em execução")
        andando = len({t["frente"] for t in ts if t["estado"] == "andamento"})
        feitas = sum(1 for t in ts if t["estado"] == "concluida")
        alvo = "telas/plano-%s.md" % p["arquivo"] if p else "telas/planos.md"
        return centro([
            img(self.numero("num-planos", str(len(d["planos"])), "planos", "%d em execução" % exe), "telas/planos.md"),
            img(self.numero("num-tarefas", "%d/%d" % (feitas, len(ts)), "tarefas prontas", "no plano atual", quadros=[t["estado"] for t in ts][:40] or None), alvo),
            img(self.numero("num-frentes", str(len(p["frentes"]) if p else 0), "frentes", "%d andando agora" % andando), "telas/frentes.md"),
            img(self.numero("num-espera", str(len(d["precisa"])), "esperam resposta", "veja abaixo" if d["precisa"] else "nada pendente", bool(d["precisa"])), "README.md#quem-espera-por-quem")])

    def cartao_precisa(self, i, it):
        tipo = {"aprovar": "aprovar um plano", "responder": "responder", "parada": "tarefa parada"}.get(limpo(it.get("tipo")), "conferir")
        s = Svg(CARTAO, 190)
        s.rect(1, 1, CARTAO - 2, 188, "moldura", 12)
        s.etiqueta(16, 14, tipo, "parada" if tipo == "tarefa parada" else "pendente")
        if quando(it.get("desde")):
            s.texto(CARTAO - 16, 26, "desde " + quando(it.get("desde")), 11, 400, "suave", mono=True, ancora="end")
        titulo = quebrar(it.get("titulo"), CARTAO - 32, 15, 700, 2)
        for j, l in enumerate(titulo):
            s.texto(16, 54 + j * 19, l, 15, 700)
        for j, l in enumerate(quebrar(it.get("texto"), CARTAO - 32, 12.5, 400, 2)):
            s.texto(16, 55 + len(titulo) * 19 + j * 16.5, l, 12.5, 400, "suave")
        s.rect(16, 127, 3, 49, "ink")
        s.texto(28, 138, "Diga ao assistente", 10.5, 500, "suave", mono=True)
        for j, l in enumerate(quebrar(it.get("dizer"), CARTAO - 46, 13.5, 400, 2)):
            s.texto(28, 156 + j * 18, l, 13.5)
        return self.s.svg("precisa-%d" % (i + 1), s, "%s: %s. %s Diga ao assistente: %s" % (tipo, limpo(it.get("titulo")), limpo(it.get("texto")), limpo(it.get("dizer"))))

    def link_precisa(self, it):
        link = limpo(it.get("link"))
        r = re.match(r"#plano/([^/]+)", link)
        if r:
            p = next((q for q in self.d["planos"] if q["id"] == r.group(1)), None)
            return "telas/plano-%s.md" % p["arquivo"] if p else "telas/planos.md"
        return "telas/mensagens.md" if link.startswith("#mensagens") else "telas/produto.md#perguntas-em-aberto" if link.startswith("#perguntas") else "README.md"

    def cartao_frente(self, p, fr):
        ts, n = self.da_frente(p, fr["n"]), fr["n"]
        nome = self.quem(p, fr)
        a = self.de_agora(ts)
        feitas = sum(1 for t in ts if t["estado"] == "concluida")
        s = Svg(CARTAO, 262)
        s.rect(1, 1, CARTAO - 2, 260, "moldura", 12)
        s.texto(18, 33, nome, 20, 700, maximo=CARTAO - 140)
        s.texto(CARTAO - 18, 32, "%d de %d prontas" % (feitas, len(ts)), 11.5, 700, mono=True, ancora="end")
        s.texto(18, 52, "frente %d%s" % (n, " · " + limpo(fr.get("titulo")) if fr.get("titulo") else ""), 11.5, 400, "suave", maximo=CARTAO - 36, mono=True)
        if ts:  # o fio deitado: um quadrado por tarefa, o peso na de agora
            passo, y = min(48, (CARTAO - 36) / len(ts)), 78
            s.linha(18 + passo / 2, y, 18 + passo * (len(ts) - .5), y, "traco", ' stroke-width="3"')
            for i, t in enumerate(ts):
                cx, q = 18 + passo * (i + .5), max(3, min(16, passo - 4))
                if t is a:
                    s.linha(cx, y, cx, y + 16, "traco", ' stroke-width="2"')
                    s.peso(cx, y + 18, max(12, min(22, passo)))
                    s.rect(cx - 3, y - 3, 6, 6, "ink", 1)
                else:
                    s.rect(cx - q / 2, y - q / 2, q, q, "bg")
                    self.quadro(s, cx - q / 2, y - q / 2, q, q, t["estado"])
                    if t["estado"] == "parada":
                        s.texto(cx, y + 3.8, "!", 11, 700, "inv", mono=True, ancora="middle")
        if a:
            anda = a["estado"] == "andamento"
            lw = s.etiqueta(18, 112, {"andamento": "agora", "parada": "! parada", "pendente": "a seguir"}[a["estado"]], a["estado"])
            if anda:
                s.raw('<circle cx="%s" cy="120.5" r="3.5" class="amarelo pulsa"/>' % f(18 + lw + 10))
            s.texto(18 + lw + (20 if anda else 8), 124.5, a["id"], 11.5, 700, "suave", maximo=90, mono=True)
            for j, l in enumerate(quebrar(a["titulo"], CARTAO - 36, 15.5, 700, 2)):
                s.texto(18, 150 + j * 20, l, 15.5, 700)
            det = " · ".join(v for v in ["agente " + limpo(a.get("executor")) if a.get("executor") else "", "desde " + quando(a.get("inicio")) if data(a.get("inicio")) else ""] if v)
            s.texto(18, 190, det, 12, 400, "suave", maximo=CARTAO - 36)
        else:
            s.texto(18, 140, "Sem tarefas nesta frente.", 14, 400, "suave")
        s.linha(18, 204, CARTAO - 18, 204)
        ult = next((e for e in self.d["acontecimentos"] if e.get("plano") == p["id"] and int(num(e.get("frente"))) == n), None)
        s.texto(18, 221, "Último: " + quando(ult.get("quando")) if ult else "Sem acontecimentos.", 11, 500, "suave", mono=True)
        for j, l in enumerate(quebrar(ult.get("texto"), CARTAO - 36, 12.5, 400, 2) if ult else []):
            s.texto(18, 238 + j * 16, l, 12.5)
        rotulo = "%s, frente %d: %d de %d tarefas prontas%s." % (nome, n, feitas, len(ts), "; %s %s, %s" % ("agora em" if a["estado"] == "andamento" else "a seguir", a["id"], a["titulo"]) if a else "")
        return self.s.svg("frente-%d" % n, s, rotulo)

    # ----- grafo -----
    def arestas(self, p, col):
        por_id = {t["id"]: t for t in p["tarefas"]}

        def alcanca(de, ate, visto):
            for d in por_id[ate]["depende"] if ate in por_id else []:
                if d == de:
                    return True
                if d not in visto:
                    visto.add(d)
                    if alcanca(de, d, visto):
                        return True
            return False

        return [(d, t["id"]) for t in p["tarefas"] for d in t["depende"]
                if d in por_id and col[d] < col[t["id"]] and not any(o != d and o in por_id and alcanca(d, o, set()) for o in t["depende"])]

    def grafo(self, p):
        """faixas fixas por frente; as ligas andam só nos vãos, nunca sobre caixa"""
        col = self.ordem(p)
        cols = sorted(set(col.values()))
        idx = {t: cols.index(c) for t, c in col.items()}
        C = max(1, len(cols))
        GAP, PAD, BH, VR = 22, 10, 92, 18
        BW = max(118, min(168, (CHEIO - 2 * PAD - (C - 1) * GAP) // C))
        W = max(CHEIO, 2 * PAD + C * BW + (C - 1) * GAP)

        def X(c):
            return PAD + c * (BW + GAP)

        linha_de, caixa, raias, y = {}, {}, [], 26
        for fr in p["frentes"]:
            linhas = 1
            for c in range(C):
                cel = [t for t in p["tarefas"] if t["frente"] == fr["n"] and idx[t["id"]] == c]

                def media(t):
                    v = [linha_de[d] for d in t["depende"] if d in linha_de]
                    return sum(v) / len(v) if v else 0

                cel.sort(key=lambda t: (media(t), t["id"]))
                for i, t in enumerate(cel):
                    linha_de[t["id"]] = i
                    caixa[t["id"]] = (X(c), y + 40 + i * (BH + VR), c, t)
                linhas = max(linhas, len(cel))
            alto = 40 + linhas * (BH + VR) - VR + 12
            raias.append((fr, y, alto))
            y += alto + 12
        s = Svg(W, max(60, y - 10))
        s.rect(0, 0, W, s.h, "bg", 14)
        for i in range(C):
            s.texto(X(i), 15, "etapa %d" % (i + 1), 11, 500, "suave", mono=True)
        for fr, ry, alto in raias:
            s.rect(1, ry, W - 2, alto, "moldura", 12)
        ligas = self.arestas(p, col)
        trilho = {}
        for c in range(C):
            origens = []
            for de, para in ligas:
                if caixa[de][2] == c and caixa[de][1] != caixa[para][1] and de not in origens:
                    origens.append(de)
            origens.sort(key=lambda o: caixa[o][1])
            for i, o in enumerate(origens):
                trilho[o] = X(c) + BW + GAP * (i + 1) / (len(origens) + 1)

        def livre(yy, c1, c2):
            return not any(c1 < k[2] < c2 and k[1] - 4 < yy < k[1] + BH + 4 for k in caixa.values())

        for de, para in ligas:
            a, b = caixa[de], caixa[para]
            sx, sy, tx, ty = a[0] + BW, a[1] + BH / 2, b[0], b[1] + BH / 2
            g1, g2 = trilho.get(de, sx + GAP / 2), tx - GAP / 2
            if b[2] - a[2] == 1 or livre(ty, a[2], b[2]):
                pts = [(sx, sy), (g1, sy), (g1, ty), (tx, ty)]
            elif livre(sy, a[2], b[2]):
                pts = [(sx, sy), (g2, sy), (g2, ty), (tx, ty)]
            else:
                cy = a[1] + BH + VR / 2
                pts = [(sx, sy), (g1, sy), (g1, cy), (g2, cy), (g2, ty), (tx, ty)]
            feita = a[3]["estado"] == "concluida"
            s.raw('<path class="%s" stroke-width="%s" d="%s"/>' % ("traco" if feita else "tracosuave", "2" if feita else "1.4", curva(pts)))
            s.raw('<path class="%s" d="M%s %sL%s %sL%s %sZ"/>' % ("ink" if feita else "suave", f(tx - 6), f(ty - 4), f(tx), f(ty), f(tx - 6), f(ty + 4)))
        for fr, ry, alto in raias:
            nome = cortar("Frente %d · %s" % (fr["n"], self.quem(p, fr)), W / 2, 14, 700)
            w = largura(nome, 14, 700)
            sub = cortar(fr.get("titulo"), W - w - 60, 11, 400, True)
            s.rect(PAD + 2, ry + 11, w + 14 + (largura(sub, 11, 400, True) + 8 if sub else 0), 20, "bg")
            s.texto(PAD + 6, ry + 26, nome, 14, 700)
            s.texto(PAD + w + 16, ry + 26, sub, 11, 400, "suave", mono=True)
        for bx, by, _, t in caixa.values():
            self.caixa(s, bx, by, BW, BH, t["estado"])
            tw = s.etiqueta(bx + BW - 7, by + 7, ESTADOS[t["estado"]], t["estado"], direita=True)
            s.texto(bx + 9, by + 19.5, t["id"], 11, 700, "suave", maximo=BW - tw - 22, mono=True)
            for j, l in enumerate(quebrar(t["titulo"], BW - 18, 12.5, 500, 3)):
                s.texto(bx + 9, by + 44 + j * 16.5, l, 12.5, 500)
        cont = ", ".join(plural(sum(1 for t in p["tarefas"] if t["estado"] == e), a, b) for e, a, b in
                         (("concluida", "feita", "feitas"), ("andamento", "andando", "andando"), ("parada", "parada", "paradas"), ("pendente", "pendente", "pendentes")))
        rotulo = "Grafo de %s: %s em %s; %s." % (p["titulo"], plural(len(p["tarefas"]), "tarefa", "tarefas"), plural(C, "etapa", "etapas"), cont)
        return self.s.svg("grafo", s, rotulo), self.grafo_estreito(p, col, cols, rotulo)

    @staticmethod
    def caixa(s, x0, y0, w, h, estado):
        cls = {"parada": "tracoerro", "pendente": "tracosuave"}.get(estado, "traco")
        extra = {"andamento": ' stroke-width="3"', "parada": ' stroke-width="2.4"', "pendente": ' stroke-width="1.4" stroke-dasharray="5 4"'}.get(estado, ' stroke-width="1.4"')
        s.rect(x0, y0, w, h, "bg", 8)
        s.rect(x0, y0, w, h, cls, 8, extra)

    def grafo_estreito(self, p, col, cols, rotulo):
        """no celular as etapas descem, uma tarefa por linha"""
        W, y, corpo = ESTREITO, 16, []
        for i, c in enumerate(cols):
            corpo.append((y, i, None))
            y += 24
            for t in sorted((t for t in p["tarefas"] if col[t["id"]] == c), key=lambda t: (t["frente"], t["id"])):
                linhas = quebrar(t["titulo"], W - 72, 13.5, 500, 2)
                h = 40 + len(linhas) * 18 + (17 if t["depende"] else 0)
                corpo.append((y, None, (t, linhas, h)))
                y += h + 8
            y += 10
        s = Svg(W, max(60, y - 4))
        s.rect(1, 1, W - 2, s.h - 2, "moldura", 14)
        if cols:
            s.linha(20, 24, 20, s.h - 20, "traco", ' stroke-width="3"')
        for yy, etapa, v in corpo:
            if v is None:
                s.rect(14, yy + 2, 12, 12, "ink", 6)
                s.texto(36, yy + 13, "etapa %d" % (etapa + 1), 12, 700, mono=True)
                continue
            t, linhas, h = v
            fr = next((q for q in p["frentes"] if q["n"] == t["frente"]), {"n": t["frente"]})
            self.caixa(s, 36, yy, W - 50, h, t["estado"])
            tw = s.etiqueta(W - 22, yy + 9, ESTADOS[t["estado"]], t["estado"], direita=True)
            s.texto(46, yy + 21, "%s · %s" % (t["id"], self.quem(p, fr)), 11.5, 700, "suave", maximo=W - 80 - tw, mono=True)
            for j, l in enumerate(linhas):
                s.texto(46, yy + 43 + j * 18, l, 13.5, 500)
            if t["depende"]:
                s.texto(46, yy + h - 10, "depois de " + ", ".join(t["depende"]), 11, 400, "suave", maximo=W - 72, mono=True)
        return self.s.svg("grafo-estreito", s, rotulo)

    # ----- linha do tempo -----
    def tempo(self, nome, W, dias_atras):
        fim = self.d["agora"]
        limite = datetime(fim.year, fim.month, fim.day) - timedelta(days=dias_atras - 1) if dias_atras else datetime.min
        barras = []
        for p in self.d["planos"]:
            for t in p["tarefas"]:
                ini = data(t.get("inicio"))
                if ini:
                    z = data(t.get("fim")) or (fim if t["estado"] == "andamento" else ini + timedelta(minutes=45))
                    if z >= limite:
                        barras.append([t["frente"], max(ini, limite), max(z, ini, limite), t])
        commits = [(int(num(a.get("frente"))), data(a.get("quando"))) for a in self.d["acontecimentos"]
                   if a.get("tipo") == "commit" and data(a.get("quando")) and data(a.get("quando")) >= limite]
        de_quem = {limpo(fr.get("pessoa")): fr["n"] for fr in (self.ativo or {}).get("frentes", []) if fr.get("pessoa")}
        falas = []
        for msg in self.d["mensagens"]:
            origem = int(num(msg.get("frente")))
            for quem, de, para in [(msg, origem, de_quem.get(limpo(msg.get("para"))))] + [(r, int(num(r.get("frente"))), origem) for r in msg["respostas"]]:
                h = data(quem.get("quando"))
                if h and h >= limite:
                    falas.append((h, de, para, limpo(msg.get("id"))))
        falas.sort(key=lambda v: (v[0], v[3]))
        frentes = sorted({b[0] for b in barras} | {c[0] for c in commits if c[0]})
        dias = {}
        for h in [v for b in barras for v in (b[1], b[2])] + [c[1] for c in commits] + [v[0] for v in falas]:
            hora = h.hour + h.minute / 60.0
            v = dias.setdefault(h.date(), [hora, hora])
            v[0], v[1] = min(v[0], hora), max(v[1], hora)
        if not frentes or not dias:
            s = Svg(W, 60)
            s.rect(1, 1, W - 2, 58, "moldura", 14)
            s.texto(18, 35, "Sem tarefas com horário neste período.", 13, 400, "suave", maximo=W - 36)
            return self.s.svg(nome, s, "Linha do tempo vazia.")
        chaves = sorted(dias)[-(3 if W < 500 else 8):]
        barras = [b for b in barras if b[2].date() >= chaves[0]]
        commits = [c for c in commits if c[1].date() >= chaves[0]]
        falas = [v for v in falas if v[0].date() >= chaves[0]]
        for k in chaves:
            v = dias[k]
            v[0], v[1] = max(0, int(v[0] - .25)), min(24, int(v[1] + 1.25))
            if v[1] - v[0] < 5:
                v[0] = max(0, v[1] - 5)
                v[1] = v[0] + 5
        VAO, ESQ = 14, 14
        total = sum(dias[k][1] - dias[k][0] for k in chaves)
        util = W - 2 * ESQ - VAO * (len(chaves) - 1)
        pos, px = {}, ESQ
        for k in chaves:
            a, z = dias[k]
            pos[k] = (px, util * (z - a) / total, a, z)
            px += pos[k][1] + VAO

        def X(h):
            if h.date() < chaves[0]:
                return ESQ
            k = h.date() if h.date() in pos else next((q for q in chaves if q > h.date()), chaves[-1])
            x0, w, a, z = pos[k]
            return x0 + (min(z, max(a, h.hour + h.minute / 60.0)) - a) / float(z - a) * w

        CANAL, BH, y, corpo, faixa = 36, 22, 36, [], {}
        for n in frentes:
            fins, minhas = [], sorted((b for b in barras if b[0] == n), key=lambda b: (b[1], b[3]["id"]))
            for b in minhas:
                bx = X(b[1])
                bw = max(9, X(b[2]) - bx)
                i = next((i for i, v in enumerate(fins) if v <= bx), len(fins))
                if i == len(fins):
                    fins.append(0)
                fins[i] = bx + bw + 3
                b.extend([bx, bw, i])
            linhas = max(1, len(fins))
            faixa[n] = (y, 24 + linhas * (BH + 5) + 14)
            corpo.append((n, y, linhas, minhas))
            y += faixa[n][1] + CANAL
        H = y - CANAL + 12
        s = Svg(W, H)
        s.rect(1, 1, W - 2, H - 2, "moldura", 14)
        for i, k in enumerate(chaves):
            x0, w, a, z = pos[k]
            if i:
                s.linha(x0 - VAO / 2, 8, x0 - VAO / 2, H - 8, "tracosuave", ' stroke-dasharray="3 4"')
            rw = s.texto(x0, 22, dia(k), 12, 700, maximo=w)
            passo = max(1, -int(-(z - a) // (w / 46.0)))
            for h in range(a, z + 1, passo):
                hx = x0 + (h - a) / float(z - a) * w
                s.linha(hx, 30, hx, H - 10)
                if x0 + rw + 12 < hx < x0 + w - 8:
                    s.texto(hx, 22, "%dh" % h, 10.5, 400, "suave", mono=True, ancora="middle")
        for n, ly, linhas, minhas in corpo:
            fr = next((q for q in (self.ativo or {}).get("frentes", []) if q["n"] == n), {"n": n})
            rot = cortar("Frente %d%s" % (n, " · " + self.quem(self.ativo, fr) if fr.get("pessoa") else ""), W - 40, 13, 700)
            s.rect(ESQ - 3, ly + 1, largura(rot, 13, 700) + 8, 18, "bg")
            s.texto(ESQ, ly + 14, rot, 13, 700)
            for _, ini, z, t, bx, bw, i in minhas:
                by, e = ly + 22 + i * (BH + 5), t["estado"]
                if e == "parada":
                    s.rect(bx, by, bw, BH, "bg", 5)
                    s.rect(bx, by, bw, BH, "tracoerro", 5, ' stroke-width="2"')
                else:
                    s.rect(bx, by, bw, BH, {"concluida": "ink", "andamento": "amarelo", "pendente": "concreto"}[e], 5)
                rot = ("! " if e == "parada" else "") + t["id"]
                if largura(rot, 11, 500, True) + 8 <= bw:
                    s.texto(bx + 5, by + 15, rot, 11, 500, {"concluida": "inv", "andamento": "preto", "parada": "erro"}.get(e, "ink"), mono=True)
            cy = ly + 24 + linhas * (BH + 5) + 4
            s.linha(ESQ, cy, W - ESQ, cy)
            for cn, h in commits:
                if cn == n:
                    s.raw('<circle cx="%s" cy="%s" r="4" class="bg"/><circle cx="%s" cy="%s" r="4" class="traco" stroke-width="2"/>' % (f(X(h)), f(cy), f(X(h)), f(cy)))
        xs, ocupado = [X(v[0]) for v in falas], []

        def cabe(a, z, eu):
            return z < W - 8 and not any(v != eu and a - 3 < v < z + 3 for v in xs) and not any(a < o[1] + 4 and z > o[0] - 4 for o in ocupado)

        for h, de, para, ident in falas:
            if de not in faixa or para not in faixa or de == para:
                continue
            a, b, mx = faixa[de], faixa[para], X(h)
            desce = b[0] > a[0]
            y1 = a[0] + a[1] - 2 if desce else a[0] - 2
            y2 = b[0] - 2 if desce else b[0] + b[1] - 2
            s.linha(mx, y1, mx, y2, "traco", ' stroke-width="1.5"')
            ponta = y2 - 7 if desce else y2 + 7
            s.raw('<path class="ink" d="M%s %sL%s %sL%s %sZ"/><circle cx="%s" cy="%s" r="2.8" class="ink"/>' % (f(mx - 4), f(ponta), f(mx), f(y2), f(mx + 4), f(ponta), f(mx), f(y1)))
            lw = largura(ident, 10.5, 500, True)
            ini = mx + 6 if cabe(mx + 6, mx + 6 + lw, mx) else mx - 6 - lw if cabe(mx - 6 - lw, mx - 6, mx) else None
            if ini is not None:
                ocupado.append((ini, ini + lw))
                s.texto(ini, (y1 + y2) / 2 + 4, ident, 10.5, 500, "suave", mono=True)
        rotulo = "Linha do tempo de %s a %s: %s, %s e %s, em %s." % (
            dia(chaves[0]), dia(chaves[-1]), plural(len(barras), "tarefa", "tarefas"), plural(len(commits), "commit", "commits"),
            plural(len(falas), "fala entre frentes", "falas entre frentes"), plural(len(frentes), "frente", "frentes"))
        return self.s.svg(nome, s, rotulo)

    # ----- cartões de mensagem e de plano -----
    def cartao_mensagem(self, i, msg):
        estado = limpo(msg.get("estado")) or "sem estado"
        s = Svg(CARTAO, 176)
        s.rect(1, 1, CARTAO - 2, 174, "moldura", 12)
        e = "parada" if estado == "sem resposta" else "concluida" if estado == "fechada" else "pendente"
        s.etiqueta(16, 14, ("! " if e == "parada" else "") + cortar(estado, 100, 10.5, 700, True), e)
        s.texto(CARTAO - 16, 26, "%s · %s" % (limpo(msg.get("id")), quando(msg.get("quando"))), 11, 400, "suave", maximo=200, mono=True, ancora="end")
        de, para = cortar(self.pessoa(msg.get("de")), 140, 13.5, 700), cortar(self.pessoa(msg.get("para")), 140, 13)
        w = s.texto(16, 54, de, 13.5, 700)
        s.texto(16 + w + 6, 54, "para " + para if para else "", 13, 400, "suave")
        resp = msg["respostas"][-1] if msg["respostas"] else None
        for j, l in enumerate(quebrar(msg.get("texto"), CARTAO - 32, 13.5, 400, 2 if resp else 5)):
            s.texto(16, 80 + j * 19, l, 13.5)
        if resp:
            s.rect(16, 118, 3, 42, "ink")
            for j, l in enumerate(quebrar("%s: %s" % (cortar(self.pessoa(resp.get("de")), 120, 12.5), limpo(resp.get("texto"))), CARTAO - 46, 12.5, 400, 2)):
                s.texto(28, 134 + j * 18, l, 12.5, 400, "suave")
        return self.s.svg("mensagem", s, "Mensagem %s de %s para %s, %s: %s" % (limpo(msg.get("id")), self.pessoa(msg.get("de")), self.pessoa(msg.get("para")), estado, limpo(msg.get("texto"))))

    def mensagens_recentes(self):
        return sorted(self.d["mensagens"], key=lambda v: data(v.get("quando")) or datetime.min, reverse=True)

    def cartao_plano(self, p):
        feitas = sum(1 for t in p["tarefas"] if t["estado"] == "concluida")
        s = Svg(CARTAO, 138)
        s.rect(1, 1, CARTAO - 2, 136, "moldura", 12)
        s.etiqueta(16, 14, cortar(p["estado"] or "sem estado", 120, 10.5, 700, True), {"em execução": "andamento", "concluído": "concluida"}.get(p["estado"], "pendente"))
        s.texto(CARTAO - 16, 26, "%d de %d" % (feitas, len(p["tarefas"])), 11.5, 700, mono=True, ancora="end")
        for j, l in enumerate(quebrar(p["titulo"], CARTAO - 32, 15.5, 700, 2)):
            s.texto(16, 56 + j * 20, l, 15.5, 700)
        if p["tarefas"]:
            q = min(22, (CARTAO - 32) / len(p["tarefas"]))
            for i, t in enumerate(p["tarefas"][:80]):
                self.quadro(s, 16 + i * q, 92, max(2, q - 3), 11, t["estado"])
        s.texto(16, 123, ", ".join(self.quem(p, fr) for fr in p["frentes"]), 12, 400, "suave", maximo=CARTAO - 32)
        return self.s.svg("plano", s, "%s, %s: %d de %d tarefas feitas." % (p["titulo"], p["estado"], feitas, len(p["tarefas"])))

    def consumo(self):
        dias = self.d["consumo"][-14:]
        chaves = ("leve", "medio", "forte")
        W, H, E, B = CHEIO, 250, 26, 218
        maximo = max([sum(max(0, num(d.get(k))) for k in chaves) for d in dias] + [1e-9])
        s = Svg(W, H)
        s.rect(1, 1, W - 2, H - 2, "moldura", 14)
        for i, (k, r) in enumerate(zip(chaves, ("Leve", "Médio", "Forte"))):
            s.rect(18 + i * 74, 14, 14, 10, k, 2)
            s.texto(38 + i * 74, 23, r, 12, 400, "suave")
        faixa = (W - 2 * E) / max(1, len(dias))
        for i, d in enumerate(dias):
            bw = min(40, faixa * .55)
            bx, acc, total = E + i * faixa + (faixa - bw) / 2, B, 0
            for k in chaves:
                v = max(0, num(d.get(k)))
                total += v
                h = v / maximo * 150
                if h > 2:
                    s.rect(bx, acc - h + 1, bw, h - 1, k, 2)
                acc -= h
            s.texto(bx + bw / 2, acc - 6, ("%.2f" % total).replace(".", ","), 10.5, 700, maximo=faixa, mono=True, ancora="middle")
            s.texto(bx + bw / 2, B + 18, dia(data(d.get("dia"))) or limpo(d.get("dia")), 10.5, 400, "suave", maximo=faixa - 2, mono=True, ancora="middle")
        s.linha(16, B, W - 16, B, "traco", ' stroke-width="1.5"')
        return self.s.svg("consumo", s, "Consumo por dia em %d dias, em %s, por degrau de modelo." % (len(dias), self.d["unidade"] or "unidades"))

    # ----- páginas -----
    def tabela_tarefas(self, p, ts):
        def linha(t):
            fr = next((q for q in p["frentes"] if q["n"] == t["frente"]), {"n": t["frente"]})
            det = t.get("motivoParada") if t["estado"] == "parada" else t.get("resultado") or t.get("prova")
            return [codigo(t["id"]), "<strong>%s</strong>%s" % (m(t["titulo"]), "<br>" + m(det) if det else ""), ESTADOS[t["estado"]], m(self.quem(p, fr)),
                    " ".join(codigo(c) for c in t["criterios"]), codigo(t.get("verifica")) if t.get("verifica") else ""]
        return tabela(["Tarefa", "O que é", "Estado", "Quem", "Critérios", "Como se confere"], [linha(t) for t in ts], "Sem tarefas.")

    def tabela_acontecimentos(self, lista_ac):
        return tabela(["Quando", "Quem", "O que aconteceu"], [[quando(a.get("quando")), m(self.pessoa(a.get("pessoa"))), m(a.get("texto"))] for a in lista_ac])

    def tabela_commits(self, lista_ac):
        return tabela(["Commit", "Quem", "Mensagem", "Quando"], [[m(limpo(a.get("ref"))[:7]), m(self.pessoa(a.get("pessoa"))), m(a.get("texto")), quando(a.get("quando"))] for a in lista_ac], "Nenhum commit ainda.")

    def tabela_mensagens(self, msgs):
        linhas = []
        for v in msgs:
            linhas.append([codigo(v.get("id")), m(self.pessoa(v.get("de"))), m(self.pessoa(v.get("para"))), m(v.get("texto")), quando(v.get("quando")), m(v.get("estado"))])
            for r in v["respostas"]:
                linhas.append(["↳", m(self.pessoa(r.get("de"))), m(self.pessoa(v.get("de"))), m(r.get("texto")), quando(r.get("quando")), "resposta"])
        return tabela(["Nº", "De", "Para", "Mensagem", "Quando", "Estado"], linhas, "Nenhuma mensagem.")

    def rodape(self):
        return "\n---\n\n<sub>Gerado pelo prumo a partir dos arquivos do projeto, com o que havia até %s, %s. Não edite à mão: a próxima geração sobrescreve.</sub>\n" % (dia(self.d["agora"]), hm(self.d["agora"]))

    def tela(self, nome, atual, partes):
        self.s.grava("telas/%s.md" % nome, "\n".join([self.menu(atual)] + partes) + self.rodape())

    def readme(self):
        d, p = self.d, self.ativo
        alvo = "telas/plano-%s.md" % p["arquivo"] if p else "telas/planos.md"
        partes = [centro([img(self.cabecalho(), alvo)]), self.menu("README", raiz=True), self.numeros(), "## Quem espera por quem\n"]
        if d["precisa"]:
            partes.append(centro([img(self.cartao_precisa(i, it), self.link_precisa(it)) for i, it in enumerate(d["precisa"][:6])]))
            partes.append(dobra("As frases para copiar e dizer ao assistente", "\n".join("**%s** %s\n\n%s\n" % (m(it.get("titulo")), m(it.get("texto")), cerca(it.get("dizer"))) for it in d["precisa"])))
        else:
            partes.append("Nada espera resposta.\n")
        if p:
            partes += ["## As frentes agora\n", centro([img(self.cartao_frente(p, fr), "telas/frentes.md") for fr in p["frentes"]]),
                       dobra("As tarefas das frentes em tabela", self.tabela_tarefas(p, [t for fr in p["frentes"] for t in self.da_frente(p, fr["n"])]))]
            largo, estreito = self.grafo(p)
            partes += ["## O plano em execução\n", "**%s.** Colunas são etapas; a linha vai da tarefa à que depende dela. [Abrir o plano](%s)\n" % (m(p["titulo"]), alvo),
                       centro([img(largo, alvo)]), dobra("No celular: o grafo em pé", centro([img(estreito, alvo)]))]
        partes += ["## Últimos 7 dias\n", centro([img(self.tempo("tempo-semana", CHEIO, 7), "telas/linha-do-tempo.md")]),
                   dobra("No celular: os últimos dias", centro([img(self.tempo("tempo-semana-estreito", ESTREITO, 2), "telas/linha-do-tempo.md")])),
                   "<sub>Barra é tarefa (cheia: feita; amarela: andando; contorno vermelho: parada), círculo é commit, seta é mensagem.</sub>\n",
                   dobra("Os últimos acontecimentos em tabela", self.tabela_acontecimentos(d["acontecimentos"][:12]))]
        msgs = self.mensagens_recentes()
        partes += ["## Últimas mensagens\n", centro([img(self.cartao_mensagem(i, v), "telas/mensagens.md") for i, v in enumerate(msgs[:4])]) or "Nenhuma mensagem.\n",
                   dobra("As mensagens em tabela", self.tabela_mensagens(msgs[:4])) if msgs else "",
                   "## Últimos commits\n", self.tabela_commits([a for a in d["acontecimentos"] if a.get("tipo") == "commit"][:6])]
        self.s.grava("README.md", "\n".join(v for v in partes if v) + self.rodape())

    def planos(self):
        ordem = ["em execução", "proposto", "aprovado", "concluído", "arquivado"]
        ps = sorted(self.d["planos"], key=lambda p: ordem.index(p["estado"]) if p["estado"] in ordem else 9)
        self.tela("planos", "planos", [
            "# Planos\n\nO que foi pedido, o que está sendo feito e o que já ficou pronto.\n",
            centro([img(self.cartao_plano(p), "plano-%s.md" % p["arquivo"], "../") for p in ps]),
            tabela(["Plano", "Estado", "Tarefas feitas", "Resumo"], [["[%s](plano-%s.md)" % (m(p["titulo"]), p["arquivo"]), m(p["estado"]),
                   "%d de %d" % (sum(1 for t in p["tarefas"] if t["estado"] == "concluida"), len(p["tarefas"])), m(p.get("resumo"))] for p in ps], "Nenhum plano ainda.")])
        for p in ps:
            self.plano(p)

    def plano(self, p):
        partes = ["# %s\n" % m(p["titulo"]), "**%s** · %d de %d tarefas feitas\n\n%s\n" % (m(p["estado"]), sum(1 for t in p["tarefas"] if t["estado"] == "concluida"), len(p["tarefas"]), m(p.get("resumo")))]
        if p["tarefas"]:
            largo, estreito = self.grafo(p)
            partes += [centro([img(largo, "", "../")]), dobra("No celular: o grafo em pé", centro([img(estreito, "", "../")])), "## Tarefas\n", self.tabela_tarefas(p, [t for fr in p["frentes"] for t in self.da_frente(p, fr["n"])])]
        historias = [obj(h) for h in lista(p.get("historias"))]
        if historias:
            partes.append("## Critérios\n")
            for h in historias:
                cs = [obj(c) for c in lista(h.get("criterios"))]
                corpo = "\n".join("**%s %s** (%s)\n\n- **Dado** %s\n- **Quando** %s\n- **Então** %s\n" % (
                    codigo(c.get("id")), m(c.get("titulo")), "provado" if c.get("estado") == "provado" else "em aberto", m(c.get("dado")), m(c.get("quando")),
                    "; ".join(m(e) for e in (lista(c.get("entao")) or [c.get("entao")]))) for c in cs)
                partes.append(dobra("%s · %s (%d de %d provados)" % (m(h.get("id")), m(h.get("titulo")), sum(1 for c in cs if c.get("estado") == "provado"), len(cs)), corpo))
        for titulo, chave, fmt in (("Decisões", "decisoes", lambda v: "### %s %s\n\n%s\n" % (m(v.get("id")), m(v.get("titulo")), m(v.get("texto")))),
                                   ("Perguntas do plano", "perguntas", lambda v: "- %s %s (responde: %s)" % (codigo(v.get("id")), m(v.get("texto")), m(self.pessoa(v.get("para"))))),
                                   ("Texto completo", "secoes", lambda v: "### %s\n\n%s\n" % (m(v.get("titulo")), markdown_seguro(v.get("md"))))):
            itens = [obj(v) for v in lista(p.get(chave))]
            if itens:
                partes.append(dobra("%s (%d)" % (titulo, len(itens)), "\n".join(fmt(v) for v in itens)))
        self.tela("plano-" + p["arquivo"], "planos", partes)

    def frentes(self):
        p = self.ativo
        partes = ["# Frentes\n\nCada frente é um agente com uma pessoa conduzindo.\n"]
        if not p:
            partes.append("Nenhum plano em execução.\n")
        else:
            partes.append(centro([img(self.cartao_frente(p, fr), "plano-%s.md" % p["arquivo"], "../") for fr in p["frentes"]]))
            for fr in p["frentes"]:
                ts = self.da_frente(p, fr["n"])
                arquivos = list(dict.fromkeys(a for t in ts for a in t["escreve"]))
                espera = []
                for t in ts:
                    for dep in t["depende"]:
                        o = next((q for q in p["tarefas"] if q["id"] == dep), None)
                        if t["estado"] != "concluida" and o and o["frente"] != fr["n"] and o["estado"] != "concluida":
                            espera.append("- %s só começa depois de %s, %s" % (codigo(t["id"]), codigo(o["id"]), m(o["titulo"])))
                commits = [a for a in self.d["acontecimentos"] if a.get("tipo") == "commit" and a.get("plano") == p["id"] and int(num(a.get("frente"))) == fr["n"]]
                partes += ["## Frente %d · %s\n" % (fr["n"], m(self.quem(p, fr))), m(fr.get("orientacao")) + "\n", self.tabela_tarefas(p, ts),
                           "### Espera da outra frente\n", "\n".join(espera) or "Não espera nada.", "",
                           dobra("Arquivos desta frente (%d)" % len(arquivos), "\n".join("- " + codigo(a) for a in arquivos) or "Nenhum."),
                           dobra("Commits (%d)" % len(commits), self.tabela_commits(commits))]
        self.tela("frentes", "frentes", partes)

    def mensagens(self):
        msgs = self.mensagens_recentes()
        self.tela("mensagens", "mensagens", ["# Mensagens\n\nA conversa entre as frentes. Para responder, diga ao assistente qual mensagem.\n",
                  centro([img(self.cartao_mensagem(i, v), "", "../") for i, v in enumerate(msgs[:40])]), "## Tudo, por extenso\n", self.tabela_mensagens(msgs)])

    def linha(self):
        dias = {}
        for a in self.d["acontecimentos"]:
            h = data(a.get("quando"))
            dias.setdefault(h.date() if h else None, []).append(a)
        partes = ["# Linha do tempo\n", centro([img(self.tempo("tempo-tudo", CHEIO, 0), "", "../")]),
                  dobra("No celular: os últimos dias", centro([img(self.tempo("tempo-tudo-estreito", ESTREITO, 2), "", "../")]))]
        for i, (k, v) in enumerate(dias.items()):
            titulo = "%s (%s)" % (dia(k) if k else "sem data", plural(len(v), "acontecimento", "acontecimentos"))
            partes.append("## %s\n\n%s" % (titulo, self.tabela_acontecimentos(v)) if i == 0 else dobra(titulo, self.tabela_acontecimentos(v)))
        self.tela("linha-do-tempo", "linha-do-tempo", partes)

    def produto(self):
        sp = self.d["spec"]
        partes = []
        for i, doc in enumerate(sp["documentos"]):
            meta = " · ".join(v for v in [codigo(doc.get("arquivo")) if doc.get("arquivo") else "", "mudou em " + quando(doc.get("mudouEm")) if data(doc.get("mudouEm")) else "",
                                          "por " + m(self.pessoa(doc.get("mudouPor"))) if doc.get("mudouPor") else ""] if v)
            corpo = "%s\n\n%s\n" % (meta, markdown_seguro(doc.get("md")))
            partes.append("# %s\n\n%s" % (m(doc.get("titulo")), corpo) if i == 0 else dobra(m(doc.get("titulo")), corpo))
        partes += ["## Regras\n"] + ["### %s %s\n\n%s\n\n> **Por quê:** %s\n" % (m(r.get("id")), m(r.get("titulo")), markdown_seguro(r.get("md")), m(r.get("porque"))) for r in sp["regras"]]
        partes += ["## Perguntas em aberto\n", tabela(["Nº", "Pergunta", "Quem responde", "Desde"], [[codigo(q.get("id")), m(q.get("texto")), m(self.pessoa(q.get("para"))), quando(q.get("desde"))] for q in sp["perguntas"]], "Nenhuma."),
                   "## Funcionalidades\n", tabela(["Funcionalidade", "Estado", "O que faz"], [[m(v.get("titulo")), m(v.get("estado")), m(v.get("resumo"))] for v in sp["funcionalidades"]]),
                   "## Glossário\n", tabela(["Termo", "O que quer dizer"], [["<strong>%s</strong>" % m(g.get("termo")), m(g.get("significado"))] for g in sp["glossario"]])]
        self.tela("produto", "produto", partes)

    def ambiente(self):
        am = self.d["ambiente"]
        partes = ["# Ambiente\n", "## Agentes\n", tabela(["Agente", "Para que serve", "Degrau", "Vezes neste plano"], [[codigo(a.get("nome")), m(a.get("para")), m(a.get("degrau")), m(a.get("tarefas"))] for a in am["agentes"]]),
                  "## Travas\n", tabela(["Trava", "O que barra", "Nesta máquina"], [[m(a.get("nome")), m(a.get("barra")), "✓ ligada" if a.get("ligada") else "✕ desligada"] for a in am["travas"]]), "## Consumo\n"]
        if self.d["consumo"]:
            partes += [centro([img(self.consumo(), "", "../")]), dobra("Os mesmos números em tabela", tabela(["Dia", "Leve", "Médio", "Forte"],
                       [[dia(data(v.get("dia"))) or m(v.get("dia"))] + [("%.2f" % num(v.get(k))).replace(".", ",") for k in ("leve", "medio", "forte")] for v in self.d["consumo"]]))]
        else:
            partes.append("Ainda não há consumo medido.\n")
        partes += ["## Saúde\n", tabela(["O que se confere", "Estado", "O que diz"], [[m(a.get("nome")), {"ok": "✓ em ordem", "atencao": "! atenção", "erro": "✕ com erro"}.get(a.get("estado"), m(a.get("estado"))), m(a.get("texto"))] for a in am["saude"]])]
        self.tela("ambiente", "ambiente", partes)

    def tudo(self):
        for passo in (self.readme, self.planos, self.frentes, self.mensagens, self.linha, self.produto, self.ambiente):
            passo()


def curva(pts):
    u = [q for i, q in enumerate(pts) if i == 0 or q != pts[i - 1]]
    d = "M%s %s" % (f(u[0][0]), f(u[0][1]))
    for i in range(1, len(u) - 1):
        a, b, c = u[i - 1], u[i], u[i + 1]
        r = min(7, ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** .5 / 2, ((c[0] - b[0]) ** 2 + (c[1] - b[1]) ** 2) ** .5 / 2)

        def rumo(n):
            t = ((n[0] - b[0]) ** 2 + (n[1] - b[1]) ** 2) ** .5 or 1
            return b[0] + (n[0] - b[0]) / t * r, b[1] + (n[1] - b[1]) / t * r

        p, q = rumo(a), rumo(c)
        d += "L%s %sQ%s %s %s %s" % (f(p[0]), f(p[1]), f(b[0]), f(b[1]), f(q[0]), f(q[1]))
    return d + "L%s %s" % (f(u[-1][0]), f(u[-1][1]))


def main():
    ap = argparse.ArgumentParser(description="Gera o painel do projeto em Markdown e SVG.")
    ap.add_argument("dados")
    ap.add_argument("saida")
    ap.add_argument("--fonte", choices=["sistema", "embutida", "recortada"], default="recortada")
    ap.add_argument("--fontes", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tela", "fontes"))
    a = ap.parse_args()
    with open(a.dados, encoding="utf-8") as arq:
        d = normalizar(json.load(arq))
    Painel(d, Saida(a.saida, a.fonte, a.fontes)).tudo()


if __name__ == "__main__":
    main()
