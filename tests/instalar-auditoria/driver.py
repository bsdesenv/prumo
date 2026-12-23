"""O driver do terminal: roda um comando num pty, espera cada tela de pergunta e manda a tecla pelo nome.

O seletor do instalador descarta o que chega antes de a tela abrir, e redesenha o bloco a cada tecla. Por isso o
driver só responde depois de ver a tela inteira (a saída fica quieta por um instante) e só conta uma tela como
respondida quando o "◇" dela aparece. As teclas vão por nome: Enter, Esc, Cima, Baixo, Direita, Esquerda,
Espaco, Voltar e Ctrl-C. Uma resposta também pode ser ("ir", "texto"): o driver lê a tela, acha a opção que
traz o texto e manda as setas até o cursor chegar nela.

Vale no Python 3.8 e no macOS: usa só pty.fork, select e os.waitpid, e lê o fim da saída tanto pelo erro de E/S
(Linux) quanto pela leitura vazia (macOS). Todo teste com pseudoterminal termina o filho pelo encerrar(), que
nunca espera sem prazo.
"""
import fcntl
import os
import pty
import re
import select
import signal
import struct
import termios
import time

TECLAS = {
    "enter": b"\r", "esc": b"\x1b", "cima": b"\x1b[A", "baixo": b"\x1b[B", "direita": b"\x1b[C",
    "esquerda": b"\x1b[D", "espaco": b" ", "voltar": b"\x7f", "ctrl-c": b"\x03",
}
# O bloco que o seletor apaga antes de redesenhar: sobe n linhas e limpa dali para baixo.
RE_APAGA = re.compile(r"\x1b\[\d*A\x1b\[J")
RE_ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07]*\x07")
RE_TITULO = re.compile(r"◆  ([^│\n]*)")
RE_OPCAO = re.compile(r"^\s*│  (❯|\s) (?=\S)(.*)$")
QUIETO = 0.25  # a tela chega numa escrita só; este tempo sem saída nova a dá por inteira
GAP_TECLAS = 0.03
PRAZO_DRENO = 5  # depois do SIGKILL, lendo o que sobrou no terminal
PRAZO_MORTE = 10  # depois de o mestre ser fechado


class ErroTela(Exception):
    """A tela não tem o que a resposta pede (por exemplo, a opção com o texto dado)."""


def limpar(dados):
    """O texto do que o terminal mostraria, sem ANSI: o retorno de carro vira quebra de linha."""
    texto = dados.decode("utf-8", "replace") if isinstance(dados, (bytes, bytearray)) else dados
    texto = RE_ANSI.sub("", texto)
    return texto.replace("\r\n", "\n").replace("\r", "\n")


def quadros(bruto):
    """Os quadros distintos da saída, na ordem, sem ANSI. Cada redesenho repete o bloco; aqui ele conta uma vez."""
    texto = bruto.decode("utf-8", "replace") if isinstance(bruto, (bytes, bytearray)) else bruto
    vistos, saida = set(), []
    for pedaco in RE_APAGA.split(texto):
        quadro = limpar(pedaco)
        if quadro not in vistos:
            vistos.add(quadro)
            saida.append(quadro)
    return saida


def tela(bruto, linhas=40, colunas=100):
    """O texto que sobra visível, com a rolagem e a tela no fim, como um terminal de `linhas` por `colunas`
    o deixaria: aplica a quebra automática, o retorno de carro, o subir do cursor e o apagar dali para baixo."""
    texto = bruto.decode("utf-8", "replace") if isinstance(bruto, (bytes, bytearray)) else bruto
    grade, topo, y, x = [[]], 0, 0, 0  # topo é a primeira linha da tela: acima dela é a rolagem

    def descer(y):
        if y + 1 == len(grade):
            grade.append([])
        return y + 1

    for achou in re.finditer(r"\x1b\[([0-9;?]*)([ -/]*[@-~])|(.)", texto, re.S):
        numero, comando, c = achou.groups()
        if comando == "A":
            y = max(topo, y - max(1, int(numero or 1)))
        elif comando == "J":
            del grade[y][x:]
            del grade[y + 1:]
        elif c == "\r":
            x = 0
        elif c == "\n":
            y = descer(y)
        elif c is not None and c >= " ":
            if x >= colunas:
                y, x = descer(y), 0
            grade[y][x:x + 1] = [c]
            x += 1
        topo = max(topo, y - linhas + 1)
    return "\n".join("".join(linha).rstrip() for linha in grade)


def telas(bruto):
    """Os títulos das telas de pergunta, na ordem e sem repetir, fora a barra de "Instalando"."""
    vistos = []
    for quadro in quadros(bruto):
        for titulo in RE_TITULO.findall(quadro):
            titulo = titulo.rstrip()
            if titulo and not titulo.startswith("Instalando") and titulo not in vistos:
                vistos.append(titulo)
    return vistos


