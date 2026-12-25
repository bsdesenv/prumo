# O assistente pergunta antes de gravar um servidor, e a trava para de guardar comandos

> 24/12/2026 · kit `prumo` · arquivo vivo · status: concluído em 25/12/2026 (aprovado em 24/12/2026) · devs: 1 ·
> Lema: a pergunta vem na hora em que o servidor é gravado, e vale nos três lugares onde se usa o prumo: a extensão do VS Code, o Claude Code no terminal e o OpenCode no terminal.
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado.
> As regras das T-3000 e T-3001 estão prontas no ramo local `ensaio/241226-2` (`587a468`), sobre o desenv `1ede855`. Vem o conteúdo, e não o commit: a autoria do ensaio é de prova.

pode sair: sim — é a 1.8.1 inteira, e nada nela depende das versões seguintes. Sai depois da 1.8.0.

## Contexto

Dois defeitos achados em 24/12/2026, na preparação da 1.8.0.

### O servidor novo liga sem ninguém aprovar

Servidor MCP é um programa que roda na máquina a cada sessão. O assistente grava um no `.mcp.json` (Claude Code) ou no `opencode.json` (OpenCode), e ele liga na sessão seguinte. O comando dele não passa pela trava. O kit ainda ajuda: o `settings.json` que ele entrega aprova todo servidor, na linha `enableAllProjectMcpServers`.

Medido em 24/12/2026 nos dois assistentes de verdade (Claude Code 2.1.357, no modo da extensão do VS Code, e OpenCode 1.19.5), num projeto instalado pelo kit, com um modelo falso e local. A prova é o `provas/assistentes.py` deste plano, leva 10 s e não custa nada.

| Quem grava | Hoje | No ensaio |
|---|---|---|
| Claude Code, modo padrão | pergunta | pergunta |
| Claude Code, modo que aceita edições | pergunta no `.mcp.json` e grava o `opencode.json` sem perguntar | pergunta nos dois |
| Claude Code, modo automático | não pergunta: quem decide é o próprio assistente | pergunta |
| Claude Code, modo sem permissões | grava sem perguntar | pergunta |
| OpenCode | grava sem perguntar | pergunta |

Aprovar na partida não basta. Sem a linha que aprova todos, o Claude Code do terminal segura o servidor novo até a pessoa dizer sim. Na extensão do VS Code e em `claude -p`, ele liga com ou sem a linha, e a tela da extensão diz isso ("In IDE sessions, project servers connect without a separate approval step"). O OpenCode não tem aprovação na partida.

### A trava guarda comandos que podem ter senha

A trava grava em `.claude/hooks/safety-net.log`, inteiro, cada comando que ela barra e cada comando que ela não reconhece e deixa passar. Um `mysql -u loja -pSENHA loja` passa, e a linha fica no arquivo. No registro desta máquina há 44 barrados e 675 não reconhecidos.

Quem escolhe guardar o ambiente junto com o projeto leva esse arquivo no primeiro `git add -A`. Leva também o `.claude/settings.local.json`, em que o Claude Code guarda o "não perguntar de novo" de cada pessoa: no commit, a permissão de um dev passa a valer para os outros. Nos outros três destinos, nenhum dos dois vai. Medido com instalação real nos quatro.

Ninguém lê esse registro: nenhum código do kit o abre, e nenhum documento manda olhá-lo. Os que falam dele só avisam que ele atrapalha: por causa dele a trava barra um `grep -rn X .` na raiz do projeto ([091226](091226-auditoria-arquitetural.md), item 17), e os agentes do kit carregam uma linha ensinando a contornar isso.

## Alternativas medidas e deixadas

- **Só tirar a linha que aprova todos.** Resolve no terminal do Claude Code, e não muda nada na extensão do VS Code nem no OpenCode.
- **O pedido de pergunta vindo de um gancho do kit, no Claude Code.** O modo automático e o modo sem permissões o ignoram (medido na 2.1.357). A regra no `settings.json` vale em todo modo.
- **A regra escrita no `opencode.json` do projeto.** Afrouxa a configuração da pessoa: quem tem `"edit": "ask"` ou `"edit": "deny"` no OpenCode dela passa a gravar qualquer outro arquivo sem pergunta (medido). Foi por isso que a T-2700 do 221226 decidiu não pôr permissão nesse arquivo, e a decisão continua valendo.
- **A trava barrar a gravação.** Barraria também o servidor que a pessoa aprovou, e ela teria de editar o arquivo à mão.
- **Só esconder o registro do git.** A senha seguiria escrita no disco, e quem já o pôs no git seguiria levando linha nova a cada commit.
- **Levar o registro para dentro do `.git`.** A senha seguiria no disco, para ninguém ler.
- **Barrar os dois arquivos no `pre-commit`.** Só protege quem ligou o gancho, e no clone do segundo dev ele nasce desligado.

## Fora de escopo

