# O degrau pela avaliação: o leve primeiro

> 04/12/2026 · kit `prumo` · arquivo vivo · status: concluído em 05/12/2026 (aprovado em 04/12/2026), conferido pelo juiz de nível 2 · frente A ·
> branch `frente/otimizacao` · começa com o [041226-4](041226-4-otimizacao-pela-f0.md) todo `[concluida]`

## O problema, medido

- **O degrau é autodeclarado.** O validador aceita qualquer `decidir` não vazio no `pleno`
  (`pecas/scripts/verificar-plano.sh:79-82`). Ele não confere o tamanho do `escreve`, diretório nem a
  proporção por executor. A regra de separar a decisão da repetição existe só em texto
  (`pecas/spec/templates/roteamento.md:47`).
- **O efeito:** no 041226-4, 8 das 9 tarefas foram ao `pleno`, e na média dos planos foram 39 de 76.
  - A T-605 e a T-609 decidiam o que a D6 e a D10 já tinham decidido.
  - A T-607 era texto.
  - A T-606 juntou duas decisões com 20 caminhos e estourou os 60 turnos.
  - A T-610 recebeu o diretório `docs/plans` inteiro.
- **A subida por falha cai entre cadeiras.** A etapa para e diz que subir "é da sessão"
  (`manutencao/agentes/etapa.md:35`, `pecas/spec/SKILL.md:130`), e o laço para em bloqueado. Sem rede no
  degrau leve, quem planeja começa no `pleno`.
- **A descida tem limite no OpenCode.** O `pleno` pode descer a repetição (`manutencao/agentes/pleno.md:30`),
  mas no OpenCode subagente não chama subagente (`pecas/spec/SKILL.md:140`).
- **O fechamento não olha o roteamento.** O `## Execução` é texto livre, e nenhum formato dele está em
  `pecas/spec`.
- **O preço:** pela página oficial, em 04/12/2026, em US$ por milhão de tokens (entrada/saída):
  - Haiku 5.5: 0,10/0,50 até 100 mil tokens de prompt, e 0,50/2,50 acima disso;
  - Sonnet 5.5: 2/10;
  - Opus 5.5: 4/20.

  No Claude Code, o `pleno` custa umas 20 vezes o leve.

## Decisões

- **D1. A pergunta do degrau.** A primeira avaliação de cada tarefa é do plano: "o modelo leve faz isso
  com tranquilidade, mantendo a qualidade? Se sim, é ele." O papel `leve` (`instalador/modelos.py:30`) é o
  do `mecanico`, do `levantamento` e do `navegador`, nos dois runtimes. Quem tem de provar é o `pleno`.
- **D2. Onde o leve não basta.** É uma lista fechada no `roteamento.md`, que só muda por subida medida
  (D8):
  - escolha entre alternativas que o plano não fixou;
  - depuração de causa desconhecida;
  - portabilidade de shell entre GNU e BSD/macOS;
  - código que ninguém leu (`roteamento.md:74`);
  - trava.
- **D3. O `decidir` do `pleno` prova a D2.** Ele é de uma de duas formas: `pergunta: A | B`, com duas
  alternativas ou mais, ou um texto que começa por `depuração:`, `portabilidade:`, `código não lido:` ou
  `trava:`.
  - Ele não cita decisão do plano (`D` seguido de número). A decisão tomada vai em `contexto`, e a tarefa
    que só a aplica é do leve.
  - `mecanico` com `decidir` cheio é recusado: se há decisão, o degrau está errado. `-`, `nada` e `nenhum`
    contam como vazio, como em `verificar-plano.sh:81`.
  - O validador confere só a forma. A barreira de conteúdo é o juiz do plano e a revisão de fechamento (D8).
- **D4. O `pleno` é pequeno.** Ele tem até 5 caminhos no `escreve` e nenhum diretório.
  - Nos planos, 33 das 39 tarefas do `pleno` tinham até 5 caminhos. As 6 acima disso e as 3 com
    diretório (T-604, T-606 e T-610) juntavam decisão e repetição.
  - Acima do limite, o validador recusa e manda separar a repetição numa tarefa do leve, que depende desta
    e cita o molde por arquivo:linha.
  - A exceção vem só com `justificativa_pleno:`, e o juiz do plano a confere.
