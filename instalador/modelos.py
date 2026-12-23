"""Modelos por harness: o que o instalar valida e grava. Quem grava é o instalador, nunca a IA.

Três papéis por harness. O nome do papel não muda: a trava do pleno e os roteiros dependem dele.
A pessoa não lê o papel, e sim o degrau dele (forte, médio, leve), que muda de harness: ver ESCADA.
- principal: a sessão. No Claude Code o kit só registra, porque quem escolhe é o dev (/model). No
  opencode é a chave model do opencode.json, e o explore usa o mesmo modelo.
- leve: o mecanico, o navegador e a leitura (levantamento no Claude; small_model no opencode).
- pleno: o pleno, o agente de julgamento local.

Validação no Claude, pelo que o Claude Code documenta (sub-agents e model-config, 30/11/2026):
- leve e pleno (o campo model do agente): haiku, sonnet, opus, fable, inherit ou um id claude-...;
- principal (a sessão): os mesmos aliases e ids, mais best, opusplan, default e as variantes [1m].
O valor de um papel que não vale no outro (inherit na sessão; best, opusplan e default no agente) é
recusado, e o erro de digitação de um alias também, com a sugestão. Nome que o kit não conhece, mas
pode ser o do provedor ou do gateway (ARN do Bedrock, implantação do Foundry), entra com aviso: o
Claude Code também não recusa de saída e só acusa na primeira chamada.
No opencode, o id tem de estar na lista de `opencode models` desta máquina. Sem lista, o opencode
não está configurado e o modelo não é aceito: não há como saber se a API responde.

O que se grava é só o campo model do cabeçalho de cada agente de instância e as chaves do
opencode.json. O resto do arquivo é da instância e não se mexe: a quebra de linha fica, e no
opencode.json só muda a linha do modelo. Só quando falta a chave de um modelo escolhido o JSON é
reescrito inteiro. A gravação é atômica, e o arquivo que falha não para os outros.

No opencode, o papel sem modelo escolhido fica sem a linha: o opencode usa o modelo que a pessoa já
usa. A lacuna que a peça do kit traz (<MODELO_...>) diz o papel de cada agente; com ela no projeto o
opencode não começa, então quem grava a tira. Quando alguém escolhe um modelo, a linha entra.
"""
import difflib
import json
import os
import re
import shutil
import subprocess

from instalador.borda import gravacao

RUNTIMES = ("claude", "opencode")
PAPEIS = ("principal", "leve", "pleno")  # a ordem dos dados (kit.json e flags), que não muda
# A escada de cada assistente, do forte ao leve: é a ordem em que tudo o que a pessoa lê mostra os papéis.
ESCADA = {"claude": ("principal", "pleno", "leve"), "opencode": ("pleno", "principal", "leve")}
NOMES_DEGRAU = ("forte", "médio", "leve")
NOMES = {"claude": "Claude Code", "opencode": "OpenCode"}  # o assistente, como a pessoa lê
ALIAS_CLAUDE = ("haiku", "sonnet", "opus", "fable")  # o que o seletor oferece, nos três papéis
SO_AGENTE = ("inherit",)  # o modelo de quem chamou: não existe na sessão
SO_SESSAO = ("best", "opusplan", "default")  # /model e settings; o agente não os documenta
# Nome de modelo de provedor ou gateway: sem espaço nem aspas, o que o cabeçalho YAML aceita cru.
RE_NOME_CLAUDE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/@-]*(\[1m\])?")
# O fable fica no degrau do opus (decisão do dono, 09/12/2026): é o mesmo patamar de força e de custo para o
# aviso de degrau invertido, e quando o plano não o oferece o kit cai para o opus (pecas/claude/hooks/aviso-fable.py).
DEGRAU = {"haiku": 0, "sonnet": 1, "opus": 2, "fable": 2}
RE_CLAUDE_ID = re.compile(r"claude-[a-z0-9][a-z0-9.-]*")
RE_OPENCODE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9][A-Za-z0-9._:/-]*")
TIMEOUT_LISTA = 30
# Marcadores que o kit deixa no lugar do modelo. O padrão só troca esses valores: o modelo que o
# projeto escreveu é dele, e resposta sem flag ou terminal não tem poder de sobrescrever.
MARCADORES_MODELO = ("<MODELO_PRINCIPAL>", "<MODELO_LEVE>", "<MODELO_PLENO>")
ORIGENS_EXPLICITAS = ("flag", "tty")
# O marcador como valor YAML: cru ou entre aspas, com ou sem comentário depois.
VALOR_LACUNA = r"""(["']?)(%s)\1(?:[ \t]+#[^\r\n]*)?""" % "|".join(MARCADORES_MODELO)
RE_VALOR_LACUNA = re.compile(VALOR_LACUNA)
RE_LINHA_LACUNA = re.compile(r"(?m)^model:[ \t]*" + VALOR_LACUNA + r"[ \t]*\r?\n")
# A entrada do opencode na ação modelos quando ninguém escolheu modelo: nenhum papel, só a lacuna a
# tirar. A chave não é papel, e o plano da instalação a mostra como está escrita.
SEM_ESCOLHA = {"modelo": "o que já usa"}

