"""O painel no terminal: as telas do Retrato em linhas de texto, para quem não abre o README.

TELAS são os nomes aceitos, e tela() devolve o texto de uma delas, sem a quebra final. `plano` é o id de um
plano: só a tela "plano" o usa e, sem ele, mostra o plano mais adiantado. Nome de tela fora de TELAS, ou plano
que o Retrato não tem, lança ValueError com a frase pronta para mostrar à pessoa.

Quem imprime pergunta antes a com_cor() e a colunas() sobre a saída dele, e passa as respostas a tela().

Nada é cortado: o que não cabe continua embaixo, e um comando do kit não se parte. Todo texto passa pelo texto.limpo().
"""
import os
import re
import shutil
import sys
import unicodedata
from itertools import groupby

from . import contrato, frases
from .desenho import cartoes
from .desenho import texto as inerte

# O que a pessoa copia para o terminal, mesmo no meio de uma frase que veio da leitura.
COMANDOS = re.compile(r"npx @bsdesenv/prumo(?: (?:painel|plano|planos|tempo|consumo|instalar))*(?: --plano ID)?"
                      r"|python3 \.claude/medir-consumo\.py(?: --dias \d+)?")
MINIMA, MAXIMA = 60, 120

# O tom e as cores do instalador, para 24 bits, 256 e 16 cores.
CORES = {
    "destaque": ("1", "1", "1"),
    "acento": ("38;2;255;230;0", "38;5;220", "33"),
    "ok": ("38;2;127;220;149", "38;5;114", "32"),
    "aviso": ("38;2;255;175;95", "38;5;215", "33"),
    "fraco": ("38;2;138;138;133", "38;5;245", "2"),
}
# {estado da tarefa: (marca, cor, como se diz)}
ESTADOS = {
    "concluida": ("✓", "ok", "concluída"), "andamento": ("◆", "acento", "em andamento"),
    "parada": ("!", "aviso", "parada"), "pendente": ("○", "fraco", "a fazer"), "": ("?", "fraco", "estado não se sabe"),
}


def _terminal(saida):
    """A saída (sem ela, a padrão) é um terminal."""
    try:
        return bool((sys.stdout if saida is None else saida).isatty())
    except (AttributeError, ValueError):
        return False


def com_cor(saida=None):
    """Há quem veja cor: a saída é um terminal, sem NO_COLOR com valor e sem TERM=dumb."""
    return not os.environ.get("NO_COLOR") and os.environ.get("TERM") != "dumb" and _terminal(saida)


def colunas(saida=None):
    """A largura em que se escreve: a da janela, entre 60 e 120; fora do terminal, 80."""
    largura = shutil.get_terminal_size().columns if _terminal(saida) else 0
    return max(MINIMA, min(MAXIMA, largura or 80))


def _casas(c):
    """Quantas colunas do terminal um caractere ocupa: a letra larga, duas; o acento que se soma, nenhuma."""
    if c == "\ufe0f":  # pede a forma de emoji, e há terminal que alarga o símbolo anterior
        return 1
    if unicodedata.category(c) in ("Mn", "Me", "Cf"):
        return 0
    return 2 if unicodedata.east_asian_width(c) in ("W", "F") else 1


def _largura(t):
    return sum(map(_casas, t))


def _quebrar(t, largura):
    """O texto em pedaços de até `largura` colunas, entre palavras; a palavra maior que a linha se divide."""
    linhas, atual, usado = [], "", 0
    for palavra in COMANDOS.sub(lambda c: c.group().replace(" ", "\xa0"), t).split(" "):
        tamanho = _largura(palavra)
        if atual and usado + 1 + tamanho <= largura:
            atual, usado = atual + " " + palavra, usado + 1 + tamanho
            continue
        if atual:
            linhas.append(atual)
        while tamanho > largura:
            corte, cabe = 0, 0
            while cabe + _casas(palavra[corte]) <= largura:
                cabe += _casas(palavra[corte])
                corte += 1
            linhas.append(palavra[:corte])
            palavra, tamanho = palavra[corte:], tamanho - cabe
        atual, usado = palavra, tamanho
    return [x.replace("\xa0", " ") for x in linhas + [atual]]


