"""Etapas ignorar e trava do instalar: o que escrever no git, e o que ficou para o usuário.

planejar(ctx, etapa) é puro: lê o estado e devolve (acoes, pendencias), sem escrever. O instalar
executa as ações e chama de novo; as pendências valem as da segunda chamada, por isso saem do
estado atual (um .gitignore com mudança não commitada, por exemplo).

ctx: "git" é a raiz do repositório, ou None; "manifesto"["ignorar"] tem "time" e "escolha";
"respostas"["valor"]["ignorar"] é maquina, time, nao ou None, ["versionar"] é nenhum, spec, docs, ambos
ou None (sem resposta, spec/ e docs/ ficam fora, e a pendência pede a escolha), e ["trava"] é True,
False ou None. Com a instalação terminada (há spec/produto.md), o que foi escolhido para o git e ainda não
está nele vira uma pendência com o git add e o commit.
Pendência: {"categoria", "onde", "texto"}; categoria "git" no ignorar e "trava" na trava.
Sem resposta não há ação: a pendência mostra o que seria escrito e o comando para responder.
"""
import os
import re
import shlex

from instalador import acoes as acoes_mod
from instalador import atalho as atalho_mod
from instalador import destinos as D
from instalador.borda.settings import ler_settings
from instalador.respostas import IGNORAR, VERSIONAR, hooks_proprios, ler_kit_json, na_raiz_git
from instalador.respostas import git as _git

# As linhas do ./prumo no info/exclude, nesta ordem: o arquivo fica fora do git, e uma pasta prumo/ nunca some dele.
LINHAS_ATALHO = ("/prumo", "!/prumo/")
HOOKS_PATH = "spec/_fontes/hooks"
GITIGNORE = ".gitignore"
PRODUTO = "spec/produto.md"  # o roteiro a escreve: é o sinal de que a instalação terminou
MENSAGEM_DO_AMBIENTE = "chore: ambiente de IA"
# Formas (ver _forma) que a escolha de versionar tira do ignore.
VERSIONADOS = {"spec": {"spec"}, "docs": {"docs"}, "ambos": {"spec", "docs"}}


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


def _destinos_do_kit(proj):
    """O git.destinos do kit.json (AC-2102), ou None: sem ele, vale a escolha legada."""
    git_kit = ler_kit_json(proj).get("git")
    destinos = git_kit.get("destinos") if isinstance(git_kit, dict) else None
    return destinos if isinstance(destinos, dict) else None


def _anterior(proj, man, exclude, grupos, destinos_primeiro):
    """O que o kit escreveu antes, lido do kit.json: {arquivo: linhas}. Com git.destinos, são as linhas que
    D.linhas_exclude dele manda ao exclude (ErroDestinos: nada a tirar); sem ele, o ignorar e o versionar
    legados, pela regra de _alvos. Com as duas formas no kit.json, o ramo legado usa o ignorar e o ramo de
    destinos usa o destinos (destinos_primeiro). Sem registro, {}: não se toca em nada."""
    git_kit = ler_kit_json(proj).get("git")
    git_kit = git_kit if isinstance(git_kit, dict) else {}
    dest = git_kit.get("destinos")
    dest = dest if isinstance(dest, dict) else None
    if git_kit.get("ignorar") in IGNORAR and (not destinos_primeiro or dest is None):
        versao = git_kit.get("versionar") if git_kit.get("versionar") in VERSIONAR else "nenhum"
        return _alvos(man, git_kit["ignorar"], versao, exclude)
    if dest is not None:
        try:
            return {exclude: D.linhas_exclude(dest, grupos)}
        except D.ErroDestinos:
            return {}
    return {}


def atalho_no_exclude(proj):
    """As ações que acertam o info/exclude do código para o ./prumo, lidas do git como está agora: onde ele ignora o
    spec/_fontes, o atalho também; onde essa pasta vai no commit, ou com o nome já da pessoa, as linhas do kit saem.
    Em dia, nenhuma."""
    if not na_raiz_git(proj):
        return []
    exclude = _caminho_git(proj, "info/exclude")
    ja = _linhas_exatas(proj, exclude)
    if not atalho_mod.ocupado(proj) and _git(proj, "check-ignore", "-q", "spec/_fontes")[0] == 0:
        return [{"tipo": "linha", "arquivo": exclude, "texto": c} for c in LINHAS_ATALHO if c not in ja]
    if all(c in ja for c in LINHAS_ATALHO):  # só o par é do kit: um /prumo sozinho é da pessoa
        return [{"tipo": "linha-fora", "arquivo": exclude, "texto": c} for c in LINHAS_ATALHO]
    return []


