#!/bin/sh
# A porta de instalação, provada sem o agente: o instalador num projeto de fixture sem spec, com o
# kit na pasta de cima, como o usuário o clona. As duas etapas do instalar.py rodam a partir do
# projeto; o que o agente decidiria (os runtimes, os opcionais, o ignore do Passo 2, os modelos e as
# lacunas das instâncias) sai da fixture abaixo. Depois, três cobranças independentes do roteiro: as
# instâncias que a instalação tem de produzir, o diagnóstico do atualizar.py sem cópia direta fora
# de dia e os harnesses instalados verdes. Uma flag errada na chamada do instalar.py deixa este
# harness vermelho.
#
# Uso: sh instalacao.test.sh

set -u
KIT=$(cd "$(dirname "$0")/.." && pwd)
T=$(mktemp -d)
# Passando, limpa a pasta. Numa falha (contagem > 0 ou saída != 0) deixa a pasta e imprime o caminho,
# para o CI listá-la.
limpa() {
  st=$?
  if [ "$st" -ne 0 ] || [ "${falhas:-0}" -gt 0 ]; then
    printf 'instalacao: pasta de trabalho mantida em %s\n' "$T"
    return 0
  fi
  chmod -R u+w "$T" 2>/dev/null
  rm -rf "$T"
}
trap limpa EXIT
export HOME="$T/home" GIT_CONFIG_GLOBAL="$T/gitconfig" GIT_CONFIG_NOSYSTEM=1
unset PRUMO
mkdir -p "$HOME"
git config --global user.name Teste
git config --global user.email teste@example.com
git config --global init.defaultBranch main
ok=0
falhas=0
conferir() {
  if [ "$2" = "$3" ]; then
    ok=$((ok + 1))
    printf 'ok     %s\n' "$1"
  else
    falhas=$((falhas + 1))
    printf 'FALHA  %s (esperado %s, veio %s)\n' "$1" "$2" "$3"
  fi
}

# O kit na pasta de cima: o HEAD do kit, com o instalar.py, o motor, o atualizar.py, o maquina.json
# e o pecas/claude/settings.json de agora, que são o que se testa e não são peças do manifesto (o clone
# segue limpo para o --aplicar).
P="$T/projetos"
mkdir -p "$P"
git clone -q "$KIT" "$P/prumo"
for f in instalar.py atualizar.py maquina.json pecas/claude/settings.json; do cp "$KIT/$f" "$P/prumo/$f"; done
rm -rf "$P/prumo/instalador"
cp -R "$KIT/instalador" "$P/prumo/instalador"
for d in pecas/scripts pecas/claude/hooks pecas/opencode/plugins pecas/mcp; do rm -rf "$P/prumo/$d" && cp -R "$KIT/$d" "$P/prumo/$d"; done
rm -rf "$P/prumo/instalador/__pycache__"
# O clone passa a ter o working tree do kit como commit: a instalação recusa kit sujo em peça do
# manifesto, e o que este harness copia é a versão que ele quer testar.
(cd "$P/prumo" && git add -A && git commit -q -m "kit do working tree")

# O projeto: Laravel + Quasar mínimo, sem spec, num repositório git.
A="$P/loja"
mkdir -p "$A/app/Models" "$A/routes" "$A/frontend/src/pages"
printf '<?php\n' > "$A/artisan"
printf '{"require": {"laravel/framework": "^11.0"}}\n' > "$A/composer.json"
printf '<?php\nnamespace App\\Models;\nclass Pedido {}\n' > "$A/app/Models/Pedido.php"
printf '<?php\n' > "$A/routes/web.php"
printf '{"dependencies": {"quasar": "^2.0", "vue": "^3.0"}}\n' > "$A/frontend/package.json"
(cd "$A" && git init -q && git add -A && git commit -q -m "projeto")

