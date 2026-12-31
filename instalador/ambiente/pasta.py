"""O que a pasta do projeto tem de diferente do que está salvo no ambiente, e o que se faz com isso: o que sumiu dela
volta, e o que a pessoa pede para apagar sai.

O arquivo salvo que não está na pasta não é um pedido para apagar: o git do código troca e apaga o que ignora sem
perguntar. Sai com um salvar comum só o que mudou de nome e o git do código nunca guardou, e a falta nunca resolve uma
junção.
Pelo mesmo motivo, o que o git do código pôs na pasta, ou o que foi editado em cima de uma cópia dele, não é salvo sem
a pessoa pedir. Os caminhos são em bytes, relativos à raiz do projeto. Também mora aqui o git do sobreposto que o
local.py usa.
"""

import collections
import contextlib
import os
import stat
import subprocess

from instalador import problemas as P
from instalador import ui
from instalador.ambiente import do_codigo as G
from instalador.ambiente import junta as J
from instalador.ambiente import sobreposto as S
from instalador.ambiente.contrato import VARIAVEIS_DO_PROJETO, ContratoAmbiente as C
from instalador.ambiente.sobreposto import legivel
from instalador.ambiente.telas import (COPIA, FALTA, MAX_LISTA, OUTRA, dizer_do_codigo, linha_do_kit, listar,
                                       para_a_pasta, pronto)

# No lugar de (o blob, a hora) na anotação: recusado, fica de fora mesmo depois de a cópia sair do git do código.
FORA = (b"-", b"-")
KIT = os.fsencode(S.ARQ_KIT.replace(os.sep, "/"))

# salvos: o índice inteiro da lista. novos, mudados e renomeados (o nome antigo) são o que o salvar grava; sumidos,
# o que volta, e iguais, {sumido: o novo de mesmo conteúdo} dos que o git do código também guarda; dentro, as pastas
# com um git próprio; preparados, o que está no índice e não num commit; do_codigo, o que difere do salvo e fica de
# fora: {caminho: (motivo, o git do código o rastreia, ou None quando o ambiente não o tem)}.
Pasta = collections.namedtuple("Pasta", "salvos novos mudados sumidos renomeados iguais dentro preparados do_codigo")


def ambiente_limpo():
    return {k: v for k, v in os.environ.items() if k not in VARIAVEIS_DO_PROJETO}


def git(gitdir, real, *args, entrada=None, indice=None):
    """O git do sobreposto, com a pasta do projeto como árvore e só os ganchos do ambiente; `indice` troca o arquivo
    do índice. Devolve o CompletedProcess, em bytes."""
    hooks = os.path.join(gitdir, "hooks")
    cmd = ["git", "--git-dir", gitdir, "--work-tree", real, "-c", f"core.hooksPath={hooks}",
           "-c", "core.fsmonitor=false", *args]
    env = ambiente_limpo()
    if indice:
        env["GIT_INDEX_FILE"] = indice
    return subprocess.run(cmd, env=env, cwd=real, input=entrada, capture_output=True, check=False)


def nomes(r):
    """Os caminhos de uma saída com -z, em bytes, sem o vazio do fim."""
    return [n for n in r.stdout.split(b"\0") if n]


