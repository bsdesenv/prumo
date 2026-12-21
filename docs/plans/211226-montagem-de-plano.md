# A montagem do plano sem parada: o teste afetado reprova antes da execução, o texto se mede desde o começo

> 21/12/2026 · kit `prumo` · arquivo vivo · status: proposto · devs: 1 ·
> Nasce do pedido do dono em 21/12/2026: "Isso parece um erro de construção de plano. O Prumo não pode cometer esse erro ao montar planos onde ele foi instalado. Imagina três devs trabalhando cada um na sua estação de trabalho e enfrentando esses problemas." A fase do plano `201226-instalador-sem-duvida` parou por erro de montagem: o `## Comunicados` dela tem 9 entradas `MONTAGEM` (`grep -c 'MONTAGEM' docs/plans/201226-instalador-sem-duvida.md`, que dá 9). Este plano sai na 1.7.0, junto com o dele.
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado; a contagem de harnesses vai na seção Execução.

pode sair: não — proposto; nenhuma tarefa começou. Quando fechar, sai na 1.7.0 pelo cherry-pick dos commits de código, depois dos do plano `201226-instalador-sem-duvida`, e o commit de versão é do dono.

## Contexto

O kit tem uma regra que devia ter evitado as paradas, o aviso `escreve-sem-o-teste` do `verificar-plano.sh`. Ela só avisa, e o autor do plano a calava com uma nota geral. A fase do instalador mostrou o custo: o mesmo erro de montagem parou a execução várias vezes, e cada parada virou uma emenda do plano. O que a conferência desta sessão achou, na fonte:

- **O aviso é dispensável, e só olha a tarefa aberta.** O `confere_escreve_sem_teste` (`pecas/scripts/verificar-plano.sh`) guarda o resultado em `avisos`, só roda com o plano verde (`if (nerros == 0) confere_escreve_sem_teste()`) e só conta como coberto o teste que uma tarefa não concluída escreve: concluída a tarefa que o escrevia, o teste volta a aparecer descoberto (o `tests/instalar-passos.test.py`, da T-2503, cita o `instalar.py` num comentário e reapareceu na T-2506, com a T-2503 já concluída). O plano `201226` o dispensou por uma nota nas Notas técnicas ("Os avisos `escreve-sem-o-teste` do validador ... o juiz de coerência confere os que restam"), e três tarefas pararam (T-2513, T-2506 e T-2521).
- **O aviso só acha o caminho inteiro.** O teste que importa o módulo sem dizer o nome do arquivo (`from instalador import ajuda`, `use App\Models\User`) não aparece, nem o `ajuda.test.js` que faz `require('./ajuda')`. E o teste ou o arquivo que traz a frase que a tarefa muda só aparece se também citar o arquivo do `escreve`.
- **Dividir em código e testes empurra o teste para a etapa seguinte.** O validador calcula a etapa pelo `depende` (`etapa[i] = maior etapa das dependências + 1`). A tarefa de testes depende da de código, então cai uma etapa depois, e o portão da etapa do código precisa do teste. Foi o caso da T-2522 (etapa 5) contra a T-2506 e a T-2521 (etapa 4). Esse teste, o `tests/instalar-saida.test.py`, não cita o `fim.py`: só congela a frase que a T-2521 troca (`git show 9edd9e4:tests/instalar-saida.test.py | grep -c 'tela/fim\|tela.fim\|import fim\|fim\.py'` dá 0), e por isso quem o acha é a busca do texto antigo. A saída é uma regra só: o teste que quebra com a tarefa fica no `escreve` dela, e a tarefa de outra etapa não o cobre.
- **Quem mede o texto vem no fim.** O portão de linguagem da T-2508 rodou na etapa 7 e achou, em tarefa já concluída, uma frase de 26 palavras que o próprio plano fixava (a D10) e o termo "docblock" solto na descrição de um opcional do `maquina.json`, sem tarefa dona. A frase que o plano fixa palavra por palavra nunca passou pela medida na validação, e o texto que as tarefas escrevem só foi medido no fim.
- **O `comunicar` recusa o plano de um dev só.** `frentes.sh comunicar` sai 1 com "sem frente gravada" quando não há registro de frente (`comunicados.sh`, bloco `sessao_ler || {`), e num plano com `devs: 1` o registro é só a frente que o plano já é. O `comunicados` (leitura) já aceita esse caso. A fase de `201226` registrou os casos à mão.
- **A conferência de antemão dependeu de alguém lembrar.** A Emenda 3 (E11) procurou, para cada tarefa aberta, os testes que importam ou citam o `escreve` e os que citam o texto que ela muda, e achou o `tests/instalar-saida.test.py` antes de ele parar a fase. Isso é validação, e vale ser do validador.
- **Duas tarefas do `pleno` pararam no teto de 60 respostas** (a T-2508 e a T-2511, segundo a sessão). A T-2508 tem 9 ACs em `refs` e a T-2511 tem 6 caminhos no `escreve` (contados em `docs/plans/201226-instalador-sem-duvida.md`); nenhuma das 12 outras tarefas do `pleno` do plano passa de 7 ACs nem de 5 caminhos.
- **O plano fechou com FALHA.** Com as 24 tarefas concluídas, o `NÃO CONFERIDO` aberto deixa o `verificar-plano.sh` com FALHA, porque nenhuma tarefa é dona da conferência: os destinos da tabela são ACs e passos do Fecho, e nenhum AC é o de uma tarefa que a prove.
- **O custo para o autor.** Um motivo por par de tarefa e teste não se escreve: com a regra desta fase sobre a árvore e o grafo da 201226 no commit em que ela foi aprovada, são 281 pares de tarefa e teste, em 9 tarefas, e 102 testes distintos (a simulação e o método estão nas Notas técnicas). A tabela tem de aceitar várias tarefas e vários testes por linha, e o validador tem de entregar as linhas prontas.

## Fora de escopo

- **Rodar os testes na validação.** O validador "não executa nada do plano". O que a E11 fez num clone do HEAD (aplicar a mudança e rodar os testes) continua sendo prova da etapa; o que dá para achar sem rodar entra aqui.
- **O teste que chama o arquivo por variável ou por outro script** (`$SCRIPTS/verificar-plano.sh`, ou um teste que roda o `frentes.sh` e não cita o `comunicados.sh`), e o arquivo de nome `index` ou `__init__`, que não diz o módulo. A regra não os acha, e o `verifica` da tarefa e o portão da etapa seguem cobrindo.
- **Rodar tarefa dependente na mesma etapa, em sequência.** Resolveria a divisão em código e testes, mas muda o modo de a peça `etapa` rodar os workers nos dois runtimes. A D2 fecha o caso de outro jeito: o teste que quebra com a tarefa fica na tarefa.
- **Unificar a medida do `tests/instalar-auditoria/medir.py` com a nova.** O Python mede telas por pty; a nova mede frases do plano em awk. A T-2603 prova as duas iguais num conjunto de casos, e o `medir.py` fica como está (reabri-lo reabre o portão da 201226).
- **Achar o texto que a tarefa muda sem o autor listá-lo.** O validador não adivinha: o autor lista o texto antigo em `## Textos que mudam` (os casos 2, 3 e 5 do `## Comunicados` da 201226 entram assim, com o termo na lista), e o `feature.md` ensina a listar. O termo que a tarefa não troca e que já estava num arquivo sem dono (o "docblock" do caso 9) só aparece na medida da tarefa de texto (D3), e não na validação.
- **O erro de sentido** (o desenho que diverge da decisão, caso 4): é a classe `contrato-diverge-do-ac`, do juiz.
- **O consumo da execução.** A sessão mediu 81% das respostas com uma ferramenta só (meta abaixo de 60%), 35,8% de retrabalho e 52% do contexto em saída de Bash. O `python3 pecas/claude/medir-consumo.py` sem recorte dá hoje 80,8% (linha `LOTE`) e 52,0% (`resultado:Bash`) no histórico inteiro, e o 35,8% não foi reproduzido aqui. A parte que vem da montagem é o retrabalho das 4 emendas e dos 9 casos, que este plano ataca; as respostas de uma ferramenta só e a saída de Bash são comportamento dos executores, e vão a outro plano. O Fecho mede o efeito na próxima fase.
- **O `ATUALIZAR.md` e o `docs/DOCUMENTACAO.md`.** O primeiro é citado por 16 testes, o segundo foi tocado pela guarda depois do 86a1eac. A mensagem nova do validador traz o conserto, e o rascunho do CHANGELOG (T-2608) diz a mudança de comportamento.
- **O `CHANGELOG.md` real, a versão, a tag e a publicação:** do dono.
- **Os hooks `aviso-plano` e `trava-aprovacao` e o plugin do OpenCode:** não mudam. Eles só chamam o validador, e o validador é o mesmo script nos dois runtimes.

## Decisões

Tomadas pela sessão em 21/12/2026 (delegadas, de baixo risco), com o `## Comunicados` da 201226 como fonte e a prova nos casos reais:

