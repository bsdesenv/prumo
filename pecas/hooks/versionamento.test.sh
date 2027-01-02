#!/bin/sh
# Harness dos hooks de versionamento: pre-commit, commit-msg, spec-acompanha e pre-push, no formato de
# verificar.test.sh.
#
# TEMPLATE, sem lacuna. Copiar para spec/_fontes/hooks/ junto com os hooks. Roda num repositorio
# temporario, entao nao toca no do projeto nem na rede. Os dois casos com o commitlint de verdade
# rodam contra o config do projeto, e so quando ele esta instalado; sem ele, sao pulados.
#
# No projeto instalado, NAO_VERSIONAR e VERSIONAR_APESAR (pre-commit), GATILHOS (spec-acompanha) e
# BRANCH_RELEASE (pre-push) sao do projeto. O harness testa o MECANISMO, nao a config: copia os
# hooks para o diretorio temporario e troca, na copia, os blocos NAO_VERSIONAR e VERSIONAR_APESAR
# por listas de fixture, o bloco GATILHOS por gatilhos de fixture e BRANCH_RELEASE por um valor de
# fixture. Assim roda igual em qualquer projeto, e nunca depende do que o projeto configurou.
#
# Cada hook e testado nos dois sentidos: o que so reprova vira alarme e acaba desligado, e o que
# so passa vira decoracao. Foi o caso "config presente" que pegou, no dia em que nasceu, o hook
# deixando passar tudo num projeto com commitlint.
#
# Uso (de qualquer diretorio): sh <caminho>/versionamento.test.sh

set -u
orig=$(cd "$(dirname "$0")" && pwd)
raiz=$(git -C "$orig" rev-parse --show-toplevel 2>/dev/null || echo "")
tmp=$(mktemp -d)
# Os objetos do git nascem somente leitura: sem o chmod, o rm pergunta arquivo por arquivo.
trap 'chmod -R u+w "$tmp"; rm -r "$tmp"' EXIT

# Copia dos hooks com a config trocada por fixture. O commit-msg chama o spec-acompanha pelo
# dirname, entao os dois precisam morar juntos na copia.
hooks="$tmp/hooks"
mkdir "$hooks"
for h in pre-commit commit-msg spec-acompanha pre-push frente-commit frente-trailer; do
  [ -f "$orig/$h" ] && cp "$orig/$h" "$hooks/$h"
