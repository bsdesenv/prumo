# Nenhuma chave sobe com o ambiente

> 28/12/2026 · kit `prumo` · plano · status: aprovado · devs: 1 ·
> Achado na avaliação do painel, em 28/12/2026. O dono deu o sim no mesmo dia e o confirmou em 01/01/2027 (ver Aprovação), depois de passarem à frente as [frentes](311226-nenhuma-frente-solta.md), o [comando no projeto](311226-2-o-comando-no-projeto.md) e o [010127](010127-do-sim-a-entrega.md).
> Lema: a chave para antes de entrar na história, e o jeito certo de escrevê-la nunca é barrado.

pode sair: não — as 4 tarefas estão feitas; falta o CI no envio da `desenv`, e a versão pede o aval do dono.

## Contexto

O login do Claude, o do OpenCode, a credencial do git, o token do `gh` e a chave SSH ficam na pasta pessoal, e nenhum deles sobe com o ambiente: provado com chaves falsas, com o ambiente à parte e com ele no projeto. O furo é a chave que alguém grava **dentro** do projeto, num `.mcp.json`, num `opencode.json` ou num `CLAUDE.md`.

Medido em 28/12/2026, na 1.11.0, com chaves geradas na hora:

| Onde o ambiente mora | O que acontece com a chave |
|---|---|
| Num repositório à parte | o `ambiente enviar` procura segredo antes de sair, e das 13 formas comuns de escrever uma chave acha 4 |
| No repositório do projeto | ninguém procura: a trava de commit olha o nome do arquivo, não o que está escrito nele. As 8 chaves plantadas subiram, com a trava ligada |

As 13 formas:

| Forma | Hoje |
|---|---|
| `ghp_...` solta, `X_API_KEY` em `env`, `apiKey`, `--token=valor` | acha |
| `Authorization: Bearer`, `Authorization: Basic`, `x-api-key` | passa |
| `--api-key valor`, `--api-key=valor`, `--token valor` | passa |
| `sk-ant-...`, `sk-proj-...` e `npm_...` soltas num texto | passa |

E o erro contrário, que hoje só aparece no envio e passaria a aparecer em todo commit de spec e de plano: a varredura recusa `"apiKey": "{env:MINHA_CHAVE}"`, que é como o OpenCode lê a chave sem gravá-la, o endereço de banco que traz `${DB_USER}` e `${DB_PASS}` no lugar do usuário e da senha, `${API_KEY:-...}`, `${input:github_token}`, `process.env.API_TOKEN`, e também prosa, como `- senha: obrigatória`.

O `.claude/settings.local.json` também sobe com o projeto em dois casos: quando já estava no git, e quando o projeto tinha um `.claude/.gitignore` sem a linha dele. O instalador avisa, e nada impede.

## Fora de escopo

- Procurar chave no código do projeto. Cada equipe tem a sua ferramenta, e teste com chave de mentira é comum: a trava olharia o que não é do kit.
- Tirar da história a chave que já subiu. Só trocar a chave no serviço resolve, e a tela diz isso.
- Uma lista de todos os serviços. Entram os formatos dos dois assistentes, o do npm e os cabeçalhos e opções que servem a qualquer serviço; o resto é o nome da variável que acha.

## Decisões

