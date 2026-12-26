#!/bin/sh
# O prompt da frente (D14, D19): um arquivo por frente, gerado do plano por script, sempre igual.
# Chamado pela casca frentes.sh, que passa o subcomando ("prompts" ou "prompt") como primeiro argumento.
#
#   prompts <plano>                        grava <pasta do plano>/frente-<n>/prompt.md (n de 1 a devs) e o
#                                          <pasta do plano>/README.md (frentes/readme.sh), apaga o prompt
#                                          órfão e imprime os caminhos dos prompts; com devs 1, apaga os
#                                          prompts e o README gerado, "um dev só: sem prompt" e saída 0. Só
#                                          apaga o que o git guarda igual e não é link (por_que_fica), e não
#                                          grava nenhum texto se o caminho de um deles tiver link ou se um
#                                          deles tiver o que se perderia na troca (por_que_nao_troca)
#   prompts --conferir <plano>             não grava: 0 quando os prompts e o README são iguais ao gerado,
#                                          1 com uma linha por falha (prompt falta|velho|órfão, README
#                                          falta|velho|órfão); o órfão que o prompts não apaga só ganha aviso
#   prompt <alvo>                          imprime o prompt salvo; alvo: <plano>.<n>, T-NNN ou <n>
#
# Entradas do prompt, e só elas (item 13 de ## Contratos): o `verificar-plano.sh --dados` (devs,
# compartilhados e as tarefas com etapa, frente, refs, depende e escreve), a seção
# `## Orientação por frente` (objetivo:, da fundação:, cuidado:), a `integracao:` do convencoes.md e onde o
# plano mora (no git do projeto ou no ambiente à parte).
# Status, dev_<n>, comunicados e relógio não entram: a mesma entrada dá o mesmo byte.
#
# O README da pasta do plano (D20) sai do frentes/readme.sh, da mesma pasta, só do `--dados`: traz o
# dev_<n>, e por isso o `assumir` o gera de novo. O `assumir` também gera os prompts na hora e não
# confere os salvos: este `--conferir` é da montagem do plano.
#
# Portabilidade (Linux e macOS): POSIX sh e awk, LC_ALL=C (a ordem do sort e o awk iguais nos dois),
# valores passados ao awk por ENVIRON e por arquivo (o -v interpreta barras), a substituição do molde
# é literal (sem gsub, que trata & e \), sem `sed -i`, sem `readlink -f`, `mktemp` com molde, caminhos
# físicos (`pwd -P`).
set -u
LC_ALL=C
export LC_ALL

AQUI=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
SCRIPTS=$(CDPATH= cd -- "$AQUI/.." && pwd -P)
[ -f "$AQUI/comum.sh" ] || {
  echo "prompts.sh: falta o comum.sh ao lado dele; atualize o prumo por inteiro." >&2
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

uso() {
  echo "uso: frentes.sh prompts [--conferir] <plano>" >&2
  echo "     frentes.sh prompt <alvo>   (alvo: <plano>.<n>, T-NNN ou <n>)" >&2
  exit 2
}

# ---- argumentos ----
acao=gerar
alvo=""
case $sub in
  prompts)
    while [ $# -gt 0 ]; do
      case $1 in
        --conferir) acao=conferir ;;
        -*) uso ;;
        *)
          [ -z "$alvo" ] || uso
          alvo=$1
          ;;
      esac
      shift
    done
    [ -n "$alvo" ] || uso
    ;;
  prompt)
    acao=mostrar
    [ $# -eq 1 ] || uso
    case $1 in -*) uso ;; esac
    alvo=$1
    ;;
  *) uso ;;
esac

TMP=$(mktemp -d "${TMPDIR:-/tmp}/prumo-prompts.XXXXXX") || exit 1

RAIZ=$(git rev-parse --show-toplevel 2>/dev/null) && RAIZ=$(CDPATH= cd -- "$RAIZ" && pwd -P) || RAIZ=""
if [ -z "$RAIZ" ]; then
  echo "prompts: fora de um repositório git." >&2
  exit 2
fi

# O que o alvo diz de caminho, resolvido contra o diretório de quem chamou (antes do cd).
arg_plano=""
case $alvo in
  *.md)
    if [ -f "$alvo" ]; then
      arg_plano="$(CDPATH= cd -- "$(dirname -- "$alvo")" && pwd -P)/$(basename -- "$alvo")"
    fi
    ;;
esac
cd "$RAIZ" || exit 1

FRENTES_REL=$(rel "$SCRIPTS/frentes.sh")
VALIDADOR_REL=$(rel "$VALIDADOR")

# `integracao:` do convencoes.md (padrão desenv).
INTEG=$(integracao_de "$RAIZ")

# Acha o plano pelo nome (docs/plans/<nome>.md ou spec/features/<nome>.md); vazio se não existe.
achar_plano() {
  nm=${1%.md}
  for d in docs/plans spec/features; do
    if [ -f "$RAIZ/$d/$nm.md" ]; then
      printf '%s' "$RAIZ/$d/$nm.md"
      return 0
    fi
  done
  return 1
}

