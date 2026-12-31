#!/bin/sh
# Comunicados entre frentes (D5): grava e lê, no arquivo vivo, com id e com o commit da base.
# Chamado pela casca frentes.sh, que passa o subcomando como primeiro argumento.
#
#   comunicar <destino> <texto>        grava a entrada, imprime o id, saída 0
#   comunicar --mesmo <id> <texto>     grava "mesmo caso" num caso que já existe
#   comunicar --fechado <id> <texto>   grava "fechado" num caso que já existe
#   comunicados                        mostra dos casos o que esta frente ainda não viu
#
# Saídas do comunicar: 1 sem frente gravada (de ex-dono, a frase `sem frente gravada: a frente <frente> está
# com <nome>`, como o comunicados) e sem a ref origin/<integracao> (então escreva
# `integracao:` no convencoes.md), 2 para destino que não é frente aberta nem `todas`, id que não
# existe e uso errado. Nada é gravado em nenhum dos erros.
#
# A entrada nasce sob `## Comunicados` do arquivo vivo da frente da sessão (sob a `### Frente <n>`
# dela, com devs 2 ou mais). O id é `C-<ddmmaa>-<hhmm>-<frente>`, com o relógio da máquina, e o
# sufixo b, c, ... quando a mesma frente comunica de novo no mesmo minuto. Nas três formas o texto
# começa por `@<sha curto da base>`: `git merge-base HEAD origin/<integracao>`, depois do
# `git fetch origin <integracao>`.
#
# Com o plano no ambiente à parte, o `comunicados` recebe antes e o `comunicar` só busca (`receber --so-busca`); o que
# é das duas pessoas se lê do que o servidor tem (a ref), e não do arquivo da pasta. O `comunicar` põe a linha numa
# cópia do plano do servidor e a leva na hora pelo `ambiente enviar --so`, tenha a pessoa o que tiver por salvar ou por
# enviar; a saída padrão segue sendo só o id. O alvo, o caso e o id olham a cópia somada ao plano da pasta. Não leva
# quando a seção `## Comunicados` daqui tem linha que não veio do servidor, porque as duas entrariam no mesmo lugar,
# nem quando o comando não envia: então grava no plano daqui, como no plano junto, sai 0 e diz por que não foi e como
# levar. Sem servidor ligado, grava aqui sem dizer nada. O `comunicados` sem o servidor diz que não o conferiu.
#
# O `vistos:` do registro guarda a chave de cada linha que esta frente já viu (recado, "mesmo caso"
# e "fechado" que ela mostrou ou gravou): os dois números do `cksum` da linha do arquivo (sem espaço
# nem CR no fim, tabulação como espaço), unidos por ponto. Novo é o que não está lá, qualquer que
# seja a hora do id: o recado escrito antes da última leitura e recebido depois dela aparece.
# O `comunicados` mostra os casos abertos para esta frente ou para `todas` e, dos que ela escreveu,
# só os que têm "mesmo caso" novo. Caso fechado mostra só o `fechado`, uma vez, a quem já viu o
# recado; quem nunca o viu não vê nada. Quando só a resposta é nova ("mesmo caso" ou `fechado`), o
# recado sai antes, como contexto.
#
# `PRUMO_AGORA` (ddmmaa-hhmm) troca o relógio, para o teste fixar o minuto.
#
# Portabilidade (Linux e macOS): POSIX sh e awk, LC_ALL=C, `date +%d%m%y-%H%M` (a única chamada ao
# relógio), `cksum` (POSIX), sem `sed -i`, sem intervalo `{n}` em expressão regular, `mktemp -d` com molde e a pasta
# temporária só lida pelo próprio script. A reescrita do plano passa por arquivo temporário.
set -u
LC_ALL=C
export LC_ALL

