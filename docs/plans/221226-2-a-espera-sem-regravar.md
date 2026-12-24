# A espera mais curta: o teste da trava em partes, os de uma tarefa juntos e o prazo do cache por agente

> 22/12/2026 · kit `prumo` · arquivo vivo · status: concluído em 23/12/2026 (aprovado no mesmo dia) · devs: 1 · depois: 221226
> Lema: máxima economia de tokens mantendo a qualidade. Nasce da pergunta do dono em 22/12/2026 (um `pleno` chama o Haiku no meio da tarefa?).
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado.
> Atualizado em 23/12/2026 sobre o desenv `cceeed7`, que já tem a 1.7.0 publicada e a guarda de comandos. O código das três tarefas está pronto no ramo local `ensaio/221226-2`, um commit por tarefa: T-2804 em `5d7d956`, T-2803 em `55678e7` e T-2800 em `8206511`. Trazido ao desenv depois da aprovação (`## Execução`). O `guardado/221226-2-testes-rapidos` é a versão de 22/12, só para consulta.

pode sair: sim — não muda contrato nem formato de arquivo. Os dois testes da trava, o medidor e a skill `consumo` chegam ao projeto instalado pelo `atualizar`; o `testar.sh` é só deste repositório. Sai na versão seguinte à 1.7.0.

## Contexto

O cache de um subagente vence em 5 minutos. Quem espera mais do que isso grava o contexto inteiro de novo, e gravar custa 25 vezes a leitura. De 14 a 22/12/2026, neste projeto: 385 subagentes, US$ 271 em preço de API, 159 esperas que regravaram, US$ 47,63 (18%).

A causa que mais pesa é o portão. Foram 117 rodadas nesses 9 dias, e das 83 verdes que disseram o tempo, 80 passaram de 300 s (mediana de 374 s). Depois de 22/12 às 17h, a mais rápida levou 309 s. Três dos 160 testes o seguram, porque julgam um caso por vez: os dois da trava, abaixo, e o `tests/instalacao.test.sh`, que os roda de novo já instalados.

Ensaio de 23/12/2026, na mesma máquina calma, com o tempo de cada teste dentro do portão:

| O que | Hoje | Com o plano |
|---|---|---|
| `pecas/claude/hooks/safety-net.test.sh` | 427 a 479 s | 117 a 198 s |
| `pecas/opencode/plugins/safety-net.test.mjs` | 227 a 315 s | 58 a 138 s |
| `tests/instalacao.test.sh` | 431 a 484 s | 128 a 207 s |
| `sh testar.sh` inteiro | 440 a 490 s | 279 a 352 s |

Foram 2 rodadas de cada lado, cada uma começada com a carga abaixo de 10. O pico de carga foi de 22 hoje e de 39 com o plano. Todas verdes, menos a primeira com o plano: nela reprovou só o teste do índice, porque a linha deste plano ainda não estava lá.

- São os mesmos casos, e tudo verde: 1069 num teste e 680 no outro.
- O teste novo não fica verde à toa. No ensaio de 22/12, sete sabotagens, sete reprovações pelo motivo certo: três casos com o esperado trocado (em cada um dos dois testes), um caso que some da fila, uma fatia, a calibração e os demais blocos mortos no meio, e a trava que para de barrar. O Fecho as repete sobre o commit.
- Interrompido em cinco momentos, com três sinais, não deixa processo nem arquivo.
- No CI, o portão do desenv leva de 2034 a 2338 s no macOS, de 1016 a 1165 s no ubuntu-24.04 e de 575 a 972 s no ubuntu-22.04 (rodadas 51350408780 e 51411065447). Ali não houve ganho (`## Execução`): são máquinas de 3 e 4 núcleos, que o portão já enchia.
- Num projeto instalado, os dois testes da trava rodam só na dúvida ou quando a trava foi editada nele (COMO-REPLICAR.md:595, ATUALIZAR.md:355). Quem os roda espera menos.
- **O portão cabe nos 5 minutos do cache só com a máquina livre.** Com outras sessões trabalhando, passa. Por isso o ganho em token da conta de 22/12 (US$ 7,76 na `etapa` em 9 dias) não se conta como certo. O certo é o tempo, em cada uma das rodadas do portão, e o teste da trava, que deixa de segurá-lo.
- Os testes de uma tarefa rodam em fila, ligados por `&&`. Os mesmos 6, sob a mesma carga: 130 s em fila, 51 s juntos. É ganho de tempo, não de token.

