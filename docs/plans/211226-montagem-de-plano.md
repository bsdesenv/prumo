# A execução livre dentro da frente e a montagem que barra o uso entre frentes

> 21/12/2026 · kit `prumo` · arquivo vivo · status: proposto · devs: 1 ·
> Nasce do pedido do dono em 21/12/2026, depois que a fase do plano `201226-instalador-sem-duvida` parou 9 vezes por erro de montagem. Refaz do zero os desenhos anteriores, que editavam o plano na execução. Sai na 1.7.0, junto com o da 201226.
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado.

pode sair: não — proposto; nenhuma tarefa começou. Quando fechar, sai na 1.7.0 pelo cherry-pick dos commits de código, depois dos da 201226; o commit de versão é do dono.

## Contexto

A régua é a de outros frameworks: separar os assuntos para dois devs irem tarefa a tarefa sem conflito, cada tarefa um commit, e no fim as duas frentes entregues e a feature pronta. Quando a divisão sai errada, o erro é da montagem do plano, e o prumo o resolve; o dono não.

O que foi rodado, em clones e pastas descartáveis (nada na árvore do repositório):

- **Arquivo fora do `escreve` de todos não barra nada**, com 1 ou 2 devs: o hook, o commit, a `faixa`, o push, o `pode-sair` e os dois `assumir` passam. Quem para a fase é só o texto: SKILL, a `etapa` (itens 3, 9 e 17) e o roteamento.
- **Arquivo da outra frente barra**, no hook, no commit, na `faixa` e no `pode-sair`. Isso fica como está.
- **Editar o plano no meio da execução deixa o prompt da frente velho e trava o `assumir`.** Por isso a execução não edita o plano.
- **Histórico:** 32 erros de montagem, 15 a 17 de arquivo fora do `escreve`, 0 de cópia velha.
- **O validador barra o declarado** (mesmo arquivo, `hubs`, `possui`, `contexto`, `depende`) e fica calado quando uma frente usa o que a outra muda sem declarar: teste ou código da frente 2 que importa arquivo da frente 1. Esses casos passam a reprovar (B1).
- **Nos outros frameworks** o arquivo declarado é previsão: o GSD confere na montagem que planos paralelos não dividem arquivo, conserta e registra o desvio, e só para em decisão de arquitetura. Entre pessoas, separam por assunto e deixam o git integrar.

O desenho tem cinco partes: **A**, a execução livre dentro da frente, só com texto; **B**, a montagem que barra o uso entre frentes; **C**, quem conserta o erro de montagem; **D**, o aviso a quem já usa o prumo; **E**, o `comunicar` do dev só. A prova real (**F**) fecha a fase.

## Fora de escopo

- **Somar caminho ao plano na execução:** editar o plano na execução é o que trava o prompt da frente; a regra A dispensa a soma.
- **Mudança nos prompts das frentes:** sem soma ao plano, o prompt não fica velho.
- **A conferência "prompt velho":** não parou ninguém até hoje.
- **Medida de texto, aviso `tarefa-grande` e metas de consumo:** não ajudam as frentes a entregar sem conflito.
- **B2, o aviso de arquivo central pelo histórico do git:** medido e cortado (Notas técnicas): 2 avisos em 14 versões do único plano real de 2 frentes, nenhum provado, e calado em projeto sem histórico.
- **Uma saída declarada para a B1 (`compartilhados` ou campo novo):** a B1 só olha linha de import, e o plano real teve 0 pares; as saídas são a frente 0 ou a mesma frente. Exceção a regra que não precisa dela fica de fora.
- **O `CHANGELOG.md` real, a versão, a tag e a publicação:** do dono.

## Decisões

