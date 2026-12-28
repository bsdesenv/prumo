"""O que cada comando recebe, e o que disso é só texto.

A guarda não lista programa perigoso, container nem linguagem. Ela lista quem recebe texto sem executar nem abrir: o
echo, o padrão do grep, a mensagem do commit. O que não está na lista é conferido, então programa novo e ambiente novo
já nascem cobertos, e o erro que sobra é barrar a mais, nunca de menos.

- usos(texto, pasta): um `Uso` por comando que o shell rodaria, na ordem, com o `sh -c`, o `eval` e o heredoc já abertos.
  Levanta `NaoLi` quando o leitor não lê.
- visiveis(texto, pasta, programas): o mesmo, sem levantar `NaoLi`: o que o leitor não lê não some.
- As palavras chegam como o shell as vê: aspas juntadas, `$'..'` decodificado e a variável que o texto já atribuiu trocada
  pelo valor, até dentro da palavra (`${x}v`). Variável com mais de um valor (`for`, `if`/`else`) vale por ramo: a palavra
  leva uma forma por valor. O texto expandido nunca é relido como comando: o que se relê é o que o leitor entregou.

As listas de programa e de opção não moram aqui: vêm de `programas` (dados/programas.json, `dados.carregar()[0]`). O que fica
é a gramática: o `--` que fecha as opções, o `NOME=valor` do `env`, o `git grep`, o `xargs` e a forma das opções curtas.
"""
import os
import re

import dados
import disco
from disco import ALTERNATIVAS
from leitor import NaoLi, codigos, escrito_por, eventos

FUNDO = 4                       # quantas vezes o texto de uma palavra é relido como comando
ATRIBUICAO = re.compile(r"\w+=")
REFERENCIA = re.compile(r"\$(?:\{(\w+)(?:\[[^\]]*\])?\}|(\w+))")


class Palavra(str):
    """O texto de uma palavra como o shell a vê, e em `original` o que o leitor entregou antes de expandir a variável
    (`${x}v`), para a mensagem citar o que o usuário escreveu."""

    def __new__(cls, texto, original=None):
        palavra = super().__new__(cls, texto)
        palavra.original = texto if original is None else original
        return palavra


class Uso:
    """Classe simples: o import do dataclasses custa ~7 ms em toda chamada da guarda."""

    lido = True             # falso no texto que não se leu como comando: as palavras são só o que havia nele
    pasta = None            # onde ele roda, se cada `cd` de antes deu certo; None quando só o shell sabe
    atribuicoes = ()        # os NOME=valor postos na frente dele, os do `env` também
    escritos = ()           # o texto que o comando recebe já escrito na linha: heredoc, here-string, o echo do cano

    def __init__(self, palavras, inicio=0, so_texto=None, le=None, escreve=None, recebe=None):
        # o programa e os argumentos, com as aspas e as variáveis resolvidas; onde começa o comando de dentro
        self.palavras = palavras
        self.inicio = inicio
        # índices das palavras que o programa só mostra ou procura
        self.so_texto = set() if so_texto is None else so_texto
        # arquivos de <; arquivos de >, >> e afins; o que chega pela entrada (heredoc, cano)
        self.le = [] if le is None else le
        self.escreve = [] if escreve is None else escreve
        self.recebe = [] if recebe is None else recebe

    @property
    def programa(self):
        return os.path.basename(self.palavras[self.inicio]) if self.inicio < len(self.palavras) else ""

    def conferidas(self):
        """(índice, palavra) do que não é só texto."""
        return [(i, p) for i, p in enumerate(self.palavras) if i not in self.so_texto]


def expande(p, variaveis):
    """A palavra com as variáveis que o texto já atribuiu trocadas pelo valor. Variável de vários valores dá uma forma por
    valor (e por pedaço do valor, quando há texto colado), todas na mesma palavra, separadas por espaço."""
    achou, pos, formas = False, 0, [""]
    for m in REFERENCIA.finditer(p):
        valores = variaveis.get(m.group(1) or m.group(2))
        fixo, pos = p[pos:m.start()], m.end()
        if valores is None:
            alternativas = (m.group(0),)
        else:
            achou = True
            alternativas = valores
            if m.span() != (0, len(p)):
                alternativas += tuple(x for v in valores for x in v.split() if x != v)
        formas = [f + fixo + a for f in formas for a in alternativas]
        if len(formas) > ALTERNATIVAS:
            raise NaoLi("variável com valores demais numa palavra só")
    if not achou:
        return Palavra(p)
    return Palavra(" ".join(dict.fromkeys(f + p[pos:] for f in formas)), p)


def atribui(variaveis, a):
    """VAR=valor, VAR+=valor e VAR=(a b): o valor entra junto dos que a variável já tinha, porque if/else e for valem por ramo."""
    nome = re.match(r"\w+", a).group()
    valor = a.partition("=")[2]
    if valor.startswith("(") and valor.endswith(")"):
        valor = valor[1:-1]
    antes = variaveis.get(nome, ())
    novo = str(expande(valor, variaveis))
    variaveis[nome] = antes if novo in antes else antes + (novo,)


