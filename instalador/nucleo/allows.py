"""Allows: a regra de permissão do settings.json que alcança o script de uma peça ou instância.

Decide sobre texto: acha o destino que a regra cita, separa a ferramenta do argumento e vê se uma regra
cobre a outra. Não lê o disco nem fala com a tela: recebe as regras e o caminho do projeto.
"""
import fnmatch
import re


def citados(regra, destinos):
    """Os destinos do manifesto que uma regra de permissao cita: Bash(python3 .claude/x.py:*). O
    caminho vale com ./, com aspas e com o $CLAUDE_PROJECT_DIR na frente."""
    achados = []
    for t in re.split(r"[\s():]+", regra):
        t = re.sub(r"^\$\{?CLAUDE_PROJECT_DIR\}?/", "", t.strip("\"'"))
        t = t[2:] if t.startswith("./") else t
        if t in destinos:
            achados.append(t)
    return achados


def partes(regra):
    """(ferramenta, argumento) de uma regra de permissao: ("Bash", "sh x.sh") em Bash(sh x.sh). A
    regra so com a ferramenta, sem parenteses, vale para todo comando dela: argumento None."""
    m = re.match(r"^\s*([^()\s]+)\s*\((.*)\)\s*$", regra, re.S)
    return (m.group(1), m.group(2)) if m else (regra.strip(), None)


def padrao(arg, proj):
    """O argumento da regra como padrao de fnmatch, com o caminho relativo ao projeto: sem aspas,
    sem ./, sem o $CLAUDE_PROJECT_DIR e sem a raiz absoluta do projeto; o :* final vira *."""
    arg = re.sub(r"[\"']", "", arg).replace(proj.rstrip("/") + "/", "")
    arg = re.sub(r"\$\{?CLAUDE_PROJECT_DIR\}?/", "", arg)
    arg = re.sub(r"(^|\s)\./", r"\1", arg)
    return arg[:-2] + "*" if arg.endswith(":*") else arg


def cobre(local, do_kit, destinos, proj):
    """A regra do projeto alcanca o script da regra do kit: mesma ferramenta, e cita o mesmo destino
    (em qualquer forma, ate mais estreita, que e escolha do projeto) ou casa o comando dele como
    curinga ou prefixo (Bash(python3:*), Bash(sh spec/_fontes/*), Bash sem parenteses)."""
    (fl, al), (fk, ak) = partes(local), partes(do_kit)
    if fl != fk:
        return False
    if al is None or set(citados(local, destinos)) & set(citados(do_kit, destinos)):
        return True
    comando = padrao(ak or "", proj).rstrip("*").rstrip()
    return fnmatch.fnmatchcase(comando, padrao(al, proj))