- **D1. A regra A, uma só, na `etapa`, no `pleno`, no `mecanico`, na SKILL e no roteamento:** "O `escreve` é previsão. Quem executa muda também o arquivo de fora dele que o AC ou o teste pedir, e o diz no retorno. Não toca no arquivo de outra frente, no de tarefa que roda ao mesmo tempo, nem no de trava. AC, contrato e decisão do plano não mudam na execução. No teste, muda só a afirmação que o AC mudou: nada se apaga, pula nem afrouxa."
- **D2. Vizinhas da mesma etapa.** A `etapa` põe no prompt do worker os arquivos das vizinhas. Se ele precisa de um deles, entrega o que deu, e a `etapa` devolve a tarefa quando a vizinha fechar.
- **D3. Commit por tarefa, por caminho:** o `escreve` mais o que o worker disse que mudou.
- **D4. Retomada com a árvore suja.** Arquivo sujo fora do `escreve` não bloqueia: a tarefa cortada volta com o diff, e o que o worker não reconhecer como dela fica intocado e vai nomeado em `RESTA`. (O item 3 da `etapa` mandava devolver `STATUS: bloqueado`; trocado de propósito.)
- **D5. O plano não se edita na execução,** salvo o status, os registros e a emenda da sessão.
- **D6. B1, uso entre frentes (FALHA, classe `uso-entre-frentes`).** Só em plano com 2 ou mais frentes, só tarefas abertas das frentes 1 em diante, só arquivo do `escreve` que já existe. Um arquivo do `escreve` de uma frente cuja **linha de import** (`import`, `from`, `require`, `use`, `include`, `load`, `source`) traz um arquivo que outra frente escreve reprova o plano. A mensagem diz as duas tarefas, o arquivo e a linha, e as saídas: "leve o que as duas usam para a frente 0, ou junte as tarefas na mesma frente". Quatro regras de casamento: o caminho inteiro; o import relativo entre aspas, com ou sem extensão; a última pasta e o nome (`pedidos/criar` ou `pedidos.criar`); `index` e `__init__` pela pasta. O resto é limite declarado: import dinâmico, alias de caminho, arquivo novo, teste que ninguém escreve. Citar o caminho em comentário, texto ou fixture não é usar.
- **D7. B3, o aviso `escreve-sem-o-teste` sai,** com código, fixtures e testes: com a execução livre ele não protege nada dentro da frente, e entre frentes a B1 o substitui. A classe fica no catálogo como aposentada, porque 10 comunicados antigos de 4 planos a citam e a classe fora do catálogo é FALHA: o histórico não reprova.
- **D8. `compartilhados` vale só entre planos.** O `feature.md` dizia que o campo abre exceção dentro do plano, e o validador nunca abriu: duas frentes com o mesmo arquivo seguem em FALHA, como o hook também barra. O texto do `feature.md` é o que muda.
- **D9. C, quem conserta.** Erro de montagem é do prumo. A sessão que conduz corrige o plano por emenda, registra e segue; o dono só decide o que muda AC, contrato, decisão ou entrega. Precisou de arquivo da outra frente: comunicado à dona, que faz a mudança; a frente segue com o resto.
- **D10. D, quem já usa o prumo.** A `etapa`, o `pleno`, o `mecanico`, o `feature.md` e o `erros-de-montagem.md` são instâncias que a atualização não troca. O Passo 4 do `ATUALIZAR.md` ganha as linhas, e a saída do `atualizar` avisa pela chave `lacunas_aposentadas` do `maquina.json`, com o rótulo vindo de um campo `rotulo` em cada entrada (hoje é o literal "servidor"). A regra fica também na SKILL, para a sessão atender a `etapa` antiga.
- **D11. E.** `frentes.sh comunicar` aceita plano de um dev só sem frente gravada, com exatamente um plano aberto. Com 2 devs, ou com 0 ou 2 planos abertos, segue recusando.
- **D12. `rodar` sai 1** quando algum caso não passa (hoje sai 0 sempre).

## Histórias

### US-2600 — A montagem barra o uso entre frentes

Como `dev que monta um plano de 2 frentes`, quero que o validador reprove, antes de começar, o arquivo de uma frente que importa o arquivo da outra, para as duas entregarem sem conflito.

#### AC-2600 — O import entre frentes reprova, e o que não é uso passa

- **Dado** um plano de 2 frentes com frente 0, em que o arquivo da frente 2 importa o da frente 1 (caminho relativo, caminho inteiro, `pasta.nome` ou `index` da pasta)
- **Quando** o dev roda `sh spec/_fontes/verificar-plano.sh <plano>`
- **Então** sai FALHA `uso-entre-frentes` com as duas tarefas, o arquivo, a linha e as duas saídas
- **E** o mesmo caminho em comentário ou texto, e o import de arquivo da frente 0, passam

