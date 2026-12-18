"""O juiz do segredo: toda citação do arquivo tem de ser explicada.

Ele não pergunta se o programa lê arquivo. Pergunta se o comando cita um arquivo de segredo fora de um uso inofensivo: ver
se existe, listar, mudar permissão, excluir de uma busca, entregar a quem só o carrega (--env-file). Citação que ninguém
explica barra, e o que a guarda não consegue ler também, se o texto cita o segredo.

- julga(texto, pasta): o motivo (texto) ou None.
- Os nomes de segredo, os modelos livres e os objetos de código vêm de `segredos` (dados/segredos.json), e o que só olha, o
  que carrega e a busca recursiva vêm de `programas` (dados/programas.json). O que fica aqui é a forma das regex e a
  gramática do que olha.
- Campo de código (`process.env.X`, `import.meta.env[...]`) não é citação. O objeto de código sozinho (`app.env`) é nome de
  arquivo, e só deixa de ser citação quando o programa não abre o argumento como arquivo e a pasta onde o comando roda não
  tem arquivo com esse nome (`php artisan config:show app.env`, sem `app.env` no disco). Depois de um `cd`, o disco da pasta
  não responde pela nova, e o nome conta.
- A busca recursiva olha o disco pelo que o programa lê: a opção de oculto, o glob ou o tipo do `rg` que alcança um nome
  fixo de segredo (os de `segredos`) e a opção que segue link. Com a opção de oculto, anda o disco com
  o filtro. Anda a pasta que ela percorre, em largura. Achou segredo que a busca não exclui, barra. A inclusão do `rg`
  que não alcança nome fixo não olha o disco, e o glob que a guarda não sabe casar olha. A exclusão que casa o segredo o
  tira, em qualquer ordem.
- As chaves de cada palavra valem abertas, como o shell as abre (`.e{n,}v`), e a que não cabe no teto de alternativas vale
  `*`.
- O link vale pelo alvo para quem abre o arquivo, só neste disco: atrás de um lançador (`docker exec`, `ssh`) ou depois
  de um `cd`, a guarda não olha. O curinga é expandido em qualquer nome do caminho.
- O LIMITE é das entradas do disco que um comando faz a guarda ver, somadas as buscas e os curingas. Passou, barra, porque
  não deu para conferir.
- Programa de texto que abre arquivo (`getline`, `system`, `r`, `w`, `load`) é conferido pelo texto do programa.
"""
import collections
import fnmatch
import os
import re

import dados
import usos as lei
from leitor import NaoLi

LIMITE = 100000                 # entradas do disco que um comando faz a guarda ver
VCS = ".git"                    # a busca não tem segredo por nome lá dentro, e a pasta é a maior de todas
EXCLUI = re.compile(r"(?<!\S):[!^]\S*|:\(exclude\)\S*")      # pathspec do git que exclui: ':!.env'
GLOB_EXCLUIDO = re.compile(r"^(?:-\w|--[\w-]+=)?!(.+)$")     # -g '!.env*', --glob=!.env*: o `!` exclui
ARQUIVO = "arquivo"                                          # a que serve o glob que a busca recebe: ao arquivo,
PASTA = "pasta"                                              # à pasta, a ambos, ou à inclusão (o que casa entra)
AMBOS = "ambos"
INCLUIDO = "incluido"
INCLUI = "--include"                                         # grep --include=GLOB: só entra na busca o arquivo que casa
GLOB_LONGO = "--glob"                                        # rg -g GLOB: sem `!` é inclusão, com `!` é exclusão
GLOB_CURTO = "-g"
CURTAS = re.compile(r"-([A-Za-z.]+)")                        # o começo de um grupo de opções curtas: -rn, -.l, -lg*
COM_VALOR = "ABCDdefm"                                       # as letras que pedem valor, e encerram o grupo: no grep,
COM_VALOR_RG = "ABCEMTdefgjmrt"                              # no rg
COM_VALOR_AG = "ABCGgm"                                      # e no ag
VALOR_SEPARADO = re.compile(r"-[dgtT]|--(?:directories|glob|iglob|type|type-add|type-not)")   # o valor não é caminho
GLOB_RG = re.compile(r"-g|--i?glob")
TIPO_RG = re.compile(r"-t|--type")
INCLUI_TIPO = "include:"                                     # rg --type-add 'x:include:sh,php'
PATHSPEC_EXCLUIDO = re.compile(r"^:(?:!|\^|\(exclude\))(.*)$")  # git grep -- ':!*.env'
SO_NUMERO = re.compile(r"\d+")
PATCH = re.compile(r"-[pu]|--patch|-[SGL].*")                # git log que mostra o conteúdo: o diff e a busca nele
CURINGA = re.compile(r"[*?\[]")                              # o que faz o shell trocar o nome pelos que há no disco
CHAVE = re.compile(r"\{([^{}]*)\}")                          # a chave mais de dentro
# O caminho que o shell expande e o glob daqui não: variável, crase, barra, chave e as classes `[^a]` e `[[:alpha:]]`.
NAO_FIRME = re.compile(r"[$`\\{]|\[[\[^]")
# O que abre arquivo no programa de texto: awk (`getline < "x"`, `"cmd" | getline`, `print > "x"`, `system("cmd")`), sed
# (`r x`, `1r x`, `w x`, `s/a/b/w x`, `e cmd`) e yq (`load("x")`).
CHAMA = re.compile(r"\b(?:getline|system)\b")
ANTES_DO_NOME = re.compile(r"(?:[<>|]|(?<![A-Za-z])[rRwW])\s*[\"']?$|(?<![A-Za-z])e\s+[^\"';\n]*$|\(\s*[\"'][^\"']*$")
MUDA_PASTA = re.compile(r"cd|pushd|popd")                       # builtins do shell que trocam a pasta: depois deles, `pasta` já não vale
NAO_LI = "não li o comando e ele cita um arquivo de segredo: escreva-o em partes mais simples"


