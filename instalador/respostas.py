"""Respostas do instalar: cada chave vem de uma fonte, nesta ordem: flag, kit.json,
terminal e padrão. Assim, rodar de novo com as mesmas respostas dá o mesmo resultado.

Formas:
- manifesto: o maquina.json lido. "opcionais" é o catálogo; sem a chave, catálogo vazio.
- args: dict com "etapas" (ignorar, maquina, modelos, trava), "runtimes" (lista ou None),
  "opcionais" ({chave: bool}, só o que veio por flag), "ignorar" (str ou None),
  "versionar" (nenhum, spec, docs, ambos ou None), "trava" (bool ou None), "anterior"
  ("resolvido" ou None) e "modelos" ({harness: {papel: valor}}, só o que veio por flag).
- perguntar(itens) devolve {chave: valor}. Cada item é um dict com "chave", "titulo", "ajuda",
  "tipo", "opcoes", "padrao", "consentimento" e, quando cabe, "passo": (n, total), "rotulos" e
  "dicas" (o rótulo e o efeito de cada opção, em palavras de quem usa). "tipo" é
  "runtimes" (valor: lista), "simnao" (valor: bool), "escolha" (valor: str), "modulos"
  (valor: lista) ou "modelo" (valor: str, validado por runtime; o item traz "runtime",
  "dica", "validas" e, no opencode, "lista"). Chave ausente na volta fica pendente. O título
  é curto e a explicação vem nas linhas de "ajuda": a pergunta nunca é uma linha gigante.
  Saem em até duas chamadas: runtimes primeiro, e depois os módulos (numa pergunta só), os
  modelos, versionar, ignorar e trava, já com os runtimes respondidos. Na primeira pergunta do
  segundo lote, perguntar pode levantar terminal.Voltar: o resolver refaz a de runtimes.
- resolver(proj, manifesto, args, perguntar) devolve {"valor": {...}, "origem": {...}}, com as
  chaves runtimes, opcionais.CHAVE, modelo.HARNESS.PAPEL, versionar, ignorar, trava, destinos (só quando há
  escolha por grupo: dict grupo -> destino, que manda sobre o par legado) e anterior. Origens: flag, kit.json,
  tty, padrao, sinal, deteccao e pendente. O kit.json guarda os modelos no bloco "modelos".
"""

import json
import os
import shutil
import subprocess

from instalador import destinos as D
from instalador import modelos as modelos_mod
from instalador.terminal import Voltar

RUNTIMES = ("claude", "opencode")
PAPEIS = modelos_mod.PAPEIS
IGNORAR = ("maquina", "time", "nao")
# O que vai ao repositório: spec/ e docs/ ficam fora, ou entram os que a escolha manda.
VERSIONAR = ("nenhum", "spec", "docs", "ambos")
ETAPAS = ("ignorar", "maquina", "modelos", "trava")
# O padrão aplicado nunca vai ao kit.json: só resposta explícita ou ambiente detectado.
GRAVAVEIS = ("flag", "tty", "deteccao")
SINAIS_ANTERIOR = ("CLAUDE.md", "AGENTS.md", ".claude/", ".opencode/", "opencode.json", ".mcp.json")
HOOKS_PATH = "spec/_fontes/hooks"
OPC = "opcionais."
MODELO = "modelo."  # modelo.HARNESS.PAPEL: principal, leve ou pleno, por harness
# O padrão do Claude: o alias que serve a cada papel. A sessão não tem padrão: quem escolhe é o dev.
PADRAO_MODELO = {"claude": {"leve": "haiku", "pleno": "sonnet"}}
# O recomendado: o caminho do Enter na entrada do terminal e o da flag --recomendado. No Claude, os três
# papéis da escada, cada um num degrau; no OpenCode não há recomendado, porque a lista é a da máquina.
# No git, a escolha do dono: a configuração da IA só nesta máquina, a spec/ no git e a trava ligada.
RECOMENDADO_MODELO = {"claude": {"principal": "opus", "pleno": "sonnet", "leve": "haiku"}}
# O recomendado do git segue o par legado até a F3 (T-2110): o atalho por grupo só grava quando a pessoa o
# escolhe (--ambiente ou a tela), e o --recomendado e o gabarito de igualdade ficam como estavam.
RECOMENDADO_GIT = {"ignorar": "maquina", "versionar": "spec", "trava": True}
DICA_MODELO = {"claude": "haiku/sonnet/opus/fable",
               "opencode": "um id de `opencode models`"}
