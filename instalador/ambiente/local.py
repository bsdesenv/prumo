"""O prumo ambiente no projeto: iniciar, salvar, estado e remoto, sobre o sobreposto que mora fora do git do código.

Só a biblioteca padrão e o pacote ambiente. O git do sobreposto roda com --git-dir e --work-tree, e sem as
variáveis do git do projeto, como no resto do pacote. O enviar, o receber e o clonar moram em outros arquivos.
"""

import contextlib
import json
import os
import subprocess
import sys
import time
import urllib.parse

from instalador import problemas as P
from instalador import destinos as D
from instalador import ui
from instalador.ambiente import indice as IX
from instalador.ambiente import junta as J
from instalador.ambiente import pasta as A
from instalador.ambiente import sobreposto as S
from instalador.ambiente import varredura as V
from instalador.ambiente.vez import vez
from instalador.ambiente.contrato import ContratoAmbiente as C
from instalador.ambiente.pasta import ambiente_limpo as _ambiente_limpo, git as _git, linhas_de as _linhas
from instalador.ambiente.pasta import nomes as _nomes, ou_erro as _ou_erro
from instalador.ambiente.ponte import SHA_RE, TAREFA_RE, Ponte

SUBCOMANDOS = ("iniciar", "salvar", "estado", "remoto")
RESPOSTAS_SIM = ("s", "sim")
SEM_ATALHO = ("o projeto não tem grupo à parte, então não há ambiente: escolha o atalho 4 (Num repositório "
              "à parte) no instalar ou no `atualizar --escolhas`, e rode de novo.")
SEM_LIGACAO = f"o ambiente ainda não foi iniciado: rode `{P.AMBIENTE} iniciar`."
AVISO = ("Enviar para {host} leva o ambiente deste projeto para fora deste computador, com o histórico e o que\n"
         "estiver salvo. Antes de enviar, o prumo procura segredos e os termos da lista (nomes que não podem sair do\n"
         "projeto). Se achar algo, recusa. Quem escolhe o servidor é você. Se o endereço tiver senha ou token, eles\n"
         "não aparecem na tela.")


def _git_do_projeto(real, *args):
    return subprocess.run(["git", "-C", real, *args], env=_ambiente_limpo(), capture_output=True, check=False)


def _txt(r):
    return r.stdout.decode("utf-8", "replace").strip()


def _tem_head(gitdir):
    return os.path.isfile(os.path.join(gitdir, "HEAD"))


def _ligacao(projeto):
    """O git-dir do projeto quando ele existe de verdade; senão, None."""
    gitdir = S.ligado(projeto)
    return gitdir if gitdir and _tem_head(gitdir) else None


def _kit_git(projeto):
    """O bloco git do kit.json, ou {} quando não há kit, não lê ou não tem o bloco."""
    caminho = os.path.join(projeto, S.ARQ_KIT)
    if not os.path.isfile(caminho):
        return {}
    try:
        with open(caminho, encoding="utf-8") as f:
            dados = json.load(f)
    except (OSError, ValueError):
        return {}
    git = dados.get("git") if isinstance(dados, dict) else None
    return git if isinstance(git, dict) else {}


def _destinos(projeto):
    destinos = _kit_git(projeto).get("destinos")
    return destinos if isinstance(destinos, dict) else {}


def _tem_aparte(destinos):
    return any(destinos.get(grupo) == D.APARTE for grupo in D.GRUPOS_PADRAO)


def _trailer(mensagem, chave):
    """O valor do último trailer `chave:` da mensagem, ou ""."""
    valor = ""
    for linha in mensagem.splitlines():
        if linha.startswith(chave + ":"):
            valor = linha[len(chave) + 1:].strip()
    return valor


def _existe_no_codigo(real, sha):
    return _git_do_projeto(real, "cat-file", "-e", sha + "^{commit}").returncode == 0


def _salvar(real, gitdir, planos_aparte, da_pasta=()):
    Ponte.publicar_mapa(real, planos_aparte)
    IX.por_no_indice(gitdir, real, da_pasta)
    if not IX.ha_no_indice(gitdir, real):
        print("salvar: nada novo para salvar")
        return C.SAIDA_FEITO
    IX.commit(gitdir, real, Ponte.trailers(real))
    print("salvar: commit feito no ambiente")
    return C.SAIDA_FEITO