class PastaGrande(Exception):
    """A busca ou o curinga passa do LIMITE de entradas."""


class Regras:
    """As regex da citação, montadas dos nomes, dos modelos e dos objetos de código de `segredos`."""

    def __init__(self, segredos):
        modelos = "|".join(re.escape(m) for m in segredos["modelos"])
        corpos, prefixados, miolos = [], [], []
        for nome in segredos["nomes"]:
            prefixo, miolo = nome.startswith("*"), nome.lstrip("*")
            miolos.append(miolo)
            corpo = re.escape(miolo) + r"(?!\.(?:%s)\b)" % modelos
            if prefixo:
                prefixados.append(re.escape(miolo))
                corpo = r"(?!(?:%s)%s)[\w-]*" % (modelos, re.escape(miolo)) + corpo
            corpos.append(corpo)
        nomes = "|".join(corpos)
        # Depois de lido, a barra marca o regex (`\.env`) e não cita; antes de ler, `cat \.env` já é o arquivo.
        self.cita = re.compile(r"(?<![\w.\\!)\]^])(?:" + nomes + r")(?![\w-])")
        self.antes_de_ler = re.compile(r"(?<![\w.!)\]^])(?:" + nomes + r")(?![\w-])")
        objetos = "|".join(re.escape(o) for o in segredos["objetos_de_codigo"])
        pares = "|".join(prefixados)
        self.campo = re.compile(r"\b(?:%s)(?:%s)(?=[.\[])" % (objetos, pares))
        self.fraca = re.compile(r"(?:%s)(?:%s)" % (objetos, pares))
        self.sem_glob = [n for n in segredos["nomes"] if not any(c in n for c in "*?[")]
        self.miolos = tuple(m for m in set(miolos) if not any(o != m and o in m for o in miolos))   # o que já contém outro sai
        self.vistas, self.expansoes = 0, {}     # do comando: o que ele fez a guarda ver no disco, e o curinga já expandido

    def pode_citar(self, nome):
        """Filtro barato, antes do achados: a regex só acha o nome que tem o miolo de algum segredo, e o resto não passa."""
        return any(m in nome for m in self.miolos)

    def achados(self, texto, antes_de_ler=False):
        """Os pedaços do texto que citam o segredo, cada um com o dizer se é só um nome que parece campo de código."""
        limpo = self.campo.sub("", EXCLUI.sub("", texto))
        regex = self.antes_de_ler if antes_de_ler else self.cita
        return [(m.group(), bool(self.fraca.fullmatch(m.group())) and not limpo[:m.start()].endswith("/"))
                for m in regex.finditer(limpo)]

    def curinga(self, palavra):
        """O curinga que o shell expande até o segredo: .e*, .en?, .[e]nv. O * sozinho não alcança arquivo oculto."""
        ultima = palavra.strip("\"'").split("/")[-1]
        return ultima.startswith(".") and any(c in ultima for c in "*?[") and any(
            fnmatch.fnmatchcase(n, ultima) for n in self.sem_glob)

    def cita_palavra(self, palavra, abre_arquivo=True, pasta=None):
        """A palavra cita o segredo? O nome que parece campo de código só deixa de contar quando o programa não abre o
        argumento e não há, na pasta onde o comando roda, um arquivo com esse nome (nem link, nem quebrado): na dúvida, conta."""
        achou = any(abre_arquivo or not fraca or (pasta is not None and os.path.lexists(os.path.join(pasta, nome)))
                    for nome, fraca in self.achados(palavra))
        return achou or any(self.curinga(f) for f in palavra.split())

    def cita_texto(self, texto):
        """Para o que a guarda não leu: o texto inteiro, sem aspas, que tiraria a palavra do lugar. A barra invertida vale
        das duas formas: tirada, como o shell a tira (`.en\\v`), e mantida, porque num `\\n` literal ela separa."""
        sem_aspas = re.sub(r"[\"']", "", texto)
        for lido in (sem_aspas, re.sub(r"\\\n?", "", sem_aspas)):
            formas = [f for p in lido.split() for f in _formas(p)]
            if self.achados(lido, True) or any(self.curinga(f) or self.achados(f, True) for f in formas):
                return True
        return False


