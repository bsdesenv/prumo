"""Apresentação do instalar, do atualizar e do remover: cor, símbolo, largura e spinner, sem dependência.

Tudo aqui é formatação: quem chama decide o que escreve e em qual stream. A cor só entra quando há
TTY (stdout ou stderr), sem NO_COLOR com valor e com TERM diferente de dumb; fora disso, o texto sai
puro e os greps dos harnesses continuam funcionando — a saída de máquina é a mesma árvore. Os
símbolos ✓ ! ✗ são glifos de texto, não emoji: marcam estado e saem igual com e sem TTY.

As funções de cor DEVOLVEM o texto; quem chama imprime. As streams entram por parâmetro (padrão
sys.stdout e sys.stderr) para o teste simular TTY com um objeto isatty, sem pty.

Funções:
- em_tty(saida, erro)                 há terminal para enfeitar?
- em_terminal(saida)                  a saída é um terminal, mesmo sem cor?
- ok/aviso/erro/destaque/acento/fraco/marca(txt)  o texto com a cor que cabe (ou puro, sem TTY)
- sem_ansi(txt)                       o texto sem as sequências de cor, para medir e comparar
- perfil(saida, erro)                 truecolor, 256, 16 ou None (sem cor)
- caixa(titulo, linhas)               caixa arredondada de borda fina (ASCII sem TTY), conteúdo envolto
- barra(atual, total, largura)        "████░░  14/17" (ASCII sem TTY)
- autor(kit)                          o titular do LICENSE, ou "prumo"
- linha_de_abertura(versao, operacao) o topo do fio, "  •  prumo X · operação" (sem TTY, o texto)
- trilho(texto)                       uma linha na corda, "  │  texto"
- passo_feito(rotulo, valor)          "  ◇  rótulo  valor": o passo que terminou
- passo_ativo(titulo)                 "  ◆  título": a pergunta ou a fase da vez
- peso(texto)                         " [o] texto": o fim do fio, o peso do prumo
- plural(n, singular, plural)         "1 arquivo", "2 arquivos"
- abreviar(caminho, maximo)           o caminho com ~ e, comprido demais, com "…" no meio
- bloco_erro(titulo, causa, resolver, mais)  o erro com o caso do catálogo, no fio
- LinhaViva(saida).mostrar/fim        uma linha reescrita no lugar; fora do terminal, só a final
- simbolo(tipo)                       "✓" (ok), "!" (aviso), "✗" (erro), "·" (ja), "○" (plano),
                                      "◇" (feito), "◆" (andamento): os do fio
- largura(saida)                      colunas para envolver: piso 60, teto 100; 80 sem TTY
- envolver(txt, recuo, largura)       linhas sem quebrar palavra, recuo nas continuações; o caminho
                                      que não cabe quebra depois de uma /, nunca no meio de um nome
- curto(caminho)                      o caminho com ~ no lugar da pasta pessoal
- passo(n, total)                     "(n/total) "
- etapas(itens, saida)                linhas "✓ rótulo   valor", valor alinhado e envolto
- pendencias(itens, largura)         linhas "1. categoria  <onde>: <texto>" numeradas e envoltas,
                                      com recuo fixo; o onde comprido vai sozinho na primeira linha
- Spinner(saida, erro).start/stop     anima uma linha em TTY; fora de TTY não escreve nada

etapas recebe itens {"tipo": "ok"|"aviso"|"erro"|"ja"|"plano", "rotulo": str, "valor": str}; sem
valor, só o rótulo. ok é o que foi escrito agora; ja, o que já estava no lugar (esmaecido); aviso, só
a pendência de verdade; plano, o que ainda vai ser feito. pendencias recebe itens na forma do kit: {"categoria", "onde", "texto"}.
"""
import os
import re
import shutil
import sys
import threading
import time
import textwrap

