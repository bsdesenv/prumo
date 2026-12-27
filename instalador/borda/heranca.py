"""A herança da lista de guarda: onde a trava já estava e a lista não, a lista nasce com as regras que saíram do kit.

As regras, e as que a conf liberava, moram no instalador/guarda-herdada.json. A conf é lida como a trava da 1.9.1 a lia: vale
inteira ou não vale. Ela sai, com cópia no backup. A lista que já existe não é tocada. A detecção roda antes de
qualquer cópia: depois delas a trava está lá em todo projeto, e a lista do modelo, vazia, também.

- deve(proj): o projeto herda.
- sai(proj): os arquivos que a herança tira, relativos ao projeto.
- herdar(proj, aplicar): cria a lista e tira a conf; devolve (linhas da tela, o que saiu). Sem aplicar, só diz.

Lê o projeto e o kit. O kit vem de `fonte.KIT` na hora da chamada, nunca por import de nome.
"""
import json
import os

from instalador.borda import fonte
from instalador.borda import gravacao
from instalador.borda.diagnostico import dentro_do_projeto, fazer_backup

LISTA = ".claude/guarda.json"
CONF = ".claude/hooks/safety-net.conf"
TRAVA = ".claude/hooks/safety-net.sh"
MODELO = "pecas/claude/guarda.json"
DADOS = "instalador/guarda-herdada.json"
LIBERA = b"BANCO_NASCE_DE_MIGRATION=1"


def deve(proj):
    """A trava já está no projeto e a lista não, e o kit tem o modelo dela."""
    return (os.path.isfile(os.path.join(fonte.KIT, MODELO)) and os.path.isfile(os.path.join(proj, TRAVA))
            and not os.path.lexists(os.path.join(proj, LISTA)))


def sai(proj):
    """A conf, onde o projeto herda e ela está dentro dele; senão, nada."""
    conf = os.path.join(proj, CONF)
    return [CONF] if deve(proj) and os.path.isfile(conf) and dentro_do_projeto(proj, conf) else []


def _libera(conf):
    """A conf vale inteira ou não vale: só linha vazia, comentário e a chave, e nunca com 0 e com 1."""
    if not os.path.isfile(conf):
        return False
    try:
        with open(conf, "rb") as f:
            linhas = {linha.strip() for linha in f.read().split(b"\n")}
    except OSError:
        return False
    return {linha for linha in linhas if linha and not linha.startswith(b"#")} == {LIBERA}


def herdar(proj, aplicar):
    """Levanta OSError ou ValueError se a lista não pode ser criada; aí nada mudou, e rodar de novo herda."""
    if not deve(proj):
        return [], []
    with open(os.path.join(fonte.KIT, DADOS), encoding="utf-8") as f:
        herdada = json.load(f)
    conf = os.path.join(proj, CONF)
    soltas = herdada["liberadas_pela_conf"] if _libera(conf) else []
    regras = [r for r in herdada["regras"] if r["id"] not in soltas]
    saem = sai(proj)  # antes de a lista existir
    criada = "%s com %d regras que saíram do prumo" % (LISTA, len(regras))
    liberava = ["A conf liberava o que %d regras barram: a lista vem sem elas, e isso segue liberado." % len(soltas)] \
        if soltas else []
    if not aplicar:
        tirar = ["o --aplicar tira %s, com cópia no backup" % c for c in saem]
        return ["o --aplicar cria " + criada] + liberava + tirar, []
    with open(os.path.join(fonte.KIT, MODELO), encoding="utf-8") as f:
        lista = json.load(f)
    lista["regras"] = regras
    gravacao.gravar_texto(os.path.join(proj, LISTA), json.dumps(lista, indent=1, ensure_ascii=False) + "\n")
    linhas, sairam = ["criada " + criada + ": elas seguem barrando aqui."] + liberava, []
    if saem:
        copia = fazer_backup(proj, [conf], "guarda")
        try:
            if copia is None:
                raise OSError("a cópia não pôde ser gravada em ~/backups-ia")
            os.remove(conf)
            sairam = saem
            linhas.append("%s saiu. A cópia está em %s" % (CONF, copia))
        except OSError as e:
            linhas.append("%s fica: %s." % (CONF, e))
    return linhas, sairam