def _original(palavra):
    """A palavra como o usuário a escreveu, e entre parênteses o que ela vale se a variável mudou o texto."""
    antes = getattr(palavra, "original", palavra)
    return antes if antes == palavra else "%s (= %s)" % (antes, palavra)


def _tipo(opcao):
    """A que a opção se aplica: ao arquivo (--exclude), à pasta (--exclude-dir) ou a ambos (o resto)."""
    if opcao == "--exclude":
        return ARQUIVO
    return PASTA if opcao == "--exclude-dir" else AMBOS


def _carregadas(uso, carrega):
    """Índice das palavras que só carregam, excluem ou incluem o arquivo sem mostrá-lo, com o (tipo, valor) de cada uma."""
    longas, curtas = tuple(carrega["longas"]), tuple(carrega["curtas"].get(uso.programa, ()))
    opcoes = [INCLUI] + ([GLOB_LONGO, GLOB_CURTO] if uso.programa == "rg" else [])
    ps, out = uso.palavras, {}
    for i, p in enumerate(ps):
        excluido = GLOB_EXCLUIDO.match(p)
        if excluido:
            out[i] = (AMBOS, excluido.group(1))
        for o in longas:
            if p.startswith(o + "="):
                out[i] = (_tipo(o), p[len(o) + 1:])
        if (p in longas or p in curtas) and i + 1 < len(ps):
            out[i + 1] = (_tipo(p), ps[i + 1])
        for o in curtas:
            if len(p) > len(o) and p.startswith(o):
                out[i] = (AMBOS, p[len(o):])
        for o in opcoes:                   # o que entra na busca: o que não casa com nenhum sai dela
            if p.startswith(o + "=") and not p[len(o) + 1:].startswith("!"):
                out[i] = (INCLUIDO, p[len(o) + 1:])
            elif p == o and i + 1 < len(ps) and not ps[i + 1].startswith("!"):
                out[i + 1] = (INCLUIDO, ps[i + 1])
            elif len(o) == 2 and len(p) > 2 and p.startswith(o) and p[2] not in "!=":
                out[i] = (INCLUIDO, p[2:])
    return out


def _so_olha(uso, so_olha):
    """O programa só olha: não lê o conteúdo nem muda o arquivo."""
    ps = uso.palavras[uso.inicio:]
    if uso.programa in so_olha["programas"]:
        return True
    if uso.programa == "find":
        return not set(so_olha["find"]).intersection(ps)
    if uso.programa == "git":
        sub = next((p for p in ps[1:] if not p.startswith("-")), "")
        return sub in so_olha["git"] or (sub == "rm" and "--cached" in ps) or (
            sub == "log" and not any(PATCH.fullmatch(p) for p in ps))
    return False


def _programa_abre(uso, regras, programas):
    """O programa de texto (awk, sed, yq...) abre o arquivo de segredo? O texto dele é só texto para o usos, mas ele pode
    ler e escrever arquivo por dentro. Barra quando o texto cita o segredo e o programa o chama ou o abre."""
    if uso.programa not in programas["padrao"]:
        return None
    for i in sorted(uso.so_texto):
        if i >= len(uso.palavras):
            continue
        texto = str(uso.palavras[i])
        achados = list(regras.cita.finditer(EXCLUI.sub("", texto)))
        if achados and (CHAMA.search(texto) or any(ANTES_DO_NOME.search(texto[:m.start()]) for m in achados)):
            return "%s abre o arquivo de segredo por dentro do programa de texto %s" % (uso.programa, _original(uso.palavras[i]))
    return None


