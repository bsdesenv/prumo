#!/usr/bin/env python3
"""O projeto da 1.6.x segue com o servidor que o agente ligou nele.

Ate a 1.6.x a instalacao gravava o servidor MCP de uma stack nos quatro arquivos que o agente mexe e que o kit
trata como instancia (o .mcp.json, o opencode.json, o pleno.md do Claude Code e o settings.local.json). O kit novo
nao grava mais servidor nenhum, e o atualizar nao pode tirar o que o projeto usa.

O projeto da 1.6.x e montado como a instalacao dela o deixava: instala-se com o kit de hoje, e os quatro arquivos
(os que o runtime escolhido tem) sao trocados pelo conteudo da tag v1.6.2, lido do git, com o caminho do servidor e
as demais lacunas preenchidos com valores de teste. Depois roda-se o atualizar (o diagnostico e o --aplicar) do kit
novo, e os arquivos tem de ficar iguais, byte por byte. A tag vem do git, como no atualizar.test.py e no
atualizar-sem-escrita.test.py: o checkout do CI e inteiro (fetch-depth 0), e sem a tag o caso reprova, nao some.
"""
import os
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAG = "v1.6.2"
tempfile.tempdir = os.path.realpath("/tmp") if os.path.isdir("/tmp") else os.path.realpath(tempfile.gettempdir())
falhas = []

# arquivo do projeto -> (origem na tag, o runtime que o traz)
QUATRO = {
    ".mcp.json": ("pecas/mcp/mcp.json", "claude"),
    "opencode.json": ("pecas/mcp/opencode.json", "opencode"),
    ".claude/agents/pleno.md": ("pecas/claude/agents/pleno.md", "claude"),
    ".claude/settings.local.json": ("pecas/claude/settings.local.json", "claude"),
}
SERVIDOR = "laravel-boost"
PREENCHER = {"<NOME DO PROJETO>": "Projeto de teste", "<MODELO_PLENO>": "modelo-de-teste",
             "<MODELO_PRINCIPAL>": "provedor/modelo-de-teste", "<MODELO_LEVE>": "provedor/modelo-leve-de-teste"}


def conferir(nome, ok, detalhe=""):
    print(("ok     " if ok else "FALHA  ") + nome + ("" if ok else (" :: " + detalhe if detalhe else "")))
    if not ok:
        falhas.append(nome)


def ler(caminho):
    try:
        with open(caminho, "rb") as f:
            return f.read()
    except OSError:
        return None


