"""O que o protótipo faz com os comandos do Contexto do plano (sondas-contexto.txt). Só lê o texto; nenhum é executado."""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "clone/pecas/claude/hooks/guarda"))
import dados  # noqa: E402
import destrutivo  # noqa: E402

REGRAS, PROGRAMAS = destrutivo.carregar(), dados.carregar()[0]
with open(os.path.join(AQUI, "sondas-contexto.txt"), encoding="utf-8") as f:
    for linha in f:
        c = linha.rstrip("\n").replace("\\n", "\n")
        m = destrutivo.julga(c, AQUI, REGRAS, PROGRAMAS)
        print("%s %s%s" % ("BARRA" if m else "passa", linha.rstrip("\n"), "  -> " + m if m else ""))
