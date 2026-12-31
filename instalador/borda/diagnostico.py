"""Diagnóstico e cópia das peças do kit no projeto: cada peça cai num estado, e a cópia que sai vai antes a
um backup em ~/backups-ia.

Lê o projeto e o kit. O kit vem de `fonte.KIT` na hora da chamada, nunca por import de nome. A peça
desligada é regra do núcleo, em `nucleo/estado.py`; a migração do pré-commit, em `borda/migracao.py`.
"""
import os
import re
import shutil
import tarfile
import time

from instalador.borda import fonte
from instalador.borda.fonte import blob, executavel, historico
from instalador.borda.migracao import migravel_hook
from instalador.borda.projeto import aposentadas, pecas, sinais
from instalador.nucleo.aposentadas import estado_de
from instalador.nucleo.estado import desligada


def dentro_do_projeto(proj, destino):
    """A pasta-mãe do destino, com os links resolvidos, fica dentro do projeto? Link em qualquer pasta do
    caminho que leve para fora tira o arquivo do projeto; o link no último componente é outra checagem
    (`islink`: o arquivo não é comum)."""
    raiz = os.path.realpath(proj)
    pai = os.path.realpath(os.path.dirname(destino))
    return pai == raiz or pai.startswith(raiz + os.sep)


def aposentadas_no_projeto(proj, vivos):
    """O que o kit aposentou e o projeto ainda tem. Igual ao que o kit entregou, o estado é aposentada (a
    atualização apaga); qualquer outra coisa, o que não é arquivo comum e o que o caminho tira do projeto
    (link numa pasta do caminho) é sobra, e quem decide é a pessoa. Caminho que uma peça de hoje entrega
    nunca entra: apagar peça viva é erro da declaração."""
    itens = []
    for destino, entregues, grupo in aposentadas(proj):
        if os.path.normpath(destino) in vivos or not os.path.lexists(destino):
            continue
        comum = os.path.isfile(destino) and not os.path.islink(destino) and dentro_do_projeto(proj, destino)
        itens.append({"origem": None, "destino": destino, "grupo": grupo, "sinal": None, "aposentada": True,
                      "estado": estado_de(blob(destino) if comum else None, entregues)})
    return itens


def estado_da_peca(p, tem, respostas):
    """A peça do projeto contra a do kit: fora, falta, ok, modo, defasada (de uma versão anterior) ou editada."""
    origem = os.path.join(fonte.KIT, p["origem"])
    if not tem[p["sinal"]] or desligada(p, respostas):
        return "fora"
    if not os.path.exists(p["destino"]):
        return "falta"
    b = blob(p["destino"])
    if b == blob(origem):
        return "modo" if executavel(origem) and not executavel(p["destino"]) else "ok"
    return "defasada" if b in historico(p["origem"]) else "editada"


def repor(proj, respostas, destino):
    """Uma peça só, pelo destino, pela mesma conta do atualizar: a que falta entra, a de uma versão anterior do kit é
    trocada, a editada fica. Em dia, não escreve nada."""
    tem = sinais(proj, respostas)
    alvo = os.path.join(proj, destino)
    for p in pecas(proj):
        if p["destino"] == alvo and estado_da_peca(p, tem, respostas) in ("falta", "defasada", "modo"):
            copiar(p)


def diagnosticar(proj, respostas):
    tem = sinais(proj, respostas)
    itens, pastas = [], {}
    for p in pecas(proj):
        if p.get("pasta"):
            pastas.setdefault(p["pasta"], set()).add(p["destino"])
        itens.append(dict(p, estado=estado_da_peca(p, tem, respostas)))
    aposentados = aposentadas_no_projeto(proj, {os.path.normpath(i["destino"]) for i in itens})
    itens += aposentados
    declarados = {os.path.normpath(i["destino"]) for i in aposentados}
    for pasta, esperados in pastas.items():
        if os.path.isdir(pasta):
            for raiz, dirs, arqs in os.walk(pasta):
                dirs[:] = [d for d in dirs if d != "__pycache__"]
                for a in arqs:
                    c = os.path.join(raiz, a)
                    if c not in esperados and os.path.normpath(c) not in declarados:
                        itens.append({"origem": None, "destino": c, "grupo": None, "sinal": None, "estado": "sobra"})
    for i in itens:  # antes dos grupos parados: a lista migrada não pode travar o grupo do pre-commit
        if migravel_hook(i):
            i["estado"] = "migrar"
    parados = {i["grupo"] for i in itens if i["estado"] == "editada"}
    tamanho = {}
    for i in itens:
        tamanho[i["grupo"]] = tamanho.get(i["grupo"], 0) + 1
    for i in itens:  # grupo de uma peca so nao precisa de nome na saida
        i["sozinha"] = tamanho[i["grupo"]] == 1
    return itens, parados


def copiar(i):
    """A copia do kit no lugar da do projeto, com o bit de execucao da origem."""
    origem = os.path.join(fonte.KIT, i["origem"])
    os.makedirs(os.path.dirname(i["destino"]) or ".", exist_ok=True)
    shutil.copyfile(origem, i["destino"])
    if executavel(origem):
        os.chmod(i["destino"], os.stat(i["destino"]).st_mode | 0o111)


def fazer_backup(proj, caminhos, motivo="atualizacao"):
    """Tar com as copias que saem, antes de escrever. Devolve o caminho, ou None quando nao pôde ser
    gravado: sem backup, nada se troca."""
    pasta = os.path.join(os.path.expanduser("~"), "backups-ia")
    slug = re.sub(r"[^A-Za-z0-9]", "-", os.path.basename(proj.rstrip(os.sep)))
    destino = os.path.join(pasta, "prumo-%s-%s-%s.tgz" % (motivo, slug, time.strftime("%Y%m%d-%H%M%S")))
    try:
        os.makedirs(pasta, mode=0o700, exist_ok=True)
        fd = os.open(destino, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        os.fchmod(fd, 0o600)  # 0600 desde o primeiro byte; o que ja existia mantem o modo no open
        with os.fdopen(fd, "wb") as bruto, tarfile.open(fileobj=bruto, mode="w:gz") as tar:
            for c in caminhos:
                tar.add(c, arcname=os.path.relpath(c, proj), recursive=False)
    except (OSError, tarfile.TarError):
        return None
    return destino
