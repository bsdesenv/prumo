#!/bin/sh
# A atualização de um projeto pelo pacote do npm, da versão anterior à de agora, provada sem rede.
#
# A versão anterior é a tag `v*.*.*` mais recente alcançável do HEAD (a que aponta para o HEAD não
# conta: se o HEAD é a tag, vale a anterior a ela), a mesma regra do experimento do atualizar.test.py.
# Cada versão vira um tarball de npm pack de verdade (o prepack gera o historico): a anterior, de um
# clone no checkout da tag; a de agora, de um clone do HEAD com os motores do working tree por cima
# (como o portas.test.sh). O projeto nasce pelo `prumo instalar` do tarball antigo; o tarball novo o
# diagnostica (sai 1, com `falta` ou `defasada`), o `atualizar --aplicar` o põe em dia (sai 0) e o
# diagnóstico seguinte não acha pendência. Por fim cada peça do projeto tem de ser igual à do pacote
# novo, e cada instância que a instalação nova do pacote novo traz tem de existir no projeto
# atualizado, nos dois runtimes. Depois se apaga cada instância que não é trava, validador nem receita
# (backup.sh, settings.local.json, .mcp.json e opencode.json): o diagnóstico a acusa (sai 1), o
# --aplicar a traz igual à da instalação nova, com o bit de execução, e o diagnóstico seguinte sai 0.
#
# Sem a tag anterior o harness não some calado: num clone raso (CI sem fetch-depth 0) falha; na
# primeira versão, sem tag antes dela, avisa que pulou e sai 0. No CI o checkout usa fetch-depth 0.
#
# Uso: sh atualizacao-pacote.test.sh
# A prova de mutação aponta ATUALIZACAO_ATUALIZAR e ATUALIZACAO_MAQUINA para cópias mutadas do
# atualizar.py e do maquina.json, que entram no kit novo no lugar dos do working tree.

set -u
KIT=$(cd "$(dirname "$0")/.." && pwd)
T=$(mktemp -d)
trap 'chmod -R u+w "$T" 2>/dev/null; rm -rf "$T"' EXIT
export HOME="$T/home" GIT_CONFIG_GLOBAL="$T/gitconfig" GIT_CONFIG_NOSYSTEM=1
export npm_config_cache="$T/cache" npm_config_userconfig="$T/npmrc"
export npm_config_update_notifier=false npm_config_audit=false npm_config_fund=false
export npm_config_loglevel=error
# O só-padrões e o CI do ambiente de quem roda não entram: a trava lê a lista da configuração isolada.
unset PRUMO PRUMO_SO_PADROES GITHUB_ACTIONS GITHUB_EVENT_NAME
mkdir -p "$HOME" "$T/cache" "$T/pack-antigo" "$T/pack-novo"
: > "$T/npmrc"
git config --global user.name Teste
git config --global user.email teste@example.com
git config --global init.defaultBranch main
# A lista de termos é inventada e vem só da chave prumo.termos, na configuração isolada (D1).
printf 'termo-de-teste\n' > "$T/termos-proibidos"
git config --global prumo.termos "$T/termos-proibidos"
ATUALIZAR=${ATUALIZACAO_ATUALIZAR:-$KIT/atualizar.py}
MAQUINA=${ATUALIZACAO_MAQUINA:-$KIT/maquina.json}

ok=0
falhas=0
conferir() {
  if [ "$2" = "$3" ]; then
    ok=$((ok + 1))
    printf 'ok     %s\n' "$1"
  else
    falhas=$((falhas + 1))
    printf 'FALHA  %s (esperado %s, veio %s)\n' "$1" "$2" "$3"
  fi
}
resumir() {
  printf 'atualizacao-pacote: %s ok, %s falha(s)\n' "$ok" "$falhas"
  exit 1
}

# 1. A versão anterior: a tag mais recente alcançável do HEAD, fora a que aponta para ele.
git -C "$KIT" tag --merged HEAD --sort=-v:refname 'v*.*.*' > "$T/tags.txt" 2>/dev/null
git -C "$KIT" tag --points-at HEAD > "$T/na-head.txt" 2>/dev/null
ANTERIOR=""
while read -r tag; do
  [ -n "$tag" ] || continue
  grep -qx "$tag" "$T/na-head.txt" && continue
  ANTERIOR=$tag
  break
