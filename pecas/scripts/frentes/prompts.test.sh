#!/bin/sh
# Harness do gerador de prompts (prompts.sh, pelo frentes.sh prompts e prompt).
#
# Cada caso monta um repositório descartável numa pasta mktemp, com os scripts copiados para
# spec/_fontes/ (como num projeto instalado) e um plano de teste com devs 2. Nomes fictícios, nada
# de rede. O README da pasta do plano sai do readme.sh (os casos dele estão no readme.test.sh); aqui
# se confere o que o prompts.sh faz com ele: gravar junto e conferir. No fim, os textos do plano no
# ambiente à parte, com o commit-msg das peças do kit.
#
# Uso: sh pecas/scripts/frentes/prompts.test.sh

set -u
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
SCRIPTS=$(CDPATH= cd -- "$DIR/.." && pwd -P)

T=$(mktemp -d "${TMPDIR:-/tmp}/prumo-prompts-test.XXXXXX") || exit 1
T=$(CDPATH= cd -- "$T" && pwd -P)
trap 'rm -rf "$T"' EXIT
trap 'exit 1' HUP INT TERM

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
confere() {
  if [ "$2" = "$3" ]; then ok; else falha "$1" "esperado [$2], obtido [$3]"; fi
}
contem() {
  case $3 in *"$2"*) ok ;; *) falha "$1" "faltou [$2] em [$3]" ;; esac
}
nao_contem() {
  case $3 in *"$2"*) falha "$1" "não devia ter [$2] em [$3]" ;; *) ok ;; esac
}

# Plano de teste, com devs 2. Variáveis de quem chama: ST2 (status da T-002), D1 (dev_1),
# ORI2 (1 = a frente 2 tem a orientação completa, 0 = falta o objetivo:), OBJ1 (objetivo da frente 1).
# As tarefas estão no bloco fora da ordem do grafo, para provar que a ordem é a do grafo:
#   T-001 f0 etapa 1; T-002 f1 etapa 2; T-004 f1 etapa 3 (depende da T-002);
#   T-008 e T-007 f2 etapa 2; T-003 f2 etapa 3 (depende da T-001 e da T-002).
ST2=pendente
D1=""
ORI2=1
OBJ1='Criar pedidos, com & e \ e {frente} que ficam como estão.'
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
limite: 4
devs: 2
EOF
  [ -n "$D1" ] && printf 'dev_1: %s\n' "$D1"
  cat <<EOF
justificativa: teste de frentes
parada: etapa vermelha para a fila
motivo_serial: a fundação congela o contrato antes das frentes

### T-001 — Contrato [pendente]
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

### T-004 — Quarta [pendente]
- refs: AC-002
- depende: T-002
- escreve: src/pedidos/quarta.ts
- possui: -
- le: ContratoPedido
- contexto: -
- prova: a quarta existe
- verifica: npm test -- t-004
- executor: mecanico
- frente: 1

### T-002 — Criar [$ST2]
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

### T-008 — Oitava [pendente]
- refs: AC-003
- depende: T-001
- escreve: src/relatorio/oitava.ts
- possui: -
- le: ContratoPedido
- contexto: -
- prova: a oitava existe
- verifica: npm test -- t-008
- executor: mecanico
- frente: 2

### T-007 — Sétima [pendente]
- refs: AC-003
- depende: T-001
- escreve: src/relatorio/setima.ts
- possui: -
- le: ContratoPedido
- contexto: -
- prova: a sétima existe
- verifica: npm test -- t-007
- executor: mecanico
- frente: 2

### T-003 — Relatório [pendente]
- refs: AC-003
- depende: T-001, T-002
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
objetivo: $OBJ1
da fundação: O contrato do pedido, em src/types/pedido.ts.
cuidado: -

### Frente 2
EOF
  [ "$ORI2" -eq 1 ] && printf 'objetivo: O relatório do pedido.\n'
  cat <<'EOF'
da fundação: O mesmo contrato.
cuidado: Não mexa em src/pedidos.
  Segunda linha do cuidado.

## Comunicados

### Frente 0

## Execução

### Frente 0
EOF
}

plano_um_dev_md() {
  cat <<'EOF'
# Feature: Um dev só

> status: aprovado

## Histórias

#### AC-001 — Coisa

## Grafo de execução

```plano
limite: 2
devs: 1
justificativa: teste
parada: etapa vermelha para a fila
motivo_serial: uma tarefa só

### T-001 — Coisa [pendente]
- refs: AC-001
- depende: -
- escreve: src/coisa.ts
- possui: -
- le: -
- contexto: -
- prova: a coisa existe
- verifica: npm test
- executor: mecanico
```
EOF
}

