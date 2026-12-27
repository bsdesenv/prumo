"""O que apaga ou reverte: julga os Uso do `visiveis` pelas regras em dado (dados/regras/, um JSON por assunto).

O formato de uma regra, e o que cada campo quer dizer, está no regras.py.
"""
import fnmatch
import os
import re

import dados
import regras as formato
from usos import inicio_de_dentro, visiveis

PASTA = os.path.join(dados.PASTA, "regras")
EXECS = ("-exec", "-execdir", "-ok", "-okdir")
EXECUTAM = ("eval", "source", ".")


class Motivo(str):
    """O motivo que não é do segredo. `em_vez` é o que fazer em vez disso, quando a regra diz."""

    em_vez = None


def carregar(pasta=PASTA):
    """As regras do kit. Sem nenhuma, levanta ErroRegra: a pasta que sumiu não solta os comandos."""
    lidas = [dict(r, lista="kit") for nome in sorted(os.listdir(pasta)) if nome.endswith(".json")
             for r in formato.ler(os.path.join(pasta, nome))]
    if not lidas:
        raise formato.ErroRegra("%s: nenhuma regra" % pasta)
    return lidas


def _palavra(alvo, p):
    return p == alvo or ("*" in alvo and fnmatch.fnmatchcase(p, alvo))


def _opcao(alvo, p):
    if len(alvo) == 2 and alvo[0] == "-" and alvo[1].isalpha():
        return re.fullmatch(r"-[A-Za-z]+", p) is not None and alvo[1] in p[1:]
    return _palavra(alvo, p) or p.startswith(alvo + "=")


def _em_ordem(resto, sequencia):
    """As palavras da sequência, na ordem, pulando opção, a palavra logo depois dela (que pode ser o valor) e a que é só
    texto, que chega vazia."""
    j = 0
    for palavra in sequencia:
        while j < len(resto) and resto[j] != palavra and (
                not resto[j] or resto[j].startswith("-") or (j and resto[j - 1].startswith("-"))):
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
    return [uso.inicio] + [k + 1 + inicio_de_dentro(ps[k + 1:], programas["lancadores"])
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


def julga(texto, pasta, tabela=None, programas=None):
    """O Motivo da primeira regra que casa, ou None. O texto que o programa só mostra ou procura não conta."""
    tabela = carregar() if tabela is None else tabela
    programas = dados.carregar()[0] if programas is None else programas
    lidos = visiveis(texto, pasta, programas)
    for uso in lidos:
        livres = [p if i not in uso.so_texto else "" for i, p in enumerate(uso.palavras)]
        soltas = [p for p in livres if p]
        textos = soltas + [" ".join(soltas)] + uso.recebe
        for r in tabela:
            if _acerta(r, uso, livres, textos, programas, lidos):
                motivo = Motivo("%s (regra %s, lista do %s)" % (r["motivo"], r["id"], r["lista"]))
                motivo.em_vez = r.get("em_vez")
                return motivo
    return None