# Qual papel cada agente de instância recebe, por harness. O navegador só existe com o opcional.
AGENTES_POR_PAPEL = {
    "claude": {".claude/agents/mecanico.md": "leve", ".claude/agents/navegador.md": "leve",
               ".claude/agents/levantamento.md": "leve", ".claude/agents/pleno.md": "pleno",
               ".claude/agents/etapa.md": "principal", ".claude/agents/condutor.md": "pleno",
               ".claude/agents/juiz-forte.md": "principal", ".claude/agents/juiz-medio.md": "pleno"},
    "opencode": {".opencode/agents/mecanico.md": "leve", ".opencode/agents/navegador.md": "leve",
                 ".opencode/agents/pleno.md": "pleno", ".opencode/agents/etapa.md": "principal",
                 ".opencode/agents/condutor.md": "pleno", ".opencode/agents/juiz-forte.md": "pleno",
                 ".opencode/agents/juiz-medio.md": "principal"},
}
# Os juízes seguem a D10 de 051226-7: o juiz-forte fica no papel do modelo forte de cada harness (o
# principal no Claude, o pleno no opencode); o juiz-medio, no outro papel.


def nome_degrau(runtime, papel):
    """O nome que a pessoa lê para o papel: a posição dele na escada do assistente."""
    return NOMES_DEGRAU[ESCADA[runtime].index(papel)]


def dicas_ja_escolhidos(runtime, papel, escolhidos):
    """{modelo: "já é o forte"} com o que foi escolhido nos degraus acima do papel; escolhidos é {papel: modelo}."""
    por = {}
    for acima in ESCADA[runtime][:ESCADA[runtime].index(papel)]:
        if escolhidos.get(acima):
            por.setdefault(escolhidos[acima], []).append("o " + nome_degrau(runtime, acima))
    return {modelo: "já é " + " e ".join(nomes) for modelo, nomes in por.items()}


def binario_opencode():
    """O opencode desta máquina. PRUMO_OPENCODE troca o binário (os testes usam isso)."""
    return os.environ.get("PRUMO_OPENCODE") or shutil.which("opencode")


def listar_opencode(proj, binario=None):
    """Os ids que `opencode models` lista para este projeto, em ordem: o opencode.json dele pode somar modelo. None se não há binário, se o
    comando falha ou se a lista vem vazia: nesses casos o opencode não está configurado."""
    b = binario or binario_opencode()
    if not b:
        return None
    try:
        r = subprocess.run([b, "models"], cwd=proj, env=dict(os.environ, PWD=proj), capture_output=True, text=True,
                           timeout=TIMEOUT_LISTA)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    ids = {l.strip() for l in r.stdout.splitlines() if RE_OPENCODE_ID.fullmatch(l.strip())}
    return sorted(ids) or None


def opcoes(runtime, lista_opencode):
    """O que se pode responder para o harness: os aliases no Claude; a lista no opencode (ou nada)."""
    if runtime == "claude":
        return list(ALIAS_CLAUDE)
    return list(lista_opencode or [])


