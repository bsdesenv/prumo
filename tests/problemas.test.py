#!/usr/bin/env python3
"""Prova a lista de problemas: catálogo íntegro, roteiros com comando npx e PROBLEMAS.md em dia.

A lista é a fonte única do CLI `prumo problemas`, do `PROBLEMAS.md` e das dicas que os três
comandos imprimem. Um problema sem comando, um id repetido ou um documento desatualizado deixa o
teste vermelho; a mutação (tirar o npx de um comando) também.
"""
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, AQUI)

from instalador import problemas  # noqa: E402

RESULTADOS = []
FALHAS = []
CAMPOS = {"id", "etapas", "sintoma", "causa", "resolver", "comandos"}


def conferir(nome, ok):
    RESULTADOS.append(nome)
    if not ok:
        FALHAS.append(nome)
    print(("ok" if ok else "FALHA").ljust(7) + nome)


def rodar(*args):
    return subprocess.run([sys.executable, os.path.join(AQUI, "problemas.py"), *args],
                          capture_output=True, text=True)


ids = [p["id"] for p in problemas.CATALOGO]
conferir("o catálogo tem problemas", len(ids) > 0)
conferir("os ids são únicos", len(ids) == len(set(ids)))
conferir("todo problema tem os campos obrigatórios, e só eles",
         all(CAMPOS <= set(p) and set(p) <= CAMPOS | {"aliases"} for p in problemas.CATALOGO))
conferir("toda etapa é instalar, atualizar ou remover",
         all(set(p["etapas"]) <= set(problemas.ETAPAS) and p["etapas"] for p in problemas.CATALOGO))
conferir("todo problema diz o que aparece, por que e como resolver",
         all(p["sintoma"].strip() and p["causa"].strip() and p["resolver"] for p in problemas.CATALOGO))
conferir("todo problema tem pelo menos um comando npx",
         all(any(c.startswith("npx ") and "prumo@" in c
                 for c in p["comandos"]) for p in problemas.CATALOGO))
conferir("nenhum comando chama o motor por python3 ou pelo nome nu",
         not any(c.startswith("prumo ") or "python3 " in c and "/atualizar.py" in c
                 for p in problemas.CATALOGO for c in p["comandos"]))
conferir("os aliases de estado apontam para um problema", all(
    problemas.por_id(a) is not None for p in problemas.CATALOGO for a in p.get("aliases", [])))
conferir("defasada, falta e modo caem no roteiro de aplicar",
         all((problemas.por_id(e) or {}).get("id") == "atualizar-aplicar"
             for e in ("defasada", "falta", "modo")))
conferir("editada: aceitar ou manter, sem porte à mão nem diff ao prumo",
         problemas.por_id("editada") is not None and problemas.por_id("editada-core") is None
         and "--trocar" in " ".join(problemas.por_id("editada")["comandos"])
         and "--aceitar" in " ".join(problemas.por_id("editada")["comandos"])
         and not any(problemas.por_id(i) for i in ("fork", "merge", "conflito", "sem-base", "portada-trocar"))
         and "portada" not in problemas.markdown())
conferir("a dica sem id abre a lista, e com id abre o roteiro",
         problemas.dica() == problemas.comando(problemas.NPX + " problemas")
         and problemas.dica("editada") == problemas.comando(problemas.NPX + " problemas editada"))

lista = problemas.listar()
conferir("a lista mostra as três etapas e todo id",
         all(e in lista for e in problemas.ETAPAS) and all(i in lista for i in ids))

with open(os.path.join(AQUI, "PROBLEMAS.md"), encoding="utf-8") as f:
    doc = f.read()
# no clone, o comando da dica e do roteiro é o python3 do próprio kit: o npx pode nem estar publicado
clone_antes = problemas.CLONE
problemas.CLONE = True
conferir("no clone, a dica é o python3 do kit, não o npx",
         problemas.dica("editada").startswith("python3 ") and problemas.dica("editada").endswith("problemas.py editada")
         and "npx" not in problemas.detalhar("atualizar-aplicar"))
problemas.CLONE = False
conferir("no pacote, a dica é o npx da versão", problemas.dica("editada") == problemas.NPX + " problemas editada")
problemas.CLONE = clone_antes
conferir("o PROBLEMAS.md é o markdown gerado da lista", doc == problemas.markdown())
conferir("o PROBLEMAS.md começa pelo título e traz o comando do terminal",
         doc.startswith("# Problemas comuns") and problemas.NPX + " problemas" in doc)

r = rodar()
conferir("CLI sem argumento lista e sai 0", r.returncode == 0 and "grupo-parado" in r.stdout and "editada-core" not in r.stdout)
r = rodar("editada")
conferir("CLI com id mostra o roteiro e sai 0",
         r.returncode == 0 and "Como resolver" in r.stdout
         and problemas.comando(problemas.NPX + " atualizar") in r.stdout)
r = rodar("nao-existe")
conferir("CLI com id desconhecido sai 1 e aponta a lista",
         r.returncode == 1 and "não existe" in r.stderr and problemas.dica() in r.stderr)
r = rodar("--verificar")
conferir("--verificar confere o PROBLEMAS.md em disco", r.returncode == 0 and "em dia" in r.stdout)
r = rodar("--markdown")
conferir("--markdown imprime o documento inteiro", r.returncode == 0 and r.stdout == doc)
r = rodar("--help")
conferir("--help sai 0 e mostra o uso em português, sem usage: nem options:",
         r.returncode == 0 and "Uso:" in r.stdout and "usage:" not in r.stdout and "options:" not in r.stdout
         and "show this help" not in r.stdout)
r = rodar("--nao-existe")
conferir("a flag desconhecida sai 2 em português", r.returncode == 2 and "não conheço" in r.stderr
         and "usage:" not in r.stderr)

if FALHAS:
    print("problemas: %d falha(s): %s" % (len(FALHAS), ", ".join(FALHAS)))
    sys.exit(1)
print("problemas: %d prova(s) verdes" % len(RESULTADOS))