novo_repo() {
  rm -rf "$1"
  mkdir -p "$1/spec/_fontes" "$1/docs/plans"
  cp "$SCRIPTS/frentes.sh" "$SCRIPTS/verificar-plano.sh" "$1/spec/_fontes/"
  cp -R "$SCRIPTS/frentes" "$1/spec/_fontes/frentes"
  rm -f "$1"/spec/_fontes/frentes/*.test.sh
  git init -q "$1"
  git -C "$1" config user.name "Ana"
  git -C "$1" config user.email "dev@exemplo.test"
  git -C "$1" config commit.gpgsign false
}
commitar() {
  git -C "$1" add -A
  git -C "$1" commit -q -m "$2"
}
frentes() {
  fd=$1
  shift
  (cd "$fd" && sh spec/_fontes/frentes.sh "$@" 2>&1)
}
# repo_com_plano <dir>: repositório novo com o plano P commitado.
repo_com_plano() {
  novo_repo "$1"
  plano_md > "$1/docs/plans/$P.md"
  commitar "$1" "plano"
}
# trocar <arquivo> <de> <para>: troca a primeira ocorrência literal de uma linha inteira, sem sed -i.
trocar() {
  awk -v de="$2" -v para="$3" '$0 == de { print para; next } { print }' "$1" > "$1.novo" && mv "$1.novo" "$1"
}

P=051226-9-pedido-de-teste
F=spec/_fontes/frentes.sh
PASTA=docs/plans/$P

# Plano base e os dois prompts gerados.
R=$T/base
repo_com_plano "$R"
saida=$(frentes "$R" prompts "$P")
cod=$?

# ---- prompt-na-pasta-do-plano: os dois prompts nos caminhos novos e nada em prompts/ ----
confere prompt-na-pasta-do-plano 0 "$cod"
confere prompt-na-pasta-do-plano "$PASTA/frente-1/prompt.md
$PASTA/frente-2/prompt.md" "$saida"
[ -f "$R/$PASTA/frente-1/prompt.md" ] && ok || falha prompt-na-pasta-do-plano "falta frente-1/prompt.md"
[ -f "$R/$PASTA/frente-2/prompt.md" ] && ok || falha prompt-na-pasta-do-plano "falta frente-2/prompt.md"
[ -e "$R/prompts" ] && falha prompt-na-pasta-do-plano "nasceu prompts/" || ok
[ -e "$R/$PASTA/frente-0" ] && falha prompt-na-pasta-do-plano "nasceu frente-0" || ok
confere prompt-na-pasta-do-plano "" "$(frentes "$R" prompts --conferir "$P")"

P1="$R/$PASTA/frente-1/prompt.md"
P2="$R/$PASTA/frente-2/prompt.md"

# ---- molde-byte-a-byte: a frente 1, o molde do item 13 com a linha do id primeiro ----
cat > "$T/esperado-1.md" <<'EOF'
> id 051226-9-pedido-de-teste.1 · plano [051226-9-pedido-de-teste.md](../../051226-9-pedido-de-teste.md) · tarefas T-002, T-004 · gerado por `spec/_fontes/frentes.sh prompts 051226-9-pedido-de-teste`: não edite

# Prompt da frente 051226-9-pedido-de-teste.1

Você executa só a frente 1 de 2 do plano `docs/plans/051226-9-pedido-de-teste.md`. O plano é a fonte; isto é o recorte dele.

## Objetivo
Criar pedidos, com & e \ e {frente} que ficam como estão.

## O que a fundação entregou
O contrato do pedido, em src/types/pedido.ts.

## Cuidado
-

## Antes da primeira edição
1. Rode sempre `sh spec/_fontes/frentes.sh assumir 051226-9-pedido-de-teste.1` (pode repetir: ele confere o dono em origin). Recusado, pare e diga ao dev o motivo.
2. Trabalhe no branch `frente/051226-9-pedido-de-teste.1`.
3. Do plano, leia só `## Contratos`, os blocos das suas tarefas com o `contexto` de cada uma, os `#### AC-` listados nos `refs` delas e as decisões `D` que o `contexto` citar. Nunca o plano inteiro.
4. Depois do `git fetch`, a próxima é a primeira de "Suas tarefas" que não está `[concluida]` e cujas dependências estão concluídas na `origin/desenv` ou no seu branch.

## Suas tarefas, na ordem
### T-002 · etapa 2 · Criar
- critérios: AC-002
- depende de: T-001 (fundação)
- escreve: src/pedidos/criar.ts

### T-004 · etapa 3 · Quarta
- critérios: AC-002
- depende de: T-002 (sua)
- escreve: src/pedidos/quarta.ts

## Regras
- O `escreve` é previsão. Mude também o arquivo de fora dele que o AC ou o teste pedir, e diga no retorno. Não toque no arquivo de outra frente, no de tarefa que roda ao mesmo tempo, nem no de trava; o commit recusa arquivo de outra frente. AC, contrato e decisão do plano não mudam na execução. Nos compartilhados (-) escreva só na sua própria entrada, e, no plano, só no status das suas tarefas e na sua subseção `### Frente 1`.
- Um commit por tarefa, com o `T-NNN` na mensagem, só com a `prova` e o `verifica` dela verdes. A marca `[concluida]` e a sua linha na `## Execução` vão nesse mesmo commit, nunca num commit à parte. O rodapé `Plano:` e `Frente:` o hook do commit-msg grava: não o digite.
- Achou algo que toca arquivo, contrato ou regra de outra frente, bloqueie ou não: comunicar, com `sh spec/_fontes/frentes.sh comunicar <frente|todas> "<achado com arquivo:linha, ou comando e saída>"` (o comando grava o `@<commit-base>` antes do texto, e o `arquivo:linha` vale nesse commit). Se o subcomando sair com o uso (ainda não existe), grave à mão no formato que o `Cuidado` traz, com o `@` da base, `git rev-parse --short "$(git merge-base HEAD origin/desenv)"` depois de `git fetch origin desenv`. Não conserte o arquivo dela.
- No começo de cada etapa: `git fetch`, `git rebase --autostash` na `origin/desenv` e `sh spec/_fontes/frentes.sh comunicados`. Se o subcomando sair com o uso (ainda não existe), leia só a seção `## Comunicados` do plano, como está em `origin/desenv`.
- No fim de cada etapa e logo depois de cada comunicado: `git fetch`, `git rebase --autostash` na `origin/desenv`, portão do projeto verde e `git push origin HEAD:desenv`, nunca `--force`. Conflito no rebase: quem integra junta as duas mudanças e roda a suíte. Se elas se contradizem, ou o arquivo é da outra frente, registre em `## Comunicados` e siga com outra tarefa.
- Dependência da fundação que ainda não está em `origin/desenv`: não faça a tarefa, siga nas que não dependem dela e diga ao dev o que espera.
- Merge na `main`, tag, publicação e mudança no que `## Contratos`, um `AC-` ou uma decisão `D` fixam são do dono: pare e pergunte.
- Dúvida que o plano não responde: pergunte ao dev, não escolha por conta própria.

## Pronto quando
Suas tarefas estão `[concluida]`, `sh spec/_fontes/verificar-plano.sh docs/plans/051226-9-pedido-de-teste.md` sai 0, o portão do projeto está verde, o trabalho está em `origin/desenv` e a sua subseção de `## Execução` diz o que foi feito e o que ficou.
EOF
if cmp -s "$T/esperado-1.md" "$P1"; then
  ok
else
  falha molde-byte-a-byte "o prompt da frente 1 difere do molde: $(diff "$T/esperado-1.md" "$P1" | head -6)"
fi

# ---- linha-do-id-prompt: a primeira linha é a do item 15, uma só ----
confere linha-do-id-prompt "> id $P.1 · plano [$P.md](../../$P.md) · tarefas T-002, T-004 · gerado por \`$F prompts $P\`: não edite" "$(head -1 "$P1")"
# A frente 2: as tarefas na ordem do grafo (etapa, depois id), e não a do bloco (T-008, T-007, T-003).
confere linha-do-id-prompt "> id $P.2 · plano [$P.md](../../$P.md) · tarefas T-007, T-008, T-003 · gerado por \`$F prompts $P\`: não edite" "$(head -1 "$P2")"

# ---- linha-do-id-link-resolve: o link, aplicado à pasta do arquivo, dá um arquivo que existe ----
link=$(head -1 "$P1" | sed 's/^.*\](\([^)]*\)).*$/\1/')
confere linha-do-id-link-resolve "../../$P.md" "$link"
[ -f "$R/$PASTA/frente-1/$link" ] && ok || falha linha-do-id-link-resolve "o link $link não resolve a partir de frente-1/"

# ---- linha-do-id-tarefas: a lista na ordem do grafo, igual depois de mudar status e dev_<n> ----
antes1=$(head -1 "$P1")
antes2=$(head -1 "$P2")
ST2=concluida
D1=Beltrano
plano_md > "$R/docs/plans/$P.md"
frentes "$R" prompts "$P" > /dev/null
confere linha-do-id-tarefas "$antes1" "$(head -1 "$P1")"
confere linha-do-id-tarefas "$antes2" "$(head -1 "$P2")"

# ---- gera-igual: os dois arquivos iguais nas duas rodadas, mesmo com status e dev_<n> mudados ----
H1=$(git -C "$R" hash-object "$P1")
H2=$(git -C "$R" hash-object "$P2")
# Rodada 1 (plano original, em outro repositório) contra a rodada 2 (status e dev_1 mudados).
R2=$T/base2
repo_com_plano "$R2"
frentes "$R2" prompts "$P" > /dev/null
confere gera-igual "$H1" "$(git -C "$R2" hash-object "$R2/$PASTA/frente-1/prompt.md")"
confere gera-igual "$H2" "$(git -C "$R2" hash-object "$R2/$PASTA/frente-2/prompt.md")"
# E rodar de novo sobre o mesmo plano não muda um byte.
frentes "$R2" prompts "$P" > /dev/null
confere gera-igual "$H1" "$(git -C "$R2" hash-object "$R2/$PASTA/frente-1/prompt.md")"
ST2=pendente
D1=""

# ---- tarefa-em-um-so: cada T- das frentes 1 e 2 em um prompt só, com os quatro campos ----
c1=$(cat "$P1")
c2=$(cat "$P2")
for t in T-002 T-004; do
  contem tarefa-em-um-so "### $t · etapa" "$c1"
  nao_contem tarefa-em-um-so "### $t · etapa" "$c2"
done
for t in T-007 T-008 T-003; do
  contem tarefa-em-um-so "### $t · etapa" "$c2"
  nao_contem tarefa-em-um-so "### $t · etapa" "$c1"
done
nao_contem tarefa-em-um-so "### T-001" "$c1"
nao_contem tarefa-em-um-so "### T-001" "$c2"
contem tarefa-em-um-so "### T-003 · etapa 3 · Relatório
- critérios: AC-003
- depende de: T-001 (fundação), T-002 (frente 1)
- escreve: src/relatorio/relatorio.ts" "$c2"
contem tarefa-em-um-so "### T-004 · etapa 3 · Quarta
- critérios: AC-002
- depende de: T-002 (sua)
- escreve: src/pedidos/quarta.ts" "$c1"
# Os prompts não trazem status nem nome de dev.
nao_contem tarefa-em-um-so "[pendente]" "$c1"
nao_contem tarefa-em-um-so "Criar [" "$c1"
nao_contem tarefa-em-um-so "Beltrano" "$c1"

# O campo de várias linhas (o cuidado da frente 2) entra inteiro, com o recuo da segunda linha.
contem molde-multilinha "## Cuidado
Não mexa em src/pedidos.
  Segunda linha do cuidado.

## Antes" "$c2"

# ---- molde-rodape: o hook grava o rodapé, e o prompt não manda digitá-lo ----
contem molde-rodape 'O rodapé `Plano:` e `Frente:` o hook do commit-msg grava: não o digite.' "$c1"
confere molde-rodape 0 "$(printf '%s\n' "$c1" | grep -c '^Plano:\|^Frente:')"

# ---- sem-orientacao: sai 1 com a frente e o campo, e nada se grava ----
R=$T/sem-ori
novo_repo "$R"
ORI2=0
plano_md > "$R/docs/plans/$P.md"
ORI2=1
commitar "$R" "plano"
saida=$(frentes "$R" prompts "$P")
cod=$?
confere sem-orientacao 1 "$cod"
contem sem-orientacao "frente $P.2" "$saida"
contem sem-orientacao "objetivo:" "$saida"
[ -e "$R/$PASTA" ] && falha sem-orientacao "gravou a pasta do plano com a orientação faltando" || ok

# Falta de da fundação: ou de cuidado: (vazio) também sai 1 com a frente e o campo, e nada se grava.
for campo in "da fundação" cuidado; do
  R=$T/sem-ori-$$-campo
  repo_com_plano "$R"
  trocar "$R/docs/plans/$P.md" "$campo: O mesmo contrato." "$campo:"
  trocar "$R/docs/plans/$P.md" "$campo: Não mexa em src/pedidos." "$campo:"
  trocar "$R/docs/plans/$P.md" "  Segunda linha do cuidado." ""
  saida=$(frentes "$R" prompts "$P")
  cod=$?
  confere sem-orientacao 1 "$cod"
  contem sem-orientacao "frente $P.2: falta $campo:" "$saida"
  [ -e "$R/$PASTA" ] && falha sem-orientacao "gravou a pasta com $campo faltando" || ok
done

# ---- um-dev: devs 1 não grava nada ----
R=$T/um-dev
novo_repo "$R"
plano_um_dev_md > "$R/docs/plans/051226-8-um-dev-so.md"
commitar "$R" "plano"
saida=$(frentes "$R" prompts 051226-8-um-dev-so)
cod=$?
confere um-dev 0 "$cod"
confere um-dev "um dev só: sem prompt" "$saida"
confere um-dev "051226-8-um-dev-so.md" "$(ls "$R/docs/plans")"

# ---- um-dev-sobra: de duas frentes para um dev só, o --conferir reprova os prompts e o README que sobraram e o
# prompts os apaga ----
R=$T/um-dev-sobra
repo_com_plano "$R"
frentes "$R" prompts "$P" > /dev/null
commitar "$R" "prompts"
trocar "$R/docs/plans/$P.md" "devs: 2" "devs: 1"
saida=$(frentes "$R" prompts --conferir "$P")
cod=$?
confere um-dev-sobra 1 "$cod"
confere um-dev-sobra "prompt órfão: $PASTA/frente-1/prompt.md. Rode: $F prompts $P
prompt órfão: $PASTA/frente-2/prompt.md. Rode: $F prompts $P
README órfão: $PASTA/README.md. Rode: $F prompts $P" "$saida"
saida=$(frentes "$R" prompts "$P")
cod=$?
confere um-dev-sobra 0 "$cod"
confere um-dev-sobra "prompts: prompt órfão apagado: $PASTA/frente-1/prompt.md
prompts: prompt órfão apagado: $PASTA/frente-2/prompt.md
prompts: README órfão apagado: $PASTA/README.md
um dev só: sem prompt" "$saida"
[ -e "$R/$PASTA" ] && falha um-dev-sobra "a pasta do plano, vazia, ficou" || ok
confere um-dev-sobra "um dev só: sem prompt" "$(frentes "$R" prompts --conferir "$P")"

# ---- um-dev-readme-fica: o README que o git ainda não guarda como está fica, e a tela diz; o da pessoa, sem a marca,
# fica sem aviso ----
fica="prompts: o $PASTA/README.md fica: o git ainda não guarda o que está nele. Commite ou salve no ambiente e rode de novo, ou apague-o."
for caso in editado sem-commit; do
  R=$T/um-dev-$caso
  repo_com_plano "$R"
  frentes "$R" prompts "$P" > /dev/null
  if [ "$caso" = editado ]; then
    commitar "$R" "prompts"
    printf 'anotação\n' >> "$R/$PASTA/README.md"
  fi
  trocar "$R/docs/plans/$P.md" "devs: 2" "devs: 1"
  nao_contem "um-dev-readme-$caso" "README órfão" "$(frentes "$R" prompts --conferir "$P")"
  contem "um-dev-readme-$caso" "$fica" "$(frentes "$R" prompts "$P")"
  [ -f "$R/$PASTA/README.md" ] && ok || falha "um-dev-readme-$caso" "o README saiu"
done
R=$T/um-dev-da-pessoa
repo_com_plano "$R"
mkdir -p "$R/$PASTA"
printf '# Minhas notas\n' > "$R/$PASTA/README.md"
commitar "$R" "notas"
trocar "$R/docs/plans/$P.md" "devs: 2" "devs: 1"
confere um-dev-da-pessoa "um dev só: sem prompt" "$(frentes "$R" prompts "$P")"
[ -f "$R/$PASTA/README.md" ] && ok || falha um-dev-da-pessoa "o README da pessoa saiu"

# ---- um-dev-da-pessoa-fica: o que o git não guarda igual, e o link, ficam, com o motivo, e o --conferir passa ----
nao_guarda="o git ainda não guarda o que está nele. Commite ou salve no ambiente e rode de novo, ou apague-o."
e_link="é um link, ou está numa pasta que é link. Confira e apague à mão, se for o caso."
R=$T/um-dev-fica
FORA=$T/um-dev-fora
mkdir -p "$FORA/sete"
printf 'de fora\n' > "$FORA/sete/prompt.md"
printf 'de fora\n' > "$FORA/oito.md"
repo_com_plano "$R"
frentes "$R" prompts "$P" > /dev/null
commitar "$R" "prompts"
printf 'minha nota\n' >> "$R/$PASTA/frente-1/prompt.md"
# a pasta da frente 2, commitada e igual, vira link para fora: o git a guarda, e mesmo assim fica
mv "$R/$PASTA/frente-2" "$FORA/dois"
ln -s "$FORA/dois" "$R/$PASTA/frente-2"
ln -s "$FORA/sete" "$R/$PASTA/frente-7"
mkdir -p "$R/$PASTA/frente-8" "$R/$PASTA/frente-9"
ln -s "$FORA/oito.md" "$R/$PASTA/frente-8/prompt.md"
printf 'escrito à mão\n' > "$R/$PASTA/frente-9/prompt.md"
trocar "$R/docs/plans/$P.md" "devs: 2" "devs: 1"
saida=$(frentes "$R" prompts "$P")
confere um-dev-fica 0 "$?"
contem um-dev-fica "prompts: o $PASTA/frente-1/prompt.md fica: $nao_guarda" "$saida"
contem um-dev-fica "prompts: o $PASTA/frente-9/prompt.md fica: $nao_guarda" "$saida"
for n in 2 7 8; do
  contem um-dev-fica "prompts: o $PASTA/frente-$n/prompt.md fica: $e_link" "$saida"
done
contem um-dev-fica "prompts: README órfão apagado: $PASTA/README.md" "$saida"
contem um-dev-fica "minha nota" "$(cat "$R/$PASTA/frente-1/prompt.md" 2>&1)"
confere um-dev-fica "escrito à mão" "$(cat "$R/$PASTA/frente-9/prompt.md" 2>&1)"
for f in dois/prompt.md sete/prompt.md oito.md; do
  [ -f "$FORA/$f" ] && ok || falha um-dev-fica "apagou pelo link: $f"
done
saida=$(frentes "$R" prompts --conferir "$P")
confere um-dev-fica-conferir 0 "$?"
nao_contem um-dev-fica-conferir "órfão" "$saida"

# ---- gravar-por-link: com um link no arquivo, na pasta da frente ou na pasta do plano, o prompts diz qual é, não grava
# nenhum texto e o de fora fica como estava ----
for caso in arquivo:frente-2/prompt.md readme:README.md pasta-da-frente:frente-2 pasta-do-plano:; do
  nome=gravar-por-link-${caso%%:*}
  R=$T/$nome
  FORA=$T/$nome-fora
  no=${caso#*:}
  link=$PASTA${no:+/$no}
  repo_com_plano "$R"
  mkdir -p "$FORA" "$(dirname -- "$R/$link")"
  case $no in
    *.md) alvo=$FORA/arquivo.md && printf 'de fora\n' > "$alvo" ;;
    *) alvo=$FORA/pasta && mkdir -p "$alvo" && printf 'de fora\n' > "$alvo/prompt.md" ;;
  esac
  ln -s "$alvo" "$R/$link"
  antes=$(find "$FORA" -type f -exec cksum {} + | sort)
  saida=$(frentes "$R" prompts "$P")
  confere "$nome" 1 "$?"
  confere "$nome" "prompts: $link é um link, e o prompts não grava através de link (nada foi gravado). Tire o link e rode de novo: $F prompts $P" "$saida"
  confere "$nome" "$antes" "$(find "$FORA" -type f -exec cksum {} + | sort)"
  [ -e "$R/$PASTA/frente-1/prompt.md" ] && falha "$nome" "gravou o prompt 1" || ok
done

# ---- nao-troca: o prompts só troca o que ele gravou e ninguém editou, ou o que o git guarda ----
recusa="prompts: não gravei nada, para não passar por cima do que você escreveu:"
salve="tem mudança que o git ainda não guarda. Salve (commit, ou npx @bsdesenv/prumo ambiente salvar) ou mude o nome dele, e rode de novo."
seu="é seu (não tem a linha do gerador). Mude o nome dele e rode de novo."
orienta() { sed "s/^da fundação: .*contrato.*/da fundação: $1 contrato./" "$R/docs/plans/$P.md" > "$T/p.md" && cat "$T/p.md" > "$R/docs/plans/$P.md"; }
R=$T/nao-troca
repo_com_plano "$R"
frentes "$R" prompts "$P" > /dev/null
orienta Segundo
frentes "$R" prompts "$P" > /dev/null
confere nao-troca-duas-vezes 0 "$?"
contem nao-troca-duas-vezes "Segundo contrato" "$(cat "$R/$PASTA/frente-2/prompt.md")"
printf 'minha nota\n' >> "$R/$PASTA/frente-1/prompt.md"
orienta Terceiro
saida=$(frentes "$R" prompts "$P")
confere nao-troca-nota 1 "$?"
confere nao-troca-nota "$recusa
  $PASTA/frente-1/prompt.md: $salve" "$saida"
contem nao-troca-nota "minha nota" "$(cat "$R/$PASTA/frente-1/prompt.md")"
contem nao-troca-nota-nada-gravado "Segundo contrato" "$(cat "$R/$PASTA/frente-2/prompt.md")"
trocar "$R/docs/plans/$P.md" "devs: 2" "devs: 1"
frentes "$R" prompts "$P" > /dev/null
trocar "$R/docs/plans/$P.md" "devs: 1" "devs: 2"
saida=$(frentes "$R" prompts "$P")
confere nao-troca-volta 1 "$?"
contem nao-troca-volta "minha nota" "$(cat "$R/$PASTA/frente-1/prompt.md")"
commitar "$R" "a nota"
frentes "$R" prompts "$P" > /dev/null
confere nao-troca-salvo 0 "$?"
nao_contem nao-troca-salvo "minha nota" "$(cat "$R/$PASTA/frente-1/prompt.md")"
commitar "$R" "gerado"
orienta Quarto
frentes "$R" prompts "$P" > /dev/null
rm -f "$R/.git/prumo-textos"
orienta Quinto
saida=$(frentes "$R" prompts "$P")
confere nao-troca-sem-registro 1 "$?"
contem nao-troca-sem-registro "$PASTA/frente-2/prompt.md: $salve" "$saida"
commitar "$R" "salvo"
frentes "$R" prompts "$P" > /dev/null
confere nao-troca-sem-registro-salvo 0 "$?"
R=$T/nao-troca-readme
repo_com_plano "$R"
mkdir -p "$R/$PASTA"
printf '# minhas notas\n' > "$R/$PASTA/README.md"
for passo in sem-commit commitado; do
  [ "$passo" = commitado ] && commitar "$R" "notas"
  saida=$(frentes "$R" prompts "$P")
  confere "nao-troca-readme-$passo" 1 "$?"
  confere "nao-troca-readme-$passo" "$recusa
  $PASTA/README.md: $seu" "$saida"
  confere "nao-troca-readme-$passo" "# minhas notas" "$(cat "$R/$PASTA/README.md")"
  [ -e "$R/$PASTA/frente-1/prompt.md" ] && falha "nao-troca-readme-$passo" "gravou o prompt 1" || ok
  saida=$(frentes "$R" prompts --conferir "$P")
  contem "nao-troca-readme-$passo" "prompts: o $PASTA/README.md é seu (não tem a linha do gerador): a divisão está sem README gerado." "$saida"
  nao_contem "nao-troca-readme-$passo" "README velho" "$saida"
done

# ---- plano-renomeado: o plano muda de nome com a pasta, tudo commitado: o README, com o id antigo, segue do gerador ----
R=$T/renomeado
repo_com_plano "$R"
frentes "$R" prompts "$P" > /dev/null
commitar "$R" "prompts"
outro=051226-9-pedido-renomeado
git -C "$R" mv "$PASTA" "docs/plans/$outro"
git -C "$R" mv "docs/plans/$P.md" "docs/plans/$outro.md"
commitar "$R" "novo nome"
frentes "$R" prompts "$outro" > /dev/null
confere plano-renomeado 0 "$?"
contem plano-renomeado "> id $outro · " "$(head -n 1 "$R/docs/plans/$outro/README.md")"

# ---- variavel-por-acaso: PRUMO_COPIA_TEMPORARIA que não é a raiz em que o prompts roda não desliga a proteção ----
R=$T/por-acaso
repo_com_plano "$R"
frentes "$R" prompts "$P" > /dev/null
commitar "$R" "prompts"
printf 'minha nota\n' >> "$R/$PASTA/frente-1/prompt.md"
saida=$(PRUMO_COPIA_TEMPORARIA=1; export PRUMO_COPIA_TEMPORARIA; frentes "$R" prompts "$P")
confere variavel-por-acaso 1 "$?"
contem variavel-por-acaso "minha nota" "$(cat "$R/$PASTA/frente-1/prompt.md")"

# ---- texto-com-crlf: o git guarda o texto com CRLF e o autocrlf está ligado: não há o que salvar ----
R=$T/crlf
repo_com_plano "$R"
frentes "$R" prompts "$P" > /dev/null
for n in 1 2; do
  awk '{ printf "%s\r\n", $0 }' "$R/$PASTA/frente-$n/prompt.md" > "$T/crlf.md" && cat "$T/crlf.md" > "$R/$PASTA/frente-$n/prompt.md"
done
commitar "$R" "prompts com CRLF"
git -C "$R" config core.autocrlf true
confere texto-com-crlf-limpo "" "$(git -C "$R" status --porcelain)"
orienta Sexto
frentes "$R" prompts "$P" > /dev/null
confere texto-com-crlf 0 "$?"
contem texto-com-crlf "Sexto contrato" "$(cat "$R/$PASTA/frente-2/prompt.md")"

# ---- prompt-por-id, prompt-por-tarefa ----
R=$T/base
confere prompt-por-id "$(cat "$R/$PASTA/frente-1/prompt.md")" "$(frentes "$R" prompt "$P.1")"
confere prompt-por-id "$(cat "$R/$PASTA/frente-2/prompt.md")" "$(frentes "$R" prompt 2)"
confere prompt-por-id "$(cat "$R/$PASTA/frente-1/prompt.md")" "$(frentes "$R" prompt 1)"
confere prompt-por-tarefa "$(cat "$R/$PASTA/frente-2/prompt.md")" "$(frentes "$R" prompt T-003)"
confere prompt-por-tarefa "$(cat "$R/$PASTA/frente-1/prompt.md")" "$(frentes "$R" prompt T-004)"
frentes "$R" prompt T-001 > /dev/null
confere prompt-por-tarefa 2 "$?"
frentes "$R" prompt T-999 > /dev/null
confere prompt-por-tarefa 2 "$?"
frentes "$R" prompt "$P.9" > /dev/null
confere prompt-por-id 2 "$?"
frentes "$R" prompt "$P.0" > /dev/null
confere prompt-por-id 2 "$?"
frentes "$R" prompt 051226-0-nao-existe.1 > /dev/null
confere prompt-por-id 2 "$?"
frentes "$R" prompt 7 > /dev/null
confere prompt-por-id 2 "$?"
frentes "$R" prompt > /dev/null
confere prompt-por-id 2 "$?"

# ---- prompt-ambiguo: <n> em mais de um plano aberto lista os ids e sai 2 ----
R=$T/ambiguo
novo_repo "$R"
plano_md > "$R/docs/plans/$P.md"
plano_md > "$R/docs/plans/051226-9-outro-pedido.md"
commitar "$R" "dois planos"
saida=$(frentes "$R" prompt 1)
cod=$?
confere prompt-ambiguo 2 "$cod"
contem prompt-ambiguo "$P.1" "$saida"
contem prompt-ambiguo "051226-9-outro-pedido.1" "$saida"
# Com o id completo, não há ambiguidade (o arquivo só falta).
saida=$(frentes "$R" prompt "$P.1")
cod=$?
confere prompt-ambiguo 1 "$cod"
contem prompt-ambiguo "prompt falta: $PASTA/frente-1/prompt.md" "$saida"

# ---- conferir-falta, conferir-velho, conferir-orfao, conferir-orfao-na-pasta ----
R=$T/conferir
repo_com_plano "$R"
frentes "$R" prompts "$P" > /dev/null
frentes "$R" prompts --conferir "$P" > /dev/null
confere conferir-em-dia 0 "$?"
rm -f "$R/$PASTA/frente-2/prompt.md"
saida=$(frentes "$R" prompts --conferir "$P")
cod=$?
confere conferir-falta 1 "$cod"
confere conferir-falta "prompt falta: $PASTA/frente-2/prompt.md. Rode: $F prompts $P" "$saida"
frentes "$R" prompts "$P" > /dev/null
trocar "$R/docs/plans/$P.md" "da fundação: O mesmo contrato." "da fundação: Outro contrato."
saida=$(frentes "$R" prompts --conferir "$P")
cod=$?
confere conferir-velho 1 "$cod"
confere conferir-velho "prompt velho: $PASTA/frente-2/prompt.md. Rode: $F prompts $P" "$saida"
frentes "$R" prompts "$P" > /dev/null
mkdir -p "$R/$PASTA/frente-3"
printf 'sobrou\n' > "$R/$PASTA/frente-3/prompt.md"
saida=$(frentes "$R" prompts --conferir "$P")
confere conferir-orfao-nao-commitado 0 "$?"
confere conferir-orfao-nao-commitado "prompts: o $PASTA/frente-3/prompt.md fica: $nao_guarda" "$saida"
commitar "$R" "sobra"
saida=$(frentes "$R" prompts --conferir "$P")
cod=$?
confere conferir-orfao 1 "$cod"
confere conferir-orfao-na-pasta "prompt órfão: $PASTA/frente-3/prompt.md. Rode: $F prompts $P" "$saida"

# ---- orfao-apagado-guia-fica: prompts apaga o órfão e deixa o guia.md e o resto da pasta ----
printf 'guia humano\n' > "$R/$PASTA/frente-3/guia.md"
mkdir -p "$R/$PASTA/frente-4"
printf 'sobrou\n' > "$R/$PASTA/frente-4/prompt.md"
printf 'resto\n' > "$R/$PASTA/anotacao.md"
commitar "$R" "mais sobras"
saida=$(frentes "$R" prompts "$P")
cod=$?
confere orfao-apagado-guia-fica 0 "$cod"
[ -e "$R/$PASTA/frente-3/prompt.md" ] && falha orfao-apagado-guia-fica "o órfão frente-3/prompt.md ficou" || ok
[ -f "$R/$PASTA/frente-3/guia.md" ] && ok || falha orfao-apagado-guia-fica "o guia.md saiu"
[ -e "$R/$PASTA/frente-4" ] && falha orfao-apagado-guia-fica "a pasta frente-4 vazia ficou" || ok
[ -f "$R/$PASTA/anotacao.md" ] && ok || falha orfao-apagado-guia-fica "o resto da pasta saiu"
[ -f "$R/$PASTA/frente-1/prompt.md" ] && [ -f "$R/$PASTA/frente-2/prompt.md" ] && ok || falha orfao-apagado-guia-fica "os prompts válidos saíram"
confere orfao-apagado-guia-fica 0 "$(frentes "$R" prompts --conferir "$P"; echo $?)"

# Uma tarefa que muda depois de gerado também faz o prompt ficar velho (AC-936).
frentes "$R" prompts "$P" > /dev/null
trocar "$R/docs/plans/$P.md" "- escreve: src/pedidos/criar.ts" "- escreve: src/pedidos/criar.ts, src/pedidos/extra.ts"
# O escreve entra no README também: a conferência traz as duas linhas.
saida=$(frentes "$R" prompts --conferir "$P")
confere conferir-velho "prompt velho: $PASTA/frente-1/prompt.md. Rode: $F prompts $P
README velho: $PASTA/README.md. Rode: $F prompts $P" "$saida"
frentes "$R" prompts "$P" > /dev/null
confere conferir-velho 0 "$(frentes "$R" prompts --conferir "$P"; echo $?)"
trocar "$R/docs/plans/$P.md" "- escreve: src/pedidos/criar.ts, src/pedidos/extra.ts" "- escreve: src/pedidos/criar.ts"
frentes "$R" prompts "$P" > /dev/null

# ---- linha-do-id-editada-velha: editar a linha do id faz o --conferir acusar velho ----
R=$T/conferir
sed 's/gerado por/gerado à mão por/' "$R/$PASTA/frente-1/prompt.md" > "$T/editado.md"
cat "$T/editado.md" > "$R/$PASTA/frente-1/prompt.md"
saida=$(frentes "$R" prompts --conferir "$P")
cod=$?
confere linha-do-id-editada-velha 1 "$cod"
contem linha-do-id-editada-velha "prompt velho: $PASTA/frente-1/prompt.md" "$saida"

# ---- readme-gravado: o prompts grava o README junto dos prompts, sem listá-lo, e a conferência o olha ----
R=$T/readme-conf
repo_com_plano "$R"
frentes "$R" prompts "$P" > /dev/null
README_R="$R/$PASTA/README.md"
[ -f "$README_R" ] && ok || falha readme-gravado "faltou $PASTA/README.md"
confere readme-gravado "> id $P · plano [$P.md](../$P.md) · tarefas T-001, T-002, T-007, T-008, T-003, T-004 · gerado por \`$F prompts $P\`: não edite" "$(head -1 "$README_R")"
confere readme-gravado 0 "$(frentes "$R" prompts --conferir "$P"; echo $?)"
# O README apagado volta com o prompts.
rm -f "$README_R"
frentes "$R" prompts "$P" > /dev/null
[ -f "$README_R" ] && ok || falha readme-gravado "o prompts não gravou o README apagado"

# ---- conferir-readme-falta: sem o README, a conferência sai 1 com a linha ----
rm -f "$README_R"
saida=$(frentes "$R" prompts --conferir "$P")
cod=$?
confere conferir-readme-falta 1 "$cod"
confere conferir-readme-falta "README falta: $PASTA/README.md. Rode: $F prompts $P" "$saida"
frentes "$R" prompts "$P" > /dev/null

# ---- conferir-readme-velho: o README editado, ou o dev_<n> gravado sem gerar de novo, acusa velho ----
printf 'linha a mais\n' >> "$README_R"
saida=$(frentes "$R" prompts --conferir "$P")
cod=$?
confere conferir-readme-velho 1 "$cod"
confere conferir-readme-velho "README velho: $PASTA/README.md. Rode: $F prompts $P" "$saida"
# o editado e não salvo o prompts não troca: a pessoa o tira do caminho
rm -f "$README_R"
frentes "$R" prompts "$P" > /dev/null
confere conferir-readme-velho 0 "$(frentes "$R" prompts --conferir "$P"; echo $?)"
D1=Beltrano
plano_md > "$R/docs/plans/$P.md"
D1=""
saida=$(frentes "$R" prompts --conferir "$P")
cod=$?
confere conferir-readme-velho 1 "$cod"
confere conferir-readme-velho "README velho: $PASTA/README.md. Rode: $F prompts $P" "$saida"
frentes "$R" prompts "$P" > /dev/null
confere conferir-readme-velho 0 "$(frentes "$R" prompts --conferir "$P"; echo $?)"
plano_md > "$R/docs/plans/$P.md"
frentes "$R" prompts "$P" > /dev/null

# ---- linha-do-id-readme-editada-velha: editar a linha do id do README faz o --conferir acusar velho ----
sed 's/gerado por/gerado à mão por/' "$README_R" > "$T/editado-readme.md"
cat "$T/editado-readme.md" > "$README_R"
saida=$(frentes "$R" prompts --conferir "$P")
cod=$?
confere linha-do-id-readme-editada-velha 1 "$cod"
confere linha-do-id-readme-editada-velha "README velho: $PASTA/README.md. Rode: $F prompts $P" "$saida"
rm -f "$README_R"
frentes "$R" prompts "$P" > /dev/null
confere linha-do-id-readme-editada-velha 0 "$(frentes "$R" prompts --conferir "$P"; echo $?)"

# ---- prompt-nao-muda-com-dev: o dev_<n> muda o README e não muda o prompt ----
R=$T/hash-dev
repo_com_plano "$R"
frentes "$R" prompts "$P" > /dev/null
readme_antes=$(git -C "$R" hash-object "$R/$PASTA/README.md")
prompt_antes=$(git -C "$R" hash-object "$R/$PASTA/frente-1/prompt.md")
D1=Beltrano
plano_md > "$R/docs/plans/$P.md"
D1=""
frentes "$R" prompts "$P" > /dev/null
[ "$readme_antes" != "$(git -C "$R" hash-object "$R/$PASTA/README.md")" ] && ok || falha prompt-nao-muda-com-dev "o README não mudou com o dev_1"
confere prompt-nao-muda-com-dev "$prompt_antes" "$(git -C "$R" hash-object "$R/$PASTA/frente-1/prompt.md")"
confere prompt-nao-muda-com-dev 0 "$(frentes "$R" prompts --conferir "$P"; echo $?)"

# ---- validador-ignora-prompt-velho: o validador, o --donos e o --dados dão a mesma saída ----
V=spec/_fontes/verificar-plano.sh
saida_val() {
  (cd "$1" && sh "$V" "docs/plans/$P.md" 2>&1; echo "exit $?"; sh "$V" --donos "docs/plans/$P.md" 2>&1; echo "exit $?"; sh "$V" --dados "docs/plans/$P.md" 2>&1; echo "exit $?")
}
R=$T/valida
repo_com_plano "$R"
frentes "$R" prompts "$P" > /dev/null
em_dia=$(saida_val "$R")
trocar "$R/$PASTA/frente-1/prompt.md" "## Objetivo" "## Objetivo velho"
rm -f "$R/$PASTA/frente-2/prompt.md"
mkdir -p "$R/$PASTA/frente-3"
printf 'sobrou\n' > "$R/$PASTA/frente-3/prompt.md"
velho=$(saida_val "$R")
confere validador-ignora-prompt-velho "$em_dia" "$velho"
case $em_dia in *"exit "*) ok ;; *) falha validador-ignora-prompt-velho "a saída do validador veio vazia" ;; esac
# Sem prompt nenhum também é igual.
rm -rf "$R/$PASTA"
confere validador-ignora-prompt-velho "$em_dia" "$(saida_val "$R")"

