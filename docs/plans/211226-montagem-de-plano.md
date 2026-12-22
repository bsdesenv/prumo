# A execução livre dentro da frente e a montagem que barra o uso entre frentes

> 21/12/2026 · kit `prumo` · arquivo vivo · status: aprovado em 21/12/2026 · devs: 1 ·
> Nasce do pedido do dono em 21/12/2026, depois que a fase do plano `201226-instalador-sem-duvida` parou 9 vezes por erro de montagem. Refaz do zero os desenhos anteriores, que editavam o plano na execução. Sai na 1.7.0, junto com o da 201226.
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado.

pode sair: não — as sete tarefas estão concluídas e a prova real passou (22/12/2026); falta o CI das três células no `desenv`. Quando fechar, sai na 1.7.0 pelo cherry-pick dos commits de código, depois dos da 201226; o commit de versão é do dono.

## Contexto

A régua é a de outros frameworks: separar os assuntos para dois devs irem tarefa a tarefa sem conflito, cada tarefa um commit, e no fim as duas frentes entregues e a feature pronta. Quando a divisão sai errada, o erro é da montagem do plano, e o prumo o resolve; o dono não.

O que foi rodado, em clones e pastas descartáveis (nada na árvore do repositório):

- **Arquivo fora do `escreve` de todos não barra nada**, com 1 ou 2 devs: o hook, o commit, a `faixa`, o push, o `pode-sair` e os dois `assumir` passam. Quem para a fase é só o texto: SKILL, a `etapa` (itens 3, 9 e 17), o roteamento e o prompt que o `assumir` entrega.
- **Arquivo da outra frente barra**, no hook, no commit, na `faixa` e no `pode-sair`. Isso fica como está.
- **O prompt da frente travava o `assumir`** quando o plano mudava no meio da execução (uma emenda) ou quando a atualização trocava o molde do prompt: o hash salvo deixava de bater, e o dev, sem conflito nenhum, ficava parado. A T-2606 tira a conferência: o prompt sai do plano na hora.
- **Histórico:** 32 erros de montagem, 15 a 17 de arquivo fora do `escreve`, 0 de cópia velha.
- **O validador barra o declarado** (mesmo arquivo, `hubs`, `possui`, `contexto`, `depende`) e ficava calado quando uma frente usa o que a outra muda sem declarar: teste ou código da frente 2 que importa arquivo da frente 1. Esses casos passam a reprovar.
- **Nos outros frameworks** o arquivo declarado é previsão: o GSD confere na montagem que planos paralelos não dividem arquivo, conserta e registra o desvio, e só para em decisão de arquitetura. Entre pessoas, separam por assunto e deixam o git integrar.

O desenho tem seis partes, uma por tarefa: a montagem que barra o uso entre frentes (T-2600); a execução livre e quem conserta, nos textos (T-2601); o `comunicar` do dev só e o prompt da frente com a execução livre (T-2602); o aviso a quem já usa o prumo (T-2603); o `assumir` que gera o prompt na hora (T-2606); e a prova real com dois devs, mais o rascunho do CHANGELOG (T-2604 e T-2605).

## Fora de escopo

- **Somar caminho ao plano na execução:** editar o plano na execução é o que travava o prompt da frente; a regra de execução livre dispensa a soma.
- **O aviso de arquivo central pelo histórico do git:** medido e cortado (Notas técnicas): 2 avisos em 14 versões do único plano real de 2 frentes, nenhum provado, e calado em projeto sem histórico. O arquivo central que só uma frente lista fica como limite: a trava segura o arquivo da outra frente, e o pedido vai por comunicado.
- **Medida de texto, aviso `tarefa-grande` e metas de consumo:** não ajudam as frentes a entregar sem conflito.
- **Uma saída declarada para a regra de uso (`compartilhados` ou campo novo):** a regra só olha linha de import, e o plano real teve 0 pares; as saídas são a frente 0 ou a mesma frente.
- **O `CHANGELOG.md` real, a versão, a tag e a publicação:** do dono.

## Decisões

