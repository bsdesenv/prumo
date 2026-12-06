#!/bin/sh
# O assumir (D15, item 14 de ## Contratos): o dev diz a frente, o git decide quem chegou primeiro.
# Chamado pela casca frentes.sh, que passa o subcomando ("assumir") como primeiro argumento.
#
#   assumir <alvo> [--nome <nome>] [--de <nome atual>]
#
# O alvo é `<plano>.<n>` ou `<n>` (um número em mais de um plano aberto lista os ids e sai 2), com n
# de 1 a devs. `<i>` é a branch de integração (`integracao:` do convencoes.md, padrão desenv). Nesta
# ordem, e toda recusa sai sem gravar nada (nem no remoto, nem no registro, nem worktree que sobre):
#   (1) o nome: --nome ou `git config user.name`; vazio, root ou ubuntu, saída 2 pedindo --nome;
#   (2) `git worktree prune`; sem origin, saída 1; `git fetch origin +refs/heads/<i>:refs/remotes/origin/<i>`,
#       e o plano e os prompts são lidos de lá, de um worktree temporário em origin/<i>;
#   (3) quem já é o dono e tem esta pasta registrada nesta frente só confere (plano em execução, prompts
#       iguais, o hash da linha `Prompts conferidos:` igual ao de `prompts --hash`) e imprime o prompt,
#       sem exigir árvore limpa;
#   (4) árvore suja, ou registro de outra frente com tarefa aberta, saída 1;
#   (5) o plano: fora do git ou ausente em origin/<i>; fora de execução; frente 0 aberta; sem a linha
#       `Prompts conferidos:` ou com o hash de outro conteúdo; prompt falta|velho|órfão;
#   (6) o dono: `dev_<n>` com outro nome (sem --de igual a ele) ou o mesmo nome com outro e-mail,
#       saída 1 com `frente <frente> está com <nome>`;
#   (7) o branch `frente` livre, `frente/<frente>` fora de outro worktree, e integração main ou master
#       manda gravar o `dev_<n>` por PR;
#   (8) no worktree temporário: grava `dev_<n>: <nome>`, gera o README de novo (o `quem pegou`; os prompts
#       já estão iguais e o hash não muda), com --de um comunicado da troca na `### Frente <n>`, roda o
#       validador, commita com os hooks do checkout principal (`git -c core.hooksPath=<absoluto>`) e envia
#       com `git push --porcelain` (nunca --force). `[rejected]` volta ao (2), até três vezes;
#   (9) troca para `frente/<frente>` (criado de origin/<i>; se já existe, só troca), grava o registro pelo
#       `frentes.sh frente` e imprime o prompt, saída 0.
# Nunca --force, --no-verify, reset ou stash. O worktree temporário e a pasta de trabalho saem por trap
# de EXIT, e HUP, INT e TERM viram saída 1 (o trap roda quando o comando em curso termina).
#
# Portabilidade (Linux e macOS): POSIX sh e awk, LC_ALL=C, valores passados ao awk por ENVIRON (o -v
# interpreta barras), sem `sed -i`, sem `readlink -f`, `mktemp -d` com molde, caminhos físicos
# (`pwd -P`: no macOS /var é /private/var), o caminho dos hooks resolvido a mão e o dono lido da ref
# local já buscada. `PRUMO_AGORA` (ddmmaa-hhmm) troca o relógio do comunicado da troca, para o teste.
set -u
LC_ALL=C
export LC_ALL
GIT_TERMINAL_PROMPT=0
export GIT_TERMINAL_PROMPT

AQUI=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
SCRIPTS=$(CDPATH= cd -- "$AQUI/.." && pwd -P)
VALIDADOR="$SCRIPTS/verificar-plano.sh"
CASCA="$SCRIPTS/frentes.sh"
TMP=""
WT=""
RAIZ=""

