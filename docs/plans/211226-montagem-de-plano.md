# A montagem do plano sem parada: o arquivo que falta entra no `escreve` e a fase segue

> 21/12/2026 · kit `prumo` · arquivo vivo · status: proposto · devs: 1 ·
> Nasce do pedido do dono em 21/12/2026, depois que a fase do plano `201226-instalador-sem-duvida` parou 9 vezes por erro de montagem (`grep -c 'MONTAGEM' docs/plans/201226-instalador-sem-duvida.md` dá 9). Este plano refaz o desenho das três rodadas anteriores, que era pesado e afirmava coisas que ninguém tinha rodado. Sai na 1.7.0, junto com o da 201226.
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado.

pode sair: não — proposto; nenhuma tarefa começou. Quando fechar, sai na 1.7.0 pelo cherry-pick dos commits de código, depois dos da 201226; o commit de versão é do dono.

## Contexto

Quase toda parada teve a mesma forma: um arquivo que a tarefa precisava mudar (um teste que congela a frase antiga, um arquivo de código com o termo) estava fora do `escreve` dela, quem executa não podia mexer, e a fase voltava ao dono. Exigir na aprovação uma lista completa, com motivo por teste, foi medido e descartado: 281 pares de tarefa e teste, para 3 testes que quebraram de fato, e quem monta colaria qualquer motivo.

O desenho novo tem quatro partes pequenas: **A**, a `etapa` soma o arquivo que falta ao `escreve` e segue; **B**, o aviso da aprovação acha melhor e com menos ruído; **C**, quatro regras de montagem na spec; **D**, o `comunicar` aceita o plano de um dev só.

O que foi rodado, num clone do kit (`git clone` e `git checkout` de cada commit, com o validador do próprio commit):

- **Somar o caminho a uma tarefa em andamento passa no validador**, no grafo real: o `tests/versao.test.py` na T-2513 (e369b6e), o `instalador/respostas.py` na T-2506 (e369b6e), o `instalador/tela/fim.py` e o `tests/instalar-fim.test.py` na T-2521 (8b11765): `plano ok`, as mesmas etapas. A soma não muda a etapa de ninguém: só o `depende` muda.
- **O limite de 5 caminhos do `pleno` reprova a soma** (T-2506 com 3 testes a mais, em 61ef077: FALHA "pleno com 8 caminhos"). Com `justificativa_pleno` na mesma edição passa. Se a tarefa já tem a linha, o texto novo vai nela: campo duplicado é FALHA.
- **A colisão com tarefa concluída da mesma etapa reprova hoje.** O `tests/instalar-saida.test.py` na T-2521 (8b11765): FALHA "T-2506 e T-2521 escrevem ... sem dependencia", embora a T-2506 esteja concluída. Com uma linha no validador (a tarefa concluída fica fora da checagem de colisão) passa, e o `sh pecas/scripts/verificar.test.sh` segue com 377 casos ok. Foi o que fez o desenho de antes dizer "sem mudança" onde há uma.
- **O contrato reprova a soma.** `tests/instalar-ajuda.test.py` na T-2506 (61ef077): FALHA "le ContratoAjuda e escreve arquivo do dono T-2502". Isso é mudar contrato, e continua parando.
- **Outro plano aberto que escreve o arquivo reprova a soma** (FALHA "declare `depois:` ou mude o arquivo"), e o `frentes.sh dono <arquivo>` diz a frente dona com mais de um dev.
- **O hook `trava-aprovacao` não atrapalha:** ele só valida a escrita que passa o status a `aprovado` (`pecas/claude/hooks/trava-aprovacao.py:156` sai sem validar quando o plano já está aprovado). A `etapa` já edita o plano a cada tarefa, para marcar `[concluida]`.
- **O `pleno` e o `mecanico` já fazem o que a regra pede do worker:** "Decisão que afete arquivo fora do escopo é reportada, não executada" (`manutencao/agentes/pleno.md`, regra 1) e "O que parecer faltar vai a `RESTA`" (regra 8 dos dois). O `condutor` só conduz. O que muda é a `etapa`, que gera o prompt do worker e conhece o grafo.

Os 9 casos da 201226, com A, B, C e a colisão (D3):

