"""A busca recursiva chega a um arquivo de segredo?

A regra é uma só, para todo programa de busca: a busca que lê o oculto barra quando há segredo na pasta que ela anda e o
filtro dela não o tira pelo nome. A guarda não imita o programa: não segue link, não lê a ordem dos globs e não conhece os
tipos do `rg`. O que só se fecha assim é limite declarado (docs/DOCUMENTACAO.md, seção 10.1B).

- A busca anda as pastas onde o comando pode estar: a de origem, que nunca sai (o leitor não diz se o `cd` rodou), e a de cada
  `cd` ou `pushd` com caminho escrito, a partir de cada pasta possível (`disco.depois_do_cd`). O que a guarda não resolve (`cd -`, `popd`, o que só o
  shell abre) deixa a pasta desconhecida, e a busca que não escreve o caminho barra.
  O lançador local (`sudo`, `timeout`) roda na pasta do shell, e o remoto (`docker exec`, `ssh`), numa que a guarda não vê:
  nos dois a busca anda as mesmas pastas, que é o mais conservador.
- chega(uso, regras, programas, pastas): o motivo (texto) ou None.
- Cada programa é uma entrada em `busca`, no dados/programas.json. Programa novo é dado, sem código:
  - `abre`: as opções que o fazem ler o oculto (`-u -u` é a opção repetida), ou `sempre`, quando ele o lê sem opção;
  - `com_valor`: as opções que levam a palavra seguinte, para ela não virar pasta;
  - `inclui`, `exclui` e `poda`: as opções de filtro, do arquivo que entra, do que sai e da pasta que não se anda;
  - `globs`: as opções em que o `!` do começo exclui; `pathspec`: o filtro do git, que casa o caminho e não o nome;
  - `exclusao`: o que a mensagem ensina a escrever.
  - Um texto no lugar da entrada é o nome do programa que tem as mesmas opções.
"""
import os
import re
from fnmatch import fnmatchcase

import disco

VCS = ".git"                                                # a pasta do git não tem segredo por nome, e é a maior de todas
NUMERO = re.compile(r"\d+")
COMECO_DO_GLOB = re.compile(r"^!?(?:\*\*/)*")               # `!` e `**/`, que não mudam o nome que o glob casa
PATHSPEC_EXCLUIDO = re.compile(r"^:(?:!|\^|\(exclude\))(.*)$")      # git grep -- ':!*.env'
DESCONHECIDA = "a guarda não sabe em que pasta a busca roda (depois de `cd -`, `popd`...): escreva o caminho da pasta na busca"


class Filtro:
    """O que a busca lê, pelo nome do arquivo. Com inclusão, só entra o nome que casa uma delas; sem inclusão, só sai o que
    casa uma exclusão. O glob que não casa pelo nome não tira nada: na dúvida, a busca lê."""

    def __init__(self, argumentos, palavras, regra):
        self.inclui, self.exclui, self.poda = [], [], []
        for _, opcao, valor in argumentos:
            for glob in disco.formas(valor):
                if opcao in regra.get("inclui", ()):
                    self.inclui.append(glob)
                if opcao in regra.get("exclui", ()):
                    self.exclui.append(glob)
                if opcao in regra.get("poda", ()):
                    self.poda.append(glob)
                if opcao in regra.get("globs", ()):
                    self._glob(glob.lower() if opcao == "--iglob" else glob)
        if regra.get("pathspec"):
            self._pathspec(palavras)

    def _glob(self, glob):
        """`-g X` inclui o arquivo; `-g !X` exclui o arquivo e a pasta, e com a barra no fim só a pasta."""
        nome = COMECO_DO_GLOB.sub("", glob)
        if not glob.startswith("!"):
            self.inclui.append("*" if "\\" in nome else nome.rsplit("/", 1)[-1])
            return
        self.poda.append(nome.rstrip("/"))
        if not nome.endswith("/"):
            self.exclui.append(nome)

    def _pathspec(self, palavras):
        """O `:!X` exclui. Depois do `--`, a inclusão só restringe quando toda ela é curinga: a pasta escrita e o `:/` são onde
        andar. As chaves abrem como no shell."""
        formas = [f for p in palavras for f in disco.formas(p)]
        self.exclui += [m.group(1) for m in map(PATHSPEC_EXCLUIDO.match, formas) if m]
        dados = [f for f in formas[formas.index("--") + 1:] if not PATHSPEC_EXCLUIDO.match(f)] if "--" in formas else []
        if all(disco.CURINGA.search(f) and not f.startswith(":") for f in dados):
            self.inclui += dados

    def le(self, nome):
        if self.inclui:
            return any(fnmatchcase(nome, g) for g in self.inclui)
        return not any(fnmatchcase(nome, g) for g in self.exclui)

    def anda(self, pasta):
        return pasta != VCS and not any(fnmatchcase(pasta, g) for g in self.poda)


def _regra(uso, buscas):
    """(nome, regra) do programa de busca, ou (nome, None) quando o programa não é de busca."""
    nome = "git grep" if uso.programa == "git" and "grep" in uso.palavras[uso.inicio + 1:] else uso.programa
    regra = buscas.get(nome)
    return nome, buscas[regra] if isinstance(regra, str) else regra


