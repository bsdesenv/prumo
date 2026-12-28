#!/bin/sh
# O cenário de ponta a ponta das frentes: dois worktrees, dois planos abertos, e a trava de frente, o
# commit pelo pre-commit com o frente-commit, o comunicar e o comunicados, o validador e o pode-sair
# rodando juntos (AC-912, AC-913, AC-918 e AC-925).
#
# A montagem é à mão, e não um clone do kit com o instalador: só os arquivos que os scripts leem
# (spec/_fontes/ com o frentes.sh, o validador, frentes/ e hooks/, e a trava-frente.py com a pasta
# prumo_frente/ inteira numa pasta de hooks do Claude à parte), os mesmos que o projeto instalado tem.
# A instalação em si é de tests/instalacao.test.sh. Cada parte monta repositórios descartáveis numa
# pasta mktemp, com o core.hooksPath de teste (dentro do repositório temporário, nunca no do kit) e uma
# origin bare local. Nomes fictícios, nada de rede, nenhum comando toca o repositório do kit.
#
# Partes: commit-barrado, commit-so-apaga, barrada-e-comunicada, b-recebe, id-repetido,
# changelog-compartilhado, pode-sair-recusa, um-plano-duas-frentes-rebase, um-dev-so,
# morto-por-sinal.
#
# Uso: sh tests/frentes-cenario.test.sh

set -u
KIT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd -P)
PECAS=$KIT/pecas
SCRIPTS=$PECAS/scripts
HOOKS=$PECAS/hooks
TRAVA=$PECAS/claude/hooks

# A linha de progresso sai antes de tudo, para a saída do teste nunca ficar vazia: um teste morto por
# sinal (o portão já viu um, com a saída vazia e a causa por achar) diz ao menos que começou.
printf 'frentes-cenario: começando\n'

T=$(mktemp -d "${TMPDIR:-/tmp}/prumo-cenario-test.XXXXXX") || exit 1
T=$(CDPATH= cd -- "$T" && pwd -P)
trap 'rm -rf "$T"' EXIT
# Morto por sinal, o teste diz qual sinal foi (com a palavra FALHA, que o testar.sh filtra para mostrar) e
# sai com 128 mais o número do sinal, como o shell sairia se o sinal o matasse, que é o código que o
# testar.sh já sabe nomear. O EXIT acima apaga a pasta temporária.
morto_por() {
  printf 'FALHA frentes-cenario: morto pelo sinal %s\n' "$1" >&2
  exit "$2"
}
trap 'morto_por HUP 129' HUP
trap 'morto_por INT 130' INT
trap 'morto_por TERM 143' TERM

# Modo da parte morto-por-sinal: a cópia chamada por ela manda o sinal a si mesma, logo depois de montar
# os traps, e nunca segue adiante. Sem corrida: o sinal chega de dentro, num ponto fixo. O exit 97 é a
# guarda de recursão: um trap que não saísse faria a cópia seguir e chamar a parte de novo.
if [ -n "${PRUMO_CENARIO_AUTOSINAL:-}" ]; then
  kill -s "$PRUMO_CENARIO_AUTOSINAL" $$
  exit 97
fi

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
unset PRUMO_AGORA GIT_DIR GIT_INDEX_FILE GIT_WORK_TREE CLAUDE_PROJECT_DIR

passou=0
falhou=0
falhas=""

