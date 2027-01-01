#!/usr/bin/env python3
"""Mede o consumo de token deste projeto nos dois runtimes.

Uso:  python3 .claude/medir-consumo.py [--dias N] [--kit COMMIT] [--gravar-baseline] [--sessao ID] [--por-dia]  (rodar na raiz do projeto)

--sessao ID mede so a sessao cujo id comeca por ID e os subagentes dela, o aninhado incluido: sem
DELTA, sem o bloco QUALIDADE e sem --gravar-baseline, que e da janela e nao de uma sessao.

--por-dia troca o relatorio por uma linha de JSON, para quem consome a conta (o painel): o custo por dia
(no fuso de quem roda), assistente e modelo da janela do --dias, e os modelos sem preco.

Codigo de saida: 0 medido; 3 quando algum modelo ficou sem preco (o relatorio sai inteiro, a linha do
custo diz `sem preco` e o modelo); 2 para uso errado.

Claude Code: os .jsonl de ~/.claude/projects/<raiz-do-projeto>/, inclusive os de subagente em
<sessao>/subagents/. opencode: as sessoes abertas nesta raiz no SQLite de
~/.local/share/opencode/opencode.db, que e um banco so para a maquina inteira.

Responde o que decide o gasto: quanto contexto foi relido, quantas idas ao servidor custou, o que
ocupava o contexto, de que o custo e feito (leitura e gravacao de cache, entrada, saida), quanto
pesa o preambulo de cada agente e quanto do trabalho desceu para subagente. Com
.claude/consumo-baseline.json presente, imprime o delta contra ela; so --gravar-baseline a
substitui, para a referencia nao andar sozinha a cada medicao.

Abre o custo pelo que decide: RACIOCINIO da sessao principal por esforco, GRAVACAO (inicio,
incremento, regravacao e a causa dela, e a fatia gravada com TTL de 1 h), TAXA DE ACERTO do cache (principal e subagentes, com alerta abaixo do piso), as REGRAVACOES inteiras com a causa e o TTL recomendado, ERROS por classe, LOTE, SKILLS (as cargas pela ferramenta Skill, por skill, na principal e nos
subagentes; um Read de SKILL.md nao conta) e SAIDA por agente. Campo que uma
versao do Claude Code nao grava cai numa heuristica, nunca numa excecao.

Fora dos runtimes, mede pelo git da mesma janela (bloco QUALIDADE): o retrabalho, que e o fix que
volta a um arquivo de feat ou refactor recente, e o CUSTO POR ENTREGA, que e o custo que o token
sozinho nao mostra. Com --dias, mostra tambem o retrabalho da janela de mesmo tamanho que termina
no commit do kit (--kit, ou o que .claude/consumo-kit guarda), para a serie.

O custo de uma sessao e a soma do contexto de cada chamada, e o contexto so cresce: por isso o
numero de idas ao servidor pesa mais que o tamanho de qualquer resposta.
"""

import bisect
import collections
import dataclasses
import datetime as dt
import glob
import json
import os
import re
import sqlite3
import statistics
import subprocess
import sys

RAIZ = os.getcwd()
# O Claude Code nomeia a pasta de transcripts trocando por "-" cada caractere da raiz que nao e letra
# nem digito; versoes antigas so trocavam a "/". Numa raiz com "." ou "_" as duas pastas existem, e a
# antiga guarda o historico: le as duas, sem repetir.
DIR = os.path.expanduser("~/.claude/projects/" + re.sub(r"[^A-Za-z0-9]", "-", RAIZ))
DIR_ANTIGO = os.path.expanduser("~/.claude/projects/" + RAIZ.replace("/", "-"))
OPENCODE_DB = os.path.expanduser("~/.local/share/opencode/opencode.db")
BASELINE = os.path.join(RAIZ, ".claude", "consumo-baseline.json")
# O commit do kit que o projeto tomou como marco: so uma linha. E dado do projeto, nao do kit, e por
# isso mora em arquivo, que a atualizacao do kit nao sobrescreve. Sem --kit e sem o arquivo, nao ha serie.
KIT_ARQ = os.path.join(RAIZ, ".claude", "consumo-kit")
# Como a linha de base foi contada. Sem este numero, ela somou de novo o que a sessao retomada copia.
CONTAGEM = 2
# Saida com modelo sem preco: o 1 e excecao do Python e o 2 e uso errado, entao o aviso tem codigo proprio.
SEM_PRECO_SAIDA = 3
USO_ERRADO = 2

# Os precos moram em precos.json, ao lado deste script: uma tabela so, lida por medidor, hooks e statusline
# (a leitura e da tabela_precos.py, ao lado). PRUMO_PRECOS aponta outra tabela (so o harness usa).
sys.dont_write_bytecode = True  # a peca comum nao deixa __pycache__ em .claude/: o remover do kit o deixaria
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # a peca comum fica ao lado, qualquer que seja quem importa
from tabela_precos import caminho_precos, carregar_precos as _carregar_precos, ler_precos  # noqa: E402

CAMINHO_PRECOS = caminho_precos(os.path.dirname(os.path.abspath(__file__)))


def so_opencode(raiz=RAIZ):
    """True so com o kit.json do projeto dizendo que o unico assistente e o OpenCode: ele grava o proprio
    custo, entao nem tabela de preco nem Claude Code. Sem o arquivo, ou ilegivel, vale o relatorio inteiro."""
    try:
        with open(os.path.join(raiz, "spec", "_fontes", "kit.json"), encoding="utf-8") as f:
            return json.load(f)["runtimes"] == ["opencode"]
    except Exception:
        return False


SO_OPENCODE = so_opencode()


def carregar_precos(caminho=CAMINHO_PRECOS):
    """(modelos, gravacao) do precos.json. Ausente ou invalido: sem modelos (todo modelo sai em
    SEM PRECO) e a gravacao padrao, com uma linha no stderr."""
    return _carregar_precos(caminho, avisar=not SO_OPENCODE)


MODELOS, GRAVACAO = carregar_precos(CAMINHO_PRECOS)
# A tabela e do agente: passada desta idade (dias desde o conferido_em), ele a confere de novo na pagina
# do provedor (skill consumo, secao 0), lancado pelo aviso-consumo. O usuario nao precisa lembrar.
PRECOS_VALIDADE = 30


def precos_vencidos(caminho=CAMINHO_PRECOS, hoje=None):
    """Por que a tabela precisa ser conferida de novo, ou None quando esta em dia: {"motivo": "ausente"}
    quando falta, nao se le, esta fora do formato ou nao tem modelo (a regua do carregar_precos);
    {"motivo": "sem data"} sem um conferido_em ISO; {"motivo": "vencida", "dia", "idade"} passada a
    validade."""
    hoje = hoje or dt.date.today()
    try:
        dados = ler_precos(caminho)
        if not dados["modelos"]:
            raise ValueError("modelos")
    except Exception:  # a mesma regua do carregar_precos (tabela_precos.py): tabela patologica (overflow, JSON fundo) e ausente
        return {"motivo": "ausente"}
    try:
        dia = dt.date.fromisoformat(str(dados.get("conferido_em")))
    except ValueError:
        return {"motivo": "sem data"}
    idade = (hoje - dia).days
    return {"motivo": "vencida", "dia": dia.isoformat(), "idade": idade} if idade > PRECOS_VALIDADE else None


def texto_precos(v):
    """A linha PRECOS do relatorio para o resultado de precos_vencidos."""
    estado = {"ausente": "ausente ou sem modelo", "sem data": "sem a data conferido_em"}.get(v["motivo"]) or (
        f"conferida em {v['dia']}, ha {v['idade']} dias (validade {PRECOS_VALIDADE})")
    return f"PRECOS tabela {estado}: o agente confere de novo na pagina do provedor (skill consumo, secao 0)"


# Gravacao de cache em multiplo do input: 1,25x no TTL de 5 min e 2x no de 1 h, que o usage separa
# em cache_creation. Os multiplicadores moram em precos.json.
GRAVACAO_5M = GRAVACAO["5m"]
GRAVACAO_1H = GRAVACAO["1h"]
# Os componentes do custo, na ordem em que o relatorio os lista.
COMPONENTES = {
    "leitura": "leitura de cache",
    "gravacao": "gravacao de cache",
    "entrada": "entrada",
    "saida": "saida",
}
IMG_TOK = 1400  # aproximacao de uma imagem de tela no contexto
CHARS_POR_TOKEN = 3.6  # aproximacao de texto e JSON, no contexto e no que a resposta escreveu
TETO = 200_000  # contexto por chamada acima do qual a sessao ja devia ter sido limpa
# Os limites do resultado do Bash que a linha `Bash por tamanho` conta: fixos, para a medida comparar
# entre janelas. O teto do dia da medicao e o BASH_MAX_OUTPUT_LENGTH, lido a parte e rotulado.
LIMITES_BASH = (15_000, 5_000)
BASH_TETO_PADRAO = 30_000  # o padrao do Claude Code, em caracteres, quando nada o configura
META_LOTE = 60  # % maximo de respostas com uma so ferramenta
# % minimo de chamadas em subagente onde a sessao e o modelo forte. No opencode a sessao ja e o
# modelo barato e escala para o pro: la delegar nao baixa custo, e a meta nao se aplica.
META_DELEGACAO = 50
# % do custo, do contexto ou das chamadas de subagente numa sessao so a partir do qual o relatorio
# descreve aquela sessao, nao um habito: no
# projeto de origem, uma sessao somou 54% do contexto do mes e 1.848 das ~2.900 chamadas de subagente.
META_CONCENTRACAO = 50
JANELA_RETRABALHO = dt.timedelta(days=14)  # um fix volta a um arquivo de feat ou refactor de ate 14 dias antes
CONVENCIONAL = re.compile(r"(feat|fix|refactor)(\([^)]*\))?!?:")
TAREFA = re.compile(r"\bT-\d{3,}\b")  # o id da tarefa do grafo, que o commit da tarefa cita
TAREFA_GRAFO = re.compile(r"^#{2,6}\s+(T-\d{3,})\b")  # o titulo da tarefa no grafo da feature
EXECUTOR = re.compile(r"^\s*-\s*executor:\s*([\w-]+)")
# Os degraus do prumo, na ordem da linha por executor; o resto (misto, fora do grafo, sem tarefa) vem depois
DEGRAUS = ("mecanico", "pleno", "sessao")
# Gravacao de cache: abaixo disto, o que sobra alem do crescimento do contexto e granularidade do
# bloco de cache, nao causa. O contexto que encolhe abaixo de 70% do anterior e compactacao.
REGRAVACAO_MINIMA = 5_000
ENCOLHEU = 0.7
TTL_5M, TTL_1H = 5, 60  # minutos; sem o detalhe do usage tudo paga o de 5 min, entao o TTL tambem
# Taxa de acerto do cache da conversa principal, leitura / (leitura + gravacao + entrada), na janela
# medida: abaixo do piso e alerta, com amostra de pelo menos MIN_ACERTO chamadas. O piso fica abaixo do
# que a principal sustenta (97 a 98% em 30 dias de dois projetos, com TTL de 1 h) e acima do que uma
# regravacao por pausa a cada poucas dezenas de turnos ja custa. Subagente nao tem piso: roda sem pausa e abre transcript
# novo, entao a taxa dele e informativa. Dia com menos de MIN_ACERTO_DIA chamadas nao conta.
PISO_ACERTO = 90.0
MIN_ACERTO = 100
MIN_ACERTO_DIA = 20
MAX_REGRAVACOES = 10  # regravacoes inteiras listadas, as de maior custo
# A conta do TTL (§4.4 do plano de cache): 1 h paga 0,75 x n a mais por turno e cada pausa de 5 a 60 min
# que ele cobre poupa ~1,2 x C; compensa quando ha uma pausa dessas a cada 1,6 x C / n turnos.
K_TTL = 1.6
MIN_TURNOS_TIPO = 100  # turnos de um tipo de subagente para ganhar linha de TTL
SEM_ESFORCO = "sem esforco"  # a linha do assistant sem o campo effort
# toolDenialKind: o que o usuario recusou ou interrompeu e qualidade; o resto e a trava do ambiente
NEGACAO_USUARIO = {"user-rejected", "interrupted"}
# Sem toolDenialKind, o texto do resultado: a recusa e a interrupcao do usuario tem frase propria do Claude Code
TEXTO_USUARIO = re.compile(r"doesn't want to proceed|interrupted by user", re.I)
CLASSES_ERRO = {"ambiente": "negacao do ambiente", "usuario": "negacao do usuario", "falha": "saida diferente de zero"}
# Ferramentas cuja 2a palavra e subcomando (None: qualquer palavra simples; conjunto: so estas). Nas
# demais ela e argumento (`cat arquivo`, `python3 script.py`) e nunca sai no relatorio.
SUBCOMANDO = {
    "git": None, "npm": None, "yarn": None, "pnpm": None, "composer": None, "docker": None, "gh": None,
    "systemctl": None, "kubectl": None, "cargo": None, "go": None, "pip": None, "pip3": None, "apt": None,
    "apt-get": None, "brew": None, "php": {"artisan"},
}
PALAVRA = re.compile(r"[a-z][a-z-]{0,19}")  # sem caminho, ponto, aspa, `=`, `$` nem flag: so nome de subcomando
# Prefixo do comando Bash que nao diz o que ele faz: `cd <dir> &&` e atribuicoes `VAR=valor`.
# Envelope (`sudo`, `env`, `time`) fica como cabeca: cada um tem flags proprias com e sem argumento,
# e pular errado poe o argumento (`sudo --user <nome>`) no relatorio. Em 07/11/2026, 2 de 2.319
# comandos Bash comecavam com envelope.
PREFIXO_BASH = re.compile(
    r"""\s*(?:cd\s+(?:"[^"]*"|'[^']*'|[^\s&;]+)\s*(?:&&|;)|[A-Za-z_]\w*=(?:"[^"]*"|'[^']*'|\S*))\s*""")