FRAMES = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
_ANSI = re.compile(r"\x1b\[[0-9;]*m")
_ZERA = "\x1b[0m"
# A paleta é a do site (docs/site): tinta e cinza quentes, e o amarelo de segurança #ffe600 como o
# único acento. A marca é o "o" pendurado no fio, tinta sobre a placa amarela, que se lê em fundo
# claro e escuro; o destaque é o negrito da própria tinta do terminal. Cada cor traz o código SGR de
# cada perfil; o perfil sem cor não pinta nada.
_CORES = {
    "marca": {"truecolor": "1;38;2;17;17;16;48;2;255;230;0", "256": "1;38;5;16;48;5;220", "16": "1;30;43"},
    "acento": {"truecolor": "38;2;255;230;0", "256": "38;5;220", "16": "33"},
    "destaque": {"truecolor": "1", "256": "1", "16": "1"},
    "ok": {"truecolor": "38;2;127;220;149", "256": "38;5;114", "16": "32"},
    "aviso": {"truecolor": "38;2;255;175;95", "256": "38;5;215", "16": "33"},
    "erro": {"truecolor": "38;2;255;138;122", "256": "38;5;210", "16": "31"},
    "fraco": {"truecolor": "38;2;138;138;133", "256": "38;5;245", "16": "2"},
}


def _isatty(stream):
    try:
        return bool(stream.isatty())
    except (AttributeError, ValueError):
        return False


def em_terminal(saida=None):
    """A saída é um terminal. Independente de NO_COLOR e TERM=dumb, úteis para layout ASCII."""
    saida = sys.stdout if saida is None else saida
    return _isatty(saida)


def em_tty(saida=None, erro=None):
    """A stream de destino aceita cor e layout. Só ela decide: stdout em pipe não recebe ANSI
    porque o stderr é TTY. O parâmetro erro fica por compatibilidade; quem escreve no erro passa
    o erro como saida (o Spinner faz isso)."""
    saida = sys.stdout if saida is None else saida
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("TERM") == "dumb":
        return False
    return _isatty(saida)


def perfil(saida=None, erro=None):
    """O melhor perfil de cor que a stream de saída aceita: truecolor, 256, 16 ou None."""
    if not em_tty(saida):
        return None
    if os.environ.get("COLORTERM", "").lower() in ("truecolor", "24bit"):
        return "truecolor"
    if "256color" in (os.environ.get("TERM") or ""):
        return "256"
    return "16"


def _cor(txt, nome, saida=None, erro=None):
    p = perfil(saida, erro)
    if p is None:
        return txt
    return "\x1b[" + _CORES[nome][p] + "m" + txt + _ZERA


def ok(txt, saida=None, erro=None):
    return _cor(txt, "ok", saida, erro)


def aviso(txt, saida=None, erro=None):
    return _cor(txt, "aviso", saida, erro)


def erro(txt, saida=None, erro=None):
    return _cor(txt, "erro", saida, erro)


_pinta_erro = erro  # etapas recebe um parâmetro erro (a stream) que esconde esta função


def destaque(txt, saida=None, erro=None):
    return _cor(txt, "destaque", saida, erro)


def acento(txt, saida=None, erro=None):
    return _cor(txt, "acento", saida, erro)


def fraco(txt, saida=None, erro=None):
    return _cor(txt, "fraco", saida, erro)


def marca(txt, saida=None, erro=None):
    """A placa do logo: tinta sobre o amarelo."""
    return _cor(txt, "marca", saida, erro)


def _sem_cor(txt, saida=None, erro=None):
    return txt


def simbolo(tipo):
    """O glifo de estado. Sai igual com e sem TTY: marca estado, não é enfeite."""
    if tipo == "ok":
        return "✓"
    if tipo == "aviso":
        return "!"
    if tipo == "ja":
        return "·"
    if tipo == "plano":
        return "○"
    if tipo == "feito":  # o passo feito do fio
        return "◇"
    if tipo == "andamento":  # a pergunta ou a fase da vez
        return "◆"
    return "✗"


def largura(saida=None):
    """Colunas para envolver. Sem terminal de saída, 80 fixo — log de máquina não depende dele."""
    if not em_terminal(saida):
        return 80
    try:
        # tty sem tamanho (0 colunas): o 3.8 devolve 0, e só do 3.11 em diante o shutil cai nas 80
        colunas = shutil.get_terminal_size().columns or 80
    except (ValueError, OSError):
        colunas = 80
    return max(60, min(100, colunas))


def sem_ansi(txt):
    """O texto sem os códigos de cor; é o que conta como largura visível."""
    return _ANSI.sub("", txt)