def _concluir(real, gitdir, juncao, da_pasta=()):
    """O salvar com a junção esperando: recusa enquanto houver marca, ou com o marcado fora da pasta ou em cima de outra
    cópia do git do código; sem isso, salva e fecha a junção."""
    if J.marcas(gitdir, real, juncao) or J.ausentes(real, juncao):
        print("salvar: não salvei.")
        for linha in J.o_que_falta(gitdir, real, juncao):
            print(linha)
        return C.SAIDA_RECUSADO
    trocados = [c for c in A.marcados_em_outra_copia(gitdir, real, juncao["marcados"]) if c not in da_pasta]
    if trocados:
        print("salvar: não salvei. Neste branch do código, o que estava marcado na junção pode ter sido trocado pela "
              "cópia que o git do código guarda:")
        A.listar([A.legivel(c) for c in trocados])
        print(f"Volte ao seu branch e rode `{P.AMBIENTE} salvar`: o que sair da pasta na volta volta com as marcas. Se "
              f"o seu branch também guarda essa cópia, rode `{P.AMBIENTE} receber --desistir`, e depois "
              f"`{P.AMBIENTE} receber`.")
        print("Se a versão certa é a da pasta:")
        print("  " + A.para_a_pasta(trocados))
        return C.SAIDA_RECUSADO
    Ponte.publicar_mapa(real, _destinos(real).get("planos") == D.APARTE)
    IX.por_no_indice(gitdir, real, da_pasta)
    J.concluir(gitdir, real, juncao)
    print(f"salvar: junção terminada. Para levar ao servidor, rode `{P.AMBIENTE} enviar`.")
    return C.SAIDA_FEITO


def _salvar_kit(real, gitdir):
    """Salva no ambiente o kit.json que o remoto regravou, para o enviar levar o servidor escrito. Com a spec
    no git do projeto ele não é do ambiente. Se o commit não sair, o servidor segue ligado e o enviar avisa.
    Com a junção esperando, um commit só dele a perderia."""
    if J.ler(gitdir):
        return
    try:
        if os.fsencode(S.ARQ_KIT) in A.olhar(gitdir, real).mudados:
            IX.commit(gitdir, real, Ponte.trailers(real), S.ARQ_KIT)
    except S.ErroSobreposto:
        pass


def _completar_lista(gitdir, projeto, juncao):
    """A lista que a chegada aumentou e não chegou a aplicar."""
    from instalador.ambiente import clonar  # aqui dentro: o clonar carrega o instalador, que carrega este módulo

    clonar.completar_lista(gitdir, projeto, juncao["junta"] if juncao else "HEAD")


def _apagar_marcado(real, gitdir, juncao, nomes):
    """O `--apagar` do que a junção marcou: sai da pasta e do índice, e fica resolvido como apagado. Sem outro por
    resolver, a junção termina como no salvar."""
    alvos = [os.fsencode(c) for c in nomes]
    if A.marcados_em_outra_copia(gitdir, real, nomes):
        print("não apaguei nada: neste branch do código, a pasta pode ter a cópia que o git do código guarda. Volte ao "
              "seu branch e rode de novo.")
        return C.SAIDA_RECUSADO
    A.apagar(gitdir, real, alvos)
    J.resolver_apagando(gitdir, juncao, nomes)  # só depois: parado antes, o salvar não a fecha sem o arquivo
    print(ui.plural(len(alvos), "arquivo saiu", "arquivos saíram") + " da pasta, e a junção o conta como apagado:")
    A.listar([A.legivel(c) for c in alvos])
    A.devolver(gitdir, real)
    _completar_lista(gitdir, real, juncao)
    if J.marcas(gitdir, real, juncao) or J.ausentes(real, juncao):
        print("A junção continua por terminar.")
        for linha in J.o_que_falta(gitdir, real, juncao):
            print(linha)
        return C.SAIDA_FEITO
    return _concluir(real, gitdir, juncao)


