"""O sobreposto do prumo ambiente (AC-2303, AC-2311, AC-2318): o repositório à parte dos caminhos aparte.

O git-dir mora em ContratoAmbiente.BASE/<nome>, fora da árvore do projeto, e a árvore de trabalho é o próprio
projeto. A ligação fica dos dois lados, fora de qualquer árvore: prumo.ambiente no .git/config local do projeto,
e core.worktree, core.bare, status.showUntrackedFiles e prumo.projeto no git-dir. Nenhum .git novo entra na
pasta do projeto.

Só a biblioteca padrão, o contrato e os destinos. Todo git do sobreposto passa por
ContratoAmbiente.git_sobreposto; o git que lê a ligação do projeto roda sem as variáveis do git de um hook.
regravar copia os ganchos e a varredura do pacote para o git-dir, com +x.
"""

import json
import os
import stat
import subprocess

from instalador import destinos as D
from instalador.ambiente.contrato import ContratoAmbiente, VARIAVEIS_DO_PROJETO

C = ContratoAmbiente
AQUI = os.path.dirname(os.path.abspath(__file__))
GANCHOS = os.path.join(AQUI, "ganchos")
GANCHOS_COPIADOS = ("pre-commit", "pre-push")
VARREDURA = "varredura.py"
ARQ_KIT = os.path.join("spec", "_fontes", "kit.json")
CHAVE_DESTINOS = "destinos"
CHAVE_RESUMO = "resumo"
MODO_EXECUTAVEL = 0o755
MODO_TEXTO = 0o644
SAIDA_SEM_CHAVE = 5  # git config --unset de uma chave que não existe


class ErroSobreposto(ValueError):
    """O sobreposto recusado, com o motivo. Nada é gravado depois do ponto de recusa."""


def _env_limpo():
    """O ambiente do processo sem as variáveis do git do projeto (um hook as traz). O os.environ não muda."""
    return {k: v for k, v in os.environ.items() if k not in VARIAVEIS_DO_PROJETO}


def _git_do_projeto(projeto, *args):
    """Roda o git na pasta do projeto, com o ambiente limpo. Devolve o CompletedProcess."""
    return subprocess.run(["git", "-C", projeto, *args], env=_env_limpo(), capture_output=True, text=True,
                          check=False)


def _conferir(r, motivo):
    """Levanta ErroSobreposto com o motivo e a saída do git, quando o comando falhou."""
    if r.returncode:
        raise ErroSobreposto(f"{motivo}: {r.stderr.strip()}")


def _e_raiz_git(projeto):
    """True quando a pasta é a raiz do próprio repositório: a ligação mora no .git/config dela."""
    r = _git_do_projeto(projeto, "rev-parse", "--show-toplevel")
    return r.returncode == 0 and os.path.realpath(r.stdout.strip()) == os.path.realpath(projeto)


def _tem_head(gitdir):
    """True quando o git-dir já foi iniciado (há HEAD)."""
    return os.path.isfile(os.path.join(gitdir, "HEAD"))


def ligado(projeto):
    """O git-dir que o projeto aponta (prumo.ambiente no .git/config local), ou None."""
    if not _e_raiz_git(projeto):
        return None
    r = _git_do_projeto(projeto, "config", "--local", "--get", C.CHAVE_AMBIENTE)
    valor = r.stdout.strip()
    return valor if r.returncode == 0 and valor else None


def _escrever(caminho, dados, modo=None):
    """Grava os bytes por troca de arquivo (tmp e os.replace), sem deixar o arquivo pela metade. Sem modo,
    mantém o do arquivo que já existe, ou 0644."""
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    if modo is None:
        modo = stat.S_IMODE(os.stat(caminho).st_mode) if os.path.exists(caminho) else MODO_TEXTO
    tmp = caminho + ".tmp"
    with open(tmp, "wb") as f:
        f.write(dados)
    os.chmod(tmp, modo)
    os.replace(tmp, caminho)


def _copiar(origem, destino):
    """Copia um gancho ou a varredura ao git-dir, executável."""
    with open(origem, "rb") as f:
        _escrever(destino, f.read(), MODO_EXECUTAVEL)


def _iniciar(gitdir, real):
    """Cria o git-dir vazio e aponta o HEAD para o ramo do sobreposto. Só roda quando não há HEAD."""
    os.makedirs(os.path.dirname(gitdir), exist_ok=True)
    r = subprocess.run(["git", "init", "--bare", "-q", gitdir], env=_env_limpo(), capture_output=True,
                       text=True, check=False)
    _conferir(r, "não deu para criar o repositório do ambiente")
    _conferir(C.git_sobreposto(gitdir, real, "symbolic-ref", "HEAD", "refs/heads/" + C.RAMO),
              "não deu para pôr o ramo no repositório do ambiente")


def _configurar(gitdir, real):
    """A ligação do lado do sobreposto. Chamado de novo, confere e conserta (o projeto que mudou de pasta)."""
    ajustes = (("core.bare", "false"), ("core.worktree", real), ("status.showUntrackedFiles", "no"),
               (C.CHAVE_PROJETO, real))
    for chave, valor in ajustes:
        _conferir(C.git_sobreposto(gitdir, real, "config", "--local", chave, valor), f"{chave} não gravou")


def _outro_dono(gitdir, real):
    """True quando o git-dir é de outra pasta que ainda existe e aponta para ele: uma cópia do projeto não rouba
    o sobreposto do original. Um projeto movido (a pasta antiga sumiu) não conta."""
    antigo = C.git_sobreposto(gitdir, real, "config", "--get", C.CHAVE_PROJETO).stdout.strip()
    return bool(antigo) and antigo != real and os.path.isdir(antigo) and ligado(antigo) == gitdir