def _argumentos(uso, programa):
    """(posição do valor, opção, valor) das opções até o `--`. O grupo curto dá uma opção por letra, e a letra que pede
    valor leva o resto do grupo ou a palavra seguinte, que é a única com posição."""
    com_valor = COM_VALOR_RG if programa == "rg" else COM_VALOR_AG if programa == "ag" else COM_VALOR
    ps = uso.palavras
    for i in range(uso.inicio + 1, len(ps)):
        p = ps[i]
        if p == "--":
            return
        if i in uso.so_texto or not p.startswith("-"):
            continue
        posicao, seguinte = (i + 1, str(ps[i + 1])) if i + 1 < len(ps) else (None, "")
        if p.startswith("--"):
            opcao, igual, valor = p.partition("=")
            yield (None, opcao, valor) if igual else (posicao, opcao, seguinte)
            continue
        grupo = CURTAS.match(p)
        for k, letra in enumerate(grupo.group(1) if grupo else ""):
            if letra not in com_valor:
                yield None, "-" + letra, ""
                continue
            colado = p[k + 2:]
            yield (None, "-" + letra, colado[1:] if colado.startswith("=") else colado) if colado else (
                posicao, "-" + letra, seguinte)
            break


def _dadas(argumentos):
    """As opções dadas, também na forma `opção=valor`, e a opção repetida, curta ou longa, como `opção opção`."""
    dadas = set()
    for _, opcao, valor in argumentos:
        if opcao in dadas:
            dadas.add(opcao + " " + opcao)
        dadas.add(opcao)
        if valor:
            dadas.add(opcao + "=" + valor)
    return dadas


def _caminhos(uso, carregadas, programas):
    """Os índices das palavras que são caminho dado ao grep: o que sobra depois do padrão, que é a primeira palavra solta
    (ou o valor de `-e`), dos valores de opção e dos números. Com `-f` (arquivo de padrões) não há padrão solto."""
    ps = uso.palavras
    com_f = {i + 1 for i, p in enumerate(ps) if p in programas["da_arquivo"] or re.fullmatch(r"-[A-Za-z]*f", p)}
    explicito = bool(com_f) or any(p in programas["da_o_padrao"] or re.fullmatch(r"-[A-Za-z]*e", p) for p in ps[uso.inicio + 1:])
    soltas = [i for i in range(uso.inicio + 1, len(ps)) if not ps[i].startswith("-") and i not in carregadas
              and i not in com_f and not SO_NUMERO.fullmatch(ps[i])]
    return [i for i in soltas if i not in uso.so_texto] if explicito else soltas[1:]


def _expandida(palavra):
    """A palavra com o `~` e as variáveis do ambiente trocados, como o shell a usa de caminho."""
    return os.path.expandvars(os.path.expanduser(str(palavra)))


def _pastas(uso, carregadas, pasta, so_neste_disco, programas, regras):
    """As pastas que a busca percorre: os argumentos que são pasta, ou a pasta onde ela roda se nenhum é. Num grep que roda
    direto neste disco, o caminho dado que não é pasta (não existe, ou é arquivo) não manda a busca para a pasta atual:
    ela lê só o que o caminho aponta. Fora disso (`docker exec`, `cd` antes) o caminho pode existir noutro lugar, e cai nela.
    Cai nela também quando o curinga, contando o oculto (dotglob, GLOBIGNORE), alcança um arquivo de segredo ou uma pasta
    oculta: a busca na pasta diz se ela o exclui. Limite: com nullglob e nada casado, o grep busca a pasta atual, e o
    curinga aqui segue firme."""
    alvos, entregue = [], False
    for i, p in enumerate(uso.palavras[uso.inicio + 1:], uso.inicio + 1):
        if p.startswith("-") or i in uso.so_texto or i in carregadas or SO_NUMERO.fullmatch(p):
            continue
        caminho = _expandida(p)
        for a, oculto in _expandidos(caminho, pasta, regras) if CURINGA.search(caminho) else [(os.path.join(pasta, caminho), False)]:
            if os.path.isdir(a):
                if oculto:
                    entregue = True
                else:
                    alvos.append(a)
            elif regras.achados(os.path.basename(a)) and os.path.isfile(a):
                entregue = True
    dadas = [uso.palavras[i] for i in _caminhos(uso, carregadas, programas)] if so_neste_disco else []
    firmes = bool(dadas) and not entregue and not any(NAO_FIRME.search(str(p)) for p in dadas)    # o glob resolvido é firme
    return alvos + [pasta] if entregue else (alvos or ([] if firmes else [pasta]))


