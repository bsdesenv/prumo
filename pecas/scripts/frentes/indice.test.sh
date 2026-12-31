#!/bin/sh
# Harness do índice do commit e da faixa não enviada (indice.sh e faixa.sh, pelo frentes.sh).
#
# Cada caso monta um repositório descartável numa pasta mktemp, com os scripts copiados para
# spec/_fontes/ (como num projeto instalado) e planos de teste. Nomes fictícios, nada de rede: o
# "origin" é um repositório bare local. Nenhum comando toca o repositório do kit.
#
# Uso: sh pecas/scripts/frentes/indice.test.sh

set -u
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
SCRIPTS=$(CDPATH= cd -- "$DIR/.." && pwd -P)

T=$(mktemp -d "${TMPDIR:-/tmp}/prumo-indice-test.XXXXXX") || exit 1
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
GIT_TERMINAL_PROMPT=0
export GIT_TERMINAL_PROMPT
unset PRUMO_AGORA GIT_DIR GIT_INDEX_FILE GIT_WORK_TREE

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

P=051226-9-pedido-de-teste
P2=051226-7-segundo-plano
P1=051226-8-um-dev-so

# ---- as fixtures ----

# plano_md <devs> <status T-001> <status T-002> <status T-003> <dev_1> <dev_2>
# Com devs 2, T-001 na frente 0, T-002 na 1 e T-003 na 2; com devs 1, só a T-001.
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

# secoes: o arquivo vivo de um plano com devs 2, uma subseção por frente.
secoes() {
  printf '\n## Comunicados\n\n### Frente 0\n\n### Frente 1\n\n### Frente 2\n\n## Execução\n\n### Frente 0\n\n### Frente 1\n\n### Frente 2\n'
}

# plano_p <dev_1> <dev_2>: o plano de devs 2, com o src/comum.ts compartilhado na T-002 (frente 1) e o
# src/relatorio/extra.ts na T-003 (frente 2).
plano_p() {
  plano_md 2 pendente pendente pendente "${1:-}" "${2:-}" \
    | awk '/^justificativa:/ { print "compartilhados: src/comum.ts" } { print }' \
    | sed 's|^- escreve: src/pedidos/criar.ts$|- escreve: src/pedidos/criar.ts, src/comum.ts|' \
    | sed 's|^- escreve: src/relatorio/relatorio.ts$|- escreve: src/relatorio/relatorio.ts, src/relatorio/extra.ts|'
  secoes
}

