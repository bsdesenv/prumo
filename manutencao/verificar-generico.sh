#!/bin/sh
# Trava de genérico, só do kit (não vai aos projetos): nada de outro projeto nem dado pessoal entra na
# árvore, na mensagem de commit nem no histórico que o pacote leva. Três camadas:
#  - padrões, sem lista, que valem também no CI: e-mail fora de domínio de exemplo, pasta pessoal com
#    nome de usuário (/home/<nome>/, /Users/<nome>/, C:\Users\<nome>), pasta de projeto no servidor
#    (/var/www/<pasta>), segredo (chave de nuvem, token do GitHub e do npm, chave privada, JWT,
#    senha dentro de URL), dado pessoal (CPF, CNPJ, celular) e domínio de órgão público (.gov.br,
#    .edu.br, .jus.br...); na mensagem, também a marca de ferramenta de IA;
#  - termos de uma lista local, fora do repositório, porque lista dentro do kit seria o próprio
#    vazamento: uma ERE por linha, sem diferença de caixa, e # comenta. Ela é apontada só pela chave
#    `git config prumo.termos <arquivo>`. Sem a chave, com caminho inexistente, ilegível ou sem linha
#    útil, a trava recusa (saída 2): nenhum modo confere pela metade;
#  - os projetos vizinhos, com a lista e o `git config prumo.vizinhos PASTA`: cada pasta de PASTA
#    (menos o próprio kit e os worktrees dele), cada grupo e repositório dos remotos dela e o nome do composer.json e do
#    package.json tem de casar um termo da lista, ou estar declarado na lista com a linha
#    `# genérico: nome` (palavra comum, que barraria o texto do kit). Projeto novo ao lado do kit barra o commit
#    e o push até entrar na lista: a lista não depende de alguém lembrar.
# Exceção legítima mora em verificar-generico.permitidos, na raiz do repositório:
# <arquivo, aceita glob>:<ERE do trecho permitido>. Só o trecho que a ERE casa sai da linha; o resto
# passa de novo pela busca, e o que estiver ao lado do trecho continua acusado. ERE que casa a linha
# vazia, ou com .* na ponta, isentaria a linha inteira e barra com 2. Esse arquivo passa pela camada de
# termos: nenhum termo pode estar nele. A exceção de termo não fica no repositório: vai à lista local,
# em linhas `permitido:<glob>:<ERE>`, validadas como as do arquivo.
#
# Uso, de dentro do repositório:
#   sh manutencao/verificar-generico.sh                      a árvore que vai ao commit (o índice)
#   sh manutencao/verificar-generico.sh --mensagem ARQUIVO   uma mensagem de commit, como o git a entrega
#                                         ao commit-msg: sem as linhas # e sem o que vem depois da tesoura
#   sh manutencao/verificar-generico.sh --mensagem-crua ARQUIVO  uma mensagem como foi guardada (a de cada
#                                         commit da faixa e o corpo da tag): nenhuma linha fica de fora
#   sh manutencao/verificar-generico.sh --commits FAIXA...   a mensagem e a árvore de cada commit da faixa
#                                         (argumentos do git rev-list; o CI, a cada push, e o pre-push)
#   sh manutencao/verificar-generico.sh --commit REV         a árvore de um commit
#   sh manutencao/verificar-generico.sh --historico [PASTA]  cada versão de peça que o pacote leva em
#                                         PASTA/objetos (padrão: historico/), no caminho de origem dela
#   sh manutencao/verificar-generico.sh --tem-lista          sai 0 se a lista de termos é usável, 2 se não;
#                                         não imprime nada
# PRUMO_SO_PADROES=1 confere só os padrões, sem a lista, e só vale no CI de pull request
# (GITHUB_ACTIONS=true e GITHUB_EVENT_NAME=pull_request).
# Sai 0 sem achado; 1 com achado, um por linha (arquivo:linha: motivo: trecho; no histórico, o arquivo é
# origem@hash; na faixa, a linha começa pelo commit); 2 quando não consegue conferir, porque trava que
# falha barra. O commit que leva o trecho o publica mesmo que o seguinte o tire: por isso a faixa confere
# a árvore de cada commit, e não só a do topo.

set -u

falhar() { printf 'verificar-generico: %s\n' "$1" >&2; exit 2; }

