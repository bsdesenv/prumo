"""Etapas ignorar e trava do instalar: o que escrever no git, e o que ficou para o usuário.

planejar(ctx, etapa) é puro: lê o estado e devolve (acoes, pendencias), sem escrever. O instalar
executa as ações e chama de novo; as pendências valem as da segunda chamada, por isso saem do
estado atual (um .gitignore com mudança não commitada, por exemplo).

ctx: "git" é a raiz do repositório, ou None; "manifesto"["ignorar"] tem "time" e "escolha";
"respostas"["valor"]["ignorar"] é maquina, time, nao ou None, ["versionar"] é nenhum, spec, docs, ambos
ou None (sem resposta, spec/ e docs/ ficam fora, e a pendência pede a escolha), e ["trava"] é True,
False ou None.
Pendência: {"categoria", "onde", "texto"}; categoria "git" no ignorar e "trava" na trava.
Sem resposta não há ação: a pendência mostra o que seria escrito e o comando para responder.
"""
import os
import subprocess

from instalador.respostas import IGNORAR, VERSIONAR, hooks_proprios, ler_kit_json

HOOKS_PATH = "spec/_fontes/hooks"
GITIGNORE = ".gitignore"
# Formas (ver _forma) que a escolha de versionar tira do ignore.
VERSIONADOS = {"spec": {"spec"}, "docs": {"docs"}, "ambos": {"spec", "docs"}}


def _git(proj, *args):
    try:
        r = subprocess.run(["git", "-C", proj, *args], capture_output=True, text=True)
    except OSError:
        return 1, ""
    return r.returncode, r.stdout.strip()


def _forma(linha):
    """A forma única de um caminho: docs, docs/, /docs/ e **/docs/* viram "docs".
    Comentário e negação não cobrem nada (None)."""
    s = linha.strip()
    if not s or s.startswith(("#", "!")):
        return None
    while s.startswith("**/"):
        s = s[3:]
    s = s.lstrip("/")
    for fim in ("/**", "/*", "/"):
        if s.endswith(fim):
            s = s[:-len(fim)]
    return s


def _formas(caminho):
    """As formas que um arquivo de ignore já cobre. Lê cada arquivo sozinho: o
    git check-ignore para no primeiro que casa e esconderia o .gitignore atrás do exclude
    (armadilha 3 do Passo 2)."""
    try:
        with open(caminho, encoding="utf-8") as f:
            linhas = f.read().splitlines()
    except OSError:
        return set()
    return {x for x in map(_forma, linhas) if x}


def _na_raiz(ctx):
    raiz = ctx.get("git")
    return bool(raiz) and os.path.realpath(raiz) == os.path.realpath(ctx["proj"])


def _sem_git(categoria):
    return [{"categoria": categoria, "onde": ".git",
             "texto": "O projeto não é a raiz de um repositório git: rode `git init` na raiz, ou use "
                      "--projeto com a raiz, e rode o instalar de novo."}]


def _caminho_git(proj, o_que):
    """O caminho que o git dá (em worktree o .git é arquivo), absoluto."""
    code, rel = _git(proj, "rev-parse", "--git-path", o_que)
    return os.path.join(proj, rel) if code == 0 and rel else os.path.join(proj, ".git", o_que)


def _alvos(man, resp, versao, exclude, poupados=frozenset()):
    """As linhas que a escolha (ignorar, versionar) manda ter em cada arquivo. É a mesma regra que
    escreve e a que remove: mudar a escolha tira o que ela não manda mais. poupados são as formas
    que ficam fora do ignore mesmo sem resposta de versionar (ver _rastreados)."""
    if resp not in IGNORAR:
        return {}
    fora = VERSIONADOS.get(versao or "nenhum", set()) | set(poupados)
    escolha = [c for c in man["escolha"] if _forma(c) not in fora]
    time = [c for c in man["time"] if _forma(c) not in fora]
    if resp == "maquina":
        return {exclude: escolha, GITIGNORE: time}
    if resp == "time":
        return {GITIGNORE: time + escolha}
    return {}


def _linhas_exatas(proj, arquivo):
    """As linhas do arquivo, sem a quebra: o remove só tira a linha exata que o kit escreveu."""
    caminho = arquivo if os.path.isabs(arquivo) else os.path.join(proj, arquivo)
    try:
        with open(caminho, encoding="utf-8") as f:
            return f.read().splitlines()
    except OSError:
        return []


