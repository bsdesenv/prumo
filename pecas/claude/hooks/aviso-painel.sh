#!/usr/bin/env sh
# aviso-painel: o Claude Code o chama ao entregar uma tarefa a um agente e no fim de cada resposta. Com o painel
# ligado, solta a cópia que o redesenha, passa a ela o que recebeu e volta sem esperar. Não imprime e sai 0 sempre.
# As saídas vão fechadas, para o assistente não ficar esperando pela cópia. O projeto é o em que a conversa abriu;
# a pasta de trabalho do acontecimento vai no que recebeu, e a cópia a lê de lá.

cd "${CLAUDE_PROJECT_DIR:-.}" 2>/dev/null || exit 0
comum=$(git rev-parse --git-common-dir </dev/null 2>/dev/null) || exit 0
case $comum in
  /*) ;;
  *) comum=$PWD/$comum ;;
esac
[ -f "$comum/prumo/painel/codigo/__main__.py" ] && command -v python3 >/dev/null 2>&1 || exit 0
# o sh tira a entrada de quem roda ao fundo: ela vai pelo descritor 3
exec 3<&0
python3 -I "$comum/prumo/painel/codigo" assistente <&3 >/dev/null 2>&1 &
exit 0