# O fable é opção do seletor, nunca o padrão nem o recomendado: quem o escolhe sem ter o plano que o oferece cai
# para o opus em tempo de uso (pecas/claude/hooks/aviso-fable.py).
AJUDA_FABLE = "O fable depende do seu plano: sem ele, o kit usa o opus no lugar, na hora de rodar."
TEXTOS = {
    "runtimes": {"titulo": "Quais assistentes de IA você usa neste projeto?",
                 "ajuda": ["Pode ser um ou os dois."]},
    "versionar": {"titulo": "Guardar a spec/ e a docs/ no git do projeto?",
                  "ajuda": ["A spec/ tem as especificações; a docs/, os planos e documentos.",
                            "No git, o time todo recebe; fora dele, ficam só na sua máquina."],
                  "rotulos": {"nenhum": "nenhuma das duas", "spec": "só a spec/", "docs": "só a docs/",
                              "ambos": "as duas"},
                  "dicas": {"nenhum": "ficam só na sua máquina", "spec": "a docs/ fica só na sua máquina",
                            "docs": "a spec/ fica só na sua máquina", "ambos": "o time todo recebe"}},
    "ignorar": {"titulo": "Deixar a configuração da IA fora do git?",
                "ajuda": ["São as pastas e os arquivos que o kit põe no projeto, como .claude/ e CLAUDE.md."],
                "rotulos": {"maquina": "só na minha máquina", "time": "para todo o time", "nao": "não"},
                "dicas": {"maquina": "ninguém mais é afetado", "time": "muda o .gitignore; você faz o commit",
                          "nao": "eles podem ir ao repositório"}},
    "trava": {"titulo": "Ligar as travas de commit neste clone?",
              "ajuda": ["Antes de cada commit, barram o material de IA (.claude/, CLAUDE.md e o que você "
                        "listar no kit.json) e o commit de código que a spec/ descreve sem a spec/ junto. "
                        "Com commitlint no projeto, conferem também a mensagem."]},
    "modelo.claude.principal": {"titulo": "Qual modelo você usa no Claude Code?",
                                "ajuda": ["É o das suas conversas, que você escolhe no /model. O kit só anota."]},
    "modelo.claude.leve": {"titulo": "Modelo para tarefas simples no Claude Code?",
                           "ajuda": ["Editar, ler e navegar: um modelo mais barato basta."]},
    "modelo.claude.pleno": {"titulo": "Modelo para tarefas difíceis no Claude Code?",
                            "ajuda": ["Quando ainda há o que decidir no código: um modelo mais forte."]},
    "modelo.opencode.principal": {"titulo": "Qual modelo você usa no OpenCode?",
                                  "ajuda": ["Só aparecem os modelos que o OpenCode desta máquina tem."]},
    "modelo.opencode.leve": {"titulo": "Modelo para tarefas simples no OpenCode?",
                             "ajuda": ["Editar, ler e navegar: um modelo mais barato basta.",
                                       "Só aparecem os modelos que o OpenCode desta máquina tem."]},
    "modelo.opencode.pleno": {"titulo": "Modelo para tarefas difíceis no OpenCode?",
                              "ajuda": ["Quando ainda há o que decidir no código: um modelo mais forte.",
                                        "Só aparecem os modelos que o OpenCode desta máquina tem."]},
    "modulos": {"titulo": "Quais extras ligar?",
                "ajuda": ["Dá para ligar ou desligar depois."]},
}


def kit_json_path(proj):
    return os.path.join(proj, "spec", "_fontes", "kit.json")


def ler_kit_json(proj):
    """O kit.json do projeto. Ilegível, ou que não é objeto, vale {}."""
    try:
        with open(kit_json_path(proj), encoding="utf-8") as f:
            dados = json.load(f)
    except (OSError, ValueError):
        return {}
    return dados if isinstance(dados, dict) else {}


def git(proj, *args):
    """Roda git no projeto. Sem git instalado, devolve (1, "")."""
    try:
        r = subprocess.run(["git", "-C", proj, *args], capture_output=True, text=True)
    except OSError:
        return 1, ""
    return r.returncode, r.stdout.strip()


def raiz_git(proj):
    """A raiz do repositório do projeto (caminho real), ou None. O git decide; não se supõe a pasta."""
    code, topo = git(proj, "rev-parse", "--show-toplevel")
    return os.path.realpath(topo) if code == 0 and topo else None


