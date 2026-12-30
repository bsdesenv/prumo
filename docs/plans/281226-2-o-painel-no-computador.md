# O painel no computador, em todos os cenários

> 28/12/2026 · kit `prumo` · arquivo vivo · status: concluído · devs: 1 ·
> Executa a entrega 1 do desenho [251226-2](251226-2-o-painel-no-readme.md): o porquê, as telas e as decisões P1 a P18 estão lá.
> Lema: o plano dita, o painel lê; e o que ele não sabe, ele diz.
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado.

pode sair: sim — é a 1.12.0, com o aval do dono de 30/12/2026.

## Contexto

Quem conduz agentes hoje lê o estado do trabalho em cinco lugares: o plano, a spec, o git, os recados entre frentes e a configuração do assistente. O desenho 251226-2 junta tudo numa leitura só, e o protótipo dele já lê e já desenha. O que ele não faz é valer em todo cenário: com os planos só na máquina, que é o Recomendado, a tarefa aparece concluída sem hora, sem autor e sem commit; com um dev só, o cartão diz "Frente 1 · Frente 1"; numa segunda pasta de trabalho, não acha plano nenhum; e a tela Ambiente mostra um terço do que há.

Este plano leva o protótipo a peça do kit, com os cenários cobertos por teste. Não sobe nada a servidor nenhum: a entrega 2 tem plano próprio.

O protótipo saiu da pasta no fecho (T-3520) e fica no histórico do git, em `docs/plans/281226-2-o-painel-no-computador/prototipo/` do commit 77bc57c:

- `leitor.py`: lê um projeto e devolve o objeto. Provado contra o validador em 75 de 75 planos deste repositório.
- `gerar.py`: desenha o README, as telas e os SVG a partir do objeto. Aprovado pelo dono em 25/12/2026, no claro, no escuro e no celular.
- `larguras.json` e `fontes/`: a medida das letras e a Hanken Grotesk recortada, com a licença OFL.

## Fora de escopo

- O servidor: o branch `prumo-painel`, o bloco no README do projeto, a pergunta e a varredura no envio. É a entrega 2 do desenho. **O que se perde sem ela:** o que o outro dev está fazendo agora só se vê no computador dele; aqui aparece o que ele já enviou, e a tela diz isso (AC-3519).
- O furo das chaves no envio do ambiente: é o plano [281226-3](281226-3-o-segredo-nao-sobe.md).
- Página com busca e filtro, e qualquer jeito de mudar plano, spec ou código pelo painel.
- A trava safety-net: não muda (D10).

## Decisões

- **D1. O código é um pacote só, que se copia inteiro.** `instalador/painel/` importa a biblioteca padrão e a si mesmo, por import relativo, e nada mais do kit. A cópia que os gatilhos rodam, `<comum>/prumo/painel/codigo`, tem quatro coisas: `__main__.py`, que chama o `painel.gatilho`; `painel/`, o pacote; `verificar-plano.sh`; e `versao.json`. Roda com `python3 -I`, sem `npx` e sem o resto do kit. Nenhum módulo passa de 600 linhas.
- **D2. O Retrato é o contrato.** `contrato.py` diz cada campo, com o tipo e a fonte. Quem lê devolve pedaços dele; quem desenha só conhece ele. O `--json` é ele, sem tradução.
- **D3. Faixa, e não frente.** O plano traz `frentes`, sempre com pelo menos uma. Com `devs: 1`, há uma só, com `n` nulo e o nome da pessoa. Quem desenha não pergunta quantos devs há: pede o nome da faixa a `contrato.nome_da_faixa`, que é o único lugar que sabe a diferença.
- **D4. Onde cada coisa mora.** `<comum>` é o `git rev-parse --git-common-dir`, e `<gitdir>`, o `--git-dir` da pasta de trabalho. Em `<comum>/prumo/fatos` ficam os fatos, ao lado do `mapa`. Em `<comum>/prumo/painel`: `codigo/`, `lidos.json` (o que já se leu dos planos), `consumo.json`, `erro.txt`, `trava` e `pedido`. Em `<gitdir>/prumo/painel`: `README.md`, `telas/` e `img/`, um conjunto por pasta de trabalho. Nada na pasta do projeto, e nada para ignorar. Painel ligado quer dizer que existe `codigo/__main__.py`. Sem git, ou num projeto sem o prumo, o comando só imprime e diz por quê. Todos esses caminhos saem do Lugar: mudar um é mudar uma linha.
- **D5. Os fatos são poucos e só se somam.** Uma linha por fato, em JSON: `comeca` (a tarefa foi entregue a um agente) e `muda` (a leitura viu o estado mudar, com a hora em que o plano foi salvo). Os campos são `tipo`, `quando`, `plano`, `tarefa`, `agente` e `estado`, e nenhum texto entra. O que o git já sabe não se anota.
- **D6. O redesenho é um processo solto, um só por vez, e não vai à rede.** Quem chega grava o `pedido` e tenta a `trava` (`fcntl.flock`, sem esperar), a mesma do `prumo painel`. Quem a tem tira o pedido, desenha numa pasta temporária própria, troca, solta a trava e, se há pedido novo, faz de novo. Processo morto não a segura. Ele espera terminar o gancho que o chamou, para ler o que o gancho gravou. O prazo é de 20 s. Uma falha vai ao `erro.txt` com o tipo do erro e o lugar no código, sem a mensagem, que pode trazer endereço ou texto dos outros. A próxima chamada de `prumo painel` a mostra e, se der certo, a tira. Só o comando busca no servidor, e toda tela diz a hora da última busca.
- **D7. Três avisos finos e uma porta.** As peças que o projeto ganha só veem se o painel está ligado, soltam a cópia com o que receberam e voltam: `spec/_fontes/hooks/aviso-painel`, `.claude/hooks/aviso-painel.sh` e `.opencode/plugins/aviso-painel.js`. A lógica mora no `gatilho.py` da cópia. Elas saem 0 sempre, não imprimem nada, não mudam o pedido e não lançam erro. A tarefa entregue se conhece por uma linha: o roteiro do kit passa a mandar o pedido ao executor abrir com `Tarefa: T-NNN`, e o gatilho lê só ela, como a trava-pleno já lê a `Decidir:`. Sem a linha, ele redesenha e não anota nada. O nome segue o kit, em que aviso é a peça que nunca barra. Nos ganchos do git, é uma linha logo depois do cabeçalho, antes de qualquer `exit`, com o número do processo do gancho: dois dos três já usam `trap ... EXIT`, e um segundo apagaria o primeiro.
- **D8. O consumo se mede a pedido.** `prumo painel consumo` mede os últimos 7 dias, mostra e guarda. A tela Ambiente mostra o guardado, com o dia da medida, ou diz como medir. Ele lê todas as conversas da pessoa (13 s no maior projeto medido), e por isso nem o redesenho nem as outras telas o chamam.
- **D9. O terminal não tem cor quando ninguém vê cor.** Vale o `NO_COLOR`, a saída que não é terminal e a largura da janela, como no resto do kit. Ele traz as oito telas: quem só tem o terminal lê o mesmo estado.
- **D10. A trava safety-net não muda.** Decisão do dono, de 28/12/2026. Nenhuma tarefa toca em `pecas/claude/hooks/safety-net.sh`, `pecas/claude/hooks/guarda/`, `pecas/opencode/plugins/safety-net.js`, no teste dele, em `tests/guarda/` nem em `tests/guarda-*.test.py`. Em `pecas/claude/settings.json` e `maquina.json`, só entram linhas. A AC-3523 confere contra o commit 75c817f, que é o da 1.11.0.
- **D11. Nada da pasta do projeto é executado.** O validador e o medidor que o painel roda são os do pacote, e nos gatilhos o validador é o da cópia; o projeto só é lido. Por isso não há leitor de reserva para o projeto com validador antigo. De fora, só `git`, `sh` e `python3`, com lista de argumentos, prazo e as variáveis do git limpas.
- **D12. A cópia velha para e avisa.** Se a `versao` do `spec/_fontes/kit.json` é maior que a do `versao.json`, o redesenho não desenha: põe no topo do README a frase e o comando que o trazem de volta. Igual ou menor, segue. O `prumo painel` e o `prumo atualizar` trocam a cópia.
- **D13. O redesenho refaz até duas pastas.** A do acontecimento e a principal, cada uma só se já tem README: quem deixa um agente em outra pasta de trabalho vê no painel da principal o que ele faz.
- **D14. A configuração aparece pelo nome, nunca pelo valor.** Do servidor MCP, o nome, o programa (o último pedaço do primeiro item do comando) ou o host. Da permissão, a contagem por lista; literais, só os arquivos protegidos que vêm do kit. Do gancho que o projeto somou, só o nome do arquivo que ele chama, ou "comando deste projeto". O `settings.local.json` só é contado. A pasta pessoal do assistente não é lida, e a tela diz "só o deste projeto".

## Limites aceitos

- Quem altera de propósito a cópia do código em `.git/prumo/painel/codigo` faz o painel rodar outra coisa. A trava não vigia essa pasta, como já não vigia a `.git/hooks` nem a `spec/_fontes/hooks`.
- Um `.git` em que outra pessoa do computador escreve, ou um link plantado nele, já é um problema antes do painel.
- A tarefa entregue que outra trava recusa em seguida fica em "agora" até o "sem notícia desde".
- Quem trabalha à mão, sem os ganchos do git e sem assistente, só vê o README mudar com o comando. A tela diz a hora da leitura.

## Para quem executa

Vale para todas as tarefas, e o `contexto` de cada uma aponta para cá.

- Leia antes: esta seção, as Decisões, os Contratos, os AC dos `refs` com a `Verificação:` deles e, no desenho `docs/plans/251226-2-o-painel-no-readme.md`, a tabela "Os cenários" e as decisões P citadas no `contexto`.
- O nome de cada caso de teste é o texto do `grep -qF -e` do AC, letra por letra. A tarefa escreve só os casos que os AC dos `refs` põem no arquivo de teste do `escreve` dela, e passa o `verifica`. A `Verificação:` inteira de um AC fecha na última tarefa que o cita: caso em arquivo de outra tarefa não é seu.
- Portar é trazer a função do protótipo e mudar o que o `contexto` manda. Fica de fora o que o painel não usa: opção morta, função sem chamada, comentário que conta a história do código.
- Python 3.8 ou mais novo, só com a biblioteca padrão. Confira a sintaxe com `ast.parse(texto, feature_version=(3, 8))`, e não use `str.removeprefix`, `dict | dict`, `list[str]` em anotação nem `functools.cache`.
- O git se chama só pelo `Repo.rodar`; os outros programas, com lista de argumentos e prazo. Nunca um arquivo da pasta do projeto (D11).
- Os caminhos da D10 não se tocam, nem para um teste passar: se um deles reprova, pare e reporte.
- Em `pecas/claude/settings.json` e `maquina.json`, a entrada nova entra antes da última da lista. No fim, a última linha antiga ganharia uma vírgula, e a AC-3523 cobra que nenhuma linha saia.
- Os testes usam a banca de `tests/painel/banca.py`, com `montar(m, cenario)`: nada lê nem grava a casa de quem os roda.

## Histórias

### US-3500 — Ver o fluxo do meu projeto num lugar só

Como quem conduz agentes, quero ver de relance planos, tarefas, frentes, mensagens e o estado do projeto, para saber o que está andando e quem espera por quem.

#### AC-3500 — O estado de cada tarefa sai do dono dele

- **Dado** um plano com tarefas pendentes, em andamento e concluídas
- **Quando** `verificar-plano.sh --dados` roda
- **Então** cada linha `tarefa` traz o estado na última coluna
- **E** as oito primeiras colunas não mudam

Verificação:
1. `grep -qF -e 'o --dados diz o estado de cada tarefa na última coluna' pecas/scripts/verificar.test.sh && sh testar.sh pecas/scripts/verificar.test.sh`
2. `grep -qF -e 'o --dados guarda as oito colunas de antes' pecas/scripts/verificar.test.sh && sh testar.sh pecas/scripts/verificar.test.sh`