def preco(modelo, prompt=0):
    """(input, output, leitura de cache) em US$/MTok, ou None fora da tabela. Busca o ID exato, sem o
    contexto `[...]` nem a data `-AAAAMMDD`; nunca cai em prefixo nem em modelo vizinho. Faixa
    `acima_de` vale quando o prompt da chamada passa dela."""
    linha = MODELOS.get(re.sub(r"-\d{8}$", "", re.sub(r"\[[^\]]*\]$", "", modelo)))
    if linha is None:
        return None
    if "acima_de" in linha and prompt > linha["acima_de"]:
        linha = linha["acima"]
    return linha["entrada"], linha["saida"], linha["leitura"]


def fmt(n):
    return f"{n / 1e9:.2f}B" if n >= 1e9 else f"{n / 1e6:.0f}M" if n >= 1e6 else f"{n / 1e3:.0f}k"


def corte(argv):
    """Primeiro dia medido (ISO) e a janela em dias; sem --dias, o historico inteiro."""
    if "--dias" in argv:
        n = int(argv[argv.index("--dias") + 1])
        return (dt.date.today() - dt.timedelta(days=n)).isoformat(), n
    return "0000-00-00", None


def sessao_pedida(argv):
    """O prefixo do id de --sessao, ou None sem a opcao. Sem o id, ou junto de --gravar-baseline (a linha
    de base e da janela inteira, e uma sessao so a corromperia), e uso errado: sai com USO_ERRADO."""
    if "--sessao" not in argv:
        return None
    i = argv.index("--sessao") + 1
    if i >= len(argv) or argv[i].startswith("--"):
        print("--sessao pede o prefixo do id da sessao", file=sys.stderr)
        sys.exit(USO_ERRADO)
    if "--gravar-baseline" in argv:
        print("--sessao nao grava a linha de base: ela e da janela inteira", file=sys.stderr)
        sys.exit(USO_ERRADO)
    return argv[i]


def id_da_sessao(fp):
    """O id inteiro da sessao dona do transcript: a 1a parte do caminho sob a pasta do projeto, que e a
    pasta da sessao (subagente, o aninhado incluido, por mais fundo que esteja) ou o <id>.jsonl dela.
    A pasta e que decide, nao o nome do arquivo: o subagente aninhado grava em subagents/ da raiz."""
    for base in (DIR, DIR_ANTIGO):
        if fp.startswith(base + os.sep):
            return re.sub(r"\.jsonl$", "", os.path.relpath(fp, base).split(os.sep)[0])
    return re.sub(r"\.jsonl$", "", os.path.basename(fp))


def teto_bash():
    """(teto, origem) do BASH_MAX_OUTPUT_LENGTH no dia da medicao: o ambiente do processo, depois o
    `env` do settings local e do settings do projeto e o do usuario. Sem configuracao valida, o padrao
    do Claude Code, com a origem dizendo isso. Le so esta chave; um settings ilegivel conta como ausente."""
    def valido(v):
        v = str(v).strip() if v is not None else ""
        return int(v) if v.isdigit() and int(v) > 0 else None
    if valido(os.environ.get("BASH_MAX_OUTPUT_LENGTH")):
        return valido(os.environ["BASH_MAX_OUTPUT_LENGTH"]), "pelo ambiente do processo"
    for caminho, origem in ((os.path.join(RAIZ, ".claude", "settings.local.json"), "pelo settings local do projeto"),
                            (os.path.join(RAIZ, ".claude", "settings.json"), "pelo settings do projeto"),
                            (os.path.expanduser("~/.claude/settings.json"), "pelo settings do usuario")):
        try:
            with open(caminho, encoding="utf-8") as f:
                v = valido(((json.load(f) or {}).get("env") or {}).get("BASH_MAX_OUTPUT_LENGTH"))
        except (OSError, ValueError, AttributeError):
            continue
        if v:
            return v, origem
    return BASH_TETO_PADRAO, None


def novo(rotulo_ocupacao):
    return {
        "ctx": [],
        "ctx_agente": collections.defaultdict(list),  # o contexto de cada chamada, por agente, a principal incluida
        "transcr": collections.defaultdict(set),  # transcripts com chamada de cada agente (so o Claude Code)
        "custo": 0.0,
        "dia_modelo": collections.Counter(),  # (dia local, modelo) -> US$: o que o --por-dia entrega
        "saida": 0,
        "saida_sub": 0,  # a parte da saida que veio de subagente, para a media dos dois sair separada
        "piso": 0,  # respostas em que o escrito venceu o usage gravado (so o Claude Code)
        "comp": collections.Counter(),
        "pre": collections.defaultdict(list),
        "sub": 0,
        "por_modelo": collections.defaultdict(collections.Counter),
        "por_agente": collections.defaultdict(collections.Counter),
        "sem_preco": collections.Counter(),
        "iter_fora": collections.Counter(),  # iteracao do usage que nao e da resposta (ex.: o advisor), por tipo
        "sessoes": collections.defaultdict(collections.Counter),  # contexto, custo, chamadas e subagente por sessao
        "ferramentas": collections.Counter(),
        "ocupacao": collections.Counter(),
        "ocup_agente": collections.Counter(),  # a mesma ocupacao, por agente (so o Claude Code)
        "ocup_bash": collections.Counter(),  # comando e resultado do Bash, pela cabeca do comando
        "ocup_res_bash": collections.Counter(),  # so o resultado do Bash, por agente
        "ocup_res_read": collections.Counter(),  # so o resultado do Read, por agente
        # Resultados de Bash por agente: [total, acima do 1o limite, acima do 2o]. So o tamanho, nunca o texto.
        "bash_tam": collections.defaultdict(lambda: [0] * (1 + len(LIMITES_BASH))),
        "rotulo_ocupacao": rotulo_ocupacao,
        "erros": collections.Counter(),  # por ferramenta
        "erros_classe": collections.Counter(),  # ambiente, usuario ou falha
        "erros_bash": collections.Counter(),  # (classe, cabeca do comando) do Bash
        "erros_falha": collections.Counter(),  # falha real (saida diferente de zero) por ferramenta
        "erros_falha_agente": collections.Counter(),  # falha real por agente, a principal incluida
        "agentes": collections.defaultdict(collections.Counter),  # chamadas e saida por agente, a principal incluida
        "ferr_agente": collections.defaultdict(collections.Counter),  # ferramentas por resposta, por agente
        "grav": collections.Counter(),  # US$ de gravacao por (principal|subagentes, inicio|incremento|regravacao)
        "grav_tok": collections.Counter(),  # tokens gravados por (grupo, total|1h): o TTL que o Claude Code escolheu
        "regrav": collections.Counter(),  # US$ de regravacao por causa
        "regrav_n": collections.Counter(),  # chamadas de regravacao por causa
        "cache_tok": collections.Counter(),  # tokens e chamadas por (grupo, leitura|gravacao|entrada|chamadas|t_*|novos|pausas_5_60)
        "acerto_dia": collections.defaultdict(collections.Counter),  # (grupo, dia) -> leitura, total, chamadas
        "eventos": [],  # cada regravacao inteira: (US$, grupo, quando, sessao, tokens, causa, detalhe)
        "raciocinio": collections.defaultdict(collections.Counter),  # da principal, por esforco
        "pessoa": collections.Counter(),  # mensagens de pessoa, as logo depois de limite ou erro, e perguntas do assistente
        # Cargas pela ferramenta Skill por (skill, principal|subagentes). None onde o runtime nao a mede
        # (o opencode): a linha SKILLS sai so onde a conta existe, e la sai mesmo com zero.
        "skills": None,
    }


def mult_gravacao(cc, cc1h):
    """Multiplo medio do input que a gravacao de uma chamada paga: 1,25x na parte de 5 min e 2x na de
    1 h. Detalhe de 1 h maior que o total gravado nao vira custo negativo."""
    if not cc:
        return 0.0
    cc1h = min(max(cc1h, 0), cc)
    return ((cc - cc1h) * GRAVACAO_5M + cc1h * GRAVACAO_1H) / cc


def contar(d, modelo, cr, cc, inp, out, sessao, sub, agente=None, custo=None, cc1h=0, transcript=None, dia=""):
    """Soma uma chamada de API. custo None calcula pela tabela; o opencode ja grava o dele, sem
    separar componentes. cc1h: dos cc tokens gravados, os de TTL de 1 h; o resto paga o de 5 min."""
    total = cr + cc + inp
    d["ctx"].append(total)
    d["saida"] += out
    d["saida_sub"] += out if sub else 0
    d["sub"] += 1 if sub else 0
    if custo is None:
        custo = 0.0
        p = preco(modelo, total)
        if p:
            pi, po, pl = p
            partes = {
                "leitura": cr * pl,
                "gravacao": pi * cc * mult_gravacao(cc, cc1h),
                "entrada": inp * pi,
                "saida": out * po,
            }
            for k, v in partes.items():
                d["comp"][k] += v / 1e6
            custo = sum(partes.values()) / 1e6
        elif not modelo.startswith("<"):  # <synthetic> e mensagem local, nao chamada paga
            d["sem_preco"][modelo] += 1
    d["custo"] += custo
    if not modelo.startswith("<"):
        d["dia_modelo"][(dia, modelo)] += custo
    ses = d["sessoes"][sessao]
    ses["ctx"] += total
    ses["custo"] += custo
    ses["sub"] += 1 if sub else 0
    # O agente da principal e o da chamada sem tipo: no opencode ele vem nomeado (build, pro)
    quem = agente or ("subagente" if sub else "principal")
    d["ctx_agente"][quem].append(total)
    if transcript is not None:
        d["transcr"][quem].add(transcript)
    ag = d["agentes"][quem]
    ag["chamadas"] += 1
    ag["saida"] += out
    grupos = [d["por_modelo"][modelo]]
    if agente:
        grupos.append(d["por_agente"][agente])
    for c in grupos:
        c["chamadas"] += 1
        c["custo"] += custo
        c["cache"] += cr


def contexto(u):
    """Tokens que a chamada leu, da cache ou nao: o contexto dela."""
    u = u or {}
    return sum(u.get(k) or 0 for k in ("cache_read_input_tokens", "cache_creation_input_tokens", "input_tokens"))


def escrita(b):
    """Caracteres que o modelo escreveu num bloco da resposta: o texto, o raciocinio (quando o
    transcript o traz) e a entrada da chamada de ferramenta. Outro tipo de bloco vale 0."""
    t = b.get("type")
    if t == "text":
        return len(b.get("text") or "")
    if t == "thinking":
        return len(b.get("thinking") or "")
    if t == "tool_use":
        return len(json.dumps(b.get("input") or {}, ensure_ascii=False))
    return 0


def ler(fp, desde):
    """Linhas do transcript dentro da janela e se a 1a chamada paga dele tambem caiu dentro dela: so
    a 1a chamada de um transcript e preambulo, e a de uma sessao aberta antes da janela nao e."""
    linhas, abre_dentro, vista = [], False, False
    with open(fp, errors="replace", encoding="utf-8") as f:
        for line in f:
            if not line.startswith("{"):
                continue
            try:
                o = json.loads(line)
            except ValueError:
                continue
            if o.get("type") == "api-request-blob":
                # Repete o historico da requisicao (tool_use, tool_result, texto) sem timestamp: sem
                # este corte, o historico antigo entrava em toda janela e o resto contava em dobro.
                continue
            dentro = (o.get("timestamp") or "9999")[:10] >= desde
            if not vista:
                m = o.get("message") or {}
                if m.get("id") and contexto(m.get("usage")):
                    vista, abre_dentro = True, dentro
            if dentro:
                linhas.append(o)
    return linhas, abre_dentro


def tipo_subagente(fp):
    """Tipo do subagente (mecanico, pleno, navegador...): o campo agentType do agent-<id>.meta.json
    que o Claude Code grava ao lado do transcript. Sem o arquivo, o rotulo generico."""
    try:
        with open(fp[: -len(".jsonl")] + ".meta.json", encoding="utf-8") as f:
            return json.load(f).get("agentType") or "subagente"
    except (OSError, ValueError, AttributeError):
        return "subagente"


def cabeca(comando):
    """O comando Bash sem o `cd <dir> &&` nem os `VAR=valor` iniciais: o primeiro token (so o nome,
    sem o caminho do executavel) e, nas ferramentas de SUBCOMANDO, o subcomando (`git grep`, `npm
    run`, `php artisan`). So a cabeca sai no relatorio, nunca o comando inteiro: o resto pode carregar
    caminho, nome ou segredo. A 2a palavra so entra se for nome simples: flag, caminho e texto ficam."""
    resto = comando if isinstance(comando, str) else ""
    while True:
        m = PREFIXO_BASH.match(resto)
        if not m:
            break
        resto = resto[m.end():]
    partes = resto.split(None, 2)
    if not partes:
        return "?"
    nome = os.path.basename(partes[0])[:30]
    if not re.match(r"\w", nome):  # `&&`, `$(...)`, `(cd`: sintaxe do shell, nao diz qual comando e
        return "?"
    if nome in SUBCOMANDO and len(partes) > 1 and PALAVRA.fullmatch(partes[1]):
        permitidos = SUBCOMANDO[nome]
        if permitidos is None or partes[1] in permitidos:
            return f"{nome} {partes[1]}"
    return nome


