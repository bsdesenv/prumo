#!/usr/bin/env python3
"""Prova da varredura e dos ganchos do prumo ambiente (instalador/ambiente/varredura.py e ganchos/, AC-2311 e AC-2312).

Os segredos de prova são montados em tempo de execução, por concatenação: nenhum literal que a trava ou a proteção
de push barraria fica no arquivo. O HOME e o GIT_CONFIG_GLOBAL ficam num tempdir, e o git roda só em repositórios de
teste dentro dele. Cada sobreposto de prova recebe os ganchos e o varredura.py no git-dir/hooks, como o instalador
faz. O ambiente do processo é restaurado no fim.
"""
import sys

sys.dont_write_bytecode = True

import itertools  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AMBIENTE = os.path.join(AQUI, "instalador", "ambiente")
GANCHOS = os.path.join(AMBIENTE, "ganchos")
sys.path.insert(0, AQUI)
sys.path.insert(0, AMBIENTE)

import varredura as V  # noqa: E402
from instalador.ambiente import contrato  # noqa: E402

C = contrato.ContratoAmbiente

falhas = []
VARIAVEIS_GIT = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")
LINHAS_NEGADAS = (
    "!.claude/settings.local.json",
    "!.claude/hooks/safety-net.log",
    "!**/safety-net.log",
    "!**/safety-net.log.tmp",
    "!**/.DS_Store",
)
_contador = itertools.count(1)


ARROBA = chr(64)  # o "@" montado em tempo de execução: o texto-fonte não casa os padrões de e-mail e de URL com credencial


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def segredos():
    """Cada chave dá (linha que vai ao arquivo, valor esperado no achado). Tudo montado em tempo de execução."""
    token = "gh" + "p_" + "aB3" * 12
    termo = "zor" + "bax-prova"
    url = "https" + "://" + "usuario:" + "senhaforte" + "@" + "servidor.exemplo"
    return {
        "pem": ("-----BEGIN " + "RSA " + "PRIVATE KEY-----",) * 2,
        "aws": ("AKI" + "A" + "ABCDEFGHIJKLMNOP",) * 2,
        "token": (token, token),
        "github_pat": ("github" + "_pat_" + "x1Y2" * 6,) * 2,
        "gitlab": ("gl" + "pat-" + "x" * 20,) * 2,
        "slack": ("xo" + "xb-" + "1234567890-abcdef",) * 2,
        "google": ("AI" + "za" + "Q" * 35,) * 2,
        "url": (url, "https://usuario:senhaforte" + ARROBA),
        "atribuicao": ("GITHUB_TOKEN=" + "x" * 20, "x" * 20),
        "senha8": ("db_" + "password=" + "Ab3defgh", "Ab3defgh"),
        "termo": (termo, termo),
        "termo_lista": termo,
        "token_valor": token,
    }


def ambiente_de_prova(tmp):
    home = os.path.join(tmp, "home")
    os.makedirs(home)
    os.environ["HOME"] = home
    os.environ["GIT_CONFIG_GLOBAL"] = os.devnull
    os.environ["GIT_AUTHOR_NAME"] = "prova"
    os.environ["GIT_AUTHOR_EMAIL"] = "prova@exemplo.invalid"
    os.environ["GIT_COMMITTER_NAME"] = "prova"
    os.environ["GIT_COMMITTER_EMAIL"] = "prova@exemplo.invalid"
    for v in VARIAVEIS_GIT:
        os.environ.pop(v, None)


def escreve(caminho, dados):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    if isinstance(dados, str):
        dados = dados.encode("utf-8")
    with open(caminho, "wb") as f:
        f.write(dados)


def git(g, w, *args, hooks=True):
    caminho_hooks = os.path.join(g, "hooks") if hooks else os.devnull
    return subprocess.run(["git", "--git-dir", g, "--work-tree", w, "-c", "core.hooksPath=" + caminho_hooks, *args],
                          capture_output=True, text=True, check=False)


def confirmar(g, w, mensagem, hooks=True):
    git(g, w, "add", "-A", hooks=False)
    return git(g, w, "commit", "-q", "-m", mensagem, hooks=hooks)


def head(g, w):
    return git(g, w, "rev-parse", "HEAD").stdout.strip()


def gancho(g, w, nome, entrada, *args):
    return subprocess.run([os.path.join(g, "hooks", nome), *args], cwd=w, input=entrada,
                          capture_output=True, text=True, check=False)


