"""Tela da apresentação da atualização: o diagnóstico no fio, o detalhe por arquivo, o fim com o veredito
e a frase para o agente.

O terminal e a caixa vêm pelo `ui_mod`, que quem chama passa; sem terminal, o detalhe sai como veio, para a
saída de máquina. O kit vem de `fonte.KIT` na hora da chamada, nunca por import de nome. A decisão de cada
estado fica no núcleo: aqui se conta e se escreve.
"""
import sys

from instalador import respostas, ui
from instalador.borda import fonte
from instalador.tela import fim


def _conta(itens, estados):
    return sum(1 for item in itens if item["estado"] in estados)

def imprimir_detalhe(prefixo, corpo, ui_mod):
    """Uma linha fora de caixa nos limites da caixa, com a continuação alinhada ao prefixo.

    Sem UI (pipe), a linha sai exatamente como veio: a saída de máquina não depende do terminal.
    A palavra que não cabe inteira fica inteira, como na caixa: não se corta caminho.
    """
    if ui_mod is None or not ui_mod.em_terminal():
        print(prefixo + corpo)
        return
    # No terminal, a linha corre na corda do fio: a margem do prefixo vira "  │  ".
    frente = prefixo[2:] if prefixo.startswith("  ") else prefixo
    recuo = len(ui_mod.sem_ansi(frente))
    quebras = ui_mod.envolver(corpo, recuo=recuo, largura=max(20, ui_mod.largura() - ui_mod.RECUO))
    print(ui_mod.trilho(frente + quebras[0]))
    for linha in quebras[1:]:
        print(ui_mod.trilho(linha))

def imprimir_resumo_tty(ui_mod, itens, aplicadas, aplicar):
    """O diagnóstico no fio, antes do detalhe por arquivo: as peças contadas por estado."""
    em_dia = _conta(itens, ("ok",))
    disponiveis = _conta(itens, ("defasada", "falta", "modo", "aposentada"))
    revisao = _conta(itens, ("editada", "sobra"))
    fora = _conta(itens, ("fora",))
    linhas = []
    if aplicar and aplicadas:
        linhas.append(ui_mod.ok("✓") + " " + ui_mod.plural(aplicadas, "peça aplicada", "peças aplicadas")
                      + " nesta execução")
    if em_dia:
        linhas.append(ui_mod.ok("✓") + " " + ui_mod.plural(em_dia, "peça em dia", "peças em dia"))
    if disponiveis:
        linhas.append(ui_mod.aviso("!") + " " + ui_mod.plural(disponiveis, "atualização disponível",
                                                              "atualizações disponíveis"))
    if revisao:
        acao = ("mantida, fica desatualizada" if revisao == 1 else "mantidas, ficam desatualizadas") if aplicar \
            else "o --aplicar pergunta se troca pela do kit"
        linhas.append(ui_mod.aviso("!") + " " + ui_mod.plural(revisao, "peça editada no projeto",
                                                              "peças editadas no projeto") + "; " + acao)
    if fora:
        linhas.append(ui_mod.fraco("· %d fora do escopo dos agentes detectados" % fora))
    if not linhas:
        linhas.append(ui_mod.ok("✓") + " nenhuma peça precisa de alteração para os agentes detectados")
    print(ui_mod.trilho())
    print(ui_mod.passo_feito("Diagnóstico"))
    for linha in linhas:
        print(ui_mod.trilho(linha))

def imprimir_final_tty(ui_mod, itens, pendentes, avisos, aplicadas, aplicar, trabalho=(), frase=("", ""), notas=0):
    """O fim do fio: o peso com o veredito e, embaixo, o que fazer. trabalho e frase: o trabalho do agente, quando há,
    e o par de frase_de_atualizacao.
    notas: os avisos que saíram na tela e não seguram a saída; com eles, o fim não diz "nada pendente"."""
    total_pendencias = len(pendentes) + len(avisos)
    disponiveis = _conta(itens, ("defasada", "falta", "modo", "aposentada"))
    revisao = _conta(itens, ("editada", "sobra"))
    abaixo = []
    if total_pendencias:
        titulo = "Revisão necessária"
        resumo = ui_mod.plural(total_pendencias, "item precisa", "itens precisam") + " de atenção"
        if not aplicar and disponiveis:
            abaixo.append("Rode de novo com --aplicar para trazer as mudanças disponíveis.")
        if revisao and aplicar:
            abaixo.append("As peças mantidas ficam desatualizadas. Para trocar, rode de novo e escolha trocar.")
        elif revisao:
            abaixo.append("O --aplicar pergunta, peça por peça, se troca pela versão do kit.")
        elif aplicar:
            abaixo.append("O detalhe acima diz o que restou e como resolver.")
    else:
        titulo = "Atualização concluída" if aplicar else "Diagnóstico concluído"
        sobre_avisos = "com %s acima" % ui_mod.plural(notas, "aviso", "avisos")
        if aplicar and aplicadas:
            resumo = ui_mod.plural(aplicadas, "peça aplicada", "peças aplicadas") + ", " + (
                sobre_avisos if notas else "nada pendente")
        else:
            resumo = "as peças estão em dia, " + sobre_avisos if notas else "nada pendente para os agentes detectados"
    if trabalho:
        abaixo.append("Falta o trabalho do agente: %s. %s" % (" e ".join(trabalho), frase[0]))
    print(ui_mod.trilho())
    print(ui_mod.peso(ui_mod.destaque(titulo) + "  " + ui_mod.fraco(resumo)))
    recuo = " " * ui_mod.RECUO
    for texto in abaixo:
        for linha in ui_mod.envolver(texto, largura=max(20, ui_mod.largura() - ui_mod.RECUO)):
            print(recuo + linha)
    if trabalho:
        print(recuo + ui_mod.acento(frase[1]))

def frase_de_atualizacao(proj, chamada, tela):
    """A passagem para o agente continuar, o mesmo par do instalar: no terminal de quem não tem nenhum dos
    assistentes do projeto, a frase completa."""
    runtimes = respostas.ler_kit_json(proj).get("runtimes")
    completa = ui.em_terminal(sys.stdout) and fim.sem_assistente(runtimes if isinstance(runtimes, list) else None)
    return fim.passagem(proj, chamada, fonte.KIT, tela, "atualização", completa)
