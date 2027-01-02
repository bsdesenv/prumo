#!/bin/sh
# As duas portas do plano, provadas sem rede: o clone do HEAD e o tarball do npm recebem o mesmo
# pedido e têm de gerar projetos iguais, fora versao, atualizado_em e porta do kit.json. O clone
# leva por cima os motores do working tree; o tarball é o do npm pack de verdade, com o prepack
# gerando o historico. A porta pacote tenta o npm exec offline e, se ele pedir rede, cai no R8
# (npm install --offline do tarball numa pasta temporária e o bin de lá).
#
# Uso: sh portas.test.sh

set -u
KIT=$(cd "$(dirname "$0")/.." && pwd)
T=$(mktemp -d)
trap 'chmod -R u+w "$T" 2>/dev/null; rm -rf "$T"' EXIT
export HOME="$T/home" GIT_CONFIG_GLOBAL="$T/gitconfig" GIT_CONFIG_NOSYSTEM=1
export npm_config_cache="$T/cache" npm_config_userconfig="$T/npmrc"
export npm_config_update_notifier=false npm_config_audit=false npm_config_fund=false
export npm_config_loglevel=error
unset PRUMO
mkdir -p "$HOME" "$T/cache"
: > "$T/npmrc"
git config --global user.name Teste
git config --global user.email teste@example.com
git config --global init.defaultBranch main
# A lista de termos é inventada e vem só da chave prumo.termos, na configuração isolada (D1).
printf 'termo-de-teste\n' > "$T/termos-proibidos"
git config --global prumo.termos "$T/termos-proibidos"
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
  printf 'portas: %s ok, %s falha(s)\n' "$ok" "$falhas"
  exit 1
}

# 1. O clone do kit no HEAD, com os motores do working tree por cima. O package.json fica o do
# clone, como no contrato.
git clone -q "$KIT" "$T/kit" 2> "$T/clone.err"
r=$?
conferir "clone do HEAD" 0 "$r"
if [ "$r" -ne 0 ] || [ ! -d "$T/kit/.git" ]; then
  sed 's/^/       /' "$T/clone.err"
  resumir
fi
for f in instalar.py atualizar.py maquina.json manutencao/gerar-historico.py manutencao/verificar-generico.sh; do
  cp "$KIT/$f" "$T/kit/$f"
done
rm -rf "$T/kit/instalador" "$T/kit/bin"
cp -R "$KIT/instalador" "$T/kit/instalador"
cp "$KIT/pecas/scripts/segredos.py" "$T/kit/pecas/scripts/segredos.py"  # o instalador/ o lê
cp -R "$KIT/bin" "$T/kit/bin"
rm -rf "$T/kit/instalador/__pycache__"
[ -f "$T/kit/instalar.py" ] && [ -f "$T/kit/instalador/respostas.py" ] \
  && [ -f "$T/kit/atualizar.py" ] && [ -f "$T/kit/maquina.json" ] \
  && [ -f "$T/kit/manutencao/gerar-historico.py" ] && [ -f "$T/kit/bin/prumo.mjs" ] \
  && [ ! -e "$T/kit/instalador/__pycache__" ]
conferir "motores do working tree por cima, sem __pycache__" 0 "$?"

# 2. O tarball do npm, do clone como está, com o prepack gerando o historico.
(
  cd "$T/kit" &&
  npm pack --pack-destination "$T"
) > "$T/pack.out" 2>&1
r=$?
conferir "npm pack roda o prepack" 0 "$r"
if [ "$r" -ne 0 ]; then
  tail -20 "$T/pack.out" | sed 's/^/       /'
  resumir
