#!/bin/sh
# Harness do registro da frente (registro.sh, pelo frentes.sh frente).
#
# Cada caso monta um repositório descartável numa pasta mktemp, com os scripts copiados para
# spec/_fontes/ (como num projeto instalado) e um plano de teste. Nomes fictícios, nada de rede:
# o "origin" é um repositório bare local.
#
# Uso: sh pecas/scripts/frentes/registro.test.sh

set -u
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
SCRIPTS=$(CDPATH= cd -- "$DIR/.." && pwd -P)

T=$(mktemp -d "${TMPDIR:-/tmp}/prumo-registro-test.XXXXXX") || exit 1
T=$(CDPATH= cd -- "$T" && pwd -P)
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

# plano_md <devs> <status T-001> <status T-002> <status T-003> <dev_1> <dev_2>
# Plano de teste: com devs 2, T-001 na frente 0, T-002 na 1 e T-003 na 2; com devs 1, só a T-001.
plano_md() {
  devs=$1
  s1=$2
  s2=${3:-}
  s3=${4:-}
  d1=${5:-}
  d2=${6:-}
  cat <<EOF
# Feature: Pedido de teste

> status: aprovado

## Histórias

#### AC-001 — Contrato do pedido
#### AC-002 — Criar pedido
#### AC-003 — Relatório

## Grafo de execução

\`\`\`plano
limite: 2
devs: $devs
EOF
  [ -n "$d1" ] && printf 'dev_1: %s\n' "$d1"
  [ -n "$d2" ] && printf 'dev_2: %s\n' "$d2"
  cat <<EOF
justificativa: teste de frentes
parada: etapa vermelha para a fila
motivo_serial: a fundação congela o contrato antes das frentes

### T-001 — Contrato [$s1]
- refs: AC-001
- depende: -
- escreve: src/types/pedido.ts
- possui: ContratoPedido
- le: -
- contexto: -
- prova: o contrato existe
- verifica: npm test -- t-001
- executor: mecanico
EOF
  [ "$devs" -ge 2 ] && printf -- '- frente: 0\n'
  if [ "$devs" -ge 2 ]; then
    cat <<EOF

### T-002 — Criar [$s2]
- refs: AC-002
- depende: T-001
- escreve: src/pedidos/criar.ts
- possui: -
- le: ContratoPedido
- contexto: -
- prova: o pedido é criado
- verifica: npm test -- t-002
- executor: mecanico
- frente: 1

### T-003 — Relatório [$s3]
- refs: AC-003
- depende: T-001
- escreve: src/relatorio/relatorio.ts
- possui: -
- le: ContratoPedido
- contexto: -
- prova: o relatório lista o pedido
- verifica: npm test -- t-003
- executor: mecanico
- frente: 2
EOF
  fi
  printf '```\n'
}

