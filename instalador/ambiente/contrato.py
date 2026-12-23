"""O contrato do prumo ambiente (AC-2306): caminhos, chaves, trailers, códigos de saída e o git do sobreposto.

Só a biblioteca padrão, e nada aqui grava no projeto. O sobreposto mora fora da árvore, em
$HOME/.prumo/ambientes/<nome>.git. git_sobreposto roda o git nele com --git-dir e --work-tree explícitos e sem
GIT_DIR, GIT_WORK_TREE e GIT_INDEX_FILE no ambiente do processo filho, para não cruzar com o git do projeto
quando o comando roda dentro de um hook.
"""

import hashlib
import os
import subprocess

# Variáveis que o git do projeto pode deixar no ambiente (um hook as traz): saem do processo do sobreposto.
VARIAVEIS_DO_PROJETO = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")


class _Base:
    """BASE lido a cada acesso, para seguir o HOME do momento da leitura."""

    def __get__(self, obj, cls=None):
        return os.path.join(os.path.expanduser("~"), ".prumo", "ambientes")


def _ambiente_limpo():
    """Uma cópia do ambiente do processo sem as variáveis do git do projeto. O os.environ não muda."""
    env = dict(os.environ)
    for var in VARIAVEIS_DO_PROJETO:
        env.pop(var, None)
    return env


class ContratoAmbiente:
    """As constantes e as funções que o comando, a varredura, a ponte e o validador compartilham."""

    BASE = _Base()

    CHAVE_AMBIENTE = "prumo.ambiente"
    CHAVE_PROJETO = "prumo.projeto"
    REMOTO = "ambiente"
    RAMO = "main"

    TRAILER_HEAD = "Codigo-HEAD"
    TRAILER_ORIGEM = "Codigo-Origem"
    TRAILER_INTEGRACAO = "Codigo-Integracao"

    # Os códigos de saída do comando (plano 151226, "Os códigos de saída").
    SAIDA_FEITO = 0
    SAIDA_RECUSADO = 1
    SAIDA_USO = 2
    SAIDA_OUTRO_ANDOU = 3
    SAIDA_SERVIDOR_FORA = 4

    # Os arquivos do git-dir do sobreposto, relativos a ele.
    ARQ_CAMINHOS = "prumo/caminhos"
    ARQ_TERMOS = "prumo/termos"
    ARQ_ACEITOS = "prumo/aceitos"
    ARQ_ESCAPES = "prumo/escapes"
    ARQ_REMOTO_CONFIRMADO = "prumo/remoto-confirmado"

    # O mapa de tarefas dentro do ambiente, relativo à raiz do projeto.
    MAPA_TAREFAS = "docs/plans/mapa-tarefas.tsv"

    @staticmethod
    def nome_do_sobreposto(projeto):
        """O nome da pasta do projeto, um hífen e 8 hexadecimais do sha1 do caminho real."""
        real = os.path.realpath(projeto)
        curto = hashlib.sha1(real.encode("utf-8")).hexdigest()[:8]
        return f"{os.path.basename(real)}-{curto}"

    @classmethod
    def git_sobreposto(cls, gitdir, projeto, *args):
        """Roda o git no sobreposto, com --git-dir e --work-tree explícitos e o ambiente limpo. Devolve o CompletedProcess."""
        return subprocess.run(
            # o monitor de arquivos da pessoa não roda, nem decide o que mudou
            ["git", "--git-dir", gitdir, "--work-tree", projeto, "-c", "core.fsmonitor=false", *args],
            env=_ambiente_limpo(),
            capture_output=True,
            text=True,
            errors="surrogateescape",  # nome de arquivo que não é UTF-8 não derruba o comando
            check=False,
        )
