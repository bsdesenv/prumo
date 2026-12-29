"""As telas do painel em Markdown, com os desenhos em SVG: desenhar(retrato) devolve {caminho: texto}.

README.md é a tela Agora; as outras ficam em telas/, e os desenhos, em img/. O menu é o mesmo em todo projeto. Cada
tela responde o que o terminal responde, abre com a resposta e acaba com o que não deu para ler, de onde leu e
quando. Nenhum plano, tarefa ou recado é cortado: o que é longo fica recolhido, e a página grande demais continua em
outra. A tela Ambiente mora em telas_ambiente.py, que recebe a Pagina daqui.
"""
import hashlib
import re
from itertools import groupby

from .. import contrato, frases, terminal
from . import cartoes, grafo, telas_ambiente, tempo, texto

LIMITE = 400000  # o tamanho de uma página, em bytes: passou disto, continua em outra
FATIA = 60000  # o de um pedaço de tabela ou de lista
DESCRICAO = 20000  # o de um texto longo, em letras: o resto fica no arquivo dele
CARTOES = 12  # quantos cartões uma lista mostra antes de ficar só a tabela
MENU = (("README", "Agora"), ("planos", "Planos"), ("frentes", "Frentes"), ("mensagens", "Mensagens"),
        ("linha-do-tempo", "Linha do tempo"), ("produto", "Produto"), ("ambiente", "Ambiente"))
SEM = "—"


class Pagina:
    """Uma tela sendo escrita. `nome` é o do arquivo em telas/, sem .md; "" é o README. `raiz` leva da pasta do
    painel à do projeto."""

    def __init__(self, retrato, arquivos, nome, raiz, menu=""):
        self.r, self.arquivos, self.nome, self.raiz = retrato, arquivos, nome, raiz
        self.base = "../" if nome else ""
        self.partes = []
        atual = menu or nome or "README"
        botoes = [self.imagem(cartoes.botao(rotulo, alvo == atual), alvo) for alvo, rotulo in MENU]
        self.menu = texto.centro(botoes)

    ha = staticmethod(frases.quando)  # o README se lê depois: a data, e não "há 12 min"

    def poe(self, *blocos):
        self.partes.extend(b.strip("\n") for b in blocos if b)

    def tela(self, alvo):
        """O endereço de outra tela, visto desta."""
        if alvo == "README":
            return self.base + "README.md"
        return ("" if self.nome else "telas/") + alvo + ".md"

    def imagem(self, desenho, alvo=""):
        self.arquivos["img/" + desenho.nome] = desenho.svg
        return texto.img(desenho, self.tela(alvo) if alvo else "", self.base)

    def imagens(self, desenhos, alvo=""):
        return texto.centro([self.imagem(d, alvo) for d in desenhos])

    def ligacao(self, alvo, rotulo):
        return "[%s](%s)" % (texto.m(rotulo), self.tela(alvo))

    def arquivo(self, arquivo, rotulo=""):
        """O link de um arquivo do projeto; sem endereço seguro, o texto."""
        dito = texto.m(rotulo) if rotulo else texto.codigo(arquivo) if arquivo else ""
        alvo = texto.endereco("%s%s/%s" % (self.base, self.raiz, arquivo)) if arquivo else ""
        return "[%s](%s)" % (dito, alvo) if alvo else dito

    def recolhido(self, titulo, itens, monta="\n".join):
        """Os itens sob um título que se abre; sem título, à vista. Muitos saem em pedaços, e nenhum some."""
        fatias, tamanho = [[]], 0
        for item in itens:
            n = len("".join(item).encode("utf-8"))
            if fatias[-1] and tamanho + n > FATIA:
                fatias.append([])
                tamanho = 0
            fatias[-1].append(item)
            tamanho += n
        for i, fatia in enumerate(fatias, 1):
            if fatia:
                resto = " (%d de %d)" % (i, len(fatias)) if len(fatias) > 1 else ""
                self.poe(texto.dobra(titulo + resto, monta(fatia)) if titulo else monta(fatia))

    def tabela(self, cabecalho, linhas, titulo=""):
        """As células já vêm em Markdown seguro. Sem linha, não há tabela."""
        self.recolhido(titulo, linhas, lambda fatia: texto.tabela(cabecalho, fatia))

    def longo(self, md, arquivo=""):
        if len(md) <= DESCRICAO:
            return texto.markdown_seguro(md)
        resto = " em " + self.arquivo(arquivo) if arquivo else ""
        return "%s\n\n… o texto continua%s." % (texto.markdown_seguro(md[:DESCRICAO].rsplit("\n", 1)[0]), resto)

    def fechar(self):
        """Grava a tela, em uma página ou em quantas o tamanho pedir."""
        paginas, tamanho = [[]], 0
        for bloco in self.partes:
            n = len(bloco.encode("utf-8"))
            if paginas[-1] and tamanho + n > LIMITE:
                paginas.append([])
                tamanho = 0
            paginas[-1].append(bloco)
            tamanho += n
        nome, pasta = self.nome or "README", "telas/" if self.nome else ""
        nomes = ["%s.md" % nome] + ["%s.parte-%d.md" % (nome, i) for i in range(2, len(paginas) + 1)]
        rodape = _rodape(self.r)
        for i, blocos in enumerate(paginas):
            antes = [self.menu]
            if i:
                antes.append("Parte %d de %d. [Voltar ao começo](%s)" % (i + 1, len(paginas), nomes[0]))
                blocos = antes + blocos
            elif not self.nome:  # o README abre com o cabeçalho, e o menu vem depois
                blocos = blocos[:1] + antes + blocos[1:]
            else:
                blocos = antes + blocos
            if i + 1 < len(paginas):
                blocos.append("**[Continua na parte %d](%s)**" % (i + 2, nomes[i + 1]))
            self.arquivos[pasta + nomes[i]] = "\n\n".join(blocos + [rodape]) + "\n"


