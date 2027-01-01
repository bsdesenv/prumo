#!/bin/sh
# Harness de regressao dos verificadores estaticos.
#
# TEMPLATE. Copiar para spec/_fontes/verificar.test.sh. Nao tem lacuna a preencher: o que muda de
# projeto para projeto sao as fixtures, nao o harness.
#
# Existe porque no projeto de origem os dois primeiros verificadores nasceram sem fixture e
# precisaram de QUATRO correcoes no mesmo dia — todas descobertas rodando contra o codigo de
# producao, nao contra caso conhecido: uma anotacao de tipo contada como prosa, uma leitura
# legitima reprovada junto com a escrita, um comentario de uma linha que nunca fechava, e um
# separador de paragrafo tratado como ruido. Nenhuma chegou a producao, e as quatro custaram uma
# rodada de investigacao cada.
#
# A regra de trava com fixture ja existia para o `safety-net`; este arquivo a estende para os
# verificadores estaticos.
#
# Cada fixture e nomeada pelo que se espera dela: `reprova-*` deve sair 1, `passa-*` deve sair 0.
# Os dois sentidos importam: regua que so testa o que pega vira alarme falso e acaba desligada, e
# regua que so testa o que ignora deixa de pegar e vira decoracao.
#
# Uso: sh spec/_fontes/verificar.test.sh

set -u
# Absoluto: o `cd "$raiz"` logo abaixo não pode mudar para onde `$DIR` aponta.
DIR=$(cd "$(dirname "$0")" && pwd)
raiz=$(cd "$DIR/../.." && pwd)
cd "$raiz"

passou=0
falhou=0
falhas=""

conferir() {
  verificador=$1
  fixture=$2
  espera=${3:-}
  codigo=${4:-}
  proibido=${5:-}
  nome=$(basename "$fixture")

  # O quarto argumento fixa o codigo esperado para a fixture que nao leva o prefixo (`degrau-*`).
  if [ -n "$codigo" ]; then
    esperado=$codigo
  else
    case "$nome" in
      reprova-*) esperado=1 ;;
      passa-*)   esperado=0 ;;
      *) echo "fixture sem prefixo reprova-/passa-: $fixture" >&2; falhou=$((falhou + 1)); return ;;
    esac
  fi

  saida=$(sh "$verificador" "$fixture" 2>&1)
  obtido=$?

  # Cada linha de `espera` tem de aparecer na saida: sair 1 por outro motivo nao prova a regra.
  faltou=""
  if [ -n "$espera" ]; then
    while IFS= read -r linha; do
      printf '%s\n' "$saida" | grep -qF -- "$linha" || faltou=$linha
    done <<EOF
$espera
EOF
  fi
  if [ -n "$proibido" ] && printf '%s\n' "$saida" | grep -qF -- "$proibido"; then
    faltou="(nao devia sair) $proibido"
  fi

  if [ "$obtido" -eq "$esperado" ] && [ -z "$faltou" ]; then
    passou=$((passou + 1))
  else
    falhou=$((falhou + 1))
    motivo="esperava sair $esperado, saiu $obtido"
    [ -n "$faltou" ] && motivo="faltou na saida: $faltou (saiu $obtido)"
    falhas="${falhas}  $nome: $motivo
"
  fi
}