#### AC-3501 — Um dev só

- **Dado** um plano com `devs: 1`
- **Quando** o painel é desenhado e impresso
- **Então** a pessoa aparece pelo nome, com as tarefas dela
- **E** nenhuma saída diz "Frente 1" nem conta frentes

Verificação:
1. `grep -qF -e 'um dev só: a pessoa aparece pelo nome' tests/painel-cenarios.test.py && sh testar.sh tests/painel-cenarios.test.py`
2. `grep -qF -e 'um dev só: nenhuma saída fala em frente 1' tests/painel-cenarios.test.py && sh testar.sh tests/painel-cenarios.test.py`

#### AC-3502 — Quantos devs o plano tiver

- **Dado** planos com 2, 3 e 7 frentes
- **Quando** o painel é desenhado e impresso
- **Então** cada frente tem a sua faixa, e nenhuma some
- **E** nada fica por cima de nada

Verificação:
1. `grep -qF -e '2, 3 e 7 frentes: uma faixa para cada, no desenho e no terminal' tests/painel-cenarios.test.py && sh testar.sh tests/painel-cenarios.test.py`
2. `grep -qF -e 'com 1, 2, 3 e 7 faixas nenhuma caixa cruza outra' tests/painel-cartoes.test.py && sh testar.sh tests/painel-cartoes.test.py`

#### AC-3503 — Hoje sozinho, amanhã com outro dev

- **Dado** um plano de um dev, com uma tarefa concluída que tem hora, autor e commit
- **Quando** o plano passa a `devs: 2` e o painel é lido de novo, com outro plano de um dev aberto ao lado
- **Então** aparecem as duas frentes no primeiro plano e a pessoa no segundo, sem comando nem configuração
- **E** a tarefa concluída guarda a hora, o autor e o commit

Verificação:
1. `grep -qF -e 'de um dev para dois: cada plano aparece do seu jeito' tests/painel-cenarios.test.py && sh testar.sh tests/painel-cenarios.test.py`
2. `grep -qF -e 'de um dev para dois: o que já foi feito guarda hora, autor e commit' tests/painel-cenarios.test.py && sh testar.sh tests/painel-cenarios.test.py`

#### AC-3504 — Os planos com o projeto

- **Dado** planos versionados no git do projeto, e outro dev que enviou a tarefa dele
- **Quando** `prumo painel` roda, que é quem busca no servidor
- **Então** mostra a hora, o autor e o commit de cada tarefa, a do outro dev também
- **E** a pasta, o índice e o branch não mudam

Verificação:
1. `grep -qF -e 'com o projeto: hora, autor e commit, os do outro dev também' tests/painel-cenarios.test.py && sh testar.sh tests/painel-cenarios.test.py`
2. `grep -qF -e 'com o projeto: a busca não mexe na pasta, no índice nem no branch' tests/painel-cenarios.test.py && sh testar.sh tests/painel-cenarios.test.py`

#### AC-3505 — Os planos só na máquina

- **Dado** planos que o git ignora, uma tarefa entregue a um agente, commitada com `PRUMO_TAREFA` e marcada concluída
- **Quando** o painel é lido
- **Então** mostra quando ela começou, quando terminou, quem fez e o commit
- **E** a tarefa concluída sem commit traz a hora com a marca "anotado nesta máquina"

Verificação:
1. `grep -qF -e 'só na máquina: começo, fim, autor e commit' tests/painel-cenarios.test.py && sh testar.sh tests/painel-cenarios.test.py`
2. `grep -qF -e 'só na máquina: sem commit, a hora leva a marca do registro' tests/painel-cenarios.test.py && sh testar.sh tests/painel-cenarios.test.py`

#### AC-3506 — Os planos num repositório à parte

- **Dado** o ambiente num repositório à parte, com servidor, e outra máquina que enviou uma tarefa concluída
- **Quando** `prumo painel` busca no servidor
- **Então** a tarefa da outra máquina aparece com hora e autor
- **E** o commit do código aparece ligado à tarefa

Verificação:
1. `grep -qF -e 'à parte: a tarefa da outra máquina aparece' tests/painel-cenarios.test.py && sh testar.sh tests/painel-cenarios.test.py`
2. `grep -qF -e 'à parte: o commit do código aparece ligado à tarefa' tests/painel-cenarios.test.py && sh testar.sh tests/painel-cenarios.test.py`

#### AC-3507 — Outra pasta de trabalho

- **Dado** um worktree do projeto em que os planos não vieram
- **Quando** o painel é lido dali
- **Então** mostra os planos da pasta principal e diz de onde leu

Verificação:
1. `grep -qF -e 'outra pasta de trabalho: lê os planos da principal e diz isso' tests/painel-cenarios.test.py && sh testar.sh tests/painel-cenarios.test.py`

#### AC-3508 — Sem servidor, sem rede, sem git, sem prumo e sem plano

- **Dado** um projeto em cada uma das cinco situações
- **Quando** `prumo painel` roda
- **Então** ele sai sem erro de programa, mostra o que há e diz o que falta e o primeiro passo
- **E** sem rede, diz a hora da última busca

Verificação:
1. `grep -qF -e 'sem servidor, git, prumo ou plano: diz o que falta e o primeiro passo' tests/painel-comando.test.py && sh testar.sh tests/painel-comando.test.py`
2. `grep -qF -e 'sem rede: mostra o que tem e a hora da última busca' tests/painel-comando.test.py && sh testar.sh tests/painel-comando.test.py`

#### AC-3509 — O estado do projeto e o produto

- **Dado** uma `spec/` com produto, regras, funcionalidades e `estado.md` com perguntas abertas
- **Quando** a tela Produto é aberta
- **Então** ela traz a direção atual, as perguntas em aberto, as funcionalidades com o estado e as regras
- **E** cada uma tem o link do arquivo

Verificação:
1. `grep -qF -e 'a tela Produto traz a direção, as perguntas, as funcionalidades e as regras' tests/painel-telas.test.py && sh testar.sh tests/painel-telas.test.py`
2. `grep -qF -e 'todo link leva a um arquivo que existe' tests/painel-telas.test.py && sh testar.sh tests/painel-telas.test.py`

#### AC-3519 — O que está andando agora

- **Dado** um plano em execução com uma tarefa entregue a um agente, uma tarefa que espera por outra e uma pergunta sem resposta
- **Quando** a tela Agora é aberta, no README ou no terminal
- **Então** a primeira frase diz quem está em qual tarefa e o que espera por quem
- **E** de quem trabalha em outra máquina, diz o que ele já enviou e que o agora dele não se vê daqui
- **E** sem sinal nenhum, mostra a próxima tarefa e não inventa

Verificação:
1. `grep -qF -e 'a tela Agora diz quem faz o quê e quem espera por quem' tests/painel-telas.test.py && sh testar.sh tests/painel-telas.test.py`
2. `grep -qF -e 'o terminal abre com a mesma frase da tela Agora' tests/painel-terminal.test.py && sh testar.sh tests/painel-terminal.test.py`
3. `grep -qF -e 'equipe: o que o outro faz agora não se vê daqui, e a tela diz' tests/painel-cenarios.test.py && sh testar.sh tests/painel-cenarios.test.py`
4. `grep -qF -e 'sem sinal nenhum, mostra a próxima tarefa e não inventa' tests/painel-retrato.test.py && sh testar.sh tests/painel-retrato.test.py`

#### AC-3520 — As mensagens entre as frentes

- **Dado** uma mensagem sem resposta, uma respondida e uma fechada, vindas de outra máquina, com os planos no projeto e à parte
- **Quando** a tela Mensagens é aberta, no README ou no terminal
- **Então** cada uma traz de quem, para quem, o texto, a hora e o estado, com as respostas embaixo
- **E** a que não tem resposta aparece no Agora como "espera por" quem a recebeu
- **E** num plano de um dev, a tela diz que não há com quem trocar recados

Verificação:
1. `grep -qF -e 'cada mensagem traz de quem, para quem, a hora e se foi respondida' tests/painel-telas.test.py && sh testar.sh tests/painel-telas.test.py`
2. `grep -qF -e 'equipe: a pergunta do Beto espera pela Ana, com o projeto e à parte' tests/painel-cenarios.test.py && sh testar.sh tests/painel-cenarios.test.py`
3. `grep -qF -e 'um dev só: a tela diz que não há com quem trocar recados' tests/painel-telas.test.py && sh testar.sh tests/painel-telas.test.py`

#### AC-3521 — A linha do tempo

- **Dado** tarefas, commits, mensagens e mudanças de plano, com a hora vinda da história do git, do commit ou do registro desta máquina
- **Quando** a Linha do tempo é aberta, no README ou no terminal
- **Então** tudo sai numa ordem só, do mais novo ao mais antigo, com a pessoa e a tarefa
- **E** a hora que veio do registro leva a marca "anotado nesta máquina"

Verificação:
1. `grep -qF -e 'tarefas, commits, mensagens e planos saem numa ordem só' tests/painel-retrato.test.py && sh testar.sh tests/painel-retrato.test.py`
2. `grep -qF -e 'a hora do registro leva a marca' tests/painel-telas.test.py && sh testar.sh tests/painel-telas.test.py`

### US-3501 — Ver como o ambiente de IA está montado

Como dono do projeto, quero ver todas as configurações do ambiente de IA numa tela, para saber o que está ligado sem abrir arquivo por arquivo.

#### AC-3510 — O ambiente inteiro

- **Dado** o kit instalado com o Claude Code, com o OpenCode e com os dois
- **Quando** a tela Ambiente é aberta
- **Então** ela diz onde cada parte mora, os assistentes, o modelo de cada papel, os agentes, as travas e os avisos, as permissões, os servidores MCP, as skills, os extras, os ganchos do git, os arquivos de instrução e o que pede atenção
- **E** cada trava e cada aviso traz o que ele faz, em linguagem simples
- **E** diz que só mostra a configuração deste projeto

Verificação:
1. `grep -qF -e 'a tela Ambiente traz todas as partes, com um assistente e com os dois' tests/painel-telas.test.py && sh testar.sh tests/painel-telas.test.py`
2. `grep -qF -e 'toda trava e todo aviso do kit têm frase no catálogo' tests/painel-ambiente.test.py && sh testar.sh tests/painel-ambiente.test.py`
3. `grep -qF -e 'a tela Ambiente diz que só mostra o deste projeto' tests/painel-telas.test.py && sh testar.sh tests/painel-telas.test.py`

#### AC-3511 — Nenhum valor de segredo

- **Dado** as chaves que a banca planta: em `env`, cabeçalho, argumento e endereço de servidor MCP, em permissão, em comando de gancho, no `opencode.json` e no `settings.local.json`
- **Quando** o painel é desenhado, impresso, pedido em `--json` e quando ele falha
- **Então** nenhuma delas aparece em saída nenhuma, nem no `lidos.json`, no `erro.txt` ou nos fatos

Verificação:
1. `grep -qF -e 'nenhuma chave plantada aparece no desenho, na tela, no --json nem no que fica guardado' tests/painel-comando.test.py && sh testar.sh tests/painel-comando.test.py`
2. `grep -qF -e 'nenhuma chave plantada chega ao objeto' tests/painel-ambiente.test.py && sh testar.sh tests/painel-ambiente.test.py`

#### AC-3522 — O consumo, quando a pessoa pede

- **Dado** o extra `custo` ligado e conversas dos últimos dias
- **Quando** `prumo painel consumo` roda
- **Então** mostra o gasto por dia e por degrau de modelo, e guarda a medida
- **E** a tela Ambiente traz a última medida com o dia dela, ou diz como medir

Verificação:
1. `grep -qF -e 'prumo painel consumo mede, mostra e guarda' tests/painel-comando.test.py && sh testar.sh tests/painel-comando.test.py`
2. `grep -qF -e 'o consumo traz o dia da medida, ou como medir' tests/painel-telas.test.py && sh testar.sh tests/painel-telas.test.py`

### US-3502 — Não pensar no painel

