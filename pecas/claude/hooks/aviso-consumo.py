#!/usr/bin/env python3
"""Aviso de consumo: hook SessionStart do Claude Code.

Por que existe: o consumo só vira decisão se alguém olhar a medição, e ninguém roda o
medir-consumo.py sozinho. Aqui cada sessão nova (startup ou clear) mede os últimos 7 dias contra a
linha de base e, quando piorou ou faz uma semana da última análise, manda o modelo lançar o parecer
em segundo plano. Medir custa uns 2 s e cresce com o histórico: por isso o cache do dia, fora do
repositório.

Também confere, em toda sessão, a configuração que desliga o cache de prompt (avisos_de_cache). Esses
avisos vão só no systemMessage, para o humano; nunca no additionalContext, que custa token ao modelo.

Avisa, nunca bloqueia: sem decision, e toda falha sai com 0 e em silêncio.
"""

import datetime as dt
import importlib.util
import io
import json
import os
import sys
from contextlib import redirect_stdout
from pathlib import Path

JANELA_DIAS = 7
MINIMO_CHAMADAS = 100
# Valores ainda não calibrados: o segundo parecer do primeiro projeto que os usar confere (plano 021126 do kit, seção 2.4).
LIMIARES = (
    ("custo_chamada", "custo por chamada", 15),
    ("media", "contexto médio", 15),
    ("saida_media", "saída média", 20),
    ("preambulo", "preâmbulo principal", 10),
    ("pct_erros", "erros por chamada", 30),
)
LIMIAR_RETRABALHO = 10  # em pontos percentuais

VARIAVEIS_CACHE_DESLIGADO = (
    "DISABLE_PROMPT_CACHING",
    "DISABLE_PROMPT_CACHING_HAIKU",
    "DISABLE_PROMPT_CACHING_SONNET",
    "DISABLE_PROMPT_CACHING_OPUS",
)
_medidor = None


def medidor():
    """Carrega o medir-consumo.py pelo caminho do hook: vale no kit (pecas/claude/hooks/..) e instalado
    (.claude/hooks/..). Sem ele o hook sai calado. Carrega sob demanda, para o chdir de main() vir
    antes da importação, que fixa RAIZ no cwd."""
    global _medidor
    if _medidor is None:
        caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "medir-consumo.py")
        if not os.path.exists(caminho):
            return None
        spec = importlib.util.spec_from_file_location("medir_consumo", caminho)
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        _medidor = modulo
    return _medidor


def ler_json(caminho):
    try:
        with open(caminho, encoding="utf-8") as f:
            dado = json.load(f)
    except (OSError, ValueError):
        return {}
    return dado if isinstance(dado, dict) else {}


def ler_settings(raiz, home):
    """Settings lidos, nesta ordem: home/.claude/settings.json, raiz/.claude/settings.json e
    raiz/.claude/settings.local.json. Arquivo ausente ou inválido fica de fora, sem erro."""
    caminhos = (
        os.path.join(home, ".claude", "settings.json"),
        os.path.join(raiz, ".claude", "settings.json"),
        os.path.join(raiz, ".claude", "settings.local.json"),
    )
    lidos = []
    for caminho in caminhos:
        dado = ler_json(caminho)
        if dado:
            lidos.append(dado)
    return lidos


def _texto(valor):
    if valor is None:
        return ""
    if isinstance(valor, bool):
        return "true" if valor else "false"
    return str(valor)


def _ligada(valor):
    """Variável de desligar: conta como ligada quando não é vazia, nem 0, nem false."""
    return _texto(valor).strip().lower() not in ("", "0", "false")


def avisos_de_cache(env, settings):
    """Uma linha por item da configuração que desliga ou quebra o cache de prompt. O env efetivo junta
    os blocos env dos settings, na ordem (o posterior vence), e por cima o ambiente do processo."""
    efetivo = {}
    for s in settings:
        bloco = s.get("env")
        if isinstance(bloco, dict):
            efetivo.update({k: _texto(v) for k, v in bloco.items()})
    efetivo.update({k: _texto(v) for k, v in env.items()})

    linhas = []
    for variavel in VARIAVEIS_CACHE_DESLIGADO:
        if variavel in efetivo and _ligada(efetivo[variavel]):
            linhas.append(
                f"Cache de prompt desligado por {variavel}: toda chamada paga o contexto inteiro."
                " Tirar a variável do settings ou do ambiente.")
    if efetivo.get("ENABLE_TOOL_SEARCH", "").strip().lower() in ("false", "0"):
        linhas.append(
            "ENABLE_TOOL_SEARCH=false carrega todas as ferramentas MCP no início, e qualquer mudança de"
            " MCP no meio da sessão regrava o cache inteiro.")
    modelos = [s.get("model") for s in settings] + [efetivo.get("ANTHROPIC_MODEL")]
    if any(_texto(m).strip().lower() == "opusplan" for m in modelos):
        linhas.append(
            "model=opusplan troca de modelo ao entrar e sair do plan mode, e cada troca regrava o cache"
            " inteiro.")
    return linhas


