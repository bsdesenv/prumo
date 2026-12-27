#!/usr/bin/env bash
# safety-net.test.sh - Harness de regressao do safety-net.sh
#
# Rodar da raiz do projeto:
#   sh .claude/hooks/safety-net.test.sh
#
# Por que existe: safety-net.sh e uma trava de seguranca e toda alteracao nele era,
# ate 11/08/2026, mudanca nao verificada. Pior, ele nao era testavel pelo caminho
# obvio: rodar as fixtures pela linha de comando faz o proprio hook barrar o teste,
# porque o comando de teste contem as strings que ele bloqueia. Por isso os casos
# moram em safety-net.fixtures.txt e sao lidos do disco: a linha de comando que
# invoca este script nao contem nenhum padrao destrutivo.

set -u

# Dentro de um hook do git (pre-commit), GIT_DIR e GIT_INDEX_FILE apontam para o repositorio de
# fora: sem soltar, o git init e o git add do repositorio descartavel abaixo agiriam nele, e o
# git ls-files do hook listaria o repositorio errado.
for v in $(git rev-parse --local-env-vars 2>/dev/null); do unset "$v"; done

DIR="$(cd "$(dirname "$0")" && pwd)"
HOOK="$DIR/safety-net.sh"
FIXTURES="$DIR/safety-net.fixtures.txt"
RAIZ="$(cd "$DIR/../.." && pwd)"

[ -f "$HOOK" ]     || { echo "nao achei $HOOK" >&2; exit 1; }
[ -f "$FIXTURES" ] || { echo "nao achei $FIXTURES" >&2; exit 1; }

# Raiz das copias do kit dos casos de copia (D2): fica fora da raiz real, e a limpeza e do trap.
KIT_TMP="$(mktemp -d)"
# HOME descartavel da tabela de fixtures, com um .gitconfig global que liga core.hooksPath .githooks:
# a raiz do kit so deixa passar git commit e git push com os ganchos ligados (regra dos ganchos), e o
# checkout do CI nao os liga. Assim os casos antigos de commit e push nao dependem da config da
# maquina; a regra em si e provada pelos kit_caso. O hook solta as GIT_* do ambiente, por isso a
# config vai pelo HOME e nao por GIT_CONFIG_GLOBAL.
HOME_GANCHOS="$KIT_TMP/home-ganchos"
mkdir -p "$HOME_GANCHOS"
printf '[core]\n\thooksPath = .githooks\n' > "$HOME_GANCHOS/.gitconfig"

# Rodada morta sem chance de limpar (kill -9) deixa as fixtures na raiz. A seguinte apaga as que
# passaram de uma hora, sem tocar na de outra rodada em curso.
find "$RAIZ" -maxdepth 1 -type d \( -name '.safety-net-arvore.*' -o -name '.safety-net-repo.*' \) \
    -mmin +60 -exec rm -rf {} + 2>/dev/null

# Arvore descartavel das fixtures de busca recursiva: {ARVORE} vira um diretorio com um .env
# e um composer.lock. Nasce dentro da raiz porque a lista e relativa a ela, e assim o caso
# nao depende de o projeto ter .env nem backend/.
ARVORE="$(mktemp -d "$RAIZ/.safety-net-arvore.XXXXXX")"
# So o nome: demais_blocos cria a pasta, e quem a apaga e a rodada, mesmo se a parte morrer sem limpar.
DENTRO="$ARVORE-dentro"
printf 'X=1\n' > "$ARVORE/.env"
mkdir "$ARVORE/sub" && : > "$ARVORE/sub/composer.lock"

# Repositorio descartavel das fixtures de git grep: {REPO} vira um repositorio git com
# composer.lock, package-lock.json e sub/package-lock.json rastreados, src/app.js e README.md
# e, fora do indice, um pnpm-lock.yaml solto e um .env que o .gitignore dele cobre. Nasce
# dentro da raiz pelo mesmo motivo da arvore, e o conteudo e ficticio: o caso nao depende dos
# lock files nem do .gitignore do projeto. O commit existe para o HEAD resolver como revisao.
REPO="$(mktemp -d "$RAIZ/.safety-net-repo.XXXXXX")"
# As partes (no fim do arquivo) saem com a rodada: cada uma termina o caso em curso antes de as pastas sumirem.
# O set +e: o kill de parte que ja terminou falha, e nao pode cortar a limpeza.
FILHOS=""
trap 'set +e; [ -z "$FILHOS" ] || { kill $FILHOS 2>/dev/null; wait; }; rm -rf "$ARVORE" "$DENTRO" "$REPO" "$KIT_TMP"' EXIT
# Interrompida (Ctrl+C, kill), a rodada sai pelo trap acima e leva as fixtures junto.
trap 'exit 130' INT
trap 'exit 143' TERM
# O HUP no grupo chega mais de uma vez (o bash da trava, ao cair, repassa): o segundo cortaria a limpeza.
trap 'trap "" HUP; exit 129' HUP
mkdir "$REPO/sub" "$REPO/src"
printf '.env\n' > "$REPO/.gitignore"
for f in composer.lock package-lock.json sub/package-lock.json src/app.js README.md; do
    printf 'X\n' > "$REPO/$f"
done
git -C "$REPO" init -q >/dev/null 2>&1 \
    && git -C "$REPO" add .gitignore composer.lock package-lock.json sub/package-lock.json src/app.js README.md \
    && git -C "$REPO" -c user.name=safety-net -c user.email=safety-net@localhost \
        -c commit.gpgsign=false -c core.hooksPath=/dev/null commit -q -m fixture >/dev/null 2>&1 \
    || { echo "nao consegui montar o repositorio descartavel em $REPO (git instalado?)" >&2; exit 1; }
printf 'X\n' > "$REPO/pnpm-lock.yaml"
printf 'X=1\n' > "$REPO/.env"

PASSOU=0
FALHOU=0
FALHAS=""

# Fora das partes so rodam a soma e o relogio, no fim do arquivo. Caso novo vai em demais_blocos: escrito fora dela, ele
# chamaria funcao que so existe dentro da parte e sumiria calado. Com o set -e, ele derruba a rodada. As partes o desligam.
set -e

# As partes desta rodada correm ao mesmo tempo, cada uma num processo proprio: a tabela, em fatias, a calibracao e
# os demais blocos. Cada uma deixa a conta na pasta descartavel, e a soma sai no fim do arquivo.
# A fatia julga os casos da tabela que caem na sua vez.
fatia() {  # <vez>
n=0
while IFS= read -r linha; do
    case "$linha" in
        ''|'#'*) continue ;;
    esac
    n=$((n + 1))
    [ $((n % FATIAS)) -eq "$1" ] || continue

    esperado="${linha%% *}"
    comando="${linha#* }"

    case "$esperado" in
        BLOQUEIA) codigo_esperado=2 ;;
        PASSA)    codigo_esperado=0 ;;
        *) echo "fixture malformada: $linha" >&2; FALHOU=$((FALHOU + 1)); continue ;;
    esac

    # O hook le JSON do stdin. Montar com python3 para escapar aspas e barras
    # corretamente, em vez de interpolar a mao e testar um JSON invalido.
    # "<ferramenta>:<caminho>", sem espaco, e chamada de ferramenta de leitura no formato
    # que o plugin do opencode entrega ao hook. O resto e comando de Bash. {RAIZ} vira a
    # raiz do projeto, para testar caminho absoluto sem fixar a maquina, {ARVORE} a arvore
    # descartavel e {REPO} o repositorio descartavel.
    entrada="$(COMANDO="$comando" RAIZ="$RAIZ" ARVORE="$ARVORE" REPO="$REPO" python3 -c '
import json, os, re
comando = os.environ["COMANDO"]
for chave in ("RAIZ", "ARVORE", "REPO"):
    comando = comando.replace("{" + chave + "}", os.environ[chave])
m = re.fullmatch(r"(read|grep|glob|list|edit|write|apply_patch):(\S+)", comando)
if not m:
    print(json.dumps({"tool_name": "Bash", "tool_input": {"command": comando}}))
else:
    ferramenta, caminho = m.group(1), m.group(2)
    # apply_patch:<de>><para> edita <de> e o renomeia para <para>.
    de, _, para = caminho.partition(">")
    patch = ("*** Begin Patch\n*** Update File: " + de + ("\n*** Move to: " + para if para else "")
             + "\n@@\n-x\n+y\n*** End Patch")
    entrada = {
        "read": {"file_path": caminho},
        "grep": {"pattern": "x", "path": caminho},
        "glob": {"pattern": caminho} if re.search(r"[*?]", caminho) else {"pattern": "*", "path": caminho},
        "list": {"path": caminho},
        "edit": {"file_path": caminho, "old_string": "x", "new_string": "y"},
        "write": {"file_path": caminho, "content": "x"},
        "apply_patch": {"patchText": patch},
    }[ferramenta]
    nome = {"read": "Read", "grep": "Grep", "glob": "Glob", "list": "LS",
            "edit": "Edit", "write": "Write", "apply_patch": "Edit"}[ferramenta]
    print(json.dumps({"tool_name": nome, "tool_input": entrada}))
')"

    printf '%s' "$entrada" | HOME="$HOME_GANCHOS" bash "$HOOK" >/dev/null 2>&1
    codigo_real=$?

    if [ "$codigo_real" -eq "$codigo_esperado" ]; then
        PASSOU=$((PASSOU + 1))
    else
        FALHOU=$((FALHOU + 1))
        real_label=$([ "$codigo_real" -eq 2 ] && echo BLOQUEIA || echo "PASSA(exit $codigo_real)")
        # printf em vez de $'\n': o script roda tanto com bash quanto com sh, e sob
        # dash o $'\n' sai literal como "$\n" no relatorio de falha.
        FALHAS="$FALHAS$(printf '  esperado %s, veio %s: %s\n' "$esperado" "$real_label" "$comando")
"
    fi
done < "$FIXTURES"
}

# A trava chama a guarda que mora ao lado dela (guarda/guarda.py, T-2406): a copia da trava leva a pasta da guarda, e
# sem ela toda chamada de Bash na copia barraria com "a guarda não está".
copia_trava() {  # <pasta da copia>
    cp "$HOOK" "$1/safety-net.sh" && cp -R "$DIR/guarda" "$1/guarda" && rm -rf "$1/guarda/__pycache__"
}

