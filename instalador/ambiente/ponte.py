"""A ponte do prumo ambiente (AC-2314, AC-2316): os trailers de cada commit do salvar e o mapa publicado.

Só a biblioteca padrão, o contrato e a gravação atômica da borda. Nada aqui grava no projeto, exceto
publicar_mapa, que grava o docs/plans/mapa-tarefas.tsv do próprio projeto (a árvore de trabalho do sobreposto)
e só quando o grupo planos está em aparte. O git do código roda com o ambiente limpo, como o do sobreposto, para não cruzar
com o git de um hook.

Vazio quer dizer "sem código ainda": sem commit o Codigo-HEAD sai vazio; sem origin o Codigo-Origem e o
Codigo-Integracao saem vazios. Nenhuma função devolve usuário, token, porta, consulta nem `.git` de URL.
"""

import os
import re
import subprocess

from instalador.ambiente.contrato import ContratoAmbiente, VARIAVEIS_DO_PROJETO
from instalador.borda.gravacao import gravar_texto

SHA_RE = re.compile(r"[0-9a-f]{7,40}")
TAREFA_RE = re.compile(r"T-[0-9]+")
SCP_RE = re.compile(r"(?:[^@/]*@)?([^:/]+):(.+)")

INTEGRACAO_PADRAO = "desenv"
ARQ_CONVENCOES = os.path.join("spec", "convencoes.md")
PREFIXO_INTEGRACAO = "integracao:"


def _git_do_codigo(projeto, *args):
    """Roda o git no projeto com o ambiente sem as variáveis do git do hook, sem subir para fora dele."""
    env = {k: v for k, v in os.environ.items() if k not in VARIAVEIS_DO_PROJETO}
    env["GIT_CEILING_DIRECTORIES"] = os.path.dirname(os.path.realpath(projeto))
    return subprocess.run(["git", "-C", projeto, *args], env=env, capture_output=True, text=True, check=False)


def _caminho_local(caminho, base):
    """Um caminho local, relativo ao projeto quando não é absoluto, no caminho real."""
    if base and not os.path.isabs(caminho):
        caminho = os.path.join(base, caminho)
    return os.path.realpath(caminho)


