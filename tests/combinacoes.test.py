#!/usr/bin/env python3
"""Prova do AC-503 (V6): as 768 combinacoes de runtimes e opcionais, numa funcao pura.

Para cada combinacao, as pecas instaladas saem do proprio instalador (copias.planejar, sem regra copiada):
as `previstas` do atualizar e o destino de cada copia de instancia. Os comandos de trava do modelo
(pecas/claude/settings.json, onFailure block) citam a peca sob $CLAUDE_PROJECT_DIR.
- Com o Claude Code entre os runtimes (512): nenhuma trava cita peca que nao se instala.
- So com o OpenCode (256): a unica trava sem peca e a do Claude Code (trava-escrita.py), de proposito.
- As pecas citadas pelas travas sao as do maquina.json com "trava": true.
A mutacao roda sobre copias carregadas na memoria: o settings.json e o maquina.json reais nao mudam.
"""
import copy
import itertools
import json
import os
import re
import sys
import time

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)
from instalador import copias  # noqa: E402

CITA = re.compile(r'"\$CLAUDE_PROJECT_DIR/([^"]+)"')
TRAVA_SO_DO_CLAUDE = {".claude/hooks/trava-escrita.py"}
falhas = []


def conferir(nome, ok, detalhe=""):
    print(("ok     " if ok else "FALHA  ") + nome + ((" -- " + detalhe) if detalhe and not ok else ""))
    if not ok:
        falhas.append(nome)


def carregar(nome):
    with open(os.path.join(AQUI, nome), encoding="utf-8") as f:
        return json.load(f)


def travas_citadas(modelo):
    """Pecas citadas pelos comandos com onFailure block, no modelo de settings."""
    citadas = set()
    for grupos in modelo["hooks"].values():
        for g in grupos:
            for h in g["hooks"]:
                if h.get("onFailure") == "block":
                    citadas.update(CITA.findall(h["command"]))
    return citadas


def instaladas(manifesto, runtimes, opcionais):
    """Destinos que a combinacao instala, pela regra do instalador (copias.planejar)."""
    valor = {"runtimes": list(runtimes)}
    valor.update({"opcionais." + k: v for k, v in opcionais.items()})
    ctx = {"respostas": {"valor": valor}, "manifesto": manifesto, "kit": AQUI, "mem": "/mem", "proj": "/projeto-que-nao-existe"}
    destinos = set()
    for a in copias.planejar(ctx):
        if a["tipo"] == "atualizar":
            destinos.update(a["previstas"])
        elif a["tipo"] == "copia":
            destinos.add(a["destino"])
    return destinos


def combinacoes(manifesto):
    chaves = sorted(manifesto["opcionais"])
    for runtimes in (("claude",), ("opencode",), ("claude", "opencode")):
        for bits in itertools.product((True, False), repeat=len(chaves)):
            yield runtimes, dict(zip(chaves, bits))


def avaliar(modelo, manifesto):
    """Devolve (total, defeitos): cada defeito e (runtimes, opcionais, o que falhou)."""
    citadas = travas_citadas(modelo)
    marcadas = {p["destino"] for p in manifesto["pecas"] if p.get("trava")}
    defeitos, total = [], 0
    if citadas != marcadas:
        defeitos.append((None, None, "travas citadas %s != pecas com trava %s" % (sorted(citadas), sorted(marcadas))))
    for runtimes, opc in combinacoes(manifesto):
        total += 1
        sem_peca = citadas - instaladas(manifesto, runtimes, opc)
        esperado = set() if "claude" in runtimes else TRAVA_SO_DO_CLAUDE
        if sem_peca != esperado:
            defeitos.append((runtimes, opc, "trava sem peca %s, esperado %s" % (sorted(sem_peca), sorted(esperado))))
    return total, defeitos


def resumo(defeitos):
    d = defeitos[0]
    return "%d defeitos; o primeiro: runtimes=%s %s" % (len(defeitos), d[0], d[2])


def mutar_hook(modelo, de, para):
    """Troca a peca citada pelos comandos de trava que citam `de`; devolve (copia, quantos)."""
    mut, n = copy.deepcopy(modelo), 0
    for grupos in mut["hooks"].values():
        for g in grupos:
            for h in g["hooks"]:
                if h.get("onFailure") == "block" and de in h["command"]:
                    h["command"] = h["command"].replace(de, para)
                    n += 1
    return mut, n


def mutar_sinal(manifesto, destino, sinal):
    """Muda o sinal da peca `destino`; devolve (copia, quantas)."""
    mut, n = copy.deepcopy(manifesto), 0
    for p in mut["pecas"]:
        if p["destino"] == destino:
            p["sinal"] = sinal
            n += 1
    return mut, n


inicio = time.time()
modelo, manifesto = carregar("pecas/claude/settings.json"), carregar("maquina.json")
total, defeitos = avaliar(modelo, manifesto)
conferir("o catalogo tem 8 opcionais e as combinacoes somam 768", total == 768 and len(manifesto["opcionais"]) == 8, str(total))
conferir("as 768 combinacoes: nenhuma trava aponta para peca que nao se instala (so a do Claude Code, so com OpenCode)",
         not defeitos, resumo(defeitos) if defeitos else "")

# Mutante 1: a trava da pleno passa a apontar para peca de opcional (custo).
mut, n = mutar_hook(modelo, "trava-pleno.py", "aviso-lote.py")
_, d = avaliar(mut, manifesto)
conferir("mutante: hook de trava apontado para peca de opcional faz o teste falhar", n > 0 and bool(d))

# Mutante 2: a trava-pleno vira `claude`, e some do projeto so com OpenCode.
mut, n = mutar_sinal(manifesto, ".claude/hooks/trava-pleno.py", "claude")
_, d = avaliar(modelo, mut)
conferir("mutante: trava de runtime virando so do Claude Code faz o teste falhar", n > 0 and bool(d))

# Mutante 3: a trava-escrita passa a `runtime`: a decisao (sem peca so com OpenCode) deixa de valer.
mut, n = mutar_sinal(manifesto, ".claude/hooks/trava-escrita.py", "runtime")
_, d = avaliar(modelo, mut)
conferir("mutante: trava-escrita instalada so com OpenCode tambem e vista (a decisao fica travada)", n > 0 and bool(d))

print("tempo: %.2fs" % (time.time() - inicio))
if falhas:
    print("\n%d falha(s)" % len(falhas))
    sys.exit(1)
print("\ntudo certo")
