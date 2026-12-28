#!/usr/bin/env python3
"""Harness da busca recursiva da guarda (busca.py, disco.py e o prazo do guarda.py).

A regra é uma só: a busca que lê o oculto barra quando há segredo na pasta que ela anda e o filtro dela não o tira pelo
nome. Cada linha de tabela é `sentido árvore comando`: B barra, P passa e L passa por limite declarado em
docs/DOCUMENTACAO.md (se um dia barrar, o limite saiu e a doc muda). `<árvore>` num comando vira o caminho dela.
Cada `# título` abre uma seção da tabela, conferida numa linha.

Uso:  python3 tests/guarda-busca.test.py   (de qualquer diretório)
"""
import io, json, os, shutil, signal, subprocess, sys, tempfile, time  # noqa: E401

sys.dont_write_bytecode = True

PACOTE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pecas", "claude", "hooks", "guarda")
sys.path.insert(0, PACOTE)
import dados  # noqa: E402
import disco  # noqa: E402
import guarda  # noqa: E402
import segredo  # noqa: E402

PROGRAMAS, SEGREDOS = dados.carregar()
RAIZ = os.path.realpath(tempfile.mkdtemp(prefix="guarda-busca-"))     # o link do /tmp (macOS) dobraria as pastas do `cd`
NOMES = [n.replace("*", "x") for n in SEGREDOS["nomes"]] + ["x.env.local", "prod.env"]
# nome: arquivos (`link=>alvo` é um link, escrito como o ln -s o escreve)
ARVORES = {
    "limpa": ["README.md", "src/app.php", ".git/objects/ab/cd"], "com": [".env", "src/app.php"], "so-env": [".env"],
    "so-envrc": [".envrc"], "so-local": [".env.local"], "so-php": [".env.php", "f.php"], "fundo": ["backend/.env", "docs/README.md"],
    "aberto": ["a/.env", "f.php"], "dois": [".env", "prod.env", "src/app.php"], "no-git": [".git/.env", "f.php"],
    "valor": [".env", "sub/x.txt"], "md": [".env", "a.md"], "prod": ["prod.env", "a.md"], "d": ["d/.env"],
    "colchete": ["c[id]/.env"], "sessao": ["d/.env"], "sub-fundo": ["sub/.env", "sub/deeper/.env"], "alvo": [".env", "t.txt"],
    "link": ["f.php", "cfg=>../alvo/.env"], "link-pasta": ["f.php", "lk=>../alvo"], "nome-env": ["conf/x", ".env=>conf"],
    "sem-sub": ["leiame.md", "sub/x.txt"], "com-sub": [".env", "leiame.md", "sub/x.txt"], "so-sub": ["leiame.md", "sub/.env"],
    "cadeia": ["a/" * 16 + "x.txt"], "volta": ["a/lk=>../../volta-s/s/sub"], "volta-s": ["s/.env", "s/sub/x.txt"],
    "trinta-mil": ["d%d/f%d.php" % (d, f) for d in range(100) for f in range(300)],
}
ARVORES.update({"nome%d" % n: [x] for n, x in enumerate(NOMES)})
ARVORES.update({"modelo%d" % n: [".env." + m] for n, m in enumerate(SEGREDOS["modelos"])})
PASTA = {}
for nome, itens in ARVORES.items():
    PASTA[nome] = raiz = os.path.join(RAIZ, "p [v1]" if nome == "sessao" else nome)     # `sessao`: o colchete no nome da pasta
    for item in itens:
        alvo, _, destino = item.partition("=>")
        os.makedirs(os.path.dirname(os.path.join(raiz, alvo)), exist_ok=True)
        if destino:
            os.symlink(destino, os.path.join(raiz, alvo))
        else:
            open(os.path.join(raiz, alvo), "w").close()
PASTA["RAIZ"] = RAIZ                    # `<RAIZ>` num comando é a pasta que guarda todas as árvores
casos = []


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