def _limpo(valor):
    """O Retrato com todo texto pronto para o terminal: sem sequência de controle e sem quebra de linha."""
    if isinstance(valor, dict):
        return {k: _limpo(v) for k, v in valor.items()}
    if isinstance(valor, list):
        return [_limpo(v) for v in valor]
    return inerte.limpo(valor) if isinstance(valor, str) else valor


class _Folha:
    """As linhas de uma tela, e o que todas as telas consultam no Retrato."""

    def __init__(self, retrato, largura, cor):
        self.r, self.largura, self.linhas = retrato, largura, []
        self.sinais = {(a["plano"], a["tarefa"]): a for a in retrato["agora"]}
        profundidade = os.environ.get("COLORTERM", "").lower() in ("truecolor", "24bit")
        self.perfil = None if not cor else 0 if profundidade else 1 if "256color" in os.environ.get("TERM", "") else 2

    def tinta(self, t, cor):
        if self.perfil is None or not cor:
            return t
        return "\x1b[%sm%s\x1b[0m" % (CORES[cor][self.perfil], t)

    def par(self, t, recuo=0, marca="", cor="", cor_marca=""):
        """Um parágrafo. A `marca` abre a primeira linha, e as seguintes se alinham depois dela."""
        inicio = " " * recuo
        if marca:
            if recuo + _largura(marca) > self.largura // 2:  # um nome comprido demais segue junto do texto
                t = marca.strip() + " " + t
            else:
                inicio += marca
        avanco = _largura(inicio)
        for i, pedaco in enumerate(_quebrar(t, self.largura - avanco)):
            comeco = self.tinta(inicio, cor_marca) if i == 0 else " " * avanco
            self.linhas.append((comeco + self.tinta(pedaco, cor)).rstrip())

    def pular(self):
        if self.linhas and self.linhas[-1]:
            self.linhas.append("")

    def secao(self, titulo):
        self.pular()
        self.par(titulo, cor="destaque")

    def lista(self, titulo, itens):
        """Uma seção de itens (marca, texto, o que vai embaixo dele). Sem item, não há seção."""
        if itens:
            self.secao(titulo)
        for marca, t, abaixo in itens:
            self.par(t, 2, marca)
            for x in filter(None, abaixo):
                self.par(x, 4, cor="fraco")

    def ha(self, hora):
        return frases.ha(hora, self.r["lidoEm"])


def _marcada(hora, fonte):
    return hora + " (anotado nesta máquina)" if hora and fonte == "maquina" else hora


def _faixa(faixa):
    """O nome da faixa e a linha pequena dela."""
    return " · ".join(x for x in (contrato.nome_da_faixa(faixa), contrato.rotulo_da_faixa(faixa)) if x)


def _detalhe(f, plano, t):
    """Estado, quem, hora e commit de uma tarefa."""
    estado, sinal = t["estado"], f.sinais.get((plano["id"], t["id"]))
    partes = [ESTADOS[estado][2]]
    if estado == "concluida":
        partes += [t["quem"] or "não se sabe quem concluiu",
                   _marcada(f.ha(t["fim"]), t["fimFonte"]) or "sem hora anotada"]
    else:
        partes.append(contrato.nome_da_faixa(contrato.faixa_da_tarefa(plano, t)))
        verbo, campo = {"andamento": ("começou ", "inicio"), "parada": ("parou ", "fim")}.get(estado, ("", ""))
        if campo and t[campo]:
            partes.append(verbo + _marcada(frases.desde(f.ha, t[campo]), t[campo + "Fonte"]))
    if sinal and estado != "concluida":
        partes += frases.sinal(sinal, f.ha)
    if t["commits"]:
        outros = len(t["commits"]) - 1
        partes.append(t["commits"][0][:7] + (" e mais %d" % outros if outros else ""))
    elif estado == "concluida":
        partes.append("sem commit ligado")
    return " · ".join(partes)


