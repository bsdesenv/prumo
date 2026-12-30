#!/usr/bin/env python3
"""Prova o comando `prumo painel` pela porta que a pessoa usa: o pacote do `npm pack`, o bin e os projetos da banca.

Em cada cenário ele sai 0, imprime e, onde há git e prumo, grava o README e a cópia do código, sem mudar o
`git status`. Nenhuma chave plantada sai em tela nem em arquivo. O que se grava e se apaga não passa por link, não
fica pela metade e não deixa imagem quebrada na prévia aberta.
Uso: python3 tests/painel-comando.test.py
"""
import contextlib
import fcntl
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

RAIZ = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [RAIZ, os.path.join(RAIZ, "tests", "painel")]
sys.dont_write_bytecode = True
import banca  # noqa: E402
from instalador.painel import contrato, frases, gravar, terminal  # noqa: E402
from instalador.painel.desenho import telas  # noqa: E402

FALHAS = []
TOTAL = 0
P = banca.PLANO
IMAGEM = re.compile(r"img/([^\"'()\s/]+\.svg)")
LIGACAO = re.compile(r'(?:href|src)="([^"#]+)"|\]\(([^)#\s]+)\)')
CAIXA = ""
PACOTE = ""


def conferir(nome, ok, detalhe=""):
    global TOTAL
    TOTAL += 1
    if not ok:
        FALHAS.append(nome)
        print("FALHA  %s%s" % (nome, " | %s" % (str(detalhe)[-700:],) if detalhe != "" else ""))


def montar_pacote(caixa):
    """O pacote como o npm o monta, com o prepack, aberto numa pasta temporária. Sai de um clone com o que está na
    árvore por cima: o prepack escreve no kit, e este fica como está."""
    config, termos, kit = (os.path.join(caixa, n) for n in ("gitconfig", "termos", "kit"))
    with open(termos, "w", encoding="utf-8") as f:
        f.write("termo-de-teste\n")
    with open(config, "w", encoding="utf-8") as f:
        f.write("[user]\n\tname = Teste\n\temail = teste@exemplo.test\n[prumo]\n\ttermos = %s\n" % termos)
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(HOME=caixa, GIT_CONFIG_GLOBAL=config, GIT_CONFIG_NOSYSTEM="1", npm_config_update_notifier="false",
               npm_config_cache=os.path.join(caixa, "cache"), npm_config_userconfig=os.path.join(caixa, "npmrc"))

    def passo(pasta, *args):
        r = subprocess.run(args, cwd=pasta, env=env, capture_output=True, timeout=180)
        assert r.returncode == 0, (args, (r.stdout + r.stderr)[-800:])
        return r.stdout.decode("utf-8")

    passo(caixa, "git", "clone", "-q", RAIZ, kit)
    mudados = passo(RAIZ, "git", "ls-files", "-z", "--modified", "--deleted", "--others", "--exclude-standard")
    mudados += passo(RAIZ, "git", "diff", "-z", "--name-only", "--cached", "--no-renames")
    for rel in filter(None, set(mudados.split("\0"))):
        if os.path.isfile(os.path.join(RAIZ, rel)):
            os.makedirs(os.path.dirname(os.path.join(kit, rel)) or kit, exist_ok=True)
            shutil.copy2(os.path.join(RAIZ, rel), os.path.join(kit, rel))
        elif os.path.isfile(os.path.join(kit, rel)):
            os.remove(os.path.join(kit, rel))
    passo(kit, "git", "add", "-A")
    passo(kit, "git", "commit", "-q", "--allow-empty", "--no-verify", "-m", "a árvore de agora")
    passo(kit, "npm", "pack", "--ignore-scripts=false", "--pack-destination", caixa)
    tarball = next(n for n in os.listdir(caixa) if n.endswith(".tgz"))
    passo(caixa, "tar", "-xzf", os.path.join(caixa, tarball))
    return os.path.join(caixa, "package")


def outro_pacote(nome):
    """Uma cópia do pacote, para estragar de propósito."""
    destino = os.path.join(CAIXA, nome)
    shutil.copytree(PACOTE, destino, ignore=shutil.ignore_patterns("__pycache__"))
    return destino


def maquina():
    return banca.Maquina(kit=PACOTE)


def rodar(p, *args, pacote="", pasta="", **mais):
    """`prumo painel` pelo bin do pacote: (código, saída, erro)."""
    r = subprocess.run(["node", os.path.join(pacote or PACOTE, "bin", "prumo.mjs"), "painel", *args],
                       cwd=pasta or p.pasta, env=dict(p.maquina.env, **mais), capture_output=True, timeout=120,
                       stdin=subprocess.DEVNULL)
    return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")


def pastas_git(p, pasta=""):
    """(a do git desta pasta de trabalho, a comum a todas)."""
    codigo, saida = p.maquina.rodar(pasta or p.pasta, "git", "rev-parse", "--git-dir", "--git-common-dir")
    assert codigo == 0, saida
    return tuple(os.path.realpath(os.path.join(pasta or p.pasta, x)) for x in saida.split("\n")[:2])


def guarda(p):
    return os.path.join(pastas_git(p)[1], "prumo", "painel")


def estado(p):
    """O que o git vê da pasta do projeto. Na tag o kit está sem branch, e o symbolic-ref recusaria."""
    codigo, saida = p.rodar("git", "status", "--porcelain", "-uall")
    assert codigo == 0, saida
    return saida, p.git("rev-parse", "HEAD"), p.git("rev-parse", "--symbolic-full-name", "HEAD")


def ler(caminho):
    with open(caminho, encoding="utf-8", errors="replace") as f:
        return f.read()