# Lê o plano pelo --dados do validador (o validador não se copia aqui). Define PLANO, PLANO_REL,
# PASTA_REL (a pasta do plano, irmã do .md), DEVS, COMPART e o arquivo $TMP/ord com as tarefas na
# ordem do grafo (etapa, depois id): id, título, etapa, frente, refs, depende, escreve, por tabulação.
carregar() {
  PLANO_ABS=$1
  PLANO_REL=$(rel "$PLANO_ABS")
  PLANO=$(basename -- "$PLANO_ABS")
  PLANO=${PLANO%.md}
  PASTA_REL=${PLANO_REL%.md}
  sh "$VALIDADOR" --dados "$PLANO_ABS" > "$TMP/dados" 2> /dev/null || return 1
  DEVS=$(awk -F'\t' '$1 == "devs" { print $2 }' "$TMP/dados")
  case $DEVS in "" | *[!0-9]*) DEVS=1 ;; esac
  ABERTO=$(awk -F'\t' '$1 == "aberto" { print $2 }' "$TMP/dados")
  COMPART=$(awk -F'\t' '$1 == "compartilhados" { print $2 }' "$TMP/dados")
  [ -n "$COMPART" ] || COMPART="-"
  awk -F'\t' '$1 == "tarefa" {
      printf "%08d\t%08d\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n", $4, substr($2, 3), $2, $3, $4, $5, $6, $7, $8
    }' "$TMP/dados" | sort | cut -f3- > "$TMP/ord"
  return 0
}