def ou_erro(r, motivo):
    if r.returncode:
        raise S.ErroSobreposto(f"{motivo}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r


def _listar(gitdir, projeto, motivo, *args):
    return nomes(ou_erro(git(gitdir, projeto, *args), motivo))


def linhas_de(caminho):
    if not os.path.isfile(caminho):
        return []
    with open(caminho, encoding="utf-8", errors="replace") as f:
        return [linha.strip() for linha in f if linha.strip()]


def _esta(projeto, caminho, modo=None):
    """O arquivo, ou o link, está na pasta, sem passar por um link no caminho. Com o modo salvo de um arquivo comum,
    o link que sai do projeto no lugar dele não é o arquivo."""
    nome = os.fsdecode(caminho)
    destino = os.path.join(projeto, nome)
    if J._passa_por_link(projeto, nome):
        return False
    if not os.path.islink(destino):
        return os.path.isfile(destino)
    return modo not in J.REGULARES or S.destino_do_link(nome, os.readlink(destino)) is not None


def _salvos(gitdir, projeto, spec):
    """{caminho: (modo, blob)} do índice do ambiente."""
    salvos = {}
    for registro in _listar(gitdir, projeto, "não deu para ler o índice do ambiente", "ls-files", "-s", "-z", "--",
                            *spec):
        meta, nome = registro.split(b"\t", 1)
        modo, sha, _ = meta.split()
        salvos[nome] = (modo.decode("ascii"), sha)
    return salvos


def _renomeados(gitdir, projeto, faltam, novos, salvos):
    """(os que faltam e mudaram de nome, {o que falta: o novo de mesmo conteúdo} dos que o git do código também
    guarda). Cada novo vale por um só, e o vazio por nenhum. O que o código guarda, no índice ou num branch que for,
    não conta como troca de nome: o sumiço pode ser dele."""
    cheios = []
    for n in novos:
        destino = os.path.join(projeto, os.fsdecode(n))
        if faltam and not os.path.islink(destino) and os.path.isfile(destino) and os.path.getsize(destino):
            cheios.append(n)
    livres = collections.defaultdict(list)
    for i in range(0, len(cheios), G.POR_VEZ):
        bloco = cheios[i:i + G.POR_VEZ]
        r = git(gitdir, projeto, "hash-object", "--no-filters", "--", *bloco)
        for novo, sha in zip(bloco, ou_erro(r, "não deu para ler os arquivos novos").stdout.split()):
            livres[sha].append(novo)
    candidatos = [c for c in faltam if salvos[c][0] in J.REGULARES and salvos[c][1] in livres]
    if not candidatos:
        return [], {}
    guarda = {*G.rastreados(projeto, candidatos), *G.historia(projeto, candidatos, "--all", "--reflog", "HEAD")}
    nomes_novos = {os.path.basename(n) for n in cheios}
    pares = {}
    # quem pode ter mudado de nome escolhe primeiro, e entre eles o do mesmo nome
    for caminho in sorted(candidatos, key=lambda c: (c in guarda, os.path.basename(c) not in nomes_novos)):
        if livres[salvos[caminho][1]]:
            pares[caminho] = livres[salvos[caminho][1]].pop()
    return [c for c in pares if c not in guarda], {c: n for c, n in pares.items() if c in guarda}


def _registros(gitdir, arquivo):
    """Os registros de um arquivo do git-dir, cada um terminado em NUL; sem o arquivo, ou sem poder lê-lo, nenhum."""
    try:
        with open(os.path.join(gitdir, arquivo), "rb") as f:
            return [r for r in f.read().split(b"\0") if r]
    except OSError:
        return []


def _anotado(gitdir):
    """{caminho: (o blob, a hora) da cópia do git do código de quando a pasta estava igual ao salvo, ou FORA}. Do que
    o gancho anotou como fora da pasta, a marca já não vale: o conteúdo recusado saiu dela."""
    linhas = (r.split(b"\t", 2) for r in _registros(gitdir, C.ARQ_NO_CODIGO))
    saiu = set(_registros(gitdir, C.ARQ_SAIU))
    inteiras = (linha for linha in linhas if len(linha) == 3)  # a torta conta como sem anotação
    return {nome: (sha, hora) for sha, hora, nome in inteiras if (sha, hora) != FORA or nome not in saiu}


def _gravar_anotado(gitdir, anotado):
    S._escrever(os.path.join(gitdir, C.ARQ_NO_CODIGO),
                b"".join(b"%s\t%s\t%s\0" % (sha, hora, caminho) for caminho, (sha, hora) in anotado.items()))
    with contextlib.suppress(OSError):
        os.remove(os.path.join(gitdir, C.ARQ_SAIU))


def recusar(gitdir, caminho):
    """Marca o caminho como recusado."""
    _gravar_anotado(gitdir, {**_anotado(gitdir), caminho: FORA})


def _recusados(gitdir, projeto, salvos, caminhos):
    """Dos caminhos em que a pasta difere do salvo, os que o salvar deixa de fora por virem do git do código; o marcado
    de uma junção passa pelas perguntas dele."""
    juncao = J.ler(gitdir)
    marcados = {os.fsencode(c) for c in juncao["marcados"]} if juncao and juncao["aplicada"] else set()
    fora = set(do_codigo(gitdir, projeto, salvos, [c for c in caminhos if c not in marcados]))
    dos_marcados = [os.fsdecode(c) for c in caminhos if c in marcados]
    if dos_marcados:
        fora.update(marcados_do_codigo(gitdir, projeto, juncao, dos_marcados))
    return fora


def anotar(gitdir, projeto):
    """Refaz a anotação. Onde a pasta está igual ao salvo, a cópia que o git do código tem agora. Onde difere, o que o
    salvar recusa leva a marca, que continua depois de a cópia sair do git do código e cai quando a pasta volta a ser
    o salvo ou o arquivo sai dela; no que ele não recusa, fica a linha que havia."""
    linhas = linhas_de(os.path.join(gitdir, C.ARQ_CAMINHOS))
    if all(n.startswith("!") for n in linhas):
        return
    spec = G.especificacao(linhas)
    codigo = G.no_indice(projeto, spec)
    antes = _anotado(gitdir)
    agora = {}
    motivo = "não deu para ler o índice do ambiente"
    mexidos = set(_listar(gitdir, projeto, motivo, "ls-files", "-z", "-m", "--", *spec))
    if codigo or mexidos:
        salvos = _salvos(gitdir, projeto, spec)
        vistas = G.vistas(projeto, codigo)
        for caminho in codigo:
            vista = vistas.get(caminho) if caminho in salvos and caminho not in mexidos else antes.get(caminho)
            if vista:
                agora[caminho] = vista
        presentes = [c for c in mexidos if c in salvos and _esta(projeto, c, salvos[c][0])]
        recusados = _recusados(gitdir, projeto, salvos, presentes)
        recusados.update(c for c in presentes if antes.get(c) == FORA and c not in codigo)
        agora.update(dict.fromkeys(recusados, FORA))
    if agora != antes or os.path.exists(os.path.join(gitdir, C.ARQ_SAIU)):
        _gravar_anotado(gitdir, agora)


@contextlib.contextmanager
def anotando(gitdir, projeto):
    """Anota na saída, qualquer que seja ela."""
    try:
        yield
    finally:
        anotar(gitdir, projeto)


def _modo(projeto, caminho):
    """O modo que o git daria ao que está na pasta."""
    modo = os.lstat(os.path.join(projeto, os.fsdecode(caminho))).st_mode
    if stat.S_ISLNK(modo):
        return b"120000"
    return b"100755" if modo & stat.S_IXUSR else b"100644"


def _na_pasta(projeto, caminhos):
    """({caminho: o blob que o git do código daria ao que está na pasta}, os blobs desses que ele tem). Se ele não tem
    o que gravaria e tem os bytes como estão, o arquivo que ele guarda com fim de linha do Windows, valem os bytes."""
    blobs = G.na_pasta(projeto, caminhos)
    conhece = G.conhecidos(projeto, list(blobs.values()))
    crus = G.crus(projeto, [c for c, b in blobs.items() if b not in conhece])
    tem = G.conhecidos(projeto, list(crus.values()))
    blobs.update({c: b for c, b in crus.items() if b in tem})
    return blobs, conhece | tem


def _no_codigo(gitdir, projeto, salvos, caminhos):
    """{caminho: o blob que o git do código daria ao salvo}, pela mesma regra do _na_pasta. Só o que tem fim de linha
    do Windows pode mudar de blob, e só esse custa um comando."""
    blobs = {c: salvos[c][1] for c in caminhos}
    comuns = [c for c in caminhos if salvos[c][0] in J.REGULARES]
    if not comuns:
        return blobs
    r = git(gitdir, projeto, "cat-file", "--batch", entrada=b"".join(salvos[c][1] + b"\n" for c in comuns))
    saida = ou_erro(r, "não deu para ler o ambiente").stdout
    textos, inicio = {}, 0
    for caminho in comuns:
        fim = saida.index(b"\n", inicio)  # o cabeçalho: blob, tipo e tamanho
        inicio, fim = fim + 1, fim + 1 + int(saida[inicio:fim].split()[2])
        if b"\r\n" in saida[inicio:fim]:
            textos[caminho] = saida[inicio:fim]
        inicio = fim + 1
    if textos:
        gravaria = G.como_gravaria(projeto, textos)
        tem = G.conhecidos(projeto, [*gravaria.values(), *(salvos[c][1] for c in textos)])
        blobs.update({c: b for c, b in gravaria.items() if b in tem or salvos[c][1] not in tem})
    return blobs


def _em_outra_copia(gitdir, projeto, codigo, salvos, no_codigo, caminhos):
    """Dos caminhos, que o git do código rastreia aqui e o ambiente tem, os mexidos em cima de outra cópia: a dele não
    tem o conteúdo salvo (tendo, editar um é editar o outro) e não é a anotada, com o mesmo blob e a mesma hora."""
    outras = {c: codigo[c] for c in caminhos if codigo[c] not in (salvos[c][1], no_codigo[c])}
    if not outras:
        return set()
    vistas, anotado = G.vistas(projeto, outras), _anotado(gitdir)
    return {c for c in outras if c not in vistas or anotado.get(c) != vistas[c]}


def do_codigo(gitdir, projeto, salvos, caminhos):
    """Dos caminhos em que a pasta difere do salvo, os que vieram do git do código: {caminho: (motivo, rastreado)}.
    É cópia o que é igual a uma versão que ele guarda desse caminho, em qualquer branch, a não ser que a história do
    branch de agora passe pela versão salva antes de chegar à da pasta. Não sendo cópia, a edição de um arquivo que ele
    rastreia só entra se não foi feita em cima de outra cópia, e a do que ele já não rastreia, se não leva a marca de
    recusada. O salvo entra nas comparações como o código o gravaria.
    Onde só o modo mudou, a versão é o modo com o conteúdo: o conteúdo é o salvo, e o que pode ser velho é o modo.
    Antes do primeiro salvar do ambiente, tudo entra."""
    if not caminhos or git(gitdir, projeto, "rev-parse", "--verify", "-q", "HEAD").returncode:
        return {}
    codigo = G.rastreados(projeto, caminhos)
    presentes = [c for c in caminhos if _esta(projeto, c, salvos.get(c, (None,))[0])]
    fora = {c: (FALTA, True) for c in set(caminhos) - set(presentes) if c in codigo}
    blobs, conhece = _na_pasta(projeto, presentes)
    # o log só para o que pode ser cópia: no arquivo que o git do código nem conhece, não há o que procurar
    candidatos = [c for c, b in blobs.items() if c in codigo or b in conhece]
    no_codigo = _no_codigo(gitdir, projeto, salvos, [c for c in candidatos if c in salvos])
    so_modo = {c for c, b in no_codigo.items() if blobs[c] == b}

    def como(caminho, modo, blob):
        return (modo, blob) if caminho in so_modo else blob

    na_pasta = {c: como(c, _modo(projeto, c), b) for c, b in blobs.items()}
    guarda = G.historia(projeto, candidatos, "--all", "--reflog", "HEAD")
    copias = {c for c, v in na_pasta.items() if v == codigo.get(c) or v in [como(c, *par) for par in guarda.get(c, ())]}
    do_ramo = G.historia(projeto, [c for c in copias if c in salvos], "HEAD")
    for caminho in copias:
        ramo = [*(como(caminho, *par) for par in do_ramo.get(caminho, ())), codigo.get(caminho)]
        versao, salva = na_pasta[caminho], None
        if caminho in salvos:
            salva = como(caminho, salvos[caminho][0].encode("ascii"), no_codigo[caminho])
        if not (salva in ramo and versao in ramo and ramo.index(salva) < ramo.index(versao)):
            fora[caminho] = (COPIA, caminho in codigo if caminho in salvos else None)
    editados = [c for c in na_pasta if c not in copias and c in codigo and c not in so_modo]
    outras = _em_outra_copia(gitdir, projeto, codigo, salvos, no_codigo, [c for c in editados if c in salvos])
    for caminho in editados:
        if caminho not in salvos or caminho in outras:
            fora[caminho] = (OUTRA, True if caminho in salvos else None)
    anotado = _anotado(gitdir)
    fora.update({c: (OUTRA, False) for c in na_pasta
                 if c not in copias and c not in codigo and anotado.get(c) == FORA})
    return fora


def _da_arvore(gitdir, projeto, commit, caminhos):
    """{caminho: (modo, blob)} dos caminhos num commit do ambiente; sem commit, nenhum."""
    if not commit:
        return {}
    args = ("--literal-pathspecs", "ls-tree", "-z", commit, "--", *caminhos)
    registros = (r.split(b"\t", 1) for r in _listar(gitdir, projeto, "não deu para ler o ambiente", *args))
    return {nome: (meta.split()[0].decode("ascii"), meta.split()[2]) for meta, nome in registros}


def marcados_do_codigo(gitdir, projeto, juncao, marcados):
    """Dos marcados de uma junção que estão na pasta, os que vieram do git do código, pelas duas perguntas do salvar:
    é igual a uma versão que ele guarda, em qualquer branch, ou foi mexido em cima de outra cópia (ou leva a marca de
    recusado). O que é igual à versão daqui ou à do servidor é um dos lados escolhido, e resolve, a não ser que seja
    também o que o git do código tem ali: aí pode ter sido ele."""
    spec = [b":(literal)" + os.fsencode(c) for c in marcados]
    salvos = _salvos(gitdir, projeto, spec)
    presentes = [c for c in map(os.fsencode, marcados) if _esta(projeto, c, salvos.get(c, (None,))[0])]
    blobs, conhece = _na_pasta(projeto, presentes)
    codigo = G.rastreados(projeto, presentes)
    for lado in (juncao["nosso"], juncao["deles"]):
        dele = _da_arvore(gitdir, projeto, lado, presentes)
        no_lado = _no_codigo(gitdir, projeto, dele, list(dele))
        blobs = {c: b for c, b in blobs.items()
                 if c not in dele or b not in (dele[c][1], no_lado[c]) or b == codigo.get(c)}
    candidatos = [c for c, b in blobs.items() if c in codigo or b in conhece]
    guarda = G.historia(projeto, candidatos, "--all", "--reflog", "HEAD")
    copias = {c for c in candidatos if blobs[c] == codigo.get(c) or blobs[c] in [b for _, b in guarda.get(c, ())]}
    editados = [c for c in blobs if c in codigo and c in salvos and c not in copias]
    no_codigo = _no_codigo(gitdir, projeto, salvos, editados)
    anotado = _anotado(gitdir)
    recusados = {c for c in blobs if c not in codigo and anotado.get(c) == FORA}
    return sorted(copias | recusados | _em_outra_copia(gitdir, projeto, codigo, salvos, no_codigo, editados))


def olhar(gitdir, projeto, tudo=False):
    """A Pasta. Pelo pathspec de prumo/caminhos, com as negadas fora; com `tudo`, o índice inteiro e todo arquivo que
    o info/exclude não ignora, que é o que uma chegada pode pisar. Os novos saem pelo info/exclude, e não pelo
    .gitignore do projeto."""
    linhas = linhas_de(os.path.join(gitdir, C.ARQ_CAMINHOS))
    if tudo:
        spec, dos_novos = G.especificacao([n for n in linhas if n.startswith("!")]), []
    elif all(n.startswith("!") for n in linhas):
        return Pasta({}, [], [], [], [], {}, [], [], {})
    else:
        spec = dos_novos = G.especificacao(linhas)
    salvos = _salvos(gitdir, projeto, spec)
    excluir = os.path.join(gitdir, "info", "exclude")
    novos = _listar(gitdir, projeto, "não deu para listar os arquivos novos", "ls-files", "-z", "-o", "-X", excluir,
                    "--", *dos_novos)
    dentro = [n for n in novos if n.endswith(b"/")]  # o ls-files dá a pasta, e não os arquivos dela
    novos = [n for n in novos if n not in dentro]
    mexidos = _listar(gitdir, projeto, "não deu para listar os arquivos mudados", "ls-files", "-z", "-m", "--", *spec)
    preparados = _listar(gitdir, projeto, "não deu para ler o índice do ambiente", "diff", "--cached", "--name-only",
                         "-z", "--no-renames", "--", *spec)
    faltam = [c for c, (modo, _) in salvos.items() if not _esta(projeto, c, modo)]
    juncao = J.ler(gitdir)
    # só o que a pessoa já viu marcado
    marcados = {os.fsencode(c) for c in juncao["marcados"]} if juncao and juncao["aplicada"] else set()
    # o marcado entra como a pessoa o deixou: de fora, iriam ao commit as marcas
    mudaram = [c for c in mexidos if c not in faltam and c not in marcados]
    de_fora = do_codigo(gitdir, projeto, salvos, [*novos, *mudaram, *faltam])
    novos = [n for n in novos if n not in de_fora]
    # o marcado não sai nem por troca de nome: a falta não resolve a junção
    renomeados, iguais = _renomeados(gitdir, projeto, [c for c in faltam if c not in marcados], novos, salvos)
    fora = {*faltam, *de_fora}
    mudados = sorted(c for c in mexidos if c not in fora)
    sumidos = [c for c in faltam if c not in renomeados and c not in de_fora]
    return Pasta(salvos, novos, mudados, sumidos, renomeados, iguais, dentro, preparados, de_fora)


def por_salvar(visto):
    """O que existe de mudança por salvar: o que sumiu da pasta não conta, nem o que fica de fora."""
    return sorted({*visto.novos, *visto.mudados, *visto.renomeados, *visto.preparados})


def _pais(caminho):
    partes = caminho.split(b"/")
    return [b"/".join(partes[:n]) for n in range(1, len(partes))]


def no_lugar_de(novos, sumidos):
    """Os novos que estão onde um sumido volta (o arquivo no lugar da pasta, ou dentro da pasta no lugar do arquivo):
    pôr um deles no índice gravaria a falta do sumido."""
    sumidos = set(sumidos)
    pais = {p for c in sumidos for p in _pais(c)}
    return [n for n in novos if n in pais or sumidos.intersection(_pais(n))]


def aceito_legivel(impressao):
    """A linha de um achado aceito para a tela: os campos, separados por tab, cada um legível."""
    return "\t".join(legivel(campo) for campo in impressao.split("\t"))


def apagados(gitdir, projeto, antes, depois, titulo, presentes=None):
    """As linhas que dizem o que `depois` apagou em relação a `antes`, inteiro: a pasta no lugar dos arquivos quando
    sai toda. Com `presentes` (um commit), só o que ele ainda tinha. Sem `antes`, ou sem apagado, nenhuma linha."""
    if not antes:
        return []

    def nomes_de(*args):
        return [os.fsdecode(c) for c in _listar(gitdir, projeto, "não deu para ler o que foi apagado", *args)]

    def arvore(sha):
        return nomes_de("ls-tree", "-r", "--name-only", "-z", sha)

    achados = nomes_de("diff", "--name-only", "--no-renames", "--diff-filter=D", "-z", antes, depois)
    if presentes:
        aqui = set(arvore(presentes))
        achados = [c for c in achados if c in aqui]
    if not achados:
        return []
    resumo = G.resumir(arvore(antes) + arvore(depois), achados)
    return [f"{titulo}: {ui.plural(len(achados), 'arquivo')}", *("  " + legivel(c) for c in resumo)]


def repor(gitdir, projeto):
    """Devolve à pasta os sumidos, do índice, sem -f: nada é escrito por cima. Devolve (os que voltaram, os que não
    deu, os iguais da Pasta). O que passa por um link nem é pedido ao git. Um caminho bloqueado para o git no meio da lista, então o que
    ficou vai um a um; e o que voltou se vê no disco, porque o texto e o código da recusa mudam com a versão."""
    visto = olhar(gitdir, projeto)
    sumidos = visto.sumidos

    def tirar(caminhos):
        if caminhos:
            git(gitdir, projeto, "checkout-index", "-z", "--stdin", entrada=b"\0".join(caminhos) + b"\0")

    def esta(caminho):
        return _esta(projeto, caminho, visto.salvos[caminho][0])

    pedir = [c for c in sumidos if not J._passa_por_link(projeto, os.fsdecode(c))]
    tirar(pedir)
    for caminho in pedir:
        if not esta(caminho):
            tirar([caminho])
    voltaram = [c for c in sumidos if esta(c)]
    return voltaram, [c for c in sumidos if c not in voltaram], visto.iguais


def _o_que_esta_la(projeto, caminho):
    for parte in [*_pais(caminho), caminho]:
        destino = os.path.join(projeto, os.fsdecode(parte))
        tipo = ("um link" if os.path.islink(destino) else
                "uma pasta" if parte == caminho and os.path.isdir(destino) else
                "um arquivo" if os.path.lexists(destino) and not os.path.isdir(destino) else "")
        if tipo:
            return f"há {tipo} em {legivel(parte)}"
    return "a pasta não deixa gravar"


def devolver(gitdir, projeto):
    """O repor, dito na tela: o começo do salvar, do receber e do iniciar."""
    voltaram, presos, iguais = repor(gitdir, projeto)
    if voltaram:
        print(ui.plural(len(voltaram), "arquivo do ambiente não estava na pasta e voltou",
                        "arquivos do ambiente não estavam na pasta e voltaram") + ":")
        listar([legivel(c) for c in voltaram])
        print(f"Para apagar de vez: `{P.AMBIENTE} salvar --apagar <arquivo ou pasta>`.")
    pares = [c for c in voltaram if c in iguais]
    if pares:
        print("Destes, há um arquivo novo com o mesmo conteúdo. O git do código também guarda o nome antigo, então o "
              "sumiço pode ter sido dele:")
        listar([f"{legivel(c)}: igual a {legivel(iguais[c])}" for c in pares])
        print("Se foi você que trocou o nome, apague o antigo:")
        print("  " + pronto("--apagar", pares))
    if presos:
        print("Não trouxe de volta, e não mexi no que está no lugar:")
        listar([f"{legivel(c)}: {_o_que_esta_la(projeto, c)}" for c in presos])
        print(f"Tire do caminho o que está lá e rode `{P.AMBIENTE} receber`. Para apagar o arquivo de vez, "
              f"`{P.AMBIENTE} salvar --apagar <arquivo>`.")


def relativo(projeto, pedido):
    """O caminho pedido, a partir da raiz do projeto e com barra."""
    return os.path.relpath(os.path.join(projeto, pedido), projeto).replace(os.sep, "/")


def _abrangidos(visto, projeto, pedido):
    """(os salvos e os que não estão no ambiente que o pedido abrange). Uma pasta vale por tudo o que há nela."""
    caminho = os.fsencode(relativo(projeto, pedido))
    if caminho in visto.salvos:
        return [caminho], []
    pasta = caminho + b"/"
    soltos = [*visto.novos, *(c for c in visto.do_codigo if c not in visto.salvos)]
    return ([c for c in visto.salvos if c.startswith(pasta)],
            [n for n in soltos if n == caminho or n.startswith(pasta)])


def a_apagar(gitdir, projeto, pedidos):
    """(os arquivos salvos que os pedidos abrangem, as recusas). Uma pasta vale por tudo o que há nela. Recusa o que
    não está no ambiente, o que tem mudança por salvar e o que o salvar deixa de fora; o que já não está na pasta não
    tem o que perder."""
    visto = olhar(gitdir, projeto)
    pendentes = {*visto.mudados, *visto.preparados}
    deixados = {c for c, (motivo, _) in visto.do_codigo.items() if motivo != FALTA}
    alvos, recusas = set(), []
    for pedido in pedidos:
        dentro, novos = _abrangidos(visto, projeto, pedido)
        sujos = sorted({c for c in dentro if c in pendentes} | set(novos))
        de_fora = sorted(deixados.intersection(dentro))
        if not dentro:
            recusas.append(f"{legivel(pedido)}: não está no ambiente")
        elif sujos:
            recusas.append(f"{legivel(pedido)}: tem mudança por salvar "
                           f"({', '.join(legivel(c) for c in sujos[:MAX_LISTA])})")
        elif KIT in de_fora:
            recusas.append(linha_do_kit(gitdir, projeto, visto.do_codigo[KIT][0]))
        elif de_fora:
            recusas.append(f"{legivel(pedido)}: a pasta tem uma versão que veio do git do código. Se é ela que vale, "
                           f"rode antes `{para_a_pasta(de_fora)}`")
        else:
            alvos.update(dentro)
    return sorted(alvos), recusas


def da_pasta(gitdir, projeto, pedidos):
    """(os arquivos que os pedidos do --da-pasta abrangem, as recusas)."""
    visto = olhar(gitdir, projeto)
    alvos, recusas = set(), []
    for pedido in pedidos:
        dentro, novos = _abrangidos(visto, projeto, pedido)
        if not dentro and not novos:
            recusas.append(f"{legivel(pedido)}: não é arquivo do ambiente")
        alvos.update(dentro, novos)
    if KIT in alvos and S.tira_a_spec(projeto, gitdir):  # salvo assim, o enviar o recusaria
        recusas.append(linha_do_kit(gitdir, projeto, visto.do_codigo.get(KIT, ("tira a spec do ambiente",))[0]))
    return alvos, recusas


def tirar_do_indice(gitdir, projeto, caminhos, indice=None):
    r = git(gitdir, projeto, "update-index", "--force-remove", "-z", "--stdin",
            entrada=b"\0".join(caminhos) + b"\0", indice=indice)
    ou_erro(r, "não deu para tirar do índice do ambiente")


def apagar(gitdir, projeto, caminhos):
    """Tira do índice e da pasta. O que está no lugar de um arquivo sem ser ele (uma pasta, um link) fica."""
    tirar_do_indice(gitdir, projeto, caminhos)
    for caminho in caminhos:
        if _esta(projeto, caminho):
            J._apagar(projeto, os.path.join(projeto, os.fsdecode(caminho)))


def incluir(gitdir, projeto, linhas):
    """Põe no índice o que há na pasta sob as linhas dadas de prumo/caminhos, com a cópia ainda no código ou não."""
    spec = G.especificacao(linhas)
    excluir = os.path.join(gitdir, "info", "exclude")
    novos = [n for n in _listar(gitdir, projeto, "não deu para listar os arquivos novos", "ls-files", "-z", "-o", "-X",
                                excluir, "--", *spec) if not n.endswith(b"/")]
    if novos:
        ou_erro(git(gitdir, projeto, "--literal-pathspecs", "add", "-f", "--pathspec-from-file=-",
                    "--pathspec-file-nul", entrada=b"\0".join(novos) + b"\0"),
                "não deu para pôr no índice do ambiente")


def anexar(caminho, linhas):
    """Acrescenta as linhas ao arquivo, uma por linha, criando a pasta se faltar; sem linhas, não mexe nele."""
    if not linhas:
        return
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "a", encoding="utf-8") as f:
        f.write("".join(linha + "\n" for linha in linhas))