AQUI=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
SCRIPTS=$(CDPATH= cd -- "$AQUI/.." && pwd -P)
[ -f "$AQUI/comum.sh" ] || {
  echo "comunicados.sh: falta o comum.sh ao lado dele; atualize o prumo por inteiro." >&2
  exit 2
}
# shellcheck source=comum.sh
. "$AQUI/comum.sh"
VALIDADOR="$SCRIPTS/verificar-plano.sh"
CASCA="$SCRIPTS/frentes.sh"
TMP=""
trap '[ -n "$TMP" ] && rm -rf "$TMP"' EXIT
trap 'exit 1' HUP TERM
# No Ctrl+C, o que o `prumo ambiente` já disse (que foi enviado, por exemplo) sai antes. O 3 é o stderr de fora: o
# trap roda com a saída ainda desviada para o amb.log.
exec 3>&2
trap 'cat "$TMP/amb.log" >&3 2> /dev/null; exit 1' INT

sub=${1:-}
[ $# -gt 0 ] && shift
case $sub in
  comunicar | comunicados) ;;
  *)
    echo "comunicados.sh: só atende os subcomandos comunicar e comunicados." >&2
    exit 2
    ;;
esac

uso() {
  cat >&2 << 'EOF'
uso: frentes.sh comunicar <destino> <texto>
     frentes.sh comunicar --mesmo <id> <texto>
     frentes.sh comunicar --fechado <id> <texto>
     frentes.sh comunicados
EOF
  exit 2
}

# ---- argumentos ----
modo=entrada
alvo=""
texto=""
if [ "$sub" = "comunicar" ]; then
  case ${1:-} in
    --mesmo)
      modo=mesmo
      shift
      ;;
    --fechado)
      modo=fechado
      shift
      ;;
  esac
  [ $# -ge 2 ] || uso
  alvo=$1
  shift
  texto=$(printf '%s' "$*" | tr '\n\r\t' '   ' | sed 's/^ *//; s/ *$//')
  [ -n "$alvo" ] && [ -n "$texto" ] || uso
else
  [ $# -eq 0 ] || uso
fi

RAIZ=$(git rev-parse --show-toplevel 2> /dev/null) && RAIZ=$(CDPATH= cd -- "$RAIZ" && pwd -P) || RAIZ=""
if [ -z "$RAIZ" ]; then
  echo "sem frente gravada" >&2
  exit 1
fi
cd "$RAIZ" || exit 1
TMP=$(mktemp -d "${TMPDIR:-/tmp}/prumo-comunicados.XXXXXX") || exit 1

# O relógio: ddmmaa-hhmm.
AGORA=${PRUMO_AGORA:-$(date +%d%m%y-%H%M)}
case $AGORA in
  [0-9][0-9][0-9][0-9][0-9][0-9]-[0-9][0-9][0-9][0-9]) ;;
  *)
    echo "comunicados: PRUMO_AGORA deve ser ddmmaa-hhmm, e veio $AGORA." >&2
    exit 2
    ;;
esac
DATA="$(printf '%s' "$AGORA" | cut -c1-2)/$(printf '%s' "$AGORA" | cut -c3-4)/20$(printf '%s' "$AGORA" | cut -c5-6)"

# A branch de integração: `integracao:` do convencoes.md (padrão desenv).
INTEG=$(integracao_de "$RAIZ")

# Plano no ambiente à parte: o que os outros gravaram chega pelo receber. No comunicar ele só busca, para um conflito
# na pasta não segurar o recado, e é calado: se não der, o envio diz o motivo. Saída 3: o servidor foi consultado, só a
# pasta não recebeu.
receber() {
  amb receber "$@" > "$TMP/amb.log" 2>&1
}
SEM_CONFERIR=""
if plano_a_parte docs/plans/_.md || plano_a_parte spec/features/_.md; then
  if [ "$sub" = "comunicar" ]; then
    receber --so-busca
  else
    receber
    cod=$?
    if [ "$cod" -ne 0 ]; then
      cat "$TMP/amb.log" >&2
      [ "$cod" -eq 3 ] || {
        SEM_CONFERIR=1
        echo "comunicados: não consegui receber do servidor do ambiente; mostro o que há aqui." >&2
      }
    fi
  fi
