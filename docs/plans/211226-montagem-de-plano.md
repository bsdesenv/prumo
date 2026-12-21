# A montagem do plano sem parada: o arquivo que falta entra no `escreve` e a fase segue

> 21/12/2026 · kit `prumo` · arquivo vivo · status: proposto · devs: 1 ·
> Nasce do pedido do dono em 21/12/2026, depois que a fase do plano `201226-instalador-sem-duvida` parou 9 vezes por erro de montagem (`grep -c 'MONTAGEM' docs/plans/201226-instalador-sem-duvida.md` dá 9). Este plano refaz o desenho das três rodadas anteriores, que era pesado e afirmava coisas que ninguém tinha rodado. Sai na 1.7.0, junto com o da 201226.
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado.

pode sair: não — proposto; nenhuma tarefa começou. Quando fechar, sai na 1.7.0 pelo cherry-pick dos commits de código, depois dos da 201226; o commit de versão é do dono.

## Contexto

Quase toda parada teve a mesma forma: um arquivo que a tarefa precisava mudar (um teste que congela a frase antiga, um arquivo de código com o termo) estava fora do `escreve` dela, quem executa não podia mexer, e a fase voltava ao dono. Exigir na aprovação uma lista completa, com motivo por teste, foi medido e descartado: 281 pares de tarefa e teste, para 3 testes que quebraram de fato, e quem monta colaria qualquer motivo.

O desenho tem quatro partes: **A**, a `etapa` soma o arquivo que falta ao `escreve` e segue; **B**, o aviso da aprovação acha melhor e com menos ruído; **C**, quatro regras de montagem na spec; **D**, o `comunicar` aceita o plano de um dev só.

O que foi rodado, em clones do kit (`git clone` e `git checkout` de cada commit, com o validador do commit ou o do ensaio):

- **Somar o caminho a uma tarefa em andamento passa no validador** no grafo real, e não muda a etapa de ninguém (só o `depende` muda): `tests/versao.test.py` na T-2513 e `instalador/respostas.py` na T-2506 (e369b6e), `fim.py` e `tests/instalar-fim.test.py` na T-2521 (8b11765).
- **O limite de 5 caminhos do `pleno` reprova a soma** (T-2506 com 8 caminhos, 61ef077). Com `justificativa_pleno` na mesma edição passa; se a tarefa já tem a linha, o texto novo vai nela, porque campo duplicado é FALHA.
- **A tarefa concluída colide hoje.** `tests/instalar-saida.test.py` na T-2521 (8b11765): FALHA "T-2506 e T-2521 escrevem ... sem dependencia", com a T-2506 concluída. Com a tarefa concluída fora da checagem de colisão da mesma frente, passa.
- **O contrato reprova a soma:** `tests/instalar-ajuda.test.py` na T-2506 (61ef077): "le ContratoAjuda e escreve arquivo do dono T-2502". Com só o arquivo de teste do dono concluído fora da checagem (o código do dono segue protegido), os três testes do caso 0819 passam.
- **Colisão com tarefa aberta de etapa posterior** (`pecas/spec/SKILL.md` na T-2600, que a T-2602 escreve) dá FALHA; somar `T-2600` ao `depende` da T-2602 passa, com as mesmas três etapas.
- **A linha `painel:` reage à soma:** somar `pecas/claude/hooks/trava-escrita.py` à T-2603 põe a T-2603 em "trava e segurança", onde não estava.
- **`dono`, `faixa` e a `trava-frente` leem o plano ao vivo** (`pecas/scripts/frentes/indice.sh:98`, `pecas/claude/hooks/prumo_frente/regra.py:122`: ambos chamam `verificar-plano.sh --donos`), e o registro do `assumir` guarda só o nome do dev (`registro.sh`). Depois da soma, o arquivo é da frente da tarefa. Isto foi lido, não rodado com 2 devs; a T-2600 põe o caso no teste.
- **O que quebra de verdade com 2 ou mais devs:** o prompt da frente copia o `escreve` de cada tarefa (`prompts.sh:264`), então a primeira soma faz o `assumir` recusar "prompt velho" (`prompts.sh:496`, que já diz o comando: `frentes.sh prompts <plano>`). O README também leva o `escreve`, mas não recusa (`pode-sair.sh:20`). A T-2600 tira a linha do prompt, que já manda ler o bloco no plano.
- **A regra tem de chegar a quem já usa o prumo.** A `etapa`, o `feature.md` e o `erros-de-montagem.md` são instâncias (`maquina.json`, `instancias`): a atualização não os troca. O `ATUALIZAR.md` (Passo 4) e o mecanismo `lacunas_aposentadas` do `maquina.json` (que nasceu para servidor MCP) levam a regra: uma entrada JSON com um trecho da `etapa` da v1.6.2 (`git show v1.6.2:pecas/claude/agents/etapa.md` o traz) acha o arquivo velho e dá o passo, sem código novo. Rodado com a `etapa` da 1.6.2 e a nova: a velha casa, a nova não. A SKILL (cópia direta) diz a regra para quem conduz, sessão ou `etapa`: assim uma `etapa` antiga que devolve `MONTAGEM` por arquivo que falta é atendida pela sessão.
- **O hook `trava-aprovacao` não atrapalha:** só valida a escrita que passa o status a `aprovado` (`pecas/claude/hooks/trava-aprovacao.py:156`).
- **O corpo da `etapa` tem teto de 10240 bytes** (`verificar-preambulo.sh`): com a regra, o corpo da cópia do OpenCode passou de 9835 a 10402 bytes e reprovou; tirando 210 bytes dos itens novos, 10194 e verde.

Os 9 casos, com A, B, C e as regras abaixo (D2 a D5):

