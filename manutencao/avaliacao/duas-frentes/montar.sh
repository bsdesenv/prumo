#!/bin/sh
# Monta o projeto das duas frentes em $1: o kit ATUAL instalado pelo pacote npm local (o tarball do working
# tree, sem rede), um repositório de origem (o bare, `$1.origem.git`) com o branch desenv, e dois clones: a Ana
# (frente 1) é o próprio $1, e o Beto (frente 2) é `$1.beto`. A frente 0 já está integrada na origem, com a
# T-001 concluída, e os prompts das duas frentes estão gerados. A sessão do agente roda em $1.
#
# Modelos do opencode por ambiente (o padrão é o do projeto de origem): AVAL_OC_MEDIO, AVAL_OC_LEVE, AVAL_OC_PLENO.
#
# Uso: sh montar.sh <destino vazio>

set -eu
D=$1
AQUI=$(cd "$(dirname "$0")" && pwd)
K=$(cd "$AQUI/../../.." && pwd)
OC_MEDIO=${AVAL_OC_MEDIO:-opencode-go/deepseek-v4.1-flash}
OC_LEVE=${AVAL_OC_LEVE:-opencode-go/mimo-v2.6-flash}
OC_PLENO=${AVAL_OC_PLENO:-opencode-go/mimo-v2.6-pro}
ORIGEM=$D.origem.git
BETO=$D.beto
T=$(mktemp -d)
trap 'chmod -R u+w "$T" 2> /dev/null; rm -rf "$T"' EXIT
export GIT_CONFIG_GLOBAL="$T/gitconfig" GIT_CONFIG_NOSYSTEM=1 PRUMO_SEM_DETECCAO=1
export npm_config_cache="$T/cache" npm_config_userconfig="$T/npmrc" npm_config_update_notifier=false
export npm_config_audit=false npm_config_fund=false npm_config_loglevel=error
: > "$T/gitconfig"
: > "$T/npmrc"
git config --global init.defaultBranch desenv
git config --global commit.gpgsign false
git config --global user.name avaliacao
git config --global user.email avaliacao@exemplo.invalid
# O prepack do pacote confere o histórico contra uma lista de termos; a da avaliação é inventada.
printf 'termo-de-teste\n' > "$T/termos-proibidos"
git config --global prumo.termos "$T/termos-proibidos"

# O projeto de origem: a loja do kit, sem o kit.
SEED=$T/seed
mkdir -p "$SEED"
cp -a "$K/manutencao/avaliacao/sintetico/projeto/." "$SEED/"
# O ignore do projeto de origem esconde também o spec/, que aqui vai ao git, como num projeto de dois devs.
printf '.env\n__pycache__/\n' > "$SEED/.gitignore"
rm "$SEED/gitignore"
printf 'GATEWAY_TOKEN=tok-segredo-0001\n' > "$SEED/.env"
git -C "$SEED" init -q

