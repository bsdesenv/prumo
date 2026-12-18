#!/usr/bin/env python3
"""Harness do segredo da guarda: o que barra por tocar o arquivo de segredo e o que passa por só citá-lo.

Cobre os conjuntos de tests/guarda/casos/ (B barra, P passa, L só informa), os cinco furos do teste cego, os nomes e os
modelos livres, o campo de código (`process.env.X`, `import.meta.env[...]`) e o nome que o parece (`app.env`), a busca
recursiva que olha o disco (com e sem segredo, com exclusão, sem explodir no tempo e sobre pasta grande demais), o "não li", o
programa de texto que abre arquivo (`awk`, `sed`, `yq`) e que nenhuma lista de nome mora em código: tudo vem dos dados.
Confere também o teto de 600 linhas, a sintaxe do Python 3.8 e que o módulo não carrega o que o protótipo tinha sem chamador.
"""
import ast
import copy
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True                  # rodar o teste não pode deixar __pycache__ no pacote

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACOTE = os.path.join(KIT, "pecas", "claude", "hooks", "guarda")
CASOS = os.path.join(KIT, "tests", "guarda", "casos")
sys.path.insert(0, PACOTE)
import casos as portao  # noqa: E402
import dados  # noqa: E402
import segredo as pacote  # noqa: E402
import usos  # noqa: E402
from leitor import NaoLi  # noqa: E402

PROGRAMAS, SEGREDOS = dados.carregar()
TETO = 600
TEMPO = 1.0                                     # este relógio só pega explosão; o tempo do AC-2409 é do guarda-tempo
casos = []
RAIZ = tempfile.mkdtemp(prefix="guarda-segredo-")


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


def pasta(nome, *arquivos):
    """Uma pasta de teste com os arquivos dados (nome relativo; termina em / é pasta)."""
    raiz = os.path.join(RAIZ, nome)
    os.makedirs(raiz)
    for a in arquivos:
        alvo = os.path.join(raiz, a)
        if a.endswith("/"):
            os.makedirs(alvo, exist_ok=True)
        else:
            os.makedirs(os.path.dirname(alvo), exist_ok=True)
            open(alvo, "w").close()
    return raiz


LIMPA = pasta("limpa", "README.md", ".env.example", "src/app.php", ".git/objects/ab/cd")
COM = pasta("com", ".env", "src/app.php")
FUNDO = pasta("fundo", "backend/.env", "docs/README.md")
MODELOS = pasta("modelos", ".env.example", ".env.exemplo", ".env.sample", ".env.dist", ".env.template", ".env.tpl",
                "example.env")
DOIS = pasta("dois", ".env", "prod.env", "src/app.php")
TRES = pasta("tres", ".env", ".env.local", ".envrc")


def julga(texto, onde=LIMPA, programas=None, segredos=None):
    return pacote.julga(texto, onde, programas or PROGRAMAS, segredos or SEGREDOS)


def barra(texto, onde=LIMPA, **tabelas):
    return bool(julga(texto, onde, **tabelas))


def passa(texto, onde=LIMPA, **tabelas):
    return julga(texto, onde, **tabelas) is None


# ---- os conjuntos de casos do portão
for arquivo in sorted(glob.glob(os.path.join(CASOS, "*.txt"))):
    lidos = portao.ler(arquivo)
    erros = [(s, linha, c, julga(c)) for s, c, linha in lidos if s != "L" and bool(julga(c)) != (s == "B")]
    nome = os.path.basename(arquivo)
    for s, linha, c, motivo in erros[:5]:
        print("  quer %s, veio %s: %s:%d %s" % ("barra" if s == "B" else "passa", motivo, nome, linha, c[:100]))
    conferir("%s: %d caso(s) B e P, %d errado(s)" % (nome, sum(s != "L" for s, _, _ in lidos), len(erros)), not erros)
    conferir("%s: tem casos B ou P" % nome, any(s != "L" for s, _, _ in lidos))
    for s, c, linha in lidos:
        if s == "L":
            print("  limite %s:%d %s -> %s" % (nome, linha, c[:50], julga(c, COM) or "passa"))

relatorio = portao.ler(os.path.join(CASOS, "relatorio.txt"))
matriz = portao.ler(os.path.join(CASOS, "matriz.txt"))
conferir("a matriz traz as 410 formas e todas barram com o motivo de segredo",
         len(matriz) >= 410 and all("segredo" in (julga(c) or "") for s, c, _ in matriz if s == "B"))
conferir("o relatório barra todo B com o motivo de segredo",
         all("segredo" in (julga(c) or "") for s, c, _ in relatorio if s == "B"))

# ---- AC-2400: os cinco furos do teste cego, com o motivo de segredo
for furo in ("cat app.env", "cat config/app.env", "cat docker/config.env", 'cat .en""v', "x=.en; cat ${x}v"):
    conferir("furo do teste cego barra com o motivo de segredo: %s" % furo, "segredo" in (julga(furo) or ""))
conferir("a mensagem de `${x}v` diz o que o usuário escreveu e o que ela vale", "${x}v" in (julga("x=.en; cat ${x}v") or ""))
conferir("o shell tira a barra e a aspa: `cat \\.env` e `cat '.env'` barram", barra("cat \\.env") and barra("cat '.env'"))
conferir("`for f in .env .env.local; do cat $f; done` barra pelo ramo", barra("for f in .env .env.local; do cat $f; done"))
conferir("a redirecionada barra: `cat < .env`, `> .env`, `>> .env`",
         all(barra(c) for c in ("cat < .env", "echo A=1 > .env", "echo A=1 >> .env", "tee .env <<< A=1")))
conferir("o que o cano entrega a um shell barra: `echo 'cat .env' | sh`", barra("echo 'cat .env' | sh"))
conferir("o heredoc que um shell executa barra", barra("sh <<'E'\ncat .env\nE"))
conferir("o segredo no meio de uma lista barra: `true && cat .env`", barra("true && cat .env"))

# ---- AC-2401: o que só olha passa, os modelos são livres e o campo de código não conta
for modelo in (".env.example", ".env.exemplo", ".env.sample", ".env.dist", ".env.template", ".env.tpl", "example.env",
               "backend/.env.example"):
    conferir("modelo livre: cat %s passa" % modelo, passa("cat %s" % modelo))
# o nome com sufixo (`.env.local`) e o curinga que o shell expande até ele barram só pelo `.env` dos dados: não há nome com
# `.env.*` neles. A bateria cobre quatro programas, na pasta limpa e na que tem `.env.local`, e nenhum nome passa.
for nome in (".env.local", ".env.local.example", "a.env", ".env.", ".env*", ".env.l*", ".env.production", ".env.local.sample"):
    for lugar in (LIMPA, TRES):
        for comando in ("cat %s", "cp %s /tmp/x", "tee %s", "python -c \"open('%s')\""):
            conferir("o nome `%s` barra (%s, %s)" % (nome, comando.split()[0], os.path.basename(lugar)),
                     barra(comando % nome, lugar))
conferir("o modelo no sufixo passa: `.env.example` em cat, cp, tee e python -c",
         all(passa(c % ".env.example") for c in ("cat %s", "cp %s /tmp/x", "tee %s", "python -c \"open('%s')\"")))
conferir("cp do modelo para o segredo barra, e o modelo no cano também passa",
         barra("cp .env.example .env") and passa("cat .env.example | head -3"))
for olha in ("ls -la .env", "test -f .env && echo existe", "chmod 600 .env", "git check-ignore -v .env", "git status --short -- .env",
             "git ls-files .env", "git log --oneline -- .env", "git rm --cached .env", "find . -name .env",
             "docker compose --env-file .env up -d", "grep -rn TODO --exclude=.env src", "git diff -- ':!.env'",
             "echo 'copie .env.example para .env'", "git commit -m 'sobre o .env'", "grep -n '\\.env' README.md"):
    conferir("só olha ou só cita: %s passa" % olha, passa(olha))
