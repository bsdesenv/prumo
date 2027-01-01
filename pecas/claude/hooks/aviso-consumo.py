#!/usr/bin/env python3
"""Aviso de consumo: hook SessionStart do Claude Code.

Por que existe: o consumo só vira decisão se alguém olhar a medição, e ninguém roda o
medir-consumo.py sozinho. Aqui cada sessão nova (startup ou clear) mede os últimos 7 dias contra a
linha de base e, quando piorou ou faz uma semana da última análise, manda o modelo lançar o parecer
em segundo plano. Confere também a tabela de preço: quando ela falta, passou da validade ou não tem
um modelo em uso, manda lançar a conferência na página do provedor, porque mantê-la é do agente. Medir custa uns 2 s e cresce com o histórico: por isso o cache do dia, fora do
repositório.

Linha de base de antes da contagem atual (o campo `contagem` falta ou não é o do medidor) não é comparada: o aviso diz, em uma linha, como gravar de novo.

Também confere, em toda sessão, a configuração que desliga o cache de prompt (avisos_de_cache). Esses
avisos vão só no systemMessage, para o humano; nunca no additionalContext, que custa token ao modelo.

Avisa, nunca bloqueia: sem decision, e toda falha sai com 0 e em silêncio.
"""

import datetime as dt
import importlib.util
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # a peca comum nao deixa __pycache__ em .claude/: o remover do kit o deixaria
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # as pecas comuns ficam em .claude/
try:
    from estado_projeto import instalacao_pela_metade  # noqa: E402
except ImportError:  # sem peça comum em .claude/, sai com 0 e calado, como o cabeçalho promete (sem isto, traceback e 1)
    sys.exit(0)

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
# A conferência da tabela de preço que não resolveu (página fora do ar, modelo que ela não traz) só se
# relança depois disto: todo dia seria um subagente por sessão aberta, pelo mesmo resultado.
RELANCE_PRECO_DIAS = 7
# Linha de base de antes da contagem atual: sem comparação com ela, e uma linha por dia para gravar de novo.
REGRAVAR = ("A linha de base de consumo é de antes da contagem que não dobra a sessão retomada, e sem ela não há"
            " comparação. Para gravar de novo: python3 .claude/medir-consumo.py --dias 14 --gravar-baseline")

VARIAVEIS_CACHE_DESLIGADO = (
    "DISABLE_PROMPT_CACHING",
    "DISABLE_PROMPT_CACHING_HAIKU",
    "DISABLE_PROMPT_CACHING_SONNET",
    "DISABLE_PROMPT_CACHING_OPUS",
)
# O que este hook usa do medir-consumo.py. O teste do contrato (aviso-consumo.test.py) confere que o medidor
# expõe cada nome: renomear um lá sem mudar aqui calaria o aviso, pelo except de main().
NOMES_DO_MEDIDOR = (
    "BASELINE", "DIR", "CAMINHO_PRECOS", "META_LOTE", "META_DELEGACAO", "DEPENDE_DE_PRECO",
    "sem_preco_na_comparacao", "precos_vencidos", "medir_claude", "calcular_resumo", "retrabalho",
    "ResumoDoMedidor",
)  # CONTAGEM não entra: o medidor de antes da contagem não o tem, e linha_defasada trata a ausência.
CAMPOS_DO_RESUMO = ("metricas",)  # o dict que a linha de base guarda, None quando a janela está vazia
# As chaves desse dict que o hook lê direto (LIMIARES e a régua do lote, da delegação, do custo cego).
CHAVES_DA_METRICA = (
    "custo_chamada", "media", "saida_media", "preambulo", "pct_erros", "pct_lote", "pct_delegacao",
    "chamadas", "sem_preco",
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
                f"O cache está desligado pela variável {variavel}: cada resposta paga a conversa inteira"
                f" a preço cheio. Para ligar: tire {variavel} do .claude/settings.json ou do ambiente.")
    if efetivo.get("ENABLE_TOOL_SEARCH", "").strip().lower() in ("false", "0"):
        linhas.append(
            "A variável ENABLE_TOOL_SEARCH=false carrega todas as ferramentas MCP no início, e ligar ou"
            " desligar um MCP no meio da conversa faz a resposta seguinte reler tudo a preço cheio. Para"
            " evitar: tire a variável do .claude/settings.json ou do ambiente.")
    modelos = [s.get("model") for s in settings] + [efetivo.get("ANTHROPIC_MODEL")]
    if any(_texto(m).strip().lower() == "opusplan" for m in modelos):
        linhas.append(
            "O modelo está no modo que troca sozinho entre Opus e Sonnet (opusplan), e cada troca faz a"
            " resposta seguinte reler a conversa inteira a preço cheio. Para evitar: /model opus para"
            " desenhar e, depois de um /clear, /model sonnet para executar.")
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


