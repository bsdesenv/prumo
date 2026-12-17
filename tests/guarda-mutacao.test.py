#!/usr/bin/env python3
"""Harness da mutação da guarda: tira uma entrada das tabelas de dados/ de cada vez e confere que algum caso falha.

Uso:  python3 tests/guarda-mutacao.test.py   (de qualquer diretório)

A mutação é em memória: o teste carrega as duas tabelas (dados.carregar), copia, tira uma entrada da cópia e passa a cópia
ao segredo.julga, que aceita as tabelas como argumento. O arquivo do kit nunca é editado. Entrada é cada texto de cada
lista (`nomes`, `modelos`, `objetos_de_codigo`, `so_texto.*`, `padrao`, `lancadores`, `carrega.*`, `busca`, ...), e cada
programa de um mapa (`so_texto.opcoes`, `carrega.curtas`, `busca`, `lancadores`). O filtro de nome da busca recursiva
(`Regras.pode_citar`) sai dos mesmos dados, e a mutação tira a entrada do filtro e do `achados` de uma vez.

Os casos que têm de matar são os do portão (tests/guarda/casos/*.txt, na pasta limpa) e as sondas: um caso por entrada,
montado da própria entrada (`sudo echo .env` passa por causa do `sudo` em `lancadores`; `rg --hidden SENHA .` barra na
pasta com .env por causa do `--hidden` em `busca`). A sonda passa antes na tabela inteira, e a sonda que não passa reprova
o teste. Mutação sem caso que falhe é sobrevivente: a saída a lista, e ela reprova o teste, salvo a que está em
EQUIVALENTES com o motivo (mutante que não muda o que a guarda faz).
"""
import copy
import glob
import os
import shutil
import sys
import tempfile
import time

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
# Mutante equivalente: a entrada sai e a guarda faz o mesmo. Chave: o rótulo do `nome()`; valor: (o motivo, a entrada parceira
# que diz o mesmo, ou None quando a entrada não é lida por ninguém). Com parceira, o teste confere que tirar as duas juntas
# mata. Cada uma é um achado: dado redundante ou morto, que a sessão decide se tira.
EQUIVALENTES = {
    "programas.recebe_texto[type]": ("`type` está também em so_procura, que diz o mesmo ao leitor", "programas.so_procura[type]"),
    "programas.so_procura[type]": ("`type` está também em recebe_texto, que diz o mesmo ao leitor", "programas.recebe_texto[type]"),
    "programas.recebe_texto[which]": ("`which` está também em so_procura", "programas.so_procura[which]"),
    "programas.so_procura[which]": ("`which` está também em recebe_texto", "programas.recebe_texto[which]"),
    "programas.recebe_texto[whereis]": ("`whereis` está também em so_procura", "programas.so_procura[whereis]"),
    "programas.so_procura[whereis]": ("`whereis` está também em recebe_texto", "programas.recebe_texto[whereis]"),
    "programas.lancadores[pnpm exec]": ("`pnpm` e `exec` já são lançadores sem solto: dão o mesmo", "programas.lancadores[pnpm]"),
    "programas.lancadores[yarn exec]": ("`yarn` e `exec` já são lançadores sem solto: dão o mesmo", "programas.lancadores[yarn]"),
    "programas.so_olha.programas[[[]": ("o leitor consome `[[ ... ]]` como palavra reservada: o `[[` nunca chega ao usos", None),
    "programas.carrega.curtas[tree]": ("`tree` já só olha (so_olha.programas): `tree -I .env` passa sem a entrada",
                                       "programas.so_olha.programas[tree]"),
    "programas.carrega.curtas.tree[-I]": ("`tree` já só olha (so_olha.programas): `tree -I .env` passa sem a entrada",
                                          "programas.so_olha.programas[tree]"),
    "segredos.nomes[.env.*]": ("o `.env` já casa o `.env.local`, porque o ponto não é de nome: o `.env.*` não acrescenta",
                               "segredos.nomes[.env]"),
}

