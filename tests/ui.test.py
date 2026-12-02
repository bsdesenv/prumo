#!/usr/bin/env python3
"""Prova o instalador/ui.py: cor só em TTY, símbolo, largura, envolução, passo, etapas, pendências
e spinner — com streams falsas, sem pty.

O teste simula TTY com um objeto isatty; o NO_COLOR e o TERM=dumb são conferidos com o ambiente
trocado e restaurado no fim. A mutação (devolver cor fora de TTY) deixa o teste vermelho.
"""
import os
import re
import sys
import time
import unittest.mock as mock

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, AQUI)

from instalador import ui  # noqa: E402

RESULTADOS = []
FALHAS = []


class Falsa:
    """Uma stream de mentira: diz se é TTY e guarda o que escreveram."""

    def __init__(self, tty=False):
        self.tty = tty
        self.texto = ""

    def isatty(self):
        return self.tty

    def write(self, txt):
        self.texto += txt

    def flush(self):
        pass


def conferir(nome, ok):
    RESULTADOS.append(nome)
    if not ok:
        FALHAS.append(nome)
    print(("ok" if ok else "FALHA").ljust(7) + nome)


def sem_cores_extras():
    for nome in ("NO_COLOR", "TERM", "COLORTERM"):
        os.environ.pop(nome, None)