def _excluido(nome, relativo, globs):
    for g in globs:
        g = re.sub(r"^(?:\*\*/)+|/+$", "", g)
        if g and (fnmatch.fnmatchcase(nome, g) or fnmatch.fnmatchcase(relativo, g)):
            return True
    return False


def _filtro(filtros):
    """`le(nome, relativo, eh_pasta)` dos globs do grep e do ag. O de arquivo só tira arquivo, o de pasta só poda pasta, e
    com `--include` só entra o que casa: a inclusão vence a exclusão do mesmo nome (o pior caso, que barra)."""
    tipos = {t: [v for k, v in filtros if k == t] for t in (ARQUIVO, PASTA, AMBOS, INCLUIDO)}
    arquivos, pastas = tipos[ARQUIVO] + tipos[AMBOS], tipos[PASTA] + tipos[AMBOS]
    incluidos = [f for g in tipos[INCLUIDO] for f in _formas(g)]      # sem aspas, o shell faz de cada forma um --include

    def le(nome, relativo, eh_pasta):
        if eh_pasta:
            return not _excluido(nome, relativo, pastas)
        return _excluido(nome, relativo, incluidos) if incluidos else not _excluido(nome, relativo, arquivos)
    return le


def _casa_caminho(relativo, pathspec, solto):
    """O pathspec do git casa o caminho desde a raiz, inteiro ou como a pasta que o abre, e o `*` vale também pela barra.
    Com `solto` (depois de um `cd`, atrás de um lançador) a pasta onde o git roda é desconhecida, e vale desde qualquer pasta:
    é o pior caso da inclusão com curinga, que então alcança mais. O `:!` não usa `solto`, porque nele o pior caso é o oposto."""
    pathspec = pathspec.rstrip("/")
    partes = relativo.split("/")
    desde = ["/".join(partes[i:]) for i in range(len(partes) if solto else 1)]
    return any(fnmatch.fnmatchcase(r, pathspec) or r.startswith(pathspec + "/") for r in desde)


def _pathspec(palavras, solto):
    """`le(nome, relativo, eh_pasta)` do git grep: o `:!` tira o que casa o caminho e, quando todo pathspec depois do `--` tem
    curinga, só entra o que casa algum deles. O pathspec sem curinga (pasta, arquivo ou `:/`) vale por tudo.
    Regra da pasta desconhecida (`solto`): o `:!` não tira nada (o pior caso da exclusão), e a inclusão com curinga segue
    casando desde qualquer pasta (o pior caso da inclusão)."""
    tira = [] if solto else [m.group(1) for m in map(PATHSPEC_EXCLUIDO.match, palavras) if m]
    dados = [p for p in palavras[palavras.index("--") + 1:] if not PATHSPEC_EXCLUIDO.match(p)] if "--" in palavras else []
    so = dados if dados and all(CURINGA.search(p) and not p.startswith(":") for p in dados) else []
    so = [f for p in so for f in _formas(p)]
    return lambda nome, relativo, eh_pasta: not any(_casa_caminho(relativo, g, solto) for g in tira) and (
        eh_pasta or not so or any(_casa_caminho(relativo, g, solto) for g in so))


def _sem_chaves(glob_rg, demais=None):
    """As formas do glob sem `{a,b}`, ou None quando a guarda não sabe abrir. A chave que não cabe no teto de alternativas
    vale `demais`; sem ele, o glob não se abre."""
    fila, formas = [glob_rg], []
    while fila:
        forma = fila.pop()
        chave = CHAVE.search(forma)
        if chave:
            itens = chave.group(1).split(",")
            if len(fila) + len(formas) + len(itens) > lei.ALTERNATIVAS:     # antes de montar: milhares de itens custam caro
                if demais is None:
                    return None
                if len(itens) <= lei.ALTERNATIVAS:          # são muitas chaves juntas: a palavra fica só com `demais`
                    while CHAVE.search(glob_rg):
                        glob_rg = CHAVE.sub(demais, glob_rg)
                    return [re.sub(r"\*+", "*", glob_rg)]     # um `*` só: muitos seguidos travam o fnmatch do Python 3.8
                itens = [demais]                            # esta sozinha passa do teto, e as outras ainda se abrem
            fila += [forma[:chave.start()] + a + forma[chave.end():] for a in itens]
        elif "{" in forma or "}" in forma:
            return None
        else:
            formas.append(forma)
        if len(fila) + len(formas) > lei.ALTERNATIVAS:
            return None
    return formas