def servidor_tem(r, ref="refs/heads/main"):
    return subprocess.run(["git", "--git-dir", r, "rev-parse", "-q", "--verify", ref],
                          capture_output=True, text=True, check=False).returncode == 0


def sobreposto(tmp, nome, permitidos=("docs/",), termos=(), confirmado=None):
    """Um sobreposto de prova: git-dir com os ganchos, o prumo/ gravado, o remoto bare e o ramo main."""
    base = os.path.join(tmp, f"{nome}-{next(_contador)}")
    g = os.path.join(base, "app.git")
    w = os.path.join(base, "app")
    r = os.path.join(base, "remoto.git")
    os.makedirs(w)
    for alvo in (g, r):
        subprocess.run(["git", "init", "-q", "--bare", alvo], check=True, capture_output=True)
    subprocess.run(["git", "--git-dir", g, "config", "core.bare", "false"], check=True, capture_output=True)
    subprocess.run(["git", "--git-dir", g, "symbolic-ref", "HEAD", "refs/heads/main"], check=True,
                   capture_output=True)
    hooks = os.path.join(g, "hooks")
    os.makedirs(hooks, exist_ok=True)
    for gancho_nome in ("pre-commit", "pre-push"):
        shutil.copy2(os.path.join(GANCHOS, gancho_nome), hooks)
    shutil.copy2(os.path.join(AMBIENTE, "varredura.py"), hooks)
    shutil.copy2(os.path.join(AQUI, "pecas", "scripts", "segredos.py"), hooks)
    escreve(os.path.join(g, V.ARQ_CAMINHOS), "\n".join(list(permitidos) + list(LINHAS_NEGADAS)) + "\n")
    escreve(os.path.join(g, V.ARQ_TERMOS), "".join(t + "\n" for t in termos))
    if confirmado is not None:
        escreve(os.path.join(g, V.ARQ_REMOTO_CONFIRMADO), confirmado + "\n")
    git(g, w, "remote", "add", "ambiente", r, hooks=False)
    return g, w, r


def provas_de_fonte():
    fonte = open(os.path.join(AMBIENTE, "varredura.py"), encoding="utf-8").read()
    imports = re.findall(r"^(?:import|from)\s+([A-Za-z_][\w.]*)", fonte, re.M)
    conferir("a varredura usa só a biblioteca padrão e não importa o instalador",
             set(imports) <= {"collections", "contextlib", "fnmatch", "functools", "importlib.util", "os", "re",
                              "subprocess", "sys", "threading", "time"})
    conferir("os nomes repetidos do git-dir batem com o contrato",
             (V.ARQ_CAMINHOS, V.ARQ_TERMOS, V.ARQ_ACEITOS, V.ARQ_ESCAPES)
             == (C.ARQ_CAMINHOS, C.ARQ_TERMOS, C.ARQ_ACEITOS, C.ARQ_ESCAPES))
    conferir("o remoto confirmado é prumo/remoto-confirmado", V.ARQ_REMOTO_CONFIRMADO == "prumo/remoto-confirmado")
    conferir("os dois ganchos existem e saem com +x",
             all(os.access(os.path.join(GANCHOS, n), os.X_OK) for n in ("pre-commit", "pre-push")))
    conferir("mascara guarda só os 4 primeiros caracteres", V.mascara("abcdefgh") == "abcd***")
    conferir("host_da_url tira usuário, senha, porta e caixa",
             V.host_da_url("https://usuario:senhaforte" + ARROBA + "GitHub.com:443/x/y.git") == "github.com")
    conferir("host_da_url lê o formato scp", V.host_da_url("git" + ARROBA + "servidor.exemplo:grupo/projeto.git")
             == "servidor.exemplo")
    conferir("caminho local vira local", V.host_da_url("/tmp/remoto.git") == "local")
    conferir("a senha com barra não vaza para o host",
             V.host_da_url("https://usuario:pa/ss" + ARROBA + "servidor.exemplo/x") == "servidor.exemplo")


