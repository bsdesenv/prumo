"""O fim da instalação: o que foi feito, o que falta ao dev e a frase para colar no agente.

Um código só imprime o fim, no terminal e em pipe. São três blocos, nesta ordem: uma linha do que foi
feito (com a contagem do que o agente faz e, em duas linhas, onde está a lista inteira), o "Falta você"
(só os passos do dev, numerados, cada um com o comando em linha própria) e a frase de passagem para o
agente. Fecha com o rodapé do kit, numa linha só.

No terminal o texto anda no fio e leva cor e o tempo; em pipe sai o mesmo texto, sem o fio, sem cor e sem
o tempo. O que o dev faz e o que o agente faz vêm separados por instalador/passos.py (função pura); aqui
só se imprime.
"""
from instalador import passos, problemas, ui

AGENTE_TITULO = "O agente termina lendo o seu projeto:"
LISTA_INTEIRA = "A lista inteira, sem escrever nada:"
NADA_FALTA = "Não falta nada para você: o resto é do agente."
FALTA_VOCE = "Falta você"
RECOMENDADO = "Para responder tudo com o padrão, rode de novo com --recomendado:"
# Os passos que existem porque o dev não respondeu à pergunta: o --recomendado os responde.
SEM_RESPOSTA = (passos.T_ONDE_FICA, passos.T_LIGAR_TRAVA)


def texto_frase(kit):
    """A frase de passagem. Pelo clone, com o caminho do kit. Pelo npm, com o comando que acha o kit,
    que vale mesmo depois de o npm limpar o cache onde o npx o pôs."""
    base = "Continue a instalação do ambiente de IA. "
    if problemas.CLONE:
        return base + "O kit está em " + kit
    return base + "O kit: " + problemas.NPX + " caminho"


def frase(kit):
    """A passagem para o agente, em destaque."""
    print(ui.destaque("Próximo passo — cole no agente:"))
    print("  " + ui.acento(texto_frase(kit)))


def aplicadas_do_kit(atualizar):
    """Quantos arquivos o atualizar aplicou, do resultado que o main dele preenche."""
    return (atualizar or {}).get("aplicadas") or 0


def _feito(resultado, segundos, tela):
    """A linha do que foi feito. O tempo só no terminal."""
    escritos = (sum(1 for t in resultado["feito"] if t.split(" ", 1)[0] in ("copia", "kit.json:"))
                + aplicadas_do_kit(resultado.get("atualizar")))
    if not resultado["feito"] and not aplicadas_do_kit(resultado.get("atualizar")):
        rotulo, valor = "Tudo em dia", "nada foi escrito"
    else:
        rotulo = "Instalado" + ((" em " + ("%.1f s" % segundos).replace(".", ",")) if tela else "")
        valor = ui.plural(escritos, "arquivo") + ", nada sobrescrito" if escritos else "nada sobrescrito"
    return ui.passo_feito(rotulo, valor) if tela else rotulo + "  " + ui.fraco(valor)


def _agente(contagem, runtimes):
    """O que o agente faz, contado por tipo, e a lista inteira: o rótulo numa linha e, na de baixo, o comando
    recuado (como nos passos do "Falta você"). Vazio sem tarefa do agente."""
    itens = [("escreve a spec/ e o " + ("CLAUDE.md" if "claude" in (runtimes or []) else "AGENTS.md"),
              contagem["documentos"], ("documento", "documentos")),
             ("preenche o que só o projeto sabe", contagem["arquivos"], ("arquivo", "arquivos")),
             ("decide os extras que dependem do código", contagem["modulos"], ("módulo", "módulos")),
             ("anota a memória e os preços", contagem["memoria"], ("item", "itens")),
             ("cuida do restante", contagem["resto"], ("tarefa", "tarefas"))]
    itens = [i for i in itens if i[1]]
    if not itens:
        return []
    largura = max(len(i[0]) for i in itens) + 3
    linhas = ["", AGENTE_TITULO]
    linhas += ["  %-*s%s" % (largura, rotulo, ui.fraco(ui.plural(n, *formas))) for rotulo, n, formas in itens]
    linhas.append("  " + LISTA_INTEIRA)
    linhas.append("    " + ui.acento(problemas.comando(problemas.NPX + " instalar --simular")))
    return linhas


def _item(frente, passo, base, col, recuo):
    """Um passo, ou uma letra dele: o título (quebrado na largura), o comando em linha própria e, embaixo,
    as letras, que já trazem "a) " no título. O comando não quebra: é para copiar. frente é o número do
    passo; recuo, as colunas que as linhas seguintes do título andam."""
    quebras = ui.envolver(frente + passo["titulo"], recuo=recuo, largura=max(20, col - base))
    linhas = [" " * base + q for q in quebras]
    fundo = base + recuo + 2
    if passo["comando"]:
        linhas.append(" " * fundo + ui.acento(problemas.comando(passo["comando"])))
    for sub in passo["sub"]:
        linhas += _item("", sub, fundo, col, len("a) "))
    return linhas


def _falta(lista, col):
    """O "Falta você": os passos numerados, ou a linha que diz que nada falta."""
    if not lista:
        return ["", NADA_FALTA]
    linhas = ["", FALTA_VOCE]
    for n, passo in enumerate(lista, 1):
        frente = "%d. " % n
        linhas += _item(frente, passo, 0, col, len(frente))
    if any(p["titulo"] in SEM_RESPOSTA for p in lista):
        linhas += [""] + ui.envolver(RECOMENDADO, largura=col)
        linhas.append("     " + ui.acento(problemas.comando(problemas.NPX + " instalar --recomendado")))
    return linhas


def imprimir_fim(resultado, pendencias, kit, runtimes, segundos, destinos, remoto, tela, com_frase):
    """Imprime o fim. tela: no terminal, com o fio, a cor e o tempo; sem ela, o mesmo texto em pipe.
    com_frase é falso quando o atualizar chama o instalar e fecha ele mesmo."""
    contagem, lista = passos.separar(pendencias, destinos, runtimes, problemas.NPX, remoto)
    col = max(20, ui.largura() - ui.RECUO)
    corpo = _agente(contagem, runtimes) + _falta(lista, col)
    rodape = ui.fraco(ui.PAGINA + " · MIT · " + ui.autor(kit))
    print(_feito(resultado, segundos, tela))
    for linha in corpo:
        print(ui.trilho(linha) if tela else linha)
    if not com_frase:
        print(ui.trilho() if tela else "")
        print(ui.trilho(rodape) if tela else rodape)
        return
    agente = ("o Claude Code ou o OpenCode" if {"claude", "opencode"} <= set(runtimes or [])
              else "o OpenCode" if "opencode" in (runtimes or []) else "o Claude Code")
    chamada = "Abra %s nesta pasta e cole:" % agente
    if tela:
        print(ui.trilho())
        print(ui.peso(ui.destaque(chamada)))
        print(" " * ui.RECUO + ui.acento(texto_frase(kit)))
        print(" " * ui.RECUO + rodape)
    else:
        print("\n" + ui.destaque(chamada))
        print(ui.acento(texto_frase(kit)))
        print(rodape)