def _formas(palavra):
    """A palavra como está e as formas que o shell abre das chaves de cada pedaço dela (`.e{n,}v` vale `.env` e `.ev`). O
    pedaço que a guarda não sabe abrir fica só como está, e a chave que não cabe no teto vale `*`."""
    return [palavra] + [f for p in palavra.split() if "{" in p and "," in p for f in _sem_chaves(p, "*") or ()]


class Glob:
    """Um glob do rg (`-g`, `--glob`, `--iglob` ou o de um tipo): sem as chaves, casa o nome ou o caminho desde a raiz da
    busca, com a caixa do `--iglob`. O `!` do começo exclui e a barra do fim o limita à pasta. A barra invertida e a chave
    sem par a guarda não sabe casar: a inclusão então lê tudo, e a exclusão não tira nada."""

    def __init__(self, texto, sem_caixa, rotulo=None):
        self.inclui, self.so_pasta, self.sem_caixa = not texto.startswith("!"), texto.endswith("/"), sem_caixa
        self.rotulo = rotulo or "-g %s" % texto
        corpo = re.sub(r"^(?:\*\*/)+|/+$", "", texto if self.inclui else texto[1:])
        formas = None if "\\" in corpo else _sem_chaves(corpo)
        self.formas = None if formas is None else [f.lower() if sem_caixa else f for f in formas]

    def casa(self, nome, relativo, eh_pasta):
        if self.formas is None:
            return self.inclui
        if self.so_pasta and not eh_pasta:
            return False
        if self.sem_caixa:
            nome, relativo = nome.lower(), relativo.lower()
        return any(fnmatch.fnmatchcase(c, f) for f in self.formas for c in (nome, relativo))

    def alcanca(self, nomes):
        """O último pedaço do glob casa algum dos nomes fixos de segredo?"""
        if self.formas is None:
            return True
        return not self.so_pasta and any(fnmatch.fnmatchcase(n, f.rsplit("/", 1)[-1]) for f in self.formas for n in nomes)


def _globs_do_tipo(argumentos, regra):
    """Os globs dos tipos pedidos (`-t`, `--type`). O tipo vale pelas definições `tipo:glob` (ou `tipo:include:a,b`): as dos
    dados, só dos tipos que leem o oculto, e as do `--type-add`. O tipo que não está aí não alcança nada."""
    tipos = {}
    for definicao in list(regra.get("tipos", ())) + [v for _, o, v in argumentos if o == "--type-add"]:
        nome, _, glob = definicao.partition(":")
        globs = [g for t in glob[len(INCLUI_TIPO):].split(",") for g in tipos.get(t, ())] if glob.startswith(INCLUI_TIPO) else [glob]
        tipos.setdefault(nome, []).extend(globs)
    return [Glob(g, False, "-t %s" % valor) for _, opcao, valor in argumentos if TIPO_RG.fullmatch(opcao)
            for g in tipos.get(valor, ())]


def _filtro_rg(argumentos, regra, oculto):
    """(`le(nome, relativo, eh_pasta)` do rg, as inclusões). Entra o arquivo que casa alguma inclusão (qualquer, se não há) e
    nenhuma exclusão, em qualquer ordem. Com a opção de oculto, o `-g` que casa o arquivo vence a exclusão do mesmo nome (o
    pior caso, como no grep). O glob dado vale sozinho, e sem ele valem os globs do tipo."""
    sem_caixa = any(o == "--glob-case-insensitive" for _, o, _ in argumentos)
    globs = [Glob(v, sem_caixa or o == "--iglob") for _, o, v in argumentos if GLOB_RG.fullmatch(o) and v]
    dadas = [g for g in globs if g.inclui]
    inclusoes = dadas or _globs_do_tipo(argumentos, regra)
    exclusoes = [g for g in globs if not g.inclui]

    def le(nome, relativo, eh_pasta):
        entra = eh_pasta or not inclusoes or any(g.casa(nome, relativo, False) for g in inclusoes)
        if oculto and dadas and not eh_pasta:
            return entra
        return entra and not any(g.casa(nome, relativo, eh_pasta) for g in exclusoes)
    return le, inclusoes


def _desde(raiz, base):
    """O caminho da raiz da busca desde `base`, vazio quando é a própria `base` ou quando não há `base`."""
    relativo = os.path.relpath(raiz, base) if base else "."
    return "" if relativo == "." else relativo