def _grupos(plano):
    """As tarefas por etapa; a que nenhuma etapa cita não some."""
    por_id = {t["id"]: t for t in plano["tarefas"]}
    grupos = [("Etapa %d" % n, [por_id[i] for i in etapa if i in por_id]) for n, etapa in enumerate(plano["etapas"], 1)]
    citadas = {i for etapa in plano["etapas"] for i in etapa}
    sobra = [t for t in plano["tarefas"] if t["id"] not in citadas]
    if sobra:
        grupos.append(("Fora das etapas" if citadas else "Tarefas", sobra))
    return grupos


def _nome_da_tarefa(f, plano, t, recuo=2):
    marca, cor, _ = ESTADOS[t["estado"]]
    f.par(t["titulo"], recuo, "%s %s  " % (marca, t["id"]), cor_marca=cor)
    return recuo + min(_largura(t["id"]) + 4, 12)


def _agora(f, plano):
    r = f.r
    f.par(frases.agora(r), cor="destaque")
    for item in frases.um_por_pessoa(r["longe"]):
        f.par(frases.longe(item), cor="fraco")
    andando = {a["plano"] for a in r["agora"]}
    mostrados = [p for p in frases.abertos(r) if p["estado"] == "em execução" or p["id"] in andando]
    for p in mostrados or [p for p in frases.abertos(r) if p["estado"] == "aprovado"]:
        f.secao("%s (%s, %s)" % (p["titulo"], p["estado"], frases.prontas(p["tarefas"])))
        prontas = {t["id"] for t in p["tarefas"] if t["estado"] == "concluida"}
        for titulo, tarefas in _grupos(p):
            f.par(titulo, 1, cor="fraco")
            for t in tarefas:
                recuo = _nome_da_tarefa(f, p, t)
                falta = [d for d in t["depende"] if d not in prontas] if t["estado"] == "pendente" else []
                depois = " · depende de " + frases.lista(falta) if falta else ""
                f.par(_detalhe(f, p, t) + depois, recuo, cor="fraco")
                if t["estado"] == "parada" and t["motivoParada"]:
                    f.par("Parou porque: " + t["motivoParada"], recuo, cor="aviso")
    dizer = "Para resolver, diga ao assistente: “%s”"
    f.lista("Quem espera por quem", [("• ", frases.espera(x), (x["texto"], x["dizer"] and dizer % x["dizer"]))
                                     for x in r["espera"]])
    if r["acontecimentos"]:
        f.secao("Últimos acontecimentos")
        for item in r["acontecimentos"][:6]:
            _acontecimento(f, item, f.ha(item["quando"]), 12)
        if len(r["acontecimentos"]) > 6:
            f.par("Todos, por dia: %s tempo" % frases.COMANDO, 2, cor="fraco")


def _acontecimento(f, item, hora, coluna):
    marca = (hora or "?").ljust(coluna - 1) + " "
    quem = item["pessoa"] or "não se sabe quem"
    f.par(_marcada("%s · %s" % (quem, frases.acontecimento(item)), item["fonte"]), 2, marca)


def _planos(f, plano):
    abertos = frases.abertos(f.r)
    fechados = [p for p in f.r["planos"] if p not in abertos]
    quantos = frases.plural(len(abertos), "plano aberto", "planos abertos") if abertos else "Nenhum plano aberto"
    f.par("%s e %s no histórico." % (quantos, len(fechados) or "nenhum"), cor="destaque")
    for titulo, planos in (("Abertos", abertos), ("Histórico", fechados)):
        if planos:
            f.secao(titulo)
        for p in planos:
            f.par(p["titulo"], 2, "• ")
            partes = [p["estado"] or p["estadoTexto"] or "estado não se sabe"] + frases.contagem(p["tarefas"])
            partes += ["aberto em " + frases.dia(p["data"])] if p["data"] else []
            partes += ["último movimento " + frases.desde(f.ha, p["atividade"])] if p["atividade"] else []
            f.par(" · ".join(partes), 4, cor="fraco")
            f.par(p["id"], 4, cor="fraco")
    f.pular()
    f.par("Para abrir um deles: %s plano --plano ID" % frases.COMANDO, cor="fraco")


