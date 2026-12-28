#!/usr/bin/env python3
"""Harness do destrutivo da guarda: o que apaga ou reverte barra em toda forma de escrever, e o dia a dia passa.

Uso:  python3 tests/guarda-destrutivo.test.py   (de qualquer diretório)

Os exemplos que barram são os das regras do kit (dados/regras/) e os das HERDADAS, as que saíram do kit e vão à lista do
projeto. Cada um é julgado nas FORMAS de escrever um comando e ao lado de um pedaço que o leitor não lê. Os inofensivos
são os casos P de inofensivos.txt e citam-env.txt, julgados pelos dois juízes. Confere também o formato de uma regra.
A guarda só lê o texto: nenhum comando é executado.
"""
import json
import os
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True                  # rodar o teste não pode deixar __pycache__ no pacote

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACOTE = os.path.join(KIT, "pecas", "claude", "hooks", "guarda")
CASOS = os.path.join(KIT, "tests", "guarda", "casos")
sys.path.insert(0, PACOTE)
import casos as portao  # noqa: E402
import dados  # noqa: E402
import destrutivo  # noqa: E402
import regras  # noqa: E402
import segredo  # noqa: E402
import usos  # noqa: E402

HERDADAS = r"""[
 {"id": "container-prune", "programa": ["docker", "podman", "nerdctl"], "argumentos": ["prune"],
  "motivo": "remove em massa containers, imagens, volumes ou redes",
  "barra": ["docker system prune -a", "docker volume prune", "docker image prune", "podman system prune -a --volumes"],
  "passa": ["docker ps", "docker logs app"]},
 {"id": "container-rm-forca", "programa": ["docker", "podman", "nerdctl"], "subcomando": ["rm"], "opcoes": [["-f", "--force"]],
  "motivo": "força a remoção do container", "barra": ["docker rm -f app", "podman rm --force app"],
  "passa": ["docker rm app", "docker ps"]},
 {"id": "container-apaga-imagem", "programa": ["docker", "podman", "nerdctl"], "subcomando": ["rmi"],
  "motivo": "remove a imagem", "barra": ["docker rmi app"], "passa": ["docker images"]},
 {"id": "container-volume-rede", "programa": ["docker", "podman", "nerdctl"], "subcomando": ["volume rm", "network rm"],
  "motivo": "remove volume (com os dados) ou rede",
  "barra": ["docker volume rm dados", "podman volume rm dados", "docker network rm rede"],
  "passa": ["docker volume ls", "docker network ls"]},
 {"id": "kubectl-apaga", "programa": ["kubectl", "oc"], "subcomando": ["delete"], "motivo": "apaga recursos do cluster",
  "barra": ["kubectl delete namespace producao", "kubectl delete pod x"], "passa": ["kubectl get pods"]},
 {"id": "kubectl-em-massa", "programa": ["kubectl", "oc"], "opcoes": [["--all", "--force"]],
  "motivo": "age em todos os recursos, ou à força",
  "barra": ["kubectl scale deployment --all --replicas=0", "kubectl apply --force -f x.yaml"],
  "passa": ["kubectl get pods", "kubectl get pods --all-namespaces"]},
 {"id": "orm-remove", "texto": "->\\s*(force)?delete\\(|->\\s*truncate\\(",
  "motivo": "remove registro pelo ORM, que o SQL não alcança",
  "barra": ["php artisan tinker --execute 'DB::table(\"t\")->delete();'",
            "php artisan tinker --execute 'M::where(\"id\", 5)->forceDelete();'"],
  "passa": ["php artisan tinker --execute 'echo DB::table(\"t\")->count();'"]},
 {"id": "orm-schema", "texto": "\\bschema::\\s*drop[a-z]*\\b|\\bdb::\\s*unprepared\\(",
  "motivo": "remove estrutura, ou roda SQL cru sem bind",
  "barra": ["php artisan tinker --execute 'Schema::dropIfExists(\"t\");'",
            "php artisan tinker --execute 'DB::unprepared(\"x\");'"],
  "passa": ["php artisan tinker --execute \"Schema::hasColumn('t','a')\""]},
 {"id": "tinker-factory", "programa": ["artisan"], "subcomando": ["tinker"], "texto": "::\\s*factory\\s*\\(",
  "motivo": "o make() grava na base de verdade; factory só em teste",
  "barra": ["php artisan tinker --execute 'App\\Models\\M::factory()->make();'"],
  "passa": ["php -r 'App\\Models\\M::factory()->make();'"]},
 {"id": "artisan-migrate", "programa": ["artisan"], "subcomando": ["migrate"],
  "motivo": "altera o schema do banco; quem roda é o humano",
  "barra": ["php artisan migrate", "php artisan migrate --force"],
  "passa": ["php artisan migrate:status", "php artisan test"]},
 {"id": "artisan-semeia", "programa": ["artisan"], "subcomando": ["db:seed"],
  "motivo": "grava dado no banco; quem roda é o humano",
  "barra": ["php artisan db:seed", "php artisan db:seed --class=X"], "passa": ["php artisan route:list"]},
 {"id": "artisan-zera", "programa": ["artisan"],
  "subcomando": ["migrate:fresh", "migrate:reset", "migrate:refresh", "migrate:rollback", "db:wipe"],
  "motivo": "zera ou reverte o banco, e nunca se libera",
  "barra": ["php artisan migrate:fresh", "php artisan db:wipe", "./vendor/bin/sail artisan migrate:fresh",
            "php artisan migrate:rollback"],
  "passa": ["php artisan migrate:status"]}
]"""

