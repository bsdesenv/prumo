#!/bin/sh
# As regras que mais de um módulo do frentes.sh usa, numa fonte só. É biblioteca: quem a carrega (`.`)
# recebe as funções e nada mais. O arquivo só define funções: não muda o ambiente, não arma trap, não
# grava variável de quem o carrega (o `rel`, o `plano_a_parte`, o `do_projeto` e o `amb` leem $RAIZ), e por isso pode
# ser lido de qualquer módulo, sem a guarda que o indice.sh pede. Ele vai ao projeto junto com a pasta frentes/ (uma entrada só
# no maquina.json).
#
#   integracao_de <raiz>   imprime a branch de integração: a linha `integracao:` do
#                          <raiz>/spec/convencoes.md (a primeira vale, sem espaço nas pontas nem CR);
#                          `-`, linha sem valor, linha ausente e arquivo ausente valem `desenv`.
#   status_de <plano>      as tarefas do plano, uma por linha: <T-NNN>\t<status>, que mora no título da tarefa.
#   rel <caminho>          o caminho a partir de $RAIZ, quando o arquivo está sob ela; senão, o próprio.
#   plano_a_parte <caminho>   o caminho (a partir de $RAIZ) mora no ambiente à parte: o `prumo.ambiente` do
#                          projeto aponta para uma pasta que existe, e o prumo/caminhos dela o cobre.
#   por_salvar <caminho>...   o ambiente à parte tem mudança por salvar nesses caminhos, que o git do código
#                          não vê. Arquivo que o ambiente nunca salvou não conta.
#   do_ambiente <args>...  o git no repositório do ambiente à parte, na raiz do projeto.
#   do_projeto <args>...   o git do projeto, na raiz; o par do do_ambiente.
#   sem_git_do_projeto     tira do shell as variáveis que o git do código deixa num gancho.
#   link_no_caminho <caminho> [<raiz>]   imprime o trecho do caminho (a partir da raiz, $RAIZ sem ela) que é link: o
#                          arquivo ou uma pasta acima dele; 1 sem link. Por um link nada se apaga nem se grava.
#   ref_servidor           o commit do main do servidor do ambiente como o computador o conhece (o `receber` o
#                          atualiza, mesmo quando a pasta não pode receber); 1 sem ele.
#   plano_servidor <caminho> [<commit>]   o plano como o servidor o tem; sem a ref, o da pasta. 1 sem o plano.
#   copiar_planos <do_projeto|do_ambiente> <árvore> <pasta de planos> <destino>
#                          grava em <destino>/<pasta de planos>/ os .md do primeiro nível, como a árvore os tem.
#                          1 sem a lista; 2 quando o git não mostra algum deles, que fica de fora.
#   planos_servidor <pasta> <commit>   copia para <pasta> os .md de docs/plans e spec/features que moram no
#                          ambiente à parte, como o commit os tem; o que o git não mostra fica de fora. 1 sem a lista.
#   amb <subcomando> [...]  o `prumo ambiente`, na raiz do projeto, na versão do kit instalado ou na que estas
#                          peças pedem, a maior. Só ele fala com o servidor do ambiente.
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

