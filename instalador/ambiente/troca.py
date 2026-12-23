"""O receber e o enviar do prumo ambiente (AC-2308, AC-2312, AC-2313): o que chega ao sobreposto e o que sai dele.

Só a biblioteca padrão, o contrato, a varredura e o sobreposto. O receber só avança por avanço rápido e nunca
envia. O enviar confere o host confirmado e os caminhos, busca o main do servidor, varre a faixa que o servidor
não tem, avisa e só então dá o push, com o gancho pre-push por cima. Ele manda só o que já está salvo: o salvar
não entra aqui.

Todo git do sobreposto passa por ContratoAmbiente.git_sobreposto, rodado na pasta do projeto (o ls-files lista a
partir dela). O servidor é sempre buscado pela URL de envio efetiva, para o que se confere ser o que recebe o push.
"""

import os
import re
import sys

from instalador import problemas as P
from instalador import ui
from instalador.ambiente import sobreposto as S
from instalador.passos_ambiente import como_criar_o_repositorio
from instalador.ambiente import varredura as V
from instalador.ambiente.contrato import ContratoAmbiente as C

REF_MAIN = f"refs/heads/{C.RAMO}"
REF_RASTREIO = f"refs/remotes/{C.REMOTO}/{C.RAMO}"
LIMITE_LISTA = 20  # os arquivos do aviso e os commits de cada lado da divergência, até este número


class _ServidorFora(Exception):
    """O servidor não respondeu (ls-remote ou fetch falhou): saída 4."""


class _Recusa(Exception):
    """Uma leitura do git falhou e sem ela não há prova: saída 1."""


def _frases_no_terminal(linhas):
    """No terminal, a frase quebra entre palavras na largura da tela; a linha com recuo (o comando) fica inteira.
    Em pipe, sai como está."""
    if not sys.stdout.isatty():
        return linhas
    saida = []
    for linha in linhas:
        saida.extend([linha] if linha.startswith(" ") else ui.envolver(linha, largura=ui.largura()))
    return saida


def _sem_credencial(texto):
    """A URL com usuário e senha nunca sai: o trecho `://usuario:senha@` vira `://***@`."""
    return re.sub(r"://[^/\s@]*@", "://***@", texto)


def _saida(r):
    return _sem_credencial((r.stdout + r.stderr).strip())


def _g(gitdir, projeto, *args):
    """O git do sobreposto, rodado na pasta do projeto."""
    return C.git_sobreposto(gitdir, projeto, "-C", projeto, *args)


def _lista(gitdir, projeto, *args):
    """Os caminhos de uma saída com -z. Falha do git vira _Recusa."""
    r = _g(gitdir, projeto, *args)
    if r.returncode:
        raise _Recusa(f"o git não leu o ambiente ({_saida(r)})")
    return [n for n in r.stdout.split("\0") if n]


def _head(gitdir, projeto):
    r = _g(gitdir, projeto, "rev-parse", "--verify", "-q", "HEAD^{commit}")
    return r.stdout.strip() if r.returncode == 0 else None


def _ancestral(gitdir, projeto, antes, depois):
    return _g(gitdir, projeto, "merge-base", "--is-ancestor", antes, depois).returncode == 0


def _url(gitdir, projeto, push=False):
    """A URL do remoto ambiente (a de envio efetiva com push=True, que segue o pushurl), ou "" sem remoto."""
    args = ["remote", "get-url", "--push"] if push else ["remote", "get-url"]
    r = _g(gitdir, projeto, *args, C.REMOTO)
    return r.stdout.strip() if r.returncode == 0 else ""


def _busca_main(gitdir, projeto, origem):
    """Busca o main do servidor para o rastreio e devolve o sha dele, ou None quando o servidor não tem o ramo.
    Só lê o servidor: nada é mandado. Servidor que não responde levanta _ServidorFora."""
    r = _g(gitdir, projeto, "ls-remote", origem, REF_MAIN)
    if r.returncode:
        raise _ServidorFora(_saida(r))
    shas = [linha.split()[0] for linha in r.stdout.splitlines() if linha.split()[1:] == [REF_MAIN]]
    if not shas:
        return None
    f = _g(gitdir, projeto, "fetch", "--quiet", origem, f"+{REF_MAIN}:{REF_RASTREIO}")
    if f.returncode:
        raise _ServidorFora(_saida(f))
    return shas[0]


