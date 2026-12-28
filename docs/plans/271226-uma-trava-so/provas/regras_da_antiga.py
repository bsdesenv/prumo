#!/usr/bin/env python3
"""Acha o que a trava nova deixou de barrar, regra por regra da antiga, sem depender de haver caso escrito.

    regras_da_antiga.py <safety-net.sh da 1.10.0> <projeto antigo> <projeto novo>

De cada expressão da trava antiga saem comandos que cobrem cada alternativa dela. Os projetos são os do `dia_a_dia.py montar`.
Os comandos entram como texto, e nenhum é executado.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

try:
    from re import _constants as c, _parser as leitura
except ImportError:                                             # até o Python 3.10
    import sre_constants as c
    import sre_parse as leitura

CLASSES = {"[:space:]": r"\s", "[:alnum:]": "A-Za-z0-9", "[:alpha:]": "A-Za-z", "[:digit:]": "0-9", "[:blank:]": " "}
DAS_CATEGORIAS = {c.CATEGORY_SPACE: " ", c.CATEGORY_WORD: "x", c.CATEGORY_DIGIT: "1"}


def do_conjunto(itens):
    if itens[0][0] is c.NEGATE:
        return ["x"]
    return [chr(v) if tipo is c.LITERAL else chr(v[0]) if tipo is c.RANGE else DAS_CATEGORIAS.get(v, "x") for tipo, v in itens][:12]


def do_no(tipo, v):
    """As formas de um pedaço da expressão."""
    if tipo is c.LITERAL:
        return [chr(v)]
    if tipo in (c.NOT_LITERAL, c.ANY):
        return ["x"]
    if tipo is c.IN:
        return do_conjunto(v)
    if tipo is c.BRANCH:
        return [s for ramo in v[1] for s in da_sequencia(ramo)]
    if tipo is c.SUBPATTERN:
        return da_sequencia(v[-1])
    if tipo in (c.MAX_REPEAT, c.MIN_REPEAT):
        minimo, _, dentro = v
        if len(dentro) == 1 and dentro[0][0] is c.ANY:
            return [" ", " x "] if minimo == 0 else ["x"]
        return ([""] if minimo == 0 else []) + [s * max(minimo, 1) for s in da_sequencia(dentro)]
    return [""]                                                 # âncoras e olhadas não gastam texto


def da_sequencia(pedacos):
    """Cada forma de cada pedaço aparece ao menos uma vez, com os outros pedaços na primeira."""
    partes = [do_no(tipo, v) or [""] for tipo, v in pedacos]
    base = [formas[0] for formas in partes]
    fora = ["".join(base)]
    for i, formas in enumerate(partes):
        fora += ["".join(base[:i] + [f] + base[i + 1:]) for f in formas[1:]]
    return list(dict.fromkeys(fora))


def expressoes(caminho):
    """(linha, expressão, motivo) de cada regra: `check '<expressão>' "<motivo>"`, com ou sem o prefixo do git, e `acha`."""
    with open(caminho, encoding="utf-8") as f:
        for n, linha in enumerate(f, 1):
            do_git = re.match(r"\s*check\s+\"\$GIT_RE\"'([^']*)'\s+\"(.*)\"", linha)
            outra = re.match(r"\s*(?:check|if acha|acha)\s+'((?:[^']|'\\'')*)'(?:\s+\"(.*)\")?", linha)
            if do_git:
                yield n, "git( -C x)?" + do_git.group(1), do_git.group(2)
            elif outra:
                yield n, outra.group(1).replace("'\\''", "'"), outra.group(2) or "(condição de outra regra)"


def comandos(caminho):
    """{comando: (linha, motivo)} de todas as regras, sem repetir."""
    fora = {}
    for n, expressao, motivo in expressoes(caminho):
        for classe, vale in CLASSES.items():
            expressao = expressao.replace(classe, vale)
        for texto in da_sequencia(leitura.parse(expressao)):
            texto = re.sub(r"\s+", " ", texto).strip()
            for forma in (texto, texto + " x"):
                fora.setdefault(forma, (n, motivo))
    return fora


def main(antiga, *projetos):
    projetos = [os.path.abspath(p) for p in projetos]
    casa = tempfile.mkdtemp()
    env = {"PATH": os.environ["PATH"], "LANG": "C.UTF-8", "HOME": casa, "GIT_CONFIG_GLOBAL": os.devnull}

    def barra(projeto, comando):
        pedido = json.dumps({"tool_name": "Bash", "tool_input": {"command": comando}, "cwd": projeto})
        r = subprocess.run(["bash", os.path.join(projeto, ".claude/hooks/safety-net.sh")], input=pedido, capture_output=True,
                           text=True, cwd=projeto, env=dict(env, CLAUDE_PROJECT_DIR=projeto))
        return r.returncode == 2

    casos = comandos(antiga)
    with ThreadPoolExecutor(max(2, (os.cpu_count() or 2) // 2)) as fila:
        vereditos = list(fila.map(lambda comando: [barra(p, comando) for p in projetos], casos))
    os.rmdir(casa)
    soltos = {}
    for comando, (de_antes, de_agora) in zip(casos, vereditos):
        if de_antes and not de_agora:
            soltos.setdefault(casos[comando], []).append(comando)
    print("%d expressões, %d comandos: a antiga barra %d, e a nova solta %d desses" % (
        len(list(expressoes(antiga))), len(casos), sum(a for a, _ in vereditos), sum(map(len, soltos.values()))))
    for (linha, motivo), quais in soltos.items():
        print("  linha %d, %s: %s" % (linha, motivo[:60], " | ".join(quais[:6])))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
