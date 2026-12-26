"""A varredura do prumo ambiente (AC-2311 e AC-2312): o que pode entrar no sobreposto e o que não pode sair dele.

Só a biblioteca padrão. Este arquivo vai copiado ao <git-dir>/hooks/ junto com o pre-commit e o pre-push, que o
chamam pelo caminho do próprio gancho; por isso não importa o instalador. Os nomes repetidos do git-dir são
conferidos contra o contrato.py pelo teste.

O que o enviar (T-2306) usa, de dentro do processo:
  achados_da_faixa(gitdir, base, topo)         -> [Achado], sem os aceitos; base None é o histórico inteiro
  caminhos_fora_da_faixa(gitdir, base, topo)   -> [(commit, caminho)]
  achados_do_commit(gitdir, sha, termos)       -> [Achado]
  impressao(achado)                            -> a linha que vai a prumo/aceitos
  termos_do_projeto(gitdir), aceitos(gitdir), caminhos_do_projeto(gitdir), host_confirmado(gitdir)
  caminhos_fora(gitdir, caminhos)              -> [str]
  commits_da_faixa(gitdir, base, topo), arquivos_do_commit(gitdir, sha)
  arquivos_do_indice(gitdir, worktree, indice=None)
  host_da_url(url)                             -> o host normalizado, sem usuário, senha, porta nem caminho
  endereco_para_equipe(url)                    -> o endereço sem usuário, senha nem token
  mascara(valor)                               -> os 4 primeiros caracteres e ***

Linha de comando, usada pelos ganchos (saída 0 passa; 1 recusa, com o motivo na saída; 2 é uso):
  varredura.py pre-commit <gitdir> <worktree>
  varredura.py pre-push <gitdir> <remoto> <url>     (as faixas vêm na entrada padrão)

ErroVarredura sai quando o git não pode ler o histórico: quem chama recusa, porque sem leitura não há prova.
"""

import collections
import contextlib
import fnmatch
import functools
import os
import re
import subprocess
import sys
import threading
import time

# Sem versão: o gancho fica no projeto depois de o kit mudar de versão, e o comando tem de valer ainda.
COMANDO = "npx @bsdesenv/prumo ambiente"

# Os arquivos do git-dir. Os quatro primeiros são os de contrato.py (o teste confere); o remoto confirmado ainda
# não está no contrato.
ARQ_CAMINHOS = "prumo/caminhos"
ARQ_TERMOS = "prumo/termos"
ARQ_ACEITOS = "prumo/aceitos"
ARQ_ESCAPES = "prumo/escapes"
ARQ_REMOTO_CONFIRMADO = "prumo/remoto-confirmado"

# Variáveis que o git do projeto pode deixar no ambiente (um hook as traz): saem do processo do git da varredura.
VARIAVEIS_DO_PROJETO = (
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_COMMON_DIR", "GIT_DIR", "GIT_GRAFT_FILE", "GIT_IMPLICIT_WORK_TREE",
    "GIT_INDEX_FILE", "GIT_NO_REPLACE_OBJECTS", "GIT_OBJECT_DIRECTORY", "GIT_PREFIX", "GIT_REPLACE_REF_BASE",
    "GIT_SHALLOW_FILE", "GIT_WORK_TREE")

Achado = collections.namedtuple("Achado", "commit arquivo linha tipo valor")

# O passo longo diz o que faz depois de DIZER_APOS segundos e, a cada BATIDA, renova a hora dos arquivos de SINAIS:
# é por ela que quem espera a vez sabe que o dono dela está trabalhando.
DIZER_APOS, BATIDA = 3, 1
SINAIS = set()
CONFERINDO = "Conferindo se há senha ou chave no que vai sair..."


