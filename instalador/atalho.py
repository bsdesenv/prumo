"""O atalho ./prumo na raiz do projeto: o nome dele e a única conta de quando o nome já é da pessoa. Módulo folha:
quem copia, compara ou remove pergunta aqui.
"""
import os

ATALHO = "prumo"
MARCA = b"# prumo:atalho-do-kit"  # a mesma do pecas/scripts/prumo e do bin/prumo.mjs, lida do mesmo jeito
# A linha do instalar e do atualizar quando o nome está ocupado.
OCUPADO = ("prumo: já existe aqui algo chamado prumo, que é seu; o atalho não foi criado. "
           "Use npx @bsdesenv/prumo.")


def ocupado(proj):
    """A raiz tem uma pasta, um link ou um arquivo sem a marca chamado prumo: é da pessoa, e o kit não toca. O arquivo
    que não se deixa ler conta como dela."""
    alvo = os.path.join(proj, ATALHO)
    if not os.path.lexists(alvo):
        return False
    if os.path.islink(alvo) or not os.path.isfile(alvo):
        return True
    try:
        with open(alvo, "rb") as f:
            return MARCA not in f.read(512)
    except OSError:
        return True
