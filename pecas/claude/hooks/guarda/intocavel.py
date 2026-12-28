"""O comando ou a ferramenta lê um arquivo intocável?

A lista é o `permissions.deny` do settings.json vizinho da pasta `hooks`: `Read(...)` vale para quem lê, e `Edit(...)` e
`Write(...)`, para as ferramentas que escrevem. As ferramentas nativas do Claude Code já a obedecem; este juiz a leva ao Bash e
às ferramentas do plugin do OpenCode. Quem escreve pelo terminal (`>`, `cp`) não é conferido: é limite declarado.

- do_comando(lidos, programas): o motivo, ou None. `lidos` é o que o usos.visiveis devolve.
- da_ferramenta(ferramenta, entrada, pasta): (alvo, motivo), ou None.
"""
import json
import os
import re
from functools import lru_cache, partial

import busca
import disco
import usos

HOOKS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETTINGS = os.path.join(HOOKS, "..", "settings.json")            # com `hooks` num link, o vizinho é o do destino dele
RAIZ = os.path.realpath(os.path.dirname(os.path.dirname(HOOKS)))  # e a raiz é a do projeto que tem o link
REGRA = re.compile(r"(Read|Edit|Write)\((.+)\)")
CURINGAS = {"**/": "(?:.*/)?", "**": ".*", "*": "[^/]*", "?": "[^/]"}
PEDACOS = re.compile(r"(\*\*/|\*\*|\*|\?)")
MAGIA = re.compile(r"^:(?:\(([^)]*)\)|([!^/]*):?)(.*)$")          # git: ':(exclude)x', ':!x', ':^x', ':/x'
CURINGA_DO_GIT = re.compile(r"[*?\[\\]")
ILEGIVEL = ("arquivo intocável - lista %s(...) ilegível em .claude/settings.json: sem ela o juiz não sabe o que liberar. "
            "Para usar a trava neste projeto, rode npx @bsdesenv/prumo instalar.")


def _regex(padrao):
    """(base, regex do resto) na sintaxe do Claude Code: "//x" é absoluto, "~/x" é da home, "/x" e "x" são da raiz."""
    if padrao.startswith("//"):
        base, corpo = "/", padrao[2:]
    elif padrao.startswith("~/"):
        base, corpo = os.path.expanduser("~") + "/", padrao[2:]
    else:
        base, corpo = RAIZ + "/", re.sub(r"^\.?/", "", padrao)
    return base, "".join(CURINGAS.get(p) or re.escape(p) for p in PEDACOS.split(corpo))


def _junta(regras):
    """Uma regex só para a lista, com o começo comum fora da alternativa: a andada testa cada arquivo da pasta. A barra do fim
    é opcional: quem confere a põe no caminho, e uma passada vale para o arquivo e para a pasta."""
    grupos, fundo = {}, CURINGAS["**/"]
    for _, base, corpo in regras:
        comeco = fundo if corpo.startswith(fundo) else ""
        grupos.setdefault(re.escape(base) + comeco, []).append(corpo[len(comeco):])
    return re.compile("(?:%s)/?" % ("|".join("%s(?:%s)" % (c, "|".join(r)) for c, r in grupos.items()) or "(?!)"))


class Lista:
    """Os padrões do deny, de quem lê (`Read`) e de quem escreve (`Edit`). O que não se lê fica vazio, e o juiz barra."""

    def __init__(self):
        self.regras = {"Read": [], "Edit": []}
        try:
            with open(SETTINGS, encoding="utf-8") as f:
                for regra in json.load(f)["permissions"]["deny"]:
                    m = REGRA.fullmatch(regra)
                    if m:
                        self.regras["Read" if m.group(1) == "Read" else "Edit"].append((regra, *_regex(m.group(2))))
        except (OSError, ValueError, LookupError, TypeError, re.error):
            self.regras = {"Read": [], "Edit": []}
        self.juntas = {tipo: _junta(regras) for tipo, regras in self.regras.items()}

    def casa(self, caminho, tipo="Read"):
        """A regra que o caminho casa, como arquivo ou como pasta (`x/**` pega a própria x), ou None."""
        alvo = caminho + "/"
        if self.juntas[tipo].fullmatch(alvo):
            return next(r for r, base, corpo in self.regras[tipo] if re.fullmatch("%s(?:%s)/?" % (re.escape(base), corpo), alvo))
        return None


