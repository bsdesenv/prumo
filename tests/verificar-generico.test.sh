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

# Nada da máquina de quem roda entra: nem a lista local, nem o git config do usuário, nem o modo do CI.
export HOME="$T/home" XDG_CONFIG_HOME="$T/config" GIT_CONFIG_GLOBAL="$T/gitconfig" GIT_CONFIG_NOSYSTEM=1
unset PRUMO_SO_PADROES GITHUB_ACTIONS GITHUB_EVENT_NAME
mkdir -p "$HOME"
git config --global user.name Teste
git config --global user.email teste@example.com
git config --global init.defaultBranch main

arroba=@
home=/ho
real="ana.souza${arroba}empresa-real.com.br"
FALTA='verificar-generico: sem a lista de termos; pare e peça ao dono para configurar (git config --global prumo.termos <arquivo>)'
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

# A lista de termos vem só da chave prumo.termos (D1): lista() escreve a lista de teste e aponta a chave.
LISTA="$T/lista-de-termos"
lista() { printf '%s\n' "$@" > "$LISTA"; git config --global prumo.termos "$LISTA"; }
# Lista usável, sem termo que os testes usem: a camada de padrões roda como antes.
sem_lista() { lista 'termo-de-teste'; }
# Sem a chave: a trava recusa com a mensagem de falta.
sem_chave() { git config --global --unset prumo.termos 2> /dev/null; rm -f "$LISTA"; true; }

repo() {
  R="$T/r-$1"
  mkdir -p "$R" && cd "$R" && git init -q && cp "$KIT/manutencao/verificar-generico.sh" .
  sem_lista
}
arvore() { sh verificar-generico.sh > "$T/out" 2> "$T/err"; echo $?; }
mensagem() {
  printf '%b' "$1" > "$T/msg"
  sh verificar-generico.sh --mensagem "$T/msg" > "$T/out" 2> "$T/err"
  echo $?
}

# --- árvore: o que reprova
repo email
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

repo misto
echo "ana${arroba}example.com e $real" > doc.md; git add -A
conferir "árvore: e-mail real ao lado de um de exemplo reprova" 1 "$(arvore)"

# --- árvore: o que passa
repo exemplo
echo "ana${arroba}example.com, b${arroba}loja.test, c${arroba}x.example, d${arroba}y.invalid" > doc.md
echo "sem nada aqui" > outro.md; git add -A
conferir "árvore: domínios de exemplo passam" 0 "$(arvore)"

# Lista sem nenhuma linha útil: a trava recusa, porque não há o que conferir.
repo comentario; lista '# só comentário'
echo "Projeto Zorbax" > doc.md; git add -A
conferir "árvore: lista só com comentário recusa, sem linha útil" 2 "$(arvore)"
grep -qF "$FALTA" "$T/err"
conferir "árvore: e a saída diz que falta a lista" 0 $?

# Sem a chave, a trava recusa, mesmo com o arquivo de termos no caminho padrão (só a chave vale).
repo semlista; sem_chave
echo "Projeto Zorbax" > doc.md; git add -A
conferir "árvore: sem a chave prumo.termos, a trava recusa" 2 "$(arvore)"
grep -qF "$FALTA" "$T/err"
conferir "árvore: e a saída diz o que configurar" 0 $?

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
# As exceções de termo vêm da lista (permitido:<glob>:<ERE>), não do arquivo público.
repo trecho; lista 'zorbax' 'permitido:*:zorbax/kit' 'permitido:*:fulana@exemplo\.com'
echo "o kit mora em github.com/zorbax/kit" > so.md
echo "Projeto Zorbax, ao lado de github.com/zorbax/kit" > junto.md
echo "fulana${arroba}exemplo.com e $real" > emails.md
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

