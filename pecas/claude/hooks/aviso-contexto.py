#!/usr/bin/env python3
"""Aviso de contexto: hook Stop e UserPromptSubmit do Claude Code.

Por que existe: o gasto e a soma do contexto de cada chamada, e o contexto so cresce. O statusline
mostra o numero, mas ninguem olha. Calculo igual ao do .claude/statusline.py: a ultima chamada com
usage do transcript (cache lido + cache gravado + input). Faixas: ate 150k verde, ate 300k amarelo,
acima vermelho; com CLAUDE_CODE_AUTO_COMPACT_WINDOW, 60% e 80% dela (faixas()).

Cada evento fala com quem pode agir nele:
  Stop              ao usuario (systemMessage), no fim de cada resposta fora do verde: e quando ele
                    escolhe o proximo pedido, entao e quando /clear e pausa ainda tem efeito. Diz a
                    faixa e quanto uma pausa acima do TTL regrava.
  UserPromptSubmit  so ao modelo (additionalContext): delegar a leitura. Aviso ao usuario aqui chega
                    com o pedido ja enviado e a tarefa rodando, quando nao ha mais o que decidir.

Avisa, nunca bloqueia: sem decision, e toda falha sai com 0 e em silencio.
"""

import json
import os
import re
import sys
from pathlib import Path

MINUTOS = {"5m": 5, "1h": 60}


def carregar_precos():
    """(modelos, gravacao) do precos.json, ao lado de pecas/claude/. Ausente ou invalido: sem modelos (todo
    modelo fica sem custo) e a gravacao padrao, em silencio, porque hook que falha sai calado."""
    try:
        caminho = os.environ.get("PRUMO_PRECOS") or Path(__file__).resolve().parent.parent / "precos.json"
        with open(caminho, encoding="utf-8") as f:
            dados = json.load(f)
        modelos = dados["modelos"]
        if not isinstance(modelos, dict):
            raise ValueError("modelos")
        gravacao = {"5m": float(dados["gravacao"]["5m"]), "1h": float(dados["gravacao"]["1h"])}
        return modelos, gravacao
    except (OSError, ValueError, KeyError, TypeError):
        return {}, {"5m": 1.25, "1h": 2.0}


MODELOS, GRAVACAO = carregar_precos()


def faixas():
    # A mesma funcao existe em statusline.py: as duas mudam juntas.
    try:
        janela = int(os.environ.get("CLAUDE_CODE_AUTO_COMPACT_WINDOW", ""))
    except ValueError:
        janela = 0
    if janela > 0:
        return janela * 60 // 100, janela * 80 // 100
    return 150_000, 300_000


def ler(caminho):
    """(contexto, modelo, TTL) da ultima chamada principal com usage. O TTL vem da ultima chamada
    principal que gravou cache: leitura pura nao diz nada sobre ele. Sem gravacao, 5m."""
    ctx, modelo, ttl = 0, None, "5m"
    for linha in open(caminho, errors="replace", encoding="utf-8"):
        if '"usage"' not in linha:
            continue
        try:
            d = json.loads(linha)
        except ValueError:
            continue
        if d.get("isSidechain"):
            continue
        m = d.get("message") or {}
        u = m.get("usage") or {}
        cc = u.get("cache_creation_input_tokens") or 0
        det = u.get("cache_creation")
        cc1h = (det.get("ephemeral_1h_input_tokens") or 0) if isinstance(det, dict) else 0
        if cc > 0:
            ttl = "1h" if cc1h and 2 * cc1h >= cc else "5m"
        total = (u.get("cache_read_input_tokens") or 0) + cc + (u.get("input_tokens") or 0)
        if total:
            ctx, modelo = total, m.get("model")
    return ctx, modelo, ttl


def preco_entrada(modelo, contexto):
    """US$/MTok de entrada, ou None fora da tabela. Mesma busca do medir-consumo: ID exato, sem o
    contexto `[...]` nem a data `-AAAAMMDD`; nunca prefixo. Faixa `acima_de` vale quando o contexto passa dela."""
    linha = MODELOS.get(re.sub(r"-\d{8}$", "", re.sub(r"\[[^\]]*\]$", "", str(modelo or ""))))
    if linha is None:
        return None
    if "acima_de" in linha and contexto > linha["acima_de"]:
        linha = linha["acima"]
    return linha.get("entrada")


def custo(ctx, modelo, ttl):
    """US$ de regravar ctx tokens: input do modelo x multiplicador de gravacao do TTL. None sem preco."""
    entrada = preco_entrada(modelo, ctx)
    if entrada is None:
        return None
    return ctx / 1e6 * entrada * GRAVACAO[ttl]


def main():
    e = json.load(sys.stdin)
    evento = e.get("hook_event_name")
    tp = e.get("transcript_path") or ""
    if evento not in ("Stop", "UserPromptSubmit") or not tp or not os.path.exists(tp):
        return
    ctx, modelo, ttl = ler(tp)
    amarelo, vermelho = faixas()
    if ctx <= amarelo:
        return
    n = ctx // 1000
    if evento == "Stop":
        faixa = "amarelo" if ctx <= vermelho else "vermelho"
        valor = custo(ctx, modelo, ttl)
        texto = "?" if valor is None else f"{valor:.2f}"
        print(json.dumps({"systemMessage":
            f"Contexto em {n}k ({faixa}). Tarefa nova? /clear e retome pelo plano em docs/plans/."
            f" Pausa acima de {MINUTOS[ttl]} min regrava ~{n}k (US$ {texto})."}))
        return
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "UserPromptSubmit",
        "additionalContext":
            f"Contexto em {n}k. Delegue toda leitura e execução a subagente (spec/roteamento.md,"
            " Quem executa) e não leia arquivo inteiro na sessão principal. Não peça /clear ao"
            " usuário: o aviso saiu para ele no fim da resposta anterior.",
    }}))


try:
    main()
except Exception:
    pass
sys.exit(0)