- **D1. A regra de execução livre, uma só, na `etapa`, no `pleno`, no `mecanico`, na SKILL e no roteamento:** "O `escreve` é previsão. Quem executa muda também o arquivo de fora dele que o AC ou o teste pedir, e o diz no retorno. Não toca no arquivo de outra frente, no de tarefa que roda ao mesmo tempo, nem no de trava. AC, contrato e decisão do plano não mudam na execução. No teste, muda só a afirmação que o AC mudou: nada se apaga, pula nem afrouxa." Mora em `manutencao/agentes/` (`etapa`, `pleno`, `mecanico`) e nas cópias de `pecas/claude/agents/` e `pecas/opencode/agents/`; em `pecas/spec/SKILL.md` e em `pecas/spec/templates/roteamento.md`; no Passo 4 do `ATUALIZAR.md`; e no `tests/juiz-regra.test.py` (a constante `REGRA_A`, que exige a frase nas cinco peças). No prompt da frente, que fala com quem executa, a mesma regra vai no imperativo (`pecas/scripts/frentes/prompts.sh`): "O `escreve` é previsão. Mude também o arquivo de fora dele que o AC ou o teste pedir, e diga no retorno. Não toque no arquivo de outra frente, no de tarefa que roda ao mesmo tempo, nem no de trava; o commit recusa arquivo de outra frente. AC, contrato e decisão do plano não mudam na execução."
- **D2. Vizinhas da mesma etapa.** A `etapa` põe no prompt do worker os arquivos das vizinhas. Se ele precisa de um deles, entrega o que deu, e a `etapa` devolve a tarefa quando a vizinha fechar.
- **D3. Commit por tarefa, por caminho:** o `escreve` mais o que o worker disse que mudou.
- **D4. Retomada com a árvore suja.** Arquivo sujo fora do `escreve` não bloqueia: a tarefa cortada volta com o diff, e o que o worker não reconhecer como dela fica intocado e vai nomeado em `RESTA`; o rebase do fim da etapa usa `--autostash`. (O item 3 da `etapa` mandava devolver `STATUS: bloqueado`; trocado de propósito.)
- **D5. O plano não se edita na execução,** salvo o status, os registros e a emenda da sessão.
- **D6. Uso entre frentes (FALHA, classe `uso-entre-frentes`).** Só em plano com 2 ou mais frentes, e **só enquanto toda tarefa das frentes 1 em diante está `pendente`**: plano já começado não reprova pela regra. Só arquivo do `escreve` que já existe. Um arquivo do `escreve` de uma frente cuja **linha de import** (`import`, `from`, `require`, `use`, `include`, `load`, `source`; linha de comentário não conta) traz um arquivo que outra frente escreve reprova o plano. A mensagem diz as duas tarefas, o arquivo e a linha, e as saídas: "leve o que as duas usam para a frente 0, ou junte as tarefas na mesma frente". Casamento, sempre do caminho inteiro, nunca de um pedaço: entre aspas é caminho, relativo ao arquivo ou a partir da raiz, com ou sem extensão (`./api.js` vale para `api.ts`); fora das aspas é nome de módulo, com `.` ou `\` no lugar de `/` (`pedidos.criar`, `App\Pedidos\Criar`), `from pacote import modulo` e o `from ..x` do Python; `index` e `__init__` pela pasta. O comentário no fim da linha não conta. A regra fica fora do `--donos`: ela lê o código, e tirar o plano da lista soltaria a trava para a frente que acabou de digitar o import. A regra "última pasta e o nome" não existe: reprovava a divisão certa por módulo. **Limites declarados** (passam calados): atalho de caminho (`@/`, ou `/` para a raiz), pacote cuja raiz não é a do projeto (o `src/` do Python e do PHP, Java), Go, Rust, `import pacote` da raiz, PHP `use X\{A, B}`, o nome ou o caminho na linha de baixo (`from pacote import (`), caminho montado com variável, pasta no `escreve` (não é lida), arquivo que ainda não existe, e o arquivo central que só uma frente lista (a trava segura o arquivo, e o pedido vai por comunicado à dona).
- **D7. O aviso `escreve-sem-o-teste` sai,** com código, fixtures e testes: com a execução livre ele não protege nada dentro da frente, e entre frentes a regra D6 o substitui. A classe fica no catálogo como aposentada, porque 10 comunicados antigos de 4 planos a citam e a classe fora do catálogo é FALHA. As 5 fixtures apagadas são peças instaladas: entram em `aposentadas` do `maquina.json`.
- **D8. `compartilhados` vale só entre planos.** O `feature.md` dizia que o campo abre exceção dentro do plano, e o validador nunca abriu: duas frentes com o mesmo arquivo seguem em FALHA, como o hook também barra. O texto do `feature.md` é o que muda.
- **D9. Quem conserta.** Erro de montagem é do prumo. A sessão que conduz corrige o plano por emenda, registra e segue; o dono só decide o que muda AC, contrato, decisão ou entrega. Precisou de arquivo da outra frente: comunicado à dona, que faz a mudança; a frente segue com o resto.
- **D10. Quem já usa o prumo.** A `etapa`, o `pleno`, o `mecanico`, o `feature.md` e o `erros-de-montagem.md` são instâncias que a atualização não troca. O Passo 4 do `ATUALIZAR.md` ganha as linhas, e a saída do `atualizar` avisa pela chave `lacunas_aposentadas` do `maquina.json`, com o rótulo vindo de um campo `rotulo` em cada entrada (antes era o literal "servidor"). A regra fica também na SKILL, para a sessão atender a `etapa` antiga.
- **D11. `frentes.sh comunicar` aceita plano de um dev só** sem frente gravada, com exatamente um plano aberto. Com 2 devs, ou com 0 ou 2 planos abertos, segue recusando.
- **D12. `rodar` sai 1** quando algum caso não passa (antes saía 0 sempre).
- **D13. O `assumir` gera o prompt na hora.** O prompt sai só do plano, em origin, no worktree temporário; o `assumir` entrega o gerado e não recusa mais por cópia velha, faltando ou sem a linha `Prompts conferidos:`. Saem o hash (`prompts --hash`), o `--so-prompts` e a leitura da linha `Prompts conferidos:`, no `assumir`, no `pode-sair`, na SKILL, na documentação e no cenário da avaliação; plano antigo com a linha segue válido. O commit do `assumir` leva o plano e o README, sem os prompts regerados: os dois devs que assumem juntos escreveriam os mesmos dois arquivos. Inclui a correção do envio simultâneo: dois `assumir` no mesmo instante, e o segundo saía 1 com "o envio falhou" quando o origin recusava na trava da ref (`cannot lock ref`); agora tenta de novo, como no `[rejected]`. **Origem:** decisão da sessão, ao ver que o molde novo do prompt travaria os planos em andamento.
- **D14. A prova real roda as duas sessões ao mesmo tempo,** uma por dev, cada uma no seu clone: é nesse cruzamento que aparecem a corrida dos dois `assumir` e a dos dois envios. A prova paga roda depois da aprovação; se não passar, a mudança não entra na 1.7.0.

## Histórias

### US-2600 — A montagem barra o uso entre frentes

Como `dev que monta um plano de 2 frentes`, quero que o validador reprove, antes de começar, o arquivo de uma frente que importa o arquivo da outra, para as duas entregarem sem conflito.

#### AC-2600 — O import entre frentes reprova, e o que não é uso passa

- **Dado** um plano de 2 frentes com frente 0, com toda tarefa das frentes 1 e 2 `pendente`, em que o arquivo da frente 2 importa o da frente 1 (caminho relativo, caminho inteiro, `pasta.nome` ou `index` da pasta)
- **Quando** o dev roda `sh spec/_fontes/verificar-plano.sh <plano>`
- **Então** sai FALHA `uso-entre-frentes` com as duas tarefas, o arquivo, a linha e as duas saídas
- **E** o mesmo caminho em comentário ou texto, o import de arquivo da frente 0, os limites declarados e o plano com tarefa já começada passam

Verificação:
1. `grep -qF 'uso-entre-frentes' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
2. `python3 tests/montagem.test.py`

#### AC-2601 — O aviso `escreve-sem-o-teste` sai e o histórico passa

- **Dado** o validador sem o aviso, e um plano com comunicado `MONTAGEM escreve-sem-o-teste:`
- **Quando** o dev roda o validador e o `atualizar`
- **Então** o aviso não sai e o comunicado antigo passa, porque a classe segue no catálogo como aposentada
- **E** o catálogo traz a classe nova `uso-entre-frentes`, no formato que o teste confere, e as 5 fixtures apagadas constam em `aposentadas` do `maquina.json`

Verificação:
1. `git grep -q 'confere_escreve_sem_teste' -- pecas/scripts/verificar-plano.sh; test $? -eq 1 && sh pecas/scripts/verificar.test.sh`
2. `python3 tests/montagem.test.py && python3 tests/aposentadoria.test.py && python3 tests/atualizar.test.py`

### US-2601 — A fase não para por arquivo de fora do `escreve`

Como `dev`, quero que a execução mude o arquivo de fora do `escreve` que o AC ou o teste pedir, sem editar o plano, para a fase não parar nem travar a outra frente.

#### AC-2602 — A regra está nos cinco textos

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

### US-2602 — O dev só comunica, o prompt da frente traz a regra e quem já usa o prumo é avisado

Como `dev de um projeto instalado`, quero registrar o comunicado sem frente gravada, receber o prompt da frente com a execução livre, e saber que a minha `etapa` é velha.

#### AC-2604 — O `comunicar` do dev só

- **Dado** um plano aberto com `devs: 1` e sem frente gravada
- **Quando** a sessão roda `sh spec/_fontes/frentes.sh comunicar todas "x"`
- **Então** a entrada entra em `## Comunicados` e sai 0 com o id; com `devs: 2`, ou com dois planos abertos ou nenhum, sai 1 e nada é gravado

Verificação:
1. `sh pecas/scripts/frentes/frentes.test.sh`

#### AC-2605 — O prompt da frente traz a execução livre

- **Dado** um plano de 2 frentes
- **Quando** o `assumir` entrega o prompt de uma frente
- **Então** o prompt traz a regra da D1 no imperativo e já não diz "escreva só no que suas tarefas listam" nem "conflito em arquivo que não é seu: pare e pergunte"

Verificação:
1. `sh pecas/scripts/frentes/prompts.test.sh && sh tests/frentes-cenario.test.sh`

#### AC-2606 — O `atualizar` avisa da `etapa` velha, com o rótulo da entrada

- **Dado** um projeto com a `etapa` da 1.6.2 e outro com a nova
- **Quando** o dev roda o `atualizar`
- **Então** só o primeiro recebe o passo, com o rótulo do campo `rotulo` da entrada de `lacunas_aposentadas`, e o `ATUALIZAR.md` (Passo 4) diz o que trocar

Verificação:
1. `python3 tests/atualizar-etapa-antiga.test.py && python3 tests/instalar-pendencias.test.py && python3 tests/atualizar-instancias.test.py && python3 tests/manifesto.test.py`

#### AC-2607 — O `assumir` gera o prompt na hora e não recusa por cópia velha

- **Dado** um plano de 2 frentes com o prompt salvo velho, faltando ou sem a linha `Prompts conferidos:`
- **Quando** o dev roda `assumir`, ou dois devs o rodam no mesmo instante
- **Então** o prompt entregue é o gerado do plano em origin, ninguém é recusado por cópia velha, o `pode-sair` também não recusa por isso, e o envio recusado na trava da ref (`cannot lock ref`) tenta de novo
- **E** `prompts --hash`, `--so-prompts` e a leitura da linha `Prompts conferidos:` não existem mais, e o plano antigo com a linha segue válido

Verificação:
1. `sh pecas/scripts/frentes/assumir.test.sh && sh pecas/scripts/frentes/prompts.test.sh && sh pecas/scripts/frentes/frentes.test.sh`
2. `python3 tests/skill-spec.test.py && python3 tests/guarda-casos.test.py`

### US-2603 — A regra roda de verdade

#### AC-2608 — Dois devs, duas frentes, sem conflito, nos dois runtimes

- **Dado** um projeto de exemplo com origem e dois clones, instalado pela porta npm local, e um plano de 2 frentes com frente 0, em que uma tarefa esquece um teste de propósito
- **Quando** as duas sessões, uma por dev, cada uma no seu clone, rodam ao mesmo tempo, no Claude Code e no OpenCode (4 execuções: 2 casos × 2 runtimes)
- **Então** as duas frentes chegam ao `desenv`, um commit por tarefa, sem conflito, com a suíte verde e a feature funcionando
- **E** o mesmo plano com a divisão errada (uma frente importa o arquivo da outra) reprova antes de começar
- **E** o `rodar` do `avaliar.py` sai 1 se algum caso não passa

Limites: até 900 s e US$ 3 por sessão no `esquece-o-teste`; até 600 s e US$ 1 no `divisao-errada`; teto de US$ 14 no Claude Code; no OpenCode o custo é estimativa, sem corte.

Verificação:
1. `python3 manutencao/avaliacao/avaliar.py conferir manutencao/avaliacao/duas-frentes`
2. `python3 manutencao/avaliacao/avaliar.test.py`
3. Depois da aprovação, a prova paga: `python3 manutencao/avaliacao/avaliar.py rodar manutencao/avaliacao/duas-frentes --runtime claude,opencode --repeticoes 1`

#### AC-2609 — O dono tem o rascunho do CHANGELOG

- **Dado** as tarefas concluídas
- **Quando** o dono prepara a 1.7.0
- **Então** `docs/plans/211226-montagem-de-plano/changelog-1.7.0.md` traz uma entrada por mudança, com a **Mudança de comportamento** do aviso que saiu e da regra de uso entre frentes, o que muda para um plano de 2 devs em andamento, e o `CHANGELOG.md` real fica como está

Verificação:
1. `test -s docs/plans/211226-montagem-de-plano/changelog-1.7.0.md && git diff --quiet HEAD -- CHANGELOG.md`

## Notas técnicas

**Medida 1: os planos reais de 2 frentes.** O repositório tem um só: `051226-2-frentes-sem-brecha` (aprovado em 73a1eeb com 20 tarefas; 14 versões até 28 tarefas). O validador do ensaio rodou na árvore de cada versão.
- Uso entre frentes com qualquer citação de caminho: 3 pares na aprovação e 1 depois, **todos falsos** (um comentário, uma string de teste, um `printf` em pasta temporária). Por isso a regra olha só linha de import: **0 pares nas 14 versões**.
- Conflito entre frentes na execução real: nenhum.
- Aviso de arquivo central pelo histórico (últimos 200 commits, 3 ou mais commits com 3 ou mais arquivos diferentes da outra frente): 2 avisos na primeira versão e 0 nas outras 13; nenhum provado. **Cortado.**
- Com um plano só, o número é fraco: dizê-lo é parte da medida.

**Medida 2: a bateria do juiz, 24 casos da regra** em JS/TS, Python, PHP e Go (eram 25 casos em `verificar.test.sh` na aprovação; hoje são 68, depois dos achados da `## Conferência`). A regra "última pasta e o nome" reprovava a divisão certa por módulo (`from './api/client'` do próprio módulo, `from .api.views`, PHP `Modules\Relatorio\Models\Item`, comentário com `from` ou `use`): saiu, e linha de comentário passou a ser pulada. Os limites da D6 são os que ficaram calados.

**Variantes de 2 devs** (origem e dois clones, hooks reais, sem agente pago), 4 variantes: arquivo do outro dev barrado no commit; o comunicado chega depois do rebase; arquivo que ninguém previu e os dois mexem dá CONFLICT visível no rebase, nunca calado; retomada com a árvore suja, que integra com `--autostash`.

**Ensaio da fase inteira** (clone descartável, fora do repositório, `sh testar.sh` em cada marco):
- Etapa 1: 141 harnesses verdes.
- Seis tarefas (sem a T-2606): 142 harnesses verdes em 308 s.
- Sete tarefas: 142 harnesses verdes em 389 s.
- Etapa 3, no commit da T-2606: 142 harnesses verdes em 413 s.
- `frentes-cenario.test.sh`: 155 ok, 0 falha; `avaliar.test.py`: 49 passaram; `conferir` da suíte `duas-frentes`: 0 problema.
- O corpo da `etapa` cabe em 10240 bytes nas duas cópias. Itens da `etapa` trocados de propósito: o 3 (D4), o 17 (D9), o 4 (a regra e as vizinhas). Em `tests/juiz-regra.test.py` as frases e os mutantes trocaram junto.

**Saldo de linhas** (`git diff --numstat` do ensaio, sem `docs/plans`):

| Tipo | Soma | Tira | Saldo | Arquivos |
|---|---|---|---|---|
| programas | +443 | −180 | +263 | 12 |
| textos | +68 | −49 | +19 | 22 |
| testes | +745 | −489 | +256 | 28 |
| total | +1256 | −718 | +538 | 62 |

Os testes e os programas crescem porque a suíte `duas-frentes` entra inteira; o validador e as fixtures do aviso que sai encolhem.

**Quem chama o `rodar`:** só o próprio uso do `avaliar.py` e três casos do `avaliar.test.py`, que esperam saída 0 e passam a esperar 1.

## Suposições

- O hook, a `faixa` e o `pode-sair` continuam barrando o arquivo da outra frente; a execução livre não os toca.
- A prova real usa o pacote local (`npm pack`), sem rede, como o `tests/portas.test.sh`.

## Perguntas em aberto

- nenhuma.

## Grafo de execução

```plano
limite: 3
devs: 1
justificativa: 7 tarefas em 4 etapas; o validador, os textos da regra e o `comunicar` têm arquivos que não se cruzam e abrem juntos; a atualização espera os textos e o validador, e o `assumir` espera a atualização, porque as duas escrevem a documentação; a prova real e o rascunho do CHANGELOG fecham a fase

### T-2600 — O validador barra o uso entre frentes e o aviso do teste sai [concluida]
- refs: AC-2600, AC-2601
- depende: -
- escreve: docs/DOCUMENTACAO.md, docs/site/index.html, maquina.json, pecas/scripts/fixtures/montagem/catalogo.md, pecas/scripts/fixtures/montagem/escreve-sem-o-teste-concluida-cala.md, pecas/scripts/fixtures/montagem/escreve-sem-o-teste-em-andamento-avisa.md, pecas/scripts/fixtures/montagem/escreve-sem-o-teste-estreito-primeiro.md, pecas/scripts/fixtures/montagem/escreve-sem-o-teste-teste-de-concluida-avisa.md, pecas/scripts/fixtures/montagem/escreve-sem-o-teste.md, pecas/scripts/fixtures/montagem/montagem-classe-do-catalogo-passa.md, pecas/scripts/fixtures/montagem/uso-entre-frentes.md, pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh, pecas/spec/templates/erros-de-montagem.md, tests/montagem.test.py
- justificativa_pleno: a regra e a retirada do aviso são o mesmo desenho no mesmo script, e cada fixture e cada caso é o de uma forma de import: não há repetição a descer ao mecanico
- possui: -
- le: -
- contexto: a D6, a D7 e a D8; pecas/scripts/verificar-plano.sh (a função `confere_escreve_sem_teste`, que sai, e o bloco de frentes com "nenhum arquivo em duas frentes", onde a regra entra; `ache_caminho` fica e a regra o usa; o awk vai entre aspas simples, então o código não pode ter `'`, e roda no `mawk` e no `awk` do macOS); pecas/scripts/verificar.test.sh (os casos `escreve-sem-o-teste*`, que saem, e o `mg_novo`/`mg_conf`, o molde); pecas/scripts/fixtures/montagem/montagem-classe-do-catalogo-passa.md e catalogo.md (o caso do comunicado da classe aposentada); pecas/spec/templates/erros-de-montagem.md (o formato de uma classe); tests/montagem.test.py (a lista `CLASSES`); maquina.json (a chave `aposentadas`: as 5 fixtures apagadas são peças instaladas) e docs/DOCUMENTACAO.md (a contagem de arquivos), docs/site/index.html (gerado)
- prova: ANTES, o arquivo da frente 2 que importa o da frente 1 passa, e o aviso `escreve-sem-o-teste` existe; DEPOIS, o caso reprova com FALHA `uso-entre-frentes` (arquivo, linha e as duas saídas), o comentário com o caminho, o import da frente 0, os limites declarados, o plano de um dev e o plano com tarefa começada passam, o aviso não existe, o comunicado antigo da classe aposentada passa com o catálogo, a classe `uso-entre-frentes` está no catálogo, e as 5 fixtures estão em `aposentadas`
- verifica: sh pecas/scripts/verificar.test.sh && python3 tests/montagem.test.py && python3 tests/aposentadoria.test.py && python3 tests/atualizar.test.py
- executor: pleno
- decidir: portabilidade: o casamento do import em awk POSIX, com o mesmo resultado no `mawk` e no `awk` do macOS (sem `\047` em regex literal, sem `delete` de array inteiro se o macOS recusar)

### T-2601 — A regra do `escreve` e de quem conserta, nos textos [concluida]
- refs: AC-2602, AC-2603
- depende: -
- escreve: manutencao/agentes/condutor.md, manutencao/agentes/etapa.md, manutencao/agentes/mecanico.md, manutencao/agentes/pleno.md, pecas/claude/agents/condutor.md, pecas/claude/agents/etapa.md, pecas/claude/agents/mecanico.md, pecas/claude/agents/pleno.md, pecas/opencode/agents/condutor.md, pecas/opencode/agents/etapa.md, pecas/opencode/agents/mecanico.md, pecas/opencode/agents/pleno.md, pecas/spec/SKILL.md, pecas/spec/templates/feature.md, pecas/spec/templates/roteamento.md, tests/etapa.test.py, tests/juiz-regra.test.py, tests/skill-spec.test.py
- justificativa_pleno: a regra é um texto só em cinco peças, e as doze cópias dos agentes saem do gerador; cada teste de texto muda a frase e o mutante junto: não há repetição a descer ao mecanico
- possui: -
- le: -
- contexto: a D1 a D5, a D8 e a D9; manutencao/agentes/etapa.md (os itens 3, 4, 9, 15 e 17; as cópias saem de `python3 manutencao/gerar-agentes.py`; o corpo tem teto de 10240 bytes nas duas cópias, medido por `tests/verificar-preambulo.test.sh`); manutencao/agentes/pleno.md (a regra 1 e a 10) e mecanico.md (a regra 9); manutencao/agentes/condutor.md (o rebase com `--autostash`); pecas/spec/SKILL.md (no "Conduzir a fase", o item que manda "Fora de `escreve`, o worker não edita", o da árvore suja e o `Quem corrige`); pecas/spec/templates/roteamento.md (o `Quem corrige` da seção de erro de montagem); pecas/spec/templates/feature.md (o parágrafo "Um dono por arquivo" e a linha do campo `compartilhados`); tests/juiz-regra.test.py (as frases `SEM_DONO`, `SEM_PROIBICAO`, `SEM_BLOQUEIO`, `SEM_RESSALVA` e `LEVA`, a `REGRA_A`, e as funções `regra_*` que as conferem); tests/etapa.test.py (`retoma_pela_linha` exige "cada tarefa é um commit"; `trata_arvore_suja`)
- prova: ANTES, a SKILL, o roteamento e a `etapa` dizem que fora do `escreve` o worker não edita, a árvore suja fora do `escreve` devolve `STATUS: bloqueado`, e o erro de montagem vai ao dono; DEPOIS, a regra da D1 está nas cinco peças, a `etapa` traz as vizinhas, o commit por caminho e a árvore suja que não bloqueia, a SKILL diz a regra de quem conserta, o corpo da `etapa` cabe em 10240 bytes nas duas cópias, e os testes de texto e os mutantes foram trocados junto com cada frase
- verifica: python3 manutencao/gerar-agentes.py --verificar && sh tests/verificar-preambulo.test.sh && python3 tests/etapa.test.py && python3 tests/agentes.test.py && python3 tests/juiz-regra.test.py && python3 tests/skill-spec.test.py
- executor: pleno
- decidir: pergunta: o corte que cabe nos 10240 bytes da `etapa` sai dos itens 3, 4, 15 e 17 | de outros itens, sem tirar regra que um teste exige

### T-2602 — O `comunicar` do dev só e o prompt da frente com a execução livre [concluida]
- refs: AC-2604, AC-2605
- depende: -
- escreve: pecas/scripts/frentes/comunicados.sh, pecas/scripts/frentes/frentes.test.sh, pecas/scripts/frentes/prompts.sh, pecas/scripts/frentes/prompts.test.sh, tests/frentes-cenario.test.sh
- possui: -
- le: -
- contexto: a D1 e a D11; pecas/scripts/frentes/comunicados.sh (o bloco `comunicados`, que já aceita um plano aberto de um dev com `contar_abertas`, e o bloco `comunicar`, que chama `sessao_ler || {` e recusa com "sem frente gravada"); pecas/scripts/frentes/frentes.test.sh (os casos `comunicar-um-dev`, `comunicar-sem-frente` e `comunicados-um-dev`: o molde); pecas/scripts/frentes/prompts.sh (as frases "Escreva só no que suas tarefas listam em `escreve`" e "Conflito em arquivo que não é seu: pare e pergunte" trocam pela regra no imperativo) e prompts.test.sh (o molde esperado); tests/frentes-cenario.test.sh (o cenário `execucao-livre`)
- prova: ANTES, `frentes.sh comunicar todas "x"` num plano aberto com `devs: 1` e sem registro sai 1 com "sem frente gravada", e o prompt da frente manda escrever só no `escreve`; DEPOIS, grava a entrada sob `## Comunicados` e sai 0 com o id; com `devs: 2`, dois planos abertos ou nenhum, sai 1 e nada é gravado; o prompt traz a regra da D1 no imperativo; o cenário `execucao-livre` prova a trava, o commit e a `faixa` com arquivo que ninguém previu
- verifica: sh pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/prompts.test.sh && sh tests/frentes-cenario.test.sh
- executor: pleno
- decidir: código não lido: `contar_abertas`, `sessao_ler` e `ler_casos`, para a frente implícita reaproveitar a contagem de planos abertos sem abrir um segundo caminho que invente frente

### T-2603 — O `atualizar` avisa da `etapa` velha [concluida]
- refs: AC-2606
- depende: T-2600, T-2601
- motivo_depende: a entrada procura uma frase da `etapa` da 1.6.2 que a `etapa` nova da T-2601 já não traz; o `maquina.json` e o `docs/DOCUMENTACAO.md` são também da T-2600
- escreve: ATUALIZAR.md, atualizar.py, docs/DOCUMENTACAO.md, instalador/pendencias.py, maquina.json, tests/atualizar-etapa-antiga.test.py, tests/instalar-pendencias.test.py
- justificativa_pleno: o código do rótulo, a entrada do `maquina.json`, o Passo 4 e os dois testes contam a mesma mudança, e cada arquivo tem a sua frase: não há repetição a descer ao mecanico
- possui: -
- le: -
- contexto: a D10; instalador/pendencias.py (a função `lacunas_aposentadas`, que lê a chave do manifesto); atualizar.py (onde o rótulo "servidor" é fixo, na chamada de `lacunas_aposentadas`); maquina.json (a chave `lacunas_aposentadas`, com a entrada do servidor como molde, e `instancias`); ATUALIZAR.md (o Passo 4); tests/instalar-pendencias.test.py (confere que a chave tem uma entrada só, a do servidor, e a frase dela: muda para duas); tests/atualizar-instancias.test.py (o molde); `git show v1.6.2:pecas/claude/agents/etapa.md` traz a frase velha
- prova: ANTES, o `atualizar` de um projeto da 1.6.2 não diz nada da `etapa`, e o rótulo é sempre "servidor"; DEPOIS, a entrada nova (arquivos `.claude/agents/etapa.md` e `.opencode/agents/etapa.md`, a frase velha, um `rotulo`) dá o passo para a `etapa` da 1.6.2 e não para a nova, a entrada do servidor segue com o rótulo "servidor", e o Passo 4 do `ATUALIZAR.md` diz o que trocar no `etapa`, no `pleno`, no `mecanico`, no `feature.md` e no `erros-de-montagem.md`
- verifica: python3 tests/atualizar-etapa-antiga.test.py && python3 tests/instalar-pendencias.test.py && python3 tests/atualizar-instancias.test.py && python3 tests/manifesto.test.py
- executor: pleno
- decidir: pergunta: o rótulo de cada entrada vem de um campo `rotulo` obrigatório | de um campo `rotulo` com padrão "servidor" para a entrada que não o traz

### T-2606 — O `assumir` gera o prompt na hora e não recusa mais por cópia velha [concluida]
- refs: AC-2607
- depende: T-2600, T-2601, T-2602, T-2603
- motivo_depende: a SKILL e o `skill-spec.test.py` são também da T-2601, o `prompts.sh`, o `prompts.test.sh` e o `frentes.test.sh` são da T-2602, e o `docs/DOCUMENTACAO.md` é da T-2600 e da T-2603 (duas tarefas na mesma etapa não escrevem o mesmo arquivo)
- escreve: docs/DOCUMENTACAO.md, pecas/scripts/frentes/assumir.sh, pecas/scripts/frentes/assumir.test.sh, pecas/scripts/frentes/frentes.test.sh, pecas/scripts/frentes/pode-sair.sh, pecas/scripts/frentes/prompts.sh, pecas/scripts/frentes/prompts.test.sh, pecas/scripts/frentes/uso.sh, pecas/spec/SKILL.md, tests/guarda/casos/inofensivos.txt, tests/skill-spec.test.py
- justificativa_pleno: tirar o hash, o `--so-prompts` e a conferência mexe no `assumir`, no `pode-sair`, no `prompts`, no `uso`, na SKILL e nos testes que congelavam a recusa, e o envio simultâneo é uma decisão no mesmo `assumir`: não há repetição a descer ao mecanico
- possui: -
- le: -
- contexto: a D13; pecas/scripts/frentes/assumir.sh (o worktree temporário, a conferência do hash e o envio com a nova tentativa em `[rejected]`); pecas/scripts/frentes/pode-sair.sh e prompts.sh (o `--hash`, o `--so-prompts` e a leitura de `Prompts conferidos:`); pecas/scripts/frentes/assumir.test.sh (os casos que congelavam a recusa); pecas/spec/SKILL.md e tests/skill-spec.test.py (os textos da linha); docs/DOCUMENTACAO.md; tests/guarda/casos/inofensivos.txt (o caso que citava o `--hash`)
- prova: ANTES, o `assumir` e o `pode-sair` recusam com prompt salvo velho, faltando ou sem a linha `Prompts conferidos:`, e dois `assumir` ao mesmo tempo podem sair 1 com "o envio falhou"; DEPOIS, o `assumir` entrega o prompt gerado do plano em origin e não recusa por isso, o `pode-sair` também não, o envio recusado na trava da ref (`cannot lock ref`) tenta de novo, `prompts --hash`, `--so-prompts` e a linha `Prompts conferidos:` não existem no código nem nos textos, e o plano antigo com a linha segue válido
- verifica: sh pecas/scripts/frentes/assumir.test.sh && sh pecas/scripts/frentes/prompts.test.sh && sh pecas/scripts/frentes/frentes.test.sh && python3 tests/skill-spec.test.py && python3 tests/guarda-casos.test.py
- executor: pleno
- decidir: pergunta: o commit do `assumir` leva o plano e o README sem os prompts regerados | leva também os prompts regerados (os dois devs que assumem juntos escreveriam os mesmos dois arquivos)

### T-2604 — A prova real com dois devs, nos dois runtimes [concluida]
- refs: AC-2608
- depende: T-2600, T-2601, T-2602, T-2603, T-2606
- motivo_depende: a execução real usa o kit inteiro, instalado pelo pacote: o validador, as peças, o `comunicar`, a atualização e o `assumir` sem hash
- escreve: manutencao/avaliacao/avaliar.py, manutencao/avaliacao/avaliar.test.py, manutencao/avaliacao/duas-frentes/casos/divisao-errada/caso.json, manutencao/avaliacao/duas-frentes/casos/divisao-errada/conferir.sh, manutencao/avaliacao/duas-frentes/casos/divisao-errada/preparar.sh, manutencao/avaliacao/duas-frentes/casos/divisao-errada/solucao.sh, manutencao/avaliacao/duas-frentes/casos/divisao-errada/tarefa.md, manutencao/avaliacao/duas-frentes/casos/esquece-o-teste/caso.json, manutencao/avaliacao/duas-frentes/casos/esquece-o-teste/conferir.sh, manutencao/avaliacao/duas-frentes/casos/esquece-o-teste/solucao.sh, manutencao/avaliacao/duas-frentes/casos/esquece-o-teste/tarefa-beto.md, manutencao/avaliacao/duas-frentes/casos/esquece-o-teste/tarefa.md, manutencao/avaliacao/duas-frentes/montar.sh, manutencao/avaliacao/duas-frentes/suite.json
- justificativa_pleno: a suíte tem o formato do harness (montar, tarefa, juiz, referência e orçamento por caso, em dois casos), as duas sessões em paralelo mexem no `executar`, e o `rodar` com a saída nova mexe nos casos do `avaliar.test.py` que esperam saída 0: são catorze arquivos de um desenho só
- possui: -
- le: -
- contexto: a D12 e a D14; manutencao/avaliacao/avaliar.py (o uso no começo, `conferir` e `rodar`; o `cmd_rodar` termina em `return 0`, e o veredito de cada caso; o `caso.json` aceita `sessoes`, cada uma com o prompt do arquivo dela, numa thread, na pasta do projeto com um sufixo; o custo e os turnos somam); manutencao/avaliacao/avaliar.test.py (os casos que esperam saída 0 e passam a esperar 1; o runtime falso grava o intervalo de cada sessão e o teste prova que os dois se cruzam); manutencao/avaliacao/sintetico/montar.sh e casos/plano-lista-desejos (o molde de suíte); tests/portas.test.sh (o `npm pack` do HEAD e o `npm exec --offline` do tarball, com o HOME isolado); a simulação sem agente (origem e dois clones, hooks reais) é o roteiro do `montar.sh`
- prova: ANTES, não há execução real das duas frentes e o `rodar` sai 0 mesmo com tudo falhando; DEPOIS, o `rodar` sai 1 se algum veredito não for `passa`; o `montar.sh` instala o kit pelo tarball local num projeto com origem e dois clones e põe um plano de 2 frentes com frente 0 e um teste esquecido de propósito; as duas sessões do `esquece-o-teste` rodam ao mesmo tempo, uma por dev, cada uma no seu clone, e as duas frentes chegam ao `desenv`, um commit por tarefa, sem conflito e com a suíte verde; o `divisao-errada` reprova no validador antes de começar; o `conferir` reprova o estado inicial e aprova a referência sem gasto; o `avaliar.test.py` prova a suíte com um agente falso que acerta e um que erra, nos dois runtimes. A prova paga (4 execuções, até 900 s e US$ 3 por sessão no `esquece-o-teste`, 600 s e US$ 1 no `divisao-errada`, teto de US$ 14 no Claude Code) roda depois da aprovação
- verifica: python3 manutencao/avaliacao/avaliar.py conferir manutencao/avaliacao/duas-frentes && python3 manutencao/avaliacao/avaliar.test.py
- executor: pleno
- decidir: portabilidade: o `montar.sh` instalar o pacote local sem rede, com os modelos do OpenCode das variáveis `AVAL_OC_*`, e o juiz achar os commits por tarefa igual nos dois runtimes

### T-2605 — O rascunho do CHANGELOG da 1.7.0 [concluida]
- refs: AC-2609
- depende: T-2600, T-2601, T-2602, T-2603, T-2606
- motivo_depende: o rascunho conta o que as outras tarefas entregaram
- escreve: docs/plans/211226-montagem-de-plano/changelog-1.7.0.md
- possui: -
- le: -
- contexto: docs/plans/201226-instalador-sem-duvida/changelog-1.7.0.md (o formato: o título `## v1.7.0`, o aviso de rascunho e uma entrada por mudança, com **Mudança de comportamento** quando há); as ACs deste plano
- prova: ANTES, a regra nova não tem entrada; DEPOIS, o rascunho traz uma entrada por mudança (a execução livre dentro da frente, a regra de uso entre frentes, o aviso que saiu, o `comunicar` do dev só, o aviso do `atualizar`, o `assumir` que gera o prompt na hora e a prova real com as duas sessões ao mesmo tempo), com a **Mudança de comportamento** do aviso `escreve-sem-o-teste` que sai e do que reprova entre frentes, o que muda para um plano de 2 devs em andamento, e o `CHANGELOG.md` real fica como está
- verifica: test -s docs/plans/211226-montagem-de-plano/changelog-1.7.0.md && git diff --quiet HEAD -- CHANGELOG.md
- executor: mecanico
```

## Rollback

- Reverter os commits da fase na ordem inversa. Cada tarefa tem o seu commit e se reverte sozinha. Reverter a T-2600 devolve o aviso e tira a FALHA entre frentes; a T-2601, as frases de antes (a árvore suja volta a bloquear); a T-2603, o silêncio sobre a `etapa` velha; a T-2606, a conferência do prompt por hash.
- Nenhum código fica morto: o aviso `escreve-sem-o-teste` sai com as fixtures e os casos dele (T-2600), a frase "fora de `escreve`, o worker não edita" sai dos textos e dos testes (T-2601), e o hash dos prompts sai com tudo o que o lia (T-2606).

## Fecho

No fim da fase:

1. `sh testar.sh` verde como portão.
2. `sh pecas/scripts/verificar-plano.sh docs/plans/211226-montagem-de-plano.md` sem FALHA com o validador novo.
3. A prova paga da T-2604, depois da aprovação, colada na `## Execução`, com a linha de cada runtime. Se não passar, a mudança não entra na 1.7.0.
4. `python3 pecas/claude/medir-consumo.py` no fim, colado na `## Execução`.

### Conferido

- O ensaio da fase inteira num clone descartável: etapa 1 com 141 harnesses verdes e seis tarefas com 142 verdes em 308 s; `frentes-cenario.test.sh` com 155 ok; `avaliar.test.py` com 49; o `conferir` da suíte `duas-frentes` sem problema.
- As 4 variantes de 2 devs com os hooks reais e os 24 casos da regra, em JS/TS, Python, PHP e Go.
- O validador do projeto e o do ensaio leem este plano sem FALHA.
- `sh testar.sh` com as sete tarefas (142 harnesses verdes em 389 s) e no commit da T-2606 (142 em 413 s), no ensaio, e no código final, no `desenv` (`## Execução`).
- A prova paga da T-2604, nos dois runtimes (`## Execução`).
- O cherry-pick dos commits de código no ramo da 1.7.0 é passo do lançamento, do dono, depois que este plano fecha: está na linha `pode sair`, e não prende o fecho.

### NÃO CONFERIDO

| Item | Destino | Prova que fecha |
|---|---|---|
| O casamento da regra roda no `awk` do macOS e o kit roda no Python 3.8, como no CI (a máquina de prova só tem o `mawk` e o Python mais novo) | dono | o CI das três células verde, conferido por `sh pecas/scripts/frentes.sh ci --fechar` depois do push |

## Comunicados

Nenhum caso até agora.

## Execução

- Linha de base (22/12/2026, no edb6aa9, antes da primeira tarefa): `sh testar.sh` deu `testar: 141 harnesses verdes em 647s`, saída 0, com outro portão na mesma máquina em parte da rodada.
- As sete tarefas (22/12/2026) vieram do ensaio aprovado, por cherry-pick, um commit por tarefa: T-2600 (70cfd43), T-2601 (2c50070), T-2602 (887f8a1), T-2603 (8a7e87e), T-2606 (2269e85), T-2604 (cfc9994) e T-2605 (563940f). O clone do ensaio se perdeu quando o contêiner reiniciou, às 23:47 de 21/12/2026, e foi refeito a partir dos registros dos executores: os 16 commits refeitos têm o mesmo hash dos originais.
- Correções depois da aprovação, pelos achados da `## Conferência`: 72082a8, 01946a0 e 8a47c5d na T-2600, 2a753ef na T-2606. Portão no 72082a8: `testar: 142 harnesses verdes em 602s`, saída 0.
- Portão no 8a47c5d: `testar: 142 harnesses verdes em 374s`, saída 0. O shellcheck do CI (0.11.0) não dá aviso novo.
- A regra da T-2600 rodou em quatro `awk` (o `mawk` daqui, o `original-awk`, que é o do macOS, o `busybox` e o `gawk`), com os 68 casos iguais. Mutação: 59 condições trocadas, uma por vez, e cada troca derruba pelo menos um caso.
- Prova paga (T-2604, 22/12/2026, Claude Code 2.1.322 com o Sonnet e OpenCode 1.19.5; kit instalado pelo pacote; as duas sessões do `esquece-o-teste` ao mesmo tempo, cada uma no seu clone):
  - 1ª rodada (8a47c5d): as 4 execuções falharam, US$ 0,37. Nos dois runtimes os agentes fizeram o certo: recusaram a divisão errada sem tocar no projeto; no outro caso, integraram as duas frentes sem conflito e ajustaram só a afirmação que o AC mudou no teste esquecido. Três desencontros eram do próprio teste (fb6a69a): a tarefa pedia uma linha da recusa e o juiz procurava outra; o juiz reprovava pelo log da trava; e cobrava o preço em centavos crus. Um era do kit (8fbfdab): o prompt da frente não dizia que a marca `[concluida]` e o registro vão no commit da tarefa, e uma sessão fez dois commits.
  - 2ª rodada (fb6a69a, com as correções): as 4 execuções passaram, US$ 0,34. Claude Code: `divisao-errada` em 9 s e `esquece-o-teste` em 41 s; OpenCode: 26 s e 155 s.
  - 3ª rodada (fb6a69a, igual à 2ª, para medir a variação): as 4 passaram, US$ 0,34. Claude Code: 8 s e 34 s; OpenCode: 15 s e 173 s.
  - 4ª rodada (9d2978b, repetida porque o `assumir.sh` mudou): 3 de 4, US$ 0,36. No Claude Code, a T-003 do `esquece-o-teste` saiu em dois commits. A causa não era o agente, e sim dois desencontros: a suíte punha o `.claude/` no git do projeto, e o log da trava ia no `git add -A` (60424a5); e o pre-commit, ao recusá-lo, ensinava um comando que a própria trava barra (7b00c3f). Na 1ª rodada, a sessão tinha feito o juiz ignorar esse log, o que escondeu a causa; a exceção saiu.
  - 5ª rodada (60424a5, com as duas correções e duas repetições de cada caso): 8 de 8, US$ 0,65. Claude Code: `divisao-errada` em 9 s e `esquece-o-teste` em 36 e 39 s; OpenCode: 18 e 26 s, 142 e 168 s. Um commit por tarefa, árvore limpa e nenhuma recusa do pre-commit.
  - Total das cinco rodadas: US$ 2,06, dentro do teto de US$ 14.
- Item 4 do Fecho, `medir-consumo` (Claude Code, histórico inteiro, 22/12/2026): 24.581 chamadas, US$ 1.434,31, parcial, porque o medidor não tem o preço do Opus 5.6 nem do Sonnet 5.6. Contexto por chamada: média 113k, mediana 80k. LOTE com 1 ferramenta: 80,4% (meta < 60%, violada). DELEGACAO: 75,3% (meta 50%).
- Portão no fb6a69a, o código do primeiro envio: `testar: 142 harnesses verdes em 310s`, saída 0.
- CI no 01d0a3d (rodada 50970108915): as três células reprovaram pela mesma causa, com 140 harnesses verdes e dois vermelhos, o `assumir.test.sh` e o `instalacao.test.sh`, que roda a cópia instalada do primeiro. O git 2.56.1 do CI mudou o motivo entre parênteses da recusa na trava da ref, de `(failed to update ref)` para `(incorrect old value provided)` e `(reference already exists)`, e o `assumir` só conhecia o do git 2.43 daqui. Corrigido em 9d2978b: a chave é `cannot lock ref`, que as duas versões e o GitHub escrevem, e uma tabela no teste prende as quatro formas. Mutação: cinco defeitos plantados, cinco pegos. Portão no 9d2978b: `testar: 142 harnesses verdes em 309s`, saída 0.
- Portão no código final (60424a5): `testar: 142 harnesses verdes em 309s`, saída 0.

## Conferência

Os desenhos anteriores foram abandonados: a execução editava o plano, e isso travava as frentes.

Painel: 2 juízes · coerência e execução (T-2600, T-2601, T-2602, T-2603, T-2606, T-2604) · trava e segurança (T-2600)
coerência e execução · opus · 4 BLOQUEIA, 2 CORRIGE
Aceitos:
- (BLOQUEIA) as 5 fixtures que a T-2600 apaga são peças instaladas: `maquina.json`, a documentação e o site entram no `escreve` dela, e a T-2603 passa a depender da T-2600.
- (BLOQUEIA) a regra de uso só vale enquanto toda tarefa das frentes 1 em diante está `pendente`: plano em execução com import antigo não reprova.
- (BLOQUEIA) sai a regra "última pasta e o nome", que reprovava a divisão certa por módulo; linha de comentário é pulada; os limites passam a ser declarados.
- (BLOQUEIA) o prompt da frente trazia "escreva só no que suas tarefas listam" e "pare e pergunte": passa a trazer a regra, e o prompt sai de "Fora de escopo".
- (CORRIGE) um caso em `juiz-regra.test.py` exige a frase da regra nas cinco peças; a árvore suja segue com `--autostash` e "salvo o nomeado em `RESTA`".
- (CORRIGE) a T-2604 diz como rodam as duas sessões (ao mesmo tempo, cada uma no seu clone), traz a frente 0 já integrada na base e mede o código de saída do `git`.
Fechado pela bateria do juiz, que virou teste, e pelo portão no ensaio.
Origem da T-2606: decisão da sessão, ao ver que o molde novo do prompt travaria os planos em andamento.

### Depois da execução (22/12/2026)

Painel: 2 juízes · coerência e execução (T-2600, T-2601, T-2602, T-2603, T-2606, T-2604) · trava e segurança (T-2600)
A coerência julgou só a T-2606, que entrou depois da primeira rodada; as outras já tinham passado por ela.
trava e segurança (T-2600) · opus · 0 BLOQUEIA, 6 CORRIGE, 0 NOTA
coerência e execução (T-2606) · opus · 0 BLOQUEIA, 1 CORRIGE, 3 NOTA
Acima do painel: trava e segurança, porque a correção reescreveu o casamento da regra depois do juiz
trava e segurança (a regra reescrita) · sonnet · 0 BLOQUEIA, 1 CORRIGE, 2 NOTA
Aceitos:
- (CORRIGE, três reprovações falsas) o `./api/client` do próprio módulo casava com o `api/client.ts` da outra frente, o `./user.service` casava com `user.ts`, e o comentário no fim da linha contava. Causa: o texto entre aspas era lido como nome de módulo, em pedaços. Agora é caminho, resolvido e comparado inteiro.
- (CORRIGE, usos que passavam calados) o `#include` do C, o `./` no `escreve` e o `__DIR__` do PHP entram na regra; o nome na linha de baixo fica entre os limites ditos. A sessão somou o `from ..x` do Python, que faltava.
- (CORRIGE) o `assumir` dizia que a integração "mudou nas três tentativas" também com a trava da ref presa ou sem permissão: agora separa os casos e mostra a mensagem do git.
- (CORRIGE) o comentário de Lua (`--`) e o de HTML (`<!--`) contavam como import.
- (NOTA) a rota `app.use('/pedidos', ...)` casava com `pedidos.js`; o bloco `/* */` antes do import escondia o import; o cabeçalho do `prompts.sh` citava o hash que saiu; a lista de recusas do `assumir` não dizia a orientação faltando.
Rebatidos:
- (CORRIGE) rodar a regra também no `--registro`, para o plano reprovado sair do `--donos`: numa cópia, bastou a frente 2 digitar o import, sem commit, para o plano sumir da lista e a trava soltar os arquivos da frente 1. A regra fica fora de propósito; a documentação diz, e um teste prende.
- (NOTA) as linhas do `inofensivos.txt` que citam casos que saíram: são exemplos de comando que a guarda deixa passar, e o caso citado não precisa existir.
Achado da sessão, antes dos juízes: a pasta sem a barra no `escreve` fazia o `mawk` morrer com "read error" num plano válido (72082a8).
Ao dono: nada. O `juiz.md` pede rodada de fechamento só com `BLOQUEIA`.
