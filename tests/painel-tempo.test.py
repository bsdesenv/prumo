#!/usr/bin/env python3
"""Prova o que o painel custa: o que os ganchos somam a um commit, a uma tarefa entregue e ao fim de uma resposta, e
quanto leva um redesenho de projeto grande.

Roda sozinho no portão, porque mede contra teto. Os ganchos dos assistentes vêm do painel-assistentes, e a banca e o
clone do kit, do painel-gatilhos.
Uso: python3 tests/painel-tempo.test.py
"""
import importlib.util
import json
import os
import statistics
import sys
import tempfile
import time

AQUI = os.path.dirname(os.path.realpath(__file__))
sys.dont_write_bytecode = True
_modulo = importlib.util.spec_from_file_location("assistentes", os.path.join(AQUI, "painel-assistentes.test.py"))
a = importlib.util.module_from_spec(_modulo)
_modulo.loader.exec_module(a)
g, banca = a.g, a.banca
PARES = 20


def custo():
    """o gatilho custa até 50 ms, medido em pares"""
    with g.projeto() as p:
        painel = g.Painel(p)
        # sem a peça, o gancho é o de antes do painel: a diferença é o custo inteiro
        peca = os.path.join(p.pasta, "spec", "_fontes", "hooks", "aviso-painel")
        desenhos = []

        def commit(ligado):
            if not ligado:
                os.rename(peca, peca + ".fora")
            antes = os.stat(painel.readme).st_ino
            inicio = time.perf_counter()
            codigo, saida = painel.commit()
            durou = time.perf_counter() - inicio
            assert codigo == 0, saida[-400:]
            assert painel.quieto()
            if ligado:
                desenhos.append(os.stat(painel.readme).st_ino != antes)
            else:
                os.rename(peca + ".fora", peca)
            return durou

        diferencas = []
        for i in range(PARES):
            medidos = {ligado: commit(ligado) for ligado in ((True, False) if i % 2 else (False, True))}
            diferencas.append(medidos[True] - medidos[False])
        mediana = statistics.median(diferencas) * 1000
        g.conferir("o gatilho custa até 50 ms, medido em pares", mediana <= 50 and len(desenhos) == PARES
                   and all(desenhos), (mediana, desenhos))
        print("o gancho soma %.1f ms ao commit (mediana de %d pares)" % (mediana, PARES))


def assistentes():
    """O que a tarefa entregue e o fim da resposta somam: com o aviso e sem ele, em pares."""
    with banca.Maquina(kit=g.KIT) as m:
        p = banca.montar(m, "junto")
        painel = g.Painel(p)
        peca = os.path.join(p.pasta, a.GANCHO)
        sem_plugin = os.path.join(m.raiz, "sem-plugin.mjs")
        g.escrever(sem_plugin, "export const AvisoPainel = async () => "
                               '({ event: async () => {}, "tool.execute.before": async () => {} })\n')

        def claude(evento, ligado):
            if not ligado:
                os.rename(peca, peca + ".fora")
            inicio = time.perf_counter()
            saida = a.gancho(p, evento)
            durou = (time.perf_counter() - inicio) * 1000
            if not ligado:
                os.rename(peca + ".fora", peca)
            assert saida == (0, ""), saida
            return durou

        def opencode(momento, ligado):
            saida = a.sonda(p, momento, plugin="" if ligado else sem_plugin)
            assert a.quieta(saida), saida
            return json.loads(saida[1])["ms"]  # só a chamada: o arranque do node fica de fora

        for quem, medir, momento, qual in (("Claude Code", claude, "PreToolUse", "a tarefa entregue"),
                                           ("Claude Code", claude, "Stop", "o fim da resposta"),
                                           ("OpenCode", opencode, "task", "a tarefa entregue"),
                                           ("OpenCode", opencode, "session.idle", "o fim da resposta")):
            diferencas, desenhos = [], []
            for i in range(PARES):
                medidos = {}
                for ligado in ((True, False) if i % 2 else (False, True)):
                    antes = os.stat(painel.readme).st_ino
                    medidos[ligado] = medir(momento, ligado)
                    if ligado:
                        desenhos.append(g.esperar(lambda: os.stat(painel.readme).st_ino != antes))
                        assert painel.quieto()
                diferencas.append(medidos[True] - medidos[False])
            mediana = statistics.median(diferencas)
            g.conferir("o gatilho custa até 50 ms, medido em pares: %s no %s" % (qual, quem),
                       mediana <= 50 and len(desenhos) == PARES and all(desenhos), (mediana, desenhos))
            print("%s no %s: o aviso soma %.1f ms (mediana de %d pares)" % (qual, quem, mediana, PARES))


def grande():
    with banca.Maquina(kit=g.KIT) as m:
        p = m.projeto("grande")
        for i in range(80):
            p.escrever("docs/plans/2812%02d-p%02d.md" % (i % 28 + 1, i), banca.texto_do_plano(
                "Plano %d" % i, tarefas=10, prontas=10 if i < 70 else 3, primeira=i * 10 + 1,
                status="concluído" if i < 70 else "em-implementacao"))
        p.guardar("docs(plans): os planos", de_antes=True)
        painel = g.Painel(p)

        def redesenho():
            antes = os.stat(painel.readme).st_ino
            inicio = time.perf_counter()
            p.rodar(sys.executable, "-I", painel.codigo, "git", "0")
            durou = time.perf_counter() - inicio
            assert os.stat(painel.readme).st_ino != antes, g.ler(os.path.join(painel.guarda, "erro.txt"))
            return durou

        os.remove(os.path.join(painel.guarda, "lidos.json"))
        do_zero = redesenho()
        g.conferir("80 planos do zero em até 4 s", do_zero <= 4, do_zero)
        rel = "docs/plans/281201-p00.md"
        p.escrever(rel, p.ler(rel).replace("# Plano 0", "# Plano mudado"))
        mudado = redesenho()
        g.conferir("80 planos com um mudado em até 1,5 s", mudado <= 1.5, mudado)
        print("80 planos: %.2f s do zero, %.2f s com um mudado" % (do_zero, mudado))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="painel tempo é-") as caixa:
        tempfile.tempdir = os.path.realpath(caixa)
        g.KIT = g.clonar_o_kit(tempfile.tempdir)
        for grupo in (custo, assistentes, grande):
            g.rodar_o_grupo(grupo)
    print("painel-tempo: %d de %d" % (g.TOTAL - len(g.FALHAS), g.TOTAL))
    sys.exit(1 if g.FALHAS else 0)
