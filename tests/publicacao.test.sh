#!/bin/sh
# A publicação provada sem GitHub nem npm: o verificar-versao.sh contra raízes falsas e o
# publicar.yml lido como texto. Cada caso é uma regra de que a publicação depende: quebrada, uma
# tag errada ou uma action sem SHA chegaria ao npm sem aviso.
#
# Uso: sh publicacao.test.sh

set -u
KIT=$(cd "$(dirname "$0")/.." && pwd)
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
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
# 1 se a saída contém o texto, 0 se não
contem() {
  if printf '%s\n' "$1" | grep -qF "$2"; then echo 1; else echo 0; fi
}

# Raiz falsa na versão 1.2.3: o package.json tem o version na linha 3, e todas as docs citam 1.2.3.
montar() {
  mkdir -p "$T/$1/skills/ambiente-ia" "$T/$1/bin" "$T/$1/docs/site"
  printf '{\n  "name": "prumo",\n  "version": "1.2.3"\n}\n' > "$T/$1/package.json"
  printf '# Changelog\n\n## v1.2.3 (27/11/2026)\n\n- nada\n' > "$T/$1/CHANGELOG.md"
  for d in README.md COMO-REPLICAR.md ATUALIZAR.md PROBLEMAS.md docs/DOCUMENTACAO.md skills/ambiente-ia/SKILL.md bin/prumo.mjs docs/site/index.html; do
    printf '# doc\n\nnpx @bsdesenv/prumo@1.2.3\n' > "$T/$1/$d"
  done
}

# Tag certa e docs certas: saída 0. Sem ATUALIZAR.md, para provar que doc inexistente é pulada.
montar certa
rm -f "$T/certa/ATUALIZAR.md"
saida=$(sh "$KIT/manutencao/verificar-versao.sh" v1.2.3 "$T/certa" 2>&1); r=$?
conferir "tag certa e docs certas saem 0" 0 "$r"

# Tag diferente do package.json: saída 1, nomeando package.json:3.
saida=$(sh "$KIT/manutencao/verificar-versao.sh" v1.2.4 "$T/certa" 2>&1); r=$?
conferir "tag diferente do package.json sai 1" 1 "$r"
conferir "tag diferente nomeia package.json:3" 1 "$(contem "$saida" 'package.json:3:')"

# CHANGELOG sem o título da tag: saída 1.
montar sem-titulo
printf '# Changelog\n\n## v1.2.2 (20/11/2026)\n' > "$T/sem-titulo/CHANGELOG.md"
saida=$(sh "$KIT/manutencao/verificar-versao.sh" v1.2.3 "$T/sem-titulo" 2>&1); r=$?
conferir "CHANGELOG sem o título da tag sai 1" 1 "$r"
conferir "CHANGELOG sem o título nomeia o arquivo" 1 "$(contem "$saida" 'CHANGELOG.md:')"

# Versão velha numa doc: saída 1, com arquivo:linha na mensagem (a linha 5).
montar velha
printf '# doc\n\nlinha\n\nnpx @bsdesenv/prumo@1.2.2\n' > "$T/velha/README.md"
saida=$(sh "$KIT/manutencao/verificar-versao.sh" v1.2.3 "$T/velha" 2>&1); r=$?
conferir "versão velha numa doc sai 1" 1 "$r"
conferir "versão velha nomeia README.md:5" 1 "$(contem "$saida" 'README.md:5:')"

# Versão velha no shim: o portão também barra bin/prumo.mjs.
montar velha-bin
printf '# doc\n\nnpx @bsdesenv/prumo@1.2.2\n' > "$T/velha-bin/bin/prumo.mjs"
saida=$(sh "$KIT/manutencao/verificar-versao.sh" v1.2.3 "$T/velha-bin" 2>&1); r=$?
conferir "versão velha no bin/prumo.mjs sai 1" 1 "$r"
conferir "versão velha nomeia bin/prumo.mjs:3" 1 "$(contem "$saida" 'bin/prumo.mjs:3:')"

# Versão velha no site: o comando que a página de entrada manda copiar também passa pelo portão.
montar velha-site
printf '<code>npx @bsdesenv/prumo@1.2.2 instalar</code>\n' > "$T/velha-site/docs/site/index.html"
saida=$(sh "$KIT/manutencao/verificar-versao.sh" v1.2.3 "$T/velha-site" 2>&1); r=$?
conferir "versão velha no site sai 1" 1 "$r"
conferir "versão velha nomeia docs/site/index.html:1" 1 "$(contem "$saida" 'docs/site/index.html:1:')"

