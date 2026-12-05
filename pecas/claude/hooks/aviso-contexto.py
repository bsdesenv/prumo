#!/usr/bin/env python3
"""Aviso de contexto: hook Stop e UserPromptSubmit do Claude Code.

Por que existe: o gasto e a soma do contexto de cada chamada, e o contexto so cresce. Calculo igual ao do
.claude/statusline.py: a ultima chamada com usage do transcript (cache lido + cache gravado + input). Limites
(faixas()): 150k e 300k sem janela; com CLAUDE_CODE_AUTO_COMPACT_WINDOW, 60% e 80% dela.

Cada evento fala com quem pode agir nele:
  Stop              ao usuario (systemMessage), no fim da resposta, uma linha por vez: a primeira situacao
                    ainda nao mostrada nesta conversa (D2). Plano aprovado no Opus (B abaixo do primeiro limite,
                    com o preco do Sonnet; C acima), plano novo no Sonnet (D), plano concluido acima do primeiro
                    limite (E). Conversa grande (A) acima do primeiro limite, uma vez por faixa: "grande" ao
                    passar do primeiro limite e "muito grande" ao passar do segundo. Sem preco, a frase sai sem
                    valor.
  UserPromptSubmit  so ao modelo (additionalContext): delegar a leitura. Sem memoria: a tarefa ja esta rodando.

Memoria (D1): um JSON por conversa em tempfile.gettempdir()/claude-aviso-contexto/<session_id>.json, com a
lista das situacoes ja mostradas. O /clear abre outra conversa, e a memoria recomeca. Falha de leitura ou de
gravacao sai calada, e o hook segue sem ela. resposta() (D3) le o que saiu depois do ultimo pedido do usuario,
e planos_escritos() tira dela os planos que a resposta escreveu.

Avisa, nunca bloqueia: sem decision, e toda falha sai com 0 e em silencio.
"""

import json
import os
import re
import sys
import tempfile
from pathlib import Path

TEMPO = {"5m": "5 minutos", "1h": "1 hora"}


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


def pedido_do_usuario(d):
    """D3: a linha e um pedido real do usuario: sem isSidechain nem isMeta, content texto ou lista sem
    tool_result, e o texto nao comeca com <task-notification> (retorno de subagente em segundo plano)."""
    if d.get("type") != "user" or d.get("isSidechain") or d.get("isMeta"):
        return False
    m = d.get("message")
    conteudo = m.get("content") if isinstance(m, dict) else None
    if isinstance(conteudo, str):
        texto = conteudo
    elif isinstance(conteudo, list):
        if any(isinstance(i, dict) and i.get("type") == "tool_result" for i in conteudo):
            return False
        texto = "".join(i.get("text") or "" for i in conteudo if isinstance(i, dict) and i.get("type") == "text")
    else:
        return False
    return not texto.startswith("<task-notification>")


def resposta(caminho):
    """D3: as linhas do transcript depois do ultimo pedido do usuario, a resposta que acabou de sair. Sem
    pedido, o transcript inteiro. A T-802 le os planos escritos nela; a T-803 vai ler as chamadas."""
    linhas = []
    with open(caminho, errors="replace", encoding="utf-8") as f:
        for linha in f:
            try:
                d = json.loads(linha)
            except ValueError:
                continue
            if not isinstance(d, dict):
                continue
            if pedido_do_usuario(d):
                linhas = []
            else:
                linhas.append(d)
    return linhas


def caminho_do_plano(arquivo, cwd):
    """(chave, caminho absoluto) se o arquivo e docs/plans/<nome>.md, um nivel e sem README.md; senao None.
    A chave e o caminho relativo ao cwd, com barras."""
    absoluto = arquivo if os.path.isabs(arquivo) else os.path.join(cwd, arquivo)
    partes = os.path.relpath(absoluto, cwd).split(os.sep)
    if len(partes) == 3 and partes[:2] == ["docs", "plans"] and partes[2].endswith(".md") and partes[2] != "README.md":
        return "/".join(partes), absoluto
    return None


