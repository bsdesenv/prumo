"""Os destinos dos grupos de material de IA e de trabalho: o contrato Destinos (AC-2100).

Cada grupo vai com o projeto (PROJETO, no git), fica só nesta máquina (MAQUINA, fora do git) ou vai ao
repositório à parte (APARTE, o sobreposto do ambiente). Daqui saem as linhas do info/exclude
(linhas_exclude), a lista fora que a trava barra (fora) e o liberar que tira da lista fixa do pre-commit
(liberar). Para o aparte, saem também as negações do sobreposto (negacoes_sobreposto), o conteúdo de
prumo/caminhos (caminhos_aparte) e a frase do git.resumo (resumo). A fonte dos caminhos é a chave grupos do maquina.json, e
GRUPOS_PADRAO é a mesma (o teste confere).

Nada aqui escreve no disco. Nenhuma linha vai ao .gitignore, e o docs/ fora de docs/plans/ não é tocado.
Spec só nesta máquina com os planos no projeto é recusada: o spec/ barrado barraria o spec/estado.md, e o
pre-commit não tem exceção. As funções que tiram caminhos (linhas_exclude, fora, liberar) levantam
ErroDestinos; mensagem e rotulo só descrevem.
"""

import re

PROJETO = "projeto"
MAQUINA = "maquina"
APARTE = "aparte"  # o grupo vai a um repositório à parte (o sobreposto do ambiente, F2 do 151226)

# Os artefatos de execução da trava: o espelho de respostas.ARTEFATOS_RUNTIME (o teste confere; o import
# do respostas aqui fecharia um ciclo com o acoes).
ARTEFATOS_EXECUCAO = ("safety-net.log", "safety-net.log.tmp", ".DS_Store")

# O que é desta máquina e fica fora do git em qualquer destino. settings.local.json é de cada dev
# (instalador/borda/settings.py:52). Por onde: o settings.local.json e o registro, pelo .claude/.gitignore
# que o kit copia (pecas/claude/gitignore), que, com o ambiente no git do projeto, vale também no clone de
# quem não instalou; o .DS_Store, pelas exclusões do comando de guardar (instalador/git.py) e do ambiente à
# parte (SEMPRE_NA_MAQUINA).
DA_MAQUINA = (".claude/settings.local.json", ".claude/hooks/safety-net.log") + tuple(
    "**/" + a for a in ARTEFATOS_EXECUCAO)

# O que o assistente cria sozinho para si. Só o ambiente à parte precisa da lista: no git do código o próprio
# assistente se exclui.
DO_ASSISTENTE = (
    "**/node_modules",  # as bibliotecas instaladas
    # OpenCode 1.19.5, Npm.install e Config.ensureGitignore. O package.json fica: é peça do kit (maquina.json)
    ".opencode/package-lock.json", ".opencode/bun.lock", ".opencode/.gitignore",
) + tuple("**/.claude/" + c for c in (  # o bloco claude-code-runtime que o Claude Code grava no info/exclude
    "scheduled_tasks.lock", "scheduled_tasks.json", "routines/.state/", "worktrees/", "checkpoints/", "mailbox/",
    "agent-registry.json", "agent-memory-local", "first-run", "assistant-daemon-state.json"))

# O que nunca vai ao repositório à parte: a negação o tira do sobreposto, e a negação com ! o tira do
# prumo/caminhos.
SEMPRE_NA_MAQUINA = DA_MAQUINA + DO_ASSISTENTE

# Os grupos, com os caminhos que cada um cobre. O estado da spec fica no grupo planos; o spec/ cobre
# o estado quando a spec é só desta máquina, e o dedupe de _sem_cobertos tira a linha repetida.
GRUPOS_PADRAO = {
    "spec": ["spec/"],
    "planos": ["docs/plans/", "spec/estado.md"],
    "agente": [".claude", ".opencode", ".mcp.json", "opencode.json"],
    "instrucoes": ["CLAUDE.md", "AGENTS.md"],
}

# Os atalhos da tela, na ordem em que aparecem. O aparte é o ambiente todo num repositório à parte (T-2311).
ATALHOS = {
    "junto": {"spec": PROJETO, "planos": PROJETO, "agente": PROJETO, "instrucoes": PROJETO},
    "spec": {"spec": PROJETO, "planos": MAQUINA, "agente": MAQUINA, "instrucoes": MAQUINA},
    "maquina": {"spec": MAQUINA, "planos": MAQUINA, "agente": MAQUINA, "instrucoes": MAQUINA},
    "aparte": {"spec": APARTE, "planos": APARTE, "agente": APARTE, "instrucoes": APARTE},
}

ROTULOS = {
    "junto": "Tudo junto com o projeto",
    "spec": "A spec junto, o resto só nesta máquina",
    "maquina": "Tudo só nesta máquina",
    "aparte": "Num repositório à parte",
}

ROTULOS_GRUPOS = {
    "spec": "a spec",
    "planos": "os planos e o estado",
    "agente": "a configuração do agente",
    "instrucoes": "as instruções",
}