def _rastreados(proj, man, versao):
    """As formas de spec/ e docs/ que o projeto já versiona, quando versionar está sem resposta. O
    kit é o hóspede: sem a escolha, o instalar não põe no ignore nem manda tirar do índice o que o
    time já versiona, porque o commit apagaria a pasta do repositório de todo mundo."""
    if versao is not None:
        return set()
    achadas = set()
    for c in man["time"] + man["escolha"]:
        if _forma(c) in ("spec", "docs"):
            code, lista = _git(proj, "ls-files", "--", c)
            if code == 0 and lista:
                achadas.add(_forma(c))
    return achadas


def _ignorar(ctx):
    proj, man = ctx["proj"], ctx["manifesto"]["ignorar"]
    valor = ctx["respostas"]["valor"]
    resp = valor.get("ignorar")
    versao = valor.get("versionar")
    exclude = _caminho_git(proj, "info/exclude")
    no_ignore = _formas(os.path.join(proj, GITIGNORE))
    no_exclude = _formas(exclude)
    pend = []

    # O que o time versiona não entra no ignore: a escolha de versionar vence a lista do manifesto.
    # Sem resposta, vale o padrão (nada sai do ignore) e a pendência pede a escolha.
    poupados = _rastreados(proj, man, versao)
    fora = VERSIONADOS.get(versao, set()) | poupados
    time = [c for c in man["time"] if _forma(c) not in fora]
    escolha = [c for c in man["escolha"] if _forma(c) not in fora]
    if poupados:
        nomes = " e ".join(sorted(f + "/" for f in poupados))
        pend.append({"categoria": "git", "onde": "versionar",
                     "texto": f"{nomes} já tem arquivo versionado, e a escolha de versionar está sem "
                              f"resposta: o instalar não põe no ignore nem tira do índice o que o time "
                              f"versiona. Responda `--versionar docs`, `spec` ou `ambos` para seguir "
                              f"versionando; `--versionar nenhum` só se deve sair do repositório."})
    elif versao is None:
        pend.append({"categoria": "git", "onde": "versionar",
                     "texto": "Sem resposta sobre versionar spec/ e docs/. Com `--versionar nenhum`, "
                              "`spec`, `docs` ou `ambos`, o instalar grava a escolha; sem ela, os dois "
                              "ficam fora do repositório."})

    # o que cada resposta escreve: (arquivo, caminho). O exclude e o .gitignore se olham em separado.
    desejados = _alvos(man, resp, versao, exclude, poupados)
    alvos = None if resp not in IGNORAR else [(arquivo, c) for arquivo, linhas in desejados.items()
                                               for c in linhas]

    if alvos is None:
        previsto = ["  .git/info/exclude: " + ", ".join(escolha),
                    "  .gitignore: " + ", ".join(time)]
        pend.append({"categoria": "git", "onde": "ignorar",
                     "texto": "Sem resposta sobre o ignore. Com `--ignorar maquina` o instalar escreveria:\n"
                              + "\n".join(previsto) + "\nCom `--ignorar time`, tudo no .gitignore. "
                              "Responda com `--ignorar maquina`, `--ignorar time` ou `--ignorar nao`."})
        return [], pend

    # A escolha antiga, gravada no kit.json, diz o que o kit escreveu: o que ela mandava e a nova não
    # manda mais sai por linha-fora, só a linha exata. Sem registro anterior, não se toca em nada.
    anterior = ler_kit_json(proj).get("git")
    anterior = anterior if isinstance(anterior, dict) else {}
    prev_resp = anterior.get("ignorar")
    prev_versao = anterior.get("versionar") if anterior.get("versionar") in VERSIONAR else "nenhum"
    remocoes = []
    if prev_resp in IGNORAR:
        for arquivo, linhas in _alvos(man, prev_resp, prev_versao, exclude).items():
            for c in linhas:
                if c not in desejados.get(arquivo, []) and c in _linhas_exatas(proj, arquivo):
                    remocoes.append({"tipo": "linha-fora", "arquivo": arquivo, "texto": c})
    removidos = {a["texto"] for a in remocoes}
    for c in man["time"] + man["escolha"]:
        if _forma(c) in fora and _forma(c) in (no_ignore | no_exclude) and c not in removidos:
            pend.append({"categoria": "git", "onde": c,
                         "texto": f"{c} está no ignore, e a escolha de versionar manda versionar. Tire a "
                                  f"linha de .gitignore e de .git/info/exclude, e commite a mudança."})

    removidos_ignore = {_forma(a["texto"]) for a in remocoes if a["arquivo"] == GITIGNORE}
    removidos_exclude = {_forma(a["texto"]) for a in remocoes if a["arquivo"] == exclude}
    acoes = list(remocoes)
    for arquivo, c in alvos:
        if arquivo == exclude:
            formas = (no_exclude - removidos_exclude) | (no_ignore - removidos_ignore)
        else:
            formas = no_ignore - removidos_ignore
        if _forma(c) in formas:  # a linha que já cobre não se repete
            continue
        acoes.append({"tipo": "linha", "arquivo": arquivo, "texto": c})

    # o docs/ e cobertura de time, nao escolha: sem ela no .gitignore, fica pendente
    for c in time:
        if _forma(c) not in no_ignore and not any(
                a["arquivo"] == GITIGNORE and a["texto"] == c for a in acoes):
            pend.append({"categoria": "git", "onde": c,
                         "texto": f"{c} não está no .gitignore, e a cobertura de time dele não é escolha: "
                                  f"`echo '{c}' >> .gitignore` e commite."})

    # ignorado que o git ainda rastreia
    cobertos = no_ignore | no_exclude | {_forma(a["texto"]) for a in acoes}
    for c in time + escolha:
        if _forma(c) in cobertos:
            code, lista = _git(proj, "ls-files", "--", c)
            if code == 0 and lista:
                pend.append({"categoria": "git", "onde": c,
                             "texto": f"{c} está no ignore, mas o git ainda rastreia arquivos dele. "
                                      f"`git rm --cached -r {c}` tira do índice, e o commit remove "
                                      f"para todo mundo que atualizar."})

    # .gitignore com a linha do kit e mudança ainda não commitada
    if no_ignore & {_forma(c) for c in time + escolha}:
        code, st = _git(proj, "status", "--porcelain", "--", GITIGNORE)
        if code == 0 and st:
            pend.append({"categoria": "git", "onde": GITIGNORE,
                         "texto": "O .gitignore mudou e só vale para o time depois do commit: "
                                  "`git add .gitignore && git commit -m \"chore: ignora material de IA\"`."})
    return acoes, pend