Dar 1 hora de cache à `etapa`, o centro da primeira versão, só paga com o portão lento:

| `etapa` com 1 hora de cache | 14 a 17/12 | 18 a 22/12 |
|---|---|---|
| com o portão de hoje | poupa US$ 8,60 | poupa US$ 3,37 |
| com o portão abaixo de 5 minutos | poupa US$ 6,16 | custa US$ 1,96 a mais |

Com o portão perto dos 5 minutos, a conta fica entre as duas linhas, e quem decide é o medidor, depois da troca. Hoje ele esconde essa conta: soma todos os subagentes numa linha só e recomenda 5 minutos para todos. Calculada por tipo, a recomendação dele bate com a conta completa nos 7 tipos medidos.

## O que mudou desde 22/12/2026

- **Dois casos novos no fim do teste da trava** (E25 do 221226, a trava com o idioma do sistema em C). A junção automática não acusa conflito e os deixa depois da soma das partes, onde a função que os conta não existe: somem, e o teste segue verde. Provado em 23/12 com a junção automática inteira: `1067 passaram, 0 falharam`, saída 0. Eles vão para dentro das partes, e bloco escrito fora delas passa a derrubar a rodada (D1).
- **Prazo de 30 minutos por teste no `testar.sh`** (E33). A lista de testes de uma tarefa ganha o mesmo prazo (D2).
- **16 testes novos**, 160 no total, alguns de tela, que caem por tempo esgotado com a máquina cheia. Com as 12 vagas e as quatro fatias da versão de 22/12, o pico de carga do portão numa máquina livre passava de 22 para 51. Com 8 vagas e duas fatias, foi de 23 e de 39 nas duas rodadas (D1 e D2).
- **A instalação deixou de rodar a bateria inteira da trava** (E16). O ganho para quem instala, que a versão de 22/12 contava, acabou; ficou o de quem a roda na dúvida.
- **No código guardado, duas coisas que o plano não dizia.** As fatias iam de 1 a 4, e não a 8; passam a duas (D1). E o teste de sobras tinha passado a rodar 1 caso em cada 20: volta à tabela inteira (D5).

## Fora de escopo

- **1 hora de cache como padrão do kit.** O ganho vinha do portão lento deste repositório. Fica para o projeto em que o medidor disser 1 h (D4).
- **Mandar o `pleno` esperar em fatias.** A causa das esperas dele era o teste longo.
- **A `etapa` no Sonnet.** É o maior ganho à vista (cerca de US$ 29 por semana, estimado), mas a qualidade não está medida. Pede experimento próprio.
- **A regra de o `pleno` descer.** De 94, 66 podiam chamar o Haiku e nenhum chamou. O Haiku leva 100 s até a primeira edição, e o trecho simples da T-2700 tomou 38 s do Sonnet: não economiza nem agiliza.
- **O medidor conta de novo a mensagem copiada entre sessões** (1.397 de 8.795 nos subagentes, 481 de 3.325 na principal, em 9 dias). Infla os dólares, não a proporção que decide o prazo. Pede correção própria.

## Decisões