def acertar_atalho(proj, escreve, dizer=None):
    """Depois que o atualizar, o clonar ou o receber mexeram no projeto: diz que o nome está ocupado, quando há a quem
    dizer, e com escreve acerta o exclude."""
    if dizer and atalho_mod.ocupado(proj):
        dizer(atalho_mod.OCUPADO)
    if escreve:
        for falha in acoes_mod.executar(atalho_no_exclude(proj), proj)["falhou"]:
            (dizer or print)(falha["motivo"])


def _sai(proj, antes, desejados):
    """O que a escolha anterior escreveu e a nova não manda: sai por linha-fora, só a linha exata."""
    return [{"tipo": "linha-fora", "arquivo": arquivo, "texto": c}
            for arquivo, linhas in antes.items() for c in linhas
            if c not in desejados.get(arquivo, []) and c in _linhas_exatas(proj, arquivo)]


def _intocaveis(kit, proj):
    """Os padrões de arquivo intocável, na forma do pathspec glob do git: as regras Read(...) do deny do
    settings.json do kit e as que o projeto somou ao dele. A de fora da raiz (//x, ~/x) não vale aqui."""
    padroes = []
    for caminho in (os.path.join(kit, "pecas", "claude", "settings.json"),
                    os.path.join(proj, ".claude", "settings.json")):
        permissoes = (ler_settings(caminho) or {}).get("permissions")
        regras = permissoes.get("deny") if isinstance(permissoes, dict) else None
        for regra in regras if isinstance(regras, list) else []:
            achou = re.fullmatch(r"Read\((?!//|~)/?(.+)\)", str(regra))
            if achou and achou.group(1) not in padroes:
                padroes.append(achou.group(1))
    return padroes