def _trava(ctx):
    proj = ctx["proj"]
    resp = ctx["respostas"]["valor"].get("trava")
    _, atual = _git(proj, "config", "--get", "core.hooksPath")
    if resp is None:
        return [], [{"categoria": "trava", "onde": "trava",
                     "texto": f"Sem resposta sobre a trava. Com `--trava sim` o instalar roda "
                              f"`git config core.hooksPath {HOOKS_PATH}` (só neste clone). "
                              f"Responda com `--trava sim` ou `--trava nao`."}]
    if resp is False:
        if atual == HOOKS_PATH:
            return [], [{"categoria": "trava", "onde": "core.hooksPath",
                         "texto": f"A trava está ativa e a resposta foi nao: `git config --unset core.hooksPath`."}]
        return [], []
    if atual == HOOKS_PATH:
        return [], []
    proprios = hooks_proprios(proj)  # a mesma regra da pergunta: nunca divergem
    if proprios:
        return [], [{"categoria": "trava", "onde": "hooks",
                     "texto": f"Já há hook em uso ({', '.join(sorted(proprios))}) e o core.hooksPath os "
                              f"desligaria. Mova-os para {HOOKS_PATH}/ e rode "
                              f"`git config core.hooksPath {HOOKS_PATH}`."}]
    if atual:
        return [], [{"categoria": "trava", "onde": "core.hooksPath",
                     "texto": f"core.hooksPath já vale {atual}: o instalar não troca. Para usar a trava: "
                              f"`git config core.hooksPath {HOOKS_PATH}`."}]
    return [{"tipo": "git-config", "chave": "core.hooksPath", "valor": HOOKS_PATH}], []


def planejar(ctx, etapa):
    categoria = "git" if etapa == "ignorar" else "trava"
    if not _na_raiz(ctx):
        return [], _sem_git(categoria)
    return _ignorar(ctx) if etapa == "ignorar" else _trava(ctx)
