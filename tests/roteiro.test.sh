#!/bin/sh
# O roteiro do agente chamando o motor: prova que o Passo 6 não copia mais do kit, que toda chamada
# do instalar nos Passos 2, 6, 7 e 10 e na seção Retomar, extraída do próprio COMO-REPLICAR.md, roda com
# --simular sem sair 2, que a regra de consentimento continua escrita, que o passo 6B propõe o que a
# stack pede só com o sim do dev e que o item 11 do Passo 4 aponta para o catálogo. Também prova que,
# sem clone, todo bloco que procura o kit o acha pelo npx; que nenhum roteiro pede o npm install do
# OpenCode; e que o último passo oferece ao dev o que ficou com ele. A mutação (uma flag inventada no
# documento, a frase "só grava com o sim" tirada dele, uma linha do npx ou o título do Passo 10
# tirados) deixa o teste vermelho.
#
# Uso: sh roteiro.test.sh
#      ROTEIRO_DOC=/caminho/COMO-REPLICAR.md sh roteiro.test.sh   # para a mutação

set -u
KIT=$(cd "$(dirname "$0")/.." && pwd)
DOC=${ROTEIRO_DOC:-$KIT/COMO-REPLICAR.md}
ATU=$KIT/ATUALIZAR.md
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
  # título dentro de bloco cercado (a seção que o Passo 8 manda colar) não abre nem fecha seção
  awk -v t="$1" '/^```/ { c = !c } !c && index($0, "## " t) == 1 { d = 1; next } d && !c && /^## / { exit } d' "$DOC"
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
for s in "Passo 2" "Passo 6" "Passo 7" "Passo 10" "Retomar"; do
  chamadas "$s" | awk -v s="$s" '{ print s "\t" $0 }' >> "$T/chamadas"
done
for s in "Passo 2" "Passo 6" "Passo 7" "Passo 10" "Retomar"; do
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

# 5. Sem clone, todo bloco acha o kit pelo npx. Os blocos que procuram o kit (começam com K=${PRUMO:-)
# saem de cada documento, um arquivo por bloco. O kit é uma pasta falsa sem .git; o npx falso só aceita
# --yes @bsdesenv/prumo@<versão> caminho e imprime essa pasta.
extrai_blocos() {
  awk -v dir="$2" '
    /^```bash$/ { dentro = 1; buf = ""; tem = 0; next }
    dentro && /^```$/ {
      dentro = 0
      if (tem) { n++; arq = dir "/bloco-" n ".sh"; printf "%s", buf > arq; close(arq) }
      next
    }
    dentro { buf = buf $0 "\n"; if (index($0, "K=${PRUMO:-") == 1) tem = 1 }
    END { print n + 0 }
  ' "$1"
}

# Quantos blocos extraídos de DIR não têm a linha do npx.
sem_npx() {
  s=0
  for f in "$1"/bloco-*.sh; do
    [ -f "$f" ] || continue
    grep -qF 'if [ -z "$K" ] && command -v npx' "$f" || s=$((s + 1))
  done
  echo "$s"
}

KF="$T/kit-npx"
mkdir -p "$KF" "$T/bin"
printf 'echo "conferir falso: ok"\n' > "$KF/conferir-maquina.sh"
cat > "$T/bin/npx" <<'FIM'
#!/bin/sh
# npx falso: só aceita --yes @bsdesenv/prumo@<versão> caminho, e imprime a pasta do kit
[ "$#" -eq 3 ] && [ "$1" = --yes ] && [ "$3" = caminho ] || exit 1
case "$2" in @bsdesenv/prumo@[0-9]*.[0-9]*.[0-9]*) ;; *) exit 1 ;; esac
echo "$KIT_FALSO"
FIM
printf '#!/bin/sh\n# git que anota cada chamada: o pull não pode aparecer no registro\necho "$*" >> "$GIT_CHAMADAS"\nexec "$REAL_GIT" "$@"\n' > "$T/bin/git"
chmod +x "$T/bin/npx" "$T/bin/git"
REAL_GIT=$(command -v git)
export KIT_FALSO="$KF" REAL_GIT GIT_CHAMADAS="$T/git-chamadas"

