"""O que apaga ou reverte: julga os Uso do motor pelas regras em dado (regras/kit e regras/projeto, um JSON por assunto).

A regra barra quando todos os campos que ela tem casam, e em cada campo basta um dos valores:

- programa: nomes, com `*`. Sozinho, só vale em posição de comando (depois de sudo, npx, find -exec).
- subcomando: sequências de palavras em ordem ("volume rm"), pulando opção e o valor dela.
- opcoes: grupos, e precisa de uma de cada. `-r` casa a letra dentro de um grupo (-rf). O `--` encerra as opções.
- argumentos: palavra em qualquer lugar depois do programa, com `*`.
- texto: regex, só para SQL e código entregue a um programa.
- exceto: não vale quando todos os operandos casam (o que o próprio comando acabou de criar).
- para_o_shell: a regra é sobre a saída do programa ir a um shell.

Regra sem exemplo que barra e que passa não carrega.
"""
import fnmatch
import glob
import json
import os
import re

import dados
import usos as lei
PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "regras")
LISTAS = ("kit", "projeto")
CHAVES = ("id", "programa", "subcomando", "opcoes", "argumentos", "texto", "exceto", "para_o_shell", "motivo", "em_vez",
          "barra", "passa")
EXECS = ("-exec", "-execdir", "-ok", "-okdir")
EXECUTAM = ("eval", "source", ".")


class ErroRegra(Exception):
    """Uma regra fora do formato. A mensagem diz o arquivo e a regra."""


def _valida(r, onde):
    faltam = [c for c in ("id", "motivo", "barra", "passa") if not r.get(c)]
    if faltam or set(r) - set(CHAVES) or not (r.get("programa") or r.get("texto")):
        raise ErroRegra("%s: a regra %s está fora do formato ou sem exemplo" % (onde, r.get("id")))
    if r.get("texto"):
        r["texto"] = re.compile(r["texto"], re.I)
    return r


def carregar(pasta=PASTA):
    regras = []
    for lista in LISTAS:
        for arquivo in sorted(glob.glob(os.path.join(pasta, lista, "*.json"))):
            with open(arquivo, encoding="utf-8") as f:
                regras += [dict(_valida(r, arquivo), lista=lista) for r in json.load(f)]
    return regras


def _palavra(alvo, p):
    return p == alvo or ("*" in alvo and fnmatch.fnmatchcase(p, alvo))


def _opcao(alvo, p):
    if len(alvo) == 2 and alvo[0] == "-" and alvo[1].isalpha():
        return re.fullmatch(r"-[A-Za-z]+", p) is not None and alvo[1] in p[1:]
    return _palavra(alvo, p) or p.startswith(alvo + "=")


def _em_ordem(resto, sequencia):
    """As palavras da sequência, na ordem, pulando opção e a palavra logo depois dela, que pode ser o valor."""
    j = 0
    for palavra in sequencia:
        while j < len(resto) and resto[j] != palavra and (resto[j].startswith("-") or (j and resto[j - 1].startswith("-"))):
            j += 1
        if j >= len(resto) or resto[j] != palavra:
            return False
        j += 1
    return True


def _casa(r, ps, i):
    """A regra casa o comando que começa em ps[i]?"""
    if not any(_palavra(a, os.path.basename(ps[i])) for a in r["programa"]):
        return False
    resto = ps[i + 1:]
    if "subcomando" in r and not any(_em_ordem(resto, s.split()) for s in r["subcomando"]):
        return False
    if "argumentos" in r and not any(_palavra(a, p) for a in r["argumentos"] for p in resto):
        return False
    opcoes = resto[:resto.index("--") + 1] if "--" in resto else resto
    return all(any(_opcao(a, p) for a in grupo for p in opcoes) for grupo in r.get("opcoes", ()))


def _inicios(uso, programas):
    """Onde começa cada comando que roda: o de dentro e o que vem depois de find -exec."""
    ps = uso.palavras
    return [uso.inicio] + [k + 1 + lei.inicio_de_dentro(ps[k + 1:], programas["lancadores"])
                           for k, p in enumerate(ps) if p in EXECS and k + 1 < len(ps)]


def _ao_shell(r, uso, programas, lidos):
    """A saída do programa da regra vai a um shell? Pelo cano (`baixa | sh`), o shell recebe o que produziu o texto. No $(...)
    e no <(...), o leitor deixa na palavra só o primeiro nome de dentro: o do programa, ou o do lançador dele (sudo)."""
    if uso.programa in programas["shells"] and any(os.path.basename(p) in r["programa"] for t in uso.recebe for p in t.split()):
        return True
    nomes = list(r["programa"]) + [os.path.basename(u.palavras[0]) for u in lidos if u.inicio and u.programa in r["programa"]]
    marcas = tuple("%s(%s)" % (s, n) for s in "$<" for n in nomes)
    if uso.programa in marcas:
        return True
    return (uso.programa in programas["shells"] or uso.programa in EXECUTAM) and any(
        p.startswith(marcas) for p in uso.palavras[uso.inicio + 1:] + uso.recebe + uso.le)


def _so_o_que_criou(padrao, uso):
    operandos = [p for p in uso.palavras[uso.inicio + 1:] if not p.startswith("-")]
    return bool(operandos) and all(fnmatch.fnmatchcase(p, padrao) and ".." not in p for p in operandos)


def _acerta(r, uso, livres, textos, programas, lidos):
    if "exceto" in r and _so_o_que_criou(r["exceto"], uso):
        return False
    if "para_o_shell" in r:
        return _ao_shell(r, uso, programas, lidos)
    if "programa" in r:
        sozinho = not any(c in r for c in ("subcomando", "opcoes", "argumentos", "texto"))
        posicoes = _inicios(uso, programas) if sozinho else range(len(livres))
        if not any(i < len(livres) and livres[i] and _casa(r, livres, i) for i in posicoes):
            return False
    return "texto" not in r or any(r["texto"].search(t) for t in textos)


def achadas(texto, pasta, regras, programas):
    """As regras que casam, na ordem das listas."""
    lidos = lei.visiveis(texto, pasta, programas)
    for uso in lidos:
        livres = [p if i not in uso.so_texto else "" for i, p in enumerate(uso.palavras)]
        soltas = [p for p in livres if p]
        textos = soltas + [" ".join(soltas)] + uso.recebe
        for r in regras:
            if _acerta(r, uso, livres, textos, programas, lidos):
                yield r


def julga(texto, pasta, regras=None, programas=None):
    """O motivo, ou None."""
    regras = carregar() if regras is None else regras
    programas = dados.carregar()[0] if programas is None else programas
    for r in achadas(texto, pasta, regras, programas):
        em_vez = "; em vez disso: %s" % r["em_vez"] if r.get("em_vez") else ""
        return "%s (regra %s, lista do %s)%s" % (r["motivo"], r["id"], r["lista"], em_vez)
    return None