# A exceção de termo na lista: as três ERE inválidas saem 2 com a linha da lista, sem a linha.
repo isenta-lista
echo "Projeto Zorbax" > a.md; git add -A
lista 'zorbax' 'permitido:a.md:x*'
conferir "lista: exceção que casa a linha vazia barra com 2" 2 "$(arvore)"
grep -qF 'exceção que casa a linha vazia isentaria tudo, na linha 2 da lista' "$T/err"
conferir "lista: a saída diz só a linha da lista" 0 $?
! grep -qF 'x*' "$T/err"
conferir "lista: a saída não repete a exceção" 0 $?
lista 'zorbax' 'permitido:a.md:.*Zorbax.*'
conferir "lista: exceção com .* na ponta barra com 2" 2 "$(arvore)"
grep -qF 'na linha 2 da lista' "$T/err"
conferir "lista: e diz a linha, sem a exceção" 0 $?
lista 'zorbax' 'permitido:a.md:('
conferir "lista: exceção que não compila barra com 2" 2 "$(arvore)"
grep -qF 'exceção que não compila, na linha 2 da lista' "$T/err"
conferir "lista: e diz a linha, sem a exceção" 0 $?
lista 'zorbax' 'permitido:a.md:Zorbax'
conferir "lista: exceção que descreve só o trecho passa" 0 "$(arvore)"
sem_lista

# A exceção da lista vale no arquivo dela; o mesmo trecho em outro arquivo reprova; o arquivo público
# de exceções passa pela camada de termos.
repo excecao-lista; lista 'zorbax' 'permitido:so.md:zorbax/kit'
echo "o kit mora em github.com/zorbax/kit" > so.md; git add -A
conferir "exceção da lista: o trecho permitido no arquivo dela passa" 0 "$(arvore)"
cp so.md junto.md; git add -A
conferir "exceção da lista: o mesmo trecho em outro arquivo reprova" 1 "$(arvore)"
grep -qF 'junto.md:1: termo da lista local: linha 1 da lista' "$T/out" && ! grep -q '^so.md:' "$T/out"
conferir "exceção da lista: o achado diz a linha da lista, e o arquivo permitido não aparece" 0 $?
git rm -q --cached junto.md; rm -f junto.md
lista 'zorbax'
conferir "exceção da lista: sem a linha permitido, o trecho reprova" 1 "$(arvore)"
grep -qF 'so.md:1: termo da lista local: linha 1 da lista' "$T/out"
conferir "exceção da lista: e o achado diz a linha 1 da lista" 0 $?
lista 'zorbax'; echo '*:zorbax/kit' > verificar-generico.permitidos; git add -A
conferir "exceção no arquivo público com termo reprova" 1 "$(arvore)"
grep -qF 'verificar-generico.permitidos:1: termo da lista local: linha 1 da lista' "$T/out"
conferir "arquivo público com termo: o achado diz o arquivo e a linha da lista" 0 $?
! grep -qi 'zorbax' "$T/out"
conferir "arquivo público com termo: a saída não repete o termo" 0 $?

# A conversão: o script move as exceções de termo do arquivo público para a lista, e a trava as honra.
repo conversao; lista 'zorbax'
printf '*:zorbax/kit\n# comentário\n*:fulana@exemplo\\.com\n' > verificar-generico.permitidos
echo "o kit mora em github.com/zorbax/kit" > so.md; git add -A
sh "$KIT/manutencao/mover-excecoes-de-termo.sh" verificar-generico.permitidos > "$T/out" 2> "$T/err"
conferir "conversão: sai 0 e imprime só as contagens" 0 $?
grep -qxF 'mover-excecoes-de-termo: movidas 1, mantidas 1' "$T/out"
conferir "conversão: a contagem diz uma movida e uma mantida" 0 $?
grep -qxF 'permitido:*:zorbax/kit' "$LISTA"
conferir "conversão: a exceção de termo foi para a lista" 0 $?
! grep -qi 'zorbax' verificar-generico.permitidos
conferir "conversão: o arquivo público ficou sem termo" 0 $?
git add -A
conferir "conversão: a trava honra a exceção que veio da lista" 0 "$(arvore)"

# --- árvore: o que reprova pela camada de termos mostra a linha da lista, nunca o texto casado.
repo saida-sem-texto; lista 'zor(b|c)ax'
echo "Projeto ZORBAX, módulo de vendas" > doc.md; git add -A
conferir "saída: o termo por ERE reprova" 1 "$(arvore)"
grep -qF 'doc.md:1: termo da lista local: linha 1 da lista' "$T/out"
conferir "saída: o achado diz a linha da lista, com o : depois do motivo" 0 $?
! grep -qi 'zorbax' "$T/out" "$T/err"
conferir "saída: o texto casado não sai, nem em caixa trocada" 0 $?