# Para cada bloco de DIR: o bloco que confere a máquina roda inteiro, sem clone, e não chama pull; as
# linhas de achar o kit (até o [ -n "$K" ]) dão a pasta do kit falso.
acha_kit() {
  i=0
  for f in "$1"/bloco-*.sh; do
    [ -f "$f" ] || continue
    i=$((i + 1))
    if grep -qF 'conferir-maquina.sh' "$f"; then
      : > "$GIT_CHAMADAS"
      out=$(cd "$P" && PATH="$T/bin:$PATH" sh "$f" 2>&1); r=$?
      conferir "sem clone, todo bloco acha o kit pelo npx: $2, bloco $i roda inteiro" 0 "$r"
      case "$out" in *"kit: pacote npm, sem pull"*) s=1 ;; *) s=0 ;; esac
      conferir "sem clone, todo bloco acha o kit pelo npx: $2, bloco $i diz pacote npm, sem pull" 1 "$s"
      conferir "sem clone, todo bloco acha o kit pelo npx: $2, bloco $i não chama pull" 0 "$(grep -c pull "$GIT_CHAMADAS")"
    fi
    awk '{ print } index($0, "[ -n \"$K\" ]") == 1 { exit }' "$f" > "$f.k"
    echo 'echo "KIT=$K"' >> "$f.k"
    out=$(cd "$P" && PATH="$T/bin:$PATH" sh "$f.k" 2>/dev/null | tail -1)
    conferir "sem clone, todo bloco acha o kit pelo npx: $2, bloco $i: \$K é a pasta do kit" "KIT=$KF" "$out"
  done
}

DC=$(mktemp -d "$T/blocos.XXXXXX")
DA=$(mktemp -d "$T/blocos.XXXXXX")
nk_doc=$(awk 'index($0, "K=${PRUMO:-") == 1 { n++ } END { print n + 0 }' "$DOC")
nk_atu=$(awk 'index($0, "K=${PRUMO:-") == 1 { n++ } END { print n + 0 }' "$ATU")
nk_c=$(extrai_blocos "$DOC" "$DC")
nk_a=$(extrai_blocos "$ATU" "$DA")
conferir "sem clone, todo bloco acha o kit pelo npx: o COMO-REPLICAR.md tem pelo menos 5 blocos" 1 "$([ "$nk_doc" -ge 5 ] && echo 1 || echo 0)"
conferir "sem clone, todo bloco acha o kit pelo npx: todo bloco do COMO-REPLICAR.md foi extraído" "$nk_doc" "$nk_c"
conferir "sem clone, todo bloco acha o kit pelo npx: todo bloco do ATUALIZAR.md foi extraído" "$nk_atu" "$nk_a"
acha_kit "$DC" COMO-REPLICAR.md
acha_kit "$DA" ATUALIZAR.md

# 6. Um bloco que perde a linha do npx reprova: a mutação tira essa linha de um bloco de uma cópia.
conferir "todo bloco que procura o kit tem a linha do npx: COMO-REPLICAR.md" 1 "$([ "$(sem_npx "$DC")" -eq 0 ] && echo 1 || echo 0)"
conferir "todo bloco que procura o kit tem a linha do npx: ATUALIZAR.md" 1 "$([ "$(sem_npx "$DA")" -eq 0 ] && echo 1 || echo 0)"
MUT="$T/mut-npx.md"
awk 'index($0, "if [ -z \"$K\" ] && command -v npx") == 1 && n++ == 1 { next } { print }' "$DOC" > "$MUT"
DM=$(mktemp -d "$T/blocos.XXXXXX")
extrai_blocos "$MUT" "$DM" > /dev/null
conferir "a mutação que tira a linha do npx de um bloco reprova" 0 "$([ "$(sem_npx "$DM")" -eq 0 ] && echo 1 || echo 0)"

# 7. Nenhum roteiro pede o npm install do OpenCode; o COMO-REPLICAR.md mantém o do commitlint.
velhos() {
  cat "$@" | grep -cF -e 'cd .opencode && npm install' -e 'npm install em .opencode' -e 'opencode-npm' -e 'O kit: npx' -e '"O kit: "'
}
conferir "nenhum roteiro tem o npm install do OpenCode nem a frase velha do kit" 1 "$([ "$(velhos "$DOC" "$ATU")" -eq 0 ] && echo 1 || echo 0)"
conferir "o COMO-REPLICAR.md ainda tem o npm install do commitlint" 1 "$([ "$(grep -cx 'npm install' "$DOC")" -ge 1 ] && echo 1 || echo 0)"
M7="$T/mut-opencode.md"
cat "$DOC" > "$M7"
echo 'cd .opencode && npm install' >> "$M7"
conferir "a mutação com o npm install do OpenCode reprova" 0 "$([ "$(velhos "$M7" "$ATU")" -eq 0 ] && echo 1 || echo 0)"
M7B="$T/mut-commitlint.md"
grep -vx 'npm install' "$DOC" > "$M7B"
conferir "a mutação sem o npm install do commitlint reprova" 0 "$([ "$(grep -cx 'npm install' "$M7B")" -ge 1 ] && echo 1 || echo 0)"