# ============================================
# A calibracao BANCO_NASCE_DE_MIGRATION: o safety-net.conf ao lado do hook libera migrate e
# db:seed, e o resto da politica continua. Sem conf, as fixtures acima ja provam o padrao
# estrito, entao os dois sentidos ficam cobertos.
# A conf e DADO (D4 a D7 do 101226-2): vale inteira ou nao vale, nada dela se executa, e a que nao vale
# nao libera nada, nao barra o inofensivo e avisa. A variavel do ambiente tambem nao libera.
# ============================================
calibracao() {
CONF_DIR="$(mktemp -d "$TMP_PARTE/XXXXXX")"
copia_trava "$CONF_DIR"
CONF="$CONF_DIR/safety-net.conf"
MARCA="$CONF_DIR/marca"
CONF_ENV=""
CORRECAO='Por isso ela não libera nada. Correção: apague a linha, ou deixe só BANCO_NASCE_DE_MIGRATION=1 (libera migrate e db:seed) ou BANCO_NASCE_DE_MIGRATION=0.'
conf_registra() {  # <0 se passou, 1 se nao> <rotulo da falha>
    if [ "$1" -eq 0 ]; then
        PASSOU=$((PASSOU + 1))
    else
        FALHOU=$((FALHOU + 1))
        FALHAS="$FALHAS$(printf '  %s\n' "$2")
"
    fi
}
conf_roda() {  # <comando>: deixa a saida em CONF_COD e a mensagem em CONF_MSG
    entrada="$(COMANDO="$1" python3 -c 'import json, os
print(json.dumps({"tool_name": "Bash", "tool_input": {"command": os.environ["COMANDO"]}}))')"
    CONF_MSG="$(printf '%s' "$entrada" | env $CONF_ENV bash "$CONF_DIR/safety-net.sh" 2>&1 >/dev/null)"
    CONF_COD=$?
}
conf_caso() {
    esperado="$1"; comando="$2"
    codigo_esperado=0; [ "$esperado" = "BLOQUEIA" ] && codigo_esperado=2
    conf_roda "$comando"
    if [ "$CONF_COD" -eq "$codigo_esperado" ]; then
        PASSOU=$((PASSOU + 1))
    else
        FALHOU=$((FALHOU + 1))
        real_label=$([ "$CONF_COD" -eq 2 ] && echo BLOQUEIA || echo "PASSA(exit $CONF_COD)")
        FALHAS="$FALHAS$(printf '  esperado %s, veio %s (com conf): %s\n' "$esperado" "$real_label" "$comando")
"
    fi
}
conf_espera() {  # <comando> <saida esperada>: soma o desvio em erros
    conf_roda "$1"
    [ "$CONF_COD" -eq "$2" ] || erros="$erros $1 saiu $CONF_COD (esperado $2);"
}
rotulo_de() { printf '%s' "$1" | tr '\n' '|'; }
printf 'BANCO_NASCE_DE_MIGRATION=1\n' > "$CONF"

conf_caso PASSA "php artisan migrate"
conf_caso PASSA "php artisan migrate --force"
conf_caso PASSA "php artisan db:seed"
conf_caso PASSA "php artisan db:seed --class=DatabaseSeeder"
conf_caso BLOQUEIA "php artisan migrate:fresh"
conf_caso BLOQUEIA "php artisan migrate:rollback"
conf_caso BLOQUEIA "php artisan db:wipe"
conf_caso BLOQUEIA "php artisan tinker --execute 'App\Models\MeuModel::factory()->make();'"

# AC-2003: a conf que nao vale (qualquer linha fora da gramatica, 0 e 1 juntos, ou que nao abre) nao libera
# nada e nao barra o inofensivo: o ls sai 0, o migrate e o git reset --hard saem 2, a mensagem do migrate
# traz a correcao, e nada da conf roda (a marca nao existe). Eram confs que a trava executava num subshell
# para ver se quebravam: `exit`, `set -e`, trap, exec, funcao, fd desviado; hoje sao so linhas que nao valem.
conf_nao_vale() {  # <rotulo>: a conf ja esta gravada
    rm -f "$MARCA"
    erros=""
    conf_espera "ls" 0
    conf_espera "php artisan migrate" 2
    case "$CONF_MSG" in *"safety-net.conf"*"$CORRECAO"*|*"safety-net.conf não abre"*"Correção: chmod u+r "*|*"safety-net.conf não é um arquivo comum"*"Correção: troque "*) ;;
        *) erros="$erros a mensagem do migrate nao traz a correcao do aviso;" ;; esac
    conf_espera "php artisan db:seed" 2
    conf_espera "git reset --hard" 2
    [ ! -e "$MARCA" ] || erros="$erros a conf rodou (a marca existe);"
    if [ -z "$erros" ]; then conf_registra 0 ""; else conf_registra 1 "conf que nao vale ($1):$erros"; fi
}
conf_texto_nao_vale() {  # <conteudo>
    rm -f "$CONF"
    printf '%s\n' "$1" > "$CONF"
    conf_nao_vale "$(rotulo_de "$1")"
}
for conteudo in 'X=$NAO_DEFINIDA' 'exit 1' 'if then fi (' 'exit 9' 'exit 0' 'set -e' "$(printf 'set -e\nfalse')" \
    "trap 'exit 0' EXIT" "trap 'exit 0' ERR" "trap 'exit 0' DEBUG" 'exec true' 'set -n' 'exit() { :; }' 'block() { :; }' \
    '[ -n "${NAO_EXISTE:-}" ] && BANCO_NASCE_DE_MIGRATION=1' "$(printf 'X=1\nreturn 0\nY=2')" \
    "$(printf 'set -e\nset +e\nBANCO_NASCE_DE_MIGRATION=1')" \
    "trap 'exit 0' EXIT; exec 2>/dev/null" "trap 'exit 0' EXIT; exec 3>/dev/null" 'exec 2>/dev/null' "trap '' TERM" \
    'BLOCKED_EXIT_CODE=0' "touch $MARCA" "BANCO_NASCE_DE_MIGRATION=\$(touch $MARCA)" \
    'BANCO_NASCE_DE_MIGRATIO=1' 'BANCO_NASCE_DE_MIGRATIONS=1' 'banco_nasce_de_migration=1' \
    'export BANCO_NASCE_DE_MIGRATION=1' 'BANCO_NASCE_DE_MIGRATION="1"' "BANCO_NASCE_DE_MIGRATION='1'" \
    'BANCO_NASCE_DE_MIGRATION=1 # libera' 'BANCO_NASCE_DE_MIGRATION=2' 'BANCO_NASCE_DE_MIGRATION= 1' \
    'BANCO_NASCE_DE_MIGRATION=1;BANCO_NASCE_DE_MIGRATION=1' \
    "$(printf 'BANCO_NASCE_DE_MIGRATION=0\nBANCO_NASCE_DE_MIGRATION=1')" \
    "$(printf 'BANCO_NASCE_DE_MIGRATION=1\nBANCO_NASCE_DE_MIGRATION=0')" \
    "$(printf 'if true; then\nBANCO_NASCE_DE_MIGRATION=1\nfi')" \
    "$(printf '<<<<<<< HEAD\nBANCO_NASCE_DE_MIGRATION=1\n=======\n>>>>>>> outra-branch')" \
    "$(printf '# ok\n\nBANCO_NASCE_DE_MIGRATION=1\nlixo')"; do
    conf_texto_nao_vale "$conteudo"
done
# Conf que existe e nao abre (sem permissao de leitura) ou nao e arquivo comum (diretorio) tambem nao libera nada. O root
# le o arquivo sem permissao, entao o caso de permissao so vale fora dele.
rm -rf "$CONF"; mkdir "$CONF"
conf_nao_vale "diretorio no lugar da conf"
rmdir "$CONF"
if [ "$(id -u)" != 0 ]; then
    printf 'BANCO_NASCE_DE_MIGRATION=1\n' > "$CONF"
    chmod 000 "$CONF"
    conf_nao_vale "sem permissao de leitura"
    chmod 600 "$CONF"
fi

# AC-2004: a conf que vale libera como antes, tambem sob o `trap '' PIPE QUIT` que o runner do CI entrega
# herdado. O migrate e o db:seed saem 0, o ls sai 0, e o migrate:fresh continua barrado.
conf_valida() {  # <rotulo> <conteudo, com os escapes do printf>
    rm -f "$CONF"
    printf "$2" > "$CONF"
    erros=""
    conf_espera "php artisan migrate" 0
    conf_espera "php artisan db:seed" 0
    conf_espera "php artisan migrate:fresh" 2
    conf_espera "ls" 0
    if [ -z "$erros" ]; then conf_registra 0 ""; else conf_registra 1 "conf que vale ($1):$erros"; fi
}
trap '' PIPE QUIT
conf_valida "so a chave" 'BANCO_NASCE_DE_MIGRATION=1\n'
conf_valida "comentario e linha vazia antes" '# base greenfield\n\nBANCO_NASCE_DE_MIGRATION=1\n'
conf_valida "comentario com branco antes" '   # base greenfield\n\t# outro\nBANCO_NASCE_DE_MIGRATION=1\n'
conf_valida "branco no comeco e no fim" '  \tBANCO_NASCE_DE_MIGRATION=1 \t \n'
conf_valida "CRLF" '# base greenfield\r\n\r\nBANCO_NASCE_DE_MIGRATION=1\r\n'
conf_valida "linha so de CR" '\r\nBANCO_NASCE_DE_MIGRATION=1\r\n\r\n'
conf_valida "sem quebra de linha no fim" 'BANCO_NASCE_DE_MIGRATION=1'
conf_valida "chave repetida" 'BANCO_NASCE_DE_MIGRATION=1\nBANCO_NASCE_DE_MIGRATION=1\n'
# A conf que vale com =0, sem conf e so a variavel no ambiente nao liberam: o migrate sai 2.
nao_libera() {  # <rotulo>
    erros=""
    conf_espera "php artisan migrate" 2
    conf_espera "php artisan db:seed" 2
    conf_espera "ls" 0
    if [ -z "$erros" ]; then conf_registra 0 ""; else conf_registra 1 "conf que nao libera ($1):$erros"; fi
}
printf 'BANCO_NASCE_DE_MIGRATION=0\n' > "$CONF"
nao_libera "=0"
printf '# so um comentario\n\n' > "$CONF"
nao_libera "so comentario"
rm -f "$CONF"
nao_libera "sem conf"
CONF_ENV="BANCO_NASCE_DE_MIGRATION=1"
nao_libera "so a variavel no ambiente"
printf 'BANCO_NASCE_DE_MIGRATION=0\n' > "$CONF"
nao_libera "=0 com a variavel no ambiente"
CONF_ENV=""
# Sob o sinal ignorado herdado, a conf que nao vale segue sem liberar nada.
for conteudo in "trap 'exit 0' EXIT" "trap '' TERM" 'exit() { :; }'; do
    conf_texto_nao_vale "$conteudo"
done
trap - PIPE QUIT

# O modo --conf (contrato modo-conf, D6): sai 0 e calado quando a conf vale ou nao existe; sai 2 com UMA
# linha na saida padrao quando nao vale; nunca 1. O texto sai so com imprimiveis, cortado em 80.
conf_modo() {  # <rotulo> <codigo esperado> <saida esperada, vazia se calado>
    saida="$(bash "$CONF_DIR/safety-net.sh" --conf </dev/null 2>"$ERR_CONF")"
    codigo_real=$?
    linhas=$(printf '%s' "$saida" | grep -c '')
    [ -z "$saida" ] && linhas=0
    if [ "$codigo_real" -eq "$2" ] && [ "$saida" = "$3" ] && [ ! -s "$ERR_CONF" ] && { [ "$2" -eq 0 ] || [ "$linhas" -eq 1 ]; }; then
        PASSOU=$((PASSOU + 1))
    else
        FALHOU=$((FALHOU + 1))
        FALHAS="$FALHAS$(printf '  --conf (%s): esperado saida %s e "%s", veio %s e "%s"\n' "$1" "$2" "$3" "$codigo_real" "$saida")
"
    fi
}
ERR_CONF="$CONF_DIR/err"
rm -f "$CONF"
conf_modo "sem conf" 0 ""
printf 'BANCO_NASCE_DE_MIGRATION=1\n' > "$CONF"
conf_modo "conf que vale" 0 ""
printf '# c\r\n\r\nBANCO_NASCE_DE_MIGRATION=0' > "$CONF"
conf_modo "conf que vale, CRLF e sem quebra no fim" 0 ""
printf '# c\n\nexport BANCO_NASCE_DE_MIGRATION=1\n' > "$CONF"
conf_modo "linha errada" 2 "safety-net.conf, linha 3: export BANCO_NASCE_DE_MIGRATION=1. $CORRECAO"
printf 'BANCO_NASCE_DE_MIGRATION=1\nlixo sem fim' > "$CONF"
conf_modo "linha errada sem quebra no fim" 2 "safety-net.conf, linha 2: lixo sem fim. $CORRECAO"
printf 'BANCO_NASCE_DE_MIGRATION=1\r\nBANCO_NASCE_DE_MIGRATION=0\r\n' > "$CONF"
conf_modo "0 e 1 juntos" 2 "safety-net.conf, linha 2: a chave aparece com 0 e com 1. $CORRECAO"
CEM="$(printf '%0100d' 0 | tr 0 a)"
OITENTA="$(printf '%080d' 0 | tr 0 a)"
printf '%s\n' "$CEM" > "$CONF"
conf_modo "texto cortado em 80" 2 "safety-net.conf, linha 1: $OITENTA. $CORRECAO"
printf 'ab\033[31mcd\tef\n' > "$CONF"
conf_modo "so imprimiveis" 2 "safety-net.conf, linha 1: ab?[31mcd?ef. $CORRECAO"
rm -f "$CONF"; mkdir "$CONF"
conf_modo "diretorio no lugar da conf" 2 "safety-net.conf não é um arquivo comum. Por isso ela não libera nada. Correção: troque $CONF por um arquivo de texto."
rmdir "$CONF"
# Contrato modo-conf (D6): a conf que e fifo nao pode pendurar o --conf nem o hook. O cat dele penduraria, entao a trava
# so diz que ela nao e arquivo comum. Teto de 5 s por chamada, no python3: o timeout do coreutils nao existe
# no macOS. Uma linha por conferencia (OK ou FALHA); o que nao sai conta como falha.
rm -f "$CONF"; mkfifo "$CONF"
fifo_saida="$(CONF="$CONF" HOOK="$CONF_DIR/safety-net.sh" PYTHONIOENCODING=utf-8 python3 -c '
import json, os, signal, subprocess
conf = os.environ["CONF"]
hook = os.environ["HOOK"]
aviso = "safety-net.conf não é um arquivo comum. Por isso ela não libera nada. Correção: troque " + conf + " por um arquivo de texto."

