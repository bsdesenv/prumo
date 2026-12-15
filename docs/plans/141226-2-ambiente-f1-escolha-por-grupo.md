# Ambiente F1: a escolha por grupo, o cenário "só nesta máquina" e a mensagem neutra

> 14/12/2026 · kit `prumo` · arquivo vivo · status: concluído em 15/12/2026 (as tarefas T-2100 a T-2114 entregues; o CI verde nas três células em 0656c97) · devs: 1 ·
> Executa a F1 do parecer `docs/plans/101226-ambiente-fora-do-repositorio.md`, que o dono aprovou em 14/12/2026 ("vamos implementar"). O porquê, os cenários e as rodadas de juízes estão no parecer, e não se repetem aqui.
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado; a contagem de harnesses vai na seção Execução.

pode sair: sim — a F1 está entregue, o portão e as três células do CI estão verdes em 0656c97 e nada resta aberto neste plano.

## Contexto

Hoje o instalador faz duas perguntas técnicas, `ignorar` e `versionar` (`instalador/respostas.py:60-71`), e grava `git.ignorar`, `git.versionar` e `git.trava` no `spec/_fontes/kit.json` (`respostas.py:581`). A lista do que sai do git vem do manifesto (`maquina.json:691-693`). O `docs/` inteiro vai ao `.gitignore`, mesmo no modo `maquina` (`instalador/git.py:69-82`). A trava barra o `docs/` inteiro, pela lista fixa do `pecas/hooks/pre-commit:31-40`. O processo aparece na mensagem de commit: o `T-NNN` (`pecas/spec/SKILL.md:145`) e os rodapés `Plano:`/`Frente:` (`pecas/scripts/frentes/trailer.sh:111-115`). E duas medidas zeram sem avisar quando o plano não está no git: a da linha citada (`pecas/scripts/verificar-plano.sh:556-571`) e o retrabalho da sessão (`pecas/claude/medir-consumo.py:786-833`).

A F1 troca as duas perguntas por uma só, "Onde fica o ambiente de IA deste projeto?", com destino por grupo. Ela entrega o cenário 3 completo e o mapa `T-NNN → sha` local. Quem já instalou não sente nada: um `kit.json` sem `git.destinos` segue o caminho de hoje, byte a byte.

## Fora de escopo

- O cenário 4, o comando `prumo ambiente` e o sobreposto: são da F2. Nesta fase o destino "repositório à parte" fica reservado no modelo e não aparece na tela.
- O kit passa a usar o cenário 4: é a F3.
- As frentes no cenário 4, o envio do mapa, o README da frente lendo o mapa e o prefixo de branch configurável: são da F4 (no cenário 3 as frentes não rodam). O prefixo saiu da F1 porque as frentes só rodam no cenário 1 até a F4. Configurá-lo agora mudaria o molde do prompt (`prompts.sh:164`), e os planos em execução cairiam em "prompt velho".
- Versão, tag e publicação: são do dono.
- Commit deste plano: o dono decide quando.

## Decisões

- **Tomadas pela sessão (delegadas, de baixo risco), em 14/12/2026:**
  - O atalho 4 entra na tela só na F2. A F1 mostra os atalhos 1, 2 e 3 e o "Personalizado". Mostrar uma opção que ainda não funciona seria pior.
  - O prefixo de branch vai para a F4 (ver "Fora de escopo").
  - **A mensagem é neutra quando o grupo "planos e estado" não vai com o projeto.** Isso vale para os atalhos 2 e 3 e para o personalizado. Um `kit.json` sem `git.destinos` mantém a mensagem de hoje.
  - **O vínculo da tarefa com o commit vai pelo ambiente da chamada.** A etapa commita com `PRUMO_TAREFA=T-NNN git commit ...`, e o `post-commit` grava a tarefa no mapa. O registro de hoje não guarda a tarefa ativa (`registro.sh:9-12`), e numa etapa várias tarefas ficam `em-andamento` ao mesmo tempo. Por isso o status do plano não serve.
  - **Os escapes vão pelo ambiente, como o `DOC_OK` de hoje** (`verificar-documentacao.sh:81-85`). Com a mensagem neutra, o escape do `spec-acompanha` é `SPEC_OK="<motivo>"`, e o motivo fica gravado no `<git-common-dir>/prumo/escapes`.
  - **A guarda do safety-net cobre o `git commit` do agente, não o push.** Um commit que passou pelas duas guardas não carrega marca. O push de commit feito à mão fica com o hook, que só barra acidente (`safety-net.sh:1128`).
  - **A trava só soma** (juiz de trava, BLOQUEIA, 14/12/2026). O `NAO_VERSIONAR` é a lista fixa de hoje mais o `git.fora`. O que vai com o projeto sai da lista só pelos canais que já existem: o instalador põe no `liberar` os caminhos exatos dos grupos `projeto` e tira só os que ele mesmo pôs, registrados em `git.somado` (o `liberar` e o `versionar_apesar` também recebem entradas do dev pela migração, e o `_mesclar` troca a lista inteira); uma entrada igual que o dev já tinha antes da primeira escrita fica; o `docs/plans/`, que não está na lista fixa (lá está `docs/`, e o `liberar` só tira igualdade exata, `pre-commit:86-92`), vai ao `versionar_apesar`, que aceita pasta e é exato (`:122`). O `docs/` nunca vai ao `liberar`, porque liberaria mais que o grupo. A única retirada nova é trocar `docs/` por `docs/plans/`, e só quando o `fora` é uma lista válida, não vazia, com `docs/plans/` dentro. Com JSON inválido ou tipo errado, vale a lista fixa.
  - **Com `git.destinos`, ele manda.** Quem grava `destinos` apaga o `ignorar` e o `versionar` legados do bloco `git`, e quem grava `ignorar`/`versionar` apaga `destinos`, `fora` e `mensagem`. Nunca ficam as duas formas juntas.
  - **A combinação "spec só na máquina com os planos no projeto" é recusada.** O `spec/` barrado barraria o `spec/estado.md`, e o hook não tem exceção.
  - **A guarda lê a mensagem até a tesoura, com as linhas `#`** (com `-m`, o git as grava). Revert, cherry-pick e merge ficam isentos, e o escape é `MENSAGEM_OK="<motivo>"` pelo ambiente, gravado em `prumo/escapes`. Uma guarda sem escape empurraria o dev para o `--no-verify`, que derruba também o `pre-commit`.
- **Os nomes da tela:** os da QF-001 do parecer. O atalho 2 leva o nome do cenário 2 do parecer: "A spec junto, o resto só nesta máquina".
- **Antes de aprovar:** o `141226-consumo-tres-melhorias` foi arquivado em 14/12/2026, com o ok do dono, porque só um plano fica ativo por vez e os itens abertos dele dependem de medição futura.

## Histórias

### US-2100 — Escolher onde fica cada parte do ambiente

Como `quem instala o prumo`, quero responder uma pergunta só sobre onde fica o ambiente de IA, com destino por grupo, para que nada do que o kit gera ande com o código sem eu escolher.

#### AC-2100 — Os grupos, os atalhos e as linhas saem de uma fonte só

- **Dado** os grupos do manifesto: spec (`spec/` sem o estado), planos e estado (`docs/plans/` e `spec/estado.md`), configuração do agente (`.claude`, `.opencode`, `.mcp.json`, `opencode.json`) e instruções (`CLAUDE.md`, `AGENTS.md`)
- **Quando** o `instalador/destinos.py` recebe um atalho (`junto`, `spec` ou `maquina`) ou um destino por grupo (`projeto` ou `maquina`)
- **Então** ele devolve as linhas do `info/exclude`, a lista `fora` (o que a trava barra) e a `mensagem` (`neutra` quando "planos e estado" não é `projeto`; senão, `kit`)
- **E** nenhuma linha vai ao `.gitignore`, e o `docs/` fora de `docs/plans/` não é tocado
- **E** com spec `projeto` e planos `maquina`, o `spec/estado.md` sai do git e o resto da `spec/` não sai; spec `maquina` com planos `projeto` é recusada com a mensagem
- **E** os caminhos dos grupos `projeto` vão ao `liberar` (o `docs/plans/` ao `versionar_apesar`), e os de `maquina` ao `fora`
- **E** uma combinação legada (`ignorar`, `versionar`, `trava`, `liberar`) devolve o atalho equivalente ou o rótulo "Personalizado: <o que vai aonde>", sem gravar nada

