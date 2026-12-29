#!/bin/sh
# O tarball do npm, provado sem publicar: o HEAD do kit com o package.json e o bin do working tree
# por cima, um __pycache__ plantado e um npm pack de verdade (o prepack gera o historico). A lista
# do tarball é comparada com o esperado tirado do maquina.json e da seção 4.11, e o shim é chamado
# pelo pacote com o cache do npm isolado. Nada aqui usa a rede.
#
# Uso: sh empacotamento.test.sh
# A prova de mutação aponta EMPACOTAMENTO_PACKAGE_JSON para uma cópia mutada do package.json, e
# EMPACOTAMENTO_GERADOR e EMPACOTAMENTO_REMOCAO para uma cópia mutada do gerar-historico.py e do remocao.py.

set -u
KIT=$(cd "$(dirname "$0")/.." && pwd)
T=$(mktemp -d)
trap 'chmod -R u+w "$T" 2>/dev/null; rm -rf "$T"' EXIT
export HOME="$T/home" GIT_CONFIG_GLOBAL="$T/gitconfig" GIT_CONFIG_NOSYSTEM=1
export npm_config_cache="$T/cache" npm_config_userconfig="$T/npmrc"
export npm_config_update_notifier=false npm_config_audit=false npm_config_fund=false
export npm_config_loglevel=error
mkdir -p "$HOME" "$T/cache" "$T/pack"
: > "$T/npmrc"
git config --global user.name Teste
git config --global user.email teste@example.com
git config --global init.defaultBranch main
# A lista de termos é inventada e vem só da chave prumo.termos, na configuração isolada (D1).
printf 'termo-de-teste\n' > "$T/termos-proibidos"
git config --global prumo.termos "$T/termos-proibidos"
PKG=${EMPACOTAMENTO_PACKAGE_JSON:-$KIT/package.json}
GERADOR=${EMPACOTAMENTO_GERADOR:-$KIT/manutencao/gerar-historico.py}
REMOCAO=${EMPACOTAMENTO_REMOCAO:-$KIT/instalador/remocao.py}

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
  printf 'empacotamento: %s ok, %s falha(s)\n' "$ok" "$falhas"
  exit 1
}

if [ ! -f "$PKG" ]; then
  conferir "o package.json sob teste existe" 0 1
  resumir
fi

git clone -q "$KIT" "$T/kit" 2> "$T/clone.err"
r=$?
conferir "clone do HEAD" 0 "$r"
if [ "$r" -ne 0 ] || [ ! -d "$T/kit/.git" ]; then
  sed 's/^/       /' "$T/clone.err"
  resumir
fi

cp "$PKG" "$T/kit/package.json"
cp "$KIT/LICENSE" "$T/kit/LICENSE"
cp "$KIT/ambiente.py" "$T/kit/ambiente.py"
cp "$KIT/painel.py" "$T/kit/painel.py"
rm -rf "$T/kit/bin"
cp -R "$KIT/bin" "$T/kit/bin"
conferir "package.json, LICENSE, ambiente.py, painel.py e bin do working tree por cima" 0 0
# O gerador do histórico e o remover, também do working tree: são o que o pacote leva e o que roda nele.
# Depois do commit o HEAD já é isto; antes, o clone ainda teria a versão anterior.
cp "$GERADOR" "$T/kit/manutencao/gerar-historico.py"
# A trava de genérico, também do working tree: o prepack do gerador a roda sobre o histórico.
cp "$KIT/manutencao/verificar-generico.sh" "$T/kit/manutencao/verificar-generico.sh"
cp "$REMOCAO" "$T/kit/instalador/remocao.py"

