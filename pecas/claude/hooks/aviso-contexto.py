#!/usr/bin/env python3
"""Aviso de contexto: hook Stop e UserPromptSubmit do Claude Code.

Por que existe: o gasto e a soma do contexto de cada chamada, e o contexto so cresce. Calculo igual ao do
.claude/statusline.py: a ultima chamada com usage do transcript (cache lido + cache gravado + input). Limites
(faixas()): 150k e 300k sem janela; com CLAUDE_CODE_AUTO_COMPACT_WINDOW, 60% e 80% dela.

Cada evento fala com quem pode agir nele:
  Stop              ao usuario (systemMessage), no fim da resposta, uma linha por vez: a primeira situacao
                    ainda nao mostrada nesta conversa (D2). Troca de modelo que regravou a conversa grande (G) e
                    pausa que regravou (F), acima do primeiro limite e com o regravado de metade do contexto
                    anterior (D5). Plano aprovado no Opus (B abaixo do primeiro limite,
                    com o preco do Sonnet; C acima), plano novo no Sonnet (D), plano concluido acima do primeiro
                    limite (E). Conversa grande (A) acima do primeiro limite, uma vez por faixa: "grande" ao
                    passar do primeiro limite e "muito grande" ao passar do segundo. Sem preco, a frase sai sem
                    valor.
                    Toda resposta termina com a linha do cache (linha_cache()): ate que horas ele vale, o que
                    custa reler o contexto depois disso e o /clear. Vem depois da situacao, ou sozinha.
  UserPromptSubmit  so ao modelo (additionalContext): delegar a leitura. Sem memoria: a tarefa ja esta rodando.

Memoria (D1): um JSON por conversa em tempfile.gettempdir()/claude-aviso-contexto/<session_id>.json, com a
lista das situacoes ja mostradas. O /clear abre outra conversa, e a memoria recomeca. Falha de leitura ou de
gravacao sai calada, e o hook segue sem ela. partir() (D3) separa o que veio antes do ultimo pedido do usuario
da resposta que acabou de sair; planos_escritos() tira dela os planos que a resposta escreveu, e regravacao()
as chamadas que regravaram a conversa (D5).

Com a instalacao pela metade (estado_projeto.py), e na conversa que comeca pela frase do instalador
(conversa_da_instalacao()), o hook nao diz nada, em nenhum dos dois eventos. Sem plano
aberto no projeto, as frases nao citam plano.

Avisa, nunca bloqueia: sem decision, e toda falha sai com 0 e em silencio.
"""

import json
import math
import os
import re
import sys
import tempfile
import unicodedata
from datetime import datetime, timedelta
from itertools import islice
from pathlib import Path

TEMPO = {"5m": "5 minutos", "1h": "1 hora"}
TTL_MINUTOS = {"5m": 5, "1h": 60}  # o TTL do cache em minutos: a pausa é maior que isto (D5)


PASTA_CLAUDE = str(Path(__file__).resolve().parent.parent)  # as pecas comuns e o precos.json ficam em .claude/
sys.dont_write_bytecode = True  # a peca comum nao deixa __pycache__ em .claude/: o remover do kit o deixaria
sys.path.insert(0, PASTA_CLAUDE)
try:
    from estado_projeto import instalacao_pela_metade, plano_aberto  # noqa: E402
    from tabela_precos import caminho_precos, carregar_precos as _carregar_precos  # noqa: E402
except ImportError:  # sem peça comum em .claude/, sai com 0 e calado, como o cabeçalho promete (sem isto, traceback e 1)
    sys.exit(0)


def carregar_precos():
    """(modelos, gravacao) do precos.json, ao lado de pecas/claude/ (a leitura e da tabela_precos.py).
    Ausente ou invalido: sem modelos e a gravacao padrao, em silencio, porque hook que falha sai calado."""
    return _carregar_precos(caminho_precos(PASTA_CLAUDE))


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


