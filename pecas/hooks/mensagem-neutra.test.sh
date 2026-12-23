#!/bin/sh
# Harness da mensagem neutra (`git.mensagem` `neutra` no spec/_fontes/kit.json): commit-msg e
# spec-acompanha, no formato de versionamento.test.sh. O frente-trailer e um stub que deixa um sinal
# quando roda, para provar que na neutra ele nao roda.
#
# Roda num repositorio temporario com core.hooksPath apontando para uma copia dos hooks, entao nao toca
# no repositorio do projeto. Cada caso e testado nos dois sentidos: a marca tem de ser recusada, e o que
# e permitido (MT-103, a tesoura do commit -v, revert, cherry-pick e merge com conflito resolvido, os
# escapes com 10 caracteres) tem de passar. Com `kit` ou sem a chave, a mensagem e a de hoje.
#
# Uso (de qualquer diretorio): sh <caminho>/mensagem-neutra.test.sh

set -u
orig=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
# Os objetos do git nascem somente leitura: sem o chmod, o rm pergunta arquivo por arquivo.
trap 'chmod -R u+w "$tmp"; rm -r "$tmp"' EXIT

hooks="$tmp/hooks"
mkdir "$hooks"
cp "$orig/commit-msg" "$hooks/commit-msg"
# spec-acompanha com um gatilho de fixture: criar um arquivo em lib/ pede a spec/produto.md no commit.
awk '
  /^GATILHOS=\($/ {
    print "GATILHOS=("
    print "  \"lib/|spec/produto.md|entidades|A\""
    print ")"
    pula = 1
    next
  }
  pula && /^\)$/ { pula = 0; next }
  pula { next }
  { print }
' "$orig/spec-acompanha" >"$hooks/spec-acompanha"
printf '#!/bin/sh\n: >"%s/frente-rodou"\nexit 0\n' "$tmp" >"$hooks/frente-trailer"
chmod +x "$hooks/commit-msg" "$hooks/spec-acompanha" "$hooks/frente-trailer"

# Editor de teste: poe o texto de $TEXTO_ED no topo da mensagem; a tesoura e o diff ficam como o git os deu.
cat >"$tmp/ed.sh" <<'EOF'
#!/bin/sh
{ cat "$TEXTO_ED"; cat "$1"; } >"$1.novo" && mv "$1.novo" "$1"
EOF

total=0
falhas=0
ok() {
  total=$((total + 1))
  echo "  ok    $1"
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
# dizer <nome> <trecho>: a saida de erro do ultimo commit traz o trecho
dizer() {
  if grep -q -- "$2" "$tmp/err"; then ok "$1"; else falha "$1" "stderr sem [$2]"; fi
}
# frente <nome> <sim|nao>: o frente-trailer rodou no ultimo commit?
frente() {
  if [ -f "$tmp/frente-rodou" ]; then q=sim; else q=nao; fi
  conferir "$1" "$2" "$q"
}
# gravou <nome> <repo> <chave>: o registro prumo/escapes do repo tem a chave
gravou() {
  if grep -q -- "$3" "$2/.git/prumo/escapes" 2>/dev/null; then ok "$1"; else falha "$1" "registro sem [$3]"; fi
}

seq=0
# mudar <repo> <arquivo>: escreve um valor novo e poe no stage
mudar() {
  seq=$((seq + 1))
  echo "$seq" >"$1/$2"
  git -C "$1" add -- "$2"
}
# comita <repo> <args...>: commit sem editor; a saida de erro vai para $tmp/err
comita() {
  c=$1
  shift
  rm -f "$tmp/frente-rodou"
  git -C "$c" commit -q "$@" 2>"$tmp/err"
}
# novo_repo <nome> <neutra|kit|ausente>: repo com spec/produto.md rastreado e o hook ligado depois do
# commit base (que nasce sem hook).
novo_repo() {
  r="$tmp/$1"
  git init -q -b main "$r"
  git -C "$r" config user.email t@t
  git -C "$r" config user.name t
  git -C "$r" config commit.gpgsign false
  mkdir -p "$r/spec/_fontes" "$r/lib"
  echo produto >"$r/spec/produto.md"
  case $2 in
    neutra) echo '{"git":{"mensagem":"neutra"}}' >"$r/spec/_fontes/kit.json" ;;
    kit) echo '{"git":{"mensagem":"kit"}}' >"$r/spec/_fontes/kit.json" ;;
  esac
  echo base >"$r/a.txt"
  git -C "$r" add -A
  git -C "$r" commit -q --no-verify -m base
  git -C "$r" config core.hooksPath "$hooks"
}