def envolver(txt, recuo=0, largura=None):
    """Linhas que não passam da largura visível, sem quebrar palavra.

    O código ANSI conta zero: quem chama pode colorir antes de envolver. O recuo entra nas
    continuações; quebra de linha no texto é quebra dura.
    """
    limite = 80 if largura is None else largura
    recuo = max(0, recuo)
    linhas, atual, visivel, pendente = [], "", 0, False
    for token in re.findall(r"\x1b\[[0-9;]*m|\S+|\s+", txt):
        if _ANSI.fullmatch(token):
            atual += token
            continue
        if token.isspace():
            if "\n" in token:
                linhas.append(atual)
                atual, visivel, pendente = " " * recuo, recuo, False
            else:
                pendente = True
            continue
        limite_conteudo = max(10, limite - recuo)
        # O caminho que não cabe quebra depois de cada /: nada se perde, e a caixa não cresce.
        pedacos = _pedacos_de_caminho(token) if "/" in token and len(token) > limite_conteudo else [token]
        for i, pedaco in enumerate(pedacos):
            usado = visivel - (recuo if linhas else 0)  # o recuo da continuação não come a largura do texto
            espaco = 1 if i == 0 and atual.strip() and pendente else 0
            if usado and usado + espaco + len(pedaco) > limite_conteudo:
                linhas.append(atual)
                atual, visivel, espaco = " " * recuo, recuo, 0
            if espaco:
                atual += " "
                visivel += 1
            atual += pedaco
            visivel += len(pedaco)
        pendente = False
    linhas.append(atual)
    return linhas


def frases_no_terminal(linhas):
    """No terminal, a frase quebra entre palavras na largura da tela; a linha com recuo (o comando) fica inteira.
    Em pipe, sai como está."""
    if not sys.stdout.isatty():
        return linhas
    saida = []
    for linha in linhas:
        saida.extend([linha] if linha.startswith(" ") else envolver(linha, largura=largura()))
    return saida


def envolver_na_cor(linha, largura):
    """A linha que cabe fica como está; a que não cabe quebra entre palavras, cada pedaço na cor dela."""
    puro = sem_ansi(linha)
    if len(puro) <= largura:
        return [linha]
    antes, meio, depois = linha.partition(puro)
    return [antes + p + depois if meio else p for p in envolver(puro, largura=largura)]


def dica_envolta(dica, coluna, recuo, util):
    """A dica de uma opção, quebrada entre palavras: (o pedaço ao lado do rótulo, as linhas de baixo,
    já com o recuo). coluna é onde o rótulo acaba. Se a maior palavra cabe ao lado, as linhas de baixo
    alinham ali; senão, a dica vai inteira para baixo, recuada em relação ao rótulo."""
    if not dica:
        return "", []
    onde = coluna + 2  # dois espaços antes da dica
    ao_lado = max(10, max(len(p) for p in dica.split())) <= util - onde
    if not ao_lado:
        onde = recuo + 2
    pedacos = envolver(dica, largura=util - onde)
    primeiro = pedacos.pop(0) if ao_lado else ""
    return primeiro, [" " * onde + p for p in pedacos]


def janela(opcoes, alturas, cursor, maximo):
    """O pedaço da lista em volta do cursor que cabe em maximo linhas, contando a altura de cada opção
    e o cabeçalho de cada grupo que aparece."""
    total = len(opcoes)
    inicio = 0 if total <= maximo else max(0, min(cursor - maximo + 1, total - maximo))
    fim = min(total, inicio + maximo)

    def altura(i, f):
        return sum(alturas[i:f]) + len({opcoes[k]["grupo"] for k in range(i, f) if opcoes[k].get("grupo")})

    while altura(inicio, fim) > maximo and fim - inicio > 1:
        if cursor - inicio > fim - 1 - cursor:
            inicio += 1
        else:
            fim -= 1
    return inicio, fim


def _pedacos_de_caminho(caminho):
    """O caminho em pedaços que terminam em /: os pontos onde ele pode quebrar sem perder nada."""
    return re.findall(r"[^/]*/|[^/]+", caminho) or [caminho]


def curto(caminho):
    """O caminho com ~ no lugar da pasta pessoal: mais curto, e o mesmo para quem lê."""
    casa = os.path.expanduser("~").rstrip(os.sep)
    if casa and (caminho == casa or caminho.startswith(casa + os.sep)):
        return "~" + caminho[len(casa):]
    return caminho


def passo(n, total):
    """"(2/8) "; sem total, "(1) ": a primeira pergunta não sabe quantas virão."""
    return "(%d/%d) " % (n, total) if total else "(%d) " % n