def git_do_projeto(proj):
    """(raiz, comum) do repositório do projeto, pelo próprio git: a raiz pelo --show-toplevel e a
    pasta comum, onde moram os hooks, pelo --git-common-dir. Num worktree o .git é arquivo, e só o git
    sabe onde está a pasta. Fora de um repositório, (None, None). É a regra única do instalar, do
    remover e do atualizar para o mesmo fato."""
    raiz = raiz_git(proj)
    if raiz is None:
        return None, None
    code, comum = git(proj, "rev-parse", "--git-common-dir")
    return raiz, (os.path.realpath(os.path.join(proj, comum)) if code == 0 and comum else None)


def na_raiz_git(proj):
    """Só a raiz de um repositório recebe as perguntas de git: o .git é dela."""
    raiz, _ = git_do_projeto(proj)
    return raiz is not None and raiz == os.path.realpath(proj)


def hooks_proprios(proj):
    """Os hooks que o clone já usa, na pasta comum do git (fora os .sample)."""
    _, comum = git_do_projeto(proj)
    try:
        return sorted(h for h in os.listdir(os.path.join(comum, "hooks")) if not h.endswith(".sample"))
    except (OSError, TypeError):
        return []


def trava_livre(proj):
    """Sem hook próprio e sem core.hooksPath de outro valor, a trava pode ser oferecida: senão ela
    passaria por cima do que o clone já tem. Mesma regra que o git._trava aplica."""
    if hooks_proprios(proj):
        return False
    code, caminho = git(proj, "config", "--get", "core.hooksPath")
    return code != 0 or caminho == HOOKS_PATH


def sinal_release(proj):
    """Sinal do release: config do commitlint no projeto, ou tag v* no git do projeto."""
    try:
        nomes = os.listdir(proj)
    except OSError:
        nomes = []
    if any(n.startswith(("commitlint.config.", ".commitlintrc")) for n in nomes):
        return True
    try:
        with open(os.path.join(proj, "package.json"), encoding="utf-8") as f:
            pacote = json.load(f)
    except (OSError, ValueError):
        pacote = {}
    if isinstance(pacote, dict) and "commitlint" in pacote:
        return True
    code, tags = git(proj, "tag", "--list", "v*")
    return code == 0 and bool(tags)


def na_maquina():
    """Os agentes instalados nesta máquina, pelo PATH. PRUMO_CLAUDE e PRUMO_OPENCODE trocam o binário, e
    PRUMO_SEM_DETECCAO desliga a busca: o resultado não muda de máquina para máquina nos testes. Só o
    terminal usa isto; no modo linha, o padrão continua o das pastas do projeto."""
    if os.environ.get("PRUMO_SEM_DETECCAO"):
        return []
    return [runtime for runtime, var in (("claude", "PRUMO_CLAUDE"), ("opencode", "PRUMO_OPENCODE"))
            if shutil.which(os.environ.get(var) or runtime)]


ARTEFATOS_RUNTIME = ("safety-net.log", "safety-net.log.tmp", ".DS_Store")


def tem_claude(proj, manifesto):
    """O projeto usa o Claude Code: o CLAUDE.md da raiz (o kit só o escreve com o claude nos runtimes), ou
    qualquer arquivo sob .claude/ que não seja destino de item de sinal runtime nem artefato que a trava gera
    (safety-net.log, __pycache__, .pyc, .safety-net-*). O .claude/ só com as cópias de sinal runtime, que
    o projeto só com OpenCode também recebe (a trava, o settings.json), não é Claude. Uma regra para o
    instalar e para o atualizar.sinais."""
    if os.path.isfile(os.path.join(proj, "CLAUDE.md")):
        return True
    m = manifesto if isinstance(manifesto, dict) else {}
    runtime = {e["destino"] for chave in ("pecas", "instancias") for e in (m.get(chave) or [])
               if isinstance(e, dict) and e.get("sinal") == "runtime" and isinstance(e.get("destino"), str)}
    for raiz, dirs, arqs in os.walk(os.path.join(proj, ".claude")):
        dirs[:] = [d for d in dirs if d != "__pycache__" and not d.startswith(".safety-net-")]
        for a in arqs:
            rel = os.path.relpath(os.path.join(raiz, a), proj).replace(os.sep, "/")
            if rel not in runtime and a not in ARTEFATOS_RUNTIME and not a.endswith(".pyc") \
                    and not a.startswith(".safety-net-"):
                return True
    return False


