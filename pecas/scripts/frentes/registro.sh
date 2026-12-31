#!/bin/sh
# Registro da frente da sessão (D4): grava e mostra a frente deste checkout.
# Chamado pela casca frentes.sh, que passa o subcomando ("frente") como primeiro argumento.
#
#   frente <plano> [<n>] [--nome <nome>]   grava e imprime "frente <frente> (plano <plano>)", saída 0; numa
#                                          frente ocupada, imprime "frente <frente> está com <nome>" com a frase
#                                          de assumir, e saída 1
#   frente                                 mostra o registro que vale (plano, frente e dev), saída 0, ou
#                                          "sem frente gravada" e saída 1; de ex-dono, mais as linhas
#                                          "perdida: <frente>" e "com: <nome>", ainda saída 1; de frente
#                                          terminada (sem tarefa aberta e que ninguém assumiu), mais a linha
#                                          "concluida: <frente>", ainda saída 1
#
# O registro é o arquivo `prumo-frente` no caminho de `git rev-parse --git-path prumo-frente`:
# por checkout e por worktree, fora da árvore e fora do git. Quatro chaves, uma por linha:
# `plano:` (caminho a partir da raiz), `frente:`, `vistos:` (as linhas de comunicado que a frente já
# viu, do `comunicados.sh`) e `dev:`. Vale como sem frente gravada o registro de plano que já não está aberto, de frente
# sem tarefa aberta, ou de ex-dono (o `dev:` difere do `dev_<n>` preenchido em `origin/<integracao>`).
#
# Portabilidade (Linux e macOS): POSIX sh e awk, LC_ALL=C, sem `sed -i`, sem `readlink -f`,
# sem `mktemp` sem molde, caminhos físicos (`pwd -P`: no macOS /var é /private/var), e o dono em
# origin lido pela ref local já buscada (`git show`), nunca pela rede.
set -u
LC_ALL=C
export LC_ALL

AQUI=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
SCRIPTS=$(CDPATH= cd -- "$AQUI/.." && pwd -P)
[ -f "$AQUI/comum.sh" ] || {
  echo "registro.sh: falta o comum.sh ao lado dele; atualize o prumo por inteiro." >&2
  exit 2
}
# shellcheck source=comum.sh
. "$AQUI/comum.sh"
VALIDADOR="$SCRIPTS/verificar-plano.sh"
TMP=""
trap '[ -n "$TMP" ] && rm -rf "$TMP"' EXIT
trap 'exit 1' HUP INT TERM

sub=${1:-}
[ $# -gt 0 ] && shift
[ "$sub" = "frente" ] || {
  echo "registro.sh: só atende o subcomando frente." >&2
  exit 2
}

uso() {
  echo "uso: frentes.sh frente [<plano> [<n>]] [--nome <nome>]" >&2
  exit 2
}

TMP=$(mktemp -d "${TMPDIR:-/tmp}/prumo-registro.XXXXXX") || exit 1

# ---- argumentos ----
nome=""
np=0
p1=""
p2=""
while [ $# -gt 0 ]; do
  case $1 in
    --nome)
      [ $# -ge 2 ] || uso
      nome=$2
      shift 2
      ;;
    -*) uso ;;
    *)
      np=$((np + 1))
      case $np in
        1) p1=$1 ;;
        2) p2=$1 ;;
        *) uso ;;
      esac
      shift
      ;;
  esac
done
[ "$np" -eq 0 ] && [ -n "$nome" ] && uso

# A planta do chão: raiz do checkout, caminho do registro e branch de integração.
RAIZ=$(git rev-parse --show-toplevel 2>/dev/null) && RAIZ=$(CDPATH= cd -- "$RAIZ" && pwd -P) || RAIZ=""
if [ -z "$RAIZ" ]; then
  if [ "$np" -eq 0 ]; then
    echo "sem frente gravada"
    exit 1
  fi
  echo "frente: fora de um repositório git." >&2
  exit 2