def _plano(f, p):
    p = p or (frases.abertos(f.r) + f.r["planos"])[0]
    escrito = "tem um estado que não se conhece: “%s”" % p["estadoTexto"] if p["estadoTexto"] else "não diz o estado"
    situacao = frases.SITUACAO.get(p["estado"]) or escrito
    f.par("“%s” %s: %s." % (p["titulo"], situacao, frases.prontas(p["tarefas"])), cor="destaque")
    f.par("%s · %s" % (p["id"], p["arquivo"]), cor="fraco")
    f.pular()
    for valor in (p["resumo"], "Pode sair: " + p["podeSair"] if p["podeSair"] else ""):
        if valor:
            f.par(valor)
    f.lista("Quem conduz", [("• ", _faixa(x), ()) for x in p["frentes"]])
    for titulo, tarefas in _grupos(p):
        f.secao(titulo)
        for t in tarefas:
            recuo = _nome_da_tarefa(f, p, t)
            f.par(_detalhe(f, p, t), recuo, cor="fraco")
            motivo = t["motivoParada"] if t["estado"] == "parada" else ""
            for rotulo, valor in (("Depende de", frases.lista(t["depende"])), ("Parou porque", motivo),
                                  ("Prova", t["prova"]), ("Resultado", t["resultado"])):
                if valor:
                    f.par(valor, recuo, rotulo + ": ")
    if p["historias"]:
        f.secao("Histórias e critérios (✓ provado, ○ ainda não)")
        for historia in p["historias"]:
            f.par(historia["titulo"], 2, historia["id"] + "  ")
            for c in historia["criterios"]:
                f.par(c["titulo"], 4, "%s %s  " % ("✓" if c["provado"] else "○", c["id"]))
    f.lista("Decisões", [(d["id"] + "  ", d["titulo"], ()) for d in p["decisoes"]])
    _perguntas(f, p["perguntas"])


def _perguntas(f, perguntas):
    abertas = [(q, " (aberta %s)" % frases.desde(f.ha, q["desde"]) if q["desde"] else "")
               for q in perguntas if q["aberta"]]
    f.lista("Perguntas em aberto", [(q["id"] + "  ", q["texto"] + desde, ()) for q, desde in abertas])


def _sem_sinal(tarefas):
    """O que dizer da faixa de que não há agente nem envio: só o que o plano dela mostra."""
    andando = [t["id"] for t in tarefas if t["estado"] == "andamento"]
    if andando:
        return "Em andamento no plano: %s." % frases.lista(andando)
    if not tarefas:
        return "Sem tarefa neste plano."
    feitas = all(t["estado"] == "concluida" for t in tarefas)
    return "Todas as tarefas concluídas." if feitas else "Nenhuma tarefa em andamento."


def _frentes(f, plano):
    abertos = frases.abertos(f.r)
    if not abertos:
        f.par("Nenhum plano aberto: ninguém tem tarefa a conduzir.", cor="destaque")
        return
    faixas = [faixa for p in abertos for faixa in p["frentes"]]
    nomes = list(dict.fromkeys(contrato.nome_da_faixa(x) for x in faixas if x["pessoa"] or x["n"]))  # sem a fundação
    onde = "o plano aberto" if len(abertos) == 1 else "os planos abertos"
    if nomes:
        f.par("%s %s %s." % (frases.lista(nomes), "conduz" if len(nomes) == 1 else "conduzem", onde), cor="destaque")
    else:
        f.par("Não se sabe o nome de quem conduz %s." % onde, cor="destaque")
    f.par("   ".join("%s %s" % (m, dito) for m, _, dito in (ESTADOS[e] for e in contrato.ESTADOS_TAREFA if e)),
          cor="fraco")
    for p in abertos:
        f.secao("%s (%s)" % (p["titulo"], p["estado"]))
        for faixa in p["frentes"]:
            tarefas = [t for t in p["tarefas"] if t["frente"] == faixa["n"]]
            f.pular()
            f.par(_faixa(faixa), 2, cor="destaque")
            sinais, longe = ([x for x in f.r[parte] if x["plano"] == p["id"] and x["frente"] == faixa["n"]]
                             for parte in ("agora", "longe"))
            for a in sinais:
                partes = ["começou " + frases.desde(f.ha, a["desde"])] if a["desde"] else []
                f.par("Agora: %s." % ", ".join([a["tarefa"]] + frases.sinal(a, f.ha) + partes), 4)
            for x in longe:
                f.par(frases.longe(x), 4)
            if not sinais and not longe:
                f.par(_sem_sinal(tarefas), 4)
            if faixa["orientacao"]:
                f.par(faixa["orientacao"], 4, cor="fraco")
            for t in tarefas:
                _nome_da_tarefa(f, p, t, 4)