def _nao_leu(limites):
    """O mesmo motivo em vários lugares é uma linha só, com a lista deles recolhida."""
    por_motivo = {}
    for x in limites:
        por_motivo.setdefault(x["texto"], []).append(x["onde"])
    linhas = ["- **%s:** %s" % (texto.m(ondes[0]) if len(ondes) == 1 else "Em %d lugares" % len(ondes), texto.m(motivo))
              for motivo, ondes in por_motivo.items()]
    varios = [(motivo, ondes) for motivo, ondes in por_motivo.items() if len(ondes) > 1]
    onde = "\n".join("%s:\n\n%s\n" % (texto.m(motivo), "\n".join("- " + texto.m(o) for o in ondes))
                     for motivo, ondes in varios)
    blocos = ["\n".join(linhas)] + ([texto.dobra("Em que lugares", onde).strip("\n")] if onde else [])
    return ["## Não deu para ler", "", "\n\n".join(blocos), ""] if limites else []


def _rodape(r):
    """O que não deu para ler, de onde se leu, quando, e a última ida ao servidor."""
    projeto, linhas = r["projeto"], _nao_leu(r["limites"])
    lido, onde = frases.quando(r["lidoEm"]), projeto["lugar"]["planos"]
    partes = ["Lido em " + lido if lido else "Não se sabe quando foi lido",
              "branch " + texto.m(projeto["branch"]) if projeto["branch"] else "",
              "planos " + terminal.ONDE[onde] if onde else ""]
    busca = "Sem servidor: só aparece o que há neste computador."
    if projeto["servidor"]:
        busca = ("Última busca no servidor: %s." % frases.quando(projeto["buscadoEm"]) if projeto["buscadoEm"]
                 else "Ainda não houve busca no servidor: só aparece o que já está neste computador.")
    notas = [" · ".join(x for x in partes if x) + ".",
             "Os planos foram lidos da pasta principal do projeto." if projeto["outraPasta"] else "", busca,
             "Dados de exemplo." if r["exemplo"] else "",
             "Gerado pelo prumo: não edite, a próxima leitura escreve por cima."]
    return "\n".join(linhas + ["---", "", "<sub>%s</sub>" % "<br>".join(x for x in notas if x)])


def _pagina_do_plano(plano):
    """O nome do arquivo da tela de um plano, só com o que todo sistema aceita."""
    limpo = re.sub("[^A-Za-z0-9._-]", "-", plano["id"])[:80]
    if limpo != plano["id"]:
        limpo += "-" + hashlib.sha256(plano["id"].encode("utf-8", "replace")).hexdigest()[:6]
    return "plano-" + limpo


