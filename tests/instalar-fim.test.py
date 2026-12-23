#!/usr/bin/env python3
"""Prova instalador/tela/fim.py: o fim da instalação, no terminal e em pipe, nos dois assistentes.

Chama imprimir_fim() com resultados e pendências montados à mão, captura a saída e confere: os três blocos
e a ordem, o mesmo texto no terminal (sem fio, cor e tempo) e em pipe, a contagem do agente por tipo com
a lista inteira em duas linhas, o "Falta você" numerado com o comando em linha própria, a frase para o agente, o
rodapé de uma linha, o fim sem a frase (quando o atualizar chama o instalar) e a linguagem (frases de até
25 palavras, nenhum termo da lista fora de parênteses e de comando). Cada item tirado do fim, na mutação,
reprova a conferência. Sai 1 se algo falhou.
"""
import importlib.util
import io
import json
import os
import re
import select
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout

ORIGEM = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ORIGEM)
from instalador import destinos as D  # noqa: E402
from instalador import problemas, ui  # noqa: E402
from instalador.tela import abrir, fim  # noqa: E402

falhas = []
total = [0]


def conferir(nome, ok):
    total[0] += 1
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


problemas.CLONE = False  # o comando sai pelo npx, como em quem instala pelo npm; o clone tem a prova própria
os.environ.pop("PRUMO_SEM_DETECCAO", None)
os.environ["HOME"] = "/nao/existe/home"  # sem a extensão do editor
# os dois assistentes "na máquina", seja qual for a máquina: o terminal e o pipe levam a mesma frase curta
os.environ["PRUMO_CLAUDE"] = os.environ["PRUMO_OPENCODE"] = sys.executable
NPX = problemas.NPX
SEM_APARTE = D.ATALHOS["junto"]
APARTE = D.ATALHOS["aparte"]
RUNTIMES = {"claude": ["claude"], "opencode": ["opencode"], "ambos": ["claude", "opencode"]}
RODAPE = ui.PAGINA + " · MIT · Fulana de Tal"

TERMOS_ARQ = os.path.join(ORIGEM, "tests", "instalar-auditoria", "termos.txt")
with open(TERMOS_ARQ, encoding="utf-8") as f:
    TERMOS = [linha.strip() for linha in f if linha.strip() and not linha.lstrip().startswith("#")]
REGEX_TERMOS = {t: re.compile(r"(?<!\w)" + re.escape(t) + r"(?!\w)", 0 if t.isupper() else re.IGNORECASE)
                for t in TERMOS}
CITA_PLANO = re.compile(r"\bplanos?\b|docs/plans|\bT-\d+|\bAC-\d+|\bD\d+\b|\bF\d\b|\b\d{6}-\d"
                        r"|\bfrente [AB]\b", re.IGNORECASE)


def pend(categoria, onde, texto):
    return {"categoria": categoria, "onde": onde, "texto": texto}


P_COMMIT = pend("git", ".gitignore", 'O .gitignore mudou: `git add .gitignore && git commit -m "chore: ignora"`.')
P_ONDE = pend("git", "ignorar", "Sem resposta sobre o ignore. Responda com `--ignorar maquina`.")
P_TRAVA = pend("trava", "trava", "Sem resposta sobre a trava. Com `--trava sim` o instalar liga a trava.")
P_MODELO = pend("modelo", ".claude/agents/etapa.md:4", "modelo principal do claude sem resposta: rode npx x instalar")
P_DOC = pend("agente", "spec/produto.md", "escreva spec/produto.md com o que é do projeto")
P_ARQ = pend("agente", "spec/estado.md:1", "preencha <PROJETO> com o que é do projeto")
P_MODULO = pend("módulo", None, "decida o opcional release: rode com --opcional release=sim")
P_MEMORIA = pend("memória", "mem/MEMORY.md", "escreva MEMORY.md na memória do projeto")
P_RESTO = pend("kit", "spec/_fontes/kit.json", "o projeto já tinha material de IA antes do kit")
DO_AGENTE = [P_DOC, P_DOC, P_ARQ, P_MODULO, P_MEMORIA, P_RESTO]
DO_DEV = [P_COMMIT, P_ONDE, P_TRAVA, P_MODELO]

RESULTADO = {"feito": ["copia a", "copia b", "kit.json: x"], "pulado": [], "atualizar": {"aplicadas": 240}}
VAZIO = {"feito": [], "pulado": ["copia a"], "atualizar": None}