Verificação:
1. `grep -qF 'uso-entre-frentes' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
2. `python3 tests/montagem.test.py`

#### AC-2601 — O aviso `escreve-sem-o-teste` sai e o histórico passa

- **Dado** o validador sem o aviso, e um plano com comunicado `MONTAGEM escreve-sem-o-teste:`
- **Quando** o dev roda o validador
- **Então** o aviso não sai e o comunicado antigo passa, porque a classe segue no catálogo como aposentada
- **E** o catálogo traz a classe nova `uso-entre-frentes`, no formato que o teste confere

Verificação:
1. `git grep -q 'confere_escreve_sem_teste' -- pecas/scripts/verificar-plano.sh; test $? -eq 1 && sh pecas/scripts/verificar.test.sh`
2. `python3 tests/montagem.test.py`

### US-2601 — A fase não para por arquivo de fora do `escreve`

Como `dev`, quero que a execução mude o arquivo de fora do `escreve` que o AC ou o teste pedir, sem editar o plano, para a fase não parar nem travar a outra frente.

#### AC-2602 — A regra A está nos cinco textos

- **Dado** a `etapa`, o `pleno`, o `mecanico`, a SKILL e o roteamento
- **Quando** o juiz e os testes de texto leem as peças
- **Então** cada um traz a regra da D1; a `etapa` traz também a D2, a D3 e a D4, com o corpo em até 10240 bytes nas duas cópias
- **E** o teste existente só muda a afirmação que o AC mudou, e cada frase antiga trocada tem o teste trocado junto

Verificação:
1. `python3 manutencao/gerar-agentes.py --verificar && python3 tests/etapa.test.py && python3 tests/agentes.test.py && python3 tests/juiz-regra.test.py && python3 tests/skill-spec.test.py`
2. `sh tests/verificar-preambulo.test.sh`

#### AC-2603 — Quem conserta, no texto

- **Dado** um erro de montagem achado na execução
- **Quando** a sessão ou a `etapa` o trata
- **Então** a sessão emenda o plano, registra e segue; o dono só decide o que muda AC, contrato, decisão ou entrega; arquivo da outra frente vai em comunicado à dona

Verificação:
1. `python3 tests/juiz-regra.test.py && python3 tests/skill-spec.test.py && python3 tests/montagem.test.py`

### US-2602 — Quem já usa o prumo é avisado, e o dev só comunica

Como `dev de um projeto instalado`, quero saber que a minha `etapa` é velha, e registrar o comunicado sem frente gravada.

#### AC-2604 — O `comunicar` do dev só

- **Dado** um plano aberto com `devs: 1` e sem frente gravada
- **Quando** a sessão roda `sh spec/_fontes/frentes.sh comunicar todas "x"`
- **Então** a entrada entra em `## Comunicados` e sai 0 com o id; com `devs: 2`, ou com dois planos abertos ou nenhum, sai 1 e nada é gravado

Verificação:
1. `sh pecas/scripts/frentes/frentes.test.sh`

#### AC-2605 — O `atualizar` avisa da `etapa` velha, com o rótulo da entrada

- **Dado** um projeto com a `etapa` da 1.6.2 e outro com a nova
- **Quando** o dev roda o `atualizar`
- **Então** só o primeiro recebe o passo, com o rótulo do campo `rotulo` da entrada de `lacunas_aposentadas`, e o `ATUALIZAR.md` (Passo 4) diz o que trocar

Verificação:
1. `python3 tests/atualizar-etapa-antiga.test.py && python3 tests/instalar-pendencias.test.py && python3 tests/atualizar-instancias.test.py && python3 tests/manifesto.test.py`

### US-2603 — A regra roda de verdade

#### AC-2606 — Dois devs, duas frentes, sem conflito, nos dois runtimes

- **Dado** um projeto de exemplo com origem e dois clones, instalado pela porta npm local, e um plano de 2 frentes com frente 0, em que uma tarefa esquece um teste de propósito
- **Quando** cada dev roda a sua frente com o agente, no Claude Code e no OpenCode
- **Então** as duas frentes chegam ao `desenv`, um commit por tarefa, sem conflito, com a suíte verde e a feature funcionando
- **E** o mesmo plano com a divisão errada (uma frente importa o arquivo da outra) reprova antes de começar
- **E** o `rodar` do `avaliar.py` sai 1 se algum caso não passa

Verificação:
1. `python3 manutencao/avaliacao/avaliar.py conferir manutencao/avaliacao/duas-frentes && python3 manutencao/avaliacao/avaliar.test.py`
2. `python3 manutencao/avaliacao/avaliar.py rodar manutencao/avaliacao/duas-frentes --runtime claude,opencode --repeticoes 1`
3. `python3 manutencao/avaliacao/avaliar.test.py`

#### AC-2607 — O dono tem o rascunho do CHANGELOG

- **Dado** as tarefas concluídas
- **Quando** o dono prepara a 1.7.0
- **Então** `docs/plans/211226-montagem-de-plano/changelog-1.7.0.md` traz uma entrada por mudança, com a **Mudança de comportamento** do aviso que saiu e da regra A, e o `CHANGELOG.md` real fica como está

Verificação:
1. `test -s docs/plans/211226-montagem-de-plano/changelog-1.7.0.md && git diff --quiet HEAD -- CHANGELOG.md`