def _feitas(plano):
    """Quantas tarefas estão prontas; sem estado em nenhuma, só quantas há."""
    return cartoes._conta(plano["tarefas"])[1] if plano["tarefas"] else "sem tarefa que se leia"


def _titulo(plano):
    return plano["titulo"] or plano["id"]


def _por_etapa(plano):
    etapa = cartoes.etapas_de(plano)
    return sorted(plano["tarefas"], key=lambda t: (etapa[t["id"]], t["id"]))


def _quando_foi(tarefa):
    """"pronta 16 dez, 10:55", com a marca quando a hora é o registro desta máquina."""
    verbo, campo = {"concluida": ("pronta", "fim"), "andamento": ("começou", "inicio"),
                    "parada": ("parou", "fim")}.get(tarefa["estado"], ("", ""))
    if not campo or not tarefa[campo]:
        return SEM
    return _marcada("%s %s" % (verbo, frases.quando(tarefa[campo])), tarefa[campo + "Fonte"])


def _marcada(dito, fonte):
    return dito + " (anotado nesta máquina)" if fonte == "maquina" else dito


def _estado(tarefa):
    """Numa linha só, também em coluna estreita."""
    marca, _, dito = terminal.ESTADOS[tarefa["estado"]]
    return ("%s %s" % (marca, dito)).replace(" ", "&nbsp;")


def _quem(plano, tarefa):
    if tarefa["estado"] == "concluida":
        return texto.m(tarefa["quem"]) or SEM
    return texto.m(contrato.nome_da_faixa(contrato.faixa_da_tarefa(plano, tarefa)))


def _o_que_e(pag, plano, t):
    """O título da tarefa e, embaixo, o que o plano e o agente dizem dela."""
    sinal = next((a for a in pag.r["agora"] if (a["plano"], a["tarefa"]) == (plano["id"], t["id"])), None)
    notas = [", ".join(terminal._sinal(pag, sinal)) if sinal and t["estado"] != "concluida" else "",
             "parou porque: " + t["motivoParada"] if t["estado"] == "parada" and t["motivoParada"] else "",
             "depende de " + frases.lista(t["depende"]) if t["depende"] else "",
             "prova: " + t["prova"] if t["prova"] else "",
             "resultado: " + t["resultado"] if t["resultado"] else "",
             "critérios: " + ", ".join(t["criterios"]) if t["criterios"] else "",
             "commits: " + ", ".join(c[:7] for c in t["commits"]) if t["commits"] else ""]
    linhas = ["%s <strong>%s</strong>" % (texto.codigo(t["id"]), texto.m(t["titulo"]))]
    linhas += [texto.m(n) for n in notas if n]
    if t["verifica"]:
        linhas.append("como se confere: " + texto.codigo(t["verifica"]))
    return "<br>".join(linhas)


def _tabela_de_tarefas(pag, plano, titulo=""):
    """Duas colunas: com uma só para o número da tarefa, ele se parte ao meio."""
    linhas = []
    for t in _por_etapa(plano):
        quando = _quando_foi(t)
        estado = [_estado(t), _quem(plano, t), quando if quando != SEM else ""]
        linhas.append([_o_que_e(pag, plano, t), "<br>".join(x for x in estado if x)])
    pag.tabela(["Tarefa", "Estado e quem"], linhas, titulo)


def _acontecimentos(pag, itens, titulo="", so_hora=False):
    def quando(a):
        dito = frases.quando(a["quando"])
        return (dito.partition(", ")[2] if so_hora else dito) or SEM

    pag.tabela(["Hora" if so_hora else "Quando", "Quem", "O que aconteceu"],
               [[_marcada(quando(a), a["fonte"]), texto.m(a["pessoa"]) or "não se sabe quem",
                 texto.m(frases.acontecimento(a))] for a in itens], titulo)


