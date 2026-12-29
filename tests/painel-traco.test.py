#!/usr/bin/env python3
"""Prova o traço do painel: o texto dos outros sai como texto, em conteúdo e em atributo; o SVG abre num leitor de
XML sem elemento nem atributo a mais; a mesma entrada dá o mesmo arquivo, byte a byte; e a versão que não escapa o
atributo é reprovada. Uso: python3 tests/painel-traco.test.py
"""
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

RAIZ = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [RAIZ]
from instalador.painel.desenho import letras, texto, traco  # noqa: E402

DESENHO = os.path.join(RAIZ, "instalador", "painel", "desenho")
FALHAS = []
TOTAL = 0
ELEMENTOS = {"svg", "style", "defs", "linearGradient", "stop", "rect", "path", "text", "circle"}
ATRIBUTOS = {"xmlns", "width", "height", "viewBox", "role", "aria-label", "x", "y", "rx", "class", "fill", "stroke",
             "stroke-width", "stroke-dasharray", "d", "transform", "cx", "cy", "r", "font-size", "font-weight",
             "textLength", "lengthAdjust", "offset", "stop-color", "x1", "y1", "x2", "y2", "id", "style"}
CONTROLE_NA_SAIDA = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069"
                               "\ud800-\udfff\ufffe\uffff]")
# As marcas que o próprio painel escreve, com os atributos exatos: qualquer outra é texto que virou código.
MARCAS_DO_PAINEL = re.compile(r'</?(?:span|code|strong|details|summary|p)>|<a href="[^"<>]*">|</a>')
IMAGEM = re.compile(r'(?:<a href="[^"<>]*">)?<img src="img/[a-z0-9.-]+" width="\d+" alt="[^"<>]*">(?:</a>)?')
CERCA = re.compile(r"(?ms)^(`{3,})[a-z]*\n.*?^\1\s*$")
DIRECAO = [0x200E, 0x200F, 0x061C] + list(range(0x202A, 0x202F)) + list(range(0x2066, 0x206A))


def conferir(nome, ok, detalhe=""):
    global TOTAL
    TOTAL += 1
    if not ok:
        FALHAS.append(nome)
        print("FALHA  %s%s" % (nome, " | %s" % (detalhe,) if detalhe else ""))


HOSTIS = [
    "<b>negrito</b>",
    "<script>alert(1)</script>",
    "<img src=x onerror=alert(1)>",
    "</svg><script>alert(1)</script>",
    "</text></svg>",
    "[link](javascript:alert(1))",
    "![imagem](https://exemplo.com/a.png)",
    "[ref][1]",
    "<https://exemplo.com>",
    "javascript:alert(1)",
    "JaVaScRiPt:alert(1)",
    "java script:alert(1)",
    "java&#x09;script:alert(1)",
    "data:text/html;base64,PHNjcmlwdD4=",
    "vbscript:msgbox(1)",
    "\x1b[31mvermelho\x1b[0m",
    "\x1b]0;titulo\x07",
    "\u202einvertido\u202c",
    "\u2066isolado\u2069",
    "\u200ebidi\u200f\u061c",
    "nulo\x00\x08\x7f\x85",
    "\ud800solto\udfff",
    "\ufffe\uffff",
    "emoji \U0001F680\U0001F642\U0001F44D",
    "\u0639\u0631\u0628\u064a: \u0645\u0631\u062d\u0628\u0627 \u0628\u0627\u0644\u0639\u0627\u0644\u0645",
    "crase `simples` e ``dupla``",
    "```\ncerca\n```",
    "| tabela | com barra |\n|---|---|",
    "linha 1\nlinha 2\r\nlinha 3",
    "# título falso\n## subtítulo",
    "- item\n* item\n+ item\n1. item",
    "> citação",
    "&amp; &lt; &#60;",
    "\"aspas\" 'simples' & <>",
    "@usuario #123 www.exemplo.com ex:abc:def",
    "$x$ \\frac{1}{2}",
    "*negrito* _itálico_ ~tachado~",
    "<!-- comentário -->",
    "<a href=\"javascript:alert(1)\">x</a>",
    "ab" * 2500,
]


def inerte(saida):
    """Sem o que a casa de Markdown leria: fora de cerca, nenhum <, >, [, ] nem crase, além das marcas do painel."""
    resto = re.sub(r"(?m)^> ", "", MARCAS_DO_PAINEL.sub("", CERCA.sub("", saida)))
    return not any(c in resto for c in "<>[]`")