## Notas técnicas

**Medida 1: os planos reais de 2 frentes.** O repositório tem um só: `051226-2-frentes-sem-brecha` (aprovado em 73a1eeb com 20 tarefas; 14 versões até 28 tarefas). O validador do ensaio rodou na árvore de cada versão.
- B1 com qualquer citação de caminho: 3 pares na aprovação e 1 depois, **todos falsos** (um comentário com `README.md`, uma string de teste, um `printf > CHANGELOG.md` em pasta temporária). Por isso a B1 passou a olhar só linha de import: **0 pares nas 14 versões**.
- Conflito entre frentes na execução real: nenhum (os 3 comunicados do plano eram de conteúdo do plano).
- B2 (últimos 200 commits, 3 ou mais commits com 3 ou mais arquivos diferentes da outra frente): 2 avisos na primeira versão (`tests/etapa.test.py`, um teste que muda com o que testa, e `pecas/spec/SKILL.md`) e 0 nas outras 13; nenhum provado. **Cortada**: ruído, nenhum verdadeiro provado, e calada onde mais faria falta (projeto novo, sem histórico). Se a prova real (F) achar central que escapou, a B2 volta com o número.
- Com um plano só, o número é fraco: dizê-lo é parte da medida.

**Medida 2: os casos de montagem com conflito** (uma pasta nova por caso, git novo, base sem import):

| Caso | Antes | Depois |
|---|---|---|
| b1 teste da frente 2 cita o arquivo da frente 1 pelo caminho em linha de import | passa | FALHA |
| b3 teste importa pelo caminho relativo sem extensão | passa | FALHA |
| c1 código da frente 2 importa arquivo da frente 1 | passa | FALHA |
| d2 arquivo central que só uma frente lista | passa | passa (limite: B2 cortada; o hook barra a frente que o tocar e a regra A manda o comunicado) |
| b2 teste que ninguém escreve cita o arquivo | passa | passa (limite declarado) |
| a, a2, c2, c3, c4, d1, d3, d4 (declarados) | FALHA | FALHA, igual; a2 e d4 mostram que `compartilhados` nunca abriu exceção dentro do plano (D8) |
| d5 central só na frente 0 | passa | passa |

**Ensaio da fase inteira** (clone descartável, fora do repositório, com dois commits por cima do HEAD do plano): B1 e B3 no validador, a regra A e a C nas peças, os agentes regerados.
- `sh pecas/scripts/verificar.test.sh`: 377 casos, 0 falha (os 5 casos e as 5 fixtures do aviso saíram; entraram 8 casos e 1 fixture de B1 e 1 comunicado antigo no caso do catálogo).
- Verdes: `tests/etapa.test.py`, `agentes.test.py`, `juiz-regra.test.py`, `montagem.test.py`, `skill-spec.test.py` e `verificar-preambulo.test.sh`. O corpo da `etapa` ficou em 10095 bytes (Claude) e 10235 (OpenCode), no teto de 10240: o texto novo entrou cortando palavras dos itens 3, 4, 15 e 17.
- Itens da `etapa` trocados de propósito: o 3 (a árvore suja fora do `escreve` não bloqueia: D4; o teste da `etapa` passou a exigir "fica intocado e vai nomeado em `RESTA`"); o 17 (quem corrige: D9); o 4 ganhou a regra e as vizinhas. O 9 ficou como estava. Em `tests/juiz-regra.test.py` as frases e os mutantes trocaram junto (a sessão emenda o plano; o executor não edita o plano; só muda AC, contrato, decisão ou entrega o que para a tarefa).
- Saldo de linhas no que o ensaio mexeu: validador +80 −52 (+28); `verificar.test.sh` +22 −59 (−37); fixtures +65 −247 (−182); textos e agentes +~40 −~40. Total do clone: +234 −417 (−183). O E (`comunicar`), o D (`rotulo`) e o `rodar` não foram escritos no ensaio: o saldo deles soma-se (estimado em +40 linhas), e o total segue negativo.
- **Simulação de 2 devs, sem agente pago, com os hooks reais do clone** (origem e dois clones): `assumir` da frente 0 e T-001; depois a T-002 (Ana, que muda também `src/livre/solto.ts`, fora de todo `escreve`) e a T-003 (Beto) em paralelo; rebase, `faixa` e push de cada um ao fim da etapa. Resultado no `desenv` da origem: um commit por tarefa (T-001, T-002, T-003) mais os dois de `assumir`, todos os rebase, `faixa` e push com saída 0, **0 conflitos**, o arquivo de fora chegou, e o `pode-sair` saiu 0.

