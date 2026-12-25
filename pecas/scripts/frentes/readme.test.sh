#!/bin/sh
# Harness do README da pasta do plano (readme.sh, que o prompts.sh chama).
#
# Cada caso monta um repositório descartável numa pasta mktemp, com os scripts copiados para
# spec/_fontes/ (como num projeto instalado) e um plano de teste com devs 2. Nomes fictícios, nada
# de rede. A conferência do README pelo `prompts --conferir` é dos casos do prompts.test.sh.
#
# Uso: sh pecas/scripts/frentes/readme.test.sh

set -u
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
SCRIPTS=$(CDPATH= cd -- "$DIR/.." && pwd -P)

T=$(mktemp -d "${TMPDIR:-/tmp}/prumo-readme-test.XXXXXX") || exit 1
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

# Plano de teste, com devs 2. Variáveis de quem chama: ST2 (status da T-002), D1 e D2 (dev_1, dev_2),
# TIT2 (o título da T-002). As tarefas estão no bloco fora da ordem do grafo:
#   T-001 f0 etapa 1; T-002 f1 etapa 2; T-004 f1 etapa 3 (depende da T-002);
#   T-008 e T-007 f2 etapa 2; T-003 f2 etapa 3 (depende da T-001 e da T-002).
# O src/index.ts é compartilhado (escrito pela T-004 e pela T-008) e o arquivo do próprio plano está
# no escreve da T-001, para provar que o README o deixa de fora.
ST2=pendente
D1=""
D2=""
TIT2=Criar
P=051226-9-pedido-de-teste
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
  [ -n "$D2" ] && printf 'dev_2: %s\n' "$D2"
  cat <<EOF
compartilhados: src/index.ts
justificativa: teste de frentes
parada: etapa vermelha para a fila
motivo_serial: a fundação congela o contrato antes das frentes

### T-001 — Contrato [pendente]
- refs: AC-001
- depende: -
- escreve: src/types/pedido.ts, package.json, docs/plans/$P.md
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
- escreve: src/pedidos/quarta.ts, src/index.ts
- possui: -
- le: ContratoPedido
- contexto: -
- prova: a quarta existe
- verifica: npm test -- t-004
- executor: mecanico
- frente: 1

### T-002 — $TIT2 [$ST2]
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
- escreve: src/relatorio/oitava.ts, src/index.ts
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
objetivo: Criar pedidos.
da fundação: O contrato do pedido, em src/types/pedido.ts.
cuidado: -

### Frente 2
objetivo: O relatório do pedido.
da fundação: O mesmo contrato.
cuidado: -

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
repo_com_plano() {
  novo_repo "$1"
  plano_md > "$1/docs/plans/$P.md"
  commitar "$1" "plano"
}
# gera <dir>: grava os prompts e o README do plano no repositório, em silêncio.
gera() {
  frentes "$1" prompts "$P" > /dev/null
}

F=spec/_fontes/frentes.sh
PASTA=docs/plans/$P

# Plano base: dev_1 Beltrano, e a rodada que grava os prompts e o README.
D1=Beltrano
R=$T/base
repo_com_plano "$R"
saida=$(frentes "$R" prompts "$P")
cod=$?
RD=$R/$PASTA/README.md
confere readme-grava 0 "$cod"
[ -f "$RD" ] && ok || falha readme-grava "faltou $PASTA/README.md"
[ -f "$RD" ] || {
  printf '%s' "$falhas"
  exit 1
}
README=$(cat "$RD")

# ---- linha-do-id-readme: a primeira linha é a do item 15, com o id do plano e todas as tarefas ----
confere linha-do-id-readme "> id $P · plano [$P.md](../$P.md) · tarefas T-001, T-002, T-007, T-008, T-003, T-004 · gerado por \`$F prompts $P\`: não edite" "$(head -1 "$RD")"
confere linha-do-id-readme 1 "$(grep -c '^> id ' "$RD")"

# ---- linha-do-id-link-readme: o link, aplicado à pasta do arquivo, dá um arquivo que existe ----
link=$(head -1 "$RD" | sed 's/^.*\](\([^)]*\)).*$/\1/')
confere linha-do-id-link-readme "../$P.md" "$link"
[ -f "$R/$PASTA/$link" ] && ok || falha linha-do-id-link-readme "o link $link não resolve a partir da pasta do plano"