def detectados(proj, manifesto=None):
    """Runtimes achados no projeto: o Claude por tem_claude, e não pela pasta .claude/, que o projeto só
    com OpenCode também tem; o OpenCode por .opencode/ ou opencode.json. O atualizar.sinais usa o mesmo
    tem_claude."""
    achados = []
    if tem_claude(proj, manifesto):
        achados.append("claude")
    if any(os.path.exists(os.path.join(proj, p)) for p in (".opencode", "opencode.json")):
        achados.append("opencode")
    return achados


def padrao_do_catalogo(cfg, sinal):
    """O valor e a origem que o padrão do catálogo dá a uma chave sem resposta."""
    p = cfg.get("padrao")
    if p is True or p is False:
        return p, "padrao"
    if p == "sinal":
        return (True, "sinal") if sinal else (None, "pendente")
    return None, "pendente"


def item(chave, tipo, padrao, consentimento=False, opcoes=None, passo=None,
         rotulos=None, dicas=None):
    """Um item do perguntar, na forma da docstring do módulo. Módulos aceitam rótulo e dica por chave."""
    if opcoes is None:
        opcoes = list(RUNTIMES) if tipo == "runtimes" else ([] if tipo == "modelo" else ["sim", "nao"])
    texto = TEXTOS[chave]
    item = {"chave": chave, "titulo": texto["titulo"], "ajuda": list(texto.get("ajuda", [])),
            "tipo": tipo, "opcoes": opcoes, "padrao": padrao, "consentimento": consentimento}
    if texto.get("rotulos") and not rotulos:  # o rótulo e a dica de cada opção, em palavras de quem usa
        rotulos = texto["rotulos"]
    if texto.get("dicas") and not dicas:
        dicas = texto["dicas"]
    if passo:
        item["passo"] = passo
    if rotulos:
        item["rotulos"] = dict(rotulos)
    if dicas:
        item["dicas"] = dict(dicas)
    return item


def item_modelo(runtime, papel, lista_opencode, padrao=None, consentimento=True, passo=None):
    """A pergunta de modelo: no terminal com setas é seletor, e no modo linha (pipe/CI) é a linha
    validada pelo runtime. No opencode, o item carrega a lista desta máquina, porque é ela que
    valida; sem lista, a pergunta não é feita. O Claude oferece os aliases e, quando a resposta
    gravada é um id claude-..., ele também entra na lista."""
    chave = MODELO + runtime + "." + papel
    if runtime == "opencode":
        opcoes = list(lista_opencode or [])
        validas = ("um id de opencode models — %d nesta máquina" % len(opcoes)
                   if opcoes else "nenhum modelo: o OpenCode não está configurado")
    else:
        opcoes = list(modelos_mod.ALIAS_CLAUDE)
        if isinstance(padrao, str) and padrao and padrao not in opcoes and modelos_mod.aceita(runtime, padrao, papel=papel):
            opcoes.insert(0, padrao)
        validas = "haiku, sonnet, opus, fable, um id claude-... ou o nome no seu provedor"
    it = item(chave, "modelo", padrao, consentimento, opcoes=opcoes, passo=passo)
    it["runtime"] = runtime
    if runtime == "opencode":
        it["lista"] = list(opcoes)
    it["validas"] = validas
    it["dica"] = DICA_MODELO[runtime]
    it["papel"] = papel
    if runtime == "claude":
        it["ajuda"] = it["ajuda"] + [AJUDA_FABLE]
        it["dicas"] = {"haiku": "leve", "sonnet": "equilibrado", "opus": "forte", "fable": "depende do plano; sem ele, o kit usa o opus"}
    return it


def destinos_validos(gravado):
    """O git.destinos do kit.json como dicionário grupo -> destino, ou None quando não é uma escolha que
    o destinos.py aceite (tipo errado, grupo faltando, destino desconhecido ou a combinação recusada)."""
    if not isinstance(gravado, dict):
        return None
    try:
        D.linhas_exclude(gravado, D.GRUPOS_PADRAO)
    except D.ErroDestinos:
        return None
    return {g: gravado[g] for g in D.GRUPOS_PADRAO}