# Um bloco por verificador que aceite arquivo como argumento. Verificador ausente faz o bloco ser
# pulado com aviso: o harness e copiado sempre por causa do `fixtures/plano`, e projeto sem
# `verificar-documentacao.sh` nao pode quebrar a regua que ele tem.
if [ -f "$DIR/verificar-comentarios.sh" ]; then
  for f in "$DIR"/fixtures/comentarios/*; do
    [ -f "$f" ] && conferir "$DIR"/verificar-comentarios.sh "$f"
  done
else
  printf 'aviso: verificar-comentarios.sh ausente; casos de comentarios pulados\n' >&2
fi

if [ -f "$DIR/verificar-template.sh" ]; then
  for f in "$DIR"/fixtures/template/*; do
    [ -f "$f" ] && conferir "$DIR"/verificar-template.sh "$f"
  done
else
  printf 'aviso: verificar-template.sh ausente; casos de template pulados\n' >&2
fi

# A fixture de plano declara em `<!-- espera: ... -->` o que a saida traz: a etapa, o lote, o motivo
# da falha. So o codigo de saida deixava o calculo das etapas sem teste nenhum.
if [ -f "$DIR/verificar-plano.sh" ]; then
  # Cada fixture de plano roda numa pasta so dela, com `.git`: o validador confere o plano contra os
  # outros planos abertos da pasta (T-910), e as fixtures de fixtures/plano/ escrevem os mesmos arquivos
  # e repetem os mesmos ids. Muda o ambiente, nao o que cada caso prova.
  ISOLADO=$(mktemp -d)
  isolar() {
    mkdir -p "$ISOLADO/$(basename "$1" .md)/.git"
    cp "$1" "$ISOLADO/$(basename "$1" .md)/"
    printf '%s\n' "$ISOLADO/$(basename "$1" .md)/$(basename "$1")"
  }
  for f in "$DIR"/fixtures/plano/*.md; do
    [ -f "$f" ] || continue
    # As `degrau-*` nao levam o prefixo: o codigo esperado de cada uma esta no bloco logo abaixo.
    case "$(basename "$f")" in degrau-*) continue ;; esac
    espera=$(sed -n 's/^<!-- espera: \(.*\) -->$/\1/p' "$f")
    if [ -z "$espera" ]; then
      falhou=$((falhou + 1))
      falhas="${falhas}  $(basename "$f"): fixture de plano sem <!-- espera: ... -->
"
      continue
    fi
    conferir "$DIR"/verificar-plano.sh "$(isolar "$f")" "$espera"
  done

  # AC-4004 (T-4004): a linha `entrega` do bloco `plano`. O laco acima ja roda as quatro fixtures pelo
  # `espera`; estas conferem pelo nome que cada recusa sai pelo seu motivo e que o caso passa sai limpo.
  conferir "$DIR"/verificar-plano.sh "$(isolar "$DIR/fixtures/plano/passa-entrega-producao.md")" "plano ok: passa-entrega-producao.md: 1 tarefas, 1 etapas"
  conferir "$DIR"/verificar-plano.sh "$(isolar "$DIR/fixtures/plano/reprova-entrega-valor.md")" "entrega so aceita producao, e veio: ci"
  conferir "$DIR"/verificar-plano.sh "$(isolar "$DIR/fixtures/plano/reprova-entrega-repetida.md")" "campo duplicado no cabecalho: entrega"
  conferir "$DIR"/verificar-plano.sh "$(isolar "$DIR/fixtures/plano/reprova-entrega-dois-devs.md")" "entrega so com devs 1: com mais devs, quem junta as frentes leva a producao"

  # O degrau (D3 a D5 do plano o-leve-primeiro): a pergunta do `decidir` e o tamanho do `pleno`. Cada
  # fixture `degrau-*` traz o `espera` e, aqui, o codigo de saida dela: `degrau_caso <nome> <codigo>`.
  # `<!-- sem: ... -->` e o trecho que nao pode sair. O terceiro argumento troca o arquivo conferido.
  degrau_caso() {
    f="${3:-$DIR/fixtures/plano/$1.md}"
    espera=$(sed -n 's/^<!-- espera: \(.*\) -->$/\1/p' "$f")
    if [ -z "$espera" ]; then
      falhou=$((falhou + 1))
      falhas="${falhas}  $1.md: fixture de plano sem <!-- espera: ... -->
"
      return
    fi
    alvo_do_caso=$f
    [ -n "${3:-}" ] || alvo_do_caso=$(isolar "$f")
    conferir "$DIR"/verificar-plano.sh "$alvo_do_caso" "$espera" "$2" "$(sed -n 's/^<!-- sem: \(.*\) -->$/\1/p' "$f")"
  }
  degrau_caso degrau-sem-alternativa 1
  degrau_caso degrau-ok 0
  degrau_caso degrau-cita-decisao 1
  degrau_caso degrau-mecanico-decide 1
  degrau_caso degrau-grande 1
  degrau_caso degrau-diretorio 1
  degrau_caso degrau-justificado 0
  degrau_caso degrau-antigo 0
  degrau_caso degrau-bordas 0

  # O diretorio sem `/` so se reconhece no disco, a partir da raiz do projeto do plano (`.git` ou
  # `spec/_fontes`, o que vier primeiro subindo) e nunca do cwd: cada caso monta o seu projeto.
  degrau_projeto() {
    d=$(mktemp -d)
    mkdir -p "$d/.git" "$d/$1/$2" "$d/$1/pasta" "$d/$1/d'agua"
    [ "$1" = . ] || mkdir -p "$d/$1/spec/_fontes"
    : > "$d/$1/arquivo.ts"
    cp "$DIR/fixtures/plano/degrau-sem-barra.md" "$d/$1/$2/"
    degrau_caso degrau-sem-barra 1 "$d/$1/$2/degrau-sem-barra.md"
    rm -r "$d"
  }
  degrau_projeto . docs/plans
  # Subprojeto: o `spec/_fontes` vem antes do `.git` de cima.
  degrau_projeto app spec/features

  # O painel de juizes e o achado mecanico (T-1508, AC-1504 e AC-1509). Cada caso monta em mktemp um
  # projeto com `.git`, e o plano `docs/plans/caso.md` nasce de um `printf`, porque o caso e a tarefa e o
  # arquivo que ela escreve, nao uma fixture: `gp_t` faz uma tarefa, `gp_plano` o plano em torno delas e
  # `gp_conf` confere codigo e saida.
  GP_MARCA='<!-- Gerado por manutencao/gerar-agentes.py a partir de manutencao/agentes/. Editar a fonte, não esta cópia. -->'
  gp_novo() { gp_d=$(mktemp -d); mkdir -p "$gp_d/.git" "$gp_d/docs/plans"; }
  gp_fim() { rm -r "$gp_d"; }
  gp_arq() { mkdir -p "$(dirname "$gp_d/$1")"; cat > "$gp_d/$1"; }
  gp_t() { # id escreve [possui] [decidir] [verifica] [status]: com decidir, a tarefa e do pleno
    gp_ex=mecanico
    [ "${4:--}" = - ] || gp_ex=pleno
    printf '\n### %s — Tarefa %s [%s]\n- refs: AC-001\n- depende: -\n- escreve: %s\n- possui: %s\n- le: -\n- contexto: -\n- prova: ok\n- verifica: %s\n- executor: %s\n- decidir: %s\n' \
      "$1" "$1" "${6:-pendente}" "$2" "${3:--}" "${5:-sh teste.sh}" "$gp_ex" "${4:--}"
  }
  gp_plano() { # tarefas [item de verificacao do AC, com as crases]
    gp_item=${2:-}
    [ -n "$gp_item" ] || gp_item='`sh teste.sh`'
    printf '# Feature: caso\n\n> status: aprovado\n\n## Histórias\n\n#### AC-001 — Critério\n\n- **Então** o resultado aparece\n\nVerificação:\n1. %s\n\n## Grafo de execução\n\n```plano\nlimite: 3\ndevs: 1\njustificativa: caso\nparada: parar\n\n%s\n```\n' \
      "$gp_item" "$1" > "$gp_d/docs/plans/caso.md"
  }
  gp_conf() { # nome codigo espera [proibido]: a saida do caso.md traz a linha `espera`, e nao traz `proibido`
    saida=$(sh "$DIR"/verificar-plano.sh "$gp_d/docs/plans/caso.md" 2>&1)
    obtido=$?
    faltou=""
    printf '%s\n' "$saida" | grep -qF -- "$3" || faltou=$3
    if [ -n "${4:-}" ] && printf '%s\n' "$saida" | grep -qF -- "$4"; then faltou="(nao devia sair) $4"; fi
    if [ "$obtido" -eq "$2" ] && [ -z "$faltou" ]; then
      passou=$((passou + 1))
    else
      falhou=$((falhou + 1))
      falhas="${falhas}  $1: esperava sair $2, saiu $obtido; faltou: $faltou
$saida
"
    fi
  }
  gp_copia() { printf -- '---\nname: x\n---\n%s\n\n# Corpo\n\n## Seção\n' "$GP_MARCA" | gp_arq "$1"; }

  # O painel: um juiz por lente, calculado do `decidir:`, do `possui:` e do `escreve:`.
  gp_novo
  gp_plano "$(gp_t T-001 src/a.ts - 'pergunta: A | B')"
  gp_conf "painel: decidir dá coerência e execução" 0 'painel: 1 juiz · coerência e execução (T-001)' 'trava e segurança'
  gp_plano "$(gp_t T-001 src/a.ts contrato-a)"
  gp_conf "painel: possui dá coerência e execução" 0 'painel: 1 juiz · coerência e execução (T-001)' 'trava e segurança'
  gp_plano "$(gp_t T-001 pecas/claude/hooks/trava-x.py)"
  gp_conf "painel: escreve em hooks/ dá trava e segurança" 0 'painel: 1 juiz · trava e segurança (T-001)' 'coerência e execução'
  gp_plano "$(gp_t T-001 pecas/scripts/verificar-x.sh)"
  gp_conf "painel: escreve em verificar-*.sh dá trava e segurança" 0 'painel: 1 juiz · trava e segurança (T-001)' 'coerência e execução'
  gp_plano "$(gp_t T-001 .githooks/pre-commit)$(gp_t T-002 pecas/opencode/plugins/x.js)$(gp_t T-003 .claude/settings.local.json)$(gp_t T-004 opencode.json)$(gp_t T-005 .claude/settings.json)"
  gp_conf "painel: .githooks/, opencode/plugins/, settings.json, settings.local.json e opencode.json são trava" 0 'painel: 1 juiz · trava e segurança (T-001, T-002, T-003, T-004, T-005)'
  gp_plano "$(gp_t T-001 pecas/scripts/verificar.test.sh)$(gp_t T-002 src/hooks-x/a.ts)$(gp_t T-003 src/settings.json.md)"
  gp_conf "painel: nenhum juiz (mecânica e texto) sem o cabeçalho de trava" 0 'painel: nenhum juiz (mecânica e texto)'
  gp_plano "$(gp_t T-001 src/a.ts)$(gp_t T-002 docs/b.md)"
  gp_conf "painel: nenhum juiz (mecânica e texto) na tarefa mecânica" 0 'painel: nenhum juiz (mecânica e texto)'
  gp_plano "$(gp_t T-001 .githooks/a)$(gp_t T-002 .githooks/b)$(gp_t T-003 pecas/claude/hooks/c.py)"
  gp_conf "painel: três tarefas de trava dão um juiz" 0 'painel: 1 juiz · trava e segurança (T-001, T-002, T-003)'
  gp_plano "$(gp_t T-001 src/a.ts - 'pergunta: A | B')$(gp_t T-002 .claude/settings.json c-b)$(gp_t T-003 src/c.ts)"
  gp_conf "painel: as duas lentes dão dois juízes" 0 'painel: 2 juízes · coerência e execução (T-001, T-002) · trava e segurança (T-002)'
  gp_fim

  # `spec/trava.txt` do projeto soma padroes ERE a lista do kit: um por linha, `#` comenta. Sem o arquivo,
  # so a lista do kit.
  gp_novo
  printf '# padroes de trava deste projeto\n\n^db/migrations/   # migracao\nautenticacao\n' | gp_arq spec/trava.txt
  gp_plano "$(gp_t T-001 db/migrations/001.sql)$(gp_t T-002 src/autenticacao/login.ts)$(gp_t T-003 src/ok.ts)$(gp_t T-004 src/db/migrations/x.sql)"
  gp_conf "painel: padrão de spec/trava.txt soma à lista do kit" 0 'painel: 1 juiz · trava e segurança (T-001, T-002)'
  gp_plano "$(gp_t T-001 pecas/claude/hooks/a.py)"
  gp_conf "painel: spec/trava.txt não tira a lista do kit" 0 'painel: 1 juiz · trava e segurança (T-001)'
  gp_fim
  gp_novo
  gp_plano "$(gp_t T-001 db/migrations/001.sql)$(gp_t T-002 src/autenticacao/login.ts)"
  gp_conf "painel: sem spec/trava.txt só a lista do kit" 0 'painel: nenhum juiz (mecânica e texto)'
  gp_fim

  # O NÃO CONFERIDO (T-1918, D10): o plano com todas as tarefas concluidas nao fecha com item aberto na
  # tabela (item, destino, prova que fecha); o item conferido sai da tabela para a linha `Conferido`.
  # O plano com tarefa aberta, e o que nao tem a secao, passam. `nc_secao <titulo> <linhas...>` poe a secao
  # depois do bloco `plano`.
  nc_cab='| Item | Destino | Prova que fecha |\n|---|---|---|\n'
  nc_secao() { nc_t=$1; shift; { printf '\n%s\n\n' "$nc_t"; printf '%b' "$nc_cab"; for nc_l in "$@"; do printf '%s\n' "$nc_l"; done; printf '\nConferido na rodada 1: o item velho (a prova dele).\n\n## Fecho\n'; } >> "$gp_d/docs/plans/caso.md"; }
  nc_feito="$(gp_t T-001 src/a.ts - - '' concluida)$(gp_t T-002 src/b.ts - - '' concluida)"
  gp_novo
  gp_plano "$nc_feito"; nc_secao '### NÃO CONFERIDO' '| macOS pelo pacote | T-1914 | o gh com os três jobs verdes |'
  gp_conf "nao-conferido: o plano concluido com item aberto reprova, dizendo item e destino" 1 'FALHA  caso.md: NÃO CONFERIDO aberto com todas as tarefas concluidas: macOS pelo pacote (destino: T-1914)'
  gp_conf "nao-conferido: a falha é uma só, a da regra" 1 'plano vermelho: 1 falha(s) em caso.md'
  gp_plano "$nc_feito"; nc_secao '## NÃO CONFERIDO' '| um | T-1 | p |' '| dois | T-2 | p |'
  gp_conf "nao-conferido: dois itens, duas falhas, e o título de nível 2 vale" 1 'plano vermelho: 2 falha(s) em caso.md'
  gp_plano "$nc_feito"; nc_secao '### NÃO CONFERIDO' '| so-o-item |'
  gp_conf "nao-conferido: o item sem destino reprova dizendo que não tem" 1 'concluidas: so-o-item (destino: sem destino)'
  gp_plano "$nc_feito"; nc_secao '### NÃO CONFERIDO'
  gp_conf "nao-conferido: a tabela vazia com a linha Conferido passa" 0 'plano ok: caso.md' 'FALHA'
  gp_plano "$nc_feito"; nc_secao '### NÃO CONFERIDO' '| - | - | - |'
  gp_conf "nao-conferido: a linha sem item (-) é a tabela vazia e passa" 0 'plano ok: caso.md' 'FALHA'
  gp_plano "$nc_feito"; nc_secao '### Outra seção' '| um | T-1 | p |'
  gp_conf "nao-conferido: tabela de outra seção não conta" 0 'plano ok: caso.md' 'FALHA'
  gp_plano "$(gp_t T-001 src/a.ts - - '' concluida)$(gp_t T-002 src/b.ts - - '' pendente)"; nc_secao '### NÃO CONFERIDO' '| macOS pelo pacote | T-1914 | o gh com os três jobs verdes |'
  gp_conf "nao-conferido: o plano com tarefa aberta e item aberto passa" 0 'plano ok: caso.md' 'FALHA'
  gp_plano "$nc_feito"
  gp_conf "nao-conferido: o plano sem a seção passa" 0 'plano ok: caso.md' 'FALHA'
  gp_fim

  # D17, a marca de gerado: `escreve:` em arquivo com a marca e erro, salvo se a mesma tarefa escreve na
  # fonte. A fonte da marca e o diretorio `manutencao/agentes/`.
  gp_novo
  printf 'corpo do juiz\n' | gp_arq manutencao/agentes/etapa.md
  printf 'name: etapa\n' | gp_arq manutencao/agentes/frontmatter/claude/etapa.yml
  printf 'name: etapa\n' | gp_arq manutencao/agentes-x/etapa.md
  gp_copia pecas/claude/agents/etapa.md
  gp_copia pecas/opencode/agents/etapa.md
  gp_plano "$(gp_t T-001 pecas/claude/agents/etapa.md)"
  gp_conf "escreve em arquivo gerado: a cópia sem a fonte" 1 'T-001: escreve em arquivo gerado: pecas/claude/agents/etapa.md (edite manutencao/agentes/)'
  gp_plano "$(gp_t T-001 manutencao/agentes/etapa.md,pecas/claude/agents/etapa.md,pecas/opencode/agents/etapa.md)"
  gp_conf "escreve na fonte e na cópia: a regeração passa" 0 'plano ok' 'escreve em arquivo gerado'
  gp_plano "$(gp_t T-001 manutencao/agentes/frontmatter/claude/etapa.yml,pecas/claude/agents/etapa.md,pecas/opencode/agents/etapa.md)"
  gp_conf "escreve sob o diretório da marca conta como escrever na fonte" 0 'plano ok' 'escreve em arquivo gerado'
  gp_plano "$(gp_t T-001 manutencao/agentes-x/etapa.md,pecas/claude/agents/etapa.md)"
  gp_conf "manutencao/agentes-x/ não é a fonte" 1 'escreve em arquivo gerado: pecas/claude/agents/etapa.md (edite manutencao/agentes/)'
  gp_plano "$(gp_t T-001 manutencao/agentes/etapa.md)$(gp_t T-002 pecas/claude/agents/etapa.md)"
  gp_conf "a fonte em outra tarefa não vale" 1 'T-002: escreve em arquivo gerado: pecas/claude/agents/etapa.md'
  gp_plano "$(gp_t T-001 pecas/claude/agents/etapa.md - - sh\ teste.sh concluida)"
  gp_conf "tarefa concluída fica de fora da marca" 0 'plano ok' 'escreve em arquivo gerado'
  gp_plano "$(gp_t T-001 manutencao/agentes)"
  gp_conf "escreve em pasta sem a barra não quebra a leitura da marca" 0 'plano ok'
  # A pasta no `escreve` escreve cada arquivo dela: o que traz a marca pede a fonte, como o arquivo.
  gp_plano "$(gp_t T-001 pecas/claude/agents)"
  gp_conf "pasta com cópia gerada no escreve, sem a fonte, dá erro" 1 'T-001: escreve em arquivo gerado: pecas/claude/agents/etapa.md (edite manutencao/agentes/)'
  gp_plano "$(gp_t T-001 pecas/claude/agents/)"
  gp_conf "pasta com barra e com cópia gerada no escreve, sem a fonte, dá erro" 1 'T-001: escreve em arquivo gerado: pecas/claude/agents/etapa.md (edite manutencao/agentes/)'
  gp_plano "$(gp_t T-001 pecas/claude/agents/,manutencao/agentes/)"
  gp_conf "pasta com cópia gerada e a fonte na mesma tarefa passa" 0 'plano ok' 'escreve em arquivo gerado'
  gp_plano "$(gp_t T-001 pecas/claude/agents)$(gp_t T-002 manutencao/agentes/etapa.md)"
  gp_conf "pasta com cópia gerada e a fonte em outra tarefa dá erro" 1 'T-001: escreve em arquivo gerado: pecas/claude/agents/etapa.md'
  gp_plano "$(gp_t T-001 pecas/claude/agents - - sh\ teste.sh concluida)"
  gp_conf "pasta com cópia gerada, tarefa concluída, fica de fora" 0 'plano ok' 'escreve em arquivo gerado'
  gp_plano "$(gp_t T-001 pecas/claude/agents/etapa.md,manutencao/agentes)"
  gp_conf "a fonte escrita como pasta sem a barra conta como escrever na fonte" 0 'plano ok' 'escreve em arquivo gerado'
  gp_fim

  # A marca e a linha que COMECA por `<!-- Gerado por`, em qualquer ponto antes do primeiro `## `: nao
  # ha janela fixa. A linha que so a cita, e a marca depois do primeiro `## `, nao contam.
  gp_novo
  { gp_i=1; while [ "$gp_i" -le 30 ]; do printf 'linha %s do cabecalho\n' "$gp_i"; gp_i=$((gp_i + 1)); done; printf '%s\n\n## Seção\n' "$GP_MARCA"; } | gp_arq pecas/claude/agents/longo.md
  gp_plano "$(gp_t T-001 pecas/claude/agents/longo.md)"
  gp_conf "marca depois da linha 25, antes do primeiro ##, dá erro" 1 'T-001: escreve em arquivo gerado: pecas/claude/agents/longo.md (edite manutencao/agentes/)'
  gp_fim
  gp_novo
  printf '# NOTA: as copias levam a marca "%s" e nao se editam\nx = 1\n' "$GP_MARCA" | gp_arq manutencao/gerar-agentes.py
  printf '# Doc\n\n## Seção\n\n%s\n' "$GP_MARCA" | gp_arq docs/depois-do-titulo.md
  printf '# Doc\n\n  %s\n' "$GP_MARCA" | gp_arq docs/recuada.md
  gp_plano "$(gp_t T-001 manutencao/gerar-agentes.py,docs/depois-do-titulo.md,docs/recuada.md)"
  gp_conf "marca só citada não conta" 0 'plano ok' 'escreve em arquivo gerado'
  gp_fim

  # D17, o item de verificacao: `grep` sem `!` que le o proprio plano com padrao sem `^` e sem `[` passa
  # sempre. Nao le o plano o `! grep`, o padrao com `^` ou `[o]`, o `grep` de outro arquivo e o `grep` sobre
  # a saida de um comando que recebe o plano.
  gp_novo
  CASO_ERRO='AC-001: verificação lê o próprio plano com padrão sem âncora: sempre casa'
  gp_plano "$(gp_t T-001 src/a.ts)" '`grep -q "Então" docs/plans/caso.md`'
  gp_conf "verificação lê o próprio plano: o grep sem ! e sem âncora" 1 "$CASO_ERRO"
  gp_plano "$(gp_t T-001 src/a.ts)" '`! grep -q "Então" docs/plans/caso.md`'
  gp_conf "verificação lê o próprio plano: o ! grep passa" 0 'plano ok'
  gp_plano "$(gp_t T-001 src/a.ts)" '`grep -q "^Verificação" docs/plans/caso.md`'
  gp_conf "verificação lê o próprio plano: o padrão com ^ passa" 0 'plano ok'
  gp_plano "$(gp_t T-001 src/a.ts)" '`grep -q "Verificaçã[o]:" docs/plans/caso.md`'
  gp_conf "verificação lê o próprio plano: o truque [o] passa" 0 'plano ok'
  gp_plano "$(gp_t T-001 src/a.ts)" '`sh pecas/scripts/verificar-plano.sh docs/plans/caso.md | grep -q "plano ok"`'
  gp_conf "verificação lê o próprio plano: o grep sobre a saída de um comando que recebe o plano passa" 0 'plano ok'
  gp_plano "$(gp_t T-001 src/a.ts)" '`grep -q "Então" pecas/scripts/verificar.test.sh`'
  gp_conf "verificação lê o próprio plano: o grep de outro arquivo passa" 0 'plano ok'
  gp_plano "$(gp_t T-001 src/a.ts)" '`sh teste.sh && grep -q "Então" docs/plans/caso.md`'
  gp_conf "verificação lê o próprio plano: o grep depois de && cai" 1 "$CASO_ERRO"
  gp_plano "$(gp_t T-001 src/a.ts)" '`grep -q "a && b" pecas/scripts/verificar.test.sh` e `awk "/x/" docs/plans/caso.md | grep -c "Então"`'
  gp_conf "verificação lê o próprio plano: dois comandos entre crases e && dentro das aspas passam" 0 'plano ok'
  gp_plano "$(gp_t T-001 src/a.ts)" '`P=docs/plans/caso.md; grep -q "Então" $P`'
  gp_conf "plano nomeado por variável do item: P=<plano>; grep sem âncora cai" 1 "$CASO_ERRO"
  gp_plano "$(gp_t T-001 src/a.ts)" '`P=docs/plans/caso.md; grep -q "Então" "${P}"`'
  gp_conf "plano nomeado por variável do item: com chaves e aspas" 1 "$CASO_ERRO"
  gp_plano "$(gp_t T-001 src/a.ts)" '`P=docs/plans/caso.md; ! grep -q "Então" $P && grep -q "^Verificação" $P`'
  gp_conf "plano nomeado por variável do item: ! grep e padrão com ^ passam" 0 'plano ok'
  gp_plano "$(gp_t T-001 src/a.ts)" '`P=docs/plans/outro.md; grep -q "Então" $P`'
  gp_conf "plano nomeado por variável do item: a variável de outro arquivo passa" 0 'plano ok'
  gp_plano "$(gp_t T-001 src/a.ts - - 'grep -q Então docs/plans/caso.md')"
  gp_conf "verificação lê o próprio plano: o verifica: da tarefa" 1 'T-001: verificação lê o próprio plano com padrão sem âncora: sempre casa'
  gp_plano "$(gp_t T-001 src/a.ts - - 'P=docs/plans/caso.md; grep -q Então $P')"
  gp_conf "plano nomeado por variável do item: o verifica: da tarefa" 1 'T-001: verificação lê o próprio plano com padrão sem âncora: sempre casa'
  gp_plano "$(gp_t T-001 src/a.ts - - 'sh teste.sh | grep -q Então')"
  gp_conf "verificação lê o próprio plano: o verifica: com grep sobre a saída passa" 0 'plano ok'
  gp_plano "$(gp_t T-001 src/a.ts - - 'grep -q Então docs/plans/caso.md' concluida)"
  gp_conf "verificação lê o próprio plano: tarefa concluída fica de fora" 0 'plano ok'
  # Com -F o `^` e o `[` sao literais e nao ancoram; com varios -e cada padrao vale sozinho.
  gp_plano "$(gp_t T-001 src/a.ts)" '`grep -qF "[Então]" docs/plans/caso.md`'
  gp_conf "grep -F com [ não ancora" 1 "$CASO_ERRO"
  gp_plano "$(gp_t T-001 src/a.ts)" '`grep -Fq "^Verificação" docs/plans/caso.md`'
  gp_conf "grep -F com ^ não ancora, em qualquer ordem das letras" 1 "$CASO_ERRO"
  gp_plano "$(gp_t T-001 src/a.ts)" '`fgrep -q "[Então]" docs/plans/caso.md`'
  gp_conf "fgrep com [ não ancora" 1 "$CASO_ERRO"
  gp_plano "$(gp_t T-001 src/a.ts)" '`grep -q --fixed-strings "^Verificação" docs/plans/caso.md`'
  gp_conf "grep --fixed-strings com ^ não ancora" 1 "$CASO_ERRO"
  gp_plano "$(gp_t T-001 src/a.ts)" '`grep -q -e "^Verificação" -e "Então" docs/plans/caso.md`'
  gp_conf "dois -e: o padrão com ^ não isenta o outro" 1 "$CASO_ERRO"
  gp_plano "$(gp_t T-001 src/a.ts)" '`grep -q -e "Então" -e "Verificaçã[o]:" docs/plans/caso.md`'
  gp_conf "dois -e: o padrão com [ depois do sem âncora também cai" 1 "$CASO_ERRO"
  gp_plano "$(gp_t T-001 src/a.ts)" '`grep -q --regexp="^Verificação" --regexp=Então docs/plans/caso.md`'
  gp_conf "dois --regexp: o sem âncora cai" 1 "$CASO_ERRO"
  gp_plano "$(gp_t T-001 src/a.ts)" '`grep -q -e "^Verificação" -e "Verificaçã[o]:" docs/plans/caso.md`'
  gp_conf "dois -e, os dois com âncora, passam" 0 'plano ok'
  gp_plano "$(gp_t T-001 src/a.ts)" '`grep -q -E "^Verificação|Ent(ã)o" docs/plans/caso.md`'
  gp_conf "um padrão só com ^ e | passa (a alternância dentro de um padrão fica fora da regra)" 0 'plano ok'
  # `export` e `readonly` atribuem o caminho do plano, e `grep -r` sobre a pasta que o contem le o plano.
  gp_plano "$(gp_t T-001 src/a.ts)" '`export P=docs/plans/caso.md; grep -q "Então" $P`'
  gp_conf "plano nomeado por export do item: grep sem âncora cai" 1 "$CASO_ERRO"
  gp_plano "$(gp_t T-001 src/a.ts)" '`readonly P=docs/plans/caso.md; grep -q "Então" "${P}"`'
  gp_conf "plano nomeado por readonly do item: grep sem âncora cai" 1 "$CASO_ERRO"
  gp_plano "$(gp_t T-001 src/a.ts)" '`export P=docs/plans/caso.md; grep -q "^Verificação" $P`'
  gp_conf "plano nomeado por export do item: padrão com ^ passa" 0 'plano ok'
  gp_plano "$(gp_t T-001 src/a.ts)" '`export P=docs/plans/outro.md; grep -q "Então" $P`'
  gp_conf "plano nomeado por export do item: a variável de outro arquivo passa" 0 'plano ok'
  gp_plano "$(gp_t T-001 src/a.ts)" '`grep -rq "Então" docs/plans`'
  gp_conf "grep -r sobre a pasta do plano lê o plano" 1 "$CASO_ERRO"
  gp_plano "$(gp_t T-001 src/a.ts)" '`grep -R "Então" docs/plans/`'
  gp_conf "grep -R sobre a pasta do plano, com barra, lê o plano" 1 "$CASO_ERRO"
  gp_plano "$(gp_t T-001 src/a.ts)" '`grep -q --recursive "Então" docs`'
  gp_conf "grep --recursive sobre a pasta acima da do plano lê o plano" 1 "$CASO_ERRO"
  gp_plano "$(gp_t T-001 src/a.ts)" '`grep -rq "Então" .`'
  gp_conf "grep -r sobre a raiz lê o plano" 1 "$CASO_ERRO"
  gp_plano "$(gp_t T-001 src/a.ts)" '`grep -rq "Então" docs/outra docs/plan src`'
  gp_conf "grep -r sobre pasta que não contém o plano passa (docs/plan não é docs/plans)" 0 'plano ok'
  gp_plano "$(gp_t T-001 src/a.ts)" '`grep -rq "^Verificação" docs/plans`'
  gp_conf "grep -r sobre a pasta do plano com padrão com ^ passa" 0 'plano ok'
  gp_plano "$(gp_t T-001 src/a.ts)" '`grep "Então" docs/plans`'
  gp_conf "grep sem -r sobre pasta não lê o plano" 0 'plano ok'
  gp_plano "$(gp_t T-001 src/a.ts)" '`grep --include "*.md" -r "^Verificação" docs/plans`'
  gp_conf "grep -r com --include separado: o glob não vira o padrão" 0 'plano ok'
  gp_plano "$(gp_t T-001 src/a.ts - - 'grep -rq Então docs/plans')"
  gp_conf "grep -r sobre a pasta do plano: o verifica: da tarefa" 1 'T-001: verificação lê o próprio plano com padrão sem âncora: sempre casa'
  gp_plano "$(gp_t T-001 src/a.ts - - 'export P=docs/plans/caso.md; grep -q Então $P')"
  gp_conf "plano nomeado por export: o verifica: da tarefa" 1 'T-001: verificação lê o próprio plano com padrão sem âncora: sempre casa'
  gp_fim

  # Neste repositorio, o painel do plano dos juizes e o do AC-1504 (so onde o plano existe).
  if [ -f "$raiz/docs/plans/051226-7-os-juizes-do-prumo.md" ]; then
    saida=$(sh "$DIR"/verificar-plano.sh "$raiz/docs/plans/051226-7-os-juizes-do-prumo.md" 2>&1)
    if printf '%s\n' "$saida" | grep -qF -- 'painel: 2 juízes · coerência e execução (T-1501, T-1506, T-1508) · trava e segurança (T-1505, T-1508)'; then
      passou=$((passou + 1))
    else
      falhou=$((falhou + 1))
      falhas="${falhas}  painel do plano dos juízes: saiu $saida
"
    fi
  fi

  # Um dev em duas frentes passa (a fixture passa-dev-em-duas-frentes.md, ja no laço acima), e o campo
  # `compartilhados:` no bloco `plano` e aceito, sem reprovar (T-907, AC-941).
  d=$(mktemp -d)
  awk '{ print } /^devs: 2$/ { print "compartilhados: src/a.ts, src/b.ts" }' \
    "$DIR/fixtures/plano/passa-dev-em-duas-frentes.md" > "$d/compartilhados-aceito.md"
  conferir "$DIR"/verificar-plano.sh "$d/compartilhados-aceito.md" "" 0
  rm -r "$d"

  # `--dados <plano>` imprime o bloco do contrato, por tabulacao, com `aberto` e `dev <n>` por frente
  # de 1 a `devs`, e uma linha por tarefa; nao confere prompt. O plano e posto em `aprovado` (D1).
  d=$(mktemp -d)
  sed 's/^> status: rascunho$/> status: aprovado/' "$DIR/fixtures/plano/passa-dev-em-duas-frentes.md" \
    > "$d/dados-do-plano.md"
  esperado=$(printf 'devs\t2\naberto\tsim\ncompartilhados\t-\ndev\t1\tFulano\ndev\t2\tFulano\ntarefa\tT-001\tTarefa T-001\t1\t0\tAC-001\t-\tsrc/types/pedido.ts\tpendente\ntarefa\tT-002\tTarefa T-002\t2\t1\tAC-002\tT-001\tsrc/pedidos/criar.ts\tpendente\ntarefa\tT-003\tTarefa T-003\t2\t2\tAC-003\tT-001\tsrc/relatorio/relatorio.ts\tpendente')
  saida=$(sh "$DIR"/verificar-plano.sh --dados "$d/dados-do-plano.md" 2>&1)
  obtido=$?
  if [ "$obtido" -eq 0 ] && [ "$saida" = "$esperado" ]; then
    passou=$((passou + 1))
  else
    falhou=$((falhou + 1))
    falhas="${falhas}  dados-do-plano: --dados saiu $obtido, saida: $saida
"
  fi
  rm -r "$d"

  # Com estados misturados, a nona coluna da linha `tarefa` diz o estado de cada uma.
  d=$(mktemp -d)
  sed -e 's/^> status: rascunho$/> status: aprovado/' \
    -e 's/^\(### T-002 .*\)\[pendente\]$/\1[em-andamento]/' \
    -e 's/^\(### T-003 .*\)\[pendente\]$/\1[concluida]/' \
    "$DIR/fixtures/plano/passa-dev-em-duas-frentes.md" > "$d/estado-das-tarefas.md"
  esperado=$(printf 'devs\t2\naberto\tsim\ncompartilhados\t-\ndev\t1\tFulano\ndev\t2\tFulano\ntarefa\tT-001\tTarefa T-001\t1\t0\tAC-001\t-\tsrc/types/pedido.ts\tpendente\ntarefa\tT-002\tTarefa T-002\t2\t1\tAC-002\tT-001\tsrc/pedidos/criar.ts\tem-andamento\ntarefa\tT-003\tTarefa T-003\t2\t2\tAC-003\tT-001\tsrc/relatorio/relatorio.ts\tconcluida')
  saida=$(sh "$DIR"/verificar-plano.sh --dados "$d/estado-das-tarefas.md" 2>&1)
  obtido=$?
  if [ "$obtido" -eq 0 ] && [ "$saida" = "$esperado" ]; then
    passou=$((passou + 1))
  else
    falhou=$((falhou + 1))
    falhas="${falhas}  o --dados diz o estado de cada tarefa na última coluna: --dados saiu $obtido, saida: $saida
"
  fi

  # As oito primeiras colunas da linha `tarefa` seguem as de antes, com o mesmo plano de estados misturados.
  esperado=$(printf 'devs\t2\naberto\tsim\ncompartilhados\t-\ndev\t1\tFulano\ndev\t2\tFulano\ntarefa\tT-001\tTarefa T-001\t1\t0\tAC-001\t-\tsrc/types/pedido.ts\ntarefa\tT-002\tTarefa T-002\t2\t1\tAC-002\tT-001\tsrc/pedidos/criar.ts\ntarefa\tT-003\tTarefa T-003\t2\t2\tAC-003\tT-001\tsrc/relatorio/relatorio.ts')
  bruto=$(sh "$DIR"/verificar-plano.sh --dados "$d/estado-das-tarefas.md" 2>&1)
  obtido=$?
  saida=$(printf '%s\n' "$bruto" | cut -f1-8)
  if [ "$obtido" -eq 0 ] && [ "$saida" = "$esperado" ]; then
    passou=$((passou + 1))
  else
    falhou=$((falhou + 1))
    falhas="${falhas}  o --dados guarda as oito colunas de antes: --dados saiu $obtido, saida: $saida
"
  fi
  rm -r "$d"

  # A pasta do plano, irma de `<plano>.md`, nao vira plano (D19): o validador sem argumento so le o
  # `*.md` do primeiro nivel de spec/features. Um README e um prompt com bloco `plano` dentro (que
  # reprovaria se fosse lido) nao mudam a saida nem o codigo.
  d=$(mktemp -d)
  mkdir -p "$d/.git" "$d/spec/_fontes" "$d/spec/features"
  cp "$DIR/verificar-plano.sh" "$d/spec/_fontes/"
  cp "$DIR/fixtures/plano/passa-dev-em-duas-frentes.md" "$d/spec/features/pasta-do-plano-nao-e-plano.md"
  sem_pasta=$(sh "$d/spec/_fontes/verificar-plano.sh" 2>&1)
  mkdir -p "$d/spec/features/pasta-do-plano-nao-e-plano/frente-1"
  printf '# Plano\n' > "$d/spec/features/pasta-do-plano-nao-e-plano/README.md"
  cp "$DIR/fixtures/plano/reprova-dev-repetido.md" "$d/spec/features/pasta-do-plano-nao-e-plano/frente-1/prompt.md"
  com_pasta=$(sh "$d/spec/_fontes/verificar-plano.sh" 2>&1)
  obtido=$?
  if [ "$obtido" -eq 0 ] && [ "$com_pasta" = "$sem_pasta" ]; then
    passou=$((passou + 1))
  else
    falhou=$((falhou + 1))
    falhas="${falhas}  pasta-do-plano-nao-e-plano: saiu $obtido, com a pasta: $com_pasta
"
  fi
  rm -r "$d"

  # Os planos abertos juntos (T-910, D1 a D3 e D12). Cada caso monta em mktemp um projeto com a pasta
  # docs/plans/ e os planos que ele pede, gerados de fixtures/abertos/modelo.md: o status e as tarefas
  # (id, status, arquivo e frente) estao no proprio caso, que diz a regra que prova. O plano que o
  # caso confere vai pelo nome; `a` e `b` sao os planos, `c` o concluido.
  ABERTOS_MODELO="$DIR/fixtures/abertos/modelo.md"
  ab_tarefa() { # id status escreve [frente]
    printf '### %s — Tarefa %s [%s]\n- refs: AC-001\n- depende: -\n- escreve: %s\n- possui: -\n- le: -\n- contexto: -\n- prova: ok\n- verifica: sh teste.sh\n- executor: mecanico\n' "$1" "$1" "$2" "$3"
    [ -z "${4:-}" ] || printf -- '- frente: %s\n' "$4"
    printf '\n'
  }
  ab_novo() { ab_d=$(mktemp -d); mkdir -p "$ab_d/.git" "$ab_d/docs/plans"; }
  ab_plano() { # nome status cabecalho tarefas (status - tira a linha de status)
    ab_cab=$3
    case "$ab_cab" in *devs:*) ;; *) ab_cab=$(printf 'devs: 1\n%s' "$ab_cab") ;; esac
    CAB=$ab_cab TAR=$4 awk -v nome="$1" -v status="$2" '
      /^@CABECALHO@$/ { print ENVIRON["CAB"]; next }
      /^@TAREFAS@$/ { print ENVIRON["TAR"]; next }
      /^> status: @STATUS@$/ { if (status != "-") print "> status: " status; next }
      { gsub(/@NOME@/, nome); print }' "$ABERTOS_MODELO" > "$ab_d/docs/plans/$1.md"
  }
  # ab_conferir <caso> <plano> <codigo> <espera> [proibido]: cada linha de espera tem de sair.
  ab_conferir() {
    saida=$(sh "$DIR"/verificar-plano.sh "$ab_d/docs/plans/$2.md" 2>&1)
    obtido=$?
    # Os casos da conferencia conjunta (id, dono, `depois:`) montam dois planos em execucao, o que a regra
    # `um plano ativo por vez` recusa. Para eles provarem so a conjunta, a linha dessa regra sai da saida e,
    # sem outra FALHA, o codigo vira 0. Quem prova a regra liga `ab_cru=1` e ve a saida inteira.
    if [ -z "${ab_cru:-}" ] && printf '%s\n' "$saida" | grep -q 'tambem esta ativo'; then
      saida=$(printf '%s\n' "$saida" | grep -v 'tambem esta ativo')
      if ! printf '%s\n' "$saida" | grep -q '^FALHA  '; then
        obtido=0
        saida=$(printf '%s\n' "$saida" | grep -v '^plano vermelho: ')
      fi
    fi
    faltou=""
    if [ -n "$4" ]; then
      while IFS= read -r linha; do
        printf '%s\n' "$saida" | grep -qF -- "$linha" || faltou=$linha
      done <<EOF
$4
EOF
    fi
    if [ -n "${5:-}" ] && printf '%s\n' "$saida" | grep -qF -- "$5"; then faltou="(nao devia sair) $5"; fi
    if [ "$obtido" -eq "$3" ] && [ -z "$faltou" ]; then
      passou=$((passou + 1))
    else
      falhou=$((falhou + 1))
      falhas="${falhas}  $1/$2: esperava sair $3, saiu $obtido${faltou:+; faltou na saida: $faltou}
"
    fi
  }
  # ab_igual <caso> <esperado> <obtido>: compara texto inteiro (o --donos e o --ids).
  ab_igual() {
    if [ "$2" = "$3" ]; then
      passou=$((passou + 1))
    else
      falhou=$((falhou + 1))
      falhas="${falhas}  $1: esperava
$2
saiu
$3
"
    fi
  }
  ab_fim() { rm -r "$ab_d"; }

  # abertos-passa: dois planos abertos sem conflito (o proposto entra no conjunto) passam.
  ab_novo
  ab_plano a em-implementacao "" "$(ab_tarefa T-001 pendente src/a.ts)"
  ab_plano b proposto "" "$(ab_tarefa T-101 pendente src/b.ts)"
  ab_conferir abertos-passa a 0 "plano ok: a.md" "FALHA"
  ab_conferir abertos-passa b 0 "plano ok: b.md" "FALHA"
  ab_fim

  # concluido-fora e sem-status-fora: plano concluido, ou sem linha de status, nao entra no conjunto,
  # mesmo com tarefa pendente no mesmo arquivo; proposto-entra: o proposto entra, e dois propostos que
  # escrevem o mesmo arquivo reprovam, cada um citando o outro.
  ab_novo
  ab_plano a em-implementacao "" "$(ab_tarefa T-001 pendente src/x.ts)"
  ab_plano b em-implementacao "" "$(ab_tarefa T-101 pendente src/b.ts)"
  ab_plano c "concluído em 01/12/2026" "" "$(ab_tarefa T-201 pendente src/x.ts)"
  ab_conferir concluido-fora a 0 "plano ok: a.md" "FALHA"
  ab_plano c - "" "$(ab_tarefa T-201 pendente src/x.ts)"
  ab_conferir sem-status-fora a 0 "plano ok: a.md" "FALHA"
  ab_fim
  ab_novo
  ab_plano a proposto "" "$(ab_tarefa T-001 pendente src/x.ts)"
  ab_plano b proposto "" "$(ab_tarefa T-101 pendente src/x.ts)"
  ab_conferir proposto-entra a 1 "src/x.ts, que e do plano b (T-101, frente b)"
  ab_conferir proposto-entra b 1 "src/x.ts, que e do plano a (T-001, frente a)"
  ab_plano a em-implementacao "" "$(ab_tarefa T-001 pendente src/x.ts)"
  ab_conferir proposto-entra b 1 "src/x.ts, que e do plano a (T-001, frente a)"
  ab_conferir proposto-entra a 0 "plano ok: a.md" "FALHA"
  ab_fim

  # proposto-conflito-reprova: o proposto que colide com o em execucao, por id e por arquivo, reprova
  # sozinho e a mensagem manda declarar `depois:`; o em execucao sai igual. Com `depois: a`, passa.
  ab_novo
  ab_plano a em-implementacao "" "$(ab_tarefa T-001 pendente src/x.ts)"
  ab_plano p proposto "" "$(ab_tarefa T-001 pendente src/p.ts; ab_tarefa T-002 pendente src/x.ts)"
  ab_conferir proposto-conflito-reprova p 1 "T-001 tambem e do plano a (em execucao)
T-002 escreve src/x.ts, que e do plano a (T-001, frente a)
declare \`depois: a\`
plano vermelho: 2 falha(s) em p.md"
  ab_conferir proposto-conflito-reprova a 0 "plano ok: a.md" "FALHA"
  ab_plano p proposto "depois: a" "$(ab_tarefa T-001 pendente src/p.ts; ab_tarefa T-002 pendente src/x.ts)"
  ab_conferir proposto-depois-passa p 0 "plano ok: p.md" "FALHA"
  ab_fim

  # id-repetido-reprova: o mesmo id em dois em execucao reprova os dois, cada um citando o outro; e o
  # proposto que repete o id do em execucao reprova sozinho.
  ab_novo
  ab_plano a em-implementacao "" "$(ab_tarefa T-001 pendente src/a.ts)"
  ab_plano b em-implementacao "" "$(ab_tarefa T-001 pendente src/b.ts)"
  ab_conferir id-repetido-reprova a 1 "T-001 tambem e do plano b (em execucao)"
  ab_conferir id-repetido-reprova b 1 "T-001 tambem e do plano a (em execucao)"
  ab_plano b proposto "" "$(ab_tarefa T-001 pendente src/b.ts)"
  ab_conferir id-repetido-proposto-reprova b 1 "T-001 tambem e do plano a (em execucao)
depois: a"
  ab_conferir id-repetido-proposto-reprova a 0 "plano ok: a.md" "FALHA"
  ab_fim

  # id-repetido-concluido-aviso: o id repetido com plano concluido e aviso, e so com dois abertos;
  # o aviso nao muda o codigo, e com um aberto so a saida e a mesma de antes (um-aberto-igual).
  # Dois concluidos com o mesmo id passam, sem aviso (id-repetido-concluidos-passa).
  ab_novo
  ab_plano a em-implementacao "" "$(ab_tarefa T-001 pendente src/a.ts)"
  ab_plano b em-implementacao "" "$(ab_tarefa T-101 pendente src/b.ts)"
  ab_plano c "concluído em 01/12/2026" "" "$(ab_tarefa T-001 concluida src/c.ts)"
  ab_conferir id-repetido-concluido-aviso a 0 "plano ok: a.md
AVISO  a.md: ids repetidos com o plano concluido c: T-001"
  ab_conferir id-repetido-concluido-aviso b 0 "plano ok: b.md" "AVISO"
  ab_plano c1 "concluído em 01/12/2026" "" "$(ab_tarefa T-501 concluida src/c.ts)"
  ab_plano c2 "concluído em 01/12/2026" "" "$(ab_tarefa T-501 concluida src/c.ts)"
  rm "$ab_d/docs/plans/c.md"
  ab_conferir id-repetido-concluidos-passa a 0 "plano ok: a.md" "AVISO"
  ab_fim
  ab_novo
  ab_plano a em-implementacao "" "$(ab_tarefa T-001 pendente src/a.ts)"
  so_a=$(sh "$DIR"/verificar-plano.sh "$ab_d/docs/plans/a.md" 2>&1)
  ab_plano c "concluído em 01/12/2026" "" "$(ab_tarefa T-001 concluida src/c.ts)"
  com_c=$(sh "$DIR"/verificar-plano.sh "$ab_d/docs/plans/a.md" 2>&1)
  ab_igual um-aberto-igual "$so_a" "$com_c"
  ab_fim

  # dono-reprova: arquivo em dois em execucao reprova dizendo plano, tarefa e frente (com devs 2 a
  # frente e `<plano>.<n>`); dono-em-andamento-reprova: em-andamento tambem e dono; dono-concluida-passa:
  # a concluida solta o arquivo; dono-arquivo-vivo-livre: o arquivo de um plano nunca tem dono.
  ab_novo
  ab_plano a em-implementacao "" "$(ab_tarefa T-001 pendente src/x.ts)"
  ab_plano b em-implementacao "" "$(ab_tarefa T-101 pendente src/x.ts)"
  ab_conferir dono-reprova a 1 "FALHA  a.md: T-001 escreve src/x.ts, que e do plano b (T-101, frente b)"
  ab_conferir dono-reprova b 1 "FALHA  b.md: T-101 escreve src/x.ts, que e do plano a (T-001, frente a)"
  ab_plano b em-implementacao "devs: 2" "$(ab_tarefa T-101 pendente src/x.ts 1; ab_tarefa T-102 pendente src/y.ts 2)"
  ab_conferir dono-frente-reprova a 1 "src/x.ts, que e do plano b (T-101, frente b.1)"
  ab_plano b em-implementacao "" "$(ab_tarefa T-101 em-andamento src/x.ts)"
  ab_conferir dono-em-andamento-reprova a 1 "src/x.ts, que e do plano b (T-101, frente b)"
  ab_plano b em-implementacao "" "$(ab_tarefa T-101 concluida src/x.ts; ab_tarefa T-102 pendente src/b.ts)"
  ab_conferir dono-concluida-passa a 0 "plano ok: a.md" "FALHA"
  ab_conferir dono-concluida-passa b 0 "plano ok: b.md" "FALHA"
  ab_plano a em-implementacao "" "$(ab_tarefa T-001 pendente docs/plans/a.md,src/a.ts)"
  ab_plano b em-implementacao "" "$(ab_tarefa T-101 pendente docs/plans/a.md,src/b.ts)"
  ab_conferir dono-arquivo-vivo-livre a 0 "plano ok: a.md" "FALHA"
  ab_conferir dono-arquivo-vivo-livre b 0 "plano ok: b.md" "FALHA"
  ab_fim

  # compartilhado-passa: o arquivo em `compartilhados:` dos dois lados passa; so de um lado reprova.
  ab_novo
  ab_plano a em-implementacao "compartilhados: CHANGELOG.md" "$(ab_tarefa T-001 pendente CHANGELOG.md)"
  ab_plano b em-implementacao "compartilhados: CHANGELOG.md" "$(ab_tarefa T-101 pendente CHANGELOG.md)"
  ab_conferir compartilhado-passa a 0 "plano ok: a.md" "FALHA"
  ab_conferir compartilhado-passa b 0 "plano ok: b.md" "FALHA"
  ab_plano a em-implementacao "" "$(ab_tarefa T-001 pendente CHANGELOG.md)"
  ab_conferir compartilhado-um-lado-reprova a 1 "CHANGELOG.md, que e do plano b (T-101, frente b)"
  ab_conferir compartilhado-um-lado-reprova b 1 "CHANGELOG.md, que e do plano a (T-001, frente a)"
  ab_fim

  # depois-reprova: o plano que declara `depois: a` com `a` aberto espera (verde, enquanto nenhuma tarefa
  # dele comecou) e reprova se ja comecou (em-andamento ou concluida), dizendo o plano citado, `a` em
  # execucao ou proposto; o proposto com `depois:` passa; o citado concluido passa.
  ab_novo
  ab_plano a em-implementacao "" "$(ab_tarefa T-001 pendente src/a.ts)"
  ab_plano b em-implementacao "depois: a" "$(ab_tarefa T-101 em-andamento src/b.ts)"
  ab_conferir depois-reprova b 1 "FALHA  b.md: depois: a esta aberto (em execucao) e este plano ja comecou"
  ab_conferir depois-reprova a 0 "plano ok: a.md" "FALHA"
  ab_plano b em-implementacao "depois: a" "$(ab_tarefa T-101 concluida src/b.ts; ab_tarefa T-102 pendente src/c.ts)"
  ab_conferir depois-reprova b 1 "depois: a esta aberto (em execucao) e este plano ja comecou"
  ab_plano b em-implementacao "depois: a" "$(ab_tarefa T-101 pendente src/b.ts)"
  ab_conferir depois-espera-passa b 0 "plano ok: b.md" "FALHA"
  ab_conferir depois-espera-passa a 0 "plano ok: a.md" "FALHA"
  ab_plano a proposto "" "$(ab_tarefa T-001 pendente src/a.ts)"
  ab_plano b em-implementacao "depois: a" "$(ab_tarefa T-101 em-andamento src/b.ts)"
  ab_conferir depois-reprova b 1 "depois: a esta aberto (proposto) e este plano ja comecou"
  ab_plano b proposto "depois: a" "$(ab_tarefa T-101 pendente src/b.ts)"
  ab_conferir depois-proposto-passa b 0 "plano ok: b.md" "FALHA"
  ab_plano a em-implementacao "" "$(ab_tarefa T-001 pendente src/a.ts)"
  ab_plano b em-implementacao "depois: c" "$(ab_tarefa T-101 em-andamento src/b.ts)"
  ab_plano c "concluído em 01/12/2026" "" "$(ab_tarefa T-201 concluida src/c.ts)"
  ab_conferir depois-concluido-passa b 0 "plano ok: b.md" "FALHA"
  ab_fim

  # um-ativo-por-pasta: um plano ativo por vez. Ativo e `aprovado` ou `em-implementacao`; dois ativos na mesma
  # pasta, em qualquer combinacao, reprovam, cada um nomeando o outro e mandando fechar ou arquivar. O outro
  # `concluido`, `arquivado`, `pendente` ou `proposto`, ou nenhum outro, nao conta e passa. Estes casos usam
  # `ab_cru=1` para ver a saida inteira; os demais isolam a conferencia conjunta (ver o `ab_conferir`).
  ab_cru=1
  ab_novo
  for dupla in "aprovado aprovado" "aprovado em-implementacao" "em-implementacao aprovado" "em-implementacao em-implementacao"; do
    set -- $dupla
    ab_plano a "$1" "" "$(ab_tarefa T-001 pendente src/a.ts)"
    ab_plano b "$2" "" "$(ab_tarefa T-101 pendente src/b.ts)"
    ab_conferir "dois-ativos-$1-$2" a 1 "FALHA  a.md: o plano b.md tambem esta ativo ($2) na mesma pasta; feche (concluido) ou arquive (arquivado)"
    ab_conferir "dois-ativos-$1-$2" b 1 "FALHA  b.md: o plano a.md tambem esta ativo ($1) na mesma pasta; feche (concluido) ou arquive (arquivado)"
  done
  for ativo in aprovado em-implementacao; do
    ab_plano a "$ativo" "" "$(ab_tarefa T-001 pendente src/a.ts)"
    ab_plano b "concluído em 01/12/2026" "" "$(ab_tarefa T-101 concluida src/b.ts)"
    ab_conferir "$ativo-e-concluido" a 0 "plano ok: a.md" "FALHA"
    ab_plano b arquivado "" "$(ab_tarefa T-101 pendente src/b.ts)"
    ab_conferir "$ativo-e-arquivado" a 0 "plano ok: a.md" "FALHA"
    ab_plano b pendente "" "$(ab_tarefa T-101 pendente src/b.ts)"
    ab_conferir "$ativo-e-pendente" a 0 "plano ok: a.md" "FALHA"
    ab_plano b proposto "" "$(ab_tarefa T-101 pendente src/b.ts)"
    ab_conferir "$ativo-e-proposto" a 0 "plano ok: a.md" "FALHA"
    ab_plano b - "" "$(ab_tarefa T-101 pendente src/b.ts)"
    ab_conferir "$ativo-e-sem-status" a 0 "plano ok: a.md" "FALHA"
    rm "$ab_d/docs/plans/b.md"
    ab_conferir "$ativo-sozinho" a 0 "plano ok: a.md" "FALHA"
  done
  ab_fim
  ab_cru=
  # depois-no-cabecalho-nao-conta: a prosa `> ... depois: <plano>` no cabecalho nao tira o conflito: so o
  # campo `depois:` do bloco `plano` conta, e os dois reprovam como no conflito sem ordem.
  ab_novo
  ab_plano a em-implementacao "" "$(ab_tarefa T-001 pendente src/x.ts)"
  ab_plano b em-implementacao "" "$(ab_tarefa T-101 pendente src/x.ts)"
  sed 's/^> status: em-implementacao$/> status: em-implementacao · depois: a (a ordem do dono, em prosa)/' "$ab_d/docs/plans/b.md" > "$ab_d/b.novo" && mv "$ab_d/b.novo" "$ab_d/docs/plans/b.md"
  ab_conferir depois-no-cabecalho-nao-conta b 1 "FALHA  b.md: T-101 escreve src/x.ts, que e do plano a" "AVISO"
  ab_conferir depois-no-cabecalho-nao-conta a 1 "FALHA  a.md: T-001 escreve src/x.ts, que e do plano b" "AVISO"
  ab_fim

  # conflito-sem-depois-reprova: dois aprovados no mesmo arquivo, sem ordem, reprovam os dois (FALHA, nunca
  # AVISO), e a mensagem manda declarar `depois:` nos dois lados; os dois saem do --donos, e a causa vai
  # ao stderr com os dois planos e o arquivo. O plano de um terceiro, sem conflito, segue no --donos.
  ab_novo
  ab_plano a em-implementacao "" "$(ab_tarefa T-001 pendente src/x.ts)"
  ab_plano b em-implementacao "" "$(ab_tarefa T-101 pendente src/x.ts)"
  ab_plano d em-implementacao "" "$(ab_tarefa T-301 pendente src/d.ts)"
  ab_conferir conflito-sem-depois-reprova a 1 "FALHA  a.md: T-001 escreve src/x.ts, que e do plano b (T-101, frente b) (declare \`depois: b\` neste plano, ou \`depois: a\` no outro, ou mude o arquivo)" "AVISO"
  ab_conferir conflito-sem-depois-reprova b 1 "FALHA  b.md: T-101 escreve src/x.ts, que e do plano a (T-001, frente a) (declare \`depois: a\` neste plano, ou \`depois: b\` no outro, ou mude o arquivo)" "AVISO"
  ab_conferir conflito-sem-depois-reprova d 0 "plano ok: d.md" "FALHA"
  ab_igual conflito-sem-depois-donos "$(printf 'src/d.ts\td\tT-301\td')" "$(sh "$DIR"/verificar-plano.sh --donos "$ab_d/docs/plans" 2>/dev/null)"
  causa=$(sh "$DIR"/verificar-plano.sh --donos "$ab_d/docs/plans" 2>&1 >/dev/null)
  case "$causa" in
    *"plano a reprova"*"src/x.ts"*"plano b"*"plano b reprova"*"src/x.ts"*"plano a"*) passou=$((passou + 1)) ;;
    *) falhou=$((falhou + 1)); falhas="${falhas}  conflito-sem-depois-causa: o stderr do --donos nao diz os dois planos e o arquivo: $causa
" ;;
  esac
  ab_fim

  # byte-estranho-donos: um byte fora do UTF-8 (Latin-1) no nome de um arquivo nao derruba o --donos: as
  # tarefas seguintes do mesmo plano seguem na lista, sob LC_ALL=C.UTF-8. O byte vai por printf.
  ab_novo
  ab_plano a em-implementacao "" "$(ab_tarefa T-001 pendente "src/caf$(printf '\351').txt, src/b.txt")
$(ab_tarefa T-101 pendente src/c.txt)"
  ab_igual byte-estranho-donos "$(printf 'src/caf\351.txt\ta\tT-001\ta\nsrc/b.txt\ta\tT-001\ta\nsrc/c.txt\ta\tT-101\ta')" "$(LC_ALL=C.UTF-8 sh "$DIR"/verificar-plano.sh --donos "$ab_d/docs/plans" 2>/dev/null)"
  ab_fim

  # conflito-com-depois-passa: o mesmo conflito com `depois:` num lado: os dois saem 0. O que espera (todas
  # as tarefas pendentes) fica fora do --donos, e o citado fica dentro. Com tarefa comecada no que declara,
  # reprova pelo depois, e so por ele.
  ab_novo
  ab_plano a em-implementacao "" "$(ab_tarefa T-001 pendente src/x.ts)"
  ab_plano b em-implementacao "depois: a" "$(ab_tarefa T-101 pendente src/x.ts)"
  ab_conferir conflito-com-depois-passa a 0 "plano ok: a.md" "FALHA"
  ab_conferir conflito-com-depois-passa b 0 "plano ok: b.md" "FALHA"
  ab_igual conflito-com-depois-donos "$(printf 'src/x.ts\ta\tT-001\ta')" "$(sh "$DIR"/verificar-plano.sh --donos "$ab_d/docs/plans" 2>&1)"
  ab_plano b em-implementacao "depois: a" "$(ab_tarefa T-101 em-andamento src/x.ts)"
  ab_conferir conflito-com-depois-comecou b 1 "depois: a esta aberto (em execucao) e este plano ja comecou" "que e do plano"
  ab_conferir conflito-com-depois-comecou a 0 "plano ok: a.md" "FALHA"
  ab_igual conflito-com-depois-comecou-donos "$(printf 'src/x.ts\ta\tT-001\ta')" "$(sh "$DIR"/verificar-plano.sh --donos "$ab_d/docs/plans" 2>/dev/null)"
  ab_fim
  # A ordem vale por cadeia: c espera b, que espera a; c e a escrevem o mesmo arquivo e passam.
  ab_novo
  ab_plano a em-implementacao "" "$(ab_tarefa T-001 pendente src/x.ts)"
  ab_plano b em-implementacao "depois: a" "$(ab_tarefa T-101 pendente src/b.ts)"
  ab_plano c em-implementacao "depois: b" "$(ab_tarefa T-201 pendente src/x.ts)"
  ab_conferir depois-cadeia-passa c 0 "plano ok: c.md" "FALHA"
  ab_conferir depois-cadeia-passa a 0 "plano ok: a.md" "FALHA"
  ab_fim

  # depois-ciclo-reprova: `a depois: b` e `b depois: a` reprovam os dois, dizendo o ciclo; um plano que
  # cita a si mesmo tambem; os dois saem do --donos.
  ab_novo
  ab_plano a em-implementacao "depois: b" "$(ab_tarefa T-001 pendente src/a.ts)"
  ab_plano b em-implementacao "depois: a" "$(ab_tarefa T-101 pendente src/b.ts)"
  ab_conferir depois-ciclo-reprova a 1 "FALHA  a.md: depois em ciclo: a -> b -> a"
  ab_conferir depois-ciclo-reprova b 1 "FALHA  b.md: depois em ciclo: b -> a -> b"
  ab_igual depois-ciclo-donos "" "$(sh "$DIR"/verificar-plano.sh --donos "$ab_d/docs/plans" 2>/dev/null)"
  ab_fim
  ab_novo
  ab_plano a em-implementacao "depois: a" "$(ab_tarefa T-001 pendente src/a.ts)"
  ab_conferir depois-ciclo-si-reprova a 1 "FALHA  a.md: depois em ciclo: a -> a"
  ab_fim

  # pronta-nao-barra: `pronta` e proposto, so `em-implementacao` esta em execucao: nada reprova e o
  # --donos nao lista a pronta (AC-927). plano-invalido-donos: o plano que o validador reprova nao
  # entra no --donos nem no conjunto (AC-930), mesmo escrevendo o arquivo de outro.
  ab_novo
  ab_plano a em-implementacao "" "$(ab_tarefa T-001 pendente src/a.ts)"
  ab_plano b pronta "" "$(ab_tarefa T-101 pendente src/b.ts)"
  ab_conferir pronta-nao-barra a 0 "plano ok: a.md" "FALHA"
  ab_conferir pronta-nao-barra b 0 "plano ok: b.md" "FALHA"
  ab_igual pronta-nao-barra "$(printf 'src/a.ts\ta\tT-001\ta')" "$(sh "$DIR"/verificar-plano.sh --donos "$ab_d/docs/plans")"
  ab_fim
  ab_novo
  ab_plano a em-implementacao "" "$(ab_tarefa T-001 pendente src/a.ts)"
  ab_plano b em-implementacao "campo_inventado: x" "$(ab_tarefa T-101 pendente src/a.ts)"
  ab_conferir plano-invalido-donos b 1 "campo de cabecalho desconhecido: campo_inventado"
  ab_conferir plano-invalido-donos a 0 "plano ok: a.md" "FALHA"
  ab_igual plano-invalido-donos "$(printf 'src/a.ts\ta\tT-001\ta')" "$(sh "$DIR"/verificar-plano.sh --donos "$ab_d/docs/plans")"
  ab_fim

  # donos-reprova-sozinho-avisa: o plano em execucao que o validador reprova sai do --donos e a causa vai ao
  # stderr (AC-1611), e o stdout segue o de hoje. O plano proposto que reprova nao ganha linha no stderr.
  ab_novo
  ab_plano a em-implementacao "" "$(ab_tarefa T-001 pendente src/a.ts)"
  ab_plano b em-implementacao "campo_inventado: x" "$(ab_tarefa T-101 pendente src/b.ts)"
  ab_plano c proposto "campo_inventado: x" "$(ab_tarefa T-201 pendente src/c.ts)"
  ab_conferir donos-reprova-sozinho-avisa b 1 "campo de cabecalho desconhecido: campo_inventado"
  ab_igual donos-reprova-sozinho-avisa "fora do --donos: o plano b reprova sozinho; rode o verificar-plano.sh nele para ver a causa" "$(sh "$DIR"/verificar-plano.sh --donos "$ab_d/docs/plans" 2>&1 >/dev/null)"
  ab_igual donos-reprova-sozinho-avisa "$(printf 'src/a.ts\ta\tT-001\ta')" "$(sh "$DIR"/verificar-plano.sh --donos "$ab_d/docs/plans" 2>/dev/null)"
  ab_fim

  # ab_tarefa_dep <id> <status> <escreve> <frente> <depende>: a tarefa de ab_tarefa, com `depende:` dado.
  ab_tarefa_dep() {
    printf '### %s — Tarefa %s [%s]\n- refs: AC-001\n- depende: %s\n- escreve: %s\n- possui: -\n- le: -\n- contexto: -\n- prova: ok\n- verifica: sh teste.sh\n- executor: mecanico\n- frente: %s\n\n' "$1" "$1" "$2" "$5" "$3" "$4"
  }
  # repartido-com-erro-segue-dono (AC-3700, D1): o plano repartido com erro, unico em execucao, segue dono. Os donos
  # sao os do plano sem o erro, com a quinta coluna `erro`, e a causa vai ao stderr: reprova sozinho (depende de
  # tarefa que nao existe), e reprova na conferencia conjunta (depois: de um plano proposto que ja comecou).
  ab_novo
  ab_plano a em-implementacao "devs: 2" "$(ab_tarefa_dep T-001 pendente src/a.ts 1 T-999; ab_tarefa T-101 pendente src/b.ts 2)"
  ab_igual repartido-com-erro-segue-dono "$(printf 'src/a.ts\ta\tT-001\ta.1\terro\nsrc/b.ts\ta\tT-101\ta.2\terro')" "$(sh "$DIR"/verificar-plano.sh --donos "$ab_d/docs/plans" 2>/dev/null)"
  ab_igual repartido-com-erro-segue-dono "com erro, e segue dono: o plano a reprova sozinho; rode o verificar-plano.sh nele para ver a causa" "$(sh "$DIR"/verificar-plano.sh --donos "$ab_d/docs/plans" 2>&1 >/dev/null)"
  ab_fim
  ab_novo
  ab_plano a em-implementacao "devs: 2
depois: b" "$(ab_tarefa T-001 em-andamento src/a.ts 1; ab_tarefa T-101 pendente src/b.ts 2)"
  ab_plano b proposto "" "$(ab_tarefa T-201 pendente src/c.ts)"
  ab_igual repartido-com-erro-segue-dono "$(printf 'src/a.ts\ta\tT-001\ta.1\terro\nsrc/b.ts\ta\tT-101\ta.2\terro')" "$(sh "$DIR"/verificar-plano.sh --donos "$ab_d/docs/plans" 2>/dev/null)"
  ab_igual repartido-com-erro-segue-dono "com erro, e segue dono: o plano a reprova na conferencia conjunta: depois: b esta aberto (proposto) e este plano ja comecou: so comeca depois que b concluir" "$(sh "$DIR"/verificar-plano.sh --donos "$ab_d/docs/plans" 2>&1 >/dev/null)"
  ab_fim
  # repartido-com-outro-em-execucao-fora (AC-3700): com outro plano em execucao na pasta, o repartido com erro fica fora.
  ab_novo
  ab_plano a em-implementacao "devs: 2" "$(ab_tarefa_dep T-001 pendente src/a.ts 1 T-999; ab_tarefa T-101 pendente src/b.ts 2)"
  ab_plano b em-implementacao "" "$(ab_tarefa T-201 pendente src/c.ts)"
  ab_igual repartido-com-outro-em-execucao-fora "src/c.ts	b	T-201	b" "$(sh "$DIR"/verificar-plano.sh --donos "$ab_d/docs/plans" 2>/dev/null)"
  ab_igual repartido-com-outro-em-execucao-fora "fora do --donos: o plano a reprova sozinho; rode o verificar-plano.sh nele para ver a causa" "$(sh "$DIR"/verificar-plano.sh --donos "$ab_d/docs/plans" 2>&1 >/dev/null)"
  ab_fim
  # repartido-com-ciclo-fora (AC-3700): o repartido com ciclo entre as tarefas fica fora, mesmo sozinho em execucao.
  ab_novo
  ab_plano a em-implementacao "devs: 2" "$(ab_tarefa_dep T-001 pendente src/a.ts 1 T-101; ab_tarefa_dep T-101 pendente src/b.ts 2 T-001)"
  ab_igual repartido-com-ciclo-fora "" "$(sh "$DIR"/verificar-plano.sh --donos "$ab_d/docs/plans" 2>/dev/null)"
  ab_igual repartido-com-ciclo-fora "fora do --donos: o plano a reprova sozinho; rode o verificar-plano.sh nele para ver a causa" "$(sh "$DIR"/verificar-plano.sh --donos "$ab_d/docs/plans" 2>&1 >/dev/null)"
  ab_fim
  # devs-1-com-erro-fora-sozinho (D1): o plano de um dev so, com erro e unico em execucao, fica fora do --donos.
  ab_novo
  ab_plano a em-implementacao "" "$(ab_tarefa_dep T-001 pendente src/a.ts 1 T-999)"
  ab_igual devs-1-com-erro-fora-sozinho "" "$(sh "$DIR"/verificar-plano.sh --donos "$ab_d/docs/plans" 2>/dev/null)"
  ab_igual devs-1-com-erro-fora-sozinho "fora do --donos: o plano a reprova sozinho; rode o verificar-plano.sh nele para ver a causa" "$(sh "$DIR"/verificar-plano.sh --donos "$ab_d/docs/plans" 2>&1 >/dev/null)"
  ab_fim
  # repartido-tarefa-sem-frente (AC-3700): a tarefa sem frente de um plano repartido nao sai na lista; o plano segue dono.
  ab_novo
  ab_plano a em-implementacao "devs: 2" "$(ab_tarefa T-001 pendente src/a.ts 1; ab_tarefa T-101 pendente src/b.ts)"
  ab_igual repartido-tarefa-sem-frente "$(printf 'src/a.ts\ta\tT-001\ta.1\terro')" "$(sh "$DIR"/verificar-plano.sh --donos "$ab_d/docs/plans" 2>/dev/null)"
  ab_fim
  # situacao-diz-uma-palavra (D1, C1): o --situacao sai com uma palavra por plano; uso errado sai 2.
  ab_novo
  ab_plano p1 proposto "" "$(ab_tarefa T-001 pendente src/p1.ts)"
  ab_plano p2 aprovado "" "$(ab_tarefa T-101 pendente src/p2.ts)"
  ab_plano p3 concluido "" "$(ab_tarefa T-201 concluida src/p3.ts)"
  ab_plano p4 arquivado "" "$(ab_tarefa T-301 pendente src/p4.ts)"
  ab_plano p5 - "" "$(ab_tarefa T-401 pendente src/p5.ts)"
  ab_plano p6 aprovado "" ""
  printf '# Feature: p7\n\n> status: aprovado\n' > "$ab_d/docs/plans/p7.md"
  printf '# Feature: p8\n\n> status: concluido\n' > "$ab_d/docs/plans/p8.md"
  ab_igual situacao-diz-uma-palavra proposto "$(sh "$DIR"/verificar-plano.sh --situacao "$ab_d/docs/plans/p1.md")"
  ab_igual situacao-diz-uma-palavra execucao "$(sh "$DIR"/verificar-plano.sh --situacao "$ab_d/docs/plans/p2.md")"
  ab_igual situacao-diz-uma-palavra concluido "$(sh "$DIR"/verificar-plano.sh --situacao "$ab_d/docs/plans/p3.md")"
  ab_igual situacao-diz-uma-palavra fora "$(sh "$DIR"/verificar-plano.sh --situacao "$ab_d/docs/plans/p4.md")"
  ab_igual situacao-diz-uma-palavra sem "$(sh "$DIR"/verificar-plano.sh --situacao "$ab_d/docs/plans/p5.md")"
  ab_igual situacao-diz-uma-palavra execucao "$(sh "$DIR"/verificar-plano.sh --situacao "$ab_d/docs/plans/p6.md")"
  ab_igual situacao-diz-uma-palavra execucao "$(sh "$DIR"/verificar-plano.sh --situacao "$ab_d/docs/plans/p7.md")"
  ab_igual situacao-diz-uma-palavra concluido "$(sh "$DIR"/verificar-plano.sh --situacao "$ab_d/docs/plans/p8.md")"
  ab_igual situacao-diz-uma-palavra 2 "$(sh "$DIR"/verificar-plano.sh --situacao >/dev/null 2>&1; echo $?)"
  ab_fim
  # situacao-so-de-palavra-conhecida (D1): cada palavra, com bloco de tarefa aberta e sem bloco, sai a familia dela.
  # A palavra que o prumo nao conhece sai sem; uma pasta nova por palavra, e a falha diz qual foi.
  for par in 'aprovadp|sem' 'aprovado-ontem|sem' 'em execução|sem' 'arquivada|fora' 'absorvido|fora' \
    'substituído|fora' 'pendente|fora' 'rascunho|fora' 'implementado|concluido'; do
    p=${par%|*}
    esp=${par##*|}
    ab_novo
    ab_plano a "$p" "" "$(ab_tarefa T-001 pendente src/a.ts)"
    printf '# Feature: b\n\n> status: %s\n' "$p" > "$ab_d/docs/plans/b.md"
    ab_igual "situacao-so-de-palavra-conhecida com bloco [$p]" "$esp" "$(sh "$DIR"/verificar-plano.sh --situacao "$ab_d/docs/plans/a.md")"
    ab_igual "situacao-so-de-palavra-conhecida sem bloco [$p]" "$esp" "$(sh "$DIR"/verificar-plano.sh --situacao "$ab_d/docs/plans/b.md")"
    ab_fim
  done
  # prumo-raiz-vale (C1): o plano copiado para uma pasta fora do projeto, com PRUMO_RAIZ, sai igual ao do lugar. O
  # arquivo `src/a.ts` traz a marca de gerado: a raiz e que o acha; sem ela o plano nao reprova.
  ab_novo
  mkdir -p "$ab_d/src"
  printf '<!-- Gerado por x a partir de src/fonte.ts -->\nconteudo\n' > "$ab_d/src/a.ts"
  ab_plano a em-implementacao "" "$(ab_tarefa T-001 pendente src/a.ts)"
  ab_pr_fora=$(mktemp -d "${TMPDIR:-/tmp}/prumo-pr.XXXXXX")
  mkdir -p "$ab_pr_fora/docs/plans"
  cp "$ab_d/docs/plans/a.md" "$ab_pr_fora/docs/plans/a.md"
  ab_igual prumo-raiz-vale "1" "$(sh "$DIR"/verificar-plano.sh "$ab_d/docs/plans/a.md" >/dev/null 2>&1; echo $?)"
  ab_igual prumo-raiz-vale "$(sh "$DIR"/verificar-plano.sh "$ab_d/docs/plans/a.md" 2>&1)" "$(PRUMO_RAIZ="$ab_d" sh "$DIR"/verificar-plano.sh "$ab_pr_fora/docs/plans/a.md" 2>&1)"
  rm -r "$ab_pr_fora"
  ab_fim
  # donos-imprime e ids-imprime: o contrato do --donos (`<arquivo> <plano> <T-NNN> <frente>`, so tarefa
  # pendente ou em-andamento de plano em execucao, `compartilhado` no lugar do plano) e do --ids.
  ab_novo
  ab_plano a em-implementacao "devs: 2
compartilhados: CHANGELOG.md" "$(ab_tarefa T-001 pendente src/a.ts 0; ab_tarefa T-002 em-andamento src/f1.ts 1; ab_tarefa T-003 pendente CHANGELOG.md 2; ab_tarefa T-004 concluida src/feito.ts 1)"
  ab_plano b em-implementacao "compartilhados: CHANGELOG.md" "$(ab_tarefa T-101 pendente src/b.ts; ab_tarefa T-102 pendente CHANGELOG.md)"
  ab_plano p proposto "" "$(ab_tarefa T-201 pendente src/p.ts)"
  ab_igual donos-imprime "$(printf 'src/a.ts\ta\tT-001\ta.0\nsrc/f1.ts\ta\tT-002\ta.1\nCHANGELOG.md\tcompartilhado\tT-003\ta.2\nsrc/b.ts\tb\tT-101\tb\nCHANGELOG.md\tcompartilhado\tT-102\tb')" "$(sh "$DIR"/verificar-plano.sh --donos "$ab_d/docs/plans/a.md")"
  ab_igual ids-imprime "maior id em uso: T-201; o plano novo começa em T-300" "$(sh "$DIR"/verificar-plano.sh --ids "$ab_d/docs/plans")"
  ab_fim

  # Os comunicados do `## Comunicados` (T-911, D5, AC-905, AC-921, AC-944). Cada fixture de
  # fixtures/comunicados/ roda isolada. O `plano vermelho` com a contagem prova que so a regra do nome
  # disparou: uma falha a mais seria outra regra, e o caso passa a dizer o que nao prova.
  cm_caso() { # <fixture> <codigo> <proibido, ou vazio> <espera...>
    cm_nome=$1; cm_cod=$2; cm_proib=$3; shift 3
    conferir "$DIR"/verificar-plano.sh "$(isolar "$DIR/fixtures/comunicados/$cm_nome.md")" "$(printf '%s\n' "$@")" "$cm_cod" "$cm_proib"
  }
  # O formato certo (entrada, mesmo caso e fechado com @<sha>, cada uma na subsecao da sua frente) passa.
  cm_caso comunicado-certo 0 "FALHA" "plano ok: comunicado-certo.md"
  # O formato antigo, `## Comunicados para a outra frente`, passa sem conferencia.
  cm_caso formato-antigo 0 "FALHA" "plano ok: formato-antigo.md"
  # Uma regra por fixture:
  cm_caso comunicado-formato 1 "" "comunicado fora do formato" "plano vermelho: 1 falha(s) em comunicado-formato.md"
  cm_caso comunicado-id-repetido 1 "" "id repetido: C-051226-1432-comunicado-id-repetido.1" "plano vermelho: 1 falha(s) em comunicado-id-repetido.md"
  cm_caso comunicado-destino 1 "" "destino comunicado-destino.9 nao e frente aberta" "plano vermelho: 1 falha(s) em comunicado-destino.md"
  cm_caso comunicado-mesmo-caso 1 "" "mesmo caso cita id inexistente: C-051226-0900-comunicado-mesmo-caso.1" "plano vermelho: 1 falha(s) em comunicado-mesmo-caso.md"
  cm_caso comunicado-fechado 1 "" "fechado cita id inexistente: C-051226-0900-comunicado-fechado.1" "plano vermelho: 1 falha(s) em comunicado-fechado.md"
  cm_caso comunicado-subsecao 1 "" "entrada da frente comunicado-subsecao.1 sob ### Frente 2: C-051226-1432-comunicado-subsecao.1" "plano vermelho: 1 falha(s) em comunicado-subsecao.md"
  # A entrada, o mesmo caso e o fechado sem @<sha> depois do `:**` reprovam, cada um na sua forma.
  cm_caso comunicado-sem-commit-reprova 1 "" "entrada sem @<sha curto> depois do :**: C-051226-1432-comunicado-sem-commit-reprova.1" "mesmo caso sem @<sha curto> depois do :**: C-051226-1432-comunicado-sem-commit-reprova.1" "fechado sem @<sha curto> depois do :**: C-051226-1432-comunicado-sem-commit-reprova.1" "plano vermelho: 3 falha(s) em comunicado-sem-commit-reprova.md"

  # O comunicado de montagem (T-1600, AC-1600 e AC-1601). O validador roda copiado para uma arvore
  # temporaria: o catalogo se acha pela posicao do script, e o --montagem le a raiz onde ele esta.
  mt_d=$(mktemp -d)
  mt_projeto="$mt_d/projeto/spec/_fontes"; mt_kit="$mt_d/kit/pecas/scripts"; mt_sem="$mt_d/sem/spec/_fontes"
  mkdir -p "$mt_projeto" "$mt_kit" "$mt_sem" "$mt_d/kit/pecas/spec/templates" "$mt_d/kit/.git" \
    "$mt_d/projeto/docs/plans" "$mt_d/projeto/spec/features"
  for mt_p in "$mt_projeto" "$mt_kit" "$mt_sem"; do cp "$DIR/verificar-plano.sh" "$mt_p/"; done
  cp "$DIR/fixtures/montagem/catalogo.md" "$mt_projeto/erros-de-montagem.md"
  cp "$DIR/fixtures/montagem/catalogo.md" "$mt_d/kit/pecas/spec/templates/erros-de-montagem.md"

  # montagem-classe-do-catalogo-passa: classe do catalogo, `nova` e comunicado sem o prefixo, com o
  # catalogo ao lado do validador (projeto) e em ../spec/templates/ (kit).
  mt_f=$(isolar "$DIR/fixtures/montagem/montagem-classe-do-catalogo-passa.md")
  for mt_p in "$mt_projeto" "$mt_kit"; do
    conferir "$mt_p/verificar-plano.sh" "$mt_f" "plano ok: montagem-classe-do-catalogo-passa.md" 0 "sem catalogo de erros de montagem"
  done
  # montagem-classe-desconhecida-reprova: nos dois lugares do catalogo.
  mt_f=$(isolar "$DIR/fixtures/montagem/montagem-classe-desconhecida-reprova.md")
  for mt_p in "$mt_projeto" "$mt_kit"; do
    conferir "$mt_p/verificar-plano.sh" "$mt_f" "classe de montagem fora do catalogo: classe-inventada
plano vermelho: 1 falha(s) em montagem-classe-desconhecida-reprova.md" 1
  done
  # montagem-sem-catalogo-avisa: o mesmo plano, sem catalogo, passa com AVISO.
  conferir "$mt_sem/verificar-plano.sh" "$mt_f" "AVISO  montagem-classe-desconhecida-reprova.md: sem catalogo de erros de montagem" 0 "FALHA"

  # --montagem: dois planos e uma feature com caso, e um plano com comunicado sem o prefixo.
  mt_v="$mt_projeto/verificar-plano.sh"
  cp "$DIR/fixtures/montagem/301026-mais-antigo.md" "$DIR/fixtures/montagem/051226-mais-novo.md" \
    "$DIR/fixtures/comunicados/comunicado-certo.md" "$mt_d/projeto/docs/plans/"
  cp "$DIR/fixtures/montagem/fatura.md" "$mt_d/projeto/spec/features/"
  mt_saida=$(sh "$mt_v" --montagem 2>&1); mt_rc=$?
  ab_igual montagem-conta-por-plano-e-classe "0
montagem 301026-mais-antigo 3 escreve-sem-depois=2 nova=1
montagem 051226-mais-novo 2 ciclo-de-depois=1 nova=1
montagem fatura 1 escreve-sem-depois=1
classe ciclo-de-depois 1
classe escreve-sem-depois 3
classe nova 2
para o kit:
  C-301026-0902-301026-mais-antigo MONTAGEM nova: o verifica depende de rede." "$mt_rc
$mt_saida"
  ab_igual montagem-nova-aberta-vai-ao-kit "  C-301026-0902-301026-mais-antigo MONTAGEM nova: o verifica depende de rede." \
    "$(printf '%s\n' "$mt_saida" | sed -n '/^para o kit:$/,$p' | sed 1d)"
  # montagem-nova-fechada-sai: a fechada (o `fechado:` esta noutro plano) nao sai; fechada a ultima, o
  # bloco some e a contagem fica.
  ab_igual montagem-nova-fechada-sai "0" "$(printf '%s\n' "$mt_saida" | grep -c 'C-051226-1000-')"
  printf -- '- **fechado: C-301026-0902-301026-mais-antigo · 07/12/2026:** @1a2b3c4 virou classe.\n' >> "$mt_d/projeto/spec/features/fatura.md"
  mt_saida=$(sh "$mt_v" --montagem 2>&1)
  ab_igual montagem-nova-fechada-sai "0 classe nova 2" \
    "$(printf '%s\n' "$mt_saida" | grep -c '^para o kit:') $(printf '%s\n' "$mt_saida" | grep '^classe nova ')"
  # Argumento desconhecido sai 2.
  sh "$mt_v" --montagem --nao-existe > /dev/null 2>&1
  ab_igual montagem-argumento-desconhecido 2 "$?"

  # montagem-ordem-cronologica: a data do nome, e nao o nome (301026 antes de 051226), no DDMMAA padrao
  # e no formato que o spec/convencoes-processo.md declarar.
  mt_ordem() { sh "$mt_v" --montagem | awk '$1 == "montagem" { printf "%s ", $2 }'; }
  ab_igual montagem-ordem-cronologica "301026-mais-antigo 051226-mais-novo fatura " "$(mt_ordem)"
  rm "$mt_d"/projeto/docs/plans/*.md "$mt_d"/projeto/spec/features/*.md
  printf '| | `docs/plans/<AAMMDD>-<nome>.md` |\n' > "$mt_d/projeto/spec/convencoes-processo.md"
  for mt_n in 261205-depois 261030-antes; do
    cp "$DIR/fixtures/montagem/fatura.md" "$mt_d/projeto/docs/plans/$mt_n.md"
  done
  ab_igual montagem-ordem-cronologica "261030-antes 261205-depois " "$(mt_ordem)"
  rm -r "$mt_d"

  # verificacao-casa-consigo, o que se soma a D17: a classe no fim da mensagem, o padrao que casa com a
  # propria linha e o plano que chega pelo cano. Os casos nomeados tem fixture, no molde de mg_novo.
  gp_novo
  VC_ANCORA='AC-001: verificação lê o próprio plano com padrão sem âncora: sempre casa (verificacao-casa-consigo)'
  VC_LINHA='AC-001: verificação lê o próprio plano com padrão que casa com a própria linha: sempre casa (verificacao-casa-consigo)'
  vc() { gp_plano "$(gp_t T-001 src/a.ts)" "\`$2\`"; gp_conf "verificacao-casa-consigo: $1" "$3" "$4"; }
  vc "a mensagem da D17 leva a classe" 'grep -q Então docs/plans/caso.md' 1 "$VC_ANCORA"
  vc "a alternância que casa com a linha" 'grep -q -E "^Verificação|Então" docs/plans/caso.md' 1 "$VC_LINHA"
  vc "o egrep vale como -E" 'egrep -q "^Verificação|Então" docs/plans/caso.md' 1 "$VC_LINHA"
  vc "o \\. entre aspas duplas segue literal" 'grep -q "plans\.caso.*[m]" docs/plans/caso.md' 0 'plano ok'
  vc "! grep com curinga passa" '! grep -q "Verificação.*[:]" docs/plans/caso.md' 0 'plano ok'
  vc "o -v é filtro e não se aplica à linha" 'grep -v "^#" docs/plans/caso.md | wc -l' 0 'plano ok'
  vc "o padrão de -f não se conhece" 'grep -q -f padroes.txt docs/plans/caso.md' 0 'plano ok'
  vc "o 2>/dev/null não solta o cano" 'cat docs/plans/caso.md | grep -q Então 2>/dev/null' 1 "$VC_ANCORA"
  vc "o - lê o cano" 'cat docs/plans/caso.md | grep -q Então -' 1 "$VC_ANCORA"
  vc "! cat | grep prova ausência e passa" '! cat docs/plans/caso.md | grep -q Então' 0 'plano ok'
  vc "o grep com arquivo próprio não lê o cano" 'cat docs/plans/caso.md | grep -q Então src/a.ts' 0 'plano ok'
  vc "o cat de outro arquivo passa" 'cat docs/plans/outro.md | grep -q Então' 0 'plano ok'
  vc "|| não é cano" 'cat docs/plans/caso.md || grep -q Então' 0 'plano ok'
  vc "o filtro no meio do cano tira a linha" 'cat docs/plans/caso.md | grep -v "^[0-9]" | grep -q Então' 0 'plano ok'
  vc "o cat com padrão ancorado fora da linha passa" 'cat docs/plans/caso.md | grep -q "^Verificação"' 0 'plano ok'
  gp_fim

  # Molde dos casos de checagem por classe de montagem (D3): o plano e a fixture
  # fixtures/montagem/<caso>.md, copiada para um projeto em mktemp, e o que a checagem le (arquivos, git)
  # monta-se em volta dela. Depois, `conferir` com o codigo, o que sai e o que nao pode sair.
  mg_novo() {
    mg_d=$(mktemp -d); mkdir -p "$mg_d/.git" "$mg_d/docs/plans"
    cp "$DIR/fixtures/montagem/$1.md" "$mg_d/docs/plans/"
    mg_f="$mg_d/docs/plans/$1.md"
  }
  mg_conf() { conferir "$DIR"/verificar-plano.sh "$mg_f" "$@"; }
  mg_fim() { rm -rf "$mg_d"; }

  # verifica-impossivel-no-kit: o modelo e o arquivo sob pecas/, fora de `*.test.*`, com `# TEMPLATE`
  # nas cinco primeiras linhas. vk_arq grava o arquivo com o cabecalho na linha pedida.
  vk_arq() {
    mkdir -p "$(dirname "$mg_d/$1")"
    { vk_n=1; while [ "$vk_n" -lt "$2" ]; do echo '#'; vk_n=$((vk_n + 1)); done; echo '# TEMPLATE. Copiar.'; } > "$mg_d/$1"
  }
  vk_modelos() {
    vk_arq pecas/modelos/porta.sh 4
    vk_arq pecas/modelos/porta.py 2
    vk_arq pecas/modelos/porta.js 5
    vk_arq pecas/modelos/tarde.sh 6
    vk_arq spec/_fontes/porta.sh 4
    printf '# pronto, sem o # TEMPLATE no comeco da linha\n' > "$mg_d/pecas/modelos/pronto.sh"
  }
  vk_erro() { printf '%s: verificação executa modelo de projeto: %s tem o cabeçalho `# TEMPLATE`' "$1" "$2"; }
  mg_novo verifica-impossivel-no-kit; vk_modelos
  mg_conf "$(vk_erro T-001 pecas/modelos/porta.sh)
$(vk_erro T-002 ./pecas/modelos/porta.sh)
$(vk_erro T-003 pecas/modelos/porta.py)
$(vk_erro T-004 pecas/modelos/porta.js)
$(vk_erro AC-001 pecas/modelos/porta.sh)
(verifica-impossivel-no-kit)
plano vermelho: 5 falha(s)" 1
  mg_fim
  mg_novo verifica-impossivel-no-kit-leitura-passa; vk_modelos
  mg_conf "plano ok: verifica-impossivel-no-kit-leitura-passa.md" 0 "verifica-impossivel-no-kit)"
  mg_fim
  # O teste com o cabecalho roda no kit, e o que traz o marcador do nome como dado tambem. O marcador vai
  # partido para o instalador nao o contar como lacuna deste harness.
  mg_novo verifica-impossivel-no-kit-teste-passa
  vk_arq pecas/scripts/verificar.test.sh 4
  vk_arq pecas/hooks/versionamento.test.sh 5
  mkdir -p "$mg_d/tests"; printf '# <NOME DO %s>\n' PROJETO > "$mg_d/tests/etapa.test.py"
  mg_conf "plano ok: verifica-impossivel-no-kit-teste-passa.md" 0 "verifica-impossivel-no-kit)"
  mg_fim
  gp_novo
  mkdir -p "$gp_d/pecas/modelos"
  printf '#!/bin/sh\n# TEMPLATE. Copiar.\n' > "$gp_d/pecas/modelos/porta.sh"
  vk() { gp_plano "$(gp_t T-001 src/a.ts - - "$2" "${5:-pendente}")"; gp_conf "verifica-impossivel-no-kit: $1" "$3" "$4"; }
  vk "o comando depois de if" 'if sh pecas/modelos/porta.sh; then true; fi' 1 '(verifica-impossivel-no-kit)'
  vk "o caminho absoluto na raiz" "sh $gp_d/pecas/modelos/porta.sh" 1 '(verifica-impossivel-no-kit)'
  vk "depois de cd o caminho não se resolve" 'cd /tmp && sh pecas/modelos/porta.sh' 0 'plano ok'
  vk "o nome do arquivo como texto passa" "echo 'sh pecas/modelos/porta.sh'" 0 'plano ok'
  vk "a tarefa concluída fica de fora" 'sh pecas/modelos/porta.sh' 0 'plano ok' concluida
  gp_fim

  mg_novo verificacao-casa-consigo-curinga
  mg_conf "AC-001: verificação lê o próprio plano com padrão que casa com a própria linha: sempre casa (verificacao-casa-consigo)
T-001: verificação lê o próprio plano com padrão que casa com a própria linha: sempre casa (verificacao-casa-consigo)
plano vermelho: 2 falha(s)" 1
  mg_fim
  mg_novo verificacao-casa-consigo-cat
  mg_conf "AC-001: verificação lê o próprio plano com padrão sem âncora: sempre casa (verificacao-casa-consigo)
T-001: verificação lê o próprio plano com padrão sem âncora: sempre casa (verificacao-casa-consigo)
T-002: verificação lê o próprio plano com padrão que casa com a própria linha: sempre casa (verificacao-casa-consigo)
plano vermelho: 3 falha(s)" 1
  mg_fim

  # linha-citada-defasada: responde ao estado do git. Fora dele nao sai.
  lc_git() {
    (unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
      git -C "$mg_d" -c user.email=harness@local -c user.name=harness -c core.hooksPath=/dev/null \
        -c commit.gpgsign=false "$@") > /dev/null 2>&1
  }
  mg_novo linha-citada-defasada
  mkdir -p "$mg_d/src"; echo um > "$mg_d/src/a.sh"; echo um > "$mg_d/src/b.sh"
  mg_conf "plano ok: linha-citada-defasada.md" 0 "(linha-citada-defasada)"
  rmdir "$mg_d/.git"; lc_git init -q; lc_git add -A; lc_git commit -qm plano
  mg_conf "plano ok: linha-citada-defasada.md" 0 "(linha-citada-defasada)"
  echo dois >> "$mg_d/src/a.sh"
  mg_conf "plano ok: linha-citada-defasada.md" 0 "(linha-citada-defasada)"
  lc_git commit -qam muda
  mg_conf "AVISO  linha-citada-defasada.md: T-001: cita linha de arquivo que mudou depois do último commit do plano: src/a.sh:3, ./src/a.sh:1; cite o texto, não o número (linha-citada-defasada)" 0 "T-002: cita"
  mg_conf "plano ok: linha-citada-defasada.md" 0 "T-003: cita"
  # O plano commitado depois da mudanca volta a calar.
  echo >> "$mg_f"; lc_git commit -qam revisa
  mg_conf "plano ok: linha-citada-defasada.md" 0 "(linha-citada-defasada)"
  mg_fim

  # linha-citada sem o git (AC-2111): o plano ignorado e nao rastreado dá um AVISO so; o nao ignorado segue calado.
  mg_novo linha-citada-defasada
  rmdir "$mg_d/.git"; lc_git init -q; printf 'docs/plans/\n' > "$mg_d/.gitignore"; lc_git add -A; lc_git commit -qm base
  mg_conf "AVISO  linha-citada-defasada.md: linha citada não conferida: o plano não está no git (linha-citada-defasada)" 0
  n=$(sh "$DIR"/verificar-plano.sh "$mg_f" 2>&1 | grep -c 'linha citada não conferida')
  if [ "$n" = 1 ]; then passou=$((passou + 1)); else falhou=$((falhou + 1)); falhas="${falhas}  linha-citada-sem-git: $n aviso(s), esperava 1
"; fi
  mg_fim
  mg_novo linha-citada-defasada
  rmdir "$mg_d/.git"; lc_git init -q; lc_git add -A; lc_git commit -qm base
  mg_conf "plano ok: linha-citada-defasada.md" 0 "(linha-citada-defasada)"
  mg_fim

  # linha-citada pela ponte (AC-2315): o plano ignorado no git do codigo e rastreado so no sobreposto ligado
  # (`prumo.ambiente` no .git/config do projeto) mede pelo `Codigo-HEAD` do ultimo commit do sobreposto que o tocou.
  # O sobreposto se monta com git puro (--git-dir/--work-tree, core.worktree), num HOME temporario.
  sb_git() {
    (unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
      HOME="$sb_h" git --git-dir="$sb_gd" --work-tree="$mg_d" -c user.email=harness@local -c user.name=harness \
        -c core.hooksPath=/dev/null -c commit.gpgsign=false "$@") > /dev/null 2>&1
  }
  # Salva o plano no sobreposto: muda o arquivo, para o commit tocar o plano, e poe o trailer $1 (vazio: sem trailer).
  sb_salva() {
    echo >> "$mg_f"
    sb_git add -f docs/plans/linha-citada-defasada.md
    if [ -n "$1" ]; then sb_git commit -q --cleanup=verbatim -m plano -m "$1"; else sb_git commit -q -m plano; fi
  }
  sb_head() { git -C "$mg_d" rev-parse HEAD; }
  sb_nao_conferida() { # $1 = a mensagem; confere a saida e que so ha um aviso desse tipo
    mg_conf "AVISO  linha-citada-defasada.md: $1 (linha-citada-defasada)" 0 "cita linha de arquivo"
    n=$(sh "$DIR"/verificar-plano.sh "$mg_f" 2>&1 | grep -c 'linha citada não conferida')
    if [ "$n" = 1 ]; then passou=$((passou + 1)); else falhou=$((falhou + 1)); falhas="${falhas}  linha-citada-ponte: $n aviso(s) de nao conferida, esperava 1
"; fi
  }
  mg_novo linha-citada-defasada
  sb_h=$(mktemp -d); sb_gd="$sb_h/.prumo/ambientes/proj-0123abcd.git"
  mkdir -p "$mg_d/src" "$(dirname "$sb_gd")"; echo um > "$mg_d/src/a.sh"; echo um > "$mg_d/src/b.sh"
  rmdir "$mg_d/.git"; lc_git init -q; printf 'docs/plans/\n' > "$mg_d/.gitignore"; lc_git add -A; lc_git commit -qm base
  git init -q --bare "$sb_gd" > /dev/null 2>&1
  git --git-dir="$sb_gd" config core.bare false; git --git-dir="$sb_gd" config core.worktree "$mg_d"
  git -C "$mg_d" config prumo.ambiente "$sb_gd"
  sb_salva "Codigo-HEAD: $(sb_head)"
  mg_conf "plano ok: linha-citada-defasada.md" 0 "(linha-citada-defasada)"
  echo dois >> "$mg_d/src/a.sh"; lc_git commit -qam muda
  mg_conf "AVISO  linha-citada-defasada.md: T-001: cita linha de arquivo que mudou depois do último commit do plano: src/a.sh:3, ./src/a.sh:1; cite o texto, não o número (linha-citada-defasada)" 0 "não conferida"
  mg_conf "plano ok: linha-citada-defasada.md" 0 "T-003: cita"
  # O plano salvo de novo, com o Codigo-HEAD do codigo de agora, volta a calar.
  sb_salva "Codigo-HEAD: $(sb_head)"
  mg_conf "plano ok: linha-citada-defasada.md" 0 "(linha-citada-defasada)"
  # Sem Codigo-HEAD no ultimo commit do plano, e com o sha que o codigo nao tem.
  sb_salva ""
  sb_nao_conferida "linha citada não conferida: o plano foi salvo antes de existir código"
  sb_salva "Codigo-HEAD: 0123456789abcdef0123456789abcdef01234567"
  sb_nao_conferida "linha citada não conferida: o commit 0123456 do código não existe aqui"
  # O trailer hostil nao roda nada: o valor so entra no comando depois de casar o sha, e entre aspas.
  rm -f pwn "$mg_d/pwn"
  sb_salva "Codigo-HEAD: HEAD; echo EXECUTOU > pwn #"
  sb_nao_conferida "linha citada não conferida: a ponte do plano não é um sha"
  sb_salva 'Codigo-HEAD: $(echo EXECUTOU > pwn)'
  sb_nao_conferida "linha citada não conferida: a ponte do plano não é um sha"
  if [ ! -e pwn ] && [ ! -e "$mg_d/pwn" ]; then passou=$((passou + 1)); else falhou=$((falhou + 1)); falhas="${falhas}  linha-citada-ponte: o trailer hostil criou o arquivo pwn
"; rm -f pwn "$mg_d/pwn"; fi
  # Com a ligacao desfeita a medida volta a "o plano nao esta no git": ela vem da ponte, nao de outro caminho.
  sb_salva "Codigo-HEAD: $(sb_head)"
  mg_conf "plano ok: linha-citada-defasada.md" 0 "(linha-citada-defasada)"
  git -C "$mg_d" config --unset prumo.ambiente
  sb_nao_conferida "linha citada não conferida: o plano não está no git"
  mg_fim; rm -rf "$sb_h"

  # Os nomes que o verificar-plano.sh repete do contrato do ambiente: pulado onde o contrato.py nao existe (este
  # arquivo e copiado ao projeto, que nao leva o instalador).
  if [ -f instalador/ambiente/contrato.py ]; then
    for sb_nome in "chave_ambiente:CHAVE_AMBIENTE" "trailer_head:TRAILER_HEAD"; do
      sb_v=$(sed -n "s/^ *${sb_nome#*:} = \"\(.*\)\"\$/\1/p" instalador/ambiente/contrato.py)
      if [ -n "$sb_v" ] && grep -qF "${sb_nome%%:*} = \"$sb_v\"" "$DIR"/verificar-plano.sh; then passou=$((passou + 1)); else falhou=$((falhou + 1)); falhas="${falhas}  linha-citada-ponte: ${sb_nome#*:} do contrato.py ($sb_v) nao e o do verificar-plano.sh
"; fi
    done
  fi

  # uso-entre-frentes, em tabela. ue_caso <esperado> <arquivo da frente 1> <arquivo da frente 2> <conteudo do da frente 2>:
  # FALHA se o da frente 2 importa o da frente 1; passa se nao importa (o limite declarado tambem passa). Cada linha
  # prende uma condicao da regra: quem tirar a condicao derruba a linha.
  ue_caso() {
    mg_novo uso-entre-frentes
    sed -e "s#^- escreve: src/pedidos/criar.ts, src/lista/index.ts#- escreve: $2#" \
        -e "s#^- escreve: src/relatorio/relatorio.ts, tests/relatorio.test.ts#- escreve: $3#" \
        "$DIR/fixtures/montagem/uso-entre-frentes.md" > "$mg_f"
    for ue_a in "$2" "$3" src/types.ts; do mkdir -p "$mg_d/$(dirname "$ue_a")"; echo "// $ue_a" > "$mg_d/$ue_a"; done
    printf '%b\n' "$4" > "$mg_d/$3"
    if [ "$1" = FALHA ]; then mg_conf "FALHA  uso-entre-frentes.md: T-003 (frente 2) e T-002 (frente 1): $3:" 1 "plano ok"
    else mg_conf "plano ok: uso-entre-frentes.md" 0 "(uso-entre-frentes)"; fi
    mg_fim
  }
  # entre aspas e caminho, relativo ao arquivo ou a partir da raiz
  ue_caso FALHA src/pedidos/criar.ts src/relatorio/relatorio.ts "import { criar } from './../pedidos/criar'"
  ue_caso FALHA src/pedidos/criar.ts src/relatorio/relatorio.ts "import {\n  criar,\n} from '../pedidos/criar.js'"
  ue_caso FALHA src/pedidos/criar.mts src/relatorio/relatorio.ts "import { criar } from '../pedidos/criar.mjs'"
  ue_caso FALHA src/pedidos/criar.service.ts src/relatorio/relatorio.ts "import { C } from '../pedidos/criar.service'"
  ue_caso FALHA src/pedidos/criar.service.ts src/relatorio/relatorio.ts "import { C } from 'src/pedidos/criar.service'"
  ue_caso FALHA src/pedidos/criar.ts tests/relatorio.test.ts "import x from 'src/pedidos/criar.ts'"
  ue_caso FALHA src/pedidos/criar.ts tests/relatorio.test.ts "import x from '../src/pedidos/criar.ts?raw'"
  ue_caso FALHA src/pedidos/criar.ts tests/relatorio.test.ts "const x = require('../src/pedidos/criar')"
  ue_caso FALHA ./src/pedidos/criar.ts src/relatorio/relatorio.ts "import { criar } from '../pedidos/criar'"
  ue_caso FALHA src/lista/index.ts src/relatorio/relatorio.ts "import x from '../lista'"
  ue_caso FALHA src/lista/index.ts src/relatorio/relatorio.ts "import x from '../lista/index'"
  ue_caso FALHA src/lista/index.ts src/lista/item/item.ts "import x from '..'"
  ue_caso FALHA config.php app/relatorio.php '<?php\nrequire "config.php";'
  ue_caso FALHA app/pedidos/criar.php app/relatorio/gerar.php '<?php\nrequire __DIR__ . "/../pedidos/criar.php";'
  ue_caso FALHA src/pedidos/criar.h src/relatorio/gerar.c '#include "../pedidos/criar.h"'
  ue_caso FALHA src/pedidos/criar.h src/relatorio/gerar.c '#include "src/pedidos/criar.h"'
  ue_caso FALHA src/pedidos/criar.h src/pedidos/gerar.c '#include "criar.h"'
  ue_caso FALHA pedidos/criar.lua relatorio/gerar.lua "local c = require('pedidos.criar')"
  ue_caso FALHA src/pedidos/criar.ts src/relatorio/relatorio.ts "/* eslint-disable */ import { criar } from '../pedidos/criar'"
  # fora das aspas, o caminho solto e o nome de modulo
  ue_caso FALHA bin/pedidos.mk bin/relatorio.mk "include bin/pedidos.mk"
  ue_caso FALHA pedidos/criar.py relatorio/gerar.py "from pedidos.criar import criar"
  ue_caso FALHA pedidos/criar.py relatorio/gerar.py "from pedidos import criar"
  ue_caso FALHA pedidos/models.py relatorio/views.py "from pedidos import models as pm"
  ue_caso FALHA src/pedidos/criar.py src/relatorio/gerar.py "from ..pedidos.criar import criar"
  ue_caso FALHA loja/pedidos/__init__.py loja/relatorio/gerar.py "from .. import pedidos"
  ue_caso FALHA app/Pedidos/Criar.php app/Relatorio/Gerar.php '<?php\nuse App\\Pedidos\\Criar;'
  ue_caso FALHA app/Pedidos/Criar.php app/Relatorio/Gerar.php '<?php\nuse \\App\\Pedidos\\Criar as C;'
  # a raiz que nao e a do projeto e o atalho: a pasta que tem os dois arquivos, e o src de quem importa
  ue_caso FALHA src/pedidos/criar.ts src/relatorio/relatorio.ts "import { criar } from '@/pedidos/criar'"
  ue_caso FALHA web/src/pedidos/criar.ts web/src/relatorio/relatorio.ts "import { criar } from '@/pedidos/criar'"
  ue_caso FALHA src/web/src/pedidos/criar.ts src/web/src/relatorio/relatorio.ts "import { criar } from '@/pedidos/criar'"
  ue_caso FALHA src/pedidos/criar.ts ./src/relatorio/relatorio.ts "import { criar } from '@/pedidos/criar'"
  ue_caso FALHA src/config.ts src/relatorio/relatorio.ts "import c from '@/config'"
  ue_caso FALHA src/components/Botao.vue src/pages/Relatorio.vue "import B from '@components/Botao.vue'"
  ue_caso FALHA src/components/Botao.vue src/pages/Relatorio.vue "import B from '~/components/Botao.vue'"
  ue_caso FALHA src/lib/pedidos.ts src/routes/relatorio.ts "import { p } from '\$lib/pedidos'"
  ue_caso FALHA src/pages/Pedidos.vue src/router/rotas.ts "{ component: () => import('@/pages/Pedidos.vue') }"
  ue_caso FALHA src/stores/pedidos.ts src/pages/Relatorio.vue "import { usePedidos } from 'stores/pedidos'"
  ue_caso FALHA src/pedidos/criar.ts tests/relatorio.test.ts "import { criar } from '@/pedidos/criar'"
  ue_caso FALHA src/config.ts tests/relatorio.test.ts "import c from '@/config'"
  ue_caso FALHA web/src/pedidos/criar.ts web/tests/relatorio.test.ts "import { criar } from '@/pedidos/criar'"
  ue_caso FALHA resources/js/Components/Botao.vue resources/js/Pages/Relatorio.vue "import B from '@/Components/Botao.vue'"
  ue_caso FALHA src/pedidos/criar.lua src/relatorio/gerar.lua "local c = require('pedidos.criar')"
  ue_caso FALHA src/pedidos/criar.py src/relatorio/gerar.py "from pedidos.criar import criar"
  ue_caso FALHA src/pedidos/criar.py src/relatorio/gerar.py "from pedidos import criar"
  ue_caso FALHA src/pedidos/criar.py tests/test_gerar.py "from pedidos.criar import criar"
  ue_caso FALHA backend/app/pedidos/criar.py backend/app/relatorio/gerar.py "from app.pedidos.criar import criar"
  ue_caso FALHA src/main/java/ex/pedidos/Criar.java src/main/java/ex/relatorio/Gerar.java "import ex.pedidos.Criar;"
  # comentario e texto que citam o arquivo
  ue_caso passa src/pedidos/criar.ts src/relatorio/relatorio.ts "// os dados vem from src/pedidos/criar.ts"
  ue_caso passa src/pedidos/criar.ts src/relatorio/relatorio.ts "// TODO: use pedidos.criar"
  ue_caso passa src/pedidos/criar.ts src/relatorio/relatorio.ts "const a = 1 // import de src/pedidos/criar.ts"
  ue_caso passa src/pedidos/criar.ts src/relatorio/relatorio.ts "import a from './a' /* antes, src/pedidos/criar.ts */"
  ue_caso passa src/pedidos/criar.ts src/relatorio/gerar.py "x = 1  # use src/pedidos/criar.ts"
  ue_caso passa pedidos/criar.py relatorio/gerar.py "  # from pedidos import criar"
  ue_caso passa pedidos/criar.lua relatorio/gerar.lua "-- local c = require('pedidos.criar')"
  ue_caso passa src/pedidos/Criar.vue src/relatorio/Gerar.vue "<!-- import Criar from '../pedidos/Criar.vue' -->"
  ue_caso passa src/pedidos/criar.ts src/relatorio/relatorio.ts "const f = 'src/pedidos/criar.ts'"
  ue_caso passa src/pedidos/criar.ts src/relatorio/relatorio.ts "throw new Error('use src/pedidos/criar.ts')"
  ue_caso passa src/pedidos/criar.ts package.json '{ "source": "src/pedidos/criar.ts" }'
  ue_caso passa pedidos/itens.py relatorio/gerar.py 'SQL = """\nselect *\n  from pedidos.itens i\n"""'
  # o arquivo de nome parecido, do proprio modulo ou de outra pasta
  ue_caso passa src/pedidos/criar.ts src/relatorio/relatorio.ts "import { T } from '../types'"
  ue_caso passa src/pedidos/dto/criar.dto.ts src/relatorio/relatorio.ts "import { D } from './dto/criar.dto'"
  ue_caso passa src/features/pedidos/api/client.ts src/features/relatorio/Tela.tsx "import { get } from './api/client'"
  ue_caso passa api/client.ts web/src/App.ts "import { get } from './api/client'"
  ue_caso passa src/user/user.ts src/user/user.controller.ts "import { U } from './user.service'"
  ue_caso passa src/ui/Botao.ts src/ui/Tela.ts "import './Botao.css'"
  ue_caso passa src/ui/Botao.css src/ui/Tela.ts "import { B } from './Botao.js'"
  ue_caso passa config.ts src/relatorio.ts "import x from 'config'"
  ue_caso passa api/pedidos.js web/app.js "app.use('/api/pedidos', rota)"
  ue_caso passa .eslintrc src/relatorio.ts "import x from '..'"
  ue_caso passa .eslintrc relatorio.py "from . import gerar"
  ue_caso passa apps/pedidos/api/views.py apps/relatorio/urls.py "from .api.views import Lista"
  ue_caso passa pedidos/criar.py app/relatorio/gerar.py "from app.pedidos.criar import criar"
  ue_caso passa src/pedidos/criar.py src/relatorio/gerar.py "from ..pedidos import apagar"
  ue_caso passa app/Modules/Pedidos/Models/Item.php app/Modules/Relatorio/Gerar.php '<?php\nuse App\\Modules\\Relatorio\\Models\\Item;'
  ue_caso passa app/Pedidos/Criar.php app/Relatorio/Gerar.php '<?php\nuse App\\Pedidos\\Criar\\Item;'
  # o mesmo nome em outra raiz, o pacote e o nome solto
  ue_caso passa api/client.ts web/src/App.ts "import { get } from '@/api/client'"
  ue_caso passa apps/admin/src/api/client.ts apps/loja/src/App.ts "import { get } from '@/api/client'"
  ue_caso passa src/ui/types.ts src/ui/Tela.ts "import { T } from '@/types'"
  ue_caso passa resources/js/Pages/types.ts resources/js/Pages/Index.vue "import { T } from '@/types'"
  ue_caso passa src/api/client.ts web/src/App.ts "import { get } from 'api/client'"
  ue_caso passa web/src/pedidos/criar.ts tests/x.test.ts "import { criar } from '@/pedidos/criar'"
  ue_caso passa src/core.ts src/ui/Tela.ts "import { C } from '@angular/core'"
  ue_caso passa src/config.ts src/relatorio/relatorio.ts "import x from 'config'"
  ue_caso passa servico_a/app/models.py servico_b/app/gerar.py "from app.models import Pedido"
  ue_caso passa src/criar.py src/relatorio/gerar.py "import criar"
  # limites declarados: e uso, e passa calado
  ue_caso passa src/Pedidos/Criar.php src/Relatorio/Gerar.php '<?php\nuse App\\Pedidos\\Criar;'
  ue_caso passa src/main/java/ex/pedidos/Criar.java src/test/java/ex/relatorio/GerarTest.java "import ex.pedidos.Criar;"
  ue_caso passa internal/pedidos/criar.go internal/relatorio/gerar.go 'import "ex.com/app/internal/pedidos"'
  ue_caso passa pedidos/__init__.py relatorio/gerar.py "import pedidos"
  ue_caso passa pedidos/criar.py relatorio/gerar.py "from pedidos import (\n    criar,\n)"
  ue_caso passa app/Pedidos/Criar.php app/Relatorio/Gerar.php '<?php\nuse App\\Pedidos\\{Criar, Apagar};'
  ue_caso passa bin/pedidos.sh bin/relatorio.sh 'source "$AQUI/pedidos.sh"'

  # ue_plano <sed do plano> <conteudo do relatorio.ts>: a fixture, com o criar.ts da frente 1 e o relatorio.ts da frente 2.
  ue_plano() {
    mg_novo uso-entre-frentes
    sed -e "$1" "$DIR/fixtures/montagem/uso-entre-frentes.md" > "$mg_f"
    mkdir -p "$mg_d/src/pedidos" "$mg_d/src/relatorio"
    : > "$mg_d/src/pedidos/criar.ts"
    printf '%b\n' "$2" > "$mg_d/src/relatorio/relatorio.ts"
  }
  ue_imp="import { criar } from '../pedidos/criar'"
  # a mensagem inteira, com a linha do arquivo, e uma vez so, com o arquivo repetido no `escreve`
  ue_plano "s#src/lista/index.ts#src/pedidos/criar.ts#" "const a = 1\n\n$ue_imp"
  mg_conf "FALHA  uso-entre-frentes.md: T-003 (frente 2) e T-002 (frente 1): src/relatorio/relatorio.ts:3 usa src/pedidos/criar.ts, que a frente 1 escreve; leve o que as duas usam para a frente 0, ou junte as tarefas na mesma frente (uso-entre-frentes)
