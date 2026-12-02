#!/usr/bin/env python3
"""Gera docs/site/img/instalador.png a partir do terminal do site, o mesmo texto que o portão de versão
confere. A imagem leva a versão num bloco tEXt ("versao"), e o verificar-versao.sh barra a tag quando a
imagem é de outra versão: o número velho não fica no README nem na prévia do site por esquecimento.

Precisa do Google Chrome ou do Chromium. As fontes são as do próprio site, em docs/site/fontes/.

Uso: python3 manutencao/gerar-instalador-png.py
"""
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(RAIZ, "docs", "site", "index.html")
SAIDA = os.path.join(RAIZ, "docs", "site", "img", "instalador.png")
BASE = "file://" + os.path.join(RAIZ, "docs", "site") + "/"  # a página temporária acha as fontes do site
ESCALA = 2  # a imagem sai com o dobro dos pixels, nítida em tela de alta densidade


def sair(msg):
    sys.exit("gerar-instalador-png: " + msg)


def chrome():
    for nome in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        caminho = shutil.which(nome)
        if caminho:
            return caminho
    sair("sem Chrome nem Chromium no PATH")


def com_versao(png, versao):
    """O PNG com um bloco tEXt "versao" antes do IEND."""
    dados = b"versao\x00" + versao.encode("ascii")
    bloco = struct.pack(">I", len(dados)) + b"tEXt" + dados + struct.pack(">I", zlib.crc32(b"tEXt" + dados) & 0xFFFFFFFF)
    fim = png.rindex(b"IEND") - 4
    return png[:fim] + bloco + png[fim:]


def main():
    with open(SITE, encoding="utf-8") as f:
        html = f.read()
    cabeca = html[html.index("<head>") + len("<head>"):html.index("</head>")]
    # O terminal do instalador é o marcado: o site tem outros, com as demonstrações das travas.
    m = re.search(r'<div class="term" data-term="instalador">.*?</pre>\s*</div>', html, re.S)
    if not m:
        sair("o terminal do site não foi achado em " + SITE)
    v = re.search(r"prumo@(\d+\.\d+\.\d+)", m.group(0))
    if not v:
        sair("o terminal do site não cita a versão")
    pagina = (
        f"<!doctype html><html><head><base href=\"{BASE}\">{cabeca}<style>"
        "html,body{margin:0;background:#fff}body{padding:24px;display:inline-block}"
        ".term{position:static;width:722px;box-shadow:0 14px 34px rgba(0,0,0,.20)}"
        f"</style></head><body>{m.group(0)}<script>"
        "document.fonts.ready.then(()=>document.body.setAttribute('data-tam',"
        "document.body.offsetWidth+'x'+document.body.offsetHeight))"
        "</script></body></html>"
    )
    navegador = chrome()
    base = [navegador, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
            "--virtual-time-budget=10000"]
    with tempfile.TemporaryDirectory() as tmp:
        arq = os.path.join(tmp, "terminal.html")
        with open(arq, "w", encoding="utf-8") as f:
            f.write(pagina)
        dom = subprocess.run(base + ["--dump-dom", "file://" + arq], capture_output=True, text=True, timeout=120).stdout
        tam = re.search(r'data-tam="(\d+)x(\d+)"', dom)
        if not tam:
            sair("o Chrome não mediu o terminal (a fonte carregou?)")
        largura, altura = tam.groups()
        png = os.path.join(tmp, "terminal.png")
        subprocess.run(base + [f"--force-device-scale-factor={ESCALA}", f"--window-size={largura},{altura}",
                               "--screenshot=" + png, "file://" + arq], capture_output=True, timeout=120)
        if not os.path.isfile(png):
            sair("o Chrome não gerou a captura")
        with open(png, "rb") as f:
            imagem = com_versao(f.read(), v.group(1))
    with open(SAIDA, "wb") as f:
        f.write(imagem)
    print(f"gerar-instalador-png: {os.path.relpath(SAIDA, RAIZ)}, versão {v.group(1)}, {largura}x{altura} a {ESCALA}x")


if __name__ == "__main__":
    main()