def provas_das_formas(tmp):
    s = segredos()
    casos = (
        ("chave privada PEM", "pem", "chave privada"),
        ("chave AWS", "aws", "chave AWS"),
        ("token do GitHub", "token", "token GitHub"),
        ("token do GitHub de granulação", "github_pat", "token GitHub"),
        ("token do GitLab", "gitlab", "token GitLab"),
        ("token do Slack", "slack", "token Slack"),
        ("chave do Google", "google", "chave Google"),
        ("URL com usuário e senha", "url", "URL com usuário e senha"),
        ("GITHUB_TOKEN atribuído", "atribuicao", "segredo em atribuição"),
        ("db_password de 8 caracteres", "senha8", "senha em atribuição"),
        ("termo da lista", "termo", "termo da lista"),
    )
    for nome, chave, tipo in casos:
        linha, esperado = s[chave]
        g, w, _ = sobreposto(tmp, chave, termos=[s["termo_lista"]])
        escreve(os.path.join(w, "docs", "nota.txt"), "oi\n" + linha + "\n")
        confirmar(g, w, "Ajusta a nota")
        sha = head(g, w)
        achados = [a for a in V.achados_da_faixa(g, None, sha)
                   if a.commit == sha and a.arquivo == "docs/nota.txt" and a.linha == 2 and a.tipo == tipo]
        conferir(f"{nome}: achado com commit, arquivo:linha e tipo", len(achados) == 1)
        conferir(f"{nome}: o valor sai mascarado, com só os 4 primeiros",
                 bool(achados) and achados[0].valor == V.mascara(esperado))

    g, w, _ = sobreposto(tmp, "mensagem")
    escreve(os.path.join(w, "docs", "ok.md"), "ok\n")
    confirmar(g, w, "Ajusta a nota\n\nRevisado-por: " + s["token_valor"])
    sha = head(g, w)
    achados = [a for a in V.achados_da_faixa(g, None, sha)
               if a.commit == sha and a.arquivo == "mensagem" and a.linha == 3 and a.tipo == "token GitHub"]
    conferir("o segredo no trailer da mensagem é achado, com a linha da mensagem", len(achados) == 1)


def provas_de_historico(tmp):
    s = segredos()
    tok = s["token"][1]

    g, w, _ = sobreposto(tmp, "somado")
    escreve(os.path.join(w, "docs", "segredo.txt"), tok + "\n")
    confirmar(g, w, "Adiciona o segredo")
    sha1 = head(g, w)
    os.remove(os.path.join(w, "docs", "segredo.txt"))
    confirmar(g, w, "Remove o segredo")
    sha2 = head(g, w)
    achados = V.achados_da_faixa(g, None, sha2)
    conferir("o segredo somado e apagado no seguinte é achado no primeiro",
             any(a.commit == sha1 and a.arquivo == "docs/segredo.txt" for a in achados))
    conferir("o commit que só apaga não é achado", not any(a.commit == sha2 for a in achados))

    g, w, _ = sobreposto(tmp, "raiz")
    escreve(os.path.join(w, "docs", "raiz.txt"), tok + "\n")
    confirmar(g, w, "Commit raiz")
    raiz = head(g, w)
    conferir("o commit raiz é varrido",
             any(a.commit == raiz and a.arquivo == "docs/raiz.txt" for a in V.achados_do_commit(g, raiz, [])))

    g, w, _ = sobreposto(tmp, "merge")
    escreve(os.path.join(w, "docs", "base.md"), "base\n")
    confirmar(g, w, "Base")
    git(g, w, "checkout", "-q", "-b", "lado", hooks=False)
    escreve(os.path.join(w, "docs", "lado.md"), "lado\n")
    confirmar(g, w, "Lado")
    git(g, w, "checkout", "-q", "main", hooks=False)
    escreve(os.path.join(w, "docs", "principal.md"), "principal\n")
    confirmar(g, w, "Principal")
    git(g, w, "merge", "-q", "--no-ff", "--no-commit", "lado", hooks=False)
    escreve(os.path.join(w, "docs", "merge.txt"), tok + "\n")
    confirmar(g, w, "Mescla o lado com o segredo")
    m = head(g, w)
    conferir("o commit de merge tem dois pais", len(git(g, w, "rev-list", "--parents", "-n", "1", m)
                                                    .stdout.split()) == 3)
    conferir("o commit de merge é varrido contra cada pai",
             any(a.commit == m and a.arquivo == "docs/merge.txt" for a in V.achados_do_commit(g, m, [])))

    g, w, _ = sobreposto(tmp, "binario")
    escreve(os.path.join(w, "docs", "imagem.bin"), b"\x89PNG\x00\x00" + tok.encode("utf-8"))
    escreve(os.path.join(w, "docs", "texto.txt"), tok.encode("utf-16"))
    confirmar(g, w, "Binários")
    bins = {a.arquivo for a in V.achados_da_faixa(g, None, head(g, w)) if a.tipo == "binario"}
    conferir("o binário é achado, e o UTF-16 também", bins == {"docs/imagem.bin", "docs/texto.txt"})