plano vermelho: 1 falha(s)" 1
  mg_fim
  # as duas tarefas na mesma frente: o plano reprova por falta da frente 2, nunca pelo uso
  ue_plano 's/^- frente: 2/- frente: 1/' "$ue_imp"
  mg_conf "FALHA  uso-entre-frentes.md: " 1 "(uso-entre-frentes)"
  mg_fim
  # pasta no `escreve`, sem a barra no fim: o mawk aborta ao ler pasta, entao ela nao e lida, e o plano segue
  ue_plano "s#src/pedidos/criar.ts, src/lista/index.ts#src/pedidos#" "$ue_imp"
  mg_conf "plano ok: uso-entre-frentes.md" 0 "read error"
  mg_fim
  # plano ja comecado (uma tarefa das frentes 1 em diante fora de pendente) nao reprova pela regra
  ue_plano 's|^\(### T-003 .*\)\[pendente\]|\1[em-andamento]|' "$ue_imp"
  mg_conf "plano ok: uso-entre-frentes.md" 0 "(uso-entre-frentes)"
  mg_fim
  # a regra le o codigo da arvore e fica fora do --donos: a frente 2, que acabou de digitar o import, segue barrada no
  # arquivo da frente 1
  ue_plano "" "$ue_imp"
  ab_igual uso-entre-frentes-donos "$(printf 'src/pedidos/criar.ts\tuso-entre-frentes\tT-002\tuso-entre-frentes.1')" \
    "$(sh "$DIR"/verificar-plano.sh --donos "$mg_d/docs/plans" 2>&1 | grep '^src/pedidos/criar.ts')"
  mg_fim

  rm -r "$ISOLADO"
