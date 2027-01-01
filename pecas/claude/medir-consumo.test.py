#!/usr/bin/env python3
"""Harness do medir-consumo.py: roda o medidor contra um HOME de fixture e confere a conta.

Uso:  python3 .claude/medir-consumo.test.py   (de qualquer diretório)

Existe porque o medidor errou calado por semanas: contava cada resposta uma vez por linha do
transcript, dobrando contexto e custo, não via os subagentes e somava no opencode sessões de outros
projetos. Medidor errado dá número plausível, e nenhum portão pegava, porque nada o conferia contra
caso conhecido.
"""

import contextlib
import datetime as dt
import io
import json
import re
import os
import sqlite3
import subprocess
import sys
import tempfile

# Tabela de TESTE: os preços que o medidor usava quando o kit trazia o precos.json. O produto não
# traz preço fixo: esta tabela existe só para as contas do harness continuarem as mesmas. O caminho
# chega ao medidor pela variável PRUMO_PRECOS.
PRECOS_TESTE = json.loads('{"fonte": "https://platform.claude.com/docs/en/about-claude/pricing", "conferido_em": "2026-11-26", "unidade": "US$ por milhão de tokens", "gravacao": {"5m": 1.25, "1h": 2.0}, "modelos": {"claude-opus-5-5": {"entrada": 4, "saida": 20, "leitura": 0.2}, "claude-opus-5": {"entrada": 5, "saida": 25, "leitura": 0.5}, "claude-sonnet-5-5": {"entrada": 2, "saida": 10, "leitura": 0.1}, "claude-sonnet-5": {"entrada": 2, "saida": 10, "leitura": 0.2}, "claude-haiku-5-5": {"entrada": 0.1, "saida": 0.5, "leitura": 0.01, "acima_de": 100000, "acima": {"entrada": 0.5, "saida": 2.5, "leitura": 0.05}}, "claude-haiku-4-5": {"entrada": 1, "saida": 5, "leitura": 0.1}}}')
# Conferida hoje: a tabela do harness nunca envelhece, e a linha PRECOS só sai onde o caso a pede.
PRECOS_TESTE["conferido_em"] = dt.date.today().isoformat()
_precos_teste = tempfile.NamedTemporaryFile("w", suffix="-precos.json", delete=False, encoding="utf-8")
json.dump(PRECOS_TESTE, _precos_teste)
_precos_teste.close()
os.environ["PRUMO_PRECOS"] = _precos_teste.name

MEDIDOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "medir-consumo.py")


def uso(cr, cc, inp, out, cc1h=None):
    u = {"cache_read_input_tokens": cr, "cache_creation_input_tokens": cc, "input_tokens": inp, "output_tokens": out}
    if cc1h is not None:  # detalhamento por TTL que o usage traz: o que não é de 1 h é de 5 min
        u["cache_creation"] = {"ephemeral_5m_input_tokens": cc - cc1h, "ephemeral_1h_input_tokens": cc1h}
    return u


def linha(mid, modelo, u, bloco, lateral=False, ts="2026-09-01T12:00:00Z", effort=None, versao=None):
    """Uma linha do transcript; `bloco` pode ser uma lista, porque há linha com mais de um bloco.
    ts None tira o timestamp e effort None tira o esforço: versões do Claude Code que não os gravam."""
    o = {"type": "assistant", "timestamp": ts,
         "message": {"id": mid, "model": modelo, "usage": u,
                     "content": bloco if isinstance(bloco, list) else [bloco]}}
    if ts is None:
        del o["timestamp"]
    if effort:
        o["effort"] = effort
    if versao:
        o["version"] = versao
    if lateral:
        o["isSidechain"] = True
    return json.dumps(o)


def resumo_compactacao(ts):
    """A linha de usuário com o resumo que o Claude Code grava ao compactar."""
    return json.dumps({"type": "user", "timestamp": ts, "isCompactSummary": True,
                       "message": {"role": "user", "content": "resumo"}})


def resultado(tid, texto, kind=None, erro=True):
    """O tool_result de um erro; toolDenialKind, quando há, vem na linha, não no bloco."""
    o = {"type": "user", "timestamp": "2026-09-01T12:00:01Z", "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": tid, "is_error": erro, "content": texto}]}}
    if kind:
        o["toolDenialKind"] = kind
    return json.dumps(o)


def agora(dias=0, minutos=0):
    """Timestamp de `dias` atrás: a janela do --dias é relativa a hoje, então o fixture dela também."""
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=dias, minutes=minutos)).strftime("%Y-%m-%dT%H:%M:%SZ")


def montar(home, raiz):
    pasta = os.path.join(home, ".claude", "projects", raiz.replace("/", "-"))
    sessao = "aaaaaaaa-0000-0000-0000-000000000000"
    os.makedirs(os.path.join(pasta, sessao, "subagents"))
    a = uso(1_000_000, 100_000, 10_000, 50_000)
    principal = [
        # Uma resposta em três blocos vira três linhas com o mesmo id e o mesmo usage: conta uma vez.
        linha("msg_A", "claude-opus-5-5", a, {"type": "text", "text": "ok"}),
        linha("msg_A", "claude-opus-5-5", a, {"type": "tool_use", "id": "tu1", "name": "Bash", "input": {"command": "ls"}}),
        linha("msg_A", "claude-opus-5-5", a, {"type": "tool_use", "id": "tu2", "name": "Read", "input": {"file_path": "x"}}),
        json.dumps({"type": "user", "timestamp": "2026-09-01T12:00:01Z", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "tu1", "content": "saida"}]}}),
        linha("msg_B", "claude-opus-5-5", uso(2_000_000, 0, 5_000, 20_000),
              {"type": "tool_use", "id": "tu3", "name": "Bash", "input": {"command": "pwd"}}),
        # Modelo fora da tabela sai em SEM PRECO, em vez de custar zero calado.
        linha("msg_C", "claude-desconhecido-9", uso(500_000, 0, 1, 1), {"type": "text", "text": "x"}),
        # Mensagem local, sem chamada ao servidor: não conta.
        linha("msg_S", "<synthetic>", uso(0, 0, 0, 0), {"type": "text", "text": "s"}),
    ]
    subagente = [
        # No subagente o usage cresce até a última linha da resposta, e é a última que vale.
        linha("msg_D", "claude-haiku-4-5-20251001", uso(300_000, 0, 3_000, 10_000), {"type": "text", "text": "a"}, True),
        linha("msg_D", "claude-haiku-4-5-20251001", uso(300_000, 0, 3_000, 40_000),
              {"type": "tool_use", "id": "tu9", "name": "Grep", "input": {}}, True),
    ]
    with open(os.path.join(pasta, sessao + ".jsonl"), "w") as f:
        f.write("\n".join(principal) + "\n")
    with open(os.path.join(pasta, sessao, "subagents", "agent-1.jsonl"), "w") as f:
        f.write("\n".join(subagente) + "\n")
    with open(os.path.join(pasta, sessao, "subagents", "agent-1.meta.json"), "w") as f:
        json.dump({"agentType": "navegador"}, f)
    # O banco do opencode é um só para a máquina inteira: há sessão de outro projeto misturada.
    base = os.path.join(home, ".local", "share", "opencode")
    os.makedirs(base)
    con = sqlite3.connect(os.path.join(base, "opencode.db"))
    con.executescript("""
        CREATE TABLE session (id TEXT, parent_id TEXT, directory TEXT);
        CREATE TABLE message (id TEXT, session_id TEXT, time_created INTEGER, data TEXT);
        CREATE TABLE part (id TEXT, message_id TEXT, session_id TEXT, time_created INTEGER, data TEXT);
    """)
    con.executemany("INSERT INTO session VALUES (?, ?, ?)",
                    [("ses_raiz", None, raiz), ("ses_filha", "ses_raiz", raiz), ("ses_outro", None, "/outro/projeto")])

    def msg(mid, sessao, agente, custo):
        return (mid, sessao, 1, json.dumps({"role": "assistant", "agent": agente, "modelID": agente + "-x", "cost": custo,
                                            "tokens": {"input": 100, "output": 10, "cache": {"read": 1000, "write": 0}}}))
    con.executemany("INSERT INTO message VALUES (?, ?, ?, ?)",
                    [msg("m1", "ses_raiz", "build", 0.5), msg("m2", "ses_filha", "pro", 0.1), msg("m3", "ses_outro", "build", 9.0)])
    con.executemany("INSERT INTO part VALUES (?, ?, ?, ?, ?)",
                    [(p, m, s, 1, json.dumps({"type": "tool", "tool": "bash"}))
                     for p, m, s in (("p1", "m1", "ses_raiz"), ("p2", "m2", "ses_filha"), ("p3", "m2", "ses_filha"), ("p4", "m3", "ses_outro"))])
    con.commit()
    con.close()


def montar_janela(home, raiz):
    """Fixture das linhas novas: só Claude Code e só sonnet-5-5 (US$ 2 / 10 / 0,10 por MTok), com
    totais de conta de cabeça em 6 chamadas dentro da janela: 1M lidos (US$ 0,10), 40k gravados em
    5 min e 75k em 1 h (US$ 0,10 e 0,30), 50k de entrada (US$ 0,10) e 30k de saída (US$ 0,30),
    ou seja, US$ 0,90. Uma sessão abriu há 30 dias e só a 2ª chamada é recente."""
    pasta = os.path.join(home, ".claude", "projects", raiz.replace("/", "-"))
    s1, s2, s3 = (c * 8 + "-0000-0000-0000-000000000000" for c in "123")
    os.makedirs(os.path.join(pasta, s1, "subagents"))
    modelo, recente, antigo = "claude-sonnet-5-5", agora(), agora(30)
    texto = {"type": "text", "text": "x"}

    def gravar(caminho, linhas):
        with open(os.path.join(pasta, *caminho), "w") as f:
            f.write("\n".join(linhas) + "\n")

    def subagente(nome, linhas):
        gravar([s1, "subagents", f"agent-{nome}.jsonl"], linhas)
        with open(os.path.join(pasta, s1, "subagents", f"agent-{nome}.meta.json"), "w") as f:
            json.dump({"agentType": "pleno"}, f)

    # Preâmbulo de 50k, com 40k gravados em 1 h
    gravar([s1 + ".jsonl"], [
        linha("a1", modelo, uso(0, 40_000, 10_000, 5_000, cc1h=40_000), texto, ts=recente),
        linha("a2", modelo, uso(400_000, 15_000, 10_000, 5_000, cc1h=0), texto, ts=recente)])
    # A 1ª chamada, de 30 dias atrás, fica fora da janela e leva o preâmbulo junto: a 2ª não é preâmbulo
    gravar([s2 + ".jsonl"], [
        linha("x0", modelo, uso(100_000, 0, 1_000, 1, cc1h=0), texto, ts=antigo),
        linha("b2", modelo, uso(565_000, 0, 5_000, 5_000, cc1h=0), texto, ts=recente)])
    # A mensagem local de antes da janela não é chamada: a 1ª paga é a b1, e ela abre dentro
    gravar([s3 + ".jsonl"], [
        linha("syn", "<synthetic>", uso(0, 0, 0, 0), texto, ts=antigo),
        linha("b1", modelo, uso(20_000, 35_000, 15_000, 5_000, cc1h=35_000), texto, ts=recente)])
    subagente("1", [linha("c1", modelo, uso(0, 20_000, 0, 5_000, cc1h=0), texto, lateral=True, ts=recente)])
    # O usage da resposta cresce até a última linha, e é a última que vale
    subagente("2", [linha("d1", modelo, uso(15_000, 5_000, 10_000, 100, cc1h=0), texto, lateral=True, ts=recente),
                    linha("d1", modelo, uso(15_000, 5_000, 10_000, 5_000, cc1h=0), texto, lateral=True, ts=recente)])


def sessao_em(home, raiz, nome, linhas):
    """Grava um transcript de sessão na pasta do projeto, no HOME de fixture."""
    pasta = os.path.join(home, ".claude", "projects", raiz.replace("/", "-"))
    os.makedirs(pasta, exist_ok=True)
    with open(os.path.join(pasta, nome * 8 + "-0000-0000-0000-000000000000.jsonl"), "w") as f:
        f.write("\n".join(linhas) + "\n")


def montar_gravacao(home, raiz):
    """Fixture da gravação por causa e do raciocínio por esforço: só Claude Code e só sonnet-5-5 (US$ 2
    por MTok de entrada, 10 de saída, 0,10 lido; gravação a 2,5 em 5 min e a 4 em 1 h), em --dias 7.
    A sessão 1 tem 7 chamadas: g1 abre com 50k a 1 h (início US$ 0,20); g2 e g3 crescem o contexto em
    10k e g3 regrava mais 10k logo em seguida (desconhecida, US$ 0,04); g4 vem 98 min depois, com o TTL de
    1 h vencido, e regrava 70k (pausa, US$ 0,28); entre g4 e g5 há o resumo de compactação, e g5
    regrava 20k a 5 min (compactação, US$ 0,05); g7 vem 18 min depois de g6, com o TTL de 5 min vencido,
    e regrava 25k (pausa, US$ 0,0625). A sessão 2 abriu há 30 dias, e a 1ª chamada dentro da janela
    quase não lê do cache: retomada, 60k a 5 min (US$ 0,15). Texto vazio: todo o `output_tokens` é
    raciocínio. Custo: US$ 0,978, sendo US$ 0,895 de gravação, 0,013 de leitura e 0,07 de saída."""
    modelo, vazio = "claude-sonnet-5-5", {"type": "text", "text": ""}

    def g(mid, u, minutos, esforco):
        return linha(mid, modelo, u, vazio, ts=agora(minutos=minutos), effort=esforco)

    sessao_em(home, raiz, "1", [
        g("g1", uso(0, 50_000, 0, 1000, cc1h=50_000), 600, "high"),
        g("g2", dict(uso(50_000, 10_000, 0, 2000, cc1h=10_000), iterations=[  # g2 consultou o advisor
            {"type": "message", "input_tokens": 0}, {"type": "advisor_message", "input_tokens": 9}]), 599, "high"),
        g("g3", uso(50_000, 20_000, 0, 500, cc1h=20_000), 598, "xhigh"),
        g("g4", uso(0, 75_000, 0, 500, cc1h=75_000), 500, "xhigh"),
        resumo_compactacao(agora(minutos=499)),
        g("g5", uso(0, 20_000, 0, 500, cc1h=0), 499, "xhigh"),
        g("g6", uso(20_000, 5_000, 0, 500, cc1h=0), 498, "max"),
        g("g7", uso(0, 25_000, 0, 1500, cc1h=0), 480, "max")])
    sessao_em(home, raiz, "2", [
        linha("x0", modelo, uso(100_000, 0, 1_000, 1), vazio, ts=agora(30)),
        g("r1", uso(10_000, 60_000, 0, 500, cc1h=0), 300, "xhigh")])


def montar_sem_campos(home, raiz):
    """O mesmo tipo de caso numa versão do Claude Code que não grava effort, isCompactSummary,
    cache_creation (o detalhe por TTL) nem, em parte das linhas, o timestamp: a heurística responde,
    nada quebra. Só sonnet-5-5, tudo gravado a 5 min (US$ 2,5 por MTok), 100 de saída em cada chamada.
    d1 abre com 50k; d2 cresce 5k; d3 cai a 20k de contexto (compactação deduzida, 20k a US$ 0,05); d4
    volta a 60k sem horário e regrava 20k (sem horário, US$ 0,05); d5 cresce 1k; d6 vem 10 min depois
    de d5, acima do TTL de 5 min, e regrava 61k (pausa, US$ 0,1525)."""
    modelo, vazio = "claude-sonnet-5-5", {"type": "text", "text": ""}
    sessao_em(home, raiz, "3", [
        linha("d1", modelo, uso(0, 50_000, 0, 100), vazio, ts=None),
        linha("d2", modelo, uso(50_000, 5_000, 0, 100), vazio, ts=None),
        linha("d3", modelo, uso(0, 20_000, 0, 100), vazio, ts=None),
        linha("d4", modelo, uso(0, 60_000, 0, 100), vazio, ts=None),
        linha("d5", modelo, uso(60_000, 1_000, 0, 100), vazio, ts="2026-09-01T12:00:00Z"),
        linha("d6", modelo, uso(0, 61_000, 0, 100), vazio, ts="2026-09-01T12:10:00Z")])


def montar_causas(home, raiz):
    """Fixture das cinco causas, da taxa de acerto e do TTL: só Claude Code, em --dias 7. A principal
    (sonnet-5-5, versão 2.1.0, gravação a 5 min, US$ 2 por MTok de entrada, 2,5 de gravação) tem 8
    chamadas: c1 abre com 50k; c2 cresce 10k; c3 vem 20 min depois, acima do TTL de 5 min, e regrava
    70k (pausa); c4 troca para o opus-5-5 1 min depois e regrava 70k (troca de modelo); c5 sobe a versão
    para 2.1.1 e regrava 75k (troca de versão); c6 vem depois do resumo de compactação e regrava 20k
    (compactação); c7 regrava 20k sem nada que explique (desconhecida); c8 só lê. Entre c3 e as
    demais só há uma pausa de 5 a 60 min (a de c3). O subagente tem 3 chamadas e nenhuma regravação."""
    s1, o = "claude-sonnet-5-5", "claude-opus-5-5"
    vazio = {"type": "text", "text": ""}

    def c(mid, modelo, u, minutos, versao):
        return linha(mid, modelo, u, vazio, ts=agora(minutos=minutos), versao=versao)

    sessao_em(home, raiz, "5", [
        c("c1", s1, uso(0, 50_000, 0, 10), 100, "2.1.0"),
        c("c2", s1, uso(50_000, 10_000, 0, 10), 99, "2.1.0"),
        c("c3", s1, uso(0, 70_000, 0, 10), 79, "2.1.0"),
        c("c4", o, uso(0, 75_000, 0, 10), 78, "2.1.0"),
        c("c5", o, uso(0, 76_000, 0, 10), 77, "2.1.1"),
        resumo_compactacao(agora(minutos=76)),
        c("c6", o, uso(0, 20_000, 0, 10), 75, "2.1.1"),
        c("c7", o, uso(0, 30_000, 0, 10), 74, "2.1.1"),
        c("c8", o, uso(30_000, 1_000, 0, 10), 73, "2.1.1")])
    pasta = os.path.join(home, ".claude", "projects", raiz.replace("/", "-"), "55555555-0000-0000-0000-000000000000", "subagents")
    os.makedirs(pasta)
    with open(os.path.join(pasta, "agent-1.jsonl"), "w") as f:
        f.write("\n".join(linha(mid, "claude-haiku-5-5", u, vazio, lateral=True, ts=agora(minutos=m))
                          for mid, u, m in (("t1", uso(0, 10_000, 0, 10), 70), ("t2", uso(10_000, 1_000, 0, 10), 69),
                                            ("t3", uso(11_000, 1_000, 0, 10), 68))) + "\n")


def montar_ttl_curto(home, raiz):
    """Fixture da recomendação de TTL sem pausa de 5 a 60 min: 4 chamadas com 1 min de intervalo, que
    só leem e crescem 1k, e um transcript sem horário, onde a conta não fecha."""
    vazio = {"type": "text", "text": ""}
    sessao_em(home, raiz, "6", [linha(f"e{i}", "claude-sonnet-5-5", uso(100_000 + i * 1000, 1000, 0, 10), vazio,
                                      ts=agora(minutos=50 - i)) for i in range(4)])
    sessao_em(home, raiz, "7", [linha(f"f{i}", "claude-sonnet-5-5", uso(0, 1000, 0, 10), vazio, ts=None) for i in range(2)])


def montar_ttl_tipos(home, raiz, agentes):
    """Um subagente por item (tipo ou None, turnos, minutos entre turnos, grava em 1 h): abre com 20k e cresce 1k."""
    vazio = {"type": "text", "text": ""}
    sid = "99999999-0000-0000-0000-000000000000"
    pasta = os.path.join(home, ".claude", "projects", raiz.replace("/", "-"), sid, "subagents")
    os.makedirs(pasta)
    for n, (tipo, turnos, passo, em_1h) in enumerate(agentes):
        with open(os.path.join(pasta, f"agent-{n}.jsonl"), "w") as f:
            for i in range(turnos):
                cr, cc = (20_000 + i * 1000, 1000) if i else (0, 20_000)
                f.write(linha(f"k{n}-{i}", "claude-sonnet-5-5", uso(cr, cc, 0, 10, cc1h=cc if em_1h else 0), vazio,
                              lateral=True, ts=agora(minutos=(turnos - i) * passo)) + "\n")
        if tipo:
            with open(os.path.join(pasta, f"agent-{n}.meta.json"), "w") as f:
                json.dump({"agentType": tipo}, f)


def montar_taxa(home, raiz, nome, chamadas, leitura, entrada):
    """`chamadas` da principal em sequência de 1 min, cada uma lendo `leitura` do cache e pagando
    `entrada` sem cache, sem gravar nada."""
    vazio = {"type": "text", "text": ""}
    sessao_em(home, raiz, nome, [linha(f"h{i}", "claude-sonnet-5-5", uso(leitura, 0, entrada, 10), vazio,
                                       ts=agora(minutos=chamadas - i)) for i in range(chamadas)])