done
if [ -f "$hooks/pre-commit" ]; then
  # $1 = o unico caminho da VERSIONAR_APESAR; vazio deixa a lista sem elemento, que e o que o kit
  # distribui. A NAO_VERSIONAR tem sempre o prefixo backend/.env e as pastas pasta-local/ e .claude/.
  fixture_precommit() {
    awk -v apesar="$1" '
      /^NAO_VERSIONAR=\($/ {
        print "NAO_VERSIONAR=("
        print "  \"backend/.env\""
        print "  \"pasta-local/\""
        print "  \".claude/\""
        print ")"
        pula = 1
        next
      }
      /^VERSIONAR_APESAR=\($/ {
        print "VERSIONAR_APESAR=("
        if (apesar != "") print "  \"" apesar "\""
        print ")"
        pula = 1
        next
      }
      pula && /^\)$/ { pula = 0; next }
      pula { next }
      { print }
    ' "$orig/pre-commit"
  }
  fixture_precommit backend/.env.example >"$hooks/pre-commit"
  fixture_precommit "" >"$hooks/pre-commit-sem-apesar"
  fixture_precommit pasta-local/liberada/ >"$hooks/pre-commit-pasta"
fi
if [ -f "$hooks/spec-acompanha" ]; then
  awk '
    /^GATILHOS=\($/ {
      print "GATILHOS=("
      print "  \"backend/app/Models/|spec/produto.md|entidades|A\""
      print "  \"backend/database/migrations/|spec/produto.md|entidades, colunas e schema|A\""
      print "  \"backend/app/Http/Controllers/|spec/produto.md|mapa de modulos|A\""
      print "  \"backend/app/Policies/|spec/regras.md spec/produto.md|autorizacao|*\""
      print "  \"backend/routes/|spec/produto.md|mapa de modulos e endpoints|*\""
      print "  \"src/modules/|spec/produto.md spec/features/|tela ou componente novo|A\""
      print ")"
      pula = 1
      next
    }
    pula && /^\)$/ { pula = 0; next }
    pula { next }
    { print }
  ' "$orig/spec-acompanha" >"$hooks/spec-acompanha"
fi
if [ -f "$hooks/pre-push" ]; then
  sed 's/^BRANCH_RELEASE=.*/BRANCH_RELEASE="trabalho"/' "$orig/pre-push" >"$hooks/pre-push"
fi

cd "$tmp" || exit 1

git init -q -b main . 2>/dev/null || git init -q .
git config user.email harness@exemplo.invalid
git config user.name harness
git config commit.gpgsign false
git config tag.gpgsign false

passou=0
falhou=0
pulou=0

conferir() {
  if [ "$3" -eq "$2" ]; then
    passou=$((passou + 1))
  else
    falhou=$((falhou + 1))
    echo "FALHA  $1 (esperado $2, obtido $3)"
  fi
}

zero=0000000000000000000000000000000000000000
empurrar() {
  printf 'refs/heads/x %s refs/heads/%s %s\n' "$1" "$2" "$zero" | sh "$hooks/pre-push" >/dev/null 2>&1
}

# --- pre-commit ---

# A copia $hooks/pre-commit leva a config de fixture: NAO_VERSIONAR com o prefixo backend/.env e as
# pastas pasta-local/ e .claude/, e VERSIONAR_APESAR com o backend/.env.example, que o prefixo barraria. A
# $hooks/pre-commit-sem-apesar e a mesma com a VERSIONAR_APESAR sem elemento. Os nomes sao de
# arquivo vazio: so o caminho conta.
if [ -f "$hooks/pre-commit" ]; then
  arquivos="backend/.env.example backend/.env backend/.env.production backend/leia-me.txt pasta-local/qualquer pasta-local/liberada/SKILL.md pasta-local/liberada-nao"
  mkdir -p backend pasta-local/liberada
  for f in $arquivos; do : >"$f"; done
  # $1 = a copia do hook, $2 = o arquivo que vai ao stage. O stderr fica em $tmp/err.
  precommit() { git add -f "$2"; sh "$1" >/dev/null 2>"$tmp/err"; r=$?; git reset -q -- "$2"; return $r; }

  precommit "$hooks/pre-commit" backend/.env.example
  conferir "pre-commit deixa passar o que a VERSIONAR_APESAR libera (backend/.env.example)" 0 $?
  precommit "$hooks/pre-commit" backend/.env
  conferir "pre-commit barra a entrada da NAO_VERSIONAR (backend/.env)" 1 $?
  precommit "$hooks/pre-commit" backend/.env.production
  conferir "pre-commit barra pelo prefixo o que a VERSIONAR_APESAR nao lista (backend/.env.production)" 1 $?
  precommit "$hooks/pre-commit" pasta-local/qualquer
  conferir "pre-commit barra o que mora na pasta da NAO_VERSIONAR (pasta-local/)" 1 $?
  precommit "$hooks/pre-commit" backend/leia-me.txt
  conferir "pre-commit deixa passar arquivo fora das duas listas" 0 $?

  # Excecao terminada em /: libera a pasta inteira, e so ela (o prefixo sem a barra nao vale)
  precommit "$hooks/pre-commit-pasta" pasta-local/liberada/SKILL.md
  conferir "pre-commit deixa passar o que mora na pasta que a VERSIONAR_APESAR libera com /" 0 $?
  precommit "$hooks/pre-commit-pasta" pasta-local/liberada-nao
  conferir "pre-commit barra o vizinho com o mesmo comeco de nome, fora da pasta liberada" 1 $?
  precommit "$hooks/pre-commit-pasta" pasta-local/qualquer
  conferir "pre-commit com a pasta liberada ainda barra o resto da pasta da NAO_VERSIONAR" 1 $?

  # Lista de excecao sem elemento, que e o que o kit distribui. No bash anterior ao 4.4 (o macOS
  # traz o 3.2), o laco sem o + aborta aqui com "unbound variable".
  precommit "$hooks/pre-commit-sem-apesar" backend/leia-me.txt
  conferir "pre-commit com a VERSIONAR_APESAR vazia deixa passar arquivo fora das listas" 0 $?
  grep -q 'unbound variable' "$tmp/err"
  conferir "pre-commit com a VERSIONAR_APESAR vazia nao acusa variavel nao definida" 1 $?
  precommit "$hooks/pre-commit-sem-apesar" backend/.env.example
  conferir "pre-commit com a VERSIONAR_APESAR vazia volta a barrar o backend/.env.example" 1 $?

  # Ponto de extensao: cada arquivo de pre-commit.d/, ao lado do hook, roda depois das regras dele.
  echo ok >backend/extensao.txt
  precommit "$hooks/pre-commit" backend/extensao.txt
  conferir "pre-commit sem a pasta pre-commit.d segue como era" 0 $?
  mkdir "$hooks/pre-commit.d"
  printf '#!/bin/sh\nexit 0\n' >"$hooks/pre-commit.d/10-passa"
  chmod +x "$hooks/pre-commit.d/10-passa"
  precommit "$hooks/pre-commit" backend/extensao.txt
  conferir "pre-commit.d: a trava que passa libera o commit" 0 $?
  printf '#!/bin/sh\necho "trava do projeto: recusa" >&2\nexit 3\n' >"$hooks/pre-commit.d/20-barra"
  chmod +x "$hooks/pre-commit.d/20-barra"
  precommit "$hooks/pre-commit" backend/extensao.txt
  conferir "pre-commit.d: a trava que falha barra o commit" 1 $?
  grep -q '20-barra' "$tmp/err"
  conferir "pre-commit.d: a recusa diz qual trava barrou" 0 $?
  rm "$hooks/pre-commit.d/20-barra"
  printf '#!/bin/sh\nexit 0\n' >"$hooks/pre-commit.d/30-sem-bit"
  precommit "$hooks/pre-commit" backend/extensao.txt
  conferir "pre-commit.d: arquivo sem permissao de execucao barra" 1 $?
  grep -q 'permissão de execução' "$tmp/err"
  conferir "pre-commit.d: e a mensagem diz o que fazer" 0 $?
  rm -r "$hooks/pre-commit.d" backend/extensao.txt

  for f in $arquivos; do rm "$f"; done
  rmdir pasta-local/liberada pasta-local backend
else
  echo "pulado: casos do pre-commit (nao ha pre-commit ao lado do harness)"
fi

# --- frente-commit, chamada pelo pre-commit antes do filtro de staged (D6a, AC-925) ---
# Um repo com um arquivo commitado, so apagado no stage: o caso que o filtro de staged deixaria passar.
# Com o frente-commit ao lado, a saida dele decide antes do filtro; sem frentes.sh ao lado, sai 0.
if [ -f "$hooks/pre-commit" ] && [ -f "$hooks/frente-commit" ]; then
  fc="$tmp/fc"
  mkdir "$fc"
  (
    cd "$fc" || exit 1
    git init -q .
    git config user.email harness@exemplo.invalid
    git config user.name harness
    git config commit.gpgsign false
    echo base >apagar.txt
    git add apagar.txt
    git commit -q --no-verify -m base
  ) >/dev/null 2>&1
  # $1 = o pre-commit a rodar. Stage so de apagar: o arquivo sai do indice e nada entra.
  so_apaga() {
    (cd "$fc" && git rm -q --cached apagar.txt && sh "$1" >/dev/null 2>"$tmp/err"; r=$?; git reset -q -- apagar.txt; exit $r)
  }
  sf="$tmp/sf"
  mkdir "$sf"
  cp "$hooks/pre-commit" "$sf/pre-commit"
  printf '#!/bin/sh\necho "frente-commit de teste" >&2\nexit 1\n' >"$sf/frente-commit"
  chmod +x "$sf/frente-commit"
  so_apaga "$hooks/pre-commit"
  conferir "pre-commit com o frente-commit ao lado e sem frentes.sh segue como era (so apaga)" 0 $?
  so_apaga "$sf/pre-commit"
  conferir "pre-commit chama a frente-commit ao lado e obedece a saida dela, antes do filtro (so apaga)" 1 $?
  grep -q 'frente-commit de teste' "$tmp/err"
  conferir "pre-commit mostra o que a frente-commit recusou" 0 $?
else
  echo "pulado: casos do frente-commit (nao ha pre-commit e frente-commit ao lado do harness)"
fi

# --- pre-commit: o comando que a recusa ensina funciona, e a trava o deixa passar ---
# O comando sai da propria mensagem do hook. O caminho comeca por ponto, que e onde a trava e mais
# dura. Repo proprio, com um commit: sem HEAD, comando que depende dele falharia por outro motivo.
if [ -f "$hooks/pre-commit" ]; then
  en="$tmp/en"
  mkdir -p "$en/.claude"
  (
    cd "$en" || exit 1
    git init -q .
    git config user.email harness@exemplo.invalid
    git config user.name harness
    git config commit.gpgsign false
    git commit -q --no-verify --allow-empty -m base
    : >comum.txt
    : >.claude/nota.txt
    git add -f comum.txt .claude/nota.txt
  ) >/dev/null 2>&1
  recusa() { (cd "$en" && sh "$hooks/pre-commit" >/dev/null 2>"$tmp/err"); }
  recusa
  conferir "pre-commit barra o proibido comecado por ponto junto de um arquivo comum" 1 $?
  ensinado=$(sed -n 's/^  \(git .*<arquivo>.*\)$/\1/p' "$tmp/err" | sed 's|<arquivo>|.claude/nota.txt|')
  [ -n "$ensinado" ]
  # shellcheck disable=SC2319 # o codigo da condicao e o que se confere
  conferir "pre-commit: a recusa ensina um comando git com <arquivo>" 0 $?
  (cd "$en" && sh -c "$ensinado") >/dev/null 2>&1
  conferir "pre-commit: o comando ensinado roda sem erro" 0 $?
  [ "$(git -C "$en" diff --cached --name-only)" = comum.txt ]
  # shellcheck disable=SC2319 # o codigo da condicao e o que se confere
  conferir "pre-commit: o comando ensinado tira o proibido do stage e deixa o comum" 0 $?
  recusa
  conferir "pre-commit: depois do comando ensinado, o commit passa" 0 $?

  # A trava do kit, no kit ou no projeto instalado. So com o OpenCode, nao ha o script.
  trava="$orig/../claude/hooks/safety-net.sh"
  [ -f "$trava" ] || trava="$raiz/.claude/hooks/safety-net.sh"
  if [ -f "$trava" ]; then
    python3 -c 'import json, sys; print(json.dumps({"tool_name": "Bash", "tool_input": {"command": sys.argv[1]}}))' "$ensinado" |
      (cd "$en" && bash "$trava") >/dev/null 2>&1
    conferir "pre-commit: a trava deixa passar o comando ensinado" 0 $?
  else
    echo "pulado: o comando ensinado contra a trava (nao ha safety-net.sh no kit nem em .claude/hooks/)"
  fi
else
  echo "pulado: casos do comando ensinado (nao ha pre-commit ao lado do harness)"
fi

# --- pre-commit com a escolha de versionar (spec/_fontes/kit.json, git.versionar) ---

# O hook do kit, sem a copia de fixture: a escolha do projeto e que tira spec/ e docs/ da lista. O
# arquivo, quando falta ou nao tem a chave, deixa a lista como o kit a distribui.
if [ -f "$orig/pre-commit" ]; then
  mkdir -p spec/_fontes docs
  : >spec/conteudo.md
  : >docs/conteudo.md
  escolha_kit() {
    if [ -n "$1" ]; then
      printf '{\n  "git": {\n    "versionar": "%s"\n  }\n}\n' "$1" >spec/_fontes/kit.json
    else
      rm -f spec/_fontes/kit.json
    fi
  }
  real() { git add -f "$1"; sh "$orig/pre-commit" >/dev/null 2>"$tmp/err"; r=$?; git reset -q -- "$1"; return $r; }

  escolha_kit ""
  real spec/conteudo.md
  conferir "sem kit.json: pre-commit barra spec/" 1 $?
  real docs/conteudo.md
  conferir "sem kit.json: pre-commit barra docs/" 1 $?
  escolha_kit nenhum
  real docs/conteudo.md
  conferir "versionar nenhum: pre-commit barra docs/" 1 $?
  escolha_kit spec
  real spec/conteudo.md
  conferir "versionar spec: pre-commit deixa passar spec/" 0 $?
  real docs/conteudo.md
  conferir "versionar spec: pre-commit segue barrando docs/" 1 $?
  escolha_kit docs
  real spec/conteudo.md
  conferir "versionar docs: pre-commit segue barrando spec/" 1 $?
  real docs/conteudo.md
  conferir "versionar docs: pre-commit deixa passar docs/" 0 $?
  escolha_kit ambos
  real spec/conteudo.md
  conferir "versionar ambos: pre-commit deixa passar spec/" 0 $?
  real docs/conteudo.md
  conferir "versionar ambos: pre-commit deixa passar docs/" 0 $?
  escolha_kit ""
  # As listas do projeto vivem no kit.json: somam, tiram e liberam sem editar o hook.
  mkdir -p backend
  : >backend/.env
  : >backend/.env.example
  : >backend/.env.production
  : >spec/conteudo.md
  printf '{"git": {"naoversionar": ["backend/.env"], "versionar_apesar": ["backend/.env.example"]}}\n' >spec/_fontes/kit.json
  real backend/.env.example
  conferir "kit.json: versionar_apesar libera o exemplo do prefixo que o projeto somou" 0 $?
  real backend/.env.production
  conferir "kit.json: naoversionar barra o que o versionar_apesar nao libera" 1 $?
  real backend/.env
  conferir "kit.json: naoversionar barra o proprio caminho somado" 1 $?
  printf '{"git": {"liberar": ["spec/"]}}\n' >spec/_fontes/kit.json
  real spec/conteudo.md
  conferir "kit.json: liberar tira spec/ da lista do kit" 0 $?
  printf '{"git": {"naoversionar": [], "liberar": []}}\n' >spec/_fontes/kit.json
  real spec/conteudo.md
  conferir "kit.json com listas vazias: a lista do kit vale" 1 $?
  # JSON numa linha: a chave "liberar" vazia nao pode capturar as outras listas da linha
  printf '{"git": {"liberar": [], "versionar": "nenhum", "naoversionar": ["backend/.env"]}}\n' >spec/_fontes/kit.json
  : >backend/.env
  real backend/.env
  conferir "kit.json numa linha: liberar vazio nao engole o naoversionar" 1 $?
  printf '{"git": {"versionar": "ambos"}}\n' >spec/_fontes/kit.json
  real spec/conteudo.md
  conferir "kit.json numa linha: versionar ambos libera spec/" 0 $?
  real docs/conteudo.md
  conferir "kit.json numa linha: versionar ambos libera docs/" 0 $?
  printf '{"git": {"versionar": "nenhum"}}\n' >spec/_fontes/kit.json
  real spec/conteudo.md
  conferir "kit.json numa linha: versionar nenhum barra spec/" 1 $?
  printf '{quebrado\n' >spec/_fontes/kit.json
  real spec/conteudo.md
  conferir "kit.json invalido nao quebra o commit e mantem a lista do kit" 1 $?
  printf '[]\n' >spec/_fontes/kit.json
  real spec/conteudo.md
  conferir "kit.json que nao e objeto nao quebra o commit e mantem a lista do kit" 1 $?
  # O git.fora: o que a maquina guarda so nela. Soma-se a lista fixa, e so vale inteiro (lista JSON nao
  # vazia de textos). Com docs/plans/ dentro, o docs/ da lista fixa sai: docs/LEIA.md passa, docs/plans/ barra.
  mkdir -p docs/plans
  : >docs/LEIA.md
  : >docs/plans/x.md
  : >docs/plans/aberto.md
  : >docs/plans/outro.md
  : >segredo-local.txt
  : >pasta-fora.txt
  : >extra-local.txt
  printf '{"git": {"fora": ["segredo-local.txt", "pasta-fora.txt", "docs/plans/"], "liberar": ["spec/", "pasta-fora.txt"], "naoversionar": ["extra-local.txt"], "versionar_apesar": ["docs/plans/aberto.md"]}}\n' >spec/_fontes/kit.json
  real segredo-local.txt
  conferir "fora: o arquivo que a maquina guarda so nela e barrado" 1 $?
  real pasta-fora.txt
  conferir "fora com liberar: o liberar tira da lista o que o fora somou" 0 $?
  real extra-local.txt
  conferir "fora com naoversionar: o somado tambem barra" 1 $?
  real spec/conteudo.md
  conferir "fora com liberar: spec/ segue liberado" 0 $?
  real docs/plans/aberto.md
  conferir "fora com versionar_apesar: a excecao exata passa dentro de docs/plans/" 0 $?
  real docs/plans/outro.md
  conferir "fora com docs/plans/: o resto de docs/plans/ segue barrado" 1 $?
  real docs/LEIA.md
  conferir "fora com docs/plans/: docs/LEIA.md passa, docs/ deixa de barrar tudo" 0 $?
  printf '{"git": {"fora": "docs/plans/"}}\n' >spec/_fontes/kit.json
  real docs/LEIA.md
  conferir "fora string nao tira nada da lista fixa: docs/ segue barrado" 1 $?
  printf '{"git": {"fora": ["docs/plans/", 5]}}\n' >spec/_fontes/kit.json
  real docs/LEIA.md
  conferir "fora parcial (um item nao e texto) nao tira nada da lista fixa" 1 $?
  printf '{"git": {"fora": []}}\n' >spec/_fontes/kit.json
  real docs/LEIA.md
  conferir "fora vazio nao tira nada da lista fixa" 1 $?
  printf '{"git": {"fora": ["docs/plans/"]\n' >spec/_fontes/kit.json
  real docs/LEIA.md
  conferir "fora com JSON invalido nao tira nada da lista fixa" 1 $?
  rm -f spec/_fontes/kit.json
  real docs/plans/x.md
  conferir "sem git.fora, a lista fixa vale: docs/plans/ segue barrado" 1 $?
  real docs/LEIA.md
  conferir "sem git.fora, a lista fixa vale: docs/ segue barrado" 1 $?
  rm -rf docs/plans docs/LEIA.md segredo-local.txt pasta-fora.txt extra-local.txt
  rm -f spec/_fontes/kit.json backend/.env backend/.env.example backend/.env.production
  rm -f spec/conteudo.md docs/conteudo.md
fi

# --- pre-commit: chave escrita num arquivo do ambiente (segredos.py) ---

# A peca mora um nivel acima do hook no projeto, e em pecas/scripts/ no kit. A copia do ensaio segue o leiaute do
# projeto. As chaves sao sorteadas na hora: nenhuma fica escrita neste arquivo. O que se confere e a historia.
peca="$orig/../segredos.py"
[ -f "$peca" ] || peca="$orig/../scripts/segredos.py"
if [ -f "$hooks/pre-commit" ] && [ -f "$peca" ]; then
  unset SEGREDO_OK
  mkdir -p "$tmp/chave/hooks"
  cp "$peca" "$tmp/chave/segredos.py"
  cp "$hooks/pre-commit" "$tmp/chave/hooks/pre-commit"
  chmod +x "$tmp/chave/hooks/pre-commit"
  : >"$tmp/tudo"

  sorteio() {
    python3 -c 'import random, sys; print("aB3" + "".join(random.choice("abcdefghjkmnpqrsTUVWXYZ23456789") for _ in range(int(sys.argv[1]))))' "$1"
  }
  c=$(sorteio 21)
  do_login=$(sorteio 7) # curta e sem formato conhecido: so o campo password a acha
  velha=$(sorteio 22)
  colega=$(sorteio 23)
  codigo=$(sorteio 24)
  ghp="gh""p_$(sorteio 33)"
  ant="s""k-ant-api03-$(sorteio 40)"
  gl="glp""at-$(sorteio 21)"

  # $1 = o nome do repositorio, que vira o r dos casos. A .claude/ liberada e o projeto que a versiona.
  novo_repo() {
    r="$tmp/chave/$1"
    git init -q "$r"
    git -C "$r" config user.email harness@exemplo.invalid
    git -C "$r" config user.name harness
    git -C "$r" config commit.gpgsign false
    git -C "$r" config core.autocrlf false
    git -C "$r" config core.hooksPath "$tmp/chave/hooks"
    mkdir -p "$r/spec/_fontes"
    printf '{"git": {"liberar": [".claude/"]}}\n' >"$r/spec/_fontes/kit.json"
    printf 'spec/_fontes/\n' >"$r/.git/info/exclude"
  }
  # $1 = o arquivo, $2 em diante = as linhas
  poe() {
    arquivo="$r/$1"
    shift
    mkdir -p "$(dirname "$arquivo")"
    printf '%s\n' "$@" >"$arquivo"
    git -C "$r" add -A
  }
  # Commit com o gancho. O que ele escreve fica em $tmp/err e se junta em $tmp/tudo.
  grava() {
    git -C "$r" commit -q "$@" >"$tmp/err" 2>&1
    rc=$?
    cat "$tmp/err" >>"$tmp/tudo"
    return $rc
  }
  sem_gancho() { git -C "$r" commit -q --no-verify -m "$1" >/dev/null 2>&1; }
  na_historia() { git -C "$r" log --all -p 2>/dev/null | grep -qF -e "$1"; }
  # $1 = a chave, $2 = o comeco da linha do achado, $3 em diante = os argumentos do commit. Certo quando o commit e
  # recusado, a tela diz onde, e a chave nao esta na historia.
  parou() {
    chave_posta=$1
    onde=$2
    shift 2
    grava "$@"
    [ $? -eq 1 ] && grep -qF -e "$onde" "$tmp/err" && ! na_historia "$chave_posta"
  }
  limpa() { git -C "$r" reset -q --hard && git -C "$r" clean -qfd; }

  novo_repo primeiro
  poe CLAUDE.md "token: $c"
  parou "$c" "CLAUDE.md:1 " -m x && ! git -C "$r" rev-parse -q --verify HEAD >/dev/null
  conferir "a chave num arquivo do ambiente para no commit: o primeiro do repositorio" 0 $?

  novo_repo formas
  poe CLAUDE.md regras
  sem_gancho base
  # $1 = o caso, $2 = o arquivo, $3 = a linha, $4 = a chave dentro dela
  forma() {
    poe "$2" "$3"
    parou "$4" "$2:1 " -m x
    conferir "a chave num arquivo do ambiente para no commit: $1" 0 $?
    limpa
  }
  forma "apiKey no opencode.json" opencode.json "{\"apiKey\": \"$c\"}" "$c"
  forma "Bearer no .mcp.json" .mcp.json "{\"headers\": {\"Authorization\": \"Bearer $c\"}}" "$c"
  forma "env com nome de chave" .mcp.json "{\"env\": {\"MINHA_API_KEY\": \"$c\"}}" "$c"
  forma "env com nome qualquer e um token do GitHub" .mcp.json "{\"env\": {\"SERVIDOR\": \"$ghp\"}}" "$ghp"
  forma "--api-key no .mcp.json" .mcp.json "{\"args\": [\"--api-key\", \"$c\"]}" "$c"
  forma "sk-ant no meio de uma frase" CLAUDE.md "rode com $ant na frase" "$ant"
  forma "glpat no meio de uma frase" CLAUDE.md "o acesso e $gl para todos" "$gl"
  forma "token no parametro de um endereco" .mcp.json "{\"url\": \"https://x.exemplo.invalid/mcp?token=$c\"}" "$c"
  forma "arquivo com acento e espaco no nome" "docs/plans/plano de ação.md" "token: $c" "$c"
  forma "subpasta de .claude/ com acento" ".claude/agents/revisão final.md" "token: $c" "$c"

  grep -qF -e "CLAUDE.md:1 " "$tmp/tudo" && grep -qF -e "no lugar: \${VAR}" "$tmp/tudo"
  conferir "a chave num arquivo do ambiente para no commit: a recusa diz o que por no lugar" 0 $?

  poe app.py "token = \"$codigo\""
  grava -m codigo && na_historia "$codigo"
  conferir "arquivo fora do ambiente não é olhado: o codigo com uma chave de teste segue" 0 $?

  printf 'token: %s\n' "$c" >"$r/CLAUDE.md"
  parou "$c" "CLAUDE.md:1 " -a -m x
  conferir "a chave num arquivo do ambiente para no commit: commit -a" 0 $?
  parou "$c" "CLAUDE.md:1 " -a --amend --no-edit
  conferir "a chave num arquivo do ambiente para no commit: --amend" 0 $?
  grep -q 'troque-a no serviço' "$tmp/err" && grep -q 'não a tira da história' "$tmp/err"
  conferir "a recusa diz para trocar a chave que já subiu" 0 $?
  grep -qF -e 'SEGREDO_OK="<motivo>" git commit' "$tmp/err" && grep -q 'não o assistente' "$tmp/err"
  conferir "a recusa diz como passar o falso achado, e que a decisao e da pessoa" 0 $?
  limpa

  poe .mcp.json '{"args": [' ' "--api-key",' ' "trocar"' ']}'
  sem_gancho opcao
  poe .mcp.json '{"args": [' ' "--api-key",' " \"$c\"" ']}'
  parou "$c" ".mcp.json:3 " -m x
  conferir "a chave num arquivo do ambiente para no commit: a opcao na linha antiga e o valor na nova" 0 $?
  limpa

  # A linha que ja estava no arquivo nao se cobra, nem no renomeado.
  poe spec/antigo.md um dois tres quatro cinco seis sete "token: $velha"
  sem_gancho antigo
  poe spec/antigo.md um dois tres quatro cinco seis sete "token: $velha" oito
  grava -m linha
  conferir "a linha que ja estava no arquivo não é cobrada" 0 $?
  git -C "$r" mv spec/antigo.md spec/novo.md
  grava -m renomeado
  conferir "o arquivo renomeado nao e cobrado pelo que ja trazia" 0 $?
  git -C "$r" mv spec/novo.md spec/outro.md
  poe spec/outro.md um dois tres quatro cinco seis sete "token: $velha" oito "token: $c"
  parou "$c" "spec/outro.md:10 " -m x && [ "$(grep -c 'no lugar:' "$tmp/err")" -eq 1 ]
  conferir "a chave num arquivo do ambiente para no commit: a linha nova do renomeado, e so ela" 0 $?
  limpa
  git -C "$r" mv app.py spec/veio.md
  parou "token = \"$c\"" "spec/veio.md:1 " -m x
  conferir "a chave num arquivo do ambiente para no commit: o arquivo que vem do codigo e cobrado inteiro" 0 $?
  limpa

  # O link que vira arquivo (CLAUDE.md apontando para o AGENTS.md) so muda de tipo.
  rm "$r/CLAUDE.md"
  if ln -s AGENTS.md "$r/CLAUDE.md" 2>/dev/null && [ -L "$r/CLAUDE.md" ]; then
    git -C "$r" add -A
    sem_gancho link
    rm "$r/CLAUDE.md"
    poe CLAUDE.md "token: $c"
    parou "$c" "CLAUDE.md:1 " -m x
    conferir "a chave num arquivo do ambiente para no commit: o link que vira arquivo" 0 $?
  fi
  limpa

  # --- o escape ---
  novo_repo escape
  poe CLAUDE.md regras
  sem_gancho base
  escapes="$r/.git/prumo/escapes"
  poe CLAUDE.md "token: $c"
  poe opencode.json "{\"password\": \"$do_login\"}"
  com_motivo() {
    env SEGREDO_OK="$1" git -C "$r" commit -q -m x >"$tmp/err" 2>&1
    rc=$?
    cat "$tmp/err" >>"$tmp/tudo"
    return $rc
  }
  # $1 = o caso, $2 = o motivo
  nao_passa() {
    com_motivo "$2"
    [ $? -eq 1 ] && [ ! -e "$escapes" ] && ! na_historia "$c" && ! na_historia "$do_login"
    conferir "SEGREDO_OK sem motivo, ou com a chave no motivo, não passa: $1" 0 $?
  }
  nao_passa "vazio" ""
  nao_passa "curto" "de teste"
  nao_passa "sem 10 letras" "1234567890 .......... abc"
  nao_passa "com a chave achada" "esta chave $c e da bancada"
  nao_passa "com a senha achada, que nao tem formato conhecido" "a $do_login e so um exemplo da bancada"
  nao_passa "com uma chave que nao e a achada" "troquei pela $ghp que e da bancada"
  grep -q 'SEGREDO_OK recusado' "$tmp/err"
  conferir "SEGREDO_OK recusado diz o motivo da recusa" 0 $?
  mkdir -p "$r/.git" && : >"$r/.git/prumo"
  com_motivo "valor de exemplo da documentação"
  [ $? -eq 1 ] && grep -q 'não foi gravado' "$tmp/err" && ! na_historia "$c"
  conferir "SEGREDO_OK que nao da para gravar nao passa" 0 $?
  rm "$r/.git/prumo"
  com_motivo "valor de exemplo da documentação" &&
    grep -q 'SEGREDO_OK	valor de exemplo da documentação$' "$escapes" &&
    grep -qF -e "CLAUDE.md:1 " "$tmp/err" && grep -qF -e "opencode.json:1 " "$tmp/err" &&
    grep -qF -e "$(printf '%.4s' "$c")***" "$tmp/err" && na_historia "$c"
  conferir "SEGREDO_OK com motivo passa e fica registrado, com cada achado na tela" 0 $?
  ! grep -qF -e "$c" -e "$do_login" -e "$ghp" -e "$ant" -e "$gl" "$tmp/tudo" "$escapes"
  conferir "a chave inteira não aparece na recusa nem no escape" 0 $?
  antes=$(wc -l <"$escapes")
  poe CLAUDE.md "token: $c" "mais uma regra"
  com_motivo "valor de exemplo da documentação" && [ "$(wc -l <"$escapes")" -eq "$antes" ]
  conferir "SEGREDO_OK sem achado no commit nao grava nada" 0 $?

  # --- o merge: so se cobra o que a pessoa escreveu ---
  novo_repo merge
  poe app.py um
  poe CLAUDE.md regra
  sem_gancho base
  base=$(git -C "$r" symbolic-ref --short HEAD)
  git -C "$r" checkout -q -b outro
  poe app.py dois
  poe CLAUDE.md regra "token: $colega"
  poe .claude/settings.local.json '{}'
  sem_gancho outro
  git -C "$r" checkout -q "$base"
  poe app.py tres
  sem_gancho meu
  git -C "$r" merge -q outro >/dev/null 2>&1
  poe app.py quatro
  grava --no-edit && [ "$(git -C "$r" rev-list --parents -n 1 HEAD | wc -w)" -eq 3 ]
  conferir "o que veio do outro lado do merge não é cobrado" 0 $?

  git -C "$r" checkout -q -b mais
  poe CLAUDE.md "regra dele" "token: $colega"
  sem_gancho mais
  git -C "$r" checkout -q "$base"
  poe CLAUDE.md "regra minha" "token: $colega"
  sem_gancho minha
  git -C "$r" merge -q mais >/dev/null 2>&1
  poe CLAUDE.md "regra dos dois" "token: $colega" "senha: $c"
  parou "$c" "CLAUDE.md:3 " --no-edit && [ "$(grep -c 'no lugar:' "$tmp/err")" -eq 1 ]
  conferir "a chave escrita ao resolver o conflito para" 0 $?

  # --- o que e de cada pessoa nunca entra, nem o que ja estava no git (AC-3603, AC-3606) ---
  # $1 = o caso, $2 = o caminho que a tela pede para tirar do git, $3 em diante = os argumentos do commit. Certo quando
  # o commit e recusado, a tela traz o git rm --cached desse caminho e o aviso para a equipe, e o HEAD nao anda.
  tira_pessoal() {
    caso=$1
    caminho=$2
    shift 2
    antes=$(git -C "$r" rev-parse -q --verify HEAD)
    grava "$@"
    rc=$?
    [ "$rc" -eq 1 ] && grep -qF -e "git rm --cached -f $caminho" "$tmp/err" && grep -qF -e "Avise a equipe" "$tmp/err" && [ "$(git -C "$r" rev-parse -q --verify HEAD)" = "$antes" ]
    conferir "settings.local.json e login do assistente param no commit: $caso" 0 $?
  }
  novo_repo pessoal
  poe CLAUDE.md regra
  poe .claude/settings.local.json '{}'
  sem_gancho base
  poe .claude/settings.local.json '{"x": 1}'
  tira_pessoal "o que ja estava no git e mudou" .claude/settings.local.json -m x
  grep -q 'troque a senha ou a chave' "$tmp/err"
  conferir "o settings.local.json que ja estava no git diz para trocar a senha ou a chave no serviço" 0 $?
  limpa
  poe pacotes/loja/.claude/settings.local.json '{}'
  tira_pessoal "em pacotes/loja/.claude/" pacotes/loja/.claude/settings.local.json -m x
  limpa
  poe .claude/.credentials.json '{}'
  tira_pessoal "o .credentials.json em .claude/" .claude/.credentials.json -m x
  limpa
  poe .opencode/auth.json '{}'
  tira_pessoal "o auth.json em .opencode/" .opencode/auth.json -m x
  grep -q 'troque a senha ou a chave' "$tmp/err"
  conferir "o login que pode ter subido diz para trocar a senha ou a chave no serviço" 0 $?
  limpa
  # o caminho com espaço e acento: o comando da tela, executado de verdade, tira o arquivo do indice e o deixa no disco
  poe "pacotes/área com espaço/.claude/settings.local.json" '{}'
  antes=$(git -C "$r" rev-parse -q --verify HEAD)
  grava -m x
  rc=$?
  linha=$(grep -F -e 'git rm --cached ' "$tmp/err")
  [ "$rc" -eq 1 ] && [ -n "$linha" ] && [ "$(git -C "$r" rev-parse -q --verify HEAD)" = "$antes" ]
  # shellcheck disable=SC2319 # o codigo da condicao e o que se confere
  conferir "settings.local.json e login do assistente param no commit: em pasta com espaço e acento" 0 $?
  (cd "$r" && eval "$linha") >/dev/null 2>&1
  printf 'seguinte\n' >"$r/seguinte.txt"
  git -C "$r" add seguinte.txt
  grava -m seguinte && [ -f "$r/pacotes/área com espaço/.claude/settings.local.json" ] &&
    [ -z "$(git -C "$r" ls-files -- 'pacotes/área com espaço/.claude/settings.local.json')" ]
  conferir "tirar o settings.local.json do git passa: o comando da tela, com espaço e acento, e o commit seguinte" 0 $?
  limpa
  printf '%s\n' '{"x": 2}' >"$r/.claude/settings.local.json"
  tira_pessoal "com commit -a" .claude/settings.local.json -a -m x
  limpa
  # o que o kit.json manda versionar_apesar continua barrado: so o que a lista fixa nao cobre passa por la
  printf '%s\n' '{"git": {"liberar": [".claude/"], "versionar_apesar": [".claude/settings.local.json"]}}' >"$r/spec/_fontes/kit.json"
  printf '%s\n' '{"x": 3}' >"$r/.claude/settings.local.json"
  git -C "$r" add -A
  tira_pessoal "o versionar_apesar do kit.json nao solta" .claude/settings.local.json -m x
  limpa
  printf '%s\n' '{"git": {"liberar": [".claude/"]}}' >"$r/spec/_fontes/kit.json"

  novo_repo renomeia
  poe CLAUDE.md regra
  poe .claude/outro.json '{}'
  sem_gancho base
  git -C "$r" mv .claude/outro.json .claude/settings.local.json
  tira_pessoal "renomeado para esse nome" .claude/settings.local.json -m x

  # o disco adiante do indice (o arquivo preparado e regravado depois): sem o -f, o git rm --cached sai 1
  # $1 = o caso. Roda o comando da tela e confere que ele sai 0, tira do indice e deixa no disco o que a pessoa gravou.
  tira_com_disco_adiante() {
    printf '%s\n' '{"disco": 2}' >"$r/.claude/settings.local.json"
    tira_pessoal "$1" .claude/settings.local.json -m x
    linha=$(grep -F -e 'git rm --cached ' "$tmp/err")
    (cd "$r" && eval "$linha") >/dev/null 2>&1 &&
      [ -z "$(git -C "$r" ls-files -- .claude/settings.local.json)" ] && grep -qF disco "$r/.claude/settings.local.json"
    conferir "o comando da tela sai 0 e deixa o arquivo no disco: $1" 0 $?
  }
  novo_repo adiante
  poe CLAUDE.md regra
  sem_gancho base
  poe .claude/settings.local.json '{"x": 1}'
  tira_com_disco_adiante "arquivo novo regravado depois de preparado"
  novo_repo adiantevelho
  poe CLAUDE.md regra
  poe .claude/settings.local.json '{}'
  sem_gancho base
  poe .claude/settings.local.json '{"x": 1}'
  tira_com_disco_adiante "arquivo que ja estava no git, regravado depois de preparado"

  # a mudanca de tipo (T): o link versionado que vira arquivo de verdade
  novo_repo tipo
  poe CLAUDE.md regra
  poe .claude/outro.json '{}'
  if ln -s outro.json "$r/.claude/settings.local.json" 2>/dev/null && [ -L "$r/.claude/settings.local.json" ]; then
    git -C "$r" add -A
    sem_gancho base
    rm -f "$r/.claude/settings.local.json"
    poe .claude/settings.local.json '{"x": 1}'
    tira_pessoal "o link que vira settings.local.json" .claude/settings.local.json -m x
  fi

  # o projeto que nao versiona a .claude/ e ja tem o arquivo no git: a tela ainda traz o git rm --cached
  novo_repo semversao
  rm -f "$r/spec/_fontes/kit.json"
  poe CLAUDE.md regra
  poe .claude/settings.local.json '{}'
  sem_gancho base
  poe .claude/settings.local.json '{"x": 1}'
  tira_pessoal "num projeto que nao versiona a .claude/" .claude/settings.local.json -m x

  # o que passa: tirar do git, o que fica fora de .claude/ e .opencode/, e o settings.json
  novo_repo passa
  poe CLAUDE.md regra
  poe .claude/settings.local.json '{}'
  sem_gancho base
  poe src/auth.json '{}'
  poe meu.claude/auth.json '{}'
  poe src/settings.local.json '{}'
  poe .claude/settings.json '{}'
  grava -m fora
  conferir "auth.json e settings.local.json fora de .claude/ e .opencode/ passam, e o .claude/settings.json tambem" 0 $?
  git -C "$r" rm -q --cached .claude/settings.local.json
  grava -m tira && [ -f "$r/.claude/settings.local.json" ] && [ -z "$(git -C "$r" ls-files -- .claude/settings.local.json)" ]
  conferir "tirar o settings.local.json do git passa: o commit so tira, e o arquivo segue no disco" 0 $?

  # junto de outra mudança, o commit que só tira o arquivo segue: a retirada (D) não entra no filtro
  novo_repo junto
  poe CLAUDE.md regra
  poe .claude/settings.local.json '{}'
  poe app.py um
  sem_gancho base
  git -C "$r" rm -q --cached .claude/settings.local.json
  printf '%s\n' dois >"$r/app.py"
  git -C "$r" add app.py
  grava -m junto
  conferir "tirar o settings.local.json do git passa: junto de outra mudança, o commit segue" 0 $?

  # o merge: o que veio do colega passa; a versao que a pessoa escreve ao resolver para, e o git rm --cached da tela passa
  novo_repo mergepessoal
  poe app.py um
  poe .claude/settings.local.json '{}'
  sem_gancho base
  base=$(git -C "$r" symbolic-ref --short HEAD)
  git -C "$r" checkout -q -b outro
  poe app.py dois
  poe .claude/settings.local.json '{"de": "colega"}'
  sem_gancho outro
  git -C "$r" checkout -q "$base"
  poe .claude/settings.local.json '{"minha": 1}'
  sem_gancho minha
  git -C "$r" merge -q outro >/dev/null 2>&1
  poe .claude/settings.local.json '{"minha": 2}'
  tira_pessoal "no merge, a versao que a pessoa escreve ao resolver" .claude/settings.local.json --no-edit
  export GIT_LITERAL_PATHSPECS=1
  tira_pessoal "no merge, com git --literal-pathspecs" .claude/settings.local.json --no-edit
  unset GIT_LITERAL_PATHSPECS
  git -C "$r" rm -q --cached .claude/settings.local.json
  grava --no-edit && [ "$(git -C "$r" rev-list --parents -n 1 HEAD | wc -w)" -eq 3 ]
  conferir "tirar o settings.local.json do git passa: o merge resolvido com o git rm --cached da tela" 0 $?

  # --- a peca que nao roda nao prende o commit, e o aviso nao traz a chave ---
  novo_repo falha
  mkdir "$tmp/chave/falso"
  # $1 = o caso, $2 = o PATH do commit
  segue() {
    poe CLAUDE.md "$1" "token: $c"
    (PATH="$2" && export PATH && git -C "$r" commit -q -m x) >"$tmp/err" 2>&1 &&
      grep -q 'não deu para procurar chave' "$tmp/err" && ! grep -qF -e "$c" "$tmp/err"
    conferir "sem a conferencia o commit segue com aviso: $1" 0 $?
  }
  for saida in 1 2; do
    printf '#!/bin/sh\necho "%s" >&2\nexit %s\n' "$c" "$saida" >"$tmp/chave/falso/python3"
    chmod +x "$tmp/chave/falso/python3"
    segue "python3 que sai $saida sem achado" "$tmp/chave/falso:$PATH"
  done
  mkdir "$tmp/chave/sem-python"
  for ferramenta in sh bash env git head dirname; do
    ln -s "$(command -v "$ferramenta")" "$tmp/chave/sem-python/$ferramenta"
  done
  segue "sem python3" "$tmp/chave/sem-python"

  # O hook de verdade, no leiaute em que o teste esta (kit ou projeto), acha a peca.
  novo_repo leiaute
  git -C "$r" config core.hooksPath "$orig"
  rm "$r/spec/_fontes/kit.json"
  printf '{"git": {"liberar": ["CLAUDE.md"]}}\n' >"$r/spec/_fontes/kit.json"
  poe CLAUDE.md "token: $c"
  (cd "$r" && sh "$orig/pre-commit") >"$tmp/err" 2>&1
  [ $? -eq 1 ] && grep -qF -e "CLAUDE.md:1 " "$tmp/err"
  conferir "a chave num arquivo do ambiente para no commit: o hook acha a peca onde ela mora" 0 $?
else
  echo "pulado: casos da chave (nao ha pre-commit e segredos.py ao lado do harness)"
fi

# --- commit-msg ---

echo "ajuste do badge" > msg-ruim
echo "fix(funil): o badge volta" > msg-boa

sh "$hooks/commit-msg" msg-ruim >/dev/null 2>&1
conferir "commit-msg sem config do commitlint e sem gatilho sai da frente" 0 $?

printf 'fix(x): y\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n' > msg-marca
sh "$hooks/commit-msg" msg-marca >/dev/null 2>&1
conferir "commit-msg recusa a marca de ferramenta de IA" 1 $?
printf 'fix(x): y\n\nCo-Authored-By: Fulana <fulana@exemplo.com>\n' > msg-humano
sh "$hooks/commit-msg" msg-humano >/dev/null 2>&1
conferir "commit-msg deixa passar co-autor humano" 0 $?

touch commitlint.config.js
sh "$hooks/commit-msg" msg-ruim >/dev/null 2>&1
conferir "commit-msg com config e sem node_modules pede npm install" 1 $?
mv commitlint.config.js commitlint.desligado

if [ -n "$raiz" ] && [ -x "$raiz/node_modules/.bin/commitlint" ]; then
  (cd "$raiz" && sh "$orig/commit-msg" "$tmp/msg-ruim") >/dev/null 2>&1
  conferir "commit-msg recusa cabecalho fora do formato" 1 $?
  (cd "$raiz" && sh "$orig/commit-msg" "$tmp/msg-boa") >/dev/null 2>&1
  conferir "commit-msg aceita cabecalho no formato" 0 $?
else
  pulou=2
fi

# --- frente-trailer, chamada pelo commit-msg antes do spec-acompanha (D21) ---
# Cada caso roda numa copia do commit-msg com stubs ao lado: a saida deles mostra a ordem das chamadas.
if [ -f "$hooks/commit-msg" ] && [ -f "$hooks/frente-trailer" ]; then
  ct="$tmp/ct"
  cs="$tmp/cs"
  mkdir "$ct" "$cs"
  cp "$hooks/commit-msg" "$ct/commit-msg"
  cp "$hooks/commit-msg" "$cs/commit-msg"
  printf '#!/bin/sh\necho "frente-trailer de teste" >&2\nexit 1\n' >"$ct/frente-trailer"
  printf '#!/bin/sh\nexit 0\n' >"$ct/spec-acompanha"
  printf '#!/bin/sh\nexit 0\n' >"$cs/frente-trailer"
  printf '#!/bin/sh\necho "spec-acompanha de teste" >&2\nexit 1\n' >"$cs/spec-acompanha"
  chmod +x "$ct/frente-trailer" "$ct/spec-acompanha" "$cs/frente-trailer" "$cs/spec-acompanha"

  (cd "$tmp" && sh "$ct/commit-msg" "$tmp/msg-boa") >/dev/null 2>"$tmp/err"
  conferir "commit-msg chama a frente-trailer ao lado e obedece a saida dela" 1 $?
  grep -q 'frente-trailer de teste' "$tmp/err"
  conferir "commit-msg mostra o que a frente-trailer recusou" 0 $?

  (cd "$tmp" && sh "$hooks/commit-msg" "$tmp/msg-boa") >/dev/null 2>&1
  conferir "frente-trailer-sem-miolo-passa: sem frentes.sh ao lado, o commit-msg segue e passa" 0 $?

  (cd "$tmp" && sh "$cs/commit-msg" "$tmp/msg-boa") >/dev/null 2>"$tmp/err"
  conferir "commit-msg-segue-chamando-spec-acompanha: com a frente-trailer passando, o spec-acompanha ainda roda" 1 $?
  grep -q 'spec-acompanha de teste' "$tmp/err"
  conferir "commit-msg-segue-chamando-spec-acompanha: a recusa vem do spec-acompanha" 0 $?

  # Sem o spec-acompanha ao lado: o commit para, diz o arquivo e o comando que o traz, e nao cai no "not found".
  mkdir "$tmp/sem-sa"
  cp "$hooks/commit-msg" "$tmp/sem-sa/commit-msg"
  cp "$cs/frente-trailer" "$tmp/sem-sa/frente-trailer"
  (cd "$tmp" && sh "$tmp/sem-sa/commit-msg" "$tmp/msg-boa") >/dev/null 2>"$tmp/err"
  conferir "commit-msg sem spec-acompanha ao lado: o commit para" 1 $?
  grep -q "falta $tmp/sem-sa/spec-acompanha" "$tmp/err"
  conferir "commit-msg sem spec-acompanha: a mensagem diz o arquivo que falta" 0 $?
  grep -q 'npx @bsdesenv/prumo atualizar --aplicar' "$tmp/err"
  conferir "commit-msg sem spec-acompanha: a mensagem traz o comando que o devolve" 0 $?
  grep -q 'not found' "$tmp/err"
  conferir "commit-msg sem spec-acompanha: sem o 'not found' do shell" 1 $?
else
  echo "pulado: casos do frente-trailer (nao ha commit-msg e frente-trailer ao lado do harness)"
fi

# --- spec-acompanha, spec versionada (modo stage) ---

# Repo proprio, para o stage de cada caso nao vazar para o dos de cima.
sp="$tmp/sp"
mkdir "$sp"
git -C "$sp" init -q -b main . 2>/dev/null || git -C "$sp" init -q .
git -C "$sp" config user.email harness@exemplo.invalid
git -C "$sp" config user.name harness
git -C "$sp" config commit.gpgsign false
mkdir -p "$sp/spec/features" "$sp/backend/database/migrations" "$sp/backend/app/Http/Controllers" \
  "$sp/backend/routes" "$sp/src/modules"
for f in spec/produto.md spec/regras.md spec/estado.md spec/features/x.md \
  backend/app/Http/Controllers/VagaController.php backend/routes/api.php; do echo base >"$sp/$f"; done
git -C "$sp" add -A
git -C "$sp" commit -q -m "chore: base"

# Cada caso: desfaz o stage, aplica as mudancas ($2 em diante: arquivo a tocar), confere.
acompanha() {
  # $1 = mensagem (arquivo), restante = arquivos a tocar e por no stage
  msg="$1"; shift
  git -C "$sp" reset -q --hard
  git -C "$sp" clean -qfd
  for f in "$@"; do
    mkdir -p "$sp/$(dirname "$f")"
    date +%s%N >>"$sp/$f"
    git -C "$sp" add "$f"
  done
  (cd "$sp" && sh "$hooks/spec-acompanha" "$tmp/$msg") >"$tmp/err" 2>&1
}
printf 'feat(x): y\n' >"$tmp/m-nenhuma"
printf 'feat(x): y\n\nSpec-OK: o modulo ja esta descrito\n' >"$tmp/m-ok"
printf 'feat(x): y\n\nSpec-OK: ok\n' >"$tmp/m-curta"
printf 'feat(x): y\n\n# Spec-OK: o modulo ja esta descrito\n# ------------------------ >8 ------------------------\nSpec-OK: depois da tesoura, nao vale\n' >"$tmp/m-comentada"
mig=backend/database/migrations/2026_10_04_000000_cria_x.php

acompanha m-nenhuma "$mig"
conferir "spec-acompanha: migration nova sem spec reprova" 1 $?
head -n 1 "$tmp/err" | grep -q '^.\{0,10\}commit-msg: este commit toca código que a spec/ descreve e não traz a spec/ junto\.'
conferir "spec-acompanha: a primeira linha e a decisao" 0 $?
acompanha m-nenhuma "$mig" spec/produto.md
conferir "spec-acompanha: migration nova com spec/produto.md passa" 0 $?
acompanha m-nenhuma "$mig" spec/estado.md
conferir "spec-acompanha: migration nova com so spec/estado.md reprova" 1 $?
acompanha m-ok "$mig"
conferir "spec-acompanha: trailer Spec-OK com motivo valido passa" 0 $?
acompanha m-curta "$mig"
conferir "spec-acompanha: trailer com motivo curto reprova" 1 $?
acompanha m-comentada "$mig"
conferir "spec-acompanha: trailer so em linha comentada ou apos a tesoura reprova" 1 $?
SPEC_OK=1 acompanha m-nenhuma "$mig"
conferir "spec-acompanha: SPEC_OK=1 sem trailer reprova" 1 $?
acompanha m-nenhuma backend/app/Http/Controllers/VagaController.php
conferir "spec-acompanha: controller existente modificado passa" 0 $?
acompanha m-nenhuma backend/app/Http/Controllers/NovoController.php
conferir "spec-acompanha: controller novo sem spec reprova" 1 $?
acompanha m-nenhuma src/modules/exemplo/Nova.vue spec/features/x.md
conferir "spec-acompanha: arquivo novo em src/modules com spec/features passa" 0 $?
acompanha m-nenhuma backend/routes/api.php
conferir "spec-acompanha: routes modificado sem spec reprova" 1 $?

git -C "$sp" reset -q --hard
git -C "$sp" clean -qfd
mkdir -p "$sp/backend/database/migrations"
echo x >>"$sp/$mig"
git -C "$sp" add "$mig"
echo "$(git -C "$sp" rev-parse HEAD)" >"$sp/.git/MERGE_HEAD"
(cd "$sp" && sh "$hooks/spec-acompanha" "$tmp/m-nenhuma") >/dev/null 2>&1
conferir "spec-acompanha: merge em curso passa" 0 $?
rm "$sp/.git/MERGE_HEAD"

git -C "$sp" reset -q --hard
git -C "$sp" clean -qfd
mkdir -p "$sp/backend/database/migrations"
echo x >>"$sp/$mig"
git -C "$sp" add "$mig"
mv "$sp/spec" "$tmp/spec-guardada"
(cd "$sp" && sh "$hooks/spec-acompanha" "$tmp/m-nenhuma") >/dev/null 2>&1
conferir "spec-acompanha: sem spec/ no repo passa" 0 $?
mv "$tmp/spec-guardada" "$sp/spec"

# --- spec-acompanha, spec fora do git (modo mtime) ---

sm="$tmp/sm"
mkdir "$sm"
git -C "$sm" init -q -b main . 2>/dev/null || git -C "$sm" init -q .
git -C "$sm" config user.email harness@exemplo.invalid
git -C "$sm" config user.name harness
git -C "$sm" config commit.gpgsign false
mkdir -p "$sm/spec/features" "$sm/backend/database/migrations" "$sm/backend/app/Http/Controllers" \
  "$sm/backend/routes" "$sm/src/modules"
echo spec >"$sm/.git/info/exclude"
for f in backend/app/Http/Controllers/VagaController.php backend/routes/api.php; do echo base >"$sm/$f"; done
for f in spec/produto.md spec/regras.md spec/estado.md spec/features/x.md; do echo base >"$sm/$f"; done
git -C "$sm" add -A
git -C "$sm" commit -q -m "chore: base"
ct=$(git -C "$sm" log -1 --format=%ct)

# Poe o mtime de um doc da spec: antes ou depois do ultimo commit (delta em segundos). Pelo python3,
# que faz o mesmo que o touch -d @N do GNU (cria se falta), porque o touch do macOS nao aceita @N.
datar() {
  python3 -c 'import os, sys; t = int(sys.argv[2]); open(sys.argv[1], "a", encoding="utf-8").close(); os.utime(sys.argv[1], (t, t))' \
    "$sm/$1" "$((ct + $2))"
}
# Todos os docs velhos: nenhum acompanhou o commit.
envelhecer() { for f in spec/produto.md spec/regras.md spec/estado.md spec/features/x.md; do datar "$f" -100; done; }

acompanha_mtime() {
  msg="$1"; shift
  git -C "$sm" reset -q --hard
  git -C "$sm" clean -qfd
  for f in "$@"; do
    mkdir -p "$sm/$(dirname "$f")"
    date +%s%N >>"$sm/$f"
    git -C "$sm" add "$f"
  done
  (cd "$sm" && sh "$hooks/spec-acompanha" "$tmp/$msg") >"$tmp/err" 2>&1
}

envelhecer
acompanha_mtime m-nenhuma "$mig"
conferir "spec-acompanha mtime: migration nova com a spec velha reprova" 1 $?
head -n 1 "$tmp/err" | grep -q 'commit-msg: este commit toca código que a spec/ descreve'
conferir "spec-acompanha mtime: a primeira linha e a decisao" 0 $?
grep -q 'atualizar o doc aceito' "$tmp/err"
conferir "spec-acompanha mtime: a saida 1 pede atualizar o doc aceito" 0 $?
grep -q 'git add' "$tmp/err"
conferir "spec-acompanha mtime: nao manda dar git add" 1 $?

datar spec/produto.md 5
acompanha_mtime m-nenhuma "$mig"
conferir "spec-acompanha mtime: doc aceito mais novo que o commit passa" 0 $?

# macOS: o stat do BSD nao tem -c, e o mtime vem do -f %m. Sem ele o doc parecia de 1970 e reprovava.
bsd="$tmp/bsd"
mkdir -p "$bsd"
# O falso tira o mtime do python3, e nao do stat de verdade: no macOS o de verdade e o proprio BSD,
# que recusa o -c.
cat >"$bsd/stat" <<'FALSO'
#!/bin/sh
case "$1" in -f) exec python3 -c 'import os, sys; print(int(os.stat(sys.argv[1]).st_mtime))' "$3" ;; esac
echo "stat: illegal option -- ${1#-}" >&2
exit 1
FALSO
chmod +x "$bsd/stat"
(PATH="$bsd:$PATH"; acompanha_mtime m-nenhuma "$mig")
conferir "spec-acompanha mtime: com o stat do BSD (macOS), doc aceito mais novo passa" 0 $?
envelhecer
(PATH="$bsd:$PATH"; acompanha_mtime m-nenhuma "$mig")
conferir "spec-acompanha mtime: com o stat do BSD (macOS), spec velha reprova" 1 $?

