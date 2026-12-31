"""O fim da instalação: o que foi feito, o que falta ao dev e a frase para colar no agente.

Um código só imprime o fim, no terminal e em pipe. São três blocos, nesta ordem: uma linha do que foi
feito (com a contagem do que o agente faz e, em duas linhas, onde está a lista inteira), o "Falta você"
(só os passos do dev, numerados, cada um com o comando em linha própria) e a frase de passagem para o
agente. Fecha com o rodapé do kit, numa linha só.

No terminal o texto anda no fio e leva cor e o tempo; em pipe sai o mesmo texto, sem o fio, sem cor e sem
o tempo. O que o dev faz e o que o agente faz vêm separados por instalador/passos.py (função pura); aqui
só se imprime. A frase de passagem para o agente, do instalar, do --simular e do atualizar, é montada aqui, e
só sai quando o assistente tem como atendê-la (a função passagem).

Quem termina de instalar lê também, uma vez, como ver o painel, ou por que ele não foi atualizado.
"""
import os

from instalador import assistentes, atalho, com_painel, passos, problemas, ui

AGENTE_TITULO = "O agente termina lendo o seu projeto:"
LISTA_INTEIRA = "A lista inteira, sem escrever nada:"
NADA_FALTA = "Não falta nada para você: o resto é do agente."
FALTA_VOCE = "Falta você"
NA_EQUIPE = "Ambiente da equipe no projeto"
RECOMENDADO = "Para responder tudo com o padrão, rode de novo com --recomendado:"
# Os passos que existem porque o dev não respondeu à pergunta: o --recomendado os responde.
SEM_RESPOSTA = (passos.T_ONDE_FICA, passos.T_LIGAR_TRAVA)

# A instrução que o instalar deixa no projeto, e o que sai no lugar da frase quando ela falta.
SKILL = os.path.join(".claude", "skills", "prumo", "SKILL.md")
SEM_INSTRUCAO = "Antes de o assistente continuar, instale o prumo. Rode na pasta do projeto:"
PELO_ICONE = "No editor, abra uma conversa nova pelo ícone do Claude Code e escreva:"


def escolhidos(runtimes):
    """Os assistentes escolhidos, na ordem de sempre; sem escolha, os dois."""
    return [r for r in ("claude", "opencode") if r in (runtimes or ())] or ["claude", "opencode"]


def sem_assistente(runtimes):
    """Nenhum dos escolhidos está nesta máquina."""
    return not set(assistentes.na_maquina()) & set(escolhidos(runtimes))


def texto_frase(kit, operacao="instalação", completa=False):
    """A frase de passagem. A curta diz que é do prumo e basta para o assistente, que tem a skill no projeto.
    A completa, para quem não tem nenhum dos assistentes escolhidos, aponta a skill que o instalador deixou no
    projeto. Pelo clone o caminho do kit segue a curta, porque é de cada máquina e não fica gravado no projeto."""
    curta = "continue a %s do prumo" % operacao
    if problemas.CLONE:
        return curta + ". O kit está em " + kit
    if completa:
        return "Continue a %s do prumo: leia .claude/skills/prumo/SKILL.md e siga." % operacao
    return curta


def tem_instrucao(proj):
    """O assistente tem como atender a frase: pelo clone ela leva a pasta do kit; senão, ele precisa da skill no
    projeto."""
    return problemas.CLONE or os.path.isfile(os.path.join(proj, SKILL))


def passagem(proj, chamada, kit, tela, operacao="instalação", completa=False):
    """(a chamada, a linha de baixo): a chamada recebida e a frase para colar ou, sem a instrução no projeto, o
    que fazer antes. Ali, no terminal o comando fica na linha dele; em pipe é uma linha só, sem chamada."""
    if tem_instrucao(proj):
        return chamada, texto_frase(kit, operacao, completa)
    comando = problemas.comando(problemas.NPX + " instalar")
    return (SEM_INSTRUCAO, comando) if tela else (None, SEM_INSTRUCAO + " " + comando)


def imprimir_passagem(chamada, texto):
    """No terminal: a chamada no peso, quebrada na largura, e embaixo o que colar ou rodar."""
    primeira, *resto = ui.envolver(chamada, largura=max(20, ui.largura() - ui.RECUO))
    print(ui.peso(ui.destaque(primeira)))
    for linha in resto:
        print(" " * ui.RECUO + ui.destaque(linha))
    print(" " * ui.RECUO + ui.acento(texto))


def frase(proj, kit):
    """A passagem para o agente, em destaque."""
    chamada, texto = passagem(proj, "Próximo passo — cole no agente:", kit, False)
    if chamada:
        print(ui.destaque(chamada))
    print("  " + ui.acento(texto))


def aplicadas_do_kit(atualizar):
    """Quantos arquivos o atualizar aplicou, do resultado que o main dele preenche."""
    return (atualizar or {}).get("aplicadas") or 0


def do_painel(resultado, proj, com_dica=True):
    """As linhas do painel no fim: a falha que o atualizar trouxe ou, sem ela e com_dica, como ver o painel."""
    falha = (resultado.get("atualizar") or {}).get("painel")
    if falha:
        return [falha]
    return com_painel.dica(proj) if com_dica else []


def os_comandos(proj, tela):
    """Como chamar o prumo neste projeto: a linha antes da chamada ao assistente. Com o nome prumo já da pessoa,
    antes dela a linha que diz que o atalho não foi criado, e o caminho é o npx."""
    if not atalho.ocupado(proj):
        return ["Os comandos do prumo aqui: " + ui.acento("./prumo --help")]
    aviso = ui.envolver(atalho.OCUPADO, largura=max(20, ui.largura() - ui.RECUO)) if tela else [atalho.OCUPADO]
    return aviso + ["Os comandos do prumo aqui: " + ui.acento(problemas.comando(problemas.PACOTE + " --help"))]