class Ponte:
    """Os três trailers (Codigo-HEAD, Codigo-Origem, Codigo-Integracao) e o mapa publicado do projeto."""

    @staticmethod
    def origem_normalizada(url, base=""):
        """`host/caminho` do remoto, sem usuário, senha, porta, consulta, fragmento nem `.git`.

        https com usuário e senha, ssh://, e a forma git@host:caminho dão o mesmo resultado. Um caminho
        local (ou file://) devolve o caminho real. URL vazia devolve "".
        """
        url = (url or "").strip()
        if not url:
            return ""
        if "://" in url:
            esquema, resto = url.split("://", 1)
            if esquema.lower() == "file":
                return _caminho_local(resto, base)
            i = resto.find("/")
            autoridade, caminho = (resto, "") if i < 0 else (resto[:i], resto[i:])
            hospedeiro = autoridade.rsplit("@", 1)[-1]
            if hospedeiro.startswith("["):
                hospedeiro = hospedeiro[1:].split("]", 1)[0]
            else:
                hospedeiro = hospedeiro.split(":", 1)[0]
            caminho = caminho.split("?", 1)[0].split("#", 1)[0]
        else:
            casou = SCP_RE.fullmatch(url)
            if casou is None:
                return _caminho_local(url, base)
            hospedeiro, caminho = casou.group(1), casou.group(2)
        caminho = caminho.strip("/")
        if caminho.endswith(".git"):
            caminho = caminho[:-len(".git")].strip("/")
        return "/".join(p for p in (hospedeiro, caminho) if p)

    @staticmethod
    def integracao(projeto):
        """A linha `integracao:` do spec/convencoes.md, a mesma que o frentes/comum.sh lê. Sem ela, vale desenv."""
        caminho = os.path.join(projeto, ARQ_CONVENCOES)
        valor = ""
        if os.path.isfile(caminho):
            with open(caminho, encoding="utf-8", errors="replace") as f:
                for linha in f:
                    if linha.startswith(PREFIXO_INTEGRACAO):
                        valor = linha[len(PREFIXO_INTEGRACAO):].lstrip(" \t").rstrip(" \t\r\n")
                        break
        return valor if valor and valor != "-" else INTEGRACAO_PADRAO

    @staticmethod
    def codigo_head(projeto):
        """O sha do HEAD do código, ou "" quando o projeto não tem commit."""
        r = _git_do_codigo(projeto, "rev-parse", "--verify", "-q", "HEAD^{commit}")
        sha = r.stdout.strip() if r.returncode == 0 else ""
        return sha if SHA_RE.fullmatch(sha) and len(sha) == 40 else ""

    @staticmethod
    def codigo_origem(projeto):
        """O `host/caminho` do origin do código, ou "" quando não há origin."""
        r = _git_do_codigo(projeto, "remote", "get-url", "origin")
        if r.returncode != 0:
            return ""
        return Ponte.origem_normalizada(r.stdout.strip(), base=projeto)

    @staticmethod
    def trailers(projeto):
        """Os três trailers, pelos nomes do contrato. Sem origin, a origem e a integração saem vazias."""
        origem = Ponte.codigo_origem(projeto)
        return {
            ContratoAmbiente.TRAILER_HEAD: Ponte.codigo_head(projeto),
            ContratoAmbiente.TRAILER_ORIGEM: origem,
            ContratoAmbiente.TRAILER_INTEGRACAO: Ponte.integracao(projeto) if origem else "",
        }

    @staticmethod
    def caminho_mapa_local(projeto):
        """`<git-common-dir>/prumo/mapa`, o mapa local do hook post-commit, ou "" sem repositório."""
        r = _git_do_codigo(projeto, "rev-parse", "--git-common-dir")
        comum = r.stdout.strip() if r.returncode == 0 else ""
        if not comum:
            return ""
        if not os.path.isabs(comum):
            comum = os.path.join(projeto, comum)
        return os.path.join(comum, "prumo", "mapa")

    @staticmethod
    def _sha_em_remoto(projeto, sha):
        """Verdade quando o sha está em algum refs/remotes/ do código."""
        r = _git_do_codigo(projeto, "for-each-ref", "--count=1", "--format=%(refname)",
                           f"--contains={sha}", "refs/remotes/")
        return r.returncode == 0 and r.stdout.strip() != ""

    @staticmethod
    def tarefas_publicadas(projeto):
        """As linhas (tarefa, sha) do mapa local cujo sha está em refs/remotes/, sem repetir a mesma linha."""
        caminho = Ponte.caminho_mapa_local(projeto)
        if not caminho or not os.path.isfile(caminho):
            return []
        vistas = set()
        saida = []
        with open(caminho, encoding="utf-8", errors="replace") as f:
            for linha in f:
                partes = linha.rstrip("\r\n").split("\t")
                if len(partes) != 2:
                    continue
                tarefa, sha = partes
                if not TAREFA_RE.fullmatch(tarefa) or not SHA_RE.fullmatch(sha):
                    continue
                par = (tarefa, sha)
                if par in vistas or not Ponte._sha_em_remoto(projeto, sha):
                    continue
                vistas.add(par)
                saida.append(par)
        return saida

    @staticmethod
    def publicar_mapa(projeto, planos_em_aparte):
        """Acrescenta ao docs/plans/mapa-tarefas.tsv do projeto as tarefas publicadas que ainda não estão lá.

        Devolve as linhas novas. Sem o grupo planos em aparte, não grava nada. O mapa local não muda.
        """
        if not planos_em_aparte:
            return []
        destino = os.path.join(projeto, ContratoAmbiente.MAPA_TAREFAS)
        existentes = []
        if os.path.isfile(destino):
            with open(destino, encoding="utf-8", errors="replace") as f:
                existentes = [linha.rstrip("\r\n") for linha in f if linha.strip()]
        vistas = set(existentes)
        novas = []
        for tarefa, sha in Ponte.tarefas_publicadas(projeto):
            linha = f"{tarefa}\t{sha}"
            if linha not in vistas:
                vistas.add(linha)
                novas.append(linha)
        if novas:
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            gravar_texto(destino, "".join(linha + "\n" for linha in existentes + novas), newline="\n")
        return novas
