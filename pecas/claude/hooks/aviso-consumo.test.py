#!/usr/bin/env python3
"""Harness do aviso-consumo.py: confere a comparação com a linha de base, a regra de vencimento e a
saída do hook, sem ler ~/.claude real.

Uso:  python3 .claude/hooks/aviso-consumo.test.py   (de qualquer diretório)

Dois sentidos: cala sem piora e com a análise recente; avisa quando a piora ou a semana vencem.
Nunca: código diferente de zero, decision ou permissionDecision, nem dado de sessão na saída.
Avisos de cache: só no systemMessage, nunca no additionalContext.
"""

import datetime as dt
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aviso-consumo.py")
casos = []


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


def tabela_de_teste(conferido_em, pasta=None):
    """Uma tabela de preço com um modelo, conferida na data dada; o caminho vai por PRUMO_PRECOS."""
    f = tempfile.NamedTemporaryFile("w", suffix="-precos.json", delete=False, encoding="utf-8", dir=pasta)
    json.dump({"fonte": "teste", "conferido_em": conferido_em, "gravacao": {"5m": 1.25, "1h": 2.0},
               "modelos": {"claude-sonnet-5-5": {"entrada": 2, "saida": 10, "leitura": 0.1}}}, f)
    f.close()
    return f.name


# Toda execução do hook neste harness vê uma tabela em dia, salvo onde o caso troca: a tabela que
# falta ou venceu é um sinal próprio, e cada caso dela diz qual.
os.environ["PRUMO_PRECOS"] = tabela_de_teste(dt.date.today().isoformat())

spec = importlib.util.spec_from_file_location("aviso_consumo", HOOK)
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)

HOJE = dt.date(2026, 11, 2)
BASE = {
    "data": "2026-10-26",
    "periodo_dias": 7,
    "runtimes": {"claude": {"custo_chamada": 1000, "media": 100000, "saida_media": 500,
                            "preambulo": 20000, "pct_erros": 2.0}},
    "git": {"pct_retrabalho": 10.0},
}
AGORA_IGUAL = {"custo_chamada": 1000, "media": 105000, "saida_media": 510, "preambulo": 20000,
               "pct_erros": 2.2, "pct_lote": 50.0, "pct_delegacao": 60.0}
PIORA_CUSTO = "custo por chamada +22%"


def rodar(home, proj):
    env = dict(os.environ, HOME=home, CLAUDE_PROJECT_DIR=proj)
    p = subprocess.run([sys.executable, HOOK], input="{}", capture_output=True, text=True, env=env, cwd=proj)
    return p.returncode, p.stdout


conferir("comparar sem piora", hook.comparar(BASE, AGORA_IGUAL, (15.0, 4, 20)) == [])
conferir("comparar com piora de custo", hook.comparar(BASE, dict(AGORA_IGUAL, custo_chamada=1220),
                                                      (10.0, 1, 10)) == [PIORA_CUSTO])
conferir("comparar com piora de qualidade (erros e retrabalho)",
         hook.comparar(BASE, dict(AGORA_IGUAL, pct_erros=2.7), (25.0, 3, 12))
         == ["erros por chamada +35%", "retrabalho +15 pontos"])
base_antiga = {"data": "2026-09-01", "periodo_dias": 30, "runtimes": {"claude": {"custo_chamada": 900}}}
conferir("base antiga sem as chaves novas não dá erro e não pune",
         hook.comparar(base_antiga, AGORA_IGUAL, (15.0, 4, 20)) == []
         and hook.comparar({"data": "2026-09-01"}, AGORA_IGUAL, None) == []
         and hook.comparar(BASE, {}, None) == [])
conferir("base zero num relativo é pulada",
         hook.comparar({"runtimes": {"claude": {"custo_chamada": 0}}}, {"custo_chamada": 500}, None) == [])
conferir("lote acima da meta pela medição absoluta",
         hook.comparar(BASE, dict(AGORA_IGUAL, pct_lote=63.0), None)
         == [f"lote 63.0% (meta {hook.medidor().META_LOTE}%)"])
