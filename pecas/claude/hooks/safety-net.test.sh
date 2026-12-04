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

# Log descartavel: sem isto cada rodada joga uma centena de linhas no log real.
LOG_TMP="$(mktemp)"

# Rodada morta sem chance de limpar (kill -9) deixa as fixtures na raiz. A seguinte apaga as que
# passaram de uma hora, sem tocar na de outra rodada em curso.
find "$RAIZ" -maxdepth 1 -type d \( -name '.safety-net-arvore.*' -o -name '.safety-net-repo.*' \) \
    -mmin +60 -exec rm -rf {} + 2>/dev/null

# Arvore descartavel das fixtures de busca recursiva: {ARVORE} vira um diretorio com um .env
# e um composer.lock. Nasce dentro da raiz porque a lista e relativa a ela, e assim o caso
# nao depende de o projeto ter .env nem backend/.
ARVORE="$(mktemp -d "$RAIZ/.safety-net-arvore.XXXXXX")"
printf 'X=1\n' > "$ARVORE/.env"
mkdir "$ARVORE/sub" && : > "$ARVORE/sub/composer.lock"

# Repositorio descartavel das fixtures de git grep: {REPO} vira um repositorio git com
# composer.lock, package-lock.json e sub/package-lock.json rastreados, src/app.js e README.md
# e, fora do indice, um pnpm-lock.yaml solto e um .env que o .gitignore dele cobre. Nasce
# dentro da raiz pelo mesmo motivo da arvore, e o conteudo e ficticio: o caso nao depende dos
# lock files nem do .gitignore do projeto. O commit existe para o HEAD resolver como revisao.
REPO="$(mktemp -d "$RAIZ/.safety-net-repo.XXXXXX")"
trap 'rm -f "$LOG_TMP"; rm -rf "$ARVORE" "$REPO"' EXIT
# Interrompida (Ctrl+C, kill), a rodada sai pelo trap acima e leva as fixtures junto.
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP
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

while IFS= read -r linha; do
    case "$linha" in
        ''|'#'*) continue ;;
    esac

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

    printf '%s' "$entrada" | SAFETY_NET_LOG="$LOG_TMP" bash "$HOOK" >/dev/null 2>&1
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

# ============================================
# A calibracao BANCO_NASCE_DE_MIGRATION: o safety-net.conf ao lado do hook libera migrate e
# db:seed, e o resto da politica continua. Sem conf, as fixtures acima ja provam o padrao
# estrito, entao os dois sentidos ficam cobertos.
# ============================================
CONF_DIR="$(mktemp -d)"
cp "$HOOK" "$CONF_DIR/safety-net.sh"
printf 'BANCO_NASCE_DE_MIGRATION=1\n' > "$CONF_DIR/safety-net.conf"
conf_caso() {
    esperado="$1"; comando="$2"
    codigo_esperado=0; [ "$esperado" = "BLOQUEIA" ] && codigo_esperado=2
    entrada="$(COMANDO="$comando" python3 -c 'import json, os
print(json.dumps({"tool_name": "Bash", "tool_input": {"command": os.environ["COMANDO"]}}))')"
    printf '%s' "$entrada" | SAFETY_NET_LOG="$LOG_TMP" bash "$CONF_DIR/safety-net.sh" >/dev/null 2>&1
    codigo_real=$?
    if [ "$codigo_real" -eq "$codigo_esperado" ]; then
        PASSOU=$((PASSOU + 1))
    else
        FALHOU=$((FALHOU + 1))
        real_label=$([ "$codigo_real" -eq 2 ] && echo BLOQUEIA || echo "PASSA(exit $codigo_real)")
        FALHAS="$FALHAS$(printf '  esperado %s, veio %s (com conf): %s\n' "$esperado" "$real_label" "$comando")
"
    fi
}
conf_caso PASSA "php artisan migrate"
conf_caso PASSA "php artisan migrate --force"
conf_caso PASSA "php artisan db:seed"
conf_caso PASSA "php artisan db:seed --class=DatabaseSeeder"
conf_caso BLOQUEIA "php artisan migrate:fresh"
conf_caso BLOQUEIA "php artisan migrate:rollback"
conf_caso BLOQUEIA "php artisan db:wipe"
conf_caso BLOQUEIA "php artisan tinker --execute 'App\Models\MeuModel::factory()->make();'"
rm -rf "$CONF_DIR"