def arvore(pasta):
    """{caminho: conteúdo} de tudo numa pasta, com o destino dos links."""
    achados = {}
    for atual, pastas, nomes in os.walk(pasta):
        for nome in pastas + nomes:
            caminho = os.path.join(atual, nome)
            rel = os.path.relpath(caminho, pasta)
            if os.path.islink(caminho):
                achados[rel] = "-> " + os.readlink(caminho)
            elif os.path.isfile(caminho):
                with open(caminho, "rb") as f:
                    achados[rel] = f.read()
            else:
                achados[rel] = None
    return achados


def paginas(pasta):
    telas_dir = os.path.join(pasta, "telas")
    return ([os.path.join(pasta, n) for n in os.listdir(pasta) if n.endswith(".md")]
            + [os.path.join(telas_dir, n) for n in (os.listdir(telas_dir) if os.path.isdir(telas_dir) else ())])


def quebradas(pasta):
    """Os links e as imagens relativos das páginas gravadas que não levam a arquivo nenhum."""
    faltam = []
    for pagina in paginas(pasta):
        for a, b in LIGACAO.findall(ler(pagina)):
            alvo = (a or b).replace("%20", " ")
            if not re.match(r"[a-z]+:", alvo) and not os.path.exists(os.path.join(os.path.dirname(pagina), alvo)):
                faltam.append((os.path.basename(pagina), alvo))
    return faltam


def temporarias(pasta):
    return [os.path.join(a, n) for a, ds, _ in os.walk(pasta) for n in ds if n.startswith(".tmp-")]


@contextlib.contextmanager
def travado(p):
    """A trava do painel com outro dono."""
    os.makedirs(guarda(p), exist_ok=True)
    descritor = os.open(os.path.join(guarda(p), "trava"), os.O_RDWR | os.O_CREAT, 0o666)
    fcntl.flock(descritor, fcntl.LOCK_EX)
    try:
        yield
    finally:
        os.close(descritor)


# ---------------- os cenários, pela porta ----------------

SEM_PRUMO = ("sem-prumo", "kit")


def um_cenario(cenario):
    with maquina() as m:
        p = banca.montar(m, cenario)
        antes = estado(p) if cenario != "sem-git" else None
        codigo, saida, erro = rodar(p)
        visto = {"cenario": cenario, "codigo": codigo, "saida": saida, "erro": erro, "antes": antes}
        visto["depois"] = estado(p) if antes else None
        gravou = cenario != "sem-git" and os.path.isfile(os.path.join(pastas_git(p)[0], "prumo", "painel", "README.md"))
        visto["gravou"] = gravou
        visto["prumo"] = cenario != "sem-git" and os.path.exists(os.path.join(pastas_git(p)[1], "prumo", "painel"))
        visto["quebradas"] = quebradas(os.path.join(pastas_git(p)[0], "prumo", "painel")) if gravou else []
        codigo, saida, erro = rodar(p, "--json", "--sem-rede")
        try:
            visto["json"] = contrato.conferir(json.loads(saida))
        except ValueError:
            visto["json"] = ["a saída não é JSON: " + saida[:200]]
        visto["codigo_json"], visto["erro_json"] = codigo, erro
        visto["depois_json"] = estado(p) if antes else None
        return visto


def cenarios():
    with ThreadPoolExecutor(6) as juntos:
        vistos = list(juntos.map(um_cenario, banca.CENARIOS))
    for v in vistos:
        c = v["cenario"]
        com = c != "sem-git" and c not in SEM_PRUMO
        conferir("pelo pacote montado: imprime e grava o README local",
                 v["codigo"] == 0 and " · Agora" in v["saida"] and "Traceback" not in v["saida"] + v["erro"]
                 and v["gravou"] is com and not v["quebradas"],
                 (c, v["codigo"], v["gravou"], v["quebradas"][:3], v["saida"][-400:], v["erro"]))
        conferir("o git status não muda com o painel ligado",
                 v["antes"] == v["depois"] == v["depois_json"], (c, v["antes"], v["depois"]))
        conferir("o --json sai 0, sozinho no stdout, e passa no contrato",
                 v["codigo_json"] == 0 and v["json"] == [] and "Traceback" not in v["erro_json"],
                 (c, v["codigo_json"], v["json"][:3], v["erro_json"]))
        if not com:
            conferir("sem git ou sem o prumo, nada se grava", not v["prumo"] and "não foi gravado" in v["saida"], c)
    por = {v["cenario"]: v["saida"] for v in vistos}
    falta = "sem servidor, git, prumo ou plano: diz o que falta e o primeiro passo"
    conferir(falta, "Sem servidor" in por["sem-servidor"] and "git remote add origin" in por["sem-servidor"],
             por["sem-servidor"])
    # o comando fecha a linha: um ponto depois dele iria junto na cópia
    conferir(falta, "não usa git" in por["sem-git"] and "O primeiro passo: git init\n" in por["sem-git"], por["sem-git"])
    conferir(falta, "o prumo não está instalado" in por["sem-prumo"]
             and "O primeiro passo: %s\n" % frases.INSTALAR in por["sem-prumo"], por["sem-prumo"])
    conferir(falta, "Ainda não há plano" in por["sem-plano"] and "Para começar um plano" in por["sem-plano"],
             por["sem-plano"])
    conferir("com plano e servidor, não sobra primeiro passo",
             "git remote add" not in por["junto"] and "Para começar um plano" not in por["junto"])


# ---------------- a rede ----------------