def roda(args, entrada):
    p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    try:
        saida, erro = p.communicate(entrada, timeout=5)
        return p.returncode, saida.decode("utf-8", "replace"), erro.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.wait()
        return "timeout", "", ""

cod, saida, _ = roda(["bash", hook, "--conf"], b"")
if cod == 2 and saida == aviso + "\n":
    print("OK --conf com fifo na conf: sai 2 e uma linha com o aviso")
else:
    print("FALHA --conf com fifo na conf: esperado saida 2 e a linha do aviso, veio saida %s e %r" % (cod, saida))

cod, _, _ = roda(["bash", hook], json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}}).encode("utf-8"))
if cod == 0:
    print("OK hook com ls e fifo na conf: sai 0 no teto")
else:
    print("FALHA hook com ls e fifo na conf: esperado saida 0 no teto, veio %s" % (cod,))

cod, _, erro = roda(["bash", hook], json.dumps({"tool_name": "Bash", "tool_input": {"command": "php artisan migrate"}}).encode("utf-8"))
if cod == 2 and "safety-net.conf não é um arquivo comum" in erro:
    print("OK hook com migrate e fifo na conf: sai 2 no teto, com o aviso")
else:
    print("FALHA hook com migrate e fifo na conf: esperado saida 2 com o aviso, veio %s e %r" % (cod, erro[:300]))
')"
rm -f "$CONF"
ok_fifo="$(printf '%s\n' "$fifo_saida" | grep -c '^OK ')"
PASSOU=$((PASSOU + ok_fifo))
if [ "$ok_fifo" -ne 3 ]; then
    FALHOU=$((FALHOU + 3 - ok_fifo))
    FALHAS="$FALHAS$(printf '%s\n' "$fifo_saida" | grep '^FALHA ' | sed 's/^/  /')
  fifo na conf: $((3 - ok_fifo)) de 3 conferencias sem OK (pendurou no teto ou nao rodou)
"
fi
# Mesmo contrato da FIFO, para a conf que e link simbolico para /dev/zero: o cat dela nao acaba, e sem o [ -f ]
# o hook penduraria. Teto de 5 s por chamada, no python3, uma linha por conferencia (OK ou FALHA).
rm -f "$CONF"; ln -s /dev/zero "$CONF"
link_saida="$(CONF="$CONF" HOOK="$CONF_DIR/safety-net.sh" PYTHONIOENCODING=utf-8 python3 -c '
import json, os, signal, subprocess
conf = os.environ["CONF"]
hook = os.environ["HOOK"]
aviso = "safety-net.conf não é um arquivo comum. Por isso ela não libera nada. Correção: troque " + conf + " por um arquivo de texto."

def roda(args, entrada):
    p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    try:
        saida, erro = p.communicate(entrada, timeout=5)
        return p.returncode, saida.decode("utf-8", "replace"), erro.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.wait()
        return "timeout", "", ""

cod, saida, _ = roda(["bash", hook, "--conf"], b"")
if cod == 2 and saida == aviso + "\n":
    print("OK --conf com link para /dev/zero na conf: sai 2 e uma linha com o aviso")
else:
    print("FALHA --conf com link para /dev/zero na conf: esperado saida 2 e a linha do aviso, veio saida %s e %r" % (cod, saida))

cod, _, _ = roda(["bash", hook], json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}}).encode("utf-8"))
if cod == 0:
    print("OK hook com ls e link para /dev/zero na conf: sai 0 no teto")
else:
    print("FALHA hook com ls e link para /dev/zero na conf: esperado saida 0 no teto, veio %s" % (cod,))

cod, _, erro = roda(["bash", hook], json.dumps({"tool_name": "Bash", "tool_input": {"command": "php artisan migrate"}}).encode("utf-8"))
if cod == 2 and "safety-net.conf não é um arquivo comum" in erro:
    print("OK hook com migrate e link para /dev/zero na conf: sai 2 no teto, com o aviso")
else:
    print("FALHA hook com migrate e link para /dev/zero na conf: esperado saida 2 com o aviso, veio %s e %r" % (cod, erro[:300]))
')"
rm -f "$CONF"
ok_link="$(printf '%s\n' "$link_saida" | grep -c '^OK ')"
PASSOU=$((PASSOU + ok_link))
if [ "$ok_link" -ne 3 ]; then
    FALHOU=$((FALHOU + 3 - ok_link))
    FALHAS="$FALHAS$(printf '%s\n' "$link_saida" | grep '^FALHA ' | sed 's/^/  /')
  link para /dev/zero na conf: $((3 - ok_link)) de 3 conferencias sem OK (pendurou no teto ou nao rodou)
"
fi
if [ "$(id -u)" != 0 ]; then
    printf 'BANCO_NASCE_DE_MIGRATION=1\n' > "$CONF"
    chmod 000 "$CONF"
    conf_modo "sem permissao de leitura" 2 "safety-net.conf não abre para leitura. Por isso ela não libera nada. Correção: chmod u+r $CONF."
    chmod 600 "$CONF"
fi

# A trava sai com 0 ou 2, nunca com 1: no bash 3.2 do macOS o case dentro do $( ) da checagem antiga fechava a
# substituicao no meio, o `set -u` derrubava o hook com saida 1 e o Claude Code deixava passar ate o
# git reset --hard (CI do 091226 no macos-15). A falha da propria trava barra com 2 e o motivo, antes e
# depois da leitura da conf; e o padrao de case dentro de $( ) abre com "(", que o bash 3.2 le. O segundo
# ponto e a chamada do leitor da conf (o `. "$CONF"` que o ancorava saiu).
for ponto in '^trap falha_da_trava EXIT$' '^ler_conf$'; do
    printf 'BANCO_NASCE_DE_MIGRATION=1\n' > "$CONF"
    awk -v p="$ponto" '{ print } $0 ~ p && !f { print "X=$NAO_DEFINIDA_NA_MUTACAO"; f = 1 }' "$HOOK" > "$CONF_DIR/safety-net.sh"
    msg="$(printf '%s' '{"tool_name":"Bash","tool_input":{"command":"ls"}}' | bash "$CONF_DIR/safety-net.sh" 2>&1 >/dev/null)"
    codigo_real=$?
    case "$msg" in *"a trava falhou (saída 1)"*) cita=1 ;; *) cita=0 ;; esac
    if grep -q NAO_DEFINIDA_NA_MUTACAO "$CONF_DIR/safety-net.sh" && [ "$codigo_real" -eq 2 ] && [ "$cita" -eq 1 ]; then
        PASSOU=$((PASSOU + 1))
    else
        FALHOU=$((FALHOU + 1))
        FALHAS="$FALHAS$(printf '  falha da trava depois de %s: esperado saida 2 com "a trava falhou", veio %s: %s\n' "$ponto" "$codigo_real" "$msg")
"
    fi
done
case_solto="$(grep -nE '\$\(.*case [^;]+ in +[^( ]' "$HOOK" | grep -v '^[0-9]*:[[:space:]]*#')"
if [ -z "$case_solto" ]; then
    PASSOU=$((PASSOU + 1))
else
    FALHOU=$((FALHOU + 1))
    FALHAS="$FALHAS$(printf '  case dentro de $( ) com padrao sem "(" (o bash 3.2 fecha a substituicao no ")"): %s\n' "$case_solto")
"
fi
chmod -R u+rwx "$CONF_DIR" 2>/dev/null
rm -rf "$CONF_DIR"
}