fi
[ -f "$T/kit/historico/pecas.json" ]
conferir "o prepack gerou historico/pecas.json" 0 "$?"
qtd=$(ls "$T"/*.tgz 2>/dev/null | wc -l | tr -d ' ')
conferir "um único tarball em \$TMP" 1 "$qtd"
TARBALL=$(ls "$T"/*.tgz 2>/dev/null | head -n 1)
if [ -z "$TARBALL" ] || [ ! -f "$TARBALL" ]; then
  resumir
fi

# 3. Os dois projetos, cada um na raiz do próprio repositório git.
mkdir -p "$T/a" "$T/b"
(cd "$T/a" && git init -q)
conferir "git init em a" 0 "$?"
(cd "$T/b" && git init -q)
conferir "git init em b" 0 "$?"

# 4. O mesmo pedido para as duas portas: os runtimes, os opcionais da fixture (custo sim, release
# nao e os que o agente decide em sim, lidos do maquina.json) e as respostas de git.
OPC=$(python3 - "$T/kit/maquina.json" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as f:
    catalogo = json.load(f)["opcionais"]
for chave, cfg in catalogo.items():
    if chave == "custo":
        print(chave + "=sim")
    elif chave == "release":
        print(chave + "=nao")
    elif cfg.get("decide") == "agente":
        print(chave + "=sim")
PY
)
printf '%s\n' "$OPC" | grep -qx 'custo=sim' && printf '%s\n' "$OPC" | grep -qx 'release=nao'
conferir "os opcionais da fixture saem do maquina.json" 0 "$?"
set -- --runtimes claude,opencode --ignorar nao --trava nao --sem-perguntas
for par in $OPC; do
  set -- "$@" --opcional "$par"
done

# 5. A porta clone.
python3 "$T/kit/instalar.py" --projeto "$T/a" "$@" > "$T/a.out" 2>&1
r_a=$?

# 6. A porta pacote pelo npm exec offline. Se ele pedir rede, o R8: npm install --offline do
# tarball numa pasta temporária e o bin de lá.
metodo="npm exec --offline"
(cd "$T" && npm exec --offline --yes --package="$TARBALL" -- prumo instalar --projeto "$T/b" "$@") \
  > "$T/b.out" 2>&1
r_b=$?
if [ "$r_b" -ne 0 ]; then
  I="$T/instalado"
  mkdir -p "$I"
  (
    cd "$I" &&
    npm install --offline --no-audit --no-fund --ignore-scripts "$TARBALL"
  ) > "$T/npm-install.out" 2>&1
  r_instalado=$?
  if [ "$r_instalado" -eq 0 ] && [ -f "$I/node_modules/prumo/bin/prumo.mjs" ]; then
    metodo="R8: npm install --offline e o bin do pacote"
    node "$I/node_modules/prumo/bin/prumo.mjs" instalar --projeto "$T/b" "$@" \
      > "$T/b.out" 2>&1
    r_b=$?
  fi
fi
[ "$metodo" = "npm exec --offline" ] \
  || printf 'nota: o npm exec offline falhou; a porta pacote rodou pelo %s\n' "$metodo"

# 7. O diff dos dois projetos, fora .git e o kit.json (que muda de porta em porta).
diff -r --exclude=.git --exclude=kit.json "$T/a" "$T/b" > "$T/diff.txt" 2>&1
r=$?
conferir "as duas portas geram o mesmo projeto (diff vazio)" 0 "$r"
if [ "$r" -ne 0 ]; then
  sed -n '1,120p' "$T/diff.txt" | sed 's/^/       /'
fi

# 8. O kit.json dos dois, sem as chaves que dependem da porta e do dia.
python3 - "$T/a/spec/_fontes/kit.json" "$T/b/spec/_fontes/kit.json" > "$T/kitjson.out" 2>&1 <<'PY'
import json
import sys


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        dados = json.load(f)
    if not isinstance(dados, dict):
        raise SystemExit(caminho + ": não é objeto JSON")
    for chave in ("versao", "atualizado_em", "porta"):
        dados.pop(chave, None)
    return dados


a, b = ler(sys.argv[1]), ler(sys.argv[2])
if a != b:
    print("clone: " + json.dumps(a, sort_keys=True, ensure_ascii=False))
    print("pacote: " + json.dumps(b, sort_keys=True, ensure_ascii=False))
    sys.exit(1)
PY
r=$?
conferir "os dois kit.json batem sem versao, atualizado_em e porta" 0 "$r"
if [ "$r" -ne 0 ]; then
  sed 's/^/       /' "$T/kitjson.out"
fi

# 9. Os dois códigos de saída, iguais e 0.
conferir "a porta clone sai 0" 0 "$r_a"
conferir "a porta pacote sai 0" 0 "$r_b"
conferir "as duas portas saem com o mesmo código" "$r_a" "$r_b"
if [ "$r_a" -ne 0 ]; then
  tail -20 "$T/a.out" | sed 's/^/       /'
fi
if [ "$r_b" -ne 0 ]; then
  tail -20 "$T/b.out" | sed 's/^/       /'
fi

# 10. As duas portas também removem igual: os dois projetos voltam ao estado de antes do kit.
python3 "$T/kit/remover.py" --projeto "$T/a" --spec --memoria --sem-perguntas \
  > "$T/rem-a.out" 2>&1
r_rem_a=$?
(cd "$T" && npm exec --offline --yes --package="$TARBALL" -- prumo remover \
  --projeto "$T/b" --spec --memoria --sem-perguntas) > "$T/rem-b.out" 2>&1
r_rem_b=$?
conferir "a remoção pela porta clone sai 0" 0 "$r_rem_a"
conferir "a remoção pela porta pacote sai 0" 0 "$r_rem_b"
[ ! -e "$T/a/spec/_fontes/kit.json" ] && [ ! -e "$T/b/spec/_fontes/kit.json" ]
conferir "o kit.json saiu das duas portas" 0 $?
[ ! -d "$T/a/spec" ] && [ ! -d "$T/b/spec" ]
conferir "a pasta spec/ saiu das duas portas (com --spec)" 0 $?
sobrou_a=$(find "$T/a" -path "$T/a/.git" -prune -o -type f -print | wc -l | tr -d ' ')
sobrou_b=$(find "$T/b" -path "$T/b/.git" -prune -o -type f -print | wc -l | tr -d ' ')
conferir "nenhum arquivo do kit ficou em nenhuma porta (só .git fica)" "0 0" "$sobrou_a $sobrou_b"
diff -r --exclude=.git "$T/a" "$T/b" > "$T/diff-rem.txt" 2>&1
r=$?
conferir "depois do remover, os dois projetos voltam iguais" 0 "$r"
if [ "$r" -ne 0 ]; then
  sed -n '1,60p' "$T/diff-rem.txt" | sed 's/^/       /'
fi
ls "$HOME/backups-ia"/prumo-remocao-*.tgz > "$T/backups.txt" 2>&1
n_backups=$(wc -l < "$T/backups.txt" | tr -d ' ')
[ "$n_backups" -ge 2 ]
conferir "cada porta gravou o seu backup, com nome distinto (2+ em ~/backups-ia)" 0 $?
rm -f "$HOME/backups-ia"/prumo-remocao-*.tgz

printf 'portas: %s ok, %s falha(s)\n' "$ok" "$falhas"
[ "$falhas" -eq 0 ]