def _apagar(real, gitdir, pedidos, esperou):
    """O `salvar --apagar`: um commit só com a saída dos caminhos pedidos, e então o índice e a pasta. Com uma junção
    por terminar, só sai o que ela marcou, e para quem já a viu."""
    juncao = J.ler(gitdir)
    if juncao and juncao["aplicada"] and not juncao.get("desistindo"):
        juncao = J.pendente(gitdir, real)[0]  # a que terminou antes de a anotação sair é esquecida aqui
    if juncao:
        nomes = sorted({A.relativo(real, p) for p in pedidos})
        if esperou or not juncao["aplicada"] or juncao.get("desistindo") or not set(nomes) <= set(juncao["marcados"]):
            print(f"não apaguei nada: há uma junção com o servidor por terminar. Termine-a com `{P.AMBIENTE} salvar`. "
                  f"Antes disso, só dá para apagar um arquivo que ela marcou: `{P.AMBIENTE} salvar --apagar <arquivo>`.")
            return C.SAIDA_RECUSADO
        return _apagar_marcado(real, gitdir, juncao, nomes)
    alvos, recusas = A.a_apagar(gitdir, real, pedidos)
    if recusas:
        print("não apaguei nada:")
        A.listar(recusas)
        print(f"O que está no ambiente e mudou, salve antes, com `{P.AMBIENTE} salvar`: a cópia fica no histórico.")
        return C.SAIDA_RECUSADO
    # num índice à parte, a partir do último commit: nada do que mais está pendente vai junto
    indice = os.path.join(gitdir, "prumo", "indice-apagar")
    try:
        _ou_erro(_git(gitdir, real, "read-tree", "HEAD", indice=indice), "não deu para ler o ambiente")
        A.tirar_do_indice(gitdir, real, alvos, indice)
        IX.commit(gitdir, real, Ponte.trailers(real), indice=indice)
    finally:
        with contextlib.suppress(FileNotFoundError):
            os.remove(indice)
    A.apagar(gitdir, real, alvos)
    print(ui.plural(len(alvos), "arquivo saiu", "arquivos saíram") + " da pasta e do ambiente:")
    A.listar([A.legivel(c) for c in alvos])
    print(f"Para levar ao servidor, rode `{P.AMBIENTE} enviar`.")
    return C.SAIDA_FEITO


def iniciar(projeto):
    gitdir = S.ligado(projeto)
    if gitdir:  # antes dos destinos: o kit.json pode ser um dos que sumiram
        # antes também de olhar se o repositório existe: da worktree, criar outro trocaria a ligação de todas as pastas
        S.recusar_outra_pasta(gitdir, projeto, so_worktree=True)
    if gitdir and _tem_head(gitdir):
        with vez(gitdir, projeto):
            A.devolver(gitdir, projeto)
    destinos = _destinos(projeto)
    if not _tem_aparte(destinos):
        print(SEM_ATALHO)
        return C.SAIDA_RECUSADO
    gitdir = S.criar(projeto, destinos)
    print(f"iniciar: ambiente em {gitdir}")
    with vez(gitdir, projeto), A.anotando(gitdir, projeto):
        juncao, parou = J.pendente(gitdir, projeto)
        _completar_lista(gitdir, projeto, juncao)
        if parou:
            return C.SAIDA_OUTRO_ANDOU
        if juncao:
            return _concluir(projeto, gitdir, juncao)
        return _salvar(projeto, gitdir, destinos.get("planos") == D.APARTE)


def salvar(projeto, apagar=(), da_pasta=()):
    gitdir = _ligacao(projeto)
    if not gitdir:
        if not _tem_aparte(_destinos(projeto)):
            print(SEM_ATALHO)
        else:
            print(SEM_LIGACAO)
        return C.SAIDA_RECUSADO
    S.recusar_outra_pasta(gitdir, projeto)
    with vez(gitdir, projeto) as esperou, A.anotando(gitdir, projeto):
        if apagar:
            return _apagar(projeto, gitdir, apagar, esperou)
        A.devolver(gitdir, projeto)
        if da_pasta:
            da_pasta, recusas = A.da_pasta(gitdir, projeto, da_pasta)
            if recusas:
                print("não salvei:")
                A.listar(recusas)
                return C.SAIDA_RECUSADO
        # antes dos destinos: o kit.json pode ser um dos arquivos marcados, e então não lê
        juncao, parou = J.pendente(gitdir, projeto)
        _completar_lista(gitdir, projeto, juncao)
        if parou:
            return C.SAIDA_OUTRO_ANDOU
        if juncao and esperou:
            # este salvar foi pedido antes de a junção parar: quem a fecha é um salvar de quem já a viu
            print("salvar: não salvei, porque o comando que terminou agora deixou uma junção com o servidor para você "
                  "olhar.")
            for linha in J.o_que_falta(gitdir, projeto, juncao):
                print(linha)
            return C.SAIDA_OUTRO_ANDOU
        if juncao:
            return _concluir(projeto, gitdir, juncao, da_pasta)
        destinos = _destinos(projeto)
        if not _tem_aparte(destinos):
            print(SEM_ATALHO)
            return C.SAIDA_RECUSADO
        return _salvar(projeto, gitdir, destinos.get("planos") == D.APARTE, da_pasta)