Verificação:
1. `python3 tests/destinos.test.py` (o caso da cláusula 1)
2. `python3 tests/destinos.test.py` (o caso da cláusula 2)
3. `python3 tests/destinos.test.py` (o caso da cláusula 3)
4. `python3 tests/destinos.test.py` (o caso da cláusula 4)
5. `python3 tests/destinos.test.py` (o caso da cláusula 5)

#### AC-2101 — Quem já instalou não sente nada

- **Dado** cada combinação de hoje: `ignorar` (maquina, time, nao) × `versionar` (nenhum, spec, docs, ambos) × `trava` (sim, nao), mais um `kit.json` com as listas migradas do `pre-commit` (`liberar`, `naoversionar`)
- **Quando** se instala com o código de antes da F1, e depois se reinstala e se roda o `atualizar` com o código da F1
- **Então** o `info/exclude`, o `.gitignore`, o `core.hooksPath`, o conjunto de caminhos que o `pre-commit` recusa e o `kit.json` ficam idênticos, byte a byte

Verificação:
1. `python3 tests/igualdade-escolhas.test.py` (o caso: o info/exclude, o .gitignore, o core.hooksPath, o conjunto de caminhos que o pre-commit recusa e o…)

#### AC-2102 — O instalador aplica o destino por grupo

- **Dado** um `kit.json` com `git.destinos`
- **Quando** o instalar roda
- **Então** o `info/exclude` recebe as linhas do `destinos.py`, o `.gitignore` não ganha linha, e as linhas que o kit escreveu pela escolha anterior saem (a regra de `git.py:153-164`)
- **E** um caminho já rastreado que passa a ficar fora vira a pendência `git rm --cached` de hoje (`git.py:192-201`)

Verificação:
1. `python3 tests/instalar-git.test.py` (o caso: o info/exclude recebe as linhas do destinos.py, o .gitignore não ganha linha, e as linhas que o kit…)
2. `python3 tests/instalar-git.test.py` (o caso: um caminho já rastreado que passa a ficar fora vira a pendência git rm --cached de hoje (git.py:192-201))

#### AC-2103 — A trava soma o que fica fora e nunca afrouxa

- **Dado** `git.fora` e `git.liberar` gravados pelo instalador
- **Quando** o `pre-commit` monta o `NAO_VERSIONAR`
- **Então** a lista é a fixa de hoje mais o `git.fora`, com o `liberar`, o `naoversionar` e o `versionar_apesar` aplicados como hoje
- **E** com `docs/plans/` no `fora`, o `docs/` da lista fixa vira `docs/plans/`, e um arquivo em `docs/` fora de `docs/plans/` passa
- **E** um `fora` string, parcial, vazio ou com JSON inválido não tira nada da lista fixa
- **E** sem `git.fora`, a lista fixa de hoje vale

Verificação:
1. `bash pecas/hooks/versionamento.test.sh` (o caso: lista fixa mais fora, com liberar, naoversionar e versionar_apesar)
2. `bash pecas/hooks/versionamento.test.sh` (o caso: docs/plans/ no fora troca docs/ por docs/plans/, e docs/LEIA.md passa)
3. `bash pecas/hooks/versionamento.test.sh` (o caso de mutação: fora string, parcial, vazio e JSON inválido não afrouxam)
4. `bash pecas/hooks/versionamento.test.sh` (o caso: sem fora, a lista fixa)

#### AC-2104 — Uma pergunta só, na tela e nas flags

- **Dado** a instalação no terminal, ou as flags `--ambiente junto|spec|maquina` e `--destino <grupo>=<projeto|maquina>`
- **Quando** a pessoa escolhe
- **Então** a tela pergunta "Onde fica o ambiente de IA deste projeto?" com os três atalhos e o "Personalizado". Embaixo de cada um, em linguagem simples: o que entra nos commits, o que a equipe vê e se serve para frentes com outro dev
- **E** o `kit.json` recebe `git.destinos`, `git.fora` e `git.mensagem`
- **E** as flags `--ignorar` e `--versionar` seguem valendo como hoje e não gravam `git.destinos`
- **E** um `kit.json` legado aparece como o atalho equivalente ou "Personalizado: ...", e não é regravado

Verificação:
1. `python3 tests/instalar.test.py` (o caso: a tela pergunta "Onde fica o ambiente de IA deste projeto?" com os três atalhos e o "Personalizado".…)
2. `python3 tests/instalar-cli.test.py` (o caso: o kit.json recebe git.destinos, git.fora e git.mensagem)
3. `python3 tests/instalar-cli.test.py` (o caso: as flags --ignorar e --versionar seguem valendo como hoje e não gravam git.destinos)
4. `python3 tests/instalar.test.py` (o caso: um kit.json legado aparece como o atalho equivalente ou "Personalizado: ...", e não é regravado)

#### AC-2105 — Trocar depois mostra antes o que acontece, e o remover desfaz

- **Dado** um projeto instalado com o atalho 1
- **Quando** `atualizar --escolhas` troca para o 3
- **Então** antes de aplicar, a tela diz que os arquivos do ambiente saem do índice e que esse commit aparece no histórico do projeto
- **E** o `remover` tira do `info/exclude` as linhas que o `destinos.py` escreveu

Verificação:
1. `python3 tests/escolhas.test.py` (o caso: antes de aplicar, a tela diz que os arquivos do ambiente saem do índice e que esse commit aparece no…)
2. `python3 tests/remocao.test.py` (o caso: o remover tira do info/exclude as linhas que o destinos.py escreveu)

### US-2101 — O commit não carrega o processo

Como `dev numa instituição`, quero que, com os planos fora do projeto, nenhum commit carregue marca do kit, para que o histórico do projeto não exponha o processo.

#### AC-2106 — O hook recusa a marca, e o escape vai pelo ambiente

- **Dado** `git.mensagem` `neutra`
- **Quando** um commit traz `Plano:`, `Frente:`, `Spec-OK:` ou `Doc-OK:`, ou um `T-NNN` em qualquer parte da mensagem
- **Então** o `commit-msg` recusa e diz o motivo, e o `frente-trailer` não roda
- **E** o `spec-acompanha` aceita o escape `SPEC_OK="<motivo>"` com 10 caracteres ou mais e grava o motivo em `<git-common-dir>/prumo/escapes`
- **E** a guarda lê a mensagem até a linha da tesoura do `commit -v`, com as linhas `#` (com `-m`, o git as grava no histórico), usa a fronteira de `trailer.sh:55` para o `T-NNN`, isenta revert, cherry-pick e merge (pelo `REVERT_HEAD`, `CHERRY_PICK_HEAD` e `MERGE_HEAD`, lidos por `git rev-parse --git-path`, por causa de worktree), e aceita o escape `MENSAGEM_OK="<motivo>"` com 10 caracteres ou mais, gravado em `prumo/escapes`; sem conseguir gravar, recusa
- **E** com `git.mensagem` `kit` ou ausente, tudo segue como hoje