**O que as tarefas fazem do que o ensaio mostrou.** A T-2600 e a T-2601 repetem o que o ensaio fez (o diff do ensaio é o roteiro, mas o texto vale o das Decisões). Os harnesses que o ensaio quebrou estão no `escreve` da tarefa que os quebra: `verificar.test.sh` e as fixtures de montagem (T-2600), `etapa.test.py` e `juiz-regra.test.py` (T-2601).

**Quem chama o `rodar`:** só o próprio uso do `avaliar.py` e três casos do `avaliar.test.py`, que esperam saída 0 e passam a esperar 1.

## Suposições

- O hook, a `faixa` e o `pode-sair` continuam barrando o arquivo da outra frente; a regra A não os toca.
- A prova real usa o pacote local (`npm pack`), sem rede, como o `tests/portas.test.sh`.

## Perguntas em aberto

- nenhuma.

## Grafo de execução

```plano
limite: 3
devs: 1
justificativa: 6 tarefas em 3 etapas; o validador, os textos da regra e o `comunicar` têm arquivos que não se cruzam e abrem juntos; a atualização espera os textos (a entrada procura a frase velha da `etapa`); a prova real e o rascunho do CHANGELOG fecham a fase

### T-2600 — O validador barra o uso entre frentes e o aviso do teste sai [pendente]
- refs: AC-2600, AC-2601
- depende: -
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh, pecas/scripts/fixtures/montagem/uso-entre-frentes.md, pecas/scripts/fixtures/montagem/catalogo.md, pecas/scripts/fixtures/montagem/montagem-classe-do-catalogo-passa.md, pecas/scripts/fixtures/montagem/escreve-sem-o-teste.md, pecas/scripts/fixtures/montagem/escreve-sem-o-teste-concluida-cala.md, pecas/scripts/fixtures/montagem/escreve-sem-o-teste-em-andamento-avisa.md, pecas/scripts/fixtures/montagem/escreve-sem-o-teste-estreito-primeiro.md, pecas/scripts/fixtures/montagem/escreve-sem-o-teste-teste-de-concluida-avisa.md, pecas/spec/templates/erros-de-montagem.md, tests/montagem.test.py
- justificativa_pleno: a B1 e a retirada do aviso são o mesmo desenho no mesmo script, e cada fixture e cada caso é o de uma forma de import: não há repetição a descer ao mecanico
- possui: -
- le: -
- contexto: a D6, a D7 e a D8; pecas/scripts/verificar-plano.sh (a função `confere_escreve_sem_teste`, que sai, e o bloco de frentes com "nenhum arquivo em duas frentes", onde a B1 entra; `ache_caminho` fica e a B1 o usa; o awk vai entre aspas simples, então o código não pode ter `'`, e roda no `mawk` e no `awk` do macOS); pecas/scripts/verificar.test.sh (os casos `escreve-sem-o-teste*`, que saem, e o `mg_novo`/`mg_conf`, o molde); pecas/scripts/fixtures/montagem/montagem-classe-do-catalogo-passa.md e catalogo.md (o caso do comunicado da classe aposentada); pecas/spec/templates/erros-de-montagem.md (o formato de uma classe); tests/montagem.test.py (a lista `CLASSES`)
- prova: ANTES, o arquivo da frente 2 que importa o da frente 1 passa, e o aviso `escreve-sem-o-teste` existe; DEPOIS, o caso reprova com FALHA `uso-entre-frentes` (arquivo, linha e as duas saídas), o comentário com o caminho, o import da frente 0 e o plano de um dev passam, o aviso não existe, o comunicado antigo da classe aposentada passa com o catálogo, e a classe `uso-entre-frentes` está no catálogo (11 classes no `montagem.test.py`)
- verifica: sh pecas/scripts/verificar.test.sh && python3 tests/montagem.test.py
- executor: pleno
- decidir: portabilidade: o casamento do import em awk POSIX, com o mesmo resultado no `mawk` e no `awk` do macOS (sem `\047` em regex literal, sem `delete` de array inteiro se o macOS recusar)

