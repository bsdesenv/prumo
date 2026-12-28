#!/usr/bin/env python3
"""Harness da mutação da guarda: tira de cada vez uma entrada das tabelas de dados/, troca de cada vez um trecho do código
(segredo.py, busca.py, disco.py, o prazo do guarda.py, o visiveis do usos.py, o destrutivo.py, o regras.py, o pecas.py, o
lista.py, o intocavel.py, o kit.py e o neutra.py), e confere que algum caso falha.

Uso:  python3 tests/guarda-mutacao.test.py   (de qualquer diretório)

A mutação é em memória: o teste carrega as duas tabelas (dados.carregar), copia, tira uma entrada da cópia e passa a cópia
ao juiz que a usa, que aceita as tabelas como argumento: o segredo.julga, ou o intocavel.do_comando nas entradas de
`intocavel`, que só ele lê. O arquivo do kit nunca é editado. Entrada é cada texto de cada lista (`nomes`, `modelos`,
`objetos_de_codigo`, `so_texto.*`, `padrao`, `lancadores`, `carrega.*`, `busca`, `intocavel.*`, ...), e cada programa de um
mapa (`so_texto.opcoes`, `carrega.curtas`, `busca`, `lancadores`, `intocavel.listagem`; na `busca`, o alias `egrep` é um
programa). Fora de lista, entrada é o booleano ligado e o número maior que zero (`busca.*.sempre`, `busca.*.pathspec`,
`lancadores.*.soltos`, `intocavel.listagem.find.antes_das_opcoes`), que a mutação desliga e zera.

O trecho de código (TROCAS) é um pedaço do segredo.py, do busca.py ou do disco.py, e o mutante é o módulo compilado em
memória com o trecho trocado e posto no lugar do original. Cada troca prova uma parte da regra: o filtro de nome da busca
(inclusão, exclusão, poda), as formas das opções, onde a busca anda, como o shell abre a palavra. O trecho que não aparece
exatamente uma vez reprova: o código mudou, e o mutante tem de acompanhar. O mutante que quebra conta como quem barra, que
é o que o hook faz com o erro. O prazo (PRAZOS) tem outra via: o guarda.py compilado sem o trecho julga uma função lenta, e o
veredito dele (DEMOROU) tem de sair. O visiveis do usos.py (VISIVEIS) também: o usos.py compilado sem o trecho tem de mudar o
que ele mostra como comando. O destrutivo.py e o regras.py (DESTRUTIVOS), o pecas.py (PECAS), o lista.py (LISTA), o
intocavel.py (INTOCAVEIS), o kit.py (KIT_PROPRIO) e o neutra.py (NEUTRAS) também: o módulo compilado sem o trecho julga o
que o usos.visiveis leu, e cada troca tem de falhar a prova dela.

Os casos que têm de matar são os do portão (tests/guarda/casos/*.txt, menos os das peças, na pasta limpa) e as sondas: um
caso por entrada, montado da própria entrada (`sudo echo .env` passa por causa do `sudo` em `lancadores`; `rg --hidden
SENHA .` barra na pasta com .env por causa do `--hidden` em `busca`). As de `intocavel` têm a fila delas, num projeto com a
própria lista de arquivos intocáveis. A sonda dá antes o veredito dela na tabela inteira e no código inteiro, e a que não dá
reprova o teste, com o comando na saída: nenhuma é descartada. Mutação sem caso que falhe é sobrevivente: a saída a lista, e ela reprova o
teste. Não há lista de sobreviventes aceitos: o que não muda o que a guarda faz sai dos dados ou do código, ou ganha a sonda
ou o caso que o mate.
"""
import contextlib
import copy
import glob
import io
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import types

sys.dont_write_bytecode = True

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACOTE = os.path.join(KIT, "pecas", "claude", "hooks", "guarda")
CASOS = os.path.join(KIT, "tests", "guarda", "casos")
sys.path.insert(0, PACOTE)
import busca  # noqa: E402
import casos as portao  # noqa: E402
import dados  # noqa: E402
import disco  # noqa: E402
import intocavel  # noqa: E402
import segredo  # noqa: E402
import usos  # noqa: E402

# Os mapas cujas chaves são nomes de programa: tirar a chave tira o programa inteiro.
MAPAS = {("so_texto", "opcoes"), ("carrega", "curtas"), ("busca",), ("lancadores",), ("intocavel", "listagem")}
PROGRAMAS = dados.carregar()[0]

resultados = []
RAIZ = os.path.realpath(tempfile.mkdtemp(prefix="guarda-mutacao-"))     # o link do /tmp (macOS) dobraria as pastas do `cd`


def conferir(nome, condicao):
    resultados.append((nome, bool(condicao)))


def pasta(nome, *arquivos):
    raiz = os.path.join(RAIZ, nome)
    os.makedirs(raiz, exist_ok=True)
    for a in arquivos:
        alvo = os.path.join(raiz, a)
        os.makedirs(os.path.dirname(alvo), exist_ok=True)
        open(alvo, "w").close()
    return raiz


PASTAS = {"limpa": pasta("limpa", "README.md", ".env.example", "src/app.php", ".git/objects/ab/cd"),
          "com": pasta("com", ".env", "src/app.php")}
# a pasta do link: o segredo mora fora dela, e só quem segue o link de arquivo (`cfg`) chega a ele
PASTAS["alvo"] = pasta("alvo", ".env")
PASTAS["link"] = pasta("link", "f.php")
os.symlink(os.path.join(RAIZ, "alvo", ".env"), os.path.join(PASTAS["link"], "cfg"))
# as do código: o segredo numa subpasta, dentro do .git, e o link numa pasta que tem colchete no nome (o curinga da pasta)
PASTAS["fundo"] = pasta("fundo", "backend/.env")
PASTAS["no git"] = pasta("no-git", ".git/.env")
PASTAS["colchete"] = pasta("a[1]", "f.php")
os.symlink(os.path.join(RAIZ, "alvo", ".env"), os.path.join(PASTAS["colchete"], "cfg"))
# a cadeia de pastas que o `cd a` desce, uma a uma, e o que passa do LIMITE das pastas possíveis
PASTAS["cadeia"] = pasta("cadeia", "a/" * 16 + "x.txt")
# a pasta do link no `..`: o texto de `volta/a/lk/..` é `volta/a`, e o disco, a pasta acima do alvo do link
PASTAS["volta"] = pasta("volta", "a/x.txt")
os.symlink(PASTAS["alvo"], os.path.join(PASTAS["volta"], "a", "lk"))
# o que o shell abre antes de a guarda ver: o `~` e a variável do ambiente, postos para a pasta do link
os.environ["HOME"] = PASTAS["link"]
os.environ["GUARDA_MUTACAO_LINK"] = PASTAS["link"]


def git(onde, *args):
    ambiente = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    ambiente.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="t", GIT_COMMITTER_NAME="t",
                    GIT_AUTHOR_EMAIL="t@localhost", GIT_COMMITTER_EMAIL="t@localhost")
    subprocess.run(["git", "-C", onde, *args], check=True, capture_output=True, env=ambiente)


def escrever(onde, arquivo, texto):
    alvo = os.path.join(PASTAS[onde], arquivo)
    os.makedirs(os.path.dirname(alvo), exist_ok=True)
    with open(alvo, "w", encoding="utf-8") as f:
        f.write(texto)


# o projeto dos intocáveis, com a lista dele: repositório para o git grep, a pasta da lista dentro de `sub` e um link
PASTAS["intocavel"] = pasta("intocavel", "composer.lock", "vendor/a.php", "src/a.js")
DENY = ["Read(**/composer.lock)", "Read(**/vendor/**)", "Edit(**/so-edita.txt)"]
escrever("intocavel", ".claude/settings.json", json.dumps({"permissions": {"deny": DENY}}))
git(PASTAS["intocavel"], "init", "-q")
git(PASTAS["intocavel"], "add", "composer.lock", "vendor/a.php", "src/a.js")
git(PASTAS["intocavel"], "commit", "-q", "--no-verify", "-m", "x")
for arquivo in ("sub/vendor/a.php", "sub/src/a.js"):
    escrever("intocavel", arquivo, "")
os.symlink("composer.lock", os.path.join(PASTAS["intocavel"], "atalho"))
# as cópias do kit, com e sem os ganchos, e os projetos com a mensagem neutra e sem ela
for chave, mensagem, copia, ganchos in (("kit", None, True, True), ("kit sem ganchos", None, True, False),
                                        ("neutra", "neutra", False, False), ("sem neutra", "kit", False, False),
                                        ("kit neutro", "neutra", True, True)):
    PASTAS[chave] = pasta(chave.replace(" ", "-"), "README.md")
    git(PASTAS[chave], "init", "-q")
    if copia:
        escrever(chave, "manutencao/verificar-generico.sh", "")
    if ganchos:
        git(PASTAS[chave], "config", "core.hooksPath", ".githooks")
    if mensagem:
        escrever(chave, "spec/_fontes/kit.json", json.dumps({"git": {"mensagem": mensagem}}))
        escrever(chave, "marca.txt", "feat: x\n\nPlano: p\n")

# o intocavel.py lê a lista ao lado da pasta `hooks` dele: o teste aponta para a do projeto de prova
intocavel.RAIZ = PASTAS["intocavel"]
intocavel.SETTINGS = os.path.join(intocavel.RAIZ, ".claude", "settings.json")


def lidos(comando, onde=RAIZ):
    return usos.visiveis(comando, onde, PROGRAMAS)