def destinos_das_flags(gravado, ambiente, trocas):
    """Os destinos que o --ambiente e o --destino pedem: o atalho (ou o git.destinos gravado, quando só veio
    --destino) com os grupos trocados. None quando nenhuma das duas veio. Levanta D.ErroDestinos para a
    combinação recusada e para o --destino sem ambiente por grupo gravado."""
    if ambiente is None and not trocas:
        return None
    if ambiente is not None:
        base = dict(D.ATALHOS[ambiente])
    else:
        base = destinos_validos(gravado)
        if base is None:
            raise D.ErroDestinos("--destino troca um grupo sobre o ambiente por grupo já gravado, e este "
                                 "projeto não tem um: passe também --ambiente junto, spec ou maquina")
    base.update(trocas or {})
    D.linhas_exclude(base, D.GRUPOS_PADRAO)  # a validação: levanta ErroDestinos
    return {g: base[g] for g in D.GRUPOS_PADRAO}


def resolver(proj, manifesto, args, perguntar=None):
    """Resolve cada chave pela ordem flag, kit.json, terminal e padrão. O kit vem na
    assinatura do plano; aqui ele não é lido."""
    catalogo = (manifesto or {}).get("opcionais") or {}
    etapas = args.get("etapas") or ETAPAS
    flags = dict(args.get("opcionais") or {})
    kj = ler_kit_json(proj)
    kj_opc = dict(kj["opcionais"]) if isinstance(kj.get("opcionais"), dict) else {}
    # Sem resposta para o rodape, ele segue a do custo: o rodape e quem mostra o custo da sessao.
    if "custo" in flags and "rodape" not in flags:
        flags["rodape"] = flags["custo"]
    kj_git = kj["git"] if isinstance(kj.get("git"), dict) else {}
    kj_modelos = kj["modelos"] if isinstance(kj.get("modelos"), dict) else {}
    # Reabrir as escolhas (--reconfigurar): o que já está gravado não fixa o valor. Vira o padrão da
    # pergunta, e quem não responde (Enter, ou deixar pendente) fica com o que estava.
    reconf = bool(args.get("reconfigurar"))
    anteriores = {}
    if isinstance(kj.get("runtimes"), list):
        anteriores["runtimes"] = kj["runtimes"]
    for chave in catalogo:
        if isinstance(kj_opc.get(chave), bool):
            anteriores[OPC + chave] = kj_opc[chave]
    if kj_git.get("ignorar") in IGNORAR:
        anteriores["ignorar"] = kj_git["ignorar"]
    if kj_git.get("versionar") in VERSIONAR:
        anteriores["versionar"] = kj_git["versionar"]
    if isinstance(kj_git.get("trava"), bool):
        anteriores["trava"] = kj_git["trava"]
    kj_destinos = destinos_validos(kj_git.get("destinos"))
    if kj_destinos:
        anteriores["destinos"] = kj_destinos
    for runtime, por_kj in kj_modelos.items():
        if isinstance(por_kj, dict):
            for papel, v in por_kj.items():
                if papel in PAPEIS and isinstance(v, str) and v:
                    anteriores[MODELO + runtime + "." + papel] = v
    # "voltar e corrigir" na confirmação: as respostas dadas no terminal voltam como padrão
    padroes = args.get("padroes") if isinstance(args.get("padroes"), dict) else {}
    anteriores.update(padroes)
    valor, origem = {}, {}

    def fixa(chave, v, o):
        valor[chave], origem[chave] = v, o

    def ouve(itens):
        if not perguntar or not itens:
            return
        resposta = perguntar(itens) or {}
        for it in itens:
            v = resposta.get(it["chave"])
            if v is None:
                continue
            if it["chave"] == "modulos":
                for chave in it["opcoes"]:
                    fixa(OPC + chave, chave in v, "tty")
            elif it["tipo"] == "modelo":
                # o terminal já validou; quem manda valor inválido (falsos de teste) deixa pendente
                if modelos_mod.aceita(it.get("runtime"), v, it.get("lista"), papel=it.get("papel")):
                    fixa(it["chave"], v, "tty")
            else:
                fixa(it["chave"], list(v) if it["tipo"] == "runtimes" else v, "tty")

    # flag e kit.json primeiro: o que já foi respondido não vai ao terminal
    if args.get("runtimes") is not None:
        fixa("runtimes", list(args["runtimes"]), "flag")
    elif not reconf and isinstance(kj.get("runtimes"), list):
        fixa("runtimes", kj["runtimes"], "kit.json")
    for chave in catalogo:
        if chave in flags:
            fixa(OPC + chave, bool(flags[chave]), "flag")
        elif not reconf and isinstance(kj_opc.get(chave), bool):
            fixa(OPC + chave, kj_opc[chave], "kit.json")
    if args.get("ignorar") is not None:
        fixa("ignorar", args["ignorar"], "flag")
    elif not reconf and kj_git.get("ignorar") in IGNORAR:
        fixa("ignorar", kj_git["ignorar"], "kit.json")
    if args.get("versionar") is not None:
        fixa("versionar", args["versionar"], "flag")
    elif not reconf and kj_git.get("versionar") in VERSIONAR:
        fixa("versionar", kj_git["versionar"], "kit.json")
    # O git.destinos manda sobre o par legado (AC-2104): vem da flag, ou do kit.json quando nenhuma flag
    # legada o desfaz. Com destinos resolvido, as perguntas de ignorar e versionar não saem.
    if args.get("destinos") is not None:
        fixa("destinos", dict(args["destinos"]), "flag")
    elif not reconf and kj_destinos and args.get("ignorar") is None and args.get("versionar") is None:
        fixa("destinos", kj_destinos, "kit.json")
    if args.get("trava") is not None:
        fixa("trava", bool(args["trava"]), "flag")
    elif not reconf and isinstance(kj_git.get("trava"), bool):
        fixa("trava", kj_git["trava"], "kit.json")
    args_modelos = args.get("modelos") if isinstance(args.get("modelos"), dict) else {}
    for runtime in RUNTIMES:
        por_flag = args_modelos.get(runtime) if isinstance(args_modelos.get(runtime), dict) else {}
        por_kj = kj_modelos.get(runtime) if isinstance(kj_modelos.get(runtime), dict) else {}
        for papel in PAPEIS:
            chave = MODELO + runtime + "." + papel
            if papel in por_flag:
                fixa(chave, por_flag[papel], "flag")
            elif not reconf and isinstance(por_kj.get(papel), str) and por_kj[papel]:
                fixa(chave, por_kj[papel], "kit.json")

    maquina = "maquina" in etapas
    sinal = sinal_release(proj)

    if args.get("recomendado"):
        # --recomendado: o caminho do Enter, sem perguntas. Vale como resposta (origem flag), porque é a
        # escolha explícita de quem chamou, e o resumo imprime os valores por extenso. Segue as mesmas
        # condições das perguntas: custo e rodapé só com o Claude, o git só na raiz, a trava só livre.
        if maquina and "runtimes" not in origem:
            achados = detectados(proj, manifesto) or na_maquina()
            if achados:
                fixa("runtimes", achados, "flag")
        rts_rec = valor.get("runtimes") or []
        if maquina:
            for chave in ("custo", "rodape", "release"):
                if chave not in catalogo or OPC + chave in origem:
                    continue
                if chave != "release" and "claude" not in rts_rec:
                    continue
                fixa(OPC + chave, padrao_do_catalogo(catalogo[chave], sinal)[0] is True, "flag")
        if "modelos" in etapas and "claude" in rts_rec:
            for papel, v in RECOMENDADO_MODELO["claude"].items():
                if MODELO + "claude." + papel not in origem:
                    fixa(MODELO + "claude." + papel, v, "flag")
        if "ignorar" in etapas and na_raiz_git(proj) and "destinos" not in origem:
            for chave in ("ignorar", "versionar"):
                if chave not in origem:
                    fixa(chave, RECOMENDADO_GIT[chave], "flag")
        if "trava" in etapas and "trava" not in origem and na_raiz_git(proj) and trava_livre(proj):
            fixa("trava", RECOMENDADO_GIT["trava"], "flag")

    if perguntar:
        # O runtimes é a primeira pergunta: custo, rodapé e modelos dependem dele. Ela sai sem total,
        # porque o total depende da resposta, e o `opencode models` (um subprocesso lento) só roda
        # depois dela, e só se o OpenCode foi escolhido.
        lista_oc = []

        def lista_opencode():
            """A lista do opencode, uma vez só: ler opencode models custa subprocesso."""
            if not lista_oc:
                lista_oc.append(modelos_mod.listar_opencode())
            return lista_oc[0]

        def modulos_de(rts):
            """Os módulos que faltam perguntar para esta lista de runtimes."""
            mods = []
            if maquina:
                if "claude" in rts:
                    mods += [k for k in ("custo", "rodape") if k in catalogo and OPC + k not in origem]
                if "release" in catalogo and OPC + "release" not in origem:
                    mods.append("release")
            return mods

        def demais_previstas(mods, rts):
            """O que falta perguntar além do runtimes, na ordem em que as perguntas saem. rts é a
            mesma lista que monta as perguntas de modelo: a contagem e a montagem não divergem."""
            previstas = []
            if mods:
                previstas.append("modulos")
            if "modelos" in etapas:
                for runtime in RUNTIMES:
                    if runtime not in rts:
                        continue
                    if runtime == "opencode" and not lista_opencode():
                        continue
                    previstas += [MODELO + runtime + "." + papel for papel in PAPEIS
                                  if MODELO + runtime + "." + papel not in origem]
            if "ignorar" in etapas and "versionar" not in origem and "destinos" not in origem \
                    and na_raiz_git(proj):
                previstas.append("versionar")
            if "ignorar" in etapas and "ignorar" not in origem and "destinos" not in origem \
                    and na_raiz_git(proj):
                previstas.append("ignorar")
            if "trava" in etapas and "trava" not in origem and na_raiz_git(proj) and trava_livre(proj):
                previstas.append("trava")
            return previstas

        padrao_runtimes = None
        while True:  # a volta da primeira pergunta deste lote refaz a de agentes
            # primeira chamada: runtimes, sem total; a resposta dá o total das outras perguntas
            perguntou_runtimes = maquina and "runtimes" not in origem
            if perguntou_runtimes:
                no_projeto = detectados(proj, manifesto)
                na_maq = na_maquina() if args.get("tela") else []  # o PATH só marca no terminal
                item_rt = item("runtimes", "runtimes", padrao_runtimes or anteriores.get("runtimes")
                               or no_projeto or na_maq or None, passo=(1, None))
                item_rt["dicas"] = {r: ("encontrado neste projeto" if r in no_projeto
                                        else "encontrado nesta máquina" if r in na_maq else "")
                                    for r in RUNTIMES}
                ouve([item_rt])

            rts_finais = valor.get("runtimes") or detectados(proj, manifesto)
            # Os modelos se perguntam para os runtimes respondidos. Com --reconfigurar e sem a etapa
            # maquina, a pergunta de runtimes não sai, e valem os gravados no kit.json.
            rts_modelos = valor.get("runtimes") or (anteriores.get("runtimes") if reconf else None) or []
            mods = modulos_de(rts_finais)
            previstas = demais_previstas(mods, rts_modelos)
            deslocamento = 1 if perguntou_runtimes else 0
            passos = {chave: (deslocamento + n, deslocamento + len(previstas))
                      for n, chave in enumerate(previstas, 1)}
            itens = []
            if mods:
                padrao_mods = [k for k in mods if (anteriores[OPC + k] if OPC + k in anteriores
                                                   else padrao_do_catalogo(catalogo[k], sinal)[0]) is True]
                rotulos = {"custo": "custo", "rodape": "rodapé", "release": "commits"}
                dicas = {k: catalogo[k].get("descricao", "") for k in mods}
                itens.append(item("modulos", "modulos", padrao_mods, opcoes=mods,
                                  passo=passos.get("modulos"), rotulos=rotulos, dicas=dicas))
            if "modelos" in etapas:
                if rts_modelos:  # sem runtimes, nenhum modelo se pergunta
                    for runtime in RUNTIMES:
                        if runtime not in rts_modelos:
                            continue
                        lista = lista_opencode() if runtime == "opencode" else None
                        if runtime == "opencode" and not lista:
                            continue
                        for papel in PAPEIS:
                            chave = MODELO + runtime + "." + papel
                            if chave in origem:
                                continue
                            padrao = anteriores.get(chave) if reconf or chave in padroes else \
                                PADRAO_MODELO.get(runtime, {}).get(papel)
                            itens.append(item_modelo(runtime, papel, lista, padrao,
                                                     passo=passos.get(chave)))
            if "ignorar" in etapas and "versionar" not in origem and "destinos" not in origem \
                    and na_raiz_git(proj):
                itens.append(item("versionar", "escolha", anteriores.get("versionar"), True, list(VERSIONAR),
                                  passo=passos["versionar"]))
            if "ignorar" in etapas and "ignorar" not in origem and "destinos" not in origem \
                    and na_raiz_git(proj):
                itens.append(item("ignorar", "escolha", anteriores.get("ignorar"), True, list(IGNORAR),
                                  passo=passos["ignorar"]))
            if "trava" in etapas and "trava" not in origem and na_raiz_git(proj) and trava_livre(proj):
                itens.append(item("trava", "simnao", anteriores.get("trava"), True, passo=passos["trava"]))
            if itens and perguntou_runtimes:
                itens[0]["voltar_antes"] = True  # ← na primeira deste lote volta à pergunta de agentes
            if reconf or padroes:  # reabrir ou corrigir: direto às escolhas, sem a pergunta de entrada
                for it in itens:
                    it["_sem_entrada"] = True
            try:
                ouve(itens)
            except Voltar:
                # desfaz a resposta de agentes e refaz o lote: a resposta dada volta como padrão
                padrao_runtimes = valor.pop("runtimes", None)
                origem.pop("runtimes", None)
                continue
            break

    if reconf:  # quem não respondeu, ou não foi perguntado, fica com o que estava gravado
        for chave, v in anteriores.items():
            if chave == "destinos" and ("ignorar" in origem or "versionar" in origem):
                continue  # a resposta legada desta rodada desfaz o gravado por grupo
            if chave not in origem:
                fixa(chave, v, "kit.json")
    for chave, cfg in catalogo.items():
        if OPC + chave not in origem:
            fixa(OPC + chave, *padrao_do_catalogo(cfg, sinal))
    rts = valor.get("runtimes") or []
    for runtime in RUNTIMES:
        for papel in PAPEIS:
            chave = MODELO + runtime + "." + papel
            if chave in origem:
                continue
            padrao = PADRAO_MODELO.get(runtime, {}).get(papel)
            if padrao and runtime in rts:
                fixa(chave, padrao, "padrao")
            else:
                fixa(chave, None, "pendente")
    for chave in ("runtimes", "ignorar", "versionar", "trava"):
        if chave not in origem:
            fixa(chave, None, "pendente")

    if args.get("anterior"):
        fixa("anterior", args["anterior"], "flag")
    elif "anterior" in kj:
        fixa("anterior", kj["anterior"], "kit.json")
    elif not os.path.exists(kit_json_path(proj)):
        achados = [p for p in SINAIS_ANTERIOR if os.path.exists(os.path.join(proj, p))]
        if achados:
            fixa("anterior", achados, "deteccao")
        else:
            fixa("anterior", None, "padrao")
    else:
        fixa("anterior", None, "padrao")

    ordem = (["runtimes"] + [OPC + c for c in catalogo]
             + [MODELO + r + "." + p for r in RUNTIMES for p in PAPEIS]
             + ["ignorar", "versionar", "trava"] + (["destinos"] if "destinos" in valor else [])
             + ["anterior"])
    return {"valor": {k: valor[k] for k in ordem}, "origem": {k: origem[k] for k in ordem}}


