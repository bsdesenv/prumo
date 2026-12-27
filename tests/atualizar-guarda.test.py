#!/usr/bin/env python3
"""A herança da lista de guarda: quem já tinha a trava e não tem a lista a recebe com o que saiu do kit.

Monta um kit próprio (os arquivos deste, num git novo; o atualizar recusa kit sujo), instala em projetos e os
deixa como os de antes: com a trava e sem a lista, com cada forma da conf. O atualizar e o instalar rodam como
processo. Os comandos destrutivos são só texto: a trava os lê, nada os executa. No ambiente à parte, a bancada é
a do ambiente-dois-devs. HOME e GIT_CONFIG_GLOBAL são falsos, num tempdir.

Mutações que o deixam vermelho: o instalar por cima criar a lista vazia; a herança ignorar a conf; tomar por ligada a
conf que não vale; mexer na lista que já existe; a saída da conf não chegar ao ambiente.
"""
import atexit
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
BASE = os.path.realpath(tempfile.mkdtemp(prefix="atualizar-guarda-"))
atexit.register(shutil.rmtree, BASE, True)
CASA = os.path.join(BASE, "home")
os.environ["PRUMO_SEM_DETECCAO"] = "1"  # a máquina não marca agentes: o teste é o mesmo em toda máquina
ENV = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "GITHUB_")) and k != "PRUMO_SO_PADROES"}
ENV.update(HOME=CASA, GIT_CONFIG_GLOBAL=os.path.join(BASE, "gitconfig"), GIT_CONFIG_NOSYSTEM="1",
           PYTHONDONTWRITEBYTECODE="1")
FALHAS = []
LISTA = ".claude/guarda.json"
CONF = ".claude/hooks/safety-net.conf"
SEM_RESPOSTA = "__O_QUE_O_PROJETO_USA__"
LIGADA = "# o banco nasce de migration\r\n\r\n  BANCO_NASCE_DE_MIGRATION=1  \r\n"
NAO_VALEM = ("BANCO_NASCE_DE_MIGRATION=1\nLIBERAR=tudo\n",
             "BANCO_NASCE_DE_MIGRATION=1\nBANCO_NASCE_DE_MIGRATION=0\n",
             "BANCO_NASCE_DE_MIGRATION = 1\n")
# o nome do caso, o conteúdo da conf, quantas regras a lista tem e o nome da prova disso
CASOS = (
    ("sem a conf", None, 12, "sem a conf, a lista nasce com 12 regras"),
    ("com a conf ligada", LIGADA, 10, "com a conf ligada, a lista nasce com 10 regras"),
    ("com a conf desligada", "BANCO_NASCE_DE_MIGRATION=0\n", 12, "com a conf desligada, a lista nasce com 12 regras"),
)
LIBERADOS = ("php artisan migrate", "php artisan db:seed")
SEMPRE_BARRADO = "php artisan migrate:fresh"


def conferir(nome, ok, detalhe=""):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        FALHAS.append(nome)
        print("".join("         %s\n" % linha for linha in str(detalhe)[-2000:].splitlines()), end="")


def rodar(cmd, cwd=None, entrada=None, env=None):
    r = subprocess.run(cmd, cwd=cwd, env=env or ENV, input=entrada or "", stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, universal_newlines=True, timeout=300)
    return r.returncode, r.stdout


def git(pasta, *args, env=None):
    rc, saida = rodar(["git", "-C", pasta] + list(args), env=env)
    assert rc == 0, saida


def escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        f.write(texto)


def ler(caminho):
    try:
        with open(caminho, encoding="utf-8", newline="") as f:
            return f.read()
    except OSError:
        return None