# ---- readme-tabela: as linhas das frentes 0 a 2, com o nome do dev e os links ----
contem readme-tabela "## As frentes

| frente | id | quem pegou | tarefas | prompt | guia |
| --- | --- | --- | --- | --- | --- |
| 0 | $P.0 | - | T-001 | - | - |
| 1 | $P.1 | Beltrano | T-002, T-004 | [prompt](frente-1/prompt.md) | [guia](frente-1/guia.md) |
| 2 | $P.2 | - | T-007, T-008, T-003 | [prompt](frente-2/prompt.md) | [guia](frente-2/guia.md) |
" "$README"
confere readme-tabela 5 "$(printf '%s\n' "$README" | grep -c '^| ')"
# O link do prompt resolve, e o do guia sai mesmo sem o arquivo existir.
[ -f "$R/$PASTA/frente-1/prompt.md" ] && ok || falha readme-tabela "o link frente-1/prompt.md não resolve"
[ -e "$R/$PASTA/frente-1/guia.md" ] && falha readme-tabela "o guia nasceu: não é gerado aqui" || ok

# ---- readme-mermaid: um subgraph por frente, cada T-NNN uma vez e uma seta por depende ----
awk '/^```mermaid$/ { f = 1; next } /^```$/ { f = 0 } f' "$RD" > "$T/mermaid.txt"
MM=$(cat "$T/mermaid.txt")
confere readme-mermaid "flowchart TD" "$(head -1 "$T/mermaid.txt")"
confere readme-mermaid 3 "$(grep -c '^  subgraph ' "$T/mermaid.txt")"
confere readme-mermaid 3 "$(grep -c '^  end$' "$T/mermaid.txt")"
contem readme-mermaid '  subgraph F0["Fundação"]
    T_001["T-001 · Contrato"]
  end
  subgraph F1["Frente 1"]
    T_002["T-002 · Criar"]
    T_004["T-004 · Quarta"]
  end
  subgraph F2["Frente 2"]
    T_007["T-007 · Sétima"]
    T_008["T-008 · Oitava"]
    T_003["T-003 · Relatório"]
  end' "$MM"
for t in T-001 T-002 T-003 T-004 T-007 T-008; do
  confere readme-mermaid 1 "$(grep -o "$t" "$T/mermaid.txt" | wc -l | tr -d ' ')"
done
# Uma seta por dependência (6 no plano), da dependência para quem depende, as de fora da frente incluídas.
confere readme-mermaid 6 "$(grep -c -- ' --> ' "$T/mermaid.txt")"
for seta in "T_001 --> T_002" "T_002 --> T_004" "T_001 --> T_007" "T_001 --> T_008" "T_001 --> T_003" "T_002 --> T_003"; do
  contem readme-mermaid "  $seta" "$MM"
done
# O nome do dev não entra no diagrama.
nao_contem readme-mermaid "Beltrano" "$MM"

# ---- readme-arquivos: agrupado por pasta, com frente e tarefa, compartilhado marcado e o plano fora ----
contem readme-arquivos "## Qual arquivo é de quem

### \`./\`

