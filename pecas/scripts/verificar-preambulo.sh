#!/bin/sh
# Orcamento do preambulo: o que o agente carrega antes de qualquer pergunta. Entram aqui o CLAUDE.md
# com os @imports dele, o AGENTS.md, a description e o corpo dos agentes, e a description e o
# model das skills e dos comandos. Tudo isso vai para o cache do modelo; um preambulo que cresce
# sem limite faz o cache custar mais do que rende.
#
# Uso:
#   sh spec/_fontes/verificar-preambulo.sh          # a partir da raiz do projeto
#   sh spec/_fontes/verificar-preambulo.sh <raiz>   # outra raiz
#
# Orcamentos, por variavel de ambiente (padrao entre parenteses):
#   PREAMBULO_CLAUDE_MD  bytes do CLAUDE.md mais os @imports dele, somados (6144)
#   PREAMBULO_DESCRICAO  bytes da description de agente, skill e comando (600)
#   PREAMBULO_AGENTE     bytes do corpo de cada agente (10240)
#
# O corpo de agente so entra em cache quando o agente roda, e o `etapa` e o maior: o contrato dele, com
# 19 regras e o formato de retorno, tem 9,7 KB. Em 11/12/2026 o limite subiu de 5120 para 10240 em vez de
# o `etapa` perder regra ou ir para um arquivo que ele precisa ler a cada etapa. Custo estimado do corpo
# de 9,7 KB (cerca de 2,8 mil tokens, a 3,5 bytes por token), pela tabela de precos do kit, a diferenca
# para um corpo de 5 KB: uma gravacao de cache (1,25 vez a entrada) mais uma leitura por resposta, no teto
# de 120 respostas da etapa: cerca de US$ 0,09 no Opus 5 e US$ 0,02 no Sonnet 5.5, por etapa.
#
# Um @import entre crases ou dentro de bloco de codigo nao conta, porque o Claude Code tambem nao o
# carrega. @~/ e caminho absoluto nao contam. Um AGENTS.md que e link simbolico para o CLAUDE.md nao
# conta duas vezes.
#
# Uma linha por conferencia, ok ou FALHA, sempre com o arquivo relativo a raiz. Sai 1 se houver
# alguma FALHA, ou 0 se nao. So usa sh, awk, sed, tail, wc, tr, ls e grep: roda em qualquer projeto.

set -u

CLAUDE_MD_MAX=${PREAMBULO_CLAUDE_MD:-6144}
DESCRICAO_MAX=${PREAMBULO_DESCRICAO:-600}
AGENTE_MAX=${PREAMBULO_AGENTE:-10240}

falhas=0

# Uma conferencia por linha: "ok" ou "FALHA", com o texto que diz o arquivo e o numero.
registra() {
  if [ "$1" = ok ]; then
    printf 'ok     %s\n' "$2"
  else
    printf 'FALHA  %s\n' "$2"
    falhas=$((falhas + 1))
  fi
}

# Orcamento que nao e numero nao pode virar limite silencioso: falha e sai antes de conferir.
numero() {
  case "$2" in
    ''|*[!0-9]*)
      registra FALHA "orcamento $1 nao e numero: $2"
      echo "preambulo: $falhas falha(s)"
      exit 1
      ;;
  esac
}

# Bytes de um arquivo, sem o espaco que alguns wc colocam antes do numero.
bytes() {
  wc -c <"$1" | tr -d ' '
}

# Os @caminho do CLAUDE.md que contam: fora de crase e de bloco de codigo, sem repeticao.
imports_do_claude_md() {
  awk '
    /^[[:space:]]*```/ { cerca = !cerca; next }
    cerca { next }
    {
      linha = $0
      gsub(/`[^`]*`/, "", linha)
      n = split(linha, t, /[[:space:]]+/)
      for (i = 1; i <= n; i++)
        if (t[i] ~ /^@./) print substr(t[i], 2)
    }
  ' CLAUDE.md | sort -u
}