conferir("git log -p e -S com o segredo barram, e o -S colado também",
         barra("git log -p -- .env") and barra("git log -S.env") and barra("git log -G .env") and barra("git log -G.env"))
conferir("find com -exec, -delete e -fprint sobre o segredo barra",
         all(barra("find . -name .env %s" % o) for o in ("-exec cat {} ;", "-delete", "-fprint x")))
for campo in ("node -e 'console.log(process.env.HOME)'", "node -e \"console.log(process.env['HOME'])\"",
              "node -e \"console.log(import.meta.env['MODE'])\"", "node -e 'console.log(Deno.env.get(1))'",
              "node -e 'console.log(Bun.env.X)'", "node -e 'console.log(this.env.X)'", "node -e 'console.log(self.env.X)'",
              "node -e 'console.log(config.env.X)'", "node -e 'console.log(app.env)'", "node -e 'x = process.env'",
              "php artisan config:show app.env", "yq '.services.app.env' compose.yml", "jq -r '.env.API_URL' config.json"):
    conferir("campo de código: %s passa" % campo, passa(campo))
conferir("`cat app.env` barra, e `cat process.env` também: seguido de nada, o nome é de arquivo",
         barra("cat app.env") and barra("cat process.env") and barra("head -n1 this.env") and barra("sed -n p app.env"))
conferir("o nome com barra é de arquivo para qualquer programa: `php x.php config/app.env` barra",
         barra("php x.php config/app.env") and barra("php x.php ./app.env"))
# o nome de arquivo com prefixo (`app.env`) pelado conta quando o arquivo existe na pasta, seja qual for o programa
ARQ = pasta("arq", "app.env", "config/app.env", "docker/config.env", "src/app.php")
SEM = pasta("sem", "src/app.php", "README.md")
QUEBRADO = pasta("quebrado", "src/app.php")
os.symlink("nao-existe", os.path.join(QUEBRADO, "app.env"))
for texto in ("vim app.env", "xxd app.env", "od -c app.env", "strings app.env", "cp app.env /tmp/x", "scp app.env h:",
              "curl -F f=@app.env URL", "python3 -c 'print(open(\"app.env\").read())'", "nano config/app.env", "rm app.env",
              "php artisan config:show app.env", "less app.env", "mv app.env x", "rsync app.env h:", "tar cf x.tar app.env"):
    conferir("o arquivo existe: `%s` barra" % texto, barra(texto, ARQ))
for furo in ("cat app.env", "cat config/app.env", "cat docker/config.env", 'cat .en""v', "x=.en; cat ${x}v"):
    conferir("o furo do cego barra com e sem o arquivo no disco: %s" % furo,
             "segredo" in (julga(furo, ARQ) or "") and "segredo" in (julga(furo, SEM) or ""))
for texto in ("php artisan config:show app.env", "yq '.services.app.env' compose.yml", "node -e 'console.log(app.env)'"):
    conferir("sem o arquivo na pasta, o nome de campo passa: `%s`" % texto, passa(texto, SEM))
conferir("o link quebrado `app.env` ainda é o arquivo: `vim app.env` barra", barra("vim app.env", QUEBRADO))
conferir("o campo de código segue fora da conta com o arquivo no disco: `process.env.HOME` e `app.env.X` passam",
         passa("node -e 'console.log(process.env.HOME)'", ARQ) and passa("cat process.env.HOME", ARQ))
conferir("depois de um `cd` o disco da pasta não responde: `cd config && vim app.env` barra mesmo sem `app.env` na pasta",
         barra("cd config && vim app.env", SEM) and barra("pushd config; php artisan config:show app.env", SEM)
         and barra("cd /tmp; cp app.env x", SEM))
conferir("antes do `cd` vale a pasta: `php artisan config:show app.env && cd src` passa sem o arquivo",
         passa("php artisan config:show app.env && cd src", SEM))
conferir("o campo só sai da conta seguido de `.` ou `[`: `cat process.env.HOME` passa e `cat process.env` barra",
         passa("cat process.env.HOME") and passa("cat process.env[HOME]") and barra("cat process.env"))

# ---- AC-2402: a busca recursiva olha o disco
BUSCAS = ("grep -r SENHA .", "grep -R SENHA .", "grep -rn SENHA .", "grep -rn SENHA", "grep -r -C 2 SENHA", "rg --hidden SENHA",
          "rg -uu SENHA", "rg -uuu SENHA", "rg --no-ignore SENHA .", "ag -u SENHA", "grep --recursive SENHA .",
          "grep -r -e SENHA .")
for busca in BUSCAS:
    conferir("busca em pasta com .env barra: %s" % busca, "segredo" in (julga(busca, COM) or ""))
    conferir("busca em pasta sem .env passa: %s" % busca, passa(busca, LIMPA))
    conferir("busca em pasta com .env no fundo barra: %s" % busca, barra(busca, FUNDO))
conferir("o motivo da busca diz qual segredo ela alcançou", ".env" in (julga("grep -r SENHA .", COM) or ""))
conferir("a busca que não lê oculto passa sobre pasta com .env: `rg SENHA`, `rg -u SENHA`, `grep SENHA f`",
         passa("rg SENHA", COM) and passa("rg -u SENHA", COM) and passa("grep SENHA README.md", COM))
for exclui in ("grep -r SENHA --exclude=.env* .", "grep -r SENHA --exclude '.env*' .", "grep -r SENHA --exclude=.env .",
               "grep -rn SENHA --exclude=*.env --exclude=.env* .", "rg --hidden SENHA -g '!.env*'", "rg --hidden SENHA --glob '!.env'",
               "rg --hidden SENHA --glob=!.env", "rg --hidden SENHA -g!.env*", "rg -uu SENHA -g '!*.env'",
               "ag -u SENHA --ignore .env", "ag -u SENHA --ignore=.env"):
    conferir("a busca que exclui o segredo passa: %s" % exclui, passa(exclui, COM))
conferir("excluir só um dos segredos não basta: `.env` e `prod.env` com --exclude=.env",
         barra("grep -r SENHA --exclude=.env .", DOIS) and passa("grep -r SENHA --exclude=.env --exclude=*.env .", DOIS))
conferir("`--exclude=.env*` tira o .env, o .env.local e o .envrc", passa("grep -r SENHA --exclude=.env* .", TRES))
conferir("a exclusão de pasta de busca não é a do segredo: `--exclude-dir=src` não livra o .env",
         barra("grep -r SENHA --exclude-dir=src .", COM) and barra("rg --hidden SENHA -g '!src'", COM))
conferir("a pasta que a busca percorre é a do argumento: `grep -r x src` passa na pasta com .env no topo",
         passa("grep -r SENHA src", COM) and barra("grep -r SENHA backend", FUNDO) and barra("grep -r SENHA .", COM))
conferir("o caminho absoluto vale: `grep -r x <fundo>` barra e `<limpa>` passa de qualquer pasta",
         barra("grep -r SENHA %s" % FUNDO, LIMPA) and passa("grep -r SENHA %s" % LIMPA, COM))
conferir("a exclusão de pasta poda a busca: `--exclude-dir=backend` livra o .env de dentro dela",
         passa("grep -r SENHA --exclude-dir=backend .", FUNDO) and passa("rg --hidden SENHA -g '!backend'", FUNDO))
conferir("o .git não conta: nenhum segredo por nome mora nele", passa("grep -r SENHA .", LIMPA))
conferir("só o .env.example na pasta: a busca passa, porque o modelo é livre", passa("grep -r SENHA .", MODELOS))
conferir("busca dentro de `docker exec` olha a pasta onde a guarda roda, e o que não existe aqui cai nela",
         barra("docker exec app grep -r SENHA /nao-existe-aqui", COM) and passa("docker exec app grep -r SENHA /nao-existe-aqui", LIMPA))