def montar_kit():
    """O kit deste clone, sem os testes e a documentação, num git próprio; devolve a pasta."""
    kit = os.path.join(BASE, "kit")
    lista = subprocess.run(["git", "-C", AQUI, "ls-files", "-co", "--exclude-standard", "-z"], capture_output=True,
                           check=True).stdout.decode("utf-8").split("\0")
    for rel in lista:
        origem = os.path.join(AQUI, rel)
        if rel and rel.split("/")[0] not in ("tests", "docs") and os.path.isfile(origem):
            os.makedirs(os.path.dirname(os.path.join(kit, rel)), exist_ok=True)
            shutil.copy2(origem, os.path.join(kit, rel))
    git(kit, "init", "-q")
    git(kit, "add", "-A")
    git(kit, "commit", "-q", "-m", "v9.0.0")
    git(kit, "tag", "v9.0.0")
    return kit


def instalar(proj, *flags):
    return rodar([sys.executable, os.path.join(KITV, "instalar.py"), "--projeto", proj, "--runtimes", "claude",
                  "--recomendado"] + list(flags))


def atualizar(proj, *flags, env=None):
    return rodar([sys.executable, os.path.join(KITV, "atualizar.py"), "--projeto", proj] + list(flags), env=env)


def projeto(nome):
    proj = os.path.join(BASE, nome)
    os.makedirs(proj)
    git(proj, "init", "-q")
    rc, saida = instalar(proj)
    assert rc == 0, saida
    return proj


def antigo(nome, conf=None):
    """Um projeto como o de antes da lista: com a trava, sem a lista, e com a conf pedida."""
    proj = os.path.join(BASE, nome)
    shutil.copytree(MOLDE, proj, symlinks=True)
    os.remove(os.path.join(proj, LISTA))
    if conf is not None:
        escrever(os.path.join(proj, CONF), conf)
    return proj


def regras_de(proj):
    return [r["id"] for r in json.loads(ler(os.path.join(proj, LISTA)) or '{"regras": []}')["regras"]]


def guarda(proj, *args):
    return rodar([sys.executable, "-I", os.path.join(proj, ".claude", "hooks", "guarda", "guarda.py")] + list(args),
                 cwd=proj)


def passa_na_trava(proj, comando):
    """O veredito do safety-net.sh do projeto, como o gancho o chama: o comando só é lido."""
    entrada = json.dumps({"tool_name": "Bash", "tool_input": {"command": comando}, "cwd": proj})
    return rodar(["bash", os.path.join(proj, ".claude", "hooks", "safety-net.sh")], cwd=proj, entrada=entrada)[0] == 0


def passa_na_guarda(proj, comando):
    return guarda(proj, "--explicar", comando)[1].strip() == "passa"


def trava_de_antes(proj):
    """Uma cópia do projeto com o safety-net.sh da 1.9.1, o último que trazia as regras de ferramenta: é o "antes"."""
    velho = subprocess.run(["git", "-C", AQUI, "show", "v1.9.1:pecas/claude/hooks/safety-net.sh"],
                           capture_output=True, encoding="utf-8", check=True).stdout
    copia = proj + "-antes"
    shutil.copytree(proj, copia, symlinks=True)
    escrever(os.path.join(copia, ".claude", "hooks", "safety-net.sh"), velho)
    return copia


def no_backup(saida):
    """O conteúdo da conf guardada no backup que a tela cita, ou None."""
    achou = [p for p in saida.split() if p.endswith(".tgz") and "prumo-guarda-" in p]
    if not achou:
        return None
    with tarfile.open(achou[-1]) as tar:
        return tar.extractfile(CONF).read().decode("utf-8")


def anuncia(saida):
    """A tela dá a lista como peça que falta ou que voltou."""
    return any(linha.split()[:2] in (["falta", LISTA], ["voltou", LISTA]) for linha in saida.splitlines())