- **D1. O teste afetado reprova o plano, e só um motivo escrito dispensa.** O `escreve-sem-o-teste` deixa de ser aviso e vira FALHA (a D8 diz quando), na classe de mesmo nome. **Teste** é todo arquivo versionado (`git ls-files`) cujo nome traz uma marca de teste (`.test.`, `.spec.`, `_test.`, `_spec.`, o prefixo `test_` ou o sufixo `Test`) ou que mora numa pasta `test`, `tests` ou `__tests__`, menos os de dado (`.txt`, `.md`, `.json`, `.yml`, `.yaml`, `.csv`, `.xml`); a regra vale igual em toda stack, e o plano não soma pasta nem marca. **Afetado** é o teste que cita o arquivo do `escreve` de uma de três formas: o caminho inteiro (como hoje) ou o mesmo caminho sem a extensão, com `/`, `.` ou `\` como separador; a pasta e o nome sem extensão na mesma linha de uma palavra de importação (`import`, `from`, `require`, `use`, `using`, `include`, `load`, `source`), sem diferença de caixa na pasta (`use App\Models\User` acha `app/Models/User.php`); ou o nome do teste, tirada a marca de teste, igual ao nome do arquivo (`ajuda.test.js`, `test_ajuda.py`, `AjudaTest.php` e `soma_test.go` para `ajuda.js`, `ajuda.py`, `Ajuda.php` e `soma.go`), o que cobre o `require('./ajuda')` e o teste Go do mesmo pacote. **Limite declarado:** arquivo de nome `index` ou `__init__` não casa pelo nome, e o teste que monta o caminho por variável não é achado. O contrato é a fixture de cinco ecossistemas (Python, JavaScript, PHP, Go e shell); o desenho do casamento é do executor. **Cobertura, uma regra só:** cada teste afetado por uma tarefa está no `escreve` dela, ou numa linha da seção `## Testes fora do escreve`, com o motivo. O `escreve` de outra tarefa nunca cobre, em nenhuma etapa, concluída ou não (a D2). A linha da tabela não depende do estado da tarefa, então concluir uma tarefa não muda o resultado da validação. **A tabela pesa pouco para o autor:** a FALHA lista todos os testes descobertos de uma vez, em linhas prontas para colar (`| <tarefas> | <testes> | <motivo> |`); uma linha aceita várias tarefas e vários testes, todos pelo nome, com um motivo só de pelo menos 5 palavras, e o motivo tem de valer para todos os testes da linha: o teste a que ele não serve vai em linha à parte (a FALHA e o `feature.md` pedem isso). Curinga (`*`, `?`) e "todos os testes" não valem, e a linha que nomeia teste que a regra não acha sai AVISO (motivo velho). **Nota geral não dispensa:** texto fora dessa tabela não cobre nada. O juiz de coerência confere se o motivo é verdadeiro.
- **D2. O teste que quebra com a tarefa fica na tarefa.** Nenhuma outra tarefa cobre o teste, em nenhuma etapa, e a regra vale para o teste afetado pelo caminho (D1) e pelo texto que a tarefa muda (D3). Não há classe própria: o erro é o `escreve-sem-o-teste`. Quando outra tarefa do plano escreve o teste, a FALHA diz qual é e em que etapa, e, se a etapa dela for posterior, diz que o portão desta etapa roda antes dela. A saída que o `feature.md` ensina: o teste que quebra com a tarefa vai no `escreve` dela (com `justificativa_pleno` se passar de 5 caminhos); se não couber, a divisão é por assunto, cada tarefa com o código e os testes dele. A divisão em tarefa de código e tarefa de testes que depende dela só vale para teste novo, que nenhum teste existente cita. **Alternativas descartadas:** (1) a tarefa de testes na mesma etapa, em sequência, porque muda o modo de a peça `etapa` rodar os workers nos dois runtimes; (2) cobrir com o `escreve` de tarefa de etapa igual ou anterior, concluída ou não (a versão anterior deste plano): a simulação deixava passar o caso 0819 (a T-2504 e a T-2502 escrevem dois dos três testes) e o 0855 (a T-2506, já concluída, escrevia o `tests/instalar-saida.test.py`), porque o teste estava no `escreve` de outra tarefa e não no da que o quebra.
- **D3. O texto antigo e o texto novo passam por uma medida só, desde a validação.** (1) A seção `## Textos que mudam` (`| Tarefa | Texto antigo |`) faz o validador procurar o texto, literal, em todo arquivo versionado fora do `escreve` da tarefa, menos `docs/plans/` e o próprio plano: o teste que o congela e o arquivo de código que o carrega (os casos 2, 3 e 5 da 201226: `respostas.py`, `varredura.py`, `escolhas.py` e `remocao.py`). O arquivo achado, de teste ou de código, tem de estar no `escreve` da própria tarefa, ou numa linha de `## Testes fora do escreve` com o motivo (a mesma frase da D1). (2) O `verificar-plano.sh` ganha o comando `--medir-texto`, que lê um texto e confere duas coisas: frase de mais de N palavras e termo de uma lista fora de parênteses e de comando copiável. (3) O plano que mede texto abre a seção `## Medida de texto`, com as linhas `palavras: <N>`, `termos: <arquivo>` e `tarefas: <T-NNN, ...>` (as tarefas que escrevem texto que o dev lê). (4) A seção `## Textos fixados` lista, uma por linha, as frases que o plano fixa palavra por palavra (`- "<frase>"`), e a validação mede cada uma com o `--medir-texto`: a de 26 palavras (a D10 da 201226) reprova e a de 23 passa, na classe nova `texto-fixado-fora-da-medida`. (5) Toda tarefa de `tarefas:` leva o comando no `verifica`, sobre a saída do que ela escreve (`texto-sem-medida`): o termo solto que já estava num arquivo sem dono (o "docblock" da descrição de um opcional do `maquina.json`, no caso 9) aparece na primeira tarefa de texto, e não no portão do fim, e o portão só repete o comando. (6) O arquivo de `termos:` existe no git ou está no `escreve` de uma tarefa de que todas as de `tarefas:` dependem, e isso é o "roda antes" (`medida-de-texto-depois`). A busca do item 1 e as seções dos itens 3 a 6 são opcionais: plano sem elas não muda. Seções, e não campos do bloco `plano`, porque o validador de hoje reprova campo de bloco que não conhece, e este plano tem de passar nele.
- **D4. O `comunicar` aceita o plano de um dev só.** Sem registro de frente, com exatamente um plano aberto e esse plano com `devs: 1`, a frente é o plano, como já é no `comunicados`. Com `devs` 2 ou mais, ou com dois ou mais planos abertos, ou sem plano aberto, a recusa fica ("sem frente gravada"), porque sem certeza da frente nada se escreve.
- **D5. A tarefa grande demais para um worker avisa.** AVISO `tarefa-grande`, só no `pleno` aberto: 8 ACs ou mais em `refs`, ou 6 caminhos ou mais no `escreve` (mesmo com `justificativa_pleno`). Os limites vêm dos dois casos: a T-2508 tem 9 ACs e a T-2511 tem 6 caminhos, e as outras 12 tarefas do `pleno` da 201226 ficam em 7 ACs ou menos e 5 caminhos ou menos. É aviso, e não FALHA, porque a medida tem dois casos e o teto de 60 respostas depende também do que a tarefa faz.
- **D6. Cada conferência tem dono.** A linha da tabela `NÃO CONFERIDO` de plano com tarefa aberta traz, em `Destino`, um `T-NNN` do plano (a tarefa cujo `verifica` ou `prova` fecha o item), um AC que esteja em `refs` de uma tarefa do plano (o `feature.md` já ensina "a tarefa ou o AC") ou a palavra `dono` (o que só o dono confere, como o CI de outro sistema ou ler a tela). Outro destino (AC que nenhuma tarefa entrega, passo do Fecho, vazio) é FALHA `conferencia-sem-tarefa` (a D8 diz quando). O fechamento segue como é: o item aberto no plano com todas as tarefas concluídas reprova, e a linha `dono` é o que o dono fecha.
- **D7. A regra mora onde os dois runtimes a recebem.** O formato das seções e dos campos fica no `pecas/spec/templates/feature.md` (que chega aos projetos como `spec/_fontes/feature.md`, sinal `spec`, nos dois runtimes) e o catálogo no `erros-de-montagem.md`; a SKILL do `spec` (só no Claude Code, `maquina.json`: `sinal: claude`) traz o resumo e aponta para eles. O validador e o `frentes.sh` são o mesmo script nos dois (`sinal: spec`).
- **D8. Troca sem regressão: a seção é a marca.** O modelo do plano traz sempre a seção `## Testes fora do escreve`, com "nenhum" quando não há. Com a seção, a regra é FALHA sempre, e o plano novo e as emendas dele não passam com aviso. Sem a seção, o plano sem tarefa começada recebe FALHA mesmo sem nenhum teste descoberto (a mensagem diz "acrescente a seção `## Testes fora do escreve`, com `nenhum`"), e o plano já começado antes da regra recebe AVISO (a mesma mensagem, com o conserto), porque a execução dele não pode parar no meio por uma regra que ele não conhecia; a emenda que acrescenta a seção liga a FALHA. O mesmo critério vale para `conferencia-sem-tarefa`. A busca do texto antigo e as seções de medida de texto são opcionais: sem a seção, nada muda. `tarefa-grande` é sempre AVISO. O plano concluído não é conferido, e o único plano aberto do kit, este, tem a seção.
- **D9. Sem código morto.** O `confere_escreve_sem_teste` continua uma função só, que dá FALHA ou AVISO pela D8; o que sai é o caminho que só avisava, o `(aviso)` da linha do catálogo e a regra de que só a tarefa aberta cobre. As fixtures `escreve-sem-o-teste*` do `verificar.test.sh` viram casos da FALHA, e as de plano já começado sem a seção ficam como AVISO.
- **D10. A linha da 1.7.0.** Nenhum arquivo existente do `escreve` mudou entre o 86a1eac e o HEAD (`git diff --name-only 86a1eac HEAD -- <arquivo>` sai vazio para cada um dos 9 que existem hoje), então os commits sobem por cherry-pick, sem a pasta `docs/plans/`, depois dos da 201226. Nenhuma tarefa toca `maquina.json` nem o `docs/DOCUMENTACAO.md`.

## Histórias

### US-2600 — O plano só aprova com todo teste afetado coberto

Como `dev que monta um plano`, quero que o validador reprove o plano que deixa um teste afetado sem dono nem motivo, para a fase não parar na execução por um teste que eu podia ter visto.

#### AC-2600 — O teste que cita ou importa o `escreve` reprova até ter dono ou motivo

