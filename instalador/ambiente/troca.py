"""O receber e o enviar do prumo ambiente (AC-2308, AC-2312, AC-2313): o que chega ao sobreposto e o que sai dele.
O enviar --so, que manda só alguns caminhos, mora no publicar.py e usa o que está aqui.

Só a biblioteca padrão, o contrato, a varredura e o sobreposto. O receber nunca
envia. O enviar confere o host confirmado e os caminhos, busca o main do servidor, varre a faixa que o servidor
não tem, passa os planos pelo portão do projeto, avisa e só então dá o push, com o gancho pre-push por cima. Ele
manda só o que já está salvo: o salvar não entra aqui. Quando os dois lados andaram, os dois comandos juntam antes
(junta.py).

Todo git do sobreposto passa por ContratoAmbiente.git_sobreposto, rodado na pasta do projeto (o ls-files lista a
partir dela). O servidor é sempre buscado pela URL de envio efetiva, para o que se confere ser o que recebe o push.
"""

import os
import re
import subprocess
import sys

from instalador import destinos as D
from instalador import problemas as P
from instalador import ui
from instalador.ambiente import do_codigo as G
from instalador.ambiente import junta as J
from instalador.ambiente import pasta as A
from instalador.ambiente import clonar as K
from instalador.ambiente import sobreposto as S
from instalador.passos_ambiente import como_criar_o_repositorio
from instalador.ambiente import varredura as V
from instalador.ambiente.contrato import ContratoAmbiente as C, _ambiente_limpo
from instalador.ambiente.ponte import Ponte
from instalador.ambiente.vez import vez

REF_MAIN = f"refs/heads/{C.RAMO}"
REF_RASTREIO = f"refs/remotes/{C.REMOTO}/{C.RAMO}"
LIMITE_LISTA = 20  # os arquivos do aviso e os commits de cada lado, até este número
CONVITE_PENDENTE = os.path.join("prumo", "convite-pendente")  # no git-dir: a mensagem da equipe ainda não saiu
TENTATIVAS = 3  # quantas vezes o enviar junta de novo quando o servidor anda no meio do envio
PRAZO_DO_PORTAO = 60  # segundos: conferir 80 planos, antes e depois, leva uns 16


class _ServidorFora(Exception):
    """O servidor não respondeu (ls-remote ou fetch falhou): saída 4."""


class _Recusa(Exception):
    """Uma leitura do git falhou e sem ela não há prova: saída 1."""


def _sem_credencial(texto):
    """A URL com usuário e senha nunca sai: o trecho `://usuario:senha@` vira `://***@`."""
    return re.sub(r"://[^/\s@]*@", "://***@", texto)


def _saida(r):
    return _sem_credencial((r.stdout + r.stderr).strip())


def _g(gitdir, projeto, *args, **mais):
    """O git do sobreposto, rodado na pasta do projeto, só com os ganchos do ambiente: os do usuário não rodam."""
    hooks = f"core.hooksPath={os.path.join(gitdir, 'hooks')}"
    return C.git_sobreposto(gitdir, projeto, "-C", projeto, "-c", hooks, *args, **mais)


def _lista(gitdir, projeto, *args, **mais):
    """Os caminhos de uma saída com -z. Falha do git vira _Recusa."""
    r = _g(gitdir, projeto, *args, **mais)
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


def _conferir_reescrita(gitdir, projeto, sha):
    """O prumo nunca reescreve o histórico: se o que o servidor tinha, e está aqui, saiu dele, foi alguém. Juntar ou
    enviar traria de volta o que foi tirado."""
    antigo = _g(gitdir, projeto, "rev-parse", "--verify", "-q", REF_RASTREIO)
    head = _head(gitdir, projeto)
    if antigo.returncode or not head:
        return
    comuns = _g(gitdir, projeto, "merge-base", "--all", antigo.stdout.strip(), head).stdout.split()
    if not all(_ancestral(gitdir, projeto, comum, sha) for comum in comuns):
        _anexar(os.path.join(gitdir, S.ARQ_REFEITO), [sha])  # o estado diz o mesmo que esta recusa
        raise _Recusa(S.HISTORICO_REFEITO)