@contextlib.contextmanager
def dizendo(frase, vivo=True):
    """Um passo que pode demorar. Sem `vivo`, o que depende da rede, ele diz o que faz e não dá sinal."""
    fim = threading.Event()

    def acompanhar():
        inicio, dito = time.monotonic(), DIZER_APOS <= 0
        while not fim.wait(BATIDA):
            for caminho in list(SINAIS) if vivo else ():
                try:
                    os.utime(caminho)
                except OSError:
                    pass
            if not dito and time.monotonic() - inicio >= DIZER_APOS:
                print(frase, flush=True)
                dito = True

    if DIZER_APOS <= 0:
        print(frase, flush=True)
    fio = threading.Thread(target=acompanhar, daemon=True)
    fio.start()
    try:
        yield
    finally:
        fim.set()
        fio.join()


class ErroVarredura(Exception):
    """O git não leu o que a varredura precisava."""


# Os formatos conhecidos de segredo (AC-2312). O valor achado é o trecho que casa.
_FORMATOS = (
    ("chave privada", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("chave AWS", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("token GitHub", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}")),
    ("token GitHub", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}")),
    ("token GitLab", re.compile(r"\bglpat-[A-Za-z0-9_\-]{20,}")),
    ("token Slack", re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}")),
    ("chave Google", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}")),
    ("URL com usuário e senha", re.compile(r"\b[A-Za-z][A-Za-z0-9+.\-]*://[^\s/:@]+:[^\s/@]+@")),
)

# Uma atribuição chave=valor (ou chave: valor), com a chave antes do separador e o valor depois.
_ATRIBUICAO = re.compile(r"([A-Za-z_][A-Za-z0-9_.\-]*)[\"']?[ \t]*[:=]{1,2}[ \t]*[\"']?([^\s\"'`,;]+)")

# A chave cujo nome termina no sufixo, com o valor de pelo menos o mínimo, é achada (sem distinguir maiúsculas).
_REGRAS_ATRIBUICAO = (
    (("password", "passwd", "senha", "pwd"), 8, "senha em atribuição"),
    (("token", "secret", "api_key", "apikey", "chave"), 16, "segredo em atribuição"),
)

_HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")

_OPCOES_DIFF = ("--no-color", "--no-ext-diff", "--no-textconv", "--no-renames",
                "--src-prefix=a/", "--dst-prefix=b/")


def endereco_colado(texto):
    """O endereço como se cola de um site ou de uma conversa: sem as aspas e sem o `git clone` na frente."""
    url = (texto or "").strip()
    for _ in range(2):  # as aspas podem estar fora do comando ou só no endereço
        if len(url) > 1 and url[0] == url[-1] and url[0] in "\"'":
            url = url[1:-1].strip()
        if url.startswith("git clone "):
            url = url[len("git clone "):].strip()
    return url


def endereco_para_equipe(url):
    """O endereço do servidor como se passa a outra pessoa: sem usuário, senha nem token. Só o usuário git do
    ssh fica: é a conta de serviço do servidor, não de alguém, e sem ele o endereço não abre."""
    u = url.strip()
    if u.lower().startswith("file://"):
        return u
    if "://" in u:
        esquema, resto = u.split("://", 1)
        usuario, arroba, resto = resto.rpartition("@")
        if esquema.lower() in ("http", "https"):
            resto = re.split(r"[?#]", resto, maxsplit=1)[0]
        elif arroba and usuario.split(":")[0] == "git":
            resto = "git@" + resto
        return f"{esquema}://{resto}"
    scp = None if u.startswith(("/", ".", "~")) else re.match(r"([^@/\s]+)@([^/\s:]+:.*)$", u)
    return scp.group(2) if scp and scp.group(1) != "git" else u


def mascara(valor):
    """Só os 4 primeiros caracteres saem; o resto some, e o tamanho também."""
    return valor[:4] + "***"


def impressao(achado):
    """A linha de prumo/aceitos: commit, caminho, linha e tipo. O valor não entra, para o aceite valer para o achado."""
    return "\t".join((achado.commit, achado.arquivo, str(achado.linha), achado.tipo))


# O que toda linha com achado de formato ou de atribuição tem, em minúsculas. Só a linha que passa aqui vai às
# expressões: quase nenhuma passa, e a leitura de um arquivo grande cai a uma fração.
_SINAL = re.compile("-----begin|akia|gh[pousr]_|github_pat_|glpat-|xox|aiza|://|password|passwd|senha|pwd|token|"
                    "secret|api_key|apikey|chave")


def achados_da_linha(texto, termos):
    """Os (tipo, valor) de uma linha: formatos conhecidos, atribuições a chave sensível e os termos da lista."""
    baixo, achados = texto.lower(), []
    if _SINAL.search(baixo):
        achados = [(tipo, m.group(0)) for tipo, rx in _FORMATOS for m in rx.finditer(texto)]
        for m in _ATRIBUICAO.finditer(texto):
            chave, valor = m.group(1).lower(), m.group(2)
            for sufixos, minimo, tipo in _REGRAS_ATRIBUICAO:
                if chave.endswith(sufixos) and len(valor) >= minimo:
                    achados.append((tipo, valor))
    achados += [("termo da lista", t) for t in termos if t.lower() in baixo]
    return achados


def _git(gitdir, *args, worktree=None, indice=None, falha_ok=False):
    """Roda o git no gitdir, com o ambiente sem as variáveis do projeto. Falha vira ErroVarredura, salvo falha_ok."""
    cmd = ["git", "--git-dir", gitdir]
    if worktree:
        cmd += ["--work-tree", worktree]
    env = {k: v for k, v in os.environ.items() if k not in VARIAVEIS_DO_PROJETO}
    if indice:
        env["GIT_INDEX_FILE"] = indice
    r = subprocess.run(cmd + list(args), env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", check=False)
    if r.returncode != 0 and not falha_ok:
        raise ErroVarredura(f"git {args[0]} falhou: {r.stderr.strip()[:200]}")
    return r


def _ler_linhas(gitdir, relativo):
    caminho = os.path.join(gitdir, relativo)
    if not os.path.isfile(caminho):
        return []
    with open(caminho, encoding="utf-8", errors="replace") as f:
        return [linha.strip() for linha in f if linha.strip()]


def termos_do_projeto(gitdir):
    """A lista de termos do projeto, um por linha. Nunca versionada; o dev é quem a mantém."""
    return _ler_linhas(gitdir, ARQ_TERMOS)


def aceitos(gitdir):
    """As impressões aceitas em vigor (prumo/aceitos)."""
    return set(_ler_linhas(gitdir, ARQ_ACEITOS))


def host_confirmado(gitdir):
    """O host que o dev confirmou para o remoto, ou None quando não há confirmação."""
    linhas = _ler_linhas(gitdir, ARQ_REMOTO_CONFIRMADO)
    return linhas[0] if linhas else None


def caminhos_do_projeto(gitdir):
    """(permitidos, negados) de prumo/caminhos: as entradas sem ! são permitidas; as com ! são negadas."""
    linhas = _ler_linhas(gitdir, ARQ_CAMINHOS)
    negados = [linha[1:] for linha in linhas if linha.startswith("!")]
    permitidos = [linha for linha in linhas if not linha.startswith("!")]
    return permitidos, negados


def _casa(padrao, caminho):
    """Um padrão casa o caminho: **/ vale em qualquer pasta; pasta/ casa o que está dentro dela; com glob, fnmatch;
    o resto casa o caminho exato ou o que está dentro dele."""
    if padrao.startswith("**/"):
        partes = caminho.split("/")
        return any(_casa(padrao[3:], "/".join(partes[i:])) for i in range(len(partes)))
    if padrao.endswith("/"):
        return caminho.startswith(padrao)
    if any(ch in padrao for ch in "*?["):
        return fnmatch.fnmatchcase(caminho, padrao)
    return caminho == padrao or caminho.startswith(padrao + "/")


def permitido(caminho, permitidos, negados):
    return any(_casa(p, caminho) for p in permitidos) and not any(_casa(n, caminho) for n in negados)


def caminhos_fora(gitdir, caminhos):
    """Os caminhos que não podem sair ou entrar: fora de prumo/caminhos, ou negados. Sem o arquivo, tudo fica fora."""
    permitidos, negados = caminhos_do_projeto(gitdir)
    return [c for c in caminhos if not permitido(c, permitidos, negados)]


def commits_da_faixa(gitdir, base, topo):
    """Os commits da faixa base..topo; sem base, o histórico inteiro de topo."""
    alvo = f"{base}..{topo}" if base else topo
    return _git(gitdir, "rev-list", alvo).stdout.split()


def _pais(gitdir, sha):
    return _git(gitdir, "rev-list", "--parents", "-n", "1", sha).stdout.split()[1:]


def arquivos_do_commit(gitdir, sha):
    """Os caminhos que o commit toca; o commit raiz conta contra o vazio. Na junção, só o que difere de todos os
    pais: o que veio de um deles já está no servidor, ou é varrido no commit dele."""
    revs = [(p, sha) for p in _pais(gitdir, sha)] or [(sha,)]
    por_pai = []
    for rev in revs:
        saida = _git(gitdir, "diff-tree", "--root", "-r", "-z", "--no-renames", "--no-commit-id",
                     "--name-only", *rev).stdout
        por_pai.append({n for n in saida.split("\0") if n})
    return sorted(set.intersection(*por_pai))


def arquivos_do_indice(gitdir, worktree, indice=None):
    """Os caminhos do índice que vão no próximo commit. O indice, quando dado, é o que o git passou ao gancho."""
    saida = _git(gitdir, "diff", "--cached", "--name-only", "-z", "--no-renames",
                 worktree=worktree, indice=indice).stdout
    return [n for n in saida.split("\0") if n]


def _do_diff(diff):
    """(adicionadas, binarios) de uma saída de git log -p: cada linha somada com o arquivo e o número na versão nova."""
    adicionadas, binarios = [], []
    arquivo, nova, em_hunk = "", 0, False
    for linha in diff.split("\n"):
        if linha.startswith("diff --git "):
            arquivo = linha.rsplit(" b/", 1)[-1]
            em_hunk = False
            continue
        m = linha.startswith("@@") and _HUNK.match(linha)
        if m:
            nova, em_hunk = int(m.group(1)), True
            continue
        if linha.startswith("Binary files "):
            binarios.append(arquivo)
            continue
        if not em_hunk:
            continue
        if linha.startswith("+"):
            adicionadas.append((arquivo, nova, linha[1:]))
            nova += 1
        elif linha.startswith(" "):
            nova += 1
    return adicionadas, binarios


def _sem_repetidos(achados):
    vistos, saida = set(), []
    for a in achados:
        chave = impressao(a)
        if chave not in vistos:
            vistos.add(chave)
            saida.append(a)
    return saida


def _da_juncao(gitdir, sha, pais):
    """(adicionadas, binarios) da junção: a linha do arquivo resultante que nenhum pai tem, lida do próprio conteúdo,
    porque um pai que o git chama de binário faz o diff não mostrar linha nenhuma."""
    por_pai = []
    for pai in pais:
        partes = _git(gitdir, "diff-tree", "-r", "-z", "--no-renames", pai, sha).stdout.split("\0")
        por_pai.append({nome: meta.split()[2:4] for meta, nome in zip(partes[::2], partes[1::2])})
    adicionadas, binarios = [], []
    for nome in sorted(set.intersection(*(set(p) for p in por_pai))):
        novo = por_pai[0][nome][1]
        if _zero(novo):  # apagado
            continue
        texto = _git(gitdir, "cat-file", "blob", novo).stdout
        if "\0" in texto:
            binarios.append(nome)
            continue
        antigas = set()
        for antigo, _ in (p[nome] for p in por_pai):
            if not _zero(antigo):
                antigas.update(_git(gitdir, "cat-file", "blob", antigo).stdout.split("\n"))
        adicionadas += [(nome, n, linha) for n, linha in enumerate(texto.split("\n"), 1) if linha not in antigas]
    return adicionadas, binarios


def _com_o_texto(gitdir, sha, termos):
    """Lido uma vez por processo: o commit não muda, e o enviar o pergunta várias vezes. O pre-push é outro processo,
    e lê de novo."""
    return _lido(gitdir, sha, tuple(termos))


@functools.lru_cache(maxsize=None)
def _lido(gitdir, sha, termos):
    """[(Achado, o texto inteiro que o causou)] de um commit; no binário, o sha do conteúdo. O texto serve para
    reconhecer o mesmo achado noutro commit, e não é impresso."""
    achados = []
    mensagem = _git(gitdir, "log", "-1", "--no-show-signature", "--format=%B", sha).stdout
    for n, linha in enumerate(mensagem.split("\n"), 1):
        achados += [(Achado(sha, "mensagem", n, tipo, mascara(v)), linha)
                    for tipo, v in achados_da_linha(linha, termos)]
    pais = _pais(gitdir, sha)
    if len(pais) > 1:
        adicionadas, binarios = _da_juncao(gitdir, sha, pais)
    else:
        adicionadas, binarios = _do_diff(_git(gitdir, "diff-tree", "--root", "-r", "-p", "--no-commit-id",
                                              *_OPCOES_DIFF, *(pais + [sha])).stdout)
    for arquivo, n, linha in adicionadas:
        achados += [(Achado(sha, arquivo, n, tipo, mascara(v)), linha)
                    for tipo, v in achados_da_linha(linha, termos)]
    achados += [(Achado(sha, arquivo, 0, "binario", ""),
                 _git(gitdir, "rev-parse", f"{sha}:{arquivo}", falha_ok=True).stdout) for arquivo in binarios]
    return tuple(achados)


def achados_do_commit(gitdir, sha, termos):
    """Os achados de um commit: a mensagem (com os trailers), as linhas somadas e os binários. Na junção, a linha
    que nenhum pai tem: o que a pessoa escreveu ao resolver."""
    return _sem_repetidos([achado for achado, _ in _com_o_texto(gitdir, sha, termos)])


def comparar_com_o_refeito(gitdir, base, topo, refeito):
    """(saiu, herdados, restam), comparando a faixa base..topo com `refeito`, a versão de agora num commit só sobre a
    base. saiu: algo que a faixa tem de barrado, e não foi aceito, já não está nele. herdados: os achados dele que já
    tinham sido aceitos na faixa, para não perguntar de novo. restam: os que ninguém aceitou."""
    termos, ja = termos_do_projeto(gitdir), aceitos(gitdir)

    def marcados(sha):
        return [((a.arquivo, a.tipo, texto), a) for a, texto in _com_o_texto(gitdir, sha, termos)]

    faixa = [par for sha in commits_da_faixa(gitdir, base, topo) for par in marcados(sha)]
    agora = marcados(refeito)
    aceitas = {chave for chave, a in faixa if impressao(a) in ja}
    ainda = {chave for chave, _ in agora}
    fora = ({c for _, c in caminhos_fora_da_faixa(gitdir, base, topo)}
            - {c for _, c in caminhos_fora_da_faixa(gitdir, base, refeito)})
    # só o que estava num arquivo sai dele: o achado que é só da mensagem continua recusando
    saiu = bool(fora) or any(chave not in ainda for chave, a in faixa
                             if a.arquivo != "mensagem" and impressao(a) not in ja)
    herdados = _sem_repetidos([a for chave, a in agora if chave in aceitas])
    restam = _sem_repetidos([a for chave, a in agora if chave not in aceitas and impressao(a) not in ja])
    return saiu, herdados, restam


def achados_da_faixa(gitdir, base, topo):
    """Os achados de todos os commits da faixa, sem os que o dev aceitou. Base None é o histórico inteiro."""
    termos = termos_do_projeto(gitdir)
    ja_aceitos = aceitos(gitdir)
    saida = []
    with dizendo(CONFERINDO):
        for sha in commits_da_faixa(gitdir, base, topo):
            saida += [a for a in achados_do_commit(gitdir, sha, termos) if impressao(a) not in ja_aceitos]
    return saida


def caminhos_fora_da_faixa(gitdir, base, topo):
    """Os (commit, caminho) da faixa que não podem sair do sobreposto."""
    saida = []
    for sha in commits_da_faixa(gitdir, base, topo):
        saida += [(sha, c) for c in caminhos_fora(gitdir, arquivos_do_commit(gitdir, sha))]
    return saida


def host_da_url(url):
    """O host normalizado da URL de envio: minúsculo, sem usuário, senha, porta nem caminho. Caminho local e file://
    viram 'local'. A URL inteira nunca sai; só o host."""
    u = url.strip()
    if u.lower().startswith("file://"):
        return "local"
    if "://" in u:
        resto = u.split("://", 1)[1]
        autoridade = resto.rsplit("@", 1)[-1] if "@" in resto else resto
        autoridade = autoridade.split("/", 1)[0]
        if autoridade.startswith("["):
            host = autoridade[1:].split("]", 1)[0]
        else:
            host = autoridade.split(":", 1)[0]
    elif not u.startswith(("/", ".", "~")) and re.match(r"(?:[^@/\s]+@)?[^/\s:]+:", u):
        host = u.split(":", 1)[0].rsplit("@", 1)[-1]
    else:
        return "local"
    return host.lower() or "local"


def _existe(gitdir, sha):
    return _git(gitdir, "cat-file", "-e", f"{sha}^{{commit}}", falha_ok=True).returncode == 0


def _zero(sha):
    return not sha or set(sha) <= {"0"}


def _legivel(nome):
    """O nome para imprimir, com o caractere de controle escapado. O gancho roda sozinho, sem o resto do pacote."""
    return "".join(x if x.isprintable() else repr(x)[1:-1] for x in nome)


def linha_do_achado(achado):
    return f"{achado.commit[:12]} {_legivel(achado.arquivo)}:{achado.linha} {achado.tipo} {achado.valor}".rstrip()


def pre_commit(gitdir, worktree, indice=None):
    """A conferência dos caminhos do índice (AC-2311). O índice é o que o git passou ao gancho, quando passou."""
    fora = caminhos_fora(gitdir, arquivos_do_indice(gitdir, worktree, indice))
    for caminho in fora:
        print(f"recusado: {_legivel(caminho)} não pode entrar no repositório do ambiente (fora de prumo/caminhos, ou "
              "negado)")
    return 1 if fora else 0


def pre_push(gitdir, url, linhas):
    """A conferência do envio (AC-2312): o host confirmado, os caminhos e a varredura de cada faixa."""
    host = host_da_url(url)
    confirmado = host_confirmado(gitdir)
    if confirmado is None:
        print(f"recusado: o remoto {host} não está confirmado neste repositório do ambiente; quem escolhe o remoto é o dev, "
              f"com `{COMANDO} remoto <url>` num terminal.")
        return 1
    if confirmado != host:
        print(f"recusado: o envio iria a {host}, e o confirmado é {confirmado}; confirme de novo com "
              f"`{COMANDO} remoto <url>`.")
        return 1
    recusas = 0
    for linha in linhas:
        partes = linha.split()
        if len(partes) != 4:
            continue
        _, sha_local, _, sha_remoto = partes
        if _zero(sha_local):
            continue
        base = None if _zero(sha_remoto) or not _existe(gitdir, sha_remoto) else sha_remoto
        for sha, caminho in caminhos_fora_da_faixa(gitdir, base, sha_local):
            print(f"recusado: {_legivel(caminho)} no commit {sha[:12]} não pode sair do repositório do ambiente "
                  "(fora de prumo/caminhos, ou negado)")
            recusas += 1
        for achado in achados_da_faixa(gitdir, base, sha_local):
            print("recusado: " + linha_do_achado(achado))
            recusas += 1
    if recusas:
        print(f"para resolver, tire o achado do arquivo, rode `{COMANDO} salvar` e envie de novo. Só se for alarme "
              f"falso, rode `{COMANDO} enviar --aceitar` num terminal")
    return 1 if recusas else 0


def main(argv):
    try:
        if len(argv) == 4 and argv[1] == "pre-commit":
            return pre_commit(argv[2], argv[3], os.environ.get("GIT_INDEX_FILE"))
        if len(argv) == 5 and argv[1] == "pre-push":
            return pre_push(argv[2], argv[4], sys.stdin.read().splitlines())
    except ErroVarredura as erro:
        print(f"recusado: a varredura não leu o histórico ({erro}).")
        return 1
    print("uso: varredura.py pre-commit GITDIR WORKTREE | pre-push GITDIR REMOTO URL")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