envelhecer
datar spec/produto.md 0
acompanha_mtime m-nenhuma "$mig"
conferir "spec-acompanha mtime: doc no mesmo segundo do commit passa (-ge)" 0 $?

envelhecer
datar spec/estado.md 5
acompanha_mtime m-nenhuma "$mig"
conferir "spec-acompanha mtime: so um doc nao aceito pelo gatilho reprova" 1 $?

envelhecer
acompanha_mtime m-ok "$mig"
conferir "spec-acompanha mtime: trailer Spec-OK com motivo valido passa" 0 $?
acompanha_mtime m-curta "$mig"
conferir "spec-acompanha mtime: trailer com motivo curto reprova" 1 $?

envelhecer
acompanha_mtime m-nenhuma backend/app/Http/Controllers/VagaController.php
conferir "spec-acompanha mtime: controller existente modificado passa" 0 $?
acompanha_mtime m-nenhuma backend/routes/api.php
conferir "spec-acompanha mtime: routes modificado com a spec velha reprova" 1 $?

envelhecer
acompanha_mtime m-nenhuma src/modules/a/Nova.vue
conferir "spec-acompanha mtime: arquivo novo em src/modules com a spec velha reprova" 1 $?
datar spec/features/x.md 5
acompanha_mtime m-nenhuma src/modules/a/Nova.vue
conferir "spec-acompanha mtime: doc em pasta (spec/features/) mais novo passa" 0 $?