# Onde cada destino cai na descrição. time e solto só aparecem na escolha legada, que não cabe nos dois.
LUGARES = {
    PROJETO: "no projeto",
    MAQUINA: "só nesta máquina",
    APARTE: "num repositório à parte",
    "time": "no .gitignore do time",
    "solto": "sem o instalar",
}

# A grafia que o pre-commit compara: o liberar casa a igualdade exata com a lista fixa dele, em que
# .claude e .opencode são pastas com /. Os outros caminhos já saem como lá estão.
PASTAS_SEM_BARRA = (".claude", ".opencode")

# O ignore legado: ignorar maquina manda o grupo para fora do git, nao deixa nada e time vai ao .gitignore.
ESCOLHA_LEGADA = {"maquina": MAQUINA, "time": "time", "nao": "solto"}


class ErroDestinos(ValueError):
    """Destino recusado. Nenhuma linha sai dele."""


RECUSADA = ("spec só nesta máquina com os planos no projeto não existe: o spec/ barrado "
            "barraria o spec/estado.md, e o pre-commit não tem exceção. Ponha a spec no projeto, "
            "ou os planos só nesta máquina.")

RECUSADA_APARTE = ("spec à parte exige os planos à parte: o spec/ fora do repositório à parte não tem como "
                   "levar o spec/estado.md. Ponha os planos no mesmo repositório à parte, ou a spec no projeto.")

# Os destinos que tiram o caminho do git do projeto: só nesta máquina, ou no repositório à parte.
FORA_DO_PROJETO = (MAQUINA, APARTE)


def _validar(destinos):
    """Levanta ErroDestinos para grupo faltando, destino fora de projeto, maquina ou aparte, ou a combinação
    recusada."""
    faltam = [g for g in GRUPOS_PADRAO if g not in destinos]
    ruins = [g for g, d in destinos.items() if g not in GRUPOS_PADRAO or d not in (PROJETO, MAQUINA, APARTE)]
    if faltam or ruins:
        raise ErroDestinos(f"destinos inválidos (faltam {faltam}; ruins {ruins})")
    if destinos["spec"] == MAQUINA and destinos["planos"] == PROJETO:
        raise ErroDestinos(RECUSADA)
    if destinos["spec"] == APARTE and destinos["planos"] != APARTE:
        raise ErroDestinos(RECUSADA_APARTE)


def _caminhos(destinos, grupos, quais):
    """Os caminhos dos grupos com um dos destinos pedidos (tupla), na ordem do manifesto."""
    return [c for g in grupos for c in grupos[g] if destinos.get(g) in quais]


def _sem_cobertos(caminhos):
    """Tira a repetição e o caminho que outro da lista já cobre: spec/ cobre spec/estado.md."""
    saida = []
    for c in caminhos:
        if c in saida:
            continue
        if any(o != c and o.endswith("/") and c.startswith(o) for o in caminhos):
            continue
        saida.append(c)
    return saida


def _na_grafia_do_hook(caminho):
    """A grafia da lista fixa do pre-commit: pasta com /, que o liberar casa por igualdade."""
    return caminho + "/" if caminho in PASTAS_SEM_BARRA else caminho


def linhas_exclude(destinos, grupos):
    """As linhas do info/exclude: os caminhos dos grupos que ficam só nesta máquina, como o manifesto os escreve."""
    _validar(destinos)
    return _sem_cobertos(_caminhos(destinos, grupos, FORA_DO_PROJETO))


def fora(destinos, grupos):
    """O que a trava barra: os caminhos dos grupos só nesta máquina ou à parte, na grafia do pre-commit."""
    _validar(destinos)
    return _sem_cobertos([_na_grafia_do_hook(c) for c in _caminhos(destinos, grupos, FORA_DO_PROJETO)])


def liberar(destinos, grupos):
    """Devolve (liberar, versionar_apesar). O liberar tira da lista fixa do pre-commit, por igualdade exata,
    os caminhos dos grupos com projeto. docs/ nunca vai ao liberar: o que é de docs/ (docs/plans/) vai ao
    versionar_apesar, que aceita pasta."""
    _validar(destinos)
    projeto = _sem_cobertos([_na_grafia_do_hook(c) for c in _caminhos(destinos, grupos, (PROJETO,))])
    apesar = [c for c in projeto if c.startswith("docs/")]
    return [c for c in projeto if not c.startswith("docs/")], apesar


def todas_as_linhas(grupos):
    """Todos os caminhos dos grupos, como o info/exclude os guarda: o remover tira essas linhas."""
    saida = []
    for g in grupos:
        for c in grupos[g]:
            if c not in saida:
                saida.append(c)
    return saida


def mensagem(destinos):
    """A mensagem do commit: neutra quando os planos e o estado não vão com o projeto; senão, kit."""
    return "kit" if destinos.get("planos") == PROJETO else "neutra"


