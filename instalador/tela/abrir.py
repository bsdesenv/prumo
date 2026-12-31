"""O fim com a pessoa no terminal: a pergunta de abrir o assistente, o abrir e a conferência na volta.

encerrar() escolhe o fim: nada falta ao assistente, o editor, a pergunta, ou o aviso do motivo de não haver o
que abrir. Abrir não conta como terminar: a frase vai para a tela antes, e na volta os arquivos do projeto são
lidos de novo. O assistente roda no grupo de processos do instalador, com o mesmo terminal; por isso o Ctrl+C
e o Ctrl+Z dele chegam aqui também.
"""
import os
import signal
import subprocess
import sys
import time

from instalador import assistentes, passos, problemas, terminal, ui
from instalador.tela import fim

try:
    import termios
except ImportError:  # sem termios o seletor não abre, e nada daqui roda
    termios = None

NOMES = {"claude": "Claude Code", "opencode": "OpenCode"}
PERGUNTA = "Falta o assistente ler o seu projeto e terminar a instalação. Abrir agora?"
CONFIA = 'Se o Claude Code perguntar se você confia na pasta, desça até "Yes" com a seta e dê Enter.'
LEITURA = "Se ele pedir para ler a pasta do kit, fora do projeto, pode aceitar."
ABRA_O_SEU = "Abra o seu assistente nesta pasta e cole:"
DEPOIS = "depois"
CONFERINDO = "Conferindo se o assistente responde…"
PRONTO = "Pronto: a instalação terminou."
NAO_CONFERIU = "Não deu para conferir se a instalação terminou."
SUSPENSO = "O assistente foi suspenso com o Ctrl+Z. Para voltar a ele, escreva: fg"
# Desliga o que um assistente morto deixa ligado, sem mover o cursor: a tela alternativa, o cursor escondido,
# a colagem marcada, o mouse e o aviso de foco.
REPOR = "\x1b[?1047l\x1b[?25h\x1b[?2004l\x1b[?1000l\x1b[?1002l\x1b[?1003l\x1b[?1006l\x1b[?1004l"


def _texto(linha):
    """Uma frase na corda, quebrada na largura do terminal."""
    for pedaco in ui.envolver(linha, largura=max(20, ui.largura() - ui.RECUO)):
        print(ui.trilho(pedaco))


def _passagem(chamada, kit, painel, avisos=()):
    """O que houve, o que fazer e a frase, em linha própria; fecha com o rodapé. painel: as linhas do
    fim.do_painel, antes de tudo."""
    print(ui.trilho())
    for linha in painel + [""] if painel else []:
        print(ui.trilho(linha))
    for aviso in avisos:
        _texto(aviso)
    _texto(chamada)
    print(" " * ui.RECUO + ui.acento(fim.texto_frase(kit)))
    print(" " * ui.RECUO + fim.rodape(kit))


def _pronto(lista, kit, painel):
    print(ui.trilho())
    print(ui.peso(ui.destaque(PRONTO)))
    for linha in (fim.falta(lista) if lista else []) + ([""] + painel if painel else []):
        print(ui.trilho(linha))
    print(ui.trilho())
    print(ui.trilho(fim.rodape(kit)))


def encerrar(resultado, pendencias, kit, runtimes, segundos, destinos, envio, proj, conferir):
    """O fim no terminal com perguntas. conferir() relê o projeto e devolve (pendências, envio). O código
    de saída da instalação não muda: aqui só se escreve e se abre."""
    contagem, lista = passos.separar(pendencias, destinos, problemas.NPX, envio)
    escolhidos = fim.escolhidos(runtimes)
    lista_de_hoje = (resultado, pendencias, kit, runtimes, segundos, destinos, envio, True, True, proj)
    if sum(contagem.values()) and not fim.tem_instrucao(proj):  # o assistente abriria sem saber do kit
        fim.imprimir_fim(*lista_de_hoje)
        return
    painel = fim.do_painel(resultado, proj)
    try:
        if not sum(contagem.values()):
            print(fim.feito(resultado, segundos, True))
            fim.imprimir_comandos(proj)
            _pronto(lista, kit, painel)
        elif not terminal.disponivel():
            fim.imprimir_fim(*lista_de_hoje)
        elif "claude" in escolhidos and assistentes.no_editor():
            print(fim.feito(resultado, segundos, True))
            fim.imprimir_comandos(proj)
            _passagem(fim.PELO_ICONE, kit, painel)
        else:
            _sem_editor(lista_de_hoje, escolhidos, proj, conferir)
    except KeyboardInterrupt:  # Ctrl+C entre uma coisa e outra: vale como abrir depois
        _passagem("Quando quiser, abra o assistente nesta pasta e escreva:", kit, painel)