# plano_2: o segundo plano, de devs 1, com o src/comum.ts compartilhado e o src/segundo.ts.
plano_2() {
  cat <<EOF
# Feature: Segundo plano

> status: aprovado

## Histórias

#### AC-001 — Comum

## Grafo de execução

\`\`\`plano
limite: 2
devs: 1
compartilhados: src/comum.ts
justificativa: teste de frentes
parada: etapa vermelha para a fila
motivo_serial: um só

### T-101 — Comum [${1:-pendente}]
- refs: AC-001
- depende: -
- escreve: src/comum.ts, src/segundo.ts
- possui: -
- le: -
- contexto: -
- prova: o comum existe
- verifica: npm test -- t-101
- executor: mecanico
\`\`\`

## Comunicados

## Execução
EOF
}

# novo_repo <dir> <nome do dev>: repositório com os scripts em spec/_fontes/, na branch desenv.
novo_repo() {
  rm -rf "$1"
  mkdir -p "$1/spec/_fontes" "$1/docs/plans"
  cp "$SCRIPTS/frentes.sh" "$SCRIPTS/verificar-plano.sh" "$1/spec/_fontes/"
  cp -R "$SCRIPTS/frentes" "$1/spec/_fontes/frentes"
  rm -f "$1"/spec/_fontes/frentes/*.test.sh
  git init -q "$1"
  git -C "$1" symbolic-ref HEAD refs/heads/desenv
  git -C "$1" config user.name "$2"
  git -C "$1" config user.email "dev@exemplo.test"
  git -C "$1" config commit.gpgsign false
}

# commitar <dir> <mensagem>: tudo que há na árvore.
commitar() {
  git -C "$1" add -A
  git -C "$1" commit -q -m "$2"
}

# origin_de <dir>: bare local, com a branch desenv enviada e buscada.
origin_de() {
  git init -q --bare "$T/origin-$(basename "$1").git"
  git -C "$1" remote add origin "$T/origin-$(basename "$1").git"
  git -C "$1" push -q origin HEAD:refs/heads/desenv 2> /dev/null
  git -C "$1" fetch -q origin 2> /dev/null
}

# montar <dir> [<dev_1>]: o repositório de Ana com os dois planos (quatro frentes em execução:
# P.0, P.1, P.2 e P2), commitado e enviado à origin/desenv.
montar() {
  novo_repo "$1" Ana
  plano_p "${2:-}" > "$1/docs/plans/$P.md"
  plano_2 > "$1/docs/plans/$P2.md"
  commitar "$1" "planos"
  origin_de "$1"
}

# um_dev <dir>: o repositório com um plano só, de devs 1.
um_dev() {
  novo_repo "$1" Ana
  { plano_md 1 pendente; printf '\n## Comunicados\n\n## Execução\n'; } > "$1/docs/plans/$P1.md"
  commitar "$1" "plano"
}

# frentes <dir> <argumentos>: roda o frentes.sh do repositório a partir de <dir> (stdout e stderr juntos).
frentes() {
  fd=$1
  shift
  (cd "$fd" && sh spec/_fontes/frentes.sh "$@" 2>&1)
}

# escrever <dir> <arquivo> [<texto>]: cria ou muda um arquivo da árvore.
escrever() {
  mkdir -p "$(dirname -- "$1/$2")"
  printf '%s\n' "${3:-conteudo $(date +%s)-$$-$RANDOM_N}" > "$1/$2"
  RANDOM_N=$((RANDOM_N + 1))
}
RANDOM_N=0

# staged <dir> <arquivo>...: escreve e põe no índice.
staged() {
  sd=$1
  shift
  for a in "$@"; do
    escrever "$sd" "$a" "texto $RANDOM_N"
    git -C "$sd" add -- "$a"
  done
}

# limpar <dir>: a árvore e o índice voltam ao HEAD (repositório descartável).
limpar() {
  git -C "$1" reset -q --hard
  git -C "$1" clean -fdq
}

# commit_de <dir> <mensagem> <arquivo>...: escreve e commita os arquivos.
commit_de() {
  cd_=$1
  msg=$2
  shift 2
  staged "$cd_" "$@"
  git -C "$cd_" commit -q -m "$msg"
}

# acrescentar_caso <plano> <linha>: a linha entra sob a "### Frente 1" da seção Comunicados.
acrescentar_caso() {
  awk -v l="$2" '/^### Frente 1$/ && !d { print; print ""; print l; d = 1; next } { print }' "$1" > "$1.novo"
  mv "$1.novo" "$1"
}

# As mensagens do contrato (item 7), exatas.
m_da() {
  printf '%s é da frente %s (plano %s, %s). Não edite: registre em ## Comunicados → %s, no seu arquivo vivo.' "$1" "$2" "$3" "$4" "$2"
}
m_sem() {
  printf '%s tem dono (frente %s, plano %s, %s) e não há frente gravada. Grave a sua: frentes.sh frente <plano> [<n>].' "$1" "$2" "$3" "$4"
}
m_squash() {
  printf '%s é da frente %s (plano %s, %s). Integre com git merge, não com merge --squash.' "$1" "$2" "$3" "$4"
}
m_duas() {
  printf '%s está em duas frentes do plano %s: %s (%s) e %s (%s). Não edite: acerte o plano, que cada arquivo é de uma frente só.' "$1" "$2" "$3" "$4" "$5" "$6"
}
m_perdida() {
  printf '%s é da frente %s (plano %s, %s), que agora está com %s. Não edite: confirme com quem conduz esta sessão.' "$1" "$2" "$3" "$4" "$5"
}

NOVA_LINHA='
'

# ---- indice-barra: arquivo de outra frente sai 1, com a mensagem exata, uma por arquivo ----
R=$T/b1
montar "$R"
frentes "$R" frente "$P" 1 > /dev/null
staged "$R" src/relatorio/relatorio.ts src/relatorio/extra.ts
saida=$(frentes "$R" indice)
cod=$?
confere indice-barra 1 "$cod"
esperado="$(m_da src/relatorio/extra.ts "$P.2" "$P" T-003)$NOVA_LINHA$(m_da src/relatorio/relatorio.ts "$P.2" "$P" T-003)"
confere indice-barra "$esperado" "$saida"
# O arquivo de outra frente barra, e os da própria frente, compartilhado, sem dono e do plano passam
# juntos no mesmo commit: só sai a linha do que é de outra frente.
staged "$R" src/pedidos/criar.ts src/comum.ts src/livre.ts
escrever "$R" "docs/plans/$P.md" "$(cat "$R/docs/plans/$P.md")
nota"
git -C "$R" add -- "docs/plans/$P.md"
saida=$(frentes "$R" indice)
confere indice-barra 1 "$?"
confere indice-barra "$esperado" "$saida"
limpar "$R"

# ---- indice-cita-o-caso-aberto: o caso aberto que já fala do arquivo é citado ----
R=$T/b2
montar "$R"
frentes "$R" frente "$P" 1 > /dev/null
acrescentar_caso "$R/docs/plans/$P.md" "- **C-051226-1432-$P.1 → $P.2:** @abc1234 o relatório muda, veja src/relatorio/relatorio.ts:10"
commitar "$R" "comunicado"
staged "$R" src/relatorio/relatorio.ts
saida=$(frentes "$R" indice)
confere indice-cita-o-caso-aberto 1 "$?"
confere indice-cita-o-caso-aberto "$(m_da src/relatorio/relatorio.ts "$P.2" "$P" T-003) mesmo caso: C-051226-1432-$P.1" "$saida"
# O arquivo que o caso não cita não leva o `mesmo caso`.
limpar "$R"
staged "$R" src/relatorio/extra.ts
saida=$(frentes "$R" indice)
confere indice-cita-o-caso-aberto "$(m_da src/relatorio/extra.ts "$P.2" "$P" T-003)" "$saida"
# O `mesmo caso:` que cita o arquivo também o traz de volta.
limpar "$R"
acrescentar_caso "$R/docs/plans/$P.md" "- **mesmo caso: C-051226-1432-$P.1 · 06/12/2026:** @abc1234 o extra.ts também: src/relatorio/extra.ts:3"
commitar "$R" "mesmo caso"
staged "$R" src/relatorio/extra.ts
saida=$(frentes "$R" indice)
confere indice-cita-o-caso-aberto "$(m_da src/relatorio/extra.ts "$P.2" "$P" T-003) mesmo caso: C-051226-1432-$P.1" "$saida"
# O caso fechado não é citado.
limpar "$R"
acrescentar_caso "$R/docs/plans/$P.md" "- **fechado: C-051226-1432-$P.1 · 06/12/2026:** @abc1234 resolvido"
commitar "$R" "fechado"
staged "$R" src/relatorio/relatorio.ts
saida=$(frentes "$R" indice)
confere indice-cita-o-caso-aberto "$(m_da src/relatorio/relatorio.ts "$P.2" "$P" T-003)" "$saida"
# O caso endereçado a outra frente não é citado; o endereçado a `todas` é.
limpar "$R"
acrescentar_caso "$R/docs/plans/$P.md" "- **C-051226-1500-$P.1 → $P.0:** @abc1234 outro assunto: src/relatorio/extra.ts:1"
acrescentar_caso "$R/docs/plans/$P.md" "- **C-051226-1501-$P.1 → todas:** @abc1234 para todas: src/relatorio/relatorio.ts:2"
commitar "$R" "outros"
staged "$R" src/relatorio/extra.ts src/relatorio/relatorio.ts
saida=$(frentes "$R" indice)
esperado="$(m_da src/relatorio/extra.ts "$P.2" "$P" T-003)$NOVA_LINHA$(m_da src/relatorio/relatorio.ts "$P.2" "$P" T-003) mesmo caso: C-051226-1501-$P.1"
confere indice-cita-o-caso-aberto "$esperado" "$saida"

# ---- indice-compartilhado-passa, indice-sem-dono-passa, indice-arquivo-vivo-passa ----
R=$T/b3
montar "$R"
frentes "$R" frente "$P" 1 > /dev/null
staged "$R" src/comum.ts
saida=$(frentes "$R" indice)
confere indice-compartilhado-passa 0 "$?"
confere indice-compartilhado-passa "" "$saida"
limpar "$R"
staged "$R" src/livre.ts README.md
saida=$(frentes "$R" indice)
confere indice-sem-dono-passa 0 "$?"
confere indice-sem-dono-passa "" "$saida"
limpar "$R"
escrever "$R" "docs/plans/$P.md" "$(cat "$R/docs/plans/$P.md")
mais uma linha da minha subseção"
escrever "$R" "docs/plans/$P2.md" "$(cat "$R/docs/plans/$P2.md")
e o outro plano"
git -C "$R" add -A
saida=$(frentes "$R" indice)
confere indice-arquivo-vivo-passa 0 "$?"
confere indice-arquivo-vivo-passa "" "$saida"
limpar "$R"
# O arquivo da própria frente passa.
staged "$R" src/pedidos/criar.ts
saida=$(frentes "$R" indice)
confere indice-propria-frente-passa 0 "$?"
confere indice-propria-frente-passa "" "$saida"
# A frente do outro plano, de devs 1, é outra frente: o src/segundo.ts barra.
limpar "$R"
staged "$R" src/segundo.ts
saida=$(frentes "$R" indice)
confere indice-outro-plano-barra 1 "$?"
confere indice-outro-plano-barra "$(m_da src/segundo.ts "$P2" "$P2" T-101)" "$saida"
# Índice vazio passa.
limpar "$R"
saida=$(frentes "$R" indice)
confere indice-vazio-passa 0 "$?"
confere indice-vazio-passa "" "$saida"

# ---- indice-renomeado: o renomeado conta como apagado e criado ----
R=$T/b4
montar "$R"
commit_de "$R" "antes" src/relatorio/antigo.ts
frentes "$R" frente "$P" 1 > /dev/null
git -C "$R" mv src/relatorio/antigo.ts src/relatorio/relatorio.ts
saida=$(frentes "$R" indice)
confere indice-renomeado 1 "$?"
confere indice-renomeado "$(m_da src/relatorio/relatorio.ts "$P.2" "$P" T-003)" "$saida"
# O arquivo de outra frente que só se apaga também barra (AC-925).
limpar "$R"
commit_de "$R" "extra" src/relatorio/extra.ts
git -C "$R" rm -q src/relatorio/extra.ts
saida=$(frentes "$R" indice)
confere indice-apagado 1 "$?"
confere indice-apagado "$(m_da src/relatorio/extra.ts "$P.2" "$P" T-003)" "$saida"
# O arquivo renomeado PARA fora da pasta do dono também conta o apagado da origem.
limpar "$R"
git -C "$R" mv src/relatorio/extra.ts src/livre-extra.ts 2> /dev/null || {
  commit_de "$R" "extra de novo" src/relatorio/extra.ts
  git -C "$R" mv src/relatorio/extra.ts src/livre-extra.ts
}
saida=$(frentes "$R" indice)
confere indice-renomeado-para-fora 1 "$?"
confere indice-renomeado-para-fora "$(m_da src/relatorio/extra.ts "$P.2" "$P" T-003)" "$saida"
limpar "$R"

# ---- indice-acentuado: o nome acentuado vem inteiro (leitura com -z, sem as aspas do git) ----
R=$T/b6
novo_repo "$R" Ana
plano_p | sed 's|src/relatorio/extra.ts|src/relatório/extra.ts|' > "$R/docs/plans/$P.md"
plano_2 > "$R/docs/plans/$P2.md"
commitar "$R" "planos"
frentes "$R" frente "$P" 1 > /dev/null
staged "$R" "src/relatório/extra.ts"
saida=$(frentes "$R" indice)
confere indice-acentuado 1 "$?"
confere indice-acentuado "$(m_da "src/relatório/extra.ts" "$P.2" "$P" T-003)" "$saida"

# ---- indice-sem-frente-com-duas-abertas ----
R=$T/b5
montar "$R"
# sem registro algum
saida=$(frentes "$R" frente)
confere indice-sem-frente-com-duas-abertas "sem frente gravada" "$saida"
staged "$R" src/relatorio/relatorio.ts src/pedidos/criar.ts
saida=$(frentes "$R" indice)
confere indice-sem-frente-com-duas-abertas 1 "$?"
esperado="$(m_sem src/pedidos/criar.ts "$P.1" "$P" T-002)$NOVA_LINHA$(m_sem src/relatorio/relatorio.ts "$P.2" "$P" T-003)"
confere indice-sem-frente-com-duas-abertas "$esperado" "$saida"
limpar "$R"
staged "$R" src/livre.ts src/comum.ts
saida=$(frentes "$R" indice)
confere indice-sem-frente-com-duas-abertas 0 "$?"
confere indice-sem-frente-com-duas-abertas "" "$saida"
limpar "$R"
escrever "$R" "docs/plans/$P.md" "$(cat "$R/docs/plans/$P.md")
linha"
git -C "$R" add -A
saida=$(frentes "$R" indice)
confere indice-sem-frente-com-duas-abertas 0 "$?"
confere indice-sem-frente-com-duas-abertas "" "$saida"

# ---- indice-um-dev-so: um plano aberto não pede frente e não escreve na tela ----
R=$T/u1
um_dev "$R"
staged "$R" src/types/pedido.ts src/livre.ts
saida=$(frentes "$R" indice)
confere indice-um-dev-so 0 "$?"
confere indice-um-dev-so "" "$saida"
# com a frente gravada também
frentes "$R" frente "$P1" > /dev/null
saida=$(frentes "$R" indice)
confere indice-um-dev-so 0 "$?"
confere indice-um-dev-so "" "$saida"
# e a faixa (caso faixa-um-dev-passa): sem origin nem ref, sai 0 em silêncio
commit_de "$R" "T-001 contrato" src/types/pedido.ts
saida=$(frentes "$R" faixa)
confere faixa-um-dev-passa 0 "$?"
confere faixa-um-dev-passa "" "$saida"

# ---- indice-registro-velho-passa: o registro de plano que já fechou vale como sem frente ----
R=$T/u2
montar "$R"
frentes "$R" frente "$P" 1 > /dev/null
# O plano P fecha: todas as tarefas concluídas. Sobra só o segundo plano, de devs 1.
{ plano_md 2 concluida concluida concluida; secoes; } > "$R/docs/plans/$P.md"
commitar "$R" "plano fechado"
staged "$R" src/segundo.ts src/pedidos/criar.ts
saida=$(frentes "$R" indice)
confere indice-registro-velho-passa 0 "$?"
confere indice-registro-velho-passa "" "$saida"
confere indice-registro-velho-passa "sem frente gravada" "$(frentes "$R" frente)"
# Os dois planos fechados: nada em execução, nada a conferir.
limpar "$R"
plano_2 concluida > "$R/docs/plans/$P2.md"
commitar "$R" "tudo fechado"
staged "$R" src/segundo.ts src/relatorio/relatorio.ts
saida=$(frentes "$R" indice)
confere indice-registro-velho-passa 0 "$?"
confere indice-registro-velho-passa "" "$saida"

# ---- indice-merge-passa: durante o merge, nada se confere ----
R=$T/m1
montar "$R"
frentes "$R" frente "$P" 1 > /dev/null
git -C "$R" checkout -q -b lado
commit_de "$R" "do lado" src/relatorio/relatorio.ts
git -C "$R" checkout -q desenv
commit_de "$R" "da desenv" src/livre.ts
git -C "$R" merge -q --no-commit --no-ff lado > /dev/null 2>&1
[ -f "$R/.git/MERGE_HEAD" ] && ok || falha indice-merge-passa "o merge não deixou MERGE_HEAD"
saida=$(frentes "$R" indice)
confere indice-merge-passa 0 "$?"
confere indice-merge-passa "" "$saida"
# O mesmo índice, sem o merge, é barrado: o arquivo de outra frente está nele.
git -C "$R" diff --cached --name-only | grep -q 'src/relatorio/relatorio.ts' && ok || falha indice-merge-passa "o merge não pôs o relatorio.ts no índice"
mv "$R/.git/MERGE_HEAD" "$T/MERGE_HEAD.aside"
saida=$(frentes "$R" indice)
confere indice-merge-passa 1 "$?"
contem indice-merge-passa "src/relatorio/relatorio.ts é da frente $P.2" "$saida"
mv "$T/MERGE_HEAD.aside" "$R/.git/MERGE_HEAD"
git -C "$R" merge --abort

# ---- indice-rebase-passa: durante o rebase, nada se confere ----
R=$T/m2
montar "$R"
frentes "$R" frente "$P" 1 > /dev/null
git -C "$R" checkout -q -b lado3
commit_de "$R" "do lado" src/relatorio/relatorio.ts
git -C "$R" checkout -q desenv
commit_de "$R" "da desenv" src/livre.ts
git -C "$R" checkout -q lado3
printf 'sed "s/^pick/edit/" "$1" > "$1.novo" && mv "$1.novo" "$1"\n' > "$T/seq.sh"
GIT_SEQUENCE_EDITOR="sh $T/seq.sh" git -C "$R" rebase -q -i desenv > /dev/null 2>&1
[ -d "$R/.git/rebase-merge" ] && ok || falha indice-rebase-passa "o rebase não parou (sem rebase-merge)"
staged "$R" src/relatorio/relatorio.ts
saida=$(frentes "$R" indice)
confere indice-rebase-passa 0 "$?"
confere indice-rebase-passa "" "$saida"
# Sem a marca do rebase, o mesmo índice é barrado: o que passou foi a marca, não a falta de arquivo.
mv "$R/.git/rebase-merge" "$T/rebase-merge.aside"
saida=$(frentes "$R" indice)
confere indice-rebase-passa 1 "$?"
contem indice-rebase-passa "src/relatorio/relatorio.ts é da frente $P.2" "$saida"
mv "$T/rebase-merge.aside" "$R/.git/rebase-merge"
git -C "$R" rebase --abort > /dev/null 2>&1

# ---- indice-cherry-pick-passa: durante o cherry-pick com conflito, nada se confere ----
R=$T/m3
montar "$R"
commit_de "$R" "base" src/relatorio/relatorio.ts
frentes "$R" frente "$P" 1 > /dev/null
git -C "$R" checkout -q -b lado4
escrever "$R" src/relatorio/relatorio.ts "do lado"
git -C "$R" commit -q -am "lado"
git -C "$R" checkout -q desenv
escrever "$R" src/relatorio/relatorio.ts "da desenv"
git -C "$R" commit -q -am "desenv"
git -C "$R" cherry-pick lado4 > /dev/null 2>&1
[ -f "$R/.git/CHERRY_PICK_HEAD" ] && ok || falha indice-cherry-pick-passa "o cherry-pick não deixou CHERRY_PICK_HEAD"
escrever "$R" src/relatorio/relatorio.ts "resolvido"
git -C "$R" add src/relatorio/relatorio.ts
saida=$(frentes "$R" indice)
confere indice-cherry-pick-passa 0 "$?"
confere indice-cherry-pick-passa "" "$saida"
# Sem a marca do cherry-pick, o mesmo índice é barrado.
mv "$R/.git/CHERRY_PICK_HEAD" "$T/CHERRY_PICK_HEAD.aside"
saida=$(frentes "$R" indice)
confere indice-cherry-pick-passa 1 "$?"
contem indice-cherry-pick-passa "src/relatorio/relatorio.ts é da frente $P.2" "$saida"
mv "$T/CHERRY_PICK_HEAD.aside" "$R/.git/CHERRY_PICK_HEAD"
git -C "$R" cherry-pick --abort > /dev/null 2>&1

# ---- indice-squash-barra e indice-squash-passa: merge --squash confere como commit ----
R=$T/s1
montar "$R"
frentes "$R" frente "$P" 1 > /dev/null
git -C "$R" checkout -q -b lado5
commit_de "$R" "do lado" src/relatorio/relatorio.ts src/relatorio/extra.ts
git -C "$R" checkout -q desenv
git -C "$R" checkout -q -b lado6
commit_de "$R" "do lado livre" src/livre.ts
git -C "$R" checkout -q desenv
git -C "$R" merge -q --squash lado5 > /dev/null 2>&1
[ -f "$R/.git/SQUASH_MSG" ] && [ ! -f "$R/.git/MERGE_HEAD" ] && ok || falha indice-squash-barra "o merge --squash não deixou SQUASH_MSG sem MERGE_HEAD"
saida=$(frentes "$R" indice)
cod=$?
confere indice-squash-barra 1 "$cod"
esperado="$(m_squash src/relatorio/extra.ts "$P.2" "$P" T-003)$NOVA_LINHA$(m_squash src/relatorio/relatorio.ts "$P.2" "$P" T-003)"
confere indice-squash-barra "$esperado" "$saida"
contem indice-squash-barra "merge --squash" "$saida"
limpar "$R"
rm -f "$R/.git/SQUASH_MSG"
git -C "$R" merge -q --squash lado6 > /dev/null 2>&1
[ -f "$R/.git/SQUASH_MSG" ] && ok || falha indice-squash-passa "o merge --squash não deixou SQUASH_MSG"
saida=$(frentes "$R" indice)
confere indice-squash-passa 0 "$?"
confere indice-squash-passa "" "$saida"
# Sem frente gravada, o squash com arquivo que tem dono cai na mensagem de sem frente.
limpar "$R"
rm -f "$R/.git/SQUASH_MSG" "$R/.git/prumo-frente"
git -C "$R" merge -q --squash lado5 > /dev/null 2>&1
saida=$(frentes "$R" indice)
confere indice-squash-sem-frente 1 "$?"
contem indice-squash-sem-frente "e não há frente gravada." "$saida"

# ---- indice-de-subpasta: rodado de uma subpasta confere igual ----
R=$T/p1
montar "$R"
frentes "$R" frente "$P" 1 > /dev/null
staged "$R" src/relatorio/relatorio.ts src/pedidos/criar.ts
raiz_saida=$(frentes "$R" indice)
sub_saida=$(cd "$R/src/pedidos" && sh ../../spec/_fontes/frentes.sh indice 2>&1)
sub_cod=$?
confere indice-de-subpasta 1 "$sub_cod"
confere indice-de-subpasta "$raiz_saida" "$sub_saida"
confere indice-de-subpasta "$(m_da src/relatorio/relatorio.ts "$P.2" "$P" T-003)" "$sub_saida"
# Fora de um repositório git, sai 0 em silêncio.
saida=$(cd "$T/home" && sh "$R/spec/_fontes/frentes.sh" indice 2>&1)
confere indice-fora-do-git 0 "$?"
confere indice-fora-do-git "" "$saida"

# ---- registro por worktree: cada worktree confere pela própria frente ----
R=$T/w1
montar "$R"
git -C "$R" worktree add -q "$T/w1-wt" -b outra > /dev/null 2>&1
cp -R "$R/spec" "$T/w1-wt/" 2> /dev/null
frentes "$R" frente "$P" 1 > /dev/null
frentes "$T/w1-wt" frente "$P" 2 > /dev/null
staged "$R" src/relatorio/relatorio.ts
staged "$T/w1-wt" src/relatorio/relatorio.ts
saida=$(frentes "$R" indice)
confere indice-por-worktree 1 "$?"
saida=$(frentes "$T/w1-wt" indice)
confere indice-por-worktree 0 "$?"
confere indice-por-worktree "" "$saida"
# O merge de um worktree não vale para o outro: o do worktree com MERGE_HEAD passa, o outro segue barrando.
git -C "$T/w1-wt" reset -q --hard
git -C "$T/w1-wt" checkout -q -b lado7 > /dev/null 2>&1
commit_de "$T/w1-wt" "do lado" src/pedidos/criar.ts
git -C "$T/w1-wt" checkout -q outra
commit_de "$T/w1-wt" "da outra" src/livre.ts
git -C "$T/w1-wt" merge -q --no-commit --no-ff lado7 > /dev/null 2>&1
saida=$(frentes "$T/w1-wt" indice)
confere indice-merge-por-worktree 0 "$?"
saida=$(frentes "$R" indice)
confere indice-merge-por-worktree 1 "$?"

# ---- indice-ex-dono-barra: o registro de ex-dono vale como sem frente gravada, no indice e na faixa ----
R=$T/x1
novo_repo "$R" Caio
plano_p > "$R/docs/plans/$P.md"
plano_2 > "$R/docs/plans/$P2.md"
commitar "$R" "planos"
origin_de "$R"
frentes "$R" frente "$P" 1 > /dev/null
staged "$R" src/pedidos/criar.ts
saida=$(frentes "$R" indice)
confere indice-ex-dono-barra 0 "$?"
confere indice-ex-dono-barra "" "$saida"
limpar "$R"
# Ana assume a frente 1 em origin/desenv: o registro de Caio vira de ex-dono.
plano_p Ana > "$R/docs/plans/$P.md"
commitar "$R" "Ana assume"
git -C "$R" push -q origin HEAD:refs/heads/desenv 2> /dev/null
git -C "$R" fetch -q origin 2> /dev/null
confere indice-ex-dono-barra "$(printf 'sem frente gravada\nperdida: %s\ncom: Ana' "$P.1")" "$(frentes "$R" frente)"
staged "$R" src/pedidos/criar.ts
saida=$(frentes "$R" indice)
confere indice-ex-dono-barra 1 "$?"
confere indice-ex-dono-barra "$(m_perdida src/pedidos/criar.ts "$P.1" "$P" T-002 Ana)" "$saida"
limpar "$R"
# A faixa recusa igual: o commit local traz o arquivo com dono e o registro não vale.
commit_de "$R" "T-002 criar" src/pedidos/criar.ts
saida=$(frentes "$R" faixa)
confere indice-ex-dono-barra 1 "$?"
confere indice-ex-dono-barra "$(m_perdida src/pedidos/criar.ts "$P.1" "$P" T-002 Ana)" "$saida"
# Com dev_<n> vazio em origin, o registro vale: o mesmo arquivo passa.
R=$T/x2
novo_repo "$R" Caio
plano_p > "$R/docs/plans/$P.md"
plano_2 > "$R/docs/plans/$P2.md"
commitar "$R" "planos"
origin_de "$R"
frentes "$R" frente "$P" 1 > /dev/null
commit_de "$R" "T-002 criar" src/pedidos/criar.ts
saida=$(frentes "$R" faixa)
confere indice-dono-vazio-vale 0 "$?"
confere indice-dono-vazio-vale "" "$saida"

# ---- faixa-barra: o commit não enviado com arquivo de outra frente sai 1, uma linha por arquivo ----
R=$T/f1
montar "$R"
frentes "$R" frente "$P" 1 > /dev/null
commit_de "$R" "T-003 relatório" src/relatorio/relatorio.ts src/relatorio/extra.ts
commit_de "$R" "T-003 de novo" src/relatorio/relatorio.ts
commit_de "$R" "T-002 criar" src/pedidos/criar.ts src/comum.ts src/livre.ts
saida=$(frentes "$R" faixa)
cod=$?
confere faixa-barra 1 "$cod"
esperado="$(m_da src/relatorio/extra.ts "$P.2" "$P" T-003)$NOVA_LINHA$(m_da src/relatorio/relatorio.ts "$P.2" "$P" T-003)"
confere faixa-barra "$esperado" "$saida"
# Rodada de uma subpasta, confere igual.
saida=$(cd "$R/src" && sh ../spec/_fontes/frentes.sh faixa 2>&1)
confere faixa-barra "$esperado" "$saida"
# Os commits já enviados deixam de contar.
git -C "$R" push -q origin HEAD:refs/heads/desenv 2> /dev/null
saida=$(frentes "$R" faixa)
confere faixa-barra 0 "$?"
confere faixa-barra "" "$saida"
# E os commits da própria frente, de arquivo compartilhado e sem dono passam.
R=$T/f2
montar "$R"
frentes "$R" frente "$P" 1 > /dev/null
commit_de "$R" "T-002 criar" src/pedidos/criar.ts src/comum.ts src/livre.ts
saida=$(frentes "$R" faixa)
confere faixa-propria-passa 0 "$?"
confere faixa-propria-passa "" "$saida"
# Sem frente gravada e com duas ou mais abertas, vale a regra do indice.
rm -f "$R/.git/prumo-frente"
commit_de "$R" "T-003" src/relatorio/relatorio.ts
saida=$(frentes "$R" faixa)
confere faixa-sem-frente 1 "$?"
confere faixa-sem-frente "$(m_sem src/pedidos/criar.ts "$P.1" "$P" T-002)$NOVA_LINHA$(m_sem src/relatorio/relatorio.ts "$P.2" "$P" T-003)" "$saida"

# ---- faixa-renomeado: o commit que renomeia o arquivo de outra frente para fora conta o apagado ----
R=$T/f3
montar "$R"
commit_de "$R" "extra" src/relatorio/extra.ts
git -C "$R" push -q origin HEAD:refs/heads/desenv 2> /dev/null
frentes "$R" frente "$P" 1 > /dev/null
git -C "$R" mv src/relatorio/extra.ts src/livre-extra.ts
git -C "$R" commit -q -m "T-003 muda de lugar"
saida=$(frentes "$R" faixa)
confere faixa-renomeado 1 "$?"
confere faixa-renomeado "$(m_da src/relatorio/extra.ts "$P.2" "$P" T-003)" "$saida"

# ---- faixa-integracao-linha: a branch da linha integracao: do convencoes.md, nunca @{u} ----
R=$T/g1
novo_repo "$R" Ana
mkdir -p "$R/spec"
printf '## Commit e release\n\nintegracao: main\n' > "$R/spec/convencoes.md"
plano_p > "$R/docs/plans/$P.md"
plano_2 > "$R/docs/plans/$P2.md"
commitar "$R" "planos"
origin_de "$R"
git -C "$R" push -q origin HEAD:refs/heads/main 2> /dev/null
frentes "$R" frente "$P" 1 > /dev/null
commit_de "$R" "T-003 relatório" src/relatorio/relatorio.ts
# O commit sobe só para a desenv; a integração é a main, que não o tem: a faixa o pega.
git -C "$R" push -q origin HEAD:refs/heads/desenv 2> /dev/null
git -C "$R" fetch -q origin 2> /dev/null
git -C "$R" branch -q --set-upstream-to=origin/desenv > /dev/null 2>&1
saida=$(frentes "$R" faixa)
confere faixa-integracao-linha 1 "$?"
confere faixa-integracao-linha "$(m_da src/relatorio/relatorio.ts "$P.2" "$P" T-003)" "$saida"
# Com o commit na main também, passa.
git -C "$R" push -q origin HEAD:refs/heads/main 2> /dev/null
saida=$(frentes "$R" faixa)
confere faixa-integracao-linha 0 "$?"
confere faixa-integracao-linha "" "$saida"
# A faixa faz o fetch: o commit que só o origin ganhou depois da última busca já conta como enviado.
R=$T/g2
novo_repo "$R" Ana
mkdir -p "$R/spec"
printf '## Commit e release\n\nintegracao: main\n' > "$R/spec/convencoes.md"
plano_p > "$R/docs/plans/$P.md"
plano_2 > "$R/docs/plans/$P2.md"
commitar "$R" "planos"
origin_de "$R"
git -C "$R" push -q origin HEAD:refs/heads/main 2> /dev/null
git -C "$R" fetch -q origin 2> /dev/null
frentes "$R" frente "$P" 1 > /dev/null
commit_de "$R" "T-003 relatório" src/relatorio/relatorio.ts
git -C "$R" push -q origin HEAD:refs/heads/main 2> /dev/null
# apaga a ref local buscada: sem fetch a faixa não teria a ref
git -C "$R" update-ref -d refs/remotes/origin/main
saida=$(frentes "$R" faixa)
confere faixa-integracao-fetch 0 "$?"
confere faixa-integracao-fetch "" "$saida"

# ---- faixa-integracao-padrao: sem a linha, desenv (e nunca o @{u}) ----
R=$T/g3
montar "$R"
git -C "$R" push -q origin HEAD:refs/heads/main 2> /dev/null
frentes "$R" frente "$P" 1 > /dev/null
commit_de "$R" "T-003 relatório" src/relatorio/relatorio.ts
git -C "$R" push -q origin HEAD:refs/heads/desenv 2> /dev/null
git -C "$R" fetch -q origin 2> /dev/null
# O upstream aponta para a main, que não tem o commit: a faixa ignora e confere com a desenv.
git -C "$R" branch -q --set-upstream-to=origin/main > /dev/null 2>&1
saida=$(frentes "$R" faixa)
confere faixa-integracao-padrao 0 "$?"
confere faixa-integracao-padrao "" "$saida"
# E com o commit fora da desenv, pega.
commit_de "$R" "T-003 de novo" src/relatorio/extra.ts
saida=$(frentes "$R" faixa)
confere faixa-integracao-padrao 1 "$?"
confere faixa-integracao-padrao "$(m_da src/relatorio/extra.ts "$P.2" "$P" T-003)" "$saida"

# ---- faixa-integracao-neutra: `-` e linha sem valor valem desenv, como sem a linha ----
for v in traco vazio; do
  R=$T/g3-$v
  montar "$R"
  git -C "$R" push -q origin HEAD:refs/heads/main 2> /dev/null
  case $v in
    traco) printf '## Commit e release\n\nintegracao: -\n' > "$R/spec/convencoes.md" ;;
    vazio) printf '## Commit e release\n\nintegracao:\n' > "$R/spec/convencoes.md" ;;
  esac
  frentes "$R" frente "$P" 1 > /dev/null
  commit_de "$R" "T-003 relatório" src/relatorio/relatorio.ts
  git -C "$R" push -q origin HEAD:refs/heads/desenv 2> /dev/null
  git -C "$R" fetch -q origin 2> /dev/null
  git -C "$R" branch -q --set-upstream-to=origin/main > /dev/null 2>&1
  saida=$(frentes "$R" faixa)
  confere "faixa-integracao-neutra-$v" 0 "$?"
  confere "faixa-integracao-neutra-$v" "" "$saida"
  commit_de "$R" "T-003 de novo" src/relatorio/extra.ts
  saida=$(frentes "$R" faixa)
  confere "faixa-integracao-neutra-$v" 1 "$?"
  confere "faixa-integracao-neutra-$v" "$(m_da src/relatorio/extra.ts "$P.2" "$P" T-003)" "$saida"
done

# ---- faixa-desenv-atrasada: a branch sem upstream, com a desenv local atrasada, não pega o integrado ----
R=$T/h1
montar "$R"
frentes "$R" frente "$P" 1 > /dev/null
git -C "$R" checkout -q -b trabalho
commit_de "$R" "T-003 relatório" src/relatorio/relatorio.ts
# O commit já está integrado em origin/desenv; a desenv local ficou para trás.
git -C "$R" push -q origin trabalho:refs/heads/desenv 2> /dev/null
confere faixa-desenv-atrasada 1 "$(git -C "$R" rev-list --count desenv..HEAD)"
confere faixa-desenv-atrasada "" "$(git -C "$R" rev-parse --abbrev-ref --symbolic-full-name '@{u}' 2> /dev/null)"
saida=$(frentes "$R" faixa)
confere faixa-desenv-atrasada 0 "$?"
confere faixa-desenv-atrasada "" "$saida"

# ---- faixa-merge-da-integracao-passa: o merge que traz a integração não conta o que ela trouxe ----
R=$T/h2
montar "$R"
frentes "$R" frente "$P" 1 > /dev/null
git -C "$R" checkout -q -b outro
commit_de "$R" "T-003 do outro dev" src/relatorio/relatorio.ts
git -C "$R" push -q origin outro:refs/heads/desenv 2> /dev/null
git -C "$R" checkout -q desenv
commit_de "$R" "T-002 criar" src/pedidos/criar.ts
git -C "$R" fetch -q origin 2> /dev/null
git -C "$R" merge -q --no-edit origin/desenv > /dev/null 2>&1
confere faixa-merge-passa 3 "$(git -C "$R" rev-list --parents -1 HEAD | wc -w | tr -d ' ')"
saida=$(frentes "$R" faixa)
confere faixa-merge-passa 0 "$?"
confere faixa-merge-passa "" "$saida"

# ---- faixa-sem-ref: a ref que não existe depois do fetch sai 1 com a ordem de escrever integracao: ----
R=$T/i1
montar "$R"
frentes "$R" frente "$P" 1 > /dev/null
git -C "$R" remote remove origin
saida=$(frentes "$R" faixa)
confere faixa-sem-ref 1 "$?"
confere faixa-sem-ref "escreva integracao: no convencoes.md" "$saida"
# Com origin, mas sem a branch da integração: a mesma saída; sem frente gravada, também.
R=$T/i2
novo_repo "$R" Ana
plano_p > "$R/docs/plans/$P.md"
plano_2 > "$R/docs/plans/$P2.md"
commitar "$R" "planos"
git init -q --bare "$T/origin-i2.git"
git -C "$R" remote add origin "$T/origin-i2.git"
git -C "$R" push -q origin HEAD:refs/heads/outra 2> /dev/null
saida=$(frentes "$R" faixa)
confere faixa-sem-ref 1 "$?"
confere faixa-sem-ref "escreva integracao: no convencoes.md" "$saida"
# A linha integracao: aponta para a branch que falta: o mesmo.
mkdir -p "$R/spec"
printf 'integracao: main\n' > "$R/spec/convencoes.md"
git -C "$R" push -q origin HEAD:refs/heads/desenv 2> /dev/null
saida=$(frentes "$R" faixa)
confere faixa-sem-ref 1 "$?"
confere faixa-sem-ref "escreva integracao: no convencoes.md" "$saida"

# ---- faixa-no-verify-pega: o commit com --no-verify passa no commit, e a faixa o pega ----
R=$T/n1
montar "$R"
frentes "$R" frente "$P" 1 > /dev/null
printf '#!/bin/sh\nexec sh spec/_fontes/frentes.sh indice\n' > "$R/.git/hooks/pre-commit"
chmod +x "$R/.git/hooks/pre-commit"
staged "$R" src/relatorio/relatorio.ts
saida=$(git -C "$R" commit -q -m "T-003 relatório" 2>&1)
confere faixa-no-verify-pega 1 "$?"
contem faixa-no-verify-pega "$(m_da src/relatorio/relatorio.ts "$P.2" "$P" T-003)" "$saida"
confere faixa-no-verify-pega 0 "$(git -C "$R" rev-list --count origin/desenv..HEAD)"
git -C "$R" commit -q --no-verify -m "T-003 relatório"
confere faixa-no-verify-pega 0 "$?"
confere faixa-no-verify-pega 1 "$(git -C "$R" rev-list --count origin/desenv..HEAD)"
saida=$(frentes "$R" faixa)
cod=$?
confere faixa-no-verify-pega 1 "$cod"
confere faixa-no-verify-pega "$(m_da src/relatorio/relatorio.ts "$P.2" "$P" T-003)" "$saida"
# O hook, no commit comum com arquivo da própria frente, passa.
staged "$R" src/pedidos/criar.ts
git -C "$R" commit -q -m "T-002 criar" > /dev/null 2>&1
confere indice-hook-passa 0 "$?"

# ---- os casos do plano nenhuma-frente-solta (T-3704): o erro do plano, o portão e a frente perdida ----
P3=051226-5-cruzado
# ex_dono_de <dir>: Caio grava a frente 1; Ana assume o plano em origin/desenv, e a cópia de Caio busca.
ex_dono_de() {
  novo_repo "$1" Caio
  plano_p > "$1/docs/plans/$P.md"
  plano_2 > "$1/docs/plans/$P2.md"
  commitar "$1" "planos"
  origin_de "$1"
  frentes "$1" frente "$P" 1 > /dev/null
  plano_p Ana > "$1/docs/plans/$P.md"
  commitar "$1" "Ana assume"
  git -C "$1" push -q origin HEAD:refs/heads/desenv 2> /dev/null
  git -C "$1" fetch -q origin 2> /dev/null
}

# ---- repartido-com-erro-barra: o plano repartido com erro segue dono (D1): a frente 2 não edita o arquivo da 1 ----
R=$T/zr1
novo_repo "$R" Ana
plano_p | sed 's/^- depende: T-001$/- depende: T-999/' > "$R/docs/plans/$P.md"
commitar "$R" "planos"
origin_de "$R"
frentes "$R" frente "$P" 2 > /dev/null
staged "$R" src/pedidos/criar.ts
saida=$(frentes "$R" indice)
confere repartido-com-erro-barra 1 "$?"
confere repartido-com-erro-barra "$(m_da src/pedidos/criar.ts "$P.1" "$P" T-002)" "$saida"

# ---- duas-frentes-do-plano-barra: o arquivo em duas frentes do mesmo plano não é de ninguém (D2) ----
R=$T/zd1
novo_repo "$R" Ana
plano_p | sed 's|^- escreve: src/relatorio/relatorio.ts, src/relatorio/extra.ts$|&, src/pedidos/criar.ts|' \
  | sed '/^### T-003/,/^- escreve/ s/^- depende: T-001$/- depende: T-002/' > "$R/docs/plans/$P.md"
commitar "$R" "planos"
origin_de "$R"
frentes "$R" frente "$P" 1 > /dev/null
staged "$R" src/pedidos/criar.ts
saida=$(frentes "$R" indice)
confere duas-frentes-do-plano-barra 1 "$?"
confere duas-frentes-do-plano-barra "$(m_duas src/pedidos/criar.ts "$P" "$P.1" T-002 "$P.2" T-003)" "$saida"

# ---- dois-planos-mesmo-arquivo-passa: o arquivo em dois planos de pastas diferentes segue livre para o dono de um ----
R=$T/zd2
novo_repo "$R" Ana
plano_p > "$R/docs/plans/$P.md"
mkdir -p "$R/spec/features"
plano_p | sed 's/^> status: aprovado$/> status: em-implementacao/' > "$R/spec/features/$P1.md"
commitar "$R" "planos"
origin_de "$R"
frentes "$R" frente "$P" 1 > /dev/null
staged "$R" src/pedidos/criar.ts
saida=$(frentes "$R" indice)
confere dois-planos-mesmo-arquivo-passa 0 "$?"
confere dois-planos-mesmo-arquivo-passa "" "$saida"

# ---- um-dev-com-erro-antigo-em-silencio: o plano de um dev com erro que já estava não barra nada (AC-3702) ----
R=$T/zu1
um_dev "$R"
plano_md 1 pendente | sed 's/^- depende: -$/- depende: T-999/' > "$R/docs/plans/$P1.md"
commitar "$R" "erro antigo"
origin_de "$R"
printf '\nnota\n' >> "$R/docs/plans/$P1.md"
git -C "$R" add -- "docs/plans/$P1.md"
saida=$(frentes "$R" indice)
confere um-dev-com-erro-antigo-em-silencio 0 "$?"
confere um-dev-com-erro-antigo-em-silencio "" "$saida"
commitar "$R" "nota"
saida=$(frentes "$R" faixa)
confere um-dev-com-erro-antigo-em-silencio 0 "$?"
confere um-dev-com-erro-antigo-em-silencio "" "$saida"

# ---- aprovado-por-script-nao-commita: o status trocado por script não leva o plano com erro ao commit (AC-3703) ----
R=$T/za1
novo_repo "$R" Ana
plano_p | sed 's/^- depende: T-001$/- depende: T-999/' | sed 's/^> status: aprovado$/> status: proposto/' > "$R/docs/plans/$P.md"
commitar "$R" "proposto, com erro"
# O "script" que aprova só troca o status; o erro (depende: T-999) já está no HEAD.
sed 's/^> status: proposto$/> status: aprovado/' "$R/docs/plans/$P.md" > "$T/za1.md" && mv "$T/za1.md" "$R/docs/plans/$P.md"
git -C "$R" add -- "docs/plans/$P.md"
saida=$(frentes "$R" indice)
confere aprovado-por-script-nao-commita 1 "$?"
contem aprovado-por-script-nao-commita "traz erro novo" "$saida"
contem aprovado-por-script-nao-commita "FALHA  " "$saida"
contem aprovado-por-script-nao-commita "Conserte o plano, ou volte o status dele para proposto, e repita." "$saida"
R=$T/za2
novo_repo "$R" Ana
plano_p | sed 's/^> status: aprovado$/> status: proposto/' > "$R/docs/plans/$P.md"
commitar "$R" "proposto"
plano_p > "$R/docs/plans/$P.md"
git -C "$R" add -- "docs/plans/$P.md"
saida=$(frentes "$R" indice)
confere aprovado-por-script-nao-commita 0 "$?"
confere aprovado-por-script-nao-commita "" "$saida"

# ---- faixa-aprovacoes-cruzadas-recusa: dois planos aprovados em cópias diferentes com o mesmo arquivo (AC-3705) ----
R=$T/zc1
novo_repo "$R" Beto
escrever "$R" docs/plans/.keep
commitar "$R" "base"
origin_de "$R"
A=$T/zc1-ana
git clone -q "$T/origin-zc1.git" "$A" 2> /dev/null
git -C "$A" checkout -q -b desenv origin/desenv
git -C "$A" config user.name Ana
git -C "$A" config user.email "ana@exemplo.test"
git -C "$A" config commit.gpgsign false
plano_p | sed 's|src/types/pedido.ts|src/x.ts|' > "$A/docs/plans/$P.md"
commitar "$A" "Ana aprova $P com src/x.ts"
git -C "$A" push -q origin HEAD:refs/heads/desenv 2> /dev/null
# O Beto ainda não viu o plano da Ana: aprova o P3 com o mesmo arquivo. Antes de puxar, o faixa sai 0.
plano_p | sed 's|src/types/pedido.ts|src/x.ts|' > "$R/docs/plans/$P3.md"
commitar "$R" "Beto aprova $P3 com o mesmo src/x.ts"
saida=$(frentes "$R" faixa)
confere faixa-aprovacoes-cruzadas-recusa 0 "$?"
confere faixa-aprovacoes-cruzadas-recusa "" "$saida"
# Puxa a da Ana: sem conflito do git, e o faixa agora recusa o conflito entre os dois planos.
git -C "$R" fetch -q origin 2> /dev/null
git -C "$R" merge -q --no-edit origin/desenv > /dev/null 2>&1
confere faixa-aprovacoes-cruzadas-recusa 0 "$?"
saida=$(frentes "$R" faixa)
confere faixa-aprovacoes-cruzadas-recusa 1 "$?"
contem faixa-aprovacoes-cruzadas-recusa "docs/plans/$P3.md traz erro novo" "$saida"
contem faixa-aprovacoes-cruzadas-recusa "FALHA  $P3.md: T-001 escreve src/x.ts, que e do plano $P (" "$saida"

# ---- faixa-atras-do-servidor-passa: quem está atrás do servidor, sem plano mexido, não é barrado por ele (AC-3705) ----
R=$T/zc2
novo_repo "$R" Caio
plano_p > "$R/docs/plans/$P.md"
commitar "$R" "planos"
origin_de "$R"
A=$T/zc2-ana
git clone -q "$T/origin-zc2.git" "$A" 2> /dev/null
git -C "$A" checkout -q -b desenv origin/desenv
git -C "$A" config user.name Ana
git -C "$A" config user.email "ana@exemplo.test"
git -C "$A" config commit.gpgsign false
plano_md 1 pendente | sed 's/^- depende: -$/- depende: T-999/' > "$A/docs/plans/$P1.md"
commitar "$A" "Ana sobe o plano com erro"
git -C "$A" push -q origin HEAD:refs/heads/desenv 2> /dev/null
commit_de "$R" "livre" src/livre.ts
saida=$(frentes "$R" faixa)
confere faixa-atras-do-servidor-passa 0 "$?"
confere faixa-atras-do-servidor-passa "" "$saida"
# O erro que o servidor já corrigiu não barra quem está atrás dele, se o plano que Caio leva não mudou. O erro que
# Caio tem no HEAD já estava na base comum: com a ponta do servidor no lugar da base, ele apareceria como novo.
R=$T/zc2b
novo_repo "$R" Caio
plano_p > "$R/docs/plans/$P.md"
plano_md 1 pendente | sed 's/^- depende: -$/- depende: T-999/' > "$R/docs/plans/$P1.md"
commitar "$R" "planos, com o erro que já estava"
origin_de "$R"
A=$T/zc2b-ana
git clone -q "$T/origin-zc2b.git" "$A" 2> /dev/null
git -C "$A" checkout -q -b desenv origin/desenv
git -C "$A" config user.name Ana
git -C "$A" config user.email "ana@exemplo.test"
git -C "$A" config commit.gpgsign false
plano_md 1 pendente > "$A/docs/plans/$P1.md"
commitar "$A" "Ana corrige o plano no servidor"
git -C "$A" push -q origin HEAD:refs/heads/desenv 2> /dev/null
# Caio busca, mas não puxa: a ponta do servidor (sem o erro) já está no computador dele.
git -C "$R" fetch -q origin 2> /dev/null
commit_de "$R" "livre" src/livre.ts
saida=$(frentes "$R" faixa)
confere faixa-atras-do-servidor-passa 0 "$?"
confere faixa-atras-do-servidor-passa "" "$saida"

# ---- faixa-sem-base-comum-passa: sem base comum com a integração, o portão não confere nada (AC-3705) ----
U=$T/zc3-outra
novo_repo "$U" Ana
escrever "$U" a.txt
commitar "$U" "outra historia"
git init -q --bare "$T/origin-zc3.git"
git -C "$U" push -q "$T/origin-zc3.git" HEAD:refs/heads/desenv 2> /dev/null
R=$T/zc3
novo_repo "$R" Caio
plano_md 1 pendente > "$R/docs/plans/$P1.md"
commitar "$R" "plano"
git -C "$R" remote add origin "$T/origin-zc3.git"
git -C "$R" fetch -q origin 2> /dev/null
plano_md 1 pendente | sed 's/^- depende: -$/- depende: T-999/' > "$R/docs/plans/$P1.md"
git -C "$R" add -- "docs/plans/$P1.md"
git -C "$R" commit -q -m "erro novo sem base comum"
saida=$(frentes "$R" faixa)
confere faixa-sem-base-comum-passa 0 "$?"
confere faixa-sem-base-comum-passa "" "$saida"

# ---- frente-perdida-nao-commita: o arquivo da frente que outra pessoa assumiu não passa no commit (AC-3709) ----
R=$T/zp1
ex_dono_de "$R"
staged "$R" src/pedidos/criar.ts
saida=$(frentes "$R" indice)
confere frente-perdida-nao-commita 1 "$?"
confere frente-perdida-nao-commita "$(m_perdida src/pedidos/criar.ts "$P.1" "$P" T-002 Ana)" "$saida"

# ---- faixa-frente-perdida-recusa: o envio do arquivo da frente perdida sai 1 com a frase (AC-3709) ----
R=$T/zp2
ex_dono_de "$R"
commit_de "$R" "T-002 criar" src/pedidos/criar.ts
saida=$(frentes "$R" faixa)
confere faixa-frente-perdida-recusa 1 "$?"
confere faixa-frente-perdida-recusa "$(m_perdida src/pedidos/criar.ts "$P.1" "$P" T-002 Ana)" "$saida"
# A mesma frase quando a frente perdida é a única aberta: só a frente 1 tem trabalho em execução (T-001 e T-003
# concluídas). O arquivo sem dono (src/livre.ts) passa em silêncio no mesmo repositório (AC-3709).
unica() {
  plano_p "$@" | sed -e 's/^### T-001 — Contrato \[pendente\]$/### T-001 — Contrato [concluida]/' -e 's/^### T-003 — Relatório \[pendente\]$/### T-003 — Relatório [concluida]/'
}
R=$T/zp4
novo_repo "$R" Caio
unica > "$R/docs/plans/$P.md"
commitar "$R" "planos"
origin_de "$R"
frentes "$R" frente "$P" 1 > /dev/null
unica Ana > "$R/docs/plans/$P.md"
commitar "$R" "Ana assume"
git -C "$R" push -q origin HEAD:refs/heads/desenv 2> /dev/null
git -C "$R" fetch -q origin 2> /dev/null
staged "$R" src/pedidos/criar.ts
saida=$(frentes "$R" indice)
confere frente-perdida-nao-commita 1 "$?"
confere frente-perdida-nao-commita "$(m_perdida src/pedidos/criar.ts "$P.1" "$P" T-002 Ana)" "$saida"
limpar "$R"
staged "$R" src/livre.ts
saida=$(frentes "$R" indice)
confere frente-perdida-nao-commita 0 "$?"
confere frente-perdida-nao-commita "" "$saida"
limpar "$R"
commit_de "$R" "T-002 criar" src/pedidos/criar.ts
saida=$(frentes "$R" faixa)
confere faixa-frente-perdida-recusa 1 "$?"
confere faixa-frente-perdida-recusa "$(m_perdida src/pedidos/criar.ts "$P.1" "$P" T-002 Ana)" "$saida"

# ---- faixa-busca-antes-de-ler-a-frente: a frente numerada busca antes de ler a própria frente (AC-3709) ----
R=$T/zp3
novo_repo "$R" Caio
plano_p > "$R/docs/plans/$P.md"
plano_2 > "$R/docs/plans/$P2.md"
commitar "$R" "planos"
origin_de "$R"
frentes "$R" frente "$P" 1 > /dev/null
A=$T/zp3-ana
git clone -q "$T/origin-zp3.git" "$A" 2> /dev/null
git -C "$A" checkout -q -b desenv origin/desenv
git -C "$A" config user.name Ana
git -C "$A" config user.email "ana@exemplo.test"
git -C "$A" config commit.gpgsign false
plano_p Ana > "$A/docs/plans/$P.md"
commitar "$A" "Ana assume"
git -C "$A" push -q origin HEAD:refs/heads/desenv 2> /dev/null
commit_de "$R" "T-002 criar" src/pedidos/criar.ts
saida=$(frentes "$R" faixa)
confere faixa-busca-antes-de-ler-a-frente 1 "$?"
confere faixa-busca-antes-de-ler-a-frente "$(m_perdida src/pedidos/criar.ts "$P.1" "$P" T-002 Ana)" "$saida"

# ---- plano-e-arquivo-saem-juntos: a recusa do plano e a do arquivo saem no mesmo commit (D3) ----
R=$T/zs1
novo_repo "$R" Ana
plano_p > "$R/docs/plans/$P.md"
commitar "$R" "planos"
origin_de "$R"
frentes "$R" frente "$P" 1 > /dev/null
plano_p | sed 's/^- depende: T-001$/- depende: T-999/' > "$R/docs/plans/$P.md"
git -C "$R" add -- "docs/plans/$P.md"
staged "$R" src/relatorio/relatorio.ts
saida=$(frentes "$R" indice)
confere plano-e-arquivo-saem-juntos 1 "$?"
contem plano-e-arquivo-saem-juntos "docs/plans/$P.md traz erro novo" "$saida"
contem plano-e-arquivo-saem-juntos "$(m_da src/relatorio/relatorio.ts "$P.2" "$P" T-003)" "$saida"
contem plano-e-arquivo-saem-juntos "Conserte o plano e repita." "$saida"

# ---- gancho-commit-caminho: pelo gancho de verdade, o commit com caminho, com -a e com --amend recusa o plano com erro novo, sem "fatal" e com o HEAD parado (D3) ----
R=$T/zg1
um_dev "$R"
escrever "$R" src/livre.ts
commitar "$R" "livre"
printf '#!/bin/sh\nexec sh spec/_fontes/frentes.sh indice\n' > "$R/.git/hooks/pre-commit"
chmod +x "$R/.git/hooks/pre-commit"
plano_md 1 pendente | sed 's/^- depende: -$/- depende: T-999/' > "$R/docs/plans/$P1.md"
h0=$(git -C "$R" rev-parse HEAD)
saida=$(git -C "$R" commit -q -m "erro novo" -- "docs/plans/$P1.md" 2>&1)
confere gancho-commit-caminho 1 "$?"
contem gancho-commit-caminho "traz erro novo" "$saida"
nao_contem gancho-commit-caminho "fatal" "$saida"
confere gancho-commit-caminho "$h0" "$(git -C "$R" rev-parse HEAD)"
# Com -a, o plano que mudou entra sozinho, e o gancho o recusa do mesmo jeito.
saida=$(git -C "$R" commit -q -a -m "erro novo com -a" 2>&1)
confere gancho-commit-caminho 1 "$?"
contem gancho-commit-caminho "traz erro novo" "$saida"
nao_contem gancho-commit-caminho "fatal" "$saida"
confere gancho-commit-caminho "$h0" "$(git -C "$R" rev-parse HEAD)"
# Com --amend, o erro novo continua recusado, e o HEAD não anda.
git -C "$R" add -- "docs/plans/$P1.md"
saida=$(git -C "$R" commit -q --amend -m "erro novo emendado" 2>&1)
confere gancho-commit-caminho 1 "$?"
contem gancho-commit-caminho "traz erro novo" "$saida"
nao_contem gancho-commit-caminho "fatal" "$saida"
confere gancho-commit-caminho "$h0" "$(git -C "$R" rev-parse HEAD)"
limpar "$R"
escrever "$R" src/livre.ts "novo"
saida=$(git -C "$R" commit -q -a -m "livre de novo" 2>&1)
confere gancho-commit-caminho 0 "$?"
nao_contem gancho-commit-caminho "fatal" "$saida"
saida=$(git -C "$R" commit -q --amend -m "livre emendado" 2>&1)
confere gancho-commit-caminho 0 "$?"
nao_contem gancho-commit-caminho "fatal" "$saida"

# ---- portao-que-falta-barra: sem o planos.sh, o commit e o envio param (C3) ----
R=$T/zq1
montar "$R"
frentes "$R" frente "$P" 1 > /dev/null
rm -f "$R/spec/_fontes/frentes/planos.sh"
staged "$R" src/pedidos/criar.ts
saida=$(frentes "$R" indice)
confere portao-que-falta-barra 1 "$?"
contem portao-que-falta-barra "indice.sh: falta o planos.sh ao lado dele; atualize o prumo por inteiro." "$saida"
commit_de "$R" "T-002 criar" src/livre.ts
saida=$(frentes "$R" faixa)
confere portao-que-falta-barra 1 "$?"
contem portao-que-falta-barra "falta o planos.sh ao lado dele" "$saida"

printf '%d caso(s): %d passaram, %d falharam\n' "$((passou + falhou))" "$passou" "$falhou"
[ "$falhou" -eq 0 ] && exit 0
printf '%s' "$falhas"
exit 1