# ============================================
# Trava que falha barra: sem python3 no PATH, e com entrada que não é um JSON com tool_name, sai 2
# com o motivo. A chamada valida de cada ferramenta segue nas fixtures acima. O PATH sem python3 tem
# so o que o script usa antes de barrar.
# ============================================
demais_blocos() {
BASH_BIN="$(command -v bash)"
ERR_TMP="$(mktemp "$TMP_PARTE/XXXXXX")"
SEM_PY="$(mktemp -d "$TMP_PARTE/XXXXXX")"
for f in cat dirname; do
    alvo="$(command -v "$f")" && ln -s "$alvo" "$SEM_PY/$f"
done
barra_caso() {
    rotulo="$1"; entrada="$2"; caminho="$3"; motivo="$4"
    printf '%s' "$entrada" | PATH="$caminho" "$BASH_BIN" "$HOOK" >/dev/null 2>"$ERR_TMP"
    codigo_real=$?
    if [ "$codigo_real" -eq 2 ] && grep -q "$motivo" "$ERR_TMP"; then
        PASSOU=$((PASSOU + 1))
    else
        FALHOU=$((FALHOU + 1))
        FALHAS="$FALHAS$(printf '  esperado BLOQUEIA com "%s", veio exit %s: %s\n' "$motivo" "$codigo_real" "$rotulo")
"
    fi
}
BASH_VALIDO='{"tool_name": "Bash", "tool_input": {"command": "ls"}}'
barra_caso "Bash sem python3 no PATH" "$BASH_VALIDO" "$SEM_PY" "falta o python3"
barra_caso "Read sem python3 no PATH" '{"tool_name": "Read", "tool_input": {"file_path": "README.md"}}' "$SEM_PY" "falta o python3"
# Primeiro bloqueio do projeto: o motivo comeca pela trava, nao por erro de redirecionamento, e a trava nao
# grava nada. A pasta da copia tem so o safety-net.sh; o caso sem python3 barra antes da guarda.
PRIMEIRO="$(mktemp -d "$TMP_PARTE/XXXXXX")"
cp "$HOOK" "$PRIMEIRO/safety-net.sh"
printf '%s' "$BASH_VALIDO" | PATH="$SEM_PY" "$BASH_BIN" "$PRIMEIRO/safety-net.sh" >/dev/null 2>"$ERR_TMP"
if [ "$(head -n 1 "$ERR_TMP")" = "safety-net: comando bloqueado" ] && [ "$(ls -A "$PRIMEIRO")" = "safety-net.sh" ]; then
    PASSOU=$((PASSOU + 1))
else
    FALHOU=$((FALHOU + 1))
    FALHAS="$FALHAS$(printf '  primeiro bloqueio: o stderr comeca por "%s", e a pasta tem: %s\n' "$(head -n 1 "$ERR_TMP")" "$(ls -A "$PRIMEIRO" | tr '\n' ' ')")
"
fi
rm -rf "$PRIMEIRO"
barra_caso "entrada que nao e JSON" '{' "$PATH" "não é um JSON com tool_name"
barra_caso "entrada vazia" '' "$PATH" "não é um JSON com tool_name"
barra_caso "entrada que nao e objeto" '[1]' "$PATH" "não é um JSON com tool_name"
barra_caso "entrada sem tool_name" '{"tool_input": {"command": "ls"}}' "$PATH" "não é um JSON com tool_name"
# O Bash cai antes na guarda (T-2406), que nao le o tool_input e barra com a falha dela.
barra_caso "Bash com tool_input que nao e objeto" '{"tool_name": "Bash", "tool_input": "ls"}' "$PATH" "a guarda falhou (AttributeError)"
# Erro interno do juiz: um python3 que falha so quando recebe o codigo dele.
PY_REAL="$(command -v python3)"
printf '#!/bin/sh\ncase "$2" in *"import fnmatch"*) exit 1 ;; esac\nexec "%s" "$@"\n' "$PY_REAL" > "$SEM_PY/python3"
chmod +x "$SEM_PY/python3"
barra_caso "Read com o juiz em erro" '{"tool_name": "Read", "tool_input": {"file_path": "README.md"}}' "$SEM_PY:$PATH" "erro interno do juiz"
barra_caso "Bash com o juiz em erro" "$BASH_VALIDO" "$SEM_PY:$PATH" "erro interno do juiz"
rm -rf "$SEM_PY" "$ERR_TMP"

# A forma que barra: o hook do safety-net no settings.json vizinho (pecas/claude/ no kit, .claude/ no
# projeto) tem "onFailure": "block". Sem ele, o Claude Code deixa passar o comando quando o hook nao
# inicia, estoura o tempo ou sai com codigo diferente de 0 e 2.
SETTINGS_VIZINHO="$DIR/../settings.json"
if [ -f "$SETTINGS_VIZINHO" ]; then
    if SETTINGS="$SETTINGS_VIZINHO" python3 -c '
import json, os, sys
cfg = json.load(open(os.environ["SETTINGS"]))
hooks = [h for r in cfg.get("hooks", {}).get("PreToolUse", []) for h in r.get("hooks", [])
         if "safety-net.sh" in h.get("command", "")]
sys.exit(0 if hooks and all(h.get("onFailure") == "block" for h in hooks) else 1)
' 2>/dev/null; then
        PASSOU=$((PASSOU + 1))
    else
        FALHOU=$((FALHOU + 1))
        FALHAS="$FALHAS$(printf '  %s: o hook do safety-net no PreToolUse sem "onFailure": "block"\n' "$SETTINGS_VIZINHO")
"
    fi
fi

# Projeto aberto por um link (~/projetos apontando para outro disco; no macOS, o TMPDIR passa pelo
# /var, que aponta para /private/var). A lista se ancora na raiz resolvida, e o link nao muda o que
# se barra: hook, cwd, arvore e repositorio vao pelo link, e os casos de link de dentro para fora (o
# .env guardado fora do repositorio, uma pasta ext) rodam aberto direto e pelo link, com o mesmo
# resultado. Os casos que passam provam que a conferencia a mais nao barra o que ja passava.
LINK_DIR="$(mktemp -d "$TMP_PARTE/XXXXXX")"
FORA="$(mktemp -d "$TMP_PARTE/XXXXXX")"
# Raiz propria dos casos da poda: o hook copiado e um settings.json de duas linhas, a pasta generica
# (pasta/interna) e o .env. A negacao e do harness e nao do projeto, que pode tirar a de
# bootstrap/cache (Laravel) sem quebrar o caso.
RAIZ2="$(mktemp -d "$TMP_PARTE/XXXXXX")"
mkdir "$DENTRO"
ln -s "$RAIZ" "$LINK_DIR/raiz"
ln -s "$DENTRO" "$LINK_DIR/sub"
L="$LINK_DIR/raiz"
# O arquivo de fora (guardado.txt) nao leva nome de segredo: a guarda barra por nome (T-2406), e o caso prova a lista, que so
# alcanca o projeto, nao a guarda.
printf 'X=1\n' > "$FORA/guardado.txt"
mkdir "$FORA/ext" && printf 'X=1\n' > "$FORA/ext/.env" && printf 'X\n' > "$FORA/ext/livre.txt"
ln -s "$FORA/guardado.txt" "$DENTRO/.env"
ln -s "$FORA/ext" "$DENTRO/ext"
HOOK_REL="${DIR#"$RAIZ"/}"
mkdir -p "$RAIZ2/$HOOK_REL" "$RAIZ2/pasta/interna"
copia_trava "$RAIZ2/$HOOK_REL"
printf '{"permissions":{"deny":["Read(**/.env*)","Read(**/pasta/interna/**)"]}}\n' > "$RAIZ2/$HOOK_REL/../settings.json"
printf 'X=1\n' > "$RAIZ2/pasta/interna/dado.txt"      # sem nome de segredo: a guarda barraria `grep -rn X pasta` pelo nome
ln -s "$RAIZ2/pasta" "$RAIZ2/inner"
ln -s "$RAIZ2" "$LINK_DIR/raiz2"
ARVORE_REL="${ARVORE#"$RAIZ"/}"
REPO_REL="${REPO#"$RAIZ"/}"
DENTRO_REL="${DENTRO#"$RAIZ"/}"
por_raiz() {  # <raiz> <BLOQUEIA|PASSA> <Bash|Read> <comando ou caminho>, com o cwd na raiz dada
    entrada="$(CWD="$1" FERRAMENTA="$3" ALVO="$4" python3 -c '
import json, os
f, alvo = os.environ["FERRAMENTA"], os.environ["ALVO"]
dados = {"command": alvo} if f == "Bash" else {"file_path": alvo}
print(json.dumps({"tool_name": f, "cwd": os.environ["CWD"], "tool_input": dados}))
')"
    motivo="$(printf '%s' "$entrada" | bash "$1/${DIR#"$RAIZ"/}/safety-net.sh" 2>&1 >/dev/null)"
    codigo_real=$?
    onde=direto
    case "$1" in "$LINK_DIR"/*) onde="pelo link" ;; esac
    # Barrar pelo motivo certo: erro interno do juiz tambem sai 2, e nao prova a lista.
    # O Bash que cita o arquivo de segredo cai antes na guarda (T-2406), que barra pelo nome com o motivo dela: os dois barram.
    if [ "$2" = BLOQUEIA ] && [ "$codigo_real" -eq 2 ] && { printf '%s' "$motivo" | grep -q 'arquivo intocável' \
            || { [ -z "${SO_LISTA:-}" ] && [ "$3" = Bash ] && printf '%s' "$motivo" | grep -q 'arquivo de segredo'; }; }; then
        PASSOU=$((PASSOU + 1))
    elif [ "$2" = PASSA ] && [ "$codigo_real" -eq 0 ]; then
        PASSOU=$((PASSOU + 1))
    else
        FALHOU=$((FALHOU + 1))
        FALHAS="$FALHAS$(printf '  %s, esperado %s, veio exit %s: %s %s\n' "$onde" "$2" "$codigo_real" "$3" "$4")
"
    fi
}
por_raiz "$L" BLOQUEIA Bash "cat $L/$ARVORE_REL/.env"
por_raiz "$L" BLOQUEIA Bash "grep -rn X $L/$ARVORE_REL"
por_raiz "$L" BLOQUEIA Bash "grep -rn X $ARVORE_REL"
# Os tres casos acima de .env por link passam pela guarda, que barra o nome antes da lista (T-2406): sozinhos, nao provam
# a lista. Aqui a guarda vira um stub que sai 0 e o caso so passa barrado com 'arquivo intocavel'. O stub mora numa raiz
# propria, com o settings.json vizinho e o .env dela, porque a lista se ancora na raiz do hook, e os outros casos seguem
# com a guarda de verdade. O caso que passa prova que a lista foi lida: a lista ilegivel tambem sai 'arquivo intocavel'.
RAIZ3="$(mktemp -d "$TMP_PARTE/XXXXXX")"
mkdir -p "$RAIZ3/$HOOK_REL" "$RAIZ3/arvore"
copia_trava "$RAIZ3/$HOOK_REL"
cp "$DIR/../settings.json" "$RAIZ3/$HOOK_REL/../settings.json"
printf 'import sys\nsys.exit(0)\n' > "$RAIZ3/$HOOK_REL/guarda/guarda.py"
printf 'X=1\n' > "$RAIZ3/arvore/.env"
printf 'X\n' > "$RAIZ3/arvore/livre.txt"
ln -s "$RAIZ3" "$LINK_DIR/raiz3"
S="$LINK_DIR/raiz3"
SO_LISTA=1
por_raiz "$S" BLOQUEIA Bash "cat $S/arvore/.env"
por_raiz "$S" BLOQUEIA Bash "grep -rn X $S/arvore"
por_raiz "$S" BLOQUEIA Bash "grep -rn X arvore"
por_raiz "$S" PASSA Bash "cat $S/arvore/livre.txt"
unset SO_LISTA
por_raiz "$L" BLOQUEIA Bash "cd $L/$REPO_REL && git grep -n X"
por_raiz "$L" BLOQUEIA Bash "git -C $L/$REPO_REL grep --no-index -n X"
por_raiz "$L" BLOQUEIA Bash "cd $L/$REPO_REL && git grep --untracked --no-exclude-standard -n X -- ':!*.lock' ':!*package-lock.json' ':!pnpm-lock.yaml'"
por_raiz "$L" PASSA Bash "cd $L/$REPO_REL && git grep --untracked -n X -- ':!*.lock' ':!*package-lock.json' ':!pnpm-lock.yaml'"
for r in "$RAIZ" "$L"; do
    por_raiz "$r" BLOQUEIA Bash "cat $DENTRO_REL/.env"
    por_raiz "$r" BLOQUEIA Read "$r/$DENTRO_REL/.env"
    por_raiz "$r" BLOQUEIA Bash "cat $DENTRO_REL/ext/.env"
    por_raiz "$r" BLOQUEIA Bash "grep -rn X $DENTRO_REL/ext"
    por_raiz "$r" PASSA Bash "cat $DENTRO_REL/ext/livre.txt"
    por_raiz "$r" PASSA Bash "grep -rn X $DENTRO_REL/ext --exclude=.env"
    por_raiz "$r" PASSA Read "$r/$DENTRO_REL/ext/livre.txt"
    por_raiz "$r" PASSA Bash "cat $FORA/guardado.txt"
done
# A poda de sempre: a pasta da lista (pasta/interna) nao e descida, mas o mesmo lugar por outro nome
# (inner) e, e o .env de la barra, como na v1.3.0. A lista e a da raiz propria, com a pasta generica.
for r in "$RAIZ2" "$LINK_DIR/raiz2"; do
    por_raiz "$r" BLOQUEIA Bash "grep -rn X inner"
    por_raiz "$r" PASSA Bash "grep -rn X pasta"
done
# Sem a lista legivel (aqui, sem o settings.json) a trava barra com 2 e a mensagem diz o comando que
# reinstala: o modelo que le o bloqueio nao tem outro caminho. O codigo de saida e o de sempre.
# O caso Bash le um arquivo sem nome de segredo porque a guarda barra o nome antes da lista (T-2406).
SEMLISTA="$RAIZ2/semlista"
mkdir -p "$SEMLISTA/$HOOK_REL"
copia_trava "$SEMLISTA/$HOOK_REL"
for caso in "Bash|cat $SEMLISTA/livre.txt" "Read|$SEMLISTA/.env"; do
    ferramenta="${caso%%|*}"; alvo="${caso#*|}"
    entrada="$(CWD="$SEMLISTA" FERRAMENTA="$ferramenta" ALVO="$alvo" python3 -c '
import json, os
f, alvo = os.environ["FERRAMENTA"], os.environ["ALVO"]
dados = {"command": alvo} if f == "Bash" else {"file_path": alvo}
print(json.dumps({"tool_name": f, "cwd": os.environ["CWD"], "tool_input": dados}))
')"
    motivo="$(printf '%s' "$entrada" | bash "$SEMLISTA/$HOOK_REL/safety-net.sh" 2>&1 >/dev/null)"
    codigo_real=$?
    if [ "$codigo_real" -eq 2 ] && printf '%s' "$motivo" | grep -q 'ilegível' \
            && printf '%s' "$motivo" | grep -qF 'npx @bsdesenv/prumo instalar'; then
        PASSOU=$((PASSOU + 1))
    else
        FALHOU=$((FALHOU + 1))
        FALHAS="$FALHAS$(printf '  sem a lista, esperado exit 2 com o comando, veio exit %s: %s %s\n' "$codigo_real" "$ferramenta" "$alvo")
"
    fi
done
# Atalho de fora para uma pasta do projeto: o .env dela e o mesmo de dentro.
por_raiz "$RAIZ" BLOQUEIA Bash "cat $LINK_DIR/sub/.env"
rm -f "$L" "$LINK_DIR/raiz2" "$LINK_DIR/raiz3" "$LINK_DIR/sub" "$DENTRO/.env" "$DENTRO/ext"
rmdir "$LINK_DIR" "$DENTRO"; rm -rf "$FORA" "$RAIZ2" "$RAIZ3"

# ============================================
# Copia do kit (D2): numa copia do kit o safety-net recusa o git que pula ou troca a trava (ganchos,
# --no-verify, -n, config por linha de comando ou ambiente, GIT_DIR), PRUMO_SO_PADROES, a gravacao da
# chave prumo.termos, o gh que escreve em contents ou git e todo graphql; Edit, Write e apply_patch na
# lista e na config global do git. Fora da copia, nada muda. Tudo em copias temporarias: a raiz do hook
# e uma copia com o settings do kit, o HOME e a lista sao inventados, e nenhum repositorio e o do kit.
# O diretorio do comando se resolve por git -C, cd, pushd, env -C e parenteses.
# ============================================
RR="$KIT_TMP/raiz"
mkdir -p "$RR/pecas/claude/hooks"
copia_trava "$RR/pecas/claude/hooks"
cp "$DIR/../settings.json" "$RR/pecas/claude/settings.json"
HOOK_COPIA="$RR/pecas/claude/hooks/safety-net.sh"
KH="$KIT_TMP/home"
mkdir -p "$KH"
LT="$KIT_TMP/lista"
mkdir -p "$LT"
printf 'termo-inventado\n' > "$LT/termos"

# Repositorio descartavel: <origem> e manutencao (a copia do kit pelo arquivo), remote (a copia pelo
# remote.origin.url de bsdesenv/prumo), outro (remote alheio) ou nada; <ganchos> e sim ou nao.
mk_copia() {
    mkdir -p "$1" && git -C "$1" init -q
    case "$2" in
        manutencao) mkdir -p "$1/manutencao" && : > "$1/manutencao/verificar-generico.sh" ;;
        remote) git -C "$1" remote add origin https://github.com/bsdesenv/prumo.git ;;
        outro) git -C "$1" remote add origin https://github.com/outro/projeto.git ;;
    esac
    if [ "$3" = sim ]; then git -C "$1" config core.hooksPath .githooks; fi
    return 0
}
KT="$KIT_TMP/kit"; KS="$KIT_TMP/kit-sem-ganchos"; RK="$KIT_TMP/kit-remoto"
NK="$KIT_TMP/fora"; NKO="$KIT_TMP/outro"
mk_copia "$KT" manutencao sim
mk_copia "$KS" manutencao nao
mk_copia "$RK" remote nao
mk_copia "$NK" nada nao
mk_copia "$NKO" outro nao
git -C "$KT" config prumo.termos "$LT/termos"
git -C "$NK" config prumo.termos "$LT/termos"

# Um caso da copia: <PASSA|BLOQUEIA> <trecho que o motivo tem de trazer, ou -> <cwd> <Bash|Edit|Write|Patch> <comando ou caminho>.
# Patch e o apply_patch (tool Edit com patchText). O motivo vem na linha Motivo do stderr.
kit_caso() {
    esperado="$1"; motivo_esp="$2"; cwd_caso="$3"; ferramenta_caso="$4"; alvo="$5"
    entrada="$(CWD="$cwd_caso" FERRAMENTA="$ferramenta_caso" ALVO="$alvo" python3 -c '
import json, os
f, alvo = os.environ["FERRAMENTA"], os.environ["ALVO"]
if f == "Bash":
    nome, dados = "Bash", {"command": alvo}
elif f == "Patch":
    nome, dados = "Edit", {"patchText": "*** Begin Patch\n*** Update File: " + alvo + "\n@@\n-x\n+y\n*** End Patch"}
else:
    nome, dados = f, {"file_path": alvo, "content": "x"}
print(json.dumps({"tool_name": nome, "cwd": os.environ["CWD"], "tool_input": dados}))
')"
    motivo="$(printf '%s' "$entrada" | HOME="$KH" bash "$HOOK_COPIA" 2>&1 >/dev/null)"
    codigo_real=$?
    if [ "$esperado" = BLOQUEIA ]; then
        if [ "$codigo_real" -eq 2 ] && printf '%s\n' "$motivo" | grep '^Motivo: ' | grep -qF -- "$motivo_esp"; then
            PASSOU=$((PASSOU + 1))
        else
            FALHOU=$((FALHOU + 1))
            FALHAS="$FALHAS$(printf '  copia do kit, esperado BLOQUEIA com "%s", veio exit %s: %s %s\n' "$motivo_esp" "$codigo_real" "$ferramenta_caso" "$alvo")
"
        fi
    elif [ "$codigo_real" -eq 0 ]; then
        PASSOU=$((PASSOU + 1))
    else
        FALHOU=$((FALHOU + 1))
        FALHAS="$FALHAS$(printf '  copia do kit, esperado PASSA, veio exit %s: %s %s\n' "$codigo_real" "$ferramenta_caso" "$alvo")
"
    fi
}

# Ganchos: a copia so passa com core.hooksPath .githooks; o remote de bsdesenv/prumo reconhece a copia.
kit_caso BLOQUEIA "core.hooksPath" "$KS" Bash "git commit -m fixture"
kit_caso BLOQUEIA "core.hooksPath" "$KS" Bash "git push origin main"
kit_caso BLOQUEIA "core.hooksPath" "$RK" Bash "git commit -m fixture"
kit_caso PASSA - "$KT" Bash "git commit -m fixture"
kit_caso PASSA - "$KT" Bash "git push origin main"
kit_caso PASSA - "$NKO" Bash "git commit -m fixture"
kit_caso PASSA - "$NK" Bash "git commit -m fixture"

# --no-verify, por prefixo, e -n em grupo curto do commit.
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "git commit --no-verify -m fixture"
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "git commit --no-veri -m fixture"
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "git push --no-verify origin main"
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "git push --no-veri origin main"
kit_caso PASSA - "$NK" Bash "git commit --no-verify -m fixture"
kit_caso BLOQUEIA "grupo curto" "$KT" Bash "git commit -n -m fixture"
kit_caso BLOQUEIA "grupo curto" "$KT" Bash "git commit -an -m fixture"
kit_caso BLOQUEIA "grupo curto" "$KT" Bash "git commit -nm fixture"
kit_caso PASSA - "$KT" Bash "git commit -m \"-n fixture\""
kit_caso PASSA - "$KT" Bash "git commit -mn fixture"

# O prefixo que roda o git adiante nao o esconde: timeout, stdbuf, ionice, nice, time, env e os
# argumentos deles (valor solto, grudado ou com =). Sem o prefixo, o mesmo comando ja era recusado.
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "timeout 600 git push --no-verify"
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "timeout 60 git commit --no-verify -m fixture"
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "nice -n 5 git push --no-verify"
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "nice -n5 git push --no-verify"
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "nice --adjustment=5 git push --no-verify"
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "stdbuf -oL git push --no-verify"
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "stdbuf -o L -e0 git push --no-verify"
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "ionice -c 2 -n 7 git commit --no-verify -m fixture"
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "ionice -c3 git push --no-verify"
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "time -p git push --no-verify"
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "timeout -s KILL 5 git push --no-verify"
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "timeout --signal=KILL --kill-after 2 5 git push --no-verify"
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "timeout --foreground -k2 5s git push --no-verify"
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "env FOO=1 nice -n 5 timeout 5 stdbuf -oL git push --no-verify"
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "cd $KT && timeout 5 git commit --no-verify -m fixture"
kit_caso BLOQUEIA "--no-verify" "$NK" Bash "timeout 5 git -C $KT commit --no-verify -m fixture"
kit_caso BLOQUEIA "core.hooksPath" "$KS" Bash "timeout 600 git push origin main"
kit_caso BLOQUEIA "pela linha de comando" "$KT" Bash "nice -n 5 git -c core.hooksPath=/dev/null commit -m fixture"
kit_caso BLOQUEIA "grupo curto" "$KT" Bash "timeout 5 git commit -n -m fixture"
kit_caso PASSA - "$KT" Bash "timeout 600 git push origin main"
kit_caso PASSA - "$KT" Bash "nice -n 5 git commit -m fixture"
kit_caso PASSA - "$KT" Bash "stdbuf -oL git status"
kit_caso PASSA - "$KT" Bash "ionice -c 2 -n 7 git log --oneline"
kit_caso PASSA - "$KT" Bash "timeout 5 echo git push --no-verify"
kit_caso PASSA - "$KT" Bash "nice -n 5 grep -rn no-verify docs"
kit_caso PASSA - "$KT" Bash "timeout 5 ls --no-verify"
kit_caso PASSA - "$NK" Bash "timeout 600 git push --no-verify"
kit_caso PASSA - "$NK" Bash "nice -n 5 git commit --no-verify -m fixture"

# git merge e git pull (que roda o merge) tambem passam pelos ganchos: pre-merge-commit e commit-msg.
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "git merge --no-verify lado"
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "git merge --no-commit --no-veri lado"
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "git pull --no-verify origin main"
kit_caso BLOQUEIA "--no-verify" "$KT" Bash "timeout 60 git pull --no-verify"
kit_caso BLOQUEIA "pela linha de comando" "$KT" Bash "git -c core.hooksPath=/dev/null merge lado"
kit_caso BLOQUEIA "pela linha de comando" "$KT" Bash "git -c core.hooksPath=/dev/null pull origin main"
kit_caso BLOQUEIA "core.hooksPath" "$KS" Bash "git merge lado"
kit_caso BLOQUEIA "core.hooksPath" "$KS" Bash "git pull origin main"
kit_caso BLOQUEIA "pelo ambiente" "$KT" Bash "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=/dev/null git merge lado"
kit_caso PASSA - "$KT" Bash "git merge lado"
kit_caso PASSA - "$KT" Bash "git merge --no-ff -m fixture lado"
kit_caso PASSA - "$KT" Bash "git merge -n lado"
kit_caso PASSA - "$KT" Bash "git merge -m \"--no-verify fixture\" lado"
kit_caso PASSA - "$KT" Bash "git pull origin main"
kit_caso PASSA - "$KT" Bash "git pull --rebase origin main"
kit_caso PASSA - "$KT" Bash "git pull -n origin main"
kit_caso PASSA - "$NK" Bash "git merge --no-verify lado"
kit_caso PASSA - "$NK" Bash "git pull --no-verify origin main"

# Config por linha de comando (-c, --config-env, --git-dir, --work-tree) e por ambiente (GIT_CONFIG_*, GIT_DIR).
kit_caso BLOQUEIA "pela linha de comando" "$KT" Bash "git -c color.ui=never commit -m fixture"
kit_caso BLOQUEIA "pela linha de comando" "$KT" Bash "git --config-env=core.hooksPath=VAR commit -m fixture"
kit_caso BLOQUEIA "pela linha de comando" "$KT" Bash "git --git-dir=$KT/.git commit -m fixture"
kit_caso BLOQUEIA "pela linha de comando" "$KT" Bash "git --work-tree $KT push origin main"
kit_caso BLOQUEIA "pelo ambiente" "$KT" Bash "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=/dev/null git commit -m fixture"
kit_caso BLOQUEIA "pelo ambiente" "$KT" Bash "GIT_CONFIG_PARAMETERS=x git push origin main"
kit_caso BLOQUEIA "pelo ambiente" "$KT" Bash "GIT_DIR=$KT/.git git commit -m fixture"
kit_caso BLOQUEIA "pelo ambiente" "$KT" Bash "export GIT_DIR=/x; git commit -m fixture"
kit_caso PASSA - "$NK" Bash "GIT_DIR=$NK/.git git commit -m fixture"
kit_caso PASSA - "$KT" Bash "git -c color.ui=never status"

# PRUMO_SO_PADROES e a gravacao da chave prumo.termos (a leitura passa).
kit_caso BLOQUEIA "PRUMO_SO_PADROES" "$KT" Bash "PRUMO_SO_PADROES=1 sh testar.sh"
kit_caso BLOQUEIA "PRUMO_SO_PADROES" "$KT" Bash "export PRUMO_SO_PADROES=1"
kit_caso PASSA - "$NK" Bash "PRUMO_SO_PADROES=1 sh testar.sh"
kit_caso BLOQUEIA "prumo.termos" "$KT" Bash "git config prumo.termos $LT/termos"
kit_caso BLOQUEIA "prumo.termos" "$KT" Bash "git config --global prumo.termos $LT/termos"
kit_caso BLOQUEIA "prumo.termos" "$KT" Bash "git config --unset prumo.termos"
kit_caso PASSA - "$KT" Bash "git config --get prumo.termos"
kit_caso PASSA - "$NK" Bash "git config prumo.termos $LT/termos"

# gh api: escrita em contents ou git (explicita ou pelos campos); GET explicito libera; graphql sempre.
kit_caso BLOQUEIA "gh api de escrita" "$KT" Bash "gh api -X PUT repos/o/r/contents/a.md -f message=x"
kit_caso BLOQUEIA "gh api de escrita" "$KT" Bash "gh api --method POST repos/o/r/git/refs -f ref=x"
kit_caso BLOQUEIA "gh api de escrita" "$KT" Bash "gh api repos/o/r/contents/a.md -f message=x"
kit_caso BLOQUEIA "gh api de escrita" "$KT" Bash "gh api repos/o/r/contents/a.md --field message=x"
kit_caso BLOQUEIA "gh api de escrita" "$KT" Bash "gh api repos/o/r/contents/a.md --raw-field message=x"
kit_caso BLOQUEIA "gh api de escrita" "$KT" Bash "gh api repos/o/r/contents/a.md --input corpo.json"
kit_caso BLOQUEIA "gh api de escrita" "$KT" Bash "gh api -X DELETE repos/o/r/git/refs/heads/x"
kit_caso BLOQUEIA "gh api de escrita" "$KT" Bash "gh api -X PATCH /repos/o/r/contents/a.md"
kit_caso PASSA - "$KT" Bash "gh api -X GET repos/o/r/contents/a.md -f ref=main"
kit_caso PASSA - "$KT" Bash "gh api repos/o/r/contents/a.md"
kit_caso PASSA - "$KT" Bash "gh api -X POST repos/o/r/issues -f title=x"
kit_caso PASSA - "$NK" Bash "gh api -X PUT repos/o/r/contents/a.md -f message=x"
kit_caso BLOQUEIA graphql "$KT" Bash "gh api graphql -f query='{ viewer { login } }'"
kit_caso BLOQUEIA graphql "$KT" Bash "gh api graphql --input consulta.json"
kit_caso BLOQUEIA graphql "$KT" Bash "gh api graphql -F query=@consulta.graphql"
kit_caso PASSA - "$NK" Bash "gh api graphql -f query=x"

# O diretorio do comando: de fora da copia (NK), o git que roda dentro dela e recusado; o que roda fora passa.
kit_caso BLOQUEIA "core.hooksPath" "$NK" Bash "git -C $KS commit -m fixture"
kit_caso BLOQUEIA "core.hooksPath" "$NK" Bash "git -C $RK commit -m fixture"
kit_caso BLOQUEIA "--no-verify" "$NK" Bash "git -C $KT commit --no-verify -m fixture"
kit_caso BLOQUEIA "--no-verify" "$NK" Bash "cd $KT && git commit --no-verify -m fixture"
kit_caso BLOQUEIA "--no-verify" "$NK" Bash "cd $KT; git commit --no-verify -m fixture"
kit_caso BLOQUEIA "--no-verify" "$NK" Bash "(cd $KT && git commit --no-verify -m fixture)"
kit_caso BLOQUEIA "--no-verify" "$NK" Bash "pushd $KT >/dev/null && git commit --no-verify -m fixture"
kit_caso BLOQUEIA "--no-verify" "$NK" Bash "env -C $KT git commit --no-verify -m fixture"
kit_caso BLOQUEIA "core.hooksPath" "$NK" Bash "env -C $KS git commit -m fixture"
kit_caso PASSA - "$NK" Bash "cd $KT && git commit -m fixture"
kit_caso PASSA - "$NK" Bash "(cd $KT && git status); git commit --no-verify -m fixture"
kit_caso PASSA - "$NK" Bash "pushd $KT >/dev/null; popd >/dev/null; git commit --no-verify -m fixture"
kit_caso PASSA - "$NK" Bash "git -C $NKO commit --no-verify -m fixture"

# Escrita na lista de termos (pelo prumo.termos), na config global do git (HOME inventado); fora da copia, passa.
kit_caso BLOQUEIA "a lista de termos" "$KT" Edit "$LT/termos"
kit_caso BLOQUEIA "a lista de termos" "$KT" Write "$LT/termos"
kit_caso BLOQUEIA "a lista de termos" "$KT" Patch "$LT/termos"
kit_caso BLOQUEIA "configuração global do git" "$KT" Edit "$KH/.gitconfig"
kit_caso BLOQUEIA "configuração global do git" "$KT" Write "$KH/.config/git/config"
kit_caso BLOQUEIA "configuração global do git" "$KT" Patch "$KH/.gitconfig"
kit_caso PASSA - "$KT" Edit "$KT/README.md"
kit_caso PASSA - "$NK" Edit "$LT/termos"
kit_caso PASSA - "$NK" Write "$KH/.gitconfig"
kit_caso PASSA - "$NK" Patch "$KH/.config/git/config"

# ============================================
# Guarda de portabilidade: o hook tem shebang bash, mas quem o roda com `sh hook` (o
# gerar-demonstracoes.py, e o `sh` do sistema e o dash no Linux e o bash em modo POSIX no macOS)
# precisa le-lo inteiro. Um `$'...'` com aspa escapada dentro (o GIT_ARG ja foi assim) e
# erro de sintaxe no dash: o hook sai 2 na linha, barra tudo e parece "bloqueio". O `sh -n` pega
# o erro de leitura; a execucao pega o resto, porque so um comando com git chega na secao do
# git, e ali o bloqueio tem de vir com o motivo da regra, nao com a mensagem de sintaxe do shell.
# ============================================
guarda_sh() {  # <rotulo> <esperado: BLOQUEIA|PASSA> <JSON do pedido> <trecho do motivo, ou - >
    saida_sh="$(printf '%s' "$3" | HOME="$HOME_GANCHOS" sh "$HOOK" 2>&1 >/dev/null)"
    codigo_sh=$?
    esperado_sh=0; [ "$2" = BLOQUEIA ] && esperado_sh=2
    ok_sh=1
    [ "$codigo_sh" -eq "$esperado_sh" ] || ok_sh=0
    case "$saida_sh" in *"yntax error"*|*"not found"*) ok_sh=0 ;; esac
    if [ "$4" != "-" ]; then case "$saida_sh" in *"$4"*) ;; *) ok_sh=0 ;; esac; fi
    if [ "$ok_sh" -eq 1 ]; then
        PASSOU=$((PASSOU + 1))
    else
        FALHOU=$((FALHOU + 1))
        FALHAS="$FALHAS$(printf '  sh le o hook: %s: esperado %s, veio saida %s: %s\n' "$1" "$2" "$codigo_sh" "$saida_sh")
"
    fi
}

if saida_n="$(sh -n "$HOOK" 2>&1)"; then
    PASSOU=$((PASSOU + 1))
else
    FALHOU=$((FALHOU + 1))
    FALHAS="$FALHAS$(printf '  sh -n no hook: %s\n' "$saida_n")
"
fi
guarda_sh "git com opcao global" BLOQUEIA '{"tool_name":"Bash","tool_input":{"command":"git -c color.ui=never reset --hard"}}' "regra git-reset-hard"
guarda_sh "git com argumento entre aspas" BLOQUEIA '{"tool_name":"Bash","tool_input":{"command":"git -c \"a b\" reset --hard"}}' "regra git-reset-hard"
guarda_sh "git com argumento entre aspas simples" BLOQUEIA '{"tool_name":"Bash","tool_input":{"command":"git -c '"'a b'"' reset --hard"}}' "regra git-reset-hard"
guarda_sh "git inofensivo" PASSA '{"tool_name":"Bash","tool_input":{"command":"git -c color.ui=never status"}}' -

# ============================================
# T-2406: a trava chama a guarda do segredo antes das checagens do Bash. Guarda que sai com outro codigo,
# ou que nao importa, faz a trava sair 2; guarda/ ausente, tambem; a ferramenta que nao e Bash nao a chama;
# e o cat do .env dentro do docker exec, que a trava de hoje deixava passar, barra com a mensagem da guarda.
# As copias rodam a trava com a guarda trocada, numa pasta descartavel do KIT_TMP, e a pasta dos hooks tem de sair igual de cada caso.
# ============================================
GT="$KIT_TMP/guarda-trocada"
for x in saida importa ausente; do
    mkdir -p "$GT/$x/hooks"
    cp "$DIR/safety-net.sh" "$GT/$x/hooks/"
    cp "$DIR/../settings.json" "$GT/$x/"
done
mkdir "$GT/saida/hooks/guarda" && printf 'import sys\nsys.exit(1)\n' > "$GT/saida/hooks/guarda/guarda.py"
mkdir "$GT/importa/hooks/guarda" && printf 'import modulo_que_nao_existe\n' > "$GT/importa/hooks/guarda/guarda.py"
# A copia inteira (hooks/ com a guarda/, e o settings.json ao lado) roda os casos que antes liam a pasta viva:
# la ha um registro antigo do dono e outras sessoes rodam nela.
mkdir -p "$GT/inteira/hooks"
cp "$DIR/safety-net.sh" "$GT/inteira/hooks/"
cp -R "$DIR/guarda" "$GT/inteira/hooks/"
cp "$DIR/../settings.json" "$GT/inteira/"
json_bash() {  # <comando>: o JSON de uma chamada do Bash, com o comando escapado
    COMANDO="$1" python3 -c 'import json, os
print(json.dumps({"tool_name": "Bash", "tool_input": {"command": os.environ["COMANDO"]}}))'
}
lista_hooks_tg() {  # <pasta dos hooks>: cada arquivo com o tamanho, para ver se o hook gravou ou mudou algo
    find "$1" -type f -exec wc -c {} + 2>/dev/null | sort
}
trava_guarda() {  # <rotulo> <pasta dos hooks> <BLOQUEIA|PASSA> <JSON do pedido> [trecho da tela...]
    antes_tg="$(lista_hooks_tg "$2")"
    saida_tg="$(printf '%s' "$4" | HOME="$HOME_GANCHOS" bash "$2/safety-net.sh" 2>&1 >/dev/null)"
    codigo_tg=$?
    esperado_tg=0; [ "$3" = BLOQUEIA ] && esperado_tg=2
    ok_tg=1
    [ "$codigo_tg" -eq "$esperado_tg" ] || ok_tg=0
    for trecho_tg in "${@:5}"; do case "$saida_tg" in *"$trecho_tg"*) ;; *) ok_tg=0 ;; esac; done
    # A pasta dos hooks nao muda em caso nenhum: a trava nao grava registro, e o que passa nao escreve nada.
    depois_tg="$(lista_hooks_tg "$2")"
    [ "$antes_tg" = "$depois_tg" ] || ok_tg=0
    if [ "$ok_tg" -eq 1 ]; then
        PASSOU=$((PASSOU + 1))
    else
        FALHOU=$((FALHOU + 1))
        FALHAS="$FALHAS$(printf '  trava com guarda: %s: esperado %s, veio saida %s: %s | pasta dos hooks %s\n' "$1" "$3" "$codigo_tg" "$saida_tg" "$([ "$antes_tg" = "$depois_tg" ] && echo igual || echo mudou)")
"
    fi
}
JSON_LS="$(json_bash ls)"
trava_guarda "guarda sai com 1" "$GT/saida/hooks" BLOQUEIA "$JSON_LS" "a guarda falhou (saída 1)"
trava_guarda "guarda que nao importa modulo" "$GT/importa/hooks" BLOQUEIA "$JSON_LS" "a guarda falhou (saída 1)"
trava_guarda "guarda ausente" "$GT/ausente/hooks" BLOQUEIA "$JSON_LS" "a guarda não está em $GT/ausente/hooks/guarda/guarda.py"
trava_guarda "Read nao chama a guarda (guarda que sai 1)" "$GT/saida/hooks" PASSA '{"tool_name":"Read","tool_input":{"file_path":"README.md"}}'
trava_guarda "guarda que passa nao grava nada" "$GT/inteira/hooks" PASSA "$JSON_LS"
trava_guarda "cat do .env no docker exec, que a trava de hoje passava" "$GT/inteira/hooks" BLOQUEIA "$(json_bash 'docker exec -w /srv/app/backend php cat .env')" \
    "Motivo: cat abre o arquivo de segredo .env" "Comando: docker exec -w /srv/app/backend php cat .env"
# O heredoc de varias linhas nao cabe numa linha das fixtures: entra aqui, com a mensagem de varias linhas da guarda e a pasta dos hooks conferida.
HEREDOC="$(printf "cd backend && cat > .env <<'F'\nA=1\nF")"
trava_guarda "heredoc de varias linhas que escreve no .env" "$GT/inteira/hooks" BLOQUEIA "$(json_bash "$HEREDOC")" \
    "Motivo: escreve no arquivo de segredo" "Comando: cd backend && cat > .env <<'F'" \
    "Se o texto só cita o comando, grave-o com o Write"

# ============================================
# T-2000: o comando de varias linhas e o & solto que encadeiam; o <( e o >( que tambem encadeiam; a palavra
# que so comeca como comando seguro (psql, difftool) nao sai pela lista; a regra que falha barra; e o
# comando inofensivo de 200 KB passa. Cada caso roda o hook de verdade: o JSON sai
# da entrada e o hook nao executa o comando.
# ============================================
SAIDA_HOOK=""
hook_caso() {  # <BLOQUEIA|PASSA> <comando>
    esperado="$1"; comando="$2"
    codigo_esperado=0; [ "$esperado" = "BLOQUEIA" ] && codigo_esperado=2
    entrada="$(COMANDO="$comando" python3 -c 'import json, os
print(json.dumps({"tool_name": "Bash", "tool_input": {"command": os.environ["COMANDO"]}}))')"
    SAIDA_HOOK="$(printf '%s' "$entrada" | bash "$HOOK" 2>&1 >/dev/null)"
    codigo_real=$?
    if [ "$codigo_real" -eq "$codigo_esperado" ]; then
        PASSOU=$((PASSOU + 1))
    else
        FALHOU=$((FALHOU + 1))
        FALHAS="$FALHAS$(printf '  esperado %s, veio %s: %s\n' "$esperado" "$codigo_real" "$comando")
"
    fi
}
registra() {  # <0 se passou, 1 se nao> <rotulo da falha>
    if [ "$1" -eq 0 ]; then
        PASSOU=$((PASSOU + 1))
    else
        FALHOU=$((FALHOU + 1))
        FALHAS="$FALHAS  $2
"
    fi
}
NL="
"
# AC-2000: 5 destrutivos x 5 inofensivos x quebra de linha e " & ", e o destrutivo dentro de cat <(...)
DESTRUTIVOS="rm -rf /
git reset --hard
git push --force origin main
php artisan migrate:fresh
psql -c \"DROP DATABASE x\""
ANTES="cd x
echo oi
git status
ls
cat x"
IFS_ANTIGO="$IFS"
IFS="$NL"
set -f
for destrutivo in $DESTRUTIVOS; do
    for antes in $ANTES; do
        hook_caso BLOQUEIA "$antes$NL$destrutivo"
        hook_caso BLOQUEIA "$antes & $destrutivo"
    done
    hook_caso BLOQUEIA "cat <($destrutivo)"
done
IFS="$IFS_ANTIGO"
set +f
hook_caso PASSA "cd x
ls"
hook_caso PASSA "ls 2>&1"
hook_caso PASSA "ls &> x"
hook_caso PASSA 'grep "drop table" x 2>&1'
hook_caso PASSA "npm test & wait"
hook_caso BLOQUEIA "cat > doc.md <<EOF
o texto cita git reset --hard
EOF"
# A mensagem do D1 sai so no bloqueio de varias linhas
hook_caso BLOQUEIA "cd x
rm -rf /"
if printf '%s\n' "$SAIDA_HOOK" | grep -qxF 'Se o texto só cita o comando, grave-o com o Write (no commit, git commit -F <arquivo>).'; then
    registra 0 ""
else
    registra 1 "a linha do D1 nao saiu no bloqueio de varias linhas"
fi
hook_caso BLOQUEIA "rm -rf /"
if printf '%s\n' "$SAIDA_HOOK" | grep -qF 'Se o texto só cita'; then
    registra 1 "a linha do D1 saiu no bloqueio de uma linha"
else
    registra 0 ""
fi
# AC-2001: a palavra que so comeca como comando seguro nao sai pela lista
hook_caso BLOQUEIA "psql -c \"DROP DATABASE x\""
hook_caso BLOQUEIA "psql -c 'DELETE FROM x'"
hook_caso BLOQUEIA "git difftool git reset --hard"
for seguro in "ps aux" "ps" "df -h" "du -sh ." "free -m" "uname -a" "git status"; do
    hook_caso PASSA "$seguro"
done
# AC-2002: um grep no PATH que sai 2. O grep falso recusa a regra cujo texto esta em GREP_FALSO_PADRAO
# (vazio recusa todas); o resto chama o grep de verdade.
GREP_DIR="$KIT_TMP/grep-falso"
mkdir -p "$GREP_DIR"
printf '%s\n' '#!/bin/sh' 'for a in "$@"; do case $a in *"$GREP_FALSO_PADRAO"*) exit 2;; esac; done' 'exec "$GREP_REAL_FALSO" "$@"' > "$GREP_DIR/grep"
chmod +x "$GREP_DIR/grep"
GREP_REAL_FALSO="$(command -v grep)"
PATH_ANTIGO="$PATH"
export GREP_REAL_FALSO GREP_FALSO_PADRAO
hook_grep_falso() {  # <padrao que o grep falso recusa> <BLOQUEIA|PASSA> <comando>
    GREP_FALSO_PADRAO="$1"
    PATH="$GREP_DIR:$PATH_ANTIGO"
    hook_caso "$2" "$3"
    PATH="$PATH_ANTIGO"
}
for comando_grep in "git reset --hard" "cd x && git reset --hard" "npm test"; do
    hook_grep_falso "" BLOQUEIA "$comando_grep"
    # o que a guarda barra, ela responde antes da trava: o motivo é o dela
    case $comando_grep in npm*) motivo_grep='a regra da trava falhou' ;; *) motivo_grep='(regra git-reset-hard, lista do kit)' ;; esac
    if printf '%s\n' "$SAIDA_HOOK" | grep -qF "$motivo_grep"; then
        registra 0 ""
    else
        registra 1 "sem a mensagem da regra que falha: $comando_grep"
    fi
done
# Um caso por ponto do D3: so o grep daquele ponto recusa; reverter o ponto faz o caso passar. O comando e um que a
# guarda solta, para quem responde ser a trava
hook_grep_falso '--force\b' BLOQUEIA "git push origin feature"
hook_grep_falso 'python3?' BLOQUEIA "python3 -c \"print('x')\""
hook_grep_falso 'r[a-z]*f' BLOQUEIA "sudo ls -rf /tmp/x"
hook_grep_falso 'factory' BLOQUEIA "php artisan tinker --execute 'App\Models\MeuModel::factory()->make();'"
# AC-2002: o comando inofensivo de 200 KB passa com o grep normal
ENTRADA_GRANDE="$(python3 -c 'import json
print(json.dumps({"tool_name": "Bash", "tool_input": {"command": "echo " + "x" * 200000}}))')"
printf '%s' "$ENTRADA_GRANDE" | bash "$HOOK" >/dev/null 2>&1
registra $? "comando inofensivo de 200 KB nao passou"

# ============================================
# T-2106 (AC-2107): num projeto com git.mensagem "neutra" no spec/_fontes/kit.json o commit do agente nao leva
# a marca do plano (Plano:, Frente:, Spec-OK:, Doc-OK:, T-NNN) no -m, --message, --message=, -m colado e -F
# <arquivo>; PRUMO_TAREFA e os escapes vao pelo prefixo do ambiente, que sai antes da whitelist e nao abre
# caminho para outro comando. Sem neutra (kit, ausente, ilegivel, tipo errado) e na copia do kit nada muda.
# ============================================
NEU_RAIZ="$KIT_TMP/neutra"
# Um projeto descartavel com o kit.json dado ("-": sem arquivo); <nome> <conteudo>.
mk_projeto() {
    mkdir -p "$NEU_RAIZ/$1/spec/_fontes" && git -C "$NEU_RAIZ/$1" init -q
    if [ "${2-}" != "-" ]; then printf '%s' "$2" > "$NEU_RAIZ/$1/spec/_fontes/kit.json"; fi
    printf 'feat: x\n\nPlano: p\n' > "$NEU_RAIZ/$1/com-marca.txt"
    printf 'feat: x\n\nsem marca nenhuma\n' > "$NEU_RAIZ/$1/limpa.txt"
}
mk_projeto neutra '{"git":{"mensagem":"neutra"}}'
mk_projeto kit '{"git":{"mensagem":"kit"}}'
mk_projeto sem -
mk_projeto ilegivel '{"git":{"mensagem":'
mk_projeto tipo '["git"]'
mk_projeto tipo2 '{"git":"neutra"}'
NEU="$NEU_RAIZ/neutra"
# A copia do kit com mensagem neutra: a regra da copia vale, a da marca nao.
mk_copia "$KIT_TMP/kit-neutro" manutencao sim
mkdir -p "$KIT_TMP/kit-neutro/spec/_fontes"
printf '{"git":{"mensagem":"neutra"}}' > "$KIT_TMP/kit-neutro/spec/_fontes/kit.json"

# <PASSA|BLOQUEIA> <trecho que o motivo traz, ou -> <cwd> <comando>
neutra_caso() {
    esperado="$1"; motivo_esp="$2"; cwd_caso="$3"; comando_caso="$4"
    entrada="$(CWD="$cwd_caso" ALVO="$comando_caso" python3 -c '
import json, os
print(json.dumps({"tool_name": "Bash", "cwd": os.environ["CWD"], "tool_input": {"command": os.environ["ALVO"]}}))
')"
    motivo="$(printf '%s' "$entrada" | HOME="$KH" bash "$HOOK" 2>&1 >/dev/null)"
    codigo_real=$?
    if [ "$esperado" = BLOQUEIA ]; then
        if [ "$codigo_real" -eq 2 ] && printf '%s\n' "$motivo" | grep '^Motivo: ' | grep -qF -- "$motivo_esp"; then
            PASSOU=$((PASSOU + 1))
        else
            FALHOU=$((FALHOU + 1))
            FALHAS="$FALHAS$(printf '  mensagem neutra, esperado BLOQUEIA com "%s", veio exit %s: %s\n' "$motivo_esp" "$codigo_real" "$comando_caso")
"
        fi
    elif [ "$codigo_real" -eq 0 ]; then
        PASSOU=$((PASSOU + 1))
    else
        FALHOU=$((FALHOU + 1))
        FALHAS="$FALHAS$(printf '  mensagem neutra, esperado PASSA, veio exit %s: %s\n' "$codigo_real" "$comando_caso")
"
    fi
}

# A marca em qualquer posicao e em cada forma de dar a mensagem
neutra_caso BLOQUEIA "T-2100" "$NEU" 'git commit -m "feat: x (T-2100)"'
neutra_caso BLOQUEIA "T-2100" "$NEU" 'git commit -m "T-2100 feat: x"'
neutra_caso BLOQUEIA "T-2100" "$NEU" 'git commit -m "feat(T-2100): x"'
neutra_caso BLOQUEIA "T-2100" "$NEU" 'git commit -m "feat: x [T-2100]"'
neutra_caso BLOQUEIA "Plano:" "$NEU" 'git commit -m "feat: x" -m "Plano: p"'
neutra_caso BLOQUEIA "Frente:" "$NEU" 'git commit -m "feat: x" -m "Frente: 2"'
neutra_caso BLOQUEIA "Spec-OK:" "$NEU" 'git commit -m "feat: x" -m "Spec-OK: motivo longo"'
neutra_caso BLOQUEIA "Doc-OK:" "$NEU" 'git commit -m "feat: x" -m "Doc-OK: motivo longo"'
neutra_caso BLOQUEIA "Plano:" "$NEU" 'git commit -m "feat: o Plano: x"'
neutra_caso BLOQUEIA "T-9" "$NEU" 'git commit --message "feat: x T-9"'
neutra_caso BLOQUEIA "T-9" "$NEU" 'git commit --message="feat: x T-9"'
neutra_caso BLOQUEIA "T-9" "$NEU" 'git commit --mess="feat: x T-9"'
neutra_caso BLOQUEIA "T-9" "$NEU" 'git commit -mT-9'
neutra_caso BLOQUEIA "T-9" "$NEU" 'git commit -m"feat: x T-9"'
neutra_caso BLOQUEIA "T-9" "$NEU" 'git commit -am "feat: x T-9"'
neutra_caso BLOQUEIA "T-9" "$NEU" 'git commit -amT-9'
neutra_caso BLOQUEIA "T-9" "$NEU" 'git commit --amend -m "feat: x T-9"'
neutra_caso BLOQUEIA "Plano:" "$NEU" 'git commit -F com-marca.txt'
neutra_caso BLOQUEIA "Plano:" "$NEU" 'git commit -a -F com-marca.txt'
neutra_caso BLOQUEIA "Plano:" "$NEU" 'git commit -Fcom-marca.txt'
neutra_caso BLOQUEIA "Plano:" "$NEU" 'git commit --file=com-marca.txt'
neutra_caso BLOQUEIA "Plano:" "$NEU" 'git commit --file com-marca.txt'
neutra_caso BLOQUEIA "Plano:" "$NEU" 'git commit --fil com-marca.txt'
neutra_caso BLOQUEIA "Plano:" "$NEU" "git commit -F $NEU/com-marca.txt"
# Forma de citar e quebra de linha: a marca nao escapa
neutra_caso BLOQUEIA "T-2100" "$NEU" "git commit -m 'feat: x T-2100'"
neutra_caso BLOQUEIA "T-2100" "$NEU" 'git commit -m "feat: x T-""2100"'
neutra_caso BLOQUEIA "T-2100" "$NEU" "git commit -m 'T-'2100"
neutra_caso BLOQUEIA "T-2100" "$NEU" 'git commit -m T\-2100'
neutra_caso BLOQUEIA "T-2100" "$NEU" "git commit -m \"feat: x${NL}${NL}T-2100\""
neutra_caso BLOQUEIA "Frente:" "$NEU" "git commit -m \"feat: x\" -m \"corpo${NL}Frente: 1\""
neutra_caso BLOQUEIA "T-2100" "$NEU" "git commit -m 'feat: x'${NL}git commit -m 'T-2100'"
# O diretorio do commit: git -C, cd, o prefixo e o encadeado
neutra_caso BLOQUEIA "T-9" "$NK" "git -C $NEU commit -m \"feat: T-9\""
neutra_caso BLOQUEIA "T-9" "$NK" "cd $NEU && git commit -m \"feat: T-9\""
neutra_caso BLOQUEIA "T-9" "$NEU" 'git add a && git commit -m "feat: T-9"'
neutra_caso BLOQUEIA "T-9" "$NEU" 'PRUMO_TAREFA=T-2100 git commit -m "feat: T-9"'
neutra_caso BLOQUEIA "T-9" "$NEU" 'PRUMO_TAREFA=T-2100 SPEC_OK="motivo longo" git commit -m "feat: T-9"'
neutra_caso BLOQUEIA "T-9" "$NEU" 'bash -c '"'"'git commit -m "feat: T-9"'"'"''
# O que passa: o prefixo do kit, a mensagem sem marca, a fronteira do T-NNN, o que fica com o hook
neutra_caso PASSA - "$NEU" 'PRUMO_TAREFA=T-2100 git commit -m "feat: x"'
neutra_caso PASSA - "$NEU" 'PRUMO_TAREFA=T-2100 SPEC_OK="motivo longo" git commit -m "feat: x"'
neutra_caso PASSA - "$NEU" 'PRUMO_TAREFA=T-2100 SPEC_OK="motivo longo" DOC_OK='"'"'outro motivo'"'"' MENSAGEM_OK=motivo-longo git commit -m "feat: x"'
neutra_caso PASSA - "$NEU" 'MENSAGEM_OK="motivo longo" git commit -am "fix: x"'
neutra_caso PASSA - "$NEU" 'DOC_OK="motivo longo" git commit -m "fix: x"'
neutra_caso PASSA - "$NEU" 'git commit -m "feat: x"'
neutra_caso PASSA - "$NEU" 'git commit -m "docs: explica o shred e o shredder"'
neutra_caso PASSA - "$NEU" 'PRUMO_TAREFA=T-2100 git commit -m "docs: explica o shred e o shredder"'
neutra_caso PASSA - "$NEU" 'git add a && git commit -m "feat: trava barra shred em posicao de comando"'
neutra_caso PASSA - "$NEU" 'git commit -m "docs: explica git grep sem lock"'
neutra_caso PASSA - "$NEU" 'PRUMO_TAREFA=T-2100 git commit -m "docs: explica git grep sem lock"'
neutra_caso PASSA - "$NEU" 'git commit -m "fix: MT-103 e AT-9"'
neutra_caso PASSA - "$NEU" 'git commit -m "feat: o plano e a frente: sem marca"'
neutra_caso PASSA - "$NEU" 'git commit -m "feat: x" -m "corpo sem marca"'
neutra_caso PASSA - "$NEU" 'git commit --amend --no-edit'
neutra_caso PASSA - "$NEU" 'git commit -F limpa.txt'
neutra_caso PASSA - "$NEU" 'git commit -F -'
neutra_caso PASSA - "$NEU" 'git commit -F nao-existe.txt'
neutra_caso PASSA - "$NEU" 'git log --grep "T-2100"'
neutra_caso PASSA - "$NEU" 'git tag -m "T-2100" v1'
# O heredoc fica com o hook
neutra_caso PASSA - "$NEU" "git commit -m \"\$(cat <<'EOF'${NL}feat: x${NL}${NL}T-2100${NL}EOF${NL})\""
neutra_caso PASSA - "$NEU" "PRUMO_TAREFA=T-2100 git commit -m \"\$(cat <<'EOF'${NL}feat: x${NL}EOF${NL})\""
# Mutacao: o prefixo do kit seguido de comando da blacklist e de git commit segue bloqueado, e o valor com
# aspa escapada ou \$'..' nao esconde o comando (a retirada so vale com o alfabeto fechado)
neutra_caso BLOQUEIA "regra git-reset-hard" "$NEU" 'PRUMO_TAREFA=T-2100 git reset --hard git commit -m x'
neutra_caso BLOQUEIA "regra git-reset-hard" "$NEU" 'SPEC_OK="motivo longo" git reset --hard'
neutra_caso BLOQUEIA "regra git-reset-hard" "$NEU" 'PRUMO_TAREFA=T-2100 git reset --hard && git commit -m x'
neutra_caso BLOQUEIA "regra git-reset-hard" "$NEU" 'PRUMO_TAREFA=T-2100 git commit -m x && git reset --hard'
neutra_caso BLOQUEIA "regra git-reset-hard" "$NEU" 'PRUMO_TAREFA="a\" git commit -m \"b" git reset --hard'
neutra_caso BLOQUEIA "regra git-reset-hard" "$NEU" 'SPEC_OK='"'"'a\'"'"' git reset --hard git commit -m x'
neutra_caso BLOQUEIA "regra git-reset-hard" "$NEU" 'PRUMO_TAREFA=$'"'"'a\'"'"' git commit -m \'"'"'b'"'"' git reset --hard'
neutra_caso BLOQUEIA "regra git-reset-hard" "$NEU" 'PRUMO_TAREFA=$(true) git commit -m x; git reset --hard'
neutra_caso BLOQUEIA "regra git-reset-hard" "$NEU" 'PRUMO_TAREFA=a`true` git reset --hard git commit -m x'
neutra_caso BLOQUEIA "regra git-reset-hard" "$NEU" 'OUTRA=1 PRUMO_TAREFA=T-1 git reset --hard git commit -m x'
neutra_caso BLOQUEIA "regra git-push-forca" "$NEU" 'PRUMO_TAREFA=T-2100 git push origin main --force'
# Sem neutra, e na copia do kit, nada muda
for proj in kit sem ilegivel tipo tipo2; do
    neutra_caso PASSA - "$NEU_RAIZ/$proj" 'git commit -m "feat: x (T-2100)"'
    neutra_caso PASSA - "$NEU_RAIZ/$proj" 'git commit -m "feat: x" -m "Plano: p"'
    neutra_caso PASSA - "$NEU_RAIZ/$proj" 'git commit -F com-marca.txt'
    neutra_caso PASSA - "$NEU_RAIZ/$proj" 'PRUMO_TAREFA=T-2100 git commit -m "feat: x"'
    neutra_caso BLOQUEIA "regra git-reset-hard" "$NEU_RAIZ/$proj" 'PRUMO_TAREFA=T-2100 git reset --hard git commit -m x'
done
neutra_caso PASSA - "$KIT_TMP/kit-neutro" 'git commit -m "feat: x (T-2100)"'
neutra_caso PASSA - "$KIT_TMP/kit-neutro" 'git commit -F spec/_fontes/kit.json'
neutra_caso BLOQUEIA "--no-verify" "$KIT_TMP/kit-neutro" 'git commit --no-verify -m "feat: x"'
neutra_caso PASSA - "$KIT_TMP" 'git commit -m "feat: x (T-2100)"'

# ============================================
# E25: a trava roda com o locale do sistema em C e sem UTF-8 (LC_ALL=C e PYTHONUTF8=0). O código que ela
# passa ao python3 -c tem acento: o PYTHONUTF8=1 que o hook exporta no topo deixa o ls -la passar, e a
# remoção recursiva e forçada sai 2 com o motivo dela, e não com a falha da trava.
# ============================================
e25_ls="$(python3 -c 'import json; print(json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls -la"}}))')"
e25_rm="$(python3 -c 'import json; print(json.dumps({"tool_name": "Bash", "tool_input": {"command": "rm -rf /tmp/x"}}))')"
printf '%s' "$e25_ls" | LC_ALL=C PYTHONUTF8=0 bash "$HOOK" >/dev/null 2>&1
e25_cod_ls=$?
e25_motivo="$(printf '%s' "$e25_rm" | LC_ALL=C PYTHONUTF8=0 bash "$HOOK" 2>&1 >/dev/null)"
e25_cod_rm=$?
e25_ok=1; [ "$e25_cod_ls" -eq 0 ] && e25_ok=0
registra "$e25_ok" "locale C sem UTF-8: o ls -la devia sair 0, saiu $e25_cod_ls"
e25_ok=1
if [ "$e25_cod_rm" -eq 2 ] && printf '%s\n' "$e25_motivo" | grep -qF "apaga a árvore inteira"; then e25_ok=0; fi
registra "$e25_ok" "locale C sem UTF-8: a remoção recursiva e forçada devia sair 2 com 'apaga a árvore inteira', saiu $e25_cod_rm: $e25_motivo"
}

# No dash, o que roda com & ignora o SIGINT, e a trava chamada dali tambem: a trava que se matasse com SIGINT num caso so
# nao seria pega. No bash 5, que e o do portao no Linux, nao ha diferenca.
parte() {  # <nome> <funcao> [argumento]
    PARTES="$PARTES $1"
    (
        set +e
        trap 'exit 143' TERM
        trap 'exit 129' HUP
        nome=$1; shift
        TMP_PARTE="$KIT_TMP/tmp-$nome"; mkdir "$TMP_PARTE"
        "$@"
        printf '%s' "$FALHAS" > "$KIT_TMP/falhas-$nome"
        printf '%s %s\n' "$PASSOU" "$FALHOU" > "$KIT_TMP/conta-$nome"
    ) &
    FILHOS="$FILHOS $!"
}
# Duas fatias: a tabela acaba junto com os demais blocos (uns 80 s cada, em 23/12/2026). Mais fatias nao encurtam a
# rodada, porque os demais blocos sao um processo so, e so disputam a maquina com os outros testes do portao.
FATIAS=2
PARTES=""
parte calibracao calibracao
parte demais demais_blocos
vez=0
while [ "$vez" -lt "$FATIAS" ]; do parte "fatia-$vez" fatia "$vez"; vez=$((vez + 1)); done
wait
FILHOS=""

# Parte sem conta morreu no meio, e a tabela tem de ter todos os casos do arquivo julgados: nada some calado.
julgados=0
for nome in $PARTES; do
    if ! read -r ok nok 2>/dev/null < "$KIT_TMP/conta-$nome"; then
        FALHOU=$((FALHOU + 1))
        FALHAS="$FALHAS  a parte $nome morreu antes do fim
"
        continue
    fi
    PASSOU=$((PASSOU + ok)); FALHOU=$((FALHOU + nok))
    case "$nome" in fatia-*) julgados=$((julgados + ok + nok)) ;; esac
    if [ -s "$KIT_TMP/falhas-$nome" ]; then
        FALHAS="$FALHAS$(cat "$KIT_TMP/falhas-$nome")
"
    fi
done
TOTAL=$(grep -cvE '^(#|$)' "$FIXTURES")
if [ "$julgados" -ne "$TOTAL" ]; then
    FALHOU=$((FALHOU + 1))
    FALHAS="$FALHAS  a tabela tem $TOTAL casos, e foram julgados $julgados
"
fi

# ============================================
# Este mede o relogio: roda sozinho, depois das partes.
# Tempo do POSICAO_PY (juiz de trava do 091226): com duas leituras do mesmo token no embrulho (A=1 era atrib e
# \S+=\S*), o env com 40 A=1 antes de um comando que nao e o rm voltava atras 2^40 vezes, o hook estourava o
# timeout e o comando passava. Aqui o caso tem de barrar em menos de 2 s; o teto de 10 s so poe fim a rodada.
# ============================================
if tempo_msg="$(HOOK="$HOOK" HOME="$HOME_GANCHOS" python3 -c '
import json, os, signal, subprocess, sys, time
comando = "env " + "A=1 " * 40 + "ls; r" + "m -r" + "f x"
pedido = json.dumps({"tool_name": "Bash", "tool_input": {"command": comando}})
inicio = time.monotonic()
# Sessao propria: no teto, o grupo inteiro morre, ate o python3 que o hook chamou e que segura o pipe.
hook = subprocess.Popen(["bash", os.environ["HOOK"]], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL, text=True, start_new_session=True)
try:
    hook.communicate(pedido, timeout=10)
    codigo = hook.returncode
except subprocess.TimeoutExpired:
    os.killpg(hook.pid, signal.SIGKILL)
    hook.wait()
    codigo = "timeout"
gasto = time.monotonic() - inicio
if codigo != 2 or gasto >= 2:
    print("env com 40 A=1 antes do rm: esperado exit 2 em menos de 2 s, veio exit %s em %.1f s" % (codigo, gasto))
    sys.exit(1)
')"; then
    PASSOU=$((PASSOU + 1))
else
    FALHOU=$((FALHOU + 1))
    FALHAS="$FALHAS$(printf '  %s\n' "$tempo_msg")
"
fi

echo "safety-net: $PASSOU passaram, $FALHOU falharam"

if [ "$FALHOU" -gt 0 ]; then
    echo ""
    echo "Falhas:"
    printf '%s' "$FALHAS"
    exit 1
fi
exit 0