Como quem está trabalhando, quero que o painel se redesenhe sozinho e não me atrapalhe, para nunca ter de lembrar dele.

#### AC-3512 — Ele se redesenha sozinho

- **Dado** o painel ligado, no Claude Code e no OpenCode
- **Quando** há um commit, uma troca de branch, um merge, uma tarefa entregue a um agente ou o fim de uma resposta
- **Então** o README muda em até 5 s
- **E** a tarefa entregue aparece como "agora"

Verificação:
1. `grep -qF -e 'commit, troca de branch e merge redesenham o README' tests/painel-gatilhos.test.py && sh testar.sh tests/painel-gatilhos.test.py`
2. `grep -qF -e 'a tarefa entregue e o fim da resposta redesenham, no Claude Code e no OpenCode' tests/painel-assistentes.test.py && sh testar.sh tests/painel-assistentes.test.py`
3. `grep -qF -e 'a tarefa entregue a um agente aparece como agora' tests/painel-assistentes.test.py && sh testar.sh tests/painel-assistentes.test.py`

#### AC-3513 — Ele não atrapalha

- **Dado** o painel ligado com o código quebrado, sem `python3`, ou desligado
- **Quando** a pessoa commita, troca de branch ou o assistente entrega uma tarefa
- **Então** o comando dela e o pedido ao agente seguem como seguiriam sem o painel, sem mensagem nova
- **E** levam no máximo 50 ms a mais

Verificação:
1. `grep -qF -e 'painel quebrado ou desligado: o comando da pessoa sai igual' tests/painel-gatilhos.test.py && sh testar.sh tests/painel-gatilhos.test.py`
2. `grep -qF -e 'painel quebrado ou desligado: o pedido ao agente segue igual' tests/painel-assistentes.test.py && sh testar.sh tests/painel-assistentes.test.py`
3. `grep -qF -e 'o gatilho custa até 50 ms, medido em pares' tests/painel-tempo.test.py && sh testar.sh tests/painel-tempo.test.py`

#### AC-3514 — Nada na pasta do projeto, e sai sem deixar resto

- **Dado** um projeto com o painel ligado, com uma segunda pasta de trabalho
- **Quando** se olha o `git status` e se roda `prumo painel --remover`, ou o `prumo remover`
- **Então** o `git status` é o mesmo de antes
- **E** do painel só ficam os fatos, com o caminho dito na tela, e o `mapa` do kit fica como estava

Verificação:
1. `grep -qF -e 'o git status não muda com o painel ligado' tests/painel-comando.test.py && sh testar.sh tests/painel-comando.test.py`
2. `grep -qF -e 'o --remover deixa só os fatos, e diz onde' tests/painel-comando.test.py && sh testar.sh tests/painel-comando.test.py`
3. `grep -qF -e 'o prumo remover tira o painel' tests/painel-instalacao.test.py && sh testar.sh tests/painel-instalacao.test.py`

#### AC-3515 — Texto dos outros não vira código

- **Dado** HTML, Markdown, `</svg>`, link de script, caractere de controle e texto que inverte a leitura em todo campo de texto do Retrato
- **Quando** o painel é desenhado e impresso
- **Então** tudo aparece como texto, e o SVG continua válido
- **E** o terminal não executa sequência nenhuma

Verificação:
1. `grep -qF -e '40 textos hostis saem inertes no Markdown e no SVG' tests/painel-traco.test.py && sh testar.sh tests/painel-traco.test.py`
2. `grep -qF -e 'texto hostil em todo campo sai como texto' tests/painel-terminal.test.py && sh testar.sh tests/painel-terminal.test.py`

#### AC-3516 — Rápido com projeto grande

- **Dado** um projeto com 80 planos e 800 tarefas
- **Quando** o painel é redesenhado do zero e depois com um plano mudado
- **Então** o redesenho inteiro leva até 4 s na primeira vez
- **E** leva até 1,5 s na segunda

Verificação:
1. `grep -qF -e '80 planos do zero em até 4 s' tests/painel-tempo.test.py && sh testar.sh tests/painel-tempo.test.py`
2. `grep -qF -e '80 planos com um mudado em até 1,5 s' tests/painel-tempo.test.py && sh testar.sh tests/painel-tempo.test.py`

#### AC-3517 — Pela porta que a pessoa usa

- **Dado** o pacote montado como vai ao npm, com Python 3.8 ou mais novo, no Linux e no macOS
- **Quando** se roda `prumo painel` num projeto instalado por ele
- **Então** o painel aparece no terminal e no README local
- **E** o caminho para abri-lo é dito na tela

Verificação:
1. `grep -qF -e 'pelo pacote montado: imprime e grava o README local' tests/painel-comando.test.py && sh testar.sh tests/painel-comando.test.py`
2. `grep -qF -e 'a tela diz onde está o README e como abrir' tests/painel-comando.test.py && sh testar.sh tests/painel-comando.test.py`

#### AC-3518 — Quem chega descobre

- **Dado** alguém lendo a ajuda, o README ou a documentação
- **Quando** procura como ver o estado do projeto
- **Então** acha o comando, o que cada tela responde, como desligar e o que ele não faz

Verificação:
1. `grep -qF -e 'a documentação cobre toda tela, toda opção e todo cenário' tests/doc-painel.test.py && sh testar.sh tests/doc-painel.test.py`

#### AC-3523 — A trava não mudou

- **Dado** a safety-net como saiu na 1.11.0
- **Quando** este plano termina
- **Então** nenhum arquivo dela mudou, e os casos dela passam
- **E** nenhuma linha saiu do `settings.json` nem do `maquina.json`

Verificação:
1. `test ! -d docs/plans/281226-2-o-painel-no-computador/prototipo && git diff --quiet 75c817f -- pecas/claude/hooks/safety-net.sh pecas/claude/hooks/guarda pecas/opencode/plugins/safety-net.js pecas/opencode/plugins/safety-net.test.mjs tests/guarda ':(glob)tests/guarda-*.test.py'`
2. `git grep -qF 'aviso-painel' -- pecas/claude/settings.json && test "$(git diff 75c817f -- pecas/claude/settings.json maquina.json | grep -c '^-[^-]')" = 0`

#### AC-3524 — A cópia velha avisa

- **Dado** o painel ligado e um `git pull` que traz o kit em versão mais nova
- **Quando** o próximo gatilho dispara
- **Então** o README ganha no topo a frase que diz que ele parou e o comando que o traz de volta, e o resto fica como estava
- **E** o `prumo atualizar` troca a cópia, e ele segue sem aviso

Verificação:
1. `grep -qF -e 'a cópia mais velha que o kit para e pede o comando' tests/painel-gatilhos.test.py && sh testar.sh tests/painel-gatilhos.test.py`
2. `grep -qF -e 'o prumo atualizar troca a cópia do painel' tests/painel-instalacao.test.py && sh testar.sh tests/painel-instalacao.test.py`

## Contratos

Todo leitor devolve o pedaço dele no formato do Retrato e a lista de `limites`, e não lança: o que não deu para ler vira limite, com o motivo.

- **Retrato** (`instalador/painel/contrato.py`): `FORMATO`, `vazio()` (inteiro e sem dados), `conferir(retrato)` (a lista de erros, vazia quando está certo), `faixa_da_tarefa(plano, tarefa)`, `nome_da_faixa(faixa)`, `rotulo_da_faixa(faixa)` e `hora(valor)`, que é por onde passa toda hora antes de entrar nele. O `conferir` recusa hora fora do formato e acontecimento fora de ordem.
- **Frases** (`instalador/painel/frases.py`): as frases que o README e o terminal dizem igual. `agora(retrato)` é a primeira frase da tela Agora; `espera(item)`, `longe(item)` e `acontecimento(item)` são a linha de cada um; `quando(hora)` dá a data, que é o que o README usa, e `ha(hora, agora)`, o "há 12 min" do terminal; `dia(hora)`, `plural(n, um, varios)`, `lista(nomes)` e `proxima(retrato)`, a próxima tarefa pronta para começar.
- **Lugar** (`instalador/painel/contrato.py`): a classe com `raiz`, `principal`, `nome`, `gitdir`, `comum`, `onde` (o lugar de cada parte), `projeto` e `aparte` (o Repo de cada um, ou None), `kit` (a versão instalada, ou ""), `validador` e `limites`; e os caminhos da D4: `fatos`, `guarda`, `codigo` e `painel`.
- **Git** (`instalador/painel/git.py`): `Repo(pasta, gitdir="", remoto="", ramo="", servidor="")` com `rodar(*args, prazo=10, rede=False)`, que devolve o texto, ou None quando o git falha, falta ou passa do prazo. Limpa as variáveis do git que um gancho exporta, não pede senha em lugar nenhum, usa o comando de ssh que a pessoa configurou e não mexe no índice. Só com `rede=True` fala com o servidor: sem isso, um clone parcial iria a ele para ler um arquivo antigo.
- **Banca** (`tests/painel/banca.py`): `Maquina()`, `montar(m, cenario)` para cada um dos 16 `CENARIOS`, e o `Projeto` com `plano`, `trabalhar`, `marcar`, `assumir`, `comunicar`, `enviar`, `plantar_chaves`, `entregar(tarefa, assistente)`, `fim_da_resposta(assistente)` e `painel(*args)`. O `entregar` abre o pedido com a linha `Tarefa: T-NNN` (D7) e roda os ganchos que o projeto tem, como o assistente os roda. Os cenários: `junto`, `spec`, `maquina`, `aparte`, `aparte-sem-servidor`, `misto`, `equipe`, `equipe-aparte`, `sem-servidor`, `outra-pasta`, `so-claude`, `so-opencode`, `sem-plano`, `sem-prumo`, `sem-git` e `kit`. Eles cobrem as 12 linhas da tabela "Os cenários": "um dev só" é o caso comum, "o plano passa de um dev para dois" se monta a partir do `maquina`, e o plano antigo está no `kit`.
- **Achar** (`instalador/painel/lugar.py`): `achar(pasta)` devolve o Lugar.
- **PlanoLido** (`instalador/painel/plano.py`): `ler(caminho, arquivo, validador)` devolve `{"plano", "mensagens", "limites"}`, sem o que vem do git.
- **Produto** (`instalador/painel/produto.py`): `ler(lugar)` devolve `(produto, limites)`.
- **Ambiente** (`instalador/painel/ambiente.py` e `catalogo.json`): `ler(lugar)` devolve `(ambiente, limites)`, com o consumo vazio.
- **Traço** (`instalador/painel/desenho/letras.py`, `traco.py` e `texto.py`): as letras, o SVG e o Markdown seguros. `traco.Desenho(nome, svg, alt)` é o que todo desenho devolve, e `texto.limpo(valor)` tira controle e inversão de leitura.
- **Fatos** (`instalador/painel/fatos.py`): `anotar(lugar, tipo, tarefa, plano="", agente="", estado="", quando="")`, `ler(lugar)`, `notar_mudancas(lugar, planos)` e `agora(planos, fatos, mudados, quando)`, que devolve a lista `agora` do Retrato.
- **Historia** (`instalador/painel/historia.py`): `ler(lugar, planos)` devolve `{"commits", "tarefas", "mudancas", "autores", "buscado", "limites"}`, em que `tarefas` vai de `(plano, tarefa)` ao estado (o do arquivo já junto com o dos branches), ao começo, ao fim, ao autor e aos commits; `buscar(lugar)` vai ao servidor e devolve `(deu certo, frase)`.
- **Consumo** (`instalador/painel/consumo.py`): `medir(lugar, medidor)` mede e guarda; `guardado(lugar)` devolve o último. Os dois no formato do Retrato, com os limites.
- **Leitura** (`instalador/painel/retrato.py`): `ler(lugar, quando=None)` devolve o Retrato inteiro. Não vai à rede. Lê também os recados dos planos nos outros branches (AC-3520). O `lidos.json` vale enquanto a data e o tamanho do arquivo, o validador e o código que lê são os mesmos.
- **Cartões** (`instalador/painel/desenho/cartoes.py` e `grafo.py`): `cartoes.cabecalho(retrato)`, `cartoes.numeros(retrato)`, `cartoes.faixas(plano, retrato)`, `cartoes.consumo(consumo)` e `grafo.etapas(plano)` devolvem Desenho, ou lista deles.
- **Telas** (`instalador/painel/desenho/telas.py`, `telas_ambiente.py` e `tempo.py`): `telas.desenhar(retrato, raiz="../../..")` devolve `{caminho: texto}`, com `README.md`, `telas/*.md` (a tela que passa do tamanho segue em `<nome>.parte-N.md`) e `img/*.svg`; `raiz` é o caminho da pasta do README até a do projeto, por onde vão os links. `tempo.desenhar` devolve o desenho e a legenda.
- **Terminal** (`instalador/painel/terminal.py`): `TELAS` e `tela(nome, retrato, largura=80, cor=False, plano="")`, que devolve o texto.
- **Comando** (`instalador/painel/comando.py` e `gravar.py`): `comando.principal(argv)` devolve o código de saída; `gravar.desenho(lugar, arquivos)`, `gravar.codigo(lugar, versao)`, `gravar.aviso(lugar, frase)`, `gravar.erro(lugar, erro)`, `gravar.remover(lugar)` e `gravar.trava(lugar)`.
- **Gatilho** (`instalador/painel/gatilho.py`): `python3 -I <codigo> git <pid>` e `python3 -I <codigo> assistente`, com o JSON do gancho do Claude Code no stdin; o OpenCode manda o mesmo formato.

