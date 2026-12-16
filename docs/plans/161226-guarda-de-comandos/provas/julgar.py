"""Julga cada linha `B|P|L <comando>` de um arquivo pela guarda nova e mostra só o que diverge (L sempre aparece).

Uso: python3 -I julgar.py <pasta da guarda> <arquivo de casos>"""
import os
import sys

G = os.path.abspath(sys.argv[1])
CASOS = os.path.abspath(sys.argv[2])
sys.path.insert(0, G)
os.chdir(G)
import destrutivo  # noqa: E402
import leitor  # noqa: E402
import segredo  # noqa: E402
import usos  # noqa: E402

REGRAS = destrutivo.carregar()


def veredito(cmd):
    try:
        r = destrutivo.julga(usos.usos(cmd), REGRAS)
    except leitor.NaoLi as e:
        return "não leu: %s" % e
    return (r.id if r else None) or segredo.julga(cmd, usos.usos)


erros = total = 0
for linha in open(CASOS, encoding="utf-8"):
    linha = linha.rstrip("\n")
    if not linha.strip() or linha.startswith("#"):
        continue
    esperado, cmd = linha.split(" ", 1)
    v = veredito(cmd)
    if esperado == "L":
        print("L  %-7s %-40s | %s" % ("BARRA" if v else "PASSA", str(v or "")[:40], cmd))
        continue
    total += 1
    if bool(v) != (esperado == "B"):
        erros += 1
        print("X  %-7s %-40s | %s" % ("BARRA" if v else "PASSA", str(v or "")[:40], cmd))
print("%d errados de %d" % (erros, total))