# RAIZ é do módulo que carrega esta biblioteca: ele a define antes de chamar estas funções.
# shellcheck disable=SC2154
plano_a_parte() {
  _c_gd=$(git -C "$RAIZ" config --local --get prumo.ambiente 2> /dev/null) || return 1
  [ -n "$_c_gd" ] && [ -f "$_c_gd/prumo/caminhos" ] || return 1
  while IFS= read -r _c_l || [ -n "$_c_l" ]; do
    case $_c_l in "" | "!"*) continue ;; esac
    case $1 in "$_c_l" | "${_c_l%/}"/*) return 0 ;; esac
  done < "$_c_gd/prumo/caminhos"
  return 1
}

# shellcheck disable=SC2154
por_salvar() {
  git -C "$RAIZ" config --local --get prumo.ambiente > /dev/null 2>&1 || return 1
  ! do_ambiente diff --no-ext-diff --no-textconv --quiet HEAD -- "$@" 2> /dev/null
}

# A lista é a VARIAVEIS_DO_PROJETO, de instalador/ambiente/contrato.py: mudar lá muda aqui.
sem_git_do_projeto() {
  unset GIT_ALTERNATE_OBJECT_DIRECTORIES GIT_COMMON_DIR GIT_DIR GIT_GRAFT_FILE GIT_IMPLICIT_WORK_TREE \
    GIT_INDEX_FILE GIT_NO_REPLACE_OBJECTS GIT_OBJECT_DIRECTORY GIT_PREFIX GIT_REPLACE_REF_BASE GIT_SHALLOW_FILE \
    GIT_WORK_TREE
}

# shellcheck disable=SC2154
link_no_caminho() {
  _c_p=$1
  while [ "$_c_p" != . ] && [ "$_c_p" != / ]; do
    if [ -L "${2:-$RAIZ}/$_c_p" ]; then
      printf '%s\n' "$_c_p"
      return 0
    fi
    _c_p=$(dirname -- "$_c_p")
  done
  return 1
}

# shellcheck disable=SC2154
do_ambiente() {
  _c_gd=$(git -C "$RAIZ" config --local --get prumo.ambiente 2> /dev/null) || return 1
  # as variáveis do gancho saem só daqui, no subshell: quem chamou segue com elas
  (
    sem_git_do_projeto
    git -C "$RAIZ" --git-dir="$_c_gd" --work-tree="$RAIZ" -c core.fsmonitor=false -c core.quotePath=false "$@"
  )
}

ref_servidor() {
  do_ambiente rev-parse -q --verify 'refs/remotes/ambiente/main^{commit}' 2> /dev/null
}

# shellcheck disable=SC2154
plano_servidor() {
  if _c_r=${2:-$(ref_servidor)} && [ -n "$_c_r" ]; then
    do_ambiente show "$_c_r:$1" 2> /dev/null
  else
    cat "$RAIZ/$1" 2> /dev/null
  fi
}

# shellcheck disable=SC2154
do_projeto() {
  git -C "$RAIZ" "$@"
}

copiar_planos() {
  mkdir -p "$4/$3" && rm -f "$4/$3"/*.md &&
    "$1" ls-tree -z --name-only "$2" -- "$3/" > "$4/lista.z" &&
    tr '\0' '\n' < "$4/lista.z" > "$4/lista" || return 1
  _c_falta=0
  while IFS= read -r _c_p; do
    # o git mostra o nome que o servidor tiver, até um com ../, que gravaria fora da pasta
    case ${_c_p#"$3"/} in */*) continue ;; *.md) ;; *) continue ;; esac
    "$1" show "$2:$_c_p" > "$4/$_c_p" 2> /dev/null < /dev/null || {
      rm -f "$4/$_c_p"
      _c_falta=2
    }
  done < "$4/lista"
  return "$_c_falta"
}

planos_servidor() {
  for _c_d in docs/plans spec/features; do
    plano_a_parte "$_c_d/_.md" || continue
    # o 2 é o arquivo que o git não mostra: fica de fora, e os outros seguem
    copiar_planos do_ambiente "$2" "$_c_d" "$1"
    [ $? -ne 1 ] || return 1
  done
}

# Do `versao` do kit.json vale o começo vX.Y.Z: o clone vX.Y.Z-3-g... não está no npm. A mínima é a primeira que
# tem o `salvar --apagar` (1.9.1): sem ele, o prompt órfão não sai do ambiente à parte. O `enviar --so --de`, que a
# atualização com cópia pendente pede, já vem nela (1.9.0).
# shellcheck disable=SC2154
amb() {
  _c_min=1.9.1
  _c_v=""
  if [ -f "$RAIZ/spec/_fontes/kit.json" ]; then
    _c_v=$(sed -n 's/.*"versao"[[:space:]]*:[[:space:]]*"v\([0-9][0-9]*\.[0-9][0-9]*\.[0-9][0-9]*\)[-"].*/\1/p' \
      "$RAIZ/spec/_fontes/kit.json" | sed -n '1p')
  fi
  # shellcheck disable=SC2086
  _c_v=$(printf '%s\n' "$_c_min" $_c_v | sort -t . -k 1,1n -k 2,2n -k 3,3n | sed -n '$p')
  (cd "$RAIZ" && npx --yes "@bsdesenv/prumo@$_c_v" ambiente "$@" < /dev/null)
}

# shellcheck disable=SC2154
rel() {
  case $1 in
    "$RAIZ"/*) printf '%s' "${1#"$RAIZ"/}" ;;
    *) printf '%s' "$1" ;;
  esac
}