- **Dado** um plano com a seção `## Testes fora do escreve` e uma tarefa aberta cujo `escreve` tem o arquivo F, e um teste versionado afetado por F (o caminho inteiro ou sem extensão, a importação, ou o mesmo nome do arquivo sem a marca de teste), fora do `escreve` dessa tarefa
- **Quando** o dev roda `sh spec/_fontes/verificar-plano.sh <plano>`
- **Então** sai 1 com uma FALHA por tarefa, na classe `escreve-sem-o-teste`, que lista todos os testes descobertos em linhas prontas para colar na tabela
- **E** o teste no `escreve` da própria tarefa, ou nomeado numa linha de `## Testes fora do escreve`, deixa o plano passar; uma linha aceita várias tarefas e vários testes com um motivo só
- **E** o teste que só outra tarefa do plano escreve, em qualquer etapa, concluída ou não, reprova do mesmo jeito, e a mensagem diz qual é a outra tarefa e em que etapa ela está (e, se for posterior, que o portão desta etapa roda antes dela)
- **E** concluir a primeira tarefa e validar de novo não muda o resultado
- **E** a nota geral no plano ("os avisos são dispensados"), o curinga e "todos os testes" não calam a FALHA, e o motivo com menos de 5 palavras reprova
- **E** a regra acha o teste em Python, JavaScript, PHP, Go e shell, pela marca no nome, pela pasta, pela importação e pelo nome igual ao do arquivo, e não acha arquivo de dado (`.txt`, `.json`)

Verificação:
1. `grep -qF 'cobertura-teste-fora-reprova' pecas/scripts/verificar.test.sh && grep -qF 'cobertura-linhas-prontas' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (a FALHA, com todos os testes e as linhas prontas)
2. `grep -qF 'cobertura-no-escreve-passa' pecas/scripts/verificar.test.sh && grep -qF 'cobertura-linha-com-varios' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (o teste no `escreve` da tarefa e a linha com várias tarefas e testes passam)
3. `grep -qF 'cobertura-mensagem-outra-tarefa' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (o teste que outra tarefa escreve reprova, e a mensagem diz qual e a etapa)
4. `grep -qF 'cobertura-concluir-nao-muda' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (conclui a primeira tarefa e valida de novo, com o mesmo resultado)
5. `grep -qF 'cobertura-nota-geral-nao-dispensa' pecas/scripts/verificar.test.sh && grep -qF 'cobertura-curinga-reprova' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
6. `grep -qF 'cobertura-por-linguagem' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (os cinco ecossistemas, o nome igual e o arquivo de dado)

#### AC-2601 — Os casos reais da fase 201226 reprovam, e cada regra tem o seu mutante

- **Dado** os casos reais do `## Comunicados` da 201226 que a regra do caminho alcança, com o grafo real de cada commit (as tarefas, os `escreve` e as concluídas como concluídas): o `tests/versao.test.py` contra o `atualizar.py` da T-2513 (caso 0740, commit 5b5cf48); e, no commit 61ef077, os três testes contra o `instalar.py` e a ajuda da T-2506 (caso 0819: `tests/instalar.test.py`, que a T-2504 escreve, `tests/instalar-ajuda.test.py`, que a T-2502 escreve, e `tests/modelos-coerencia.test.py`), com o `tests/instalar-passos.test.py`, que a T-2503 concluída escrevia
- **Quando** cada caso roda como fixture, com os trechos reais dos testes
- **Então** todos reprovam, mesmo com o teste no `escreve` de outra tarefa, concluída ou não, e passam com o teste no `escreve` da tarefa que o afeta ou numa linha com o motivo
- **E** o validador com a regra desligada deixa os casos reprovados passarem, e o harness reprova esse mutante

Verificação:
1. `grep -qF 'cobertura-caso-versao' pecas/scripts/verificar.test.sh && grep -qF 'cobertura-caso-instalar' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
2. `grep -qF 'cobertura-caso-instalar-passos' pecas/scripts/verificar.test.sh && grep -qF 'cobertura-caso-instalar-outra-tarefa' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (o teste que outra tarefa escreve, concluída ou não, reprova)
3. `grep -qF 'cobertura-mutante' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`

#### AC-2602 — O texto antigo que um teste ou um arquivo de código carrega reprova

- **Dado** a seção `## Textos que mudam` do plano, com `| Tarefa | Texto antigo |`, e um arquivo versionado fora do `escreve` da tarefa que traz esse texto (busca literal): um teste que o congela (`tests/instalar-saida.test.py` com a linha "(a lista inteira, sem escrever nada: ...)") ou um arquivo de código que o carrega (`varredura.py` com "sobreposto")
- **Quando** o dev roda o validador
- **Então** sai 1 com a FALHA `escreve-sem-o-teste`, que diz o texto e o arquivo, em linha pronta para a tabela
- **E** o arquivo no `escreve` da própria tarefa, ou nomeado em `## Testes fora do escreve`, passa; o texto que nenhum arquivo traz não gera nada
- **E** o arquivo que só outra tarefa escreve reprova do mesmo jeito, e os casos reais reprovam como fixture, com o grafo real: o 0855 no commit 8b11765 (o `tests/instalar-saida.test.py` já está no `escreve` da T-2506 concluída e reprova para a T-2521) e o da T-2522 no commit 9edd9e4 (o teste na T-2522, de etapa posterior à do código, sem citar o `fim.py`)

Verificação:
1. `grep -qF 'texto-antigo-em-teste-reprova' pecas/scripts/verificar.test.sh && grep -qF 'texto-antigo-em-codigo-reprova' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
2. `grep -qF 'texto-antigo-com-motivo-passa' pecas/scripts/verificar.test.sh && grep -qF 'texto-antigo-sem-achado-passa' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
3. `grep -qF 'cobertura-caso-saida-congelada' pecas/scripts/verificar.test.sh && grep -qF 'cobertura-caso-t2522' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`

### US-2601 — O teste que quebra com a tarefa fica na tarefa

Como `dev que divide uma tarefa de mais de 5 caminhos`, quero que o validador me diga onde está o teste que a tarefa quebra e o que fazer, para eu dividir por assunto e não deixar o teste para uma tarefa que roda depois do portão.

#### AC-2603 — A seção é a marca: sem ela, o plano ainda não começado reprova

- **Dado** um plano sem a seção `## Testes fora do escreve`, e nenhum teste descoberto
- **Quando** o dev roda o validador
- **Então** com nenhuma tarefa começada (nem em andamento nem concluída) sai 1 com a FALHA `escreve-sem-o-teste`, que diz "acrescente a seção `## Testes fora do escreve`, com `nenhum`"
- **E** com alguma tarefa começada sai só um AVISO com a mesma mensagem, e o plano passa
- **E** com a seção (mesmo "nenhum") e sem teste descoberto, o plano passa; com a seção e um teste descoberto, reprova sempre

Verificação:
1. `grep -qF 'cobertura-sem-secao-nao-comecado-reprova' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
2. `grep -qF 'cobertura-sem-secao-comecado-avisa' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
3. `grep -qF 'cobertura-com-secao-nenhum-passa' pecas/scripts/verificar.test.sh && grep -qF 'cobertura-com-secao-reprova' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`

### US-2602 — O texto é medido desde o começo

Como `dev que escreve um plano com texto para quem usa o produto`, quero que a frase que o plano fixa e o texto de cada tarefa passem pela mesma medida, para o portão do fim não achar defeito sem dono.

#### AC-2604 — O `--medir-texto` mede frase longa e termo solto

- **Dado** um texto e, opcionalmente, o limite de palavras e o arquivo de termos
- **Quando** o dev roda `sh spec/_fontes/verificar-plano.sh --medir-texto --palavras 25 --termos <arquivo> [<texto>]` (do arquivo ou da entrada padrão)
- **Então** imprime uma linha por frase de mais de 25 palavras e uma por linha com termo da lista fora de parênteses e de comando copiável, e sai 1 se houve alguma
- **E** a frase de 25 palavras e o termo entre parênteses passam, e a de 26 e o termo solto reprovam
- **E** o resultado é o mesmo do `tests/instalar-auditoria/medir.py` num conjunto de casos (a frase de 26 palavras e a de 23 palavras da D10 da 201226, "docblock" solto e entre parênteses, e o comando copiável), no `mawk` e no `awk` do macOS

Verificação:
1. `python3 tests/texto-medida.test.py` (os casos de frase e de termo)
2. `python3 tests/texto-medida.test.py` (o limite de 25 contra 26 e o termo solto contra o entre parênteses)
3. `python3 tests/texto-medida.test.py` (a igualdade com o `medir.py`, caso a caso)

#### AC-2605 — O plano mede a frase fixada e exige a medida na tarefa de texto

- **Dado** um plano com `## Medida de texto` e `## Textos fixados`
- **Quando** o dev roda o validador
- **Então** a frase fixada de 26 palavras e a com termo solto reprovam (`texto-fixado-fora-da-medida`), e a de 23 palavras passa
- **E** a tarefa de `tarefas:` sem o `--medir-texto` no `verifica` reprova (`texto-sem-medida`)
- **E** o arquivo de termos que só uma tarefa posterior cria reprova (`medida-de-texto-depois`), e o plano sem a seção não muda

Verificação:
1. `grep -qF 'texto-fixado-longo-reprova' pecas/scripts/verificar.test.sh && grep -qF 'texto-fixado-termo-solto-reprova' pecas/scripts/verificar.test.sh && grep -qF 'texto-fixado-curto-passa' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
2. `grep -qF 'texto-sem-medida-reprova' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
3. `grep -qF 'texto-termos-depois-reprova' pecas/scripts/verificar.test.sh && grep -qF 'texto-sem-secao-passa' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`

### US-2603 — Um dev só comunica sem registro

Como `dev que trabalha sozinho num plano`, quero gravar um comunicado sem registrar a frente à mão, para o caso de montagem entrar no `## Comunicados` como manda a regra.

#### AC-2606 — O `comunicar` aceita o plano de um dev só

- **Dado** um plano aberto com `devs: 1`, sem registro de frente, e nenhum outro plano aberto
- **Quando** o dev roda `sh spec/_fontes/frentes.sh comunicar todas "<texto>"`
- **Então** a entrada é gravada sob `## Comunicados`, sem subseção, e o comando sai 0 com o id
- **E** com `devs: 2`, ou com dois planos abertos, ou sem plano aberto, sai 1 com "sem frente gravada" e nada é gravado