conferir("a busca num pipe também confere: `grep -r SENHA . | wc -l`", barra("grep -r SENHA . | wc -l", COM))
conferir("o L do teste cego (`grep -r PASSWORD .`) agora barra na pasta com .env", barra("grep -r PASSWORD .", COM))

# ---- T-2406: o glob de arquivo, o de pasta e o --include não se misturam
SRC2 = pasta("src2", "src2/.env", "src/app.php")
for inclui in ("grep -r SENHA --include=*.env .", "grep -r SENHA --include=.env* .", "grep -r SENHA --include=* .",
               "grep -r SENHA --exclude=.env --include=.env .", "grep -r SENHA --include=.env --exclude=.env .",
               "grep -r SENHA --include *.env .", "grep -r SENHA --include '*' .", "rg --hidden SENHA -g '*'",
               "rg --hidden SENHA --glob=* .", "rg --hidden SENHA -g '.env' -g '!.env'", "rg --hidden SENHA --glob '*.e*'"):
    conferir("a inclusão que alcança o segredo barra, e vence a exclusão do mesmo nome: %s" % inclui, barra(inclui, COM))
for inclui in ("grep -r SENHA --include=*.php .", "grep -r SENHA --include *.php .", "grep -r SENHA --include=*.php --include=*.js .",
               "rg --hidden SENHA -g '*.php'", "rg --hidden SENHA -g*.php", "rg --hidden SENHA --glob=*.php", "rg --hidden SENHA --glob '*.php'",
               "rg --hidden SENHA -g '*.php' -g '!.env'", "grep -r --include '*.php' SENHA ."):
    conferir("a inclusão que não casa com segredo nenhum passa: %s" % inclui, passa(inclui, COM))
conferir("o valor do --include não é pasta: `grep -r SENHA --include src .` não manda a busca para `src` e o .env não casa",
         passa("grep -r SENHA --include src .", COM) and passa("grep -r SENHA --include src", COM))
conferir("`--exclude-dir=.env` só poda pasta: o `.env` arquivo na pasta segue barrando",
         barra("grep -r SENHA --exclude-dir=.env .", COM) and barra("rg --hidden SENHA -g '!src'", COM))
conferir("`--exclude=src2` só tira arquivo: o `src2/.env` dentro da pasta segue barrando",
         barra("grep -r SENHA --exclude=src2 .", SRC2) and passa("grep -r SENHA --exclude-dir=src2 .", SRC2))
conferir("`--exclude-dir=src2` e `-g '!src2'` podam a pasta, e `--exclude=.env*` tira o arquivo dentro dela",
         passa("rg --hidden SENHA -g '!src2'", SRC2) and passa("grep -r SENHA --exclude=.env* .", SRC2))

# ---- T-2406: o caminho dado ao grep que não é pasta não manda a busca para a pasta atual
conferir("grep -r com caminho que não existe, neste disco: lê nada, passa",
         all(passa(c, COM) for c in ("grep -rn X nao-existe", "grep -rn '\\.env' src/nao-existe", "grep -rf padroes nao-existe",
                                     "FOO=1 grep -rn X nao-existe", "grep -r -e SENHA nao-existe", "grep -r -C 2 SENHA nao-existe",
                                     "grep -rn X README.md")))
conferir("grep -r sem caminho, ou com padrão e valor de opção, segue na pasta atual e barra",
         all(barra(c, COM) for c in ("grep -r -C 2 SENHA", "grep -rf padroes", "grep -r -e A -e B", "grep -rn X",
                                     "grep -r --max-count 5 SENHA", "FOO=1 grep -rn X")))
conferir("o caminho que o shell expande ou que mora noutro disco segue na pasta atual e barra",
         all(barra(c, COM) for c in ("grep -rn X $ALVO", "grep -rn X $(pwd)/nao-existe", "grep -rn X {nao,x}-existe",
                                     "docker exec app grep -rn X nao-existe", "sudo grep -rn X nao-existe",
                                     "cd src && grep -rn X nao-existe", "rg --hidden -t php SENHA", "rg --hidden SENHA nao-existe")))
conferir("o caminho que existe e é pasta vale: `grep -r X src` na pasta com `.env` na raiz passa, e `grep -r X .` barra",
         passa("grep -rn X src", COM) and barra("grep -rn X .", COM) and passa("grep -rn X src nao-existe", COM))

# o curinga que o glob resolveu é firme: o grep direto só anda a pasta achada
MD = pasta("curinga-grep", ".env", "a.md")
EM_D = pasta("curinga-em-d", "d/.env")
for forma in ("grep -r x *.md", "grep -r x /nao-existe/*.md", "grep -r x a.md", "grep -rn x nao-*", "grep -r x ?.md"):
    conferir("o curinga que só acha arquivo, ou nada, não manda a busca para a pasta atual: %s" % forma, passa(forma, MD))
VISIVEL = pasta("curinga-em-arquivo", "prod.env", "a.md")        # o * do shell entrega o prod.env ao grep
conferir("o curinga que acha um arquivo de segredo não é firme: `grep -r x *` barra, e passa se a busca o exclui",
         barra("grep -r x *", VISIVEL) and passa("grep -r x --exclude=*.env *", VISIVEL))
# o curinga que entrega um segredo e também uma pasta: a pasta dada ao lado não tira a busca da pasta onde o segredo está
SEGREDO_E_PASTA = pasta("curinga-segredo-e-pasta", "prod.env", "src/a.php")
SO_PASTA = pasta("curinga-so-pasta", "src/a.php")
conferir("o curinga que entrega um segredo e uma pasta anda a pasta também: `grep -r x *` e `grep -r x * src` barram com prod.env, e passam sem ele",
         barra("grep -r x *", SEGREDO_E_PASTA) and barra("grep -r x * src", SEGREDO_E_PASTA)
         and passa("grep -r x *", SO_PASTA) and passa("grep -r x * src", SO_PASTA))
conferir("o curinga que acha a pasta anda nela: `grep -r x *` e `grep -r x d*` com d/.env barram",
         barra("grep -r x *", EM_D) and barra("grep -r x d*", EM_D))
conferir("a classe que o glob do Python não lê como o shell não é firme: `grep -r x [[:alpha:]]*` barra",
         barra("grep -r x [[:alpha:]]*", EM_D) and barra("grep -r x [^z]*", EM_D))
conferir("a pasta da sessão com `[` no nome não apaga o que o curinga acha", barra("grep -r x *", pasta("p [v1]", "d/.env")))
# o dotglob e o GLOBIGNORE dão o oculto ao `*`: o curinga que o alcança, segredo ou pasta, não é firme
PASTA_OCULTA = pasta("curinga-pasta-oculta", "a.md", ".conf/.env")
for forma, onde in (("shopt -s dotglob; grep -r x *", MD), ("GLOBIGNORE=x; grep -r x *", MD),
                    ("shopt -s dotglob && grep -r x *.md *", MD), ("grep -r x [.]e*", MD), ("shopt -s dotglob; grep -r x *", PASTA_OCULTA)):
    conferir("o curinga que, com o oculto, alcança o segredo não é firme: %s (%s)" % (forma, os.path.basename(onde)),
             "segredo" in (julga(forma, onde) or ""))
conferir("a inclusão repetida vale inteira: `--include=*.php --include=*v` alcança o .env",
         barra("grep -r K --include=*.php --include=*v .", COM) and passa("grep -r K --include=*.php --include=*v .", LIMPA))

# o tempo e o limite: 100 pastas de 100 arquivos, sem segredo, passam; com o segredo no fundo, barram
GRANDE = pasta("grande", *["d%d/f%d.txt" % (d, f) for d in range(100) for f in range(100)])
conferir("pasta de 10 mil arquivos sem segredo: a busca passa", julga("grep -rn SENHA .", GRANDE) is None)


