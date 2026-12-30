"""O que os ganchos soltam, rodando da cópia: `python3 -I <codigo> git <pid>` os do git, e `python3 -I <codigo>
assistente` os do Claude Code e do OpenCode, com o JSON do gancho na entrada.

Redesenha o README da pasta de trabalho do acontecimento e o da principal, sem ir à rede. Um processo desenha por
vez em cada projeto: quem chega anota o pedido, com a pasta de onde veio, e só então tenta a trava; quem a tem a
solta e só então olha se há pedido. Nada se imprime: a falha vai ao erro.txt. Do que o assistente manda, só fica
anotada a tarefa entregue a um agente: a linha `Tarefa: T-NNN` (qualquer agente), ou o único T-NNN da linha que abre o
pedido ou, sem ele, do título. Agente que só lê não conta por isso.
"""
import contextlib
import fcntl
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time

from . import fatos, frases, gravar, retrato
from .desenho import telas
from .lugar import achar

COPIA = os.path.realpath(os.path.dirname(gravar.PACOTE))
# O teto de um redesenho, em segundos, e quanto se espera pelo gancho que chamou ou pela entrada dele.
PRAZO = 20
ESPERA = 5
# O maior JSON de gancho que se lê, em bytes. A linha exata `Tarefa: T-NNN` vale para qualquer agente; sem ela, o
# T-NNN é o único da linha que abre o pedido ou, sem um só, o único do título. Ler sobre a tarefa não é fazê-la.
ENTRADA = 1 << 20
ENTREGA = re.compile("Tarefa: (%s)" % fatos.TAREFA.pattern)
NUMERO = re.compile(r"(?<![0-9A-Za-z_])%s(?![0-9A-Za-z_])" % fatos.TAREFA.pattern)
LEITURA = ("levantamento", "juiz-medio", "juiz-forte", "explore", "plan")
PAROU = ("O painel parou de se atualizar: este projeto passou a usar uma versão mais nova do prumo. Para trazê-lo de "
         "volta, rode `%s` numa pasta do projeto.")
_ABERTOS = []


class PassouDoPrazo(Exception):
    """O redesenho passou do PRAZO."""


class _Anotado(subprocess.Popen):
    """Anota o que o painel abre: o git vai para outra sessão, e só assim o teto o alcança."""

    def __init__(self, *args, **mais):
        super().__init__(*args, **mais)
        _ABERTOS.append(self)


def _desistir(lugar):
    """O teto estourou. Roda em outra linha de execução, porque a principal pode estar presa esperando as que leem:
    anota, encerra o que foi aberto e sai sem esperar por ninguém."""
    subprocess.Popen = None  # nada novo nasce daqui em diante
    try:
        gravar.erro(lugar, PassouDoPrazo())
        for processo in list(_ABERTOS):
            if processo.returncode is None:
                with contextlib.suppress(OSError):
                    os.killpg(processo.pid, signal.SIGKILL)
        if os.getpgrp() == os.getpid():  # o validador e o que ele abriu, e este processo
            os.killpg(0, signal.SIGKILL)
    finally:
        os._exit(1)


@contextlib.contextmanager
def _teto(lugar):
    relogio = threading.Timer(PRAZO, _desistir, (lugar,))
    relogio.daemon = True
    relogio.start()
    signal.alarm(PRAZO + 5)  # quando nem a outra linha de execução consegue rodar, o sistema encerra
    try:
        yield
    finally:
        signal.alarm(0)
        relogio.cancel()


def _ligado(lugar):
    return os.path.isfile(os.path.join(lugar.codigo, "__main__.py"))


def _e_daqui(lugar):
    """O projeto é o dono desta cópia."""
    return bool(lugar.comum) and os.path.realpath(lugar.codigo) == COPIA


def _numeros(versao):
    achado = re.match(r"v?(\d{1,9}(\.\d{1,9}){0,3})", versao)  # o instalador a grava com ou sem o v
    return ([int(x) for x in achado.group(1).split(".")] + [0, 0, 0])[:4] if achado else []


def _mais_nova(do_projeto):
    """O kit do projeto passou à frente desta cópia. O que não se lê como versão não para o painel."""
    try:
        with open(os.path.join(COPIA, "versao.json"), encoding="utf-8") as f:
            daqui = _numeros(str(json.load(f)["versao"]))
    except (OSError, ValueError, KeyError, TypeError):
        return False
    return bool(daqui) and _numeros(do_projeto) > daqui


def _uma(lugar):
    if _mais_nova(lugar.kit):
        comando = frases.COMANDO
        publicada = re.fullmatch(r"v?(\d+(\.\d+)*)", lugar.kit)
        if publicada:  # sem a versão no comando, o npx pode rodar a que já tinha guardada
            comando = comando.replace("/prumo ", "/prumo@%s " % publicada.group(1))
        gravar.aviso(lugar, PAROU % comando)
    else:
        gravar.desenho(lugar, telas.desenhar(retrato.ler(lugar), os.path.relpath(lugar.principal, lugar.painel)))


def _redesenhar(lugar, pastas):
    """As pastas dos pedidos e a principal do projeto, cada uma uma vez e só a que já tem README."""
    primeira = (lugar.projeto.rodar("worktree", "list", "--porcelain") or "").split("\n")[0]
    if pastas and primeira.startswith("worktree "):
        pastas.append(primeira[len("worktree "):])
    feitas = set()
    for pasta in dict.fromkeys(pastas):
        cada = achar(pasta)
        if not _e_daqui(cada) or cada.painel in feitas or not os.path.isfile(os.path.join(cada.painel, "README.md")):
            continue
        feitas.add(cada.painel)
        try:
            _uma(cada)
        except Exception as erro:
            gravar.erro(cada, erro)