def _no_git_add(proj, pathspec):
    """O que um git add do pathspec deixaria para o commit: o que está no índice e o que ainda não está, sem o
    ignorado. O repositório embutido vem como a pasta, com a barra no fim."""
    _, saida = _git(proj, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", pathspec)
    return {n for n in saida.split("\0") if n}


def _comando(proj, alvos, mensagem):
    """O git add e o commit que a tela mostra. Com outra coisa já separada no índice, o commit repete os caminhos,
    para não a levar junto; sem nada separado fica curto, e cabe na tela."""
    lista = " ".join(map(shlex.quote, alvos))
    so_isto = " -- " + lista if _git(proj, "diff", "--cached", "--name-only")[1] else ""
    return 'git add %s && git commit -m "%s"%s' % (lista, mensagem, so_isto)


def _guardar(proj, kit, escolhidos, gitignore):
    """A pendência que pede para guardar no git o que foi escolhido para ele, ou None. Só com a instalação
    terminada, e só o que ainda não tem nada no HEAD. gitignore: a mudança dele vai no mesmo comando. Ficam fora
    o arquivo intocável, o que é só desta máquina e o repositório embutido, pelo padrão e não pelo nome: vale
    também para o que nascer antes de o comando ser colado."""
    if not os.path.exists(os.path.join(proj, PRODUTO)):
        return None
    novos = {}
    for c in escolhidos:
        if not _git(proj, "ls-tree", "-r", "HEAD", "--", c)[1]:  # sem commit nenhum, o ls-tree não dá nada
            novos[c] = _no_git_add(proj, c)
    todos = set().union(*novos.values()) if novos else set()
    if not todos:
        return None
    exclusoes = [(":(exclude,glob)" + p, _no_git_add(proj, ":(glob)" + p))
                 for p in _intocaveis(kit, proj) + list(D.DA_MAQUINA)]
    exclusoes += [(":(exclude,literal)" + n.rstrip("/"), {n}) for n in sorted(todos) if n.endswith("/")]
    excluidos = set().union(*(tira for _, tira in exclusoes))
    caminhos = [c for c, achados in novos.items() if achados - excluidos]
    if not caminhos:
        return None
    falta, fora = set().union(*(novos[c] for c in caminhos)), []
    for pathspec, tira in exclusoes:  # só as que tiram alguma coisa daqui, e uma vez
        if tira & falta:
            fora.append(pathspec)
            falta -= tira
    alvos = ([GITIGNORE] if gitignore else []) + [c.rstrip("/") for c in caminhos] + fora
    comando = _comando(proj, alvos, MENSAGEM_DO_AMBIENTE)
    return {"categoria": "git", "onde": ", ".join(caminhos), "caminhos": caminhos, "gitignore": gitignore,
            "comando": comando,
            "texto": f"Ainda fora do git, e a sua escolha é guardar no projeto: `{comando}`."}


def _ignorar_destinos(ctx, destinos):
    """O destino por grupo: o info/exclude recebe as linhas do destinos.py, e o .gitignore não ganha linha.
    As linhas que o kit escreveu antes (a escolha legada ou os destinos anteriores) saem por linha exata,
    e o caminho rastreado que passa a ficar fora vira a pendência git rm --cached. Não lê ignorar nem versionar."""
    proj, man = ctx["proj"], ctx["manifesto"]["ignorar"]
    grupos = ctx["manifesto"].get("grupos") or D.GRUPOS_PADRAO
    exclude = _caminho_git(proj, "info/exclude")
    try:
        desejadas = D.linhas_exclude(destinos, grupos)
    except D.ErroDestinos as erro:
        return [], [{"categoria": "git", "onde": "destinos", "texto": str(erro)}]

    # O registro do que o kit escreveu antes sai do kit.json (destinos ou ignorar e versionar). Sem ele,
    # não se tira nada.
    remocoes = _sai(proj, _anterior(proj, man, exclude, grupos, True), {exclude: desejadas})
    acoes = list(remocoes)
    formas = _formas(exclude) - {_forma(a["texto"]) for a in remocoes if a["arquivo"] == exclude}
    for c in desejadas:
        if _forma(c) in formas:  # a linha que já cobre não se repete
            continue
        acoes.append({"tipo": "linha", "arquivo": exclude, "texto": c})

    pend = []
    for c in desejadas:
        code, lista = _git(proj, "ls-files", "--", c)
        if code == 0 and lista:
            pend.append({"categoria": "git", "onde": c,
                         "texto": f"{c} está no ignore, mas o git ainda rastreia arquivos dele. "
                                  f"`git rm --cached -r {c}` tira do índice, e o commit remove "
                                  f"para todo mundo que atualizar."})

    liberar, apesar = D.liberar(destinos, grupos)  # os caminhos dos grupos que vão com o projeto
    guardar = _guardar(proj, ctx["kit"], liberar + apesar, False)
    if guardar:
        pend.append(guardar)
    return acoes, pend


def _ignorar(ctx):
    proj, man = ctx["proj"], ctx["manifesto"]["ignorar"]
    grupos = ctx["manifesto"].get("grupos") or D.GRUPOS_PADRAO
    valor = ctx["respostas"]["valor"]
    # A escolha nova (AC-2102): git.destinos na resposta vence; o ignorar da resposta é o legado e vence o
    # kit.json; sem nenhum dos dois na resposta, vale o git.destinos do kit.json.
    destinos = valor.get("destinos")
    if not isinstance(destinos, dict) and valor.get("ignorar") not in IGNORAR:
        destinos = _destinos_do_kit(proj)
    if isinstance(destinos, dict):
        return _ignorar_destinos(ctx, destinos)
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
    remocoes = _sai(proj, _anterior(proj, man, exclude, grupos, False), desejados)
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
    mudou = False
    if no_ignore & {_forma(c) for c in time + escolha}:
        code, st = _git(proj, "status", "--porcelain", "--", GITIGNORE)
        mudou = code == 0 and bool(st)

    # o que a escolha de versionar manda ao git; quando falta, um comando só leva também o .gitignore
    guardar = _guardar(proj, ctx["kit"], [c for c in man["escolha"] + man["time"]
                                          if _forma(c) in VERSIONADOS.get(versao, set())], mudou)
    if guardar:
        pend.append(guardar)
    elif mudou:
        pend.append({"categoria": "git", "onde": GITIGNORE,
                     "texto": "O .gitignore mudou e só vale para o time depois do commit: "
                              "`%s`." % _comando(proj, [GITIGNORE], "chore: ignora material de IA")})
    return acoes, pend


def _trava(ctx):
    proj = ctx["proj"]
    resp = ctx["respostas"]["valor"].get("trava")
    _, atual = _git(proj, "config", "--get", "core.hooksPath")
    if resp is None:
        return [], [{"categoria": "trava", "onde": "trava",
                     "texto": f"Sem resposta sobre a trava. Com `--trava sim` o instalar roda "
                              f"`git config core.hooksPath {HOOKS_PATH}` (só nesta máquina). "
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