# O que o agente faria antes da instalação: o ignore (Passo 2), as respostas do Passo 4 e o kit.json
# inicial. As flags explícitas vencem o que já estiver respondido no kit.json.
printf 'spec/\n.claude\n.opencode\nCLAUDE.md\nAGENTS.md\n.mcp.json\nopencode.json\n' >> "$A/.git/info/exclude"
printf 'docs/\n' > "$A/.gitignore"
mkdir -p "$A/spec/_fontes"
printf '{"runtimes": ["claude", "opencode"], "opcionais": {"custo": true, "release": false}}\n' > "$A/spec/_fontes/kit.json"

# A instalação, em duas chamadas reais do instalar.py a partir do projeto.
(cd "$A" && python3 "$P/prumo/instalar.py" --projeto "$A" --etapa ignorar --ignorar maquina --sem-perguntas) \
  > "$T/instalar-ignorar.out" 2>&1
r=$?
conferir "a etapa ignorar do instalar sai 0" 0 "$r"
[ "$r" -eq 0 ] || tail -5 "$T/instalar-ignorar.out" | sed 's/^/       /'

(cd "$A" && python3 "$P/prumo/instalar.py" --projeto "$A" --etapa maquina \
  --runtimes claude,opencode --sem-perguntas \
  --opcional custo=sim --opcional release=nao \
  --opcional verificar-comentarios=sim --opcional verificar-documentacao=sim \
  --opcional verificar-template=sim --opcional verificar-entrega=sim \
  --opcional navegador=sim) > "$T/instalar-maquina.out" 2>&1
r=$?
conferir "a etapa maquina do instalar sai 0" 0 "$r"
[ "$r" -eq 0 ] || tail -5 "$T/instalar-maquina.out" | sed 's/^/       /'

# As lacunas que o agente preencheria nos passos seguintes.
# O -i.bak colado vale no sed do GNU e no do macOS, que pede o sufixo; o .bak sai em seguida.
for f in "$A"/.claude/agents/*.md "$A"/.opencode/agents/*.md "$A/opencode.json"; do
  sed -i.bak 's/<MODELO_LEVE>/modelo-leve/g; s/<MODELO_PLENO>/modelo-pleno/g; s/<MODELO_PRINCIPAL>/modelo-principal/g' "$f" && rm "$f.bak"
done
sed -i.bak 's#"__COMANDOS_DE_VERIFICACAO__"#"Bash(php artisan test:*)"#; s#__FRONT_BUILD_DIRS__#frontend/dist#g' "$A/.claude/settings.json" \
  && rm "$A/.claude/settings.json.bak"
# D19: o projeto de teste é Laravel (tem artisan), e a instalação não leva servidor de stack: o .mcp.json
# tem só os dois servidores gerais, e o opencode.json não tem o bloco mcp.
r=1
[ -f "$A/artisan" ] && [ -f "$A/composer.json" ] && r=0
conferir "o projeto de teste tem artisan e composer.json (D19)" 0 "$r"
conferir ".mcp.json instalado leva só os servidores gerais (D19)" "chrome-devtools-mcp,context7" \
  "$(python3 -c 'import json,sys; print(",".join(sorted(json.load(open(sys.argv[1]))["mcpServers"])))' "$A/.mcp.json")"
conferir "opencode.json instalado não tem o bloco mcp (D19)" "False" \
  "$(python3 -c 'import json,sys; print("mcp" in json.load(open(sys.argv[1])))' "$A/opencode.json")"

# 1. As instâncias que a instalação tem de produzir: a lista é deste harness, não do roteiro.
for i in .claude/skills/spec-analyze/SKILL.md spec/_fontes/feature.md spec/_fontes/backup.sh \
  spec/_fontes/verificar-inventario.sh spec/_fontes/hooks/spec-acompanha .claude/settings.json \
  .claude/settings.local.json .claude/agents/mecanico.md \
  .claude/agents/pleno.md .claude/agents/levantamento.md .claude/agents/navegador.md \
  .opencode/agents/mecanico.md .opencode/agents/navegador.md .opencode/agents/pleno.md \
  .claude/agents/etapa.md .opencode/agents/etapa.md .mcp.json \
  .claude/agents/juiz-forte.md .claude/agents/juiz-medio.md .opencode/agents/juiz-forte.md \
  .opencode/agents/juiz-medio.md spec/_fontes/juiz.md \
  opencode.json spec/_fontes/verificar-entrega.sh .claude/medir-mcp.py \
  .claude/hooks/trava-aprovacao.py .claude/hooks/trava-frente.py .claude/hooks/prumo_frente/regra.py .claude/hooks/prumo_frente/__init__.py \
  spec/_fontes/frentes.sh spec/_fontes/frentes/indice.sh \
  spec/_fontes/frentes/trailer.sh spec/_fontes/frentes/readme.sh spec/_fontes/frentes/prompts.sh \
  spec/_fontes/frentes/assumir.sh spec/_fontes/hooks/frente-commit spec/_fontes/hooks/frente-trailer spec/_fontes/hooks/aviso-painel; do
  [ -f "$A/$i" ]
  conferir "instância no lugar: $i" 0 $?
done
find "$A/.claude/hooks/guarda" -name __pycache__ > "$T/pyc"
conferir "a instalação não leva __pycache__ da guarda" 0 "$(wc -l < "$T/pyc" | tr -d ' ')"
# O teste e a tabela da trava ficam no kit (AC-3407): de safety-net, o projeto leva só o gancho, o plugin e o teste dele.
conferir "a instalação não leva o teste nem a tabela da trava" \
  ".claude/hooks/safety-net.sh .opencode/plugins/safety-net.js .opencode/plugins/safety-net.test.mjs " \
  "$(cd "$A" && find .claude .opencode -type f -name 'safety-net*' | LC_ALL=C sort | tr '\n' ' ')"
# No projeto, a prova de que a trava está de pé é o --explicar: passa o comando comum e barra o que apaga.
conferir "a trava instalada responde ao --explicar" "passa|barra" \
  "$(cd "$A" && for c in 'git status' 'git reset --hard'; do python3 .claude/hooks/guarda/guarda.py --explicar "$c" |
    sed -n '1s/:.*//p;1{/^passa$/p;}'; done | paste -sd'|' -)"