def opcoes(quadro):
    """As linhas de opção do quadro, na ordem, como (com o cursor, texto)."""
    achadas = []
    for linha in quadro.splitlines():
        achou = RE_OPCAO.match(linha)
        if achou:
            achadas.append((achou.group(1) == "❯", achou.group(2).strip()))
    return achadas


def _codigo(status):
    if os.WIFEXITED(status):
        return os.WEXITSTATUS(status)
    return -os.WTERMSIG(status) if os.WIFSIGNALED(status) else -1


def encerrar(mestre, pid, prazo=0, espiar=None):
    """Colhe o filho de um pseudoterminal e fecha o mestre, sem nunca esperar sem prazo.

    No macOS, o processo que sai com saída que ninguém leu no terminal só termina quando alguém lê essa saída
    ou fecha o mestre, mesmo morto por SIGKILL: um waitpid sem prazo ali não volta. Por isso a espera lê
    enquanto olha. `prazo` é o tempo para o filho sair sozinho; depois dele o grupo leva SIGKILL.

    `espiar` devolve None enquanto o filho vive; sem ele, é o os.waitpid sem bloquear (o de um Popen é o
    poll). Devolve (o que o espiar deu, se o filho foi morto aqui, o que ainda se leu do terminal)."""
    if espiar is None:
        def espiar():
            achado, status = os.waitpid(pid, os.WNOHANG)
            return status if achado else None
    sobra, aberto = bytearray(), True

    def ler(espera):
        nonlocal aberto
        if not aberto:
            time.sleep(espera)
            return False
        if not select.select([mestre], [], [], espera)[0]:
            return False
        try:
            bloco = os.read(mestre, 65536)
        except OSError:  # terminal fechado é OSError no Linux e leitura vazia no macOS
            bloco = b""
        sobra.extend(bloco)
        aberto = bool(bloco)
        return aberto

    def esperar(segundos):
        limite = time.time() + segundos
        while True:
            fim = espiar()
            if fim is not None or time.time() >= limite:
                return fim
            ler(0.05)

    fim = esperar(prazo)
    morto = fim is None
    if morto:
        for alvo in (-pid, pid):
            try:
                os.kill(alvo, signal.SIGKILL)
            except OSError:
                continue
            break
        fim = esperar(PRAZO_DRENO)
    limite = time.time() + 1
    while time.time() < limite and ler(0):  # o que ficou no terminal depois do fim
        pass
    try:
        os.close(mestre)
    except OSError:
        pass
    aberto = False
    if fim is None:
        fim = esperar(PRAZO_MORTE)
        if fim is None:
            raise RuntimeError("o processo %d não terminou nem depois do SIGKILL e de o terminal ser fechado" % pid)
    return fim, morto, bytes(sobra)