if [ -f "$hooks/pre-push" ]; then
# --- pre-push ---

git commit -q --allow-empty -m "chore: a"
a=$(git rev-parse HEAD)
empurrar "$a" main
conferir "pre-push sem nenhuma tag v* sai da frente" 0 $?

git tag -a v1.0.0 -m v1.0.0
git commit -q --allow-empty -m "fix: b"
b=$(git rev-parse HEAD)
empurrar "$b" main
conferir "pre-push recusa commit sem tag na branch de deploy" 1 $?
empurrar "$a" main
conferir "pre-push aceita commit com tag na branch de deploy" 0 $?
empurrar "$b" outra
conferir "pre-push ignora outra branch" 0 $?
empurrar "$zero" main
conferir "pre-push ignora remocao da branch" 0 $?

# --- pre-push na branch de release (aviso, nao recusa) ---

# Stub do comando de release: no --dry-run imprime a linha que a ferramenta imprime; sem ele,
# commita e cria a tag, como a de verdade.
cat >"$tmp/release-stub.sh" <<'STUB'
#!/bin/sh
case "$*" in
  *--dry-run*) echo "bumping version in package.json from 1.0.0 to 1.0.1"; exit 0 ;;
esac
git commit -q --allow-empty -m "chore(release): 1.0.1" && git tag -a v1.0.1 -m v1.0.1
STUB
chmod +x "$tmp/release-stub.sh"
export PRE_PUSH_COMANDO_RELEASE="$tmp/release-stub.sh"
marca="$tmp/.git/release-avisada"