def sem_rede():
    nome = "sem rede: mostra o que tem e a hora da última busca"
    with maquina() as m:
        p = banca.montar(m, "junto")
        colega = m.outra("Beto").clonar(p)
        colega.escrever("do-beto.py", "x = 2\n")
        colega.git("add", "do-beto.py")
        colega.git("commit", "-q", "--no-verify", "-m", "feat: do Beto")
        colega.git("push", "-q", "--no-verify", "origin", "HEAD:main")
        antes = estado(p)
        codigo, saida, _ = rodar(p)
        conferir("a busca traz o que o outro enviou e não muda a pasta, o índice nem o branch",
                 codigo == 0 and "feat: do Beto" in saida and estado(p) == antes
                 and p.git("rev-parse", "refs/remotes/origin/main") == colega.git("rev-parse", "HEAD"), saida)
        p.git("remote", "set-url", "origin", "https://127.0.0.1:1/loja.git")
        codigo, saida, erro = rodar(p)
        hora = re.search(r"Última busca no servidor: \d{1,2} \w{3}, \d\d:\d\d\.", saida)
        conferir(nome, codigo == 0 and "Não deu para buscar no servidor." in saida and hora and "T-002" in saida,
                 (codigo, saida, erro))
        codigo, saida, _ = rodar(p, "--sem-rede")
        conferir("o --sem-rede não tenta a busca", codigo == 0 and "Não deu para buscar" not in saida
                 and "Última busca no servidor" in saida, saida)
        codigo, saida, erro = rodar(p, "--json")
        conferir("com a busca falhando, o aviso vai ao stderr e o stdout é só o JSON",
                 codigo == 0 and "Não deu para buscar" in erro and contrato.conferir(json.loads(saida)) == [],
                 (codigo, saida[:200], erro))


# ---------------- o que se diz a quem chega ----------------

def onde_abrir():
    nome = "a tela diz onde está o README e como abrir"
    with maquina() as m:
        p = m.projeto("minha loja")
        p.plano(P, titulo="Catálogo", tarefas=2)
        codigo, saida, _ = rodar(p)
        readme = os.path.join(p.pasta, ".git", "prumo", "painel", "README.md")
        comando = re.search(r"(?m)^  code (.+)$", saida)
        conferir(nome, codigo == 0 and "O painel foi gravado neste computador" in saida and "\n  %s\n" % readme in saida
                 and "VS Code" in saida and "Ctrl+Shift+V" in saida and "Cmd+Shift+V" in saida
                 and "%s --remover" % frases.COMANDO in saida and comando and os.path.isfile(readme), saida)
        falso, anotado = os.path.join(m.raiz, "falso"), os.path.join(m.raiz, "aberto")
        os.makedirs(falso)
        with open(os.path.join(falso, "code"), "w", encoding="utf-8") as f:
            f.write('#!/bin/sh\nprintf %%s "$1" > "%s"\n' % anotado)
        os.chmod(os.path.join(falso, "code"), 0o755)
        m.rodar(p.pasta, "sh", "-c", "code %s" % (comando.group(1) if comando else ""),
                mais={"PATH": falso + os.pathsep + m.env["PATH"]})
        conferir(nome, os.path.isfile(anotado) and ler(anotado) == readme and " " in readme,
                 (comando and comando.group(1), readme))
        sub = os.path.join(p.pasta, "src")
        os.makedirs(sub, exist_ok=True)
        codigo, saida, _ = rodar(p, pasta=sub)
        conferir("de uma subpasta, o painel é o do projeto", codigo == 0 and readme in saida, saida[-500:])
        # a tela curta só estoura no fim, na descarga do que ficou no buffer; a longa, no meio do print
        for tela in ("agora", "ambiente"):
            r = m.rodar(p.pasta, "sh", "-c", 'node "$0" painel %s --sem-rede | true' % tela,
                        os.path.join(PACOTE, "bin", "prumo.mjs"))
            conferir("quem fecha a saída antes do fim não recebe traceback",
                     "Traceback" not in r[1] and "Error" not in r[1], (tela, r))


def errados():
    with maquina() as m:
        p = banca.montar(m, "junto")
        casos = ((("plnos",), "Você quis dizer planos?"), (("--plan",), "Você quis dizer --plano?"),
                 (("--sem-red",), "Você quis dizer --sem-rede?"), (("plano", "--plano", "281226-catalog"),
                 "Você quis dizer %s?" % P), (("--plano", "nada-disso"), "Não há o plano “nada-disso”"),
                 (("plano", "--plano"), "Falta dizer qual plano"), (("agora", "planos"), "uma tela por vez"),
                 (("planos", "--plano", P), "--plano vale só para a tela plano"),
                 (("--remover", "--json"), "O --remover vai sozinho"), (("xyz",), "As telas são: agora, planos"))
        for args, frase in casos:
            codigo, saida, erro = rodar(p, "--sem-rede", *args) if "--remover" not in args else rodar(p, *args)
            conferir("comando, tela, opção ou plano errado sai 2 e sugere o certo",
                     codigo == 2 and frase in erro and saida == "", (args, codigo, saida[:200], erro))
        conferir("o uso errado não grava nada", not os.path.isfile(os.path.join(guarda(p), "README.md")))
        r = subprocess.run(["node", os.path.join(PACOTE, "bin", "prumo.mjs"), "painell"], cwd=p.pasta, env=m.env,
                           capture_output=True, text=True, timeout=60)
        conferir("comando, tela, opção ou plano errado sai 2 e sugere o certo",
                 r.returncode == 2 and "você quis dizer: painel?" in r.stderr, r.stderr)
        for ajuda in ("-h", "--help"):
            codigo, saida, _ = rodar(p, ajuda)
            faltam = [x for x in terminal.TELAS + ("--plano", "--sem-rede", "--json", "--remover")
                      if x not in saida]
            conferir("a ajuda traz as telas e as opções, e sai 0",
                     codigo == 0 and saida.startswith("Uso: %s " % frases.COMANDO) and not faltam, (faltam, saida))
        codigo, saida, _ = rodar(p, "--plano", P, "--sem-rede")
        conferir("o --plano sem a tela abre a tela plano", codigo == 0 and " · Plano\n" in saida, saida[:200])


# ---------------- a cópia do código ----------------

USAR_A_COPIA = """
import json, sys
sys.path.insert(0, sys.argv[1])
import painel.comando, painel.gravar
from painel import contrato, lugar, retrato
from painel.desenho import telas
achado = lugar.achar(sys.argv[2])
lido = retrato.ler(achado)
print(json.dumps([achado.validador, contrato.conferir(lido), len(telas.desenhar(lido)), "instalador" in sys.modules,
                  painel.__file__]))
"""


