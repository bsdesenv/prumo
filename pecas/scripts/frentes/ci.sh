#!/bin/sh
# O resultado do CI do último commit da frente (D7, D16, D22, itens 4 e 11 de ## Contratos).
# Chamado pela casca frentes.sh, que passa o subcomando ("ci") como primeiro argumento.
#
#   ci                 uma leitura, uma linha, sem espera
#   ci --esperar       com duas ou mais frentes abertas, repete a leitura a cada PRUMO_CI_INTERVALO
#                      até o teto PRUMO_CI_TETO e sai 4 no teto com o CI pendente; com uma frente
#                      age como o `ci` simples (`ci: pendente (sem espera)`, sem esperar e sem
#                      conferir o envio, AC-929)
#   ci --fechar        espera como o --esperar, também com uma frente (D16 c)
#   --longo            com --esperar ou --fechar: teto de 6600 s (110 leituras, 1h50: antes do máximo de 2 horas da ferramenta), não 540; PRUMO_CI_TETO vence
#
# A fonte do resultado, pela ordem: a linha `ci:` do spec/convencoes.md (`-` é sem CI; um comando
# sai 0 em verde, 3 em pendente e outro código em vermelho); sem a linha e sem .github/workflows/,
# `sem CI`; senão o `gh run list --commit <sha de 40 hexadecimais> --json status,conclusion`, todos
# os runs do commit: `success`, `skipped` e `neutral` são sucesso, qualquer outra conclusão é
# vermelho (mesmo com outro run rodando), run que não terminou é pendente, nenhum run é `sem run`.
#
# A linha, em stdout, e o código de saída:
#   ci: verde (<sha curto>)              0      ci: vermelho (<sha curto>)         1
#   ci: pendente (sem espera)            0      ci: pendente (<sha curto>)         4, no teto
#   ci: sem CI                           0      ci: sem run (<sha curto>)          0
#   ci: sem gh (pulado)                  0      ci: não enviado (<sha curto>)      1
#   ci: sem conferência (<1ª linha>)     0
# `sem gh` é o gh ausente ou o `gh run list` que sai com código diferente de 0 e mensagem de login
# (sem `gh auth status`, que sai 1 se qualquer host tiver problema). Outra falha do `gh run list`
# (rede, limite, repositório sem acesso, resposta ilegível) é `sem conferência`, que no --esperar e
# no --fechar conta como pendente e tenta de novo no ciclo seguinte, e no teto sai 0 (não 4).
#
# O --fechar e o --esperar (duas ou mais frentes) leem `git rev-parse HEAD` depois de
# `git fetch origin <integracao>` (a branch da linha `integracao:`, como o faixa.sh): HEAD fora da
# `origin/<integracao>` é `não enviado`, saída 1. HEAD enviado sem run espera até 3 ciclos do
# intervalo e dá `sem run`, saída 0 (o teto, se vier antes, também dá `sem run`: não é pendente).
# `sem CI` e `sem gh` valem antes do envio: não há o que ler.
#
# O tempo conta em ciclos, não no relógio: cada `sleep $PRUMO_CI_INTERVALO` soma o intervalo ao que
# já se esperou, e a leitura que fecha o teto é a última: são TETO / INTERVALO leituras e uma espera a
# menos (o teste, com um `sleep` falso no PATH, prova o número sem esperar). Padrão 60 e 540 segundos
# (9 leituras, 9 minutos, abaixo dos 10 do Bash do Claude Code). Com --longo, o teto padrão é 6600
# (6600 s, 110 leituras: antes do máximo de 2 horas da ferramenta), na chamada que a etapa e o condutor põem em segundo plano.
#
# Portabilidade (Linux e macOS): POSIX sh e awk, LC_ALL=C, sem `jq` (o JSON do gh se lê em awk, run
# a run, sem depender da ordem das chaves nem de quebra de linha), `command -v` para achar o gh,
# `sleep` de segundos inteiros, `mktemp -d` com molde (do indice.sh) e a rede só no `git fetch` e no gh
# (sem prompt: GIT_TERMINAL_PROMPT=0, GH_PROMPT_DISABLED=1).
set -u
LC_ALL=C
export LC_ALL
AQUI=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
PRUMO_INDICE_BIBLIOTECA=1
export PRUMO_INDICE_BIBLIOTECA
# shellcheck source=indice.sh
. "$AQUI/indice.sh"