def caixa(titulo, linhas, largura_max=None, saida=None, erro=None, pintar_titulo=None):
    """Caixa arredondada com o título e o conteúdo envolto; sem TTY, bordas ASCII.

    Devolve a lista de linhas (quem chama imprime). O conteúdo é envolvido para caber na largura;
    None insere uma divisória entre seções. A caixa cresce só quando um caminho ou palavra não tem
    separador para quebrar: corte de caminho é perda de informação. A cor ANSI da linha é
    preservada e não conta na largura. Em TTY a borda sai fina (cinza), como os fios do site, e o
    título em negrito, ou como pintar_titulo(titulo) o devolver.
    """
    colunas = largura_max or largura(saida)
    interior = max(20, colunas - 4)
    pedacos = []
    for linha in (linhas or [""]):
        if linha is None:
            pedacos.append(None)
            continue
        if "\n" not in linha and len(sem_ansi(linha)) <= interior:
            pedacos.append(linha)  # já cabe: reenvolver tiraria o recuo de quem já envolveu
        else:
            pedacos.extend(envolver(linha, largura=interior))
    interior = max([interior] + [len(sem_ansi(p)) for p in pedacos if p is not None])
    tty = em_tty(saida, erro)
    canto, borda, lateral = ("╭", "─", "│") if tty else ("+", "-", "|")
    canto_fim = "╮" if tty else "+"
    canto_fundo = "╰" if tty else "+"

    def fio(txt):
        return fraco(txt, saida, erro) if tty else txt

    fundo = fio(canto_fundo + borda * (interior + 2) + ("╯" if tty else "+"))
    titulo = (titulo or "").strip()[:max(0, interior - 2)]
    if titulo:
        pintado = (pintar_titulo(titulo) if pintar_titulo else destaque(titulo, saida, erro)) if tty else titulo
        topo = fio(canto + borda + " ") + pintado + fio(" " + borda * (interior - len(titulo) - 1) + canto_fim)
    else:
        topo = fio(canto + borda * (interior + 2) + canto_fim)
    separador = fio(("├" + borda * (interior + 2) + "┤") if tty
                    else ("+" + borda * (interior + 2) + "+"))
    corpo = []
    for pedaco in pedacos:
        if pedaco is None:
            corpo.append(separador)
            continue
        visivel = len(sem_ansi(pedaco))
        corpo.append("%s %s %s" % (fio(lateral), pedaco + " " * (interior - visivel), fio(lateral)))
    return [topo] + corpo + [fundo]


def barra(atual, total, largura_barra=18, saida=None, erro=None):
    """A barra de progresso e a contagem, "████░░  14/17"; sem TTY, ASCII."""
    total = max(1, total)
    atual = max(0, min(atual, total))
    cheio = int(round(largura_barra * atual / total))
    tty = em_tty(saida, erro)
    dentro, fora = ("█", "░") if tty else ("#", "-")
    texto = dentro * cheio + fora * (largura_barra - cheio)
    if tty:
        texto = acento(texto, saida, erro)
    return "%s  %d/%d" % (texto, atual, total)


def etapas(itens, saida=None, erro=None):
    """Linhas "símbolo rótulo   valor": o valor começa na mesma coluna em todos os itens."""
    if not itens:
        return []
    col = largura(saida)
    pad = max(len(i.get("rotulo", "")) for i in itens)
    tintas = {"ok": ok, "aviso": aviso, "erro": _pinta_erro, "ja": fraco, "plano": _sem_cor}
    linhas = []
    for item in itens:
        tipo = item.get("tipo", "ok")
        rotulo = item.get("rotulo", "")
        base = "%s %s" % (tintas[tipo](simbolo(tipo), saida, erro), rotulo)
        valor = item.get("valor", "")
        if not valor:
            linhas.append(base)
            continue
        comeco = len(simbolo(tipo)) + 1 + pad + 2  # coluna onde o valor entra, em glifos
        quebras = envolver(valor, recuo=comeco, largura=col)
        linhas.append(base + " " * (pad - len(rotulo) + 2) + quebras[0].lstrip())
        linhas.extend(quebras[1:])
    return linhas


# A página do kit no npm: é a versão que se instala, e o painel e os resumos apontam para ela.
PAGINA = "npmjs.com/package/@bsdesenv/prumo"


def autor(kit):
    """O titular do copyright, lido do LICENSE; sem LICENSE, "prumo"."""
    try:
        with open(os.path.join(kit, "LICENSE"), encoding="utf-8") as f:
            for linha in f:
                achado = re.match(r"Copyright \(c\) \d{4} (.+)", linha.strip())
                if achado:
                    return achado.group(1).strip()
    except OSError:
        pass
    return "prumo"