conferir("sem linha de base nenhuma piora", hook.comparar({}, dict(AGORA_IGUAL, pct_lote=99.0), (99.0, 1, 1)) == [])
# Sem preço, o custo por chamada cai a zero: a régua de 15% não via piora, e o vigia calava cego.
SEM_PRECO = dict(AGORA_IGUAL, custo_chamada=0.0, custo=0.0, chamadas=150, sem_preco={"claude-x": 150})
conferir("custo sem preço não sai como sem piora: o vigia diz que ficou cego",
         hook.comparar(BASE, SEM_PRECO, (15.0, 4, 20)) == ["custo não comparável: 1 modelo sem preço"])
conferir("custo cego vem antes das outras pioras, e a régua do custo não roda",
         hook.comparar(BASE, dict(SEM_PRECO, pct_erros=2.7), None)
         == ["custo não comparável: 1 modelo sem preço", "erros por chamada +35%"])
base_sem_preco = {"runtimes": {"claude": dict(BASE["runtimes"]["claude"], custo_chamada=0.0, custo=0.0, chamadas=150)}}
conferir("base gravada sem preço contra agora com preço: não comparável, e nunca piora de custo",
         hook.comparar(base_sem_preco, dict(AGORA_IGUAL, custo=150.0, chamadas=150, sem_preco={}), None)
         == ["custo não comparável: linha de base gravada sem preço"])
conferir("sem custo na linha de base, não há comparação de custo a perder",
         hook.comparar({"runtimes": {"claude": {"media": 100000}}}, SEM_PRECO, None) == [])

conferir("vencida com menos de 100 chamadas é None", hook.vencida(HOJE, None, [], 99) is None
         and hook.vencida(HOJE, HOJE - dt.timedelta(days=2), [PIORA_CUSTO], 99) is None)
conferir("vencida sem análise anterior é 7 dias", hook.vencida(HOJE, None, [], 150) == "7 dias")
conferir("vencida com a última análise há 7 dias é 7 dias",
         hook.vencida(HOJE, HOJE - dt.timedelta(days=7), [], 150) == "7 dias")
conferir("vencida com piora e análise há 1 dia é None",
         hook.vencida(HOJE, HOJE - dt.timedelta(days=1), [PIORA_CUSTO], 150) is None)
conferir("vencida com piora e análise há 2 dias é a piora",
         hook.vencida(HOJE, HOJE - dt.timedelta(days=2), [PIORA_CUSTO], 150) == PIORA_CUSTO)

with tempfile.TemporaryDirectory() as tmp:
    home = os.path.join(tmp, "home")
    proj = os.path.join(tmp, "proj")
    os.makedirs(home)
    os.makedirs(proj)
    conferir("projeto sem sessão sai com zero e calado", rodar(home, proj) == (0, ""))

    pasta = os.path.join(home, ".claude", "projects", os.path.realpath(proj).replace("/", "-"))
    os.makedirs(pasta)
    cache = os.path.join(pasta, "consumo-sinal.json")
    conteudo = json.dumps({"dia": dt.date.today().isoformat(), "analise": "2026-10-30"})
    with open(cache, "w") as f:
        f.write(conteudo)
    saida = rodar(home, proj)
    with open(cache) as f:
        intacto = f.read() == conteudo
    conferir("cache do dia sai calado e não regrava", saida == (0, "") and intacto)