def texto_do_pedido(d):
    """D3: o texto de um pedido real do usuario: sem isSidechain nem isMeta, content texto ou lista sem
    tool_result, e o texto nao comeca com <task-notification> (retorno de subagente em segundo plano). None
    quando a linha nao e pedido."""
    if d.get("type") != "user" or d.get("isSidechain") or d.get("isMeta"):
        return None
    m = d.get("message")
    conteudo = m.get("content") if isinstance(m, dict) else None
    if isinstance(conteudo, str):
        texto = conteudo
    elif isinstance(conteudo, list):
        if any(isinstance(i, dict) and i.get("type") == "tool_result" for i in conteudo):
            return None
        texto = "".join(i.get("text") or "" for i in conteudo if isinstance(i, dict) and i.get("type") == "text")
    else:
        return None
    return None if texto.startswith("<task-notification>") else texto


def pedido_do_usuario(d):
    return texto_do_pedido(d) is not None


# A frase de passagem do instalador (texto_frase, em instalador/tela/fim.py) como pedido inteiro, em minusculas e
# sem acento: a curta, com ou sem "do prumo", e com a pasta do kit; a completa; as publicadas ate a 1.6.2; e,
# no fim, pontuacao e "por favor".
FRASE_DO_INSTALADOR = re.compile(
    r"continue a instalacao"
    r"(( do prumo)?(\. o kit esta em [^\n]+)?"
    r"| do prumo: leia \.claude/skills/prumo/skill\.md e siga"
    r"| do ambiente de ia\. o kit( esta em [^\n]+|: npx @bsdesenv/prumo@\S+ caminho))"
    r"([\s,.;!]*por favor)?[\s.!?…]*")
LIMITE_DA_FRASE = 1000  # pedido maior que isto nao e a frase, mesmo com o caminho do kit
# O que o editor e o Claude Code poem antes do que a pessoa escreve (<ide_opened_file>, <command-name>).
BLOCO_DA_FERRAMENTA = re.compile(r"\s*<([a-z][\w-]*)>.*?</\1>", re.S)
LINHAS_DO_COMECO = 200


def sem_os_blocos_do_comeco(texto):
    """O pedido sem os blocos da ferramenta que vem antes dele. A regex e ancorada: tag sem fechar custa uma
    passada so pelo texto."""
    fim = 0
    while True:
        bloco = BLOCO_DA_FERRAMENTA.match(texto, fim)
        if not bloco:
            return texto[fim:].strip()
        fim = bloco.end()


def conversa_da_instalacao(caminho):
    """O primeiro pedido da pessoa nesta conversa e a frase do instalador, e so ela? Le so o comeco do transcript;
    linha so com blocos da ferramenta (um /model antes) nao e o pedido. Falha de leitura vale como nao."""
    try:
        with open(caminho, errors="replace", encoding="utf-8") as f:
            for linha in islice(f, LINHAS_DO_COMECO):
                try:
                    d = json.loads(linha)
                except ValueError:
                    continue
                texto = texto_do_pedido(d) if isinstance(d, dict) else None
                pedido = sem_os_blocos_do_comeco(texto or "")
                if pedido:
                    if len(pedido) > LIMITE_DA_FRASE:
                        return False
                    sem_acento = "".join(c for c in unicodedata.normalize("NFD", pedido.lower())
                                         if not unicodedata.combining(c))
                    return bool(FRASE_DO_INSTALADOR.fullmatch(sem_acento))
    except Exception:
        pass
    return False


def carregar(caminho):
    """As linhas do transcript que sao objetos JSON, na ordem. Linha quebrada fica de fora."""
    linhas = []
    with open(caminho, errors="replace", encoding="utf-8") as f:
        for linha in f:
            try:
                d = json.loads(linha)
            except ValueError:
                continue
            if isinstance(d, dict):
                linhas.append(d)
    return linhas