def custo_cego(med, base_claude, agora):
    """O texto de quando o custo não se compara (modelo sem preço numa das pontas), ou None. Só há o
    que perder com linha de base que tem custo: sem ela, a régua do custo nem roda."""
    if med is None or base_claude.get("custo_chamada") is None or agora.get("custo_chamada") is None:
        return None
    r = med.sem_preco_na_comparacao(base_claude, agora)
    if r is None:
        return None
    n, base_sem_preco = r
    motivos = ([f"{n} modelo{'s' if n > 1 else ''} sem preço"] if n else []) + (
        ["linha de base gravada sem preço"] if base_sem_preco else [])
    return "custo não comparável: " + ", ".join(motivos)


def linha_defasada(med, base):
    """Se a linha de base tem o Claude Code e não é da contagem atual (sem o campo, ou outro número). Ela conta
    em dobro o que a sessão retomada copia, e comparar com ela daria uma piora que não existe. É a mesma regra
    que o medidor usa para avisar no próprio relatório. Medidor de antes da contagem (sem CONTAGEM, como o da
    v1.13.0) não tem o que comparar: a linha dele é da mesma contagem antiga, então compara como na 1.13.0."""
    if med is None or not (base.get("runtimes") or {}).get("claude"):
        return False
    return hasattr(med, "CONTAGEM") and base.get("contagem") != med.CONTAGEM


def comparar(base, agora, retrab):
    """Lista de pioras, em texto. Sem linha de base não há o que comparar: o hook só vence pelos 7 dias.
    Custo sem preço numa das pontas não é "sem piora": é o vigia cego, e entra primeiro, no lugar da
    régua do custo, para a análise começar pela tabela de preço. Linha de base antiga não entra na conta."""
    if not base:
        return []
    med = medidor()
    if linha_defasada(med, base):
        base = {}  # a linha antiga não entra na conta; as metas (lote, delegação) não dependem dela
    base_claude = (base.get("runtimes") or {}).get("claude") or {}
    cego = custo_cego(med, base_claude, agora)
    pioras = [cego] if cego else []
    for chave, rotulo, limite in LIMIARES:
        if cego and chave in med.DEPENDE_DE_PRECO:
            continue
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


def tabela_de_preco(med, agora, hoje, caminho=None):
    """Por que a tabela de preço precisa ser conferida de novo na página do provedor, ou None. Ela é do
    agente, nunca do usuário: falta, não tem a data, passou da validade do medidor, ou um modelo usado
    na janela não tem preço."""
    v = med.precos_vencidos(caminho or med.CAMINHO_PRECOS, hoje)
    if v:
        if v["motivo"] == "vencida":
            return f"tabela de preço conferida há {v['idade']} dias"
        return "tabela de preço sem a data da conferência" if v["motivo"] == "sem data" else "tabela de preço ausente"
    n = len(agora.get("sem_preco") or {})
    return f"{n} modelo{'s' if n > 1 else ''} em uso sem preço" if n else None