- \`package.json\` · frente 0: T-001

### \`src/\`

- \`src/index.ts\` · frente 1: T-004 · frente 2: T-008 · compartilhado

### \`src/pedidos/\`

- \`src/pedidos/criar.ts\` · frente 1: T-002
- \`src/pedidos/quarta.ts\` · frente 1: T-004

### \`src/relatorio/\`

- \`src/relatorio/oitava.ts\` · frente 2: T-008
- \`src/relatorio/relatorio.ts\` · frente 2: T-003
- \`src/relatorio/setima.ts\` · frente 2: T-007

### \`src/types/\`

- \`src/types/pedido.ts\` · frente 0: T-001

## Commits" "$README"
nao_contem readme-arquivos "docs/plans" "$(printf '%s\n' "$README" | sed -n '/^## Qual arquivo/,/^## Commits/p')"
confere readme-arquivos 1 "$(printf '%s\n' "$README" | grep -c 'compartilhado$')"

# ---- readme-git-log: um git log --grep '^Frente: <id>$' por frente de 1 a devs ----
contem readme-git-log "## Commits de uma frente

O rodapé \`Frente: <id>\` marca cada commit; este é o comando que lista os de uma frente:

- frente 1: \`git log --grep '^Frente: $P.1\$'\`
- frente 2: \`git log --grep '^Frente: $P.2\$'\`" "$README"
nao_contem readme-git-log "Frente: $P.0" "$README"
nao_contem readme-git-log "Frente: $P.3" "$README"
# O comando do README acha o commit que leva o rodapé da frente 1 e só ele.
printf 'a\n' > "$R/a.txt"
git -C "$R" add a.txt
git -C "$R" commit -q -m "T-002 uma" -m "Frente: $P.1"
printf 'b\n' > "$R/b.txt"
git -C "$R" add b.txt
git -C "$R" commit -q -m "T-007 outra" -m "Frente: $P.2"
padrao=$(printf '%s\n' "$README" | grep -- "- frente 1:" | sed "s/^.*--grep '\\([^']*\\)'.*\$/\\1/")
confere readme-git-log "^Frente: $P.1\$" "$padrao"
confere readme-git-log "T-002 uma" "$(git -C "$R" log --grep "$padrao" --format=%s)"

# ---- readme-gera-igual: o README igual nas duas rodadas, mesmo com o status de uma tarefa mudado ----
H=$(git -C "$R" hash-object "$RD")
gera "$R"
confere readme-gera-igual "$H" "$(git -C "$R" hash-object "$RD")"
ST2=concluida
plano_md > "$R/docs/plans/$P.md"
gera "$R"
confere readme-gera-igual "$H" "$(git -C "$R" hash-object "$RD")"
ST2=pendente
# Outro repositório, mesmo plano: o mesmo byte.
R2=$T/base2
repo_com_plano "$R2"
gera "$R2"
confere readme-gera-igual "$H" "$(git -C "$R2" hash-object "$R2/$PASTA/README.md")"
# O readme.sh sozinho imprime o mesmo arquivo.
confere readme-gera-igual "$H" "$(cd "$R2" && sh spec/_fontes/frentes/readme.sh "docs/plans/$P.md" | git hash-object --stdin)"
# E comunicado, execução e o corpo do plano não entram: o byte não muda.
{
  cat "$R2/docs/plans/$P.md"
  printf '\n### Frente 1\n- um comunicado qualquer, com T-001 e src/types/pedido.ts\n'
} > "$T/plano-mais.md"
cat "$T/plano-mais.md" > "$R2/docs/plans/$P.md"
gera "$R2"
confere readme-gera-igual "$H" "$(git -C "$R2" hash-object "$R2/$PASTA/README.md")"

# ---- readme-so-quem-pegou-muda: o dev_<n> muda só a linha do quem pegou ----
D1=""
D2=""
R3=$T/semdev
repo_com_plano "$R3"
gera "$R3"
sem_dev=$(cat "$R3/$PASTA/README.md")
D1=Beltrano
D2=Ciclana
plano_md > "$R3/docs/plans/$P.md"
gera "$R3"
printf '%s\n' "$sem_dev" > "$T/semdev-antes.md"
dif=$(diff "$T/semdev-antes.md" "$R3/$PASTA/README.md")
confere readme-so-quem-pegou-muda 2 "$(printf '%s\n' "$dif" | grep -c '^<')"
confere readme-so-quem-pegou-muda 2 "$(printf '%s\n' "$dif" | grep -c '^>')"
contem readme-so-quem-pegou-muda "> | 1 | $P.1 | Beltrano | T-002, T-004 |" "$dif"
contem readme-so-quem-pegou-muda "> | 2 | $P.2 | Ciclana | T-007, T-008, T-003 |" "$dif"
contem readme-so-quem-pegou-muda "< | 1 | $P.1 | - | T-002, T-004 |" "$dif"
# A linha do id e o resto não mudam: nenhuma linha trocada fora da tabela.
confere readme-so-quem-pegou-muda 0 "$(printf '%s\n' "$dif" | grep '^[<>]' | grep -vc '^[<>] | [12] | ')"

# ---- readme-nome-pipe-aspas: o nome de dev com |, \ e aspas sai escapado na tabela e não quebra o resto ----
D1='Ana "Zé" | Silva\Costa'
D2=""
R4=$T/nome
repo_com_plano "$R4"
gera "$R4"
confere readme-nome-pipe-aspas 0 "$?"
linha=$(grep "^| 1 | $P.1 | " "$R4/$PASTA/README.md")
confere readme-nome-pipe-aspas "| 1 | $P.1 | Ana \"Zé\" \\| Silva\\\\Costa | T-002, T-004 | [prompt](frente-1/prompt.md) | [guia](frente-1/guia.md) |" "$linha"
# A tabela segue com 6 colunas fora o que está escapado (as barras escapadas não contam).
confere readme-nome-pipe-aspas 7 "$(printf '%s\n' "$linha" | sed 's/[\\][\\]/@/g; s/[\\][|]/@/g' | tr -cd '|' | wc -c | tr -d ' ')"
confere readme-nome-pipe-aspas 5 "$(grep -c '^| ' "$R4/$PASTA/README.md")"
# O resto do arquivo é o mesmo do plano sem nome.
cp "$R4/$PASTA/README.md" "$T/nome.md"
nao_contem readme-nome-pipe-aspas "Zé" "$(awk '/^```mermaid$/ { f = 1; next } /^```$/ { f = 0 } f' "$T/nome.md")"
D1=""

# ---- readme-mermaid-titulo: aspas, # e <> no título da tarefa viram entidade e o nó segue fechado ----
TIT2='Criar "pedido" #1 <novo> & \ fim'
R5=$T/titulo
repo_com_plano "$R5"
gera "$R5"
confere readme-mermaid-titulo 0 "$?"
nos=$(grep '^    T_002\[' "$R5/$PASTA/README.md")
confere readme-mermaid-titulo '    T_002["T-002 · Criar #quot;pedido#quot; #35;1 #lt;novo#gt; & \ fim"]' "$nos"
TIT2=Criar

# ---- readme-um-dev-nada: com devs 1 não grava nada ----
R=$T/um-dev
novo_repo "$R"
plano_um_dev_md > "$R/docs/plans/051226-8-um-dev-so.md"
commitar "$R" "plano"
saida=$(frentes "$R" prompts 051226-8-um-dev-so)
cod=$?
confere readme-um-dev-nada 0 "$cod"
confere readme-um-dev-nada "um dev só: sem prompt" "$saida"
confere readme-um-dev-nada "051226-8-um-dev-so.md" "$(ls "$R/docs/plans")"
# O readme.sh sozinho, com devs 1, não imprime nada e sai 0.
saida=$(cd "$R" && sh spec/_fontes/frentes/readme.sh docs/plans/051226-8-um-dev-so.md 2>&1)
cod=$?
confere readme-um-dev-nada 0 "$cod"
confere readme-um-dev-nada "" "$saida"

# ---- aparte-sem-rodape: com o plano no ambiente à parte não há rodapé, e a seção dos commits não sai ----
R6=$T/aparte
repo_com_plano "$R6"
gera "$R6"
junto=$(sed '/^## Commits de uma frente$/,$d' "$R6/$PASTA/README.md")
mkdir -p "$R6.ambiente/prumo"
printf 'docs/plans/\n' > "$R6.ambiente/prumo/caminhos"
git -C "$R6" config prumo.ambiente "$R6.ambiente"
gera "$R6"
confere aparte-sem-rodape 0 "$?"
aparte=$(cat "$R6/$PASTA/README.md")
nao_contem aparte-sem-rodape "## Commits de uma frente" "$aparte"
nao_contem aparte-sem-rodape "Frente: " "$aparte"
nao_contem aparte-sem-rodape "git log" "$aparte"
# O resto do arquivo é o mesmo do plano junto do projeto.
confere aparte-sem-rodape "$junto" "$aparte"
confere aparte-sem-rodape 0 "$(frentes "$R6" prompts --conferir "$P"; echo $?)"

# ---- readme-uso: argumento demais ou desconhecido sai 2 sem imprimir README ----
R=$T/base
for args in "" "--x" "a b"; do
  # shellcheck disable=SC2086
  saida=$(cd "$R" && sh spec/_fontes/frentes/readme.sh $args 2>&1)
  confere readme-uso 2 "$?"
  nao_contem readme-uso "## As frentes" "$saida"
done
saida=$(cd "$R" && sh spec/_fontes/frentes/readme.sh docs/plans/nao-existe.md 2>&1)
confere readme-uso 2 "$?"

printf '%d caso(s): %d passaram, %d falharam\n' "$((passou + falhou))" "$passou" "$falhou"
[ "$falhou" -eq 0 ] && exit 0
printf '%s' "$falhas"
exit 1