# Tira o worktree temporário (do git e do disco) e a pasta de trabalho. Roda em toda saída.
desmonta_wt() {
  if [ -n "$WT" ]; then
    git -C "$RAIZ" worktree remove --force "$WT" > /dev/null 2>&1
    rm -rf "$WT"
    git -C "$RAIZ" worktree prune > /dev/null 2>&1
    WT=""
  fi
}
limpa() {
  desmonta_wt
  if [ -n "$TMP" ]; then
    rm -rf "$TMP"
  fi
}
trap limpa EXIT
trap 'exit 1' HUP INT TERM

sub=${1:-}
[ $# -gt 0 ] && shift
[ "$sub" = "assumir" ] || {
  echo "assumir.sh: só atende o subcomando assumir." >&2
  exit 2
}

uso() {
  echo "uso: frentes.sh assumir <plano>.<n> | <n> [--nome <nome>] [--de <nome atual>]" >&2
  exit 2
}

# ---- argumentos ----
alvo=""
nome=""
de=""
while [ $# -gt 0 ]; do
  case $1 in
    --nome)
      [ $# -ge 2 ] || uso
      nome=$2
      shift 2
      ;;
    --de)
      [ $# -ge 2 ] || uso
      de=$2
      shift 2
      ;;
    -*) uso ;;
    *)
      [ -z "$alvo" ] || uso
      alvo=$1
      shift
      ;;
  esac
done
[ -n "$alvo" ] || uso

RAIZ=$(git rev-parse --show-toplevel 2> /dev/null) && RAIZ=$(CDPATH= cd -- "$RAIZ" && pwd -P) || RAIZ=""
if [ -z "$RAIZ" ]; then
  echo "assumir: fora de um repositório git." >&2
  exit 2
fi
cd "$RAIZ" || exit 1

# (1) O nome.
[ -n "$nome" ] || nome=$(git -C "$RAIZ" config user.name 2> /dev/null || true)
nome_aparado=$(printf '%s' "$nome" | tr -d ' \t')
case $nome_aparado in
  "" | root | ubuntu)
    echo "assumir: o nome \"$nome\" não identifica ninguém. Diga o seu: assumir <alvo> --nome <nome>." >&2
    exit 2
    ;;
esac
meu_email=$(git -C "$RAIZ" config user.email 2> /dev/null || true)

TMP=$(mktemp -d "${TMPDIR:-/tmp}/prumo-assumir.XXXXXX") || exit 1
TMP=$(CDPATH= cd -- "$TMP" && pwd -P)

# A branch de integração: `integracao:` do convencoes.md (padrão desenv).
INTEG=""
if [ -f "$RAIZ/spec/convencoes.md" ]; then
  INTEG=$(awk '/^integracao:/ { sub(/^integracao:[ \t]*/, ""); sub(/[ \t\r]+$/, ""); print; exit }' "$RAIZ/spec/convencoes.md")
fi
{ [ -n "$INTEG" ] && [ "$INTEG" != "-" ]; } || INTEG=desenv

