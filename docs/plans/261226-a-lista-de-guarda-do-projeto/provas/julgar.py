"""O que o protótipo decide sobre cada linha de um arquivo: o segredo, o que apaga e as peças da trava, com o motivo.

Uso: python3 -I -B julgar.py <arquivo, ou - para a entrada padrão>
Um comando por linha, com `\\n` no lugar da quebra. Na linha que começa por B (tem de barrar), P (tem de passar) ou L (passa, e é
limite escrito), só aparece a que diverge, e no fim a conta. Só lê o texto; nenhum comando é executado.
"""
import collections
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
GUARDA = os.path.join(AQUI, "clone/pecas/claude/hooks/guarda")
sys.path.insert(0, GUARDA)
import dados  # noqa: E402
import destrutivo  # noqa: E402
import pecas  # noqa: E402
import segredo  # noqa: E402
import usos  # noqa: E402

PASTA = os.path.join(AQUI, "tmp", "projeto")                # um projeto de mentira, com as peças vazias
os.environ["CLAUDE_PROJECT_DIR"] = PASTA                    # o Claude Code a entrega ao gancho
PROGRAMAS, REGRAS = dados.carregar()[0], destrutivo.carregar()
with open(os.path.join(GUARDA, "dados/pecas.json"), encoding="utf-8") as f:
    TABELA = json.load(f)
for c in TABELA["caminhos"] + [".claude/hooks/guarda/segredo.py", ".claude/agents/pleno.md", "docs/a.md"]:
    c = os.path.join(PASTA, c)
    e_pasta = "." not in os.path.basename(c)[1:]
    os.makedirs(c if e_pasta else os.path.dirname(c), exist_ok=True)
    if not e_pasta:
        open(c, "a", encoding="utf-8").close()

JUIZES = (
    ("segredo", lambda c: segredo.julga(c, PASTA)),
    ("apaga", lambda c: destrutivo.julga(c, PASTA, REGRAS, PROGRAMAS)),
    ("peça", lambda c: pecas.julga(usos.visiveis(c, PASTA, PROGRAMAS), PASTA, PASTA, TABELA)),
)
conta, divergem = collections.Counter(), 0
with (sys.stdin if sys.argv[1] == "-" else open(sys.argv[1], encoding="utf-8")) as f:
    for linha in f:
        linha = linha.rstrip("\n")
        if not linha or linha.startswith("#"):
            continue
        espera, comando = (linha[0], linha[2:]) if linha[:2] in ("B ", "P ", "L ") else ("", linha)
        achado = next(((n, m) for n, juiz in JUIZES for m in [juiz(comando.replace("\\n", "\n"))] if m), None)
        conta[espera] += 1
        if espera and bool(achado) == (espera == "B"):
            continue
        divergem += bool(espera)
        print("%s %s%s" % ("BARRA" if achado else "passa", linha, "  -> %s: %s" % achado if achado else ""))
if set(conta) - {""}:
    print("%s; divergem %d" % (", ".join("%s %d" % p for p in sorted(conta.items())), divergem))
