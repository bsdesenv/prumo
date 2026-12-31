#!/bin/sh
# A faixa não enviada (D13, AC-924): os commits que ainda não subiram, contra a frente da sessão, e a porta do envio
# do portão dos planos (D3, C3). Chamado pela casca frentes.sh, que passa o subcomando ("faixa") como primeiro
# argumento.
#
#   faixa   primeiro, o portão dos planos (planos.sh, sem rede): o que o envio leva, de <merge-base com a integração
#           que já está no computador> até HEAD, não pode trazer plano em execução com erro novo. Sem base comum com a
#           integração, não confere nada. Depois, busca a integração (`git fetch` da branch da linha `integracao:` do
#           convencoes.md, ou `desenv` sem a linha; nunca `@{u}` nem a branch local) e confere os arquivos dos commits
#           de `HEAD --not origin/<integracao>` com a regra e as mensagens do `indice` (indice.sh, que este módulo
#           carrega). Sai 0 em silêncio quando nenhum arquivo é de outra frente aberta, e 1 com uma linha por arquivo.
#
# Quem está numa frente numerada busca a integração antes de ler a própria frente, porque é da ref buscada que sai
# quem é o dono dela; a busca é uma só por execução. Com um dev só (uma frente em execução, ou nenhuma gravada) sai 0
# em silêncio antes da busca: não há outra frente a conferir e nem se pede a ref. Com duas ou mais, a ref
# `origin/<integracao>` que não existe depois da busca sai 1 com `escreva integracao: no convencoes.md`. O commit que o
# `--no-verify` deixou passar no pre-commit é pego aqui. Commit de merge não traz arquivo próprio: o `git log` o mostra
# sem diff, e o que ele integrou entra pelos commits da faixa.
#
# Com o plano no ambiente à parte, quem está numa frente de um plano repartido busca antes o que o servidor dele tem,
# sem mexer na pasta, e lê os donos de lá; sem resposta, avisa e segue; com o plano dela ausente ou quebrado lá, sai 1
# e diz que não conferiu, com o caminho do plano para o verificar-plano.sh.
#
# Quem terminou a frente (`concluida:`, sem tarefa aberta) continua dona dela no envio, porque o servidor ainda a vê
# aberta até a marca chegar lá.
#
# Portabilidade (Linux e macOS): POSIX sh e awk, LC_ALL=C, sem `mktemp` sem molde, caminhos físicos, nomes lidos com
# `-z`, e a rede só no `git fetch` (sem prompt: GIT_TERMINAL_PROMPT=0).
set -u
AQUI=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
PRUMO_INDICE_BIBLIOTECA=1
export PRUMO_INDICE_BIBLIOTECA
# shellcheck source=indice.sh
. "$AQUI/indice.sh"

sub=${1:-}
[ $# -gt 0 ] && shift
[ "$sub" = "faixa" ] || {
  echo "faixa.sh: só atende o subcomando faixa." >&2
  exit 2
}
[ $# -eq 0 ] || {
  echo "uso: frentes.sh faixa" >&2
  exit 2
}

BUSCADA=0

# O `git fetch` da integração, uma só vez por execução: a frente numerada o pede antes de ler a própria frente.
buscar_integracao() {
  [ "$BUSCADA" -eq 0 ] || return 0
  BUSCADA=1
  GIT_TERMINAL_PROMPT=0 git -C "$RAIZ" fetch -q origin "$INTEG" > /dev/null 2>&1 < /dev/null || true
}

preparar

# A porta do envio: o que sai daqui, contra a base comum com a integração que já está no computador. Sem rede. Sem
# base comum, não confere nada.
antes=$(git -C "$RAIZ" merge-base "refs/remotes/origin/$INTEG" HEAD 2> /dev/null) || antes=""
if [ -n "$antes" ]; then
  portao_dos_planos "$antes" HEAD || exit 1
fi

# Com o plano à parte e esta pasta numa frente de um plano repartido, o dono se confere no que o servidor do ambiente
# tem. Só se busca: nada é escrito na pasta no momento do push.
reg=$(git -C "$RAIZ" rev-parse --git-path prumo-frente 2> /dev/null) || reg=""
if [ -f "$reg" ] && grep -q '^frente:.*\.[0-9][0-9]*$' "$reg"; then
  buscar_integracao
  caminho=$(sed -n 's/^plano:[ ]*//p' "$reg")
  if plano_a_parte "$caminho"; then
    amb receber --so-busca > "$TMP/amb.log" 2>&1 ||
      echo "não conferi o servidor do ambiente; vale o que este computador já tinha recebido dele." >&2
    if ref=$(ref_servidor); then
      planos_servidor "$TMP/servidor" "$ref" || exit 1
    fi
  fi
fi

ler_donos
frente_da_sessao
# No envio, a frente que esta pasta terminou continua dela: com o plano à parte, o servidor ainda a vê aberta
# até a marca chegar lá.
[ -n "$ATUAL" ] || ATUAL=$CONCLUIDA
# O plano desta frente que o servidor não tem, ou que o validador deixa fora dos donos ou com erro (a quinta coluna),
# não diz de quem é cada arquivo: calar seria dizer que conferiu. Lê o donos.bruto, como o validador o imprimiu; o nome
# sai da coluna da frente (a do plano diz `compartilhado` no arquivo dos dois).
if [ -d "$TMP/servidor" ] && [ -n "$ATUAL" ] &&
  ! awk -F '\t' -v p="${ATUAL%.*}" '
    { f = $4; sub(/\.[0-9]*$/, "", f) }
    f == p { if ($5 == "erro") ruim = 1; else bom = 1 }
    END { exit (bom && !ruim ? 0 : 1) }' "$TMP/donos.bruto"; then
  echo "faixa: não conferi: o plano ${ATUAL%.*}, como está no servidor do ambiente, não diz de quem é cada arquivo: falta lá, está quebrado ou briga com outro plano aberto. Rode npx @bsdesenv/prumo ambiente receber; sh spec/_fontes/verificar-plano.sh $caminho diz a causa. Acerte o plano, salve, envie e repita a faixa." >&2
  exit 1
fi
[ -s "$TMP/donos" ] || exit 0
so_a_propria && exit 0

buscar_integracao
REF="refs/remotes/origin/$INTEG"
git -C "$RAIZ" rev-parse -q --verify "$REF^{commit}" > /dev/null 2>&1 || {
  echo "escreva integracao: no convencoes.md" >&2
  exit 1
}

git -C "$RAIZ" log --format= --name-only --no-renames --diff-filter=ACMRD -z HEAD --not "$REF" 2> /dev/null \
  | tr '\0' '\n' | sort -u > "$TMP/lista"
conferir "$TMP/lista" commit || exit 1
exit 0