| Caso | O que faltava | Fase para? | Regra e prova |
|---|---|---|---|
| 0740 | `tests/versao.test.py` fora do `escreve` da T-2513 | não | A; soma passa (e369b6e) |
| 0741 | `instalador/respostas.py` com `kit.json` solto, sem tarefa dona | não | A; soma na T-2506 passa (e369b6e) |
| 0742 | `varredura.py` com "sobreposto"; e o título do passo dos modelos, que nenhum AC pedia | `varredura.py` não; o título sim | A, com espera da T-2503 (colisão aberta, D3); o título é AC novo, do dono |
| 0743 | as Notas técnicas diziam o contrário da D4 | sim | nenhuma: texto do plano contra decisão do plano, o dono corrige |
| 0744 | oito frases com "sobreposto" em `escolhas.py` e `remocao.py`, e dois testes que as congelam | não | A; as 4 somas na T-2507 passam (605c0ca), e a busca da C teria achado todas |
| 0819 | três testes fora do `escreve` da T-2506 | dois não, um sim | A com `justificativa_pleno` (passa, 61ef077); o `tests/instalar-ajuda.test.py` é arquivo do dono de contrato (FALHA, 61ef077) |
| 0838 | `fim.py` e `tests/instalar-fim.test.py` fora do `escreve` da T-2521 | não | A; soma passa (8b11765) |
| 0855 | `tests/instalar-saida.test.py`, da T-2506 concluída | não | A e D3; FALHA hoje, passa com a mudança (8b11765) |
| 1259 | frase de 26 palavras que a D10 fixava; e "docblock" em `maquina.json` | a frase sim; o `maquina.json` não | C acha a frase mais cedo, mas a D10 é decisão do plano, do dono; o `maquina.json` é A, com espera da T-2515 (aberta na mesma etapa; FALHA de colisão em 4afdc31, passa depois do commit dela) |

Sobram, então, três casos que ainda param, sem forçar: o contrato (0819, um arquivo), o AC novo (0742, o título) e a decisão do plano (0743 e o 1259, a frase). São os que a regra A manda ao dono.

## Fora de escopo

- **FALHA por teste descoberto:** a FALHA reprovava o plano por teste que quase nunca quebra (3 em 281), e a lista com motivo foi o que o dono descartou. O aviso fica aviso, e nenhum plano em andamento quebra na atualização.
- **A seção `## Testes fora do escreve`:** só existia para a FALHA.
- **A seção `## Textos que mudam` e o `--medir-texto`:** a busca do texto antigo passa a ser um item do `verifica`, sem código novo (C).
- **O aviso `tarefa-grande`:** a medida tinha dois casos, e o teto de 60 respostas depende também do que a tarefa faz.
- **As metas de consumo:** o consumo da execução é comportamento dos executores, e vai a outro plano.
- **Rodar os testes na validação:** o validador não executa nada do plano.
- **O `CHANGELOG.md` real, a versão, a tag e a publicação:** do dono.

## Decisões

