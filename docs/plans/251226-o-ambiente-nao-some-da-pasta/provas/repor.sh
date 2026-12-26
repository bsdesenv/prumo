#!/bin/sh
# Experimento: checkout-index -a devolve só o que falta? O gancho post-checkout sobrevive à volta do branch antigo?
# uso: repor.sh <binário do git>
set -u
G=${1:-git}
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
export HOME="$T" GIT_CONFIG_GLOBAL="$T/gc" GIT_CONFIG_NOSYSTEM=1
printf '[user]\n name = p\n email = p@exemplo.test\n[init]\n defaultBranch = main\n' > "$T/gc"
$G --version
$G init -q "$T/p com espaço" && cd "$T/p com espaço" || exit 1
R=$(pwd -P)
mkdir -p docs/plans .claude/hooks spec/_fontes/hooks
echo velho > docs/plans/x.md; echo velhas > CLAUDE.md; printf '#!/bin/sh\necho velha\n' > .claude/hooks/safety-net.sh
printf '#!/bin/sh\n' > spec/_fontes/hooks/pre-commit; chmod +x .claude/hooks/safety-net.sh spec/_fontes/hooks/pre-commit; echo app > app.py
$G add -A && $G commit -qm um && $G branch antigo
printf 'docs/plans/\nspec/\n.claude\nCLAUDE.md\n' >> .git/info/exclude
$G rm -rq --cached docs/plans spec .claude CLAUDE.md && $G commit -qm "sai do codigo"
# o ambiente à parte
A="$T/amb.git"; $G init -q --bare "$A"; $G --git-dir="$A" config core.bare false; $G config --local prumo.ambiente "$A"
echo novo > docs/plans/x.md; echo novas > CLAUDE.md; ln -s ../../CLAUDE.md docs/plans/regras.md; echo 'acentuação' > 'docs/plans/plano é.md'
cat > spec/_fontes/hooks/post-checkout <<'H'
#!/bin/sh
A=$(git config --local --get prumo.ambiente) && [ -f "$A/HEAD" ] || exit 0
R=$(git rev-parse --show-toplevel) || exit 0
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_PREFIX
n=$(git --git-dir="$A" --work-tree="$R" ls-files -d | wc -l)
[ "$n" -gt 0 ] || exit 0
git --git-dir="$A" --work-tree="$R" checkout-index -a -q 2>/dev/null
echo "prumo: $((n)) arquivos do ambiente voltaram" >&2
exit 0
H
chmod +x spec/_fontes/hooks/post-checkout
AG="$G --git-dir=$A --work-tree=."
$G --git-dir="$A" --work-tree="$R" add -f docs/plans spec .claude CLAUDE.md && $G --git-dir="$A" --work-tree="$R" commit -qm amb
$G config core.hooksPath spec/_fontes/hooks
ve() { printf '   %-34s plano=%s CLAUDE=%s trava=%s link=%s acento=%s\n' "$1" "$(cat docs/plans/x.md 2>/dev/null || echo SUMIU)" "$(cat CLAUDE.md 2>/dev/null || echo SUMIU)" \
  "$([ -x .claude/hooks/safety-net.sh ] && echo ok || echo SUMIU)" "$([ -L docs/plans/regras.md ] && echo ok || echo SUMIU)" "$([ -f 'docs/plans/plano é.md' ] && echo ok || echo SUMIU)"; }
echo "== com o gancho na pasta de ganchos do kit"
$G checkout -q antigo; ve "no antigo"
$G checkout -q main; ve "de volta ao main"
echo "== git worktree: o gancho escreve na outra pasta?"
$G worktree add -q "$T/outra" -b outra 2>&1 | sed 's/^/   /'; echo "   na outra pasta: $(ls -A "$T/outra" | tr '\n' ' ')"
echo "== checkout-index -a escreve por cima do que existe?"
echo "editado, por salvar" > docs/plans/x.md; rm CLAUDE.md
$G --git-dir="$A" --work-tree="$R" checkout-index -a -q 2>/dev/null; ve "x.md editado e CLAUDE.md apagado"
echo "== algo no caminho: uma pasta onde havia arquivo, e um link para fora"
rm CLAUDE.md; mkdir CLAUDE.md; echo meu > CLAUDE.md/meu.txt; rm -rf docs; mkdir "$T/fora"; ln -s "$T/fora" docs
$G --git-dir="$A" --work-tree="$R" checkout-index -a > "$T/l" 2>&1; echo "   saída $?: $(head -3 "$T/l" | tr '\n' ' ' | cut -c1-220)"
echo "   o meu.txt ficou? $(cat CLAUDE.md/meu.txt 2>/dev/null || echo NÃO); escreveu fora do projeto? $(ls -A "$T/fora" | tr '\n' ' ')"