def a_copia():
    with maquina() as m:
        p = banca.montar(m, "junto")
        rodar(p)
        codigo_dir = os.path.join(guarda(p), "codigo")
        itens = sorted(n for n in os.listdir(codigo_dir) if n != "__pycache__")
        versao = json.loads(ler(os.path.join(codigo_dir, "versao.json")))
        conferir("a cópia tem os quatro itens da D1, com o catálogo e as fontes",
                 itens == ["__main__.py", "painel", "verificar-plano.sh", "versao.json"]
                 and versao == {"versao": json.loads(ler(os.path.join(PACOTE, "package.json")))["version"]}
                 and os.path.isfile(os.path.join(codigo_dir, "painel", "catalogo.json"))
                 and os.listdir(os.path.join(codigo_dir, "painel", "desenho", "fontes"))
                 and "from painel.gatilho import principal" in ler(os.path.join(codigo_dir, "__main__.py")),
                 (itens, versao))
        r = subprocess.run([sys.executable, "-I", "-c", USAR_A_COPIA, codigo_dir, p.pasta], cwd=p.pasta, env=m.env,
                           capture_output=True, text=True, timeout=120)
        try:
            validador, erros, quantos, do_kit, de_onde = json.loads(r.stdout)
        except ValueError:
            validador, erros, quantos, do_kit, de_onde = "", [r.stderr], 0, True, ""
        conferir("o pacote da cópia se importa com python3 -I, lê e desenha sem o do kit",
                 validador == os.path.join(codigo_dir, "verificar-plano.sh") and erros == [] and quantos > 8
                 and not do_kit and de_onde.startswith(codigo_dir + os.sep), (validador, erros, r.stderr))
        antes = os.stat(codigo_dir).st_ino
        rodar(p)
        conferir("a cópia igual não se troca", os.stat(codigo_dir).st_ino == antes)
        with open(os.path.join(codigo_dir, "painel", "frases.py"), "a", encoding="utf-8") as f:
            f.write("\n# mexido\n")
        rodar(p)
        conferir("a cópia mexida volta a ser a do pacote, sem sobra",
                 "# mexido" not in ler(os.path.join(codigo_dir, "painel", "frases.py"))
                 and not temporarias(guarda(p)), temporarias(guarda(p)))


# ---------------- duas pastas de trabalho e o --remover ----------------

def segunda_pasta():
    with maquina() as m:
        p = banca.montar(m, "junto")
        outra, apagada = p.pasta + "-outra", p.pasta + "-apagada"
        p.git("worktree", "add", "-q", "-b", "outra", outra)
        p.git("worktree", "add", "-q", "-b", "apagada", apagada)
        antes = estado(p)
        for pasta in (p.pasta, outra, apagada):
            codigo, saida, erro = rodar(p, pasta=pasta)
            gitdir = pastas_git(p, pasta)[0]
            conferir("cada pasta de trabalho tem o seu painel, com os links certos",
                     codigo == 0 and os.path.isfile(os.path.join(gitdir, "prumo", "painel", "README.md"))
                     and not quebradas(os.path.join(gitdir, "prumo", "painel")),
                     (pasta, codigo, quebradas(os.path.join(gitdir, "prumo", "painel"))[:4], erro))
        shutil.rmtree(apagada)
        comum = pastas_git(p)[1]
        do_git = [os.path.join(comum, "worktrees", os.path.basename(x), "prumo", "painel") for x in (outra, apagada)]
        for nome, texto in (("mapa", "T-001\tabc\n"), ("escapes", "x\n")):
            with open(os.path.join(comum, "prumo", nome), "w", encoding="utf-8") as f:
                f.write(texto)
        resto = {n: v for n, v in arvore(os.path.join(comum, "prumo")).items() if not n.startswith("painel")}
        codigo, saida, erro = rodar(p, "--remover")
        conferir("o --remover deixa só os fatos, e diz onde",
                 codigo == 0 and "O painel foi tirado" in saida and ".git/prumo/fatos" in saida
                 and arvore(os.path.join(comum, "prumo")) == resto and sorted(resto) == ["escapes", "fatos", "mapa"]
                 and not any(os.path.exists(x) for x in do_git) and p.pasta not in saida and estado(p) == antes,
                 (codigo, saida, erro, sorted(arvore(os.path.join(comum, "prumo")))[:6],
                  [os.path.exists(x) for x in do_git]))
        codigo, saida, _ = rodar(p, "--remover")
        conferir("o --remover de novo não acha o que tirar, e sai 0",
                 codigo == 0 and "não há o que tirar" in saida and ".git/prumo/fatos" in saida, saida)
        sub = os.path.join(p.pasta, "sub")
        os.makedirs(sub)
        codigo, saida, _ = rodar(p, "--remover", pasta=sub)
        conferir("de uma subpasta, o caminho dos fatos vale dali", "em ../.git/prumo/fatos." in saida, saida)
        codigo, saida, _ = rodar(p, "--remover", pasta=outra)
        conferir("o --remover de uma segunda pasta diz onde ficaram os fatos sem o caminho desta máquina",
                 codigo == 0 and "/.git/prumo/fatos" in saida and m.raiz not in saida, saida)


# ---------------- ao mesmo tempo, e o que morre no meio ----------------

MORRE = """
import os, signal, sys
sys.path.insert(0, sys.argv[1])
from instalador.painel import gravar, lugar
de_verdade, faltam, qual = getattr(os, sys.argv[3]), [int(sys.argv[4])], sys.argv[3]
def morre(*args):
    de_verdade(*args)
    faltam[0] -= 1
    if not faltam[0]:
        os.kill(os.getpid(), signal.SIGKILL)
achado = lugar.achar(sys.argv[2])
with gravar.trava(achado, 5, criar=True) as minha:
    setattr(os, qual, morre)
    if qual == "replace":
        gravar.desenho(achado, {"README.md": "img/a.svg", "img/a.svg": "a", "telas/x.md": "x"})
    else:
        gravar.codigo(achado, "0.0.1")
"""