resultados = []
RAIZ = tempfile.mkdtemp(prefix="guarda-mutacao-")


def conferir(nome, condicao):
    resultados.append((nome, bool(condicao)))


def pasta(nome, *arquivos):
    raiz = os.path.join(RAIZ, nome)
    os.makedirs(raiz)
    for a in arquivos:
        alvo = os.path.join(raiz, a)
        os.makedirs(os.path.dirname(alvo), exist_ok=True)
        open(alvo, "w").close()
    return raiz


PASTAS = {"limpa": pasta("limpa", "README.md", ".env.example", "src/app.php", ".git/objects/ab/cd"),
          "com": pasta("com", ".env", "src/app.php")}


# ---- as entradas
def entradas(tabelas, apenas=None):
    """(tabela, caminho) de cada entrada: o índice de cada texto de lista e a chave de cada programa de um mapa."""
    achadas = []

    def anda(tabela, valor, caminho):
        if isinstance(valor, list):
            achadas.extend((tabela, caminho + (i,)) for i in range(len(valor)))
        elif isinstance(valor, dict):
            for chave, filho in valor.items():
                if caminho in MAPAS:
                    achadas.append((tabela, caminho + (chave,)))
                anda(tabela, filho, caminho + (chave,))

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


def achar(tabelas, rotulo):
    """A entrada de um rótulo do `nome()`, nas tabelas dadas."""
    return next(e for e in entradas(tabelas) if nome(tabelas, e) == rotulo)


def sem(tabelas, entrada):
    """Uma cópia das tabelas sem a entrada."""
    copia = copy.deepcopy(tabelas)
    alvo = copia[entrada[0]]
    for p in entrada[1][:-1]:
        alvo = alvo[p]
    del alvo[entrada[1][-1]]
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
        for i, x in enumerate(regra["com_valor"]):
            de("programas", ("lancadores", prog, "com_valor", i), "P", "%s%s %s alvo%s echo .env" % (antes, prog, x, alvos))
    for i, x in enumerate(p["roda_texto"]):
        de("programas", ("roda_texto", i), "P", "%s 'echo .env'" % x)
    for i, x in enumerate(p["shells"]):
        de("programas", ("shells", i), "P", "%s -c 'echo .env'" % x)
    # o programa de texto não abre o shell que vem nos argumentos: com ele fora da lista, o `echo .env` de dentro passa
    # (quem não é só_olha barra pelo texto citado) e o `cat .env` de dentro barra (quem é só_olha passa pelo programa)
    for lista in ("recebe_texto", "so_procura"):
        for i, x in enumerate(p[lista]):
            de("programas", (lista, i), "B", "%s sh -c 'echo .env'" % x)
            de("programas", (lista, i), "P", "%s sh -c 'cat .env'" % x, "%s sh -c .env" % x)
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
    for prog, lista in p["busca"].items():
        de("programas", ("busca", prog), "B", "%s %s SENHA ." % (prog, lista[0]), pasta="com")
        for i, x in enumerate(lista):
            de("programas", ("busca", prog, i), "B", "%s %s SENHA ." % (prog, x), pasta="com")
    return achadas


def veredito(comando, onde, tabelas):
    return segredo.julga(comando, PASTAS[onde], tabelas["programas"], tabelas["segredos"]) is not None


def ler_portao():
    """Os casos B e P do portão, na pasta limpa: (sentido, comando, 'arquivo:linha')."""
    achados = []
    for arquivo in sorted(glob.glob(os.path.join(CASOS, "*.txt"))):
        achados += [(s, c, "%s:%d" % (os.path.basename(arquivo), linha))
                    for s, c, linha in portao.ler(arquivo) if s != "L"]
    return achados


def matar(tabelas, fila):
    """O primeiro caso da fila que a tabela dá por errado, ou None. A fila é (sentido, comando, pasta, rótulo)."""
    for i, (sentido, comando, onde, rotulo) in enumerate(fila):
        if veredito(comando, onde, tabelas) != (sentido == "B"):
            fila.insert(0, fila.pop(i))             # o que matou vai à frente: a próxima mutação costuma morrer nele
            return rotulo
    return None


