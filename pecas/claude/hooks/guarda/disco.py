"""O que uma palavra do comando vira no disco, como o shell a abre.

- formas(palavra): as palavras que saem das chaves (`.e{n,}v` vale `.env` e `.ev`), até ALTERNATIVAS delas.
- caminhos(palavra, pasta): os caminhos de cada forma, com o `~`, a variável do ambiente e o curinga já abertos. O curinga
  segue o padrão do shell: o `*` não alcança o oculto.
- aberta(palavra): a palavra com o `~` e a variável do ambiente abertos.
- diretorios(palavra, bases): as pastas que a palavra abre a partir de cada base, as que existem.
- depois_do_cd(uso, pastas): as pastas em que o comando pode estar depois do uso, ou None quando a guarda não sabe (o `cd -`, o
  que só o shell abre, mais pastas que o LIMITE). A de antes nunca sai, porque o leitor não diz se o `cd` rodou.
"""
import glob
import os
import re

from usos import ALTERNATIVAS

CHAVE = re.compile(r"\{([^{}]*,[^{}]*)\}")      # a chave mais de dentro
SO_O_SHELL_ABRE = re.compile(r"[$`\\]|\[[\[^]")             # variável, crase, barra invertida, `[^a]` e `[[:alpha:]]`
MUDA_PASTA = re.compile(r"cd|pushd|popd")                   # builtins do shell que trocam a pasta
NAO_SEI = re.compile(r"^(?:-|[+-]\d+)$|" + SO_O_SHELL_ABRE.pattern)  # `cd -`, `pushd +1` (a pilha) e o que só o shell abre
LIMITE = 16                                                 # as pastas possíveis que a guarda acompanha: passou, é desconhecida
CURINGA = re.compile(r"[*?\[]")
MAIOR_CAMINHO = 1024                            # o que passa disto não é caminho: é texto de programa numa palavra só


def formas(palavra):
    """As palavras que o shell faz das chaves, na ordem dele. Sem chave, só a própria."""
    prontas, fila = [], [str(palavra)]
    while fila and len(prontas) < ALTERNATIVAS:
        forma = fila.pop()
        trecho = CHAVE.search(forma)
        if not trecho:
            prontas.append(forma)
            continue
        itens = trecho.group(1).split(",")[:ALTERNATIVAS]
        fila += [forma[:trecho.start()] + item + forma[trecho.end():] for item in reversed(itens)]
    return prontas


def aberta(palavra):
    return os.path.expandvars(os.path.expanduser(palavra))


def caminhos(palavra, pasta):
    """Os caminhos da palavra a partir de `pasta`: os que o curinga acha ou, sem curinga, o escrito, que pode não existir."""
    achados = []
    for forma in formas(palavra):
        caminho = aberta(forma)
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


def diretorios(palavra, bases):
    return [c for base in bases for c in caminhos(palavra, base) if os.path.isdir(c)]


def depois_do_cd(uso, pastas):
    """As pastas possíveis depois do uso: as de antes e a do `cd`, se for pasta em alguma delas (senão ele falha). None: não sabe."""
    if pastas is None or not MUDA_PASTA.fullmatch(uso.programa):
        return pastas
    argumentos = [str(p) for p in uso.palavras[uso.inicio + 1:]]
    escritos = [p for p in argumentos if p == "-" or not p.startswith("-")]      # `-P` e `--` são opção, o `-` é a pasta anterior
    if escritos:
        caminho = escritos[0]
    else:
        caminho = "~" if uso.programa == "cd" else "-"                            # `cd` sozinho vai ao HOME, `pushd` troca a pilha
    if NAO_SEI.search(aberta(caminho)):
        return None
    # O `cd -P` e o `set -P` seguem o link no `..` e o texto o tira: a guarda soma as duas leituras da pasta.
    novas = [n for c in diretorios(caminho, pastas) for n in (os.path.normpath(c), os.path.realpath(c))]
    pastas = list(dict.fromkeys(pastas + novas))
    return pastas if len(pastas) <= LIMITE else None