def _mensagens(f, plano):
    vivos, antigos = frases.recados(f.r)
    f.par(frases.resumo_dos_recados(f.r, vivos), cor="destaque")
    titulos = {p["id"]: p["titulo"] for p in f.r["planos"]}
    for m in vivos:
        _recado(f, m, titulos, ("!", "aviso") if m["estado"] == "sem resposta" else ("✓", "ok"))
    if antigos:
        f.secao("Nos planos que já fecharam")
        f.par(frases.plural(len(antigos), "recado guardado.", "recados guardados."))
    for m in antigos:
        _recado(f, m, titulos, ("·", "fraco"))


def _recado(f, m, titulos, marca):
    f.pular()
    partes = ["de %s para %s" % (m["de"] or "não se sabe quem", frases.para_quem(m)),
              f.ha(m["quando"]) or "sem hora anotada", m["estado"]]
    f.par(" · ".join(partes), 0, "%s %s  " % (marca[0], m["id"]), cor_marca=marca[1])
    if m["plano"] in titulos:
        f.par(titulos[m["plano"]], 2, cor="fraco")
    f.par(m["texto"], 2)
    for resposta in m["respostas"]:
        quem = ", ".join(x for x in (resposta["de"], f.ha(resposta["quando"])) if x)
        f.par("%s: %s" % (quem, resposta["texto"]), 4, "↳ ")


def _tempo(f, plano):
    itens = f.r["acontecimentos"]
    if not itens:
        f.par("Ainda não há acontecimento para mostrar.", cor="destaque")
        return
    ultimo = "; o último foi " + f.ha(itens[0]["quando"]) if len(itens[0]["quando"]) > 10 else ""
    f.par("%s%s." % (frases.plural(len(itens), "acontecimento", "acontecimentos"), ultimo), cor="destaque")
    for dia, do_dia in groupby(itens, lambda x: frases.dia(x["quando"]) or "Sem data"):
        f.secao(dia)
        for item in do_dia:
            _, _, hora = frases.quando(item["quando"]).partition(", ")
            _acontecimento(f, item, hora or "  —", 7)


def _produto(f, plano):
    produto, estado = f.r["produto"], f.r["produto"]["estado"]
    abertas = sum(q["aberta"] for q in estado["perguntas"])
    falta = frases.falta_na_spec(f.r)
    if not (estado["arquivo"] or any(produto[k] for k in ("documentos", "regras", "funcionalidades", "glossario"))):
        f.par(falta or "Não há spec que se leia neste projeto.", cor="destaque")
        return
    n = len(produto["funcionalidades"])
    frase = (frases.plural(n, "funcionalidade descrita", "funcionalidades descritas") if n
             else "Nenhuma funcionalidade descrita")
    perguntas = "nenhuma pergunta em aberto" if estado["arquivo"] else "não se sabe se há pergunta em aberto"
    if abertas:
        perguntas = frases.plural(abertas, "pergunta em aberto", "perguntas em aberto")
    f.par("%s e %s." % (frase, perguntas), cor="destaque")
    if falta:
        f.par(falta)
    for titulo, valor in (("Para onde vai", estado["direcao"]), ("Restrições", estado["restricoes"])):
        if valor:
            f.secao(titulo)
            f.par(valor, 2)
    _perguntas(f, estado["perguntas"])
    f.lista("Suposições em aberto", [(x["id"] + "  ", x["texto"], ()) for x in estado["suposicoes"]])
    f.lista("Funcionalidades", [("• ", "%s (%s)" % (x["titulo"], x["estado"] or "estado não se sabe"),
                                 (x["resumo"], x["arquivo"])) for x in produto["funcionalidades"]])
    f.lista("Regras", [(x["id"] + "  ", x["titulo"], (x["porque"],)) for x in produto["regras"]])
    f.lista("Palavras do projeto", [("• ", "%(termo)s: %(significado)s" % x, ()) for x in produto["glossario"]])
    documentos = []
    for x in produto["documentos"]:
        mudou = (frases.desde(f.ha, x["mudouEm"]) if x["mudouEm"] else "",
                 "por " + x["mudouPor"] if x["mudouPor"] else "")
        partes = (x["titulo"], x["arquivo"], "atualizado " + " ".join(filter(None, mudou)) if any(mudou) else "")
        documentos.append(("• ", " · ".join(y for y in partes if y), ()))
    f.lista("Para ler por inteiro", documentos)