fi

# ---- a frente da sessão, pelo frentes.sh frente (item 3 de ## Contratos) ----
R_PLANO=""
R_FRENTE=""
R_PERDIDA=""
R_COM=""
sessao_ler() {
  R_PERDIDA=""
  R_COM=""
  # De ex-dono, o `frente` traz a frente perdida e quem está com ela (C2); nos outros motivos, nada.
  saida=$(sh "$CASCA" frente 2> /dev/null) || {
    R_PERDIDA=$(printf '%s\n' "$saida" | sed -n 's/^perdida:[ ]*//p' | head -1)
    R_COM=$(printf '%s\n' "$saida" | sed -n 's/^com:[ ]*//p' | head -1)
    return 1
  }
  R_PLANO=$(printf '%s\n' "$saida" | sed -n 's/^plano:[ ]*//p' | head -1)
  R_FRENTE=$(printf '%s\n' "$saida" | sed -n 's/^frente:[ ]*//p' | head -1)
  [ -n "$R_PLANO" ] && [ -n "$R_FRENTE" ]
}

# O registro deste checkout, onde mora o `vistos:`.
REG=$(git -C "$RAIZ" rev-parse --git-path prumo-frente 2> /dev/null) || REG=""
case $REG in "" | /*) ;; *) REG="$RAIZ/$REG" ;; esac

# A chave de cada linha da entrada padrão: os dois números do cksum dela, unidos por ponto. O texto
# só passa pelo cano, nunca por um comando ou nome de arquivo.
chaves_de() {
  while IFS= read -r l; do printf '%s\n' "$l" | cksum; done | awk '{ print $1 "." $2 }'
}

# Soma ao `vistos:` do registro as chaves do arquivo dado (uma por linha), sem repetir.
somar_vistos() {
  [ -f "$REG" ] || return 0
  awk '
    function somar(c) { if (!(c in ja)) { ja[c] = 1; v[++n] = c } }
    f == 1 { novas[++m] = $0; next }
    /^vistos:/ { for (i = 2; i <= NF; i++) somar($i); next }
    /^(plano|frente|dev):/ { print }
    END {
      for (i = 1; i <= m; i++) somar(novas[i])
      printf "vistos:"
      for (i = 1; i <= n; i++) printf " %s", v[i]
      print ""
    }' f=1 "$1" f=2 "$REG" > "$REG.novo.$$" && mv -f "$REG.novo.$$" "$REG"
}

# Soma a PLANOS os .md da pasta dada.
somar_planos() {
  for f in "$1"/*.md; do
    [ -f "$f" ] && PLANOS="$PLANOS$f
"
  done
}

# Os planos de docs/plans e spec/features, um caminho por linha, em PLANOS. $1 diz de onde: `pasta`, os daqui;
# `servidor`, as cópias do commit BASE onde a pasta é do ambiente à parte, e os daqui onde não é ou falta a ref;
# `soma`, os dois.
listar_planos() {
  PLANOS=""
  BASE=$(ref_servidor) || BASE=""
  [ -z "$BASE" ] || planos_servidor "$TMP/servidor" "$BASE" || exit 1
  for d in docs/plans spec/features; do
    if [ "$1" != pasta ] && [ -n "$BASE" ] && plano_a_parte "$d/_.md"; then
      somar_planos "$TMP/servidor/$d"
      [ "$1" = soma ] || continue
    fi
    somar_planos "$RAIZ/$d"
  done
}

# As frentes abertas de um plano (item 3: com tarefa aberta), uma por linha; nada se o plano não
# está aberto ou não tem bloco plano legível. Com devs 1 a frente é o plano; com 2 ou mais,
# <plano>.<n> para cada n com tarefa não concluída.
abertas_de() {
  sh "$VALIDADOR" --dados "$1" > "$TMP/a.d" 2> /dev/null || return 0
  [ "$(awk -F'\t' '$1 == "aberto" { print $2 }' "$TMP/a.d")" = "sim" ] || return 0
  nm=$(basename -- "$1")
  nm=${nm%.md}
  dv=$(awk -F'\t' '$1 == "devs" { print $2 }' "$TMP/a.d")
  case $dv in "" | *[!0-9]*) dv=1 ;; esac
  if [ "$dv" -ge 2 ]; then
    status_de "$1" > "$TMP/a.st"
    awk -F'\t' -v p="$nm" '
      NR == FNR { st[$1] = $2; next }
      $1 == "tarefa" && $5 ~ /^[0-9]+$/ && st[$2] != "concluida" { a[$5] = 1 }
      END { for (n in a) print p "." n }' "$TMP/a.st" "$TMP/a.d"
  else
    printf '%s\n' "$nm"
  fi
}

# Total de frentes abertas, em todos os planos da pasta. Define NABERTAS e escreve $TMP/abertas.
contar_abertas() {
  : > "$TMP/abertas"
  printf '%s' "$PLANOS" | while IFS= read -r f; do
    [ -n "$f" ] && abertas_de "$f" >> "$TMP/abertas" < /dev/null
  done
  sort -u -o "$TMP/abertas" "$TMP/abertas"
  NABERTAS=$(grep -c . "$TMP/abertas" 2> /dev/null)
  NABERTAS=${NABERTAS:-0}
}

# Os casos dos planos de PLANOS, em $TMP/casos.tsv, um registro por linha, em tabulação:
#   E <id> <destino> <arquivo> <texto> <linha>     entrada
#   M <id> <data> <texto> <linha>                  mesmo caso
#   F <id> <data> <texto> <linha>                  fechado
# A <linha> é a do arquivo, já como a chave a lê.
# Só a seção `## Comunicados` exata, fora de bloco de código; o formato antigo não entra.
ler_casos() {
  : > "$TMP/casos.tsv"
  [ -n "$PLANOS" ] || return 0
  # Um plano por linha: separa só na quebra de linha (o caminho pode ter espaço) e sem curinga.
  ifs_era=$IFS
  case $- in *f*) curinga_era=-f ;; *) curinga_era=+f ;; esac
  set -f
  IFS='
'
  # shellcheck disable=SC2086
  set -- $PLANOS
  IFS=$ifs_era
  set "$curinga_era"
  awk '
    FNR == 1 { fence = 0; sec = 0 }
    /^```/ { fence = !fence; next }
    fence { next }
    /^##? / { sec = ($0 ~ /^## Comunicados[ \t\r]*$/); next }
    !sec { next }
    /^- \*\*/ {
      l = $0; sub(/[ \t\r]+$/, "", l); gsub(/\t/, " ", l)
      i = index(l, ":**"); if (!i) next
      cab = substr(l, 5, i - 5)
      corpo = substr(l, i + 3); sub(/^[ \t]+/, "", corpo)
      if (cab ~ /^C-/) {
        j = index(cab, " → "); if (!j) next
        print "E\t" substr(cab, 1, j - 1) "\t" substr(cab, j + length(" → ")) "\t" FILENAME "\t" corpo "\t" l
      } else if (cab ~ /^mesmo caso: /) {
        r = substr(cab, 13); j = index(r, " · "); if (!j) next
        print "M\t" substr(r, 1, j - 1) "\t" substr(r, j + length(" · ")) "\t" corpo "\t" l
      } else if (cab ~ /^fechado: /) {
        r = substr(cab, 10); j = index(r, " · "); if (!j) next
        print "F\t" substr(r, 1, j - 1) "\t" substr(r, j + length(" · ")) "\t" corpo "\t" l
      }
    }' "$@" > "$TMP/casos.tsv"
}