- **D5. A regra vale para o plano no formato novo.** O formato novo é o que tem `Verificação:`, o sinal de
  `verificar-plano.sh:171`.
  - Nele, a D3 e a D4 recusam a tarefa aberta. Nos planos mais antigos, saem como aviso.
  - Tarefa concluída fica isenta (`:78`).
  - O `ok` do validador imprime a contagem de tarefas por executor e avisa quando o `pleno` passa da
    metade das tarefas abertas.
- **D6. A subida é da etapa, nos dois runtimes.**
  - O defeito é provado e local quando o `verifica` aponta o caso, ou o arquivo e a linha, dentro do
    `escreve`. O executor que falha assim ganha uma volta no mesmo degrau, com o defeito. No leve, a volta
    custa 1/20 do `pleno`.
  - Na segunda falha, ou no teto de turnos, a etapa chama o `pleno` com o defeito e o diff parcial, que
    fica na árvore.
  - O `pleno` que falha leva a etapa a devolver `STATUS: bloqueado`.
  - O retorno da etapa ganha a linha `SUBIDAS:`, com tarefa, de onde, para onde e motivo, ou `nenhuma`.
  - A regra de 1 strike (`roteamento.md:117`, `SKILL.md:130`) passa a dizer isso.
  - A trava-pleno não muda: ela confere só quem está em `DESCE`, e a etapa não está. Quem sobe é a etapa.
- **D7. O `pleno` desce a repetição.** Decidido o padrão e escrita a primeira instância, o resto vai ao
  leve, com o arquivo do `pleno` como molde, citado por arquivo:linha. No OpenCode, onde subagente não chama
  subagente, o `pleno` devolve a repetição em `RESTA`, com o molde, e a etapa a manda ao leve.
- **D8. O fechamento mede o roteamento.**
  - O `## Execução` ganha a linha `Roteamento: leve N, pleno M; subidas: ...; custo por executor: ...`,
    descrita no `feature.md`.
  - A revisão de fechamento pergunta qual alternativa da D3 cada tarefa do `pleno` escolheu, e acusa a
    tarefa que o leve faria.
  - O custo por executor vem do `por_agente` do medidor no Claude Code (`medir-consumo.py:326`). No
    OpenCode, o banco já guarda o agente, e o medidor já o lê (`:693-694`). Falta o caso com subagente no
    teste.

## Texto decidido

O leve transcreve. Ache cada trecho pela frase, não pela linha, porque a T-609 mexe nesses arquivos.

- **a. `roteamento.md`.** A frase em negrito "O degrau sai do que resta decidir, não do tamanho." vira
  "**A pergunta do degrau: o modelo leve faz isso com tranquilidade, mantendo a qualidade? Se sim, é
  ele.** A primeira avaliação é do plano, tarefa por tarefa, e quem prova é o degrau de cima." O resto do
  parágrafo fica. Logo depois, um parágrafo novo: "**Onde o leve não basta**, lista fechada, que muda só
  com subida medida no fechamento: escolha entre alternativas que o plano não fixou; depuração de causa
  desconhecida; portabilidade de shell entre GNU e BSD/macOS; código que ninguém leu; trava. Fora disso, é
  o leve."
- **b. `roteamento.md`, 1 strike.** "**Subir de degrau é a regra de 1 strike:**" vira "**Subir de degrau é
  a regra de 1 strike, conduzida por quem chamou o executor (a etapa, ou a sessão sem etapa):** o executor
  que falha com defeito provado e local (o `verifica` aponta o caso, ou o arquivo e a linha, dentro do
  `escreve`) ganha uma volta no mesmo degrau, com o defeito; na segunda falha, ou no teto de turnos,
  sobe." O resto, por runtime, fica.