def ao_mesmo_tempo():
    with maquina() as m:
        p = banca.montar(m, "junto")
        with ThreadPoolExecutor(4) as juntos:
            resultados = list(juntos.map(lambda _: rodar(p), range(4)))
        pasta = guarda(p)
        conferir("quatro comandos ao mesmo tempo terminam, sem sobra e sem link quebrado",
                 all(c == 0 and "Traceback" not in s + e for c, s, e in resultados) and not temporarias(pasta)
                 and not quebradas(pasta), ([c for c, _, _ in resultados], resultados[0][2], temporarias(pasta)))

        readme = os.path.join(pasta, "README.md")
        antes = ler(readme)
        with travado(p):
            inicio = time.time()
            codigo, saida, erro = rodar(p)
            durou = time.time() - inicio
        conferir("com a trava presa, o painel aparece, não grava e diz por quê",
                 codigo == 1 and " · Agora" in saida and "em andamento; rode de novo" in saida and ler(readme) == antes
                 and 4 < durou < 40, (codigo, durou, saida[-300:], erro))

        for qual, quantas in (("replace", 1), ("rename", 1)):
            if qual == "rename":
                with open(os.path.join(pasta, "codigo", "versao.json"), "w", encoding="utf-8") as f:
                    f.write("{}\n")
            r = m.rodar(p.pasta, sys.executable, "-B", "-c", MORRE, PACOTE, p.pasta, qual, str(quantas))
            sobrou = temporarias(pasta)
            viva = os.path.join(pasta, ".tmp-%d-viva" % os.getpid())
            os.mkdir(viva)
            codigo, saida, erro = rodar(p)
            conferir("um processo morto no meio não trava o próximo, que limpa a sobra dele",
                     r[0] == -signal.SIGKILL and sobrou and codigo == 0 and temporarias(pasta) == [viva]
                     and os.path.isfile(os.path.join(pasta, "codigo", "__main__.py")) and not quebradas(pasta),
                     (qual, r, sobrou, codigo, temporarias(pasta), erro))
            os.rmdir(viva)


# ---------------- links e permissão ----------------

LINKS = (("prumo", True), ("prumo/painel", True), ("prumo/painel/codigo", True), ("prumo/painel/telas", True),
         ("prumo/painel/img", True), ("prumo/painel/README.md", False), ("prumo/painel/erro.txt", False),
         ("prumo/painel/trava", False), ("prumo/painel/lidos.json", False), ("prumo/fatos", False))
# Um link no lugar de um arquivo que se troca sai, e no lugar entra o arquivo.
TROCADOS = ("prumo/painel/README.md", "prumo/painel/lidos.json")


def links():
    with maquina() as m:
        p = banca.montar(m, "junto")
        comum = pastas_git(p)[1]
        for rel, de_pasta in LINKS:
            rodar(p)
            fora = tempfile.mkdtemp(dir=m.raiz, prefix="fora-")
            alvo = os.path.join(comum, rel)
            destino = os.path.join(fora, "alvo")
            if os.path.lexists(alvo):
                shutil.move(alvo, destino)
            elif de_pasta:
                os.mkdir(destino)
            else:
                with open(destino, "w", encoding="utf-8") as f:
                    f.write("de outra pessoa\n")
            os.symlink(destino, alvo)
            if rel.endswith("README.md"):
                with open(destino, "w", encoding="utf-8") as f:
                    f.write("de outra pessoa\n")
            antes = arvore(fora)
            p.marcar(P, "T-002", "andamento")
            codigo, saida, erro = rodar(p)
            trocado = rel in TROCADOS
            conferir("um link no caminho não recebe escrita, e o painel ainda aparece",
                     arvore(fora) == antes and " · Agora" in saida and "Traceback" not in saida + erro
                     and (codigo == 0 if trocado or rel.endswith("erro.txt") else codigo == 1 and "há um link" in saida),
                     (rel, codigo, saida[-300:], erro, sorted(set(arvore(fora)) ^ set(antes))[:5]))
            codigo, saida, erro = rodar(p, "--remover")
            conferir("o --remover não apaga através de link", arvore(fora) == antes and "Traceback" not in saida + erro,
                     (rel, codigo, saida, erro, sorted(set(arvore(fora)) ^ set(antes))[:5]))
            if os.path.islink(alvo):
                os.unlink(alvo)
            p.marcar(P, "T-002", "pendente")


def sem_permissao():
    with maquina() as m:
        p = banca.montar(m, "junto")
        rodar(p)
        pasta = guarda(p)
        for alvo in (pasta, os.path.dirname(pasta)):
            if alvo != pasta:
                shutil.rmtree(pasta)
            os.chmod(alvo, 0o500)
            try:
                codigo, saida, erro = rodar(p)
                do_json, dados, _ = rodar(p, "--json", "--sem-rede")
            finally:
                os.chmod(alvo, 0o755)
            conferir("sem permissão de escrita, o painel aparece e diz por que não gravou",
                     codigo == 1 and " · Agora" in saida and "não foi gravado: sem permissão" in saida
                     and "Traceback" not in saida + erro and m.raiz not in saida + erro, (codigo, saida[-400:], erro))
            conferir("sem permissão de escrita, o --json sai 0: ele não grava o painel",
                     do_json == 0 and contrato.conferir(json.loads(dados)) == [], (do_json, dados[:200]))


# ---------------- as chaves e a falha ----------------

def guardado(p):
    return b"".join(v if isinstance(v, bytes) else str(v).encode()
                    for v in arvore(os.path.join(pastas_git(p)[1], "prumo")).values()).decode("utf-8", "replace")