- **D1. O teste da trava roda em partes ao mesmo tempo, e nada some calado.** No `safety-net.test.sh`, quatro partes: a tabela em duas fatias, a calibração e os demais blocos. Duas fatias bastam: com quatro elas acabavam em 40 s, e os demais blocos, que são um processo só, em 79 s. No `safety-net.test.mjs`, a tabela com a metade dos núcleos da máquina, de 1 a 4. Parte que morre reprova, os casos julgados têm de bater com os do arquivo, e bloco escrito fora das partes derruba a rodada. A trava é julgada com a mesma entrada, o mesmo ambiente e a mesma pasta de antes. Nenhum caso, nenhum resultado esperado e nenhuma regra da trava muda.
- **D2. O portão fica nas 8 vagas, começa pelos testes longos de hoje e aceita uma lista de testes.** As 12 vagas da versão de 22/12 saem: com elas e quatro fatias, o portão levou 309 s e 446 s, com carga média de 35; com 8 e duas fatias, 279 s e 352 s, com carga média de 17 e de 24. Vaga a mais faz os testes disputarem a máquina. A lista dos longos, que entram primeiro na fila, ganha os que nasceram depois dela. Com testes nos argumentos, rodam só eles, ao mesmo tempo, com o mesmo prazo por teste, sem exigir os ganchos nem a lista de termos, como a fila de hoje não exige. Sem argumentos é o portão inteiro, com as exigências dele.
- **D3. O medidor recomenda o prazo por tipo de agente e diz o que está em uso.** A linha que somava os subagentes sai.
- **D4. Nenhum agente do kit ganha 1 hora por padrão.** A skill `consumo` a propõe ao tipo em que o medidor do projeto disser 1 h: no cabeçalho daquele agente, nunca no ajuste global, e depois de olhar de onde vem a espera.
- **D5. Nenhum teste sai e nenhum caso é pulado para ganhar tempo** (regra do dono, 23/12/2026). O ganho vem de rodar ao mesmo tempo.

## Histórias

### US-2800 — A espera encurta

Como quem paga os tokens e espera o portão, quero que teste e portão levem menos tempo, para o agente que espera gravar menos o contexto de novo.

#### AC-2804 — O teste da trava roda em partes e não perde nada calado

- **Dado** a tabela de casos e os blocos do teste da trava
- **Quando** `safety-net.test.sh` e `safety-net.test.mjs` rodam
- **Então** as partes rodam ao mesmo tempo, com os casos e os resultados esperados de hoje
- **E** parte que morre no meio reprova, caso sem julgamento também, e bloco escrito fora das partes também
- **E** a trava recebe em cada caso a mesma entrada, o mesmo ambiente e a mesma pasta que recebia
- **E** interrompido, o teste não deixa processo nem arquivo

Verificação:
1. `grep -qF 'parte "fatia-$vez" fatia "$vez"' pecas/claude/hooks/safety-net.test.sh && sh pecas/claude/hooks/safety-net.test.sh | grep -qF 'safety-net: 1069 passaram, 0 falharam'`
2. `grep -qF 'await Promise.all(Array.from(' pecas/opencode/plugins/safety-net.test.mjs && node pecas/opencode/plugins/safety-net.test.mjs | grep -qF '680 passaram, 0 falharam'`
3. `grep -qF 'if [ "$julgados" -ne "$TOTAL" ]' pecas/claude/hooks/safety-net.test.sh && grep -qF 'if (passou + falhou !== linhas.length)' pecas/opencode/plugins/safety-net.test.mjs`
4. `grep -qF 'conferir "interrompida no meio, nenhuma parte fica viva" 0' tests/safety-net-sobras.test.sh && sh tests/safety-net-sobras.test.sh`
5. `grep -qF 'for f in safety-net.sh safety-net.test.sh safety-net.fixtures.txt; do' tests/safety-net-sobras.test.sh && [ "$(grep -cF 'safety-net.fixtures.txt' tests/safety-net-sobras.test.sh)" -eq 2 ]`
6. `grep -qF 'conferir "caso escrito fora das partes derruba a rodada" parou' tests/safety-net-sobras.test.sh && grep -qF 'conferir "interrompida com partes já terminadas, nada fica na raiz" 0' tests/safety-net-sobras.test.sh`

#### AC-2803 — Os testes de uma tarefa rodam juntos

