"""O que o clonar e o receber olham e acertam no projeto, fora do repositório à parte: o que o git do código ainda
versiona nesta cópia, e o ./prumo. O atalho não viaja no ambiente: cada computador ganha o seu do pacote que roda.
"""
import os
import subprocess

from instalador import atalho as atalho_mod
from instalador import git as git_do_kit
from instalador import respostas
from instalador.ambiente.contrato import ContratoAmbiente as C
from instalador.ambiente.contrato import VARIAVEIS_DO_PROJETO
from instalador.borda import diagnostico, fonte

KIT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def env_limpo():
    return {k: v for k, v in os.environ.items() if k not in VARIAVEIS_DO_PROJETO}


def git_do_projeto(projeto, *args):
    return subprocess.run(["git", "-C", projeto, *args], env=env_limpo(), capture_output=True, text=True,
                          check=False)


def no_git_do_codigo(projeto, caminhos):
    """Os caminhos que o git do código ainda versiona nesta cópia."""
    r = git_do_projeto(projeto, "--literal-pathspecs", "ls-files", "-z", "--", *caminhos) if caminhos else None
    return sorted(filter(None, r.stdout.split("\0"))) if r and not r.returncode else []


def com_o_atalho(codigo, projeto):
    """Depois de um clonar ou de um receber que deu certo, o ./prumo: pela conta do atualizar, o que falta entra, a
    cópia de uma versão anterior do kit é trocada e a editada fica; o exclude acompanha. Em dia, não escreve nada.
    Devolve o código recebido: o ambiente já chegou, e a falha do atalho só é dita."""
    if codigo == C.SAIDA_FEITO:
        real = os.path.realpath(projeto)
        try:
            fonte.usar(KIT)
            diagnostico.repor(real, respostas.ler_kit_json(real), atalho_mod.ATALHO)
            git_do_kit.acertar_atalho(real, True)
        except OSError as erro:
            print(f"aviso: não deu para pôr o ./prumo no projeto: {erro}")
    return codigo