# Empurra para a trabalho sem terminal controlador (setsid) e guarda o stderr em $tmp/err.
empurrar_sem_terminal() {
  if command -v setsid >/dev/null 2>&1; then
    printf 'refs/heads/x %s refs/heads/trabalho %s\n' "$1" "$zero" | setsid -w sh "$hooks/pre-push" >/dev/null 2>"$tmp/err"
  else
    printf 'refs/heads/x %s refs/heads/trabalho %s\n' "$1" "$zero" | sh "$hooks/pre-push" >/dev/null 2>"$tmp/err"
  fi
}
# Empurra com a resposta da pergunta simulada ($2).
empurrar_responde() {
  printf 'refs/heads/x %s refs/heads/trabalho %s\n' "$1" "$zero" | PRE_PUSH_RESPOSTA="$2" sh "$hooks/pre-push" >/dev/null 2>"$tmp/err"
}

empurrar "$a" trabalho
conferir "pre-push trabalho: topo com tag passa" 0 $?

empurrar_sem_terminal "$b"
conferir "pre-push trabalho: sem terminal e sem aviso previo para o push" 1 $?
head -n 1 "$tmp/err" | grep -q 'a trabalho vai subir sem release (seria a v1.0.1, patch)\. Com release: .* e sincronize\. Sem release: sincronize de novo\.'
conferir "pre-push trabalho: a primeira linha carrega versao, tipo e decisao" 0 $?
[ "$(cat "$marca" 2>/dev/null)" = "$b" ]
conferir "pre-push trabalho: grava o SHA avisado na marca" 0 $?