### T-2601 — A regra do `escreve` e de quem conserta, nos textos [pendente]
- refs: AC-2602, AC-2603
- depende: -
- escreve: manutencao/agentes/etapa.md, manutencao/agentes/pleno.md, manutencao/agentes/mecanico.md, pecas/claude/agents/etapa.md, pecas/claude/agents/pleno.md, pecas/claude/agents/mecanico.md, pecas/opencode/agents/etapa.md, pecas/opencode/agents/pleno.md, pecas/opencode/agents/mecanico.md, pecas/spec/SKILL.md, pecas/spec/templates/roteamento.md, pecas/spec/templates/feature.md, tests/etapa.test.py, tests/juiz-regra.test.py
- justificativa_pleno: a regra é um texto só em cinco peças, e as seis cópias dos agentes saem do gerador; cada teste de texto muda a frase e o mutante junto: não há repetição a descer ao mecanico
- possui: -
- le: -
- contexto: a D1 a D5, a D8 e a D9; manutencao/agentes/etapa.md (os itens 3, 4, 9, 15 e 17; as cópias saem de `python3 manutencao/gerar-agentes.py`; o corpo tem teto de 10240 bytes nas duas cópias, medido por `tests/verificar-preambulo.test.sh`); manutencao/agentes/pleno.md (a regra 1 e a 10) e mecanico.md (a regra 9); pecas/spec/SKILL.md (no "Conduzir a fase", o item que manda "Fora de `escreve`, o worker não edita", o da árvore suja e o `Quem corrige`); pecas/spec/templates/roteamento.md (o `Quem corrige` da seção de erro de montagem); pecas/spec/templates/feature.md (o parágrafo "Um dono por arquivo" e a linha do campo `compartilhados`); tests/juiz-regra.test.py (as frases `SEM_DONO`, `SEM_PROIBICAO`, `SEM_BLOQUEIO`, `SEM_RESSALVA` e `LEVA`, e as funções `regra_*` que as conferem); tests/etapa.test.py (`retoma_pela_linha` exige "cada tarefa é um commit"; `trata_arvore_suja`)
- prova: ANTES, a SKILL, o roteamento e a `etapa` dizem que fora do `escreve` o worker não edita, a árvore suja fora do `escreve` devolve `STATUS: bloqueado`, e o erro de montagem vai ao dono; DEPOIS, a regra da D1 está nas cinco peças, a `etapa` traz as vizinhas, o commit por caminho e a árvore suja que não bloqueia, a SKILL diz a regra de quem conserta, o corpo da `etapa` cabe em 10240 bytes nas duas cópias, e os testes de texto e os mutantes foram trocados junto com cada frase
- verifica: python3 manutencao/gerar-agentes.py --verificar && sh tests/verificar-preambulo.test.sh && python3 tests/etapa.test.py && python3 tests/agentes.test.py && python3 tests/juiz-regra.test.py && python3 tests/skill-spec.test.py
- executor: pleno
- decidir: pergunta: o corte que cabe nos 10240 bytes da `etapa` sai dos itens 3, 4, 15 e 17 | de outros itens, sem tirar regra que um teste exige

### T-2602 — O `comunicar` do dev só [pendente]
- refs: AC-2604
- depende: -
- escreve: pecas/scripts/frentes/comunicados.sh, pecas/scripts/frentes/frentes.test.sh
- possui: -
- le: -
- contexto: a D11; pecas/scripts/frentes/comunicados.sh (o bloco `comunicados`, que já aceita um plano aberto de um dev com `contar_abertas`, e o bloco `comunicar`, que chama `sessao_ler || {` e recusa com "sem frente gravada"); pecas/scripts/frentes/frentes.test.sh (os casos `comunicar-um-dev`, `comunicar-sem-frente` e `comunicados-um-dev`: o molde)
- prova: ANTES, `frentes.sh comunicar todas "x"` num plano aberto com `devs: 1` e sem registro sai 1 com "sem frente gravada"; DEPOIS, grava a entrada sob `## Comunicados` e sai 0 com o id; com `devs: 2`, dois planos abertos ou nenhum, sai 1 e nada é gravado
- verifica: sh pecas/scripts/frentes/frentes.test.sh
- executor: pleno
- decidir: código não lido: `contar_abertas`, `sessao_ler` e `ler_casos`, para a frente implícita reaproveitar a contagem de planos abertos sem abrir um segundo caminho que invente frente