def julga_intocavel(comando, onde, programas, segredos):
    """O intocavel.do_comando com a assinatura do segredo.julga, para as entradas que só ele lê."""
    return intocavel.do_comando(usos.visiveis(comando, onde, programas), programas)


# ---- as entradas
def entradas(tabelas, apenas=None):
    """(tabela, caminho) de cada entrada: o índice de cada texto de lista, a chave de cada programa de um mapa e a chave de cada
    booleano ligado ou número maior que zero."""
    achadas = []

    def anda(tabela, valor, caminho):
        if isinstance(valor, list):
            achadas.extend((tabela, caminho + (i,)) for i in range(len(valor)))
        elif isinstance(valor, dict):
            for chave, filho in valor.items():
                if caminho in MAPAS:
                    achadas.append((tabela, caminho + (chave,)))
                anda(tabela, filho, caminho + (chave,))
        elif isinstance(valor, int) and valor:       # o bool também é int
            achadas.append((tabela, caminho))

    for tabela in ("programas", "segredos"):
        anda(tabela, tabelas[tabela], ())
    return [e for e in achadas if apenas is None or e in apenas]


def valor_de(tabelas, entrada):
    alvo = tabelas[entrada[0]]
    for p in entrada[1]:
        alvo = alvo[p]
    return alvo


def nome(tabelas, entrada):
    """O rótulo da entrada: `programas.so_texto.entrada[grep]`; de lista, o texto vem no lugar do índice."""
    texto = valor_de(tabelas, entrada)
    caminho = ".".join(str(p) for p in entrada[1][:-1])
    ultimo = entrada[1][-1]
    return "%s.%s[%s]" % (entrada[0], caminho, texto if isinstance(ultimo, int) else ultimo)


def sem(tabelas, entrada):
    """Uma cópia das tabelas sem a entrada: o texto e o programa saem, o booleano vira False e o número vira 0."""
    copia = copy.deepcopy(tabelas)
    alvo = copia[entrada[0]]
    for p in entrada[1][:-1]:
        alvo = alvo[p]
    ultimo = entrada[1][-1]
    if isinstance(alvo, dict) and isinstance(alvo[ultimo], int):
        alvo[ultimo] = type(alvo[ultimo])()
    else:
        del alvo[ultimo]
    return copia


# ---- as sondas
def sondas(tabelas):
    """(sentido, comando, pasta, entrada) de cada entrada: P passa, B barra. Uma entrada pode ter mais de uma sonda."""
    achadas = []
    p, s = tabelas["programas"], tabelas["segredos"]

    def de(tabela, caminho, sentido, *comandos, pasta="limpa"):
        for c in comandos:
            achadas.append((sentido, c, pasta, (tabela, caminho)))

    for i, x in enumerate(s["nomes"]):
        de("segredos", ("nomes", i), "B", "cat %s" % x.replace("*", "x"))
        if not any(c in x for c in "*?["):          # o nome fixo também é o que o glob do rg alcança: `*nv.local`
            PASTAS["fixo " + x] = pasta("fixo%d" % i, x)
            de("segredos", ("nomes", i), "B", "rg -g '*%s' SENHA ." % x[2:], pasta="fixo " + x)
    for i, x in enumerate(s["modelos"]):
        de("segredos", ("modelos", i), "P", "cat .env.%s" % x)
    for i, x in enumerate(s["objetos_de_codigo"]):
        de("segredos", ("objetos_de_codigo", i), "P", "meuprog %s.env.CHAVE" % x)
    for i, x in enumerate(p["so_texto"]["tudo"]):
        de("programas", ("so_texto", "tudo", i), "P", "%s .env" % x)
    for prog, lista in p["so_texto"]["opcoes"].items():
        de("programas", ("so_texto", "opcoes", prog), "P", "%s %s .env" % (prog, lista[0]))
        for i, x in enumerate(lista):
            de("programas", ("so_texto", "opcoes", prog, i), "P", "%s %s .env" % (prog, x))
    for i, x in enumerate(p["so_texto"]["entrada"]):
        de("programas", ("so_texto", "entrada", i), "P", "echo .env | %s" % x)
    for i, x in enumerate(p["padrao"]):
        de("programas", ("padrao", i), "P", "%s .env README.md" % x)
    for i, x in enumerate(p["da_o_padrao"]):
        de("programas", ("da_o_padrao", i), "P", "grep README.md %s .env" % x)
    for i, x in enumerate(p["da_arquivo"]):
        de("programas", ("da_arquivo", i), "B", "grep %s .env README.md" % x)
    for i, x in enumerate(p["git_le_mensagem"]):
        de("programas", ("git_le_mensagem", i), "P", "echo .env | git %s" % x)
    for prog, regra in p["lancadores"].items():
        alvos = " alvo" * regra["soltos"]
        antes = "nice " if prog == "time" else ""             # o `time` sozinho, no começo, é palavra reservada do leitor
        de("programas", ("lancadores", prog), "P", "%s%s%s echo .env" % (antes, prog, alvos))
        if regra["soltos"]:
            de("programas", ("lancadores", prog, "soltos"), "P", "%s%s echo .env" % (prog, alvos))
        for i, x in enumerate(regra["com_valor"]):
            de("programas", ("lancadores", prog, "com_valor", i), "P", "%s%s %s alvo%s echo .env" % (antes, prog, x, alvos))
    for i, x in enumerate(p["roda_texto"]):
        de("programas", ("roda_texto", i), "P", "%s 'echo .env'" % x)
    for i, x in enumerate(p["shells"]):
        de("programas", ("shells", i), "P", "%s -c 'echo .env'" % x)
    # o programa de texto não abre o shell que vem nos argumentos, e o que mostra isso depende de como o programa passa:
    # quem só olha passa pelo programa, quem só imprime (so_texto.tudo) passa pelo texto, e o resto barra pelo texto citado
    for lista in ("recebe_texto", "so_procura"):
        for i, x in enumerate(p[lista]):
            if x in p["so_olha"]["programas"]:
                de("programas", (lista, i), "P", "%s sh -c .env" % x)
            elif x in p["so_texto"]["tudo"]:
                de("programas", (lista, i), "P", "%s sh -c 'cat .env'" % x, "%s sh -c .env" % x)
            else:
                de("programas", (lista, i), "B", "%s sh -c 'echo .env'" % x)
    for i, x in enumerate(p["so_olha"]["programas"]):
        de("programas", ("so_olha", "programas", i), "P", "%s .env" % x)
    for i, x in enumerate(p["so_olha"]["git"]):
        de("programas", ("so_olha", "git", i), "P", "git %s .env" % x)
    for i, x in enumerate(p["so_olha"]["find"]):
        de("programas", ("so_olha", "find", i), "B", "find . -name .env %s" % x)
    for i, x in enumerate(p["carrega"]["longas"]):
        de("programas", ("carrega", "longas", i), "P", "docker run %s .env" % x, "docker run %s=.env" % x)
    for prog, lista in p["carrega"]["curtas"].items():
        de("programas", ("carrega", "curtas", prog), "P", "%s %s .env" % (prog, lista[0]))
        for i, x in enumerate(lista):
            de("programas", ("carrega", "curtas", prog, i), "P", "%s %s .env" % (prog, x))
    # quem roda outro comando: a opção depois dele é do outro; o subcomando que roda não a anula, e o que lê o arquivo, sim
    for i, x in enumerate(p["carrega"]["roda_outro"]):
        de("programas", ("carrega", "roda_outro", i), "B", "%s tail %s .env" % (x, p["carrega"]["curtas"][x][0]))
    for i, x in enumerate(p["carrega"]["subcomandos"]):
        de("programas", ("carrega", "subcomandos", i), "P", "dotenvx %s -f .env" % x)
    for i, x in enumerate(p["carrega"]["usam"]):
        de("programas", ("carrega", "usam", i), "B", "dotenv -f .env %s" % x)
    sondas_do_intocavel(p, de)
    for prog, regra in p["busca"].items():
        propria = p["busca"][regra] if isinstance(regra, str) else regra
        abre = propria.get("abre", [""])[0].replace("=", " ")
        de("programas", ("busca", prog), "B", "%s %s SENHA ." % (prog, abre), pasta="com")
        if isinstance(regra, str):                  # o alias vale pelas opções do programa a que aponta
            continue
        if regra.get("sempre"):
            de("programas", ("busca", prog, "sempre"), "B", "%s SENHA ." % prog, pasta="com")
        for i, x in enumerate(regra.get("abre", ())):
            de("programas", ("busca", prog, "abre", i), "B", "%s %s SENHA ." % (prog, x.replace("=", " ")), pasta="com")
        # a opção que leva valor: sem ela na lista, a palavra seguinte vira pasta, e a busca anda só por ela (`src`, limpa).
        # A que inclui vai com um glob que casa o segredo sem citá-lo (`*nv`), para a inclusão casar e a busca ler. O `-e` e o
        # `-f` dão o padrão e o arquivo de padrões: sem eles o primeiro termo solto é que seria o padrão.
        for i, x in enumerate(regra["com_valor"]):
            valor = "'*nv'" if x in regra.get("inclui", ()) or x in regra.get("globs", ()) else "src"
            padrao = "" if x in ("-e", "-f") else " SENHA"
            de("programas", ("busca", prog, "com_valor", i), "B", "%s %s%s %s %s" % (prog, abre, padrao, x, valor), pasta="com")
        for i, x in enumerate(regra.get("inclui", ())):
            de("programas", ("busca", prog, "inclui", i), "P", "%s %s %s=*.php SENHA ." % (prog, abre, x), pasta="com")
        for i, x in enumerate(regra.get("exclui", ())):
            de("programas", ("busca", prog, "exclui", i), "P", "%s %s %s=*.env* SENHA ." % (prog, abre, x), pasta="com")
        for i, x in enumerate(regra.get("poda", ())):
            de("programas", ("busca", prog, "poda", i), "P", "%s %s %s=backend SENHA ." % (prog, abre, x), pasta="fundo")
        for i, x in enumerate(regra.get("globs", ())):
            glob = "'!*.ENV*'" if x == "--iglob" else "'!*.env*'"
            de("programas", ("busca", prog, "globs", i), "P", "%s %s %s %s SENHA ." % (prog, abre, x, glob), pasta="com")
        if regra.get("pathspec"):
            de("programas", ("busca", prog, "pathspec"), "P", "git grep %s SENHA -- ':!.env'" % abre, pasta="com")
    return achadas