def _ligado(valor):
    return "não se sabe se está ligado" if valor is None else "ligado" if valor else "desligado"


def _ambiente(f, plano):
    a = f.r["ambiente"]
    f.par(frases.ambiente(f.r), cor="destaque")
    f.par("Só mostra a configuração deste projeto.", cor="fraco")
    if a["atencao"]:
        f.secao("Pede atenção")
        for x in a["atencao"]:
            f.par("%s: %s" % (x["onde"], x["texto"]), 2, "! ", cor_marca="aviso")
            if x["fazer"]:
                f.par("O que fazer: " + x["fazer"], 4)
    f.secao("Onde mora")
    for parte, rotulo in frases.PARTES.items():
        f.par("%s: %s" % (rotulo, frases.ONDE[f.r["projeto"]["lugar"][parte]]), 2)

    def de(x):
        return contrato.NOMES_ASSISTENTES.get(x["assistente"], x["assistente"])

    def dono(x, *mais):
        """O que vai entre parênteses depois do nome: o assistente, o que mais se souber e se veio de fora do kit."""
        return " · ".join(y for y in (de(x),) + mais + ("" if x.get("doKit", True) else "deste projeto",) if y)

    blocos = [
        ("Assistentes", ["%s: %s" % (x["nome"], _ligado(x["ligado"])) for x in frases.assistentes(f.r)]),
        ("Modelos", ["%s, papel %s: %s" % (de(x), x["papel"], x["modelo"] or "—") for x in a["modelos"]]),
        ("Agentes", ["%s (%s): %s" % (x["nome"], dono(x, x["modelo"]), x["para"] or "sem descrição")
                     for x in a["agentes"]]),
        ("Travas e avisos", ["%s (%s): %s" % (x["nome"], dono(x, x["tipo"], "" if x["ligado"] else
                             "desligada" if x["tipo"] == "trava" else "desligado"), x["faz"]) for x in a["ganchos"]]),
        ("Permissões", ["%s: libera %d, pergunta %d, barra %d%s" % (
            de(x), x["libera"], x["pergunta"], x["barra"],
            "; protege " + frases.lista(x["protegidos"]) if x["protegidos"] else "") for x in a["permissoes"]]),
        ("Servidores MCP", ["%s (%s): %s %s, %s" % (x["nome"], de(x), x["como"], x["alvo"] or "que não se sabe",
                            _ligado(x["ligado"])) for x in a["mcp"]]),
        ("Skills", ["%s: %s" % (x["nome"], x["para"] or "sem descrição") for x in a["skills"]]),
        ("Extras", ["%s: %s" % (x["nome"], _ligado(x["ligado"])) for x in a["extras"]]),
        ("Ganchos do git", ["%s: %s" % (x["nome"], x["faz"]) for x in a["git"]["ganchos"]]),
        ("Instruções", ["%s: %s" % (x["arquivo"], frases.plural(x["linhas"], "linha", "linhas"))
                        for x in a["instrucoes"]]),
    ]
    for titulo, itens in blocos:
        f.lista(titulo, [("• ", item, ()) for item in itens])
        if titulo == "Ganchos do git":
            f.par(frases.ganchos_do_git(a["git"]), 2 if itens else 0)
    # sem assistente para listar, a primeira frase da tela já disse o que falta
    vazios = [titulo.lower() for titulo, itens in blocos if not itens and titulo != "Assistentes"]
    if vazios:
        f.pular()
        f.par("Nada encontrado de: %s." % ", ".join(vazios).replace("servidores mcp", "servidores MCP"), cor="fraco")
    f.secao("Consumo")
    consumo = a["consumo"]
    if consumo["dias"]:
        f.par(frases.gasto(consumo), 2)
        f.par("Medido em %s. Por dia e nível: %s consumo" % (frases.quando(consumo["medidoEm"]), frases.COMANDO), 2,
              cor="fraco")
    else:
        f.par(consumo["comoMedir"] or "Ainda não há medida.", 2)