# ---- comunicados: o que há de novo para esta frente ----
if [ "$sub" = "comunicados" ]; then
  if ! sessao_ler; then
    if [ -n "$R_COM" ]; then
      echo "sem frente gravada: a frente $R_PERDIDA está com $R_COM"
      exit 1
    fi
    # Um dev só e um plano aberto: não há outra frente a quem ouvir, e a frente não é exigida (AC-912).
    listar_planos pasta
    contar_abertas
    if [ "$NABERTAS" -le 1 ]; then
      echo "sem comunicados novos"
      exit 0
    fi
    echo "sem frente gravada"
    exit 1
  fi
  listar_planos servidor
  ler_casos
  # Os casos que interessam à frente, cada recado seguido das respostas dele: <tipo> <o que se
  # mostra> <linha>. Tipo E é o recado aberto para ela; A é o recado que só aparece como contexto
  # (o que ela escreveu, ou o de caso fechado); M é o "mesmo caso" de caso aberto; F é o `fechado`.
  # Só estas linhas pedem chave.
  awk -F'\t' -v eu="$R_FRENTE" '
    function autor(id,   r, k) {
      r = substr(id, 15)
      if (r == eu) return 1
      k = length(eu)
      return (length(r) == k + 1 && substr(r, 1, k) == eu && substr(r, k + 1) ~ /^[b-z]$/)
    }
    $1 == "F" { nf[$2]++; rf[$2, nf[$2]] = "  fechado · " $3 ": " $4 "\t" $5; next }
    $1 == "M" { nm[$2]++; rm[$2, nm[$2]] = "  mesmo caso · " $3 ": " $4 "\t" $5; next }
    $1 == "E" && substr($2, 1, 2) == "C-" && length($2) > 14 { n++; id[n] = $2; dest[n] = $3; txt[n] = $5; lin[n] = $6 }
    END {
      for (i = 1; i <= n; i++) {
        minha = autor(id[i])
        if (!minha && dest[i] != eu && dest[i] != "todas") continue
        fechado = id[i] in nf
        print (minha || fechado ? "A" : "E") "\t" id[i] " → " dest[i] ": " txt[i] "\t" lin[i]
        if (fechado) { for (k = 1; k <= nf[id[i]]; k++) print "F\t" rf[id[i], k] }
        else for (k = 1; k <= nm[id[i]]; k++) print "M\t" rm[id[i], k]
      }
    }' "$TMP/casos.tsv" > "$TMP/interessam.tsv"
  awk -F'\t' '{ print $3 }' "$TMP/interessam.tsv" | chaves_de > "$TMP/chaves"
  # O novo é o que não está no `vistos:`; o que sai vai para $TMP/mostradas.
  : > "$TMP/mostradas"
  novos=$(MOSTRADAS="$TMP/mostradas" awk -F'\t' '
    function mostrar(texto, c) { print texto; print c > ENVIRON["MOSTRADAS"] }
    f == 1 { if (sub(/^vistos:/, "")) { m = split($0, v, " "); for (i = 1; i <= m; i++) visto[v[i]] = 1 } next }
    f == 2 { chave[FNR] = $0; next }
    { c = chave[FNR] }
    $1 == "A" || $1 == "E" { recado = $2; c_recado = c; saiu = 0 }
    $1 != "A" && !(c in visto) && ($1 != "F" || (c_recado in visto)) {
      if ($1 != "E" && !saiu) mostrar(recado, c_recado)
      mostrar($2, c); saiu = 1
    }' f=1 "$REG" f=2 "$TMP/chaves" f=3 "$TMP/interessam.tsv")
  [ -z "$SEM_CONFERIR" ] || echo "não conferi o servidor do ambiente: pode haver comunicado novo"
  if [ -n "$novos" ]; then
    printf '%s\n' "$novos"
  elif [ -z "$SEM_CONFERIR" ]; then
    echo "sem comunicados novos"
  fi
  somar_vistos "$TMP/mostradas"
  exit 0
fi

# ---- comunicar ----
sessao_ler || {
  if [ -n "$R_COM" ]; then
    echo "sem frente gravada: a frente $R_PERDIDA está com $R_COM" >&2
    exit 1
  fi
  listar_planos pasta
  # Um dev só e exatamente um plano aberto: a frente é o plano, e não há registro a exigir.
  contar_abertas
  if [ "$NABERTAS" -eq 1 ] && ! grep -q '\.' "$TMP/abertas"; then
    R_FRENTE=$(sed -n 1p "$TMP/abertas")
    for f in docs/plans spec/features; do [ -f "$RAIZ/$f/$R_FRENTE.md" ] && R_PLANO="$f/$R_FRENTE.md"; done
  fi
  [ -n "$R_PLANO" ] || {
    echo "sem frente gravada. Grave a sua: frentes.sh frente <plano> [<n>]." >&2
    exit 1
  }
}
PLANO_ABS="$RAIZ/$R_PLANO"
[ -f "$PLANO_ABS" ] || {
  echo "sem frente gravada" >&2
  exit 1
}
sh "$VALIDADOR" --dados "$PLANO_ABS" > "$TMP/plano.d" 2> /dev/null || {
  echo "comunicar: $R_PLANO não tem bloco plano legível (rode o validador)." >&2
  exit 2
}
devs=$(awk -F'\t' '$1 == "devs" { print $2 }' "$TMP/plano.d")
case $devs in "" | *[!0-9]*) devs=1 ;; esac
N=""
[ "$devs" -ge 2 ] && N=${R_FRENTE##*.}

# Valida o alvo antes de qualquer gravação (saída 2).
confere_alvo() {
  listar_planos soma
  ler_casos
  case $modo in
    entrada)
      if [ "$alvo" != "todas" ]; then
        contar_abertas
        grep -qxF -- "$alvo" "$TMP/abertas" || {
          echo "comunicar: o destino $alvo não é frente aberta nem todas." >&2
          exit 2
        }
      fi
      ;;
    *)
      awk -F'\t' -v id="$alvo" '$1 == "E" && $2 == id { f = 1 } END { exit !f }' "$TMP/casos.tsv" || {
        echo "comunicar: o caso $alvo não existe." >&2
        exit 2
      }
      ;;
  esac
}
confere_alvo