fi
REG=$(git -C "$RAIZ" rev-parse --git-path prumo-frente 2>/dev/null) || REG=""
case $REG in
  "") echo "frente: não achei o caminho do registro." >&2; exit 2 ;;
  /*) ;;
  *) REG="$RAIZ/$REG" ;;
esac

# `integracao:` do convencoes.md (padrão desenv).
INTEG=$(integracao_de "$RAIZ")

# Argumento do plano, já resolvido contra o diretório de quem chamou (antes do cd).
arg_plano=""
if [ -n "$p1" ]; then
  case $p1 in
    *.md)
      if [ -f "$p1" ]; then
        arg_plano="$(CDPATH= cd -- "$(dirname -- "$p1")" && pwd -P)/$(basename -- "$p1")"
      fi
      ;;
  esac
fi
cd "$RAIZ" || exit 1

# Acha o plano por nome (docs/plans/<nome>.md ou spec/features/<nome>.md) ou por caminho.
# Define PLANO_ABS, PLANO_REL (a partir da raiz) e PLANO (o nome sem .md).
achar_plano() {
  PLANO_ABS=""
  if [ -n "$arg_plano" ]; then
    PLANO_ABS=$arg_plano
  else
    nm=${1%.md}
    for d in docs/plans spec/features; do
      if [ -f "$RAIZ/$d/$nm.md" ]; then
        PLANO_ABS="$RAIZ/$d/$nm.md"
        break
      fi
    done
  fi
  [ -n "$PLANO_ABS" ] || return 1
  case $PLANO_ABS in
    "$RAIZ"/*) PLANO_REL=${PLANO_ABS#"$RAIZ"/} ;;
    *) PLANO_REL=$PLANO_ABS ;;
  esac
  PLANO=$(basename -- "$PLANO_ABS")
  PLANO=${PLANO%.md}
  return 0
}

# O que o validador entrega (item 5): devs, aberto e as tarefas. Escreve no arquivo dado.
dados_de() {
  sh "$VALIDADOR" --dados "$1" > "$2" 2>/dev/null
}

# O dono da frente n em origin/<integracao>, pela ref local já buscada (sem fetch). Vazio quando
# não há origin, plano lá, ou dev_<n> preenchido. Com o plano no ambiente à parte, vale o que o
# servidor do ambiente tem (sem rede: plano_servidor).
dono_em_origem() {
  rel=$1
  n=$2
  if plano_a_parte "$rel"; then
    plano_servidor "$rel" > "$TMP/origem.md" || return 0
  else
    git -C "$RAIZ" rev-parse -q --verify "refs/remotes/origin/$INTEG^{commit}" > /dev/null 2>&1 || return 0
    git -C "$RAIZ" show "refs/remotes/origin/$INTEG:$rel" > "$TMP/origem.md" 2> /dev/null || return 0
  fi
  dados_de "$TMP/origem.md" "$TMP/origem.d" || return 0
  d=$(awk -F'\t' -v n="$n" '$1 == "dev" && $2 == n { print $3; exit }' "$TMP/origem.d")
  [ "$d" = "-" ] && d=""
  printf '%s' "$d"
}

# Lê as quatro chaves do registro nas variáveis R_*.
ler_registro() {
  R_PLANO=""
  R_FRENTE=""
  R_VISTOS=""
  R_DEV=""
  [ -f "$REG" ] || return 1
  R_PLANO=$(sed -n 's/^plano:[ ]*//p' "$REG" | head -1)
  R_FRENTE=$(sed -n 's/^frente:[ ]*//p' "$REG" | head -1)
  R_VISTOS=$(sed -n 's/^vistos:[ ]*//p' "$REG" | head -1)
  R_DEV=$(sed -n 's/^dev:[ ]*//p' "$REG" | head -1)
  { [ -n "$R_PLANO" ] && [ -n "$R_FRENTE" ]; } || return 1
  return 0
}

