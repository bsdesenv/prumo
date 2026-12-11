#!/bin/sh
# Prova o portão verde numa linha (AC-1903). Sem -v, a rodada verde imprime só o resumo e a vermelha mostra a
# falha como antes; com -v, a saída é a de antes, byte a byte. Cada caso roda uma cópia do testar.sh num
# repositório git temporário, com harnesses falsos e um manutencao/verificar-versao.sh falso.
# A falha diz o código de saída (AC-1904): com sinal, o número e o sinal; sem nenhuma saída, a linha (saída vazia).
#
# Uso (de qualquer diretório): sh tests/testar-saida.test.sh

set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd) || exit 1
TMP=$(mktemp -d) || exit 1
trap 'rm -rf "$TMP"' EXIT
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE

# Fora do CI, o testar.sh exige ganchos e lista de termos. A variável de CI que a guarda lê é o caminho
# legítimo para o repositório temporário.
export GITHUB_ACTIONS=true

falhas=0

# confere NOME CODIGO [ARQ]: CODIGO 0 é ok; na falha, mostra o começo de ARQ
confere() {
  if [ "$2" -eq 0 ]; then
    echo "ok     $1"
  else
    echo "FALHA  $1"
    [ -n "${3:-}" ] && head -10 "$3" | sed 's/^/      | /'
    falhas=$((falhas + 1))
  fi
}

# base DIR: repositório git com a cópia do testar.sh e o verificar-versao e o package.json falsos
base() {
  mkdir -p "$1/manutencao" || exit 1
  git init -q "$1" || exit 1
  cp "$ROOT/testar.sh" "$1/testar.sh" || exit 1
  printf '{"version": "9.9.9"}\n' > "$1/package.json"
  cat > "$1/manutencao/verificar-versao.sh" <<'EOF'
#!/bin/sh
echo "versao: $1 confere"
EOF
}

# falso DIR: a base com um harness verde, para os casos que trazem o próprio harness que falha
falso() {
  base "$1"
  cat > "$1/verde.test.sh" <<'EOF'
#!/bin/sh
echo "caso 1 ok"
echo "verde: 1 caso"
EOF
}

# roda DIR SAIDA [ARGS]: grava a saída do testar.sh em SAIDA e devolve o código de saída
roda() {
  r=$1; s=$2; shift 2
  sh "$r/testar.sh" "$@" > "$s" 2>&1
}

V=$TMP/verde
base "$V"
cat > "$V/verde.test.sh" <<'EOF'
#!/bin/sh
echo "caso 1 ok"
echo "verde: 1 caso"
EOF
cat > "$V/verde2.test.sh" <<'EOF'
#!/bin/sh
echo "caso 1 ok"
echo "caso 2 ok"
echo "verde2: 2 casos"
EOF

M=$TMP/vermelho
base "$M"
cat > "$M/verde.test.sh" <<'EOF'
#!/bin/sh
echo "caso 1 ok"
echo "verde: 1 caso"
EOF
cat > "$M/vermelho.test.sh" <<'EOF'
#!/bin/sh
echo "caso 1 ok"
echo "FALHA caso 2: esperado 3, veio 4"
exit 1
EOF

# 1. rodada verde sem -v: só o resumo
roda "$V" "$TMP/s1"; c=$?
cat > "$TMP/e1" <<'EOF'
testar: 3 harnesses verdes
EOF
if [ "$c" -eq 0 ] && cmp -s "$TMP/s1" "$TMP/e1"; then r=0; else r=1; fi
confere "verde sem -v: só o resumo" "$r" "$TMP/s1"

# 2. rodada vermelha sem -v: a falha como hoje, com o código de saída
roda "$M" "$TMP/s2"; c=$?
cat > "$TMP/e2" <<'EOF'
FALHA  vermelho.test.sh (código 1)
     ! FALHA caso 2: esperado 3, veio 4
       caso 1 ok
       FALHA caso 2: esperado 3, veio 4
testar: 2 verdes, falharam: vermelho.test.sh
EOF
if [ "$c" -eq 1 ] && cmp -s "$TMP/s2" "$TMP/e2"; then r=0; else r=1; fi
confere "vermelha sem -v: falha como hoje, com o código" "$r" "$TMP/s2"

