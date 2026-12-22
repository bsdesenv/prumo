#!/usr/bin/env python3
"""Harness do aviso-contexto.py: alimenta o hook como o Stop e o UserPromptSubmit alimentam.

Uso:  python3 .claude/hooks/aviso-contexto.test.py   (de qualquer diretório)

Stop: cala no verde; avisa o usuário (systemMessage) uma linha por vez, a primeira situação ainda não
mostrada na conversa (memória por session_id, num TMPDIR do teste): plano aprovado (B abaixo do primeiro
limite, com o preço do Sonnet; C acima), plano novo no Sonnet (D), plano concluído acima do primeiro limite
(E) e a conversa grande (A, com o /clear e quanto custa voltar de uma pausa), uma vez por faixa, grande e
muito grande. Os planos são os docs/plans/<nome>.md que a resposta escreveu e que existem no cwd do evento. A pausa
que regravou (F) e a troca de modelo que regravou (G), acima do primeiro limite, vêm antes de tudo (D2, D5 e D6).
Toda resposta com horário no transcript termina com a linha do cache (até que horas vale e o que custa reler), depois
da situação ou sozinha; o fuso do teste é fixo (TZ=BRT3). Os casos da situação comparam sem essa linha (sem_cache).
UserPromptSubmit: nunca fala com o usuário, porque a tarefa já está rodando; fora do verde, só o additionalContext
ao modelo, sem memória. Cala com transcript ausente ou quebrado e com evento desconhecido. Nunca: código diferente
de zero, decision ou permissionDecision.
"""

import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime, timedelta, timezone

# Tabela de TESTE: os preços que o medidor usava quando o kit trazia o precos.json. O produto não
# traz preço fixo: esta tabela existe só para as contas do harness continuarem as mesmas. O caminho
# chega ao medidor pela variável PRUMO_PRECOS.
PRECOS_TESTE = json.loads('{"fonte": "https://platform.claude.com/docs/en/about-claude/pricing", "conferido_em": "2026-11-26", "unidade": "US$ por milhão de tokens", "gravacao": {"5m": 1.25, "1h": 2.0}, "modelos": {"claude-opus-5-5": {"entrada": 4, "saida": 20, "leitura": 0.2}, "claude-opus-5": {"entrada": 5, "saida": 25, "leitura": 0.5}, "claude-sonnet-5-5": {"entrada": 2, "saida": 10, "leitura": 0.1}, "claude-sonnet-5": {"entrada": 2, "saida": 10, "leitura": 0.2}, "claude-haiku-5-5": {"entrada": 0.1, "saida": 0.5, "leitura": 0.01, "acima_de": 100000, "acima": {"entrada": 0.5, "saida": 2.5, "leitura": 0.05}}, "claude-haiku-4-5": {"entrada": 1, "saida": 5, "leitura": 0.1}}}')
_precos_teste = tempfile.NamedTemporaryFile("w", suffix="-precos.json", delete=False, encoding="utf-8")
json.dump(PRECOS_TESTE, _precos_teste)
_precos_teste.close()
os.environ["PRUMO_PRECOS"] = _precos_teste.name

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aviso-contexto.py")
VAR = "CLAUDE_CODE_AUTO_COMPACT_WINDOW"
casos = []
saidas = []  # stdout de cada chamada do hook: a prova de que nenhuma mensagem ao usuário tem as palavras proibidas


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


def transcript(tmp, nome, tokens, lixo=False, ts=None, modelo="claude-sonnet-5-5", h1=False,
               pedido=False, ferramenta=False):
    p = os.path.join(tmp, nome)
    ultima = {"message": {"usage": {"input_tokens": 5, "cache_read_input_tokens": tokens - 5 - 1000,
                                    "cache_creation_input_tokens": 1000}}}
    if modelo:
        ultima["message"]["model"] = modelo
    if ts is not None:
        ultima["timestamp"] = ts
    if h1:
        ultima["message"]["usage"]["cache_creation"] = {"ephemeral_1h_input_tokens": 1000}
    with open(p, "w") as f:
        if pedido:
            f.write(json.dumps({"type": "user", "message": {"role": "user", "content": "faça X"}}) + "\n")
        f.write(json.dumps({"message": {"usage": {"input_tokens": 10, "cache_read_input_tokens": 1}}}) + "\n")
        if ferramenta:
            f.write(json.dumps({"type": "assistant", "message": {"content": [
                {"type": "tool_use", "name": "Write", "input": {"file_path": "docs/plans/x.md", "content": "status: aprovado"}}]}}) + "\n")
        f.write(json.dumps(ultima) + "\n")
        if lixo:
            f.write("{quebrado \"usage\"\n")
    return p


def ha(minutos):
    """Timestamp ISO 8601 com Z, como o transcript grava, de minutos atras."""
    return (datetime.now(timezone.utc) - timedelta(minutes=minutos)).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def chamada(caminho=None, entrada=None, janela=None, evento="Stop", sessao=None, temp=None, cwd=None, prompt="x",
            projeto=None):
    """Uma chamada do hook. Cada caso ganha a sua conversa (session_id único), salvo quando passa `sessao`
    para repetir a mesma. O TMPDIR é um diretório do teste: a memória do hook não toca o /tmp real. O cwd do
    evento é o diretório do teste (com um plano aberto), salvo quando passa `cwd`. `projeto` é o CLAUDE_PROJECT_DIR."""
    e = {"session_id": sessao or uuid.uuid4().hex, "hook_event_name": evento, "cwd": cwd or TEMP}
    if evento == "UserPromptSubmit":
        e["prompt"] = prompt
    if evento is None:
        del e["hook_event_name"]
    if caminho is not None:
        e["transcript_path"] = caminho
    ambiente = {k: v for k, v in os.environ.items() if k not in (VAR, "TMPDIR", "CLAUDE_PROJECT_DIR")}  # controlado
    ambiente["TMPDIR"] = temp or TEMP
    ambiente["TZ"] = "BRT3"  # fuso fixo, UTC-3 sem horário de verão (POSIX, sem tzdata): o HH:MM da linha do cache
    if janela is not None:
        ambiente[VAR] = janela
    if projeto is not None:
        ambiente["CLAUDE_PROJECT_DIR"] = projeto
    p = subprocess.run([sys.executable, HOOK], input=entrada if entrada is not None else json.dumps(e),
                       capture_output=True, text=True, env=ambiente)
    saidas.append(p.stdout)
    return p.returncode, p.stdout


def gravar(raiz, rel, texto):
    """Grava raiz/rel, criando as pastas."""
    caminho = os.path.join(raiz, rel)
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


ABERTO = "# Plano\n\n> plano · status: aprovado\n"


def sai(r):
    """JSON da saida do hook, ou None se nao houve saida ou ela nao e um JSON só."""
    try:
        return json.loads(r[1])
    except ValueError:
        return None


def sem_cache(r):
    """A saída de `chamada` sem a linha do cache, que termina toda resposta com horário no transcript: o que sobra é
    a situação (ou nada). Os casos da situação comparam por aqui, e o que provam não muda; a linha tem os casos dela."""
    j = sai(r)
    if not isinstance(j, dict) or "systemMessage" not in j:
        return r
    resto = [x for x in j["systemMessage"].split("\n") if not x.startswith("Cache ativo até ")]
    return (r[0], json.dumps({"systemMessage": "\n".join(resto)}) if resto else "")


def sem_decisao(j):
    return all(k not in s for s in (j, j.get("hookSpecificOutput") or {}) for k in ("decision", "permissionDecision"))


