"""prumo problemas: a lista dos problemas de instalar, atualizar e remover, com o que fazer.

Uso:
  python3 problemas.py                 lista os problemas, agrupados por etapa
  python3 problemas.py <id>            o roteiro completo de um problema
  python3 problemas.py --markdown      gera o PROBLEMAS.md
  python3 problemas.py --verificar     confere se o PROBLEMAS.md está em dia

Saídas: 0 deu certo; 1 id desconhecido ou PROBLEMAS.md desatualizado; 2 uso errado.
"""
import argparse
import os
import sys

KIT = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, KIT)  # o instalador/ é do kit, mesmo quando o script é chamado por link
from instalador import problemas  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="prumo problemas",
        description="Lista os problemas de instalar, atualizar e remover, com causa e comando.",
        epilog="exemplos:\n"
               f"  {problemas.NPX} problemas\n"
               f"  {problemas.NPX} problemas editada\n"
               f"  {problemas.NPX} problemas --verificar",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("id", nargs="?", help="o id do problema; sem ele, a lista")
    ap.add_argument("--markdown", action="store_true", help="imprime o PROBLEMAS.md gerado")
    ap.add_argument("--verificar", action="store_true", help="confere o PROBLEMAS.md em disco")
    a = ap.parse_args(argv)

    if a.markdown:
        sys.stdout.write(problemas.markdown())
        return 0
    if a.verificar:
        caminho = os.path.join(KIT, "PROBLEMAS.md")
        try:
            with open(caminho, encoding="utf-8") as f:
                atual = f.read()
        except OSError:
            atual = ""
        if atual != problemas.markdown():
            print("problemas: PROBLEMAS.md desatualizado; rode python3 problemas.py --markdown > PROBLEMAS.md",
                  file=sys.stderr)
            return 1
        print("problemas: PROBLEMAS.md em dia")
        return 0
    if a.id:
        texto = problemas.detalhar(a.id)
        if texto is None:
            print("problemas: %r não existe; veja a lista com %s" % (a.id, problemas.dica()),
                  file=sys.stderr)
            return 1
        sys.stdout.write(texto)
        return 0
    sys.stdout.write(problemas.listar())
    return 0


if __name__ == "__main__":
    sys.exit(main())