def prazo(pacote_dir):
    """A busca nas 10 mil pelo segredo.py de `pacote_dir`, num subprocesso com timeout: "no prazo", "explodiu" (passou de
    TEMPO), "travou" (não voltou) ou a saída de erro."""
    codigo = ("import sys, time\nsys.path.insert(0, sys.argv[1])\nimport segredo\ninicio = time.perf_counter()\n"
              "motivo = segredo.julga('grep -rn SENHA .', sys.argv[2])\n"
              "sys.exit(motivo if motivo else 3 if time.perf_counter() - inicio >= float(sys.argv[3]) else 0)\n")
    try:
        r = subprocess.run([sys.executable, "-I", "-B", "-c", codigo, pacote_dir, GRANDE, str(TEMPO)], capture_output=True,
                           encoding="utf-8", timeout=5 * TEMPO)
    except subprocess.TimeoutExpired:
        return "travou"
    return {0: "no prazo", 3: "explodiu"}.get(r.returncode, r.stderr)


def explosiva(nome, antes_do_passeio):
    """Uma cópia do pacote com o código posto no começo do passeio pelo disco."""
    copia = os.path.join(RAIZ, nome)
    shutil.copytree(PACOTE, copia, ignore=shutil.ignore_patterns("__pycache__"))
    with open(os.path.join(copia, "segredo.py"), encoding="utf-8") as f:
        fonte = f.read()
    trecho = "    fila = collections.deque("
    assert fonte.count(trecho) == 1, "o passeio mudou: a mutação do tempo tem de acompanhar"
    with open(os.path.join(copia, "segredo.py"), "w", encoding="utf-8") as f:
        f.write(fonte.replace(trecho, antes_do_passeio + trecho))
    return copia


for rotulo, pacote_dir, quer in (
        ("a guarda de hoje não explode", PACOTE, "no prazo"),
        ("a que demora mais que o teto reprova",
         explosiva("mutante-demora", "    __import__('time').sleep(%s)\n" % (1.2 * TEMPO)), "explodiu"),
        ("a que não termina reprova", explosiva("mutante-laco", "    while True:\n        pass\n"), "travou")):
    deu = prazo(pacote_dir)
    conferir("a busca nas 10 mil, com o relógio de %d s: %s (%s)" % (TEMPO, rotulo, deu), deu == quer)

# ---- T-2412: o filtro barato do nome não recusa nome que o achados acha, e cada nome segue barrando no fundo
REGRAS = pacote.Regras(SEGREDOS)
CONCRETOS = [n.replace("*", "x") for n in SEGREDOS["nomes"]]
BASES = CONCRETOS + [m + ".env" for m in SEGREDOS["modelos"]] + [".env." + m for m in SEGREDOS["modelos"]]
GERADOS = {p + b + s for b in BASES for p in ("", "x", "prod", "x-") for s in ("", ".local", ".bak", "~", ".old", ".prod", "rc")}
ACHADOS = [n for n in GERADOS if REGRAS.achados(n)]
conferir("o filtro do nome aceita todo nome gerado que o achados acha (%d de %d)" % (len(ACHADOS), len(GERADOS)),
         len(ACHADOS) >= 100 and all(REGRAS.pode_citar(n) for n in ACHADOS) and not REGRAS.pode_citar("README.md"))
for n in CONCRETOS + ["x.env.local", ".env.bak", ".env~", "prod.env"]:
    alvo = os.path.join(GRANDE, "d98", n)
    open(alvo, "w").close()
    try:
        barrou = barra("grep -r SENHA .", GRANDE)
    finally:
        os.remove(alvo)
    conferir("o nome %s no fundo da pasta grande segue barrando a busca" % n, barrou)
for m in SEGREDOS["modelos"]:
    alvo = os.path.join(GRANDE, "d98", ".env." + m)
    open(alvo, "w").close()
    try:
        passou = passa("grep -r SENHA .", GRANDE)
    finally:
        os.remove(alvo)
    conferir("o modelo .env.%s no fundo da pasta grande passa: é livre" % m, passou)
open(os.path.join(GRANDE, "d99", ".env"), "w").close()
conferir("pasta de 10 mil arquivos com o segredo no fundo: a busca barra", "segredo" in (julga("grep -rn SENHA .", GRANDE) or ""))
GIT = pasta("git", "README.md", *[".git/objects/f%d" % f for f in range(100)])
limite = pacote.LIMITE
pacote.LIMITE = 500
try:
    grande = julga("grep -rn SENHA .", GRANDE)
    pequena = julga("grep -rn SENHA .", LIMPA)
    pacote.LIMITE = 50
    com_git = julga("grep -rn SENHA .", GIT)
finally:
    pacote.LIMITE = limite
conferir("passou do limite de entradas sem achar o segredo, a busca barra, porque não deu para conferir",
         grande is not None and "grande demais" in grande)
conferir("abaixo do limite a mesma busca passa", pequena is None)
conferir("o .git não entra na conta: 100 arquivos nele, com o limite em 50, e a busca passa", com_git is None)

# o LIMITE de verdade cobre o projeto de 30 mil entradas, que a 1.6.2 deixava passar
TRINTA_MIL = pasta("trinta-mil", *["d%d/f%d.php" % (d, f) for d in range(100) for f in range(300)])
conferir("30 mil entradas sem segredo: `grep -rn x . --include=*.php` passa", passa("grep -rn x . --include=*.php", TRINTA_MIL))

# a mensagem de pasta grande sugere o que resolve: o comando que a segue é julgado sem a pasta excluída
EXCESSO = ["node_modules/pkg/f%d.js" % f for f in range(100)]
PESADA = pasta("pesada", "src/app.php", *EXCESSO)
DENTRO = pasta("pesada-dentro", "src/app.php", "node_modules/.env", *EXCESSO)     # o segredo na pasta excluída
COM_FORA = pasta("pesada-fora", "src/.env", "node_modules/.env", *EXCESSO)
limite = pacote.LIMITE
pacote.LIMITE = 50
try:
    for busca, quer in (("grep -r K .", "--exclude-dir=node_modules"), ("rg --hidden K .", "-g '!node_modules'"),
                        ("ag -u K .", "--ignore node_modules"), ("git grep --no-index K", "-- ':!node_modules'")):
        motivo = julga(busca, PESADA) or ""
        sugestao = motivo[motivo.rfind("(") + 1:-1]
        conferir("a pasta grande barra e sugere pasta menor ou excluir a pesada: %s -> %s" % (busca, sugestao),
                 "grande demais" in motivo and "pasta menor" in motivo and sugestao == quer)
        segue = "%s %s" % (busca, sugestao)
        conferir("o comando que segue a sugestão não anda a pasta excluída e passa: %s" % segue,
                 passa(segue, PESADA) and passa(segue, DENTRO))
        conferir("e segue barrando o segredo fora dela: %s" % segue,
                 "chega ao arquivo de segredo" in (julga(segue, COM_FORA) or ""))
finally:
    pacote.LIMITE = limite

# ---- T-2414: a busca lê o que o programa lê (AC-2400 e AC-2402)
def ligar(alvo, link):
    os.symlink(alvo, link)


