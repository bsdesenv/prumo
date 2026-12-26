"""O que a pasta do projeto tem de diferente do que está salvo no ambiente, e o que se faz com isso: o que sumiu dela
volta, e o que a pessoa pede para apagar sai.

O arquivo salvo que não está na pasta não é um pedido para apagar: o git do código troca e apaga o que ignora sem
perguntar. Saem com um salvar comum só o que mudou de nome e o marcado de uma junção que a pessoa está resolvendo.
Os caminhos são em bytes, relativos à raiz do projeto. Também mora aqui o git do sobreposto que o local.py usa.
"""

import collections
import os
import subprocess

from instalador import problemas as P
from instalador import ui
from instalador.ambiente import do_codigo as G
from instalador.ambiente import junta as J
from instalador.ambiente import sobreposto as S
from instalador.ambiente.contrato import VARIAVEIS_DO_PROJETO, ContratoAmbiente as C

MAX_LISTA = 20
POR_VEZ = 200  # quantos nomes vão num comando do git

# salvos: o índice inteiro da lista. novos, mudados e renomeados (o nome antigo) são o que o salvar grava; sumidos,
# o que volta; dentro, as pastas com um git próprio; preparados, o que está no índice e não num commit.
Pasta = collections.namedtuple("Pasta", "salvos novos mudados sumidos renomeados dentro preparados")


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


def _renomeados(gitdir, projeto, faltam, novos, salvos):
    """Os que faltam e têm o mesmo conteúdo num arquivo novo: cada novo vale por um só, e o vazio por nenhum."""
    cheios = []
    for n in novos:
        destino = os.path.join(projeto, os.fsdecode(n))
        if faltam and not os.path.islink(destino) and os.path.isfile(destino) and os.path.getsize(destino):
            cheios.append(n)
    livres = collections.Counter()
    for i in range(0, len(cheios), POR_VEZ):
        r = git(gitdir, projeto, "hash-object", "--no-filters", "--", *cheios[i:i + POR_VEZ])
        livres.update(ou_erro(r, "não deu para ler os arquivos novos").stdout.split())
    saem = []
    nomes_novos = {os.path.basename(n) for n in cheios}
    for caminho in sorted(faltam, key=lambda c: os.path.basename(c) not in nomes_novos):  # o mesmo nome primeiro
        modo, sha = salvos[caminho]
        if modo in J.REGULARES and livres[sha]:
            livres[sha] -= 1
            saem.append(caminho)
    return saem


def olhar(gitdir, projeto, tudo=False):
    """A Pasta. Pelo pathspec de prumo/caminhos, com as negadas fora; com `tudo`, o índice inteiro e todo arquivo que
    o info/exclude não ignora, que é o que uma chegada pode pisar. Os novos saem pelo info/exclude, e não pelo
    .gitignore do projeto."""
    linhas = linhas_de(os.path.join(gitdir, C.ARQ_CAMINHOS))
    if tudo:
        spec, dos_novos = G.especificacao([n for n in linhas if n.startswith("!")]), []
    elif all(n.startswith("!") for n in linhas):
        return Pasta({}, [], [], [], [], [], [])
    else:
        spec = dos_novos = G.especificacao(linhas)
    salvos = {}
    for registro in _listar(gitdir, projeto, "não deu para ler o índice do ambiente", "ls-files", "-s", "-z", "--",
                            *spec):
        meta, nome = registro.split(b"\t", 1)
        modo, sha, _ = meta.split()
        salvos[nome] = (modo.decode("ascii"), sha)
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
    # só o que a pessoa já viu marcado: antes disso a falta não resolve nada
    marcados = {os.fsencode(c) for c in juncao["marcados"]} if juncao and juncao["aplicada"] else set()
    resolvidos = [c for c in faltam if c in marcados]
    faltam = [c for c in faltam if c not in marcados]
    renomeados = _renomeados(gitdir, projeto, faltam, novos, salvos)
    fora = {*faltam, *resolvidos}
    mudados = sorted({c for c in mexidos if c not in fora} | set(resolvidos))
    return Pasta(salvos, novos, mudados, [c for c in faltam if c not in renomeados], renomeados, dentro, preparados)


def por_salvar(visto):
    """O que existe de mudança por salvar: o que sumiu da pasta não conta."""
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


def legivel(caminho):
    return J._legivel(os.fsdecode(caminho))


def listar(linhas):
    for linha in linhas[:MAX_LISTA]:
        print("  " + linha)
    if len(linhas) > MAX_LISTA:
        print(f"  mais {len(linhas) - MAX_LISTA}")


def repor(gitdir, projeto):
    """Devolve à pasta os sumidos, do índice, sem -f: nada é escrito por cima. Devolve (os que voltaram, os que não
    deu). O que passa por um link nem é pedido ao git. Um caminho bloqueado para o git no meio da lista, então o que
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
    return voltaram, [c for c in sumidos if c not in voltaram]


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
    voltaram, presos = repor(gitdir, projeto)
    if voltaram:
        print(ui.plural(len(voltaram), "arquivo do ambiente não estava na pasta e voltou",
                        "arquivos do ambiente não estavam na pasta e voltaram") + ":")
        listar([legivel(c) for c in voltaram])
        print(f"Para apagar de vez: `{P.AMBIENTE} salvar --apagar <arquivo ou pasta>`.")
    if presos:
        print("Não trouxe de volta, e não mexi no que está no lugar:")
        listar([f"{legivel(c)}: {_o_que_esta_la(projeto, c)}" for c in presos])
        print(f"Tire do caminho o que está lá e rode `{P.AMBIENTE} receber`. Para apagar o arquivo de vez, "
              f"`{P.AMBIENTE} salvar --apagar <arquivo>`.")


def a_apagar(gitdir, projeto, pedidos):
    """(os arquivos salvos que os pedidos abrangem, as recusas). Uma pasta vale por tudo o que há nela. Recusa o que
    não está no ambiente e o que tem mudança por salvar; o que já não está na pasta não tem o que perder."""
    visto = olhar(gitdir, projeto)
    pendentes = {*visto.mudados, *visto.preparados}
    alvos, recusas = set(), []
    for pedido in pedidos:
        rel = os.path.relpath(os.path.join(projeto, pedido), projeto)
        caminho = os.fsencode(rel.replace(os.sep, "/"))
        dentro, novos = [caminho], []
        if caminho not in visto.salvos:
            pasta = caminho + b"/"
            dentro = [c for c in visto.salvos if c.startswith(pasta)]
            novos = [n for n in visto.novos if n == caminho or n.startswith(pasta)]
        sujos = sorted({c for c in dentro if c in pendentes} | set(novos))
        if not dentro:
            recusas.append(f"{pedido}: não está no ambiente")
        elif sujos:
            recusas.append(f"{pedido}: tem mudança por salvar ({', '.join(legivel(c) for c in sujos[:MAX_LISTA])})")
        else:
            alvos.update(dentro)
    return sorted(alvos), recusas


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