# ---- o molde (item 13). A linha do id vem primeiro (item 15, AC-947). O começo da linha diz quando ela
# sai, e o gerador fica com uma de cada par: "@junto@ " com o plano no git do projeto e "@aparte@ " com o
# plano no ambiente à parte (plano_a_parte); "@push@ " com a integração que recebe o envio e "@pr@ " com
# main ou master. A linha que leva os dois começa pelo de onde o plano mora: "@aparte@ @push@ ".
molde() {
  cat <<'EOF'
> id {frente} · plano [{plano}.md](../../{plano}.md) · tarefas {tarefas-ids} · gerado por `{frentes} prompts {plano}`: não edite

# Prompt da frente {frente}

Você executa só a frente {n} de {devs} do plano `{caminho}`. O plano é a fonte; isto é o recorte dele.

## Objetivo
{objetivo}

## O que a fundação entregou
{fundacao}

## Cuidado
{cuidado}

## Antes da primeira edição
@junto@ 1. Rode sempre `sh {frentes} assumir {frente}` (pode repetir: ele confere o dono em origin). Recusado, pare e diga ao dev o motivo.
@aparte@ 1. Rode sempre `sh {frentes} assumir {frente}` (pode repetir: ele confere o dono no servidor do ambiente). Recusado, pare e diga ao dev o motivo.
2. Trabalhe no branch `frente/{frente}`.
3. Do plano, leia só `## Contratos`, os blocos das suas tarefas com o `contexto` de cada uma, os `#### AC-` listados nos `refs` delas e as decisões `D` que o `contexto` citar. Nunca o plano inteiro.
@junto@ 4. Depois do `git fetch`, a próxima é a primeira de "Suas tarefas" que não está `[concluida]` e cujas dependências estão concluídas na `origin/{integracao}` ou no seu branch.
@aparte@ 4. Depois de `git fetch` e de `sh {frentes} comunicados`, que recebe o ambiente, a próxima é a primeira de "Suas tarefas" que não está `[concluida]` e cujas dependências estão concluídas no plano, com o código delas em `origin/{integracao}` ou no seu branch. O código de uma dependência se confere lendo no servidor o que ela entrega: `git show origin/{integracao}:<arquivo>`, com um arquivo do `escreve` dela.

## Suas tarefas, na ordem
{tarefas}

## Regras
- O `escreve` é previsão. Mude também o arquivo de fora dele que o AC ou o teste pedir, e diga no retorno. Não toque no arquivo de outra frente, no de tarefa que roda ao mesmo tempo, nem no de trava; o commit recusa arquivo de outra frente. AC, contrato e decisão do plano não mudam na execução. Nos compartilhados ({compartilhados}) escreva só na sua própria entrada, e, no plano, só no status das suas tarefas e na sua subseção `### Frente {n}`.
@junto@ - Um commit por tarefa, com o `T-NNN` na mensagem, só com a `prova` e o `verifica` dela verdes. A marca `[concluida]` e a sua linha na `## Execução` vão nesse mesmo commit, nunca num commit à parte. O rodapé `Plano:` e `Frente:` o hook do commit-msg grava: não o digite.
@aparte@ - Um commit de código por tarefa, só com a `prova` e o `verifica` dela verdes: `PRUMO_TAREFA=T-NNN git commit -m "<o que mudou, nas palavras do projeto>"`. A mensagem não leva plano, frente nem tarefa: o commit-msg recusa. A marca `[concluida]` e a sua linha na `## Execução` vão no plano, depois do envio do código. Retomando, a tarefa do `.git/prumo/mapa` com sha no HEAD já foi commitada: não refaça, só envie e marque.
@aparte@ - O achado menor da revisão, e o que você achar para arrumar fora da tarefa, vira linha na sua subseção `### Frente {n}` da `## Execução`, e não no `spec/estado.md`: num arquivo só para os dois, as linhas dão conflito. A linha entra no fim da etapa, com a marca: antes disso, o plano por salvar impede a sua pasta de receber o que o outro enviou.
@junto@ - Achou algo que toca arquivo, contrato ou regra de outra frente, bloqueie ou não: comunicar, com `sh {frentes} comunicar <frente|todas> "<achado com arquivo:linha, ou comando e saída>"` (o comando grava o `@<commit-base>` antes do texto, e o `arquivo:linha` vale nesse commit). Se o subcomando sair com o uso (ainda não existe), grave à mão no formato que o `Cuidado` traz, com o `@` da base, `git rev-parse --short "$(git merge-base HEAD origin/{integracao})"` depois de `git fetch origin {integracao}`. Não conserte o arquivo dela.
@aparte@ - Achou algo que toca arquivo, contrato ou regra de outra frente, bloqueie ou não: comunicar, com `sh {frentes} comunicar <frente|todas> "<achado com arquivo:linha, ou comando e saída>"` (o comando grava o `@<commit-base>` antes do texto, e o `arquivo:linha` vale nesse commit). O comando grava o recado e envia só ele. Se disser que não foi, o recado vai com o `ambiente salvar` e o `ambiente enviar` do fim da etapa. Não conserte o arquivo dela.
@junto@ - No começo de cada etapa: `git fetch`, `git rebase --autostash` na `origin/{integracao}` e `sh {frentes} comunicados`. Se o subcomando sair com o uso (ainda não existe), leia só a seção `## Comunicados` do plano, como está em `origin/{integracao}`.
@aparte@ - No começo de cada etapa: `git fetch`, `git rebase --autostash` na `origin/{integracao}` e `sh {frentes} comunicados`, que recebe o ambiente antes de mostrar.
@junto@ @push@ - No fim de cada etapa e logo depois de cada comunicado: `git fetch`, `git rebase --autostash` na `origin/{integracao}`, portão do projeto verde e `git push origin HEAD:{integracao}`, nunca `--force`. Conflito no rebase: quem integra junta as duas mudanças e roda a suíte. Se elas se contradizem, ou o arquivo é da outra frente, registre em `## Comunicados` e siga com outra tarefa.
@aparte@ @push@ - No fim de cada etapa, nesta ordem: `git fetch`, `git rebase --autostash` na `origin/{integracao}`, portão do projeto verde, `sh {frentes} faixa` (recusou: não envie, e diga ao dev) e `git push origin HEAD:{integracao}`, nunca `--force`; comunique o que houver antes de marcar: com todas marcadas, o `comunicar` recusa; só então a marca `[concluida]`, a sua linha na `## Execução`, `npx @bsdesenv/prumo ambiente salvar` e `npx @bsdesenv/prumo ambiente enviar`. Numa frente, o envio do ambiente vem depois do envio do código, e não a cada commit. Conflito no rebase: quem integra junta as duas mudanças e roda a suíte. Se elas se contradizem, ou o arquivo é da outra frente, registre em `## Comunicados` e siga com outra tarefa.
@junto@ @pr@ - No fim de cada etapa e logo depois de cada comunicado: `git fetch`, `git rebase --autostash` na `origin/{integracao}` e portão do projeto verde. Não envie para `{integracao}`: envie o seu branch e abra um PR; o merge é do dono. Conflito no rebase: quem integra junta as duas mudanças e roda a suíte. Se elas se contradizem, ou o arquivo é da outra frente, registre em `## Comunicados` e siga com outra tarefa.
@aparte@ @pr@ - No fim de cada etapa, nesta ordem: `git fetch`, `git rebase --autostash` na `origin/{integracao}`, portão do projeto verde, `sh {frentes} faixa` (recusou: não envie, e diga ao dev) e `git push origin HEAD:refs/heads/<assunto>`, em que `<assunto>` diz o que mudou, nas palavras do projeto, sem plano nem frente no nome; abra um PR, também sem eles no título; comunique o que houver antes de marcar: com todas marcadas, o `comunicar` recusa; só então a marca `[concluida]`, a sua linha na `## Execução`, `npx @bsdesenv/prumo ambiente salvar` e `npx @bsdesenv/prumo ambiente enviar`. Não envie para `{integracao}`: o merge é do dono. Numa frente, o envio do ambiente vem depois do envio do código, e não a cada commit. Conflito no rebase: quem integra junta as duas mudanças e roda a suíte. Se elas se contradizem, ou o arquivo é da outra frente, registre em `## Comunicados` e siga com outra tarefa.
- Dependência da fundação que ainda não está em `origin/{integracao}`: não faça a tarefa, siga nas que não dependem dela e diga ao dev o que espera.
- Merge na `main`, tag, publicação e mudança no que `## Contratos`, um `AC-` ou uma decisão `D` fixam são do dono: pare e pergunte.
- Dúvida que o plano não responde: pergunte ao dev, não escolha por conta própria.

## Pronto quando
@junto@ @push@ Suas tarefas estão `[concluida]`, `sh {validador} {caminho}` sai 0, o portão do projeto está verde, o trabalho está em `origin/{integracao}` e a sua subseção de `## Execução` diz o que foi feito e o que ficou.
@aparte@ @push@ Suas tarefas estão `[concluida]`, `sh {validador} {caminho}` sai 0, o portão do projeto está verde, o trabalho está em `origin/{integracao}`, a sua subseção de `## Execução` diz o que foi feito e o que ficou e `npx @bsdesenv/prumo ambiente estado` não mostra nada por enviar.
@junto@ @pr@ Suas tarefas estão `[concluida]`, `sh {validador} {caminho}` sai 0, o portão do projeto está verde, o trabalho está num PR para `{integracao}` e a sua subseção de `## Execução` diz o que foi feito e o que ficou.
@aparte@ @pr@ Suas tarefas estão `[concluida]`, `sh {validador} {caminho}` sai 0, o portão do projeto está verde, o trabalho está num PR para `{integracao}`, a sua subseção de `## Execução` diz o que foi feito e o que ficou e `npx @bsdesenv/prumo ambiente estado` não mostra nada por enviar.
EOF
}