else
  printf 'aviso: verificar-plano.sh ausente; casos de plano pulados\n' >&2
fi


# ------------------------------------------------------------------------------------------------
# `data_do_codigo`, de `verificar-documentacao.sh`: quando a regua alerta
#
# Estes casos nao usam fixture de arquivo porque a funcao nao responde a conteudo — responde a
# ESTADO DO GIT. Cada caso monta um repositorio descartavel com um commit antigo e pergunta que
# data a funcao devolve.
#
# O que se protege aqui e o MOMENTO do alerta. Ate 22/09/2026 a data saia so do `git log`, entao
# codigo alterado e ainda nao commitado parecia velho e a regua passava verde justamente antes do
# commit — que e quando ela serve. Custou uma entrega inteira: seis capitulos venceram de uma vez,
# e o aviso so veio depois de tudo commitado.
conferir_data() {
  if [ "$2" = "$3" ]; then
    passou=$((passou + 1))
  else
    falhou=$((falhou + 1))
    falhas="${falhas}  data_do_codigo, $1: esperava $3, veio \"$2\"
"
  fi
}

repo_descartavel() {
  d=$(mktemp -d)
  mkdir -p "$d/app"
  echo original > "$d/app/a.txt"
  (
    cd "$d" || exit 1
    git init -q
    git config user.email harness@local
    git config user.name harness
    git add -A
    GIT_AUTHOR_DATE="$DATA_ANTIGA 10:00:00" GIT_COMMITTER_DATE="$DATA_ANTIGA 10:00:00" \
      git commit -qm inicial
  ) >/dev/null 2>&1
  printf '%s' "$d"
}