def _gitdir_para(projeto, real):
    """O git-dir do projeto: o que a ligação aponta, se ainda existe e não é de outra pasta viva; senão, o do nome."""
    antigo = ligado(projeto)
    if antigo and _tem_head(antigo) and not _outro_dono(antigo, real):
        return antigo
    return os.path.join(C.BASE, C.nome_do_sobreposto(projeto))


def copiar_ganchos(gitdir):
    """Os dois ganchos e a varredura, do pacote para o git-dir."""
    for nome in GANCHOS_COPIADOS:
        _copiar(os.path.join(GANCHOS, nome), os.path.join(gitdir, "hooks", nome))
    _copiar(os.path.join(AQUI, VARREDURA), os.path.join(gitdir, "hooks", VARREDURA))


def regravar(gitdir, destinos, grupos=None):
    """Põe de volta os ganchos, a varredura, o info/exclude e o prumo/caminhos do git-dir, a partir dos destinos."""
    grupos = grupos or D.GRUPOS_PADRAO
    negacoes = "\n".join(D.negacoes_sobreposto(destinos, grupos)) + "\n"
    caminhos = "\n".join(D.caminhos_aparte(destinos, grupos)) + "\n"
    copiar_ganchos(gitdir)
    _escrever(os.path.join(gitdir, "info", "exclude"), negacoes.encode("utf-8"), MODO_TEXTO)
    _escrever(os.path.join(gitdir, C.ARQ_CAMINHOS), caminhos.encode("utf-8"), MODO_TEXTO)


def criar(projeto, destinos, grupos=None):
    """Cria ou religa o sobreposto do projeto e devolve o git-dir. Idempotente: de novo, não recria o git-dir,
    confere e conserta a ligação (o projeto que mudou de pasta) e grava os ganchos de novo."""
    grupos = grupos or D.GRUPOS_PADRAO
    D.negacoes_sobreposto(destinos, grupos)  # valida antes de tocar em nada: levanta ErroDestinos
    real = os.path.realpath(projeto)
    if not _e_raiz_git(projeto):
        raise ErroSobreposto(f"{real} não é a raiz de um repositório git: a ligação do ambiente fica no "
                             ".git/config do projeto, então rode o git init nele antes")
    gitdir = _gitdir_para(projeto, real)
    if not _tem_head(gitdir):
        _iniciar(gitdir, real)
    _configurar(gitdir, real)
    regravar(gitdir, destinos, grupos)
    _conferir(_git_do_projeto(projeto, "config", "--local", C.CHAVE_AMBIENTE, gitdir), "a ligação não gravou")
    return gitdir


def desligar(projeto):
    """Tira só a ligação do projeto (prumo.ambiente). O git-dir fica intacto."""
    if not _e_raiz_git(projeto):
        return
    r = _git_do_projeto(projeto, "config", "--local", "--unset", C.CHAVE_AMBIENTE)
    if r.returncode not in (0, SAIDA_SEM_CHAVE):
        raise ErroSobreposto(f"não deu para tirar a ligação: {r.stderr.strip()}")


def _host_confirmado(projeto):
    """O host do remoto confirmado (prumo/remoto-confirmado do git-dir ligado), ou None."""
    gitdir = ligado(projeto)
    if not gitdir:
        return None
    caminho = os.path.join(gitdir, C.ARQ_REMOTO_CONFIRMADO)
    if not os.path.isfile(caminho):
        return None
    with open(caminho, encoding="utf-8") as f:
        return f.read().strip() or None


def _ler_kit(bruto, caminho):
    """O kit.json como dicionário. Quem não lê não é sobrescrito: a recusa diz o caminho."""
    try:
        return json.loads(bruto.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as e:
        raise ErroSobreposto(f"{caminho} não lê como JSON: o resumo não foi gravado") from e


def _com_resumo(git, frase):
    """O bloco git com o resumo: no lugar, se já há; senão, logo depois de destinos. As outras chaves ficam."""
    if CHAVE_RESUMO in git:
        return {k: (frase if k == CHAVE_RESUMO else v) for k, v in git.items()}
    saida = {}
    for k, v in git.items():
        saida[k] = v
        if k == CHAVE_DESTINOS:
            saida[CHAVE_RESUMO] = frase
    return saida


def gravar_resumo(projeto):
    """Reescreve só git.resumo do kit.json, a partir do git.destinos e do remoto confirmado. Sem kit.json, sem
    git.destinos (o legado) ou com o resumo que já confere, não toca no arquivo: outro nome para o mesmo servidor não
    regrava o que é de todos. Devolve True quando gravou."""
    caminho = os.path.join(projeto, ARQ_KIT)
    if not os.path.isfile(caminho):
        return False
    with open(caminho, "rb") as f:
        bruto = f.read()
    if not bruto.strip():
        return False
    dados = _ler_kit(bruto, caminho)
    git = dados.get("git") if isinstance(dados, dict) else None
    if not isinstance(git, dict) or not isinstance(git.get(CHAVE_DESTINOS), dict):
        return False
    host = _host_confirmado(projeto)
    if D.resumo_confere(git[CHAVE_DESTINOS], D.GRUPOS_PADRAO, host is not None, git.get(CHAVE_RESUMO)):
        return False
    frase = D.resumo(git[CHAVE_DESTINOS], D.GRUPOS_PADRAO, host)
    dados["git"] = _com_resumo(git, frase)
    novo = (json.dumps(dados, indent=1, ensure_ascii=False) + "\n").encode("utf-8")  # o formato do acoes.py
    if novo == bruto:
        return False
    _escrever(caminho, novo)
    return True
