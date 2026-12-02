"""Seletores de terminal: seta move, espaço marca, Enter confirma, Esc/Ctrl-C cancela.

Existe porque instalador de produto não pede para digitar `claude,opencode`; ele mostra a lista e
deixa escolher. O desenho é o do clack: título com `◇`, trilho `│` e ponteiro `❯`, nas cores do site: o
trilho cinza e o ponteiro no amarelo do kit. A escolha
múltipla tem a caixa `[✓]`/`[ ]` (o marcado em verde, o desmarcado esmaecido); a única, só o `❯` e
a opção em destaque. Cada opção traz a sua dica, e um rodapé conta os marcados e mostra as teclas. No fim a pergunta vira `◆ Título  resposta`, que fica no
histórico do terminal.

- disponivel(entrada, saida): há termios e as duas streams são TTY (e TERM não é dumb)?
- selecionar(titulo, opcoes, indice, ajuda): uma escolha; devolve o valor.
- multiselecionar(titulo, opcoes, marcados, minimo, ajuda): várias; devolve a lista de valores.
- confirmar(titulo, padrao): sim/não; devolve bool.

opcoes é uma lista de {"valor", "rotulo", "dica"}; "dica" pode faltar. ajuda é uma lista de
linhas sob o título, na mesma cor fraca do trilho: a pergunta curta não esconde a explicação.
Na escolha única, a opção pode trazer "grupo" (vira um cabeçalho quando muda, como o provedor do
modelo), "resposta" (o texto da linha de histórico, quando o rótulo é curto) e "fixa" (aparece com
qualquer filtro). Com filtro, o que se digita filtra a lista pelo rótulo, pela dica e pelo valor, e
Backspace apaga o filtro antes de voltar: lista longa, como os modelos do OpenCode, sem rolar.
Teclas: ↑/↓ e k/j movem, espaço alterna no múltiplo, `a` alterna todos, 1..9 pulam para a opção,
Enter confirma, Esc e Ctrl-C cancelam com KeyboardInterrupt (o chamador decide a saída 130). Com
pode_voltar, ← e Backspace levantam Voltar: quem pergunta volta à pergunta anterior. Fora
de TTY, disponivel() é falso e nada é escrito — o chamador cai no modo linha.
"""
import os
import shutil
import sys

from instalador import ui

try:
    import select
    import termios
    import tty
    _TEM_TERMIOS = True
except ImportError:  # Windows fora do WSL: o modo linha assume
    _TEM_TERMIOS = False

_CIMA, _BAIXO = "cima", "baixo"
_DICA = "↑/↓ mover · espaço marcar · a todos · enter confirmar · esc cancelar"
_DICA_SIMPLES = "↑/↓ mover · enter confirmar · esc cancelar"
_DICA_FILTRO = "digite para filtrar · ↑/↓ mover · enter confirmar · esc cancelar"
_DICA_VOLTAR = " · ← voltar"


class Voltar(Exception):
    """A pessoa pediu a pergunta anterior (← ou Backspace): quem pergunta decide para onde voltar."""


def disponivel(entrada=None, saida=None):
    """Há terminal de verdade para os seletores? Sem termios ou sem TTY, o chamador usa linha."""
    if not _TEM_TERMIOS:
        return False
    if os.environ.get("TERM") == "dumb":
        return False
    entrada = sys.stdin if entrada is None else entrada
    saida = sys.stderr if saida is None else saida
    try:
        return bool(entrada.isatty()) and bool(saida.isatty())
    except (AttributeError, ValueError):
        return False


def _escrever(saida, texto):
    saida.write(texto)
    saida.flush()


def _proximo(fd):
    """O próximo byte de uma sequência, ou b"" se ele não chega logo: sequência cortada não trava."""
    prontos, _, _ = select.select([fd], [], [], 0.05)
    return os.read(fd, 1) if prontos else b""