eu="$(cd "$(dirname "$0")" && pwd)/$(basename "$0")"
chamada=$PWD
raiz=$(git rev-parse --show-toplevel 2>/dev/null) || falhar "fora de um repositório git"
cd "$raiz" || falhar "não entrou em $raiz"

PERMITIDOS=verificar-generico.permitidos
SEP=$(printf '\001')  # delimitador do sed que nenhuma ERE da exceção usa
TAB=$(printf '\t')
EMAIL='[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}'
PASTA='(/home|/Users)/[A-Za-z0-9._-]+/|[A-Za-z]:\\Users\\[A-Za-z0-9._-]+'
MARCA='^co-authored-by:.*(claude|anthropic|opencode)|generated with .*(claude code|opencode)'
SERVIDOR='/var/www/[A-Za-z0-9._-]+'
SEGREDO='AKIA[0-9A-Z]{16}|(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{22,}|npm_[A-Za-z0-9]{36}|-----BEGIN [A-Z ]*PRIVATE KEY-----|xox[baprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35}|sk_live_[0-9A-Za-z]{24,}|sk-ant-[A-Za-z0-9_-]{20,}|sk-(proj-)?[A-Za-z0-9]{32,}|eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}|[a-z][a-z0-9+.-]*://[^[:space:]/:@]+:[^[:space:]/@]+@'
# CPF, CNPJ e celular, com o que vem antes e depois fora de outro número.
PESSOAL='(^|[^0-9])[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}([^0-9]|$)|(^|[^0-9])[0-9]{2}\.[0-9]{3}\.[0-9]{3}/[0-9]{4}-[0-9]{2}([^0-9]|$)|(^|[^0-9])\(?[0-9]{2}\)? ?9[0-9]{4}-[0-9]{4}([^0-9]|$)'
ORGAO='[A-Za-z0-9-]+\.(gov|edu|jus|leg|mil|mp|def)\.br'
# RFC 2606 e 6761: o domínio de exemplo nunca é de alguém.
EXEMPLO='(^|\.)(example\.(com|org|net)|example|test|invalid|localhost)$'