def sondas_do_intocavel(p, de):
    """As sondas de `intocavel.*`, todas no projeto de prova dos intocáveis."""
    t = p["intocavel"]

    def sonda(caminho, sentido, comando):
        de("programas", ("intocavel",) + caminho, sentido, comando, pasta="intocavel")

    for i, x in enumerate(t["aqui"]):
        antes = "nice " if x == "time" else ""
        sonda(("aqui", i), "B", "%s%s%s cat composer.lock" % (antes, x, " alvo" * p["lancadores"][x]["soltos"]))
    for i, x in enumerate(t["imprime"]):
        sonda(("imprime", i), "B", "%s x composer.lock" % x)        # o `x` é o padrão de quem tem um
    for prog, regra in t["listagem"].items():
        pede = " " + regra["pede"][0] if "pede" in regra else ""
        sonda(("listagem", prog), "B", "%s%s vendor" % (prog, pede))
        if regra.get("antes_das_opcoes"):                           # a palavra depois da primeira opção não é pasta
            sonda(("listagem", prog, "antes_das_opcoes"), "P", "%s src -name vendor" % prog)
        for i, x in enumerate(regra.get("pede", ())):
            sonda(("listagem", prog, "pede", i), "B", "%s %s vendor" % (prog, x))
        for i, x in enumerate(regra.get("com_valor", ())):          # o valor da opção não é pasta
            sonda(("listagem", prog, "com_valor", i), "P", "%s%s %s vendor src" % (prog, pede, x))
    for i, x in enumerate(t["git"]["globais_com_valor"]):           # sem o valor pulado, o `grep` não se acha
        sonda(("git", "globais_com_valor", i), "B", "git %s . grep x" % x)
    for i, x in enumerate(t["git"]["com_valor"]):                   # o `-e` e o `-f` dão o padrão: o outro é o primeiro solto
        valor = "" if x in ("-e", "-f") else " 3"
        sonda(("git", "com_valor", i), "P", "git grep %s%s composer.lock src" % (x, valor))