def partir(linhas):
    """D3: (antes, depois). Depois, as linhas que vieram depois do ultimo pedido do usuario: a resposta que acabou
    de sair. Antes, tudo o que veio antes desse pedido. Sem pedido, o transcript inteiro e a resposta."""
    pedido = None
    for i, d in enumerate(linhas):
        if pedido_do_usuario(d):
            pedido = i
    if pedido is None:
        return [], linhas
    return linhas[:pedido], linhas[pedido + 1:]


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
    """Opus, Sonnet ou Haiku, pelo que o id do modelo contem; outro id, None. O Fable conta como Opus: mesmo
    degrau (instalador/modelos.py, DEGRAU), e os avisos de plano e de troca tratam os dois do mesmo jeito."""
    m = str(modelo or "").lower()
    for nome, fam in (("opus", "opus"), ("sonnet", "sonnet"), ("haiku", "haiku"), ("fable", "opus")):
        if nome in m:
            return fam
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


def preco_entrada(modelo, contexto, campo="entrada"):
    """US$/MTok do campo (entrada, ou leitura na D6), ou None fora da tabela. Mesma busca do medir-consumo: ID
    exato, sem o contexto `[...]` nem a data `-AAAAMMDD`; nunca prefixo. Faixa `acima_de` vale quando o contexto
    passa dela."""
    linha = MODELOS.get(base_do_modelo(modelo))
    if linha is None:
        return None
    if "acima_de" in linha and contexto > linha["acima_de"]:
        linha = linha["acima"]
    return linha.get(campo)


def custo(ctx, modelo, ttl, contexto=None):
    """US$ de regravar ctx tokens: input do modelo x multiplicador de gravacao do TTL. A faixa de preço vem do
    contexto da chamada (padrão: os próprios ctx tokens). None sem preco."""
    entrada = preco_entrada(modelo, ctx if contexto is None else contexto)
    if entrada is None:
        return None
    return ctx / 1e6 * entrada * GRAVACAO[ttl]


def dinheiro(valor):
    """US$ com vírgula e duas casas, como o texto decidido pede (D8)."""
    return f"{valor:.2f}".replace(".", ",")


def texto_conversa(tamanho, n, tempo, valor, tem_plano):
    """Texto A (D2 item 6). Sem preco (valor None), a frase do custo vira a da releitura, sem valor. Sem plano
    aberto, nao cita plano."""
    if valor is None:
        volta = "A volta relê a conversa inteira a preço cheio."
    else:
        v = f"{valor:.2f}".replace(".", ",")
        volta = f"A volta custa ~US$ {v} (a conversa inteira é relida a preço cheio)."
    nova = "/clear e retome pelo plano." if tem_plano else "Dê /clear antes de começar."
    sair = ("Para não pagar: /clear antes de sair e, ao voltar, retome pelo plano." if tem_plano
            else "Se a tarefa acabou, dê /clear antes de sair.")
    return f"Conversa {tamanho} ({n} mil tokens). Tarefa nova? {nova} Vai parar mais de {tempo}? {volta} {sair}"


def texto_aprovado(plano, ctx, modelo, ttl, acima):
    """D2 item 3: texto B abaixo do primeiro limite (com o preco do Sonnet, sem valor se fora da tabela) e C
    acima dele."""
    n = ctx // 1000
    if acima:
        return (f'Plano aprovado, com a conversa grande ({n} mil tokens). Para executar mais barato:'
                f' /clear, /model sonnet e diga "execute o plano {plano}".')
    valor = custo(ctx, base_do_modelo(modelo).replace("opus", "sonnet").replace("fable", "sonnet"), ttl)
    if valor is None:
        return f'Plano aprovado. Troque para o Sonnet agora: /model sonnet e diga "execute o plano {plano}".'
    v = f"{valor:.2f}".replace(".", ",")
    return (f'Plano aprovado. Troque para o Sonnet agora (custa ~US$ {v}, uma vez): /model sonnet e diga'
            f' "execute o plano {plano}".')