def _busca_main(gitdir, projeto, origem):
    """Busca o main do servidor para o rastreio e devolve o sha dele, ou None quando o servidor não tem o ramo.
    Só lê o servidor: nada é mandado. Servidor que não responde levanta _ServidorFora. O histórico refeito por fora
    recusa, e o rastreio fica na última versão aceita."""
    r = _g(gitdir, projeto, "ls-remote", origem, REF_MAIN)
    if r.returncode:
        raise _ServidorFora(_saida(r))
    shas = [linha.split()[0] for linha in r.stdout.splitlines() if linha.split()[1:] == [REF_MAIN]]
    if not shas:
        return None
    # --refmap vazio: a busca não move o rastreio antes da conferência
    with V.dizendo("Buscando o que está no servidor...", vivo=False):
        f = _g(gitdir, projeto, "fetch", "--quiet", "--refmap=", origem, REF_MAIN)
    if f.returncode:
        raise _ServidorFora(_saida(f))
    _conferir_reescrita(gitdir, projeto, shas[0])
    if os.path.isfile(os.path.join(gitdir, S.ARQ_REFEITO)):
        os.remove(os.path.join(gitdir, S.ARQ_REFEITO))
    _g(gitdir, projeto, "update-ref", REF_RASTREIO, shas[0])
    return shas[0]


def _lados(gitdir, projeto, head, sha):
    """Os commits de cada lado, pelo assunto: o que está aqui e o que está no servidor."""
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


def _executar(fn, projeto, so_na_dona=False):
    """Roda a operação no projeto real e traduz as falhas para a saída do contrato. so_na_dona recusa, antes de tudo,
    a pasta que não é a do ambiente."""
    projeto = os.path.realpath(projeto)
    gitdir = _gitdir(projeto)
    if not gitdir:
        return C.SAIDA_RECUSADO
    try:
        if so_na_dona:
            S.recusar_outra_pasta(gitdir, projeto)
        with vez(gitdir, projeto):
            return fn(gitdir, projeto)
    except _ServidorFora as erro:
        print(f"o servidor não respondeu: {erro}")
        return C.SAIDA_SERVIDOR_FORA
    except (_Recusa, S.ErroSobreposto, D.ErroDestinos, V.ErroVarredura) as erro:
        print(f"recusado: {erro}")
        return C.SAIDA_RECUSADO
    except OSError as erro:
        print(f"recusado: {erro}. O que você tinha salvo continua no histórico: resolva e rode de novo")
        return C.SAIDA_RECUSADO


def _barrado_por_sujo(gitdir, projeto, head, sha, difs, comando):
    """Arquivo com mudança não salva no caminho ou fora da pasta, ou coisa da pessoa onde um arquivo chega: nada é
    mexido."""
    caminhos = {d[-1] for d in difs}
    visto = A.olhar(gitdir, projeto, tudo=True)
    sujos = [s for s in map(os.fsdecode, A.por_salvar(visto)) if s in caminhos]
    faltam = [s for s in map(os.fsdecode, visto.sumidos) if s in caminhos and s not in sujos]
    do_codigo = {c: v for c, v in visto.do_codigo.items() if os.fsdecode(c) in caminhos}
    A.dizer_do_codigo(gitdir, projeto, do_codigo,
                      "não mexi em nada: chegaria mudança no que o salvar deixa de fora aqui:")
    ditos = sujos + faltam + list(map(os.fsdecode, do_codigo))
    # o que o salvar não leva (está noutro repositório) ou não resolve (está onde chega uma pasta, ou o contrário)
    presos = [c for c in J.no_caminho(projeto, difs) if c not in ditos]
    if presos:
        print("não mexi em nada: chegaria um arquivo onde já há coisa sua, e o salvar não resolve:")
        for caminho in presos:
            print("  " + A.legivel(caminho))
        print(f"Tire o que está ali (mova ou renomeie) e rode `{P.AMBIENTE} {comando}` de novo.")
    if faltam:
        print("não mexi em nada: chegaria mudança em arquivo salvo que não está na pasta:")
        for caminho in faltam:
            print("  " + A.legivel(caminho))
        print(f"Rode `{P.AMBIENTE} salvar`, que o traz de volta, e depois `{P.AMBIENTE} {comando}`.")
    if not sujos:
        return bool(presos or faltam or do_codigo)
    print("não mexi em nada: chegaria mudança em arquivo que você mudou e ainda não salvou:")
    for caminho in sujos:
        print("  " + A.legivel(caminho))
    if head:
        _lados(gitdir, projeto, head, sha)
    print(f"Rode `{P.AMBIENTE} salvar` e depois `{P.AMBIENTE} {comando}`.")
    return True