def data_de(texto):
    try:
        return dt.date.fromisoformat(texto)
    except (TypeError, ValueError):
        return None


def janela(hoje, base):
    """Desde quando medir: 7 dias, ou o início da linha de base quando ela é mais nova que isso."""
    inicio = hoje - dt.timedelta(days=JANELA_DIAS)
    data_base = data_de(base.get("data"))
    try:
        inicio_base = data_base - dt.timedelta(days=int(base["periodo_dias"]))
    except (TypeError, KeyError, ValueError, OverflowError):
        return inicio
    return max(inicio, inicio_base)


def comparar(base, agora, retrab):
    """Lista de pioras, em texto. Sem linha de base não há o que comparar: o hook só vence pelos 7 dias."""
    if not base:
        return []
    med = medidor()
    pioras = []
    base_claude = (base.get("runtimes") or {}).get("claude") or {}
    for chave, rotulo, limite in LIMIARES:
        antes, depois = base_claude.get(chave), agora.get(chave)
        if antes is None or depois is None or not antes:
            continue
        variacao = 100 * (depois - antes) / antes
        if variacao >= limite:
            pioras.append(f"{rotulo} +{variacao:.0f}%")
    antes = (base.get("git") or {}).get("pct_retrabalho")
    if retrab and antes is not None:
        variacao = retrab[0] - antes
        if variacao >= LIMIAR_RETRABALHO:
            pioras.append(f"retrabalho +{variacao:.0f} pontos")
    if med is not None:
        lote = agora.get("pct_lote")
        if lote is not None and lote > med.META_LOTE:
            pioras.append(f"lote {lote:.1f}% (meta {med.META_LOTE}%)")
        delegacao = agora.get("pct_delegacao")
        if delegacao is not None and delegacao < med.META_DELEGACAO:
            pioras.append(f"delegação {delegacao:.1f}% (meta {med.META_DELEGACAO}%)")
    return pioras


def vencida(hoje, analise, pioras, chamadas):
    """Motivo para lançar a análise nesta sessão, ou None. Com menos de 100 chamadas não há base para
    julgar. Uma semana sem análise vence de qualquer jeito; uma piora vence a partir de 2 dias, para
    não repetir o parecer a cada /clear."""
    if chamadas < MINIMO_CHAMADAS:
        return None
    if analise is None or (hoje - analise).days >= 7:
        return "7 dias"
    if pioras and (hoje - analise).days >= 2:
        return pioras[0]
    return None


def sinal_de_consumo():
    """Saída do sinal diário de consumo (dict de hook), ou None quando não há o que dizer hoje."""
    med = medidor()
    if med is None:
        return None
    hoje = dt.date.today()
    cache = os.path.join(med.DIR, "consumo-sinal.json")
    estado = ler_json(cache)
    if estado.get("dia") == hoje.isoformat():
        return None
    base = ler_json(med.BASELINE)
    desde = janela(hoje, base)
    with redirect_stdout(io.StringIO()):
        dados = med.medir_claude(desde.isoformat())
        agora = med.resumir("CLAUDE CODE", dados, max(1, (hoje - desde).days), True) if dados else None
        retrab = med.retrabalho(desde.isoformat())
    agora = agora or {}
    pioras = comparar(base, agora, retrab)
    analise = data_de(estado.get("analise"))
    motivo = vencida(hoje, analise, pioras, agora.get("chamadas") or 0)
    novo = {"dia": hoje.isoformat(), "analise": analise.isoformat() if analise else None}
    if motivo:
        novo["analise"] = hoje.isoformat()
    with open(cache, "w", encoding="utf-8") as f:
        json.dump(novo, f)
    if not motivo:
        return None
    return {
        "systemMessage": f"Consumo: análise lançada em segundo plano ({motivo}). O parecer sai na pasta de planos.",
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": (
                f"Análise de consumo vencida ({motivo}). Na primeira resposta, lance em segundo plano o"
                " subagente pleno com o prompt \"Decidir: quais melhorias de economia valem o risco à"
                " qualidade. Siga a skill consumo.\" Não espere por ele; quando voltar, resuma ao"
                " usuário em até três linhas."),
        },
    }


def main():
    os.chdir(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    try:
        avisos = avisos_de_cache(os.environ, ler_settings(os.getcwd(), Path.home()))
    except Exception:
        avisos = []
    try:
        saida = sinal_de_consumo()
    except Exception:
        saida = None
    if saida is None:
        if avisos:
            print(json.dumps({"systemMessage": "\n".join(avisos)}))
        return
    if avisos:
        saida["systemMessage"] = "\n".join([saida["systemMessage"], *avisos])
    print(json.dumps(saida))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