def inicio_de_dentro(ps, lancadores):
    """O índice do programa que roda de verdade, depois de sudo, env, docker exec, npx..."""
    i = 0
    while i < len(ps):
        nome = os.path.basename(ps[i])
        achou = None
        for tamanho in (3, 2, 1):
            chave = " ".join([nome] + ps[i + 1:i + tamanho])
            if len(ps) > i + tamanho - 1 and chave in lancadores:
                achou = (tamanho, lancadores[chave])
                break
        if not achou:
            return i
        tamanho, regra = achou
        soltos, com_valor, j = regra["soltos"], set(regra["com_valor"]), i + tamanho
        while j < len(ps):
            if ps[j] == "--":
                j += 1
                break
            if ps[j].startswith("-") and len(ps[j]) > 1:
                j += 2 if ps[j] in com_valor else 1
            elif re.match(r"\w+=", ps[j]) and nome == "env":
                j += 1
            elif soltos:
                soltos, j = soltos - 1, j + 1
            else:
                break
        if j >= len(ps):
            return i
        i = j
    return i


def _letras(opcoes):
    return "".join(sorted(o[1] for o in opcoes if re.fullmatch(r"-[A-Za-z]", o)))


def indices_de_texto(ps, inicio, programas):
    """Os índices das palavras que o programa de dentro só mostra ou procura."""
    if inicio >= len(ps):
        return set()
    nome = os.path.basename(ps[inicio])
    texto, padrao = programas["so_texto"], programas["padrao"]
    if nome in texto["tudo"]:
        return set(range(inicio + 1, len(ps)))
    out = set()
    busca = nome in padrao or (nome == "git" and "grep" in ps[inicio + 1:inicio + 4])   # git grep PADRAO
    opcoes = set(texto["opcoes"].get(nome, ()))
    if busca:
        opcoes |= set(programas["da_o_padrao"])
    # -m e -am do git, -e e -ie do grep: a letra vem das opções, e o valor pode vir colado (-mTEXTO, -ePADRAO)
    curtas = _letras(opcoes) if busca or nome == "git" else ""
    tem_padrao, i = False, inicio + 1 + (ps[inicio + 1:].index("grep") + 1 if nome == "git" and busca else 0)
    while i < len(ps):
        p = ps[i]
        if busca and (p in programas["da_arquivo"] or re.fullmatch(r"-[A-Za-z]*f", p)) and i + 1 < len(ps):
            tem_padrao, i = tem_padrao or not p.endswith("-from"), i + 2     # -f ARQ traz os padrões; o valor é arquivo
            continue
        # o -S do git commit assina e não leva valor: a opção que vem depois dele não é o texto
        sem_valor = nome == "git" and not busca and i + 1 < len(ps) and re.fullmatch(r"--?[A-Za-z][A-Za-z-]*", ps[i + 1])
        if i + 1 < len(ps) and not sem_valor and (p in opcoes or (curtas and re.fullmatch(r"-[A-Za-z]*[%s]" % curtas, p))):
            out.add(i + 1)
            tem_padrao, i = True, i + 2
            continue
        colada = len(p) > 2 and p[:2] in tuple("-" + c for c in curtas)
        if any(p.startswith(o + "=") for o in opcoes if o.startswith("--")) or colada:
            out.add(i)
            tem_padrao = True
        elif busca and not p.startswith("-") and not tem_padrao:
            out.add(i)
            tem_padrao = True
        i += 1
    return out


def entrada_e_texto(uso, programas):
    """O programa só mostra, conta ou guarda o que chega pela entrada?"""
    if any(a.startswith(">(") for a in uso.escreve + uso.palavras):
        return False                    # o texto vai para outro programa: tee >(bash)
    if any(os.path.basename(p) == "xargs" for p in uso.palavras[:uso.inicio]):
        return False                    # a entrada do xargs vira argumento do comando que ele roda
    if uso.programa == "git":
        return any(p in programas["git_le_mensagem"] for p in uso.palavras[uso.inicio + 1:uso.inicio + 4])
    return uso.programa in programas["so_texto"]["entrada"]


def produtores(cmd):
    """As palavras de cada comando que escreve na entrada do próximo, até o começo do cano."""
    out = []
    while cmd:
        out.append(" ".join(cmd.palavras))
        cmd = cmd.cano
    return out


def _uso_de(cmd, variaveis, programas):
    ps = [expande(p, variaveis) for p in cmd.palavras]
    inicio = inicio_de_dentro(ps, programas["lancadores"])
    uso = Uso(ps, inicio, indices_de_texto(ps, inicio, programas), [expande(a, variaveis) for a in cmd.entradas],
              [expande(a, variaveis) for _, a in cmd.saidas])
    if ps:
        # O texto que o leitor já abriu (sh -c, eval) é conferido comando a comando, e não como palavra.
        abertos = codigos(cmd, programas)
        uso.so_texto |= {i for i, p in enumerate(cmd.palavras) if p in abertos}
    uso.atribuicoes = cmd.atribuicoes + [p for p in ps[:inicio] if ATRIBUICAO.match(p)]
    uso.escritos = cmd.textos + (escrito_por(cmd.cano) or [])
    if not entrada_e_texto(uso, programas):
        uso.recebe = [expande(t, variaveis) for t in uso.escritos + produtores(cmd.cano)]
    return uso


