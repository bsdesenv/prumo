"""Usar o ambiente da equipe: quem entra num projeto que outra pessoa começou cola o endereço e recebe o ambiente.

entrar() roda a escolha inteira da entrada "Como você quer instalar?": a pergunta do endereço, o clonar do
prumo ambiente (o mesmo do comando, sem cópia), a trava quando o ambiente chega sem essa resposta e o fim. Só
sai por Encerrar, com o código, ou por terminal.Voltar, da pergunta do endereço. As perguntas de usuário, senha
e confirmação que o git e o ssh fazem saem direto no terminal: nada se desenha por cima enquanto eles rodam, e o
aviso do que responder sai antes.
"""
import codecs
import contextlib
import io
import os
import re

from instalador import acoes, git, passos, perguntas, problemas, respostas, terminal, ui
from instalador.ambiente import clonar as K
from instalador.ambiente.contrato import ContratoAmbiente as C
from instalador.ambiente.local import salvar
from instalador.ambiente.varredura import endereco_colado, endereco_para_equipe
from instalador.tela import abrir, fim

TITULO = "Qual é o endereço do ambiente da equipe?"
AJUDA = ["É o endereço que quem começou o projeto mandou.",
         "Exemplo: https://github.com/equipe/projeto-ambiente.git"]
RODAPE = "cole e dê enter · esc cancelar · ← voltar"
VAZIO = "Cole o endereço, ou aperte Esc para cancelar."
BUSCANDO = "Buscando o ambiente da equipe..."
ESPERA_DA_CHAVE = "No GitHub e no GitLab, a senha que ele pede é uma chave de acesso (token), não a do site."
ESPERA = ("Se o git pedir usuário ou senha, responda aqui mesmo, ou na janela que abrir.",
          "Se aparecer uma pergunta em inglês com yes/no, ela quer saber se você confia no servidor: escreva yes.",
          "Pode demorar um pouco. Para desistir, aperte Ctrl+C.")
NAO_TROUXE = "Não consegui trazer o ambiente desse endereço."
CONFIRA = ("Confira se o endereço está inteiro, se você já tem acesso ao repositório e se a internet está "
           "funcionando.")
NAO_E_AMBIENTE = ("Esse endereço respondeu, mas não tem um ambiente do prumo.",
                  "Confira o endereço com quem começou o projeto, e se essa pessoa já enviou o ambiente.")
OUTRO_PROJETO = ("Esse endereço guarda o ambiente de outro projeto.",
                 "Peça o endereço certo a quem começou o projeto.")
SEM_ACESSO = ("O servidor não aceitou o seu acesso.",
              "Confira se quem criou o repositório já liberou o seu usuário.",
              "No GitHub e no GitLab, a senha do site não serve aqui: use uma chave de acesso (token), criada nas "
              "configurações da sua conta.")
SEM_CHAVE = ("Este endereço usa uma chave ssh.",
             "Cadastre a sua no site do servidor, ou peça o endereço que começa com https.")
SINAIS_DE_ACESSO = ("authentication failed", "permission denied", "could not read username", "could not read password",
                    "password authentication", "invalid username or password", "access denied",
                    "terminal prompts disabled", "returned error: 401", "returned error: 403")
DIFEREM = "Estes arquivos daqui são diferentes dos da equipe, ou só existem aqui:"
ESCOLHAS_DOS_MEUS = [{"valor": "guardar", "rotulo": "Guardar os meus e usar os da equipe",
                      "dica": "os seus vão para uma pasta fora do projeto"},
                     {"valor": "cancelar", "rotulo": "Cancelar", "dica": "nada muda"}]
DE_NOVO = "Nada foi mudado. Cole o endereço de novo, ou aperte Esc para cancelar."
NADA_MUDOU = "Nada foi mudado no projeto. Depois de resolver, rode de novo:"
SEM_GIT = ("Esta pasta não é a pasta principal de um projeto com git.",
           "Baixe o código do projeto pelo git, abra o terminal na pasta principal dele e rode de novo:")
FALTA_O_ASSISTENTE = "O ambiente da equipe não tem o %s. Para incluir, rode:"
FALTA_UM_PASSO = "Falta um passo para usar %s: rode"
DEPOIS_DO_PASSO = "e depois abra %s nesta pasta."
PRONTO = "Pronto: o ambiente da equipe está neste projeto."
PRIMEIRA_TAREFA = "Abra %s nesta pasta e peça a primeira tarefa."
COMBINE = ("A instalação ainda não terminou no ambiente da equipe. Antes de continuar, combine com a equipe quem "
           "faz essa parte.")