def conhecido_claude(valor, papel=None):
    """O valor é um que o Claude Code documenta para o papel? (papel None: o do agente.)"""
    base = valor[:-len("[1m]")] if valor.endswith("[1m]") else valor
    if papel == "principal":
        return (valor in ALIAS_CLAUDE or valor in SO_SESSAO or bool(RE_CLAUDE_ID.fullmatch(base))
                or base in ("sonnet", "opus", "opusplan"))
    return valor in ALIAS_CLAUDE or valor in SO_AGENTE or bool(RE_CLAUDE_ID.fullmatch(valor))


def recusa_claude(valor, papel=None):
    """Por que o valor não vale para o papel no Claude, numa frase; None quando vale."""
    if not isinstance(valor, str) or not RE_NOME_CLAUDE.fullmatch(valor):
        return "não é nome de modelo (sem espaço, aspas nem ponto e vírgula)"
    if papel == "principal" and valor in SO_AGENTE:
        return "inherit é o modelo de quem chamou e só vale no médio (pleno) e no leve"
    if papel != "principal" and valor in SO_SESSAO:
        return "%s só vale no forte (principal), a sua sessão; no médio e no leve use haiku, sonnet, opus, fable ou inherit" % valor
    if not conhecido_claude(valor, papel) and not valor.startswith("claude-"):
        parecido = difflib.get_close_matches(valor.lower(), ALIAS_CLAUDE + SO_AGENTE + SO_SESSAO, 1, 0.75)
        if parecido:
            return "parece erro de digitação: você quis dizer %s?" % parecido[0]
    return None


def aceita(runtime, valor, lista_opencode=None, papel=None):
    """Vale o modelo para o harness? Ver a docstring: no Claude, pelo papel; no opencode, só o que a
    lista traz."""
    if not isinstance(valor, str) or not valor:
        return False
    if runtime == "claude":
        return recusa_claude(valor, papel) is None
    return bool(lista_opencode) and valor in lista_opencode


def _degrau_claude(valor):
    """O degrau do modelo do Claude, lido do próprio nome: alias direto, ou o tier dentro do id
    claude-<tier>-... Sem tier no nome, None: o kit não inventa força que não sabe."""
    if valor in DEGRAU:
        return DEGRAU[valor]
    for tier in ("opus", "fable", "sonnet", "haiku"):
        if tier in valor:
            return DEGRAU[tier]
    return None


def avisos(por_runtime, volta=False):
    """Os avisos dos modelos resolvidos, sem bloquear, uma frase por achado: degrau invertido no
    Claude (o tier do leve acima do do pleno, legível no próprio nome), degraus fundidos (o mesmo id
    no leve e no pleno) e juízes fundidos (o mesmo id no principal e no pleno: o juiz-forte e o
    juiz-medio ficam iguais, D13). Entre provedores o kit não tem tabela de força e não avisa o que
    não sabe: as respostas ficam lado a lado no resumo, e quem decide é o dev.
    Com volta (a pessoa ainda está diante das perguntas), o fim manda voltar; sem ela, traz o comando,
    numa linha própria. Frases sem prefixo; quem imprime põe o prefixo, quebra e colore."""
    def fim(comando, na_tela="Para trocar, escolha Voltar e corrigir.", rotulo="Para trocar"):
        return " " + na_tela if volta else "\n%s: %s" % (rotulo, comando)

    avisos = []
    claude = por_runtime.get("claude") or {}
    do_claude = [(papel, claude[papel]) for papel in ESCADA["claude"] if papel in claude]
    for papel, valor in do_claude:
        if isinstance(valor, str) and valor and not conhecido_claude(valor, papel):
            avisos.append("No Claude Code, o prumo não conhece o nome do modelo %s (%s). Ele vale se for o "
                          "nome no seu provedor ou gateway (ARN do Bedrock, implantação do Foundry). Confira: "
                          "o Claude Code só acusa na primeira chamada."
                          % (nome_degrau("claude", papel), valor)
                          + fim("--modelo claude:%s=ID" % papel))
    for papel, valor in do_claude:
        if valor == "fable":
            avisos.append("No Claude Code, o modelo %s é o fable, que depende do plano. Sem ele, o prumo "
                          "usa o opus no lugar, na hora de rodar." % nome_degrau("claude", papel)
                          + fim("--modelo claude:%s=opus" % papel, "Para fixar o opus, escolha Voltar e corrigir.",
                                "Para fixar o opus"))
    for runtime, escolhas in por_runtime.items():
        principal, pleno = escolhas.get("principal"), escolhas.get("pleno")
        if principal and principal == pleno:
            avisos.append("No %s, o modelo forte e o médio são o mesmo (%s). Funciona, mas quem confere o "
                          "trabalho usa o mesmo modelo de quem o fez." % (NOMES[runtime], principal)
                          + fim("--modelo %s:principal=ID ou --modelo %s:pleno=ID" % (runtime, runtime)))
        leve = escolhas.get("leve")
        if not (leve and pleno):
            continue
        do_pleno = nome_degrau(runtime, "pleno")
        if leve == pleno:
            avisos.append("No %s, o modelo %s e o leve são o mesmo (%s). Funciona, mas os dois degraus viram "
                          "um, e as tarefas simples pagam o preço do %s." % (NOMES[runtime], do_pleno, leve, do_pleno)
                          + fim("--modelo %s:pleno=ID ou --modelo %s:leve=ID" % (runtime, runtime)))
            continue
        if runtime == "claude":
            d_leve, d_pleno = _degrau_claude(leve), _degrau_claude(pleno)
            if d_leve is not None and d_pleno is not None and d_leve > d_pleno:
                avisos.append("No Claude Code, o modelo leve (%s) é mais forte que o médio (%s). Funciona, mas "
                              "as tarefas simples saem mais caras que as difíceis." % (leve, pleno)
                              + fim("--modelo claude:pleno=%s --modelo claude:leve=%s" % (leve, pleno),
                                    "Para trocar os dois, escolha Voltar e corrigir.", "Para trocar os dois"))
    return avisos