DATA_ANTIGA=2026-01-15
HOJE=$(date +%F)

# A funcao sai do proprio verificador: copia-la para ca criaria uma segunda versao que envelhece
# sozinha, que e exatamente o defeito que este arquivo existe para pegar.
VERIFICADOR="$DIR/verificar-documentacao.sh"
FIXTURES="$DIR/fixtures/documentacao"

if [ -f "$VERIFICADOR" ]; then

# Função que não sai do verificador não pode deixar caso `passa-*` passar: sem ela, todo caso que
# espera zero falha passa sem ter rodado nada.
extrair() {
  corpo=$(sed -n "/^$1()/,/^}/p" "$VERIFICADOR")
  if [ -z "$corpo" ]; then
    printf 'função %s não encontrada em %s\n' "$1" "$VERIFICADOR" >&2
    exit 1
  fi
  eval "$corpo"
}

extrair data_do_codigo

d=$(repo_descartavel); cd "$d" || exit 1
conferir_data 'so commitado' "$(data_do_codigo app)" "$DATA_ANTIGA"

d=$(repo_descartavel); cd "$d" || exit 1
echo mexido >> app/a.txt
conferir_data 'alterado, sem commit' "$(data_do_codigo app)" "$HOJE"

d=$(repo_descartavel); cd "$d" || exit 1
echo mexido >> app/a.txt
git add app/a.txt
conferir_data 'alterado, ja no index' "$(data_do_codigo app)" "$HOJE"