Verificação:
1. `grep -qF 'comunicar-um-dev-sem-registro' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh`
2. `grep -qF 'comunicar-dois-devs-recusa' pecas/scripts/frentes/frentes.test.sh && grep -qF 'comunicar-dois-planos-recusa' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh`

### US-2604 — A tarefa grande avisa e cada conferência tem dono

Como `dev que monta um plano`, quero ser avisado da tarefa grande demais para um worker e obrigado a dar dono a cada conferência, para a fase não parar no teto nem terminar com item solto.

#### AC-2607 — A tarefa do `pleno` com 8 ACs ou 6 caminhos avisa

- **Dado** uma tarefa aberta do `pleno` com 8 ACs ou mais em `refs`, ou com 6 caminhos ou mais no `escreve` (mesmo com `justificativa_pleno`)
- **Quando** o dev roda o validador
- **Então** sai uma linha `AVISO` na classe `tarefa-grande`, com a tarefa, a contagem e a saída (dividir ou confirmar que cabe)
- **E** a tarefa com 7 ACs e 5 caminhos, e a do `mecanico`, não avisam
- **E** o grafo da 201226, com as tarefas abertas, avisa só a T-2508 e a T-2511

Verificação:
1. `grep -qF 'tarefa-grande-avisa-refs' pecas/scripts/verificar.test.sh && grep -qF 'tarefa-grande-avisa-caminhos' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
2. `grep -qF 'tarefa-grande-cala-pequena' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
3. `grep -qF 'tarefa-grande-caso-201226' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`

#### AC-2608 — Cada linha do `NÃO CONFERIDO` aponta uma tarefa, um AC entregue ou o dono

- **Dado** um plano com tarefa aberta e a tabela `NÃO CONFERIDO`
- **Quando** o dev roda o validador
- **Então** a linha com destino `T-NNN` de uma tarefa do plano, AC que está em `refs` de uma tarefa do plano, ou `dono`, passa
- **E** a linha com destino de AC que nenhuma tarefa entrega, de passo do Fecho, vazio ou de tarefa que não existe sai 1 com a FALHA `conferencia-sem-tarefa`, que diz o item, quando o plano tem a seção `## Testes fora do escreve` ou nenhuma tarefa começada (a D8); o plano já começado e sem a seção recebe só AVISO com a mesma mensagem
- **E** o plano com todas as tarefas concluídas e item aberto segue reprovando, como hoje

Verificação:
1. `grep -qF 'conferencia-tarefa-passa' pecas/scripts/verificar.test.sh && grep -qF 'conferencia-ac-entregue-passa' pecas/scripts/verificar.test.sh && grep -qF 'conferencia-dono-passa' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
2. `grep -qF 'conferencia-sem-tarefa-reprova' pecas/scripts/verificar.test.sh && grep -qF 'conferencia-sem-tarefa-comecado-avisa' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
3. `grep -qF 'conferencia-fechado-reprova' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`

### US-2605 — As regras chegam aos projetos, nos dois runtimes, e se aprendem

Como `dev de um projeto com o prumo instalado`, quero que o validador novo e o guia de montar plano cheguem pela instalação e pela atualização, nos dois runtimes, para montar o plano certo de primeira.

#### AC-2609 — A spec ensina a montar o plano certo de primeira

- **Dado** o `feature.md`, o `erros-de-montagem.md` e a SKILL do `spec`
- **Quando** o dev ou o agente monta um plano
- **Então** o `feature.md` diz as quatro seções novas (`## Testes fora do escreve`, `## Textos que mudam`, `## Medida de texto`, `## Textos fixados`), o destino do `NÃO CONFERIDO`, a regra da divisão em código e testes e os dois avisos e FALHAS novos, e o modelo do plano traz a seção `## Testes fora do escreve` com "nenhum"
- **E** o `feature.md` ensina que o teste que quebra com a tarefa fica no `escreve` dela e, se não couber nos 5 caminhos, a divisão é por assunto, e que a linha da tabela com mais de um teste só vale se o motivo serve para todos
- **E** o catálogo traz as classes novas (`texto-fixado-fora-da-medida`, `texto-sem-medida`, `medida-de-texto-depois`, `conferencia-sem-tarefa` e `tarefa-grande`) com a checagem e o caso de cada uma, e a linha do `escreve-sem-o-teste` sem o `(aviso)`
- **E** a SKILL aponta para o `feature.md`, diz que a emenda de plano começado acrescenta a seção, e a regra do `comunicar` com um dev só trocou o `frentes.sh frente <plano>` por "não precisa de registro"

Verificação:
1. `python3 tests/skill-spec.test.py` (o `feature.md` traz as seções, os destinos e a regra, e cada mutante reprova)
2. `python3 tests/skill-spec.test.py` (o `feature.md` ensina que o teste que quebra fica na tarefa e que a linha da tabela exige um motivo que sirva para todos os testes)
3. `python3 tests/montagem.test.py` (as classes e a checagem de cada uma existem nos casos)
4. `python3 tests/skill-spec.test.py` (a SKILL aponta para o `feature.md`, a emenda e a linha do `comunicar` mudaram)

#### AC-2610 — As regras chegam pelo pacote do npm, nos dois runtimes, e pela atualização

- **Dado** o pacote do npm do HEAD, instalado em projetos de prova com `--runtimes claude`, `--runtimes opencode` e os dois
- **Quando** o validador instalado roda sobre um plano com um teste descoberto, e o `frentes.sh comunicar` roda num plano de um dev só
- **Então** os três projetos recebem o validador com a regra, o `feature.md` e o catálogo novos, e o plano com a seção `## Testes fora do escreve` reprova com a FALHA
- **E** o `comunicar` grava o caso sem registro de frente nos três
- **E** o projeto com o validador da versão anterior e um plano já começado, sem a seção, volta a ter o validador novo depois do `atualizar --aplicar`, o plano sai só com AVISO e a execução segue; com a seção acrescentada, o mesmo plano reprova; e o plano ainda não começado, sem a seção, reprova

Verificação:
1. `sh tests/montagem-de-plano.test.sh` (os três jogos de runtimes: o validador e os dois arquivos da spec chegam, e a FALHA sai)
2. `sh tests/montagem-de-plano.test.sh` (o `comunicar` sem registro nos três)
3. `sh tests/montagem-de-plano.test.sh` (a atualização do projeto com o validador antigo e o plano já começado: AVISO sem a seção, FALHA com ela; o plano não começado sem a seção, FALHA)

#### AC-2611 — A 1.7.0 sai sem arrastar a guarda, e o dono tem o rascunho

- **Dado** os commits de código deste plano, depois dos da 201226
- **Quando** se prepara o ramo `lancamento/1.7.0`
- **Então** nenhum arquivo existente do `escreve` mudou entre o 86a1eac e o HEAD, e nenhum commit toca `maquina.json` nem `docs/DOCUMENTACAO.md`
- **E** o rascunho do CHANGELOG traz as entradas deste plano, com a mudança de comportamento (aviso que vira FALHA), e o `CHANGELOG.md` real não foi tocado

Verificação:
1. `for f in pecas/scripts/verificar-plano.sh pecas/scripts/verificar.test.sh pecas/scripts/frentes/comunicados.sh pecas/scripts/frentes/frentes.test.sh pecas/spec/SKILL.md pecas/spec/templates/feature.md pecas/spec/templates/erros-de-montagem.md tests/montagem.test.py tests/skill-spec.test.py; do test -z "$(git diff --name-only 86a1eac HEAD -- $f)" || exit 1; done` (no começo da fase; depois de cada commit, o diff dele só toca o `escreve` da tarefa)
2. `test -s docs/plans/211226-montagem-de-plano/changelog-1.7.0.md && git diff --quiet HEAD -- CHANGELOG.md`

## Notas técnicas

- **Os nove casos do `## Comunicados` da 201226 e o que cada regra faz** (a sessão sabia de seis paradas; o arquivo tem 9 entradas `MONTAGEM`):

  | Caso | O que foi | Regra deste plano |
  |---|---|---|
  | C-211226-0740 | `tests/versao.test.py` congela `usage: prumo atualizar` e cita o `atualizar.py`, fora do `escreve` da T-2513 | D1 (fixture `cobertura-caso-versao`) |
  | C-211226-0741 | `instalador/respostas.py` diz `kit.json` solto, e nenhuma tarefa o escreve | D3, item 1: o termo na lista de `## Textos que mudam` acha o arquivo de código |
  | C-211226-0742 | `varredura.py` diz "sobreposto" e o título de `passos.py`, sem tarefa | D3, item 1 (fixture `texto-antigo-em-codigo-reprova`) |
  | C-211226-0743 | o desenho das Notas técnicas diverge da D4 | classe `contrato-diverge-do-ac` (juiz), fora de escopo |
  | C-211226-0744 | oito frases com "sobreposto" sem tarefa (`escolhas.py` e `remocao.py`) | D3, item 1 |
  | C-211226-0819 | três testes (`instalar.test.py`, `instalar-ajuda.test.py`, `modelos-coerencia.test.py`) fora do `escreve` da T-2506 | D1 (fixture `cobertura-caso-instalar`) |
  | C-211226-0838 | o `fim.py` passa de 80 colunas e o teste a barra, com o código fora do `escreve` da T-2521 | Fora de escopo: o teste exige comportamento do código, que o validador não lê |
  | C-211226-0855 | `tests/instalar-saida.test.py` congela a linha que a T-2521 troca, sem citar o `fim.py`, e já está no `escreve` da T-2506 | D3, item 1 e D2: reprova para a T-2521 mesmo com a T-2506 escrevendo o teste (fixtures `cobertura-caso-saida-congelada` e `cobertura-caso-t2522`) |
  | C-211226-1259 | o ALERTA de 26 palavras da D10, e o "docblock" solto na descrição de um opcional do `maquina.json` | a frase: D3, item 4 (fixtures `texto-fixado-longo-reprova` e `texto-fixado-termo-solto-reprova`); o "docblock": D3, item 5, na medida da tarefa |

  Os casos 2, 3, 5 e 8 só entram se o autor listar o texto antigo em `## Textos que mudam`: o validador não adivinha o texto que a tarefa troca. O caso do `tests/instalar-passos.test.py` (tarefa concluída, teste que volta a aparecer) não é do `## Comunicados`: é a fixture `cobertura-caso-instalar-passos`.
