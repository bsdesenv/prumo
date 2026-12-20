"""O que uma palavra do comando vira no disco, como o shell a abre.

- formas(palavra): as palavras que saem das chaves (`.e{n,}v` vale `.env` e `.ev`), até ALTERNATIVAS delas.
- caminhos(palavra, pasta): os caminhos de cada forma, com o `~`, a variável do ambiente e o curinga já abertos. O curinga
  segue o padrão do shell: o `*` não alcança o oculto.
"""
import glob
import os
import re

from usos import ALTERNATIVAS

CHAVE = re.compile(r"\{([^{}]*,[^{}]*)\}")      # a chave mais de dentro
CURINGA = re.compile(r"[*?\[]")
MAIOR_CAMINHO = 1024                            # o que passa disto não é caminho: é texto de programa numa palavra só


def formas(palavra):
    """As palavras que o shell faz das chaves, na ordem dele. Sem chave, só a própria."""
    prontas, fila = [], [str(palavra)]
    while fila and len(prontas) < ALTERNATIVAS:
        forma = fila.pop()
        chave = CHAVE.search(forma)
        if not chave:
            prontas.append(forma)
            continue
        itens = chave.group(1).split(",")[:ALTERNATIVAS]
        fila += [forma[:chave.start()] + item + forma[chave.end():] for item in reversed(itens)]
    return prontas


def caminhos(palavra, pasta):
    """Os caminhos da palavra a partir de `pasta`: os que o curinga acha ou, sem curinga, o escrito, que pode não existir."""
    achados = []
    for forma in formas(palavra):
        caminho = os.path.expandvars(os.path.expanduser(forma))
        if "\0" in caminho or len(caminho) > MAIOR_CAMINHO:
            continue
        if CURINGA.search(caminho):
            try:
                achados += glob.glob(os.path.join(glob.escape(pasta), caminho))
            except re.error:            # a faixa invertida (`[6-5]`): o Python 3.8 recusa, e do 3.9 em diante não casa nada
                continue
        else:
            achados.append(os.path.join(pasta, caminho))
    return achados