# ---- molde-integracao-main: main e master mandam abrir PR; só duas linhas mudam ----
gera_com_integ() {
  rm -rf "$T/integ"
  repo_com_plano "$T/integ"
  mkdir -p "$T/integ/spec"
  printf '## Commit e release\n\nintegracao: %s\n' "$1" > "$T/integ/spec/convencoes.md"
  frentes "$T/integ" prompts "$P" > /dev/null
}
gera_com_integ desenv
cp "$T/integ/$PASTA/frente-1/prompt.md" "$T/prompt-desenv.md"
for b in main master; do
  gera_com_integ "$b"
  pb=$(cat "$T/integ/$PASTA/frente-1/prompt.md")
  contem molde-integracao-main "abra um PR" "$pb"
  contem molde-integracao-main "Não envie para \`$b\`: envie o seu branch e abra um PR; o merge é do dono." "$pb"
  contem molde-integracao-main "o trabalho está num PR para \`$b\`" "$pb"
  nao_contem molde-integracao-main "git push origin HEAD:" "$pb"
  nao_contem molde-integracao-main "o trabalho está em \`origin/$b\`" "$pb"
  contem molde-integracao-main "\`git rebase --autostash\` na \`origin/$b\`" "$pb"
done
# Só duas linhas do molde mudam entre desenv e main (o nome da branch normalizado).
gera_com_integ main
cp "$T/integ/$PASTA/frente-1/prompt.md" "$T/prompt-main.md"
sed 's/desenv/main/g' "$T/prompt-desenv.md" > "$T/prompt-desenv-main.md"
dif=$(diff "$T/prompt-desenv-main.md" "$T/integ/$PASTA/frente-1/prompt.md")
confere molde-integracao-main 2 "$(printf '%s\n' "$dif" | grep -c '^<')"
confere molde-integracao-main 2 "$(printf '%s\n' "$dif" | grep -c '^>')"
# E o desenv traz o push.
contem molde-integracao-main 'git push origin HEAD:desenv' "$(cat "$T/prompt-desenv.md")"
# A mesma entrada dá o mesmo byte: master normalizado é o main.
gera_com_integ master
sed 's/master/main/g' "$T/integ/$PASTA/frente-1/prompt.md" > "$T/prompt-master-main.md"
if cmp -s "$T/prompt-master-main.md" "$T/prompt-main.md"; then ok; else falha molde-integracao-main "o master normalizado não dá o byte do main"; fi