- **D1. Uma lista só, para os dois lugares.** Os formatos, o juízo e a máscara saem do `varredura.py` para `pecas/scripts/segredos.py`. O envio do ambiente à parte e a trava de commit leem dali. O que o envio recusa hoje, sendo chave, continua recusado.
- **D2. Com o projeto, a parada é no commit, e não no push.** Depois do commit a chave já está na história, e tirá-la pede reescrever.
- **D3. Só o ambiente.** A trava olha os arquivos dos quatro grupos (spec, planos, agente e instruções). Em arquivo de código ela não entra.
- **D4. O que é chave, e o que não é.** Formato com começo conhecido pede o tamanho dele: `npm_` com 36 letras e números, `sk-` com 20 ou mais; por isso `npm_config_cache` passa. O valor de um cabeçalho ou de uma opção pede 16 caracteres ou mais, com letra e número; por isso `--token abc` passa. Referência não é chave, sozinha ou dentro de um endereço: `${VAR}`, `$VAR`, `${input:x}`, `{env:VAR}`, `{file:caminho}`, `process.env.VAR` e o marcador `<...>`; o valor padrão de um `${VAR:-valor}` é julgado como valor. Num arquivo de texto (`.md`), o valor só de letras é prosa e passa. Num arquivo de configuração, vale a regra de hoje.
- **D5. O escape é como os outros.** `SEGREDO_OK="<motivo>"`, com 10 letras ou mais, gravado em `prumo/escapes`. Ele solta os achados daquele commit, e a tela lista cada um, mascarado. O motivo que traz uma chave é recusado e não se grava. O assistente não o usa por conta própria: a mensagem diz que é decisão da pessoa.
- **D6. O que é de cada pessoa para pelo nome.** O `settings.local.json`, o `.credentials.json` e o `auth.json`, dentro de `.claude/` ou `.opencode/`, em qualquer pasta. Eles têm lista própria no `pre-commit`, casada pelo nome do arquivo: a que existe casa pelo começo do caminho, a partir da raiz, e o teste dela troca a lista inteira.
- **D7. A safety-net não muda.** Decisão do dono, de 28/12/2026. Quem para a chave é a trava de commit, que é um gancho do git, e a varredura do envio. Nenhuma tarefa toca nos arquivos dela, que a D10 do [281226-2](281226-2-o-painel-no-computador.md) nomeia, e no fecho `git diff --name-only <o commit "281226-3 aprovado"> -- pecas/claude/hooks/safety-net.sh pecas/claude/hooks/guarda pecas/opencode/plugins/safety-net.js pecas/opencode/plugins/safety-net.test.mjs tests/guarda 'tests/guarda-*.test.py'` sai vazio. No `maquina.json`, que não é dela, só entra a linha da peça nova.
- **D8. A chave nunca aparece inteira.** Nem na tela, nem no registro dos escapes, nem na conversa do assistente que rodou o commit: só os quatro primeiros caracteres, como a varredura já faz.
- **D9. Só se cobra o que a pessoa escreveu.** Num merge, é novo o que difere de todos os lados, como a varredura já faz no envio. A linha que veio do colega, e o arquivo dele, não param o merge de ninguém.
- **D10. O arquivo é o contexto, e a linha nova é o que se cobra.** O juízo lê o arquivo inteiro, para ver que `"--api-key"` está numa linha e o valor na seguinte, e relata só o achado cujo valor está numa linha nova.

## Limites aceitos

Escritos também para quem usa (AC-3607):

- Só os arquivos do ambiente: código, e um `CLAUDE.md`, `AGENTS.md` ou `.mcp.json` fora da raiz, ficam de fora.
- Sem a trava de commit não há parada: o clone em que ninguém a ligou, e o `--no-verify`.
- O git não chama a trava no cherry-pick, no revert, no rebase e no merge sem conflito.
- Arquivo binário ou em UTF-16 não é lido.

## Histórias

### US-3600 — A minha chave não sai da minha máquina

Como quem configura o assistente, quero que uma chave escrita por engano pare antes de sair, para não ter de trocá-la às pressas.

#### AC-3600 — As formas comuns de escrever uma chave

- **Dado** um arquivo do ambiente com uma chave numa das 13 formas da tabela medida
- **Quando** ele vai sair no `ambiente enviar`
- **Então** o envio recusa e diz o arquivo, a linha e o tipo, com o valor mascarado

Verificação:
1. `grep -qF -e 'as 13 formas de chave são achadas' tests/segredos.test.py && sh testar.sh tests/segredos.test.py`

#### AC-3601 — O jeito certo passa

- **Dado** a configuração que aponta para uma variável, em todas as formas da D4, o texto que só cita a opção e a frase de spec que fala de senha
- **Quando** ele vai sair
- **Então** nada é recusado
- **E** nenhum arquivo que o kit instala é recusado, nem os planos e a documentação deste repositório