d=$(repo_descartavel); cd "$d" || exit 1
echo novo > app/b.txt
conferir_data 'arquivo novo, sem rastreio' "$(data_do_codigo app)" "$HOJE"

# O sentido negativo importa tanto quanto: mexida FORA do caminho coberto nao pode envelhecer doc
# nenhuma, senao a regua vira alarme falso e as pessoas param de olhar para ela.
d=$(repo_descartavel); cd "$d" || exit 1
echo fora > outro.txt
conferir_data 'mexida fora do caminho coberto' "$(data_do_codigo app)" "$DATA_ANTIGA"

# A saida `Doc-OK`: so vale para a data do CODIGO (2o argumento), nunca para a do capitulo, e so com
# motivo de MOTIVO_MINIMO caracteres. Sem estes casos a saida pode virar buraco sem ninguem ver.
MOTIVO_MINIMO=10

# Variavel `DOC_OK` valida (SAIDA_DOC): o diff em curso sai da conta do codigo, mas nao da do capitulo.
d=$(repo_descartavel); cd "$d" || exit 1
echo mexido >> app/a.txt
SAIDA_DOC=1
conferir_data 'DOC_OK valido, alterado sem commit' "$(data_do_codigo app saida)" "$DATA_ANTIGA"
conferir_data 'DOC_OK valido, data do capitulo' "$(data_do_codigo app)" "$HOJE"
echo novo > app/b.txt
conferir_data 'DOC_OK valido, arquivo novo' "$(data_do_codigo app saida)" "$DATA_ANTIGA"
SAIDA_DOC=''
conferir_data 'sem DOC_OK, alterado sem commit' "$(data_do_codigo app saida)" "$HOJE"