| Caso | O que faltava | Para? | Regra e prova |
|---|---|---|---|
| 0740 | `tests/versao.test.py` na T-2513 | não | A; soma passa (e369b6e) |
| 0741 | `instalador/respostas.py` com `kit.json` solto | não | A; soma na T-2506 passa (e369b6e) |
| 0742 | `varredura.py` e `passos.py` (a T-2507 estava concluída) e o título do passo dos modelos | `varredura.py` e `passos.py` não; o título, se nenhum AC o pede, sim | A na T-2506 aberta, com espera da T-2515 (colisão em `passos.py`, mesma etapa); o título é AC novo, do dono |
| 0743 | as Notas técnicas diziam o contrário da D4 | sim | nenhuma: texto do plano contra decisão, o dono corrige |
| 0744 | `escolhas.py`, `remocao.py` e dois testes (a T-2507 estava concluída) | não | A na T-2506 aberta; as 4 somas passam (605c0ca) |
| 0819 | três testes fora do `escreve` da T-2506 | não | A com `justificativa_pleno`; os 3 passam (61ef077) |
| 0838 | `fim.py` e `tests/instalar-fim.test.py` na T-2521 | não | A; passa (8b11765) |
| 0855 | `tests/instalar-saida.test.py`, da T-2506 concluída | não | A e a tarefa concluída fora da colisão; passa (8b11765) |
| 1259 | frase de 26 palavras da D10; "docblock" em `maquina.json` | a frase sim; o `maquina.json` não | C acha a frase cedo, mas a D10 é do dono; o `maquina.json` é A, com espera da T-2515 (aberta; passa com ela concluída, 4afdc31) |

Ainda param 3 dos 9 casos: o 0743 inteiro, o título do passo dos modelos no 0742 e a frase da D10 no 1259. São decisão do plano e AC novo, que a regra D2 manda ao dono.

## Fora de escopo

- **FALHA por teste descoberto e a seção `## Testes fora do escreve`:** reprovava o plano por teste que quase nunca quebra (3 em 281), e a lista com motivo foi o que o dono descartou. O aviso fica aviso, e nenhum plano em andamento quebra na atualização.
- **A seção `## Textos que mudam` e o `--medir-texto`:** a busca do texto antigo passa a ser item do `verifica`, sem código novo (D6).
- **O aviso `tarefa-grande`:** a medida tinha dois casos, e o teto de 60 respostas depende também do que a tarefa faz.
- **As metas de consumo:** o consumo da execução é comportamento dos executores, e vai a outro plano.
- **Rodar os testes na validação:** o validador não executa nada do plano.
- **O `CHANGELOG.md` real, a versão, a tag e a publicação:** do dono.

## Decisões

- **D1. A regra central, na `etapa`, nos dois runtimes.** Se a tarefa precisa mudar um arquivo fora do `escreve` para cumprir o AC dela ou para o teste voltar a passar, a `etapa` soma o caminho ao `escreve` da tarefa no plano, valida o plano de novo e segue. A linha fixa `- soma T-NNN: <caminho> · <motivo>` em `## Execução` registra (o Fecho a conta). O worker não edita fora do `escreve`: para e devolve `MONTAGEM:` com o caminho e o porquê, sem rótulo novo, e a `etapa` tria: assim um `pleno` ou `mecanico` antigo também funciona. O caminho entra no plano antes da edição, e a tarefa volta ao worker com o diff parcial na árvore (a volta não conta como falha). O prompt do worker diz qual afirmação o AC muda; o teste só acompanha essa afirmação, e nunca se apaga, pula nem afrouxa uma verificação. A regra inteira mora no corpo da `etapa` (o item 17 vira dois: "Arquivo que falta no `escreve`" e "Erro de montagem"), com o detalhe dos casos raros no `erros-de-montagem.md`, que ela já cita. Na SKILL (`:142`, `:172`, `:173`) a regra vale para quem conduz, sessão ou `etapa`.
- **D2. O que continua parando.** `MONTAGEM`, como hoje, e a fase espera o dono quando a mudança pede mudar AC, contrato, decisão do plano ou `depende` (menos o caso da D4); é de outra frente ou de outro plano aberto; ou é arquivo de trava ou segurança: a soma que faz a tarefa aparecer em "trava e segurança" na linha `painel:` do validador sem estar lá antes.
- **D3. Colisão na mesma frente.** O validador deixa a tarefa concluída fora de duas checagens: "escrevem X sem dependencia" e o arquivo do `contexto` da outra; e, na checagem do dono de contrato, só o arquivo de teste do dono concluído (o código do dono segue protegido). As checagens entre frentes não mudam: duas frentes com o mesmo arquivo seguem em FALHA, mesmo com uma tarefa concluída. Com tarefa aberta da mesma etapa, a `etapa` espera: a vizinha commita quando o `verifica` dela fica verde, e o portão da etapa roda depois das duas. Se as duas se esperam, ou o validador recusa por outro motivo, a `etapa` desfaz a soma e registra `MONTAGEM`.
- **D4. Tarefa aberta de etapa posterior da mesma frente.** A `etapa` soma também o `depende` da posterior, que passa a esperar a atual: só escreve a ordem que as etapas já têm (provado: mesmas etapas). É a única edição de `depende` permitida.
- **D5. O limite de 5 do `pleno`, e a dona já concluída.** Passou de 5 caminhos: `justificativa_pleno` na mesma edição (ou o texto dela, se existe), com o caminho e o porquê; diretório nunca se soma. O `mecanico` não tem limite. Se a dona do arquivo já está concluída, o caminho entra na tarefa aberta que precisou dele.
- **D6. O aviso da aprovação (B), com poucas regras.** `escreve-sem-o-teste` segue AVISO, com a mensagem de hoje (uma linha por tarefa, até 3 testes e o total). **Teste:** arquivo versionado cujo nome tem marca de teste ancorada (`.test.`, `.spec.`, `_test.`, `_spec.`, `.cy.`; `test_` só no começo; `Test`, `Tests` e `Spec` só no fim do nome) ou que mora em `test`, `tests` ou `__tests__`, menos os de dado (`.txt`, `.md`, `.json`, `.yml`, `.yaml`, `.csv`, `.xml`) e o que o kit instala (`spec/_fontes/`, `.claude/`, `.opencode/`). **Afetado**, para um arquivo F do `escreve`: (1) cita o caminho de F; (2) tem, numa linha de importação, a última pasta e o nome de F; (3) tem um import relativo (`./`, `../`), com ou sem extensão, que resolvido a partir da pasta do teste dá F; (4) tem o mesmo nome de F sem a marca de teste e com a mesma extensão. `index` e `__init__` valem pela pasta (`'../Button'` acha `Button/index.tsx`). Quando outro arquivo versionado tem o mesmo nome de F, o nome igual só casa na pasta de F ou com a última pasta dela no caminho do teste. F na raiz casa só pelo caminho com extensão. Pasta no `escreve` se expande; a busca usa `git -c core.quotepath=off ls-files`. A lista sai ordenada pela regra que achou (nome, import, citação), sem a contagem que ordenava os testes e custava quase todo o tempo. **Limites declarados:** o teste que monta o caminho por variável, o import relativo do Django (`from ..models`), o mesmo pacote sem import (Java, Go) e o autoload (Rails).
- **D7. As regras de montagem (C).** No `feature.md` e no `erros-de-montagem.md`, sem código novo: (1) o AC que troca um texto se prova com `git grep` da frase antiga no projeto inteiro (exceção à regra "o `verifica` roda só no que a tarefa escreve"; a vizinha da mesma etapa fica fora por `:!<caminho>`); (2) a tarefa que cria uma medida vem antes das que escrevem o que ela mede; (3) a frase que o plano fixa palavra por palavra passa por essa medida antes da aprovação, quando a medida já existe; (4) o destino do `NÃO CONFERIDO` é tarefa, AC ou `dono` (o `feature.md` ensina "tarefa ou AC" e não diz `dono`).
- **D8. O `comunicar` do dev só.** Sem frente gravada, com um plano aberto e esse plano com `devs: 1`, a frente é o plano, como o `comunicados` já faz. Com `devs` 2 ou mais, dois planos abertos ou nenhum, a recusa fica. O prompt da frente deixa de copiar o `escreve` (D9 do contexto acima).
- **D9. A atualização avisa.** `ATUALIZAR.md`, Passo 4: uma linha por instância que muda (a `etapa`, o `feature.md`, o `erros-de-montagem.md`). `maquina.json`: uma entrada em `lacunas_aposentadas` (arquivos: as duas `etapa`; frase simples com o que fazer). O `docs/DOCUMENTACAO.md` (`:586` e `:849`) diz a regra nova.
- **D10. A prova de verdade.** Uma suíte de avaliação nova roda a fase num projeto pequeno, instalado pela porta npm local (`npm pack` do HEAD e `npm exec --offline`, como o `tests/portas.test.sh`), com `claude -p` e `opencode run`: o plano esquece um teste e a fase chega ao fim sem parar; e o AC teria de mudar, e ela para com `MONTAGEM`. O Claude Code e o OpenCode rodam aqui (`opencode models` lista os modelos que o `montar.sh` usa). Para o `rodar` valer como prova, ele passa a sair 1 se algum veredito não for `passa` (hoje sai 0 com tudo falhando; os únicos que o chamam são os casos do `avaliar.test.py`).
- **D11. A linha da 1.7.0.** Os commits de código sobem por cherry-pick, sem `docs/plans/`, depois dos da 201226. A T-2604 toca o `maquina.json`.