def hora(o):
    """Horario da linha do transcript, sempre com fuso, ou None se faltar ou nao for ISO."""
    try:
        h = dt.datetime.fromisoformat((o.get("timestamp") or "").replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None
    return h if h.tzinfo else h.replace(tzinfo=dt.timezone.utc)


def dividir_gravacao(cr, cc, ctx, anterior, abre, marcada, quando, modelo=None, versao=None):
    """(inicio, incremento, regravacao, causa): os cc tokens gravados de uma chamada divididos. O
    incremento e o que entrou no contexto desde a chamada anterior; o que passa disso e prefixo que o
    cache perdeu e foi gravado de novo. anterior: (contexto, horario, TTL em min, modelo, versao do
    Claude Code) da chamada anterior do transcript, ou None na 1a da janela: se o transcript abriu nela
    e inicio, se abriu antes e quase nada veio do cache foi retomada, e o resto e incremento.

    Causa da regravacao, da mais certa para a heuristica: compactacao pelo marcador isCompactSummary
    entre as duas chamadas; sem marcador, contexto que encolheu; sobra pequena (ruido do bloco de
    cache); intervalo maior que o TTL vigente (pausa: o cache expirou de qualquer jeito, e a troca de
    modelo ou de versao que veio junto, comum ao retomar, nao e a causa); modelo diferente do da chamada
    anterior (o cache e por modelo); versao do Claude Code diferente (muda o prompt do sistema e as
    ferramentas); sem horario; ou desconhecida. Modelo ou versao ausente numa das pontas nao e troca."""
    if anterior is None:
        if abre:
            return cc, 0, 0, None
        return (0, 0, cc, "retomada") if cr < 0.5 * ctx else (0, cc, 0, None)
    ctx_a, quando_a, ttl, modelo_a, versao_a = anterior[:5]
    inc = min(cc, max(0, ctx - ctx_a))
    rew = cc - inc
    if not rew:
        return 0, inc, 0, None
    if marcada:
        causa = "compactacao"
    elif ctx < ENCOLHEU * ctx_a:
        causa = "compactacao (deduzida)"
    elif rew <= REGRAVACAO_MINIMA:
        causa = "pequena"
    elif quando is not None and quando_a is not None and (quando - quando_a).total_seconds() > ttl * 60:
        causa = "pausa"
    elif modelo and modelo_a and modelo != modelo_a:
        causa = "troca de modelo"
    elif versao and versao_a and versao != versao_a:
        causa = "troca de versao"
    elif quando is None or quando_a is None:
        causa = "sem horario"
    else:
        causa = "desconhecida"
    return 0, inc, rew, causa


def detalhe_causa(causa, anterior, modelo, versao, quando):
    """O que a causa tem de verificavel, para a listagem das regravacoes inteiras."""
    if causa == "pausa":
        return f"{(quando - anterior[1]).total_seconds() / 60:.0f} min, TTL de {anterior[2]} min"
    if causa == "troca de modelo":
        return f"{anterior[3]} -> {modelo}"
    if causa == "troca de versao":
        return f"{anterior[4]} -> {versao}"
    return ""


def classe_erro(o, b, texto):
    """ambiente, usuario ou falha para um tool_result da linha `o`, ou None se nao for erro. O
    toolDenialKind da linha separa a negacao do ambiente (regra de permissao, modo automatico) da do
    usuario; sem ele, o texto do resultado, e o que sobra de erro e saida diferente de zero."""
    kind = o.get("toolDenialKind")
    if kind:
        return "usuario" if kind in NEGACAO_USUARIO else "ambiente"
    inicio = texto[:400]
    negado = "has been denied" in inicio
    if not (b.get("is_error") or negado):
        return None
    if TEXTO_USUARIO.search(inicio):
        return "usuario"
    return "ambiente" if negado else "falha"


def pessoa_do_claude(linhas, vistas):
    """Mensagens de pessoa de um transcript principal: a entrada de usuario, ou o anexo queued_command (a
    digitada em fila, que nao vira entrada de usuario), que nao e resultado de ferramenta, gancho ou aviso
    de sistema (isMeta), resumo de compactacao, subagente (isSidechain), `claude -p` (sdk-) nem mensagem de
    outra sessao ou notificacao (origin que nao e human; na fila, commandMode que nao e prompt). Sem origin,
    nao pode comecar por < nem por [Request interrupted. Retomada e a que vem logo depois de resposta com
    isApiErrorMessage; pergunta e o tool_use AskUserQuestion do assistente.

    vistas: o que ja contou, comum a todos os transcripts. A sessao retomada copia as linhas da anterior,
    com outro uuid e a mesma hora: a mensagem vale uma vez por (hora, texto), e a pergunta, por id."""
    conta = collections.Counter()
    erro_antes = False
    for o in linhas:
        cont = (o.get("message") or {}).get("content")
        blocos = cont if isinstance(cont, list) else []
        if o.get("type") == "assistant":
            erro_antes = bool(o.get("isApiErrorMessage"))
            for b in blocos:
                if isinstance(b, dict) and b.get("name") == "AskUserQuestion" and b.get("id") not in vistas:
                    vistas.add(b.get("id"))
                    conta["perguntas"] += 1
            continue
        origem = o.get("origin")
        anexo = o.get("attachment")
        if o.get("type") == "attachment" and isinstance(anexo, dict) and anexo.get("type") == "queued_command":
            if anexo.get("commandMode") != "prompt" or anexo.get("isMeta"):
                continue
            cont, origem = anexo.get("prompt"), anexo.get("origin")
            blocos = cont if isinstance(cont, list) else []
        elif o.get("type") != "user":
            continue
        if o.get("isSidechain") or o.get("isMeta") or o.get("isCompactSummary"):
            continue
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in blocos):
            continue
        if str(o.get("entrypoint") or "").startswith("sdk-"):
            continue
        texto = cont if isinstance(cont, str) else " ".join(b.get("text") or "" for b in blocos if isinstance(b, dict))
        if isinstance(origem, dict):
            if origem.get("kind") != "human":
                continue
        elif texto.startswith(("<", "[Request interrupted")):
            continue
        chave = (o.get("timestamp"), texto)
        if chave in vistas:
            continue
        vistas.add(chave)
        conta["mensagens"] += 1
        if erro_antes:
            conta["retomadas"] += 1
    return conta


def primeira_propria(fp):
    """Hora da 1a chamada que o proprio transcript fez; a copiada de outra sessao traz forkedFrom ou o
    sessionId dela. Ler nesta ordem le a origem antes da copia. Sem chamada propria, vai ao fim."""
    sessao = id_da_sessao(fp)
    with open(fp, errors="replace", encoding="utf-8") as f:
        for line in f:
            if not line.startswith("{") or '"usage"' not in line:
                continue
            try:
                o = json.loads(line)
            except ValueError:
                continue
            if o.get("type") == "api-request-blob" or o.get("forkedFrom") or o.get("sessionId", sessao) != sessao:
                continue
            if contexto((o.get("message") or {}).get("usage")):
                return o.get("timestamp") or "9999"
    return "9999"


def medir_claude(desde, so_sessao=None):
    """Claude Code. Uma resposta da API vira varias linhas do .jsonl, uma por bloco, com o mesmo
    message.id e o usage repetido: conta uma chamada por id, com o ultimo usage. Contar por linha
    multiplicava contexto e custo.

    Contexto e cache saem desse usage; a saida nao. O transcript de subagente grava o output_tokens
    parcial do streaming, e o ultimo de cada id fica abaixo do que a resposta escreveu. A saida da
    resposta e o maior entre o gravado e o escrito (texto, raciocinio visivel e entrada das
    ferramentas, cada bloco uma vez por id). O escrito e so piso: o raciocinio e cobrado, mas o bloco
    thinking sai vazio no transcript, e por isso onde o gravado e final ele passa do escrito.

    A sessao retomada ou bifurcada copia as linhas da anterior para o transcript dela: a chamada vale uma
    vez por (message.id, requestId), na sessao que a fez. O id sozinho nao basta, porque chamadas
    diferentes podem repeti-lo. Na copia, ela so serve de chamada anterior da seguinte.

    so_sessao: prefixo do id; so a sessao dele e os subagentes dela entram, e so os arquivos dela sao
    lidos: a sessao retomada, pedida sozinha, conta tambem o que copiou."""
    d = novo("tokens estimados x chamadas seguintes")
    d["skills"] = collections.Counter()
    pessoa_vistas = set()  # mensagem e pergunta ja contadas, entre transcripts
    skills_vistas = set()  # tool_use_id de Skill ja somado: o transcript repete o bloco
    bash_vistos = set()  # tool_use_id de resultado de Bash ja medido pelo tamanho
    contados = set()  # tool_use_id de erro ja somado: o transcript repete o bloco, e o id e unico no mundo
    chamadas_vistas = set()  # (message.id, requestId) ja contada em outro transcript
    arquivos = {fp for d in (DIR, DIR_ANTIGO) for fp in glob.glob(os.path.join(d, "**", "*.jsonl"), recursive=True)}
    for fp in sorted(arquivos, key=lambda fp: (primeira_propria(fp), fp)):
        sub = f"{os.sep}subagents{os.sep}" in fp
        # O subagente soma na sessao que o chamou: <sessao>/subagents/agent-*.jsonl
        sessao_id = id_da_sessao(fp)
        if so_sessao and not sessao_id.startswith(so_sessao):
            continue
        sessao = sessao_id[:8]
        linhas, abre_dentro = ler(fp, desde)
        agente = tipo_subagente(fp) if sub else None
        if not sub:  # a pessoa fala no transcript principal; o subagente e da conversa que o chamou
            d["pessoa"].update(pessoa_do_claude(linhas, pessoa_vistas))
        ultimo, inicio, esforco, quando, versao, pedido = {}, {}, {}, {}, {}, {}
        marcas = [i for i, o in enumerate(linhas) if o.get("isCompactSummary")]
        escrito, vistos = collections.Counter(), set()  # caracteres escritos por id e os blocos ja somados
        for i, o in enumerate(linhas):
            m = o.get("message") or {}
            if m.get("usage") and m.get("id"):
                ultimo[m["id"]] = (m, sub or bool(o.get("isSidechain")))
                pedido[m["id"]] = o.get("requestId")
                inicio.setdefault(m["id"], i)
                quando.setdefault(m["id"], hora(o))
                versao.setdefault(m["id"], o.get("version"))
                if o.get("effort"):
                    esforco.setdefault(m["id"], o["effort"])
                # Uma linha pode trazer mais de um bloco e o mesmo bloco pode voltar em outra linha
                # da resposta: cada bloco conta uma vez por id, pelo proprio JSON.
                cont = m.get("content")
                for b in cont if isinstance(cont, list) else ():
                    if not isinstance(b, dict):
                        continue
                    chave = (m["id"], json.dumps(b, sort_keys=True))
                    if chave not in vistos:
                        vistos.add(chave)
                        escrito[m["id"]] += escrita(b)
        # So a chamada paga entra na conta das vistas: a copia sem consumo nao esconde a de verdade
        pagas = {mid for mid, (m, _) in ultimo.items() if contexto(m["usage"])}
        copiadas = {mid for mid in pagas if (mid, pedido[mid]) in chamadas_vistas}
        chamadas_vistas.update((mid, pedido[mid]) for mid in pagas)
        primeira = abre_dentro
        anterior, ttl = None, TTL_5M
        for mid, (m, lateral) in ultimo.items():
            u = m["usage"]
            copiada = mid in copiadas
            if copiada:  # a 1a chamada deste transcript foi copiada: a proxima nao e preambulo
                primeira = False
            for it in () if copiada else u.get("iterations") or []:  # o topo do usage so traz a resposta; o resto fica aqui
                if isinstance(it, dict) and it.get("type", "message") != "message":
                    d["iter_fora"][it["type"]] += 1
            cr = u.get("cache_read_input_tokens") or 0
            cc = u.get("cache_creation_input_tokens") or 0
            inp = u.get("input_tokens") or 0
            det = u.get("cache_creation")  # gravacao por TTL; sem ele, tudo paga o de 5 min
            cc1h = (det.get("ephemeral_1h_input_tokens") or 0) if isinstance(det, dict) else 0
            if cr + cc + inp and not copiada:
                if primeira:
                    d["pre"][agente or "principal"].append(cr + cc + inp)
                primeira = False
                gravado = u.get("output_tokens") or 0
                saida = max(gravado, int(escrito[mid] / CHARS_POR_TOKEN))
                if saida > gravado:
                    d["piso"] += 1
                contar(d, m.get("model", "?"), cr, cc, inp, saida, sessao, lateral, agente, cc1h=cc1h, transcript=fp,
                       dia=quando[mid].astimezone().date().isoformat() if quando[mid] else "")
                grupo = "subagentes" if lateral else "principal"
                for chave, v in (("leitura", cr), ("gravacao", cc), ("entrada", inp), ("chamadas", 1)):
                    d["cache_tok"][(grupo, chave)] += v
                if quando[mid]:
                    dia = d["acerto_dia"][(grupo, quando[mid].date().isoformat())]
                    dia["leitura"] += cr
                    dia["total"] += cr + cc + inp
                    dia["chamadas"] += 1
                p = preco(m.get("model", "?"), cr + cc + inp)
                if p:
                    pi, po, _ = p
                    marcada = any(inicio.get(ant, -1) < k < inicio[mid] for k in marcas) if anterior else False
                    # Chamada lateral entre duas da principal no mesmo arquivo: nao ha o que comparar de modelo
                    # nem de versao com a anterior, que e de outro contexto
                    mesmo_lado = anterior is None or anterior[5] == lateral
                    modelo, ver = (m.get("model"), versao[mid]) if mesmo_lado else (None, None)
                    ini, inc, rew, causa = dividir_gravacao(
                        cr, cc, cr + cc + inp, anterior, abre_dentro and anterior is None, marcada, quando[mid],
                        modelo, ver)
                    tarifa = pi * mult_gravacao(cc, cc1h) / 1e6  # US$ por token gravado
                    ct = d["cache_tok"]
                    pausa = bool(anterior and quando[mid] and anterior[1] and mesmo_lado
                                 and TTL_5M < (quando[mid] - anterior[1]).total_seconds() / 60 <= TTL_1H)
                    # O subagente soma tambem no tipo dele: o TTL se ajusta por agente
                    for g in (grupo, agente) if sub else (grupo,):
                        ct[(g, "t_chamadas")] += 1
                        ct[(g, "t_ctx")] += cr + cc + inp
                        ct[(g, "novos")] += inc
                        ct[(g, "pausas_5_60")] += pausa
                        d["grav_tok"][(g, "total")] += cc
                        d["grav_tok"][(g, "1h")] += min(max(cc1h, 0), cc)
                    for cat, n in (("inicio", ini), ("incremento", inc), ("regravacao", rew)):
                        if n:
                            d["grav"][(grupo, cat)] += n * tarifa
                    if causa:
                        d["regrav"][causa] += rew * tarifa
                        d["regrav_n"][causa] += 1
                        if causa != "pequena":  # a sobra pequena e ruido do bloco, nao regravacao inteira
                            h = quando[mid].strftime("%Y-%m-%d %H:%M") if quando[mid] else "sem horario"
                            d["eventos"].append((rew * tarifa, grupo, h, sessao, rew, causa,
                                                 detalhe_causa(causa, anterior, m.get("model"), versao[mid], quando[mid])
                                                 if anterior else ""))
                    if not lateral:  # raciocinio e a saida cobrada que a resposta nao escreveu
                        r = d["raciocinio"][esforco.get(mid, SEM_ESFORCO)]
                        rac = max(0.0, saida - escrito[mid] / CHARS_POR_TOKEN)
                        r["chamadas"] += 1
                        r["tokens"] += rac
                        r["custo"] += rac * po / 1e6
                if cc:  # o TTL vigente e o da ultima gravacao; leitura pura nao diz
                    ttl = TTL_1H if 2 * cc1h >= cc and cc1h else TTL_5M
                anterior = (cr + cc + inp, quando[mid], ttl, m.get("model"), versao[mid], lateral)
                ant = mid
        # So a resposta que a contagem aceitou (contexto acima de zero, e nao copiada) carrega o bloco: a
        # copia sem consumo, de ferramenta que sincroniza sessoes, e a mensagem local nao sao chamada
        chamadas = sorted(inicio[mid] for mid in pagas - copiadas)
        nomes, comandos, por_id = {}, {}, collections.Counter()
        quem_agente = agente or "principal"
        for i, o in enumerate(linhas):
            m = o.get("message") or {}
            cont = m.get("content")
            if not isinstance(cont, list):
                continue
            # O bloco fica no contexto de toda chamada que vem depois dele
            restantes = len(chamadas) - bisect.bisect_left(chamadas, i)
            for b in cont:
                if not isinstance(b, dict):
                    continue
                t = b.get("type")
                if t == "tool_use":
                    if m.get("id") not in copiadas:
                        por_id[m.get("id")] += 1
                    nomes[b.get("id")] = b.get("name")
                    comandos[b.get("id")] = (b.get("input") or {}).get("command")
                    tok = escrita(b) / CHARS_POR_TOKEN
                    d["ocupacao"][f"comando:{b.get('name')}"] += tok * restantes
                    d["ocup_agente"][quem_agente] += tok * restantes
                    if b.get("name") == "Bash":
                        d["ocup_bash"][cabeca(comandos[b.get("id")])] += tok * restantes
                    elif b.get("name") == "Skill" and (b.get("id") is None or b.get("id") not in skills_vistas):
                        skills_vistas.add(b.get("id"))
                        skill = (b.get("input") or {}).get("skill") or "?"
                        grupo = "subagentes" if sub or o.get("isSidechain") else "principal"
                        d["skills"][(skill, grupo)] += 1
                elif t == "tool_result":
                    nm = nomes.get(b.get("tool_use_id"), "?")
                    c = b.get("content")
                    if isinstance(c, list):
                        tok = sum(
                            IMG_TOK
                            if isinstance(cb, dict) and cb.get("type") == "image"
                            else len(json.dumps(cb, ensure_ascii=False)) / CHARS_POR_TOKEN
                            for cb in c
                        )
                        texto = ""
                    else:
                        texto = c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)
                        tok = len(texto) / CHARS_POR_TOKEN
                    d["ocupacao"][f"resultado:{nm}"] += tok * restantes
                    d["ocup_agente"][quem_agente] += tok * restantes
                    if nm == "Bash":
                        d["ocup_bash"][cabeca(comandos.get(b.get("tool_use_id")))] += tok * restantes
                        d["ocup_res_bash"][quem_agente] += tok * restantes
                        tid_b = b.get("tool_use_id")
                        if tid_b is None or tid_b not in bash_vistos:
                            bash_vistos.add(tid_b)
                            # Em caracteres, so a conta: a imagem nao tem texto, e o conteudo nao fica guardado
                            chars = (len(texto) if not isinstance(c, list) else sum(
                                len(json.dumps(cb, ensure_ascii=False)) for cb in c
                                if not (isinstance(cb, dict) and cb.get("type") == "image")))
                            tam = d["bash_tam"][quem_agente]
                            tam[0] += 1
                            for j, lim in enumerate(LIMITES_BASH, 1):
                                tam[j] += chars > lim
                    elif nm == "Read":
                        d["ocup_res_read"][quem_agente] += tok * restantes
                    tid = b.get("tool_use_id")
                    classe = classe_erro(o, b, texto)
                    if classe and (tid is None or tid not in contados):
                        contados.add(tid)
                        d["erros"][nm] += 1
                        d["erros_classe"][classe] += 1
                        if nm == "Bash":
                            d["erros_bash"][(classe, cabeca(comandos.get(tid)))] += 1
                        if classe == "falha":
                            d["erros_falha"][nm] += 1
                            d["erros_falha_agente"][quem_agente] += 1
                elif t == "text":
                    quem = "assistant" if o.get("type") == "assistant" else "user"
                    d["ocupacao"][f"texto:{quem}"] += escrita(b) / CHARS_POR_TOKEN * restantes
                    d["ocup_agente"][quem_agente] += escrita(b) / CHARS_POR_TOKEN * restantes
        for n in por_id.values():
            d["ferramentas"][min(n, 4)] += 1
            d["ferr_agente"][quem_agente][min(n, 4)] += 1
    d["bash_teto"] = teto_bash()
    return d