# 8. A seção Oferecer ao dev o que ficou com ele existe e é o último passo; as chamadas dela entram no
# laço das chamadas com --simular (seção 4).
conferir "o Passo 10 existe com o título Oferecer ao dev o que ficou com ele" 1 "$(grep -c '^## Passo 10 — Oferecer ao dev o que ficou com ele$' "$DOC")"
conferir "o Passo 10 é o último passo do roteiro" "## Passo 10 — Oferecer ao dev o que ficou com ele" "$(grep '^## Passo ' "$DOC" | tail -1)"
M8="$T/mut-passo10.md"
sed 's/^## Passo 10 — Oferecer ao dev o que ficou com ele$/## Passo 10 — Oferecer/' "$DOC" > "$M8"
conferir "a mutação sem o título do Passo 10 reprova" 0 "$([ "$(grep -c '^## Passo 10 — Oferecer ao dev o que ficou com ele$' "$M8")" -ge 1 ] && echo 1 || echo 0)"

# 9. O Passo 10 leva o ambiente à parte ao servidor: o assistente pergunta, mostra os passos pelo enviar e
# deixa a confirmação do servidor com o dev.
passo10=$(secao "Passo 10")
for termo in 'O ambiente num repositório à parte, ainda sem servidor.' 'ele aparece na linha "opcional"' 'Quer ligar este repositório a um servidor seu (GitHub, GitLab ou outro)?' \
  'pergunte qual servidor, se o dev não disse' 'que servem para qualquer servidor git' 'Só quando a escolha for o GitHub' 'ambiente enviar`: sem servidor, ele não envia nada' \
  'gh repo create <nome> --private' 'O `ambiente remoto <URL>` quem roda é o dev, num terminal'; do
  conferir "o Passo 10 traz: $termo" 1 "$(tem "$passo10" "$termo")"
  conferir "a mutação sem o parágrafo reprova: $termo" 0 \
    "$(tem "$(printf '%s\n' "$passo10" | grep -v '^\*\*O ambiente num repositório à parte')" "$termo")"
done

# 10. O Passo 8 manda o CLAUDE.md do ambiente à parte levar a seção e traz o bloco pronto, curto. A
# mutação tira o bloco de uma cópia do passo e tem de reprovar.
passo8=$(secao "Passo 8")
bloco8() { printf '%s\n' "$1" | awk '/^```markdown$/ { d = 1; next } d && /^```$/ { exit } d && NF'; }
b8=$(bloco8 "$passo8")
conferir "o Passo 8 diz quando o CLAUDE.md leva a seção" 1 "$(tem "$passo8" 'Com o ambiente à parte, o `CLAUDE.md` leva esta seção')"
conferir "o bloco do Passo 8 tem de 1 a 8 linhas" 1 "$(printf '%s\n' "$b8" | awk 'NF { n++ } END { print (n >= 1 && n <= 8) ? 1 : 0 }')"
for termo in '## Ambiente à parte' 'ambiente receber' 'ambiente salvar' 'ambiente enviar' 'nunca subagente' 'só o `salvar`' \
  'siga com o código' 'mostre as duas versões à pessoa'; do
  conferir "o bloco do Passo 8 traz: $termo" 1 "$(tem "$b8" "$termo")"
done
conferir "o Passo 8 diz a forma do kit clonado" 1 "$(tem "$passo8" 'python3 <caminho do kit>/ambiente.py')"
conferir "a mutação sem o bloco reprova" 0 \
  "$(tem "$(bloco8 "$(printf '%s\n' "$passo8" | sed 's/^```markdown$/```text/')")" 'ambiente receber')"

printf 'roteiro: %s ok, %s falha(s)\n' "$ok" "$falhas"
[ "$falhas" -eq 0 ]