# Trailer `Doc-OK:` no commit: o commit sai da conta do codigo e a data volta ao commit anterior.
commitar_hoje() {
  echo "$1" >> app/a.txt
  git add -A
  git commit -qm "$2" -m "$3"
}
d=$(repo_descartavel); cd "$d" || exit 1
commitar_hoje x 'refactor: tira comentario' 'Doc-OK: so um comentario, o capitulo segue verdadeiro' >/dev/null 2>&1
conferir_data 'trailer Doc-OK valido, data do codigo' "$(data_do_codigo app saida)" "$DATA_ANTIGA"
conferir_data 'trailer Doc-OK valido, data do capitulo' "$(data_do_codigo app)" "$HOJE"

d=$(repo_descartavel); cd "$d" || exit 1
commitar_hoje x 'refactor: tira comentario' 'Doc-OK: curto' >/dev/null 2>&1
conferir_data 'trailer Doc-OK curto nao isenta' "$(data_do_codigo app saida)" "$HOJE"

d=$(repo_descartavel); cd "$d" || exit 1
commitar_hoje x 'refactor: tira comentario' 'Doc-OK: 123456789' >/dev/null 2>&1
conferir_data 'trailer Doc-OK com 9 caracteres nao isenta' "$(data_do_codigo app saida)" "$HOJE"

