#!/bin/sh
# Harness da trava de genérico, nos dois sentidos, em repositórios descartáveis. Os achados de
# propósito se montam por partes (o @ e a pasta pessoal vêm de variáveis), para este arquivo não
# carregar o que a trava acusa: ele mesmo passa por ela, na árvore do kit.
#
# Uso: sh verificar-generico.test.sh

set -u
KIT=$(cd "$(dirname "$0")/.." && pwd)
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT

# Nada da máquina de quem roda entra: nem a lista local, nem o git config do usuário.
export XDG_CONFIG_HOME="$T/config" GIT_CONFIG_GLOBAL="$T/gitconfig" GIT_CONFIG_NOSYSTEM=1
git config --global user.name Teste
git config --global user.email teste@example.com
git config --global init.defaultBranch main

arroba=@
home=/ho
real="ana.souza${arroba}empresa-real.com.br"
ok=0
falhas=0

conferir() {
  if [ "$2" = "$3" ]; then
    ok=$((ok + 1))
  else
    falhas=$((falhas + 1))
    printf 'FALHA  %s (esperado %s, veio %s)\n' "$1" "$2" "$3"
    sed 's/^/       /' "$T/out" "$T/err" 2>/dev/null
  fi
}

repo() {
  R="$T/r-$1"
  mkdir -p "$R" && cd "$R" && git init -q && cp "$KIT/manutencao/verificar-generico.sh" .
}
arvore() { sh verificar-generico.sh > "$T/out" 2> "$T/err"; echo $?; }
mensagem() {
  printf '%b' "$1" > "$T/msg"
  sh verificar-generico.sh --mensagem "$T/msg" > "$T/out" 2> "$T/err"
  echo $?
}
lista() { mkdir -p "$XDG_CONFIG_HOME/prumo" && printf '%s\n' "$@" > "$XDG_CONFIG_HOME/prumo/termos-proibidos"; }
sem_lista() { rm -f "$XDG_CONFIG_HOME/prumo/termos-proibidos"; }

# --- árvore: o que reprova
repo email; sem_lista
echo "contato: $real" > doc.md; git add -A
conferir "árvore: e-mail de aparência real reprova" 1 "$(arvore)"
grep -q '^doc.md:1: e-mail: contato' "$T/out"
conferir "árvore: o achado diz arquivo, linha, motivo e trecho" 0 $?

repo pasta
echo "rode em ${home}me/ana/projetos" > doc.md; git add -A
conferir "árvore: pasta pessoal com nome reprova" 1 "$(arvore)"

repo windows
printf 'C:%sUsers%sana%sprojetos\n' '\' '\' '\' > doc.md; git add -A
conferir "árvore: pasta pessoal do Windows reprova" 1 "$(arvore)"

repo termo; lista 'zorbax' '# comentário não vira termo' ''
echo "Projeto ZORBAX, módulo de vendas" > doc.md; git add -A
conferir "árvore: termo da lista local reprova, sem diferença de caixa" 1 "$(arvore)"

repo misto; sem_lista
echo "ana${arroba}example.com e $real" > doc.md; git add -A
conferir "árvore: e-mail real ao lado de um de exemplo reprova" 1 "$(arvore)"

# --- árvore: o que passa
repo exemplo
echo "ana${arroba}example.com, b${arroba}loja.test, c${arroba}x.example, d${arroba}y.invalid" > doc.md
echo "sem nada aqui" > outro.md; git add -A
conferir "árvore: domínios de exemplo passam" 0 "$(arvore)"

repo comentario; lista '# só comentário'
echo "Projeto Zorbax" > doc.md; git add -A
conferir "árvore: lista só com comentário não acusa nada" 0 "$(arvore)"

repo semlista; sem_lista
echo "Projeto Zorbax" > doc.md; git add -A
conferir "árvore: sem lista local, a camada de termos não roda" 0 "$(arvore)"
grep -q 'sem lista local' "$T/err"
conferir "árvore: e a saída diz que a lista falta" 0 $?

