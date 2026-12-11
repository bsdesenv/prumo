#!/bin/sh
# Prova o portão verde numa linha (AC-1903). Sem -v, a rodada verde imprime só o resumo e a vermelha mostra a
# falha como antes; com -v, a saída é a de antes, byte a byte. Cada caso roda uma cópia do testar.sh num
# repositório git temporário, com harnesses falsos e um manutencao/verificar-versao.sh falso.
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

# 2. rodada vermelha sem -v: a falha como hoje, sem as linhas ok
roda "$M" "$TMP/s2"; c=$?
cat > "$TMP/e2" <<'EOF'
FALHA  vermelho.test.sh
     ! FALHA caso 2: esperado 3, veio 4
       caso 1 ok
       FALHA caso 2: esperado 3, veio 4
testar: 2 verdes, falharam: vermelho.test.sh
EOF
if [ "$c" -eq 1 ] && cmp -s "$TMP/s2" "$TMP/e2"; then r=0; else r=1; fi
confere "vermelha sem -v: falha como hoje" "$r" "$TMP/s2"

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

# 4. rodada vermelha com -v: a saída de hoje, byte a byte
roda "$M" "$TMP/s4" -v; c=$?
cat > "$TMP/e4" <<'EOF'
ok     verde.test.sh: verde: 1 caso
FALHA  vermelho.test.sh
     ! FALHA caso 2: esperado 3, veio 4
       caso 1 ok
       FALHA caso 2: esperado 3, veio 4
ok     manutencao/verificar-versao.sh: versao: v9.9.9 confere
testar: 2 verdes, falharam: vermelho.test.sh
EOF
if [ "$c" -eq 1 ] && cmp -s "$TMP/s4" "$TMP/e4"; then r=0; else r=1; fi
confere "vermelha com -v: saída de hoje" "$r" "$TMP/s4"

if [ "$falhas" -eq 0 ]; then
  echo "testar-saida: 4 casos verdes"
  exit 0
fi
echo "testar-saida: $falhas caso(s) falharam"
exit 1