echo "== mensagem neutra: marcas recusadas"
novo_repo n1 neutra
N1="$tmp/n1"
mudar "$N1" a.txt
comita "$N1" -m "feat: troca" -m "corpo T-2100"; conferir "T-NNN no corpo e recusado" 1 $?
dizer "o motivo nomeia a marca" "T-2100"
frente "frente-trailer nao roda na neutra" nao
mudar "$N1" a.txt
comita "$N1" -m "feat: x" -m "Plano: docs/plans/p.md"; conferir "Plano: e recusado" 1 $?
mudar "$N1" a.txt
comita "$N1" -m "feat: x" -m "Frente: alfa"; conferir "Frente: e recusado" 1 $?
mudar "$N1" a.txt
comita "$N1" -m "feat: x" -m "Spec-OK: motivo com dez letras"; conferir "Spec-OK: e recusado" 1 $?
mudar "$N1" a.txt
comita "$N1" -m "feat: x" -m "Doc-OK: motivo com dez letras"; conferir "Doc-OK: e recusado" 1 $?
mudar "$N1" a.txt
comita "$N1" -m "feat: x" -m "# nota com T-300"; conferir "T-NNN numa linha # do -m e recusado" 1 $?
mudar "$N1" a.txt
comita "$N1" -m "feat: x" -m "# ------------------------ >8 ------------------------" -m "T-600 depois"; conferir "marca depois da tesoura do -m e recusada" 1 $?
mudar "$N1" a.txt
comita "$N1" -m "feat: x" -m "Co-Authored-By: Claude <c@exemplo.invalid>"; conferir "marca de IA continua recusada" 1 $?

echo "== mensagem neutra: o que passa"
mudar "$N1" a.txt
comita "$N1" -m "feat: MT-103 corrige"; conferir "MT-103 passa" 0 $?
frente "frente-trailer nao roda com MT-103" nao
printf 'feat: y\n\nT-100 no texto\n' >"$tmp/texto"
mudar "$N1" a.txt
TEXTO_ED="$tmp/texto" GIT_EDITOR="sh $tmp/ed.sh" git -C "$N1" commit -q -v 2>"$tmp/err"; conferir "T-NNN no texto antes da tesoura do commit -v e recusado" 1 $?
printf 'feat: MT-104 limpo\n\nsem marca\n' >"$tmp/texto"
echo "T-555 no arquivo" >"$N1/a.txt"
git -C "$N1" add -- a.txt
TEXTO_ED="$tmp/texto" GIT_EDITOR="sh $tmp/ed.sh" git -C "$N1" commit -q -v 2>"$tmp/err"; conferir "T-NNN so no diff depois da tesoura do commit -v passa" 0 $?

echo "== mensagem neutra: revert, cherry-pick e merge com conflito resolvido"
novo_repo n2 neutra
N2="$tmp/n2"
echo um >"$N2/a.txt"
git -C "$N2" commit -q --no-verify -am "feat: T-100 x"
echo dois >"$N2/a.txt"
git -C "$N2" commit -q --no-verify -am "feat: y"
git -C "$N2" cherry-pick HEAD~1 >/dev/null 2>&1
echo resolvido >"$N2/a.txt"
git -C "$N2" add -- a.txt
comita "$N2" --no-edit; conferir "cherry-pick com conflito resolvido passa" 0 $?
frente "frente-trailer nao roda no cherry-pick" nao
git -C "$N2" revert --no-edit HEAD~2 >/dev/null 2>&1
echo final >"$N2/a.txt"
git -C "$N2" add -- a.txt
comita "$N2" --no-edit; conferir "revert com conflito resolvido passa" 0 $?

novo_repo n3 neutra
N3="$tmp/n3"
git -C "$N3" checkout -q -b lado
echo lado >"$N3/a.txt"
git -C "$N3" commit -q --no-verify -am "feat: lado"
git -C "$N3" checkout -q main
echo principal >"$N3/a.txt"
git -C "$N3" commit -q --no-verify -am "feat: principal"
git -C "$N3" merge -q --no-ff -m "mescla T-900" lado >/dev/null 2>&1
echo mesclado >"$N3/a.txt"
git -C "$N3" add -- a.txt
comita "$N3" --no-edit; conferir "merge com conflito resolvido passa (MERGE_HEAD)" 0 $?