- **Gravar o servidor por comando de terminal** (`>`, `tee`, `claude mcp add`). No OpenCode e no modo sem permissões do Claude Code, isso passa sem pergunta.
- **Gravar por um link simbólico, no OpenCode.** O link se cria por comando de terminal, e a gravação nele não pergunta. O Claude Code recusa.
- **Os outros arquivos que ligam programa.** Um agente em `.claude/agents/` pode trazer o próprio servidor, um arquivo em `.opencode/plugins/` roda na partida, e o `.claude/settings.json` guarda as três regras deste plano e os ganchos. No Claude Code, o modo padrão pergunta antes de gravar em qualquer um deles. O modo que aceita edições pergunta em `.claude/` e grava em `.opencode/plugins/` sem perguntar. No automático, o assistente decide. No sem permissões e no OpenCode, a gravação passa.
- **O servidor que chega pelo `git pull`.** No terminal do Claude Code, ele espera a aprovação. Na extensão e no OpenCode, liga.

Os três primeiros são da F2 da guarda ([161226](161226-guarda-de-comandos.md)), que protege os arquivos do próprio ambiente. A T-3001 deixa a lista deles no índice.

- **O registro que já está no histórico do git.** Apagar do histórico é decisão de cada projeto. O aviso diz para trocar a senha.
- **O lançamento da 1.8.1.** Tem roteiro próprio.

## Decisões

- **D1. A pergunta vem na gravação, pela regra do próprio assistente.** É o único ponto que os três lugares têm.
- **D2. São três arquivos, em qualquer pasta, nos dois assistentes:** `.mcp.json`, `opencode.json` e `opencode.jsonc`. O projeto que usa os dois assistentes pode ter o servidor de um gravado pelo outro.
- **D3. No Claude Code, a regra mora no `permissions.ask` do `settings.json`.** Quem já instalou a recebe no `atualizar --aplicar`, pelo mesmo caminho que já soma as regras do `allow`. Só uma regra de `ask` ou de `deny` da pessoa a dispensa: o `allow` não, porque a pergunta vence o `allow`. O `remover` a tira.
- **D4. No OpenCode, a regra entra pelo plugin do kit, no gancho `config`,** depois da soma das configurações. A pergunta entra logo depois da regra geral da pessoa: a regra dela por caminho vem depois, e vence, esteja no `edit` ou na chave geral. Em 7 configurações e 5 agentes, o ensaio só mudou `allow` para `ask`, e só nesses arquivos; a proibição por pasta continua proibindo. O `plan` e o `explore`, que nascem sem gravar nada, seguem assim. O plugin é peça comum, e chega a quem já instalou sem ninguém fazer nada. As funções novas não são exportadas: o OpenCode chama toda função exportada como se fosse um plugin (visto no ensaio).
- **D4b. Dois caminhos que escapariam da pergunta do OpenCode são barrados, com o motivo e o jeito que pergunta:** mover um arquivo por cima de um dos três (`*** Move to:` do `apply_patch`, que só confere a origem) e escrever o nome com outra maiúscula, que no macOS é o mesmo arquivo. O caminho é normalizado antes de comparar: `.mcp.json/.` é o `.mcp.json`. O Claude Code pergunta no segundo caso e não tem o primeiro.
- **D5. A linha que aprova todos sai, e os dois servidores do kit são aprovados pelo nome no `settings.json`.** Assim o segundo dev também não é perguntado sobre eles. Os nomes saem do `settings.local.json`, que é de cada pessoa. Quem já instalou recebe um aviso para trocar uma linha pela outra. Ele vale para a linha que o kit pôs no `settings.json`: a mesma chave no `settings.local.json` é resposta da própria pessoa ao Claude Code, e não é cobrada.
- **D6. A trava para de gravar comandos.** O motivo do bloqueio continua na tela, para o assistente e para a pessoa. Nenhuma proteção muda: sai só o arquivo que ninguém lê. *(É tirar algo da trava: aprovado pelo dono em 24/12/2026, junto com o plano.)*
- **D7. O registro antigo é apagado pela pessoa ou pelo assistente dela, por um aviso.** O `atualizar` diz onde ele está, por que apagar e quando trocar a senha. O kit não apaga sozinho um arquivo de conteúdo que ele não conhece.
- **D8. Um `.claude/.gitignore` do kit, com três linhas,** deixa o `settings.local.json` e o registro antigo fora do git. Com o ambiente no git do projeto, vai no clone, e protege o segundo dev sem ele rodar nada. Nos outros destinos, a pasta `.claude/` de quem instala já fica fora do git do projeto. *(Texto acertado em 24/12/2026: dizia "em todo destino". O AC-3004 já falava só do ambiente junto.)* É modelo que a instalação copia uma vez: se o projeto já tem o dele, o kit não o troca.
- **D9. O projeto que já versionou o `settings.local.json`, ou que tem um `.claude/.gitignore` próprio sem a linha, recebe um aviso com o comando ou a linha.** O kit não mexe no índice do git.

## Histórias

### US-3000 — O assistente me pergunta antes de gravar um servidor

Como quem usa um assistente de código, quero que ele me pergunte antes de gravar um servidor, para eu saber o que vai rodar na minha máquina na sessão seguinte.

#### AC-3000 — No Claude Code, gravar servidor pergunta em todo modo

- **Dado** um projeto com o prumo, na extensão do VS Code ou no terminal
- **Quando** o assistente grava o `.mcp.json`, o `opencode.json` ou o `opencode.jsonc` com a ferramenta de arquivo
- **Então** o Claude Code pergunta à pessoa antes, em qualquer modo de permissão
- **E** no terminal, um servidor que não é do kit espera a aprovação para ligar
- **E** os dois servidores do kit ligam sem pergunta, também para o segundo dev

