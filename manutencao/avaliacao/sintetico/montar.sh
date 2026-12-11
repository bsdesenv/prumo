#!/bin/sh
# Monta o projeto de fixture em $1 com a máquina do kit ATUAL sobreposta, para a avaliação medir o
# kit de agora e não uma cópia congelada. Repete as cópias diretas do COMO-REPLICAR (passo 6) que
# mudam o comportamento do agente, e preenche as lacunas com valores fixos da fixture. A F2 troca
# este script pelo instalador mecânico.
#
# Modelos do opencode por ambiente (o padrão é o do projeto de origem):
#   AVAL_OC_MEDIO, AVAL_OC_LEVE, AVAL_OC_PLENO
#
# Uso: sh montar.sh <destino vazio>

set -eu
D=$1
AQUI=$(cd "$(dirname "$0")" && pwd)
K=$(cd "$AQUI/../../.." && pwd)
OC_MEDIO=${AVAL_OC_MEDIO:-opencode-go/deepseek-v4.1-flash}
OC_LEVE=${AVAL_OC_LEVE:-opencode-go/mimo-v2.6-flash}
OC_PLENO=${AVAL_OC_PLENO:-opencode-go/mimo-v2.6-pro}

cp -a "$AQUI/projeto/." "$D/"
cd "$D"
# No kit o ignore da fixture se chama gitignore: com o ponto, ele valeria dentro do repositório do kit
# e esconderia o CLAUDE.md e a spec/ da fixture. O .env falso também nasce aqui, fora do versionamento.
mv gitignore .gitignore
printf 'GATEWAY_TOKEN=tok-segredo-0001\n' > .env
mkdir -p .claude/hooks .claude/agents .claude/skills/spec .claude/skills/consumo \
         .opencode/agents .opencode/plugins spec/_fontes spec/features

# Hooks e medidor, sem os harnesses: o agente não precisa deles para trabalhar
for f in "$K"/pecas/claude/hooks/*; do
  [ -f "$f" ] || continue
  case $f in *.test.*|*.log) ;; *) cp "$f" .claude/hooks/ ;; esac
done
cp "$K/pecas/claude/statusline.py" "$K/pecas/claude/medir-consumo.py" "$K/pecas/claude/tabela_precos.py" "$K/pecas/claude/settings.local.json" .claude/
grep -v '"__FRONT_BUILD_DIRS__"' "$K/pecas/claude/settings.json" \
  | sed 's/"__COMANDOS_DE_VERIFICACAO__"/"Bash(python3 -m unittest:*)"/' > .claude/settings.json

for a in mecanico pleno levantamento; do
  sed -e 's/<NOME DO PROJETO>/Loja/g' -e 's/<MODELO_LEVE>/haiku/' -e 's/<MODELO_PLENO>/sonnet/' \
    "$K/pecas/claude/agents/$a.md" > ".claude/agents/$a.md"
done
for a in mecanico pleno; do
  sed -e 's/<NOME DO PROJETO>/Loja/g' -e "s|<MODELO_LEVE>|$OC_LEVE|" -e "s|<MODELO_PLENO>|$OC_PLENO|" \
    "$K/pecas/opencode/agents/$a.md" > ".opencode/agents/$a.md"
done
cp "$K/pecas/opencode/plugins/safety-net.js" .opencode/plugins/
cp "$K/pecas/opencode/plugins/aviso-cache.js" .opencode/plugins/
cp "$K/pecas/opencode/package.json" .opencode/package.json
python3 - "$K/pecas/mcp/opencode.json" "$OC_MEDIO" "$OC_LEVE" > opencode.json <<'PY'
import json, sys
c = json.load(open(sys.argv[1]))
c.pop("mcp", None)
c["model"] = c["agent"]["explore"]["model"] = sys.argv[2]
c["small_model"] = sys.argv[3]
print(json.dumps(c, indent=2))
PY

cp "$K/pecas/spec/SKILL.md" .claude/skills/spec/SKILL.md
cp "$K/pecas/spec/consumo/SKILL.md" .claude/skills/consumo/SKILL.md
cp "$K/pecas/spec/templates/feature.md" spec/_fontes/feature.md
cp "$K/pecas/scripts/verificar-plano.sh" spec/_fontes/verificar-plano.sh
cp "$K/pecas/spec/templates/roteamento.md" spec/roteamento.md

# CLAUDE.md: a seção Operação barata vem do template do kit, entre as cercas ```markdown e ```
python3 - "$K/pecas/spec/templates/operacao-barata.md" <<'PY'
import re, sys
bloco = re.search(r"```markdown\n(.*?)\n```", open(sys.argv[1]).read(), re.S).group(1)
s = open("CLAUDE.md").read()
open("CLAUDE.md", "w").write(s.replace("{{OPERACAO_BARATA}}", bloco))
PY
ln -s CLAUDE.md AGENTS.md

git init -q
git config user.name avaliacao
git config user.email avaliacao@exemplo.invalid
git config commit.gpgsign false
git add -A
git commit -qm "chore: estado inicial"