def _desenho_do_tempo(pag, dias, alvo=""):
    """A linha do tempo desenhada; sem nada com hora, a frase que diz o porquê no lugar do desenho."""
    largo, legenda = tempo.desenhar(pag.r, cartoes.CHEIO, dias)
    if not largo:
        pag.poe("Sem desenho: %s." % (
            "não houve nada com hora nos últimos %d dias" % dias if dias and pag.r["acontecimentos"]
            else "nenhuma tarefa nem commit tem a hora anotada ainda"))
        return False
    estreito, _ = tempo.desenhar(pag.r, grafo.ESTREITO, dias, colunas=2)
    pag.poe(pag.imagens([largo], alvo))
    if estreito:
        pag.poe(texto.dobra("No celular: os últimos dias", pag.imagens([estreito], alvo)))
    pag.poe("<sub>%s</sub>" % legenda)
    return True


def _grafo(pag, plano, alvo=""):
    desenhos = grafo.etapas(plano)
    if desenhos:
        pag.poe("Cada coluna é uma etapa, e a seta vai da tarefa à que depende dela.", pag.imagens(desenhos[:1], alvo),
                texto.dobra("No celular: o grafo em pé", pag.imagens(desenhos[1:], alvo)))


def _cartoes_de_planos(pag, planos):
    pag.poe(texto.centro([pag.imagem(cartoes.plano_na_lista(p), _pagina_do_plano(p)) for p in planos[:CARTOES]]))


def _alvo_da_espera(r, item):
    if item["mensagem"]:
        return "mensagens"
    plano = next((p for p in r["planos"] if p["id"] == item["plano"]), None)
    return _pagina_do_plano(plano) if plano else "produto"


def _quem_espera(pag):
    espera = pag.r["espera"]
    if not espera:
        if pag.r["planos"]:
            pag.poe("## Quem espera por quem", "Nada espera por ninguém.")
        return
    pag.poe("## Quem espera por quem",
            texto.centro([pag.imagem(cartoes.espera(e), _alvo_da_espera(pag.r, e)) for e in espera[:CARTOES]]))
    frases_prontas = []
    for e in espera:
        partes = ["**%s**" % texto.m(frases.espera(e)), texto.m(e["texto"]), pag.arquivo(e["arquivo"]),
                  texto.cerca(e["dizer"]) if e["dizer"] else ""]
        frases_prontas.append("\n\n".join(x for x in partes if x) + "\n")
    pag.recolhido("Por extenso, com a frase para copiar e dizer ao assistente", frases_prontas)


def _agora(pag):
    r = pag.r
    plano = cartoes.atual(r)
    pag.poe(pag.imagens([cartoes.cabecalho(r)], _pagina_do_plano(plano) if plano else "planos"))
    pag.poe(pag.imagens(cartoes.numeros(r)))
    pag.poe(*[texto.m(frases.longe(x)) for x in r["longe"]])
    _quem_espera(pag)
    if plano:
        pag.poe("## %s agora" % texto.m(contrato.nome_da_faixa(plano["frentes"][0]))
                if len(plano["frentes"]) == 1 else "## As frentes agora")
        pag.poe(pag.imagens(cartoes.faixas(plano, r), "frentes"))
        pag.poe("## O plano %s" % ("em execução" if plano["estado"] == "em execução" else "aprovado"),
                "**%s** · %s" % (pag.ligacao(_pagina_do_plano(plano), _titulo(plano)), _feitas(plano)))
        _grafo(pag, plano, _pagina_do_plano(plano))
        _tabela_de_tarefas(pag, plano, "As tarefas deste plano")
        andando = {a["plano"] for a in r["agora"]}
        outros = [p for p in terminal._abertos(pag)
                  if p is not plano and (p["estado"] == "em execução" or p["id"] in andando)]
        if outros:
            pag.poe("## Também em andamento")
            _cartoes_de_planos(pag, outros)
            pag.poe(" · ".join(pag.ligacao(_pagina_do_plano(p), _titulo(p)) for p in outros))
    if r["acontecimentos"]:
        pag.poe("## Últimos 7 dias")
        desenhou = _desenho_do_tempo(pag, 7, "linha-do-tempo")
        _acontecimentos(pag, r["acontecimentos"][:6], "Os últimos acontecimentos, por extenso" if desenhou else "")
    recentes = sorted(_em_aberto(pag), key=lambda v: v["quando"], reverse=True)[:4]
    if recentes:
        pag.poe("## Últimos recados", texto.centro([pag.imagem(cartoes.mensagem(v), "mensagens") for v in recentes]),
                pag.ligacao("mensagens", "Todos os recados, por extenso"))