def _estado_remoto(real, gitdir, alertas, por_terminar):
    """Mostra o servidor do envio, e alerta quando ele não é o confirmado. Devolve (há servidor, está confirmado,
    dá para chamar a equipe). Sem dar, o endereço sai numa linha; dando, vai dentro da mensagem, no fim."""
    r = _git(gitdir, real, "remote", "get-url", "--push", C.REMOTO)
    if r.returncode:
        print("Servidor: nenhum, o ambiente está só neste computador.")
        return False, False, False
    host = V.host_da_url(_txt(r))
    confirmado = V.host_confirmado(gitdir) == host
    print(f"Servidor: {host}, " + ("confirmado por você." if confirmado else "ainda não confirmado por você."))
    chamar = confirmado and por_terminar is not None and not por_terminar()
    if not chamar:
        print(f"Endereço para a equipe: {V.endereco_para_equipe(_txt(r))}")
    if confirmado:
        return True, True, chamar
    alertas.append(f"o remoto {host} não está confirmado: o enviar recusa. Confirme com "
                   f"`{P.AMBIENTE} remoto <url>` num terminal")
    return True, False, False


def _data_da_busca(gitdir):
    caminho = os.path.join(gitdir, "FETCH_HEAD")
    if not os.path.isfile(caminho):
        return "sem data"
    return time.strftime("%d/%m/%Y %H:%M", time.localtime(os.path.getmtime(caminho)))


def _estado_sincronia(real, gitdir, tem_remoto):
    """O que o servidor tem e não chegou aqui, e o que não foi enviado, pela última busca.
    Devolve os commits não enviados, ou None sem busca."""
    if not tem_remoto:
        print("Última busca no servidor: não há servidor.")
        print("Commits salvos que não foram enviados: não há servidor para enviar.")
        return None
    ref = f"refs/remotes/{C.REMOTO}/{C.RAMO}"
    r = _git(gitdir, real, "rev-list", "--left-right", "--count", f"refs/heads/{C.RAMO}...{ref}")
    if r.returncode:
        print("Última busca no servidor: nenhuma ainda.")
        print("Commits salvos que não foram enviados: não dá para saber antes da primeira busca.")
        return None
    a_frente, atras = (int(n) for n in _txt(r).split())
    print(f"Última busca no servidor ({_data_da_busca(gitdir)}): "
          f"{atras} commit(s) do servidor ainda não chegaram aqui.")
    print(f"Commits salvos que não foram enviados: {a_frente}.")
    return a_frente


def _estado_arquivos(real, gitdir, dona):
    """Os arquivos do ambiente que ainda não foram salvos, à parte os salvos que sumiram da pasta e os que ficam de
    fora. `dona` é a outra pasta do ambiente, ou None: só a pasta dona os traz de volta com o receber. Devolve quantos
    são os por salvar e os sumidos."""
    visto = A.olhar(gitdir, real)
    sujos = A.por_salvar(visto)
    novos = set(visto.novos)
    if visto.preparados:  # o que já está no índice e nunca foi num commit também é novo
        novos.update(_nomes(_git(gitdir, real, "diff", "--cached", "--name-only", "--diff-filter=A", "-z")))
    n_novos = len(novos.intersection(sujos))
    print(f"Mudanças que ainda não foram salvas: {len(sujos)} "
          f"({n_novos} novo(s), {len(sujos) - n_novos} mudado(s) ou apagado(s)).")
    A.listar([A.legivel(n) for n in sujos])
    if visto.sumidos:
        frase = "" if dona else " O receber os traz de volta."
        print(f"Arquivos salvos que não estão na pasta: {len(visto.sumidos)}.{frase}")
        A.listar([A.legivel(c) for c in visto.sumidos])
    IX.dizer_repositorios(visto.dentro)
    A.dizer_do_codigo(visto.do_codigo)
    return len(sujos), len(visto.sumidos)