# novo_repo <dir> <nome do dev>: repositório com os scripts em spec/_fontes/, tudo commitado.
novo_repo() {
  rm -rf "$1"
  mkdir -p "$1/spec/_fontes" "$1/docs/plans"
  cp "$SCRIPTS/frentes.sh" "$SCRIPTS/verificar-plano.sh" "$1/spec/_fontes/"
  cp -R "$SCRIPTS/frentes" "$1/spec/_fontes/frentes"
  rm -f "$1"/spec/_fontes/frentes/*.test.sh
  git init -q "$1"
  git -C "$1" config user.name "$2"
  git -C "$1" config user.email "dev@exemplo.test"
  git -C "$1" config commit.gpgsign false
}

# commitar <dir> <mensagem>
commitar() {
  git -C "$1" add -A
  git -C "$1" commit -q -m "$2"
}

# frentes <dir> <argumentos>: roda o frentes.sh do repositório a partir de <dir>.
frentes() {
  fd=$1
  shift
  (cd "$fd" && sh spec/_fontes/frentes.sh "$@" 2>&1)
}

# origin_de <dir>: bare local, com a branch desenv enviada e buscada.
origin_de() {
  git init -q --bare "$T/origin-$(basename "$1").git"
  git -C "$1" remote add origin "$T/origin-$(basename "$1").git"
  git -C "$1" push -q origin HEAD:refs/heads/desenv 2> /dev/null
  git -C "$1" fetch -q origin 2> /dev/null
}

P=051226-9-pedido-de-teste

# ---- frente-por-worktree: cada worktree lê a própria frente ----
R=$T/r1
novo_repo "$R" Ana
plano_md 2 pendente pendente pendente > "$R/docs/plans/$P.md"
commitar "$R" "plano"
git -C "$R" worktree add -q "$T/r1-wt" -b outra > /dev/null 2>&1
saida=$(frentes "$R" frente "$P" 1)
confere frente-por-worktree "frente $P.1 (plano $P)" "$saida"
saida=$(frentes "$T/r1-wt" frente "$P" 2)
confere frente-por-worktree "frente $P.2 (plano $P)" "$saida"
saida=$(frentes "$R" frente)
contem frente-por-worktree "frente: $P.1" "$saida"
nao_contem frente-por-worktree "frente: $P.2" "$saida"
saida=$(frentes "$T/r1-wt" frente)
contem frente-por-worktree "frente: $P.2" "$saida"
nao_contem frente-por-worktree "frente: $P.1" "$saida"
contem frente-por-worktree "plano: docs/plans/$P.md" "$saida"
contem frente-por-worktree "dev: Ana" "$saida"

# ---- frente-sem-status: nada aparece no git status, e sem frente sai 1 ----
R=$T/r2
novo_repo "$R" Ana
plano_md 2 pendente pendente pendente > "$R/docs/plans/$P.md"
commitar "$R" "plano"
saida=$(frentes "$R" frente)
cod=$?
confere frente-sem-status "sem frente gravada" "$saida"
confere frente-sem-status 1 "$cod"
frentes "$R" frente "$P" 1 > /dev/null
confere frente-sem-status "" "$(git -C "$R" status --short)"
saida=$(frentes "$R" frente)
cod=$?
confere frente-sem-status 0 "$cod"
nao_contem frente-sem-status "vistos:" "$saida"
# O registro nasce no caminho de git rev-parse --git-path.
[ -f "$R/.git/prumo-frente" ] && ok || falha frente-sem-status "o registro não está em .git/prumo-frente"

# ---- frente-um-dev: devs 1, a frente é o plano; <n> sai 2 ----
R=$T/r3
novo_repo "$R" Ana
P1=051226-8-um-dev-so
plano_md 1 pendente > "$R/docs/plans/$P1.md"
commitar "$R" "plano"
saida=$(frentes "$R" frente "$P1")
cod=$?
confere frente-um-dev "frente $P1 (plano $P1)" "$saida"
confere frente-um-dev 0 "$cod"
saida=$(frentes "$R" frente "$P1" 1)
cod=$?
confere frente-um-dev 2 "$cod"
saida=$(frentes "$R" frente)
contem frente-um-dev "frente: $P1" "$saida"

# ---- frente-n-devs: devs 2 grava plano.n; sem n e fora do intervalo saem 2 ----
R=$T/r4
novo_repo "$R" Ana
plano_md 2 pendente pendente pendente > "$R/docs/plans/$P.md"
commitar "$R" "plano"
saida=$(frentes "$R" frente "$P" 1)
confere frente-n-devs "frente $P.1 (plano $P)" "$saida"
frentes "$R" frente "$P" > /dev/null
confere frente-n-devs 2 "$?"
frentes "$R" frente "$P" 3 > /dev/null
confere frente-n-devs 2 "$?"
frentes "$R" frente "$P" x > /dev/null
confere frente-n-devs 2 "$?"
frentes "$R" frente 051226-0-nao-existe 1 > /dev/null
confere frente-n-devs 2 "$?"
saida=$(frentes "$R" frente "$P" 0)
confere frente-n-devs "frente $P.0 (plano $P)" "$saida"

# ---- registro que não vale: plano concluído, frente sem tarefa aberta ----
R=$T/r5
novo_repo "$R" Ana
plano_md 2 pendente concluida pendente > "$R/docs/plans/$P.md"
commitar "$R" "plano"
frentes "$R" frente "$P" 1 > /dev/null
saida=$(frentes "$R" frente)
cod=$?
confere frente-terminada-diz-qual "sem frente gravada
concluida: $P.1" "$saida"
confere frente-terminada-diz-qual 1 "$cod"
frentes "$R" frente "$P" 2 > /dev/null
frentes "$R" frente > /dev/null
confere registro-frente-aberta-vale 0 "$?"
plano_md 2 concluida concluida concluida > "$R/docs/plans/$P.md"
saida=$(frentes "$R" frente)
confere registro-plano-fechado-nao-vale 1 "$?"
confere registro-plano-fechado-nao-vale "sem frente gravada" "$saida"

# ---- registro-de-ex-dono ----
R=$T/r6
novo_repo "$R" Caio
plano_md 2 pendente pendente pendente > "$R/docs/plans/$P.md"
commitar "$R" "plano"
# Sem origin: o registro vale (dev_<n> vazio e sem origin).
frentes "$R" frente "$P" 1 > /dev/null
frentes "$R" frente > /dev/null
confere registro-de-ex-dono 0 "$?"
# Com origin e dev_1 vazio lá: vale.
origin_de "$R"
frentes "$R" frente > /dev/null
confere registro-de-ex-dono 0 "$?"
# O dono passa a ser Ana em origin/desenv (a ref local buscada): o registro de Caio vira ex-dono.
plano_md 2 pendente pendente pendente Ana > "$R/docs/plans/$P.md"
commitar "$R" "Ana assume"
git -C "$R" push -q origin HEAD:refs/heads/desenv 2> /dev/null
git -C "$R" fetch -q origin
saida=$(frentes "$R" frente)
cod=$?
confere ex-dono-diz-com-quem "sem frente gravada
perdida: $P.1
com: Ana" "$saida"
confere ex-dono-diz-com-quem 1 "$cod"
saida=$(frentes "$R" frente "$P" 1)
cod=$?
confere registro-de-ex-dono "frente $P.1 está com Ana. Se a frente inteira passou para você: frentes.sh assumir $P.1 --de \"Ana\"." "$saida"
confere registro-de-ex-dono 1 "$cod"
# A outra frente, que não tem dono em origin, grava e vale.
saida=$(frentes "$R" frente "$P" 2)
confere registro-de-ex-dono "frente $P.2 (plano $P)" "$saida"
frentes "$R" frente > /dev/null
confere registro-de-ex-dono 0 "$?"
# Ana chega e grava a 1: vale.
git -C "$R" config user.name Ana
saida=$(frentes "$R" frente "$P" 1)
confere registro-de-ex-dono "frente $P.1 (plano $P)" "$saida"
saida=$(frentes "$R" frente)
contem registro-de-ex-dono "dev: Ana" "$saida"
# A ref de origin não muda com o fetch que o teste fez: nada de rede no que o frente faz. Prova:
# com a ref apagada o registro volta a valer (sem origin, vale o registro).
git -C "$R" config user.name Caio
git -C "$R" update-ref -d refs/remotes/origin/desenv
frentes "$R" frente "$P" 1 > /dev/null
confere registro-de-ex-dono 0 "$?"
frentes "$R" frente > /dev/null
confere registro-de-ex-dono 0 "$?"

# Terminada e assumida por outra: a frente toda concluída no plano local, com Ana em origin, diz perdida e com,
# e não concluida.
git -C "$R" fetch -q origin
plano_md 2 pendente concluida pendente Ana > "$R/docs/plans/$P.md"
saida=$(frentes "$R" frente)
cod=$?
confere terminada-e-assumida-diz-perdida "sem frente gravada
perdida: $P.1
com: Ana" "$saida"
confere terminada-e-assumida-diz-perdida 1 "$cod"

# ---- sem registro nenhum: a primeira linha só, byte a byte como antes ----
R=$T/r11
novo_repo "$R" Caio
plano_md 2 pendente pendente pendente > "$R/docs/plans/$P.md"
commitar "$R" "plano"
saida=$(frentes "$R" frente)
cod=$?
confere sem-registro-so-a-primeira "sem frente gravada" "$saida"
confere sem-registro-so-a-primeira 1 "$cod"

# ---- frente-com-nome: --nome grava e compara por esse nome ----
R=$T/r7
novo_repo "$R" Caio
plano_md 2 pendente pendente pendente Ana > "$R/docs/plans/$P.md"
commitar "$R" "plano com Ana"
origin_de "$R"
saida=$(frentes "$R" frente "$P" 1)
cod=$?
confere frente-com-nome "frente $P.1 está com Ana. Se a frente inteira passou para você: frentes.sh assumir $P.1 --de \"Ana\"." "$saida"
confere frente-com-nome 1 "$cod"
saida=$(frentes "$R" frente "$P" 1 --nome Ana)
cod=$?
confere frente-com-nome "frente $P.1 (plano $P)" "$saida"
confere frente-com-nome 0 "$cod"
saida=$(frentes "$R" frente)
cod=$?
confere frente-com-nome 0 "$cod"
contem frente-com-nome "dev: Ana" "$saida"
# O nome vem do --nome também antes do número, e --nome sem valor é uso errado.
saida=$(frentes "$R" frente --nome Ana "$P" 1)
confere frente-com-nome "frente $P.1 (plano $P)" "$saida"
frentes "$R" frente "$P" 1 --nome > /dev/null
confere frente-com-nome 2 "$?"

# ---- registro-de-ex-dono com integracao: main (o dono vem de origin/main, e não de origin/desenv) ----
R=$T/r10
novo_repo "$R" Caio
mkdir -p "$R/spec"
printf '## Commit e release\n\nintegracao: main\n' > "$R/spec/convencoes.md"
plano_md 2 pendente pendente pendente Ana > "$R/docs/plans/$P.md"
commitar "$R" "plano com Ana"
git init -q --bare "$T/origin-r10.git"
git -C "$R" remote add origin "$T/origin-r10.git"
git -C "$R" push -q origin HEAD:refs/heads/desenv 2> /dev/null
git -C "$R" fetch -q origin 2> /dev/null
# Só a desenv tem o plano com Ana, e a integração é a main: sem a ref origin/main, vale o registro.
saida=$(frentes "$R" frente "$P" 1)
confere registro-de-ex-dono-main "frente $P.1 (plano $P)" "$saida"
git -C "$R" push -q origin HEAD:refs/heads/main 2> /dev/null
git -C "$R" fetch -q origin 2> /dev/null
saida=$(frentes "$R" frente "$P" 1)
confere registro-de-ex-dono-main "frente $P.1 está com Ana. Se a frente inteira passou para você: frentes.sh assumir $P.1 --de \"Ana\"." "$saida"
frentes "$R" frente > /dev/null
confere registro-de-ex-dono-main 1 "$?"

# ---- registro-de-ex-dono-neutra: `-`, linha sem valor, outra linha e sem o arquivo valem desenv ----
for v in traco vazio outra sem; do
  R=$T/r10-$v
  novo_repo "$R" Caio
  mkdir -p "$R/spec"
  case $v in
    traco) printf '## Commit e release\n\nintegracao: -\n' > "$R/spec/convencoes.md" ;;
    vazio) printf '## Commit e release\n\nintegracao:\n' > "$R/spec/convencoes.md" ;;
    outra) printf '## Commit e release\n\nci: verde\n' > "$R/spec/convencoes.md" ;;
  esac
  plano_md 2 pendente pendente pendente Ana > "$R/docs/plans/$P.md"
  commitar "$R" "plano com Ana"
  git init -q --bare "$T/origin-r10-$v.git"
  git -C "$R" remote add origin "$T/origin-r10-$v.git"
  git -C "$R" push -q origin HEAD:refs/heads/desenv 2> /dev/null
  git -C "$R" fetch -q origin 2> /dev/null
  saida=$(frentes "$R" frente "$P" 1)
  confere "registro-de-ex-dono-neutra-$v" "frente $P.1 está com Ana. Se a frente inteira passou para você: frentes.sh assumir $P.1 --de \"Ana\"." "$saida"
done

# ---- o vistos: sobrevive a regravar a mesma frente, e outra frente começa vazia ----
R=$T/r8
novo_repo "$R" Ana
plano_md 2 pendente pendente pendente > "$R/docs/plans/$P.md"
commitar "$R" "plano"
frentes "$R" frente "$P" 1 > /dev/null
sed 's/^vistos:.*/vistos: 11.2 33.4/' "$R/.git/prumo-frente" > "$R/.git/prumo-frente.t"
mv "$R/.git/prumo-frente.t" "$R/.git/prumo-frente"
frentes "$R" frente "$P" 1 > /dev/null
confere frente-guarda-vistos "vistos: 11.2 33.4" "$(grep '^vistos:' "$R/.git/prumo-frente")"
frentes "$R" frente "$P" 2 > /dev/null
confere frente-outra-zera-vistos "vistos:" "$(grep '^vistos:' "$R/.git/prumo-frente")"

# ---- nome com & \ | e aspas volta como foi dado; e o comando roda de uma subpasta ----
R=$T/r9
novo_repo "$R" Ana
plano_md 2 pendente pendente pendente > "$R/docs/plans/$P.md"
commitar "$R" "plano"
mkdir -p "$R/src/fundo"
nome_estranho='Ana & B \ C | "d" $HOME'
saida=$(cd "$R/src/fundo" && sh ../../spec/_fontes/frentes.sh frente "$P" 1 --nome "$nome_estranho" 2>&1)
confere frente-nome-estranho "frente $P.1 (plano $P)" "$saida"
saida=$(cd "$R/src/fundo" && sh ../../spec/_fontes/frentes.sh frente 2>&1)
contem frente-nome-estranho "dev: $nome_estranho" "$saida"
contem frente-de-subpasta "plano: docs/plans/$P.md" "$saida"

printf '%d caso(s): %d passaram, %d falharam\n' "$((passou + falhou))" "$passou" "$falhou"
[ "$falhou" -eq 0 ] && exit 0
printf '%s' "$falhas"
exit 1