- **D1. A regra central, na execução.** Se a tarefa precisa mudar um arquivo fora do `escreve` para cumprir o AC dela ou para o teste voltar a passar, a `etapa` soma o caminho ao `escreve` da tarefa no plano, valida o plano de novo e segue. Uma linha em `## Execução` registra o caminho e o porquê. O worker continua como hoje: não edita fora do `escreve`, para e devolve em `RESTA` a linha `PRECISA: <caminho> · <por quê>`, e quem decide é a `etapa`. O caminho entra no plano antes da edição, e a tarefa volta ao worker com o diff parcial na árvore: assim a retomada com a árvore suja, o commit por caminho e a checagem de colisão funcionam sem mudança. A volta com o caminho somado não conta como falha do worker. O teste só acompanha o que o AC mudou: nunca se apaga, pula nem afrouxa uma verificação.
- **D2. O que continua parando.** A `etapa` registra `MONTAGEM`, como hoje, e a fase espera o dono quando a mudança: pede mudar AC, contrato, `depende` ou decisão do plano (o validador recusa o arquivo do dono de um contrato que a tarefa lê); é de outra frente ou de outro plano aberto (o validador recusa, ou o `frentes.sh dono` diz); é arquivo de trava ou segurança numa tarefa que não é de trava; ou colide com tarefa aberta de etapa posterior (só um `depende` resolve).
- **D3. Colisão com tarefa da mesma etapa.** Se a colisão é com tarefa aberta da mesma etapa, a `etapa` não para: espera o commit da outra e então soma o caminho. Para isso o validador deixa a tarefa concluída fora da checagem "escrevem X sem dependencia" (uma linha, provada no clone). Duas tarefas abertas sem `depende` seguem em FALHA.
- **D4. Passou de 5 caminhos no `pleno`.** A `etapa` acrescenta, na mesma edição, a `justificativa_pleno` (ou o texto dela, se já existe) com o caminho somado e o porquê. Diretório nunca se soma: só arquivo. O `mecanico` não tem limite.
- **D5. O aviso da aprovação (B).** `escreve-sem-o-teste` segue AVISO, com a mensagem de hoje (uma linha por tarefa, até 3 testes e o total). **Teste** é o arquivo versionado com marca de teste no nome (`.test.`, `.spec.`, `_test.`, `_spec.`, `Test`, `Tests`, `test_`, `.cy.`) ou numa pasta `test`, `tests` ou `__tests__`, menos os de dado (`.txt`, `.md`, `.json`, `.yml`, `.yaml`, `.csv`, `.xml`) e menos o que o kit instala (`spec/_fontes/`, `.claude/`, `.opencode/`). **Afetado** é o teste que, para um arquivo F do `escreve`: (1) traz o caminho de F inteiro; ou (2) tem, numa linha de importação (`import`, `from`, `require`, `use`, `using`, `include`, `load`, `source`), a última pasta e o nome de F sem extensão, com `/`, `.` ou `\` como separador, sem diferença de caixa; ou (3) tem, numa linha de importação, um caminho relativo (`./`, `../`) que, resolvido a partir da pasta do teste, é F sem extensão; ou (4) tem o mesmo nome de F depois de tirada a marca de teste e com a mesma extensão (`ajuda.test.js` e `test_ajuda.py` para `ajuda.js` e `ajuda.py`; `index` e `__init__` não casam). F na raiz casa só pelo nome com extensão (`app.py`, não `app`). Pasta no `escreve` se expande pelos arquivos versionados dela. A busca usa `git -c core.quotepath=off ls-files`, para o nome com acento aparecer. O protótipo achou 13 a 14 de 19 formas comuns de citação e baixou 281 pares para 175 na árvore real da 201226. Fica no limite declarado: o teste que monta o caminho por variável.
- **D6. As regras de montagem (C).** Vão ao `feature.md` e ao `erros-de-montagem.md`, e ao `verifica` do plano, sem código novo: (1) o AC que troca um texto se prova com `git grep` da frase antiga no projeto inteiro (o `verifica` acha onde ela estiver), e não numa lista de arquivos; a vizinha da mesma etapa fica fora da busca por `:!<caminho>`; (2) a tarefa que cria uma medida vem antes das que escrevem o que ela mede; (3) a frase que o plano fixa palavra por palavra passa por essa medida antes da aprovação, quando a medida já existe; (4) o destino do `NÃO CONFERIDO` é tarefa, AC ou `dono` (o `feature.md`, linha do `### NÃO CONFERIDO`, ensina "tarefa ou AC", e a palavra `dono`, que a 201226 usou, não está lá).
- **D7. O `comunicar` do dev só.** Sem frente gravada, com exatamente um plano aberto e esse plano com `devs: 1`, a frente é o plano, como o `comunicados` (a leitura) já faz. Com `devs` 2 ou mais, dois planos abertos ou nenhum, a recusa "sem frente gravada" fica. O prompt da frente (`prompts.sh`) passa a dizer que o `escreve` das tarefas da frente se soma só pela regra D1, porque hoje ele diz que, no plano, só o status e a subseção da frente se escrevem.
- **D8. A prova de verdade.** Uma suíte de avaliação nova roda a fase num projeto pequeno, instalado pela porta npm local (`npm pack` do HEAD e `npm exec --offline`, como o `tests/portas.test.sh`), com `claude -p` e `opencode run`. Dois casos: o plano esquece um teste de propósito e a fase chega ao fim sem parar; e o AC teria de mudar, e ela para com `MONTAGEM`. O Claude Code e o OpenCode rodam aqui (`opencode models` lista `opencode-go/mimo-v2.6-flash`, `-pro` e `deepseek-v4.1-flash`, que o `montar.sh` usa).
- **D9. A linha da 1.7.0.** Os commits de código sobem por cherry-pick, sem a pasta `docs/plans/`, depois dos da 201226. Nenhuma tarefa toca `maquina.json`.

## Histórias

### US-2600 — O aviso da aprovação acha o teste esquecido

Como `dev que monta um plano`, quero que o validador me avise do teste que importa o arquivo que a tarefa muda, sem encher a tela de avisos falsos, para eu o pôr no `escreve` antes de a fase começar.

#### AC-2600 — O aviso acha as formas comuns de citação e cala o ruído

- **Dado** um plano aberto com um git e testes que citam o arquivo F do `escreve` por import relativo, por pasta e nome, ou pelo mesmo nome sem a marca de teste, e testes que só têm palavras soltas, e arquivos instalados pelo kit
- **Quando** o dev roda `sh spec/_fontes/verificar-plano.sh <plano>`
- **Então** sai AVISO `escreve-sem-o-teste`, uma linha por tarefa, só com os testes de fato afetados (D5)
- **E** nunca sai FALHA por isso, e o plano segue com saída 0

