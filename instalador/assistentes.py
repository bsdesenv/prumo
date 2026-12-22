"""Assistentes desta máquina: o binário de cada runtime no PATH, a extensão do Claude Code no editor e o que
cada binário responde ao --version. O terminal pergunta por aqui; a tela e a borda só leem.

PRUMO_CLAUDE e PRUMO_OPENCODE trocam o binário, e PRUMO_SEM_DETECCAO desliga a busca: nada é achado.
"""
import glob
import os
import re
import shutil
import signal
import subprocess
import tempfile

LIMITE_VERSAO = 10  # segundos: o binário que não responde até aqui não é oferecido
VARIAVEIS = {"claude": "PRUMO_CLAUDE", "opencode": "PRUMO_OPENCODE"}
_VERSOES = {}  # caminho do binário -> resposta do --version, guardada durante o processo


def _sem_deteccao():
    return bool(os.environ.get("PRUMO_SEM_DETECCAO"))


def binario(runtime):
    """O caminho do binário do runtime no PATH, ou None. PRUMO_CLAUDE e PRUMO_OPENCODE trocam o nome."""
    if _sem_deteccao():
        return None
    return shutil.which(os.environ.get(VARIAVEIS[runtime]) or runtime)


def extensao_do_claude():
    """A pasta da extensão do Claude Code no editor (~/.<editor>/extensions/anthropic.claude-code-*), ou None."""
    if _sem_deteccao():
        return None
    padrao = os.path.join(glob.escape(os.path.expanduser("~")), ".*", "extensions", "anthropic.claude-code-*")
    for pasta in sorted(glob.glob(padrao)):
        if os.path.isdir(pasta):
            return pasta
    return None


def no_editor():
    """O instalador roda no terminal do editor (TERM_PROGRAM=vscode, que vale também para o Cursor) e a
    extensão do Claude Code está instalada."""
    return os.environ.get("TERM_PROGRAM") == "vscode" and extensao_do_claude() is not None


def na_maquina():
    """Os runtimes achados nesta máquina: o binário no PATH e, para o Claude Code, também a extensão.
    Não roda o --version: é o que a primeira tela usa."""
    if _sem_deteccao():
        return []
    achados = []
    if binario("claude") or extensao_do_claude():
        achados.append("claude")
    if binario("opencode"):
        achados.append("opencode")
    return achados


def _matar_grupo(p):
    """Mata o processo e os filhos dele, que ficam no mesmo grupo (a sessão nova do start_new_session)."""
    try:
        os.killpg(p.pid, signal.SIGKILL)
    except OSError:
        pass
    p.wait()


def _perguntar_versao(caminho):
    """A saída do --version, sem as bordas, ou None: erro ao abrir, código diferente de zero ou limite
    estourado. A saída vai a um arquivo, e não a um pipe: um neto com o pipe aberto não prende a leitura."""
    with tempfile.TemporaryFile() as saida:
        try:
            p = subprocess.Popen([caminho, "--version"], stdin=subprocess.DEVNULL, stdout=saida,
                                 stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError:
            return None
        try:
            codigo = p.wait(timeout=LIMITE_VERSAO)
        except subprocess.TimeoutExpired:
            _matar_grupo(p)
            return None
        except BaseException:  # o Ctrl+C na espera não deixa o processo para trás
            _matar_grupo(p)
            raise
        saida.seek(0)
        texto = saida.read().decode("utf-8", "replace").strip()
    return texto if codigo == 0 else None


def versao(runtime):
    """O que o binário do runtime diz no --version, ou None quando não responde. A resposta fica guardada
    pelo caminho, para o mesmo binário não ser perguntado duas vezes."""
    caminho = binario(runtime)
    if caminho is None:
        return None
    if caminho not in _VERSOES:
        _VERSOES[caminho] = _perguntar_versao(caminho)
    return _VERSOES[caminho]


def opencode_2x(saida):
    """True quando a saída do --version é do OpenCode 2.x ou mais nova. O kit é da linha 1.x, e a 2.x some
    sem erro com o que ele usa; por isso a conta mora aqui, para o atualizar e o instalador."""
    m = re.match(r"\s*v?(\d+)\.", saida or "")
    return bool(m) and int(m.group(1)) >= 2


def para_abrir(runtimes):
    """Os escolhidos que respondem ao --version, na ordem recebida, sem o OpenCode 2.x."""
    abrir = []
    for runtime in runtimes:
        v = versao(runtime)
        if v is not None and not (runtime == "opencode" and opencode_2x(v)):
            abrir.append(runtime)
    return abrir


def nao_respondem(runtimes):
    """Os escolhidos com binário no PATH que não respondem ao --version."""
    return [runtime for runtime in runtimes if binario(runtime) and versao(runtime) is None]


def nao_achados(runtimes):
    """Os escolhidos sem binário. O Claude Code com a extensão no editor está achado, e não entra aqui."""
    if _sem_deteccao():
        return []
    return [runtime for runtime in runtimes
            if not binario(runtime) and not (runtime == "claude" and extensao_do_claude())]