def herdou(proj, saida, conf, quantas):
    """O que falta para a herança estar certa: a lista, os assuntos, a conf e a tela."""
    faltas = []
    ids = regras_de(proj)
    if len(ids) != quantas or ids != sorted(ids):
        faltas.append("regras: %s" % ids)
    if any(i in ids for i in ("artisan-migrate", "artisan-semeia")) != (quantas == 12) or "artisan-zera" not in ids:
        faltas.append("as duas que a conf libera: %s" % ids)
    assuntos = json.loads(ler(os.path.join(proj, LISTA)) or "{}").get("assuntos") or {}
    if len(assuntos) != 5 or set(assuntos.values()) != {SEM_RESPOSTA}:
        faltas.append("assuntos: %s" % assuntos)
    if os.path.lexists(os.path.join(proj, CONF)):
        faltas.append("a conf ficou")
    if "%s com %d regras" % (LISTA, quantas) not in " ".join(saida.split()):
        faltas.append("a tela não diz a lista")
    if ("conf liberava" in saida) != (quantas == 10):
        faltas.append("a tela sobre o que a conf liberava")
    if conf is not None and ("safety-net.conf saiu" not in " ".join(saida.split()) or no_backup(saida) != conf):
        faltas.append("a tela ou o backup da conf")
    return faltas


escrever(ENV["GIT_CONFIG_GLOBAL"], "[user]\n name = T\n email = t@example.invalid\n[init]\n defaultBranch = main\n")
os.makedirs(CASA)
KITV = montar_kit()
MOLDE = projeto("molde")

conferir("o projeto novo não herda: a lista nasce sem regra", regras_de(MOLDE) == [], regras_de(MOLDE))

# --- o atualizar, nas quatro formas da conf ---
for nome, conf, quantas, prova in CASOS:
    proj = antigo("atu-" + nome.replace(" ", "-"), conf)
    de_antes = trava_de_antes(proj)
    antes = [passa_na_trava(de_antes, c) for c in LIBERADOS + (SEMPRE_BARRADO,)]
    rc_seco, seco = atualizar(proj)
    conferir(nome + ": sem --aplicar, diz o que faria e não grava",
             rc_seco == 1 and "o --aplicar cria %s com %d regras" % (LISTA, quantas) in seco
             and ("o --aplicar tira " + CONF in seco) == (conf is not None)
             and not os.path.lexists(os.path.join(proj, LISTA)) and ler(os.path.join(proj, CONF)) == conf, seco)
    rc, saida = atualizar(proj, "--aplicar")
    faltas = herdou(proj, saida, conf, quantas)
    conferir(prova, rc == 0 and not faltas, "%s\n%s" % (faltas, saida))
    conferir(nome + ": a lista que a herança cria não sai como falta nem como voltou",
             not anuncia(seco) and not anuncia(saida), seco + saida)
    depois = [passa_na_guarda(proj, c) for c in LIBERADOS + (SEMPRE_BARRADO,)]
    conferir(nome + ": o que roda e o que barra é o mesmo de antes",
             antes == depois == [conf == LIGADA] * 2 + [False], "antes %s depois %s" % (antes, depois))
    rc, conferido = guarda(proj, "--conferir")
    conferir(nome + ": a lista passa no formato e nos exemplos, e os cinco assuntos faltam",
             rc == 1 and ", 0 problema(s)" in conferido and conferido.count("falta responder") == 5, conferido)
    conferir(nome + ": o atualizar conta a lista entre as lacunas", "lacunas para a IA preencher" in saida, saida)

faltas = []
for n, conf in enumerate(NAO_VALEM):
    proj = antigo("nao-vale-%d" % n, conf)
    rc, saida = atualizar(proj, "--aplicar")
    faltas += herdou(proj, saida, conf, 12) if rc == 0 else [saida]
conferir("a conf que não vale não libera", not faltas, faltas)

# --- o instalar por cima ---
for nome, conf, quantas in (("ligada", LIGADA, 10), ("que não vale", NAO_VALEM[0], 12)):
    proj = antigo("inst-" + str(quantas), conf)
    rc_sim, sim = instalar(proj, "--simular")
    conferir("instalar --simular, conf %s: não grava" % nome,
             rc_sim == 0 and not os.path.lexists(os.path.join(proj, LISTA)) and ler(os.path.join(proj, CONF)) == conf,
             sim)
    rc, saida = instalar(proj)
    faltas = herdou(proj, saida, conf, quantas) if rc == 0 else [saida]
    conferir("instalar por cima da 1.9.1 também herda" + ("" if quantas == 10 else ", com a conf que não vale"),
             not faltas, "%s\n%s" % (faltas, saida))

