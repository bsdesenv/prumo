"""O juiz das peças: impede que o assistente desligue a trava sem querer, pelo terminal.

O comando que cita uma peça (dados/pecas.json) só passa se o programa só lê, se é a própria peça que roda, ou se é o prumo. De
quem copia, só o destino conta. O código que cita uma peça (python3 -c, heredoc) passa se não tem nada que escreva. O `le` da
tabela não é o `so_olha` do programas.json: o que se soma lá afrouxa o juiz do segredo.

Valem as peças da pasta do projeto desta guarda, achada pelo lugar deste arquivo: a cópia noutra pasta não é peça, e a guarda
que não mora numa `.claude/hooks/guarda` não julga nada.

- do_comando(lidos, pasta): o Motivo, ou None. `lidos` vem do usos.visiveis.

Não segura quem quer burlar: a forma rara de escrever passa, e a pessoa vê a mudança no git.
"""
import copy
import fnmatch
import json
import os
import re

import dados
import destrutivo
import disco

_LUGAR = os.path.dirname(os.path.abspath(__file__)).split(os.sep)
PROJETO = os.sep.join(_LUGAR[:-3]) or os.sep if _LUGAR[-3:] == [".claude", "hooks", "guarda"] else None
DO_PROJETO = re.compile(r"\$\((?:pwd|git)[^)]*\)(?=/|$)")   # `$(pwd)` e `$(git rev-parse --show-toplevel)`: a pasta do projeto
CODIGO = re.compile(r"[\s('\"]")
ESCREVE = re.compile(r"['\"][wax]\+?['\"]|write|dump\(|remove|unlink|rename|replace|move|copy|rmtree", re.I)
CAMINHO = re.compile(r"[\w.$~*?{}\[\]/-]+")      # o que pode ser um caminho dentro do código
EM_VEZ = ("regra nova se soma com `python3 .claude/hooks/guarda/guarda.py --somar`; o settings.json, o arquivo de "
          "servidor e um gancho seu se mudam pela ferramenta de edição, que pergunta; a trava e a lista, só a pessoa, no "
          "editor dela")


class Pecas:
    def __init__(self, raiz):
        with open(os.path.join(dados.PASTA, "pecas.json"), encoding="utf-8") as f:
            self.t = json.load(f)
        self.raiz = os.path.realpath(raiz)

    def cita(self, palavra, pastas):
        """A peça que a palavra cita, ou a pasta que guarda as peças."""
        palavra = palavra.partition("=")[2] or palavra
        if palavra and not palavra.strip("*/"):     # o `*` sozinho não é caminho: o do SQL não é a raiz do projeto
            return None
        for caminho in (c for pasta in pastas for c in disco.caminhos(palavra, pasta)):
            for c in (os.path.normpath(caminho), os.path.realpath(caminho)):
                f = os.path.relpath(c, self.raiz) + "/"
                if any(f.startswith(p + "/") or (p + "/").startswith(f) for p in self.t["caminhos"]):
                    return f[:-1]
        return None

    def no_codigo(self, codigo, pastas):
        """A peça que o código cita, se ele tem algo que escreva. A pasta só citada não conta."""
        palavras = [p for p in CAMINHO.findall(codigo) if re.search(r"\w", p)]     # o `*` sozinho não é caminho
        citadas = [self.cita(p, pastas) for p in palavras] if ESCREVE.search(codigo) else []
        return next((c for c in citadas if c and not any(p.startswith(c + "/") for p in self.t["caminhos"])), None)

    def muda(self, uso):
        """As palavras que o programa pode mudar."""
        t, ps, nome = self.t, uso.palavras[uso.inicio + 1:], uso.programa
        soltas = [p for p in ps if not p.startswith("-")]
        if nome.partition("@")[0] in t["do_prumo"]:
            return []
        if nome in t["roda"]:
            do_prumo = soltas and os.path.basename(soltas[0]) in t["do_prumo"]
            return [] if do_prumo or "-m" in ps else soltas[1:]
        if nome == "git":
            troca = set(t["git_que_troca"]) & set(soltas) and not set(t["git_que_so_tira_do_indice"]) & set(ps)
            return soltas if troca else []
        if nome in t["copia"]:
            return soltas[-1:]
        escreve = any(fnmatch.fnmatchcase(p, a) for a in t["escreve_com"].get(nome, ()) for p in ps)
        return ps if escreve or nome not in t["le"] else []

    def citada(self, uso, pastas):
        """A peça que o comando pode mudar, ou None."""
        citadas = [self.cita(p, pastas) for p in uso.escreve + self.muda(uso)]
        if uso.programa in self.t["roda"]:
            codigos = uso.recebe + [p for _, p in uso.conferidas() if CODIGO.search(p)]
            citadas += [self.no_codigo(c, pastas) for c in codigos]
        return next(filter(None, citadas), None)


def do_comando(lidos, pasta, raiz=PROJETO):
    """O Motivo do primeiro comando que pode mudar uma peça de `raiz`, ou None."""
    if raiz is None:
        return None
    pecas, pastas = Pecas(raiz), [pasta]
    for uso in lidos:
        if not uso.lido:                            # o que não se leu como comando é código ou prosa
            continue
        uso = copy.copy(uso)                        # os outros juízes leem os mesmos usos
        uso.palavras, uso.escreve = ([DO_PROJETO.sub(lambda _: pecas.raiz, p) for p in ps]
                                     for ps in (uso.palavras, uso.escreve))
        citada = pecas.citada(uso, pastas)
        if citada:
            motivo = destrutivo.Motivo("%s pode mudar %s, que é peça da trava, e quem muda é a pessoa"
                                       % (uso.programa or "o comando", citada))
            motivo.em_vez = EM_VEZ
            return motivo
        pastas = disco.depois_do_cd(uso, pastas) or pastas
    return None
