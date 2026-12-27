"""O formato de uma regra da guarda, e a leitura de um arquivo delas (uma lista JSON de objetos).

A regra barra quando todos os campos que ela tem casam, e em cada campo basta um dos valores:

- programa: nomes, com `*`. Sozinho, só vale em posição de comando (depois de sudo, npx, find -exec).
- subcomando: sequências de palavras em ordem ("volume rm"), pulando opção e o valor dela.
- opcoes: grupos, e precisa de uma de cada. `-r` casa a letra dentro de um grupo (-rf). O `--` encerra as opções.
- argumentos: palavra em qualquer lugar depois do programa, com `*`.
- texto: regex, só para SQL e código entregue a um programa.
- exceto: não vale quando todos os operandos casam (o que o próprio comando acabou de criar).
- para_o_shell: a regra é sobre a saída do programa ir a um shell.

Toda regra tem `id`, `motivo` e exemplos dos dois lados (`barra` e `passa`); `em_vez` é opcional. A que não segue o formato
não carrega, e o erro diz o arquivo, a regra e o campo. Aplicar as regras é do destrutivo.py.
"""
import json
import re

TEXTOS = ("id", "motivo", "em_vez", "texto", "exceto")
LISTAS = ("programa", "subcomando", "argumentos", "barra", "passa")
CHAVES = TEXTOS + LISTAS + ("opcoes", "para_o_shell")
OBRIGATORIOS = ("id", "motivo", "barra", "passa")
PEDEM_PROGRAMA = ("subcomando", "opcoes", "argumentos", "para_o_shell")


class ErroRegra(Exception):
    """Uma regra fora do formato. A mensagem diz o arquivo, a regra e o campo."""


def _textos(valor):
    return isinstance(valor, list) and bool(valor) and all(isinstance(x, str) and x for x in valor)


def _certo(campo, valor):
    if campo in TEXTOS:
        return isinstance(valor, str) and bool(valor)
    if campo in LISTAS:
        return _textos(valor)
    if campo == "opcoes":
        return isinstance(valor, list) and bool(valor) and all(_textos(grupo) for grupo in valor)
    return valor is True


def validar(regra, onde):
    """A regra pronta para julgar, com o `texto` compilado. Levanta ErroRegra."""
    if not isinstance(regra, dict):
        raise ErroRegra("%s: a regra %r não é um objeto" % (onde, regra))

    def erro(campo, porque):
        raise ErroRegra("%s: regra %s: campo %s %s" % (onde, regra.get("id", "sem id"), campo, porque))

    for campo, valor in regra.items():
        if campo not in CHAVES:
            erro(campo, "não existe")
        if not _certo(campo, valor):
            erro(campo, "de tipo errado ou vazio")
    for campo in OBRIGATORIOS:
        if campo not in regra:
            erro(campo, "faltando")
    if "programa" not in regra:
        if "texto" not in regra or any(c in regra for c in PEDEM_PROGRAMA):
            erro("programa", "faltando")
    if "texto" not in regra:
        return regra
    try:
        return dict(regra, texto=re.compile(regra["texto"], re.I))
    except re.error as e:
        erro("texto", "não compila (%s)" % e)


def ler(arquivo):
    """As regras do arquivo, validadas. Levanta ErroRegra."""
    try:
        with open(arquivo, encoding="utf-8") as f:
            lidas = json.load(f)
    except (OSError, ValueError) as e:
        raise ErroRegra("%s: não lê (%s)" % (arquivo, e))
    if not isinstance(lidas, list):
        raise ErroRegra("%s: deve ser uma lista de regras" % arquivo)
    return [validar(regra, arquivo) for regra in lidas]