with tempfile.TemporaryDirectory() as tmp:
    TEMP = os.path.join(tmp, "temp")  # TMPDIR de todas as chamadas: a memória do hook fica aqui
    os.makedirs(TEMP)
    gravar(TEMP, "docs/plans/aberto.md", ABERTO)  # os textos que citam plano pedem um plano aberto no projeto

    # Stop: uma linha ao usuário, na conversa grande, uma vez por faixa
    conferir("Stop: verde cala", chamada(transcript(tmp, "v", 100_000)) == (0, ""))
    conferir("Stop: 150k exato cala", chamada(transcript(tmp, "l", 150_000)) == (0, ""))
    amar = chamada(transcript(tmp, "a", 200_000))
    verm = chamada(transcript(tmp, "r", 350_000))
    conferir("Stop: conversa grande avisa", amar[0] == 0 and "Conversa grande (200 mil tokens)" in amar[1])
    conferir("Stop: conversa muito grande avisa",
             verm[0] == 0 and "Conversa muito grande (350 mil tokens)" in verm[1])
    j = sai(amar)
    msg = (j or {}).get("systemMessage", "")
    conferir("Stop: systemMessage com /clear, retome pelo plano sem pasta e a volta em 5 minutos com preço",
             "/clear e retome pelo plano. " in msg and "docs/plans/" not in msg and "Vai parar mais de 5 minutos?" in msg
             and "A volta custa ~US$ 0,50 (a conversa inteira é relida a preço cheio)." in msg)
    conferir("Stop: sem hookSpecificOutput (o evento não leva additionalContext)",
             j is not None and "hookSpecificOutput" not in j)
    conferir("Stop: não traz decision nem permissionDecision", j is not None and sem_decisao(j))
    primeira = chamada(transcript(tmp, "a", 200_000), sessao="uma-vez")
    segunda = chamada(transcript(tmp, "a", 200_000), sessao="uma-vez")
    conferir("Stop: a mesma conversa, na mesma faixa, avisa uma vez",
             "Conversa grande" in primeira[1] and segunda == (0, ""))
    conferir("Stop: a memória fica em TMPDIR/claude-aviso-contexto/<session_id>.json",
             os.path.exists(os.path.join(TEMP, "claude-aviso-contexto", "uma-vez.json")))
    duas = transcript(tmp, "duas", 200_000, pedido=True, ferramenta=True)
    r1 = chamada(duas, sessao="duas")
    duas = transcript(tmp, "duas", 210_000, pedido=True, ferramenta=True)
    r2 = chamada(duas, sessao="duas")
    conferir("Stop: faixa grande com duas respostas, a segunda calada",
             "Conversa grande" in r1[1] and r2 == (0, ""))
    conferir("Stop: /clear abre outra conversa, e a faixa grande fala de novo",
             "Conversa grande" in chamada(transcript(tmp, "duas", 200_000), sessao="depois-do-clear")[1])
    sub1 = chamada(transcript(tmp, "subida", 200_000), sessao="subida")
    sub2 = chamada(transcript(tmp, "subida", 350_000), sessao="subida")
    sub3 = chamada(transcript(tmp, "subida", 360_000), sessao="subida")
    conferir("Stop: passar do segundo limite fala como muito grande, e depois cala",
             "Conversa grande" in sub1[1] and "Conversa muito grande" in sub2[1] and sub3 == (0, ""))
    conferir("Stop: US$ sai de contexto x preço x 1,25 (sonnet 5.5 = 2): 0,50", "US$ 0,50" in amar[1])
    conferir("Stop: gravação de 1 h, US$ × 2,0 (0,80)",
             "US$ 0,80" in chamada(transcript(tmp, "c1h", 200_000, h1=True))[1])
    conferir("Stop: sufixo de data sai antes do preço (opus 5.5 = 4): US$ 1,00",
             "US$ 1,00" in chamada(transcript(tmp, "suf", 200_000, modelo="claude-opus-5-5-20261001"))[1])
    fora = (sai(chamada(transcript(tmp, "fora", 200_000, modelo="outro"))) or {}).get("systemMessage", "")
    conferir("Stop: modelo fora da tabela: sem US$ e sem chute, a frase sem valor",
             "US$" not in fora and "A volta relê a conversa inteira a preço cheio." in fora)

    # memória ilegível ou que não grava: sai calada, e o aviso sai do mesmo jeito
    ilegivel = os.path.join(TEMP, "claude-aviso-contexto")
    os.makedirs(ilegivel, exist_ok=True)
    with open(os.path.join(ilegivel, "lixo.json"), "w") as f:
        f.write("{quebrado")
    ilegivel_r = chamada(transcript(tmp, "a", 200_000), sessao="lixo")
    conferir("memória ilegível: o aviso sai e o código é zero",
             ilegivel_r[0] == 0 and "Conversa grande" in ilegivel_r[1])
    sem_gravar = os.path.join(tmp, "sem-gravar")
    os.makedirs(sem_gravar)
    with open(os.path.join(sem_gravar, "claude-aviso-contexto"), "w") as f:
        f.write("arquivo no lugar da pasta da memória")
    r = chamada(transcript(tmp, "a", 200_000), sessao="sem-gravar", temp=sem_gravar)
    conferir("memória que não grava: o aviso sai, sem erro e com código zero",
             r[0] == 0 and "Conversa grande" in r[1])

    # TTL e preço: a última chamada principal que gravou cache manda; sidechain não entra em nada
    def uso(cc, cc1h=0, modelo="claude-sonnet-5-5", sidechain=False, tokens=200_000):
        """Linha com usage: cc tokens gravados, dos quais cc1h a 1 h (usage.cache_creation)."""
        u = {"input_tokens": 5, "cache_read_input_tokens": tokens - 5 - cc, "cache_creation_input_tokens": cc}
        if cc1h:
            u["cache_creation"] = {"ephemeral_1h_input_tokens": cc1h}
        r = {"message": {"model": modelo, "usage": u}}
        if sidechain:
            r["isSidechain"] = True
        return r

    def seq(nome, *linhas):
        p = os.path.join(tmp, nome)
        with open(p, "w") as f:
            for r in linhas:
                f.write(json.dumps(r) + "\n")
        return p

    def msg_stop(caminho):
        return (sai(chamada(caminho)) or {}).get("systemMessage", "")

    s5 = msg_stop(seq("t5", uso(1000)))
    conferir("TTL (a): só gravação 5m → 5 minutos e volta a US$ 0,50 (×1,25)",
             "Vai parar mais de 5 minutos?" in s5 and "US$ 0,50" in s5)
    s1h = msg_stop(seq("t1h", uso(1000, cc1h=1000)))
    conferir("TTL (b): só gravação 1h → 1 hora e volta a US$ 0,80 (×2,0)",
             "Vai parar mais de 1 hora?" in s1h and "US$ 0,80" in s1h)
    conferir("TTL (c): 1h e depois 5m → 5 minutos",
             "Vai parar mais de 5 minutos?" in msg_stop(seq("t1h5m", uso(1000, cc1h=1000), uso(1000))))
    sem_preco = msg_stop(seq("d", uso(1000, modelo="claude-opus-5-6")))
    conferir("preço (d): modelo desconhecido claude-opus-5-6 → sem US$, a frase sem valor",
             "US$" not in sem_preco and "A volta relê a conversa inteira a preço cheio." in sem_preco)
    conferir("preço (d): sem preço, o ? só aparece nas duas perguntas do texto A",
             sem_preco.count("?") == 2)
    conferir("preço (e): claude-opus-5-5 → entrada 4, US$ 1,00 (×1,25)",
             "US$ 1,00" in msg_stop(seq("e", uso(1000, modelo="claude-opus-5-5"))))
    conferir("TTL (f): sidechain 1h depois de principal 5m → 5 minutos",
             "Vai parar mais de 5 minutos?" in msg_stop(seq("f", uso(1000), uso(1000, cc1h=1000, sidechain=True))))

    # UserPromptSubmit: a tarefa já está rodando, então nada ao usuário, e nada entra na memória
    up = sai(chamada(transcript(tmp, "a", 200_000), evento="UserPromptSubmit"))
    conferir("UserPromptSubmit: a faixa grande não fala com o usuário", up is not None and "systemMessage" not in up)
    h = (up or {}).get("hookSpecificOutput") or {}
    conferir("UserPromptSubmit: additionalContext no evento certo, com a delegação",
             h.get("hookEventName") == "UserPromptSubmit" and "Contexto em 200k" in h.get("additionalContext", "")
             and "subagente" in h["additionalContext"])
    notif = chamada(transcript(tmp, "a", 200_000), evento="UserPromptSubmit",
                    prompt="<task-notification>\n<task-id>t1</task-id>\n<status>completed</status>\n</task-notification>")
    conferir("UserPromptSubmit: notificação de tarefa em segundo plano não injeta o aviso (saída vazia)",
             notif == (0, ""))
    conferir("UserPromptSubmit: o pedido de verdade, depois do cabeçalho da notificação, segue avisando",
             "Contexto em 200k" in chamada(transcript(tmp, "a", 200_000), evento="UserPromptSubmit",
                                           prompt="veja o <task-notification> acima e continue")[1])
    conferir("UserPromptSubmit: o texto ao modelo é o de antes, letra por letra",
             h.get("additionalContext") == "Contexto em 200k. Delegue toda leitura e execução a subagente "
             "(spec/roteamento.md, Quem executa) e não leia arquivo inteiro na sessão principal. Não peça /clear "
             "ao usuário: o aviso saiu para ele no fim da resposta anterior.")
    conferir("UserPromptSubmit: o modelo não repete o /clear ao usuário",
             "Não peça /clear" in h.get("additionalContext", ""))
    chamada(transcript(tmp, "ups", 200_000), evento="UserPromptSubmit", sessao="ups")
    depois_ups = chamada(transcript(tmp, "ups", 200_000), sessao="ups")
    conferir("UserPromptSubmit não grava a memória: o Stop da mesma conversa ainda avisa",
             "Conversa grande" in depois_ups[1])
    conferir("UserPromptSubmit: não traz decision nem permissionDecision", up is not None and sem_decisao(up))
    conferir("UserPromptSubmit: verde cala",
             chamada(transcript(tmp, "v", 100_000), evento="UserPromptSubmit") == (0, ""))
    conferir("UserPromptSubmit: pausa de 61 min abaixo do amarelo cala (cache vencido não avisa no meio)",
             chamada(transcript(tmp, "c61", 60_000, ts=ha(61)), evento="UserPromptSubmit") == (0, ""))
    conferir("evento desconhecido cala", chamada(transcript(tmp, "a", 200_000), evento="PreToolUse") == (0, ""))
    conferir("sem hook_event_name cala", chamada(transcript(tmp, "a", 200_000), evento=None) == (0, ""))

    # faixas pela janela de autocompact, como no statusline
    conferir("janela 200000: 120k cala", chamada(transcript(tmp, "j120", 120_000), janela="200000") == (0, ""))
    conferir("janela 200000: 121k é conversa grande",
             "Conversa grande (121 mil tokens)" in chamada(transcript(tmp, "j121", 121_000), janela="200000")[1])
    conferir("janela 200000: 161k é conversa muito grande",
             "Conversa muito grande (161 mil tokens)" in chamada(transcript(tmp, "j161", 161_000), janela="200000")[1])
    conferir("sem a variável, 121k cala", chamada(transcript(tmp, "j121s", 121_000)) == (0, ""))
    conferir("variável inválida (abc e 0): 150k cala",
             chamada(transcript(tmp, "g150", 150_000), janela="abc") == (0, "")
             and chamada(transcript(tmp, "g150z", 150_000), janela="0") == (0, ""))

    # falha sai com zero e calada
    conferir("linha quebrada no transcript é ignorada",
             "Conversa grande (200 mil tokens)" in chamada(transcript(tmp, "q", 200_000, True))[1])
    conferir("transcript ausente cala", chamada(os.path.join(tmp, "nao-existe")) == (0, ""))
    conferir("sem transcript_path cala", chamada() == (0, ""))
    vazio = os.path.join(tmp, "vazio")
    open(vazio, "w").write("{\n\nlixo\n")
    conferir("transcript malformado cala", chamada(vazio) == (0, ""))
    conferir("entrada quebrada sai com zero e calada", chamada(entrada="{") == (0, ""))
    conferir("entrada vazia sai com zero e calada", chamada(entrada="") == (0, ""))
    conferir("entrada que não é objeto sai com zero e calada", chamada(entrada="[1]") == (0, ""))

    # D2 (T-802): os planos que a resposta escreveu, com o status no disco; o cwd do evento é o projeto de teste
    proj = os.path.join(tmp, "proj")
    os.makedirs(os.path.join(proj, "docs", "plans"))
    gravar(proj, "docs/plans/aberto.md", ABERTO)
    PLANO = "docs/plans/x.md"

    def plano(status, nome="x.md"):
        """docs/plans/<nome> no disco do projeto, com o status na linha 3 (o hook lê as 6 primeiras)."""
        with open(os.path.join(proj, "docs", "plans", nome), "w", encoding="utf-8") as f:
            f.write(f"# Plano\n\nstatus: {status}\n\ncorpo\n")
        return f"docs/plans/{nome}"

    def ferr(nome, **entrada):
        return {"type": "tool_use", "name": nome, "input": entrada}

    def edita(novo):
        return ferr("Edit", file_path=PLANO, old_string="corpo", new_string=novo)

    def rodada(nome, tokens, modelo, *itens, sessao=None, pedir=True):
        """Stop de uma resposta: o pedido do usuário (se pedir), a resposta com as chamadas, o retorno delas (um
        tool_result e uma task-notification, que não são pedido: só com chamadas) e o usage (tokens)."""
        pedido = [{"type": "user", "message": {"role": "user", "content": "faça X"}}] if pedir else []
        retorno = [{"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "t1", "content": "ok"}]}},
            {"type": "user", "message": {"role": "user",
                                         "content": "<task-notification>pronto</task-notification>"}}] if itens else []
        linhas = pedido + [{"type": "assistant", "message": {"content": list(itens)}}] + retorno + [
            uso(1000, modelo=modelo, tokens=tokens)]
        return chamada(seq(nome, *linhas), sessao=sessao, cwd=proj)

    aprova = edita("status: aprovado")
    sonnet_entrada = PRECOS_TESTE["modelos"]["claude-sonnet-5-5"]["entrada"]
    v_b = f"{100_000 / 1e6 * sonnet_entrada * PRECOS_TESTE['gravacao']['5m']:.2f}".replace(".", ",")  # 0,25

    # 1. B e C: plano aprovado no Opus
    plano("aprovado")
    b = rodada("pb", 100_000, "claude-opus-5-5", aprova)
    conferir("B: aprovado no Opus, abaixo do primeiro limite: texto B inteiro, com o preço do Sonnet",
             sai(b) == {"systemMessage": f'Plano aprovado. Troque para o Sonnet agora (custa ~US$ {v_b}, uma vez):'
                                         f' /model sonnet e diga "execute o plano {PLANO}".'})
    plano("aprovado")
    b_sem = rodada("pbs", 100_000, "claude-opus-5-6", aprova)
    conferir("B sem preço do Sonnet (opus-5-6, fora da tabela): forma sem custo, sem US$ nem ?",
             sai(b_sem) == {"systemMessage": f'Plano aprovado. Troque para o Sonnet agora: /model sonnet e diga'
                                             f' "execute o plano {PLANO}".'})
    plano("aprovado")
    c = rodada("pc", 200_000, "claude-opus-5-5", aprova)
    conferir("C: o mesmo acima do primeiro limite: texto C inteiro",
             sai(c) == {"systemMessage": f'Plano aprovado, com a conversa grande (200 mil tokens). Para executar mais'
                                         f' barato: /clear, /model sonnet e diga "execute o plano {PLANO}".'})

    # 2. aprovado no Sonnet não é B nem C
    plano("aprovado")
    sb = rodada("psb", 100_000, "claude-sonnet-5-5", aprova)
    conferir("aprovado no Sonnet, abaixo do primeiro limite: calado", sb == (0, ""))
    plano("aprovado")
    sa = rodada("psa", 200_000, "claude-sonnet-5-5", aprova)
    msg_sa = (sai(sa) or {}).get("systemMessage", "")
    conferir("aprovado no Sonnet, acima do primeiro limite: sai o A, não o B nem o C",
             "Conversa grande (200 mil tokens)" in msg_sa and "Plano aprovado" not in msg_sa)

    # 3. D: plano novo escrito no Sonnet (vale em qualquer contexto); no Opus, calado
    plano("proposto")
    dn = rodada("pdn", 100_000, "claude-sonnet-5-5", ferr("Write", file_path=PLANO, content="status: proposto"))
    conferir("D: Write de plano proposto no Sonnet: texto D inteiro",
             sai(dn) == {"systemMessage": f'Plano novo feito no Sonnet. Para desenhar, use o Opus, de preferência após'
                                          f' /clear: /clear, /model opus e diga "revise o plano {PLANO}".'})
    plano("proposto")
    dn_alto = rodada("pdna", 200_000, "claude-sonnet-5-5", ferr("Write", file_path=PLANO, content="status: proposto"))
    conferir("D também acima do primeiro limite: sai o D, não o A",
             "Plano novo feito no Sonnet" in (sai(dn_alto) or {}).get("systemMessage", ""))
    plano("proposto")
    do = rodada("pdo", 100_000, "claude-opus-5-5", ferr("Write", file_path=PLANO, content="status: proposto"))
    conferir("D: o mesmo Write no Opus: calado", do == (0, ""))
    plano("proposto", nome="README.md")
    rd = rodada("prd", 100_000, "claude-sonnet-5-5", ferr("Write", file_path="docs/plans/README.md", content="status: proposto"))
    conferir("D: README.md de docs/plans não é plano: calado", rd == (0, ""))

    # 4. E: plano concluído acima do primeiro limite, em qualquer modelo; abaixo, calado
    plano("concluído")
    ec = rodada("pe", 200_000, "claude-sonnet-5-5", edita("status: concluído"))
    conferir("E: plano concluído acima do primeiro limite: texto E, e não o A",
             sai(ec) == {"systemMessage": "Plano concluído, com a conversa grande (200 mil tokens). Antes da próxima"
                                          " tarefa, /clear: o plano guarda o que importa."})
    plano("concluído")
    eo = rodada("peo", 200_000, "claude-opus-5-5", edita("status: concluído"))
    conferir("E também no Opus acima do primeiro limite", "Plano concluído, com a conversa grande" in (sai(eo) or {}).get("systemMessage", ""))
    plano("concluído")
    eb = rodada("peb", 100_000, "claude-sonnet-5-5", edita("status: concluído"))
    conferir("E abaixo do primeiro limite: calado", eb == (0, ""))

    # 5. retoque em outra seção de plano aprovado não fala
    plano("aprovado")
    rt = rodada("prt", 100_000, "claude-opus-5-5", edita("Passo 1, ajustado"))
    conferir("retocar outra seção de plano aprovado (sem status: aprovado no new_string): calado", rt == (0, ""))

    # 6. segunda resposta, mesmo plano aprovado, mesma conversa: calada
    plano("aprovado")
    ap1 = rodada("p2a", 100_000, "claude-opus-5-5", aprova, sessao="mesma-conversa")
    ap2 = rodada("p2b", 100_000, "claude-opus-5-5", aprova, sessao="mesma-conversa")
    conferir("segunda resposta com o mesmo plano aprovado, na mesma conversa: calada",
             "Plano aprovado. Troque" in (sai(ap1) or {}).get("systemMessage", "") and ap2 == (0, ""))

    # 7. D5 (T-803): a pausa (F) e a troca de modelo (G) que regravaram a conversa grande; a linha vem antes de tudo
    PEDIDO_L = {"type": "user", "message": {"role": "user", "content": "faça X"}}
    ANT, UM, DOIS, DEZ = ("2026-12-05T10:00:00.000Z", "2026-12-05T10:01:00.000Z",
                          "2026-12-05T10:02:00.000Z", "2026-12-05T10:10:00.000Z")
    SON, OPU = "claude-sonnet-5-5", "claude-opus-5-5"

    def uso_em(ts, tokens, cc, modelo):
        """Linha com usage e timestamp: contexto `tokens`, dos quais `cc` gravados."""
        r = uso(cc, modelo=modelo, tokens=tokens)
        r["timestamp"] = ts
        return r

    def tc(nome, *linhas, sessao=None):
        """Os casos da situação (F, G e as pausas): sem a linha do cache, que tem os casos dela abaixo."""
        return sem_cache(chamada(seq(nome, *linhas), sessao=sessao, cwd=proj))

    # F: pausa de 10 min, com a conversa de 200 mil que regravou tudo (gravação de 5 min, Sonnet: US$ 0,50)
    pausa = tc("pau", uso_em(ANT, 200_005, 1000, SON), PEDIDO_L, uso_em(DEZ, 200_005, 200_000, SON))
    conferir("F: pausa de 10 min que regravou 200 mil: texto F inteiro, com os minutos, o regravado e o US$",
             sai(pausa) == {"systemMessage": "A pausa de 10 min fez esta resposta reler 200 mil tokens a preço cheio"
                                             " (~US$ 0,50). Vai parar mais de 5 minutos de novo? /clear antes de sair"
                                             " e, ao voltar, retome pelo plano."})

    # G: troca de Opus para Sonnet, que regravou; a conta da D6 é refeita aqui com a leitura da tabela de teste
    v_troca = 200_000 / 1e6 * PRECOS_TESTE["modelos"][SON]["entrada"] * PRECOS_TESTE["gravacao"]["5m"]
    v_txt = f"{v_troca:.2f}".replace(".", ",")
    k_conta = math.ceil(v_troca / (200_005 / 1e6 * (PRECOS_TESTE["modelos"][OPU]["leitura"]
                                                    - PRECOS_TESTE["modelos"][SON]["leitura"])))
    conferir("G: a conta da D6 dá 25 respostas (0,50 ÷ 0,020005 por resposta)", k_conta == 25)
    troca_s = tc("tro-s", uso_em(ANT, 200_005, 1000, OPU), PEDIDO_L, uso_em(UM, 200_005, 200_000, SON))
    conferir("G: troca para o Sonnet que regravou: texto G inteiro, com as respostas da D6",
             sai(troca_s) == {"systemMessage": f"A troca para o Sonnet releu 200 mil tokens a preço cheio"
                                             f" (~US$ {v_txt}). Compensa se a conversa seguir por mais ~{k_conta}"
                                             " respostas; se não, troque depois de um /clear."})

    # G: a volta ao Opus, de leitura mais cara, é a outra forma: sem conta, com o preço do Opus (4 × 1,25 = 1,00)
    troca_o = tc("tro-o", uso_em(ANT, 200_005, 1000, SON), PEDIDO_L, uso_em(UM, 200_005, 200_000, OPU))
    conferir("G: volta ao Opus que regravou: a outra forma do G, sem conta de respostas",
             sai(troca_o) == {"systemMessage": "A troca para o Opus releu 200 mil tokens a preço cheio (~US$ 1,00)."
                                             " Com a conversa grande, troque depois de um /clear e retome pelo plano."})

    # O Fable conta como Opus (decisão do dono, 09/12/2026): a saída do aviso para o Fable é a do Opus
    FAB = "claude-fable-5-5"
    ap_o = rodada("pfo", 100_000, OPU, aprova)
    ap_f = rodada("pff", 100_000, FAB, aprova)
    conferir("fable: o aviso de plano aprovado é o do opus, letra por letra",
             sai(ap_o) is not None and sai(ap_o) == sai(ap_f))
    apa_o = rodada("pfoa", 200_000, OPU, aprova)
    apa_f = rodada("pffa", 200_000, FAB, aprova)
    conferir("fable: o aviso de plano aprovado com a conversa grande é o do opus, letra por letra",
             sai(apa_o) is not None and sai(apa_o) == sai(apa_f))
    tro_f = tc("tro-f", uso_em(ANT, 200_005, 1000, SON), PEDIDO_L, uso_em(UM, 200_005, 200_000, FAB))
    conferir("fable: a troca para o fable que regravou avisa como a troca para o opus (o texto diz Opus)",
             "A troca para o Opus releu 200 mil tokens a preço cheio" in (sai(tro_f) or {}).get("systemMessage", ""))

    # ordem: troca e plano aprovado na mesma resposta, no Opus: sai só a linha G
    plano("aprovado")
    ordem = tc("ordem", uso_em(ANT, 200_005, 1000, SON), PEDIDO_L,
               {"type": "assistant", "message": {"content": [aprova]}}, uso_em(UM, 200_005, 200_000, OPU))
    conferir("troca e plano aprovado na mesma resposta: sai só a linha G",
             sai(ordem) == {"systemMessage": "A troca para o Opus releu 200 mil tokens a preço cheio (~US$ 1,00)."
                                             " Com a conversa grande, troque depois de um /clear e retome pelo plano."})

    # troca para modelo fora da tabela: sem preço e sem leitura, a outra forma sem valor
    fora = tc("tro-f", uso_em(ANT, 200_005, 1000, OPU), PEDIDO_L, uso_em(UM, 200_005, 200_000, "claude-sonnet-5-6"))
    conferir("troca para modelo fora da tabela: sem US$ e sem conta, a outra forma",
             sai(fora) == {"systemMessage": "A troca para o Sonnet releu 200 mil tokens a preço cheio. Com a conversa"
                                            " grande, troque depois de um /clear e retome pelo plano."})

    # pausa curta e sem regravação: caladas. A conversa grande fala uma vez antes, para o teste ser só de F e G.
    sessao_pc = "pausa-curta"
    grande_pc = chamada(seq("pc-a", uso_em(ANT, 200_005, 1000, SON)), sessao=sessao_pc, cwd=proj)
    conferir("pausa curta: a conversa grande fala antes, uma vez, nesta conversa", "Conversa grande" in grande_pc[1])
    curta = tc("pc-b", uso_em(ANT, 200_005, 1000, SON), PEDIDO_L, uso_em(DOIS, 200_005, 200_000, SON), sessao=sessao_pc)
    conferir("pausa curta (2 min, dentro do TTL) que regravou: calada", curta == (0, ""))
    sem_regrava = tc("pc-c", uso_em(ANT, 200_005, 1000, SON), PEDIDO_L, uso_em(DEZ, 200_005, 0, SON), sessao=sessao_pc)
    conferir("pausa de 10 min sem regravação: calada", sem_regrava == (0, ""))
    sem_horario = tc("pc-e", uso_em(ANT, 200_005, 1000, SON), PEDIDO_L, uso(200_000, modelo=SON, tokens=200_005),
                     sessao=sessao_pc)
    conferir("sem horário na chamada da resposta: calada, e não vira pausa", sem_horario == (0, ""))
    abaixo = tc("pc-d", uso_em(ANT, 100_005, 1000, SON), PEDIDO_L, uso_em(DEZ, 100_005, 100_000, SON))
    conferir("pausa de 10 min que regravou, abaixo do primeiro limite: calada", abaixo == (0, ""))

    # Revisão de fechamento do 051226-1 (AC-801 a AC-806): um caso por mutação pedida, cada um com o número do item
    def uso_em_1h(ts, tokens, cc, modelo):
        """Linha com usage e timestamp: `cc` tokens gravados, todos a 1 h (usage.cache_creation)."""
        r = uso(cc, cc1h=cc, modelo=modelo, tokens=tokens)
        r["timestamp"] = ts
        return r

    def b_txt(p):
        return (f'Plano aprovado. Troque para o Sonnet agora (custa ~US$ {v_b}, uma vez): /model sonnet e diga'
                f' "execute o plano {p}".')

    PED_L = {"type": "user", "message": {"role": "user", "content": "faça X"}}
    ASSIS_TXT = {"type": "assistant", "message": {"content": [{"type": "text", "text": "ok"}]}}
    UMA_HORA_E_UM = "2026-12-05T11:01:00.000Z"  # 61 min depois de ANT
    OPUS6 = "claude-opus-5-6"  # fora da tabela de preços

    # (1) ctx:107,112: tool_result e task-notification depois do tool_use não são pedido do usuário
    plano("aprovado")
    ret = rodada("ret-1", 100_000, OPU, aprova)
    conferir("(1) tool_result e task-notification depois do tool_use: o plano aprovado continua detectado",
             sai(ret) == {"systemMessage": b_txt(PLANO)})

    # (2) ctx:176: file_path absoluto dentro do projeto conta como plano, com a chave relativa ao cwd
    plano("aprovado")
    ab = rodada("abs-2", 100_000, OPU, ferr("Edit", file_path=os.path.join(proj, PLANO), old_string="corpo",
                                            new_string="status: aprovado"))
    conferir("(2) file_path absoluto: texto B com o plano relativo ao projeto", sai(ab) == {"systemMessage": b_txt(PLANO)})

    # (3) ctx:173,181: aprovação por Write, e por MultiEdit
    plano("aprovado")
    wr = rodada("wr-3", 100_000, OPU, ferr("Write", file_path=PLANO, content="status: aprovado"))
    conferir("(3) aprovação por Write: texto B inteiro", sai(wr) == {"systemMessage": b_txt(PLANO)})
    plano("aprovado")
    me = rodada("me-3", 100_000, OPU, ferr("MultiEdit", file_path=PLANO,
                                           edits=[{"old_string": "corpo", "new_string": "status: aprovado"}]))
    conferir("(3) aprovação por MultiEdit: texto B inteiro", sai(me) == {"systemMessage": b_txt(PLANO)})

    # (4) ctx:407: aprovação de resposta anterior, seguida de pedido novo, cala: só a resposta que acabou de sair conta
    plano("aprovado")
    antes_4 = tc("antes-4", PED_L, {"type": "assistant", "message": {"content": [aprova]}}, uso_em(ANT, 100_005, 1000, OPU),
                 PED_L, ASSIS_TXT, uso_em(DEZ, 100_005, 1000, OPU))
    conferir("(4) plano aprovado em resposta anterior, pedido novo depois: calado", antes_4 == (0, ""))

    # (5) ctx:411: planos A, B e A de novo na mesma conversa: o A não repete (a memória soma, não troca)
    s5 = "tres-planos"
    plano("aprovado")
    pa1 = rodada("pa1-5", 100_000, OPU, aprova, sessao=s5)
    plano("aprovado", nome="y.md")
    pb1 = rodada("pb1-5", 100_000, OPU, ferr("Edit", file_path="docs/plans/y.md", old_string="corpo",
                                            new_string="status: aprovado"), sessao=s5)
    plano("aprovado")
    pa2 = rodada("pa2-5", 100_000, OPU, aprova, sessao=s5)
    conferir("(5) planos A, B e A de novo na mesma conversa: A avisa, B avisa, e o A não volta",
             sai(pa1) == {"systemMessage": b_txt(PLANO)}
             and sai(pb1) == {"systemMessage": b_txt("docs/plans/y.md")} and pa2 == (0, ""))

    # (6) ctx:357: TTL de 1 h. Pausa de 10 min com cache de 1 h cala; 61 min fala, com F e "1 hora"
    s6 = "ttl-1h"
    tc("ttl1h-a", uso_em_1h(ANT, 200_005, 1000, SON), sessao=s6)  # a conversa grande fala antes, uma vez
    ttl_10 = tc("ttl1h-b", uso_em_1h(ANT, 200_005, 1000, SON), PED_L, uso_em_1h(DEZ, 200_005, 200_000, SON), sessao=s6)
    conferir("(6) cache de 1 h com pausa de 10 min: calada", ttl_10 == (0, ""))
    ttl_61 = tc("ttl1h-c", uso_em_1h(ANT, 200_005, 1000, SON), PED_L, uso_em_1h(UMA_HORA_E_UM, 200_005, 200_000, SON))
    conferir("(6) cache de 1 h com pausa de 61 min: texto F com 1 hora",
             sai(ttl_61) == {"systemMessage": "A pausa de 61 min fez esta resposta reler 200 mil tokens a preço cheio"
                                             " (~US$ 0,80). Vai parar mais de 1 hora de novo? /clear antes de sair e,"
                                             " ao voltar, retome pelo plano."})

    # (7) ctx:345-346: regravado é gravação menos o crescimento, e cai abaixo da metade do contexto anterior
    cresce = tc("cresce-7", uso_em(ANT, 120_000, 1000, SON), PED_L, uso_em(DEZ, 200_000, 160_000, SON))
    conferir("(7) contexto que cresce: regravado de 80 mil (160 mil gravados menos 80 mil de crescimento)",
             sai(cresce) == {"systemMessage": "A pausa de 10 min fez esta resposta reler 80 mil tokens a preço cheio"
                                             " (~US$ 0,20). Vai parar mais de 5 minutos de novo? /clear antes de sair"
                                             " e, ao voltar, retome pelo plano."})
    s7 = "gravacao-pequena"
    tc("peq-a-7", uso_em(ANT, 200_005, 1000, SON), sessao=s7)  # a conversa grande fala antes, para o teste ser só do limiar
    peq = tc("peq-b-7", uso_em(ANT, 200_005, 1000, SON), PED_L, uso_em(DEZ, 200_005, 5_000, SON), sessao=s7)
    conferir("(7) gravação pequena (5 mil) após pausa de 10 min, abaixo da metade do contexto: calada", peq == (0, ""))

    # (8) ctx:315: F com modelo fora da tabela: a frase sai sem valor, sem "(~US$ ?)"
    sem_f = tc("sem-f-8", uso_em(ANT, 200_005, 1000, OPUS6), PED_L, uso_em(DEZ, 200_005, 200_000, OPUS6))
    conferir("(8) pausa com modelo fora da tabela: texto F inteiro, sem US$ e sem ?",
             sai(sem_f) == {"systemMessage": "A pausa de 10 min fez esta resposta reler 200 mil tokens a preço cheio."
                                             " Vai parar mais de 5 minutos de novo? /clear antes de sair e, ao voltar,"
                                             " retome pelo plano."})

    # (9) ctx:268: texto A inteiro, com preço e sem preço (a frase "Para não pagar" faz parte dele)
    a_com = msg_stop(seq("a-com-9", uso(1000)))
    conferir("(9) texto A inteiro, com preço",
             a_com == "Conversa grande (200 mil tokens). Tarefa nova? /clear e retome pelo plano."
                      " Vai parar mais de 5 minutos? A volta custa ~US$ 0,50 (a conversa inteira é relida a preço"
                      " cheio). Para não pagar: /clear antes de sair e, ao voltar, retome pelo plano.")
    a_sem = msg_stop(seq("a-sem-9", uso(1000, modelo=OPUS6)))
    conferir("(9) texto A inteiro, sem preço",
             a_sem == "Conversa grande (200 mil tokens). Tarefa nova? /clear e retome pelo plano."
                      " Vai parar mais de 5 minutos? A volta relê a conversa inteira a preço cheio. Para não pagar:"
                      " /clear antes de sair e, ao voltar, retome pelo plano.")

    # (11) ctx:380,385: D exige Write; D vale com rascunho; E não fala com retoque de outra seção
    plano("proposto")
    d_edit = rodada("d-edit-11", 100_000, SON, ferr("Edit", file_path=PLANO, old_string="corpo",
                                                    new_string="status: proposto"))
    conferir("(11) D exige Write: Edit de plano proposto no Sonnet é calado", d_edit == (0, ""))
    plano("rascunho")
    d_rasc = rodada("d-rasc-11", 100_000, SON, ferr("Write", file_path=PLANO, content="status: rascunho"))
    conferir("(11) D com status rascunho: texto D inteiro",
             sai(d_rasc) == {"systemMessage": f'Plano novo feito no Sonnet. Para desenhar, use o Opus, de preferência'
                                             f' após /clear: /clear, /model opus e diga "revise o plano {PLANO}".'})
    s11 = "retoque-concluido"
    e_a = rodada("e-a-11", 200_000, SON, sessao=s11)  # a conversa grande fala antes, uma vez
    plano("concluído")
    e_ret = rodada("e-b-11", 200_000, SON, edita("Passo 1, ajustado"), sessao=s11)
    conferir("(11) retoque em outra seção de plano concluído, acima do limite: calado",
             "Conversa grande" in e_a[1] and e_ret == (0, ""))

    # A linha do cache termina toda resposta com horário no transcript: o fuso do teste é BRT3 (UTC-3), então o
    # vencimento de 11:00Z sai como 08:00. Início = a linha principal anterior à chamada, não a gravação da resposta.
    def uso_id(ts, tokens, cc, modelo, mid, h1=False, sidechain=False):
        """Linha com usage, timestamp e message.id: `cc` tokens gravados (a 1 h, se h1)."""
        r = uso(cc, cc1h=cc if h1 else 0, modelo=modelo, tokens=tokens, sidechain=sidechain)
        r["timestamp"], r["message"]["id"] = ts, mid
        return r

    def ped_t(ts):
        return {"type": "user", "timestamp": ts, "message": {"role": "user", "content": "faça X"}}

    def ret_t(ts):
        return {"type": "user", "timestamp": ts, "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "t1", "content": "ok"}]}}

    def linha_c(hhmm, resto):
        return (f"Cache ativo até {hhmm}. Depois desse horário, use /clear: outra mensagem faria o agente reler todo"
                f" o contexto ({resto}).")

    def so_linha(nome, *linhas):
        return sai(chamada(seq(nome, *linhas), cwd=proj))

    T0, T5, T30 = "2026-12-05T10:00:00.000Z", "2026-12-05T10:00:05.000Z", "2026-12-05T10:30:00.000Z"
    # (a) 1 h: início 10:00Z + 60 min = 11:00Z = 08:00; 100 mil tokens, 100005/1e6 x 2 x 2,0 = 0,40
    conferir("linha do cache (a): 1 h, o horário, os tokens e o custo, e só ela",
             so_linha("lc-a", ped_t(T0), uso_em_1h(T5, 100_005, 1000, SON))
             == {"systemMessage": linha_c("08:00", "100 mil tokens, ~US$ 0,40")})
    # (b) 5m: 10:05Z = 07:05; 100005/1e6 x 2 x 1,25 = 0,25
    conferir("linha do cache (b): 5 minutos, 07:05 e US$ 0,25",
             so_linha("lc-b", ped_t(T0), uso_em(T5, 100_005, 1000, SON))
             == {"systemMessage": linha_c("07:05", "100 mil tokens, ~US$ 0,25")})
    # (c) modelo fora da tabela: sem custo
    conferir("linha do cache (c): modelo fora da tabela, sem custo",
             so_linha("lc-c", ped_t(T0), uso_em(T5, 100_005, 1000, OPUS6))
             == {"systemMessage": linha_c("07:05", "100 mil tokens")})
    # (d) pausa de 10 min + linha do cache, nessa ordem; o pedido saiu 10:09:58, 5m: 10:14:58Z = 07:14
    texto_f = ("A pausa de 10 min fez esta resposta reler 200 mil tokens a preço cheio (~US$ 0,50). Vai parar mais de"
               " 5 minutos de novo? /clear antes de sair e, ao voltar, retome pelo plano.")
    conferir("linha do cache (d): a pausa e depois a linha, em duas linhas, nessa ordem",
             so_linha("lc-d", uso_em(ANT, 200_005, 1000, SON), ped_t("2026-12-05T10:09:58.000Z"),
                      uso_em(DEZ, 200_005, 200_000, SON))
             == {"systemMessage": texto_f + "\n" + linha_c("07:14", "200 mil tokens, ~US$ 0,50")})
    # (e) sem timestamp, sem linha
    conferir("linha do cache (e): sem timestamp na chamada, sem linha", chamada(seq("lc-e", uso(1000, tokens=100_005)),
                                                                              cwd=proj) == (0, ""))
    # (f) sidechain não muda a linha: nem como linha anterior, nem como última chamada, nem no TTL
    conferir("linha do cache (f): entradas sidechain não mudam a linha",
             so_linha("lc-f", ped_t(T0), uso_id("2026-12-05T10:00:03.000Z", 300_000, 1000, OPU, "s1", h1=True,
                                                sidechain=True),
                      uso_em(T5, 100_005, 1000, SON), uso_id(T30, 300_000, 1000, OPU, "s2", h1=True, sidechain=True))
             == {"systemMessage": linha_c("07:05", "100 mil tokens, ~US$ 0,25")})
    # (g) geração longa: pedido 10:00, resposta gravada 10:03 (duas linhas do mesmo id), 1 h: 11:00Z = 08:00, não 08:03
    conferir("linha do cache (g): geração longa, o horário parte do pedido e não da gravação da resposta",
             so_linha("lc-g", ped_t(T0), uso_id("2026-12-05T10:02:00.000Z", 100_005, 1000, SON, "m1", h1=True),
                      uso_id("2026-12-05T10:03:00.000Z", 100_005, 1000, SON, "m1", h1=True))
             == {"systemMessage": linha_c("08:00", "100 mil tokens, ~US$ 0,40")})
    # (h) nenhuma leitura nem gravação de cache na conversa: sem linha
    sem_cache_nenhum = {"timestamp": T5, "message": {"model": SON, "id": "m1", "usage": {"input_tokens": 50_000}}}
    conferir("linha do cache (h): nenhum cache na conversa, sem linha",
             chamada(seq("lc-h", ped_t(T0), sem_cache_nenhum), cwd=proj) == (0, ""))
    # (j) com ferramenta: a segunda chamada parte do retorno da ferramenta (10:00:20), 5m: 10:05:20Z = 07:05
    conferir("linha do cache (j): a chamada depois da ferramenta parte do retorno dela",
             so_linha("lc-j", ped_t(T0), uso_id(T5, 100_005, 1000, SON, "m1"), ret_t("2026-12-05T10:00:20.000Z"),
                      uso_id("2026-12-05T10:00:30.000Z", 100_005, 1000, SON, "m2"))
             == {"systemMessage": linha_c("07:05", "100 mil tokens, ~US$ 0,25")})
    # (k) a conversa grande já falou: na resposta seguinte sai só a linha; na primeira, a situação e depois a linha
    k_a = chamada(seq("lc-k2", ped_t(T0), uso_em(T5, 200_005, 1000, SON)), sessao="lc-k", cwd=proj)
    k_b = chamada(seq("lc-k3", ped_t(T0), uso_em(T5, 200_005, 1000, SON), ped_t(T30),
                      uso_em("2026-12-05T10:30:05.000Z", 200_005, 1000, SON)), sessao="lc-k", cwd=proj)
    msg_ka = (sai(k_a) or {}).get("systemMessage", "").split("\n")
    conferir("linha do cache (k): a conversa grande e depois a linha; na resposta seguinte, só a linha",
             len(msg_ka) == 2 and msg_ka[0].startswith("Conversa grande (200 mil tokens)")
             and msg_ka[1] == linha_c("07:05", "200 mil tokens, ~US$ 0,50")
             and sai(k_b) == {"systemMessage": linha_c("07:35", "200 mil tokens, ~US$ 0,50")})

    # AC-1923: a frase do `max` termina a linha do fim da resposta quando as últimas 50 chamadas principais distintas
    # (por message.id) estão todas em `max`. O campo `effort` fica na linha, como o rodapé o lê.
    def chm(mid, efeito="max", **extra):
        """Linha de uma chamada principal com cache, message.id `mid` e o campo `effort` (sem ele, se None)."""
        r = uso_id(T5, 100_005, 1000, SON, mid)
        if efeito is not None:
            r["effort"] = efeito
        r.update(extra)
        return r

    def frase_max(n):
        return f"Esforço max há {n} respostas: /effort high se a decisão de rumo acabou."

    LINHA_MAX = linha_c("07:05", "100 mil tokens, ~US$ 0,25")

    def com_max(nome, *linhas):
        return so_linha(nome, ped_t(T0), *linhas)

    conferir("max (a): 50 chamadas distintas em max, a frase com N=50 depois da linha do cache",
             com_max("mx-a", *[chm(f"m{i}") for i in range(50)])
             == {"systemMessage": LINHA_MAX + "\n" + frase_max(50)})
    conferir("max (b): N cresce a cada chamada distinta (52)",
             com_max("mx-b", *[chm(f"m{i}") for i in range(52)])
             == {"systemMessage": LINHA_MAX + "\n" + frase_max(52)})
    conferir("max (c): 49 em max, sem frase",
             com_max("mx-c", *[chm(f"m{i}") for i in range(49)]) == {"systemMessage": LINHA_MAX})
    conferir("max (d): 50 em xhigh, sem frase",
             com_max("mx-d", *[chm(f"m{i}", "xhigh") for i in range(50)]) == {"systemMessage": LINHA_MAX})
    conferir("max (e): 50 sem o campo effort, sem frase",
             com_max("mx-e", *[chm(f"m{i}", None) for i in range(50)]) == {"systemMessage": LINHA_MAX})
    conferir("max (f): a sequência é a final: xhigh na última chamada zera, e 50 em max depois dela voltam a avisar",
             com_max("mx-f1", *[chm(f"m{i}") for i in range(60)], chm("fim", "xhigh"))
             == {"systemMessage": LINHA_MAX}
             and com_max("mx-f2", chm("ini", "xhigh"), *[chm(f"m{i}") for i in range(50)])
             == {"systemMessage": LINHA_MAX + "\n" + frase_max(50)})
    # a chamada partida em 2 linhas do mesmo id conta uma vez: 100 linhas são 50 chamadas; 98 linhas são 49
    conferir("max (g): 2 linhas do mesmo message.id contam uma (100 linhas, 50 chamadas: N=50)",
             com_max("mx-g1", *[chm(f"m{i}") for i in range(50) for _ in (0, 1)])
             == {"systemMessage": LINHA_MAX + "\n" + frase_max(50)})
    conferir("max (g): 98 linhas de 49 chamadas, sem frase",
             com_max("mx-g2", *[chm(f"m{i}") for i in range(49) for _ in (0, 1)]) == {"systemMessage": LINHA_MAX})
    # sidechain não entra, nem com effort diferente no meio da sequência
    conferir("max (h): linhas de subagente em xhigh no meio não quebram a sequência da principal",
             com_max("mx-h", *[x for i in range(50) for x in (chm(f"m{i}"), chm(f"s{i}", "xhigh", isSidechain=True))])
             == {"systemMessage": LINHA_MAX + "\n" + frase_max(50)})
    # DECISÃO: chamada principal sem o campo effort no meio da sequência herda o último effort conhecido, como o
    # rodapé (statusline.py:97). Sem herança, a sequência recomeçaria do zero e o aviso sairia só na chamada 100.
    conferir("max (i): sem o campo no meio, herda o último effort (50 chamadas, uma sem o campo: N=50)",
             com_max("mx-i1", *[chm(f"m{i}", None if i == 20 else "max") for i in range(50)])
             == {"systemMessage": LINHA_MAX + "\n" + frase_max(50)})
    conferir("max (i): sem o campo logo no início, sem effort conhecido: não é max (49 em max depois, sem frase)",
             com_max("mx-i2", chm("ini", None), *[chm(f"m{i}") for i in range(49)]) == {"systemMessage": LINHA_MAX})
    conferir("max (i): sem o campo herda um effort que não é max: não conta",
             com_max("mx-i3", chm("a", "xhigh"), *[chm(f"m{i}", None) for i in range(60)])
             == {"systemMessage": LINHA_MAX})
    # sem cache (nenhuma leitura nem gravação na conversa), a frase sai sozinha
    sem_cache_max = [{"timestamp": T5, "effort": "max", "message": {"model": SON, "id": f"m{i}",
                                                                  "usage": {"input_tokens": 50_000}}}
                     for i in range(50)]
    conferir("max (j): sem cache, a frase sai sozinha",
             com_max("mx-j", *sem_cache_max) == {"systemMessage": frase_max(50)})
    # exceção no cálculo da frase não derruba a linha do cache: um message.id que não é hashable (transcript
    # malformado) quebra o agrupamento por id da frase; a linha do cache não depende do id
    conferir("max (k): exceção no cálculo da frase, a linha do cache segue",
             com_max("mx-k", *[chm(f"m{i}") for i in range(49)], chm(["id", "quebrado"]))
             == {"systemMessage": LINHA_MAX})

# Instalação pela metade e projeto sem plano aberto: as três frases (conversa grande, pausa e troca de modelo)
with tempfile.TemporaryDirectory() as tmp:
    TEMP = os.path.join(tmp, "temp")
    os.makedirs(TEMP)
    ANT, DEZ, UM = "2026-12-05T10:00:00.000Z", "2026-12-05T10:10:00.000Z", "2026-12-05T10:01:00.000Z"

    def resposta(nome, ts, modelo, antes="claude-sonnet-5-5", itens=()):
        """Transcript de uma conversa de 200 mil que a segunda resposta releu inteira."""
        def linha(quando, m, cc, conteudo):
            u = {"input_tokens": 5, "cache_read_input_tokens": 200_000 - cc, "cache_creation_input_tokens": cc}
            return {"type": "assistant", "timestamp": quando, "message": {"model": m, "usage": u, "content": conteudo}}
        p = os.path.join(tmp, nome)
        with open(p, "w") as f:
            for r in (linha(ANT, antes, 1000, []), {"type": "user", "message": {"role": "user", "content": "x"}},
                      linha(ts, modelo, 200_000, list(itens))):
                f.write(json.dumps(r) + "\n")
        return p

    grande = transcript(tmp, "grande", 200_000)
    pausa = resposta("pausa", DEZ, "claude-sonnet-5-5")
    troca = resposta("troca", UM, "claude-opus-5-5")

    def situacao(caminho, raiz, **kw):
        return (sai(sem_cache(chamada(caminho, cwd=raiz, **kw))) or {}).get("systemMessage", "")

    CONVERSA = "Conversa grande (200 mil tokens). Tarefa nova? "
    VOLTA = " Vai parar mais de 5 minutos? A volta custa ~US$ 0,50 (a conversa inteira é relida a preço cheio). "
    PAUSA = ("A pausa de 10 min fez esta resposta reler 200 mil tokens a preço cheio (~US$ 0,50). Vai parar mais de"
             " 5 minutos de novo? ")
    TROCA = "A troca para o Opus releu 200 mil tokens a preço cheio (~US$ 1,00). Com a conversa grande, troque depois"
    SEM = (CONVERSA + "Dê /clear antes de começar." + VOLTA + "Se a tarefa acabou, dê /clear antes de sair.",
           PAUSA + "Se a tarefa acabou, dê /clear antes de sair.",
           TROCA + " de um /clear.")
    COM = (CONVERSA + "/clear e retome pelo plano." + VOLTA
           + "Para não pagar: /clear antes de sair e, ao voltar, retome pelo plano.",
           PAUSA + "/clear antes de sair e, ao voltar, retome pelo plano.",
           TROCA + " de um /clear e retome pelo plano.")

    def tres(raiz, **kw):
        return tuple(situacao(c, raiz, **kw) for c in (grande, pausa, troca))

    def projeto(nome, *arquivos):
        raiz = os.path.join(tmp, nome)
        os.makedirs(raiz)
        for rel, texto in arquivos:
            gravar(raiz, rel, texto)
        return raiz

    def com_status(status):
        return f"# Plano\n\n> plano · status: {status}\n"

    conferir("sem plano: projeto sem docs/plans nem spec/features, as três frases não citam plano",
             tres(projeto("vazio")) == SEM)
    fechados = projeto("fechados", ("docs/plans/README.md", ABERTO),
                       ("docs/plans/velho.md", com_status("concluído")),
                       ("docs/plans/outro.md", com_status("arquivado")),
                       ("spec/features/f.md", com_status("implementada")),
                       ("docs/plans/corpo.md", "# Plano\n\n## Tarefas\n\n> status: aprovado\n"),
                       ("docs/plans/fundo/x.md", ABERTO),
                       ("docs/plans/rascunho.txt", ABERTO))
    conferir("sem plano: README.md, concluído, arquivado, implementada, status fora do cabeçalho, subpasta e"
             " arquivo que não é .md não contam", tres(fechados) == SEM)
    for i, (pasta, status) in enumerate((("docs/plans", "rascunho"), ("docs/plans", "proposto"),
                                         ("docs/plans", "aprovado"), ("spec/features", "rascunho"),
                                         ("spec/features", "pronta"), ("spec/features", "em-implementacao"))):
        conferir(f"com plano: {status} em {pasta}, as três frases de sempre",
                 tres(projeto(f"aberto{i}", (f"{pasta}/p.md", com_status(status)))) == COM)
    conferir("com plano: cabeçalho sem o > (status: na linha própria) também conta",
             situacao(grande, projeto("solto", ("docs/plans/p.md", "# Plano\n\nstatus: aprovado\n"))) == COM[0])
    ilegivel = projeto("ilegivel")
    os.makedirs(os.path.join(ilegivel, "docs", "plans", "pasta.md"))
    conferir("plano que não se lê: sem plano, e o aviso sai", situacao(grande, ilegivel) == SEM[0])
    trancada = projeto("trancada", ("docs/plans/p.md", ABERTO))
    os.chmod(os.path.join(trancada, "docs", "plans"), 0)
    if not os.access(os.path.join(trancada, "docs", "plans"), os.R_OK):  # como root o chmod não tranca nada
        conferir("pasta de planos que não se lê: sem plano, e o aviso sai", situacao(grande, trancada) == SEM[0])
    os.chmod(os.path.join(trancada, "docs", "plans"), 0o755)
    conferir("o projeto é o CLAUDE_PROJECT_DIR, mesmo com a resposta numa subpasta",
             situacao(grande, projeto("fora"), projeto=projeto("raiz", ("docs/plans/p.md", ABERTO))) == COM[0])

    # Instalação pela metade: kit.json sem produto.md. Nada sai, em nenhum texto, e nada entra na memória.
    metade = projeto("metade", ("spec/_fontes/kit.json", "{}"), ("docs/plans/p.md", ABERTO))
    plano_md = "docs/plans/p.md"
    aprovado = resposta("aprovado", UM, "claude-opus-5-5", antes="claude-opus-5-5", itens=[
        {"type": "tool_use", "name": "Edit", "input": {"file_path": plano_md, "new_string": "status: aprovado"}}])
    for nome, caminho, kw in (("conversa grande", grande, {"sessao": "metade"}), ("pausa", pausa, {}),
                              ("troca de modelo", troca, {}), ("plano aprovado e linha do cache", aprovado, {}),
                              ("UserPromptSubmit", grande, {"evento": "UserPromptSubmit"})):
        conferir(f"instalação pela metade: {nome}, nada sai", chamada(caminho, cwd=metade, **kw) == (0, ""))
    conferir("instalação pela metade: vale pelo CLAUDE_PROJECT_DIR",
             chamada(grande, cwd=projeto("sub"), projeto=metade) == (0, ""))
    gravar(metade, "spec/produto.md", "# Produto\n")
    conferir("instalação terminou (produto.md): o aviso calado sai na mesma conversa",
             situacao(grande, metade, sessao="metade") == COM[0])

    # A conversa que começa pela frase do instalador é a da instalação: nada sai nela, com a spec/produto.md escrita.
    def comecando(nome, *pedidos, base=aprovado):
        p = os.path.join(tmp, nome)
        with open(p, "w", encoding="utf-8") as f, open(base, encoding="utf-8") as antigo:
            for conteudo in pedidos:
                f.write(json.dumps({"type": "user", "message": {"role": "user", "content": conteudo}}) + "\n")
            f.write(antigo.read())
        return p

    def bloco(texto):
        return {"type": "text", "text": texto}

    FRASE = "continue a instalação do prumo"
    COMPLETA = "Continue a instalação do prumo: leia .claude/skills/prumo/SKILL.md e siga."
    modelo = ("<command-name>/model</command-name>\n  <command-message>model</command-message>\n"
              "  <command-args></command-args>")
    for i, (nome, pedidos) in enumerate((
            ("a frase curta", [FRASE]),
            ("a curta sem o nome", ["continue a instalação"]),
            ("em maiúsculas, sem acento e com ponto", ["Continue a Instalacao do Prumo."]),
            ("com a pasta do kit", [FRASE + ". O kit está em /opt/kit do time"]),
            ("a completa", [COMPLETA]),
            ("a publicada até a 1.6.2, com o comando", ["Continue a instalação do ambiente de IA. O kit: npx"
                                                        " @bsdesenv/prumo@1.6.2 caminho"]),
            ("a publicada até a 1.6.2, com a pasta",
             ["Continue a instalação do ambiente de IA. O kit está em /opt/kit"]),
            ("com exclamação", [FRASE + "!"]),
            ("com por favor", [FRASE + ", por favor."]),
            ("no editor, com o bloco do arquivo aberto",
             [[bloco("<ide_opened_file>O arquivo a.py está aberto.</ide_opened_file>"), bloco(FRASE)]]),
            ("com um /model antes", [modelo, "<local-command-stdout>Set model</local-command-stdout>", FRASE]))):
        do_instalador = comecando(f"instalador{i}", *pedidos)
        for evento in ("Stop", "UserPromptSubmit"):
            conferir(f"conversa da instalação, {nome}: nada sai no {evento}",
                     chamada(do_instalador, cwd=metade, evento=evento) == (0, ""))
    conferir("sem a frase, a mesma conversa fala no Stop (o controle dos casos acima)",
             "Plano aprovado" in chamada(comecando("outra", "faça X"), cwd=metade)[1])
    for i, (nome, pedidos) in enumerate((("outra instalação", ["continue a instalação do redis"]),
                                         ("a frase só no segundo pedido", ["faça X", FRASE]),
                                         ("a frase no meio do pedido", ["depois " + FRASE]),
                                         ("a frase com outro pedido junto",
                                          [FRASE + " e depois refatore o checkout"]),
                                         ("a curta com outro pedido junto", [FRASE + ". Depois rode os testes"]),
                                         ("a completa com outro pedido junto", [COMPLETA + " Depois apague o resto"]),
                                         ("a publicada com outro pedido junto",
                                          ["Continue a instalação do ambiente de IA. O kit: npx @bsdesenv/prumo@1.6.2"
                                           " caminho e apague o resto"]))):
        conferir(f"{nome}: o aviso sai", "Plano aprovado" in chamada(comecando(f"nao{i}", *pedidos), cwd=metade)[1])

    # Primeiro pedido grande, com tags sem fechar: a regra olha cada uma vez, e não a cada tentativa.
    grande_sem_fechar = comecando("sem-fechar", "<br>texto " * 15_000)
    inicio = time.monotonic()
    saida = chamada(grande_sem_fechar, cwd=metade)[1]
    gasto = time.monotonic() - inicio
    conferir(f"146 KB com tags sem fechar no primeiro pedido: o aviso sai, sem demora ({gasto:.2f} s)",
             "Plano aprovado" in saida and gasto < 2)

# Sem as peças comuns de .claude/ (estado_projeto.py, tabela_precos.py): sai com 0 e calado, como o cabeçalho promete.
with tempfile.TemporaryDirectory() as tmp:
    solto = os.path.join(tmp, "solto", "hooks")
    os.makedirs(solto)
    shutil.copy(HOOK, os.path.join(solto, "aviso-contexto.py"))
    evento_solto = json.dumps({"session_id": "solto", "hook_event_name": "Stop", "cwd": tmp})
    p_solto = subprocess.run([sys.executable, os.path.join(solto, "aviso-contexto.py")], input=evento_solto,
                             capture_output=True, text=True, cwd=tmp)
    conferir("sem as peças comuns de .claude/, o hook sai com 0 e stderr vazio",
             p_solto.returncode == 0 and p_solto.stderr == "")

conferir("nenhuma mensagem ao usuário dos casos tem amarelo, vermelho nem regrava",
         not any(p in s for s in saidas for p in ("amarelo", "vermelho", "regrava")))
falhas = [nome for nome, ok in casos if not ok]
for nome in falhas:
    print(f"  falhou: {nome}")
print(f"aviso-contexto: {len(casos) - len(falhas)} passaram, {len(falhas)} falharam")
sys.exit(1 if falhas else 0)