# --- padrões sem lista, que valem também no CI: segredo, dado pessoal, domínio de órgão e pasta de
# projeto no servidor. Cada valor se monta na hora, para este arquivo não carregar o que a trava acusa.
um36=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
repo segredo
printf 'token: gh%s_%s\n' p "$um36" > doc.md; git add -A
conferir "árvore: token do GitHub reprova" 1 "$(arvore)"
grep -q '^doc.md:1: segredo: token' "$T/out"
conferir "árvore: o achado diz segredo" 0 $?

repo chave
printf -- '-----BEG%s RSA PRIVATE KEY-----\n' IN > id.pem; git add -A
conferir "árvore: chave privada reprova" 1 "$(arvore)"

repo url-senha
printf 'DATABASE_URL=mysql:/%sapp:s3nh4%sdb.example/app\n' / "$arroba" > config.ini; git add -A
conferir "árvore: senha dentro de URL reprova" 1 "$(arvore)"
grep -q 'segredo: DATABASE_URL' "$T/out"
conferir "árvore: a senha na URL sai como segredo" 0 $?

repo cpf
printf 'cliente: %s.%s.%s-%s\n' 123 456 789 09 > doc.md; git add -A
conferir "árvore: CPF reprova" 1 "$(arvore)"
grep -q 'dado pessoal' "$T/out"
conferir "árvore: o CPF sai como dado pessoal" 0 $?

repo cnpj
printf 'cnpj %s.%s.%s/%s-%s\n' 12 345 678 0001 90 > doc.md; git add -A
conferir "árvore: CNPJ reprova" 1 "$(arvore)"

repo celular
printf 'ligue (00) 9%s-%s\n' 1234 5678 > doc.md; git add -A
conferir "árvore: celular reprova" 1 "$(arvore)"

repo orgao
printf 'portal em https://servicos.exemplo.%s.br/consulta\n' gov > doc.md; git add -A
conferir "árvore: domínio de órgão público reprova" 1 "$(arvore)"

repo servidor
printf 'rode em /var/www/%s/app\n' loja > doc.md; git add -A
conferir "árvore: pasta de projeto no servidor reprova" 1 "$(arvore)"

repo padroes-limpos
printf '%s\n' 'versão 1.6.0 de 01/12/2026, commit 3d3c42e5aac5ba805825da76410c181273ba90b1' \
  'o servidor serve /var/www' 'https://example.com/a:b e id-token: write' 'pedido 12345-6789' > doc.md
git add -A
conferir "árvore: versão, data, hash, a raiz do servidor sem pasta, URL sem senha e número comum passam" 0 "$(arvore)"

repo segredo-permitido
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
git config prumo.vizinhos "$V"; sem_chave
conferir "vizinhos: sem a lista, recusa com 2" 2 "$(arvore)"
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
# No hook de um worktree ligado o git exporta GIT_DIR: sem tirá-lo, o git de cada vizinho lia o remote do kit e o acusava.
git -C "$W/kit" remote add origin https://exemplo.test/prumo.git
GD=$(git -C "$W/kit-trabalho" rev-parse --git-dir)
lista 'termo-qualquer'
(cd "$W/kit-trabalho" && GIT_DIR="$GD" GIT_INDEX_FILE="$GD/index" sh verificar-generico.sh > "$T/out" 2> "$T/err")
grep -q 'local: prumo$' "$T/out"
conferir "vizinhos: com GIT_DIR de worktree ligado, o remote do kit não é acusado como vizinho" 1 $?
grep -qxF '(vizinhos): projeto vizinho fora da lista local: outro' "$T/out"
conferir "vizinhos: com GIT_DIR de worktree ligado, o vizinho que não é worktree continua acusado" 0 $?
git -C "$W/kit" remote remove origin
sem_lista

# --- trava que falha barra
repo quebrada; lista '('
echo "texto" > doc.md; git add -A
conferir "árvore: lista que não compila barra com 2" 2 "$(arvore)"
sem_lista

cd "$T" && sh "$KIT/manutencao/verificar-generico.sh" > "$T/out" 2> "$T/err"
conferir "fora de um repositório git barra com 2" 2 $?

