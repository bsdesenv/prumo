#!/bin/sh
# O preparo da lista no CI (preparar-lista-ci.sh) com lista inventada: sem o segredo, ou fora do CI,
# sai 1; com os dois, mascara cada linha antes de qualquer saída, não deixa linha da lista fora das
# máscaras, grava o arquivo em 600 e aponta prumo.termos na configuração global isolada. Cada caso
# roda com HOME, GIT_CONFIG_GLOBAL, GIT_CONFIG_NOSYSTEM e RUNNER_TEMP próprios. A configuração global
# real de quem roda não muda: o sha256 dela é o mesmo antes e depois, sem imprimir o valor.
#
# Uso: sh tests/preparar-lista-ci.test.sh

set -u
KIT=$(cd "$(dirname "$0")/.." && pwd)
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
ok=0
falhas=0
conferir() {
  if [ "$2" = "$3" ]; then
    ok=$((ok + 1))
    printf 'ok     %s\n' "$1"
  else
    falhas=$((falhas + 1))
    printf 'FALHA  %s (esperado %s, veio %s)\n' "$1" "$2" "$3"
  fi
}
# sha256 do valor da chave na configuração global real: só o hash sai, nunca o valor
h() { git config --global --get prumo.termos 2> /dev/null | { sha256sum 2> /dev/null || shasum -a 256; }; }
antes=$(h)

# Lista inventada: duas linhas de termo e uma permitido:
LISTA="$T/lista"
printf 'alfa-inventado\nbeta-inventado\npermitido:*.md:gama-inventado\n' > "$LISTA"

# casa() cria uma casa nova, com a pasta de RUNNER_TEMP, e devolve o caminho
casa() { c=$(mktemp -d "$T/casa.XXXXXX") && mkdir "$c/runner" && echo "$c"; }
# iso CASA [VAR=valor...]: roda o preparo com a configuração isolada na casa; sem VAR, sem segredo nem CI
iso() {
  c="$1"; shift
  env -u GITHUB_ACTIONS -u PRUMO_TERMOS HOME="$c" GIT_CONFIG_GLOBAL="$c/gitconfig" GIT_CONFIG_NOSYSTEM=1 RUNNER_TEMP="$c/runner" "$@" \
    sh "$KIT/manutencao/preparar-lista-ci.sh"
}

# Sem o segredo e sem o CI: saída 1 com a mensagem do dono.
c=$(casa); iso "$c" > "$T/o" 2> "$T/e"; r=$?
conferir "sem segredo nem CI sai 1" 1 "$r"
conferir "sem segredo nomeia a falta" 1 "$(grep -cF 'sem a lista não se publica' "$T/e")"

# Com o segredo e sem o CI: saída 1, mesmo com a lista posta.
c=$(casa); iso "$c" PRUMO_TERMOS="$(cat "$LISTA")" > "$T/o" 2> "$T/e"; r=$?
conferir "segredo sem CI sai 1" 1 "$r"
conferir "segredo sem CI não grava a lista" 0 "$(ls "$c/runner" | wc -l | tr -d ' ')"

# Com o CI e sem o segredo: saída 1.
c=$(casa); iso "$c" GITHUB_ACTIONS=true > "$T/o" 2> "$T/e"; r=$?
conferir "CI sem segredo sai 1" 1 "$r"

# Com o CI e o segredo: saída 0, com as máscaras antes de tudo e a lista pronta no fim.
c=$(casa); iso "$c" GITHUB_ACTIONS=true PRUMO_TERMOS="$(cat "$LISTA")" > "$T/o" 2>&1; r=$?
conferir "CI com segredo sai 0" 0 "$r"
conferir "saída sem as máscaras, só 3 linhas de máscara" 3 "$(grep -c '^::add-mask::' "$T/o")"
conferir "as 3 primeiras linhas são máscaras" 3 "$(head -n 3 "$T/o" | grep -c '^::add-mask::')"
conferir "as máscaras são as linhas da lista, na ordem" 0 \
  "$(grep '^::add-mask::' "$T/o" | sed 's/^::add-mask:://' | cmp -s - "$LISTA"; echo $?)"
conferir "a última linha diz a contagem" "preparar-lista-ci: lista pronta, 3 linhas" "$(tail -n 1 "$T/o")"
vazou=0
while IFS= read -r L; do
  if grep -v '^::add-mask::' "$T/o" | grep -qF -- "$L"; then vazou=$((vazou + 1)); fi
done < "$LISTA"
conferir "nenhuma linha da lista fora das máscaras" 0 "$vazou"
conferir "o arquivo da lista é a lista" 0 "$(cmp -s "$c/runner/prumo-termos" "$LISTA"; echo $?)"
conferir "o arquivo da lista tem permissão 600" 0 "$(find "$c/runner/prumo-termos" ! -perm 600 | wc -l | tr -d ' ')"
conferir "prumo.termos aponta o arquivo, na configuração isolada" "$c/runner/prumo-termos" \
  "$(HOME="$c" GIT_CONFIG_GLOBAL="$c/gitconfig" GIT_CONFIG_NOSYSTEM=1 git config --get prumo.termos)"

# Sem set -x no preparo.
conferir "o preparo não tem set -x" 0 "$(grep -c 'set -x' "$KIT/manutencao/preparar-lista-ci.sh")"

depois=$(h)
conferir "a configuração global real não mudou" "$antes" "$depois"

printf 'preparar-lista-ci: %s ok, %s falha(s)\n' "$ok" "$falhas"
[ "$falhas" -eq 0 ]