def por_enviar(projeto):
    """(há arquivo do ambiente sem salvar, há commit salvo que o servidor não tem), pela última busca. Sem ligação,
    nenhum dos dois."""
    real = os.path.realpath(projeto)
    gitdir = _ligacao(real)
    if not gitdir:
        return False, False
    visto = A.olhar(gitdir, real)  # o repositório de dentro o salvar não leva
    r = _git(gitdir, real, "rev-list", "--count", "HEAD", "--not", "--remotes")
    return bool(A.por_salvar(visto)), r.returncode == 0 and _txt(r) != "0"


def _mapa_do_ambiente(real):
    """As linhas (tarefa, sha) do docs/plans/mapa-tarefas.tsv da árvore do projeto."""
    pares = []
    for linha in _linhas(os.path.join(real, C.MAPA_TAREFAS)):
        partes = linha.split("\t")
        if len(partes) == 2 and TAREFA_RE.fullmatch(partes[0]) and SHA_RE.fullmatch(partes[1]):
            pares.append((partes[0], partes[1]))
    return pares


def _alertas_do_ambiente(real, gitdir, dona):
    """Os alertas que não dependem do remoto: hooksPath global, a ponte, o mapa, a pasta (a única ou a movida) e o
    resumo. `dona` é a outra pasta do ambiente, calculada uma vez pelo estado."""
    alertas = []
    hooks = _txt(_git_do_projeto(real, "config", "--global", "--get", "core.hooksPath"))
    if hooks:
        alertas.append(f"core.hooksPath global ligado ({hooks}): o git sem o comando roda os ganchos dali, e "
                       "o ambiente não os vê. O salvar e o enviar usam os ganchos do repositório do ambiente")
    dono = _txt(_git(gitdir, real, "config", "--get", C.CHAVE_PROJETO))
    if dona:
        alertas.append(S.uma_pasta_so(dona))
    elif dono and dono != real:
        alertas.append(f"o projeto mudou de pasta: o ambiente ainda aponta para {dono}. Rode "
                       f"`{P.AMBIENTE} iniciar` para religar")
    log = _git(gitdir, real, "log", "-1", "--format=%B")
    sha = _trailer(_txt(log), C.TRAILER_HEAD) if log.returncode == 0 else ""
    if sha and not SHA_RE.fullmatch(sha):
        alertas.append("a ponte do último commit do ambiente não é um sha: a linha citada do plano não é "
                       "conferida")
    elif sha and not _existe_no_codigo(real, sha):
        alertas.append(f"a ponte do último commit aponta para {sha[:7]}, que não existe no código")
    for tarefa, sha_mapa in _mapa_do_ambiente(real):
        if not _existe_no_codigo(real, sha_mapa):
            alertas.append(f"o mapa do ambiente liga {tarefa} a {sha_mapa[:7]}, que não existe no código")
    kit = _kit_git(real)
    if isinstance(kit.get("destinos"), dict):
        try:
            confere = D.resumo_confere(kit["destinos"], D.GRUPOS_PADRAO, V.host_confirmado(gitdir) is not None,
                                       kit.get("resumo"))
        except D.ErroDestinos:
            confere = True
        if not confere:
            alertas.append(f"o git.resumo do kit.json não bate com o ambiente: rode `{P.AMBIENTE} remoto <url>` "
                           "ou o `atualizar --escolhas` para regravar")
    return alertas


def _proximo_passo(sem_salvar, tem_remoto, confirmado, a_frente, sumidos=0):
    """A última linha do estado: o que fazer agora, na ordem do caminho até o servidor."""
    if sumidos:
        return f"rode `{P.AMBIENTE} receber` para trazer de volta o que não está na pasta."
    if sem_salvar:
        return f"rode `{P.AMBIENTE} salvar` para gravar as mudanças."
    if not tem_remoto:
        return f"crie o repositório, que o `{P.AMBIENTE} enviar` explica como, e rode `{P.AMBIENTE} remoto <URL>`."
    if not confirmado:
        return f"confirme o servidor com `{P.AMBIENTE} remoto <URL>`."
    if a_frente is None:
        return f"rode `{P.AMBIENTE} receber` para buscar o que está no servidor."
    if a_frente:
        return f"rode `{P.AMBIENTE} enviar` para levar ao servidor o que está salvo."
    return "nada a fazer, o ambiente está em dia."