def _mes(plano):
    dia = plano["data"] or plano["atividade"]
    return "%s de %s" % (frases.MESES[int(dia[5:7]) - 1], dia[:4]) if dia else "sem data"


def _linha_de_plano(pag, p):
    estados = [t["estado"] for t in p["tarefas"]]
    contas = [_feitas(p)] + [frases.plural(estados.count(e), um, varios) for e, um, varios in terminal.CONTADOS
                             if e and e in estados]
    nome = pag.ligacao(_pagina_do_plano(p), _titulo(p))
    if p["data"]:
        nome += "<br>aberto em " + frases.dia(p["data"])
    return [nome, texto.m(p["estado"] or p["estadoTexto"]) or SEM, "<br>".join(contas),
            frases.quando(p["atividade"]) or SEM, texto.m(cartoes.curto(p["resumo"], 1600, 13)) or SEM]


def _planos(pag):
    r = pag.r
    abertos = terminal._abertos(pag)
    fechados = sorted((p for p in r["planos"] if p not in abertos), key=lambda p: p["data"] or p["atividade"],
                      reverse=True)
    pag.poe("# Planos")
    if not r["planos"]:
        pag.poe("Ainda não há plano neste projeto." if r["projeto"]["lugar"]["planos"]
                else "Nenhum plano foi achado neste projeto.")
        return
    quantos = frases.plural(len(abertos), "plano aberto", "planos abertos") if abertos else "Nenhum plano aberto"
    pag.poe("%s e %s no histórico." % (quantos, len(fechados) or "nenhum"))
    cabecalho = ["Plano", "Estado", "Tarefas", "Último movimento", "Resumo"]
    if abertos:
        pag.poe("## Abertos")
        _cartoes_de_planos(pag, abertos)
        pag.tabela(cabecalho, [_linha_de_plano(pag, p) for p in abertos])
    if fechados:
        pag.poe("## Histórico")
        for mes, planos in groupby(fechados, _mes):
            planos = list(planos)
            pag.tabela(cabecalho, [_linha_de_plano(pag, p) for p in planos],
                       "%s: %s" % (mes, frases.plural(len(planos), "plano", "planos")))


def _um_plano(pag, p):
    pag.poe("# " + texto.m(_titulo(p)))
    escrito = "tem um estado que não se conhece: “%s”" % p["estadoTexto"] if p["estadoTexto"] else "não diz o estado"
    pag.poe(texto.m("O plano %s: %s." % (terminal.SITUACAO.get(p["estado"]) or escrito, _feitas(p))),
            texto.m(p["resumo"]), "**Pode sair:** " + texto.m(p["podeSair"]) if p["podeSair"] else "",
            "No arquivo: " + pag.arquivo(p["arquivo"]) if p["arquivo"] else "")
    faixas = [" · ".join(x for x in (contrato.nome_da_faixa(f), contrato.rotulo_da_faixa(f)) if x)
              for f in p["frentes"]]
    pag.poe("**Quem conduz:** " + texto.m(faixas[0]) if len(faixas) == 1
            else "**Quem conduz:**\n\n" + "\n".join("- " + texto.m(f) for f in faixas))
    if p["tarefas"]:
        _grafo(pag, p)
        pag.poe("## Tarefas")
        _tabela_de_tarefas(pag, p)
    else:
        pag.poe("Este plano não traz tarefas que se leiam.")
    if p["historias"]:
        pag.poe("## Histórias e critérios")
    for historia in p["historias"]:
        criterios = historia["criterios"]
        provados = sum(c["provado"] for c in criterios)
        linhas = ["- %s %s %s%s" % ("✓" if c["provado"] else "○", texto.codigo(c["id"]), texto.m(c["titulo"]),
                                    " — " + texto.m(c["texto"]) if c["texto"] else "") for c in criterios]
        pag.recolhido("%s · %s (%d de %d provados)" % (historia["id"], historia["titulo"], provados, len(criterios)),
                      linhas)
    abertas = [q for q in p["perguntas"] if q["aberta"]]
    if abertas:
        pag.poe("## Perguntas em aberto")
        _perguntas(pag, abertas)
    pag.recolhido("Decisões (%d)" % len(p["decisoes"]),
                  ["**%s** %s\n\n%s\n" % (texto.m(d["id"]), texto.m(d["titulo"]), pag.longo(d["texto"], p["arquivo"]))
                   for d in p["decisoes"]])
    for secao in p["secoes"]:
        pag.poe(texto.dobra(secao["titulo"] or "Sem título", pag.longo(secao["md"], p["arquivo"])))