# `-`, linha sem valor, outra linha e sem o arquivo valem desenv: o mesmo byte do prompt de desenv.
for v in "-" ""; do
  gera_com_integ "$v"
  if cmp -s "$T/prompt-desenv.md" "$T/integ/$PASTA/frente-1/prompt.md"; then ok; else falha integracao-neutra "integracao: '$v' não deu o byte do desenv"; fi
done
gera_com_integ desenv
printf '## Commit e release\n\nci: verde\n' > "$T/integ/spec/convencoes.md"
frentes "$T/integ" prompts "$P" > /dev/null
if cmp -s "$T/prompt-desenv.md" "$T/integ/$PASTA/frente-1/prompt.md"; then ok; else falha integracao-neutra "a outra linha não deu o byte do desenv"; fi
gera_com_integ desenv
rm -f "$T/integ/spec/convencoes.md"
frentes "$T/integ" prompts "$P" > /dev/null
if cmp -s "$T/prompt-desenv.md" "$T/integ/$PASTA/frente-1/prompt.md"; then ok; else falha integracao-neutra "sem o arquivo não deu o byte do desenv"; fi

# ---- plano-ignorado e conferir-plano-ignorado: o plano, ou só a pasta, fora do git ----
for ign in "docs/plans/$P.md" "docs/plans/$P/"; do
  R=$T/ignorado
  novo_repo "$R"
  printf '%s\n' "$ign" > "$R/.gitignore"
  plano_md > "$R/docs/plans/$P.md"
  git -C "$R" add -A
  git -C "$R" commit -q -m "ignora" --allow-empty
  saida=$(frentes "$R" prompts "$P")
  cod=$?
  confere plano-ignorado 1 "$cod"
  contem plano-ignorado "versionada" "$saida"
  [ -e "$R/$PASTA" ] && falha plano-ignorado "gravou a pasta com o plano ignorado ($ign)" || ok
  saida=$(frentes "$R" prompts --conferir "$P")
  cod=$?
  confere conferir-plano-ignorado 0 "$cod"
  contem conferir-plano-ignorado "plano fora do git" "$saida"