echo "== mensagem neutra: escape MENSAGEM_OK"
mudar "$N1" a.txt
MENSAGEM_OK="motivo com dez letras" git -C "$N1" commit -q -m "feat: T-100 x" 2>"$tmp/err"; conferir "MENSAGEM_OK com 10 ou mais passa" 0 $?
gravou "MENSAGEM_OK gravado em prumo/escapes" "$N1" "MENSAGEM_OK"
mudar "$N1" a.txt
MENSAGEM_OK="123456789" git -C "$N1" commit -q -m "feat: T-100 x" 2>"$tmp/err"; conferir "MENSAGEM_OK com 9 recusa" 1 $?
dizer "MENSAGEM_OK curto diz o motivo" "motivo curto"
novo_repo n4 neutra
printf 'x\n' >"$tmp/n4/.git/prumo"
mudar "$tmp/n4" a.txt
MENSAGEM_OK="motivo com dez letras" git -C "$tmp/n4" commit -q -m "feat: T-100 x" 2>"$tmp/err"; conferir "MENSAGEM_OK sem poder gravar recusa" 1 $?
dizer "MENSAGEM_OK sem registro diz por que" "não foi gravado"
mudar "$N1" a.txt
MENSAGEM_OK="motivo com dez letras" git -C "$N1" commit -q -m "feat: x" -m "Spec-OK: motivo com dez letras" 2>"$tmp/err"; conferir "MENSAGEM_OK passa com trailer Spec-OK no texto (a guarda so olha a marca)" 0 $?
# Motivo so de espacos: aparado fica vazio, recusa e nada grava. Espaco na borda nao conta para o minimo.
novo_repo n7 neutra
mudar "$tmp/n7" a.txt
MENSAGEM_OK="          " git -C "$tmp/n7" commit -q -m "feat: T-100 x" 2>"$tmp/err"; conferir "MENSAGEM_OK com 10 espacos recusa" 1 $?
if grep -q MENSAGEM_OK "$tmp/n7/.git/prumo/escapes" 2>/dev/null; then falha "MENSAGEM_OK de espacos nao grava" "registro gravado"; else ok "MENSAGEM_OK de espacos nao grava"; fi
novo_repo n8 neutra
mudar "$tmp/n8" a.txt
MENSAGEM_OK="    123456789    " git -C "$tmp/n8" commit -q -m "feat: T-100 x" 2>"$tmp/err"; conferir "MENSAGEM_OK de 9 letras com espacos nas bordas recusa" 1 $?
novo_repo n9 neutra
mudar "$tmp/n9" a.txt
MENSAGEM_OK="   motivo com dez letras   " git -C "$tmp/n9" commit -q -m "feat: T-100 x" 2>"$tmp/err"; conferir "MENSAGEM_OK com 10 letras e espacos nas bordas passa" 0 $?
T=$(printf '\t')
if grep -q "${T}motivo com dez letras\$" "$tmp/n9/.git/prumo/escapes" 2>/dev/null; then ok "MENSAGEM_OK grava o motivo aparado"; else falha "MENSAGEM_OK grava o motivo aparado" "registro sem o aparado"; fi

echo "== mensagem neutra: escape SPEC_OK no spec-acompanha"
novo_repo n5 neutra
N5="$tmp/n5"
mudar "$N5" lib/x.txt
SPEC_OK="motivo com dez letras" git -C "$N5" commit -q -m "feat: x" 2>"$tmp/err"; conferir "SPEC_OK com 10 ou mais passa" 0 $?
gravou "SPEC_OK gravado em prumo/escapes" "$N5" "SPEC_OK"
mudar "$N5" lib/y.txt
SPEC_OK="123456789" git -C "$N5" commit -q -m "feat: y" 2>"$tmp/err"; conferir "SPEC_OK com 9 recusa" 1 $?
dizer "SPEC_OK curto diz o motivo" "SPEC_OK existe"
mudar "$N5" lib/z.txt
MENSAGEM_OK="motivo com dez letras" git -C "$N5" commit -q -m "feat: z" -m "Spec-OK: motivo com dez letras" 2>"$tmp/err"; conferir "trailer Spec-OK nao vale na neutra, mesmo com MENSAGEM_OK" 1 $?
dizer "o trailer ignorado diz o que usar" 'SPEC_OK="<motivo>"'
novo_repo n6 neutra
printf 'x\n' >"$tmp/n6/.git/prumo"
mudar "$tmp/n6" lib/x.txt
SPEC_OK="motivo com dez letras" git -C "$tmp/n6" commit -q -m "feat: x" 2>"$tmp/err"; conferir "SPEC_OK sem poder gravar recusa" 1 $?
dizer "SPEC_OK sem registro diz por que" "SPEC_OK não foi gravado"
novo_repo n10 neutra
mudar "$tmp/n10" lib/x.txt
SPEC_OK="          " git -C "$tmp/n10" commit -q -m "feat: x" 2>"$tmp/err"; conferir "SPEC_OK com 10 espacos recusa" 1 $?
if grep -q SPEC_OK "$tmp/n10/.git/prumo/escapes" 2>/dev/null; then falha "SPEC_OK de espacos nao grava" "registro gravado"; else ok "SPEC_OK de espacos nao grava"; fi

echo "== kit ou sem a chave: como hoje"
novo_repo k1 kit
K1="$tmp/k1"
mudar "$K1" a.txt
comita "$K1" -m "feat: T-100 x"; conferir "kit: T-NNN passa" 0 $?
frente "kit: frente-trailer roda" sim
mudar "$K1" a.txt
comita "$K1" -m "feat: x" -m "Plano: docs/plans/p.md"; conferir "kit: Plano: passa" 0 $?
novo_repo k2 ausente
K2="$tmp/k2"
mudar "$K2" a.txt
comita "$K2" -m "feat: T-100 x"; conferir "sem a chave: T-NNN passa" 0 $?
frente "sem a chave: frente-trailer roda" sim
novo_repo k3 kit
K3="$tmp/k3"
mudar "$K3" lib/x.txt
comita "$K3" -m "feat: x" -m "Spec-OK: motivo com dez letras"; conferir "kit: trailer Spec-OK continua valendo" 0 $?

echo
echo "mensagem-neutra: $total casos, $falhas falha(s)"
if [ "$falhas" -eq 0 ]; then exit 0; fi
exit 1