def _ler_tecla(fd, texto=False):
    """Uma tecla lógica. A seta chega como CSI (ESC [ … A) ou SS3 (ESC O A, o modo de aplicação, que
    também traz F1 e Home), e a sequência é lida até o byte final, de 0x40 a 0x7E: Shift+↑ (ESC [ 1 ;
    2 A) é uma tecla só, não quatro. A e B movem; o resto é ignorado. Esc só cancela sozinho. Com
    texto (o filtro), letra, número e espaço são "texto:c", e Backspace é "apagar"."""
    b = os.read(fd, 1)
    if texto and 0x20 <= b[0] <= 0x7E:
        return "texto:" + b.decode()
    if texto and b in (b"\x7f", b"\x08"):
        return "apagar"
    if b == b"\x1b":
        b2 = _proximo(fd)
        if b2 in (b"", b"\x1b"):
            return "cancela"
        if b2 not in (b"[", b"O"):
            return "outra"  # Alt+tecla: ESC e um caractere, que não é cancelar
        while True:
            c = _proximo(fd)
            if not c:
                return "outra"
            if 0x40 <= c[0] <= 0x7E:  # o byte final
                return {b"A": _CIMA, b"B": _BAIXO, b"C": "direita", b"D": "esquerda"}.get(c, "outra")
            if not 0x20 <= c[0] <= 0x3F:  # nem parâmetro nem intermediário: sequência malformada
                return "outra"
    if b in (b"\x7f", b"\x08"):  # Backspace: DEL na maioria dos terminais, ^H em alguns
        return "voltar"
    if b in (b"\r", b"\n"):
        return "enter"
    if b == b" ":
        return "espaco"
    if b in (b"a", b"A"):
        return "todos"
    if b == b"j":
        return _BAIXO
    if b == b"k":
        return _CIMA
    if b in b"123456789":
        return "numero:" + b.decode()
    if b == b"\x03":
        return "cancela"
    return "outra"


def _cortar(texto, largura):
    """Texto puro que não passa da largura: o que sobra vira "…"."""
    return texto if len(texto) <= largura else texto[:max(0, largura - 1)] + "…"


def _prosa(texto, largura, pintar, saida):
    """Texto de apoio sob o trilho: envolto na largura, cada pedaço com o "│  " na frente."""
    return [pintar("│  " + pedaco, saida, saida) for pedaco in ui.envolver(texto, largura=max(10, largura - 3))]


def _janela(opcoes, cursor, maximo):
    """O pedaço da lista em volta do cursor que cabe em maximo linhas, contando o cabeçalho de cada
    grupo que aparece."""
    total = len(opcoes)
    inicio = 0 if total <= maximo else max(0, min(cursor - maximo + 1, total - maximo))
    fim = min(total, inicio + maximo)

    def altura(i, f):
        return (f - i) + len({opcoes[k]["grupo"] for k in range(i, f) if opcoes[k].get("grupo")})

    while altura(inicio, fim) > maximo and fim - inicio > 1:
        if cursor - inicio > fim - 1 - cursor:
            inicio += 1
        else:
            fim -= 1
    return inicio, fim