## Grafo de execução

```plano
limite: 5
devs: 1
justificativa: depois do contrato, sete leitores e desenhistas não dividem arquivo; o gargalo é quem junta tudo, e depois o comando e os gatilhos, que mexem no mesmo manifesto
parada: etapa vermelha para a fila; mudança num contrato da T-3501 volta à sessão antes de qualquer outra tarefa

### T-3500 — O validador diz o estado de cada tarefa [concluida]
- refs: AC-3500
- depende: -
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh
- possui: -
- le: -
- contexto: leia antes "Para quem executa". verificar-plano.sh:1405-1420 monta o `--dados`; `status[i]` já existe ali (1036-1040). Somar a coluna no fim da linha `tarefa`, com `-` quando vazio, e dizer isso no comentário do modo. Conferir quem lê a saída com `git grep -n -- "--dados" pecas instalador`: hoje leem por posição, até a oitava, e ninguém pode contar a partir do fim. O caso de teste mora junto dos outros do `--dados`, em verificar.test.sh:424-436
- prova: ANTES, a linha `tarefa` tem 8 colunas; DEPOIS, tem 9, a última é o estado, e as 8 primeiras são as mesmas em todos os planos de docs/plans. Reprova a versão que põe o estado no meio
- verifica: sh testar.sh pecas/scripts/verificar.test.sh pecas/scripts/frentes/prompts.test.sh pecas/scripts/frentes/assumir.test.sh pecas/scripts/frentes/registro.test.sh pecas/scripts/frentes/trailer.test.sh
- executor: mecanico

### T-3501 — O contrato, o git e a banca dos cenários [concluida]
- refs: AC-3501, AC-3502
- depende: -
- escreve: instalador/painel/__init__.py, instalador/painel/contrato.py, instalador/painel/git.py, instalador/painel/frases.py, tests/painel/banca.py, tests/painel/exemplo.json, tests/painel-contrato.test.py
- possui: Retrato, Lugar, Git, Frases, Banca
- le: -
- contexto: o objeto do protótipo (prototipo/dados-exemplo.json e prototipo/leitor.py:548-602) é o ponto de partida; D2, D3, D4, D8 e D14 dizem o que muda. Campos novos: `limites`, `espera`, `agora`, `longe`, o lugar de cada parte, a fonte de cada hora, a hora da última busca, o estado do projeto na spec, e o ambiente com as partes da AC-3510. A banca monta, com o kit instalado de verdade e casa e git próprios, os 16 cenários do contrato dela, e roda os ganchos do projeto como cada assistente os roda. As frases saem de prototipo/gerar.py:82-100
- prova: o `conferir` aceita o vazio, o exemplo de duas frentes, um de um dev e um de sete; reprova campo a mais, campo a menos, tipo trocado, tarefa de faixa que não existe e plano sem faixa. O `Repo` ignora um `GIT_DIR` herdado, não muda o índice e volta None no prazo. Os 16 cenários montam, e o validador aceita o plano de cada um
- verifica: sh testar.sh tests/painel-contrato.test.py
- executor: sessao
- decidir: código não lido: é o contrato que as outras tarefas leem, e errar aqui custa todas elas

### T-3502 — De onde se lê cada coisa [concluida]
- refs: AC-3507, AC-3508
- depende: T-3501
- escreve: instalador/painel/lugar.py, tests/painel-lugar.test.py
- possui: Achar
- le: Lugar, Git, Banca
- contexto: leia antes "Para quem executa"; D4, D11 e P15. `achar(pasta)` sobe até a raiz do git e diz qual foi; sem git, a raiz é a própria pasta. O lugar de cada parte vem do `git.destinos` do spec/_fontes/kit.json (formato em docs/DOCUMENTACAO.md:385-410); sem ele, a parte que o git rastreia é `projeto`, a que só existe no disco é `maquina`, e a que não existe é "". O repositório à parte está em `git config prumo.ambiente`, o remoto dele se chama `ambiente` e o ramo, `main`; o do projeto é `origin`, ou o único remoto que houver. O `servidor` é o host e o caminho, sem usuário, senha nem consulta. Num worktree sem os planos, `principal` é a primeira linha de `git worktree list --porcelain`. O validador é o vizinho deste pacote: `../../pecas/scripts/verificar-plano.sh`, ou `../verificar-plano.sh` na cópia. Base: prototipo/leitor.py:346-377
- prova: o Lugar de cada um dos 16 cenários confere campo a campo. Reprovam a versão que procura `origin` no repositório à parte, a que lê zero plano no worktree e a que deixa usuário ou senha no `servidor`
- verifica: sh testar.sh tests/painel-lugar.test.py
- executor: pleno
- decidir: pergunta: a pasta principal também não tem os planos (um branch antigo): ficar nesta pasta e dizer | procurar nas outras pastas de trabalho

### T-3503 — Ler um plano [concluida]
- refs: AC-3501, AC-3502, AC-3520
- depende: T-3500, T-3501
- escreve: instalador/painel/plano.py, tests/painel-plano.test.py
- possui: PlanoLido
- le: Retrato
- contexto: leia antes "Para quem executa"; D3, D11 e P13. Portar prototipo/leitor.py:34-331 e 490-542, que já leem 75 de 75 planos deste repositório. Muda: as tarefas, as etapas, as frentes e o estado vêm do `--dados` do validador recebido, com a nona coluna da T-3500, e do texto sai o que ele não diz (prova, verifica, resultado, histórias, decisões, seções); as `frentes` saem do `devs:`, pela D3, com a fundação (`n` 0) quando há tarefa dela; os status `rascunho`, `pronta`, `em-implementacao` e `implementada` valem como os de docs/plans; o plano antigo, sem o bloco `plano`, e o que o validador recusa entram com o texto e o link, e o motivo em `limites`; as linhas de `## Comunicados` saem em `mensagens`, com quem escreveu, para quem, o texto, as respostas e o estado
- prova: em todos os planos de docs/plans, as tarefas, as etapas, as frentes e os estados são os do validador; um plano com 1, 2, 3 e 7 devs sai com 1, 2, 3 e 7 faixas, mais a da fundação quando há tarefa dela (D3); o recado da banca sai "sem resposta", e passa a "respondida" e a "fechada". Reprovam a versão que perde o plano sem bloco e a que põe número na faixa de um dev só
- verifica: sh testar.sh tests/painel-plano.test.py tests/arquitetura.test.py
- executor: mecanico
- motivo_depende: a nona coluna do `--dados` nasce na T-3500

### T-3504 — Ler a spec e o estado do projeto [concluida]
- refs: AC-3509
- depende: T-3501
- escreve: instalador/painel/produto.py, tests/painel-produto.test.py
- possui: Produto
- le: Retrato, Lugar
- contexto: leia antes "Para quem executa". Portar prototipo/leitor.py:711-747 (`spec`), lendo da `principal` do Lugar. Muda: do spec/estado.md saem também a direção atual, as restrições e as suposições, pelos títulos de pecas/spec/templates/estado.md; a spec pode não existir, ou existir só em parte, e o que falta vai a `limites`; o marcador `<...>` do modelo não preenchido não é conteúdo
- prova: com os modelos de pecas/spec/templates preenchidos no teste, saem a direção, as perguntas abertas (a fechada não), as regras e as funcionalidades; com o modelo cru, nada disso aparece como conteúdo. Reprova a versão que mostra `<A pergunta, como pergunta>` como pergunta
- verifica: sh testar.sh tests/painel-produto.test.py
- executor: mecanico

### T-3505 — Ler o ambiente de IA inteiro, sem valor nenhum [concluida]
- refs: AC-3510, AC-3511
- depende: T-3501
- escreve: instalador/painel/ambiente.py, instalador/painel/catalogo.json, tests/painel-ambiente.test.py
- possui: Ambiente
- le: Retrato, Lugar, Git, Banca
- contexto: leia antes "Para quem executa"; D14 e P16. Lê da `principal` do Lugar: spec/_fontes/kit.json (assistentes, modelos, extras, git, versão), .claude/settings.json e settings.local.json, .opencode/plugins, .claude/agents e .opencode/agents (nome, descrição e modelo no cabeçalho), .mcp.json e a chave `mcp` do opencode.json, .claude/skills e .opencode/skills, `git config core.hooksPath`, CLAUDE.md e AGENTS.md (só o número de linhas). O catálogo diz, para cada trava e aviso do kit, o nome e o que ele faz, em linguagem de quem chega; a frase se tira do cabeçalho de cada arquivo em pecas/claude/hooks, pecas/opencode/plugins e pecas/hooks. O que pede atenção sai só de leitura: peça citada e ausente, modelo sem preencher, modelo do agente diferente do kit.json, servidor MCP declarado e não ligado, ganchos do git desligados ou de outra ferramenta
- prova: em projetos com um assistente, com o outro e com os dois, cada parte da AC-3510 sai preenchida; toda trava e todo aviso do kit têm frase no catálogo; as chaves que a banca planta não aparecem no objeto. Reprovam a versão que devolve argumento, caminho ou consulta de servidor MCP, a que devolve o texto de uma permissão do projeto e a que cala sobre um gancho que o projeto somou
- verifica: sh testar.sh tests/painel-ambiente.test.py
- executor: pleno
- decidir: pergunta: a descrição longa de um agente ou de uma skill: a primeira frase | o texto inteiro, e quem desenha corta

### T-3506 — O traço: letras, SVG e Markdown seguros [concluida]
- refs: AC-3515
- depende: T-3501
- escreve: instalador/painel/desenho/__init__.py, instalador/painel/desenho/letras.py, instalador/painel/desenho/traco.py, instalador/painel/desenho/texto.py, instalador/painel/desenho/larguras.json, instalador/painel/desenho/fontes/, tests/painel-traco.test.py
- possui: Traço
- le: -
- contexto: leia antes "Para quem executa"; P9 e P11. Portar prototipo/gerar.py:146-258 para letras.py, 259-361 para traco.py e 362-454 para texto.py, com prototipo/larguras.json e prototipo/fontes/ (a licença OFL vai junto). Muda: só a fonte recortada fica, e a opção de fonte do sistema e a embutida inteira saem; todo texto passa pelo `limpo`, que tira caractere de controle e os que invertem a leitura (U+202A a U+202E, U+2066 a U+2069)
- prova: 40 textos hostis (HTML, Markdown, `</svg>`, `javascript:`, sequência de terminal, emoji, árabe, 5 mil letras) saem inertes no Markdown e no SVG, e todo SVG abre num leitor de XML; a mesma entrada dá o mesmo arquivo, byte a byte. Reprova a versão que esquece de escapar o atributo
- verifica: sh testar.sh tests/painel-traco.test.py tests/arquitetura.test.py
- executor: mecanico
- motivo_depende: o pacote `instalador/painel` nasce na T-3501