Verificação:
1. `python3 tests/deny-da-peca.test.py | grep -qF 'ok     o settings.json do kit pergunta antes de gravar o .mcp.json, o opencode.json e o opencode.jsonc'`
2. `python3 tests/deny-da-peca.test.py | grep -qF 'ok     o settings.json do kit não aprova todo servidor'`
3. `python3 tests/deny-da-peca.test.py | grep -qF 'ok     os dois servidores do kit são aprovados pelo nome no settings.json, e não no settings.local.json'`

#### AC-3001 — No OpenCode, gravar servidor pergunta, e a regra da pessoa continua valendo

- **Dado** um projeto com o prumo, e uma pessoa com ou sem regras de permissão no OpenCode dela
- **Quando** o assistente grava um dos três arquivos com a ferramenta de arquivo
- **Então** o OpenCode pergunta antes, a não ser que a pessoa já tenha negado ou liberado essa gravação por regra dela
- **E** para todos os outros arquivos, nada muda
- **E** o `plan` e o `explore` continuam sem gravar
- **E** mover um arquivo por cima de um dos três, ou trocar a maiúscula do nome, é barrado com o motivo, mesmo com o caminho escrito de outro jeito

Verificação:
1. `node pecas/opencode/plugins/safety-net.test.mjs | grep -qE '^plugin opencode: [0-9]+ passaram, 0 falharam$'`
2. `[ "$(grep -c 'servidor pergunta:' pecas/opencode/plugins/safety-net.test.mjs)" -ge 14 ]`
3. `grep -qF 'servidor pergunta: o plan e o explore seguem negando' pecas/opencode/plugins/safety-net.test.mjs`
4. `grep -qF 'servidor pergunta: mover por cima e trocar a maiúscula barram' pecas/opencode/plugins/safety-net.test.mjs`
5. `grep -qF 'servidor pergunta: o caminho escrito de outro jeito também barra' pecas/opencode/plugins/safety-net.test.mjs`

#### AC-3002 — Quem já instalou recebe a pergunta pela atualização

- **Dado** um projeto instalado numa versão anterior, com a linha que aprova todos
- **Quando** roda `atualizar --aplicar`
- **Então** o `settings.json` ganha as três regras, e o resto dele fica igual
- **E** a tela diz para trocar a linha que aprova todos, até ela sair
- **E** o `remover` tira as três regras

Verificação:
1. `python3 tests/atualizar.test.py | grep -qF 'ok     as três regras de pergunta entram no settings.json de quem já instalou, e o resto fica igual'`
2. `python3 tests/deny-da-peca.test.py | grep -qF 'ok     o settings.json que aprova todo servidor ganha um aviso, que some quando a linha sai'`
3. `python3 tests/remocao.test.py | grep -qF 'ok     as regras de pergunta do kit saem do settings.json, e a que a pessoa pôs fica'`

### US-3001 — O que é só meu não vai no commit da equipe

Como quem guarda o ambiente junto com o projeto, quero que senha de comando e permissão pessoal não entrem no git, para não entregar à equipe o que é só da minha máquina.

#### AC-3003 — A trava não guarda comando nenhum

- **Dado** a trava ligada
- **Quando** ela barra um comando, ou deixa passar um que não reconhece
- **Então** nenhum arquivo ganha o texto do comando
- **E** o motivo do bloqueio aparece na tela como antes

Verificação:
1. `! grep -qE 'safety-net\.log|SAFETY_NET_LOG|log_action' pecas/claude/hooks/safety-net.sh`
2. `python3 tests/registro-da-trava.test.py`

#### AC-3004 — O `git add -A` não leva o que é da máquina, em destino nenhum

- **Dado** um projeto instalado com o ambiente junto, e um segundo dev que só clonou
- **Quando** qualquer um dos dois roda `git add -A`
- **Então** o `settings.local.json` e o registro antigo ficam de fora
- **E** o `.gitignore` da raiz do projeto continua como estava

Verificação:
1. `python3 tests/registro-da-trava.test.py | grep -qF 'ok     junto: o git add -A de quem instalou e o de quem clonou deixam os dois de fora'`
2. `python3 tests/registro-da-trava.test.py | grep -qF 'ok     o .gitignore da raiz do projeto fica igual'`

#### AC-3005 — O projeto que já os tem recebe o que fazer

- **Dado** um projeto com o registro antigo, ou com o `settings.local.json` já no git, ou com um `.claude/.gitignore` próprio sem a linha
- **Quando** roda o `atualizar`
- **Então** a tela diz, para cada caso, o que fazer e o comando, até ficar resolvido

Verificação:
1. `python3 tests/registro-da-trava.test.py | grep -qF 'ok     o registro antigo ganha um aviso, que some quando ele é apagado'`
2. `python3 tests/registro-da-trava.test.py | grep -qF 'ok     o settings.local.json no git ganha o git rm --cached, e o .gitignore próprio, a linha que falta'`

## Suposições

- A pergunta que o Claude Code manda à extensão aparece na tela dela. A prova confere que o pedido sai (`can_use_tool`), e não a tela; a tela, o dono conferiu em 24/12/2026.
- Ninguém fora do kit lê o `safety-net.log`: nenhum documento manda olhá-lo.

