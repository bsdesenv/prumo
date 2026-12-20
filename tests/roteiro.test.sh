#!/bin/sh
# O roteiro do agente chamando o motor: prova que o Passo 6 não copia mais do kit, que toda chamada
# do instalar nos Passos 2, 6 e 7 e na seção Retomar, extraída do próprio COMO-REPLICAR.md, roda com
# --simular sem sair 2, que a regra de consentimento continua escrita, que o passo 6B propõe o que a
# stack pede só com o sim do dev e que o item 11 do Passo 4 aponta para o catálogo. A mutação (uma flag
# inventada no documento, ou a frase "só grava com o sim" tirada dele) deixa o teste vermelho.
#
# Uso: sh roteiro.test.sh
#      ROTEIRO_DOC=/caminho/COMO-REPLICAR.md sh roteiro.test.sh   # para a mutação

set -u
KIT=$(cd "$(dirname "$0")/.." && pwd)
DOC=${ROTEIRO_DOC:-$KIT/COMO-REPLICAR.md}
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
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

secao() {
  awk -v t="$1" 'index($0, "## " t) == 1 { d = 1; next } d && /^## / { exit } d' "$DOC"
}

# As chamadas saem do documento, nunca de uma lista à mão. A continuação com "\" é juntada.
chamadas() {
  secao "$1" | awk '
    {
      linha = $0
      if (linha !~ /^[[:space:]]*python3 / || index(linha, "\"$K/instalar.py\"") == 0) next
      while (linha ~ /\\[[:space:]]*$/) {
        sub(/\\[[:space:]]*$/, "", linha)
        if (getline <= 0) break
        linha = linha " " $0
      }
      print linha
    }'
}

P="$T/projeto"
mkdir -p "$P/spec/_fontes"
printf '{"name": "fixture"}\n' > "$P/package.json"
(cd "$P" && git init -q && git add -A && git commit -q -m "projeto")

# 1. O Passo 6 não copia mais do kit.
if secao "Passo 6" | grep -F 'cp "$K/' >/dev/null; then
  conferir "o Passo 6 não tem cp do kit" 0 1
else
  conferir "o Passo 6 não tem cp do kit" 0 0
fi
if secao "Passo 6" | grep -F 'mkdir -p spec/_fontes' >/dev/null; then
  conferir "o Passo 6 não tem o mkdir das pastas do kit" 0 1
else
  conferir "o Passo 6 não tem o mkdir das pastas do kit" 0 0
fi

# 2. A regra de consentimento continua escrita, na letra do roteiro.
grep -F 'Nunca escrever em `.git/` nem no `.gitignore` por conta própria' "$DOC" >/dev/null
conferir "a regra de consentimento continua escrita" 0 $?

# 3. O item 11 do Passo 4 aponta para o catálogo, sem lista própria de opcionais.
item11=$(awk '/^11\. / { d = 1 } d && /^## Passo 5/ { exit } d' "$DOC")
if printf '%s\n' "$item11" | grep -q 'maquina.json' && printf '%s\n' "$item11" | grep -q -- '--help'; then
  cat=1
else
  cat=0
fi
conferir "o item 11 aponta para o catálogo do manifesto e do --help" 1 "$cat"
case "$item11" in
  *'`custo`'*|*'`release`'*) lista=1 ;;
  *) lista=0 ;;
esac
conferir "o item 11 não tem lista própria de custo e release" 0 "$lista"
case "$item11" in *Co-Authored-By*) c=1 ;; *) c=0 ;; esac
conferir "o item 11 mantém a nota do Co-Authored-By" 1 "$c"
case "$item11" in *safety-net*) s=1 ;; *) s=0 ;; esac
conferir "o item 11 mantém a nota do safety-net não opcional" 1 "$s"

# 3B. O passo 6B propõe o que a stack pede, e só grava com o sim. A mesma checagem roda sobre uma cópia
# do passo sem a frase, e sobre outra sem o agent.pleno do OpenCode: a mutação tem de reprovar.
passo6b=$(secao "Passo 6B")
tem() { printf '%s\n' "$1" | grep -F -- "$2" >/dev/null && echo 1 || echo 0; }
conferir "o passo 6B existe e se chama Propor o que a stack pede" 1 "$(grep -c '^## Passo 6B — Propor o que a stack pede$' "$DOC")"
conferir "o passo 6B diz que só grava com o sim" 1 "$(tem "$passo6b" 'só grava com o sim')"
conferir "a mutação sem a frase do sim reprova" 0 "$(tem "$(printf '%s\n' "$passo6b" | sed 's/só grava com o sim/grava/g')" 'só grava com o sim')"
for termo in 'mcp.<nome>' 'permission' 'agent.pleno' 'mcpServers.<nome>' 'mcp__<nome>' 'enabledMcpjsonServers' 'a sessão e o `pleno`'; do
  conferir "o passo 6B cita $termo" 1 "$(tem "$passo6b" "$termo")"
done
conferir "a mutação sem o agent.pleno do OpenCode reprova" 0 "$(tem "$(printf '%s\n' "$passo6b" | sed 's/agent\.pleno/agente/g')" 'agent.pleno')"
linha_pleno=$(grep -F '| `.claude/agents/pleno.md` | A lista `mcp__*`' "$DOC")
conferir "a linha do pleno remete ao passo 6B" 1 "$(tem "$linha_pleno" 'passo 6B')"
if printf '%s\n' "$passo6b" | grep -F 'cp "$K/' >/dev/null; then
  conferir "o passo 6B não tem cp do kit" 0 1
else
  conferir "o passo 6B não tem cp do kit" 0 0
fi

# 4. Cada seção tem chamada, e toda chamada extraída roda com --simular sem sair 2.
: > "$T/chamadas"
for s in "Passo 2" "Passo 6" "Passo 7" "Retomar"; do
  chamadas "$s" | awk -v s="$s" '{ print s "\t" $0 }' >> "$T/chamadas"
done
for s in "Passo 2" "Passo 6" "Passo 7" "Retomar"; do
  n=$(chamadas "$s" | grep -c .)
  if [ "$n" -ge 1 ]; then r=1; else r=0; fi
  conferir "$s tem chamada do instalar no documento" 1 "$r"
done
chamadas "Passo 6" > "$T/passo6"
if grep -q -- '--runtimes' "$T/passo6"; then r=1; else r=0; fi
conferir "a chamada do Passo 6 traz --runtimes" 1 "$r"

n=0
while IFS="$(printf '\t')" read -r s c; do
  n=$((n + 1))
  complemento=nao
  case "$c" in
    *--runtimes*) ;;
    *) c="$c --runtimes claude"; complemento=sim ;;
  esac
  case "$c" in
    *--simular*) ;;
    *) c="$c --simular" ;;
  esac
  [ "$complemento" = nao ] || printf 'nota   %s: sem --runtimes no documento; --runtimes claude só na simulação\n' "$s"
  (cd "$P" && K="$KIT" sh -c "$c") > "$T/saida" 2>&1
  r=$?
  conferir "$s: a chamada com --simular sai 0 (não sai 2)" 0 "$r"
  [ "$r" -eq 0 ] || tail -8 "$T/saida" | sed 's/^/       /'
done < "$T/chamadas"
conferir "as chamadas extraídas do documento foram executadas" 1 "$([ "$n" -ge 4 ] && echo 1 || echo 0)"

printf 'roteiro: %s ok, %s falha(s)\n' "$ok" "$falhas"
[ "$falhas" -eq 0 ]