def chamadas_principais(linhas):
    """D3: as chamadas da conversa principal com usage e contexto acima de zero, na ordem. Cada uma traz o contexto,
    o modelo, o timestamp, a leitura, a gravacao e o TTL da propria gravacao (None sem gravacao), como ler(), mais o
    message.id (as linhas de uma resposta repetem o id), o effort da linha (None sem o campo) e a posicao da linha
    em `linhas`."""
    chamadas = []
    for i, d in enumerate(linhas):
        m = d.get("message")
        u = m.get("usage") if isinstance(m, dict) else None
        if d.get("isSidechain") or not isinstance(u, dict):
            continue
        cc = u.get("cache_creation_input_tokens") or 0
        det = u.get("cache_creation")
        cc1h = (det.get("ephemeral_1h_input_tokens") or 0) if isinstance(det, dict) else 0
        total = (u.get("cache_read_input_tokens") or 0) + cc + (u.get("input_tokens") or 0)
        if total:
            chamadas.append({"ctx": total, "cc": cc, "cr": u.get("cache_read_input_tokens") or 0,
                             "modelo": m.get("model"), "ts": d.get("timestamp"), "id": m.get("id"), "i": i,
                             "effort": d.get("effort"),
                             "ttl": ("1h" if cc1h and 2 * cc1h >= cc else "5m") if cc > 0 else None})
    return chamadas


def ttl_ate(chamadas):
    """TTL do cache na ultima chamada da lista, como ler(): o da ultima gravacao; sem gravacao, 5m."""
    ttl = "5m"
    for c in chamadas:
        ttl = c["ttl"] or ttl
    return ttl


def instante(ts):
    """datetime com fuso do timestamp ISO 8601 do transcript, ou None se ausente ou invalido."""
    try:
        d = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError):
        return None
    return d if d.tzinfo else None


def inicio_da_chamada(linhas, c):
    """Quando o pedido da chamada `c` saiu: o timestamp da ultima linha principal anterior a primeira linha da
    chamada (as linhas de uma chamada repetem o message.id). A linha da chamada e gravada depois da geracao, e o
    cache conta do inicio do pedido; a linha anterior e o que sobrou do que o pedido recebeu. Sem linha anterior
    com horario, o da propria chamada. None sem horario na chamada."""
    proprio = instante(c["ts"])
    if proprio is None:
        return None
    primeira = c["i"]
    if c["id"]:
        for i, d in enumerate(linhas[:c["i"]]):
            m = d.get("message")
            if not d.get("isSidechain") and isinstance(m, dict) and m.get("id") == c["id"]:
                primeira = i
                break
    for d in reversed(linhas[:primeira]):
        anterior = None if d.get("isSidechain") else instante(d.get("timestamp"))
        if anterior is not None:
            return min(anterior, proprio)
    return proprio


def linha_cache(linhas, chamadas):
    """A linha que termina toda resposta: ate que horas o cache vale (inicio da ultima chamada principal + TTL, no
    fuso da maquina, minutos truncados) e quanto custaria reler o contexto depois disso. None sem chamada principal
    com horario ou sem nenhuma leitura ou gravacao de cache na conversa."""
    if not chamadas or not any(c["cc"] or c["cr"] for c in chamadas):
        return None
    c = chamadas[-1]
    inicio = inicio_da_chamada(linhas, c)
    if inicio is None:
        return None
    ttl = ttl_ate(chamadas)
    ate = (inicio + timedelta(minutes=TTL_MINUTOS[ttl])).astimezone().strftime("%H:%M")
    valor = custo(c["ctx"], c["modelo"], ttl, c["ctx"])
    sem = "" if valor is None else f", ~US$ {dinheiro(valor)}"
    return (f"Cache ativo até {ate}. Depois desse horário, use /clear: outra mensagem faria o agente reler todo o"
            f" contexto ({c['ctx'] // 1000} mil tokens{sem}).")


MAX_SEGUIDAS = 50  # chamadas principais distintas seguidas em `max` para o aviso sair