def provas_do_pre_commit(tmp):
    casos = (
        ("um arquivo fora de prumo/caminhos", "codigo.py"),
        ("o settings.local.json forçado com add -f", ".claude/settings.local.json"),
        ("o safety-net.log do hook forçado com add -f", ".claude/hooks/safety-net.log"),
        ("um safety-net.log em docs/, pelo negado em qualquer pasta", "docs/safety-net.log"),
    )
    for nome, caminho in casos:
        g, w, _ = sobreposto(tmp, "pc")
        escreve(os.path.join(w, caminho), "x\n")
        git(g, w, "add", "-f", caminho, hooks=False)
        r = git(g, w, "commit", "-q", "-m", "Tenta")
        conferir(f"o pre-commit recusa {nome}, dizendo o caminho",
                 r.returncode != 0 and caminho in r.stdout + r.stderr)
        conferir(f"a recusa de {nome} diz o repositório do ambiente, sem a palavra interna",
                 "não pode entrar no repositório do ambiente" in r.stdout + r.stderr
                 and "sobreposto" not in r.stdout + r.stderr)

    g, w, _ = sobreposto(tmp, "pc-ok")
    escreve(os.path.join(w, "docs", "ok.md"), "ok\n")
    r = confirmar(g, w, "Permitido")
    conferir("o pre-commit deixa passar o que está em prumo/caminhos", r.returncode == 0)

    g, w, _ = sobreposto(tmp, "pc-lista")
    fora = V.caminhos_fora(g, ["docs/a.md", "docs/sub/b.md", "docs/safety-net.log",
                               ".claude/settings.local.json", "codigo.py"])
    conferir("caminhos_fora separa o permitido do negado e do fora",
             fora == ["docs/safety-net.log", ".claude/settings.local.json", "codigo.py"])