# ---- os trechos do código
# (nome, módulo, trecho, o que fica no lugar, sonda). Trocar o trecho deixa a guarda mais dura ou mais frouxa, e a sonda
# (sentido e comando que o código inteiro dá, e a pasta) tem de mudar. Sem sonda, é o portão ou as das entradas que matam.
ALVO = PASTAS["alvo"]
TROCAS = [
    ("campo de código", "segredo", 'self.campo.sub("", EXCLUI.sub("", texto))', 'EXCLUI.sub("", texto)', None),
    ("pathspec que exclui não cita", "segredo", 'self.campo.sub("", EXCLUI.sub("", texto))', 'self.campo.sub("", texto)', None),
    ("`\\.env` de regex não cita", "segredo", r'''r"(?<![\w.\\!)\]^])(?:"''', r'''r"(?<![\w.!)\]^])(?:"''', None),
    ("nome de campo sem arquivo", "segredo", "abre_arquivo or not fraca or (pasta", "True or (pasta", None),
    ("curinga sem ponto não alcança o oculto", "segredo", 'return ultima.startswith(".") and any(', "return any(", None),
    ("o glob que exclui é carregado, não citado", "segredo",
     "elif GLOB_EXCLUIDO.match(p) or (curtas and p.startswith(curtas) and i < ate):",
     "elif curtas and p.startswith(curtas) and i < ate:",
     ("P", "rg SENHA -g '!*.env' .", "com")),
    ("o carregado não é citação", "segredo", "if i not in carregadas and toca(p, abre, pasta)", "if toca(p, abre, pasta)", None),
    ("quem só olha passa", "segredo", 'conferidas = [] if _so_olha(uso, programas["so_olha"]) else uso.conferidas()',
     "conferidas = uso.conferidas()", None),
    ("find sem ação só olha", "segredo", 'return not set(so_olha["find"]).intersection(ps)', "return False", None),
    ("git rm --cached só olha", "segredo", ' or (sub == "rm" and "--cached" in ps)', "", None),
    ("git log sem patch só olha", "segredo", 'sub == "log" and not any(PATCH.fullmatch(p) for p in ps)', "False", None),
    ("programa de texto que só procura", "segredo",
     "if achados and (CHAMA.search(texto) or any(ANTES_DO_NOME.search(texto[:m.start()]) for m in achados)):",
     "if achados:", None),
    # onde o disco responde: só pelo comando que roda nele, e o link vale pelo alvo
    ("o disco não responde atrás de lançador", "segredo", "not (mudou or uso.inicio),", "not mudou,",
     ("P", "sudo cat cfg", "link")),
    ("o disco não responde depois de cd", "segredo", "not (mudou or uso.inicio),", "not uso.inicio,",
     ("P", "cd . && cat cfg", "link")),
    ("o `cd` marca que o disco já não responde", "segredo", "mudou = mudou or disco.MUDA_PASTA.fullmatch(uso.programa)",
     "mudou = False", ("P", "cd . && cat cfg", "link")),
    ("o link vale pelo alvo", "segredo", "(caminho, os.path.realpath(caminho))", "(caminho,)", ("B", "cat cfg", "link")),
    # o filtro de nome da busca: com inclusão, só entra o que casa uma; sem ela, só sai o que casa uma exclusão
    ("sem inclusão, a exclusão tira o arquivo", "busca", "return not any(fnmatchcase(nome, g) for g in self.exclui)",
     "return True", ("P", "grep -r --exclude=*.env* SENHA .", "com")),
    ("com inclusão, só entra o que casa", "busca", "if self.inclui:", "if False:",
     ("P", "grep -r --include=*.php SENHA .", "com")),
    ("com inclusão, a exclusão não tira", "busca", "return any(fnmatchcase(nome, g) for g in self.inclui)",
     "return any(fnmatchcase(nome, g) for g in self.inclui) and not any(fnmatchcase(nome, g) for g in self.exclui)",
     ("B", "rg --hidden -g '*' -g '!.env' SENHA .", "com")),
    ("a pasta podada não se anda", "busca", "return pasta != VCS and not any(fnmatchcase(pasta, g) for g in self.poda)",
     "return pasta != VCS", ("P", "grep -r SENHA --exclude-dir=backend .", "fundo")),
    ("a pasta do git não se anda", "busca", "return pasta != VCS and not any(fnmatchcase(pasta, g) for g in self.poda)",
     "return not any(fnmatchcase(pasta, g) for g in self.poda)", ("P", "grep -r SENHA .", "no git")),
    ("as chaves do filtro abrem como no shell", "busca", "for glob in disco.formas(valor):", "for glob in [valor]:",
     ("P", "grep -r SENHA --exclude=.e{n,x}v .", "com")),
    # o glob do rg
    ("-g sem `!` inclui", "busca", 'if not glob.startswith("!"):', "if False:", ("P", "rg --hidden -g '*.php' SENHA .", "com")),
    ("-g com `!` exclui o arquivo", "busca", "self.exclui.append(nome)", "pass", ("P", "rg --hidden -g '!.env' SENHA .", "com")),
    ("-g com `!` e barra no fim exclui só a pasta", "busca", 'self.poda.append(nome.rstrip("/"))', "self.poda.append(nome)",
     ("P", "rg --hidden -g '!backend/' SENHA .", "fundo")),
    ("`!` e `**/` não mudam o nome do glob", "busca", r'''r"^!?(?:\*\*/)*"''', r'''r"^!?"''',
     ("P", "rg --hidden -g '!**/.env' SENHA .", "com")),
    ("o glob com caminho casa o último nome", "busca", 'nome.rsplit("/", 1)[-1]', "nome",
     ("B", "rg --hidden -g 'sub/.env' SENHA .", "com")),
    ("o glob com barra invertida lê tudo", "busca", '"*" if "\\\\" in nome else ', "",
     ("B", r"rg --hidden -g '\.env' SENHA .", "com")),
    ("--iglob não tem caixa", "busca", 'glob.lower() if opcao == "--iglob" else glob', "glob",
     ("P", "rg --hidden --iglob '!*.ENV*' SENHA .", "com")),
    ("o glob que casa o nome do segredo abre", "busca", 'if "globs" in regra:', "if False:",
     ("B", "rg -g '*.env' SENHA .", "com")),
    # o pathspec do git grep
    ("`:!` exclui", "busca", r'''r"^:(?:!|\^|\(exclude\))(.*)$"''', r'''r"^:(?:\^|\(exclude\))(.*)$"''',
     ("P", "git grep --no-index K -- ':!.env'", "com")),
    ("`:^` exclui", "busca", r'''r"^:(?:!|\^|\(exclude\))(.*)$"''', r'''r"^:(?:!|\(exclude\))(.*)$"''',
     ("P", "git grep --no-index K -- ':^.env'", "com")),
    ("`:(exclude)` exclui", "busca", r'''r"^:(?:!|\^|\(exclude\))(.*)$"''', r'''r"^:(?:!|\^)(.*)$"''',
     ("P", "git grep --no-index K -- ':(exclude).env'", "com")),
    ("as chaves do pathspec abrem como no shell", "busca", "formas = [f for p in palavras for f in disco.formas(p)]",
     "formas = [str(p) for p in palavras]", ("P", "git grep --no-index K -- ':!{.env,.x}'", "com")),
    ("o pathspec com curinga estreita", "busca", "self.inclui += dados", "pass",
     ("P", "git grep --no-index K -- '*.php'", "com")),
    ("o pathspec com `:` não estreita", "busca", ' and not f.startswith(":")', "",
     ("B", "git grep --no-index K -- ':/*.php'", "com")),
    ("o pathspec que exclui não conta como pasta escrita", "busca",
     ' if not PATHSPEC_EXCLUIDO.match(f)] if "--" in formas else []', '] if "--" in formas else []',
     ("P", "git grep --no-index K -- '*.php' ':!x'", "com")),
    ("o pathspec casa o caminho, não o nome", "busca", "os.path.relpath(caminho, desde) if desde else nome", "nome",
     ("P", "git grep --no-index K -- ':!backend/.env'", "fundo")),
    ("só o git grep casa o caminho", "busca", 'pasta if regra.get("pathspec") else None', "pasta",
     ("B", "grep -r SENHA --exclude=backend/.env .", "fundo")),
    # as opções
    ("depois do `--` não há opção", "busca", 'if p == "--":\n            return\n', 'if p == "--":\n            continue\n',
     ("B", "grep -r SENHA -- --exclude=*.env* .", "com")),
    ("o texto do padrão não é opção", "busca", 'if i in uso.so_texto or not p.startswith("-"):',
     'if not p.startswith("-"):', ("B", "grep -r -e --exclude=*.env* .", "com")),
    ("o valor depois do `=`", "busca", "if igual or opcao not in com_valor else seguinte",
     "if opcao not in com_valor else seguinte", ("P", "grep -r --exclude=*.env* SENHA .", "com")),
    ("o valor na palavra seguinte", "busca", "if igual or opcao not in com_valor else seguinte", "if True else seguinte",
     ("P", "grep -r --exclude '*.env*' SENHA .", "com")),
    ("o grupo curto dá uma opção por letra", "busca", 'yield None, "-" + letra, ""', "pass", ("B", "grep -rn SENHA .", "com")),
    ("o resto do grupo curto é o valor", "busca", '(None, p[k:].lstrip("=")) if p[k:] else seguinte', "seguinte",
     ("B", "rg -tsh SENHA .", "com")),
    ("o `=` do valor curto cai", "busca", '.lstrip("=")', "", ("B", "grep -d=recurse SENHA .", "com")),
    ("a opção repetida pede todas as vezes", "busca", ">= len(opcao.split())", ">= 1", ("P", "rg -u SENHA .", "com")),
    # onde a busca anda
    ("a pasta dada é onde a busca anda", "busca", "for c in dadas or ([] if nada else [pasta])]", "for c in [pasta]]",
     ("P", "rg --hidden SENHA src", "com")),
    ("o grep que só recebe caminho que não é pasta não anda", "busca", "([] if nada else [pasta])", "[pasta]",
     ("P", "grep -r SENHA nao-existe", "com")),
    ("o que só o shell abre vale a pasta toda", "busca", " and not any(disco.SO_O_SHELL_ABRE.search(p) for p in dados)", "",
     ("B", "grep -r SENHA '$d'", "com")),
    ("atrás de lançador a pasta é outra", "busca", " and not uso.inicio and uso.programa", " and uso.programa",
     ("B", "sudo grep -r SENHA nao-existe", "com")),
    # a pasta depois do `cd`: a de origem nunca sai, a do `cd` soma, e a que a guarda não sabe barra
    ("o `cd` soma a pasta dele", "disco", "pastas + novas", "pastas", ("B", "cd %s; grep -r SENHA ." % ALVO, "limpa")),
    ("a origem nunca sai", "disco", "pastas + novas", "novas", ("B", "cd src; grep -r SENHA .", "com")),
    ("a busca anda cada pasta possível", "busca", "for pasta in pastas:", "for pasta in pastas[:1]:",
     ("B", "cd %s; grep -r SENHA ." % ALVO, "limpa")),
    ("a pasta de partida do pathspec é a do `cd`", "busca", "raizes += [(c, pasta) for c", "raizes += [(c, pastas[0]) for c",
     ("P", "cd %s; git grep --no-index SENHA -- ':!.env'" % ALVO, "limpa")),
    ("o `cd` que falha não soma", "disco", "for c in caminhos(palavra, base) if os.path.isdir(c)]",
     "for c in caminhos(palavra, base)]", ("P", "cd nao1; cd nao2; cd nao3; cd nao4; cd nao5; grep -r SENHA .", "limpa")),
    ("a pasta repetida não conta duas vezes", "disco", "list(dict.fromkeys(pastas + novas))", "pastas + novas",
     ("P", "cd . ; " * 6 + "grep -r SENHA .", "limpa")),
    ("a pasta do `cd` vale normalizada", "disco", "os.path.normpath(c)", "c", ("P", "cd . ; " * 17 + "grep -r SENHA .", "limpa")),
    ("a pasta do `cd` vale também pelo disco", "disco", "os.path.realpath(c)", "os.path.normpath(c)",
     ("B", "cd %s/a/lk/..; grep -r SENHA ." % PASTAS["volta"], "limpa")),
    ("o `cd` vale o que o shell abre", "disco", "for c in caminhos(palavra, base) if", "for c in [os.path.join(base, palavra)] if",
     ("B", "cd %s*; grep -r SENHA ." % ALVO, "limpa")),
    ("as pastas acima do LIMITE são desconhecidas", "disco", "LIMITE = 16", "LIMITE = 17",
     ("B", "cd a; " * 16 + "grep -r SENHA .", "cadeia")),
    ("até o LIMITE as pastas são conhecidas", "disco", "LIMITE = 16", "LIMITE = 15",
     ("P", "cd a; " * 15 + "grep -r SENHA .", "cadeia")),
    ("passou do LIMITE, a pasta é desconhecida", "disco", "return pastas if len(pastas) <= LIMITE else None", "return pastas",
     ("B", "cd a; " * 16 + "grep -r SENHA .", "cadeia")),
    ("só o `cd`, o `pushd` e o `popd` trocam a pasta", "disco", "if pastas is None or not MUDA_PASTA.fullmatch(uso.programa):",
     "if pastas is None:", ("P", "echo %s; grep -r SENHA ." % ALVO, "limpa")),
    ("o `pushd` troca a pasta", "disco", 'r"cd|pushd|popd"', 'r"cd|popd"', ("B", "pushd %s && grep -r SENHA ." % ALVO, "limpa")),
    ("o `popd` deixa a pasta desconhecida", "disco", 'r"cd|pushd|popd"', 'r"cd|pushd"', ("B", "popd; grep -r SENHA .", "limpa")),
    ("a opção do `cd` não é o caminho", "disco", 'or not p.startswith("-")]', "or True]",
     ("B", "cd -P %s; grep -r SENHA ." % ALVO, "limpa")),
    ("o `-` é o caminho do `cd`", "disco", 'p == "-" or', "", ("B", "cd - && grep -r SENHA .", "limpa")),
    ("o `cd -` deixa a pasta desconhecida", "disco", r'r"^(?:-|[+-]\d+)$|"', r'r"^(?:[+-]\d+)$|"',
     ("B", "cd - && grep -r SENHA .", "limpa")),
    ("o `pushd +1` deixa a pasta desconhecida", "disco", r'r"^(?:-|[+-]\d+)$|"', r'r"^(?:-)$|"',
     ("B", "pushd +1; grep -r SENHA .", "limpa")),
    ("o que só o shell abre deixa a pasta desconhecida", "disco", " + SO_O_SHELL_ABRE.pattern", ' + "(?!)"',
     ("B", "cd $SEM_VALOR_NO_AMBIENTE; grep -r SENHA .", "limpa")),
    ("a variável do `cd` se abre", "disco", "NAO_SEI.search(aberta(caminho))",
     "NAO_SEI.search(caminho)", ("P", "cd $GUARDA_MUTACAO_LINK; grep -rn SENHA README.md", "limpa")),
    ("o `cd` sozinho vai ao HOME", "disco", '"~" if uso.programa == "cd" else "-"', '"-"',
     ("P", "cd; grep -r SENHA .", "limpa")),
    ("o `pushd` sozinho não vai ao HOME", "disco", '"~" if uso.programa == "cd" else "-"', '"~"',
     ("B", "pushd; grep -r SENHA .", "limpa")),
    ("a pasta desconhecida fica desconhecida", "disco", "if pastas is None or not", "if not",
     ("P", "cd -; cd %s; grep -r SENHA %s" % (PASTAS["limpa"], PASTAS["limpa"]), "limpa")),
    ("na pasta desconhecida, o caminho escrito inteiro vale", "busca", "all(os.path.isabs(", "any(os.path.isabs(",
     ("B", "cd -; grep -r SENHA %s src" % PASTAS["limpa"], "limpa")),
    ("na pasta desconhecida, sem caminho a busca barra", "busca", "if not (dados and all(os.path.isabs(disco.aberta(p)) for p in dados)):",
     "if not all(os.path.isabs(disco.aberta(p)) for p in dados):",
     ("B", "cd -; grep -rn SENHA", "limpa")),
    ("na pasta desconhecida, o caminho abre como no shell", "busca", "os.path.isabs(disco.aberta(p))",
     "os.path.isabs(p)", ("P", "cd -; grep -r SENHA $GUARDA_MUTACAO_LINK", "limpa")),
    ("na pasta desconhecida, o caminho vale a partir da raiz", "busca", 'disco.diretorios(p, ["/"])', "disco.diretorios(p, [pasta])",
     ("P", "cd -; grep -r SENHA %s" % PASTAS["limpa"], "limpa")),
    ("o `cd` muda a pasta da busca", "segredo", "pastas = disco.depois_do_cd(uso, pastas)", "pass",
     ("B", "cd %s; grep -r SENHA ." % ALVO, "limpa")),
    ("o primeiro termo solto é o padrão, não o caminho", "busca", "soltas[1:]", "soltas", ("B", "grep -r SENHA", "com")),
    ("`-e` dá o padrão", "busca", "if explicito else", "if False else", ("B", "grep -r '$d' -e A", "com")),
    ("`-f` dá o padrão", "busca", "explicito = bool(com_f) or any(", "explicito = any(",
     ("P", "grep -r -f pats nao-existe", "com")),
    # a palavra como o shell a abre
    ("as chaves da palavra abrem", "disco", "trecho = CHAVE.search(forma)", "trecho = None", ("B", "cat c{f,x}g", "link")),
    ("o caminho escrito vale a partir da pasta", "disco", "achados.append(os.path.join(pasta, caminho))",
     "achados.append(caminho)", ("B", "cat cfg", "link")),
    ("o curinga vale na pasta, que pode ter colchete", "disco", "glob.escape(pasta)", "pasta", ("B", "cat cf*", "colchete")),
    ("o `~` abre", "disco", "os.path.expanduser(palavra)", "palavra", ("B", "cat ~/cfg", "link")),
    ("a variável do ambiente abre", "disco", "os.path.expandvars(os.path.expanduser(palavra))", "os.path.expanduser(palavra)",
     ("B", "cat $GUARDA_MUTACAO_LINK/cfg", "link")),
]

