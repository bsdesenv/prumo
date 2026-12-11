#!/usr/bin/env python3
"""Shellcheck com linha de base: só o aviso novo barra.

Uso: python3 manutencao/verificar-shellcheck.py [--raiz DIR] [--base ARQ] [--gravar] [--shellcheck BIN]

Roda o shellcheck (severidade warning e error) em todo arquivo de shell versionado. O dialeto vem do
próprio arquivo: o shebang, ou a diretiva `# shellcheck shell=...` antes do primeiro comando. Cada aviso
vira uma impressão digital `arquivo, código, texto da linha`, que não muda quando a linha só anda.
Sai 0 sem aviso novo; 1 com aviso novo (lista arquivo:linha, código, mensagem e o que fazer); 2 sem o
shellcheck ou com uso errado. Com --gravar, reescreve a linha de base com os avisos de hoje.
"""
import argparse
import collections
import hashlib
import json
import os
import shutil
import subprocess
import sys

PROVAS = "docs/plans/"  # os planos e as provas deles são dados do projeto, não código do kit


def arquivos_de_shell(raiz):
    saida = subprocess.run(["git", "-C", raiz, "ls-files"], capture_output=True, text=True, check=True).stdout
    achados = []
    for nome in saida.splitlines():
        if nome.startswith(PROVAS) or not os.path.isfile(os.path.join(raiz, nome)):
            continue
        with open(os.path.join(raiz, nome), "rb") as f:
            primeira = f.readline(200).decode("utf-8", "replace")
        if nome.endswith(".sh") or (primeira.startswith("#!") and primeira.rstrip().split("/")[-1] in ("sh", "bash", "env sh", "env bash")):
            achados.append(nome)
    return achados


def digitais(raiz, avisos):
    linhas_de = {}
    contagem = collections.Counter()
    exemplo = {}
    for a in avisos:
        if a["file"] not in linhas_de:
            with open(os.path.join(raiz, a["file"]), encoding="utf-8", errors="replace") as f:
                linhas_de[a["file"]] = f.read().split("\n")
        texto = " ".join(linhas_de[a["file"]][a["line"] - 1].split())
        chave = "%s\tSC%d\t%s" % (a["file"], a["code"], hashlib.sha1(texto.encode()).hexdigest()[:12])
        contagem[chave] += 1
        exemplo.setdefault(chave, a)
    return contagem, exemplo


def versao_do(binario):
    saida = subprocess.run([binario, "--version"], capture_output=True, text=True).stdout
    for linha in saida.splitlines():
        if linha.startswith("version:"):
            return linha.split(":", 1)[1].strip()
    return "?"


def main():
    p = argparse.ArgumentParser(description="Shellcheck com linha de base: só o aviso novo barra.")
    p.add_argument("--raiz", default=".")
    p.add_argument("--base", default="manutencao/shellcheck.base")
    p.add_argument("--gravar", action="store_true", help="reescreve a linha de base com os avisos de hoje")
    p.add_argument("--shellcheck", default="shellcheck")
    a = p.parse_args()
    binario = shutil.which(a.shellcheck)
    if not binario:
        print("verificar-shellcheck: o shellcheck não está no PATH. Instale-o (no CI do ubuntu ele já vem) "
              "ou aponte com --shellcheck.", file=sys.stderr)
        return 2
    raiz = os.path.abspath(a.raiz)
    alvos = arquivos_de_shell(raiz)
    if not alvos:
        print("verificar-shellcheck: nenhum arquivo de shell versionado")
        return 0
    r = subprocess.run([binario, "-f", "json1", "-S", "warning", "-x"] + alvos, cwd=raiz, capture_output=True, text=True)
    if r.returncode not in (0, 1) or not r.stdout.strip():
        print("verificar-shellcheck: o shellcheck saiu %d sem relatório: %s" % (r.returncode, r.stderr.strip()[:300]), file=sys.stderr)
        return 2
    try:
        comentarios = json.loads(r.stdout)["comments"]
    except (ValueError, KeyError):
        print("verificar-shellcheck: o relatório do shellcheck não é o json1 esperado", file=sys.stderr)
        return 2
    versao = versao_do(binario)
    hoje, exemplo = digitais(raiz, comentarios)
    caminho_base = os.path.join(raiz, a.base)
    if a.gravar:
        with open(caminho_base, "w", encoding="utf-8") as f:
            f.write("# linha de base do shellcheck %s: arquivo, código e digital do texto da linha (uma por aviso)\n" % versao)
            for chave in sorted(hoje.elements()):
                f.write(chave + "\n")
        print("verificar-shellcheck: linha de base gravada, %d aviso(s) em %d arquivo(s)" % (sum(hoje.values()), len(alvos)))
        return 0
    base = collections.Counter()
    versao_base = "?"
    if os.path.exists(caminho_base):
        with open(caminho_base, encoding="utf-8") as f:
            for linha in f:
                if linha.startswith("#"):
                    versao_base = linha.split("shellcheck")[1].split(":")[0].strip()
                elif linha.strip():
                    base[linha.rstrip("\n")] += 1
    novos = hoje - base
    sumiram = base - hoje
    if versao != versao_base:
        print("nota: a linha de base é do shellcheck %s; este é o %s" % (versao_base, versao))
    if sumiram:
        print("nota: %d aviso(s) da linha de base sumiram; rode com --gravar para enxugá-la" % sum(sumiram.values()))
    if novos:
        for chave in sorted(novos):
            c = exemplo[chave]
            print("%s:%d: SC%d %s" % (c["file"], c["line"], c["code"], c["message"]))
        print("verificar-shellcheck: %d aviso(s) novo(s). Corrija; se for de propósito, ponha `# shellcheck disable=SCnnnn` "
              "com o motivo na linha de cima." % sum(novos.values()))
        return 1
    print("verificar-shellcheck: nenhum aviso novo (%d arquivo(s), %d na linha de base)" % (len(alvos), sum(base.values())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
