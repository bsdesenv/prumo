"""A tela Ambiente: como o ambiente de IA deste projeto está montado, e o que pede atenção.

Só nomes, contagens e o que cada peça faz: o Retrato não traz valor de configuração. As listas longas ficam
recolhidas, e a peça dos dois assistentes aparece numa linha só.
"""
from .. import contrato, frases
from . import cartoes, texto

LONGA = 8  # a lista maior que isto fica recolhida


def _assistente(x):
    return contrato.NOMES_ASSISTENTES.get(x["assistente"], x["assistente"])


def _ligado(valor):
    return "não se sabe" if valor is None else "ligado" if valor else "desligado"


def _lista(pag, titulo, cabecalho, linhas, resumo):
    """A seção de uma parte; sem linha nenhuma, não há seção."""
    if linhas:
        pag.poe("## " + titulo)
        pag.tabela(cabecalho, linhas, "%s: ver a lista" % resumo if len(linhas) > LONGA else "")
    return bool(linhas)


def _juntas(itens, chave):
    """{chave: os itens com ela}, na ordem em que aparecem."""
    juntas = {}
    for x in itens:
        juntas.setdefault(chave(x), []).append(x)
    return juntas


def _nomes(itens):
    return texto.m(frases.lista(list(dict.fromkeys(_assistente(x) for x in itens))))


def _ganchos(ganchos):
    linhas = []
    for (nome, tipo, faz, do_kit), iguais in _juntas(ganchos, lambda x: (x["nome"], x["tipo"], x["faz"],
                                                                         x["doKit"])).items():
        feminino = "a" if tipo == "trava" else "o"
        ligados = [x for x in iguais if x["ligado"]]
        desligados = [x for x in iguais if not x["ligado"]]
        estado = ["ligad%s no %s" % (feminino, frases.lista([_assistente(x) for x in ligados]))] if ligados else []
        if desligados:
            estado.append("**desligad%s no %s**" % (feminino, frases.lista([_assistente(x) for x in desligados])))
        linhas.append([texto.m(nome) + ("" if do_kit else " (deste projeto)"), tipo, texto.m(faz) or "—",
                       "; ".join(estado)])
    return linhas


def _modelos(modelos):
    quais = [a for a in contrato.ASSISTENTES if any(x["assistente"] == a for x in modelos)]
    linhas = []
    for papel, iguais in _juntas(modelos, lambda x: x["papel"]).items():
        por = {x["assistente"]: x["modelo"] for x in iguais}
        linhas.append([texto.m(papel)] + [texto.m(por.get(a)) or "—" for a in quais])
    return ["Papel"] + [contrato.NOMES_ASSISTENTES[a] for a in quais], linhas


def _consumo(pag, consumo):
    pag.poe("## Consumo")
    desenho = cartoes.consumo(consumo)
    if not desenho:
        pag.poe(texto.m(consumo["comoMedir"]) or "Ainda não há medida.")
        return
    pag.poe(texto.m(frases.gasto(consumo)), pag.imagens([desenho]))
    pag.tabela(["Dia"] + [nome for _, nome in frases.NIVEIS],
               [[frases.dia(d["dia"]) or texto.m(d["dia"])]
                + [frases.valor(d[chave]) for chave, _ in frases.NIVEIS] for d in consumo["dias"]],
               "Os mesmos números em tabela, em " + (consumo["unidade"] or "unidades"))
    medido = frases.quando(consumo["medidoEm"])
    pag.poe("%sPara medir de novo: `%s consumo`." % ("Medido em %s. " % medido if medido else "", frases.COMANDO))


def escrever(pag):
    a = pag.r["ambiente"]
    pag.poe("# Ambiente", texto.m(frases.ambiente(pag.r)), "Só mostra a configuração deste projeto.")
    if a["atencao"]:
        pag.poe("## Pede atenção", "\n".join(
            "- **%s:** %s%s" % (texto.m(x["onde"]), texto.m(x["texto"]),
                                " O que fazer: " + texto.m(x["fazer"]) if x["fazer"] else "") for x in a["atencao"]))
    pag.poe("## Onde mora")
    pag.tabela(["Parte", "Onde está"], [[rotulo, frases.ONDE[pag.r["projeto"]["lugar"][parte]]]
                                        for parte, rotulo in frases.PARTES.items()])
    cabecalho_dos_modelos, modelos = _modelos(a["modelos"])
    git = a["git"]
    partes = (
        ("assistentes", "Assistentes", ["Assistente", "Estado"],
         [[texto.m(x["nome"]), _ligado(x["ligado"])] for x in frases.assistentes(pag.r)]),
        ("modelos", "Modelos", cabecalho_dos_modelos, modelos),
        ("travas e avisos", "Travas e avisos", ["Nome", "Tipo", "O que faz", "Estado"], _ganchos(a["ganchos"])),
        ("permissões", "Permissões", ["Assistente", "Libera", "Pergunta", "Barra", "Arquivos protegidos"],
         [[_assistente(x), str(x["libera"]), str(x["pergunta"]), str(x["barra"]),
           " ".join(texto.codigo(p) for p in x["protegidos"]) or "—"] for x in a["permissoes"]]),
        ("servidores MCP", "Servidores MCP", ["Servidor", "Assistente", "Como se liga", "Estado"],
         [[texto.m(x["nome"]), _assistente(x), "%s %s" % (x["como"], texto.m(x["alvo"]) or "que não se sabe"),
           _ligado(x["ligado"])] for x in a["mcp"]]),
        ("agentes", "Agentes", ["Agente", "Assistente", "Modelo", "Para que serve"],
         [[texto.codigo(x["nome"]) + ("" if x["doKit"] else " (deste projeto)"), _assistente(x),
           texto.m(x["modelo"]) or "—", texto.m(x["para"]) or "sem descrição"] for x in a["agentes"]]),
        ("skills", "Skills", ["Skill", "Assistente", "Para que serve"],
         [[texto.codigo(nome), _nomes(iguais), texto.m(para) or "sem descrição"]
          for (nome, para), iguais in _juntas(a["skills"], lambda x: (x["nome"], x["para"])).items()]),
        ("extras", "Extras", ["Extra", "Estado"],
         [[texto.m(x["nome"]), _ligado(x["ligado"])] for x in a["extras"]]),
        ("ganchos do git", "Ganchos do git", ["Gancho", "O que faz"],
         [[texto.codigo(x["nome"]), texto.m(x["faz"]) or "—"] for x in git["ganchos"]]),
        ("instruções", "Instruções", ["Arquivo", "Linhas"],
         [[pag.arquivo(x["arquivo"]), str(x["linhas"])] for x in a["instrucoes"]]),
    )
    vazias = []
    for nome, titulo, cabecalho, linhas in partes:
        # sem assistente para listar, a primeira frase da tela já disse o que falta
        if not _lista(pag, titulo, cabecalho, linhas, titulo) and nome != "assistentes":
            vazias.append(nome)
        if nome == "ganchos do git":
            pag.poe(frases.ganchos_do_git(git))
    if vazias:
        pag.poe("Nada encontrado de: %s." % ", ".join(vazias))
    _consumo(pag, a["consumo"])