def montar_classes(home, raiz):
    """Fixture das classes de erro: 10 resultados com erro, 3 da negação do ambiente, 3 da do usuário e
    4 de saída diferente de zero, e comandos com argumento que não pode sair no relatório. Dois
    resultados não trazem toolDenialKind e caem no texto (a negação do Read e a recusa do `ls`)."""
    modelo = "claude-sonnet-5-5"
    casos = [  # (ferramenta, entrada, kind, texto do resultado)
        ("Bash", {"command": "git grep -n segredo src/x"}, "permission-rule", "bloqueado"),
        ("Bash", {"command": "php artisan migrate --force"}, "automode-blocked", "bloqueado"),
        ("Bash", {"command": "npm run build --token=abc"}, "user-rejected", "recusado"),
        ("Bash", {"command": "docker compose up -d"}, None, "exit 1"),
        ("Bash", {"command": "git -C /home/x/secreto status"}, None, "exit 128"),
        ("Bash", {"command": "./vendor/bin/pest --filter Secreto"}, None, "exit 1"),
        ("Read", {"file_path": "x"}, None, "Permission to use Read has been denied."),
        ("Bash", {"command": "cat arquivo-secreto.txt"}, "interrupted", "parou"),
        ("Bash", {"command": "python3 script.py"}, None, "exit 2"),
        ("Bash", {"command": "ls"}, None, "The user doesn't want to proceed with this tool use."),
    ]
    linhas_ = []
    for i, (nome, entrada_, kind, texto) in enumerate(casos):
        linhas_.append(linha(f"k{i}", modelo, uso(1000, 0, 0, 10),
                             {"type": "tool_use", "id": f"tk{i}", "name": nome, "input": entrada_}))
        linhas_.append(resultado(f"tk{i}", texto, kind))
    sessao_em(home, raiz, "4", linhas_)


def entrada(chars):
    """Entrada de ferramenta cujo json.dumps tem exatamente `chars` caracteres. O "é" prova que o
    medidor conta sem escapar (ensure_ascii=False): escapado, cada um viraria seis."""
    o = {"c": "é" * (chars - 9)}
    assert len(json.dumps(o, ensure_ascii=False)) == chars
    return o


def montar_saida(home, raiz):
    """Fixture da saída pelo conteúdo escrito: só Claude Code e só sonnet-5-5 (US$ 0,10 por MTok lido e
    10 por MTok de saída), com 100k lidos em cada uma das 3 chamadas, então o custo é US$ 0,03 de leitura
    mais a saída. A principal grava o usage final: p1 com 50k de saída contra 1k escrito e p2 com 30k
    contra quase nada. O subagente grava o parcial do streaming: s1 tem 3 tokens de saída em duas linhas
    e escreveu 20k, em 72.000 caracteres de 3 tipos de bloco (raciocínio 3.600, texto 36.000 e a entrada
    da ferramenta 32.400), com o texto repetido na 2ª linha: contado uma vez por id, e não duas."""
    pasta = os.path.join(home, ".claude", "projects", raiz.replace("/", "-"))
    sessao = "bbbbbbbb-0000-0000-0000-000000000000"
    os.makedirs(os.path.join(pasta, sessao, "subagents"))
    modelo = "claude-sonnet-5-5"
    texto = {"type": "text", "text": "a" * 36_000}
    principal = [
        linha("p1", modelo, uso(100_000, 0, 0, 50_000), {"type": "text", "text": "a" * 3_600}),
        linha("p2", modelo, uso(100_000, 0, 0, 30_000), {"type": "text", "text": "ok"}),
    ]
    subagente = [
        linha("s1", modelo, uso(100_000, 0, 0, 2),
              [{"type": "thinking", "thinking": "b" * 3_600, "signature": "x"}, texto], True),
        linha("s1", modelo, uso(100_000, 0, 0, 3),
              [texto, {"type": "tool_use", "id": "tu1", "name": "Write", "input": entrada(32_400)}], True),
    ]
    with open(os.path.join(pasta, sessao + ".jsonl"), "w") as f:
        f.write("\n".join(principal) + "\n")
    with open(os.path.join(pasta, sessao, "subagents", "agent-1.jsonl"), "w") as f:
        f.write("\n".join(subagente) + "\n")
    with open(os.path.join(pasta, sessao, "subagents", "agent-1.meta.json"), "w") as f:
        json.dump({"agentType": "pleno"}, f)


