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
- A busca recursiva que lê arquivo oculto olha o disco: anda a pasta que ela percorre, em largura, até LIMITE entradas.
  Achou segredo que a busca não exclui, barra. Passou do limite sem achar, barra também, porque não deu para conferir.
- Programa de texto que abre arquivo (`getline`, `system`, `r`, `w`, `load`) é conferido pelo texto do programa.
"""
import collections
import fnmatch
import glob
import os
import re

import dados
import usos as lei
from leitor import NaoLi

LIMITE = 40000                  # entradas do disco que a busca recursiva pode ver, mais ou menos 12 ms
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
GREP_RECURSIVO = re.compile(r"-[rR]|--(?:dereference-)?recursive")   # a recursão que o grep pede: o rg e o ag já nascem recursivos
SO_NUMERO = re.compile(r"\d+")
PATCH = re.compile(r"-[pu]|--patch|-[SGL].*")                # git log que mostra o conteúdo: o diff e a busca nele
# O que abre arquivo no programa de texto: awk (`getline < "x"`, `"cmd" | getline`, `print > "x"`, `system("cmd")`), sed
# (`r x`, `1r x`, `w x`, `s/a/b/w x`, `e cmd`) e yq (`load("x")`).
CHAMA = re.compile(r"\b(?:getline|system)\b")
ANTES_DO_NOME = re.compile(r"(?:[<>|]|(?<![A-Za-z])[rRwW])\s*[\"']?$|(?<![A-Za-z])e\s+[^\"';\n]*$|\(\s*[\"'][^\"']*$")
MUDA_PASTA = re.compile(r"cd|pushd|popd")                       # builtins do shell que trocam a pasta: depois deles, `pasta` já não vale
NAO_LI = "não li o comando e ele cita um arquivo de segredo: escreva-o em partes mais simples"


class PastaGrande(Exception):
    """A busca percorre mais do que a guarda consegue olhar no tempo dela."""


class Regras:
    """As regex da citação, montadas dos nomes, dos modelos e dos objetos de código de `segredos`."""

    def __init__(self, segredos):
        modelos = "|".join(re.escape(m) for m in segredos["modelos"])
        corpos, prefixados, miolos = [], [], []
        for nome in segredos["nomes"]:
            prefixo, sufixo = nome.startswith("*"), nome.endswith(".*")
            miolo = nome.lstrip("*")[:-2] if sufixo else nome.lstrip("*")
            miolos.append(miolo)
            corpo = re.escape(miolo) + r"(?!\.(?:%s)\b)" % modelos
            if prefixo:
                prefixados.append(re.escape(miolo))
                corpo = r"(?!(?:%s)%s)[\w-]*" % (modelos, re.escape(miolo)) + corpo
            corpos.append(corpo + (r"(?:\.[\w-]+)*" if sufixo else ""))
        nomes = "|".join(corpos)
        # Depois de lido, a barra marca o regex (`\.env`) e não cita; antes de ler, `cat \.env` já é o arquivo.
        self.cita = re.compile(r"(?<![\w.\\!)\]^])(?:" + nomes + r")(?![\w-])")
        self.antes_de_ler = re.compile(r"(?<![\w.!)\]^])(?:" + nomes + r")(?![\w-])")
        objetos = "|".join(re.escape(o) for o in segredos["objetos_de_codigo"])
        pares = "|".join(prefixados)
        self.campo = re.compile(r"\b(?:%s)(?:%s)(?=[.\[])" % (objetos, pares))
        self.fraca = re.compile(r"(?:%s)(?:%s)" % (objetos, pares))
        self.sem_glob = [n for n in segredos["nomes"] if not any(c in n for c in "*?[")]
        self.miolos = tuple(set(miolos))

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
        """Para o que a guarda não leu: o texto inteiro, sem aspas, que tiraria a palavra do lugar."""
        sem_aspas = re.sub(r"[\"']", "", texto)
        return bool(self.achados(sem_aspas, True)) or any(self.curinga(p) for p in sem_aspas.split())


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


def _recursiva(uso, busca):
    """O programa é de busca e a opção que faz ele ler arquivo oculto está nos argumentos? Devolve a opção, ou None."""
    flags = busca.get(uso.programa, ())
    for i, p in enumerate(uso.palavras[uso.inicio + 1:], uso.inicio + 1):
        if p == "--":
            break
        if i in uso.so_texto or not p.startswith("-"):
            continue
        for f in flags:
            curta = re.fullmatch(r"-[A-Za-z]+", f)
            if p == f or (not curta and p.startswith(f + "=")) or (curta and re.fullmatch(r"-[A-Za-z]+", p) and f[1:] in p):
                return f
    return None


def _caminhos(uso, carregadas, programas):
    """Os índices das palavras que são caminho dado ao grep: o que sobra depois do padrão, que é a primeira palavra solta
    (ou o valor de `-e`), dos valores de opção e dos números. Com `-f` (arquivo de padrões) não há padrão solto."""
    ps = uso.palavras
    com_f = {i + 1 for i, p in enumerate(ps) if p in programas["da_arquivo"] or re.fullmatch(r"-[A-Za-z]*f", p)}
    explicito = bool(com_f) or any(p in programas["da_o_padrao"] or re.fullmatch(r"-[A-Za-z]*e", p) for p in ps[uso.inicio + 1:])
    soltas = [i for i in range(uso.inicio + 1, len(ps)) if not ps[i].startswith("-") and i not in carregadas
              and i not in com_f and not SO_NUMERO.fullmatch(ps[i])]
    return [i for i in soltas if i not in uso.so_texto] if explicito else soltas[1:]


def _pastas(uso, carregadas, pasta, so_neste_disco, programas):
    """As pastas que a busca percorre: os argumentos que são pasta, ou a pasta onde ela roda se nenhum é. Num grep que roda
    direto neste disco, o caminho dado que não é pasta (não existe, ou é arquivo) não manda a busca para a pasta atual:
    ela lê só o que o caminho aponta. Fora disso (`docker exec`, `cd` antes) o caminho pode existir noutro lugar, e cai nela."""
    alvos = []
    for i, p in enumerate(uso.palavras[uso.inicio + 1:], uso.inicio + 1):
        if p.startswith("-") or i in uso.so_texto or i in carregadas or SO_NUMERO.fullmatch(p):
            continue
        caminho = os.path.expandvars(os.path.expanduser(str(p)))
        achados = glob.glob(os.path.join(pasta, caminho)) if any(c in caminho for c in "*?[") else [os.path.join(pasta, caminho)]
        alvos += [a for a in achados if os.path.isdir(a)]
    dadas = [uso.palavras[i] for i in _caminhos(uso, carregadas, programas)] if so_neste_disco else []
    firmes = bool(dadas) and not any(re.search(r"[$`*?\\[{]", str(p)) for p in dadas)    # o que o shell expande não é firme
    return alvos or ([] if firmes else [pasta])


def _excluido(nome, relativo, globs):
    for g in globs:
        g = re.sub(r"^(?:\*\*/)+|/+$", "", g)
        if g and (fnmatch.fnmatchcase(nome, g) or fnmatch.fnmatchcase(relativo, g)):
            return True
    return False


def _alcanca(nome, relativo, arquivos, incluidos):
    """A busca lê o arquivo? Com inclusão, só o que casa com algum glob dela, e a inclusão vence a exclusão que casa o mesmo
    nome (o pior caso, que barra); sem ela, o que nenhum glob de arquivo exclui."""
    if incluidos:
        return _excluido(nome, relativo, incluidos)
    return not _excluido(nome, relativo, arquivos)


def _segredo_no_disco(raizes, regras, filtros):
    """O primeiro arquivo de segredo que a busca alcança e não exclui, ou None. Levanta PastaGrande. Os `filtros` são os
    globs de cada tipo: o de arquivo só tira arquivo, o de pasta só poda pasta, e o `--include` só deixa o que casa."""
    tipos = {t: [v for k, v in filtros if k == t] for t in (ARQUIVO, PASTA, AMBOS, INCLUIDO)}
    arquivos, pastas = tipos[ARQUIVO] + tipos[AMBOS], tipos[PASTA] + tipos[AMBOS]
    ativo = bool(filtros)
    fila, vistas = collections.deque((r, "") for r in raizes), 0
    while fila:
        pasta, relativo = fila.popleft()
        try:
            with os.scandir(pasta) as entradas:
                for e in entradas:
                    vistas += 1
                    if vistas > LIMITE:
                        raise PastaGrande()
                    rel = os.path.join(relativo, e.name) if ativo else ""
                    if regras.pode_citar(e.name) and regras.achados(e.name):
                        if not e.is_dir(follow_symlinks=False) and _alcanca(e.name, rel, arquivos, tipos[INCLUIDO]):
                            return e.path
                    elif e.is_dir(follow_symlinks=False) and e.name != VCS and not (pastas and _excluido(e.name, rel, pastas)):
                        fila.append((e.path, rel))
        except OSError:
            continue
    return None


def _busca_chega(uso, regras, programas, pasta, mudou=False):
    """O motivo se a busca recursiva do uso chega a um segredo que ela não exclui, senão None."""
    opcao = _recursiva(uso, programas["busca"])
    if not opcao:
        return None
    carregadas = _carregadas(uso, programas["carrega"])
    try:
        direto = uso.inicio == 0 and not mudou and bool(GREP_RECURSIVO.fullmatch(opcao))
        achou = _segredo_no_disco(_pastas(uso, carregadas, pasta, direto, programas), regras, list(carregadas.values()))
    except PastaGrande:
        return "%s %s percorre uma pasta grande demais para a guarda conferir se há arquivo de segredo: diga a pasta ou exclua " \
               "o segredo (--exclude=.env*)" % (uso.programa, opcao)
    if achou:
        return "%s %s chega ao arquivo de segredo %s: exclua-o da busca (--exclude=.env*)" % (
            uso.programa, opcao, os.path.normpath(achou))
    return None


def _julga_uso(uso, regras, programas, pasta, mudou=False):
    for a in uso.escreve:
        if regras.cita_palavra(a):
            return "escreve no arquivo de segredo %s" % _original(a)
    for a in uso.le:
        if regras.cita_palavra(a):
            return "lê o arquivo de segredo %s" % _original(a)
    if any(regras.achados(t) for t in uso.recebe):
        return "entrega a %s um texto que abre o arquivo de segredo" % (uso.programa or "um programa")
    if not uso.palavras:
        return None                     # f=.env sozinho não abre nada: quem o usa depois já vem com o valor posto
    carregadas = {i: v for i, v in _carregadas(uso, programas["carrega"]).items() if v[0] != INCLUIDO}   # o --include se cita
    abre = mudou or uso.programa in programas["so_texto"]["entrada"]      # depois de um `cd`, o disco de `pasta` não responde
    citada = next((p for i, p in uso.conferidas() if i not in carregadas and regras.cita_palavra(p, abre, pasta)), None)
    if citada is not None and not _so_olha(uso, programas["so_olha"]):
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
        motivo = _julga_uso(uso, regras, programas, pasta or os.getcwd(), mudou)
        if motivo:
            return motivo
        mudou = mudou or MUDA_PASTA.fullmatch(uso.programa)
    return None