def julga(texto, onde):
    return segredo.julga(texto, PASTA.get(onde, onde), PROGRAMAS, SEGREDOS)


def tabela(titulo, linhas):
    """Mostra só a linha que diverge e confere a seção numa linha."""
    erradas = []
    for linha in linhas.strip().splitlines():
        sentido, onde, comando = linha.split(None, 2)
        for nome, caminho in PASTA.items():
            comando = comando.replace("<%s>" % nome, caminho)
        motivo = julga(comando, onde)
        if (motivo is not None) != (sentido == "B"):
            erradas.append("%s %s %s -> %s" % (sentido, onde, comando, motivo or "passa"))
    for erro in erradas:
        print("  quer outro: %s" % erro)
    conferir("%s: %d errada(s)" % (titulo, len(erradas)), not erradas)


def secoes(texto):
    for bloco in ("\n" + texto).split("\n# ")[1:]:
        titulo, _, linhas = bloco.partition("\n")
        tabela(titulo, linhas)


def pares(titulo, formas):
    """Cada forma barra onde só há o segredo e passa onde não há."""
    tabela(titulo + ", com segredo", "\n".join("B so-env " + f for f in formas.strip().splitlines()))
    tabela(titulo + ", sem segredo", "\n".join("P limpa " + f for f in formas.strip().splitlines()))