def _linhas(titulo, opcoes, cursor, marcados, multipla, aviso, largura, saida, ajuda=(), pode_voltar=False,
            busca=None):
    """As linhas do bloco na largura do terminal. A linha de opção nunca é envolvida: o envolver
    juntaria os espaços e tiraria o rótulo da coluna, e a lista pularia ao mover. O que não cabe é
    cortado com "…". Lista maior que a tela mostra uma janela em volta do cursor, com quantas
    opções ficaram acima e abaixo. opcoes é a lista visível; busca, quando não é None, é o filtro
    digitado, que aparece sob o título."""
    total = len(opcoes)
    altura = shutil.get_terminal_size((80, 24)).lines
    bloco_ajuda = []
    for linha in ajuda or ():
        bloco_ajuda.extend(_prosa(linha, largura, ui.fraco, saida))
    if busca is not None:
        bloco_ajuda.append(ui.fraco("│  filtro: ", saida, saida) + busca + "▏" if busca
                           else ui.fraco("│  filtro: digite parte do nome", saida, saida))
    maximo = max(5, altura - 6 - len(bloco_ajuda))
    inicio, fim = _janela(opcoes, cursor, maximo)
    linhas = [ui.destaque(l, saida, saida) for l in ui.envolver("◇ " + titulo, largura=largura)] + bloco_ajuda
    if inicio:
        linhas.append(ui.fraco("│  ↑ %d acima" % inicio, saida, saida))
    # A dica começa na mesma coluna em todas as opções, pela lista inteira (a coluna não pula ao
    # rolar); o rótulo maior que um terço da largura não empurra a coluna, só leva os dois espaços.
    coluna = max([len(op["rotulo"]) for op in opcoes if len(op["rotulo"]) <= largura // 3] or [0])
    grupo = None
    for i in range(inicio, fim):
        op = opcoes[i]
        if op.get("grupo") and op["grupo"] != grupo:  # o cabeçalho do grupo, quando ele muda
            linhas.append(ui.fraco("│  " + _cortar(op["grupo"], largura - 3), saida, saida))
        grupo = op.get("grupo") or grupo
        ponteiro = "❯" if i == cursor else " "
        marcado = multipla and op["valor"] in marcados
        # Na múltipla, caixa com o check: o vazio [ ] mostra o desmarcado de relance, mesmo sem cor.
        # Na única não há marca: bolinha parece caixa de marcar; o ❯ e o destaque bastam.
        marca = ("[✓] " if marcado else "[ ] ") if multipla else ""
        prefixo = "│  %s %s" % (ponteiro, marca)
        rotulo = _cortar(op["rotulo"], max(1, largura - len(prefixo)))
        recheio = " " * max(0, coluna - len(rotulo))
        sobra = largura - len(prefixo) - len(rotulo) - len(recheio) - 2  # dois espaços antes da dica
        if marcado:  # o marcado em verde; o desmarcado esmaecido, menos o que está sob o cursor
            marca = ui.ok(marca[:-1], saida, saida) + " "
        elif multipla and i != cursor:
            rotulo = ui.fraco(rotulo, saida, saida)
        elif not multipla and i == cursor:  # na única, a opção sob o cursor em destaque
            rotulo = ui.destaque(rotulo, saida, saida)
        dica = ""
        if op.get("dica") and sobra >= 2:
            dica = recheio + "  " + ui.fraco(_cortar(op["dica"], sobra), saida, saida)
        if i == cursor:  # o ponteiro no amarelo do kit, o único acento da paleta
            ponteiro = ui.acento(ponteiro, saida, saida)
        linhas.append(ui.fraco("│", saida, saida) + "  %s %s%s%s" % (ponteiro, marca, rotulo, dica))
    if fim < total:
        linhas.append(ui.fraco("│  ↓ %d abaixo" % (total - fim), saida, saida))
    if aviso:
        linhas.extend(_prosa(aviso, largura, ui.aviso, saida))
    elif multipla:  # quantos estão marcados, sem precisar percorrer a lista
        n = sum(1 for op in opcoes if op["valor"] in marcados)
        linhas.extend(_prosa("%d de %d marcado(s) · %s" % (n, total, _DICA + (_DICA_VOLTAR if pode_voltar else "")),
                             largura, ui.fraco, saida))
    elif busca is not None:
        linhas.extend(_prosa(_DICA_FILTRO + (_DICA_VOLTAR if pode_voltar else ""), largura, ui.fraco, saida))
    else:
        linhas.extend(_prosa(_DICA_SIMPLES + (_DICA_VOLTAR if pode_voltar else ""), largura, ui.fraco, saida))
    return linhas


class _Tela:
    """O bloco desenhado no lugar: esconde o cursor, redesenha e restaura no fim."""

    def __init__(self, entrada, saida):
        self.entrada, self.saida = entrada, saida
        self.linhas = 0
        self.fd = entrada.fileno()
        self.antigo = termios.tcgetattr(self.fd)

    def __enter__(self):
        tty.setraw(self.fd)
        _escrever(self.saida, "\x1b[?25l")  # esconde o cursor
        return self

    def desenhar(self, linhas):
        if self.linhas:
            _escrever(self.saida, "\x1b[%dA\x1b[J" % self.linhas)
        self.linhas = len(linhas)
        # tty.setraw desliga OPOST/ONLCR: LF sozinho não volta à coluna zero.
        # Escrever CRLF explicitamente evita que cada linha avance para a direita.
        _escrever(self.saida, "\r\n".join(linhas) + "\r\n")

    def limpar(self):
        if self.linhas:
            _escrever(self.saida, "\x1b[%dA\x1b[J" % self.linhas)
            self.linhas = 0

    def fim(self, linha):
        if self.linhas:
            _escrever(self.saida, "\x1b[%dA\x1b[J" % self.linhas)
        _escrever(self.saida, linha + "\r\n")

    def __exit__(self, *exc):
        termios.tcsetattr(self.fd, termios.TCSADRAIN, self.antigo)
        _escrever(self.saida, "\x1b[?25h")  # mostra o cursor de volta
        return False


def _visiveis(opcoes, busca):
    """Os índices das opções que o filtro deixa ver: a fixa sempre; as outras, quando o texto digitado
    está no rótulo, na dica ou no valor, sem diferença de maiúscula."""
    alvo = (busca or "").lower()
    return [i for i, o in enumerate(opcoes)
            if o.get("fixa") or alvo in " ".join((o["rotulo"], o.get("dica", ""), str(o["valor"]))).lower()]


def _interagir(titulo, opcoes, cursor, marcados, multipla, minimo, entrada, saida, ajuda=(),
               pode_voltar=False, filtro=False):
    """O laço comum; devolve (cursor, marcados) quando Enter confirma. cursor é o índice em opcoes;
    com filtro, ↑/↓ andam só pelo que o filtro deixa ver."""
    largura = ui.largura(saida) - 1  # a última coluna pode disparar o wrap do próprio terminal
    aviso, busca = "", ("" if filtro else None)

    def desenho():
        vis = _visiveis(opcoes, busca) if filtro else list(range(len(opcoes)))
        lista = [opcoes[i] for i in vis]
        pos = vis.index(cursor) if cursor in vis else 0
        nada = busca and not any(not o.get("fixa") for o in lista)
        return _linhas(titulo, lista, pos, marcados, multipla,
                       aviso or ("nenhuma opção com “%s”: apague com Backspace" % busca if nada else ""),
                       largura, saida, ajuda, pode_voltar, busca)

    with _Tela(entrada, saida) as tela:
        tela.desenhar(desenho())
        while True:
            tecla = _ler_tecla(tela.fd, texto=filtro)
            mudou, aviso = True, ""
            vis = _visiveis(opcoes, busca) if filtro else list(range(len(opcoes)))
            pos = vis.index(cursor) if cursor in vis else None
            if tecla.startswith("texto:") or (tecla == "apagar" and busca):
                busca = busca + tecla[6:] if tecla.startswith("texto:") else busca[:-1]
                vis = _visiveis(opcoes, busca)
                if busca and (cursor not in vis or opcoes[cursor].get("fixa")):
                    # digitou: o cursor vai à primeira opção que o filtro achou, não à fixa
                    cursor = next((i for i in vis if not opcoes[i].get("fixa")),
                                  cursor if cursor in vis else (vis[0] if vis else cursor))
                elif cursor not in vis and vis:
                    cursor = vis[0]
            elif tecla == "cancela":
                raise KeyboardInterrupt
            elif tecla in ("voltar", "esquerda", "apagar") and pode_voltar:
                tela.limpar()  # a pergunta some: a anterior se desenha no lugar dela
                raise Voltar()
            elif tecla in (_CIMA, _BAIXO) and vis:
                passo = -1 if tecla == _CIMA else 1
                cursor = vis[((pos if pos is not None else 0) + passo) % len(vis)]
            elif tecla == "espaco" and multipla:
                valor = opcoes[cursor]["valor"]
                if valor in marcados:
                    marcados.remove(valor)
                else:
                    marcados.append(valor)
            elif tecla == "todos" and multipla:
                marcados = [] if len(marcados) == len(opcoes) else [o["valor"] for o in opcoes]
            elif tecla.startswith("numero:"):
                n = int(tecla.split(":", 1)[1]) - 1
                if 0 <= n < len(opcoes):
                    cursor = n
                else:
                    mudou = False
            elif tecla == "enter":
                if multipla and len(marcados) < minimo:
                    aviso = "marque ao menos %d opção(ões)" % minimo
                elif pos is None:  # o filtro escondeu tudo: não há o que confirmar
                    aviso = "nenhuma opção com “%s”: apague com Backspace" % busca
                else:
                    if multipla:
                        rotulos = [o["rotulo"] for o in opcoes if o["valor"] in marcados]
                        resposta = ", ".join(rotulos) if rotulos else "nenhum"
                    else:
                        resposta = opcoes[cursor].get("resposta") or opcoes[cursor]["rotulo"]
                    tela.fim(ui.destaque("◆ " + titulo, saida, saida) + "  " + resposta)
                    return cursor, marcados
            else:
                mudou = False  # Tab e tecla desconhecida não redesenham nem empilham nada
            if mudou:
                tela.desenhar(desenho())


def selecionar(titulo, opcoes, indice=0, entrada=None, saida=None, ajuda=None, pode_voltar=False,
               filtro=False):
    """Uma escolha da lista; devolve o valor. Sem TTY devolve None. Com pode_voltar, ← levanta Voltar.
    Com filtro, o que se digita filtra a lista."""
    if not opcoes or not disponivel(entrada, saida):
        return None
    entrada = sys.stdin if entrada is None else entrada
    saida = sys.stderr if saida is None else saida
    cursor, _ = _interagir(titulo, opcoes, max(0, min(indice, len(opcoes) - 1)), [], False, 0,
                           entrada, saida, ajuda, pode_voltar, filtro)
    return opcoes[cursor]["valor"]


def multiselecionar(titulo, opcoes, marcados=None, minimo=0, entrada=None, saida=None, ajuda=None,
                    pode_voltar=False):
    """Várias escolhas; devolve a lista de valores. Sem TTY devolve None. Com pode_voltar, ← levanta Voltar."""
    if not opcoes or not disponivel(entrada, saida):
        return None
    entrada = sys.stdin if entrada is None else entrada
    saida = sys.stderr if saida is None else saida
    marcados = [o["valor"] for o in opcoes if o["valor"] in (marcados or [])]
    _, escolhidos = _interagir(titulo, opcoes, 0, marcados, True, minimo, entrada, saida, ajuda, pode_voltar)
    return escolhidos


def confirmar(titulo, padrao=False, entrada=None, saida=None):
    """Sim/não com o padrão no cursor; devolve bool. Sem TTY devolve None."""
    opcoes = [{"valor": "nao", "rotulo": "não"}, {"valor": "sim", "rotulo": "sim"}]
    indice = 1 if padrao else 0
    escolha = selecionar(titulo, opcoes, indice, entrada, saida)
    if escolha is None:
        return None
    return escolha == "sim"
