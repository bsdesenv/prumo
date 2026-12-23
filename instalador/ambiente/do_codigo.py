"""O arquivo do ambiente que também está no git do código: quais são, a lista curta e o comando que os tira de lá.

A lista troca os arquivos pela pasta quando tudo o que o git do código tem nela é do ambiente. O comando só tira
do git: o arquivo fica no disco.
"""
import os
import shlex
import subprocess

from instalador.ambiente.contrato import VARIAVEIS_DO_PROJETO


def especificacao(caminhos):
    """Os caminhos de prumo/caminhos como pathspec do git; a linha com "!" é a negada, e vale como no info/exclude:
    com barra no fim, o que está dentro da pasta; sem barra, o próprio nome e o que está dentro dele."""
    saida = []
    for c in caminhos:
        if not c.startswith("!"):
            saida.append(":(literal)" + c)
            continue
        nomes = [c[1:] + "**"] if c.endswith("/") else [c[1:], c[1:] + "/**"]
        saida += [":(exclude,glob)" + n for n in nomes]
    return saida


def no_git(projeto, pathspec=()):
    """Os arquivos que o git do código rastreia (commit ou índice), todos ou só os do pathspec."""
    env = {k: v for k, v in os.environ.items() if k not in VARIAVEIS_DO_PROJETO}
    r = subprocess.run(["git", "-C", projeto, "ls-files", "-z", "--", *pathspec], env=env, capture_output=True,
                       check=False)
    return [os.fsdecode(n) for n in r.stdout.split(b"\0") if n] if r.returncode == 0 else []


def resumir(todos, achados):
    """Os achados, com "pasta/" no lugar dos arquivos quando todo o rastreado dela está entre eles."""
    fora = set(todos) - set(achados)
    misturadas = {"/".join(p.split("/")[:i]) for p in fora for i in range(1, p.count("/") + 1)}
    saida = set()
    for caminho in achados:
        partes = caminho.split("/")
        pastas = ("/".join(partes[:i]) for i in range(1, len(partes)))
        saida.add(next((p + "/" for p in pastas if p not in misturadas), caminho))
    return sorted(saida)


def comando(entradas):
    """O git rm --cached da lista, com o nome que tem espaço ou sinal entre aspas."""
    aspas = (lambda c: '"%s"' % c if " " in c else c) if os.name == "nt" else shlex.quote
    pasta = "-r " if any(e.endswith("/") for e in entradas) else ""
    return "git rm %s--cached %s" % (pasta, " ".join(aspas(e.rstrip("/")) for e in entradas))