KIT = tempfile.mkdtemp()
with open(os.path.join(KIT, "LICENSE"), "w", encoding="utf-8") as f:
    f.write("MIT License\n\nCopyright (c) 2026 Fulana de Tal\n")

# O projeto instalado, com a instrução do prumo: é a que faz a frase sair (os casos sem ela vêm no fim).
PROJ = tempfile.mkdtemp()
os.makedirs(os.path.dirname(os.path.join(PROJ, fim.SKILL)))
open(os.path.join(PROJ, fim.SKILL), "w").close()


def imprimir(resultado=RESULTADO, pendencias=(), runtimes="ambos", destinos=SEM_APARTE, envio=None, tela=False,
             com_frase=True, segundos=0.8):
    saida = io.StringIO()
    with redirect_stdout(saida):
        fim.imprimir_fim(resultado, list(pendencias), KIT, RUNTIMES[runtimes], segundos, destinos, envio, tela,
                         com_frase, PROJ)
    return saida.getvalue()


def linhas_de(texto):
    return texto.rstrip("\n").split("\n")


def pipe_da_tela(texto):
    """A tela sem o fio, o ◇, o peso e o tempo: o que tem de ser igual ao pipe. Depois do peso, a frase e o
    rodapé andam o recuo da corda."""
    saida, depois_do_peso = [], False
    for linha in linhas_de(texto):
        if re.match(r"^ \[o\] ", linha):
            depois_do_peso = True
            linha = linha[5:]
        elif depois_do_peso:
            linha = linha[5:]
        else:
            linha = re.sub(r"^  ◇  ", "", linha)
            linha = re.sub(r"^  │(?:  )?", "", linha)
        saida.append(re.sub(r"^(Instalado) em \d+,\d s", r"\1", linha))
    return saida


def sem_comando(linhas):
    """As linhas de prosa, em blocos que um comando ou a frase para o agente interrompe."""
    return [l for l in linhas if not re.match(r"\s*(npx |cd |git |python3 |continue a instalação do prumo|npmjs)", l)
            and not re.search(r"npx @", l)]


# --- o desenho de cada fim ------------------------------------------------------------------------------
TODOS = imprimir(pendencias=DO_AGENTE + DO_DEV, destinos=APARTE)
TELA = imprimir(pendencias=DO_AGENTE + DO_DEV, destinos=APARTE, tela=True)


def indice(texto, marca):
    for n, linha in enumerate(linhas_de(texto)):
        if marca in linha:
            return n
    return -1


def tres_blocos(texto):
    """Os três blocos e o rodapé, nesta ordem, e só uma vez cada."""
    marcas = ["Instalado", "O agente termina lendo o seu projeto:", "Falta você", "nesta pasta e cole:",
              "continue a instalação do prumo", ui.PAGINA]
    posicoes = [indice(texto, m) for m in marcas]
    return all(p >= 0 for p in posicoes) and posicoes == sorted(posicoes) and len(set(posicoes)) == len(posicoes)


conferir("pipe: os três blocos e o rodapé, nesta ordem", tres_blocos(TODOS))
conferir("terminal: os três blocos e o rodapé, nesta ordem", tres_blocos(TELA))
conferir("o terminal e o pipe trazem o mesmo texto, sem o fio, o peso e o tempo", pipe_da_tela(TELA) == linhas_de(TODOS))
conferir("o terminal leva o fio, o ◇, o tempo e o peso", TELA.startswith("  ◇  Instalado em 0,8 s  ")
         and "  │  Falta você" in TELA and "\n [o] Abra o Claude Code ou o OpenCode nesta pasta e cole:" in TELA)
conferir("o pipe não leva o fio, o ◇, o peso, o tempo nem cor",
         not re.search(r"[│◇◆]|\[o\]|\x1b|\d,\d s", TODOS) and TODOS.startswith("Instalado  "))
conferir("a primeira linha diz o que foi feito: os arquivos e nada sobrescrito",
         linhas_de(TODOS)[0] == "Instalado  243 arquivos, nada sobrescrito")
conferir("com peça antiga trocada, a primeira linha promete só o que a pessoa editou",
         fim.feito(dict(RESULTADO, atualizar={"aplicadas": 240, "trocadas": 41}), 0.8, False)
         == "Instalado  243 arquivos, e o que você editou ficou")