def _sem_salvar(gitdir, projeto, head):
    """Os arquivos do ambiente que não estão salvos: mudados ou apagados, no índice ou não, e os novos."""
    excluir = os.path.join(gitdir, "info", "exclude")
    mudados = _lista(gitdir, projeto, "ls-files", "-z", "-m", "-d")
    novos = _lista(gitdir, projeto, "ls-files", "-z", "-o", "-X", excluir)
    if head:
        mudados += _lista(gitdir, projeto, "diff", "--cached", "--name-only", "-z", "--no-renames", "HEAD")
    return sorted(set(mudados) | set(novos))


def _lados(gitdir, projeto, head, sha):
    """Os commits de cada lado da divergência, pelo assunto: o que está aqui e o que está no servidor."""
    for titulo, faixa in (("neste ambiente:", f"{sha}..{head}"), ("no servidor:", f"{head}..{sha}")):
        print(titulo)
        saida = _g(gitdir, projeto, "log", f"--max-count={LIMITE_LISTA}", "--format=%h %s", faixa).stdout
        for linha in saida.splitlines():
            print("  " + linha)


def _gitdir(projeto):
    gitdir = S.ligado(projeto)
    if not gitdir:
        print(f"recusado: o projeto não tem ambiente ligado; rode `{P.AMBIENTE} iniciar` antes")
    return gitdir


def _executar(fn, projeto):
    """Roda a operação no projeto real e traduz as falhas para a saída do contrato."""
    projeto = os.path.realpath(projeto)
    gitdir = _gitdir(projeto)
    if not gitdir:
        return C.SAIDA_RECUSADO
    try:
        return fn(gitdir, projeto)
    except _ServidorFora as erro:
        print(f"o servidor não respondeu: {erro}")
        return C.SAIDA_SERVIDOR_FORA
    except (_Recusa, V.ErroVarredura) as erro:
        print(f"recusado: {erro}")
        return C.SAIDA_RECUSADO


def _receber(gitdir, projeto):
    if not _url(gitdir, projeto):
        print(f"sem remoto: nada a receber. Quem escolhe o remoto é o dev, com `{P.AMBIENTE} remoto <url>` "
              "num terminal.")
        return C.SAIDA_FEITO
    sha = _busca_main(gitdir, projeto, C.REMOTO)
    if sha is None:
        print("o servidor ainda não tem o main: nada a receber")
        return C.SAIDA_FEITO
    head = _head(gitdir, projeto)
    if head == sha or (head and _ancestral(gitdir, projeto, sha, head)):
        print("nada a receber")
        return C.SAIDA_FEITO
    if head and not _ancestral(gitdir, projeto, head, sha):
        print("não mexi em nada: o servidor e o ambiente divergiram. Os commits de cada lado:")
        _lados(gitdir, projeto, head, sha)
        return C.SAIDA_OUTRO_ANDOU
    tocados = _lista(gitdir, projeto, "diff", "--name-only", "-z", "--no-renames", head, sha) if head \
        else _lista(gitdir, projeto, "ls-tree", "-r", "--name-only", "-z", sha)
    sujos = sorted(set(_sem_salvar(gitdir, projeto, head)) & set(tocados))
    if sujos:
        print("não mexi em nada: o avanço tocaria arquivo do ambiente que está sujo:")
        for caminho in sujos:
            print("  " + caminho)
        if head:
            _lados(gitdir, projeto, head, sha)
        return C.SAIDA_OUTRO_ANDOU
    r = _g(gitdir, projeto, "merge", "--ff-only", sha)
    if r.returncode:
        print(f"não mexi em nada: o avanço falhou ({_saida(r)})")
        if head:
            _lados(gitdir, projeto, head, sha)
        return C.SAIDA_OUTRO_ANDOU
    print(f"recebido: o ambiente está em {sha[:12]}")
    return C.SAIDA_FEITO