# A base da citação: o merge-base com origin/<integracao>, depois do fetch (D5 e D23). Sem o 3: a limpeza que o git
# deixa ao fundo depois de um fetch seguraria quem lê a saída por um cano.
GIT_TERMINAL_PROMPT=0 git -C "$RAIZ" fetch -q origin "$INTEG" > /dev/null 2>&1 3>&- || true
git -C "$RAIZ" rev-parse -q --verify "refs/remotes/origin/$INTEG^{commit}" > /dev/null 2>&1 || {
  echo "escreva integracao: no convencoes.md" >&2
  exit 1
}
base=$(git -C "$RAIZ" merge-base HEAD "origin/$INTEG" 2> /dev/null) || base=""
[ -n "$base" ] || {
  echo "comunicar: HEAD e origin/$INTEG não têm base comum." >&2
  exit 1
}
SHA=$(git -C "$RAIZ" rev-parse --short "$base") || exit 1

# A linha a gravar; o sufixo do id olha os comunicados que há agora.
compor_linha() {
  case $modo in
    entrada)
      ref="C-$AGORA-$R_FRENTE"
      suf=$(awk -F'\t' -v base="$ref" '
      $1 == "E" { usado[$2] = 1 }
      END {
          if (!(base in usado)) { print "-"; exit }
          letras = "bcdefghijklmnopqrstuvwxyz"
          for (k = 1; k <= 25; k++) { c = substr(letras, k, 1); if (!((base c) in usado)) { print c; exit } }
          print "!"
        }' "$TMP/casos.tsv")
      [ "$suf" != "!" ] || {
        echo "comunicar: já há 26 comunicados desta frente neste minuto; tente no próximo." >&2
        exit 1
      }
      [ "$suf" = "-" ] && suf=""
      ID="$ref$suf"
      LINHA="- **$ID → $alvo:** @$SHA $texto"
      ;;
    mesmo)
      ID=$alvo
      LINHA="- **mesmo caso: $ID · $DATA:** @$SHA $texto"
      ;;
    fechado)
      ID=$alvo
      LINHA="- **fechado: $ID · $DATA:** @$SHA $texto"
      ;;
  esac
}
compor_linha