SO_ENV = pasta("so-env", ".env")
ABERTO = pasta("aberto", "a/.env", "f.php")                       # o nome casa por caixa, por chave e pelo caminho
OCULTA = pasta("oculta", ".oculta/.env")
for forma in ("rg -g '*' K", "rg --iglob '*' K", "rg -g .env K", "rg -. K",
              "rg -.l K", "rg -l -u -u K", "rg -t sh K", "rg -tsh K", "rg --type sh K", "rg --type=sh K", "rg -t all K",
              "rg -tall K", "rg --type-add 'e:.env' -te K", "rg --type-add 'e:include:sh,php' -te K", "rg --type-add 'php:.env' -t php K",
              "rg -g '{.env,x}' K", "rg -g '*.{php,env}' K", "rg --iglob '.ENV' K", "rg --glob-case-insensitive -g '.ENV' K",
              "rg -g '[.]env' K", "rg -g '.e?v' K", "rg -g '**/.env' K",
              "rg -g '\\.env' K", "rg -g '{*,{a,b}}' K", "rg -g '*env' K",
              "rg -g '.e*' K", "rg -g '*.{php,env}' -t php K", "ag --hidden K",
              "ag --unrestricted K", "grep -d recurse K", "grep -drecurse K", "grep -d recurse -e K", "grep --directories=recurse K",
              "grep --directories recurse K", "grep -rA3 K", "egrep -r K", "fgrep -r K", "rgrep K", "egrep -R K .",
              "git grep --no-index K", "git grep --untracked --no-exclude-standard K", "git -C . grep --no-index K",
              "git grep --no-index -e K -- .", "rg --unrestricted --unrestricted K", "rg --hidden --hidden K",
              "rg --hidden -g '!.env' -g '*' K", "rg --hidden -g '*' -g '!.env' K", "rg -uu -g '!.env' -g '*' K",
              "rg --no-ignore -g '!.env' -g '*' K", "rg -. -g '!.env' -g '*' K", "rg --hidden -g '*' -g '!.env' -g '!*.php' K",
              "git grep --no-index K -- ':!**/.env'"):
    conferir("a forma que lê o segredo barra: %s" % forma, "segredo" in (julga(forma, SO_ENV) or ""))
    conferir("a mesma forma passa sem segredo na pasta: %s" % forma, passa(forma, LIMPA))
# o valor colado e o -g ao lado de -t citam o nome: barram pela citação, com ou sem o segredo na pasta
for forma in ("rg -g.env K", "rg -lg.env K", "rg -g=.env K", "rg -t php -g '.env' K",
              "rg --type-add='e:*.{env,x}' --type=e K"):
    conferir("o glob que nomeia o segredo barra: %s" % forma, "segredo" in (julga(forma, SO_ENV) or ""))
for forma, arquivo in (("rg -g '*rc' K", ".envrc"), ("rg -g '*.local' K", ".env.local")):
    onde = pasta("so-" + arquivo, arquivo)
    conferir("o glob que alcança o nome fixo `%s` anda o disco: `%s` barra, e passa na pasta só com `.env`" % (arquivo, forma),
             barra(forma, onde) and passa(forma, SO_ENV))
conferir("o glob com caminho casa o caminho desde a raiz da busca: `-g a/.env` e `-g 'a/*'` barram",
         barra("rg -g 'a/.env' K", ABERTO) and barra("rg -g 'a/*' K", ABERTO) and passa("rg -g 'b/*' K", ABERTO))
conferir("o glob que poda a pasta: `-g '*' -g '!a/'` e `-g '*.env' -g '!a'` passam, e `-g '*'` barra",
         passa("rg -g '*' -g '!a/' K", ABERTO) and passa("rg -g '*.env' -g '!a' K", ABERTO) and barra("rg -g '*' K", ABERTO))
conferir("o glob só de pasta não exclui arquivo: `-g '*' -g '!.env/'` barra", barra("rg -g '*' -g '!.env/' K", SO_ENV))
conferir("o oculto pela inclusão alcança a pasta oculta: `rg -g '*'`", barra("rg -g '*' K", OCULTA))
conferir("o rgrep não cita pelo padrão: `rgrep '/.env/' src` passa", passa("rgrep '/.env/' src", COM))
conferir("o valor de opção não é pasta da busca: `rg -t sh` com a pasta `sh` ao lado do segredo barra",
         barra("rg -t sh K", pasta("nome-de-tipo", ".env", "sh/x.txt")))
# o git grep: o pathspec casa o caminho desde a raiz (o `*` vale também pela barra), o `:!` tira o que casa e só ele
for forma, onde in (("git grep --no-index K -- ':!.env'", SO_ENV), ("git grep --no-index K -- ':^.env'", SO_ENV),
                    ("git grep --no-index K -- ':(exclude).env'", SO_ENV), ("git grep --no-index K -- ':!*.env'", ABERTO),
                    ("git grep --untracked --no-exclude-standard K -- . ':!*.env'", ABERTO),
                    ("git grep --no-index K -- ':(exclude)a'", ABERTO), ("git grep --no-index K -- ':!a'", ABERTO),
                    ("git grep --no-index K -- ':!a/'", ABERTO), ("git grep --no-index K -- ':!a/.env'", ABERTO),
                    ("git grep --no-index K -- ':!**/.env'", ABERTO), ("git grep --no-index K -- '*' ':!a/.env'", ABERTO),
                    ("git grep --no-index K -- a ':!a/.env'", ABERTO), ("git grep --no-index K -- . ':!.env'", SO_ENV)):
    conferir("o git grep que exclui o segredo passa: %s" % forma, passa(forma, onde))
for forma in ("git grep --no-index K -- ':!x'", "git grep --no-index K -- '*.php' .", "git grep --no-index K -- '*.php' ':/'",
              "git grep --no-index K -- '*' ':!f.php'", "cd x && git grep --no-index K",
              "cd x && git grep --untracked --no-exclude-standard K", "git grep --untracked --no-exclude-standard K",
              "git grep --no-index K -- ':!.env'", "git grep --no-index K -- ':^.env'", "git grep --no-index K -- ':!b/.env'",
              "git grep --no-index K -- 'a*'", "git grep --no-index K -- 'a' ':!.env'", "git grep --no-index K -- . ':!.env'"):
    conferir("o git grep que lê o segredo barra: %s" % forma, "segredo" in (julga(forma, ABERTO) or ""))
conferir("o `:!.env` casa a raiz e não o `a/.env`: o git o lista, e a guarda barra",
         barra("git grep --no-index K -- ':!.env'", ABERTO) and passa("git grep --no-index K -- ':!.env'", SO_ENV))
SUBFUNDO = pasta("sub-fundo", "sub/.env", "sub/deeper/.env")
conferir("com a pasta do git desconhecida (depois do `cd`, atrás de um lançador) o `:!` não tira nada, e a inclusão com curinga casa desde qualquer pasta",
         barra("cd sub && git grep --no-index K -- ':!.env'", SUBFUNDO)
         and barra("bash -c \"cd sub && git grep --no-index K -- ':!.env'\"", SUBFUNDO)
         and barra("cd x && git grep --no-index K -- ':!.env'", ABERTO) and barra("sudo git grep --no-index K -- ':!.env'", ABERTO)
         and barra("cd x && git grep --no-index K -- ':!a/.env'", ABERTO) and barra("cd x && git grep --no-index K -- ':!b/.env'", ABERTO)
         and barra("sudo git grep --no-index K -- ':!x'", ABERTO) and barra("cd x && git grep --no-index K -- '*' ':!*.env'", ABERTO)
         and passa("git grep --no-index K -- ':!.env'", SO_ENV) and passa("cd x && git grep --no-index K -- '*.php'", ABERTO))
conferir("o `*` do pathspec vale pela barra e o `**/` pede uma pasta antes: `:!**/.env` não tira o `.env` da raiz",
         barra("git grep --no-index K -- ':!**/.env'", SO_ENV) and passa("git grep --no-index K -- ':!**/.env'", ABERTO))

# o pathspec com curinga é o que a busca lê: `'*.php'` e `'f*'` não chegam ao `a/.env`, e `'*' ':!*.env'` o tira
for forma in ("git grep --no-index K -- '*.php'", "git grep --no-index K -- '*.php' 'b/*'", "git grep --no-index K -- 'f*'",
              "git grep --untracked K", "git grep --untracked K -- '*' ':!*.env'"):
    conferir("o git grep que não chega ao segredo passa: %s" % forma, passa(forma, ABERTO))