# (nome, moldura): o `{c}` é o comando como está, e o `{a}`, o comando entre aspas simples
FORMAS = (
    ("direto", "{c}"), ("sudo", "sudo {c}"), ("env", "A=1 {c}"), ("env-programa", "env A=1 {c}"), ("cd", "cd x && {c}"),
    ("ponto-e-vírgula", "ls; {c}"), ("ou", "false || {c}"), ("subshell", "( {c} )"), ("chaves", "{{ {c}; }}"),
    ("se", "if true; then {c}; fi"), ("para", "for i in 1 2; do {c}; done"), ("fundo", "{c} &"), ("timeout", "timeout 5 {c}"),
    ("sh -c", "sh -c {a}"), ("bash -lc", "bash -lc {a}"), ("ssh", "ssh h {a}"), ("docker exec", "docker exec app sh -c {a}"),
    ("compose exec", "docker compose exec -T app sh -c {a}"), ("substituição", "x=$({c})"),
    ("heredoc sh", "sh <<'EOF'\n{c}\nEOF"), ("depois do fundo", "ls & {c}"), ("linha de baixo", "ls\n{c}"),
    ("substituição de processo", "cat <({c})"),
)
ILEGIVEL = "{c}; foo | sh"       # o shell que roda o que outro imprime não se lê

PROGRAMAS, SEGREDOS = dados.carregar()
KIT_REGRAS = destrutivo.carregar()
TABELA = KIT_REGRAS + [dict(regras.validar(r, "HERDADAS"), lista="projeto") for r in json.loads(HERDADAS)]
resultados = []
RAIZ = tempfile.mkdtemp(prefix="guarda-destrutivo-")


def conferir(nome, condicao):
    resultados.append((nome, bool(condicao)))


def julga(comando, tabela=TABELA):
    return destrutivo.do_comando(usos.visiveis(comando, RAIZ, PROGRAMAS), tabela, PROGRAMAS)


def aspas(c):
    return "'" + c.replace("'", "'\\''") + "'"


def soltos(nome, comandos):
    """Confere que todos barram, e mostra os primeiros que passam."""
    passam = [c for c in comandos if julga(c) is None]
    for c in passam[:10]:
        print("  passou: %r" % c)
    conferir(nome, not passam)


def recusa(nome, regra, trecho):
    """A regra, num arquivo, não carrega, e a mensagem diz o arquivo e o `trecho`."""
    arquivo = os.path.join(RAIZ, "regra.json")
    with open(arquivo, "w", encoding="utf-8") as f:
        f.write(regra if isinstance(regra, str) else json.dumps([regra]))
    try:
        regras.ler(arquivo)
    except regras.ErroRegra as e:
        conferir(nome, str(e).startswith(arquivo + ": ") and trecho in str(e))
        return
    conferir(nome, False)


BARRAM = [c for r in TABELA for c in r["barra"]]
conferir("o kit traz 45 regras, e as herdadas são 12", len(KIT_REGRAS) == 45 and len(TABELA) == 57)
conferir("nenhum id se repete", len({r["id"] for r in TABELA}) == len(TABELA))
conferir("são 23 formas", len(FORMAS) == 23)
soltos("cada exemplo barra nas 23 formas", [f.format(c=c, a=aspas(c)) for c in BARRAM for _, f in FORMAS])
soltos("ao lado de um pedaço ilegível também barra", ["ssh h " + aspas(ILEGIVEL.format(c=c)) for c in BARRAM])