def montar_erros(home, raiz):
    """Fixture dos erros: so Claude Code. Dois comandos do Bash com erro, um com `cd x && FOO=1` na
    frente, e o resultado do primeiro repetido em outra linha do transcript, como o Claude Code faz
    ao retomar a sessao: o erro conta uma vez, pelo tool_use_id. Mais um Artifact com erro na
    principal e um Read com erro num subagente `levantamento`, gravado como o subagente de montar_janela."""
    pasta = os.path.join(home, ".claude", "projects", raiz.replace("/", "-"))
    os.makedirs(pasta)

    def usa(mid, tid, comando):
        return linha(mid, "claude-sonnet-5-5", uso(1000, 0, 0, 10),
                     {"type": "tool_use", "id": tid, "name": "Bash", "input": {"command": comando}})

    def erro(tid):
        return json.dumps({"type": "user", "timestamp": "2026-09-01T12:00:01Z", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": tid, "is_error": True, "content": "falhou"}]}})

    linhas_ = [usa("e1", "te1", "cd x && FOO=1 npm test --secreto"), erro("te1"), erro("te1"),
               usa("e2", "te2", "git status"), erro("te2"),
               linha("e3", "claude-sonnet-5-5", uso(1000, 0, 0, 10),
                     {"type": "tool_use", "id": "te3", "name": "Artifact", "input": {}}), erro("te3")]
    with open(os.path.join(pasta, "cccccccc-0000-0000-0000-000000000000.jsonl"), "w") as f:
        f.write("\n".join(linhas_) + "\n")

    # O subagente levantamento grava como o de montar_janela: <sessao>/subagents/agent-*.jsonl, e o meta ao lado
    pasta_sub = os.path.join(pasta, "cccccccc-0000-0000-0000-000000000000", "subagents")
    os.makedirs(pasta_sub)
    sub_linhas = [linha("e4", "claude-sonnet-5-5", uso(1000, 0, 0, 10),
                        {"type": "tool_use", "id": "te4", "name": "Read", "input": {"file_path": "x"}}), erro("te4")]
    with open(os.path.join(pasta_sub, "agent-lev.jsonl"), "w") as f:
        f.write("\n".join(sub_linhas) + "\n")
    with open(os.path.join(pasta_sub, "agent-lev.meta.json"), "w") as f:
        json.dump({"agentType": "levantamento"}, f)


def montar_ocupacao(home, raiz):
    """Fixture da ocupacao por agente e por cabeca do Bash: so Claude Code. A principal faz dois Bash
    (`cd x && git status` com resultado de 72.000 caracteres, `cat f | grep x` com 7.200) e o
    subagente mecanico um (`ls`, 36.000). O resultado fica no contexto das chamadas seguintes: git 20k
    x 2 = 40k, cat 2k x 1, ls 10k x 2 = 20k; a principal soma 42k e o mecanico 20k, mais os comandos.
    O subagente levantamento faz um Read de 36.000: 10k x 2 = 20k, so no recorte do Read."""
    pasta = os.path.join(home, ".claude", "projects", raiz.replace("/", "-"))
    sessao = "dddddddd-0000-0000-0000-000000000000"
    os.makedirs(os.path.join(pasta, sessao, "subagents"))
    modelo = "claude-sonnet-5-5"

    def usa(mid, tid, comando, lateral=False, nome="Bash"):
        entrada = {"command": comando} if nome == "Bash" else {"file_path": comando}
        return linha(mid, modelo, uso(1000, 0, 0, 10),
                     {"type": "tool_use", "id": tid, "name": nome, "input": entrada}, lateral)

    def res(tid, chars):
        return resultado(tid, "r" * chars, erro=False)

    texto = linha("fim", modelo, uso(1000, 0, 0, 10), {"type": "text", "text": "ok"})
    principal = [usa("o1", "to1", "cd x && git status"), res("to1", 72_000),
                 usa("o2", "to2", "cat f | grep x"), res("to2", 7_200), texto]
    subagente = [usa("m1", "tm1", "ls", True), res("tm1", 36_000),
                 linha("m2", modelo, uso(1000, 0, 0, 10), {"type": "text", "text": "ok"}, True),
                 linha("m3", modelo, uso(1000, 0, 0, 10), {"type": "text", "text": "ok"}, True)]
    with open(os.path.join(pasta, sessao + ".jsonl"), "w") as f:
        f.write("\n".join(principal) + "\n")
    with open(os.path.join(pasta, sessao, "subagents", "agent-1.jsonl"), "w") as f:
        f.write("\n".join(subagente) + "\n")
    with open(os.path.join(pasta, sessao, "subagents", "agent-1.meta.json"), "w") as f:
        json.dump({"agentType": "mecanico"}, f)
    leitura = [usa("l1", "tl1", "f.txt", True, "Read"), res("tl1", 36_000),
               linha("l2", modelo, uso(1000, 0, 0, 10), {"type": "text", "text": "ok"}, True),
               linha("l3", modelo, uso(1000, 0, 0, 10), {"type": "text", "text": "ok"}, True)]
    with open(os.path.join(pasta, sessao, "subagents", "agent-2.jsonl"), "w") as f:
        f.write("\n".join(leitura) + "\n")
    with open(os.path.join(pasta, sessao, "subagents", "agent-2.meta.json"), "w") as f:
        json.dump({"agentType": "levantamento"}, f)


def montar_bash_tamanho(home, raiz):
    """Fixture da linha `Bash por tamanho`: so Claude Code. A principal faz tres Bash com resultado de
    20.000, 6.000 e 1.000 caracteres; o subagente mecanico, um de 6.000. Acima de 15000 a principal tem
    1 de 3, e o mecanico 0 de 1; acima de 5000, 2 de 3 e 1 de 1."""
    pasta = os.path.join(home, ".claude", "projects", raiz.replace("/", "-"))
    sessao = "eeeeeeee-0000-0000-0000-000000000000"
    os.makedirs(os.path.join(pasta, sessao, "subagents"))
    modelo = "claude-sonnet-5-5"

    def passo(mid, tid, tam, lateral=False):
        return [linha(mid, modelo, uso(1000, 0, 0, 10),
                      {"type": "tool_use", "id": tid, "name": "Bash", "input": {"command": "ls"}}, lateral),
                resultado(tid, "SEGREDO" * (tam // 7) + "x" * (tam % 7), erro=False)]

    fim = linha("fim", modelo, uso(1000, 0, 0, 10), {"type": "text", "text": "ok"})
    principal = passo("b1", "tb1", 20_000) + passo("b2", "tb2", 6_000) + passo("b3", "tb3", 1_000) + [fim]
    with open(os.path.join(pasta, sessao + ".jsonl"), "w") as f:
        f.write("\n".join(principal) + "\n")
    with open(os.path.join(pasta, sessao, "subagents", "agent-1.jsonl"), "w") as f:
        f.write("\n".join(passo("s1", "ts1", 6_000, True) + [linha("s2", modelo, uso(1000, 0, 0, 10),
                                                                    {"type": "text", "text": "ok"}, True)]) + "\n")
    with open(os.path.join(pasta, sessao, "subagents", "agent-1.meta.json"), "w") as f:
        json.dump({"agentType": "mecanico"}, f)


def pessoa_msg(texto, **campos):
    """Linha de usuário com o texto que a pessoa digita; `campos` leva o que o caso muda (origin, isMeta...)."""
    o = {"type": "user", "timestamp": "2026-09-01T12:00:03Z", "message": {"role": "user", "content": texto}}
    o.update(campos)
    return json.dumps(o)


def fila_msg(texto, ts="2026-09-01T12:00:05Z", na_linha=None, **campos):
    """O anexo `queued_command` que o Claude Code grava para a mensagem digitada enquanto ele trabalhava, e
    que não vira linha de usuário. `campos` muda o anexo (None tira o campo) e `na_linha`, a linha dele."""
    anexo = {"type": "queued_command", "prompt": [{"type": "text", "text": texto}], "commandMode": "prompt",
             "origin": {"kind": "human"}, "timestamp": ts}
    anexo.update(campos)
    return json.dumps({"type": "attachment", "timestamp": ts, "isSidechain": False,
                       "attachment": {k: v for k, v in anexo.items() if v is not None}, **(na_linha or {})})


def linha_pessoa(saida):
    """A linha PESSOA que o medidor imprime, ou None sem ela."""
    return next((l for l in saida.splitlines() if l.startswith("PESSOA ")), None)


def montar_pessoa(home, raiz):
    """Fixture da pessoa no Claude Code: três mensagens, a segunda logo depois da resposta com erro da API, e
    uma pergunta do assistente (AskUserQuestion) cujo resultado não é mensagem."""
    u = uso(1000, 0, 0, 10)
    erro = json.dumps({"type": "assistant", "timestamp": "2026-09-01T12:00:02Z", "isApiErrorMessage": True,
                       "message": {"role": "assistant", "content": [{"type": "text", "text": "limite"}]}})
    sessao_em(home, raiz, "p", [
        linha("p1", "claude-sonnet-5-5", u, {"type": "text", "text": "ok"}),
        pessoa_msg("primeira"),
        erro,
        pessoa_msg("retomei"),
        linha("p2", "claude-sonnet-5-5", u, {"type": "tool_use", "id": "pq1", "name": "AskUserQuestion", "input": {}}),
        resultado("pq1", "resposta", erro=False),
        pessoa_msg("sim")])


def montar_pessoa_fila(home, raiz):
    """Fixture da mensagem em fila: cinco de pessoa (a digitada, a da fila logo depois do erro, a da fila sem
    origin, a da fila que começa por `<` e a de mesmo texto noutra hora) e uma pergunta gravada em duas linhas.
    A segunda sessão é a retomada da primeira, que copia as linhas com a mesma hora: nada conta de novo, nem
    as duas chamadas (US$ 0,15 cada)."""
    u = uso(500_000, 0, 0, 10_000)
    ok = linha("q1", "claude-sonnet-5-5", u, {"type": "text", "text": "ok"})
    erro = json.dumps({"type": "assistant", "timestamp": "2026-09-01T12:00:02Z", "isApiErrorMessage": True,
                       "message": {"role": "assistant", "content": [{"type": "text", "text": "limite"}]}})
    pergunta = linha("q2", "claude-sonnet-5-5", u, {"type": "tool_use", "id": "qq1", "name": "AskUserQuestion", "input": {}})
    copiadas = [ok, pessoa_msg("primeira"), erro, fila_msg("na fila"), pergunta, pergunta]
    sessao_em(home, raiz, "q", copiadas + [
        fila_msg("sem origin", origin=None),
        fila_msg("<ide_selection>x</ide_selection> da fila"),
        fila_msg("na fila", ts="2026-09-01T12:00:06Z")])
    sessao_em(home, raiz, "r", copiadas)


def montar_retomada(home, raiz):
    """A sessão `a` retoma a `b`, e vem antes dela no nome: copia a chamada x1 com o sessionId da origem e a
    x2 bifurcada (forkedFrom), e faz duas chamadas próprias, uma delas com o id x2 noutro requestId. São
    quatro chamadas de US$ 0,15, duas de cada sessão."""
    u = uso(500_000, 0, 0, 10_000)
    ida, idb = ("a" * 8 + "-0000-0000-0000-000000000000"), ("b" * 8 + "-0000-0000-0000-000000000000")

    def chamada(mid, pedido, hora_, sessao, bloco=None, **campos):
        o = json.loads(linha(mid, "claude-sonnet-5-5", u, bloco or {"type": "text", "text": "ok"}, ts=hora_))
        return json.dumps({**o, "requestId": pedido, "sessionId": sessao, **campos})

    bash = {"type": "tool_use", "id": "xt1", "name": "Bash", "input": {"command": "ls"}}
    x1 = ("x1", "r1", "2026-09-01T12:00:00Z")
    x2 = ("x2", "r2", "2026-09-01T12:00:01Z")
    sessao_em(home, raiz, "b", [chamada(*x1, idb, bash), chamada(*x2, idb)])
    sessao_em(home, raiz, "a", [
        chamada(*x1, idb, bash),
        chamada(*x2, ida, forkedFrom={"sessionId": idb, "messageUuid": "m"}),
        chamada("a1", "r3", "2026-09-01T13:00:00Z", ida),
        chamada("x2", "r4", "2026-09-01T13:00:01Z", ida)])


def montar_pessoa_fora(home, raiz):
    """Fixture do que não é gente no Claude Code: gancho, resumo de compactação, resultado de ferramenta,
    interrupção, texto de sistema, mensagem de outra sessão, `claude -p`, lateral e subagente. Só uma é de pessoa."""
    u = uso(1000, 0, 0, 10)
    sessao_em(home, raiz, "f", [
        linha("f1", "claude-sonnet-5-5", u, {"type": "text", "text": "ok"}),
        pessoa_msg("pessoa", origin={"kind": "human"}),
        pessoa_msg("gancho", isMeta=True),
        resumo_compactacao("2026-09-01T12:00:04Z"),
        resultado("f1", "saida", erro=False),
        pessoa_msg("[Request interrupted by user]"),
        pessoa_msg("<local-command-stdout>x</local-command-stdout>"),
        pessoa_msg("outra sessao", origin={"kind": "peer"}),
        pessoa_msg("coordenador", origin={"kind": "coordinator"}),
        pessoa_msg("claude -p", entrypoint="sdk-cli"),
        pessoa_msg("lateral", isSidechain=True),
        # O mesmo anexo da fila, quando não é gente: notificação, aviso de sistema, outra sessão, `claude -p`
        fila_msg("notificacao", origin={"kind": "task-notification"}, commandMode="task-notification"),
        fila_msg("notificacao sem origin", origin=None, commandMode="task-notification"),
        fila_msg("aviso sem modo", origin={"kind": "unclassified"}, commandMode=None, isMeta=True),
        fila_msg("aviso sem origin", origin=None, isMeta=True),
        fila_msg("outra sessao", origin={"kind": "peer"}, isMeta=True),
        fila_msg("<system-reminder>x</system-reminder>", origin=None),
        fila_msg("claude -p", na_linha={"entrypoint": "sdk-cli"}),
        fila_msg("lateral", na_linha={"isSidechain": True})])
    pasta = os.path.join(home, ".claude", "projects", raiz.replace("/", "-"), "ffffffff-0000-0000-0000-000000000000", "subagents")
    os.makedirs(pasta)
    with open(os.path.join(pasta, "agent-f.jsonl"), "w") as f:
        f.write("\n".join([
            linha("f2", "claude-haiku-5-5", u, {"type": "tool_use", "id": "fq", "name": "AskUserQuestion", "input": {}}, True),
            pessoa_msg("subagente", isSidechain=True)]) + "\n")


def montar_pessoa_opencode(home, raiz):
    """Fixture da pessoa no opencode: a mesma conta, por mensagem e por sessão. Conta a mensagem da sessão raiz,
    fora de etapa e condutor, com texto que não é synthetic; retomada é a que vem depois de erro da resposta,
    menos MessageAbortedError; pergunta é a ferramenta question."""
    base = os.path.join(home, ".local", "share", "opencode")
    os.makedirs(base)
    con = sqlite3.connect(os.path.join(base, "opencode.db"))
    con.executescript("""
        CREATE TABLE session (id TEXT, parent_id TEXT, directory TEXT);
        CREATE TABLE message (id TEXT, session_id TEXT, time_created INTEGER, data TEXT);
        CREATE TABLE part (id TEXT, message_id TEXT, session_id TEXT, time_created INTEGER, data TEXT);
    """)
    con.executemany("INSERT INTO session VALUES (?, ?, ?)",
                    [("ses_pessoa", None, raiz), ("ses_filha", "ses_pessoa", raiz), ("ses_outro", None, "/outro/projeto")])
    resposta = {"role": "assistant", "agent": "build", "modelID": "claude-sonnet-5-5", "cost": 0.1,
                "tokens": {"input": 100, "output": 10, "cache": {"read": 1000, "write": 0}}}
    mensagens = [  # (id, sessão, tempo, dados)
        ("m1", "ses_pessoa", 1, resposta),
        ("m2", "ses_pessoa", 2, {"role": "user", "agent": "build"}),
        ("m3", "ses_pessoa", 3, {"role": "assistant", "agent": "build", "error": {"name": "APIError"}}),
        ("m4", "ses_pessoa", 4, {"role": "user", "agent": "build"}),
        ("m5", "ses_pessoa", 5, {"role": "assistant", "agent": "build", "error": {"name": "MessageAbortedError"}}),
        ("m6", "ses_pessoa", 6, {"role": "user", "agent": "build"}),
        ("m7", "ses_pessoa", 7, {"role": "assistant", "agent": "build"}),
        ("m8", "ses_pessoa", 8, {"role": "user", "agent": "build"}),
        ("m9", "ses_pessoa", 9, {"role": "user", "agent": "etapa"}),
        ("m10", "ses_pessoa", 10, {"role": "user", "agent": "condutor"}),
        ("m11", "ses_filha", 11, {"role": "user", "agent": "build"}),
        ("m12", "ses_outro", 12, {"role": "user", "agent": "build"}),
    ]
    con.executemany("INSERT INTO message VALUES (?, ?, ?, ?)", [(m, s, t, json.dumps(d)) for m, s, t, d in mensagens])
    texto, sintetico = {"type": "text", "text": "x"}, {"type": "text", "text": "x", "synthetic": True}
    partes = [  # (mensagem, sessão, dados da parte)
        ("m2", "ses_pessoa", texto), ("m4", "ses_pessoa", texto), ("m6", "ses_pessoa", texto),
        ("m7", "ses_pessoa", {"type": "tool", "tool": "question"}), ("m8", "ses_pessoa", sintetico),
        ("m9", "ses_pessoa", texto), ("m10", "ses_pessoa", texto), ("m11", "ses_filha", texto), ("m12", "ses_outro", texto),
    ]
    con.executemany("INSERT INTO part VALUES (?, ?, ?, ?, ?)",
                    [(f"p{m}", m, s, 1, json.dumps(d)) for m, s, d in partes])
    con.commit()
    con.close()


def git(repo, *args, quando=None):
    """Roda o git num repositorio de fixture, sem hook nem assinatura e com data de commit fixa."""
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    if quando:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = quando
    subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
                   cwd=repo, env=env, check=True, capture_output=True)


def dia(dias):
    """O dia UTC de `dias` atras: os commits da fixture saem ao meio-dia UTC, entao nao ha virada."""
    return dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=dias)


def commitar(repo, dias, assunto, arquivo):
    with open(os.path.join(repo, arquivo), "a") as f:
        f.write(assunto + "\n")
    git(repo, "add", arquivo)
    git(repo, "commit", "-q", "-m", assunto, quando=f"{dia(dias).isoformat()}T12:00:00+0000")


def repo_git(pasta, commits):
    os.makedirs(pasta)
    git(pasta, "init", "-q")
    for dias, assunto, arquivo in commits:
        commitar(pasta, dias, assunto, arquivo)
    return os.path.realpath(pasta)


def retrabalho_em(pasta, desde="0000-00-00", ate="9999-99-99", tarefas=None, modulo=None):
    """retrabalho() no cwd `pasta`, porque ele le o git de onde o medidor roda."""
    antes = os.getcwd()
    os.chdir(pasta)
    try:
        return (modulo or medidor).retrabalho(desde, ate=ate, tarefas=tarefas)
    finally:
        os.chdir(antes)


def executar(home, raiz, *args, env=None):
    return subprocess.run([sys.executable, MEDIDOR, *args], cwd=raiz, env={**os.environ, "HOME": home, **(env or {})},
                          capture_output=True, text=True)


def rodar(home, raiz, *args):
    return executar(home, raiz, *args).stdout


casos = []


def carregar(caminho=MEDIDOR):
    import importlib.util
    spec = importlib.util.spec_from_file_location("medidor", caminho)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


medidor = carregar()


def preco_sonnet():
    return medidor.preco("claude-sonnet-5-5") == (2, 10, 0.10)


def preco_haiku():
    return medidor.preco("claude-haiku-5-5") == (0.10, 0.50, 0.01)


def gravacao(cc, cc1h):
    """US$ de gravação de uma chamada do sonnet-5-5 sem leitura, entrada nem saída. None se o
    medidor não separa por TTL: o caso falha pelo nome, em vez de derrubar o harness."""
    d = medidor.novo("x")
    try:
        medidor.contar(d, "claude-sonnet-5-5", 0, cc, 0, 0, "s", False, cc1h=cc1h)
    except TypeError:
        return None
    return d.get("comp", {}).get("gravacao")


def saida_de(*chamadas):
    """A linha SAIDA e as métricas do resumir() para chamadas (saída, é de subagente) do sonnet-5-5,
    sem passar por transcript: serve para o que a linha omite quando falta a principal ou o subagente."""
    d = medidor.novo("x")
    for out, sub in chamadas:
        medidor.contar(d, "claude-sonnet-5-5", 1000, 0, 0, out, "s", sub)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        metricas = medidor.resumir("T", d, None)
    return next((l for l in buf.getvalue().splitlines() if l.startswith("SAIDA")), ""), metricas


def perto(valor, esperado):
    return valor is not None and abs(valor - esperado) < 1e-9


def ler_json(caminho):
    with open(caminho) as f:
        return json.load(f)


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


conferir("sonnet-5-5 sai a 2/10 com leitura 0,10", medidor.preco("claude-sonnet-5-5") == (2, 10, 0.10))
conferir("snapshot datado e contexto [1m] saem pelo ID exato do opus-5-5",
         medidor.preco("claude-opus-5-5-20261001") == (4, 20, 0.20)
         and medidor.preco("claude-opus-5-5[1m]") == (4, 20, 0.20))
conferir("modelo fora da tabela nao cai no vizinho", medidor.preco("claude-opus-5-6") is None)
conferir("haiku-5-5 com prompt acima de 100k paga a faixa de cima",
         medidor.preco("claude-haiku-5-5", prompt=150000) == (0.50, 2.50, 0.05))
conferir("haiku-5-5 com prompt de ate 100k paga a faixa de baixo",
         medidor.preco("claude-haiku-5-5", prompt=100000) == (0.10, 0.50, 0.01))
with contextlib.redirect_stderr(io.StringIO()):
    modelos_ausentes, _ = medidor.carregar_precos(os.path.join("nao-existe", "precos.json"))
conferir("precos.json ausente: nenhum modelo, so SEM PRECO", modelos_ausentes == {})


with tempfile.TemporaryDirectory() as tmp:
    home = os.path.join(tmp, "home")
    raiz = os.path.realpath(os.path.join(tmp, "projeto"))
    os.makedirs(raiz)
    montar(home, raiz)
    claude, _, opencode = rodar(home, raiz).partition("== OPENCODE")
    linhas = claude.splitlines()
    sem_preco = next((l for l in linhas if l.startswith("SEM PRECO")), "")
    conferir("uma chamada por resposta, com o subagente", "chamadas de API: 4 |" in claude)
    conferir("custo pelo último usage de cada resposta", "custo equivalente: US$ 2.79" in claude)
    conferir("delegação pelo transcript do subagente", "(1/4), meta 50%" in claude)
    conferir("subagente listado pelo tipo do meta.json",
             any(l.startswith("AGENTE") and "navegador" in l for l in linhas))
    conferir("sonnet-5-5 tem preço", preco_sonnet())
    conferir("haiku-5-5 tem preço", preco_haiku())
    conferir("lote conta ferramentas por resposta", "LOTE 66.7%" in claude)
    conferir("modelo sem preço listado", "claude-desconhecido-9 (1 chamadas)" in sem_preco)
    conferir("snapshot datado paga o preço do modelo", "claude-haiku" not in sem_preco
             and any(l.startswith("MODELO") and "claude-haiku-4-5-20251001" in l for l in linhas))
    conferir("mensagem sintética fora da conta", "<synthetic>" not in claude)
    r_dia = executar(home, raiz, "--por-dia", env={"TZ": "UTC"})
    por_dia = json.loads(r_dia.stdout)
    somas = {}
    for c in por_dia["custos"]:
        chave = (c["assistente"], c["dia"])
        somas[chave] = somas.get(chave, 0) + c["custo"]
    conferir("--por-dia é uma linha de JSON, sem o relatório, e sai 0 mesmo com modelo sem preço",
             r_dia.returncode == 0 and r_dia.stdout.count("\n") == 1)
    conferir("--por-dia soma, por dia e assistente, o total do relatório",
             {k: round(v, 2) for k, v in somas.items()} == {("claude", "2026-09-01"): 2.79,
                                                            ("opencode", "1970-01-01"): 0.6})
    conferir("--por-dia lista o modelo sem preço e deixa a mensagem sintética fora",
             por_dia["semPreco"] == ["claude-desconhecido-9"]
             and all(c["modelo"] != "<synthetic>" for c in por_dia["custos"]))
    conferir("composição do custo, com a gravação sem TTL a 1,25x",
             "COMPOSICAO DO CUSTO leitura de cache 22.6% | gravacao de cache 17.9% | entrada 2.3% | saida 57.3%"
             in claude)
    conferir("saída média por chamada", "SAIDA media de 27500 tokens por chamada" in claude)
    conferir("saída dividida em principal e subagente, sem o piso quando o gravado vence o escrito",
             next((l for l in linhas if l.startswith("SAIDA")), "")
             == "SAIDA media de 27500 tokens por chamada | principal 23333 | subagente 40000")
    conferir("preâmbulo por agente, o subagente pelo tipo do meta.json",
             "principal 1110.0k (n=1) | navegador 303.0k (n=1)" in claude)
    conferir("opencode só com as sessões desta raiz", "chamadas de API: 2 |" in opencode and "US$ 0.60" in opencode)
    conferir("opencode: sessão filha é delegação, sem meta", "(1/2), sem meta" in opencode)
    conferir("opencode: só a saída média, que ele não separa em componentes nem em preâmbulo",
             "SAIDA media de 10 tokens por chamada" in opencode and "COMPOSICAO" not in opencode
             and "PREAMBULO" not in opencode)
    conferir("opencode: a mesma divisão em principal e subagente, sem piso, que lá a saída é a final",
             next((l for l in opencode.splitlines() if l.startswith("SAIDA")), "")
             == "SAIDA media de 10 tokens por chamada | principal 10 | subagente 10")
    # Custo por executor no opencode: o build da raiz e o pro da sessão filha, cada um na sua linha; o build de outra raiz fica fora
    custos_agente = sorted((m.group(1), float(m.group(2)))
                           for m in re.finditer(r"^AGENTE\s+(\S+)\s.*US\$\s+([\d.]+)$", opencode, re.M))
    conferir("opencode: custo por executor, build e pro em linha própria, sem o build de outra raiz",
             custos_agente == [("build", 0.5), ("pro", 0.1)])
    conferir("opencode: os executores somam o custo da sessão desta raiz, separado do de outra",
             perto(sum(c for _, c in custos_agente), 0.6) and "US$ 9" not in opencode)
    arquivo = os.path.join(raiz, ".claude", "consumo-baseline.json")
    conferir("sem a opção, a linha de base não nasce", not os.path.exists(arquivo))
    rodar(home, raiz, "--gravar-baseline")
    gravada = open(arquivo).read() if os.path.exists(arquivo) else ""
    conferir("--gravar-baseline grava", gravada)
    rt = json.loads(gravada)["runtimes"] if gravada else {}
    conferir("linha de base guarda saída média, preâmbulo e composição do custo",
             rt.get("claude", {}).get("saida_media") == 27500 and rt.get("claude", {}).get("preambulo") == 1_110_000
             and rt.get("claude", {}).get("pct_gravacao") == 17.9)
    conferir("linha de base do opencode guarda a saída, sem preâmbulo nem composição",
             rt.get("opencode", {}).get("saida_media") == 10
             and not {"preambulo", "pct_gravacao"} & set(rt.get("opencode", {})))
    conferir("linha de base guarda a saída da principal nos dois runtimes",
             rt.get("claude", {}).get("saida_principal") == 23333 and rt.get("opencode", {}).get("saida_principal") == 10)
    conferir("com linha de base, compara sem regravar",
             "DELTA contra a linha de base" in rodar(home, raiz) and open(arquivo).read() == gravada)

    # Janela de 7 dias: sessão aberta antes dela, gravação dividida em TTL de 5 min e de 1 h
    home2 = os.path.join(tmp, "home2")
    raiz2 = os.path.realpath(os.path.join(tmp, "janela"))
    os.makedirs(os.path.join(raiz2, ".claude"))
    montar_janela(home2, raiz2)
    arquivo2 = os.path.join(raiz2, ".claude", "consumo-baseline.json")
    with open(arquivo2, "w") as f:  # gravada antes das métricas novas: só as quatro primeiras
        json.dump({"data": "2026-09-28", "periodo_dias": 7, "contagem": 2, "runtimes": {"claude": {
            "media": 100_000, "pct_acima": 10.0, "pct_lote": 50.0, "pct_delegacao": 20.0}}}, f)
    r = executar(home2, raiz2, "--dias", "7")
    janela = r.stdout
    delta_antigo = next((l for l in janela.splitlines() if l.startswith("DELTA")), "")
    conferir("--dias roda sem erro contra linha de base antiga", r.returncode == 0 and "Traceback" not in r.stderr)
    conferir("--dias deixa fora a chamada de 30 dias atrás e não repete o id", "chamadas de API: 6 |" in janela)
    conferir("gravação de 1 h paga 2x no custo equivalente", "custo equivalente: US$ 0.90" in janela)
    conferir("composição do custo com a gravação dividida por TTL",
             "COMPOSICAO DO CUSTO leitura de cache 11.1% | gravacao de cache 44.4% | entrada 11.1% | saida 33.3%"
             in janela)
    conferir("saída média pelo último usage de cada resposta", "SAIDA media de 5000 tokens por chamada" in janela)
    conferir("preâmbulo mediano por agente, sem a sessão aberta antes da janela",
             "PREAMBULO mediano da 1a chamada de cada transcript: principal 60.0k (n=2) | pleno 25.0k (n=2)" in janela)
    conferir("linha de base antiga compara só o que tem",
             "contexto medio 100k -> " in delta_antigo
             and not any(k in delta_antigo for k in ("saida media", "saida principal", "preambulo", "custo em")))
    executar(home2, raiz2, "--dias", "7", "--gravar-baseline")
    novas = ler_json(arquivo2)["runtimes"]["claude"]
    conferir("--gravar-baseline com --dias guarda as métricas novas",
             novas.get("saida_media") == 5000 and novas.get("preambulo") == 60_000
             and novas.get("pct_gravacao") == 44.4)
    delta_novo = next((l for l in rodar(home2, raiz2, "--dias", "7").splitlines() if l.startswith("DELTA")), "")
    conferir("delta compara as métricas novas quando as duas pontas as têm",
             "saida media 5000 -> 5000 (+0%)" in delta_novo and "preambulo principal 60.0k -> 60.0k (+0%)" in delta_novo)
    velhas = {"media": 1000, "pct_acima": 1.0, "pct_lote": 1.0, "pct_delegacao": 1.0}
    conferir("delta pula a métrica que só a linha de base tem",
             "preambulo" not in medidor.delta({**velhas, "preambulo": 5000}, velhas))
    conferir("delta pula a métrica que só a medição de agora tem",
             "saida media" not in medidor.delta(velhas, {**velhas, "saida_media": 9}))

    # Saída pelo conteúdo escrito: o usage de subagente é o parcial do streaming, e o da principal o final
    home3 = os.path.join(tmp, "home3")
    raiz3 = os.path.realpath(os.path.join(tmp, "saida"))
    os.makedirs(raiz3)
    montar_saida(home3, raiz3)
    saida = rodar(home3, raiz3)
    linha_saida = next((l for l in saida.splitlines() if l.startswith("SAIDA")), "")
    conferir("subagente com usage parcial conta o escrito, sem repetir o bloco, e a linha SAIDA traz o piso",
             "| subagente 20000 | piso em 1 respostas: usage gravado abaixo do escrito, sem o raciocinio" in linha_saida)
    conferir("o escrito entra no custo: leitura US$ 0,03 mais 100k de saída a US$ 10", "custo equivalente: US$ 1.03" in saida)
    conferir("principal com saída gravada acima do escrito fica com o gravado, e não conta no piso",
             "| principal 40000 |" in linha_saida and "piso em 1 respostas" in linha_saida)
    conferir("a linha SAIDA divide a média em principal e subagente",
             linha_saida.startswith("SAIDA media de 33333 tokens por chamada | principal 40000 | subagente 20000 |"))
    sem_sub, _ = saida_de((500, False), (700, False))
    sem_principal, metricas_sub = saida_de((500, True))
    conferir("linha SAIDA sem subagente omite a parte do subagente",
             sem_sub == "SAIDA media de 600 tokens por chamada | principal 600")
    conferir("linha SAIDA sem principal omite a parte da principal, e a métrica da principal não existe",
             sem_principal == "SAIDA media de 500 tokens por chamada | subagente 500"
             and "saida_principal" not in metricas_sub)
    arquivo3 = os.path.join(raiz3, ".claude", "consumo-baseline.json")
    rodar(home3, raiz3, "--gravar-baseline")
    base3 = ler_json(arquivo3) if os.path.exists(arquivo3) else {"runtimes": {"claude": {}}}
    conferir("--gravar-baseline guarda a saída da principal, separada da média",
             base3["runtimes"]["claude"].get("saida_principal") == 40000
             and base3["runtimes"]["claude"].get("saida_media") == 33333)
    base3["runtimes"]["claude"]["saida_principal"] = 20000
    with open(arquivo3, "w") as f:
        json.dump(base3, f)
    delta3 = next((l for l in rodar(home3, raiz3).splitlines() if l.startswith("DELTA")), "")
    conferir("delta mostra a saída principal logo depois da saída média",
             "saida media 33333 -> 33333 (+0%) | saida principal 20000 -> 40000 (+100%)" in delta3)

    conferir("gravação de 5 min paga 1,25x o input", perto(gravacao(1_000_000, 0), 2.5))
    conferir("gravação de 1 h paga 2x e o resto 1,25x", perto(gravacao(1_000_000, 400_000), 3.1))
    conferir("detalhe de 1 h maior que o gravado não vira custo negativo", perto(gravacao(100_000, 900_000), 0.4))

    # Linhas novas do resumir: chamadas, custo por chamada e % de erros
    d = medidor.novo("x")
    for _ in range(2):
        medidor.contar(d, "claude-sonnet-5-5", 1_000_000, 0, 0, 0, "s", False)
    d["erros"]["Bash"] += 1
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        m_novas = medidor.resumir("T", d, None)
        vazio = medidor.resumir("T", medidor.novo("x"), None)
    conferir("resumir devolve chamadas, custo por chamada e % de erros",
             m_novas.get("chamadas") == 2 and perto(m_novas.get("custo_chamada"), 0.1) and m_novas.get("pct_erros") == 50.0)
    conferir("resumir sem chamada não quebra", vazio is None)

    # A cabeça do comando Bash: sem cd, sem variável de ambiente, e só o primeiro token
    conferir("cabeça tira cd e variável de ambiente", medidor.cabeca("cd x && FOO=1 npm test") == "npm test")
    conferir("cabeça tira cd entre aspas, variável entre aspas e vários prefixos",
             medidor.cabeca('cd "a b" && A=1 B="2 3" git status') == "git status")
    conferir("cabeça de comando simples, vazio ou sem texto",
             medidor.cabeca("  ls -la") == "ls" and medidor.cabeca("") == "?" and medidor.cabeca(None) == "?"
             and medidor.cabeca("FOO=1") == "?")

    # Erro repetido no transcript conta uma vez, e a linha traz o Bash por cabeça de comando
    home4 = os.path.join(tmp, "home4")
    raiz4 = os.path.realpath(os.path.join(tmp, "erros"))
    os.makedirs(raiz4)
    montar_erros(home4, raiz4)
    erros = rodar(home4, raiz4)
    linha_erros = next((l for l in erros.splitlines() if l.startswith("ERROS")), "")
    conferir("erro repetido no transcript conta uma vez", linha_erros.startswith("ERROS 4,"))
    conferir("erros do Bash por cabeça do comando, com o subcomando e sem o resto dele",
             linha_erros.endswith("| Bash, saida diferente de zero: npm test 1, git status 1")
             and "secreto" not in erros and "FOO" not in erros)
    linha_falha = next((l for l in erros.splitlines() if l.startswith("  falha real")), "")
    conferir("falha real por ferramenta e por agente, o Bash junto das outras", all(t in linha_falha for t in ("Bash 2", "Artifact 1", "Read 1", "principal 3", "levantamento 1")))

    # O api-request-blob repete o historico da requisicao sem timestamp: nao entra em janela nenhuma
    home6 = os.path.join(tmp, "home6")
    raiz6 = os.path.realpath(os.path.join(tmp, "blob"))
    os.makedirs(raiz6)
    pasta6 = os.path.join(home6, ".claude", "projects", raiz6.replace("/", "-"))
    os.makedirs(pasta6)
    antigos = [{"type": "assistant", "message": {"role": "assistant", "content": [
                   {"type": "tool_use", "id": "tb1", "name": "Bash", "input": {"command": "grep x"}}]}},
               {"type": "user", "message": {"role": "user", "content": [
                   {"type": "tool_result", "tool_use_id": "tb1", "is_error": True, "content": "falhou"}]}}]
    with open(os.path.join(pasta6, "dddddddd-0000-0000-0000-000000000000.jsonl"), "w") as f:
        f.write(linha("g1", "claude-sonnet-5-5", uso(1000, 0, 0, 10), {"type": "text", "text": "x"}, ts=agora()) + "\n")
        for o in antigos:
            f.write(json.dumps({**o, "type": "api-request-blob", "hash": "h", "sessionId": "s"}) + "\n")
    conferir("api-request-blob sem timestamp nao conta erro na janela",
             "ERROS" not in rodar(home6, raiz6, "--dias", "3"))

    # Retrabalho num repositório git: fix que toca arquivo de feat dos 14 dias anteriores conta
    os.environ["GIT_CEILING_DIRECTORIES"] = tmp  # um tmp dentro de um repositório não vira o repositório do caso
    repo = repo_git(os.path.join(tmp, "repo"), [
        (40, "feat(a): a", "a.txt"), (30, "feat: b", "b.txt"),
        (29, "fix(a): conta, 11 dias depois do feat", "a.txt"),
        (20, "fix(a): não conta, 20 dias depois do feat", "a.txt"),
        (19, "fix: não conta, arquivo sem feat", "c.txt"),
        (18, "chore: fora da conta", "x.txt"),
        (10, "refactor(d)!: d", "d.txt"),
        (5, "fix(d): conta, refactor 5 dias antes", "d.txt")])
    conferir("retrabalho: o fix sobre arquivo de feat ou refactor recente conta, o resto não",
             retrabalho_em(repo) == (28.6, 2, 7))
    conferir("retrabalho: o feat de antes da janela, a até 14 dias do fix, entra",
             retrabalho_em(repo, dia(29).isoformat()) == (40.0, 2, 5))
    so_fix = repo_git(os.path.join(tmp, "so_fix"), [(3, "fix: sem feat antes", "c.txt")])
    conferir("retrabalho: fix sem feat anterior não conta", retrabalho_em(so_fix) == (0.0, 0, 1))
    fora = os.path.join(tmp, "fora_do_git")
    os.makedirs(fora)
    vazio_git = os.path.join(tmp, "sem_commit")
    os.makedirs(vazio_git)
    git(vazio_git, "init", "-q")
    conferir("retrabalho: fora de git ou sem commit dá None",
             retrabalho_em(fora) is None and retrabalho_em(vazio_git) is None)
    conferir("QUALIDADE some fora de git", "QUALIDADE" not in rodar(home4, fora))

    # O bloco, a linha de base e o delta, no cwd que é um repositório git
    montar_saida(home5 := os.path.join(tmp, "home5"), repo)
    bloco = rodar(home5, repo)
    conferir("bloco QUALIDADE depois dos runtimes, com o retrabalho",
             "== QUALIDADE (git, mesma janela)\nRETRABALHO 28.6% (2/7)" in bloco
             and bloco.index("== OPENCODE") < bloco.index("== QUALIDADE"))
    arquivo5 = os.path.join(repo, ".claude", "consumo-baseline.json")
    os.makedirs(os.path.dirname(arquivo5), exist_ok=True)
    with open(arquivo5, "w") as f:  # base antiga: sem "git" e sem as chaves novas
        json.dump({"data": "2026-09-28", "periodo_dias": None, "contagem": 2, "runtimes": {"claude": {"media": 100_000}}}, f)
    r5 = executar(home5, repo)
    conferir("base antiga sem as chaves novas compara o que tem, sem erro",
             r5.returncode == 0 and "Traceback" not in r5.stderr and "contexto medio 100k -> " in r5.stdout
             and "custo por chamada" not in r5.stdout and "retrabalho" not in r5.stdout.partition("== QUALIDADE")[2])
    rodar(home5, repo, "--gravar-baseline")
    gravada5 = ler_json(arquivo5)
    conferir("--gravar-baseline guarda o retrabalho ao lado dos runtimes, com as métricas novas",
             gravada5.get("git") == {"pct_retrabalho": 28.6, "custo_entrega": 0.1471}
             and gravada5["runtimes"]["claude"].get("chamadas") == 3
             and gravada5["runtimes"]["claude"].get("pct_erros") == 0.0)
    conferir("delta do retrabalho dentro do bloco QUALIDADE",
             "retrabalho 28.6% -> 28.6%" in rodar(home5, repo).partition("== QUALIDADE")[2])
    conferir("delta do custo por chamada com variação relativa, e dos pontos sem ela",
             "custo por chamada US$ 0.100 -> US$ 0.200 (+100%)" in medidor.delta({"custo_chamada": 0.1}, {"custo_chamada": 0.2})
             and "erros 1.0% -> 3.0%" in medidor.delta({"pct_erros": 1.0}, {"pct_erros": 3.0})
             and "retrabalho 10.0% -> 20.0%" in medidor.delta({"pct_retrabalho": 10.0}, {"pct_retrabalho": 20.0})
             and "(" not in medidor.delta({"pct_retrabalho": 10.0}, {"pct_retrabalho": 20.0}))

    # O retrabalho da sessão: só os commits das tarefas que ela commitou. O git log tem um fix de outra
    # tarefa (T-202) sobre arquivo do feat da sessão (T-101): no log inteiro conta, na sessão não.
    repo_s = repo_git(os.path.join(tmp, "repo_sessao"), [
        (30, "feat(a): a, T-101", "a.txt"), (29, "fix(a): volta ao a, T-101", "a.txt"),
        (28, "fix(a): volta ao a, T-202", "a.txt"), (27, "feat(b): b, T-202", "b.txt")])
    sessao_t = {"T-101"}
    conferir("retrabalho da sessão: só as tarefas dela",
             retrabalho_em(repo_s) == (50.0, 2, 4) and retrabalho_em(repo_s, tarefas=sessao_t) == (50.0, 1, 2)
             and retrabalho_em(repo_s, tarefas={"T-202"}) == (0.0, 0, 2) and retrabalho_em(repo_s, tarefas=set()) is None)
    home_s = os.path.join(tmp, "home_sessao")
    commit_t = lambda mid, msg: linha(mid, "claude-sonnet-5-5", uso(1000, 0, 100, 10),
                                      {"type": "tool_use", "id": "t" + mid, "name": "Bash",
                                       "input": {"command": f'git commit -m "{msg}"'}}, ts=agora(1))
    sessao_em(home_s, repo_s, "7", [commit_t("m1", "feat(a): a, T-101"), commit_t("m2", "fix(a): volta ao a, T-101"),
                                    linha("m3", "claude-sonnet-5-5", uso(1000, 0, 100, 10),
                                          {"type": "text", "text": "a T-202 não é desta sessão"}, ts=agora(1))])
    saida_s = rodar(home_s, repo_s, "--sessao", "77777777")
    retrabalhos = [l for l in saida_s.splitlines() if l.startswith("RETRABALHO")]
    conferir("--sessao imprime a linha RETRABALHO só das tarefas da sessão",
             len(retrabalhos) == 1 and retrabalhos[0].startswith("RETRABALHO 50.0% (1/2):")
             and "CUSTO POR ENTREGA" not in saida_s and "DELTA" not in saida_s.partition("== QUALIDADE")[2]
             and not [l for l in rodar(home_s, repo_s, "--sessao", "88888888").splitlines() if l.startswith("RETRABALHO")])
    # A mutação: o filtro some e o medidor volta a contar o git log inteiro; o caso de cima tem de pegar
    filtro = "        commits = [c for c in commits if c[4] & tarefas]\n"
    fonte = open(MEDIDOR, encoding="utf-8").read()
    mutante = os.path.join(tmp, "medir-consumo-mutante.py")
    with open(mutante, "w", encoding="utf-8") as f:
        f.write(fonte.replace(filtro, "        pass\n"))
    conferir("mutação: o retrabalho da sessão conta o git log inteiro",
             fonte.count(filtro) == 1
             and retrabalho_em(repo_s, tarefas=sessao_t, modulo=carregar(mutante)) == (50.0, 2, 4)
             and retrabalho_em(repo_s, tarefas=sessao_t, modulo=carregar(mutante)) != retrabalho_em(repo_s, tarefas=sessao_t))

    # T-2108: com a mensagem neutra a tarefa não está no texto do commit, e o retrabalho da sessão a lê do
    # mapa local (<git-common-dir>/prumo/mapa, uma linha `T-NNN<TAB><sha>` por commit)
    def neutro(pasta, commits, mapa=True):
        """Repo de commits sem tarefa no texto, com git.mensagem neutra; mapa True liga os shas pela ordem
        (T-101 aos 2 primeiros, T-202 aos 2 últimos), um dict grava o que ele disser, False não grava."""
        repo_n = repo_git(pasta, commits)
        os.makedirs(os.path.join(repo_n, "spec", "_fontes"))
        with open(os.path.join(repo_n, "spec", "_fontes", "kit.json"), "w") as f:
            json.dump({"git": {"mensagem": "neutra"}}, f)
        shas = subprocess.run(["git", "log", "--reverse", "--format=%H"], cwd=repo_n, capture_output=True,
                              text=True).stdout.split()
        if mapa:
            ligacao = mapa if isinstance(mapa, dict) else {"T-101": shas[:2], "T-202": shas[2:]}
            os.makedirs(os.path.join(repo_n, ".git", "prumo"))
            with open(os.path.join(repo_n, ".git", "prumo", "mapa"), "w") as f:
                f.writelines(f"{t}\t{sha}\n" for t, lista in ligacao.items() for sha in lista)
        return repo_n

    sem_tarefa = [(30, "feat(a): a", "a.txt"), (29, "fix(a): volta ao a", "a.txt"),
                  (28, "fix(a): volta ao a de outra", "a.txt"), (27, "feat(b): b", "b.txt")]
    repo_n = neutro(os.path.join(tmp, "repo_neutro"), sem_tarefa)
    conferir("mensagem neutra: o retrabalho da sessão conta os commits pelo mapa, igual ao da mensagem kit",
             retrabalho_em(repo_n) == (50.0, 2, 4) and retrabalho_em(repo_n, tarefas=sessao_t) == (50.0, 1, 2)
             and retrabalho_em(repo_n, tarefas={"T-202"}) == (0.0, 0, 2))
    home_n = os.path.join(tmp, "home_neutro")
    commit_n = lambda mid, msg: linha(mid, "claude-sonnet-5-5", uso(1000, 0, 100, 10),
                                      {"type": "tool_use", "id": "t" + mid, "name": "Bash",
                                       "input": {"command": f'PRUMO_TAREFA=T-101 git commit -m "{msg}"'}}, ts=agora(1))
    sessao_em(home_n, repo_n, "7", [commit_n("m1", "feat(a): a"), commit_n("m2", "fix(a): volta ao a")])
    linhas_n = [l for l in rodar(home_n, repo_n, "--sessao", "77777777").splitlines() if l.startswith("RETRABALHO")]
    conferir("mensagem neutra: --sessao imprime o RETRABALHO dos commits do mapa",
             len(linhas_n) == 1 and linhas_n[0].startswith("RETRABALHO 50.0% (1/2):"))
    # sem mapa, ou com mapa sem entrada das tarefas da sessão: "não medido" com o motivo, nunca zero
    sem_mapa = neutro(os.path.join(tmp, "repo_neutro_sem_mapa"), sem_tarefa, mapa=False)
    sessao_em(home_sm := os.path.join(tmp, "home_sem_mapa"), sem_mapa, "7", [commit_n("m1", "feat(a): a")])
    saida_sm = rodar(home_sm, sem_mapa, "--sessao", "77777777")
    conferir("mensagem neutra sem mapa: a linha diz não medido, com o motivo, em vez de zerar",
             "RETRABALHO não medido: mensagem neutra e sem mapa local de tarefas" in saida_sm
             and "RETRABALHO 0" not in saida_sm and retrabalho_em(sem_mapa, tarefas=sessao_t) is None)
    sem_entrada = neutro(os.path.join(tmp, "repo_neutro_sem_entrada"), sem_tarefa, mapa={"T-999": ["0" * 40]})
    sessao_em(home_se := os.path.join(tmp, "home_sem_entrada"), sem_entrada, "7", [commit_n("m1", "feat(a): a")])
    saida_se = rodar(home_se, sem_entrada, "--sessao", "77777777")
    conferir("mensagem neutra com mapa sem entrada das tarefas da sessão: não medido, com o motivo",
             "RETRABALHO não medido: mensagem neutra e sem entrada no mapa local das tarefas da sessao (T-101)" in saida_se
             and "RETRABALHO 0" not in saida_se)
    # mensagem kit: o mapa não se lê, o resultado é o de hoje; neutra com a tarefa no texto: as duas fontes somam
    kit_com_mapa = neutro(os.path.join(tmp, "repo_kit_com_mapa"), sem_tarefa)
    with open(os.path.join(kit_com_mapa, "spec", "_fontes", "kit.json"), "w") as f:
        json.dump({"git": {"mensagem": "kit"}}, f)
    sessao_em(home_kc := os.path.join(tmp, "home_kit_mapa"), kit_com_mapa, "7", [commit_n("m1", "feat(a): a")])
    saida_kc = rodar(home_kc, kit_com_mapa, "--sessao", "77777777")
    conferir("mensagem kit: o mapa é ignorado, sem linha de não medido e sem commit contado",
             retrabalho_em(kit_com_mapa, tarefas=sessao_t) is None and "não medido" not in saida_kc
             and not [l for l in saida_kc.splitlines() if l.startswith("RETRABALHO")])
    misto = neutro(os.path.join(tmp, "repo_neutro_misto"), [(30, "feat(a): a, T-101", "a.txt"),
                   (29, "fix(a): volta ao a", "a.txt")], mapa=False)
    shas_m = subprocess.run(["git", "log", "--reverse", "--format=%H"], cwd=misto, capture_output=True,
                            text=True).stdout.split()
    os.makedirs(os.path.join(misto, ".git", "prumo"))
    with open(os.path.join(misto, ".git", "prumo", "mapa"), "w") as f:
        f.write(f"T-101\t{shas_m[1]}\n")
    conferir("mensagem neutra: a tarefa do texto e a do mapa somam (o mapa completa, não substitui)",
             retrabalho_em(misto, tarefas=sessao_t) == (50.0, 1, 2))
    # A mutação: o mapa deixa de entrar no historico() e o caso do mapa tem de falhar
    soma = "                tarefas |= por_sha.get(sha.strip(), set())\n"
    fonte_m = open(MEDIDOR, encoding="utf-8").read()
    mutante_m = os.path.join(tmp, "medir-consumo-sem-mapa.py")
    with open(mutante_m, "w", encoding="utf-8") as f:
        f.write(fonte_m.replace(soma, "                pass\n"))
    sem_o_mapa = carregar(mutante_m)
    conferir("mutação: o mapa ignorado deixa o retrabalho da sessão sem os commits",
             fonte_m.count(soma) == 1 and retrabalho_em(repo_n, tarefas=sessao_t, modulo=sem_o_mapa) is None
             and retrabalho_em(repo_n, tarefas=sessao_t) == (50.0, 1, 2))

    # T-2305: o mapa do ambiente (docs/plans/mapa-tarefas.tsv, na raiz, lido sem git) soma ao local. Noutra
    # máquina, sem o local, o retrabalho sai pelo arquivo do ambiente; a tarefa sem entrada nos dois segue não medida.
    def mapa_ambiente(pasta, ligacao):
        """Grava o mapa publicado no ambiente, no formato do local (T-NNN<TAB>sha), na raiz de `pasta`."""
        os.makedirs(os.path.join(pasta, "docs", "plans"))
        with open(os.path.join(pasta, "docs", "plans", "mapa-tarefas.tsv"), "w") as f:
            f.writelines(f"{t}\t{sha}\n" for t, lista in ligacao.items() for sha in lista)

    def shas_do_repo(pasta):
        return subprocess.run(["git", "log", "--reverse", "--format=%H"], cwd=pasta, capture_output=True,
                              text=True).stdout.split()

    def ler_mapa_em(pasta):
        antes = os.getcwd()
        os.chdir(pasta)
        try:
            return medidor.ler_mapa()
        finally:
            os.chdir(antes)

    so_amb = neutro(os.path.join(tmp, "repo_so_ambiente"), sem_tarefa, mapa=False)
    shas_a = shas_do_repo(so_amb)
    mapa_ambiente(so_amb, {"T-101": shas_a[:2], "T-202": shas_a[2:]})
    home_amb = os.path.join(tmp, "home_so_ambiente")
    sessao_em(home_amb, so_amb, "7", [commit_n("m1", "feat(a): a"), commit_n("m2", "fix(a): volta ao a")])
    saida_amb = rodar(home_amb, so_amb, "--sessao", "77777777")
    conferir("mapa do ambiente sem o local: o retrabalho da sessão sai pelo arquivo do ambiente",
             retrabalho_em(so_amb, tarefas=sessao_t) == (50.0, 1, 2) and "RETRABALHO 50.0% (1/2):" in saida_amb)
    # os dois mapas com a mesma linha: cada sha uma vez, com a tarefa uma vez (o mapa completa, não duplica)
    ambos = neutro(os.path.join(tmp, "repo_ambos_mapas"), sem_tarefa)
    shas_b = shas_do_repo(ambos)
    mapa_ambiente(ambos, {"T-101": shas_b[:2], "T-202": shas_b[2:]})
    conferir("os dois mapas com a mesma linha: cada sha entra uma vez, com a tarefa uma vez",
             ler_mapa_em(ambos) == {**{s: {"T-101"} for s in shas_b[:2]}, **{s: {"T-202"} for s in shas_b[2:]}}
             and retrabalho_em(ambos, tarefas=sessao_t) == (50.0, 1, 2))
    # cada mapa com um dos dois shas da tarefa: a união acha os dois, sem perder a linha de nenhum
    partido = neutro(os.path.join(tmp, "repo_mapas_partidos"), sem_tarefa, mapa=False)
    shas_p = shas_do_repo(partido)
    os.makedirs(os.path.join(partido, ".git", "prumo"))
    with open(os.path.join(partido, ".git", "prumo", "mapa"), "w") as f:
        f.write(f"T-101\t{shas_p[0]}\n")
    mapa_ambiente(partido, {"T-101": shas_p[1:2]})
    conferir("o local e o do ambiente se somam: o sha de cada um entra, sem perder a linha do outro",
             retrabalho_em(partido, tarefas=sessao_t) == (50.0, 1, 2))
    # sem entrada em nenhum dos dois: não medido, com o motivo, nunca zero
    sem_nos_dois = neutro(os.path.join(tmp, "repo_sem_entrada_nos_dois"), sem_tarefa, mapa=False)
    mapa_ambiente(sem_nos_dois, {"T-999": ["0" * 40]})
    home_sn = os.path.join(tmp, "home_sem_entrada_nos_dois")
    sessao_em(home_sn, sem_nos_dois, "7", [commit_n("m1", "feat(a): a")])
    saida_sn = rodar(home_sn, sem_nos_dois, "--sessao", "77777777")
    conferir("tarefa sem entrada nos dois mapas: não medida, com o motivo, nunca zero",
             "RETRABALHO não medido: mensagem neutra e sem entrada no mapa local das tarefas da sessao (T-101)" in saida_sn
             and "RETRABALHO 0" not in saida_sn and retrabalho_em(sem_nos_dois, tarefas=sessao_t) is None)
    # o caminho do mapa do ambiente é o do ContratoAmbiente; sem o contrato.py (teste copiado ao projeto), pula
    contrato = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "instalador", "ambiente", "contrato.py")
    if os.path.exists(contrato):
        conferir("o caminho do mapa do ambiente é o do ContratoAmbiente (instalador/ambiente/contrato.py)",
                 medidor.MAPA_AMBIENTE == carregar(contrato).ContratoAmbiente.MAPA_TAREFAS)
    else:
        print("pulado: instalador/ambiente/contrato.py ausente, o caminho do mapa do ambiente não foi conferido")
    # A mutação: o mapa do ambiente deixa de ser lido, e o caso só dele tem de falhar
    lista = "    for caminho in (caminho_mapa(), caminho_mapa_ambiente()):\n"
    fonte_a = open(MEDIDOR, encoding="utf-8").read()
    mutante_a = os.path.join(tmp, "medir-consumo-sem-mapa-ambiente.py")
    with open(mutante_a, "w", encoding="utf-8") as f:
        f.write(fonte_a.replace(lista, "    for caminho in (caminho_mapa(),):\n"))
    conferir("mutação: sem o mapa do ambiente, o caso só dele não acha o retrabalho",
             fonte_a.count(lista) == 1 and retrabalho_em(so_amb, tarefas=sessao_t, modulo=carregar(mutante_a)) is None
             and retrabalho_em(so_amb, tarefas=sessao_t) == (50.0, 1, 2))


    # O git novo (o 2.56 do CI) escreve o fuso zero do %cI como "Z", que o fromisoformat só aceita do
    # Python 3.11 em diante: a saída vem pronta, porque o git desta máquina pode escrever "+00:00"
    run_real = medidor.subprocess.run
    medidor.subprocess.run = lambda args, **_: subprocess.CompletedProcess(args, 0, (
        "\x1e2026-11-10T12:00:00Z\x1ffix(a): volta\x1f\x1d\n\na.txt\n"
        "\x1e2026-11-09T12:00:00Z\x1ffeat(a): a\x1f\x1d\n\na.txt\n"), "")
    try:
        com_z = medidor.historico("0000-00-00")
    finally:
        medidor.subprocess.run = run_real
    utc = dt.timezone.utc
    conferir("data do git com Z no fuso zero é lida, também no Python 3.8",
             com_z is not None
             and [(c[0], c[1]) for c in com_z] == [(dt.datetime(2026, 11, 9, 12, tzinfo=utc), "feat"),
                                                    (dt.datetime(2026, 11, 10, 12, tzinfo=utc), "fix")]
             and medidor.retrabalho("0000-00-00", com_z) == (50.0, 1, 2))


    # A série: o retrabalho da janela de mesmo tamanho que termina no commit do kit, ao lado do atual
    serie = repo_git(os.path.join(tmp, "serie"), [
        (40, "feat(a): a", "a.txt"), (35, "fix(a): conta, antes do kit", "a.txt"),
        (30, "fix: não conta, arquivo sem feat", "z.txt")])
    commitar(serie, 20, "chore: o kit", "k.txt")
    git(serie, "tag", "kit")
    for dias_, assunto_, arquivo_ in ((10, "feat(d): d", "d.txt"), (8, "fix(d): conta, depois do kit", "d.txt"),
                                      (7, "fix(d): conta de novo", "d.txt"), (4, "fix: não conta", "y.txt")):
        commitar(serie, dias_, assunto_, arquivo_)
    conferir("retrabalho com teto: só o que o commit tem antes de `ate` entra em b",
             retrabalho_em(serie, dia(45).isoformat(), dia(20).isoformat()) == (33.3, 1, 3)
             and retrabalho_em(serie, dia(20).isoformat()) == (50.0, 2, 4))
    antes_ = os.getcwd()
    os.chdir(serie)
    try:
        do_kit = medidor.retrabalho_antes_do_kit(25, "kit")
        sem_ref = medidor.retrabalho_antes_do_kit(25, "naoexiste")
        sem_janela = medidor.retrabalho_antes_do_kit(None, "kit")
    finally:
        os.chdir(antes_)
    conferir("antes do kit: janela de mesmo tamanho que termina no dia do commit, com as datas",
             do_kit == (33.3, 1, 3, dia(45).isoformat(), dia(20).isoformat()))
    conferir("antes do kit: ref inexistente ou sem janela dá None", sem_ref is None and sem_janela is None)
    com_serie = rodar(home4, serie, "--dias", "25", "--kit", "kit").partition("== QUALIDADE")[2]
    conferir("bloco QUALIDADE imprime o retrabalho de antes do kit, e a razão só se a janela começa no kit",
             "RETRABALHO antes do kit 33.3% (1/3): 25 dias" in com_serie and "janela atual" not in com_serie)
    razao = rodar(home4, serie, "--dias", "19", "--kit", "kit").partition("== QUALIDADE")[2]
    conferir("razão da janela atual sobre a de antes, com a janela começando no dia do kit",
             "RETRABALHO 50.0% (2/4)" in razao and "antes do kit 50.0% (1/2): 19 dias" in razao and "janela atual 1.0x" in razao)
    conferir("sem --dias não há linha de antes do kit",
             "antes do kit" not in rodar(home4, serie, "--kit", "kit"))
    conferir("sem o commit do kit no repositório a linha some e o resto do bloco fica",
             "antes do kit" not in rodar(home4, serie, "--dias", "25").partition("== QUALIDADE")[2]
             and "RETRABALHO " in rodar(home4, serie, "--dias", "25"))
    # A fixture de transcript é de 01/09: a janela que a alcança, em dias, para haver runtime a gravar
    cobre = (dt.date.today() - dt.date(2026, 9, 1)).days + 1
    montar_saida(home8 := os.path.join(tmp, "home8"), serie)
    rodar(home8, serie, "--dias", str(cobre), "--kit", "kit", "--gravar-baseline")
    gravada8 = ler_json(os.path.join(serie, ".claude", "consumo-baseline.json"))
    conferir("--gravar-baseline guarda o retrabalho de antes do kit ao lado do atual",
             gravada8["git"].get("pct_retrabalho") == 42.9 and gravada8["git"].get("pct_retrabalho_antes") == 33.3)
    base_velha = rodar(home8, serie, "--dias", str(cobre))
    conferir("base gravada sem o campo novo continua comparando, sem erro",
             "retrabalho 42.9% -> 42.9%" in base_velha and "Traceback" not in base_velha)

    # O commit da série também pode vir do arquivo do projeto, e --kit vence o arquivo
    os.makedirs(os.path.join(serie, ".claude"), exist_ok=True)
    with open(os.path.join(serie, ".claude", "consumo-kit"), "w") as f:
        f.write("kit\n")
    do_arquivo = rodar(home4, serie, "--dias", "25").partition("== QUALIDADE")[2]
    conferir("o commit da série lido de .claude/consumo-kit quando não há --kit",
             "RETRABALHO antes do kit 33.3% (1/3): 25 dias" in do_arquivo)
    conferir("--kit vence o arquivo, e ref inexistente tira a linha",
             "antes do kit" not in rodar(home4, serie, "--dias", "25", "--kit", "naoexiste").partition("== QUALIDADE")[2])
    # CUSTO POR ENTREGA: o custo do Claude Code da janela dividido pelos commits feat, fix ou refactor
    entrega = "CUSTO POR ENTREGA US$ 0.15 (US$ 1.03 no Claude Code / 7 commits feat, fix ou refactor) | por chamada US$ 0.343"
    conferir("custo por entrega: custo da janela sobre os commits, ao lado do custo por chamada, no bloco QUALIDADE",
             entrega in bloco.partition("== QUALIDADE")[2])
    conferir("--gravar-baseline guarda o custo por entrega junto do retrabalho", gravada5["git"].get("custo_entrega") == 0.1471)
    conferir("delta do custo por entrega, com variação relativa",
             "custo por entrega US$ 0.15 -> US$ 0.15 (+0%)" in rodar(home5, repo).partition("== QUALIDADE")[2]
             and "custo por entrega US$ 0.10 -> US$ 0.20 (+100%)"
             in medidor.delta({"custo_entrega": 0.1}, {"custo_entrega": 0.2}))
    sem_commit = repo_git(os.path.join(tmp, "sem_entrega"), [(3, "chore: nada que entregue", "x.txt")])
    montar_saida(home7 := os.path.join(tmp, "home7"), sem_commit)
    sem_entrega = rodar(home7, sem_commit)
    conferir("sem commit feat, fix ou refactor na janela, diz que não houve entrega, sem retrabalho",
             "CUSTO POR ENTREGA sem entrega na janela: nenhum commit feat, fix ou refactor (US$ 1.03 no Claude Code)"
             in sem_entrega and "RETRABALHO" not in sem_entrega)
    conferir("fora de git não há custo por entrega", "CUSTO POR ENTREGA" not in rodar(home5, fora))
    os.environ.pop("GIT_CEILING_DIRECTORIES")

    # A cabeça leva o subcomando só quando a 2a palavra é nome simples de uma ferramenta de subcomando
    conferir("cabeça com subcomando: git, npm, php artisan, docker, gh",
             medidor.cabeca("git grep -n x src") == "git grep" and medidor.cabeca("npm run build --x") == "npm run"
             and medidor.cabeca("php artisan migrate") == "php artisan" and medidor.cabeca("docker compose up -d") == "docker compose"
             and medidor.cabeca("gh pr view 3") == "gh pr" and medidor.cabeca("git cherry-pick abc") == "git cherry-pick")
    conferir("cabeça sem a 2a palavra quando ela é flag, caminho, texto ou fora da lista",
             medidor.cabeca("git -C /srv/x status") == "git" and medidor.cabeca("git ./x") == "git"
             and medidor.cabeca("git Grep") == "git" and medidor.cabeca('git "log"') == "git"
             and medidor.cabeca("php script.php") == "php" and medidor.cabeca("php -r x") == "php"
             and medidor.cabeca("cat arquivo") == "cat" and medidor.cabeca("python3 script.py") == "python3"
             and medidor.cabeca("npm") == "npm" and medidor.cabeca("npm x=1") == "npm")
    conferir("cabeça só com o nome do executável, e sintaxe de shell vira ?",
             medidor.cabeca("./vendor/bin/pest --filter X") == "pest" and medidor.cabeca("/usr/bin/git log") == "git log"
             and medidor.cabeca("&& ls") == "?" and medidor.cabeca("$(pwd) x") == "?")

    # LOTE e SAIDA por agente: a principal e cada tipo de subagente
    linha_lote = next((l for l in linhas if l.startswith("LOTE")), "")
    conferir("LOTE com a quebra por agente, sem mexer no agregado",
             linha_lote.startswith("LOTE 66.7%") and linha_lote.endswith("| principal 50.0% (n=2) | navegador 100.0% (n=1)"))
    conferir("SAIDA por agente: principal e o tipo do subagente, com as chamadas",
             "SAIDA por agente: principal 23333 (n=3) | navegador 40000 (n=1)" in claude)
    conferir("opencode: SAIDA por agente pelos agentes dele, sem LOTE por agente",
             "SAIDA por agente: build 10 (n=1) | pro 10 (n=1)" in opencode
             and not next((l for l in opencode.splitlines() if l.startswith("LOTE")), "").count("|"))
    um = medidor.novo("x")
    for out in (500, 700):
        medidor.contar(um, "claude-sonnet-5-5", 1000, 0, 0, out, "s", False)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        medidor.resumir("T", um, None)
    conferir("um agente só: sem linha de SAIDA por agente nem LOTE por agente", "SAIDA por agente" not in buf.getvalue())

    # GRAVACAO e RACIOCINIO, com os campos que a versão atual do Claude Code grava
    home8 = os.path.join(tmp, "home8")
    raiz8 = os.path.realpath(os.path.join(tmp, "gravacao"))
    os.makedirs(os.path.join(raiz8, ".claude"))
    montar_gravacao(home8, raiz8)
    g8 = rodar(home8, raiz8, "--dias", "7")
    l_grav = next((l for l in g8.splitlines() if l.startswith("GRAVACAO principal")), "")
    l_causa = next((l for l in g8.splitlines() if l.startswith("GRAVACAO regravacao")), "")
    l_rac = next((l for l in g8.splitlines() if l.startswith("RACIOCINIO")), "")
    conferir("gravação: início, incremento e regravação da principal, que somam a gravação do custo",
             "custo equivalente: US$ 0.98" in g8 and "inicio US$ 0.20 (20.4%)" in l_grav
             and "incremento US$ 0.11 (" in l_grav and "regravacao US$ 0.58 (" in l_grav and "||" not in l_grav)
    # g1 a g4 gravam a 1 h: 155k dos 265k da janela (x0 fica fora dela)
    conferir("gravação: a fatia de tokens gravada com TTL de 1 h, no fim do grupo",
             l_grav.endswith("| TTL de 1 h em 58.5% dos tokens"))
    conferir("iteração que não é da resposta (advisor) avisa que ficou fora da conta, sem mudar o custo",
             "USO FORA DA CONTA (iteracao que nao e da resposta, como a do advisor): advisor_message (1)" in g8
             and "custo equivalente: US$ 0.98" in g8)
    conferir("regravação por causa: compactação pelo marcador, pausa acima do TTL de 1 h e de 5 min, retomada e desconhecida",
             "compactacao US$ 0.05 (5.1%, 1 chamadas)" in l_causa and "pausa US$ 0.34 (35.0%, 2 chamadas)" in l_causa
             and "retomada US$ 0.15 (15.3%, 1 chamadas)" in l_causa and "desconhecida US$ 0.04 (4.1%, 1 chamadas)" in l_causa
             and "deduzida" not in l_causa)
    conferir("raciocínio da principal por esforço: chamadas, mUS$ por chamada e US$",
             l_rac.startswith("RACIOCINIO da principal US$ 0.07 (7.2%)")
             and "xhigh 4 chamadas, 5.0 mUS$ por chamada, US$ 0.02" in l_rac
             and "| high 2 chamadas, 15.0 mUS$ por chamada, US$ 0.03" in l_rac
             and "| max 2 chamadas, 10.0 mUS$ por chamada, US$ 0.02" in l_rac and "sem esforco" not in l_rac)
    rodar(home8, raiz8, "--dias", "7", "--gravar-baseline")
    m8 = ler_json(os.path.join(raiz8, ".claude", "consumo-baseline.json"))["runtimes"]["claude"]
    conferir("linha de base guarda raciocínio, regravação por causa e compactações",
             m8.get("pct_raciocinio") == 7.2 and m8.get("pct_regravacao") == 59.6 and m8.get("pct_regrav_pausa") == 35.0
             and m8.get("pct_regrav_compactacao") == 5.1 and m8.get("compactacoes") == 1
             and m8.get("pct_1h_principal") == 58.5 and "pct_1h_subagentes" not in m8)
    conferir("delta compara raciocínio, regravação e compactações quando as duas pontas têm",
             "raciocinio 7.2% -> 7.2%" in medidor.delta(m8, m8) and "compactacoes 1 -> 1 (+0%)" in medidor.delta(m8, m8)
             and "regravacao por pausa 35.0% -> 35.0%" in medidor.delta(m8, m8)
             and "gravacao a 1 h na principal 58.5% -> 58.5%" in medidor.delta(m8, m8))

    # Campo ausente numa versão do Claude Code: a heurística responde, e nada quebra
    home9 = os.path.join(tmp, "home9")
    raiz9 = os.path.realpath(os.path.join(tmp, "sem_campos"))
    os.makedirs(raiz9)
    montar_sem_campos(home9, raiz9)
    r9 = executar(home9, raiz9)
    l_causa9 = next((l for l in r9.stdout.splitlines() if l.startswith("GRAVACAO regravacao")), "")
    l_rac9 = next((l for l in r9.stdout.splitlines() if l.startswith("RACIOCINIO")), "")
    conferir("sem effort, isCompactSummary, cache_creation nem timestamp: roda sem erro",
             r9.returncode == 0 and "Traceback" not in r9.stderr and "chamadas de API: 6 |" in r9.stdout)
    conferir("sem effort: o rótulo é 'sem esforco', com todas as chamadas da principal",
             "sem esforco 6 chamadas, 1.0 mUS$ por chamada, US$ 0.01" in l_rac9)
    conferir("sem isCompactSummary: o contexto que encolheu é compactação deduzida",
             "compactacao (deduzida) US$ 0.05 (" in l_causa9 and "| compactacao US$" not in l_causa9)
    conferir("sem timestamp: a regravação não vira pausa, vai para sem horario",
             "sem horario US$ 0.05 (" in l_causa9)
    conferir("sem o detalhe de TTL: o de 5 min vale, e 10 min de intervalo já é pausa",
             "pausa US$ 0.15 (" in l_causa9)
    rodar(home9, raiz9, "--gravar-baseline")
    conferir("a compactação deduzida entra na contagem de compactações",
             ler_json(os.path.join(raiz9, ".claude", "consumo-baseline.json"))["runtimes"]["claude"].get("compactacoes") == 1)

    # As cinco causas da regravação, a taxa de acerto e a recomendação de TTL
    home12 = os.path.join(tmp, "home12")
    raiz12 = os.path.realpath(os.path.join(tmp, "causas"))
    os.makedirs(os.path.join(raiz12, ".claude"))
    montar_causas(home12, raiz12)
    g12 = rodar(home12, raiz12, "--dias", "7")
    l_c12 = next((l for l in g12.splitlines() if l.startswith("GRAVACAO regravacao")), "")
    l_taxa = next((l for l in g12.splitlines() if l.startswith("TAXA DE ACERTO do cache")), "")
    l_ev = next((l for l in g12.splitlines() if l.startswith("REGRAVACOES inteiras")), "")
    l_ttl_principal = next((l for l in g12.splitlines() if l.startswith("TTL recomendado principal")), "")
    conferir("cinco causas: pausa, troca de modelo, troca de versão, compactação pelo marcador e desconhecida",
             all(f"{c} US$" in l_c12 for c in ("pausa", "troca de modelo", "troca de versao", "compactacao", "desconhecida"))
             and "outra" not in l_c12)
    # principal: 80k lidos de 412k (80k + 332k gravados); subagentes: 21k de 33k
    conferir("taxa de acerto por balde: leitura / (leitura + gravação + entrada), principal e subagentes",
             "principal 19.4% (n=8)" in l_taxa and "subagentes 63.6% (n=3)" in l_taxa)
    conferir("amostra de 8 chamadas da principal, mesmo com 19,4%, não alerta", "ALERTA" not in l_taxa)
    for nome_t, leitura_t, grav_t, alerta_t in (("baixa", 1_000, 99_000, True), ("alta", 100_000, 100, False)):
        h_t = os.path.join(tmp, "home-taxa-" + nome_t)
        r_t = os.path.realpath(os.path.join(tmp, "taxa-" + nome_t))
        os.makedirs(r_t)
        montar_taxa(h_t, r_t, "8", 100, leitura_t, grav_t)
        l_t = next((l for l in rodar(h_t, r_t, "--dias", "7").splitlines() if l.startswith("TAXA DE ACERTO do cache")), "")
        conferir(f"100 chamadas da principal com taxa {nome_t}: " + ("alerta com o piso" if alerta_t else "sem alerta"),
                 ("ALERTA: a principal esta abaixo do piso de 90%" in l_t) == alerta_t and "(n=100)" in l_t)
    conferir("regravação inteira listada com a causa e o que a prova: o intervalo, o modelo, a versão",
             "principal" in l_ev and "pausa (20 min, TTL de 5 min)" in l_ev
             and "troca de modelo (claude-sonnet-5-5 -> claude-opus-5-5)" in l_ev
             and "troca de versao (2.1.0 -> 2.1.1)" in l_ev and "compactacao" in l_ev and "desconhecida" in l_ev
             and l_ev.startswith("REGRAVACOES inteiras 5,"))
    conferir("a sobra pequena e a retomada: só a pequena fica fora das regravações inteiras",
             "pequena" not in l_ev and "retomada" in next(
                 (l for l in g8.splitlines() if l.startswith("REGRAVACOES inteiras")), ""))
    conferir("TTL: uma pausa de 5 a 60 min em 8 turnos, abaixo do limite de 1,6 x C / n, recomenda 1 h",
             l_ttl_principal.startswith("TTL recomendado principal: 1 h (pausas de 5 a 60 min: 1 em 8 turnos"))
    rodar(home12, raiz12, "--dias", "7", "--gravar-baseline")
    m12 = ler_json(os.path.join(raiz12, ".claude", "consumo-baseline.json"))["runtimes"]["claude"]
    conferir("linha de base guarda a taxa de acerto dos dois baldes, e o delta a compara",
             m12.get("acerto_principal") == 19.4 and m12.get("acerto_subagentes") == 63.6
             and "taxa de acerto da principal 19.4% -> 19.4%" in medidor.delta(m12, m12))
    saidas_tipo = {}
    for nome_t, agentes in (("dois", (("etapa", 100, 6, True), ("pleno", 101, 1, False))),
                            ("poucos", (("etapa", 99, 6, False), (None, 120, 6, False)))):
        h_t = os.path.join(tmp, "home-tipo-" + nome_t)
        r_t = os.path.realpath(os.path.join(tmp, "tipo-" + nome_t))
        os.makedirs(r_t)
        montar_ttl_tipos(h_t, r_t, agentes)
        saidas_tipo[nome_t] = rodar(h_t, r_t, "--dias", "7")
    ls = [l for l in saidas_tipo["dois"].splitlines() if l.startswith("TTL recomendado")]
    conferir("TTL por tipo: etapa 1 h, pleno 5 min, com o em uso",
             len(ls) == 2 and ls[0].startswith("TTL recomendado pleno: 5 min")
             and ls[0].endswith("em uso: 1 h em 0% da gravação") and ls[1].startswith("TTL recomendado etapa: 1 h")
             and ls[1].endswith("em uso: 1 h em 100% da gravação"))
    conferir("TTL: a linha que somava os subagentes saiu", "TTL recomendado subagentes" not in saidas_tipo["dois"] + g12)
    conferir("TTL por tipo: 99 turnos ou sem tipo, nenhuma linha", "TTL recomendado" not in saidas_tipo["poucos"])
    home13 = os.path.join(tmp, "home13")
    raiz13 = os.path.realpath(os.path.join(tmp, "ttl_curto"))
    os.makedirs(raiz13)
    montar_ttl_curto(home13, raiz13)
    g13 = rodar(home13, raiz13, "--dias", "7")
    conferir("sem pausa de 5 a 60 min (e o transcript sem horário não conta pausa), o TTL é de 5 min, sem alerta",
             "TTL recomendado principal: 5 min (nenhuma pausa de 5 a 60 min em 6 turnos" in g13 and "ALERTA" not in g13)
    ini_t = dt.datetime(2026, 9, 1, 12, 0, tzinfo=dt.timezone.utc)
    conferir("pausa vence a troca de modelo que veio junto: o cache expirou de qualquer jeito",
             medidor.dividir_gravacao(0, 20_000, 60_000, (60_000, ini_t, 5, "m1", "2.0"), False, False,
                                      ini_t + dt.timedelta(minutes=6), "m2", "2.1")[3] == "pausa"
             and medidor.dividir_gravacao(0, 20_000, 60_000, (60_000, ini_t, 5, "m1", "2.0"), False, False,
                                          ini_t + dt.timedelta(minutes=4), "m2", "2.1")[3] == "troca de modelo")
    conferir("modelo ou versão ausente numa ponta não é troca",
             medidor.dividir_gravacao(0, 20_000, 60_000, (60_000, None, 5, "m", None), False, False, None, None, "2.1")[3]
             == "sem horario"
             and medidor.dividir_gravacao(0, 20_000, 60_000, (60_000, None, 5, "m", "2.0"), False, False, None, "m", "2.1")[3]
             == "troca de versao")

    # ERROS por classe, pelo toolDenialKind e, sem ele, pelo texto
    home10 = os.path.join(tmp, "home10")
    raiz10 = os.path.realpath(os.path.join(tmp, "classes"))
    os.makedirs(os.path.join(raiz10, ".claude"))
    montar_classes(home10, raiz10)
    c10 = rodar(home10, raiz10)
    l_erros = next((l for l in c10.splitlines() if l.startswith("ERROS")), "")
    conferir("ERROS por classe: negação do ambiente e do usuário pelo toolDenialKind, falha pelo is_error",
             l_erros.startswith("ERROS 10,")
             and "| negacao do ambiente 3 | negacao do usuario 3 | saida diferente de zero 4 | por ferramenta: Bash 9, Read 1" in l_erros)
    conferir("sem toolDenialKind, o texto separa a negação (has been denied) e a recusa do usuário",
             "negacao do ambiente 3" in l_erros and "Bash, negacao do usuario: npm run 1, cat 1, ls 1" in l_erros)
    conferir("Bash por classe, com o subcomando onde a ferramenta tem",
             "Bash, negacao do ambiente: git grep 1, php artisan 1" in l_erros
             and "Bash, saida diferente de zero: docker compose 1, git 1, pest 1, python3 1" in l_erros)
    l_falha = next((l for l in c10.splitlines() if l.startswith("  falha real")), "")
    conferir("falha real fica só com a saída diferente de zero; negação não entra", l_falha == "  falha real por ferramenta: Bash 4 | por agente: principal 4")
    conferir("a cabeça nunca expõe argumento, caminho nem flag",
             not any(t in c10 for t in ("segredo", "secreto", "Secreto", "abc", "migrate", "script.py", "arquivo", "--", "/home")))
    rodar(home10, raiz10, "--gravar-baseline")
    m10 = ler_json(os.path.join(raiz10, ".claude", "consumo-baseline.json"))["runtimes"]["claude"]
    conferir("linha de base guarda a qualidade (usuário e falha) separada do atrito do ambiente",
             m10.get("pct_qualidade") == 70.0 and m10.get("pct_ambiente") == 30.0 and m10.get("pct_erros") == 100.0)
    conferir("delta de qualidade e de atrito quando as duas pontas têm",
             "erros de qualidade 70.0% -> 70.0%" in medidor.delta(m10, m10)
             and "negacoes do ambiente 30.0% -> 30.0%" in medidor.delta(m10, m10))

    # Ocupacao por agente e por cabeca do Bash: sublinhas depois das linhas por ferramenta
    home11 = os.path.join(tmp, "home11")
    raiz11 = os.path.realpath(os.path.join(tmp, "ocupacao"))
    os.makedirs(raiz11)
    montar_ocupacao(home11, raiz11)
    c11 = rodar(home11, raiz11)
    bloco = c11[c11.index("O QUE OCUPA"):]
    l_ag = next((l for l in bloco.splitlines() if l.startswith("  por agente:")), "")
    l_bash = next((l for l in bloco.splitlines() if l.startswith("  Bash por cabeca:")), "")
    conferir("ocupação por agente: cada agente com o que o seu contexto carregou, principal na frente",
             l_ag.startswith("  por agente: principal 42k ") and "| mecanico 20k " in l_ag)
    conferir("ocupação por agente não mistura: o ls do mecanico não entra na principal, e vice-versa",
             l_ag.count("principal") == 1 and l_ag.count("mecanico") == 1 and "subagente" not in l_ag)
    conferir("Bash por cabeça pula o cd e corta no pipe, e agrupa o resultado e o comando juntos",
             l_bash.startswith("  Bash por cabeca: git status 40k ") and "| ls 20k " in l_bash and "| cat 2k " in l_bash
             and "grep" not in l_bash and "cd" not in l_bash)
    # A soma confere no dicionario, nao no texto arredondado: e o indicador do parecer que pediu os recortes
    dir_antes, medidor.DIR = medidor.DIR, os.path.join(home11, ".claude", "projects", raiz11.replace("/", "-"))
    antigo_antes, medidor.DIR_ANTIGO = medidor.DIR_ANTIGO, medidor.DIR
    try:
        d11 = medidor.medir_claude("0000-00-00")
    finally:
        medidor.DIR, medidor.DIR_ANTIGO = dir_antes, antigo_antes
    total11 = sum(d11["ocupacao"].values())
    bash11 = d11["ocupacao"]["comando:Bash"] + d11["ocupacao"]["resultado:Bash"]
    conferir("por agente soma o total das linhas por ferramenta; Bash por cabeça soma o comando e o resultado do Bash",
             total11 > 0 and abs(sum(d11["ocup_agente"].values()) - total11) < 1e-9 * total11
             and abs(sum(d11["ocup_bash"].values()) - bash11) < 1e-9 * total11)
    # CONTEXTO por agente: media, p90, transcripts e chamadas por transcript; fecha com o total de chamadas
    l_ctx = next((l for l in c11.splitlines() if l.startswith("CONTEXTO por agente")), "")
    conferir("contexto por agente: principal na frente, cada agente com media, p90, transcripts e chamadas por transcript",
             l_ctx == "CONTEXTO por agente: principal media 1k p90 1k, 1 transcripts, 3.0 chamadas por transcript (n=3)"
             " | levantamento media 1k p90 1k, 1 transcripts, 3.0 chamadas por transcript (n=3)"
             " | mecanico media 1k p90 1k, 1 transcripts, 3.0 chamadas por transcript (n=3)")
    l_res = next((l for l in bloco.splitlines() if l.startswith("  resultado:Bash por agente:")), "")
    conferir("resultado do Bash repartido entre a principal e o subagente, sem misturar",
             l_res.startswith("  resultado:Bash por agente: principal 42k ") and "| mecanico 20k " in l_res
             and "levantamento" not in l_res)
    l_read = next((l for l in bloco.splitlines() if l.startswith("  resultado:Read por agente:")), "")
    conferir("resultado do Read por agente: só o subagente que leu, sem o Bash de ninguém",
             l_read.startswith("  resultado:Read por agente: levantamento 20k ") and "principal" not in l_read
             and "mecanico" not in l_read
             and abs(sum(d11["ocup_res_read"].values()) - d11["ocupacao"]["resultado:Read"]) < 1e-9 * total11)
    conferir("as chamadas por agente fecham com o total, e o resultado do Bash por agente com o resultado:Bash",
             sum(len(v) for v in d11["ctx_agente"].values()) == len(d11["ctx"])
             and abs(sum(d11["ocup_res_bash"].values()) - d11["ocupacao"]["resultado:Bash"]) < 1e-9 * total11)
    conferir("sem transcript de subagente, o contexto por agente tem só a principal",
             "CONTEXTO por agente: principal" in c10 and "mecanico" not in next(
                 (l for l in c10.splitlines() if l.startswith("CONTEXTO por agente")), ""))
    conferir("as linhas por ferramenta continuam antes das sublinhas",
             bloco.index("resultado:Bash") < bloco.index("  por agente:") < bloco.index("  Bash por cabeca:"))
    conferir("sem transcript de subagente, só a principal aparece por agente",
             "  por agente: principal" in c10 and "mecanico" not in c10)
    conferir("envelope fica como cabeça: o argumento dele pode ser nome, e a cabeça nunca expõe argumento",
             medidor.cabeca("sudo -u deploy git log") == "sudo" and medidor.cabeca("sudo --user deploy git log") == "sudo"
             and medidor.cabeca("time -p php artisan test") == "time"
             and medidor.cabeca("command -v composer") == "command")

    # Bash por tamanho: a contagem acima de 15000 e de 5000, por agente, e o teto do dia da medicao
    home12 = os.path.join(tmp, "home12")
    raiz12 = os.path.realpath(os.path.join(tmp, "bash-tamanho"))
    os.makedirs(raiz12)
    montar_bash_tamanho(home12, raiz12)
    sem_teto = {"BASH_MAX_OUTPUT_LENGTH": ""}

    def linha_bash(saida):
        return next((l for l in saida[saida.index("O QUE OCUPA"):].splitlines() if l.startswith("  Bash por tamanho")), "")

    c12 = executar(home12, raiz12, env=sem_teto).stdout
    l12 = linha_bash(c12)
    conferir("Bash por tamanho: principal 1 acima de 15000 e 2 acima de 5000 (de 3), subagente 0 e 1 (de 1), com a parcela",
             "principal 1 acima de 15000 (33%), 2 acima de 5000 (67%), de 3" in l12
             and "| mecanico 0 acima de 15000 (0%), 1 acima de 5000 (100%), de 1" in l12)
    conferir("Bash por tamanho fica na seção O QUE OCUPA O CONTEXTO, sem sublinha de agente que não rodou Bash",
             "  Bash por tamanho" in c12 and c12.index("O QUE OCUPA") < c12.index("  Bash por tamanho")
             and "levantamento" not in l12)
    conferir("sem teto configurado, a linha diz o padrao do Claude Code, rotulado, e nao o 15000",
             "teto padrao do Claude Code, nenhum configurado: 30000" in l12 and "configurado no dia" not in l12)
    conferir("a linha so tem tamanho: o conteudo do resultado nao aparece",
             "SEGREDO" not in c12)
    os.makedirs(os.path.join(raiz12, ".claude"))
    with open(os.path.join(raiz12, ".claude", "settings.json"), "w") as f:
        json.dump({"env": {"BASH_MAX_OUTPUT_LENGTH": "15000"}}, f)
    l12c = linha_bash(executar(home12, raiz12, env=sem_teto).stdout)
    conferir("com o teto no settings do projeto, a linha diz o teto configurado no dia da medicao e de onde veio",
             "teto configurado no dia da medicao: 15000, pelo settings do projeto" in l12c
             and "padrao do Claude Code" not in l12c and "principal 1 acima de 15000 (33%)" in l12c)
    l12e = linha_bash(executar(home12, raiz12, env={"BASH_MAX_OUTPUT_LENGTH": "8000"}).stdout)
    conferir("o ambiente do processo vence o settings do projeto",
             "teto configurado no dia da medicao: 8000, pelo ambiente do processo" in l12e)
    with open(os.path.join(raiz12, ".claude", "settings.json"), "w") as f:
        f.write("{nao e json")
    conferir("settings quebrado ou valor invalido cai no padrao rotulado, sem derrubar o medidor",
             "teto padrao do Claude Code, nenhum configurado: 30000"
             in linha_bash(executar(home12, raiz12, env={"BASH_MAX_OUTPUT_LENGTH": "abc"}).stdout))
    d12 = medidor.novo("x")
    medidor.contar(d12, "claude-sonnet-5-5", 1000, 0, 0, 10, "s", False)
    buf12 = io.StringIO()
    with contextlib.redirect_stdout(buf12):
        medidor.resumir("T", d12, None)
    conferir("sem resultado de Bash na janela, a linha nao sai", "Bash por tamanho" not in buf12.getvalue())

    # Distribuicao por sessao: uma sessao dominante avisa; sessoes equilibradas nao
    for pasta, pesos in (("concentrada", (8, 1, 1)), ("equilibrada", (1, 1, 1))):
        h = os.path.join(tmp, "home-" + pasta)
        r = os.path.realpath(os.path.join(tmp, pasta))
        os.makedirs(r)
        for i, peso in enumerate(pesos):
            sessao_em(h, r, "abc"[i], [linha(f"msg_{pasta}_{i}", "claude-sonnet-5-5", uso(0, 0, 100_000 * peso, 0),
                                             {"type": "text", "text": "ok"})])
        c = rodar(h, r, "--gravar-baseline").partition("== OPENCODE")[0]
        l_ses = next((l for l in c.splitlines() if l.startswith("SESSOES")), "")
        gravada = ler_json(os.path.join(r, ".claude", "consumo-baseline.json")).get("runtimes", {}).get("claude", {})
        if pasta == "concentrada":
            conferir("sessoes: contagem, mediana e a mais cara primeiro, com a fatia do custo e do contexto",
                     l_ses.startswith("SESSOES 3, mediana US$ 0.20 por sessao | mais caras: aaaaaaaa US$ 1.60 (80% do custo,"
                                      " 80% do contexto, 0/0 chamadas de subagente)"))
            conferir("sessao dominante avisa que a medida descreve ela",
                     "CONCENTRADA: a sessao aaaaaaaa responde por 80% do custo e 80% do contexto." in c)
            conferir("linha de base guarda a fatia da maior sessao",
                     gravada.get("pct_maior_sessao") == 80.0 and gravada.get("sessoes") == 3)
        else:
            conferir("sessoes equilibradas nao avisam concentracao", l_ses.startswith("SESSOES 3,") and "CONCENTRADA" not in c)

    # Concentrada so no subagente: o custo se divide, mas uma sessao faz toda a delegacao
    h = os.path.join(tmp, "home-sub")
    r = os.path.realpath(os.path.join(tmp, "subagente"))
    os.makedirs(r)
    for i in range(3):
        sessao_em(h, r, "abc"[i], [linha(f"msg_sub_{i}", "claude-sonnet-5-5", uso(0, 0, 100_000, 0),
                                         {"type": "text", "text": "ok"})])
    pasta = os.path.join(h, ".claude", "projects", r.replace("/", "-"), "a" * 8 + "-0000-0000-0000-000000000000", "subagents")
    os.makedirs(pasta)
    with open(os.path.join(pasta, "agent-x.jsonl"), "w") as f:
        f.write("\n".join(linha(f"msg_sub_a{j}", "claude-haiku-5-5", uso(0, 0, 1000, 0), {"type": "text", "text": "ok"})
                          for j in range(4)) + "\n")
    c = rodar(h, r).partition("== OPENCODE")[0]
    conferir("concentrada so nas chamadas de subagente tambem avisa, pelo eixo que concentra",
             "CONCENTRADA: a sessao aaaaaaaa responde por 100% das chamadas de subagente." in c
             and "% do custo" not in next((l for l in c.splitlines() if "CONCENTRADA" in l), ""))

    # Raiz com "." e "_": a pasta de hoje troca todo caractere que nao e letra nem digito, a antiga so a "/"
    h = os.path.join(tmp, "home-nomes")
    r = os.path.realpath(os.path.join(tmp, "meu.projeto_x"))
    os.makedirs(r)
    for i, nome in enumerate((re.sub(r"[^A-Za-z0-9]", "-", r), r.replace("/", "-"))):
        pasta = os.path.join(h, ".claude", "projects", nome)
        os.makedirs(pasta, exist_ok=True)
        with open(os.path.join(pasta, "ab" * 4 + f"-{i}.jsonl"), "w") as f:
            f.write(linha(f"msg_nomes_{i}", "claude-sonnet-5-5", uso(0, 0, 1000, 0), {"type": "text", "text": "ok"}) + "\n")
    conferir("raiz com ponto e sublinhado: le a pasta de hoje e a antiga", "chamadas de API: 2 |" in rodar(h, r))


# Medição honesta: modelo sem preço entra com custo zero, e a comparação de custo com ele não vale. Sem a
# régua, a base gravada com preço contra a janela sem tabela saía -100%: melhora falsa, e o vigia cego.
conferir("custo comparável quando as duas pontas têm todo preço",
         medidor.custo_incomparavel({"custo": 5.0, "chamadas": 9, "sem_preco": {}},
                                    {"custo": 4.0, "chamadas": 9, "sem_preco": {}}) is None)
conferir("modelo sem preço na janela de agora: não comparável, com quantos modelos",
         medidor.custo_incomparavel({"custo": 5.0, "chamadas": 9}, {"custo": 0.0, "chamadas": 9, "sem_preco": {"m-x": 9}})
         == "custo nao comparavel: 1 modelo sem preco")
conferir("modelos sem preço das duas pontas contam uma vez cada",
         medidor.custo_incomparavel({"custo": 1.0, "chamadas": 9, "sem_preco": {"m-x": 1, "m-y": 2}},
                                    {"custo": 1.0, "chamadas": 9, "sem_preco": {"m-x": 3}})
         == "custo nao comparavel: 2 modelos sem preco")
conferir("base anterior ao campo, com custo zero e chamadas: gravada sem preço",
         medidor.custo_incomparavel({"custo": 0.0, "custo_chamada": 0.0, "chamadas": 9},
                                    {"custo": 3.0, "chamadas": 9, "sem_preco": {}})
         == "custo nao comparavel: linha de base gravada sem preco"
         and medidor.custo_incomparavel({"custo_chamada": 0.0, "chamadas": 9},
                                        {"custo": 3.0, "chamadas": 9, "sem_preco": {}})
         == "custo nao comparavel: linha de base gravada sem preco")
conferir("base anterior ao campo com custo, ou sem custo nem chamadas: nada a dizer",
         medidor.custo_incomparavel({"custo": 2.0, "chamadas": 9}, {"custo": 3.0, "chamadas": 9, "sem_preco": {}}) is None
         and medidor.custo_incomparavel({"custo_chamada": 0.0}, {"custo": 3.0, "chamadas": 9, "sem_preco": {}}) is None
         and medidor.custo_incomparavel({"media": 1000}, {"custo": 3.0, "chamadas": 9, "sem_preco": {}}) is None)
antes_h = {"media": 1000, "custo_chamada": 0.1, "pct_leitura": 50.0, "pct_regravacao": 4.0, "pct_lote": 40.0}
agora_h = {"media": 2000, "custo_chamada": 0.0, "pct_leitura": 80.0, "pct_regravacao": 1.0, "pct_lote": 30.0}
linha_h = medidor.delta(antes_h, agora_h, "custo nao comparavel: 1 modelo sem preco")
conferir("delta não comparável: uma entrada no lugar das métricas de custo, as outras ficam",
         linha_h.count("custo nao comparavel: 1 modelo sem preco") == 1
         and not any(k in linha_h for k in ("custo por chamada", "custo em leitura", "regravacao", "-100%"))
         and linha_h.startswith("contexto medio 1k -> 2k (+100%) | lote 40.0% -> 30.0%"))
conferir("delta não comparável sem métrica de custo nas duas pontas: não menciona o custo",
         "custo" not in medidor.delta({"media": 1000}, {"media": 1000, "custo_chamada": 0.0}, "custo nao comparavel: x"))
conferir("delta comparável segue igual", medidor.delta(antes_h, agora_h) == medidor.delta(antes_h, agora_h, None)
         and "custo por chamada US$ 0.100 -> US$ 0.000 (-100%)" in medidor.delta(antes_h, agora_h))
conferir("toda métrica do DELTA que sai do custo está na lista das que dependem de preço",
         {c for c, *_ in medidor.DELTAS if c.startswith(("custo", "pct_regrav", "pct_raciocinio", "pct_1h"))
          or c in ("compactacoes", "pct_maior_sessao", "pct_leitura", "pct_gravacao", "pct_entrada", "pct_saida")}
         == set(medidor.DEPENDE_DE_PRECO))

with tempfile.TemporaryDirectory() as tmp:
    # D1 de ponta a ponta: o projeto de uma versão anterior, com a base gravada com preço e sem o campo
    # sem_preco, roda sem tabela de preço (o .claude/precos.json que ninguém escreveu).
    home = os.path.join(tmp, "home")
    repo = repo_git(os.path.join(tmp, "honesta"), [(1, "feat: a", "a.txt"), (1, "fix: a", "a.txt")])
    sessao_em(home, repo, "e", [linha(f"msg_h{i}", "claude-sonnet-5-5", uso(1000, 0, 100, 10),
                                      {"type": "text", "text": "ok"}, ts=agora(1)) for i in range(3)])
    sem_tabela = {"PRUMO_PRECOS": os.path.join(tmp, "nao-existe.json")}
    base_arq = os.path.join(repo, ".claude", "consumo-baseline.json")
    rodar(home, repo, "--gravar-baseline")
    gravada = ler_json(base_arq) if os.path.exists(base_arq) else {"runtimes": {"claude": {}}, "git": {}}
    conferir("linha de base nova grava os modelos sem preço, vazio quando todos têm",
             gravada["runtimes"]["claude"].get("sem_preco") == {})
    gravada["runtimes"]["claude"].pop("sem_preco", None)  # a base de antes do campo
    gravada["runtimes"]["claude"].update(custo=73.01, custo_chamada=24.3367)
    gravada.setdefault("git", {})["custo_entrega"] = 36.505
    with open(base_arq, "w") as f:
        json.dump(gravada, f)
    r = executar(home, repo, env=sem_tabela)
    deltas = [l for l in r.stdout.splitlines() if l.startswith("DELTA")]
    conferir("D1: base com preço e janela sem tabela dá custo não comparável, nunca -100%",
             len(deltas) == 2 and all("custo nao comparavel: 1 modelo sem preco" in l for l in deltas)
             and "-100%" not in r.stdout and "custo por chamada" not in deltas[0]
             and "custo por entrega" not in deltas[1])
    conferir("D1: o que não depende de preço continua no DELTA",
             len(deltas) == 2 and "contexto medio" in deltas[0] and "retrabalho" in deltas[1])
    executar(home, repo, "--gravar-baseline", env=sem_tabela)
    conferir("linha de base gravada sem tabela guarda o modelo sem preço",
             ler_json(base_arq)["runtimes"]["claude"].get("sem_preco") == {"claude-sonnet-5-5": 3})
    deltas = [l for l in rodar(home, repo).splitlines() if l.startswith("DELTA")]
    conferir("R2: o preço chega depois, e a base sem preço não vira piora",
             len(deltas) == 2 and all("custo nao comparavel: 1 modelo sem preco" in l for l in deltas)
             and "custo por chamada" not in deltas[0] and "custo por entrega" not in deltas[1])
    antiga = ler_json(base_arq)
    antiga["runtimes"]["claude"].pop("sem_preco", None)
    with open(base_arq, "w") as f:
        json.dump(antiga, f)
    deltas = [l for l in rodar(home, repo).splitlines() if l.startswith("DELTA")]
    conferir("R2: base anterior ao campo, gravada sem preço, também não compara",
             len(deltas) == 2 and all("custo nao comparavel: linha de base gravada sem preco" in l for l in deltas))

    # R5: a cópia sem consumo (de ferramenta que sincroniza sessões) não é chamada, nem na estimativa de
    # quantas chamadas carregam um bloco. O resultado de 72.000 caracteres (20k) fica no contexto de uma
    # chamada só, a "fim"; as duas cópias zeradas no meio não contam.
    home = os.path.join(tmp, "home-r5")
    raiz = os.path.realpath(os.path.join(tmp, "copias"))
    os.makedirs(raiz)

    def zerada(mid):
        return linha(mid, "claude-sonnet-5-5", uso(0, 0, 0, 0), {"type": "text", "text": "copia"})

    sessao_em(home, raiz, "f", [
        linha("c1", "claude-sonnet-5-5", uso(1000, 0, 0, 10),
              {"type": "tool_use", "id": "tc1", "name": "Bash", "input": {"command": "ls"}}),
        resultado("tc1", "r" * 72_000, erro=False), zerada("z1"), zerada("z2"),
        linha("fim", "claude-sonnet-5-5", uso(1000, 0, 0, 10), {"type": "text", "text": "ok"})])
    dir_antes, medidor.DIR = medidor.DIR, os.path.join(home, ".claude", "projects", raiz.replace("/", "-"))
    antigo_antes, medidor.DIR_ANTIGO = medidor.DIR_ANTIGO, medidor.DIR
    try:
        d5 = medidor.medir_claude("0000-00-00")
    finally:
        medidor.DIR, medidor.DIR_ANTIGO = dir_antes, antigo_antes
    conferir("R5: resposta zerada fica fora da estimativa de chamadas restantes",
             len(d5["ctx"]) == 2 and perto(d5["ocupacao"]["resultado:Bash"], 20_000.0))

# A tabela de preço é do agente, e não envelhece: o medidor diz quando ela falta, está sem data ou passou
# da validade, e o aviso-consumo lança a conferência na página do provedor.
with tempfile.TemporaryDirectory() as tmp:
    hoje = dt.date(2026, 12, 2)

    def tabela(nome, dados):
        caminho = os.path.join(tmp, nome)
        with open(caminho, "w") as f:
            f.write(dados if isinstance(dados, str) else json.dumps(dados))
        return caminho

    def em(dias):
        return dict(PRECOS_TESTE, conferido_em=(hoje - dt.timedelta(days=dias)).isoformat())

    sem_data = dict(PRECOS_TESTE)
    sem_data.pop("conferido_em")
    conferir("tabela conferida dentro da validade: em dia",
             medidor.precos_vencidos(tabela("hoje.json", em(0)), hoje) is None
             and medidor.precos_vencidos(tabela("limite.json", em(medidor.PRECOS_VALIDADE)), hoje) is None)
    conferir("tabela conferida além da validade: vencida, com o dia e a idade",
             medidor.precos_vencidos(tabela("velha.json", em(31)), hoje)
             == {"motivo": "vencida", "dia": "2026-11-01", "idade": 31})
    conferir("tabela sem a data da conferência: não se sabe a idade",
             medidor.precos_vencidos(tabela("sem-data.json", sem_data), hoje) == {"motivo": "sem data"}
             and medidor.precos_vencidos(tabela("data-ruim.json", dict(PRECOS_TESTE, conferido_em="ontem")), hoje)
             == {"motivo": "sem data"})
    conferir("tabela que falta, não se lê, está fora do formato ou não tem modelo: ausente",
             all(medidor.precos_vencidos(c, hoje) == {"motivo": "ausente"} for c in (
                 os.path.join(tmp, "nao-existe.json"), tabela("quebrada.json", "{"),
                 tabela("sem-gravacao.json", {"conferido_em": "2026-12-01", "modelos": {"m": {}}}),
                 tabela("sem-modelo.json", dict(PRECOS_TESTE, modelos={})))))
    conferir("o texto do medidor diz o motivo e quem confere",
             medidor.texto_precos({"motivo": "vencida", "dia": "2026-11-01", "idade": 31})
             == "PRECOS tabela conferida em 2026-11-01, ha 31 dias (validade 30): o agente confere de novo na pagina do provedor (skill consumo, secao 0)"
             and medidor.texto_precos({"motivo": "ausente"}).startswith("PRECOS tabela ausente ou sem modelo:"))
    home = os.path.join(tmp, "home")
    raiz = os.path.realpath(os.path.join(tmp, "proj"))
    os.makedirs(raiz)
    sessao_em(home, raiz, "g", [linha("p1", "claude-sonnet-5-5", uso(1000, 0, 0, 10), {"type": "text", "text": "ok"})])
    velha = executar(home, raiz, env={"PRUMO_PRECOS": tabela("velha-e2e.json", dict(PRECOS_TESTE, conferido_em="2020-01-01"))})
    conferir("a saída do medidor abre com a linha PRECOS quando a tabela venceu",
             velha.stdout.startswith("PRECOS tabela conferida em 2020-01-01, ha "))
    conferir("com a tabela em dia, nenhuma linha PRECOS", "PRECOS" not in rodar(home, raiz))

# Retrabalho por executor: a entrega que voltou conta para o degrau que a executou, pela tarefa que o
# commit cita. Sem isso, não havia como saber se o degrau barato piora a qualidade.
with tempfile.TemporaryDirectory() as tmp:
    repo = os.path.realpath(os.path.join(tmp, "grafo"))
    os.makedirs(os.path.join(repo, "spec", "features"))
    git(repo, "init", "-q")
    with open(os.path.join(repo, "spec", "features", "f.md"), "w") as f:
        f.write("## Grafo de execução\n\n### T-001 — A [concluida]\n- escreve: a.txt\n- executor: mecanico\n"
                "- frente: 0\n\n### T-002 — B [concluida]\n- executor: pleno\n- decidir: o formato\n\n"
                "### T-003 — C [pendente]\n- executor: mecanico\n")

    def entrega(dias, assunto, arquivo, corpo=None):
        with open(os.path.join(repo, arquivo), "a") as f:
            f.write(assunto + "\n")
        git(repo, "add", arquivo)
        git(repo, "commit", "-q", "-m", assunto, *(["-m", corpo] if corpo else []),
            quando=f"{dia(dias).isoformat()}T12:00:00+0000")

    entrega(10, "feat: a", "a.txt", "Tarefa T-001.\nSegunda linha do corpo.")
    entrega(9, "feat: b (T-002)", "b.txt")
    entrega(8, "fix: a volta", "a.txt")
    entrega(7, "feat: c", "c.txt")
    entrega(6, "feat: d (T-001, T-002)", "d.txt")
    entrega(5, "refactor: e (T-099)", "e.txt")
    entrega(4, "feat: f (T-003)", "f.txt")
    exe = medidor.executores(repo)
    conferir("o executor de cada tarefa sai do grafo da feature",
             exe == {"T-001": "mecanico", "T-002": "pleno", "T-003": "mecanico"})
    antes = os.getcwd()
    os.chdir(repo)
    try:
        commits = medidor.historico("0000-00-00")
    finally:
        os.chdir(antes)
    conferir("o historico lê a tarefa citada no corpo do commit, e o corpo não vira arquivo",
             commits is not None and commits[0][4] == {"T-001"} and commits[0][3] == {"a.txt"})
    conferir("a entrega que voltou conta para o executor; misto, fora do grafo e sem tarefa à parte",
             medidor.voltas_por_executor(commits, exe) == {"mecanico": (1, 2), "pleno": (0, 1), "misto": (0, 1),
                                                           "fora do grafo": (0, 1), "sem tarefa": (0, 1)})
    home = os.path.join(tmp, "home")
    sessao_em(home, repo, "h", [linha("q1", "claude-sonnet-5-5", uso(1000, 0, 0, 10), {"type": "text", "text": "ok"},
                                      ts=agora(1))])
    saida = rodar(home, repo, "--gravar-baseline")
    linha_exe = next((l for l in saida.splitlines() if l.startswith("RETRABALHO por executor")), "")
    conferir("a linha RETRABALHO por executor, com o n de cada um e a fração de entregas com tarefa",
             "mecanico 50% (1/2)" in linha_exe and "pleno 0% (0/1)" in linha_exe and "sem tarefa 0% (0/1)" in linha_exe
             and linha_exe.endswith("entregas com tarefa citada 83% (5/6)"))
    git_base = ler_json(os.path.join(repo, ".claude", "consumo-baseline.json")).get("git", {})
    conferir("a linha de base guarda a fração com tarefa e a volta de cada degrau do prumo",
             git_base.get("pct_entregas_tarefa") == 83.3 and git_base.get("pct_volta_mecanico") == 50.0
             and git_base.get("pct_volta_pleno") == 0.0 and "pct_volta_misto" not in git_base)
    qualidade = rodar(home, repo).partition("== QUALIDADE")[2]
    conferir("o DELTA do bloco QUALIDADE compara a fração com tarefa e a volta do mecanico",
             "entregas com tarefa citada 83.3% -> 83.3%" in qualidade
             and "entregas do mecanico que voltaram 50.0% -> 50.0%" in qualidade)
    sem_grafo = repo_git(os.path.join(tmp, "sem-grafo"), [(3, "feat: x (T-001)", "x.txt")])
    conferir("projeto sem grafo: sem a linha por executor",
             medidor.executores(sem_grafo) == {} and "RETRABALHO por executor" not in rodar(home, sem_grafo))


# AC-601, cláusula 1: com modelo sem preço a linha do custo diz `sem preço` e o modelo, nunca US$ 0,00
# como se fosse medido, e o código de saída é próprio (3: o 1 é exceção do Python e o 2 é uso errado).
SEM_PRECO_SAIDA = 3
with tempfile.TemporaryDirectory() as tmp:
    home = os.path.join(tmp, "home")
    todos = os.path.realpath(os.path.join(tmp, "so-sem-preco"))
    os.makedirs(todos)
    sessao_em(home, todos, "s", [linha(f"msg_s{i}", "claude-desconhecido-9", uso(1000, 0, 100, 10),
                                       {"type": "text", "text": "ok"}, ts=agora(1)) for i in range(2)])
    sem_tabela = {"PRUMO_PRECOS": os.path.join(tmp, "nao-existe.json")}
    r = executar(home, todos, env=sem_tabela)
    custo_linha = next((l for l in r.stdout.splitlines() if l.startswith("chamadas de API")), "")
    conferir("sem preço: a linha do custo diz `sem preço` e o modelo, sem US$ 0.00 como se fosse medido",
             "custo equivalente: sem preço (claude-desconhecido-9)" in custo_linha and "US$ 0.00" not in custo_linha)
    conferir("sem preço: o código de saída é o próprio, %d" % SEM_PRECO_SAIDA, r.returncode == SEM_PRECO_SAIDA)
    conferir("sem preço: o relatório inteiro sai, com a linha SEM PRECO",
             any(l.startswith("SEM PRECO") for l in r.stdout.splitlines()) and "Traceback" not in r.stderr)
    r = executar(home, todos, "--gravar-baseline", env=sem_tabela)
    conferir("sem preço: a linha de base ainda se grava, e o código continua o próprio",
             r.returncode == SEM_PRECO_SAIDA and os.path.exists(os.path.join(todos, ".claude", "consumo-baseline.json")))
    # Parte dos modelos com preço: o total em US$ é o parcial, dito como tal, e o código avisa igual
    misto = os.path.realpath(os.path.join(tmp, "misto"))
    os.makedirs(misto)
    sessao_em(home, misto, "m", [
        linha("msg_p", "claude-sonnet-5-5", uso(1000, 0, 100, 10), {"type": "text", "text": "ok"}, ts=agora(1)),
        linha("msg_q", "claude-desconhecido-9", uso(1000, 0, 100, 10), {"type": "text", "text": "ok"}, ts=agora(1))])
    r = executar(home, misto)
    custo_linha = next((l for l in r.stdout.splitlines() if l.startswith("chamadas de API")), "")
    conferir("sem preço em parte: o US$ sai como parcial, com o modelo sem preço",
             "custo equivalente: US$ 0.00" in custo_linha and "parcial, sem preço: claude-desconhecido-9" in custo_linha
             and r.returncode == SEM_PRECO_SAIDA)
    # Todos com preço: nada de aviso, código 0
    cheio = os.path.realpath(os.path.join(tmp, "cheio"))
    os.makedirs(cheio)
    sessao_em(home, cheio, "c", [linha("msg_c", "claude-sonnet-5-5", uso(1000, 0, 100, 10),
                                       {"type": "text", "text": "ok"}, ts=agora(1))])
    r = executar(home, cheio)
    custo_linha = next((l for l in r.stdout.splitlines() if l.startswith("chamadas de API")), "")
    conferir("todos com preço: o US$ sem aviso e o código 0",
             "sem preço" not in custo_linha and "parcial" not in custo_linha and r.returncode == 0)

# AC-601, cláusula 2: --sessao mede só a sessão (pelo prefixo do id) e os subagentes dela. O subagente
# aninhado (spawnDepth 2) fica na mesma pasta subagents/ da sessão raiz; um transcript mais fundo, numa
# subpasta, também é da raiz. O que decide é a pasta da sessão, nunca a hora nem o modelo.
with tempfile.TemporaryDirectory() as tmp:
    home = os.path.join(tmp, "home")
    raiz = os.path.realpath(os.path.join(tmp, "duas"))
    os.makedirs(raiz)
    pasta = os.path.join(home, ".claude", "projects", raiz.replace("/", "-"))

    def agente(sessao, nome, mid, tipo, profundidade, sub_pasta=""):
        pasta_sub = os.path.join(pasta, sessao, "subagents", sub_pasta)
        os.makedirs(pasta_sub, exist_ok=True)
        with open(os.path.join(pasta_sub, f"agent-{nome}.jsonl"), "w") as f:
            f.write(linha(mid, "claude-haiku-4-5", uso(2000, 0, 100, 10), {"type": "text", "text": "ok"}, True,
                          ts=agora(1)) + "\n")
        with open(os.path.join(pasta_sub, f"agent-{nome}.meta.json"), "w") as f:
            json.dump({"agentType": tipo, "spawnDepth": profundidade}, f)

    def principal(nome, n):
        sessao_em(home, raiz, nome, [linha(f"msg_{nome}{i}", "claude-sonnet-5-5", uso(1000, 0, 100, 10),
                                           {"type": "text", "text": "ok"}, ts=agora(1)) for i in range(n)])

    sa, sb = "a" * 8 + "-0000-0000-0000-000000000000", "b" * 8 + "-0000-0000-0000-000000000000"
    principal("a", 2)
    agente(sa, "1", "msg_a_s1", "pleno", 1)
    agente(sa, "2", "msg_a_s2", "mecanico", 2)  # o aninhado: chamado pelo pleno, na mesma pasta
    agente(sa, "3", "msg_a_s3", "levantamento", 3, sub_pasta="agent-1")  # mais fundo, em subpasta
    principal("b", 3)
    agente(sb, "9", "msg_b_s9", "pleno", 1)
    todas = rodar(home, raiz)
    conferir("sem --sessao, as duas sessões entram", "chamadas de API: 9 |" in todas)
    r = executar(home, raiz, "--sessao", "aaaaaaaa")
    isolada = r.stdout
    conferir("--sessao mede a principal e os três subagentes, o aninhado e o mais fundo incluídos",
             "chamadas de API: 5 |" in isolada and "(3/5)" in isolada)
    conferir("--sessao deixa a outra sessão de fora",
             "SESSOES 1," in isolada and "bbbbbbbb" not in isolada)
    conferir("--sessao: o subagente aninhado é contado no seu tipo",
             any(l.startswith("AGENTE") and "mecanico" in l for l in isolada.splitlines())
             and any(l.startswith("AGENTE") and "levantamento" in l for l in isolada.splitlines()))
    conferir("--sessao aceita um prefixo curto do id", "chamadas de API: 4 |" in rodar(home, raiz, "--sessao", "bbbb"))
    conferir("--sessao sem sessão com o prefixo: nenhuma chamada, sem erro",
             "nenhuma chamada no periodo" in rodar(home, raiz, "--sessao", "zzzz"))
    conferir("--sessao não traz o bloco QUALIDADE, que é da janela e não da sessão", "QUALIDADE" not in isolada)
    r = executar(home, raiz, "--sessao", "aaaaaaaa", "--gravar-baseline")
    conferir("--sessao com --gravar-baseline recusa (código 2) e não grava a linha de base de uma sessão só",
             r.returncode == 2 and not os.path.exists(os.path.join(raiz, ".claude", "consumo-baseline.json")))
    conferir("--sessao sem o id recusa (código 2)", executar(home, raiz, "--sessao").returncode == 2)
    # opencode: o banco é da máquina, e a sessão filha entra pelo pai
    montar(os.path.join(tmp, "oc"), raiz)
    com_oc = rodar(os.path.join(tmp, "oc"), raiz, "--sessao", "ses_raiz")
    conferir("--sessao filtra também o opencode, pela sessão raiz e as filhas",
             "chamadas de API: 2 |" in com_oc.partition("== OPENCODE")[2]
             and "chamadas de API: 2 |" not in rodar(os.path.join(tmp, "oc"), raiz, "--sessao", "ses_nada").partition("== OPENCODE")[2])


# Caracterização do resumir (T-1909): a saída e o retorno sobre uma transcrição fixa, byte a byte,
# com meta_delegacao verdadeiro e falso. O cálculo e a impressão do resumir se separam sem mudar uma
# letra do que sai; o que sai está gravado abaixo, tirado do código de antes da separação.
BASE_FIXA = dt.datetime(2026, 9, 2, 12, 0, 0, tzinfo=dt.timezone.utc)


def fixo(minutos=0, dias=0):
    """Timestamp fixo, `minutos` e `dias` antes de 2026-09-02T12:00:00Z: a saída não pode depender de hoje."""
    return (BASE_FIXA - dt.timedelta(days=dias, minutes=minutos)).strftime("%Y-%m-%dT%H:%M:%SZ")


def montar_fixo(home, raiz):
    """Fixture da caracterização: os casos de erro, ocupação, saída e classes (horário fixo), mais uma
    gravação com as causas, o raciocínio por esforço, o TTL e as cargas de skill, tudo com horário fixo,
    em dois dias de calendário, e um subagente de cada tipo. Cobre toda linha que o resumir pode imprimir."""
    modelo, vazio = "claude-sonnet-5-5", {"type": "text", "text": ""}
    montar_erros(home, raiz)
    montar(home, raiz)
    montar_classes(home, raiz)
    montar_saida(home, raiz)
    montar_ocupacao(home, raiz)

    def g(mid, u, minutos, esforco, versao=None, mod=modelo, bloco=vazio):
        return linha(mid, mod, u, bloco, ts=fixo(minutos), effort=esforco, versao=versao)

    skill = {"type": "tool_use", "id": "sk1", "name": "Skill", "input": {"skill": "spec"}}
    skill2 = {"type": "tool_use", "id": "sk2", "name": "Skill", "input": {"skill": "etapa"}}
    sessao_em(home, raiz, "1", [
        g("g1", uso(0, 50_000, 0, 1000, cc1h=50_000), 600, "high", "2.1.0"),
        g("g2", dict(uso(50_000, 10_000, 0, 2000, cc1h=10_000), iterations=[
            {"type": "message", "input_tokens": 0}, {"type": "advisor_message", "input_tokens": 9}]), 599, "high", "2.1.0",
          bloco=skill),
        g("g3", uso(50_000, 20_000, 0, 500, cc1h=20_000), 598, "xhigh", "2.1.0"),
        g("g4", uso(0, 75_000, 0, 500, cc1h=75_000), 500, "xhigh", "2.1.0"),
        resumo_compactacao(fixo(499)),
        g("g5", uso(0, 20_000, 0, 500, cc1h=0), 499, "xhigh", "2.1.1"),
        g("g6", uso(20_000, 5_000, 0, 500, cc1h=0), 498, "max", "2.1.1", mod="claude-opus-5-5"),
        g("g7", uso(0, 25_000, 0, 1500, cc1h=0), 480, "max", "2.1.1", mod="claude-opus-5-5"),
        g("g8", uso(25_000, 1_000, 0, 10, cc1h=0), 479, "max", "2.1.1", mod="claude-opus-5-5")])
    sessao_em(home, raiz, "2", [
        linha("x0", modelo, uso(100_000, 0, 1_000, 1), vazio, ts=fixo(dias=30)),
        g("r1", uso(10_000, 60_000, 0, 500, cc1h=0), 300, "xhigh"),
        g("r2", uso(70_000, 1_000, 0, 500, cc1h=0), 299, "xhigh")])
    pasta = os.path.join(home, ".claude", "projects", raiz.replace("/", "-"), "11111111-0000-0000-0000-000000000000", "subagents")
    os.makedirs(pasta)
    with open(os.path.join(pasta, "agent-1.jsonl"), "w") as f:
        f.write("\n".join(linha(mid, "claude-haiku-5-5", u, b, lateral=True, ts=fixo(m))
                          for mid, u, b, m in (("t1", uso(0, 10_000, 0, 10), skill2, 590), ("t2", uso(10_000, 1_000, 0, 10), vazio, 589),
                                               ("t3", uso(11_000, 1_000, 0, 10), vazio, 588))) + "\n")
    with open(os.path.join(pasta, "agent-1.meta.json"), "w") as f:
        json.dump({"agentType": "mecanico"}, f)


def resumir_capturado(titulo, d, dias, *meta):
    """O que o resumir imprime e o que devolve (em repr, que guarda a ordem das chaves)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        metricas = medidor.resumir(titulo, d, dias, *meta)
    return buf.getvalue(), repr(metricas)


def caracterizar():
    """Os casos da caracterização, na ordem em que o esperado os guarda."""
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        home = os.path.join(tmp, "home")
        raiz = os.path.realpath(os.path.join(tmp, "projeto"))
        os.makedirs(raiz)
        montar_fixo(home, raiz)
        antes = (medidor.DIR, medidor.DIR_ANTIGO, medidor.OPENCODE_DB, medidor.RAIZ)
        medidor.DIR = os.path.join(home, ".claude", "projects", raiz.replace("/", "-"))
        medidor.DIR_ANTIGO = medidor.DIR
        medidor.OPENCODE_DB = os.path.join(home, ".local", "share", "opencode", "opencode.db")
        medidor.RAIZ = raiz
        # O teto do Bash vem do ambiente e dos settings: a caracterizacao fixa os dois, para nao depender da maquina
        env_antes = {k: os.environ.get(k) for k in ("HOME", "BASH_MAX_OUTPUT_LENGTH")}
        os.environ["HOME"], os.environ["BASH_MAX_OUTPUT_LENGTH"] = home, ""
        try:
            claude = medidor.medir_claude("0000-00-00")
            opencode = medidor.medir_opencode("0000-00-00")
            out.append(resumir_capturado("CLAUDE CODE", claude, None, True))
            out.append(resumir_capturado("CLAUDE CODE", claude, 7, False))
            out.append(resumir_capturado("OPENCODE", opencode, None, False))
        finally:
            medidor.DIR, medidor.DIR_ANTIGO, medidor.OPENCODE_DB, medidor.RAIZ = antes
            for k, v in env_antes.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
    sem = medidor.novo("x")
    medidor.contar(sem, "claude-desconhecido-9", 1000, 0, 0, 10, "s", False)
    out.append(resumir_capturado("T", sem, 7, True))  # só modelo sem preço: o custo sai como `sem preço`
    out.append(resumir_capturado("T", medidor.novo("x"), 7, False))  # sem chamada: o aviso e o None
    # Doze contextos fora de ordem: ordenados, a mediana (índice 6) é 75k, os vizinhos 60k e 90k, a média 99k,
    # o p90 (índice 10) 180k e o pico 400k. Valores todos distintos, para que trocar um índice pelo vizinho apareça.
    d = medidor.novo("x")
    for ctx in (90_000, 400_000, 10_000, 130_000, 50_000, 180_000, 75_000, 20_000, 110_000, 30_000, 60_000, 40_000):
        medidor.contar(d, "claude-sonnet-5-5", ctx, 0, 0, 10, "s", False)
    out.append(resumir_capturado("T", d, 7, False))
    return out


SAIDA_CLAUDE = """\
== CLAUDE CODE (historico inteiro)
chamadas de API: 44 | contexto lido: 5M | custo equivalente: US$ 4.94 (parcial, sem preço: claude-desconhecido-9)
contexto por chamada: media 110k | mediana 1k | p90 101k | pico 2005k | acima de 200k: 9%
CONTEXTO por agente: principal media 138k p90 101k, 7 transcripts, 4.6 chamadas por transcript (n=32) | mecanico media 6k p90 12k, 2 transcripts, 3.0 chamadas por transcript (n=6) | levantamento media 1k p90 1k, 2 transcripts, 2.0 chamadas por transcript (n=4) | navegador media 303k p90 303k, 1 transcripts, 1.0 chamadas por transcript (n=1) | pleno media 100k p90 100k, 1 transcripts, 1.0 chamadas por transcript (n=1)
COMPOSICAO DO CUSTO leitura de cache 14.2% | gravacao de cache 29.9% | entrada 1.3% | saida 54.6%
GRAVACAO principal US$ 1.48 (29.9%): inicio US$ 0.70 (14.2%) | incremento US$ 0.13 (2.7%) | regravacao US$ 0.65 (13.1%) | TTL de 1 h em 42.2% dos tokens || subagentes US$ 0.00 (0.0%): inicio US$ 0.00 (0.0%) | incremento US$ 0.00 (0.0%) | regravacao US$ 0.00 (0.0%) | TTL de 1 h em 0.0% dos tokens
GRAVACAO regravacao por causa: pausa US$ 0.40 (8.2%, 2 chamadas) | compactacao (deduzida) US$ 0.15 (3.0%, 1 chamadas) | compactacao US$ 0.05 (1.0%, 1 chamadas) | desconhecida US$ 0.04 (0.8%, 1 chamadas)
TAXA DE ACERTO do cache, leitura / (leitura + gravacao + entrada): principal 91.3% (n=32) | subagentes 96.6% (n=12)
REGRAVACOES inteiras 5, as 5 mais caras (UTC): 2026-09-02 03:40 principal 11111111 70k US$ 0.28 pausa (98 min, TTL de 60 min) | 2026-09-02 07:00 principal 22222222 60k US$ 0.15 compactacao (deduzida) | 2026-09-02 04:00 principal 11111111 25k US$ 0.12 pausa (18 min, TTL de 5 min) | 2026-09-02 03:41 principal 11111111 20k US$ 0.05 compactacao | 2026-09-02 02:02 principal 11111111 10k US$ 0.04 desconhecida
TTL recomendado principal: 1 h (pausas de 5 a 60 min: 1 em 31 turnos, 1 a cada 31; C 127k, n 1.0k, limite 1 pausa a cada 196 turnos)
SAIDA media de 4949 tokens por chamada | principal 4927 | subagente 5008 | piso em 7 respostas: usage gravado abaixo do escrito, sem o raciocinio
SAIDA por agente: principal 4927 (n=32) | mecanico 10 (n=6) | levantamento 10 (n=4) | navegador 40000 (n=1) | pleno 20000 (n=1)
RACIOCINIO da principal US$ 2.29 (46.2%), a saida cobrada menos o escrito: sem esforco 21 chamadas, 104.3 mUS$ por chamada, US$ 2.19 | xhigh 5 chamadas, 5.0 mUS$ por chamada, US$ 0.03 | max 3 chamadas, 13.4 mUS$ por chamada, US$ 0.04 | high 2 chamadas, 15.0 mUS$ por chamada, US$ 0.03
PREAMBULO mediano da 1a chamada de cada transcript: principal 50.0k (n=7) | levantamento 1.0k (n=2) | mecanico 5.5k (n=2) | navegador 303.0k (n=1) | pleno 100.0k (n=1)
LOTE 95.8% das respostas com 1 ferramenta, meta abaixo de 60% VIOLADA: chamadas independentes vao na mesma resposta (1:23 2:1) | principal 94.4% (n=18) | levantamento 100.0% (n=2) | mecanico 100.0% (n=2) | navegador 100.0% (n=1) | pleno 100.0% (n=1)
SKILLS 2 cargas pela ferramenta Skill (principal 1, subagentes 1): etapa 1 (subagentes 1) | spec 1 (principal 1)
DELEGACAO 27.3% das chamadas em subagente (12/44), meta 50% VIOLADA: tarefa fechada vai para o executor barato do roteamento.md
MODELO  claude-sonnet-5-5                  34 chamadas  cache lido   603k  US$      1.94
MODELO  claude-opus-5-5                     5 chamadas  cache lido     3M  US$      2.76
MODELO  claude-haiku-5-5                    3 chamadas  cache lido    21k  US$      0.00
MODELO  claude-desconhecido-9               1 chamadas  cache lido   500k  US$      0.00
MODELO  claude-haiku-4-5-20251001           1 chamadas  cache lido   300k  US$      0.23
AGENTE  mecanico                            6 chamadas  cache lido    24k  US$      0.00
AGENTE  levantamento                        4 chamadas  cache lido     4k  US$      0.00
AGENTE  navegador                           1 chamadas  cache lido   300k  US$      0.23
AGENTE  pleno                               1 chamadas  cache lido   100k  US$      0.21
SEM PRECO, fora do custo: claude-desconhecido-9 (1 chamadas)
USO FORA DA CONTA (iteracao que nao e da resposta, como a do advisor): advisor_message (1)
SESSOES 7, mediana US$ 0.18 por sessao | mais caras: aaaaaaaa US$ 2.79 (57% do custo, 81% do contexto, 1/12 chamadas de subagente) | bbbbbbbb US$ 1.03 (21% do custo, 6% do contexto, 1/12 chamadas de subagente) | 11111111 US$ 0.93 (19% do custo, 8% do contexto, 3/12 chamadas de subagente)
PESSOA 0 mensagens, 0 logo depois de limite ou erro (0%) | 0 perguntas do assistente
  CONCENTRADA: a sessao aaaaaaaa responde por 57% do custo e 81% do contexto. Media, delegacao e lote descrevem ela, nao um habito: nenhuma regra de roteamento sai desta medida sozinha
  CONCENTRADA: a sessao dddddddd responde por 50% das chamadas de subagente. Media, delegacao e lote descrevem ela, nao um habito: nenhuma regra de roteamento sai desta medida sozinha
O QUE OCUPA O CONTEXTO (tokens estimados x chamadas seguintes):
  resultado:Bash                               62k  65.4%
  resultado:Read                               20k  21.1%
  texto:assistant                              12k  12.6%
  comando:Bash                                  1k   0.7%
  comando:Read                                  0k   0.1%
  comando:Skill                                 0k   0.1%
  por agente: principal 45k 47.3% | mecanico 20k 21.1% | levantamento 20k 21.1% | pleno 10k 10.5% | navegador 0k 0.0%
  Bash por cabeca: git status 40k 42.2% | ls 20k 21.1% | cat 2k 2.2% | git grep 0k 0.1% | php artisan 0k 0.1%
  resultado:Bash por agente: principal 42k 44.3% | mecanico 20k 21.1%
  resultado:Read por agente: levantamento 20k 21.1% | principal 0k 0.0%
  Bash por tamanho (resultados em caracteres; teto padrao do Claude Code, nenhum configurado: 30000): principal 1 acima de 15000 (7%), 2 acima de 5000 (14%), de 14 | mecanico 1 acima de 15000 (100%), 1 acima de 5000 (100%), de 1
ERROS 14, ~2M de contexto desperdicado | negacao do ambiente 3 | negacao do usuario 3 | saida diferente de zero 8 | por ferramenta: Bash 11, Read 2, Artifact 1 | Bash, negacao do ambiente: git grep 1, php artisan 1 | Bash, negacao do usuario: npm run 1, cat 1, ls 1 | Bash, saida diferente de zero: docker compose 1, git 1, pest 1, python3 1, npm test 1
  falha real por ferramenta: Bash 6, Artifact 1, Read 1 | por agente: principal 7, levantamento 1
"""
# Os mesmos dados com meta_delegacao falso e a janela de 7 dias: só o cabeçalho e a linha DELEGACAO mudam
SAIDA_CLAUDE_SEM_META = SAIDA_CLAUDE.replace(
    "== CLAUDE CODE (historico inteiro)", "== CLAUDE CODE (7 dias)").replace(
    "meta 50% VIOLADA: tarefa fechada vai para o executor barato do roteamento.md",
    "sem meta: a sessao ja roda no modelo barato")
RETORNO_CLAUDE = ("{'media': 110613, 'pct_acima': 9.1, 'pct_lote': 95.8, 'pct_delegacao': 27.3, 'saida_media': 4949, "
                  "'chamadas': 44, 'custo_chamada': 0.1123, 'pct_erros': 31.8, 'custo': 4.9411, 'sessoes': 7, "
                  "'pct_maior_sessao': 80.5, 'sem_preco': {'claude-desconhecido-9': 1}, 'pct_qualidade': 25.0, "
                  "'pct_ambiente': 6.8, 'pct_raciocinio': 46.2, 'pct_regravacao': 13.1, 'pct_regrav_pausa': 8.2, "
                  "'pct_regrav_compactacao': 4.0, 'compactacoes': 2, 'pct_1h_principal': 42.2, 'pct_1h_subagentes': 0.0, "
                  "'acerto_principal': 91.3, 'acerto_subagentes': 96.6, 'saida_principal': 4927, 'pct_leitura': 14.2, "
                  "'pct_gravacao': 29.9, 'pct_entrada': 1.3, 'pct_saida': 54.6, 'preambulo': 50000}")
SAIDA_OPENCODE = """\
== OPENCODE (historico inteiro)
chamadas de API: 2 | contexto lido: 2k | custo equivalente: US$ 0.60
contexto por chamada: media 1k | mediana 1k | p90 1k | pico 1k | acima de 200k: 0%
SAIDA media de 10 tokens por chamada | principal 10 | subagente 10
SAIDA por agente: build 10 (n=1) | pro 10 (n=1)
LOTE 50.0% das respostas com 1 ferramenta, meta abaixo de 60% (1:1 2:1)
DELEGACAO 50.0% das chamadas em subagente (1/2), sem meta: a sessao ja roda no modelo barato
MODELO  build-x                             1 chamadas  cache lido     1k  US$      0.50
MODELO  pro-x                               1 chamadas  cache lido     1k  US$      0.10
AGENTE  build                               1 chamadas  cache lido     1k  US$      0.50
AGENTE  pro                                 1 chamadas  cache lido     1k  US$      0.10
SESSOES 1, mediana US$ 0.60 por sessao | mais caras: ses_raiz US$ 0.60 (100% do custo, 100% do contexto, 1/1 chamadas de subagente)
PESSOA 0 mensagens, 0 logo depois de limite ou erro (0%) | 0 perguntas do assistente
O QUE OCUPA O CONTEXTO (bytes gravados por tipo de parte):
  tool:bash                                     0k  100.0%
"""
RETORNO_OPENCODE = ("{'media': 1100, 'pct_acima': 0.0, 'pct_lote': 50.0, 'pct_delegacao': 50.0, 'saida_media': 10, "
                    "'chamadas': 2, 'custo_chamada': 0.3, 'pct_erros': 0.0, 'custo': 0.6, 'sessoes': 1, "
                    "'pct_maior_sessao': 0.0, 'sem_preco': {}, 'saida_principal': 10}")
SAIDA_SEM_PRECO = """\
== T (7 dias)
chamadas de API: 1 | contexto lido: 1k | custo equivalente: sem preço (claude-desconhecido-9)
contexto por chamada: media 1k | mediana 1k | p90 1k | pico 1k | acima de 200k: 0%
SAIDA media de 10 tokens por chamada | principal 10
LOTE 0.0% das respostas com 1 ferramenta, meta abaixo de 60% ()
DELEGACAO 0.0% das chamadas em subagente (0/1), meta 50% VIOLADA: tarefa fechada vai para o executor barato do roteamento.md
MODELO  claude-desconhecido-9               1 chamadas  cache lido     1k  US$      0.00
SEM PRECO, fora do custo: claude-desconhecido-9 (1 chamadas)
SESSOES 1, mediana US$ 0.00 por sessao | mais caras: s US$ 0.00 (0% do custo, 100% do contexto, 0/0 chamadas de subagente)
PESSOA 0 mensagens, 0 logo depois de limite ou erro (0%) | 0 perguntas do assistente
O QUE OCUPA O CONTEXTO (x):
"""
RETORNO_SEM_PRECO = ("{'media': 1000, 'pct_acima': 0.0, 'pct_lote': 0.0, 'pct_delegacao': 0.0, 'saida_media': 10, "
                     "'chamadas': 1, 'custo_chamada': 0.0, 'pct_erros': 0.0, 'custo': 0.0, 'sessoes': 1, "
                     "'pct_maior_sessao': 0.0, 'sem_preco': {'claude-desconhecido-9': 1}, 'saida_principal': 10}")
SAIDA_MEDIANA = """\
== T (7 dias)
chamadas de API: 12 | contexto lido: 1M | custo equivalente: US$ 0.12
contexto por chamada: media 99k | mediana 75k | p90 180k | pico 400k | acima de 200k: 8%
COMPOSICAO DO CUSTO leitura de cache 99.0% | gravacao de cache 0.0% | entrada 0.0% | saida 1.0%
SAIDA media de 10 tokens por chamada | principal 10
LOTE 0.0% das respostas com 1 ferramenta, meta abaixo de 60% ()
DELEGACAO 0.0% das chamadas em subagente (0/12), sem meta: a sessao ja roda no modelo barato
MODELO  claude-sonnet-5-5                  12 chamadas  cache lido     1M  US$      0.12
SESSOES 1, mediana US$ 0.12 por sessao | mais caras: s US$ 0.12 (100% do custo, 100% do contexto, 0/0 chamadas de subagente)
PESSOA 0 mensagens, 0 logo depois de limite ou erro (0%) | 0 perguntas do assistente
O QUE OCUPA O CONTEXTO (x):
"""
RETORNO_MEDIANA = ("{'media': 99583, 'pct_acima': 8.3, 'pct_lote': 0.0, 'pct_delegacao': 0.0, 'saida_media': 10, "
                   "'chamadas': 12, 'custo_chamada': 0.0101, 'pct_erros': 0.0, 'custo': 0.1207, 'sessoes': 1, "
                   "'pct_maior_sessao': 0.0, 'sem_preco': {}, 'saida_principal': 10, 'pct_leitura': 99.0, "
                   "'pct_gravacao': 0.0, 'pct_entrada': 0.0, 'pct_saida': 1.0}")
ESPERADO_RESUMIR = [
    (SAIDA_CLAUDE, RETORNO_CLAUDE),
    (SAIDA_CLAUDE_SEM_META, RETORNO_CLAUDE),
    (SAIDA_OPENCODE, RETORNO_OPENCODE),
    (SAIDA_SEM_PRECO, RETORNO_SEM_PRECO),
    ("== T (7 dias): nenhuma chamada no periodo\n", "None"),
    (SAIDA_MEDIANA, RETORNO_MEDIANA),
]
obtido_resumir = caracterizar()
conferir("o resumir devolve o número de casos da caracterização",
         ESPERADO_RESUMIR is not None and len(obtido_resumir) == len(ESPERADO_RESUMIR))
for i, (saida_obtida, ret_obtido) in enumerate(obtido_resumir):
    saida_esperada, ret_esperado = ESPERADO_RESUMIR[i] if ESPERADO_RESUMIR and i < len(ESPERADO_RESUMIR) else (None, None)
    conferir(f"caracterização do resumir, caso {i}: a saída igual byte a byte", saida_obtida == saida_esperada)
    conferir(f"caracterização do resumir, caso {i}: o retorno igual", ret_obtido == ret_esperado)


# A pessoa: o que conta como mensagem, o que vem depois de erro e as perguntas
with tempfile.TemporaryDirectory() as tmp:
    home, raiz = os.path.join(tmp, "home"), os.path.realpath(os.path.join(tmp, "projeto"))
    os.makedirs(raiz)
    montar_pessoa(home, raiz)
    conferir("pessoa: mensagens, retomadas e perguntas",
             linha_pessoa(rodar(home, raiz)) == "PESSOA 3 mensagens, 1 logo depois de limite ou erro (33%) | 1 perguntas do assistente")
# O que não é gente não conta: só a mensagem com origin human entra
with tempfile.TemporaryDirectory() as tmp:
    home, raiz = os.path.join(tmp, "home"), os.path.realpath(os.path.join(tmp, "projeto"))
    os.makedirs(raiz)
    montar_pessoa_fora(home, raiz)
    conferir("pessoa: o que não é gente não conta",
             linha_pessoa(rodar(home, raiz)) == "PESSOA 1 mensagens, 0 logo depois de limite ou erro (0%) | 0 perguntas do assistente")
# A mensagem digitada em fila conta, e a copiada pela retomada ou a pergunta repetida não contam de novo
with tempfile.TemporaryDirectory() as tmp:
    home, raiz = os.path.join(tmp, "home"), os.path.realpath(os.path.join(tmp, "projeto"))
    os.makedirs(raiz)
    montar_pessoa_fila(home, raiz)
    conferir("pessoa: a mensagem em fila conta, e cada mensagem e pergunta uma vez só",
             linha_pessoa(rodar(home, raiz)) == "PESSOA 5 mensagens, 1 logo depois de limite ou erro (20%) | 1 perguntas do assistente")
    conferir("sessão retomada: a chamada copiada conta uma vez, em chamadas e custo",
             "chamadas de API: 2 | contexto lido: 1M | custo equivalente: US$ 0.30" in rodar(home, raiz))
# A chamada fica com a sessão que a fez, e a linha de base contada em dobro não vira ganho no DELTA
with tempfile.TemporaryDirectory() as tmp:
    home, raiz = os.path.join(tmp, "home"), os.path.realpath(os.path.join(tmp, "projeto"))
    os.makedirs(os.path.join(raiz, ".claude"))
    montar_retomada(home, raiz)
    saida = rodar(home, raiz)
    conferir("sessão retomada: o mesmo id noutro requestId é outra chamada",
             "chamadas de API: 4 |" in saida and "custo equivalente: US$ 0.60" in saida)
    conferir("sessão retomada: cada chamada soma na sessão que a fez, e a ferramenta copiada conta uma vez",
             "bbbbbbbb US$ 0.30" in saida and "aaaaaaaa US$ 0.30" in saida and "(1:1)" in saida)
    conferir("--sessao da retomada lê só os arquivos dela, e conta também o que copiou",
             "chamadas de API: 3 |" in rodar(home, raiz, "--sessao", "aaaa"))
    base = os.path.join(raiz, ".claude", "consumo-baseline.json")
    with open(base, "w") as f:  # sem "contagem": gravada quando a cópia contava de novo
        json.dump({"data": "2026-09-28", "periodo_dias": None, "runtimes": {"claude": {"chamadas": 5, "media": 900_000}}}, f)
    saida = rodar(home, raiz)
    conferir("linha de base contada em dobro pede para regravar, sem DELTA",
             saida.count("regrave com --dias 14 --gravar-baseline") == 1 and "DELTA contra" not in saida)
    rodar(home, raiz, "--gravar-baseline")
    saida = rodar(home, raiz)
    conferir("linha de base regravada volta a comparar", "DELTA contra" in saida and "regrave com" not in saida)
# No opencode, a mesma conta: sessão filha, etapa, condutor e parte synthetic ficam de fora
with tempfile.TemporaryDirectory() as tmp:
    home, raiz = os.path.join(tmp, "home"), os.path.realpath(os.path.join(tmp, "projeto"))
    os.makedirs(raiz)
    montar_pessoa_opencode(home, raiz)
    conferir("pessoa: a mesma conta no opencode",
             linha_pessoa(rodar(home, raiz)) == "PESSOA 3 mensagens, 1 logo depois de limite ou erro (33%) | 1 perguntas do assistente")


falhas = [nome for nome, ok in casos if not ok]
if "-v" in sys.argv[1:]:
    for nome, ok in casos:
        print(f"ok     {nome}" if ok else f"falhou {nome}")
for nome in falhas:
    print(f"  falhou: {nome}")
print(f"medir-consumo: {len(casos) - len(falhas)} passaram, {len(falhas)} falharam")
sys.exit(1 if falhas else 0)