conferir("sem nada escrito, a primeira linha diz que está tudo em dia",
         linhas_de(imprimir(VAZIO))[0] == "Tudo em dia  nada foi escrito"
         and linhas_de(imprimir(VAZIO, tela=True))[0] == "  ◇  Tudo em dia  nada foi escrito")
conferir("o tempo é o dado, com vírgula", imprimir(segundos=12.34, tela=True).startswith("  ◇  Instalado em 12,3 s"))

# --- a cor: só tira, nunca troca o texto ----------------------------------------------------------------


class Terminal(io.StringIO):
    def isatty(self):
        return True


antes = {k: os.environ.get(k) for k in ("NO_COLOR", "TERM", "COLORTERM")}
os.environ.pop("NO_COLOR", None)
os.environ["TERM"] = "xterm-256color"
os.environ["COLORTERM"] = "truecolor"
colorida = Terminal()
real = sys.stdout
sys.stdout = colorida
try:
    fim.imprimir_fim(RESULTADO, DO_AGENTE + DO_DEV, KIT, RUNTIMES["ambos"], 0.8, APARTE, None, True, True, PROJ)
finally:
    sys.stdout = real
    for k, v in antes.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
conferir("no terminal com cor, o texto sem os códigos é o da tela sem cor (a placa do peso é o único traço)",
         "\x1b[" in colorida.getvalue()
         and ui.sem_ansi(colorida.getvalue()).replace("  o  Abra", " [o] Abra") == TELA)

# --- a contagem do agente -------------------------------------------------------------------------------
conferir("a contagem por tipo, uma linha por tipo, com o plural certo",
         all(re.search(r"^  " + rotulo + r"\s+" + n + "$", TODOS, re.M) for rotulo, n in (
             ("escreve a spec/ e o CLAUDE.md", "2 documentos"), ("preenche o que só o projeto sabe", "1 arquivo"),
             ("decide os extras que dependem do código", "1 módulo"), ("anota a memória", "1 item"),
             ("cuida do restante", "1 tarefa"))))
conferir("a lista inteira: o rótulo numa linha e, na de baixo, o comando do --simular recuado",
         "\n  A lista inteira, sem escrever nada:\n    " + NPX + " instalar --simular\n" in TODOS + "\n")
conferir("nenhuma pendência do agente aparece numerada ou com o texto dela",
         "spec/produto.md" not in TODOS and "<PROJETO>" not in TODOS and "MEMORY.md" not in TODOS
         and "release" not in TODOS)
SEM_AGENTE = imprimir(pendencias=DO_DEV)
conferir("sem tarefa do agente, o bloco do agente e a lista inteira somem",
         "O agente termina" not in SEM_AGENTE and "--simular" not in SEM_AGENTE)
conferir("o tipo sem tarefa não aparece", "documento" not in imprimir(pendencias=[P_ARQ]) and
         "arquivo" in imprimir(pendencias=[P_ARQ]))
conferir("no pipe, o rótulo dos documentos acompanha o assistente: CLAUDE.md com o Claude Code, AGENTS.md sem ele",
         "a spec/ e o CLAUDE.md" in imprimir(pendencias=[P_DOC], runtimes="claude")
         and "a spec/ e o CLAUDE.md" in imprimir(pendencias=[P_DOC], runtimes="ambos")
         and "a spec/ e o AGENTS.md" in imprimir(pendencias=[P_DOC], runtimes="opencode"))

# --- o "Falta você" -------------------------------------------------------------------------------------
L = linhas_de(TODOS)
conferir("cada passo é numerado, em ordem, e o comando vem em linha própria, logo depois",
         all(re.search(r"^%d\. " % n, "\n".join(L), re.M) for n in range(1, 6))
         and L[[i for i, l in enumerate(L) if l.startswith("1. ")][0] + 2].strip().startswith("git add .gitignore"))
conferir("os passos do dev: commit, onde fica, trava, modelos e o ambiente, nesta ordem",
         [indice(TODOS, m) for m in ("Guardar no git", "Escolher onde fica", "Ligar a trava",
                                     "Escolher os modelos", "evar o ambiente a um")]
         == sorted(indice(TODOS, m) for m in ("Guardar no git", "Escolher onde fica", "Ligar a trava",
                                              "Escolher os modelos", "evar o ambiente a um"))
         and indice(TODOS, "Guardar no git") > indice(TODOS, "Falta você"))
conferir("o comando copiável de cada passo sai inteiro numa linha só",
         "     git add .gitignore && git commit -m \"chore: ignora\"" in TODOS
         and "     " + NPX + " instalar --trava sim" in TODOS
         and "          " + NPX + " ambiente remoto <URL>" in TODOS)