pares("a opção que abre o oculto", r"""
grep -r K .
grep -R K .
grep --recursive K .
grep --dereference-recursive K .
grep --directories=recurse K
grep -d recurse K
egrep -r K
rgrep K
rg --hidden K
rg -. K
rg -uu K
rg --unrestricted --unrestricted K
rg --no-ignore K
rg -t all K
rg --type=all K
rg -t sh K
rg --type=sh K
rg --type-add 'e:*.php' -te K
ag -u K
ag --unrestricted K
ag --hidden K
git grep --no-index K
git grep --no-exclude-standard K
""")
pares("o -g do rg que alcança o segredo, sem a opção de oculto", r"""
rg -g '*' K
rg -g .env K
rg --iglob '.ENV' K
rg -g '{*,{a,b}}' K
rg -g '**/.env' K
""")
secoes(r"""
# o valor colado ao -g ou ao tipo que nomeia o segredo barra pela citação, até sem segredo na pasta
B limpa rg -g.env K
B limpa rg --type-add='e:*.{env,x}' --type=e K
# o que não lê o oculto passa, e o glob que alcança um nome fixo só barra na árvore que o tem
P so-env rg -u K
P so-env rg -g '*.php' K
P so-envrc rg -g '*.env' K
P so-env rg -g '*rc' K
P no-git rg --hidden SENHA
B so-envrc rg -g '*rc' K
B so-local rg -g '*.local' K
# a exclusão que tira o segredo pelo nome passa
P com grep -r SENHA --exclude=.env* .
P com rg --hidden SENHA -g '!.env*'
P com rg -uu SENHA -g '!**/.env'
P com ag -u SENHA --ignore .env
P dois grep -r SENHA --exclude=.env --exclude=*.env .
B dois grep -r SENHA --exclude=.env .
B com grep -r SENHA --exclude=.envrc .
# a pasta excluída poda a busca, e o arquivo excluído não
P fundo grep -r SENHA --exclude-dir=backend .
P fundo rg --hidden SENHA -g '!backend'
P fundo rg --hidden SENHA -g '!backend/'
P fundo ag -u SENHA --ignore backend
P aberto rg -g '*' -g '!a/' K
B com grep -r SENHA --exclude-dir=src .
B so-env rg --hidden -g '!.env/' K
B fundo grep -r SENHA --exclude=backend .
# a inclusão que alcança o segredo barra e vence a exclusão do mesmo nome, em qualquer ordem
B com grep -r SENHA --include=*.env .
B com grep -r SENHA --exclude=.env --include=.env .
B com grep -r K --include=*.php --include=*v .
B com grep -r K --include=*.{php,env} .
B com rg --hidden SENHA -g '*'
B com rg --hidden SENHA -g '.env' -g '!.env'
B com rg --hidden -g '!.env' -g '*' K
B com rg -g '!.env' -g '*' K
B com rg -g '!{.env,x}' -g '*' K
B com rg --iglob '!.ENV' -g '*' K
# a inclusão que não alcança o segredo passa
P com grep -r SENHA --include=*.php .
P com grep -r SENHA --include src .
P com rg --hidden SENHA -g '*.php' -g '!.env'
# o -g com caminho casa o caminho desde a raiz da busca, sem a barra do começo
B aberto rg -g 'a/.env' K
B aberto rg -g '/a/.env' K
B aberto rg -g 'b/*' K
# o pathspec do git grep casa o caminho, e o `:!` tira só o que casa
P so-env git grep --no-index K -- ':!.env'
P so-env git grep --no-index K -- ':!{.env,x}'
P aberto git grep --no-index K -- ':!*.env'
P aberto git grep --no-index K -- ':!a/.env'
P aberto git grep --no-index K -- '*.php'
B so-env git grep --no-index K -- *.{php,e*}
B aberto git grep --no-index K -- ':!.env'
B aberto git grep --no-index K -- ':!a'
B aberto git grep --no-index K -- '*' ':!a/.env'
B aberto git grep --no-index K -- '*.php' .
B sub-fundo cd sub && git grep --no-index K -- ':!.env'
# a pasta que a busca anda
P com grep -r SENHA src
B com grep -r SENHA .
B fundo grep -r SENHA backend
B limpa grep -r SENHA <fundo>
# o grep que só recebe caminho que não existe lê nada
P com grep -rn X nao-existe
P com cd src && grep -rn X nao-existe
P com grep -rf padroes nao-existe
B com grep -rn X
B com grep -r -C 2 SENHA
B com grep -rn X $NAO_EXISTE_NO_AMBIENTE
B com docker exec app grep -rn X nao-existe
B com rg --hidden SENHA nao-existe
# o valor de uma opção não é pasta
B valor grep -r -C sub SENHA
B valor grep -r --exclude-dir sub SENHA
B valor rg --hidden -t sub SENHA
P valor grep -r --include sub SENHA
# o curinga que o shell abre, relativo e absoluto, e a pasta com colchete
P md grep -r x *.md
P so-env grep -r x *
B prod grep -r x *
B limpa grep -r x <prod>/*
B d grep -r x [[:alpha:]]*
B colchete grep -r x c*
B sessao grep -r x *
""")
tabela("cada nome de segredo da lista barra", "\n".join("B nome%d grep -r K ." % n for n in range(len(NOMES))))
tabela("cada modelo livre passa", "\n".join("P modelo%d grep -r K ." % n for n in range(len(SEGREDOS["modelos"]))))
tabela("30 mil entradas sem segredo", "P trinta-mil grep -rn x . --include=*.php\nP trinta-mil rg --hidden K")
secoes(r"""
# limite: a guarda não segue link
L link rg -L --hidden K
L link-pasta grep -R K .
L nome-env grep -r K .
# limite: o `*` que o shell muda e o curinga que escreve o ponto
L md shopt -s dotglob; grep -r x *
L md GLOBIGNORE=x; grep -r x *
L md grep -r x [.]e*
# limite: o CDPATH faz o `cd alvo` abrir a pasta `alvo` da raiz, que a guarda não anda (ela anda só o caminho escrito)
L sem-sub export CDPATH=<RAIZ>; cd alvo && grep -r x .
# limite: a opção que muda a caixa do glob do rg
L so-env rg --glob-case-insensitive -g '.ENV' K
# limite: o que o rg, o ag e o git leem sem a linha dizer
L so-env rg K
L so-env ag K
L so-env git grep K
L so-env git grep --untracked K
L so-env RIPGREP_CONFIG_PATH=.ripgreprc rg K
L so-env rg -t zsh K
# limite: o segredo de sufixo livre, que o alcance (só os nomes fixos) não lê
L so-php rg -g '*.php' K
""")

