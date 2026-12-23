#!/usr/bin/env python3
"""Prova da entrada do prumo ambiente na raiz (ambiente.py): o despacho dos sete subcomandos, a forma dos
argumentos, os códigos de saída e um caso real por subprocess.

No despacho, as funções dos módulos viram dublês que anotam a chamada e devolvem um código: o que se prova é
que cada subcomando chega à sua função com os argumentos certos, e que o código volta como saiu. O caso real
roda o ambiente.py num projeto git sem grupo à parte, com o HOME e a configuração global do git num tempdir.
"""
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)

import ambiente as A  # noqa: E402
from instalador import problemas as PB
from instalador.ambiente import local as L  # noqa: E402
from instalador.ambiente.clonar import AmbienteClonar  # noqa: E402
from instalador.ambiente.contrato import ContratoAmbiente as C  # noqa: E402
from instalador.ambiente.troca import AmbienteTroca  # noqa: E402

FALHAS = []
TMP = os.path.realpath(tempfile.mkdtemp(prefix="ambiente-comando-"))
PROJ = os.path.join(TMP, "projeto")
CASA = os.path.join(TMP, "casa")
URL = "https://servidor.exemplo.test/org/ambiente.git"
SETE = ("iniciar", "clonar", "estado", "salvar", "enviar", "receber", "remoto")
CHAMADAS = []

# Código que cada função devolve no dublê: um valor distinto por caminho, para provar a passagem.
CODIGOS = {"iniciar": C.SAIDA_FEITO, "salvar": C.SAIDA_RECUSADO, "estado": C.SAIDA_FEITO,
           "remoto": C.SAIDA_RECUSADO, "clonar": C.SAIDA_SERVIDOR_FORA, "enviar": C.SAIDA_OUTRO_ANDOU,
           "receber": C.SAIDA_OUTRO_ANDOU}


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        FALHAS.append(nome)


def dublê(nome):
    def chamada(*args, **kwargs):
        CHAMADAS.append((nome, args, kwargs))
        return CODIGOS[nome]
    return chamada


@contextlib.contextmanager
def dublados():
    """Troca as sete funções pelos dublês e devolve tudo ao fim, mesmo com falha."""
    alvos = [(L, "iniciar"), (L, "salvar"), (L, "estado"), (L, "remoto"),
             (AmbienteClonar, "clonar"), (AmbienteTroca, "enviar"), (AmbienteTroca, "receber")]
    guardados = [(objeto, nome, vars(objeto)[nome]) for objeto, nome in alvos]
    CHAMADAS.clear()
    try:
        for objeto, nome in alvos:
            f = dublê(nome)
            setattr(objeto, nome, staticmethod(f) if isinstance(objeto, type) else f)
        yield
    finally:
        for objeto, nome, original in guardados:
            setattr(objeto, nome, original)


def na_pasta_do_projeto(fn):
    antes = os.getcwd()
    os.chdir(PROJ)
    try:
        return fn()
    finally:
        os.chdir(antes)


class _QualquerFuncao:
    """Igual a toda função: o enviar recebe a conta de "o assistente ainda tem o que fazer"."""

    def __eq__(self, outro):
        return callable(outro)


def caso_despacho():
    esperado = [
        (["iniciar"], "iniciar", (PROJ,), {}),
        (["salvar"], "salvar", (PROJ,), {}),
        (["estado"], "estado", (PROJ,), {"por_terminar": _QualquerFuncao()}),
        (["remoto", URL], "remoto", (PROJ, URL), {}),
        (["clonar", URL], "clonar", (PROJ, URL), {}),
        (["enviar"], "enviar", (PROJ,), {"aceitar": False, "por_terminar": _QualquerFuncao()}),
        (["enviar", "--aceitar"], "enviar", (PROJ,), {"aceitar": True, "por_terminar": _QualquerFuncao()}),
        (["receber"], "receber", (PROJ,), {}),
    ]
    with dublados():
        for argv, nome, args, kwargs in esperado:
            CHAMADAS.clear()
            codigo = na_pasta_do_projeto(lambda: A.main(argv))
            conferir(f"{' '.join(argv)} chega a {nome} com os argumentos certos e sai {CODIGOS[nome]}",
                     codigo == CODIGOS[nome] and CHAMADAS == [(nome, args, kwargs)])
    conferir("o ambiente.py conhece exatamente os sete subcomandos que o teste prova", set(A.SUBCOMANDOS) == set(SETE))