def _segredo_no_disco(raizes, regras, le, segue, so_link, desde=None):
    """O primeiro arquivo de segredo que a busca alcança, ou None. Levanta PastaGrande. Com `segue`, o link vale pelo alvo, e
    o laço para no alvo já visto. Com `so_link`, a busca só chega ao segredo por link: não entra no oculto e não conta o que
    se acha direto. O caminho que o filtro casa vale desde a raiz que a busca anda, ou desde `desde` (a pasta do git grep)."""
    fila = collections.deque((r, _desde(r, desde), False) for r in raizes)
    visitadas = {os.path.realpath(r) for r in raizes} if segue else set()
    while fila:
        pasta, relativo, por_link = fila.popleft()
        try:
            with os.scandir(pasta) as entradas:
                for e in entradas:
                    regras.vistas += 1
                    if regras.vistas > LIMITE:
                        raise PastaGrande()
                    if so_link and e.name.startswith("."):
                        continue
                    link = segue and e.is_symlink()
                    citado = regras.pode_citar(e.name) and regras.achados(e.name)
                    # o isdir do link em laço dá False; o is_dir do scandir levantaria e largaria o resto da pasta
                    eh_pasta = os.path.isdir(e.path) if link else e.is_dir(follow_symlinks=False)
                    if eh_pasta and not (link and citado):          # o link com nome de segredo é o segredo, antes de virar pasta
                        rel = os.path.join(relativo, e.name)
                        if citado or e.name == VCS or not le(e.name, rel, True):
                            continue
                        if link:
                            alvo = os.path.realpath(e.path)
                            if alvo in visitadas:
                                continue
                            visitadas.add(alvo)
                        fila.append((e.path, rel, por_link or link))
                    elif (citado or (link and regras.achados(os.path.basename(os.path.realpath(e.path))))) and (
                            link or por_link or not so_link) and le(e.name, os.path.join(relativo, e.name), False):
                        return e.path
        except OSError:
            continue
    return None


def _sem_pasta(programa):
    """A opção do programa que tira o node_modules da busca, na forma que a guarda honra sem andar a pasta."""
    if programa == "rg":
        return "-g '!node_modules'"
    if programa == "ag":
        return "--ignore node_modules"
    return "-- ':!node_modules'" if programa == "git grep" else "--exclude-dir=node_modules"


def _busca_chega(uso, regras, programas, pasta, mudou=False):
    """O motivo se a busca recursiva do uso chega a um segredo que ela não exclui, senão None."""
    programa = uso.programa
    if programa == "git" and "grep" in uso.palavras[uso.inicio + 1:]:
        programa = "git grep"
    regra = programas["busca"].get(programa)
    if regra is None:
        return None
    argumentos = list(_argumentos(uso, programa))
    dadas = _dadas(argumentos)
    abre = next((o for o in regra.get("abre", ()) if o in dadas), "")
    segue = next((o for o in regra.get("segue", ()) if o in dadas), "")
    carregadas = _carregadas(uso, programas["carrega"])
    nao_sao_caminho = set(carregadas) | {i for i, o, _ in argumentos if i is not None and VALOR_SEPARADO.fullmatch(o)}
    if programa == "rg":
        le, inclusoes = _filtro_rg(argumentos, regra, bool(abre))
        abre = abre or next((g.rotulo for g in inclusoes if g.alcanca(regras.sem_glob)), "")
    elif programa == "git grep":
        le = _pathspec(uso.palavras, bool(mudou or uso.inicio))
    else:
        le = _filtro(list(carregadas.values()))
    aberta = bool(abre) or regra.get("sempre", False)
    if not (aberta or segue):
        return None
    chamada = " ".join(x for x in (programa, abre or segue) if x)
    try:
        direto = uso.inicio == 0 and not mudou and uso.programa.endswith("grep")
        achou = _segredo_no_disco(_pastas(uso, nao_sao_caminho, pasta, direto, programas, regras), regras, le, bool(segue), not aberta,
                                  pasta if programa == "git grep" else None)
    except PastaGrande:
        return "%s percorre uma pasta grande demais para a guarda conferir se há arquivo de segredo: diga uma pasta menor " \
               "ou exclua a pasta pesada (%s)" % (chamada, _sem_pasta(programa))
    if achou:
        return "%s chega ao arquivo de segredo %s: exclua-o da busca (--exclude=.env*)" % (chamada, os.path.normpath(achou))
    return None