def _conferir_chegada(gitdir, projeto, head, sha):
    """O que chega é conferido com a lista daqui e com a do kit.json que chega, lida como o clonar a lê. Devolve a
    lista que cresceu, para aplicar depois dos arquivos, ou None; e os avisos da conferência."""
    nova = K.lista_que_cresceu(gitdir, projeto, sha)
    linhas = D.caminhos_aparte(nova[0], nova[2]) if nova else ()
    avisos = J.conferir_chegada(gitdir, projeto, head, sha, linhas)
    if nova:
        chegam = [d[-1] for d in J.diferencas(gitdir, projeto, head, sha) if d[1] != "000000"]
        no_codigo = K.no_git_do_codigo(projeto, chegam)
        if no_codigo:
            raise _Recusa("o ambiente passou a guardar arquivo que nesta cópia ainda está no git do código, e não "
                          "mexi em nada:\n" + "\n".join("  " + A.legivel(c) for c in no_codigo)
                          + f"\nAtualize o código (`git pull`) e rode `{P.AMBIENTE} receber` de novo.")
    return nova, avisos


def _juntar(gitdir, projeto, head, sha, comando):
    """Junta o main do servidor com o daqui. 0 juntou; 3 há arquivo sem salvar no caminho, ou arquivo mudado nos
    dois lados para a pessoa olhar."""
    nova, quebrados = _conferir_chegada(gitdir, projeto, head, sha)
    commits = len(V.commits_da_faixa(gitdir, head, sha))
    junta, marcados, inteiros, avisos = J.calcular(gitdir, projeto, head, sha)
    avisos += quebrados
    difs = J.diferencas(gitdir, projeto, head, junta)
    if _barrado_por_sujo(gitdir, projeto, head, sha, difs, comando):
        return C.SAIDA_OUTRO_ANDOU
    base = _g(gitdir, projeto, "merge-base", head, sha).stdout.strip() or None
    saiu = A.apagados(gitdir, projeto, base, sha, "Quem enviou apagou", presentes=head)  # lido antes de mexer na pasta
    espera = J.comecar(gitdir, projeto, head, sha, junta, marcados, inteiros, avisos)
    K.aplicar_lista(gitdir, projeto, nova)
    print(f"Juntei o que o servidor tinha ({ui.plural(commits, 'commit')}, {ui.plural(len({d[-1] for d in difs} | set(inteiros)), 'arquivo')}) "
          "com o que você mudou.")
    for aviso in saiu + avisos:
        print(aviso)
    if espera:
        J.explicar(gitdir, J.ler(gitdir))
        return C.SAIDA_OUTRO_ANDOU
    return C.SAIDA_FEITO


def _falta_terminar(gitdir, projeto, comando):
    dona = S.outra_pasta(gitdir, projeto)
    if dona:  # só o enviar --so chega aqui de outra pasta, e dali não se retoma junção nem lista
        if J.ler(gitdir):
            raise _Recusa(S.uma_pasta_so(dona) + " Há uma junção com o servidor por terminar lá. Nada foi mudado.")
        return False
    estado, parou = J.pendente(gitdir, projeto)
    K.completar_lista(gitdir, projeto, estado["junta"] if estado else "HEAD")
    if parou or not estado:
        return parou
    print(f"não {comando}: falta terminar a junção com o servidor.")
    for linha in J.o_que_falta(gitdir, projeto, estado):
        print(linha)
    return True