done

# ---- raiz com espaço no caminho e plano por caminho ----
R="$T/com espaco"
repo_com_plano "$R"
saida=$(frentes "$R" prompts "docs/plans/$P.md")
confere raiz-com-espaco "$PASTA/frente-1/prompt.md
$PASTA/frente-2/prompt.md" "$saida"
confere raiz-com-espaco "" "$(frentes "$R" prompts --conferir "$P")"

# ---- o plano no ambiente à parte: os textos mudam (@aparte@), e os do plano junto não (@junto@) ----
# repo_no_ambiente <dir> <integracao> <o que o ambiente guarda>: repositório com o plano P e um ambiente à
# parte que cobre o caminho dado; o git do código ignora o que o ambiente guarda.
repo_no_ambiente() {
  novo_repo "$1"
  mkdir -p "$1.ambiente/prumo"
  printf '%s\n' "$3" > "$1.ambiente/prumo/caminhos"
  git -C "$1" config prumo.ambiente "$1.ambiente"
  printf '%s\n' "$3" > "$1/.git/info/exclude"
  printf '## Commit e release\n\nintegracao: %s\n' "$2" > "$1/spec/convencoes.md"
  plano_md > "$1/docs/plans/$P.md"
  commitar "$1" "codigo"
}
# linha <arquivo> <começo>: a linha do prompt que começa por <começo>.
linha() {
  P_C=$2 awk 'index($0, ENVIRON["P_C"]) == 1' "$1"
}

