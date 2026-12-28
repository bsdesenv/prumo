"""O que uma palavra do comando vira no disco, como o shell a abre.

- formas(palavra): as palavras que saem das chaves (`.e{n,}v` vale `.env` e `.ev`), até ALTERNATIVAS delas.
- caminhos(palavra, pasta): os caminhos de cada forma, com o `~`, a variável do ambiente e o curinga já abertos. O curinga
  segue o padrão do shell: o `*` não alcança o oculto.
- aberta(palavra): a palavra com o `~` e a variável do ambiente abertos.
- diretorios(palavra, bases): as pastas que a palavra abre a partir de cada base, as que existem.
- depois_do_cd(uso, pastas): as pastas em que o comando pode estar depois do uso, ou None quando a guarda não sabe (o `cd -`, o
  que só o shell abre, mais pastas que o LIMITE). A de antes nunca sai, porque o leitor não diz se o `cd` rodou.
- git(pasta, *args): o que o git responde na pasta.
- provavel(uso, onde, antes): a pasta em que o próximo comando roda se o `cd` deu certo. É a do dia a dia, para quem mira o
  arquivo certo; quem não pode errar para menos usa o depois_do_cd.
"""
import glob
import os
import re

ALTERNATIVAS = 256              # quantas formas uma palavra pode ter, pelas chaves ou pelas variáveis de vários valores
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


def git(pasta, *args):
    """A saída do git na pasta, ou None quando ele falha ou não se sabe a pasta. Sem o fsmonitor, que executa programa, sem o
    lock opcional do índice, e sem as GIT_* do ambiente: um GIT_DIR herdado trocaria o repositório."""
    if pasta is None:
        return None
    import subprocess                   # só quem pergunta ao git paga a importação
    ambiente = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        r = subprocess.run(["git", "-c", "core.fsmonitor=false", *args], cwd=pasta, stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=10,
                           env=dict(ambiente, GIT_OPTIONAL_LOCKS="0"))
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    return r.stdout.decode("utf-8", "surrogateescape").rstrip("\n") if r.returncode == 0 else None


def diretorios(palavra, bases):
    return [c for base in bases for c in caminhos(palavra, base) if os.path.isdir(c)]


def _destino(uso):
    """O caminho escrito do `cd` ou do `pushd`. Sem nenhum, o `cd` vai ao HOME, e o `pushd` e o `popd` voltam (`-`)."""
    argumentos = [str(p) for p in uso.palavras[uso.inicio + 1:]]
    escritos = [p for p in argumentos if p == "-" or not p.startswith("-")]      # `-P` e `--` são opção, o `-` é a pasta anterior
    if escritos:
        return escritos[0]
    return "~" if uso.programa == "cd" else "-"


def provavel(uso, onde, antes):
    """(a pasta depois do uso, a de antes dela). None na primeira quando só o shell sabe (`cd $X`)."""
    if not MUDA_PASTA.fullmatch(uso.programa):
        return onde, antes
    caminho = _destino(uso)
    if uso.programa == "popd" or caminho == "-":
        return antes, onde
    caminho = aberta(caminho)
    if SO_O_SHELL_ABRE.search(caminho) or not (onde or os.path.isabs(caminho)):
        return None, onde
    return os.path.normpath(os.path.join(onde or os.sep, caminho)), onde


def depois_do_cd(uso, pastas):
    """As pastas possíveis depois do uso: as de antes e a do `cd`, se for pasta em alguma delas (senão ele falha). None: não sabe."""
    if pastas is None or not MUDA_PASTA.fullmatch(uso.programa):
        return pastas
    caminho = _destino(uso)
    if NAO_SEI.search(aberta(caminho)):
        return None
    # O `cd -P` e o `set -P` seguem o link no `..` e o texto o tira: a guarda soma as duas leituras da pasta.
    novas = [n for c in diretorios(caminho, pastas) for n in (os.path.normpath(c), os.path.realpath(c))]
    pastas = list(dict.fromkeys(pastas + novas))
    return pastas if len(pastas) <= LIMITE else None
