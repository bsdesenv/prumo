"""O git do código visto pelo ambiente, sempre só para ler: o que ele rastreia, as versões que guarda de cada caminho
e o blob que daria ao que está na pasta. E, do arquivo do ambiente que ainda está lá, a lista curta e o comando que os
tira.

A lista troca os arquivos pela pasta quando tudo o que o git do código tem nela é do ambiente. O comando só tira
do git: o arquivo fica no disco.
"""
import collections
import os
import re
import subprocess

from instalador.ambiente import sobreposto as S
from instalador.ambiente.contrato import VARIAVEIS_DO_PROJETO

# Quantos caminhos vão num comando do git. Em blocos, e não pelo --stdin, que os separa por linha.
POR_VEZ = 200
# O bloco que o ls-files --debug escreve depois de cada nome; dele sai a hora do arquivo, em segundos:nanossegundos.
BLOCO = re.compile(rb"  ctime: \d+:\d+\n  mtime: (\d+:\d+)\n  dev: \d+\tino: \d+\n  uid: \d+\tgid: \d+\n"
                   rb"  size: \d+\tflags: [0-9a-f]+\n")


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


def _horas(projeto, pathspec):
    """{caminho: a hora em que o git do código viu o arquivo na pasta, a do índice dele}. O nome vem antes de cada
    bloco, com qualquer byte. Com um bloco diferente do esperado, nenhuma: não se sabe onde começa o nome seguinte."""
    nome, *partes = _ler(projeto, "ls-files", "-z", "--debug", "--", *pathspec).split(b"\0")
    achados = {}
    for parte in partes:
        bloco = BLOCO.match(parte)
        if not bloco:
            return {}
        achados[nome] = bloco[1]
        nome = parte[bloco.end():]
    return achados


def vistas(projeto, codigo):
    """{caminho: (o blob do índice do código, a hora)} dos caminhos de `codigo`. Quando o git escreve a cópia de novo
    (troca de branch, reset, checkout do arquivo), a hora muda; quando a pessoa edita, não. Sem hora, sem vista, e a
    zerada, que o reset depois de um add e o autostash deixam, é sem hora."""
    horas = {}
    for bloco in _blocos(list(codigo)):
        horas.update(_horas(projeto, [b":(literal)" + c for c in bloco]))
    return {c: (codigo[c], hora) for c, hora in horas.items() if c in codigo and hora != b"0:0"}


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


def crus(projeto, caminhos):
    """{caminho: o blob dos bytes como estão}, dos arquivos comuns com fim de linha do Windows: só neles o que o git do
    código gravaria pode não ser o que ele já guarda."""
    com_crlf = []
    for caminho in caminhos:
        arquivo = os.path.join(projeto, os.fsdecode(caminho))
        if not os.path.islink(arquivo):
            with open(arquivo, "rb") as f:
                if b"\r\n" in f.read():
                    com_crlf.append(caminho)
    blobs = {}
    for bloco in _blocos(com_crlf):
        blobs.update(zip(bloco, _ler(projeto, "hash-object", "--no-filters", "--", *bloco).split()))
    return blobs


def como_gravaria(projeto, textos):
    """{caminho: o blob que o git do código daria a esse conteúdo ali}, com o fim de linha dele e sem os filtros."""
    desligar = _sem_filtros(projeto)
    return {c: _ler(projeto, *desligar, "hash-object", b"--path=" + c, "--stdin", entrada=dados).strip()
            for c, dados in textos.items()}


def conhecidos(projeto, blobs):
    """Dos blobs, os que o git do código tem. Num clone parcial, perguntar não busca nada no servidor."""
    if not blobs:
        return set()
    saida = _ler(projeto, "cat-file", "--batch-check", entrada=b"".join(b + b"\n" for b in blobs),
                 GIT_NO_LAZY_FETCH="1")
    return {blob for blob, linha in zip(blobs, saida.splitlines()) if not linha.endswith(b" missing")}


def _passos(projeto, caminho):
    """Os blobs do caminho na história do branch de agora, do mais antigo ao mais novo; o da saída é o zerado."""
    return [blob for _, blob in historia(projeto, [caminho], "HEAD").get(caminho, ())]


def voltou_a_guardar(projeto, caminho):
    """O código tinha deixado de guardar o caminho e voltou a guardar: ele está no índice, e a história do branch de
    agora tem uma saída dele."""
    return caminho in rastreados(projeto, [caminho]) and any(not b.strip(b"0") for b in _passos(projeto, caminho))


def deixou_de_guardar(projeto, caminho):
    """O passo mais novo do caminho na história do branch de agora é uma saída."""
    passos = _passos(projeto, caminho)
    return bool(passos) and not passos[-1].strip(b"0")


def historia(projeto, caminhos, *refs):
    """{caminho: os (modo, blob) que os commits alcançados por `refs` guardam dele, do mais antigo ao mais novo}. Onde
    ele saiu, o blob é o zerado."""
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
    return {c: [v for velho, novo in reversed(pares) for v in ((velho, novo) if velho[1].strip(b"0") else (novo,))]
            for c, pares in linhas.items()}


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
    """O git rm dos caminhos, "pasta/" para o que há nela: só do git, porque o arquivo fica no disco (--cached), e com
    o -f, sem o qual ele recusa o que tem no índice uma versão diferente do arquivo e do último commit."""
    args = S.argumentos([e.rstrip("/") for e in entradas])
    pasta = "-r " if args == S.FORMA or any(e.endswith("/") for e in entradas) else ""
    return "git rm %s-f --cached %s" % (pasta, args)