Verificação:
1. `grep -qF -e 'a referência, o texto que só cita a opção e a prosa passam' tests/segredos.test.py && sh testar.sh tests/segredos.test.py`
2. `grep -qF -e 'nenhum arquivo que o kit entrega, nem os docs dele, é recusado' tests/segredos.test.py && sh testar.sh tests/segredos.test.py`

#### AC-3602 — Com o projeto, a chave para no commit

- **Dado** o ambiente no mesmo repositório do projeto, com a trava de commit ligada
- **Quando** alguém commita um arquivo do ambiente com uma chave, também com acento ou espaço no nome, ou com a opção numa linha antiga e o valor na nova
- **Então** o commit é recusado antes de a chave entrar na história, com o arquivo, a linha e o que pôr no lugar
- **E** a chave inteira não aparece em saída nenhuma
- **E** arquivo de código com uma chave de teste não é olhado

Verificação:
1. `grep -qF -e 'a chave num arquivo do ambiente para no commit' pecas/hooks/versionamento.test.sh && sh testar.sh pecas/hooks/versionamento.test.sh`
2. `grep -qF -e 'a chave inteira não aparece na recusa nem no escape' pecas/hooks/versionamento.test.sh && sh testar.sh pecas/hooks/versionamento.test.sh`
3. `grep -qF -e 'arquivo fora do ambiente não é olhado' pecas/hooks/versionamento.test.sh && sh testar.sh pecas/hooks/versionamento.test.sh`

#### AC-3603 — O que é de cada pessoa nunca vai

- **Dado** o `settings.local.json` ou um arquivo de login do assistente dentro do projeto, na raiz ou numa subpasta
- **Quando** alguém o commita, também quando ele já estava no git
- **Então** o commit é recusado, com o comando que o tira do git sem apagar do disco e o aviso para a equipe
- **E** o commit que só tira o arquivo do git passa

Verificação:
1. `grep -qF -e 'settings.local.json e login do assistente param no commit' pecas/hooks/versionamento.test.sh && sh testar.sh pecas/hooks/versionamento.test.sh`
2. `grep -qF -e 'tirar o settings.local.json do git passa' pecas/hooks/versionamento.test.sh && sh testar.sh pecas/hooks/versionamento.test.sh`

#### AC-3604 — Quem tem certeza passa

- **Dado** um achado que a pessoa sabe que não é chave
- **Quando** ela commita com `SEGREDO_OK="<motivo>"`
- **Então** o commit passa, e o motivo fica no registro dos escapes
- **E** sem motivo, com menos de 10 letras, ou com uma chave dentro dele, continua recusado e nada se grava

Verificação:
1. `grep -qF -e 'SEGREDO_OK com motivo passa e fica registrado' pecas/hooks/versionamento.test.sh && sh testar.sh pecas/hooks/versionamento.test.sh`
2. `grep -qF -e 'SEGREDO_OK sem motivo, ou com a chave no motivo, não passa' pecas/hooks/versionamento.test.sh && sh testar.sh pecas/hooks/versionamento.test.sh`

#### AC-3605 — Se já foi

- **Dado** uma chave que já está no servidor
- **Quando** a recusa aparece
- **Então** a tela diz para trocar a chave no serviço, porque tirar do arquivo não tira da história

Verificação:
1. `grep -qF -e 'a recusa diz para trocar a chave que já subiu' pecas/hooks/versionamento.test.sh && sh testar.sh pecas/hooks/versionamento.test.sh`

#### AC-3606 — O merge do colega não me prende

- **Dado** um merge com conflito só no código, em que o outro lado traz uma linha com chave no `CLAUDE.md` e o `settings.local.json` dele
- **Quando** a pessoa resolve o conflito e commita
- **Então** o commit passa
- **E** a chave que ela mesma escreve ao resolver um conflito num arquivo do ambiente é recusada