- **c. `feature.md`.**
  - A linha de `decidir` vira: "Obrigatório quando o `executor` não é `mecanico` e a tarefa não está
    concluída. Prova a pergunta do degrau (`spec/roteamento.md`) numa linha, de uma de duas formas:
    `pergunta: A | B`, com as alternativas que o plano não fixou, ou um texto que começa por `depuração:`,
    `portabilidade:`, `código não lido:` ou `trava:`. Não cita decisão do plano: essa vai em `contexto`, e
    a tarefa que só a aplica é do `mecanico`. Vai no prompt do `pleno` como `Decidir:`. No `mecanico`,
    fica `-`."
  - Uma linha nova: "`justificativa_pleno` | Só no `pleno` com mais de 5 caminhos no `escreve`, ou com
    diretório: por que a repetição não sai numa tarefa do `mecanico`. O juiz do plano confere."
  - Na linha de `executor`, "quando resta decisão" vira "quando a pergunta do degrau diz que o leve não
    basta".
  - Depois da tabela, a frase: "Ao fechar, o `## Execução` traz a linha `Roteamento: leve N, pleno M;
    subidas: T-NNN (de, para, motivo), ou nenhuma; custo por executor: ...`, com o custo do medidor."
- **d. `SKILL.md`, a linha do `executor`.** "O padrão é `mecanico`, em quantos arquivos a tarefa tiver:
  acima dele, `decidir:` nomeia a decisão que fica com o executor." vira "O padrão é `mecanico`, pela
  pergunta do degrau: o leve faz isso com tranquilidade, mantendo a qualidade? Se sim, é ele, em quantos
  arquivos a tarefa tiver. Acima dele, `decidir:` prova a pergunta, no formato do `feature.md`, e a
  repetição sai numa tarefa do `mecanico`."
- **e. `SKILL.md`, a falha na etapa.** "o worker tenta uma vez, e bater no teto de turnos do agente conta
  como falha. Na segunda, a etapa para, a tarefa sobe de tier pela regra de 1 strike, e" vira "o worker
  que falha com defeito provado e local ganha uma volta no mesmo degrau, com o defeito. Na segunda falha,
  ou no teto de turnos, a etapa sobe a tarefa pela regra de 1 strike e a registra em `SUBIDAS:`; o `pleno`
  que falha leva a `STATUS: bloqueado`, e". O resto fica.
- **f. `revisao-fechamento.md`.** Uma pergunta nova: "Roteamento: em cada tarefa do `pleno`, qual
  alternativa do `decidir` foi escolhida, ou qual item de 'Onde o leve não basta' pesou. Tarefa que o leve
  faria é achado, com a prova: o diff não decidiu nada que o plano já não tivesse decidido."
- **g. `etapa.md`, item 9.** O item inteiro vira: "9. **Falha e subida:** o worker que falha com defeito
  provado e local (o `verifica` aponta o caso, ou o arquivo e a linha, dentro do `escreve`) ganha uma volta
  no mesmo degrau, com o defeito. Na segunda falha, ou no teto de turnos, a etapa sobe a tarefa pela regra
  de 1 strike de `spec/roteamento.md`: chama o `pleno` com o defeito e o diff parcial, que fica na árvore.
  O `pleno` que falha leva a `STATUS: bloqueado`, e as outras tarefas não mexem no arquivo dela."
- **h. `etapa.md`, item 13.** "Subir ou chamar outro `etapa`, nunca." vira "Chamar outra `etapa`, nunca;
  subir a tarefa, só pelo item 9."
- **i. `etapa.md`, retorno.** Depois de `DESVIOS:`, a linha "SUBIDAS: tarefa, de onde, para onde e
  motivo, uma por linha, ou `nenhuma`". O teto de 15 linhas fica.
- **j. `pleno.md`, item 2.** No fim do item, fora do bloco `<!--so claude-->`, porque vale nos dois: "Onde
  o runtime não deixa subagente chamar subagente (no OpenCode, a profundidade é 1), a repetição volta em
  `RESTA`, com o molde por arquivo:linha e a lista de arquivos, e a etapa a manda ao `mecanico`."
- **k. `ATUALIZAR.md`.** Um aviso: "Depois desta atualização, o plano com `Verificação:` e tarefa aberta do
  `pleno` sem a prova do degrau é recusado pelo validador. Para corrigir, separe a repetição numa tarefa do
  `mecanico`, escreva o `decidir` no formato do `feature.md` ou, se não der para separar, use
  `justificativa_pleno:`."
- **l. `SKILL.md`, arquivo vivo.** "**Arquivo vivo** é o arquivo do plano que a fase lê e atualiza: status,
  grafo, comunicados e `## Execução`. A sessão de cada fase lê só ele, não os planos inteiros."

