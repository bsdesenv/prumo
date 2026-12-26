"""O contrato do prumo ambiente (AC-2306): caminhos, chaves, trailers, códigos de saída e o git do sobreposto.

Só a biblioteca padrão, e nada aqui grava no projeto. O sobreposto mora fora da árvore, em
$HOME/.prumo/ambientes/<nome>.git. git_sobreposto roda o git nele com --git-dir e --work-tree explícitos e sem
as VARIAVEIS_DO_PROJETO no ambiente do processo filho, para não cruzar com o git do projeto quando o comando roda
dentro de um hook.

Os scripts das frentes (pecas/scripts/frentes/) leem o ambiente sem passar por este módulo: a chave prumo.ambiente, os
arquivos prumo/caminhos e prumo/juncao do git-dir, o HEAD e refs/remotes/ambiente/main. Quem mudar um deles muda os dois
lados. Do receber eles leem também a saída: 0 ou 3, o servidor foi consultado (sem remoto não há o que consultar); 1 ou
4, não foi. O receber --so-busca só busca, e sai 0, 1 ou 4.
"""

import hashlib
import os
import subprocess

# Variáveis que o git do projeto pode deixar no ambiente (um hook as traz): saem do processo do sobreposto. São as de
# `git rev-parse --local-env-vars`, menos as de configuração (GIT_CONFIG*), que a pessoa passa de propósito.
VARIAVEIS_DO_PROJETO = (
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_COMMON_DIR", "GIT_DIR", "GIT_GRAFT_FILE", "GIT_IMPLICIT_WORK_TREE",
    "GIT_INDEX_FILE", "GIT_NO_REPLACE_OBJECTS", "GIT_OBJECT_DIRECTORY", "GIT_PREFIX", "GIT_REPLACE_REF_BASE",
    "GIT_SHALLOW_FILE", "GIT_WORK_TREE")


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
    ARQ_NO_CODIGO = "prumo/no-codigo"  # "<blob><TAB><hora><TAB><caminho>" terminado em NUL: a cópia vista do código
    ARQ_SAIU = "prumo/saiu"  # os caminhos, cada um com NUL, que o post-checkout viu fora da pasta

    # O mapa de tarefas dentro do ambiente, relativo à raiz do projeto.
    MAPA_TAREFAS = "docs/plans/mapa-tarefas.tsv"

    @staticmethod
    def nome_do_sobreposto(projeto):
        """O nome da pasta do projeto, um hífen e 8 hexadecimais do sha1 do caminho real."""
        real = os.path.realpath(projeto)
        curto = hashlib.sha1(real.encode("utf-8")).hexdigest()[:8]
        return f"{os.path.basename(real)}-{curto}"

    @classmethod
    def git_sobreposto(cls, gitdir, projeto, *args, **mais):
        """Roda o git no sobreposto, com --git-dir e --work-tree explícitos e o ambiente limpo. Devolve o CompletedProcess.
        `mais` são variáveis do git que este comando leva (o índice temporário e a assinatura do enviar --so)."""
        return subprocess.run(
            # o monitor de arquivos da pessoa não roda, nem decide o que mudou
            ["git", "--git-dir", gitdir, "--work-tree", projeto, "-c", "core.fsmonitor=false", *args],
            env=dict(_ambiente_limpo(), **mais),
            capture_output=True,
            text=True,
            errors="surrogateescape",  # nome de arquivo que não é UTF-8 não derruba o comando
            check=False,
        )