def _so_buscar(gitdir, projeto):
    """Só o rastreio fica em dia, e dele se lê o que o outro mandou: a pasta, o ramo e o índice não mudam."""
    if _url(gitdir, projeto) and _busca_main(gitdir, projeto, C.REMOTO) is None:
        print("o servidor não tem o ambiente: nada a buscar")
        return C.SAIDA_RECUSADO
    return C.SAIDA_FEITO


def _receber(gitdir, projeto):
    A.devolver(gitdir, projeto)  # antes de tudo: o que chega é comparado com a pasta, e a lista sai do kit.json
    with A.anotando(gitdir, projeto):
        if _falta_terminar(gitdir, projeto, "recebi"):
            _so_buscar(gitdir, projeto)
            return C.SAIDA_OUTRO_ANDOU
        if not _url(gitdir, projeto):
            print(f"sem remoto: nada a receber. Quem escolhe o remoto é o dev, com `{P.AMBIENTE} remoto <url>` "
                  "num terminal.")
            return C.SAIDA_FEITO
        sha = _busca_main(gitdir, projeto, C.REMOTO)
        if sha is None:
            print("o servidor ainda não tem o main: nada a receber")
            return C.SAIDA_FEITO
        return _chegar(gitdir, projeto, sha)


def _chegar(gitdir, projeto, sha):
    """Leva até a pasta o commit do servidor já buscado: avança ou junta. 0 chegou; 3 falta a pessoa."""
    head = _head(gitdir, projeto)
    if head == sha or (head and _ancestral(gitdir, projeto, sha, head)):
        print("nada a receber")
        return C.SAIDA_FEITO
    if head and not _ancestral(gitdir, projeto, head, sha):
        return _juntar(gitdir, projeto, head, sha, "receber")
    return _trazer(gitdir, projeto, head, sha)


def _trazer(gitdir, projeto, head, sha):
    """Leva o ramo, o índice e a pasta até `sha`, que descende de `head`. 0 trouxe; 3 há coisa da pessoa no caminho."""
    nova, avisos = _conferir_chegada(gitdir, projeto, head, sha)
    if _barrado_por_sujo(gitdir, projeto, head, sha, J.diferencas(gitdir, projeto, head, sha), "receber"):
        return C.SAIDA_OUTRO_ANDOU
    saiu = A.apagados(gitdir, projeto, head, sha, "Quem enviou apagou")  # lido antes de mexer na pasta
    espera = J.comecar(gitdir, projeto, head, sha, sha, avisos=avisos)
    K.aplicar_lista(gitdir, projeto, nova)
    for aviso in saiu + avisos:
        print(aviso)
    if espera:
        J.explicar(gitdir, J.ler(gitdir))
        return C.SAIDA_OUTRO_ANDOU
    print(f"recebido: o ambiente está em {sha[:12]}")
    return C.SAIDA_FEITO


def _desistir(gitdir, projeto):
    estado = J.ler(gitdir)
    if not estado or _head(gitdir, projeto) != estado["nosso"]:
        print("não há junção para desistir")
        return C.SAIDA_FEITO
    guardados = J.desistir(gitdir, projeto, estado)
    print("Desisti da junção: o ambiente voltou ao que você tinha salvo, e o servidor não mudou.")
    J.contar_guardados(guardados)
    return C.SAIDA_FEITO


def _anexar(caminho, linhas):
    if not linhas:
        return
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "a", encoding="utf-8") as f:
        f.write("".join(linha + "\n" for linha in linhas))


def _gravar_aceite(gitdir, achados, motivo):
    impressoes = sorted({V.impressao(a) for a in achados} - V.aceitos(gitdir))
    _anexar(os.path.join(gitdir, C.ARQ_ACEITOS), impressoes)
    _anexar(os.path.join(gitdir, C.ARQ_ESCAPES), [f"{i}\t{motivo}" for i in impressoes])