done < "$T/tags.txt"
if [ -z "$ANTERIOR" ]; then
  if [ "$(git -C "$KIT" rev-parse --is-shallow-repository 2>/dev/null)" = "true" ]; then
    conferir "ha tag anterior (clone raso perde as tags: no CI, o checkout precisa de fetch-depth 0)" 0 1
    resumir
  fi
  if [ -s "$T/tags.txt" ] && ! grep -vxFf "$T/na-head.txt" "$T/tags.txt" | grep -q .; then
    printf 'pulado: primeira versao, sem tag antes dela; a atualizacao pelo pacote vale a partir da segunda tag\n'
    printf 'atualizacao-pacote: pulado, 0 falha(s)\n'
    exit 0
  fi
  conferir "ha tag anterior alcancavel do HEAD" 0 1
  resumir
fi
printf 'versao anterior: %s\n' "$ANTERIOR"

# 2. O tarball da versão anterior: o clone no checkout da tag e o npm pack, com o prepack.
git clone -q "$KIT" "$T/antigo" 2> "$T/clone-antigo.err" \
  && git -C "$T/antigo" checkout -q "$ANTERIOR" 2>> "$T/clone-antigo.err"
r=$?
conferir "clone no checkout de $ANTERIOR" 0 "$r"
if [ "$r" -ne 0 ]; then
  sed 's/^/       /' "$T/clone-antigo.err"
  resumir