def estado(projeto, por_terminar=None):
    """Mostra a ligação, o servidor, o que não foi salvo nem enviado, os termos, os alertas e o próximo passo.
    Sai sempre 0."""
    real = os.path.realpath(projeto)
    gitdir = S.ligado(real)
    if not gitdir:
        print("ligação: este projeto não tem ambiente")
        return C.SAIDA_FEITO
    if not _tem_head(gitdir):
        print(f"O ambiente deste projeto está ligado a um repositório que não existe mais ({gitdir}). "
              f"Rode `{P.AMBIENTE} iniciar` para criá-lo de novo.")
        return C.SAIDA_FEITO
    print(f"ligação: ok, o ambiente deste projeto fica em {gitdir}")
    S.garantir_bytes(gitdir, real)
    S.completar_regra(gitdir)
    alertas = []
    tem_remoto, confirmado, chamar = _estado_remoto(real, gitdir, alertas, por_terminar)
    a_frente = _estado_sincronia(real, gitdir, tem_remoto)
    dona = S.outra_pasta(gitdir, real)
    sem_salvar, sumidos = _estado_arquivos(real, gitdir, dona)
    termos = V.termos_do_projeto(gitdir)
    caminho_termos = os.path.join(gitdir, C.ARQ_TERMOS)
    print(f"Termos proibidos de sair do projeto: {len(termos) or 'nenhum'} (a lista fica em {caminho_termos})")
    if not termos:
        alertas.append("antes de enviar, o prumo procura segredos e os nomes desta lista: clientes, sistemas ou "
                       "pessoas que não podem sair do projeto. A lista está vazia: ponha um termo por "
                       f"linha em {caminho_termos}.")
    aceitos = sorted(V.aceitos(gitdir))
    print("Envios aceitos por você apesar do alerta:" if aceitos
          else "Envios aceitos por você apesar do alerta: nenhum")
    for impressao in aceitos:
        print("  " + A.aceito_legivel(impressao))
    alertas += _alertas_do_ambiente(real, gitdir, dona)
    refeito = os.path.isfile(os.path.join(gitdir, S.ARQ_REFEITO))
    if refeito:
        alertas.append(S.HISTORICO_REFEITO)
    juncao = J.ler(gitdir)
    if juncao:
        alertas.append("junção com o servidor não terminada. " + "\n".join(J.o_que_falta(gitdir, real, juncao)))
    for alerta in alertas:
        print("ALERTA: " + alerta)
    if dona:
        passo = f"use o ambiente pela pasta {dona}: salve, receba e envie por lá."
    elif refeito:
        passo = 'siga "Servidor com o histórico refeito", no alerta acima; até lá, não há o que enviar nem receber.'
    elif not juncao:
        passo = _proximo_passo(sem_salvar, tem_remoto, confirmado, a_frente, sumidos)
    elif juncao["aplicada"]:
        passo = f"termine a junção, com `{P.AMBIENTE} salvar`, ou volte com `{P.AMBIENTE} receber --desistir`."
    else:
        passo = f"rode `{P.AMBIENTE} receber` para terminar o que parou no meio."
    print("Próximo passo: " + passo)
    if chamar:
        from instalador.ambiente import troca  # aqui dentro: a troca carrega o clonar, que carrega este módulo

        troca.mensagem_da_equipe(gitdir, real, "Para chamar alguém da equipe:")
    return C.SAIDA_FEITO


def _sem_host(url):
    """A URL com `://` (que não seja file://) e sem host. host_da_url devolve 'local' para ela, como para o caminho."""
    if "://" not in url or url.lower().startswith("file://"):
        return False
    try:
        return not urllib.parse.urlsplit(url).hostname
    except ValueError:
        return True


def _host_de_remoto(url, host):
    """A URL vazia ou sem host recusa. Caminho local e file:// valem como qualquer host, com o nome 'local'."""
    if not url or _sem_host(url):
        return False
    return bool(host) and host[0] not in "/.~$" and not any(c in host for c in " \t@")


