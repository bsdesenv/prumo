"""O git como o painel o usa: só para ler, com prazo, sem pedir senha e sem deixar rastro.

Quem chama o painel pode ser um gancho do próprio git, que exporta GIT_DIR, GIT_INDEX_FILE e outras: sem limpar,
o comando leria o repositório errado. E um `git status` comum regrava o índice: aqui não.
"""
import os
import signal
import subprocess

# As que o `git rev-parse --local-env-vars` lista, e o teste confere esta lista contra a do git instalado. Ficam de
# fora a GIT_CONFIG_PARAMETERS e a GIT_CONFIG_COUNT, que a pessoa passa de propósito, como em todo o kit.
DO_REPOSITORIO = frozenset((
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_CONFIG", "GIT_OBJECT_DIRECTORY", "GIT_DIR", "GIT_WORK_TREE",
    "GIT_IMPLICIT_WORK_TREE", "GIT_GRAFT_FILE", "GIT_INDEX_FILE", "GIT_INTERNAL_SUPER_PREFIX", "GIT_NO_REPLACE_OBJECTS",
    "GIT_REPLACE_REF_BASE", "GIT_PREFIX", "GIT_SHALLOW_FILE", "GIT_COMMON_DIR"))
# Ninguém pergunta senha: nem o git no terminal, nem a janela do editor, nem a do ssh, nem a do gerenciador de
# credenciais. O que já está guardado continua valendo, e o comando de ssh que a pessoa configurou também.
SEM_PERGUNTA = {"GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "", "SSH_ASKPASS_REQUIRE": "never", "GCM_INTERACTIVE": "never"}

# Num clone parcial, até ler um arquivo antigo faz o git ir ao servidor. Sem protocolo nenhum aceito, ele não vai, e o
# que falta é o que não se sabe. Só a busca que a pessoa pediu usa a rede.
SEM_REDE = {"GIT_ALLOW_PROTOCOL": "none"}

# Nenhum gancho nem vigia do repositório roda daqui, e nenhuma preferência da pessoa muda a saída que se lê. Por isso,
# quem quer saber onde estão os ganchos do projeto pergunta com `config --local`: sem ele, a resposta é a daqui.
AJUSTES = ("core.quotePath=false", "core.fsmonitor=false", "core.hooksPath=" + os.devnull, "color.ui=false",
           "log.showSignature=false", "i18n.logOutputEncoding=UTF-8", "gc.auto=0", "maintenance.auto=false",
           "fetch.recurseSubmodules=false")


def ambiente(rede=False):
    """As variáveis com que o painel chama o git, e o validador, que também chama o git."""
    env = {k: v for k, v in os.environ.items() if k not in DO_REPOSITORIO}
    env.update(SEM_PERGUNTA, GIT_OPTIONAL_LOCKS="0", GIT_PAGER="cat", **({} if rede else SEM_REDE))
    return env


def _encerrar(processo):
    """Encerra o git e o que ele abriu (ssh, https, ajudante de senha), que estão no grupo dele."""
    try:
        os.killpg(processo.pid, signal.SIGKILL)
    except OSError:  # o grupo acabou neste instante
        pass
    processo.stdout.close()
    processo.wait()


class Repo:
    """Um repositório que o painel lê.

    pasta     a pasta de trabalho
    gitdir    o --git-dir, quando não é o que o git acha na pasta: é assim com o ambiente à parte
    remoto    como o git chama o servidor ("origin", "ambiente"), ou ""
    ramo      o branch do servidor em que o trabalho se junta, ou ""
    servidor  o endereço dele para mostrar, sem usuário, senha nem consulta, ou ""
    """

    def __init__(self, pasta, gitdir="", remoto="", ramo="", servidor=""):
        self.pasta, self.gitdir = pasta, gitdir
        self.remoto, self.ramo, self.servidor = remoto, ramo, servidor

    def rodar(self, *args, prazo=10, rede=False):
        """O que o git respondeu, sem a última quebra de linha. None quando ele falha, não existe ou passa do prazo:
        quem chama diz o que ficou sem saber. Só com `rede` ele fala com o servidor."""
        comando = ["git", "-C", self.pasta]
        for ajuste in AJUSTES:
            comando += ["-c", ajuste]
        if self.gitdir:
            comando += ["--git-dir=" + self.gitdir, "--work-tree=" + self.pasta]
        try:
            p = subprocess.Popen(comando + list(args), env=ambiente(rede), stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError:
            return None
        saida = None
        try:
            saida = p.communicate(timeout=prazo)[0]
        except subprocess.TimeoutExpired:
            return None
        finally:  # também no Ctrl+C de quem espera a busca
            if saida is None:
                _encerrar(p)
        return saida.decode("utf-8", "replace").rstrip("\n") if p.returncode == 0 else None
