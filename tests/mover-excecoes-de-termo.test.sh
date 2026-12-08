#!/bin/sh
# Harness do mover-excecoes-de-termo, em pasta descartável, só com listas e arquivos públicos inventados.
# A configuração é isolada (HOME, XDG_CONFIG_HOME, GIT_CONFIG_GLOBAL, sem sistema) e roda fora de
# repositório; `prumo.termos` entra só por GIT_CONFIG_COUNT, apontando para a lista inventada.
# Confere o que sai, o que fica, a ordem, a repetição, a saída 2 sem lista, e que stdout e stderr não
# trazem texto de exceção nem de termo.
#
# Uso: sh tests/mover-excecoes-de-termo.test.sh

set -u
KIT=$(cd "$(dirname "$0")/.." && pwd)
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT

export HOME="$T/home" XDG_CONFIG_HOME="$T/config" GIT_CONFIG_GLOBAL="$T/gitconfig" GIT_CONFIG_NOSYSTEM=1
unset GIT_CONFIG_COUNT
mkdir -p "$HOME"
cd "$T" || exit 1
ok=0
falhas=0

conferir() {
  if [ "$2" = "$3" ]; then
    ok=$((ok + 1))
  else
    falhas=$((falhas + 1))
    printf 'FALHA  %s (esperado %s, veio %s)\n' "$1" "$2" "$3"
  fi
}

# rodar LISTA PUBLICO: LISTA vazia roda sem prumo.termos; a saída vai a $T/out e $T/err.
rodar() {
  if [ -n "$1" ]; then
    GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=prumo.termos GIT_CONFIG_VALUE_0="$1" \
      sh "$KIT/manutencao/mover-excecoes-de-termo.sh" "$2" > "$T/out" 2> "$T/err"
  else
    sh "$KIT/manutencao/mover-excecoes-de-termo.sh" "$2" > "$T/out" 2> "$T/err"
  fi
}

# vazou: 1 se stdout ou stderr trazem texto de exceção ou de termo inventado
vazou() {
  grep -qF -e zqtermo -e caminho "$T/out" "$T/err" && echo 1 || echo 0
}

L="$T/lista"
P="$T/publico"

# --- sem lista: sai 2, nada em stdout, mensagem em stderr, arquivo intacto
printf '*.md:zqtermoa\n' > "$P"
cp "$P" "$T/publico.antes"
rodar "" "$P"
conferir "sem lista: sai 2" 2 $?
conferir "sem lista: stdout vazio" 0 "$(wc -c < "$T/out" | tr -d ' ')"
grep -qF 'mover-excecoes-de-termo: sem a lista de termos; pare e peça ao dono para configurar (git config --global prumo.termos <arquivo>)' "$T/err"
conferir "sem lista: mensagem de falta em stderr" 0 $?
cmp -s "$P" "$T/publico.antes"
conferir "sem lista: arquivo público intacto" 0 $?

# --- lista sem linha útil (só comentário, vazia ou permitido:) e lista inexistente: sai 2
printf '# so comentario\npermitido:*.md:zqtermoa\n\n' > "$L"
rodar "$L" "$P"
conferir "lista sem linha útil: sai 2" 2 $?
conferir "lista sem linha útil: stdout vazio" 0 "$(wc -c < "$T/out" | tr -d ' ')"
rodar "$T/nao-existe" "$P"
conferir "lista inexistente: sai 2" 2 $?

# --- arquivo público inexistente: sai 2
printf '# lista de teste\nzqtermoa\n' > "$L"
rodar "$L" "$T/nao-existe"
conferir "público inexistente: sai 2" 2 $?

# --- conversão: move as de termo, mantém as de padrão, comentários e vazias, na ordem
printf '# lista de teste\nzqtermoa\n\nzqtermob' > "$L"
printf '# publico de teste\n*.md:zqtermoa\n*.sh:caminho[[:space:]]inventado\n   \n*.txt:zqtermob\n' > "$P"
printf '# publico de teste\n*.sh:caminho[[:space:]]inventado\n   \n' > "$T/publico.esperado"
printf '# lista de teste\nzqtermoa\n\nzqtermob\npermitido:*.md:zqtermoa\npermitido:*.txt:zqtermob\n' > "$T/lista.esperada"
rodar "$L" "$P"
conferir "conversão: sai 0" 0 $?
grep -qxF 'mover-excecoes-de-termo: movidas 2, mantidas 1' "$T/out"
conferir "conversão: contagem exata em stdout" 0 $?
conferir "conversão: stdout tem uma linha" 1 "$(wc -l < "$T/out" | tr -d ' ')"
conferir "conversão: stderr vazio" 0 "$(wc -c < "$T/err" | tr -d ' ')"
conferir "conversão: sem texto de exceção nem de termo na saída" 0 "$(vazou)"
cmp -s "$P" "$T/publico.esperado"
conferir "conversão: público fica só com o de padrão, na ordem" 0 $?
cmp -s "$L" "$T/lista.esperada"
conferir "conversão: lista ganha permitido: no fim, na ordem" 0 $?

# --- repetição: rodado de novo, move 0 e não duplica
cp "$P" "$T/publico.2"
cp "$L" "$T/lista.2"
rodar "$L" "$P"
conferir "repetição: sai 0" 0 $?
grep -qxF 'mover-excecoes-de-termo: movidas 0, mantidas 1' "$T/out"
conferir "repetição: move 0" 0 $?
cmp -s "$P" "$T/publico.2"
conferir "repetição: público intacto" 0 $?
cmp -s "$L" "$T/lista.2"
conferir "repetição: lista intacta" 0 $?

# --- já na lista e repetido no público: não duplica a permitido:, e a última linha sem newline ganha o seu
printf 'zqtermoa\npermitido:*.md:zqtermoa\nzqtermob\n' > "$L"
printf '*.md:zqtermoa\n*.md:zqtermoa\n*.txt:zqtermob\n' > "$P"
: > "$T/vazio"
printf 'zqtermoa\npermitido:*.md:zqtermoa\nzqtermob\npermitido:*.txt:zqtermob\n' > "$T/lista.esperada"
rodar "$L" "$P"
grep -qxF 'mover-excecoes-de-termo: movidas 3, mantidas 0' "$T/out"
conferir "repetido: conta as três e não mantém nenhuma" 0 $?
conferir "repetido: sem texto de exceção nem de termo na saída" 0 "$(vazou)"
cmp -s "$P" "$T/vazio"
conferir "repetido: público fica vazio" 0 $?
cmp -s "$L" "$T/lista.esperada"
conferir "repetido: permitido: repetida não entra duas vezes" 0 $?

# --- permitido: não conta como termo: a exceção só casa termo de verdade
printf 'zqtermz\npermitido:*.x:zqtermd\n' > "$L"
printf '*.md:zqtermd\n' > "$P"
cp "$P" "$T/publico.antes"
cp "$L" "$T/lista.antes"
rodar "$L" "$P"
grep -qxF 'mover-excecoes-de-termo: movidas 0, mantidas 1' "$T/out"
conferir "permitido: na lista não é termo: move 0" 0 $?
cmp -s "$P" "$T/publico.antes"
conferir "permitido: na lista não é termo: público intacto" 0 $?
cmp -s "$L" "$T/lista.antes"
conferir "permitido: na lista não é termo: lista intacta" 0 $?

echo "ok $ok, falhas $falhas"
[ "$falhas" -eq 0 ]
