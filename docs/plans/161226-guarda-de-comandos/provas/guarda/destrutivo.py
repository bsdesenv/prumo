"""O motor das regras de comando destrutivo. A regra é dado (regras/*.json), um arquivo por assunto, e carrega os exemplos
do que barra e do que passa; regra sem exemplo não carrega.

  "quando": "git push -f|--force|+*"   palavras literais, com alternativas (|) e curinga (*). Nunca regex.
  "texto":  "\\bdrop\\s+table\\b"        regex, só para SQL e código entregues a um programa. Com "quando", valem os dois.
  "salvo":  "CHAVE"                    a regra se solta quando o conf tem CHAVE=1
  "entregue": true                     só vale para o comando cuja saída um shell vai executar (eval "$(baixa ...)")
  "exceto": "$(mktemp)*"               a regra não vale quando todos os operandos casam: o que o comando acabou de criar

No "quando", a primeira palavra é o programa, sem o caminho. Programa sozinho (rimraf, shred) só vale em posição de comando,
depois de sudo, env, npx: `npm install rimraf` passa. As palavras seguintes sem traço vêm na ordem, pulando opções. As que
têm opção, curinga ou ~ valem em qualquer lugar depois, e a letra de uma opção curta vale dentro de um grupo (-rf). O `--`
encerra as opções: o que vem depois dele é operando."""
from __future__ import annotations

import fnmatch
import glob
import json
import os
import re
from dataclasses import dataclass

AQUI = os.path.dirname(os.path.abspath(__file__))


@dataclass(frozen=True)
class Regra:
    id: str
    motivo: str
    barra: tuple
    passa: tuple
    quando: tuple = ()          # grupos de alternativas: (("git",), ("push",), ("-f", "--force", "+*"))
    texto: object = None        # regex compilada
    em_vez: str = ""            # o que fazer no lugar
    salvo: str = ""             # a chave do conf que solta a regra
    entregue: bool = False
    exceto: str = ""            # padrão dos operandos que tiram a regra do caminho: o que o comando acabou de criar


def carregar(pasta=os.path.join(AQUI, "regras")):
    regras = []
    for arq in sorted(glob.glob(os.path.join(pasta, "*.json"))):
        with open(arq, encoding="utf-8") as f:
            for r in json.load(f):
                if not r.get("barra") or not r.get("passa"):
                    raise ValueError("%s: a regra %s precisa de exemplo que barra e que passa" % (os.path.basename(arq), r.get("id")))
                regras.append(Regra(r["id"], r["motivo"], tuple(r["barra"]), tuple(r["passa"]),
                                    tuple(tuple(g.split("|")) for g in r.get("quando", "").split()),
                                    re.compile(r["texto"], re.I) if r.get("texto") else None,
                                    r.get("em_vez", ""), r.get("salvo", ""), bool(r.get("entregue")), r.get("exceto", "")))
    return regras


def _palavra_casa(alvo, p):
    alvo = alvo.lstrip("~")
    if re.fullmatch(r"-[A-Za-z]", alvo):
        return bool(re.fullmatch(r"-[A-Za-z]+", p)) and alvo[1] in p[1:]
    return p == alvo or p.startswith(alvo + "=") or ("*" in alvo and fnmatch.fnmatchcase(p, alvo))


def _em_qualquer_lugar(grupo):
    return any(a.startswith(("-", "~")) or "*" in a for a in grupo)


def casa(quando, ps, i):
    """O padrão casa o comando que começa em ps[i]?"""
    nome = os.path.basename(ps[i])
    if not any(nome == a or ("*" in a and fnmatch.fnmatchcase(nome, a)) for a in quando[0]):
        return False
    resto, j = ps[i + 1:], 0
    opcoes = resto[:resto.index("--") + 1] if "--" in resto else resto
    for grupo in quando[1:]:
        if _em_qualquer_lugar(grupo):
            if not any(_palavra_casa(a, p) for a in grupo for p in opcoes):
                return False
            continue
        # Em ordem: pula opção, e a palavra logo depois de uma opção, que pode ser o valor dela.
        while j < len(resto) and resto[j] not in grupo and (resto[j].startswith("-") or (j and resto[j - 1].startswith("-"))):
            j += 1
        if j >= len(resto) or resto[j] not in grupo:
            return False
        j += 1
    return True


def _so_o_que_criou(padrao, uso):
    """Todos os operandos são o que o próprio texto acabou de criar (apagar o "$(mktemp -d)"), sem subir por ..?"""
    operandos = [p for p in uso.palavras[uso.inicio + 1:] if not p.startswith("-")]
    return bool(operandos) and all(fnmatch.fnmatchcase(p, padrao) and ".." not in p for p in operandos)


def _acerta(r, uso, livres, textos):
    if (r.entregue and not uso.entregue) or (r.exceto and _so_o_que_criou(r.exceto, uso)):
        return False
    if r.quando:
        inicios = range(len(livres)) if len(r.quando) > 1 else uso.inicios
        if not any(i < len(livres) and livres[i] and casa(r.quando, livres, i) for i in inicios):
            return False
    return not r.texto or any(r.texto.search(t) for t in textos)


def julga(usos, regras, conf=None):
    """A primeira regra que casa, ou None. conf: as chaves do projeto (BANCO_NASCE_DE_MIGRATION=1) que soltam as regras com salvo."""
    conf = conf or {}
    for uso in usos:
        livres = [p if i not in uso.so_texto else "" for i, p in enumerate(uso.palavras)]
        textos = [p for p in livres if p] + [" ".join(p for p in livres if p)] + uso.recebe
        for r in regras:
            if not (r.salvo and conf.get(r.salvo) == "1") and _acerta(r, uso, livres, textos):
                return r
    return None
