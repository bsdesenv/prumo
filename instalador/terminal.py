"""Seletores de terminal: seta move, espaço marca, Enter confirma, Esc/Ctrl-C cancela.

Existe porque instalador de produto não pede para digitar `claude,opencode`; ele mostra a lista e
deixa escolher. As perguntas correm no fio de prumo do ui: a da vez com `◆` no amarelo, a corda `│`
em cinza e o ponteiro `❯` no amarelo do kit, depois da margem de duas colunas. A escolha múltipla
tem a caixa `[✓]`/`[ ]` (o marcado em verde, o desmarcado esmaecido); a única, só o `❯` e a opção em
destaque. Cada opção traz a sua dica, e um rodapé conta os marcados e mostra as teclas. No fim a
pergunta vira `◇  Título  resposta`, que fica no histórico do terminal.

- disponivel(entrada, saida): há termios e as duas streams são TTY (e TERM não é dumb)?
- selecionar(titulo, opcoes, indice, ajuda, previa, explicacao): uma escolha; devolve o valor.
- multiselecionar(titulo, opcoes, marcados, minimo, ajuda, explicacao): várias; devolve a lista.
- confirmar(titulo, padrao): sim/não; devolve bool.
- formulario(titulo, linhas, ajuda, aviso, resumo): várias linhas, cada uma com o seu valor trocado
  por ←→; devolve {chave: valor}. É a tela do git e a dos modelos do Claude.

opcoes é uma lista de {"valor", "rotulo", "dica"}; "dica" pode faltar. ajuda é uma lista de
linhas sob o título, na mesma cor fraca do trilho: a pergunta curta não esconde a explicação.
explicacao são as linhas que a tecla `?` mostra e esconde. previa é {valor: [linhas]}: o bloco que
aparece sob as opções, conforme a opção do cursor (o que o recomendado faz, por exemplo).
Na escolha única, a opção pode trazer "grupo" (vira um cabeçalho quando muda, como o provedor do
modelo), "resposta" (o texto da linha de histórico, quando o rótulo é curto) e "fixa" (aparece com
qualquer filtro). Com filtro, o que se digita filtra a lista pelo rótulo, pela dica e pelo valor, e
Backspace apaga o filtro antes de voltar: lista longa, como os modelos do OpenCode, sem rolar.
Teclas: ↑/↓ e k/j movem, espaço alterna no múltiplo, `a` alterna todos, 1..9 pulam para a opção,
Enter confirma, Esc e Ctrl-C cancelam com KeyboardInterrupt (o chamador decide a saída 130). Com
pode_voltar, ← e Backspace levantam Voltar: quem pergunta volta à pergunta anterior. Fora
de TTY, disponivel() é falso e nada é escrito — o chamador cai no modo linha.

Na volta, o que a conversa escreveu sai da tela, para cada pergunta aparecer uma vez: dentro de
conversa(), marca() guarda o ponto antes da pergunta, mostrar() escreve o que vai entre elas (o
resumo, a lista dos arquivos) e apagar_desde(marca) tira da tela o que veio depois.
"""
import contextlib
import os
import shutil
import sys
import unicodedata

from instalador import ui

try:
    import select
    import termios
    import tty
    _TEM_TERMIOS = True
except ImportError:  # Windows fora do WSL: o modo linha assume
    _TEM_TERMIOS = False

_CIMA, _BAIXO = "cima", "baixo"
_DICA = "↑↓ mover · espaço marcar · enter confirmar · esc cancelar"
_DICA_SIMPLES = "↑↓ mover · enter confirmar · esc cancelar"
_DICA_FILTRO = "digite para filtrar · ↑↓ mover · enter confirmar · esc cancelar"
_DICA_FORMULARIO = "↑↓ item · ←→ trocar · enter confirmar · esc cancelar"
_DICA_VOLTAR = " · ← voltar"
_DICA_VOLTAR_FORMULARIO = " · ⌫ voltar"
_DICA_AJUDA = " · ? ajuda"
_CORDA = ui.MARGEM + "│  "  # o começo de toda linha da corda, para medir a largura que sobra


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
    saida = getattr(saida, "crua", saida)  # o que a conversa escreve não passa pelo vigia
    saida.write(texto)
    saida.flush()


# --- A conta do que a conversa pôs na tela ---------------------------------------------------------

# Na conversa em curso, (linhas de tela, colunas) de cada escrita dela, na ordem. None é o que não se
# sabe contar: daquele ponto para cima nada se apaga. Fora de uma conversa, não há conta.
_conta = None