conferir("o ambiente à parte traz as quatro letras e o exemplo de endereço",
         all(("     " + letra + ") ") in TODOS for letra in "abcd") and "https://servidor/equipe/ambiente.git" in TODOS
         and 'pede o seu "sim"' in TODOS)
conferir("sem grupo à parte, o item do ambiente não aparece", "Levar o ambiente" not in imprimir(
    pendencias=DO_DEV, destinos=SEM_APARTE))
COM_SERVIDOR = imprimir(pendencias=[], destinos=APARTE, envio="enviar")
conferir("com o servidor já ligado e o que enviar, só o passo de enviar",
         "Enviar ao servidor o que você mudou" in COM_SERVIDOR and "ambiente enviar" in COM_SERVIDOR
         and "ambiente remoto" not in COM_SERVIDOR and "Crie um repositório" not in COM_SERVIDOR)
conferir("com o servidor já ligado e tudo enviado, o ambiente não aparece",
         "Falta você" not in imprimir(pendencias=[], destinos=APARTE, envio=""))
# o número do fim bate com o disco: o kit.json que mudou entra
SO_VERSAO = imprimir({"feito": [], "registro": "v9.3.0"})
conferir("só a versão anotada: diz a versão e 1 arquivo, nunca que nada foi escrito",
         "Atualizado  a versão v9.3.0 foi anotada no projeto (1 arquivo)" in SO_VERSAO
         and "nada foi escrito" not in SO_VERSAO)
conferir("o kit.json mudou sem versão nova: 1 arquivo, sem dizer versão",
         "o registro do prumo no projeto mudou (1 arquivo)" in imprimir({"feito": [], "registro": ""}))
conferir("com arquivos do kit: o registro da versão é dito à parte, além da contagem",
         "Atualizado  1 arquivo, mais o registro da versão, nada sobrescrito"
         in imprimir({"feito": ["copia a"], "registro": "v9.3.0", "atualizacao": True}))
conferir("o kit.json que já está na contagem não entra duas vezes",
         "mais o registro" not in imprimir({"feito": ["kit.json: x"], "registro": "v9.3.0"}))
SEM_PASSO = imprimir(pendencias=DO_AGENTE)
conferir("sem passo do dev, o bloco diz que não falta nada",
         "Não falta nada para você: o resto é do agente." in SEM_PASSO and "Falta você" not in SEM_PASSO
         and "1. " not in SEM_PASSO
         and 0 < indice(SEM_PASSO, "O agente termina") < indice(SEM_PASSO, "Não falta nada") < indice(
             SEM_PASSO, "nesta pasta e cole:") < indice(SEM_PASSO, ui.PAGINA))
conferir("sem passo do dev, o texto é igual no terminal e em pipe",
         pipe_da_tela(imprimir(pendencias=DO_AGENTE, tela=True)) == linhas_de(SEM_PASSO))
conferir("com a pendência do dev, o bloco não diz que não falta nada", "Não falta nada" not in TODOS)

# --- a linha do --recomendado ---------------------------------------------------------------------------
REC = "Para responder tudo com o padrão, rode de novo com --recomendado:"
conferir("com passo por falta de resposta (onde fica ou trava), traz a linha do --recomendado e o comando",
         REC in TODOS and "     " + NPX + " instalar --recomendado" in TODOS
         and REC in imprimir(pendencias=[P_TRAVA]) and REC in imprimir(pendencias=[P_ONDE]))
conferir("sem passo por falta de resposta, a linha não aparece",
         "--recomendado" not in imprimir(pendencias=[P_COMMIT]) and "--recomendado" not in SEM_PASSO)
conferir("os modelos sem resposta não pedem o --recomendado, que não os responde",
         "--recomendado" not in imprimir(pendencias=[P_MODELO]))
conferir("o terminal e o pipe trazem a mesma linha do --recomendado",
         pipe_da_tela(imprimir(pendencias=DO_DEV, tela=True)) == linhas_de(imprimir(pendencias=DO_DEV)))

# --- os dois assistentes --------------------------------------------------------------------------------
CLAUDE = imprimir(pendencias=DO_AGENTE + DO_DEV, runtimes="claude")
OPEN = imprimir(pendencias=DO_AGENTE + DO_DEV, runtimes="opencode")
conferir("Claude Code: a chamada nomeia o Claude Code",
         "npm install" not in CLAUDE and "Abra o Claude Code nesta pasta e cole:" in CLAUDE
         and "o CLAUDE.md" in CLAUDE and "Claude Code ou o OpenCode" not in CLAUDE)