def provas_do_pre_push(tmp):
    s = segredos()
    tok = s["token"][1]
    linha_tok = s["token"][0]

    g, w, r = sobreposto(tmp, "pp-limpo", confirmado="local")
    escreve(os.path.join(w, "docs", "ok.md"), "ok\n")
    confirmar(g, w, "Limpo")
    rc = git(g, w, "push", "-q", "ambiente", "main")
    conferir("um envio limpo passa pelo pre-push e chega ao servidor", rc.returncode == 0 and servidor_tem(r))

    g, w, r = sobreposto(tmp, "pp-sem-host")
    escreve(os.path.join(w, "docs", "ok.md"), "ok\n")
    confirmar(g, w, "Limpo")
    rc = git(g, w, "push", "-q", "ambiente", "main")
    conferir("sem remoto confirmado, o pre-push recusa e o servidor não recebe nada",
             rc.returncode != 0 and not servidor_tem(r))
    conferir("a recusa sem remoto diz o repositório do ambiente, sem a palavra interna",
             "não está confirmado neste repositório do ambiente" in rc.stdout + rc.stderr
             and "sobreposto" not in rc.stdout + rc.stderr)

    g, w, r = sobreposto(tmp, "pp-outro-host", confirmado="outro.exemplo")
    escreve(os.path.join(w, "docs", "ok.md"), "ok\n")
    confirmar(g, w, "Limpo")
    rc = git(g, w, "push", "-q", "ambiente", "main")
    conferir("com outro host confirmado, o pre-push recusa", rc.returncode != 0 and not servidor_tem(r))

    g, w, r = sobreposto(tmp, "pp-achado", confirmado="local")
    escreve(os.path.join(w, "docs", "nota.txt"), "oi\n" + linha_tok + "\n")
    confirmar(g, w, "Com segredo")
    sha = head(g, w)
    rc = git(g, w, "push", "-q", "ambiente", "main")
    saida = rc.stdout + rc.stderr
    conferir("o achado recusa o envio e o servidor não recebe nada", rc.returncode != 0 and not servidor_tem(r))
    conferir("a recusa diz o commit, o arquivo:linha e o tipo, sem o segredo inteiro",
             sha[:12] in saida and "docs/nota.txt:2" in saida and "token GitHub" in saida and tok not in saida)

    g, w, r = sobreposto(tmp, "pp-fora", confirmado="local")
    escreve(os.path.join(w, "codigo.py"), "print(1)\n")
    confirmar(g, w, "Código sem hook", hooks=False)
    rc = git(g, w, "push", "-q", "ambiente", "main")
    conferir("um caminho fora, commitado com o hook desligado, é recusado no push",
             rc.returncode != 0 and not servidor_tem(r) and "codigo.py" in rc.stdout + rc.stderr)
    conferir("a recusa no push diz o repositório do ambiente, sem a palavra interna",
             "não pode sair do repositório do ambiente" in rc.stdout + rc.stderr
             and "sobreposto" not in rc.stdout + rc.stderr)

    g, w, r = sobreposto(tmp, "pp-aceito", confirmado="local")
    escreve(os.path.join(w, "docs", "nota.txt"), "oi\n" + linha_tok + "\n")
    confirmar(g, w, "Com segredo aceito")
    achados = V.achados_da_faixa(g, None, head(g, w))
    escreve(os.path.join(g, V.ARQ_ACEITOS), "".join(V.impressao(a) + "\n" for a in achados))
    rc = git(g, w, "push", "-q", "ambiente", "main")
    conferir("o achado aceito passa no pre-push", rc.returncode == 0 and servidor_tem(r))
    git(g, w, "branch", "outro", hooks=False)
    rc = git(g, w, "push", "-q", "ambiente", "outro")
    conferir("o aceito não volta num ramo novo, com o histórico inteiro",
             rc.returncode == 0 and servidor_tem(r, "refs/heads/outro"))

    g, w, r = sobreposto(tmp, "pp-ramo", confirmado="local")
    escreve(os.path.join(w, "docs", "base.md"), "base\n")
    confirmar(g, w, "Base")
    sha_m = head(g, w)
    git(g, w, "push", "-q", "ambiente", "main")
    git(g, w, "checkout", "-q", "-b", "feat", hooks=False)
    escreve(os.path.join(w, "docs", "feat.txt"), "oi\n" + linha_tok + "\n")
    confirmar(g, w, "Ramo com segredo")
    sha_f = head(g, w)
    rc = gancho(g, w, "pre-push", f"refs/heads/feat {sha_f} refs/heads/feat {sha_m}\n", "ambiente", r)
    conferir("o pre-push varre a faixa de um ramo que não é main",
             rc.returncode != 0 and sha_f[:12] in rc.stdout + rc.stderr)

    g, w, r = sobreposto(tmp, "pp-historico", confirmado="local")
    escreve(os.path.join(w, "docs", "antes.md"), "oi\n" + linha_tok + "\n")
    confirmar(g, w, "Antes")
    sha1 = head(g, w)
    escreve(os.path.join(w, "docs", "depois.md"), "limpo\n")
    confirmar(g, w, "Depois")
    sha2 = head(g, w)
    rc = gancho(g, w, "pre-push", f"refs/heads/main {sha2} refs/heads/main {'0' * 40}\n", "ambiente", r)
    conferir("sha remoto zero: o histórico inteiro é varrido",
             rc.returncode != 0 and sha1[:12] in rc.stdout + rc.stderr)
    rc = gancho(g, w, "pre-push", f"refs/heads/main {sha2} refs/heads/main {'1' * 40}\n", "ambiente", r)
    conferir("sha remoto que não existe aqui: o histórico inteiro é varrido", rc.returncode != 0)
    rc = gancho(g, w, "pre-push", f"refs/heads/main {sha2} refs/heads/main {sha1}\n", "ambiente", r)
    conferir("sha remoto que existe: só a faixa depois dele é varrida, e passa", rc.returncode == 0)

    g, w, r = sobreposto(tmp, "pp-url", confirmado="local")
    rc = gancho(g, w, "pre-push", "", "ambiente", s["url"][0] + "/x.git")
    conferir("a URL com credencial não sai na recusa, só o host",
             rc.returncode != 0 and "servidor.exemplo" in rc.stdout + rc.stderr
             and "senhaforte" not in rc.stdout + rc.stderr)


def ambiente_restaurado_antes(antes):
    for k, v in antes.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v


def main():
    tmp = tempfile.mkdtemp(prefix="ambiente-varredura-")
    antes = {k: os.environ.get(k) for k in ("HOME", "GIT_CONFIG_GLOBAL", "GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL",
                                           "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL", *VARIAVEIS_GIT)}
    try:
        ambiente_de_prova(tmp)
        provas_de_fonte()
        provas_das_formas(tmp)
        provas_de_historico(tmp)
        provas_do_pre_commit(tmp)
        provas_do_pre_push(tmp)
    finally:
        ambiente_restaurado_antes(antes)
        shutil.rmtree(tmp, ignore_errors=True)


main()
print(f"ambiente-varredura: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