# ---- aparte-ordem: a faixa, o código, a marca, o salvar e o enviar, nessa ordem, com push e com PR ----
for b in desenv main; do
  R=$T/ap-$b
  repo_no_ambiente "$R" "$b" "docs/plans/"
  frentes "$R" prompts "$P" > /dev/null
  confere aparte-ordem 0 "$?"
  confere aparte-ordem 0 "$(frentes "$R" prompts --conferir "$P"; echo $?)"
  pa="$R/$PASTA/frente-1/prompt.md"
  todo=$(cat "$pa")
  # o commit do código vem antes do fim da etapa, e a marca só depois do envio dele
  case $todo in
    *'PRUMO_TAREFA=T-NNN git commit'*'depois do envio do código.'*'- No fim de cada etapa, nesta ordem:'*) ok ;;
    *) falha aparte-ordem "$b: o commit do código não vem antes do fim da etapa" ;;
  esac
  fim=$(linha "$pa" "- No fim de cada etapa")
  if [ "$b" = main ]; then envio='git push origin HEAD:refs/heads/<assunto>'; else envio="git push origin HEAD:$b"; fi
  case $fim in
    *'frentes.sh faixa` (recusou: não envie, e diga ao dev) e `'"$envio"*'comunique o que houver antes de marcar'*'só então a marca `[concluida]`'*'ambiente salvar'*'ambiente enviar'*) ok ;;
    *) falha aparte-ordem "$b: fora de ordem: $fim" ;;
  esac
  contem aparte-ordem 'confere o dono no servidor do ambiente' "$todo"
  # retomada pelo mapa local, recado antes da marca e a nota menor só no fim da etapa
  contem aparte-ordem 'a tarefa do `.git/prumo/mapa` com sha no HEAD já foi commitada: não refaça, só envie e marque.' "$todo"
  contem aparte-ordem 'antes de marcar: com todas marcadas, o `comunicar` recusa;' "$fim"
  contem aparte-ordem 'A linha entra no fim da etapa, com a marca: antes disso, o plano por salvar impede a sua pasta de receber o que o outro enviou.' "$todo"
  contem aparte-ordem 'envia só ele.' "$todo"
  contem aparte-ordem 'comunicados`, que recebe o ambiente antes de mostrar.' "$todo"
  contem aparte-ordem 'Se disser que não foi, o recado vai com o `ambiente salvar` e o `ambiente enviar` do fim da etapa.' "$todo"
  contem aparte-ordem "se confere lendo no servidor o que ela entrega: \`git show origin/$b:<arquivo>\`, com um arquivo do \`escreve\` dela." "$(linha "$pa" "4. Depois de")"
  contem aparte-ordem 'ambiente estado` não mostra nada por enviar.' "$(linha "$pa" "Suas tarefas estão")"
  confere aparte-ordem 1 "$(linha "$pa" "Suas tarefas estão" | grep -c .)"
  for m in '@junto@' '@aparte@' '@push@' '@pr@' 'ainda não existe' 'em origin. Recusado'; do
    nao_contem aparte-ordem "$m" "$todo"
  done
  if [ "$b" = main ]; then
    contem aparte-ordem 'sem plano nem frente no nome; abra um PR, também sem eles no título;' "$fim"
    contem aparte-ordem 'Não envie para `main`: o merge é do dono.' "$fim"
    nao_contem aparte-ordem 'refs/heads/frente' "$todo"
    nao_contem aparte-ordem "refs/heads/$P" "$todo"
    nao_contem aparte-ordem 'git push origin HEAD:main' "$todo"
    nao_contem aparte-ordem 'envie o seu branch' "$todo"
  else
    contem aparte-ordem 'e não a cada commit.' "$fim"
  fi