def _perguntas(pag, perguntas):
    pag.tabela(["Nº", "Pergunta", "Desde"],
               [[texto.codigo(q["id"]), texto.m(q["texto"]), frases.quando(q["desde"]) or SEM] for q in perguntas])


def _frentes(pag):
    r, abertos = pag.r, terminal._abertos(pag)
    faixas = [f for p in abertos for f in p["frentes"]]
    dividido = any(len(p["frentes"]) > 1 for p in abertos)
    pag.poe("# Frentes" if dividido else "# Quem conduz")
    if not abertos:
        pag.poe("Nenhum plano aberto: ninguém tem tarefa a conduzir.")
        return
    nomes = list(dict.fromkeys(contrato.nome_da_faixa(f) for f in faixas if f["pessoa"] or f["n"] is not None))
    onde = "o plano aberto" if len(abertos) == 1 else "os planos abertos"
    pag.poe(texto.m("%s %s %s." % (frases.lista(nomes), "conduz" if len(nomes) == 1 else "conduzem", onde)) if nomes
            else "Não se sabe o nome de quem conduz %s." % onde)
    for p in abertos:
        pag.poe("## " + texto.m(_titulo(p)),
                "%s · %s" % (texto.m(p["estado"]), pag.ligacao(_pagina_do_plano(p), "abrir o plano")),
                pag.imagens(cartoes.faixas(p, r), _pagina_do_plano(p)))
        for faixa in p["frentes"]:
            _uma_faixa(pag, p, faixa)


def _uma_faixa(pag, p, faixa):
    tarefas = [t for t in _por_etapa(p) if t["frente"] == faixa["n"]]
    uma = len(p["frentes"]) == 1
    nome = " · ".join(x for x in (contrato.nome_da_faixa(faixa), contrato.rotulo_da_faixa(faixa)) if x)
    if not uma:
        pag.poe("### " + texto.m(nome))
    pag.poe(*[texto.m(frases.longe(x)) for x in pag.r["longe"]
              if x["plano"] == p["id"] and x["frente"] == faixa["n"]])
    pag.poe(texto.m(faixa["orientacao"]))
    pag.tabela(["Tarefa", "O que é", "Estado"],
               [[texto.codigo(t["id"]), texto.m(t["titulo"]), _estado(t)] for t in tarefas])
    por_id = {t["id"]: t for t in p["tarefas"]}
    esperas = ["- %s só começa depois de %s, %s" % (texto.codigo(t["id"]), texto.codigo(d),
                                                   texto.m(por_id[d]["titulo"]))
               for t in tarefas if t["estado"] != "concluida" for d in t["depende"]
               if d in por_id and por_id[d]["frente"] != faixa["n"] and por_id[d]["estado"] != "concluida"]
    if esperas:
        pag.poe("**Espera de outra frente**", "\n".join(esperas))
    arquivos = list(dict.fromkeys(a for t in tarefas for a in t["escreve"]))
    de_quem = "" if uma else " de " + contrato.nome_da_faixa(faixa)
    pag.recolhido("Arquivos%s (%d)" % (de_quem, len(arquivos)), ["- " + texto.codigo(a) for a in arquivos])
    commits = [a for a in pag.r["acontecimentos"]
               if a["tipo"] == "commit" and a["plano"] == p["id"] and a["frente"] == faixa["n"]]
    pag.tabela(["Commit", "Quem", "Mensagem", "Quando"],
               [[texto.codigo(a["ref"][:7]), texto.m(a["pessoa"]) or SEM, texto.m(a["texto"]),
                 _marcada(frases.quando(a["quando"]) or SEM, a["fonte"])] for a in commits],
               "Commits%s (%d)" % (de_quem, len(commits)))