def imprimir_comandos(proj):
    """As linhas de os_comandos no fio, para os fins que não passam pelo imprimir_fim."""
    print(ui.trilho())
    for linha in os_comandos(proj, True):
        print(ui.trilho(linha))


def feito(resultado, segundos, tela):
    """A linha do que foi feito. O tempo só no terminal. Num projeto que já tinha o kit, as peças antigas foram
    trocadas, e a promessa que vale é a do que a pessoa editou."""
    if resultado.get("equipe"):  # o ambiente veio do repositório da equipe: nada foi gerado aqui
        return ui.passo_feito(NA_EQUIPE) if tela else NA_EQUIPE
    do_kit = resultado.get("atualizar") or {}
    escritos = (sum(1 for t in resultado["feito"] if t.split(" ", 1)[0] in ("copia", "kit.json:"))
                + aplicadas_do_kit(do_kit))
    ficou = "e o que você editou ficou" if do_kit.get("trocadas") else "nada sobrescrito"
    registro = resultado.get("registro")  # o kit.json mudou no disco: a versão anotada, ou "" sem versão nova
    a_mais = registro is not None and not any(t.startswith("kit.json:") for t in resultado["feito"])
    if a_mais and not escritos:
        rotulo = "Atualizado"
        valor = (("a versão %s foi anotada no projeto" % registro) if registro
                 else "o registro do prumo no projeto mudou") + " (1 arquivo)"
    elif not resultado["feito"] and not aplicadas_do_kit(do_kit):
        rotulo, valor = "Tudo em dia", "nada foi escrito"
    else:
        rotulo = ("Atualizado" if resultado.get("atualizacao") else "Instalado") + ((" em " + ("%.1f s" % segundos).replace(".", ",")) if tela else "")
        anotado = ", mais o registro da versão" if a_mais else ""
        valor = ui.plural(escritos, "arquivo") + anotado + ", " + ficou if escritos else "nada sobrescrito"
    return ui.passo_feito(rotulo, valor) if tela else rotulo + "  " + ui.fraco(valor)


def _agente(contagem, runtimes):
    """O que o agente faz, contado por tipo, e a lista inteira: o rótulo numa linha e, na de baixo, o comando
    recuado (como nos passos do "Falta você"). Vazio sem tarefa do agente."""
    itens = [("escreve a spec/ e o " + ("CLAUDE.md" if "claude" in (runtimes or []) else "AGENTS.md"),
              contagem["documentos"], ("documento", "documentos")),
             ("preenche o que só o projeto sabe", contagem["arquivos"], ("arquivo", "arquivos")),
             ("decide os extras que dependem do código", contagem["modulos"], ("módulo", "módulos")),
             ("anota a memória", contagem["memoria"], ("item", "itens")),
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


def linhas_do_opcional(passo, base, col):
    """O que é opcional, fora das pendências: a marca ○, o texto e o comando em linha própria."""
    return _item("○ ", passo, base, col, len("○ "))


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


def falta(lista):
    """As linhas do "Falta você", na largura do terminal."""
    return _falta(lista, max(20, ui.largura() - ui.RECUO))


def rodape(kit):
    return ui.fraco(ui.PAGINA + " · MIT · " + ui.autor(kit))


def imprimir_fim(resultado, pendencias, kit, runtimes, segundos, destinos, envio, tela, com_frase, proj,
                 avisos=(), chamada=None, completa=None):
    """Imprime o fim. tela: no terminal, com o fio, a cor e o tempo; sem ela, o mesmo texto em pipe.
    com_frase é falso quando o atualizar chama o instalar e fecha ele mesmo. avisos são as linhas antes da
    chamada; chamada e completa trocam a chamada e a forma da frase, que sem isso é a curta em pipe e, no
    terminal, a completa só quando nenhum dos escolhidos está na máquina."""
    contagem, lista = passos.separar(pendencias, destinos, problemas.NPX, envio)
    painel = do_painel(resultado, proj, com_frase)
    corpo = _agente(contagem, runtimes) + falta(lista) + ([""] + painel if painel else [])
    if com_frase:  # embutido no atualizar, quem fecha é ele
        corpo += [""] + os_comandos(proj, tela)
    print(feito(resultado, segundos, tela))
    for linha in corpo:
        print(ui.trilho(linha) if tela else linha)
    if not com_frase:
        print(ui.trilho() if tela else "")
        print(ui.trilho(rodape(kit)) if tela else rodape(kit))
        return
    if chamada is None:
        agente = ("o Claude Code ou o OpenCode" if {"claude", "opencode"} <= set(runtimes or [])
                  else "o OpenCode" if "opencode" in (runtimes or []) else "o Claude Code")
        chamada = "Abra %s nesta pasta e cole:" % agente
    if completa is None:
        completa = tela and sem_assistente(runtimes)
    chamada, texto = passagem(proj, chamada, kit, tela, completa=completa)
    print(ui.trilho() if tela else "")
    for aviso in avisos:
        print(ui.trilho(aviso))
    if tela:
        imprimir_passagem(chamada, texto)
        print(" " * ui.RECUO + rodape(kit))
    else:
        if chamada:
            print(ui.destaque(chamada))
        print(ui.acento(texto))
        print(rodape(kit))
