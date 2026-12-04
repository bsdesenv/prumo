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
trap 'chmod -R u+w "$T" 2>/dev/null; rm -rf "$T"' EXIT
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
rm -rf "$P/prumo/pecas/scripts" && cp -R "$KIT/pecas/scripts" "$P/prumo/pecas/scripts"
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
sed -i.bak "s#<CAMINHO_ABSOLUTO_ARTISAN>#$A/artisan#g" "$A/.mcp.json" && rm "$A/.mcp.json.bak"

# 1. As instâncias que a instalação tem de produzir: a lista é deste harness, não do roteiro.
for i in .claude/skills/spec-analyze/SKILL.md spec/_fontes/feature.md spec/_fontes/backup.sh \
  spec/_fontes/verificar-inventario.sh spec/_fontes/hooks/spec-acompanha .claude/settings.json \
  .claude/settings.local.json .claude/hooks/safety-net.fixtures.txt .claude/agents/mecanico.md \
  .claude/agents/pleno.md .claude/agents/levantamento.md .claude/agents/navegador.md \
  .opencode/agents/mecanico.md .opencode/agents/navegador.md .opencode/agents/pleno.md \
  .claude/agents/etapa.md .opencode/agents/etapa.md .mcp.json \
  opencode.json spec/_fontes/verificar-entrega.sh .claude/medir-mcp.py; do
  [ -f "$A/$i" ]
  conferir "instância no lugar: $i" 0 $?
done
grep -c 'Agent(claude)' "$A/.claude/settings.json" > "$T/n"
conferir "o embutido caro fica negado (Agent(claude) no deny)" 1 "$(cat "$T/n")"

# 2. O diagnóstico do atualizar.py, logo depois da instalação: nenhuma cópia direta fora de dia.
(cd "$A" && python3 "$P/prumo/atualizar.py") > "$T/diag.out" 2>&1
conferir "o diagnóstico logo depois da instalação não acusa cópia direta fora de dia" 0 \
  "$(grep -cE '^ *(falta|defasada|editada|modo|merge|fork) ' "$T/diag.out")"

# 3. Os harnesses instalados, cada um pelo interpretador do próprio tipo.
cd "$A" || exit 1
for h in $(find .claude .opencode spec/_fontes -name '*.test.py' -o -name '*.test.sh' -o -name '*.test.mjs' | sort); do
  case $h in
    *.py) cmd=python3 ;;
    *.mjs) cmd=node ;;
    *) case $(head -1 "$h") in *bash*) cmd=bash ;; *) cmd=sh ;; esac ;;
  esac
  $cmd "$h" > "$T/h.out" 2>&1
  r=$?
  conferir "harness instalado verde: $h" 0 "$r"
  [ "$r" -eq 0 ] || tail -5 "$T/h.out" | sed 's/^/       /'
done

printf 'instalacao: %s ok, %s falha(s)\n' "$ok" "$falhas"
[ "$falhas" -eq 0 ]