Verificação:
1. `grep -qF 'escreve-sem-o-teste-casamento' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
2. `grep -qF 'escreve-sem-o-teste-nunca-falha' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`

#### AC-2601 — A tarefa concluída não colide

- **Dado** um plano com a tarefa A concluída e a B aberta, sem `depende` entre elas, que escrevem o mesmo arquivo
- **Quando** o dev roda o validador
- **Então** o plano passa, e o caminho somado à B não reprova
- **E** duas tarefas abertas sem `depende` que escrevem o mesmo arquivo seguem em FALHA

Verificação:
1. `grep -qF 'colisao-com-concluida-passa' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
2. `grep -qF 'colisao-entre-abertas-reprova' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`

### US-2601 — A fase não para pelo arquivo que falta

Como `dev que roda a fase`, quero que a `etapa` ajuste o `escreve` quando falta um arquivo, para a fase não voltar a mim por erro de montagem que ela mesma resolve.

#### AC-2602 — A `etapa` soma o caminho, valida e segue

- **Dado** uma tarefa em execução que precisa mudar um arquivo fora do `escreve`, e o worker que parou com `PRECISA: <caminho> · <por quê>`
- **Quando** a `etapa` recebe o retorno
- **Então** soma o caminho ao `escreve` da tarefa no plano, roda `verificar-plano.sh`, registra uma linha em `## Execução` e manda a tarefa de volta ao worker com o diff parcial
- **E** com a soma acima de 5 caminhos no `pleno`, põe a `justificativa_pleno` na mesma edição, e com colisão numa tarefa aberta da mesma etapa espera o commit dela

Verificação:
1. `grep -qF 'soma o caminho ao `escreve` da tarefa no plano' manutencao/agentes/etapa.md && grep -qF 'PRECISA:' manutencao/agentes/etapa.md && python3 manutencao/gerar-agentes.py --verificar && python3 tests/etapa.test.py`
2. `grep -qF 'justificativa_pleno' manutencao/agentes/etapa.md && grep -qF 'soma o caminho ao `escreve` da tarefa no plano' pecas/spec/SKILL.md && python3 tests/juiz-regra.test.py`

#### AC-2603 — Continua parando o que é do dono

- **Dado** uma tarefa que pede mudar AC, contrato, `depende` ou decisão do plano, arquivo de outra frente ou de trava, ou o que colide com tarefa aberta de etapa posterior
- **Quando** a `etapa` recebe o retorno do worker
- **Então** registra `MONTAGEM` em `## Comunicados`, devolve `STATUS: bloqueado` e não soma o caminho
- **E** o ajuste do teste só acompanha o que o AC mudou: nunca apaga, pula nem afrouxa uma verificação, e a regra está no SKILL e no roteamento

Verificação:
1. `grep -qF 'não soma o caminho' manutencao/agentes/etapa.md && python3 tests/etapa.test.py`
2. `grep -qF 'nunca apaga, pula nem afrouxa' pecas/spec/SKILL.md && grep -qF 'nunca apaga, pula nem afrouxa' pecas/spec/templates/roteamento.md && python3 tests/juiz-regra.test.py`

### US-2602 — A spec ensina a montar o plano certo

Como `dev que monta um plano`, quero que a spec diga as quatro regras que evitam a parada, para o plano já nascer certo.

#### AC-2604 — As quatro regras e o aviso estão na spec

- **Dado** o `feature.md` e o `erros-de-montagem.md` do kit
- **Quando** o dev lê o guia de montagem
- **Então** vê as regras da D6 (a busca do texto no projeto inteiro, a medida antes de quem a usa, a frase fixada medida antes da aprovação, o destino `dono`)
- **E** o catálogo diz que `escreve-sem-o-teste` é aviso na aprovação e que, na execução, a `etapa` soma o caminho (D1)

Verificação:
1. `grep -qF 'git grep' pecas/spec/templates/feature.md && grep -qF 'a tarefa que cria uma medida vem antes' pecas/spec/templates/feature.md && python3 tests/skill-spec.test.py`
2. `grep -qF 'a `etapa` soma o caminho' pecas/spec/templates/erros-de-montagem.md && python3 tests/montagem.test.py`

### US-2603 — Um dev só comunica sem registro

Como `dev que trabalha sozinho num plano`, quero gravar um comunicado sem registrar a frente à mão, para o caso entrar no `## Comunicados` como manda a regra.

#### AC-2605 — O `comunicar` aceita o plano de um dev só, e o prompt da frente diz a regra nova