# O prazo do guarda.py: (nome, trecho, o que fica no lugar, a prova de PROVAS que o trecho tem de falhar).
PRAZOS = [
    ("o que passa do prazo barra", "except PassouDoPrazo:\n        pass", "except PassouDoPrazo:\n        return alvo, None",
     "demora"),
    ("o sinal se repete a cada segundo", "signal.setitimer(signal.ITIMER_REAL, PRAZO, 1)",
     "signal.setitimer(signal.ITIMER_REAL, PRAZO, 0)", "engole uma vez"),
    ("o prazo vencido vale mesmo engolido", "return alvo, DEMOROU if estourou else motivo", "return alvo, motivo",
     "engole sempre"),
    ("o prazo não é um TimeoutError", "class PassouDoPrazo(Exception):", "class PassouDoPrazo(TimeoutError):", "engole OSError"),
    ("o relógio para quando o veredito sai", "finally:\n        signal.setitimer(signal.ITIMER_REAL, 0)", "finally:\n        pass",
     "relógio solto"),
]
PROVAS = {"demora": "barra", "engole uma vez": "barra", "engole OSError": "barra", "engole sempre": "tarde",
          "relógio solto": "quieto"}
PRAZO_DA_PROVA = 1                                  # segundos: a prova encurta o PRAZO do módulo, que é lido a cada chamada
A_TEMPO = PRAZO_DA_PROVA + 1.5                      # o sinal repetido tira a guarda do trecho que o engoliu uma vez


def lenta(perdoa=None, so_uma=False):
    """Uma função que demora 4 s no lugar do julgamento. `perdoa` é o erro que ela engole (como o os.walk engole o OSError),
    uma vez só ou sempre."""
    def julga(*_):
        fim, perdoadas = time.time() + 4, []
        while time.time() < fim:
            try:
                time.sleep(0.02)
            except Exception as erro:
                if perdoa is None or not isinstance(erro, perdoa) or (so_uma and perdoadas):
                    raise
                perdoadas.append(erro)
        return "acabou"
    return julga


def provar_prazo(guarda, prova):
    """O que o julgar do guarda.py dá para a prova, no prazo encurtado: `barra` (o DEMOROU a tempo), `tarde` (o DEMOROU só
    quando a função lenta acabou), `quieto` (o relógio parou) ou o que mais saiu, com o erro que estourou."""
    guarda.PRAZO = PRAZO_DA_PROVA
    julga = {"demora": lenta(), "engole uma vez": lenta(Exception, so_uma=True), "engole OSError": lenta(OSError),
             "engole sempre": lenta(Exception), "relógio solto": lambda *_: None}[prova]
    guarda.do_comando = julga
    try:
        inicio = time.time()
        achado = guarda.julgar("Bash", {"command": "x"}, RAIZ)[1]
        if prova == "relógio solto":
            time.sleep(PRAZO_DA_PROVA + 0.5)               # o relógio solto dispara aqui, fora do julgar
            return "quieto" if achado is None else achado
        if achado != guarda.DEMOROU:
            return achado
        return "barra" if time.time() - inicio < A_TEMPO else "tarde"
    except BaseException as erro:
        return "estourou %s" % type(erro).__name__
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def compilado(arquivo, trecho=None, troca=""):
    """O módulo do pacote compilado em memória, com o trecho trocado, ou None se o trecho não aparece exatamente uma vez."""
    with open(os.path.join(PACOTE, arquivo), encoding="utf-8") as f:
        fonte = f.read()
    if trecho is not None:
        if fonte.count(trecho) != 1:
            return None
        fonte = fonte.replace(trecho, troca)
    modulo = types.ModuleType(arquivo[:-3] + "_mutado")
    modulo.__file__ = os.path.join(PACOTE, arquivo)
    exec(compile(fonte, modulo.__name__ + ".py", "exec"), modulo.__dict__)
    return modulo


def guarda_mutado(trecho=None, troca=""):
    return compilado("guarda.py", trecho, troca)


# Funda além do FUNDO: cada nível é um bloco entregue ao shell ao lado de um `x | sh`, que faz o visiveis recorrer.
FUNDA = "meucmd alvo"
for nivel in range(6):
    FUNDA = "bash <<'E%d'\n%s\nE%d\nfoo | sh" % (nivel, FUNDA, nivel)

# O que o visiveis do usos.py não pode perder: (nome, trecho, o que fica no lugar, o comando da prova, se ele tem de mostrar
# o `meucmd` como comando lido).
VISIVEIS = [
    ("o pedaço que não se leu não some", "nao_lidos.append(texto)", "pass", "ssh h 'meucmd alvo; foo | sh'", True),
    ("o bloco entregue ao shell abre ao lado do pedaço ilegível",
     'nao_lidos += [t for u in lidos if u.programa in programas["shells"] for t in u.recebe]', "pass",
     "sh <<'E'\nmeucmd alvo\nE\nfoo | sh", True),
    ("a recursão tem fundo", "if fundo < FUNDO else [_so_palavras(t, pasta)]", "if True else [_so_palavras(t, pasta)]",
     FUNDA, False),
]


def mostra_mutado(programas, comando, trecho=None, troca=""):
    """O visiveis do usos.py compilado em memória, com o trecho trocado, mostra o `meucmd` como comando lido? None se o
    trecho não aparece exatamente uma vez."""
    modulo = compilado("usos.py", trecho, troca)
    if modulo is None:
        return None
    return any(u.programa == "meucmd" and u.lido for u in modulo.visiveis(comando, RAIZ, programas))


# O que o destrutivo não pode perder. A prova recebe o módulo compilado e diz se ele ainda faz o certo.
def no_destrutivo(m, comando):
    return m.do_comando(lidos(comando), m.carregar(), PROGRAMAS)


def barra_com_motivo(m):
    achado = no_destrutivo(m, "git push origin +main")
    return bool(achado) and "(regra git-push-forca-refspec, lista do kit)" in achado and bool(achado.em_vez)


def recusa_sem_exemplo(m):
    try:
        m.validar({"id": "x", "programa": ["x"], "motivo": "m", "barra": ["x"]}, "prova")
    except m.ErroRegra:
        return True
    return False


DESTRUTIVOS = [
    ("o texto que só se mostra não conta", "destrutivo.py",
     '''livres = [p if i not in uso.so_texto else "" for i, p in enumerate(uso.palavras)]''', "livres = list(uso.palavras)",
     lambda m: no_destrutivo(m, "echo git push --force") is None),
    ("a opção depois do `--` não conta", "destrutivo.py", '''resto[:resto.index("--") + 1] if "--" in resto else resto''',
     "resto", lambda m: no_destrutivo(m, "rm -r -- x -f") is None),
    ("o motivo diz a regra e a lista", "destrutivo.py",
     '''"%s (regra %s, lista do %s)" % (r["motivo"], r["id"], r["lista"])''', '"barrado"', barra_com_motivo),
    ("a regra sem exemplo não carrega", "regras.py", '''("id", "motivo", "barra", "passa")''', '("id", "motivo")',
     recusa_sem_exemplo),
]


# O que o juiz das peças não pode perder, pelo mesmo critério. A raiz é a de um projeto de prova, e o `outra`, outra pasta.
PROJETO = pasta("pecas-projeto", ".claude/guarda.json")
OUTRA = pasta("pecas-outra", ".claude/guarda.json")


def barra_a_peca(comando):
    return lambda m: m.do_comando(lidos(comando, PROJETO), PROJETO, raiz=PROJETO) is not None


def passa_a_peca(comando, onde=PROJETO):
    return lambda m: m.do_comando(lidos(comando, onde), onde, raiz=PROJETO) is None