class Sessao:
    """Um comando num pty, com o terminal de `linhas` por `colunas`. Use com `with`: o filho é fechado no fim."""

    def __init__(self, argv, env, cwd, linhas=40, colunas=100):
        self.bruto = bytearray()
        self.marca = 0
        self.confirmou = False
        self.acabou = False
        self.codigo = None
        self.pid, self.fd = self._abrir(argv, env, cwd, linhas, colunas)

    @staticmethod
    def _abrir(argv, env, cwd, linhas, colunas):
        pid, fd = pty.fork()
        if pid == 0:
            try:
                # o tamanho do terminal vale antes de o programa abrir: do lado do filho não há corrida
                fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", linhas, colunas, 0, 0))
                os.chdir(cwd)
                os.execvpe(argv[0], argv, env)
            finally:
                os._exit(127)
        return pid, fd

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.fechar()
        return False

    def _ler(self, espera):
        """Lê o que chegou em até `espera` s. Devolve "dado", "ocioso" ou "fim"."""
        prontos, _, _ = select.select([self.fd], [], [], espera)
        if not prontos:
            return "ocioso"
        try:
            dado = os.read(self.fd, 65536)
        except OSError:
            self.acabou = True
            return "fim"
        if not dado:
            self.acabou = True
            return "fim"
        self.bruto.extend(dado)
        return "dado"

    def _aquietar(self, quieto=QUIETO, prazo=5):
        """Lê até a saída ficar `quieto` s sem dado novo, ou até o fim."""
        limite = time.time() + prazo
        while time.time() < limite:
            estado = self._ler(quieto)
            if estado != "dado":
                return

    def desde_a_marca(self):
        return bytes(self.bruto[self.marca:])

    def _tela_nova(self):
        """O texto desde a última tecla tem uma tela de pergunta depois do último "◇"? Depois de um Enter, a
        resposta só vale quando o "◇" dela aparece: o redesenho da mesma tela não é a tela seguinte."""
        texto = limpar(self.desde_a_marca())
        resposta = texto.rfind("◇")
        if self.confirmou and resposta < 0:
            return False
        for achou in RE_TITULO.finditer(texto):
            if achou.start() > resposta and not achou.group(1).startswith("Instalando"):
                return True
        return False

    def esperar_tela(self, prazo=25):
        """Espera uma tela de pergunta nova e a vê inteira. False se o comando acabou ou o prazo estourou."""
        limite = time.time() + prazo
        while time.time() < limite:
            if self._ler(0.1) == "fim":
                return self._tela_nova()
            if self._tela_nova():
                self._aquietar()
                return True
        return False

    def ler_ate_o_fim(self, prazo=60):
        """Lê tudo até o comando acabar. False se o prazo estourou antes."""
        limite = time.time() + prazo
        while time.time() < limite:
            if self._ler(0.2) == "fim":
                return True
        return False

    def quadro_atual(self):
        """O último quadro, desde a última tecla, que tem uma tela de pergunta."""
        pedacos = RE_APAGA.split(self.desde_a_marca().decode("utf-8", "replace"))
        for pedaco in reversed(pedacos):
            quadro = limpar(pedaco)
            if "◆" in quadro:
                return quadro
        return ""

    def titulo(self):
        achado = RE_TITULO.findall(self.quadro_atual())
        return achado[-1].rstrip() if achado else ""

    def enviar(self, *itens):
        """Manda as teclas, uma a uma. Cada item é um nome de tecla ou ("ir", texto)."""
        teclas = []
        for item in itens:
            if isinstance(item, tuple):
                teclas.extend(self._caminho(item[1]))
            else:
                chave = item.lower()
                if chave not in TECLAS:
                    raise ErroTela("tecla desconhecida: %s" % item)
                teclas.append(TECLAS[chave])
        self.marca = len(self.bruto)
        self.confirmou = TECLAS["enter"] in teclas
        for tecla in teclas:
            os.write(self.fd, tecla)
            time.sleep(GAP_TECLAS)

    def _caminho(self, texto):
        """As setas que levam o cursor da opção em que ele está até a primeira opção com o texto."""
        quadro = self.quadro_atual()
        marcadas = opcoes(quadro)
        alvos = [i for i, (_, rotulo) in enumerate(marcadas) if texto in rotulo]
        cursor = [i for i, (marcada, _) in enumerate(marcadas) if marcada]
        if not alvos or not cursor:
            raise ErroTela("a tela %r não tem a opção %r" % (self.titulo(), texto))
        passo = alvos[0] - cursor[0]
        return [TECLAS["baixo" if passo > 0 else "cima"]] * abs(passo)

    def fechar(self):
        """Fecha o filho: espera o fim, ou mata o grupo se ele não acabou. Devolve o código de saída."""
        if self.codigo is not None:
            return self.codigo
        status, morto, sobra = encerrar(self.fd, self.pid, 3 if self.acabou else 0)
        self.bruto.extend(sobra)
        self.codigo = -signal.SIGKILL if morto else _codigo(status)
        return self.codigo


def rodar(argv, env, cwd, respostas=None, prazo=25, passos=40, linhas=40, colunas=100):
    """Roda o comando e devolve um dicionário: codigo, bruto, travou, erro e sem_tela.

    respostas é a lista de (regex do título, [teclas]) para as telas de pergunta; a tela sem regra recebe Enter.
    None não responde nada e lê o comando até o fim. sem_tela lista as regras que nenhuma tela usou."""
    usadas = set()
    erro = None
    travou = False
    with Sessao(argv, env, cwd, linhas, colunas) as sessao:
        if respostas is None:
            travou = not sessao.ler_ate_o_fim(prazo * 2)
        else:
            for _ in range(passos):
                if not sessao.esperar_tela(prazo):
                    break
                titulo = sessao.titulo()
                teclas = ["enter"]
                for i, (padrao, dadas) in enumerate(respostas):
                    if re.search(padrao, titulo):
                        usadas.add(i)
                        teclas = dadas
                        break
                try:
                    sessao.enviar(*teclas)
                except ErroTela as falha:
                    erro = str(falha)
                    break
            else:
                erro = "mais de %d telas" % passos
            if erro is None:
                travou = not sessao.ler_ate_o_fim(prazo * 2)
        bruto = bytes(sessao.bruto)
        codigo = sessao.fechar()
    sem_tela = [r[0] for i, r in enumerate(respostas or []) if i not in usadas]
    return {"codigo": codigo, "bruto": bruto, "travou": travou, "erro": erro, "sem_tela": sem_tela}