repo permitido
echo "teste em ${home}me/x/projeto" > a.test.py
cp a.test.py b.md
printf '# usuário de mentira\na.test.py:%sme/x/\n' "$home" > verificar-generico.permitidos
git add -A
conferir "árvore: a exceção vale só no arquivo dela" 1 "$(arvore)"
grep -q '^b.md:' "$T/out" && ! grep -q '^a.test.py:' "$T/out"
conferir "árvore: acusa o arquivo de fora e cala o permitido" 0 $?
git rm -q --cached b.md
conferir "árvore: só com o arquivo permitido, passa" 0 "$(arvore)"

# A exceção cala o trecho que ela casa, não a linha: o que estiver ao lado continua acusado.
repo trecho; lista 'zorbax'
echo "o kit mora em github.com/zorbax/kit" > so.md
echo "Projeto Zorbax, ao lado de github.com/zorbax/kit" > junto.md
echo "fulana${arroba}exemplo.com e $real" > emails.md
printf '*:zorbax/kit\n*:fulana@exemplo\\.com\n' > verificar-generico.permitidos
git add -A
conferir "árvore: termo ao lado do trecho permitido reprova" 1 "$(arvore)"
grep -q '^junto.md:' "$T/out" && grep -q '^emails.md:' "$T/out" && ! grep -q '^so.md:' "$T/out"
conferir "árvore: acusa o termo e o e-mail ao lado do trecho, e cala a linha só com o trecho" 0 $?
sem_lista

repo isenta
echo "texto" > a.md
printf 'a.md:x*\n' > verificar-generico.permitidos; git add -A
conferir "árvore: exceção que casa a linha vazia barra com 2" 2 "$(arvore)"
printf 'a.md:.*Zorbax.*\n' > verificar-generico.permitidos; git add -A
conferir "árvore: exceção com .* na ponta barra com 2" 2 "$(arvore)"
printf 'a.md:Zorbax\n' > verificar-generico.permitidos; git add -A
conferir "árvore: exceção que descreve só o trecho passa" 0 "$(arvore)"

repo indice
echo "limpo" > doc.md; git add -A
echo "$real" >> doc.md
conferir "árvore: o que não está no índice não conta" 0 "$(arvore)"
git add -A
conferir "árvore: o que está no índice conta" 1 "$(arvore)"

repo gitconfig; sem_lista
printf 'zorbax\n' > "$T/lista-pelo-git"
git config --global prumo.termos "$T/lista-pelo-git"
echo "Zorbax" > doc.md; git add -A
conferir "árvore: a lista apontada pelo git config vale" 1 "$(arvore)"
git config --global --unset prumo.termos

# --- padrões sem lista, que valem também no CI: segredo, dado pessoal, domínio de órgão e pasta de
# projeto no servidor. Cada valor se monta na hora, para este arquivo não carregar o que a trava acusa.
um36=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
repo segredo; sem_lista
printf 'token: gh%s_%s\n' p "$um36" > doc.md; git add -A
conferir "árvore: token do GitHub reprova, sem lista" 1 "$(arvore)"
grep -q '^doc.md:1: segredo: token' "$T/out"
conferir "árvore: o achado diz segredo" 0 $?

repo chave; sem_lista
printf -- '-----BEG%s RSA PRIVATE KEY-----\n' IN > id.pem; git add -A
conferir "árvore: chave privada reprova" 1 "$(arvore)"

repo url-senha; sem_lista
printf 'DATABASE_URL=mysql:/%sapp:s3nh4%sdb.example/app\n' / "$arroba" > config.ini; git add -A
conferir "árvore: senha dentro de URL reprova" 1 "$(arvore)"
grep -q 'segredo: DATABASE_URL' "$T/out"
conferir "árvore: a senha na URL sai como segredo" 0 $?

repo cpf; sem_lista
printf 'cliente: %s.%s.%s-%s\n' 123 456 789 09 > doc.md; git add -A
conferir "árvore: CPF reprova" 1 "$(arvore)"
grep -q 'dado pessoal' "$T/out"
conferir "árvore: o CPF sai como dado pessoal" 0 $?

repo cnpj; sem_lista
printf 'cnpj %s.%s.%s/%s-%s\n' 12 345 678 0001 90 > doc.md; git add -A
conferir "árvore: CNPJ reprova" 1 "$(arvore)"

repo celular; sem_lista
printf 'ligue (00) 9%s-%s\n' 1234 5678 > doc.md; git add -A
conferir "árvore: celular reprova" 1 "$(arvore)"