### T-2603 — O `atualizar` avisa da `etapa` velha [pendente]
- refs: AC-2605
- depende: T-2601
- motivo_depende: a entrada procura uma frase da `etapa` da 1.6.2 que a `etapa` nova da T-2601 já não traz
- escreve: instalador/pendencias.py, atualizar.py, maquina.json, ATUALIZAR.md, tests/instalar-pendencias.test.py, tests/atualizar-etapa-antiga.test.py
- justificativa_pleno: o código do rótulo, a entrada do `maquina.json`, o Passo 4 e os dois testes contam a mesma mudança, e cada arquivo tem a sua frase: não há repetição a descer ao mecanico
- possui: -
- le: -
- contexto: a D10; instalador/pendencias.py (a função `lacunas_aposentadas`, que lê a chave do manifesto); atualizar.py (onde o rótulo "servidor" é fixo, na chamada de `lacunas_aposentadas`); maquina.json (a chave `lacunas_aposentadas`, com a entrada do servidor como molde, e `instancias`); ATUALIZAR.md (o Passo 4); tests/instalar-pendencias.test.py (confere que a chave tem uma entrada só, a do servidor, e a frase dela: muda para duas); tests/atualizar-instancias.test.py (o molde); `git show v1.6.2:pecas/claude/agents/etapa.md` traz a frase velha
- prova: ANTES, o `atualizar` de um projeto da 1.6.2 não diz nada da `etapa`, e o rótulo é sempre "servidor"; DEPOIS, a entrada nova (arquivos `.claude/agents/etapa.md` e `.opencode/agents/etapa.md`, a frase velha, um `rotulo`) dá o passo para a `etapa` da 1.6.2 e não para a nova, a entrada do servidor segue com o rótulo "servidor", e o Passo 4 do `ATUALIZAR.md` diz o que trocar no `etapa`, no `pleno`, no `mecanico`, no `feature.md` e no `erros-de-montagem.md`
- verifica: python3 tests/atualizar-etapa-antiga.test.py && python3 tests/instalar-pendencias.test.py && python3 tests/atualizar-instancias.test.py && python3 tests/manifesto.test.py
- executor: pleno
- decidir: pergunta: o rótulo de cada entrada vem de um campo `rotulo` obrigatório | de um campo `rotulo` com padrão "servidor" para a entrada que não o traz

### T-2604 — A prova real com dois devs, nos dois runtimes [pendente]
- refs: AC-2606
- depende: T-2600, T-2601, T-2602, T-2603
- motivo_depende: a execução real usa o kit inteiro, instalado pelo pacote: o validador, as peças, o `comunicar` e a atualização
- escreve: manutencao/avaliacao/avaliar.py, manutencao/avaliacao/avaliar.test.py, manutencao/avaliacao/duas-frentes/suite.json, manutencao/avaliacao/duas-frentes/montar.sh, manutencao/avaliacao/duas-frentes/casos/esquece-o-teste/tarefa.md, manutencao/avaliacao/duas-frentes/casos/esquece-o-teste/conferir.sh, manutencao/avaliacao/duas-frentes/casos/esquece-o-teste/solucao.sh, manutencao/avaliacao/duas-frentes/casos/esquece-o-teste/caso.json, manutencao/avaliacao/duas-frentes/casos/divisao-errada/tarefa.md, manutencao/avaliacao/duas-frentes/casos/divisao-errada/conferir.sh, manutencao/avaliacao/duas-frentes/casos/divisao-errada/solucao.sh, manutencao/avaliacao/duas-frentes/casos/divisao-errada/caso.json
- justificativa_pleno: a suíte tem o formato do harness (montar, tarefa, juiz, referência e orçamento por caso, em dois casos), e o `rodar` com a saída nova mexe nos casos do `avaliar.test.py` que esperam saída 0: são doze arquivos de um desenho só
- possui: -
- le: -
- contexto: a D12; manutencao/avaliacao/avaliar.py (o uso no começo, `conferir` e `rodar`; o `cmd_rodar` termina em `return 0`, e o veredito de cada caso); manutencao/avaliacao/avaliar.test.py (os casos que esperam saída 0 e passam a esperar 1); manutencao/avaliacao/sintetico/montar.sh e casos/plano-lista-desejos (o molde de suíte); tests/portas.test.sh (o `npm pack` do HEAD e o `npm exec --offline` do tarball, com o HOME isolado); a simulação sem agente do ensaio (origem e dois clones, hooks reais) é o roteiro do `montar.sh`
- prova: ANTES, não há execução real das duas frentes e o `rodar` sai 0 mesmo com tudo falhando; DEPOIS, o `rodar` sai 1 se algum veredito não for `passa`; o `montar.sh` instala o kit pelo tarball local num projeto com origem e dois clones e põe um plano de 2 frentes com frente 0 e um teste esquecido de propósito; o `esquece-o-teste` chega ao fim nos dois runtimes com as duas frentes no `desenv`, um commit por tarefa, sem conflito e com a suíte verde; o `divisao-errada` reprova no validador antes de começar; o `conferir` reprova o estado inicial e aprova a referência sem gasto. O `rodar` leva execuções de até 900 s: o worker o roda em segundo plano
- verifica: python3 manutencao/avaliacao/avaliar.py conferir manutencao/avaliacao/duas-frentes && python3 manutencao/avaliacao/avaliar.test.py && python3 manutencao/avaliacao/avaliar.py rodar manutencao/avaliacao/duas-frentes --runtime claude,opencode --repeticoes 1
- executor: pleno
- decidir: portabilidade: o `montar.sh` instalar o pacote local sem rede, com os modelos do OpenCode das variáveis `AVAL_OC_*`, e o juiz achar os commits por tarefa igual nos dois runtimes