# orientacao <n>: extrai de `## Orientação por frente` → `### Frente <n>` os campos objetivo:,
# da fundação: e cuidado: para $TMP/o/<n>.objetivo|fundacao|cuidado (só os que existem e têm texto).
# O valor é o resto da linha e as linhas seguintes, até o próximo campo ou título.
orientacao() {
  mkdir -p "$TMP/o"
  P_DIR="$TMP/o" awk -v n="$1" '
    function trim(s) { sub(/^[ \t\n]+/, "", s); sub(/[ \t\n]+$/, "", s); return s }
    BEGIN { sec = 0; fr = 0; campo = "" }
    { sub(/\r$/, "") }
    /^## / { sec = (index($0, "## Orientação por frente") == 1); fr = 0; campo = ""; next }
    /^### / { fr = (sec && ($0 ~ ("^### Frente[ \t]+" n "[ \t]*$"))); campo = ""; next }
    sec && fr {
      t = $0
      if (sub(/^objetivo:[ \t]*/, "", t)) { campo = "objetivo"; v[campo] = t; tem[campo] = 1; next }
      t = $0
      if (sub(/^da fundação:[ \t]*/, "", t)) { campo = "fundacao"; v[campo] = t; tem[campo] = 1; next }
      t = $0
      if (sub(/^cuidado:[ \t]*/, "", t)) { campo = "cuidado"; v[campo] = t; tem[campo] = 1; next }
      if (campo != "") v[campo] = v[campo] "\n" $0
    }
    END {
      nc = split("objetivo fundacao cuidado", cs, " ")
      for (i = 1; i <= nc; i++) {
        c = cs[i]
        if (c in tem) {
          x = trim(v[c])
          if (x != "") print x > (ENVIRON["P_DIR"] "/" n "." c)
        }
      }
    }' "$PLANO_ABS"
}

