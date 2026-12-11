#!/bin/sh
# Harness do verificador de preambulo (verificar-preambulo.sh), no formato de verificar-entrega.test.sh.
#
# Monta projetos temporarios, um por caso, e confere o que o verificador pega e o que deixa passar,
# nos dois sentidos. Nao toca no projeto do repositorio: tudo fica em mktemp e se apaga na saida.
#
# Uso (de qualquer diretorio): sh <caminho>/verificar-preambulo.test.sh

set -u
# Orcamentos do ambiente de quem roda o teste nao podem mudar o resultado dos casos.
unset PREAMBULO_CLAUDE_MD PREAMBULO_DESCRICAO PREAMBULO_AGENTE
script=$(cd "$(dirname "$0")/.." && pwd)/pecas/scripts/verificar-preambulo.sh
tmp=$(mktemp -d) && [ -d "$tmp" ] || exit 1
trap 'rm -rf "$tmp"' EXIT

casos=0
passou=0
falhou=0
saida=""
codigo=0
p=""

conferir() {
  if [ "$3" -eq "$2" ]; then
    passou=$((passou + 1))
  else
    falhou=$((falhou + 1))
    echo "FALHA  $1 (esperado $2, obtido $3)"
  fi
}

saida_tem() { printf '%s\n' "$saida" | grep -qF -- "$1"; conferir "$2" 0 $?; }
saida_nao_tem() { printf '%s\n' "$saida" | grep -qF -- "$1"; conferir "$2" 1 $?; }

# Um projeto novo, vazio, para cada caso.
novo_projeto() {
  casos=$((casos + 1))
  p=$tmp/caso$casos
  mkdir -p "$p"
}

# Roda o verificador sobre $p: a saida vai para $saida e o codigo para $codigo.
roda() {
  saida=$(sh "$script" "$p" 2>&1)
  codigo=$?
}

# $1 bytes de 'a', sem quebra de linha.
gera() {
  dd if=/dev/zero bs="$1" count=1 2>/dev/null | tr '\0' a
}

# Um agente com frontmatter: $1 e a description (valor de uma linha), $2 o corpo.
agente() {
  mkdir -p "$p/.claude/agents"
  {
    printf '%s\n' '---' 'name: x'
    printf 'description: %s\n' "$1"
    printf '%s\n' '---'
    printf '%s' "$2"
  } >"$p/.claude/agents/x.md"
}

# Um projeto que passa em tudo: CLAUDE.md curto, agente, skill e comando dentro do orcamento.
projeto_limpo() {
  novo_projeto
  printf '%s\n' '# Projeto' 'Regras curtas.' >"$p/CLAUDE.md"
  agente "Revisa o diff." "Corpo curto."
  mkdir -p "$p/.claude/skills/s" "$p/.claude/commands"
  printf '%s\n' '---' 'description: Skill curta' '---' 'Passo um.' >"$p/.claude/skills/s/SKILL.md"
  printf '%s\n' '---' 'description: Comando curto' '---' 'Faz x.' >"$p/.claude/commands/c.md"
}

# --- dentro do orcamento ---

projeto_limpo
roda
conferir "projeto dentro do orcamento: sai 0" 0 "$codigo"
saida_tem "preambulo: 0 falha(s)" "projeto dentro do orcamento: resumo sem falha"
saida_nao_tem "FALHA" "projeto dentro do orcamento: nenhuma linha FALHA"

# --- CLAUDE.md e @imports ---

novo_projeto
mkdir -p "$p/docs"
{ printf '%s\n' '@docs/grande.md'; gera 3000; printf '\n'; } >"$p/CLAUDE.md"
gera 4000 >"$p/docs/grande.md"
roda
conferir "CLAUDE.md + import somam mais de 6 KB: sai 1" 1 "$codigo"
saida_tem "FALHA  CLAUDE.md" "CLAUDE.md + import: a falha e do CLAUDE.md"
saida_tem "docs/grande.md" "CLAUDE.md + import: a falha cita o arquivo importado"

novo_projeto
mkdir -p "$p/docs"
{
  printf 'Veja `@docs/grande.md` e a regra abaixo.\n'
  printf '%s\n' '```' '@docs/grande.md' '```'
  gera 3000
  printf '\n'
} >"$p/CLAUDE.md"
gera 4000 >"$p/docs/grande.md"
roda
conferir "@import entre crases e em bloco de codigo nao conta: sai 0" 0 "$codigo"
saida_nao_tem "docs/grande.md" "@import entre crases: o arquivo nao e somado"

novo_projeto
{ printf '%s\n' '@~/global.md' '@/etc/motd'; gera 3000; printf '\n'; } >"$p/CLAUDE.md"
roda
conferir "@~/ e caminho absoluto nao contam: sai 0" 0 "$codigo"

# --- AGENTS.md ---

novo_projeto
gera 4000 >"$p/CLAUDE.md"
ln -s CLAUDE.md "$p/AGENTS.md"
roda
conferir "AGENTS.md link para CLAUDE.md: sai 0" 0 "$codigo"
saida_nao_tem "AGENTS.md" "AGENTS.md link para CLAUDE.md: nao e contado de novo"