def pessoa_do_opencode(con, args, so_sessao):
    """Mensagens de pessoa do opencode: as de sessao raiz (sem parent_id), fora dos agentes etapa e condutor,
    com parte de texto que nao e synthetic. Retomada e a que vem logo depois de resposta com erro, menos
    MessageAbortedError; pergunta e a ferramenta question, uma por parte."""
    conta = collections.Counter()
    partes = collections.defaultdict(list)
    for mid, tipo, ferramenta, sintetica in con.execute(
        """SELECT p.message_id, json_extract(p.data, '$.type'), json_extract(p.data, '$.tool'), json_extract(p.data, '$.synthetic')
           FROM part p JOIN message m ON m.id = p.message_id JOIN session s ON s.id = m.session_id
           WHERE s.directory = ? AND m.time_created >= ?""",
        args,
    ):
        partes[mid].append((tipo, ferramenta, sintetica))
    erro_antes = {}
    for mid, sessao, pai, dados in con.execute(
        """SELECT m.id, m.session_id, s.parent_id, m.data FROM message m JOIN session s ON s.id = m.session_id
           WHERE s.directory = ? AND m.time_created >= ? ORDER BY m.time_created""",
        args,
    ):
        if pai is not None or (so_sessao and not sessao.startswith(so_sessao)):
            continue  # a filha e de subagente; a de outra sessao fica fora do pedido
        o = json.loads(dados)
        if o.get("role") == "assistant":
            erro = o.get("error")
            erro_antes[sessao] = bool(erro) and (erro.get("name") if isinstance(erro, dict) else None) != "MessageAbortedError"
            conta["perguntas"] += sum(1 for tipo, ferramenta, _ in partes[mid] if tipo == "tool" and ferramenta == "question")
        elif o.get("role") == "user" and o.get("agent") not in ("etapa", "condutor") and any(
                tipo == "text" and not sintetica for tipo, _, sintetica in partes[mid]):
            conta["mensagens"] += 1
            if erro_antes.get(sessao):
                conta["retomadas"] += 1
    return conta


def medir_opencode(desde, so_sessao=None):
    """opencode. O banco e da maquina inteira, entao so entram as sessoes abertas nesta raiz; o
    subagente roda em sessao filha, e parent_id preenchido e o sinal de delegacao."""
    if not os.path.exists(OPENCODE_DB):
        return None
    desde_ms = 0 if desde == "0000-00-00" else int(dt.datetime.fromisoformat(desde).timestamp() * 1000)
    args = (RAIZ, desde_ms)
    d = novo("bytes gravados por tipo de parte")
    con = sqlite3.connect(f"file:{OPENCODE_DB}?mode=ro", uri=True)
    for dados, sessao, pai, criada in con.execute(
        """SELECT m.data, s.id, s.parent_id, m.time_created FROM message m JOIN session s ON s.id = m.session_id
           WHERE s.directory = ? AND m.time_created >= ? AND json_extract(m.data, '$.role') = 'assistant'""",
        args,
    ):
        if so_sessao and not (pai or sessao).startswith(so_sessao):
            continue  # a filha entra pela raiz
        o = json.loads(dados)
        t = o.get("tokens") or {}
        cache = t.get("cache") or {}
        cr, cc, inp = cache.get("read") or 0, cache.get("write") or 0, t.get("input") or 0
        if cr + cc + inp:
            contar(d, o.get("modelID", "?"), cr, cc, inp, t.get("output") or 0,
                   (pai or sessao)[-8:], pai is not None, o.get("agent", "?"), o.get("cost") or 0.0,
                   dia=dt.date.fromtimestamp(criada / 1000).isoformat())
    for (n,) in con.execute(
        """SELECT COUNT(*) FROM message m
           JOIN session s ON s.id = m.session_id
           JOIN part p ON p.message_id = m.id AND json_extract(p.data, '$.type') = 'tool'
           WHERE s.directory = ? AND m.time_created >= ? AND json_extract(m.data, '$.role') = 'assistant'
           GROUP BY m.id""",
        args,
    ):
        d["ferramentas"][min(n, 4)] += 1
    for tipo, ferramenta, tamanho in con.execute(
        """SELECT json_extract(p.data, '$.type'), json_extract(p.data, '$.tool'), SUM(LENGTH(p.data))
           FROM part p JOIN session s ON s.id = p.session_id
           WHERE s.directory = ? AND p.time_created >= ?
           GROUP BY 1, 2""",
        args,
    ):
        d["ocupacao"][f"{tipo}:{ferramenta}" if ferramenta else tipo] += tamanho
    d["pessoa"].update(pessoa_do_opencode(con, args, so_sessao))
    con.close()
    return d


def tarefas_da_sessao(so_sessao):
    """Os T-NNN que a sessao (o prefixo do id) citou nos `git commit` que ela rodou: o Bash do transcript
    dela e dos subagentes dela (a etapa e quem commita). Sem janela: a tarefa vale pelo commit, nao pela
    data da linha. Conjunto vazio se a sessao nao commitou tarefa."""
    achadas = set()
    for fp in {fp for d in (DIR, DIR_ANTIGO) for fp in glob.glob(os.path.join(d, "**", "*.jsonl"), recursive=True)}:
        if not id_da_sessao(fp).startswith(so_sessao):
            continue
        with open(fp, errors="replace", encoding="utf-8") as f:
            for line in f:
                if not line.startswith("{") or "git commit" not in line:
                    continue
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                if o.get("type") == "api-request-blob":  # repete o historico da requisicao
                    continue
                cont = (o.get("message") or {}).get("content")
                for b in cont if isinstance(cont, list) else ():
                    cmd = (b.get("input") or {}).get("command") if isinstance(b, dict) and b.get("name") == "Bash" else None
                    if isinstance(cmd, str) and "git commit" in cmd:
                        achadas.update(TAREFA.findall(cmd))
    return achadas