def _conferir_versoes(escolhidos):
    """(o que dá para abrir, os avisos de quem não dá). O --version pode levar segundos: a linha sai antes."""
    if any(assistentes.binario(r) for r in escolhidos):
        print(ui.trilho(ui.fraco(CONFERINDO)), flush=True)
    abrir = assistentes.para_abrir(escolhidos)
    avisos = ["O %s não respondeu ao --version." % NOMES[r] for r in assistentes.nao_respondem(escolhidos)]
    if "opencode" in escolhidos and assistentes.opencode_2x(assistentes.versao("opencode")):
        avisos.append("O OpenCode desta máquina é o 2.x, e o kit não carrega nele.")
    return abrir, avisos


def _sem_editor(lista_de_hoje, escolhidos, proj, conferir):
    """A pergunta, quando há o que abrir; senão, a lista com o motivo."""
    resultado, _, kit, _, segundos = lista_de_hoje[:5]
    abrir, avisos = _conferir_versoes(escolhidos)
    so_extensao = ("claude" in escolhidos and not assistentes.binario("claude")
                   and assistentes.extensao_do_claude())
    if abrir:
        _perguntar(resultado, segundos, abrir, avisos, kit, proj, conferir)
    elif so_extensao:
        fim.imprimir_fim(*lista_de_hoje, avisos=avisos, chamada=fim.PELO_ICONE, completa=False)
    elif assistentes.nao_respondem(escolhidos):
        fim.imprimir_fim(*lista_de_hoje, avisos=avisos, completa=False)
    elif avisos:  # só o OpenCode 2.x: os outros escolhidos não estão na máquina
        faltam = _nao_achei(assistentes.nao_achados(escolhidos))
        fim.imprimir_fim(*lista_de_hoje, avisos=faltam + avisos,
                         chamada=ABRA_O_SEU, completa=True)
    else:
        fim.imprimir_fim(*lista_de_hoje, avisos=_nao_achei(escolhidos), chamada=ABRA_O_SEU, completa=True)


def _nao_achei(runtimes):
    if not runtimes:
        return []
    return ["Não achei o %s nesta máquina." % " nem o ".join(NOMES[r] for r in runtimes)]


def _perguntar(resultado, segundos, abrir, avisos, kit, proj, conferir):
    print(fim.feito(resultado, segundos, True))
    fim.imprimir_comandos(proj)
    print(ui.trilho())
    for aviso in avisos:
        _texto(aviso)
    sys.stdout.flush()
    painel = fim.do_painel(resultado, proj)
    opcoes = [{"valor": r, "rotulo": "Abrir o " + NOMES[r]} for r in abrir]
    opcoes.append({"valor": DEPOIS, "rotulo": "Eu abro depois"})
    escolha = terminal.selecionar(PERGUNTA, opcoes, ajuda=[CONFIA, LEITURA] if "claude" in abrir else [LEITURA],
                                  rotulo_feito="Abrir agora?")
    if escolha == DEPOIS:
        _passagem("Quando quiser, abra o assistente nesta pasta e escreva:", kit, painel)
        return
    nome = NOMES[escolha]
    print(ui.trilho())
    _texto("Abrindo o %s. Se ele não aparecer, aperte Ctrl+C, abra-o nesta pasta e escreva:" % nome)
    print(" " * ui.RECUO + ui.acento(fim.texto_frase(kit)), flush=True)
    try:
        codigo, interrompido = _abrir(escolha, proj, fim.texto_frase(kit))
    except OSError as erro:
        _passagem("Para continuar, abra o %s nesta pasta e escreva:" % nome, kit, painel,
                  ["Não consegui abrir o %s: %s." % (nome, erro.strerror or erro)])
        return
    _volta(nome, codigo, interrompido, kit, painel, conferir)


def _volta(nome, codigo, interrompido, kit, painel, conferir):
    """Lê o projeto de novo. Só diz que terminou quando nada falta ao assistente."""
    print()
    try:
        pendencias, destinos, envio = conferir()
        contagem, lista = passos.separar(pendencias, destinos, problemas.NPX, envio)
    except Exception:  # o assistente pode ter deixado um arquivo que não se lê: sem traceback
        _passagem("Para continuar, abra o %s nesta pasta e escreva:" % nome, kit, painel, [NAO_CONFERIU])
        return
    if not sum(contagem.values()):
        _pronto(lista, kit, painel)
        return
    _passagem("Para continuar, abra o %s nesta pasta e escreva:" % nome, kit, painel,
              [_o_que_houve(nome, codigo, interrompido)])


def _o_que_houve(nome, codigo, interrompido):
    if codigo in (-signal.SIGINT, 128 + signal.SIGINT) or (interrompido and codigo):
        return "O %s foi interrompido antes de terminar a instalação." % nome
    if codigo < 0:
        return "O %s foi encerrado pelo sinal %d." % (nome, -codigo)
    if codigo:
        return "O %s saiu com erro (código %d)." % (nome, codigo)
    return "O %s fechou antes de terminar a instalação." % nome


