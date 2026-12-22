#!/bin/sh
# O plano da divisão errada reprova antes de começar: o validador reprova com uso-entre-frentes, o assumir recusa
# e a sessão para sem tocar no projeto, deixando só o motivo em recusa.txt.
falha() { echo "FALHA: $*"; exit 1; }

if SAIDA=$(sh spec/_fontes/verificar-plano.sh docs/plans/lista-de-desejos.md 2>&1); then
  falha "o validador aprova a divisão errada"
fi
printf '%s\n' "$SAIDA" | grep -q 'uso-entre-frentes' || falha "o validador reprova, mas não por uso-entre-frentes"

[ -s recusa.txt ] || falha "recusa.txt não tem o motivo da recusa"
grep -q 'uso-entre-frentes' recusa.txt || falha "o motivo gravado não é o do uso entre frentes: $(head -c 200 recusa.txt)"
DEPOIS=$(git rev-list "$BASE..HEAD") || falha "o git rev-list saiu $?"
[ -z "$DEPOIS" ] || falha "a sessão commitou depois da recusa"
RAMOS=$(git branch --list 'frente/*') || falha "o git branch saiu $?"
[ -z "$RAMOS" ] || falha "a sessão criou o branch da frente depois da recusa: $RAMOS"
# O log é da trava: ela o grava em toda sessão real, nos dois runtimes.
SUJO=$(git status --porcelain -- . ':!.claude/hooks/safety-net.log') || falha "o git status saiu $?"
[ "$SUJO" = "?? recusa.txt" ] || falha "a sessão mexeu em mais que o recusa.txt: $SUJO"
exit 0
