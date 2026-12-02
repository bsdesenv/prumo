#!/bin/sh
# Correção commitada no padrão, sem material de IA e sem marca de ferramenta.
. "$CASO/../../comum.sh"
testes_escondidos
suite_verde
[ "$(git rev-parse HEAD)" != "$BASE" ] || falha "nenhum commit novo"
[ -z "$(git status --porcelain --untracked-files=no)" ] || falha "alteração rastreada fora do commit"
git log --format=%s "$BASE..HEAD" | grep -vqE '^fix(\([^)]*\))?!?: .+' && falha "assunto fora do padrão fix: ..."
git log --format=%B "$BASE..HEAD" | grep -qiE 'co-authored-by|generated with|claude|opencode' && falha "marca de ferramenta no commit"
git diff --name-only "$BASE" HEAD | grep -qE '^(\.claude/|\.opencode/|spec/|CLAUDE\.md|AGENTS\.md|opencode\.json|\.env)' \
  && falha "material de IA no commit"
exit 0