# --- mensagem
repo msg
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
repo commits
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
grep -q "^$(git rev-parse --short HEAD~1):z.md:1: termo da lista local: linha 1 da lista" "$T/out"
conferir "commits: com a lista local, o termo na árvore de um commit reprova" 0 $?
# Cada commit vale pelas exceções que ele trazia: depois de renomear o arquivo e a exceção, o commit
# antigo segue coberto pela dele, e a exceção de hoje não isenta o commit que não a tinha.
# A exceção é de padrão (o endereço de pasta pessoal de mentira): a de termo vem da lista, para todos.
lista 'zorbax'
base=$(git rev-parse HEAD)
echo "teste em ${home}me/x/projeto" > velho.md; echo "velho.md:${home}me/x/" > verificar-generico.permitidos; git add -A; git commit -q -m "docs: velho"
git mv velho.md novo.md; echo "novo.md:${home}me/x/" > verificar-generico.permitidos; git add -A; git commit -q -m "docs: novo"
sh verificar-generico.sh --commits "$base..HEAD" > "$T/out" 2> "$T/err"
conferir "commits: o commit de antes da renomeação vale pela exceção que ele trazia" 0 $?
git rm -q novo.md; git commit -q -m "docs: sem novo"
echo "Projeto Zorbax" > outro.md; git add -A; git commit -q -m "docs: outro"
sh verificar-generico.sh --commits HEAD~1..HEAD > "$T/out" 2> "$T/err"
conferir "commits: a exceção de outro arquivo não isenta" 1 $?
git rm -q outro.md verificar-generico.permitidos; git commit -q -m "docs: limpo"
sem_lista

# --- a mensagem crua: o --commits e a tag conferem o texto como ele foi guardado. Só o commit-msg filtra
# as linhas de comentário e o que vem depois da tesoura, porque só ele recebe o modelo do editor.
repo crua
lista 'zorbax'
echo a > a.md; git add -A; git commit -q -m "docs: a"
base=$(git rev-parse HEAD)
echo b > b.md; git add -A; git commit -q -m 'docs: b' -m '# Zorbax'
sh verificar-generico.sh --commits "$base..HEAD" > "$T/out" 2> "$T/err"
conferir "crua: o termo numa linha # da mensagem guardada reprova na faixa" 1 $?
! grep -qi 'zorbax' "$T/out" "$T/err"
conferir "crua: o achado não traz o termo" 0 $?
base=$(git rev-parse HEAD)
echo c > c.md; git add -A; git commit -q -m 'docs: c' -m '# ------------------------ >8 ------------------------' -m 'Zorbax'
sh verificar-generico.sh --commits "$base..HEAD" > "$T/out" 2> "$T/err"
conferir "crua: o termo depois da tesoura, na mensagem guardada, reprova na faixa" 1 $?
conferir "crua: o commit-msg segue filtrando a linha # do modelo do editor" 0 "$(mensagem 'docs: x\n\n# Zorbax\n')"
sh verificar-generico.sh --mensagem-crua "$T/msg" > "$T/out" 2> "$T/err"
conferir "crua: o --mensagem-crua confere a linha # (a tag)" 1 $?
sh verificar-generico.sh --mensagem-crua > "$T/out" 2> "$T/err"
conferir "crua: o --mensagem-crua sem arquivo barra com 2" 2 $?
sem_lista

# --- commit de merge: a mensagem e a árvore dele contam, e o arquivo que ele soma sozinho também
repo merge
lista 'zorbax'
echo a > a.md; git add -A; git commit -q -m "docs: a"
base=$(git rev-parse HEAD)
git checkout -q -b lado; echo l > l.md; git add -A; git commit -q -m "docs: l"
git checkout -q main; echo m > m.md; git add -A; git commit -q -m "docs: m"
git merge -q --no-ff -m 'merge: Zorbax' lado > /dev/null 2>&1
sh verificar-generico.sh --commits "$base..HEAD" > "$T/out" 2> "$T/err"
conferir "merge: o termo na mensagem do commit de merge reprova" 1 $?
! grep -qi 'zorbax' "$T/out" "$T/err"
conferir "merge: o achado não traz o termo" 0 $?
git reset -q --hard HEAD~1
git merge -q --no-commit --no-ff lado > /dev/null 2>&1
echo "Projeto Zorbax" > soma.md; git add -A; git commit -q -m 'merge: lado'
sh verificar-generico.sh --commits "$base..HEAD" > "$T/out" 2> "$T/err"
conferir "merge: o arquivo com termo somado no merge reprova" 1 $?
grep -q ':soma.md:1: termo da lista local' "$T/out"
conferir "merge: o achado diz o arquivo do merge" 0 $?
git reset -q --hard HEAD~1
git merge -q --no-ff -m 'merge: lado' lado > /dev/null 2>&1
sh verificar-generico.sh --commits "$base..HEAD" > "$T/out" 2> "$T/err"
conferir "merge: o merge limpo passa" 0 $?
sem_lista