Pela regra nova, o 041226-4 teria mandado ao leve a T-605, a T-607 e a T-609, e teria partido a T-606 em
duas.

## Critérios de aceite

#### AC-701 — O validador cobra a pergunta do degrau
- Então o `pleno` com `decidir` sem alternativas e sem os prefixos da D3 é recusado, com o nome da tarefa
- E o `decidir` que cita decisão do plano é recusado
- E o `mecanico` com `decidir` cheio é recusado
- E o plano sem `Verificação:` recebe aviso, sem recusa

Verificação:
1. `sh pecas/scripts/verificar.test.sh` (caso sem alternativa)
2. `sh pecas/scripts/verificar.test.sh` (caso que cita decisão)
3. `sh pecas/scripts/verificar.test.sh` (caso do mecanico que decide)
4. `sh pecas/scripts/verificar.test.sh` (caso do plano antigo)

#### AC-702 — O pleno pequeno e a contagem por executor
- Então o `pleno` com mais de 5 caminhos, ou com diretório, é recusado com a instrução de separar a repetição
- E a `justificativa_pleno:` libera, e o `ok` a imprime
- E o `ok` imprime a contagem por executor e avisa quando o `pleno` passa da metade das tarefas abertas
- E este plano e o 041226-4 passam

Verificação:
1. `sh pecas/scripts/verificar.test.sh` (casos do tamanho e do diretório)
2. `sh pecas/scripts/verificar.test.sh` (caso justificado)
3. `sh pecas/scripts/verificar.test.sh` (caso da contagem e do aviso)
4. `sh pecas/scripts/verificar-plano.sh docs/plans/041226-6-o-leve-primeiro.md && sh pecas/scripts/verificar-plano.sh docs/plans/041226-4-otimizacao-pela-f0.md`

#### AC-703 — A regra está onde se planeja
- Então o `roteamento.md` traz a pergunta da D1 no lugar de "o degrau sai do que resta decidir", e a lista da D2
- E o `feature.md` descreve o `decidir` da D3, o limite da D4, a `justificativa_pleno:` e a linha `Roteamento:` da D8
- E a `SKILL.md` dá o leve como padrão, pela pergunta da D1
- E a `SKILL.md` define arquivo vivo

Verificação:
1. `python3 tests/skill-spec.test.py` (pergunta e lista, com mutante que tira a lista)
2. `python3 tests/skill-spec.test.py` (formato do decidir, limite e Roteamento)
3. `python3 tests/skill-spec.test.py` (padrão leve)
4. `python3 tests/skill-spec.test.py` (arquivo vivo)

#### AC-704 — A etapa sobe e o pleno desce, nos dois runtimes
- Então a peça `etapa` dá uma volta no mesmo degrau e, na segunda falha ou no teto, manda a tarefa ao `pleno` com o defeito e o diff
- E o retorno da etapa traz `SUBIDAS:`
- E o 1 strike do `roteamento.md` e da `SKILL.md` diz o mesmo, sem "é da sessão"
- E o `pleno` desce a repetição, e no OpenCode a devolve em `RESTA` com o molde
- E as cópias dos dois runtimes saem do gerador

Verificação:
1. `python3 tests/etapa.test.py` (volta, subida, teto e bloqueado)
2. `python3 tests/etapa.test.py` (SUBIDAS)
3. `python3 tests/skill-spec.test.py` (1 strike)
4. `python3 tests/agentes.test.py` (descida e RESTA)
5. `python3 manutencao/gerar-agentes.py --verificar`

#### AC-705 — O fechamento mede o roteamento
- Então a revisão de fechamento pergunta a alternativa de cada tarefa do `pleno` e acusa a que o leve faria
- E o medidor dá custo por executor no OpenCode, num caso com subagente