def _expandidos(caminho, pasta, regras):
    """(caminho, só no oculto) do que o curinga alcança, em qualquer nome. `só no oculto` é o que o shell só entrega com o
    dotglob: o nome com ponto que o curinga sem ponto casa. Cada curinga se expande uma vez no comando. Levanta PastaGrande."""
    chave = (caminho, pasta)
    if chave in regras.expansoes:
        return regras.expansoes[chave]
    alvos = [(os.sep if os.path.isabs(caminho) else pasta, False)]
    for parte in filter(None, caminho.split(os.sep)):
        if not CURINGA.search(parte):
            alvos = [(os.path.join(a, parte), oculto) for a, oculto in alvos]
            continue
        achados = []
        for a, oculto in alvos:
            try:
                with os.scandir(a) as entradas:
                    for e in entradas:
                        regras.vistas += 1
                        if regras.vistas > LIMITE:
                            raise PastaGrande()
                        if fnmatch.fnmatchcase(e.name, parte):
                            achados.append((e.path, oculto or (e.name.startswith(".") and not parte.startswith("."))))
            except (OSError, ValueError):
                continue
        alvos = achados
    regras.expansoes[chave] = alvos
    return alvos


def _leva_ao_segredo(palavra, pasta, regras):
    """A palavra aponta, por link, para um arquivo de segredo neste disco? Levanta PastaGrande."""
    caminho = _expandida(palavra)
    try:
        if CURINGA.search(caminho) and not re.search(r"\s", caminho):
            alvos = [a for a, oculto in _expandidos(caminho, pasta, regras) if not oculto]
        else:
            alvos = [os.path.join(pasta, caminho)]
        return any(os.path.islink(a) and regras.achados(os.path.basename(os.path.realpath(a))) for a in alvos)
    except ValueError:                  # o byte nulo de um $'\0' não é caminho
        return False


def _julga_uso(uso, regras, programas, pasta, mudou=False):
    def toca(palavra, abre_arquivo=True, onde=None):
        neste_disco = not (mudou or uso.inicio)
        return any(regras.cita_palavra(f, abre_arquivo, onde) or (neste_disco and _leva_ao_segredo(f, pasta, regras))
                   for f in _formas(palavra))

    for a in uso.escreve:
        if toca(a):
            return "escreve no arquivo de segredo %s" % _original(a)
    for a in uso.le:
        if toca(a):
            return "lê o arquivo de segredo %s" % _original(a)
    if any(regras.achados(t) for t in uso.recebe):
        return "entrega a %s um texto que abre o arquivo de segredo" % (uso.programa or "um programa")
    if not uso.palavras:
        return None                     # f=.env sozinho não abre nada: quem o usa depois já vem com o valor posto
    carregadas = {i: v for i, v in _carregadas(uso, programas["carrega"]).items() if v[0] != INCLUIDO}   # o --include se cita
    abre = mudou or uso.programa in programas["so_texto"]["entrada"]      # depois de um `cd`, o disco de `pasta` não responde
    conferidas = [] if _so_olha(uso, programas["so_olha"]) else uso.conferidas()      # quem só olha não expande curinga
    citada = next((p for i, p in conferidas if i not in carregadas and toca(p, abre, pasta)), None)
    if citada is not None:
        return "%s abre o arquivo de segredo %s" % (uso.programa or os.path.basename(uso.palavras[0]), _original(citada))
    return _programa_abre(uso, regras, programas) or _busca_chega(uso, regras, programas, pasta, mudou)


def julga(texto, pasta, programas=None, segredos=None):
    """O motivo, ou None. `pasta` é onde o comando roda. As tabelas vêm do dados.carregar(), salvo as que o chamador passar."""
    if programas is None or segredos is None:
        carregados = dados.carregar()
        programas = carregados[0] if programas is None else programas
        segredos = carregados[1] if segredos is None else segredos
    regras = Regras(segredos)
    try:
        lidos = lei.usos(texto, pasta, programas)
    except (NaoLi, RecursionError):
        return NAO_LI if regras.cita_texto(texto) else None
    mudou = False
    for uso in lidos:
        try:
            motivo = _julga_uso(uso, regras, programas, pasta or os.getcwd(), mudou)
        except PastaGrande:
            return "o curinga percorre uma pasta grande demais para a guarda conferir se chega a um segredo: escreva o caminho"
        if motivo:
            return motivo
        mudou = mudou or MUDA_PASTA.fullmatch(uso.programa)
    return None
