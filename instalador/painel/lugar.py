"""De onde o painel lê cada coisa: a raiz do projeto, a pasta dos planos, onde mora cada parte do ambiente e os
repositórios que as guardam.

Nada aqui lança nem grava: o que não deu para saber vai aos `limites` do Lugar, sem caminho desta máquina.
"""
import glob
import json
import os
import re
import shutil

from .contrato import LUGARES, PARTES, Lugar
from .git import Repo

# Os caminhos de cada parte, os mesmos grupos do instalador, que o teste confere.
CAMINHOS = {
    "spec": ("spec",),
    "planos": ("docs/plans", "spec/estado.md"),
    "agente": (".claude", ".opencode", ".mcp.json", "opencode.json"),
    "instrucoes": ("CLAUDE.md", "AGENTS.md"),
}
PASTAS_DE_PLANOS = ("docs/plans", "spec/features")


def _texto(*caminho):
    """O conteúdo de um arquivo; None quando ele não existe, e "" quando não dá para ler."""
    arquivo = os.path.join(*caminho)
    if not os.path.isfile(arquivo):
        return None
    try:
        with open(arquivo, encoding="utf-8") as f:
            return f.read()
    except (OSError, ValueError):
        return ""


def _tem_repositorio(pasta):
    while not os.path.exists(os.path.join(pasta, ".git")):
        acima = os.path.dirname(pasta)
        if acima == pasta:
            return False
        pasta = acima
    return True


def _pasta_do_git(repo, qual):
    dita = repo.rodar("rev-parse", qual)
    return os.path.realpath(os.path.join(repo.pasta, dita)) if dita else ""


def _planos(pasta):
    """Em quais das pastas de planos há plano."""
    return {rel for rel in PASTAS_DE_PLANOS
            if any(os.path.basename(a) != "README.md"
                   for a in glob.glob(os.path.join(glob.escape(pasta), rel, "*.md")))}


def endereco(url):
    """O servidor como se mostra: host e caminho, sem usuário, senha, porta nem consulta. Vira "" o que é caminho
    desta máquina e o que não se lê com certeza: na dúvida, um pedaço de senha sairia junto."""
    url = url.strip()
    if re.search(r"[\s\x00-\x1f\x7f]", url) or re.match(r"[\w+.-]+::", url):
        return ""
    completo = re.match(r"([A-Za-z][\w+.-]*)://([^/?#]*)([^?#]*)(.*)", url)
    if completo:
        esquema, autoridade, caminho, consulta = completo.groups()
        partes = re.fullmatch(r"([A-Za-z0-9._-]+|\[[0-9A-Fa-f:.]+\])(:\d*)?", autoridade.rpartition("@")[2])
        host = partes.group(1) if partes and esquema.lower() != "file" else ""
    else:  # a forma curta do ssh, usuario@host:caminho; com "/" antes do ":", é uma pasta
        curto = None if url.startswith((".", "~")) else re.match(r"([^/:]+):([^?#]*)(.*)", url)
        if not curto:
            return ""
        antes, caminho, consulta = curto.groups()
        partes = re.fullmatch(r"[A-Za-z0-9._-]+", antes.rpartition("@")[2])
        host = partes.group() if partes else ""
    # uma "@" depois do host é senha com "/", "?" ou "#" sem escape, que partiu o endereço no lugar errado
    if not host or "@" in caminho + consulta:
        return ""
    caminho = caminho.strip("/")
    return "%s/%s" % (host, caminho) if caminho else host


def _servidor(repo):
    return endereco(repo.rodar("remote", "get-url", repo.remoto) or "")


def _ramo(repo, principal):
    """O branch em que o trabalho se junta, pela regra do kit: o `integracao:` do convencoes.md e, sem ele, o
    desenv, se o servidor tem um."""
    dito = re.search(r"(?m)^integracao:[ \t]*([\w./-]+)[ \t\r]*$", _texto(principal, "spec", "convencoes.md") or "")
    if dito and dito.group(1) != "-":
        return dito.group(1)
    tem = repo.rodar("rev-parse", "--verify", "-q", "refs/remotes/%s/desenv" % repo.remoto)
    return "desenv" if tem else ""