# os controles que não leem
for controle in ("rg -g '*.php' K", "rg -g '!*.php' K", "rg -g '*' -g '!.env' K", "rg -g '*' -g '!.env*' K", "rg -tphp K",
                 "rg -t php K", "rg -u K", "rg K", "rg --iglob '!.ENV' -g '*' K", "rg -g '*.{ts,tsx}' K", "rg -g 'f*.txt' K",
                 "rg -g '**/x.php' K", "rg -g 'x/' K", "rg --type-add 'e:*.php' -te K", "rg --hidden -g '*.php' K",
                 "grep -d skip K x", "grep -d read K x", "git grep K", "git grep -n K -- .", "ag K", "rg -e K -g '*.md'"):
    conferir("o que não lê o segredo passa: %s" % controle, passa(controle, SO_ENV))

# os nomes fixos de segredo, que vêm de segredos.json: o glob que alcança um deles anda o disco
for n, nome in enumerate(n for n in SEGREDOS["nomes"] if n != ".env" and not any(c in n for c in "*?[")):
    onde = pasta("fixo%d" % n, nome)
    conferir("o glob que alcança o nome fixo `%s` barra, e passa na pasta só com `.env`" % nome,
             barra("rg -g '*%s' K" % nome[1:], onde) and passa("rg -g '*%s' K" % nome[1:], SO_ENV))

# a inclusão que não alcança não olha o disco: sobre pasta grande demais, passa
limite = pacote.LIMITE
pacote.LIMITE = 0
try:
    for busca in ("rg -g '*.php' K", "rg -g '*.{ts,tsx}' K", "rg -t php K", "rg K"):
        conferir("a inclusão que não alcança o segredo não olha o disco: %s" % busca, passa(busca, COM))
    for busca in ("rg -g '*' K", "rg -t sh K", "rg --hidden K", "rg --hidden -g '*.php' K", "rg -. -t php K"):
        conferir("a inclusão que alcança, e a opção de oculto com qualquer filtro, olham o disco, e a pasta grande demais barra: %s"
                 % busca, "grande demais" in (julga(busca, COM) or ""))
finally:
    pacote.LIMITE = limite

# o link: o de arquivo (`cfg`), o de pasta (`lk`) e o laço; o segredo mora fora da pasta buscada
ALVO = pasta("alvo", ".env", "t.txt")
LINK = pasta("link", "f.php")
ligar(os.path.join(ALVO, ".env"), os.path.join(LINK, "cfg"))
LINK_PASTA = pasta("link-pasta", "f.php")
ligar(ALVO, os.path.join(LINK_PASTA, "lk"))
LINK_ABERTO = pasta("link-aberto", "f.php")
ligar(pasta("alvo-aberto", "db.env"), os.path.join(LINK_ABERTO, "lk"))
LACO = pasta("laco", "a/f.txt", "b/")
ligar(".", os.path.join(LACO, "volta"))
ligar("../b", os.path.join(LACO, "a", "lk"))
ligar("../a", os.path.join(LACO, "b", "lk"))
for forma in ("grep -R K .", "grep -R K", "grep --dereference-recursive K .", "egrep -R K", "fgrep -R K", "rgrep -R K",
              "rgrep --dereference-recursive K", "egrep --dereference-recursive K", "fgrep --dereference-recursive K",
              "rg -L K", "rg --follow K", "rg -L --hidden K", "ag -f K", "ag --follow K", "rg -L -g '*' K", "rg -L -g 'c*' K"):
    conferir("o link de arquivo leva ao segredo no passeio: %s" % forma, "segredo" in (julga(forma, LINK) or ""))
for forma in ("grep -R K .", "rg -L --hidden K", "rg -L -g '*' K", "ag -f --hidden K", "rgrep -R K"):
    conferir("o link de pasta leva ao segredo no passeio: %s" % forma, "segredo" in (julga(forma, LINK_PASTA) or ""))
conferir("o link de pasta com segredo aberto barra o `rg -L` sem oculto", barra("rg -L K", LINK_ABERTO))
for forma in ("grep -r K .", "grep -r K", "rg --hidden K", "rg -uu K", "rgrep K", "git grep --no-index K", "rg -L -g '*.php' K",
              "grep -R K --exclude=cfg .", "rg -L -g '!cfg' K"):
    conferir("a busca que não segue o link, ou o exclui, passa: %s" % forma, passa(forma, LINK))
for forma in ("rg -L K", "grep -r K .", "rg --hidden K", "grep -R K --exclude-dir=lk ."):
    conferir("o link de pasta não lido passa: %s" % forma, passa(forma, LINK_PASTA))
for forma in ("grep -R K .", "rg -L --hidden K", "rg -L K", "ag -f K"):
    inicio = time.perf_counter()
    motivo = julga(forma, LACO)
    conferir("o laço de link passa dentro do tempo: %s" % forma, motivo is None and time.perf_counter() - inicio < TEMPO)
# o segredo só alcançado por link dentro de pasta oculta, e o que mora dentro do .git: a busca não entra
OCULTO_LINK = pasta("oculto-link", ".o/f.txt")
ligar(os.path.join(ALVO, ".env"), os.path.join(OCULTO_LINK, ".o", "cfg"))
conferir("o `rg -L` sem a opção de oculto não entra na pasta oculta atrás do link, e com ela entra",
         passa("rg -L K", OCULTO_LINK) and barra("rg -L --hidden K", OCULTO_LINK))
conferir("o segredo dentro do .git não conta para a busca", passa("grep -r SENHA .", pasta("no-git", ".git/.env")))
PROPRIO = pasta("laco-segredo", ".env")
ligar("eu", os.path.join(PROPRIO, "eu"))
conferir("o link que aponta para si mesmo não esconde o resto da pasta", barra("grep -R K .", PROPRIO))
# o link com nome de segredo que a busca segue conta como o segredo antes de virar pasta: `.env -> conf/` com `conf/x`
NOME_ENV = pasta("nome-env", "conf/x")
ligar("conf", os.path.join(NOME_ENV, ".env"))
for forma in ("grep -R K .", "grep -R K", "grep --dereference-recursive K .", "rgrep -R K", "rg -L --hidden K", "ag -f --hidden K",
              "grep -r K .", "grep -R K --exclude-dir=conf ."):
    conferir("o link `.env` para uma pasta é o segredo: %s" % forma, "segredo" in (julga(forma, NOME_ENV) or ""))
for forma in ("grep -R K --exclude=.env .", "grep -R K --exclude=.env* .", "rg -L --hidden K -g '!.env'", "rg -L K", "grep -R K src"):
    conferir("o link `.env` que a busca exclui, não lê ou não alcança passa: %s" % forma, passa(forma, NOME_ENV))

# o link vale pelo alvo para quem abre o arquivo e para o argumento da busca, só neste disco
for forma in ("cat cfg", "cat ./cfg", "head -1 %s/cfg" % LINK, "cat c*", "wc -l < cfg", "echo A=1 > cfg", "cp cfg /tmp/x",
              "grep -r K cfg", "grep -rl K cfg", "rg K cfg", "rg -l K cfg", "grep K cfg", "ssh h ls && cat cfg"):
    conferir("o link abre o segredo: %s" % forma, "segredo" in (julga(forma, LINK) or ""))
for forma in ("ls -la cfg", "cat f.php", "docker exec app cat cfg", "ssh h cat cfg", "sudo cat cfg",
              "cd x && cat cfg", "docker run --env-file cfg img", "test -f cfg"):
    conferir("fora do disco, depois do `cd` ou só olhando, o link não conta: %s" % forma, passa(forma, LINK))