NO_ASSISTENTE = {"claude": "o Claude Code", "opencode": "o OpenCode"}


class Encerrar(Exception):
    """A escolha terminou, bem ou mal: o instalar sai com o código, sem seguir a instalação de sempre."""

    def __init__(self, codigo):
        super().__init__(codigo)
        self.codigo = codigo


def _frase(texto, marca="", pintar=str):
    """Uma frase na corda, quebrada na largura; a marca vai no primeiro pedaço."""
    recuo = len(ui.sem_ansi(marca))
    for n, pedaco in enumerate(ui.envolver(texto, largura=max(20, ui.largura() - ui.RECUO - recuo))):
        print(ui.trilho((marca if n == 0 else " " * recuo) + pintar(pedaco)))


def _comando(comando):
    print(ui.trilho("  " + ui.acento(problemas.comando(comando))))


def _escondido(texto):
    """O que o campo mostra: usuário e senha de um endereço nunca aparecem."""
    return re.sub(r"://[^/\s]*@", "://***@", texto)


def _quadro(texto, aviso, ajuda, largura, saida):
    """O bloco da pergunta do endereço. O endereço longo quebra em pedaços: a conta das linhas não erra."""
    linhas = terminal._titulo(TITULO, largura, saida)
    for frase in ajuda:
        linhas += terminal._prosa(frase, largura, ui.fraco, saida)
    cabe = max(10, largura - len(terminal._CORDA) - 2)
    campo = _escondido(texto) + "▏"
    for n in range(0, len(campo), cabe):
        linhas.append(ui.trilho(("› " if n == 0 else "  ") + campo[n:n + cabe], saida, saida))
    linhas.append(ui.trilho("", saida, saida))
    return linhas + terminal._prosa(aviso or RODAPE, largura, ui.aviso if aviso else ui.fraco, saida)


def _perguntar_endereco(ajuda, entrada, saida):
    """O campo de texto: Enter traz, ← e o Backspace no campo vazio voltam, Esc e Ctrl+C cancelam. O que se
    cola chega numa leitura só, e o quadro se desenha depois dela inteira."""
    largura = ui.largura(saida) - 1
    texto, aviso = "", ""
    decodificar = codecs.getincrementaldecoder("utf-8")("ignore")
    with terminal._Tela(entrada, saida) as tela:
        tela.desenhar(_quadro(texto, aviso, ajuda, largura, saida))
        while True:
            dado = os.read(tela.fd, 4096).replace(b"\x1b[200~", b"").replace(b"\x1b[201~", b"")
            if dado in (b"", b"\x1b", b"\x1b\x1b"):  # vazio: o terminal fechou
                raise KeyboardInterrupt
            if dado in (b"\x1b[D", b"\x1bOD") or (dado in (b"\x7f", b"\x08") and not texto):
                tela.limpar()
                raise terminal.Voltar()
            if dado.startswith(b"\x1b"):
                continue
            aviso = ""
            for c in decodificar.decode(dado):
                if c == "\x03":
                    raise KeyboardInterrupt
                if c in "\x7f\x08":
                    texto = texto[:-1]
                elif c in "\r\n":
                    url = endereco_colado(texto)
                    if url:
                        tela.fim(ui.passo_feito("Endereço", endereco_para_equipe(url), saida, saida))
                        return url
                    aviso = VAZIO
                elif c.isprintable():
                    texto += c
            tela.desenhar(_quadro(texto, aviso, ajuda, largura, saida))


def _perguntar_dos_meus(entrada, saida):
    """O guardar do clonar: mostra os arquivos diferentes e pergunta. Cancelar desfaz tudo, como o Esc."""
    def perguntar(caminhos):
        lista = caminhos[:K.LISTADOS]
        if len(caminhos) > K.LISTADOS:
            lista.append("e mais %d" % (len(caminhos) - K.LISTADOS))
        if terminal.selecionar(DIFEREM, ESCOLHAS_DOS_MEUS, 0, entrada, saida, ajuda=lista,
                               rotulo_feito="Os seus arquivos") != "guardar":
            raise KeyboardInterrupt
    return perguntar


def _por_https(url):
    return url.lower().startswith(("http://", "https://"))


def _trazer(proj, url, guardar):
    """O clonar, com o aviso antes. Devolve (código, o que ele disse, a recusa dele)."""
    print(ui.trilho(ui.acento("◒") + " " + BUSCANDO))
    for frase in (ESPERA[0], *((ESPERA_DA_CHAVE,) if _por_https(url) else ()), *ESPERA[1:]):
        _frase(frase, "  ", ui.fraco)
    disse, recusa = io.StringIO(), io.StringIO()
    print(end="", flush=True)
    codigo = K.clonar(proj, url, disse, recusa, guardar)
    return codigo, disse.getvalue().splitlines(), recusa.getvalue().strip()