class _Vigia:
    """sys.stdout ou sys.stderr durante a conversa: o que sair por aqui (aviso, comando, pergunta do
    modo linha) não está na conta."""

    def __init__(self, crua):
        self.crua = crua

    def write(self, texto):
        if texto and _conta is not None:
            _conta.append(None)
        return self.crua.write(texto)

    def __getattr__(self, nome):
        return getattr(self.crua, nome)


@contextlib.contextmanager
def conversa():
    """As perguntas e o que sai entre elas: só aqui dentro a volta apaga."""
    global _conta
    antes = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = _Vigia(antes[0]), _Vigia(antes[1])
    _conta = []
    try:
        yield
    finally:
        sys.stdout, sys.stderr = antes
        _conta = None


def _colunas(saida):
    """A largura real da tela; 0 quando a saída não aceita mover o cursor."""
    if os.environ.get("TERM") == "dumb":
        return 0
    try:
        return os.get_terminal_size(saida.fileno()).columns
    except (AttributeError, ValueError, OSError):
        return 0


def _anotar(saida, texto):
    """Escreve linhas inteiras da conversa e conta quantas da tela elas ocupam, com a quebra."""
    _escrever(saida, texto)
    if _conta is None:
        return
    colunas = _colunas(saida)
    if not colunas:
        _conta.append(None)
        return
    # O acento solto não ocupa coluna. O caractere largo conta um: contar de menos só deixa sobra.
    larguras = [sum(unicodedata.category(c) not in ("Mn", "Me", "Cf") for c in ui.sem_ansi(linha))
                for linha in texto.splitlines()]
    _conta.append((sum(max(1, -(-n // colunas)) for n in larguras), colunas))


def mostrar(linhas):
    """Linhas que saem entre as perguntas e saem de novo depois da volta: entram na conta."""
    _anotar(sys.stdout, "".join(linha + "\n" for linha in linhas))


def marca():
    """O ponto da conversa em que se está, para o apagar_desde."""
    return len(_conta or ())


def apagar_desde(ponto):
    """Tira da tela o que a conversa escreveu depois do ponto. Só apaga o que sabe contar: com algo
    alheio no meio, ou a largura mudada, fica como está. O cursor não sobe além do topo da tela, então
    o que já rolou para fora fica, e nada acima do ponto é apagado."""
    if not _conta:
        return
    trecho = _conta[ponto:]
    del _conta[ponto:]
    colunas = _colunas(sys.stderr)
    if any(item is None or item[1] != colunas for item in trecho):
        _conta.append(None)
    elif trecho:
        _escrever(sys.stderr, "\x1b[%dA\x1b[J" % sum(linhas for linhas, _ in trecho))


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
    if b == b"?":
        return "ajuda"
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
    """Texto de apoio na corda: envolto na largura, cada pedaço depois do "  │  "."""
    return [ui.trilho(pintar(pedaco, saida, saida), saida, saida)
            for pedaco in ui.envolver(texto, largura=max(10, largura - len(_CORDA)))]


def _titulo(titulo, largura, saida):
    """A pergunta da vez, "  ◆  título", envolta: a continuação segue na corda, em negrito."""
    pedacos = ui.envolver(titulo, largura=max(10, largura - ui.RECUO))
    return ([ui.passo_ativo(pedacos[0], saida, saida)]
            + [ui.trilho(ui.destaque(p, saida, saida), saida, saida) for p in pedacos[1:]])


def _rodape(base, pode_voltar, tem_ajuda, voltar=_DICA_VOLTAR):
    return base + (voltar if pode_voltar else "") + (_DICA_AJUDA if tem_ajuda else "")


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
            busca=None, explicacao=(), mostrar_explicacao=False, previa=()):
    """As linhas do bloco na largura do terminal. A linha de opção nunca é envolvida: o envolver
    juntaria os espaços e tiraria o rótulo da coluna, e a lista pularia ao mover. O que não cabe é
    cortado com "…". Lista maior que a tela mostra uma janela em volta do cursor, com quantas
    opções ficaram acima e abaixo. opcoes é a lista visível; busca, quando não é None, é o filtro
    digitado, que aparece sob o título. previa é o bloco que vai sob as opções."""
    total = len(opcoes)
    altura = shutil.get_terminal_size((80, 24)).lines or 24  # tty sem tamanho: o 3.8 devolve 0
    util = largura - len(_CORDA)  # o que sobra depois da margem e da corda
    bloco_ajuda = []
    for linha in ajuda or ():
        bloco_ajuda.extend(_prosa(linha, largura, ui.fraco, saida))
    if mostrar_explicacao:
        for linha in explicacao or ():
            bloco_ajuda.extend(_prosa(linha, largura, ui.destaque, saida))
    if busca is not None:
        bloco_ajuda.append(ui.trilho(ui.fraco("filtro: ", saida, saida) + busca + "▏", saida, saida) if busca
                           else ui.trilho(ui.fraco("filtro: digite parte do nome", saida, saida), saida, saida))
    bloco_previa = []
    if previa:
        bloco_previa.append(ui.trilho("", saida, saida))
        bloco_previa += [ui.trilho(_cortar_ansi(l, util), saida, saida) for l in previa]
    maximo = max(5, altura - 6 - len(bloco_ajuda) - len(bloco_previa))
    inicio, fim = _janela(opcoes, cursor, maximo)
    linhas = _titulo(titulo, largura, saida) + bloco_ajuda
    if inicio:
        linhas.append(ui.trilho(ui.fraco("↑ %d acima" % inicio, saida, saida), saida, saida))
    # A dica começa na mesma coluna em todas as opções, pela lista inteira (a coluna não pula ao
    # rolar); o rótulo maior que um terço da largura não empurra a coluna, só leva os dois espaços.
    coluna = max([len(op["rotulo"]) for op in opcoes if len(op["rotulo"]) <= util // 3] or [0])
    grupo = None
    for i in range(inicio, fim):
        op = opcoes[i]
        if op.get("grupo") and op["grupo"] != grupo:  # o cabeçalho do grupo, quando ele muda
            linhas.append(ui.trilho(ui.fraco(_cortar(op["grupo"], util), saida, saida), saida, saida))
        grupo = op.get("grupo") or grupo
        ponteiro = "❯" if i == cursor else " "
        marcado = multipla and op["valor"] in marcados
        # Na múltipla, caixa com o check: o vazio [ ] mostra o desmarcado de relance, mesmo sem cor.
        # Na única não há marca: bolinha parece caixa de marcar; o ❯ e o destaque bastam.
        marca = ("[✓] " if marcado else "[ ] ") if multipla else ""
        prefixo = "%s %s" % (ponteiro, marca)
        rotulo = _cortar(op["rotulo"], max(1, util - len(prefixo)))
        recheio = " " * max(0, coluna - len(rotulo))
        sobra = util - len(prefixo) - len(rotulo) - len(recheio) - 2  # dois espaços antes da dica
        if marcado:  # o marcado em verde; o desmarcado esmaecido, menos o que está sob o cursor
            marca = ui.ok(marca[:-1], saida, saida) + " "
        elif multipla and i != cursor:
            rotulo = ui.fraco(rotulo, saida, saida)
        elif i == cursor:  # a opção sob o cursor em destaque, no amarelo do kit
            rotulo = ui.acento(rotulo, saida, saida)
        dica = ""
        if op.get("dica") and sobra >= 2:
            dica = recheio + "  " + ui.fraco(_cortar(op["dica"], sobra), saida, saida)
        if i == cursor:  # o ponteiro no amarelo do kit, o único acento da paleta
            ponteiro = ui.acento(ponteiro, saida, saida)
        linhas.append(ui.trilho("%s %s%s%s" % (ponteiro, marca, rotulo, dica), saida, saida))
    if fim < total:
        linhas.append(ui.trilho(ui.fraco("↓ %d abaixo" % (total - fim), saida, saida), saida, saida))
    linhas += bloco_previa
    linhas.append(ui.trilho("", saida, saida))
    tem_ajuda = bool(explicacao)
    if aviso:
        linhas.extend(_prosa(aviso, largura, ui.aviso, saida))
    elif multipla:  # quantos estão marcados, sem precisar percorrer a lista
        n = sum(1 for op in opcoes if op["valor"] in marcados)
        linhas.extend(_prosa("%d de %d · %s" % (n, total, _rodape(_DICA, pode_voltar, tem_ajuda)),
                             largura, ui.fraco, saida))
    elif busca is not None:
        linhas.extend(_prosa(_rodape(_DICA_FILTRO, pode_voltar, False), largura, ui.fraco, saida))
    else:
        linhas.extend(_prosa(_rodape(_DICA_SIMPLES, pode_voltar, tem_ajuda), largura, ui.fraco, saida))
    return linhas


def _cortar_ansi(texto, largura):
    """A linha já pintada que não passa da largura visível: sem corte quando cabe, e o texto puro
    cortado com "…" quando não cabe (cor perdida vale menos que linha quebrando a tela)."""
    puro = ui.sem_ansi(texto)
    return texto if len(puro) <= largura else _cortar(puro, largura)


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
        self.limpar()
        _anotar(self.saida, linha + "\r\n")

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
               pode_voltar=False, filtro=False, explicacao=(), previa=None, rotulo_feito=None):
    """O laço comum; devolve (cursor, marcados) quando Enter confirma. cursor é o índice em opcoes;
    com filtro, ↑/↓ andam só pelo que o filtro deixa ver. `?` mostra e esconde a explicação."""
    largura = ui.largura(saida) - 1  # a última coluna pode disparar o wrap do próprio terminal
    aviso, busca, mostrar = "", ("" if filtro else None), False

    def desenho():
        vis = _visiveis(opcoes, busca) if filtro else list(range(len(opcoes)))
        lista = [opcoes[i] for i in vis]
        pos = vis.index(cursor) if cursor in vis else 0
        nada = busca and not any(not o.get("fixa") for o in lista)
        bloco = (previa or {}).get(opcoes[cursor]["valor"], ()) if opcoes else ()
        return _linhas(titulo, lista, pos, marcados, multipla,
                       aviso or ("nenhuma opção com “%s”: apague com Backspace" % busca if nada else ""),
                       largura, saida, ajuda, pode_voltar, busca, explicacao, mostrar, bloco)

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
            elif tecla == "ajuda" and explicacao:
                mostrar = not mostrar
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
                    aviso = "marque ao menos %s" % ("uma opção" if minimo == 1 else ui.plural(minimo, "opção", "opções"))
                elif pos is None:  # o filtro escondeu tudo: não há o que confirmar
                    aviso = "nenhuma opção com “%s”: apague com Backspace" % busca
                else:
                    if multipla:
                        rotulos = [o["rotulo"] for o in opcoes if o["valor"] in marcados]
                        resposta = ", ".join(rotulos) if rotulos else "nenhum"
                    else:
                        resposta = opcoes[cursor].get("resposta") or opcoes[cursor]["rotulo"]
                    tela.fim(ui.passo_feito(rotulo_feito or titulo, resposta, saida, saida))
                    return cursor, marcados
            else:
                mudou = False  # Tab e tecla desconhecida não redesenham nem empilham nada
            if mudou:
                tela.desenhar(desenho())


def selecionar(titulo, opcoes, indice=0, entrada=None, saida=None, ajuda=None, pode_voltar=False,
               filtro=False, explicacao=None, previa=None, rotulo_feito=None):
    """Uma escolha da lista; devolve o valor. Sem TTY devolve None. Com pode_voltar, ← levanta Voltar.
    Com filtro, o que se digita filtra a lista. previa é {valor: [linhas]}, o bloco sob as opções."""
    if not opcoes or not disponivel(entrada, saida):
        return None
    entrada = sys.stdin if entrada is None else entrada
    saida = sys.stderr if saida is None else saida
    cursor, _ = _interagir(titulo, opcoes, max(0, min(indice, len(opcoes) - 1)), [], False, 0,
                           entrada, saida, ajuda, pode_voltar, filtro, explicacao or (), previa, rotulo_feito)
    return opcoes[cursor]["valor"]


def multiselecionar(titulo, opcoes, marcados=None, minimo=0, entrada=None, saida=None, ajuda=None,
                    pode_voltar=False, explicacao=None, rotulo_feito=None):
    """Várias escolhas; devolve a lista de valores. Sem TTY devolve None. Com pode_voltar, ← levanta Voltar."""
    if not opcoes or not disponivel(entrada, saida):
        return None
    entrada = sys.stdin if entrada is None else entrada
    saida = sys.stderr if saida is None else saida
    marcados = [o["valor"] for o in opcoes if o["valor"] in (marcados or [])]
    _, escolhidos = _interagir(titulo, opcoes, 0, marcados, True, minimo, entrada, saida, ajuda, pode_voltar,
                               explicacao=explicacao or (), rotulo_feito=rotulo_feito)
    return escolhidos


def _linhas_formulario(titulo, linhas, indices, cursor, largura, saida, ajuda, aviso, pode_voltar,
                       explicacao, mostrar):
    """O formulário: uma linha por item, o rótulo alinhado e o valor; a linha do cursor com ‹ › no
    amarelo. Embaixo, o efeito do valor escolhido na linha do cursor e o aviso, quando há."""
    util = largura - len(_CORDA)
    saida_linhas = _titulo(titulo, largura, saida)
    for linha in ajuda or ():
        saida_linhas += _prosa(linha, largura, ui.fraco, saida)
    if mostrar:
        for linha in explicacao or ():
            saida_linhas += _prosa(linha, largura, ui.destaque, saida)
    coluna = max(len(l["rotulo"]) for l in linhas)
    for i, item in enumerate(linhas):
        valor = item["opcoes"][indices[i]]["rotulo"]
        rotulo = item["rotulo"] + " " * (coluna - len(item["rotulo"]))
        if i == cursor:
            texto = "%s %s  %s" % (ui.acento("❯", saida, saida), ui.acento(rotulo, saida, saida),
                                   ui.acento("‹ " + valor + " ›", saida, saida))
        else:
            texto = "  %s    %s" % (rotulo, valor)
        saida_linhas.append(ui.trilho(_cortar_ansi(texto, util), saida, saida))
    efeito = linhas[cursor]["opcoes"][indices[cursor]].get("efeito") or linhas[cursor].get("efeito") or ""
    if efeito:
        saida_linhas.append(ui.trilho("", saida, saida))
        saida_linhas += _prosa(efeito, largura, ui.fraco, saida)
    if aviso:
        saida_linhas.append(ui.trilho("", saida, saida))
        saida_linhas += _prosa(aviso, largura, ui.aviso, saida)
    saida_linhas.append(ui.trilho("", saida, saida))
    saida_linhas += _prosa(_rodape(_DICA_FORMULARIO, pode_voltar, bool(explicacao), _DICA_VOLTAR_FORMULARIO),
                           largura, ui.fraco, saida)
    return saida_linhas


def formulario(titulo, linhas, entrada=None, saida=None, ajuda=None, pode_voltar=False, aviso=None,
               resumo=None, explicacao=None, rotulo_feito=None):
    """Várias linhas numa tela, cada uma com o seu valor: ↑/↓ escolhem a linha, ←/→ trocam o valor,
    Enter confirma tudo, Backspace volta (com pode_voltar) e Esc/Ctrl-C cancelam.

    linhas é uma lista de {"chave", "rotulo", "opcoes": [{"valor", "rotulo", "efeito"}], "indice"};
    "efeito" diz o que o valor faz e aparece sob as linhas, para a do cursor. aviso(valores) devolve um
    texto quando a combinação merece atenção (dois papéis com o mesmo modelo, por exemplo); resumo(valores)
    devolve o texto da linha de histórico. Devolve {chave: valor}; sem TTY, None."""
    if not linhas or not disponivel(entrada, saida):
        return None
    entrada = sys.stdin if entrada is None else entrada
    saida = sys.stderr if saida is None else saida
    largura = ui.largura(saida) - 1
    indices = [max(0, min(l.get("indice", 0), len(l["opcoes"]) - 1)) for l in linhas]
    cursor, mostrar = 0, False

    def valores():
        return {l["chave"]: l["opcoes"][indices[i]]["valor"] for i, l in enumerate(linhas)}

    def desenho():
        texto_aviso = aviso(valores()) if aviso else ""
        return _linhas_formulario(titulo, linhas, indices, cursor, largura, saida, ajuda, texto_aviso,
                                  pode_voltar, explicacao or (), mostrar)

    with _Tela(entrada, saida) as tela:
        tela.desenhar(desenho())
        while True:
            tecla = _ler_tecla(tela.fd)
            if tecla == "cancela":
                raise KeyboardInterrupt
            if tecla == "voltar" and pode_voltar:
                tela.limpar()
                raise Voltar()
            if tecla in (_CIMA, _BAIXO):
                cursor = (cursor + (-1 if tecla == _CIMA else 1)) % len(linhas)
            elif tecla in ("esquerda", "direita", "espaco"):
                passo = -1 if tecla == "esquerda" else 1
                indices[cursor] = (indices[cursor] + passo) % len(linhas[cursor]["opcoes"])
            elif tecla.startswith("numero:"):
                n = int(tecla.split(":", 1)[1]) - 1
                if not 0 <= n < len(linhas):
                    continue
                cursor = n
            elif tecla == "ajuda" and explicacao:
                mostrar = not mostrar
            elif tecla == "enter":
                v = valores()
                texto = resumo(v) if resumo else " · ".join(
                    "%s %s" % (l["rotulo"], l["opcoes"][indices[i]]["rotulo"]) for i, l in enumerate(linhas))
                tela.fim(ui.passo_feito(rotulo_feito or titulo, texto, saida, saida))
                return v
            else:
                continue
            tela.desenhar(desenho())


def confirmar(titulo, padrao=False, entrada=None, saida=None):
    """Sim/não com o padrão no cursor; devolve bool. Sem TTY devolve None."""
    opcoes = [{"valor": "nao", "rotulo": "não"}, {"valor": "sim", "rotulo": "sim"}]
    indice = 1 if padrao else 0
    escolha = selecionar(titulo, opcoes, indice, entrada, saida)
    if escolha is None:
        return None
    return escolha == "sim"
