#!/usr/bin/env python3
"""Harness da aposentadoria: o destino que a última versão entregava e saiu do kit está em "aposentadas".

Sem a declaração, o projeto que atualiza fica com o arquivo antigo para sempre. Compara o maquina.json (e os
arquivos de cada origem) da maior tag de versão com os de agora, lendo a tag pelo git, sem checkout. A maior
versão, e não o `git describe`: ela não depende do histórico, que o clone raso não tem. Origem que é pasta vale
por arquivo, como na atualização. Sem tag no clone, diz que pulou a comparação e sai 0.
"""
import copy
import json
import os
import re
import subprocess
import sys

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KIT)
from instalador.nucleo import aposentadas  # noqa: E402

VERSAO = re.compile(r"v(\d+)\.(\d+)\.(\d+)")
casos = []


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


def git(*args):
    return subprocess.run(["git", "-C", KIT, *args], capture_output=True, text=True, check=True).stdout


def maior_versao(tags):
    versoes = [(tuple(map(int, m.groups())), t) for t in tags for m in [VERSAO.fullmatch(t)] if m]
    return max(versoes)[1] if versoes else None


def arquivos_na_tag(tag, origem):
    return git("ls-tree", "-r", "-z", "--name-only", tag, "--", origem).split("\0")[:-1]


def arquivos_agora(origem):
    caminho = os.path.join(KIT, origem)
    if os.path.isfile(caminho):
        return [origem]
    return [os.path.relpath(os.path.join(raiz, nome), KIT)
            for raiz, _, nomes in os.walk(caminho) for nome in nomes]


def destinos(manifesto, arquivos_de):
    """Os destinos de arquivo que o manifesto entrega. As "pastas" ficam fora: o projeto as cria vazias."""
    return {os.path.normpath(os.path.join(item["destino"], os.path.relpath(arquivo, item["origem"])))
            for chave in ("pecas", "instancias") for item in manifesto.get(chave, [])
            for arquivo in arquivos_de(item["origem"])}


def faltando(entregues, manifesto):
    """O que era entregue, saiu e não foi declarado."""
    return sorted(entregues - destinos(manifesto, arquivos_agora) - set(aposentadas.declaradas(manifesto)))


with open(os.path.join(KIT, "maquina.json"), encoding="utf-8") as f:
    atual = json.load(f)

conferir("a ultima tag e a maior em ordem de versao, nao em ordem de texto",
         maior_versao(["v1.9.0", "v1.10.0", "v1.2.0"]) == "v1.10.0")
conferir("tag que nao e vX.Y.Z nao conta, e sem versao nao ha tag",
         maior_versao(["v2.0.0-rc1", "v1.0.0", "velha"]) == "v1.0.0" and maior_versao(["velha"]) is None)

# A mutação não depende de tag: o de agora faz o papel da versão anterior, e o CI raso também a roda.
hoje = destinos(atual, arquivos_agora)
mutante = copy.deepcopy(atual)
tirado = os.path.normpath(mutante["pecas"].pop(0)["destino"])
conferir("aposentadoria-faltando-reprova: o destino que sai sem declaracao e nomeado",
         faltando(hoje, mutante) == [tirado])
mutante.setdefault("aposentadas", []).append({"destino": tirado, "entregues": ["0" * 40], "motivo": "teste"})
conferir("o destino que sai e esta nas aposentadas passa", faltando(hoje, mutante) == [])

dentro = os.path.normpath("spec/_fontes/fixtures/arquivo-que-saiu-da-pasta.md")
conferir("arquivo que sai de dentro de uma origem que e pasta tambem e nomeado",
         faltando(hoje | {dentro}, atual) == [dentro])

tag = maior_versao(git("tag", "-l", "v*").split())
nota = ""
if tag is None:
    nota = "; pulou a comparacao: sem tag de versao no clone"
else:
    antes = destinos(json.loads(git("show", f"{tag}:maquina.json")), lambda o: arquivos_na_tag(tag, o))
    sem_declarar = faltando(antes, atual)
    conferir(f"todo destino da {tag} que saiu esta em aposentadas"
             + "".join(f"\n         falta: {d}" for d in sem_declarar), antes and not sem_declarar)

falhas = [n for n, ok in casos if not ok]
for n, ok in casos:
    print(("ok     " if ok else "FALHA  ") + n)
print(f"aposentadoria: {len(falhas)} falha(s){nota}")
sys.exit(1 if falhas else 0)
