"""O juiz das peças: impede que o assistente desligue a trava sem querer, pelo terminal.

O comando que cita uma peça (dados/pecas.json) só passa se o programa só lê, se é a própria peça que roda, ou se é o prumo. De
quem copia, só o destino conta. O código que cita uma peça (python3 -c, heredoc) passa se não tem nada que escreva.

- julga(lidos, pasta, raiz, tabela): o motivo, ou None. `raiz` é a pasta do projeto desta guarda: a cópia noutra pasta não é peça.

Não segura quem quer burlar: a forma rara de escrever passa, e a pessoa vê a mudança no git.
"""
import fnmatch
import json
import os
import re

import dados
import disco
import usos

RAIZ = re.compile(r"^\$\((?:pwd|git)[^)]*\)/")    # `$(pwd)/x` e `$(git rev-parse --show-toplevel)/x`: a pasta do projeto
CODIGO = re.compile(r"[\s('\"]")
ESCREVE = re.compile(r"['\"][wax]\+?['\"]|write|dump\(|remove|unlink|rename|replace|move|copy|rmtree", re.I)
CAMINHO = re.compile(r"[\w.$~*?{}\[\]/-]+")      # o que pode ser um caminho dentro do código


class Pecas:
    def __init__(self, tabela, raiz):
        self.t, self.raiz = tabela, os.path.realpath(raiz)

    def cita(self, palavra, pastas):
        """A peça que a palavra cita, ou a pasta que guarda as peças."""
        palavra = RAIZ.sub("", palavra.partition("=")[2] or palavra)
        for caminho in (c for pasta in pastas for c in disco.caminhos(palavra, pasta)):
            for c in (os.path.normpath(caminho), os.path.realpath(caminho)):
                f = os.path.relpath(c, self.raiz) + "/"
                if any(f.startswith(p + "/") or (p + "/").startswith(f) for p in self.t["caminhos"]):
                    return f[:-1]
        return None

    def no_codigo(self, codigo, pastas):
        """A peça que o código cita, se ele tem algo que escreva. A pasta só citada não conta."""
        citadas = [self.cita(p, pastas) for p in CAMINHO.findall(codigo)] if ESCREVE.search(codigo) else []
        return next((c for c in citadas if c and not any(p.startswith(c + "/") for p in self.t["caminhos"])), None)

    def muda(self, uso):
        """As palavras que o programa pode mudar."""
        t, ps, nome = self.t, uso.palavras[uso.inicio + 1:], uso.programa
        soltas = [p for p in ps if not p.startswith("-")]
        if {nome.partition("@")[0], os.path.basename("".join(soltas[:1]))} & set(t["do_prumo"]):
            return []
        if nome in t["roda"]:
            return [] if "-m" in ps else soltas[1:]
        if nome == "git":
            troca = set(t["git_que_troca"]) & set(soltas) and not set(t["git_que_so_tira_do_indice"]) & set(ps)
            return soltas if troca else []
        if nome in t["copia"]:
            return soltas[-1:]
        escreve = any(fnmatch.fnmatchcase(p, a) for a in t["escreve_com"].get(nome, ()) for p in ps)
        return ps if escreve or nome not in t["le"] else []


def _julga_uso(uso, regras, pastas):
    citadas = [regras.cita(p, pastas) for p in uso.escreve + regras.muda(uso)]
    if uso.programa in regras.t["roda"]:
        codigos = uso.recebe + [p for _, p in uso.conferidas() if CODIGO.search(p)]
        citadas += [regras.no_codigo(c, pastas) for c in codigos]
    citada = next(filter(None, citadas), None)
    return citada and "%s pode mudar %s, que é peça da trava" % (uso.programa or "o comando", citada)


def julga(lidos, pasta, raiz, tabela):
    regras, pastas = Pecas(tabela, raiz), [pasta]
    for uso in (u for u in lidos if u.lido):        # o que não se leu como comando é código ou prosa
        motivo = _julga_uso(uso, regras, pastas)
        if motivo:
            return motivo
        pastas = disco.depois_do_cd(uso, pastas) or pastas
    return None


def do_comando(comando, pasta, raiz=None):
    """O motivo, ou None, para o comando inteiro. Sem `raiz`, a pasta do comando vale como a do projeto (só nas medições)."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados", "pecas.json"), encoding="utf-8") as f:
        tabela = json.load(f)
    return julga(usos.visiveis(comando, pasta, dados.carregar()[0]), pasta, raiz or pasta, tabela)
