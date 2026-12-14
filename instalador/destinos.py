"""Os destinos dos grupos de material de IA e de trabalho: o contrato Destinos (AC-2100).

Cada grupo vai com o projeto (PROJETO, no git) ou fica só nesta máquina (MAQUINA, fora do git). Daqui
saem as linhas do info/exclude (linhas_exclude), a lista fora que a trava barra (fora) e o liberar que
tira da lista fixa do pre-commit (liberar). A fonte dos caminhos é a chave grupos do maquina.json, e
GRUPOS_PADRAO é a mesma (o teste confere).

Nada aqui escreve no disco. Nenhuma linha vai ao .gitignore, e o docs/ fora de docs/plans/ não é tocado.
Spec só nesta máquina com os planos no projeto é recusada: o spec/ barrado barraria o spec/estado.md, e o
pre-commit não tem exceção. As funções que tiram caminhos (linhas_exclude, fora, liberar) levantam
ErroDestinos; mensagem e rotulo só descrevem.
"""

PROJETO = "projeto"
MAQUINA = "maquina"

# Os grupos, com os caminhos que cada um cobre. O estado da spec fica no grupo planos; o spec/ cobre
# o estado quando a spec é só desta máquina, e o dedupe de _sem_cobertos tira a linha repetida.
GRUPOS_PADRAO = {
    "spec": ["spec/"],
    "planos": ["docs/plans/", "spec/estado.md"],
    "agente": [".claude", ".opencode", ".mcp.json", "opencode.json"],
    "instrucoes": ["CLAUDE.md", "AGENTS.md"],
}

# Os atalhos da tela (aparte fica reservado e não entra aqui).
ATALHOS = {
    "junto": {"spec": PROJETO, "planos": PROJETO, "agente": PROJETO, "instrucoes": PROJETO},
    "spec": {"spec": PROJETO, "planos": MAQUINA, "agente": MAQUINA, "instrucoes": MAQUINA},
    "maquina": {"spec": MAQUINA, "planos": MAQUINA, "agente": MAQUINA, "instrucoes": MAQUINA},
}

ROTULOS = {
    "junto": "Tudo junto com o projeto",
    "spec": "A spec junto, o resto só nesta máquina",
    "maquina": "Tudo só nesta máquina",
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


def _validar(destinos):
    """Levanta ErroDestinos para grupo faltando, destino fora de projeto ou maquina, ou a combinação recusada."""
    faltam = [g for g in GRUPOS_PADRAO if g not in destinos]
    ruins = [g for g, d in destinos.items() if g not in GRUPOS_PADRAO or d not in (PROJETO, MAQUINA)]
    if faltam or ruins:
        raise ErroDestinos(f"destinos inválidos (faltam {faltam}; ruins {ruins})")
    if destinos["spec"] == MAQUINA and destinos["planos"] == PROJETO:
        raise ErroDestinos(RECUSADA)


def _caminhos(destinos, grupos, quais):
    """Os caminhos dos grupos com o destino pedido, na ordem do manifesto."""
    return [c for g in grupos for c in grupos[g] if destinos.get(g) == quais]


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
    return _sem_cobertos(_caminhos(destinos, grupos, MAQUINA))


def fora(destinos, grupos):
    """O que a trava barra: os caminhos dos grupos só nesta máquina, na grafia do pre-commit."""
    _validar(destinos)
    return _sem_cobertos([_na_grafia_do_hook(c) for c in _caminhos(destinos, grupos, MAQUINA)])


def liberar(destinos, grupos):
    """Devolve (liberar, versionar_apesar). O liberar tira da lista fixa do pre-commit, por igualdade exata,
    os caminhos dos grupos com projeto. docs/ nunca vai ao liberar: o que é de docs/ (docs/plans/) vai ao
    versionar_apesar, que aceita pasta."""
    _validar(destinos)
    projeto = _sem_cobertos([_na_grafia_do_hook(c) for c in _caminhos(destinos, grupos, PROJETO)])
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


def _descreve(destinos):
    partes = [f"{ROTULOS_GRUPOS[g]} {LUGARES.get(destinos.get(g), destinos.get(g))}" for g in GRUPOS_PADRAO]
    return "Personalizado: " + ", ".join(partes)


def rotulo(destinos):
    """O nome da tela: o do atalho que casa com os destinos, ou Personalizado com o que vai aonde."""
    for nome, atalho in ATALHOS.items():
        if destinos == atalho:
            return ROTULOS[nome]
    return _descreve(destinos)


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