Verificação:
1. `grep -qF -e 'o que veio do outro lado do merge não é cobrado' pecas/hooks/versionamento.test.sh && sh testar.sh pecas/hooks/versionamento.test.sh`
2. `grep -qF -e 'a chave escrita ao resolver o conflito para' pecas/hooks/versionamento.test.sh && sh testar.sh pecas/hooks/versionamento.test.sh`

#### AC-3607 — Quem lê sabe onde ela não olha

- **Dado** alguém lendo o README ou a documentação para saber se a chave dele está segura
- **Quando** chega à parte das chaves
- **Então** vê onde a chave para e cada um dos limites aceitos, pelo nome

Verificação:
1. `grep -qF -e 'a documentação nomeia cada limite da procura de chave' tests/doc-ambiente.test.py && sh testar.sh tests/doc-ambiente.test.py`

## Contratos

- **Segredos** (`pecas/scripts/segredos.py` no kit, `spec/_fontes/segredos.py` no projeto, no grupo `versionamento` do `maquina.json`):
  - `julgar(caminho, texto, novas=None, termos=())` devolve uma lista de `Achado(linha, tipo, mascarado, no_lugar)`. O `texto` é o arquivo inteiro; `novas` são os números das linhas que se cobram, e None cobra todas. O `no_lugar` é a forma certa para aquele arquivo: `${VAR}` no `.mcp.json`, `{env:VAR}` no `opencode.json`, o nome da variável num texto.
  - `mascara(valor)` é a de hoje: os quatro primeiros caracteres e `***`.
  - `python3 segredos.py --commit` lê o índice do git, só os caminhos dos quatro grupos, imprime um achado por linha e sai 0 sem achado, 1 com achado e 2 quando não conseguiu ler. O `pre-commit` barra no 1; no 2, avisa e segue.

## Grafo de execução