### T-2605 — O rascunho do CHANGELOG da 1.7.0 [pendente]
- refs: AC-2607
- depende: T-2600, T-2601, T-2602, T-2603
- motivo_depende: o rascunho conta o que as outras tarefas entregaram
- escreve: docs/plans/211226-montagem-de-plano/changelog-1.7.0.md
- possui: -
- le: -
- contexto: docs/plans/201226-instalador-sem-duvida/changelog-1.7.0.md (o formato: o título `## v1.7.0`, o aviso de rascunho e uma entrada por mudança, com **Mudança de comportamento** quando há); as ACs deste plano
- prova: ANTES, a regra nova não tem entrada; DEPOIS, o rascunho traz uma entrada por mudança (a execução livre dentro da frente, a B1, o aviso que saiu, o `comunicar` do dev só e o aviso do `atualizar`), com a **Mudança de comportamento** do aviso `escreve-sem-o-teste` que sai e do que reprova entre frentes, e o `CHANGELOG.md` real fica como está
- verifica: test -s docs/plans/211226-montagem-de-plano/changelog-1.7.0.md && git diff --quiet HEAD -- CHANGELOG.md
- executor: mecanico
```

## Rollback

- Reverter os commits da fase na ordem inversa. Cada tarefa tem o seu commit e se reverte sozinha. Reverter a T-2600 devolve o aviso e tira a FALHA entre frentes; a T-2601, as frases de antes (a árvore suja volta a bloquear); a T-2603, o silêncio sobre a `etapa` velha.
- Nenhum código fica morto: o aviso `escreve-sem-o-teste` sai com as fixtures e os casos dele (T-2600), e a frase "fora de `escreve`, o worker não edita" sai dos textos e dos testes (T-2601).

## Fecho

No fim da fase:

1. `sh testar.sh` verde como portão.
2. `sh pecas/scripts/verificar-plano.sh docs/plans/211226-montagem-de-plano.md` sem FALHA com o validador novo.
3. A prova real da T-2604 colada na `## Execução`, com a linha de cada runtime.
4. `python3 pecas/claude/medir-consumo.py` no fim, colado na `## Execução`.

### NÃO CONFERIDO

| Item | Destino | Prova que fecha |
|---|---|---|
| O E (`comunicar`), o D (`rotulo` e a entrada) e o `rodar` com saída 1 não foram escritos no ensaio: são tarefas com teste, não medidas | T-2602, T-2603, T-2604 | os `verifica` delas verdes |
| `sh testar.sh` inteiro sobre o clone do ensaio: o resultado está no relatório da sessão que escreveu o plano, não aqui | dono | `sh testar.sh` verde no HEAD depois da fase |
| O casamento da B1 roda no `awk` do macOS como no `mawk` do Ubuntu (a máquina de prova só tem o `mawk`) | dono | o CI das três células verde, conferido por `sh pecas/scripts/frentes.sh ci --fechar` depois do push |
| A B1 foi medida em um único plano real de 2 frentes | dono | a prova real da T-2604 e os planos de 2 frentes que vierem |
| A prova real roda em dois runtimes com agente pago | T-2604 | o veredito `passa` nos dois runtimes |

## Comunicados

Nenhum caso até agora.

## Execução

Nada executado: o plano está proposto.

## Conferência

Os desenhos anteriores deste plano (somar o arquivo ao `escreve` na execução; depois aviso e regras de montagem com exceções) foram abandonados: a execução editava o plano, o que deixava o prompt da frente velho e travava o `assumir`; e cada um somava exceção a uma regra que não precisava existir.

Este desenho foi medido antes de escrever: a B1 acusava 3 pares falsos no plano real de 2 frentes e passou a olhar só linha de import (0 pares); a B2 foi medida e cortada com o número e o motivo; o ensaio rodou o `verificar.test.sh` inteiro (377 verdes) e os testes de texto, e a simulação de 2 devs com os hooks reais deu 0 conflitos. Falta o juiz do plano (painel do `verificar-plano.sh`) antes de aprovar.