modo=arvore
crua=0  # 1 na mensagem guardada: o filtro de comentário e de tesoura é só da que o git entrega ao commit-msg
case "${1:-}" in
  --mensagem) [ -r "${2:-}" ] || falhar "uso: sh manutencao/verificar-generico.sh --mensagem ARQUIVO"; modo=mensagem ;;
  --mensagem-crua) [ -r "${2:-}" ] || falhar "uso: sh manutencao/verificar-generico.sh --mensagem-crua ARQUIVO"; modo=mensagem; crua=1 ;;
  --commits) [ -n "${2:-}" ] || falhar "uso: sh manutencao/verificar-generico.sh --commits FAIXA..."; modo=commits ;;
  --commit)
    [ -n "${2:-}" ] || falhar "uso: sh manutencao/verificar-generico.sh --commit REV"
    rev=$(git rev-parse -q --verify "$2^{commit}") || falhar "o commit não se lê: $2"
    modo=commit ;;
  --historico)
    modo=historico
    pasta=${2:-$raiz/historico}
    case $pasta in /*) ;; *) pasta=$chamada/$pasta ;; esac
    [ -f "$pasta/pecas.json" ] || falhar "sem $pasta/pecas.json: rode python3 manutencao/gerar-historico.py antes" ;;
  --tem-lista) modo=tem-lista ;;
  '') ;;
  *) falhar "uso: sh manutencao/verificar-generico.sh [--mensagem ARQUIVO | --mensagem-crua ARQUIVO | --commits FAIXA... | --commit REV | --historico [PASTA] | --tem-lista]" ;;
esac
# O --tem-lista responde só pelo código de saída: o que a trava diria a seguir não aparece.
[ "$modo" = tem-lista ] && exec 2> /dev/null

tmp=$(mktemp -d) || falhar "sem pasta temporária"
trap 'rm -rf "$tmp"' EXIT
: > "$tmp/achados"
: > "$tmp/regras_lista"

# O modo só padrões: só no CI de pull request, e nele a lista não é lida.
so_padroes=0
if [ "${PRUMO_SO_PADROES:-}" = 1 ] && [ "$modo" != tem-lista ]; then
  [ "${GITHUB_ACTIONS:-}" = true ] && [ "${GITHUB_EVENT_NAME:-}" = pull_request ] \
    || falhar "PRUMO_SO_PADROES só vale no CI de pull request"
  so_padroes=1
  # Nos commits de uma faixa, quem diz isto é cada commit (o pai o repassa pelo erro).
  [ "$modo" = commits ] || printf 'verificar-generico: modo só padrões (PRUMO_SO_PADROES=1); a lista não foi usada\n' >&2
fi

# A lista de termos: só a chave prumo.termos. Sem ela, com caminho inexistente, ilegível ou sem linha útil,
# a trava não roda e recusa. A linha `permitido:` não conta como termo.
lista=$(git config --type=path --get prumo.termos 2>/dev/null)
lista_lida() {
  [ -n "$lista" ] && [ -f "$lista" ] && [ -r "$lista" ] || return 1
  awk -v T="$TAB" '
    /^[[:space:]]*#/ { next }
    /^[[:space:]]*$/ { next }
    /^[[:space:]]*permitido:/ { next }
    { print NR T $0 }' "$lista" > "$tmp/termos_n" 2> /dev/null || return 1
  cut -f2- "$tmp/termos_n" > "$tmp/termos"
  [ -s "$tmp/termos" ]
}

# As exceções de termo: as linhas permitido:<glob>:<ERE> da lista. Em $tmp/permitidos_n, cada uma com o
# número da linha (N<TAB>glob:ERE); em $tmp/regras_lista, só glob:ERE, para o trecho.
permitidos_da_lista() {
  awk -v T="$TAB" '
    /^[[:space:]]*permitido:/ { sub(/^[[:space:]]*permitido:/, ""); print NR T $0 }' "$lista" > "$tmp/permitidos_n" 2> /dev/null || return 1
  cut -f2- "$tmp/permitidos_n" > "$tmp/regras_lista"
}

# Uma exceção, de qualquer fonte, validada do mesmo jeito: sem ':', ERE que casa a linha vazia, ERE que não
# compila, ou .* na ponta. $1 diz onde ela está; a linha da lista nunca sai na mensagem.
valida_excecao() {
  case $2 in *:*) ;; *) falhar "exceção sem ':' $1" ;; esac
  ere=${2#*:}
  printf '\n' | grep -qE -e "$ere" 2> /dev/null
  case $? in
    0) falhar "exceção que casa a linha vazia isentaria tudo, $1" ;;
    2) falhar "exceção que não compila, $1" ;;
  esac
  case $ere in
    '.*'* | '^.*'* | *'.*' | *'.*$') falhar "exceção com .* na ponta leva a linha inteira, $1" ;;
  esac
}

if [ "$so_padroes" = 0 ]; then
  lista_lida || falhar "sem a lista de termos; pare e peça ao dono para configurar (git config --global prumo.termos <arquivo>)"
  permitidos_da_lista || falhar "a lista de termos não se lê"
  while IFS="$TAB" read -r n p; do
    valida_excecao "na linha $n da lista" "$p"
  done < "$tmp/permitidos_n"
  [ "$modo" = tem-lista ] && exit 0
fi

# As exceções de arquivo que valem: as da árvore; no commit, as que ele mesmo trazia. Um commit de antes de
# uma renomeação traz a exceção no caminho antigo, e a de hoje não o cobriria.
REGRAS=$PERMITIDOS
if [ "$modo" = commit ]; then
  REGRAS=$tmp/permitidos
  git show "$rev:$PERMITIDOS" > "$REGRAS" 2> /dev/null || : > "$REGRAS"
fi
if [ -f "$REGRAS" ]; then
  while IFS= read -r p; do
    case $p in '' | '#'*) continue ;; esac
    valida_excecao "em $PERMITIDOS: $p" "$p"
  done < "$REGRAS"
fi

# Todas as exceções que o trecho enfrenta: as do arquivo e as de termo da lista.
: > "$tmp/todas"
if [ -f "$REGRAS" ]; then cat "$REGRAS" >> "$tmp/todas"; printf '\n' >> "$tmp/todas"; fi
cat "$tmp/regras_lista" >> "$tmp/todas"

# Cada nome dos projetos vizinhos que nem um termo da lista pega nem a lista declara genérico. Roda só
# com a lista e o prumo.vizinhos; sem um deles, não há o que conferir.
vizinhos_fora() {
  base=$(git config --type=path --get prumo.vizinhos 2>/dev/null) || return 0
  [ -s "$tmp/termos" ] || return 0
  [ -d "$base" ] || falhar "o prumo.vizinhos não é uma pasta: $base"
  sed -nE 's/^#[[:space:]]*(generico|genérico):[[:space:]]*//p' "$lista" | sed 's/[[:space:]]*$//' > "$tmp/genericos"
  python3 - "$base" "$raiz" > "$tmp/vizinhos" 2> "$tmp/err" <<'PY' || falhar "os vizinhos não se leram: $(cat "$tmp/err")"