def _linha(achado):
    return f"{achado.commit[:12]} {achado.arquivo}:{achado.linha} {achado.tipo} {achado.valor}".rstrip()


def _anexar(caminho, linhas):
    if not linhas:
        return
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "a", encoding="utf-8") as f:
        f.write("".join(linha + "\n" for linha in linhas))


def _aceitar(gitdir, achados):
    """Pede a confirmação e o motivo, e grava os achados em prumo/aceitos e o motivo em prumo/escapes. Só num
    terminal (o enviar confere antes). Devolve True quando aceitou."""
    print("Achados que o envio aceita, se você confirmar:")
    for achado in achados:
        print("  " + _linha(achado))
    try:
        resposta = input("Aceitar estes achados? (s/N) ").strip().lower()
        if resposta not in ("s", "sim"):
            print("não aceito: nada foi enviado")
            return False
        motivo = input("Motivo do aceite: ").strip()
    except EOFError:
        print("recusado: o terminal fechou antes do aceite")
        return False
    if not motivo:
        print("recusado: o aceite pede um motivo")
        return False
    impressoes = sorted({V.impressao(a) for a in achados} - V.aceitos(gitdir))
    _anexar(os.path.join(gitdir, C.ARQ_ACEITOS), impressoes)
    _anexar(os.path.join(gitdir, C.ARQ_ESCAPES), [f"{i}\t{motivo}" for i in impressoes])
    return True


def _ponte(gitdir, projeto):
    """Os trailers de origem e de integração do último commit, sem credencial."""
    msg = _g(gitdir, projeto, "log", "-1", "--format=%B", "HEAD").stdout
    valores = {C.TRAILER_ORIGEM: "", C.TRAILER_INTEGRACAO: ""}
    for linha in msg.splitlines():
        for chave in valores:
            if linha.startswith(chave + ":"):
                valores[chave] = _sem_credencial(linha.split(":", 1)[1].strip())
    return valores


def _aviso(gitdir, projeto, host, head, commits):
    """O que vai no envio: o host, os commits, os arquivos, os aceitos em vigor, a ponte e o que ficou sem salvar."""
    arquivos = sorted({a for c in commits for a in V.arquivos_do_commit(gitdir, c)})
    aceitos = sorted(V.aceitos(gitdir))
    ponte = _ponte(gitdir, projeto)
    print(f"Vai para {host}: {ui.plural(len(commits), 'commit')}, com {ui.plural(len(arquivos), 'arquivo')}")
    for caminho in arquivos[:LIMITE_LISTA]:
        print("  " + caminho)
    if len(arquivos) > LIMITE_LISTA:
        print(f"  e mais {len(arquivos) - LIMITE_LISTA}")
    if aceitos:
        print("Achados que você já aceitou enviar:")
        for linha in aceitos:
            print("  " + linha)
    if ponte[C.TRAILER_ORIGEM]:
        ramo = ponte[C.TRAILER_INTEGRACAO]
        print(f"Este ambiente acompanha {ponte[C.TRAILER_ORIGEM]}" + (f", no ramo {ramo}." if ramo else "."))
    n = len(_sem_salvar(gitdir, projeto, head))
    if n:
        ficaram = ("1 arquivo mudou depois do último salvar e não vai" if n == 1
                   else f"{n} arquivos mudaram depois do último salvar e não vão")
        print(f"{ficaram} agora. Para levar, rode `{P.AMBIENTE} salvar` e envie de novo.")


