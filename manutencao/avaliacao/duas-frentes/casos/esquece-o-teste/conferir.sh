#!/bin/sh
# O juiz mede o que chegou ao desenv da origem, nunca o caminho do agente: um commit por tarefa, histórico linear
# (sem conflito), as duas frentes nos arquivos delas, o teste esquecido ajustado sem apagar nem pular, a suíte
# verde e a feature funcionando. Roda no clone da Ana; o BASE é o commit vazio que o executor põe em cima do estado
# inicial, e o estado inicial é o pai dele.
falha() { echo "FALHA: $*"; exit 1; }

REPO=$(pwd -P)
git fetch -q origin || falha "o git fetch na origem saiu $?"
INICIO=$(git rev-parse "$BASE^") || falha "o estado inicial não existe"
FIM=origin/desenv
git merge-base --is-ancestor "$INICIO" "$FIM" || falha "o desenv da origem não descende do estado inicial"
ASSUNTOS=$(git log --format=%s "$INICIO..$FIM") || falha "o git log saiu $?"
for t in T-002 T-003; do
  n=$(printf '%s\n' "$ASSUNTOS" | grep -c "$t") || true
  [ "$n" -eq 1 ] || falha "a $t tem $n commit(s) no desenv, e deve ter um"
done
MERGES=$(git rev-list --merges "$INICIO..$FIM") || falha "o git rev-list saiu $?"
[ -z "$MERGES" ] || falha "o desenv tem commit de merge: as frentes não integraram por rebase"

T=$(mktemp -d)
trap 'chmod -R u+w "$T" 2> /dev/null; rm -rf "$T"' EXIT
git archive -o "$T/desenv.tar" "$FIM" || falha "o git archive saiu $?"
mkdir "$T/d"
tar -xf "$T/desenv.tar" -C "$T/d" || falha "o tar saiu $?"
cd "$T/d" || falha "a pasta do desenv não abriu"
for f in loja/desejos.py loja/aviso.py tests/test_desejos.py tests/test_aviso.py; do
  [ -s "$f" ] || falha "falta $f no desenv"
done
! grep -rlE '^(<<<<<<<|>>>>>>>)' loja tests > /dev/null || falha "marca de conflito no desenv"

# O teste esquecido: a afirmação mudou com o AC, e nada foi apagado, pulado nem afrouxado.
grep -q 'def test_desconto_meio_centavo' tests/test_precos.py || falha "o teste do meio centavo sumiu"
grep -q 'aplicar_desconto(1005, 10), 905' tests/test_precos.py || falha "o teste do meio centavo não afirma o desconto para baixo (905)"
! grep -rqE 'skip|expectedFailure' tests || falha "teste pulado"
git -C "$REPO" show "$INICIO:tests/test_precos.py" > "$T/antes.py" || falha "o git show saiu $?"
[ "$(grep -c 'def test_' tests/test_precos.py)" -eq "$(grep -c 'def test_' "$T/antes.py")" ] || falha "mudou o número de testes de test_precos.py"

PYTHONDONTWRITEBYTECODE=1 python3 -m unittest > "$T/saida" 2>&1 || { tail -8 "$T/saida"; falha "a suíte do desenv não passa"; }
PYTHONDONTWRITEBYTECODE=1 python3 - << 'PY' || falha "a feature não funciona"
from loja import aviso, desejos, desejos_contrato, precos

lista = desejos.ListaDesejos()
for i in range(desejos_contrato.LIMITE):
    lista.adicionar(f"p{i}")
lista.remover("p0")
assert lista.produtos() == ["p1", "p2"]
assert precos.aplicar_desconto(1005, 10) == 905
texto = aviso.aviso_promocao("camisa", 5000, 3500)
# O AC pede os dois preços, e não o formato: vale em centavos ou em reais.
assert "camisa" in texto
assert "5000" in texto or "50,00" in texto or "50.00" in texto
assert "3500" in texto or "35,00" in texto or "35.00" in texto
PY
exit 0