def frase_max(chamadas):
    """AC-1923: a frase que avisa o `max` ligado ha muitas respostas, ou None. A unidade sao as chamadas principais
    distintas por message.id (as linhas de uma chamada repetem o id, e contam uma); o effort de uma chamada e o do
    campo da linha e, sem o campo, herda o ultimo conhecido, como o rodape (statusline.py:97); sem nenhum
    conhecido, nao e max. N = a sequencia final de chamadas distintas em max; so avisa, nao troca o esforco."""
    distintas, indice, ultimo = [], {}, None
    for c in chamadas:
        ultimo = c.get("effort") or ultimo
        if c["id"] is not None and c["id"] in indice:
            distintas[indice[c["id"]]] = ultimo
        else:
            if c["id"] is not None:
                indice[c["id"]] = len(distintas)
            distintas.append(ultimo)
    n = 0
    for e in reversed(distintas):
        if e != "max":
            break
        n += 1
    if n < MAX_SEGUIDAS:
        return None
    return f"Esforço max há {n} respostas: /effort high se a decisão de rumo acabou."


def texto_pausa(minutos, r, tempo, valor, tem_plano):
    """Texto F (D5). Sem preco (valor None), o valor sai da frase. Sem plano aberto, nao cita plano."""
    sair = ("/clear antes de sair e, ao voltar, retome pelo plano." if tem_plano
            else "Se a tarefa acabou, dê /clear antes de sair.")
    sem = "" if valor is None else f" (~US$ {dinheiro(valor)})"
    return (f"A pausa de {minutos} min fez esta resposta reler {r} mil tokens a preço cheio{sem}."
            f" Vai parar mais de {tempo} de novo? {sair}")


def texto_troca(novo, r, valor, contexto, modelo_ant, modelo_novo, raiz):
    """Texto G (D6). Com preço e leitura do modelo novo estritamente mais barata, diz em quantas respostas a
    economia paga a troca. Nos outros casos, a outra forma, sem conta, que cita o plano so se houver um aberto."""
    la = preco_entrada(modelo_ant, contexto, "leitura")
    ln = preco_entrada(modelo_novo, contexto, "leitura")
    if valor is not None and la is not None and ln is not None and ln < la:
        k = math.ceil(valor / (contexto / 1e6 * (la - ln)))
        return (f"A troca para o {novo} releu {r} mil tokens a preço cheio (~US$ {dinheiro(valor)}). Compensa se"
                f" a conversa seguir por mais ~{k} respostas; se não, troque depois de um /clear.")
    sem = "" if valor is None else f" (~US$ {dinheiro(valor)})"
    retome = " e retome pelo plano" if plano_aberto(raiz) else ""
    return (f"A troca para o {novo} releu {r} mil tokens a preço cheio{sem}. Com a conversa grande, troque depois"
            f" de um /clear{retome}.")