def _no_projeto(caminho):
    """O caminho como fica dentro do projeto, ou None se não passa por ele. O trecho mais curto que chega ao projeto por um
    link vira o caminho resolvido, e o resto fica como foi escrito: o link de dentro que aponta para fora conta pelo nome."""
    if caminho == RAIZ or caminho.startswith(RAIZ + "/"):
        return caminho
    partes = caminho.split("/")
    for i in range(2, len(partes) + 1):
        destino = os.path.realpath("/".join(partes[:i]))
        if destino == RAIZ or destino.startswith(RAIZ + "/"):
            return os.path.join(destino, *partes[i:])
    return None


def _caminho(texto, pasta, lista, tipo="Read"):
    """O motivo se o caminho está na lista, escrito, pelo alvo do link ou por dentro do projeto. Sem pasta, só o absoluto."""
    escrito = os.path.expanduser(texto)
    if not (pasta or os.path.isabs(escrito)):
        return None
    absoluto = os.path.normpath(os.path.join(pasta or "/", escrito))
    for forma in (absoluto, os.path.realpath(absoluto), _no_projeto(absoluto)):
        regra = forma and lista.casa(forma, tipo)
        if regra:
            return "arquivo intocável - %s casa com %s do .claude/settings.json" % (texto, regra)
    return None


def _outras(base):
    """(as formas que acham, as que podam) a mais de uma pasta andada: a lista se ancora na raiz resolvida."""
    dentro = _no_projeto(base)
    achar = [f for f in dict.fromkeys((os.path.realpath(base), dentro)) if f and f != base]
    return achar, [dentro] if dentro and dentro != base else []


def _varrido(lista, caminho, base, outras):
    """O caminho achado na andada de `base` está na lista?"""
    return lista.casa(caminho) or outras and any(lista.casa(os.path.join(o, os.path.relpath(caminho, base))) for o in outras)


def _resumo(achados, pasta):
    relativos = sorted(os.path.relpath(a, pasta) for a in achados)
    resto = " e mais %d" % (len(relativos) - 5) if len(relativos) > 5 else ""
    return ", ".join(relativos[:5]) + resto + ", da lista do .claude/settings.json."


def _na_busca(andada, lista):
    """A busca recursiva lê arquivo da lista? A pasta da lista não se anda, e a mensagem traz a exclusão pronta."""
    _, regra, filtro, _, raizes = andada
    for raiz, desde in raizes:
        raiz = os.path.normpath(raiz)
        achar, podar = _outras(raiz)
        entra = lambda pasta: not _varrido(lista, pasta, raiz, podar)          # noqa: E731
        lidos = busca.arquivos(raiz, filtro, desde if regra.get("pathspec") else None, entra=entra)
        achados = [c for c in lidos if _varrido(lista, c, raiz, achar)]
        if achados:
            nomes = {os.path.relpath(a, desde) if regra.get("pathspec") else os.path.basename(a) for a in achados}
            saida = " ".join(regra["exclusao"].replace("*.env*", n) for n in sorted(nomes))
            return ("arquivo intocável - busca recursiva em %s lê %s Estreite o diretório, use --include, ou exclua: %s"
                    % (os.path.relpath(raiz, RAIZ), _resumo(achados, RAIZ), saida))
    return None


def _no_indice(pasta, comandos, depois_de_que, lista):
    """O git grep lê arquivo da lista? Lê o que o ls-files lista. Dentro de pasta da lista só conta o que o pathspec nomeia,
    conferido à parte, como na busca recursiva."""
    achar, podar = _outras(pasta)

    @lru_cache(maxsize=None)
    def podada(d):
        if d == "/" or (pasta + "/").startswith(d + "/"):
            return False
        return bool(_varrido(lista, d, pasta, podar)) or podada(os.path.dirname(d))

    achados = []
    for comando in comandos:
        for rel in (disco.git(pasta, *comando) or "").split("\0"):
            caminho = os.path.normpath(os.path.join(pasta, rel))
            if rel and not podada(os.path.dirname(caminho)) and _varrido(lista, caminho, pasta, achar):
                achados.append(caminho)
    if not achados:
        return None
    saida = " ".join("':!%s'" % r for r in sorted(os.path.relpath(a, pasta) for a in achados))
    return ("arquivo intocável - git grep em %s lê %s Estreite o pathspec ou %s%s"
            % (os.path.relpath(pasta, RAIZ), _resumo(achados, pasta), depois_de_que, saida))