def da_tag(origem):
    r = subprocess.run(["git", "-C", AQUI, "show", f"{TAG}:{origem}"], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def como_a_1_6_deixava(origem, artisan):
    """O arquivo da tag com as lacunas preenchidas: o caminho do servidor e o que o agente preenchia."""
    texto = da_tag(origem).decode("utf-8").replace("<CAMINHO_ABSOLUTO_ARTISAN>", artisan)
    for lacuna, valor in PREENCHER.items():
        texto = texto.replace(lacuna, valor)
    return texto.encode("utf-8")


def ambiente(base):
    """A configuracao isolada: nem o HOME, nem o git global, nem a lista de termos da maquina entram."""
    home = os.path.join(base, "home")
    os.makedirs(home)
    cfg = os.path.join(base, "gitconfig")
    with open(cfg, "w"):
        pass
    env = {**os.environ, "HOME": home, "GIT_CONFIG_GLOBAL": cfg, "GIT_CONFIG_NOSYSTEM": "1", "PRUMO_SEM_DETECCAO": "1"}
    for var in ("PRUMO_SO_PADROES", "GITHUB_ACTIONS", "GITHUB_EVENT_NAME", "NO_COLOR"):
        env.pop(var, None)
    return env


def instalar(env, projeto, runtimes):
    os.makedirs(projeto)
    subprocess.run(["git", "init", "-q", projeto], env=env, check=True, capture_output=True)
    r = subprocess.run([sys.executable, os.path.join(AQUI, "instalar.py"), "--projeto", projeto, "--runtimes", runtimes,
                        "--ignorar", "nao", "--versionar", "nenhum", "--trava", "nao", "--sem-perguntas"],
                       env=env, capture_output=True, text=True, cwd=env["HOME"], stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise SystemExit("a instalacao de preparo falhou (%d):\n%s" % (r.returncode, (r.stdout + r.stderr)[-1500:]))


def atualizar(env, projeto, *args):
    return subprocess.run([sys.executable, os.path.join(AQUI, "atualizar.py"), "--projeto", projeto, *args], env=env,
                          capture_output=True, text=True, cwd=env["HOME"], stdin=subprocess.DEVNULL)


def mudados(projeto, esperado):
    """Os arquivos que nao estao como no esperado ({arquivo: bytes}): a checagem byte a byte."""
    return sorted(rel for rel, dados in esperado.items() if ler(os.path.join(projeto, rel)) != dados)


tag_existe = subprocess.run(["git", "-C", AQUI, "rev-parse", "--verify", "-q", f"refs/tags/{TAG}"],
                            capture_output=True).returncode == 0
conferir(f"a tag {TAG} existe (no CI, o checkout precisa de fetch-depth 0)", tag_existe)
if not tag_existe:
    print(f"atualizar-stack-herdada: {len(falhas)} falha(s)")
    sys.exit(1)

with tempfile.TemporaryDirectory(prefix="stack-herdada-") as base:
    # o servidor era de um projeto: o caminho do artisan fica dentro da pasta de teste, nunca de uma maquina
    for runtimes, no_projeto in (("claude", {".mcp.json", ".claude/agents/pleno.md", ".claude/settings.local.json"}),
                                 ("opencode", {"opencode.json"}),
                                 ("claude,opencode", set(QUATRO))):
        nome = runtimes.replace(",", "+")
        env = ambiente(os.path.join(base, "amb-" + nome))
        projeto = os.path.join(base, "proj-" + nome)
        instalar(env, projeto, runtimes)
        artisan = os.path.join(projeto, "artisan")
        esperado = {}
        for rel, (origem, _) in QUATRO.items():
            if not os.path.exists(os.path.join(projeto, rel)):
                continue
            novo = como_a_1_6_deixava(origem, artisan)
            conferir(f"{nome}: o {rel} da {TAG} liga o {SERVIDOR}, e o kit novo instala outro conteudo",
                     SERVIDOR.encode() in novo and ler(os.path.join(projeto, rel)) != novo)
            with open(os.path.join(projeto, rel), "wb") as f:
                f.write(novo)
            esperado[rel] = novo
        conferir(f"{nome}: o projeto traz so os arquivos do runtime ({sorted(no_projeto)})", set(esperado) == no_projeto)
        conferir(f"{nome}: nenhuma lacuna fica nos arquivos, e o caminho do servidor e o da pasta de teste",
                 not any(l.encode() in d for d in esperado.values() for l in [*PREENCHER, "<CAMINHO_ABSOLUTO_ARTISAN>"]))
        if ".claude/agents/pleno.md" in esperado:
            conferir(f"{nome}: o pleno da {TAG} lista mcp__{SERVIDOR} na linha tools:",
                     any(l.startswith("tools:") and f"mcp__{SERVIDOR}" in l.replace(",", " ").split()
                         for l in esperado[".claude/agents/pleno.md"].decode().splitlines()))

        for modo, args in (("diagnostico", ()), ("--aplicar", ("--aplicar",)), ("--aplicar de novo", ("--aplicar",))):
            r = atualizar(env, projeto, *args)
            conferir(f"{nome}: o atualizar ({modo}) rodou", "atualizar: kit" in r.stdout and "Traceback" not in r.stderr
                     and r.returncode in (0, 1), (r.stdout + r.stderr)[-600:])
            fora = mudados(projeto, esperado)
            conferir(f"{nome}: depois do atualizar ({modo}), os arquivos ficam iguais byte por byte", not fora,
                     f"mudaram: {fora}")
        if ".claude/agents/pleno.md" in esperado:
            pleno = ler(os.path.join(projeto, ".claude/agents/pleno.md")).decode()
            conferir(f"{nome}: o pleno segue com a ferramenta do servidor (mcp__{SERVIDOR} na linha tools:)",
                     any(l.startswith("tools:") and f"mcp__{SERVIDOR}" in l.replace(",", " ").split()
                         for l in pleno.splitlines()))

        # A mutacao: um byte a mais, depois do atualizar, em cada um dos arquivos, e a checagem acusa so aquele
        for rel in sorted(esperado):
            caminho = os.path.join(projeto, rel)
            with open(caminho, "ab") as f:
                f.write(b" ")
            conferir(f"{nome}: mutacao, um byte a mais em {rel} e a checagem acusa", mudados(projeto, esperado) == [rel])
            with open(caminho, "wb") as f:
                f.write(esperado[rel])
        conferir(f"{nome}: desfeita a mutacao, a checagem fica limpa", not mudados(projeto, esperado))

print(f"atualizar-stack-herdada: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