def links_seguros(saida):
    """Cada href e src aponta para relativo, http ou https."""
    for valor in re.findall(r'(?:href|src)="([^"]*)"', saida):
        v = html.unescape(valor).strip()
        if v.startswith("//") or (re.match(r"[a-z][a-z0-9+.\-]*:", v, re.I) and not re.match(r"https?://", v, re.I)):
            return False
    return True


def svg_que_abre(svg):
    """A raiz do SVG, se ele abre num leitor de XML e só tem elementos e atributos do desenho; senão None."""
    try:
        raiz = ET.fromstring(svg.encode("utf-8"))
    except (ET.ParseError, UnicodeEncodeError):
        return None
    for no in raiz.iter():
        if no.tag.split("}")[-1] not in ELEMENTOS or any(a not in ATRIBUTOS for a in no.attrib):
            return None
    return raiz


def problemas(t):
    """O que sai errado com um texto hostil, em cada função pública do traço."""
    erros = []
    md = {
        "m": texto.m(t),
        "em_linha": texto.em_linha(t),
        "markdown_seguro": texto.markdown_seguro(t),
        "codigo": texto.codigo(t),
        "cerca": texto.cerca(t),
        "tabela": texto.tabela(["Coluna"], [[texto.m(t), texto.codigo(t)]]),
        "dobra": texto.dobra(t, "corpo"),
        "centro": texto.centro([texto.codigo(t)]),
    }
    for nome, saida in md.items():
        if not inerte(saida):
            erros.append("%s não sai inerte" % nome)
        if not links_seguros(CERCA.sub("", saida)):
            erros.append("%s deixa endereço fora de relativo, http e https" % nome)
    s = traco.Svg(400, 60)
    s.texto(10, 20, t)
    s.etiqueta(10, 30, t, "parada")
    d = s.desenho(t, t)
    raiz = svg_que_abre(d.svg)
    if raiz is None:
        return erros + ["o SVG não abre num leitor de XML, ou leva elemento ou atributo a mais"]
    textos = [no.text for no in raiz.iter() if no.tag.split("}")[-1] == "text"]
    esperado = [texto.limpo(t)] * 2 if texto.limpo(t) else []
    if textos != esperado:
        erros.append("o texto saiu como elemento: %r" % (textos[:2],))
    if raiz.get("aria-label") != texto.limpo(t):
        erros.append("o rótulo do atributo não confere")
    if CONTROLE_NA_SAIDA.search(d.svg) or not re.match(r"[a-z0-9-]+\.[0-9a-f]{8}\.svg$", d.nome):
        erros.append("o SVG ou o nome do arquivo leva caractere proibido")
    img = texto.img(d, t, "")
    if not IMAGEM.fullmatch(img) or not links_seguros(img):
        erros.append("a imagem leva marca ou atributo a mais, ou endereço que não é relativo, http nem https")
    for linha in [letras.cortar(t, 120, 13)] + letras.quebrar(t, 200, 13, 400, 2):
        if CONTROLE_NA_SAIDA.search(linha) or texto.limpo(linha) != linha:
            erros.append("a medida do texto deixa caractere proibido")
    return erros


def saida_inteira():
    """Um resumo de tudo que o traço escreve para a mesma entrada: o que se compara entre rodadas."""
    h = hashlib.sha256()
    for t in HOSTIS:
        s = traco.Svg(400, 60)
        s.texto(10, 20, t)
        s.etiqueta(10, 30, t, "parada")
        d = s.desenho(t, t)
        for pedaco in (d.nome, d.svg, texto.markdown_seguro(t), texto.tabela(["Coluna"], [[texto.m(t)]]), texto.img(d, t, "")):
            h.update(pedaco.encode("utf-8"))
    return h.hexdigest()


if "--resumo" in sys.argv:
    print(saida_inteira())
    sys.exit(0)

# As letras, o escape e a imagem
with open(os.path.join(DESENHO, "larguras.json"), encoding="utf-8") as a:
    chaves = set(json.load(a))
conferir("a fonte recortada é a única: sem woff2 embutido na pasta", not any(n.endswith(".woff2") for n in os.listdir(os.path.join(DESENHO, "fontes"))))
conferir("larguras.json traz só as letras e os três pesos", chaves == {"letras", "400", "500", "700"}, sorted(chaves))
conferir("limpo tira controle, inversão de leitura e o que o XML proíbe",
         all(texto.limpo("a" + chr(c) + "b") == "ab" for c in DIRECAO) and texto.limpo("a\ufffeb\uffffc\ud800d\x07e") == "abcde")
