#!/usr/bin/env python3
"""Prova o que o painel custa: o que o gancho soma a um commit e quanto leva um redesenho de projeto grande.

Roda sozinho no portão, porque mede contra teto. Os ganchos, a banca e o clone do kit vêm do painel-gatilhos.
Uso: python3 tests/painel-tempo.test.py
"""
import importlib.util
import os
import statistics
import sys
import tempfile
import time

AQUI = os.path.dirname(os.path.realpath(__file__))
sys.dont_write_bytecode = True
_modulo = importlib.util.spec_from_file_location("gatilhos", os.path.join(AQUI, "painel-gatilhos.test.py"))
g = importlib.util.module_from_spec(_modulo)
_modulo.loader.exec_module(g)
banca = g.banca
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


def grande():
    with banca.Maquina(kit=g.KIT) as m:
        p = m.projeto("grande")
        for i in range(80):
            p.escrever("docs/plans/2812%02d-p%02d.md" % (i % 28 + 1, i), banca.texto_do_plano(
                "Plano %d" % i, tarefas=10, prontas=10 if i < 70 else 3, primeira=i * 10 + 1,
                status="concluído" if i < 70 else "em-implementacao"))
        p.guardar("docs(plans): os planos")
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
        for grupo in (custo, grande):
            g.rodar_o_grupo(grupo)
    print("painel-tempo: %d de %d" % (g.TOTAL - len(g.FALHAS), g.TOTAL))
    sys.exit(1 if g.FALHAS else 0)