# Onde os scripts moram a partir da raiz (spec/_fontes, ou pecas/scripts no kit). Vazio quando estão
# fora do repositório: então o gerador usa os de fora, e o caminho sai absoluto.
SREL=""
case $SCRIPTS in
  "$RAIZ"/*) SREL=${SCRIPTS#"$RAIZ"/} ;;
esac

# O caminho absoluto dos hooks do checkout principal, para valerem no worktree temporário: o
# `core.hooksPath` relativo se leria a partir do worktree, e a pasta de hooks costuma estar ignorada
# pelo git, ou seja, ausente de origin. Sem a chave, os hooks do git comum.
hooks_principal() {
  hp=$(git -C "$RAIZ" config --get core.hooksPath 2> /dev/null) || hp=""
  if [ -z "$hp" ]; then
    hp=$(git -C "$RAIZ" rev-parse --git-path hooks 2> /dev/null) || hp=""
    case $hp in
      "") hp="$RAIZ/.git/hooks" ;;
      /*) ;;
      *) hp="$RAIZ/$hp" ;;
    esac
  else
    case $hp in
      "~/"*) hp="$HOME/${hp#"~/"}" ;;
      /*) ;;
      *) hp="$RAIZ/$hp" ;;
    esac
  fi
  if [ -d "$hp" ]; then
    hp=$(CDPATH= cd -- "$hp" && pwd -P)
  fi
  printf '%s' "$hp"
}

# (2) Busca a integração: o que se lê é o que está lá, e não a cópia local.
buscar() {
  if ! git -C "$RAIZ" fetch -q origin "+refs/heads/$INTEG:refs/remotes/origin/$INTEG" > "$TMP/fetch.log" 2>&1; then
    echo "assumir: não consegui buscar origin/$INTEG:" >&2
    sed -n '1,3p' "$TMP/fetch.log" >&2
    return 1
  fi
  return 0
}

# O worktree temporário em origin/<i>, desanexado, sem os hooks do checkout (post-checkout não é o
# que se quer valendo aqui). Refeito a cada tentativa: a leitura é sempre do que acabou de chegar.
monta_wt() {
  desmonta_wt
  WT="$TMP/wt"
  if ! git -C "$RAIZ" -c core.hooksPath=/dev/null worktree add -q --detach "$WT" "refs/remotes/origin/$INTEG" > "$TMP/wt.log" 2>&1; then
    echo "assumir: não consegui montar o worktree temporário:" >&2
    sed -n '1,3p' "$TMP/wt.log" >&2
    return 1
  fi
  # Os scripts, no mesmo caminho relativo de onde este está: o caminho entra no texto dos prompts e
  # do README, e com outro caminho os bytes (e o hash) mudariam. Se origin os tem, vale o de origin.
  if [ -n "$SREL" ]; then
    GER="$WT/$SREL/frentes.sh"
    if [ ! -f "$GER" ]; then
      mkdir -p "$WT/$SREL" || return 1
      cp "$SCRIPTS/frentes.sh" "$SCRIPTS/verificar-plano.sh" "$WT/$SREL/" || return 1
      cp -R "$SCRIPTS/frentes" "$WT/$SREL/frentes" || return 1
    fi
  else
    GER="$CASCA"
  fi
  return 0
}

# Lê o plano de $1 (caminho no worktree): preenche DEVS, ABERTO, COMPART, ESTADO e OD (o dev_<n> de
# origin, vazio sem nome) em $TMP/dados.
ler_plano() {
  sh "$VALIDADOR" --dados "$1" > "$TMP/dados" 2> /dev/null || return 1
  DEVS=$(awk -F'\t' '$1 == "devs" { print $2 }' "$TMP/dados")
  case $DEVS in "" | *[!0-9]*) DEVS=1 ;; esac
  ABERTO=$(awk -F'\t' '$1 == "aberto" { print $2 }' "$TMP/dados")
  ESTADO=$(awk '/^```plano/ { exit } /^>/ { if (match($0, /status: [a-z-]+/)) { print substr($0, RSTART + 8, RLENGTH - 8); exit } }' "$1")
  return 0
}

# O alvo vira PLANO, PLANO_REL, PASTA_REL, N e FRENTE, lidos do worktree. Plano que só existe
# na pasta de trabalho (ignorado pelo git, ou ainda não enviado) é saída 1: a pasta precisa ser versionada.
resolve_alvo() {
  PLANO=""
  N=""
  case $alvo in
    "" | *[!0-9]*)
      case $alvo in
        *.*) ;;
        *)
          echo "assumir: o alvo $alvo não é <plano>.<n> nem <n>." >&2
          exit 2
          ;;
      esac
      pn=${alvo%.*}
      fn=${alvo##*.}
      case $fn in
        "" | *[!0-9]*)
          echo "assumir: o alvo $alvo não é <plano>.<n> nem <n>." >&2
          exit 2
          ;;
      esac
      PLANO_REL=""
      for d in docs/plans spec/features; do
        if [ -f "$WT/$d/$pn.md" ]; then
          PLANO_REL="$d/$pn.md"
          break
        fi
      done
      if [ -z "$PLANO_REL" ]; then
        for d in docs/plans spec/features; do
          if [ -f "$RAIZ/$d/$pn.md" ]; then
            echo "assumir: o plano $pn não está em origin/$INTEG: a pasta do plano precisa ser versionada (o plano está ignorado pelo git, ou ainda não foi enviado)." >&2
            exit 1
          fi
        done
        echo "assumir: plano não encontrado: $pn" >&2
        exit 2
      fi
      PLANO=$pn
      N=$((fn + 0))
      ;;
    *)
      # <n>: o plano aberto com devs 2 ou mais que tem essa frente; em mais de um, lista e sai 2.
      : > "$TMP/cands"
      for d in docs/plans spec/features; do
        for f in "$WT/$d"/*.md; do
          [ -f "$f" ] || continue
          ler_plano "$f" || continue
          [ "$ABERTO" = "sim" ] && [ "$DEVS" -ge 2 ] || continue
          [ "$((alvo + 0))" -ge 1 ] && [ "$((alvo + 0))" -le "$DEVS" ] || continue
          printf '%s\t%s\n' "$d/$(basename -- "$f")" "$(basename -- "$f" .md).$((alvo + 0))" >> "$TMP/cands"
        done
      done
      nc=$(wc -l < "$TMP/cands" | tr -d ' ')
      if [ "$nc" -eq 0 ]; then
        echo "assumir: nenhum plano aberto tem a frente $alvo." >&2
        exit 2
      fi
      if [ "$nc" -gt 1 ]; then
        echo "assumir: a frente $alvo existe em mais de um plano aberto; diga <plano>.<n>:" >&2
        cut -f2 "$TMP/cands" >&2
        exit 2
      fi
      PLANO_REL=$(cut -f1 "$TMP/cands")
      PLANO=$(basename -- "$PLANO_REL" .md)
      N=$((alvo + 0))
      ;;
  esac
  PASTA_REL=${PLANO_REL%.md}
  ler_plano "$WT/$PLANO_REL" || {
    echo "assumir: $PLANO_REL não tem bloco plano legível (rode o validador)." >&2
    exit 1
  }
  if [ "$DEVS" -lt 2 ]; then
    echo "assumir: o plano $PLANO tem um dev só: não há frente para assumir." >&2
    exit 2
  fi
  if [ "$N" -lt 1 ] || [ "$N" -gt "$DEVS" ]; then
    echo "assumir: a frente $N está fora do intervalo: 1 a $DEVS." >&2
    exit 2
  fi
  FRENTE="$PLANO.$N"
  OD=$(awk -F'\t' -v n="$N" '$1 == "dev" && $2 == n { print $3; exit }' "$TMP/dados")
  [ "$OD" = "-" ] && OD=""
  return 0
}

# Quem é o dono em origin: 0 quando sou eu (o nome e, havendo o commit `docs(plans): <nome> assume a
# frente <frente>` em origin/<i>, o e-mail do autor), 1 quando o nome é outro ou não há dono, 3 quando
# o nome é o meu e o e-mail do commit não é: outra pessoa com o mesmo nome. Sem esse commit (o nome
# veio por PR), vale o nome.
sou_dono() {
  [ -n "$OD" ] || return 1
  [ "$OD" = "$nome" ] || return 1
  assunto="docs(plans): $nome assume a frente $FRENTE"
  ae=$(git -C "$RAIZ" log "refs/remotes/origin/$INTEG" -F --grep="$assunto" --format='%ae%x09%s' 2> /dev/null |
    S=$assunto awk -F'\t' '$2 == ENVIRON["S"] { print $1; exit }')
  if [ -n "$ae" ] && [ "$ae" != "$meu_email" ]; then
    return 3
  fi
  return 0
}

# O registro desta pasta que vale (frentes.sh frente, item 3): R_FRENTE e R_DEV; 1 sem registro.
registro_atual() {
  R_FRENTE=""
  R_DEV=""
  reg=$(cd "$RAIZ" && sh "$CASCA" frente 2> /dev/null) || return 1
  R_FRENTE=$(printf '%s\n' "$reg" | sed -n 's/^frente:[ ]*//p' | sed -n '1p')
  R_DEV=$(printf '%s\n' "$reg" | sed -n 's/^dev:[ ]*//p' | sed -n '1p')
  [ -n "$R_FRENTE" ]
}