conferir("OpenCode: sem npm install, com o AGENTS.md, e a chamada nomeia o OpenCode",
         "npm install" not in OPEN and "Abra o OpenCode nesta pasta e cole:" in OPEN
         and "o AGENTS.md" in OPEN and "CLAUDE.md" not in OPEN)
conferir("os dois: a chamada nomeia os dois", "Abra o Claude Code ou o OpenCode nesta pasta e cole:" in TODOS)
conferir("cada assistente fecha com os três blocos, em pipe e no terminal",
         all(tres_blocos(imprimir(pendencias=DO_AGENTE + DO_DEV, runtimes=r, tela=t))
             for r in RUNTIMES for t in (False, True)))
conferir("cada assistente traz o mesmo texto no terminal e em pipe",
         all(pipe_da_tela(imprimir(pendencias=DO_AGENTE + DO_DEV, runtimes=r, tela=True))
             == linhas_de(imprimir(pendencias=DO_AGENTE + DO_DEV, runtimes=r)) for r in RUNTIMES))

# --- a frase para o agente ------------------------------------------------------------------------------
try:
    pelo_npm = fim.texto_frase("/kit")
    problemas.CLONE = True
    pelo_clone = fim.texto_frase("/kit")
    comando_clone = imprimir(pendencias=[P_ONDE, P_DOC])
finally:
    problemas.CLONE = False
conferir("a frase pelo npm é a curta", pelo_npm == "continue a instalação do prumo")
OPERACOES = ("instalação", "atualização")
SKILL = ".claude/skills/prumo/SKILL.md"
with open(os.path.join(ORIGEM, "maquina.json"), encoding="utf-8") as f:
    DESTINOS_DA_SKILL = [p["destino"] for p in json.load(f)["pecas"] if p.get("origem") == "pecas/spec/prumo/SKILL.md"]
conferir("a frase completa aponta a skill do projeto, na instalação e na atualização",
         all(fim.texto_frase("/kit", o, True) == "Continue a %s do prumo: leia %s e siga." % (o, SKILL)
             for o in OPERACOES))
conferir("o arquivo que a frase completa cita é o destino da skill no maquina.json", DESTINOS_DA_SKILL == [SKILL])
conferir("a frase completa, com o recuo da tela, cabe em 80 colunas nas duas operações",
         all(ui.RECUO + len(fim.texto_frase("/kit", o, True)) <= 80 for o in OPERACOES))
os.environ["PRUMO_CLAUDE"] = os.environ["PRUMO_OPENCODE"] = "/nao/existe"
SOZINHO, SOZINHO_PIPE = imprimir(tela=True), imprimir()
os.environ["PRUMO_CLAUDE"] = os.environ["PRUMO_OPENCODE"] = sys.executable
conferir("sem nenhum dos escolhidos na máquina: a completa no terminal e a curta em pipe",
         fim.texto_frase("/kit", completa=True) in SOZINHO and "\ncontinue a instalação do prumo\n" in SOZINHO_PIPE
         and SKILL not in SOZINHO_PIPE)
conferir("pelo clone, o comando de cada passo roda pelo python3 do kit, não pelo npx",
         "     python3 " in comando_clone
         and re.search(r"^  A lista inteira, sem escrever nada:\n    python3 \S*instalar\.py --simular$",
                       comando_clone, re.M) is not None
         and NPX + " instalar" not in comando_clone)
conferir("a frase pelo clone traz o caminho do kit", pelo_clone == "continue a instalação do prumo. O kit está em /kit")
conferir("a frase sai no fim, colável: em linha própria e inteira",
         L[-2] == fim.texto_frase(KIT) and L[-3].startswith("Abra "))
saida = io.StringIO()
with redirect_stdout(saida):
    fim.frase(PROJ, "/kit")
conferir("a frase em destaque do --simular mora no fim.py, com o texto de antes",
         saida.getvalue() == "Próximo passo — cole no agente:\n  " + fim.texto_frase("/kit") + "\n")

