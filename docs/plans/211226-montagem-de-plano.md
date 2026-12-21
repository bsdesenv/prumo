# A montagem do plano sem parada: o teste afetado reprova antes da execução, o texto se mede desde o começo

> 21/12/2026 · kit `prumo` · arquivo vivo · status: proposto · devs: 1 ·
> Nasce do pedido do dono em 21/12/2026: "Isso parece um erro de construção de plano. O Prumo não pode cometer esse erro ao montar planos onde ele foi instalado. Imagina três devs trabalhando cada um na sua estação de trabalho e enfrentando esses problemas." A fase do plano `201226-instalador-sem-duvida` parou por erro de montagem: o `## Comunicados` dela tem 9 entradas `MONTAGEM` (`grep -c 'MONTAGEM' docs/plans/201226-instalador-sem-duvida.md`, que dá 9). Este plano sai na 1.7.0, junto com o dele.
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado; a contagem de harnesses vai na seção Execução.

pode sair: não — proposto; nenhuma tarefa começou. Quando fechar, sai na 1.7.0 pelo cherry-pick dos commits de código, depois dos do plano `201226-instalador-sem-duvida`, e o commit de versão é do dono.

## Contexto

O kit tem uma regra que devia ter evitado as paradas, o aviso `escreve-sem-o-teste` do `verificar-plano.sh`. Ela só avisa, e o autor do plano a calava com uma nota geral. A fase do instalador mostrou o custo: o mesmo erro de montagem parou a execução várias vezes, e cada parada virou uma emenda do plano. O que a conferência desta sessão achou, na fonte:

- **O aviso é dispensável.** O `confere_escreve_sem_teste` (`pecas/scripts/verificar-plano.sh`) guarda o resultado em `avisos`, e só roda com o plano verde (`if (nerros == 0) confere_escreve_sem_teste()`). O plano `201226` o dispensou por uma nota nas Notas técnicas ("Os avisos `escreve-sem-o-teste` do validador ... o juiz de coerência confere os que restam"), e três tarefas pararam (T-2513, T-2506 e T-2521).
- **O aviso só acha o caminho inteiro.** O teste que importa o módulo sem dizer o nome do arquivo (`from instalador import ajuda`, `require('./ajuda')`, `use App\Models\User`) não aparece. E o teste que congela uma frase que a tarefa muda só aparece se também citar o arquivo.
- **Dividir em código e testes empurra o teste para a etapa seguinte.** O validador calcula a etapa pelo `depende` (`etapa[i] = maior etapa das dependências + 1`). A tarefa de testes depende da de código, então cai uma etapa depois, e o portão da etapa do código precisa do teste. Foi o caso da T-2522 (etapa 5) contra a T-2506 e a T-2521 (etapa 4).
- **Quem mede o texto vem no fim.** O portão de linguagem da T-2508 rodou na etapa 7 e achou, em tarefa já concluída, uma frase de 26 palavras que o próprio plano fixava (a D10) e o termo "docblock" solto numa descrição de `maquina.json`, sem tarefa dona. A frase que o plano fixa palavra por palavra nunca passou pela medida na validação.
- **O `comunicar` recusa o plano de um dev só.** `frentes.sh comunicar` sai 1 com "sem frente gravada" quando não há registro de frente (`comunicados.sh`, bloco `sessao_ler || {`), e num plano com `devs: 1` o registro é só a frente que o plano já é. O `comunicados` (leitura) já aceita esse caso. A fase de `201226` registrou os casos à mão.
- **A conferência de antemão dependeu de alguém lembrar.** A Emenda 3 (E11) procurou, para cada tarefa aberta, os testes que importam ou citam o `escreve` e os que citam o texto que ela muda, e achou o `tests/instalar-saida.test.py` antes de ele parar a fase. Isso é validação, e vale ser do validador.
- **Duas tarefas do `pleno` pararam no teto de 60 respostas** (a T-2508 e a T-2511, segundo a sessão). A T-2508 tem 9 ACs em `refs` e a T-2511 tem 6 caminhos no `escreve` (contados em `docs/plans/201226-instalador-sem-duvida.md`); nenhuma das 12 outras tarefas do `pleno` do plano passa de 7 ACs nem de 5 caminhos.
- **O plano fechou com FALHA.** Com as 24 tarefas concluídas, o `NÃO CONFERIDO` aberto deixa o `verificar-plano.sh` com FALHA, porque nenhuma tarefa é dona da conferência: os destinos da tabela são ACs e passos do Fecho.

## Fora de escopo

- **Rodar os testes na validação.** O validador "não executa nada do plano". O que a E11 fez num clone do HEAD (aplicar a mudança e rodar os testes) continua sendo prova da etapa; o que dá para achar sem rodar entra aqui.
- **O teste que chama o arquivo por variável ou por outro script** (`$SCRIPTS/verificar-plano.sh`, ou um teste que roda o `frentes.sh` e não cita o `comunicados.sh`). A regra não o acha, e o `verifica` da tarefa e o portão da etapa seguem cobrindo.
- **Rodar tarefa dependente na mesma etapa, em sequência.** Resolveria a divisão em código e testes, mas muda o modo de a peça `etapa` rodar os workers nos dois runtimes. A D2 fecha o caso pelas três saídas que já existem.
- **Unificar a medida do `tests/instalar-auditoria/medir.py` com a nova.** O Python mede telas por pty; a nova mede frases do plano em awk. A T-2604 prova as duas iguais num conjunto de casos, e o `medir.py` fica como está (reabri-lo reabre o portão da 201226).
- **Achar, na validação, o arquivo sem dono que carrega termo proibido** (os casos 2, 3 e 5 do `## Comunicados` da 201226). Só rodando o programa se vê o texto que ele imprime. A medida na tarefa (D3) o acha na primeira tarefa de texto, e não no portão do fim.
- **O erro de sentido** (o desenho que diverge da decisão, caso 4): é a classe `contrato-diverge-do-ac`, do juiz.
- **O consumo da execução.** A sessão mediu 81% das respostas com uma ferramenta só (meta abaixo de 60%), 35,8% de retrabalho e 52% do contexto em saída de Bash. O `python3 pecas/claude/medir-consumo.py` sem recorte dá hoje 80,8% (linha `LOTE`) e 52,0% (`resultado:Bash`) no histórico inteiro, e o 35,8% não foi reproduzido aqui. A parte que vem da montagem é o retrabalho das 4 emendas e dos 9 casos, que este plano ataca; as respostas de uma ferramenta só e a saída de Bash são comportamento dos executores, e vão a outro plano. O Fecho mede o efeito na próxima fase.
- **O `ATUALIZAR.md` e o `docs/DOCUMENTACAO.md`.** O primeiro é citado por 16 testes, o segundo foi tocado pela guarda depois do 86a1eac. A mensagem nova do validador traz o conserto, e o rascunho do CHANGELOG (T-2610) diz a mudança de comportamento.
- **O `CHANGELOG.md` real, a versão, a tag e a publicação:** do dono.
- **Os hooks `aviso-plano` e `trava-aprovacao` e o plugin do OpenCode:** não mudam. Eles só chamam o validador, e o validador é o mesmo script nos dois runtimes.

