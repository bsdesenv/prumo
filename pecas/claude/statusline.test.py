#!/usr/bin/env python3
"""Harness do statusline.py: alimenta o rodape como o Claude Code alimenta e confere as faixas.

Uso:  python3 .claude/statusline.test.py   (de qualquer diretório)

Confere a cor, o numero do contexto e o /clear por faixa: sem a variavel de ambiente, com ela
inteira e positiva, e com ela invalida, que cai no padrao. O numero entra na conta para o verde
nao passar de graca quando o transcript nao e lido. Nunca: codigo diferente de zero.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

# Tabela de TESTE: os preços que o medidor usava quando o kit trazia o precos.json. O produto não
# traz preço fixo: esta tabela existe só para as contas do harness continuarem as mesmas. O caminho
# chega ao medidor pela variável PRUMO_PRECOS.
PRECOS_TESTE = json.loads('{"fonte": "https://platform.claude.com/docs/en/about-claude/pricing", "conferido_em": "2026-11-26", "unidade": "US$ por milhão de tokens", "gravacao": {"5m": 1.25, "1h": 2.0}, "modelos": {"claude-opus-5-5": {"entrada": 4, "saida": 20, "leitura": 0.2}, "claude-opus-5": {"entrada": 5, "saida": 25, "leitura": 0.5}, "claude-sonnet-5-5": {"entrada": 2, "saida": 10, "leitura": 0.1}, "claude-sonnet-5": {"entrada": 2, "saida": 10, "leitura": 0.2}, "claude-haiku-5-5": {"entrada": 0.1, "saida": 0.5, "leitura": 0.01, "acima_de": 100000, "acima": {"entrada": 0.5, "saida": 2.5, "leitura": 0.05}}, "claude-haiku-4-5": {"entrada": 1, "saida": 5, "leitura": 0.1}}}')
_precos_teste = tempfile.NamedTemporaryFile("w", suffix="-precos.json", delete=False, encoding="utf-8")
json.dump(PRECOS_TESTE, _precos_teste)
_precos_teste.close()
os.environ["PRUMO_PRECOS"] = _precos_teste.name
import time

STATUSLINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "statusline.py")
VARIAVEL = "CLAUDE_CODE_AUTO_COMPACT_WINDOW"
VERDE, AMARELO, VERMELHO = "\033[32m", "\033[33m", "\033[31m"
casos = []


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


def transcript(tmp, tokens):
    p = os.path.join(tmp, f"t{tokens}.jsonl")
    with open(p, "w") as f:
        f.write(json.dumps({"message": {"usage": {"input_tokens": 5, "cache_read_input_tokens": tokens - 5}}}) + "\n")
    return p


def rodape(caminho, janela=None, extra=None, script=STATUSLINE, tabela=True):
    env = dict(os.environ)
    env.pop(VARIAVEL, None)
    if not tabela:  # o caso de tabela ausente: sem a variável, o script procura o precos.json ao lado dele
        env.pop("PRUMO_PRECOS", None)
    if janela is not None:
        env[VARIAVEL] = janela
    env["PYTHONIOENCODING"] = "utf-8"
    entrada = json.dumps({"model": {"display_name": "x"}, "transcript_path": caminho, **(extra or {})})
    p = subprocess.run([sys.executable, script], input=entrada, capture_output=True,
                       text=True, encoding="utf-8", env=env)
    return p.returncode, p.stdout


def lido(saida):
    # a cor ANSI vem logo antes de "ctx"; o /clear aparece no fim da linha
    m = re.search(r"(\033\[\d+m)ctx (\d+)k", saida)
    if not m:
        return None
    return m.group(1), int(m.group(2)), "/clear" in saida


with tempfile.TemporaryDirectory() as tmp:
    def caso(tokens, janela, esperado):
        r = rodape(transcript(tmp, tokens), janela)
        rotulo = "sem variavel" if janela is None else f"{VARIAVEL}={janela!r}"
        conferir(f"{tokens // 1000}k, {rotulo}", r[0] == 0 and lido(r[1]) == esperado)

    caso(149_000, None, (VERDE, 149, False))
    caso(150_000, None, (AMARELO, 150, False))
    caso(300_000, None, (VERMELHO, 300, True))

    caso(119_000, "200000", (VERDE, 119, False))
    caso(120_000, "200000", (AMARELO, 120, False))
    caso(160_000, "200000", (VERMELHO, 160, True))

    for invalida in ("abc", "0", ""):
        caso(150_000, invalida, (AMARELO, 150, False))

    # Esforco: o da ultima resposta da principal; o max em vermelho, os outros apagados
    def esforcos(nome, linhas):
        p = os.path.join(tmp, nome)
        with open(p, "w") as f:
            for effort, lateral in linhas:
                o = {"type": "assistant", "message": {"usage": {"input_tokens": 5, "cache_read_input_tokens": 1000}}}
                if effort:
                    o["effort"] = effort
                if lateral:
                    o["isSidechain"] = True
                f.write(json.dumps(o) + "\n")
        codigo, saida = rodape(p)
        return codigo == 0 and lido(saida) is not None, saida

    ok, s = esforcos("e1.jsonl", [("xhigh", False), ("max", False)])
    conferir("max na ultima resposta sai em vermelho", ok and f"{VERMELHO}max" in s)
    ok, s = esforcos("e2.jsonl", [("max", False), ("high", False)])
    conferir("voltou a high: mostra high e some o max", ok and "high" in s and "max" not in s)
    ok, s = esforcos("e3.jsonl", [("xhigh", False), ("medium", True)])
    conferir("linha de subagente nao troca o esforco da principal", ok and "xhigh" in s and "medium" not in s)
    ok, s = esforcos("e4.jsonl", [(None, False)])
    conferir("transcript sem effort: rodape sem esforco, contexto lido", ok and not any(
        e in s for e in ("max", "xhigh", "high", "medium", "low")))

    # Custo, contexto e cache: campo nativo vence; sem ele, tabela; modelo fora dela, "?"
    def com_modelo(nome, modelo, usage):
        p = os.path.join(tmp, nome)
        with open(p, "w") as f:
            f.write(json.dumps({"message": {"model": modelo, "usage": usage}}) + "\n")
        return p

    uso = {"input_tokens": 1_000_000, "output_tokens": 1_000_000}  # sonnet-5: 2 + 10 = US$ 12
    conhecido = com_modelo("c1.jsonl", "claude-sonnet-5-20260101", uso)
    desconhecido = com_modelo("c2.jsonl", "claude-inventado-9", uso)

    codigo, s = rodape(conhecido, extra={"cost": {"total_cost_usd": 3.456}})
    conferir("custo nativo e o exibido", codigo == 0 and "US$ 3.46" in s and "US$ 12" not in s)
    codigo, s = rodape(desconhecido, extra={"cost": {"total_cost_usd": 0}})
    conferir("custo nativo zero vale, mesmo com modelo desconhecido", codigo == 0 and "US$ 0.00" in s)
    codigo, s = rodape(conhecido)
    conferir("sem campo nativo, modelo conhecido: pela tabela", codigo == 0 and "US$ 12.00" in s)
    codigo, s = rodape(desconhecido)
    conferir("modelo fora da tabela: US$ ?, sem preco de vizinho", codigo == 0 and "US$ ?" in s)
    codigo, s = rodape(conhecido, extra={"cost": {"total_cost_usd": "x"}})
    conferir("custo nativo invalido cai na tabela", codigo == 0 and "US$ 12.00" in s)

    sem_tabela = os.path.join(tmp, "sem-tabela")
    os.mkdir(sem_tabela)
    shutil.copy(STATUSLINE, sem_tabela)
    shutil.copy(os.path.join(os.path.dirname(STATUSLINE), "tabela_precos.py"), sem_tabela)  # a peca comum vai junto: o ambiente muda, nao o que se prova
    copia = os.path.join(sem_tabela, "statusline.py")
    codigo, s = rodape(conhecido, script=copia, tabela=False)
    conferir("precos.json ausente: linha sai, custo ?", codigo == 0 and "US$ ?" in s and lido(s) is not None)
    codigo, s = rodape(conhecido, script=copia, tabela=False, extra={"cost": {"total_cost_usd": 1.5}})
    conferir("precos.json ausente com custo nativo: usa o nativo", codigo == 0 and "US$ 1.50" in s)
    with open(os.path.join(sem_tabela, "precos.json"), "w") as f:
        f.write("{nao e json")
    codigo, s = rodape(conhecido, script=copia, tabela=False)
    conferir("precos.json invalido: linha sai, custo ?", codigo == 0 and "US$ ?" in s)

    # o ID com data e o sufixo de contexto acham a linha; o prefixo nao
    codigo, s = rodape(com_modelo("c3.jsonl", "claude-sonnet-5[1m]", uso))
    conferir("sufixo [1m] e ignorado na busca", codigo == 0 and "US$ 12.00" in s)
    codigo, s = rodape(com_modelo("c4.jsonl", "claude-sonnet-5-5-extra", uso))
    conferir("prefixo nao acha linha", codigo == 0 and "US$ ?" in s)
    codigo, s = rodape(com_modelo("c5.jsonl", "claude-haiku-5-5", {"input_tokens": 200_000, "output_tokens": 1_000_000}))
    conferir("faixa acima_de do haiku 5.5: 0,50 x 0,2 + 2,50 = US$ 2.60", codigo == 0 and "US$ 2.60" in s)
    codigo, s = rodape(com_modelo("c6.jsonl", "claude-sonnet-5", {
        "cache_creation_input_tokens": 1_000_000, "cache_creation": {"ephemeral_1h_input_tokens": 1_000_000}}))
    conferir("gravacao de 1 h paga 2x a entrada", codigo == 0 and "US$ 4.00" in s)

    # Contexto e chamadas nativos
    nativo = {"context_window": {"current_usage": {
        "input_tokens": 5_000, "cache_creation_input_tokens": 4_000, "cache_read_input_tokens": 141_000}}}
    codigo, s = rodape(transcript(tmp, 1_000), extra=nativo)
    conferir("contexto nativo: soma entrada, gravacao e leitura", codigo == 0 and lido(s) == (AMARELO, 150, False))
    codigo, s = rodape(transcript(tmp, 200_000), extra={"context_window": {"current_usage": None}})
    conferir("current_usage nulo (pos /compact): contexto vazio", codigo == 0 and lido(s) == (VERDE, 0, False))
    codigo, s = rodape(transcript(tmp, 1_000), extra={"prompt_cache": {"requests": 14}})
    conferir("chamadas vem do prompt_cache.requests", codigo == 0 and "14 chamadas" in s)

    # Vencimento do cache: hora, so quando ha cache; vencido ou frio, "cache frio"
    t = transcript(tmp, 1_000)
    venc = time.time() + 3600
    hora = time.strftime("%H:%M", time.localtime(venc))
    quente = {"caching_observed": True, "warm": True, "expires_at": venc, "hit_ratio": 0.914}
    codigo, s = rodape(t, extra={"prompt_cache": quente})
    conferir("cache quente: taxa e hora do vencimento", codigo == 0 and f"cache 91% até {hora}" in s)
    codigo, s = rodape(t, extra={"prompt_cache": {**quente, "hit_ratio": None}})
    conferir("cache quente sem taxa: so a hora", codigo == 0 and f"cache até {hora}" in s)
    codigo, s = rodape(t, extra={"prompt_cache": {**quente, "warm": False, "expires_at": None}})
    conferir("cache frio: avisa", codigo == 0 and "cache frio" in s and "até" not in s)
    codigo, s = rodape(t, extra={"prompt_cache": {**quente, "expires_at": time.time() - 60}})
    conferir("quente mas vencido (linha velha): frio", codigo == 0 and "cache frio" in s)
    codigo, s = rodape(t, extra={"prompt_cache": {"caching_observed": False, "warm": False, "expires_at": None}})
    conferir("cache nunca observado: linha sem cache", codigo == 0 and "cache" not in s)
    codigo, s = rodape(t)
    conferir("sem prompt_cache (versao antiga): linha sem cache", codigo == 0 and "cache" not in s and lido(s) is not None)
    codigo, s = rodape(t, extra={"prompt_cache": {"caching_observed": True, "warm": True, "expires_at": "x"}})
    conferir("prompt_cache malformado nao quebra", codigo == 0 and lido(s) is not None)

falhas = [nome for nome, ok in casos if not ok]
for nome in falhas:
    print(f"  falhou: {nome}")
print(f"statusline: {len(casos) - len(falhas)} passaram, {len(falhas)} falharam")
sys.exit(1 if falhas else 0)