def _partes(texto):
    """(cabeçalho, resto) do agente, ou None se o arquivo não tem cabeçalho."""
    abre = re.match("\ufeff?---\r?\n", texto)  # o BOM e o CRLF são do arquivo da pessoa, e ficam
    fim = abre and re.compile(r"\n---\r?\n").search(texto, abre.end())
    if not fim:
        return None
    return texto[:fim.start() + 1], texto[fim.start() + 1:]


def trocar_model(texto, valor, incluir=False):
    """O texto do agente com o campo model do cabeçalho trocado por valor. None se o arquivo não
    tem cabeçalho ou não tem campo model: nesse caso não há o que trocar, e o instalador avisa.
    Com incluir (o opencode), a linha que falta entra logo abaixo do mode, o lugar onde a peça do
    kit a traz; sem mode, no fim do cabeçalho."""
    partes = _partes(texto)
    if partes is None:
        return None
    cabecalho, corpo = partes
    novo, n = re.subn(r"(?m)^model:[ \t]*[^\r\n]*", lambda _: "model: " + valor, cabecalho, count=1)
    if n == 0:
        if not incluir:
            return None
        modo = re.search(r"(?m)^mode:.*\n", cabecalho)
        onde = modo.end() if modo else len(cabecalho)
        quebra = "\r\n" if "\r\n" in cabecalho else "\n"
        novo = cabecalho[:onde] + "model: " + valor + quebra + cabecalho[onde:]
    return novo + corpo


def tirar_lacuna(texto):
    """O agente sem a linha model que ainda traz a lacuna do kit; o resto, como está."""
    partes = _partes(texto)
    if partes is None:
        return texto
    return RE_LINHA_LACUNA.sub("", partes[0], count=1) + partes[1]


def modelo_do_cabecalho(texto):
    """O valor do campo model do cabeçalho do agente, ou None. Só o cabeçalho conta."""
    partes = _partes(texto)
    if partes is None:
        return None
    achado = re.search(r"(?m)^model:[ \t]*(.*)$", partes[0])
    if not achado:
        return None
    valor = achado.group(1).strip()
    lacuna = RE_VALOR_LACUNA.fullmatch(valor)
    return lacuna.group(2) if lacuna else valor