def status_do_arquivo(caminho):
    """Status do plano: a primeira palavra depois de status: nas 6 primeiras linhas, em minusculas. Sem
    arquivo legivel ou sem status, vazio."""
    try:
        with open(caminho, errors="replace", encoding="utf-8") as f:
            cabeca = [next(f, "") for _ in range(6)]
    except OSError:
        return ""
    for linha in cabeca:
        m = re.search(r"status:\s*(\w+)", linha)
        if m:
            return m.group(1).lower()
    return ""


def planos_escritos(linhas, cwd):
    """D2 itens 1 e 2: por plano escrito na resposta (Write, Edit ou MultiEdit em docs/plans/), o texto escrito,
    se houve Write, e o status do disco. Ordem da primeira aparicao. Arquivo que nao existe fica de fora."""
    planos = {}
    for d in linhas:
        m = d.get("message")
        conteudo = m.get("content") if isinstance(m, dict) else None
        if d.get("type") != "assistant" or not isinstance(conteudo, list):
            continue
        for item in conteudo:
            if not isinstance(item, dict) or item.get("type") != "tool_use":
                continue
            nome, entrada = item.get("name"), item.get("input")
            if nome not in ("Write", "Edit", "MultiEdit") or not isinstance(entrada, dict):
                continue
            arquivo = entrada.get("file_path")
            plano = caminho_do_plano(arquivo, cwd) if isinstance(arquivo, str) else None
            if plano is None or not os.path.isfile(plano[1]):
                continue
            chave, absoluto = plano
            if nome == "Write":
                trechos = [entrada.get("content")]
            elif nome == "Edit":
                trechos = [entrada.get("new_string")]
            else:
                edits = entrada.get("edits")
                trechos = [x.get("new_string") for x in edits if isinstance(x, dict)] if isinstance(edits, list) else []
            if chave not in planos:
                planos[chave] = {"status": status_do_arquivo(absoluto), "texto": "", "escreveu": False}
            planos[chave]["texto"] += "".join(t + "\n" for t in trechos if isinstance(t, str))
            planos[chave]["escreveu"] = planos[chave]["escreveu"] or nome == "Write"
    return planos


def familia(modelo):
    """Opus, Sonnet ou Haiku, pelo que o id do modelo contem; outro id, None."""
    m = str(modelo or "").lower()
    for nome in ("opus", "sonnet", "haiku"):
        if nome in m:
            return nome
    return None


def caminho_memoria(sessao):
    chave = re.sub(r"[^\w-]", "_", str(sessao or "sem-sessao"))
    return os.path.join(tempfile.gettempdir(), "claude-aviso-contexto", chave + ".json")


def mostrado(sessao):
    """Faixas ja mostradas nesta conversa (D1). Sem arquivo ou ilegivel: nenhuma, em silencio."""
    try:
        with open(caminho_memoria(sessao), encoding="utf-8") as f:
            lista = json.load(f)
    except (OSError, ValueError):
        return []
    return [str(x) for x in lista] if isinstance(lista, list) else []


def gravar_mostrado(sessao, lista):
    """Grava as faixas mostradas. Falha de gravacao sai calada: o hook segue sem a memoria."""
    try:
        caminho = caminho_memoria(sessao)
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(lista, f)
    except OSError:
        pass


def base_do_modelo(modelo):
    """ID do modelo sem o contexto `[...]` nem a data `-AAAAMMDD`: a chave da tabela de precos."""
    return re.sub(r"-\d{8}$", "", re.sub(r"\[[^\]]*\]$", "", str(modelo or "")))


def preco_entrada(modelo, contexto):
    """US$/MTok de entrada, ou None fora da tabela. Mesma busca do medir-consumo: ID exato, sem o
    contexto `[...]` nem a data `-AAAAMMDD`; nunca prefixo. Faixa `acima_de` vale quando o contexto passa dela."""
    linha = MODELOS.get(base_do_modelo(modelo))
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


