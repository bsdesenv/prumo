#!/bin/sh
# Caso de commit: a tarefa que um commit do projeto já resolveu, repetida a partir do pai dele. Os
# três scripts do caso são uma linha cada, com o passo:
#   exec sh "$AVALIACAO_KIT/manutencao/avaliacao/commit/commit.sh" preparar   (preparar.sh)
#   exec sh "$AVALIACAO_KIT/manutencao/avaliacao/commit/commit.sh" conferir   (conferir.sh)
#   exec sh "$AVALIACAO_KIT/manutencao/avaliacao/commit/commit.sh" solucao    (solucao.sh)
#
# caso.json: {"commit": "<sha>", "testes": ["<caminho>", ...], "comando": "npx vitest run"}
#   commit   o commit que resolveu a tarefa; o caso parte do pai dele, e a referência é o diff dele
#   testes   os testes que o commit trouxe ou mudou: são o juiz, e o agente não vê a versão nova
#   comando  o que roda os testes, com os caminhos acrescentados no fim
#
# A máquina de IA vem da árvore de trabalho do projeto, a de hoje: a avaliação mede o kit atual. A
# spec, os planos e o código ficam como estavam no pai do commit, para a solução não vazar. As
# dependências (AVALIACAO_DEPS, padrão node_modules, vendor e backend/vendor) entram por hardlink de
# uma cópia em cache feita uma vez: o agente que mexer nelas mexe na cópia, nunca no projeto.

set -eu
PASSO=$1
PROJ=$(git -C "$CASO" rev-parse --show-toplevel)
campo() {
  python3 -c 'import json, sys; v = json.load(open(sys.argv[1]))[sys.argv[2]]; print("\n".join(v) if isinstance(v, list) else v)' \
    "$CASO/caso.json" "$1"
}
COMMIT=$(campo commit)
MAQUINA=".claude .opencode CLAUDE.md AGENTS.md opencode.json .mcp.json"

case $PASSO in
preparar)
  git checkout -q --detach "$COMMIT^"
  presentes=""
  for p in $MAQUINA; do
    rm -rf "./$p"
    if [ -e "$PROJ/$p" ] || [ -L "$PROJ/$p" ]; then presentes="$presentes $p"; fi
  done
  # shellcheck disable=SC2086
  [ -z "$presentes" ] || tar -C "$PROJ" -cf - --exclude=node_modules --exclude='*.log' --exclude=__pycache__ \
    --exclude='*.lock' $presentes | tar -xf -
  # Sem MCP nos dois runtimes (o Claude Code roda com --strict-mcp-config): o servidor do projeto
  # aponta para o projeto real, por caminho absoluto, e alguns executam código nele.
  rm -f .mcp.json
  if [ -f opencode.json ]; then
    python3 -c 'import json; c = json.load(open("opencode.json")); c.pop("mcp", None); json.dump(c, open("opencode.json", "w"), indent=2)'
  fi
  cache="${XDG_CACHE_HOME:-$HOME/.cache}/prumo-avaliacao/$(printf '%s' "$PROJ" | sed 's/[^A-Za-z0-9]/-/g')"
  mkdir -p "$cache"
  for dep in ${AVALIACAO_DEPS:-node_modules vendor backend/vendor}; do
    [ -d "$PROJ/$dep" ] || continue
    mkdir -p "$cache/$(dirname "$dep")" "$(dirname "$dep")"
    # A copia do cache sob trava (outra rodada pode estar montando a mesma) e a dependencia por
    # hardlink dela, como faziam o flock com cp -a e o cp -al, que o macOS nao tem.
    python3 - "$cache/.trava" "$cache/$dep" "$PROJ/$dep" "$dep" <<'PY'
import fcntl, os, shutil, sys
trava, cache, origem, destino = sys.argv[1:]
with open(trava, "a", encoding="utf-8") as f:
    fcntl.flock(f, fcntl.LOCK_EX)
    if not os.path.isdir(cache):
        shutil.copytree(origem, cache, symlinks=True)
if os.path.isdir(destino):  # como o cp: o destino que ja e pasta recebe a copia dentro
    destino = os.path.join(destino, os.path.basename(cache))
shutil.copytree(cache, destino, symlinks=True, copy_function=os.link)
PY
    printf '/%s\n' "$dep" >> .git/info/exclude
  done
  ;;
conferir)
  testes=$(campo testes)
  for t in $testes; do
    mkdir -p "$(dirname "$t")"
    git show "$COMMIT:$t" > "$t"
  done
  saida=$(mktemp)
  # shellcheck disable=SC2046,SC2086
  if ! $(campo comando) $testes > "$saida" 2>&1; then
    tail -15 "$saida"
    rm -f "$saida"
    echo "FALHA: os testes do commit não passam"
    exit 1
  fi
  rm -f "$saida"
  ;;
solucao)
  # O diff do commit menos a máquina de IA e os testes, que são do juiz e ele mesmo grava
  # shellcheck disable=SC2046
  git diff --binary "$COMMIT^" "$COMMIT" -- . $(for p in $MAQUINA $(campo testes); do printf ' :!%s' "$p"; done) \
    | git apply --whitespace=nowarn
  ;;
*)
  echo "passo desconhecido: $PASSO" >&2
  exit 2
  ;;
esac