sub=${1:-}
[ $# -gt 0 ] && shift
[ "$sub" = "ci" ] || {
  echo "ci.sh: só atende o subcomando ci." >&2
  exit 2
}
modo=simples
longo=nao
for a in "$@"; do
  case $a in
    --esperar | --fechar)
      [ "$modo" = simples ] || {
        echo "uso: frentes.sh ci [--esperar | --fechar] [--longo]" >&2
        exit 2
      }
      modo=${a#--}
      ;;
    --longo) longo=sim ;;
    *)
      echo "uso: frentes.sh ci [--esperar | --fechar] [--longo]" >&2
      exit 2
      ;;
  esac
done
[ "$longo" = nao ] || [ "$modo" != simples ] || {
  echo "ci: --longo vale com --esperar ou --fechar." >&2
  exit 2
}

INTERVALO=${PRUMO_CI_INTERVALO:-60}
TETO_PADRAO=540
[ "$longo" = sim ] && TETO_PADRAO=6600
TETO=${PRUMO_CI_TETO:-$TETO_PADRAO}
case $INTERVALO in "" | *[!0-9]* | 0)
  echo "ci: PRUMO_CI_INTERVALO deve ser um inteiro de 1 em diante (veio $INTERVALO)." >&2
  exit 2
  ;;
esac
case $TETO in "" | *[!0-9]*)
  echo "ci: PRUMO_CI_TETO deve ser um inteiro (veio $TETO)." >&2
  exit 2
  ;;
esac

# Fora de um repositório git não há commit a conferir.
git rev-parse --show-toplevel > /dev/null 2>&1 || {
  echo "ci: sem conferência (fora de um repositório git)"
  exit 0
}
preparar

# imprime a linha final e sai com o código.
final() {
  printf '%s\n' "$1"
  exit "$2"
}

# A linha `ci:` do convencoes.md: o texto depois de `ci:`, sem espaço nas pontas; vazio sem a linha.
CONV="$RAIZ/spec/convencoes.md"
LINHA_CI=""
if [ -f "$CONV" ]; then
  LINHA_CI=$(awk '/^ci:/ { sub(/^ci:[ \t]*/, ""); sub(/[ \t\r]+$/, ""); print; exit }' "$CONV")
fi

# A fonte: sem CI (e sai), comando ou gh.
FONTE=gh
if [ "$LINHA_CI" = "-" ]; then
  final "ci: sem CI" 0
elif [ -n "$LINHA_CI" ]; then
  FONTE=comando
elif [ ! -d "$RAIZ/.github/workflows" ]; then
  final "ci: sem CI" 0
fi

if [ "$FONTE" = gh ]; then
  command -v gh > /dev/null 2>&1 || final "ci: sem gh (pulado)" 0
fi

HEAD_SHA=$(git -C "$RAIZ" rev-parse -q --verify 'HEAD^{commit}' 2> /dev/null) || {
  echo "ci: sem conferência (repositório sem commit)"
  exit 0
}
CURTO=$(git -C "$RAIZ" rev-parse --short "$HEAD_SHA" 2> /dev/null) || CURTO=$HEAD_SHA

# Espera (ciclos de leitura) só com --fechar, ou com --esperar e duas ou mais frentes abertas.
# O ler_donos pode sair com erro (plano ilegível): dentro de $( ), o erro só zera a contagem.
espera=nao
case $modo in
  fechar) espera=sim ;;
  esperar)
    nfr=$(
      ler_donos > /dev/null 2>&1
      printf '%s' "$NFR"
    )
    case $nfr in "" | *[!0-9]*) nfr=0 ;; esac
    [ "$nfr" -ge 2 ] && espera=sim
    ;;
esac

# Com espera: o HEAD tem de estar na origin/<integracao>, depois do fetch (como o faixa.sh).
if [ "$espera" = sim ]; then
  GIT_TERMINAL_PROMPT=0 git -C "$RAIZ" fetch -q origin "$INTEG" > /dev/null 2>&1 < /dev/null || true
  REF="refs/remotes/origin/$INTEG"
  if git -C "$RAIZ" rev-parse -q --verify "$REF^{commit}" > /dev/null 2>&1 \
    && git -C "$RAIZ" merge-base --is-ancestor "$HEAD_SHA" "$REF" > /dev/null 2>&1; then
    :
  else
    final "ci: não enviado ($CURTO)" 1
  fi
fi