# A linha no fim da seção `## Comunicados` (ou da `### Frente <n>` dela) do plano $1, criando o que faltar. O texto
# vai pelo ambiente: o awk -v tira as barras invertidas.
inserir() {
  LINHA=$LINHA N=$N awk '
  { L[NR] = $0 }
  END {
    nl = NR; linha = ENVIRON["LINHA"]; n = ENVIRON["N"]
    fence = 0
    for (i = 1; i <= nl; i++) {
      if (L[i] ~ /^```/) { fence = !fence; continue }
      if (!fence && L[i] ~ /^#+[ \t]/) cab[i] = 1
    }
    ic = 0
    for (i = 1; i <= nl; i++)
      if ((i in cab) && L[i] ~ /^## Comunicados[ \t\r]*$/) { ic = i; break }
    if (!ic) {
      for (i = 1; i <= nl; i++) print L[i]
      print ""; print "## Comunicados"; print ""
      if (n != "") { print "### Frente " n; print "" }
      print linha
      exit
    }
    fim = nl
    for (i = ic + 1; i <= nl; i++)
      if ((i in cab) && (L[i] ~ /^# / || L[i] ~ /^## /)) { fim = i - 1; break }
    ancora = ic; limite = fim; criar = 0
    if (n != "") {
      is = 0
      for (i = ic + 1; i <= fim; i++)
        if ((i in cab) && L[i] ~ ("^### Frente " n "[ \t\r]*$")) { is = i; break }
      if (is) {
        ancora = is; limite = fim
        for (i = is + 1; i <= fim; i++)
          if (i in cab) { limite = i - 1; break }
      } else criar = 1
    }
    # Última linha com texto entre a âncora e o limite: a entrada vai logo depois.
    p = ancora
    if (criar) { p = ic; for (i = ic + 1; i <= fim; i++) if (L[i] !~ /^[ \t\r]*$/) p = i }
    else for (i = ancora + 1; i <= limite; i++) if (L[i] !~ /^[ \t\r]*$/) p = i
    for (i = 1; i <= nl; i++) {
      print L[i]
      if (i != p) continue
      if (criar) { print ""; print "### Frente " n; print ""; print linha }
      else if (p == ancora) { print ""; print linha }
      else print linha
      if ((criar || p == ancora) && p < nl && L[p + 1] !~ /^[ \t\r]*$/) print ""
    }
  }' "$1" > "$TMP/novo.md" && cat "$TMP/novo.md" > "$1"
}

# As linhas com texto da seção `## Comunicados` do plano $1, o título dela junto.
secao_de() {
  awk '/^```/ { fence = !fence } !fence && /^##? / { sec = ($0 ~ /^## Comunicados[ \t\r]*$/) }
    sec { sub(/[ \t\r]+$/, ""); if ($0 != "") print }' "$1"
}

# O recado vai numa cópia do plano do servidor, e o comando a leva: o que a pessoa tem na pasta não vai junto. Se o
# servidor andou, tudo é refeito dele. 1 com o MOTIVO, e com o que fazer em DEPOIS.
enviar_a_parte() {
  tent=0
  while :; do
    tent=$((tent + 1))
    # a pasta é lida antes da ref: o que chegar a ela entre as duas leituras já está no servidor lido
    secao_de "$PLANO_ABS" > "$TMP/pasta.txt"
    # o id olha a cópia de agora somada à pasta
    confere_alvo
    compor_linha
    [ -n "$BASE" ] && do_ambiente cat-file -e "$BASE:$R_PLANO" 2> /dev/null || {
      MOTIVO="porque este computador não tem o plano do servidor do ambiente"
      return 1
    }
    # a linha que esta pasta já recebeu, e que o servidor mudou depois, não é daqui
    : > "$TMP/recebido.md"
    tinha=$(do_ambiente merge-base HEAD "$BASE" 2> /dev/null) &&
      plano_servidor "$R_PLANO" "$tinha" > "$TMP/recebido.md"
    { secao_de "$TMP/servidor/$R_PLANO" && secao_de "$TMP/recebido.md"; } > "$TMP/servidor.txt" || exit 1
    # o recado novo entraria no mesmo lugar do que só a pasta tem, e a junção daria conflito
    awk 'FILENAME == ARGV[1] { ja[$0] = 1; next } !($0 in ja) { f = 1 } END { exit !f }' \
      "$TMP/servidor.txt" "$TMP/pasta.txt" && {
      MOTIVO="porque a seção ## Comunicados daqui tem recado ou anotação que o servidor não tem, e vão juntos"
      return 1
    }
    mkdir -p "$TMP/envio/${R_PLANO%/*}" && cp "$TMP/servidor/$R_PLANO" "$TMP/envio/$R_PLANO" &&
      inserir "$TMP/envio/$R_PLANO" || exit 1
    printf 'docs(plans): comunicado %s\n' "$ID" > "$TMP/msg"
    amb enviar --so "$R_PLANO" --de "$TMP/envio" --base "$BASE" --mensagem "$TMP/msg" > "$TMP/amb.log" 2>&1
    cod=$?
    [ "$cod" -ne 0 ] || return 0
    [ "$cod" -eq 3 ] && [ "$tent" -lt 3 ] || break
    receber --so-busca
  done
  cat "$TMP/amb.log" >&2
  MOTIVO="pelo motivo acima"
  # 4 é o servidor fora: não há o que resolver aqui
  [ "$cod" -eq 4 ] || {
    MOTIVO="pelo motivo acima: resolva-o antes"
    DEPOIS="Depois:"
  }
  return 1
}

# O recado não se grava através de link, nem aqui nem no envio, que escreve na pasta.
if link=$(link_no_caminho "$R_PLANO"); then
  echo "comunicar: $link é um link, e o comunicar não grava através de link (nada foi gravado). Ponha no lugar dele o arquivo ou a pasta de verdade e rode de novo." >&2
  exit 1
fi

MOTIVO=""
DEPOIS="Vai no envio do fim da etapa, depois do git push do código:"
if plano_a_parte "$R_PLANO" && [ -n "$(do_ambiente config --get remote.ambiente.url)" ] && enviar_a_parte; then
  # enviado e não trazido: o comando diz o que falta. Vale o ramo daqui: o arquivo pode ter sido escrito sem ele.
  do_ambiente show "HEAD:$R_PLANO" 2> /dev/null | grep -qxF -- "$LINHA" || cat "$TMP/amb.log" >&2
else
  inserir "$PLANO_ABS" || exit 1
fi
# Quem escreveu já viu.
printf '%s\n' "$LINHA" | chaves_de > "$TMP/mostradas"
somar_vistos "$TMP/mostradas"
[ -z "$MOTIVO" ] ||
  echo "comunicar: $ID está gravado aqui, mas não foi ao servidor, $MOTIVO. $DEPOIS npx @bsdesenv/prumo ambiente salvar && npx @bsdesenv/prumo ambiente enviar" >&2
echo "$ID"
exit 0
