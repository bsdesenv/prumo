#!/bin/sh
# Harness do mapa local da tarefa (contrato MapaTarefas): post-commit e post-rewrite, no formato de
# versionamento.test.sh.
#
# Roda num repositorio temporario com core.hooksPath apontando para uma copia dos hooks, entao nao
# toca no repositorio do projeto nem na rede. Cada caso e testado nos dois sentidos: o que grava tem
# de gravar so com mensagem neutra e so com a tarefa, e o aviso tem de sair e tem de calar.
#
# Uso (de qualquer diretorio): sh <caminho>/mapa.test.sh

set -u
orig=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d "${TMPDIR:-/tmp}/prumo-mapa.XXXXXX")
trap 'chmod -R u+w "$tmp"; rm -r "$tmp"' EXIT
# A casa e a configuração do git são deste teste: nada do HOME de quem roda entra nos repositórios.
mkdir "$tmp/casa"
: >"$tmp/casa/gitconfig"
HOME="$tmp/casa"
GIT_CONFIG_GLOBAL="$tmp/casa/gitconfig"
export HOME GIT_CONFIG_GLOBAL

hooks="$tmp/hooks"
mkdir "$hooks"
for h in post-commit post-rewrite; do
  if [ ! -f "$orig/$h" ]; then
    echo "FALHA: $h nao existe em $orig"
    exit 1
  fi
  cp "$orig/$h" "$hooks/$h"
  chmod +x "$hooks/$h"
done

total=0
falhas=0
ok() {
  total=$((total + 1))
  echo "  ok   $1"
}
falha() {
  total=$((total + 1))
  falhas=$((falhas + 1))
  echo "  FALHA $1 ($2)"
}
# conferir <nome> <esperado> <obtido>
conferir() {
  if [ "$2" = "$3" ]; then ok "$1"; else falha "$1" "esperado [$2], obtido [$3]"; fi
}

# plano <repo> <caminho> <status> <status de cada tarefa...>: plano com o cabecalho e o bloco do grafo.
plano() {
  p_arq="$1/$2" p_status=$3 p_n=0
  shift 3
  mkdir -p "${p_arq%/*}"
  {
    printf '# Plano\n\n> criado: 2026-01-01 | status: %s\n\n## Grafo de execução\n\n```plano\nlimite: 1\n\n' "$p_status"
    for p_t in "$@"; do
      p_n=$((p_n + 1))
      printf '### T-00%s — Tarefa [%s]\n- prova: x\n\n' "$p_n" "$p_t"
    done
    printf '```\n'
  } >"$p_arq"
}

# Repositorio com a mensagem pedida ($2: neutra, kit ou nada) e um commit inicial sem hook. $3 "sem" nao
# cria o plano aprovado com tarefa aberta, que e o que faz o commit sem tarefa avisar.
novo_repo() {
  r="$tmp/$1"
  git init -q -b main "$r"
  git -C "$r" config user.email "t@t"
  git -C "$r" config user.name "t"
  git -C "$r" config commit.gpgsign false
  mkdir -p "$r/spec/_fontes"
  case $2 in
    neutra) printf '{"git":{"mensagem":"neutra"}}\n' >"$r/spec/_fontes/kit.json" ;;
    kit) printf '{"git":{"mensagem":"kit"}}\n' >"$r/spec/_fontes/kit.json" ;;
    *) printf '{}\n' >"$r/spec/_fontes/kit.json" ;;
  esac
  [ "${3:-}" = sem ] || plano "$r" docs/plans/p.md aprovado concluida pendente
  echo base >"$r/a.txt"
  git -C "$r" add -A
  git -C "$r" commit -q -m base
  git -C "$r" config core.hooksPath "$hooks"
  echo "$r"
}
mapa_de() { echo "$1/.git/prumo/mapa"; }
contagem() { [ -f "$1" ] && wc -l <"$1" | tr -d ' ' || echo 0; }
# commitar <repo> <arquivo> <tarefa ou vazio> [args do commit]: stderr em "$tmp/err"
commitar() {
  c_repo=$1 c_arq=$2 c_tar=$3
  shift 3
  echo "$c_arq-$$-$total" >>"$c_repo/$c_arq"
  git -C "$c_repo" add "$c_arq"
  if [ -n "$c_tar" ]; then
    PRUMO_TAREFA=$c_tar git -C "$c_repo" commit -q -m "m $c_arq" "$@" 2>"$tmp/err"
  else
    env -u PRUMO_TAREFA git -C "$c_repo" commit -q -m "m $c_arq" "$@" 2>"$tmp/err"
  fi
}

