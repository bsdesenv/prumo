#!/usr/bin/env python3
"""Prova que a documentação das travas e dos avisos bate com os hooks que o prumo liga.

A fonte é pecas/claude/settings.json: os scripts são os de `.claude/hooks/` nos comandos de hook; o
statusline fica de fora da conta. Confere, no docs/DOCUMENTACAO.md: a contagem escrita em "instala N
hooks" (seção 10); o nome de cada script na seção 10; a linha "Hooks do runtime" com as travas pelo nome
e os avisos pela contagem; e cada script na árvore de `.claude/`. Uso: python3 tests/doc-hooks.test.py [RAIZ].
"""
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
RAIZ = os.path.realpath(sys.argv[1]) if len(sys.argv) > 1 else AQUI

NUMEROS = {w: n for n, w in enumerate(
    "zero um dois três quatro cinco seis sete oito nove dez onze doze treze catorze quinze".split())}
NUMEROS["tres"] = 3

FALHAS = []
TOTAL = 0


def conferir(nome, ok):
    global TOTAL
    TOTAL += 1
    if not ok:
        FALHAS.append(nome)
        print("FALHA  " + nome)


with open(os.path.join(RAIZ, "pecas/claude/settings.json"), encoding="utf-8") as f:
    cfg = json.load(f)
comandos = [h.get("command", "") for grupos in cfg.get("hooks", {}).values()
            for g in grupos for h in g.get("hooks", [])]
ligados = set(re.findall(r"\.claude/hooks/([\w-]+\.(?:py|sh))", " ".join(comandos)))
conferir("o settings.json liga hooks", len(ligados) > 0)
avisos = sorted(n for n in ligados if n.startswith("aviso-"))
travas = sorted(n for n in ligados if not n.startswith("aviso-"))
print(f"settings: {len(ligados)} scripts ({len(travas)} travas, {len(avisos)} avisos)")

with open(os.path.join(RAIZ, "docs/DOCUMENTACAO.md"), encoding="utf-8") as f:
    doc = f.read()
linhas = doc.splitlines()

partes = doc.split("\n## 10. ", 1)
conferir("a seção 10 (as travas) existe", len(partes) == 2)
secao10 = partes[1].split("\n## 11. ", 1)[0] if len(partes) == 2 else ""

m = re.search(r"instala (\w+) hooks no Claude Code", secao10)
conferir("a seção 10 diz quantos hooks o prumo instala", m is not None)
if m:
    conferir(f"a seção 10 diz {len(ligados)} hooks, como o settings.json (diz {m.group(1)})",
             NUMEROS.get(m.group(1)) == len(ligados))

for nome in sorted(ligados):
    stem = nome.rsplit(".", 1)[0]
    conferir(f"{nome} aparece na seção 10", re.search(r"(?<![\w-])" + re.escape(stem) + r"(?![\w-])", secao10) is not None)
    conferir(f"{nome} aparece na árvore de .claude/", f"hooks/{nome}" in doc)

linha_runtime = next((l for l in linhas if l.startswith("| Hooks do runtime |")), "")
conferir("a tabela de camadas tem a linha 'Hooks do runtime'", linha_runtime != "")
for nome in travas:
    stem = nome.rsplit(".", 1)[0]
    conferir(f"a linha 'Hooks do runtime' nomeia a trava {stem}", stem in linha_runtime)
m = re.search(r"(\w+) avisos", linha_runtime)
conferir("a linha 'Hooks do runtime' diz quantos avisos", m is not None)
if m:
    conferir(f"a linha 'Hooks do runtime' diz {len(avisos)} avisos, como o settings.json (diz {m.group(1)})",
             NUMEROS.get(m.group(1)) == len(avisos))

conferir("o statusline é citado no docs/DOCUMENTACAO.md", "statusline" in doc)

print(f"doc-hooks: {TOTAL - len(FALHAS)} passaram, {len(FALHAS)} falharam")
sys.exit(1 if FALHAS else 0)