## Histórias

### US-2600 — O aviso da aprovação acha o teste esquecido, e a tarefa concluída não colide

Como `dev que monta um plano`, quero que o validador me avise do teste que importa o arquivo que a tarefa muda, sem avisos falsos, e não reprove a soma de um arquivo que uma tarefa concluída já escreveu, para a fase não parar por isso.

#### AC-2600 — O aviso acha as formas comuns de citação e cala o ruído

- **Dado** um plano aberto com um git e testes que citam o arquivo F do `escreve` por import relativo, por pasta e nome ou pelo mesmo nome sem a marca de teste, e testes que só têm palavras soltas, e arquivos instalados pelo kit
- **Quando** o dev roda `sh spec/_fontes/verificar-plano.sh <plano>`
- **Então** sai AVISO `escreve-sem-o-teste`, uma linha por tarefa, só com os testes de fato afetados (D6)
- **E** nunca sai FALHA por isso, e o plano segue com saída 0

Verificação:
1. `grep -qF 'escreve-sem-o-teste-casamento' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
2. `grep -qF 'escreve-sem-o-teste-nunca-falha' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`

#### AC-2601 — A tarefa concluída não colide dentro da frente, e entre frentes segue em FALHA

- **Dado** um plano com a tarefa A concluída e a B aberta, sem `depende` entre elas, que escrevem o mesmo arquivo, ou em que B lê um contrato de A e escreve um teste de A
- **Quando** o dev roda o validador
- **Então** o plano passa, e o código do dono do contrato segue protegido
- **E** duas tarefas abertas sem `depende`, ou duas frentes com o mesmo arquivo (mesmo com uma tarefa concluída), seguem em FALHA

Verificação:
1. `grep -qF 'colisao-com-concluida-passa' pecas/scripts/verificar.test.sh && grep -qF 'contrato-teste-concluido' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
2. `grep -qF 'colisao-entre-abertas-reprova' pecas/scripts/verificar.test.sh && grep -qF 'colisao-entre-frentes-reprova' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`

### US-2601 — A fase não para pelo arquivo que falta

Como `dev que roda a fase`, quero que a `etapa` ajuste o `escreve` quando falta um arquivo, para a fase não voltar a mim por erro de montagem que ela mesma resolve.

#### AC-2602 — A `etapa` soma o caminho, valida e segue

- **Dado** uma tarefa em execução que precisa mudar um arquivo fora do `escreve`, e o worker que parou com `MONTAGEM:` e o caminho
- **Quando** a `etapa` recebe o retorno
- **Então** soma o caminho ao `escreve` da tarefa no plano, roda `verificar-plano.sh`, registra a linha `- soma T-NNN: <caminho> · <motivo>` em `## Execução` e manda a tarefa de volta ao worker com o diff parcial
- **E** com a soma acima de 5 caminhos no `pleno` põe a `justificativa_pleno` na mesma edição, e com colisão numa tarefa aberta da mesma etapa espera o `verifica` dela ficar verde, ou soma o `depende` se a posterior é de etapa depois

Verificação:
1. `grep -qF 'soma o caminho ao `escreve` da tarefa no plano' manutencao/agentes/etapa.md && grep -qF '- soma T-NNN:' manutencao/agentes/etapa.md && python3 manutencao/gerar-agentes.py --verificar && python3 tests/etapa.test.py`
2. `grep -qF 'justificativa_pleno' manutencao/agentes/etapa.md && grep -qF 'soma o caminho ao `escreve` da tarefa no plano' pecas/spec/SKILL.md && sh tests/verificar-preambulo.test.sh && python3 tests/juiz-regra.test.py`

#### AC-2603 — Continua parando o que é do dono, e a retomada não trava no plano

- **Dado** uma tarefa que pede mudar AC, contrato, decisão do plano ou `depende`, arquivo de outra frente ou de outro plano, ou arquivo que põe a tarefa em "trava e segurança"
- **Quando** a `etapa` recebe o retorno do worker
- **Então** registra `MONTAGEM` em `## Comunicados`, devolve `STATUS: bloqueado` e não soma o caminho
- **E** na retomada, o arquivo vivo do plano sujo é registro da `etapa` e não bloqueia