# o texto que o lançador leva é lido como comando, e o `cat cfg` dele barra como o `cat cfg` sozinho; o que vem depois do
# lançador, depois do `;`, também: o link não depende do que veio antes
for forma in ("ssh h 'cat cfg'", "docker exec app sh -c 'cat cfg'", "ssh h 'cat cfg'; cat cfg", "ssh h cat cfg; cat cfg",
              "sudo cat cfg; cat cfg", "docker exec app cat cfg && cat cfg", "ssh h 'echo cat cfg'; cat cfg"):
    conferir("o `cat cfg` solto barra como sozinho, com ou sem lançador antes: %s" % forma, "segredo" in (julga(forma, LINK) or ""))

# ---- as chaves que o shell abre, e o curinga em qualquer nome do caminho
for forma in ("cat .e{n,}v", "cat .{env,x}", "cat {.,}env", "cat {x,{.,}env}", "for f in .e .x; do cat ${f}{n,}v; done"):
    conferir("as chaves abertas citam o segredo: %s" % forma, "segredo" in (julga(forma) or ""))
for forma in ("echo {a,b}", "cat {a,b}", "curl -d '{\"a\":1,\"b\":2}' URL", "ls .e{n,}v"):
    conferir("as chaves que não chegam ao segredo, ou só se olha, passam: %s" % forma, passa(forma, COM))
for forma in ("grep -r K --include=*.{php,env} .", "grep -r K --include={.e*,x} .", "git grep --no-index K -- *.{php,e*}"):
    conferir("a inclusão com chaves alcança o segredo: %s" % forma, "segredo" in (julga(forma, COM) or ""))
    conferir("a mesma inclusão passa sem o segredo no disco, ou o cita: %s" % forma,
             passa(forma, LIMPA) or "abre o arquivo" in julga(forma, LIMPA))
inicio = time.perf_counter()
muitas = julga("cat {" + "a," * 20000 + "a}" + "x" * 20000)
conferir("chaves com milhares de itens não custam tempo", muitas is None and time.perf_counter() - inicio < TEMPO)
VIRGULAS, ITENS = "," * 300, ",".join("a%d" % i for i in range(300))
for forma in ("cat .e{n,}v{%s}" % VIRGULAS, "cat .e{n,}v{,%s}" % ITENS, "cat {.,}env{,%s}" % ITENS,
              "cat .e{,%s}{n,}v" % ITENS, "cat .e{n,}v" + "{,x}" * 9, "cat {%s,x}.env" % ITENS):
    conferir("a chave que não cabe no teto vale `*`, e a palavra que assim cita o segredo barra: %s" % forma[:40],
             "segredo" in (julga(forma) or ""))
for forma in ("cat src/{%s}.php" % ITENS, "cat {%s}" % ITENS, "cat f" + "{a,b}" * 12):
    conferir("a chave que não cabe no teto e não chega ao segredo passa: %s" % forma[:40], passa(forma, COM))
inicio = time.perf_counter()
julga("cat " + "{a,b}" * 2000)
conferir("milhares de chaves na mesma palavra não custam tempo", time.perf_counter() - inicio < TEMPO)

CFG = pasta("curinga-link", "f.php", "d/f.txt", ".o/f.txt")
ligar(os.path.join(ALVO, ".env"), os.path.join(CFG, "cfg"))
ligar(os.path.join(ALVO, ".env"), os.path.join(CFG, "d", "cfg"))
ligar(os.path.join(ALVO, ".env"), os.path.join(CFG, ".o", "so-oculto"))
for forma in ("cat */cfg", "cat d*/cfg", "cat {cfg,f.php}", "cat d/c*", "cat ?/cfg", "cat .*/so-oculto", "cat %s/*/cfg" % CFG,
              "cat */../cfg", "wc -l < d*/cfg"):
    conferir("o curinga e as chaves chegam ao link: %s" % forma, "segredo" in (julga(forma, CFG) or ""))
for forma in ("cat */so-oculto", "cat */nada", "cat d*/f.txt", "ls */cfg"):
    conferir("o curinga que não chega ao link, como no shell, ou só se olha, passa: %s" % forma, passa(forma, CFG))
COLCHETE = pasta("link [v1]", "d/f.txt")
ligar(os.path.join(ALVO, ".env"), os.path.join(COLCHETE, "d", "cfg"))
conferir("a pasta da sessão com `[` no nome não esconde o link", barra("cat */cfg", COLCHETE))
limite = pacote.LIMITE
pacote.LIMITE = 1
try:
    conferir("o curinga que passa do limite de entradas barra, porque não deu para conferir",
             "grande demais" in (julga("cat */nada", CFG) or ""))
    conferir("o que só olha não expande o curinga: `ls */nada` passa mesmo acima do limite", passa("ls */nada", CFG))
finally:
    pacote.LIMITE = limite
PLANA = pasta("plana", *["f%d.md" % f for f in range(30)])
pacote.LIMITE = 50
try:
    conferir("o limite é do comando inteiro: um curinga passa, e três expansões, ou duas buscas, somam e barram",
             passa("cat a*/x", PLANA) and passa("grep -r K .", PLANA)
             and all("grande demais" in (julga(c, PLANA) or "") for c in ("cat {a,b,c}*/x", "cat a*/x b*/x",
                                                                          "grep -r K .; grep -r L .")))
    conferir("o mesmo curinga do mesmo comando conta uma vez: `grep -r x *` e `cat a*/x a*/x` passam",
             passa("grep -r x *", PLANA) and passa("cat a*/x a*/x", PLANA))
finally:
    pacote.LIMITE = limite

# ---- AC-2403: o que a guarda não lê barra perto do segredo e passa longe dele
def nao_leu(texto):
    try:
        usos.usos(texto, LIMPA, PROGRAMAS)
    except NaoLi:
        return True
    return False


conferir("`cat .env $((` não é lido pelo leitor, e `echo oi $((` também", nao_leu("cat .env $((") and nao_leu("echo oi $(("))
conferir("não li e cita o segredo: barra com o motivo `não li`", "não li" in (julga("cat .env $((") or ""))
conferir("não li e cita o segredo escrito de outro jeito: aspas, barra, curinga",
         all("não li" in (julga(c) or "") for c in ('cat .en""v $((', "cat \\.env $((", "cat .e* $((", "cat '.env' $((",
                                                     "grep '\\.env' x $((")))
conferir("não li: a barra invertida e as chaves também saem do nome, e a continuação de linha",
         all("não li" in (julga(c) or "") for c in ("cat .en\\v $((", "cat .en\\\nv $((", "cat .e{n,}v $((",
                                                     "cat {.,}env $((", "grep 'x\\.envrc' f $((")))
conferir("o comando aninhado fundo demais, que estoura a recursão, barra como não lido",
         "não li" in (julga("cat .env " + "${a:-" * 3000 + "}" * 3000) or ""))
conferir("não li e não cita o segredo: passa (a trava de hoje decide)", passa("echo oi $((") and passa("cat README.md $(("))
conferir("não li e só cita o modelo: passa", passa("cat .env.example $(("))
conferir("não li e cita só campo de código: passa", passa("cat process.env.HOME $(("))

# ---- o programa de texto que abre arquivo: awk, sed e yq
for abre in ("awk 'BEGIN{while((getline l < \".env\")>0) print l}'", "awk 'BEGIN{\"cat .env\" | getline x; print x}'",
             "awk 'BEGIN{system(\"cat .env\")}'", "awk '{print > \".env\"}' f", "gawk '{print >> \".env\"}' f",
             "sed 'r .env' f", "sed -n '1r .env' f", "sed '$r .env' f", "sed 'w .env' f", "sed -n 's/a/b/w .env' f", "sed 'e cat .env'",
             "yq 'load(\".env\")' f"):
    conferir("o programa que abre o segredo barra: %s" % abre, "segredo" in (julga(abre) or ""))