def _consumo(f, plano):
    consumo = f.r["ambiente"]["consumo"]
    dias = consumo["dias"]
    if not dias:
        f.par(consumo["comoMedir"] or "Ainda não há medida.", cor="destaque")
        return
    f.par(frases.gasto(consumo), cor="destaque")
    f.pular()
    forma = "  %-7s" + "%10s" * (len(frases.NIVEIS) + 1)
    f.linhas.append(f.tinta(forma % (("Dia",) + tuple(r for _, r in frases.NIVEIS) + ("Total",)), "fraco"))
    somas = {n: sum(d[n] for d in dias) for n, _ in frases.NIVEIS}
    for rotulo, d in [(frases.dia(d["dia"]), d) for d in dias] + [("Total", somas)]:
        valores = [d[n] for n, _ in frases.NIVEIS]
        f.linhas.append(forma % ((rotulo,) + tuple(map(frases.valor, valores + [sum(valores)]))))
    f.pular()
    f.par("Medido em %s, em %s, por nível de modelo." % (frases.quando(consumo["medidoEm"]), consumo["unidade"]),
          cor="fraco")


DESENHOS = {
    "agora": ("Agora", _agora), "planos": ("Planos", _planos), "plano": ("Plano", _plano),
    "frentes": ("Frentes", _frentes), "mensagens": ("Mensagens", _mensagens), "tempo": ("Linha do tempo", _tempo),
    "produto": ("Produto", _produto), "ambiente": ("Ambiente", _ambiente), "consumo": ("Consumo", _consumo),
}
TELAS = tuple(DESENHOS)


def _rodape(f):
    """O que não deu para ler, de onde se leu, quando, e a última ida ao servidor."""
    r = f.r
    if r["limites"]:
        f.secao("Não deu para ler")
        for onde, motivo, lugares in frases.nao_leu(r["limites"]):
            f.par("%s: %s" % (onde, motivo), 2, "! ", cor_marca="aviso")
            for lugar in lugares if len(lugares) > 1 else ():
                f.par(lugar, 6, cor="fraco")
    f.pular()
    for linha in frases.rodape(r):
        f.par(linha, cor="fraco")


def tela(nome, retrato, largura=80, cor=False, plano=""):
    """O texto de uma tela do Retrato, em até `largura` colunas (entre 60 e 120)."""
    if nome not in DESENHOS:
        raise ValueError("Não há a tela “%s”. As telas são: %s." % (inerte.limpo(nome), frases.lista(TELAS)))
    r = cartoes.como_se_mostra(_limpo(retrato))
    escolhido = next((p for p in r["planos"] if p["id"] == inerte.limpo(plano)), None)
    if plano and escolhido is None:
        raise ValueError("Não há o plano “%s” neste projeto. Para ver os que há: %s planos"
                         % (inerte.limpo(plano), frases.COMANDO))
    f = _Folha(r, max(MINIMA, min(MAXIMA, largura)), cor)
    titulo, desenhar = DESENHOS[nome]
    f.par(" · ".join(x for x in (r["projeto"]["nome"], titulo) if x), cor="acento")
    f.pular()
    if nome in ("planos", "plano", "frentes", "mensagens") and not r["planos"]:
        f.par("Ainda não há plano neste projeto.", cor="destaque")
    else:
        desenhar(f, escolhido)
    _rodape(f)
    return "\n".join(f.linhas).rstrip("\n")
