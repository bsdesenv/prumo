#!/usr/bin/env python3
"""A volta com ← tira da tela o que vai sair de novo, e só isso.

Roda em pty e lê o texto que sobra visível (driver.tela aplica a quebra, a rolagem, o subir do cursor e o
apagar). A prova de cada volta é a mesma: acima da pergunta reaberta está exatamente o que estava da
primeira vez. Onde não se sabe contar (algo alheio no meio, largura mudada, TERM=dumb), nada se apaga.

Mutações que o deixam vermelho: o apagar_desde do terminal.py vira nada; a conta ignora a quebra.
"""
import fcntl
import json
import os
import struct
import subprocess
import sys
import termios
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(AQUI)
sys.path.insert(0, os.path.join(AQUI, "instalar-auditoria"))
sys.path.insert(0, KIT)

import driver  # noqa: E402
import medir  # noqa: E402
from instalador import terminal  # noqa: E402

FALHAS, TOTAL = [], []
ANTES = "antes-do-prumo"  # o que a pessoa já tinha no terminal

FILHO = r'''
import sys
sys.path.insert(0, {kit!r})
from instalador import perguntas, terminal

OPCOES = [{{"valor": "a", "rotulo": "A"}}]
cena = sys.argv[1]
if cena == "lote":
    itens = [{{"chave": c, "tipo": "simnao", "titulo": c, "padrao": True, "consentimento": False}}
             for c in ("primeira", "segunda")]
    with terminal.conversa():
        perguntas.perguntar(itens)
else:
    def rodar():
        ponto = terminal.marca()
        terminal.selecionar("Primeira", OPCOES)
        if cena == "print":
            print("aviso alheio", flush=True)
        elif cena == "stderr":
            sys.stderr.write("aviso alheio\n")
        try:
            terminal.selecionar("Segunda", OPCOES, pode_voltar=True)
        except terminal.Voltar:
            terminal.apagar_desde(ponto)
        terminal.selecionar("Depois", OPCOES)

    if cena == "fora":
        rodar()
    else:
        with terminal.conversa():
            rodar()
'''


def conferir(nome, ok, tela=""):
    TOTAL.append(nome)
    print(("ok" if ok else "FALHA").ljust(7) + nome)
    if not ok:
        FALHAS.append(nome)
        print("\n".join("       | " + linha for linha in tela.splitlines()[-40:]))


def acima(tela):
    """O que está na tela acima da pergunta da vez."""
    return tela[:tela.rindex("◆")]


class Corrida:
    """Um comando num pty, lido como o terminal o mostraria."""

    def __init__(self, argv, env, cwd, linhas=60, colunas=80):
        self.linhas, self.colunas, self.repo = linhas, colunas, cwd
        self.sessao = driver.Sessao(["sh", "-c", 'echo %s; exec "$@"' % ANTES, "sh"] + argv, env, cwd,
                                    linhas, colunas)

    def tela(self):
        return driver.tela(self.sessao.bruto, self.linhas, self.colunas)

    def em(self, titulo):
        """Espera a pergunta e devolve a tela com ela."""
        if not self.sessao.esperar_tela() or titulo not in self.sessao.titulo():
            raise AssertionError("esperava %r, veio %r:\n%s" % (titulo, self.sessao.titulo(), self.tela()))
        return self.tela()

    def responder(self, titulo, *teclas):
        tela = self.em(titulo)
        self.sessao.enviar(*teclas)
        return tela