def _recusar(codigo, recusa, url):
    """Diz o que houve. True quando vale pedir o endereço de novo; False quando o que falta é no projeto."""
    errado = ui.erro("✗") + " "
    if codigo == C.SAIDA_RECUSADO and K.OUTRO_PROJETO in recusa:
        frases = OUTRO_PROJETO
    elif codigo == C.SAIDA_RECUSADO and K.NAO_E_AMBIENTE in recusa:
        frases = NAO_E_AMBIENTE
    elif codigo == C.SAIDA_SERVIDOR_FORA and "permission denied (publickey" in recusa.lower():
        frases = SEM_CHAVE
    elif codigo == C.SAIDA_SERVIDOR_FORA and any(sinal in recusa.lower() for sinal in SINAIS_DE_ACESSO):
        frases = SEM_ACESSO if _por_https(url) else SEM_ACESSO[:2]  # a chave de acesso é do endereço https
    elif codigo in (C.SAIDA_SERVIDOR_FORA, C.SAIDA_USO):
        frases = (NAO_TROUXE, CONFIRA)
    else:  # a recusa do clonar, como ele a dá: a lista de arquivos fica com uma linha por arquivo
        for n, linha in enumerate(recusa.replace("recusado: ", "", 1).splitlines()):
            if linha.startswith("  "):
                print(ui.trilho(linha))
            else:
                _frase(linha[:1].upper() + linha[1:], errado if n == 0 else "  ")
        if K.NO_GIT not in recusa:  # essa já diz o que fazer e como rodar de novo
            _frase(NADA_MUDOU)
            _comando(problemas.NPX + " instalar")
        return False
    _frase(frases[0], errado)
    for frase in frases[1:]:
        _frase(frase, "  ")
    # a primeira linha do git que não é aviso diz a causa; só quando o endereço não levava usuário nem senha
    do_git = [linha.strip() for linha in recusa.split("o servidor não respondeu: ")[-1].splitlines()]
    primeira = next((linha for linha in do_git if linha and not linha.lower().startswith("warning:")), "")
    if codigo == C.SAIDA_SERVIDOR_FORA and primeira and endereco_para_equipe(url) == url:
        _frase("O git respondeu: " + primeira.replace("<url>", url), "  ", ui.fraco)
    return True


def _mostrar_o_que_veio(disse):
    for linha in disse:
        if "Sem resposta sobre a trava" in linha:  # a pergunta vem a seguir, ou o "Falta você"
            continue
        if linha.startswith("aviso: "):
            _frase(linha[len("aviso: "):], ui.aviso("!") + " ")
        else:
            _frase(linha, ui.ok("✓") + " ")


def _perguntar_trava(kit, proj, entrada, saida):
    """O ambiente chegou sem a resposta da trava de commit: a mesma pergunta do instalar. A resposta vai ao
    kit.json, já salva no repositório do ambiente, e a trava se liga neste computador."""
    gravado = respostas.ler_kit_json(proj).get("git")
    if isinstance((gravado or {}).get("trava"), bool) or not respostas.trava_livre(proj):
        return
    try:
        valor = perguntas.perguntar([respostas.item("trava", "simnao", None, True)], entrada, saida).get("trava")
    except KeyboardInterrupt:  # o ambiente já está no projeto: cancelar aqui é deixar para depois
        return
    if valor is None:
        return
    ctx = {"kit": kit, "proj": proj, "git": respostas.raiz_git(proj), "respostas": {"valor": {"trava": valor}}}
    feito = acoes.executar([{"tipo": "kitjson", "dados": {"git": {"trava": valor}}}]
                           + git.planejar(ctx, "trava")[0], proj)
    for falhou in feito["falhou"]:
        _frase(falhou["motivo"], ui.erro("✗") + " ")
    with contextlib.redirect_stdout(io.StringIO()):  # a ligação acabou de ser feita: não há recusa a mostrar
        salvar(proj)


def _incluir(runtimes, da_equipe):
    """A linha de cada assistente que a pessoa marcou e o ambiente da equipe não tem, com o comando."""
    faltam = [r for r in runtimes or () if da_equipe and r not in da_equipe]
    if not faltam:
        return
    print(ui.trilho())
    _frase(FALTA_O_ASSISTENTE % " nem o ".join(abrir.NOMES[r] for r in faltam), ui.aviso("!") + " ")
    todos = [r for r in respostas.RUNTIMES if r in faltam or r in da_equipe]
    _comando(problemas.NPX + " instalar --runtimes " + ",".join(todos))


