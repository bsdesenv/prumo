#!/bin/sh
# Harness do rodapé do commit (trailer.sh, pelo frentes.sh trailer e pelo commit-msg do kit).
#
# Cada caso faz commits de verdade num repositório descartável numa pasta mktemp, com o commit-msg
# do kit (e a casca frente-trailer e o spec-acompanha) num core.hooksPath de teste, e os scripts
# copiados ao lado dos hooks (como no kit: hooks/ e scripts/ irmãos). Nomes fictícios, nada de rede.
#
# Uso: sh pecas/scripts/frentes/trailer.test.sh

set -u
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
SCRIPTS=$(CDPATH= cd -- "$DIR/.." && pwd -P)
# Os hooks: no kit, pecas/hooks ao lado de pecas/scripts; instalado, spec/_fontes/hooks dentro da pasta dos scripts.
if [ -d "$SCRIPTS/../hooks" ]; then
  HOOKS=$(CDPATH= cd -- "$SCRIPTS/../hooks" && pwd -P)
else
  HOOKS=$(CDPATH= cd -- "$SCRIPTS/hooks" && pwd -P) || exit 1
fi

T=$(mktemp -d "${TMPDIR:-/tmp}/prumo-trailer-test.XXXXXX") || exit 1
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

# O kit de teste: hooks/ e scripts/ irmãos, sem os testes.
KIT=$T/kit
mkdir -p "$KIT/hooks" "$KIT/scripts"
cp "$HOOKS/commit-msg" "$HOOKS/frente-trailer" "$HOOKS/spec-acompanha" "$KIT/hooks/"
cp "$SCRIPTS/frentes.sh" "$SCRIPTS/verificar-plano.sh" "$KIT/scripts/"
cp -R "$SCRIPTS/frentes" "$KIT/scripts/frentes"
rm -f "$KIT"/scripts/frentes/*.test.sh

# plano_md <devs> <base> <status das 3 tarefas, separados por espaço> [<status do plano>]
# Três tarefas T-<base>, T-<base+1> e T-<base+2>. Com devs 2, nas frentes 0, 1 e 2; com devs 1, sem frente.
plano_md() {
  devs=$1
  a=$2
  b=$(($2 + 1))
  c=$(($2 + 2))
  set -- $3
  s1=$1
  s2=$2
  s3=$3
  cat <<EOF
# Feature: Pedido de teste

> status: ${4:-aprovado}

## Histórias

#### AC-001 — Contrato do pedido
#### AC-002 — Criar pedido
#### AC-003 — Relatório

## Grafo de execução

\`\`\`plano
limite: 2
devs: $devs
justificativa: teste de frentes
parada: etapa vermelha para a fila
motivo_serial: a fundação congela o contrato antes das frentes

### T-$a — Contrato [$s1]
- refs: AC-001
- depende: -
- escreve: src/types/pedido-$a.ts
- possui: ContratoPedido$a
- le: -
- contexto: -
- prova: o contrato existe
- verifica: npm test -- t-$a
- executor: mecanico
EOF
  [ "$devs" -ge 2 ] && printf -- '- frente: 0\n'
  cat <<EOF

### T-$b — Criar [$s2]
- refs: AC-002
- depende: T-$a
- escreve: src/pedidos/criar-$b.ts
- possui: -
- le: ContratoPedido$a
- contexto: -
- prova: o pedido é criado
- verifica: npm test -- t-$b
- executor: mecanico
EOF
  [ "$devs" -ge 2 ] && printf -- '- frente: 1\n'
  cat <<EOF

### T-$c — Relatório [$s3]
- refs: AC-003
- depende: T-$a
- escreve: src/relatorio/relatorio-$c.ts
- possui: -
- le: ContratoPedido$a
- contexto: -
- prova: o relatório lista o pedido
- verifica: npm test -- t-$c
- executor: mecanico
EOF
  [ "$devs" -ge 2 ] && printf -- '- frente: 2\n'
  printf '```\n'
}

# novo_repo <dir>: repositório com o core.hooksPath do kit de teste, com um commit inicial.
novo_repo() {
  rm -rf "$1"
  mkdir -p "$1/docs/plans"
  git init -q "$1"
  git -C "$1" config user.name Ana
  git -C "$1" config user.email "dev@exemplo.test"
  git -C "$1" config commit.gpgsign false
  git -C "$1" config core.hooksPath "$KIT/hooks"
  : > "$1/.gitkeep"
}

# base_do_repo <dir>: o commit inicial, depois dos planos escritos (sem o hook: não há T-NNN).
fechar_base() {
  git -C "$1" add -A
  git -C "$1" commit -q -m "base"
}

# commitar <dir> <mensagem> [<args do commit>]: um commit vazio pelo hook. Define SAIDA e COD.
commitar() {
  cd_=$1
  msg=$2
  shift 2
  SAIDA=$(git -C "$cd_" commit -q --allow-empty -m "$msg" "$@" 2>&1)
  COD=$?
}

# corpo <dir>: a mensagem do último commit.
corpo() { git -C "$1" log -1 --format=%B; }

# miolo <dir> <arquivo de mensagem>: o frentes.sh trailer direto, de dentro de <dir>. Define SAIDA e COD.
miolo() {
  SAIDA=$(cd "$1" && sh "$KIT/scripts/frentes.sh" trailer "$2" 2>&1)
  COD=$?
}

# conta <texto> <linha exata>: quantas linhas do texto são exatamente <linha>.
conta() { printf '%s\n' "$1" | grep -cxF -- "$2"; }

P=051226-9-pedido-de-teste
P1=051226-8-um-dev-so
PF=051226-7-ja-fechado

# ---- repositório A: um plano de 2 devs (T-900 a T-902), um de 1 dev (T-800), um fechado (T-700) ----
A=$T/a
novo_repo "$A"
plano_md 2 900 "pendente pendente pendente" > "$A/docs/plans/$P.md"
plano_md 1 800 "pendente pendente pendente" > "$A/docs/plans/$P1.md"
plano_md 1 700 "concluida concluida concluida" > "$A/docs/plans/$PF.md"
fechar_base "$A"

# ---- trailer-plano-e-frente: o T-NNN de plano com 2 devs ganha Plano e Frente, cada um na sua linha ----
commitar "$A" "feat: T-901 criar o pedido"
confere trailer-plano-e-frente 0 "$COD"
m=$(corpo "$A")
confere trailer-plano-e-frente 1 "$(conta "$m" "Plano: $P")"
confere trailer-plano-e-frente 1 "$(conta "$m" "Frente: $P.1")"
confere trailer-plano-e-frente "feat: T-901 criar o pedido" "$(printf '%s\n' "$m" | sed -n 1p)"
# O rodapé é um bloco de trailers de verdade, e o git log --grep o acha pelo id da frente.
confere trailer-plano-e-frente "Plano: $P
Frente: $P.1" "$(corpo "$A" | git interpret-trailers --parse)"
confere trailer-plano-e-frente 1 "$(git -C "$A" log --format=%H --grep "^Frente: $P.1\$" | wc -l | tr -d ' ')"
confere trailer-plano-e-frente 0 "$(git -C "$A" log --format=%H --grep "^Frente: $P.2\$" | wc -l | tr -d ' ')"
# Outra tarefa, outra frente: a frente vem do plano, pelo T-NNN.
commitar "$A" "feat: T-902 relatorio"
confere trailer-plano-e-frente 0 "$COD"
confere trailer-plano-e-frente 1 "$(conta "$(corpo "$A")" "Frente: $P.2")"
# Um plano de 1 dev ao lado do de 2: só o Plano.
commitar "$A" "feat: T-801 outro plano"
m=$(corpo "$A")
confere trailer-plano-e-frente 1 "$(conta "$m" "Plano: $P1")"
nao_contem trailer-plano-e-frente "Frente:" "$m"

# ---- trailer-um-dev-so-plano: com 1 dev e um só plano aberto, o commit com T-NNN ganha só o Plano (AC-912) ----
B=$T/b
novo_repo "$B"
plano_md 1 905 "pendente pendente pendente" > "$B/docs/plans/$P1.md"
fechar_base "$B"
commitar "$B" "feat: T-906 so um dev"
confere trailer-um-dev-so-plano 0 "$COD"
m=$(corpo "$B")
confere trailer-um-dev-so-plano 1 "$(conta "$m" "Plano: $P1")"
nao_contem trailer-um-dev-so-plano "Frente:" "$m"
confere trailer-um-dev-so-plano "Plano: $P1" "$(corpo "$B" | git interpret-trailers --parse)"

# ---- trailer-sem-registro-grava: sem frente gravada o rodapé sai igual, e nada cria o registro ----
[ -f "$A/.git/prumo-frente" ] && falha trailer-sem-registro-grava "havia registro de frente no teste"
commitar "$A" "fix: T-900 sem registro"
confere trailer-sem-registro-grava 0 "$COD"
m=$(corpo "$A")
confere trailer-sem-registro-grava 1 "$(conta "$m" "Plano: $P")"
confere trailer-sem-registro-grava 1 "$(conta "$m" "Frente: $P.0")"
[ -f "$A/.git/prumo-frente" ] && falha trailer-sem-registro-grava "o hook criou o registro da frente"
# A frente gravada igual à do T-NNN passa e grava o mesmo rodapé.
(cd "$A" && sh "$KIT/scripts/frentes.sh" frente "$P" 1 > /dev/null 2>&1)
commitar "$A" "fix: T-901 com registro igual"
confere trailer-sem-registro-grava 0 "$COD"
confere trailer-sem-registro-grava 1 "$(conta "$(corpo "$A")" "Frente: $P.1")"

# ---- trailer-frente-errada-recusa: frente gravada diferente da do T-NNN sai 1 e não faz commit ----
(cd "$A" && sh "$KIT/scripts/frentes.sh" frente "$P" 2 > /dev/null 2>&1)
antes=$(git -C "$A" rev-parse HEAD)
total=$(git -C "$A" rev-list --count HEAD)
commitar "$A" "feat: T-901 de outra frente"
[ "$COD" -ne 0 ] && ok || falha trailer-frente-errada-recusa "o commit passou"
contem trailer-frente-errada-recusa "T-901 é da frente $P.1; esta pasta está na frente $P.2" "$SAIDA"
confere trailer-frente-errada-recusa "$antes" "$(git -C "$A" rev-parse HEAD)"
confere trailer-frente-errada-recusa "$total" "$(git -C "$A" rev-list --count HEAD)"
# O miolo, direto, sai exatamente 1 e não toca a mensagem.
printf 'feat: T-901 de outra frente\n' > "$T/msg-errada"
miolo "$A" "$T/msg-errada"
confere trailer-frente-errada-recusa 1 "$COD"
contem trailer-frente-errada-recusa "T-901 é da frente $P.1; esta pasta está na frente $P.2" "$SAIDA"
confere trailer-frente-errada-recusa "feat: T-901 de outra frente" "$(cat "$T/msg-errada")"
# A tarefa da frente gravada passa.
commitar "$A" "feat: T-902 da minha frente"
confere trailer-frente-errada-recusa 0 "$COD"
confere trailer-frente-errada-recusa 1 "$(conta "$(corpo "$A")" "Frente: $P.2")"
# O registro de plano que já não vale (plano fechado) vale como sem frente gravada: não recusa.
rm -f "$A/.git/prumo-frente"

# ---- trailer-duas-frentes-recusa: dois T-NNN de frentes diferentes no mesmo assunto saem 1 ----
antes=$(git -C "$A" rev-parse HEAD)
commitar "$A" "feat: T-901 T-902 duas tarefas"
[ "$COD" -ne 0 ] && ok || falha trailer-duas-frentes-recusa "o commit passou"
contem trailer-duas-frentes-recusa "T-901" "$SAIDA"
contem trailer-duas-frentes-recusa "T-902" "$SAIDA"
contem trailer-duas-frentes-recusa "frentes diferentes" "$SAIDA"
confere trailer-duas-frentes-recusa "$antes" "$(git -C "$A" rev-parse HEAD)"
printf 'feat: T-901 T-902 duas tarefas\n' > "$T/msg-duas"
miolo "$A" "$T/msg-duas"
confere trailer-duas-frentes-recusa 1 "$COD"
confere trailer-duas-frentes-recusa "feat: T-901 T-902 duas tarefas" "$(cat "$T/msg-duas")"
# Dois T-NNN da mesma frente passam, com um rodapé só (o plano de 1 dev, T-801 T-802).
commitar "$A" "feat: T-801 T-802 mesma frente"
confere trailer-duas-frentes-recusa 0 "$COD"
confere trailer-duas-frentes-recusa 1 "$(conta "$(corpo "$A")" "Plano: $P1")"
# O mesmo T-NNN em dois planos abertos também sai 1, e diz os planos.
plano_md 1 800 "pendente pendente pendente" > "$A/docs/plans/051226-6-repete-id.md"
printf 'feat: T-800 id repetido\n' > "$T/msg-repete"
miolo "$A" "$T/msg-repete"
confere trailer-duas-frentes-recusa 1 "$COD"
contem trailer-duas-frentes-recusa "$P1" "$SAIDA"
contem trailer-duas-frentes-recusa "051226-6-repete-id" "$SAIDA"
rm -f "$A/docs/plans/051226-6-repete-id.md"

# ---- trailer-sem-tarefa-nada-muda: assunto sem T-NNN não muda a mensagem ----
antes_n=$(git -C "$A" rev-list --count HEAD)
commitar "$A" "chore: nada de tarefa aqui"
confere trailer-sem-tarefa-nada-muda 0 "$COD"
confere trailer-sem-tarefa-nada-muda "chore: nada de tarefa aqui" "$(corpo "$A")"
confere trailer-sem-tarefa-nada-muda $((antes_n + 1)) "$(git -C "$A" rev-list --count HEAD)"
# O T-NNN só no corpo, e não no assunto, também não conta.
commitar "$A" "chore: assunto limpo

corpo cita T-901 e T-902."
confere trailer-sem-tarefa-nada-muda "chore: assunto limpo

corpo cita T-901 e T-902." "$(corpo "$A")"
# O miolo direto: mensagem do editor sem T-NNN fica byte a byte.
printf 'chore: nada\n\n# comentario do editor\n' > "$T/msg-nada"
cp "$T/msg-nada" "$T/msg-nada.orig"
miolo "$A" "$T/msg-nada"
confere trailer-sem-tarefa-nada-muda 0 "$COD"
confere trailer-sem-tarefa-nada-muda "" "$(cmp "$T/msg-nada" "$T/msg-nada.orig" 2>&1)"

# ---- trailer-plano-fechado-nada-muda: T-NNN de plano fechado, ou sem plano, não muda a mensagem ----
commitar "$A" "fix: T-701 plano fechado"
confere trailer-plano-fechado-nada-muda 0 "$COD"
confere trailer-plano-fechado-nada-muda "fix: T-701 plano fechado" "$(corpo "$A")"
commitar "$A" "fix: T-999 nenhum plano tem"
confere trailer-plano-fechado-nada-muda 0 "$COD"
confere trailer-plano-fechado-nada-muda "fix: T-999 nenhum plano tem" "$(corpo "$A")"
# O plano que vira concluído deixa de ter rodapé: fecha o B inteiro e o T-NNN passa a não mudar.
plano_md 1 905 "concluida concluida concluida" > "$B/docs/plans/$P1.md"
commitar "$B" "fix: T-907 depois de fechar"
confere trailer-plano-fechado-nada-muda 0 "$COD"
confere trailer-plano-fechado-nada-muda "fix: T-907 depois de fechar" "$(corpo "$B")"
plano_md 1 905 "pendente pendente pendente" > "$B/docs/plans/$P1.md"

# ---- trailer-chave-de-ticket-nada-muda: CHAT-901 não é T-901, e T-901 T-902 acham os dois ----
commitar "$A" "fix: CHAT-901 corrige o login"
confere trailer-chave-de-ticket-nada-muda 0 "$COD"
confere trailer-chave-de-ticket-nada-muda "fix: CHAT-901 corrige o login" "$(corpo "$A")"
commitar "$A" "fix: ABC-T-901 e FOO_T-902 e xT-900"
confere trailer-chave-de-ticket-nada-muda 0 "$COD"
confere trailer-chave-de-ticket-nada-muda "fix: ABC-T-901 e FOO_T-902 e xT-900" "$(corpo "$A")"
# A chave de ticket ao lado do T-NNN de verdade: só o T-NNN conta.
commitar "$A" "fix: CHAT-902 junto de T-901"
confere trailer-chave-de-ticket-nada-muda 0 "$COD"
confere trailer-chave-de-ticket-nada-muda 1 "$(conta "$(corpo "$A")" "Frente: $P.1")"
# T-901 T-902 acham os dois (a fronteira à esquerda não come o espaço do separador).
printf 'feat: T-901 T-902 juntas\n' > "$T/msg-dois"
miolo "$A" "$T/msg-dois"
confere trailer-chave-de-ticket-nada-muda 1 "$COD"
contem trailer-chave-de-ticket-nada-muda "T-901 (frente $P.1)" "$SAIDA"
contem trailer-chave-de-ticket-nada-muda "T-902 (frente $P.2)" "$SAIDA"
# E no plano de 1 dev, T-905 T-906 são a mesma frente: passa com um Plano só.
commitar "$B" "feat: T-905 T-906 as duas"
confere trailer-chave-de-ticket-nada-muda 0 "$COD"
m=$(corpo "$B")
confere trailer-chave-de-ticket-nada-muda 1 "$(conta "$m" "Plano: $P1")"
commitar "$B" "fix: CHAT-905 chave de outro sistema"
confere trailer-chave-de-ticket-nada-muda "fix: CHAT-905 chave de outro sistema" "$(corpo "$B")"

# ---- trailer-mensagem-do-editor: a mensagem do editor, com comentários e sem rodapé, passa ----
# O GIT_EDITOR é o `true`: a mensagem fica como o git a montou, o assunto e os comentários do modelo.
echo "mudanca" > "$A/arquivo.txt"
git -C "$A" add arquivo.txt
SAIDA=$(GIT_EDITOR=true git -C "$A" commit -q -e -m "feat: T-901 pelo editor" 2>&1)
confere trailer-mensagem-do-editor 0 "$?"
m=$(corpo "$A")
confere trailer-mensagem-do-editor "feat: T-901 pelo editor

Plano: $P
Frente: $P.1" "$m"
nao_contem trailer-mensagem-do-editor "#" "$m"
# Com o diff do -v (tesoura) na mensagem do editor.
echo "mais" >> "$A/arquivo.txt"
git -C "$A" add arquivo.txt
SAIDA=$(GIT_EDITOR=true git -C "$A" commit -q -v -e -m "feat: T-901 pelo editor com diff" 2>&1)
confere trailer-mensagem-do-editor 0 "$?"
confere trailer-mensagem-do-editor "Plano: $P
Frente: $P.1" "$(corpo "$A" | git interpret-trailers --parse)"
confere trailer-mensagem-do-editor "feat: T-901 pelo editor com diff" "$(corpo "$A" | sed -n 1p)"
# O miolo direto, com um corpo e outro trailer já no rodapé: o Plano entra depois dele, e os comentários ficam.
printf 'feat: T-901 com corpo\n\ncorpo da mudança\n\nSpec-OK: motivo\n\n# Please enter the commit message\n# Lines starting with # are ignored\n' > "$T/msg-editor"
miolo "$A" "$T/msg-editor"
confere trailer-mensagem-do-editor 0 "$COD"
confere trailer-mensagem-do-editor "feat: T-901 com corpo

corpo da mudança

Spec-OK: motivo
Plano: $P
Frente: $P.1

# Please enter the commit message
# Lines starting with # are ignored" "$(cat "$T/msg-editor")"

# ---- trailer-amend-nao-duplica: refazer a mensagem não repete o rodapé ----
commitar "$A" "feat: T-901 para emendar"
confere trailer-amend-nao-duplica 0 "$COD"
# Sem -m: a mensagem volta ao editor com o rodapé que já tinha (o commit é vazio: --allow-empty).
SAIDA=$(GIT_EDITOR=true git -C "$A" commit -q --allow-empty --amend 2>&1)
confere trailer-amend-nao-duplica 0 "$?"
m=$(corpo "$A")
confere trailer-amend-nao-duplica 1 "$(conta "$m" "Plano: $P")"
confere trailer-amend-nao-duplica 1 "$(conta "$m" "Frente: $P.1")"
# Duas emendas seguidas, uma delas com -m e a mesma mensagem já com o rodapé.
SAIDA=$(GIT_EDITOR=true git -C "$A" commit -q --allow-empty --amend 2>&1)
confere trailer-amend-nao-duplica 0 "$?"
SAIDA=$(git -C "$A" commit -q --allow-empty --amend -m "feat: T-901 para emendar

Plano: $P
Frente: $P.1" 2>&1)
confere trailer-amend-nao-duplica 0 "$?"
m=$(corpo "$A")
confere trailer-amend-nao-duplica 1 "$(conta "$m" "Plano: $P")"
confere trailer-amend-nao-duplica 1 "$(conta "$m" "Frente: $P.1")"
confere trailer-amend-nao-duplica "Plano: $P
Frente: $P.1" "$(printf '%s\n' "$m" | git interpret-trailers --parse)"
# O miolo direto duas vezes na mesma mensagem: a segunda não muda nada.
printf 'feat: T-901 duas vezes\n' > "$T/msg-2x"
miolo "$A" "$T/msg-2x"
cp "$T/msg-2x" "$T/msg-2x.1"
miolo "$A" "$T/msg-2x"
confere trailer-amend-nao-duplica 0 "$COD"
confere trailer-amend-nao-duplica "" "$(cmp "$T/msg-2x" "$T/msg-2x.1" 2>&1)"

# ---- o miolo sai só 0 ou 1 ----
miolo "$A" "$T/nao-existe"
confere trailer-sai-so-0-ou-1 1 "$COD"
miolo "$A" ""
confere trailer-sai-so-0-ou-1 1 "$COD"
SAIDA=$(cd "$A" && sh "$KIT/scripts/frentes/trailer.sh" 2>&1)
confere trailer-sai-so-0-ou-1 1 "$?"
# Fora de um repositório git: sai 0 sem mexer.
mkdir -p "$T/fora"
printf 'feat: T-901 fora\n' > "$T/fora/msg"
SAIDA=$(cd "$T/fora" && GIT_CEILING_DIRECTORIES=$T sh "$KIT/scripts/frentes.sh" trailer "$T/fora/msg" 2>&1)
confere trailer-sai-so-0-ou-1 0 "$?"
confere trailer-sai-so-0-ou-1 "feat: T-901 fora" "$(cat "$T/fora/msg")"

printf '%d caso(s): %d passaram, %d falharam\n' "$((passou + falhou))" "$passou" "$falhou"
[ "$falhou" -eq 0 ] && exit 0
printf '%s' "$falhas"
exit 1