# O logo do site: o "o" pendurado no fio, tinta sobre a placa amarela.
LOGO = "o"

# O trilho é o fio de prumo da marca, e liga a abertura, as perguntas, a instalação e o fim: o ponto
# no topo, a corda │ em cinza, ◆ na pergunta ou fase da vez (no amarelo), ◇ no passo feito e, no fim,
# o "o" amarelo, o peso. Tudo começa depois de uma margem de duas colunas, e o texto, na coluna RECUO.
MARGEM = "  "
RECUO = 5


def linha_de_abertura(versao, operacao, saida=None, erro=None):
    """A abertura de uma linha: no TTY, o topo do fio, "  •  prumo X · operação"; sem TTY, só o texto,
    "prumo X · operação". O fio que começa aqui desce por todo o comando."""
    texto = "prumo" + ((" " + versao) if versao else "") + " · " + operacao
    if not em_tty(saida, erro):
        return texto
    resto = texto[len("prumo"):]
    return MARGEM + destaque("•", saida, erro) + "  " + destaque("prumo", saida, erro) + fraco(resto, saida, erro)


def trilho(texto="", saida=None, erro=None):
    """Uma linha na corda, "  │  texto"; sem texto, só a corda. O texto já vem pintado por quem chama.
    Sem TTY, a corda sai igual: │ é glifo de texto."""
    return MARGEM + fraco("│", saida, erro) + (("  " + texto) if texto else "")


def passo_feito(rotulo, valor="", saida=None, erro=None):
    """O passo que terminou, "  ◇  rótulo  valor", com o valor em cinza."""
    return (MARGEM + fraco("◇", saida, erro) + "  " + rotulo
            + (("  " + fraco(valor, saida, erro)) if valor else ""))


def passo_ativo(titulo, saida=None, erro=None):
    """A pergunta ou a fase da vez, "  ◆  título", com o losango no amarelo e o título em negrito."""
    return MARGEM + acento("◆", saida, erro) + "  " + destaque(titulo, saida, erro)


def peso(texto, saida=None, erro=None):
    """O fim do fio: o "o" amarelo, o peso do prumo, com o o na coluna da corda. Sem TTY, "[o]", da
    mesma largura."""
    placa = marca(" " + LOGO + " ", saida, erro) if em_tty(saida, erro) else "[" + LOGO + "]"
    return " " + placa + " " + texto


def plural(n, singular, plural_=None):
    """"1 arquivo", "2 arquivos": o número com a palavra concordando, sem "arquivo(s)"."""
    return "%d %s" % (n, singular if n == 1 else (plural_ or singular + "s"))


def abreviar(caminho, maximo=48):
    """O caminho com ~ e, se ainda passa do máximo, com o meio trocado por "…": fica o começo e as
    últimas pastas, que é o que se reconhece."""
    c = curto(caminho)
    if len(c) <= maximo:
        return c
    partes = c.split(os.sep)
    cabeca, cauda = partes[0], []
    for parte in reversed(partes[1:]):
        candidata = os.sep.join([cabeca, "…"] + [parte] + cauda)
        if len(candidata) > maximo and cauda:
            break
        cauda.insert(0, parte)
    resultado = os.sep.join([cabeca, "…"] + cauda)
    return resultado if len(resultado) <= maximo else "…" + c[-(maximo - 1):]


def _comandos_em_destaque(texto, saida=None, erro=None):
    """O texto do catálogo com o que vem entre crases pintado no amarelo, sem as crases."""
    return re.sub(r"`([^`]+)`", lambda m: acento(m.group(1), saida, erro), texto)


def bloco_erro(titulo, causa=None, resolver=(), mais=None, saida=None, erro=None):
    """O erro que já diz o que fazer, no fio: "✗ título", a causa em cinza, os passos numerados com os
    comandos no amarelo e, por último, onde ver mais casos. É o caso do catálogo de problemas no
    próprio erro, em vez de um comando a mais para rodar. Devolve as linhas."""
    col = max(20, largura(saida) - RECUO)
    pedacos = envolver(titulo, largura=col)
    linhas = [MARGEM + _pinta_erro("✗", saida, erro) + "  " + destaque(pedacos[0], saida, erro)]
    linhas += [trilho(destaque(p, saida, erro), saida, erro) for p in pedacos[1:]]
    if causa:
        linhas += [trilho(fraco(p, saida, erro), saida, erro) for p in envolver(causa, largura=col)]
    if resolver:
        linhas += [trilho("", saida, erro), trilho("Para resolver", saida, erro)]
        for n, passo_txt in enumerate(resolver, 1):
            frente = "%d. " % n
            quebras = envolver(passo_txt, recuo=len(frente), largura=col)
            linhas.append(trilho(frente + _comandos_em_destaque(quebras[0], saida, erro), saida, erro))
            linhas += [trilho(_comandos_em_destaque(q, saida, erro), saida, erro) for q in quebras[1:]]
    if mais:
        linhas += [trilho("", saida, erro), trilho(fraco("mais casos: " + mais, saida, erro), saida, erro)]
    return linhas