### T-3507 — Os fatos desta máquina [concluida]
- refs: AC-3505, AC-3511, AC-3512, AC-3519
- depende: T-3501
- escreve: instalador/painel/fatos.py, tests/painel-fatos.test.py
- possui: Fatos
- le: Retrato, Lugar
- contexto: leia antes "Para quem executa"; D5, P5 e P7. Uma linha JSON por fato, somada com uma escrita só (`O_APPEND`), para dois agentes ao mesmo tempo não se misturarem; linha quebrada se pula. `notar_mudancas` compara o estado de cada tarefa com o último visto e anota o que mudou, com a hora em que o arquivo do plano foi salvo; na primeira leitura de um plano, só guarda, sem inventar hora. `agora` junta o último `comeca` sem fim e, para quem não usa agente, a tarefa aberta cujo `escreve` tem um arquivo mudado: só afirma quando há uma única candidata com as dependências concluídas, com a fonte "arquivos". Passadas 2 horas sem sinal, `semNoticia`
- prova: 8 processos anotando 200 fatos cada dão 1.600 linhas inteiras; plano visto pela primeira vez com tarefa concluída não ganha hora; tarefa que passa a concluída ganha a do arquivo; a tarefa entregue aparece no `agora` e some quando conclui; com duas candidatas pelos arquivos, não diz nenhuma; um fato com campo a mais é recusado. Reprova a versão que usa a hora da leitura
- verifica: sh testar.sh tests/painel-fatos.test.py
- executor: pleno
- decidir: pergunta: dois começos da mesma tarefa sem fim no meio (o agente falhou e foi chamado de novo): vale o primeiro | vale o último

### T-3508 — A história do git, dos três lugares [concluida]
- refs: AC-3503, AC-3504, AC-3505, AC-3506
- depende: T-3502, T-3503
- escreve: instalador/painel/historia.py, tests/painel-historia.test.py
- possui: Historia
- le: Lugar, Git, Achar, PlanoLido, Banca
- contexto: leia antes "Para quem executa"; P5 e P14. Portar prototipo/leitor.py:378-460 e 603-627. Muda: o git é o do repositório em que os planos moram, com o remoto e o ramo que o Lugar diz; o commit acha a tarefa pela mensagem e pelo mapa `<comum>/prumo/mapa` (uma linha `T-NNN<TAB>sha`, escrita por pecas/hooks/post-commit) e, com o ambiente à parte, pelo rodapé `Codigo-HEAD` do salvar que marcou a tarefa, que é o que liga o commit de outra máquina (AC-3506); a tarefa acha o plano pelo número, com o plano aberto na frente, e fica sem ligação na dúvida. O que está nos outros branches, daqui e do servidor, também conta: o estado mais adiantado de cada tarefa vale. A busca é só `git fetch` nas referências remotas, com prazo; a hora dela é a do FETCH_HEAD
- prova: nos três lugares, a T-001 da banca sai com hora, autor e commit; a T-003 que o Beto enviou aparece; o `git status`, o índice e o branch não mudam com a busca; com o servidor fora, volta em até 10 s com a hora da última. Reprovam a versão que liga o commit de um plano fechado ao aberto e a que chama o remoto do ambiente de `origin`
- verifica: sh testar.sh tests/painel-historia.test.py
- executor: pleno
- decidir: pergunta: a tarefa com mais de um commit: a hora do fim é a do último | a do commit que marcou `[concluida]`, e a do último sem ele

### T-3509 — Os cartões e o grafo, para um dev ou para sete [concluida]
- refs: AC-3501, AC-3502, AC-3522
- depende: T-3506
- escreve: instalador/painel/desenho/cartoes.py, instalador/painel/desenho/grafo.py, tests/painel-cartoes.test.py
- possui: Cartões
- le: Retrato, Frases, Traço
- contexto: leia antes "Para quem executa"; D3, P9 e P13. Portar prototipo/gerar.py:456-660 e 935-998 (cartões e consumo) e 662-800 (grafo). Muda: o nome da faixa vem de `contrato.nome_da_faixa`; com uma faixa, o cartão ocupa a largura toda, o terceiro número é a etapa ("etapa 2 de 3") no lugar de frentes, e o grafo não tem título de faixa; com três ou mais, os cartões seguem em linhas de dois; a frase do topo é a `frases.agora`; os quatro números vão em dois desenhos de dois, que no celular cabem. Em `texto`, a `tabela` recebe a célula já passada por `m` ou `codigo`, e a `dobra` escapa o resumo sozinha; o corte da descrição longa é de quem desenha
- prova: com 1, 2, 3 e 7 faixas, nenhum retângulo de um SVG cruza outro do mesmo nível, nenhum texto passa da caixa e todas as tarefas aparecem; com uma faixa, nenhum desenho traz a palavra frente. Reprova a versão que corta a terceira faixa
- verifica: sh testar.sh tests/painel-cartoes.test.py tests/arquitetura.test.py
- executor: pleno
- decidir: pergunta: o grafo de 7 faixas e muitas etapas, que passa da largura do README: quebrar em blocos de etapas | encolher até o mínimo legível e deixar o resto à tabela

### T-3510 — A linha do tempo e as telas [concluida]
- refs: AC-3501, AC-3502, AC-3509, AC-3510, AC-3519, AC-3520, AC-3521, AC-3522
- depende: T-3509
- escreve: instalador/painel/desenho/tempo.py, instalador/painel/desenho/telas.py, instalador/painel/desenho/telas_ambiente.py, tests/painel-telas.test.py
- possui: Telas
- le: Retrato, Frases, Traço, Cartões
- contexto: leia antes "Para quem executa"; a tabela "As telas" do desenho, P10, P13, P16 e P17. Portar prototipo/gerar.py:801-934 (tempo) e 999-1171 (telas). São as oito telas da tabela, com a Um plano repetida para cada plano. Muda: o menu é o mesmo em todos os cenários; a tela Frentes de um plano com um dev fala da pessoa; a Mensagens traz as três situações da AC-3520; a Produto ganha o estado do projeto; a Ambiente mostra as partes da AC-3510 em telas_ambiente.py, com o que pede atenção no topo, as listas longas recolhidas e o último consumo; toda tela diz de onde leu, a hora da leitura, a hora da última busca e o que não deu para ler; a hora do registro leva a marca "anotado nesta máquina". Em `texto`, a `tabela` recebe a célula já passada por `m` ou `codigo`, e a `dobra` escapa o resumo sozinha; o corte da descrição longa é de quem desenha
- prova: com o exemplo, com o de um dev, com o de sete, com o vazio e com um de 80 planos e 800 tarefas, as telas saem inteiras, todo link leva a um arquivo que existe, toda imagem existe e tem texto alternativo, e nenhuma passa de 500 KB: a lista de planos fechados se recolhe por mês, sem cortar nenhum. Reprova a versão que mostra 0 no lugar do que não sabe
- verifica: sh testar.sh tests/painel-telas.test.py tests/arquitetura.test.py
- executor: pleno
- decidir: pergunta: a linha do tempo sem nenhum horário: esconder o desenho e dizer por quê | desenhar vazia com a frase dentro

### T-3511 — O painel no terminal [concluida]
- refs: AC-3501, AC-3502, AC-3515, AC-3519, AC-3520, AC-3521
- depende: T-3506
- escreve: instalador/painel/terminal.py, tests/painel-terminal.test.py
- possui: Terminal
- le: Retrato, Frases, Traço
- contexto: leia antes "Para quem executa"; D9 e a tabela "As telas" do desenho. Uma função por tela, do Retrato para linhas de texto: agora, planos, plano, frentes, mensagens, tempo, produto e ambiente, e o consumo. A tela agora abre com a `frases.agora`, e traz o plano em execução por etapa (estado, número, título, quem, hora e commit curto), quem espera por quem e os últimos acontecimentos. O tom e as cores são os de instalador/ui.py, sem importá-lo (D1). Largura de 60 a 120 colunas; todo texto dos outros passa pelo `texto.limpo`
- prova: com 1, 2 e 7 faixas, em 60, 80 e 120 colunas, nenhuma linha passa da largura e todas as tarefas aparecem; sem terminal, com `NO_COLOR` e em `TERM=dumb`, nenhum código de cor sai; com texto hostil plantado em todo campo de texto do Retrato, nenhuma sequência de terminal sai
- verifica: sh testar.sh tests/painel-terminal.test.py
- executor: pleno
- decidir: pergunta: título que não cabe na coluna: cortar com reticências | quebrar em duas linhas

### T-3515 — O consumo, quando a pessoa pede [concluida]
- refs: AC-3522
- depende: T-3501
- escreve: instalador/painel/consumo.py, pecas/claude/medir-consumo.py, pecas/claude/medir-consumo.test.py, tests/painel-consumo.test.py
- possui: Consumo
- le: Retrato, Lugar
- contexto: leia antes "Para quem executa"; D8 e D11. O medidor do pacote é o pecas/claude/medir-consumo.py; ele tira a raiz do projeto da pasta em que roda (linha 49), e o `medir_claude` (527) e o `medir_opencode` (732) só devolvem totais. Somar nele o custo por dia e modelo, sem mudar o relatório que ele imprime hoje. O `consumo.medir` o roda num processo à parte, com a `principal` do Lugar como pasta, os preços do `.claude/precos.json` do projeto e prazo de 60 s, e soma por dia e degrau nos últimos 7 dias. O resultado vai a `<comum>/prumo/painel/consumo.json`, com a hora. Nenhum texto de conversa sai dali: só número, dia e degrau
- prova: com conversas de mentira de três dias nos dois assistentes, os totais por dia somam o total do relatório do medidor; o relatório de hoje sai igual, byte a byte; sem o extra `custo`, sem preço, sem conversa ou fora do prazo, volta vazio com a frase que diz o que fazer, e nunca zero
- verifica: sh testar.sh tests/painel-consumo.test.py pecas/claude/medir-consumo.test.py
- executor: pleno
- decidir: pergunta: a saída por dia do medidor: uma opção nova que imprime JSON | uma função que o consumo.py importa no processo à parte

### T-3512 — Juntar tudo num Retrato [concluida]
- refs: AC-3503, AC-3505, AC-3519, AC-3520, AC-3521
- depende: T-3504, T-3505, T-3507, T-3508, T-3515
- escreve: instalador/painel/retrato.py, tests/painel-retrato.test.py
- possui: Leitura
- le: Retrato, Lugar, Achar, PlanoLido, Produto, Ambiente, Historia, Fatos, Consumo, Banca
- contexto: leia antes "Para quem executa"; P5, P7, P14 e P17. Portar prototipo/leitor.py:548-602, 629-709 e 833-863. A ordem das três fontes da hora (P14) mora aqui. Chama `fatos.notar_mudancas` depois de ler os planos e usa `consumo.guardado`; não busca no servidor. `espera` diz por quem cada coisa espera; `longe` traz as faixas de quem trabalha em outra máquina, com o último sinal enviado; os acontecimentos somam os fatos; o que cada leitor não conseguiu vai a `limites`. Os planos se leem oito por vez, e o que já foi lido fica em `<comum>/prumo/painel/lidos.json`, com a data e o tamanho de cada arquivo; o guardado por outra versão do painel se descarta. Fecham aqui, porque só aqui se veem todos os planos: o recado respondido ou fechado no arquivo de outro plano, que o plano.py deixa em `limites`; e a tarefa parada com o motivo, que saem dos recados `MONTAGEM` (prototipo/leitor.py:633-646), e não do validador. Os arquivos mudados vão ao `fatos.agora` pelo `git status -uall`; o `muda` de `quando` vazio não é hora; os `limites` do Lugar se juntam depois do `fatos.ler`
- prova: o Retrato de cada um dos 16 cenários passa no `contrato.conferir`; o plano que vai de um dev a dois guarda hora, autor e commit da tarefa concluída; na segunda leitura com um plano mudado, o validador roda uma vez só. Reprovam a versão que deixa o fato desta máquina passar por cima da história do git e a que esconde o que não leu
- verifica: sh testar.sh tests/painel-retrato.test.py
- executor: pleno
- decidir: pergunta: o validador que não responde a tempo num plano: usar o texto do plano com o aviso | mostrar o plano sem tarefas com o aviso