- **Dado** dois ou mais testes do kit nos argumentos do `testar.sh`
- **Quando** ele roda
- **Então** só eles rodam, ao mesmo tempo, e na rodada verde a última linha diz `parcial`
- **E** com um teste vermelho a saída é 1, e com um nome que não é teste do kit é 2, sem rodar nada
- **E** a lista roda sem os ganchos ligados e sem a lista de termos
- **E** teste da lista que passa do prazo é encerrado e sai pelo nome, como no portão
- **E** teste repetido na lista roda uma vez só
- **E** sem argumentos o portão é o de antes, com as exigências dele
- **E** o CLAUDE.md manda usar a lista no `verifica` com mais de um teste

Verificação:
1. `sh testar.sh tests/versao.test.py tests/settings.test.py | tail -1 | grep -qF 'parcial, 2 harnesses verdes'`
2. `sh tests/testar-saida.test.sh | grep -qF 'ok     lista: vermelho sai 1, nome errado sai 2'`
3. `sh tests/testar-saida.test.sh | grep -qF 'ok     lista: roda sem ganchos e sem lista de termos'`
4. `sh tests/testar-saida.test.sh | grep -qF 'ok     sem argumentos: o portão inteiro, com as exigências'`
5. `sh tests/testar-saida.test.sh | grep -qF 'ok     lista: o teste que trava é encerrado no prazo'`
6. `grep -qF 'sh testar.sh <testes>' CLAUDE.md`
7. `sh tests/testar-saida.test.sh | grep -qF 'ok     lista: teste repetido roda uma vez só'`

### US-2801 — O ajuste do cache vai só para quem ganha com ele

Como quem mede o consumo, quero a recomendação de prazo por tipo de agente, para mexer só em quem espera.

#### AC-2801 — O medidor diz o prazo de cada tipo de agente

- **Dado** transcrições com uma `etapa` que esperou mais de 5 minutos e um `pleno` que não esperou, com 100 turnos ou mais cada
- **Quando** se roda o `medir-consumo.py`
- **Então** sai uma linha por tipo, `1 h` para a `etapa` e `5 min` para o `pleno`, cada uma com a parte da gravação que está em 1 hora
- **E** a linha que somava os subagentes não existe mais, e a da principal não muda
- **E** tipo com menos de 100 turnos e transcrição sem tipo não ganham linha

Verificação:
1. `grep -qF 'startswith("TTL recomendado etapa: 1 h")' pecas/claude/medir-consumo.test.py && grep -qF 'em uso: 1 h em 100% da gravação' pecas/claude/medir-consumo.test.py && python3 pecas/claude/medir-consumo.test.py`
2. `grep -qF 'conferir("TTL: a linha que somava os subagentes saiu"' pecas/claude/medir-consumo.test.py && python3 pecas/claude/medir-consumo.test.py`
3. `grep -qF '("etapa", 99, 6, False), (None, 120, 6, False)' pecas/claude/medir-consumo.test.py && python3 pecas/claude/medir-consumo.test.py`

#### AC-2805 — A skill `consumo` propõe o ajuste no lugar certo

- **Dado** a linha `TTL recomendado` de um tipo com `1 h`
- **Quando** o agente segue a skill `consumo`
- **Então** a proposta é o `cacheTtl` no cabeçalho daquele agente, nunca o ajuste global
- **E** antes dela vem a causa: teste ou portão acima de 5 minutos se encurta primeiro

Verificação:
1. `grep -F 'TTL recomendado' pecas/spec/consumo/SKILL.md | grep -qF 'cacheTtl'`
2. `grep -F 'TTL recomendado' pecas/spec/consumo/SKILL.md | grep -qF 'se encurta primeiro'`

## Suposições

- O ganho em token é estimativa, sobre um projeto só, este. Em projeto de cliente está medido só o tempo dos dois testes da trava.
- Os tempos são de uma máquina de 32 núcleos. Numa de 3 ou 4, como as do CI, o portão inteiro leva o mesmo que antes. O teste da trava sozinho ganha também em 4 núcleos: 244 s antes e 88 s depois; o do plugin, 118 s e 63 s. Em 8 e em 16 núcleos, o portão não foi medido.
- Limite: com o `sh` do Debian e do Ubuntu, a parte roda com o SIGINT ignorado, e a trava chamada dali também. Uma trava que se matasse com SIGINT num caso só seria reprovada pelo teste antigo e passa no novo. No bash 5, que é o do portão no Linux, não há diferença: ela reprova. No bash 3.2 do macOS isso não foi medido.
- Na assinatura, quanto a cota pesa gravação e leitura não é público. A economia está em preço de API.

