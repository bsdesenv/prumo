"""O git do código visto pelo ambiente, sempre só para ler: o que ele rastreia, as versões que guarda de cada caminho
e o blob que daria ao que está na pasta. E, do arquivo do ambiente que ainda está lá, a lista curta e o comando que os
tira.

A lista troca os arquivos pela pasta quando tudo o que o git do código tem nela é do ambiente. O comando só tira
do git: o arquivo fica no disco.
"""
import collections
import os
import shlex
import subprocess

from instalador.ambiente import sobreposto as S
from instalador.ambiente.contrato import VARIAVEIS_DO_PROJETO

# Quantos caminhos vão num comando do git. Em blocos, e não pelo --stdin, que os separa por linha.
POR_VEZ = 200


def _env():
    return {k: v for k, v in os.environ.items() if k not in VARIAVEIS_DO_PROJETO}


def especificacao(caminhos):
    """Os caminhos de prumo/caminhos como pathspec do git; a linha com "!" é a negada, e vale como no info/exclude:
    com barra no fim, o que está dentro da pasta; sem barra, o próprio nome e o que está dentro dele."""
    saida = []
    for c in caminhos:
        if not c.startswith("!"):
            saida.append(":(literal)" + c)
            continue
        nomes = [c[1:] + "**"] if c.endswith("/") else [c[1:], c[1:] + "/**"]
        saida += [":(exclude,glob)" + n for n in nomes]
    return saida


def no_git(projeto, pathspec=()):
    """Os arquivos que o git do código rastreia (commit ou índice), todos ou só os do pathspec."""
    r = subprocess.run(["git", "-C", projeto, "ls-files", "-z", "--", *pathspec], env=_env(), capture_output=True,
                       check=False)
    return [os.fsdecode(n) for n in r.stdout.split(b"\0") if n] if r.returncode == 0 else []


def _ler(projeto, *args, entrada=None, **mais):
    """A saída, em bytes. Falha levanta: calar deixaria entrar no ambiente a versão velha do código."""
    r = subprocess.run(["git", "-C", projeto, "-c", "core.fsmonitor=false", *args], env=dict(_env(), **mais),
                       input=entrada, capture_output=True, check=False)
    if r.returncode:
        raise S.ErroSobreposto(f"não deu para ler o git do código: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout


def _blocos(itens):
    for i in range(0, len(itens), POR_VEZ):
        yield itens[i:i + POR_VEZ]


def no_indice(projeto, pathspec):
    """{caminho: o blob do índice do código}. Numa junção dele por terminar, os blobs dela, juntos."""
    achados = {}
    for registro in filter(None, _ler(projeto, "ls-files", "-s", "-z", "--", *pathspec).split(b"\0")):
        meta, nome = registro.split(b"\t", 1)
        sha = meta.split()[1]
        achados[nome] = achados[nome] + b" " + sha if nome in achados else sha
    return achados


def rastreados(projeto, caminhos):
    """O no_indice dos caminhos dados, cada nome ao pé da letra."""
    achados = {}
    for bloco in _blocos(caminhos):
        achados.update(no_indice(projeto, [b":(literal)" + c for c in bloco]))
    return achados


def _sem_filtros(projeto):
    """As opções que desligam os filtros configurados: o ambiente não roda programa da pessoa."""
    r = subprocess.run(["git", "-C", projeto, "config", "-z", "--name-only", "--get-regexp", r"^filter\."], env=_env(),
                       capture_output=True, check=False)  # sai 1 quando não há nenhum
    filtros = {os.fsdecode(chave.rsplit(b".", 1)[0]) for chave in r.stdout.split(b"\0") if chave}
    return [parte for f in sorted(filtros) for o in ("clean=", "process=", "required=false") for parte in
            ("-c", f"{f}.{o}")]


def na_pasta(projeto, caminhos):
    """{caminho: o blob que o git do código daria ao que está na pasta}, com o fim de linha dele e sem os filtros. O
    link vale pelo texto, porque o hash-object o seguiria."""
    links = {c for c in caminhos if os.path.islink(os.path.join(projeto, os.fsdecode(c)))}
    blobs = {}
    desligar = _sem_filtros(projeto) if len(links) < len(caminhos) else []
    for bloco in _blocos([c for c in caminhos if c not in links]):
        blobs.update(zip(bloco, _ler(projeto, *desligar, "hash-object", "--", *bloco).split()))
    for caminho in links:
        texto = os.fsencode(os.readlink(os.path.join(projeto, os.fsdecode(caminho))))
        blobs[caminho] = _ler(projeto, "hash-object", "--stdin", entrada=texto).strip()
    return blobs


def conhecidos(projeto, blobs):
    """Dos blobs, os que o git do código tem. Num clone parcial, perguntar não busca nada no servidor."""
    if not blobs:
        return set()
    saida = _ler(projeto, "cat-file", "--batch-check", entrada=b"".join(b + b"\n" for b in blobs),
                 GIT_NO_LAZY_FETCH="1")
    return {blob for blob, linha in zip(blobs, saida.splitlines()) if not linha.endswith(b" missing")}


def historia(projeto, caminhos, *refs):
    """{caminho: os (modo, blob) que os commits alcançados por `refs` guardam dele, do mais antigo ao mais novo}."""
    linhas = collections.defaultdict(list)
    for bloco in _blocos(caminhos):
        partes = iter(_ler(projeto, "-c", "log.diffMerges=separate", "-c", "log.follow=false", "--literal-pathspecs",
                           "log", "--ignore-missing", *refs, "--full-history", "-m", "--raw", "-z", "--no-abbrev",
                           "--no-renames", "--no-show-signature", "--format=", "--", *bloco).split(b"\0"))
        for parte in partes:
            meta = parte.lstrip(b"\n")
            if meta.startswith(b":"):
                campos = meta[1:].split()
                linhas[next(partes)].append(((campos[0], campos[2]), (campos[1], campos[3])))  # o velho e o novo
    return {c: [v for par in reversed(pares) for v in par if v[1].strip(b"0")] for c, pares in linhas.items()}


def resumir(todos, achados):
    """Os achados, com "pasta/" no lugar dos arquivos quando todo o rastreado dela está entre eles."""
    fora = set(todos) - set(achados)
    misturadas = {"/".join(p.split("/")[:i]) for p in fora for i in range(1, p.count("/") + 1)}
    saida = set()
    for caminho in achados:
        partes = caminho.split("/")
        pastas = ("/".join(partes[:i]) for i in range(1, len(partes)))
        saida.add(next((p + "/" for p in pastas if p not in misturadas), caminho))
    return sorted(saida)


def comando(entradas):
    """O git rm --cached da lista, com o nome que tem espaço ou sinal entre aspas."""
    aspas = (lambda c: '"%s"' % c if " " in c else c) if os.name == "nt" else shlex.quote
    pasta = "-r " if any(e.endswith("/") for e in entradas) else ""
    return "git rm %s--cached %s" % (pasta, " ".join(aspas(e.rstrip("/")) for e in entradas))