repo orgao; sem_lista
printf 'portal em https://servicos.exemplo.%s.br/consulta\n' gov > doc.md; git add -A
conferir "árvore: domínio de órgão público reprova" 1 "$(arvore)"

repo servidor; sem_lista
printf 'rode em /var/www/%s/app\n' loja > doc.md; git add -A
conferir "árvore: pasta de projeto no servidor reprova" 1 "$(arvore)"

repo padroes-limpos; sem_lista
printf '%s\n' 'versão 1.6.0 de 01/12/2026, commit 3d3c42e5aac5ba805825da76410c181273ba90b1' \
  'o servidor serve /var/www' 'https://example.com/a:b e id-token: write' 'pedido 12345-6789' > doc.md
git add -A
conferir "árvore: versão, data, hash, a raiz do servidor sem pasta, URL sem senha e número comum passam" 0 "$(arvore)"

repo segredo-permitido; sem_lista
printf 'exemplo: gh%s_%s\n' p "$um36" > doc.md
printf 'doc.md:gh%s_a{36}\n' p > verificar-generico.permitidos; git add -A
conferir "árvore: a exceção cala o segredo de mentira no arquivo dela" 0 "$(arvore)"

# --- vizinhos: cada projeto ao lado do kit casa um termo da lista ou está declarado genérico
V="$T/vz"
mkdir -p "$V/kit" "$V/loja-zorbax" "$V/framework" "$V/.oculta" "$V/app-remoto" "$V/modulo-wex"
git -C "$V/app-remoto" init -q
git -C "$V/app-remoto" remote add origin https://gitlab.example.com/grupo-qux/sub-qux/app-qux.git
printf '{"name": "fornecedor-wex/pacote-wex"}\n' > "$V/modulo-wex/composer.json"
cd "$V/kit" && git init -q && cp "$KIT/manutencao/verificar-generico.sh" . && echo nada > doc.md && git add -A
git config prumo.vizinhos "$V"
lista 'termo-qualquer'
conferir "vizinhos: projeto fora da lista reprova" 1 "$(arvore)"
for n in loja-zorbax framework app-remoto grupo-qux sub-qux app-qux modulo-wex fornecedor-wex pacote-wex; do
  grep -qxF "(vizinhos): projeto vizinho fora da lista local: $n" "$T/out" || printf '%s ' "$n"
done > "$T/faltas"
conferir "vizinhos: acusa a pasta, os grupos e o repositório do remoto e o nome do composer.json" "" "$(cat "$T/faltas")"
grep -qE 'local: (kit|\.oculta)$' "$T/out"
conferir "vizinhos: o próprio kit e a pasta oculta não contam" 1 $?
lista 'zorbax' 'qux' 'wex' 'app-remoto' '# genérico: framework'
conferir "vizinhos: com um termo para cada nome e a palavra comum declarada, passa" 0 "$(arvore)"
lista 'zorbax' 'qux' 'wex' 'app-remoto'
conferir "vizinhos: sem a declaração, a palavra comum reprova" 1 "$(arvore)"
git config --unset prumo.vizinhos
conferir "vizinhos: sem o prumo.vizinhos, não confere" 0 "$(arvore)"
git config prumo.vizinhos "$V"; sem_lista
conferir "vizinhos: sem a lista, não confere" 0 "$(arvore)"
lista 'termo-qualquer' '# genérico: framework'
git commit -qm limpo
sh verificar-generico.sh --commits HEAD > "$T/out" 2> "$T/err"; st=$?
conferir "vizinhos: o --commits, que o pre-push roda, também barra" 1 $st
conferir "vizinhos: e acusa cada nome uma vez" 1 "$(grep -c 'fora da lista local: loja-zorbax$' "$T/out")"
git config prumo.vizinhos "$T/nao-existe"
conferir "vizinhos: prumo.vizinhos que não é pasta barra com 2" 2 "$(arvore)"
# O worktree do próprio kit, ao lado dele, não é vizinho; outro repositório git, que não é worktree, continua barrado.
W="$T/wt"
mkdir -p "$W" && git init -q "$W/kit" && cd "$W/kit" && cp "$KIT/manutencao/verificar-generico.sh" . && echo nada > doc.md && git add -A && git commit -qm base
git worktree add -q "$W/kit-trabalho" -b trabalho
git config prumo.vizinhos "$W"; lista 'termo-qualquer'
conferir "vizinhos: worktree do mesmo repositório passa" 0 "$(arvore)"
git init -q "$W/outro"
conferir "vizinhos: pasta que não é worktree continua barrada" 1 "$(arvore)"
grep -qxF '(vizinhos): projeto vizinho fora da lista local: outro' "$T/out" && ! grep -q 'kit-trabalho' "$T/out"
conferir "vizinhos: e a acusação sai só para ela, não para o worktree" 0 $?
sem_lista