## Decisões

Tomadas pela sessão em 21/12/2026 (delegadas, de baixo risco), com o `## Comunicados` da 201226 como fonte e a prova nos casos reais:

- **D1. O teste afetado reprova o plano, e só um motivo escrito para ele o dispensa.** O `escreve-sem-o-teste` deixa de ser aviso e vira FALHA, na classe de mesmo nome. **Teste** é todo arquivo versionado (`git ls-files`) cujo nome traz uma marca de teste (`.test.`, `.spec.`, `_test.`, `_spec.`, o prefixo `test_` ou o sufixo `Test`) ou que mora numa pasta `test`, `tests` ou `__tests__`, menos os de dado (`.txt`, `.md`, `.json`, `.yml`, `.yaml`, `.csv`, `.xml`); a regra vale igual em toda stack, e o plano não soma pasta nem marca. **Cita** é o caminho do arquivo do `escreve` inteiro (como hoje), o mesmo caminho sem a extensão, com `/`, `.` ou `\` como separador, ou a pasta e o nome sem extensão na mesma linha de uma palavra de importação (`import`, `from`, `require`, `use`, `using`, `include`, `load`, `source`). O contrato é a fixture de cinco ecossistemas (Python, JavaScript, PHP, Go e shell), e o desenho do casamento é do executor. **Cobertura:** o teste fica coberto quando está no `escreve` de uma tarefa não concluída (a D2 diz de qual etapa) ou quando tem uma linha própria na seção `## Testes fora do escreve` do plano. A linha é `| Tarefa | Teste | Motivo |`, com o motivo de pelo menos 5 palavras; um motivo igual ao de outro teste da mesma tarefa reprova, e a linha de um teste que a regra não acha sai AVISO (motivo velho). **Nota geral não dispensa:** texto fora dessa tabela não cobre nada. Quem escreve a tabela é o autor do plano, e o juiz de coerência confere se o motivo é verdadeiro.
- **D2. A divisão em código e testes não adia o teste.** O teste só conta como coberto pelo `escreve` de uma tarefa de etapa igual ou anterior à da tarefa que o quebra. Coberto só por tarefa de etapa posterior, a FALHA é a classe nova `teste-depois-do-portao`, e diz a tarefa que quebra, a que cobre e as duas etapas. As saídas, que a mensagem lista: (a) o teste vai na mesma tarefa do código, com `justificativa_pleno` se passar de 5 caminhos; (b) a divisão é por assunto, cada tarefa com o código e os testes dele; (c) o teste vem antes, numa tarefa de etapa anterior (só vale se ele não depende do código novo). A divisão em tarefa de código e tarefa de testes que depende dela só vale para teste novo, que nenhum teste existente cita. **Alternativa descartada:** a tarefa de testes na mesma etapa, em sequência, porque muda o modo de a peça `etapa` rodar os workers nos dois runtimes.
- **D3. O texto se mede desde o começo, com a mesma medida na validação e na tarefa.** (1) O `verificar-plano.sh` ganha o comando `--medir-texto`, que lê um texto e confere duas coisas: frase de mais de N palavras e termo de uma lista fora de parênteses e de comando copiável. (2) O plano que mede texto abre a seção `## Medida de texto`, com as linhas `palavras: <N>`, `termos: <arquivo>` e `tarefas: <T-NNN, ...>` (as tarefas que escrevem texto que o dev lê). (3) A seção `## Textos fixados` lista, uma por linha, as frases que o plano fixa palavra por palavra (`- "<frase>"`), e a validação mede cada uma com o `--medir-texto`: a de 26 palavras (a D10 da 201226) e a com "docblock" solto reprovam, na classe nova `texto-fixado-fora-da-medida`. (4) Toda tarefa de `tarefas:` leva o comando no `verifica`, sobre a saída do que ela escreve (`texto-sem-medida`); assim o defeito aparece na tarefa que o escreve, e o portão do fim só repete o comando. (5) O arquivo de `termos:` existe no git ou está no `escreve` de uma tarefa de que todas as de `tarefas:` dependem, e isso é o "roda antes" (`medida-de-texto-depois`). Tudo isso é opcional: plano sem a seção não muda. A seção, e não um campo do bloco `plano`, porque o validador de hoje reprova campo de bloco que não conhece, e este plano tem de passar nele.
- **D4. O `comunicar` aceita o plano de um dev só.** Sem registro de frente, com exatamente um plano aberto e esse plano com `devs: 1`, a frente é o plano, como já é no `comunicados`. Com `devs` 2 ou mais, ou com dois ou mais planos abertos, ou sem plano aberto, a recusa fica ("sem frente gravada"), porque sem certeza da frente nada se escreve.
- **D5. A tarefa grande demais para um worker avisa.** AVISO `tarefa-grande`, só no `pleno` aberto: 8 ACs ou mais em `refs`, ou 6 caminhos ou mais no `escreve` (mesmo com `justificativa_pleno`). Os limites vêm dos dois casos: a T-2508 tem 9 ACs e a T-2511 tem 6 caminhos, e as outras 12 tarefas do `pleno` da 201226 ficam em 7 ACs ou menos e 5 caminhos ou menos. É aviso, e não FALHA, porque a medida tem dois casos e o teto de 60 respostas depende também do que a tarefa faz.
- **D6. Cada conferência tem dono.** A linha da tabela `NÃO CONFERIDO` de plano com tarefa aberta traz, em `Destino`, um `T-NNN` do plano (a tarefa cujo `verifica` ou `prova` fecha o item) ou a palavra `dono` (o que só o dono confere, como o CI de outro sistema ou ler a tela). Outro destino (um AC, "Fecho item 3", vazio) é FALHA `conferencia-sem-tarefa`. O fechamento segue como é: o item aberto no plano com todas as tarefas concluídas reprova, e a linha `dono` é o que o dono fecha.
- **D7. A regra mora onde os dois runtimes a recebem.** O formato das seções e dos campos fica no `pecas/spec/templates/feature.md` (que chega aos projetos como `spec/_fontes/feature.md`, sinal `spec`, nos dois runtimes) e o catálogo no `erros-de-montagem.md`; a SKILL do `spec` (só no Claude Code, `maquina.json`: `sinal: claude`) traz o resumo e aponta para eles. O validador e o `frentes.sh` são o mesmo script nos dois (`sinal: spec`).
- **D8. Troca sem regressão.** O plano que já está em execução num projeto e que tem teste descoberto passa de AVISO a FALHA no próximo `atualizar`. É o defeito que o aviso mostrava, e a mensagem diz o conserto em uma linha (a tabela do D1). O plano concluído não é conferido. Os planos de hoje do kit não mudam de resultado: o único aberto, este, aplica a regra a si mesmo.
- **D9. Sem código morto.** O caminho de AVISO do `escreve-sem-o-teste` sai do validador (a lista curta de 3 testes e o total ficam, que a FALHA usa), as seis fixtures do aviso viram casos de FALHA, e a linha `(aviso)` sai do catálogo.
- **D10. A linha da 1.7.0.** Nenhum arquivo existente do `escreve` mudou entre o 86a1eac e o HEAD (`git diff --name-only 86a1eac HEAD -- <arquivo>` sai vazio para cada um dos 9 que existem hoje), então os commits sobem por cherry-pick, sem a pasta `docs/plans/`, depois dos da 201226. Nenhuma tarefa toca `maquina.json` nem o `docs/DOCUMENTACAO.md`.

