"""Modelos por harness: o que o instalar valida e grava. Quem grava é o instalador, nunca a IA.

Três papéis por harness. O nome do papel não muda: a trava do pleno e os roteiros dependem dele.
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
opencode.json. O resto do arquivo é da instância e não se mexe.
"""
import difflib
import json
import os
import re
import shutil
import subprocess

RUNTIMES = ("claude", "opencode")
PAPEIS = ("principal", "leve", "pleno")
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


def binario_opencode():
    """O opencode desta máquina. PRUMO_OPENCODE troca o binário (os testes usam isso)."""
    return os.environ.get("PRUMO_OPENCODE") or shutil.which("opencode")


def listar_opencode(binario=None):
    """Os ids que `opencode models` lista nesta máquina, em ordem. None se não há binário, se o
    comando falha ou se a lista vem vazia: nesses casos o opencode não está configurado."""
    b = binario or binario_opencode()
    if not b:
        return None
    try:
        r = subprocess.run([b, "models"], capture_output=True, text=True, timeout=TIMEOUT_LISTA)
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
        return "inherit é o modelo de quem chamou e só vale no leve e no pleno"
    if papel != "principal" and valor in SO_SESSAO:
        return "%s só vale na sessão principal; no agente use haiku, sonnet, opus, fable ou inherit" % valor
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


def avisos(por_runtime):
    """Os avisos dos modelos resolvidos, sem bloquear, uma frase por achado, com o comando de
    correção: degrau invertido no Claude (o tier do leve acima do do pleno, legível no próprio
    nome), degraus fundidos (o mesmo id no leve e no pleno) e juízes fundidos (o mesmo id no
    principal e no pleno: o juiz-forte e o juiz-medio ficam iguais, D13). Entre provedores o kit
    não tem tabela de força e não avisa o que não sabe: as respostas ficam lado a lado no resumo,
    e quem decide é o dev. Frases sem prefixo; quem imprime colore."""
    avisos = []
    for papel, valor in sorted((por_runtime.get("claude") or {}).items()):
        if isinstance(valor, str) and valor and not conhecido_claude(valor, papel):
            avisos.append("aviso: claude:%s: %s não é alias nem id claude-...: vale se for o nome do "
                          "modelo no seu provedor ou gateway (ARN do Bedrock, implantação do Foundry); "
                          "confira, porque o Claude Code só acusa na primeira chamada" % (papel, valor))
    for papel, valor in sorted((por_runtime.get("claude") or {}).items()):
        if valor == "fable":
            avisos.append("aviso: claude:%s: o fable depende do plano; sem ele o kit usa o opus nesse papel em "
                          "tempo de uso. Para fixar o opus: --modelo claude:%s=opus" % (papel, papel))
    for runtime, escolhas in por_runtime.items():
        principal, pleno = escolhas.get("principal"), escolhas.get("pleno")
        if principal and principal == pleno:
            avisos.append("aviso: %s: o mesmo modelo no principal e no pleno (%s): o juiz-forte e o juiz-medio "
                          "ficam iguais, e o juiz roda no modelo do autor; corrigir com --modelo "
                          "%s:principal=ID ou --modelo %s:pleno=ID" % (runtime, principal, runtime, runtime))
        leve = escolhas.get("leve")
        if not (leve and pleno):
            continue
        if leve == pleno:
            avisos.append("aviso: %s: o mesmo modelo no leve e no pleno (%s): os degraus se "
                          "fundiram, e o mecanico paga preço de pleno; corrigir com --modelo "
                          "%s:leve=ID ou --modelo %s:pleno=ID" % (runtime, leve, runtime, runtime))
            continue
        if runtime == "claude":
            d_leve, d_pleno = _degrau_claude(leve), _degrau_claude(pleno)
            if d_leve is not None and d_pleno is not None and d_leve > d_pleno:
                avisos.append("aviso: claude: o leve (%s) é degrau acima do pleno (%s): corrigir "
                              "trocando os dois com --modelo claude:leve=%s --modelo "
                              "claude:pleno=%s" % (leve, pleno, pleno, leve))
    return avisos


def trocar_model(texto, valor):
    """O texto do agente com o campo model do cabeçalho trocado por valor. None se o arquivo não
    tem cabeçalho ou não tem campo model: nesse caso não há o que trocar, e o instalador avisa."""
    if not texto.startswith("---\n"):
        return None
    fim = texto.find("\n---\n", 4)
    if fim < 0:
        return None
    cabecalho, corpo = texto[:fim + 1], texto[fim + 1:]
    novo, n = re.subn(r"(?m)^model:[ \t]*.*$", "model: " + valor, cabecalho, count=1)
    if n == 0:
        return None
    return novo + corpo