d=$(repo_descartavel); cd "$d" || exit 1
commitar_hoje x 'refactor: tira comentario' 'Doc-OK: 1234567890' >/dev/null 2>&1
conferir_data 'trailer Doc-OK com 10 caracteres isenta' "$(data_do_codigo app saida)" "$DATA_ANTIGA"

# So o commit com trailer sai da conta: o commit sem ele, mais antigo que o de hoje, continua valendo.
d=$(repo_descartavel); cd "$d" || exit 1
commitar_hoje x 'feat: muda comportamento' 'sem trailer' >/dev/null 2>&1
commitar_hoje y 'refactor: tira comentario' 'Doc-OK: so um comentario, o capitulo segue verdadeiro' >/dev/null 2>&1
conferir_data 'commit sem trailer segue valendo' "$(data_do_codigo app saida)" "$HOJE"

cd "$raiz" || exit 1

# Fim a fim, pelo script inteiro: motivo curto reprova dizendo o minimo. A fala da FALHA e o contrato
# que o autor le na hora de usar a saida.
saida_curta=$(DOC_OK=curto sh "$VERIFICADOR" 2>&1 || true)
case "$saida_curta" in
  *"DOC_OK com motivo curto"*"o mínimo é 10"*) passou=$((passou + 1)) ;;
  *)
    falhou=$((falhou + 1))
    falhas="${falhas}  verificar-documentacao.sh, DOC_OK curto: nao reprovou dizendo o minimo
"
    ;;
esac

# ------------------------------------------------------------------------------------------------
# `conferir_numero`, de `verificar-documentacao.sh`: ampliação para spec/*.md e CLAUDE.md
#
# A função varre docs/dev/*.md, spec/*.md e CLAUDE.md. Cada caso monta um tmpdir com a árvore
# mínima e roda a função extraída do verificador.
extrair conferir_numero

conferir_numero_fixture() {
  nome=$1; esperado=$2
  d=$(mktemp -d)
  case "$nome" in
    passa-numero-sem-alvo)
      ;;
    passa-numero-so-em-docs-dev)
      mkdir -p "$d/docs/dev"
      echo "42 models" > "$d/docs/dev/estado.md"
      ;;
    reprova-numero-errado-em-spec)
      mkdir -p "$d/docs/dev" "$d/spec"
      echo "42 models" > "$d/docs/dev/estado.md"
      echo "99 models" > "$d/spec/estado.md"
      ;;
    passa-numero-correto-em-spec)
      mkdir -p "$d/docs/dev" "$d/spec"
      echo "42 models" > "$d/docs/dev/estado.md"
      echo "42 models" > "$d/spec/estado.md"
      ;;
    reprova-numero-errado-em-claude)
      mkdir -p "$d/docs/dev"
      echo "42 models" > "$d/docs/dev/estado.md"
      echo "99 models" > "$d/CLAUDE.md"
      ;;
    passa-numero-correto-em-claude)
      mkdir -p "$d/docs/dev"
      echo "42 models" > "$d/docs/dev/estado.md"
      echo "42 models" > "$d/CLAUDE.md"
      ;;
  esac
  (
    cd "$d" || exit 1
    DEV=docs/dev
    falhas=0
    falhar() { falhas=$((falhas + 1)); }
    conferir_numero models 42 >/dev/null 2>&1
    exit "$falhas"
  )
  obtido=$?
  rm -rf "$d"
  if [ "$obtido" -eq "$esperado" ]; then
    passou=$((passou + 1))
  else
    falhou=$((falhou + 1))
    falhas="${falhas}  conferir_numero, $nome: esperava sair $esperado, saiu $obtido
"
  fi
}

conferir_numero_fixture passa-numero-sem-alvo 0
conferir_numero_fixture passa-numero-so-em-docs-dev 0
conferir_numero_fixture reprova-numero-errado-em-spec 1
conferir_numero_fixture passa-numero-correto-em-spec 0
conferir_numero_fixture reprova-numero-errado-em-claude 1
conferir_numero_fixture passa-numero-correto-em-claude 0

# ------------------------------------------------------------------------------------------------
# `conferir_lacunas` e `conferir_poda`, de `verificar-documentacao.sh`: checagens novas
#
# Cada uma responde a uma mini-árvore `spec/` falsa, então a fixture é um DIRETÓRIO (não um arquivo
# como nos verificadores que aceitam caminho). O harness entra na árvore e roda a função extraída.
extrair conferir_lacunas
extrair conferir_poda

conferir_checagem() {
  funcao=$1
  fixture=$2
  # Terceiro argumento: o locale da rodada. Hook e CI sem LANG rodam em C, e ali regex com
  # caractere acentuado se comporta diferente.
  locale=${3:-}
  nome=$(basename "$fixture")
  case "$nome" in
    reprova-*) esperado=1 ;;
    passa-*)   esperado=0 ;;
    *) echo "fixture sem prefixo reprova-/passa-: $fixture" >&2; falhou=$((falhou + 1)); return ;;
  esac
  (
    cd "$fixture" || exit 1
    if [ -n "$locale" ]; then export LC_ALL="$locale"; fi
    falhas=0
    falhar() { falhas=$((falhas + 1)); }
    "$funcao" >/dev/null 2>&1
    exit "$falhas"
  )
  obtido=$?
  if [ "$obtido" -eq "$esperado" ]; then
    passou=$((passou + 1))
  else
    falhou=$((falhou + 1))
    falhas="${falhas}  $funcao, $nome${locale:+ sob LC_ALL=$locale}: esperava sair $esperado, saiu $obtido
"
  fi
}

for f in "$FIXTURES"/lacunas/*; do
  [ -d "$f" ] || continue
  conferir_checagem conferir_lacunas "$f"
  conferir_checagem conferir_lacunas "$f" C
done

for f in "$FIXTURES"/poda/*; do
  [ -d "$f" ] || continue
  conferir_checagem conferir_poda "$f"
  conferir_checagem conferir_poda "$f" C
done

cd "$raiz" || exit 1
else
  printf 'aviso: verificar-documentacao.sh ausente; casos de documentacao pulados\n' >&2
fi

# ------------------------------------------------------------------------------------------------
# Template de feature: o formato novo de `Verificação:` (um item executável por cláusula)
#
# O validador do grafo recusa o template como plano (ele não tem bloco ```plano, de propósito), então
# o caso não passa por ele. Confere por grep: cada AC tem um `Verificação:` de linha própria, seguido
# de um item numerado com comando entre crases, e a contagem de ACs é igual à de `Verificação:`.
TEMPLATE_FEATURE="$raiz/pecas/spec/templates/feature.md"
# No projeto instalado o template fica ao lado deste teste (spec/_fontes/feature.md).
[ -f "$TEMPLATE_FEATURE" ] || TEMPLATE_FEATURE="$(dirname "$0")/feature.md"

verificacao_executavel() {
  acs=$(grep -c '^#### AC-' "$1")
  blocos=$(grep -c '^Verificação:$' "$1")
  executaveis=$(awk '/^Verificação:$/ { p = 1; next } p && NF { if ($0 ~ /^1\. `[^`]+`/) n++; p = 0 } END { print n + 0 }' "$1")
  [ "$acs" -gt 0 ] && [ "$acs" -eq "$blocos" ] && [ "$blocos" -eq "$executaveis" ]
}

conferir_verificacao() {
  if verificacao_executavel "$1"; then
    passou=$((passou + 1))
  else
    falhou=$((falhou + 1))
    falhas="${falhas}  $2
"
  fi
}

# Mutantes: o caso só vale se reprovar o template sem `Verificação:` e o template com o item sem comando.
reprovar_verificacao() {
  if verificacao_executavel "$1"; then
    falhou=$((falhou + 1))
    falhas="${falhas}  $2
"
  else
    passou=$((passou + 1))
  fi
}

if [ -f "$TEMPLATE_FEATURE" ]; then
  conferir_verificacao "$TEMPLATE_FEATURE" "feature.md: cada AC tem Verificação: com item executável, e a contagem bate"

  sem_verificacao=$(mktemp)
  sed '/^Verificação:$/d' "$TEMPLATE_FEATURE" > "$sem_verificacao"
  reprovar_verificacao "$sem_verificacao" "mutante feature.md sem Verificação: passou (deveria reprovar)"

  sem_comando=$(mktemp)
  sed 's/^1\. `\([^`]*\)`$/1. \1/' "$TEMPLATE_FEATURE" > "$sem_comando"
  reprovar_verificacao "$sem_comando" "mutante feature.md com item sem comando passou (deveria reprovar)"
  rm -f "$sem_verificacao" "$sem_comando"
else
  falhou=$((falhou + 1))
  falhas="${falhas}  template feature.md ausente em $TEMPLATE_FEATURE
"
fi

printf '%d caso(s) conferido(s): %d ok, %d falha(s).\n' "$((passou + falhou))" "$passou" "$falhou"

[ "$falhou" -eq 0 ] && exit 0
printf '\n%s' "$falhas"
exit 1