# gerar_frente <n>: escreve o prompt da frente em $TMP/ger/<n>.md. Falta de orientação: mensagem
# no stderr e retorno 1.
gerar_frente() {
  gn=$1
  gf="$PLANO.$gn"
  mkdir -p "$TMP/ger"
  rm -f "$TMP/o/$gn.objetivo" "$TMP/o/$gn.fundacao" "$TMP/o/$gn.cuidado"
  orientacao "$gn"
  gfalta=0
  for par in "objetivo:objetivo" "fundacao:da fundação" "cuidado:cuidado"; do
    parq=${par%%:*}
    parc=${par#*:}
    if [ ! -s "$TMP/o/$gn.$parq" ]; then
      echo "frente $gf: falta $parc: em ## Orientação por frente, ### Frente $gn" >&2
      gfalta=1
    fi
  done
  [ "$gfalta" -eq 0 ] || return 1

  # As tarefas da frente: a lista da linha do id e os blocos de "Suas tarefas".
  ids=$(awk -F'\t' -v n="$gn" '$4 == n { printf "%s%s", (c++ ? ", " : ""), $1 }' "$TMP/ord")
  awk -F'\t' -v n="$gn" '
    { id[NR] = $1; ti[NR] = $2; et[NR] = $3; fr[NR] = $4; rf[NR] = $5; dp[NR] = $6; es[NR] = $7; fid[$1] = $4; N = NR }
    END {
      primeiro = 1
      for (i = 1; i <= N; i++) if (fr[i] == n) {
        if (!primeiro) print ""
        primeiro = 0
        print "### " id[i] " · etapa " et[i] " · " ti[i]
        print "- critérios: " rf[i]
        out = "-"
        if (dp[i] != "-" && dp[i] != "") {
          m = split(dp[i], ds, /,[ \t]*/)
          out = ""
          for (k = 1; k <= m; k++) {
            x = ds[k]
            if (!(x in fid)) lab = x
            else if (fid[x] == "0") lab = x " (fundação)"
            else if (fid[x] == n) lab = x " (sua)"
            else lab = x " (frente " fid[x] ")"
            out = out (k > 1 ? ", " : "") lab
          }
        }
        print "- depende de: " out
        print "- escreve: " es[i]
      }
    }' "$TMP/ord" > "$TMP/tarefas.$gn"

  molde > "$TMP/molde"
  case $INTEG in main | master) modo=pr ;; *) modo=push ;; esac
  if plano_a_parte "$PLANO_REL"; then casa=aparte; else casa=junto; fi
  P_FRENTE=$gf P_PLANO=$PLANO P_N=$gn P_DEVS=$DEVS P_CAMINHO=$PLANO_REL P_FRENTES=$FRENTES_REL \
    P_VALIDADOR=$VALIDADOR_REL P_INTEG=$INTEG P_COMP=$COMPART P_IDS=$ids P_MODO=$modo P_CASA=$casa \
    F_OBJ="$TMP/o/$gn.objetivo" F_FUN="$TMP/o/$gn.fundacao" F_CUI="$TMP/o/$gn.cuidado" F_TAR="$TMP/tarefas.$gn" \
    awk '
      function troca(s, de, para,   r, i) {
        r = ""
        while ((i = index(s, de)) > 0) { r = r substr(s, 1, i - 1) para; s = substr(s, i + length(de)) }
        return r s
      }
      function arq(f,   l) { while ((getline l < f) > 0) print l; close(f) }
      {
        l = $0
        if (sub(/^@junto@ /, "", l)) { if (ENVIRON["P_CASA"] != "junto") next }
        else if (sub(/^@aparte@ /, "", l)) { if (ENVIRON["P_CASA"] != "aparte") next }
        if (sub(/^@push@ /, "", l)) { if (ENVIRON["P_MODO"] != "push") next }
        else if (sub(/^@pr@ /, "", l)) { if (ENVIRON["P_MODO"] != "pr") next }
        if (l == "{objetivo}") { arq(ENVIRON["F_OBJ"]); next }
        if (l == "{fundacao}") { arq(ENVIRON["F_FUN"]); next }
        if (l == "{cuidado}") { arq(ENVIRON["F_CUI"]); next }
        if (l == "{tarefas}") { arq(ENVIRON["F_TAR"]); next }
        l = troca(l, "{tarefas-ids}", ENVIRON["P_IDS"])
        l = troca(l, "{compartilhados}", ENVIRON["P_COMP"])
        l = troca(l, "{validador}", ENVIRON["P_VALIDADOR"])
        l = troca(l, "{integracao}", ENVIRON["P_INTEG"])
        l = troca(l, "{frentes}", ENVIRON["P_FRENTES"])
        l = troca(l, "{caminho}", ENVIRON["P_CAMINHO"])
        l = troca(l, "{frente}", ENVIRON["P_FRENTE"])
        l = troca(l, "{plano}", ENVIRON["P_PLANO"])
        l = troca(l, "{devs}", ENVIRON["P_DEVS"])
        l = troca(l, "{n}", ENVIRON["P_N"])
        print l
      }' "$TMP/molde" > "$TMP/ger/$gn.md"
  return 0
}

# O plano (ou a pasta dele) está ignorado pelo git? 0 quando sim. O que mora no ambiente à parte é
# ignorado no git do código por desenho.
plano_ignorado() {
  plano_a_parte "$PLANO_REL" && return 1
  git -C "$RAIZ" check-ignore -q -- "$PLANO_REL" && return 0
  git -C "$RAIZ" check-ignore -q -- "$PASTA_REL/README.md" 2> /dev/null && return 0
  git -C "$RAIZ" check-ignore -q -- "$PASTA_REL/frente-1/prompt.md" 2> /dev/null && return 0
  return 1
}

# Os órfãos: frente-<n>/prompt.md com <n> numérico fora de 1 a devs, dentro da pasta do plano. Com um dev só não há
# prompt: todos sobram, e o README que o prompts gerou (abre com a marca dele) com eles.
listar_orfaos() {
  for of in "$RAIZ/$PASTA_REL"/frente-*/prompt.md; do
    [ -f "$of" ] || continue
    od=$(basename -- "$(dirname -- "$of")")
    on=${od#frente-}
    case $on in "" | *[!0-9]*) continue ;; esac
    oi=1
    oesperado=0
    while [ "$DEVS" -gt 1 ] && [ "$oi" -le "$DEVS" ]; do
      [ "$on" = "$oi" ] && oesperado=1
      oi=$((oi + 1))
    done
    [ "$oesperado" -eq 1 ] || printf '%s\n' "$of"
  done
  rs="$RAIZ/$PASTA_REL/README.md"
  [ "$DEVS" -lt 2 ] && [ -f "$rs" ] && readme_gerado "$rs" || return 0
  printf '%s\n' "$rs"
}