def modelo_do_cabecalho(texto):
    """O valor do campo model do cabeçalho do agente, ou None. Só o cabeçalho conta."""
    if not texto.startswith("---\n"):
        return None
    fim = texto.find("\n---\n", 4)
    if fim < 0:
        return None
    achado = re.search(r"(?m)^model:[ \t]*(.*)$", texto[:fim + 1])
    return achado.group(1).strip() if achado else None


def _pode_gravar(atual, valor, origem):
    """O padrão respeita o que o projeto escreveu; flag e resposta no terminal mandam. Sem origem
    (chamada direta da API) a gravação é explícita, como nas versões anteriores."""
    return origem is None or origem in ORIGENS_EXPLICITAS or atual in (None, "") \
        or atual in MARCADORES_MODELO or atual == valor


def _ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def _gravar(caminho, texto):
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


def com_modelos_opencode(dados, escolhas):
    """O dict do opencode.json com model, small_model e o explore seguindo o principal. Puro: o
    remover usa a mesma regra para reconhecer a própria gravação do instalar."""
    novo = dict(dados)
    if escolhas.get("principal"):
        novo["model"] = escolhas["principal"]
        agente = dict(novo.get("agent") if isinstance(novo.get("agent"), dict) else {})
        agente["explore"] = dict(agente.get("explore") or {}, model=escolhas["principal"])
        novo["agent"] = agente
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


def _opencode_json(proj, escolhas, feito, pulado, origens=None):
    """model e small_model do opencode.json; o explore segue o principal. Só grava se mudou.
    Com origem não explícita, o model que o projeto escreveu não é trocado pelo padrão."""
    caminho = os.path.join(proj, "opencode.json")
    if not os.path.isfile(caminho):
        pulado.append("opencode.json: ainda não existe")
        return
    try:
        dados = json.loads(_ler(caminho))
    except ValueError:
        pulado.append("opencode.json: não é JSON válido, nada gravado")
        return
    efetivas = _opencode_efetivas(dados, escolhas, origens)
    for papel, chave in (("principal", "model"), ("leve", "small_model")):
        if escolhas.get(papel) and papel not in efetivas and dados.get(chave) not in (None, ""):
            pulado.append("opencode.json: modelo próprio preservado (%s %s)" % (chave, dados[chave]))
    novo = com_modelos_opencode(dados, efetivas)
    if novo == dados:
        if not any(chave in dados for chave in ("model", "small_model")):
            pulado.append("opencode.json: ainda não tem modelo")
        else:
            pulado.append("opencode.json: os modelos já estão gravados")
        return
    _gravar(caminho, json.dumps(novo, indent=2, ensure_ascii=False) + "\n")
    feito.append("opencode.json: model %s, small_model %s" % (efetivas.get("principal", "-"),
                                                              efetivas.get("leve", "-")))


def aplicar(proj, modelos, origens=None):
    """Grava os modelos escolhidos nos agentes e no opencode.json do projeto. modelos é
    {runtime: {papel: valor}}; papel sem valor fica como está (pendente). origens é a fonte de cada
    valor (flag, tty, kit.json, padrao): fora de flag/tty, o padrão só troca placeholder conhecido.
    Devolve o que gravou e o que não precisou gravar, com o motivo."""
    feito, pulado = [], []
    for runtime in RUNTIMES:
        escolhas = modelos.get(runtime) or {}
        if not escolhas:
            continue
        por_origem = (origens or {}).get(runtime) or {}
        for rel, papel in AGENTES_POR_PAPEL[runtime].items():
            valor = escolhas.get(papel)
            if not valor:
                continue
            caminho = os.path.join(proj, rel)
            if not os.path.isfile(caminho):
                pulado.append(f"{rel}: ainda não existe")
                continue
            texto = _ler(caminho)
            atual = modelo_do_cabecalho(texto)
            if not _pode_gravar(atual, valor, por_origem.get(papel)):
                pulado.append(f"{rel}: model próprio preservado ({atual})")
                continue
            novo = trocar_model(texto, valor)
            if novo is None:
                pulado.append(f"{rel}: sem campo model no cabeçalho")
            elif novo == texto:
                pulado.append(f"{rel}: model já é {valor}")
            else:
                _gravar(caminho, novo)
                feito.append(f"{rel}: model {valor}")
        if runtime == "opencode":
            _opencode_json(proj, escolhas, feito, pulado, por_origem)
    return {"feito": feito, "pulado": pulado}