def chaves():
    nome = "nenhuma chave plantada aparece no desenho, na tela, no --json nem no que fica guardado"
    quebrado = outro_pacote("quebrado")
    with open(os.path.join(quebrado, "instalador", "painel", "produto.py"), "a", encoding="utf-8") as f:
        f.write("\n\ndef ler(lugar):\n    with open(lugar.raiz + '/.mcp.json') as f:\n        raise ValueError(f.read())\n")
    for cenario in ("junto", "maquina"):
        with maquina() as m:
            p = banca.montar(m, cenario)
            plantadas = p.plantar_chaves()
            plantadas["senha no servidor"] = banca.chave()
            conta = "fulano:" + plantadas["senha no servidor"]
            p.git("remote", "set-url", "origin", "https://%s@127.0.0.1:1/x.git" % conta)
            vistos = []
            for args in [()] + [(t, "--sem-rede") for t in terminal.TELAS] + [("--json",)]:
                codigo, saida, erro = rodar(p, *args)
                vistos.append(saida + erro)
                conferir("com chaves plantadas, cada tela sai 0", codigo == 0, (cenario, args, erro))
            tudo = "".join(vistos) + guardado(p)
            vazou = [onde for onde, c in plantadas.items() if c in tudo]
            conferir(nome, not vazou and len(plantadas) > 10, (cenario, vazou))

            codigo, saida, erro = rodar(p, "--sem-rede", pacote=quebrado)
            anotado = ler(os.path.join(guarda(p), "erro.txt"))
            tudo = saida + erro + guardado(p)
            vazou = [onde for onde, c in plantadas.items() if c in tudo]
            conferir(nome, not vazou and "Traceback" not in saida + erro, (cenario, vazou, erro))
            conferir("a falha vai ao erro.txt só com o tipo e o lugar no código",
                     codigo == 1 and re.fullmatch(r"ValueError em produto\.py, linha \d+\n", anotado)
                     and anotado.strip() in erro and "um erro do próprio painel" in erro, (codigo, anotado, erro))
            codigo, saida, _ = rodar(p, "--sem-rede")
            conferir("a falha anterior aparece em linguagem de gente, e sai quando dá certo",
                     codigo == 0 and "A última atualização do painel falhou (ValueError em produto.py" in saida
                     and "Desta vez deu certo." in saida and not os.path.exists(os.path.join(guarda(p), "erro.txt")),
                     saida[-500:])
            with open(os.path.join(guarda(p), "erro.txt"), "w", encoding="utf-8") as f:
                f.write("\x1b[31m%s\n" % plantadas["env do MCP"])
            codigo, saida, _ = rodar(p, "--sem-rede")
            conferir("um erro.txt com outra coisa dentro não se repete na tela",
                     "erro sem descrição" in saida and plantadas["env do MCP"] not in saida, saida[-500:])


# ---------------- o Ctrl+C ----------------

def interromper(p, pacote, args, **mais):
    """Roda, manda o Ctrl+C ao grupo, como o terminal faz, e devolve (código, segundos, saída)."""
    r = subprocess.Popen(["node", os.path.join(pacote, "bin", "prumo.mjs"), "painel", *args], cwd=p.pasta,
                         env=dict(p.maquina.env, **mais), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL, start_new_session=True)
    time.sleep(2.5)
    inicio = time.time()
    os.killpg(r.pid, signal.SIGINT)
    saida = r.communicate(timeout=60)[0].decode("utf-8", "replace")
    return r.returncode, time.time() - inicio, saida


def ctrl_c():
    lento = outro_pacote("lento")
    with open(os.path.join(lento, "pecas", "scripts", "verificar-plano.sh"), "w", encoding="utf-8") as f:
        f.write("sleep 6\nexit 1\n")
    with maquina() as m:
        p = banca.montar(m, "junto")
        codigo, durou, saida = interromper(p, lento, ("--sem-rede",))
        conferir("o Ctrl+C na leitura sai 130, sem traceback",
                 codigo == 130 and "interrompido" in saida and "Traceback" not in saida, (codigo, durou, saida))
        p.git("remote", "set-url", "origin", "ssh://ninguem@127.0.0.1/loja.git")
        codigo, durou, saida = interromper(p, PACOTE, (), GIT_SSH_COMMAND="sleep 8; false")
        conferir("o Ctrl+C na busca sai na hora, sem traceback",
                 codigo == 130 and durou < 3 and "interrompido" in saida and "Traceback" not in saida,
                 (codigo, durou, saida))


# ---------------- o consumo ----------------