# O JSON do gh (um arquivo) em "<runs> <vermelhos> <pendentes>", ou "ilegivel". Cada run é um objeto
# `{...}` sem objeto dentro; `status` e `conclusion` se acham pelo nome da chave, em qualquer ordem,
# com ou sem espaço e quebra de linha. `completed` com conclusão fora de success, skipped e neutral é
# vermelho; o que não terminou é pendente.
interpretar() {
  tr '\n\r\t' '   ' < "$1" | awk '
    function campo(obj, nome,    re, s) {
      re = "\"" nome "\"[ ]*:[ ]*(\"[^\"]*\"|null)"
      if (!match(obj, re)) return "-"
      s = substr(obj, RSTART, RLENGTH)
      sub(/^[^:]*:[ ]*/, "", s)
      gsub(/"/, "", s)
      return s
    }
    { tudo = tudo $0 }
    END {
      if (tudo !~ /^[ ]*\[/ || tudo !~ /\][ ]*$/) { print "ilegivel"; exit }
      n = split(tudo, o, "}")
      for (i = 1; i <= n; i++) {
        if (o[i] !~ /"status"/ && o[i] !~ /"conclusion"/) continue
        runs++
        st = campo(o[i], "status")
        co = campo(o[i], "conclusion")
        if (st == "completed") {
          if (co != "success" && co != "skipped" && co != "neutral") verm++
        } else pend++
      }
      print runs + 0, verm + 0, pend + 0
    }'
}

# A primeira linha não vazia de um arquivo, sem espaço nas pontas.
primeira_linha() {
  awk 'NF { sub(/^[ \t]+/, ""); sub(/[ \t\r]+$/, ""); print; exit }' "$1"
}

# Uma leitura: R (verde, vermelho, pendente, semrun, semgh, semconf) e ERRO (a primeira linha do erro).
R=""
ERRO=""
ler() {
  ERRO=""
  if [ "$FONTE" = comando ]; then
    (cd "$RAIZ" && sh -c "$LINHA_CI") > /dev/null 2>&1 < /dev/null
    case $? in
      0) R=verde ;;
      3) R=pendente ;;
      *) R=vermelho ;;
    esac
    return 0
  fi
  GH_PROMPT_DISABLED=1 gh run list --commit "$HEAD_SHA" --json status,conclusion \
    > "$TMP/gh.out" 2> "$TMP/gh.err" < /dev/null
  cod=$?
  if [ "$cod" -ne 0 ]; then
    if grep -Eiq 'gh auth login|not logged in|not logged into|GH_TOKEN' "$TMP/gh.err"; then
      R=semgh
      return 0
    fi
    ERRO=$(primeira_linha "$TMP/gh.err")
    [ -n "$ERRO" ] || ERRO="gh run list saiu com código $cod"
    R=semconf
    return 0
  fi
  cont=$(interpretar "$TMP/gh.out")
  if [ "$cont" = "ilegivel" ]; then
    ERRO="resposta do gh run list ilegível"
    R=semconf
    return 0
  fi
  set -- $cont
  if [ "$1" -eq 0 ]; then
    R=semrun
  elif [ "$2" -gt 0 ]; then
    R=vermelho
  elif [ "$3" -gt 0 ]; then
    R=pendente
  else
    R=verde
  fi
}

# A linha de um resultado que não pede mais leitura (ou o do teto), e o código.
fim_de() {
  case $1 in
    verde) final "ci: verde ($CURTO)" 0 ;;
    vermelho) final "ci: vermelho ($CURTO)" 1 ;;
    semgh) final "ci: sem gh (pulado)" 0 ;;
    semrun) final "ci: sem run ($CURTO)" 0 ;;
    semconf) final "ci: sem conferência ($ERRO)" 0 ;;
  esac
}

# Sem espera: uma leitura. O pendente diz que não esperou.
if [ "$espera" = nao ]; then
  ler
  [ "$R" = pendente ] && final "ci: pendente (sem espera)" 0
  fim_de "$R"
fi

gasto=0
semrun=0
while :; do
  ler
  case $R in
    verde | vermelho | semgh) fim_de "$R" ;;
    semrun)
      semrun=$((semrun + 1))
      [ "$semrun" -gt 3 ] && fim_de semrun
      ;;
  esac
  [ "$R" = semrun ] || semrun=0
  if [ $((gasto + INTERVALO)) -ge "$TETO" ]; then
    # O teto da chamada: o pendente de run é 4; o sem conferência e o sem run saem 0.
    [ "$R" = pendente ] && final "ci: pendente ($CURTO)" 4
    fim_de "$R"
  fi
  sleep "$INTERVALO"
  gasto=$((gasto + INTERVALO))
done