```plano
limite: 2
devs: 1
depois: 010127-do-sim-a-entrega
justificativa: quatro tarefas; o gargalo é a lista única, que as outras leem
motivo_serial: a lista única precisa existir antes de a trava de commit e o envio lerem dela

### T-3600 — Uma lista só de formatos, e as formas que faltam [concluida]
- refs: AC-3600, AC-3601
- depende: -
- escreve: pecas/scripts/segredos.py, instalador/ambiente/varredura.py, instalador/ambiente/sobreposto.py, tests/segredos.test.py, tests/ambiente-varredura.test.py
- possui: Segredos
- le: -
- contexto: D1, D4, D8 e D10, e o contrato Segredos. Sai de varredura.py:95-120 e 168-180 o que julga uma linha, menos o `_HUNK` da 117, que é do diff; e a `mascara`, da 152. A cópia da varredura no git do ambiente à parte nasce no `copiar_ganchos` (sobreposto.py:249-253), que passa a levar os dois arquivos: o ambiente que já existe os recebe no `atualizar --aplicar`, e a varredura antiga sozinha não pode quebrar. Primeiro mover, com os testes de hoje verdes; depois somar as formas da tabela e as exceções da D4
- prova: ANTES, 4 das 13 formas são achadas e `{env:VAR}` é recusado; DEPOIS, 13 e nenhuma recusa indevida nos casos da D4, entre eles `npm_config_cache`, `--token abc`, `- senha: obrigatória`, `password: required,` e o endereço de banco com `${DB_USER}` e `${DB_PASS}`. Todo caso de recusa dos testes de hoje continua recusado. Reprovam a versão que barra o texto que só cita a opção e a que barra um arquivo que o kit entrega
- verifica: sh testar.sh tests/segredos.test.py tests/ambiente-varredura.test.py tests/ambiente-enviar-so.test.py tests/ambiente-segredo-que-saiu.test.py
- executor: pleno
- decidir: pergunta: o par opção e valor que cai em duas linhas: ler o arquivo como JSON quando ele é | olhar a linha seguinte em qualquer arquivo

### T-3601 — A chave para no commit, com o projeto [concluida]
- refs: AC-3602, AC-3604, AC-3605, AC-3606
- depende: T-3600
- escreve: pecas/hooks/pre-commit, pecas/hooks/versionamento.test.sh, maquina.json, tests/manifesto.test.py, docs/DOCUMENTACAO.md
- possui: -
- le: Segredos
- contexto: D2, D3, D5, D8, D9 e D10. O modo `--commit` do segredos.py já lê o índice; aqui ele ganha o merge (o que difere de todos os pais, como o `_da_juncao`, varredura.py:308-329) e os nomes com acento e espaço (`-z` e `core.quotePath=false`), e o pre-commit o chama. Os quatro grupos estão em instalador/destinos.py:50-55, e a lista vai com a peça, porque o projeto não tem o instalador. Os escapes moram em `<git-common-dir>/prumo/escapes`, como em pecas/hooks/commit-msg:66 e spec-acompanha:121. Sem `python3`, avisa e segue, como o resto do gancho. Peça nova muda a contagem de arquivos do bloco `tela` da seção 16B.3 de docs/DOCUMENTACAO.md (a linha `Instalado ... arquivos`)
- prova: ANTES, cada uma destas entra na história: `apiKey` no opencode.json; `Bearer`, `env` com nome de chave, `env` com nome qualquer e um `ghp_`, e `--api-key` no `.mcp.json`; `sk-ant-` e `glpat-` no meio de uma frase do CLAUDE.md. DEPOIS, nenhuma entra, e o commit do código com uma chave de teste segue. Cobrem também: `commit -a`, `--amend`, arquivo renomeado, nome com acento e espaço, e a opção na linha antiga com o valor na nova. Reprovam a versão que olha linha que já estava no arquivo e a que imprime a chave inteira
- verifica: sh testar.sh pecas/hooks/versionamento.test.sh pecas/hooks/mensagem-neutra.test.sh tests/manifesto.test.py tests/segredos.test.py tests/doc-telas.test.py tests/instalacao.test.sh
- executor: pleno
- decidir: trava: a recusa precisa parar a chave sem deixar a pessoa presa num falso achado

### T-3602 — O que é de cada pessoa para pelo nome [concluida]
- refs: AC-3603, AC-3606
- depende: T-3601
- escreve: pecas/hooks/pre-commit, pecas/hooks/versionamento.test.sh, instalador/pendencias.py, tests/instalar-pendencias.test.py
- possui: -
- le: -
- contexto: D6 e D9. Lista própria no pre-commit, ao lado da NAO_VERSIONAR (31), que não muda: o versionamento.test.sh:44 troca aquele bloco inteiro, e o tests/atualizar-ajustes.test.py:75 o edita. Casa pelo nome do arquivo, sob `.claude/` ou `.opencode/`, em qualquer pasta, com a leitura do índice por `-z`. A recusa segue a de 151-176, com o `git rm --cached` e o aviso para a equipe que a pendência já traz (pendencias.py:126-128). A pendência do instalar (122-140) passa a dizer que a trava barra
- prova: ANTES, o `settings.local.json` que já estava no git sobe de novo a cada commit; DEPOIS, para, com o `git rm --cached` na tela, também em `pacotes/loja/.claude/`, e o `auth.json` em `.opencode/`. O caso usa um projeto com a `.claude/` versionada. O commit que o tira passa, e o merge que traz o do colega também. Reprova a versão que barra a retirada
- verifica: sh testar.sh pecas/hooks/versionamento.test.sh tests/instalar-pendencias.test.py tests/atualizar-ajustes.test.py
- executor: mecanico

### T-3603 — A documentação diz onde a chave para e onde não [concluida]
- refs: AC-3605, AC-3607
- depende: T-3602
- escreve: README.md, docs/DOCUMENTACAO.md, CHANGELOG.md, COMO-REPLICAR.md, tests/doc-ambiente.test.py
- possui: -
- le: -
- contexto: o parágrafo **A varredura** de docs/DOCUMENTACAO.md, os escapes na seção 6 e a pergunta frequente do README sobre senha. O COMO-REPLICAR ganha a frase que o assistente segue ao ligar um servidor MCP: a chave vai numa variável, e o arquivo aponta para ela. Os limites são os da seção "Limites aceitos", em linguagem de quem chega
- prova: o teste procura cada limite pelo nome no README e na DOCUMENTACAO; quem lê sabe onde a chave para, o que fazer com um falso achado e o que fazer se a chave já subiu
- verifica: sh testar.sh tests/doc-ambiente.test.py tests/doc-comandos.test.py tests/doc-telas.test.py
- executor: mecanico
- motivo_depende: a documentação cita as mensagens como ficaram
```