def rodar(tabelas, fila, apenas=None):
    """Tira cada entrada, uma de cada vez, e devolve (mortas, sobreviventes), os dois como rótulos."""
    mortas, vivas = [], []
    for entrada in entradas(tabelas, apenas):
        (mortas if matar(sem(tabelas, entrada), fila) else vivas).append(nome(tabelas, entrada))
    return mortas, vivas


try:
    TABELAS = dict(zip(("programas", "segredos"), dados.carregar()))
    PORTAO = [(s, c, "limpa", r) for s, c, r in ler_portao()]
    SONDAS = [(s, c, onde, "sonda de %s" % nome(TABELAS, e)) for s, c, onde, e in sondas(TABELAS)]
    conferir("o portão tem casos (%d)" % len(PORTAO), len(PORTAO) > 1000)

    # a sonda vale só se dá o veredito esperado na tabela inteira: a que não dá mataria qualquer mutação, de graça, e sai.
    # Algumas entradas têm duas sondas, de sentidos opostos, para formas diferentes de depender da entrada; só uma vale.
    TODAS = len(SONDAS)
    SONDAS = [x for x in SONDAS if veredito(x[1], x[2], TABELAS) == (x[0] == "B")]
    conferir("as sondas valem na tabela inteira (%d de %d)" % (len(SONDAS), TODAS), len(SONDAS) > TODAS // 2)

    # a mutação: as sondas na frente, que são rápidas e matam quase tudo, e o portão atrás
    inicio = time.time()
    fila = SONDAS + PORTAO
    mortas, vivas = rodar(TABELAS, fila)
    gasto = time.time() - inicio
    novas = [v for v in vivas if v not in EQUIVALENTES]
    velhas = [e for e in EQUIVALENTES if e not in vivas]
    conferir("cada entrada tirada faz algum caso falhar: %d entradas, %d mortas, %d equivalentes, %d sobreviventes (%.1f s)%s" % (
        len(mortas) + len(vivas), len(mortas), len(vivas) - len(novas), len(novas), gasto,
        "".join("\n         sobrevive: " + v for v in novas)), not novas)
    conferir("o mutante equivalente da lista está vivo de fato (%s)" % velhas, not velhas)
    # o equivalente só é equivalente porque a parceira diz o mesmo: tirados juntos, algum caso falha
    for rotulo, (_motivo, parceira) in sorted(EQUIVALENTES.items()):
        if parceira:
            conferir("tirar `%s` junto com `%s` faz algum caso falhar" % (rotulo, parceira),
                     matar(sem(sem(TABELAS, achar(TABELAS, rotulo)), achar(sem(TABELAS, achar(TABELAS, rotulo)), parceira)),
                           SONDAS + PORTAO))

    # a sobrevivente posta de propósito: uma entrada que nenhum caso toca aparece na lista e faria o teste falhar
    postas = copy.deepcopy(TABELAS)
    postas["programas"]["so_texto"]["tudo"].append("zz-sem-caso")
    postas["segredos"]["objetos_de_codigo"].append("zzSemCaso")
    alvo = [e for e in entradas(postas) if valor_de(postas, e) in ("zz-sem-caso", "zzSemCaso")]
    mortas_postas, vivas_postas = rodar(postas, SONDAS + PORTAO, apenas=alvo)
    conferir("a entrada posta de propósito, sem caso, aparece como sobrevivente: %s" % vivas_postas,
             sorted(vivas_postas) == sorted(["programas.so_texto.tudo[zz-sem-caso]",
                                            "segredos.objetos_de_codigo[zzSemCaso]"]) and not mortas_postas)
    conferir("a entrada posta de propósito reprova o teste (a lista de novas não fica vazia)",
             [v for v in vivas_postas if v not in EQUIVALENTES] == vivas_postas and vivas_postas)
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
