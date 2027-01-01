#!/bin/sh
# Harness do comunicar, do comunicados, do dono e da ajuda (comunicados.sh, dono.sh e uso.sh, pelo frentes.sh).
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
unset PRUMO_ATALHO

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

# chegar <plano> <n> <linha>: a linha de outra frente entra sob a "### Frente <n>", como num pull.
chegar() {
  LINHA=$3 awk -v n="$2" '{ print } /^## / { sec = ($0 == "## Comunicados") }
    sec && $0 == ("### Frente " n) { print ""; print ENVIRON["LINHA"] }' "$1" > "$1.chegou"
  mv "$1.chegou" "$1"
}

# vistos <dir>: a linha `vistos:` do registro. chave <linha>: a chave dela.
vistos() { grep '^vistos:' "$1/.git/prumo-frente"; }
chave() { printf '%s\n' "$1" | cksum | awk '{ print $1 "." $2 }'; }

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

# ---- comunicados: o caso aparece uma vez e não se repete ----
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
confere comunicados-nao-repete "sem comunicados novos" "$saida"
confere comunicados-nao-repete 0 "$cod"
# regravar a mesma frente não traz de volta
frentes "$R" frente "$P" 2 > /dev/null
confere comunicados-nao-repete "sem comunicados novos" "$(frentes "$R" comunicados)"
confere comunicados-nao-repete 1 "$(grep -c '^vistos: [0-9]*\.[0-9]*$' "$R/.git/prumo-frente")"
nao_contem comunicados-nao-repete "vistos:" "$(frentes "$R" frente)"
# outra frente começa sem nada visto: o caso de 14:32 volta a aparecer
frentes "$R" frente "$P" 1 > /dev/null
frentes "$R" frente "$P" 2 > /dev/null
contem comunicados-registro-novo "um achado, src/a.ts:3" "$(frentes "$R" comunicados)"

# ---- comunicados-chega-tarde: escrito antes da última leitura, recebido depois dela ----
R=$T/c2t
montar "$R" 2
frentes "$R" frente "$P" 2 > /dev/null
PRUMO_AGORA=051226-1015
confere comunicados-chega-tarde "sem comunicados novos" "$(frentes "$R" comunicados)"
tarde="- **C-051226-1000-$P.1 → $P.2:** @abc1234 o contrato mudou"
chegar "$R/docs/plans/$P.md" 1 "$tarde"
PRUMO_AGORA=051226-1035
saida=$(frentes "$R" comunicados)
confere comunicados-chega-tarde "C-051226-1000-$P.1 → $P.2: @abc1234 o contrato mudou" "$saida"
# a chave é a do cksum da linha, e o CR ou o espaço no fim não fazem linha nova
confere comunicados-chega-tarde "vistos: $(chave "$tarde")" "$(vistos "$R")"
awk -v a="$tarde" '$0 == a { $0 = $0 " \r" } { print }' "$R/docs/plans/$P.md" > "$R/docs/plans/$P.md.t"
mv "$R/docs/plans/$P.md.t" "$R/docs/plans/$P.md"
confere comunicados-nao-repete "sem comunicados novos" "$(frentes "$R" comunicados)"

# ---- comunicados-mesmo-caso-novo: o recado já visto volta como contexto, só com o que é novo ----
R=$T/c2m
montar "$R" 2
frentes "$R" frente "$P" 2 > /dev/null
id=C-051226-1000-$P.1
chegar "$R/docs/plans/$P.md" 1 "- **$id → $P.2:** @abc1234 o contrato mudou"
chegar "$R/docs/plans/$P.md" 0 "- **mesmo caso: $id · 05/12/2026:** @abc1234 primeiro a somar"
saida=$(frentes "$R" comunicados)
contem comunicados-mesmo-caso-novo "primeiro a somar" "$saida"
chegar "$R/docs/plans/$P.md" 0 "- **mesmo caso: $id · 05/12/2026:** @abc1234 segundo a somar"
saida=$(frentes "$R" comunicados)
confere comunicados-mesmo-caso-novo "$id → $P.2: @abc1234 o contrato mudou
  mesmo caso · 05/12/2026: @abc1234 segundo a somar" "$saida"
confere comunicados-mesmo-caso-novo "sem comunicados novos" "$(frentes "$R" comunicados)"

# ---- comunicados-resposta-ao-meu: quem escreveu vê o "mesmo caso" do outro, e não o que ele gravou ----
R=$T/c2r
montar "$R" 2
frentes "$R" frente "$P" 1 > /dev/null
PRUMO_AGORA=$AG
id=$(frentes "$R" comunicar "$P.2" "a pergunta")
base=$(curto "$R" "$(git -C "$R" merge-base HEAD origin/desenv)")
# comunicar, nas três formas, marca o que gravou
minha="- **$id → $P.2:** @$base a pergunta"
confere comunicados-resposta-ao-meu "vistos: $(chave "$minha")" "$(vistos "$R")"
# sem nada visto (foi a outra frente e voltou), o meu recado que ninguém respondeu não volta
frentes "$R" frente "$P" 2 > /dev/null
frentes "$R" frente "$P" 1 > /dev/null
confere comunicados-resposta-ao-meu "sem comunicados novos" "$(frentes "$R" comunicados)"
frentes "$R" comunicar --mesmo "$id" "um detalhe meu" > /dev/null
contem comunicados-resposta-ao-meu " $(chave "- **mesmo caso: $id · 05/12/2026:** @$base um detalhe meu")" "$(vistos "$R")"
confere comunicados-resposta-ao-meu "sem comunicados novos" "$(frentes "$R" comunicados)"
chegar "$R/docs/plans/$P.md" 2 "- **mesmo caso: $id · 05/12/2026:** @abc1234 a resposta"
saida=$(frentes "$R" comunicados)
confere comunicados-resposta-ao-meu "$id → $P.2: @$base a pergunta
  mesmo caso · 05/12/2026: @abc1234 a resposta" "$saida"
confere comunicados-resposta-ao-meu "sem comunicados novos" "$(frentes "$R" comunicados)"
frentes "$R" comunicar --fechado "$id" "feito" > /dev/null
contem comunicados-resposta-ao-meu " $(chave "- **fechado: $id · 05/12/2026:** @$base feito")" "$(vistos "$R")"

# ---- comunicados-registro-antigo: sem `vistos:`, o aberto aparece uma vez, e a marca antiga sai ----
R=$T/c2a
montar "$R" 2
frentes "$R" frente "$P" 2 > /dev/null
chegar "$R/docs/plans/$P.md" 1 "- **C-051226-1000-$P.1 → $P.2:** @abc1234 o contrato mudou"
printf 'plano: docs/plans/%s.md\nfrente: %s.2\nlido: 311299-2359\ndev: Ana\n' "$P" "$P" > "$R/.git/prumo-frente"
contem comunicados-registro-antigo "o contrato mudou" "$(frentes "$R" comunicados)"
confere comunicados-registro-antigo "sem comunicados novos" "$(frentes "$R" comunicados)"
confere comunicados-registro-antigo "plano frente dev vistos " "$(sed 's/:.*//' "$R/.git/prumo-frente" | tr '\n' ' ')"

# ---- comunicados-fechado-avisa-uma-vez: o fechamento responde a quem já viu o recado ----
R=$T/c2f
montar "$R" 2
# um registro por lado, no mesmo plano: trocar o arquivo é trocar de checkout
reg=$R/.git/prumo-frente
usar() { cp "$T/c2f.$1" "$reg"; }
guardar() { cp "$reg" "$T/c2f.$1"; }
PRUMO_AGORA=$AG
frentes "$R" frente "$P" 1 > /dev/null
id=$(frentes "$R" comunicar todas "quem usa o contrato?")
guardar autor
frentes "$R" frente "$P" 0 > /dev/null
guardar nunca-viu
contem comunicados-fechado-avisa-uma-vez "quem usa o contrato?" "$(frentes "$R" comunicados)"
guardar leitor
frentes "$R" frente "$P" 2 > /dev/null
contem comunicados-fechado-avisa-uma-vez "quem usa o contrato?" "$(frentes "$R" comunicados)"
base=$(curto "$R" "$(git -C "$R" merge-base HEAD origin/desenv)")
frentes "$R" comunicar --fechado "$id" "ninguém usa" > /dev/null
confere comunicados-fechado-avisa-uma-vez "sem comunicados novos" "$(frentes "$R" comunicados)"
aviso="$id → todas: @$base quem usa o contrato?
  fechado · 05/12/2026: @$base ninguém usa"
for lado in autor leitor; do
  usar "$lado"
  confere comunicados-fechado-avisa-uma-vez "$aviso" "$(frentes "$R" comunicados)"
  confere comunicados-fechado-avisa-uma-vez "sem comunicados novos" "$(frentes "$R" comunicados)"