## Histórias

### US-2600 — O plano só aprova com todo teste afetado coberto

Como `dev que monta um plano`, quero que o validador reprove o plano que deixa um teste afetado sem dono nem motivo, para a fase não parar na execução por um teste que eu podia ter visto.

#### AC-2600 — O teste que cita ou importa o `escreve` reprova até ter dono ou motivo próprio

- **Dado** um plano com uma tarefa aberta cujo `escreve` tem o arquivo F, e um teste versionado que cita F (o caminho inteiro, o caminho sem extensão ou a importação), fora do `escreve` de toda tarefa aberta
- **Quando** o dev roda `sh spec/_fontes/verificar-plano.sh <plano>`
- **Então** sai 1 com uma FALHA por tarefa, que diz a tarefa, o teste (até 3 e o total) e o conserto, na classe `escreve-sem-o-teste`
- **E** o teste no `escreve` de uma tarefa aberta, ou com linha própria em `## Testes fora do escreve`, deixa o plano passar
- **E** a nota geral no plano ("os avisos são dispensados") não cala a FALHA, e o motivo repetido ou com menos de 5 palavras reprova
- **E** a regra acha o teste em Python, JavaScript, PHP, Go e shell, pela marca no nome ou pela pasta, e a importação sem extensão, e não acha arquivo de dado (`.txt`, `.json`)

Verificação:
1. `grep -qF 'cobertura-teste-fora-reprova' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (a FALHA, com a mensagem inteira)
2. `grep -qF 'cobertura-motivo-por-teste' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (o teste no escreve e a linha própria passam)
3. `grep -qF 'cobertura-nota-geral-nao-dispensa' pecas/scripts/verificar.test.sh && grep -qF 'cobertura-motivo-repetido-reprova' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
4. `grep -qF 'cobertura-por-linguagem' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (os cinco ecossistemas e o arquivo de dado)

#### AC-2601 — Os casos reais da fase 201226 reprovam, e cada regra tem o seu mutante

- **Dado** os casos reais do `## Comunicados` da 201226 que a regra alcança: o `tests/versao.test.py` contra o `atualizar.py` (T-2513), os três testes contra o `instalar.py` e a ajuda (T-2506) e o `tests/instalar-saida.test.py` contra o `fim.py` (T-2521 e T-2522)
- **Quando** cada caso roda como fixture, com os trechos reais dos testes
- **Então** os três reprovam sem a cobertura, e passam com ela
- **E** o validador com a regra desligada deixa os três passarem, e o harness reprova esse mutante

Verificação:
1. `grep -qF 'cobertura-caso-versao' pecas/scripts/verificar.test.sh && grep -qF 'cobertura-caso-instalar' pecas/scripts/verificar.test.sh && grep -qF 'cobertura-caso-saida-congelada' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
2. `grep -qF 'cobertura-mutante' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`

#### AC-2602 — O teste que cita o texto antigo que a tarefa muda também reprova

- **Dado** a seção `## Textos que mudam` do plano, com `| Tarefa | Texto antigo |`, e um teste versionado que traz esse texto (busca literal) fora do `escreve` da tarefa
- **Quando** o dev roda o validador
- **Então** sai 1 com a FALHA `escreve-sem-o-teste`, que diz o texto e o teste
- **E** o teste no `escreve` ou com linha em `## Testes fora do escreve` passa, e o texto que nenhum teste traz não gera nada