ERRADOS = [
    [],
    ["fazer-algo"],
    ["Iniciar"],
    ["iniciar", "x"],
    ["estado", "x"],
    ["salvar", "x"],
    ["receber", "x"],
    ["clonar"],
    ["clonar", URL, "x"],
    ["remoto"],
    ["remoto", URL, "x"],
    ["enviar", "--x"],
    ["enviar", "--aceitar", "x"],
]


def caso_formas_erradas():
    with dublados():
        for argv in ERRADOS:
            CHAMADAS.clear()
            erro = io.StringIO()
            with contextlib.redirect_stderr(erro):
                codigo = na_pasta_do_projeto(lambda: A.main(argv))
            ok = codigo == C.SAIDA_USO and CHAMADAS == [] and all(s in erro.getvalue() for s in SETE)
            conferir(f"{argv or '(vazio)'} sai 2, sem chamar função, com a linha de uso dos sete", ok)


def rodar_ambiente(args, cwd):
    """O ambiente.py por subprocess, como o shim o roda: python3 -E -s, sem variável de git do ambiente."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["HOME"] = CASA
    env["GIT_CONFIG_GLOBAL"] = os.path.join(CASA, "gitconfig")
    env["GIT_AUTHOR_NAME"] = env["GIT_COMMITTER_NAME"] = "prova"
    env["GIT_AUTHOR_EMAIL"] = env["GIT_COMMITTER_EMAIL"] = "prova@exemplo.test"
    return subprocess.run([sys.executable, "-E", "-s", os.path.join(AQUI, "ambiente.py"), *args],
                          cwd=cwd, env=env, capture_output=True, text=True, check=False)


def caso_real():
    os.makedirs(CASA, exist_ok=True)
    subprocess.run(["git", "init", "-q", PROJ], check=True, capture_output=True)
    r = rodar_ambiente(["salvar"], PROJ)
    conferir("salvar num projeto sem grupo à parte sai 1 com a instrução do atalho 4",
             r.returncode == C.SAIDA_RECUSADO and "atalho 4" in r.stdout and "grupo à parte" in r.stdout)
    r = rodar_ambiente(["iniciar"], PROJ)
    conferir("iniciar num projeto sem grupo à parte sai 1 com a instrução do atalho 4",
             r.returncode == C.SAIDA_RECUSADO and "atalho 4" in r.stdout)
    r = rodar_ambiente(["estado"], PROJ)
    conferir("estado sai 0 (o plano: o estado sai sempre 0) e diz que não há ambiente",
             r.returncode == C.SAIDA_FEITO and "ligação: este projeto não tem ambiente" in r.stdout)
    r = rodar_ambiente(["remoto", URL], PROJ)
    conferir("remoto sem ambiente iniciado sai 1 e manda iniciar primeiro",
             r.returncode == C.SAIDA_RECUSADO and "ainda não foi iniciado" in r.stdout)
    r = rodar_ambiente(["clonar", os.path.join(TMP, "nao-existe", "ambiente.git")], PROJ)
    conferir(f"clonar de servidor que não responde sai {C.SAIDA_SERVIDOR_FORA}",
             r.returncode == C.SAIDA_SERVIDOR_FORA)
    r = rodar_ambiente(["--help"], PROJ)
    conferir("ambiente --help sai 0, lista os sete subcomandos e não tem o inglês do argparse",
             r.returncode == C.SAIDA_FEITO and all(p in r.stdout for p in ("iniciar", "clonar", "estado", "salvar", "enviar", "receber", "remoto"))
             and "usage" not in r.stdout and "options:" not in r.stdout and "show this help" not in r.stdout)
    conferir("ambiente --help: nenhuma linha passa de 80 colunas", all(len(l) <= 80 for l in r.stdout.split("\n")))
    r = rodar_ambiente(["fazer-algo"], PROJ)
    conferir("subcomando desconhecido, no processo real, sai 2 com o uso",
             r.returncode == C.SAIDA_USO and f"uso: {PB.AMBIENTE} iniciar" in r.stderr)


def main():
    try:
        os.makedirs(PROJ, exist_ok=True)
        caso_despacho()
        caso_formas_erradas()
        caso_real()
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"\n{len(FALHAS)} falha(s)")
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