# readme_gerado <arquivo>: a primeira linha é a marca do gerador, com o id que for (o plano pode ter mudado de nome);
# sem ela, o README é da pessoa.
readme_gerado() {
  case $(head -n 1 "$1" | tr -d '\r') in
    "> id "*" · plano "*" prompts "*": não edite") return 0 ;;
  esac
  return 1
}

# o_git_tem <caminho a partir de $RAIZ>: o git que guarda o arquivo (o do projeto, ou o ambiente) tem o que está nele.
o_git_tem() {
  if plano_a_parte "$1"; then pgit=do_ambiente; else pgit=git; fi
  # como o git o gravaria, ou byte a byte: o texto guardado com CRLF, com autocrlf=true, só bate pelo segundo
  pg=$($pgit rev-parse -q --verify "HEAD:$1") &&
    { [ "$pg" = "$($pgit hash-object --path="$1" -- "$1")" ] || [ "$pg" = "$(git hash-object --no-filters -- "$1")" ]; }
}

# O registro dos textos gravados: prumo-textos, no git-dir do projeto (um por worktree, como o prumo-frente), uma linha
# "<git hash-object --no-filters>\t<caminho>" por caminho. A linha fica quando a frente sai do plano: ela só deixa
# trocar o arquivo que continua igual ao que o prompts gravou.
registrar_textos() {
  for salvo; do
    printf '%s\t%s\n' "$(git hash-object --no-filters -- "$salvo")" "$salvo"
  done > "$TMP/textos"
  [ -f "$REG" ] || : > "$REG"
  awk -F'\t' 'NR == FNR { novo[$2] = 1; print; next } !($2 in novo)' "$TMP/textos" "$REG" > "$REG.novo.$$" &&
    mv -f "$REG.novo.$$" "$REG"
}

# por_que_nao_troca <caminho> <texto novo>: o prompts só troca o arquivo quando nada se perde: ele o gravou e ninguém
# editou, ou o git o guarda. Imprime o motivo e o que fazer; nada, quando pode gravar. O assumir grava numa cópia
# temporária do que está no git, e diz qual em PRUMO_COPIA_TEMPORARIA (só vale quando é a raiz em que o prompts
# roda): lá só o README da pessoa se recusa, e nenhum órfão sai.
por_que_nao_troca() {
  [ -f "$RAIZ/$1" ] && ! cmp -s "$2" "$RAIZ/$1" || return 0
  case $1 in
    */README.md)
      if ! readme_gerado "$RAIZ/$1"; then
        echo "é seu (não tem a linha do gerador). Mude o nome dele e rode de novo."
        return 0
      fi
      ;;
  esac
  [ "${PRUMO_COPIA_TEMPORARIA:-}" != "$RAIZ" ] || return 0
  [ -f "$REG" ] && grep -qxF -- "$(git hash-object --no-filters -- "$1")$(printf '\t')$1" "$REG" && return 0
  o_git_tem "$1" && return 0
  echo "tem mudança que o git ainda não guarda. Salve (commit, ou npx @bsdesenv/prumo ambiente salvar) ou mude o nome dele, e rode de novo."
}

# por_que_fica <caminho a partir de $RAIZ>: o prompts só apaga o que o git que guarda o arquivo (o do projeto, ou o
# ambiente) tem igual, e que não é link nem está numa pasta que é link. Imprime o motivo do que fica; nada, se sai.
por_que_fica() {
  if link_no_caminho "$1" > /dev/null; then
    echo "é um link, ou está numa pasta que é link. Confira e apague à mão, se for o caso."
    return 0
  fi
  o_git_tem "$1" ||
    echo "o git ainda não guarda o que está nele. Commite ou salve no ambiente e rode de novo, ou apague-o."
}

# tratar_orfaos: o órfão que fica ganha o aviso com o motivo; o que pode sair é apagado, ou, no --conferir, acusado
# (falhas=1). O que o comando não apaga não reprova a conferência.
tratar_orfaos() {
  listar_orfaos > "$TMP/orfaos"
  while IFS= read -r o; do
    [ -n "$o" ] || continue
    _o_rel=$(rel "$o")
    case $o in */README.md) _o_nome=README ;; *) _o_nome=prompt ;; esac
    _o_motivo=$(por_que_fica "$_o_rel")
    if [ -n "$_o_motivo" ]; then
      echo "prompts: o $_o_rel fica: $_o_motivo" >&2
      continue
    fi
    if [ "$acao" = "conferir" ]; then
      echo "$_o_nome órfão: $_o_rel. Rode: $FRENTES_REL prompts $PLANO"
      falhas=1
      continue
    fi
    if plano_a_parte "$_o_rel"; then
      _o_saida=$(amb salvar --apagar "$_o_rel" 2>&1) || { echo "prompts: o $_o_nome órfão $_o_rel não saiu do ambiente: $_o_saida" >&2; exit 1; }
    else
      rm -f "$o"
    fi
    rmdir "$(dirname -- "$o")" 2> /dev/null || true
    echo "prompts: $_o_nome órfão apagado: $_o_rel" >&2
  done < "$TMP/orfaos"
}