PECAS = [
    ("a peça citada depois de um cd", "pecas.py", "pastas = disco.depois_do_cd(uso, pastas) or pastas", "pass",
     barra_a_peca("cd .claude && rm guarda.json")),
    ("a cópia para a pasta das peças", "pecas.py", ' or (p + "/").startswith(f)', "",
     barra_a_peca("cp guarda.json .claude/")),
    ("de quem copia, só o destino conta", "pecas.py", "return soltas[-1:]", "return soltas",
     passa_a_peca("cp -r .claude /tmp/copia")),
    ("a peça de outra pasta não é peça", "pecas.py", "Pecas(raiz), [pasta]", "Pecas(pasta), [pasta]",
     passa_a_peca("rm .claude/guarda.json", OUTRA)),
    ("o heredoc que só lê passa", "pecas.py", "if ESCREVE.search(codigo) else []", "if True else []",
     passa_a_peca("python3 - <<'EOF'\nprint(open('.claude/guarda.json').read())\nEOF")),
    ("o `atualizar --trocar` do prumo passa", "pecas.py", 'if nome.partition("@")[0] in t["do_prumo"]:', "if False:",
     passa_a_peca("npx @bsdesenv/prumo atualizar --aplicar --trocar .claude/hooks/safety-net.sh")),
]


# O que a lista do projeto não pode perder. Cada prova aponta o módulo compilado para uma lista e um rascunho de prova.
def regra_de_prova(nome="x-zera", programa="x", **mais):
    return dict({"id": nome, "programa": [programa], "subcomando": ["zerar"], "motivo": "m",
                 "barra": [programa + " zerar"], "passa": [programa + " listar"]}, **mais)


def na_lista(m, lista, rascunho=None):
    """Põe a lista (texto, ou as regras dela) e o rascunho numa pasta nova, e aponta o módulo para eles."""
    onde = tempfile.mkdtemp(dir=RAIZ)
    m.LISTA, m.RASCUNHO = os.path.join(onde, "guarda.json"), os.path.join(onde, "guarda.novas.json")
    for arquivo, texto in ((m.LISTA, lista), (m.RASCUNHO, rascunho)):
        if texto is not None:
            with open(arquivo, "w", encoding="utf-8") as f:
                f.write(texto if isinstance(texto, str) else json.dumps({"regras": texto}))
    return onde


def somar_calado(m):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as erros:
        codigo = m.somar()
    return codigo, erros.getvalue()


def recusa_sem_gravar(rascunho):
    def prova(m):
        na_lista(m, [regra_de_prova()], rascunho)
        with open(m.LISTA, encoding="utf-8") as f:
            antes = f.read()
        codigo, _ = somar_calado(m)
        with open(m.LISTA, encoding="utf-8") as f:
            return codigo == 1 and f.read() == antes
    return prova


def todos_os_erros(m):
    na_lista(m, [], [regra_de_prova("um", barra=["ls"]), regra_de_prova("dois", barra=["ls"])])
    erros = somar_calado(m)[1]
    return "regra um:" in erros and "regra dois:" in erros


def grava_sem_seguir_link(m):
    onde = na_lista(m, None, [regra_de_prova()])
    fora = os.path.join(onde, "fora.json")
    with open(fora, "w", encoding="utf-8") as f:
        f.write('{"regras": []}')
    os.symlink(fora, m.LISTA)
    somar_calado(m)
    with open(fora, encoding="utf-8") as f:
        return f.read() == '{"regras": []}' and not os.path.islink(m.LISTA)


def quebrada_barra(m):
    na_lista(m, "{")
    return m.do_comando(lidos("ls"), "ls", RAIZ, PROGRAMAS) is not None


LISTA = [
    ("não grava antes de conferir", "lista.py", "    if erros:\n        sys.stderr.write(",
     "    _gravar(nova)\n    if erros:\n        sys.stderr.write(", recusa_sem_gravar([regra_de_prova("y", barra=["ls"])])),
    ("os erros saem todos, não só o primeiro", "lista.py", "for e in erros)", "for e in erros[:1])", todos_os_erros),
    ("a regra que já está não se troca", "lista.py", 'iguais = [r for r in regras if r["id"] == crua["id"]]',
     'regras, iguais = [r for r in regras if r["id"] != crua["id"]], []',
     recusa_sem_gravar([regra_de_prova(programa="y")])),
    ("o link no lugar da lista não se segue", "lista.py", "os.replace(temporario, LISTA)",
     "os.replace(temporario, os.path.realpath(LISTA))", grava_sem_seguir_link),
    ("a lista quebrada não vale como vazia", "lista.py", "    except ErroLista as erro:\n        confere =",
     "    except ErroLista as erro:\n        return None\n        confere =", quebrada_barra),
]


# O que o juiz dos intocáveis não pode perder. O módulo compilado aponta para o projeto de prova e a lista dele.
def apontado(m, settings=".claude/settings.json"):
    m.RAIZ = PASTAS["intocavel"]
    m.SETTINGS = os.path.join(m.RAIZ, settings)
    return m


def no_intocavel(m, comando, onde="intocavel"):
    return apontado(m).do_comando(lidos(comando, PASTAS[onde]), PROGRAMAS)


def na_ferramenta(m, ferramenta, **entrada):
    return apontado(m).da_ferramenta(ferramenta, entrada, PASTAS["intocavel"])


INTOCAVEIS = [
    ("a lista que não se lê barra", "intocavel.py", 'if not lista.regras["Read"]:', "if False:",
     lambda m: apontado(m, "nao-ha.json").do_comando(lidos("cat composer.lock", PASTAS["intocavel"]), PROGRAMAS) is not None),
    ("o link vale pelo alvo", "intocavel.py", "(absoluto, os.path.realpath(absoluto), _no_projeto(absoluto))",
     "(absoluto, _no_projeto(absoluto))", lambda m: no_intocavel(m, "cat atalho") is not None),
    ("o que o lançador leva a outro lugar não conta", "intocavel.py",
     "if fora & {os.path.basename(p) for p in uso.palavras[:uso.inicio + 1]}:", "if False:",
     lambda m: no_intocavel(m, "docker exec app cat composer.lock") is None),
    ("o comando entregue ao outro lugar também não", "intocavel.py", "if uso.palavras in de_la:", "if False:",
     lambda m: no_intocavel(m, "ssh host 'cat composer.lock'") is None),
    ("o `<` é lido aqui", "intocavel.py", "for arquivo in uso.le:", "for arquivo in ():",
     lambda m: no_intocavel(m, "wc < composer.lock") is not None),
    ("o find só lista o que vem antes da opção", "intocavel.py",
     """return depois[:next((i for i, p in enumerate(depois) if p.startswith(("-", "(", "!"))), len(depois))] or ["."]""",
     'return depois or ["."]', lambda m: no_intocavel(m, "find src -name vendor") is None),
    ("sem o `--`, a revisão não é pathspec", "intocavel.py",
     'while soltas and disco.git(pasta, "rev-parse", "--verify", "-q", soltas[0]) is not None:', "while False:",
     lambda m: no_intocavel(m, "git grep x HEAD") is not None),
    ("o pathspec que exclui não nomeia", "intocavel.py", 'if "exclude" in palavras or "!" in curtas or "^" in curtas:',
     "if False:", lambda m: no_intocavel(m, "git grep x -- . ':!composer.lock' ':!vendor'") is None),
    ("a pasta da lista não se anda", "intocavel.py", "entra = lambda pasta: not _varrido(lista, pasta, raiz, podar)",
     "entra = lambda pasta: True", lambda m: no_intocavel(m, "grep -rn x sub") is None),
    ("quem escreve vale pela lista do Edit", "intocavel.py",
     'tipo = "Edit" if ferramenta in ("Edit", "Write") else "Read"', 'tipo = "Read"',
     lambda m: na_ferramenta(m, "Edit", file_path="so-edita.txt") is not None),
]


# O que o juiz da cópia do kit não pode perder.
def no_kit(m, comando, onde="kit"):
    return m.do_comando(lidos(comando, PASTAS[onde]), PASTAS[onde])


KIT_PROPRIO = [
    ("a cópia sem os ganchos barra", "kit.py", 'if disco.git(pasta, "config", "--get", "core.hooksPath") != ".githooks":',
     "if False:", lambda m: no_kit(m, "git commit -m x", "kit sem ganchos") is not None),
    ("o -n do commit pula o gancho", "kit.py", 'return MSG_N if sub == "commit" and "-n" in nomes else None', "return None",
     lambda m: no_kit(m, "git commit -n -m x") is not None),
    ("o --no-verify abreviado conta", "kit.py", 'any(len(n) >= 6 and "--no-verify".startswith(n) for n in nomes)',
     '"--no-verify" in nomes', lambda m: no_kit(m, "git commit --no-veri -m x") is not None),
    ("a letra que leva valor fecha o grupo curto", "kit.py",
     "if opcao in com_valor or letra in coladas:\n                    break",
     "if opcao in com_valor or letra in coladas:\n                    pass",
     lambda m: no_kit(m, "git commit -mn x") is None),
    ("o git que é só argumento não é comando", "kit.py", ' and (i == u.inicio or not u.lido)', "",
     lambda m: no_kit(m, "echo git push --no-verify") is None),
    ("o -C muda a pasta do git", "kit.py", 'if a[1] == "C":', "if False:",
     lambda m: no_kit(m, "git -C %s commit -m x" % PASTAS["kit sem ganchos"], "limpa") is not None),
    ("o gh api com GET só lê", "kit.py",
     'metodos[-1] in ("POST", "PUT", "PATCH", "DELETE") if metodos else any(nome in CAMPOS for nome, _ in pares)',
     "any(nome in CAMPOS for nome, _ in pares)",
     lambda m: no_kit(m, "gh api -X GET repos/o/r/contents/a.md -f ref=main") is None),
    ("o git config que só lê a chave passa", "kit.py",
     "return CHAVE in soltas and bool(GRAVA.intersection(args) or soltas[soltas.index(CHAVE) + 1:])", "return CHAVE in soltas",
     lambda m: no_kit(m, "git config --get prumo.termos") is None),
]


