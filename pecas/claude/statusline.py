#!/usr/bin/env python3
"""Statusline: mostra o tamanho do contexto e o custo desta sessao.

O gasto do projeto e a soma do contexto de cada chamada, e o contexto so cresce.
Sem numero na tela, a sessao engorda ate 700k sem ninguem perceber. Amarelo e
vermelho em 60% e 80% de CLAUDE_CODE_AUTO_COMPACT_WINDOW, para o vermelho chegar antes
da compactacao; sem a variavel, 150k e 300k: vermelho quer dizer /clear antes da
proxima tarefa.

Os numeros vem do Claude Code quando ele os manda: cost.total_cost_usd (custo), context_window.
current_usage (contexto) e prompt_cache (chamadas, taxa de acerto e vencimento do cache). Campo
ausente (versao antiga) cai no calculo pelo transcript e pelo precos.json, ao lado deste script,
copia da busca de medir-consumo.py para o statusline ficar autonomo. Modelo fora da tabela mostra
"US$ ?": nunca o preco de um vizinho. O cache vigente aparece como "cache 91% ate 14:32" (hora, nao
minutos restantes: a linha so redesenha a cada evento, e a hora nao envelhece) e, vencido, "cache
frio". Sem prompt_cache, nada.

Mostra tambem o esforco da ultima resposta da sessao principal (o campo effort do
transcript), com o max em vermelho: quem liga o max e o usuario, com /effort max, e o
modelo nao ve o proprio esforco. Em 07/11/2026, no projeto de origem, 205 chamadas em max
foram um terco do gasto de 14 dias, a ~10x o raciocinio do xhigh por chamada.
"""

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

# PRUMO_PRECOS aponta outra tabela (só o harness usa; em projeto vale o precos.json ao lado).
CAMINHO_PRECOS = Path(os.environ["PRUMO_PRECOS"]) if os.environ.get("PRUMO_PRECOS") else Path(__file__).resolve().parent / "precos.json"
V, A, R, Z, C = "\033[32m", "\033[33m", "\033[31m", "\033[0m", "\033[2m"


def carregar_precos(caminho=CAMINHO_PRECOS):
    """(modelos, gravacao) do precos.json. Ausente ou invalido: sem modelos, e o custo sai "?"."""
    try:
        dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
        modelos = dados["modelos"]
        gravacao = {"5m": float(dados["gravacao"]["5m"]), "1h": float(dados["gravacao"]["1h"])}
        if not isinstance(modelos, dict):
            raise ValueError
        return modelos, gravacao
    except Exception:
        return {}, {"5m": 1.25, "1h": 2.0}


def preco(modelos, modelo, prompt=0):
    """(entrada, saida, leitura) em US$/MTok, ou None fora da tabela. Busca o ID exato, sem o
    contexto `[...]` nem a data `-AAAAMMDD`; a faixa `acima_de` vale quando o prompt passa dela."""
    linha = modelos.get(re.sub(r"-\d{8}$", "", re.sub(r"\[[^\]]*\]$", "", modelo or "")))
    try:
        if linha is None:
            return None
        if "acima_de" in linha and prompt > linha["acima_de"]:
            linha = linha["acima"]
        return float(linha["entrada"]), float(linha["saida"]), float(linha["leitura"])
    except Exception:
        return None


def numero(valor):
    return valor if isinstance(valor, (int, float)) and not isinstance(valor, bool) else None


def faixas():
    # A mesma funcao existe em hooks/aviso-contexto.py: mudar uma sem a outra descasa o aviso.
    try:
        janela = int(os.environ.get("CLAUDE_CODE_AUTO_COMPACT_WINDOW", ""))
    except ValueError:
        janela = 0
    if janela > 0:
        return janela * 60 // 100, janela * 80 // 100
    return 150_000, 300_000