empurrar_sem_terminal "$b"
conferir "pre-push trabalho: segundo push do mesmo SHA passa" 0 $?

git commit -q --allow-empty -m "fix: c"
c=$(git rev-parse HEAD)
empurrar_sem_terminal "$c"
conferir "pre-push trabalho: commit novo avisa de novo" 1 $?

git commit -q --allow-empty -m "fix: d"
d=$(git rev-parse HEAD)
empurrar_responde "$d" n
conferir "pre-push trabalho: terminal com n deixa passar" 0 $?

echo x >t.txt
git add t.txt
git commit -q -m "fix: e"
e=$(git rev-parse HEAD)
echo y >t.txt
tags_antes=$(git tag --list 'v*' | wc -l)
empurrar_responde "$e" s
conferir "pre-push trabalho: terminal com s e arvore suja recusa" 1 $?
[ "$(git tag --list 'v*' | wc -l)" -eq "$tags_antes" ]
conferir "pre-push trabalho: a recusa por arvore suja nao cria tag" 0 $?
git checkout -q -- t.txt

empurrar_responde "$e" s
conferir "pre-push trabalho: terminal com s e arvore limpa cria a release e para" 1 $?
[ -n "$(git tag --points-at HEAD --list 'v1.0.1')" ]
conferir "pre-push trabalho: a release criou a tag no topo" 0 $?
empurrar_sem_terminal "$(git rev-parse HEAD)"
conferir "pre-push trabalho: nenhum commit desde a tag passa" 0 $?

