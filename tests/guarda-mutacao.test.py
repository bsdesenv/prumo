#!/usr/bin/env python3
"""Harness da mutação da guarda: tira de cada vez uma entrada das tabelas de dados/ e uma exceção do código do segredo, e
confere que algum caso falha.

Uso:  python3 tests/guarda-mutacao.test.py   (de qualquer diretório)

A mutação é em memória: o teste carrega as duas tabelas (dados.carregar), copia, tira uma entrada da cópia e passa a cópia
ao segredo.julga, que aceita as tabelas como argumento. O arquivo do kit nunca é editado. Entrada é cada texto de cada
lista (`nomes`, `modelos`, `objetos_de_codigo`, `so_texto.*`, `padrao`, `lancadores`, `carrega.*`, `busca`, ...), e cada
programa de um mapa (`so_texto.opcoes`, `carrega.curtas`, `busca`, `lancadores`). Fora de lista, entrada é o booleano ligado
e o número maior que zero (`busca.*.sempre`, `lancadores.*.soltos`), que a mutação desliga e zera. O filtro de nome da busca
recursiva (`Regras.pode_citar`) sai dos mesmos dados, e a mutação tira a entrada do filtro e do `achados` de uma vez.

A exceção do código (EXCECOES) é um trecho do segredo.py que perdoa uma citação: o campo de código, o `\\.env` de regex, o
caminho firme. O mutante é o módulo compilado em memória sem o trecho. O trecho que não aparece exatamente uma vez reprova: o
código mudou, e o mutante tem de acompanhar.

Os casos que têm de matar são os do portão (tests/guarda/casos/*.txt, na pasta limpa) e as sondas: um caso por entrada,
montado da própria entrada (`sudo echo .env` passa por causa do `sudo` em `lancadores`; `rg --hidden SENHA .` barra na
pasta com .env por causa do `--hidden` em `busca`). A sonda dá antes o veredito dela na tabela inteira e no código inteiro, e
a que não dá reprova o teste, com o comando na saída: nenhuma é descartada. Mutação sem caso que falhe é sobrevivente: a
saída a lista, e ela reprova o teste. Não há lista de sobreviventes aceitos: o que não muda o que a guarda faz sai dos dados
ou do código, ou ganha a sonda ou o caso que o mate.
"""
import copy
import glob
import os
import shutil
import sys
import tempfile
import time
import types

sys.dont_write_bytecode = True

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACOTE = os.path.join(KIT, "pecas", "claude", "hooks", "guarda")
CASOS = os.path.join(KIT, "tests", "guarda", "casos")
sys.path.insert(0, PACOTE)
import casos as portao  # noqa: E402
import dados  # noqa: E402
import segredo  # noqa: E402

# Os mapas cujas chaves são nomes de programa: tirar a chave tira o programa inteiro.
MAPAS = {("so_texto", "opcoes"), ("carrega", "curtas"), ("busca",), ("lancadores",)}

resultados = []
RAIZ = tempfile.mkdtemp(prefix="guarda-mutacao-")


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
pasta("alvo", ".env")
PASTAS["link"] = pasta("link", "f.php")
os.symlink(os.path.join(RAIZ, "alvo", ".env"), os.path.join(PASTAS["link"], "cfg"))
# as das exceções do código: o segredo numa subpasta, dentro do .git, e um link para ele numa pasta oculta
PASTAS["fundo"] = pasta("fundo", "backend/.env")
PASTAS["no git"] = pasta("no-git", ".git/.env")
PASTAS["oculta"] = pasta("oculta", ".o/f.txt")
os.symlink(os.path.join(RAIZ, "alvo", ".env"), os.path.join(PASTAS["oculta"], ".o", "so-oculto"))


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
    for prog, regra in p["busca"].items():
        de("programas", ("busca", prog), "B", "%s %s SENHA ." % (prog, regra.get("abre", [""])[0].replace("=", " ")),
           pasta="com")
        if regra.get("sempre"):
            de("programas", ("busca", prog, "sempre"), "B", "%s SENHA ." % prog, pasta="com")
        for i, x in enumerate(regra.get("abre", ())):
            de("programas", ("busca", prog, "abre", i), "B", "%s %s SENHA ." % (prog, x.replace("=", " ")), pasta="com")
        for i, x in enumerate(regra.get("segue", ())):
            de("programas", ("busca", prog, "segue", i), "B", "%s %s SENHA ." % (prog, x), pasta="link")
        for i, x in enumerate(regra.get("tipos", ())):
            de("programas", ("busca", prog, "tipos", i), "B", "%s -t %s SENHA ." % (prog, x.split(":")[0]), pasta="com")
    return achadas