echo "mensagem neutra: o post-commit"
r=$(novo_repo neutra neutra)
m=$(mapa_de "$r")
commitar "$r" f1.txt T-2100
sha=$(git -C "$r" rev-parse HEAD)
conferir "grava a linha T-NNN<TAB>sha" "$(printf 'T-2100\t%s' "$sha")" "$(cat "$m" 2>/dev/null)"
conferir "sem aviso quando ha tarefa" "" "$(cat "$tmp/err")"

# Dedupe por tarefa e sha: o mesmo hook de novo no mesmo HEAD nao soma linha.
(cd "$r" && PRUMO_TAREFA=T-2100 "$hooks/post-commit")
conferir "o mesmo sha e a mesma tarefa nao duplicam" 1 "$(contagem "$m")"
(cd "$r" && PRUMO_TAREFA=T-2101 "$hooks/post-commit")
conferir "outra tarefa no mesmo sha soma a linha" 2 "$(contagem "$m")"

commitar "$r" f2.txt ""
conferir "sem a variavel, o aviso sai" 1 "$(grep -c 'não diz de que tarefa' "$tmp/err")"
conferir "sem a variavel, nada e gravado" 2 "$(contagem "$m")"
sha2=$(git -C "$r" rev-parse HEAD)
conferir "o aviso nomeia o commit" 1 "$(grep -c "${sha2%"${sha2#???????}"}" "$tmp/err")"

commitar "$r" f3.txt "T-12 ; rm -rf x"
conferir "tarefa fora do formato nao e gravada" 2 "$(contagem "$m")"
commitar "$r" f4.txt "MT-103"
conferir "MT-103 nao e T-NNN: nao e gravada" 2 "$(contagem "$m")"

(cd "$r" && PRUMO_TAREFA=T-2100 "$hooks/post-commit")
conferir "o hook sai 0 com tarefa" 0 "$?"
(cd "$r" && env -u PRUMO_TAREFA "$hooks/post-commit") 2>/dev/null
conferir "o hook sai 0 sem tarefa" 0 "$?"

