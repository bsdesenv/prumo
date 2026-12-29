"""As larguras das letras e o recorte da fonte: o que mede um texto e o que vai embutido no SVG.

A fonte é a Hanken Grotesk, em três pesos, recortada para as letras que os desenhos usam (licença OFL, em fontes/).
Só a biblioteca padrão.
"""
import base64
import json
import os
import struct
import zlib

from .texto import limpo

AQUI = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(AQUI, "larguras.json"), encoding="utf-8") as arquivo:
    LARGURAS = json.load(arquivo)
TABELA = {peso: dict(zip(LARGURAS["letras"], LARGURAS[peso])) for peso in ("400", "500", "700")}
_RECORTES = {}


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


class Recorte:
    """TTF estática, guardada em base64 ao lado do lugar de cada letra: zera no glyf as letras que o desenho não usa e embrulha em WOFF (zlib)."""

    def __init__(self, caminho):
        with open(caminho, encoding="utf-8") as a:
            fonte = json.load(a)
        self.mapa, b = fonte["letras"], base64.b64decode(fonte["ttf"])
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
        """Os desenhos de que um desenho composto depende."""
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


def recorte(peso):
    """O recorte da fonte de um peso, lido uma vez por processo."""
    if peso not in _RECORTES:
        _RECORTES[peso] = Recorte(os.path.join(AQUI, "fontes", "hanken-%d.json" % peso))
    return _RECORTES[peso]