# --- trava que falha barra
repo quebrada; lista '('
echo "texto" > doc.md; git add -A
conferir "árvore: lista que não compila barra com 2" 2 "$(arvore)"
sem_lista

cd "$T" && sh "$KIT/manutencao/verificar-generico.sh" > "$T/out" 2> "$T/err"
conferir "fora de um repositório git barra com 2" 2 $?

# --- mensagem
repo msg; sem_lista
conferir "mensagem: limpa passa" 0 "$(mensagem 'fix(frete): o cálculo arredonda depois da soma\n\nAntes arredondava cada item.\n')"
conferir "mensagem: a marca Co-Authored-By reprova" 1 "$(mensagem "fix: x\n\nCo-Authored-By: Claude Opus <noreply${arroba}anthropic.com>\n")"
conferir "mensagem: a marca Generated with reprova" 1 "$(mensagem 'feat: y\n\nGenerated with [Claude Code](https://claude.com/claude-code)\n')"
conferir "mensagem: coautoria humana com e-mail de exemplo passa" 0 "$(mensagem "fix: z\n\nCo-Authored-By: Fulana <fulana${arroba}example.com>\n")"
conferir "mensagem: e-mail real reprova" 1 "$(mensagem "fix: z\n\nRevisado por $real\n")"
# O git põe "# Author: Nome <e-mail>" no modelo da mensagem quando o autor não é quem commita.
conferir "mensagem: linha de comentário não conta" 0 "$(mensagem "fix: w\n# Author:    Ana <$real>\n")"
conferir "mensagem: o diff depois da tesoura não conta" 0 "$(mensagem "fix: v\n# ------------------------ >8 ------------------------\n+$real\n")"
lista 'zorbax'
conferir "mensagem: termo da lista local reprova" 1 "$(mensagem 'feat: tela do Zorbax\n')"
sem_lista