## Perguntas em aberto

- Nenhuma.

## Grafo de execução

```plano
limite: 3
devs: 1
depois: 221226-continue-a-instalacao
justificativa: 3 tarefas numa etapa só, sem arquivo em comum; o CHANGELOG das três fica com a T-2800

### T-2804 — O teste da trava roda em partes ao mesmo tempo [concluida]
- refs: AC-2804
- depende: -
- escreve: pecas/claude/hooks/safety-net.test.sh, pecas/opencode/plugins/safety-net.test.mjs, tests/safety-net-sobras.test.sh
- possui: -
- le: -
- contexto: a D1 e a D5. O código está no `5d7d956` do ramo `ensaio/221226-2`, com a correção dos dois achados do juiz: trazer esse commit. O que ele tem: em safety-net.test.sh, três funções, `fatia <vez>` (a tabela, só com o caso cujo número dá resto `<vez>` na divisão por FATIAS), `calibracao` e `demais_blocos`; a função `copia_trava`, que os dois blocos usam, vem antes deles. No fim do arquivo, `parte <nome> <função>` roda cada uma num processo próprio e grava a conta em `$KIT_TMP/conta-<nome>`; depois do `wait`, a soma: parte sem conta é uma falha, e a diferença entre os casos julgados e os do arquivo é outra. O temporário da parte vai na variável `TMP_PARTE`, que não é exportada: exportar TMPDIR mudava o ambiente em que a trava é julgada. Quem apaga as pastas é a rodada, e não a parte. FATIAS é 2. O caso do relógio roda sozinho, depois das partes. Os dois casos da E25 ficam dentro de `demais_blocos`. Um `set -e` antes das funções, que as partes e a limpeza de saída desligam, derruba a rodada se alguém escrever caso fora das partes. Em safety-net.test.mjs, o laço da tabela é uma fila em `Promise.all`, com a metade de `availableParallelism()`, de 1 a 4, e a mesma comparação. Em safety-net-sobras.test.sh, os casos da interrupção com as partes no meio, com a tabela inteira. O corpo dos casos e o safety-net.fixtures.txt não mudam
- prova: ANTES, um caso por vez; DEPOIS, dentro do portão com a máquina calma, o safety-net.test.sh de 427 a 479 s a 117 a 198 s e o safety-net.test.mjs de 227 a 315 s a 58 a 138 s, com os mesmos 1069 e 680 verdes; cada chamada à trava com a mesma entrada, o mesmo ambiente e a mesma pasta nos dois testes, comparadas uma a uma; reprovam pelo motivo certo três casos com o esperado trocado, um caso fora da fila, uma fatia, a calibração e os demais blocos mortos no meio, a trava que para de barrar e um bloco escrito depois da soma; interrompido com TERM, INT e HUP, nenhuma parte viva e nenhum arquivo
- verifica: grep -qF 'parte "fatia-$vez" fatia "$vez"' pecas/claude/hooks/safety-net.test.sh && sh testar.sh pecas/claude/hooks/safety-net.test.sh pecas/opencode/plugins/safety-net.test.mjs tests/safety-net-sobras.test.sh
- executor: pleno
- decidir: portabilidade: as partes no sh do Linux e no do macOS, sem vetor e sem `wait -n`

### T-2803 — O testar.sh roda juntos os testes de uma tarefa e começa pelos longos de hoje [concluida]
- refs: AC-2803
- depende: -
- escreve: CLAUDE.md, testar.sh, tests/testar-saida.test.sh
- possui: -
- le: -
- contexto: a D2. O código está no `55678e7` do ramo `ensaio/221226-2`: trazer esse commit. O que ele tem: o teto de JOBS fica em 8, e a lista LONGOS vai do maior para o menor na medição de 23/12. Depois de tirar o `-v`, os argumentos são a lista: JOBS de 2 para cima; a conferência dos ganchos e da lista de termos só roda sem argumentos; cada nome é conferido em `$T/lista` (fora dela, mensagem e saída 2), que vira a lista pedida, e `$T/seriais` vira a interseção; o xargs dos seriais não roda com o arquivo vazio, e recebe o "$PRAZO" como o da fila; com a lista, pula o verificar-versao.sh; a última linha verde vira `testar: parcial, N harnesses verdes em Xs (o portão é sem argumentos)`. Nome repetido conta uma vez. No teste, os casos da lista, depois dos casos do prazo que o desenv já tem, e as duas exigências do portão sem argumentos: os ganchos e a lista de termos
- prova: ANTES, o `testar.sh` ignora os argumentos e roda tudo; DEPOIS, roda só os pedidos, ao mesmo tempo, com o prazo, e o portão sem argumentos exige o que exigia
- verifica: sh testar.sh tests/testar-saida.test.sh tests/versao.test.py | tail -1 | grep -qF 'parcial, 2 harnesses verdes'
- executor: mecanico
- decidir: -

### T-2800 — O medidor recomenda o prazo por tipo de agente [concluida]
- refs: AC-2801, AC-2805
- depende: -
- escreve: CHANGELOG.md, docs/DOCUMENTACAO.md, docs/site/index.html, pecas/claude/medir-consumo.py, pecas/claude/medir-consumo.test.py, pecas/spec/consumo/SKILL.md
- possui: -
- le: -
- contexto: a D3 e a D4. O código está no `8206511` do ramo `ensaio/221226-2`: trazer esse commit. O que ele tem: em medir-consumo.py, onde `cache_tok` e `grav_tok` somam em `subagentes`, somar também no tipo do agente, só quando a transcrição é de subagente (`sub`); imprimir a principal como hoje e um tipo por linha, do maior para o menor número de turnos, a partir de 100 turnos (o corte não vale para a principal), sem o rótulo genérico `subagente`; a linha do tipo termina com `em uso: 1 h em N% da gravação`. No teste, a `etapa` com 100% e o `pleno` com 0% em 1 hora. Na SKILL.md de consumo, a linha `TTL recomendado` da tabela diz: uma da principal e uma por tipo de subagente com 100 turnos ou mais; na principal o ajuste é o `promptCacheTtl`, no tipo é `experimental:` com `cacheTtl` no cabeçalho daquele agente, nunca o `subagentPromptCacheTtl`, que vence o cabeçalho; antes de propor, a causa da espera; e ficam a conta de 1,6 × C ÷ n, o "só vira proposta se diferir do que está em uso", o "como experimento" e os indicadores `pct_1h_*` e `acerto_*`. Na DOCUMENTACAO.md, os três trechos que dizem `TTL recomendado` por balde. No CHANGELOG.md, em "Não lançado", duas entradas: os dois testes da trava em partes, com a soma conferida, para quem os roda no projeto, e o prazo por tipo de agente. docs/site/index.html só pelo gerador, se ele mudar
- prova: ANTES, a saída tem `TTL recomendado subagentes`; DEPOIS, uma linha por tipo, a etapa que espera com 1 h e 100% em uso, o pleno que não espera com 5 min e 0%
- verifica: grep -qF 'em uso: 1 h em 100% da gravação' pecas/claude/medir-consumo.test.py && python3 pecas/claude/medir-consumo.test.py && grep -F 'TTL recomendado' pecas/spec/consumo/SKILL.md | grep -qF 'cacheTtl'
- executor: mecanico
- decidir: -
```

