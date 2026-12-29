"""O que o painel grava e apaga, tudo dentro da pasta do git.

Cada arquivo sai pronto de uma pasta temporária do processo, no mesmo disco, e entra por troca: quem lê vê o de antes
ou o de agora, nunca um arquivo pela metade. No desenho, o README entra por último, depois das imagens e das telas que
ele cita. Nada se grava nem se apaga através de link.

Quem chama `desenho`, `codigo`, `aviso` e `erro` segura a `trava`; o `remover` a toma sozinho. Só a biblioteca padrão
e o próprio pacote: os gatilhos rodam uma cópia deste módulo, e o atualizar e o remover do kit o chamam.
"""
import contextlib
import fcntl
import json
import os
import re
import shutil
import tempfile
import time
import traceback

from . import contrato
from .desenho import texto as inerte

PACOTE = os.path.dirname(os.path.abspath(__file__))
# Mais que os 20 s de um redesenho: quem tira o painel, ou troca a cópia pelo atualizar, espera o que está em curso
# acabar.
PRAZO_DE_REMOVER = 25
TEMPORARIA = re.compile(r"\.tmp-([1-9]\d*)-")
IMAGEM = re.compile(r"img/([^\"'()\s/]+\.svg)")
AVISO = "<!-- aviso do painel -->"
ERRO = re.compile(r"[A-Za-z_]\w{0,60} em [\w./<>-]{1,80}, linha \d{1,7}")
PORTA = '''"""A porta dos ganchos: python3 -I <esta pasta> git <pid>, ou assistente."""
import sys

from painel.gatilho import principal

sys.exit(principal(sys.argv[1:]))
'''


class Barrado(Exception):
    """Por que o painel não grava ou não apaga; a frase é para a pessoa."""


class Ocupado(Barrado):
    """Outro processo do painel está com a trava."""


def _pasta(base, *partes, criar=True):
    """A pasta `base/partes...`, criada quando falta e `criar`. Um link no lugar de qualquer uma delas barra."""
    caminho = base
    for i, parte in enumerate(partes, 1):
        caminho = os.path.join(caminho, parte)
        nome = "/".join(partes[:i])
        if os.path.islink(caminho):
            raise Barrado("há um link no lugar de %s, dentro da pasta do git, e o painel não grava nem apaga através "
                          "de link" % nome)
        if criar:
            try:
                os.mkdir(caminho)
            except FileExistsError:
                if not os.path.isdir(caminho):
                    raise Barrado("há um arquivo no lugar da pasta %s, dentro da pasta do git" % nome)
    return caminho


def barrado(lugar):
    """Por que nada se pode gravar neste projeto, por causa de um link no caminho; "" quando não há."""
    caminhos = [(lugar.comum, "prumo", "painel"), (lugar.gitdir, "prumo", "painel"), (lugar.comum, "prumo", "fatos")]
    try:
        for base, *partes in caminhos:
            if base:
                _pasta(base, *partes, criar=False)
    except Barrado as motivo:
        return str(motivo)
    return ""