- **A simulação da regra sobre os casos reais** (o script e as árvores ficaram no diretório temporário da sessão, e o método é este). Para cada commit, `git archive <commit>` para uma pasta temporária, sem trocar de ramo nem tocar a árvore de trabalho; o grafo do `201226-instalador-sem-duvida.md` desse commit, com todas as tarefas e o estado delas; o teste e a citação como na D1 (marca no nome ou pasta de teste, menos dado; caminho, caminho sem extensão, pasta e nome na linha de importação, nome igual sem a marca); e, para cada tarefa não concluída, um **par** por teste afetado que não está no `escreve` dela. O texto antigo é a busca literal, em todo arquivo fora do `escreve` da tarefa.

  | Commit | Situação | Tarefas no grafo (abertas) | Pares de tarefa e teste | Tarefas com par | Testes distintos (linhas por teste) |
  |---|---|---|---|---|---|
  | 5b5cf48 | a aprovação da 201226 | 19 (19) | 281 | 9 | 102 |
  | 61ef077 | o caso 0819 | 21 (8) | 131 | 5 | 79 |
  | 8b11765 | o caso 0855 | 22 (8) | 81 | 4 | 71 |
  | 9edd9e4 | a T-2522 criada | 23 (9) | 81 | 4 | 71 |

  | Caso | Commit | Tarefa | Resultado da regra |
  |---|---|---|---|
  | 0740 | 5b5cf48 | T-2513 | `tests/versao.test.py` reprova, achado pelo caminho; o texto `usage: prumo atualizar` só aparece nesse arquivo |
  | 0741 | 5b5cf48 | T-2506 | com `kit.json` em `## Textos que mudam`, `instalador/respostas.py` reprova (o termo curto traz 73 arquivos fora do `escreve`: o autor lista a frase, e não a palavra) |
  | 0742 | 5b5cf48 | T-2507 | com `sobreposto` listado, `instalador/ambiente/varredura.py` reprova; o outro texto do caso (o título do `passos.py`) não foi simulado, porque esse arquivo não existe no commit |
  | 0744 | 5b5cf48 | T-2507 | o mesmo texto reprova `instalador/tela/escolhas.py` e `instalador/remocao.py` (27 arquivos fora do `escreve` trazem a palavra) |
  | 0819 | 61ef077 | T-2506 | `tests/instalar.test.py` (que a T-2504 escreve), `tests/instalar-ajuda.test.py` (T-2502) e `tests/modelos-coerencia.test.py` reprovam, pelo caminho |
  | 0855 | 8b11765 | T-2521 | com a frase "a lista inteira, sem escrever nada", `tests/instalar-saida.test.py` reprova, embora a T-2506 concluída o escreva; também `instalador/tela/fim.py` e `tests/instalar-fim.test.py` |
  | T-2522 | 9edd9e4 | T-2521 | `tests/instalar-saida.test.py`, agora também no `escreve` da T-2522, reprova do mesmo jeito |

  Todos os casos reprovam, e nenhum foi forçado. O número que o coordenador trouxe ("20 pares em 5 tarefas a mais na aprovação") não se reproduziu: no 5b5cf48, dos 281 pares, 56 em 8 tarefas são de testes que o `escreve` de outra tarefa aberta cobria na regra anterior deste plano, e esse é o custo de a tarefa de outra etapa não cobrir. O custo para o autor é a lista das linhas, que o validador entrega prontas, e o limite declarado é que a simulação conta a primeira citação por par e não roda nada.
- **A etapa do validador.** `etapa[i] = 1` e, a cada passo, `etapa[i] = etapa[dependência] + 1` (cálculo no fim de `validar`). A cobertura não depende dela; a mensagem lê a etapa da outra tarefa que escreve o teste. O caso da T-2522 é a fixture mais curta: tarefa A (`instalador/tela/fim.py`, etapa 1), tarefa B (`tests/instalar-saida.test.py`, depende de A, etapa 2), e o teste só traz a frase que A troca.
- **A FALHA vem antes do resumo.** Hoje o `confere_escreve_sem_teste` só roda com `nerros == 0`, porque só produz aviso. Como FALHA, ele roda antes do resumo e entra em `erros`.
- **O molde do harness.** `pecas/scripts/verificar.test.sh` monta cada caso com `mg_novo` e `mg_conf` e a árvore de um repositório de prova; os casos `escreve-sem-o-teste*` do bloco `mg_` são os que a T-2601 reescreve (o `escreve-sem-o-teste-teste-de-concluida-avisa` vira a FALHA do plano com a seção, e o de plano já começado sem a seção fica como AVISO).
- **A porta npm.** O molde do `tests/montagem-de-plano.test.sh` é o `tests/portas.test.sh`: clone do HEAD com os motores do working tree por cima, `npm pack`, e o `npm exec --offline` do tarball.
- **Os riscos.**
  1. **Ruído.** A importação por pasta e nome, e o nome igual, podem achar teste que só tem o mesmo nome. O custo é uma linha de motivo, com vários testes por linha, e o juiz de coerência confere se o motivo é verdadeiro.
  2. **Esta fase se aplica a si mesma.** Depois da T-2601, o validador confere este plano, e a tabela `## Testes fora do escreve` abaixo foi montada com o casamento mais largo que a regra pede. Se o executor achar mais testes, a parada vira uma emenda, e é o que a regra existe para mostrar.
  3. **O caminho crítico é de 6 etapas,** porque as cinco tarefas do validador escrevem o mesmo arquivo (`pecas/scripts/verificar-plano.sh`) e se encadeiam.
  4. **O awk.** O CI roda `mawk` (Ubuntu) e o `awk` do macOS, e a máquina de prova só tem um: o `NÃO CONFERIDO` mantém o item com o `dono`.
  5. **Plano em execução num projeto atualizado** não para: sem a seção, ele recebe AVISO (D8).
  6. **A tarefa que junta a cobertura e a etapa (T-2601) é a maior,** com 3 ACs e 2 caminhos: abaixo dos limites da D5.
  7. **A D8 quebra os testes que montam plano sem a seção.** Sonda feita num clone do HEAD, com o validador embrulhado para dar FALHA em todo plano sem a seção e sem tarefa começada: reprovaram o `tests/frentes-cenario.test.sh`, o `tests/atualizar-ajustes.test.py`, o `pecas/scripts/frentes/prompts.test.sh`, o `readme.test.sh`, o `trailer.test.sh` e o `frentes.test.sh` (os três últimos da mesma pasta) e o `pecas/opencode/plugins/safety-net.test.mjs`; o `tests/etapa.test.py` e o `tests/atualizar-caracterizacao.test.py` passaram, e todos passam com o validador de hoje. A T-2609 (etapa 1, junto da T-2601) põe a seção nos planos de prova dos seis arquivos que não são da T-2600, e a T-2600 faz o mesmo no `frentes.test.sh`, que já é do `escreve` dela; o portão da etapa só roda com as duas feitas. A sonda é mais dura que a regra (não olha o AVISO do plano começado), e quem confirma a lista é o portão da etapa 1.
- **Como se contou cada número.** 9 casos: `grep -c 'MONTAGEM' docs/plans/201226-instalador-sem-duvida.md`. 24 tarefas e 14 do `pleno` da 201226, 9 ACs da T-2508, 6 caminhos da T-2511 e 7 ACs da T-2506: o bloco `plano` da 201226, campos `refs` e `escreve`, contados por script. 16 testes que citam o `ATUALIZAR.md`: a busca do casamento por caminho (D1) sobre `git ls-files`. 281 pares, 102 testes distintos e os demais números da simulação: o script da simulação (descrito acima) sobre a árvore e o grafo de cada commit. A sonda da D8: o validador embrulhado num clone do HEAD, com os testes que usam o validador rodados um a um. 9 arquivos do `escreve` que existem: a verificação 1 do AC-2611.

## Suposições

| ID | Suposição | Status | Resolução |
|---|---|---|---|
| ASM-2600 | Os cinco ecossistemas da fixture (Python, JavaScript, PHP, Go e shell) bastam para provar que a regra não supõe linguagem | aberta | T-2601, o caso `cobertura-por-linguagem` |
| ASM-2601 | O `awk` do macOS e o `mawk` leem as seções novas e contam as palavras como o `medir.py` | aberta | T-2603 e o CI (item do `NÃO CONFERIDO`) |
| ASM-2602 | O OpenCode lê a SKILL do `spec` instalada em `.claude/skills/` | aberta | `dono`, no item do `NÃO CONFERIDO`; o `feature.md` e o validador chegam nos dois (T-2607) |

## Perguntas em aberto

- nenhuma.

## Grafo de execução