def _git_um(*args):
    """A saida de uma linha do git do cwd, ou None se falhar."""
    try:
        r = subprocess.run(["git", *args], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    return (r.stdout.strip() or None) if not r.returncode else None


def mensagem_neutra():
    """True so com git.mensagem "neutra" no spec/_fontes/kit.json da raiz do git do cwd (a mesma leitura do
    post-commit): ausente, ilegivel ou de outro valor vale `kit`, o resultado de sempre."""
    raiz = _git_um("rev-parse", "--show-toplevel")
    if not raiz:
        return False
    try:
        with open(os.path.join(raiz, "spec", "_fontes", "kit.json"), encoding="utf-8") as f:
            bloco = json.load(f).get("git")
        return isinstance(bloco, dict) and bloco.get("mensagem") == "neutra"
    except (OSError, ValueError, AttributeError):
        return False


def caminho_mapa():
    """O arquivo do contrato MapaTarefas (`<git-common-dir>/prumo/mapa`), ou None fora de git."""
    comum = _git_um("rev-parse", "--path-format=absolute", "--git-common-dir")
    if not comum:  # git antigo, sem --path-format: o caminho vem relativo ao cwd
        comum = _git_um("rev-parse", "--git-common-dir")
        raiz = _git_um("rev-parse", "--show-toplevel")
        if not comum or not raiz:
            return None
        comum = os.path.join(raiz, comum) if not os.path.isabs(comum) else comum
    return os.path.join(comum, "prumo", "mapa")


# O mapa publicado no ambiente, na raiz do projeto, lido sem git: o caminho do ContratoAmbiente.MAPA_TAREFAS
# (instalador/ambiente/contrato.py). O medidor nao importa o instalador: repete o caminho, e o teste o confere.
MAPA_AMBIENTE = "docs/plans/mapa-tarefas.tsv"


def caminho_mapa_ambiente():
    """O MAPA_AMBIENTE na raiz do git do cwd, ou None fora de git."""
    raiz = _git_um("rev-parse", "--show-toplevel")
    return os.path.join(raiz, MAPA_AMBIENTE) if raiz else None


def ler_mapa():
    """{sha: {T-NNN}} da uniao dos dois mapas de tarefas por commit: o local (<git-common-dir>/prumo/mapa) e o
    do ambiente (MAPA_AMBIENTE). Um sha nos dois soma as tarefas, sem repetir. None se nenhum dos dois se le."""
    por_sha, lido = {}, False
    for caminho in (caminho_mapa(), caminho_mapa_ambiente()):
        if not caminho:
            continue
        try:
            with open(caminho, encoding="utf-8", errors="replace") as f:
                linhas = f.read().splitlines()
        except OSError:
            continue
        lido = True
        for linha in linhas:
            tarefa, _, sha = linha.partition("\t")
            if TAREFA.fullmatch(tarefa) and sha.strip():
                por_sha.setdefault(sha.strip(), set()).add(tarefa)
    return por_sha if lido else None


def nao_medido(tarefas):
    """Por que o retrabalho da sessao nao se mede com a mensagem neutra, ou None se o mapa tem entrada de
    alguma das tarefas da sessao: sem o mapa, a tarefa nao esta no texto do commit e a conta sairia zerada."""
    mapa = ler_mapa()
    if mapa is None:
        return f"sem mapa local de tarefas ({caminho_mapa() or 'fora de git'}) nem o do ambiente ({MAPA_AMBIENTE})"
    if not tarefas or not any(t in tarefas for ts in mapa.values() for t in ts):
        return ("sem entrada no mapa local das tarefas da sessao ("
                + (", ".join(sorted(tarefas)) if tarefas else "a sessao nao citou tarefa") + ")")
    return None


def historico(desde, ate="9999-99-99"):
    """Commits feat, fix e refactor do git do cwd, do mais antigo ao mais novo, como (quando, tipo,
    dentro da janela [desde, ate), arquivos, tarefas citadas no cabecalho ou no corpo). Com a mensagem
    neutra, soma as dos mapas de tarefas (MapaTarefas: o local e o do ambiente) pelo sha do commit; com a `kit`,
    o mapa nao se le. Inclui os 14
    dias anteriores a janela, que o retrabalho precisa. None fora de git ou se o git falhar; lista
    vazia se nao houve commit desses tipos."""
    args = ["git", "-c", "core.quotepath=off", "log", "--no-merges", "--name-only",
            "--format=%x1e%cI%x1f%s%x1f%b%x1f%H%x1d"]
    try:
        if desde != "0000-00-00":  # 15 dias de folga: os 14 anteriores ao 1o fix da janela entram no log
            args.append("--since=" + (dt.date.fromisoformat(desde) - dt.timedelta(days=15)).isoformat())
        r = subprocess.run(args, capture_output=True, text=True, timeout=20)
        if r.returncode:
            return None
        commits = []
        por_sha = (ler_mapa() or {}) if mensagem_neutra() else {}
        for bloco in r.stdout.split("\x1e")[1:]:
            # O corpo pode ter varias linhas: a lista de arquivos so comeca depois do \x1d
            cab, _, arquivos = bloco.partition("\x1d")
            data, _, resto = cab.partition("\x1f")
            assunto, _, resto = resto.partition("\x1f")
            corpo, _, sha = resto.partition("\x1f")
            m = CONVENCIONAL.match(assunto)
            if m:
                tarefas = set(TAREFA.findall(assunto + "\n" + corpo))
                tarefas |= por_sha.get(sha.strip(), set())
                # O git novo escreve o fuso zero como "Z", que o fromisoformat so aceita do Python 3.11
                commits.append((dt.datetime.fromisoformat(data.replace("Z", "+00:00")), m.group(1), desde <= data[:10] < ate,
                                {a for a in arquivos.splitlines() if a}, tarefas))
        # O git lista do mais novo: inverter antes do sort estavel deixa a ordem do log entre datas iguais
        return sorted(reversed(commits), key=lambda c: c[0])
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def entregas(commits):
    """Quantos commits feat, fix ou refactor caem na janela: a entrega que o custo paga."""
    return sum(1 for c in commits if c[2])


def retrabalho(desde, commits=False, ate="9999-99-99", tarefas=None):
    """(pct, a, b) do git do cwd na janela, ou None. b: commits feat, fix e refactor da janela; a: os
    fix que tocam arquivo de um feat ou refactor dos 14 dias anteriores a ele. E o que o custo em
    token nao mostra: o fix que volta ao que acabou de ser feito. Fora de git ou sem commit: None.
    commits: o historico() ja lido, para o git nao rodar duas vezes; ate: teto exclusivo da janela.
    tarefas: o conjunto de T-NNN de uma sessao; so os commits que citam uma delas entram na conta, e o
    fix de outra tarefa sobre arquivo de feat da sessao fica de fora."""
    if commits is False:
        commits = historico(desde, ate)
    if commits is None:
        return None
    if tarefas is not None:
        commits = [c for c in commits if c[4] & tarefas]
    b = entregas(commits)
    if not b:
        return None
    a = len(voltas(commits))
    return round(100 * a / b, 1), a, b


def voltas(commits):
    """Pares (fix, entrega), por indice em commits: o fix da janela que toca arquivo de um feat ou
    refactor dos 14 dias anteriores, com o mais recente deles. E a regra do retrabalho, que conta o
    fix, e a da linha por executor, que conta a entrega."""
    pares = []
    for i, (quando, tipo, dentro, arquivos, *_) in enumerate(commits):
        if tipo != "fix" or not dentro:
            continue
        for j in range(i - 1, -1, -1):
            antes, tipo_antes, _, arquivos_antes, *_ = commits[j]
            if quando - antes > JANELA_RETRABALHO:
                break
            if tipo_antes != "fix" and arquivos & arquivos_antes:
                pares.append((i, j))
                break
    return pares


def executores(raiz=RAIZ):
    """{T-NNN: executor} do grafo das features (spec/features/**/*.md), pelo campo executor: de cada
    tarefa. Sem grafo, vazio: o projeto nao tem de onde tirar o degrau de uma entrega."""
    mapa = {}
    for fp in sorted(glob.glob(os.path.join(raiz, "spec", "features", "**", "*.md"), recursive=True)):
        try:
            with open(fp, encoding="utf-8", errors="replace") as f:
                linhas = f.read().splitlines()
        except OSError:
            continue
        tarefa = None
        for linha in linhas:
            m = TAREFA_GRAFO.match(linha)
            if m or linha.startswith("#"):
                tarefa = m.group(1) if m else None
                continue
            e = EXECUTOR.match(linha)
            if e and tarefa:
                mapa.setdefault(tarefa, e.group(1))
                tarefa = None
    return mapa


def voltas_por_executor(commits, exe):
    """{executor: (voltaram, entregas)} das entregas feat e refactor da janela. O executor sai da
    tarefa que o commit cita, no grafo: tarefas de executores diferentes dao "misto", tarefa que o
    grafo nao tem, "fora do grafo", e commit sem tarefa, "sem tarefa". Voltou: um fix dos 14 dias
    seguintes tocou arquivo dela."""
    voltaram = {j for _, j in voltas(commits)}
    r = collections.defaultdict(lambda: [0, 0])
    for j, (_, tipo, dentro, _, tarefas) in enumerate(commits):
        if tipo == "fix" or not dentro:
            continue
        donos = {exe[t] for t in tarefas if t in exe}
        dono = "sem tarefa" if not tarefas else "fora do grafo" if not donos else donos.pop() if len(donos) == 1 else "misto"
        r[dono][0] += j in voltaram
        r[dono][1] += 1
    return {k: tuple(v) for k, v in r.items()}


def retrabalho_antes_do_kit(dias, kit):
    """(pct, a, b, de, ate) da janela de `dias` dias que termina no dia do commit `kit`, ou None. E a
    serie do retrabalho: sem o numero de antes, o de depois nao diz se a delegacao piorou a qualidade.
    So git log, nenhum transcript; sem janela (historico inteiro) ou sem o commit no repo: None."""
    if not dias or not kit:
        return None
    try:
        r = subprocess.run(["git", "show", "-s", "--format=%cs", kit], capture_output=True, text=True, timeout=20)
        if r.returncode:
            return None
        ate = dt.date.fromisoformat(r.stdout.strip())
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    de = (ate - dt.timedelta(days=dias)).isoformat()
    medido = retrabalho(de, ate=ate.isoformat())
    return (*medido, de, ate.isoformat()) if medido else None


def kit_de_referencia(argv):
    """O commit da serie: --kit, senao a primeira linha de .claude/consumo-kit, senao None."""
    if "--kit" in argv:
        i = argv.index("--kit") + 1
        return argv[i] if i < len(argv) else None
    try:
        with open(KIT_ARQ, encoding="utf-8") as f:
            return f.readline().strip() or None
    except OSError:
        return None


def taxa_acerto(d, grupo):
    """(taxa em %, chamadas) do grupo: leitura / (leitura + gravacao + entrada), ou None sem chamada."""
    ct = d["cache_tok"]
    total = ct[(grupo, "leitura")] + ct[(grupo, "gravacao")] + ct[(grupo, "entrada")]
    return (100 * ct[(grupo, "leitura")] / total, ct[(grupo, "chamadas")]) if total else None


def recomendar_ttl(d, grupo):
    """Texto da recomendacao de TTL do grupo, pela conta do plano de cache (§4.4): 1 h compensa quando
    ha uma pausa de 5 a 60 min a cada K_TTL x C / n turnos, com C o contexto medio e n os tokens novos
    por turno. Sem horario ou sem tokens novos nao ha conta."""
    ct = d["cache_tok"]
    turnos, novos = ct[(grupo, "t_chamadas")], ct[(grupo, "novos")]
    if not turnos or not novos:
        return None
    c, n, pausas = ct[(grupo, "t_ctx")] / turnos, novos / turnos, ct[(grupo, "pausas_5_60")]
    limite = K_TTL * c / n
    conta = f"C {c / 1000:.0f}k, n {n / 1000:.1f}k, limite 1 pausa a cada {limite:.0f} turnos"
    if not pausas:
        return f"5 min (nenhuma pausa de {TTL_5M} a {TTL_1H} min em {turnos} turnos; {conta})"
    k = turnos / pausas
    achado = f"pausas de {TTL_5M} a {TTL_1H} min: {pausas} em {turnos} turnos, 1 a cada {k:.0f}; {conta}"
    return f"1 h ({achado})" if k <= limite else f"5 min ({achado})"


def recomendacoes_ttl(d):
    """(grupo, recomendacao) da principal e de cada tipo de subagente com MIN_TURNOS_TIPO turnos ou mais,
    do maior numero de turnos para o menor; a linha do tipo diz quanto da gravacao ja e de 1 h."""
    ct, grav = d["cache_tok"], d["grav_tok"]
    rec = recomendar_ttl(d, "principal")
    saida = [("principal", rec)] if rec else []
    fora = ("principal", "subagentes", "subagente")
    tipos = [g for g, chave in ct if chave == "t_chamadas" and g not in fora and ct[(g, chave)] >= MIN_TURNOS_TIPO]
    for g in sorted(tipos, key=lambda g: (-ct[(g, "t_chamadas")], g)):
        rec = recomendar_ttl(d, g)
        if rec:
            total = grav[(g, "total")]
            uso = 100 * grav[(g, "1h")] / total if total else 0.0
            saida.append((g, f"{rec}, em uso: 1 h em {uso:.0f}% da gravação"))
    return saida


def linha_skills(skills):
    """A linha SKILLS: as cargas pela ferramenta Skill, o total com a divisao principal e subagentes e,
    por skill, a mesma divisao. Sem carga, diz 0: a ausencia da linha confundiria com o runtime que nao
    mede, ou com uma versao do medidor sem ela."""
    total = sum(skills.values())
    grupos = collections.Counter()
    por_skill = collections.defaultdict(collections.Counter)
    for (skill, grupo), n in skills.items():
        grupos[grupo] += n
        por_skill[skill][grupo] += n
    divisao = lambda c: ", ".join(f"{g} {c[g]}" for g in ("principal", "subagentes") if c[g])
    linha = f"SKILLS {total} cargas pela ferramenta Skill"
    if not total:
        return linha
    ordem = sorted(por_skill.items(), key=lambda kv: (-sum(kv[1].values()), kv[0]))
    return (f"{linha} ({divisao(grupos)}): "
            + " | ".join(f"{sk} {sum(c.values())} ({divisao(c)})" for sk, c in ordem))


@dataclasses.dataclass
class ResumoDoMedidor:
    """O que o medidor calcula de um runtime, sem imprimir nada: o contrato entre o calcular_resumo, que
    o enche, e o imprimir_resumo, que o formata. `metricas` e o que a linha de base guarda (None sem
    chamada no periodo, quando `vazio`), e quem so quer a conta, como o aviso de consumo, le so ele.
    Cada campo e o valor ja calculado e ordenado: a impressao so escolhe o texto, nunca refaz a conta."""
    titulo: str
    janela: str
    vazio: bool
    metricas: dict = None
    # chamadas e contexto
    n: int = 0
    ctx_soma: int = 0
    media: int = 0
    mediana: int = 0
    p90: int = 0
    pico: int = 0
    acima: float = 0.0
    custo_txt: str = ""
    # contexto por agente: (agente, media, p90, transcripts, chamadas por transcript, chamadas); None sem transcript
    ctx_agentes: list = None
    ctx_agentes_mais: int = 0
    ctx_agentes_resto: int = 0
    # composicao do custo por componente, em %; None onde a tabela nao calculou o custo
    composicao: dict = None
    # gravacao: (grupo, US$, %, [(parte, US$, %)], % de tokens a 1 h ou None); None sem gravacao
    grav_grupos: list = None
    grav_causas: list = None  # (causa, US$, %, chamadas); None sem regravacao
    # taxa de acerto do cache: None sem dado de cache
    acerto_itens: list = None  # (grupo, %, chamadas)
    acerto_alerta: bool = False
    dias_ruins: list = None  # (%, dia), o pior primeiro
    eventos_total: int = 0
    eventos_caros: list = None  # as MAX_REGRAVACOES mais caras
    ttl: list = None  # (grupo, recomendacao)
    # pessoa: mensagens, as logo depois de limite ou erro (e o % delas) e perguntas do assistente
    pessoa_n: int = 0
    pessoa_retomadas: int = 0
    pessoa_pct: float = 0.0
    pessoa_perguntas: int = 0
    # saida
    sub: int = 0
    piso: int = 0
    saida_media: int = 0
    principais: int = 0
    saida_principal: int = None
    saida_sub: int = None  # media de saida por chamada de subagente; None sem subagente
    saida_agentes: list = None  # (agente, saida media, chamadas); None com um agente so
    raciocinio_custo: float = 0.0
    raciocinio_pct: float = 0.0
    raciocinio: list = None  # (esforco, chamadas, mUS$ por chamada, US$); None sem raciocinio
    preambulo: list = None  # (agente, mediana, transcripts), a principal primeiro
    lote: float = 0.0
    lote_dist: list = None  # (ferramentas por resposta, respostas)
    lote_agentes: list = None  # (agente, %, respostas)
    skills: object = None
    delegacao: float = 0.0
    tabelas: list = None  # (rotulo, [(nome, chamadas, cache lido, US$)], (a mais, chamadas a mais) ou None)
    sem_preco: list = None  # (modelo, chamadas)
    iter_fora: list = None  # (tipo, chamadas)
    # sessoes
    sessoes_n: int = 0
    sessoes_mediana: float = 0.0
    sessoes_caras: list = None  # (sessao, US$, % do custo, % do contexto, chamadas de subagente)
    concentradas: list = None  # (sessao, [(%, eixo)]) so dos eixos acima da meta
    # ocupacao do contexto
    rotulo_ocupacao: str = ""
    ocupacao: list = None  # (chave, tokens, %)
    ocupacao_recortes: list = None  # (rotulo, [(chave, tokens, %)])
    bash_tamanho: list = None  # (agente, resultados, [acima de cada limite]), a principal primeiro; None sem Bash
    bash_teto: tuple = None  # (teto em caracteres, origem ou None quando e o padrao do Claude Code)
    # erros: None sem erro
    erros_total: int = 0
    erros_classes: list = None  # (classe, erros)
    erros_bash: list = None  # (classe, [(cabeca, erros)])
    erros_ferramentas: list = None  # (ferramenta, erros)
    erros_falha: list = None  # (ferramenta, erros) da falha real, as 5 maiores; None sem falha
    erros_falha_outras: int = 0
    erros_falha_agentes: list = None  # (agente, erros)


def calcular_resumo(titulo, d, dias):
    """Calcula tudo o que o resumir mostra de um runtime e devolve o ResumoDoMedidor, sem imprimir.
    Sem chamada no periodo, o resumo sai `vazio` e sem metricas."""
    ctx = sorted(d["ctx"])
    janela = f"{dias} dias" if dias else "historico inteiro"
    if not ctx:
        return ResumoDoMedidor(titulo=titulo, janela=janela, vazio=True)
    n = len(ctx)
    media = sum(ctx) // n
    acima = 100 * sum(1 for c in ctx if c > TETO) / n
    fpr = d["ferramentas"]
    lote = 100 * fpr[1] / (sum(fpr.values()) or 1)
    delegacao = 100 * d["sub"] / n
    # Modelo sem preco custa zero na conta: o total em US$ nao pode sair como se fosse medido
    custo = f"US$ {d['custo']:.2f}"
    if d["sem_preco"]:
        modelos = ", ".join(m for m, _ in d["sem_preco"].most_common())
        com_preco = sum(c["chamadas"] for m, c in d["por_modelo"].items() if m not in d["sem_preco"] and not m.startswith("<"))
        custo = f"{custo} (parcial, sem preço: {modelos})" if com_preco else f"sem preço ({modelos})"
    ctx_agentes, ctx_agentes_mais, ctx_agentes_resto = None, 0, 0
    if d["transcr"]:  # so o Claude Code: o opencode nao separa o transcript
        ordem = sorted(d["ctx_agente"].items(), key=lambda kv: (kv[0] != "principal", -len(kv[1]), kv[0]))
        ctx_agentes = []
        for ag, v in ordem[:6]:
            v = sorted(v)
            nt = len(d["transcr"][ag]) or 1
            ctx_agentes.append((ag, sum(v) // len(v), v[int(len(v) * 0.9)], nt, len(v) / nt, len(v)))
        ctx_agentes_mais, ctx_agentes_resto = len(ordem) - 6, sum(len(v) for _, v in ordem[6:])
    custo_comp = sum(d["comp"].values())
    # so onde a tabela calculou o custo: o opencode grava o total sem separar
    pct = {k: 100 * d["comp"][k] / custo_comp for k in COMPONENTES} if custo_comp else None
    pct_custo = lambda v: 100 * v / d["custo"] if d["custo"] else 0.0
    regrav_total = sum(d["regrav"].values())
    # Fatia gravada a 1 h (2x) e nao a 5 min (1,25x), por grupo: diz o TTL que o Claude Code usou de fato
    pct_1h = {g: 100 * d["grav_tok"][(g, "1h")] / d["grav_tok"][(g, "total")]
              for g in ("principal", "subagentes") if d["grav_tok"][(g, "total")]}
    grav_grupos = grav_causas = None
    if d["grav"]:
        grav_grupos = []
        for grupo in ("principal", "subagentes"):
            itens = {c: d["grav"][(grupo, c)] for c in ("inicio", "incremento", "regravacao")}
            if any(itens.values()):
                grav_grupos.append((grupo, sum(itens.values()), pct_custo(sum(itens.values())),
                                    [(c, v, pct_custo(v)) for c, v in itens.items()], pct_1h.get(grupo)))
        if regrav_total:
            grav_causas = [(c, v, pct_custo(v), d["regrav_n"][c]) for c, v in d["regrav"].most_common()]
    taxas = {g: taxa_acerto(d, g) for g in ("principal", "subagentes")}
    acerto_itens, acerto_alerta, dias_ruins, eventos_total, eventos_caros, ttl = None, False, None, 0, None, None
    if d["cache_tok"]:  # so o Claude Code: o opencode nao separa leitura de gravacao por chamada
        acerto_itens = [(g, t[0], t[1]) for g, t in taxas.items() if t]
        tp = taxas["principal"]
        acerto_alerta = bool(tp and tp[1] >= MIN_ACERTO and tp[0] < PISO_ACERTO)
        dias_ruins = sorted(
            (100 * v["leitura"] / v["total"], dia) for (g, dia), v in d["acerto_dia"].items()
            if g == "principal" and v["chamadas"] >= MIN_ACERTO_DIA and v["total"]
            and 100 * v["leitura"] / v["total"] < PISO_ACERTO)
        if d["eventos"]:
            eventos = sorted(d["eventos"], key=lambda e: -e[0])
            eventos_total, eventos_caros = len(eventos), eventos[:MAX_REGRAVACOES]
        ttl = recomendacoes_ttl(d)
    saida_media = d["saida"] // n
    # Principal e subagente separados: o esforco mexe na saida da principal, e a media junta dilui isso
    principais = n - d["sub"]
    saida_principal = (d["saida"] - d["saida_sub"]) // principais if principais else None
    saida_agentes = None
    if len(d["agentes"]) > 1:
        ordem = sorted(d["agentes"].items(), key=lambda kv: (-kv[1]["chamadas"], kv[0]))
        saida_agentes = [(ag, c["saida"] // c["chamadas"], c["chamadas"]) for ag, c in ordem[:6]]
    rac_custo = sum(r["custo"] for r in d["raciocinio"].values())
    raciocinio = None
    if d["raciocinio"]:
        raciocinio = [(ef, r["chamadas"], 1000 * r["custo"] / r["chamadas"], r["custo"])
                      for ef, r in sorted(d["raciocinio"].items(), key=lambda kv: -kv[1]["chamadas"])]
    pre = {ag: (statistics.median(v), len(v)) for ag, v in d["pre"].items()}
    preambulo = [(ag, med, qtd) for ag, (med, qtd) in sorted(
        pre.items(), key=lambda kv: (kv[0] != "principal", -kv[1][1], kv[0]))]
    por_ag = sorted(d["ferr_agente"].items(), key=lambda kv: (-sum(kv[1].values()), kv[0]))
    lote_agentes = [(ag, 100 * c[1] / sum(c.values()), sum(c.values())) for ag, c in por_ag[:6]
                    ] if len(por_ag) > 1 else []
    tabelas = []
    for rotulo, grupo in (("MODELO", d["por_modelo"]), ("AGENTE", d["por_agente"])):
        itens = sorted(grupo.items(), key=lambda x: -x[1]["chamadas"])
        mais = (len(itens) - 5, sum(c["chamadas"] for _, c in itens[5:])) if len(itens) > 5 else None
        tabelas.append((rotulo, [(nome, c["chamadas"], c["cache"], c["custo"]) for nome, c in itens[:5]], mais))
    # A distribuicao por sessao vem antes de qualquer conclusao de habito: uma sessao fora da curva
    # puxa a media, a delegacao e o lote, e o relatorio passa a descrever ela.
    ses = sorted(d["sessoes"].items(), key=lambda kv: (-kv[1]["custo"], -kv[1]["ctx"]))
    ctx_total = sum(c["ctx"] for _, c in ses) or 1
    sessoes_mediana = statistics.median(c["custo"] for _, c in ses)
    sessoes_caras = [(k, c["custo"], pct_custo(c["custo"]), 100 * c["ctx"] / ctx_total, c["sub"]) for k, c in ses[:3]]
    # A maior fatia de cada eixo, que pode ser de sessoes diferentes: a sessao que domina o contexto ou
    # o subagente distorce a delegacao mesmo sem dominar o custo.
    fatias = collections.defaultdict(list)
    for eixo, rotulo, total in (("custo", "do custo", d["custo"]), ("ctx", "do contexto", ctx_total),
                                ("sub", "das chamadas de subagente", d["sub"])):
        if total and len(ses) > 1:
            k, c = max(ses, key=lambda kv: kv[1][eixo])
            fatias[k].append((100 * c[eixo] / total, rotulo))
    maior = max((p for fs in fatias.values() for p, _ in fs), default=0.0)
    concentradas = []
    for k, fs in fatias.items():
        altas = [(p, rotulo) for p, rotulo in fs if p >= META_CONCENTRACAO]
        if altas:
            concentradas.append((k, altas))
    tot = sum(d["ocupacao"].values()) or 1
    ocupacao = [(k, v, 100 * v / tot) for k, v in d["ocupacao"].most_common(6)]
    # Sublinhas dos mesmos tokens por outro recorte (so o Claude Code); o % e sobre o mesmo total
    ocupacao_recortes = [(rotulo, [(k, v, 100 * v / tot) for k, v in recorte.most_common(5)])
                         for rotulo, recorte in (("por agente", d["ocup_agente"]), ("Bash por cabeca", d["ocup_bash"]),
                                                 ("resultado:Bash por agente", d["ocup_res_bash"]),
                                                 ("resultado:Read por agente", d["ocup_res_read"])) if recorte]
    bash_tamanho = sorted(((ag, t[0], t[1:]) for ag, t in d["bash_tam"].items() if t[0]),
                          key=lambda x: (x[0] != "principal", -x[1], x[0])) or None
    erros_total, erros_classes, erros_bash, erros_ferramentas = 0, None, None, None
    erros_falha, erros_falha_outras, erros_falha_agentes = None, 0, None
    if d["erros"]:
        erros_total = sum(d["erros"].values())
        erros_classes = [(rot, d["erros_classe"][k]) for k, rot in CLASSES_ERRO.items() if d["erros_classe"][k]]
        erros_bash = []
        for k, rot in CLASSES_ERRO.items():
            cabecas = [(c, v) for (cl, c), v in d["erros_bash"].most_common() if cl == k][:5]
            if cabecas:
                erros_bash.append((rot, cabecas))
        erros_ferramentas = d["erros"].most_common(3)
        if d["erros_falha"]:  # a falha real sozinha, por ferramenta e por agente: o "por ferramenta" acima soma as tres classes
            itens = d["erros_falha"].most_common()
            erros_falha, erros_falha_outras = itens[:5], sum(v for _, v in itens[5:])
            erros_falha_agentes = d["erros_falha_agente"].most_common()
    pessoa = d["pessoa"]
    pessoa_pct = 100 * pessoa["retomadas"] / pessoa["mensagens"] if pessoa["mensagens"] else 0.0
    metricas = {"media": media, "pct_acima": round(acima, 1), "pct_lote": round(lote, 1),
                "pct_delegacao": round(delegacao, 1), "saida_media": saida_media, "chamadas": n,
                "custo_chamada": round(d["custo"] / n, 4), "pct_erros": round(100 * sum(d["erros"].values()) / n, 1),
                "custo": round(d["custo"], 4), "sessoes": len(ses), "pct_maior_sessao": round(maior, 1),
                # Sempre gravado, vazio quando todo modelo tem preco: e o que diz se o custo se compara
                "sem_preco": dict(d["sem_preco"])}
    if d["erros"]:  # qualidade e a negacao do usuario e a falha real; a negacao do ambiente e atrito com a trava
        metricas["pct_qualidade"] = round(100 * (d["erros_classe"]["usuario"] + d["erros_classe"]["falha"]) / n, 1)
        metricas["pct_ambiente"] = round(100 * d["erros_classe"]["ambiente"] / n, 1)
    if d["raciocinio"]:
        metricas["pct_raciocinio"] = round(pct_custo(rac_custo), 1)
    if d["grav"]:
        metricas["pct_regravacao"] = round(pct_custo(regrav_total), 1)
        metricas["pct_regrav_pausa"] = round(pct_custo(d["regrav"]["pausa"]), 1)
        metricas["pct_regrav_compactacao"] = round(
            pct_custo(d["regrav"]["compactacao"] + d["regrav"]["compactacao (deduzida)"]), 1)
        metricas["compactacoes"] = d["regrav_n"]["compactacao"] + d["regrav_n"]["compactacao (deduzida)"]
        metricas.update({f"pct_1h_{g}": round(v, 1) for g, v in pct_1h.items()})
    for g in ("principal", "subagentes"):
        t = taxas[g]
        if t:
            metricas[f"acerto_{g}"] = round(t[0], 1)
    if principais:
        metricas["saida_principal"] = saida_principal
    if custo_comp:
        metricas.update({f"pct_{k}": round(pct[k], 1) for k in COMPONENTES})
    if "principal" in pre:
        metricas["preambulo"] = int(pre["principal"][0])
    return ResumoDoMedidor(
        titulo=titulo, janela=janela, vazio=False, metricas=metricas, n=n, ctx_soma=sum(ctx), media=media,
        mediana=ctx[n // 2], p90=ctx[int(n * 0.9)], pico=ctx[-1], acima=acima, custo_txt=custo,
        ctx_agentes=ctx_agentes, ctx_agentes_mais=ctx_agentes_mais, ctx_agentes_resto=ctx_agentes_resto,
        composicao=pct, grav_grupos=grav_grupos, grav_causas=grav_causas, acerto_itens=acerto_itens,
        acerto_alerta=acerto_alerta, dias_ruins=dias_ruins, eventos_total=eventos_total,
        eventos_caros=eventos_caros, ttl=ttl, sub=d["sub"], piso=d["piso"], saida_media=saida_media,
        principais=principais, saida_principal=saida_principal,
        saida_sub=d["saida_sub"] // d["sub"] if d["sub"] else None, saida_agentes=saida_agentes,
        raciocinio_custo=rac_custo, raciocinio_pct=pct_custo(rac_custo), raciocinio=raciocinio,
        preambulo=preambulo, lote=lote, lote_dist=[(k, fpr[k]) for k in sorted(fpr)], lote_agentes=lote_agentes,
        skills=d["skills"], delegacao=delegacao, tabelas=tabelas, sem_preco=d["sem_preco"].most_common(),
        iter_fora=d["iter_fora"].most_common(), sessoes_n=len(ses), sessoes_mediana=sessoes_mediana,
        sessoes_caras=sessoes_caras, concentradas=concentradas, rotulo_ocupacao=d["rotulo_ocupacao"],
        ocupacao=ocupacao, ocupacao_recortes=ocupacao_recortes, bash_tamanho=bash_tamanho,
        bash_teto=d.get("bash_teto"), erros_total=erros_total,
        erros_classes=erros_classes, erros_bash=erros_bash, erros_ferramentas=erros_ferramentas,
        erros_falha=erros_falha, erros_falha_outras=erros_falha_outras, erros_falha_agentes=erros_falha_agentes,
        pessoa_n=pessoa["mensagens"], pessoa_retomadas=pessoa["retomadas"], pessoa_pct=pessoa_pct,
        pessoa_perguntas=pessoa["perguntas"])


def imprimir_resumo(r, meta_delegacao=True):
    """Imprime o bloco de um runtime a partir do ResumoDoMedidor: so formata, nao calcula."""
    if r.vazio:
        print(f"== {r.titulo} ({r.janela}): nenhuma chamada no periodo")
        return
    print(f"== {r.titulo} ({r.janela})")
    print(f"chamadas de API: {r.n} | contexto lido: {fmt(r.ctx_soma)} | custo equivalente: {r.custo_txt}")
    print(f"contexto por chamada: media {r.media // 1000}k | mediana {r.mediana // 1000}k | "
          f"p90 {r.p90 // 1000}k | pico {r.pico // 1000}k | acima de {TETO // 1000}k: {r.acima:.0f}%")
    if r.ctx_agentes is not None:
        itens = [f"{ag} media {med // 1000}k p90 {p90 // 1000}k, "
                 f"{nt} transcripts, {por_t:.1f} chamadas por transcript (n={qtd})"
                 for ag, med, p90, nt, por_t, qtd in r.ctx_agentes]
        print("CONTEXTO por agente: " + " | ".join(itens)
              + (f" | mais {r.ctx_agentes_mais}, com {r.ctx_agentes_resto} chamadas" if r.ctx_agentes_resto else ""))
    if r.composicao:
        print("COMPOSICAO DO CUSTO " + " | ".join(f"{rot} {r.composicao[k]:.1f}%" for k, rot in COMPONENTES.items()))
    if r.grav_grupos is not None:
        grupos = []
        for grupo, soma, pct_soma, itens, pct_1h in r.grav_grupos:
            grupos.append(f"{grupo} US$ {soma:.2f} ({pct_soma:.1f}%): "
                          + " | ".join(f"{c} US$ {v:.2f} ({p:.1f}%)" for c, v, p in itens)
                          + (f" | TTL de 1 h em {pct_1h:.1f}% dos tokens" if pct_1h is not None else ""))
        print("GRAVACAO " + " || ".join(grupos))
        if r.grav_causas:
            print("GRAVACAO regravacao por causa: " + " | ".join(
                f"{c} US$ {v:.2f} ({p:.1f}%, {qtd} chamadas)" for c, v, p, qtd in r.grav_causas))
    if r.acerto_itens is not None:
        itens = [f"{g} {taxa:.1f}% (n={qtd})" for g, taxa, qtd in r.acerto_itens]
        alerta = ""
        if r.acerto_alerta:
            alerta = (f" | ALERTA: a principal esta abaixo do piso de {PISO_ACERTO:.0f}%, o que regrava o contexto"
                      " inteiro esta em REGRAVACOES e GRAVACAO regravacao por causa")
        print("TAXA DE ACERTO do cache, leitura / (leitura + gravacao + entrada): " + " | ".join(itens) + alerta)
        if r.dias_ruins:
            print(f"TAXA DE ACERTO por dia: {len(r.dias_ruins)} dia(s) da principal abaixo de {PISO_ACERTO:.0f}% "
                  f"(com {MIN_ACERTO_DIA} chamadas ou mais), o pior {r.dias_ruins[0][1]} com {r.dias_ruins[0][0]:.1f}%")
        if r.eventos_total:
            print(f"REGRAVACOES inteiras {r.eventos_total}, as {min(r.eventos_total, MAX_REGRAVACOES)} mais caras (UTC): " + " | ".join(
                f"{h} {g} {ses} {tok / 1000:.0f}k US$ {custo:.2f} {causa}" + (f" ({det})" if det else "")
                for custo, g, h, ses, tok, causa, det in r.eventos_caros))
        for g, rec in r.ttl:
            print(f"TTL recomendado {g}: {rec}")
    partes = [f"SAIDA media de {r.saida_media} tokens por chamada"]
    if r.principais:
        partes.append(f"principal {r.saida_principal}")
    if r.sub:
        partes.append(f"subagente {r.saida_sub}")
    if r.piso:
        partes.append(f"piso em {r.piso} respostas: usage gravado abaixo do escrito, sem o raciocinio")
    print(" | ".join(partes))
    if r.saida_agentes is not None:
        print("SAIDA por agente: " + " | ".join(f"{ag} {saida} (n={qtd})" for ag, saida, qtd in r.saida_agentes))
    if r.raciocinio is not None:
        print(f"RACIOCINIO da principal US$ {r.raciocinio_custo:.2f} ({r.raciocinio_pct:.1f}%), a saida cobrada menos o escrito: "
              + " | ".join(f"{ef} {qtd} chamadas, {mus:.1f} mUS$ por chamada, US$ {custo:.2f}"
                           for ef, qtd, mus, custo in r.raciocinio))
    if r.preambulo:
        print("PREAMBULO mediano da 1a chamada de cada transcript: "
              + " | ".join(f"{ag} {med / 1000:.1f}k (n={qtd})" for ag, med, qtd in r.preambulo))
    dist = " ".join(f"{'4+' if k == 4 else k}:{qtd}" for k, qtd in r.lote_dist)
    ag_lote = "".join(f" | {ag} {p:.1f}% (n={qtd})" for ag, p, qtd in r.lote_agentes)
    print(f"LOTE {r.lote:.1f}% das respostas com 1 ferramenta, meta abaixo de {META_LOTE}%"
          f"{' VIOLADA: chamadas independentes vao na mesma resposta' if r.lote >= META_LOTE else ''} ({dist}){ag_lote}")
    if r.skills is not None:
        print(linha_skills(r.skills))
    if meta_delegacao:
        print(f"DELEGACAO {r.delegacao:.1f}% das chamadas em subagente ({r.sub}/{r.n}), meta {META_DELEGACAO}%"
              + (" VIOLADA: tarefa fechada vai para o executor barato do roteamento.md"
                 if r.delegacao < META_DELEGACAO else ""))
    else:
        print(f"DELEGACAO {r.delegacao:.1f}% das chamadas em subagente ({r.sub}/{r.n}), sem meta: a sessao ja roda no modelo barato")
    for rotulo, linhas_, mais in r.tabelas:
        for nome, chamadas, cache, custo in linhas_:
            print(f"{rotulo:7} {nome:30} {chamadas:6} chamadas  cache lido {fmt(cache):>6}"
                  f"  US$ {custo:9.2f}")
        if mais:
            print(f"{rotulo:7} mais {mais[0]}, com {mais[1]} chamadas")
    if r.sem_preco:
        print("SEM PRECO, fora do custo: " + ", ".join(f"{m} ({k} chamadas)" for m, k in r.sem_preco))
    if r.iter_fora:
        print("USO FORA DA CONTA (iteracao que nao e da resposta, como a do advisor): "
              + ", ".join(f"{t} ({k})" for t, k in r.iter_fora))
    print(f"SESSOES {r.sessoes_n}, mediana US$ {r.sessoes_mediana:.2f} por sessao | mais caras: "
          + " | ".join(f"{k} US$ {custo:.2f} ({pc:.0f}% do custo, {px:.0f}% do contexto,"
                       f" {sub}/{r.sub} chamadas de subagente)" for k, custo, pc, px, sub in r.sessoes_caras))
    print(f"PESSOA {r.pessoa_n} mensagens, {r.pessoa_retomadas} logo depois de limite ou erro ({r.pessoa_pct:.0f}%)"
          f" | {r.pessoa_perguntas} perguntas do assistente")
    for k, altas in r.concentradas:
        print(f"  CONCENTRADA: a sessao {k} responde por {' e '.join(f'{p:.0f}% {rotulo}' for p, rotulo in altas)}."
              " Media, delegacao e lote descrevem ela, nao um habito: nenhuma regra de roteamento sai desta medida sozinha")
    print(f"O QUE OCUPA O CONTEXTO ({r.rotulo_ocupacao}):")
    for k, v, p in r.ocupacao:
        print(f"  {k:40} {fmt(v):>7}  {p:4.1f}%")
    for rotulo, itens in r.ocupacao_recortes:
        print(f"  {rotulo}: " + " | ".join(f"{k} {fmt(v)} {p:.1f}%" for k, v, p in itens))
    if r.bash_tamanho:
        teto, origem = r.bash_teto or (BASH_TETO_PADRAO, None)
        quem = (f"teto configurado no dia da medicao: {teto}, {origem}" if origem
                else f"teto padrao do Claude Code, nenhum configurado: {teto}")
        print(f"  Bash por tamanho (resultados em caracteres; {quem}): " + " | ".join(
            f"{ag} " + ", ".join(f"{q} acima de {lim} ({100 * q / n:.0f}%)" for lim, q in zip(LIMITES_BASH, acima))
            + f", de {n}" for ag, n, acima in r.bash_tamanho))
    if r.erros_classes is not None:
        classes = "".join(f" | {rot} {qtd}" for rot, qtd in r.erros_classes)
        bash = "".join(f" | Bash, {rot}: " + ", ".join(f"{c} {v}" for c, v in cabecas) for rot, cabecas in r.erros_bash)
        print(f"ERROS {r.erros_total}, ~{fmt(r.erros_total * r.media)} de contexto desperdicado{classes} | por ferramenta: "
              + ", ".join(f"{k} {v}" for k, v in r.erros_ferramentas) + bash)
        if r.erros_falha is not None:
            print("  falha real por ferramenta: " + ", ".join(f"{k} {v}" for k, v in r.erros_falha)
                  + (f", outras {r.erros_falha_outras}" if r.erros_falha_outras else "")
                  + " | por agente: " + ", ".join(f"{k} {v}" for k, v in r.erros_falha_agentes))


def resumir(titulo, d, dias, meta_delegacao=True):
    """Imprime o bloco de um runtime e devolve as metricas que a linha de base guarda: o calcular_resumo
    e o imprimir_resumo, um depois do outro."""
    r = calcular_resumo(titulo, d, dias)
    imprimir_resumo(r, meta_delegacao)
    return r.metricas


# (chave na linha de base, rotulo, formato do valor, mostra a variacao relativa)
DELTAS = (
    ("media", "contexto medio", lambda v: f"{v // 1000}k", True),
    ("pct_acima", "acima de 200k", lambda v: f"{v:.1f}%", False),
    ("pct_lote", "lote", lambda v: f"{v:.1f}%", False),
    ("pct_delegacao", "delegacao", lambda v: f"{v:.1f}%", False),
    ("saida_media", "saida media", str, True),
    ("saida_principal", "saida principal", str, True),
    ("preambulo", "preambulo principal", lambda v: f"{v / 1000:.1f}k", True),
    ("custo_chamada", "custo por chamada", lambda v: f"US$ {v:.3f}", True),
    ("pct_erros", "erros", lambda v: f"{v:.1f}%", False),
    ("pct_qualidade", "erros de qualidade", lambda v: f"{v:.1f}%", False),
    ("pct_ambiente", "negacoes do ambiente", lambda v: f"{v:.1f}%", False),
    ("pct_raciocinio", "raciocinio", lambda v: f"{v:.1f}%", False),
    ("pct_regravacao", "regravacao", lambda v: f"{v:.1f}%", False),
    ("pct_regrav_pausa", "regravacao por pausa", lambda v: f"{v:.1f}%", False),
    ("pct_regrav_compactacao", "regravacao por compactacao", lambda v: f"{v:.1f}%", False),
    ("compactacoes", "compactacoes", str, True),
    ("acerto_principal", "taxa de acerto da principal", lambda v: f"{v:.1f}%", False),
    ("acerto_subagentes", "taxa de acerto dos subagentes", lambda v: f"{v:.1f}%", False),
    ("pct_1h_principal", "gravacao a 1 h na principal", lambda v: f"{v:.1f}%", False),
    ("pct_1h_subagentes", "gravacao a 1 h nos subagentes", lambda v: f"{v:.1f}%", False),
    ("pct_maior_sessao", "maior sessao no custo", lambda v: f"{v:.1f}%", False),
    ("custo_entrega", "custo por entrega", lambda v: f"US$ {v:.2f}", True),
    ("pct_retrabalho", "retrabalho", lambda v: f"{v:.1f}%", False),
    ("pct_entregas_tarefa", "entregas com tarefa citada", lambda v: f"{v:.1f}%", False),
    ("pct_volta_mecanico", "entregas do mecanico que voltaram", lambda v: f"{v:.1f}%", False),
    ("pct_volta_pleno", "entregas do pleno que voltaram", lambda v: f"{v:.1f}%", False),
    ("pct_volta_sessao", "entregas da sessao que voltaram", lambda v: f"{v:.1f}%", False),
    ("pct_leitura", "custo em leitura", lambda v: f"{v:.1f}%", False),
    ("pct_gravacao", "custo em gravacao", lambda v: f"{v:.1f}%", False),
    ("pct_entrada", "custo em entrada", lambda v: f"{v:.1f}%", False),
    ("pct_saida", "custo em saida", lambda v: f"{v:.1f}%", False),
)


# As metricas que saem do preco: o custo, a composicao dele, e as que so a chamada com preco alimenta
# (regravacao, raciocinio, gravacao a 1 h e compactacoes sao contadas no ramo que tem preco).
DEPENDE_DE_PRECO = frozenset((
    "custo_chamada", "custo_entrega", "pct_raciocinio", "pct_regravacao", "pct_regrav_pausa",
    "pct_regrav_compactacao", "compactacoes", "pct_1h_principal", "pct_1h_subagentes", "pct_maior_sessao",
    "pct_leitura", "pct_gravacao", "pct_entrada", "pct_saida",
))


def sem_preco_na_comparacao(antes, agora):
    """(modelos sem preco das duas pontas, linha de base gravada sem preco) quando o custo de uma nao
    se compara com o da outra; None quando se compara. Modelo sem preco entra com custo zero: a
    variacao sairia melhora falsa, ou, com o preco chegando depois, piora falsa. A linha de base
    gravada antes do campo sem_preco conta como sem preco quando tem custo zero com chamadas."""
    modelos = set(agora.get("sem_preco") or {})
    base_sem_preco = False
    if isinstance(antes.get("sem_preco"), dict):
        modelos |= set(antes["sem_preco"])
    else:
        custo = antes.get("custo", antes.get("custo_chamada"))
        base_sem_preco = custo is not None and not custo and bool(antes.get("chamadas"))
    return (len(modelos), base_sem_preco) if modelos or base_sem_preco else None


def custo_incomparavel(antes, agora):
    """O texto que o DELTA poe no lugar das metricas de custo, ou None quando o custo se compara."""
    r = sem_preco_na_comparacao(antes, agora)
    if r is None:
        return None
    n, base_sem_preco = r
    motivos = ([f"{n} modelo{'s' if n > 1 else ''} sem preco"] if n else []) + (
        ["linha de base gravada sem preco"] if base_sem_preco else [])
    return "custo nao comparavel: " + ", ".join(motivos)


def delta(antes, agora, incomparavel=None):
    """Uma linha com antes -> agora de cada metrica que as duas pontas guardam: uma linha de base
    gravada antes de a metrica existir so compara o que tem. Com `incomparavel` (o texto de
    custo_incomparavel), as metricas de preco saem, e o texto entra uma vez no lugar da primeira."""
    partes = []
    for chave, rotulo, formato, variacao in DELTAS:
        a, b = antes.get(chave), agora.get(chave)
        if a is None or b is None:
            continue
        if incomparavel and chave in DEPENDE_DE_PRECO:
            if incomparavel not in partes:
                partes.append(incomparavel)
            continue
        var = f" ({(b - a) / a * 100:+.0f}%)" if variacao and a else ""
        partes.append(f"{rotulo} {formato(a)} -> {formato(b)}{var}")
    return " | ".join(partes)


def por_dia(desde):
    """A linha de JSON do --por-dia: so numero, dia, assistente e nome de modelo, nada das conversas."""
    custos, sem_preco = [], set()
    for assistente, medir in (("claude", medir_claude), ("opencode", medir_opencode)):
        d = None if SO_OPENCODE and assistente == "claude" else medir(desde)
        if d is None:
            continue
        custos += [{"dia": dia, "assistente": assistente, "modelo": modelo, "custo": custo}
                   for (dia, modelo), custo in sorted(d["dia_modelo"].items())]
        sem_preco.update(d["sem_preco"])
    print(json.dumps({"custos": custos, "semPreco": sorted(sem_preco)}))
    return 0


def main():
    desde, dias = corte(sys.argv)
    if "--por-dia" in sys.argv:
        return por_dia(desde)
    sessao = sessao_pedida(sys.argv)
    vencida = None if SO_OPENCODE else precos_vencidos()
    if vencida:  # antes de tudo: com a tabela a conferir, todo numero em US$ abaixo vale menos
        print(texto_precos(vencida) + "\n")
    base = {}
    if os.path.exists(BASELINE):
        try:
            with open(BASELINE, encoding="utf-8") as f:
                base = json.load(f)
        except ValueError:
            print(f"linha de base ilegivel, ignorada: {BASELINE}")
    if base.get("contagem") != CONTAGEM and not sessao and (base.get("runtimes") or {}).pop("claude", None):
        base.get("git", {}).pop("custo_entrega", None)
        print(f"linha de base de {base.get('data', '?')} contou em dobro o que a sessão retomada copia: "
              "sem DELTA do Claude Code, regrave com --dias 14 --gravar-baseline")
    resumo = {}
    for chave, titulo, medir in (("claude", "CLAUDE CODE", medir_claude), ("opencode", "OPENCODE", medir_opencode)):
        if SO_OPENCODE and chave == "claude":
            continue
        dados = medir(desde, sessao)
        if dados is None:  # so o opencode devolve None: o banco dele nao existe
            print(f"== {titulo}: nenhuma conversa do OpenCode gravada nesta máquina\n")
            continue
        metricas = resumir(titulo, dados, dias, chave == "claude")
        if metricas:
            resumo[chave] = metricas
            antes = (base.get("runtimes") or {}).get(chave)
            if antes and not sessao:  # a linha de base e da janela, nao de uma sessao
                aviso = "" if base.get("periodo_dias") == dias else f", janela diferente ({base.get('periodo_dias')} dias)"
                # O opencode grava o proprio custo; a tabela de preco so vale no Claude Code
                incomparavel = custo_incomparavel(antes, metricas) if chave == "claude" else None
                print(f"DELTA contra a linha de base de {base.get('data', '?')}{aviso}: "
                      f"{delta(antes, metricas, incomparavel)}")
        print()
    git = {}
    commits = historico(desde)
    # Com --sessao, o git e o das tarefas que a sessao commitou: o resto do git log nao e dela
    da_sessao = tarefas_da_sessao(sessao) if sessao else None
    qualidade = retrabalho(desde, commits, tarefas=da_sessao)
    # Mensagem neutra: a tarefa nao esta no texto do commit, so no mapa; sem ele o retrabalho nao zera, nao se mede
    sem_mapa = nao_medido(da_sessao) if sessao and not qualidade and mensagem_neutra() else None
    claude = resumo.get("claude")
    # Sem commit na janela o custo nao comprou entrega: dito, em vez de calar o bloco
    sem_entrega = not sessao and commits is not None and not entregas(commits) and claude
    if qualidade or sem_entrega or sem_mapa:
        print("== QUALIDADE (git, mesma janela)")
    if qualidade:
        pct, a, b = qualidade
        git = {"pct_retrabalho": pct}
        print(f"RETRABALHO {pct}% ({a}/{b}): fix que volta a arquivo de feat ou refactor dos 14 dias anteriores"
              + ("; so os commits das tarefas da sessao" if sessao else ""))
        # A serie, o executor, o custo por entrega e a base sao da janela: com --sessao, so o retrabalho
        serie = None if sessao else retrabalho_antes_do_kit(dias, kit_de_referencia(sys.argv))
        if serie:
            pct_a, a_a, b_a, de, ate = serie
            git["pct_retrabalho_antes"] = pct_a
            # So compara quando a janela atual comeca no kit ou depois: antes disso ela mistura os dois lados
            razao = f", janela atual {pct / pct_a:.1f}x" if pct_a and desde >= ate else ""
            print(f"RETRABALHO antes do kit {pct_a}% ({a_a}/{b_a}): {dias} dias, de {de} a {ate} (exclusive){razao}")
        exe = {} if sessao else executores()
        por_exe = voltas_por_executor(commits, exe) if exe else {}
        if por_exe:
            # Diz se o degrau barato volta mais que os outros: e isto que veta descer trabalho ao mecanico
            ordem = [k for k in DEGRAUS if k in por_exe] + sorted(k for k in por_exe if k not in DEGRAUS)
            total = sum(n for _, n in por_exe.values())
            com_tarefa = total - por_exe.get("sem tarefa", (0, 0))[1]
            git["pct_entregas_tarefa"] = round(100 * com_tarefa / total, 1)
            git.update({f"pct_volta_{k}": round(100 * v / n, 1) for k, (v, n) in por_exe.items() if k in DEGRAUS})
            print("RETRABALHO por executor (entrega feat ou refactor que um fix dos 14 dias seguintes tocou): "
                  + " | ".join(f"{k} {100 * por_exe[k][0] / por_exe[k][1]:.0f}% ({por_exe[k][0]}/{por_exe[k][1]})"
                               for k in ordem)
                  + f"; entregas com tarefa citada {100 * com_tarefa / total:.0f}% ({com_tarefa}/{total})")
        if claude and not sessao:
            git["custo_entrega"] = round(claude["custo"] / b, 4)
            print(f"CUSTO POR ENTREGA US$ {claude['custo'] / b:.2f} (US$ {claude['custo']:.2f} no Claude Code / {b} commits "
                  f"feat, fix ou refactor) | por chamada US$ {claude['custo_chamada']:.3f}")
    elif sem_mapa:
        print(f"RETRABALHO não medido: mensagem neutra e {sem_mapa}")
    elif sem_entrega:
        print(f"CUSTO POR ENTREGA sem entrega na janela: nenhum commit feat, fix ou refactor "
              f"(US$ {claude['custo']:.2f} no Claude Code)")
    if qualidade or sem_entrega or sem_mapa:
        # Base gravada antes do bloco existir nao tem "git": nao ha o que comparar, e nao e erro. O custo
        # por entrega e o custo do Claude Code: compara so quando o dos runtimes compara.
        base_claude = (base.get("runtimes") or {}).get("claude") or {}
        diff = None if sessao else delta(base.get("git") or {}, git, custo_incomparavel(base_claude, claude or {}))
        if diff:
            print(f"DELTA contra a linha de base de {base.get('data', '?')}: {diff}")
        print()
    if "--gravar-baseline" in sys.argv and resumo:
        os.makedirs(os.path.dirname(BASELINE), exist_ok=True)
        with open(BASELINE, "w", encoding="utf-8") as f:
            json.dump({"data": dt.date.today().isoformat(), "periodo_dias": dias, "contagem": CONTAGEM, "runtimes": resumo,
                       **({"git": git} if git else {})}, f, indent=2)
            f.write("\n")
        print(f"linha de base gravada em {os.path.relpath(BASELINE)}")
    # Depois do relatorio inteiro e da linha de base: o aviso so muda o codigo, nao corta a medida
    return SEM_PRECO_SAIDA if any(r.get("sem_preco") for r in resumo.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