# A versão no terminal do site: a abertura do instalador mostra vX.Y.Z.
montar velha-abertura
printf '<span> · v1.2.2</span>\n<code>npx @bsdesenv/prumo@1.2.3 instalar</code>\n' > "$T/velha-abertura/docs/site/index.html"
saida=$(sh "$KIT/manutencao/verificar-versao.sh" v1.2.3 "$T/velha-abertura" 2>&1); r=$?
conferir "abertura velha no site sai 1" 1 "$r"
conferir "abertura velha nomeia docs/site/index.html:1" 1 "$(contem "$saida" 'docs/site/index.html:1: mostra v1.2.2')"

# A imagem do terminal leva a versão num bloco tEXt; de outra versão ou sem marca, sai 1 com o comando.
png() {  # png ARQUIVO [VERSAO]: um PNG mínimo, com o bloco tEXt "versao" quando a versão vem
  python3 -I - "$1" "${2:-}" <<'PY'
import struct, sys, zlib
def bloco(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
b = b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0))
if sys.argv[2]:
    b += bloco(b"tEXt", b"versao\x00" + sys.argv[2].encode())
open(sys.argv[1], "wb").write(b + bloco(b"IEND", b""))
PY
}
montar imagem
mkdir -p "$T/imagem/docs/site/img"
png "$T/imagem/docs/site/img/instalador.png" 1.2.3
saida=$(sh "$KIT/manutencao/verificar-versao.sh" v1.2.3 "$T/imagem" 2>&1); r=$?
conferir "imagem da versão certa sai 0" 0 "$r"
png "$T/imagem/docs/site/img/instalador.png" 1.2.2
saida=$(sh "$KIT/manutencao/verificar-versao.sh" v1.2.3 "$T/imagem" 2>&1); r=$?
conferir "imagem de outra versão sai 1" 1 "$r"
conferir "e a saída manda gerar a imagem" 1 "$(contem "$saida" 'imagem da versão 1.2.2, e o package.json diz 1.2.3; rode python3 manutencao/gerar-instalador-png.py')"
png "$T/imagem/docs/site/img/instalador.png"
saida=$(sh "$KIT/manutencao/verificar-versao.sh" v1.2.3 "$T/imagem" 2>&1); r=$?
conferir "imagem sem marca de versão sai 1" 1 "$r"
conferir "e a saída diz que falta a marca" 1 "$(contem "$saida" 'imagem da versão sem marca')"

# Sem TAG: saída 2.
sh "$KIT/manutencao/verificar-versao.sh" >/dev/null 2>&1; r=$?
conferir "sem TAG sai 2" 2 "$r"

# O pacote só se publica com proveniência: fora do CI, o npm publish para antes de enviar nada, e o
# historico/ velho de uma máquina (o npm pack com ignore-scripts pula o prepack) não chega ao registro.
conferir "package.json: publishConfig.provenance ligado" True \
  "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["publishConfig"].get("provenance") is True)' "$KIT/package.json")"

# O publicar.yml lido como texto.
P="$KIT/.github/workflows/publicar.yml"
linha() { grep -n "$1" "$P" | head -n 1 | cut -d: -f1; }
# sim se as três linhas existem, na ordem dada
em_ordem() {
  [ -n "$1" ] && [ -n "$2" ] && [ -n "$3" ] && [ "$1" -lt "$2" ] && [ "$2" -lt "$3" ] && echo sim || echo nao
}

usos=$(grep -c 'uses:' "$P")
fixados=$(grep -cE 'uses: actions/[a-z-]+@[0-9a-f]{40} # v7\.[0-9]+\.[0-9]+$' "$P")
conferir "publicar.yml tem os 3 uses" 3 "$usos"
conferir "todo uses: tem SHA de 40 caracteres" "$usos" "$fixados"
conferir "publicar.yml tem um só secrets., o PRUMO_TERMOS" 1 "$(grep -c 'secrets\.' "$P")"
# e ele está no env do passo que roda o preparo da lista
conferir "o PRUMO_TERMOS está no env do passo do preparo" 1 \
  "$(awk '/^      - / { b++ } { blk[b] = blk[b] "\n" $0 } END { for (i in blk) if (index(blk[i], "PRUMO_TERMOS: ${{ secrets.PRUMO_TERMOS }}") && index(blk[i], "preparar-lista-ci.sh")) n++; print n + 0 }' "$P")"