# A pasta guarda/ instalada é a do kit, arquivo a arquivo (o __pycache__ fica de fora): um arquivo que a instalação
# deixe de levar, ou troque, reprova aqui.
diff -r -x __pycache__ "$P/prumo/pecas/claude/hooks/guarda" "$A/.claude/hooks/guarda" > "$T/guarda.diff" 2>&1
conferir "a pasta guarda/ instalada é a do kit, arquivo a arquivo (sem __pycache__)" 0 $?
grep -c 'Agent(claude)' "$A/.claude/settings.json" > "$T/n"
conferir "o embutido caro fica negado (Agent(claude) no deny)" 1 "$(cat "$T/n")"

# O runtime sozinho (--runtimes opencode): num projeto de fixture à parte, com o mesmo Laravel mínimo. Sai 0, leva o
# .opencode e, no .claude, só o que o OpenCode também usa (o sinal runtime do maquina.json): as travas, a guarda, o
# settings.json e a lista do projeto, as skills do processo e o medidor de gasto. Nada só do Claude Code (agentes,
# avisos, rodapé, settings.local.json).
B="$P/loja-opencode"
mkdir -p "$B/app/Models" "$B/routes" "$B/frontend/src/pages"
printf '<?php\n' > "$B/artisan"
printf '{"require": {"laravel/framework": "^11.0"}}\n' > "$B/composer.json"
printf '<?php\nnamespace App\\Models;\nclass Pedido {}\n' > "$B/app/Models/Pedido.php"
printf '<?php\n' > "$B/routes/web.php"
printf '{"dependencies": {"quasar": "^2.0", "vue": "^3.0"}}\n' > "$B/frontend/package.json"
(cd "$B" && git init -q && git add -A && git commit -q -m "projeto")
printf 'spec/\n.opencode\nCLAUDE.md\nAGENTS.md\nopencode.json\n' >> "$B/.git/info/exclude"
mkdir -p "$B/spec/_fontes"
printf '{"runtimes": ["opencode"], "opcionais": {"custo": true, "release": false}}\n' > "$B/spec/_fontes/kit.json"
(cd "$B" && python3 "$P/prumo/instalar.py" --projeto "$B" --etapa ignorar --ignorar maquina --sem-perguntas) \
  > "$T/instalar-oc-ignorar.out" 2>&1