- **Dado** um plano aberto com `devs: 1`, sem registro de frente e sem outro plano aberto
- **Quando** o dev roda `sh spec/_fontes/frentes.sh comunicar todas "<texto>"`
- **Então** a entrada é gravada sob `## Comunicados`, sem subseção, e o comando sai 0 com o id
- **E** com `devs: 2`, dois planos abertos ou nenhum, sai 1 com "sem frente gravada", e o prompt da frente diz que o `escreve` se soma só pela regra D1

Verificação:
1. `grep -qF 'comunicar-um-dev-sem-registro' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh`
2. `grep -qF 'comunicar-dois-devs-recusa' pecas/scripts/frentes/frentes.test.sh && grep -qF 'soma-ao-escreve' pecas/scripts/frentes/prompts.test.sh && sh pecas/scripts/frentes/prompts.test.sh`

### US-2604 — A regra roda de verdade

Como `dono do kit`, quero ver a fase rodar num projeto de verdade com um plano que esquece um teste, para saber que a regra funciona e não só que o texto existe.

#### AC-2606 — A fase chega ao fim sem parar, e para quando o AC teria de mudar

- **Dado** o projeto pequeno da suíte `manutencao/avaliacao/montagem`, instalado pela porta npm local, com o plano do caso `esquece-o-teste` e o do `muda-o-ac`
- **Quando** o dev roda `python3 manutencao/avaliacao/avaliar.py rodar manutencao/avaliacao/montagem --runtime claude,opencode --repeticoes 1`
- **Então** o `esquece-o-teste` chega ao fim nos dois runtimes, sem `STATUS: bloqueado`, com o caminho no `escreve` e a linha em `## Execução`
- **E** o `muda-o-ac` para com `MONTAGEM` e o AC intacto, nos dois runtimes

Verificação:
1. `python3 manutencao/avaliacao/avaliar.py conferir manutencao/avaliacao/montagem && python3 manutencao/avaliacao/avaliar.test.py`
2. `python3 manutencao/avaliacao/avaliar.py rodar manutencao/avaliacao/montagem --runtime claude,opencode --repeticoes 1 --casos esquece-o-teste,muda-o-ac`

#### AC-2607 — O dono tem o rascunho do CHANGELOG

- **Dado** o rascunho `docs/plans/211226-montagem-de-plano/changelog-1.7.0.md`
- **Quando** o dono prepara o lançamento
- **Então** acha uma entrada por regra: a etapa que soma o arquivo, o aviso melhor, a colisão com a tarefa concluída, o `comunicar` do dev só e as regras da spec
- **E** o `CHANGELOG.md` real não mudou

Verificação:
1. `grep -c '^- \*\*' docs/plans/211226-montagem-de-plano/changelog-1.7.0.md | grep -qv '^0$'`
2. `git diff --quiet HEAD -- CHANGELOG.md`

## Suposições

| ID | Suposição | Status | Resolução |
|---|---|---|---|
| ASM-2600 | O `awk` do macOS e o `mawk` do Ubuntu leem o casamento novo igual | aberta | T-2601 e o CI (item do `NÃO CONFERIDO`) |
| ASM-2601 | A `etapa` do OpenCode, que roda numa sessão por etapa, também soma o caminho e valida | aberta | T-2604, pela execução real |

## Perguntas em aberto

- nenhuma.

## Grafo de execução