# gerar_todos: gera os prompts de 1 a devs; se algum falta orientação, diz todos e retorna 1.
gerar_todos() {
  gi=1
  gerro=0
  while [ "$gi" -le "$DEVS" ]; do
    gerar_frente "$gi" || gerro=1
    gi=$((gi + 1))
  done
  return "$gerro"
}

# gerar_readme: escreve o README do plano em $TMP/ger/README.md (frentes/readme.sh, só do --dados).
gerar_readme() {
  mkdir -p "$TMP/ger"
  sh "$AQUI/readme.sh" "$planof" > "$TMP/ger/README.md" || return 1
  [ -s "$TMP/ger/README.md" ] || return 1
  return 0
}

# imprimir_prompt <n>: o arquivo salvo, ou "prompt falta" e saída 1.
imprimir_prompt() {
  pp="$PASTA_REL/frente-$1/prompt.md"
  if [ ! -f "$RAIZ/$pp" ]; then
    echo "prompt falta: $pp. Rode: $FRENTES_REL prompts $PLANO" >&2
    exit 1
  fi
  cat "$RAIZ/$pp"
  exit 0
}

# ---- prompt <alvo> ----
if [ "$acao" = "mostrar" ]; then
  # Os planos abertos com devs 2 ou mais, da pasta dos planos (só o primeiro nível).
  : > "$TMP/abertos"
  for d in docs/plans spec/features; do
    for f in "$RAIZ/$d"/*.md; do
      [ -f "$f" ] || continue
      carregar "$f" || continue
      [ "$ABERTO" = "sim" ] && [ "$DEVS" -ge 2 ] && printf '%s\n' "$f" >> "$TMP/abertos"
    done
  done
  case $alvo in
    *[!0-9]* | "") ;;
    *)
      n=$((alvo + 0))
      : > "$TMP/cands"
      while IFS= read -r f; do
        carregar "$f" || continue
        [ "$n" -ge 1 ] && [ "$n" -le "$DEVS" ] && printf '%s\t%s\n' "$f" "$PLANO.$n" >> "$TMP/cands"
      done < "$TMP/abertos"
      nc=$(wc -l < "$TMP/cands" | tr -d ' ')
      if [ "$nc" -eq 0 ]; then
        echo "prompt: nenhum plano aberto tem a frente $alvo." >&2
        exit 2
      fi
      if [ "$nc" -gt 1 ]; then
        echo "prompt: a frente $alvo existe em mais de um plano aberto; diga <plano>.<n>:" >&2
        cut -f2 "$TMP/cands" >&2
        exit 2
      fi
      f=$(cut -f1 "$TMP/cands")
      carregar "$f"
      imprimir_prompt "$n"
      ;;
  esac
  case $alvo in
    T-[0-9]*)
      achou=""
      while IFS= read -r f; do
        carregar "$f" || continue
        fr=$(awk -F'\t' -v id="$alvo" '$1 == id { print $4; exit }' "$TMP/ord")
        if [ -n "$fr" ]; then
          achou=$f
          break
        fi
      done < "$TMP/abertos"
      if [ -z "$achou" ]; then
        echo "prompt: $alvo não é tarefa de plano aberto com devs 2 ou mais." >&2
        exit 2
      fi
      case $fr in
        "" | - | 0)
          echo "prompt: $alvo é da fundação (frente 0), que não tem prompt." >&2
          exit 2
          ;;
      esac
      imprimir_prompt "$fr"
      ;;
    *.[0-9]*)
      pn=${alvo%.*}
      fn=${alvo##*.}
      case $fn in "" | *[!0-9]*) uso ;; esac
      f=$(achar_plano "$pn") || {
        echo "prompt: plano não encontrado: $pn" >&2
        exit 2
      }
      carregar "$f" || {
        echo "prompt: $pn não tem bloco plano legível." >&2
        exit 2
      }
      if [ "$DEVS" -lt 2 ]; then
        echo "prompt: $pn tem um dev só: sem prompt." >&2
        exit 2
      fi
      if [ "$fn" -lt 1 ] || [ "$fn" -gt "$DEVS" ]; then
        echo "prompt: $alvo fora do intervalo: 1 a $DEVS." >&2
        exit 2
      fi
      imprimir_prompt "$((fn + 0))"
      ;;
  esac
  echo "prompt: alvo não entendido: $alvo (use <plano>.<n>, T-NNN ou <n>)." >&2
  exit 2
fi

# ---- prompts <plano> [--conferir] ----
if [ -n "$arg_plano" ]; then
  planof=$arg_plano
else
  planof=$(achar_plano "$alvo") || {
    echo "prompts: plano não encontrado: $alvo" >&2
    exit 2
  }
fi
carregar "$planof" || {
  echo "prompts: $PLANO_REL não tem bloco plano legível nem ordem de etapas: rode sh $VALIDADOR_REL $PLANO_REL." >&2
  exit 1
}

if [ "$DEVS" -lt 2 ]; then
  falhas=0
  plano_ignorado || tratar_orfaos
  [ "$falhas" -eq 0 ] && echo "um dev só: sem prompt"
  exit "$falhas"
fi

if plano_ignorado; then
  if [ "$acao" = "conferir" ]; then
    echo "plano fora do git: sem conferência de prompt"
    exit 0
  fi
  echo "prompts: a pasta do plano precisa ser versionada: $PLANO_REL (ou $PASTA_REL/) está ignorado pelo git." >&2
  exit 1
fi

case $acao in
  conferir)
    gerar_todos || exit 1
    falhas=0
    i=1
    while [ "$i" -le "$DEVS" ]; do
      salvo="$PASTA_REL/frente-$i/prompt.md"
      if [ ! -f "$RAIZ/$salvo" ]; then
        echo "prompt falta: $salvo. Rode: $FRENTES_REL prompts $PLANO"
        falhas=1
      elif ! cmp -s "$TMP/ger/$i.md" "$RAIZ/$salvo"; then
        echo "prompt velho: $salvo. Rode: $FRENTES_REL prompts $PLANO"
        falhas=1
      fi
      i=$((i + 1))
    done
    tratar_orfaos
    gerar_readme || exit 1
    salvo="$PASTA_REL/README.md"
    if [ ! -f "$RAIZ/$salvo" ]; then
      echo "README falta: $salvo. Rode: $FRENTES_REL prompts $PLANO"
      falhas=1
    elif ! readme_gerado "$RAIZ/$salvo"; then
      echo "prompts: o $salvo é seu (não tem a linha do gerador): a divisão está sem README gerado." >&2
    elif ! cmp -s "$TMP/ger/README.md" "$RAIZ/$salvo"; then
      echo "README velho: $salvo. Rode: $FRENTES_REL prompts $PLANO"
      falhas=1
    fi
    exit "$falhas"
    ;;
esac

# gerar: tudo ou nada (se a orientação de uma frente falta, ou o README não sai, nada se grava)
gerar_todos || exit 1
gerar_readme || exit 1
# Nada se grava através de link, e todos os caminhos são conferidos antes do primeiro: a divisão não fica pela metade.
set -- "$PASTA_REL/README.md"
i=1
while [ "$i" -le "$DEVS" ]; do
  set -- "$@" "$PASTA_REL/frente-$i/prompt.md"
  i=$((i + 1))
done
for salvo; do
  if link=$(link_no_caminho "$salvo"); then
    echo "prompts: $link é um link, e o prompts não grava através de link (nada foi gravado). Tire o link e rode de novo: $FRENTES_REL prompts $PLANO" >&2
    exit 1
  fi
done
# Nem por cima do que a pessoa escreveu: havendo um arquivo que não se troca, nada é gravado.
REG=$(git rev-parse --git-path prumo-textos) || exit 1
: > "$TMP/recusas"
for salvo; do
  case $salvo in
    */README.md) novo=$TMP/ger/README.md ;;
    *) novo=${salvo%/prompt.md} && novo=$TMP/ger/${novo##*/frente-}.md ;;
  esac
  motivo=$(por_que_nao_troca "$salvo" "$novo")
  [ -z "$motivo" ] || printf '  %s: %s\n' "$salvo" "$motivo" >> "$TMP/recusas"
done
if [ -s "$TMP/recusas" ]; then
  echo "prompts: não gravei nada, para não passar por cima do que você escreveu:" >&2
  cat "$TMP/recusas" >&2
  exit 1
fi
i=1
while [ "$i" -le "$DEVS" ]; do
  salvo="$PASTA_REL/frente-$i/prompt.md"
  if [ ! -f "$RAIZ/$salvo" ] || ! cmp -s "$TMP/ger/$i.md" "$RAIZ/$salvo"; then
    mkdir -p "$RAIZ/$PASTA_REL/frente-$i" || exit 1
    cat "$TMP/ger/$i.md" > "$RAIZ/$salvo" || exit 1
  fi
  echo "$salvo"
  i=$((i + 1))
done
salvo="$PASTA_REL/README.md"
if [ ! -f "$RAIZ/$salvo" ] || ! cmp -s "$TMP/ger/README.md" "$RAIZ/$salvo"; then
  cat "$TMP/ger/README.md" > "$RAIZ/$salvo" || exit 1
fi
registrar_textos "$@"
[ "${PRUMO_COPIA_TEMPORARIA:-}" = "$RAIZ" ] || tratar_orfaos
exit 0