def _aceitar(gitdir, achados):
    """Pede a confirmação e o motivo, e grava os achados em prumo/aceitos e o motivo em prumo/escapes. Só num
    terminal (o enviar confere antes). Devolve True quando aceitou."""
    print("Achados que o envio aceita, se você confirmar:")
    for achado in achados:
        print("  " + V.linha_do_achado(achado))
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
    _gravar_aceite(gitdir, achados, motivo)
    return True


def _ponte(gitdir, projeto, commit):
    """Os trailers de origem e de integração do commit que vai, sem credencial."""
    msg = _g(gitdir, projeto, "log", "-1", "--format=%B", commit).stdout
    valores = {C.TRAILER_ORIGEM: "", C.TRAILER_INTEGRACAO: ""}
    for linha in msg.splitlines():
        for chave in valores:
            if linha.startswith(chave + ":"):
                valores[chave] = _sem_credencial(linha.split(":", 1)[1].strip())
    return valores


def _sem_o_que_saiu(gitdir, projeto, base, head, aceitar):
    """O commit a enviar quando o que a varredura barra nos commits não enviados já saiu do arquivo: eles viram um só,
    com o conteúdo de agora, sobre o que o servidor tem. Nada do servidor nem do projeto muda, e o ramo anda de uma
    vez. Sem o que refazer, o próprio head; None quando a pessoa não aceitou o que ainda está no arquivo."""
    pai = ["-p", base] if base else []
    trailers = "\n".join(f"{chave}: {valor}" for chave, valor in Ponte.trailers(projeto).items())
    r = _g(gitdir, projeto, "commit-tree", f"{head}^{{tree}}", *pai, "-m", "ambiente: salvar", "-m", trailers)
    if r.returncode:
        raise _Recusa(f"o git não refez os commits não enviados ({_saida(r)})")
    refeito = r.stdout.strip()
    saiu, herdados, restam = V.comparar_com_o_refeito(gitdir, base, head, refeito)
    # o que continua no arquivo recusa como antes; com o --aceitar, o que já saiu não vai junto
    if not saiu or V.caminhos_fora_da_faixa(gitdir, base, refeito) or (restam and not aceitar):
        return head
    if restam and not _aceitar(gitdir, restam):
        return None
    _gravar_aceite(gitdir, herdados, "o mesmo achado, já aceito, nos commits refeitos num só")
    r = _g(gitdir, projeto, "update-ref", REF_MAIN, refeito, head)
    if r.returncode:
        raise _Recusa(f"o git não refez os commits não enviados ({_saida(r)})")
    print("Um commit que ainda não tinha saído trazia um segredo que você já tirou do arquivo. Refiz os commits não "
          "enviados num só, sem ele.")
    return refeito


def _aviso(gitdir, projeto, host, base, head, commits, so):
    """O que sai do servidor vai primeiro, inteiro. Depois, o que vai no envio: o host, os commits, os arquivos, os
    aceitos em vigor, a ponte e, fora do --so (que leva só o pedido), o que ficou sem salvar."""
    for linha in A.apagados(gitdir, projeto, base, head, "Sai do servidor"):
        print(linha)
    arquivos = sorted({a for c in commits for a in V.arquivos_do_commit(gitdir, c)})
    aceitos = sorted(V.aceitos(gitdir))
    ponte = _ponte(gitdir, projeto, head)
    print(f"Vai para {host}: {ui.plural(len(commits), 'commit')}, com {ui.plural(len(arquivos), 'arquivo')}")
    for caminho in arquivos[:LIMITE_LISTA]:
        print("  " + A.legivel(caminho))
    if len(arquivos) > LIMITE_LISTA:
        print(f"  e mais {len(arquivos) - LIMITE_LISTA}")
    if aceitos:
        print("Achados que você já aceitou enviar:")
        for linha in aceitos:
            print("  " + A.aceito_legivel(linha))
    if ponte[C.TRAILER_ORIGEM]:
        print(f"Este é o ambiente do projeto que está em {ponte[C.TRAILER_ORIGEM]}")
    if so:
        return
    visto = A.olhar(gitdir, projeto)  # pela lista de agora: o que saiu dela o salvar já não leva
    n = len(A.por_salvar(visto))
    if n:
        ficaram = ("1 arquivo mudou depois do último salvar e não vai" if n == 1
                   else f"{n} arquivos mudaram depois do último salvar e não vão")
        print(f"{ficaram} agora. Para levar, rode `{P.AMBIENTE} salvar` e envie de novo.")
    A.dizer_do_codigo(gitdir, projeto, visto.do_codigo)