```plano
limite: 3
devs: 1
justificativa: 6 tarefas; o `comunicar` e o validador abrem juntos (arquivos que não se cruzam); a regra da etapa e a spec esperam o validador e rodam juntas; a prova de verdade e o rascunho do CHANGELOG fecham a fase, depois de tudo que elas provam e contam

### T-2600 — O `comunicar` do dev só e o prompt da frente [pendente]
- refs: AC-2605
- depende: -
- escreve: pecas/scripts/frentes/comunicados.sh, pecas/scripts/frentes/frentes.test.sh, pecas/scripts/frentes/prompts.sh, pecas/scripts/frentes/prompts.test.sh
- possui: -
- le: -
- contexto: a D7; pecas/scripts/frentes/comunicados.sh (o bloco `comunicados`, que já aceita um plano aberto de um dev com `contar_abertas`, e o bloco `comunicar`, que chama `sessao_ler || {`); pecas/scripts/frentes/frentes.test.sh (os casos `comunicar-um-dev`, `comunicar-sem-frente` e `comunicados-um-dev`: o molde); pecas/scripts/frentes/prompts.sh:172 (a regra "Escreva só no que suas tarefas listam em `escreve`") e prompts.test.sh:301 (a linha exata)
- prova: ANTES, `frentes.sh comunicar todas "x"` num plano aberto com `devs: 1` e sem registro sai 1 com "sem frente gravada", e o prompt da frente diz que, no plano, só o status e a subseção se escrevem; DEPOIS, o `comunicar` grava a entrada direto sob `## Comunicados`, sem subseção, e sai 0 com o id; com `devs: 2`, dois planos abertos ou nenhum, sai 1 e nada é gravado; o prompt diz que o `escreve` das tarefas da frente se soma só pela regra do arquivo que falta
- verifica: sh pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/prompts.test.sh
- executor: pleno
- decidir: código não lido: o `comunicados.sh` (`contar_abertas`, `sessao_ler` e `ler_casos`), para a frente implícita reaproveitar a contagem de planos abertos sem abrir um segundo caminho que invente frente

### T-2601 — O aviso acha melhor e a tarefa concluída não colide [pendente]
- refs: AC-2600, AC-2601
- depende: -
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh, pecas/scripts/fixtures/montagem/escreve-sem-o-teste-casamento.md, pecas/scripts/fixtures/montagem/colisao-com-concluida.md
- possui: -
- le: -
- contexto: a D3 e a D5; pecas/scripts/verificar-plano.sh (a função `confere_escreve_sem_teste` e a checagem "escrevem ... sem dependencia" do par `i, j`); pecas/scripts/verificar.test.sh:1079-1140 (os casos `escreve-sem-o-teste*` e o `mg_novo`/`mg_conf`: o molde); um protótipo do casamento em Python existe fora do kit e serve só de consulta, o código é awk POSIX
- prova: ANTES, o aviso só acha o caminho inteiro (um teste que importa por pasta e nome, por import relativo ou pelo mesmo nome sem a marca de teste não aparece), conta `.txt` e o que o kit instala como teste, e a tarefa concluída colide; DEPOIS, o casamento da D5 acha cada forma (um caso por forma, mais o do arquivo da raiz, o do nome com acento, o da pasta no `escreve` e o do arquivo do kit instalado, que não aparece), a saída continua AVISO com a mensagem de hoje, e a tarefa concluída fica fora da checagem de colisão, com a de duas abertas ainda em FALHA
- verifica: sh pecas/scripts/verificar.test.sh
- executor: pleno
- decidir: portabilidade: o casamento e a leitura do import relativo em awk POSIX, com o mesmo resultado no `mawk` do Ubuntu e no `awk` do macOS

### T-2602 — A `etapa` soma o arquivo que falta e segue [pendente]
- refs: AC-2602, AC-2603
- depende: T-2601
- motivo_depende: o texto da regra diz que a colisão com tarefa concluída não reprova, e isso é o que o validador da T-2601 passa a fazer
- escreve: manutencao/agentes/etapa.md, pecas/claude/agents/etapa.md, pecas/opencode/agents/etapa.md, pecas/spec/SKILL.md, pecas/spec/templates/roteamento.md, tests/etapa.test.py, tests/juiz-regra.test.py, tests/skill-spec.test.py
- justificativa_pleno: as duas cópias da `etapa` saem do gerador a partir da fonte, e a frase do SKILL e do roteamento é a mesma regra que os três testes exigem: é um texto só, sem repetição a descer ao mecanico
- possui: -
- le: -
- contexto: a D1, a D2, a D3 e a D4; manutencao/agentes/etapa.md (a regra 4, o prompt do worker, e a 17, o erro de montagem; as cópias saem de `python3 manutencao/gerar-agentes.py`); pecas/spec/SKILL.md:142 ("Fora de `escreve`, o worker não edita") e :173 (o `Quem corrige`); pecas/spec/templates/roteamento.md:143 (a mesma frase); tests/juiz-regra.test.py:131-134 e :215 (a frase "quem executa não edita Contratos, AC, `escreve`, `depende` nem decisões do plano", que a regra nova reescreve) e tests/etapa.test.py (como cada regra da `etapa` é conferida e mutada)
- prova: ANTES, o SKILL, o roteamento e a `etapa` dizem que quem executa não edita o `escreve`, e o worker não tem a linha `PRECISA:`; DEPOIS, a frase da D1 está no SKILL, na `etapa` (fonte e as duas cópias) e no roteamento, com a linha `PRECISA:`, a `justificativa_pleno` na soma acima de 5, a espera na colisão aberta da mesma etapa e a lista do que continua parando; a frase "quem executa não edita" ganha a exceção do arquivo que falta, e os dois testes conferem a regra e a mutam
- verifica: python3 manutencao/gerar-agentes.py --verificar && python3 tests/etapa.test.py && python3 tests/juiz-regra.test.py && python3 tests/agentes.test.py && python3 tests/skill-spec.test.py
- executor: pleno
- decidir: código não lido: o `tests/juiz-regra.test.py` e o `tests/skill-spec.test.py` (as frases que eles exigem do SKILL e do roteamento), para a regra nova não tirar nada que eles pedem

### T-2603 — A spec ensina as quatro regras de montagem [pendente]
- refs: AC-2604
- depende: T-2601
- motivo_depende: o catálogo descreve o aviso `escreve-sem-o-teste` como o validador da T-2601 o deixa, e nenhuma delas deixa arquivo que a outra leia
- escreve: pecas/spec/templates/feature.md, pecas/spec/templates/erros-de-montagem.md, tests/montagem.test.py
- possui: -
- le: -
- contexto: a D6; pecas/spec/templates/feature.md (a regra do `verifica` "roda só no que a tarefa escreve", linhas 114-116, e a linha do `### NÃO CONFERIDO`, 222); pecas/spec/templates/erros-de-montagem.md:35-38 (a classe `escreve-sem-o-teste`, hoje "(aviso)"); tests/montagem.test.py (a lista de classes, :37)
- prova: ANTES, o `feature.md` manda o `verifica` rodar só no que a tarefa escreve, sem a exceção do texto trocado, não diz que a medida vem antes de quem a usa nem que a frase fixada passa pela medida, e o destino do `NÃO CONFERIDO` é "tarefa ou AC"; DEPOIS, as quatro regras da D6 estão no `feature.md`, e o catálogo diz que `escreve-sem-o-teste` é aviso na aprovação e que a `etapa` soma o caminho na execução
- verifica: python3 tests/montagem.test.py && python3 tests/skill-spec.test.py && python3 tests/doc-ambiente.test.py && python3 tests/manifesto.test.py
- executor: pleno
- decidir: pergunta: a exceção do texto trocado entra na regra do `verifica` | numa regra à parte logo abaixo dela

### T-2604 — A regra roda de verdade, nos dois runtimes [pendente]
- refs: AC-2606
- depende: T-2600, T-2601, T-2602, T-2603
- motivo_depende: a execução real usa o kit inteiro, instalado pelo pacote: o validador, a `etapa`, o prompt da frente e a spec
- escreve: manutencao/avaliacao/montagem/suite.json, manutencao/avaliacao/montagem/montar.sh, manutencao/avaliacao/montagem/casos/esquece-o-teste/tarefa.md, manutencao/avaliacao/montagem/casos/esquece-o-teste/conferir.sh, manutencao/avaliacao/montagem/casos/esquece-o-teste/solucao.sh, manutencao/avaliacao/montagem/casos/esquece-o-teste/caso.json, manutencao/avaliacao/montagem/casos/muda-o-ac/tarefa.md, manutencao/avaliacao/montagem/casos/muda-o-ac/conferir.sh, manutencao/avaliacao/montagem/casos/muda-o-ac/solucao.sh, manutencao/avaliacao/montagem/casos/muda-o-ac/caso.json
- justificativa_pleno: a suíte tem o formato do harness (montar, mais tarefa, juiz, referência e orçamento por caso, em dois casos), e cada caso tem o seu plano e o seu juiz: são dez arquivos de um desenho só, sem molde a repetir
- possui: -
- le: -
- contexto: manutencao/avaliacao/avaliar.py (o uso, no começo: `conferir`, `rodar`, `--casos`, o juiz que reprova o estado inicial e aprova a referência); manutencao/avaliacao/sintetico/montar.sh e casos/plano-lista-desejos (o molde de suíte); tests/portas.test.sh:1-60 (o `npm pack` do HEAD e o `npm exec --offline` do tarball, com o HOME isolado); a D8
- prova: ANTES, não há execução real da regra; DEPOIS, o `montar.sh` instala o kit pelo tarball local num projeto pequeno e põe um plano com um teste que o `escreve` esquece, o `esquece-o-teste` chega ao fim nos dois runtimes com o caminho somado e a linha em `## Execução`, e o `muda-o-ac` para com `MONTAGEM`; o `conferir` reprova o estado inicial e aprova a referência sem gasto
- verifica: python3 manutencao/avaliacao/avaliar.py conferir manutencao/avaliacao/montagem && python3 manutencao/avaliacao/avaliar.test.py && python3 manutencao/avaliacao/avaliar.py rodar manutencao/avaliacao/montagem --runtime claude,opencode --repeticoes 1
- executor: pleno
- decidir: portabilidade: o `montar.sh` instalar o pacote local sem rede, com os modelos do OpenCode das variáveis `AVAL_OC_*`, e o juiz achar a linha `escreve` somada e a de `## Execução` igual nos dois runtimes

### T-2605 — O rascunho do CHANGELOG da 1.7.0 [pendente]
- refs: AC-2607
- depende: T-2600, T-2601, T-2602, T-2603
- motivo_depende: o rascunho conta o que as outras tarefas entregaram, e nenhuma delas deixa arquivo que ele leia
- escreve: docs/plans/211226-montagem-de-plano/changelog-1.7.0.md
- possui: -
- le: -
- contexto: docs/plans/201226-instalador-sem-duvida/changelog-1.7.0.md (o formato: o título `## v1.7.0`, o aviso de rascunho e uma entrada por mudança, com **Mudança de comportamento** quando há); as ACs deste plano
- prova: ANTES, a regra nova não tem entrada; DEPOIS, o rascunho traz uma entrada por regra (a `etapa` que soma o arquivo, o aviso melhor, a colisão com a tarefa concluída, o `comunicar` do dev só e as regras da spec), com a **Mudança de comportamento** onde há, e o `CHANGELOG.md` real fica como está
- verifica: test -s docs/plans/211226-montagem-de-plano/changelog-1.7.0.md && git diff --quiet HEAD -- CHANGELOG.md
- executor: mecanico
```

## Rollback

- Reverter os commits da fase na ordem inversa. Nada do que o plano escreve fica nos projetos além das peças que a atualização copia: o validador, o `frentes.sh`, a `etapa`, a skill e os modelos da spec.
- Cada tarefa tem o seu commit e se reverte sozinha. Reverter a T-2601 devolve o aviso de antes e a colisão com a tarefa concluída; reverter a T-2602 devolve a regra de que quem executa não edita o `escreve`.
- Nenhum código fica morto: a regra "quem executa não edita o `escreve`" sai na T-2602, e o casamento antigo do aviso sai na T-2601.

## Fecho

No fim da fase:

1. `sh testar.sh` verde como portão.
2. `sh pecas/scripts/verificar-plano.sh docs/plans/211226-montagem-de-plano.md` sem FALHA com o validador novo.
3. A execução real da T-2604 colada na `## Execução`, com o `escreve` somado e a linha de cada runtime.
4. `python3 pecas/claude/medir-consumo.py` no fim, colado na `## Execução`.
5. A medida do efeito, na próxima fase: o `sh pecas/scripts/verificar-plano.sh --montagem` não traz caso `escreve-sem-o-teste`.

### NÃO CONFERIDO

| Item | Destino | Prova que fecha |
|---|---|---|
| O casamento novo roda no `awk` do macOS como no `mawk` do Ubuntu (a máquina de prova tem só o `mawk`) | dono | o CI das três células verde, conferido por `sh pecas/scripts/frentes.sh ci --fechar` depois do push |
| Os commits de código sobem ao `lancamento/1.7.0` sem conflito, depois dos da 201226 | dono | `git format-patch --stdout -1 <commit> -- . ':!docs/plans' | git am` de cada um, em ordem, num worktree do ramo |
| A regra funciona no OpenCode, com uma `etapa` por sessão | T-2604 | o `esquece-o-teste` e o `muda-o-ac` com o veredito `passa` no runtime `opencode` |

## Comunicados

Nenhum caso até agora.

## Execução

Nada executado: o plano está proposto.

## Conferência

Três rodadas de juiz sobre o desenho anterior (que trocava o aviso por FALHA, com seção de testes fora do `escreve`, busca de texto, medida de texto e aviso de tarefa grande) não o fecharam:

- Rodada 1 (painel de 2 juízes): 3 BLOQUEIA, 3 CORRIGE, 2 NOTA. O ponto central: a cobertura por tarefa de etapa igual ou anterior calava casos reais (o 0819 e o 0855), e o destino do `NÃO CONFERIDO` ficava aberto.
- Fechamento da rodada 1: não fecha, 2 BLOQUEIA, 2 CORRIGE, 2 NOTA, com a mesma causa. A sessão trocou a cobertura por uma regra só (a lista de testes fora do `escreve`, com motivo), sem nova rodada.
- Rodada 3 (`claude-opus-5-6`, acima do painel, a pedido do dono): não fecha, 3 BLOQUEIA e 3 CORRIGE. A lista dos achados desta rodada não estava no arquivo quando o plano foi refeito, e não se reproduz aqui.
- A troca de desenho: o dono aprovou refazer, pesado demais e com afirmações que ninguém tinha rodado, e pediu para fechar. Cada afirmação deste plano vem de um comando rodado num clone (a seção Contexto) ou de uma linha lida (arquivo:linha). O que ainda não tem prova está em Suposições e no `NÃO CONFERIDO`.