(cd "$B" && python3 "$P/prumo/instalar.py" --projeto "$B" --etapa maquina --runtimes opencode --sem-perguntas \
  --opcional custo=sim --opcional release=nao) > "$T/instalar-oc-maquina.out" 2>&1
r=$?
conferir "o --runtimes opencode sozinho: a etapa maquina do instalar sai 0" 0 "$r"
r=0; [ -f "$B/.opencode/agents/mecanico.md" ] || r=1
conferir "o --runtimes opencode sozinho: leva o .opencode/agents/mecanico.md" 0 "$r"
(cd "$B/.claude" && find . -type f ! -path './hooks/guarda/*' ! -path './hooks/prumo_frente/*' | LC_ALL=C sort) \
  > "$T/oc.claude"
printf './%s\n' .gitignore guarda.json medir-consumo.py medir-consumo.test.py tabela_precos.py hooks/safety-net.sh hooks/trava-aprovacao.py \
  hooks/trava-aprovacao.test.py hooks/trava-frente.py hooks/trava-pleno.py hooks/trava-pleno.test.py settings.json \
  skills/consumo/SKILL.md skills/prumo/SKILL.md skills/spec-analyze/SKILL.md skills/spec/SKILL.md \
  | LC_ALL=C sort > "$T/oc.esperado"
diff "$T/oc.esperado" "$T/oc.claude" > "$T/oc.diff" 2>&1
r=$?
conferir "o --runtimes opencode sozinho: o .claude leva só as travas, a lista, o processo e o medidor" 0 "$r"
[ "$r" -eq 0 ] || sed 's/^/       /' "$T/oc.diff"
diff -r -x __pycache__ "$P/prumo/pecas/claude/hooks/guarda" "$B/.claude/hooks/guarda" > "$T/oc-guarda.diff" 2>&1
conferir "o --runtimes opencode sozinho: a pasta guarda/ instalada é a do kit, arquivo a arquivo" 0 $?

# 2. O diagnóstico do atualizar.py, logo depois da instalação: nenhuma cópia direta fora de dia.
(cd "$A" && python3 "$P/prumo/atualizar.py") > "$T/diag.out" 2>&1
conferir "o diagnóstico logo depois da instalação não acusa cópia direta fora de dia" 0 \
  "$(grep -cE '^ *(falta|defasada|editada|modo|merge|fork) ' "$T/diag.out")"

# 3. Os harnesses instalados, cada um pelo interpretador do próprio tipo. Rodam em paralelo (até 8, ou o que
# a máquina tiver), cada um com a saída na sua pasta; a conferência sai depois, na ordem da lista.
cd "$A" || exit 1
H="$T/instalados"
mkdir -p "$H"
find .claude .opencode spec/_fontes -name '*.test.py' -o -name '*.test.sh' -o -name '*.test.mjs' | sort > "$H/lista"
JOBS=$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 4)
[ "$JOBS" -gt 8 ] && JOBS=8
[ "$JOBS" -lt 1 ] && JOBS=1
# A identidade de cada harness é o número da sua linha na lista, que nomeia o .out e o .cod (nome derivado do
# caminho não é injetivo); o par "número, caminho" segue ao xargs -0.
cat > "$H/rodar.sh" <<'SH'
# rodar.sh PASTA N HARNESS: roda o harness pelo interpretador do próprio tipo; saída e código vão à PASTA
[ $# -ge 3 ] || exit 0
d=$1; i=$2; h=$3
case $h in
  *.py) cmd=python3 ;;
  *.mjs) cmd=node ;;
  *) case $(head -1 "$h") in *bash*) cmd=bash ;; *) cmd=sh ;; esac ;;