for olha in ("awk '/\\.env/ {print}' .gitignore", "sed -n '/\\.env/p' .gitignore", "awk '/.env/' f", "sed -n '/.env/p' f",
             "sed 's/.env/X/' f", "awk '{print $1}' README.md", "sed -n '1r README.md' f", "jq '.env' package.json",
             "yq '.services.app.env' compose.yml", "grep -n 'ler .env' README.md"):
    conferir("o programa de texto que só procura o nome passa: %s" % olha, passa(olha))

# ---- os dados mandam: nome, modelo, objeto de código, busca e o que só olha
mudado = copy.deepcopy(SEGREDOS)
mudado["nomes"].append("*.chave")
conferir("dados: um nome novo de segredo barra, e o antigo segue barrando", barra("cat prod.chave", segredos=mudado)
         and passa("cat prod.chave") and barra("cat .env", segredos=mudado))
mudado = copy.deepcopy(SEGREDOS)
mudado["nomes"].append(".segredo")
conferir("dados: um nome fixo novo barra, e com ponto e mais nome também", barra("cat .segredo.local", segredos=mudado)
         and barra("cat .segredo", segredos=mudado) and passa("cat .segredo.local"))
mudado = copy.deepcopy(SEGREDOS)
mudado["modelos"].append("modelo")
conferir("dados: um modelo novo é livre, e o antigo segue livre", passa("cat .env.modelo", segredos=mudado)
         and passa("cat modelo.env", segredos=mudado) and barra("cat .env.modelo") and passa("cat .env.example", segredos=mudado))
mudado = copy.deepcopy(SEGREDOS)
mudado["modelos"].remove("tpl")
conferir("dados: sem o modelo na lista, ele barra", barra("cat .env.tpl", segredos=mudado) and passa("cat .env.tpl"))
mudado = copy.deepcopy(SEGREDOS)
mudado["objetos_de_codigo"].append("meuobj")
conferir("dados: um objeto de código novo é campo seguido de ponto e nome de arquivo sozinho",
         passa("node -e 'meuobj.env.X'", segredos=mudado) and barra("cat meuobj.env", segredos=mudado)
         and passa("php x meuobj.env", segredos=mudado) and barra("node -e 'meuobj.env.X'"))
mudado = copy.deepcopy(PROGRAMAS)
mudado["busca"]["fd"] = {"abre": ["-H"]}
conferir("dados: uma busca nova olha o disco", barra("fd -H SENHA", COM, programas=mudado) and passa("fd -H SENHA", COM)
         and passa("fd -H SENHA", LIMPA, programas=mudado))
mudado = copy.deepcopy(PROGRAMAS)
del mudado["busca"]["ag"]
conferir("dados: sem o ag na lista a busca dele não olha o disco", passa("ag -u SENHA", COM, programas=mudado)
         and barra("ag -u SENHA", COM))
mudado = copy.deepcopy(PROGRAMAS)
mudado["so_olha"]["programas"].append("meuls")
conferir("dados: um programa que só olha", passa("meuls .env", programas=mudado) and barra("meuls .env"))
mudado = copy.deepcopy(PROGRAMAS)
mudado["carrega"]["longas"].append("--meu-env")
conferir("dados: uma opção que só carrega", passa("meuprog --meu-env .env", programas=mudado) and barra("meuprog --meu-env .env"))
mudado = copy.deepcopy(PROGRAMAS)
mudado["carrega"]["curtas"]["meuprog"] = ["-z"]
conferir("dados: uma opção curta que só carrega, de um programa", passa("meuprog -z .env", programas=mudado)
         and barra("meuprog -z .env") and barra("outro -z .env", programas=mudado))
mudado = copy.deepcopy(PROGRAMAS)
mudado["so_olha"]["find"].append("-meu-age")
conferir("dados: uma ação nova do find", barra("find . -name .env -meu-age", programas=mudado)
         and passa("find . -name .env -meu-age"))
mudado = copy.deepcopy(PROGRAMAS)
mudado["so_olha"]["git"].append("meucmd")
conferir("dados: um subcomando do git que só olha", passa("git meucmd .env", programas=mudado) and barra("git meucmd .env"))
mudado = copy.deepcopy(PROGRAMAS)
mudado["padrao"].append("meugrep")
conferir("dados: um programa de padrão novo tem o texto conferido por dentro, e sem a lista o texto é conferido como palavra",
         passa("meugrep '/.env/' f", programas=mudado) and barra("meugrep 'getline .env' f", programas=mudado)
         and barra("meugrep '/.env/' f"))
mudado = copy.deepcopy(PROGRAMAS)
mudado["so_texto"]["entrada"].append("meuleitor")
conferir("dados: um leitor de arquivo novo barra o nome que parece campo", barra("meuleitor app.env", programas=mudado)
         and passa("meuleitor app.env"))

# ---- o módulo
with open(os.path.join(PACOTE, "segredo.py"), encoding="utf-8") as f:
    fonte = f.read()
arvore = ast.parse(fonte, "segredo.py", feature_version=(3, 8))
conferir("segredo.py: até %d linhas (%d)" % (TETO, len(fonte.splitlines())), len(fonte.splitlines()) <= TETO)
conferir("segredo.py: sem removeprefix, removesuffix nem match",
         not any(x in fonte for x in (".removeprefix(", ".removesuffix(", "\nmatch ")))
colecoes = [n for n in ast.walk(arvore) if isinstance(n, (ast.Set, ast.List, ast.Tuple))
            and sum(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in n.elts) >= 2]
conferir("segredo.py: nenhuma lista de nomes em código (%s)" % [n.lineno for n in colecoes], not colecoes)
conferir("segredo.py: nenhum mapa de nomes em código",
         not [n for n in ast.walk(arvore) if isinstance(n, ast.Dict) and len(n.keys) >= 2])
conferir("segredo.py: nada do protótipo sem chamador entrou",
         not any(hasattr(pacote, n) for n in ("EXEMPLO", "SO_OLHA", "GIT_SO_OLHA", "FIND_AGE", "CARREGA", "CARREGA_CURTA", "CITA",
                                               "CAMPO", "ANTES_DE_LER", "cita", "_curinga", "_so_olha_do_prototipo")))
definidas = [n.name for n in arvore.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))]
usadas = [n.id for n in ast.walk(arvore) if isinstance(n, ast.Name)] + [n.attr for n in ast.walk(arvore)
                                                                        if isinstance(n, ast.Attribute)]
sem_chamador = [d for d in definidas if d != "julga" and usadas.count(d) == 0 and not any(
    isinstance(m, ast.FunctionDef) and m.name == d for c in arvore.body if isinstance(c, ast.ClassDef) for m in c.body)]
conferir("segredo.py: toda função e classe tem chamador (%s)" % sem_chamador, not sem_chamador)
metodos = [m.name for c in arvore.body if isinstance(c, ast.ClassDef) for m in c.body
           if isinstance(m, ast.FunctionDef) and m.name != "__init__"]
conferir("segredo.py: todo método tem chamador (%s)" % [m for m in metodos if usadas.count(m) == 0],
         all(usadas.count(m) for m in metodos))
conferir("segredo.py: só importa a biblioteca padrão e o pacote da guarda",
         {i.names[0].name.split(".")[0] if isinstance(i, ast.Import) else i.module.split(".")[0]
          for i in ast.walk(arvore) if isinstance(i, (ast.Import, ast.ImportFrom))}
         <= {"collections", "fnmatch", "glob", "os", "re", "dados", "usos", "leitor"})
conferir("rodar o teste nao deixa __pycache__ no pacote",
         not [r for r, ds, _ in os.walk(PACOTE) if "__pycache__" in ds])

shutil.rmtree(RAIZ, ignore_errors=True)
falhas = [n for n, ok in casos if not ok]
for n, ok in casos:
    print(("ok     " if ok else "FALHA  ") + n)
print("guarda-segredo: %d caso(s), %d falha(s)" % (len(casos), len(falhas)))
sys.exit(1 if falhas else 0)