def sinal_de_consumo():
    """Saída do sinal diário de consumo (dict de hook), ou None quando não há o que dizer hoje. Dois
    sinais: a análise (pela piora ou pelos 7 dias) e a tabela de preço. Quando os dois vencem juntos,
    sai só a análise, que começa pela tabela (skill consumo, seção 0)."""
    med = medidor()
    if med is None:
        return None
    # A conferência da tabela seria um subagente a mais no meio da instalação: o sinal espera a próxima conversa.
    if instalacao_pela_metade(os.getcwd()):
        return None
    hoje = dt.date.today()
    cache = os.path.join(med.DIR, "consumo-sinal.json")
    estado = ler_json(cache)
    if estado.get("dia") == hoje.isoformat():
        return None
    base = ler_json(med.BASELINE)
    defasada = linha_defasada(med, base)
    desde = janela(hoje, base)
    dados = med.medir_claude(desde.isoformat())
    resumo = med.calcular_resumo("CLAUDE CODE", dados, max(1, (hoje - desde).days)) if dados else None
    agora = (resumo.metricas if resumo else None) or {}
    retrab = med.retrabalho(desde.isoformat())
    pioras = comparar(base, agora, retrab)
    analise = data_de(estado.get("analise"))
    motivo = vencida(hoje, analise, pioras, agora.get("chamadas") or 0)
    preco = tabela_de_preco(med, agora, hoje)
    ultima_preco = data_de(estado.get("precos"))
    novo = {"dia": hoje.isoformat(), "analise": analise.isoformat() if analise else None,
            "precos": ultima_preco.isoformat() if ultima_preco else None}
    so_preco = False
    if motivo:
        novo["analise"] = hoje.isoformat()
        if preco:
            novo["precos"] = hoje.isoformat()
    elif preco and (ultima_preco is None or (hoje - ultima_preco).days >= RELANCE_PRECO_DIAS):
        novo["precos"] = hoje.isoformat()
        so_preco = True
    with open(cache, "w", encoding="utf-8") as f:
        json.dump(novo, f)
    saida = None
    if so_preco:
        saida = {
            "systemMessage": f"A tabela de preços está sendo conferida em segundo plano ({preco}). Nada a fazer: o que mudar aparece na conversa.",
            "hookSpecificOutput": {
                "hookEventName": "SessionStart",
                "additionalContext": (
                    f"Tabela de preço a conferir ({preco}). Na primeira resposta, lance em segundo plano o"
                    " subagente pleno com o prompt \"Decidir: o preço de cada modelo em uso, quando a página"
                    " do provedor traz faixas ou um nome diferente do ID. Siga a skill consumo, só a seção 0.\""
                    " Não espere por ele; quando voltar, diga ao usuário em uma linha o que mudou na tabela."),
            },
        }
    elif motivo:
        if motivo == "7 dias":
            aviso = ("Faz uma semana da última análise de consumo, e uma nova começou em segundo plano."
                     " Nada a fazer: o resumo aparece na conversa.")
        else:
            aviso = ("O consumo piorou desde a última análise, e uma nova começou em segundo plano para achar"
                     " a causa. Nada a fazer: o resumo aparece na conversa.")
        saida = {
            "systemMessage": aviso,
            "hookSpecificOutput": {
                "hookEventName": "SessionStart",
                "additionalContext": (
                    f"Análise de consumo vencida ({motivo}). Na primeira resposta, lance em segundo plano o"
                    " subagente pleno com o prompt \"Decidir: quais melhorias de economia valem o risco à"
                    " qualidade. Siga a skill consumo.\" Não espere por ele; quando voltar, resuma ao"
                    " usuário em até três linhas."),
            },
        }
    if defasada:  # o mesmo canal e a mesma frequência dos avisos acima: uma linha por dia, na systemMessage
        saida = saida or {}
        saida["systemMessage"] = "\n".join(filter(None, [saida.get("systemMessage"), REGRAVAR]))
    return saida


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
