#!/bin/sh
# Uso do frentes.sh: o que sai quando o subcomando não tem módulo nesta versão, ou não existe.
# Recebe o subcomando como primeiro argumento. Imprime o uso no stderr e sai 2, para o stdout
# continuar limpo para quem lê uma linha só (o ci, por exemplo).
sub=${1:-}
if [ -n "$sub" ]; then
  echo "frentes.sh: \"$sub\" não tem módulo nesta versão, ou não é subcomando." >&2
fi
cat >&2 <<'EOF'
uso: frentes.sh <subcomando> [argumentos]
  frente <plano> [<n>] [--nome <nome>]        grava a frente desta pasta; sem argumento, mostra a que vale
  comunicar <destino> <texto>                 grava um comunicado no arquivo vivo da frente
  comunicar --mesmo <id> <texto>              grava "mesmo caso" num caso aberto
  comunicar --fechado <id> <texto>            grava "fechado" num caso aberto
  comunicados                                 imprime os casos novos endereçados a esta frente
  ci [--esperar | --fechar]                   linha do CI do commit
  faixa                                       arquivos do que vai ao push que são de outra frente
  planos [--ambiente] <antes> <depois>        confere os planos que mudaram: erro novo em execução não sai
  pode-sair                                   o portão do lançamento
  prompts [--conferir] <plano>; prompt <alvo>
  assumir <alvo> [--nome <nome>] [--de <nome atual>]
  dono <arquivo>                              de qual plano e frente é o arquivo
  indice                                      confere o índice do git contra a frente gravada
  trailer <arquivo da mensagem>               grava Plano: e Frente: no rodapé do commit
EOF
exit 2