presos = [(c, m) for c, m in ((c, julga(c)) for r in TABELA for c in r["passa"]) if m]
for c, motivo in presos[:10]:
    print("  barrou: %r -> %s" % (c, motivo))
conferir("nenhum exemplo que devia passar é barrado", not presos)

PASSAM = [c for nome in ("inofensivos.txt", "citam-env.txt")
          for s, c, _ in portao.ler(os.path.join(CASOS, nome)) if s == "P"]
barrados = [(c, m) for c, m in ((c, segredo.julga(c, RAIZ, PROGRAMAS, SEGREDOS) or julga(c)) for c in PASSAM) if m]
for c, motivo in barrados[:10]:
    print("  barrou: %r -> %s" % (c, motivo))
conferir("os inofensivos são 1.283 ou mais (%d)" % len(PASSAM), len(PASSAM) >= 1283)
conferir("nenhum inofensivo é barrado", not barrados)

for comando in ("echo git push --force", "git commit -m 'git reset --hard'", "grep -rn 'rm -rf' docs",
                "cat > notas.md <<'E'\nrm -rf x\nE", "rm -r -- x -f"):
    conferir("o texto que só se mostra, e a opção depois do `--`, passam: %r" % comando, julga(comando) is None)
# o `-SW` é só texto para o git, e não esconde o `.` que vem depois; o `-S` que assina não leva o `-i`
soltos("a opção que vira texto não esconde o que vem depois", ["git restore -SW .", "git rebase -S -i HEAD~3"])
achado = julga("git push origin +main", KIT_REGRAS)
conferir("o motivo diz a regra e a lista, e leva o que fazer em vez disso",
         achado == "sobrescreve o histórico remoto (regra git-push-forca-refspec, lista do kit)"
         and achado.em_vez == "git push --force-with-lease")
herdado = julga("php artisan db:wipe")
conferir("a regra herdada diz a lista do projeto, e sem `em_vez` não inventa um",
         "(regra artisan-zera, lista do projeto)" in herdado and herdado.em_vez is None)

# ---- o formato: a regra fora dele não carrega, e a mensagem diz o arquivo, a regra e o campo
BOA = {"id": "x", "programa": ["x"], "motivo": "m", "barra": ["x a"], "passa": ["y"]}
SEM_PROGRAMA = {k: v for k, v in BOA.items() if k != "programa"}
for campo in ("barra", "passa"):
    recusa("regra sem exemplo não carrega", {k: v for k, v in BOA.items() if k != campo},
           "regra x: campo %s faltando" % campo)
    recusa("regra com a lista de exemplos vazia não carrega (%s)" % campo, dict(BOA, **{campo: []}),
           "regra x: campo %s de tipo errado ou vazio" % campo)
recusa("campo que não existe não carrega", dict(BOA, programas=["x"]), "regra x: campo programas não existe")
for campo, valor in (("programa", "x"), ("opcoes", ["-f"]), ("motivo", ["m"]), ("para_o_shell", "sim"), ("subcomando", [1])):
    recusa("valor de tipo errado não carrega (%s)" % campo, dict(BOA, **{campo: valor}), "regra x: campo %s de tipo" % campo)
recusa("regex que não compila não carrega", dict(BOA, texto="("), "regra x: campo texto não compila")
recusa("regra sem programa nem texto não carrega", SEM_PROGRAMA, "campo programa faltando")
recusa("opção sem programa não carrega", dict(SEM_PROGRAMA, texto="a", opcoes=[["-f"]]), "campo programa faltando")
recusa("o que não é objeto não carrega", '["x"]', "não é um objeto")
recusa("o que não é lista não carrega", "{}", "deve ser uma lista")
recusa("o JSON quebrado não carrega", "[", "não lê")
vazia = os.path.join(RAIZ, "vazia")
os.makedirs(vazia)
try:
    destrutivo.carregar(vazia)
    conferir("a pasta sem regra não solta os comandos", False)
except regras.ErroRegra:
    conferir("a pasta sem regra não solta os comandos", True)

shutil.rmtree(RAIZ, ignore_errors=True)
falhas = [n for n, ok in resultados if not ok]
for n, ok in resultados:
    print(("ok     " if ok else "FALHA  ") + n)
print("guarda-destrutivo: %d caso(s), %d falha(s)" % (len(resultados), len(falhas)))
sys.exit(1 if falhas else 0)