# ---- as exceções do código
# (nome, trecho do segredo.py, o que fica no lugar, sonda). Tirar a exceção deixa o juiz mais duro, e um caso P tem de falhar.
# A sonda (comando que passa, pasta) é da exceção que pede disco: o portão roda na pasta limpa.
EXCECOES = [
    ("campo de código", 'self.campo.sub("", EXCLUI.sub("", texto))', 'EXCLUI.sub("", texto)', None),
    ("pathspec que exclui não cita", 'self.campo.sub("", EXCLUI.sub("", texto))', 'self.campo.sub("", texto)', None),
    ("`\\.env` de regex não cita", r'''r"(?<![\w.\\!)\]^])(?:"''', r'''r"(?<![\w.!)\]^])(?:"''', None),
    ("nome de campo sem arquivo", "abre_arquivo or not fraca or (pasta", "True or (pasta", None),
    ("curinga sem ponto não alcança o oculto", 'return ultima.startswith(".") and any(', "return any(", None),
    ("curinga do caminho não pega o oculto", '(e.name.startswith(".") and not parte.startswith("."))', "False",
     ("cat */so-oculto", "oculta")),
    ("GLOB_EXCLUIDO", "excluido = GLOB_EXCLUIDO.match(p)", "excluido = None", None),
    ("o carregado não é citação", "if i not in carregadas and toca(p, abre, pasta)", "if toca(p, abre, pasta)", None),
    ("quem só olha passa", 'conferidas = [] if _so_olha(uso, programas["so_olha"]) else uso.conferidas()',
     "conferidas = uso.conferidas()", None),
    ("find sem ação só olha", 'return not set(so_olha["find"]).intersection(ps)', "return False", None),
    ("git rm --cached só olha", ' or (sub == "rm" and "--cached" in ps)', "", None),
    ("git log sem patch só olha", 'sub == "log" and not any(PATCH.fullmatch(p) for p in ps)', "False", None),
    ("programa de texto que só procura",
     "if achados and (CHAMA.search(texto) or any(ANTES_DO_NOME.search(texto[:m.start()]) for m in achados)):",
     "if achados:", None),
    ("caminho firme", "return alvos + [pasta] if entregue else (alvos or ([] if firmes else [pasta]))",
     "return alvos + [pasta] if entregue else (alvos or [pasta])",
     ("grep -rn X nao-existe", "com")),
    ("pulo do .git", "if citado or e.name == VCS or not le(", "if citado or not le(", ("grep -r SENHA .", "no git")),
    ("link não vale atrás de lançador nem depois de cd", "neste_disco = not (mudou or uso.inicio)", "neste_disco = True",
     ("sudo cat cfg", "link")),
    ("a busca pelo link não entra no oculto", 'if so_link and e.name.startswith("."):', "if False:", ("rg -L K", "oculta")),
    ("--exclude-dir poda a pasta", "return not _excluido(nome, relativo, pastas)", "return True",
     ("grep -r SENHA --exclude-dir=backend .", "fundo")),
    ("--exclude tira o arquivo", "else not _excluido(nome, relativo, arquivos)", "else True",
     ("grep -r SENHA --exclude=.env* .", "com")),
    ("--include estreita", "if incluidos else", "if False else", ("grep -r SENHA --include=*.php .", "com")),
    ("-g '!GLOB' do rg tira", "return entra and not any(g.casa(nome, relativo, eh_pasta) for g in exclusoes)", "return entra",
     ("rg --hidden SENHA -g '!.env'", "com")),
    ("-g GLOB do rg estreita", "entra = eh_pasta or not inclusoes or any(", "entra = True or any(",
     ("rg --hidden SENHA -g '*.php'", "com")),
    (":! do git grep tira", "tira = [] if solto else [", "tira = [] if True else [", ("git grep --no-index K -- ':!.env'", "com")),
    ("pathspec com curinga estreita o git grep", "eh_pasta or not so or any(", "True or any(",
     ("git grep --no-index K -- '*.php'", "com")),
]


