#!/bin/sh
# O portão da versão, no push da tag e antes do npm stage publish: a tag, o package.json, o
# CHANGELOG, as docs que citam a versão, o terminal do site e a imagem dele têm de dizer a mesma
# coisa, senão o pacote sai com número errado. Cada divergência sai
# como arquivo:linha. Sai 2 sem TAG, 1 se houver divergência, 0 se tudo bate.
#
# Uso: sh manutencao/verificar-versao.sh TAG [RAIZ]
#   RAIZ padrão: a pasta deste script. O publicacao.test.sh passa raízes falsas.

set -u
if [ $# -lt 1 ] || [ -z "$1" ]; then
  echo "uso: sh manutencao/verificar-versao.sh TAG [RAIZ]" >&2
  exit 2
fi
TAG=$1
RAIZ=${2:-$(cd "$(dirname "$0")/.." && pwd)}
falhas=0

# python3 lê o JSON em vez de grep: o package.json pode vir formatado de qualquer jeito. -I ignora
# módulos soltos na pasta do pacote.
VERSAO=$(python3 -I -c 'import json, sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["version"])' "$RAIZ/package.json" 2>/dev/null)
if [ -z "$VERSAO" ]; then
  echo "package.json: não dá para ler o campo version"
  falhas=$((falhas + 1))
else
  if [ "$TAG" != "v$VERSAO" ]; then
    L=$(grep -n '"version"' "$RAIZ/package.json" | head -n 1 | cut -d: -f1)
    echo "package.json:$L: version $VERSAO, mas a tag é $TAG (esperado v$VERSAO)"
    falhas=$((falhas + 1))
  fi
  # As docs que o usuário copia, e o site: uma versão velha ali instala o pacote errado.
  for f in README.md COMO-REPLICAR.md ATUALIZAR.md PROBLEMAS.md docs/DOCUMENTACAO.md skills/ambiente-ia/SKILL.md bin/prumo.mjs docs/site/index.html; do
    [ -f "$RAIZ/$f" ] || continue
    for achado in $(grep -nEo 'prumo@[0-9]+\.[0-9]+\.[0-9]+' "$RAIZ/$f"); do
      v=${achado##*@}
      if [ "$v" != "$VERSAO" ]; then
        echo "$f:${achado%%:*}: cita prumo@$v, e o package.json diz $VERSAO"
        falhas=$((falhas + 1))
      fi
    done
  done
fi

# O terminal do site mostra a saída real do instalador, com a versão na abertura (vX.Y.Z).
if [ -n "$VERSAO" ] && [ -f "$RAIZ/docs/site/index.html" ]; then
  for achado in $(grep -nEo 'v[0-9]+\.[0-9]+\.[0-9]+' "$RAIZ/docs/site/index.html"); do
    v=${achado#*:v}
    if [ "$v" != "$VERSAO" ]; then
      echo "docs/site/index.html:${achado%%:*}: mostra v$v, e o package.json diz $VERSAO"
      falhas=$((falhas + 1))
    fi
  done
fi

# A imagem do terminal (README e prévia do site) leva a versão num bloco tEXt: imagem de outra versão
# mostraria um número velho. O gerador a refaz a partir do terminal do site.
IMG="$RAIZ/docs/site/img/instalador.png"
if [ -n "$VERSAO" ] && [ -f "$IMG" ]; then
  vimg=$(python3 -I - "$IMG" <<'PY'
import struct, sys
b = open(sys.argv[1], "rb").read()
i = 8
while i + 8 <= len(b):
    n, t = struct.unpack(">I4s", b[i:i + 8])
    if t == b"tEXt" and b[i + 8:i + 8 + n].startswith(b"versao\0"):
        print(b[i + 8 + 7:i + 8 + n].decode("ascii", "replace"))
        break
    i += 12 + n
PY
)
  if [ "$vimg" != "$VERSAO" ]; then
    echo "docs/site/img/instalador.png: imagem da versão ${vimg:-sem marca}, e o package.json diz $VERSAO; rode python3 manutencao/gerar-instalador-png.py"
    falhas=$((falhas + 1))
  fi
fi

# O CHANGELOG precisa do título da tag, com a data depois do parêntese, como as outras versões.
if ! awk -v t="## $TAG (" 'index($0, t) == 1 { ok = 1 } END { exit (ok ? 0 : 1) }' "$RAIZ/CHANGELOG.md" 2>/dev/null; then
  echo "CHANGELOG.md: falta a linha que começa com \"## $TAG (\""
  falhas=$((falhas + 1))
fi

if [ "$falhas" -gt 0 ]; then
  echo "verificar-versao: $falhas divergência(s) para $TAG"
  exit 1
fi
echo "verificar-versao: $TAG bate com package.json, CHANGELOG e docs"
exit 0