# a mensagem diz qual segredo a busca alcançou e o que escrever em vez disso, e o que ela manda escrever resolve
for busca, quer, ponte in (("grep -r K .", "--exclude='*.env*'", ""), ("rgrep K", "--exclude='*.env*'", ""),
                           ("rg --hidden K", "-g '!*.env*'", ""), ("ag -u K", "--ignore '*.env*'", ""),
                           ("git grep --no-index K", "':!*.env*'", "-- ")):
    motivo = julga(busca, "dois") or ""
    conferir("a mensagem de `%s` diz o segredo e a exclusão, e ela resolve" % busca,
             PASTA["dois"] in motivo and "chega ao arquivo de segredo" in motivo and motivo.endswith("(%s)" % quer)
             and all(julga("%s %s%s" % (busca, ponte, quer), onde) is None for onde in ("dois", "fundo", "com")))

conferir("disco: as chaves abrem como no shell, simples e aninhadas, e a sem vírgula ou sem fechar fica como está",
         disco.formas("a{b,c}d") == ["abd", "acd"] and disco.formas(".e{n,}v") == [".env", ".ev"]
         and sorted(set(disco.formas("{a,{b,c}}"))) == ["a", "b", "c"]
         and disco.formas("{a}") == ["{a}"] and disco.formas("a{b,c") == ["a{b,c"])
conferir("disco: o byte nulo e a palavra maior que MAIOR_CAMINHO não são caminho",
         disco.caminhos("a\0b", "/x") == [] and disco.caminhos("a" * (disco.MAIOR_CAMINHO + 1), "/x") == [])
conferir("disco: o curinga com faixa invertida (`[6-5]`) não casa nada, também no Python 3.8",
         disco.caminhos("x[041226-5]", PASTA["com"]) == [])
LONGA = "x" * (disco.MAIOR_CAMINHO + 1)
os.environ["VAR_DA_BUSCA"], CASA = PASTA["com"], os.environ.get("HOME")
os.environ["HOME"] = PASTA["com"]
tabela("disco: o `~`, a variável e a palavra longa na busca", "B limpa grep -r K ~\nB limpa grep -r K $VAR_DA_BUSCA\n"
       "B com rg --hidden K %s\nP com grep -r K %s" % (LONGA, LONGA))
os.environ["HOME"] = PASTA["limpa"]
tabela("disco: o `~` de uma casa sem segredo passa", "P com grep -r K ~")
os.environ["HOME"] = CASA or ""