def mutante(fonte, trecho, troca):
    """O julga do segredo.py sem o trecho, compilado em memória, ou None se o trecho não aparece exatamente uma vez."""
    if fonte.count(trecho) != 1:
        return None
    modulo = types.ModuleType("segredo_mutado")
    exec(compile(fonte.replace(trecho, troca), "segredo_mutado.py", "exec"), modulo.__dict__)
    return modulo.julga


def veredito(comando, onde, tabelas, julga=segredo.julga):
    return julga(comando, PASTAS[onde], tabelas["programas"], tabelas["segredos"]) is not None


def ler_portao():
    """Os casos B e P do portão, na pasta limpa: (sentido, comando, 'arquivo:linha')."""
    achados = []
    for arquivo in sorted(glob.glob(os.path.join(CASOS, "*.txt"))):
        achados += [(s, c, "%s:%d" % (os.path.basename(arquivo), linha))
                    for s, c, linha in portao.ler(arquivo) if s != "L"]
    return achados


def invalidas(fila, tabelas):
    """As sondas que não dão o veredito delas na tabela e no código inteiros: cada uma mataria qualquer mutação, de graça."""
    return [x for x in fila if veredito(x[1], x[2], tabelas) != (x[0] == "B")]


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


def rodar(tabelas, fila, apenas=None):
    """Tira cada entrada, uma de cada vez, e devolve (mortas, sobreviventes), os dois como rótulos."""
    mortas, vivas = [], []
    for entrada in entradas(tabelas, apenas):
        (mortas if matar(sem(tabelas, entrada), fila) else vivas).append(nome(tabelas, entrada))
    return mortas, vivas


def rodar_codigo(tabelas, excecoes, fonte, fila):
    """Tira cada exceção do código, uma de cada vez, e devolve (mortas, sobreviventes, sem trecho), como nomes."""
    mortas, vivas, velhas = [], [], []
    for rotulo, trecho, troca, sonda in excecoes:
        julga = mutante(fonte, trecho, troca)
        if julga is None:
            velhas.append(rotulo)
            continue
        propria = [("P",) + sonda + (rotulo,)] if sonda else []
        (mortas if matar(tabelas, propria + fila, julga) else vivas).append(rotulo)
    return mortas, vivas, velhas


def lista(titulo, itens):
    return "".join("\n         %s: %s" % (titulo, x) for x in itens)


