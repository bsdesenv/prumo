#!/bin/sh
# Harness do portão dos planos (planos.sh, pelo frentes.sh): plano em execução não sai com erro novo.
#
# Cada caso monta um repositório descartável numa pasta mktemp, com os scripts copiados para
# spec/_fontes/ (como num projeto instalado) e um plano de teste; o commit é o `antes`, e a árvore do
# índice é o `depois`. Nomes fictícios, nada de rede.
#
# Uso: sh pecas/scripts/frentes/planos.test.sh

set -u
DIR=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
SCRIPTS=$(CDPATH='' cd -- "$DIR/.." && pwd -P)

T=$(mktemp -d "${TMPDIR:-/tmp}/prumo-planos-test.XXXXXX") || exit 1
T=$(CDPATH='' cd -- "$T" && pwd -P)
trap 'rm -rf "$T"' EXIT
trap 'exit 1' HUP INT TERM

# Isola do git do usuário: nada de config global, nada de hook global.
mkdir -p "$T/home"
HOME=$T/home
export HOME
GIT_CONFIG_NOSYSTEM=1
export GIT_CONFIG_NOSYSTEM
GIT_CONFIG_GLOBAL=/dev/null
export GIT_CONFIG_GLOBAL
unset PRUMO_RAIZ

passou=0
falhou=0
falhas=""

ok() { passou=$((passou + 1)); }
falha() {
  falhou=$((falhou + 1))
  falhas="${falhas}  FALHA $1: $2
"
}
# confere <caso> <esperado> <obtido>
confere() {
  if [ "$2" = "$3" ]; then ok; else falha "$1" "esperado [$2], obtido [$3]"; fi
}
# contem <caso> <trecho> <texto>
contem() {
  case $3 in *"$2"*) ok ;; *) falha "$1" "faltou [$2] em [$3]" ;; esac
}
# nao_contem <caso> <trecho> <texto>
nao_contem() {
  case $3 in *"$2"*) falha "$1" "não devia ter [$2] em [$3]" ;; *) ok ;; esac
}
# vezes <caso> <n> <trecho> <texto>: em quantas linhas o trecho aparece
vezes() {
  confere "$1" "$2" "$(printf '%s\n' "$4" | grep -cF -- "$3")"
}