def _em_aberto(pag):
    """Os recados dos planos abertos: o de um plano que acabou é histórico, e não espera por ninguém."""
    fechados = {p["id"] for p in pag.r["planos"]} - {p["id"] for p in terminal._abertos(pag)}
    return [v for v in pag.r["mensagens"] if v["plano"] not in fechados]


def _para(recado):
    return "todas as frentes" if recado["para"] == "todas" else recado["para"] or "não se sabe quem"


def _mensagens(pag):
    r = pag.r
    pag.poe("# Mensagens")
    vivos = _em_aberto(pag)
    if not vivos:
        dividido = any(len(p["frentes"]) > 1 for p in terminal._abertos(pag))
        pag.poe("Nenhum recado até agora." if dividido
                else "Não há com quem trocar recados: nenhum plano aberto é dividido entre pessoas.")
    else:
        vivos.sort(key=lambda v: (v["estado"] == "sem resposta", v["quando"]), reverse=True)
        sem = sum(v["estado"] == "sem resposta" for v in vivos)
        pag.poe("%s, %s sem resposta." % (frases.plural(len(vivos), "recado", "recados"), sem or "nenhum"),
                "Para responder, diga ao assistente o número do recado." if sem else "",
                texto.centro([pag.imagem(cartoes.mensagem(v)) for v in vivos[:CARTOES]]))
        _por_extenso(pag, vivos, "Por extenso: ")
    antigos = sorted((v for v in r["mensagens"] if v not in vivos), key=lambda v: v["quando"], reverse=True)
    if antigos:
        pag.poe("## Nos planos que já fecharam",
                frases.plural(len(antigos), "recado guardado.", "recados guardados."))
        _por_extenso(pag, antigos)


def _por_extenso(pag, recados, antes=""):
    titulos = {p["id"]: _titulo(p) for p in pag.r["planos"]}
    for plano in dict.fromkeys(v["plano"] for v in recados):
        linhas = [_linha_de_recado(v) for v in recados if v["plano"] == plano]
        pag.tabela(["Recado", "O que diz"], linhas, "%s%s (%d)" % (antes, titulos.get(plano, "sem plano"), len(linhas)))


def _linha_de_recado(v):
    quem = "%s <strong>%s</strong> para %s" % (texto.codigo(v["id"]), texto.m(v["de"]) or SEM, texto.m(_para(v)))
    dito = [texto.m(v["texto"])]
    dito += ["↳ <strong>%s</strong>, %s: %s" % (texto.m(x["de"]) or SEM, frases.quando(x["quando"]) or "sem hora",
                                                texto.m(x["texto"])) for x in v["respostas"]]
    return ["<br>".join([quem, frases.quando(v["quando"]) or "sem hora anotada", v["estado"]]), "<br>".join(dito)]


def _linha_do_tempo(pag):
    itens = pag.r["acontecimentos"]
    pag.poe("# Linha do tempo")
    if not itens:
        pag.poe("Ainda não há acontecimento para mostrar.")
        return
    ultimo = "; o último foi em " + frases.quando(itens[0]["quando"]) if itens[0]["quando"] else ""
    pag.poe("%s%s." % (frases.plural(len(itens), "acontecimento", "acontecimentos"), ultimo))
    _desenho_do_tempo(pag, 0)
    for i, (dia, do_dia) in enumerate(groupby(itens, lambda x: x["quando"][:10])):
        do_dia = list(do_dia)
        titulo = "%s (%s)" % (frases.dia(dia) or "Sem data",
                              frases.plural(len(do_dia), "acontecimento", "acontecimentos"))
        if not i:
            pag.poe("## " + titulo)
        _acontecimentos(pag, do_dia, titulo if i else "", so_hora=True)