fi
(cd "$T/antigo" && npm pack --ignore-scripts=false --pack-destination "$T/pack-antigo") > "$T/pack-antigo.out" 2>&1
r=$?
conferir "npm pack da versao anterior" 0 "$r"
TAR_ANTIGO=$(ls "$T/pack-antigo"/*.tgz 2>/dev/null | head -n 1)
if [ "$r" -ne 0 ] || [ -z "$TAR_ANTIGO" ]; then
  tail -20 "$T/pack-antigo.out" | sed 's/^/       /'
  resumir
fi

# 3. O tarball de agora: o clone do HEAD com os motores do working tree por cima.
git clone -q "$KIT" "$T/novo" 2> "$T/clone-novo.err"
r=$?
conferir "clone do HEAD" 0 "$r"
if [ "$r" -ne 0 ]; then
  sed 's/^/       /' "$T/clone-novo.err"
  resumir
fi
for f in instalar.py remover.py problemas.py manutencao/gerar-historico.py; do
  [ -f "$KIT/$f" ] && cp "$KIT/$f" "$T/novo/$f"
done
cp "$ATUALIZAR" "$T/novo/atualizar.py"
cp "$MAQUINA" "$T/novo/maquina.json"
rm -rf "$T/novo/instalador" "$T/novo/bin"
cp -R "$KIT/instalador" "$T/novo/instalador"
cp -R "$KIT/bin" "$T/novo/bin"
rm -rf "$T/novo/instalador/__pycache__"
(cd "$T/novo" && npm pack --ignore-scripts=false --pack-destination "$T/pack-novo") > "$T/pack-novo.out" 2>&1
r=$?
conferir "npm pack da versao de agora" 0 "$r"
TAR_NOVO=$(ls "$T/pack-novo"/*.tgz 2>/dev/null | head -n 1)
if [ "$r" -ne 0 ] || [ -z "$TAR_NOVO" ]; then
  tail -20 "$T/pack-novo.out" | sed 's/^/       /'
  resumir
fi
mkdir -p "$T/pacote-novo"
tar -xzf "$TAR_NOVO" -C "$T/pacote-novo"
[ -f "$T/pacote-novo/package/maquina.json" ]
conferir "o tarball novo foi aberto para a comparacao das pecas" 0 "$?"

# O que o projeto tem de igual ao pacote novo: cada peça do maquina.json do kit (o do HEAD, que o
# pacote novo também leva) que existe no projeto e tem arquivo de origem. Imprime "n diferentes: ..."
# e sai 1 se alguma difere ou se nenhuma foi comparada.
comparar() {
  python3 - "$KIT/maquina.json" "$T/pacote-novo/package" "$1" <<'PY'
import filecmp
import json
import os
import sys

with open(sys.argv[1], encoding="utf-8") as f:
    pecas = json.load(f)["pecas"]
pacote, projeto = sys.argv[2], sys.argv[3]
comparadas, diferentes = 0, []
for p in pecas:
    origem = os.path.join(pacote, p["origem"])
    destino = os.path.join(projeto, p["destino"])
    if not (os.path.isfile(origem) and os.path.isfile(destino)):
        continue
    comparadas += 1
    if not filecmp.cmp(origem, destino, shallow=False):
        diferentes.append(p["destino"])
print("%d comparadas, %d diferentes" % (comparadas, len(diferentes)))
for d in diferentes:
    print("  difere: " + d)
sys.exit(1 if diferentes or comparadas < 10 else 0)
PY
}

# As instâncias: cada uma do maquina.json do pacote novo existe no projeto atualizado se existe na
# instalação nova do mesmo pacote (conteúdo não se compara: a instância é do projeto, e a do projeto
# antigo pode ter o texto da versão dele). Imprime "n comparadas, d diferentes" e sai 1 se alguma
# difere ou se menos de 10 existem na instalação nova.
comparar_instancias() {
  python3 - "$T/pacote-novo/package/maquina.json" "$1" "$2" <<'PY'
import json
import os
import sys

with open(sys.argv[1], encoding="utf-8") as f:
    instancias = json.load(f)["instancias"]
nova, projeto = sys.argv[2], sys.argv[3]
comparadas, diferentes = 0, []
for i in instancias:
    da_nova = os.path.lexists(os.path.join(nova, i["destino"]))
    do_projeto = os.path.lexists(os.path.join(projeto, i["destino"]))
    comparadas += da_nova
    if da_nova != do_projeto:
        diferentes.append("%s (%s)" % (i["destino"], "falta no projeto" if da_nova else "so no projeto"))
print("%d comparadas, %d diferentes" % (comparadas, len(diferentes)))
for d in diferentes:
    print("  difere: " + d)
sys.exit(1 if diferentes or comparadas < 10 else 0)
PY
}

# 4. Cada runtime: o projeto nasce pela versão anterior e sobe para a de agora.
for runtimes in claude opencode claude,opencode; do
  P="$T/p-$runtimes"
  mkdir -p "$P"
  (cd "$P" && git init -q)
  (cd "$T" && npm exec --offline --yes --package="$TAR_ANTIGO" -- prumo instalar --projeto "$P" \
    --runtimes "$runtimes" --ignorar nao --trava nao --sem-perguntas) > "$T/inst-$runtimes.out" 2>&1
  r=$?
  conferir "[$runtimes] a versao anterior instala o projeto" 0 "$r"
  if [ "$r" -ne 0 ]; then
    tail -20 "$T/inst-$runtimes.out" | sed 's/^/       /'
    continue
  fi

  (cd "$T" && npm exec --offline --yes --package="$TAR_NOVO" -- prumo atualizar --projeto "$P") \
    > "$T/diag-$runtimes.out" 2>&1
  r_diag=$?
  if grep -Eq '^  (falta|defasada) +[^ ]' "$T/diag-$runtimes.out"; then
    conferir "[$runtimes] o diagnostico do pacote novo acha pecas faltando ou defasadas" 0 0
    conferir "[$runtimes] o diagnostico com pendencia sai 1" 1 "$r_diag"
    pendente=1
  else
    printf 'nota: [%s] nenhuma peca difere entre %s e o HEAD; so a igualdade final e conferida\n' \
      "$runtimes" "$ANTERIOR"
    conferir "[$runtimes] sem pendencia, o diagnostico sai 0" 0 "$r_diag"
    pendente=0
  fi
  if [ "$r_diag" -ne 0 ] && [ "$pendente" -eq 0 ]; then
    tail -20 "$T/diag-$runtimes.out" | sed 's/^/       /'
  fi

  (cd "$T" && npm exec --offline --yes --package="$TAR_NOVO" -- prumo atualizar --projeto "$P" --aplicar) \
    > "$T/aplicar-$runtimes.out" 2>&1
  r=$?
  conferir "[$runtimes] atualizar --aplicar sai 0" 0 "$r"
  if [ "$pendente" -eq 1 ]; then
    grep -Eq 'aplicado: [1-9][0-9]* peca' "$T/aplicar-$runtimes.out"
    conferir "[$runtimes] o --aplicar diz quantas pecas aplicou (aplicado: N peca(s))" 0 "$?"
  fi
  if [ "$r" -ne 0 ]; then
    tail -20 "$T/aplicar-$runtimes.out" | sed 's/^/       /'
  fi

  (cd "$T" && npm exec --offline --yes --package="$TAR_NOVO" -- prumo atualizar --projeto "$P") \
    > "$T/depois-$runtimes.out" 2>&1
  r=$?
  conferir "[$runtimes] depois do --aplicar, o diagnostico sai 0" 0 "$r"
  if grep -Eq '^  (falta|defasada) +[^ ]' "$T/depois-$runtimes.out"; then
    conferir "[$runtimes] depois do --aplicar nao sobra peca faltando nem defasada" 0 1
  else
    conferir "[$runtimes] depois do --aplicar nao sobra peca faltando nem defasada" 0 0
  fi
  if [ "$r" -ne 0 ]; then
    tail -20 "$T/depois-$runtimes.out" | sed 's/^/       /'
  fi

  comparar "$P" > "$T/cmp-$runtimes.out" 2>&1
  conferir "[$runtimes] as pecas do projeto ficam iguais as do pacote novo ($(head -1 "$T/cmp-$runtimes.out"))" 0 "$?"
  grep '^  difere' "$T/cmp-$runtimes.out" | sed 's/^/       /'

  # As instâncias: a instalação nova do pacote novo e o projeto atualizado têm as mesmas.
  N="$T/n-$runtimes"
  mkdir -p "$N"
  (cd "$N" && git init -q)
  (cd "$T" && npm exec --offline --yes --package="$TAR_NOVO" -- prumo instalar --projeto "$N" \
    --runtimes "$runtimes" --ignorar nao --trava nao --sem-perguntas) > "$T/inst-nova-$runtimes.out" 2>&1
  r=$?
  conferir "[$runtimes] o pacote novo instala o projeto de comparacao" 0 "$r"
  if [ "$r" -ne 0 ]; then
    tail -20 "$T/inst-nova-$runtimes.out" | sed 's/^/       /'
    continue
  fi
  comparar_instancias "$N" "$P" > "$T/cmp-inst-$runtimes.out" 2>&1
  conferir "[$runtimes] as instancias do projeto atualizado sao as da instalacao nova ($(head -1 "$T/cmp-inst-$runtimes.out"))" 0 "$?"
  grep '^  difere' "$T/cmp-inst-$runtimes.out" | sed 's/^/       /'

  # Cada instância que não é trava, validador nem receita, apagada: acusada, trazida igual, em dia.
  apagadas=""
  for inst in spec/_fontes/backup.sh .claude/settings.local.json .mcp.json opencode.json; do
    [ -f "$N/$inst" ] || continue
    rm -f "$P/$inst"
    apagadas="$apagadas $inst"
  done
  case "$runtimes" in
    claude) esperadas=3 ;;
    opencode) esperadas=2 ;;
    *) esperadas=4 ;;
  esac
  conferir "[$runtimes] apagadas as instancias que a instalacao nova traz (de 4, as do runtime)" "$esperadas" "$(echo $apagadas | wc -w | tr -d ' ')"
  (cd "$T" && npm exec --offline --yes --package="$TAR_NOVO" -- prumo atualizar --projeto "$P") \
    > "$T/apagadas-diag-$runtimes.out" 2>&1
  conferir "[$runtimes] com instancia apagada, o diagnostico sai 1" 1 "$?"
  for inst in $apagadas; do
    grep -Eq "^  falta +$inst  " "$T/apagadas-diag-$runtimes.out"
    conferir "[$runtimes] o diagnostico acusa a instancia $inst" 0 "$?"
  done
  (cd "$T" && npm exec --offline --yes --package="$TAR_NOVO" -- prumo atualizar --projeto "$P" --aplicar) \
    > "$T/apagadas-aplicar-$runtimes.out" 2>&1
  conferir "[$runtimes] atualizar --aplicar das instancias apagadas sai 0" 0 "$?"
  for inst in $apagadas; do
    cmp -s "$N/$inst" "$P/$inst"
    conferir "[$runtimes] o --aplicar traz $inst igual ao da instalacao nova" 0 "$?"
    [ -x "$N/$inst" ] && eh_n=1 || eh_n=0
    [ -x "$P/$inst" ] && eh_p=1 || eh_p=0
    conferir "[$runtimes] $inst volta com o bit de execucao da instalacao nova" "$eh_n" "$eh_p"
    grep -Eq "^  voltou +$inst  " "$T/apagadas-aplicar-$runtimes.out"
    conferir "[$runtimes] o --aplicar diz que $inst voltou" 0 "$?"
  done
  (cd "$T" && npm exec --offline --yes --package="$TAR_NOVO" -- prumo atualizar --projeto "$P") \
    > "$T/apagadas-depois-$runtimes.out" 2>&1
  conferir "[$runtimes] depois de trazer as instancias, o diagnostico sai 0" 0 "$?"
done

printf 'atualizacao-pacote: %s ok, %s falha(s)\n' "$ok" "$falhas"
[ "$falhas" -eq 0 ]