def consumo():
    nome = "prumo painel consumo mede, mostra e guarda"
    with maquina() as m:
        p = banca.montar(m, "junto")
        conversas = os.path.join(m.env["HOME"], ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", p.pasta))
        os.makedirs(conversas, exist_ok=True)
        fala = {"type": "assistant", "timestamp": datetime.now().astimezone().isoformat(), "message": {
            "id": "a", "model": "claude-opus-5-5", "content": [{"type": "text", "text": "SEGREDO-DA-CONVERSA"}],
            "usage": {"input_tokens": 1, "output_tokens": 50000, "cache_read_input_tokens": 0,
                      "cache_creation_input_tokens": 0}}}
        with open(os.path.join(conversas, "s1.jsonl"), "w", encoding="utf-8") as f:
            f.write(json.dumps(fala) + "\n")
        p.escrever(".claude/precos.json", json.dumps({"gravacao": {"5m": 1.25, "1h": 2.0}, "modelos": {
            "claude-opus-5-5": {"entrada": 4, "saida": 20, "leitura": 0.2}}}))
        dados = json.loads(p.ler("spec/_fontes/kit.json"))
        dados.setdefault("opcionais", {})["custo"] = True
        p.escrever("spec/_fontes/kit.json", json.dumps(dados))
        arquivo = os.path.join(guarda(p), "consumo.json")
        rodar(p, "--sem-rede")
        conferir("as outras telas não medem", not os.path.exists(arquivo))
        codigo, saida, erro = rodar(p, "consumo", "--sem-rede")
        conferir(nome, codigo == 0 and "Gasto em " in saida and "US$ 1,00" in saida and os.path.isfile(arquivo)
                 and json.loads(ler(arquivo))["dias"][0]["forte"] == 1.0, (codigo, saida, erro))
        conferir("o que se guarda do consumo não leva texto das conversas",
                 "SEGREDO-DA-CONVERSA" not in saida + guardado(p))
        antes = os.stat(arquivo).st_mtime_ns
        codigo, saida, _ = rodar(p, "ambiente", "--sem-rede")
        conferir(nome, "US$ 1,00" in saida and "Medido em " in saida and os.stat(arquivo).st_mtime_ns == antes, saida)
        codigo, saida, _ = rodar(p, "consumo", "--sem-rede", "--json")
        conferir("o consumo em --json traz a medida", json.loads(saida)["ambiente"]["consumo"]["dias"], saida[:300])
    with maquina() as m:
        p = banca.montar(m, "sem-prumo")
        codigo, saida, erro = rodar(p, "consumo")
        conferir("sem o prumo, o consumo mede sem gravar nada",
                 codigo == 0 and "sem git no projeto" not in saida
                 and not os.path.exists(os.path.join(p.pasta, ".git", "prumo")), (codigo, saida, erro))


# ---------------- gravar, chamado direto ----------------

@contextlib.contextmanager
def lugar_solto():
    """Um Lugar sem repositório: só as pastas em que o gravar escreve."""
    with tempfile.TemporaryDirectory(prefix="painel-") as pasta:
        comum = os.path.join(os.path.realpath(pasta), ".git")
        os.makedirs(comum)
        yield contrato.Lugar(pasta, gitdir=comum, comum=comum,
                             validador=os.path.join(RAIZ, "pecas", "scripts", "verificar-plano.sh"))


def troca_do_desenho():
    """A cada troca e a cada arquivo apagado: o README existe, nenhuma página cita imagem que falta, e as imagens do
    README que estava aberto continuam lá."""
    exemplo = json.loads(ler(os.path.join(RAIZ, "tests", "painel", "exemplo.json")))
    primeiro = telas.desenhar(exemplo)
    exemplo["lidoEm"] = "2026-12-29T23:59:00-03:00"
    exemplo["projeto"]["nome"] = "outro nome"
    for plano in exemplo["planos"]:
        for t in plano["tarefas"]:
            t["estado"] = "concluida"
    exemplo["planos"] = exemplo["planos"][:1]
    for parte in ("agora", "longe", "espera", "mensagens", "acontecimentos"):
        exemplo[parte] = []
    segundo = telas.desenhar(exemplo)
    with lugar_solto() as lugar:
        with gravar.trava(lugar, criar=True):
            gravar.desenho(lugar, primeiro)
        pasta = lugar.painel
        abertas = set(IMAGEM.findall(ler(os.path.join(pasta, "README.md"))))
        conferir("o desenho do teste muda as imagens do README e apaga telas",
                 abertas - set(IMAGEM.findall(segundo["README.md"])) and set(primeiro) - set(segundo))
        problemas, passos = [], [0]

        def vigiado(de_verdade):
            def vigia(*args, **mais):
                de_verdade(*args, **mais)
                if str(args[0]).startswith(pasta) and os.path.basename(pasta) == "painel":
                    passos[0] += 1
                    readme = os.path.join(pasta, "README.md")
                    if not os.path.isfile(readme):
                        problemas.append((passos[0], "sem README"))
                        return
                    cita = [i for p in paginas(pasta) if os.path.basename(p) == "README.md"
                            for i in IMAGEM.findall(ler(p))]
                    falta = [i for i in set(cita) | abertas if not os.path.isfile(os.path.join(pasta, "img", i))]
                    if falta:
                        problemas.append((passos[0], falta[:2]))
            return vigia

        antes = os.replace, os.remove, os.rename
        os.replace, os.remove, os.rename = [vigiado(f) for f in antes]
        try:
            with gravar.trava(lugar, criar=True):
                gravar.desenho(lugar, segundo)
        finally:
            os.replace, os.remove, os.rename = antes
        nome = "na troca do desenho, nenhum instante deixa imagem quebrada na prévia aberta"
        conferir(nome, passos[0] >= len(segundo) and not problemas, (passos[0], problemas[:3]))
        conferir("o que fica é o desenho novo e as imagens do anterior",
                 not quebradas_de_imagem(pasta) and set(os.listdir(os.path.join(pasta, "telas")))
                 == {n[6:] for n in segundo if n.startswith("telas/")}
                 and set(os.listdir(os.path.join(pasta, "img")))
                 == {n[4:] for n in segundo if n.startswith("img/")} | _citadas(primeiro))
        with gravar.trava(lugar, criar=True):
            gravar.desenho(lugar, segundo)
        conferir("o mesmo desenho outra vez guarda a geração anterior", abertas <= set(os.listdir(
            os.path.join(pasta, "img"))))
        terceiro = dict(segundo, **{"README.md": '<img src="img/novo.svg">\n', "img/novo.svg": "<svg/>"})
        with gravar.trava(lugar, criar=True):
            gravar.desenho(lugar, terceiro)
        imagens = set(os.listdir(os.path.join(pasta, "img")))
        conferir("as imagens de duas gerações atrás saem", not (abertas - _citadas(segundo)) & imagens,
                 sorted((abertas - _citadas(segundo)) & imagens)[:3])


def _citadas(arquivos):
    return {i for nome, texto in arquivos.items() if nome.endswith(".md") for i in IMAGEM.findall(texto)}


def quebradas_de_imagem(pasta):
    return [i for p in paginas(pasta) for i in IMAGEM.findall(ler(p))
            if not os.path.isfile(os.path.join(pasta, "img", i))]


def troca_do_codigo():
    """A cópia nova entra inteira, e a troca interrompida devolve a antiga."""
    itens = ["__main__.py", "painel", "verificar-plano.sh", "versao.json"]
    with lugar_solto() as lugar, gravar.trava(lugar, criar=True):
        gravar.codigo(lugar, "1.0.0")
        vistos, antes = [], os.rename

        def vigia(a, b):
            antes(a, b)
            vistos.append(sorted(os.listdir(lugar.codigo)) if os.path.isdir(lugar.codigo) else None)

        os.rename = vigia
        try:
            gravar.codigo(lugar, "2.0.0")
        finally:
            os.rename = antes
        conferir("quem roda a cópia no meio da troca nunca a acha pela metade",
                 vistos == [None, itens], vistos)

        def interrompe(a, b):
            os.rename = antes
            antes(a, b)

            def parar(*_):
                os.rename = antes
                raise KeyboardInterrupt

            os.rename = parar

        os.rename = interrompe
        try:
            gravar.codigo(lugar, "3.0.0")
            parou = False
        except KeyboardInterrupt:
            parou = True
        finally:
            os.rename = antes
        conferir("a troca da cópia interrompida no meio devolve a antiga",
                 parou and sorted(os.listdir(lugar.codigo)) == itens and not temporarias(lugar.guarda)
                 and json.loads(ler(os.path.join(lugar.codigo, "versao.json"))) == {"versao": "2.0.0"})


def aviso_e_trava():
    with lugar_solto() as lugar:
        conferir("sem README, o aviso não cria nada",
                 gravar.aviso(lugar, "x") is False and not os.path.exists(lugar.painel))
        conferir("sem a pasta do painel, a trava não a cria", not _minha(lugar) and not os.path.exists(lugar.painel))
        with gravar.trava(lugar, criar=True) as minha:
            corpo = {"README.md": "# corpo\n\nsegue igual\n"}
            gravar.desenho(lugar, corpo)
            gravar.aviso(lugar, "Primeira frase.")
            gravar.aviso(lugar, "O prumo daqui é <b>novo</b>. Rode `npx @bsdesenv/prumo painel` para voltar.")
            readme = ler(os.path.join(lugar.painel, "README.md"))
            conferir("o aviso vai no topo, um só, com o comando para copiar, e o resto como estava",
                     minha and readme.startswith("> **Atenção:** O prumo daqui é &#60;b&#62;novo")
                     and "Rode `npx @bsdesenv/prumo painel` para voltar." in readme and "Primeira" not in readme
                     and readme.count(gravar.AVISO) == 1 and readme.endswith("\n\n# corpo\n\nsegue igual\n"), readme)
            conferir("com a trava presa, outro não a ganha", not _minha(lugar))

        # o --remover termina entre o abrir e o travar de quem chega
        de_verdade = fcntl.flock

        def tirada_no_meio(*args):
            fcntl.flock = de_verdade
            shutil.rmtree(lugar.guarda)
            de_verdade(*args)

        fcntl.flock = tirada_no_meio
        try:
            ganhou = _minha(lugar)
        finally:
            fcntl.flock = de_verdade
        conferir("quem abriu a trava de uma pasta já tirada não a ganha nem a traz de volta",
                 not ganhou and not os.path.exists(lugar.guarda), ganhou)

        solta, ordem = threading.Event(), []

        def redesenho():
            with gravar.trava(lugar, criar=True):
                solta.set()
                time.sleep(0.8)
                gravar.desenho(lugar, {"README.md": "novo\n"})
                gravar.codigo(lugar, "9.9.9")
                ordem.append("desenhou")

        curso = threading.Thread(target=redesenho)
        curso.start()
        solta.wait()
        saidas = gravar.remover(lugar)
        ordem.append("tirou")
        curso.join()
        conferir("o remover espera o redesenho em curso, e a pasta não volta",
                 ordem == ["desenhou", "tirou"] and saidas == (1, []) and not os.path.exists(lugar.guarda),
                 (ordem, saidas))
        antes, gravar.PRAZO_DE_REMOVER = gravar.PRAZO_DE_REMOVER, 0.2
        try:
            with gravar.trava(lugar, criar=True):
                try:
                    gravar.remover(lugar)
                    recusou = False
                except gravar.Ocupado:
                    recusou = True
        finally:
            gravar.PRAZO_DE_REMOVER = antes
        conferir("com o redesenho que não acaba, o remover não apaga", recusou and os.path.isdir(lugar.guarda))

        try:
            raise KeyError("https://%s@exemplo.test" % "fulano:senha")
        except KeyError as falha:
            dito = gravar.onde(falha)
        conferir("o erro de fora do pacote sai com o nome do arquivo, sem a pasta e sem a mensagem",
                 re.fullmatch(r"KeyError em painel-comando\.test\.py, linha \d+", dito), dito)


def _minha(lugar):
    with gravar.trava(lugar) as minha:
        return minha


def rodar_o_grupo(grupo):
    try:
        grupo()
    except Exception:  # um grupo que quebra não esconde os outros
        conferir("o grupo %s roda até o fim" % grupo.__name__, False, traceback.format_exc())


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="painel-pacote-") as caixa:
        CAIXA = os.path.realpath(caixa)
        PACOTE = montar_pacote(CAIXA)
        # os que mexem no `os` ou na trava deste processo, um por vez
        for grupo in (troca_do_desenho, troca_do_codigo, aviso_e_trava):
            rodar_o_grupo(grupo)
        cenarios()
        with ThreadPoolExecutor(5) as juntos:
            list(juntos.map(rodar_o_grupo, (sem_rede, onde_abrir, errados, a_copia, segunda_pasta, ao_mesmo_tempo,
                                            links, sem_permissao, chaves, ctrl_c, consumo)))
    print("painel-comando: %d de %d" % (TOTAL - len(FALHAS), TOTAL))
    sys.exit(1 if FALHAS else 0)