def instalador(runtimes, cena, linhas=60, colunas=80, instalado=None, **ambiente):
    """Roda `cena(corrida)` sobre o instalar, num projeto novo. Com `instalado` (as flags a mais da primeira
    instalação), sobre o --reconfigurar dele."""
    with medir.corrida_nova(runtimes) as (_, repo, env):
        env.update(ambiente)
        comando = [sys.executable, os.path.join(KIT, "instalar.py"), "--projeto", repo]
        if instalado is not None:
            nomes = "claude,opencode" if runtimes == "ambos" else runtimes
            subprocess.run(comando + ["--runtimes", nomes, "--recomendado", "--sem-perguntas"] + instalado, env=env,
                           check=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
            comando.append("--reconfigurar")
        corrida = Corrida(comando, env, repo, linhas, colunas)
        with corrida.sessao:
            cena(corrida)


AGENTES, ENTRADA, EXTRAS = "Quais assistentes", "Como você quer instalar", "Quais extras"
CLAUDE, AMBIENTE, GRUPOS = "Modelos do Claude", "Onde fica o ambiente", "parte por parte"
TRAVA, INSTALAR = "trava de commit", "Instalar agora"
VOLTAR_E_CORRIGIR = ("baixo", "baixo", "enter")


def uma_e_varias(c):
    agentes = c.responder(AGENTES, "enter")
    entrada = c.responder(ENTRADA, "baixo", "enter")
    extras = c.responder(EXTRAS, "enter")
    claude = c.responder(CLAUDE, "enter")
    ambiente = c.responder(AMBIENTE, "enter")
    c.responder(TRAVA, "esquerda")
    tela = c.responder(AMBIENTE, "enter")
    conferir("voltar uma vez: a resposta anterior sai e a pergunta reabre no lugar dela",
             acima(tela) == acima(ambiente), tela)
    c.responder(TRAVA, "esquerda")
    c.responder(AMBIENTE, "esquerda")
    c.responder(CLAUDE, "voltar")  # no formulário, ← troca o valor: quem volta é o ⌫
    tela = c.responder(EXTRAS, "esquerda")
    conferir("voltar três vezes seguidas", acima(tela) == acima(extras), tela)
    tela = c.responder(ENTRADA, "esquerda")
    conferir("voltar à entrada", acima(tela) == acima(entrada), tela)
    tela = c.em(AGENTES)
    conferir("voltar aos agentes, que são de outro lote: só o que veio antes das perguntas fica",
             acima(tela) == acima(agentes) and ANTES in tela and "Projeto conferido" in tela, tela)


def personalizado(c):
    """O ambiente grupo por grupo escreve duas respostas, e a segunda passa das 80 colunas."""
    c.responder(AGENTES, "enter")
    c.responder(ENTRADA, "baixo", "enter")
    c.responder(EXTRAS, "enter")
    c.responder(CLAUDE, "enter")
    ambiente = c.responder(AMBIENTE, ("ir", "Personalizado"), "enter")
    c.responder(GRUPOS, "voltar")
    tela = c.responder(AMBIENTE, "enter")
    conferir("o ⌫ no Personalizado reabre os atalhos sem repetir a resposta deles",
             acima(tela) == acima(ambiente), tela)
    c.responder(GRUPOS, "baixo", "baixo", "direita", "enter")
    tela = c.responder(TRAVA, "esquerda")
    resposta = acima(tela)[tela.rindex("  ◇  Ambiente"):].rstrip().splitlines()
    conferir("a resposta do Personalizado ocupa mais de uma linha em 80 colunas",
             len(resposta) > 1 and len(resposta[0]) == 80, tela)
    tela = c.em(AMBIENTE)
    conferir("a resposta que quebrou sai inteira", acima(tela) == acima(ambiente), tela)


def do_instalar(c):
    """Do "Instalar agora?" até o começo, com o resumo, os avisos e a lista no meio."""
    agentes = c.responder(AGENTES, "enter")
    c.responder(ENTRADA, "baixo", "enter")
    c.responder(EXTRAS, "enter")
    c.responder(CLAUDE, "enter")
    for _ in range(3):  # o mesmo modelo nos três: o resumo ganha os avisos
        c.responder("OpenCode", "baixo", "enter")
    c.responder(AMBIENTE, "enter")
    c.responder(TRAVA, "enter")
    c.responder(INSTALAR, "baixo", "enter")  # ver os arquivos
    tela = c.responder(INSTALAR, *VOLTAR_E_CORRIGIR)
    conferir("antes da volta, o resumo com os avisos e a lista estão na tela",
             "Resumo" in tela and "são o mesmo (google/gemini-mini)" in tela and "spec/_fontes/backup.sh" in tela, tela)
    tela = c.em(AGENTES)
    conferir('do "Instalar agora?" para trás: as respostas, o resumo e a lista saem',
             acima(tela) == acima(agentes), tela)


def baixo(c):
    """12 linhas: a conversa passa da tela, e o que rolou para fora fica."""
    c.responder(AGENTES, "enter")
    c.responder(ENTRADA, "baixo", "enter")
    c.responder(EXTRAS, "esquerda")
    tela = c.responder(ENTRADA, "enter")  # reabre no Personalizar, a resposta dada
    cabecalho = tela[:tela.index("◇  Agentes")]
    conferir("terminal de 12 linhas: a volta de uma resposta a tira, sem tocar no que veio antes",
             ANTES in cabecalho and "Projeto conferido" in cabecalho and "◇  Instalação" not in tela, tela)
    c.responder(EXTRAS, "enter")
    c.responder(CLAUDE, "enter")
    c.responder(AMBIENTE, "enter")
    c.responder(TRAVA, "enter")
    c.responder(INSTALAR, *VOLTAR_E_CORRIGIR)
    tela = c.em(AGENTES)
    conferir("terminal de 12 linhas: voltar do fim não apaga o que rolou para fora nem o que veio antes",
             tela.startswith(cabecalho) and "◇  Agentes" in acima(tela), tela)


def largura(c):
    c.responder(AGENTES, "enter")
    c.responder(ENTRADA, "baixo", "enter")
    c.em(EXTRAS)
    fcntl.ioctl(c.sessao.fd, termios.TIOCSWINSZ, struct.pack("HHHH", 60, 100, 0, 0))
    c.sessao.enviar("esquerda")
    tela = c.em(ENTRADA)
    conferir("largura mudada no meio: fica como está", "◇  Instalação" in acima(tela), tela)


def marcado(tela):
    """A linha do cursor na pergunta da vez."""
    return [linha for linha in tela.splitlines() if "❯" in linha][-1]


def ate_o_ambiente(c, *antes):
    for titulo in (AGENTES,) + antes + (EXTRAS, CLAUDE):
        c.responder(titulo, *(("baixo", "enter") if titulo == ENTRADA else ("enter",)))


def adiado(c):
    """O "decidir depois" do ambiente e da trava volta marcado, pelo ← e pelo Voltar e corrigir."""
    depois = ("ir", "decidir depois")
    ate_o_ambiente(c, ENTRADA)
    c.responder(AMBIENTE, depois, "enter")
    c.responder(TRAVA, "esquerda")
    tela = c.responder(AMBIENTE, "enter")
    conferir("← reabre o ambiente no decidir depois", "decidir depois" in marcado(tela), tela)
    c.responder(TRAVA, depois, "enter")
    c.responder(INSTALAR, *VOLTAR_E_CORRIGIR)
    ate_o_ambiente(c)
    tela = c.responder(AMBIENTE, "enter")
    conferir("Voltar e corrigir reabre o ambiente no decidir depois", "decidir depois" in marcado(tela), tela)
    tela = c.em(TRAVA)
    conferir("Voltar e corrigir reabre a trava no decidir depois", "decidir depois" in marcado(tela), tela)


def reconfigurar(c):
    """Com resposta gravada, decidir depois fica com ela, e a tela diz isso."""
    c.responder(AGENTES, "enter")
    c.responder(EXTRAS, "enter")
    c.responder(CLAUDE, "direita", "direita")  # do opus gravado ao decidir depois
    tela = c.responder(CLAUDE, "esquerda", "esquerda", "enter")
    conferir("no --reconfigurar o decidir depois do modelo diz que fica como está",
             "Fica como está." in tela and "pergunta de novo" not in tela[tela.rindex("◆"):], tela)
    c.responder(AMBIENTE, "enter")
    c.responder(TRAVA, ("ir", "não"), "enter")
    c.responder(INSTALAR, *VOLTAR_E_CORRIGIR)
    ate_o_ambiente(c)
    c.responder(AMBIENTE, ("ir", "decidir depois"))
    tela = c.responder(AMBIENTE, "enter")
    conferir("no --reconfigurar o decidir depois do ambiente diz que fica como está",
             "Fica como está." in tela and "pergunta de novo" not in tela[tela.rindex("◆"):], tela)
    c.responder(TRAVA, ("ir", "decidir depois"))
    tela = c.responder(TRAVA, "enter")
    conferir("no --reconfigurar o decidir depois da trava diz que fica como está",
             "fica como está" in marcado(tela), tela)
    tela = c.em("Nada mudou. Concluir")  # voltou e ficou com o gravado: não há o que instalar
    conferir("e fica: vale a trava gravada, não o não que a pessoa deu antes de voltar",
             "trava ligada" in tela and "trava desligada" not in tela, tela)


def modelo_adiado(c):
    """O modelo deixado para depois volta marcado, pelo ← e pelo Voltar e corrigir, e segue sem gravar."""
    c.responder(AGENTES, "enter")
    c.responder(ENTRADA, "baixo", "enter")
    c.responder(EXTRAS, "enter")
    c.responder(CLAUDE, "direita", "direita", "enter")  # o forte, de opus a decidir depois
    c.responder(AMBIENTE, "esquerda")
    tela = c.responder(CLAUDE, "enter")
    conferir("← reabre o modelo no decidir depois", "decidir depois" in marcado(tela), tela)
    c.responder(AMBIENTE, "enter")
    c.responder(TRAVA, "enter")
    c.responder(INSTALAR, *VOLTAR_E_CORRIGIR)
    c.responder(AGENTES, "enter")
    c.responder(EXTRAS, "enter")
    tela = c.responder(CLAUDE, "enter")
    conferir("Voltar e corrigir reabre o modelo no decidir depois", "decidir depois" in marcado(tela), tela)
    c.responder(AMBIENTE, "enter")
    c.responder(TRAVA, "enter")
    c.responder(INSTALAR, "enter")
    c.sessao.esperar_tela()
    with open(os.path.join(c.repo, "spec", "_fontes", "kit.json"), encoding="utf-8") as f:
        claude = json.load(f)["modelos"]["claude"]
    conferir("e o kit.json fica sem o modelo forte, como o de quem adiou direto",
             sorted(claude) == ["leve", "pleno"], c.tela())


def opencode_adiado(c):
    ate_o_ambiente(c)
    c.responder("modelo forte no OpenCode", ("ir", "decidir depois"), "enter")
    c.responder("modelo médio no OpenCode", "esquerda")
    tela = c.responder("modelo forte no OpenCode", "enter")
    conferir("no OpenCode, ← reabre o modelo gravado no decidir depois, que diz que fica como está",
             "decidir depois" in marcado(tela) and "fica como está" in marcado(tela), tela)


def estreito(c):
    c.responder(AGENTES, "enter")
    tela = c.em(ENTRADA)
    previa = " ".join(tela[tela.index("O recomendado faz isto"):].replace("│", " ").split())
    conferir("em 60 colunas a prévia do Recomendado sai inteira",
             "…" not in previa and "código sem a spec/" in previa, tela)


def dumb(c):
    """Sem mover o cursor, a volta é a do modo de linha, com <, e nada se apaga."""
    def perguntas(n):
        fim = time.time() + 25
        while c.sessao.bruto.count("›".encode()) < n:
            if c.sessao._ler(0.1) == "fim" or time.time() > fim:
                raise AssertionError("esperava a pergunta %d:\n%s" % (n, c.tela()))

    for n, linha in enumerate((b"claude\n", b"<\n"), 1):
        perguntas(n)
        os.write(c.sessao.fd, linha)
    perguntas(3)
    tela = c.tela()
    conferir("TERM=dumb: a volta com < não move o cursor nem apaga",
             b"\x1b[" not in c.sessao.bruto and tela.count("Quais assistentes") == 2, tela)


def filho(cena):
    with medir.corrida_nova("claude") as (_, repo, env):
        c = Corrida([sys.executable, "-c", FILHO.format(kit=KIT), cena], env, repo)
        with c.sessao:
            if cena == "lote":
                primeira = c.responder("primeira", "enter")
                c.responder("segunda", "esquerda")
                tela = c.em("primeira")
                return acima(tela) == acima(primeira), tela
            c.responder("Primeira", "enter")
            c.responder("Segunda", "esquerda")
            tela = c.em("Depois")
            return "◇  Primeira" not in tela, tela


def main():
    instalador("claude", uma_e_varias)
    instalador("claude", personalizado)
    instalador("ambos", do_instalar, linhas=600)
    instalador("claude", baixo, linhas=12)
    instalador("claude", largura)
    instalador("claude", adiado)
    instalador("claude", reconfigurar, instalado=[])
    instalador("claude", modelo_adiado)
    instalador("ambos", opencode_adiado, instalado=["--modelo", "opencode:pleno=google/gemini-mini"])
    instalador("ambos", estreito, colunas=60)
    instalador("claude", dumb, TERM="dumb")

    antes = sys.stdout, sys.stderr
    try:
        with terminal.conversa():
            raise KeyError("no meio da conversa")
    except KeyError:
        pass
    desfeita = (sys.stdout, sys.stderr) == antes
    sys.stdout, sys.stderr = antes
    conferir("exceção dentro da conversa: a vigia do stdout e do stderr é desfeita", desfeita)

    apagou, tela = filho("limpa")
    conferir("sem nada no meio, a resposta sai", apagou, tela)
    for cena, nome in (("print", "um print no meio"), ("stderr", "uma escrita no stderr")):
        apagou, tela = filho(cena)
        conferir("%s: nada se apaga" % nome, not apagou and "aviso alheio" in tela, tela)
    apagou, tela = filho("fora")
    conferir("fora de uma conversa, nada se apaga", not apagou, tela)
    apagou, tela = filho("lote")
    conferir("o lote sem a tela própria também volta sem repetir", apagou, tela)

    print("terminal-volta: %d falha(s)   (%d ok)" % (len(FALHAS), len(TOTAL) - len(FALHAS)))
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