Verificação:
1. `grep -qF 'texto-antigo-em-teste-reprova' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
2. `grep -qF 'texto-antigo-com-motivo-passa' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`

### US-2601 — A divisão de uma tarefa grande não adia o teste

Como `dev que divide uma tarefa de mais de 5 caminhos`, quero que o validador me diga quando a tarefa de testes cai depois do portão que precisa dela, para eu dividir do jeito certo.

#### AC-2603 — O teste coberto só por tarefa de etapa posterior reprova

- **Dado** a tarefa X de código na etapa N, o teste que ela quebra, e a tarefa Y que o escreve na etapa M
- **Quando** o dev roda o validador
- **Então** com M maior que N sai 1 com a FALHA `teste-depois-do-portao`, que diz X, Y, as etapas e as três saídas (mesma tarefa, divisão por assunto, teste antes)
- **E** com M igual ou menor que N, ou com linha em `## Testes fora do escreve`, o plano passa
- **E** o caso da T-2522 (código na etapa 4, teste na etapa 5) reprova como fixture

Verificação:
1. `grep -qF 'cobertura-etapa-posterior-reprova' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
2. `grep -qF 'cobertura-etapa-mesma-passa' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
3. `grep -qF 'cobertura-caso-t2522' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`

### US-2602 — O texto é medido desde o começo

Como `dev que escreve um plano com texto para quem usa o produto`, quero que a frase que o plano fixa e o texto de cada tarefa passem pela mesma medida, para o portão do fim não achar defeito sem dono.

#### AC-2604 — O `--medir-texto` mede frase longa e termo solto

- **Dado** um texto e, opcionalmente, o limite de palavras e o arquivo de termos
- **Quando** o dev roda `sh spec/_fontes/verificar-plano.sh --medir-texto --palavras 25 --termos <arquivo> [<texto>]` (do arquivo ou da entrada padrão)
- **Então** imprime uma linha por frase de mais de 25 palavras e uma por linha com termo da lista fora de parênteses e de comando copiável, e sai 1 se houve alguma
- **E** a frase de 25 palavras e o termo entre parênteses passam, e a de 26 e o termo solto reprovam
- **E** o resultado é o mesmo do `tests/instalar-auditoria/medir.py` num conjunto de casos (a frase de 26 e a de 23 palavras da D10 da 201226, "docblock" solto e entre parênteses, e o comando copiável), no `mawk` e no `awk` do macOS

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

#### AC-2608 — Cada linha do `NÃO CONFERIDO` aponta uma tarefa ou o dono

- **Dado** um plano com tarefa aberta e a tabela `NÃO CONFERIDO`
- **Quando** o dev roda o validador
- **Então** a linha com destino `T-NNN` de uma tarefa do plano, ou `dono`, passa
- **E** a linha com destino de AC, de passo do Fecho, vazio ou de tarefa que não existe sai 1 com a FALHA `conferencia-sem-tarefa`, que diz o item
- **E** o plano com todas as tarefas concluídas e item aberto segue reprovando, como hoje

Verificação:
1. `grep -qF 'conferencia-tarefa-passa' pecas/scripts/verificar.test.sh && grep -qF 'conferencia-dono-passa' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
2. `grep -qF 'conferencia-sem-tarefa-reprova' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
3. `grep -qF 'conferencia-fechado-reprova' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`

### US-2605 — As regras chegam aos projetos, nos dois runtimes, e se aprendem

Como `dev de um projeto com o prumo instalado`, quero que o validador novo e o guia de montar plano cheguem pela instalação e pela atualização, nos dois runtimes, para montar o plano certo de primeira.

#### AC-2609 — A spec ensina a montar o plano certo de primeira

- **Dado** o `feature.md`, o `erros-de-montagem.md` e a SKILL do `spec`
- **Quando** o dev ou o agente monta um plano
- **Então** o `feature.md` diz as quatro seções novas (`## Testes fora do escreve`, `## Textos que mudam`, `## Medida de texto`, `## Textos fixados`), o destino do `NÃO CONFERIDO`, a regra da divisão em código e testes e os dois avisos e FALHAS novos
- **E** o catálogo traz as classes novas (`teste-depois-do-portao`, `texto-fixado-fora-da-medida`, `texto-sem-medida`, `medida-de-texto-depois`, `conferencia-sem-tarefa` e `tarefa-grande`) com a checagem e o caso de cada uma, e a linha do `escreve-sem-o-teste` sem o `(aviso)`
- **E** a SKILL aponta para o `feature.md`, e a regra do `comunicar` com um dev só trocou o `frentes.sh frente <plano>` por "não precisa de registro"

Verificação:
1. `python3 tests/skill-spec.test.py` (o `feature.md` e a SKILL trazem as seções, os destinos e a regra, e cada mutante reprova)
2. `python3 tests/montagem.test.py` (as classes e a checagem de cada uma existem nos casos)
3. `python3 tests/skill-spec.test.py` (a SKILL aponta para o `feature.md` e a linha do `comunicar` mudou)

#### AC-2610 — As regras chegam pelo pacote do npm, nos dois runtimes, e pela atualização

- **Dado** o pacote do npm do HEAD, instalado em projetos de prova com `--runtimes claude`, `--runtimes opencode` e os dois
- **Quando** o validador instalado roda sobre um plano com um teste descoberto, e o `frentes.sh comunicar` roda num plano de um dev só
- **Então** os três projetos recebem o validador com a regra, o `feature.md` e o catálogo novos, e o plano reprova com a FALHA
- **E** o `comunicar` grava o caso sem registro de frente nos três
- **E** o projeto com o validador da versão anterior volta a ter o novo depois do `atualizar --aplicar`