def main():
    sem_cores_extras()
    tty, sem = Falsa(True), Falsa(False)

    # --- em_tty e a cor ---
    conferir("em_tty: verdadeiro com stream de terminal", ui.em_tty(tty, tty))
    conferir("em_tty: falso sem terminal", not ui.em_tty(sem, sem))
    conferir("em_tty: a stream de destino decide, não a outra",
             not ui.em_tty(sem, tty) and ui.em_tty(tty, sem))
    conferir("cor: stdout em pipe não recebe ANSI só porque o stderr é TTY",
             ui.ok("x", sem, tty) == "x" and ui.aviso("y", sem, tty) == "y"
             and ui.ok("x", tty, sem).startswith("\x1b[")
             and ui.perfil(sem, tty) is None)
    conferir("caixa: stdout em pipe usa ASCII mesmo com stderr TTY",
             all("\x1b" not in l for l in ui.caixa("T", ["x"], largura_max=30, saida=sem, erro=tty)))
    conferir("em_terminal: reconhece TTY sem depender de cor", ui.em_terminal(tty))
    conferir("em_terminal: falso para pipe", not ui.em_terminal(sem))
    with mock.patch.dict(os.environ, {"NO_COLOR": "1"}):
        conferir("em_tty: NO_COLOR desliga mesmo em TTY", not ui.em_tty(tty, tty))
        conferir("em_terminal: NO_COLOR preserva o layout de terminal", ui.em_terminal(tty))
    with mock.patch.dict(os.environ, {"NO_COLOR": ""}):
        conferir("em_tty: NO_COLOR vazio não desliga", ui.em_tty(tty, tty))
    with mock.patch.dict(os.environ, {"TERM": "dumb"}):
        conferir("em_tty: TERM=dumb desliga", not ui.em_tty(tty, tty))
        conferir("em_terminal: TERM=dumb preserva o layout de terminal", ui.em_terminal(tty))

    conferir("ok: com TTY vem verde", ui.ok("x", tty, tty) == "\x1b[32mx\x1b[0m")
    conferir("ok: sem TTY sai puro", ui.ok("x", sem, sem) == "x")
    conferir("aviso: com TTY vem amarelo", ui.aviso("y", tty, tty).startswith("\x1b[33m"))
    conferir("erro: com TTY vem vermelho", ui.erro("z", tty, tty).startswith("\x1b[31m"))
    conferir("destaque: com TTY vem o negrito da tinta, sem matiz", ui.destaque("d", tty, tty) == "\x1b[1md\x1b[0m")
    conferir("acento: com TTY vem o amarelo do kit", ui.acento("a", tty, tty).startswith("\x1b[33m"))
    conferir("marca: com TTY vem tinta sobre amarelo, a placa do logo", ui.marca("m", tty, tty).startswith("\x1b[1;30;43m"))
    conferir("fraco: com TTY vem fraco", ui.fraco("f", tty, tty).startswith("\x1b[2m"))
    conferir("as cinco saem puras sem TTY",
             ui.ok("a", sem, sem) == "a" and ui.aviso("b", sem, sem) == "b"
             and ui.erro("c", sem, sem) == "c" and ui.destaque("d", sem, sem) == "d"
             and ui.fraco("e", sem, sem) == "e")

    # --- perfis de cor ---
    sem_cores_extras()
    with mock.patch.dict(os.environ, {"COLORTERM": "truecolor"}):
        conferir("perfil: truecolor pinta em 24 bits",
                 ui.perfil(tty, tty) == "truecolor"
                 and ui.ok("x", tty, tty).startswith("\x1b[38;2;127;220;149m")
                 and ui.acento("x", tty, tty).startswith("\x1b[38;2;255;230;0m")
                 and ui.marca("x", tty, tty).startswith("\x1b[1;38;2;17;17;16;48;2;255;230;0m"))
    with mock.patch.dict(os.environ, {"COLORTERM": "", "TERM": "xterm-256color"}):
        conferir("perfil: 256 cores pinta em 8 bits",
                 ui.perfil(tty, tty) == "256"
                 and ui.ok("x", tty, tty).startswith("\x1b[38;5;114m")
                 and ui.acento("x", tty, tty).startswith("\x1b[38;5;220m"))
    with mock.patch.dict(os.environ, {"COLORTERM": ""}):
        conferir("perfil: sem COLORTERM é 16 cores", ui.perfil(tty, tty) == "16")
    sem_cores_extras()
    conferir("perfil: sem TTY não tem cor", ui.perfil(sem, sem) is None)

    # --- caixa ---
    caixa = ui.caixa("Título", ["linha curta", None, " ".join("palavra%d" % n for n in range(12))],
                     largura_max=50, saida=sem, erro=sem)
    conferir("caixa: ASCII sem TTY, com título e fundo",
             caixa[0].startswith("+- Título") and caixa[-1].startswith("+"))
    conferir("caixa: nenhuma linha passa da largura", all(len(l) <= 50 for l in caixa))
    conferir("caixa: o conteúdo está dentro", any("linha curta" in l for l in caixa))
    conferir("caixa: None desenha divisória em ASCII", any(l.startswith("+---") for l in caixa[1:-1]))
    caixa = ui.caixa("Título", ["conteúdo"], largura_max=40, saida=tty, erro=tty)
    conferir("caixa: arredondada em TTY", ui.sem_ansi(caixa[0]).startswith("╭") and ui.sem_ansi(caixa[-1]).startswith("╰")
             and any(ui.sem_ansi(l).startswith("│ ") for l in caixa))
    conferir("caixa: a borda sai fina (cinza) e o título em negrito no TTY",
             caixa[0].startswith(ui.fraco("╭─ ", tty, tty) + ui.destaque("Título", tty, tty))
             and caixa[1].startswith(ui.fraco("│", tty, tty)))
    caixa = ui.caixa("Título", ["acima", None, "abaixo"], largura_max=40, saida=tty, erro=tty)
    conferir("caixa: None desenha divisória Unicode", any(ui.sem_ansi(l).startswith("├") and ui.sem_ansi(l).endswith("┤") for l in caixa))
    caixa = ui.caixa("", ["sem título"], largura_max=30, saida=sem, erro=sem)
    conferir("caixa: sem título fecha reta", caixa[0] == "+" + "-" * 28 + "+")

    # caixa não corta caminho comprido: quebra depois de uma /, na largura, e a cor da linha continua
    caminho = "/".join(["pasta-muito-comprida"] * 4) + "/arquivo.md"
    colorida = ui.aviso("1. agente  " + caminho + ": preencha", tty, tty)
    caixa = ui.caixa("Pendências", [colorida], largura_max=40, saida=tty, erro=tty)
    texto = "\n".join(caixa)
    conferir("caixa: preserva ANSI da linha já colorida", "\x1b[" in texto)
    conferir("caixa: caminho comprido sai inteiro, quebrado depois de uma /, sem passar da largura",
             caminho in "".join(ui.sem_ansi(l)[2:-2].strip() for l in caixa[1:-1])
             and all(len(ui.sem_ansi(l)) <= 40 for l in caixa))
    # só o nome sem / que não cabe faz a caixa crescer: corte de nome é perda de informação
    nome = "nome-sem-barra-" * 4
    caixa = ui.caixa("Pendências", ["1. " + nome], largura_max=40, saida=tty, erro=tty)
    conferir("caixa: nome sem / que não cabe sai inteiro, e a caixa cresce",
             any(nome in ui.sem_ansi(l) for l in caixa))
    conferir("caixa: as bordas acompanham a linha que cresceu",
             all(len(ui.sem_ansi(l)) == len(ui.sem_ansi(caixa[0])) for l in caixa
                 if not ui.sem_ansi(l).startswith(("╭", "├", "╰"))))

    # --- abertura do produto ---
    abertura = ui.abertura(AQUI, "v1.6.0", "instalação do ambiente de IA", saida=sem, erro=sem)
    texto_abertura = "\n".join(abertura)
    conferir("abertura: apresenta marca, versão e operação",
             abertura[0].startswith("+- [>_] prumo · v1.6.0")
             and "OPERAÇÃO" in texto_abertura and "Instalação do ambiente de IA" in texto_abertura)
    conferir("abertura: explica capacidades, agentes, repositório, licença e mantenedor",
             "spec/ como fonte de verdade · skills e subagentes" in texto_abertura
             and "travas de commit · custo e memória" in texto_abertura
             and "Claude Code + OpenCode · npmjs.com/package/@bsdesenv/prumo" in texto_abertura
             and "github.com" not in texto_abertura
             and ("MIT · " + ui.autor(AQUI)) in texto_abertura)
    conferir("abertura: divisórias e largura responsiva no modo ASCII",
             sum(1 for l in abertura if l.startswith("+")) >= 5
             and all(len(l) <= 80 for l in abertura))
    conferir("linha de abertura: versão e operação numa linha, sem a versão quando falta",
             ui.linha_de_abertura("v1.6.0", "remoção", saida=sem, erro=sem) == "prumo v1.6.0 · remoção"
             and ui.linha_de_abertura("", "atualização", saida=sem, erro=sem) == "prumo · atualização")
    conferir("linha de abertura: no TTY, a placa do logo antes do nome",
             ui.linha_de_abertura("v1.6.0", "remoção", saida=tty, erro=tty)
             == ui.marca(" >_ ", tty, tty) + " " + ui.destaque("prumo", tty, tty) + " v1.6.0 · remoção")
    abertura_remover = ui.abertura(AQUI, "v1.6.0", "remoção do ambiente de IA", saida=sem, erro=sem)
    conferir("abertura: o fluxo de remoção também identifica a operação atual",
             "Remoção do ambiente de IA" in "\n".join(abertura_remover))
    with mock.patch.dict(os.environ, {"COLORTERM": "truecolor"}):
        abertura_cor = ui.abertura(AQUI, "v1.6.0", "diagnóstico e atualização do ambiente de IA",
                                   saida=tty, erro=tty)
    texto_cor = "\n".join(abertura_cor)
    conferir("abertura: marca e hierarquia têm cor no TTY",
             "\x1b[" in texto_cor and "Diagnóstico e atualização" in ui.sem_ansi(texto_cor)
             and "AGENTES SUPORTADOS" in ui.sem_ansi(texto_cor))
    conferir("abertura: o título é o logo do site, a placa >_ e o nome em negrito",
             "\x1b[1;38;2;17;17;16;48;2;255;230;0m >_ \x1b[0m \x1b[1mprumo\x1b[0m" in abertura_cor[0]
             and ui.sem_ansi(abertura_cor[0]).startswith("╭─  >_  prumo · v1.6.0 ─"))
    conferir("abertura: sem matiz fora da paleta do site (só tinta, cinza e o amarelo da placa)",
             not re.search(r"\x1b\[[0-9;]*38;2;(122;162;247|187;154;247)", texto_cor))
    conferir("abertura: cor não altera a largura das linhas",
             all(len(ui.sem_ansi(l)) <= 80 for l in abertura_cor))
    with mock.patch.dict(os.environ, {"COLUMNS": "60", "COLORTERM": "", "TERM": "xterm-256color"}):
        abertura_estreita = ui.abertura(AQUI, "v1.6.0", "instalação do ambiente de IA",
                                        saida=tty, erro=tty)
    conferir("abertura: conteúdo se envolve num terminal de 60 colunas",
             all(len(ui.sem_ansi(l)) <= 60 for l in abertura_estreita))

    # --- barra ---
    conferir("barra: vazia, cheia e no meio (ASCII sem TTY)",
             ui.barra(0, 4, 10, sem, sem) == "----------  0/4"
             and ui.barra(4, 4, 10, sem, sem) == "##########  4/4"
             and ui.barra(2, 4, 10, sem, sem) == "#####-----  2/4")
    barra_cor = ui.barra(1, 2, 10, tty, tty)
    conferir("barra: colorida em TTY, com a contagem", "\x1b[" in barra_cor and barra_cor.endswith("1/2"))

    # --- símbolo ---
    conferir("símbolos: ✓ ! ✗ ◆ ◇",
             ui.simbolo("ok") == "✓" and ui.simbolo("aviso") == "!"
             and ui.simbolo("erro") == "✗" and ui.simbolo("feito") == "◆"
             and ui.simbolo("andamento") == "◇")

    # --- largura ---
    with mock.patch.dict(os.environ, {"COLUMNS": "40"}):
        conferir("largura: piso 60 no TTY", ui.largura(tty) == 60)
    with mock.patch.dict(os.environ, {"COLUMNS": "500"}):
        conferir("largura: teto 100 no TTY", ui.largura(tty) == 100)
    with mock.patch.dict(os.environ, {"COLUMNS": "72"}):
        conferir("largura: segue o terminal no TTY", ui.largura(tty) == 72)
    with mock.patch.dict(os.environ, {"COLUMNS": "91", "NO_COLOR": "1"}):
        conferir("largura: mantém a largura real com NO_COLOR", ui.largura(tty) == 91)
    with mock.patch.dict(os.environ, {"COLUMNS": "88", "TERM": "dumb"}):
        conferir("largura: mantém a largura real com TERM=dumb", ui.largura(tty) == 88)
    with mock.patch.dict(os.environ, {"COLUMNS": "40"}):
        conferir("largura: sem TTY é 80 fixo", ui.largura(sem) == 80)

    # --- envolver ---
    texto = " ".join("palavra%d" % n for n in range(20))
    linhas = ui.envolver(texto, recuo=4, largura=40)
    conferir("envolver: nenhuma linha passa da largura", all(len(l) <= 40 for l in linhas))
    conferir("envolver: não quebra palavra",
             all(l.strip() == "" or l.strip() in texto for l in linhas))
    conferir("envolver: as continuações trazem o recuo",
             all(l.startswith("    ") for l in linhas[1:]))
    conferir("envolver: a primeira linha não traz o recuo", not linhas[0].startswith(" "))
    conferir("envolver: palavra maior que a linha fica inteira",
             ui.envolver("x" * 60, largura=40) == ["x" * 60])
    conferir("envolver: texto curto sai numa linha", ui.envolver("curto", largura=40) == ["curto"])
    conferir("envolver: texto vazio sai vazio", ui.envolver("", largura=40) == [""])

    # --- passo ---
    conferir("passo: (1/5) formatado", ui.passo(1, 5) == "(1/5) ")

    # --- etapas ---
    itens = [{"tipo": "ok", "rotulo": "ignore configurado", "valor": "maquina"},
             {"tipo": "ok", "rotulo": "trava de commit", "valor": "core.hooksPath"},
             {"tipo": "aviso", "rotulo": "pendências", "valor": "4 para o agente"}]
    linhas = ui.etapas(itens, saida=sem, erro=sem)
    conferir("etapas: uma linha por item", len(linhas) == 3)
    conferir("etapas: símbolo na frente de cada linha",
             linhas[0].startswith("✓") and linhas[2].startswith("!"))
    colunas = [l.index(v) for l, v in zip(linhas, ("maquina", "core.hooksPath", "4 para o agente"))]
    conferir("etapas: o valor entra na mesma coluna em todos", len(set(colunas)) == 1)
    conferir("etapas: linha longa envolve e continua alinhada",
             len(ui.etapas([{"tipo": "ok", "rotulo": "r", "valor": texto}],
                           saida=sem, erro=sem)) > 1)
    conferir("etapas: sem valor sai só o rótulo",
             ui.etapas([{"tipo": "ok", "rotulo": "sozinho", "valor": ""}], saida=sem, erro=sem)
             == ["✓ sozinho"])
    conferir("etapas: lista vazia sai vazia", ui.etapas([], saida=sem, erro=sem) == [])
    conferir("etapas: já estava sai com ·, e o plano com ○, nunca com o ✓ do que foi escrito",
             ui.etapas([{"tipo": "ja", "rotulo": "pasta", "valor": "a"},
                        {"tipo": "plano", "rotulo": "pasta", "valor": "b"}], saida=sem, erro=sem)
             == ["· pasta  a", "○ pasta  b"])
    conferir("etapas: o tipo erro sai com ✗, sem o parâmetro erro esconder a tinta",
             ui.etapas([{"tipo": "erro", "rotulo": "copia", "valor": "a.txt"}], saida=sem, erro=sem)
             == ["✗ copia  a.txt"])

    # --- pendências ---
    ps = [{"categoria": "agente", "onde": ".claude/settings.json", "texto": "preencha as lacunas"},
          {"categoria": "módulo", "onde": None, "texto": "decida o opcional release"},
          {"onde": "x.md", "texto": "sem categoria"}]
    linhas = ui.pendencias(ps, largura=80)
    conferir("pendências: numeradas na ordem, com a categoria em palavra e sem passo",
             linhas[0] == "1. agente  .claude/settings.json: preencha as lacunas"
             and linhas[1] == "2. módulo  decida o opcional release"
             and linhas[2] == "3. x.md: sem categoria" and not any("passo" in l for l in linhas))
    conferir("pendências: uma linha por pendência curta", len(linhas) == 3)
    longa = [{"categoria": "agente", "onde": None,
              "texto": " ".join("palavra%d" % n for n in range(20))}]
    linhas = ui.pendencias(longa, largura=60)
    conferir("pendências: nenhuma linha passa da largura", all(len(l) <= 60 for l in linhas))
    conferir("pendências: a continuação tem o recuo fixo do número",
             all(l.startswith("   palavra") for l in linhas[1:]) and len(linhas) > 1)
    conferir("pendências: sem quebrar palavra",
             all(l.strip().startswith("palavra") for l in linhas[1:]))
    caminho = "/".join(["diretorio-longo"] * 5) + "/arquivo.md"
    linhas = ui.pendencias([{"categoria": "agente", "onde": caminho, "texto": "preencha"}], largura=60)
    conferir("pendências: caminho comprido quebra depois de uma /, sem perder nada",
             all(len(l) <= 60 for l in linhas) and caminho in "".join(l.strip() for l in linhas[:-1])
             and linhas[-1] == "   preencha")
    casa = os.path.expanduser("~")
    memoria = os.path.join(casa, ".claude", "projects", "-" + "-".join(["pasta"] * 8), "memory", "MEMORY.md")
    linhas = ui.pendencias([{"categoria": "memória", "onde": memoria,
                             "texto": "escreva MEMORY.md na memória do projeto"}], largura=60)
    conferir("pendências: o onde comprido vai sozinho, com ~, e o texto desce com o recuo fixo",
             linhas[0].startswith("1. memória  ~/.claude/") and all(len(l) <= 60 for l in linhas)
             and linhas[-1] == "   escreva MEMORY.md na memória do projeto")
    conferir("curto: a pasta pessoal vira ~, e o resto fica como está",
             ui.curto(os.path.join(casa, "x")) == "~/x" and ui.curto("/outro/x") == "/outro/x"
             and ui.curto(casa + "-vizinha/x") == casa + "-vizinha/x")
    conferir("envolver: caminho que não cabe quebra depois de uma /",
             ui.envolver("ver " + caminho, recuo=2, largura=40)[0] == "ver diretorio-longo/diretorio-longo/"
             and all(len(l) <= 40 for l in ui.envolver("ver " + caminho, recuo=2, largura=40)))
    conferir("caixa: linha que já cabe não é reenvolvida, e o recuo dela fica",
             "|    continuação recuada" in "\n".join(ui.caixa("T", ["1. item", "   continuação recuada"],
                                                              largura_max=40, saida=sem, erro=sem)))

    # --- spinner ---
    erro = Falsa(True)
    giro = ui.Spinner(saida=erro, erro=erro)
    giro.start("peças do kit")
    time.sleep(0.35)
    giro.stop()
    conferir("spinner: escreve e limpa em TTY", "\r" in erro.texto and "\x1b[K" in erro.texto)
    conferir("spinner: um frame do giro passou pela tela",
             any(f in erro.texto for f in ui.FRAMES))
    mudo = Falsa(False)
    silencio = ui.Spinner(saida=mudo, erro=mudo)
    silencio.start("peças do kit")
    time.sleep(0.2)
    silencio.stop()
    conferir("spinner: fora de TTY não escreve nada", mudo.texto == "")
    # o spinner escreve no erro: quem manda é a stream onde ele escreve, não o stdout
    erro_tty = Falsa(True)
    so_erro = ui.Spinner(saida=sem, erro=erro_tty)
    so_erro.start("peças do kit")
    time.sleep(0.25)
    so_erro.stop()
    conferir("spinner: stdout em pipe e stderr TTY ainda gira no stderr", erro_tty.texto != "")
    sem_erro = Falsa(False)
    so_stdout = ui.Spinner(saida=tty, erro=sem_erro)
    so_stdout.start("peças do kit")
    time.sleep(0.2)
    so_stdout.stop()
    conferir("spinner: stderr em pipe não gira, mesmo com stdout TTY", sem_erro.texto == "")

    sem_cores_extras()
    print("ui: %d falha(s)   (%d ok)" % (len(FALHAS), len(RESULTADOS) - len(FALHAS)))
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