def _tomar(lugar, prazo, criar):
    fim = time.monotonic() + prazo
    while True:
        caminho = os.path.join(_pasta(lugar.comum, "prumo", "painel", criar=criar), "trava")
        if os.path.islink(caminho):
            raise Barrado("há um link no lugar de prumo/painel/trava, dentro da pasta do git")
        try:
            descritor = os.open(caminho, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o666)
        except FileNotFoundError:
            return None
        try:
            fcntl.flock(descritor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            # quem esperou pode ter ganho um arquivo que o --remover já apagou: só vale o que está no lugar
            if os.path.samestat(os.fstat(descritor), os.stat(caminho)):
                return descritor
        except (BlockingIOError, FileNotFoundError):
            pass
        except OSError:
            os.close(descritor)
            raise
        os.close(descritor)
        if time.monotonic() >= fim:
            return None
        time.sleep(0.05)


@contextlib.contextmanager
def trava(lugar, prazo=0, criar=False):
    """A vez de gravar, uma por projeto; o processo que morre a solta. Entrega True quando ela é sua, e False quando
    outro a tem passado o `prazo`, em segundos, ou quando a pasta do painel não existe e `criar` é falso."""
    descritor = _tomar(lugar, prazo, criar) if lugar.comum else None
    try:
        yield descritor is not None
    finally:
        if descritor is not None:
            os.close(descritor)


def _vivo(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except (OSError, OverflowError):
        pass
    return True


@contextlib.contextmanager
def _temporaria(pasta):
    """Uma pasta só deste processo, dentro de `pasta`. A que um processo morto deixou sai antes."""
    for nome in os.listdir(pasta):
        sobra = TEMPORARIA.match(nome)
        if sobra and not _vivo(int(sobra.group(1))):
            shutil.rmtree(os.path.join(pasta, nome), ignore_errors=True)
    propria = tempfile.mkdtemp(prefix=".tmp-%d-" % os.getpid(), dir=pasta)
    try:
        yield propria
    finally:
        shutil.rmtree(propria, ignore_errors=True)


def _escrever(caminho, dados):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "wb") as f:
        f.write(dados)


def _trocar(pasta, nome, texto):
    with _temporaria(pasta) as temp:
        _escrever(os.path.join(temp, nome), texto.encode("utf-8", "replace"))
        os.replace(os.path.join(temp, nome), os.path.join(pasta, nome))


def _ler(caminho):
    try:
        with open(caminho, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def _paginas(pasta):
    """As páginas do desenho que está gravado: as do README e as de telas/."""
    return ([n for n in os.listdir(pasta) if n.startswith("README") and n.endswith(".md")]
            + ["telas/" + n for n in os.listdir(os.path.join(pasta, "telas")) if n.endswith(".md")])


def _citadas(textos):
    return {nome for texto in textos for nome in IMAGEM.findall(texto)}


def desenho(lugar, arquivos):
    """Troca o desenho desta pasta de trabalho pelo de `arquivos`, o {caminho: texto} do telas.desenhar, e devolve o
    caminho do README. As imagens que o desenho anterior citava ficam mais uma vez, para a prévia que está aberta."""
    pasta = _pasta(lugar.gitdir, "prumo", "painel")
    for sub in ("img", "telas"):
        _pasta(lugar.gitdir, "prumo", "painel", sub)
    antes = _citadas(_ler(os.path.join(pasta, nome)) for nome in _paginas(pasta))
    agora = _citadas(texto for nome, texto in arquivos.items() if nome.endswith(".md"))
    # as imagens, depois as páginas, e o README.md por último: o que ele cita já está no lugar
    ordem = sorted(arquivos, key=lambda n: (n == "README.md", not n.startswith("img/"), n))
    with _temporaria(pasta) as temp:
        for nome in ordem:
            _escrever(os.path.join(temp, nome), arquivos[nome].encode("utf-8", "replace"))
        for nome in ordem:
            os.replace(os.path.join(temp, nome), os.path.join(pasta, nome))
    for nome in _paginas(pasta):
        if nome not in arquivos:
            os.remove(os.path.join(pasta, nome))
    # o mesmo desenho outra vez não apaga a geração anterior
    if antes != agora:
        for nome in os.listdir(os.path.join(pasta, "img")):
            if nome.endswith(".svg") and nome not in antes and "img/" + nome not in arquivos:
                os.remove(os.path.join(pasta, "img", nome))
    return os.path.join(pasta, "README.md")


def _arvore(pasta):
    """{caminho: conteúdo} do que há numa pasta, sem o que o Python gera."""
    achados = {}
    for atual, pastas, nomes in os.walk(pasta):
        pastas[:] = [p for p in pastas if p != "__pycache__"]
        for nome in nomes:
            if not nome.endswith(".pyc"):
                caminho = os.path.join(atual, nome)
                with open(caminho, "rb") as f:
                    achados[os.path.relpath(caminho, pasta)] = f.read()
    return achados


def codigo(lugar, versao):
    """Grava a cópia que os gatilhos rodam: o __main__.py, o pacote, o verificador de planos e a versão. A pasta nasce
    inteira ao lado e entra no lugar da antiga. Devolve False quando a que há já é essa."""
    if not lugar.validador:
        raise Barrado("o verificador de planos não veio com este pacote")
    guarda = _pasta(lugar.comum, "prumo", "painel")
    destino = _pasta(lugar.comum, "prumo", "painel", "codigo", criar=False)
    with open(lugar.validador, "rb") as f:
        novos = {"__main__.py": PORTA.encode("utf-8"), "verificar-plano.sh": f.read(),
                 "versao.json": (json.dumps({"versao": versao}) + "\n").encode("utf-8")}
    novos.update({os.path.join("painel", nome): dados for nome, dados in _arvore(PACOTE).items()})
    if os.path.isdir(destino) and _arvore(destino) == novos:
        return False
    with _temporaria(guarda) as temp:
        nova, velha = os.path.join(temp, "codigo"), os.path.join(temp, "velha")
        os.mkdir(nova)
        for nome, dados in novos.items():
            _escrever(os.path.join(nova, nome), dados)
        try:
            if os.path.lexists(destino):
                os.rename(destino, velha)
            os.rename(nova, destino)
        finally:  # interrompido entre as duas trocas, a antiga volta
            if not os.path.lexists(destino) and os.path.lexists(velha):
                os.rename(velha, destino)
    return True


def aviso(lugar, frase):
    """Põe a frase no topo do README já gravado, no lugar do aviso anterior. O que vem entre crases sai como comando,
    para copiar. Sem README, não faz nada e devolve False."""
    pasta = _pasta(lugar.gitdir, "prumo", "painel", criar=False)
    readme = os.path.join(pasta, "README.md")
    if os.path.islink(readme) or not os.path.isfile(readme):
        return False
    linhas = _ler(readme).split("\n")
    if linhas[0].endswith(AVISO):
        linhas = linhas[2:]
    dito = "".join("`%s`" % inerte.limpo(parte) if i % 2 else
                   (" " if parte[:1].isspace() else "") + inerte.m(parte)
                   + (" " if parte[-1:].isspace() and parte.strip() else "")
                   for i, parte in enumerate(frase.split("`")))
    _trocar(pasta, "README.md", "\n".join(["> **Atenção:** %s %s" % (dito.strip(), AVISO), ""] + linhas))
    return True


def onde(erro):
    """O tipo do erro e o lugar no código, sem a mensagem, que pode trazer endereço ou texto dos outros."""
    quadros = traceback.extract_tb(erro.__traceback__)
    nossos = [q for q in quadros if q.filename.startswith(PACOTE + os.sep)]
    if nossos:
        quadro = nossos[-1]
        modulo = quadro.filename[len(PACOTE) + 1:]
    elif quadros:
        quadro = quadros[-1]
        modulo = os.path.basename(quadro.filename)
    else:
        return "%s em painel, linha 0" % type(erro).__name__
    return "%s em %s, linha %d" % (type(erro).__name__, modulo, quadro.lineno)


def erro(lugar, erro):
    """Anota a falha no erro.txt, quando há onde, e devolve o que anotou. Não cria a pasta do painel."""
    dito = onde(erro)
    if lugar.guarda:
        with contextlib.suppress(Barrado, OSError):
            _trocar(_pasta(lugar.comum, "prumo", "painel", criar=False), "erro.txt", dito + "\n")
    return dito


def ler_erro(lugar):
    """(o que o erro.txt diz, a hora dele), ou None. O que não tem a forma do que se grava não se repete."""
    if not lugar.guarda:
        return None
    caminho = os.path.join(lugar.guarda, "erro.txt")
    try:
        quando = contrato.hora(os.lstat(caminho).st_mtime)
    except OSError:
        return None
    dito = "" if os.path.islink(caminho) else _ler(caminho).strip()
    return dito if ERRO.fullmatch(dito) else "erro sem descrição", quando


def apagar_erro(lugar):
    if lugar.guarda:
        with contextlib.suppress(OSError):
            os.remove(os.path.join(lugar.guarda, "erro.txt"))


def _gits(lugar):
    """A pasta do git de cada pasta de trabalho, e a do projeto por último: é a que tem a trava."""
    arvores = os.path.join(lugar.comum, "worktrees")
    gits = []
    if os.path.isdir(arvores) and not os.path.islink(arvores):
        gits = [os.path.join(arvores, n) for n in sorted(os.listdir(arvores))
                if not os.path.islink(os.path.join(arvores, n))]
    return list(dict.fromkeys(gits + [lugar.gitdir, lugar.comum]))


def ha(lugar):
    """Há pasta do painel em alguma pasta de trabalho deste projeto."""
    return bool(lugar.comum) and any(os.path.lexists(os.path.join(git, "prumo", "painel")) for git in _gits(lugar))


def remover(lugar):
    """Tira as pastas painel que o painel cria: a do projeto e a de cada pasta de trabalho, também a da que já não
    está no disco. Os fatos, o mapa e os escapes ficam; a pasta prumo que sobra vazia sai. Devolve (quantas saíram,
    por que o resto ficou)."""
    if not lugar.comum:
        return 0, []
    gits = _gits(lugar)
    saidas, ficaram = 0, []
    try:
        tem_trava = os.path.isdir(_pasta(lugar.comum, "prumo", "painel", criar=False))
    except Barrado:  # há um link no caminho: a volta abaixo diz qual, e não passa por ele
        tem_trava = False
    with trava(lugar, PRAZO_DE_REMOVER) if tem_trava else contextlib.nullcontext(True) as minha:
        if not minha:
            raise Ocupado("o painel está sendo desenhado agora")
        if tem_trava:  # o código primeiro: sem ele, nenhum gatilho começa outro desenho
            shutil.rmtree(lugar.codigo, ignore_errors=True)
        for git in gits:
            nome = os.path.relpath(os.path.join(git, "prumo", "painel"), lugar.comum)
            try:
                pasta = _pasta(git, "prumo", "painel", criar=False)
                if os.path.isdir(pasta):
                    shutil.rmtree(pasta)
                    saidas += 1
                    with contextlib.suppress(OSError):  # só sai vazia: a que tem o mapa ou os fatos fica
                        os.rmdir(os.path.dirname(pasta))
            except Barrado as motivo:
                ficaram.append(str(motivo))
            except OSError:
                ficaram.append("sem permissão para apagar %s, dentro da pasta do git" % nome)
    return saidas, list(dict.fromkeys(ficaram))