# --- o fim sem a frase (o atualizar chama o instalar) ---------------------------------------------------
SEM_FRASE = imprimir(pendencias=DO_AGENTE + DO_DEV, com_frase=False)
SEM_FRASE_TELA = imprimir(pendencias=DO_AGENTE + DO_DEV, com_frase=False, tela=True)
conferir("sem a frase: nem a chamada nem a frase, mas o rodapé e o resto do fim ficam",
         "continue a instalação" not in SEM_FRASE and "cole:" not in SEM_FRASE and ui.PAGINA in SEM_FRASE
         and "Falta você" in SEM_FRASE and "O agente termina" in SEM_FRASE
         and "continue a instalação" not in SEM_FRASE_TELA and "[o]" not in SEM_FRASE_TELA)
conferir("sem a frase, o terminal e o pipe trazem o mesmo texto",
         pipe_da_tela(SEM_FRASE_TELA) == linhas_de(SEM_FRASE) and linhas_de(SEM_FRASE)[-1] == RODAPE)

# --- o rodapé -------------------------------------------------------------------------------------------
conferir("o rodapé é uma linha: a página do pacote, MIT e o titular do LICENSE, igual nos dois modos",
         L[-1] == RODAPE and TELA.rstrip("\n").split("\n")[-1] == "     " + RODAPE and TODOS.count(ui.PAGINA) == 1
         and TELA.count(ui.PAGINA) == 1)
sem_licenca = io.StringIO()
with redirect_stdout(sem_licenca):
    fim.imprimir_fim(RESULTADO, [], tempfile.mkdtemp(), ["claude"], 1, SEM_APARTE, None, False, True, PROJ)
conferir("sem LICENSE, o titular é prumo", sem_licenca.getvalue().rstrip("\n").endswith(ui.PAGINA + " · MIT · prumo"))

# --- sem a instrução do prumo no projeto a frase não sai ------------------------------------------------
SEM_KIT = "Antes de o assistente continuar, instale o prumo. Rode na pasta do projeto: " + NPX + " instalar"
SEM_SKILL_PROJ = tempfile.mkdtemp()


def corrido(texto):
    """O texto em uma linha, sem a cor nem o fio: o que se lê, onde quer que a tela quebre."""
    return " ".join(re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]|[│◇]", " ", texto).split())


def sem_a_frase(texto):
    return SEM_KIT in corrido(texto) and not re.search(r"[Cc]ontinue a (instalação|atualização)", texto)


def capturado(funcao, *args):
    saida = io.StringIO()
    with redirect_stdout(saida):
        funcao(*args)
    return saida.getvalue()


conferir("sem a skill, a frase do --simular em pipe vira uma linha só com o comando",
         capturado(fim.frase, SEM_SKILL_PROJ, "/kit") == "  " + SEM_KIT + "\n")
NO_TERMINAL = capturado(fim.imprimir_passagem, *fim.passagem(SEM_SKILL_PROJ, "cole:", "/kit", True, completa=True))
conferir("sem a skill, no terminal o comando sai na linha dele, e nenhuma linha passa de 80 colunas",
         linhas_de(NO_TERMINAL)[-1].strip() == NPX + " instalar" and sem_a_frase(NO_TERMINAL)
         and all(len(l) <= 80 for l in linhas_de(NO_TERMINAL)))
try:
    problemas.CLONE = True
    do_clone = fim.passagem(SEM_SKILL_PROJ, "cole:", "/kit", False)
finally:
    problemas.CLONE = False
conferir("pelo clone, sem a skill, a frase sai com a pasta do kit",
         do_clone == ("cole:", "continue a instalação do prumo. O kit está em /kit"))


def sem_perguntar(*_args, **_kwargs):
    raise AssertionError("perguntou se abre o assistente sem a skill no projeto")


antes = (abrir.terminal.disponivel, abrir.terminal.selecionar)
abrir.terminal.disponivel, abrir.terminal.selecionar = (lambda: True), sem_perguntar
try:
    SEM_PERGUNTA = capturado(abrir.encerrar, RESULTADO, DO_AGENTE, KIT, ["claude"], 1, SEM_APARTE, None,
                             SEM_SKILL_PROJ, None)
except AssertionError:
    SEM_PERGUNTA = ""
finally:
    abrir.terminal.disponivel, abrir.terminal.selecionar = antes
conferir("sem a skill, o fim não pergunta se abre o assistente e diz o que rodar", sem_a_frase(SEM_PERGUNTA))


# De ponta a ponta, com o kit como o npm o entrega (sem .git): é nele que a frase não leva a pasta do kit.
def novo(base, nome):
    p = os.path.join(base, nome)
    os.makedirs(p)
    return p