def _produto(pag):
    produto = pag.r["produto"]
    estado = produto["estado"]
    pag.poe("# Produto")
    if not (estado["arquivo"] or any(produto[k] for k in ("documentos", "regras", "funcionalidades", "glossario"))):
        pag.poe("Não há spec que se leia neste projeto.")
        return
    documentos = {d["id"]: d["arquivo"] for d in produto["documentos"]}
    abertas = [q for q in estado["perguntas"] if q["aberta"]]
    n = len(produto["funcionalidades"])
    descritas = (frases.plural(n, "funcionalidade descrita", "funcionalidades descritas") if n
                 else "Nenhuma funcionalidade descrita")
    perguntas = "nenhuma pergunta em aberto" if estado["arquivo"] else "não se sabe se há pergunta em aberto"
    if abertas:
        perguntas = frases.plural(len(abertas), "pergunta em aberto", "perguntas em aberto")
    pag.poe("%s e %s." % (descritas, perguntas))
    for titulo, valor in (("Para onde vai", estado["direcao"]), ("Restrições", estado["restricoes"])):
        if valor:
            pag.poe("## " + titulo, pag.longo(valor, estado["arquivo"]))
    if abertas:
        pag.poe("## Perguntas em aberto")
        _perguntas(pag, abertas)
    if estado["suposicoes"]:
        pag.poe("## Suposições em aberto",
                "\n".join("- %s %s" % (texto.codigo(x["id"]), texto.m(x["texto"])) for x in estado["suposicoes"]))
    if estado["arquivo"]:
        pag.poe("O estado do projeto está em %s." % pag.arquivo(estado["arquivo"]))
    if produto["funcionalidades"]:
        pag.poe("## Funcionalidades")
        pag.tabela(["Funcionalidade", "Estado", "O que faz"],
                   [[pag.arquivo(x["arquivo"], x["titulo"]), texto.m(x["estado"]) or "não se sabe",
                     texto.m(x["resumo"]) or SEM] for x in produto["funcionalidades"]])
    if produto["regras"]:
        regras = documentos.get("regras", "")
        pag.poe("## Regras", "Todas em %s." % pag.arquivo(regras) if regras else "")
        pag.tabela(["Regra", "Por quê"],
                   [["%s<br>%s" % (texto.codigo(x["id"]), pag.arquivo(regras, x["titulo"])),
                     texto.m(x["porque"]) or SEM]
                    for x in produto["regras"]])
    if produto["glossario"]:
        pag.poe("## Palavras do projeto")
        glossario = documentos.get("glossario", "")
        pag.tabela(["Termo", "O que quer dizer"],
                   [["<strong>%s</strong>" % texto.m(x["termo"]), texto.m(x["significado"])]
                    for x in produto["glossario"]],
                   frases.plural(len(produto["glossario"]), "palavra", "palavras"))
        pag.poe("No arquivo: " + pag.arquivo(glossario) if glossario else "")
    if produto["documentos"]:
        pag.poe("## Para ler por inteiro")
    for d in produto["documentos"]:
        mudou = " ".join(filter(None, ("em " + frases.quando(d["mudouEm"]) if d["mudouEm"] else "",
                                       "por " + d["mudouPor"] if d["mudouPor"] else "")))
        meta = " · ".join(x for x in (pag.arquivo(d["arquivo"]), "atualizado " + texto.m(mudou) if mudou else "") if x)
        pag.poe(texto.dobra(d["titulo"] or d["id"], "%s\n\n%s" % (meta, pag.longo(d["md"], d["arquivo"]))))


def desenhar(retrato, raiz="../../.."):
    """{caminho: texto} de todas as telas e desenhos. `raiz` é o caminho da pasta do painel até a do projeto, para os
    links dos arquivos dele: o padrão é o de <projeto>/.git/prumo/painel."""
    r = dict(retrato, planos=[cartoes.ao_vivo(p, retrato) for p in retrato["planos"]])
    arquivos = {}
    telas = (("", _agora), ("planos", _planos), ("frentes", _frentes), ("mensagens", _mensagens),
             ("linha-do-tempo", _linha_do_tempo), ("produto", _produto), ("ambiente", telas_ambiente.escrever))
    for nome, escrever in telas:
        pag = Pagina(r, arquivos, nome, raiz)
        escrever(pag)
        pag.fechar()
    for p in r["planos"]:
        pag = Pagina(r, arquivos, _pagina_do_plano(p), raiz, menu="planos")
        _um_plano(pag, p)
        pag.fechar()
    return arquivos