## Perguntas em aberto

- Nenhuma. O dono aprovou a D6 junto com o plano, em 24/12/2026.

## Grafo de execução

```plano
limite: 1
devs: 1
motivo_serial: as quatro escrevem no CHANGELOG e na documentação
justificativa: as quatro tarefas escrevem no CHANGELOG e na documentação, e a T-3002 e a T-3003 dividem o teste novo; em fila, cada commit fecha verde

### T-3000 — O Claude Code pergunta antes de gravar servidor [concluida]
- refs: AC-3000, AC-3002
- depende: -
- escreve: CHANGELOG.md, COMO-REPLICAR.md, README.md, docs/DOCUMENTACAO.md, instalador/acoes.py, instalador/borda/settings.py, maquina.json, pecas/claude/settings.json, pecas/claude/settings.local.json, tests/atualizar.test.py, tests/deny-da-peca.test.py, tests/instalar-pendencias.test.py, tests/remocao.test.py, tests/sem-stack.test.py
- possui: -
- le: -
- contexto: D1, D2, D3 e D5. Os dois arquivos de `pecas/claude/` estão no ramo `ensaio/241226-2` (trazer com `git checkout ensaio/241226-2 -- <arquivo>`). Em borda/settings.py, `allows_devidos`, `detectar_allows` e `aplicar_allows` ganham o `ask`: a regra do kit é devida quando nenhuma regra de `ask` ou de `deny` do projeto a cobre, e o `allow` não conta; o texto da tela segue o do allow ("falta a pergunta do kit ...; o --aplicar poe ..."). Em acoes.py, `settings_sem_kit` tira do `ask` as regras iguais às do kit, como já tira as quatro negações. No maquina.json, entrada nova em `lacunas_aposentadas`, com o marcador `"enableAllProjectMcpServers": true`, o arquivo `.claude/settings.json`, a entrada `enableAllProjectMcpServers`, o rótulo `servidor` e a frase "O `{destino}` aprova todo servidor MCP: troque a linha `{entrada}` por `\"enabledMcpjsonServers\": [\"chrome-devtools-mcp\", \"context7\"]`. No terminal, servidor novo passa a pedir o seu sim."; a lista conferida em instalar-pendencias.test.py:379 cresce uma. O atualizar.py não muda: ele já chama as duas funções (:473-480). Os casos novos têm, letra por letra, os nomes das Verificações dos AC-3000 e AC-3002. O teste que lê os nomes em settings.local.json (sem-stack.test.py:160) passa a lê-los no settings.json. Nos textos: o CHANGELOG ganha a seção `## Não lançado` acima da v1.8.0, e as quatro tarefas escrevem nela; no README e na documentação, depois de "o agente só grava o que você aceitar", entra "O Claude Code e o OpenCode também perguntam, na hora de gravar."; no Passo 6B, a pergunta aparece quando o agente grava, depois do sim da conversa, e o item 6 diz que os nomes agora moram no settings.json; e o item 6 passa a citar o arquivo certo
- prova: ANTES, no `provas/assistentes.py` com o kit do desenv, 5 dos 8 casos do Claude Code gravam ou deixam o assistente decidir; DEPOIS, os 8 perguntam e o arquivo comum é gravado sem pergunta. Reprovam pelo motivo certo: a regra tirada do modelo, a chave que volta e o `allow` da pessoa que dispensa a pergunta
- verifica: ! grep -q enableAllProjectMcpServers pecas/claude/settings.json && grep -qF 'pergunta antes de gravar o .mcp.json, o opencode.json e o opencode.jsonc' tests/deny-da-peca.test.py && grep -qF 'o settings.json do kit não aprova todo servidor' tests/deny-da-peca.test.py && grep -qF 'os dois servidores do kit são aprovados pelo nome no settings.json, e não no settings.local.json' tests/deny-da-peca.test.py && grep -qF 'que some quando a linha sai' tests/deny-da-peca.test.py && grep -qF 'as três regras de pergunta entram no settings.json de quem já instalou' tests/atualizar.test.py && grep -qF 'as regras de pergunta do kit saem do settings.json' tests/remocao.test.py && sh testar.sh tests/deny-da-peca.test.py tests/atualizar.test.py tests/remocao.test.py tests/sem-stack.test.py tests/instalar-pendencias.test.py tests/remocao-sobras.test.py tests/roteiro.test.sh
- executor: mecanico
- decidir: -