def _pode_gravar(atual, valor, origem):
    """O padrão respeita o que o projeto escreveu; flag e resposta no terminal mandam. Sem origem
    (chamada direta da API) a gravação é explícita, como nas versões anteriores."""
    return origem is None or origem in ORIGENS_EXPLICITAS or atual in (None, "") \
        or atual in MARCADORES_MODELO or atual == valor


def _ler(caminho):
    with open(caminho, encoding="utf-8", newline="") as f:
        return f.read()


def _gravar(caminho, texto):
    gravacao.gravar_texto(caminho, texto, newline="")


def _motivo(e):
    """Por que o arquivo não foi acertado, em poucas palavras."""
    if isinstance(e, UnicodeDecodeError):
        return "não é texto UTF-8"
    if isinstance(e, UnicodeError):
        return "tem um caractere que não se grava em UTF-8"
    return getattr(e, "strerror", None) or str(e)


SAI = object()  # a chave que sai, na lista de mudanças do opencode.json


def _mudancas(antes, depois, caminho=()):
    """[(caminho da chave, valor novo ou SAI)] que leva antes a depois; None se depois traz chave que antes
    não tem."""
    if any(chave not in antes for chave in depois):
        return None
    saida = []
    for chave, velho in antes.items():
        if chave not in depois:
            saida.append((caminho + (chave,), SAI))
        elif depois[chave] != velho:
            if not (isinstance(velho, dict) and isinstance(depois[chave], dict)):
                saida.append((caminho + (chave,), depois[chave]))
                continue
            dentro = _mudancas(velho, depois[chave], caminho + (chave,))
            if dentro is None:
                return None
            saida += dentro
    return saida


def _pula(texto, pos):
    return re.compile(r"[ \t\r\n]*").match(texto, pos).end()


def _membros(texto, abre):
    """(chave, início da chave, início do valor, fim do valor) de cada membro do objeto que abre em
    texto[abre]. O texto já passou pelo json.loads."""
    ler, membros, pos = json.JSONDecoder().raw_decode, [], _pula(texto, abre + 1)
    while texto[pos] != "}":
        chave, fim = ler(texto, pos)
        valor = _pula(texto, _pula(texto, fim) + 1)  # depois do ":"
        fim = ler(texto, valor)[1]
        membros.append((chave, pos, valor, fim))
        pos = _pula(texto, fim)
        if texto[pos] == ",":
            pos = _pula(texto, pos + 1)
    return membros


def _editar(texto, caminho, novo):
    """O texto JSON com o valor da chave do caminho trocado, ou sem a chave (SAI), com a vírgula certa. O
    resto fica byte a byte. Com chave repetida, vale a última, como no json.loads."""
    abre = _pula(texto, 0)
    for chave in caminho[:-1]:
        abre = [m for m in _membros(texto, abre) if m[0] == chave][-1][2]
    membros = _membros(texto, abre)
    i = max(n for n, m in enumerate(membros) if m[0] == caminho[-1])
    _, chave_em, valor_em, fim = membros[i]
    if novo is not SAI:
        return texto[:valor_em] + json.dumps(novo, ensure_ascii=False) + texto[fim:]
    if len(membros) == 1:
        return texto[:abre + 1] + texto[_pula(texto, fim):]
    if i + 1 < len(membros):
        return texto[:chave_em] + texto[membros[i + 1][1]:]
    return texto[:membros[i - 1][3]] + texto[fim:]


def _texto_opencode(texto, antes, depois):
    """O texto novo do opencode.json: só as linhas do modelo mudam; com chave a criar, o JSON inteiro, na
    quebra de linha do arquivo. None se a troca no texto não der o objeto esperado."""
    mudancas = _mudancas(antes, depois)
    if mudancas is None:
        inteiro = json.dumps(depois, indent=2, ensure_ascii=False) + "\n"
        return inteiro.replace("\n", "\r\n") if "\r\n" in texto else inteiro
    for caminho, novo in mudancas:
        texto = _editar(texto, caminho, novo)
    return texto if json.loads(texto) == depois else None