# --- commits de uma faixa, como o CI confere cada push
repo commits; sem_lista
echo a > a.md; git add -A; git commit -q -m "docs: a"
base=$(git rev-parse HEAD)
echo b > b.md; git add -A; git commit -q -m "fix: b" -m "Co-Authored-By: Claude <noreply${arroba}anthropic.com>"
echo c > c.md; git add -A; git commit -q -m "fix: c"
sh verificar-generico.sh --commits "$base..HEAD" > "$T/out" 2> "$T/err"
conferir "commits: a marca num commit da faixa reprova" 1 $?
grep -q "^$(git rev-parse --short HEAD~1):" "$T/out"
conferir "commits: o achado diz o commit" 0 $?
sh verificar-generico.sh --commits "HEAD~1..HEAD" > "$T/out" 2> "$T/err"
conferir "commits: fora da faixa, o histórico não conta" 0 $?
sh verificar-generico.sh --commits "naoexiste..HEAD" > "$T/out" 2> "$T/err"
conferir "commits: faixa que não se lê barra com 2" 2 $?
# A árvore de cada commit conta: o trecho que um commit põe e o seguinte tira foi publicado assim mesmo.
base=$(git rev-parse HEAD)
echo "contato: $real" > d.md; git add -A; git commit -q -m "docs: d"
git rm -q d.md; git commit -q -m "docs: sem d"
sh verificar-generico.sh > "$T/out" 2> "$T/err"
conferir "commits: a árvore do topo, sozinha, passa" 0 $?
sh verificar-generico.sh --commits "$base..HEAD" > "$T/out" 2> "$T/err"
conferir "commits: o e-mail que um commit pôs e o seguinte tirou reprova" 1 $?
grep -q "^$(git rev-parse --short HEAD~1):d.md:1: e-mail: contato" "$T/out" && [ "$(grep -c . "$T/out")" -eq 1 ]
conferir "commits: o achado diz commit, arquivo e linha, uma vez" 0 $?
sh verificar-generico.sh --commits HEAD --not "$base" > "$T/out" 2> "$T/err"
conferir "commits: aceita a faixa em vários argumentos, como o pre-push passa" 1 $?
sh verificar-generico.sh --commit HEAD > "$T/out" 2> "$T/err"
conferir "commit: a árvore de um commit limpo passa" 0 $?
sh verificar-generico.sh --commit naoexiste > "$T/out" 2> "$T/err"
conferir "commit: commit que não se lê barra com 2" 2 $?
lista 'zorbax'
echo "Projeto Zorbax" > z.md; git add -A; git commit -q -m "docs: z"
git rm -q z.md; git commit -q -m "docs: sem z"
sh verificar-generico.sh --commits HEAD~2..HEAD > "$T/out" 2> "$T/err"
grep -q "^$(git rev-parse --short HEAD~1):z.md:1: termo da lista local" "$T/out"
conferir "commits: com a lista local, o termo na árvore de um commit reprova" 0 $?
# Cada commit vale pelas exceções que ele trazia: depois de renomear o arquivo e a exceção, o commit
# antigo segue coberto pela dele, e a exceção de hoje não isenta o commit que não a tinha.
lista 'zorbax'
base=$(git rev-parse HEAD)
echo "Projeto Zorbax" > velho.md; echo "velho.md:Zorbax" > verificar-generico.permitidos; git add -A; git commit -q -m "docs: velho"
git mv velho.md novo.md; echo "novo.md:Zorbax" > verificar-generico.permitidos; git add -A; git commit -q -m "docs: novo"
sh verificar-generico.sh --commits "$base..HEAD" > "$T/out" 2> "$T/err"
conferir "commits: o commit de antes da renomeação vale pela exceção que ele trazia" 0 $?
git rm -q novo.md; git commit -q -m "docs: sem novo"
echo "Projeto Zorbax" > outro.md; git add -A; git commit -q -m "docs: outro"
sh verificar-generico.sh --commits HEAD~1..HEAD > "$T/out" 2> "$T/err"
conferir "commits: a exceção de outro arquivo não isenta" 1 $?
git rm -q outro.md verificar-generico.permitidos; git commit -q -m "docs: limpo"
sem_lista

# --- histórico do pacote: cada versão no caminho de origem, só o objeto que o pacote leva
repo historico; sem_lista
a=$(printf 'a%.0s' $(seq 40)); b=$(printf 'b%.0s' $(seq 40)); c=$(printf 'c%.0s' $(seq 40))
d=$(printf 'd%.0s' $(seq 40)); e=$(printf 'e%.0s' $(seq 40))
mkdir -p h/objetos sub
echo "limpo" > "h/objetos/$a"
echo "contato: $real" > "h/objetos/$b"
echo "teste em ${home}me/x/projeto" > "h/objetos/$c"
echo "Projeto Zorbax" > "h/objetos/$e"
printf '{"formato": 1, "pecas": {"doc.md": {"atual": "%s", "historico": ["%s", "%s", "%s"]}, "a.test.py": {"atual": "%s", "historico": ["%s", "%s"]}}}\n' \
  "$a" "$a" "$b" "$d" "$c" "$c" "$e" > h/pecas.json
printf 'a.test.py:%sme/x/\n' "$home" > verificar-generico.permitidos
cd sub && sh ../verificar-generico.sh --historico ../h > "$T/out" 2> "$T/err"; st=$?; cd ..
conferir "histórico: versão com e-mail real reprova, com a pasta dita a partir de quem chama" 1 $st
grep -q "^doc.md@$b:1: e-mail: contato" "$T/out" && [ "$(grep -c . "$T/out")" -eq 1 ]
conferir "histórico: o achado diz origem@hash; a exceção vale pelo caminho de origem; objeto ausente não conta" 0 $?
grep -q 'historico-retido' "$T/err"
conferir "histórico: a saída manda o hash para o historico-retido" 0 $?
lista 'zorbax'
sh verificar-generico.sh --historico h > "$T/out" 2> "$T/err"
grep -q "^a.test.py@$e:1: termo da lista local" "$T/out"
conferir "histórico: com a lista local, o termo numa versão antiga reprova" 0 $?
sem_lista
rm "h/objetos/$b"
conferir "histórico: sem o objeto acusado, passa" 0 "$(sh verificar-generico.sh --historico h > "$T/out" 2> "$T/err"; echo $?)"
conferir "histórico: sem pecas.json barra com 2" 2 "$(sh verificar-generico.sh --historico sub > "$T/out" 2> "$T/err"; echo $?)"