def _argumentos(uso, com_valor):
    """(posição do valor, opção, valor) das opções até o `--`. O grupo curto dá uma opção por letra, e a letra que pede
    valor leva o resto do grupo ou a palavra seguinte, que é a única com posição."""
    ps = uso.palavras
    for i in range(uso.inicio + 1, len(ps)):
        p = ps[i]
        if p == "--":
            return
        if i in uso.so_texto or not p.startswith("-"):
            continue
        seguinte = (i + 1, str(ps[i + 1])) if i + 1 < len(ps) else (None, "")
        if p.startswith("--"):
            opcao, igual, valor = p.partition("=")
            posicao, valor = (None, valor) if igual or opcao not in com_valor else seguinte
            yield posicao, opcao, valor
            continue
        for k, letra in enumerate(p[1:], 2):
            if "-" + letra in com_valor:
                posicao, valor = (None, p[k:].lstrip("=")) if p[k:] else seguinte
                yield posicao, "-" + letra, valor
                break
            yield None, "-" + letra, ""


def _abre(argumentos, filtro, regra, nomes):
    """A opção que faz a busca ler o oculto, ou None. O glob do `rg` que casa um nome de segredo o lê mesmo sem ela."""
    if regra.get("sempre"):
        return ""
    dadas = [o for _, o, _ in argumentos] + [o + "=" + v for _, o, v in argumentos]
    for opcao in regra["abre"]:
        if dadas.count(opcao.split()[0]) >= len(opcao.split()):
            return opcao
    if "globs" in regra:
        return next(("-g " + g for g in filtro.inclui if any(fnmatchcase(n, g) for n in nomes)), None)
    return None


def _dados_ao_grep(uso, valores, programas):
    """As palavras que são caminho dado ao grep: o que sobra depois do padrão, que é a primeira palavra solta (ou o valor de
    `-e`), dos valores de opção e dos números. Com `-f` (arquivo de padrões) não há padrão solto."""
    ps = uso.palavras
    com_f = {i + 1 for i, p in enumerate(ps) if p in programas["da_arquivo"] or re.fullmatch(r"-[A-Za-z]*f", p)}
    explicito = bool(com_f) or any(p in programas["da_o_padrao"] or re.fullmatch(r"-[A-Za-z]*e", p) for p in ps[uso.inicio + 1:])
    soltas = [i for i in range(uso.inicio + 1, len(ps)) if not ps[i].startswith("-") and i not in valores
              and i not in com_f and not NUMERO.fullmatch(ps[i])]
    return [ps[i] for i in soltas if i not in uso.so_texto] if explicito else [ps[i] for i in soltas[1:]]


def _raizes(uso, valores, programas, pastas):
    """(pasta andada, pasta de partida) em cada pasta possível: as dadas ou, sem nenhuma, a própria. O grep que só recebe caminho
    que não é pasta não anda nada, salvo o que só o shell abre (`$x`). None: pasta desconhecida e caminho não escrito inteiro."""
    soltas = [p for i, p in enumerate(uso.palavras)
              if i > uso.inicio and not p.startswith("-") and i not in valores and i not in uso.so_texto]
    dados = _dados_ao_grep(uso, valores, programas)
    if pastas is None:
        if not (dados and all(os.path.isabs(disco.aberta(p)) for p in dados)):
            return None
        return [(c, "/") for p in dados for c in disco.diretorios(p, ["/"])]
    nada = dados and not uso.inicio and uso.programa.endswith("grep") and not any(disco.SO_O_SHELL_ABRE.search(p) for p in dados)
    raizes = []
    for pasta in pastas:
        dadas = [c for p in soltas for c in disco.diretorios(p, [pasta])]
        raizes += [(c, pasta) for c in dadas or ([] if nada else [pasta])]
    return raizes


def _segredo_em(raiz, regras, filtro, desde):
    """O primeiro arquivo de segredo que a busca lê a partir de `raiz`, ou None. Com `desde`, o filtro casa o caminho a partir
    dele, e não o nome."""
    for onde, pastas, nomes in os.walk(raiz):
        pastas[:] = [p for p in pastas if filtro.anda(p)]
        for nome in nomes:
            if regras.nomeia(nome):
                caminho = os.path.join(onde, nome)
                if filtro.le(os.path.relpath(caminho, desde) if desde else nome):
                    return os.path.normpath(caminho)
    return None


def chega(uso, regras, programas, pastas):
    """O motivo se a busca chega a um segredo que ela não exclui, ou None. `pastas`: onde o comando pode estar, ou None."""
    programa, regra = _regra(uso, programas["busca"])
    if regra is None:
        return None
    argumentos = list(_argumentos(uso, regra["com_valor"]))
    filtro = Filtro(argumentos, uso.palavras, regra)
    abre = _abre(argumentos, filtro, regra, regras.sem_glob)
    if abre is None:
        return None
    valores = {posicao for posicao, _, _ in argumentos if posicao is not None}
    raizes = _raizes(uso, valores, programas, pastas)
    if raizes is None:
        return DESCONHECIDA
    for raiz, pasta in raizes:
        achado = _segredo_em(raiz, regras, filtro, pasta if regra.get("pathspec") else None)
        if achado:
            chamada = " ".join(p for p in (programa, abre) if p)
            return "%s chega ao arquivo de segredo %s: exclua-o da busca (%s)" % (chamada, achado, regra["exclusao"])
    return None