# --- pre-push na branch de release com a verificacao da doc ---

# Cada caso parte de um SHA novo e de marcas limpas. Release pendente: $b.. ja nao e topo com tag,
# entao todo commit novo desde v1.0.1 tem release pendente.
git commit -q --allow-empty -m "fix: g"
g=$(git rev-parse HEAD)
export PRE_PUSH_COMANDO_VERIFICAR=true
git tag -a v1.0.2 -m v1.0.2
empurrar_sem_terminal "$g"
conferir "pre-push trabalho: verificacao verde e sem release pendente nao para" 0 $?

git commit -q --allow-empty -m "fix: h"
h=$(git rev-parse HEAD)
git tag -a v1.0.3 -m v1.0.3
export PRE_PUSH_COMANDO_VERIFICAR=false
empurrar_responde "$h" n
conferir "pre-push trabalho: verificacao vermelha com terminal nao para" 0 $?
grep -q 'divergem do código' "$tmp/err"
conferir "pre-push trabalho: com terminal avisa a divergencia" 0 $?

git commit -q --allow-empty -m "fix: i"
i=$(git rev-parse HEAD)
git tag -a v1.0.4 -m v1.0.4
empurrar_sem_terminal "$i"
conferir "pre-push trabalho: verificacao vermelha sem terminal para" 1 $?
head -n 1 "$tmp/err" | grep -q '^pre-push: a doc ou o inventário divergem do código; rode sh '
conferir "pre-push trabalho: a primeira linha carrega a decisao da verificacao" 0 $?
empurrar_sem_terminal "$i"
conferir "pre-push trabalho: segundo push do mesmo SHA com verificacao vermelha passa" 0 $?

git commit -q --allow-empty -m "fix: j"
j=$(git rev-parse HEAD)
empurrar_sem_terminal "$j"
conferir "pre-push trabalho: release pendente e verificacao vermelha sem terminal param" 1 $?
grep -q 'divergem do código' "$tmp/err" && grep -q 'vai subir sem release' "$tmp/err"
conferir "pre-push trabalho: a parada unica traz as duas mensagens" 0 $?
empurrar_sem_terminal "$j"
conferir "pre-push trabalho: segundo push depois da parada unica passa" 0 $?
unset PRE_PUSH_COMANDO_VERIFICAR

git commit -q --allow-empty -m "fix: f"
empurrar "$(git rev-parse HEAD)" main
conferir "pre-push main sem tag continua recusando" 1 $?

else
  echo "pulado: casos do pre-push (nao ha pre-push ao lado do harness)"
fi

echo "$passou passaram, $falhou falharam, $pulou pulados"
[ "$pulou" -eq 0 ] || echo "  (os casos com o commitlint de verdade: nao ha commitlint instalado aqui)"
[ "$falhou" -eq 0 ]