done

# ---- aparte-sem-marca: a mensagem não leva T-NNN, Plano: nem Frente:, e a nota menor vai à frente ----
pa="$T/ap-desenv/$PASTA/frente-1/prompt.md"
todo=$(cat "$pa")
nao_contem aparte-sem-marca 'com o `T-NNN` na mensagem' "$todo"
nao_contem aparte-sem-marca '`Plano:`' "$todo"
nao_contem aparte-sem-marca '`Frente:`' "$todo"
contem aparte-sem-marca 'A mensagem não leva plano, frente nem tarefa: o commit-msg recusa.' "$todo"
contem aparte-sem-marca 'vira linha na sua subseção `### Frente 1` da `## Execução`, e não no `spec/estado.md`' "$todo"
# O commit que o prompt ensina passa no commit-msg da mensagem neutra; com o T-NNN na mensagem, não passa.
R=$T/ap-desenv
mkdir -p "$R/spec/_fontes/hooks" "$R/src/pedidos"
# Os hooks: no kit, pecas/hooks ao lado de pecas/scripts; instalado, spec/_fontes/hooks dentro da pasta dos scripts.
if [ -d "$SCRIPTS/../hooks" ]; then
  HOOKS=$SCRIPTS/../hooks
else
  HOOKS=$SCRIPTS/hooks