conferir "nenhum workflow usa pull_request_target" 0 \
  "$(grep -l 'pull_request_target' "$KIT"/.github/workflows/*.yml 2>/dev/null | wc -l | tr -d ' ')"
conferir "permissions do topo é {}" 1 "$(sed -n '1,/^jobs:/p' "$P" | grep -c '^permissions: {}$')"
conferir "job tem id-token: write" 1 "$(sed -n '/^jobs:/,$p' "$P" | grep -c '^      id-token: write$')"
co=$(linha 'uses: actions/checkout@')
mb=$(linha 'merge-base --is-ancestor')
tt=$(linha 'run: sh testar.sh')
conferir "checkout, conferência da main e testar.sh nessa ordem" sim "$(em_ordem "$co" "$mb" "$tt")"
ultimo=$(grep '^      - ' "$P" | tail -n 1)
conferir "último passo é npm stage publish" "      - run: npm stage publish" "$ultimo"

# O testar.yml segue as mesmas regras de cadeia: action fixada pelo commit, nenhuma permissão no topo,
# só leitura no job e o token do checkout fora do git local.
W="$KIT/.github/workflows/testar.yml"
usos_t=$(grep -c 'uses:' "$W")
conferir "testar.yml: todo uses: tem SHA de 40 caracteres" "$usos_t" \
  "$(grep -cE 'uses: actions/[a-z-]+@[0-9a-f]{40} # v7\.[0-9]+\.[0-9]+$' "$W")"
conferir "testar.yml: permissions do topo é {}" 1 "$(sed -n '1,/^jobs:/p' "$W" | grep -c '^permissions: {}$')"
conferir "testar.yml: o job só lê o conteúdo" 1 "$(sed -n '/^jobs:/,$p' "$W" | grep -c '^      contents: read$')"
conferir "testar.yml: o checkout não guarda o token" 1 "$(grep -c 'persist-credentials: false' "$W")"
conferir "testar.yml: as actions são as mesmas, no mesmo commit, do publicar.yml" \
  "$(grep -oE 'actions/[a-z-]+@[0-9a-f]{40}' "$P" | sort -u)" "$(grep -oE 'actions/[a-z-]+@[0-9a-f]{40}' "$W" | sort -u)"
conferir "testar.yml: os harnesses rodam com -v, e o log do job cortado diz até onde chegou" 1 \
  "$(grep -c '^      - run: sh testar.sh -v$' "$W")"

# O site.yml, que publica o docs/site/ no Pages: as mesmas regras de cadeia, só na main, e o deploy
# pede só o que o Pages exige.
W="$KIT/.github/workflows/site.yml"
usos_s=$(grep -c 'uses:' "$W")
conferir "site.yml: todo uses: tem SHA de 40 caracteres" "$usos_s" \
  "$(grep -cE 'uses: actions/[a-z-]+@[0-9a-f]{40} # v[0-9]+\.[0-9]+\.[0-9]+$' "$W")"
conferir "site.yml: permissions do topo é {}" 1 "$(sed -n '1,/^jobs:/p' "$W" | grep -c '^permissions: {}$')"
conferir "site.yml: o job pede contents read, pages e id-token, e nada mais" \
  "contents: read|id-token: write|pages: write" \
  "$(sed -n '/^    permissions:$/,/^    [a-z]/p' "$W" | grep -E '^      [a-z-]+: ' | sed 's/^ *//' | sort | paste -sd'|' -)"
conferir "site.yml: o checkout não guarda o token" 1 "$(grep -c 'persist-credentials: false' "$W")"
conferir "site.yml: publica só da main" 1 "$(sed -n '/^on:/,/^permissions/p' "$W" | grep -c '^      - main$')"
conferir "site.yml: o checkout é o mesmo commit do publicar.yml" \
  "$(grep -oE 'actions/checkout@[0-9a-f]{40}' "$P")" "$(grep -oE 'actions/checkout@[0-9a-f]{40}' "$W")"
conferir "site.yml: publica a pasta docs/site, que existe" 1 \
  "$(grep -c '^          path: docs/site$' "$W")$( [ -f "$KIT/docs/site/index.html" ] || echo ' sem index')"

printf 'publicacao: %s ok, %s falha(s)\n' "$ok" "$falhas"
[ "$falhas" -eq 0 ]