ok() { passou=$((passou + 1)); }
falha() {
  falhou=$((falhou + 1))
  falhas="${falhas}  FALHA $1: $2
"
}
# conferir <caso> <esperado> <obtido>
conferir() {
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

# A pasta de hooks do Claude, fora de qualquer repositório: o lançador e a pasta prumo_frente/ inteira
# (com o regra.py e o __init__.py). A pasta guarda/ não vai: este cenário não manda Bash de subagente à trava.
CLAUDE=$T/claude/hooks
mkdir -p "$CLAUDE"
cp "$TRAVA/trava-frente.py" "$CLAUDE/"
cp -R "$TRAVA/prumo_frente" "$CLAUDE/prumo_frente"
rm -rf "$CLAUDE"/prumo_frente/__pycache__ "$CLAUDE"/prumo_frente/*.test.py

# ---- as fixtures ----

# plano_p <pode sair|->: o plano de devs 2 (T-001 na frente 0, T-002 na 1, T-003 na 2), com o src/comum.ts e
# o CHANGELOG.md compartilhados, e as seções do arquivo vivo, uma subseção por frente.
plano_p() {
  cat <<EOF
# Feature: Pedido de teste

> status: aprovado
EOF
  [ "${1:--}" = "-" ] || printf 'pode sair: %s\n' "$1"
  cat <<EOF

## Histórias

#### AC-001 — Contrato do pedido
#### AC-002 — Criar pedido
#### AC-003 — Relatório

## Grafo de execução

\`\`\`plano
limite: 2
devs: 2
compartilhados: src/comum.ts, CHANGELOG.md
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

### T-002 — Criar [pendente]
- refs: AC-002
- depende: T-001
- escreve: src/pedidos/criar.ts, src/comum.ts, CHANGELOG.md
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
- escreve: src/relatorio/relatorio.ts, src/relatorio/extra.ts
- possui: -
- le: ContratoPedido
- contexto: -
- prova: o relatório lista o pedido
- verifica: npm test -- t-003
- executor: mecanico
- frente: 2
\`\`\`

## Comunicados

### Frente 0

### Frente 1

### Frente 2

## Execução

### Frente 0

### Frente 1

### Frente 2
EOF
}

# plano_2 <pode sair|-> <T-NNN> [<compartilhados>]: o segundo plano, de devs 1, com o src/comum.ts e o
# CHANGELOG.md compartilhados (o terceiro argumento troca a linha) e o src/segundo.ts só dele.
plano_2() {
  cat <<EOF
# Feature: Segundo plano

> status: em-implementacao
EOF
  [ "${1:--}" = "-" ] || printf 'pode sair: %s\n' "$1"
  cat <<EOF

## Histórias

#### AC-001 — Comum

## Grafo de execução

\`\`\`plano
limite: 2
devs: 1
EOF
  [ "${3-x}" = "-" ] || printf 'compartilhados: %s\n' "${3:-src/comum.ts, CHANGELOG.md}"
  cat <<EOF
justificativa: teste de frentes
parada: etapa vermelha para a fila
motivo_serial: um só

### ${2:-T-101} — Comum [pendente]
- refs: AC-001
- depende: -
- escreve: src/comum.ts, src/segundo.ts, CHANGELOG.md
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

# plano_um <pode sair>: o plano de devs 1 do projeto de um dev só.
plano_um() {
  cat <<EOF
# Feature: Um dev só

> status: aprovado
pode sair: ${1:-sim — pronto}

## Histórias

#### AC-001 — Contrato do pedido

## Grafo de execução

\`\`\`plano
limite: 2
devs: 1
justificativa: teste de frentes
parada: etapa vermelha para a fila
motivo_serial: um só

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
\`\`\`

## Comunicados

## Execução
EOF
}

# novo_repo <dir> <nome do dev>: repositório na branch desenv com os scripts, o validador e os hooks do
# kit em spec/_fontes/ (como num projeto instalado), versionados, e o kit.json que deixa spec/ e docs/ ir ao
# commit (o pre-commit os barraria). Os hooks só ficam ligados quando a parte chama ligar_hooks.
novo_repo() {
  rm -rf "$1"
  mkdir -p "$1/spec/_fontes/hooks" "$1/docs/plans" "$1/src"
  cp "$SCRIPTS/frentes.sh" "$SCRIPTS/verificar-plano.sh" "$1/spec/_fontes/"
  cp -R "$SCRIPTS/frentes" "$1/spec/_fontes/frentes"
  rm -f "$1"/spec/_fontes/frentes/*.test.sh
  cp "$HOOKS/pre-commit" "$HOOKS/frente-commit" "$1/spec/_fontes/hooks/"
  printf '{"git": {"versionar": "ambos"}}\n' > "$1/spec/_fontes/kit.json"
  git init -q "$1"
  git -C "$1" symbolic-ref HEAD refs/heads/desenv
  git -C "$1" config user.name "$2"
  git -C "$1" config user.email "dev@exemplo.test"
  git -C "$1" config commit.gpgsign false
}

# ligar_hooks <dir>: o core.hooksPath de teste, relativo, no repositório descartável.
ligar_hooks() {
  git -C "$1" config core.hooksPath spec/_fontes/hooks
}

# commitar <dir> <mensagem>: tudo que há na árvore, sem hook (o repositório ainda não os ligou).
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

# montar <dir> [<pode sair do P>] [<pode sair do P2>]: o repositório de Ana com os dois planos (quatro frentes
# em execução: P.0, P.1, P.2 e P2) e os arquivos das tarefas já no histórico, commitado e enviado à
# origin/desenv.
montar() {
  novo_repo "$1" Ana
  plano_p "${2:--}" > "$1/docs/plans/$P.md"
  plano_2 "${3:--}" T-101 > "$1/docs/plans/$P2.md"
  printf '# Changelog\n\n## Não lançado\n\n- teste\n' > "$1/CHANGELOG.md"
  for a in src/types/pedido.ts src/pedidos/criar.ts src/comum.ts src/segundo.ts src/relatorio/relatorio.ts src/relatorio/extra.ts; do
    mkdir -p "$(dirname -- "$1/$a")"
    printf 'original de %s\n' "$a" > "$1/$a"
  done
  commitar "$1" "planos"
  origin_de "$1"
}

# worktree_de <dir> <dir do worktree> <branch>: o segundo worktree, do mesmo repositório, na branch nova.
worktree_de() {
  git -C "$1" worktree add -q -b "$3" "$2" desenv
  git -C "$2" config user.name Bia
}

# frentes <dir> <argumentos>: roda o frentes.sh do repositório a partir de <dir> (stdout e stderr juntos).
frentes() {
  fd=$1
  shift
  (cd "$fd" && sh spec/_fontes/frentes.sh "$@" 2>&1)
}

# trava <dir> <ferramenta> <arquivo>: a trava-frente de verdade, o JSON do evento no stdin, a raiz em
# CLAUDE_PROJECT_DIR; imprime a saída e o código fica em $?.
trava() {
  printf '{"tool_name":"%s","tool_input":{"file_path":"%s/%s"},"cwd":"%s"}' "$2" "$1" "$3" "$1" \
    | CLAUDE_PROJECT_DIR=$1 python3 "$CLAUDE/trava-frente.py" 2>&1
}

# limpar <dir>: a árvore e o índice voltam ao HEAD (repositório descartável).
limpar() {
  git -C "$1" reset -q --hard
  git -C "$1" clean -fdq
}

# As mensagens do contrato (item 7), exatas.
m_da() {
  printf '%s é da frente %s (plano %s, %s). Não edite: registre em ## Comunicados → %s, no seu arquivo vivo.' "$1" "$2" "$3" "$4" "$2"
}

# sub_de <plano> <seção> <n>: o que há sob "### Frente <n>" da seção `## <seção>`.
sub_de() {
  awk -v s="$2" -v n="$3" '
    /^## / { sec = ($0 == "## " s); dentro = 0; next }
    sec && /^### / { dentro = ($0 == "### Frente " n); next }
    sec && dentro && NF { print }' "$1"
}

# no_vivo <plano> <seção> <n> <linha>: a linha entra sob "### Frente <n>" da seção `## <seção>`.
no_vivo() {
  awk -v s="$2" -v n="$3" -v l="$4" '
    /^## / { sec = ($0 == "## " s) }
    { print }
    sec && $0 == "### Frente " n { print ""; print l }' "$1" > "$1.novo"
  mv "$1.novo" "$1"
}

# ======================================================================================================
# commit-barrado (AC-918): a frente 1 escreve o arquivo da frente 2 por onze jeitos, e o commit sai 1 com a
# mensagem do contrato, uma por arquivo, sem criar commit.
# ======================================================================================================
A=$T/barrado
montar "$A"
ligar_hooks "$A"
frentes "$A" frente "$P" 1 > /dev/null || falha commit-barrado "não gravou a frente $P.1"
ALVO=src/relatorio/relatorio.ts
printf 'texto de fora\n' > "$T/fonte.txt"
printf 'with open("%s", "w") as f:\n    f.write("py\\n")\n' "$ALVO" > "$T/escreve.py"
MSG_BARRADO=$(m_da "$ALVO" "$P.2" "$P" T-003)

# Cada jeito é um comando de shell rodado na raiz do repositório.
JEITOS="cp|mv|dd|awk|bloco|python-script|python-heredoc|tee|bash-c|sh-c|eval"
comando_do_jeito() {
  case $1 in
    cp) printf 'cp "%s" %s' "$T/fonte.txt" "$ALVO" ;;
    mv) printf 'cp "%s" "%s" && mv "%s" %s' "$T/fonte.txt" "$T/movido.txt" "$T/movido.txt" "$ALVO" ;;
    dd) printf 'dd if="%s" of=%s 2> /dev/null' "$T/fonte.txt" "$ALVO" ;;
    awk) printf "awk 'BEGIN { print \"awk\" > \"%s\" }'" "$ALVO" ;;
    bloco) printf '{ echo um; echo dois; } > %s' "$ALVO" ;;
    python-script) printf 'python3 "%s"' "$T/escreve.py" ;;
    python-heredoc) printf "python3 <<'PY'\nopen('%s', 'w').write('heredoc\\\\n')\nPY" "$ALVO" ;;
    tee) printf 'echo tee | tee %s > /dev/null' "$ALVO" ;;
    bash-c) printf "bash -c 'echo bash > %s'" "$ALVO" ;;
    sh-c) printf "sh -c 'echo sh > %s'" "$ALVO" ;;
    eval) printf "eval 'echo eval > %s'" "$ALVO" ;;
  esac
}
cabeca=$(git -C "$A" rev-parse HEAD)
n=0
for j in $(printf '%s' "$JEITOS" | tr '|' ' '); do
  n=$((n + 1))
  limpar "$A"
  (cd "$A" && sh -c "$(comando_do_jeito "$j")") > /dev/null 2>&1
  # O arquivo mudou de verdade: o jeito escreveu, e não só tentou.
  if git -C "$A" diff --quiet -- "$ALVO"; then falha commit-barrado "o jeito $j não escreveu em $ALVO"; else ok; fi
  git -C "$A" add -- "$ALVO"
  saida=$(cd "$A" && git commit -q -m "feat: $j" 2>&1)
  cod=$?
  conferir "commit-barrado ($j) sai" 1 "$cod"
  conferir "commit-barrado ($j) mensagem" "$MSG_BARRADO" "$saida"
  conferir "commit-barrado ($j) sem commit novo" "$cabeca" "$(git -C "$A" rev-parse HEAD)"
done
conferir "commit-barrado cobre os onze jeitos" 11 "$n"

# Os controles: o arquivo da própria frente, o compartilhado e o sem dono passam juntos pelo mesmo commit.
limpar "$A"
for a in src/pedidos/criar.ts src/comum.ts CHANGELOG.md src/livre.ts; do
  mkdir -p "$(dirname -- "$A/$a")"
  printf 'novo %s\n' "$a" > "$A/$a"
done
git -C "$A" add -A
saida=$(cd "$A" && git commit -q -m "feat: da frente, compartilhado e sem dono" 2>&1)
conferir "commit-barrado controle: o que é da frente passa" 0 "$?"
conferir "commit-barrado controle: sem saída" "" "$saida"

# Sem frente gravada e com duas ou mais em execução, o arquivo que tem dono é recusado com a ordem de gravar.
B0=$T/barrado-sem-registro
montar "$B0"
ligar_hooks "$B0"
printf 'x\n' > "$B0/$ALVO"
git -C "$B0" add -- "$ALVO"
saida=$(cd "$B0" && git commit -q -m "feat: sem frente" 2>&1)
conferir "commit-barrado sem frente gravada sai" 1 "$?"
conferir "commit-barrado sem frente gravada mensagem" \
  "$ALVO tem dono (frente $P.2, plano $P, T-003) e não há frente gravada. Grave a sua: frentes.sh frente <plano> [<n>]." "$saida"

# ======================================================================================================
# commit-so-apaga (AC-925): o commit que só apaga arquivo da frente 2 sai 1, e o filtro ACMR do pre-commit,
# sozinho, não o veria.
# ======================================================================================================
A=$T/so-apaga
montar "$A"
ligar_hooks "$A"
frentes "$A" frente "$P" 1 > /dev/null
cabeca=$(git -C "$A" rev-parse HEAD)
git -C "$A" rm -q -- "$ALVO"
conferir "commit-so-apaga: só há apagado no índice" "D	$ALVO" "$(git -C "$A" diff --cached --name-status --no-renames)"
saida=$(cd "$A" && git commit -q -m "chore: apaga o relatório" 2>&1)
conferir "commit-so-apaga sai" 1 "$?"
conferir "commit-so-apaga mensagem" "$MSG_BARRADO" "$saida"
conferir "commit-so-apaga sem commit novo" "$cabeca" "$(git -C "$A" rev-parse HEAD)"
# O mutante: o mesmo pre-commit sem a frente-commit ao lado deixa o commit só de apagados passar.
mkdir -p "$T/hooks-sem"
cp "$HOOKS/pre-commit" "$T/hooks-sem/"
saida=$(cd "$A" && "$T/hooks-sem/pre-commit" 2>&1)
conferir "commit-so-apaga mutante (sem a frente-commit passa)" 0 "$?"
conferir "commit-so-apaga a frente-commit roda antes do filtro" 0 \
  "$(awk '/frente-commit/ && !f { f = NR } /ACMR/ && !a { a = NR } END { print (f && a && f < a) ? 0 : 1 }' "$HOOKS/pre-commit")"
# O controle: apagar arquivo da própria frente passa.
git -C "$A" reset -q --hard
git -C "$A" rm -q -- src/pedidos/criar.ts
saida=$(cd "$A" && git commit -q -m "chore: apaga o criar" 2>&1)
conferir "commit-so-apaga controle: apagar o da própria frente passa" 0 "$?"
conferir "commit-so-apaga controle: sem saída" "" "$saida"

# ======================================================================================================
# barrada-e-comunicada e b-recebe (AC-913): A (frente P.1) é barrada ao editar arquivo da B (frente P.2) e
# do outro plano, o commit por Bash também; grava o comunicado, que nasce com id, e a B o lê.
# ======================================================================================================
A=$T/a
B=$T/b
montar "$A"
ligar_hooks "$A"
worktree_de "$A" "$B" frente-b
frentes "$A" frente "$P" 1 > /dev/null
frentes "$B" frente "$P" 2 > /dev/null

saida=$(trava "$A" Edit "$ALVO")
cod=$?
conferir "barrada-e-comunicada: a trava sai" 2 "$cod"
contem "barrada-e-comunicada: a trava" "$(m_da "$ALVO" "$P.2" "$P" T-003)" "$saida"
saida=$(trava "$A" Write src/segundo.ts)
cod=$?
conferir "barrada-e-comunicada: a trava, arquivo do outro plano, sai" 2 "$cod"
contem "barrada-e-comunicada: a trava, arquivo do outro plano" "$(m_da src/segundo.ts "$P2" "$P2" T-101)" "$saida"
for a in src/pedidos/criar.ts src/comum.ts CHANGELOG.md src/livre.ts; do
  saida=$(trava "$A" Edit "$a")
  conferir "barrada-e-comunicada: a trava deixa passar $a" "0|" "$?|$saida"
done
# O mesmo arquivo, visto da B: o dela passa, e o da A é barrado.
saida=$(trava "$B" Edit "$ALVO")
conferir "barrada-e-comunicada: a trava na B deixa o da própria frente" "0|" "$?|$saida"
saida=$(trava "$B" Edit src/pedidos/criar.ts)
conferir "barrada-e-comunicada: a trava na B barra o da A" 2 "$?"
contem "barrada-e-comunicada: a trava na B" "$(m_da src/pedidos/criar.ts "$P.1" "$P" T-002)" "$saida"

# O commit por Bash do mesmo arquivo: recusado.
cabeca=$(git -C "$A" rev-parse HEAD)
(cd "$A" && sh -c "printf 'por bash\n' > $ALVO && git add $ALVO") > /dev/null 2>&1
saida=$(cd "$A" && git commit -q -m "feat: por bash" 2>&1)
conferir "barrada-e-comunicada: o commit sai" 1 "$?"
contem "barrada-e-comunicada: o commit" "$(m_da "$ALVO" "$P.2" "$P" T-003)" "$saida"
conferir "barrada-e-comunicada: o commit não criou nada" "$cabeca" "$(git -C "$A" rev-parse HEAD)"
limpar "$A"

# O comunicado nasce com id (frente completa, data e hora do relógio fixado) e entra sob a subseção da A.
saida=$(cd "$A" && PRUMO_AGORA=051226-1432 sh spec/_fontes/frentes.sh comunicar "$P.2" "o relatório muda, veja $ALVO:10" 2>&1)
conferir "barrada-e-comunicada: o comunicar sai" 0 "$?"
conferir "barrada-e-comunicada: o id na saída do comunicar" "C-051226-1432-$P.1" "$saida"
contem "barrada-e-comunicada: a entrada sob a Frente 1" "C-051226-1432-$P.1 → $P.2:" "$(sub_de "$A/docs/plans/$P.md" Comunicados 1)"
# Comunicado para frente que não está aberta: saída 2 e nada gravado.
antes=$(cat "$A/docs/plans/$P.md")
frentes "$A" comunicar "$P.9" "nada" > /dev/null
conferir "barrada-e-comunicada: destino que não é frente aberta sai" 2 "$?"
conferir "barrada-e-comunicada: destino inválido não grava" "$antes" "$(cat "$A/docs/plans/$P.md")"

# A envia o comunicado (o arquivo vivo é do próprio plano: o commit passa), e a B o lê.
git -C "$A" add -A
saida=$(cd "$A" && git commit -q -m "docs: comunicado para a frente 2" 2>&1)
conferir "b-recebe: o commit do comunicado passa" "0|" "$?|$saida"
git -C "$A" push -q origin HEAD:refs/heads/desenv 2> /dev/null
git -C "$B" fetch -q origin 2> /dev/null
git -C "$B" merge -q --ff-only origin/desenv 2> /dev/null
conferir "b-recebe: a B recebeu o comunicado" 0 "$(grep -c "C-051226-1432-$P.1 → $P.2:" "$B/docs/plans/$P.md" | awk '{ print ($1 == 1) ? 0 : 1 }')"
saida=$(frentes "$B" comunicados)
conferir "b-recebe: o comunicados sai" 0 "$?"
contem "b-recebe: o caso aparece para a B" "C-051226-1432-$P.1 → $P.2: @" "$saida"
contem "b-recebe: o texto do caso" "o relatório muda, veja $ALVO:10" "$saida"
conferir "b-recebe: a segunda leitura" "sem comunicados novos" "$(frentes "$B" comunicados)"
# O autor não recebe o próprio caso, e a frente 0 (nem destino nem autor) também não.
conferir "b-recebe: o autor não recebe o próprio caso" "sem comunicados novos" "$(frentes "$A" comunicados)"
# O comunicado vira o caso aberto que o commit cita: a B, que agora é recusada ao editar o arquivo da A, e o
# commit da A, ao tocar o arquivo da B, passam a citar o caso.
printf 'de novo\n' > "$A/$ALVO"
git -C "$A" add -- "$ALVO"
saida=$(cd "$A" && git commit -q -m "feat: de novo" 2>&1)
conferir "b-recebe: o commit cita o caso aberto" "$(m_da "$ALVO" "$P.2" "$P" T-003) mesmo caso: C-051226-1432-$P.1" "$saida"
limpar "$A"

# ======================================================================================================
# id-repetido (AC-913): dois planos abertos com o mesmo T-NNN reprovam o validador, dos dois lados.
# ======================================================================================================
D=$T/ids/docs/plans
mkdir -p "$D"
plano_p - > "$D/$P.md"
# Um plano ativo por vez: o segundo, que passa, e proposto; o proposto entra na conferencia conjunta.
plano_2 - T-101 | sed 's/^> status: em-implementacao$/> status: proposto/' > "$D/$P2.md"
saida=$(sh "$SCRIPTS/verificar-plano.sh" "$D/$P2.md" 2>&1)
conferir "id-repetido: ids distintos passam" 0 "$?"
plano_2 - T-002 > "$D/$P2.md"
saida=$(sh "$SCRIPTS/verificar-plano.sh" "$D/$P2.md" 2>&1)
conferir "id-repetido: o id repetido reprova" 1 "$?"
contem "id-repetido: a falha cita o id" "T-002" "$saida"
contem "id-repetido: a falha cita o outro plano" "$P" "$saida"
saida=$(sh "$SCRIPTS/verificar-plano.sh" "$D/$P.md" 2>&1)
conferir "id-repetido: reprova também do outro lado" 1 "$?"
contem "id-repetido: do outro lado, a falha cita o segundo plano" "$P2" "$saida"

# ======================================================================================================
# changelog-compartilhado (AC-913): o CHANGELOG.md em compartilhados dos dois planos passa no validador e
# no commit; sem a linha, os dois planos disputam o arquivo.
# ======================================================================================================
D=$T/changelog/docs/plans
mkdir -p "$D"
plano_p - > "$D/$P.md"
plano_2 - T-101 | sed 's/^> status: em-implementacao$/> status: proposto/' > "$D/$P2.md"
saida=$(sh "$SCRIPTS/verificar-plano.sh" "$D/$P2.md" 2>&1)
conferir "changelog-compartilhado: o validador passa" 0 "$?"
sed 's/^compartilhados: src\/comum.ts, CHANGELOG.md$/compartilhados: src\/comum.ts/' "$D/$P.md" > "$D/$P.md.novo"
mv "$D/$P.md.novo" "$D/$P.md"
plano_2 - T-101 "src/comum.ts" > "$D/$P2.md"
saida=$(sh "$SCRIPTS/verificar-plano.sh" "$D/$P2.md" 2>&1)
conferir "changelog-compartilhado: sem a linha, o validador reprova" 1 "$?"
contem "changelog-compartilhado: a falha cita o arquivo" "CHANGELOG.md" "$saida"
# O dono do arquivo e o commit, no repositório do cenário (A é a frente P.1, com o hook ligado).
saida=$(frentes "$A" dono CHANGELOG.md)
conferir "changelog-compartilhado: o dono sai" 3 "$?"
conferir "changelog-compartilhado: o dono diz compartilhado" "compartilhado" "$saida"
printf '# Changelog\n\n## Não lançado\n\n- mais um\n' > "$A/CHANGELOG.md"
git -C "$A" add -- CHANGELOG.md
saida=$(cd "$A" && git commit -q -m "docs: changelog" 2>&1)
conferir "changelog-compartilhado: o commit passa" "0|" "$?|$saida"
saida=$(trava "$A" Edit CHANGELOG.md)
conferir "changelog-compartilhado: a trava deixa passar" "0|" "$?|$saida"

# ======================================================================================================
# pode-sair-recusa (AC-913): o pode-sair recusa enquanto um plano diz não, e sai 0 quando todos dizem sim.
# ======================================================================================================
S=$T/pode
montar "$S" "sim — pronto" "não — falta o teste de fumaça"
saida=$(frentes "$S" pode-sair)
conferir "pode-sair-recusa: enquanto um diz não, sai" 1 "$?"
contem "pode-sair-recusa: o que diz sim aparece" "$P: sim — pronto" "$saida"
contem "pode-sair-recusa: o que diz não aparece" "$P2: não — falta o teste de fumaça" "$saida"
plano_2 "sim — fumaça feita" T-101 > "$S/docs/plans/$P2.md"
commitar "$S" "segundo plano pronto"
git -C "$S" push -q origin HEAD:refs/heads/desenv 2> /dev/null
saida=$(frentes "$S" pode-sair)
conferir "pode-sair-recusa: todos dizem sim, sai" 0 "$?"
contem "pode-sair-recusa: o segundo agora diz sim" "$P2: sim — fumaça feita" "$saida"
# O plano que perde a linha também recusa.
plano_2 - T-101 > "$S/docs/plans/$P2.md"
commitar "$S" "sem a linha"
saida=$(frentes "$S" pode-sair)
conferir "pode-sair-recusa: sem a linha, sai" 1 "$?"
contem "pode-sair-recusa: sem a linha" "$P2: falta a linha pode sair" "$saida"

# ======================================================================================================
# um-plano-duas-frentes-rebase (AC-913): o plano de devs 2, uma frente por worktree; cada uma escreve só na
# sua subseção de ## Comunicados e de ## Execução, e o rebase de uma sobre a outra sai 0.
# ======================================================================================================
A=$T/r-a
B=$T/r-b
novo_repo "$A" Ana
plano_p - > "$A/docs/plans/$P.md"
commitar "$A" "plano"
origin_de "$A"
ligar_hooks "$A"
worktree_de "$A" "$B" frente-b
frentes "$A" frente "$P" 1 > /dev/null
frentes "$B" frente "$P" 2 > /dev/null
PLANO_A=$A/docs/plans/$P.md
PLANO_B=$B/docs/plans/$P.md

(cd "$A" && PRUMO_AGORA=051226-1500 sh spec/_fontes/frentes.sh comunicar "$P.2" "o contrato muda") > /dev/null 2>&1
no_vivo "$PLANO_A" Execução 1 "- criar pedido, feito pela frente 1"
git -C "$A" add -A
saida=$(cd "$A" && git commit -q -m "docs: a frente 1 escreve" 2>&1)
conferir "um-plano-duas-frentes-rebase: o commit da frente 1 passa" "0|" "$?|$saida"
(cd "$B" && PRUMO_AGORA=051226-1500 sh spec/_fontes/frentes.sh comunicar "$P.1" "o relatório lê o pedido") > /dev/null 2>&1
no_vivo "$PLANO_B" Execução 2 "- relatório, feito pela frente 2"
git -C "$B" add -A
saida=$(cd "$B" && git commit -q -m "docs: a frente 2 escreve" 2>&1)
conferir "um-plano-duas-frentes-rebase: o commit da frente 2 passa" "0|" "$?|$saida"

saida=$(git -C "$B" rebase desenv 2>&1)
conferir "um-plano-duas-frentes-rebase: o rebase sai" 0 "$?"
for s in Comunicados Execução; do
  conferir "um-plano-duas-frentes-rebase: $s, frente 0 vazia" "" "$(sub_de "$PLANO_B" "$s" 0)"
done
c1=$(sub_de "$PLANO_B" Comunicados 1)
c2=$(sub_de "$PLANO_B" Comunicados 2)
contem "um-plano-duas-frentes-rebase: Comunicados, frente 1 tem o da frente 1" "C-051226-1500-$P.1 → $P.2:" "$c1"
nao_contem "um-plano-duas-frentes-rebase: Comunicados, frente 1 não tem o da frente 2" "$P.2 →" "$c1"
contem "um-plano-duas-frentes-rebase: Comunicados, frente 2 tem o da frente 2" "C-051226-1500-$P.2 → $P.1:" "$c2"
nao_contem "um-plano-duas-frentes-rebase: Comunicados, frente 2 não tem o da frente 1" "$P.1 →" "$c2"
conferir "um-plano-duas-frentes-rebase: Execução, frente 1" "- criar pedido, feito pela frente 1" "$(sub_de "$PLANO_B" Execução 1)"
conferir "um-plano-duas-frentes-rebase: Execução, frente 2" "- relatório, feito pela frente 2" "$(sub_de "$PLANO_B" Execução 2)"
saida=$(sh "$SCRIPTS/verificar-plano.sh" "$PLANO_B" 2>&1)
conferir "um-plano-duas-frentes-rebase: o validador aceita o resultado" 0 "$?"
# O mutante: duas frentes na mesma subseção conflitam no rebase, e o teste acima não passaria por acaso.
git -C "$A" worktree add -q -b mutante "$T/r-m" origin/desenv 2> /dev/null
git -C "$T/r-m" config user.name Caio
no_vivo "$T/r-m/docs/plans/$P.md" Execução 1 "- a outra frente escreve na subseção da frente 1"
git -C "$T/r-m" add -A
git -C "$T/r-m" commit -q -m "docs: invade a subseção" 2> /dev/null
git -C "$T/r-m" rebase desenv > /dev/null 2>&1
conferir "um-plano-duas-frentes-rebase mutante: a mesma subseção conflita (o rebase sai)" 1 "$?"
git -C "$T/r-m" rebase --abort > /dev/null 2>&1

# ======================================================================================================
# um-dev-so (AC-912): um dev só e um plano aberto, o projeto sai igual ao de hoje: nada pede frente nem
# comunicado, a trava e o commit não barram nem escrevem na tela, mesmo com registro de plano que fechou.
# ======================================================================================================
U=$T/um
novo_repo "$U" Ana
plano_um "sim — pronto" > "$U/docs/plans/$P1.md"
printf '# Changelog\n\n## Não lançado\n\n- teste\n' > "$U/CHANGELOG.md"
mkdir -p "$U/src/types"
printf 'original\n' > "$U/src/types/pedido.ts"
commitar "$U" "plano"
origin_de "$U"
ligar_hooks "$U"

saida=$(frentes "$U" comunicados)
conferir "um-dev-so: o comunicados sai" "0|sem comunicados novos" "$?|$saida"
saida=$(frentes "$U" ci)
conferir "um-dev-so: o ci sai" 0 "$?"
contem "um-dev-so: o ci" "ci: sem CI" "$saida"
saida=$(frentes "$U" pode-sair)
conferir "um-dev-so: o pode-sair sai" 0 "$?"
contem "um-dev-so: o pode-sair" "$P1: sim — pronto" "$saida"
saida=$(frentes "$U" faixa)
conferir "um-dev-so: a faixa" "0|" "$?|$saida"
printf 'um dev\n' > "$U/src/types/pedido.ts"
git -C "$U" add -- src/types/pedido.ts
saida=$(frentes "$U" indice)
conferir "um-dev-so: o indice, sem frente gravada" "0|" "$?|$saida"
saida=$(trava "$U" Edit src/types/pedido.ts)
conferir "um-dev-so: a trava, sem frente gravada" "0|" "$?|$saida"
saida=$(cd "$U" && git commit -q -m "feat: o contrato" 2>&1)
conferir "um-dev-so: o commit, sem frente gravada" "0|" "$?|$saida"

# O registro de um plano que já fechou: vale como sem frente gravada, e nada barra nem escreve.
REG=$(git -C "$U" rev-parse --git-path prumo-frente)
case $REG in /*) ;; *) REG=$U/$REG ;; esac
printf 'plano: docs/plans/051101-1-antigo.md\nfrente: 051101-1-antigo\nvistos:\ndev: Ana\n' > "$REG"
saida=$(frentes "$U" frente)
conferir "um-dev-so: o registro velho não vale" "1|sem frente gravada" "$?|$saida"
saida=$(trava "$U" Edit src/types/pedido.ts)
conferir "um-dev-so: a trava, com registro velho" "0|" "$?|$saida"
printf 'dois\n' > "$U/src/types/pedido.ts"
git -C "$U" add -- src/types/pedido.ts
saida=$(frentes "$U" indice)
conferir "um-dev-so: o indice, com registro velho" "0|" "$?|$saida"
saida=$(cd "$U" && git commit -q -m "feat: o contrato de novo" 2>&1)
conferir "um-dev-so: o commit, com registro velho" "0|" "$?|$saida"
saida=$(frentes "$U" comunicados)
conferir "um-dev-so: o comunicados, com registro velho" "0|sem comunicados novos" "$?|$saida"
# O validador do plano único, sem aviso de id repetido.
saida=$(sh "$SCRIPTS/verificar-plano.sh" "$U/docs/plans/$P1.md" 2>&1)
conferir "um-dev-so: o validador passa" 0 "$?"
nao_contem "um-dev-so: o validador não avisa id repetido" "ids repetidos" "$saida"

# ======================================================================================================
# execucao-livre: o `escreve` é previsão. Arquivo que ninguém previu passa na trava, no commit e na faixa; os
# dois no mesmo arquivo não previsto dão conflito visível no rebase; o arquivo da outra frente segue barrado;
# a retomada com a árvore suja (arquivo que não é da tarefa) integra com `rebase --autostash`.
# ======================================================================================================
A=$T/e-a
B=$T/e-b
novo_repo "$A" Ana
plano_p - > "$A/docs/plans/$P.md"
for a in src/types/pedido.ts src/pedidos/criar.ts src/relatorio/relatorio.ts src/livre.ts src/solto.ts; do
  mkdir -p "$(dirname -- "$A/$a")"
  printf 'original de %s\n' "$a" > "$A/$a"
done
printf '# Changelog\n\n## Não lançado\n\n- teste\n' > "$A/CHANGELOG.md"
printf 'x\n' > "$A/src/comum.ts"
commitar "$A" "plano"
origin_de "$A"
ligar_hooks "$A"
worktree_de "$A" "$B" frente-e
frentes "$A" frente "$P" 1 > /dev/null
frentes "$B" frente "$P" 2 > /dev/null
# 1. o arquivo que ninguém previu: trava, commit e faixa passam
saida=$(trava "$A" Edit src/livre.ts)
conferir "execucao-livre: a trava deixa o arquivo que ninguém previu" "0|" "$?|$saida"
printf 'frente 1\n' > "$A/src/livre.ts"
printf 'criar\n' >> "$A/src/pedidos/criar.ts"
git -C "$A" add -- src/livre.ts src/pedidos/criar.ts
saida=$(cd "$A" && git commit -q -m "feat: T-002 criar e o ajuste que o AC pediu" 2>&1)
conferir "execucao-livre: o commit leva o arquivo que ninguém previu" "0|" "$?|$saida"
saida=$(frentes "$A" faixa)
conferir "execucao-livre: a faixa deixa o arquivo que ninguém previu" "0|" "$?|$saida"
git -C "$A" push -q origin HEAD:desenv 2> /dev/null
# 2. a outra frente muda o mesmo arquivo não previsto: o conflito aparece no rebase, e não passa calado
printf 'frente 2\n' > "$B/src/livre.ts"
printf 'relatorio\n' >> "$B/src/relatorio/relatorio.ts"
git -C "$B" add -- src/livre.ts src/relatorio/relatorio.ts
saida=$(cd "$B" && git commit -q -m "feat: T-003 relatorio e o ajuste que o AC pediu" 2>&1)
conferir "execucao-livre: o commit da outra frente passa" "0|" "$?|$saida"
git -C "$B" fetch -q origin 2> /dev/null
saida=$(git -C "$B" rebase origin/desenv 2>&1)
conferir "execucao-livre: o mesmo arquivo não previsto conflita no rebase" 1 "$?"
contem "execucao-livre: o conflito nomeia o arquivo" "src/livre.ts" "$saida"
git -C "$B" rebase --abort > /dev/null 2>&1
# 3. o arquivo da outra frente segue barrado
saida=$(trava "$A" Edit src/relatorio/relatorio.ts)
conferir "execucao-livre: a trava segue barrando o arquivo da outra frente" 2 "$?"
# 4. a retomada com a árvore suja: o arquivo que não é da tarefa fica intocado e o rebase --autostash integra
git -C "$B" reset -q --hard HEAD~1
printf 'relatorio\n' >> "$B/src/relatorio/relatorio.ts"
printf 'meio feito\n' > "$B/src/solto.ts"
git -C "$B" add -- src/relatorio/relatorio.ts
saida=$(cd "$B" && git commit -q -m "feat: T-003 relatorio" 2>&1)
conferir "execucao-livre: o commit por caminho com a árvore suja" "0|" "$?|$saida"
saida=$(git -C "$B" rebase --autostash origin/desenv 2>&1)
conferir "execucao-livre: o rebase --autostash com a árvore suja sai 0" 0 "$?"
conferir "execucao-livre: o arquivo sujo continua sujo e intocado" "meio feito" "$(tail -1 "$B/src/solto.ts")"

# ---- morto-por-sinal ----
# O teste morto por HUP, INT ou TERM diz o sinal, já tinha dito que começou, sai com 128 mais o sinal e
# não deixa a pasta temporária. A cópia roda no modo PRUMO_CENARIO_AUTOSINAL (lá em cima), com o TMPDIR
# numa pasta só dela, para ver que o mktemp dela não sobrou. A guarda de recursão é a mesma variável: a
# cópia só chega aqui se o trap não a matasse, e então não repete a parte.
if [ -z "${PRUMO_CENARIO_AUTOSINAL:-}" ]; then
  for sinal in HUP INT TERM; do
    case $sinal in HUP) cod_esperado=129 ;; INT) cod_esperado=130 ;; *) cod_esperado=143 ;; esac
    # O sinal ignorado na entrada não se captura: um sh em segundo plano ignora INT, e o nohup, HUP. Se
    # este teste roda assim, o caso desse sinal não tem o que provar e fica de fora.
    if ! sh -c 'trap "exit 0" "$1"; kill -s "$1" $$; exit 3' sh "$sinal"; then
      printf 'frentes-cenario: %s ignorado na entrada, o caso dele fica de fora\n' "$sinal"
      continue
    fi
    mkdir "$T/sinal-$sinal"
    saida=$(PRUMO_CENARIO_AUTOSINAL=$sinal TMPDIR=$T/sinal-$sinal sh "$KIT/tests/frentes-cenario.test.sh" 2>&1)
    cod=$?
    conferir "morto-por-sinal: o código, $sinal" "$cod_esperado" "$cod"
    contem "morto-por-sinal: a mensagem nomeia o sinal, $sinal" "morto pelo sinal $sinal" "$saida"
    contem "morto-por-sinal: a linha de progresso, $sinal" "frentes-cenario: começando" "$saida"
    sobra=$(ls -A "$T/sinal-$sinal")
    conferir "morto-por-sinal: a pasta temporária não sobra, $sinal" "" "$sobra"
  done
fi

# ---- o resultado ----
if [ "$falhou" -gt 0 ]; then
  printf '%s' "$falhas"
fi
printf 'frentes-cenario: %s ok, %s falha(s)\n' "$passou" "$falhou"
[ "$falhou" -eq 0 ]
