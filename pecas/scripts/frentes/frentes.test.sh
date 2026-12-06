#!/bin/sh
# Harness do comunicar, do comunicados e do dono (comunicados.sh e dono.sh, pelo frentes.sh).
#
# Cada caso monta um repositório descartável numa pasta mktemp, com os scripts copiados para
# spec/_fontes/ (como num projeto instalado), um plano de teste e um "origin" bare local: nada de
# rede. O relógio é fixado por PRUMO_AGORA (ddmmaa-hhmm), menos no caso `comunicar-relogio`.
# Nomes fictícios.
#
# Uso: sh pecas/scripts/frentes/frentes.test.sh

set -u
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
SCRIPTS=$(CDPATH= cd -- "$DIR/.." && pwd -P)

T=$(mktemp -d "${TMPDIR:-/tmp}/prumo-frentes-test.XXXXXX") || exit 1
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
unset PRUMO_AGORA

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
# casa <caso> <regex ERE> <arquivo>: alguma linha do arquivo casa
casa() {
  if grep -Eq -- "$2" "$3"; then ok; else falha "$1" "nenhuma linha casa [$2] em $3"; fi
}

# plano_md <devs> <status T-001> <status T-002> <status T-003> <dev_1> <dev_2>
# Plano de teste: com devs 2, T-001 na frente 0, T-002 na 1 e T-003 na 2; com devs 1, só a T-001.
plano_md() {
  devs=$1
  s1=$2
  s2=${3:-}
  s3=${4:-}
  cat <<EOF
# Feature: Pedido de teste

> status: aprovado

## Histórias

#### AC-001 — Contrato do pedido
EOF
  [ "$devs" -ge 2 ] && printf '#### AC-002 — Criar pedido\n#### AC-003 — Relatório\n'
  cat <<EOF

## Grafo de execução

\`\`\`plano
limite: 2
devs: $devs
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

# secoes <devs>: as seções do arquivo vivo; com devs 2 ou mais, uma subseção por frente.
# SEMENTE (opcional): linha já escrita sob a ### Frente 2.
SEMENTE=""
secoes() {
  if [ "$1" -ge 2 ]; then
    printf '\n## Comunicados\n\n### Frente 0\n\n### Frente 1\n\n### Frente 2\n\n'
    [ -n "$SEMENTE" ] && printf '%s\n\n' "$SEMENTE"
    printf '## Execução\n\n### Frente 0\n\n### Frente 1\n\n### Frente 2\n'
  else
    printf '\n## Comunicados\n\n## Execução\n'
  fi
}

# vivo <devs> <status T-001> <status T-002> <status T-003>: o plano com as seções.
vivo() {
  plano_md "$@"
  secoes "$1"
}

# novo_repo <dir> <nome do dev>: repositório com os scripts em spec/_fontes/, nada commitado.
novo_repo() {
  rm -rf "$1"
  mkdir -p "$1/spec/_fontes" "$1/docs/plans" "$1/spec/features"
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

# frentes <dir> <argumentos>: roda o frentes.sh do repositório a partir de <dir> (stdout e stderr juntos).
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

# montar <dir> <devs>: repositório de Ana com o plano vivo commitado e enviado a origin/desenv.
montar() {
  novo_repo "$1" Ana
  vivo "$2" pendente pendente pendente > "$1/docs/plans/$P.md"
  commitar "$1" "plano"
  origin_de "$1"
}

# sub_comunicados <plano> <n>: o que há sob "### Frente <n>" de "## Comunicados".
sub_comunicados() {
  awk -v n="$2" '
    /^## / { sec = ($0 == "## Comunicados"); dentro = 0; next }
    sec && /^### / { dentro = ($0 == "### Frente " n); next }
    sec && dentro { print }' "$1"
}

# curto <dir> <ref>: sha curto de uma ref.
curto() { git -C "$1" rev-parse --short "$2"; }

P=051226-9-pedido-de-teste
AG=051226-1432
PRUMO_AGORA=$AG
export PRUMO_AGORA

# ---- comunicar: o id de data, hora e frente completa; a linha casa com a regex do AC-905 ----
R=$T/c1
montar "$R" 2
frentes "$R" frente "$P" 1 > /dev/null
PRUMO_AGORA=$AG
saida=$(frentes "$R" comunicar "$P.2" "o contrato muda, veja src/pedidos/criar.ts:10")
cod=$?
confere comunicar 0 "$cod"
confere comunicar "C-$AG-$P.1" "$saida"
casa comunicar '^- \*\*C-[0-9]{6}-[0-9]{4}-[a-z0-9-]+\.1 → [a-z0-9-]+\.2:\*\*' "$R/docs/plans/$P.md"
base=$(curto "$R" "$(git -C "$R" merge-base HEAD origin/desenv)")
casa comunicar "^- \\*\\*C-$AG-$P\\.1 → $P\\.2:\\*\\* @$base o contrato muda, veja src/pedidos/criar\\.ts:10\$" "$R/docs/plans/$P.md"
# comunicar-id-frente-completa: o id termina na frente completa.
case $saida in *"-$P.1") ok ;; *) falha comunicar-id-frente-completa "id sem a frente completa: $saida" ;; esac

# ---- mesmo-minuto: a mesma frente, no mesmo minuto, ganha b e c ----
saida=$(frentes "$R" comunicar "$P.2" "segundo achado")
confere mesmo-minuto "C-$AG-$P.1b" "$saida"
case $saida in *.1b) ok ;; *) falha mesmo-minuto "o segundo id não termina em .1b: $saida" ;; esac
saida=$(frentes "$R" comunicar todas "terceiro achado")
confere mesmo-minuto "C-$AG-$P.1c" "$saida"

# ---- comunicar-na-subsecao: a entrada nasce sob ### Frente 1, e só nela ----
sub1=$(sub_comunicados "$R/docs/plans/$P.md" 1)
contem comunicar-na-subsecao "C-$AG-$P.1 → $P.2:" "$sub1"
contem comunicar-na-subsecao "C-$AG-$P.1b → $P.2:" "$sub1"
contem comunicar-na-subsecao "C-$AG-$P.1c → todas:" "$sub1"
confere comunicar-na-subsecao "" "$(sub_comunicados "$R/docs/plans/$P.md" 0)"
confere comunicar-na-subsecao "" "$(sub_comunicados "$R/docs/plans/$P.md" 2)"
# As três linhas ficam juntas, sem linha em branco entre elas, e a seção Execução não é tocada.
confere comunicar-na-subsecao 3 "$(printf '%s\n' "$sub1" | grep -c '^- \*\*C-')"
nao_contem comunicar-na-subsecao "C-$AG" "$(awk '/^## Execução/ { s = 1 } s' "$R/docs/plans/$P.md")"

# mesmo caso e fechado vão sob a subseção de quem escreve (a frente 2 escreve sob ### Frente 2)
frentes "$R" frente "$P" 2 > /dev/null
PRUMO_AGORA=051226-1433
saida=$(frentes "$R" comunicar --mesmo "C-$AG-$P.1" "isto também me pega")
confere comunicar-na-subsecao-mesmo "C-$AG-$P.1" "$saida"
saida=$(frentes "$R" comunicar --fechado "C-$AG-$P.1" "resolvido no commit abc")
confere comunicar-na-subsecao-fechado "C-$AG-$P.1" "$saida"
sub2=$(sub_comunicados "$R/docs/plans/$P.md" 2)
contem comunicar-na-subsecao-mesmo "- **mesmo caso: C-$AG-$P.1 · 05/12/2026:** @$base isto também me pega" "$sub2"
contem comunicar-na-subsecao-fechado "- **fechado: C-$AG-$P.1 · 05/12/2026:** @$base resolvido no commit abc" "$sub2"
nao_contem comunicar-na-subsecao-mesmo "mesmo caso" "$(sub_comunicados "$R/docs/plans/$P.md" 1)"

# ---- comunicados: o caso aparece uma vez e some na segunda leitura ----
R=$T/c2
montar "$R" 2
frentes "$R" frente "$P" 1 > /dev/null
PRUMO_AGORA=$AG
frentes "$R" comunicar "$P.2" "um achado, src/a.ts:3" > /dev/null
# a frente 1 não vê o que ela mesma escreveu, nem o que não é para ela
PRUMO_AGORA=051226-1500
saida=$(frentes "$R" comunicados)
confere comunicados-do-autor "sem comunicados novos" "$saida"
frentes "$R" frente "$P" 2 > /dev/null
saida=$(frentes "$R" comunicados)
cod=$?
confere comunicados 0 "$cod"
confere comunicados 1 "$(printf '%s\n' "$saida" | grep -c "^C-$AG-$P.1 → $P.2: ")"
contem comunicados "um achado, src/a.ts:3" "$saida"
saida=$(frentes "$R" comunicados)
cod=$?
confere comunicados-segunda-leitura "sem comunicados novos" "$saida"
confere comunicados-segunda-leitura 0 "$cod"
# só o mais novo que a marca volta: a frente 1 escreve outro, a 2 lê com a marca de 15:00
frentes "$R" frente "$P" 1 > /dev/null
PRUMO_AGORA=051226-1501
id2=$(frentes "$R" comunicar "$P.2" "outro achado")
frentes "$R" frente "$P" 2 > /dev/null
sed 's/^lido: .*/lido: 051226-1500/' "$R/.git/prumo-frente" > "$R/.git/prumo-frente.t"
mv "$R/.git/prumo-frente.t" "$R/.git/prumo-frente"
PRUMO_AGORA=051226-1502
saida=$(frentes "$R" comunicados)
contem comunicados-mais-novo "$id2 → $P.2: " "$saida"
nao_contem comunicados-mais-novo "um achado" "$saida"
contem comunicados-marca "lido: 051226-1502" "$(frentes "$R" frente)"
# registro novo (marca mais antiga): o caso de 14:32 também aparece
frentes "$R" frente "$P" 1 > /dev/null
frentes "$R" frente "$P" 2 > /dev/null
contem comunicados-registro-novo "um achado, src/a.ts:3" "$(frentes "$R" comunicados)"

# ---- todas, mesmo caso e fechado na leitura ----
R=$T/c3
montar "$R" 2
frentes "$R" frente "$P" 1 > /dev/null
PRUMO_AGORA=$AG
id=$(frentes "$R" comunicar todas "mudei o contrato")
confere comunicar-todas "C-$AG-$P.1" "$id"
frentes "$R" frente "$P" 2 > /dev/null
PRUMO_AGORA=051226-1433
frentes "$R" comunicar --mesmo "$id" "isto também me pega" > /dev/null
confere comunicar-mesmo 0 "$?"
frentes "$R" frente "$P" 0 > /dev/null
PRUMO_AGORA=051226-1500
saida=$(frentes "$R" comunicados)
confere comunicados-todas 1 "$(printf '%s\n' "$saida" | grep -c "^$id → todas: ")"
contem comunicados-mesmo-caso "  mesmo caso · 05/12/2026: @" "$saida"
contem comunicados-mesmo-caso "isto também me pega" "$saida"
frentes "$R" frente "$P" 2 > /dev/null
PRUMO_AGORA=051226-1501
saida=$(frentes "$R" comunicar --fechado "$id" "feito")
confere comunicar-fechado 0 "$?"
frentes "$R" frente "$P" 0 > /dev/null
PRUMO_AGORA=051226-1600
saida=$(frentes "$R" comunicados)
confere comunicados-fechado "sem comunicados novos" "$saida"
# id que não existe: saída 2, e nada gravado
commitar "$R" "comunicados"
frentes "$R" frente "$P" 1 > /dev/null
frentes "$R" comunicar --mesmo C-010101-0101-nada.1 "x" > /dev/null
confere comunicar-id-inexistente 2 "$?"
frentes "$R" comunicar --fechado C-010101-0101-nada.1 "x" > /dev/null
confere comunicar-id-inexistente 2 "$?"
confere comunicar-id-inexistente "" "$(git -C "$R" status --short)"

# ---- comunicar-feature-sem-data: a frente é o nome da feature, sem data (AC-928) ----
R=$T/c4
novo_repo "$R" Ana
F=pedido-sem-data
vivo 2 pendente pendente pendente > "$R/spec/features/$F.md"
commitar "$R" "feature"
origin_de "$R"
saida=$(frentes "$R" frente "$F" 1)
confere comunicar-feature-sem-data "frente $F.1 (plano $F)" "$saida"
PRUMO_AGORA=$AG
saida=$(frentes "$R" comunicar "$F.2" "achado da feature")
confere comunicar-feature-sem-data 0 "$?"
confere comunicar-feature-sem-data "C-$AG-$F.1" "$saida"
casa comunicar-feature-sem-data '^- \*\*C-[0-9]{6}-[0-9]{4}-[a-z0-9-]+\.1 → [a-z0-9-]+\.2:\*\*' "$R/spec/features/$F.md"
contem comunicar-feature-sem-data "C-$AG-$F.1 → $F.2:" "$(sub_comunicados "$R/spec/features/$F.md" 1)"

# ---- comunicar-destino-invalido: o destino é frente aberta completa ou todas ----
R=$T/c5
montar "$R" 2
frentes "$R" frente "$P" 1 > /dev/null
frentes "$R" comunicar 2 "x" > /dev/null
confere comunicar-destino-invalido 2 "$?"
frentes "$R" comunicar "$P.7" "x" > /dev/null
confere comunicar-destino-invalido 2 "$?"
frentes "$R" comunicar 051226-1-outro.1 "x" > /dev/null
confere comunicar-destino-invalido 2 "$?"
frentes "$R" comunicar "$P" "x" > /dev/null
confere comunicar-destino-invalido 2 "$?"
frentes "$R" comunicar "$P.2" > /dev/null
confere comunicar-sem-texto 2 "$?"
frentes "$R" comunicar > /dev/null
confere comunicar-sem-argumento 2 "$?"
confere comunicar-destino-invalido "" "$(git -C "$R" status --short)"
# frente já concluída não é frente aberta
vivo 2 pendente pendente concluida > "$R/docs/plans/$P.md"
frentes "$R" comunicar "$P.2" "x" > /dev/null
confere comunicar-destino-fechado 2 "$?"
frentes "$R" comunicar "$P.0" "x" > /dev/null
confere comunicar-destino-aberto 0 "$?"

# ---- comunicar-sem-frente e registro de plano fechado ----
R=$T/c6
montar "$R" 2
saida=$(frentes "$R" comunicar todas "x")
confere comunicar-sem-frente 1 "$?"
contem comunicar-sem-frente "sem frente gravada" "$saida"
saida=$(frentes "$R" comunicados)
confere comunicados-sem-frente 1 "$?"
contem comunicados-sem-frente "sem frente gravada" "$saida"
frentes "$R" frente "$P" 1 > /dev/null
vivo 2 concluida concluida concluida > "$R/docs/plans/$P.md"
antes=$(cat "$R/docs/plans/$P.md")
saida=$(frentes "$R" comunicar todas "x")
confere comunicar-plano-fechado 1 "$?"
contem comunicar-plano-fechado "sem frente gravada" "$saida"
confere comunicar-plano-fechado "$antes" "$(cat "$R/docs/plans/$P.md")"

# ---- um dev só não é exigido; a frente é o plano e a entrada fica direto sob ## Comunicados ----
R=$T/c7
P1=051226-8-um-dev-so
novo_repo "$R" Ana
vivo 1 pendente > "$R/docs/plans/$P1.md"
commitar "$R" "plano"
origin_de "$R"
saida=$(frentes "$R" comunicados)
confere comunicados-um-dev 0 "$?"
confere comunicados-um-dev "sem comunicados novos" "$saida"
frentes "$R" frente "$P1" > /dev/null
PRUMO_AGORA=$AG
saida=$(frentes "$R" comunicar todas "aviso do dev só")
confere comunicar-um-dev 0 "$?"
confere comunicar-um-dev "C-$AG-$P1" "$saida"
contem comunicar-um-dev "- **C-$AG-$P1 → todas:** @" "$(awk '/^## Comunicados/ { s = 1; next } /^## / { s = 0 } s' "$R/docs/plans/$P1.md")"
# registro de um plano que já fechou, com um dev só: o comunicados não pede frente (AC-912)
vivo 1 concluida > "$R/docs/plans/$P1.md"
saida=$(frentes "$R" comunicados)
confere comunicados-um-dev-plano-fechado 0 "$?"
confere comunicados-um-dev-plano-fechado "sem comunicados novos" "$saida"

# ---- comunicar-secao-ausente: o plano sem ## Comunicados ganha a seção e a subseção ----
R=$T/c8
montar "$R" 2
plano_md 2 pendente pendente pendente > "$R/docs/plans/$P.md"
frentes "$R" frente "$P" 1 > /dev/null
PRUMO_AGORA=$AG
frentes "$R" comunicar "$P.2" "sem seção" > /dev/null
confere comunicar-secao-ausente 0 "$?"
contem comunicar-secao-ausente "C-$AG-$P.1 → $P.2:" "$(sub_comunicados "$R/docs/plans/$P.md" 1)"
# subseção ausente dentro de ## Comunicados: ganha a subseção no fim da seção
{ plano_md 2 pendente pendente pendente; printf '\n## Comunicados\n\n### Frente 2\n\n## Execução\n'; } > "$R/docs/plans/$P.md"
frentes "$R" comunicar "$P.2" "sem subseção" > /dev/null
contem comunicar-subsecao-ausente "C-$AG-$P.1 → $P.2:" "$(sub_comunicados "$R/docs/plans/$P.md" 1)"
confere comunicar-subsecao-ausente "" "$(sub_comunicados "$R/docs/plans/$P.md" 2)"

# ---- texto com & \ | " $ e acento volta como foi dado ----
R=$T/c9
montar "$R" 2
frentes "$R" frente "$P" 1 > /dev/null
PRUMO_AGORA=$AG
estranho='a & b \n c | "d" $HOME ação'
frentes "$R" comunicar "$P.2" "$estranho" > /dev/null
contem comunicar-texto-estranho "$estranho" "$(sub_comunicados "$R/docs/plans/$P.md" 1)"

# ---- comunicar-com-commit: a base é o merge-base com origin/<integracao>, e não o HEAD ----
R=$T/c10
montar "$R" 2
frentes "$R" frente "$P" 1 > /dev/null
echo extra > "$R/extra.txt"
commitar "$R" "commit ainda não enviado"
base=$(curto "$R" "$(git -C "$R" merge-base HEAD origin/desenv)")
head=$(curto "$R" HEAD)
[ "$base" != "$head" ] && ok || falha comunicar-com-commit "o teste precisa de HEAD diferente da base"
PRUMO_AGORA=$AG
id=$(frentes "$R" comunicar "$P.2" "achado com commit")
confere comunicar-com-commit 0 "$?"
casa comunicar-com-commit "^- \\*\\*$id → $P\\.2:\\*\\* @$base achado com commit\$" "$R/docs/plans/$P.md"
casa comunicar-com-commit '^- \*\*C-[0-9]{6}-[0-9]{4}-[a-z0-9-]+\.1 → [a-z0-9-]+\.2:\*\* @[0-9a-f]{7,40} ' "$R/docs/plans/$P.md"
frentes "$R" comunicar --mesmo "$id" "soma" > /dev/null
confere comunicar-com-commit 0 "$?"
casa comunicar-com-commit "^- \\*\\*mesmo caso: $id · 05/12/2026:\\*\\* @$base soma\$" "$R/docs/plans/$P.md"
frentes "$R" comunicar --fechado "$id" "fechei" > /dev/null
confere comunicar-com-commit 0 "$?"
casa comunicar-com-commit "^- \\*\\*fechado: $id · 05/12/2026:\\*\\* @$base fechei\$" "$R/docs/plans/$P.md"
nao_contem comunicar-com-commit "@$head" "$(cat "$R/docs/plans/$P.md")"
# o commit citado já está na integração: qualquer frente o resolve, mesmo sem o HEAD local
git -C "$R" cat-file -e "$base:docs/plans/$P.md" 2> /dev/null && ok || falha comunicar-com-commit "git show $base:<arquivo> não resolve"
git -C "$R" merge-base --is-ancestor "$base" origin/desenv && ok || falha comunicar-com-commit "a base não está em origin/desenv"
# o fetch vem antes do merge-base: com a integração avançada em origin e o HEAD rebaseado sobre ela
# (objetos buscados por URL, sem tocar na ref origin/desenv), a base é o commit novo
R2=$T/c10-outro
git clone -q "$T/origin-c10.git" "$R2" 2> /dev/null
git -C "$R2" config user.name Caio
git -C "$R2" config user.email "dev@exemplo.test"
git -C "$R2" config commit.gpgsign false
git -C "$R2" checkout -q desenv 2> /dev/null
echo novo > "$R2/novo.txt"
commitar "$R2" "avanço da integração"
git -C "$R2" push -q origin HEAD:refs/heads/desenv 2> /dev/null
commitar "$R" "comunicados"
git -C "$R" fetch -q "$T/origin-c10.git" desenv:refs/heads/avanco 2> /dev/null
git -C "$R" rebase -q avanco 2> /dev/null
novo=$(curto "$R" avanco)
PRUMO_AGORA=051226-1433
frentes "$R" comunicar "$P.2" "depois do rebase" > /dev/null
casa comunicar-com-commit "^- \\*\\*C-051226-1433-$P\\.1 → $P\\.2:\\*\\* @$novo depois do rebase\$" "$R/docs/plans/$P.md"
git -C "$R" cat-file -e "$base:docs/plans/$P.md" 2> /dev/null && ok || falha comunicar-com-commit "depois do rebase o git show $base:<arquivo> não resolve"

# ---- comunicar-sem-ref: sem origin/<integracao> as três formas saem 1 e não gravam ----
R=$T/c11
novo_repo "$R" Ana
SEMENTE="- **C-051226-1000-$P.2 → $P.1:** @abc1234 semente"
vivo 2 pendente pendente pendente > "$R/docs/plans/$P.md"
SEMENTE=""
commitar "$R" "plano"
frentes "$R" frente "$P" 1 > /dev/null
PRUMO_AGORA=$AG
for forma in entrada mesmo fechado; do
  case $forma in
    entrada) saida=$(frentes "$R" comunicar "$P.2" "sem ref") ;;
    mesmo) saida=$(frentes "$R" comunicar --mesmo "C-051226-1000-$P.2" "sem ref") ;;
    fechado) saida=$(frentes "$R" comunicar --fechado "C-051226-1000-$P.2" "sem ref") ;;
  esac
  cod=$?
  confere "comunicar-sem-ref-$forma" 1 "$cod"
  contem "comunicar-sem-ref-$forma" "escreva integracao: no convencoes.md" "$saida"
  confere "comunicar-sem-ref-$forma" "" "$(git -C "$R" diff -- docs/plans)"
  confere "comunicar-sem-ref-$forma" "" "$(git -C "$R" status --short)"
done
# origin sem a branch de integração (integracao: main, e só a desenv foi enviada): o mesmo
origin_de "$R"
mkdir -p "$R/spec"
printf '## Commit e release\n\nintegracao: main\n' > "$R/spec/convencoes.md"
commitar "$R" "convencoes"
for forma in entrada mesmo fechado; do
  case $forma in
    entrada) saida=$(frentes "$R" comunicar "$P.2" "sem a main") ;;
    mesmo) saida=$(frentes "$R" comunicar --mesmo "C-051226-1000-$P.2" "sem a main") ;;
    fechado) saida=$(frentes "$R" comunicar --fechado "C-051226-1000-$P.2" "sem a main") ;;
  esac
  confere "comunicar-sem-ref-main-$forma" 1 "$?"
  contem "comunicar-sem-ref-main-$forma" "escreva integracao: no convencoes.md" "$saida"
  confere "comunicar-sem-ref-main-$forma" "" "$(git -C "$R" status --short)"
done
# com a ref no lugar, as três gravam
git -C "$R" push -q origin HEAD:refs/heads/main 2> /dev/null
frentes "$R" comunicar "$P.2" "com a main" > /dev/null
confere comunicar-com-ref-main 0 "$?"
frentes "$R" comunicar --mesmo "C-051226-1000-$P.2" "com a main" > /dev/null
confere comunicar-com-ref-main 0 "$?"
frentes "$R" comunicar --fechado "C-051226-1000-$P.2" "com a main" > /dev/null
confere comunicar-com-ref-main 0 "$?"

# ---- comunicar-relogio: sem PRUMO_AGORA o id vem do relógio da máquina ----
R=$T/c12
montar "$R" 2
frentes "$R" frente "$P" 1 > /dev/null
unset PRUMO_AGORA
saida=$(frentes "$R" comunicar "$P.2" "no relógio")
confere comunicar-relogio 0 "$?"
printf '%s\n' "$saida" | grep -Eq "^C-[0-9]{6}-[0-9]{4}-$P\\.1\$" && ok || falha comunicar-relogio "id fora do formato: $saida"
PRUMO_AGORA=$AG
export PRUMO_AGORA

# ---- dono: plano, tarefa e frente; compartilhado sai 3; sem dono sai 1 ----
R=$T/d1
montar "$R" 2
saida=$(frentes "$R" dono src/pedidos/criar.ts)
confere dono 0 "$?"
confere dono "$P T-002 $P.1" "$saida"
saida=$(frentes "$R" dono src/types/pedido.ts)
confere dono-frente-0 "$P T-001 $P.0" "$saida"
saida=$(frentes "$R" dono ./src//relatorio/../relatorio/relatorio.ts)
confere dono-caminho-normalizado "$P T-003 $P.2" "$saida"
saida=$(frentes "$R" dono "$R/src/relatorio/relatorio.ts")
confere dono-caminho-absoluto "$P T-003 $P.2" "$saida"
mkdir -p "$R/src/pedidos"
saida=$(cd "$R/src" && sh ../spec/_fontes/frentes.sh dono pedidos/criar.ts 2>&1)
confere dono-de-subpasta "$P T-002 $P.1" "$saida"
saida=$(frentes "$R" dono src/outro.ts)
cod=$?
confere dono-sem-dono "sem dono" "$saida"
confere dono-sem-dono 1 "$cod"
frentes "$R" dono > /dev/null
confere dono-sem-argumento 2 "$?"
# tarefa concluída não tem dono
vivo 2 pendente concluida pendente > "$R/docs/plans/$P.md"
saida=$(frentes "$R" dono src/pedidos/criar.ts)
cod=$?
confere dono-concluida "sem dono" "$saida"
confere dono-concluida 1 "$cod"
# um dev só: a frente é o próprio plano
R=$T/d2
novo_repo "$R" Ana
vivo 1 pendente > "$R/docs/plans/$P1.md"
saida=$(frentes "$R" dono src/types/pedido.ts)
confere dono-um-dev "$P1 T-001 $P1" "$saida"
# compartilhado: o arquivo em compartilhados: dos dois planos
R=$T/d3
novo_repo "$R" Ana
vivo 2 pendente pendente pendente \
  | awk '/^justificativa:/ { print "compartilhados: src/comum.ts" } { print }' \
  | sed 's|^- escreve: src/pedidos/criar.ts$|- escreve: src/pedidos/criar.ts, src/comum.ts|' > "$R/docs/plans/$P.md"
P2=051226-7-segundo-plano
cat > "$R/docs/plans/$P2.md" << EOF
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

### T-101 — Comum [pendente]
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
EOF
saida=$(frentes "$R" dono src/comum.ts)
cod=$?
confere dono-compartilhado "compartilhado" "$saida"
confere dono-compartilhado 3 "$cod"
saida=$(frentes "$R" dono src/segundo.ts)
confere dono-do-outro-plano "$P2 T-101 $P2" "$saida"
saida=$(frentes "$R" dono src/pedidos/criar.ts)
confere dono-do-primeiro-plano "$P T-002 $P.1" "$saida"

printf '%d caso(s): %d passaram, %d falharam\n' "$((passou + falhou))" "$passou" "$falhou"
[ "$falhou" -eq 0 ] && exit 0
printf '%s' "$falhas"
exit 1
