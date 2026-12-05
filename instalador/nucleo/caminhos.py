"""Caminhos: como um caminho aparece na saída e no kit.json.

Só calcula sobre texto, sem ler o disco.
"""
import os


def nome(proj, caminho):
    """O caminho como a saida e o kit.json o mostram: relativo ao projeto, ou com ~ na memoria."""
    if caminho.startswith(proj + os.sep):
        return os.path.relpath(caminho, proj)
    return caminho.replace(os.path.expanduser("~"), "~", 1)


def citadas(proj, caminhos):
    """Os nomes (relativos ao projeto) que o --trocar cita, como o diagnostico os mostra."""
    saida = set()
    for dado in caminhos:
        caminho = os.path.expanduser(dado)
        saida.add(nome(proj, caminho if os.path.isabs(caminho) else os.path.normpath(os.path.join(proj, caminho))))
    return saida
