"""O juiz do segredo: toda citação do arquivo tem de ser explicada.

Ele não pergunta se o programa lê arquivo. Pergunta se o comando cita um arquivo de segredo fora de um uso inofensivo: ver
se existe, listar, mudar permissão, excluir de uma busca, entregar a quem só o carrega (--env-file). Citação que ninguém
explica barra, e o que a guarda não consegue ler também."""
from __future__ import annotations

import fnmatch
import os
import re

EXEMPLO = r"(?:example|exemplo|sample|dist|template|tpl)"
# Cita: .env, .env.local, backend/.env, "/app/.env", prod.env. Não cita: process.env, \.env (regex), :!.env (exclusão),
# [0].env (campo), .env.example (modelo público).
_CITA = r"(?<![\w.%s!)\]^])(?!%s\.env)(?:[\w-]+)?\.env(?:rc)?(?!\.%s\b)(?:\.[\w-]+)*(?![\w-])"
CITA = re.compile(_CITA % ("\\\\", EXEMPLO, EXEMPLO))
# Antes de ler, `cat \.env` já é o arquivo (o shell tira a barra); depois de lido, a barra marca o regex e não cita.
ANTES_DE_LER = re.compile(_CITA % ("", EXEMPLO, EXEMPLO))
EXCLUI = re.compile(r"(?<!\S):[!^]\S*|:\(exclude\)\S*")      # pathspec do git que exclui: ':!.env'
CAMPO = re.compile(r"\b(?:process|meta|Deno|Bun|app|config|self|this)\.env\b")

SO_OLHA = {"test", "[", "[[", "ls", "stat", "chmod", "chown", "du", "realpath", "readlink", "basename", "dirname", "file",
           "which", "type", "tree"}
GIT_SO_OLHA = {"check-ignore", "status", "ls-files"}
FIND_AGE = {"-exec", "-execdir", "-ok", "-okdir", "-delete", "-fprint", "-fprintf", "-fls"}
# Opções que carregam ou excluem o arquivo sem mostrá-lo.
CARREGA = ("--env-file", "--envfile", "--exclude", "--exclude-dir", "--ignore", "--secret")
CARREGA_CURTA = {"zip": {"-x"}, "dotenv": {"-e", "-f"}, "dotenvx": {"-f"}, "tree": {"-I"}}


def _curinga(palavra):
    """O curinga que o shell expande até o .env: .e*, .en?, .[e]nv. O * sozinho não alcança arquivo oculto."""
    ultima = palavra.strip("\"'").split("/")[-1]
    return ultima.startswith(".") and any(c in ultima for c in "*?[") and fnmatch.fnmatchcase(".env", ultima)


def cita(texto, regex=CITA):
    return bool(regex.search(CAMPO.sub("", EXCLUI.sub("", texto)))) or any(_curinga(p) for p in texto.split())


def _carregadas(uso):
    curtas = CARREGA_CURTA.get(uso.programa, set())
    out = set()
    for i, p in enumerate(uso.palavras):
        if p.startswith(tuple(o + "=" for o in CARREGA)):
            out.add(i)
        elif p in CARREGA or p in curtas:
            out.add(i + 1)
    return out


def _so_olha(uso):
    ps = uso.palavras[uso.inicio:]
    if uso.programa in SO_OLHA:
        return True
    if uso.programa == "find":
        return not FIND_AGE.intersection(ps)
    if uso.programa == "git":
        sub = next((p for p in ps[1:] if not p.startswith("-")), "")
        return sub in GIT_SO_OLHA or (sub == "rm" and "--cached" in ps) or (
            sub == "log" and not any(p in ("-p", "--patch", "-u") or p.startswith(("-S", "-G", "-L")) for p in ps))
    return False


def julga(texto, ler_usos):
    """O motivo, ou None. ler_usos é usos.usos, só chamado quando o texto cita o segredo."""
    if not cita(texto, ANTES_DE_LER):
        return None
    try:
        lidos = ler_usos(texto)
    except Exception:
        return "o comando cita um arquivo de segredo e a guarda não conseguiu lê-lo: escreva-o em partes mais simples"
    for uso in lidos:
        alvo = next((a for a in uso.escreve if cita(a)), None)
        if alvo:
            return "escreve em %s" % alvo
        alvo = next((a for a in uso.le if cita(a)), None)
        if alvo:
            return "lê %s" % alvo
        if any(cita(t) for t in uso.recebe + uso.veio):
            return "entrega a %s um texto que abre o arquivo de segredo" % (uso.programa or "um programa")
        if not uso.palavras:
            continue                    # f=.env sozinho não abre nada: quem o usa depois já vem com o valor posto
        carregadas = _carregadas(uso)
        citada = next((p for i, p in uso.conferidas() if i not in carregadas and cita(p)), None)
        if citada and not _so_olha(uso):
            return "%s abre %s" % (uso.programa or os.path.basename(uso.palavras[0]), citada)
    return None