def _pedido(lugar, modo):
    return os.open(os.path.join(lugar.guarda, "pedido"), modo | os.O_NOFOLLOW, 0o666)


def _pedir(lugar):
    descritor = _pedido(lugar, os.O_WRONLY | os.O_APPEND | os.O_CREAT)
    try:
        fcntl.flock(descritor, fcntl.LOCK_EX)
        os.write(descritor, (json.dumps(lugar.raiz) + "\n").encode())
    finally:
        os.close(descritor)


def _tirar(lugar):
    """As pastas pedidas, e o pedido fica vazio."""
    with os.fdopen(_pedido(lugar, os.O_RDWR | os.O_CREAT), "r+b") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        linhas = f.read().split(b"\n")
        f.truncate(0)
    pastas = []
    for linha in linhas:
        with contextlib.suppress(ValueError):
            pastas.append(str(json.loads(linha.decode("utf-8"))))
    return pastas


def pendente(lugar):
    """Há pedido que ninguém atendeu."""
    try:
        return os.path.getsize(os.path.join(lugar.guarda, "pedido")) > 0
    except OSError:
        return False


def soltar(lugar):
    """Para quem teve a vez sem ser um redesenho, como o comando: solta a cópia, que atende o que ficou pedido."""
    subprocess.Popen([sys.executable, "-I", lugar.codigo, "git", "0"], cwd=lugar.raiz, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def _atender(lugar):
    """Desenha o que está pedido, enquanto houver pedido e a vez for deste processo."""
    while True:
        with gravar.trava(lugar) as minha:
            # sem o código, o painel foi tirado enquanto este processo esperava
            if not minha or not _ligado(lugar):
                return
            try:
                with _teto(lugar):
                    _redesenhar(lugar, _tirar(lugar))
            except Exception as erro:
                gravar.erro(lugar, erro)
                return
        if not pendente(lugar):
            return


def _esperar(pid):
    """Até o gancho que chamou acabar, para ler o que ele gravou."""
    fim = time.monotonic() + ESPERA
    while pid > 1 and time.monotonic() < fim:
        try:
            os.kill(pid, 0)
        except (OSError, OverflowError):
            return
        time.sleep(0.02)


def _recado():
    """O JSON que o gancho do assistente manda pela entrada; {} quando não chega um que se leia."""
    signal.alarm(ESPERA)  # a entrada que ninguém fecha não deixa o processo para trás
    try:
        dados = sys.stdin.buffer.read(ENTRADA + 1)
        recado = json.loads(dados) if len(dados) <= ENTRADA else {}
    except (OSError, ValueError, RecursionError):
        recado = {}
    signal.alarm(0)
    return recado if isinstance(recado, dict) else {}


def _tarefa_entregue(pedido, agente):
    """A tarefa que o pedido entrega, ou None. A linha exata `Tarefa: T-NNN` vale para qualquer agente. Fora dela,
    vale o único T-NNN da linha que abre o pedido ou, sem um só, o do título (`description`); agente que só lê não
    conta. O número vale só com fronteira: não o de `XT-003`, nem o `T-003` de dentro de `T-0031x`."""
    texto, titulo = pedido.get("prompt"), pedido.get("description")
    linha = texto.split("\n", 1)[0].rstrip() if isinstance(texto, str) else ""
    exata = ENTREGA.fullmatch(linha)
    if exata:
        return exata.group(1)
    if agente.lower() in LEITURA:
        return None
    for fonte in (linha, titulo if isinstance(titulo, str) else ""):
        achados = set(NUMERO.findall(fonte))
        if len(achados) == 1:
            return achados.pop()
    return None


def _anotar_entrega(lugar, recado):
    """Anota a tarefa entregue a um agente. Do pedido, só se leem a linha que o abre e o título; nada mais se guarda."""
    pedido = recado.get("tool_input")
    if recado.get("hook_event_name") != "PreToolUse" or not isinstance(pedido, dict):
        return
    agente = pedido.get("subagent_type")
    agente = agente if isinstance(agente, str) else ""
    tarefa = _tarefa_entregue(pedido, agente)
    if tarefa and not fatos.anotar(lugar, "comeca", tarefa, agente=agente):
        fatos.anotar(lugar, "comeca", tarefa)  # o nome do agente fora do formato não apaga a entrega


def _lugar(dita):
    """O Lugar da pasta em que o assistente diz estar, quando ela é deste projeto; senão, o da pasta do processo."""
    if isinstance(dita, str) and os.path.isabs(dita) and os.path.isdir(dita):
        lugar = achar(dita)
        if _e_daqui(lugar):
            return lugar
    return achar(os.getcwd())


def principal(argv):
    os.closerange(3, 1024)  # o que veio de quem chamou o git: preso aqui, quem o lê ficaria esperando
    with contextlib.suppress(OSError):
        os.setsid()  # fechar o terminal ou encerrar o grupo de quem commitou não leva o redesenho junto
    do_git = argv[:1] == ["git"] and len(argv) > 1 and argv[1].isdigit()
    if not do_git and argv[:1] != ["assistente"]:
        return 0
    subprocess.Popen = _Anotado
    signal.signal(signal.SIGALRM, signal.SIG_DFL)
    recado = {}
    if do_git:
        _esperar(int(argv[1]))
    else:
        recado = _recado()
    lugar = _lugar(recado.get("cwd"))
    if _e_daqui(lugar) and _ligado(lugar) and not gravar.barrado(lugar):
        _anotar_entrega(lugar, recado)  # antes do pedido, para o desenho já o ver
        _pedir(lugar)
        _atender(lugar)
    return 0
