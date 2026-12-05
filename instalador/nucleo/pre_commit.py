"""Pre-commit: as listas que o projeto põe no hook e a migração delas em forma de ajuste do kit.

Decide sobre texto: não lê o disco nem fala com a tela. O texto do hook do kit e o da cópia do projeto chegam
de quem os lê, na borda.
"""
import re

HOOK_ORIGEM = "pecas/hooks/pre-commit"


# As listas do pre-commit: o bloco inteiro, do nome ao parêntese que fecha.
LISTAS_HOOK = re.compile(r"^(NAO_VERSIONAR|VERSIONAR_APESAR)=\(\n(.*?)^\)$", re.S | re.M)


def listas_do_hook(texto):
    """As listas do pre-commit (nome e itens) e o texto com as listas esvaziadas. O resto precisa bater
    com o kit para a cópia ser só uma cópia com listas próprias: edição fora das listas não se migra."""
    listas = {}

    def guarda(m):
        listas[m.group(1)] = [x.strip().strip('"') for x in m.group(2).splitlines()
                              if x.strip() and not x.strip().startswith("#")]
        return f"{m.group(1)}=(\n)"
    return listas, LISTAS_HOOK.sub(guarda, texto)


def migracao_do_hook(local, do_kit, so_listas=False):
    """O que o projeto pôs ou tirou das listas do pre-commit, em forma de ajuste do kit.json. None quando
    a cópia mexeu em mais que as listas, salvo com so_listas: a troca aceita leva as listas assim mesmo."""
    la, resto_local = listas_do_hook(local)
    ka, resto_kit = listas_do_hook(do_kit)
    if resto_local != resto_kit and not so_listas:
        return None
    base, mine = ka.get("NAO_VERSIONAR", []), la.get("NAO_VERSIONAR", [])
    apesar_kit, apesar = ka.get("VERSIONAR_APESAR", []), la.get("VERSIONAR_APESAR", [])
    return {"naoversionar": [x for x in mine if x not in base],
            "liberar": [x for x in base if x not in mine],
            "versionar_apesar": [x for x in apesar if x not in apesar_kit]}