# --- os hooks do kit, num commit de verdade
for h in pre-commit commit-msg pre-push; do
  [ -x "$KIT/.githooks/$h" ]
  conferir "hook: .githooks/$h tem bit de execução (sem ele o git o ignora calado)" 0 $?
done
repo hooks
mkdir .githooks && cp "$KIT/.githooks/pre-commit" "$KIT/.githooks/commit-msg" "$KIT/.githooks/pre-push" .githooks/ && mkdir -p manutencao && cp "$KIT/manutencao/verificar-generico.sh" manutencao/
git config core.hooksPath .githooks
echo "ok" > a.md; git add -A
git commit -q -m "docs: a" > /dev/null 2>&1
conferir "hook: commit limpo passa" 0 $?
echo "$real" > b.md; git add -A
git commit -q -m "docs: b" > /dev/null 2>&1
conferir "hook: o pre-commit barra a árvore com achado" 1 $?
git rm -q --cached b.md && rm b.md
echo "ok" > c.md; git add -A
git commit -q -m "fix: c" -m "Co-Authored-By: Claude <noreply${arroba}anthropic.com>" > /dev/null 2>&1
conferir "hook: o commit-msg barra a marca" 1 $?
# O pre-push: o commit feito com --no-verify não chega ao remoto, nem com o seguinte tirando o trecho.
git init -q --bare "$T/remoto.git" && git remote add origin "$T/remoto.git"
git commit -q -m "docs: c" > /dev/null 2>&1
git push -q origin main > "$T/out" 2> "$T/err"
conferir "hook: o pre-push deixa subir o commit limpo" 0 $?
echo "$real" > e.md; git add -A; git commit -q --no-verify -m "docs: e"
git rm -q e.md; git commit -q -m "docs: sem e" > /dev/null 2>&1
git push -q origin main > "$T/out" 2> "$T/err"
conferir "hook: o pre-push barra o commit com achado, mesmo tirado depois" 1 $?
[ "$(git --git-dir="$T/remoto.git" rev-parse main)" = "$(git rev-parse HEAD~2)" ]
conferir "hook: o remoto fica onde estava" 0 $?
git push -q origin --delete naoexiste > /dev/null 2>&1
git push -q origin HEAD~2:refs/heads/outra > "$T/out" 2> "$T/err"
conferir "hook: branch nova com o que o remoto já tem passa" 0 $?
# A tag de versão só sobe com tudo na versão dela: o portão de versão roda sobre a árvore da tag.
cp "$KIT/manutencao/verificar-versao.sh" manutencao/
git checkout -q -b versao HEAD~2
printf '{\n  "version": "2.0.0"\n}\n' > package.json
printf '# Changelog\n\n## v2.0.0 (01/12/2026)\n' > CHANGELOG.md
git add package.json CHANGELOG.md && git commit -q -m "chore: v2.0.0" > /dev/null 2>&1
git tag -a v2.0.1 -m v2.0.1
git push -q origin v2.0.1 > "$T/out" 2> "$T/err"
conferir "hook: tag de versão que não bate com o package.json não sobe" 1 $?
grep -q 'package.json:2: version 2.0.0, mas a tag é v2.0.1' "$T/out" "$T/err"
conferir "hook: e a saída diz o que não bate" 0 $?
conferir "hook: o remoto fica sem a tag" "" "$(git --git-dir="$T/remoto.git" tag -l v2.0.1)"
git tag -a v2.0.0 -m v2.0.0
git push -q origin v2.0.0 > "$T/out" 2> "$T/err"
conferir "hook: tag de versão que bate sobe" 0 $?
git tag marco && git push -q origin marco > "$T/out" 2> "$T/err"
conferir "hook: tag que não é de versão não passa pelo portão de versão" 0 $?

printf 'verificar-generico: %s ok, %s falha(s)\n' "$ok" "$falhas"
[ "$falhas" -eq 0 ]