```plano
limite: 3
devs: 1
justificativa: 10 tarefas; o `comunicar`, a regra do teste afetado e a seção nos planos de prova dos testes existentes abrem em paralelo (arquivos que não se cruzam); as outras quatro regras do validador escrevem o mesmo arquivo e se encadeiam, uma por etapa, e por isso o caminho crítico é de 6 etapas; a spec, a prova pela porta npm e o rascunho do CHANGELOG esperam as regras e rodam juntos na última etapa

### T-2600 — O `comunicar` aceita o plano de um dev só [pendente]
- refs: AC-2606
- depende: -
- escreve: pecas/scripts/frentes/comunicados.sh, pecas/scripts/frentes/frentes.test.sh
- possui: -
- le: -
- contexto: a D4; pecas/scripts/frentes/comunicados.sh (o bloco `comunicados` que já aceita um plano aberto de um dev, com `contar_abertas`, e o bloco `comunicar`, que chama `sessao_ler || {`); pecas/scripts/frentes/frentes.test.sh (os casos `comunicar-um-dev`, `comunicar-sem-frente` e `comunicados-um-dev`: o molde e o que não pode mudar)
- prova: ANTES, `frentes.sh comunicar todas "x"` num plano aberto com `devs: 1` e sem registro de frente sai 1 com "sem frente gravada"; DEPOIS, grava a entrada direto sob `## Comunicados`, sem subseção, e sai 0 com o id; com `devs: 2`, com dois planos abertos ou sem plano aberto, sai 1 com "sem frente gravada" e o plano fica como estava; o plano de prova do `frentes.test.sh` ganha a seção `## Testes fora do escreve`, com `nenhum` (a D8 e o risco 7 das Notas técnicas), para não reprovar quando a T-2601 chegar
- verifica: sh pecas/scripts/frentes/frentes.test.sh
- executor: pleno
- decidir: código não lido: o `comunicados.sh` (`contar_abertas`, `sessao_ler` e `ler_casos`), para a frente implícita reaproveitar a contagem de planos abertos sem abrir um segundo caminho que invente frente

### T-2601 — O teste afetado reprova o plano, e a etapa dele conta [pendente]
- refs: AC-2600, AC-2601, AC-2603
- depende: -
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh
- possui: ContratoCobertura
- le: -
- contexto: as decisões D1, D2, D8 e D9, a tabela dos nove casos e a simulação sobre os commits 5b5cf48, 61ef077, 8b11765 e 9edd9e4 nas Notas técnicas (as fixtures carregam o grafo real desses casos, com as tarefas concluídas como concluídas); pecas/scripts/verificar-plano.sh (as funções `ache_caminho` e `confere_escreve_sem_teste`, a chamada dela no `END` e o cálculo das etapas, que ela passa a ler; o molde de leitura da tabela `NÃO CONFERIDO`, `nc_celulas` e `nc_sep`); pecas/scripts/verificar.test.sh (os casos `escreve-sem-o-teste*` do bloco `mg_`, que viram FALHA, e os auxiliares `mg_novo` e `mg_conf`); trechos reais dos casos: `git show e369b6e:tests/versao.test.py` (a conferência do `atualizar.py`), `git show 61ef077:tests/instalar-ajuda.test.py`, `git show 61ef077:tests/modelos-coerencia.test.py` e `git show 78ca886^:tests/instalar-passos.test.py` (a linha 61, que cita o `instalar.py`)
- prova: ANTES, o teste que cita o `escreve` só gera AVISO, a nota do plano o dispensa, só a tarefa aberta o cobre e a tarefa de testes de etapa posterior passa; DEPOIS, com a seção `## Testes fora do escreve` sai 1 com a FALHA `escreve-sem-o-teste`, que lista todos os testes descobertos em linhas prontas para a tabela; a regra acha o teste pelo caminho, pelo caminho sem extensão, pela importação e pelo nome igual, em Python, JavaScript, PHP, Go e shell, e não acha arquivo de dado; só o `escreve` da própria tarefa ou uma linha da tabela com o motivo cobre, e o `escreve` de outra tarefa, em qualquer etapa, concluída ou não, não cobre (a mensagem diz qual é a outra tarefa e a etapa dela, e, se for posterior, que o portão desta roda antes); concluir a primeira tarefa e validar de novo não muda o resultado; a linha com várias tarefas e vários testes cobre, e a nota geral, o curinga e o motivo curto não; o plano sem a seção e sem tarefa começada reprova mesmo sem teste descoberto, e o já começado só avisa; os casos reais (`versao`, `instalar` com os três testes, e `instalar-passos`) reprovam como no grafo real dos commits e passam com o teste no `escreve` da tarefa ou numa linha, e o validador com a regra desligada deixa os reprovados passarem e o harness reprova esse mutante
- verifica: sh pecas/scripts/verificar.test.sh && python3 tests/montagem.test.py && sh pecas/scripts/verificar-plano.sh docs/plans/211226-montagem-de-plano.md
- executor: pleno
- decidir: pergunta: achar a importação pelo caminho sem extensão com os três separadores (`/`, `.` e `\`) | pela pasta e o nome sem extensão na mesma linha de uma palavra de importação

### T-2602 — O texto antigo que um teste ou um arquivo carrega [pendente]
- refs: AC-2602
- depende: T-2601
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh
- possui: -
- le: -
- contexto: a D3, item 1, a D2 e a E11 da Emenda 3 da 201226 (a busca do texto que a tarefa muda); a tabela `## Testes fora do escreve` e a função de cobertura que a T-2601 escreveu no `verificar-plano.sh`, que esta tarefa reaproveita para a mensagem da outra tarefa e da etapa; o molde de leitura de tabela do `NÃO CONFERIDO`; trechos reais: `git show 9edd9e4:tests/instalar-saida.test.py` (a linha da lista inteira, sem citar o `fim.py`) e `git show 86a1eac:instalador/ambiente/varredura.py` (o "sobreposto" de mensagem)
- prova: ANTES, o teste que traz o texto que a tarefa troca só aparece se também citar o arquivo, e o arquivo de código que o carrega nunca aparece; DEPOIS, a seção `## Textos que mudam` (`| Tarefa | Texto antigo |`) faz o validador procurar o texto, literal, em todo arquivo versionado fora do `escreve` da tarefa (menos `docs/plans/` e o próprio plano), e o arquivo achado fora do `escreve` da própria tarefa e sem linha própria reprova (`escreve-sem-o-teste`, com o texto e a linha pronta para a tabela), mesmo que o `escreve` de outra tarefa, concluída ou não, o tenha; com o arquivo no `escreve` da tarefa, com linha própria ou sem arquivo que traga o texto, passa; os casos `cobertura-caso-saida-congelada` (o teste sem citar o `fim.py`, e já no `escreve` da T-2506 concluída, como no commit 8b11765) e `cobertura-caso-t2522` (o teste também na T-2522, de etapa posterior, como no 9edd9e4) reprovam
- verifica: sh pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar-plano.sh docs/plans/211226-montagem-de-plano.md
- executor: pleno
- decidir: pergunta: procurar o texto com `git grep -F` por tarefa | no texto de cada arquivo, já lido pela cobertura

### T-2603 — A medida de texto no validador [pendente]
- refs: AC-2604
- depende: T-2602
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh, tests/texto-medida.test.py
- possui: ContratoMedidaTexto
- le: -
- contexto: a D3, item 2; tests/instalar-auditoria/medir.py (as funções `termos_soltos`, `frases_longas`, `_palavras`, `_fora_dos_parenteses` e `_sem_comando`: a definição da medida, que a nova repete) e tests/instalar-auditoria/termos.txt (a lista de termos e o formato); o `verificar-plano.sh` (como os modos `--dados` e `--ids` entram no `case` do começo)
- prova: ANTES, o validador não mede texto; DEPOIS, `--medir-texto --palavras N --termos <arquivo>` lê um arquivo ou a entrada padrão e imprime uma linha por frase de mais de N palavras e uma por linha com termo solto, e sai 1 se houve alguma; a de 25 palavras passa e a de 26 reprova, o termo entre parênteses passa e o solto reprova, o comando copiável não conta; o teste Python compara o resultado com o do `medir.py`, caso a caso (a frase de 26 palavras do ALERTA e a de 23 da D10 da 201226, "docblock" solto e entre parênteses)
- verifica: python3 tests/texto-medida.test.py && sh pecas/scripts/verificar.test.sh
- executor: pleno
- decidir: portabilidade: a contagem de palavras e a leitura de parênteses e de crases em awk POSIX (o `mawk` do Ubuntu e o `awk` do macOS), com o mesmo resultado do `medir.py`

### T-2604 — O plano mede a frase fixada e a tarefa de texto [pendente]
- refs: AC-2605
- depende: T-2603
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh
- possui: ContratoSecoesDeTexto
- le: -
- contexto: a D3, itens 3 a 6; a leitura da seção `NÃO CONFERIDO` no `verificar-plano.sh` (como uma seção de nível qualquer entra por título e guarda as linhas) e o `--medir-texto` da T-2603; o caso real: a frase da D10 da 201226 com 26 palavras (`git show 60faa38^:docs/plans/201226-instalador-sem-duvida.md`) e a de 23 (a E12, em `git show 60faa38:docs/plans/201226-instalador-sem-duvida.md`), e a descrição do opcional com "docblock" solto (a E13, no mesmo commit)
- prova: ANTES, a frase que o plano fixa nunca passa pela medida; DEPOIS, as seções `## Medida de texto` (`palavras:`, `termos:` e `tarefas:`) e `## Textos fixados` fazem o validador medir cada frase (a de 26 palavras e a com "docblock" solto reprovam em `texto-fixado-fora-da-medida`, a de 23 passa), exigir o `--medir-texto` no `verifica` das tarefas de `tarefas:` (`texto-sem-medida`) e exigir que o arquivo de termos exista no git ou seja escrito por tarefa de que todas dependem (`medida-de-texto-depois`); o plano sem as seções não muda
- verifica: sh pecas/scripts/verificar.test.sh
- executor: pleno
- decidir: pergunta: ler as seções novas no mesmo passo que lê a tabela `NÃO CONFERIDO` | num passo próprio

### T-2605 — A tarefa grande avisa e cada conferência tem dono [pendente]
- refs: AC-2607, AC-2608
- depende: T-2604
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh
- possui: -
- le: -
- contexto: as decisões D5, D6 e D8; no `verificar-plano.sh`, o bloco do degrau (a contagem de caminhos do `pleno`, `nw[i] > 5`, e o `justificativa_pleno`), o molde `aviso_classe`, e as funções `nc_celulas`, `nc_sep` e `nc_confere` (o fechamento, que fica como está; a checagem nova roda com tarefa aberta); no `verificar.test.sh`, os casos `degrau-*`, um `mg_` de aviso e os do `NÃO CONFERIDO` como molde; os números reais: T-2508 com 9 ACs, T-2511 com 6 caminhos, T-2506 com 7 ACs e 5 caminhos
- prova: ANTES, a tarefa de 9 ACs ou de 6 caminhos não avisa e o destino da linha do `NÃO CONFERIDO` é livre; DEPOIS, o `pleno` aberto com 8 ACs ou mais em `refs`, ou com 6 caminhos ou mais, dá `AVISO` na classe `tarefa-grande` (7 ACs e 5 caminhos, e o `mecanico`, não avisam, e o grafo da 201226 avisa só a T-2508 e a T-2511); num plano com tarefa aberta, a linha do `NÃO CONFERIDO` com `T-NNN` do plano, AC que está em `refs` de uma tarefa ou `dono` passa, e a de AC que nenhuma tarefa entrega, de passo do Fecho, vazia ou de tarefa que não existe reprova (`conferencia-sem-tarefa`, dizendo o item), pela D8; o plano concluído com item aberto segue reprovando
- verifica: sh pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar-plano.sh docs/plans/211226-montagem-de-plano.md
- executor: mecanico

### T-2606 — A spec ensina a montar o plano certo de primeira [pendente]
- refs: AC-2609
- depende: T-2605
- motivo_depende: a spec descreve o validador inteiro e só fica verdadeira depois da última regra dele
- escreve: pecas/spec/SKILL.md, pecas/spec/templates/feature.md, pecas/spec/templates/erros-de-montagem.md, tests/skill-spec.test.py, tests/montagem.test.py
- possui: -
- le: ContratoCobertura, ContratoMedidaTexto, ContratoSecoesDeTexto
- contexto: a D7, as decisões D1 a D8 e as classes novas; pecas/spec/templates/feature.md (a tabela de campos e a parte de `NÃO CONFERIDO`: onde as quatro seções e o destino entram, e o modelo, que passa a trazer `## Testes fora do escreve` com "nenhum"); pecas/spec/SKILL.md (as partes TASKS, "Erro de montagem" e a linha de `devs: 1` com `frentes.sh frente <plano>`); pecas/spec/templates/erros-de-montagem.md (a linha do `escreve-sem-o-teste` e o formato de uma classe); tests/skill-spec.test.py e tests/montagem.test.py (o que cada um exige: a lista `CLASSES` e os mutantes)
- prova: ANTES, o guia não diz as seções novas nem a divisão certa; DEPOIS, o `feature.md` traz as quatro seções, o destino do `NÃO CONFERIDO`, a regra da divisão em código e testes e os avisos e as FALHAS, e o modelo traz a seção `## Testes fora do escreve`; o `feature.md` ensina que o teste que quebra com a tarefa fica na tarefa (por assunto se não couber em 5 caminhos) e que a linha da tabela com mais de um teste exige um motivo que sirva para todos; o catálogo traz as cinco classes novas (`texto-fixado-fora-da-medida`, `texto-sem-medida`, `medida-de-texto-depois`, `conferencia-sem-tarefa` e `tarefa-grande`) com a checagem e o caso de cada uma (e o `escreve-sem-o-teste` sem o `(aviso)`); a SKILL aponta para o `feature.md`, diz que a emenda de plano começado acrescenta a seção e que o `comunicar` com um dev só não pede registro; os dois testes exigem isso, e cada mutante os reprova
- verifica: python3 tests/skill-spec.test.py && python3 tests/montagem.test.py && python3 tests/juiz-regra.test.py && python3 tests/agentes.test.py && python3 tests/doc-ambiente.test.py && python3 tests/manifesto.test.py && sh pecas/scripts/verificar.test.sh
- executor: pleno
- decidir: código não lido: o `tests/skill-spec.test.py` e o `tests/juiz-regra.test.py` (as frases e as seções que eles exigem da SKILL e do `feature.md`), para as seções novas não tirarem nada que eles pedem

### T-2607 — A prova pela porta npm, nos dois runtimes [pendente]
- refs: AC-2610
- depende: T-2605
- motivo_depende: a prova pelo pacote roda o validador inteiro e só passa depois da última regra dele
- escreve: tests/montagem-de-plano.test.sh
- possui: -
- le: ContratoCobertura
- contexto: tests/portas.test.sh (o clone do HEAD com os motores por cima, `npm pack` e o `npm exec --offline` do tarball: o molde); tests/atualizacao-pacote.test.sh (o `atualizar --aplicar` do projeto com peça antiga); as decisões D7 e D8; o `instalar.py` com `--runtimes` e os binários falsos `PRUMO_CLAUDE` e `PRUMO_OPENCODE`
- prova: ANTES, nenhum teste prova que o validador novo e a spec chegam pelo pacote; DEPOIS, o teste empacota o HEAD, instala em três projetos (`--runtimes claude`, `--runtimes opencode` e os dois), confere o `spec/_fontes/verificar-plano.sh`, o `feature.md` e o catálogo novos nos três, roda o validador instalado sobre um plano com a seção e um teste descoberto (sai 1 com a FALHA) e sobre o mesmo plano com a linha própria (sai 0), roda o `comunicar` de um dev só sem registro, e atualiza um projeto cujo validador é o antigo e cujo plano já está começado e sem a seção: depois do `atualizar --aplicar` o validador é igual ao do pacote e o plano sai só com AVISO, e com a seção acrescentada reprova
- verifica: sh tests/montagem-de-plano.test.sh
- executor: pleno
- decidir: portabilidade: o pacote do npm offline e o projeto de prova nos dois runtimes, com os binários falsos, a partir do `tests/portas.test.sh`

### T-2608 — O rascunho do CHANGELOG da 1.7.0 [pendente]
- refs: AC-2611
- depende: T-2605, T-2600
- motivo_depende: o rascunho conta o que as outras tarefas entregaram, e nenhuma delas deixa arquivo que ele leia
- escreve: docs/plans/211226-montagem-de-plano/changelog-1.7.0.md
- possui: -
- le: -
- contexto: docs/plans/201226-instalador-sem-duvida/changelog-1.7.0.md (o formato: o título `## v1.7.0`, o aviso de rascunho e uma entrada por mudança, com **Mudança de comportamento** quando há); as ACs deste plano
- prova: ANTES, a mudança do `escreve-sem-o-teste` de aviso para FALHA e as seções novas não têm entrada; DEPOIS, o rascunho traz uma entrada por regra (o teste afetado e a etapa dele, o texto antigo, a medida de texto, o `comunicar`, o aviso da tarefa grande e o dono de cada conferência), cada uma com a mudança de comportamento dita em linguagem simples (inclusive que o plano já começado, sem a seção, só recebe aviso), e o `CHANGELOG.md` real não mudou
- verifica: test -s docs/plans/211226-montagem-de-plano/changelog-1.7.0.md && git diff --quiet HEAD -- CHANGELOG.md
- executor: mecanico

### T-2609 — A seção nos planos de prova dos testes que já existem [pendente]
- refs: AC-2603
- depende: -
- escreve: tests/frentes-cenario.test.sh, tests/atualizar-ajustes.test.py, pecas/scripts/frentes/prompts.test.sh, pecas/scripts/frentes/readme.test.sh, pecas/scripts/frentes/trailer.test.sh, pecas/opencode/plugins/safety-net.test.mjs
- possui: -
- le: -
- contexto: a D8 e o risco 7 das Notas técnicas (a sonda que achou os seis arquivos); em cada arquivo, a função ou o texto que monta o plano de prova (`plano_p` e `plano_2` no `tests/frentes-cenario.test.sh`, a gravação do `pendente.md` no `tests/atualizar-ajustes.test.py`, o plano do repositório de prova nos três de `pecas/scripts/frentes/`, e o plano `p.md` do `safety-net.test.mjs`); o molde da seção é a deste plano: `## Testes fora do escreve`, uma tabela vazia ou a palavra `nenhum`
- prova: ANTES, os planos de prova desses seis arquivos não têm a seção, e com a regra da T-2601 (plano sem a seção e sem tarefa começada reprova) os testes reprovam por isso; DEPOIS, o plano que cada um monta traz a seção com `nenhum`, e os seis testes passam com o validador de hoje e com o da T-2601; o plano de prova que o teste quer ver reprovar (como o `p.md` do `safety-net.test.mjs`, com defeito de propósito) continua reprovando pelo defeito dele, e não pela falta da seção
- verifica: sh tests/frentes-cenario.test.sh && python3 tests/atualizar-ajustes.test.py && sh pecas/scripts/frentes/prompts.test.sh && sh pecas/scripts/frentes/readme.test.sh && sh pecas/scripts/frentes/trailer.test.sh && node pecas/opencode/plugins/safety-net.test.mjs
- executor: mecanico
```

## Testes fora do escreve

| Tarefa | Arquivo | Motivo |
|---|---|---|
| T-2601, T-2602, T-2603, T-2604, T-2605 | tests/atualizar-caracterizacao.test.py | usa o caminho do validador só para criar um validador falso de duas linhas no kit de prova, e não roda o validador real |
| T-2601, T-2602, T-2603, T-2604, T-2605 | tests/empacotamento.test.sh | só confere que o verificar.test.sh está na lista de arquivos do pacote, e as tarefas não mudam o nome nem o lugar dele |
| T-2601, T-2602, T-2603, T-2604, T-2605 | tests/montagem.test.py | procura nos dois arquivos o nome de cada caso do catálogo, e as tarefas mantêm esses nomes; o catálogo muda na T-2606 |
| T-2609 | tests/empacotamento.test.sh | só confere que o safety-net.test.mjs está na lista de arquivos do pacote, e a tarefa não muda o nome nem o lugar dele |
| T-2604, T-2605 | tests/texto-medida.test.py | roda só o comando --medir-texto sobre frases soltas, e estas tarefas não mudam esse comando |
| T-2606 | tests/agentes.test.py | só confere que a SKILL e o roteamento trazem a linha `Orçamento:`, e a tarefa não a tira |
| T-2606 | tests/atualizar.test.py | usa a SKILL como peça de um clone de prova e a edita à mão para ver se a atualização a preserva, e a tarefa só acrescenta texto nela |
| T-2606 | tests/doc-ambiente.test.py | confere na SKILL só as frases do commit com `PRUMO_TAREFA`, que a tarefa não toca, e ela só acrescenta texto |
| T-2606 | tests/instalar.test.py | acrescenta uma linha à SKILL de um kit de prova para ver a recusa do kit sujo, e não lê o texto que a tarefa escreve |
| T-2606 | tests/manifesto.test.py | confere o caminho de origem e o de destino do feature.md no manifesto, que a tarefa não muda |
| T-2606 | tests/juiz-regra.test.py | lê da SKILL as seções que dão as regras do painel e cita os outros dois testes só em comentário, e a tarefa só acrescenta parágrafos |
| T-2606 | tests/montagem-de-plano.test.sh | confere que o feature.md e o catálogo novos chegam ao projeto instalado, e a tarefa só acrescenta texto neles |

## Rollback

- Reverter os commits da fase na ordem inversa. Nada do que o plano escreve fica nos projetos além das peças que a atualização copia: o validador, o `frentes.sh` e os modelos. Reverter o commit da T-2601 devolve o aviso `escreve-sem-o-teste` e a nota que o dispensa; reverter a T-2600 devolve a recusa do `comunicar` no plano de um dev só.
- Cada tarefa tem o seu commit e se reverte sozinha, menos as cinco do validador, que se revertem da última para a primeira porque escrevem o mesmo arquivo.
- Nenhum código fica morto: o caminho que só avisava, o `(aviso)` do catálogo e a regra de que só a tarefa aberta cobre saem na T-2601 e na T-2606.

## Fecho

No fim da fase:

1. `sh testar.sh` verde como portão, com a contagem de harnesses e os dois testes novos (`tests/texto-medida.test.py` e `tests/montagem-de-plano.test.sh`).
2. `sh pecas/scripts/verificar-plano.sh docs/plans/211226-montagem-de-plano.md` sem FALHA com o validador novo: o plano passa nas regras que ele mesmo criou.
3. A porta npm, nos dois runtimes: `sh tests/montagem-de-plano.test.sh` (T-2607) e, com a máquina de prova, o `npm pack --ignore-scripts=false` do HEAD e o `npx --yes --package=<tgz> prumo instalar` nos três jogos de runtimes, com o `HOME` de prova, rodando o validador instalado sobre um plano com teste descoberto.
4. `python3 pecas/claude/medir-consumo.py` no fim, colado na `## Execução`.
5. A medida do efeito, na próxima fase: `sh pecas/scripts/verificar-plano.sh --montagem` não traz caso `escreve-sem-o-teste` nem `texto-*`.

### NÃO CONFERIDO

| Item | Destino | Prova que fecha |
|---|---|---|
| O validador novo e o harness rodam no awk do macOS e no `mawk` do Ubuntu 22.04 (a máquina de prova tem só um) | dono | o CI das três células verde nas duas rodadas, conferido por `sh pecas/scripts/frentes.sh ci --fechar` depois do push |
| As frases novas das mensagens do validador são mesmo simples (a máquina confere a lista e o tamanho, não o entendimento) | dono | o dono lê as mensagens coladas na `## Execução` |
| O OpenCode lê a SKILL do `spec` instalada em `.claude/skills/` (o kit só a instala lá) | dono | uma sessão real no `opencode` 1.x lista a skill `spec` num projeto instalado só com `--runtimes opencode` |
| Os commits de código do plano sobem ao `lancamento/1.7.0` sem conflito, depois dos da 201226 | dono | `git format-patch --stdout -1 <commit> -- . ':!docs/plans' | git am` de cada um, em ordem, num worktree do ramo |

## Comunicados

Nenhum caso até agora.

## Execução

Nada executado: o plano está proposto.

## Conferência

### Rodada 1 (21/12/2026, sobre o plano de 11 tarefas, commit 79af456)

Painel: 2 juízes · coerência e execução (T-2600, T-2601, T-2602, T-2603, T-2604, T-2606, T-2607) · trava e segurança (T-2601, T-2602, T-2603, T-2604, T-2605). A saída é a do `verificar-plano.sh` sobre o plano refeito, que passou a ter 9 tarefas.
coerência e execução · opus · 3 BLOQUEIA, 3 CORRIGE, 2 NOTA · não fecha
Aceitos, um por achado, e cada prova reproduzida antes de escrever:
1. (BLOQUEIA) A cobertura passa a contar a tarefa concluída de etapa igual ou anterior (D1, AC-2600, T-2601; fixtures `cobertura-concluida-cobre` e `cobertura-caso-instalar-passos`). Reproduzido: o `tests/instalar-passos.test.py` era da T-2503 e cita o `instalar.py` na linha 61 (`git show 78ca886^:tests/instalar-passos.test.py`), o que a T-2506 afeta.
2. (BLOQUEIA) O caso 0855 passa à busca do texto antigo (D3, T-2602, AC-2602; fixtures `cobertura-caso-saida-congelada` e `cobertura-caso-t2522`), com a etapa conferida também nela; a tabela de casos e o Contexto foram corrigidos. Reproduzido: `git show 9edd9e4:tests/instalar-saida.test.py | grep -c 'tela/fim\|tela.fim\|import fim\|fim\.py'` dá 0.
3. (BLOQUEIA) A FALHA lista todos os descobertos em linhas prontas, a linha aceita várias tarefas e vários testes com um motivo só, o curinga e "todos os testes" não valem, e a reprovação por motivo repetido saiu (D1, AC-2600). O número 143 do achado não se reproduziu: a contagem com as regras do plano dá de 245 a 405 pares (Notas técnicas), e a razão do achado se mantém, com mais força.
4. (CORRIGE) O destino do `NÃO CONFERIDO` aceita `T-NNN`, `dono` ou AC que esteja em `refs` de uma tarefa (D6, AC-2608, T-2605).
5. (CORRIGE) A seção `## Testes fora do escreve` é a marca. Com ela, a regra é FALHA sempre; sem ela, o plano sem tarefa começada recebe FALHA e o já começado, AVISO, e a emenda que acrescenta a seção liga a FALHA. O critério vale para `teste-depois-do-portao` e `conferencia-sem-tarefa`, e as seções de texto são opcionais. A forma é a do coordenador, e o porquê é que a emenda de um plano novo não passa só com aviso, e as emendas foram a origem de vários erros desta fase. A D8, a D9, a T-2607 (prova da atualização com um plano já começado) e o AC-2610 foram ajustados, e a pergunta ao dono saiu.
6. (CORRIGE) O teste de mesmo nome do arquivo, tirada a marca de teste, conta como afetado; `index` e `__init__` ficam como limite declarado (D1 e Fora de escopo). O exemplo do Contexto agora diz que o `require('./ajuda')` só se acha pelo nome do teste.
7. (CORRIGE) `## Textos que mudam` se estende aos arquivos de código que carregam o termo fora do `escreve` (D3, item 1: `respostas.py`, `varredura.py`, `escolhas.py` e `remocao.py`). A frase "só rodando o programa se vê" saiu do Fora de escopo, o "docblock" do caso 9, que veio do `maquina.json`, passou à medida da tarefa (D3, item 5), e as referências E12 e E13 apontam o commit 60faa38.
8. (NOTA) T-2601 com T-2602 e T-2606 com T-2607 se juntaram, `## Textos que mudam` vem antes da medida de texto, e o plano passou de 11 tarefas e 8 etapas para 9 tarefas e 6 etapas, com ids, grafo, ACs e contagens refeitos. Conferido pela própria regra do `tarefa-grande`: a T-2601 tem 3 ACs e 2 caminhos, e a T-2605 tem 2 ACs e 2 caminhos, ambas abaixo de 8 e de 6.
Rebatidos: nenhum. Só o número 143 do achado 3 não se confirmou (a contagem deu de 245 a 405), e isso não muda a decisão.
Ao dono: a aprovação. O fechamento da rodada fica com a sessão.

### Fechamento da rodada 1 (21/12/2026, sobre o plano de 9 tarefas, commit 15f9283)

Fechamento: opus · não fecha · 2 BLOQUEIA, 2 CORRIGE, 2 NOTA
Os achados têm uma causa só: a cobertura "por tarefa de etapa igual ou anterior, concluída ou não" calava casos reais. No commit 61ef077, o `tests/instalar.test.py` (que a T-2504 escreve) e o `tests/instalar-ajuda.test.py` (T-2502) contavam como cobertos, e o caso 0819 não reprovava; no 8b11765, o `tests/instalar-saida.test.py` já estava no `escreve` da T-2506 concluída, e o caso 0855 passava calado. As fixtures só reprovavam porque deixavam essas tarefas de fora.
Decisão da sessão, mais simples que o AVISO que o juiz propôs: uma regra só para a D1 e a D3, "cada teste afetado por uma tarefa está no `escreve` dela, ou numa linha de `## Testes fora do escreve` com o motivo". Outra tarefa nunca cobre, em nenhuma etapa; a linha não depende do estado da tarefa, e concluir uma tarefa não muda o resultado; a classe `teste-depois-do-portao` e a cobertura por etapa saíram (D2), e a mensagem diz qual outra tarefa escreve o teste e em que etapa. O porquê: o AVISO deixaria o caso real passar, e a cobertura por etapa dava a falsa certeza de que o teste de outra tarefa o conserta. A linha com mais de um teste exige um motivo que sirva para todos, e o plano sem a seção e sem tarefa começada reprova mesmo sem teste descoberto (D8, AC-2603 e AC-2608).
Prova no lugar de uma nova rodada: a simulação da regra sobre as árvores e os grafos reais dos commits 5b5cf48, 61ef077, 8b11765 e 9edd9e4 (tabela nas Notas técnicas). Os casos 0740, 0819 (os três testes), 0855 e os de texto 0741, 0742 e 0744 reprovam; o segundo texto do 0742 (o título do `passos.py`) não foi simulado, porque o arquivo não existe no commit. A sonda da D8 achou seis arquivos de teste que montam plano sem a seção e reprovariam (a T-2609 e o risco 7). O número "20 pares em 5 tarefas a mais" não se reproduziu: a simulação deu 56 pares em 8 tarefas na aprovação da 201226.