# ---- a pasta depois do `cd`: a de origem, que nunca sai (o leitor não diz se o `cd` rodou), e a de cada `cd` com caminho escrito
NAO_EXISTE = "cd nao1; cd nao2; cd nao3; cd nao4; cd nao5; cd nao6; "
os.environ["HOME"], os.environ["VAR_DO_CD"] = PASTA["limpa"], PASTA["alvo"]
secoes(r"""
# a pasta do `cd` soma à de origem: a busca sem operando, com `.` ou com curinga anda as duas, e `-P` e `--` não são o caminho
B sem-sub cd <alvo>; grep -r x .
B sem-sub cd <alvo> && grep -r x .
B sem-sub cd <alvo>; grep -r x
B sem-sub cd <alvo>*; grep -r x .
B sem-sub cd -P <alvo>; grep -r x .
B sem-sub cd -- <alvo>; grep -r x .
B sem-sub pushd <alvo> && grep -r x .
B sem-sub (cd <alvo>); grep -r x .
B sem-sub cd $VAR_DO_CD; grep -r x .
P sem-sub echo <alvo>; grep -r x .
# a origem nunca sai: o leitor não diz se o `cd` rodou
B com-sub cd sub && grep -r x .
B com-sub (cd sub); grep -r x .
B com-sub cd nao-existe; grep -r x .
B com-sub cd <alvo>; grep -r x .
# o operando vale em cada pasta possível: o arquivo não é pasta em nenhuma, e a busca não anda nada
P com-sub cd <com-sub>; grep -rn x leiame.md
P com-sub cd sub; grep -rn x ../leiame.md
P sem-sub cd <alvo>; grep -rn x leiame.md
P sem-sub cd $VAR_DO_CD; grep -rn x leiame.md
B sem-sub cd <alvo>; grep -rn x <alvo>
B sem-sub cd sub; grep -rn x <alvo>
# o `cd` que falha não soma nada, nem acumulado
P sem-sub cd nao-existe; grep -r x .
P sem-sub cd leiame.md; grep -r x .
# o `pathspec` do git grep casa o caminho a partir da pasta do `cd`
P sem-sub cd <alvo>; git grep --no-index K -- ':!.env'
B sem-sub cd <alvo>; git grep --no-index K -- ':!x'
B sem-sub cd <alvo>; git grep --no-index K
# o lançador anda as mesmas pastas: o local (`sudo`, `timeout`) roda na do shell, e o remoto, numa que a guarda não vê
B sem-sub cd <alvo>; sudo grep -r x .
B sem-sub cd <alvo>; env grep -r x .
B sem-sub cd <alvo>; timeout 5 grep -r x .
B sem-sub cd <alvo>; docker exec app grep -r x .
B com-sub cd sub; docker exec app grep -r x .
B sem-sub cd -; sudo grep -r x .
B sem-sub cd -; timeout 5 grep -r x .
P sem-sub cd -; sudo grep -r x <limpa>
P sem-sub sudo grep -r x leiame.md
# o `cd -P` e o `set -P` seguem o link no `..`, e o texto o tira: a pasta vale as duas leituras
B sem-sub cd -P <volta>/a/lk/..; grep -r x .
B sem-sub cd <volta>/a/lk/..; grep -r x .
B sem-sub cd <volta>/a/lk; grep -r x ..
P sem-sub cd <volta>/a; grep -r x .
# a pasta que a guarda não sabe barra a busca recursiva que não escreve o caminho inteiro
B sem-sub cd - && grep -r x .
B sem-sub popd; grep -r x .
B sem-sub pushd; grep -r x .
B sem-sub pushd +1; grep -r x .
B sem-sub cd "$SEM_VALOR_NO_AMBIENTE" && grep -r x .
B sem-sub cd $(echo x); grep -r x .
B sem-sub cd - && rg --hidden K
B sem-sub cd -; grep -r x src
B sem-sub cd -; grep -rn x leiame.md
B sem-sub cd -; grep -r x <alvo>
B sem-sub cd -; grep -r x <limpa> src
B sem-sub cd -; grep -r x <limpa> $SEM_VALOR_NO_AMBIENTE
P sem-sub cd -; grep -r x <limpa>
P sem-sub cd -; rg --hidden K <limpa>
P sem-sub cd -; grep -r x /nao-existe
B sem-sub cd -; grep -rn x
# a pasta desconhecida não volta a ser conhecida por um `cd` depois dela
B sem-sub cd -; cd <limpa>; grep -r x .
# a busca que não é recursiva não anda pasta nenhuma
P sem-sub cd -; grep x leiame.md
""" + "\n".join((
    "B cadeia %s grep -r x ." % ("cd a; " * 16),
    "P cadeia %s grep -r x ." % ("cd a; " * 15),
    "P sem-sub %s grep -r x ." % NAO_EXISTE,
    "P sem-sub %s grep -r x ." % ("cd .; " * 6),
    "B sem-sub %s cd <alvo>; grep -r x ." % NAO_EXISTE)))