## Rollback

Reverter os commits do 221226-2 que mexem fora de `docs/plans/`, do mais novo para o mais antigo: as correções vêm depois das tarefas que corrigem, e o parágrafo do `sh testar.sh <testes>` na DOCUMENTACAO.md veio no commit da T-2800. Nada fica no projeto instalado além de testes, medidor e texto de skill, que a atualização seguinte repõe.

## Fecho

Fechado em 23/12/2026. Feitos, com os números na `## Execução` e na `## Conferência`:

- O portão verde, com o tempo medido antes e depois: a pior rodada de depois (390 s) ficou abaixo da melhor de antes (440 s).
- Os dois juízes sobre a T-2804 e o conjunto, um de cada vez. Os dois fecharam.
- O CI verde nas três máquinas, com o bash 3.2 do macOS. O tempo ali não mudou.
- A medição da `etapa` depois da troca está na lista de pendências do índice, e não prende o plano.

### NÃO CONFERIDO

- O limite do SIGINT (`## Suposições`) no bash 3.2 do macOS: o teste passa lá, mas a sabotagem não foi repetida nele.
- O ganho em token: depende de quanto as esperas passam dos 5 minutos no uso real, e quem mede é a pendência do índice.

## Comunicados

## Execução

- Aprovado pelo dono em 23/12/2026, com o pedido de cuidado total. O 221226 foi fechado antes, porque só cabe um plano ativo.
- Linha de base (23/12/2026, no `cceeed7`, que tem o mesmo código do commit da aprovação): `sh testar.sh` deu `testar: 161 harnesses verdes em 490s`, saída 0.
- As três tarefas (23/12/2026) vieram do ramo `ensaio/221226-2`, um commit por tarefa: T-2804 (fbdee21), T-2803 (7b93447) e T-2800 (6bb7ab4). O código ficou igual ao do ramo. Nenhuma linha de caso saiu dos testes: mudaram a criação das pastas temporárias, a limpeza delas e o texto do medidor que a D3 troca.
- A trava recebe o mesmo nos dois testes: 1227 chamadas em cada um, com a mesma entrada, o mesmo ambiente, a mesma pasta e a mesma resposta, comparadas uma a uma.
- Correção depois da aprovação, na T-2804, pelo achado da `## Conferência`: 6820d23. O `set -e` que o juiz sugeriu, sozinho, cortaria a limpeza de uma rodada interrompida com parte já terminada (provado: sobram 3 pastas na raiz). Entrou com o `set +e` na limpeza e um teste para cada um, que reprova sem a correção. Antes do envio, mais uma: 183d90c. O caso das partes já terminadas olhava os processos num instante só, e uma máquina cheia poderia reprová-lo sem defeito; agora ele espera as fatias acabarem. Sem o `set +e` na limpeza, continua reprovando.
- Correções pelo segundo juiz: e608a0a, na T-2803 (teste repetido na lista roda uma vez só, e um teste cobra a lista de termos no portão; cada um reprova sem a correção), ba5cd24, na T-2800 (uma sobra no teste do medidor), e dd3e9ce, na T-2800 (os textos do ajuste por agente). Na releitura dele, mais um, na T-2800: a tabela da atualização à mão também cita o `condutor`, que faltava nela, e o ajuste nos juízes.
- Os nomes que a skill `consumo` ensina, `experimental:` com `cacheTtl`, `promptCacheTtl` e `subagentPromptCacheTtl`, e a ordem entre eles foram conferidos na documentação do Claude Code em 23/12/2026. O ajuste por agente existe da 2.1.248 em diante.
- Tempo do portão, na mesma sessão, com a carga abaixo de 10 no começo: 440 s e 490 s no `cceeed7`; 279 s, 352 s, 275 s e 324 s com o plano, as duas últimas no d5f23df, com `testar: 161 harnesses verdes`. O teste da trava levou 427 s e 479 s antes, e de 117 s a 198 s depois.
- O portão no commit enviado (435ffb3): `testar: 161 harnesses verdes em 390s`, saída 0, com outra conferência rodando ao mesmo tempo. No a3cb2f6 e no d5bc884, 336 s e 306 s.
- CI verde nas três máquinas, no 435ffb3 (rodada 51458239692), com o bash 3.2.57 no macOS: 1069 casos da trava, 680 do plugin e 16 do teste de sobras em cada uma. O macOS só achou máquina no terceiro pedido.
- O CI não ficou mais rápido. Com os mesmos 161 testes, antes (6f6b918 e b51c316) e depois: macOS, 2338 s e 2034 s, depois 2376 s; ubuntu-24.04, 1016 s e 1165 s, depois 1157 s; ubuntu-22.04, 575 s e 972 s, depois 999 s. Entre as duas rodadas de antes a diferença já era maior que essa. Por isso o portão de antes (cceeed7) e o enviado rodaram também aqui, ao mesmo tempo, cada um preso a 4 núcleos: 830 s e 809 s, os dois com os 161 verdes. Em máquina pequena, o plano não pesa nem ganha.
- Consumo de 22 e 23/12/2026, com todas as sessões do projeto: acerto do cache de 97,1% na principal e 93,1% nos subagentes. O medidor novo já separa por tipo: `etapa` com 1 h (uma pausa a cada 14 turnos) e `condutor` com 1 h (uma a cada 5); `pleno`, `mecanico` e os dois juízes, com 5 min.