def _nomeado(item):
    """O trecho do pathspec que o git lê pelo nome, até o último diretório antes do curinga ("" se não há); None se exclui."""
    magia = MAGIA.match(item)
    if magia:
        palavras, curtas = (magia.group(1) or "").split(","), magia.group(2) or ""
        if "exclude" in palavras or "!" in curtas or "^" in curtas:
            return None
        item = "" if "top" in palavras or "/" in curtas else magia.group(3)
    antes = CURINGA_DO_GIT.split(item, maxsplit=1)[0]
    return item if antes == item else antes[:antes.rfind("/") + 1]


def _pasta_do_git(palavras, inicio, pasta, com_valor):
    """(posição do subcomando, pasta em que ele roda): as opções globais vêm antes dele, e o -C muda a pasta."""
    i = inicio + 1
    while i < len(palavras) and palavras[i].startswith("-"):
        opcao = palavras[i]
        if opcao == "-C" and i + 1 < len(palavras):
            destino = os.path.expanduser(palavras[i + 1])
            pasta = os.path.normpath(os.path.join(pasta or "", destino)) if pasta or os.path.isabs(destino) else None
        i += 2 if opcao in com_valor else 1
    return i, pasta


def _do_git_grep(uso, programas):
    """O que conferir no git grep. Ele não lê por operando de caminho, e sim pelo pathspec, na pasta em que roda."""
    git = programas["intocavel"]["git"]
    palavras = [str(p) for p in uso.palavras]
    i, pasta = _pasta_do_git(palavras, uso.inicio, uso.pasta, git["globais_com_valor"])
    if palavras[i:i + 1] != ["grep"]:
        return
    resto = palavras[i + 1:]
    argumentos = list(busca.argumentos(usos.Uso(palavras[i:]), git["com_valor"]))
    opcoes, valores = {o for _, o, _ in argumentos}, {p for p, _, _ in argumentos}
    fim = resto.index("--") if "--" in resto else len(resto)
    soltas = [p for k, p in enumerate(resto[:fim], 1) if not p.startswith("-") and k not in valores]
    depois, separado = resto[fim + 1:], "--" in resto
    if not opcoes & {"-e", "-f"}:                       # a primeira palavra solta é o padrão, antes ou depois do `--`
        del (soltas or depois)[:1]
    if not separado and pasta and not opcoes & {"--no-index", "--untracked"}:
        while soltas and disco.git(pasta, "rev-parse", "--verify", "-q", soltas[0]) is not None:
            del soltas[0]                               # sem o `--`, o que é revisão não é pathspec
    pathspec = depois if separado else soltas
    nomeados = [n for n in map(_nomeado, pathspec) if n is not None]
    for operando in [n for n in nomeados if n] + ([] if nomeados else ["."]):
        yield partial(_caminho, operando, pasta)
    if "--no-index" in opcoes:
        andada = busca.andada(uso, programas, (), [pasta] if pasta else None)
        if andada and andada[-1]:
            yield partial(_na_busca, andada)
    elif pasta:
        comandos = [["ls-files", "-z", "--", *pathspec]]
        if "--untracked" in opcoes:
            ignora = [] if "--no-exclude-standard" in opcoes else ["--exclude-standard"]
            comandos.append(["ls-files", "-z", "--others", *ignora, "--", *pathspec])
        como = "exclua, somando ao pathspec: " if pathspec or separado else "exclua: -- "
        yield partial(_no_indice, pasta, comandos, como)


def _listadas(uso, regra):
    """As pastas que a listagem recursiva percorre. No find, são as palavras antes da primeira opção."""
    if regra.get("antes_das_opcoes"):
        depois = [str(p) for p in uso.palavras[uso.inicio + 1:] if p not in ("-H", "-L", "-P")]
        return depois[:next((i for i, p in enumerate(depois) if p.startswith(("-", "(", "!"))), len(depois))] or ["."]
    argumentos = list(busca.argumentos(uso, regra["com_valor"]))
    if regra.get("pede") and not any(o in regra["pede"] for _, o, _ in argumentos):
        return []
    valores = {p for p, _, _ in argumentos}
    return [p for i, p in uso.conferidas() if i > uso.inicio and i not in valores and not p.startswith("-")] or ["."]