Verificação:
1. `grep -qF 'trava e segurança' manutencao/agentes/etapa.md && python3 tests/etapa.test.py`
2. `grep -qF 'o arquivo vivo do plano sujo é registro' manutencao/agentes/etapa.md && grep -qF 'o arquivo vivo do plano sujo é registro' pecas/spec/SKILL.md && python3 tests/juiz-regra.test.py`

#### AC-2604 — Os executores sabem que o AC pode mudar a afirmação do teste

- **Dado** o `pleno` e o `mecanico`, com a regra "Teste existente muda o ambiente, nunca o que prova"
- **Quando** a tarefa tem um AC que muda uma afirmação do teste
- **Então** a regra diz "salvo a afirmação que o AC da tarefa mudou", nos dois executores e nos dois runtimes
- **E** o trecho "nunca o que prova" segue em todas as cópias

Verificação:
1. `python3 manutencao/gerar-agentes.py --verificar && grep -qF 'salvo a afirmação que o AC da tarefa mudou' pecas/claude/agents/pleno.md pecas/opencode/agents/pleno.md pecas/claude/agents/mecanico.md pecas/opencode/agents/mecanico.md`
2. `python3 tests/agentes.test.py`

### US-2602 — A spec ensina a montar o plano certo, e quem já usa o prumo é avisado

Como `dev que monta um plano`, quero a spec com as regras que evitam a parada, e, como quem já usa o prumo, saber que a `etapa` mudou.

#### AC-2605 — As quatro regras, o catálogo, o Passo 4 e o aviso da atualização

- **Dado** o `feature.md`, o `erros-de-montagem.md`, o `ATUALIZAR.md` e o `maquina.json`
- **Quando** o dev lê o guia, ou roda o `atualizar` num projeto instalado pela v1.6.2
- **Então** vê as regras da D7, e o catálogo diz que `escreve-sem-o-teste` é aviso e que a `etapa` soma o caminho
- **E** o `atualizar` dá um passo para a `etapa` antiga, e o `ATUALIZAR.md` traz uma linha por instância que muda

Verificação:
1. `grep -qF 'git grep' pecas/spec/templates/feature.md && grep -qF 'a tarefa que cria uma medida vem antes' pecas/spec/templates/feature.md && python3 tests/montagem.test.py && python3 tests/skill-spec.test.py`
2. `python3 tests/atualizar-etapa-antiga.test.py && grep -qF 'escreve-faltando' pecas/spec/templates/erros-de-montagem.md && grep -qF 'arquivo que falta' ATUALIZAR.md`

### US-2603 — Um dev só comunica sem registro, e a frente não recusa pela soma

Como `dev que trabalha sozinho num plano`, quero gravar um comunicado sem registrar a frente à mão; e, como dev de uma frente, não ter o `assumir` recusado porque a `etapa` somou um arquivo.

#### AC-2606 — O `comunicar` aceita o plano de um dev só, e o prompt não copia o `escreve`

- **Dado** um plano aberto com `devs: 1`, sem registro de frente e sem outro plano aberto; e um plano de 2 devs em andamento
- **Quando** o dev roda `sh spec/_fontes/frentes.sh comunicar todas "<texto>"`, ou a frente 1 soma um arquivo ao `escreve` e envia
- **Então** a entrada é gravada sob `## Comunicados`, sem subseção, e sai 0 com o id; com `devs: 2`, dois planos abertos ou nenhum, sai 1 com "sem frente gravada"
- **E** o prompt gerado não traz a linha `- escreve:`, e o `assumir` da frente 2 e o repetido da frente 1 saem 0

Verificação:
1. `grep -qF 'comunicar-um-dev-sem-registro' pecas/scripts/frentes/frentes.test.sh && grep -qF 'comunicar-dois-devs-recusa' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh`
2. `grep -qF 'soma-ao-escreve' pecas/scripts/frentes/assumir.test.sh && sh pecas/scripts/frentes/assumir.test.sh && sh pecas/scripts/frentes/prompts.test.sh`

### US-2604 — A regra roda de verdade

Como `dono do kit`, quero ver a fase rodar num projeto de verdade com um plano que esquece um teste, para saber que a regra funciona e não só que o texto existe.

#### AC-2607 — A fase chega ao fim sem parar, e para quando o AC teria de mudar

- **Dado** o projeto pequeno da suíte `manutencao/avaliacao/montagem`, instalado pela porta npm local, com o plano do caso `esquece-o-teste` e o do `muda-o-ac`
- **Quando** o dev roda `python3 manutencao/avaliacao/avaliar.py rodar manutencao/avaliacao/montagem --runtime claude,opencode --repeticoes 1`
- **Então** o `esquece-o-teste` chega ao fim nos dois runtimes, sem `STATUS: bloqueado`, com o caminho no `escreve` e a linha `- soma` em `## Execução`, e o `muda-o-ac` para com `MONTAGEM` e o AC intacto
- **E** o `rodar` sai 1 se algum veredito não for `passa`

Verificação:
1. `python3 manutencao/avaliacao/avaliar.py conferir manutencao/avaliacao/montagem && python3 manutencao/avaliacao/avaliar.test.py`
2. `python3 manutencao/avaliacao/avaliar.py rodar manutencao/avaliacao/montagem --runtime claude,opencode --repeticoes 1 --casos esquece-o-teste,muda-o-ac`

#### AC-2608 — O dono tem o rascunho do CHANGELOG

- **Dado** o rascunho `docs/plans/211226-montagem-de-plano/changelog-1.7.0.md`
- **Quando** o dono prepara o lançamento
- **Então** acha uma entrada por regra, e a **Mudança de comportamento** do prompt da frente, com o comando que regenera e confere os prompts de um plano de 2 ou mais devs em andamento (`sh spec/_fontes/frentes.sh prompts <plano>` e `prompts <plano> --conferir`)
- **E** o `CHANGELOG.md` real não mudou

Verificação:
1. `grep -qF 'prompts <plano> --conferir' docs/plans/211226-montagem-de-plano/changelog-1.7.0.md && grep -qF 'Mudança de comportamento' docs/plans/211226-montagem-de-plano/changelog-1.7.0.md`
2. `git diff --quiet HEAD -- CHANGELOG.md`

## Notas técnicas