import json, os, re, subprocess, sys
base, kit = sys.argv[1], os.path.realpath(sys.argv[2])
# O hook de um worktree ligado traz GIT_DIR e afins: sem eles, cada git lê a pasta que se confere, não a do kit.
SEM_GIT = {k: v for k, v in os.environ.items()
           if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_PREFIX", "GIT_COMMON_DIR")}
# Os worktrees do mesmo repositório são o kit em outra pasta, não vizinho: saem da lista.
wt = subprocess.run(["git", "-C", kit, "worktree", "list", "--porcelain"], capture_output=True, text=True,
                    env=SEM_GIT)
if wt.returncode != 0:
    sys.exit("git worktree list não rodou: " + wt.stderr.strip())
trabalhos = {os.path.realpath(l[len("worktree "):]) for l in wt.stdout.splitlines() if l.startswith("worktree ")}
nomes = set()
for d in sorted(os.listdir(base)):
    p = os.path.join(base, d)
    rp = os.path.realpath(p)
    if d.startswith(".") or not os.path.isdir(p) or rp in trabalhos or rp == kit:
        continue
    nomes.add(d)
    if os.path.exists(os.path.join(p, ".git")):
        r = subprocess.run(["git", "-C", p, "config", "--get-regexp", r"^remote\..*\.url$"],
                           capture_output=True, text=True, env=SEM_GIT)
        for linha in r.stdout.splitlines():
            url = linha.split(None, 1)[-1]
            caminho = re.sub(r"^[a-z][a-z0-9+.-]*://([^@/]+@)?[^/]+/|^[^@/]+@[^:/]+:", "", url)
            nomes.update(x for x in re.sub(r"\.git$", "", caminho).split("/") if x)
    for arq in ("composer.json", "package.json"):
        try:
            with open(os.path.join(p, arq), encoding="utf-8") as f:
                nome = json.load(f).get("name") or ""
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(nome, str):
            nomes.update(x for x in nome.lstrip("@").split("/") if x)
for n in sorted(nomes):
    print(n)
PY
  while IFS= read -r nome; do
    printf '%s\n' "$nome" | grep -qiE -f "$tmp/termos" && continue
    grep -qixF -e "$nome" "$tmp/genericos" && continue
    printf '%s\n' "$nome"
  done < "$tmp/vizinhos"
}
fora_da_lista() {
  vizinhos_fora > "$tmp/fora" || exit $?
  [ -s "$tmp/fora" ] || return 1
  while IFS= read -r nome; do
    printf '(vizinhos): projeto vizinho fora da lista local: %s\n' "$nome"
  done < "$tmp/fora"
  printf "verificar-generico: ponha na lista um termo que pegue cada nome acima, ou, se for palavra comum, a linha '# genérico: nome'.\n" >&2
  return 0
}

# Cada commit da faixa passa pelo modo --mensagem-crua e pelo --commit; o achado sai com o commit na frente.
# A faixa inclui os commits de merge: a mensagem e a árvore deles contam como as dos outros.
if [ "$modo" = commits ]; then
  shift
  shas=$(git rev-list "$@" 2>&1) || falhar "a faixa de commits não se lê: $shas"
  pior=0
  fora_da_lista && pior=1
  : > "$tmp/err"
  for c in $shas; do
    curto=$(git rev-parse --short "$c")
    git log -1 --format=%B "$c" > "$tmp/msg" || falhar "a mensagem de $c não se lê"
    sh "$eu" --mensagem-crua "$tmp/msg" > "$tmp/out" 2>> "$tmp/err"
    st=$?
    sed "s/^(mensagem)/$curto/" "$tmp/out"
    [ $st -gt $pior ] && pior=$st
    sh "$eu" --commit "$c" > "$tmp/out" 2>> "$tmp/err"
    st=$?
    sed "s/^/$curto:/" "$tmp/out"
    [ $st -gt $pior ] && pior=$st
  done
  sort -u "$tmp/err" >&2
  exit $pior
fi


