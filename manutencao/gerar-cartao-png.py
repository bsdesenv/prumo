#!/usr/bin/env python3
"""Gera docs/site/img/cartao.png, a imagem que aparece quando o site é compartilhado (og:image), com o
logo do README (img/prumo-claro.svg), a fonte e as cores do próprio site: no cabeçalho, o o pendurado rompe
a linha da barra; no cartão não há barra, e o nome precisa ser lido de primeira. Sem versão no cartão:
ele não envelhece a cada lançamento.

Precisa do Google Chrome ou do Chromium. Rode de novo quando mudar o logo, a assinatura ou as cores.

Uso: python3 manutencao/gerar-cartao-png.py
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(RAIZ, "docs", "site", "index.html")
SAIDA = os.path.join(RAIZ, "docs", "site", "img", "cartao.png")
LOGO = os.path.join(RAIZ, "docs", "site", "img", "prumo-claro.svg")
BASE = "file://" + os.path.join(RAIZ, "docs", "site") + "/"
LARGURA, ALTURA = 1200, 630  # o tamanho que os cartões de compartilhamento pedem


def sair(msg):
    sys.exit("gerar-cartao-png: " + msg)


def chrome():
    for nome in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        caminho = shutil.which(nome)
        if caminho:
            return caminho
    sair("sem Chrome nem Chromium no PATH")


def main():
    with open(SITE, encoding="utf-8") as f:
        html = f.read()
    estilo = re.search(r"<style>(.*?)</style>", html, re.S)
    if not estilo:
        sair("o estilo do site não foi achado em " + SITE)
    with open(LOGO, encoding="utf-8") as f:
        logo = f.read().strip()
    pagina = (
        f'<!doctype html><html><head><meta charset="utf-8"><base href="{BASE}"><style>{estilo.group(1)}'
        ":root{color-scheme:light;--bg:#d8d8d4}"
        f"html,body{{margin:0;width:{LARGURA}px;height:{ALTURA}px;overflow:hidden}}"
        "body{background:#d8d8d4;color:#111110;box-sizing:border-box;padding:64px 80px;"
        "display:flex;flex-direction:column;justify-content:space-between}"
        ".logo svg{height:100px;width:auto;display:block;overflow:visible}"
        ".cartao h1{font-size:80px;max-width:none;margin:0}"
        ".cartao p{font-size:31px;line-height:1.3;color:#55554f;margin:18px 0 0}"
        ".pe .faixa{height:18px;border:2px solid #111110;background:repeating-linear-gradient(135deg,#111110 0 10px,transparent 10px 20px)}"
        '.pe div{display:flex;justify-content:space-between;margin-top:20px;font:500 24px "JetBrains Mono",monospace}'
        "</style></head><body>"
        f'<div class="logo">{logo}</div>'
        '<div class="cartao"><h1>Sua IA no prumo.</h1>'
        "<p>Regras da casa, um processo do tamanho de cada tarefa e travas<br>que barram o erro antes do commit. Para Claude Code e OpenCode.</p></div>"
        '<div class="pe"><div class="faixa"></div><div><span>prumo.bsdesenv.com.br</span><span>código aberto · MIT</span></div></div>'
        "</body></html>"
    )
    with tempfile.TemporaryDirectory() as tmp:
        arq = os.path.join(tmp, "cartao.html")
        with open(arq, "w", encoding="utf-8") as f:
            f.write(pagina)
        png = os.path.join(tmp, "cartao.png")
        subprocess.run([chrome(), "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
                        "--virtual-time-budget=10000", "--force-device-scale-factor=1",
                        f"--window-size={LARGURA},{ALTURA}", "--screenshot=" + png, "file://" + arq],
                       capture_output=True, timeout=120)
        if not os.path.isfile(png):
            sair("o Chrome não gerou a captura")
        shutil.copy(png, SAIDA)
    print(f"gerar-cartao-png: {os.path.relpath(SAIDA, RAIZ)}, {LARGURA}x{ALTURA}")


if __name__ == "__main__":
    main()