conferir("limpo tira quebra de linha e junta os espaços", texto.limpo(" a\n\tb  c\r ") == "a b c")
conferir("escapa cobre aspas duplas e simples, & < >", texto.escapa('"\'&<>') == "&quot;&#39;&amp;&lt;&gt;")
conferir("endereço ruim vira texto, em qualquer disfarce",
         all(texto.endereco(e) == "" for e in ["javascript:alert(1)", "JAVASCRIPT:alert(1)", " javascript:alert(1)",
                                              "java script:alert(1)", "java&#x09;script:alert(1)", "&#106;avascript:x",
                                              "java\x00script:x", "data:text/html,x", "vbscript:x", "//evil.example/x"]))
conferir("endereço só relativo ou http/https",
         all(texto.endereco(e) != "" for e in ["https://exemplo.com/a?b=1&c=2", "http://exemplo.com", "telas/planos.md", "../img/x.svg"]))
conferir("o espaço no nome do arquivo não quebra o link", texto.endereco("docs/meu plano.md") == "docs/meu%20plano.md")
conferir("a tabulação do código vira espaço", texto.markdown_seguro("```\n\tx\n```") == "```\n    x\n```")
conferir("tabela não deixa barra nem quebra de linha fechar a célula",
         texto.tabela(["A"], [["x|y\nz"]]).split("\n")[2] == "| x&#124;y z |")

# Os 40 textos hostis: Markdown inerte e SVG que abre, em conteúdo e em atributo
conferir("são 40 textos hostis", len(HOSTIS) == 40, len(HOSTIS))
ruins = [(i, p) for i, t in enumerate(HOSTIS) for p in [problemas(t)] if p]
conferir("40 textos hostis saem inertes no Markdown e no SVG", not ruins, ruins[:3])

# A mesma entrada dá o mesmo arquivo, em outra semente de hash
rodadas = []
for semente in ("1", "2"):
    r = subprocess.run([sys.executable, os.path.abspath(__file__), "--resumo"], capture_output=True, text=True,
                       env=dict(os.environ, PYTHONHASHSEED=semente), timeout=600)
    rodadas.append(r.stdout.strip() if r.returncode == 0 else "saiu %d" % r.returncode)
local = saida_inteira()
conferir("a mesma entrada dá o mesmo arquivo, byte a byte", rodadas[0] == rodadas[1] == local, rodadas)

# A versão que esquece de escapar o atributo é reprovada, e a real passa
PROVA = ("import sys, xml.etree.ElementTree as ET\nsys.path.insert(0, %r)\nfrom desenho import traco\n"
         "ELEM, ATR = %r, %r\n"
         "d = traco.Svg(200, 40).desenho('x', '\"><b/>')\n"
         "try:\n    raiz = ET.fromstring(d.svg.encode('utf-8'))\n"
         "    ok = all(n.tag.split('}')[-1] in ELEM and all(a in ATR for a in n.attrib) for n in raiz.iter())\n"
         "    print('abre' if ok else 'nao abre')\nexcept ET.ParseError:\n    print('nao abre')\n")


def abre_com(pasta):
    """Roda o desenho de um rótulo hostil numa pasta do pacote, e diz se o SVG abre sem elemento nem atributo a mais."""
    r = subprocess.run([sys.executable, "-c", PROVA % (pasta, ELEMENTOS, ATRIBUTOS)], capture_output=True, text=True, timeout=120)
    return r.stdout.strip()


tmp = tempfile.mkdtemp(prefix="traco-mutante-")
try:
    copia = os.path.join(tmp, "desenho")
    shutil.copytree(DESENHO, copia, ignore=shutil.ignore_patterns("__pycache__"))
    with open(os.path.join(copia, "traco.py"), encoding="utf-8") as a:
        codigo = a.read()
    trecho = "texto.escapa(rotulo), estilo"
    conferir("o mutante acha o trecho do atributo", codigo.count(trecho) == 1)
    with open(os.path.join(copia, "traco.py"), "w", encoding="utf-8") as a:
        a.write(codigo.replace(trecho, "texto.limpo(rotulo), estilo"))
    conferir("o mutante que não escapa o atributo é reprovado pelo leitor de XML", abre_com(tmp) == "nao abre")
    conferir("a versão real abre o mesmo rótulo no leitor de XML", abre_com(os.path.join(RAIZ, "instalador", "painel")) == "abre")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("painel-traco: %d passaram, %d falharam" % (TOTAL - len(FALHAS), len(FALHAS)))
sys.exit(1 if FALHAS else 0)