fi
cp "$HOOKS/commit-msg" "$HOOKS/spec-acompanha" "$R/spec/_fontes/hooks/"
chmod +x "$R/spec/_fontes/hooks/commit-msg" "$R/spec/_fontes/hooks/spec-acompanha"
printf '{"git": {"mensagem": "neutra"}}\n' > "$R/spec/_fontes/kit.json"
git -C "$R" config core.hooksPath spec/_fontes/hooks
ensinado=$(sed -n 's/.*`\(PRUMO_TAREFA=[^`]*\)`.*/\1/p' "$pa" | sed 's/T-NNN/T-002/')
de='<o que mudou, nas palavras do projeto>'
contem aparte-sem-marca "PRUMO_TAREFA=T-002 git commit -m \"$de\"" "$ensinado"
printf 'a\n' > "$R/src/pedidos/criar.ts"
git -C "$R" add src/pedidos/criar.ts
antes=${ensinado%%"$de"*}
depois=${ensinado#*"$de"}
(cd "$R" && eval "$antes"'cria o pedido'"$depois") > "$T/commit.log" 2>&1
confere aparte-sem-marca 0 "$?"
confere aparte-sem-marca "cria o pedido" "$(git -C "$R" log -1 --format=%B)"
printf 'b\n' > "$R/src/pedidos/criar.ts"
git -C "$R" add src/pedidos/criar.ts
(cd "$R" && eval "$antes"'T-002 cria o pedido'"$depois") > "$T/commit.log" 2>&1
confere aparte-sem-marca 1 "$?"
contem aparte-sem-marca 'a mensagem leva "T-002"' "$(cat "$T/commit.log")"

# ---- junto-sem-ambiente: com o plano no git do projeto, nada do ambiente à parte, mesmo havendo um ----
for b in desenv main; do
  for amb in sem so-spec; do
    R=$T/junto-$b-$amb
    if [ "$amb" = sem ]; then
      repo_com_plano "$R"
      mkdir -p "$R/spec"
      printf '## Commit e release\n\nintegracao: %s\n' "$b" > "$R/spec/convencoes.md"
    else
      repo_no_ambiente "$R" "$b" "spec/"
    fi
    frentes "$R" prompts "$P" > /dev/null
    confere junto-sem-ambiente 0 "$?"
    todo=$(cat "$R/$PASTA/frente-1/prompt.md")
    contem junto-sem-ambiente 'ele confere o dono em origin' "$todo"
    contem junto-sem-ambiente 'com o `T-NNN` na mensagem' "$todo"
    for m in ambiente PRUMO_TAREFA 'spec/estado.md' '@junto@' '@aparte@' '@push@' '@pr@'; do
      nao_contem junto-sem-ambiente "$m" "$todo"
    done
  done
done

printf '%d caso(s): %d passaram, %d falharam\n' "$((passou + falhou))" "$passou" "$falhou"
[ "$falhou" -eq 0 ] && exit 0
printf '%s' "$falhas"
exit 1