done
usar nunca-viu
confere comunicados-fechado-avisa-uma-vez "sem comunicados novos" "$(frentes "$R" comunicados)"
printf 'plano: docs/plans/%s.md\nfrente: %s.0\nlido: 010100-0000\ndev: Ana\n' "$P" "$P" > "$reg"
confere comunicados-fechado-avisa-uma-vez "sem comunicados novos" "$(frentes "$R" comunicados)"

# ---- comunicados-caminho-com-espaco: a pasta do projeto tem espaço e colchete ----
# A vizinha `pasta 1` casaria com `pasta [1]` se o caminho do plano fosse tratado como curinga.
mkdir -p "$T/pasta 1/docs/plans"
vivo 2 pendente pendente pendente > "$T/pasta 1/docs/plans/$P.md"
R="$T/pasta [1]"
montar "$R" 2
frentes "$R" frente "$P" 1 > /dev/null
PRUMO_AGORA=$AG
saida=$(frentes "$R" comunicar "$P.2" "achado na pasta com espaco")
confere comunicados-caminho-com-espaco "C-$AG-$P.1" "$saida"
contem comunicados-caminho-com-espaco "achado na pasta com espaco" "$(sub_comunicados "$R/docs/plans/$P.md" 1)"
frentes "$R" frente "$P" 2 > /dev/null
contem comunicados-caminho-com-espaco "achado na pasta com espaco" "$(frentes "$R" comunicados)"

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

# ---- comunicar sem frente gravada: um dev e exatamente um plano aberto passa; dois planos abertos ou nenhum recusa ----
R=$T/c7b
novo_repo "$R" Ana
vivo 1 pendente > "$R/docs/plans/051226-8-um-dev-so.md"
commitar "$R" "plano"
origin_de "$R"
PRUMO_AGORA=$AG
saida=$(frentes "$R" comunicar todas "sem registro")
confere comunicar-um-plano-sem-registro 0 "$?"
confere comunicar-um-plano-sem-registro "C-$AG-051226-8-um-dev-so" "$saida"
vivo 1 pendente > "$R/docs/plans/051226-8-outro.md"
saida=$(frentes "$R" comunicar todas "dois planos")
confere comunicar-dois-planos-sem-registro 1 "$?"
contem comunicar-dois-planos-sem-registro "sem frente gravada" "$saida"
vivo 1 concluida > "$R/docs/plans/051226-8-outro.md"
vivo 1 concluida > "$R/docs/plans/051226-8-um-dev-so.md"
saida=$(frentes "$R" comunicar todas "nenhum aberto")
confere comunicar-nenhum-plano-aberto 1 "$?"

# ---- o ex-dono: comunicados e comunicar dizem com quem a frente está, com uma frente aberta só (C2) ----
R=$T/c-exdono
novo_repo "$R" Caio
vivo 2 pendente pendente pendente > "$R/docs/plans/$P.md"
commitar "$R" "plano"
origin_de "$R"
frentes "$R" frente "$P" 1 > /dev/null
vivo 2 concluida pendente concluida > "$R/docs/plans/$P.md"
awk '{ print } /^devs: 2$/ { print "dev_1: Ana" }' "$R/docs/plans/$P.md" > "$R/docs/plans/$P.novo" && mv -f "$R/docs/plans/$P.novo" "$R/docs/plans/$P.md"
commitar "$R" "Ana assume"
git -C "$R" push -q origin HEAD:refs/heads/desenv 2> /dev/null
git -C "$R" fetch -q origin 2> /dev/null
saida=$(frentes "$R" comunicados)
confere comunicados-ex-dono 1 "$?"
confere comunicados-ex-dono "sem frente gravada: a frente $P.1 está com Ana" "$saida"
antes=$(cat "$R/docs/plans/$P.md")
saida=$(frentes "$R" comunicar todas "x")
confere comunicar-ex-dono 1 "$?"
confere comunicar-ex-dono "sem frente gravada: a frente $P.1 está com Ana" "$saida"
confere comunicar-ex-dono "$antes" "$(cat "$R/docs/plans/$P.md")"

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

# ---- comunicar-integracao-neutra: `-`, linha sem valor, outra linha e sem o arquivo valem desenv ----
for v in traco vazio outra sem; do
  R=$T/c11-$v
  novo_repo "$R" Ana
  SEMENTE="- **C-051226-1000-$P.2 → $P.1:** @abc1234 semente"
  vivo 2 pendente pendente pendente > "$R/docs/plans/$P.md"
  SEMENTE=""
  mkdir -p "$R/spec"
  case $v in
    traco) printf '## Commit e release\n\nintegracao: -\n' > "$R/spec/convencoes.md" ;;
    vazio) printf '## Commit e release\n\nintegracao:\n' > "$R/spec/convencoes.md" ;;
    outra) printf '## Commit e release\n\nci: verde\n' > "$R/spec/convencoes.md" ;;
  esac
  commitar "$R" "plano"
  frentes "$R" frente "$P" 1 > /dev/null
  PRUMO_AGORA=$AG
  origin_de "$R"
  frentes "$R" comunicar "$P.2" "com a desenv" > /dev/null
  confere "comunicar-integracao-neutra-$v" 0 "$?"
  frentes "$R" comunicar --mesmo "C-051226-1000-$P.2" "com a desenv" > /dev/null
  confere "comunicar-integracao-neutra-$v" 0 "$?"
done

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

# ==== ci (T-913): o resultado do CI do último commit da frente ====
# O `gh` e o `sleep` são falsos, num PATH de teste: o `gh` só responde a
# `run list --commit <40 hexadecimais> --json status,conclusion` (falha com o sha curto, e qualquer
# outra chamada sai 99 e fica no registro); as respostas vêm de $GH_FALSO/r.<n>.{cod,out,err}, a
# n-ésima para a n-ésima chamada (a última repete). O `sleep` falso só registra o que lhe pediram: a
# espera é contada, não vivida. O `ci-sem-gh` roda num PATH sem `gh` (só as ferramentas do ci.sh).
mkdir -p "$T/bin" "$T/semgh"
GH_FALSO=$T/gh-falso
export GH_FALSO
cat > "$T/bin/gh" << 'EOF'
#!/bin/sh
d=${GH_FALSO:?}
printf '%s\n' "$*" >> "$d/chamadas"
if [ "${1:-}" != run ] || [ "${2:-}" != list ]; then
  echo "gh falso: chamada inesperada: $*" >&2
  exit 99
fi
shift 2
sha=""
json=""
while [ $# -gt 0 ]; do
  case $1 in
    --commit) sha=${2:-}; shift ;;
    --json) json=${2:-}; shift ;;
  esac
  shift
done
[ "$json" = "status,conclusion" ] || { echo "gh falso: --json inesperado ($json)" >&2; exit 98; }
ruim=nao
case $sha in
  "" | *[!0-9a-f]*) ruim=sim ;;
  *) [ "${#sha}" -eq 40 ] || ruim=sim ;;