def _abre_shell(uso, programas):
    """O que chega pela entrada deste uso roda como comando? No shell sem `-c`, e em quem fica como o programa por não ter
    comando depois dele (`ssh host`, `su - deploy`, `sudo -i`)."""
    nome = uso.programa
    leva = nome in programas["shells"] or nome in programas["roda_texto"] or nome in programas["lancadores"]
    return leva and not any(re.fullmatch(r"-[A-Za-z]*c", p) for p in uso.palavras[uso.inicio + 1:])


def _de_dentro(texto, programas, variaveis, fundo, nao_lidos):
    """Os Uso do texto entregue. O que não se lê vai para `nao_lidos`, e dá None."""
    try:
        return _ler(texto, programas, dict(variaveis), fundo + 1, nao_lidos)
    except NaoLi:
        nao_lidos.append(texto)
        return None


def _ler(texto, programas, variaveis, fundo, nao_lidos):
    """Os Uso do texto e, por dentro, dos textos que ele entrega. O de dentro que não se lê vai para `nao_lidos`."""
    out, fora = [], []
    onde = antes = variaveis["PWD"][0] if "PWD" in variaveis else None
    for tipo, cmd in eventos(texto, programas):
        if tipo == "(":
            fora.append((onde, antes))
            continue
        if tipo == ")":
            onde, antes = fora.pop()             # o `cd` de dentro do parêntese não muda a pasta de fora
            continue
        if onde:
            variaveis["PWD"] = (onde,)
        else:
            variaveis.pop("PWD", None)
        uso = _uso_de(cmd, variaveis, programas)
        uso.pasta = onde
        onde, antes = disco.provavel(uso, onde, antes)
        for a in cmd.atribuicoes:
            atribui(variaveis, a)
        out.append(uso)
        # Texto com espaço entregue a quem não é de texto pode ser comando (ssh host "...", find -exec sh -c '...'): confere-se
        # também por dentro, sobre a palavra que o leitor entregou: o valor de uma variável não é lido como comando.
        # A entrada de quem a leva a um shell também é comando (ssh host <<EOF, ssh host 'bash -s' <<EOF). O `bash <<EOF`
        # escrito sem aspas o leitor já abriu.
        abre = uso.programa not in programas["shells"] and _abre_shell(uso, programas)
        for i, p in enumerate(cmd.palavras):
            if fundo < FUNDO and i and i not in uso.so_texto and re.search(r"\s", p):
                valor = re.sub(r"^--[\w-]+=", "", p)        # --command='...': o comando é o valor
                dentro = _de_dentro(valor, programas, variaveis, fundo, nao_lidos)
                if dentro is None:
                    continue
                out += dentro
                abre = abre or any(_abre_shell(u, programas) for u in dentro)
                if any(os.path.basename(q) in programas["roda_texto"] for q in uso.palavras[:uso.inicio + 1]):
                    uso.so_texto.add(i)
        if fundo < FUNDO and abre:
            for entrada in cmd.textos + (escrito_por(cmd.cano) or []):
                out += _de_dentro(entrada, programas, variaveis, fundo, nao_lidos) or []
    return out


def usos(texto, pasta, programas=None):
    """Os comandos que o shell rodaria, na ordem. `pasta` é onde ele roda: vale como o $PWD. Levanta NaoLi."""
    programas = dados.carregar()[0] if programas is None else programas
    return _ler(texto, programas, {"PWD": (pasta,)} if pasta else {}, 0, [])


def _so_palavras(texto, pasta):
    uso = Uso(re.findall(r"[^\s;|&()'\"`]+", texto), recebe=[texto])
    uso.lido, uso.pasta = False, pasta
    return uso


def visiveis(texto, pasta, programas, fundo=0):
    """Os Uso, sem levantar NaoLi. O shell que roda o que outro imprime (`x | sh`) não se lê: relê sem os shells, para mostrar
    os comandos visíveis, e abre à parte o que se entrega a eles. Só o pedaço que nem assim se lê vale palavra por palavra."""
    nao_lidos, variaveis = [], {"PWD": (pasta,)} if pasta else {}
    try:
        lidos = _ler(texto, programas, dict(variaveis), fundo, nao_lidos)
    except (NaoLi, RecursionError):
        nao_lidos = []
        try:
            lidos = _ler(texto, dict(programas, shells=[]), dict(variaveis), fundo, nao_lidos)
        except (NaoLi, RecursionError):
            return [_so_palavras(texto, pasta)]
        nao_lidos += [t for u in lidos if u.programa in programas["shells"] for t in u.recebe]
    for t in nao_lidos:
        lidos += visiveis(t, pasta, programas, fundo + 1) if fundo < FUNDO else [_so_palavras(t, pasta)]
    return lidos