# CLAUDE.md: a soma dele com cada @import que aponta para arquivo existente, um nivel so.
confere_claude_md() {
  total=$(bytes CLAUDE.md)
  somados="CLAUDE.md"
  imports=$(imports_do_claude_md)
  while IFS= read -r p; do
    case "$p" in
      ''|'~/'*|/*) continue ;;
    esac
    [ -f "$p" ] || continue
    total=$((total + $(bytes "$p")))
    somados="$somados, $p"
  done <<FIM
$imports
FIM
  if [ "$total" -gt "$CLAUDE_MD_MAX" ]; then
    registra FALHA "CLAUDE.md: soma $total bytes > limite $CLAUDE_MD_MAX; somados: $somados"
  else
    registra ok "CLAUDE.md: soma $total bytes (limite $CLAUDE_MD_MAX; somados: $somados)"
  fi
}

# Arquivo sem @imports, so pelo tamanho. $1 caminho, $2 limite.
confere_bytes() {
  n=$(bytes "$1")
  if [ "$n" -gt "$2" ]; then
    registra FALHA "$1: $n bytes > limite $2"
  else
    registra ok "$1: $n bytes (limite $2)"
  fi
}

# Arquivo com frontmatter entre duas linhas ---. $1 caminho, $2 tipo: agente, skill ou comando.
# Agente confere description e corpo; skill e comando conferem description e a ausencia de model:.
confere_arquivo() {
  f=$1
  tipo=$2
  fim=$(awk 'NR == 1 && $0 !~ /^---[[:space:]]*$/ { exit }
    NR > 1 && /^---[[:space:]]*$/ { print NR; exit }' "$f")
  fm=""
  if [ -n "$fim" ]; then
    [ "$fim" -gt 2 ] && fm=$(sed -n "2,$((fim - 1))p" "$f")
    corpo=$(tail -n +$((fim + 1)) "$f" | wc -c | tr -d ' ')
  else
    corpo=$(bytes "$f")
  fi
  # description em linha so, ou em bloco > e |: as linhas indentadas seguintes se juntam com espaco.
  desc=$(printf '%s\n' "$fm" | awk '
    function trim(s) { sub(/^[ \t]+/, "", s); sub(/[ \t]+$/, "", s); return s }
    /^description:/ {
      v = trim(substr($0, 13))
      bloco = (v ~ /^[>|][-+0-9]*$/)
      if (bloco) v = ""
      next
    }
    bloco && /^[ \t]+/ {
      t = trim($0)
      v = (v == "") ? t : v " " t
      next
    }
    { bloco = 0 }
    END { printf "%s", v }
  ')
  db=$(printf '%s' "$desc" | wc -c | tr -d ' ')
  if [ "$db" -gt "$DESCRICAO_MAX" ]; then
    registra FALHA "$f: description $db bytes > limite $DESCRICAO_MAX"
  else
    registra ok "$f: description $db bytes (limite $DESCRICAO_MAX)"
  fi
  case "$tipo" in
    agente)
      if [ "$corpo" -gt "$AGENTE_MAX" ]; then
        registra FALHA "$f: corpo $corpo bytes > limite $AGENTE_MAX"
      else
        registra ok "$f: corpo $corpo bytes (limite $AGENTE_MAX)"
      fi
      ;;
    *)
      modelo=$(printf '%s\n' "$fm" | grep -c '^model:')
      if [ "$modelo" -gt 0 ]; then
        registra FALHA "$f: linha model: no frontmatter (troca de modelo quebra o cache)"
      else
        registra ok "$f: sem linha model:"
      fi
      ;;
  esac
}

numero PREAMBULO_CLAUDE_MD "$CLAUDE_MD_MAX"
numero PREAMBULO_DESCRICAO "$DESCRICAO_MAX"
numero PREAMBULO_AGENTE "$AGENTE_MAX"

raiz=${1:-.}
cd "$raiz" || { echo "FALHA  raiz inexistente: $raiz"; exit 1; }

if [ -f CLAUDE.md ]; then
  confere_claude_md
fi

if [ -f AGENTS.md ]; then
  alvo=""
  [ -L AGENTS.md ] && alvo=$(ls -l AGENTS.md | sed 's/.* -> //')
  case "$alvo" in
    CLAUDE.md|./CLAUDE.md) ;;
    *) confere_bytes AGENTS.md "$CLAUDE_MD_MAX" ;;
  esac
fi

for f in .claude/agents/*.md .opencode/agent/*.md .opencode/agents/*.md; do
  [ -f "$f" ] && confere_arquivo "$f" agente
done

for f in .claude/skills/*/SKILL.md .opencode/skill/*/SKILL.md .opencode/skills/*/SKILL.md; do
  [ -f "$f" ] && confere_arquivo "$f" skill
done

for f in .claude/commands/*.md .opencode/command/*.md .opencode/commands/*.md; do
  [ -f "$f" ] && confere_arquivo "$f" comando
done

echo "preambulo: $falhas falha(s)"
if [ "$falhas" -eq 0 ]; then
  exit 0
fi
exit 1