Verificação:
1. `bash pecas/hooks/mensagem-neutra.test.sh` (o caso: as quatro marcas e o T-NNN recusados, e o frente-trailer não roda)
2. `bash pecas/hooks/mensagem-neutra.test.sh` (o caso: SPEC_OK com 10 caracteres passa e grava, com 9 recusa)
3. `bash pecas/hooks/mensagem-neutra.test.sh` (os casos: T-NNN numa linha # do -m é recusado, a linha da tesoura vinda do -m não esconde a marca que vem depois, MT-103 passa, revert e cherry-pick -x passam, MENSAGEM_OK grava e passa, escapes sem escrita recusa)
4. `bash pecas/hooks/mensagem-neutra.test.sh` (o caso: kit ou ausente, como hoje)

#### AC-2107 — O safety-net barra o acidente no commit do agente

- **Dado** um projeto (não a cópia do kit) com `git.mensagem` `neutra`
- **Quando** o agente roda `git commit` com `-m` ou `-F` cuja mensagem tem uma marca do AC-2106
- **Então** o safety-net recusa, com a mensagem que diz o que tirar
- **E** `PRUMO_TAREFA=T-NNN git commit -m "<neutra>"` passa, e uma mensagem que hoje passa sem o prefixo segue passando com ele
- **E** a busca é só nos valores de `-m`, `--message` e `-F <arquivo>`, em qualquer posição do valor; o heredoc e o `-F -` ficam só com o hook (declarado na doc), e um `kit.json` ilegível vale como "não neutra"
- **E** sem `neutra`, nada muda

Verificação:
1. `bash pecas/claude/hooks/safety-net.test.sh` (o caso: marca no -m e no -F recusada com a mensagem nova)
2. `bash pecas/claude/hooks/safety-net.test.sh` (os casos: com PRUMO_TAREFA, e com dois prefixos, passa; a mensagem que passa sem prefixo passa com ele; prefixo com comando da blacklist segue bloqueado, também com aspa escapada e com $'..')
3. `bash pecas/claude/hooks/safety-net.test.sh` (os casos: marca no meio do -m com quebra de linha, -m colado, --message=, kit.json ilegível)
4. `node pecas/opencode/plugins/safety-net.test.mjs` (o caso: as fixtures novas valem no plugin, que chama o mesmo safety-net.sh)

#### AC-2108 — O aviso quando o hook do kit não está ligado

- **Dado** `git.mensagem` `neutra` e um `core.hooksPath` que não é `spec/_fontes/hooks` (o husky, por exemplo)
- **Quando** a resposta fecha
- **Então** o `aviso-travas` diz que a guarda da mensagem só vale pelo safety-net, e como religar

Verificação:
1. `python3 pecas/claude/hooks/aviso-travas.test.py` (o caso: o aviso-travas diz que a guarda da mensagem só vale pelo safety-net, e como religar)

### US-2102 — A tarefa continua ligada ao commit, sem a mensagem

Como `mantenedor do kit`, quero o vínculo `T-NNN → sha` num mapa local, para que o medidor e as checagens não zerem sem avisar quando a mensagem é neutra.

#### AC-2109 — O mapa local acompanha o commit e o rebase

- **Dado** `git.mensagem` `neutra`
- **Quando** `PRUMO_TAREFA=T-2100 git commit` roda
- **Então** o `post-commit` grava `T-2100<TAB><sha>` em `<git-common-dir>/prumo/mapa`
- **E** sem `PRUMO_TAREFA`, avisa que o commit ficou sem tarefa e não grava; durante um rebase (pasta `rebase-merge` ou `rebase-apply`, por `git rev-parse --git-path`) não avisa, e no revert e no cherry-pick limpos o aviso sai (é só aviso)
- **E** depois de um `rebase` ou de um `commit --amend`, o `post-rewrite` troca o sha antigo pelo novo
- **E** no `commit --amend` com `PRUMO_TAREFA`, a linha não duplica (deduplica por tarefa e sha), e dois worktrees que gravam juntos não perdem linha (lock)
- **E** com `git.mensagem` `kit`, nenhum dos dois grava nada

Verificação:
1. `bash pecas/hooks/mapa.test.sh` (o caso: PRUMO_TAREFA grava a linha)
2. `bash pecas/hooks/mapa.test.sh` (o caso: sem a variável, o aviso, nada gravado, e sem aviso durante o rebase)
3. `bash pecas/hooks/mapa.test.sh` (o caso: rebase e amend trocam o sha)
4. `bash pecas/hooks/mapa.test.sh` (os casos: amend sem duplicar e dois worktrees com lock)
5. `bash pecas/hooks/mapa.test.sh` (o caso: mensagem kit não grava)

#### AC-2110 — O medidor lê o mapa e diz quando não mede

- **Dado** a mensagem neutra e commits ligados pelo mapa
- **Quando** o `medir-consumo.py --sessao` roda
- **Então** o retrabalho da sessão conta os commits pelo mapa
- **E** sem mapa ou sem entrada, a linha diz "não medido" com o motivo, em vez de zerar

Verificação:
1. `python3 pecas/claude/medir-consumo.test.py` (o caso: o retrabalho da sessão conta os commits pelo mapa)
2. `python3 pecas/claude/medir-consumo.test.py` (o caso: sem mapa ou sem entrada, a linha diz "não medido" com o motivo, em vez de zerar)

#### AC-2111 — A linha citada e o fechamento dizem quando o plano está fora do git

- **Dado** um plano fora do git do projeto (não rastreado e ignorado: `git ls-files --error-unmatch` falha e `git check-ignore` casa)
- **Quando** o `verificar-plano.sh` confere a linha citada
- **Então** sai um AVISO só: "linha citada não conferida: o plano não está no git"
- **E** o `pode-sair`, que hoje pula o plano sem commit no intervalo (`pode-sair.sh:90`), lê a linha `pode sair` da árvore desse plano e soma o aviso "mudança desde a tag não conferida: o plano não está no git"; o ramo do plano rastreado fica intacto, e um plano rastreado e parado desde a tag segue pulado

Verificação:
1. `sh pecas/scripts/verificar.test.sh` (o caso: plano fora do git com linha citada dá um AVISO só)
2. `sh pecas/scripts/frentes/frentes.test.sh` (os casos: plano fora do git lido da árvore com o aviso; plano rastreado e parado segue pulado)

#### AC-2112 — A documentação diz o que muda e o que se perde

- **Dado** a F1 entregue
- **Quando** se lê o README e a DOCUMENTACAO
- **Então** o README traz a pergunta única em linguagem simples
- **E** a DOCUMENTACAO traz os grupos, os destinos, a mensagem neutra, o `PRUMO_TAREFA`, o `SPEC_OK`, o mapa, e o aviso de que `git clean -x` e `git stash -a` apagam ou recolhem o ambiente ignorado e que um worktree novo não o traz
- **E** a `SKILL.md` e as três cópias do `etapa.md` dizem que o commit vai com `PRUMO_TAREFA=T-NNN`, que o `T-NNN` e o `Spec-OK:` só entram na mensagem quando ela não é neutra (com ela, o `SPEC_OK` pelo ambiente), e que o título e a descrição da MR e o nome do branch não levam marca do kit

Verificação:
1. `python3 tests/doc-ambiente.test.py` (o caso: a pergunta única no README)
2. `python3 tests/doc-ambiente.test.py` (o caso: os termos na DOCUMENTACAO, com os avisos de git clean -x, git stash -a e worktree)
3. `python3 tests/doc-ambiente.test.py` (o caso: as três cópias do etapa.md com a mesma linha nova, e a regra da MR e do branch na SKILL.md)

## Notas técnicas

- **O contrato `Destinos` (T-2100).** Ele mora em `instalador/destinos.py` e tem estes nomes: os ids dos grupos (`spec`, `planos`, `agente`, `instrucoes`), `GRUPOS_PADRAO` (id → caminhos, o mesmo da chave `grupos` do manifesto), `ATALHOS` (`junto`, `spec`, `maquina`; o `aparte` fica reservado e não é listado), `ROTULOS` (os nomes da tela), `linhas_exclude(destinos, grupos)`, `fora(destinos, grupos)`, `liberar(destinos, grupos)` (devolve o `liberar` e o `versionar_apesar`), `todas_as_linhas(grupos)` (para o remover), `mensagem(destinos)`, `do_legado(ignorar, versionar, trava, liberar)` e `rotulo(destinos)`. Os grupos vêm do manifesto, numa chave nova `grupos` do `maquina.json`, ao lado de `ignorar` (`:691-693`). No `kit.json`, o bloco `git` ganha três chaves: `destinos` (`{grupo: destino}`), `fora` (a lista de caminhos) e `mensagem` (`kit` ou `neutra`). O instalador soma ao `liberar` os caminhos dos grupos `projeto`. O `pre-commit` lê `fora` e só soma. O `commit-msg`, o safety-net, o `aviso-travas`, o `post-commit` e o medidor leem `mensagem`.
- **O contrato `MapaTarefas` (T-2104).** É um arquivo por repositório, `$(git rev-parse --git-common-dir)/prumo/mapa`, com uma linha `T-NNN<TAB><sha completo>` por commit, sem histórico. O `post-rewrite` lê do stdin os pares `antigo novo` (o formato do git) e reescreve o arquivo por `mktemp` e mv, sob um lock `mkdir` em `prumo/mapa.lock`, porque os worktrees do mesmo repositório dividem o `git-common-dir`. A linha se deduplica por tarefa e sha: no `commit --amend`, o `post-commit` roda antes do `post-rewrite` (provado pelo juiz de trava).
- **O gabarito de igualdade (T-2101)** se grava com o código de antes da F1. Por isso a T-2102 e a T-2103 dependem dele. A combinação legada roda o instalar real numa pasta temporária, como o `tests/instalar.test.py:532-537`.
- **Os hooks novos** entram no manifesto, com `origem` e `destino`, como o `frente-trailer` (`maquina.json:468-469`). A T-2104 faz isso depois da T-2100, que também edita o `maquina.json`. O `GANCHOS` do `aviso-travas.py:30` ganha os dois (T-2107): sem `+x`, o `post-commit` sumiria calado.
- O `testar.sh` acha todo `*.test.py` e `*.test.sh` sozinho (`testar.sh:44`). Os testes novos não precisam de registro.

## Suposições

| ID | Suposição | Status | Resolução |
|---|---|---|---|
| ASM-2100 | Uma variável de ambiente no comando `git commit` chega ao `post-commit` | confirmada | juiz de trava, 14/12/2026, em cópia |
| ASM-2101 | O safety-net lê o `-m` de um `git commit` com prefixo de ambiente (`VAR=x git commit`) | confirmada, com ressalva | o `tokens()` trata o prefixo (`safety-net.sh:953`), mas o `allow_simple` de `:1321` não casa com ele: a T-2106 soma a entrada |

## Perguntas em aberto

Nenhuma pergunta para o dono. As decisões que sobram para o executor estão em `decidir:`.

## Grafo de execução

```plano
limite: 3
devs: 1
justificativa: os contratos Destinos e MapaTarefas e o gabarito de igualdade abrem a fase; o resto se apoia neles em arquivos disjuntos; 3 por etapa é o que a revisão aguenta com hook, instalador e safety-net mexidos juntos

### T-2100 — Os grupos e o módulo de destinos [concluida]
- refs: AC-2100
- depende: -
- escreve: maquina.json, instalador/destinos.py, tests/destinos.test.py
- possui: Destinos
- le: -
- contexto: maquina.json:691-693 (ignorar); instalador/git.py:19-22 (VERSIONADOS) e :69-82 (_alvos, a regra legada que do_legado espelha); pecas/hooks/pre-commit:31-40 e :92-98 (a lista fixa e o liberar, que o atalho junto usa); o contrato Destinos e as decisões "A trava só soma" e "combinação recusada" no plano
- prova: ANTES, tests/destinos.test.py não existe; DEPOIS, os três atalhos devolvem as linhas, o fora, o liberar e a mensagem esperados, nenhuma linha vai ao .gitignore, spec projeto com planos maquina tira só o spec/estado.md, spec maquina com planos projeto é recusada, as 24 combinações legadas (12 pares de ignorar e versionar, com trava sim e não) e o caso com liberar devolvem atalho ou rótulo Personalizado sem gravar, e o atalho spec tem o rótulo "A spec junto, o resto só nesta máquina"
- verifica: python3 tests/destinos.test.py && python3 tests/manifesto.test.py
- executor: mecanico

### T-2101 — O gabarito de igualdade com o código de hoje [concluida]
- refs: AC-2101
- depende: -
- escreve: tests/igualdade-escolhas.test.py, tests/fixtures/igualdade/
- possui: -
- le: -
- contexto: tests/instalar.test.py:532-537 e :585-606 (instalar real em pasta temporária com ignorar, versionar e trava); o instalar.py --etapa ignorar grava exclude, .gitignore, hooksPath e kit.json, mas não copia os hooks: o teste copia pecas/hooks/pre-commit para spec/_fontes/hooks e mede a recusa commitando um arquivo de cada caminho candidato num repositório de prova com o hook ligado; pecas/hooks/pre-commit:31-40 e :56-98; instalador/borda/migracao.py:54-65 (as listas migradas)
- prova: ANTES, a pasta de gabarito não existe; DEPOIS, o teste grava (com --gravar) um gabarito por combinação (as 24, mais as listas migradas), com o exclude, o .gitignore, o core.hooksPath, os caminhos recusados pelo pre-commit e o kit.json, e sem --gravar reinstala, roda o atualizar e compara, saindo 0 no código de hoje; um byte trocado num gabarito faz o teste falhar (mutação)
- verifica: python3 tests/igualdade-escolhas.test.py
- executor: mecanico

### T-2102 — O git.py aplica o destino por grupo [concluida]
- refs: AC-2102
- depende: T-2100, T-2101
- motivo_depende: T-2101 grava o gabarito com o git.py de antes da mudança
- escreve: instalador/git.py, tests/instalar-git.test.py
- possui: -
- le: Destinos
- contexto: instalador/git.py:110-210 (_ignorar), :153-164 (remove o que a escolha anterior escrevia), :192-201 (pendência do rastreado); tests/instalar-git.test.py:254-296 (gravar_kit)
- prova: ANTES, o caso com git.destinos escreve docs/ no .gitignore; DEPOIS, só o info/exclude recebe as linhas do destinos.py, o .gitignore fica como estava, a troca de legado para destinos tira as linhas antigas do kit, e o rastreado vira a pendência git rm --cached; python3 tests/igualdade-escolhas.test.py segue verde
- verifica: python3 tests/instalar-git.test.py && python3 tests/igualdade-escolhas.test.py
- executor: mecanico

### T-2103 — A trava lê o git.fora [concluida]
- refs: AC-2103
- depende: T-2100, T-2101
- motivo_depende: T-2101 grava o gabarito com o pre-commit de antes da mudança
- escreve: pecas/hooks/pre-commit, pecas/hooks/versionamento.test.sh
- possui: -
- le: Destinos
- contexto: pecas/hooks/pre-commit:31-40 (lista fixa: o array NAO_VERSIONAR=( fica como está, porque tests/atualizar-ajustes.test.py:91-128 o lê), :56-98 (json_git, lista_git, liberar, naoversionar, versionar_apesar; o json_git aceita string e lista parcial em :75-80, e não distingue [] de ausente); a decisão "A trava só soma" no plano; versionamento.test.sh:293 (o caso de JSON inválido, a seguir)
- prova: ANTES, docs/LEIA.md é recusado com docs/plans/ no fora; DEPOIS, a lista é a fixa mais o fora, com liberar, naoversionar e versionar_apesar aplicados; docs/plans/ no fora troca docs/ por docs/plans/, e docs/LEIA.md passa e docs/plans/x.md é recusado; mutação: fora string, parcial, vazio e JSON inválido não tiram nada da lista fixa; sem fora, a lista fixa; o gabarito de igualdade segue verde
- verifica: bash pecas/hooks/versionamento.test.sh && python3 tests/igualdade-escolhas.test.py
- executor: mecanico

### T-2104 — O mapa local da tarefa [concluida]
- refs: AC-2109
- depende: T-2100
- motivo_depende: as duas escrevem o maquina.json; esta soma as entradas dos hooks novos depois da chave grupos
- escreve: pecas/hooks/post-commit, pecas/hooks/post-rewrite, pecas/hooks/mapa.test.sh, maquina.json
- possui: MapaTarefas
- le: -
- contexto: maquina.json:468-469 (a entrada do frente-trailer, a seguir); pecas/scripts/frentes/registro.sh:85 (rev-parse --git-path); o contrato MapaTarefas em Notas técnicas (mktemp, lock mkdir, deduplicar por tarefa e sha; o aviso sem tarefa some só durante o rebase e o git am, detectados pelas pastas rebase-merge e rebase-apply por git rev-parse --path-format=absolute --git-path; o REBASE_HEAD não serve, provado pelo juiz); um post-commit ou post-rewrite que sai diferente de 0 não desfaz o commit (provado), mas o hook sai 0 sempre
- prova: ANTES, os hooks não existem; DEPOIS, com mensagem neutra o commit com PRUMO_TAREFA=T-2100 grava a linha no mapa, sem a variável sai o aviso e nada é gravado, durante o rebase o aviso não sai, depois de um rebase e de um amend o sha antigo some e o novo aparece sem linha duplicada, dois worktrees gravando juntos não perdem linha, e com mensagem kit nada é gravado; o manifesto segue válido
- verifica: bash pecas/hooks/mapa.test.sh && python3 tests/manifesto.test.py
- executor: pleno
- decidir: pergunta: o post-commit lê o git.mensagem pelo mesmo json_git do pre-commit (copiado) | por um leitor comum em spec/_fontes/hooks que os dois chamam

### T-2105 — O commit-msg na mensagem neutra [concluida]
- refs: AC-2106
- depende: T-2100
- escreve: pecas/hooks/commit-msg, pecas/hooks/spec-acompanha, pecas/hooks/mensagem-neutra.test.sh
- possui: -
- le: Destinos
- contexto: pecas/hooks/commit-msg:21-29 (Co-Authored-By e frente-trailer), :38 (spec-acompanha); pecas/hooks/spec-acompanha:80-91 (mensagem_limpa: a guarda nova não a usa, porque com -m o git grava as linhas #; ela corta só a partir da linha da tesoura), :55 (MOTIVO_MINIMO), :158-163 (o escape Spec-OK), :195-201 (a mensagem); pecas/scripts/frentes/trailer.sh:55 (a fronteira do T-NNN, que não casa MT-103); pecas/scripts/verificar-documentacao.sh:81-85 (o DOC_OK, o modelo do SPEC_OK e do MENSAGEM_OK, que valem só com mensagem neutra e recusam quando não conseguem gravar prumo/escapes); os *_HEAD por git rev-parse --git-path
- prova: ANTES, um commit com T-2100 no corpo passa com mensagem neutra; DEPOIS, Plano:, Frente:, Spec-OK:, Doc-OK: e T-NNN são recusados com o motivo, também numa linha # vinda do -m, MT-103 passa, o revert e o cherry-pick com conflito resolvido passam, o frente-trailer não roda, SPEC_OK e MENSAGEM_OK com 10 caracteres ou mais passam e gravam em prumo/escapes, com 9 recusam, e sem poder gravar escapes recusam; com mensagem kit ou ausente, os casos de hoje do versionamento.test.sh seguem verdes
- verifica: bash pecas/hooks/mensagem-neutra.test.sh && bash pecas/hooks/versionamento.test.sh
- executor: mecanico

### T-2106 — O safety-net barra a marca no commit do agente [concluida]
- refs: AC-2107
- depende: T-2100
- escreve: pecas/claude/hooks/safety-net.sh, pecas/claude/hooks/safety-net.fixtures.txt, pecas/claude/hooks/safety-net.test.sh
- possui: -
- le: Destinos
- contexto: pecas/claude/hooks/safety-net.sh:851-858 (copia_do_kit), :918-925 (tokens troca a quebra de linha por " ; ", então a marca não fica em início de linha), :953 (ATRIBUICAO: o prefixo de ambiente), :1124-1146 (motivo_git), :1207 (erro interno bloqueia: o kit.json ilegível vira "não neutra" antes disso), :1321 (allow_simple ancorado em "git commit "; nenhuma entrada nova com glob: um * no meio casaria "prumo_tarefa=t-1 <comando destrutivo> git commit", provado pelo juiz; em vez disso, os prefixos de atribuição das variáveis do kit no começo do comando, PRUMO_TAREFA, SPEC_OK, MENSAGEM_OK e DOC_OK, saem só com valor de alfabeto fechado: sem aspas [A-Za-z0-9_.,:@%+=/-]*, entre aspas duplas [A-Za-z0-9 _.,:@%+=/-]* (sem barra invertida, $ nem crase), entre aspas simples [^']*; fora disso nada sai e o comando segue como hoje (o valor com aspa escapada ou $'..' escondia um comando da blacklist, provado pelo juiz). A retirada fica depois do is_chained (:1300) e antes do case de :1311, e o texto retirado alimenta só esse case e o de :1334; o ANALISADO e o ANALISADO_LOWER (:1240-1242), que alimentam a blacklist, o conferir_intocavel e o conferir_kit, e o CHAINED seguem sobre o texto original; o tokens() (:917) não muda), :1367 (a blacklist que hoje pega a mensagem com prefixo); safety-net.test.sh:924 (o formato de caso de comando); pecas/opencode/plugins/safety-net.test.mjs:6-7 e :91 (lê as mesmas fixtures e chama o mesmo safety-net.sh)
- prova: ANTES, git commit -m "feat: x (T-2100)" passa num projeto com mensagem neutra, e PRUMO_TAREFA=T-2100 git commit -m "docs: explica <comando da blacklist>" é bloqueado; DEPOIS, a marca em qualquer posição do valor de -m, --message=, -m colado e -F <arquivo> é recusada com a mensagem nova, PRUMO_TAREFA=T-2100 git commit -m "feat: x" e PRUMO_TAREFA=T-2100 SPEC_OK="motivo longo" git commit -m "feat: x" passam, a mensagem que passa sem prefixo passa com ele, e (mutação) prefixo do kit seguido de um comando da blacklist e de git commit segue bloqueado, também com aspa escapada no valor e com a forma $'..'; o kit.json ilegível vale como não neutra; sem neutra e na cópia do kit nada muda; as fixtures de hoje seguem verdes no .sh e no plugin
- verifica: bash pecas/claude/hooks/safety-net.test.sh && node pecas/opencode/plugins/safety-net.test.mjs
- executor: pleno
- decidir: trava: a retirada dos prefixos do kit antes da avaliação, sem abrir caminho para outro comando passar por eles nem para a mensagem escapar pela forma de citar (aspas, quebra de linha, -m colado, --message=)

### T-2107 — O aviso do hook desligado [concluida]
- refs: AC-2108
- depende: T-2100
- escreve: pecas/claude/hooks/aviso-travas.py, pecas/claude/hooks/aviso-travas.test.py
- possui: -
- le: Destinos
- contexto: pecas/claude/hooks/aviso-travas.py:30 (GANCHOS: somar post-commit e post-rewrite), :45-48 (a frase "trava de commit desligada", que já dispara com o husky: a nova não a duplica, só diz que a guarda da mensagem vale só pelo safety-net), :91-107 (o problemas do trava_de_commit, no Stop e no SessionStart); instalador/git.py:19 (HOOKS_PATH)
- prova: ANTES, nenhuma frase com mensagem neutra e hooksPath .husky/_; DEPOIS, a frase diz que a guarda da mensagem só vale pelo safety-net e o comando para religar; com hooksPath do kit ou sem neutra, nada aparece
- verifica: python3 pecas/claude/hooks/aviso-travas.test.py
- executor: mecanico

### T-2108 — O medidor lê o mapa [concluida]
- refs: AC-2110
- depende: T-2104
- escreve: pecas/claude/medir-consumo.py, pecas/claude/medir-consumo.test.py
- possui: -
- le: MapaTarefas
- contexto: pecas/claude/medir-consumo.py:786-814 (historico: as tarefas pelo assunto e pelo corpo), :821-833 (retrabalho com --sessao), :80 (sem_entrega, o modelo do aviso); medir-consumo.test.py:803-831 (o caso de retrabalho da sessão e a mutação)
- prova: ANTES, com mensagem neutra o retrabalho da sessão sai sem os commits; DEPOIS, os commits entram pelo mapa, e sem mapa ou sem entrada a linha diz "não medido" com o motivo; com mensagem kit, o resultado de hoje
- verifica: python3 pecas/claude/medir-consumo.test.py
- executor: pleno
- decidir: pergunta: o mapa só completa o que a mensagem não traz (as duas fontes somadas) | com mensagem neutra o mapa é a única fonte

### T-2109 — A linha citada e o pode-sair com o plano fora do git [concluida]
- refs: AC-2111
- depende: -
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh, pecas/scripts/frentes/pode-sair.sh, pecas/scripts/frentes/frentes.test.sh
- possui: -
- le: -
- contexto: pecas/scripts/verificar-plano.sh:556-592 (commit_plano e confere_linhas_citadas; o plano sem commit dá commit_plano vazio e a checagem cala); pecas/scripts/verificar.test.sh:979-997 (o caso linha-citada-defasada); pecas/scripts/frentes/pode-sair.sh:17-18 e :59-93 (hoje o plano sem commit no intervalo é pulado, :90; o ramo com commit fica intacto, e o ramo novo só vale para o plano fora do git, detectado por git ls-files --error-unmatch e git check-ignore, nunca por falha do git); frentes.test.sh:1251-1348 (os casos do pode-sair)
- prova: ANTES, o plano fora do git com linha citada não dá AVISO nenhum, e o pode-sair o pula calado; DEPOIS, sai um AVISO só, "linha citada não conferida: o plano não está no git", e o plano rastreado segue como hoje; o pode-sair lê a linha pode sair da árvore do plano fora do git e soma o aviso "mudança desde a tag não conferida: o plano não está no git", e o plano rastreado e parado desde a tag segue pulado
- verifica: sh pecas/scripts/verificar.test.sh && sh pecas/scripts/frentes/frentes.test.sh
- executor: mecanico

### T-2110 — A resposta e as flags do ambiente [concluida]
- refs: AC-2104
- depende: T-2100, T-2101
- motivo_depende: a T-2101 grava o gabarito com o respostas.py e o acoes.py de antes da mudança
- escreve: instalador/respostas.py, instalador/acoes.py, instalar.py, tests/instalar-cli.test.py
- possui: -
- le: Destinos
- contexto: instalador/respostas.py:35-75 (as opções, os textos e o RECOMENDADO_GIT), :297-319 (reconfigurar: o gravado vira padrão), :560-586 (o que se grava); instalador/acoes.py:63 e :150-168 (SUBCHAVES e _mesclar: a chave git mescla chave a chave, então apagar as irmãs pede mudança aqui); instalar.py:55-58 (as flags de hoje); tests/instalar-cli.test.py:743-747 (as flags chegam ao kit.json); a decisão "Com git.destinos, ele manda" no plano
- prova: ANTES, --ambiente não existe; DEPOIS, --ambiente maquina grava git.destinos, git.fora e git.mensagem neutra e apaga git.ignorar e git.versionar, --ambiente junto soma ao liberar (e o docs/plans/ ao versionar_apesar) os caminhos dos grupos e os registra em git.somado, --destino planos=projeto com --ambiente spec troca só aquele grupo, --ignorar e --versionar depois de um --ambiente apagam destinos, fora e mensagem e tiram só o que está em git.somado, uma entrada igual que o dev já tinha sobrevive à troca, --ignorar e --versionar sozinhos gravam o que gravam hoje, e o gabarito de igualdade segue verde
- verifica: python3 tests/instalar-cli.test.py && python3 tests/igualdade-escolhas.test.py && python3 tests/atualizar-caracterizacao.test.py
- executor: pleno
- decidir: pergunta: o RECOMENDADO_GIT passa a ser o atalho spec por git.destinos (o instalar novo grava destinos) | o recomendado segue o par legado até a F3, e o atalho só grava quando a pessoa o escolhe

### T-2111 — A tela da pergunta única [concluida]
- refs: AC-2104
- depende: T-2110
- motivo_depende: a tela lê as chaves de resposta do ambiente que a T-2110 cria em instalador/respostas.py
- escreve: instalador/perguntas.py, instalador/tela/instalacao.py, instalador/item_destinos.py, instalador/respostas.py, instalador/acoes.py, tests/instalar.test.py, tests/instalar-saida.test.py, tests/instalar-perguntas.test.py, tests/instalar-cli.test.py
- possui: -
- le: Destinos
- contexto: instalador/respostas.py:505-507 (onde os itens da lista entram; o item destinos entra aqui por uma linha de registro, sob a mesma guarda da pergunta_legada (etapa ignorar, destinos fora da origem, raiz do git), com ou sem gravado, e a etapa modelos não o recebe: o par legado segue saindo pela pergunta_legada em :436-437, que depende de origem e não de anteriores, então é o item novo que traz o git.destinos gravado (anteriores["destinos"], :314-316) como padrão no --reconfigurar; o arquivo está nas 600 linhas do teto de tests/arquitetura.test.py, então a linha só cabe se se mover ao acoes.py a na_maquina (:182-190, só os e shutil, sem depender de respostas), que fica em respostas.py como alias de uma linha (na_maquina = acoes_mod.na_maquina), e o import shutil de :28, que só ela usa, sai na mesma edição, porque instalar.py:219 a lê como respostas.na_maquina; o acoes.py tem 474 linhas e não pode importar respostas, que já o importa em :31; item, item_modelo, detectados, DICA_MODELO, na_raiz_git, kit_json_path, ler_kit_json, raiz_git e git também ficam nomeados em respostas.py); instalador/item_destinos.py (novo: monta à mão o dict do item destinos, na forma da docstring de respostas.py (chave, titulo, ajuda, tipo destinos, opcoes, padrao, consentimento), com os textos do AC-2104 dentro dele, sem importar respostas.py, porque item() lê TEXTOS[chave] e o TEXTOS não tem destinos e não cabe no teto; de tipo destinos, com o gravado como padrão no --reconfigurar; a _tela de perguntas.py o lê pela chave e devolve o destinos só quando houve resposta (a prova "depois do recomendado" segue na verifica), com por["destinos"]["padrao"] como padrão do perguntar_ambiente, e o itens.append({"chave": "destinos", ...}) do fim da _tela, que duplicaria a chave, sai; o modo linha e a _interativa de perguntas.py ignoram o tipo destinos, porque sem terminal quem responde é a linha legada ou a flag, e o instalar-cli cobre isso, com uma prova nova de que a etapa modelos não faz a pergunta do ambiente); tests/instalar-perguntas.test.py:418-440 (as provas "tela: personalizar" e "depois do recomendado", que a troca da tela quebra) e tests/instalar-cli.test.py:698 ("--reconfigurar reabre a escolha gravada"); instalador/tela/escolhas.py:22-26 (DICAS_AMBIENTE) contra instalacao.py:99 (AMBIENTE_DICA): os textos de efeito dos três atalhos dizem coisas diferentes, e a tela usa os do AC-2104; instalador/perguntas.py:263-280 (_efeitos_git, os textos de efeito), :299-339 (o git em palavras e a prévia do recomendado), :398-433 (a tela "O que vai ao git?" e a conversão para as chaves); instalador/tela/instalacao.py:38-61 (a linha do resumo; tests/instalar-saida.test.py:218, :286, :354, :453 e :546 travam o resumo legado "git ignorar maquina · versionar spec · trava sim", que fica igual para o kit.json legado); os textos em linguagem simples e os rótulos estão no AC-2104 e no ROTULOS do contrato
- prova: ANTES, a tela mostra ignorar e versionar; DEPOIS, mostra "Onde fica o ambiente de IA deste projeto?" com os três atalhos e o Personalizado, cada um com o que entra nos commits, o que a equipe vê e se serve para frentes; o Personalizado abre um destino por grupo; um kit.json legado aparece como o atalho equivalente ou "Personalizado: ..." e não é regravado
- verifica: python3 tests/instalar.test.py && python3 tests/instalar-perguntas.test.py && python3 tests/instalar-cli.test.py && python3 tests/instalar-saida.test.py && python3 tests/arquitetura.test.py && python3 tests/instalar-acoes.test.py && python3 tests/modelos-coerencia.test.py && python3 tests/gravacao.test.py
- executor: pleno
- justificativa_pleno: os 4 testes são consequência direta da troca da tela (as provas que ela quebra e as que ela vira) e não se separam do código sem deixar o portão vermelho entre as duas tarefas; item_destinos.py, respostas.py e acoes.py são um só desenho (o item e o registro dele)
- decidir: pergunta: a tela antiga some e as perguntas técnicas ficam só nas flags | a tela antiga fica atrás de "Ajustar à mão", abaixo do Personalizado

### T-2112 — Trocar de atalho pelo atualizar [concluida]
- refs: AC-2105
- depende: T-2110, T-2102
- motivo_depende: a troca usa as chaves de resposta da T-2110 e as linhas que o git.py da T-2102 escreve e remove
- escreve: instalador/tela/escolhas.py, tests/escolhas.test.py
- possui: -
- le: Destinos
- contexto: instalador/tela/escolhas.py:34-44 (escolhas_na_atualizacao: hoje reconfigura por subprocesso do instalar.py --reconfigurar, que já aplica; a pergunta do ambiente e a prévia ficam dentro do escolhas.py, e só depois do sim ele chama instalar.py --ambiente <atalho> --pelo-atualizar), :65-97 (a linha "escolhas" sem terminal); tests/atualizar-caracterizacao.test.py:800 e :856-866 (o --escolhas de hoje, que segue verde)
- prova: ANTES, o --escolhas não oferece o ambiente; DEPOIS, a troca de junto para maquina mostra antes de aplicar que os arquivos saem do índice e que o commit aparece no histórico, e só aplica com o sim; sem terminal, a linha "escolhas" mostra o atalho ou o Personalizado
- verifica: python3 tests/escolhas.test.py && python3 tests/atualizar-caracterizacao.test.py
- executor: mecanico

### T-2113 — O remover tira as linhas do destino [concluida]
- refs: AC-2105
- depende: T-2100
- escreve: instalador/remocao.py, tests/remocao.test.py
- possui: -
- le: Destinos
- contexto: instalador/remocao.py:376-402 (o .gitignore e o exclude pelas listas do manifesto, linha exata; as linhas novas vêm de todas_as_linhas do contrato, sem depender do kit.json); tests/remocao.test.py:166-173 e :218-224 (o setup e o linha-fora)
- prova: ANTES, a linha docs/plans/ e a spec/estado.md ficam no exclude depois do remover; DEPOIS, saem, só pela linha exata, e o .gitignore do projeto não é tocado; a remoção legada segue como hoje
- verifica: python3 tests/remocao.test.py
- executor: mecanico

### T-2114 — A documentação da F1 [concluida]
- refs: AC-2112
- depende: T-2104, T-2105, T-2111
- motivo_depende: a doc descreve os nomes finais da tela, do mapa e do escape
- escreve: README.md, docs/DOCUMENTACAO.md, pecas/spec/SKILL.md, pecas/claude/agents/etapa.md, pecas/opencode/agents/etapa.md, manutencao/agentes/etapa.md, tests/doc-ambiente.test.py
- possui: -
- le: Destinos, MapaTarefas
- contexto: pecas/spec/SKILL.md:145 (o T-NNN na mensagem; somar uma linha: título e descrição da MR e nome do branch sem marca do kit); pecas/claude/agents/etapa.md:40, pecas/opencode/agents/etapa.md:46, manutencao/agentes/etapa.md:34 (a mesma linha nas três cópias, que também manda Spec-OK: troca por uma linha só, sem crescer o corpo); docs/DOCUMENTACAO.md:374-376 (o ignore de hoje; somar que um worktree novo não traz spec/ nem os hooks, e que sem kit.json o hook assume mensagem kit); o README só ganha a pergunta em linguagem simples, e o resto vai à DOCUMENTACAO
- prova: ANTES, tests/doc-ambiente.test.py não existe e a doc fala em ignorar e versionar; DEPOIS, o teste confere a pergunta única no README, os grupos, os destinos, a mensagem neutra, o PRUMO_TAREFA, o SPEC_OK, o MENSAGEM_OK, o mapa e os avisos de git clean -x, git stash -a e worktree na DOCUMENTACAO, a regra da MR e do branch na SKILL.md e a mesma linha nova nas três cópias do etapa.md
- verifica: python3 tests/doc-ambiente.test.py && python3 tests/doc-comandos.test.py
- executor: mecanico
```

## Fecho

No fim da fase:

1. `sh testar.sh` verde como portão. A saída mostra o número de harnesses.
2. A matriz de igualdade verde nos três sistemas do CI: conferir as duas rodadas pelo `gh` antes de qualquer tag.
3. `python3 pecas/claude/medir-consumo.py` no fim, com a saída colada na seção Execução.
4. Uma instalação pelo pacote, não só pelo clone: `npm pack`, depois instalar num projeto de prova com `--ambiente maquina` e conferir que nada do ambiente aparece no `git status`.

### NÃO CONFERIDO

| Item | Destino | Prova que fecha |
|---|---|---|

Conferido: a igualdade nos três sistemas (15/12/2026): o CI do commit 0656c97 (rodada 49645344605) verde nas três células da matriz (ubuntu-22.04 com Python 3.8, ubuntu-24.04 e macos-15 com Python 3.12).

Conferido: a instalação pela porta npm (15/12/2026, em 351ad8e): `npm pack --ignore-scripts=false` (a máquina tem `ignore-scripts=true`, que pula o `prepack` e deixa o histórico velho no pacote, e aí o instalar recusa como `kit-sujo`), depois `npx --package=<tgz> prumo instalar --recomendado --ambiente maquina` num repositório novo: saída 0, `git status --short --untracked-files=all` vazio, e o `kit.json` com os quatro grupos em `maquina`, o `fora` com os oito caminhos e `mensagem` `neutra`.

## Comunicados

## Execução

Fecho da F1 (15/12/2026, etapa 4, T-2114 no commit 9e29fb1):

- Portão `sh testar.sh` numa worktree limpa em 9e29fb1: 111 verdes, 2 vermelhos (`tests/codificacao.test.py`, `tests/indice-planos.test.py`), os dois do plano 141226-3 commitado por outra sessão em 889293f (6 `open()` sem encoding em `docs/plans/141226-3-o-leitor-unico-do-shell/provas/`, e o plano sem linha no índice). Sem os arquivos do 141226-3, os dois saem verdes (0 `open()` sem encoding; 253 passaram, 0 falharam).
- `ci: não enviado (9e29fb1)`, de `frentes.sh ci --fechar`: o branch `desenv` está 25 commits à frente do `origin/desenv`, e o push e as duas rodadas do CI (Fecho, item 2) ficam com o dono.
- `python3 pecas/claude/medir-consumo.py`, Claude Code, histórico inteiro: 15169 chamadas, US$ 968.88; delegação 74.8% (meta 50%); lote 81.9% de respostas com uma ferramenta (meta abaixo de 60%, violada; etapa 87.9%); retrabalho 35.8% (64/179); custo por entrega US$ 5.41.
- Fecho item 2 (15/12/2026): o `desenv` já estava enviado e o `frentes.sh ci` do 0656c97 dá verde; as duas falhas do portão citadas acima (`codificacao` e `indice-planos`, do 141226-3) foram corrigidas depois, em b6dcdb0 e nos commits seguintes, e o CI fechou verde.
- A instalação pela porta npm (Fecho, item 4): conferida, a prova está na linha Conferido do NÃO CONFERIDO.

## Conferência

Painel: 2 juízes (o do `verificar-plano.sh`), degrau médio, porque o plano foi escrito no forte.

- **coerência e execução** · médio · 0 BLOQUEIA, 7 CORRIGE, 6 NOTA · não fecha. Aceitos os 7: o `fora` vazio igual ao ausente; o `decidir` falso da T-2101, que virou `mecanico` com a medição pelo commit real; as 24 combinações e o `do_legado` com trava e liberar; os ids, o `todas_as_linhas` e o rótulo do atalho 2 no contrato; a edição do `versionamento.test.sh` saiu da T-2104; a T-2110 depende da T-2101; o `instalar-saida.test.py` entrou na T-2111. Das notas, entraram: o array do `pre-commit` intacto (T-2103), a prévia dentro do `escolhas.py` (T-2112), a regra da MR e do branch e o teste novo da doc (T-2114) e o `atualizar` na matriz (AC-2101). O README da frente com o mapa foi à F4. O prefixo de branch fica na F4, pela decisão registrada.
- **trava e segurança** · médio · 1 BLOQUEIA, 5 CORRIGE, 2 NOTA · não fecha. Aceito o BLOQUEIA: a trava só soma (decisão nova). Aceitos os 5 CORRIGE: a precedência entre `destinos` e as chaves legadas, com o `acoes.py` na T-2110; o `allow_simple` com o prefixo e a busca só nos valores de `-m`/`-F` (T-2106); a guarda da mensagem limpa, com a fronteira, as isenções e o `MENSAGEM_OK` (T-2105); o mapa com dedup, lock e aviso fora de rebase (T-2104). As notas também entraram: o `pode-sair` pulava, não recusava (T-2109 e AC-2111, corrigidos como montagem), e o `GANCHOS` do `aviso-travas` (T-2107). A ASM-2100 e a ASM-2101 ficaram confirmadas pela prova do juiz.
- **trava e segurança, segunda rodada** · médio · 1 BLOQUEIA, 3 CORRIGE, 4 NOTA · não fecha. Aceito o BLOQUEIA: a entrada com glob no `allow_simple` deixava passar comando destrutivo entre o prefixo e o `git commit` (provado em cópia); trocada pela retirada dos prefixos do kit antes da avaliação, com fixture de mutação (T-2106). Aceitos os 3 CORRIGE: o `docs/plans/` vai ao `versionar_apesar`, não ao `liberar`; a guarda lê as linhas `#`, que o `-m` grava; o rebase se detecta pelas pastas `rebase-merge` e `rebase-apply`. Das notas: os `*_HEAD` por `git rev-parse --git-path`, os dois prefixos e os testes do manifesto e da caracterização na `verifica` da T-2100, da T-2104 e da T-2110.
- **trava e segurança, terceira rodada** · médio · 1 BLOQUEIA, 1 CORRIGE, 3 NOTA · não fecha. Aceito o BLOQUEIA: a retirada do prefixo com "valor entre aspas" escondia um comando da blacklist com aspa escapada ou `$'..'`; trocada pelo alfabeto fechado que o próprio juiz provou em cópia (as duas formas voltam a sair 2, e os commits legítimos com um ou dois prefixos saem 0), com o lugar exato no safety-net e as fixtures de mutação (T-2106). Aceito o CORRIGE: o `git.somado` registra o que o kit pôs, e a entrada igual do dev sobrevive (T-2110). Das notas: a tesoura vinda do `-m` (T-2105), o `--path-format=absolute` e o `git am` (T-2104). O furo anterior do `rm` recursivo com o prefixo de aspa escapada, que já existe hoje, foi às pendências do índice, fora deste plano. A correção do BLOQUEIA é a forma provada pelo juiz; a rodada fecha nela, sem uma quarta.

Painel: 2 juízes · coerência e execução (T-2100, T-2104, T-2106, T-2108, T-2110, T-2111) · trava e segurança (T-2103, T-2104, T-2105, T-2106, T-2107, T-2109)

Juiz de trava (14/12/2026, depois da etapa 2): trava e segurança · juiz-forte (autor no degrau barato/médio) · 0 BLOQUEIA, 1 CORRIGE, 4 NOTA

LIMITE: 1 rodada · 0 BLOQUEIA, 0 CORRIGE, 1 NOTA

Aceitos:

- (1) CORRIGE, o escape MENSAGEM_OK/SPEC_OK aceitava motivo só de espaços (pecas/hooks/commit-msg:104, pecas/hooks/spec-acompanha:204): corrigido no commit 6516a8b (aparo das bordas antes de contar, 7 casos novos em pecas/hooks/mensagem-neutra.test.sh, mutação sem o aparo falha 6).
- (2) NOTA, a doc que a AC-2107 pede ("o heredoc e o `-F -` ficam só com o hook, declarado na doc") não existe e o aviso-travas diz que a guarda "só vale pelo safety-net" sem dizer que o heredoc fica descoberto: vai à T-2114 (docs) e ao texto do aviso-travas.

Rebatidos: nenhum.

Ao dono:

- (a) NOTA, com `fora` válido contendo `docs/plans/`, o `liberar` ["docs/plans/"] do kit.json versionado libera o `docs/plans/` inteiro (docs/plans/x.md=0 na sonda); é o que o teste "o liberar tira da lista o que o fora somou" pede e `liberar ["docs/"]` já liberava tudo antes: confirmar que é desenho.
- (b) NOTA, tesoura vinda do `-m` com linha `#` logo depois não corta (pecas/hooks/commit-msg `texto_da_guarda`): só forja de propósito, e o safety-net pega o commit do agente.
- (c) NOTA, o pulo do safety-net por `$(`/crase/`<<` junto de ` ; ` vale para qualquer substituição, não só o heredoc da AC-2107 (pecas/claude/hooks/safety-net.sh `motivo_marca`).
- (d) MONTAGEM: o `escreve` da T-2110 não previa o teto de 600 linhas de tests/arquitetura.test.py para instalador/respostas.py (586 antes) · instalador/respostas.py:600 · 141226-2, T-2110; resolvido dentro do escreve, e o caso cabe no catálogo de pecas/spec/templates/erros-de-montagem.md.

- (e) MONTAGEM: o `escreve` da T-2111 saiu sem os testes que a troca da tela quebra (tests/instalar-perguntas.test.py, tests/instalar-cli.test.py) e sem o módulo que monta o item destinos; o pleno contornou montando o item dentro da `_tela`, e a etapa recusou · instalador/respostas.py:505-507 · 141226-2, T-2111; corrigido no `escreve` (item_destinos.py, respostas.py, acoes.py e os dois testes), e o caso cabe em `escreve-sem-o-teste` do catálogo.


Juiz da correção do bloco T-2111 (15/12/2026): coerência e execução · juiz-medio · 2 rodadas · 1ª: 0 BLOQUEIA, 6 CORRIGE, 1 NOTA, todos aceitos (o modo linha ignora o tipo destinos; o append duplicado sai; a verifica soma os 7 testes; a folga é a na_maquina com alias; o item entra sob a guarda do par legado; os textos do ambiente) · 2ª: 0 BLOQUEIA, 2 CORRIGE, 2 NOTA, aceitos (o item_destinos.py monta o dict à mão, sem importar respostas.py; a condição de entrada; o import shutil sai; o destinos só com resposta). A rodada fecha na correção, sem uma terceira.

Sem conferir: o tests/safety-net-sobras.test.sh não terminou na rodada do juiz; o portão `sh testar.sh` o cobre. safety-net.test.sh (983 ok) e aviso-travas.test.py passaram, rc 0.

Sem `Fechamento:` (nenhum BLOQUEIA).