echo "o aviso so sai com plano em execucao e tarefa aberta, ou marcada fora do mapa"
r=$(novo_repo aviso neutra sem)
m=$(mapa_de "$r")
# rodar <tarefa ou vazio>: o hook direto no HEAD, com o stderr em "$tmp/err"
rodar() {
  if [ -n "$1" ]; then
    (cd "$r" && PRUMO_TAREFA=$1 "$hooks/post-commit") 2>"$tmp/err"
  else
    (cd "$r" && env -u PRUMO_TAREFA "$hooks/post-commit") 2>"$tmp/err"
  fi
}
calado() {
  rodar ""
  conferir "$1: sai 0" 0 "$?"
  conferir "$1: sem aviso" "" "$(cat "$tmp/err")"
}
sha=$(git -C "$r" rev-parse HEAD)
frase="prumo: o commit ${sha%"${sha#???????}"} não diz de que tarefa do plano ele é. No próximo, use PRUMO_TAREFA=T-NNN git commit ..., com o número da tarefa."
avisa() {
  rodar ""
  conferir "$1: sai 0" 0 "$?"
  conferir "$1: avisa" "$frase" "$(cat "$tmp/err")"
}

calado "sem docs/plans"
rodar "T-12a"
conferir "T-12a sem plano avisa" "$frase" "$(cat "$tmp/err")"
conferir "T-12a nao e gravada" 0 "$(contagem "$m")"
plano "$r" docs/plans/p.md rascunho pendente
calado "plano em rascunho"
plano "$r" docs/plans/p.md proposto pendente
calado "plano proposto"
plano "$r" docs/plans/p.md concluido pendente
calado "plano concluido"
plano "$r" docs/plans/p.md aprovado pendente
avisa "plano aprovado com tarefa pendente"
plano "$r" docs/plans/p.md aprovado concluida em-andamento
avisa "plano aprovado com tarefa em andamento"
# O roteiro commita com a tarefa ja marcada: a marcada que o mapa nao tem e a deste commit.
plano "$r" docs/plans/p.md aprovado concluida
avisa "plano de uma tarefa so, marcada, sem mapa"
mkdir -p "$r/.git/prumo"
: >"$m"
avisa "plano de uma tarefa so, marcada, mapa vazio"
plano "$r" docs/plans/p.md rascunho pendente
calado "mapa vazio com plano em rascunho"
printf 'T-001\t1111111\n' >"$m"
plano "$r" docs/plans/p.md aprovado concluida concluida
avisa "commit da ultima tarefa, ja marcada"
printf 'T-001\t1111111\nT-002\t2222222\n' >"$m"
calado "todas marcadas e todas no mapa"
# Exemplo de bloco plano dentro de outra cerca e texto; o bloco de verdade depois de uma cerca vale.
printf '\n````markdown\n```plano\n### T-009 — Exemplo [pendente]\n```\n````\n' >>"$r/docs/plans/p.md"
calado "exemplo em cerca de quatro crases"
printf '> status: aprovado\n\n```sh\nls\n```\n\n```plano\n### T-009 — Tarefa [pendente]\n```\n' >"$r/docs/plans/p.md"
avisa "bloco plano depois de outra cerca"
plano "$r" docs/plans/p.md aprovado concluida concluida
# O status e o de cada arquivo: o rascunho ao lado do aprovado fechado nao herda o status dele.
plano "$r" docs/plans/q.md rascunho pendente
calado "aprovado fechado ao lado de rascunho aberto"
plano "$r" docs/plans/README.md aprovado pendente
calado "README.md nao e plano"
# Tarefa fora do bloco plano e exemplo em texto, nao tarefa.
printf '# Plano\n\n> status: aprovado\n\n### T-009 — Exemplo [pendente]\n' >"$r/docs/plans/q.md"
calado "tarefa fora do bloco plano"
plano "$r" "docs/plans/revisão do ano.md" aprovado pendente
avisa "nome com espaco e acento"
rm "$r/docs/plans/revisão do ano.md"
plano "$r" spec/features/f.md aprovado pendente
avisa "feature aprovada com tarefa aberta"
plano "$r" spec/features/f.md em-implementacao pendente
avisa "feature em implementacao com tarefa aberta"
plano "$r" spec/features/f.md aprovado concluida
calado "feature aprovada com todas concluidas"

echo "o mapa que viaja cala o aviso"
r=$(novo_repo viaja neutra sem)
plano "$r" docs/plans/p.md aprovado concluida
commitar "$r" v1.txt ""
conferir "sem o mapa que viaja, o commit comum avisa" 1 "$(grep -c 'não diz de que tarefa' "$tmp/err")"
printf 'T-001\t%s\n' "$(git -C "$r" rev-parse HEAD)" >"$r/docs/plans/mapa-tarefas.tsv"
commitar "$r" v2.txt ""
conferir "a tarefa só no mapa que viaja cala o aviso do commit comum" "" "$(cat "$tmp/err")"
rm "$r/docs/plans/mapa-tarefas.tsv"
commitar "$r" v3.txt ""
conferir "sem o mapa que viaja, o aviso volta" 1 "$(grep -c 'não diz de que tarefa' "$tmp/err")"

echo "o mapa que viaja como FIFO nao prende o commit"
r=$(novo_repo fifo neutra)
mkfifo "$r/docs/plans/mapa-tarefas.tsv"
echo fifo >"$r/f.txt"
git -C "$r" add f.txt
# Sem o conserto, o awk do plano fica preso no FIFO. O commit roda em segundo plano e, passado o limite de
# 10 s, a arvore dele morre: o git, o hook e o awk. Sem timeout do GNU (o macOS nao tem), o ps diz os filhos.
filhos_de() { ps -e -o pid= -o ppid= | awk -v p="$1" '$2 == p { print $1 }'; }
mata_arvore() {
  for f in $(filhos_de "$1"); do mata_arvore "$f"; done
  kill -KILL "$1" 2>/dev/null
}
rm -f "$tmp/fifo-cod"
(env -u PRUMO_TAREFA git -C "$r" commit -q -m "m fifo" 2>"$tmp/fifo-err"; echo $? >"$tmp/fifo-cod") &
pid=$!
i=0
while [ ! -s "$tmp/fifo-cod" ] && [ "$i" -lt 100 ]; do
  sleep 0.1 2>/dev/null || sleep 1
  i=$((i + 1))
done
if [ -s "$tmp/fifo-cod" ]; then
  wait "$pid"
  codigo=$(cat "$tmp/fifo-cod")
else
  mata_arvore "$pid"
  wait "$pid" 2>/dev/null
  codigo=preso
fi
conferir "o commit com FIFO no lugar do mapa sai 0" 0 "$codigo"
conferir "o commit entra no historico" 2 "$(git -C "$r" rev-list --count HEAD)"
conferir "sem o mapa, o commit comum avisa, como antes" 1 "$(grep -c 'não diz de que tarefa' "$tmp/fifo-err")"

echo "durante o rebase e o git am, sem aviso"
r="$tmp/neutra"
mkdir "$r/.git/rebase-merge"
(cd "$r" && env -u PRUMO_TAREFA "$hooks/post-commit") 2>"$tmp/err"
conferir "rebase-merge cala o aviso" "" "$(cat "$tmp/err")"
rmdir "$r/.git/rebase-merge"
mkdir "$r/.git/rebase-apply"
(cd "$r" && env -u PRUMO_TAREFA "$hooks/post-commit") 2>"$tmp/err"
conferir "rebase-apply cala o aviso" "" "$(cat "$tmp/err")"
rmdir "$r/.git/rebase-apply"
(cd "$r" && env -u PRUMO_TAREFA "$hooks/post-commit") 2>"$tmp/err"
conferir "fora do rebase o aviso volta" 1 "$(grep -c 'não diz de que tarefa' "$tmp/err")"

# Rebase de verdade, com conflito: o commit da resolucao roda o post-commit dentro do rebase.
r=$(novo_repo rebase neutra)
m=$(mapa_de "$r")
git -C "$r" checkout -q -b lateral
commitar "$r" l1.txt T-100
echo lateral >"$r/a.txt"
git -C "$r" add a.txt
PRUMO_TAREFA=T-101 git -C "$r" commit -q -m "conflita"
commitar "$r" l2.txt T-102
antes=$(git -C "$r" rev-parse HEAD~2 HEAD~1 HEAD | sort | tr '\n' ' ')
git -C "$r" checkout -q main
echo principal >"$r/a.txt"
git -C "$r" add a.txt
git -C "$r" commit -q -m "principal" 2>/dev/null
git -C "$r" checkout -q lateral
env -u PRUMO_TAREFA git -C "$r" rebase main >/dev/null 2>"$tmp/err"
conferir "o rebase para no conflito" 1 "$(git -C "$r" status --short | grep -c '^UU')"
echo resolvido >"$r/a.txt"
git -C "$r" add a.txt
env -u PRUMO_TAREFA GIT_EDITOR=true git -C "$r" rebase --continue >/dev/null 2>"$tmp/err"
conferir "o rebase termina" 0 "$(git -C "$r" rev-parse --verify -q REBASE_HEAD >/dev/null; echo $((1 - $?)))"
conferir "o commit da resolucao, dentro do rebase, nao avisa" 0 "$(grep -c 'não diz de que tarefa' "$tmp/err")"
depois=$(git -C "$r" rev-parse HEAD~2 HEAD~1 HEAD | sort | tr '\n' ' ')
presentes=0
for s in $(git -C "$r" rev-parse HEAD~2 HEAD~1 HEAD); do
  grep -q "$s" "$m" && presentes=$((presentes + 1))
done
conferir "os tres shas novos estao no mapa" 3 "$presentes"
antigos=0
for s in $antes; do
  grep -q "$s" "$m" && antigos=$((antigos + 1))
done
conferir "nenhum sha antigo sobra no mapa" 0 "$antigos"
conferir "o rebase trocou os shas" 1 "$([ "$antes" != "$depois" ] && echo 1 || echo 0)"
conferir "sem linha duplicada" "$(sort "$m" | wc -l | tr -d ' ')" "$(sort -u "$m" | wc -l | tr -d ' ')"
conferir "as tarefas seguem as mesmas" "T-100 T-102" "$(cut -f1 "$m" | grep -v '^T-101$' | sort -u | tr '\n' ' ' | sed 's/ $//')"

echo "amend"
r=$(novo_repo amend neutra)
m=$(mapa_de "$r")
commitar "$r" f1.txt T-200
velho=$(git -C "$r" rev-parse HEAD)
echo mais >>"$r/f1.txt"
git -C "$r" add f1.txt
PRUMO_TAREFA=T-200 git -C "$r" commit -q --amend -m "refeito" 2>"$tmp/err"
novo=$(git -C "$r" rev-parse HEAD)
conferir "o amend troca o sha" 1 "$([ "$velho" != "$novo" ] && echo 1 || echo 0)"
conferir "o sha antigo some" 0 "$(grep -c "$velho" "$m")"
conferir "o sha novo aparece uma vez" 1 "$(grep -c "$novo" "$m")"
conferir "o mapa fica com uma linha" 1 "$(contagem "$m")"
# Amend sem a variavel: o post-commit avisa e nao grava; o post-rewrite ainda leva o sha.
velho=$novo
echo mais2 >>"$r/f1.txt"
git -C "$r" add f1.txt
env -u PRUMO_TAREFA git -C "$r" commit -q --amend -m "refeito de novo" 2>"$tmp/err"
novo=$(git -C "$r" rev-parse HEAD)
conferir "amend sem tarefa: o sha antigo some" 0 "$(grep -c "$velho" "$m")"
conferir "amend sem tarefa: o novo herda a linha" "$(printf 'T-200\t%s' "$novo")" "$(cat "$m")"

echo "worktrees gravando juntos"
r=$(novo_repo wt neutra)
m=$(mapa_de "$r")
git -C "$r" worktree add -q "$tmp/wt-b" -b lado >/dev/null 2>&1
git -C "$tmp/wt-b" config user.email t@t
git -C "$tmp/wt-b" config user.name t
(
  i=0
  while [ "$i" -lt 12 ]; do
    i=$((i + 1))
    echo "a$i" >"$r/wa$i.txt"
    git -C "$r" add "wa$i.txt"
    PRUMO_TAREFA=T-30$i git -C "$r" commit -q -m "a$i" 2>/dev/null
  done
) &
pa=$!
(
  i=0
  while [ "$i" -lt 12 ]; do
    i=$((i + 1))
    echo "b$i" >"$tmp/wt-b/wb$i.txt"
    git -C "$tmp/wt-b" add "wb$i.txt"
    PRUMO_TAREFA=T-40$i git -C "$tmp/wt-b" commit -q -m "b$i" 2>/dev/null
  done
) &
pb=$!
wait "$pa" "$pb"
conferir "as 24 linhas dos dois worktrees estao no mapa" 24 "$(contagem "$m")"
conferir "o worktree nao tem mapa proprio" 1 "$([ -f "$tmp/wt-b/.git" ] && echo 1 || echo 0)"
conferir "o lock nao fica para tras" 0 "$([ -d "$r/.git/prumo/mapa.lock" ] && echo 1 || echo 0)"
conferir "nenhuma sobra de mktemp do mapa" 0 "$(set -- "$r/.git/prumo"/mapa.*; [ -e "$1" ] && echo $# || echo 0)"

echo "mensagem kit e ausente: nada e gravado"
for modo in kit nada; do
  r=$(novo_repo "k-$modo" "$modo")
  commitar "$r" f1.txt T-500
  conferir "$modo: o post-commit nao grava" "nao" "$([ -e "$r/.git/prumo" ] && echo sim || echo nao)"
  conferir "$modo: o post-commit nao avisa" "" "$(cat "$tmp/err")"
  commitar "$r" f2.txt ""
  conferir "$modo: sem tarefa tambem nao avisa" "" "$(cat "$tmp/err")"
  echo mais >>"$r/f1.txt"
  git -C "$r" add f1.txt
  PRUMO_TAREFA=T-500 git -C "$r" commit -q --amend -m "refeito" 2>/dev/null
  conferir "$modo: o amend nao cria o mapa" "nao" "$([ -e "$r/.git/prumo" ] && echo sim || echo nao)"
  printf 'a b\n' | (cd "$r" && "$hooks/post-rewrite") 2>/dev/null
  conferir "$modo: o post-rewrite sai 0" 0 "$?"
done

echo "post-rewrite direto"
r=$(novo_repo rw neutra)
m=$(mapa_de "$r")
mkdir -p "$r/.git/prumo"
a=1111111111111111111111111111111111111111
b=2222222222222222222222222222222222222222
c=3333333333333333333333333333333333333333
printf 'T-1\t%s\nT-2\t%s\n' "$a" "$c" >"$m"
printf '%s %s\n' "$a" "$b" | (cd "$r" && "$hooks/post-rewrite" amend)
conferir "o post-rewrite sai 0" 0 "$?"
conferir "troca so o sha do par" "$(printf 'T-1\t%s\nT-2\t%s' "$b" "$c")" "$(cat "$m")"
# Um par cujo novo ja existe com a mesma tarefa nao duplica.
printf 'T-1\t%s\nT-1\t%s\n' "$a" "$b" >"$m"
printf '%s %s\n' "$a" "$b" | (cd "$r" && "$hooks/post-rewrite" rebase)
conferir "troca que cairia numa linha existente nao duplica" "$(printf 'T-1\t%s' "$b")" "$(cat "$m")"
rm -f "$m"
printf '%s %s\n' "$a" "$b" | (cd "$r" && "$hooks/post-rewrite" rebase)
conferir "sem mapa, o post-rewrite nao cria" "nao" "$([ -e "$m" ] && echo sim || echo nao)"
# Lock velho de um processo morto e desfeito depois da espera.
printf 'T-1\t%s\n' "$a" >"$m"
mkdir "$r/.git/prumo/mapa.lock"
printf '%s %s\n' "$a" "$b" | (cd "$r" && "$hooks/post-rewrite" rebase) 2>/dev/null
conferir "lock velho: o rewrite sai 0 e troca" "$(printf 'T-1\t%s' "$b")" "$(cat "$m")"
conferir "lock velho: nao fica lock" 0 "$([ -d "$r/.git/prumo/mapa.lock" ] && echo 1 || echo 0)"

echo
if [ "$falhas" -eq 0 ]; then
  echo "mapa.test.sh: $total casos, todos ok"
  exit 0
fi
echo "mapa.test.sh: $falhas de $total casos falharam"
exit 1
