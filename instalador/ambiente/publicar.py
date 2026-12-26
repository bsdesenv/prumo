"""O enviar --so: leva ao servidor só os caminhos pedidos, como estão numa pasta de fora, sobre o que o servidor tem, e
só depois do aceite o traz ao projeto, como o receber. Antes do aceite nada é escrito no projeto, no ramo nem no índice
daqui: o que não foi enviado não tem o que desfazer.

Só a biblioteca padrão, o contrato e o que o receber e o enviar já fazem (troca.py).
"""

import os
import tempfile

from instalador import problemas as P
from instalador.ambiente import pasta as A
from instalador.ambiente import sobreposto as S
from instalador.ambiente import troca as T
from instalador.ambiente import varredura as V
from instalador.ambiente.contrato import ContratoAmbiente as C
from instalador.ambiente.ponte import Ponte


def _commit_so(gitdir, projeto, pasta, base, caminhos, mensagem, indice):
    """O commit com só `caminhos`, como estão em `pasta`, sobre `base`, montado num índice à parte: nem o ramo nem o
    índice daqui mudam. O que falta em `pasta` é apagado no commit; sem mudança, devolve a própria base."""
    mais = {"GIT_INDEX_FILE": indice}
    literal = "--literal-pathspecs"
    r = T._g(gitdir, pasta, "read-tree", base, **mais)
    if r.returncode:
        raise T._Recusa(f"o git não leu o ambiente ({T._saida(r)})")
    excluir = os.path.join(gitdir, "info", "exclude")
    nomes = T._lista(gitdir, pasta, literal, "ls-files", "-z", "-m", "-d", "--", *caminhos, **mais)
    nomes += [n for n in T._lista(gitdir, pasta, literal, "ls-files", "-z", "-o", "-X", excluir, "--", *caminhos,
                                  **mais) if not n.endswith("/")]
    if nomes:
        r = T._g(gitdir, pasta, literal, "add", "-A", "-f", "--", *sorted(set(nomes)), **mais)
        if r.returncode:
            raise T._Recusa(f"o git não preparou o commit ({T._saida(r)})")
    partes = T._lista(gitdir, pasta, "diff", "--cached", "--raw", "-z", "--no-renames", base, **mais)
    links = [nome for meta, nome in zip(partes[::2], partes[1::2]) if meta.split()[1] == "120000"]
    if links:
        raise T._Recusa("o --so não leva link: " + ", ".join(map(A.legivel, links)) + ". Troque o link pelo arquivo")
    if not partes:
        return base
    trailers = []
    for chave, valor in Ponte.trailers(projeto).items():
        trailers += ["--trailer", f"{chave}: {valor}"]
    r = T._g(gitdir, pasta, "interpret-trailers", "--if-exists", "replace", "--if-missing", "add", *trailers, mensagem)
    if r.returncode:
        raise T._Recusa(f"o git não leu a mensagem ({T._saida(r)})")
    texto = r.stdout
    # assina quem assina o código: a variável que já veio preenchida vale mais que a chave, como no git
    for chave, variaveis in (("user.name", ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME")),
                             ("user.email", ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"))):
        valor = S._git_do_projeto(projeto, "config", chave).stdout.strip()
        if valor:
            mais.update({v: valor for v in variaveis if not os.environ.get(v)})
    r = T._g(gitdir, pasta, "write-tree", **mais)
    if r.returncode == 0:
        r = T._g(gitdir, pasta, "commit-tree", r.stdout.strip(), "-p", base, "-m", texto, **mais)
    if r.returncode:
        raise T._Recusa(f"o commit do ambiente foi recusado ({T._saida(r)})")
    return r.stdout.strip()


def _trazer(gitdir, projeto, novo):
    """O commit que o servidor aceitou chega à pasta. Nada do que der errado aqui muda a resposta do envio: o que ficou
    é dito, com o comando que termina. Com outra pasta como dona do ambiente, não traz: ela o recebe pelo receber."""
    try:
        dona = S.outra_pasta(gitdir, projeto)
        if dona:
            print(f"O que foi enviado chega à pasta {dona} com um `{P.AMBIENTE} receber` feito lá.")
            return
        codigo = T._chegar(gitdir, projeto, novo)
    except (Exception, KeyboardInterrupt) as erro:  # o servidor já aceitou
        print(f"não consegui trazer o commit: {str(erro) or 'interrompido'}. Rode `{P.AMBIENTE} receber`.")
        codigo = C.SAIDA_RECUSADO
    if codigo != C.SAIDA_FEITO:
        print("Foi enviado, e só falta chegar a esta pasta: siga o que está acima.")


def _enviar_so(gitdir, projeto, pasta, caminhos, base, mensagem):
    """Commita só `caminhos` de `pasta` sobre `base`, o main do servidor de que `pasta` foi tirada, e envia em linha
    reta: com o main noutro, o commit desfaria o que entrou depois. O HEAD daqui não entra. 0 quer dizer que foi
    enviado, ou que não havia o que enviar."""
    for caminho in caminhos:
        if os.path.isabs(caminho) or ".." in caminho.split("/") or not caminho:
            raise T._Recusa(f"o --so pede caminho de dentro do projeto, e veio {caminho!r}")
    if not os.path.isdir(pasta):
        raise T._Recusa(f"não achei a pasta do --de: {pasta}")
    # a lista do ambiente diz a pasta com a barra no fim
    caminhos = [c.rstrip("/") + "/" if os.path.isdir(os.path.join(pasta, c)) else c for c in caminhos]
    fora = V.caminhos_fora(gitdir, caminhos)
    if fora:
        raise T._Recusa("o ambiente não guarda: " + ", ".join(map(A.legivel, fora))
                        + " (fora da lista de caminhos, prumo/caminhos, ou é proibido)")
    if not os.path.isfile(mensagem):
        raise T._Recusa(f"não achei o arquivo da mensagem: {mensagem}")
    codigo, url, host = T._antes_de_enviar(gitdir, projeto)
    if codigo != C.SAIDA_FEITO:
        return codigo
    sha = T._busca_main(gitdir, projeto, url)
    if sha is None:
        # já recebido aqui e sumido de lá: mandar o histórico inteiro traria de volta o que alguém tirou
        if T._g(gitdir, projeto, "rev-parse", "--verify", "-q", T.REF_RASTREIO).returncode == 0:
            raise T._Recusa("o servidor não tem mais o que este computador já tinha recebido dele. Se é isso mesmo, "
                            f"`{P.AMBIENTE} enviar` manda tudo de novo")
        raise T._Recusa("o servidor ainda não tem o ambiente, e o --so não faz o primeiro envio. Rode "
                        f"`{P.AMBIENTE} enviar` e tente de novo")
    andou = (f"não enviei: o servidor andou desde a cópia. Rode `{P.AMBIENTE} receber`, refaça a cópia e tente de "
             "novo.")
    if sha != base:
        print(andou)
        return C.SAIDA_OUTRO_ANDOU
    with tempfile.TemporaryDirectory(dir=os.path.join(gitdir, "prumo")) as temporaria:
        novo = _commit_so(gitdir, projeto, pasta, base, caminhos, mensagem, os.path.join(temporaria, "indice"))
    if novo == base:
        print("nada a enviar: o servidor já tem o que foi pedido, como está na pasta do --de")
        return C.SAIDA_FEITO
    codigo = T._conferir_e_enviar(gitdir, projeto, host, base, novo, so=True)
    if codigo is None:
        print(andou)
        return C.SAIDA_OUTRO_ANDOU
    if codigo == C.SAIDA_FEITO:
        _trazer(gitdir, projeto, novo)
    return codigo


def enviar_so(projeto, pasta, caminhos, base, mensagem):
    """Envia só `caminhos`, como estão em `pasta`, com a mensagem do arquivo. Devolve o código do contrato."""
    pasta, mensagem = os.path.abspath(pasta), os.path.abspath(mensagem)
    return T._executar(lambda gitdir, real: _enviar_so(gitdir, real, pasta, caminhos, base, mensagem), projeto)