# O que a mensagem neutra não pode perder.
def na_neutra(m, comando, onde="neutra"):
    return m.do_comando(lidos(comando, PASTAS[onde]))


NEUTRAS = [
    ("só o projeto de mensagem neutra barra a marca", "neutra.py", 'return json.load(f)["git"]["mensagem"] == "neutra"',
     "return True", lambda m: na_neutra(m, 'git commit -m "feat: T-9"', "sem neutra") is None),
    ("o arquivo do -F é mensagem", "neutra.py", "elif opcao in ARQUIVO:", "elif False:",
     lambda m: na_neutra(m, "git commit -F marca.txt") is not None),
    ("na cópia do kit a marca passa", "neutra.py", " and not kit.copia_do_kit(dela)", "",
     lambda m: na_neutra(m, 'git commit -m "feat: T-9"', "kit neutro") is None),
]


def trocar_cada(provas):
    """(o que não passa no código inteiro, o que sobrevive à troca, o que não acha o trecho), como nomes."""
    ruins = [rotulo for rotulo, arquivo, _, _, prova in provas if not prova(compilado(arquivo))]
    vivas, velhas = [], []
    for rotulo, arquivo, trecho, troca, prova in provas:
        mutado = compilado(arquivo, trecho, troca)
        if mutado is None:
            velhas.append(rotulo)
        elif prova(mutado):
            vivas.append(rotulo)
    return ruins, vivas, velhas


def mutante(modulo, fonte, trecho, troca):
    """O julga do segredo com o trecho trocado no módulo (segredo, busca ou disco), compilado em memória e posto no lugar do
    original só durante a chamada. None se o trecho não aparece exatamente uma vez. O erro do mutante conta como quem barra."""
    if fonte.count(trecho) != 1:
        return None
    mutado = types.ModuleType(modulo + "_mutado")
    mutado.__file__ = os.path.join(PACOTE, modulo + ".py")
    exec(compile(fonte.replace(trecho, troca), modulo + "_mutado.py", "exec"), mutado.__dict__)
    lugares = {"segredo": [], "busca": [(segredo, "busca")], "disco": [(segredo, "disco"), (busca, "disco")]}[modulo]

    def julga(*args):
        antigos = [(onde, nome, getattr(onde, nome)) for onde, nome in lugares]
        for onde, nome, _ in antigos:
            setattr(onde, nome, mutado)
        try:
            return (mutado if modulo == "segredo" else segredo).julga(*args)
        except Exception as erro:
            return "quebrou: %r" % erro
        finally:
            for onde, nome, antigo in antigos:
                setattr(onde, nome, antigo)
    return julga


def veredito(comando, onde, tabelas, julga=segredo.julga):
    return julga(comando, PASTAS[onde], tabelas["programas"], tabelas["segredos"]) is not None


def ler_portao():
    """Os casos B e P do portão, na pasta limpa: (sentido, comando, 'arquivo:linha')."""
    achados = []
    for arquivo in sorted(glob.glob(os.path.join(CASOS, "*.txt"))):
        if os.path.basename(arquivo) in ("pecas.txt", "herdadas.txt"):  # pedem um projeto montado: guarda-pecas e guarda-herdadas
            continue
        achados += [(s, c, "%s:%d" % (os.path.basename(arquivo), linha))
                    for s, c, linha in portao.ler(arquivo) if s != "L"]
    return achados


def invalidas(fila, tabelas, julga=segredo.julga):
    """As sondas que não dão o veredito delas na tabela e no código inteiros: cada uma mataria qualquer mutação, de graça."""
    return [x for x in fila if veredito(x[1], x[2], tabelas, julga) != (x[0] == "B")]


def matar(tabelas, fila, julga=segredo.julga):
    """O primeiro caso da fila que a tabela dá por errado, ou None. A fila é (sentido, comando, pasta, rótulo)."""
    for i, (sentido, comando, onde, rotulo) in enumerate(fila):
        if veredito(comando, onde, tabelas, julga) != (sentido == "B"):
            fila.insert(0, fila.pop(i))             # o que matou vai à frente: a próxima mutação costuma morrer nele
            return rotulo
    return None


def aprova(vivas):
    """O critério do teste: nada sobrevive."""
    return not vivas


def recusada_pela_carga(tabelas):
    """A tabela da busca que a carga recusa por forma (alias que aponta para o que saiu, `sempre` desligado sem `abre`): a
    guarda nem sobe com ela. A lista esvaziada fica de fora: essa a carga também recusa, mas quem a prova é a sonda."""
    pasta = tempfile.mkdtemp(dir=RAIZ)
    for arquivo, chave in (("programas.json", "programas"), ("segredos.json", "segredos")):
        with open(os.path.join(pasta, arquivo), "w", encoding="utf-8") as f:
            json.dump(tabelas[chave], f)
    try:
        dados.carregar(pasta)
    except dados.ErroDados as erro:
        return "lista não vazia" not in str(erro)
    finally:
        shutil.rmtree(pasta, ignore_errors=True)
    return False


def rodar(tabelas, fila, do_intocavel, apenas=None):
    """Tira cada entrada, uma de cada vez, e devolve (mortas, sobreviventes), os dois como rótulos. A da busca ou do
    `intocavel` que deixa a tabela inválida morre pela carga, antes de a guarda julgar. A do `intocavel` roda a fila dela."""
    mortas, vivas = [], []
    for entrada in entradas(tabelas, apenas):
        copia, rotulo = sem(tabelas, entrada), nome(tabelas, entrada)
        recusada = entrada[1][0] in ("busca", "intocavel") and recusada_pela_carga(copia)
        dele = entrada[1][0] == "intocavel"
        da_fila, julga = (do_intocavel, julga_intocavel) if dele else (fila, segredo.julga)
        proprias = [x for x in da_fila if x[3] == "sonda de %s" % rotulo]     # quase sempre é ela que mata: vai na frente
        (mortas if recusada or matar(copia, proprias + da_fila, julga) else vivas).append(rotulo)
    return mortas, vivas


def rodar_codigo(tabelas, trocas, fontes, fila):
    """Troca cada trecho do código, um de cada vez, e devolve (mortas, sobreviventes, sem trecho), como nomes."""
    mortas, vivas, velhas = [], [], []
    for rotulo, modulo, trecho, troca, sonda in trocas:
        julga = mutante(modulo, fontes[modulo], trecho, troca)
        if julga is None:
            velhas.append(rotulo)
            continue
        propria = [(sonda[0], sonda[1], sonda[2], rotulo)] if sonda else []
        matou = matar(tabelas, propria + fila, julga)
        if sonda and matou != rotulo:                   # o trecho tem sonda: é ela que tem de matá-lo, e não só o portão
            vivas.append("%s (a sonda dele não o mata)" % rotulo)
        else:
            (mortas if matou else vivas).append(rotulo)
    return mortas, vivas, velhas


def lista(titulo, itens):
    return "".join("\n         %s: %s" % (titulo, x) for x in itens)


