#!/usr/bin/env python3
"""Os casos das regras de ferramenta que saíram da trava, pela trava inteira, com a lista que o atualizar dá a quem já usava.

Uso:  python3 tests/guarda-herdadas.test.py   (de qualquer diretório)

Monta uma pasta de projeto com o safety-net.sh, a guarda/ e o settings.json do kit, e julga os casos de
tests/guarda/casos/herdadas.txt como o gancho o chama: com a lista do instalador/guarda-herdada.json inteira, sem as duas
regras que a conf ligada liberava, e sem lista nenhuma. Os comandos destrutivos são só texto: a trava os lê, nada os
executa.

Mutações que o deixam vermelho: tirar uma regra da herança; a trava de fábrica voltar a barrar por nome de ferramenta;
a seção do SQL sair junto das de ferramenta.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True                  # rodar o teste não pode deixar __pycache__ no pacote

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PECAS = os.path.join(KIT, "pecas", "claude")
CASOS = os.path.join(KIT, "tests", "guarda", "casos", "herdadas.txt")
MARCADOR = "# A conf ligada liberava"
sys.path.insert(0, os.path.join(PECAS, "hooks", "guarda"))
import casos as portao  # noqa: E402

FALHAS = []


def conferir(nome, ok, detalhe=""):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        FALHAS.append(nome)
        print("".join("         %s\n" % linha for linha in str(detalhe)[-2000:].splitlines()), end="")


def projeto(base, nome, regras):
    """Um projeto com a trava do kit e, se `regras` não for None, a lista com elas; devolve a pasta."""
    proj = os.path.join(base, nome)
    hooks = os.path.join(proj, ".claude", "hooks")
    shutil.copytree(os.path.join(PECAS, "hooks", "guarda"), os.path.join(hooks, "guarda"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(os.path.join(PECAS, "hooks", "safety-net.sh"), hooks)
    shutil.copy(os.path.join(PECAS, "settings.json"), os.path.join(proj, ".claude"))
    if regras is not None:
        with open(os.path.join(proj, ".claude", "guarda.json"), "w", encoding="utf-8") as f:
            json.dump({"regras": regras}, f)
    return proj


def barra(proj, comando):
    """O veredito do safety-net.sh do projeto: True se barra. Saída que não é 0 nem 2 é erro do teste."""
    entrada = json.dumps({"tool_name": "Bash", "tool_input": {"command": comando}, "cwd": proj})
    r = subprocess.run(["bash", os.path.join(proj, ".claude", "hooks", "safety-net.sh")], cwd=proj, env=ENV,
                       input=entrada, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", timeout=60)
    assert r.returncode in (0, 2), r.stderr
    return r.returncode == 2


def julgar(proj, comandos):
    with ThreadPoolExecutor(max_workers=4) as fila:
        return list(fila.map(lambda c: barra(proj, c), comandos))


with open(CASOS, encoding="utf-8") as f:
    CORTE = next(n for n, linha in enumerate(f, 1) if linha.startswith(MARCADOR))
LIDOS = portao.ler(CASOS)
with open(os.path.join(KIT, "instalador", "guarda-herdada.json"), encoding="utf-8") as f:
    HERANCA = json.load(f)
SEM_AS_DUAS = [r for r in HERANCA["regras"] if r["id"] not in HERANCA["liberadas_pela_conf"]]

with tempfile.TemporaryDirectory(prefix="guarda-herdadas-") as BASE:
    BASE = os.path.realpath(BASE)
    ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    ENV.update(HOME=BASE, GIT_CONFIG_GLOBAL=os.path.join(BASE, "gitconfig"), GIT_CONFIG_NOSYSTEM="1")

    conferir("a tabela tem casos que barram e que passam, dos dois lados do marcador",
             {(s, linha > CORTE) for s, _, linha in LIDOS} >= {("B", False), ("P", False), ("B", True)})
    errados = []
    for nome, regras, liberados in (("inteira", HERANCA["regras"], False), ("sem-as-duas", SEM_AS_DUAS, True)):
        vereditos = julgar(projeto(BASE, nome, regras), [c for _, c, _ in LIDOS])
        for (sentido, comando, linha), veio in zip(LIDOS, vereditos):
            quer = sentido == "B" and not (liberados and linha > CORTE)
            if sentido != "L" and veio != quer:
                errados.append("lista %s, linha %d: quer %s: %r" % (nome, linha, "barra" if quer else "passa", comando))
    conferir("com a lista da herança, o resultado é o da 1.9.1", not errados, "\n".join(errados))

    de_fabrica = projeto(BASE, "sem-lista", None)
    soltos = ["docker system prune -a", "kubectl delete pod meu-pod", "php artisan migrate:fresh",
              "php artisan migrate", "php artisan tinker --execute 'DB::table(\"t\")->delete();'"]
    presos = [c for c, veio in zip(soltos, julgar(de_fabrica, soltos)) if veio]
    conferir("sem a lista, a trava de fábrica não barra o que é de ferramenta", not presos, presos)
    conferir("sem a lista, o SQL segue barrado",
             barra(de_fabrica, "php artisan tinker --execute 'DB::statement(\"TRUNCATE TABLE t\");'"))

print("guarda-herdadas: %d caso(s), %d falha(s)" % (len(LIDOS), len(FALHAS)))
sys.exit(1 if FALHAS else 0)