def _do_uso(uso, programas):
    """O que conferir num comando que roda aqui."""
    dado = programas["intocavel"]
    if uso.programa == "git":
        yield from _do_git_grep(uso, programas)
        return
    regra = busca.regra_de(uso, programas["busca"])[1]
    if uso.programa in dado["listagem"]:
        lidos = _listadas(uso, dado["listagem"][uso.programa])
    elif regra:                                         # o padrão e o valor do filtro não são caminho
        argumentos = list(busca.argumentos(uso, regra["com_valor"]))
        lidos = busca.dados_ao_grep(uso, {p for p, _, _ in argumentos}, programas)
        andada = busca.andada(uso, programas, (), [uso.pasta] if uso.pasta else None, so_dados=True)
        if andada and andada[-1]:
            yield partial(_na_busca, andada)
    elif uso.programa in dado["imprime"]:
        lidos = [p for i, p in uso.conferidas() if i > uso.inicio and not p.startswith("-")]
    else:
        return
    for operando in lidos:
        yield partial(_caminho, operando, uso.pasta)


def _pedidos(lidos, programas):
    """Cada coisa a conferir, como função que recebe a lista e devolve o motivo ou None. O que um lançador leva a outro lugar
    (docker exec, ssh) lê o arquivo de lá: não conta, nem ele nem o comando que se entrega a ele. O `<` é daqui."""
    fora = {n.split()[0] for n in programas["lancadores"]} | set(programas["roda_texto"])
    fora -= set(programas["intocavel"]["aqui"])
    remotos, de_la = [], []
    for uso in lidos:
        if fora & {os.path.basename(p) for p in uso.palavras[:uso.inicio + 1]}:
            remotos.append(uso)
            for texto in [p for p in uso.palavras[uso.inicio:] if re.search(r"\s", p)] + list(uso.escritos):
                de_la += [u.palavras for u in usos.visiveis(texto, uso.pasta, programas)]
    for uso in lidos:
        if uso.palavras in de_la:
            de_la.remove(uso.palavras)
        elif uso.lido:
            for arquivo in uso.le:
                yield partial(_caminho, arquivo, uso.pasta)
            if uso not in remotos:
                yield from _do_uso(uso, programas)


def do_comando(lidos, programas):
    """O motivo se algum comando lê arquivo da lista, ou None."""
    pedidos = list(_pedidos(lidos, programas))
    if not pedidos:
        return None
    lista = Lista()
    if not lista.regras["Read"]:
        return ILEGIVEL % "Read"
    return next(filter(None, (pedido(lista) for pedido in pedidos)), None)


def _da_entrada(ferramenta, entrada, pasta):
    """Os caminhos que a ferramenta toca. Grep, Glob e LS sem caminho trabalham na pasta corrente."""
    caminhos = [entrada[k] for k in ("file_path", "filePath", "path") if isinstance(entrada.get(k), str) and entrada[k]]
    padrao, patch = entrada.get("pattern"), entrada.get("patchText")
    # No Glob a pasta pode vir no padrão: a parte até o primeiro curinga é caminho. No Grep o pattern é regex.
    if ferramenta == "Glob" and isinstance(padrao, str):
        partes = padrao.split("/")
        fixo = partes[:next((i for i, p in enumerate(partes) if re.search(r"[*?\[{]", p)), len(partes))]
        if fixo:
            caminhos.append(os.path.join(caminhos[0] if caminhos else pasta, "/".join(fixo)))
    if isinstance(patch, str):                          # o apply_patch: cada arquivo que ele cria, edita, apaga ou renomeia
        caminhos += re.findall(r"^\*\*\* (?:(?:Add|Update|Delete) File|Move to): (.+?)\s*$", patch, re.M)
    return caminhos or ([] if ferramenta in ("Read", "Edit", "Write") else [pasta])


def da_ferramenta(ferramenta, entrada, pasta):
    """(alvo, motivo) se a ferramenta toca arquivo da lista dela, ou None."""
    if ferramenta not in ("Read", "Grep", "Glob", "LS", "Edit", "Write"):
        return None
    pasta = pasta or RAIZ
    caminhos = _da_entrada(ferramenta, entrada, pasta)
    if not caminhos:
        return None
    tipo = "Edit" if ferramenta in ("Edit", "Write") else "Read"
    lista = Lista()
    if not lista.regras[tipo]:
        return ferramenta, ILEGIVEL % tipo
    for caminho in caminhos:
        motivo = _caminho(caminho, pasta, lista, tipo)
        if motivo:
            return "%s %s" % (ferramenta, caminho), motivo
    return None