## Conferência

Painel: 2 juízes · coerência e execução · trava e segurança, em 28/12/2026

- coerência e execução · juiz-medio · 0 BLOQUEIA, 6 CORRIGE, 1 NOTA
- trava e segurança · juiz-medio · 0 BLOQUEIA, 6 CORRIGE, 1 NOTA

Aceitos: todos. O merge do colega não para (D9, AC-3606). A chave nunca sai inteira, nem no motivo do escape (D5, D8). A referência, a prosa e o tamanho mínimo de cada formato (D4). O nome com acento, espaço e em subpasta (T-3601, T-3602). Lista própria para o que é de cada pessoa, porque o teste de hoje troca a outra inteira (D6). O contrato do `segredos.py`, com o arquivo inteiro como contexto (D10). A contagem da documentação e os testes que a peça nova quebra, no `verifica`. Os limites, escritos para quem usa (AC-3607).
Rebatidos: nenhum. O `CLAUDE.md` de subpasta fica como limite escrito.
Sem BLOQUEIA, não há rodada de fechamento.

Direção, em 01/01/2027, na frente da fila: 1 juiz · juiz-medio · 0 BLOQUEIA, 1 CORRIGE, 2 NOTA. Aceito: a D7 passa a conferir contra o commit da aprovação de hoje, com a lista dos arquivos, porque o `settings.json` já tinha mudado por outros planos. As notas viraram o cabeçalho novo e a troca das duas citações por número de linha.

Pendente, do dono: o juiz devolveu `MONTAGEM:` (a conferência da D7 ficou presa a um commit anterior a outros planos). O catálogo não tem essa classe; o dono decide se vira uma.

Trava, em 02/01/2027, sobre o diff da T-3601 e da T-3602: 1 juiz · juiz-forte · 0 BLOQUEIA, 2 CORRIGE, 3 NOTA. Aceitos os 2 CORRIGE (a chave dentro de outro valor, como em `"command": "API_KEY=... ./gancho.sh"`, passa; o `git rm --cached` da tela sai com erro quando o disco andou) e duas NOTA que custam pouco (o cabeçalho `api-key` e o caso do link que vira `settings.local.json`). A terceira NOTA vai à T-3603 como limite. Sem BLOQUEIA, não há rodada de fechamento.

Pendente, do dono: o `opencode.jsonc` não é lido, porque a D3 segue os grupos e eles só trazem o `opencode.json`. Incluí-lo muda a D3.

## Aprovação

Em 28/12/2026 o dono pediu o plano. No mesmo dia, com ele pronto, a pergunta foi se eu podia construir o painel só neste computador e, em seguida, fechar o furo das chaves no gancho de commit do kit, sem enviar nem publicar nada. A resposta: "Faça como recomendado". A execução começa quando o [281226-2](281226-2-o-painel-no-computador.md) fechar. Enviar ao GitHub, juntar na `desenv`, criar tag e publicar continuam a pedir o sim dele.

Em 01/01/2027, com o 010127 publicado na 1.14.0, a pergunta foi se eu podia começar este plano: o juiz, a correção do que ele provasse, o status aprovado e as 4 tarefas com commits locais na `desenv`, sem enviar ao GitHub, criar tag nem publicar. A resposta: "sim".

## Execução

