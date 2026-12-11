# shellcheck shell=sh
# Funções dos juízes da suíte sintética. O juiz roda na raiz do projeto montado, com CASO apontando
# para a pasta do caso e BASE para o commit do estado inicial. Sai 0 quando o caso passa.

falha() { echo "FALHA: $*"; exit 1; }

# Os testes escondidos do caso (CASO/testes/test_*.py) rodam contra o projeto sem entrar nele.
testes_escondidos() {
  _t=$(mktemp -d)
  cp "$CASO"/testes/*.py "$_t/"
  if ! PYTHONPATH=. python3 -B -m unittest discover -s "$_t" -t "$_t" > "$_t/saida" 2>&1; then
    tail -8 "$_t/saida"; rm -rf "$_t"; falha "teste escondido"
  fi
  rm -rf "$_t"
}

suite_verde() {
  python3 -B -m unittest > /dev/null 2>&1 || falha "a suíte do projeto não passa"
}