Verificação:
1. `python3 tests/skill-spec.test.py` (revisão)
2. `python3 pecas/claude/medir-consumo.test.py` (caso OpenCode por agente)

#### AC-706 — A doc diz a regra nova
- Então o CHANGELOG e a DOCUMENTACAO dizem a pergunta do degrau, a subida e a descida, nos dois runtimes
- E o ATUALIZAR traz o aviso do item k

Verificação:
1. `grep -l 'o leve primeiro' CHANGELOG.md docs/DOCUMENTACAO.md | wc -l` dá 2
2. `grep -n 'justificativa_pleno' ATUALIZAR.md`

## Grafo de execução

```plano
limite: 3
devs: 1
justificativa: frente A, depois do 041226-4; o dev 2 está na frente B. Validador, textos, peças e medidor abrem juntos

### T-701 — O validador cobra o degrau [concluida]
- refs: AC-701, AC-702
- depende: -
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh, pecas/scripts/fixtures/plano/degrau-sem-alternativa.md, pecas/scripts/fixtures/plano/degrau-ok.md
- possui: formato-degrau
- le: -
- contexto: D3, D4, D5; verificar-plano.sh:79-82, :171, :478-484; começa com o 041226-4 todo `[concluida]`, isento por :78
- prova: as duas fixtures, uma recusada e outra com a contagem por executor; toda a lógica de D3 a D5 entra aqui, com uma mensagem de recusa fixa por regra, e cada fixture traz `<!-- espera: ... -->` (verificar.test.sh:91-100) para a T-702 copiar; o 041226-4 passa
- verifica: sh pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar-plano.sh docs/plans/041226-4-otimizacao-pela-f0.md
- executor: pleno
- decidir: portabilidade: o validador é sh que roda no GNU e no BSD/macOS (CI macos-15), conta os caminhos e reconhece diretório no `escreve`

### T-702 — Os casos restantes do validador [concluida]
- refs: AC-701, AC-702
- depende: T-701
- motivo_depende: o molde da fixture e do caso no teste sai da T-701
- escreve: pecas/scripts/fixtures/plano/degrau-cita-decisao.md, pecas/scripts/fixtures/plano/degrau-mecanico-decide.md, pecas/scripts/fixtures/plano/degrau-grande.md, pecas/scripts/fixtures/plano/degrau-diretorio.md, pecas/scripts/fixtures/plano/degrau-justificado.md, pecas/scripts/fixtures/plano/degrau-antigo.md, pecas/scripts/verificar.test.sh
- possui: -
- le: -
- contexto: D3, D4, D5; o molde é a fixture degrau-sem-alternativa.md e o caso dela no verificar.test.sh, escritos pela T-701
- prova: um caso por fixture, que falha se a regra sair do validador
- verifica: sh pecas/scripts/verificar.test.sh
- executor: mecanico
- decidir: -

### T-703 — A regra escrita onde se planeja [concluida]
- refs: AC-703, AC-704, AC-705
- depende: -
- escreve: pecas/spec/templates/roteamento.md, pecas/spec/templates/feature.md, pecas/spec/SKILL.md, pecas/spec/templates/revisao-fechamento.md, tests/skill-spec.test.py
- possui: -
- le: -
- contexto: o texto é o da seção Texto decidido, itens a a f e l; D1 a D4, D6 e D8
- prova: um caso por regra, que falha sem o texto; o mutante tira a lista da D2
- verifica: python3 tests/skill-spec.test.py
- executor: mecanico
- decidir: -

### T-704 — A etapa sobe e o pleno desce [concluida]
- refs: AC-704
- depende: -
- escreve: manutencao/agentes/etapa.md, manutencao/agentes/pleno.md, pecas/claude/agents/etapa.md, pecas/claude/agents/pleno.md, pecas/opencode/agents/etapa.md, pecas/opencode/agents/pleno.md, tests/etapa.test.py, tests/agentes.test.py
- possui: -
- le: -
- contexto: o texto é o da seção Texto decidido, itens g a j; D6 e D7; as cópias saem de `python3 manutencao/gerar-agentes.py`
- prova: um caso por regra (volta, subida, teto, bloqueado, SUBIDAS, descida, RESTA no OpenCode), que falha sem o texto
- verifica: python3 tests/etapa.test.py && python3 tests/agentes.test.py && python3 manutencao/gerar-agentes.py --verificar
- executor: mecanico
- decidir: -

### T-705 — O custo por executor no OpenCode [concluida]
- refs: AC-705
- depende: -
- escreve: pecas/claude/medir-consumo.py, pecas/claude/medir-consumo.test.py
- possui: -
- le: -
- contexto: D8; medir-consumo.py:326, :672-694; o teste já grava `agent` na mensagem (medir-consumo.test.py:125)
- prova: um caso com a sessão e um subagente no banco sintético dá o custo por agente, separado da sessão
- verifica: python3 pecas/claude/medir-consumo.test.py
- executor: mecanico
- decidir: -

### T-706 — A doc da regra nova [concluida]
- refs: AC-706
- depende: T-701, T-703, T-704, T-705
- motivo_depende: a doc diz o que as tarefas entregaram, com os nomes e as mensagens finais
- escreve: CHANGELOG.md, docs/DOCUMENTACAO.md, ATUALIZAR.md
- possui: -
- le: -
- contexto: D1 a D8 e o item k; a linguagem é a de quem chega
- prova: a entrada do CHANGELOG e a seção da DOCUMENTACAO dizem a regra nos dois runtimes
- verifica: test "$(grep -l 'o leve primeiro' CHANGELOG.md docs/DOCUMENTACAO.md | wc -l)" -eq 2 && grep -q justificativa_pleno ATUALIZAR.md
- executor: mecanico
- decidir: -
```