### T-3513 — O comando `prumo painel` [concluida]
- refs: AC-3508, AC-3511, AC-3514, AC-3517, AC-3522
- depende: T-3510, T-3511, T-3512
- escreve: painel.py, instalador/painel/gravar.py, instalador/painel/comando.py, bin/prumo.mjs, bin/prumo.test.mjs, package.json, tests/empacotamento.test.sh, tests/painel-comando.test.py, docs/DOCUMENTACAO.md, README.md
- possui: Comando
- le: Retrato, Lugar, Achar, Leitura, Historia, Consumo, Telas, Terminal, Banca
- contexto: leia antes "Para quem executa"; D1, D4, D6, D8, D12 e P12. `painel [tela] [--plano ID] [--sem-rede] [--json] [--remover] [-h]`, em que a tela é uma das oito ou `consumo`. O painel.py da raiz só chama o `comando.py`, como o ambiente.py faz. A ordem: achar o Lugar, buscar no servidor (salvo `--sem-rede`), ler, imprimir, gravar o desenho e a cópia do código, e dizer o caminho do README e como abri-lo no VS Code. Mostra o `erro.txt` do último redesenho e o tira quando dá certo. O `gravar` usa a `trava` da D6, escreve numa pasta temporária por processo ao lado e troca; guarda as imagens do desenho anterior mais uma vez. O comando entra em bin/prumo.mjs:82-132 e na condição da linha 165, que recusa comando desconhecido, no `files` do package.json:33 e no empacotamento.test.sh:63-66, 168 e 219; na documentação entra só a linha que o doc-comandos cobra. `--remover` é idempotente, tira só as pastas `painel` (a de cada pasta de trabalho também), e deixa os `fatos`, o `mapa` e os `escapes`. A cópia leva também o `catalogo.json` e a pasta `desenho/` com as fontes. O desenho se grava com `telas.desenhar(retrato, raiz=os.path.relpath(lugar.principal, lugar.painel))`: sem isso, os links quebram na segunda pasta de trabalho
- prova: pelo pacote montado com `npm pack`, em cada cenário, o comando sai 0, imprime e, onde há git e prumo, grava; o `git status` não muda; o `--json` passa no `contrato.conferir`; as chaves plantadas não aparecem em saída nem arquivo nenhum, nem com a leitura quebrada de propósito; a cópia em `codigo/` tem os quatro itens da D1, e o pacote dela se importa com `python3 -I`, sem o do kit no caminho; um processo morto no meio não trava o próximo; comando ou tela errada sugere o certo
- verifica: sh testar.sh tests/painel-comando.test.py bin/prumo.test.mjs tests/empacotamento.test.sh tests/doc-comandos.test.py
- executor: pleno
- decidir: pergunta: a troca do desenho sem deixar imagem quebrada na prévia aberta: arquivo a arquivo, com o README por último | a pasta inteira de uma vez
- justificativa_pleno: os caminhos são um comando só, do bin ao pacote; a repetição é pequena e cada ponto tem regra própria

### T-3514 — Os ganchos do git o redesenham [concluida]
- refs: AC-3512, AC-3513, AC-3516, AC-3524
- depende: T-3513
- escreve: instalador/painel/gatilho.py, pecas/hooks/aviso-painel, pecas/hooks/post-commit, pecas/hooks/post-checkout, pecas/hooks/post-rewrite, maquina.json, instalador/painel/catalogo.json, testar.sh, docs/DOCUMENTACAO.md, tests/painel-gatilhos.test.py, tests/painel-tempo.test.py, tests/manifesto.test.py, tests/instalacao.test.sh
- possui: Gatilho
- le: Lugar, Achar, Fatos, Leitura, Telas, Banca
- contexto: leia antes "Para quem executa"; D6, D7, D10, D12, D13 e P8. O `gatilho.py` espera o processo recebido terminar (até 5 s) e pede o redesenho; o laço do pedido e da trava é o da D6, com `signal.alarm(20)`. O aviso-painel, em sh: acha o `<comum>`, sai se não há `codigo/__main__.py` ou `python3`, solta a cópia com as três saídas fechadas e volta. Nos três ganchos, uma linha logo depois do cabeçalho, antes de qualquer `exit` e `trap`: `[ -f "$(dirname "$0")/aviso-painel" ] && sh "$(dirname "$0")/aviso-painel" $$`. O post-merge já passa pelo post-checkout. No maquina.json, o molde é a entrada do `frente-commit` (475-480). Peça nova muda a contagem do bloco tela em docs/DOCUMENTACAO.md:2268-2273. O tests/painel-tempo.test.py entra em SERIAIS (testar.sh:81), porque mede contra teto. Cada `aviso-painel` pede a frase dele no `catalogo.json`
- prova: a cópia roda com `python3 -I`, sem o pacote do kit no caminho; com o painel ligado, commit, troca de branch, merge e `commit --amend` mudam o README em até 5 s, com mensagem neutra ou não, e numa segunda pasta de trabalho mudam o da principal; com a cópia quebrada, sem `python3` e desligado, o comando sai igual, sem linha nova na tela; 10 pedidos seguidos dão no máximo 3 desenhos; o kit em versão mais nova para o desenho e põe a frase no topo; os tetos da AC-3513 e da AC-3516 passam em 20 pares
- verifica: sh testar.sh tests/painel-gatilhos.test.py tests/painel-tempo.test.py tests/gancho-devolve.test.py tests/manifesto.test.py tests/instalacao.test.sh tests/doc-telas.test.py pecas/hooks/mapa.test.sh tests/painel-ambiente.test.py
- executor: pleno
- decidir: portabilidade: como soltar o processo no Linux e no macOS para o git não esperar por ele: `&` do sh com as três saídas fechadas e `os.setsid` na cópia | `nohup`
- justificativa_pleno: cada gancho sai por um caminho diferente, e a linha tem de valer em todos sem tocar na lógica deles
- motivo_depende: ele grava com o `gravar.py` da T-3513 e roda a cópia que o comando deixa

### T-3518 — Os dois assistentes o redesenham [concluida]
- refs: AC-3511, AC-3512, AC-3513
- depende: T-3514
- escreve: instalador/painel/gatilho.py, pecas/claude/hooks/aviso-painel.sh, pecas/opencode/plugins/aviso-painel.js, pecas/claude/settings.json, pecas/spec/SKILL.md, manutencao/agentes/etapa.md, pecas/claude/agents/etapa.md, pecas/opencode/agents/etapa.md, maquina.json, instalador/painel/catalogo.json, docs/DOCUMENTACAO.md, tests/painel-assistentes.test.py, tests/painel-tempo.test.py, tests/settings.test.py, tests/manifesto.test.py
- possui: -
- le: Fatos, Banca
- contexto: leia antes "Para quem executa"; D7, D10, P7 e P8. O pedido ao executor passa a abrir com a linha `Tarefa: T-NNN`: escrever isso em pecas/spec/SKILL.md:146 e em manutencao/agentes/etapa.md:30, e rodar `python3 manutencao/gerar-agentes.py`. O gatilho lê só essa linha do pedido, como a trava-pleno já lê a `Decidir:`, e anota o `comeca` com o agente; sem a linha, só redesenha. O aviso-painel.sh entra no settings.json em PreToolUse `Agent|Task` e em Stop, no molde `[ -f ... ] || exit 0` dos avisos, com `timeout: 5`; ele passa o stdin à cópia solta (`exec 3<&0` e `<&3`). O aviso-painel.js segue o aviso-cache.js: `tool.execute.before` da `task` e `session.idle`, com o mesmo JSON do Claude Code, sem lançar nem tocar em `args`. No maquina.json, a do Claude Code no molde do `aviso-travas` (278-284) e a do OpenCode no do `aviso-cache` (78-84), as duas com `core`. Na seção 10 da documentação mudam a contagem ("quinze hooks"), o nome, a árvore e a linha "Hooks do runtime" ("dez avisos"). Cada `aviso-painel` pede a frase dele no `catalogo.json`. O `anotar` devolve False para nome de agente fora do formato: repetir com `agente=""`
- prova: o gancho registrado no settings.json, rodado como o Claude Code o roda, e o plugin, carregado pelo node, anotam a tarefa e redesenham em até 5 s, com um assistente só e com os dois; um pedido com chave plantada não deixa rastro em `.git/prumo`; pedido que cita outras tarefas anota só a da linha; com a cópia quebrada, o gancho sai 0 sem nada no stdout e o plugin não lança; o tempo a mais fica no teto. Uma sessão real do Claude Code e uma do OpenCode, com modelo de mentira local, mostram a tarefa no `agora`
- verifica: sh testar.sh tests/painel-assistentes.test.py tests/painel-tempo.test.py tests/settings.test.py tests/manifesto.test.py tests/doc-hooks.test.py tests/doc-telas.test.py tests/agentes.test.py tests/painel-ambiente.test.py
- executor: pleno
- decidir: portabilidade: como o plugin do OpenCode solta a cópia sem segurar a tarefa: `child_process.spawn` com `detached` e `unref` | o `$` do Bun
- justificativa_pleno: são dois assistentes, com contratos de gancho diferentes, e a regra do pedido que os liga
- motivo_depende: ele soma o verbo `assistente` ao `gatilho.py` que a T-3514 cria

### T-3519 — Instalar, atualizar e remover sabem dele [concluida]
- refs: AC-3514, AC-3524
- depende: T-3518
- escreve: instalar.py, atualizar.py, instalador/remocao.py, tests/painel-instalacao.test.py, docs/DOCUMENTACAO.md
- possui: -
- le: Banca
- contexto: leia antes "Para quem executa"; D12 e P12. No fim do `instalar`, uma linha diz como ver o painel. O `atualizar`, depois de gravar as peças, chama `gravar.codigo` quando a cópia existe. O `remover` chama `gravar.remover` e trata os fatos como já trata o `mapa`. O kit importa o painel; o painel não importa o kit (D1). A mudança do lugar do ambiente (`atualizar --escolhas`) não pede nada: o Lugar lê o kit.json a cada vez, e o teste prova isso
- prova: instalar, ligar, atualizar e remover num projeto da banca: a dica sai uma vez, a cópia troca de versão, o redesenho segue sem aviso, e o `remover` deixa o `.git/prumo` como estaria sem o painel, mais os fatos se ele guarda o mapa
- verifica: sh testar.sh tests/painel-instalacao.test.py tests/instalacao.test.sh tests/remocao.test.py tests/remover.test.py tests/atualizar.test.py tests/instalar-fim.test.py tests/doc-telas.test.py
- executor: pleno
- decidir: pergunta: a falha ao trocar a cópia no meio do `atualizar`: seguir e dizer no fim | tirar a cópia velha e pedir o comando
- motivo_depende: ele mexe nas mesmas telas da documentação, e prova os gatilhos dos assistentes depois da troca

### T-3516 — Todos os cenários, de ponta a ponta [concluida]
- refs: AC-3501, AC-3502, AC-3503, AC-3504, AC-3505, AC-3506, AC-3507, AC-3519, AC-3520
- depende: T-3519
- escreve: tests/painel-cenarios.test.py
- possui: -
- le: Banca, Comando, Gatilho
- contexto: leia antes "Para quem executa". Cada linha da tabela "Os cenários" do desenho tem ao menos um caso, montado pela banca e lido pelo pacote montado: instala, trabalha como o roteiro manda (entrega a tarefa, commita, marca concluída), lê o painel e confere o que a pessoa vê, na tela e no README. Inclui a volta inteira do dono: começa sozinho e só na máquina, passa os planos para o projeto com `atualizar --escolhas`, e o plano ganha o segundo dev. Rodar os casos ao mesmo tempo, até 8
- prova: cada linha da tabela tem um caso verde, e cada caso reprova quando se quebra de propósito a parte que ele cobre
- verifica: sh testar.sh tests/painel-cenarios.test.py
- executor: pleno
- decidir: depuração: o que falhar aqui se corrige na tarefa dona do arquivo, com o caso como prova
- motivo_depende: os casos provam o produto pronto, com a instalação e a atualização dele