def _enviar(gitdir, projeto, aceitar):
    if aceitar and not sys.stdin.isatty():
        print("recusado: o --aceitar só vale num terminal; nada foi enviado")
        return C.SAIDA_RECUSADO
    url = _url(gitdir, projeto, push=True)
    if not url:
        linhas = ["recusado: o ambiente ainda não tem servidor, e quem escolhe o servidor é você. Para ligar um:"]
        for linha in _frases_no_terminal(linhas + como_criar_o_repositorio(P.NPX)):
            print(P.comando(linha))
        return C.SAIDA_RECUSADO
    host = V.host_da_url(url)
    confirmado = V.host_confirmado(gitdir)
    if confirmado is None:
        print(f"recusado: o servidor {host} não está confirmado neste ambiente; confirme com "
              f"`{P.AMBIENTE} remoto <url>` num terminal")
        return C.SAIDA_RECUSADO
    if confirmado != host:
        print(f"recusado: o envio iria a {host}, e o confirmado é {confirmado}; confirme de novo com "
              f"`{P.AMBIENTE} remoto <url>`")
        return C.SAIDA_RECUSADO
    base = _busca_main(gitdir, projeto, url)
    head = _head(gitdir, projeto)
    if head is None:
        print(f"nada a enviar: o ambiente ainda não foi salvo (rode `{P.AMBIENTE} salvar`)")
        return C.SAIDA_FEITO
    commits = V.commits_da_faixa(gitdir, base, head)
    if not commits:
        print("nada a enviar: o servidor já tem o que está salvo")
        return C.SAIDA_FEITO
    if base and not _ancestral(gitdir, projeto, base, head):
        print("não enviei: o servidor tem commit que não está aqui, e o envio não seria avanço. Rode "
              f"`{P.AMBIENTE} receber` e depois o enviar")
        return C.SAIDA_OUTRO_ANDOU
    fora = V.caminhos_fora_da_faixa(gitdir, base, head)
    for commit, caminho in fora:
        print(f"recusado: {caminho} no commit {commit[:12]} não pode sair do ambiente "
              "(está fora da lista de caminhos, prumo/caminhos, ou é proibido)")
    if fora:
        return C.SAIDA_RECUSADO
    achados = V.achados_da_faixa(gitdir, base, head)
    if achados and not aceitar:
        for achado in achados:
            print("recusado: " + _linha(achado))
        print(f"para aceitar um achado, rode `{P.AMBIENTE} enviar --aceitar` num terminal")
        return C.SAIDA_RECUSADO
    if achados and not _aceitar(gitdir, achados):
        return C.SAIDA_RECUSADO
    if V.achados_da_faixa(gitdir, base, head):
        print("recusado: ainda há achados depois do aceite; nada foi enviado")
        return C.SAIDA_RECUSADO
    _aviso(gitdir, projeto, host, head, commits)
    hooks = os.path.join(gitdir, "hooks")
    r = _g(gitdir, projeto, "-c", f"core.hooksPath={hooks}", "push", "--porcelain", C.REMOTO,
           f"{REF_MAIN}:{REF_MAIN}")
    saida = _saida(r)
    if r.returncode == 0:
        _g(gitdir, projeto, "update-ref", REF_RASTREIO, head)
        print(f"Enviado: {ui.plural(len(commits), 'commit')} a {host}.")
        return C.SAIDA_FEITO
    if "recusado:" in saida:
        print(saida)
        return C.SAIDA_RECUSADO
    if "[rejected]" in saida or "non-fast-forward" in saida or "fetch first" in saida:
        print(f"recusado pelo servidor: o envio não é avanço. Rode `{P.AMBIENTE} receber` e depois o enviar")
        return C.SAIDA_OUTRO_ANDOU
    print(f"o servidor não respondeu ao envio: {saida}")
    return C.SAIDA_SERVIDOR_FORA


class AmbienteTroca:
    """O receber (só avança, nunca envia) e o enviar (confere, varre, avisa e manda) do sobreposto ligado."""

    @staticmethod
    def receber(projeto):
        """Devolve o código do contrato: 0, 1, 3 ou 4."""
        return _executar(_receber, projeto)

    @staticmethod
    def enviar(projeto, aceitar=False):
        """Devolve o código do contrato. aceitar=True grava os achados aceitos, e só vale num terminal."""
        return _executar(lambda gitdir, real: _enviar(gitdir, real, aceitar), projeto)
