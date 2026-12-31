#!/bin/sh
# Harness do assumir (assumir.sh, pelo frentes.sh assumir).
#
# Tudo numa pasta mktemp, com limpeza por trap: um repositório bare como origin, uma semente que o
# alimenta e clones por caso, com os scripts em spec/_fontes/ (como num projeto instalado) e um plano de
# teste com devs 2. Nomes fictícios, nada de rede, nenhum push, fetch ou commit fora da pasta temporária.
# O TMPDIR do assumir é uma pasta só dele, para provar que nada sobra (worktree temporário e pasta de
# trabalho). A corrida e o SIGTERM são provocados por um hook de pre-commit do clone, que é o ponto em
# que o assumir já leu o remoto e ainda não enviou: o hook faz o push do outro dev, ou espera o teste
# soltar o sinal.
#
# Uso: sh pecas/scripts/frentes/assumir.test.sh

set -u
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
SCRIPTS=$(CDPATH= cd -- "$DIR/.." && pwd -P)

T=$(mktemp -d "${TMPDIR:-/tmp}/prumo-assumir-test.XXXXXX") || exit 1
T=$(CDPATH= cd -- "$T" && pwd -P)
trap 'rm -rf "$T"' EXIT
# Sinal: diz qual chegou no stderr e sai 1 (o EXIT acima remove a pasta de trabalho).
sair_pelo_sinal() {
  printf 'assumir.test: sinal %s; saindo com 1\n' "$1" >&2
  exit 1
}
trap 'sair_pelo_sinal HUP' HUP
trap 'sair_pelo_sinal INT' INT
trap 'sair_pelo_sinal TERM' TERM

# Isola do git do usuário: nada de config global, nada de hook global.
mkdir -p "$T/home" "$T/tmp"
HOME=$T/home
export HOME
GIT_CONFIG_NOSYSTEM=1
export GIT_CONFIG_NOSYSTEM
GIT_CONFIG_GLOBAL=/dev/null
export GIT_CONFIG_GLOBAL
# O relógio do comunicado da troca de dono.
PRUMO_AGORA=061226-1000
export PRUMO_AGORA
# A pasta temporária dos scripts testados: tem de voltar vazia depois de cada saída.
TMPDIR=$T/tmp
export TMPDIR

passou=0
falhou=0
falhas=""

ok() { passou=$((passou + 1)); }
falha() {
  falhou=$((falhou + 1))
  falhas="${falhas}  FALHA $1: $2
"
}
confere() {
  if [ "$2" = "$3" ]; then ok; else falha "$1" "esperado [$2], obtido [$3]"; fi
}
contem() {
  case $3 in *"$2"*) ok ;; *) falha "$1" "faltou [$2] em [$3]" ;; esac
}
nao_contem() {
  case $3 in *"$2"*) falha "$1" "não devia ter [$2] em [$3]" ;; *) ok ;; esac
}

P=051226-9-pedido-de-teste
PLANO=docs/plans/$P.md
PASTA=docs/plans/$P