def _avisar_do_codigo(gitdir, projeto):
    """Antes de chamar a equipe: o arquivo do ambiente que ainda está no git do código barraria quem chegar."""
    no_ambiente = set(_g(gitdir, projeto, "ls-tree", "-r", "-z", "--name-only", "HEAD").stdout.split("\0"))
    todos = G.no_git(projeto)
    achados = [c for c in todos if c in no_ambiente]
    if not achados:
        return
    lista = G.resumir(todos, achados)
    linhas = ["", "Antes de chamar a equipe: estes arquivos ainda estão no git do código, e o ambiente à parte "
              "também os guarda:", *("  " + A.legivel(c) for c in lista), "Tire-os de lá (o arquivo fica no disco):",
              "  " + G.comando(lista), "Faça um commit e envie o código, antes de chamar a equipe.",
              "Se não tirar agora, o seu próximo git pull pode parar."]
    for linha in ui.frases_no_terminal(linhas):
        print(linha)


def _convidar(gitdir, projeto, por_terminar):
    """A mensagem pronta para a equipe, uma vez só, no primeiro envio com a instalação pronta; o endereço sai sem
    usuário, senha nem token. por_terminar() diz se o assistente ainda tem o que fazer."""
    marca = os.path.join(gitdir, CONVITE_PENDENTE)
    if not os.path.isfile(marca):
        return
    if por_terminar and por_terminar():
        for linha in ui.frases_no_terminal(["", "Antes de chamar a equipe, termine a instalação com o assistente. "
                                            "A mensagem para a equipe aparece no próximo envio."]):
            print(linha)
        return
    mensagem_da_equipe(gitdir, projeto, "Para a equipe usar o mesmo ambiente:")
    os.remove(marca)


def mensagem_da_equipe(gitdir, projeto, titulo):
    """A mensagem pronta, depois do que ainda está no git do código; o endereço sai sem usuário, senha nem token.
    O enviar a mostra uma vez; o estado, sempre que a instalação está pronta: ela não se perde."""
    _avisar_do_codigo(gitdir, projeto)
    url = _url(gitdir, projeto, push=True)
    linhas = ["", titulo,
              "1. Dê a cada pessoa acesso ao repositório, no site do servidor.",
              "2. Mande a ela a mensagem abaixo (é só copiar):", "",
              "   O ambiente de IA do projeto está num repositório",
              "   à parte. Baixe o código do projeto e abra o",
              "   terminal na pasta dele.",
              "   Se este projeto já tem o prumo aí, rode antes:",
              "     npx @bsdesenv/prumo remover",
              "   Depois rode:",
              "     npx @bsdesenv/prumo instalar",
              '   Escolha "Usar o ambiente da equipe" e cole este',
              "   endereço:",
              "     " + V.endereco_para_equipe(url)]
    for linha in ui.frases_no_terminal(linhas):
        print(linha)