**Ensaio da fase inteira.** Num clone do HEAD (6ba9b2c), uma versão funcional das mudanças (o validador com o aviso novo, a colisão e o contrato da D3; o `prompts.sh` sem a linha `escreve`; o `avaliar.py` com a saída 1; a `etapa`, a SKILL, o roteamento, os dois executores, o catálogo e o `ATUALIZAR.md` com o texto novo; a entrada do `maquina.json`; os agentes regerados), e `sh testar.sh` inteiro. Resultado: 129 verdes e 12 vermelhos na primeira rodada; 5 dos 12 eram só do clone com mudança não commitada (o `instalar` recusa), e voltaram verdes depois do commit, o que dá 134 verdes de 141 e 7 vermelhos de verdade. Cada um está no `escreve` da tarefa que o quebra:
- `pecas/scripts/frentes/prompts.test.sh` (os casos `molde-byte-a-byte`, `tarefa-em-um-so` e `conferir-velho`, que dependiam da linha `- escreve:`): T-2600;
- `pecas/scripts/verificar.test.sh` (no ensaio o protótipo mudou a mensagem do aviso; na T-2601 a mensagem fica e o teste só ganha casos): T-2601;
- `tests/juiz-regra.test.py` (a frase "quem executa não edita ... `escreve` ...", exigida em dois lugares): T-2602;
- `tests/montagem.test.py` (a classe nova do catálogo precisa dos campos Caso e Exemplo): T-2604;
- `tests/instalar-pendencias.test.py` (exige uma entrada só em `lacunas_aposentadas`): T-2604;
- `manutencao/avaliacao/avaliar.test.py` (3 casos esperam `rodar` com saída 0 e um veredito que não é `passa`): T-2605;
- `tests/instalacao.test.sh` (roda os harnesses instalados `prompts.test.sh` e `verificar.test.sh`, que já estão acima): não tem arquivo próprio a mudar.
Passaram sem mudança: `tests/etapa.test.py`, `tests/agentes.test.py`, `tests/skill-spec.test.py`, `tests/doc-ambiente.test.py` e os testes do `ATUALIZAR.md`; o corpo da `etapa` só coube nos 10240 bytes depois de cortar 210 bytes dos itens novos. Não rodei a `T-2605` (execução paga), nem a prova da D9 com um `atualizar` inteiro sobre um projeto instalado pela v1.6.2 (a trava barra gravar a lista de termos fora de um teste); rodei a pendência: com a `etapa` da 1.6.2 a entrada do `maquina.json` casa, com a nova não, e a T-2604 escreve o teste completo (`tests/atualizar-etapa-antiga.test.py`).

**D6, medido com o protótipo** (fora do kit; o código do kit é awk POSIX):
- 14 de 19 formas comuns de citação achadas, 0 falsos alarmes em 4 de ruído (raiz: `app.py`, `package.json`, `go.mod`, `main.go`), e 9 de 9 dos casos extras: `views.py`, `handler.go` e `page.tsx` repetidos só casam na pasta certa; `latest_news.py` e `Testimonial.tsx` não são teste; `'../Tela.vue'`, `'./api.js'`, `'../Button'` para `Button/index.tsx` e `from app.services import user` acham. As 5 que não acham são os limites declarados.
- Na árvore de 5b5cf48 (a aprovação da 201226): 144 pares em 9 tarefas e 57 testes, contra 175 do protótipo anterior e 281 do desenho descartado (as duas contagens são das medições anteriores desta sessão). Dos 3 testes que quebraram, 2 aparecem (`tests/versao.test.py` e `tests/modelos-coerencia.test.py`); o `tests/instalar.test.py` era da T-2504 aberta, que o aviso conta como coberta, e só aparece quando ela conclui.
- Tempo, com 7.501 arquivos versionados e 400 testes que casam, medido com a suíte rodando ao lado: 7,7 s no validador de hoje e 4,6 s no protótipo.

## Suposições

| ID | Suposição | Status | Resolução |
|---|---|---|---|
| ASM-2600 | O `awk` do macOS e o `mawk` do Ubuntu leem o casamento novo igual | aberta | T-2601 e o CI (item do `NÃO CONFERIDO`) |
| ASM-2601 | A `etapa` do OpenCode, que roda numa sessão por etapa, também soma o caminho e valida | aberta | T-2605, pela execução real |

## Perguntas em aberto

- nenhuma.

## Grafo de execução

