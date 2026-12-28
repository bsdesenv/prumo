"""Num projeto com a mensagem neutra (git.mensagem no spec/_fontes/kit.json), o commit do agente não leva a marca do plano.

Vale o que o comando traz escrito: o -m e o arquivo do -F. O que nasce de substituição, heredoc ou entrada padrão fica com o
gancho do git. Na cópia do kit vale o kit.py, e a marca passa.

- do_comando(lidos): o Motivo, ou None. `lidos` vem do usos.visiveis.
"""
import json
import os
import re

import disco
import kit
from destrutivo import Motivo

# A fronteira do T-NNN é a do trailer.sh (MT-103 não casa); as quatro palavras valem em qualquer posição.
MARCA = r"Plano:|Frente:|Spec-OK:|Doc-OK:|(?<![A-Za-z0-9_-])T-[0-9]+"
# O git aceita a abreviação única: --m é --message e --fil é --file (--fi é ambígua).
MENSAGEM = ["-m"] + ["--message"[:n] for n in range(3, 10)]
ARQUIVO = ["-F", "--fil", "--file"]
LIMITE = 1 << 20

MSG_MARCA = ("git commit com a marca {} na mensagem, e este projeto usa a mensagem neutra: tire a marca do -m ou "
             "do -F. A tarefa vai pelo ambiente (PRUMO_TAREFA=T-NNN git commit ...), e os escapes também "
             "(SPEC_OK=, DOC_OK=, MENSAGEM_OK= com o motivo)")


def _do_arquivo(alvo):
    """O começo do arquivo da mensagem; vazio no que não é arquivo ou não se lê."""
    try:
        if not os.path.isfile(alvo):
            return ""
        with open(alvo, encoding="utf-8", errors="replace") as f:
            return f.read(LIMITE)
    except (OSError, ValueError):
        return ""


def _mensagens(args, pasta):
    """Os textos de mensagem do git commit, na ordem das opções."""
    for opcao, valor in kit.opcoes(args, kit.DO_COMMIT + MENSAGEM + ARQUIVO, "Su")[0]:
        if opcao in MENSAGEM:
            yield valor
        elif opcao in ARQUIVO:
            yield _do_arquivo(kit.caminho(pasta, valor))


def _pede_neutra(pasta):
    """Só com git.mensagem "neutra" no kit.json da raiz do projeto; ausente, ilegível ou de outro tipo vale não."""
    topo = disco.git(pasta, "rev-parse", "--show-toplevel")
    if not topo:
        return False
    try:
        with open(os.path.join(topo, "spec", "_fontes", "kit.json"), encoding="utf-8") as f:
            return json.load(f)["git"]["mensagem"] == "neutra"
    except (OSError, ValueError, KeyError, TypeError):
        return False


def do_comando(lidos):
    """O Motivo do primeiro git commit que leva a marca num projeto neutro, ou None."""
    for sub, dela, _, args in kit.gits(lidos):
        if sub != "commit":
            continue
        marca = next(filter(None, (re.search(MARCA, t) for t in _mensagens(args, dela))), None)
        if marca and _pede_neutra(dela) and not kit.copia_do_kit(dela):
            return Motivo(MSG_MARCA.format(marca.group(0)))
    return None
