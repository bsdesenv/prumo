#!/usr/bin/env python3
"""Prova que todo `problemas <nome>` citado no CLI e na documentação existe no catálogo.

O nome vale quando o próprio CLI o aceita (problemas.por_id: id ou alias de estado). Cada citação
que não existe sai como FALHA, com o arquivo e a linha. O nome antigo `editada-core` não pode
aparecer em texto versionado do kit: fora de docs/plans (histórico) e dos dois testes que o citam para
provar a ausência (este e o do catálogo). Uso: python3 tests/doc-comandos.test.py [RAIZ]; sem RAIZ, testa o kit em que o
teste está.
"""
import os
import re
import subprocess
import sys

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
RAIZ = os.path.realpath(sys.argv[1]) if len(sys.argv) > 1 else AQUI
sys.path.insert(0, RAIZ)

from instalador import problemas  # noqa: E402

ARQUIVOS = ["bin/prumo.mjs", "PROBLEMAS.md", "README.md", "ATUALIZAR.md", "COMO-REPLICAR.md",
            "docs/DOCUMENTACAO.md"]
# A forma do pacote (npx @bsdesenv/prumo[@versão] problemas X), a do comando local (prumo problemas X)
# e a do motor (problemas.py X).
CITACOES = [
    re.compile(r"@bsdesenv/prumo(?:@[\d.]+)?[ \t]+problemas[ \t]+([a-z][a-z0-9-]*)"),
    re.compile(r"(?<![\w@/-])prumo[ \t]+problemas[ \t]+([a-z][a-z0-9-]*)"),
    re.compile(r"problemas\.py[ \t]+([a-z][a-z0-9-]*)"),
]
ANTIGO = "editada-core"
ESTE = os.path.realpath(__file__)
# o teste do catálogo cita o nome antigo para provar que ele saiu (por_id(...) is None)
PROVAS_DA_AUSENCIA = {"tests/problemas.test.py"}

FALHAS = []
TOTAL = 0


def conferir(nome, ok):
    global TOTAL
    TOTAL += 1
    if not ok:
        FALHAS.append(nome)
        print("FALHA  " + nome)


def arquivos_do_kit():
    """Os arquivos versionados do kit (fora do histórico em docs/plans e das provas da ausência)."""
    try:
        saida = subprocess.run(["git", "-C", RAIZ, "ls-files"], capture_output=True, text=True, check=True)
        caminhos = saida.stdout.splitlines()
    except (OSError, subprocess.CalledProcessError):
        caminhos = [os.path.relpath(os.path.join(a, n), RAIZ)
                    for a, _, ns in os.walk(RAIZ) for n in ns if ".git" not in a.split(os.sep)]
    for rel in caminhos:
        if rel.startswith("docs/plans/") or rel in PROVAS_DA_AUSENCIA:
            continue
        if os.path.realpath(os.path.join(RAIZ, rel)) != ESTE:
            yield rel


def textos_do_kit():
    """Os textos do kit, como (caminho relativo, conteúdo); o que não é texto fica de fora."""
    for rel in arquivos_do_kit():
        try:
            with open(os.path.join(RAIZ, rel), encoding="utf-8") as f:
                yield rel, f.read()
        except (UnicodeDecodeError, OSError):
            continue


achados = set()
lidos = {}
for rel in ARQUIVOS:
    caminho = os.path.join(RAIZ, rel)
    if not os.path.isfile(caminho):
        conferir(f"{rel} existe", False)
        continue
    with open(caminho, encoding="utf-8") as f:
        texto = f.read()
    lidos[rel] = texto
    for n, linha in enumerate(texto.splitlines(), 1):
        for padrao in CITACOES:
            for m in padrao.finditer(linha):
                achados.add((rel, n, m.group(1)))

conferir(f"há citações de `problemas <nome>` (o teste não é vazio): {len(achados)}", len(achados) >= 3)
for rel, n, nome in sorted(achados):
    conferir(f"{rel}:{n} `problemas {nome}` existe no catálogo", problemas.por_id(nome) is not None)

for rel in ("PROBLEMAS.md", "bin/prumo.mjs"):
    conferir(f"{rel} manda rodar `problemas editada`", bool(re.search(
        r"@bsdesenv/prumo(?:@[\d.]+)? problemas editada\b", lidos.get(rel, ""))))

citam_antigo = [rel for rel, texto in textos_do_kit() if ANTIGO in texto]
conferir(f"`{ANTIGO}` não aparece em texto do kit: {', '.join(citam_antigo) or 'nenhum'}",
         not citam_antigo)

print(f"doc-comandos: {TOTAL - len(FALHAS)} passaram, {len(FALHAS)} falharam")
sys.exit(1 if FALHAS else 0)