# Plano em execução: aprovado (nas features, em-implementacao) e aberto (D1). Sai 1 se não.
confere_execucao() {
  case $ESTADO in
    aprovado | em-implementacao) ;;
    *)
      echo "assumir: o plano $PLANO não está em execução (status \"$ESTADO\")." >&2
      exit 1
      ;;
  esac
  if [ "$ABERTO" != "sim" ]; then
    echo "assumir: o plano $PLANO não tem tarefa aberta: não está em execução." >&2
    exit 1
  fi
}

# Os prompts iguais ao plano e o hash da linha `Prompts conferidos:` igual ao dos prompts salvos.
# Só os prompts: o README traz o dev_<n> e não bloqueia (D20). Sai 1 com o motivo.
confere_prompts() {
  if ! saida=$(cd "$WT" && sh "$GER" prompts --conferir --so-prompts "$PLANO" 2>&1); then
    echo "assumir: os prompts de $PLANO não estão iguais ao plano:" >&2
    printf '%s\n' "$saida" >&2
    exit 1
  fi
  if ! atual=$(cd "$WT" && sh "$GER" prompts --hash "$PLANO" 2> "$TMP/hash.err"); then
    echo "assumir: não consegui o hash dos prompts de $PLANO:" >&2
    sed -n '1,3p' "$TMP/hash.err" >&2
    exit 1
  fi
  linha=$(awk '/^Prompts conferidos: / { n = split($0, p, " · "); if (n >= 2) print p[2]; exit }' "$WT/$PLANO_REL")
  if [ -z "$linha" ]; then
    echo "assumir: falta a linha \"Prompts conferidos:\" em ### Frente 0 de ## Execução: os prompts ainda não foram avaliados." >&2
    exit 1
  fi
  if [ "$linha" != "$atual" ]; then
    echo "assumir: a linha \"Prompts conferidos:\" tem o hash de outro conteúdo ($linha, e os prompts dão $atual): os prompts mudaram sem nova avaliação." >&2
    exit 1
  fi
  HASH=$atual
}