try:
    TABELAS = dict(zip(("programas", "segredos"), dados.carregar()))
    PORTAO = [(s, c, "limpa", r) for s, c, r in ler_portao()]
    SONDAS, INTOCAVEL = [], []
    for s, c, onde, e in sondas(TABELAS):
        (INTOCAVEL if e[1][0] == "intocavel" else SONDAS).append((s, c, onde, "sonda de %s" % nome(TABELAS, e)))
    conferir("o portão tem casos (%d)" % len(PORTAO), len(PORTAO) > 1000)

    # nenhuma sonda é descartada calada: a inválida reprova. Ela sai da fila para não matar de graça na conta que vem depois
    ruins = invalidas(SONDAS, TABELAS) + invalidas(INTOCAVEL, TABELAS, julga_intocavel)
    conferir("as sondas dão o veredito delas na tabela inteira (%d, %d inválidas)%s" % (
        len(SONDAS + INTOCAVEL), len(ruins), lista("inválida", ["%s %r, %s" % (s, c, r) for s, c, _, r in ruins])), not ruins)
    SONDAS = [x for x in SONDAS if x not in ruins]
    INTOCAVEL = [x for x in INTOCAVEL if x not in ruins]
    posta = ("B", "echo oi", "limpa", "sonda posta")
    conferir("a sonda posta de propósito, que não vale, é acusada", invalidas(SONDAS[:1] + [posta], TABELAS) == [posta])
    sem_sonda = [nome(TABELAS, e) for e in entradas(TABELAS) if e not in {x[3] for x in sondas(TABELAS)}]
    conferir("cada entrada tem sonda%s" % lista("sem sonda", sem_sonda), not sem_sonda)

    # a mutação: as sondas na frente, que são rápidas e matam quase tudo, e o portão atrás
    inicio = time.time()
    fila = SONDAS + PORTAO
    mortas, vivas = rodar(TABELAS, fila, INTOCAVEL)
    gasto = time.time() - inicio
    conferir("cada entrada tirada faz algum caso falhar: %d entradas, %d mortas, %d sobreviventes (%.1f s)%s" % (
        len(mortas) + len(vivas), len(mortas), len(vivas), gasto, lista("sobrevive", vivas)), aprova(vivas))
    escalares = [n for n in mortas if n.endswith(("[sempre]", "[soltos]"))]
    conferir("o booleano e o número entram na conta: %d mortos, com `rgrep` sempre e `ssh` soltos" % len(escalares),
             {"programas.busca.rgrep[sempre]", "programas.lancadores.ssh[soltos]"} <= set(escalares))

    # a mensagem de cada programa de busca ensina a exclusão que está nos dados
    sem_ensino = []
    for prog, regra in TABELAS["programas"]["busca"].items():
        propria = TABELAS["programas"]["busca"][regra] if isinstance(regra, str) else regra
        comando = "%s %s SENHA ." % (prog, propria.get("abre", [""])[0].replace("=", " "))
        if propria["exclusao"] not in (segredo.julga(comando, PASTAS["com"], *TABELAS.values()) or ""):
            sem_ensino.append("%s: %s" % (prog, propria["exclusao"]))
    conferir("a mensagem de cada programa de busca ensina a exclusão dele%s" % lista("não ensina", sem_ensino), not sem_ensino)

    # os trechos do código
    FONTES = {}
    for modulo in ("segredo", "busca", "disco"):
        with open(os.path.join(PACOTE, modulo + ".py"), encoding="utf-8") as f:
            FONTES[modulo] = f.read()
    proprias = [(s[0], s[1], s[2], n) for n, _, _, _, s in TROCAS if s]
    ruins = invalidas(proprias, TABELAS)
    conferir("as sondas dos trechos passam no código inteiro (%d)%s" % (
        len(proprias), lista("inválida", ["%s %r, %s" % (s, c, r) for s, c, _, r in ruins])), not ruins)
    mortas_cod, vivas_cod, velhas = rodar_codigo(TABELAS, [t for t in TROCAS if t[0] not in {x[3] for x in ruins}], FONTES, fila)
    conferir("cada trecho trocado faz algum caso falhar: %d trechos, %d mortos, %d sobreviventes, %d sem trecho%s%s" % (
        len(TROCAS), len(mortas_cod), len(vivas_cod), len(velhas), lista("sobrevive", vivas_cod),
        lista("trecho não aparece uma vez", velhas)), aprova(vivas_cod + velhas))
    conferir("os três módulos entram na conta: segredo, busca e disco",
             {t[1] for t in TROCAS if t[0] in mortas_cod} == {"segredo", "busca", "disco"})
    # o mutante que não muda o veredito sobrevive, e o trecho que não existe é acusado
    postas_cod = [("zz mensagem", "segredo", 'NAO_LI = "não', 'NAO_LI = "zz não', None),
                  ("zz trecho", "busca", "zz-nao-ha", "", None)]
    mortas_postas, vivas_postas, velhas = rodar_codigo(TABELAS, postas_cod, FONTES, fila)
    conferir("o mutante posto de propósito sobrevive e o trecho que não existe é acusado, e os dois reprovam",
             (mortas_postas, vivas_postas, velhas) == ([], ["zz mensagem"], ["zz trecho"])
             and not aprova(vivas_postas) and not aprova(velhas))

    # o prazo do guarda.py: o módulo compilado sem o trecho julga uma função lenta, e o veredito do prazo tem de sair
    conferir("o prazo é de 5 segundos", guarda_mutado().PRAZO == 5)
    reais = {prova: provar_prazo(guarda_mutado(), prova) for prova in PROVAS}
    conferir("as provas do prazo dão o veredito delas no guarda.py inteiro (%s)" % reais, reais == PROVAS)
    mortas_prazo, vivas_prazo, velhas_prazo = [], [], []
    for rotulo, trecho, troca, prova in PRAZOS:
        mutado = guarda_mutado(trecho, troca)
        if mutado is None:
            velhas_prazo.append(rotulo)
        else:
            (mortas_prazo if provar_prazo(mutado, prova) != PROVAS[prova] else vivas_prazo).append(rotulo)
    signal.signal(signal.SIGALRM, signal.SIG_DFL)
    conferir("cada trecho do prazo trocado faz a prova falhar: %d trechos, %d mortos, %d sobreviventes, %d sem trecho%s%s" % (
        len(PRAZOS), len(mortas_prazo), len(vivas_prazo), len(velhas_prazo), lista("sobrevive", vivas_prazo),
        lista("trecho não aparece uma vez", velhas_prazo)), aprova(vivas_prazo + velhas_prazo))
    conferir("o trecho do prazo que não existe é acusado", guarda_mutado("zz-nao-ha", "") is None)

    # o visiveis do usos.py
    reais = [mostra_mutado(TABELAS["programas"], c) for _, _, _, c, _ in VISIVEIS]
    conferir("as provas do visiveis dão o veredito delas no usos.py inteiro (%s)" % reais, reais == [v[4] for v in VISIVEIS])
    mortas_vis, vivas_vis, velhas_vis = [], [], []
    for rotulo, trecho, troca, comando, esperado in VISIVEIS:
        achado = mostra_mutado(TABELAS["programas"], comando, trecho, troca)
        if achado is None:
            velhas_vis.append(rotulo)
        else:
            (mortas_vis if achado != esperado else vivas_vis).append(rotulo)
    conferir("cada trecho do visiveis trocado faz a prova falhar: %d trechos, %d mortos, %d sobreviventes, %d sem trecho%s%s" % (
        len(VISIVEIS), len(mortas_vis), len(vivas_vis), len(velhas_vis), lista("sobrevive", vivas_vis),
        lista("trecho não aparece uma vez", velhas_vis)), aprova(vivas_vis + velhas_vis))

    # o destrutivo.py e o regras.py
    ruins, vivas_des, velhas_des = trocar_cada(DESTRUTIVOS)
    conferir("as provas do destrutivo passam no código inteiro%s" % lista("não passa", ruins), not ruins)
    conferir("cada trecho do destrutivo trocado faz a prova falhar: %d trechos, %d sobreviventes, %d sem trecho%s%s" % (
        len(DESTRUTIVOS), len(vivas_des), len(velhas_des), lista("sobrevive", vivas_des),
        lista("trecho não aparece uma vez", velhas_des)), aprova(vivas_des + velhas_des))

    # o pecas.py
    ruins, vivas_pec, velhas_pec = trocar_cada(PECAS)
    conferir("as provas das peças passam no código inteiro%s" % lista("não passa", ruins), not ruins)
    conferir("cada trecho das peças trocado faz a prova falhar: %d trechos, %d sobreviventes, %d sem trecho%s%s" % (
        len(PECAS), len(vivas_pec), len(velhas_pec), lista("sobrevive", vivas_pec),
        lista("trecho não aparece uma vez", velhas_pec)), aprova(vivas_pec + velhas_pec))
    # o lista.py, o intocavel.py, o kit.py e o neutra.py
    for de_quem, provas in (("da lista", LISTA), ("do intocavel", INTOCAVEIS), ("do kit", KIT_PROPRIO),
                            ("da neutra", NEUTRAS)):
        ruins, vivas_juiz, velhas_juiz = trocar_cada(provas)
        conferir("as provas %s passam no código inteiro%s" % (de_quem, lista("não passa", ruins)), not ruins)
        conferir("cada trecho %s trocado faz a prova falhar: %d trechos, %d sobreviventes, %d sem trecho%s%s" % (
            de_quem, len(provas), len(vivas_juiz), len(velhas_juiz), lista("sobrevive", vivas_juiz),
            lista("trecho não aparece uma vez", velhas_juiz)), aprova(vivas_juiz + velhas_juiz))

    # a sobrevivente posta de propósito: uma entrada que nenhum caso toca aparece na lista e faria o teste falhar
    postas = copy.deepcopy(TABELAS)
    postas["programas"]["so_texto"]["tudo"].append("zz-sem-caso")
    postas["segredos"]["objetos_de_codigo"].append("zzSemCaso")
    alvo = [e for e in entradas(postas) if valor_de(postas, e) in ("zz-sem-caso", "zzSemCaso")]
    mortas_postas, vivas_postas = rodar(postas, SONDAS + PORTAO, INTOCAVEL, apenas=alvo)
    conferir("a entrada posta de propósito, sem caso, aparece como sobrevivente: %s" % vivas_postas,
             sorted(vivas_postas) == sorted(["programas.so_texto.tudo[zz-sem-caso]",
                                            "segredos.objetos_de_codigo[zzSemCaso]"]) and not mortas_postas)
    conferir("a entrada posta de propósito reprova o teste (o critério da mutação recusa a sobrevivente)",
             not aprova(vivas_postas))
    # o contrário: a entrada que a sonda toca morre
    real = [e for e in entradas(TABELAS) if valor_de(TABELAS, e) == "echo" and e[1][:2] == ("so_texto", "tudo")]
    mortas_reais, vivas_reais = rodar(TABELAS, SONDAS + PORTAO, INTOCAVEL, apenas=real)
    conferir("a entrada com sonda (`echo` em so_texto.tudo) morre", len(mortas_reais) == 1 and not vivas_reais)
finally:
    shutil.rmtree(RAIZ, ignore_errors=True)

conferir("rodar o teste nao deixa __pycache__ no pacote",
         not [r for r, ds, _ in os.walk(PACOTE) if "__pycache__" in ds])

falhas = [n for n, ok in resultados if not ok]
for n, ok in resultados:
    print(("ok     " if ok else "FALHA  ") + n)
print("guarda-mutacao: %d caso(s), %d falha(s)" % (len(resultados), len(falhas)))
sys.exit(1 if falhas else 0)