# O plano de teste, devs 2: T-001 (fundação, concluída), T-002 (frente 1) e T-003 (frente 2).
plano_md() {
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
devs: 2
justificativa: teste de frentes
parada: etapa vermelha para a fila
motivo_serial: a fundação congela o contrato antes das frentes

### T-001 — Contrato [concluida]
- refs: AC-001
- depende: -
- escreve: src/types/pedido.ts
- possui: ContratoPedido
- le: -
- contexto: -
- prova: o contrato existe
- verifica: npm test -- t-001
- executor: mecanico
- frente: 0

### T-002 — Criar [pendente]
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

### T-003 — Relatório [pendente]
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
\`\`\`

## Orientação por frente

### Frente 1
objetivo: Criar o pedido.
da fundação: O contrato do pedido, em src/types/pedido.ts.
cuidado: -

### Frente 2
objetivo: O relatório do pedido.
da fundação: O mesmo contrato.
cuidado: Não mexa em src/pedidos.

## Comunicados

### Frente 0

## Execução

### Frente 0
EOF
}

# frentes <dir> <argumentos>: roda o frentes.sh do repositório a partir de <dir>.
frentes() {
  fd=$1
  shift
  (cd "$fd" && sh spec/_fontes/frentes.sh "$@" 2>&1)
}
# assumir <dir> <argumentos>
assumir() {
  fd=$1
  shift
  (cd "$fd" && sh spec/_fontes/frentes.sh assumir "$@" 2>&1)
}

# trocar_linha <arquivo> <de> <para>: troca a linha inteira que é igual a <de>, sem sed -i. O <para>
# pode ter várias linhas e vai pelo ambiente: o awk do macOS recusa quebra de linha em `-v`
# ("newline in string") e o `mv` nunca roda, então o arquivo ficava como estava.
trocar_linha() {
  DE=$2 PARA=$3 awk '$0 == ENVIRON["DE"] { print ENVIRON["PARA"]; next } { print }' "$1" > "$1.novo" && mv "$1.novo" "$1"
}
# tirar_prefixo <arquivo> <prefixo>: tira a linha que começa por <prefixo>.
tirar_linha() {
  awk -v p="$2" 'index($0, p) == 1 { next } { print }' "$1" > "$1.novo" && mv "$1.novo" "$1"
}

# configurar <dir> <nome> <email>
configurar() {
  git -C "$1" config user.name "$2"
  git -C "$1" config user.email "$3"
  git -C "$1" config commit.gpgsign false
}

# semear <dir> <bare> <ignorar>: repositório com os scripts em spec/_fontes/, o plano com a fundação
# concluída, os prompts e o README, enviado ao bare (branch desenv).
# Com <ignorar> 1, spec/_fontes/ fica fora do git (o .gitignore o lista).
semear() {
  rm -rf "$1" "$2"
  mkdir -p "$1/spec/_fontes" "$1/docs/plans"
  cp "$SCRIPTS/frentes.sh" "$SCRIPTS/verificar-plano.sh" "$1/spec/_fontes/"
  cp -R "$SCRIPTS/frentes" "$1/spec/_fontes/frentes"
  rm -f "$1"/spec/_fontes/frentes/*.test.sh
  git init -q "$1"
  git -C "$1" symbolic-ref HEAD refs/heads/desenv
  configurar "$1" Semente semente@exemplo.test
  [ "$3" = 1 ] && printf 'spec/_fontes/\n' > "$1/.gitignore"
  printf 'leia-me\n' > "$1/LEIA.txt"
  plano_md > "$1/$PLANO"
  frentes "$1" prompts "$P" > /dev/null
  git -C "$1" add -A
  git -C "$1" commit -q -m "plano com prompts"
  git init -q --bare "$2"
  git -C "$2" symbolic-ref HEAD refs/heads/desenv
  git -C "$1" push -q "$2" HEAD:refs/heads/desenv
}

SEM=$T/semente
BASE=$T/base.git
semear "$SEM" "$BASE" 0

# ---- trocar-linha-multilinha: o auxiliar do teste troca uma linha por duas, com o awk de qualquer SO ----
printf 'a\ndevs: 2\nb\n' > "$T/tl.txt"
trocar_linha "$T/tl.txt" "devs: 2" "devs: 2
dev_1: Ana"
confere trocar-linha-multilinha "a|devs: 2|dev_1: Ana|b" "$(paste -s -d '|' "$T/tl.txt")"
rm -f "$T/tl.txt"

# caso <nome> <user.name> <user.email>: um origin próprio (cópia do base) e um clone. Define O e C.
caso() {
  O=$T/$1-origin.git
  C=$T/$1
  rm -rf "$O" "$C"
  cp -R "$BASE" "$O"
  git clone -q "$O" "$C" 2> /dev/null
  configurar "$C" "$2" "$3"
}
# clone_de <origin> <dir> <user.name> <user.email>
clone_de() {
  rm -rf "$2"
  git clone -q "$1" "$2" 2> /dev/null
  configurar "$2" "$3" "$4"
}
# mudar_origin <origin> <mensagem> <função de edição, que recebe a pasta do plano.md>: um clone à parte
# edita, commita e envia ao origin.
mudar_origin() {
  rm -rf "$T/mao"
  clone_de "$1" "$T/mao" Mao mao@exemplo.test
  "$3" "$T/mao"
  git -C "$T/mao" add -A
  git -C "$T/mao" commit -q -m "$2"
  git -C "$T/mao" push -q origin HEAD:refs/heads/desenv
}

sha_de() { git -C "$1" rev-parse refs/heads/desenv; }
wts_de() { git -C "$1" worktree list; }
branch_de() { git -C "$1" rev-parse --abbrev-ref HEAD; }
vazio_tmp() { ls -A "$T/tmp"; }

# sem_rastro <caso> <clone> <origin> <sha antes> <worktrees antes>: nada no remoto, nenhum registro,
# nenhum worktree a mais, o branch de antes e a pasta temporária vazia.
sem_rastro() {
  confere "$1" "$4" "$(sha_de "$3")"
  [ -f "$2/.git/prumo-frente" ] && falha "$1" "gravou o registro" || ok
  confere "$1" "$5" "$(wts_de "$2")"
  confere "$1" "desenv" "$(branch_de "$2")"
  confere "$1" "" "$(vazio_tmp)"
}

# ---- assume: o commit soma a linha dev_1, regera o README e o prompt sai na tela ----
caso assume Ana ana@exemplo.test
antes=$(sha_de "$O")
saida=$(assumir "$C" "$P.1")
cod=$?
depois=$(sha_de "$O")
confere assume 0 "$cod"
contem assume "# Prompt da frente $P.1" "$saida"
confere assume 1 "$(git -C "$O" rev-list --count "$antes..$depois")"
confere assume "$PLANO
$PASTA/README.md" "$(git -C "$O" diff --name-only "$antes" "$depois")"
confere assume "+dev_1: Ana" "$(git -C "$O" diff -U0 "$antes" "$depois" -- "$PLANO" | grep '^[+-][^+-]')"
confere assume "frente/$P.1" "$(branch_de "$C")"
reg=$(frentes "$C" frente)
contem assume "frente: $P.1" "$reg"
contem assume "dev: Ana" "$reg"
confere assume "" "$(vazio_tmp)"
confere assume "$(wts_de "$C" | wc -l | tr -d ' ')" 1
# ---- assume-gera-readme: o plano e o README no mesmo commit, e o README traz o nome ----
confere assume-gera-readme "$PLANO
$PASTA/README.md" "$(git -C "$O" show --name-only --format= "$depois")"
contem assume-gera-readme "Ana" "$(git -C "$O" show "$depois:$PASTA/README.md")"
nao_contem assume-gera-readme "Ana" "$(git -C "$O" show "$antes:$PASTA/README.md")"
# ---- assume-trailers: o commit leva o Plano: e o Frente:, e o git log --grep acha ----
msg=$(git -C "$O" log -1 --format=%B "$depois")
contem assume-trailers "docs(plans): Ana assume a frente $P.1" "$msg"
contem assume-trailers "
Plano: $P
Frente: $P.1" "$msg"
confere assume-trailers "$depois" "$(git -C "$O" log --grep "^Frente: $P.1\$" --format=%H)"
confere assume-trailers "ana@exemplo.test" "$(git -C "$O" log -1 --format=%ae "$depois")"
# A conferência dos prompts e do README segue verde depois do assumir.
confere assume-conferir-verde 0 "$(
  frentes "$C" prompts --conferir "$P" > /dev/null
  echo $?
)"

# ---- assume-de-novo: sem commit novo, o prompt na tela ----
saida=$(assumir "$C" "$P.1")
cod=$?
confere assume-de-novo 0 "$cod"
contem assume-de-novo "# Prompt da frente $P.1" "$saida"
confere assume-de-novo "$depois" "$(sha_de "$O")"
confere assume-de-novo "" "$(vazio_tmp)"
# ---- assume-de-novo-arvore-suja: a árvore suja não impede a conferência ----
printf 'sujo\n' >> "$C/LEIA.txt"
saida=$(assumir "$C" "$P.1")
cod=$?
confere assume-de-novo-arvore-suja 0 "$cod"
contem assume-de-novo-arvore-suja "# Prompt da frente $P.1" "$saida"
confere assume-de-novo-arvore-suja "$depois" "$(sha_de "$O")"
# ---- assume-readme-velho-passa: o dev_1 gravado por PR (sem regerar o README) não impede ----
caso readme Ana ana@exemplo.test
pr_do_dev() { trocar_linha "$1/$PLANO" "devs: 2" "devs: 2
dev_1: Ana"; }
mudar_origin "$O" "grava dev_1 por PR" pr_do_dev
contem readme-preparo "dev_1: Ana" "$(git -C "$O" show "refs/heads/desenv:$PLANO")"
antes=$(sha_de "$O")
saida=$(assumir "$C" "$P.1")
cod=$?
confere assume-readme-velho-passa 0 "$cod"
contem assume-readme-velho-passa "# Prompt da frente $P.1" "$saida"
confere assume-readme-velho-passa "$antes" "$(sha_de "$O")"
contem assume-readme-velho-passa "README velho" "$(frentes "$C" prompts --conferir "$P")"
confere assume-readme-velho-passa "frente/$P.1" "$(branch_de "$C")"
# Quem assume a outra frente regera o README, com os dois nomes, no mesmo commit.
clone_de "$O" "$T/readme-bia" Bia bia@exemplo.test
saida=$(assumir "$T/readme-bia" "$P.2")
confere assume-readme-velho-passa 0 "$?"
readme=$(git -C "$O" show "refs/heads/desenv:$PASTA/README.md")
contem assume-readme-velho-passa "Ana" "$readme"
contem assume-readme-velho-passa "Bia" "$readme"
confere assume-readme-velho-passa "" "$(vazio_tmp)"

# ---- frente-ocupada e troca-com-de ----
caso troca Ana ana@exemplo.test
assumir "$C" "$P.1" > /dev/null
dono=$(sha_de "$O")
clone_de "$O" "$T/troca-bia" Bia bia@exemplo.test
wts=$(wts_de "$T/troca-bia")
saida=$(assumir "$T/troca-bia" "$P.1")
cod=$?
confere frente-ocupada 1 "$cod"
contem frente-ocupada "frente $P.1 está com Ana" "$saida"
sem_rastro frente-ocupada "$T/troca-bia" "$O" "$dono" "$wts"
saida=$(assumir "$T/troca-bia" "$P.1" --de Carlos)
confere frente-ocupada 1 "$?"
contem frente-ocupada "está com Ana" "$saida"
sem_rastro frente-ocupada "$T/troca-bia" "$O" "$dono" "$wts"
saida=$(assumir "$T/troca-bia" "$P.1" --de Ana)
cod=$?
confere troca-com-de 0 "$cod"
contem troca-com-de "# Prompt da frente $P.1" "$saida"
novo=$(sha_de "$O")
confere troca-com-de 1 "$(git -C "$O" rev-list --count "$dono..$novo")"
confere troca-com-de "-dev_1: Ana
+dev_1: Bia" "$(git -C "$O" diff -U0 "$dono" "$novo" -- "$PLANO" | grep '^[+-]dev_')"
contem troca-com-de "a frente $P.1 passou de Ana para Bia." "$(git -C "$O" show "$novo:$PLANO")"
contem troca-com-de "- **C-061226-1000-$P.1 → $P.1:** @" "$(git -C "$O" show "$novo:$PLANO")"
# O comunicado fica sob a ### Frente 1 de ## Comunicados.
confere troca-com-de "### Frente 1" "$(git -C "$O" show "$novo:$PLANO" | awk '/^## Comunicados/ { c = 1 } c && /^### Frente/ { f = $0 } c && /passou de Ana para Bia/ { print f; exit }')"
mkdir -p "$T/troca-val/docs/plans"
git -C "$O" show "$novo:$PLANO" > "$T/troca-val/$PLANO"
saida=$(cd "$T/troca-val" && sh "$SCRIPTS/verificar-plano.sh" "$PLANO" 2>&1)
confere troca-com-de 0 "$?"
contem troca-com-de "Bia assume a frente $P.1" "$(git -C "$O" log -1 --format=%B "$novo")"
contem troca-com-de "Frente: $P.1" "$(git -C "$O" log -1 --format=%B "$novo")"
confere troca-com-de "" "$(vazio_tmp)"

# ---- recusa-diz-como-assumir: sem --de, ou com o nome errado, a recusa diz o comando com o nome de quem está com a frente ----
caso recusa Ana ana@exemplo.test
assumir "$C" "$P.1" > /dev/null
dono=$(sha_de "$O")
clone_de "$O" "$T/recusa-bia" Bia bia@exemplo.test
wts=$(wts_de "$T/recusa-bia")
saida=$(assumir "$T/recusa-bia" "$P.1")
confere recusa-diz-como-assumir 1 "$?"
contem recusa-diz-como-assumir "frente $P.1 está com Ana. A frente é inteira de uma pessoa só: se ela passou para você, repita com --de \"Ana\"." "$saida"
sem_rastro recusa-diz-como-assumir "$T/recusa-bia" "$O" "$dono" "$wts"
saida=$(assumir "$T/recusa-bia" "$P.1" --de Carlos)
confere recusa-diz-como-assumir 1 "$?"
contem recusa-diz-como-assumir "repita com --de \"Ana\"." "$saida"
sem_rastro recusa-diz-como-assumir "$T/recusa-bia" "$O" "$dono" "$wts"
saida=$(assumir "$T/recusa-bia" "$P.1" --de Ana)
confere recusa-diz-como-assumir 0 "$?"
contem recusa-diz-como-assumir "# Prompt da frente $P.1" "$saida"
confere recusa-diz-como-assumir "frente/$P.1" "$(branch_de "$T/recusa-bia")"

# ---- troca-diz-o-que-nao-veio: a troca de dono diz, antes do prompt, de quem veio a frente e como ver o que ficou pelo meio ----
caso troca-diz Ana ana@exemplo.test
assumir "$C" "$P.1" > /dev/null
clone_de "$O" "$T/troca-diz-bia" Bia bia@exemplo.test
saida=$(assumir "$T/troca-diz-bia" "$P.1" --de Ana)
confere troca-diz-o-que-nao-veio 0 "$?"
linha1="A frente $P.1 passou de Ana para você, inteira. Aqui só está o que Ana enviou à desenv."
linha2="Se o branch frente/$P.1 está no servidor, o que ficou pelo meio se vê com: git fetch origin frente/$P.1 && git log --oneline origin/desenv..FETCH_HEAD. Para trazer: git cherry-pick <commit>."
confere troca-diz-o-que-nao-veio "$linha1
$linha2
$(cat "$T/troca-diz-bia/$PASTA/frente-1/prompt.md")" "$saida"
# Sem troca (o dono repete), a saída é só o prompt, byte a byte.
saida=$(assumir "$T/troca-diz-bia" "$P.1")
confere troca-diz-o-que-nao-veio 0 "$?"
nao_contem troca-diz-o-que-nao-veio "passou de" "$saida"
confere troca-diz-o-que-nao-veio "$(cat "$T/troca-diz-bia/$PASTA/frente-1/prompt.md")" "$saida"
confere troca-diz-o-que-nao-veio "" "$(vazio_tmp)"

# ---- mesmo-nome-outro-email: o mesmo nome com outro e-mail é outra pessoa ----
caso mesmonome Ana ana@exemplo.test
assumir "$C" "$P.1" > /dev/null
dono=$(sha_de "$O")
clone_de "$O" "$T/mesmonome-outra" Ana outra@exemplo.test
wts=$(wts_de "$T/mesmonome-outra")
saida=$(assumir "$T/mesmonome-outra" "$P.1")
cod=$?
confere mesmo-nome-outro-email 1 "$cod"
contem mesmo-nome-outro-email "frente $P.1 está com Ana" "$saida"
sem_rastro mesmo-nome-outro-email "$T/mesmonome-outra" "$O" "$dono" "$wts"
saida=$(assumir "$T/mesmonome-outra" "$P.1" --de Ana)
confere mesmo-nome-outro-email 1 "$?"
sem_rastro mesmo-nome-outro-email "$T/mesmonome-outra" "$O" "$dono" "$wts"

# ---- nome-generico: vazio, root e ubuntu pedem --nome e não deixam rastro ----
caso generico Ana ana@exemplo.test
antes=$(sha_de "$O")
wts=$(wts_de "$C")
saida=$(assumir "$C" "$P.1" --nome root)
confere nome-generico 2 "$?"
contem nome-generico "--nome" "$saida"
sem_rastro nome-generico "$C" "$O" "$antes" "$wts"
saida=$(assumir "$C" "$P.1" --nome ubuntu)
confere nome-generico 2 "$?"
sem_rastro nome-generico "$C" "$O" "$antes" "$wts"
git -C "$C" config user.name ""
saida=$(assumir "$C" "$P.1")
confere nome-generico 2 "$?"
contem nome-generico "--nome" "$saida"
sem_rastro nome-generico "$C" "$O" "$antes" "$wts"
saida=$(assumir "$C" "$P.1" --nome "Cris")
confere nome-generico 0 "$?"
contem nome-generico "dev_1" "$(git -C "$O" show "refs/heads/desenv:$PLANO")"
contem nome-generico "dev_1: Cris" "$(git -C "$O" show "refs/heads/desenv:$PLANO")"

# ---- arvore-suja ----
caso suja Ana ana@exemplo.test
antes=$(sha_de "$O")
wts=$(wts_de "$C")
printf 'sujo\n' >> "$C/LEIA.txt"
saida=$(assumir "$C" "$P.1")
confere arvore-suja 1 "$?"
contem arvore-suja "mudança não commitada" "$saida"
sem_rastro arvore-suja "$C" "$O" "$antes" "$wts"

# ---- outra-frente: a pasta registrada em outra frente com tarefa aberta ----
caso outra Ana ana@exemplo.test
frentes "$C" frente "$P" 2 --nome Ana > /dev/null
antes=$(sha_de "$O")
wts=$(wts_de "$C")
saida=$(assumir "$C" "$P.1")
confere outra-frente 1 "$?"
contem outra-frente "git worktree add" "$saida"
contem outra-frente "$P.2" "$saida"
confere outra-frente "$antes" "$(sha_de "$O")"
confere outra-frente "$wts" "$(wts_de "$C")"
confere outra-frente "frente: $P.2" "$(frentes "$C" frente | grep '^frente:')"
confere outra-frente "desenv" "$(branch_de "$C")"
confere outra-frente "" "$(vazio_tmp)"

# ---- pasta-ocupada-manda-terminar, no projeto: a pasta com outra frente aberta manda terminar a dela ----
caso pasta-ocupada Ana ana@exemplo.test
frentes "$C" frente "$P" 2 --nome Ana > /dev/null
antes=$(sha_de "$O")
wts=$(wts_de "$C")
saida=$(assumir "$C" "$P.1")
confere pasta-ocupada-manda-terminar 1 "$?"
contem pasta-ocupada-manda-terminar "Termine a $P.2; para tocar as duas ao mesmo tempo, use outra pasta: git worktree add <pasta> -b frente/$P.1 origin/desenv" "$saida"
confere pasta-ocupada-manda-terminar "$antes" "$(sha_de "$O")"
confere pasta-ocupada-manda-terminar "$wts" "$(wts_de "$C")"
confere pasta-ocupada-manda-terminar "frente: $P.2" "$(frentes "$C" frente | grep '^frente:')"
confere pasta-ocupada-manda-terminar "desenv" "$(branch_de "$C")"
confere pasta-ocupada-manda-terminar "" "$(vazio_tmp)"
# ---- pasta-ocupada-manda-terminar, com o ambiente à parte: o prumo/caminhos marca o ambiente sem levar este plano, que segue no git do código (assim o assumir não chama o servidor) ----
caso ocupada-aparte Ana ana@exemplo.test
git clone -q --bare "$C" "$T/amb-ocupada" 2> /dev/null
git --git-dir="$T/amb-ocupada" read-tree HEAD
mkdir -p "$T/amb-ocupada/prumo"
printf 'docs/plans/_.md\n' > "$T/amb-ocupada/prumo/caminhos"
git -C "$C" config --local prumo.ambiente "$T/amb-ocupada"
frentes "$C" frente "$P" 2 --nome Ana > /dev/null
antes=$(sha_de "$O")
wts=$(wts_de "$C")
saida=$(assumir "$C" "$P.1")
confere pasta-ocupada-manda-terminar 1 "$?"
contem pasta-ocupada-manda-terminar "Termine a $P.2; para tocar as duas ao mesmo tempo, faça outra cópia do projeto: git clone e, nela, npx @bsdesenv/prumo, opção \"Usar o ambiente da equipe\"." "$saida"
nao_contem pasta-ocupada-manda-terminar "git worktree add" "$saida"
confere pasta-ocupada-manda-terminar "$antes" "$(sha_de "$O")"
confere pasta-ocupada-manda-terminar "$wts" "$(wts_de "$C")"
confere pasta-ocupada-manda-terminar "desenv" "$(branch_de "$C")"
confere pasta-ocupada-manda-terminar "" "$(vazio_tmp)"

# ---- fundacao-aberta ----
caso fundacao Ana ana@exemplo.test
abre_fundacao() { trocar_linha "$1/$PLANO" "### T-001 — Contrato [concluida]" "### T-001 — Contrato [pendente]"; }
mudar_origin "$O" "reabre a fundação" abre_fundacao
antes=$(sha_de "$O")
wts=$(wts_de "$C")
saida=$(assumir "$C" "$P.1")
confere fundacao-aberta 1 "$?"
contem fundacao-aberta "frente 0" "$saida"
sem_rastro fundacao-aberta "$C" "$O" "$antes" "$wts"

# ---- plano-ignorado: o plano só existe na pasta de trabalho, ignorado pelo git ----
caso ignorado Ana ana@exemplo.test
P2=051226-8-so-local
sed "s/pedido-de-teste/so-local/" "$C/$PLANO" > "$C/docs/plans/$P2.md"
printf 'docs/plans/%s.md\n' "$P2" >> "$C/.git/info/exclude"
antes=$(sha_de "$O")
wts=$(wts_de "$C")
saida=$(assumir "$C" "$P2.1")
confere plano-ignorado 1 "$?"
contem plano-ignorado "versionada" "$saida"
sem_rastro plano-ignorado "$C" "$O" "$antes" "$wts"
# A pasta do plano ignorada: o plano está em origin, os prompts não.
caso ignorado2 Ana ana@exemplo.test
apaga_prompts() {
  git -C "$1" rm -q -r "$PASTA"
  printf '%s/\n' "$PASTA" >> "$1/.gitignore"
}
mudar_origin "$O" "tira os prompts do git" apaga_prompts
# Sem a manutenção em segundo plano deste pull, que correria contra o `worktree add` do assumir abaixo.
git -C "$C" -c maintenance.auto=false pull -q origin desenv 2> /dev/null
antes=$(sha_de "$O")
wts=$(wts_de "$C")
saida=$(assumir "$C" "$P.1")
confere plano-ignorado 1 "$?"
contem plano-ignorado "versionada" "$saida"
sem_rastro plano-ignorado "$C" "$O" "$antes" "$wts"

# ---- assume-prompt-salvo-velho: o plano mudou depois de gerado; o prompt entregue é o gerado na hora ----
caso velho Ana ana@exemplo.test
envelhece() { trocar_linha "$1/$PLANO" "### T-002 — Criar [pendente]" "### T-002 — Criar o pedido [pendente]"; }
mudar_origin "$O" "muda o título sem regerar" envelhece
antes=$(sha_de "$O")
saida=$(assumir "$C" "$P.1")
confere assume-prompt-salvo-velho 0 "$?"
contem assume-prompt-salvo-velho "etapa 2 · Criar o pedido" "$saida"
nao_contem assume-prompt-salvo-velho "prompt velho" "$saida"
# O commit leva só o plano e o README: os prompts regerados não entram nele.
confere assume-prompt-salvo-velho "$PLANO
$PASTA/README.md" "$(git -C "$O" diff --name-only "$antes" "$(sha_de "$O")")"
nao_contem assume-prompt-salvo-velho "etapa 2 · Criar o pedido" "$(git -C "$O" show "refs/heads/desenv:$PASTA/frente-1/prompt.md")"
confere assume-prompt-salvo-velho "" "$(vazio_tmp)"

# ---- assume-linha-antiga: a linha `Prompts conferidos:` de um plano antigo não pesa, com o hash que for ----
caso antiga Ana ana@exemplo.test
linha_antiga() { printf 'Prompts conferidos: 01/12/2026 · 0000000000000000000000000000000000000000 · antiga\n' >> "$1/$PLANO"; }
mudar_origin "$O" "a linha de um plano antigo" linha_antiga
saida=$(assumir "$C" "$P.1")
confere assume-linha-antiga 0 "$?"
contem assume-linha-antiga "# Prompt da frente $P.1" "$saida"
contem assume-linha-antiga "Prompts conferidos: 01/12/2026" "$(git -C "$O" show "refs/heads/desenv:$PLANO")"

# ---- sem-remoto ----
rm -rf "$T/sem-remoto"
mkdir -p "$T/sem-remoto/spec/_fontes" "$T/sem-remoto/docs/plans"
cp "$SCRIPTS/frentes.sh" "$SCRIPTS/verificar-plano.sh" "$T/sem-remoto/spec/_fontes/"
cp -R "$SCRIPTS/frentes" "$T/sem-remoto/spec/_fontes/frentes"
git init -q "$T/sem-remoto"
git -C "$T/sem-remoto" symbolic-ref HEAD refs/heads/desenv
configurar "$T/sem-remoto" Ana ana@exemplo.test
plano_md > "$T/sem-remoto/$PLANO"
git -C "$T/sem-remoto" add -A
git -C "$T/sem-remoto" commit -q -m "plano"
wts=$(wts_de "$T/sem-remoto")
saida=$(assumir "$T/sem-remoto" "$P.1")
confere sem-remoto 1 "$?"
contem sem-remoto "remoto origin" "$saida"
[ -f "$T/sem-remoto/.git/prumo-frente" ] && falha sem-remoto "gravou o registro" || ok
confere sem-remoto "$wts" "$(wts_de "$T/sem-remoto")"
confere sem-remoto "desenv" "$(branch_de "$T/sem-remoto")"
confere sem-remoto "" "$(vazio_tmp)"

# ---- hook-recusa: o hook do checkout principal recusa o commit do assumir ----
caso hookno Ana ana@exemplo.test
mkdir -p "$T/hk-no"
cat > "$T/hk-no/pre-commit" <<'EOF'
#!/bin/sh
echo "hook-do-teste: commit recusado" >&2
exit 1
EOF
chmod +x "$T/hk-no/pre-commit"
git -C "$C" config core.hooksPath "$T/hk-no"
antes=$(sha_de "$O")
wts=$(wts_de "$C")
saida=$(assumir "$C" "$P.1")
confere hook-recusa 1 "$?"
contem hook-recusa "commit recusado" "$saida"
sem_rastro hook-recusa "$C" "$O" "$antes" "$wts"

# ---- branch-frente-ocupado: o branch frente, e o frente/<frente> noutro worktree ----
caso ocupado Ana ana@exemplo.test
git -C "$C" branch frente
antes=$(sha_de "$O")
wts=$(wts_de "$C")
saida=$(assumir "$C" "$P.1")
confere branch-frente-ocupado 1 "$?"
contem branch-frente-ocupado "branch chamado frente" "$saida"
sem_rastro branch-frente-ocupado "$C" "$O" "$antes" "$wts"
caso ocupado2 Ana ana@exemplo.test
git -C "$C" worktree add -q "$T/ocupado2-outro" -b "frente/$P.1" origin/desenv 2> /dev/null
antes=$(sha_de "$O")
wts=$(wts_de "$C")
saida=$(assumir "$C" "$P.1")
confere branch-frente-ocupado 1 "$?"
contem branch-frente-ocupado "ocupado2-outro" "$saida"
sem_rastro branch-frente-ocupado "$C" "$O" "$antes" "$wts"

# ---- plano-por-link: o plano commitado é um link para fora: o assumir não grava por ele ----
caso porlink Ana ana@exemplo.test
plano_md > "$T/plano-de-fora.md"
vira_link() {
  rm "$1/$PLANO"
  ln -s "$T/plano-de-fora.md" "$1/$PLANO"
}
mudar_origin "$O" "o plano vira link" vira_link
git -C "$C" pull -q
antes=$(sha_de "$O")
wts=$(wts_de "$C")
saida=$(assumir "$C" "$P.1")
confere plano-por-link 1 "$?"
contem plano-por-link "assumir: $PLANO é um link, e o assumir não grava através de link" "$saida"
confere plano-por-link "$(plano_md)" "$(cat "$T/plano-de-fora.md")"
sem_rastro plano-por-link "$C" "$O" "$antes" "$wts"

# ---- comunicar-por-link: o plano da pasta vira link para fora: o comunicar não grava por ele ----
caso comlink Ana ana@exemplo.test
assumir "$C" "$P.1" > /dev/null
mv "$C/$PLANO" "$T/plano-do-recado.md"
ln -s "$T/plano-do-recado.md" "$C/$PLANO"
antes=$(cksum < "$T/plano-do-recado.md")
saida=$(frentes "$C" comunicar todas "recado")
confere comunicar-por-link 1 "$?"
contem comunicar-por-link "comunicar: $PLANO é um link, e o comunicar não grava através de link" "$saida"
confere comunicar-por-link "$antes" "$(cksum < "$T/plano-do-recado.md")"

# ---- readme-da-pessoa: o README do plano, sem a linha do gerador, é da pessoa: o assumir não passa por cima ----
caso dapessoa Ana ana@exemplo.test
readme_da_pessoa() { printf '# minhas notas\n' > "$1/$PASTA/README.md"; }
mudar_origin "$O" "o README é da pessoa" readme_da_pessoa
git -C "$C" pull -q
antes=$(sha_de "$O")
wts=$(wts_de "$C")
saida=$(assumir "$C" "$P.1")
confere readme-da-pessoa 1 "$?"
contem readme-da-pessoa "$PASTA/README.md: é seu (não tem a linha do gerador). Mude o nome dele e rode de novo." "$saida"
confere readme-da-pessoa "# minhas notas" "$(git -C "$O" show "refs/heads/desenv:$PASTA/README.md")"
sem_rastro readme-da-pessoa "$C" "$O" "$antes" "$wts"

# ---- integracao-main: não envia, manda gravar o nome por PR ----
caso main Ana ana@exemplo.test
git -C "$O" branch main desenv
mkdir -p "$C/spec"
printf '## Commit e release\n\nintegracao: main\n' > "$C/spec/convencoes.md"
antes=$(git -C "$O" rev-parse refs/heads/main)
wts=$(wts_de "$C")
saida=$(assumir "$C" "$P.1")
confere integracao-main 1 "$?"
contem integracao-main "PR" "$saida"
confere integracao-main "$antes" "$(git -C "$O" rev-parse refs/heads/main)"
confere integracao-main "$(git -C "$O" rev-parse refs/heads/desenv)" "$antes"
[ -f "$C/.git/prumo-frente" ] && falha integracao-main "gravou o registro" || ok
confere integracao-main "$wts" "$(wts_de "$C")"
confere integracao-main "" "$(vazio_tmp)"

# ---- integracao-neutra: `-`, linha sem valor e outra linha valem desenv (a main existe e não é usada) ----
for v in traco vazio outra; do
  caso "integ-$v" Ana ana@exemplo.test
  git -C "$O" branch main desenv
  mkdir -p "$C/spec"
  case $v in
    traco) printf '## Commit e release\n\nintegracao: -\n' ;;
    vazio) printf '## Commit e release\n\nintegracao:\n' ;;
    outra) printf '## Commit e release\n\nci: verde\n' ;;
  esac > "$C/spec/convencoes.md"
  antes=$(sha_de "$O")
  antes_main=$(git -C "$O" rev-parse refs/heads/main)
  saida=$(assumir "$C" "$P.1")
  confere "integracao-neutra-$v" 0 "$?"
  contem "integracao-neutra-$v" "# Prompt da frente $P.1" "$saida"
  confere "integracao-neutra-$v" 1 "$(git -C "$O" rev-list --count "$antes..$(sha_de "$O")")"
  confere "integracao-neutra-$v" "$antes_main" "$(git -C "$O" rev-parse refs/heads/main)"
done

# ---- hook-em-pasta-ignorada: os hooks do checkout principal valem no worktree temporário ----
caso hookpasta Ana ana@exemplo.test
mkdir -p "$C/hooks-locais"
printf 'hooks-locais/\n' >> "$C/.git/info/exclude"
cat > "$C/hooks-locais/pre-commit" <<EOF
#!/bin/sh
pwd -P > "$T/marca-hook"
exit 0
EOF
chmod +x "$C/hooks-locais/pre-commit"
git -C "$C" config core.hooksPath hooks-locais
saida=$(assumir "$C" "$P.1")
confere hook-em-pasta-ignorada 0 "$?"
[ -f "$T/marca-hook" ] && ok || falha hook-em-pasta-ignorada "o hook não deixou a marca"
marca=$(cat "$T/marca-hook" 2> /dev/null)
case $marca in
  "$T/tmp/"*) ok ;;
  *) falha hook-em-pasta-ignorada "o hook devia rodar no worktree temporário, rodou em [$marca]" ;;
esac
contem hook-em-pasta-ignorada "dev_1: Ana" "$(git -C "$O" show "refs/heads/desenv:$PLANO")"
confere hook-em-pasta-ignorada "" "$(vazio_tmp)"

# ---- sem-manutencao-em-segundo-plano: nem o fetch nem o commit do assumir disparam a manutenção do git ----
# Ela correria contra o `worktree add` seguinte. A corrida não se repete à vontade: o que se confere é o
# rastro do git, que mostra o disparo em qualquer versão. O origin não faz a dele, que sairia no mesmo rastro.
caso manut Ana ana@exemplo.test
git -C "$O" config receive.autogc false
saida=$(cd "$C" && GIT_TRACE="$T/rastro" sh spec/_fontes/frentes.sh assumir "$P.1" 2>&1)
confere sem-manutencao-em-segundo-plano 0 "$?"
rastro=$(sed -n 's/.*trace: //p' "$T/rastro")
# O rastro tem de trazer os dois comandos: vazio, ele não provaria nada.
contem sem-manutencao-em-segundo-plano "built-in: git fetch " "$rastro"
contem sem-manutencao-em-segundo-plano "built-in: git commit " "$rastro"
confere sem-manutencao-em-segundo-plano "" "$(printf '%s\n' "$rastro" | grep -E 'maintenance run|gc --auto')"

# ---- corrida: o push do outro entra entre a leitura e o push; só um nome fica ----
caso corrida Bia bia@exemplo.test
clone_de "$O" "$T/corrida-ana" Ana ana@exemplo.test
ana_pega() {
  trocar_linha "$T/corrida-ana/$PLANO" "devs: 2" "devs: 2
dev_$1: Ana"
  git -C "$T/corrida-ana" commit -q -a -m "docs(plans): Ana assume a frente $P.$1"
  # O preparo tem de ter valido: sem a linha no commit da Ana, ninguém disputa e a Bia leva a frente.
  contem corrida-preparo "dev_$1: Ana" "$(git -C "$T/corrida-ana" show "HEAD:$PLANO")"
}
mkdir -p "$T/hk-corrida"
cat > "$T/hk-corrida/pre-commit" <<EOF
#!/bin/sh
# O assumir já leu o remoto: o outro dev envia agora, uma vez só.
if [ ! -f "$T/corrida-feito" ]; then
  : > "$T/corrida-feito"
  unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_PREFIX GIT_COMMON_DIR
  git -C "$T/corrida-ana" push -q origin HEAD:refs/heads/desenv
fi
echo x >> "$T/corrida-passou"
exit 0
EOF
chmod +x "$T/hk-corrida/pre-commit"
git -C "$C" config core.hooksPath "$T/hk-corrida"
ana_pega 1
wts=$(wts_de "$C")
saida=$(assumir "$C" "$P.1")
cod=$?
confere corrida 1 "$cod"
contem corrida "está com Ana" "$saida"
confere corrida 1 "$(git -C "$O" show "refs/heads/desenv:$PLANO" | grep -c '^dev_1:')"
confere corrida "dev_1: Ana" "$(git -C "$O" show "refs/heads/desenv:$PLANO" | grep '^dev_1:')"
confere corrida 1 "$(wc -l < "$T/corrida-passou" | tr -d ' ')"
[ -f "$C/.git/prumo-frente" ] && falha corrida "gravou o registro" || ok
confere corrida "$wts" "$(wts_de "$C")"
confere corrida "desenv" "$(branch_de "$C")"
confere corrida "" "$(vazio_tmp)"

# ---- corrida-outra-frente: o push do outro é de outra frente; o assumir tenta de novo e passa ----
caso corrida2 Bia bia@exemplo.test
clone_de "$O" "$T/corrida-ana" Ana ana@exemplo.test
rm -f "$T/corrida-feito" "$T/corrida-passou"
git -C "$C" config core.hooksPath "$T/hk-corrida"
ana_pega 2
saida=$(assumir "$C" "$P.1")
cod=$?
confere corrida-outra-frente 0 "$cod"
plano_final=$(git -C "$O" show "refs/heads/desenv:$PLANO")
contem corrida-outra-frente "dev_1: Bia" "$plano_final"
contem corrida-outra-frente "dev_2: Ana" "$plano_final"
confere corrida-outra-frente 2 "$(wc -l < "$T/corrida-passou" | tr -d ' ')"
confere corrida-outra-frente "frente/$P.1" "$(branch_de "$C")"
confere corrida-outra-frente "" "$(vazio_tmp)"

# ---- corrida-na-trava-da-ref: o origin recusa o envio na trava da ref e o assumir tenta de novo ----
# É o que o origin diz quando dois envios chegam no mesmo instante: a trava da ref está tomada. O hook do
# origin toma a trava no primeiro envio e a solta logo depois.
caso trava Ana ana@exemplo.test
cat > "$O/hooks/pre-receive" <<EOF
#!/bin/sh
if [ ! -f "$T/trava-feita" ]; then
  : > "$T/trava-feita"
  : > "$O/refs/heads/desenv.lock"
  (sleep 0.3; rm -f "$O/refs/heads/desenv.lock") > /dev/null 2>&1 &
fi
exit 0
EOF
chmod +x "$O/hooks/pre-receive"
saida=$(assumir "$C" "$P.1")
confere corrida-na-trava-da-ref 0 "$?"
[ -f "$T/trava-feita" ] && ok || falha corrida-na-trava-da-ref "o hook não tomou a trava"
contem corrida-na-trava-da-ref "dev_1: Ana" "$(git -C "$O" show "refs/heads/desenv:$PLANO")"
confere corrida-na-trava-da-ref "frente/$P.1" "$(branch_de "$C")"
confere corrida-na-trava-da-ref "" "$(vazio_tmp)"

# ---- trava-presa: a trava da ref não solta; a terceira recusa mostra a causa e não diz que o origin mudou ----
caso presa Ana ana@exemplo.test
: > "$O/refs/heads/desenv.lock"
saida=$(assumir "$C" "$P.1")
confere trava-presa 1 "$?"
contem trava-presa "o origin não gravou origin/desenv nas três tentativas" "$saida"
contem trava-presa "cannot lock ref" "$saida"
nao_contem trava-presa "mudou nas três tentativas" "$saida"
confere trava-presa "" "$(vazio_tmp)"

# ---- recusa-por-versao: a mesma recusa nas palavras de cada git; só a de branch protegido não se repete ----
# O git do teste recusa o primeiro envio com o texto da vez e passa todo o resto ao git de verdade. Com
# $T/chega, o envio chega ao origin antes da recusa: o GitHub às vezes responde assim.
GIT_DE_VERDADE=$(command -v git)
mkdir -p "$T/git-recusa"
cat > "$T/git-recusa/git" <<EOF
#!/bin/sh
for a in "\$@"; do
  if [ "\$a" = push ]; then
    echo x >> "$T/envios"
    if [ "\$(wc -l < "$T/envios")" -eq 1 ]; then
      [ ! -f "$T/chega" ] || "$GIT_DE_VERDADE" "\$@" > /dev/null 2>&1
      cat "$T/recusa.txt"
      exit 1
    fi
  fi
done
exec "$GIT_DE_VERDADE" "\$@"
EOF
chmod +x "$T/git-recusa/git"
# recusa <rótulo> <esperado> <motivo entre parênteses> [linha do remote]
recusa() {
  caso recusa Ana ana@exemplo.test
  rm -f "$T/envios"
  antes=$(sha_de "$O")
  printf '%s\n!\tHEAD:refs/heads/desenv\t[remote rejected] (%s)\n' "${4-}" "$3" > "$T/recusa.txt"
  saida=$(cd "$C" && PATH="$T/git-recusa:$PATH" sh spec/_fontes/frentes.sh assumir "$P.1" 2>&1)
  cod=$?
  confere "recusa-por-versao ($1)" "$2" "saída $cod; envios $(wc -l < "$T/envios" | tr -d ' '); commits $(git -C "$O" rev-list --count "$antes..refs/heads/desenv"); em $(branch_de "$C")"
  confere "recusa-por-versao ($1)" "" "$(vazio_tmp)"
}
TRAVA="remote: error: cannot lock ref 'refs/heads/desenv':"
DE_NOVO="saída 0; envios 2; commits 1; em frente/$P.1"
recusa "git 2.43" "$DE_NOVO" "failed to update ref" "$TRAVA is at 1a but expected 2b"
recusa "git 2.56, o valor mudou" "$DE_NOVO" "incorrect old value provided" "$TRAVA is at 1a but expected 2b"
recusa "git 2.56, a trava tomada" "$DE_NOVO" "reference already exists" "$TRAVA Unable to create 'desenv.lock': File exists."
recusa "GitHub" "$DE_NOVO" "cannot lock ref 'refs/heads/desenv': is at 1a but expected 2b"
: > "$T/chega"
recusa "GitHub, com o commit já gravado" "saída 0; envios 1; commits 1; em frente/$P.1" "cannot lock ref 'refs/heads/desenv': is at 1a but expected 2b"
rm -f "$T/chega"
recusa "branch protegido" "saída 1; envios 1; commits 0; em desenv" "protected branch hook declined" "remote: error: GH006: Protected branch update failed"
contem recusa-por-versao "o envio para origin/desenv falhou (branch protegido?" "$saida"

# ---- sigterm-sem-worktree: o SIGTERM no meio do commit não deixa worktree nem envia ----
caso sigterm Ana ana@exemplo.test
mkdir -p "$T/hk-sinal"
cat > "$T/hk-sinal/pre-commit" <<EOF
#!/bin/sh
: > "$T/sinal-pronto"
i=0
while [ ! -f "$T/sinal-libera" ] && [ "\$i" -lt 300 ]; do
  sleep 0.1
  i=\$((i + 1))
done
exit 0
EOF
chmod +x "$T/hk-sinal/pre-commit"
git -C "$C" config core.hooksPath "$T/hk-sinal"
antes=$(sha_de "$O")
wts=$(wts_de "$C")
(cd "$C" && exec sh spec/_fontes/frentes.sh assumir "$P.1" > "$T/sinal.out" 2>&1) &
pid=$!
i=0
while [ ! -f "$T/sinal-pronto" ] && [ "$i" -lt 300 ]; do
  sleep 0.1
  i=$((i + 1))
done
[ -f "$T/sinal-pronto" ] && ok || falha sigterm-sem-worktree "o assumir não chegou ao commit"
# No meio do commit existe o worktree temporário: é aqui que o sinal tem de pegar.
confere sigterm-sem-worktree 2 "$(wts_de "$C" | wc -l | tr -d ' ')"
kill -TERM "$pid" 2> /dev/null
: > "$T/sinal-libera"
wait "$pid" 2> /dev/null
cod=$?
confere sigterm-sem-worktree 1 "$cod"
sem_rastro sigterm-sem-worktree "$C" "$O" "$antes" "$wts"
confere sigterm-sem-worktree "$wts" "$(wts_de "$C")"

# ---- duas-frentes: a mesma pessoa, dois worktrees, dois registros ----
caso duas Ana ana@exemplo.test
assumir "$C" "$P.1" > /dev/null
git -C "$C" worktree add -q --detach "$T/duas-wt2" origin/desenv 2> /dev/null
saida=$(assumir "$T/duas-wt2" "$P.2")
confere duas-frentes 0 "$?"
contem duas-frentes "# Prompt da frente $P.2" "$saida"
contem duas-frentes "frente: $P.1" "$(frentes "$C" frente)"
contem duas-frentes "frente: $P.2" "$(frentes "$T/duas-wt2" frente)"
nao_contem duas-frentes "frente: $P.2" "$(frentes "$C" frente)"
nao_contem duas-frentes "frente: $P.1" "$(frentes "$T/duas-wt2" frente)"
confere duas-frentes "frente/$P.1" "$(branch_de "$C")"
confere duas-frentes "frente/$P.2" "$(branch_de "$T/duas-wt2")"
plano_final=$(git -C "$O" show "refs/heads/desenv:$PLANO")
contem duas-frentes "dev_1: Ana" "$plano_final"
contem duas-frentes "dev_2: Ana" "$plano_final"
confere duas-frentes "" "$(vazio_tmp)"
# ---- duas-frentes-passa-no-validador ----
mkdir -p "$T/duas-val/docs/plans"
printf '%s\n' "$plano_final" > "$T/duas-val/$PLANO"
saida=$(cd "$T/duas-val" && sh "$SCRIPTS/verificar-plano.sh" "$PLANO" 2>&1)
confere duas-frentes-passa-no-validador 0 "$?"

# ---- alvo-numero e alvo-ambiguo ----
caso numero Ana ana@exemplo.test
saida=$(assumir "$C" 1)
confere alvo-numero 0 "$?"
contem alvo-numero "# Prompt da frente $P.1" "$saida"
confere alvo-numero "frente/$P.1" "$(branch_de "$C")"
caso ambiguo Ana ana@exemplo.test
segundo_plano() {
  sed -e 's/T-00/T-10/g' -e 's/pedido-de-teste/outro-pedido/' -e 's#src/#lib/#' "$1/$PLANO" > "$1/docs/plans/051226-8-outro-pedido.md"
}
mudar_origin "$O" "um segundo plano aberto" segundo_plano
antes=$(sha_de "$O")
saida=$(assumir "$C" 1)
confere alvo-ambiguo 2 "$?"
contem alvo-ambiguo "$P.1" "$saida"
contem alvo-ambiguo "051226-8-outro-pedido.1" "$saida"
confere alvo-ambiguo "$antes" "$(sha_de "$O")"
saida=$(assumir "$C" 7)
confere alvo-ambiguo 2 "$?"

# ---- scripts-fora-do-git: origin não tem os scripts; o worktree recebe os do checkout ----
semear "$T/semente2" "$T/base2.git" 1
# clone_sem_scripts <origin> <dir> <user.name> <user.email>: o clone de um projeto que não versiona os
# scripts: eles estão só na pasta de trabalho, cópia do kit instalado.
clone_sem_scripts() {
  clone_de "$1" "$2" "$3" "$4"
  mkdir -p "$2/spec/_fontes"
  cp "$SCRIPTS/frentes.sh" "$SCRIPTS/verificar-plano.sh" "$2/spec/_fontes/"
  cp -R "$SCRIPTS/frentes" "$2/spec/_fontes/frentes"
  rm -f "$2"/spec/_fontes/frentes/*.test.sh
}
clone_sem_scripts "$T/base2.git" "$T/foradogit" Ana ana@exemplo.test
saida=$(assumir "$T/foradogit" "$P.1")
confere scripts-fora-do-git 0 "$?"
contem scripts-fora-do-git "# Prompt da frente $P.1" "$saida"
contem scripts-fora-do-git "dev_1: Ana" "$(git -C "$T/base2.git" show "refs/heads/desenv:$PLANO")"
confere scripts-fora-do-git "" "$(vazio_tmp)"

# ---- tmpdir-por-link: o TMPDIR é um link (no macOS /var é /private/var): os caminhos físicos batem ----
caso tmplink Ana ana@exemplo.test
ln -s "$T/tmp" "$T/tmp-link"
saida=$(
  TMPDIR=$T/tmp-link
  export TMPDIR
  assumir "$C" "$P.1"
)
confere tmpdir-por-link 0 "$?"
contem tmpdir-por-link "# Prompt da frente $P.1" "$saida"
contem tmpdir-por-link "dev_1: Ana" "$(git -C "$O" show "refs/heads/desenv:$PLANO")"
confere tmpdir-por-link "frente/$P.1" "$(branch_de "$C")"
confere tmpdir-por-link "" "$(vazio_tmp)"
rm -f "$T/tmp-link"

# A base3 é nova: nenhum caso anterior assumiu nela (na base2, a Ana já é dona da frente 1).
semear "$T/semente3" "$T/base3.git" 1
# O molde do prompt: a linha que o teste troca, no prompts.sh de quem a recebe.
LINHA_MOLDE='- Dúvida que o plano não responde: pergunte ao dev, não escolha por conta própria.'
molde_novo() { trocar_linha "$1/spec/_fontes/frentes/prompts.sh" "$LINHA_MOLDE" "$LINHA_MOLDE Molde novo."; }
emenda() {
  trocar_linha "$1/$PLANO" "objetivo: Criar o pedido." "objetivo: Criar e gravar o pedido."
  trocar_linha "$1/$PLANO" "objetivo: O relatório do pedido." "objetivo: O relatório novo do pedido."
}

# ---- emenda-no-meio: os dois já assumiram; uma emenda muda o plano sem regerar os prompts; os dois repetem e saem 0 ----
caso emenda Ana ana@exemplo.test
assumir "$C" "$P.1" > /dev/null
clone_de "$O" "$T/emenda-bia" Bia bia@exemplo.test
assumir "$T/emenda-bia" "$P.2" > /dev/null
mudar_origin "$O" "emenda os objetivos, sem regerar os prompts" emenda
antes=$(sha_de "$O")
saida=$(assumir "$C" "$P.1")
confere emenda-no-meio 0 "$?"
contem emenda-no-meio "Criar e gravar o pedido." "$saida"
saida=$(assumir "$T/emenda-bia" "$P.2")
confere emenda-no-meio 0 "$?"
contem emenda-no-meio "O relatório novo do pedido." "$saida"
confere emenda-no-meio "$antes" "$(sha_de "$O")"
confere emenda-no-meio "" "$(vazio_tmp)"

# ---- molde-trocado: o kit atualizado troca o molde; quem já assumiu repete e recebe o prompt novo ----
caso molde Ana ana@exemplo.test
assumir "$C" "$P.1" > /dev/null
clone_de "$O" "$T/molde-bia" Bia bia@exemplo.test
assumir "$T/molde-bia" "$P.2" > /dev/null
mudar_origin "$O" "o kit troca o molde do prompt" molde_novo
antes=$(sha_de "$O")
saida=$(assumir "$C" "$P.1")
confere molde-trocado 0 "$?"
contem molde-trocado "Molde novo." "$saida"
saida=$(assumir "$T/molde-bia" "$P.2")
confere molde-trocado 0 "$?"
contem molde-trocado "Molde novo." "$saida"
confere molde-trocado "$antes" "$(sha_de "$O")"
confere molde-trocado "" "$(vazio_tmp)"

# ---- molde-local: o kit só na pasta de trabalho, atualizado: o prompt sai com o molde dessa pasta ----
clone_sem_scripts "$T/base2.git" "$T/molde-local" Ana ana@exemplo.test
molde_novo "$T/molde-local"
saida=$(assumir "$T/molde-local" "$P.1")
confere molde-local 0 "$?"
contem molde-local "Molde novo." "$saida"
confere molde-local "" "$(vazio_tmp)"

# ---- assumem-juntos: os dois assumem AO MESMO TEMPO, com a emenda no plano e o kit de cada um diferente ----
# Ana tem o kit do base, Bia o kit com o molde novo. Os prompts salvos estão velhos para as duas. Nenhum
# commit leva prompt: só o plano e o README, os mesmos dois arquivos nos dois commits, e a rodada de
# repetição do assumir (o `[rejected]`) refaz o commit de quem perdeu, sem conflito.
O=$T/juntos-origin.git
rm -rf "$O"
cp -R "$T/base3.git" "$O"
mudar_origin "$O" "emenda os objetivos, sem regerar os prompts" emenda
clone_sem_scripts "$O" "$T/juntos-ana" Ana ana@exemplo.test
clone_sem_scripts "$O" "$T/juntos-bia" Bia bia@exemplo.test
molde_novo "$T/juntos-bia"
antes=$(sha_de "$O")
(cd "$T/juntos-ana" && exec sh spec/_fontes/frentes.sh assumir "$P.1" > "$T/juntos-ana.out" 2>&1) &
pa=$!
(cd "$T/juntos-bia" && exec sh spec/_fontes/frentes.sh assumir "$P.2" > "$T/juntos-bia.out" 2>&1) &
pb=$!
wait "$pa"
confere assumem-juntos 0 "$?"
wait "$pb"
confere assumem-juntos 0 "$?"
depois=$(sha_de "$O")
confere assumem-juntos 2 "$(git -C "$O" rev-list --count "$antes..$depois")"
confere assumem-juntos "$PLANO
$PASTA/README.md" "$(git -C "$O" diff --name-only "$antes" "$depois")"
plano_final=$(git -C "$O" show "refs/heads/desenv:$PLANO")
contem assumem-juntos "dev_1: Ana" "$plano_final"
contem assumem-juntos "dev_2: Bia" "$plano_final"
contem assumem-juntos "Criar e gravar o pedido." "$(cat "$T/juntos-ana.out")"
nao_contem assumem-juntos "Molde novo." "$(cat "$T/juntos-ana.out")"
contem assumem-juntos "O relatório novo do pedido." "$(cat "$T/juntos-bia.out")"
contem assumem-juntos "Molde novo." "$(cat "$T/juntos-bia.out")"
confere assumem-juntos "frente/$P.1" "$(branch_de "$T/juntos-ana")"
confere assumem-juntos "frente/$P.2" "$(branch_de "$T/juntos-bia")"
confere assumem-juntos "" "$(vazio_tmp)"
rm -f "$T/juntos-ana.out" "$T/juntos-bia.out"

printf '%d caso(s): %d passaram, %d falharam\n' "$((passou + falhou))" "$passou" "$falhou"
[ "$falhou" -eq 0 ] && exit 0
printf '%s' "$falhas"
exit 1