def _pastas_pai(caminho):
    """As pastas acima do caminho, com a barra final: docs/plans/ tem docs/."""
    partes = caminho.rstrip("/").split("/")
    return ["/".join(partes[:i]) + "/" for i in range(1, len(partes))]


def _unico(linhas):
    saida = []
    for linha in linhas:
        if linha not in saida:
            saida.append(linha)
    return saida


def negacoes_sobreposto(destinos, grupos):
    """As linhas do info/exclude do sobreposto, nesta ordem: /* (tudo fora), a negação de cada caminho aparte
    com as pastas-pai (!/docs/, /docs/*, !/docs/plans/) e, por último, o que é desta máquina. Grupo projeto
    nunca entra aqui."""
    _validar(destinos)
    linhas = ["/*"]
    for c in _sem_cobertos(_caminhos(destinos, grupos, (APARTE,))):
        for pai in _pastas_pai(c):
            linhas += [f"!/{pai}", f"/{pai}*"]
        linhas.append(f"!/{c}")
    return _unico(linhas + list(SEMPRE_NA_MAQUINA))


def caminhos_aparte(destinos, grupos):
    """O conteúdo de prumo/caminhos: os caminhos aparte, e depois as negadas do que é desta máquina (o enviar
    e os ganchos conferem as duas listas)."""
    _validar(destinos)
    return _unico(_sem_cobertos(_caminhos(destinos, grupos, (APARTE,))) + ["!" + s for s in SEMPRE_NA_MAQUINA])


def _host_valido(host):
    """O host do remoto é host/caminho. Usuário, senha, esquema, caminho local e espaço não passam."""
    if "@" in host or "://" in host or host[:1] in ("/", "~", "$", ".") or any(ch.isspace() for ch in host):
        raise ErroDestinos("o host do remoto tem de ser host/caminho, sem usuário, senha nem caminho local")


def resumo(destinos, grupos, host):
    """A frase do git.resumo do kit.json: o rotulo da F1, e, com algum grupo aparte, o remoto junto do primeiro
    deles. O host só sai com a spec aparte; sem ela sai "com remoto (veja `prumo ambiente estado`)". Nunca leva
    caminho local nem credencial."""
    _validar(destinos)
    if host:
        _host_valido(host)
    if not any(destinos.get(g) == APARTE for g in grupos):
        return rotulo(destinos)
    if not host:
        remoto = "sem remoto"
    elif destinos.get("spec") == APARTE:
        remoto = f"enviado a {host}"
    else:
        remoto = "com remoto (veja `prumo ambiente estado`)"
    if _atalho(destinos) == "aparte":
        return f"{rotulo(destinos)}, {remoto}"
    return _descreve(destinos, remoto)


def resumo_confere(destinos, grupos, tem_servidor, frase):
    """A frase diz o que os destinos dizem e se há servidor. O nome do servidor não conta: cada máquina pode chamar o
    mesmo de um jeito, e o kit.json é de todos."""
    if not tem_servidor:
        return frase == resumo(destinos, grupos, None)
    modelo = resumo(destinos, grupos, "servidor.invalid")
    return re.fullmatch(".+".join(map(re.escape, modelo.split("servidor.invalid"))), str(frase)) is not None


def _descreve(destinos, remoto=None):
    # O remoto (quando há) vai junto do primeiro grupo aparte, para a frase não repetir o host.
    primeiro_aparte = next((g for g in GRUPOS_PADRAO if destinos.get(g) == APARTE), None)
    partes = []
    for g in GRUPOS_PADRAO:
        lugar = LUGARES.get(destinos.get(g), destinos.get(g))
        if remoto and g == primeiro_aparte:
            lugar += ", " + remoto
        partes.append(f"{ROTULOS_GRUPOS[g]} {lugar}")
    return "Personalizado: " + ", ".join(partes)


def _atalho(destinos):
    """O nome do atalho que casa com os destinos (igual ao atalho, grupo a grupo), ou None."""
    for nome, atalho in ATALHOS.items():
        if destinos == atalho:
            return nome
    return None


def rotulo(destinos):
    """O nome da tela: o do atalho que casa com os destinos, ou Personalizado com o que vai aonde."""
    nome = _atalho(destinos)
    return ROTULOS[nome] if nome else _descreve(destinos)


def do_legado(ignorar, versionar, trava, liberar_legado):
    """A escolha legada (ignorar, versionar, trava, liberar) como destinos, sem gravar nada. Devolve o
    rótulo do atalho equivalente, ou Personalizado com o que vai aonde. O trava não muda o destino (é a
    pergunta da trava, à parte); o liberar à mão força Personalizado, porque nenhum atalho o cobre."""
    base = ESCOLHA_LEGADA.get(ignorar, "solto")
    destinos = {
        "spec": PROJETO if versionar in ("spec", "ambos") else base,
        "planos": PROJETO if versionar in ("docs", "ambos") else base,
        "agente": base,
        "instrucoes": base,
    }
    if liberar_legado:
        return _descreve(destinos) + ", com liberar à mão: " + ", ".join(liberar_legado)
    return rotulo(destinos)