# ============================================
# Trava que falha barra: sem python3 no PATH, e com entrada que nao e um JSON com tool_name, sai 2
# com o motivo. A chamada valida de cada ferramenta segue nas fixtures acima. O PATH sem python3 tem
# so o que o script usa antes de barrar.
# ============================================
BASH_BIN="$(command -v bash)"
ERR_TMP="$(mktemp)"
SEM_PY="$(mktemp -d)"
for f in cat dirname wc tail mv date; do
    alvo="$(command -v "$f")" && ln -s "$alvo" "$SEM_PY/$f"
done
barra_caso() {
    rotulo="$1"; entrada="$2"; caminho="$3"; motivo="$4"
    printf '%s' "$entrada" | PATH="$caminho" SAFETY_NET_LOG="$LOG_TMP" "$BASH_BIN" "$HOOK" >/dev/null 2>"$ERR_TMP"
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
# Primeiro bloqueio do projeto, sem log ainda: o motivo comeca pela trava, nao por erro de
# redirecionamento. A sessao real de 19/11/2026 mostrou o "safety-net.log: No such file" no topo.
LOG_NOVO="$(mktemp -d)"
printf '%s' "$BASH_VALIDO" | PATH="$SEM_PY" SAFETY_NET_LOG="$LOG_NOVO/safety-net.log" "$BASH_BIN" "$HOOK" >/dev/null 2>"$ERR_TMP"
if [ "$(head -n 1 "$ERR_TMP")" = "safety-net: comando bloqueado" ] && [ -s "$LOG_NOVO/safety-net.log" ]; then
    PASSOU=$((PASSOU + 1))
else
    FALHOU=$((FALHOU + 1))
    FALHAS="$FALHAS$(printf '  primeiro bloqueio sem log: o stderr comeca por "%s"\n' "$(head -n 1 "$ERR_TMP")")
"
fi
rm -rf "$LOG_NOVO"
barra_caso "entrada que nao e JSON" '{' "$PATH" "nao e um JSON com tool_name"
barra_caso "entrada vazia" '' "$PATH" "nao e um JSON com tool_name"
barra_caso "entrada que nao e objeto" '[1]' "$PATH" "nao e um JSON com tool_name"
barra_caso "entrada sem tool_name" '{"tool_input": {"command": "ls"}}' "$PATH" "nao e um JSON com tool_name"
barra_caso "Bash com tool_input que nao e objeto" '{"tool_name": "Bash", "tool_input": "ls"}' "$PATH" "sem tool_input legivel"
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
LINK_DIR="$(mktemp -d)"
FORA="$(mktemp -d)"
# Raiz propria dos casos da poda: o hook copiado e um settings.json de duas linhas, a pasta generica
# (pasta/interna) e o .env. A negacao e do harness e nao do projeto, que pode tirar a de
# bootstrap/cache (Laravel) sem quebrar o caso.
RAIZ2="$(mktemp -d)"
DENTRO="$(mktemp -d "$RAIZ/.safety-net-arvore.XXXXXX")"
trap 'rm -f "$LOG_TMP" "$LINK_DIR/raiz" "$LINK_DIR/raiz2" "$LINK_DIR/sub" "$DENTRO/.env" "$DENTRO/ext"; rmdir "$LINK_DIR" "$DENTRO" 2>/dev/null; rm -rf "$ARVORE" "$REPO" "$FORA" "$RAIZ2"' EXIT
ln -s "$RAIZ" "$LINK_DIR/raiz"
ln -s "$DENTRO" "$LINK_DIR/sub"
L="$LINK_DIR/raiz"
printf 'X=1\n' > "$FORA/app.env"
mkdir "$FORA/ext" && printf 'X=1\n' > "$FORA/ext/.env" && printf 'X\n' > "$FORA/ext/livre.txt"
ln -s "$FORA/app.env" "$DENTRO/.env"
ln -s "$FORA/ext" "$DENTRO/ext"
HOOK_REL="${DIR#"$RAIZ"/}"
mkdir -p "$RAIZ2/$HOOK_REL" "$RAIZ2/pasta/interna"
cp "$HOOK" "$RAIZ2/$HOOK_REL/safety-net.sh"
printf '{"permissions":{"deny":["Read(**/.env*)","Read(**/pasta/interna/**)"]}}\n' > "$RAIZ2/$HOOK_REL/../settings.json"
printf 'X=1\n' > "$RAIZ2/pasta/interna/.env"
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
    motivo="$(printf '%s' "$entrada" | SAFETY_NET_LOG="$LOG_TMP" bash "$1/${DIR#"$RAIZ"/}/safety-net.sh" 2>&1 >/dev/null)"
    codigo_real=$?
    onde=direto
    case "$1" in "$LINK_DIR"/*) onde="pelo link" ;; esac
    # Barrar pelo motivo certo: erro interno do juiz tambem sai 2, e nao prova a lista.
    if [ "$2" = BLOQUEIA ] && [ "$codigo_real" -eq 2 ] && printf '%s' "$motivo" | grep -q 'arquivo intocavel'; then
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
    por_raiz "$r" PASSA Bash "cat $FORA/app.env"
done
# A poda de sempre: a pasta da lista (pasta/interna) nao e descida, mas o mesmo lugar por outro nome
# (inner) e, e o .env de la barra, como na v1.3.0. A lista e a da raiz propria, com a pasta generica.
for r in "$RAIZ2" "$LINK_DIR/raiz2"; do
    por_raiz "$r" BLOQUEIA Bash "grep -rn X inner"
    por_raiz "$r" PASSA Bash "grep -rn X pasta"
done
# Sem a lista legivel (aqui, sem o settings.json) a trava barra com 2 e a mensagem diz o comando que
# reinstala: o modelo que le o bloqueio nao tem outro caminho. O codigo de saida e o de sempre.
SEMLISTA="$RAIZ2/semlista"
mkdir -p "$SEMLISTA/$HOOK_REL"
cp "$HOOK" "$SEMLISTA/$HOOK_REL/safety-net.sh"
for caso in "Bash|cat $SEMLISTA/.env" "Read|$SEMLISTA/.env"; do
    ferramenta="${caso%%|*}"; alvo="${caso#*|}"
    entrada="$(CWD="$SEMLISTA" FERRAMENTA="$ferramenta" ALVO="$alvo" python3 -c '
import json, os
f, alvo = os.environ["FERRAMENTA"], os.environ["ALVO"]
dados = {"command": alvo} if f == "Bash" else {"file_path": alvo}
print(json.dumps({"tool_name": f, "cwd": os.environ["CWD"], "tool_input": dados}))
')"
    motivo="$(printf '%s' "$entrada" | SAFETY_NET_LOG="$LOG_TMP" bash "$SEMLISTA/$HOOK_REL/safety-net.sh" 2>&1 >/dev/null)"
    codigo_real=$?
    if [ "$codigo_real" -eq 2 ] && printf '%s' "$motivo" | grep -q 'ilegivel' \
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
rm -f "$L" "$LINK_DIR/raiz2" "$LINK_DIR/sub" "$DENTRO/.env" "$DENTRO/ext"
rmdir "$LINK_DIR" "$DENTRO"; rm -rf "$FORA" "$RAIZ2"

echo "safety-net: $PASSOU passaram, $FALHOU falharam"

if [ "$FALHOU" -gt 0 ]; then
    echo ""
    echo "Falhas:"
    printf '%s' "$FALHAS"
    exit 1
fi
exit 0
