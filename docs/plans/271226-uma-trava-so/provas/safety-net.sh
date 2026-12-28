#!/usr/bin/env bash
# A trava: o hook PreToolUse do Claude Code e do plugin do OpenCode. Quem julga é a guarda (guarda/guarda.py), que lê a
# chamada na entrada padrão. Aqui só se garante a saída: 0 passa, 2 barra, e nada mais. O Claude Code toma outra saída como
# erro e deixa a chamada passar, então toda falha vira 2, com o que fazer.
GUARDA="$(dirname "$0")/guarda/guarda.py"

barra() {
    printf 'safety-net: %s\n' "$1" >&2
    exit 2
}

command -v python3 >/dev/null 2>&1 ||
    barra "falta o python3 no PATH, e sem ele a trava não lê a chamada: instalar o python3 e repetir"
[ -f "$GUARDA" ] || barra "a guarda não está em $GUARDA e a chamada fica barrada: restaurar a pasta guarda/ do kit"
python3 -I -B -X utf8 "$GUARDA"
saida=$?
case $saida in 0|2) exit "$saida" ;; esac
barra "a guarda falhou (saída $saida) e a chamada fica barrada: levar a correção ao prumo"