esac
( exec $cmd "$h" ) > "$d/$i.out" 2>&1 < /dev/null
echo $? > "$d/$i.cod"
SH
awk '{ print NR; print }' "$H/lista" | tr '\n' '\0' | xargs -0 -n 2 -P "$JOBS" sh "$H/rodar.sh" "$H"
i=0
while IFS= read -r h; do
  i=$((i + 1))
  r=$(cat "$H/$i.cod" 2>/dev/null)
  case $r in '' | *[!0-9]*) r="não rodou" ;; esac
  conferir "harness instalado verde: $h" 0 "$r"
  if [ "$r" != 0 ]; then
    if [ -s "$H/$i.out" ]; then
      tail -40 "$H/$i.out" | sed 's/^/       /'
    else
      printf '       (saída vazia, código %s)\n' "$r"
    fi
  fi
done < "$H/lista"

# 4. O miolo das frentes no projeto instalado: a trava-frente com o regra.py no lugar, o frentes.sh prompts
# num plano de dois devs e o rodapé Plano e Frente que o commit-msg grava. O projeto de dois devs versiona o
# spec/ e o docs/ (kit.json, git.versionar), e o core.hooksPath é o que o `--trava sim` ligaria.
rm -f .gitignore
printf '.claude\n.opencode\nCLAUDE.md\nAGENTS.md\n.mcp.json\nopencode.json\n' > .git/info/exclude
python3 - <<'PY'
import json
caminho = "spec/_fontes/kit.json"
dados = json.load(open(caminho, encoding="utf-8"))
dados["git"] = {"versionar": "ambos"}
json.dump(dados, open(caminho, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
PY
PI=051226-3-pedido-instalado
mkdir -p docs/plans
cat > "docs/plans/$PI.md" <<EOF
# Feature: Pedido instalado

> status: aprovado

## Histórias

#### AC-001 — Contrato do pedido
#### AC-002 — Criar pedido
#### AC-003 — Relatório

## Grafo de execução

\`\`\`plano
limite: 2
devs: 2
justificativa: teste de instalação
parada: etapa vermelha para a fila
motivo_serial: a fundação congela o contrato antes das frentes

### T-001 — Contrato [pendente]
- refs: AC-001
- depende: -
- escreve: app/Models/Base.php
- possui: ContratoPedido
- le: -
- contexto: -
- prova: o contrato existe
- verifica: php artisan test --filter t001
- executor: mecanico
- frente: 0

### T-002 — Criar [pendente]
- refs: AC-002
- depende: T-001
- escreve: app/Models/Pedido.php
- possui: -
- le: ContratoPedido
- contexto: -
- prova: o pedido é criado
- verifica: php artisan test --filter t002
- executor: mecanico
- frente: 1

### T-003 — Relatório [pendente]
- refs: AC-003
- depende: T-001
- escreve: routes/web.php
- possui: -
- le: ContratoPedido
- contexto: -
- prova: o relatório lista o pedido
- verifica: php artisan test --filter t003
- executor: mecanico
- frente: 2
\`\`\`

## Orientação por frente

### Frente 1
objetivo: Criar o pedido.
da fundação: O contrato do pedido, em app/Models/Base.php.
cuidado: -

### Frente 2
objetivo: O relatório do pedido.
da fundação: O mesmo contrato.
cuidado: Não mexa em app/Models/Pedido.php.

## Comunicados

### Frente 0

### Frente 1

### Frente 2

## Execução

### Frente 0

### Frente 1

### Frente 2
EOF
git add -A && git commit -q -m "base"
conferir "instalado: o commit base" 0 $?

# O miolo da trava-frente: o lançador instalado barra com o regra.py no lugar (saída 2, a mensagem do contrato)
# e deixa passar o que é da frente gravada.
sh spec/_fontes/frentes.sh frente "$PI" 1 > "$T/frente.out" 2>&1
conferir "instalado: a frente 1 grava" 0 $?
evento() { printf '{"tool_name":"Edit","tool_input":{"file_path":"%s/%s"},"cwd":"%s"}' "$A" "$1" "$A"; }
evento routes/web.php | CLAUDE_PROJECT_DIR=$A python3 .claude/hooks/trava-frente.py > "$T/trava.out" 2>&1
conferir "instalado: a trava-frente barra o arquivo de outra frente (saída 2)" 2 $?
conferir "instalado: a trava-frente diz de quem é" \
  "routes/web.php é da frente $PI.2 (plano $PI, T-003). Não edite: registre em ## Comunicados → $PI.2, no seu arquivo vivo." "$(cat "$T/trava.out")"
evento app/Models/Pedido.php | CLAUDE_PROJECT_DIR=$A python3 .claude/hooks/trava-frente.py > "$T/trava.out" 2>&1
conferir "instalado: a trava-frente deixa passar o arquivo da própria frente" "0|" "$?|$(cat "$T/trava.out")"

# O frentes.sh prompts num plano de dois devs: um prompt por frente e o README, e o --conferir confere.
sh spec/_fontes/frentes.sh prompts "$PI" > "$T/prompts.out" 2>&1
conferir "instalado: o frentes.sh prompts sai 0 num plano de dois devs" 0 $?
[ -s "$T/prompts.out" ] || tail -3 "$T/prompts.out"
for f in "docs/plans/$PI/frente-1/prompt.md" "docs/plans/$PI/frente-2/prompt.md" "docs/plans/$PI/README.md"; do
  [ -f "$f" ]
  conferir "instalado: o prompts grava $f" 0 $?
done
sh spec/_fontes/frentes.sh prompts --conferir "$PI" > "$T/conferir.out" 2>&1
conferir "instalado: o prompts --conferir passa" 0 $?
git add -A && git commit -q -m "prompts"
conferir "instalado: o commit dos prompts passa" 0 $?

# O rodapé: o hook do commit-msg do projeto instalado grava Plano e Frente pelo T-NNN do assunto, e a
# frente errada é recusada, sem commit novo (caso instalado-grava-rodape).
git config core.hooksPath spec/_fontes/hooks
printf '<?php // criar\n' > app/Models/Pedido.php
git add app/Models/Pedido.php
git commit -q -m "feat: T-002 cria o pedido" > "$T/commit.out" 2>&1
conferir "instalado-grava-rodape: o commit da própria frente passa" 0 $?
[ "$(git log -1 --format=%B | grep -c "^Plano: $PI\$")" -eq 1 ]
conferir "instalado-grava-rodape: o rodapé tem Plano" 0 $?
[ "$(git log -1 --format=%B | grep -c "^Frente: $PI.1\$")" -eq 1 ]
conferir "instalado-grava-rodape: o rodapé tem Frente" 0 $?
antes=$(git rev-parse HEAD)
printf '<?php // criar de novo\n' > app/Models/Pedido.php
git add app/Models/Pedido.php
git commit -q -m "feat: T-003 faz o relatório" > "$T/commit.out" 2>&1
conferir "instalado-grava-rodape: o commit com o T-NNN de outra frente é recusado" 1 $?
conferir "instalado-grava-rodape: a mensagem da recusa" "T-003 é da frente $PI.2; esta pasta está na frente $PI.1" "$(cat "$T/commit.out")"
conferir "instalado-grava-rodape: a recusa não criou commit" "$antes" "$(git rev-parse HEAD)"

printf 'instalacao: %s ok, %s falha(s)\n' "$ok" "$falhas"
[ "$falhas" -eq 0 ]