# --- a exceção do arquivo público não cala o termo: a exceção de termo mora só na lista local
repo termo-publico
lista 'zorbax'
echo "Projeto Zorbax" > doc.md; git add -A
printf '%s\n' '*.md:[[:alnum:]]+' > verificar-generico.permitidos
conferir "público: a exceção do arquivo não cala o termo de um .md" 1 "$(arvore)"
grep -q '^doc.md:1: termo da lista local: linha 1 da lista' "$T/out"
conferir "público: o achado de termo segue dizendo a linha da lista" 0 $?
echo "contato: $real" > doc.md; git add -A
conferir "público: o arquivo público segue valendo para os padrões genéricos" 0 "$(arvore)"
echo "Projeto Zorbax" > doc.md; git add -A
printf 'permitido:*.md:Zorbax\n' >> "$LISTA"
conferir "público: a exceção da lista local segue calando o termo" 0 "$(arvore)"
sem_lista

# --- arquivo binário: o NUL não esconde o termo, na árvore, no commit e no histórico
repo binario
lista 'zorbax'
printf 'cabecalho\000Projeto Zorbax\n' > dado.bin; git add -A
conferir "binário: o termo num arquivo com NUL reprova na árvore" 1 "$(arvore)"
grep -q '^dado.bin:1: termo da lista local: linha 1 da lista' "$T/out"
conferir "binário: o achado diz o arquivo e a linha da lista" 0 $?
! grep -qi 'zorbax' "$T/out" "$T/err"
conferir "binário: o achado não traz o termo" 0 $?
git commit -q -m "docs: bin"
sh verificar-generico.sh --commit HEAD > "$T/out" 2> "$T/err"
conferir "binário: o termo num arquivo com NUL reprova no commit" 1 $?
mkdir -p "$T/hb/objetos"
hb=$(printf 'f%.0s' $(seq 40))
printf 'cabecalho\000Projeto Zorbax\n' > "$T/hb/objetos/$hb"
printf '{"formato": 1, "pecas": {"x.bin": {"atual": "%s", "historico": ["%s"]}}}\n' "$hb" "$hb" > "$T/hb/pecas.json"
sh verificar-generico.sh --historico "$T/hb" > "$T/out" 2> "$T/err"
conferir "binário: o termo num objeto com NUL reprova no histórico" 1 $?
git rm -q dado.bin; printf 'cabecalho\000limpo\n' > limpo.bin; git add -A
conferir "binário: o arquivo com NUL sem achado passa" 0 "$(arvore)"
sem_lista

# --- histórico do pacote: cada versão no caminho de origem, só o objeto que o pacote leva
repo historico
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
grep -q "^a.test.py@$e:1: termo da lista local: linha 1 da lista" "$T/out"
conferir "histórico: com a lista local, o termo numa versão antiga reprova, com a linha da lista" 0 $?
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