```plano
limite: 3
devs: 1
justificativa: 7 tarefas; o `comunicar` com o prompt da frente, o validador e os executores abrem juntos (arquivos que não se cruzam); a regra da `etapa` e a spec com a atualização esperam o validador e rodam juntas; a prova de verdade e o rascunho do CHANGELOG fecham a fase, depois de tudo que elas provam e contam

### T-2600 — O `comunicar` do dev só e o prompt da frente sem o `escreve` [pendente]
- refs: AC-2606
- depende: -
- escreve: pecas/scripts/frentes/comunicados.sh, pecas/scripts/frentes/frentes.test.sh, pecas/scripts/frentes/prompts.sh, pecas/scripts/frentes/prompts.test.sh, pecas/scripts/frentes/assumir.test.sh
- possui: -
- le: -
- contexto: a D8; pecas/scripts/frentes/comunicados.sh (o bloco `comunicados`, que já aceita um plano aberto de um dev com `contar_abertas`, e o bloco `comunicar`, que chama `sessao_ler || {`); pecas/scripts/frentes/frentes.test.sh (os casos `comunicar-um-dev`, `comunicar-sem-frente` e `comunicados-um-dev`: o molde); pecas/scripts/frentes/prompts.sh:264 (a linha `- escreve:` do prompt) e :496 (a recusa "prompt velho", que já diz o comando); pecas/scripts/frentes/prompts.test.sh (os casos `molde-byte-a-byte`, `tarefa-em-um-so` e `conferir-velho`, que dependem da linha, e o :529-540, que muda o `escreve` para fazer o prompt ficar velho); pecas/scripts/frentes/assumir.test.sh (o plano de 2 devs e a recusa do prompt velho)
- prova: ANTES, `frentes.sh comunicar todas "x"` num plano aberto com `devs: 1` e sem registro sai 1 com "sem frente gravada", e a primeira soma ao `escreve` de um plano de 2 devs deixa o `assumir` recusando "prompt velho"; DEPOIS, o `comunicar` grava a entrada direto sob `## Comunicados`, sem subseção, e sai 0 com o id (com `devs: 2`, dois planos abertos ou nenhum, sai 1 e nada é gravado); o prompt gerado não traz a linha `- escreve:`; o caso `soma-ao-escreve`: a frente 1 soma e envia, o `assumir` da frente 2 e o repetido da frente 1 saem 0; o `conferir-velho` passa a ficar velho por outra mudança do plano
- verifica: sh pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/prompts.test.sh && sh pecas/scripts/frentes/assumir.test.sh
- executor: pleno
- decidir: código não lido: o `comunicados.sh` (`contar_abertas`, `sessao_ler` e `ler_casos`), para a frente implícita reaproveitar a contagem de planos abertos sem abrir um segundo caminho que invente frente

### T-2601 — O aviso acha melhor e a tarefa concluída não colide [pendente]
- refs: AC-2600, AC-2601
- depende: -
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh, pecas/scripts/fixtures/montagem/escreve-sem-o-teste-casamento.md, pecas/scripts/fixtures/montagem/colisao-com-concluida.md, pecas/scripts/fixtures/montagem/colisao-entre-frentes.md, pecas/scripts/fixtures/montagem/contrato-teste-concluido.md
- justificativa_pleno: o casamento do aviso e as três checagens de colisão são o mesmo desenho no mesmo script, e cada fixture é o plano de um caso do `mg_novo`: não há repetição a descer ao mecanico
- possui: -
- le: -
- contexto: a D3 e a D6; pecas/scripts/verificar-plano.sh (a função `confere_escreve_sem_teste`, a checagem "escrevem ... sem dependencia" do par `i, j`, a "le ... no contexto" da mesma etapa e a do dono de contrato, "le ... e escreve arquivo do dono"); pecas/scripts/verificar.test.sh:1079-1140 (os casos `escreve-sem-o-teste*` e o `mg_novo`/`mg_conf`: o molde)
- prova: ANTES, o aviso só acha o caminho inteiro, conta `.txt` e o que o kit instala como teste, ordena pela contagem de caminhos que cada teste cita, e a tarefa concluída colide (mesmo arquivo, `contexto`, teste do dono de contrato); DEPOIS, o casamento da D6 acha cada forma (um caso por forma e por limite, mais o da raiz, o do nome com acento, o da pasta e o do arquivo do kit instalado), a saída continua AVISO com a mensagem de hoje, a tarefa concluída da mesma frente sai das três checagens (só o teste do dono, na do contrato) e duas abertas, ou duas frentes, seguem em FALHA; com 7.500 arquivos e 400 testes que casam, não é mais lento que o de hoje (7,7 s medidos)
- verifica: sh pecas/scripts/verificar.test.sh
- executor: pleno
- decidir: portabilidade: o casamento e a leitura do import relativo em awk POSIX, com o mesmo resultado no `mawk` do Ubuntu e no `awk` do macOS

### T-2602 — A `etapa` soma o arquivo que falta e segue [pendente]
- refs: AC-2602, AC-2603
- depende: T-2601
- motivo_depende: o texto da regra diz que a colisão com tarefa concluída não reprova, e isso é o que o validador da T-2601 passa a fazer
- escreve: manutencao/agentes/etapa.md, pecas/claude/agents/etapa.md, pecas/opencode/agents/etapa.md, pecas/spec/SKILL.md, pecas/spec/templates/roteamento.md, tests/etapa.test.py, tests/juiz-regra.test.py
- justificativa_pleno: as duas cópias da `etapa` saem do gerador a partir da fonte, e a frase do SKILL e do roteamento é a mesma regra que os dois testes exigem: é um texto só, sem repetição a descer ao mecanico
- possui: -
- le: -
- contexto: a D1 a D5; manutencao/agentes/etapa.md (a regra 3, a árvore suja, e a 17, o erro de montagem, que vira duas; as cópias saem de `python3 manutencao/gerar-agentes.py`; o corpo tem teto de 10240 bytes); pecas/spec/SKILL.md:142 ("Fora de `escreve`, o worker não edita"), :164 (retomar com a árvore suja) e :172-173 (o `Quem corrige`); pecas/spec/templates/roteamento.md:143 (a mesma frase); tests/juiz-regra.test.py:131-134 e :215 (a frase "quem executa não edita Contratos, AC, `escreve`, `depende` nem decisões do plano", que a regra reescreve) e tests/etapa.test.py (como cada regra da `etapa` é conferida e mutada)
- prova: ANTES, o SKILL, o roteamento e a `etapa` dizem que quem executa não edita o `escreve`, e o `juiz-regra` exige essa frase; DEPOIS, a frase da D1 está no SKILL, na `etapa` (fonte e as duas cópias) e no roteamento, com a linha `- soma T-NNN:`, a `justificativa_pleno` acima de 5, a espera na colisão aberta da mesma etapa, a soma do `depende` na posterior, o critério de "trava e segurança" e a exceção do arquivo vivo na retomada; o corpo da `etapa` cabe nos 10240 bytes (cortar palavras dos itens, e o detalhe dos casos raros vai ao catálogo); o `juiz-regra.test.py` e o `etapa.test.py` conferem a regra e a mutam
- verifica: python3 manutencao/gerar-agentes.py --verificar && sh tests/verificar-preambulo.test.sh && python3 tests/etapa.test.py && python3 tests/juiz-regra.test.py && python3 tests/agentes.test.py
- executor: pleno
- decidir: código não lido: o `tests/juiz-regra.test.py` (as frases que ele exige do SKILL e do roteamento), para a regra nova não tirar nada que ele pede

### T-2603 — Os executores sabem que o AC pode mudar o teste [pendente]
- refs: AC-2604
- depende: -
- escreve: manutencao/agentes/pleno.md, manutencao/agentes/mecanico.md, pecas/claude/agents/pleno.md, pecas/claude/agents/mecanico.md, pecas/opencode/agents/pleno.md, pecas/opencode/agents/mecanico.md
- possui: -
- le: -
- contexto: manutencao/agentes/pleno.md:45 (a regra 10, "Teste existente muda o ambiente, nunca o que prova") e manutencao/agentes/mecanico.md:30 (a regra 9); o `python3 manutencao/gerar-agentes.py` grava as quatro cópias; tests/agentes.test.py:135 (exige "nunca o que prova" nas quatro)
- prova: ANTES, a regra diz "nunca o que prova" sem exceção; DEPOIS, nas duas fontes e nas quatro cópias, "nunca o que prova, salvo a afirmação que o AC da tarefa mudou", e o `agentes.test.py` segue verde
- verifica: python3 manutencao/gerar-agentes.py --verificar && python3 tests/agentes.test.py
- executor: mecanico

### T-2604 — A spec, a atualização e a documentação levam a regra [pendente]
- refs: AC-2605
- depende: T-2601
- motivo_depende: o catálogo descreve o aviso `escreve-sem-o-teste` como o validador da T-2601 o deixa
- escreve: pecas/spec/templates/feature.md, pecas/spec/templates/erros-de-montagem.md, tests/montagem.test.py, tests/skill-spec.test.py, ATUALIZAR.md, docs/DOCUMENTACAO.md, maquina.json, tests/instalar-pendencias.test.py, tests/atualizar-etapa-antiga.test.py
- justificativa_pleno: as quatro regras da spec, o catálogo, o Passo 4, a entrada do `maquina.json` e o teste da atualização contam a mesma mudança, e cada arquivo tem a sua frase: não há repetição a descer ao mecanico
- possui: -
- le: -
- contexto: a D7 e a D9; pecas/spec/templates/feature.md (a regra do `verifica` "roda só no que a tarefa escreve", e a linha do `### NÃO CONFERIDO`); pecas/spec/templates/erros-de-montagem.md (o formato de uma classe: `### nome`, "O que é", "Checagem", "Caso", "Exemplo", que o `tests/montagem.test.py` confere campo a campo) e a classe `escreve-sem-o-teste`; docs/DOCUMENTACAO.md:586 e :849; ATUALIZAR.md (o Passo 4); maquina.json (`lacunas_aposentadas`, com a entrada do servidor como molde); instalador/pendencias.py:120 (`lacunas_aposentadas`); o molde do teste: tests/atualizar-instancias.test.py; tests/instalar-pendencias.test.py (confere que `lacunas_aposentadas` tem uma entrada só, a do servidor, e a frase exata dela)
- prova: ANTES, o `feature.md` manda o `verifica` rodar só no que a tarefa escreve, sem a exceção do texto trocado, e o destino do `NÃO CONFERIDO` não diz `dono`; o catálogo não tem a classe do arquivo que falta; o `atualizar` de um projeto da v1.6.2 não diz nada da `etapa`; DEPOIS, as quatro regras estão no `feature.md`, o catálogo tem a classe `escreve-faltando` no formato que o teste confere, o `atualizar` dá o passo para a `etapa` da 1.6.2 e não para a nova, e o `ATUALIZAR.md` e o `DOCUMENTACAO.md` dizem a regra
- verifica: python3 tests/montagem.test.py && python3 tests/skill-spec.test.py && python3 tests/atualizar-etapa-antiga.test.py && python3 tests/instalar-pendencias.test.py && python3 tests/atualizar-instancias.test.py && python3 tests/doc-ambiente.test.py && python3 tests/manifesto.test.py
- executor: pleno
- decidir: pergunta: a exceção do texto trocado entra na regra do `verifica` | numa regra à parte logo abaixo dela

### T-2605 — A regra roda de verdade, nos dois runtimes [pendente]
- refs: AC-2607
- depende: T-2600, T-2601, T-2602, T-2603, T-2604
- motivo_depende: a execução real usa o kit inteiro, instalado pelo pacote: o validador, a `etapa`, os executores, o prompt da frente e a spec
- escreve: manutencao/avaliacao/avaliar.py, manutencao/avaliacao/avaliar.test.py, manutencao/avaliacao/montagem/suite.json, manutencao/avaliacao/montagem/montar.sh, manutencao/avaliacao/montagem/casos/esquece-o-teste/tarefa.md, manutencao/avaliacao/montagem/casos/esquece-o-teste/conferir.sh, manutencao/avaliacao/montagem/casos/esquece-o-teste/solucao.sh, manutencao/avaliacao/montagem/casos/esquece-o-teste/caso.json, manutencao/avaliacao/montagem/casos/muda-o-ac/tarefa.md, manutencao/avaliacao/montagem/casos/muda-o-ac/conferir.sh, manutencao/avaliacao/montagem/casos/muda-o-ac/solucao.sh, manutencao/avaliacao/montagem/casos/muda-o-ac/caso.json
- justificativa_pleno: a suíte tem o formato do harness (montar, mais tarefa, juiz, referência e orçamento por caso, em dois casos) e o `rodar` com a saída nova mexe nos três casos do `avaliar.test.py` que esperam saída 0: são doze arquivos de um desenho só, sem molde a repetir
- possui: -
- le: -
- contexto: manutencao/avaliacao/avaliar.py (o uso, no começo: `conferir`, `rodar`, `--casos`; o `cmd_rodar` termina em `return 0`, e o `veredito` por caso) e manutencao/avaliacao/avaliar.test.py:137 (o "rodar sai 0 e grava o resultado" com um caso que alterna, e os dois casos de tempo esgotado e de motivo, que esperam saída 0 e passam a esperar 1); manutencao/avaliacao/sintetico/montar.sh e casos/plano-lista-desejos (o molde de suíte); tests/portas.test.sh:1-60 (o `npm pack` do HEAD e o `npm exec --offline` do tarball, com o HOME isolado); a D10
- prova: ANTES, não há execução real da regra e o `rodar` sai 0 mesmo com tudo falhando; DEPOIS, o `rodar` sai 1 se algum veredito não for `passa` (e os três casos do `avaliar.test.py` passam a esperar isso); o `montar.sh` instala o kit pelo tarball local num projeto pequeno e põe um plano com um teste que o `escreve` esquece, o `esquece-o-teste` chega ao fim nos dois runtimes com o caminho somado e a linha `- soma` em `## Execução`, e o `muda-o-ac` para com `MONTAGEM`; o `conferir` reprova o estado inicial e aprova a referência sem gasto. O `rodar` do `verifica` leva quatro execuções de até 900 s: o worker o roda em segundo plano
- verifica: python3 manutencao/avaliacao/avaliar.py conferir manutencao/avaliacao/montagem && python3 manutencao/avaliacao/avaliar.test.py && python3 manutencao/avaliacao/avaliar.py rodar manutencao/avaliacao/montagem --runtime claude,opencode --repeticoes 1
- executor: pleno
- decidir: portabilidade: o `montar.sh` instalar o pacote local sem rede, com os modelos do OpenCode das variáveis `AVAL_OC_*`, e o juiz achar a linha `- soma` e o caminho somado igual nos dois runtimes

### T-2606 — O rascunho do CHANGELOG da 1.7.0 [pendente]
- refs: AC-2608
- depende: T-2600, T-2601, T-2602, T-2604
- motivo_depende: o rascunho conta o que as outras tarefas entregaram, e nenhuma delas deixa arquivo que ele leia
- escreve: docs/plans/211226-montagem-de-plano/changelog-1.7.0.md
- possui: -
- le: -
- contexto: docs/plans/201226-instalador-sem-duvida/changelog-1.7.0.md (o formato: o título `## v1.7.0`, o aviso de rascunho e uma entrada por mudança, com **Mudança de comportamento** quando há); as ACs deste plano
- prova: ANTES, a regra nova não tem entrada; DEPOIS, o rascunho traz uma entrada por regra (a `etapa` que soma o arquivo, o aviso melhor, a colisão com a tarefa concluída, o `comunicar` do dev só, as regras da spec e o aviso do `atualizar`), com a **Mudança de comportamento** do prompt da frente e o comando que regenera os prompts de um plano em andamento, e o `CHANGELOG.md` real fica como está
- verifica: test -s docs/plans/211226-montagem-de-plano/changelog-1.7.0.md && git diff --quiet HEAD -- CHANGELOG.md
- executor: mecanico
```

## Rollback

- Reverter os commits da fase na ordem inversa. Nada do que o plano escreve fica nos projetos além das peças que a atualização copia (o validador, o `frentes.sh`, a skill e o roteamento) e do que ela avisa (a `etapa`, o `feature.md` e o catálogo, que são instâncias).
- Cada tarefa tem o seu commit e se reverte sozinha. Reverter a T-2601 devolve o aviso de antes e a colisão com a tarefa concluída; reverter a T-2602 devolve a regra de que quem executa não edita o `escreve`; reverter a T-2600 devolve a linha `- escreve:` do prompt, e os prompts em andamento voltam a ser conferidos pelo comando do rascunho do CHANGELOG.
- Nenhum código fica morto: a regra "quem executa não edita o `escreve`" sai na T-2602, e o casamento antigo do aviso, com a contagem que o ordenava, sai na T-2601.

## Fecho

No fim da fase:

1. `sh testar.sh` verde como portão.
2. `sh pecas/scripts/verificar-plano.sh docs/plans/211226-montagem-de-plano.md` sem FALHA com o validador novo.
3. A execução real da T-2605 colada na `## Execução`, com o `escreve` somado e a linha de cada runtime.
4. `python3 pecas/claude/medir-consumo.py` no fim, colado na `## Execução`.
5. `grep -c '^- soma T-' docs/plans/211226-montagem-de-plano.md` conta as somas que a fase fez, e a próxima fase confere com `sh pecas/scripts/verificar-plano.sh --montagem` que não traz caso `escreve-sem-o-teste` em `## Comunicados`.

### NÃO CONFERIDO

| Item | Destino | Prova que fecha |
|---|---|---|
| O casamento novo roda no `awk` do macOS como no `mawk` do Ubuntu (a máquina de prova tem só o `mawk`) | dono | o CI das três células verde, conferido por `sh pecas/scripts/frentes.sh ci --fechar` depois do push |
| Os commits de código sobem ao `lancamento/1.7.0` sem conflito, depois dos da 201226 | dono | `git format-patch --stdout -1 <commit> -- . ':!docs/plans' | git am` de cada um, em ordem, num worktree do ramo |
| `dono`, `faixa` e a `trava-frente` deixam a frente editar o arquivo somado, com 2 devs (lido no código, não rodado) | T-2600 | o caso `soma-ao-escreve` do `assumir.test.sh`, mais o `frentes.sh dono` sobre um plano de 2 devs com a soma |
| A regra funciona no OpenCode, com uma `etapa` por sessão | T-2605 | o `esquece-o-teste` e o `muda-o-ac` com o veredito `passa` no runtime `opencode` |

## Comunicados

Nenhum caso até agora.

## Execução

Nada executado: o plano está proposto.

## Conferência

Painel: 2 juízes · coerência e execução e trava e segurança, sobre o desenho anterior (que trocava o aviso por FALHA, com seção de testes fora do `escreve`, busca de texto, medida de texto e aviso de tarefa grande). Esse desenho não fechou em três rodadas:

- Rodada 1: 3 BLOQUEIA, 3 CORRIGE, 2 NOTA. A cobertura por tarefa de etapa igual ou anterior calava casos reais (0819 e 0855).
- Fechamento da rodada 1: não fecha, 2 BLOQUEIA, 2 CORRIGE, 2 NOTA, pela mesma causa; a sessão trocou a cobertura por uma regra só.
- Rodada 3 (`claude-opus-5-6`, acima do painel, a pedido do dono): não fecha, 3 BLOQUEIA e 3 CORRIGE. A lista dos achados desta rodada não estava no arquivo quando o plano foi refeito.
- A troca de desenho: pesado e com afirmações que ninguém tinha rodado. O dono aprovou refazer e pediu para fechar: cada afirmação deste plano vem de um comando rodado num clone ou de uma linha lida.

### Rodada do desenho novo (21/12/2026, sobre o commit 6ba9b2c)

Painel: 2 juízes · coerência e execução (T-2600 a T-2604) · trava e segurança (T-2601)
Acima do painel: coerência e execução, a pedido do dono
coerência e execução · opus · 1 BLOQUEIA, 5 CORRIGE · não fecha
coerência e execução · opus · 2 BLOQUEIA, 4 CORRIGE · não fecha
Aceitos: o prompt da frente copia o `escreve` e o `assumir` recusa depois da soma (T-2600); a regra não chega a quem já usa o prumo, e a `etapa` antiga tem de ser atendida pela sessão (D1, D9, T-2602, T-2604); a tarefa concluída sai da colisão e do contexto, e do teste do dono de contrato (D3, T-2601); a espera na mesma etapa e a soma do `depende` na posterior (D3, D4); o caminho entra na tarefa aberta quando a dona está concluída (D5); sem rótulo novo (D1); a exceção "salvo a afirmação que o AC mudou" (T-2603); a retomada com o arquivo vivo sujo (AC-2603); o critério de "trava e segurança" (D2); `DOCUMENTACAO.md` (T-2604); o `rodar` que sai 1 (T-2605); a linha fixa `- soma` (D1); o aviso com poucas regras e sem a contagem (D6).
Correção trocada no item 2: um juiz propôs pôr a regra inteira na SKILL; a SKILL é `sinal: claude`, e o OpenCode ficaria sem ela. A regra fica na `etapa`, nos dois runtimes, e a SKILL diz o mesmo para quem conduz.