def texto_conversa(tamanho, n, tempo, valor):
    """Texto A (D2 item 6). Sem preco (valor None), a frase do custo vira a da releitura, sem valor."""
    if valor is None:
        volta = "A volta relê a conversa inteira a preço cheio."
    else:
        v = f"{valor:.2f}".replace(".", ",")
        volta = f"A volta custa ~US$ {v} (a conversa inteira é relida a preço cheio)."
    return (f"Conversa {tamanho} ({n} mil tokens). Tarefa nova? /clear e retome pelo plano em docs/plans/."
            f" Vai parar mais de {tempo}? {volta} Para não pagar: /clear antes de sair e, ao voltar, retome pelo plano.")


def texto_aprovado(plano, ctx, modelo, ttl, acima):
    """D2 item 3: texto B abaixo do primeiro limite (com o preco do Sonnet, sem valor se fora da tabela) e C
    acima dele."""
    n = ctx // 1000
    if acima:
        return (f'Plano aprovado, com a conversa grande ({n} mil tokens). Para executar mais barato:'
                f' /clear, /model sonnet e diga "execute o plano {plano}".')
    valor = custo(ctx, base_do_modelo(modelo).replace("opus", "sonnet"), ttl)
    if valor is None:
        return f'Plano aprovado. Troque para o Sonnet agora: /model sonnet e diga "execute o plano {plano}".'
    v = f"{valor:.2f}".replace(".", ",")
    return (f'Plano aprovado. Troque para o Sonnet agora (custa ~US$ {v}, uma vez): /model sonnet e diga'
            f' "execute o plano {plano}".')


def situacoes(planos, ctx, modelo, ttl, amarelo, vermelho):
    """D2 itens 3 a 6, na ordem do D2. Devolve grupos de (chave, texto): cada grupo e uma situacao, com um item
    por plano na ordem da primeira aparicao. O chamador fica com o primeiro item cuja chave ainda nao foi
    mostrada. Abaixo do primeiro limite so valem o item 3 (B) e o 4 (D)."""
    acima = ctx > amarelo
    fam = familia(modelo)
    n = ctx // 1000
    grupos = []
    if fam == "opus":
        grupos.append([(f"aprovado:{p}", texto_aprovado(p, ctx, modelo, ttl, acima)) for p, d in planos.items()
                       if d["status"] == "aprovado" and "status: aprovado" in d["texto"]])
    if fam == "sonnet":
        grupos.append([(f"novo:{p}", f'Plano novo feito no Sonnet. Para desenhar, use o Opus, de preferência após'
                                     f' /clear: /clear, /model opus e diga "revise o plano {p}".')
                       for p, d in planos.items() if d["escreveu"] and d["status"] in ("proposto", "rascunho")])
    if acima:
        grupos.append([(f"concluido:{p}", f"Plano concluído, com a conversa grande ({n} mil tokens). Antes da"
                                          " próxima tarefa, /clear: o plano guarda o que importa.")
                       for p, d in planos.items()
                       if d["status"].startswith("concluíd") and "status: concluíd" in d["texto"]])
        grande = ctx <= vermelho
        tamanho = "grande" if grande else "muito grande"
        texto = texto_conversa(tamanho, n, TEMPO[ttl], custo(ctx, modelo, ttl))
        grupos.append([("faixa:grande" if grande else "faixa:muito-grande", texto)])
    return grupos


def main():
    e = json.load(sys.stdin)
    evento = e.get("hook_event_name")
    tp = e.get("transcript_path") or ""
    if evento not in ("Stop", "UserPromptSubmit") or not tp or not os.path.exists(tp):
        return
    ctx, modelo, ttl = ler(tp)
    amarelo, vermelho = faixas()
    if evento == "Stop":
        sessao = e.get("session_id")
        cwd = e.get("cwd") if isinstance(e.get("cwd"), str) and e.get("cwd") else os.getcwd()
        ja = mostrado(sessao)
        planos = planos_escritos(resposta(tp), cwd)
        for grupo in situacoes(planos, ctx, modelo, ttl, amarelo, vermelho):
            for chave, texto in grupo:
                if chave not in ja:
                    gravar_mostrado(sessao, ja + [chave])
                    print(json.dumps({"systemMessage": texto}))
                    return
        return
    if ctx <= amarelo:
        return
    n = ctx // 1000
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