def main():
    try:
        dados = json.load(sys.stdin)
    except Exception:
        dados = {}

    modelo = ((dados.get("model") or {}).get("display_name")) or "?"
    tp = dados.get("transcript_path") or ""
    contexto, custo, chamadas, base, esforco = 0, 0.0, 0, 0, ""
    modelos, gravacao = carregar_precos()
    custo_ok = True  # falso quando alguma chamada e de modelo fora da tabela

    if tp and os.path.exists(tp):
        for line in open(tp, errors="replace", encoding="utf-8"):
            if '"usage"' not in line:
                continue
            try:
                o = json.loads(line)
            except ValueError:
                continue
            m = o.get("message") or {}
            if not o.get("isSidechain"):  # subagente tem esforco proprio, fixo no frontmatter
                esforco = o.get("effort") or esforco
            u = m.get("usage") or {}
            if not u:
                continue
            cr = u.get("cache_read_input_tokens") or 0
            cc = u.get("cache_creation_input_tokens") or 0
            inp = u.get("input_tokens") or 0
            out = u.get("output_tokens") or 0
            if cr + cc + inp:
                contexto = cr + cc + inp  # a ultima chamada e o contexto de agora
                if not base:
                    base = contexto  # a primeira e o preambulo, pago em toda chamada
                chamadas += 1
            tarifa = preco(modelos, m.get("model", ""), cr + cc + inp)
            if tarifa is None:
                custo_ok = False
                continue
            pi, po, pl = tarifa
            det = u.get("cache_creation")  # gravacao por TTL; sem ele, tudo paga o de 5 min
            cc1h = (det.get("ephemeral_1h_input_tokens") or 0) if isinstance(det, dict) else 0
            cc5m = max(cc - cc1h, 0)
            custo += (cr * pl + pi * (cc5m * gravacao["5m"] + cc1h * gravacao["1h"]) + inp * pi + out * po) / 1e6

    # Numero nativo do Claude Code vence o calculo: o que ele manda e o que ele sabe.
    nativo = numero((dados.get("cost") or {}).get("total_cost_usd"))
    if nativo is not None:
        custo, custo_ok = nativo, True
    texto_custo = f"US$ {custo:.2f}" if custo_ok else "US$ ?"

    janela = dados.get("context_window")
    if isinstance(janela, dict) and "current_usage" in janela:
        uso = janela["current_usage"] or {}  # null ou zeros apos /compact: contexto vazio
        contexto = sum(numero(uso.get(k)) or 0 for k in (
            "input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))

    cache = dados.get("prompt_cache")
    cache = cache if isinstance(cache, dict) else {}
    pedidos = numero(cache.get("requests"))
    if pedidos is not None:
        chamadas = int(pedidos)
    segmento_cache = ""
    if cache.get("caching_observed"):
        validade = numero(cache.get("expires_at"))
        if cache.get("warm") and validade is not None and validade > time.time():
            taxa = numero(cache.get("hit_ratio"))
            pct = f" {round(taxa * 100)}%" if taxa is not None else ""
            segmento_cache = f"{C} · cache{pct} até {time.strftime('%H:%M', time.localtime(validade))}{Z}"
        else:
            segmento_cache = f"{A} · cache frio{Z}"

    amarelo, vermelho = faixas()
    cor = V if contexto < amarelo else A if contexto < vermelho else R
    aviso = "" if contexto < vermelho else "  /clear"
    ramo = ""
    try:
        r = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"],
                           capture_output=True, text=True, timeout=1)
        if r.returncode == 0:
            ramo = f"{C}{r.stdout.strip()}{Z} "
    except Exception:
        pass

    nivel = f" {R}max{Z}" if esforco == "max" else f" {C}{esforco}{Z}" if esforco else ""

    print(f"{ramo}{C}{modelo}{Z}{nivel}  {C}base {base // 1000}k →{Z} {cor}ctx {contexto // 1000}k{Z}"
          f"{C} · {chamadas} chamadas · {texto_custo}{Z}{segmento_cache}{R}{aviso}{Z}")


if __name__ == "__main__":
    main()