class LinhaViva:
    """Uma linha que se reescreve no lugar, como a fase da vez com a contagem. Só o terminal vê as
    versões intermediárias; fora dele, sai só a linha final. fim() fecha com o texto e a quebra."""

    def __init__(self, saida=None):
        self.saida = sys.stdout if saida is None else saida
        self.ativa = em_terminal(self.saida)

    def mostrar(self, texto):
        if self.ativa:
            self.saida.write("\r" + texto + "\x1b[K")
            self.saida.flush()

    def fim(self, texto):
        self.saida.write(("\r" + texto + "\x1b[K\n") if self.ativa else (texto + "\n"))
        self.saida.flush()


def pendencias(itens, largura=None):
    """Linhas "N. categoria  onde: texto", numeradas e envoltas na largura, com recuo fixo ("N. ").

    A pendência que cabe sai numa linha. A que não cabe põe o onde sozinho na primeira linha (o
    caminho, com ~, quebra depois de uma /) e o texto embaixo: a continuação nunca vira uma coluna
    estreita atrás de um caminho comprido.
    """
    largura = largura or 80
    linhas = []
    for n, p in enumerate(itens, 1):
        numero = "%d. " % n
        frente = numero + ("%s  " % p["categoria"] if p.get("categoria") else "")
        onde = curto(p["onde"]) if p.get("onde") else ""
        texto = " ".join(str(p.get("texto", "")).split())
        recuo = len(numero)
        inteira = frente + (onde + ": " if onde else "") + texto
        if len(inteira) <= largura:
            linhas.append(inteira)
            continue
        if not onde:  # a primeira linha cabe depois da frente; o resto desce com o recuo fixo
            primeira = envolver(texto, largura=largura - len(frente))[0]
            linhas.append(frente + primeira)
            resto = texto[len(primeira):].strip()
            if resto:
                quebras = envolver(resto, recuo=recuo, largura=largura)
                linhas.append(" " * recuo + quebras[0])
                linhas.extend(quebras[1:])
            continue
        partes, atual = [], ""
        for pedaco in _pedacos_de_caminho(onde):
            limite = (largura - len(frente)) if not partes else (largura - recuo)
            if atual and len(atual) + len(pedaco) > limite:
                partes.append(atual)
                atual = ""
            atual += pedaco
        partes.append(atual)
        linhas.append(frente + partes[0])
        linhas.extend(" " * recuo + parte for parte in partes[1:])
        quebras = envolver(texto, recuo=recuo, largura=largura)
        linhas.append(" " * recuo + quebras[0])
        linhas.extend(quebras[1:])
    return linhas


class Spinner:
    """Uma linha animada enquanto algo demora. Só escreve em TTY; fora dele, start é silêncio.

    start(texto) liga a thread daemon; stop() para, limpa a linha e espera a thread. Se quem chamou
    for interrompido, stop no finally garante o join — a thread nunca fica solta.
    """

    def __init__(self, saida=None, erro=None):
        self._erro = sys.stderr if erro is None else erro
        self._ativo = em_tty(self._erro)
        self._thread = None
        self._parar = None

    def start(self, texto):
        if not self._ativo:
            return
        self._parar = threading.Event()
        quadros = list(FRAMES)

        def girar():
            n = 0
            while not self._parar.is_set():
                self._erro.write("\r%s %s " % (texto, acento(quadros[n % len(quadros)], self._erro, self._erro)))
                self._erro.flush()
                n += 1
                self._parar.wait(0.1)

        self._thread = threading.Thread(target=girar, daemon=True)
        self._thread.start()

    def stop(self):
        if not self._ativo:
            return
        if self._parar is not None:
            self._parar.set()
        if self._thread is not None:
            self._thread.join(timeout=5)
            self._thread = None
        self._erro.write("\r\033[K")  # limpa a linha do spinner
        self._erro.flush()