# O prompt de origin, guardado antes de o worktree sair.
guarda_prompt() {
  cat "$WT/$PASTA_REL/frente-$N/prompt.md" > "$TMP/prompt.md" 2> /dev/null || {
    echo "assumir: falta o prompt: $PASTA_REL/frente-$N/prompt.md em origin/$INTEG." >&2
    exit 1
  }
}

# Grava `dev_<n>: <nome>` no bloco plano do worktree: troca a linha do dev_<n> ou entra depois do
# último dev_<k>, ou do devs:. O nome vai pelo ambiente.
grava_dev() {
  D_N=$N D_NOME=$nome awk '
    { L[NR] = $0 }
    END {
      n = ENVIRON["D_N"]; nome = ENVIRON["D_NOME"]
      ini = 0; fim = 0
      for (i = 1; i <= NR; i++) {
        if (!ini && L[i] ~ /^```plano[ \t\r]*$/) { ini = i; continue }
        if (ini && (L[i] ~ /^```/ || L[i] ~ /^### /)) { fim = i - 1; break }
      }
      if (!ini) exit 3
      if (!fim) fim = NR
      alvo = 0; ultimo = 0; devs = 0
      for (i = ini + 1; i <= fim; i++) {
        if (L[i] ~ ("^dev_" n ":([ \t]|$)")) { alvo = i; break }
        if (L[i] ~ /^dev_[0-9]+:/) ultimo = i
        if (L[i] ~ /^devs:/) devs = i
      }
      onde = ultimo ? ultimo : devs
      if (!alvo && !onde) exit 3
      for (i = 1; i <= NR; i++) {
        if (i == alvo) { print "dev_" n ": " nome; continue }
        print L[i]
        if (!alvo && i == onde) print "dev_" n ": " nome
      }
    }' "$WT/$PLANO_REL" > "$TMP/plano.novo" || return 1
  cat "$TMP/plano.novo" > "$WT/$PLANO_REL"
}

# O comunicado da troca de dono, na `### Frente <n>` de `## Comunicados` (D5), com o id da própria
# frente (item 2) e o `@<sha>` da base, que é o próprio origin/<i> do worktree.
grava_comunicado() {
  agora=${PRUMO_AGORA:-$(date +%d%m%y-%H%M)}
  ref="C-$agora-$FRENTE"
  id=""
  for suf in "" b c d e f g h i j k l m n o p q r s t u v w x y z; do
    if ! grep -qF -- "**$ref$suf → " "$WT/$PLANO_REL"; then
      id="$ref$suf"
      break
    fi
  done
  [ -n "$id" ] || return 1
  sha=$(git -C "$WT" rev-parse --short HEAD) || return 1
  LINHA="- **$id → $FRENTE:** @$sha a frente $FRENTE passou de $de para $nome." N=$N awk '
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
        print ""; print "## Comunicados"; print ""; print "### Frente " n; print ""; print linha
        exit
      }
      fim = nl
      for (i = ic + 1; i <= nl; i++)
        if ((i in cab) && (L[i] ~ /^# / || L[i] ~ /^## /)) { fim = i - 1; break }
      ancora = ic; limite = fim; criar = 0
      is = 0
      for (i = ic + 1; i <= fim; i++)
        if ((i in cab) && L[i] ~ ("^### Frente " n "[ \t\r]*$")) { is = i; break }
      if (is) {
        ancora = is; limite = fim
        for (i = is + 1; i <= fim; i++)
          if (i in cab) { limite = i - 1; break }
      } else criar = 1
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
    }' "$WT/$PLANO_REL" > "$TMP/plano.novo" || return 1
  cat "$TMP/plano.novo" > "$WT/$PLANO_REL"
}

# O worktree em que o branch está, se não for este checkout; vazio se livre.
branch_em_outro_worktree() {
  git -C "$RAIZ" worktree list --porcelain 2> /dev/null | while IFS= read -r l; do
    case $l in
      "worktree "*) wp=${l#worktree } ;;
      "branch refs/heads/frente/$FRENTE")
        fisico=$(CDPATH= cd -- "$wp" 2> /dev/null && pwd -P) || fisico=$wp
        [ "$fisico" = "$RAIZ" ] || {
          printf '%s\n' "$fisico"
          break
        }
        ;;
    esac
  done
}

