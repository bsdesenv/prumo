#!/bin/sh
# Harness do ./prumo (pecas/scripts/prumo), o atalho de dentro do projeto.
#
# Cada projeto é uma pasta nova do mktemp, como um instalado: a raiz com o atalho do kit, e spec/_fontes com o
# kit.json e, quando o caso pede, o frentes.sh de verdade ou um de mentira. Em volta, um npx de mentira no PATH:
# imprime a pasta, os argumentos um por linha, a PRUMO_ATALHO e se o teclado é um terminal, e sai com MOCK_RC
# (5 por padrão). Nada de rede; HOME e a configuração do git são isolados.
#
# Uso: sh pecas/scripts/prumo.test.sh

set -u
DIR=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)

T=$(mktemp -d "${TMPDIR:-/tmp}/prumo-test.XXXXXX") || exit 1
T=$(CDPATH='' cd -- "$T" && pwd -P)
trap 'rm -rf "$T"' EXIT
trap 'exit 1' HUP INT TERM

# Isola do git e da casa do usuário: nada de config global, nada de variável herdada do atalho.
mkdir -p "$T/home"
HOME=$T/home
export HOME
GIT_CONFIG_NOSYSTEM=1
export GIT_CONFIG_NOSYSTEM
GIT_CONFIG_GLOBAL=/dev/null
export GIT_CONFIG_GLOBAL
unset PRUMO_ATALHO MOCK_RC

passou=0
falhou=0
falhas=""

ok() { passou=$((passou + 1)); }
falha() {
  falhou=$((falhou + 1))
  falhas="${falhas}  FALHA $1: $2
"
}
# codigo <caso> <esperado> <obtido>
codigo() {
  if [ "$2" = "$3" ]; then ok; else falha "$1" "saída $3, esperado $2"; fi
}
# igual <caso> <esperado> <obtido>
igual() {
  if [ "$2" = "$3" ]; then ok; else falha "$1" "esperado [$2], obtido [$3]"; fi
}
# linha <caso> <linha inteira> <saída>: a saída tem essa linha, exata
linha() {
  if printf '%s\n' "$3" | grep -qxF -- "$2"; then ok; else falha "$1" "falta a linha [$2] em [$3]"; fi
}
# trecho <caso> <texto> <saída>: a saída contém o texto
trecho() {
  case $3 in *"$2"*) ok ;; *) falha "$1" "falta [$2] em [$3]" ;; esac
}
# nao_tem <caso> <texto> <saída>: a saída não contém o texto
nao_tem() {
  case $3 in *"$2"*) falha "$1" "não devia ter [$2] em [$3]" ;; *) ok ;; esac
}

# O npx de mentira: a pasta, os argumentos um por linha, a variável, e se o teclado é um terminal.
mkdir -p "$T/bin" "$T/semnpx"
cat > "$T/bin/npx" <<'FIM'
#!/bin/sh
[ -t 0 ] && t=sim || t=nao
printf 'NPX pasta=%s teclado=%s atalho=%s\n' "$(basename "$PWD")" "$t" "${PRUMO_ATALHO:-}"
for a in "$@"; do printf 'arg=%s\n' "$a"; done
exit "${MOCK_RC:-5}"
FIM
chmod 755 "$T/bin/npx"
# O frentes.sh de mentira: a pasta de quem chamou, e os argumentos.
cat > "$T/frentes-falso.sh" <<'FIM'
#!/bin/sh
printf 'FRENTES pasta=%s\n' "$(basename "$PWD")"
for a in "$@"; do printf 'arg=%s\n' "$a"; done
FIM
# Um PATH sem npx nem node: só os comandos que o atalho e o frentes usam.
for c in sh sed dirname basename git awk cat grep sort uniq tr cut head tail mktemp rm mkdir mv cp ls date env \
  printf find wc tee comm paste python3; do
  p=$(command -v "$c") && [ -x "$p" ] && ln -s "$p" "$T/semnpx/$c"
done
com=$T/bin:$PATH
sem=$T/semnpx