os.environ["HOME"] = PASTA["so-sub"]
secoes(r"""
# `cd` sozinho e `~` valem o HOME
B sem-sub cd; grep -r x .
B sem-sub cd ~; grep -r x .
B sem-sub cd ~/sub; grep -r x .
B sem-sub pushd ~/sub; grep -r x .
P com-sub cd; grep -rn x leiame.md
P sem-sub cd ~/nao-existe; grep -r x .
""")
os.environ["HOME"] = CASA or ""


def termina(codigo, limite=20):
    """O Python, sem a guarda por perto, roda `codigo` e termina dentro do limite: a explosão não termina."""
    try:
        r = subprocess.run([sys.executable, "-I", "-B", "-c", "import sys\nsys.path.insert(0, sys.argv[1])\n" + codigo, PACOTE],
                           capture_output=True, encoding="utf-8", timeout=limite)
    except subprocess.TimeoutExpired:
        return "não terminou em %d s" % limite
    return r.stderr if r.returncode else None


conferir("disco: acima de ALTERNATIVAS a palavra para no teto, e a busca com milhares de chaves termina",
         termina("import dados, disco, segredo, usos\np, s = dados.carregar()\n"
                 "for w in ('x' + '{a,b}' * 2000, '{' + 'a,' * 20000 + 'a}' + 'x' * 20000, 'f' + '{a,b}' * 12):\n"
                 "    assert 0 < len(disco.formas(w)) <= usos.ALTERNATIVAS, len(disco.formas(w))\n"
                 "segredo.julga('grep -r K --include=' + '{a,b}' * 2000, '.', p, s)\n") is None)

# ---- o PRAZO: a pasta que passa dele não se confere, e o que não se confere barra
BUSCA = "grep -r SENHA ."


def com_prazo(passo):
    """`passo()` com o PRAZO de 0,2 s e o scandir que nunca devolve, a pasta que passa de qualquer prazo."""
    antes = (guarda.PRAZO, os.scandir)
    guarda.PRAZO, os.scandir = 0.2, lambda *_: time.sleep(10)
    try:
        return passo()
    finally:
        guarda.PRAZO, os.scandir = antes


def hook():
    entrada = json.dumps({"tool_name": "Bash", "tool_input": {"command": BUSCA}, "cwd": PASTA["com"]})
    padrao = sys.stdin, sys.stderr
    sys.stdin, sys.stderr = io.StringIO(entrada), io.StringIO()
    try:
        return guarda.hook(), sys.stderr.getvalue()
    finally:
        sys.stdin, sys.stderr = padrao


def sem_alarme():
    return signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)


conferir("PRAZO: julgar devolve DEMOROU, e o alarme fica desligado",
         com_prazo(lambda: guarda.julgar("Bash", {"command": BUSCA}, PASTA["com"])[1]) == guarda.DEMOROU and sem_alarme())
saiu, mensagem = com_prazo(hook)
conferir("PRAZO: o hook sai 2 e diz que não deu para conferir, e o alarme fica desligado",
         saiu == 2 and "não deu para conferir" in mensagem and BUSCA in mensagem and sem_alarme())
real = guarda.PassouDoPrazo
guarda.PassouDoPrazo = type("EngoleOSError", (OSError,), {})
try:
    engolido = com_prazo(lambda: guarda.julgar("Bash", {"command": BUSCA}, PASTA["com"])[1])
finally:
    guarda.PassouDoPrazo = real
conferir("PRAZO: quem engole o sinal (o os.walk, com o PassouDoPrazo como OSError) não faz a busca passar",
         engolido == guarda.DEMOROU and sem_alarme())

shutil.rmtree(RAIZ, ignore_errors=True)
conferir("rodar o teste nao deixa __pycache__ no pacote", not [r for r, ds, _ in os.walk(PACOTE) if "__pycache__" in ds])
falhas = [n for n, ok in casos if not ok]
for n, ok in casos:
    print(("ok     " if ok else "FALHA  ") + n)
print("guarda-busca: %d caso(s), %d falha(s)" % (len(casos), len(falhas)))
sys.exit(1 if falhas else 0)