with tempfile.TemporaryDirectory() as tmp:
    # De ponta a ponta, com o medidor de verdade: base gravada com preço, janela sem tabela (o
    # precos.json que ninguém escreveu) e a última análise há 3 dias. Antes, o custo caía a zero e calava.
    home = os.path.join(tmp, "home")
    proj = os.path.realpath(os.path.join(tmp, "proj"))
    pasta = os.path.join(home, ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", proj))
    os.makedirs(pasta)
    os.makedirs(os.path.join(proj, ".claude"))
    hoje = dt.date.today()
    ontem = (hoje - dt.timedelta(days=1)).isoformat()
    u = {"cache_read_input_tokens": 1000, "cache_creation_input_tokens": 0, "input_tokens": 10, "output_tokens": 10}
    with open(os.path.join(pasta, "a" * 8 + "-0000-0000-0000-000000000000.jsonl"), "w") as f:
        f.write("".join(json.dumps({"type": "assistant", "timestamp": ontem + "T12:00:00Z",
                                    "message": {"id": f"m{i}", "model": "claude-sonnet-5-5", "usage": u,
                                                "content": [{"type": "text", "text": "ok"}]}}) + "\n"
                        for i in range(120)))
    with open(os.path.join(proj, ".claude", "consumo-baseline.json"), "w") as f:
        json.dump({"data": (hoje - dt.timedelta(days=10)).isoformat(), "periodo_dias": 7, "runtimes": {"claude": {
            "custo_chamada": 0.0021, "custo": 0.252, "chamadas": 120, "media": 1010, "pct_erros": 0.0}}}, f)
    with open(os.path.join(pasta, "consumo-sinal.json"), "w") as f:
        json.dump({"dia": ontem, "analise": (hoje - dt.timedelta(days=3)).isoformat()}, f)
    env = dict(os.environ, HOME=home, CLAUDE_PROJECT_DIR=proj)
    # A tabela que falta é um caminho que não existe: sem a variável o hook cairia no precos.json do kit
    env["PRUMO_PRECOS"] = os.path.join(tmp, "sem-tabela", "precos.json")
    p = subprocess.run([sys.executable, HOOK], input="{}", capture_output=True, text=True, env=env, cwd=proj)
    dados = json.loads(p.stdout) if p.stdout.strip() else {}
    conferir("sem tabela de preço, o vigia lança a análise pelo custo cego, e não cala",
             p.returncode == 0 and "(custo não comparável: 1 modelo sem preço)" in dados.get("systemMessage", ""))
    with open(os.path.join(pasta, "consumo-sinal.json")) as f:
        estado = json.load(f)
    conferir("análise e tabela a conferir juntas: um lançamento só, a análise, que começa pela tabela",
             estado.get("precos") == hoje.isoformat()
             and "Siga a skill consumo.\"" in dados.get("hookSpecificOutput", {}).get("additionalContext", ""))

with tempfile.TemporaryDirectory() as tmp:
    # A tabela é do agente: sem sessão nenhuma e sem análise a fazer, a tabela que falta ou venceu ainda
    # lança a conferência na página do provedor; a que não se resolveu só volta depois de 7 dias.
    home = os.path.join(tmp, "home")
    proj = os.path.realpath(os.path.join(tmp, "proj"))
    pasta = os.path.join(home, ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", proj))
    os.makedirs(pasta)
    os.makedirs(proj)
    hoje = dt.date.today()
    cache = os.path.join(pasta, "consumo-sinal.json")

    def sinal(tabela, precos=None):
        with open(cache, "w") as f:
            json.dump({"dia": "2000-01-01", "analise": hoje.isoformat(), "precos": precos}, f)
        env = dict(os.environ, HOME=home, CLAUDE_PROJECT_DIR=proj, PRUMO_PRECOS=tabela)
        p = subprocess.run([sys.executable, HOOK], input="{}", capture_output=True, text=True, env=env, cwd=proj)
        with open(cache) as f:
            estado = json.load(f)
        return p.returncode, (json.loads(p.stdout) if p.stdout.strip() else {}), estado

    velha = tabela_de_teste((hoje - dt.timedelta(days=31)).isoformat(), tmp)
    codigo, dados, estado = sinal(velha)
    contexto = dados.get("hookSpecificOutput", {}).get("additionalContext", "")
    conferir("tabela vencida, sem análise a fazer: lança a conferência do preço, sem esperar 100 chamadas",
             codigo == 0 and "tabela de preço conferida há 31 dias" in dados.get("systemMessage", "")
             and "Decidir: o preço de cada modelo" in contexto and "seção 0" in contexto
             and estado.get("precos") == hoje.isoformat())
    conferir("tabela vencida, lançada há 3 dias sem resolver: não relança",
             sinal(velha, (hoje - dt.timedelta(days=3)).isoformat())[1] == {})
    conferir("tabela vencida, lançada há 7 dias sem resolver: relança",
             "Preços:" in sinal(velha, (hoje - dt.timedelta(days=7)).isoformat())[1].get("systemMessage", ""))
    conferir("tabela que falta: lança",
             "tabela de preço ausente" in sinal(os.path.join(tmp, "nao-existe.json"))[1].get("systemMessage", ""))
    conferir("tabela em dia: calado", sinal(tabela_de_teste(hoje.isoformat(), tmp))[1] == {})

med_teste = hook.medidor()
fresca = os.environ["PRUMO_PRECOS"]
conferir("tabela em dia e todo modelo em uso com preço: nada a conferir",
         hook.tabela_de_preco(med_teste, {"sem_preco": {}}, dt.date.today(), fresca) is None)
conferir("modelo em uso sem preço, com a tabela em dia: conferir de novo",
         hook.tabela_de_preco(med_teste, {"sem_preco": {"claude-x": 3, "claude-y": 1}}, dt.date.today(), fresca)
         == "2 modelos em uso sem preço")

CACHE_DESLIGADO = ("Cache de prompt desligado por {}: toda chamada paga o contexto inteiro."
                   " Tirar a variável do settings ou do ambiente.")
MCP = ("ENABLE_TOOL_SEARCH=false carrega todas as ferramentas MCP no início, e qualquer mudança de MCP"
       " no meio da sessão regrava o cache inteiro.")
OPUSPLAN = "model=opusplan troca de modelo ao entrar e sair do plan mode, e cada troca regrava o cache inteiro."
SINAL_FALSO = """
import importlib.util, sys
spec = importlib.util.spec_from_file_location("aviso_consumo", sys.argv[1])
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)
hook.sinal_de_consumo = lambda: {"systemMessage": "Consumo: teste",
    "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "CONTEXTO"}}
hook.main()
"""


def linhas_cache(env=None, settings=None):
    return hook.avisos_de_cache(env or {}, settings or [])


def rodar_falso(home, proj):
    env = dict(os.environ, HOME=home, CLAUDE_PROJECT_DIR=proj)
    p = subprocess.run([sys.executable, "-c", SINAL_FALSO, HOOK], input="{}", capture_output=True,
                       text=True, env=env, cwd=proj)
    return p.returncode, (json.loads(p.stdout) if p.stdout.strip() else None)


for variavel in hook.VARIAVEIS_CACHE_DESLIGADO:
    conferir(f"{variavel}=1 gera uma linha", linhas_cache({variavel: "1"}) == [CACHE_DESLIGADO.format(variavel)])
    conferir(f"{variavel} com 0, false ou vazio não gera",
             all(linhas_cache({variavel: v}) == [] for v in ("0", "false", "FALSE", "")))
conferir("DISABLE_PROMPT_CACHING vindo do settings gera",
         linhas_cache(settings=[{"env": {"DISABLE_PROMPT_CACHING": "1"}}])
         == [CACHE_DESLIGADO.format("DISABLE_PROMPT_CACHING")])
conferir("env do processo vence o settings",
         linhas_cache({"DISABLE_PROMPT_CACHING": "0"}, [{"env": {"DISABLE_PROMPT_CACHING": "1"}}]) == [])
conferir("settings posterior vence o anterior",
         linhas_cache(settings=[{"env": {"DISABLE_PROMPT_CACHING": "1"}},
                                {"env": {"DISABLE_PROMPT_CACHING": "0"}}]) == [])
conferir("ENABLE_TOOL_SEARCH=false gera", linhas_cache({"ENABLE_TOOL_SEARCH": "false"}) == [MCP])
conferir("ENABLE_TOOL_SEARCH=0 no settings gera", linhas_cache(settings=[{"env": {"ENABLE_TOOL_SEARCH": "0"}}]) == [MCP])
conferir("ENABLE_TOOL_SEARCH=true não gera", linhas_cache({"ENABLE_TOOL_SEARCH": "true"}) == [])
conferir("model opusplan vindo do settings gera", linhas_cache(settings=[{"model": "opusplan"}]) == [OPUSPLAN])
conferir("ANTHROPIC_MODEL=opusplan gera", linhas_cache({"ANTHROPIC_MODEL": "opusplan"}) == [OPUSPLAN])
conferir("model sonnet não gera", linhas_cache(settings=[{"model": "sonnet"}]) == [])
conferir("várias linhas saem na ordem: variáveis, MCP, model",
         linhas_cache({"DISABLE_PROMPT_CACHING": "1", "ENABLE_TOOL_SEARCH": "false"}, [{"model": "opusplan"}])
         == [CACHE_DESLIGADO.format("DISABLE_PROMPT_CACHING"), MCP, OPUSPLAN])
conferir("env e settings limpos geram lista vazia",
         linhas_cache({"FOO": "1"}, [{}, {"model": "sonnet", "env": {"FOO": "1"}}]) == [])

with tempfile.TemporaryDirectory() as tmp_cfg:
    home_cfg = os.path.join(tmp_cfg, "home")
    raiz_cfg = os.path.join(tmp_cfg, "raiz")
    os.makedirs(os.path.join(home_cfg, ".claude"))
    os.makedirs(os.path.join(raiz_cfg, ".claude"))
    with open(os.path.join(home_cfg, ".claude", "settings.json"), "w") as f:
        json.dump({"model": "opusplan"}, f)
    with open(os.path.join(raiz_cfg, ".claude", "settings.json"), "w") as f:
        json.dump({"env": {"X": "1"}}, f)
    with open(os.path.join(raiz_cfg, ".claude", "settings.local.json"), "w") as f:
        f.write("{invalido")
    conferir("ler_settings com settings.local inválido não quebra e lê os outros dois, na ordem",
             hook.ler_settings(raiz_cfg, home_cfg) == [{"model": "opusplan"}, {"env": {"X": "1"}}])

with tempfile.TemporaryDirectory() as tmp2:
    home_a = os.path.join(tmp2, "home_a")
    home_b = os.path.join(tmp2, "home_b")
    home_c = os.path.join(tmp2, "home_c")
    proj2 = os.path.join(tmp2, "proj")
    for h in (home_a, home_b, home_c, proj2):
        os.makedirs(h)
    for h, dado in ((home_a, {"env": {"DISABLE_PROMPT_CACHING_HAIKU": "1"}}),
                    (home_b, {"env": {"DISABLE_PROMPT_CACHING_OPUS": "1", "ENABLE_TOOL_SEARCH": "false"},
                              "model": "opusplan"})):
        os.makedirs(os.path.join(h, ".claude"))
        with open(os.path.join(h, ".claude", "settings.json"), "w") as f:
            json.dump(dado, f)

    codigo, saida_a = rodar(home_a, proj2)
    dados = json.loads(saida_a) if saida_a.strip() else {}
    conferir("sem sinal de consumo, só systemMessage com a linha, sem hookSpecificOutput",
             codigo == 0 and dados == {"systemMessage": CACHE_DESLIGADO.format("DISABLE_PROMPT_CACHING_HAIKU")})

    linhas_b = [CACHE_DESLIGADO.format("DISABLE_PROMPT_CACHING_OPUS"), MCP, OPUSPLAN]
    codigo, dados = rodar_falso(home_b, proj2)
    contexto = (dados or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    conferir("com sinal de consumo, linhas vão no systemMessage juntas com \\n e additionalContext fica",
             codigo == 0 and dados["systemMessage"] == "Consumo: teste\n" + "\n".join(linhas_b)
             and contexto == "CONTEXTO")
    conferir("nenhuma linha de cache vai para additionalContext",
             all(linha not in contexto for linha in linhas_b))

    codigo, dados = rodar_falso(home_c, proj2)
    conferir("configuração limpa com sinal de consumo: saída igual à do sinal",
             codigo == 0 and dados == {"systemMessage": "Consumo: teste",
                                       "hookSpecificOutput": {"hookEventName": "SessionStart",
                                                              "additionalContext": "CONTEXTO"}})

falhas = [nome for nome, ok in casos if not ok]
for nome in falhas:
    print(f"  falhou: {nome}")
print(f"aviso-consumo: {len(casos) - len(falhas)} passaram, {len(falhas)} falharam")
sys.exit(1 if falhas else 0)