git -C "$RAIZ" worktree prune > /dev/null 2>&1

# (2) Sem origin, não há quem decida.
if [ -z "$(git -C "$RAIZ" config --get remote.origin.url 2> /dev/null)" ]; then
  echo "assumir: este repositório não tem remoto origin: o git de origin é quem decide quem pegou a frente." >&2
  exit 1
fi

HOOKS=$(hooks_principal)
tent=0
while :; do
  tent=$((tent + 1))
  buscar || exit 1
  monta_wt || exit 1
  resolve_alvo

  # (3) Quem já é o dono e tem esta pasta registrada nesta frente só confere e recebe o prompt.
  sou_dono
  dono=$?
  if [ "$dono" -eq 0 ] && registro_atual && [ "$R_FRENTE" = "$FRENTE" ] && [ "$R_DEV" = "$nome" ]; then
    confere_execucao
    confere_prompts
    guarda_prompt
    cat "$TMP/prompt.md"
    exit 0
  fi

  # (4) A pasta de trabalho.
  if [ -n "$(git -C "$RAIZ" status --porcelain --untracked-files=no 2> /dev/null)" ]; then
    echo "assumir: a árvore tem mudança não commitada: commite ou guarde antes de assumir (nada foi gravado)." >&2
    exit 1
  fi
  if registro_atual && [ "$R_FRENTE" != "$FRENTE" ]; then
    echo "assumir: esta pasta está na frente $R_FRENTE, que ainda tem tarefa aberta. Para $FRENTE use outra pasta: git worktree add <pasta> -b frente/$FRENTE origin/$INTEG" >&2
    exit 1
  fi

  # (5) O plano.
  for p in "$PLANO_REL" "$PASTA_REL/README.md" "$PASTA_REL/frente-1/prompt.md"; do
    if git -C "$RAIZ" check-ignore -q -- "$p" 2> /dev/null; then
      echo "assumir: a pasta do plano precisa ser versionada: $p está ignorado pelo git." >&2
      exit 1
    fi
  done
  confere_execucao
  awk '/^### T-[0-9]+ / { id = $2; s = $0; if (match(s, /\[[a-z-]+\][ \t\r]*$/)) { s = substr(s, RSTART + 1); sub(/\].*$/, "", s); print id "\t" s } }' \
    "$WT/$PLANO_REL" > "$TMP/status.tsv"
  abertas0=$(awk -F'\t' '
    NR == FNR { st[$1] = $2; next }
    $1 == "tarefa" && $5 == "0" && st[$2] != "concluida" { c++ }
    END { print c + 0 }' "$TMP/status.tsv" "$TMP/dados")
  if [ "$abertas0" -gt 0 ]; then
    echo "assumir: a frente 0 (a fundação) de $PLANO ainda tem $abertas0 tarefa(s) aberta(s): as frentes só abrem com a fundação concluída." >&2
    exit 1
  fi
  confere_prompts
  guarda_prompt

  # (6) O dono.
  gravar=1
  troca=0
  if [ "$dono" -eq 3 ]; then
    echo "frente $FRENTE está com $OD (outra pessoa com o mesmo nome, e-mail diferente do seu)"
    exit 1
  fi
  if [ "$dono" -eq 0 ]; then
    gravar=0
  elif [ -n "$OD" ]; then
    if [ -n "$de" ] && [ "$de" = "$OD" ]; then
      troca=1
    else
      echo "frente $FRENTE está com $OD"
      exit 1
    fi
  fi

  # (7) Os branches, antes de gravar no remoto.
  if git -C "$RAIZ" show-ref --verify --quiet refs/heads/frente; then
    echo "assumir: existe um branch chamado frente, que impede frente/$FRENTE. Renomeie-o e rode de novo." >&2
    exit 1
  fi
  ocupado=$(branch_em_outro_worktree)
  if [ -n "$ocupado" ]; then
    echo "assumir: frente/$FRENTE já está no worktree $ocupado. Trabalhe lá." >&2
    exit 1
  fi
  if [ "$gravar" -eq 1 ]; then
    case $INTEG in
      main | master)
        echo "assumir: a integração é $INTEG e o assumir não envia para ela. Grave dev_$N: $nome no plano por PR e depois rode: frentes.sh frente $PLANO $N --nome \"$nome\"" >&2
        exit 1
        ;;
    esac
  fi

  if [ "$gravar" -eq 0 ]; then
    break
  fi

  # (8) Grava no worktree temporário, valida, commita com os hooks do checkout principal e envia.
  grava_dev || {
    echo "assumir: não achei onde gravar dev_$N: no bloco plano de $PLANO_REL." >&2
    exit 1
  }
  if [ "$troca" -eq 1 ]; then
    grava_comunicado || {
      echo "assumir: não consegui gravar o comunicado da troca de dono." >&2
      exit 1
    }
  fi
  if ! (cd "$WT" && sh "$GER" prompts "$PLANO" > /dev/null 2> "$TMP/prompts.err"); then
    echo "assumir: não consegui gerar o README de novo:" >&2
    sed -n '1,3p' "$TMP/prompts.err" >&2
    exit 1
  fi
  novo=$(cd "$WT" && sh "$GER" prompts --hash "$PLANO" 2> /dev/null) || novo=""
  if [ "$novo" != "$HASH" ]; then
    echo "assumir: os prompts mudaram ao gerar o README; o hash da conferência deixaria de valer. Nada foi enviado." >&2
    exit 1
  fi
  if ! val=$(cd "$WT" && sh "$VALIDADOR" "$PLANO_REL" 2>&1); then
    echo "assumir: o validador reprovou o plano com dev_$N: $nome. Nada foi enviado:" >&2
    printf '%s\n' "$val" | sed -n '1,8p' >&2
    exit 1
  fi
  git -C "$WT" add -- "$PLANO_REL" "$PASTA_REL/README.md" > /dev/null 2>&1 || {
    echo "assumir: não consegui preparar o commit." >&2
    exit 1
  }
  printf 'docs(plans): %s assume a frente %s\n' "$nome" "$FRENTE" > "$TMP/msg"
  git interpret-trailers --in-place --if-exists replace --if-missing add \
    --trailer "Plano: $PLANO" --trailer "Frente: $FRENTE" "$TMP/msg" || exit 1
  # O autor é o do git; só com o user.name vazio ou genérico (o motivo do --nome) ele passa a ser o nome dado.
  nome_git=$(git -C "$RAIZ" config user.name 2> /dev/null | tr -d ' \t')
  autor=""
  case $nome_git in "" | root | ubuntu) autor=$nome ;; esac
  if ! saida=$(git -C "$WT" -c core.hooksPath="$HOOKS" ${autor:+-c "user.name=$autor"} commit -q -F "$TMP/msg" 2>&1); then
    echo "assumir: o commit foi recusado. Nada foi enviado:" >&2
    printf '%s\n' "$saida" >&2
    exit 1
  fi
  saida=$(git -C "$WT" push --porcelain origin "HEAD:refs/heads/$INTEG" 2>&1)
  cod=$?
  if [ "$cod" -eq 0 ]; then
    break
  fi
  case $saida in
    *'[rejected]'*)
      if [ "$tent" -lt 3 ]; then
        continue
      fi
      echo "assumir: origin/$INTEG mudou nas três tentativas; rode de novo." >&2
      exit 1
      ;;
  esac
  echo "assumir: o envio para origin/$INTEG falhou (branch protegido? grave dev_$N: $nome por PR e depois rode frentes.sh frente $PLANO $N --nome \"$nome\"):" >&2
  printf '%s\n' "$saida" >&2
  exit 1