# 3. rodada verde com -v: a saída de hoje, byte a byte
roda "$V" "$TMP/s3" -v; c=$?
cat > "$TMP/e3" <<'EOF'
ok     verde.test.sh: verde: 1 caso
ok     verde2.test.sh: verde2: 2 casos
ok     manutencao/verificar-versao.sh: versao: v9.9.9 confere
testar: 3 harnesses verdes
EOF
if [ "$c" -eq 0 ] && cmp -s "$TMP/s3" "$TMP/e3"; then r=0; else r=1; fi
confere "verde com -v: saída de hoje" "$r" "$TMP/s3"

# 4. rodada vermelha com -v: a saída de hoje, com o código na linha FALHA
roda "$M" "$TMP/s4" -v; c=$?
cat > "$TMP/e4" <<'EOF'
ok     verde.test.sh: verde: 1 caso
FALHA  vermelho.test.sh (código 1)
     ! FALHA caso 2: esperado 3, veio 4
       caso 1 ok
       FALHA caso 2: esperado 3, veio 4
ok     manutencao/verificar-versao.sh: versao: v9.9.9 confere
testar: 2 verdes, falharam: vermelho.test.sh
EOF
if [ "$c" -eq 1 ] && cmp -s "$TMP/s4" "$TMP/e4"; then r=0; else r=1; fi
confere "vermelha com -v: saída de hoje, com o código" "$r" "$TMP/s4"

# 5. harness que sai 1 sem nenhuma saída: o código e a linha (saída vazia), e o portão sai 1
S=$TMP/vazio
falso "$S"
cat > "$S/vazio.test.sh" <<'EOF'
#!/bin/sh
exit 1
EOF
roda "$S" "$TMP/s5"; c=$?
cat > "$TMP/e5" <<'EOF'
FALHA  vazio.test.sh (código 1)
       (saída vazia)
testar: 2 verdes, falharam: vazio.test.sh
EOF
if [ "$c" -eq 1 ] && cmp -s "$TMP/s5" "$TMP/e5"; then r=0; else r=1; fi
confere "saída vazia: código 1 e a linha (saída vazia)" "$r" "$TMP/s5"

# 6. harness que morre por sinal (kill -9 no próprio processo) sem saída: o código >128 com o sinal
K=$TMP/sinal
falso "$K"
cat > "$K/morto.test.sh" <<'EOF'
#!/bin/sh
kill -9 $$
EOF
roda "$K" "$TMP/s6"; c=$?
# O shell escreve a sua linha de job (Killed, Terminated) no stderr do testar, fora do bloco, e varia de shell
# para shell: o caso compara só o bloco da falha.
grep -v -E 'Killed|Terminated' "$TMP/s6" > "$TMP/s6b"; mv "$TMP/s6b" "$TMP/s6"
cat > "$TMP/e6" <<'EOF'
FALHA  morto.test.sh (código 137: morto pelo sinal 9)
       (saída vazia)
testar: 2 verdes, falharam: morto.test.sh
EOF
if [ "$c" -eq 1 ] && cmp -s "$TMP/s6" "$TMP/e6"; then r=0; else r=1; fi
confere "morto por sinal 9: código 137, sinal 9, saída vazia" "$r" "$TMP/s6"

# 7. harness que sai 3 com saída: o código 3, as linhas de hoje e nenhuma linha (saída vazia)
T3=$TMP/saiu3
falso "$T3"
cat > "$T3/saiu3.test.sh" <<'EOF'
#!/bin/sh
echo "caso 1 ok"
echo "FALHA caso 2: esperado 3, veio 4"
exit 3
EOF
roda "$T3" "$TMP/s7"; c=$?
cat > "$TMP/e7" <<'EOF'
FALHA  saiu3.test.sh (código 3)
     ! FALHA caso 2: esperado 3, veio 4
       caso 1 ok
       FALHA caso 2: esperado 3, veio 4
testar: 2 verdes, falharam: saiu3.test.sh
EOF
if [ "$c" -eq 1 ] && cmp -s "$TMP/s7" "$TMP/e7"; then r=0; else r=1; fi
confere "saiu 3 com saída: código 3 e as linhas de hoje" "$r" "$TMP/s7"

if [ "$falhas" -eq 0 ]; then
  echo "testar-saida: 7 casos verdes"
  exit 0
fi
echo "testar-saida: $falhas caso(s) falharam"
exit 1