try:
    TABELAS = dict(zip(("programas", "segredos"), dados.carregar()))
    PORTAO = [(s, c, "limpa", r) for s, c, r in ler_portao()]
    SONDAS = [(s, c, onde, "sonda de %s" % nome(TABELAS, e)) for s, c, onde, e in sondas(TABELAS)]
    conferir("o portão tem casos (%d)" % len(PORTAO), len(PORTAO) > 1000)

    # nenhuma sonda é descartada calada: a inválida reprova. Ela sai da fila para não matar de graça na conta que vem depois
    ruins = invalidas(SONDAS, TABELAS)
    conferir("as sondas dão o veredito delas na tabela inteira (%d, %d inválidas)%s" % (
        len(SONDAS), len(ruins), lista("inválida", ["%s %r, %s" % (s, c, r) for s, c, _, r in ruins])), not ruins)
    SONDAS = [x for x in SONDAS if x not in ruins]
    posta = ("B", "echo oi", "limpa", "sonda posta")
    conferir("a sonda posta de propósito, que não vale, é acusada", invalidas(SONDAS[:1] + [posta], TABELAS) == [posta])
    sem_sonda = [nome(TABELAS, e) for e in entradas(TABELAS) if e not in {x[3] for x in sondas(TABELAS)}]
    conferir("cada entrada tem sonda%s" % lista("sem sonda", sem_sonda), not sem_sonda)

    # a mutação: as sondas na frente, que são rápidas e matam quase tudo, e o portão atrás
    inicio = time.time()
    fila = SONDAS + PORTAO
    mortas, vivas = rodar(TABELAS, fila)
    gasto = time.time() - inicio
    conferir("cada entrada tirada faz algum caso falhar: %d entradas, %d mortas, %d sobreviventes (%.1f s)%s" % (
        len(mortas) + len(vivas), len(mortas), len(vivas), gasto, lista("sobrevive", vivas)), aprova(vivas))
    escalares = [n for n in mortas if n.endswith(("[sempre]", "[soltos]"))]
    conferir("o booleano e o número entram na conta: %d mortos, com `rgrep` sempre e `ssh` soltos" % len(escalares),
             {"programas.busca.rgrep[sempre]", "programas.lancadores.ssh[soltos]"} <= set(escalares))

    # as exceções do código
    with open(os.path.join(PACOTE, "segredo.py"), encoding="utf-8") as f:
        FONTE = f.read()
    proprias = [("P",) + s + (n,) for n, _, _, s in EXCECOES if s]
    ruins = invalidas(proprias, TABELAS)
    conferir("as sondas das exceções passam no código inteiro (%d)%s" % (
        len(proprias), lista("inválida", ["%r, %s" % (c, r) for _, c, _, r in ruins])), not ruins)
    mortas_cod, vivas_cod, velhas = rodar_codigo(TABELAS, [e for e in EXCECOES if e[0] not in {x[3] for x in ruins}], FONTE, fila)
    conferir("cada exceção tirada faz algum caso falhar: %d exceções, %d mortas, %d sobreviventes, %d sem trecho%s%s" % (
        len(EXCECOES), len(mortas_cod), len(vivas_cod), len(velhas), lista("sobrevive", vivas_cod),
        lista("trecho não aparece uma vez", velhas)), aprova(vivas_cod + velhas))
    # o mutante que não muda o veredito sobrevive, e o trecho que não existe é acusado
    postas_cod = [("zz mensagem", 'NAO_LI = "não', 'NAO_LI = "zz não', None), ("zz trecho", "zz-nao-ha", "", None)]
    mortas_postas, vivas_postas, velhas = rodar_codigo(TABELAS, postas_cod, FONTE, fila)
    conferir("o mutante posto de propósito sobrevive e o trecho que não existe é acusado, e os dois reprovam",
             (mortas_postas, vivas_postas, velhas) == ([], ["zz mensagem"], ["zz trecho"])
             and not aprova(vivas_postas) and not aprova(velhas))

    # a sobrevivente posta de propósito: uma entrada que nenhum caso toca aparece na lista e faria o teste falhar
    postas = copy.deepcopy(TABELAS)
    postas["programas"]["so_texto"]["tudo"].append("zz-sem-caso")
    postas["segredos"]["objetos_de_codigo"].append("zzSemCaso")
    alvo = [e for e in entradas(postas) if valor_de(postas, e) in ("zz-sem-caso", "zzSemCaso")]
    mortas_postas, vivas_postas = rodar(postas, SONDAS + PORTAO, apenas=alvo)
    conferir("a entrada posta de propósito, sem caso, aparece como sobrevivente: %s" % vivas_postas,
             sorted(vivas_postas) == sorted(["programas.so_texto.tudo[zz-sem-caso]",
                                            "segredos.objetos_de_codigo[zzSemCaso]"]) and not mortas_postas)
    conferir("a entrada posta de propósito reprova o teste (o critério da mutação recusa a sobrevivente)",
             not aprova(vivas_postas))
    # o contrário: a entrada que a sonda toca morre
    real = [e for e in entradas(TABELAS) if valor_de(TABELAS, e) == "echo" and e[1][:2] == ("so_texto", "tudo")]
    mortas_reais, vivas_reais = rodar(TABELAS, SONDAS + PORTAO, apenas=real)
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