# Cada par origem e hash do histórico com o objeto presente: o objeto que o pacote não leva não se confere.
if [ "$modo" = historico ]; then
  python3 - "$pasta" > "$tmp/pares" 2> "$tmp/err" <<'PY' || falhar "o $pasta/pecas.json não se lê: $(cat "$tmp/err")"
import json, os, re, sys
pasta = sys.argv[1]
with open(os.path.join(pasta, "pecas.json"), encoding="utf-8") as f:
    pecas = json.load(f)["pecas"]
for origem in sorted(pecas):
    for h in sorted(set(pecas[origem]["historico"]) | {pecas[origem]["atual"]}):
        if not re.fullmatch("[0-9a-f]{40}", h):
            sys.exit("hash inválido em " + origem + ": " + h)
        if os.path.isfile(os.path.join(pasta, "objetos", h)):
            print(origem + "\t" + h)
PY
fi

# A mensagem que o git entrega ao commit-msg traz comentários e, com `commit -v`, o diff depois da
# tesoura; nada disso vai para o commit. A mensagem já guardada (cada commit da faixa, o corpo da tag) não
# passa por este filtro: a linha # que ela traz é texto publicado.
if [ "$modo" = mensagem ]; then
  if [ "$crua" = 1 ]; then
    cp "$2" "$tmp/mensagem"
  else
    awk '/^# -+ >8 -+$/ { exit } /^#/ { next } { print }' "$2" > "$tmp/mensagem"
  fi
fi

# O arquivo de exceções fica fora da busca de padrões. Só a camada de termos o lê: nenhum termo pode estar nele.
excl=":(exclude)$PERMITIDOS"

# Imprime "arquivo:linha:conteúdo" de cada linha que bate; o código de saída é o do grep.
buscar() {
  case $modo in
    arvore) git grep --cached -a -n -E "$@" -- . $excl ;;
    commit)
      git grep -a -n -E "$@" "$rev" -- . $excl > "$tmp/linhas"
      st=$?
      tr -d '\000' < "$tmp/linhas" | cut -c$((${#rev} + 2))-  # o git grep de um commit põe "rev:" na frente do arquivo
      return $st ;;
    historico)
      st=1
      while IFS='	' read -r origem h; do
        grep -a -n -E "$@" -- "$pasta/objetos/$h" > "$tmp/bruto_h"
        s=$?
        tr -d '\000' < "$tmp/bruto_h" > "$tmp/linhas"  # o NUL não é texto: sai antes de a linha passar pelo shell
        [ $s -le 1 ] || return $s
        [ $s -eq 0 ] || continue
        st=0
        while IFS= read -r l; do printf '%s@%s:%s\n' "$origem" "$h" "$l"; done < "$tmp/linhas"
      done < "$tmp/pares"
      return $st ;;
    *)
      grep -n -E "$@" "$tmp/mensagem" > "$tmp/linhas"
      st=$?
      sed 's/^/(mensagem):/' "$tmp/linhas"
      return $st ;;
  esac
}

coletar() {
  motivo=$1
  shift
  buscar "$@" > "$tmp/bruto" 2>&1
  st=$?
  saida=$(tr -d '\000' < "$tmp/bruto")
  [ $st -le 1 ] || falhar "a busca de $motivo não rodou: $saida"
  [ $st -eq 0 ] && printf '%s\n' "$saida" | awk -v m="$motivo" '{ print m "\t" $0 }' >> "$tmp/achados"
  return 0
}

coletar "e-mail" -i -e "$EMAIL"
coletar "pasta pessoal" -e "$PASTA"
coletar "pasta de projeto no servidor" -e "$SERVIDOR"
coletar "segredo" -e "$SEGREDO"
coletar "dado pessoal" -e "$PESSOAL"
coletar "domínio de órgão público" -i -e "$ORGAO"
# A camada de termos lê também o arquivo de exceções: nenhum termo pode estar nele.
if [ "$so_padroes" = 0 ] && [ -s "$tmp/termos" ]; then
  excl=
  coletar "termo da lista local" -i -f "$tmp/termos"
  excl=":(exclude)$PERMITIDOS"
fi
[ "$modo" = mensagem ] && coletar "marca de ferramenta de IA" -i -e "$MARCA"

# Linha com e-mail conta só se algum deles não for de domínio de exemplo.
email_real() {
  printf '%s\n' "$1" | grep -oiE "$EMAIL" | awk -F@ -v ex="$EXEMPLO" 'tolower($2) !~ ex { r = 1 } END { exit !r }'
}