def _antes_de_enviar(gitdir, projeto):
    """O que vale para todo envio, antes de falar com o servidor: nenhuma junção por terminar, o servidor ligado e
    confirmado, e os ganchos repostos. Devolve (código, url, host); com código diferente de 0, não se envia."""
    if _falta_terminar(gitdir, projeto, "enviei"):
        return C.SAIDA_OUTRO_ANDOU, "", ""
    url = _url(gitdir, projeto, push=True)
    if not url:
        linhas = ["recusado: o ambiente ainda não tem servidor, e quem escolhe o servidor é você. Para ligar um:"]
        for linha in ui.frases_no_terminal(linhas + como_criar_o_repositorio(P.NPX)):
            print(P.comando(linha))
        return C.SAIDA_RECUSADO, "", ""
    host = V.host_da_url(url)
    confirmado = V.host_confirmado(gitdir)
    if confirmado is None:
        print(f"recusado: o servidor {host} não está confirmado neste ambiente; confirme com "
              f"`{P.AMBIENTE} remoto <url>` num terminal")
        return C.SAIDA_RECUSADO, "", ""
    if confirmado != host:
        print(f"recusado: o envio iria a {host}, e o confirmado é {confirmado}; confirme de novo com "
              f"`{P.AMBIENTE} remoto <url>`")
        return C.SAIDA_RECUSADO, "", ""
    S.copiar_ganchos(gitdir)  # o ambiente ligado antes deste kit tem a varredura antiga no pre-push
    return C.SAIDA_FEITO, url, host


def _enviar(gitdir, projeto, aceitar):
    if aceitar and not sys.stdin.isatty():
        print("recusado: o --aceitar só vale num terminal; nada foi enviado")
        return C.SAIDA_RECUSADO
    with A.anotando(gitdir, projeto):  # o envio também junta, e quem marca anota a cópia do código
        codigo, url, host = _antes_de_enviar(gitdir, projeto)
        if codigo != C.SAIDA_FEITO:
            return codigo
        for _ in range(TENTATIVAS):
            codigo = _tentar_envio(gitdir, projeto, url, host, aceitar)
            if codigo is not None:
                return codigo
    print(f"não enviei: o servidor mudou a cada tentativa. Rode `{P.AMBIENTE} enviar` de novo daqui a pouco.")
    return C.SAIDA_OUTRO_ANDOU


def _tentar_envio(gitdir, projeto, url, host, aceitar):
    """Uma busca, a junção quando precisa e o push. None: o servidor andou entre a busca e o push."""
    base = _busca_main(gitdir, projeto, url)
    head = _head(gitdir, projeto)
    if head is None:
        print(f"nada a enviar: o ambiente ainda não foi salvo (rode `{P.AMBIENTE} salvar`)")
        return C.SAIDA_FEITO
    if not V.commits_da_faixa(gitdir, base, head):
        print("nada a enviar: o servidor já tem o que está salvo")
        return C.SAIDA_FEITO
    if base and not _ancestral(gitdir, projeto, base, head):
        codigo = _juntar(gitdir, projeto, head, base, "enviar")
        if codigo != C.SAIDA_FEITO:
            return codigo
        head = _head(gitdir, projeto)
    if V.achados_da_faixa(gitdir, base, head) or V.caminhos_fora_da_faixa(gitdir, base, head):
        head = _sem_o_que_saiu(gitdir, projeto, base, head, aceitar)
        if head is None:
            return C.SAIDA_RECUSADO
    return _conferir_e_enviar(gitdir, projeto, host, base, head, aceitar)


def _barrado_pelo_portao(projeto, base, head):
    """O portão dos planos do projeto (frentes.sh planos), de `base` a `head`. True quando ele recusa, com a recusa na
    tela. Sem nada no servidor (`base`) ou sem o portão instalado, não há o que conferir; o que ele não consegue
    responder não prende o envio."""
    fontes = os.path.join(projeto, "spec", "_fontes")
    if not base or not os.path.isfile(os.path.join(fontes, "frentes", "planos.sh")):
        return False
    try:
        r = subprocess.run(["sh", os.path.join(fontes, "frentes.sh"), "planos", "--ambiente", base, head], cwd=projeto,
                           env=_ambiente_limpo(), stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=PRAZO_DO_PORTAO, check=False)
    except (OSError, subprocess.TimeoutExpired):
        r = None
    if r and r.returncode == 1:
        print("recusado: " + r.stderr.strip())
        return True
    if not r or r.returncode:
        print("os planos não foram conferidos: o portão do projeto não respondeu. O envio segue.")
    return False