def _onde(parte, destinos, repos, principal):
    """O lugar que o kit.json declara; sem ele, o que o git e o disco mostram."""
    if destinos.get(parte) in LUGARES[:3]:
        return destinos[parte]
    for lugar, repo in repos:
        if repo and repo.rodar("ls-files", "--", *CAMINHOS[parte]):
            return lugar
    return "maquina" if any(os.path.exists(os.path.join(principal, c)) for c in CAMINHOS[parte]) else ""


def _validador():
    """O verificar-plano.sh que veio com este pacote: no kit ou na cópia que os gatilhos rodam."""
    aqui = os.path.dirname(os.path.abspath(__file__))
    for rel in ("../../pecas/scripts/verificar-plano.sh", "../verificar-plano.sh"):
        caminho = os.path.normpath(os.path.join(aqui, rel))
        if os.path.isfile(caminho):
            return caminho
    return ""


def achar(pasta):
    """O Lugar do projeto em que a pasta está."""
    pasta = os.path.realpath(pasta)
    limites = []

    def faltou(onde, texto):
        limites.append({"onde": onde, "texto": texto})

    topo = Repo(pasta).rodar("rev-parse", "--show-toplevel")
    raiz = os.path.realpath(topo) if topo else pasta
    # mae: a pasta principal do projeto, que numa segunda pasta de trabalho não é a raiz
    principal = mae = raiz
    gitdir, comum, projeto, aparte = "", "", None, None
    if topo:
        projeto = Repo(raiz)
        gitdir, comum = _pasta_do_git(projeto, "--git-dir"), _pasta_do_git(projeto, "--git-common-dir")
        if gitdir != comum:
            primeira = (projeto.rodar("worktree", "list", "--porcelain") or "").split("\n")[0]
            if primeira.startswith("worktree "):
                mae = os.path.realpath(primeira[len("worktree "):])
                aqui, la = _planos(raiz), _planos(mae)
                if la - aqui:
                    principal = mae
                elif not aqui:
                    faltou("planos", "Não há plano nesta pasta de trabalho nem na principal do projeto. As outras "
                           "pastas de trabalho não foram olhadas.")
        dito = projeto.rodar("config", "--local", "--get", "prumo.ambiente")
        if dito:
            guardado = os.path.join(raiz, dito)
            if os.path.isdir(guardado):
                aparte = Repo(mae, gitdir=guardado)
            else:
                faltou("ambiente à parte", "O repositório à parte deste projeto não foi achado neste computador.")
    elif not shutil.which("git"):
        faltou("git", "O git não foi achado neste computador.")
    elif _tem_repositorio(pasta):
        faltou("git", "A pasta tem um repositório, mas o git não conseguiu abrir. O comando git status diz o motivo.")

    if projeto:
        nomes = (projeto.rodar("remote") or "").split("\n")
        projeto.remoto = "origin" if "origin" in nomes else nomes[0] if len(nomes) == 1 else ""
        if projeto.remoto:
            projeto.ramo, projeto.servidor = _ramo(projeto, principal), _servidor(projeto)
    if aparte and "ambiente" in (aparte.rodar("remote") or "").split("\n"):
        aparte.remoto, aparte.ramo = "ambiente", "main"
        aparte.servidor = _servidor(aparte)

    texto = _texto(principal, "spec", "_fontes", "kit.json")
    try:
        kit = {} if texto is None else json.loads(texto)
    except (ValueError, RecursionError):
        kit = None
    if not isinstance(kit, dict):
        faltou("spec/_fontes/kit.json", "O arquivo não pôde ser lido: a versão do prumo e o lugar de cada parte não "
               "vieram dele.")
        kit = {}
    escolhas = kit.get("git")
    destinos = escolhas.get("destinos") if isinstance(escolhas, dict) else None
    repos = (("projeto", Repo(principal) if projeto else None), ("aparte", aparte))
    onde = {parte: _onde(parte, destinos if isinstance(destinos, dict) else {}, repos, principal)
            for parte in PARTES}

    validador = _validador()
    if not validador:
        faltou("planos", "O verificador de planos não veio com o painel: as tarefas não podem ser lidas.")
    versao = kit.get("versao")
    return Lugar(raiz, principal=principal, nome=os.path.basename(mae), gitdir=gitdir, comum=comum, onde=onde,
                 projeto=projeto, aparte=aparte, kit=versao if isinstance(versao, str) else "", validador=validador,
                 limites=limites)
