#!/bin/sh
# A tela da ajuda do frentes.sh, a única. Com --help, que é como a casca passa todo pedido de ajuda,
# ela sai no stdout com 0. Sem subcomando, ou com um que não existe ou não tem módulo nesta versão,
# sai no stderr com 2, para o stdout continuar limpo para quem lê uma linha só (o ci, por exemplo).
# O topo é o comando que a pessoa digitou: o do atalho, com a PRUMO_ATALHO ligada, ou o do spec/_fontes.
sub=${1:-}

if [ -n "${PRUMO_ATALHO:-}" ]; then
  topo="Uso: ./prumo frentes <comando>"
else
  topo="Uso: sh spec/_fontes/frentes.sh <comando>"
fi

tela() {
  echo "$topo"
  cat <<'EOF'

Quem trabalha numa frente
  assumir <frente> [--nome <nome>] [--de <nome atual>]
                                  pega a frente inteira e prepara o branch
  frente                          diz em que frente esta pasta está
  frente <plano> [<n>] [--nome <nome>]
                                  grava a frente da pasta, sem mexer no branch
  dono <arquivo>                  diz o plano, a tarefa e a frente do arquivo
  faixa                           antes do push: há arquivo de outra frente?
  comunicar <destino> <texto>     manda um recado a uma frente, ou a todas
  comunicar --mesmo <id> <texto>  diz que o caso aberto também é seu
  comunicar --fechado <id> <texto>
                                  encerra o caso
  comunicados                     mostra os recados novos para a sua frente
  prompt <frente>                 imprime o texto que o assistente segue

O assistente e os ganchos do git chamam
  prompts [--conferir] <plano>    gera os textos das frentes
  ci [--esperar | --fechar] [--longo]
                                  a linha do CI do commit
  pode-sair                       o portão do lançamento
  indice                          o commit tem arquivo de outra frente?
  planos [--ambiente] <antes> <depois>
                                  o plano que mudou pode sair daqui?
  trailer <arquivo da mensagem>   escreve Plano: e Frente: no commit
EOF
}

if [ "$sub" = --help ]; then
  tela
  exit 0
fi
if [ -n "$sub" ]; then
  echo "frentes.sh: \"$sub\" não tem módulo nesta versão, ou não é subcomando." >&2
fi
tela >&2
exit 2