done

desmonta_wt

# (9) Troca para o branch da frente, grava o registro e imprime o prompt.
if [ "$gravar" -eq 1 ]; then
  buscar || exit 1
fi
if git -C "$RAIZ" show-ref --verify --quiet "refs/heads/frente/$FRENTE"; then
  git -C "$RAIZ" checkout -q "frente/$FRENTE" > "$TMP/co.log" 2>&1 || {
    echo "assumir: não consegui trocar para frente/$FRENTE:" >&2
    sed -n '1,3p' "$TMP/co.log" >&2
    exit 1
  }
else
  git -C "$RAIZ" checkout -q --no-track -b "frente/$FRENTE" "refs/remotes/origin/$INTEG" > "$TMP/co.log" 2>&1 || {
    echo "assumir: não consegui criar frente/$FRENTE a partir de origin/$INTEG:" >&2
    sed -n '1,3p' "$TMP/co.log" >&2
    exit 1
  }
fi
(cd "$RAIZ" && sh "$CASCA" frente "$PLANO" "$N" --nome "$nome" > /dev/null 2> "$TMP/reg.err") || {
  echo "assumir: não consegui gravar o registro da frente:" >&2
  sed -n '1,3p' "$TMP/reg.err" >&2
  exit 1
}
cat "$TMP/prompt.md"
exit 0