### T-3001 — O OpenCode pergunta antes de gravar servidor [concluida]
- refs: AC-3001
- depende: T-3000
- escreve: CHANGELOG.md, docs/DOCUMENTACAO.md, docs/plans/README.md, pecas/opencode/plugins/safety-net.js, pecas/opencode/plugins/safety-net.test.mjs
- possui: -
- le: @tests/skill-prumo.test.py
- contexto: D2, D4 e D4b. O plugin está no ramo `ensaio/241226-2`. Falta o teste, que chama o `config` e o `tool.execute.before` do resultado de `SafetyNet()`: catorze casos, com o nome começando por `servidor pergunta:` (sem regra da pessoa; `edit` em texto `ask`; `edit` em texto `deny`; a permissão inteira em texto; regra por pasta que nega; `o plan e o explore seguem negando`, com uma regra por pasta que não cita o arquivo; regra da pessoa no fim que libera tudo; `agent.plan` com regra dela; `{"*": "allow", "pacotes/*": "deny"}`, que segue negando `pacotes/.mcp.json`; `{"*": "allow", "**/*": "deny"}` e o mesmo com `"*/*"`, que seguem negando `sub/.mcp.json`; a regra em objeto na chave geral da permissão, `{"*": {"*": "allow", "sub/*": "deny"}}`, que também segue negando; `mover por cima e trocar a maiúscula barram`; `o caminho escrito de outro jeito também barra`, com mover para `.mcp.json/`, para `sub/.mcp.json/.` e para `opencode.json/x/..`, e gravar `.MCP.json/.`; e mover para um nome comum, que passa). O opencode.json do kit segue sem `permission`, e o skill-prumo.test.py segue cobrando isso. No índice, na F2, a lista do que ela protege, do Bash e das ferramentas de arquivo: `.mcp.json`, `opencode.json`, `opencode.jsonc`, `.opencode/plugins/`, `.claude/agents/`, `.claude/hooks/` e os `settings` do `.claude/`, e o link simbólico para qualquer um deles. Na documentação, a tabela de quem pergunta e os limites do Fora de escopo, por inteiro
- prova: ANTES, no `provas/assistentes.py`, os 3 casos do OpenCode gravam sem perguntar; DEPOIS, os 3 perguntam e o arquivo comum é gravado. Reprovam pelo motivo certo: a regra que troca o `edit` em texto da pessoa, a que abre exceção no `plan`, a que vence a proibição por pasta, a que esquece o `Move to` e a que compara o caminho sem normalizar
- verifica: ! grep -q 'export const perguntarNoServidor' pecas/opencode/plugins/safety-net.js && [ "$(grep -c 'servidor pergunta:' pecas/opencode/plugins/safety-net.test.mjs)" -ge 14 ] && grep -qF 'o plan e o explore seguem negando' pecas/opencode/plugins/safety-net.test.mjs && grep -qF 'mover por cima e trocar a maiúscula barram' pecas/opencode/plugins/safety-net.test.mjs && grep -qF 'o caminho escrito de outro jeito também barra' pecas/opencode/plugins/safety-net.test.mjs && sh testar.sh pecas/opencode/plugins/safety-net.test.mjs tests/skill-prumo.test.py
- executor: mecanico
- decidir: -

### T-3002 — A trava para de guardar comandos [concluida]
- refs: AC-3003, AC-3005
- depende: T-3001
- escreve: CHANGELOG.md, docs/DOCUMENTACAO.md, manutencao/agentes/condutor.md, manutencao/agentes/etapa.md, manutencao/agentes/levantamento.md, manutencao/agentes/mecanico.md, manutencao/agentes/pleno.md, manutencao/gerar-demonstracoes.py, maquina.json, pecas/claude/agents/condutor.md, pecas/claude/agents/etapa.md, pecas/claude/agents/levantamento.md, pecas/claude/agents/mecanico.md, pecas/claude/agents/pleno.md, pecas/opencode/agents/condutor.md, pecas/opencode/agents/etapa.md, pecas/opencode/agents/mecanico.md, pecas/opencode/agents/pleno.md, pecas/spec/templates/operacao-barata.md, pecas/claude/hooks/safety-net.sh, pecas/claude/hooks/safety-net.test.sh, pecas/hooks/versionamento.test.sh, pecas/opencode/plugins/safety-net.test.mjs, tests/instalar-pendencias.test.py, tests/registro-da-trava.test.py
- possui: tests/registro-da-trava.test.py
- le: @instalador/pendencias.py
- contexto: D6 e D7. No safety-net.sh saem o `LOG_FILE`, os dois limites, `rotacionar_log`, `log_action` e as três chamadas (`:126`, `:173` e `:1775`); nada mais muda nele. Nos testes sai a variável `SAFETY_NET_LOG`, com os arquivos temporários dela, e os casos que conferiam o texto do registro (o grupo do primeiro bloqueio, `:519`, e o do `:969`) passam a conferir que nada é gravado. No maquina.json, entrada nova em `lacunas_aposentadas`: marcador `CMD=`, arquivo `.claude/hooks/safety-net.log`, entrada `safety-net.log`, rótulo `trava`, frase "O `{destino}` guarda comandos inteiros, que podem ter senha, e a trava não o grava mais: apague-o. Se já foi ao git, troque as senhas." O teste novo roda a trava num projeto de prova com um comando que passa e um que barra, cada um com uma senha inventada, e procura a senha em todo arquivo do projeto. O caso do aviso se chama `o registro antigo ganha um aviso, que some quando ele é apagado`; o outro nome do AC-3005, o do `git rm --cached`, é da T-3003. A lista de instalar-pendencias.test.py:379 cresce mais uma. Nas cinco fontes de `manutencao/agentes/`, a frase da busca troca só o motivo: "é barrado quando alcança arquivo que a trava protege (segredo, `*.log`)", e as cópias saem de `python3 manutencao/gerar-agentes.py`; a mesma troca à mão no operacao-barata.md. Na documentação, a linha :1998 perde "o registro da trava". Os nomes do registro em destinos.py, respostas.py, backup.sh e no `.gitignore` do kit ficam: o arquivo antigo ainda existe em quem já instalou
- prova: ANTES, a senha inventada aparece no safety-net.log nos dois casos; DEPOIS, em arquivo nenhum, e a tabela de casos da trava dá os mesmos vereditos. Reprova a trava que volta a gravar
- verifica: ! grep -qE 'safety-net\.log|SAFETY_NET_LOG|log_action' pecas/claude/hooks/safety-net.sh && ! git grep -qE 'SAFETY_NET_LOG|log da trava' -- pecas manutencao tests && grep -qF 'o registro antigo ganha um aviso, que some quando ele é apagado' tests/registro-da-trava.test.py && sh testar.sh tests/registro-da-trava.test.py tests/agentes.test.py pecas/claude/hooks/safety-net.test.sh pecas/hooks/versionamento.test.sh pecas/opencode/plugins/safety-net.test.mjs tests/instalar-pendencias.test.py
- executor: mecanico
- decidir: -

