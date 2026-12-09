#!/usr/bin/env python3
"""Harness da prova de documentação do plano 091226-auditoria-arquitetural (itens A a H).

Roda os quatro testes novos contra uma raiz do kit e confere o portão da versão nela. Uso:

  python3 doc.py RAIZ [TESTES]

RAIZ é o kit a conferir (o principal, ou o clone). TESTES é a pasta do kit que tem os testes novos em
tests/ (padrão: RAIZ). Os testes recebem RAIZ por argumento. A saída não traz caminho absoluto: a raiz
e a pasta dos testes saem como <raiz> e <testes>. Sai 1 se algum teste novo falhar ou o portão da versão
divergir; é isso que se espera do principal antes da correção e do clone depois dela.
"""
import os
import re
import subprocess
import sys

NOVOS = ["doc-comandos", "doc-hooks", "indice-planos", "faixas"]
RAIZ = os.path.realpath(sys.argv[1])
TESTES = os.path.realpath(sys.argv[2]) if len(sys.argv) > 2 else RAIZ
TROCAS = [(RAIZ, "<raiz>"), (TESTES, "<testes>")]


def limpa(texto):
    for caminho, nome in TROCAS:
        texto = texto.replace(caminho, nome)
    return texto


def rodar_novos():
    falhou = []
    for nome in NOVOS:
        r = subprocess.run([sys.executable, "-I", os.path.join(TESTES, "tests", nome + ".test.py"), RAIZ],
                           capture_output=True, text=True)
        print(f"== {nome}.test.py rc={r.returncode}")
        linhas = [l for l in (r.stdout + r.stderr).splitlines() if l.strip()]
        for l in [l for l in linhas if l.startswith("FALHA")][:30]:
            print("   " + limpa(l))
        print("   " + limpa(linhas[-1]) if linhas else "   (sem saída)")
        if r.returncode != 0:
            falhou.append(nome)
    return falhou


def portao_versao():
    with open(os.path.join(RAIZ, "package.json"), encoding="utf-8") as f:
        ver = re.search(r'"version"\s*:\s*"([^"]+)"', f.read()).group(1)
    r = subprocess.run(["sh", "manutencao/verificar-versao.sh", "v" + ver], cwd=RAIZ,
                       capture_output=True, text=True)
    print(f"== verificar-versao.sh v{ver} rc={r.returncode}")
    print("   " + limpa((r.stdout + r.stderr).strip().splitlines()[-1]))
    return r.returncode


falhou = rodar_novos()
rc_versao = portao_versao()
print(f"doc: testes novos com falha: {', '.join(falhou) or 'nenhum'}; portão da versão rc={rc_versao}")
sys.exit(1 if falhou or rc_versao else 0)
