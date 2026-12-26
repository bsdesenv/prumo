"""Os casos das peças da trava (pecas-casos.txt) no protótipo. Só julga texto: nenhum comando é executado."""
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
GUARDA = os.path.join(AQUI, "clone/pecas/claude/hooks/guarda")
sys.path.insert(0, GUARDA)
import dados  # noqa: E402
import pecas  # noqa: E402
import usos  # noqa: E402

PROGRAMAS = dados.carregar()[0]
TABELA = json.load(open(os.path.join(GUARDA, "dados/pecas.json"), encoding="utf-8"))
PASTA = os.path.join(AQUI, "tmp", "projeto-pecas")          # uma árvore de mentira, com os nomes das peças e nada dentro
os.environ["CLAUDE_PROJECT_DIR"] = PASTA                   # o Claude Code a entrega ao gancho
for c in TABELA["caminhos"] + [".claude/agents/pleno.md", ".claude/hooks/guarda/segredo.py", "docs/a.md"]:
    c = os.path.join(PASTA, c.replace("*", "escrita"))
    os.makedirs(c if "." not in os.path.basename(c)[1:] else os.path.dirname(c), exist_ok=True)
    if "." in os.path.basename(c)[1:]:
        open(c, "a", encoding="utf-8").close()


def julga(c, pasta=PASTA):
    lidos = usos.visiveis(c, pasta, PROGRAMAS)
    return pecas.julga(lidos, pasta, pasta, TABELA)


def casos():
    erros = total = 0
    for n, linha in enumerate(open(os.path.join(AQUI, "pecas-casos.txt"), encoding="utf-8"), 1):
        linha = linha.rstrip("\n")
        if not linha or linha.startswith("#"):
            continue
        total += 1
        sentido, c = linha.split(" ", 1)
        motivo = julga(c.replace("\\n", "\n"))
        if (motivo is not None) != (sentido == "B"):
            erros += 1
            print("  DIVERGE %d %s: %s  -> %s" % (n, sentido, c[:110], motivo))
    print("casos à mão: %d, divergem %d" % (total, erros))


casos()