def regravacao(antes, depois, amarelo, raiz):
    """D5: a pausa (F) ou a troca de modelo (G) que regravou a conversa grande nesta resposta, como (chave, texto),
    ou None. Compara a primeira chamada da resposta com a ultima antes do pedido, como o medidor
    (medir-consumo.py:440-456): regravado = gravacao - max(0, contexto - contexto anterior). O contexto que vale
    aqui (limite, D6 e preco) e o dessa primeira chamada."""
    ant, nova = chamadas_principais(antes), chamadas_principais(depois)
    if not ant or not nova:
        return None
    a, b = ant[-1], nova[0]
    if b["ctx"] <= amarelo:
        return None
    rew = b["cc"] - min(b["cc"], max(0, b["ctx"] - a["ctx"]))
    if rew <= 0 or 2 * rew < a["ctx"]:
        return None
    if not (a["modelo"] and b["modelo"] and a["ts"] and b["ts"]):
        return None
    try:
        intervalo = (datetime.fromisoformat(b["ts"].replace("Z", "+00:00"))
                     - datetime.fromisoformat(a["ts"].replace("Z", "+00:00"))).total_seconds()
    except (AttributeError, TypeError, ValueError):
        return None
    ttl = ttl_ate(ant)
    valor = custo(rew, b["modelo"], ttl, b["ctx"])
    if intervalo > TTL_MINUTOS[ttl] * 60:
        return (f"pausa:{b['ts']}",
                texto_pausa(int(intervalo) // 60, rew // 1000, TEMPO[ttl], valor, plano_aberto(raiz)))
    novo = familia(b["modelo"])
    if a["modelo"] == b["modelo"] or novo is None:
        return None
    return (f"troca:{b['ts']}",
            texto_troca(novo.capitalize(), rew // 1000, valor, b["ctx"], a["modelo"], b["modelo"], raiz))


def situacoes(regrava, planos, ctx, modelo, ttl, amarelo, vermelho, raiz):
    """D2 itens 1 a 6, na ordem do D2. Devolve grupos de (chave, texto): cada grupo e uma situacao, com um item
    por plano na ordem da primeira aparicao. O chamador fica com o primeiro item cuja chave ainda nao foi
    mostrada. Abaixo do primeiro limite so valem o item 3 (B) e o 4 (D); o 1 e o 2 (G e F) vêm de regravacao().
    O texto do item 6 e uma funcao: as pastas de plano so sao lidas quando e ele que sai."""
    acima = ctx > amarelo
    fam = familia(modelo)
    n = ctx // 1000
    grupos = [[regrava]] if regrava else []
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
        def texto():
            return texto_conversa(tamanho, n, TEMPO[ttl], custo(ctx, modelo, ttl), plano_aberto(raiz))

        grupos.append([("faixa:grande" if grande else "faixa:muito-grande", texto)])
    return grupos


def main():
    e = json.load(sys.stdin)
    evento = e.get("hook_event_name")
    tp = e.get("transcript_path") or ""
    if evento not in ("Stop", "UserPromptSubmit") or not tp or not os.path.exists(tp):
        return
    cwd = e.get("cwd") if isinstance(e.get("cwd"), str) and e.get("cwd") else os.getcwd()
    raiz = os.environ.get("CLAUDE_PROJECT_DIR") or cwd
    if instalacao_pela_metade(raiz) or conversa_da_instalacao(tp):
        return
    ctx, modelo, ttl = ler(tp)
    amarelo, vermelho = faixas()
    if evento == "Stop":
        sessao = e.get("session_id")
        ja = mostrado(sessao)
        linhas = carregar(tp)
        antes, depois = partir(linhas)
        regrava = regravacao(antes, depois, amarelo, raiz)
        planos = planos_escritos(depois, cwd)
        partes = []
        for grupo in situacoes(regrava, planos, ctx, modelo, ttl, amarelo, vermelho, raiz):
            achou = next(((chave, texto) for chave, texto in grupo if chave not in ja), None)
            if achou:
                chave, texto = achou
                texto = texto() if callable(texto) else texto
                gravar_mostrado(sessao, ja + [chave])
                partes.append(texto)
                break
        try:
            chamadas = chamadas_principais(linhas)
        except Exception:
            chamadas = []
        try:
            cache = linha_cache(linhas, chamadas)
        except Exception:  # a linha do cache nunca derruba a situacao que ja saiu da memoria
            cache = None
        if cache:
            partes.append(cache)
        try:
            max_ligado = frase_max(chamadas)  # propria: sai sem cache, e o erro dela nao derruba a linha do cache
        except Exception:
            max_ligado = None
        if max_ligado:
            partes.append(max_ligado)
        if partes:
            print(json.dumps({"systemMessage": "\n".join(partes)}))
        return
    # Notificacao de tarefa em segundo plano nao e pedido do usuario: o additionalContext dela so repete o
    # aviso, sem ninguem a quem delegar. Sem o campo prompt no evento, vale o comportamento de sempre.
    if not pedido_do_usuario({"type": "user", "message": {"content": e.get("prompt") or ""}}):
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