def _resposta(pergunta):
    try:
        return input(pergunta).strip().lower()
    except EOFError:
        return ""


def _apagar_rastreio(real, gitdir):
    r = _git(gitdir, real, "for-each-ref", "--format=%(refname)", f"refs/remotes/{C.REMOTO}/")
    for ref in _txt(r).split():
        _git(gitdir, real, "update-ref", "-d", ref)


def _aplicar_remoto(real, gitdir, url, host):
    atual = _git(gitdir, real, "remote", "get-url", C.REMOTO)
    if atual.returncode == 0:
        if _txt(atual) != url:
            _apagar_rastreio(real, gitdir)
            if os.path.isfile(os.path.join(gitdir, S.ARQ_REFEITO)):
                os.remove(os.path.join(gitdir, S.ARQ_REFEITO))
            _ou_erro(_git(gitdir, real, "remote", "set-url", C.REMOTO, url), "não deu para trocar o remoto")
    else:
        _ou_erro(_git(gitdir, real, "remote", "add", C.REMOTO, url), "não deu para pôr o remoto")
    caminho = os.path.join(gitdir, C.ARQ_REMOTO_CONFIRMADO)
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        f.write(host + "\n")
    os.replace(caminho + ".tmp", caminho)


def remoto(projeto, url):
    """Escolhe o servidor do ambiente, com aviso e confirmação num terminal. Sem terminal, recusa e não grava."""
    real = os.path.realpath(projeto)
    gitdir = _ligacao(real)
    if not gitdir:
        print(SEM_LIGACAO)
        return C.SAIDA_RECUSADO
    S.recusar_outra_pasta(gitdir, real)
    url = (url or "").strip()
    host = V.host_da_url(url)
    if not _host_de_remoto(url, host):
        print(f"uso: `{P.AMBIENTE} remoto <url>`, com uma URL de servidor com host, um caminho local ou file://")
        return C.SAIDA_USO
    if not sys.stdin.isatty():
        print(f"sem terminal: quem escolhe o remoto é o dev, com `{P.AMBIENTE} remoto <url>` num terminal. "
              "Nada foi gravado.")
        return C.SAIDA_RECUSADO
    aviso = AVISO.format(host=host)
    if sys.stdout.isatty():  # no terminal quebra entre palavras; em pipe sai como está
        aviso = "\n".join(ui.envolver(" ".join(aviso.split()), largura=ui.largura()))
    print(aviso)
    if _resposta(f"Ligar o ambiente ao servidor {host}? [s/N] ") not in RESPOSTAS_SIM:
        print("Nada foi gravado: o servidor não foi ligado.")
        return C.SAIDA_RECUSADO
    with vez(gitdir, real):
        _aplicar_remoto(real, gitdir, url, host)
        if S.gravar_resumo(real, renomear=True):
            _salvar_kit(real, gitdir)
    print(f"Servidor ligado: {host}. Nada foi enviado ainda: para levar, rode `{P.AMBIENTE} enviar`.")
    return C.SAIDA_FEITO


def main(argv, projeto=None, por_terminar=None):
    """O despacho dos quatro subcomandos deste módulo; argv são os argumentos depois de `prumo ambiente`."""
    real = os.path.realpath(projeto or os.getcwd())
    cmd, resto = (argv[0], argv[1:]) if argv else ("", [])
    try:
        if cmd == "iniciar" and not resto:
            return iniciar(real)
        if cmd == "salvar" and not resto:
            return salvar(real)
        if cmd == "salvar" and resto[0] == "--apagar" and len(resto) > 1:
            return salvar(real, apagar=resto[1:])
        if cmd == "salvar" and resto[0] == "--da-pasta" and len(resto) > 1:
            return salvar(real, da_pasta=resto[1:])
        if cmd == "estado" and not resto:
            return estado(real, por_terminar=por_terminar)
        if cmd == "remoto" and len(resto) == 1:
            return remoto(real, resto[0])
    except (S.ErroSobreposto, D.ErroDestinos, OSError) as erro:
        print(f"recusado: {erro}")
        return C.SAIDA_RECUSADO
    print(f"uso: {P.AMBIENTE} iniciar | salvar [--apagar <caminho>... | --da-pasta <caminho>...] | estado | "
          "remoto <url>")
    return C.SAIDA_USO