def git_dos_destinos(destinos, grupos=None):
    """O bloco git de uma escolha por grupo: destinos, fora, mensagem e, em _somar, o que o instalador soma
    ao liberar e ao versionar_apesar (D.liberar). O _somar é do acoes._kitjson, que o tira antes de gravar e
    registra em git.somado o que o kit pôs."""
    grupos = grupos or D.GRUPOS_PADRAO
    liberar, apesar = D.liberar(destinos, grupos)
    return {"destinos": {g: destinos[g] for g in D.GRUPOS_PADRAO}, "fora": D.fora(destinos, grupos),
            "mensagem": D.mensagem(destinos), "_somar": {"liberar": liberar, "versionar_apesar": apesar}}


def gravaveis(respostas, grupos=None):
    """O que o instalar grava no kit.json: só o que veio de flag, terminal ou detecção. grupos é o
    manifesto["grupos"], para a escolha por grupo; sem ele, os grupos padrão."""
    valor, origem = respostas["valor"], respostas["origem"]

    def grava(chave):
        return origem.get(chave) in GRAVAVEIS

    saida = {}
    if grava("runtimes"):
        saida["runtimes"] = valor["runtimes"]
    opcionais = {k[len(OPC):]: valor[k] for k in valor if k.startswith(OPC) and grava(k)}
    if opcionais:
        saida["opcionais"] = opcionais
    modelos = {}
    for runtime in RUNTIMES:
        por = {papel: valor[MODELO + runtime + "." + papel]
               for papel in PAPEIS if grava(MODELO + runtime + "." + papel)}
        if por:
            modelos[runtime] = por
    if modelos:
        saida["modelos"] = modelos
    if grava("destinos") and valor.get("destinos"):  # a escolha por grupo manda: ignorar e versionar não vão
        grupo_git = git_dos_destinos(valor["destinos"], grupos)
        if grava("trava"):
            grupo_git["trava"] = valor["trava"]
    else:
        grupo_git = {k: valor[k] for k in ("ignorar", "versionar", "trava") if grava(k)}
    if grupo_git:
        saida["git"] = grupo_git
    if grava("anterior"):
        saida["anterior"] = valor["anterior"]
    return saida