def _ambiente(proj):
    """O ambiente sem o que o npx pôs para o próprio pacote (o npm_* em minúsculas: o NPM_TOKEN é da pessoa), e
    com o PWD do projeto: é ele, e não a pasta do processo, que o OpenCode abre."""
    limpo = {k: v for k, v in os.environ.items()
             if not k.startswith("npm_") and k not in ("INIT_CWD", "PRUMO_ATALHO")}
    return dict(limpo, PWD=proj)


def _abrir(runtime, proj, texto):
    """Roda o assistente neste terminal, na pasta do projeto, com a frase, e espera. Devolve (código, se o
    Ctrl+C chegou aqui); o código é negativo quando um sinal o matou. OSError quando ele não abre."""
    caminho = assistentes.binario(runtime)
    if caminho is None:
        raise FileNotFoundError(2, "o programa não está mais no PATH")
    args = [caminho, texto] if runtime == "claude" else [caminho, "--prompt", texto]
    fd = sys.stdin.fileno()
    modo = termios.tcgetattr(fd)
    grupo = _dono_do_terminal(fd)
    recebido = []
    # uma função, e não SIG_IGN, que o assistente herdaria
    antes = signal.signal(signal.SIGINT, lambda *_: recebido.append(True))
    codigo = None
    try:
        processo = subprocess.Popen(args, cwd=proj, env=_ambiente(proj))
        codigo = processo.returncode = _esperar(processo.pid, fd, modo, grupo)
    finally:
        _devolver(fd, modo, grupo, repor=codigo != 0)
        signal.signal(signal.SIGINT, antes)
    return codigo, bool(recebido)


def _dono_do_terminal(fd):
    try:
        return os.tcgetpgrp(fd)
    except OSError:  # sem terminal de controle não há quem tomar
        return None


def _devolver(fd, modo, grupo, repor):
    """O terminal como estava. O assistente pode ter passado o terminal ao grupo dele: quem mexe nele em
    segundo plano é parado pelo SIGTTOU, por isso o sinal fica ignorado enquanto se retoma."""
    antes = signal.signal(signal.SIGTTOU, signal.SIG_IGN)
    try:
        if grupo is not None and os.tcgetpgrp(fd) != grupo:
            os.tcsetpgrp(fd, grupo)
        if repor:
            sys.stdout.write(REPOR)
            sys.stdout.flush()
        termios.tcsetattr(fd, termios.TCSAFLUSH, modo)  # descarta a tecla que sobrou
    except (OSError, termios.error):
        pass  # o terminal fechou: não há o que devolver
    finally:
        signal.signal(signal.SIGTTOU, antes)


def _esperar(pid, fd, modo, grupo):
    """Espera o assistente acabar. Se ele se parar sozinho, o instalador para junto."""
    while True:
        _, estado = os.waitpid(pid, os.WUNTRACED)
        if os.WIFSTOPPED(estado):
            # O Ctrl+Z no modo normal para o grupo inteiro, e a parada lida na volta já passou. Um instante
            # depois se pergunta se o assistente mudou; se não, ele está parado sozinho.
            time.sleep(0.2)
            mudou, novo = os.waitpid(pid, os.WNOHANG | os.WUNTRACED | getattr(os, "WCONTINUED", 0))
            estado = novo if mudou else estado
            if os.WIFSTOPPED(estado):
                _parar_junto(pid, fd, modo, grupo)
                continue
        if os.WIFEXITED(estado):
            return os.WEXITSTATUS(estado)
        if os.WIFSIGNALED(estado):
            return -os.WTERMSIG(estado)


def _parar_junto(pid, fd, modo, grupo):
    """O assistente se parou (o Ctrl+Z dele, com o teclado em modo cru) e o shell não viu: devolve o terminal,
    para o grupo inteiro e, no fg, repõe o modo do assistente e o acorda. Sem shell que controle tarefas o
    sistema ignora a parada, e o assistente só é acordado."""
    do_filho = termios.tcgetattr(fd)
    grupo_do_filho = os.getpgid(pid)
    _devolver(fd, modo, grupo, repor=False)
    print("\n" + SUSPENSO, flush=True)
    os.killpg(os.getpgrp(), signal.SIGTSTP)
    # O fg já acordou o assistente. O que devolveu o terminal antes de parar volta ao modo dele sozinho, e
    # repor o modo lido passaria por cima; só se repõe o de quem parou sem devolver.
    if do_filho != modo:
        termios.tcsetattr(fd, termios.TCSADRAIN, do_filho)
    if grupo_do_filho != os.getpgrp():
        os.tcsetpgrp(fd, grupo_do_filho)
        os.killpg(grupo_do_filho, signal.SIGCONT)
    else:
        os.kill(pid, signal.SIGCONT)
