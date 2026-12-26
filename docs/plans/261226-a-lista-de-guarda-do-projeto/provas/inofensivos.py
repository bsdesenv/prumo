"""Quantos comandos do dia a dia, os das listas da suíte, o protótipo barra. Só lê o texto; nenhum comando é executado."""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "clone/pecas/claude/hooks/guarda"))
import casos  # noqa: E402
import dados  # noqa: E402
import destrutivo  # noqa: E402
import pecas  # noqa: E402
import segredo  # noqa: E402

PASTA = os.path.join(AQUI, "tmp")
REGRAS, (PROGRAMAS, SEGREDOS) = destrutivo.carregar(), dados.carregar()
for nome in ("inofensivos.txt", "citam-env.txt"):
    passam = [c for s, c, _ in casos.ler(os.path.join(AQUI, "clone/tests/guarda/casos", nome)) if s == "P"]
    barrados = [(c, m) for c in passam for m in [segredo.julga(c, PASTA, PROGRAMAS, SEGREDOS) or destrutivo.julga(
        c, PASTA, REGRAS, PROGRAMAS) or pecas.do_comando(c, PASTA)] if m]
    print("%s: %d comandos, %d barrados" % (nome, len(passam), len(barrados)))
    for c, m in barrados:
        print("  ", c[:120].replace("\n", "\\n"), "->", m)