# O teclado num terminal de verdade: o teclado.py roda o comando com um pty na entrada.
cat > "$T/teclado.py" <<'FIM'
import os, pty, subprocess, sys
# teclado.py <pasta> <comando...>: o comando com um terminal na entrada; a saída vai ao stdout.
mestre, escravo = pty.openpty()
r = subprocess.run(sys.argv[2:], cwd=sys.argv[1], stdin=escravo, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
os.close(escravo)
os.close(mestre)
sys.stdout.buffer.write(r.stdout)
sys.exit(r.returncode)
FIM

N=0
P=
# projeto: pasta nova com a raiz, o atalho do kit e o git; sem spec/_fontes.
projeto() {
  N=$((N + 1))
  P=$T/p$N/proj
  mkdir -p "$P/sub/com espaco"
  cp "$DIR/prumo" "$P/prumo"
  chmod 755 "$P/prumo"
  git -C "$P" init -q
}
# kit_json <versao>: o spec/_fontes do projeto, com o kit.json de versao dada.
kit_json() {
  mkdir -p "$P/spec/_fontes"
  printf '{\n  "versao": "%s",\n  "outro": 1\n}\n' "$1" > "$P/spec/_fontes/kit.json"
}
frentes_real() {
  mkdir -p "$P/spec/_fontes"
  cp -R "$DIR/frentes" "$DIR/frentes.sh" "$P/spec/_fontes/"
}
frentes_falso() {
  mkdir -p "$P/spec/_fontes"
  cp "$T/frentes-falso.sh" "$P/spec/_fontes/frentes.sh"
}
# roda <PATH> <pasta> <comando...>: $o é a saída (stdout e stderr) e $c o código de saída.
roda() {
  r_path=$1
  r_dir=$2
  shift 2
  o=$(cd "$r_dir" && PATH=$r_path "$@" < /dev/null 2>&1)
  c=$?
}

# versao-do-projeto: o npx recebe a versão do kit.json; sem ela, latest.
projeto
kit_json "v1.12.0-3-gabc"
roda "$com" "$P" ./prumo painel
codigo versao-do-projeto 5 "$c"
linha versao-do-projeto "arg=@bsdesenv/prumo@1.12.0" "$o"
linha versao-do-projeto "NPX pasta=proj teclado=nao atalho=1" "$o"
linha versao-do-projeto "arg=painel" "$o"
kit_json "0.0.0-dev"
roda "$com" "$P" ./prumo painel
linha versao-do-projeto "arg=@bsdesenv/prumo@latest" "$o"
rm "$P/spec/_fontes/kit.json"
roda "$com" "$P" ./prumo painel
linha versao-do-projeto "arg=@bsdesenv/prumo@latest" "$o"

# argumento-com-espaco-inteiro: os argumentos chegam como foram digitados. "frentes x" não é frentes.
projeto
kit_json "v1.12.0"
frentes_falso
roda "$com" "$P" ./prumo painel "a b" ''
linha argumento-com-espaco-inteiro "arg=a b" "$o"
linha argumento-com-espaco-inteiro "arg=" "$o"
linha argumento-com-espaco-inteiro "arg=painel" "$o"
roda "$com" "$P" ./prumo "frentes x" assumir x.1
linha argumento-com-espaco-inteiro "arg=frentes x" "$o"
linha argumento-com-espaco-inteiro "arg=assumir" "$o"
nao_tem argumento-com-espaco-inteiro "FRENTES" "$o"
roda "$com" "$P" ./prumo frentes x
linha argumento-com-espaco-inteiro "FRENTES pasta=proj" "$o"

# codigo-de-saida: o código do npx é o do atalho, e o de frentes também.
projeto
kit_json "v1.12.0"
frentes_falso
MOCK_RC=7
export MOCK_RC
roda "$com" "$P" ./prumo painel
codigo codigo-de-saida 7 "$c"
unset MOCK_RC
roda "$com" "$P" ./prumo frentes x
codigo codigo-de-saida 0 "$c"

# atualizar-busca-a-mais-nova: o atualizar vai à versão mais nova, mesmo com o kit.json da versão antiga.
projeto
kit_json "v1.12.0"
roda "$com" "$P" ./prumo atualizar --aplicar
linha atualizar-busca-a-mais-nova "arg=@bsdesenv/prumo@latest" "$o"
linha atualizar-busca-a-mais-nova "arg=--aplicar" "$o"
linha atualizar-busca-a-mais-nova "NPX pasta=proj teclado=nao atalho=1" "$o"

# atualizar-conserta-o-que-falta: sem spec/_fontes, o frentes sai 2 com a linha de C1, e o atualizar roda.
projeto
roda "$com" "$P" ./prumo frentes frente
codigo atualizar-conserta-o-que-falta 2 "$c"
igual atualizar-conserta-o-que-falta \
  "prumo: faltam arquivos do prumo neste projeto (spec/_fontes). Rode: ./prumo atualizar --aplicar" "$o"
roda "$com" "$P" ./prumo atualizar --aplicar
linha atualizar-conserta-o-que-falta "arg=@bsdesenv/prumo@latest" "$o"

# frentes-sem-rede-e-sem-node: sem npx, o frentes segue; o painel diz o que falta e sai 1.
projeto
kit_json "v1.12.0"
frentes_real
roda "$sem" "$P" ./prumo frentes frente
codigo frentes-sem-rede-e-sem-node 1 "$c"
trecho frentes-sem-rede-e-sem-node "sem frente gravada" "$o"
roda "$sem" "$P" ./prumo ajuda frentes
codigo frentes-sem-rede-e-sem-node 0 "$c"
roda "$sem" "$P" ./prumo painel
codigo frentes-sem-rede-e-sem-node 1 "$c"
igual frentes-sem-rede-e-sem-node "prumo: falta o npx, que vem com o Node 22 ou mais novo (https://nodejs.org)." "$o"

# so-o-kit-json-e-o-frentes: com só esses dois em spec/_fontes, os dois caminhos funcionam, da subpasta também.
projeto
kit_json "v1.12.0-3-gabc"
frentes_falso
roda "$com" "$P/sub/com espaco" ../../prumo frentes x
codigo so-o-kit-json-e-o-frentes 0 "$c"
linha so-o-kit-json-e-o-frentes "FRENTES pasta=com espaco" "$o"
linha so-o-kit-json-e-o-frentes "arg=x" "$o"
roda "$com" "$P" ./prumo painel
linha so-o-kit-json-e-o-frentes "NPX pasta=proj teclado=nao atalho=1" "$o"
linha so-o-kit-json-e-o-frentes "arg=@bsdesenv/prumo@1.12.0" "$o"

# ajuda-frentes-pelo-atalho: ajuda frentes e help frentes são o frentes --help, com as duas seções e saída 0.
projeto
kit_json "v1.12.0"
frentes_real
roda "$com" "$P" ./prumo frentes --help
codigo ajuda-frentes-pelo-atalho 0 "$c"
ajuda_frentes=$o
trecho ajuda-frentes-pelo-atalho "Uso: ./prumo frentes <comando>" "$o"
trecho ajuda-frentes-pelo-atalho "Quem trabalha numa frente" "$o"
trecho ajuda-frentes-pelo-atalho "O assistente e os ganchos do git chamam" "$o"
roda "$com" "$P" ./prumo ajuda frentes
codigo ajuda-frentes-pelo-atalho 0 "$c"
igual ajuda-frentes-pelo-atalho "$ajuda_frentes" "$o"
roda "$com" "$P" ./prumo help frentes
codigo ajuda-frentes-pelo-atalho 0 "$c"
igual ajuda-frentes-pelo-atalho "$ajuda_frentes" "$o"
# sem subcomando, ou com um que não existe: a tela vai ao stderr, e o código é 2.
so=$(cd "$P" && PATH=$com ./prumo frentes < /dev/null 2> /dev/null)
cs=$?
codigo ajuda-frentes-pelo-atalho 2 "$cs"
igual ajuda-frentes-pelo-atalho "" "$so"
err=$(cd "$P" && PATH=$com ./prumo frentes nada < /dev/null 2>&1 > /dev/null)
trecho ajuda-frentes-pelo-atalho "não tem módulo nesta versão" "$err"
roda "$com" "$P" ./prumo frentes nada
codigo ajuda-frentes-pelo-atalho 2 "$c"
roda "$com" "$P" ./prumo ajuda
linha ajuda-frentes-pelo-atalho "arg=ajuda" "$o"

# remover-sem-a-variavel: o remover não se anuncia, mesmo com a variável herdada; os outros, sim.
projeto
kit_json "v1.12.0"
PRUMO_ATALHO=1
export PRUMO_ATALHO
roda "$com" "$P" ./prumo remover --simular
linha remover-sem-a-variavel "NPX pasta=proj teclado=nao atalho=" "$o"
roda "$com" "$P" ./prumo painel
linha remover-sem-a-variavel "NPX pasta=proj teclado=nao atalho=1" "$o"
unset PRUMO_ATALHO

# subpasta-com-espaco-no-nome: de uma subpasta, e pelo caminho inteiro de fora, a raiz é o projeto.
projeto
kit_json "v1.12.0"
roda "$com" "$P/sub/com espaco" ../../prumo painel
linha subpasta-com-espaco-no-nome "NPX pasta=proj teclado=nao atalho=1" "$o"
roda "$com" / "$P/prumo" painel
linha subpasta-com-espaco-no-nome "NPX pasta=proj teclado=nao atalho=1" "$o"

# teclado-chega-ao-comando: com um terminal na entrada, o comando vê o teclado.
projeto
kit_json "v1.12.0"
o=$(PATH=$com python3 "$T/teclado.py" "$P" "$P/prumo" painel 2>&1)
linha teclado-chega-ao-comando "NPX pasta=proj teclado=sim atalho=1" "$o"

echo "prumo.test: $passou ok, $falhou falha(s)"
if [ "$falhou" -ne 0 ]; then
  printf '%s' "$falhas"
  exit 1
fi