Verificação:
1. `sh tests/montagem-de-plano.test.sh` (os três jogos de runtimes: o validador e os dois arquivos da spec chegam, e a FALHA sai)
2. `sh tests/montagem-de-plano.test.sh` (o `comunicar` sem registro nos três)
3. `sh tests/montagem-de-plano.test.sh` (a atualização do projeto com o validador antigo)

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
  | C-211226-0741 | `instalador/respostas.py` diz `kit.json` solto, e nenhuma tarefa o escreve | Limite declarado: a medida na tarefa (D3) o acha na primeira tarefa de texto |
  | C-211226-0742 | `varredura.py` diz "sobreposto" e o título de `passos.py`, sem tarefa | idem |
  | C-211226-0743 | o desenho das Notas técnicas diverge da D4 | classe `contrato-diverge-do-ac` (juiz), fora de escopo |
  | C-211226-0744 | oito frases com "sobreposto" sem tarefa | idem 0741 |
  | C-211226-0819 | três testes (`instalar.test.py`, `instalar-ajuda.test.py`, `modelos-coerencia.test.py`) fora do `escreve` da T-2506 | D1 (fixture `cobertura-caso-instalar`) |
  | C-211226-0838 | o `fim.py` passa de 80 colunas e o teste a barra, com o código fora do `escreve` da T-2521 | Fora de escopo: o teste exige comportamento do código, que o validador não lê |
  | C-211226-0855 | `tests/instalar-saida.test.py` congela a linha que a T-2521 troca | D1 e D2 (fixtures `cobertura-caso-saida-congelada` e `cobertura-caso-t2522`) |
  | C-211226-1259 | o ALERTA de 26 palavras da D10 e o "docblock" solto em `maquina.json` | D3 (fixtures `texto-fixado-longo-reprova` e `texto-fixado-termo-solto-reprova`) |

- **A etapa do validador.** `etapa[i] = 1` e, a cada passo, `etapa[i] = etapa[dependência] + 1` (cálculo no fim de `validar`). A checagem de cobertura roda depois dele, e lê a etapa de cada tarefa. O caso da T-2522 é a fixture mais curta: tarefa A (`instalador/tela/fim.py`, etapa 1), tarefa B (`tests/instalar-saida.test.py`, depende de A, etapa 2), e o teste cita `instalador/tela/fim.py`.
- **A FALHA vem antes do resumo.** Hoje o `confere_escreve_sem_teste` só roda com `nerros == 0`, porque só produz aviso. Como FALHA, ele roda antes do resumo e entra em `erros`.
- **O molde do harness.** `pecas/scripts/verificar.test.sh` monta cada caso com `mg_novo` e `mg_conf` e a árvore de um repositório de prova; os casos `escreve-sem-o-teste*` do bloco `mg_` são os seis que a T-2601 reescreve.
- **A porta npm.** O molde do `tests/montagem-de-plano.test.sh` é o `tests/portas.test.sh`: clone do HEAD com os motores do working tree por cima, `npm pack`, e o `npm exec --offline` do tarball.
- **Os riscos.**
  1. **Ruído.** A importação por pasta e nome pode achar teste que só tem o mesmo nome. O custo é uma linha de motivo, e o juiz de coerência confere se o motivo é verdadeiro.
  2. **Esta fase se aplica a si mesma.** Depois da T-2601, o validador confere este plano, e a tabela `## Testes fora do escreve` abaixo foi montada com o casamento mais largo que a regra pede. Se o executor achar mais testes, a parada vira uma emenda, e é o que a regra existe para mostrar.
  3. **O caminho crítico é de 8 etapas,** porque as sete tarefas do validador escrevem o mesmo arquivo (`pecas/scripts/verificar-plano.sh`) e se encadeiam.
  4. **O awk.** O CI roda `mawk` (Ubuntu) e o `awk` do macOS, e a máquina de prova só tem um: o `NÃO CONFERIDO` mantém o item com o `dono`.
  5. **Plano em execução num projeto atualizado** pode passar a ter FALHA (D8): a mensagem diz o conserto.
- **Como se contou cada número.** 9 casos: `grep -c 'MONTAGEM' docs/plans/201226-instalador-sem-duvida.md`. 24 tarefas e 14 do `pleno` da 201226, 9 ACs da T-2508, 6 caminhos da T-2511 e 7 ACs da T-2506: o bloco `plano` da 201226, campo `refs` e `escreve`, contados por script. 16 testes que citam o `ATUALIZAR.md`: a busca do casamento (a lista de D1) sobre `git ls-files`. 9 arquivos do `escreve` que existem: a verificação 1 do AC-2611.

## Suposições

| ID | Suposição | Status | Resolução |
|---|---|---|---|
| ASM-2600 | Os cinco ecossistemas da fixture (Python, JavaScript, PHP, Go e shell) bastam para provar que a regra não supõe linguagem | aberta | T-2601, o caso `cobertura-por-linguagem` |
| ASM-2601 | O `awk` do macOS e o `mawk` leem as seções novas e contam as palavras como o `medir.py` | aberta | T-2604 e o CI (item do `NÃO CONFERIDO`) |
| ASM-2602 | O OpenCode lê a SKILL do `spec` instalada em `.claude/skills/` | aberta | `dono`, no item do `NÃO CONFERIDO`; o `feature.md` e o validador chegam nos dois (T-2609) |

## Perguntas em aberto

- nenhuma.

## Grafo de execução

