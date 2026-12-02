#!/usr/bin/env python3
"""Confere os links relativos da doc do kit: o arquivo existe e, com #ancora, o titulo tambem.

Uso, da raiz do kit:  python3 manutencao/verificar-links.py [ARQUIVO.md ...]
Sem argumento, confere a doc de quem chega e de quem mantem: o README, a DOCUMENTACAO, o LEIA-ME,
os dois roteiros, o CHANGELOG e o roteador. Link externo (http, mailto) e link dentro de bloco de
codigo ou de crase ficam de fora. A ancora segue a regra do GitHub: minusculas, sem pontuacao,
espaco vira hifen, e titulo repetido ganha -1, -2.

So existe no kit e nao vai aos projetos. Sai 1 com um link quebrado por linha.
"""
import os
import re
import sys

PADRAO = ["README.md", "docs/DOCUMENTACAO.md", "docs/LEIA-ME.md", "COMO-REPLICAR.md", "ATUALIZAR.md",
          "CHANGELOG.md", "skills/ambiente-ia/SKILL.md"]
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
CRASE = re.compile(r"`[^`]*`")
TITULO = re.compile(r"^#{1,6}\s+(.*?)\s*#*\s*$")


def linhas_de_texto(caminho):
    """(numero, linha) fora de bloco de codigo."""
    dentro = False
    with open(caminho, encoding="utf-8") as f:
        for n, linha in enumerate(f, 1):
            if linha.lstrip().startswith("```"):
                dentro = not dentro
                continue
            if not dentro:
                yield n, linha


def ancoras(caminho, cache={}):
    if caminho not in cache:
        vezes, achadas = {}, set()
        for _, linha in linhas_de_texto(caminho):
            m = TITULO.match(linha)
            if not m:
                continue
            base = re.sub(r"[^\w\- ]", "", m.group(1).lower()).replace(" ", "-")
            n = vezes.get(base, 0)
            vezes[base] = n + 1
            achadas.add(base if n == 0 else "%s-%d" % (base, n))
        cache[caminho] = achadas
    return cache[caminho]


def conferir(caminho):
    quebrados = []
    pasta = os.path.dirname(caminho)
    for n, linha in linhas_de_texto(caminho):
        for alvo in LINK.findall(CRASE.sub("", linha)):
            if re.match(r"[a-z]+:", alvo):
                continue
            arquivo, _, ancora = alvo.partition("#")
            destino = os.path.normpath(os.path.join(pasta, arquivo)) if arquivo else caminho
            if not os.path.exists(destino):
                quebrados.append("%s:%d: %s (arquivo nao existe)" % (caminho, n, alvo))
            elif ancora and destino.endswith(".md") and ancora.lower() not in ancoras(destino):
                quebrados.append("%s:%d: %s (secao nao existe)" % (caminho, n, alvo))
    return quebrados


def main(args):
    arquivos = args or [a for a in PADRAO if os.path.exists(a)]
    quebrados = [q for a in arquivos for q in conferir(a)]
    for q in quebrados:
        print(q)
    if quebrados:
        print("links: %d quebrado(s)" % len(quebrados))
        return 1
    print("links: %d arquivo(s), nenhum link quebrado" % len(arquivos))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