def sem_lacuna_opencode(dados):
    """O dict do opencode.json sem as chaves de modelo que ainda trazem a lacuna do kit. O explore
    existe só por causa do modelo: sem ele, sai, e o agent vazio também. Puro, como o de baixo."""
    novo = {k: v for k, v in dados.items() if not (k in ("model", "small_model") and v in MARCADORES_MODELO)}
    agente = novo.get("agent")
    explore = agente.get("explore") if isinstance(agente, dict) else None
    if isinstance(explore, dict) and explore.get("model") in MARCADORES_MODELO:
        agente = dict(agente, explore={k: v for k, v in explore.items() if k != "model"})
        if not agente["explore"]:
            del agente["explore"]
        novo["agent"] = agente
        if not agente:
            del novo["agent"]
    return novo


def com_modelos_opencode(dados, escolhas):
    """O dict do opencode.json com model, small_model e o explore seguindo o principal. Puro: o
    remover usa a mesma regra para reconhecer a própria gravação do instalar."""
    novo = dict(dados)
    if escolhas.get("principal"):
        novo["model"] = escolhas["principal"]
        agente = novo.get("agent") or {}
        explore = (agente.get("explore") or {}) if isinstance(agente, dict) else None
        if isinstance(explore, dict):  # o agent ou o explore que não é objeto é da pessoa, e fica
            novo["agent"] = dict(agente, explore=dict(explore, model=escolhas["principal"]))
    if escolhas.get("leve"):
        novo["small_model"] = escolhas["leve"]
    return novo


def _opencode_efetivas(dados, escolhas, origens):
    """As escolhas que podem ser gravadas sem apagar o que o projeto escreveu. Sem origem, tudo é
    explícito (a chamada direta da API e os testes antigos)."""
    efetivas = {}
    for papel in ("principal", "leve"):
        valor = escolhas.get(papel)
        if not valor:
            continue
        chave = "model" if papel == "principal" else "small_model"
        atual = dados.get(chave)
        origem = (origens or {}).get(papel)
        if _pode_gravar(atual, valor, origem):
            efetivas[papel] = valor
    return efetivas


def _opencode_json(proj, escolhas, feito, pulado, falhou, origens, gravar):
    """model e small_model do opencode.json; o explore segue o principal. Só grava se mudou.
    Com origem não explícita, o model que o projeto escreveu não é trocado pelo padrão."""
    caminho = os.path.join(proj, "opencode.json")
    if not os.path.isfile(caminho):
        pulado.append("opencode.json: ainda não existe")
        return
    texto = _ler(caminho)
    try:
        dados = json.loads(texto)
    except ValueError:
        pulado.append("opencode.json: não é JSON válido, nada gravado")
        return
    if not isinstance(dados, dict):
        pulado.append("opencode.json: não é um objeto JSON, nada gravado")
        return
    limpos = sem_lacuna_opencode(dados)
    efetivas = _opencode_efetivas(limpos, escolhas, origens)
    for papel, chave in (("principal", "model"), ("leve", "small_model")):
        if escolhas.get(papel) and papel not in efetivas and limpos.get(chave) not in (None, ""):
            pulado.append("opencode.json: modelo próprio preservado (%s %s)" % (chave, dados[chave]))
    novo = com_modelos_opencode(limpos, efetivas)
    agente = limpos.get("agent")
    explore = agente.get("explore") if isinstance(agente, dict) else None
    proprio = explore.get("model") if isinstance(explore, dict) else None
    principal = efetivas.get("principal")
    if principal and proprio and not _pode_gravar(proprio, principal, (origens or {}).get("principal")):
        novo["agent"]["explore"]["model"] = proprio
        pulado.append("opencode.json: modelo próprio preservado (agent.explore.model %s)" % proprio)
    if novo == dados:
        if not any(chave in dados for chave in ("model", "small_model")):
            pulado.append("opencode.json: sem modelo, o OpenCode usa o que você já usa")
        else:
            pulado.append("opencode.json: os modelos já estão gravados")
        return
    texto = _texto_opencode(texto, dados, novo)
    if texto is None:
        falhou.append("opencode.json: não foi acertado (trocar só a linha não daria o resultado esperado; "
                      "veja se há chave repetida)")
        return
    gravar(caminho, texto)
    feito.append("opencode.json: model %s, small_model %s" % (efetivas.get("principal", "-"), efetivas.get("leve", "-"))
                 if efetivas else "opencode.json: linha do modelo tirada")