# --- a trava que a pessoa mantém segue lendo a conf: a herança espera a troca ---
proj = antigo("mantida", LIGADA)
trava = os.path.join(proj, ".claude", "hooks", "safety-net.sh")
escrever(trava, ler(trava) + "# meu\n")
rc, saida = atualizar(proj, "--aplicar")
conferir("com a trava mantida, a conf fica e a lista não nasce",
         rc == 1 and ler(os.path.join(proj, CONF)) == LIGADA and not os.path.lexists(os.path.join(proj, LISTA)), saida)
rc, saida = atualizar(proj, "--aplicar", "--trocar", ".claude/hooks/safety-net.sh")
faltas = herdou(proj, saida, LIGADA, 10)
conferir("trocada a trava, a herança vem", rc == 0 and not faltas, "%s\n%s" % (faltas, saida))

# --- sem a trava não há o que herdar: ela chega com a lista do modelo ---
sem_trava = antigo("sem-trava")
os.remove(os.path.join(sem_trava, ".claude", "hooks", "safety-net.sh"))
rc, saida = atualizar(sem_trava, "--aplicar")
conferir("onde a trava não estava, a lista nasce sem regra", regras_de(sem_trava) == []
         and os.path.isfile(os.path.join(sem_trava, LISTA)) and "saíram do prumo" not in saida and anuncia(saida), saida)

# --- a lista que já existe: nem o arquivo, nem o link quebrado no lugar dele ---
MINHA = json.dumps({"assuntos": {}, "regras": []}) + "\n"
faltas = []
for n, comando in enumerate((lambda p: atualizar(p, "--aplicar"), instalar)):
    proj = antigo("existe-%d" % n, LIGADA)
    escrever(os.path.join(proj, LISTA), MINHA)
    rc, saida = comando(proj)
    if rc != 0 or ler(os.path.join(proj, LISTA)) != MINHA or ler(os.path.join(proj, CONF)) != LIGADA:
        faltas.append(saida)
    proj = antigo("link-%d" % n, LIGADA)
    alvo = os.path.join(BASE, "alvo-%d.json" % n)
    os.symlink(alvo, os.path.join(proj, LISTA))
    rc, saida = comando(proj)
    if os.path.lexists(alvo) or not os.path.islink(os.path.join(proj, LISTA)) or ler(os.path.join(proj, CONF)) != LIGADA:
        faltas.append(saida)
conferir("a lista que já existe fica como está", not faltas, "\n".join(faltas))

# --- no ambiente à parte, o que a Ana herda chega ao Beto, e a conf não volta ---
spec = importlib.util.spec_from_file_location("bancada", os.path.join(AQUI, "tests", "ambiente-dois-devs.test.py"))
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)
mesa = D.Mesa(BASE, "mesa", destinos={g: "aparte" for g in ("spec", "planos", "agente", "instrucoes")})
ana, beto = mesa.devs
ana.escrever(".claude/hooks/safety-net.sh", ler(os.path.join(KITV, "pecas", "claude", "hooks", "safety-net.sh")))
ana.escrever(CONF, LIGADA)
passos = [ana.amb("salvar"), ana.amb("enviar"), beto.amb("receber")]
tinha = beto.ler(CONF) == LIGADA and beto.ler(LISTA) is None
passos.append(atualizar(ana.projeto, "--aplicar", env=ana.env))
passos += [ana.amb("salvar"), ana.amb("enviar"), beto.amb("receber"), ana.amb("receber")]
conferir("o colega recebe a lista e perde a conf",
         tinha and all(rc == 0 for rc, _ in passos) and len(regras_de(beto.projeto)) == 10
         and beto.ler(LISTA) == ana.ler(LISTA) and beto.ler(CONF) is None and ana.ler(CONF) is None,
         "\n".join(saida for _, saida in passos))

print("atualizar-guarda: %d falha(s)" % len(FALHAS))
sys.exit(1 if FALHAS else 0)