esac
[ "$ruim" = nao ] || { echo "HTTP 422: o commit deve ter 40 hexadecimais ($sha)" >&2; exit 1; }
n=0
[ -f "$d/n" ] && read -r n < "$d/n"
n=$((n + 1))
echo "$n" > "$d/n"
[ "$sha" = "$(git rev-parse HEAD 2> /dev/null)" ] || { echo '[]'; exit 0; }
m=$n
while [ ! -f "$d/r.$m.cod" ] && [ "$m" -gt 1 ]; do m=$((m - 1)); done
[ -f "$d/r.$m.cod" ] || { echo "gh falso: sem resposta preparada" >&2; exit 97; }
cat "$d/r.$m.out"
cat "$d/r.$m.err" >&2
read -r c < "$d/r.$m.cod"
exit "$c"
EOF
cat > "$T/bin/sleep" << 'EOF'
#!/bin/sh
printf '%s\n' "${1:-}" >> "${GH_FALSO:?}/dormiu"
EOF
chmod +x "$T/bin/gh" "$T/bin/sleep"
# o PATH sem gh: só o que o ci.sh usa até achar que o gh falta (e o que o comando de teste usa)
for t in sh git awk dirname basename mktemp rm cat sed tr grep sort mkdir wc head; do
  p=$(command -v "$t") || continue
  case $p in /*) ln -s "$p" "$T/semgh/$t" ;; esac
done
SH=$(command -v sh)

gh_novo() {
  rm -rf "$GH_FALSO"
  mkdir -p "$GH_FALSO"
}
# gh_resp <n> <código> <saída> [<erro>]
gh_resp() {
  printf '%s' "$3" > "$GH_FALSO/r.$1.out"
  printf '%s' "${4:-}" > "$GH_FALSO/r.$1.err"
  printf '%s\n' "$2" > "$GH_FALSO/r.$1.cod"
}
# contar <arquivo>: as linhas do arquivo (0 se não existe).
contar() {
  if [ -f "$1" ]; then awk 'END { print NR + 0 }' "$1"; else echo 0; fi
}
leituras() { contar "$GH_FALSO/chamadas"; }
esperas() { contar "$GH_FALSO/dormiu"; }

CI_INT=1
CI_TETO=9
CI_PATH=""
# rodar_ci <dir> <argumentos do ci>: stdout e stderr juntos; o código é o do ci.
rodar_ci() {
  rd=$1
  shift
  (cd "$rd" && PATH="${CI_PATH:-$T/bin:$PATH}" PRUMO_CI_INTERVALO=$CI_INT PRUMO_CI_TETO=$CI_TETO \
    "$SH" spec/_fontes/frentes.sh ci "$@" 2>&1)
}

# linha_ci <dir> <valor>: a linha `ci:` do convencoes.md (cópia de fixture, no formato do item 11).
linha_ci() {
  mkdir -p "$1/spec"
  printf '# Convenções\n\n## Commit e release\n\nintegracao: desenv\nci: %s\n' "$2" > "$1/spec/convencoes.md"
}
# montar_ci <dir> <devs> <workflows: sim|nao> [<valor da linha ci:>]
montar_ci() {
  novo_repo "$1" Ana
  vivo "$2" pendente pendente pendente > "$1/docs/plans/$P.md"
  if [ "$3" = sim ]; then
    mkdir -p "$1/.github/workflows"
    printf 'name: ci\non: push\n' > "$1/.github/workflows/ci.yml"
    printf 'name: lint\non: push\n' > "$1/.github/workflows/lint.yml"
  fi
  if [ -n "${4:-}" ]; then linha_ci "$1" "$4"; fi
  commitar "$1" "plano"
  origin_de "$1"
}
# nao_enviado <dir>: um commit local que a origin não tem.
nao_enviado() {
  git -C "$1" commit -q --allow-empty -m "local, sem push"
}

VERDE='[{"conclusion":"success","status":"completed"}]'
PEND='[{"conclusion":"","status":"in_progress"}]'
VERM='[{"conclusion":"failure","status":"completed"}]'
REDE='erro de rede: api.github.com não respondeu
verifique a conexão e tente de novo'
MSG_REDE='ci: sem conferência (erro de rede: api.github.com não respondeu)'

R0=$T/ci0
montar_ci "$R0" 1 nao
R1=$T/ci1
montar_ci "$R1" 1 sim
R2=$T/ci2
montar_ci "$R2" 2 sim
C1=$(curto "$R1" HEAD)
C2=$(curto "$R2" HEAD)

# ---- o gh falso: só responde ao sha de 40 hexadecimais ----
gh_novo
gh_resp 1 0 "$VERDE"
(cd "$R1" && PATH="$T/bin:$PATH" gh run list --commit "$C1" --json status,conclusion > /dev/null 2>&1)
confere gh-falso-sha-curto 1 "$?"
(cd "$R1" && PATH="$T/bin:$PATH" gh auth status > /dev/null 2>&1)
confere gh-falso-so-run-list 99 "$?"
confere gh-falso-semgh "" "$(PATH="$T/semgh" command -v gh)"

# ---- ci-verde, ci-pendente, ci-vermelho e ci-sem-ci (AC-908) ----
gh_novo
gh_resp 1 0 "$VERDE"
saida=$(rodar_ci "$R1")
cod=$?
confere ci-verde "ci: verde ($C1)" "$saida"
confere ci-verde 0 "$cod"
confere ci-verde 0 "$(esperas)"
# ci-sha-completo: a chamada leva os 40 hexadecimais do HEAD, nunca o curto, e é a única ao gh
confere ci-sha-completo "run list --commit $(git -C "$R1" rev-parse HEAD) --json status,conclusion" "$(cat "$GH_FALSO/chamadas")"

gh_novo
gh_resp 1 0 "$PEND"
saida=$(rodar_ci "$R1")
cod=$?
confere ci-pendente "ci: pendente (sem espera)" "$saida"
confere ci-pendente 0 "$cod"
confere ci-pendente 0 "$(esperas)"

gh_novo
gh_resp 1 0 "$VERM"
saida=$(rodar_ci "$R1")
cod=$?
confere ci-vermelho "ci: vermelho ($C1)" "$saida"
confere ci-vermelho 1 "$cod"

# ci-sem-ci e ci-sem-workflows-sem-ci: sem a pasta .github/workflows e sem a linha ci:, é sem CI (o gh nem é chamado)
gh_novo
saida=$(rodar_ci "$R0")
cod=$?
confere ci-sem-ci "ci: sem CI" "$saida"
confere ci-sem-ci 0 "$cod"
confere ci-sem-workflows-sem-ci 0 "$(leituras)"

# ci-vermelho-um-dev: com um dev só, o vermelho sai 1 com uma linha só, com e sem --esperar, sem esperar
for modo in "" --esperar; do
  gh_novo
  gh_resp 1 0 "$VERM"
  saida=$(rodar_ci "$R1" $modo)
  cod=$?
  confere "ci-vermelho-um-dev $modo" "ci: vermelho ($C1)" "$saida"
  confere "ci-vermelho-um-dev $modo" 1 "$cod"
  confere "ci-vermelho-um-dev $modo" 1 "$(printf '%s\n' "$saida" | awk 'END { print NR }')"
  confere "ci-vermelho-um-dev $modo" 1 "$(leituras)"
  confere "ci-vermelho-um-dev $modo" 0 "$(esperas)"
done

# ci-pendente-uma-frente-nao-espera e ci-esperar-uma-frente: com uma frente, o --esperar não espera,
# sai 0 de imediato e não confere o envio (o HEAD, aqui, nem foi enviado)
U1=$T/ci-u1
montar_ci "$U1" 1 sim
nao_enviado "$U1"
CU1=$(curto "$U1" HEAD)
gh_novo
gh_resp 1 0 "$PEND"
saida=$(rodar_ci "$U1" --esperar)
cod=$?
confere ci-pendente-uma-frente-nao-espera "ci: pendente (sem espera)" "$saida"
confere ci-pendente-uma-frente-nao-espera 0 "$cod"
confere ci-esperar-uma-frente "ci: pendente (sem espera)" "$saida"
confere ci-esperar-uma-frente 0 "$cod"
confere ci-esperar-uma-frente 1 "$(leituras)"
confere ci-esperar-uma-frente 0 "$(esperas)"
# o ci simples também não confere o envio
gh_novo
gh_resp 1 0 "$VERDE"
confere ci-simples-nao-confere-envio "ci: verde ($CU1)" "$(rodar_ci "$U1")"

# ---- a linha ci: com comando decide antes do gh (AC-908) ----
RC=$T/ci-cmd
montar_ci "$RC" 1 sim
CC=$(curto "$RC" HEAD)
gh_novo
gh_resp 1 0 "$VERM"
linha_ci "$RC" "exit 0"
saida=$(rodar_ci "$RC")
cod=$?
confere ci-comando-verde "ci: verde ($CC)" "$saida"
confere ci-comando-verde 0 "$cod"
linha_ci "$RC" "exit 3"
saida=$(rodar_ci "$RC")
cod=$?
confere ci-comando-pendente "ci: pendente (sem espera)" "$saida"
confere ci-comando-pendente 0 "$cod"
linha_ci "$RC" "exit 2"
saida=$(rodar_ci "$RC")
cod=$?
confere ci-comando-vermelho "ci: vermelho ($CC)" "$saida"
confere ci-comando-vermelho 1 "$cod"
# ci-comando-antes-do-gh: com .github/workflows/ e o gh (vermelho) à mão, o comando decide e o gh não é chamado
confere ci-comando-antes-do-gh 0 "$(leituras)"
# ci: - diz sem CI, mesmo com .github/workflows/ e com o gh vermelho
linha_ci "$RC" "-"
saida=$(rodar_ci "$RC")
cod=$?
confere ci-comando-sem-ci "ci: sem CI" "$saida"
confere ci-comando-sem-ci 0 "$cod"
confere ci-comando-antes-do-gh 0 "$(leituras)"
# o comando, com o gh fora do PATH: vale antes do gh (nada de `sem gh`)
linha_ci "$RC" "exit 0"
CI_PATH=$T/semgh
saida=$(rodar_ci "$RC")
CI_PATH=""
confere ci-comando-antes-do-gh "ci: verde ($CC)" "$saida"

# ---- ci-esperar-teto: sempre pendente, sai 4, uma linha, leituras = teto / intervalo (AC-929) ----
gh_novo
gh_resp 1 0 "$PEND"
saida=$(rodar_ci "$R2" --esperar)
cod=$?
confere ci-esperar-teto "ci: pendente ($C2)" "$saida"
confere ci-esperar-teto 4 "$cod"
confere ci-esperar-teto 9 "$(leituras)"
confere ci-esperar-teto 8 "$(esperas)"
confere ci-esperar-teto 1 "$(sort -u "$GH_FALSO/dormiu")"
# intervalo e teto vêm das variáveis: de 3 em 3 até 12 são 4 leituras
gh_novo
gh_resp 1 0 "$PEND"
CI_INT=3
CI_TETO=12
saida=$(rodar_ci "$R2" --esperar)
cod=$?
CI_INT=1
CI_TETO=9
confere ci-esperar-teto-intervalo "ci: pendente ($C2)" "$saida"
confere ci-esperar-teto-intervalo 4 "$cod"
confere ci-esperar-teto-intervalo 4 "$(leituras)"
confere ci-esperar-teto-intervalo 3 "$(sort -u "$GH_FALSO/dormiu")"
# o padrão é 60 e 540: 9 leituras e 8 esperas de 60 (o sleep é o falso)
gh_novo
gh_resp 1 0 "$PEND"
saida=$(cd "$R2" && PATH="$T/bin:$PATH" "$SH" spec/_fontes/frentes.sh ci --esperar 2>&1)
cod=$?
confere ci-esperar-teto-padrao 4 "$cod"
confere ci-esperar-teto-padrao 9 "$(leituras)"
confere ci-esperar-teto-padrao 60 "$(sort -u "$GH_FALSO/dormiu")"

# ci --longo (T-4006): com --longo o teto padrão é 6600 s, 110 leituras e 109 esperas de 60; PRUMO_CI_TETO vence
gh_novo
gh_resp 1 0 "$PEND"
saida=$(cd "$R2" && PATH="$T/bin:$PATH" PRUMO_CI_INTERVALO='' PRUMO_CI_TETO='' "$SH" spec/_fontes/frentes.sh ci --esperar --longo 2>&1)
cod=$?
confere ci-longo-teto-padrao 4 "$cod"
confere ci-longo-teto-padrao 110 "$(leituras)"
confere ci-longo-teto-padrao 109 "$(esperas)"
confere ci-longo-teto-padrao 60 "$(sort -u "$GH_FALSO/dormiu")"
gh_novo
gh_resp 1 0 "$PEND"
saida=$(cd "$R2" && PATH="$T/bin:$PATH" PRUMO_CI_INTERVALO=1 PRUMO_CI_TETO=9 "$SH" spec/_fontes/frentes.sh ci --fechar --longo 2>&1)
cod=$?
confere ci-longo-teto-env-vence 4 "$cod"
confere ci-longo-teto-env-vence 9 "$(leituras)"
confere ci-longo-teto-env-vence 8 "$(esperas)"
saida=$(cd "$R2" && PATH="$T/bin:$PATH" "$SH" spec/_fontes/frentes.sh ci --longo 2>&1)
cod=$?
confere ci-longo-sozinho 2 "$cod"

# ci-esperar-verde-cedo: pendente, pendente, verde: sai 0 na terceira leitura
gh_novo
gh_resp 1 0 "$PEND"
gh_resp 2 0 "$PEND"
gh_resp 3 0 "$VERDE"
saida=$(rodar_ci "$R2" --esperar)
cod=$?
confere ci-esperar-verde-cedo "ci: verde ($C2)" "$saida"
confere ci-esperar-verde-cedo 0 "$cod"
confere ci-esperar-verde-cedo 3 "$(leituras)"
confere ci-esperar-verde-cedo 2 "$(esperas)"
# vermelho no meio da espera: sai 1 na hora
gh_novo
gh_resp 1 0 "$PEND"
gh_resp 2 0 "$VERM"
saida=$(rodar_ci "$R2" --esperar)
cod=$?
confere ci-esperar-vermelho-cedo "ci: vermelho ($C2)" "$saida"
confere ci-esperar-vermelho-cedo 1 "$cod"
confere ci-esperar-vermelho-cedo 2 "$(leituras)"

# ---- ci-todos-os-runs: o JSON do gh se lê em sh, sem jq, run a run (AC-942) ----
gh_novo
gh_resp 1 0 '[{"conclusion":"success","status":"completed"},{"conclusion":"skipped","status":"completed"},{"conclusion":"neutral","status":"completed"},{"conclusion":"success","status":"completed"}]'
saida=$(rodar_ci "$R1")
cod=$?
confere ci-todos-os-runs-verde "ci: verde ($C1)" "$saida"
confere ci-todos-os-runs-verde 0 "$cod"
# ci-run-falho-vermelho: um falho com outro rodando, vermelho antes de pendente
gh_novo
gh_resp 1 0 '[{"conclusion":"success","status":"completed"},{"conclusion":"","status":"in_progress"},{"conclusion":"failure","status":"completed"}]'
saida=$(rodar_ci "$R1")
cod=$?
confere ci-run-falho-vermelho "ci: vermelho ($C1)" "$saida"
confere ci-run-falho-vermelho 1 "$cod"
# ci-run-pendente: um sucesso e um que não terminou
gh_novo
gh_resp 1 0 '[{"conclusion":"success","status":"completed"},{"conclusion":"","status":"queued"}]'
saida=$(rodar_ci "$R1")
cod=$?
confere ci-run-pendente "ci: pendente (sem espera)" "$saida"
confere ci-run-pendente 0 "$cod"
# toda conclusão que não é success, skipped ou neutral é vermelha
for c in failure cancelled timed_out action_required startup_failure stale; do
  gh_novo
  gh_resp 1 0 "[{\"conclusion\":\"$c\",\"status\":\"completed\"}]"
  saida=$(rodar_ci "$R1")
  cod=$?
  confere "ci-run-falho-vermelho $c" "ci: vermelho ($C1)" "$saida"
  confere "ci-run-falho-vermelho $c" 1 "$cod"
done
# a ordem das chaves, o espaço, a quebra de linha e o null não importam
gh_novo
gh_resp 1 0 '[
  {
    "status": "completed",
    "conclusion": "success"
  },
  {
    "conclusion": null,
    "status": "in_progress"
  }
]
'
saida=$(rodar_ci "$R1")
confere ci-todos-os-runs-json-formatado "ci: pendente (sem espera)" "$saida"
gh_resp 1 0 '[
  {
    "status": "completed",
    "conclusion": "neutral"
  },
  {
    "conclusion": "success",
    "status": "completed"
  }
]
'
saida=$(rodar_ci "$R1")
confere ci-todos-os-runs-json-formatado "ci: verde ($C1)" "$saida"

# ---- ci-sem-run: o commit sem run algum (AC-942) ----
gh_novo
gh_resp 1 0 '[]'
saida=$(rodar_ci "$R1")
cod=$?
confere ci-sem-run "ci: sem run ($C1)" "$saida"
confere ci-sem-run 0 "$cod"
confere ci-sem-run 1 "$(leituras)"

# ---- ci-sem-gh e ci-gh-sem-login: com .github/workflows/, sem gh ou sem login, é sem gh, e não sem CI ----
gh_novo
CI_PATH=$T/semgh
saida=$(rodar_ci "$R1")
cod=$?
CI_PATH=""
confere ci-sem-gh "ci: sem gh (pulado)" "$saida"
confere ci-sem-gh 0 "$cod"
confere ci-sem-gh 0 "$(leituras)"
gh_novo
gh_resp 1 1 "" "To get started with GitHub CLI, please run:  gh auth login
Alternatively, populate the GH_TOKEN environment variable with a GitHub API authentication token."
saida=$(rodar_ci "$R1")
cod=$?
confere ci-gh-sem-login "ci: sem gh (pulado)" "$saida"
confere ci-gh-sem-login 0 "$cod"
# só o `gh run list`, sem `gh auth status`
confere ci-gh-sem-login 1 "$(leituras)"
nao_contem ci-gh-sem-login "auth status" "$(cat "$GH_FALSO/chamadas")"
# o login que falta no --esperar e no --fechar encerra de imediato, sem esperar
for modo in --esperar --fechar; do
  gh_novo
  gh_resp 1 4 "" "gh: not logged in"
  saida=$(rodar_ci "$R2" $modo)
  cod=$?
  confere "ci-gh-sem-login $modo" "ci: sem gh (pulado)" "$saida"
  confere "ci-gh-sem-login $modo" 0 "$cod"
  confere "ci-gh-sem-login $modo" 0 "$(esperas)"
done

# ---- ci-gh-erro-sem-conferencia: outra falha do gh run list (D22, AC-951) ----
gh_novo
gh_resp 1 1 "" "$REDE"
saida=$(rodar_ci "$R1")
cod=$?
confere ci-gh-erro-sem-conferencia "$MSG_REDE" "$saida"
confere ci-gh-erro-sem-conferencia 0 "$cod"
confere ci-gh-erro-sem-conferencia 1 "$(printf '%s\n' "$saida" | awk 'END { print NR }')"
# resposta ilegível e erro sem mensagem
gh_novo
gh_resp 1 0 '<html>502 Bad Gateway</html>'
confere ci-gh-erro-sem-conferencia-ilegivel "ci: sem conferência (resposta do gh run list ilegível)" "$(rodar_ci "$R1")"
gh_novo
gh_resp 1 7 ""
confere ci-gh-erro-sem-conferencia-sem-mensagem "ci: sem conferência (gh run list saiu com código 7)" "$(rodar_ci "$R1")"
# a primeira linha, sem espaço nas pontas, e uma que começa com t não perde a letra (o sed do macOS)
gh_novo
gh_resp 1 1 "" "  timeout ao falar com a API
segunda linha"
confere ci-gh-erro-sem-conferencia-aparada "ci: sem conferência (timeout ao falar com a API)" "$(rodar_ci "$R1")"

# ci-esperar-gh-erro: falha duas vezes e depois verde sai 0; sempre falhando sai 0 no teto, e não 4
gh_novo
gh_resp 1 1 "" "$REDE"
gh_resp 2 1 "" "$REDE"
gh_resp 3 0 "$VERDE"
saida=$(rodar_ci "$R2" --esperar)
cod=$?
confere ci-esperar-gh-erro "ci: verde ($C2)" "$saida"
confere ci-esperar-gh-erro 0 "$cod"
confere ci-esperar-gh-erro 3 "$(leituras)"
gh_novo
gh_resp 1 1 "" "$REDE"
saida=$(rodar_ci "$R2" --esperar)
cod=$?
confere ci-esperar-gh-erro-teto "$MSG_REDE" "$saida"
confere ci-esperar-gh-erro-teto 0 "$cod"
confere ci-esperar-gh-erro-teto 9 "$(leituras)"
# ci-esperar-uma-frente-gh-erro: com uma frente, sai 0 de imediato
gh_novo
gh_resp 1 1 "" "$REDE"
saida=$(rodar_ci "$R1" --esperar)
cod=$?
confere ci-esperar-uma-frente-gh-erro "$MSG_REDE" "$saida"
confere ci-esperar-uma-frente-gh-erro 0 "$cod"
confere ci-esperar-uma-frente-gh-erro 1 "$(leituras)"
confere ci-esperar-uma-frente-gh-erro 0 "$(esperas)"
# ci-fechar-gh-erro: o mesmo, também com uma frente
gh_novo
gh_resp 1 1 "" "$REDE"
gh_resp 2 1 "" "$REDE"
gh_resp 3 0 "$VERDE"
saida=$(rodar_ci "$R1" --fechar)
cod=$?
confere ci-fechar-gh-erro "ci: verde ($C1)" "$saida"
confere ci-fechar-gh-erro 0 "$cod"
confere ci-fechar-gh-erro 3 "$(leituras)"
gh_novo
gh_resp 1 1 "" "$REDE"
saida=$(rodar_ci "$R1" --fechar)
cod=$?
confere ci-fechar-gh-erro-teto "$MSG_REDE" "$saida"
confere ci-fechar-gh-erro-teto 0 "$cod"
confere ci-fechar-gh-erro-teto 9 "$(leituras)"

# ---- ci --fechar: espera como o --esperar, também com uma frente (D16, AC-942) ----
gh_novo
gh_resp 1 0 "$VERDE"
saida=$(rodar_ci "$R1" --fechar)
cod=$?
confere ci-fechar-verde "ci: verde ($C1)" "$saida"
confere ci-fechar-verde 0 "$cod"
# ci-fechar-sem-ci: sem a pasta e sem a linha, ou com `ci: -`, fecha, e vale antes do envio (HEAD não enviado)
U0=$T/ci-u0
montar_ci "$U0" 1 nao
nao_enviado "$U0"
gh_novo
saida=$(rodar_ci "$U0" --fechar)
cod=$?
confere ci-fechar-sem-ci "ci: sem CI" "$saida"
confere ci-fechar-sem-ci 0 "$cod"
confere ci-fechar-sem-ci "ci: sem CI" "$(rodar_ci "$R0" --fechar)"
mkdir -p "$U0/.github/workflows"
printf 'name: ci\n' > "$U0/.github/workflows/ci.yml"
linha_ci "$U0" "-"
confere ci-fechar-sem-ci "ci: sem CI" "$(rodar_ci "$U0" --fechar)"
# ci-fechar-vermelho
gh_novo
gh_resp 1 0 "$VERM"
saida=$(rodar_ci "$R1" --fechar)
cod=$?
confere ci-fechar-vermelho "ci: vermelho ($C1)" "$saida"
confere ci-fechar-vermelho 1 "$cod"
confere ci-fechar-vermelho 1 "$(leituras)"
# ci-fechar-teto: sempre pendente, sai 4 com uma linha, com uma frente também
gh_novo
gh_resp 1 0 "$PEND"
saida=$(rodar_ci "$R1" --fechar)
cod=$?
confere ci-fechar-teto "ci: pendente ($C1)" "$saida"
confere ci-fechar-teto 4 "$cod"
confere ci-fechar-teto 9 "$(leituras)"
confere ci-fechar-teto 8 "$(esperas)"
# ci-fechar-uma-frente-espera: pendente e depois verde; o --fechar espera, ao contrário do --esperar
gh_novo
gh_resp 1 0 "$PEND"
gh_resp 2 0 "$VERDE"
saida=$(rodar_ci "$R1" --fechar)
cod=$?
confere ci-fechar-uma-frente-espera "ci: verde ($C1)" "$saida"
confere ci-fechar-uma-frente-espera 0 "$cod"
confere ci-fechar-uma-frente-espera 2 "$(leituras)"
confere ci-fechar-uma-frente-espera 1 "$(esperas)"
gh_novo
gh_resp 1 0 "$PEND"
gh_resp 2 0 "$VERDE"
confere ci-esperar-uma-frente-nao-espera "ci: pendente (sem espera)" "$(rodar_ci "$R1" --esperar)"
# o comando da linha ci: também espera no --fechar (exit 3 é pendente)
linha_ci "$RC" 'echo x >> ciclos; n=$(wc -l < ciclos); [ "$n" -ge 3 ] && exit 0; exit 3'
gh_novo
saida=$(rodar_ci "$RC" --fechar)
confere ci-fechar-comando-espera "ci: verde ($CC)" "$saida"
confere ci-fechar-comando-espera 2 "$(esperas)"
linha_ci "$RC" "exit 3"
gh_novo
saida=$(rodar_ci "$RC" --fechar)
cod=$?
confere ci-fechar-comando-teto "ci: pendente ($CC)" "$saida"
confere ci-fechar-comando-teto 4 "$cod"
confere ci-fechar-comando-teto 8 "$(esperas)"
confere ci-fechar-comando-teto 0 "$(leituras)"

# ---- ci-fechar-nao-enviado: o HEAD fora da origin/<integracao> (AC-942) ----
gh_novo
gh_resp 1 0 "$VERDE"
saida=$(rodar_ci "$U1" --fechar)
cod=$?
confere ci-fechar-nao-enviado "ci: não enviado ($CU1)" "$saida"
confere ci-fechar-nao-enviado 1 "$cod"
confere ci-fechar-nao-enviado 0 "$(leituras)"
confere ci-fechar-nao-enviado 0 "$(esperas)"
# o --esperar com duas ou mais frentes também lê o envio
U2=$T/ci-u2
montar_ci "$U2" 2 sim
nao_enviado "$U2"
CU2=$(curto "$U2" HEAD)
gh_novo
gh_resp 1 0 "$VERDE"
saida=$(rodar_ci "$U2" --esperar)
cod=$?
confere ci-esperar-nao-enviado "ci: não enviado ($CU2)" "$saida"
confere ci-esperar-nao-enviado 1 "$cod"
confere ci-esperar-nao-enviado 0 "$(leituras)"
# o HEAD enviado, mas só visto depois do fetch: o ci busca antes de ler
U3=$T/ci-u3
montar_ci "$U3" 1 sim
nao_enviado "$U3"
CU3=$(curto "$U3" HEAD)
git -C "$U3" push -q origin HEAD:refs/heads/desenv 2> /dev/null
git -C "$U3" update-ref -d refs/remotes/origin/desenv
gh_novo
gh_resp 1 0 "$VERDE"
saida=$(rodar_ci "$U3" --fechar)
cod=$?
confere ci-fechar-fetch-antes "ci: verde ($CU3)" "$saida"
confere ci-fechar-fetch-antes 0 "$cod"
# a branch de integração vem da linha integracao: do convencoes.md (outra branch, outro envio)
U4=$T/ci-u4
montar_ci "$U4" 1 sim
printf '# Convenções\n\n## Commit e release\n\nintegracao: producao\n' > "$U4/spec/convencoes.md"
nao_enviado "$U4"
git -C "$U4" push -q origin HEAD:refs/heads/producao 2> /dev/null
gh_novo
gh_resp 1 0 "$VERDE"
saida=$(rodar_ci "$U4" --fechar)
confere ci-fechar-integracao "ci: verde ($(curto "$U4" HEAD))" "$saida"

# ---- sem run: o HEAD enviado e sem run espera até 3 ciclos e dá sem run, saída 0 (AC-942) ----
gh_novo
gh_resp 1 0 '[]'
saida=$(rodar_ci "$R1" --fechar)
cod=$?
confere ci-fechar-sem-run "ci: sem run ($C1)" "$saida"
confere ci-fechar-sem-run 0 "$cod"
confere ci-fechar-sem-run 4 "$(leituras)"
confere ci-fechar-sem-run 3 "$(esperas)"
# ci-esperar-sem-run: com duas frentes
gh_novo
gh_resp 1 0 '[]'
saida=$(rodar_ci "$R2" --esperar)
cod=$?
confere ci-esperar-sem-run "ci: sem run ($C2)" "$saida"
confere ci-esperar-sem-run 0 "$cod"
confere ci-esperar-sem-run 4 "$(leituras)"
confere ci-esperar-sem-run 3 "$(esperas)"
# o run que aparece no segundo ciclo vale
gh_novo
gh_resp 1 0 '[]'
gh_resp 2 0 "$VERDE"
saida=$(rodar_ci "$R1" --fechar)
confere ci-fechar-sem-run-depois-run "ci: verde ($C1)" "$saida"
confere ci-fechar-sem-run-depois-run 2 "$(leituras)"
# o teto vem antes dos 3 ciclos: também sem run, saída 0
gh_novo
gh_resp 1 0 '[]'
CI_TETO=2
saida=$(rodar_ci "$R1" --fechar)
cod=$?
CI_TETO=9
confere ci-fechar-sem-run-teto-curto "ci: sem run ($C1)" "$saida"
confere ci-fechar-sem-run-teto-curto 0 "$cod"
# ci-fechar-sem-gh: sem gh, vale antes do envio (HEAD não enviado), sem esperar
gh_novo
CI_PATH=$T/semgh
saida=$(rodar_ci "$U1" --fechar)
cod=$?
CI_PATH=""
confere ci-fechar-sem-gh "ci: sem gh (pulado)" "$saida"
confere ci-fechar-sem-gh 0 "$cod"
confere ci-fechar-sem-gh 0 "$(esperas)"

# ---- o uso: argumento desconhecido e intervalo ou teto fora do inteiro saem 2 ----
saida=$(rodar_ci "$R1" --nada)
confere ci-uso 2 "$?"
CI_INT=0
saida=$(rodar_ci "$R1")
confere ci-intervalo-invalido 2 "$?"
CI_INT=1
CI_TETO=abc
saida=$(rodar_ci "$R1")
confere ci-teto-invalido 2 "$?"
CI_TETO=9

# ==== pode-sair (T-914): a versão pode sair? (D9, D13, D14, D16, D22; AC-910, AC-924, AC-936, AC-942, AC-949, AC-951) ====
# O plano de teste leva a linha `pode sair:` logo depois do status (PS_LINHA; `-` é sem linha) e a seção
# ## Orientação por frente (o prompt a pede). O CHANGELOG é `## Não lançado` e o repositório não tem tag,
# então o intervalo é o histórico todo. Com CI, o gh falso responde pelo PATH (PS_PATH troca o PATH).
PS_PATH=""
PS_LINHA=""
# orientacao_md: a seção das frentes 1 e 2, com a orientação que o prompt pede.
orientacao_md() {
  cat <<'EOF'
## Orientação por frente

### Frente 1
objetivo: Criar o pedido.
da fundação: O contrato do pedido, em src/types/pedido.ts.
cuidado: -

### Frente 2
objetivo: O relatório do pedido.
da fundação: O mesmo contrato.
cuidado: Não mexa em src/pedidos.

EOF
}
# plano_pode <dir> <devs> <linha pode sair|-> [<status T-001> <T-002> <T-003>]: o arquivo vivo do plano,
# com a linha `pode sair:` depois do status e a ## Orientação por frente antes dos comunicados.
plano_pode() {
  vivo "$2" "${4:-pendente}" "${5:-pendente}" "${6:-pendente}" > "$T/pp.base"
  orientacao_md > "$T/pp.ori"
  PS_LINHA=$3 PS_ORI="$T/pp.ori" awk '
    /^## Comunicados$/ && !o { while ((getline l < ENVIRON["PS_ORI"]) > 0) print l; o = 1 }
    { print }
    /^> status: / && !s && ENVIRON["PS_LINHA"] != "-" { print "pode sair: " ENVIRON["PS_LINHA"]; s = 1 }' "$T/pp.base" > "$1/docs/plans/$P.md"
}
# montar_pode <dir> <devs> <linha pode sair|-> [<status T-001> <T-002> <T-003>]: repositório de Ana com o
# plano (plano_pode) e o CHANGELOG em ## Não lançado, commitado e enviado a origin/desenv.
montar_pode() {
  novo_repo "$1" Ana
  plano_pode "$@"
  printf '# Changelog\n\n## Não lançado\n\n- teste\n' > "$1/CHANGELOG.md"
  commitar "$1" "plano"
  origin_de "$1"
}
# com_workflows <dir>: a pasta de workflows, sem commit (o ci lê a pasta e o HEAD).
com_workflows() {
  mkdir -p "$1/.github/workflows"
  printf 'name: ci\non: push\n' > "$1/.github/workflows/ci.yml"
}
# montar_frente0 <dir>: devs 2, T-001 concluída (frente 0), os prompts e o README gerados e commitados.
montar_frente0() {
  montar_pode "$1" 2 sim concluida pendente pendente
  frentes "$1" prompts "$P" > /dev/null
  commitar "$1" "prompts"
}
# pode_sair <dir>: o pode-sair do repositório, stdout e stderr juntos; o código é o do pode-sair.
pode_sair() {
  (cd "$1" && PATH="${PS_PATH:-$T/bin:$PATH}" "$SH" spec/_fontes/frentes.sh pode-sair 2>&1)
}

# ---- pode-sair-nao e pode-sair-sem-linha: um plano que diz não, ou sem a linha, recusa e aparece ----
R=$T/ps-nao
montar_pode "$R" 1 "não — falta o teste de fumaça"
saida=$(pode_sair "$R")
cod=$?
confere pode-sair-nao 1 "$cod"
contem pode-sair-nao "$P: não — falta o teste de fumaça" "$saida"

R=$T/ps-sem-linha
montar_pode "$R" 1 -
saida=$(pode_sair "$R")
cod=$?
confere pode-sair-sem-linha 1 "$cod"
contem pode-sair-sem-linha "$P: falta a linha pode sair" "$saida"

# ---- pode-sair-so-proposto: o plano só proposto não barra a saída; com tarefa começada, barra ----
# proposto <dir> <status da tarefa> [<status do plano>]: um plano que diz não, voltado a proposto (ou ao status dado).
proposto() {
  montar_pode "$1" 1 "não — só o texto do plano" "$2"
  awk -v s="${3:-proposto}" '{ sub(/status: aprovado/, "status: " s); print }' "$1/docs/plans/$P.md" > "$T/so-proposto.md"
  mv "$T/so-proposto.md" "$1/docs/plans/$P.md"
  commitar "$1" "só proposto"
}
proposto "$T/ps-so-proposto" pendente
saida=$(pode_sair "$T/ps-so-proposto")
cod=$?
confere pode-sair-so-proposto 0 "$cod"
nao_contem pode-sair-so-proposto "só o texto do plano" "$saida"
proposto "$T/ps-so-pronta" pendente pronta
saida=$(pode_sair "$T/ps-so-pronta")
cod=$?
confere pode-sair-so-pronta 0 "$cod"
# O plano aprovado que só cita o status de outro continua contando.
proposto "$T/ps-cita-proposto" pendente aprovado
printf '\n> nota: o outro plano tem status: proposto\n' >> "$T/ps-cita-proposto/docs/plans/$P.md"
commitar "$T/ps-cita-proposto" "cita"
saida=$(pode_sair "$T/ps-cita-proposto")
cod=$?
confere pode-sair-cita-proposto 1 "$cod"
proposto "$T/ps-proposto-comecado" em-andamento
saida=$(pode_sair "$T/ps-proposto-comecado")
cod=$?
confere pode-sair-proposto-comecado 1 "$cod"
contem pode-sair-proposto-comecado "$P: não — só o texto do plano" "$saida"

# ---- pode-sair-proposto-concluida: um plano só proposto com tarefa concluída também recusa ----
R=$T/ps-proposto-concluida
montar_pode "$R" 2 "não — só o texto do plano" concluida pendente pendente
awk -v s=proposto '{ sub(/status: aprovado/, "status: " s); print }' "$R/docs/plans/$P.md" > "$T/so-proposto-c.md"
mv "$T/so-proposto-c.md" "$R/docs/plans/$P.md"
commitar "$R" "só proposto, com uma tarefa concluída"
saida=$(pode_sair "$R")
cod=$?
confere pode-sair-proposto-concluida 1 "$cod"
contem pode-sair-proposto-concluida "$P: não — só o texto do plano" "$saida"

# ---- pode-sair-titulo-sem-tag: um título de versão sem a tag recusa ----
R=$T/ps-titulo
montar_pode "$R" 1 sim
printf '# Changelog\n\n## v1.2.0 (02/12/2026)\n\n- teste\n' > "$R/CHANGELOG.md"
commitar "$R" "versao sem tag"
saida=$(pode_sair "$R")
cod=$?
confere pode-sair-titulo-sem-tag 1 "$cod"
contem pode-sair-titulo-sem-tag "CHANGELOG.md: título v1.2.0 sem tag" "$saida"

# montar_tag <dir> <título>...: repositório com um título de CHANGELOG por argumento, a tag v1.4.1 no commit
# do CHANGELOG e o plano sim depois dela (o intervalo da tag ao HEAD tem o plano).
montar_tag() {
  d=$1
  shift
  novo_repo "$d" Ana
  { printf '# Changelog\n\n'; for v in "$@"; do printf '## %s (04/12/2026)\n\n- teste\n\n' "$v"; done; } > "$d/CHANGELOG.md"
  commitar "$d" "changelog"
  git -C "$d" tag v1.4.1
  plano_pode "$d" 1 "sim — pronto"
  commitar "$d" "plano"
  origin_de "$d"
}

# ---- pode-sair-titulo-abaixo-da-tag: título sem tag abaixo da maior tag passa (é história) ----
R=$T/ps-titulo-abaixo
montar_tag "$R" v1.1.0
saida=$(pode_sair "$R")
cod=$?
confere pode-sair-titulo-abaixo-da-tag 0 "$cod"
nao_contem pode-sair-titulo-abaixo-da-tag "sem tag" "$saida"

# ---- pode-sair-fora-do-git: o plano ignorado e nunca commitado sai lido da árvore, com o aviso (AC-2111) ----
R=$T/ps-fora-git
novo_repo "$R" Ana
printf 'docs/plans/\n' > "$R/.gitignore"
printf '# Changelog\n\n## Não lançado\n\n- teste\n' > "$R/CHANGELOG.md"
commitar "$R" "base"
plano_pode "$R" 1 "sim — pronto para a versão"
origin_de "$R"
saida=$(pode_sair "$R")
cod=$?
confere pode-sair-fora-do-git 0 "$cod"
contem pode-sair-fora-do-git "$P: sim — pronto para a versão" "$saida"
contem pode-sair-fora-do-git "$P: mudança desde a tag não conferida: o plano não está no git" "$saida"

# ---- pode-sair-parado-rastreado: o plano rastreado e parado desde a tag segue pulado (AC-2111) ----
R=$T/ps-parado
montar_pode "$R" 1 "não — falta o teste de fumaça"
git -C "$R" tag v1.4.1
saida=$(pode_sair "$R")
cod=$?
confere pode-sair-parado-rastreado 0 "$cod"
nao_contem pode-sair-parado-rastreado "$P:" "$saida"

# ---- pode-sair-titulo-acima-da-tag: título novo sem tag acima da maior recusa; v1.10.0 é maior que v1.4.1 ----
R=$T/ps-titulo-acima
montar_tag "$R" v1.5.0 v1.10.0 v1.1.0
saida=$(pode_sair "$R")
cod=$?
confere pode-sair-titulo-acima-da-tag 1 "$cod"
contem pode-sair-titulo-acima-da-tag "CHANGELOG.md: título v1.5.0 sem tag" "$saida"
contem pode-sair-titulo-acima-da-tag "CHANGELOG.md: título v1.10.0 sem tag" "$saida"
nao_contem pode-sair-titulo-acima-da-tag "título v1.1.0" "$saida"

# ---- pode-sair-ci-vermelho e pode-sair-ci-pendente: o ci que não é verde recusa, com a linha ci: ----
R=$T/ps-vermelho
montar_pode "$R" 1 sim
com_workflows "$R"
gh_novo
gh_resp 1 0 "$VERM"
saida=$(pode_sair "$R")
cod=$?
confere pode-sair-ci-vermelho 1 "$cod"
contem pode-sair-ci-vermelho "ci: vermelho (" "$saida"

R=$T/ps-pendente
montar_pode "$R" 1 sim
com_workflows "$R"
gh_novo
gh_resp 1 0 "$PEND"
saida=$(pode_sair "$R")
cod=$?
confere pode-sair-ci-pendente 1 "$cod"
contem pode-sair-ci-pendente "ci: pendente (sem espera)" "$saida"

# ---- pode-sair-sim e pode-sair-sem-ci: todos sim, com ## Não lançado, e o CI verde ou sem CI passam ----
R=$T/ps-sim
montar_pode "$R" 1 "sim — pronto para a versão"
com_workflows "$R"
gh_novo
gh_resp 1 0 "$VERDE"
saida=$(pode_sair "$R")
cod=$?
confere pode-sair-sim 0 "$cod"
contem pode-sair-sim "$P: sim — pronto para a versão" "$saida"

R=$T/ps-sem-ci
montar_pode "$R" 1 "sim — pronto para a versão"
saida=$(pode_sair "$R")
cod=$?
confere pode-sair-sem-ci 0 "$cod"
contem pode-sair-sem-ci "$P: sim — pronto para a versão" "$saida"
nao_contem pode-sair-sem-ci "ci:" "$saida"

# ---- pode-sair-sem-gh, pode-sair-sem-run e pode-sair-sem-conferencia: sem leitura não há verde ----
R=$T/ps-sem-gh
montar_pode "$R" 1 sim
com_workflows "$R"
PS_PATH=$T/semgh
saida=$(pode_sair "$R")
cod=$?
PS_PATH=""
confere pode-sair-sem-gh 1 "$cod"
contem pode-sair-sem-gh "ci: sem gh (pulado)" "$saida"

R=$T/ps-sem-run
montar_pode "$R" 1 sim
com_workflows "$R"
gh_novo
gh_resp 1 0 "[]"
saida=$(pode_sair "$R")
cod=$?
confere pode-sair-sem-run 1 "$cod"
contem pode-sair-sem-run "ci: sem run (" "$saida"

R=$T/ps-sem-conferencia
montar_pode "$R" 1 sim
com_workflows "$R"
gh_novo
gh_resp 1 1 "" "$REDE"
saida=$(pode_sair "$R")
cod=$?
confere pode-sair-sem-conferencia 1 "$cod"
contem pode-sair-sem-conferencia "$MSG_REDE" "$saida"

# ---- pode-sair-faixa-barra: a faixa não enviada com arquivo de outra frente recusa, com a linha faixa: ----
R=$T/ps-faixa
montar_pode "$R" 2 sim pendente pendente pendente
frentes "$R" frente "$P" 1 > /dev/null
mkdir -p "$R/src/relatorio"
printf 'x\n' > "$R/src/relatorio/relatorio.ts"
commitar "$R" "T-003 fora da frente"
saida=$(pode_sair "$R")
cod=$?
confere pode-sair-faixa-barra 1 "$cod"
contem pode-sair-faixa-barra "faixa: src/relatorio/relatorio.ts" "$saida"

# ---- pode-sair-prompt-velho-passa: prompt e README salvos velhos não recusam, nem no plano aprovado nem no proposto ----
R=$T/ps-velho
montar_frente0 "$R"
awk '{ sub(/objetivo: Criar o pedido\./, "objetivo: Criar e gravar o pedido."); print }' "$R/docs/plans/$P.md" > "$T/ps-velho.md"
mv "$T/ps-velho.md" "$R/docs/plans/$P.md"
printf 'README velho, sem o dev_1 de agora\n' > "$R/docs/plans/$P/README.md"
commitar "$R" "prompt e README velhos"
saida=$(pode_sair "$R")
cod=$?
confere pode-sair-prompt-velho-passa 0 "$cod"
nao_contem pode-sair-prompt-velho-passa "velho" "$saida"
R=$T/ps-velho-proposto
montar_frente0 "$R"
awk '{ sub(/objetivo: Criar o pedido\./, "objetivo: Criar e gravar o pedido."); if ($0 == "> status: aprovado") $0 = "> status: proposto"; print }' "$R/docs/plans/$P.md" > "$T/ps-velho-proposto.md"
mv "$T/ps-velho-proposto.md" "$R/docs/plans/$P.md"
commitar "$R" "proposto com prompt velho"
saida=$(pode_sair "$R")
cod=$?
confere pode-sair-prompt-velho-passa 0 "$cod"
nao_contem pode-sair-prompt-velho-passa "velho" "$saida"

# ---- pode-sair-plano-ignorado: o plano que o git ignora não recusa ----
R=$T/ps-ignorado
novo_repo "$R" Ana
printf 'docs/plans/%s.md\n' "$P" > "$R/.gitignore"
plano_pode "$R" 2 sim concluida pendente pendente
commitar "$R" "so o gitignore"
origin_de "$R"
saida=$(pode_sair "$R")
cod=$?
confere pode-sair-plano-ignorado 0 "$cod"
nao_contem pode-sair-plano-ignorado "falta" "$saida"

# ---- pode-sair-exemplo-em-cerca: o bloco plano só dentro de uma cerca ```` (exemplo) não é plano; o de exemplo não recusa ----
R=$T/ps-exemplo
novo_repo "$R" Ana
plano_pode "$R" 1 "sim — pronto para a versão"
EX=051226-8-exemplo-em-cerca
printf '# Feature: Exemplo\n\n> status: aprovado\n\n## Grafo de execução\n\n````markdown\n```plano\nlimite: 1\ndevs: 1\n\n### T-001 — Exemplo [pendente]\n- executor: mecanico\n```\n````\n' > "$R/docs/plans/$EX.md"
printf '# Changelog\n\n## Não lançado\n\n- teste\n' > "$R/CHANGELOG.md"
commitar "$R" "plano e exemplo em cerca"
origin_de "$R"
saida=$(pode_sair "$R")
cod=$?
confere pode-sair-exemplo-em-cerca 0 "$cod"
contem pode-sair-exemplo-em-cerca "$P: sim — pronto para a versão" "$saida"
nao_contem pode-sair-exemplo-em-cerca "$EX" "$saida"

# ---- pode-sair-cabecalho-citacao: a linha `> pode sair:` no cabeçalho (o modelo feature.md) vale como a sem `>` ----
R=$T/ps-citacao
montar_pode "$R" 1 "sim — pronto para a versão"
awk '{ if ($0 ~ /^pode sair:/) $0 = "> " $0; print }' "$R/docs/plans/$P.md" > "$T/ps-citacao.md"
mv "$T/ps-citacao.md" "$R/docs/plans/$P.md"
commitar "$R" "linha em citacao"
saida=$(pode_sair "$R")
cod=$?
confere pode-sair-cabecalho-citacao 0 "$cod"
contem pode-sair-cabecalho-citacao "$P: sim — pronto para a versão" "$saida"

# ---- ajuda-das-frentes-em-duas-secoes: as cinco formas saem no stdout com 0, a tela de C4 letra por letra ----
# tela_c4 <topo>: a tela de C4 do plano 311226-2, com o topo dado.
tela_c4() {
  echo "$1"
  cat <<'EOF'

Quem trabalha numa frente
  assumir <frente> [--nome <nome>] [--de <nome atual>]
                                  pega a frente inteira e prepara o branch
  frente                          diz em que frente esta pasta está
  frente <plano> [<n>] [--nome <nome>]
                                  grava a frente da pasta, sem mexer no branch
  dono <arquivo>                  diz o plano, a tarefa e a frente do arquivo
  faixa                           antes do push: há arquivo de outra frente?
  comunicar <destino> <texto>     manda um recado a uma frente, ou a todas
  comunicar --mesmo <id> <texto>  diz que o caso aberto também é seu
  comunicar --fechado <id> <texto>
                                  encerra o caso
  comunicados                     mostra os recados novos para a sua frente
  prompt <frente>                 imprime o texto que o assistente segue

O assistente e os ganchos do git chamam
  prompts [--conferir] <plano>    gera os textos das frentes
  ci [--esperar | --fechar] [--longo]
                                  a linha do CI do commit
  pode-sair                       o portão do lançamento
  indice                          o commit tem arquivo de outra frente?
  planos [--ambiente] <antes> <depois>
                                  o plano que mudou pode sair daqui?
  trailer <arquivo da mensagem>   escreve Plano: e Frente: no commit
EOF
}
# igual <caso> <esperado> <arquivo>: o arquivo é o esperado, byte a byte
igual() {
  if cmp -s "$2" "$3"; then ok; else falha "$1" "diferente do esperado: $(diff "$2" "$3" | head -n 6)"; fi
}
# vazio <caso> <arquivo>: o arquivo não tem nada
vazio() {
  if [ -s "$2" ]; then falha "$1" "devia estar vazio: $(head -n 3 "$2")"; else ok; fi
}
TELA_SEM=$T/tela-sem.txt
TELA_COM=$T/tela-com.txt
tela_c4 "Uso: sh spec/_fontes/frentes.sh <comando>" > "$TELA_SEM"
tela_c4 "Uso: ./prumo frentes <comando>" > "$TELA_COM"
R=$T/ajuda
novo_repo "$R" Ana
for f in --help -h -help help ajuda; do
  (cd "$R" && sh spec/_fontes/frentes.sh "$f" > "$T/ajuda-sem.txt" 2> "$T/ajuda-err.txt")
  confere "ajuda-$f-sem-codigo" 0 "$?"
  igual "ajuda-$f-sem-tela" "$TELA_SEM" "$T/ajuda-sem.txt"
  vazio "ajuda-$f-sem-stderr" "$T/ajuda-err.txt"
  (cd "$R" && PRUMO_ATALHO=1 sh spec/_fontes/frentes.sh "$f" > "$T/ajuda-com.txt" 2> "$T/ajuda-err.txt")
  confere "ajuda-$f-com-codigo" 0 "$?"
  igual "ajuda-$f-com-tela" "$TELA_COM" "$T/ajuda-com.txt"
  vazio "ajuda-$f-com-stderr" "$T/ajuda-err.txt"
  confere "ajuda-$f-so-o-topo" "1c1" "$(diff "$T/ajuda-sem.txt" "$T/ajuda-com.txt" | head -n 1)"
  confere "ajuda-$f-so-o-topo-trocas" 2 "$(diff "$T/ajuda-sem.txt" "$T/ajuda-com.txt" | grep -c '^[<>]')"
  for arq in "$T/ajuda-sem.txt" "$T/ajuda-com.txt"; do
    longas=$(LC_ALL=C awk '{ s = $0; gsub(/[\200-\277]/, "", s); if (length(s) > 80) n++ } END { print n + 0 }' "$arq")
    confere "ajuda-$f-ate-80-colunas" 0 "$longas"
  done
done

# ---- subcomando-desconhecido-sai-2: sem subcomando, ou com um que não existe, a tela sai no stderr com 2 ----
LINHA_DESC='frentes.sh: "nada" não tem módulo nesta versão, ou não é subcomando.'
(cd "$R" && sh spec/_fontes/frentes.sh nada > "$T/des-sem.txt" 2> "$T/des-err.txt")
confere "subcomando-desconhecido-sai-2" 2 "$?"
vazio "subcomando-desconhecido-stdout" "$T/des-sem.txt"
{ echo "$LINHA_DESC"; cat "$TELA_SEM"; } > "$T/des-esp.txt"
igual "subcomando-desconhecido-tela" "$T/des-esp.txt" "$T/des-err.txt"
(cd "$R" && PRUMO_ATALHO=1 sh spec/_fontes/frentes.sh nada > "$T/des-com.txt" 2> "$T/des-err.txt")
confere "subcomando-desconhecido-com-atalho-sai-2" 2 "$?"
vazio "subcomando-desconhecido-com-atalho-stdout" "$T/des-com.txt"
{ echo "$LINHA_DESC"; cat "$TELA_COM"; } > "$T/des-esp.txt"
igual "subcomando-desconhecido-com-atalho-tela" "$T/des-esp.txt" "$T/des-err.txt"
(cd "$R" && sh spec/_fontes/frentes.sh > "$T/des-sem.txt" 2> "$T/des-err.txt")
confere "subcomando-sem-sub-sai-2" 2 "$?"
vazio "subcomando-sem-sub-stdout" "$T/des-sem.txt"
igual "subcomando-sem-sub-tela-sem-linha" "$TELA_SEM" "$T/des-err.txt"
longas=$(LC_ALL=C awk '{ s = $0; gsub(/[\200-\277]/, "", s); if (length(s) > 80) n++ } END { print n + 0 }' "$T/des-err.txt")
confere "subcomando-sem-sub-ate-80-colunas" 0 "$longas"
R2=$T/ajuda-sem-modulo
novo_repo "$R2" Ana
rm -f "$R2/spec/_fontes/frentes/ci.sh"
(cd "$R2" && sh spec/_fontes/frentes.sh ci > "$T/des-sem.txt" 2> "$T/des-err.txt")
confere "subcomando-sem-modulo-sai-2" 2 "$?"
vazio "subcomando-sem-modulo-stdout" "$T/des-sem.txt"
{ echo 'frentes.sh: "ci" não tem módulo nesta versão, ou não é subcomando.'; cat "$TELA_SEM"; } > "$T/des-esp.txt"
igual "subcomando-sem-modulo-tela" "$T/des-esp.txt" "$T/des-err.txt"

printf '%d caso(s): %d passaram, %d falharam\n' "$((passou + falhou))" "$passou" "$falhou"
[ "$falhou" -eq 0 ] && exit 0
printf '%s' "$falhas"
exit 1
