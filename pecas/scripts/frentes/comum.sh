#!/bin/sh
# As regras que mais de um módulo do frentes.sh usa, numa fonte só. É biblioteca: quem a carrega (`.`)
# recebe as funções e nada mais. O arquivo só define funções: não muda o ambiente, não arma trap, não
# grava variável de quem o carrega (só o `rel` lê $RAIZ), e por isso pode ser lido de qualquer módulo, sem a guarda
# que o indice.sh pede. Ele vai ao projeto junto com a pasta frentes/ (uma entrada só no maquina.json).
#
#   integracao_de <raiz>   imprime a branch de integração: a linha `integracao:` do
#                          <raiz>/spec/convencoes.md (a primeira vale, sem espaço nas pontas nem CR);
#                          `-`, linha sem valor, linha ausente e arquivo ausente valem `desenv`.
#   status_de <plano>      as tarefas do plano, uma por linha: <T-NNN>\t<status>, que mora no título da tarefa.
#   rel <caminho>          o caminho a partir de $RAIZ, quando o arquivo está sob ela; senão, o próprio.
#
# POSIX sh (dash e o bash 3.2 do macOS). As funções usam só variáveis com prefixo `_c_`, que o módulo
# que carrega não usa.

integracao_de() {
  _c_v=""
  if [ -f "$1/spec/convencoes.md" ]; then
    _c_v=$(awk '/^integracao:/ { sub(/^integracao:[ \t]*/, ""); sub(/[ \t\r]+$/, ""); print; exit }' "$1/spec/convencoes.md")
  fi
  { [ -n "$_c_v" ] && [ "$_c_v" != "-" ]; } || _c_v=desenv
  printf '%s\n' "$_c_v"
}

status_de() {
  awk '/^### T-[0-9]+ / { id = $2; s = $0; if (match(s, /\[[a-z-]+\][ \t\r]*$/)) { s = substr(s, RSTART + 1); sub(/\].*$/, "", s); print id "\t" s } }' "$1"
}

# RAIZ é do módulo que carrega esta biblioteca: ele a define antes de chamar o rel.
# shellcheck disable=SC2154
rel() {
  case $1 in
    "$RAIZ"/*) printf '%s' "${1#"$RAIZ"/}" ;;
    *) printf '%s' "$1" ;;
  esac
}