# plano <status> <T-001> <T-002> [<linha do cabeçalho do bloco>...]: o plano de teste, válido sem linhas
# a mais. Cada `erro_x: 1` a mais é uma FALHA própria ("campo de cabecalho desconhecido: erro_x").
plano() {
  st=$1
  s1=$2
  s2=$3
  shift 3
  cat <<EOF
# Feature: Pedido de teste

> status: $st

## Histórias

#### AC-001 — Contrato do pedido

## Grafo de execução

\`\`\`plano
limite: 2
devs: 1
justificativa: teste do portão
parada: etapa vermelha para a fila
EOF
  for l in "$@"; do printf '%s\n' "$l"; done
  cat <<EOF

### T-001 — Contrato [$s1]
- refs: AC-001
- depende: -
- escreve: src/a.ts
- possui: -
- le: -
- contexto: -
- prova: o contrato existe
- verifica: npm test -- a
- executor: mecanico

### T-002 — Tela [$s2]
- refs: AC-001
- depende: -
- escreve: src/b.ts
- possui: -
- le: -
- contexto: -
- prova: a tela abre
- verifica: npm test -- b
- executor: mecanico
\`\`\`
EOF
}

# sem_bloco <status>: o plano sem o bloco `plano`.
sem_bloco() {
  printf '# Feature: Pedido de teste\n\n> status: %s\n\n## Histórias\n\n#### AC-001 — Contrato do pedido\n' "$1"
}

# novo <caso>: repositório em $R com os scripts em spec/_fontes/ e o plano em $P; nada commitado.
novo() {
  R=$T/$1
  P=$R/docs/plans/pedido.md
  mkdir -p "$R/spec/_fontes" "$R/docs/plans" "$R/spec/features"
  cp "$SCRIPTS/frentes.sh" "$SCRIPTS/verificar-plano.sh" "$R/spec/_fontes/"
  cp -R "$SCRIPTS/frentes" "$R/spec/_fontes/frentes"
  rm -f "$R"/spec/_fontes/frentes/*.test.sh
  git init -q "$R"
  git -C "$R" config user.name Ana
  git -C "$R" config user.email "dev@exemplo.test"
  git -C "$R" config commit.gpgsign false
}
antes() {
  git -C "$R" add -A
  git -C "$R" commit -q --allow-empty -m antes
}
# portao <argumentos do planos>: SAIDA (o código), FORA (stdout) e ERRO (stderr).
portao() {
  (cd "$R" && sh spec/_fontes/frentes.sh planos "$@" > "$T/fora" 2> "$T/erro")
  SAIDA=$?
  FORA=$(cat "$T/fora")
  ERRO=$(cat "$T/erro")
}
# depois: o portão do HEAD contra o que a pasta tem agora.
depois() {
  git -C "$R" add -A
  portao HEAD "$(git -C "$R" write-tree)"
}
passa() {
  confere "$1" "0" "$SAIDA"
  confere "$1 (calado)" "" "$FORA$ERRO"
}
recusa() {
  confere "$1" "1" "$SAIDA"
  confere "$1 (stdout limpo)" "" "$FORA"
}

NOVO="o plano docs/plans/pedido.md traz erro novo, e plano em execução não sai assim:"
PERDIDO="o plano docs/plans/pedido.md estava em execução, e o cabeçalho não diz mais um status que o prumo conhece: aprovado, em-implementacao, proposto, concluido ou arquivado."
FIM="Conserte o plano e repita."
FIM_ENTRANDO="Conserte o plano, ou volte o status dele para proposto, e repita."

# ---- AC-3703: o aprovado gravado por script ----
novo aprovado-por-script-recusa
plano proposto pendente pendente "erro_a: 1" > "$P"
antes
sed 's/^> status: proposto$/> status: aprovado/' "$P" > "$T/p" && cp "$T/p" "$P"
depois
recusa aprovado-por-script-recusa
confere "aprovado-por-script-recusa (a tela inteira)" "$NOVO
FALHA  pedido.md: campo de cabecalho desconhecido: erro_a
$FIM_ENTRANDO" "$ERRO"
plano aprovado pendente pendente > "$P"
depois
passa "aprovado-por-script-recusa (o mesmo plano sem erro)"

novo aprovado-sem-bloco-recusa
plano proposto pendente pendente > "$P"
antes
sem_bloco aprovado > "$P"
depois
recusa aprovado-sem-bloco-recusa
contem aprovado-sem-bloco-recusa "FALHA  pedido.md: nenhum bloco plano" "$ERRO"
plano aprovado pendente pendente | awk '/^### T-/ { fora = 1 } /^```$/ { fora = 0 } !fora' > "$P"
depois
recusa "aprovado-sem-bloco-recusa (sem tarefa)"
contem "aprovado-sem-bloco-recusa (sem tarefa)" "nenhuma tarefa no bloco" "$ERRO"

# ---- o plano sem o bloco conta só o porquê: o portão não o confere ----
novo sem-bloco-passa
antes
sem_bloco aprovado > "$P"
depois
passa "sem-bloco-passa (novo, já aprovado)"
sem_bloco proposto > "$P"
antes
sem_bloco aprovado > "$P"
depois
passa sem-bloco-passa
sem_bloco aprovado > "$R/docs/plans/outro.md"
depois
passa "sem-bloco-passa (dois na mesma pasta)"
antes
sem_bloco aprovadp > "$P"
depois
passa "sem-bloco-passa (status que o prumo não conhece)"

novo sem-bloco-na-feature-confere
sem_bloco proposto > "$P"
antes
sem_bloco aprovado > "$P"
plano em-implementacao pendente pendente "erro_a: 1" > "$R/spec/features/pedido.md"
depois
recusa sem-bloco-na-feature-confere
confere "sem-bloco-na-feature-confere (só a feature)" \
  "o plano spec/features/pedido.md traz erro novo, e plano em execução não sai assim:
FALHA  pedido.md: campo de cabecalho desconhecido: erro_a
$FIM_ENTRANDO" "$ERRO"

# ---- AC-3704: só o erro novo barra ----
novo erro-novo-recusa
plano aprovado pendente pendente > "$P"
antes
plano aprovado pendente pendente "erro_a: 1" > "$P"
depois
recusa erro-novo-recusa
contem erro-novo-recusa "$NOVO" "$ERRO"
contem erro-novo-recusa "desconhecido: erro_a" "$ERRO"

# a mesma quantidade de falhas, com uma trocada: compara as linhas, não a conta
novo falha-trocada-recusa
plano aprovado pendente pendente "erro_a: 1" "erro_b: 1" > "$P"
antes
plano aprovado pendente pendente "erro_a: 1" "erro_c: 1" > "$P"
depois
recusa falha-trocada-recusa
contem falha-trocada-recusa "desconhecido: erro_c" "$ERRO"
nao_contem "falha-trocada-recusa (só a nova)" "desconhecido: erro_a" "$ERRO"

# O plano de três devs com a fundação, a frente 1 e a frente <n>: a que sobra fica sem tarefa.
tres_devs() {
  plano aprovado pendente pendente | awk -v n="$1" '
    /^devs: / { print "devs: 3"; next }
    /^```$/ && t {
      printf "\n### T-003 — Outra parte [pendente]\n- refs: AC-001\n- depende: T-001\n- escreve: src/c.ts\n- possui: -\n"
      printf "- le: -\n- frente: %s\n- contexto: x\n- prova: x\n- verifica: true\n- executor: mecanico\n", n
      printf "- motivo_depende: usa o que a T-001 escreve\n"
    }
    { print }
    /^### T-/ { t++ }
    /^- le: / { print "- frente: " (t - 1) }'
}

com_cr() {
  awk '{ printf "%s\r\n", $0 }'
}

# criterios <n> <m>: o plano em execução com dois critérios de 3 cláusulas, o AC-001 com n verificações e o AC-002
# com m.
criterios() {
  plano aprovado pendente pendente | awk -v um="$1" -v dois="$2" '
    function criterio(id, n,   i) {
      printf "#### %s — Contrato do pedido\n\n- **Então** um\n- **E** dois\n- **E** três\n\nVerificação:\n", id
      for (i = 1; i <= n; i++) printf "%d. `true`\n", i
      print ""
    }
    /^#### AC-001 / { criterio("AC-001", um); criterio("AC-002", dois); next }
    /^- refs: AC-001$/ { $0 = $0 ", AC-002" }
    { print }'
}
novo contagem-da-falha-nao-e-nova
criterios 1 3 > "$P"
antes
criterios 2 3 > "$P"
contem "contagem-da-falha-nao-e-nova (o validador reprova)" "AC-001: Verificação com 2 item(ns) para 3" \
  "$(sh "$R/spec/_fontes/verificar-plano.sh" "$P" 2>&1)"
depois
passa contagem-da-falha-nao-e-nova
criterios 3 2 > "$P"
depois
recusa "contagem-da-falha-nao-e-nova (outro critério)"
contem "contagem-da-falha-nao-e-nova (outro critério)" \
  "FALHA  pedido.md: AC-002: Verificação com 2 item(ns) para 3" "$ERRO"
tres_devs 2 > "$P"
antes
tres_devs 3 > "$P"
depois
recusa "contagem-da-falha-nao-e-nova (o número da frente não é contagem)"
confere "contagem-da-falha-nao-e-nova (o número da frente não é contagem)" "$NOVO
FALHA  pedido.md: frente 2 sem tarefa: um dev ficaria sem trabalho
Conserte o plano e repita." "$ERRO"

novo demover-com-erro-recusa
plano aprovado pendente pendente > "$P"
antes
plano proposto pendente pendente "erro_a: 1" > "$P"
depois
recusa demover-com-erro-recusa
contem demover-com-erro-recusa "desconhecido: erro_a" "$ERRO"

novo erro-antigo-passa
plano aprovado pendente pendente "erro_a: 1" > "$P"
antes
plano aprovado concluida pendente "erro_a: 1" > "$P"
depois
passa erro-antigo-passa

novo conserto-parcial-passa
plano aprovado pendente pendente "erro_a: 1" "erro_b: 1" > "$P"
antes
plano aprovado pendente pendente "erro_b: 1" > "$P"
depois
passa conserto-parcial-passa

novo demover-valido-passa
plano aprovado pendente pendente > "$P"
antes
plano proposto pendente pendente > "$P"
depois
passa demover-valido-passa

novo proposto-com-erro-passa
plano proposto pendente pendente > "$P"
antes
plano proposto pendente pendente "erro_a: 1" > "$P"
depois
passa proposto-com-erro-passa

nc() {
  printf '\n## NÃO CONFERIDO\n\n| Item | Destino | Prova |\n|---|---|---|\n| a rota no ar | lançamento | - |\n'
}
novo fechar-com-nao-conferido-passa
{ plano aprovado concluida pendente; nc; } > "$P"
antes
{ plano aprovado concluida concluida; nc; } > "$P"
contem "fechar-com-nao-conferido-passa (o validador reprova)" "NÃO CONFERIDO aberto" "$(sh "$R/spec/_fontes/verificar-plano.sh" "$P" 2>&1)"
depois
passa fechar-com-nao-conferido-passa

# O validador trocado por um que deixa marca: sem plano mudado, ninguém o chama.
novo sem-plano-mudado-nem-valida
plano aprovado pendente pendente > "$P"
antes
printf 'echo chamado >> "%s/chamou"\nexit 3\n' "$T" > "$R/spec/_fontes/verificar-plano.sh"
mkdir -p "$R/src" "$R/docs/plans/arquivo"
echo x > "$R/src/a.ts"
echo "fora do primeiro nível" > "$R/docs/plans/arquivo/velho.md"
echo nota > "$R/docs/plans/nota.txt"
depois
passa sem-plano-mudado-nem-valida
confere "sem-plano-mudado-nem-valida (o validador)" "" "$(cat "$T/chamou" 2> /dev/null)"

# ---- quem está entrando em execução ouve as duas saídas ----
novo entrando-diz-a-saida
antes
plano aprovado pendente pendente "erro_a: 1" > "$P"
depois
recusa entrando-diz-a-saida
confere "entrando-diz-a-saida (a tela)" "$NOVO
FALHA  pedido.md: campo de cabecalho desconhecido: erro_a
$FIM_ENTRANDO" "$ERRO"
plano proposto pendente pendente "erro_a: 1" > "$P"
depois
passa "entrando-diz-a-saida (proposto)"
plano aprovado pendente pendente > "$P"
antes
plano aprovado pendente pendente "erro_a: 1" > "$P"
depois
recusa "entrando-diz-a-saida (já em execução)"
confere "entrando-diz-a-saida (já em execução, a tela)" "$NOVO
FALHA  pedido.md: campo de cabecalho desconhecido: erro_a
$FIM" "$ERRO"
# um entrando e outro já em execução, conferido depois dele: a última linha, uma só, é a de quem entra
rm -f "$P"
plano aprovado pendente pendente > "$R/spec/features/emissao.md"
antes
plano aprovado pendente pendente "erro_a: 1" > "$R/spec/features/emissao.md"
plano aprovado pendente pendente "erro_a: 1" > "$P"
depois
recusa "entrando-diz-a-saida (os dois)"
vezes "entrando-diz-a-saida (os dois, uma linha no fim)" 1 "Conserte o plano" "$ERRO"
contem "entrando-diz-a-saida (os dois, a de quem entra)" "$FIM_ENTRANDO" "$ERRO"

# ---- AC-3707: o plano em execução não some calado ----
novo status-perdido-recusa
plano aprovado pendente pendente > "$P"
antes
plano aprovado pendente pendente | grep -v '^> status:' > "$P"
depois
recusa status-perdido-recusa
confere "status-perdido-recusa (a tela)" "$PERDIDO
$FIM" "$ERRO"
plano aprovado pendente pendente | sed 's/^> status: /> status:/' > "$P"
depois
recusa "status-perdido-recusa (sem o espaço)"
contem "status-perdido-recusa (sem o espaço)" "$PERDIDO" "$ERRO"

# um status que o prumo não conhece é o mesmo que sem status: o plano em execução não sai calado
novo status-desconhecido-recusa
plano aprovado pendente pendente > "$P"
antes
plano aprovadp pendente pendente > "$P"
depois
recusa status-desconhecido-recusa
contem status-desconhecido-recusa "$PERDIDO" "$ERRO"
plano "em execução" pendente pendente > "$P"
depois
recusa "status-desconhecido-recusa (em execução)"
contem "status-desconhecido-recusa (em execução)" "$PERDIDO" "$ERRO"

# o par: de aprovado para um status que o prumo conhece, arquivado ou absorvido, o portão passa calado
novo status-conhecido-passa
plano aprovado pendente pendente > "$P"
antes
plano arquivado pendente pendente > "$P"
depois
passa status-conhecido-passa
plano aprovado pendente pendente > "$P"
antes
plano absorvido pendente pendente > "$P"
depois
passa "status-conhecido-passa (absorvido)"

novo bloco-perdido-recusa
plano aprovado pendente pendente > "$P"
antes
sem_bloco aprovado > "$P"
depois
recusa bloco-perdido-recusa
contem bloco-perdido-recusa "nenhum bloco plano" "$ERRO"
plano aprovado pendente pendente | awk '{ print } /^```plano$/ { print "```" }' > "$P"
depois
recusa "bloco-perdido-recusa (cerca perdida)"
contem "bloco-perdido-recusa (cerca perdida)" "nenhuma tarefa no bloco" "$ERRO"
plano aprovado pendente pendente | com_cr > "$P"
antes
sem_bloco aprovado | com_cr > "$P"
depois
recusa "bloco-perdido-recusa (linhas com CR no fim)"
contem "bloco-perdido-recusa (linhas com CR no fim)" "nenhum bloco plano" "$ERRO"

novo bloco-sem-tarefa-recusa
plano aprovado pendente pendente > "$P"
antes
plano aprovado pendente pendente | awk '/^### T-/ { fora = 1 } /^```$/ { fora = 0 } !fora' > "$P"
depois
recusa bloco-sem-tarefa-recusa
contem bloco-sem-tarefa-recusa "nenhuma tarefa no bloco" "$ERRO"

# o git guarda o link como o caminho do alvo: o bloco some da árvore, e o status com ele
novo plano-virou-link-recusa
plano aprovado pendente pendente > "$P"
antes
rm -f "$P"
ln -s ../nota.md "$P"
depois
recusa plano-virou-link-recusa
confere "plano-virou-link-recusa (a tela)" "$PERDIDO
$FIM" "$ERRO"

novo apagar-plano-passa
plano aprovado pendente pendente > "$P"
antes
rm -f "$P"
depois
passa apagar-plano-passa

# ---- C3: o resto do contrato ----
novo uso-errado-sai-2
antes
portao HEAD
confere "uso-errado-sai-2 (um argumento)" 2 "$SAIDA"
contem "uso-errado-sai-2 (um argumento)" "uso: frentes.sh planos [--ambiente] <antes> <depois>" "$ERRO"
portao HEAD HEAD HEAD
confere "uso-errado-sai-2 (três)" 2 "$SAIDA"
portao --ambiente HEAD
confere "uso-errado-sai-2 (ambiente sem o par)" 2 "$SAIDA"

novo arvore-que-nao-resolve-passa
plano aprovado pendente pendente "erro_a: 1" > "$P"
antes
portao nao-existe HEAD
passa "arvore-que-nao-resolve-passa (antes)"
portao HEAD nao-existe
passa "arvore-que-nao-resolve-passa (depois)"
portao --ambiente HEAD HEAD
passa "arvore-que-nao-resolve-passa (sem ambiente à parte)"

# O ambiente à parte: outro git sobre a mesma pasta; o do projeto não vê os planos.
novo ambiente-le-o-git-a-parte
printf 'docs/plans/\n' >> "$R/.git/info/exclude"
antes
git init -q "$T/a-parte"
GD=$T/a-parte/.git
git -C "$R" config prumo.ambiente "$GD"
aparte() {
  git --git-dir="$GD" --work-tree="$R" -C "$R" -c user.name=Ana -c user.email=dev@exemplo.test -c commit.gpgsign=false "$@"
}
plano aprovado pendente pendente > "$P"
aparte add -f docs/plans
aparte commit -q -m antes
plano aprovado pendente pendente "erro_a: 1" > "$P"
aparte add -f docs/plans
ARV=$(aparte write-tree)
portao --ambiente HEAD "$ARV"
recusa ambiente-le-o-git-a-parte
contem ambiente-le-o-git-a-parte "$NOVO" "$ERRO"
portao HEAD "$ARV"
passa "ambiente-le-o-git-a-parte (sem --ambiente o git do projeto não tem a árvore)"

novo mais-de-cinco-falhas
plano aprovado pendente pendente > "$P"
antes
plano aprovado pendente pendente "erro_a: 1" "erro_b: 1" "erro_c: 1" "erro_d: 1" "erro_e: 1" "erro_f: 1" "erro_g: 1" > "$P"
depois
recusa mais-de-cinco-falhas
vezes "mais-de-cinco-falhas (cinco linhas)" 5 "FALHA  " "$ERRO"
contem mais-de-cinco-falhas "
(mais 2 falha(s))
$FIM" "$ERRO"

# nome com espaço e acento, nas duas pastas; uma recusa por plano e a última linha uma vez só
novo nome-com-espaco-e-acento
plano proposto pendente pendente > "$R/docs/plans/plano de férias.md"
plano proposto pendente pendente > "$R/spec/features/emissão.md"
antes
sem_bloco aprovado > "$R/docs/plans/plano de férias.md"
sem_bloco aprovado > "$R/spec/features/emissão.md"
depois
recusa nome-com-espaco-e-acento
contem nome-com-espaco-e-acento "o plano docs/plans/plano de férias.md traz erro novo" "$ERRO"
contem nome-com-espaco-e-acento "FALHA  plano de férias.md: nenhum bloco plano" "$ERRO"
contem nome-com-espaco-e-acento "o plano spec/features/emissão.md traz erro novo" "$ERRO"
vezes "nome-com-espaco-e-acento (o fim uma vez)" 1 "$FIM_ENTRANDO" "$ERRO"

# aspa no nome: o git o mostraria entre aspas, e o plano sumiria da cópia
novo nome-com-aspa
plano proposto pendente pendente > "$R/docs/plans/o \"pedido\".md"
antes
sem_bloco aprovado > "$R/docs/plans/o \"pedido\".md"
depois
recusa nome-com-aspa
contem nome-com-aspa 'FALHA  o "pedido".md: nenhum bloco plano' "$ERRO"

# os planos que não mudaram também vão à cópia: é contra eles que a conferência conjunta acha o conflito
novo conflito-com-outro-plano-recusa
plano aprovado pendente pendente > "$P"
plano proposto pendente pendente | sed 's/T-00/T-10/' > "$R/docs/plans/outro.md"
antes
plano aprovado pendente pendente | sed 's/T-00/T-10/' > "$R/docs/plans/outro.md"
depois
recusa conflito-com-outro-plano-recusa
contem conflito-com-outro-plano-recusa "escreve src/a.ts, que e do plano pedido" "$ERRO"

# a cópia se confere contra os arquivos deste projeto, ainda com a pasta temporária dentro de outro
novo confere-contra-o-projeto
printf '<!-- Gerado por gerador a partir de fonte/. -->\n' > "$R/src-a"
plano aprovado pendente pendente > "$P"
antes
plano aprovado pendente pendente | sed 's|^- escreve: src/a.ts$|- escreve: src-a|' > "$P"
mkdir -p "$T/outro/spec/_fontes" "$T/outro/tmp"
TMPDIR_DE_FORA=${TMPDIR:-}
TMPDIR=$T/outro/tmp
export TMPDIR
depois
if [ -n "$TMPDIR_DE_FORA" ]; then TMPDIR=$TMPDIR_DE_FORA; else unset TMPDIR; fi
recusa confere-contra-o-projeto
contem confere-contra-o-projeto "escreve em arquivo gerado: src-a" "$ERRO"

# ---- o que não se conseguiu ler ou conferir não vira "passa" ----
novo validador-quebrado-recusa
plano aprovado pendente pendente > "$P"
antes
plano aprovado concluida pendente > "$P"
printf '[ "$1" = --situacao ] && { echo execucao; exit 0; }\necho "awk: quebrou" >&2\nexit 2\n' > "$R/spec/_fontes/verificar-plano.sh"
depois
recusa validador-quebrado-recusa
contem validador-quebrado-recusa "não consegui conferir o plano docs/plans/pedido.md" "$ERRO"
contem "validador-quebrado-recusa (a causa)" "awk: quebrou" "$ERRO"
printf 'echo "sh: quebrou" >&2\nexit 2\n' > "$R/spec/_fontes/verificar-plano.sh"
depois
recusa "validador-quebrado-recusa (sem a situação)"
contem "validador-quebrado-recusa (sem a situação)" "não consegui conferir o plano docs/plans/pedido.md" "$ERRO"
# cortado ao meio, ele pode sair 0 sem dizer nada
: > "$R/spec/_fontes/verificar-plano.sh"
depois
recusa "validador-quebrado-recusa (vazio)"
contem "validador-quebrado-recusa (vazio)" "não consegui conferir o plano docs/plans/pedido.md" "$ERRO"

novo leitura-do-git-falha-recusa
plano aprovado pendente pendente > "$P"
antes
plano aprovado concluida pendente > "$P"
git -C "$R" add -A
ARV=$(git -C "$R" write-tree)
sha=$(git -C "$R" rev-parse HEAD:docs/plans/pedido.md)
rm -f "$R/.git/objects/$(printf '%s' "$sha" | cut -c1-2)/$(printf '%s' "$sha" | cut -c3-)"
portao HEAD "$ARV"
recusa leitura-do-git-falha-recusa
contem leitura-do-git-falha-recusa "não consegui ler os planos no git" "$ERRO"

# sem o objeto da pasta, é o diff que falha: "nada mudou" não pode ser a resposta
novo leitura-da-lista-falha-recusa
plano aprovado pendente pendente > "$P"
antes
plano aprovado concluida pendente > "$P"
git -C "$R" add -A
ARV=$(git -C "$R" write-tree)
sha=$(git -C "$R" rev-parse HEAD:docs/plans)
rm -f "$R/.git/objects/$(printf '%s' "$sha" | cut -c1-2)/$(printf '%s' "$sha" | cut -c3-)"
portao HEAD "$ARV"
recusa leitura-da-lista-falha-recusa
contem leitura-da-lista-falha-recusa "não consegui ler os planos no git" "$ERRO"

printf '%d caso(s): %d passaram, %d falharam\n' "$((passou + falhou))" "$passou" "$falhou"
[ "$falhou" -eq 0 ] && exit 0
printf '%s' "$falhas"
exit 1