def _sem_o_meu(kit, resultado, runtimes, da_equipe, por_fazer):
    """O ambiente não tem nenhum assistente da pessoa: o fim é o passo que falta, sem o "Pronto"."""
    nomes = " e ".join(NO_ASSISTENTE[r] for r in runtimes)
    print(ui.trilho())
    print(fim.feito(resultado, 0.0, True))
    print(ui.trilho())
    _frase(FALTA_UM_PASSO % nomes, ui.aviso("!") + " ")
    todos = [r for r in respostas.RUNTIMES if r in runtimes or r in da_equipe]
    _comando(problemas.NPX + " instalar --runtimes " + ",".join(todos))
    _frase(DEPOIS_DO_PASSO % nomes, "  ")
    if por_fazer:
        _frase(COMBINE, ui.aviso("!") + " ")
    print(ui.trilho())
    print(ui.trilho(fim.rodape(kit)))


def _fechar(kit, proj, runtimes, conferir):
    """O fim: pronto, é abrir o assistente e pedir a tarefa; com parte do assistente por fazer, o fim de
    sempre, com o combinado. O que é só deste computador (a memória) não conta. Os passos de levar o ambiente
    a um servidor não entram: ele acabou de vir de um."""
    def sem_servidor():
        pendencias, _, _ = conferir()
        return pendencias, {}, None

    pendencias, destinos, envio = sem_servidor()
    da_equipe = respostas.ler_kit_json(proj).get("runtimes") or []
    usa = [r for r in da_equipe if r in (runtimes or ())] or da_equipe
    resultado = {"feito": [], "equipe": True}
    if da_equipe and runtimes and not set(runtimes) & set(da_equipe):  # nenhum dos dele: não há o que abrir já
        contagem, _ = passos.separar(pendencias, destinos, problemas.NPX, envio)
        _sem_o_meu(kit, resultado, runtimes, da_equipe, passos.por_terminar(contagem))
        return
    _incluir(runtimes, da_equipe)
    contagem, lista = passos.separar(pendencias, destinos, problemas.NPX, envio)
    print(ui.trilho())
    if passos.por_terminar(contagem):
        _frase(COMBINE, ui.aviso("!") + " ")
        abrir.encerrar(resultado, pendencias, kit, usa, 0.0, destinos, envio, proj, sem_servidor)
        return
    print(fim.feito(resultado, 0.0, True))
    fim.imprimir_comandos(proj)
    print(ui.trilho())
    print(ui.peso(ui.destaque(PRONTO)))
    for linha in ui.envolver(PRIMEIRA_TAREFA % " ou ".join(NO_ASSISTENTE[r] for r in fim.escolhidos(usa)),
                             largura=max(20, ui.largura() - ui.RECUO)):
        print(" " * ui.RECUO + linha)
    painel = fim.do_painel(resultado, proj)
    for linha in (fim.falta(lista) if lista else []) + ([""] + painel if painel else []):
        print(ui.trilho(linha))
    print(ui.trilho())
    print(ui.trilho(fim.rodape(kit)))


def entrar(kit, proj, conferir, runtimes, entrada, saida):
    """conferir() lê o projeto e devolve (pendências, destinos, host); runtimes são os assistentes que a
    pessoa marcou. Sai sempre por Encerrar, ou por terminal.Voltar antes de trazer qualquer coisa."""
    real = os.path.realpath(proj)
    if respostas.raiz_git(real) != real:
        _frase(SEM_GIT[0], ui.erro("✗") + " ")
        _frase(SEM_GIT[1])
        _comando(problemas.NPX + " instalar")
        raise Encerrar(C.SAIDA_RECUSADO)
    ajuda = AJUDA
    while True:
        url = _perguntar_endereco(ajuda, entrada, saida)
        codigo, disse, recusa = _trazer(proj, url, _perguntar_dos_meus(entrada, saida))
        if codigo == C.SAIDA_FEITO:
            break
        if not _recusar(codigo, recusa, url):
            raise Encerrar(codigo)
        ajuda = [DE_NOVO] + AJUDA
    _mostrar_o_que_veio(disse)
    _perguntar_trava(kit, real, entrada, saida)
    _fechar(kit, real, runtimes, conferir)
    raise Encerrar(C.SAIDA_FEITO)