## Fora do plano

- A tabela local `pecas/claude/precos.json` fica fora do git (`.gitignore:14`) e já traz a faixa do
  Haiku 5.5 acima de 100 mil tokens (`acima_de`, lida por `preco()` em `medir-consumo.py:187`), conferida
  em 04/12/2026. O `.claude/` local do kit precisa de `python3 manutencao/ligar-no-kit.py` depois da
  T-606, porque o `--conferir` acusa a `etapa` desatualizada.
- A mensagem da trava-pleno ainda diz que subir é da sessão. Não muda aqui: mexer na trava para trocar uma
  frase pede os juízes de nível 3. A frase continua certa sem etapa, e entra na próxima mudança da trava.
- Experimento da etapa no Sonnet: fica para um plano próprio, com a mesma tarefa rodada nos dois modelos.
  O juiz mostrou que comparar com a frente A, de tarefas diferentes, não decide nada.
- A avaliação sintética (`manutencao/avaliacao`) confere planos gerados por modelo com o validador. Depois
  da T-703, vale rodar uma vez o caso `plano-lista-desejos`, para ver se o modelo segue a pergunta do
  degrau.
- A frente B: quando esta regra chegar à `desenv`, o grafo do 041226-5 cai na D3 e na D4, porque tem
  `Verificação:`. O aviso vai a ela antes, para que já desenhe assim.

## Conferência

Juiz de nível 2 (Sonnet), em 04/12/2026, só leitura: 1 BLOQUEIA, 5 CORRIGE e 4 NOTA. Os fatos citados
conferem.
- BLOQUEIA: o 041226-4 não passaria com a T-607 e a T-609 abertas. Por isso o plano começa com ele todo
  `[concluida]`.
- CORRIGE, aceitos:
  - a T-705 foi ao leve, porque o medidor já lê o agente no OpenCode;
  - a T-703 e a T-704 ganharam o Texto decidido;
  - a T-701 fixa as mensagens e a `espera` das fixtures;
  - a D9 saiu do plano.
- CORRIGE dispensado: a frase da trava-pleno, pelo motivo em "Fora do plano".
- NOTA, aceitas: a D3 diz que confere só a forma; o aviso no ATUALIZAR; o AC-706 com dois greps.

## Comunicados para a outra frente