def _conferir_e_enviar(gitdir, projeto, host, base, head, aceitar=False, so=False):
    """O trecho comum do enviar e do enviar --so: os caminhos, a varredura, o portão dos planos, o aviso e o push de
    `head` em linha reta sobre `base`. None: o servidor andou entre a busca e o push."""
    commits = V.commits_da_faixa(gitdir, base, head)
    fora = V.caminhos_fora_da_faixa(gitdir, base, head)
    for commit, caminho in fora:
        print(f"recusado: {A.legivel(caminho)} no commit {commit[:12]} não pode sair do ambiente "
              "(está fora da lista de caminhos, prumo/caminhos, ou é proibido)")
    if fora:
        return C.SAIDA_RECUSADO
    achados = V.achados_da_faixa(gitdir, base, head)
    if achados and not aceitar:
        for achado in achados:
            print("recusado: " + V.linha_do_achado(achado))
        print(f"Para resolver, tire do arquivo, rode `{P.AMBIENTE} salvar` e depois `{P.AMBIENTE} enviar`. Só se for "
              f"alarme falso, rode `{P.AMBIENTE} enviar --aceitar` num terminal.")
        return C.SAIDA_RECUSADO
    if achados and not _aceitar(gitdir, achados):
        return C.SAIDA_RECUSADO
    if V.achados_da_faixa(gitdir, base, head):
        print("recusado: ainda há achados depois do aceite; nada foi enviado")
        return C.SAIDA_RECUSADO
    if _barrado_pelo_portao(projeto, base, head):
        return C.SAIDA_RECUSADO
    _aviso(gitdir, projeto, host, base, head, commits, so)
    with V.dizendo("Conferindo de novo e enviando ao servidor..."):
        r = _g(gitdir, projeto, "push", "--porcelain", C.REMOTO, f"{head}:{REF_MAIN}")
    saida = _saida(r)
    if r.returncode == 0:
        _g(gitdir, projeto, "update-ref", REF_RASTREIO, head)
        print(f"Enviado: {ui.plural(len(commits), 'commit')} a {host}.")
        if base is None:  # o primeiro envio: o servidor não tinha nada, e a equipe ainda não sabe
            _anexar(os.path.join(gitdir, CONVITE_PENDENTE), [host])
        return C.SAIDA_FEITO
    if "recusado:" in saida:
        print(saida)
        return C.SAIDA_RECUSADO
    if any(sinal in saida for sinal in ("[rejected]", "non-fast-forward", "fetch first", "cannot lock ref")):
        return None
    print(f"o servidor não respondeu ao envio: {saida}")
    return C.SAIDA_SERVIDOR_FORA


class AmbienteTroca:
    """O receber (traz e junta, nunca envia) e o enviar (confere, varre, avisa e manda) do sobreposto ligado."""

    @staticmethod
    def receber(projeto):
        """Devolve o código do contrato: 0, 1, 3 ou 4."""
        return _executar(_receber, projeto, so_na_dona=True)

    @staticmethod
    def buscar(projeto):
        """Só busca o main do servidor. Devolve o código do contrato: 0, 1 ou 4."""
        return _executar(_so_buscar, projeto)

    @staticmethod
    def desistir(projeto):
        """Volta atrás a junção não terminada. Devolve o código do contrato."""
        return _executar(_desistir, projeto, so_na_dona=True)

    @staticmethod
    def enviar(projeto, aceitar=False, por_terminar=None):
        """Devolve o código do contrato. aceitar=True grava os achados aceitos, e só vale num terminal.
        por_terminar() diz se a instalação ainda está com o assistente: a mensagem da equipe espera."""
        def agir(gitdir, real):
            codigo = _enviar(gitdir, real, aceitar)
            if codigo == C.SAIDA_FEITO:
                _convidar(gitdir, real, por_terminar)
            return codigo

        return _executar(agir, projeto, so_na_dona=True)