# Frente perdida e quem está com ela, quando o registro lido é de ex-dono (C2); a frente terminada, sem tarefa aberta e
# que ninguém assumiu, vai a CONCLUIDA. Vazios nos outros motivos.
EX_PERDIDA=""
EX_COM=""
CONCLUIDA=""
# O registro lido vale (item 3 de ## Contratos)? 0 quando sim.
registro_vale() {
  [ -f "$RAIZ/$R_PLANO" ] || return 1
  dados_de "$RAIZ/$R_PLANO" "$TMP/reg.d" || return 1
  [ "$(awk -F'\t' '$1 == "aberto" { print $2 }' "$TMP/reg.d")" = "sim" ] || return 1
  rp=$(basename -- "$R_PLANO")
  rp=${rp%.md}
  rdevs=$(awk -F'\t' '$1 == "devs" { print $2 }' "$TMP/reg.d")
  if [ "${rdevs:-1}" -ge 2 ] 2> /dev/null; then
    [ "${R_FRENTE%.*}" = "$rp" ] && [ "$R_FRENTE" != "${R_FRENTE%.*}" ] || return 1
    rn=${R_FRENTE##*.}
    case $rn in "" | *[!0-9]*) return 1 ;; esac
  else
    [ "$R_FRENTE" = "$rp" ] || return 1
    rn=""
  fi
  # Ex-dono: o dev: gravado difere do dev_<n> de origin/<integracao>.
  if [ -n "$rn" ] && [ "$rn" -ge 1 ]; then
    od=$(dono_em_origem "$R_PLANO" "$rn")
    if [ -n "$od" ] && [ "$od" != "$R_DEV" ]; then
      EX_PERDIDA=$R_FRENTE
      EX_COM=$od
      return 1
    fi
  fi
  # Tarefa aberta da frente: o status mora no título da tarefa no plano, não no --dados.
  status_de "$RAIZ/$R_PLANO" > "$TMP/status.tsv"
  abertas=$(awk -F'\t' -v n="$rn" '
    NR == FNR { st[$1] = $2; next }
    $1 == "tarefa" && (n == "" || $5 == n) && st[$2] != "concluida" { c++ }
    END { print c + 0 }' "$TMP/status.tsv" "$TMP/reg.d")
  if [ "$abertas" -eq 0 ]; then
    CONCLUIDA=$R_FRENTE
    return 1
  fi
  return 0
}

# ---- frente sem argumento: mostra o registro que vale ----
if [ "$np" -eq 0 ]; then
  if ler_registro && registro_vale; then
    printf 'plano: %s\nfrente: %s\ndev: %s\n' "$R_PLANO" "$R_FRENTE" "$R_DEV"
    exit 0
  fi
  echo "sem frente gravada"
  if [ -n "$EX_COM" ]; then
    printf 'perdida: %s\ncom: %s\n' "$EX_PERDIDA" "$EX_COM"
  elif [ -n "$CONCLUIDA" ]; then
    printf 'concluida: %s\n' "$CONCLUIDA"
  fi
  exit 1
fi

# ---- frente <plano> [<n>]: grava ----
achar_plano "$p1" || {
  echo "frente: plano não encontrado: $p1" >&2
  exit 2
}
dados_de "$PLANO_ABS" "$TMP/plano.d" || {
  echo "frente: $PLANO_REL não tem bloco plano legível (rode o validador)." >&2
  exit 2
}
devs=$(awk -F'\t' '$1 == "devs" { print $2 }' "$TMP/plano.d")
case $devs in "" | *[!0-9]*) devs=1 ;; esac

if [ "$devs" -ge 2 ]; then
  if [ -z "$p2" ]; then
    echo "frente: o plano $PLANO tem devs $devs: diga a frente, de 0 a $devs." >&2
    exit 2
  fi
  case $p2 in "" | *[!0-9]*)
    echo "frente: <n> deve ser um número de 0 a $devs, e veio $p2." >&2
    exit 2
    ;;
  esac
  if [ "$p2" -gt "$devs" ]; then
    echo "frente: <n> fora do intervalo: 0 a $devs, e veio $p2." >&2
    exit 2
  fi
  n=$((p2 + 0))
  FRENTE="$PLANO.$n"
else
  if [ -n "$p2" ]; then
    echo "frente: o plano $PLANO tem devs 1: a frente é o próprio plano, sem número." >&2
    exit 2
  fi
  n=""
  FRENTE=$PLANO
fi

[ -n "$nome" ] || nome=$(git -C "$RAIZ" config user.name 2> /dev/null || true)

# Frente ocupada em origin: outro nome no dev_<n> de origin/<integracao>.
if [ -n "$n" ] && [ "$n" -ge 1 ]; then
  od=$(dono_em_origem "$PLANO_REL" "$n")
  if [ -n "$od" ] && [ "$od" != "$nome" ]; then
    echo "frente $FRENTE está com $od. Se a frente inteira passou para você: frentes.sh assumir $FRENTE --de \"$od\"."
    exit 1
  fi
fi

# O que a frente já viu sobrevive a regravar a mesma frente; outra frente começa sem nada visto,
# para o primeiro `comunicados` mostrar tudo o que está aberto para ela.
vistos=""
if ler_registro && [ "$R_PLANO" = "$PLANO_REL" ] && [ "$R_FRENTE" = "$FRENTE" ]; then
  vistos=$R_VISTOS
fi

printf 'plano: %s\nfrente: %s\nvistos:%s\ndev: %s\n' "$PLANO_REL" "$FRENTE" "${vistos:+ $vistos}" "$nome" > "$REG.novo.$$" || exit 1
mv -f "$REG.novo.$$" "$REG" || exit 1
echo "frente $FRENTE (plano $PLANO)"
exit 0