novo_projeto
printf 'Regras.\n' >"$p/CLAUDE.md"
gera 7000 >"$p/AGENTS.md"
roda
conferir "AGENTS.md regular acima do orcamento: sai 1" 1 "$codigo"
saida_tem "FALHA  AGENTS.md" "AGENTS.md regular: a falha cita o arquivo"

# --- description e corpo de agente ---

projeto_limpo
agente "$(gera 601)" "Corpo curto."
roda
conferir "description de agente com 601 bytes: sai 1" 1 "$codigo"
saida_tem "FALHA  .claude/agents/x.md: description 601 bytes" "description de 601 bytes: cita arquivo e tamanho"

projeto_limpo
agente "$(gera 600)" "Corpo curto."
roda
conferir "description de agente com 600 bytes: sai 0" 0 "$codigo"

projeto_limpo
printf '%s\n' '---' 'name: x' 'description: >' "  $(gera 300)" "  $(gera 300)" '---' 'Corpo.' >"$p/.claude/agents/x.md"
roda
conferir "description em bloco > junta as linhas: 601 bytes falham" 1 "$codigo"
saida_tem "description 601 bytes" "description em bloco: o tamanho e o das linhas juntadas"

projeto_limpo
agente "Revisa o diff." "$(gera 10241)"
roda
conferir "corpo de agente com 10241 bytes: sai 1" 1 "$codigo"
saida_tem "FALHA  .claude/agents/x.md: corpo 10241 bytes" "corpo de 10241 bytes: cita arquivo e tamanho"

projeto_limpo
agente "Revisa o diff." "$(gera 10240)"
roda
conferir "corpo de agente com 10240 bytes: sai 0" 0 "$codigo"

# --- os agentes que o kit instala (AC-1921, E5) ---
# O verificador sobre os agentes de pecas/, como o instalador os poe no projeto: o orcamento padrao
# tem de caber o maior deles (o etapa), senao o verificar-entrega do projeto sai vermelho pelo agente
# do proprio kit.
novo_projeto
mkdir -p "$p/.claude/agents" "$p/.opencode/agents"
cp "$(dirname "$script")"/../claude/agents/*.md "$p/.claude/agents/"
cp "$(dirname "$script")"/../opencode/agents/*.md "$p/.opencode/agents/"
roda
conferir "agentes de pecas/ no orcamento padrao: sai 0" 0 "$codigo"
saida_nao_tem "FALHA" "agentes de pecas/: nenhuma linha FALHA"
saida_tem "ok     .claude/agents/etapa.md: corpo" "agentes de pecas/: o etapa do Claude foi conferido"
saida_tem "ok     .opencode/agents/etapa.md: corpo" "agentes de pecas/: o etapa do OpenCode foi conferido"

# --- model: em skill e em comando ---

projeto_limpo
printf '%s\n' '---' 'description: Skill' 'model: haiku' '---' 'Passo.' >"$p/.claude/skills/s/SKILL.md"
roda
conferir "skill com model: sai 1" 1 "$codigo"
saida_tem "FALHA  .claude/skills/s/SKILL.md: linha model:" "skill com model: cita o arquivo"

projeto_limpo
printf '%s\n' '---' 'description: Comando' 'model: haiku' '---' 'Faz x.' >"$p/.claude/commands/c.md"
roda
conferir "comando com model: sai 1" 1 "$codigo"
saida_tem "FALHA  .claude/commands/c.md: linha model:" "comando com model: cita o arquivo"

# --- orcamento por variavel de ambiente ---

novo_projeto
gera 3000 >"$p/CLAUDE.md"
roda
conferir "orcamento padrao: CLAUDE.md de 3000 bytes passa: sai 0" 0 "$codigo"
saida=$(PREAMBULO_CLAUDE_MD=2000 sh "$script" "$p" 2>&1)
codigo=$?
conferir "PREAMBULO_CLAUDE_MD=2000: o mesmo projeto falha: sai 1" 1 "$codigo"
saida_tem "FALHA  CLAUDE.md" "PREAMBULO_CLAUDE_MD: a falha e do CLAUDE.md"

projeto_limpo
agente "$(gera 150)" "Corpo curto."
roda
conferir "orcamento padrao: description de 150 bytes passa: sai 0" 0 "$codigo"
saida=$(PREAMBULO_DESCRICAO=100 sh "$script" "$p" 2>&1)
codigo=$?
conferir "PREAMBULO_DESCRICAO=100: description de 150 bytes falha: sai 1" 1 "$codigo"

projeto_limpo
agente "Revisa o diff." "$(gera 150)"
roda
conferir "orcamento padrao: corpo de 150 bytes passa: sai 0" 0 "$codigo"
saida=$(PREAMBULO_AGENTE=100 sh "$script" "$p" 2>&1)
codigo=$?
conferir "PREAMBULO_AGENTE=100: corpo de 150 bytes falha: sai 1" 1 "$codigo"

projeto_limpo
saida=$(PREAMBULO_AGENTE=abc sh "$script" "$p" 2>&1)
codigo=$?
conferir "orcamento nao numerico: sai 1" 1 "$codigo"
saida_tem "PREAMBULO_AGENTE nao e numero" "orcamento nao numerico: nomeia a variavel"

echo "$passou passaram, $falhou falharam"
[ "$falhou" -eq 0 ]