### T-3517 — Quem chega descobre o painel [concluida]
- refs: AC-3518
- depende: T-3519
- escreve: README.md, docs/DOCUMENTACAO.md, CHANGELOG.md, COMO-REPLICAR.md, tests/doc-painel.test.py
- possui: -
- le: -
- contexto: leia antes "Para quem executa" e a seção "Limites aceitos". No README, uma linha em Comandos e uma pergunta frequente ("Como vejo o que está acontecendo no projeto?"); na DOCUMENTACAO, a seção do comando com a tabela dos cenários, o que cada tela responde, onde fica cada arquivo, o que o redesenha, como desligar e os limites; no COMO-REPLICAR, o que o assistente diz ao fim da instalação; no CHANGELOG, a entrada em Não lançado. Linguagem de quem chega: sem Retrato, faixa, fato, degrau nem gatilho soltos. Entram nos limites escritos: o `opencode.jsonc` não é lido; a conversa feita em outra pasta de trabalho não entra no consumo; a descrição de agente ou de skill aparece como está escrita
- prova: o teste confere que toda tela, toda opção e todo cenário do comando estão na documentação, e que nenhuma opção citada deixou de existir
- verifica: sh testar.sh tests/doc-painel.test.py tests/doc-comandos.test.py tests/doc-telas.test.py tests/sem-stack.test.py
- executor: pleno
- decidir: pergunta: onde a seção entra na DOCUMENTACAO: um capítulo próprio | dentro do capítulo dos comandos
- motivo_depende: a documentação descreve a instalação, os gatilhos e o comando como ficaram