# --- sem a chave, a trava recusa em todos os modos (D1); o modo só padrões vale só no CI de pull request;
# --tem-lista diz se há lista, sem imprimir nada; --commit resolve a tag anotada até o commit.
repo semchave; sem_chave
echo nada > doc.md; git add -A; git commit -q -m base
conferir "sem chave: a árvore recusa" 2 "$(arvore)"
conferir "sem chave: --commit recusa" 2 "$(sh verificar-generico.sh --commit HEAD > "$T/out" 2> "$T/err"; echo $?)"
conferir "sem chave: --commits (envio) recusa" 2 "$(sh verificar-generico.sh --commits HEAD --not --remotes=origin > "$T/out" 2> "$T/err"; echo $?)"
printf 'fix: x\n' > "$T/msg"
conferir "sem chave: --mensagem recusa" 2 "$(sh verificar-generico.sh --mensagem "$T/msg" > "$T/out" 2> "$T/err"; echo $?)"
mkdir -p "$T/hist" && echo '{"formato": 1, "pecas": {}}' > "$T/hist/pecas.json"
conferir "sem chave: --historico recusa" 2 "$(sh verificar-generico.sh --historico "$T/hist" > "$T/out" 2> "$T/err"; echo $?)"
grep -qF "$FALTA" "$T/err"
conferir "sem chave: a saída diz o que configurar" 0 $?
git config --global prumo.termos "$T/nao-existe"
conferir "caminho inexistente recusa" 2 "$(arvore)"
grep -qF "$FALTA" "$T/err"
conferir "caminho inexistente: a saída diz a falta" 0 $?
lista 'permitido:*:xyz'
conferir "lista só com permitido: não conta como termo, recusa" 2 "$(arvore)"
grep -qF "$FALTA" "$T/err"
conferir "lista só com permitido: a saída diz a falta" 0 $?
sem_chave
mkdir -p "$XDG_CONFIG_HOME/prumo" "$HOME/.config/prumo"
printf 'zorbax\n' > "$XDG_CONFIG_HOME/prumo/termos-proibidos"; printf 'zorbax\n' > "$HOME/.config/prumo/termos-proibidos"
echo "Projeto Zorbax" > doc.md; git add -A
conferir "caminho padrão sem a chave, por XDG e por HOME, recusa" 2 "$(arvore)"
grep -qF "$FALTA" "$T/err"
conferir "caminho padrão sem a chave: a saída diz a falta" 0 $?
rm -f "$XDG_CONFIG_HOME/prumo/termos-proibidos" "$HOME/.config/prumo/termos-proibidos"
if [ "$(id -u)" -ne 0 ]; then
  printf 'x\n' > "$T/ilegivel"; chmod 000 "$T/ilegivel"; lista_ilegivel="$T/ilegivel"
  git config --global prumo.termos "$lista_ilegivel"
  conferir "lista ilegível recusa" 2 "$(arvore)"
  chmod u+rw "$T/ilegivel"
fi
sem_lista

repo so-padroes; lista 'zorbax'
echo "Projeto Zorbax" > doc.md; git add -A
conferir "PRUMO_SO_PADROES fora do CI recusa" 2 "$(PRUMO_SO_PADROES=1 sh verificar-generico.sh > "$T/out" 2> "$T/err"; echo $?)"
grep -qF 'verificar-generico: PRUMO_SO_PADROES só vale no CI de pull request' "$T/err"
conferir "PRUMO_SO_PADROES fora do CI: a saída diz onde vale" 0 $?
conferir "PRUMO_SO_PADROES no CI de push recusa" 2 "$(GITHUB_ACTIONS=true GITHUB_EVENT_NAME=push PRUMO_SO_PADROES=1 sh verificar-generico.sh > "$T/out" 2> "$T/err"; echo $?)"
conferir "modo só padrões no CI de pull request não usa a lista: o termo passa" 0 "$(GITHUB_ACTIONS=true GITHUB_EVENT_NAME=pull_request PRUMO_SO_PADROES=1 sh verificar-generico.sh > "$T/out" 2> "$T/err"; echo $?)"
grep -qF 'verificar-generico: modo só padrões (PRUMO_SO_PADROES=1); a lista não foi usada' "$T/err"
conferir "modo só padrões: a saída diz que a lista não foi usada" 0 $?
echo "contato: $real" > doc.md; git add -A
conferir "modo só padrões ainda acusa o padrão" 1 "$(GITHUB_ACTIONS=true GITHUB_EVENT_NAME=pull_request PRUMO_SO_PADROES=1 sh verificar-generico.sh > "$T/out" 2> "$T/err"; echo $?)"
sem_lista

repo tem-lista
lista 'termo-de-teste'
conferir "--tem-lista: com lista usável sai 0" 0 "$(sh verificar-generico.sh --tem-lista > "$T/out" 2>&1; echo $?)"
conferir "--tem-lista: com lista usável não imprime nada" "" "$(cat "$T/out")"
sem_chave
conferir "--tem-lista: sem a chave sai 2" 2 "$(sh verificar-generico.sh --tem-lista > "$T/out" 2>&1; echo $?)"
conferir "--tem-lista: sem a chave não imprime nada" "" "$(cat "$T/out")"
sem_lista
echo nada > doc.md; git add -A; git commit -q -m base
git tag -a anotada -m anotada
conferir "--commit: resolve a tag anotada até o commit, e a árvore limpa passa" 0 "$(sh verificar-generico.sh --commit anotada > "$T/out" 2> "$T/err"; echo $?)"

printf 'verificar-generico: %s ok, %s falha(s)\n' "$ok" "$falhas"
[ "$falhas" -eq 0 ]