# Uma versão antiga de instância com e-mail real, retida: o hash fica no histórico, o conteúdo não vai ao
# tarball. É instância porque o texto antigo de peça comum não vai de qualquer jeito, e a prova passaria à toa.
# O e-mail se monta por partes, porque este arquivo passa pela trava de genérico do kit.
arroba=@
peca=$(cd "$T/kit" && python3 -c 'import json, os
print(next(p["origem"] for p in json.load(open("maquina.json", encoding="utf-8"))["instancias"] if os.path.isfile(p["origem"])))')
cp "$T/kit/$peca" "$T/peca.orig"
printf 'contato: ana.souza%sempresa-real.com.br\n' "$arroba" >> "$T/kit/$peca"
git -C "$T/kit" add "$peca" && git -C "$T/kit" commit -qm "versão com e-mail"
plantado=$(git -C "$T/kit" rev-parse "HEAD:$peca")
cp "$T/peca.orig" "$T/kit/$peca"
git -C "$T/kit" add "$peca" && git -C "$T/kit" commit -qm "versão sem e-mail"
printf '%s  # %s (prova do empacotamento)\n' "$plantado" "$peca" >> "$T/kit/manutencao/historico-retido"

mkdir -p "$T/kit/instalador/__pycache__" "$T/kit/claude/hooks/__pycache__"
printf 'bytecode plantado\n' > "$T/kit/instalador/__pycache__/x.cpython-312.pyc"
printf 'bytecode plantado\n' > "$T/kit/claude/hooks/__pycache__/y.pyc"
# O log do safety-net nasce na pasta do hook quando a trava roda no próprio kit, fora do git.
printf 'log plantado\n' > "$T/kit/claude/hooks/safety-net.log"

(
  cd "$T/kit" &&
  npm_config_ignore_scripts=false npm pack --ignore-scripts=false --pack-destination "$T/pack"
) > "$T/pack.out" 2>&1
r=$?
conferir "npm pack roda o prepack" 0 "$r"
if [ "$r" -ne 0 ]; then
  tail -20 "$T/pack.out" | sed 's/^/       /'
fi
[ -f "$T/kit/historico/pecas.json" ]
conferir "o prepack gerou historico/pecas.json" 0 "$?"

qtd=$(ls "$T/pack"/*.tgz 2>/dev/null | wc -l | tr -d ' ')
conferir "um único tarball em pack/" 1 "$qtd"
TARBALL=$(ls "$T/pack"/*.tgz 2>/dev/null | head -n 1)
if [ -z "$TARBALL" ] || [ ! -f "$TARBALL" ]; then
  resumir
fi

tar -tzf "$TARBALL" > "$T/lista.bruta" 2> "$T/tar.err"
r=$?
conferir "tar -tzf lê o tarball" 0 "$r"
if [ "$r" -ne 0 ]; then
  sed 's/^/       /' "$T/tar.err"
  resumir
fi
total=$(wc -l < "$T/lista.bruta" | tr -d ' ')
prefixados=$(grep -c '^package/' "$T/lista.bruta")
conferir "todos os caminhos vêm sob package/" "$total" "$prefixados"
sed -n 's#^package/##p' "$T/lista.bruta" | LC_ALL=C sort > "$T/lista.txt"

python3 - "$T/kit" "$T/esperado.txt" "$T/contagens.txt" <<'PY'
import json
import os
import subprocess
import sys

kit, destino, contagens = sys.argv[1], sys.argv[2], sys.argv[3]
with open(os.path.join(kit, "maquina.json"), encoding="utf-8") as f:
    manifesto = json.load(f)

esperado = set()


def andar(rel):
    base = os.path.join(kit, rel)
    for raiz, dirs, arqs in os.walk(base):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for a in sorted(arqs):
            if a.endswith((".pyc", ".log")):
                continue
            esperado.add(os.path.relpath(os.path.join(raiz, a), kit))


# As pastas do files do package.json (a seção 4.11 do plano do npx), inteiras.
for pasta in ("bin", "pecas", "skills", "instalador"):
    caminho = os.path.join(kit, pasta)
    if not os.path.isdir(caminho):
        sys.exit("pasta da 4.11 ausente no clone: " + pasta)
    andar(pasta)

# Toda origem de peça e de instância; pasta abre em arquivos.
for secao in ("pecas", "instancias"):
    for item in manifesto[secao]:
        origem = item["origem"]
        caminho = os.path.join(kit, origem)
        if os.path.isdir(caminho):
            andar(origem)
        elif os.path.isfile(caminho):
            esperado.add(origem)
        else:
            sys.exit("origem ausente no clone: " + origem)

# Os itens explícitos da seção 4.11; README.md, LICENSE e package.json o npm inclui sozinho.
for nome in ("instalar.py", "atualizar.py", "remover.py", "problemas.py", "ambiente.py", "painel.py", "maquina.json",
             "conferir-maquina.sh", "COMO-REPLICAR.md", "ATUALIZAR.md", "PROBLEMAS.md",
             "docs/DOCUMENTACAO.md", "CHANGELOG.md", "README.md", "LICENSE", "package.json"):
    if not os.path.isfile(os.path.join(kit, nome)):
        sys.exit("arquivo explícito ausente no clone: " + nome)
    esperado.add(nome)

caminho_hist = os.path.join(kit, "historico", "pecas.json")
if not os.path.isfile(caminho_hist):
    sys.exit("o prepack nao gerou historico/pecas.json")
with open(caminho_hist, encoding="utf-8") as f:
    historico = json.load(f)
esperado.add("historico/pecas.json")
# O conteúdo retido não vai ao pacote; o hash dele fica no histórico.
retido = set()
with open(os.path.join(kit, "manutencao", "historico-retido"), encoding="utf-8") as f:
    for linha in f:
        linha = linha.split("#", 1)[0].strip()
        if linha:
            retido.add(linha)
# O texto antigo vai só de quem tem leitor: as instâncias (o remover) e o pre-commit (a migração das listas).
objetos = set()
for origem in [i["origem"] for i in manifesto["instancias"]] + ["pecas/hooks/pre-commit"]:
    objetos.update(historico["pecas"][origem]["historico"])
objetos -= retido
if not os.path.isdir(os.path.join(kit, "historico", "objetos")):
    sys.exit("o prepack nao gerou historico/objetos")
for h in objetos:
    esperado.add("historico/objetos/" + h)

with open(destino, "w", encoding="utf-8") as f:
    for caminho in sorted(esperado):
        f.write(caminho + "\n")
with open(contagens, "w", encoding="utf-8") as f:
    f.write("%d\n%d\n%d\n" % (len(esperado), len(historico["pecas"]), len(objetos)))
PY
r=$?
conferir "o esperado sai do manifesto, da 4.11 e do histórico" 0 "$r"
if [ "$r" -ne 0 ] || [ ! -f "$T/esperado.txt" ]; then
  resumir
fi

diff -u "$T/esperado.txt" "$T/lista.txt" > "$T/diff.txt" 2>&1
r=$?
conferir "o tarball tem exatamente o esperado" 0 "$r"
if [ "$r" -ne 0 ]; then
  printf '       esperado: %s arquivos; tarball: %s arquivos\n' \
    "$(wc -l < "$T/esperado.txt" | tr -d ' ')" "$(wc -l < "$T/lista.txt" | tr -d ' ')"
  sed -n '1,120p' "$T/diff.txt" | sed 's/^/       /'
fi

for f in instalar.py atualizar.py remover.py problemas.py ambiente.py painel.py maquina.json conferir-maquina.sh \
  COMO-REPLICAR.md ATUALIZAR.md PROBLEMAS.md docs/DOCUMENTACAO.md CHANGELOG.md README.md LICENSE \
  package.json bin/prumo.mjs historico/pecas.json; do
  grep -qxF "$f" "$T/lista.txt"
  conferir "no tarball: $f" 0 "$?"
done
grep -q '^instalador/' "$T/lista.txt"
conferir "a pasta instalador/ no tarball" 0 "$?"
grep -qxF "historico/objetos/$plantado" "$T/lista.txt"
conferir "a versão antiga retida, com e-mail real, fica fora do tarball" 1 "$?"
grep -q "$plantado" "$T/kit/historico/pecas.json"
conferir "e o hash dela fica no historico/pecas.json" 0 "$?"

# As instâncias (inventário, análise, settings.json, agentes): o pacote leva o histórico e o texto de cada
# versão, e o remover que roda DO pacote, sem git, reconhece a cópia não preenchida de toda versão antiga
# depois que o modelo atual mudou. O esperado vem do git do clone, não do pecas.json que o gerador escreveu.
mkdir -p "$T/pkgx"
tar -xzf "$TARBALL" -C "$T/pkgx"
conferir "o tarball abre para a prova do remover" 0 "$?"
cat > "$T/instancias.py" <<'PY'
import hashlib
import json
import os
import subprocess
import sys
import tempfile

kit, lista, pkg = sys.argv[1:4]
sys.path.insert(0, pkg)
from instalador import remocao  # noqa: E402  o do pacote, não o do working tree
from instalador.borda import fonte, migracao  # noqa: E402

with open(os.path.join(pkg, "maquina.json"), encoding="utf-8") as f:
    manifesto = json.load(f)
with open(lista, encoding="utf-8") as f:
    no_tarball = set(f.read().split("\n"))
with open(os.path.join(pkg, "historico", "pecas.json"), encoding="utf-8") as f:
    hist = json.load(f)["pecas"]
retido = set()
with open(os.path.join(kit, "manutencao", "historico-retido"), encoding="utf-8") as f:
    for linha in f:
        linha = linha.split("#", 1)[0].strip()
        if linha:
            retido.add(linha)
falhas = []


def git(*args):
    return subprocess.run(["git", "-C", kit, *args], capture_output=True, check=True).stdout


def versoes(origem):
    hashes = set()
    for linha in git("log", "--follow", "-m", "--format=", "--raw", "--no-abbrev", "--", origem).decode().splitlines():
        if linha.startswith(":"):
            hashes.update(linha.split()[2:4])
    hashes.discard("0" * 40)
    return hashes


for inst in manifesto["instancias"]:
    origem = inst["origem"]
    esperadas = versoes(origem)
    entrada = hist.get(origem) or {}
    if sorted(entrada.get("historico", [])) != sorted(esperadas):
        falhas.append("pecas.json sem o historico da instancia " + origem)
    for h in esperadas - retido:
        arquivo = os.path.join(pkg, "historico", "objetos", h)
        if "historico/objetos/" + h not in no_tarball or not os.path.isfile(arquivo):
            falhas.append("o tarball nao leva o texto de %s (%s)" % (origem, h))
            continue
        with open(arquivo, "rb") as f:
            dados = f.read()
        if hashlib.sha1(b"blob %d\0" % len(dados) + dados).hexdigest() != h:
            falhas.append("o texto de %s no tarball nao e o blob %s" % (origem, h))

reconhecidas = 0
for origem in ("pecas/scripts/verificar-inventario.sh", "pecas/spec/analyze/SKILL.md",
               "pecas/claude/settings.json"):
    inst = next((i for i in manifesto["instancias"] if i["origem"] == origem), None)
    if inst is None:
        falhas.append("a instancia nao esta no manifesto: " + origem)
        continue
    antigas = versoes(origem) - {(hist.get(origem) or {}).get("atual")}
    if not antigas:
        falhas.append("nenhuma versao antiga de " + origem)
    for h in sorted(antigas):
        with tempfile.TemporaryDirectory() as proj:
            destino = os.path.join(proj, inst["destino"])
            os.makedirs(os.path.dirname(destino))
            with open(destino, "wb") as f:
                f.write(git("cat-file", "blob", h))
            ctx = {"kit": pkg, "proj": proj, "manifesto": manifesto, "git": None,
                   "respostas": {"valor": {"runtimes": ["claude"]}}, "mem": os.path.join(proj, "mem")}
            acoes, pend, _ = remocao.planejar(ctx, {})
            if any(a["tipo"] == "apaga" and a["destino"] == inst["destino"] for a in acoes):
                reconhecidas += 1
            else:
                falhas.append("o remover do pacote nao reconhece a versao %s de %s" % (h[:10], origem))

# O pre-commit: a cópia de cada versão antiga, com uma pasta a mais na lista do projeto, dá no pacote a mesma
# base e o mesmo ajuste que dá no clone, que tem o git.
HOOK = "pecas/hooks/pre-commit"
migradas = 0
for h in sorted(versoes(HOOK)):
    copia = git("cat-file", "blob", h).decode().replace("NAO_VERSIONAR=(\n", 'NAO_VERSIONAR=(\n  "so-do-projeto/"\n', 1)
    respostas = []
    for onde in (kit, pkg):
        fonte.usar(onde)
        respostas.append(migracao.base_do_hook(copia, HOOK))
    if respostas[0] and respostas[0] == respostas[1] and "so-do-projeto/" in respostas[0][1]["naoversionar"]:
        migradas += 1
    else:
        falhas.append("o pacote nao acha a versao %s do pre-commit de que a copia saiu" % h[:10])
if migradas < 2:
    falhas.append("menos de duas versoes do pre-commit conferidas")
for f in falhas:
    print("       " + f)
print("%d versao(oes) antiga(s) reconhecida(s), %d do pre-commit migrada(s)" % (reconhecidas, migradas))
sys.exit(1 if falhas else 0)
PY
python3 "$T/instancias.py" "$T/kit" "$T/lista.txt" "$T/pkgx/package" > "$T/instancias.out" 2>&1
r=$?
conferir "o pacote leva o texto das instâncias e do pre-commit: o remover reconhece a cópia antiga, e a migração, a base" 0 "$r"
sed 's/^/       /' "$T/instancias.out"

for f in pecas/claude/hooks/trava-pleno.test.py \
  pecas/opencode/plugins/safety-net.test.mjs pecas/opencode/plugins/aviso-cache.test.mjs pecas/scripts/verificar.test.sh pecas/scripts/fixtures/plano/passa-fila.md; do
  grep -qxF "$f" "$T/lista.txt"
  conferir "teste ou fixture de peça no tarball: $f" 0 "$?"
done

conferir "sem __pycache__ nem .pyc" 0 \
  "$(grep -cE '(^|/)__pycache__(/|$)|\.pyc$' "$T/lista.txt")"
conferir "sem log local (*.log)" 0 "$(grep -c '\.log$' "$T/lista.txt")"
conferir "sem docs/plans/ nem docs/estudos/" 0 "$(grep -cE '^docs/(plans|estudos)/' "$T/lista.txt")"
conferir "docs/DOCUMENTACAO.md vai no tarball" 1 "$(grep -cxF 'docs/DOCUMENTACAO.md' "$T/lista.txt")"
conferir "sem manutencao/avaliacao/" 0 "$(grep -c '^manutencao/avaliacao/' "$T/lista.txt")"
conferir "sem .github/" 0 "$(grep -c '^\.github/' "$T/lista.txt")"

# Os testes do kit moram em tests/ (e os entregues, junto dos verificadores). A guarda garante que o laço
# não fica vazio em silêncio, como ficaria se a pasta mudasse de novo sem atualizar este caminho.
conferir "há testes do kit para conferir fora do tarball" 1 \
  "$(ls "$KIT"/tests/*.test.* 2>/dev/null | grep -c . | awk '{ print ($1 > 0) }')"
for f in "$KIT"/tests/*.test.* "$KIT"/scripts/*/*.test.*; do
  [ -f "$f" ] || continue
  nome=$(basename "$f")
  grep -qxF "$nome" "$T/esperado.txt" && continue
  if grep -qxF "$nome" "$T/lista.txt"; then
    r=1
  else
    r=0
  fi
  conferir "teste do próprio kit fora do tarball: $nome" 0 "$r"
done

tamanho=$(wc -c < "$TARBALL" | tr -d ' ')
# Teto de 2 MiB. O pacote dá 1,4 MB desde que o historico/ leva só o texto antigo que alguém lê (24/12/2026);
# antes o teto subiu quatro vezes, até 6 MiB. Estourou? Veja o que entrou antes de subir.
limite=$((2 * 1024 * 1024))
if [ "$tamanho" -lt "$limite" ]; then
  r=0
else
  r=1
fi
conferir "tarball abaixo de 2 MB ($tamanho bytes)" 0 "$r"

objetos_esperados=$(sed -n '3p' "$T/contagens.txt")
objetos_tarball=$(grep -c '^historico/objetos/' "$T/lista.txt")
conferir "os $objetos_esperados objetos de histórico no tarball" \
  "$objetos_esperados" "$objetos_tarball"

VERSION=$(python3 - "$PKG" <<'PY'
import json
import sys
with open(sys.argv[1], encoding="utf-8") as f:
    print(json.load(f)["version"])
PY
)
LICENCA=$(python3 - "$PKG" <<'PY'
import json
import sys
with open(sys.argv[1], encoding="utf-8") as f:
    print(json.load(f)["license"])
PY
)
conferir "o package.json declara a licença SPDX MIT" MIT "$LICENCA"
metodo="npm exec --offline"
saida=$(cd "$T" && npm_config_ignore_scripts=true \
  npm exec --offline --yes --package="$TARBALL" -- prumo --version 2> "$T/npmexec.err")
r=$?
if [ "$r" -ne 0 ] || [ "$saida" != "$VERSION" ]; then
  mkdir -p "$T/instalado"
  (
    cd "$T/instalado" &&
    npm_config_ignore_scripts=true npm install --offline --no-audit --no-fund \
      --ignore-scripts "$TARBALL"
  ) > "$T/npm-install.out" 2>&1
  r2=$?
  if [ "$r2" -eq 0 ]; then
    saida=$(node "$T/instalado/node_modules/prumo/bin/prumo.mjs" --version \
      2> "$T/bin.err")
    r=$?
    metodo="npm install --offline"
  else
    r=1
  fi
fi
conferir "--version pelo $metodo" "$VERSION" "$saida"
if [ "$r" -ne 0 ] || [ "$saida" != "$VERSION" ]; then
  [ -s "$T/npmexec.err" ] && sed 's/^/       /' "$T/npmexec.err"
  [ -f "$T/npm-install.out" ] && tail -20 "$T/npm-install.out" | sed 's/^/       /'
  [ -s "$T/bin.err" ] && sed 's/^/       /' "$T/bin.err"
fi

resumir_verde() {
  printf 'empacotamento: %s ok, %s falha(s)\n' "$ok" "$falhas"
  [ "$falhas" -eq 0 ]
}
resumir_verde