# A linha sem os trechos que as exceções casam. Cada trecho vira um espaço, para não colar o que estava
# dos dois lados. As exceções são as de $tmp/todas: as do arquivo e as de termo da lista.
sem_permitidos() {
  linha=$2
  while IFS= read -r p; do
    case $p in '' | '#'*) continue ;; esac
    glob=${p%%:*}
    ere=${p#*:}
    # shellcheck disable=SC2254
    case $1 in
      $glob) linha=$(printf '%s\n' "$linha" | sed -E "s${SEP}${ere}${SEP} ${SEP}g") || return 2 ;;
    esac
  done < "$3"
  printf '%s\n' "$linha"
}

# O motivo do achado ainda casa no que sobrou da linha?
acusa() {
  case $1 in
    e-mail) email_real "$2" ;;
    "pasta pessoal") printf '%s\n' "$2" | grep -qE -e "$PASTA" ;;
    "termo da lista local") printf '%s\n' "$2" | grep -qiE -f "$tmp/termos" ;;
    "pasta de projeto no servidor") printf '%s\n' "$2" | grep -qE -e "$SERVIDOR" ;;
    segredo) printf '%s\n' "$2" | grep -qE -e "$SEGREDO" ;;
    "dado pessoal") printf '%s\n' "$2" | grep -qE -e "$PESSOAL" ;;
    "domínio de órgão público") printf '%s\n' "$2" | grep -qiE -e "$ORGAO" ;;
    *) printf '%s\n' "$2" | grep -qiE -e "$MARCA" ;;
  esac
}

# O número, na lista, da primeira linha de termo que casa o texto. O achado diz essa linha, nunca o texto.
linha_do_termo() {
  while IFS="$TAB" read -r n ere; do
    printf '%s\n' "$1" | grep -qiE -e "$ere" 2> /dev/null && { printf '%s\n' "$n"; return 0; }
  done < "$tmp/termos_n"
  return 1
}

# A linha do achado. O de termo sai só com a linha da lista que casou: o texto casado não sai, em nenhum modo.
saida_do_achado() {
  if [ "$3" = "termo da lista local" ]; then
    printf '%s:%s: %s: linha %s da lista\n' "$1" "$2" "$3" "$5"
  else
    printf '%s:%s: %s: %s\n' "$1" "$2" "$3" "$(printf '%s' "$4" | sed 's/^[[:space:]]*//' | cut -c1-160)"
  fi
}

total=0
if [ "$modo" = arvore ] && fora_da_lista; then
  total=1
fi
while IFS='	' read -r motivo resto; do
  arq=${resto%%:*}
  r=${resto#*:}
  lin=${r%%:*}
  txt=${r#*:}
  caminho=$arq
  [ "$modo" = historico ] && caminho=${arq%@*}  # a exceção vale pelo caminho de origem da versão
  # O achado de termo não é calado pelo arquivo público de exceções, em arquivo nenhum: só as exceções de
  # termo da lista local valem. O arquivo público segue valendo para os padrões genéricos.
  fonte=$tmp/todas
  [ "$motivo" = "termo da lista local" ] && fonte=$tmp/regras_lista
  sobra=$(sem_permitidos "$caminho" "$txt" "$fonte") || falhar "a exceção de $PERMITIDOS não se aplicou em $arq:$lin"
  acusa "$motivo" "$sobra" || continue
  nlista=
  if [ "$motivo" = "termo da lista local" ]; then
    nlista=$(linha_do_termo "$sobra") || falhar "o termo acusado não se achou na lista"
  fi
  saida_do_achado "$arq" "$lin" "$motivo" "$txt" "$nlista"
  total=$((total + 1))
done < "$tmp/achados"

if [ "$total" -gt 0 ]; then
  if [ "$modo" = historico ]; then
    printf 'verificar-generico: %s achado(s) no histórico. O hash da versão vai a manutencao/historico-retido, e o pacote deixa de levar o conteúdo dela.\n' "$total" >&2
  elif [ "$modo" = commit ]; then
    printf 'verificar-generico: achado(s) num commit. Ele publica o trecho mesmo que um commit seguinte o tire: refaça esse commit antes do push.\n' >&2
  else
    printf 'verificar-generico: %s achado(s). Troque o nome por descrição genérica; exceção legítima vai em %s.\n' "$total" "$PERMITIDOS" >&2
  fi
  exit 1
fi
exit 0