- T-3600, em 01/01/2027, bbfe37d: portão verde (205), 13 das 13 formas achadas. `ci: sem run` (nada foi enviado).
- Sessão, depois da etapa 1: a chave no parâmetro de um endereço (`?token=`) não era achada. Entra na T-3601, com as mesmas regras de referência, prosa e tamanho, porque é assim que vários servidores MCP remotos a recebem no `.mcp.json`. A conferência que leva 20 s numa linha sem quebra de 20 mil caracteres também entra na T-3601.
- T-3601, em 01/01/2027, 128d82c: portão verde (205), num clone limpo com a mesma árvore. `ci: sem run` (nada foi enviado). Uma volta ao executor: no endereço, só `token`, `access_token`, `secret` e `api_key` eram achados; o nome passa a casar pelo fim, como na atribuição.
- Para a T-3602: o teste do merge já traz o `settings.local.json` do colega, e ele continua passando.
- T-3602, em 02/01/2027, 5f07b16: portão verde (205), num clone limpo com a mesma árvore. `ci: sem run` (nada foi enviado). Subiu do `mecanico` ao `pleno`: teto de 30 turnos no meio da prova por mutação. A conferência da D7 saiu vazia.
- Para a T-3603, a escrever: os três nomes param sem escape, e nem o `liberar` nem o `versionar_apesar` os soltam. Se o arquivo já preparado mudou de novo no disco, o git pede `git rm --cached -f`.
- Para a T-3603, limite a escrever: o conflito de um cherry-pick, de um rebase ou de um `merge --squash` cobra também as linhas que chegam do outro lado.
- Fica como está: milhares de `${a-${a-…}}` um dentro do outro ainda demoram (20 mil caracteres, 0,65 s; 100 mil, 17 s). Ninguém escreve assim.
- Fica como está, já existia: no envio, o arquivo com acento aparece com o nome citado pelo git; corrigir mudaria a impressão do que já foi aceito.
- Para a T-3603, do juiz de trava: os limites citam também o `.claude/settings.json` fora da raiz e o `opencode.jsonc`, que não são lidos.
- Correção do juiz de trava, d4807d5: a chave dentro de outro valor e o cabeçalho `api-key` param, e a tela manda `git rm --cached -f`. A safety-net deixa passar esse comando: conferido só por leitura, porque a sonda ao vivo foi recusada pela checagem do Claude Code.
- Para a T-3603, limite a escrever: ainda passam a chave dois níveis para dentro (`command: --env=API_KEY=...`) e a escrita entre aspas escapadas.
- T-3603, em 02/01/2027, b624e13: portão verde (205), num clone limpo com a mesma árvore. `ci: sem run` (nada foi enviado). A conferência da D7 saiu vazia. As novidades estão em `## Não lançado` do CHANGELOG, à espera da versão.
- Fica como está: a pendência do instalar manda `git rm --cached` sem `-f`; nela o arquivo está no git e em geral não foi preparado de novo.

Fechamento em 02/01/2027, ainda sem o CI. Revisão por cláusula por 1 `pleno`: nenhum `Então` sem prova. Corrigido em b0fec69: a recusa do `settings.local.json` que já está no git não mandava trocar a chave; duas bordas sem teste; e a regra do nome, imprecisa na documentação. Ficou como limite escrito: as referências `os.getenv("X")`, `os.environ["X"]`, `$(openssl ...)` e `${{secrets.X}}` podem ser recusadas, e o `SEGREDO_OK` libera.

Roteamento: leve 2, pleno 2, mais 1 correção de cada; subidas: T-3602, de `mecanico` a `pleno`; custo por executor nesta fase: etapa US$ 6,40, pleno US$ 6,65, juiz-forte US$ 1,11, mecanico US$ 0,45, juiz-medio US$ 0,39, a sessão principal e o levantamento US$ 2,27 (o medidor não separa), no total US$ 17,27. `PESSOA`: 3 mensagens, 1 logo depois de limite ou erro.

`ci: não enviado (b0fec69)`: falta o envio da `desenv`, que não tem o sim do dono. O macOS (bash 3.2) do `pre-commit` novo foi conferido só por leitura.