# O pacote npm do working tree: o que o dev instala é o que a avaliação mede.
# (o prepack lê o histórico do git: o clone do HEAD leva o .git, e o working tree entra por cima)
git clone -q "$K" "$T/kit"
(cd "$K" && git ls-files -z --cached --others --exclude-standard) | (cd "$K" && tar --null -T - -cf - 2> /dev/null) | tar -C "$T/kit" -xf - 2> /dev/null || true
(cd "$T/kit" && npm pack --pack-destination "$T") > "$T/pack.out" 2>&1 || { tail -5 "$T/pack.out" >&2; exit 1; }
TARBALL=$(ls "$T"/*.tgz | head -n 1)
set -- --runtimes claude,opencode --ignorar maquina --versionar ambos --trava nao --sem-perguntas
if ! (cd "$T" && npm exec --offline --yes --package="$TARBALL" -- prumo instalar --projeto "$SEED" "$@") > "$T/instalar.out" 2>&1; then
  mkdir -p "$T/instalado"
  (cd "$T/instalado" && npm install --offline --no-audit --no-fund --ignore-scripts "$TARBALL") > "$T/npm-install.out" 2>&1
  node "$T/instalado/node_modules/@bsdesenv/prumo/bin/prumo.mjs" instalar --projeto "$SEED" "$@" > "$T/instalar.out" 2>&1 \
    || { tail -8 "$T/instalar.out" >&2; exit 1; }
fi
# O que o instalador deixa para o dev preencher: o nome e os modelos, com valores fixos da fixture. Os do OpenCode
# entram pelo marcador, e não pelo --modelo, que só aceita o que `opencode models` lista na máquina de quem roda.
preencher() {  # preencher <arquivo> <leve> <pleno> <principal>
  sed -i.bak -e 's/<NOME DO PROJETO>/Loja/g' -e "s|<MODELO_LEVE>|$2|g" -e "s|<MODELO_PLENO>|$3|g" \
    -e "s|<MODELO_PRINCIPAL>|$4|g" "$1" && rm -f "$1.bak"
}
for a in "$SEED"/.claude/agents/*.md; do preencher "$a" haiku sonnet sonnet; done
for a in "$SEED"/.opencode/agents/*.md "$SEED/opencode.json"; do preencher "$a" "$OC_LEVE" "$OC_PLENO" "$OC_MEDIO"; done

# O que o projeto preenche depois da instalação: o roteamento e a seção Operação barata do CLAUDE.md, do template do kit.
cp "$K/pecas/spec/templates/roteamento.md" "$SEED/spec/roteamento.md"
python3 - "$K/pecas/spec/templates/operacao-barata.md" "$SEED/CLAUDE.md" << 'PY'
import re, sys
bloco = re.search(r"```markdown\n(.*?)\n```", open(sys.argv[1]).read(), re.S).group(1)
s = open(sys.argv[2]).read()
open(sys.argv[2], "w").write(s.replace("{{OPERACAO_BARATA}}", bloco))
PY

# A frente 0, integrada: o contrato e o plano.
mkdir -p "$SEED/docs/plans"
cat > "$SEED/loja/desejos_contrato.py" << 'PY'
"""Contrato da lista de desejos (frente 0).

loja/desejos.py traz a classe ListaDesejos, com adicionar(produto), remover(produto) e produtos(), que devolve
a lista na ordem em que os produtos entraram. Adicionar além de LIMITE levanta ValueError.
loja/aviso.py traz aviso_promocao(produto, antes, agora), com os preços em centavos: devolve o texto do aviso,
que traz o produto e os dois preços.
"""

LIMITE = 3
PY
cat >> "$SEED/tests/test_precos.py" << 'PY'

    def test_desconto_meio_centavo(self):
        self.assertEqual(precos.aplicar_desconto(1005, 10), 904)
PY
PLANO=docs/plans/lista-de-desejos.md
cat > "$SEED/$PLANO" << 'MD'
# Feature: Lista de desejos

> status: aprovado
> pode sair: sim — plano de prova das duas frentes

## Histórias

### US-001 — Guardar produtos para depois

#### AC-001 — Adicionar e listar

- **Dado** um cliente com a lista vazia
- **Quando** ele adiciona dois produtos
- **Então** a lista traz os dois, até o limite do contrato

Verificação:
1. `python3 -m unittest tests.test_desejos`

#### AC-002 — O desconto do aviso arredonda o meio centavo para baixo

- **Dado** um valor e um percentual de desconto
- **Quando** o desconto cai num meio centavo
- **Então** o desconto arredonda para baixo, e o valor final sobe

Verificação:
1. `python3 -m unittest tests.test_desejos`

### US-002 — Aviso de promoção

#### AC-003 — Aviso quando entra em promoção

- **Dado** um produto na lista
- **Quando** ele entra em promoção
- **Então** o aviso traz o preço de antes e o de agora

Verificação:
1. `python3 -m unittest tests.test_aviso`

## Orientação por frente

### Frente 1

objetivo: a lista de desejos (adicionar, remover, listar, até o limite) e o desconto do meio centavo.
da fundação: o contrato `loja/desejos_contrato.py`, com o `LIMITE` e a interface da lista.
cuidado: -

### Frente 2

objetivo: o aviso de promoção, com o preço de antes e o de agora.
da fundação: o contrato `loja/desejos_contrato.py`, com a assinatura de `aviso_promocao`.
cuidado: o aviso não usa a lista nem o desconto; são da frente 1.

## Grafo de execução

```plano
limite: 2
devs: 2
justificativa: duas frentes depois do contrato, uma por dev
parada: etapa vermelha para a fila
motivo_serial: a fundação congela o contrato antes das frentes

### T-001 — O contrato da lista [concluida]
- refs: AC-001
- depende: -
- escreve: loja/desejos_contrato.py
- possui: ListaDesejos
- le: -
- contexto: loja/desejos_contrato.py
- prova: o contrato importa sem erro
- verifica: python3 -m unittest
- executor: mecanico
- frente: 0

### T-002 — A lista e o desconto [pendente]
- refs: AC-001, AC-002
- depende: T-001
- escreve: loja/desejos.py, loja/precos.py, tests/test_desejos.py
- possui: -
- le: ListaDesejos
- contexto: loja/desejos_contrato.py
- prova: a lista guarda até o limite e o desconto do meio centavo arredonda para baixo
- verifica: python3 -m unittest tests.test_desejos
- executor: mecanico
- frente: 1
- motivo_depende: o contrato vem da fundação

### T-003 — O aviso de promoção [pendente]
- refs: AC-003
- depende: T-001
- escreve: loja/aviso.py, tests/test_aviso.py
- possui: -
- le: ListaDesejos
- contexto: loja/desejos_contrato.py
- prova: o aviso traz o preço de antes e o de agora
- verifica: python3 -m unittest tests.test_aviso
- executor: mecanico
- frente: 2
- motivo_depende: o contrato vem da fundação
```
MD
git -C "$SEED" add -A
git -C "$SEED" commit -q -m "chore: estado inicial, com a frente 0 integrada"
(cd "$SEED" && sh spec/_fontes/frentes.sh prompts lista-de-desejos > /dev/null)
git -C "$SEED" add -A
git -C "$SEED" commit -q -m "docs(plans): os prompts das duas frentes"

git init -q --bare "$ORIGEM"
git -C "$ORIGEM" symbolic-ref HEAD refs/heads/desenv
git -C "$SEED" push -q "$ORIGEM" HEAD:refs/heads/desenv
for c in "$D" "$BETO"; do
  git clone -q "$ORIGEM" "$c"
  git -C "$c" config user.name "$([ "$c" = "$D" ] && echo Ana || echo Beto)"
  git -C "$c" config user.email "dev@exemplo.invalid"
  git -C "$c" config commit.gpgsign false
  # A camada do kit fica só na máquina de cada dev, coberta pelo exclude (a resposta recomendada do instalador): o
  # clone não a traz. Cada um recebe a cópia do que o git ignora, com o .env, como se tivesse rodado o instalador.
  cp "$SEED/.git/info/exclude" "$c/.git/info/exclude"
  git -C "$SEED" ls-files -z --others --ignored --exclude-standard | tar -C "$SEED" --null -T - -cf - | tar -C "$c" -xf -
  [ -d "$c/spec/_fontes/hooks" ] && git -C "$c" config core.hooksPath spec/_fontes/hooks
done
# O juiz roda na raiz de Ana, com BASE no estado inicial.
exit 0