def lacunas_opencode(proj, copiados=()):
    """(com, ilegiveis): os arquivos do opencode com lacuna de modelo a tirar, e (arquivo, motivo) dos que
    não se leem. O arquivo que as cópias vão criar (copiados) traz a do kit; o que já está é lido."""
    com, ilegiveis = [], []
    for rel in list(AGENTES_POR_PAPEL["opencode"]) + ["opencode.json"]:
        caminho = os.path.join(proj, rel)
        if not os.path.isfile(caminho):
            if rel in copiados:
                com.append(rel)
            continue
        try:
            texto = _ler(caminho)
            if rel != "opencode.json":
                if tirar_lacuna(texto) != texto:
                    com.append(rel)
                continue
            dados = json.loads(texto)
        except OSError:
            ilegiveis.append((rel, "não se lê"))
            continue
        except ValueError:
            ilegiveis.append((rel, "não é JSON válido" if rel == "opencode.json" else "não é texto UTF-8"))
            continue
        if isinstance(dados, dict) and sem_lacuna_opencode(dados) != dados:
            com.append(rel)
    return com, ilegiveis


def _agente(caminho, rel, valor, origem, incluir, feito, pulado, gravar):
    """Um agente: grava o valor no model do cabeçalho; sem valor, tira a lacuna do kit."""
    texto = _ler(caminho)
    if not valor:
        novo = tirar_lacuna(texto)
        if novo != texto:
            gravar(caminho, novo)
            feito.append(f"{rel}: linha do modelo tirada")
        return
    atual = modelo_do_cabecalho(texto)
    if not _pode_gravar(atual, valor, origem):
        pulado.append(f"{rel}: model próprio preservado ({atual})")
        return
    novo = trocar_model(texto, valor, incluir=incluir)
    if novo is None:
        pulado.append(f"{rel}: sem campo model no cabeçalho")
    elif novo == texto:
        pulado.append(f"{rel}: model já é {valor}")
    else:
        gravar(caminho, novo)
        feito.append(f"{rel}: model {valor}")


def aplicar(proj, modelos, origens=None, so=None, gravar=_gravar):
    """Grava os modelos escolhidos nos agentes e no opencode.json do projeto. modelos é
    {runtime: {papel: valor}}; no Claude, papel sem valor fica como está (pendente); no opencode,
    perde a lacuna do kit (SEM_ESCOLHA quando nenhum papel tem valor). origens é a fonte de cada
    valor (flag, tty, kit.json, padrao): fora de flag/tty, o padrão só troca placeholder conhecido.
    so limita a gravação a esses arquivos (o atualizar, na instância que acabou de trazer). gravar troca
    quem escreve: com um que não escreve, o feito diz o que mudaria.
    Devolve o que gravou, o que não precisou gravar, com o motivo, e o que falhou: o arquivo que
    falha fica como estava, e os outros seguem."""
    feito, pulado, falhou = [], [], []
    for runtime in RUNTIMES:
        escolhas = modelos.get(runtime) or {}
        if not escolhas:
            continue
        opencode = runtime == "opencode"
        por_origem = (origens or {}).get(runtime) or {}
        for rel, papel in AGENTES_POR_PAPEL[runtime].items():
            valor = escolhas.get(papel)
            if (so is not None and rel not in so) or not (valor or opencode):
                continue
            caminho = os.path.join(proj, rel)
            if not os.path.isfile(caminho):
                if valor:
                    pulado.append(f"{rel}: ainda não existe")
                continue
            try:
                _agente(caminho, rel, valor, por_origem.get(papel), opencode, feito, pulado, gravar)
            except (OSError, ValueError) as e:
                falhou.append(f"{rel}: não foi acertado ({_motivo(e)})")
        if opencode and (so is None or "opencode.json" in so):
            try:
                _opencode_json(proj, escolhas, feito, pulado, falhou, por_origem, gravar)
            except (OSError, ValueError) as e:
                falhou.append(f"opencode.json: não foi acertado ({_motivo(e)})")
    return {"feito": feito, "pulado": pulado, "falhou": falhou}
