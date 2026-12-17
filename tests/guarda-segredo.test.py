#!/usr/bin/env python3
"""Harness do segredo da guarda: o que barra por tocar o arquivo de segredo e o que passa por só citá-lo.

Cobre os conjuntos de tests/guarda/casos/ (B barra, P passa, L só informa), os cinco furos do teste cego, os nomes e os
modelos livres, o campo de código (`process.env.X`, `import.meta.env[...]`) e o nome que o parece (`app.env`), a busca
recursiva que olha o disco (com e sem segredo, com exclusão, dentro do tempo e sobre pasta grande demais), o "não li", o
programa de texto que abre arquivo (`awk`, `sed`, `yq`) e que nenhuma lista de nome mora em código: tudo vem dos dados.
Confere também o teto de 600 linhas, a sintaxe do Python 3.8 e que o módulo não carrega o que o protótipo tinha sem chamador.
"""
import ast
import copy
import glob
import os
import shutil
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
TEMPO = 0.060                                   # o teto de tempo da guarda inteira, do AC-2409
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
         all(barra(c, COM) for c in ("grep -rn X $ALVO", "grep -rn X $(pwd)/nao-existe", "grep -rn X nao-*",
                                     "docker exec app grep -rn X nao-existe", "sudo grep -rn X nao-existe",
                                     "cd src && grep -rn X nao-existe", "rg --hidden -t php SENHA", "rg --hidden SENHA nao-existe")))
conferir("o caminho que existe e é pasta vale: `grep -r X src` na pasta com `.env` na raiz passa, e `grep -r X .` barra",
         passa("grep -rn X src", COM) and barra("grep -rn X .", COM) and passa("grep -rn X src nao-existe", COM))

# o tempo e o limite: 100 pastas de 100 arquivos, sem segredo, passam dentro dos 60 ms; com o segredo no fundo, barram
GRANDE = pasta("grande", *["d%d/f%d.txt" % (d, f) for d in range(100) for f in range(100)])
medidas = []
for _ in range(3):
    inicio = time.perf_counter()
    motivo = julga("grep -rn SENHA .", GRANDE)
    medidas.append(time.perf_counter() - inicio)
conferir("pasta de 10 mil arquivos sem segredo: a busca passa", motivo is None)
conferir("pasta de 10 mil arquivos: olhar o disco cabe nos %d ms (melhor de 3: %.1f ms)" % (TEMPO * 1000, min(medidas) * 1000),
         min(medidas) < TEMPO)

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
conferir("o limite do disco cabe nos 60 ms: %d entradas a 3 ms por 10 mil" % limite, limite <= 100000)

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
mudado["nomes"].append(".segredo.*")
conferir("dados: nome com e sem sufixo livre", barra("cat .segredo.local", segredos=mudado) and barra("cat .segredo", segredos=mudado)
         and passa("cat .segredo.local"))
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
mudado["busca"]["fd"] = ["-H"]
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