```plano
limite: 3
devs: 1
justificativa: 11 tarefas; o `comunicar` e a regra do teste afetado abrem em paralelo (arquivos que não se cruzam); as outras seis regras do validador escrevem o mesmo arquivo e se encadeiam, uma por etapa, e por isso o caminho crítico é de 8 etapas; a spec, a prova pela porta npm e o rascunho do CHANGELOG esperam as regras e rodam juntos na última etapa

### T-2600 — O `comunicar` aceita o plano de um dev só [pendente]
- refs: AC-2606
- depende: -
- escreve: pecas/scripts/frentes/comunicados.sh, pecas/scripts/frentes/frentes.test.sh
- possui: -
- le: -
- contexto: a D4; pecas/scripts/frentes/comunicados.sh (o bloco `comunicados` que já aceita um plano aberto de um dev, com `contar_abertas`, e o bloco `comunicar`, que chama `sessao_ler || {`); pecas/scripts/frentes/frentes.test.sh (os casos `comunicar-um-dev`, `comunicar-sem-frente` e `comunicados-um-dev`: o molde e o que não pode mudar)
- prova: ANTES, `frentes.sh comunicar todas "x"` num plano aberto com `devs: 1` e sem registro de frente sai 1 com "sem frente gravada"; DEPOIS, grava a entrada direto sob `## Comunicados`, sem subseção, e sai 0 com o id; com `devs: 2`, com dois planos abertos ou sem plano aberto, sai 1 com "sem frente gravada" e o plano fica como estava
- verifica: sh pecas/scripts/frentes/frentes.test.sh
- executor: pleno
- decidir: código não lido: o `comunicados.sh` (`contar_abertas`, `sessao_ler` e `ler_casos`), para a frente implícita reaproveitar a contagem de planos abertos sem abrir um segundo caminho que invente frente

### T-2601 — O teste afetado reprova o plano [pendente]
- refs: AC-2600, AC-2601
- depende: -
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh
- possui: ContratoCobertura
- le: -
- contexto: a D1, a D9 e a tabela dos nove casos nas Notas técnicas; pecas/scripts/verificar-plano.sh (as funções `ache_caminho` e `confere_escreve_sem_teste`, e a chamada dela no `END`: só roda com `nerros == 0`; o molde de leitura da tabela `NÃO CONFERIDO`, `nc_celulas` e `nc_sep`); pecas/scripts/verificar.test.sh (os casos `escreve-sem-o-teste*` do bloco `mg_`, que viram FALHA, e os auxiliares `mg_novo` e `mg_conf`); trechos reais dos casos: `git show e369b6e:tests/versao.test.py` (a conferência do `atualizar.py`), `git show 61ef077:tests/instalar-ajuda.test.py` e `git show 61ef077:tests/modelos-coerencia.test.py`
- prova: ANTES, o teste que cita o `escreve` só gera AVISO e a nota do plano o dispensa; DEPOIS, sai 1 com a FALHA `escreve-sem-o-teste` (tarefa, até 3 testes e o total, e o conserto), a regra acha o teste pelo caminho, pelo caminho sem extensão e pela importação em Python, JavaScript, PHP, Go e shell, a linha própria da tabela `## Testes fora do escreve` e o `escreve` cobrem, a nota geral não cobre, o motivo repetido ou curto reprova, e os três casos reais reprovam e passam com a cobertura; o validador com a regra desligada deixa os casos passarem, e o harness reprova esse mutante
- verifica: sh pecas/scripts/verificar.test.sh && python3 tests/montagem.test.py && sh pecas/scripts/verificar-plano.sh docs/plans/211226-montagem-de-plano.md
- executor: pleno
- decidir: pergunta: achar a importação pelo caminho sem extensão com os três separadores (`/`, `.` e `\`) | pela pasta e o nome sem extensão na mesma linha de uma palavra de importação

### T-2602 — O teste não pode ficar para depois do portão [pendente]
- refs: AC-2603, AC-2601
- depende: T-2601
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh
- possui: -
- le: -
- contexto: a D2 e o caso C-211226-0855; a função de cobertura que a T-2601 escreveu no `pecas/scripts/verificar-plano.sh` (onde ela lê quem cobre cada teste) e o vetor `etapa[]`, calculado antes dela; o caso `cobertura-caso-saida-congelada`, da T-2601
- prova: ANTES, o teste que só a tarefa de etapa posterior escreve passa como coberto; DEPOIS, sai 1 com a FALHA `teste-depois-do-portao`, que diz a tarefa que quebra, a que cobre, as duas etapas e as três saídas; com a mesma etapa ou anterior, ou com linha própria, passa; o caso da T-2522 (código na etapa 1, teste na etapa 2 da fixture) reprova
- verifica: sh pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar-plano.sh docs/plans/211226-montagem-de-plano.md
- executor: pleno
- decidir: código não lido: o laço de cobertura e o cálculo de etapas do `verificar-plano.sh`, para ler a etapa de cada tarefa depois de calculada e sem mudar a ordem das mensagens

### T-2603 — O texto antigo que um teste congela [pendente]
- refs: AC-2602
- depende: T-2602
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh
- possui: -
- le: -
- contexto: a D1 e a E11 da Emenda 3 da 201226 (a busca do texto que a tarefa muda); a tabela `## Testes fora do escreve` e a função de cobertura da T-2601; o molde de leitura de tabela do `NÃO CONFERIDO`
- prova: ANTES, o teste que traz o texto que a tarefa troca só aparece se também citar o arquivo; DEPOIS, a seção `## Textos que mudam` (`| Tarefa | Texto antigo |`) faz o validador procurar o texto, literal, nos testes versionados, e o teste fora do `escreve` e sem linha própria reprova (`escreve-sem-o-teste`, com o texto na mensagem); com o teste no `escreve`, com linha própria ou sem teste que traga o texto, passa
- verifica: sh pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar-plano.sh docs/plans/211226-montagem-de-plano.md
- executor: pleno
- decidir: pergunta: procurar o texto com `git grep -F` por tarefa | no texto de cada teste, já lido pela cobertura

### T-2604 — A medida de texto no validador [pendente]
- refs: AC-2604
- depende: T-2603
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh, tests/texto-medida.test.py
- possui: ContratoMedidaTexto
- le: -
- contexto: a D3, itens 1; tests/instalar-auditoria/medir.py (as funções `termos_soltos`, `frases_longas`, `_palavras`, `_fora_dos_parenteses` e `_sem_comando`: a definição da medida, que a nova repete) e tests/instalar-auditoria/termos.txt (a lista de termos e o formato); o `verificar-plano.sh` (como os modos `--dados` e `--ids` entram no `case` do começo)
- prova: ANTES, o validador não mede texto; DEPOIS, `--medir-texto --palavras N --termos <arquivo>` lê um arquivo ou a entrada padrão e imprime uma linha por frase de mais de N palavras e uma por linha com termo solto, e sai 1 se houve alguma; a de 25 palavras passa e a de 26 reprova, o termo entre parênteses passa e o solto reprova, o comando copiável não conta; o teste Python compara o resultado com o do `medir.py`, caso a caso (a frase de 26 palavras do ALERTA e a de 23 da D10 da 201226, "docblock" solto e entre parênteses)
- verifica: python3 tests/texto-medida.test.py && sh pecas/scripts/verificar.test.sh
- executor: pleno
- decidir: portabilidade: a contagem de palavras e a leitura de parênteses e de crases em awk POSIX (o `mawk` do Ubuntu e o `awk` do macOS), com o mesmo resultado do `medir.py`

### T-2605 — O plano mede a frase fixada e a tarefa de texto [pendente]
- refs: AC-2605
- depende: T-2604
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh
- possui: ContratoSecoesDeTexto
- le: -
- contexto: a D3, itens 2 a 5; a leitura da seção `NÃO CONFERIDO` no `verificar-plano.sh` (como uma seção de nível qualquer entra por título e guarda as linhas) e o `--medir-texto` da T-2604; o caso real: a frase da D10 da 201226 (ALERTA) com 26 palavras e a com 23, e a descrição do `verificar-comentarios` com "docblock" solto (`git show e369b6e:docs/plans/201226-instalador-sem-duvida.md`, a D10 e a E13)
- prova: ANTES, a frase que o plano fixa nunca passa pela medida; DEPOIS, as seções `## Medida de texto` (`palavras:`, `termos:` e `tarefas:`) e `## Textos fixados` fazem o validador medir cada frase (a de 26 palavras e a com "docblock" solto reprovam em `texto-fixado-fora-da-medida`, a de 23 passa), exigir o `--medir-texto` no `verifica` das tarefas de `tarefas:` (`texto-sem-medida`) e exigir que o arquivo de termos exista no git ou seja escrito por tarefa de que todas dependem (`medida-de-texto-depois`); o plano sem as seções não muda
- verifica: sh pecas/scripts/verificar.test.sh
- executor: pleno
- decidir: pergunta: ler as seções novas no mesmo passo que lê a tabela `NÃO CONFERIDO` | num passo próprio

### T-2606 — A tarefa grande demais avisa [pendente]
- refs: AC-2607
- depende: T-2605
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh
- possui: -
- le: -
- contexto: a D5; no `verificar-plano.sh`, o bloco do degrau (a contagem de caminhos do `pleno`, `nw[i] > 5`, e o `justificativa_pleno`) e o molde `aviso_classe`; no `verificar.test.sh`, os casos `degrau-*` e um `mg_` de aviso como molde; os números reais: T-2508 com 9 ACs, T-2511 com 6 caminhos, T-2506 com 7 ACs e 5 caminhos
- prova: ANTES, a tarefa de 9 ACs ou de 6 caminhos não avisa; DEPOIS, o `pleno` aberto com 8 ACs ou mais em `refs`, ou com 6 caminhos ou mais, dá `AVISO` na classe `tarefa-grande`; 7 ACs e 5 caminhos, e o `mecanico`, não avisam; o grafo da 201226, com as tarefas abertas, avisa só a T-2508 e a T-2511
- verifica: sh pecas/scripts/verificar.test.sh
- executor: mecanico

### T-2607 — Cada conferência tem dono [pendente]
- refs: AC-2608
- depende: T-2606
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh
- possui: -
- le: -
- contexto: a D6; no `verificar-plano.sh`, as funções `nc_celulas`, `nc_sep` e `nc_confere` (o fechamento, que fica como está) e a chamada, que só roda com todas as tarefas concluídas; o `verificar.test.sh`: os casos do `NÃO CONFERIDO` como molde
- prova: ANTES, o destino da linha do `NÃO CONFERIDO` é livre; DEPOIS, num plano com tarefa aberta, a linha com `T-NNN` de uma tarefa do plano ou `dono` passa, e a de AC, de passo do Fecho, vazia ou de tarefa que não existe reprova (`conferencia-sem-tarefa`, dizendo o item); o plano concluído com item aberto segue reprovando
- verifica: sh pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar-plano.sh docs/plans/211226-montagem-de-plano.md
- executor: mecanico

### T-2608 — A spec ensina a montar o plano certo de primeira [pendente]
- refs: AC-2609
- depende: T-2607
- motivo_depende: a spec descreve o validador inteiro e só fica verdadeira depois da última regra dele
- escreve: pecas/spec/SKILL.md, pecas/spec/templates/feature.md, pecas/spec/templates/erros-de-montagem.md, tests/skill-spec.test.py, tests/montagem.test.py
- possui: -
- le: ContratoCobertura, ContratoMedidaTexto, ContratoSecoesDeTexto
- contexto: a D7, as decisões D1 a D6 e as classes novas; pecas/spec/templates/feature.md (a tabela de campos e a parte de `NÃO CONFERIDO`: onde as quatro seções e o destino entram); pecas/spec/SKILL.md (as partes TASKS, "Erro de montagem" e a linha de `devs: 1` com `frentes.sh frente <plano>`); pecas/spec/templates/erros-de-montagem.md (a linha do `escreve-sem-o-teste` e o formato de uma classe); tests/skill-spec.test.py e tests/montagem.test.py (o que cada um exige: a lista `CLASSES` e os mutantes)
- prova: ANTES, o guia não diz as seções novas nem a divisão certa; DEPOIS, o `feature.md` traz as quatro seções, o destino do `NÃO CONFERIDO`, a regra da divisão em código e testes e os dois avisos e as FALHAS, o catálogo traz as seis classes novas com a checagem e o caso de cada uma (e o `escreve-sem-o-teste` sem o `(aviso)`), e a SKILL aponta para o `feature.md` e diz que o `comunicar` com um dev só não pede registro; os dois testes exigem isso, e cada mutante os reprova
- verifica: python3 tests/skill-spec.test.py && python3 tests/montagem.test.py && python3 tests/juiz-regra.test.py && python3 tests/agentes.test.py && python3 tests/doc-ambiente.test.py && python3 tests/manifesto.test.py && sh pecas/scripts/verificar.test.sh
- executor: pleno
- decidir: código não lido: o `tests/skill-spec.test.py` e o `tests/juiz-regra.test.py` (as frases e as seções que eles exigem da SKILL e do `feature.md`), para as seções novas não tirarem nada que eles pedem

### T-2609 — A prova pela porta npm, nos dois runtimes [pendente]
- refs: AC-2610
- depende: T-2607
- motivo_depende: a prova pelo pacote roda o validador inteiro e só passa depois da última regra dele
- escreve: tests/montagem-de-plano.test.sh
- possui: -
- le: ContratoCobertura
- contexto: tests/portas.test.sh (o clone do HEAD com os motores por cima, `npm pack` e o `npm exec --offline` do tarball: o molde); tests/atualizacao-pacote.test.sh (o `atualizar --aplicar` do projeto com peça antiga); a D7 e a D8; o `instalar.py` com `--runtimes` e os binários falsos `PRUMO_CLAUDE` e `PRUMO_OPENCODE`
- prova: ANTES, nenhum teste prova que o validador novo e a spec chegam pelo pacote; DEPOIS, o teste empacota o HEAD, instala em três projetos (`--runtimes claude`, `--runtimes opencode` e os dois), confere o `spec/_fontes/verificar-plano.sh`, o `feature.md` e o catálogo novos nos três, roda o validador instalado sobre um plano com teste descoberto (sai 1 com a FALHA) e sobre o mesmo plano com a linha própria (sai 0), roda o `comunicar` de um dev só sem registro, e atualiza um projeto cujo validador é o antigo e o confere igual ao do pacote
- verifica: sh tests/montagem-de-plano.test.sh
- executor: pleno
- decidir: portabilidade: o pacote do npm offline e o projeto de prova nos dois runtimes, com os binários falsos, a partir do `tests/portas.test.sh`

### T-2610 — O rascunho do CHANGELOG da 1.7.0 [pendente]
- refs: AC-2611
- depende: T-2607, T-2600
- motivo_depende: o rascunho conta o que as dez tarefas anteriores entregaram, e nenhuma delas deixa arquivo que ele leia
- escreve: docs/plans/211226-montagem-de-plano/changelog-1.7.0.md
- possui: -
- le: -
- contexto: docs/plans/201226-instalador-sem-duvida/changelog-1.7.0.md (o formato: o título `## v1.7.0`, o aviso de rascunho e uma entrada por mudança, com **Mudança de comportamento** quando há); as ACs deste plano
- prova: ANTES, a mudança do `escreve-sem-o-teste` de aviso para FALHA e as seções novas não têm entrada; DEPOIS, o rascunho traz uma entrada por regra (o teste afetado, a divisão, a medida de texto, o `comunicar`, o aviso da tarefa grande e o dono de cada conferência), cada uma com a mudança de comportamento dita em linguagem simples, e o `CHANGELOG.md` real não mudou
- verifica: test -s docs/plans/211226-montagem-de-plano/changelog-1.7.0.md && git diff --quiet HEAD -- CHANGELOG.md
- executor: mecanico
```

## Testes fora do escreve

| Tarefa | Teste | Motivo |
|---|---|---|
| T-2601, T-2602, T-2603, T-2604, T-2605, T-2606, T-2607 | tests/atualizar-caracterizacao.test.py | usa o caminho do validador só para criar um validador falso de duas linhas no kit de prova, e não roda o validador real |
| T-2601, T-2602, T-2603, T-2604, T-2605, T-2606, T-2607 | tests/empacotamento.test.sh | só confere que o verificar.test.sh está na lista de arquivos do pacote, e as tarefas não mudam o nome nem o lugar dele |
| T-2601, T-2602, T-2603, T-2604, T-2605, T-2606, T-2607 | tests/montagem.test.py | procura nos dois arquivos o nome de cada caso do catálogo, e as tarefas mantêm esses nomes; o catálogo muda na T-2608 |
| T-2605, T-2606, T-2607 | tests/texto-medida.test.py | roda só o comando --medir-texto sobre frases soltas, e estas tarefas não mudam esse comando |
| T-2608 | tests/agentes.test.py | só procura a linha Orçamento: na SKILL e no roteamento, e a tarefa só acrescenta texto à SKILL |
| T-2608 | tests/atualizar.test.py | usa a SKILL só como peça do manifesto e como arquivo que o projeto edita, e qualquer conteúdo serve a ele |
| T-2608 | tests/doc-ambiente.test.py | procura na SKILL as frases do commit com a tarefa, e a tarefa não mexe nelas |
| T-2608 | tests/instalar.test.py | acrescenta uma linha à SKILL num clone do kit para provar que o kit sujo é recusado, e qualquer conteúdo serve |
| T-2608 | tests/juiz-regra.test.py | lê da SKILL as seções que dão as regras do painel e cita os outros dois testes só em comentário, e a tarefa só acrescenta parágrafos |
| T-2608 | tests/manifesto.test.py | só confere o par de origem e destino do feature.md na lista de peças, e a tarefa não muda o par |

## Rollback

- Reverter os commits da fase na ordem inversa. Nada do que o plano escreve fica nos projetos além das peças que a atualização copia: o validador, o `frentes.sh` e os modelos. Reverter o commit da T-2601 devolve o aviso `escreve-sem-o-teste` e a nota que o dispensa; reverter a T-2600 devolve a recusa do `comunicar` no plano de um dev só.
- Cada tarefa tem o seu commit e se reverte sozinha, menos as seis do validador, que se revertem da última para a primeira porque escrevem o mesmo arquivo.
- Nenhum código fica morto: o caminho de aviso do `escreve-sem-o-teste` e a linha `(aviso)` do catálogo saem na T-2601 e na T-2608.

## Fecho

No fim da fase:

1. `sh testar.sh` verde como portão, com a contagem de harnesses e os dois testes novos (`tests/texto-medida.test.py` e `tests/montagem-de-plano.test.sh`).
2. `sh pecas/scripts/verificar-plano.sh docs/plans/211226-montagem-de-plano.md` sem FALHA com o validador novo: o plano passa nas regras que ele mesmo criou.
3. A porta npm, nos dois runtimes: `sh tests/montagem-de-plano.test.sh` (T-2609) e, com a máquina de prova, o `npm pack --ignore-scripts=false` do HEAD e o `npx --yes --package=<tgz> prumo instalar` nos três jogos de runtimes, com o `HOME` de prova, rodando o validador instalado sobre um plano com teste descoberto.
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

Nenhuma rodada ainda. O plano espera na fila: antes da aprovação, 1 juiz de direção (coerência e execução), conforme `pecas/spec/templates/juiz.md`.