### T-3520 — O fecho: o protótipo sai, e a trava é a mesma [concluida]
- refs: AC-3523
- depende: T-3516, T-3517
- escreve: docs/plans/281226-2-o-painel-no-computador/
- possui: -
- le: -
- contexto: leia antes "Para quem executa"; D10. `git rm` da pasta prototipo/, que fica no histórico; conferir com `git grep -n prototipo -- . ':!docs/plans'` que nada do produto aponta para ela
- prova: as duas verificações da AC-3523 passam, e a suíte inteira do kit também
- verifica: sh testar.sh
- executor: mecanico
- motivo_depende: o protótipo é a base dos portes, e só sai quando ninguém mais o lê
```

## Execução

- **Linha de base**, em 28/12/2026, no b13d056: 177 de 178 verdes. A que falhou, `tests/instalar-saida.test.py`, herdava o `COLORTERM` do terminal do VS Code, e o teste passou a limpá-lo; o código do kit não mudou.
- **T-3501**, pela sessão. O contrato ganhou o que faltava para as outras tarefas não divergirem: hora com formato conferido, acontecimentos em ordem, quem nunca vazio e a frase de cada espera e de cada acontecimento num lugar só. O git do painel não troca mais o `core.sshCommand` da pessoa nem abre janela de senha. Um teste cobra de todo módulo novo a D1 e a gramática do Python 3.8.
- **T-3500**, pelo `mecanico`, sem decisão em aberto. A linha `tarefa` do `--dados` ganhou a nona coluna, o estado. Medido em 82 planos e 392 tarefas: as oito primeiras colunas, as outras linhas e o código de saída são os de antes. Quem lê a saída lê por posição, e nenhum leitor mudou.
- **T-3502**, pelo `pleno`. Decidido: quando a pasta principal também não tem os planos, o painel fica nesta pasta e diz que as outras não foram olhadas; escolher entre elas seria adivinhar qual branch vale. O endereço do servidor sai sem porta, e fica vazio quando não dá para separar a senha com certeza. Achar o Lugar leva 35 ms neste repositório.
- **T-3507**, pelo `pleno`. Decidido: de dois começos da mesma tarefa sem fim no meio, vale o último, que é o que está rodando; o primeiro continua no arquivo. O último estado visto são as próprias linhas do registro, sem segundo arquivo. Nome de agente ou de plano com cara de chave ou de frase é recusado. Medido com 90 planos e 1.800 tarefas: 37 ms na primeira leitura e 9 ms na segunda.
- **T-3503**, pelo `mecanico`, sem decisão em aberto; a sessão da etapa corrigiu na revisão o resultado das tarefas, que se perdia quando o registro abre em negrito. Lidos os 82 planos deste repositório: 38 com as tarefas do validador e 44 só com o texto, sem perder nenhum. Com dois devs ou mais, a fundação soma uma faixa às da conta quando há tarefa dela (D3).
- **T-3504**, pelo `mecanico`, em duas voltas, com ajustes da sessão da etapa. O executor lia só a primeira linha do contexto de uma funcionalidade e escondia a linha com um tipo ou componente entre `<>`; os dois casos foram corrigidos. A funcionalidade sai do cabeçalho do arquivo dela, com o estado nas palavras do contrato.
- **T-3506**, pelo `mecanico`, sem decisão em aberto. O endereço de um link só sai relativo, http ou https, e o espaço no nome de um arquivo vira %20. A sessão da etapa apertou o teste, que aceitava como marca do painel qualquer `img` ou `a` do texto hostil. A tabela recebe a célula já em Markdown seguro.
- **T-3505**, pelo `pleno`. Decidido: a descrição de um agente ou de uma skill sai inteira, e quem desenha corta, porque a primeira frase diz quem ele é e só o desenho sabe a largura. Nome com um pedaço de 20 letras ou mais parece chave e não sai. Limite: a chave de pedaços curtos posta num campo de nome passa. Leva de 3 a 16 ms.
- **T-3515**, pelo `pleno`. Decidido: o medidor ganhou a opção `--por-dia`, que imprime uma linha de JSON; importar um arquivo com hífen em outro processo seria um segundo contrato. São hoje e os 6 dias anteriores, no fuso de quem lê. O relatório de antes saiu igual, byte a byte, em 64 rodadas. Limite: a conversa feita em outra pasta de trabalho não entra, porque o medidor lê a pasta principal.
- **T-3509**, pelo `pleno`, em duas voltas, porque a primeira caiu no limite de uso. Decidido: o grafo com mais de 5 etapas se quebra em blocos, um embaixo do outro; encolher 10 etapas na largura do README deixaria a caixa ilegível. A dependência que não vira seta fica escrita na caixa. A tarefa que um agente está fazendo aparece como "agora" mesmo que o arquivo do plano ainda não diga: `cartoes.ao_vivo` faz isso, e a tela o passa ao grafo e à lista de planos. Conferido com os olhos em 1, 2, 3 e 7 faixas, no claro, no escuro e no celular.
- **T-3511**, pelo `pleno`, em duas voltas, porque a primeira caiu no limite de uso. Decidido: o título que não cabe quebra entre palavras, em quantas linhas precisar; o terminal não tem onde mostrar o resto, e nada pode sumir. Comando para copiar não se parte. Tela ou plano que não existe lança `ValueError` com a frase pronta, e `com_cor` e `colunas` dizem ao comando se há cor e em que largura escrever. Lidas as nove telas em 60 e 100 colunas, com 1, 2 e 7 faixas e com o projeto vazio. O módulo está em 600 linhas, no teto.
- **T-3508**, pelo `pleno`. A hora e o autor são os do commit que marcou `[concluida]` e, sem ele, os do último commit: o conserto posterior não empurra o fim. Emenda: a mensagem e o mapa não ligam o commit de outra máquina com o ambiente à parte, e entrou o `Codigo-HEAD`. Medido em 81 planos e 1.033 commits: 0,5 s, dois ou três processos por leitura. Limites: o plano que só existe em outro branch não aparece, e o conflito de junção resolvido com um lado inteiro vale pelo estado mais adiantado.
- **T-3510**, pelo `pleno`, com ajustes da sessão da etapa. Decidido: sem nenhuma hora não há linha do tempo desenhada, e a tela diz por quê; uma moldura vazia não informa nada. A página que passaria de 400 KB continua em outra (`<nome>.parte-2.md`). `telas.desenhar` ganhou `raiz`, o caminho do painel até o projeto: sem ele, os links quebram na segunda pasta de trabalho. Vistas as telas do exemplo, de um dev, de sete, do projeto vazio e deste repositório. As deste repositório mostraram o que o exemplo escondia: 46 linhas de "Não deu para ler" em toda tela, agora 3, com a lista recolhida, e recados de planos concluídos pedindo resposta, agora no histórico. Medido neste repositório: 81 planos em 195 arquivos e 6,3 MB, em 0,9 s.
- **T-3512**, pelo `pleno`. Decidido: o plano em que o validador não responde a tempo aparece com o texto, sem as tarefas e com o aviso, e não se guarda; ler as tarefas do texto seria um segundo leitor do mesmo formato, e a leitura seguinte tenta de novo. O `lidos.json` vale pela data e pelo tamanho do arquivo, ou pelo conteúdo quando o plano é de outro branch, e se descarta inteiro quando muda o validador ou o código que lê os planos. Emenda: a Leitura lê também os planos dos outros branches (o da integração, o de cima deste e os das frentes), porque sem eles a pergunta que o outro dev enviou não aparece. Medido neste repositório, com 81 planos: 0,74 s na primeira leitura e 0,45 s na segunda, com 38 chamadas ao validador e depois nenhuma.
- **Correção depois da etapa 4**, da sessão, ao olhar as telas: o README e o terminal contavam diferente os recados de plano fechado, as tarefas sem estado e o "não deu para ler"; o que os dois dizem igual passa a morar em `frases.py`. A tela Ambiente dizia que os ganchos do git eram de outra ferramenta e, embaixo, que estavam desligados.
- **T-3513**, pelo `pleno`, com ajustes da sessão da etapa. Decidido: o desenho troca arquivo a arquivo, com o README por último. O nome de cada imagem sai do conteúdo dela, e a prévia aberta continua inteira até a troca; a pasta inteira de uma vez teria um instante sem nada no lugar. O `--json` não grava o painel nem o liga, e sai 0 também onde não se pode escrever. Lidas as telas de sete cenários pelo pacote montado: o comando do primeiro passo passou a fechar a linha, porque o ponto depois dele ia junto na cópia. Medido no projeto da equipe: 0,20 s na primeira vez e 0,14 s nas outras; a cópia do código tem 472 KB. Emenda: o `tests/raiz.test.py`, que lista os arquivos da raiz, ganhou o `painel.py`; o README e a DOCUMENTACAO não mudaram, porque nenhum teste cobra linha neles. Limite: o Ctrl+C no meio da busca deixa o `git fetch` acabar sozinho.
- **T-3510**, refeita a pedido do dono em 29/12/2026: os "Últimos 7 dias" confundiam com a escala de horas. Agora há uma coluna por dia e uma linha por pessoa, com o número de prontas, as etiquetas das tarefas, os commits e os recados; no celular, um dia por linha. Na Linha do tempo só a semana mais nova abre. A tarefa sem dia anotado é dita em texto.
- **T-3514**, pelo `pleno`, com ajustes da sessão da etapa. Decidido: `&` do sh com as três saídas fechadas e `os.setsid` na cópia; o `nohup` só ignora o fechar do terminal e deixa o processo no grupo de quem commitou. A cópia fecha também os outros descritores que herdou, para quem lê o git por um pipe não esperar por ela. O teto de 20 s é de outra linha de execução, porque a principal pode estar presa nas que leem; o `signal.alarm`, em 25 s, é a reserva. O pedido leva a pasta de onde veio, uma linha por pedido. Emenda: o `prumo painel`, que também segura a trava, atende na saída o que ficou pedido. Medido em 20 pares, contra o gancho sem a peça: 3,8 ms a mais por commit; 80 planos em 0,77 s do zero e 0,57 s com um mudado. Vistos commit, troca de branch, merge, amend e rebase nas duas pastas de trabalho: o README muda em cerca de 0,2 s. Limite: o pedido em que o teto estoura não se repete sozinho; o próximo commit, ou o comando, redesenha.
- **T-3518**, pelo `pleno`, cortado pelo limite de uso no fim e fechado pela sessão da etapa. Decidido: `child_process.spawn` com `detached` e `unref`, que vale no Bun do OpenCode e no node do teste; o `$` do Bun só existe lá e não solta o processo do grupo. O plugin lê o `.git` do disco, e com o painel desligado não abre processo nenhum. No Claude Code, a pasta de trabalho vem do `cwd` do gancho, quando ela é deste projeto; senão, vale a pasta em que a conversa abriu. Medido em 20 pares: 3,1 ms a mais na tarefa entregue e 3,0 ms no fim da resposta, no Claude Code; 3,4 ms e 3,5 ms, no OpenCode. Uma sessão real de cada um (Claude Code 2.1.358 e OpenCode 1.19.5, no terminal), com modelo de mentira e sem rede de fora: a tarefa aparece no `agora` em menos de 0,3 s, e o fim da resposta redesenha mesmo com a sessão já fechada. Limites: no Claude Code, o pedido com mais de cem mil caracteres pode chegar cortado, e aí o painel só se redesenha; o agente anotado é o pedido, mesmo quando a `trava-pleno` o troca; o OpenCode 2 não carrega os plugins do kit.
- **Correção depois da etapa 7**, da sessão, pelos dois achados do juiz de segurança. Num clone parcial, o redesenho ia ao servidor a cada commit; agora nenhuma leitura do git usa a rede. Com o painel em duas pastas de trabalho e uma tarefa em estado diferente em cada uma, cada redesenho somava duas mudanças falsas ao registro, sem fim; agora a que já está lá não entra de novo. Os casos novos reprovam no código de antes.
- **T-3519**, pelo `pleno`, com ajustes da sessão da etapa. Decidido: se a cópia não troca, o `atualizar` segue e diz no fim, numa linha com o comando; o que impede trocar costuma impedir apagar, e apagar desligaria o painel sem a pessoa pedir. A cópia troca antes de o projeto anotar a versão nova, e o gancho que dispara no meio não deixa o aviso de parada. O kit chama o painel por um lugar só, `instalador/com_painel.py`. O `remover` tira o painel de todas as pastas de trabalho, antes do resto e sem backup, e a falha dele não muda o código de saída. Vistas pelo pacote montado a instalação, a atualização, a remoção e as falhas: a dica saía também na subpasta de um repositório, que o painel não mostra, e deixou de sair. Limite: se o `instalar` para numa falha dele depois de trocar as peças, a linha da falha do painel não sai naquela vez.
- **O portão da etapa 8** saiu vermelho duas vezes, cada uma num teste vizinho (`instalar-linguagem` e `instalar-equipe`). A causa é anterior a este plano: o `instalar-perguntas.test.py` gravava por um instante no `instalador/perguntas.py` do próprio kit, a versão que o `git describe` dá virava `-dirty`, e quem estava entre um `instalar` e o seguinte deixava de estar em dia. Reproduzido no 637a636. A mutação agora é só na memória, e um caso cobra que o arquivo do kit não muda.
- **T-3516**, pelo `pleno`, com ajustes da sessão da etapa. As doze linhas da tabela viraram 17 casos, 8 ao mesmo tempo, com um `npm pack` só: 32 s aqui, 41 s em 4 núcleos, e verde também no Python 3.8. As 24 mutações, em cópias, reprovaram. Os casos acharam três defeitos, corrigidos na origem: o cartão do recado cortava o número, que é o que se diz ao assistente, e nunca mostrava a hora; a tela Frentes dizia que a Fundação conduz o plano, como se fosse pessoa; e, no terminal, o papel sem modelo escolhido saía em branco. O texto antes da primeira seção de um plano saía como "Sem título" e passou a "O começo do arquivo".
- **T-3517**, pelo `pleno`. Decidido: um capítulo próprio na DOCUMENTACAO, o 8B, logo depois do fluxo de trabalho; quem quer ver o andamento não o procuraria no capítulo do instalador, e nada se renumera. O teste lê as telas e as opções do código e as doze situações do desenho, e reprova a falta de cada uma. Cada limite escrito foi conferido no código ou nesta seção. A documentação não promete que a prévia do VS Code muda sozinha, porque isso segue em NÃO CONFERIDO. Pendência do lançamento: os comandos citam `@1.11.0`, que não tem o painel; o commit de versão troca o número antes de isto chegar à `main`.
- **Python 3.8**, em 29/12/2026, no 9df9539: os 17 testes do painel e 3 vizinhos passam no 3.8.20, no Linux; no 0822dc2, a suíte inteira do kit, 197 de 197.
- **Correção depois da etapa 9**, pelo `pleno`. Num projeto novo, o que a spec ainda não tem saía em "Não deu para ler", como se fosse falha; agora a tela Produto diz o que falta e como ter, e só o que existe e não abre fica lá. O redesenho encerrado pelo teto deixava uma pasta vazia no `/tmp`; a pasta agora só existe durante a leitura de um plano de outro branch.
- **Correção da revisão final**, pelo `pleno` e pela sessão. A tela Agora tem uma linha por pessoa, com o envio mais novo; a frente que esta máquina assumiu com outro nome é da própria pessoa; o servidor sem endereço para mostrar não vira "Sem servidor"; o extra que a instalação não anota se vê pela peça dele; o recado `MONTAGEM` para só a tarefa afetada; e o topo mostra o plano que está andando. Cada um tem caso que reprova no código de antes. Limite: o nome escrito à mão no plano, diferente do nome do git e sem o `assumir`, continua a parecer de outra pessoa.
- **T-3520**, pela sessão, sem decisão em aberto: o protótipo saiu, e nada do produto aponta para ele.
- **Condução**: neste Claude Code (2.1.35x) o `condutor` não consegue esperar a `etapa` que mandou: o harness lhe cobra o relatório assim que ela para com um comando em segundo plano. A sessão manda cada etapa direto. Vai ao kit como pendência, porque a skill `spec` diz que a cadeia fecha.
- **Pendência do kit**: a `trava-pleno` trata como vazia a linha `Decidir:` que tem `<`.
- **CI** no 78f65a6: as três máquinas verdes, 198 testes em cada uma. No 3b78d69 caiu um caso do `painel-fatos.test.py`, que comparava a hora como texto e só passava no fuso de Brasília.
- **T-3518**, reaberta em 30/12/2026: na extensão, a sessão abriu o pedido com frase própria, e nada se anotou. A D7 mudou: vale o único `T-NNN` da primeira linha do pedido ou, sem um só, o do título; agente que só lê conta apenas com a linha exata `Tarefa: T-NNN`.
- **T-3514 e T-3519**, reabertas em 30/12/2026 pelo juiz da versão: os ganchos registrados como instância não chegavam a quem atualiza da 1.11.0. Os quatro passaram a peça do kit; o editado fica, e o `atualizar` diz qual.

## NÃO CONFERIDO

Nada em aberto.

Conferido:
- A prévia do VS Code se redesenha sozinha com o README dentro de `.git/prumo`: o dono viu na tela, em 30/12/2026, com duas tarefas andando.
- A extensão do VS Code solta os dois gatilhos: na mesma prova, a T-003 e a T-004 entregues por ela entraram no registro com o `mecanico`.
- O macOS: as três máquinas do CI verdes no 78f65a6.

## Conferência

Painel: 2 juízes · coerência e execução · trava e segurança, em 28/12/2026
Acima do painel: direção, plano que esperou na fila

- direção · juiz-medio · 2 BLOQUEIA, 9 CORRIGE, 4 NOTA
- trava e segurança · juiz-medio · 1 BLOQUEIA, 6 CORRIGE, 4 NOTA
- coerência e execução · juiz-medio · 5 BLOQUEIA, 12 CORRIGE, 1 NOTA

Aceitos: os 8 BLOQUEIA e o que não está em Rebatidos. A linha `Tarefa: T-NNN` abre o pedido, e o gancho só lê ela (D7, T-3518). Entraram os AC de Agora, Mensagens e Linha do tempo (AC-3519 a AC-3521). A tela Ambiente mostra nome e contagem, nunca o texto (D14), e as chaves se plantam em todos os lugares. O disparo vai no começo do gancho, antes de qualquer saída (D7). A documentação que um teste cobra anda com a tarefa que a quebra. Todo `contexto` aponta para "Para quem executa". Os contratos têm nome, função e retorno, e a banca, 16 cenários que montam. A trava em arquivo é a do sistema e vale para o comando e o redesenho (D6). Nada da pasta do projeto é executado (D11).
Rebatidos: 4. Pôr a pasta do painel na lista da guarda: a trava não muda, por decisão do dono (D10), e a pasta entra em Limites aceitos. O disparo por `trap ... EXIT`: o post-commit e o post-rewrite já têm um, e o segundo apagaria o primeiro. Fatia fina primeiro, e os três riscos ensaiados antes: a fatia fina é o protótipo, visto e aprovado pelo dono em 25/12/2026; a leitura de uma linha do pedido já roda nos dois assistentes, na trava-pleno; e o lugar do README é uma linha do Lugar. Cortar o consumo: o gráfico está no exemplo aprovado; saiu do redesenho e da junção, e se mede a pedido (D8).
Ao dono: o que o outro dev faz agora só se vê na entrega 2 (Fora de escopo).
Fechamento: juiz-medio · não fecha, com 0 BLOQUEIA, 4 CORRIGE e 1 NOTA, todos de texto e corrigidos acima: a regra que cobrava do executor o caso de outra tarefa; a prova da cópia uma tarefa antes do código que ela roda; os 16 cenários sem a lista; a linha `Tarefa:` fora da D7. Nos quatro pontos rebatidos, ele não achou erro. Pela regra do kit não há segunda rodada: o veredito vai ao dono.

Depois da etapa 7, em 29/12/2026, sobre o código da T-3500, da T-3514 e da T-3518:

- trava e segurança · juiz-forte · 0 BLOQUEIA, 2 CORRIGE, 2 NOTA

Aceitos: os 2 CORRIGE, com caso de teste, e a frase larga demais no `git.py`.
Fora do plano, para o kit: o `python3 -` do `post-commit`, anterior ao painel, roda sem `-I` e importa módulo da pasta do projeto quando o `PYTHONPATH` da pessoa aponta para ela.

Revisão final, em 29/12/2026, sobre a entrega inteira, no 0822dc2:

- coerência e execução · juiz-forte · 0 BLOQUEIA, 2 CORRIGE, 4 NOTA. As verificações dos 25 AC passam.

Aceitos: os 6, corrigidos com caso de teste, fora o parâmetro sem uso, que só saiu.

## Aprovação

Em 28/12/2026 o dono pediu: "trabalhe o plano e deixe profissional para todos os cenários [...] Entregue o painel funcional e profissional". No mesmo dia, à pergunta se eu podia seguir com a comparação de versão no lugar da conferência da cópia, e sem tocar na trava, respondeu: "Faça como um Engenheiro Senior em SDD faria". As decisões D1 a D14 e as das linhas `decidir` foram tomadas por delegação dele. Nenhuma sobe nada a servidor, publica ou muda o que a equipe vê.

Ainda em 28/12/2026, com o "não fecha" do último juiz e os quatro acertos de texto à vista, a pergunta foi se eu podia construir o painel só neste computador e, em seguida, fechar o furo das chaves no gancho de commit, sem enviar nem publicar nada. A resposta: "Faça como recomendado". Vale para este plano e para o [281226-3](281226-3-o-segredo-nao-sobe.md), nesta ordem. Enviar ao GitHub, juntar na `desenv`, criar tag e publicar continuam a pedir o sim dele: até lá os commits ficam no branch `exec/251226-2`, e o CI fica por conferir.
