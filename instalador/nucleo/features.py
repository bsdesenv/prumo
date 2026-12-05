"""Features: o `devs:` que o validador do kit pede no grafo pendente. Decide sobre texto: não lê o disco
nem fala com a tela.
"""


def inserir_devs(texto):
    """`devs: 1` logo depois do `limite:` do primeiro bloco plano (ou depois da abertura, sem limite)."""
    linhas = texto.split("\n")
    dentro, ponto = False, None
    for k, linha in enumerate(linhas):
        if linha.strip() == "```plano":
            dentro = True
            ponto = ponto if ponto is not None else k + 1
        elif dentro and linha.startswith("limite:"):
            ponto = k + 1
            break
    linhas.insert(ponto, "devs: 1")
    return "\n".join(linhas)