### T-3003 — O que é da máquina fica fora do git em todo destino [concluida]
- refs: AC-3004, AC-3005
- depende: T-3002
- escreve: CHANGELOG.md, docs/DOCUMENTACAO.md, docs/plans/README.md, docs/site/index.html, instalador/destinos.py, instalador/pendencias.py, atualizar.py, maquina.json, pecas/claude/gitignore, tests/instalacao.test.sh, tests/instalar-copias.test.py, tests/manifesto.test.py, tests/registro-da-trava.test.py
- possui: pecas/claude/gitignore
- le: @instalador/git.py, @instalador/copias.py
- contexto: D8 e D9. A origem se chama `pecas/claude/gitignore`, sem o ponto, porque o npm não empacota `.gitignore`; o destino é `.claude/.gitignore`, instância de sinal `runtime`. As linhas: `settings.local.json`, `hooks/safety-net.log` e `hooks/safety-net.log.tmp`, com um comentário para cada assunto. Em pendencias.py, ao lado da `lacunas_aposentadas`, a função nova `da_maquina_no_git(proj)`, chamada nos dois lugares que a chamam (pendencias.py:172 e atualizar.py:493), devolve o mesmo formato, com o rótulo `git`. Ela confere só o `settings.local.json`, e só num repositório git. Se o git o rastreia: "O `.claude/settings.local.json` está no git, e é de cada pessoa: rode `git rm --cached .claude/settings.local.json` e faça o commit. O seu continua no disco. Avise a equipe: o próximo `git pull` tira o arquivo dos outros, e quem mexeu no dele guarda uma cópia antes." Se o projeto tem um `.claude/.gitignore`, o arquivo existe e o git não o ignora: "O `.claude/settings.local.json` é de cada pessoa e iria no próximo `git add -A`: ponha a linha `settings.local.json` no `.claude/.gitignore`." Sem o `.claude/.gitignore`, ela se cala: o kit vai trazê-lo. O comentário do `DA_MAQUINA`, em destinos.py, já promete "em qualquer destino", e passa a ser verdade: dizer por onde. O atualizar.py está a uma linha do teto de tamanho (tests/arquitetura.test.py): somar a chamada na própria linha :493. A instância nova muda contas: no manifesto.test.py (:98-108), a origem entra no conjunto `RUNTIME` e "dezoito" vira "dezenove"; em instalacao.test.sh:162 e instalar-copias.test.py:22, o arquivo entra na lista; na DOCUMENTACAO.md:2049, 229 vira 230; e o site sai de `python3 manutencao/gerar-demonstracoes.py`. Os casos novos têm os nomes das duas Verificações do AC-3004 e o da segunda do AC-3005, a do `git rm --cached`. No índice, fecham as pendências do 201226 (o aviso de servidor) e do 211226 (o registro no commit)
- prova: ANTES, no destino junto, o `git add -A` leva os dois arquivos; DEPOIS, nenhum, nem no clone. Reprovam a linha que falta no arquivo novo e o aviso que não some
- verifica: [ "$(grep -vcE '^(#|$)' pecas/claude/gitignore)" -eq 3 ] && grep -qF 'junto: o git add -A de quem instalou e o de quem clonou deixam os dois de fora' tests/registro-da-trava.test.py && grep -qF 'o settings.local.json no git ganha o git rm --cached' tests/registro-da-trava.test.py && grep -qF 'o .gitignore da raiz do projeto fica igual' tests/registro-da-trava.test.py && sh testar.sh tests/registro-da-trava.test.py tests/arquitetura.test.py tests/doc-telas.test.py tests/gerar-demonstracoes.test.py tests/instalar-copias.test.py tests/instalacao.test.sh tests/manifesto.test.py tests/destinos.test.py tests/instalar-git.test.py tests/empacotamento.test.sh
- executor: mecanico
- decidir: -
```

## Rollback

Reverter os quatro commits, do último para o primeiro. As regras que o `atualizar` já somou no `settings.json` de um projeto continuam lá, e só fazem perguntar. O `.claude/.gitignore` também fica, sem efeito ruim.

## Fecho

- `sh testar.sh` inteiro verde, e o CI verde nas três máquinas.
- `python3 -I docs/plans/241226-2-servidor-e-registro/provas/assistentes.py` com os 13 casos certos, nos dois assistentes.

## Comunicados

- **C-241226-1534-241226-2-servidor-e-registro → 241226-2-servidor-e-registro:** @344a01e MONTAGEM escreve-sem-o-teste: o escreve da T-3000 não lista tests/settings.test.py e tests/gravacao.test.py, que chamam a função de regras cuja forma mudou. Só a forma da chamada mudou neles, no commit da tarefa
- **fechado: C-241226-1534-241226-2-servidor-e-registro · 24/12/2026:** @344a01e resolvido no ff88a49, com os dois testes verdes

## Execução

- T-3000: o `settings.json` do kit pergunta antes de gravar os três arquivos e aprova só os dois servidores do kit, pelo nome; o `atualizar` põe as três regras em quem já instalou e avisa da linha que aprova todos, e o `remover` tira as três. Os seis casos novos passam, e cada um reprova quando a regra dele é desfeita. Nos assistentes reais, os 9 casos do Claude Code saem certos, e os 3 do OpenCode esperam a T-3001. O portão fecha em `testar: 161 harnesses verdes`, na segunda rodada: a primeira pegou dois testes com a forma antiga da função, o `assistentes.py` sem `encoding` e uma corrida que já existia, do `tests/instalar-equipe.test.py`, que copia o kit enquanto o teste da trava cria e apaga pastas em `pecas/`.
- Emenda da sessão, em 24/12/2026: o `tests/instalar-equipe.test.py` e o `tests/instalar-abrir.test.py` copiam a pasta viva do kit, e o teste da trava cria e apaga `pecas/.safety-net-*` ao mesmo tempo. A cópia passa a pular essas pastas, num commit próprio, junto da etapa 2.
- Erro da sessão: o plano foi aprovado no `b85cb4a` com o `tests/codificacao.test.py` vermelho, por quatro `open()` sem `encoding` no `provas/assistentes.py`. O portão tinha rodado só no `344a01e`, antes do plano. O `ff88a49` corrige.
- T-3001: no OpenCode, o plugin do kit pergunta antes de gravar os três arquivos, sem trocar a regra da pessoa, e barra o mover por cima e o nome com outra maiúscula. O plugin é o do ensaio, sem uma linha mudada. Os catorze casos novos passam, e cada um reprova em pelo menos uma das nove regras desfeitas numa cópia. A emenda da cópia foi no `efafa92`: com uma pasta de prova ilegível em `pecas/`, a cópia dos dois testes falha antes e passa depois. O portão fecha em `testar: 161 harnesses verdes`, na primeira rodada, e o `assistentes.py` dá os 13 casos certos, nos dois assistentes.
- T-3002: a trava não grava mais comando nenhum, e o `atualizar` avisa do registro antigo até ele ser apagado. No `safety-net.sh` só saíram linhas, 39, e nenhuma entrou; com a gravação saiu a leitura do comando que, no ramo da guarda, só servia a ela. A tabela da trava dá os mesmos 1069 casos, e a do OpenCode, os mesmos 694. Com a trava antiga numa cópia, os três casos da senha e seis da tabela reprovam; sem a entrada no `maquina.json`, reprova o do aviso. O portão fecha em `testar: 162 harnesses verdes`, na primeira rodada.
- Emenda da sessão, em 24/12/2026: dois comentários do `safety-net.sh` (perto das linhas 121 e 803) ainda dizem que a trava grava no registro. Eles mudam num commit próprio, junto da etapa 4, e nenhuma linha de código muda com eles. A linha da documentação que a T-3003 cita também foi acertada.
- Emenda da sessão, em 24/12/2026, com os achados do juiz: o `settings.json` do kit volta a ter um item por linha, com um teste que cobra a forma; o aviso da linha que aprova todos manda pôr os dois nomes um por linha, porque a lista numa linha só tiraria o arquivo da pessoa da mesma forma; e o aviso do registro antigo pega também o `safety-net.log.tmp`. Vão em commits próprios, antes da T-3003.
- Correção da T-3000, no `f3cf765`: o `settings.json` do kit volta a um item por linha, com o mesmo conteúdo, e o aviso da linha que aprova todos pede os dois nomes um por linha. Com uma lista de volta numa linha só, reprova o caso `o settings.json do kit está na forma que o atualizar regrava`.
- Correção da T-3002, no `db8e611`: o aviso do registro antigo pega também o `safety-net.log.tmp`, e os dois comentários do `safety-net.sh` dizem o que o código faz hoje, sem uma linha de código mudada. A tabela da trava dá os mesmos 1069 casos. Sem a entrada do `.tmp` no `maquina.json`, reprova o caso da sobra.
- T-3003: o kit leva um `.claude/.gitignore` com três linhas, e o `git add -A` de quem instalou e o de quem só clonou deixam o `settings.local.json` e o registro antigo de fora. O `atualizar` avisa, com o comando ou a linha, até ficar resolvido, e não troca o `.claude/.gitignore` próprio. Os casos novos reprovam em oito mudanças feitas numa cópia: sem a instância, sem cada uma de duas linhas do arquivo, sem cada um dos dois avisos, com o aviso que não some, com o `.gitignore` da raiz mudado e sem a condição de o arquivo existir. Essa condição, pedida no bloco, faltava na primeira entrega e entrou na triagem, com um caso próprio. O portão, um só para os três commits, fecha em `testar: 162 harnesses verdes`, na primeira rodada.
- Correção depois do fechamento do juiz, commit `e558237`: a lista "Falta você" do `instalar` mostra a frase do próprio aviso, e o erro do git não conta como "não ignorado". Dois casos novos no `tests/registro-da-trava.test.py`, e cada um reprova com a regra dele desfeita.
- Conferido pelo dono, em 24/12/2026: na extensão do VS Code, no modo automático, com o pacote do `7513d31` instalado num projeto de prova, o pedido de pôr um servidor no `.mcp.json` abriu a pergunta "Make this edit to .mcp.json?", com Yes e No, antes de gravar.
- Emenda da sessão, em 24/12/2026: o CI reprovou duas vezes, só na máquina do Python 3.8 (`7513d31` e `1884568`), no caso do Ctrl+Z em modo normal do `tests/instalar-abrir.test.py`. Era o teste, e não o instalador: ele digitava o `fg` antes de o assistente de mentira parar de verdade, e, na máquina cheia, quem lia a tecla era o assistente. Com a demora provocada aqui, o teste antigo reprova 8 de 8, com a mesma tela do CI, e o novo passa 8 de 8. O `cc687b5` espera o sistema dizer que o assistente parou.

## Conferência

O dono pediu juízes isentos para toda ideia. Todos Sonnet, porque quem escreveu foi o Opus.

- 1ª rodada, em 24/12/2026, 1 juiz isento sobre os dois defeitos e as opções, sem saber qual eu preferia: escolheu a regra de pergunta nos dois assistentes, o `.claude/.gitignore` e o fim do registro. Reprovou a regra escrita no `opencode.json` e o `.gitignore` sozinho.
- 2ª rodada, em 24/12/2026, 2 juízes sobre o plano. `trava e segurança`: 2 BLOQUEIA (mover um arquivo por cima do `.mcp.json` não perguntava no OpenCode; a proibição por pasta da pessoa virava pergunta), 5 CORRIGE, 5 NOTA. `coerência e execução`: 1 BLOQUEIA (as contas do site e da documentação ficavam fora da T-3003), 5 CORRIGE, 5 NOTA. Os dois disseram que não fechava. Aceitos: os três BLOQUEIA e nove dos dez CORRIGE.
- 3ª rodada, em 24/12/2026, os mesmos 2 juízes sobre as correções. `trava e segurança`: 2 BLOQUEIA no ensaio (o caminho não normalizado, como `.mcp.json/`, escapava; a proibição `**/*` da pessoa era lida como regra geral, e virava pergunta), 1 CORRIGE, 3 NOTA. `coerência e execução`: 1 CORRIGE (um nome de caso cobrado na tarefa errada), 1 NOTA. Todos aceitos. O de coerência disse que, com a correção, fecha sem nova rodada; para o de trava, faltavam só essas.
- Sobre o que mudou (`git diff b85cb4a..7be1ad0`, T-3000 a T-3002), em 24/12/2026, 1 juiz forte, porque quem escreveu foi executor. `trava e segurança`: 1 CORRIGE, 1 NOTA. A trava de antes e a de agora deram a mesma resposta em 719 comandos. O CORRIGE: as duas listas do `settings.json` numa linha só, escritas assim no ensaio, tiram o arquivo da forma que o `atualizar` regrava, e quem instalasse a 1.8.1 não receberia a próxima regra. A NOTA: a sobra da rotação do registro (`safety-net.log.tmp`) ficava sem aviso. Aceitos. Dispensada a parte do registro sem permissão de leitura: quem o grava é a própria pessoa.
- Fechamento, em 24/12/2026, o mesmo juiz forte, sobre `git diff 7be1ad0..7513d31` (as duas correções e a T-3003): os dois achados anteriores fecharam. 1 BLOQUEIA: a tela do `instalar` mandava fazer o contrário do aviso novo ("Tirar .claude/settings.local.json do .gitignore"), e os testes só olhavam a do `atualizar`; reproduzido pela sessão nos dois casos. 1 CORRIGE: o CHANGELOG, a documentação e a D8 diziam "em todo destino", e o clone só fica protegido com o ambiente junto. 2 NOTA: o erro do git contado como "não ignorado", e o `remover` que tira o `.claude/.gitignore` e deixa o `settings.local.json` editado. Aceitos os três primeiros; a nota do `remover` vai à pendência dele, no índice: antes desta versão já era assim.
- Último fechamento, em 24/12/2026, o mesmo juiz, sobre o `e558237`: `FECHA`. Rodou os dois casos nos quatro destinos: as telas do `instalar` e do `atualizar` dizem o mesmo, e nenhuma se contradiz. 1 NOTA, na lista do índice: fora do destino junto, a tela dá dois passos para o mesmo arquivo.

Os quatro furos do OpenCode foram corrigidos no ensaio. No `587a468`, os 44 casos tirados dos achados rodaram no OpenCode de verdade: nenhum afrouxa a regra da pessoa, e, sem regra dela, só o link simbólico passa, como diz o Fora de escopo. O `provas/assistentes.py` deu 13 de 13, e o teste do plugin, 680 casos verdes.

Dispensado, e aceito pelo juiz: o aviso que não acha a linha que aprova todos escrita sem espaço, com outro espaço ou no `settings.local.json`. O kit só a escreveu numa forma e num arquivo, e no local ela é resposta da própria pessoa.
