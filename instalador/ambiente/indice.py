"""O que entra no índice do ambiente e no commit dele: o que a pasta tem de novo e de mudado, com os links conferidos,
e o commit com os trailers da ponte.
"""

import os

from instalador import problemas as P
from instalador.ambiente import pasta as A
from instalador.ambiente import sobreposto as S
from instalador.ambiente import varredura as V
from instalador.ambiente.pasta import git as _git, nomes as _nomes, ou_erro as _ou_erro


def _quebrou_depois(gitdir, real, caminho, alvo, destino):
    """O link já salvo como está, para um lugar da lista onde não há mais nada: o alvo saiu, e isso é só aviso."""
    if destino is None or os.path.lexists(os.path.join(real, destino)) or V.caminhos_fora(gitdir, [destino]):
        return False
    r = _git(gitdir, real, "--literal-pathspecs", "ls-tree", "HEAD", "--", caminho)
    partes = r.stdout.split()
    return (r.returncode == 0 and partes[:1] == [b"120000"]
            and _git(gitdir, real, "cat-file", "blob", partes[2].decode("ascii")).stdout == os.fsencode(alvo))


def _conferir_links(gitdir, real, novos):
    """O link que o ambiente não pode ter é recusado na saída, e não na máquina de quem recebe."""
    no_indice = _nomes(_ou_erro(_git(gitdir, real, "ls-files", "-z"), "não deu para ler o índice do ambiente"))
    caminhos = [os.fsdecode(n) for n in {*no_indice, *novos}]
    cheios = {c: os.path.join(real, c) for c in caminhos}
    arquivos = {c for c, p in cheios.items() if os.path.isfile(p) and not os.path.islink(p)}
    ruins = []
    for c, p in sorted(cheios.items()):
        if not (os.path.islink(p) and S.link_ruim(c, os.readlink(p), arquivos)):
            continue
        destino = S.destino_do_link(c, os.readlink(p))
        if _quebrou_depois(gitdir, real, c, os.readlink(p), destino):
            print(S.aviso_de_link(c, destino, real, gitdir))
        else:
            ruins.append(c)
    if ruins:
        raise S.ErroSobreposto("não salvei: " + ", ".join(map(A.legivel, ruins))
                               + " é um link para o que o ambiente não guarda. "
                               "Troque o link pelo arquivo, ou aponte-o, com caminho relativo, para um arquivo do "
                               f"ambiente, e rode `{P.AMBIENTE} salvar` de novo.")


def _adicionar(gitdir, real, opcao, nomes):
    """Põe os caminhos no índice do sobreposto, como nomes literais vindos da lista (sem glob)."""
    if nomes:
        _ou_erro(_git(gitdir, real, "--literal-pathspecs", "add", opcao, "--pathspec-from-file=-",
                      "--pathspec-file-nul", entrada=b"\0".join(nomes) + b"\0"),
                 "não deu para pôr no índice do ambiente")


def ha_no_indice(gitdir, real):
    r = _git(gitdir, real, "diff", "--cached", "--quiet")
    if r.returncode not in (0, 1):
        raise S.ErroSobreposto("não deu para ler o índice do ambiente")
    return r.returncode == 1


def commit(gitdir, real, trailers, *so, indice=None):
    """O commit do ambiente, com os trailers da ponte (vazios também contam). Só o gancho do sobreposto roda.
    Com `so`, o commit leva só esses caminhos, nem o que já está no índice."""
    linhas = ["ambiente: salvar", "", *(f"{chave}: {valor}" for chave, valor in trailers.items())]
    _ou_erro(_git(gitdir, real, "commit", "-q", "-m", "\n".join(linhas), "--", *so, indice=indice),
             "o commit do ambiente foi recusado")


def por_no_indice(gitdir, real, da_pasta=()):
    """Primeiro o que mudou ou saiu, depois o novo: a pasta que virou arquivo, ou o contrário, ainda está no índice no
    lugar do novo, e pôr o novo antes deixaria o git sem achar o que saiu. `da_pasta` são os que a pessoa pediu para
    levar como estão, mesmo vindos do git do código."""
    visto = A.olhar(gitdir, real)
    presos = A.no_lugar_de(visto.novos, [*visto.sumidos, *visto.do_codigo])
    pedidos = sorted(c for c, (motivo, _) in visto.do_codigo.items() if c in da_pasta and motivo != A.FALTA)
    novos = [n for n in visto.novos if n not in presos] + pedidos  # o add -f também leva o que já está no índice
    _conferir_links(gitdir, real, novos)
    _adicionar(gitdir, real, "-u", visto.mudados + visto.renomeados)
    _adicionar(gitdir, real, "-f", novos)
    dizer_repositorios(visto.dentro)
    if presos:
        print("Ficou de fora, porque está no lugar de um arquivo salvo que não está na pasta:")
        A.listar([A.legivel(n) for n in presos])
    A.dizer_do_codigo(gitdir, real, {c: v for c, v in visto.do_codigo.items() if c not in pedidos})


def dizer_repositorios(dentro):
    for pasta in dentro:
        nome = A.legivel(pasta)
        print(f"{nome} tem um git próprio e ficou de fora: o ambiente não guarda um repositório dentro do outro. Para "
              f"levar os arquivos, tire a pasta .git de dentro dela e rode `{P.AMBIENTE} salvar` de novo.")