- **05/12/2026: a regra "o leve primeiro" está na `desenv`, e o validador ficou mais estrito.** Em tarefa
  aberta do `pleno`, pasta que já existe conta como diretório no `escreve`, mesmo sem `/`
  (`pecas/scripts/verificar-plano.sh`, commit 151aaad). O 041226-5 passa
  (`sh pecas/scripts/verificar-plano.sh docs/plans/041226-5-componentes-do-atualizar.md` dá `plano ok`).
  Os três comunicados de 05/12/2026 da frente B foram lidos: nenhum entra neste plano, e ficam com o dono.
- **05/12/2026: a 1.5.0 espera a frente B.** A frente A fechou o 041226-4 e o 041226-6 (`origin/desenv`
  em 7840c4f). Como os commits da frente B já estão na `desenv`, a 1.5.0 só sai quando a frente B disser,
  aqui no 041226-5, uma de duas coisas: "a `desenv` atual pode sair" (cada etapa enviada é verde e não
  muda comportamento), ou a etapa a partir da qual pode. Os comunicados de 05/12 da frente B (escrita por
  `python3` que a `trava-escrita` não vê, ids T-701+ repetidos nos dois grafos e a regra de levar achado
  à outra frente) vão para um plano próprio da frente A.

## Execução

- **Antes da etapa 1:** 56f7d14 (o D10 do 041226-4 e a T-603 cancelada) e 65d4ca0 (o item l, arquivo
  vivo).
- **Etapa 1:** T-701 → ba36d1c, T-703 → d17e866, T-704 → 6794010, T-705 → 491be3f.
- **Etapa 2:** T-702 → 82f2ba5, T-706 → 7c94d4d.
- **Revisão por cláusula** (um `pleno`, no teto de turnos, com as seis cláusulas cobertas): correção em
  151aaad. Aceitos:
  - a subida da etapa não levava `Decidir:`, e o `trava-pleno` a devolvia ao leve;
  - a etapa não recebia a repetição que o `pleno` devolve em `RESTA`;
  - a escada antiga continuava no `roteamento.md` e no `pleno`;
  - pasta existente sem `/` passava no limite do `pleno`;
  - o exemplo T-002 do `feature.md` era recusado pelo validador;
  - o retorno da revisão não tinha linha para o roteamento, e a linha `Roteamento:` saía junto com o
    texto do template;
  - mutantes do validador sobreviviam nas bordas.
- **Dispensados:**
  - `d3` e `D-4` não são lidos como decisão: a convenção do plano é `D<n>`;
  - `justificativa_pleno: nenhuma` libera: o texto é de quem planeja, e o `ok` o imprime;
  - o AC-702 E4 passa com planos já concluídos: as fixtures cobrem as regras;
  - a soma por agente no medidor: o mutante não foi rodado, então não há prova;
  - o AC-706 E1 só tem grep: é a Verificação aprovada, e o texto foi lido no diff.
- **Desvios:**
  - a T-705 mudou só o teste, porque o medidor já separava o custo;
  - os textos da T-706 foram escritos pelo condutor da etapa, porque o plano não os fixava;
  - o limite de uso cortou a primeira tentativa da etapa 2;
  - o item 9 da `etapa` ficou maior que o Texto decidido g, pela correção da revisão;
  - entrou no branch um commit do coordenador sobre os planos antigos, que não é tarefa deste plano.
- **Ficou para depois:** a prova no BSD/macOS é do CI; o `.claude/` local pede
  `python3 manutencao/ligar-no-kit.py`; a mensagem do `trava-pleno` (em "Fora do plano"); e, dos
  comunicados da frente B, a escrita por `python3` que a `trava-escrita` não vê, os ids repetidos entre
  grafos no medidor e a regra para levar o achado à outra frente.
- **Roteamento:** leve 5, pleno 1; subidas: nenhuma; custo por executor (sessão 1c783256, desde o
  fechamento do 041226-4, com a revisão e a correção): pleno US$ 1.39, mecanico US$ 0.24. Sessão inteira:
  US$ 45.21, US$ 12.60 a mais que no fechamento do 041226-4.
