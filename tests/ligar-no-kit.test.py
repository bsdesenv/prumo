#!/usr/bin/env python3
"""Harness do manutencao/ligar-no-kit.py: roda o script numa raiz temporária e confere o que monta.

Confere: nenhum <MODELO_ sobra nos agentes; todo comando de hook aponta para um arquivo de pecas/;
a segunda rodada não muda nada; o --conferir sai com 0; nada é escrito fora do .claude/ da raiz dada.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(KIT, "manutencao", "ligar-no-kit.py")
casos = []


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


def rodar(*args):
    return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True)


def listar(raiz):
    return sorted(os.path.relpath(os.path.join(d, f), raiz) for d, _, fs in os.walk(raiz) for f in fs)


def conteudo(raiz):
    saida = {}
    for rel in listar(raiz):
        with open(os.path.join(raiz, rel), encoding="utf-8") as f:
            saida[rel] = f.read()
    return saida


with tempfile.TemporaryDirectory() as tmp:
    raiz = os.path.join(tmp, "kit")
    os.makedirs(raiz)
    p1 = rodar("--raiz", raiz)
    feito = conteudo(raiz)
    conferir("a primeira rodada sai com 0", p1.returncode == 0)
    conferir("só escreve dentro de .claude/", feito and all(r.startswith(".claude" + os.sep) for r in feito))
    conferir("monta os três agentes e o settings",
             sorted(feito) == sorted([".claude/agents/mecanico.md", ".claude/agents/levantamento.md",
                                      ".claude/agents/pleno.md", ".claude/settings.json"]))
    conferir("nenhum <MODELO_ sobra", all("<MODELO_" not in t for t in feito.values()))
    conferir("o pleno no sonnet e o leve no haiku",
             "model: sonnet" in feito[".claude/agents/pleno.md"]
             and "model: haiku" in feito[".claude/agents/mecanico.md"])
    cfg = json.loads(feito[".claude/settings.json"])
    comandos = [cfg["statusLine"]["command"]] + [h["command"] for gs in cfg["hooks"].values()
                                                for g in gs for h in g["hooks"]]
    caminhos = [re.findall(r'"\$CLAUDE_PROJECT_DIR/([^"]+)"', c) for c in comandos]
    conferir("todo comando aponta para um arquivo de pecas/, na conferência e na execução",
             all(len(cs) == 2 and cs[0] == cs[1] and cs[0].startswith("pecas/")
                 and os.path.isfile(os.path.join(KIT, cs[0])) for cs in caminhos))
    conferir("os hooks de projeto ficam fora",
             not any(x in c for c in comandos for x in ("aviso-kit", "aviso-travas", "aviso-plano", "aviso-delegacao")))
    conferir("as travas entram", all(any(t in c for c in comandos)
                                     for t in ("safety-net", "trava-escrita", "trava-pleno")))
    p2 = rodar("--raiz", raiz)
    conferir("a segunda rodada não muda nada", p2.returncode == 0 and "0 arquivo(s)" in p2.stdout
             and conteudo(raiz) == feito)
    p3 = rodar("--raiz", raiz, "--conferir")
    conferir("o --conferir sai com 0: " + p3.stdout[-200:], p3.returncode == 0)
    with open(os.path.join(raiz, ".claude", "agents", "pleno.md"), "a", encoding="utf-8") as f:
        f.write("sobra\n")
    conferir("o --conferir sai com 1 se o .claude/ difere", rodar("--raiz", raiz, "--conferir").returncode == 1)
    ja = os.path.join(raiz, ".claude", "outro.txt")
    with open(ja, "w", encoding="utf-8") as f:
        f.write("meu")
    rodar("--raiz", raiz)
    conferir("não apaga o que já existe", os.path.isfile(ja))

falhas = [n for n, ok in casos if not ok]
for n, ok in casos:
    print(("ok     " if ok else "FALHA  ") + n)
print(f"ligar-no-kit: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