## Conferência

O dono pediu juízes três vezes em 22/12/2026. Todos Sonnet, porque quem escreveu foi o Opus.

- 1ª rodada, 3 juízes (`direção`, `coerência e execução`, `fechamento`): 1 BLOQUEIA (a mudança não chegava a projeto instalado), 11 CORRIGE.
- 2ª rodada, 2 juízes (`economia líquida`, `qualidade`): 0 BLOQUEIA, 8 CORRIGE.
- 3ª rodada, 2 juízes (`lema`, `execução`): 0 BLOQUEIA, 11 CORRIGE. Um deles implementou as tarefas num clone. Os dois disseram que o plano não fechava.

- 4ª rodada, em 23/12/2026, 1 juiz (`direção`), porque o plano esperou na fila: 1 BLOQUEIA (o código do ensaio só existia numa pasta temporária), 3 CORRIGE, 3 NOTA. Fechamento: Sonnet · não fecha, por uma frase das novidades que prometia mais do que a medida; a frase foi corrigida, e o ponto vai ao dono junto com o pedido de aprovação.
- 5ª rodada, em 23/12/2026, 1 juiz isento (`trava e segurança`), sobre o diff da T-2804, rodando o teste antigo e o novo: 1 CORRIGE (caso escrito entre o último bloco e a soma sumia calado) e 1 NOTA (o limite do SIGINT, nas Suposições). As sabotagens reprovaram nos dois testes, com a mesma lista de casos: a trava que nunca barra, uma regra da tabela, a calibração, os links, o idioma, o relógio e a trava que só funciona com TMPDIR; e, no plugin, a tabela e a que nunca barra. Interrompido com TERM, INT e HUP, do preparo ao relógio e com partes já terminadas, não deixou pasta nem processo. Segunda passada, sobre o 6820d23: fecha.
- 6ª rodada, em 23/12/2026, 1 juiz (`coerência e execução`, Sonnet), sobre o conjunto: 3 CORRIGE (teste repetido na lista, a exigência da lista de termos sem teste e o Rollback desatualizado) e 3 NOTA. `MONTAGEM: o texto da T-2803 na DOCUMENTACAO.md foi no commit da T-2800, que é quem escreve esse arquivo · docs/DOCUMENTACAO.md:2577 · 221226-2, T-2803 e T-2800`: fica como está, com um dev só, e o Rollback diz. Segunda passada, sobre o a3cb2f6: fecha, com 1 CORRIGE (o Rollback deixava de fora o commit que só muda texto, e o `git revert` parava em conflito) e 2 NOTA (a verificação 5 da AC-2804, que uma amostragem posta depois do laço passaria, e o ajuste dos juízes e do `condutor` na atualização à mão). Os três corrigidos.

Aceitos: todos. A 3ª rodada inverteu o plano: a hora de cache como padrão saiu e o portão rápido, que era a causa, entrou.
Rebatidos: a nota da 6ª rodada de que o `cacheTtl` se perde no `atualizar`. Provado num projeto de teste: ele não toca no arquivo do agente, e o ajuste fica.
Ao dono: o experimento da `etapa` no Sonnet e a correção da conta repetida no medidor.