def no_projeto(kit, script, proj, *args, tty=False, com_assistente=True):
    env = dict(os.environ, HOME=os.path.dirname(proj), TERM="xterm", COLUMNS="80")
    env["PRUMO_CLAUDE"] = env["PRUMO_OPENCODE"] = sys.executable if com_assistente else "/nao/existe"
    cmd = [sys.executable, os.path.join(kit, script), "--projeto", proj, *args]
    if not tty:
        return subprocess.run(cmd, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout
    mestre, escravo = os.openpty()
    proc = subprocess.Popen(cmd, env=env, stdin=escravo, stdout=escravo, stderr=escravo, start_new_session=True)
    os.close(escravo)
    lido = bytearray()
    while select.select([mestre], [], [], 60)[0]:
        try:
            parte = os.read(mestre, 4096)
        except OSError:
            break
        if not parte:
            break
        lido += parte
    proc.wait(timeout=60)
    os.close(mestre)
    return lido.decode("utf-8", "replace").replace("\r", "")


SIMULAR = ("--runtimes", "claude", "--ignorar", "nao", "--trava", "nao", "--simular")
ETAPAS = (("ignorar", ("--etapa", "ignorar", "--ignorar", "maquina", "--runtimes", "claude")),
          ("trava", ("--etapa", "trava", "--trava", "sim", "--runtimes", "claude", "--sem-perguntas")))
spec_demos = importlib.util.spec_from_file_location("demos",
                                                    os.path.join(ORIGEM, "manutencao", "gerar-demonstracoes.py"))
demos = importlib.util.module_from_spec(spec_demos)
spec_demos.loader.exec_module(demos)
with tempfile.TemporaryDirectory() as base:
    npm = demos.kit_do_npm(os.path.join(base, "kit"))
    p_novo = novo(base, "novo")
    for tty in (False, True):
        for com in (True, False):
            t = no_projeto(npm, "instalar.py", p_novo, *SIMULAR, tty=tty, com_assistente=com)
            conferir("--simular em projeto novo (%s, %s assistente): pede o instalar, sem a frase"
                     % ("terminal" if tty else "pipe", "com" if com else "sem"), sem_a_frase(t))
    for nome, args in ETAPAS:
        p = novo(base, "etapa-" + nome)
        subprocess.run(["git", "init", "-q", p], check=True)
        conferir("--etapa %s em projeto sem o kit: pede o instalar, sem a frase" % nome,
                 sem_a_frase(no_projeto(npm, "instalar.py", p, *args)))
    p_sem_agente = novo(base, "sem-agente")
    os.makedirs(os.path.join(p_sem_agente, "spec", "_fontes"))
    with open(os.path.join(p_sem_agente, "spec", "_fontes", "kit.json"), "w", encoding="utf-8") as f:
        f.write("{}\n")
    t = no_projeto(npm, "atualizar.py", p_sem_agente, "--aplicar")
    conferir("atualizar --aplicar sem runtimes e sem marca de assistente: pede o instalar, sem a frase",
             "lacunas para a IA preencher" in t and sem_a_frase(t))
    p_instalado = novo(base, "instalado")
    no_projeto(npm, "instalar.py", p_instalado, "--runtimes", "claude", "--recomendado", "--sem-perguntas")
    t = no_projeto(npm, "instalar.py", p_instalado, *SIMULAR)
    conferir("--simular em projeto instalado continua com a frase",
             os.path.isfile(os.path.join(p_instalado, fim.SKILL)) and "\n  continue a instalação do prumo\n" in t)
with open(os.path.join(ORIGEM, "COMO-REPLICAR.md"), encoding="utf-8") as f:
    CITADAS = re.findall(r'"(Continue a [^"]*)"', f.read())
conferir("o COMO-REPLICAR.md cita a frase completa exatamente como o texto_frase a escreve",
         CITADAS == [fim.texto_frase("/kit", "instalação", True)])

# --- a linguagem ----------------------------------------------------------------------------------------
TUDO = "\n".join([TODOS, COM_SERVIDOR, SEM_PASSO, CLAUDE, OPEN, SEM_FRASE])
prosa = []  # um parágrafo por item: o passo, a letra, a linha da contagem ou o texto solto
for texto in (TODOS, COM_SERVIDOR, SEM_PASSO, CLAUDE, OPEN):
    paragrafo = []
    for linha in sem_comando(linhas_de(texto)) + [""]:
        if linha.strip() and paragrafo and not re.match(r"^(\d+\. | *[a-d]\) |  \S)", linha):
            paragrafo.append(linha.strip())
            continue
        if paragrafo:
            prosa.append(" ".join(paragrafo))
        paragrafo = [linha.strip()] if linha.strip() else []
frases = [f for p in prosa for f in re.split(r"(?<=[.!?:;])\s+(?=[A-ZÁÉÍÓÚ(0-9])", p)]
longas = [f for f in frases if len(f.split()) > 25]
conferir("nenhuma frase passa de 25 palavras (%d frases)" % len(frases), len(frases) > 20 and not longas)
sem_parenteses = re.sub(r"\([^()]*\)", "", "\n".join(sem_comando(linhas_de(TUDO))))
achados = sorted(t for t, r in REGEX_TERMOS.items() if r.search(sem_parenteses))
conferir("nenhum termo da lista fora de parênteses e de comando: " + (", ".join(achados) or "nenhum"), not achados)
conferir("o texto não nomeia stack", not re.search(r"laravel|artisan|quasar|php|composer", TUDO, re.IGNORECASE))
conferir("sem caminho desta máquina no texto", not re.search(r"/home/|/var/|/Users/|[A-Za-z]:\\", TUDO))

# --- o fonte --------------------------------------------------------------------------------------------
with open(os.path.join(ORIGEM, "instalador", "tela", "fim.py"), encoding="utf-8") as f:
    fonte = f.read()
conferir("o fim.py não cita plano, tarefa nem critério", not CITA_PLANO.search(fonte))
conferir("o fim.py não nomeia stack", not re.search(r"laravel|artisan|quasar", fonte, re.IGNORECASE))
conferir("o fim.py não importa a tela de instalação (a frase mora nele, e a instalação vai chamá-lo)",
         not re.search(r"^\s*(from|import) .*\binstalacao\b", fonte, re.M))
conferir("nenhum caminho absoluto desta máquina no fonte", not re.search(r"/home/|/var/|/Users/|/tmp/", fonte))

# --- a mutação: cada item tirado do fim reprova ---------------------------------------------------------


def completo(texto):
    """A conferência do fim inteiro: tudo o que o fim tem de trazer, para a mutação tirar um item por vez."""
    itens = ["Instalado  243 arquivos, nada sobrescrito", "O agente termina lendo o seu projeto:",
             "  escreve a spec/ e o CLAUDE.md", "2 documentos", "  A lista inteira, sem escrever nada:\n    "
             + NPX + " instalar --simular\n", "Falta você", "1. Guardar no git", "     git add .gitignore",
             "2. Escolher onde fica", "3. Ligar a trava", "4. Escolher os modelos", "5. Depois de terminar com o assistente: levar", "     a) Crie", "     d) Noutro", REC,
             "Abra o Claude Code ou o OpenCode nesta pasta e cole:", fim.texto_frase(KIT), RODAPE]
    return all(i in texto for i in itens)


def sem(texto, trecho):
    return "\n".join(l for l in linhas_de(texto) if trecho not in l)


conferir("a conferência passa com o fim inteiro", completo(TODOS))
for tirado in ("Instalado", "O agente termina", "escreve a spec/", "A lista inteira", "instalar --simular", "Falta você", "1. Guardar",
               "git add .gitignore", "2. Escolher onde", "3. Ligar", "4. Escolher os modelos", "5. Depois de terminar com o assistente: levar", "a) Crie", "d) Noutro", "--recomendado", "nesta pasta e cole",
               "continue a instalação do prumo", ui.PAGINA):
    conferir("mutação: sem '%s', o fim reprova" % tirado, not completo(sem(TODOS, tirado)))
conferir("mutação: o fim com a frase trocada reprova", not completo(TODOS.replace("continue a instalação do prumo",
                                                                                "prossiga a instalação")))
conferir("mutação: o fim com o fio no pipe reprova a igualdade com a tela",
         pipe_da_tela(TELA) != ["  │  " + l for l in linhas_de(TODOS)])
conferir("mutação: o fim sem o rodapé reprova o rodapé", not (sem(TODOS, ui.PAGINA).splitlines()[-1] == RODAPE))

print("\n%d/%d provas ok" % (total[0] - len(falhas), total[0]) + ("; falharam: " + ", ".join(falhas) if falhas else ""))
sys.exit(1 if falhas else 0)
