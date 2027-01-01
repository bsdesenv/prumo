# Do sim até a entrega

> 01/01/2027 · kit `prumo` · arquivo vivo · status: concluído · devs: 1 ·
> Pedido do dono em 01/01/2027: o prumo ainda depende muito do dev depois do sim. Ele leu o parecer sobre o laço e pediu o plano sem o item de atualizar os projetos, que fica para quando ele escolher.
> Lema: a pessoa decide uma vez; o trabalho não para por falta de um "continue".

pode sair: sim — concluído em 01/01/2027; sai numa versão depois da 1.13.0, e a tag e a publicação seguem do dono.

## Contexto

Medido em 01/01/2027, no 81d012f, no histórico do Claude Code desta máquina:

| O que chama a pessoa | Quanto | Causa |
|---|---|---|
| Limite de uso ou erro: o trabalho morre e alguém digita "continue" | neste repositório, 96 das 591 mensagens da pessoa; em cinco projetos, 18 dos 20 "continue" | na extensão do VS Code, o Claude Code devolve erro na hora. No terminal ele já espera, e o OpenCode também |
| "Pode subir", "gera a versão" | perto de 16% das mensagens dos cinco projetos | a skill para em merge, tag e publicação, mesmo com tudo verde, e não há onde deixar o sim dado |
| Conserto de tela depois de pronta | perto de 25% | ninguém confere em tamanho de celular: nenhuma peça do kit fala disso |
| Saber se melhorou | não se sabe | o medidor conta tokens e dinheiro, e não conta quantas vezes a pessoa foi chamada |

As duas porcentagens são de classificação por palavra, aproximadas.

O limite se resolve com configuração, e não com script. Provado com um modelo falso local, sem gastar cota, pelo [provas/espera.py](010127-do-sim-a-entrega/provas/espera.py), no Claude Code 2.1.358 aberto como a extensão o abre:

| Caso | Hoje | Com as três chaves |
|---|---|---|
| O limite libera em 2 horas | para com erro | espera |
| O limite libera em segundos | retoma | retoma |
| O limite libera em 3 dias | para com erro | para com erro |
| A pessoa manda parar no meio da espera | não há espera | para na hora |
| A chave em `"0"` | não se aplica | como hoje |

No OpenCode 1.19.5, com o mesmo tipo de servidor, a sessão esperou e respondeu sozinha: limite liberado aos 60 s, resposta aos 102 s. Não há o que mudar lá.

## Fora de escopo

- Atualizar os projetos: o dono leva a versão nova quando quiser.
- `./prumo executar <plano>`, o script que conduziria as etapas: ver a D7.
- Gancho que impede a sessão de terminar, agenda e `/goal`: gastam uma chamada de modelo por parada, e a causa medida é o limite.
- Comparar imagem de tela com modelo.
- Entrega até a produção com 2 ou mais devs: quem junta as frentes segue decidindo.
- Mexer na safety-net ou em permissão.

## Decisões

- **D1. Três chaves, sempre juntas.** `CLAUDE_CODE_RETRY_WATCHDOG` liga a espera. O teto de 5h30 faz o limite da semana parar na hora: sem ele, a sessão ficaria presa por dias. A conferência a cada 10 minutos solta a sessão antes, se o limite cair.
- **D2. A atualização só soma.** Entra a chave que falta. A que o projeto já tem, com qualquer valor, é escolha dele. Para desligar, `"0"` no `.claude/settings.json` do projeto, ou no `settings.local.json` de quem não quer; apagar a chave não desliga, porque a atualização a repõe.
- **D3. O sim da aprovação pode valer até a produção.** É uma linha opcional no bloco `plano`, `entrega: producao`. Sem ela, tudo fica como hoje. Com ela, e só com todas as tarefas do plano concluídas, a sessão principal segue o passo de lançamento que o próprio projeto escreveu no `convencoes.md`. Plano de várias fases não vai pela metade, e subagente não leva à produção.
- **D4. A permissão vence a linha.** Onde o envio para a branch de deploy é negado, ou pede senha ou código da pessoa, a sessão entrega o comando pronto e para. Este repositório é um desses casos: a `main` e a publicação seguem do dono.
- **D5. Tela que mudou, a pessoa vê antes.** A linha não dispensa isso.
- **D6. Plano só proposto não barra versão.** Hoje o `pode-sair` recusa se há na fila um plano `proposto` ou `pronta`, commitado depois da última tag, que diz `pode sair: não`. Ele não tem código nenhum, e faria a D3 parar quase sempre.
- **D7. O script que conduz fica para depois, com número.** Conduzir custa US$ 0,23 por sessão na mediana, então ele não se paga em token. Se, 30 dias depois desta versão em uso, a linha `PESSOA` ainda mostrar mais de 5% das mensagens logo depois de limite ou erro, abre-se um plano para ele. Hoje são 16%.
- **D8. A skill não cresce.** O que entra na `SKILL.md` é pago com histórico de medida que saiu dela: 40.255 bytes antes e depois.
- **D9. Conta, sem interpretar.** O medidor conta mensagens pela marca que o próprio histórico traz. Nada de classificar assunto por palavra.

## Textos e trechos prontos

Os três trechos foram ensaiados num clone em 01/01/2027, e aplicam no 81d012f. O executor roda `git apply` e não os lê. Se um não aplicar, porque outro plano entrou antes, ele põe o mesmo texto à mão.

- **A. [provas/validador.patch](010127-do-sim-a-entrega/provas/validador.patch):** o campo `entrega` no validador.
- **B. [provas/pode-sair.patch](010127-do-sim-a-entrega/provas/pode-sair.patch):** a D6, já com os quatro casos de teste. Sem a mudança, dois reprovam; com ela, os 461 da suíte passam.
- **C. [provas/skill.patch](010127-do-sim-a-entrega/provas/skill.patch):** o item 11 de "Conduzir a fase", a pergunta de aprovação e os cortes. No teste, sai só a afirmação que prendia o número de um plano antigo.
- **D, no `env` do `pecas/claude/settings.json`:** `"CLAUDE_CODE_RETRY_WATCHDOG": "1"`, `"CLAUDE_CODE_RETRY_WATCHDOG_MAX_USAGE_LIMIT_WAIT_MS": "19800000"`, `"CLAUDE_CODE_RETRY_WATCHDOG_USAGE_LIMIT_RECHECK_MS": "600000"`.
- **E, na tabela de campos do `feature.md`, depois de `depois`:** "| `entrega` | Opcional, só com `devs: 1`. `entrega: producao`: o sim da aprovação vale até a branch de deploy, pelo passo de "Commit e release" do `convencoes.md`. Sem a linha, a entrega para na branch de integração |"
- **F, no `feature.md`, na lista de como escrever o critério:** "- **Tela com desenho novo diz os tamanhos.** O item começa por `navegador:` e cita os da skill de QA: `navegador: em 390x844 e 1440x900, o botão Salvar aparece inteiro`."
- **G, no `qa.md`, seção nova `## Tamanhos de tela`, depois de "Protocolo de execução":** "`<celular 390x844x3,mobile,touch e computador 1440x900x1, ou os do projeto>`. Para cada tamanho que o item cita: `emulate` com esse `viewport`, recarregar, conferir o item e rodar o script abaixo. `passa da tela` é `FAIL` naquele tamanho. No fim, `emulate` sem `viewport`." E o script, num bloco de código:

```js
() => { const d = document.documentElement, L = d.clientWidth; if (d.scrollWidth <= L + 1) return L + 'px: cabe'; const f = [...document.querySelectorAll('body *')].filter(e => e.getBoundingClientRect().right > L + 1).slice(0, 3).map(e => e.tagName.toLowerCase() + (e.id && '#' + e.id)); return L + 'px: passa da tela (' + d.scrollWidth + 'px): ' + f.join(', ') }
```

- **H, no `navegador`, fim da regra 2:** "Item com tamanhos de tela: seguir a seção "Tamanhos de tela" da skill, com uma linha de resultado por tamanho."
- **I, linha nova do medidor, depois de `SESSOES`:** `PESSOA N mensagens, K logo depois de limite ou erro (P%) | Q perguntas do assistente`.

O script da G foi provado no Chrome em 01/01/2027: numa página com tabela larga, deu `390px: passa da tela (818px): div, button#b` e `1440px: cabe`.

## Limites aceitos

- A espera gasta a janela nova assim que ela abre, sem a pessoa por perto. No terminal, o Claude Code já faz isso.
- As chaves valem também para queda de servidor e de rede: a sessão insiste mais, em vez de parar com erro.
- Um robô de CI que use o `.claude/` do projeto também espera até 5h30. Quem tem um põe `"0"` no `.claude/settings.local.json` dele, ou passa por `--settings`; a variável de ambiente do processo não desliga.
- O teto existe desde o Claude Code 2.1.301. Entre a 2.1.186 e a 2.1.300, a espera não tem teto, e o limite da semana prende a sessão até alguém mandar parar.
- Não provado: a conferência a cada 10 minutos, que exige assinatura de verdade, e o texto que a extensão mostra na espera. O limite real seguinte mostra os dois, e a linha `PESSOA` diz se os "continue" sumiram.
- Até o [311226-3](311226-3-a-prova-que-ve-o-erro.md) sair, ninguém manda o roteiro de tela ao `navegador` sozinho no portão: os tamanhos valem quando a sessão o chama.
- O script da G pega página mais larga que a tela. Texto cortado e botão coberto dependem do que o item pede.
- Projeto já instalado ganha os textos G e H só quando alguém faz o Passo 4 da atualização.

## Histórias

### US-4000 — O trabalho segue depois do limite

Como quem usa o prumo na extensão do VS Code, quero que o trabalho volte sozinho quando o limite de 5 horas libera, para não ficar de plantão digitando "continue".

#### AC-4000 — A sessão espera e volta sozinha

- **Dado** um projeto com as chaves do kit
- **Quando** o limite de 5 horas chega no meio do trabalho
- **Então** a sessão espera a hora de liberar e retoma sozinha
- **E** o limite da semana para na hora, como hoje
- **E** quem põe `"0"` na chave fica como hoje
- **E** o pedido de parar funciona durante a espera

Verificação:
1. `python3 docs/plans/010127-do-sim-a-entrega/provas/espera.py | grep -cE '^ok   com as chaves, libera em (12 s: retomou|2 horas: esperando)$' | grep -qx 2`
2. `python3 docs/plans/010127-do-sim-a-entrega/provas/espera.py | grep -qx 'ok   com as chaves, libera em 3 dias: parou'`
3. `python3 docs/plans/010127-do-sim-a-entrega/provas/espera.py | grep -qx 'ok   desligada com 0, libera em 2 horas: parou'`
4. `python3 docs/plans/010127-do-sim-a-entrega/provas/espera.py | grep -qx 'ok   com as chaves, e a pessoa manda parar: parou'`

#### AC-4001 — O projeto já instalado recebe, e o que é dele fica

- **Dado** um projeto instalado antes, sem as chaves
- **Quando** alguém roda a atualização
- **Então** as três entram no `.claude/settings.json`
- **E** a que o projeto já tem, com qualquer valor, não muda
- **E** no arquivo de formato próprio, a atualização dá o trecho a colar
- **E** remover o prumo tira as três, e deixa a que a pessoa mudou

Verificação:
1. `grep -qF -e 'env_devido: as três chaves que faltam entram' tests/settings.test.py && sh testar.sh tests/settings.test.py`
2. `grep -qF -e 'env_devido: a chave do projeto fica com o valor dele' tests/settings.test.py && sh testar.sh tests/settings.test.py`
3. `grep -qF -e 'env_devido: formato próprio vira trecho a colar' tests/settings.test.py && sh testar.sh tests/settings.test.py`
4. `grep -qF -e 'env: a remoção tira as do kit e deixa a mudada' tests/remocao.test.py && sh testar.sh tests/remocao.test.py`

#### AC-4002 — Este repositório também espera

- **Dado** a máquina de quem desenvolve o prumo
- **Quando** ela roda o `ligar-no-kit.py`
- **Então** o `.claude/settings.json` local ganha as três chaves
- **E** as outras do `env` do kit não entram, e as que já estavam ficam

Verificação:
1. `grep -qF -e 'env: as três chaves da espera entram' tests/ligar-no-kit.test.py && sh testar.sh tests/ligar-no-kit.test.py`
2. `grep -qF -e 'env: só as da espera, e o que já estava fica' tests/ligar-no-kit.test.py && sh testar.sh tests/ligar-no-kit.test.py`

### US-4001 — Eu sei quanto o prumo me chama

Como dono do projeto, quero ver quantas vezes fui chamado, para saber se uma mudança no prumo me poupou de verdade.

#### AC-4003 — O medidor conta as mensagens da pessoa

- **Dado** o histórico de um projeto
- **Quando** alguém roda o medidor
- **Então** sai a linha `PESSOA`, com as mensagens, as que vieram logo depois de limite ou erro, e as perguntas do assistente
- **E** mensagem de subagente, de gancho, de outra sessão e de `claude -p` não conta
- **E** no OpenCode a conta é a mesma

Verificação:
1. `grep -qF -e 'pessoa: mensagens, retomadas e perguntas' pecas/claude/medir-consumo.test.py && sh testar.sh pecas/claude/medir-consumo.test.py`
2. `grep -qF -e 'pessoa: o que não é gente não conta' pecas/claude/medir-consumo.test.py && sh testar.sh pecas/claude/medir-consumo.test.py`
3. `grep -qF -e 'pessoa: a mesma conta no opencode' pecas/claude/medir-consumo.test.py && sh testar.sh pecas/claude/medir-consumo.test.py`

### US-4002 — Digo sim uma vez, e vai até onde combinei

Como dono do projeto, quero dizer na aprovação até onde a entrega vai, para não ser chamado de novo só para autorizar o que eu já tinha autorizado.

#### AC-4004 — O plano diz até onde a entrega vai

- **Dado** um plano de um dev
- **Quando** ele traz `entrega: producao`
- **Então** o validador aceita
- **E** recusa outro valor, a linha repetida e a linha com 2 ou mais devs, com o motivo

Verificação:
1. `grep -qF -e 'passa-entrega-producao' pecas/scripts/verificar.test.sh && sh testar.sh pecas/scripts/verificar.test.sh`
2. `grep -qF -e 'reprova-entrega-valor' pecas/scripts/verificar.test.sh && grep -qF -e 'reprova-entrega-repetida' pecas/scripts/verificar.test.sh && grep -qF -e 'reprova-entrega-dois-devs' pecas/scripts/verificar.test.sh && sh testar.sh pecas/scripts/verificar.test.sh`

#### AC-4005 — Com tudo verde, ela vai sem perguntar

- **Dado** um plano aprovado com `entrega: producao`
- **Quando** todas as tarefas dele estão concluídas e o CI está verde
- **Então** a sessão segue o lançamento do projeto até a branch de deploy, sem perguntar
- **E** com tela que a pessoa não viu, ela mostra e espera
- **E** com permissão negada, senha ou código da pessoa, ela para e dá o comando pronto
- **E** a `SKILL.md` não fica maior

Verificação:
1. `grep -qF -e 'entrega: com a linha, vai até a produção' tests/skill-spec.test.py && sh testar.sh tests/skill-spec.test.py`
2. `grep -qF -e 'entrega: tela não vista espera a pessoa' tests/skill-spec.test.py && sh testar.sh tests/skill-spec.test.py`
3. `grep -qF -e 'entrega: a permissão vence a linha' tests/skill-spec.test.py && sh testar.sh tests/skill-spec.test.py`
4. `test "$(wc -c < pecas/spec/SKILL.md)" -le 40255`

#### AC-4006 — O plano da fila não segura a versão

- **Dado** um plano só proposto, commitado depois da última tag, que diz `pode sair: não`
- **Quando** alguém roda o `pode-sair`
- **Então** ele não recusa por causa desse plano
- **E** se uma tarefa dele já começou, recusa como hoje

Verificação:
1. `grep -qF -e 'confere pode-sair-so-proposto 0' pecas/scripts/frentes/frentes.test.sh && sh testar.sh pecas/scripts/frentes/frentes.test.sh`
2. `grep -qF -e 'confere pode-sair-proposto-comecado 1' pecas/scripts/frentes/frentes.test.sh && sh testar.sh pecas/scripts/frentes/frentes.test.sh`

### US-4003 — A tela serve no celular

Como quem recebe a entrega, quero a tela conferida no celular e no computador, para não achar o defeito depois de pronta.

#### AC-4007 — Um resultado por tamanho

- **Dado** um critério de tela que cita dois tamanhos
- **Quando** o `navegador` confere
- **Então** ele devolve um resultado por tamanho
- **E** página mais larga que a tela é `FAIL` naquele tamanho
- **E** no fim a aba volta ao tamanho dela

Verificação:
1. `grep -qF -e 'um resultado por tamanho' tests/agentes.test.py && sh testar.sh tests/agentes.test.py`
2. `grep -qF -e 'passa da tela é FAIL' tests/agentes.test.py && sh testar.sh tests/agentes.test.py`
3. `grep -qF -e 'a aba volta ao tamanho dela' tests/agentes.test.py && sh testar.sh tests/agentes.test.py`

#### AC-4008 — Quem lê sabe o que mudou

- **Dado** alguém que atualiza o prumo
- **Quando** lê a documentação
- **Então** acha o que a espera faz e como desligar
- **E** acha o que a linha `entrega:` autoriza, e o que ela não autoriza
- **E** o Passo 4 da atualização diz o que portar

Verificação:
1. `grep -qF 'CLAUDE_CODE_RETRY_WATCHDOG' docs/DOCUMENTACAO.md && grep -qF 'CLAUDE_CODE_RETRY_WATCHDOG' pecas/spec/templates/ambiente-ia.md`
2. `grep -qF 'entrega: producao' docs/DOCUMENTACAO.md && sh testar.sh tests/doc-comandos.test.py tests/doc-ambiente.test.py`
3. `grep -qF 'CLAUDE_CODE_RETRY_WATCHDOG' ATUALIZAR.md && grep -qF 'Tamanhos de tela' ATUALIZAR.md`

## Grafo

```plano
limite: 4
devs: 1
justificativa: quatro tarefas abrem sem arquivo em comum, e três delas são trecho pronto ou ponto único; a documentação fecha

### T-4000 — A espera do limite no kit e na atualização [concluida]
- refs: AC-4000, AC-4001
- depende: -
- escreve: pecas/claude/settings.json, instalador/borda/settings.py, atualizar.py, tests/settings.test.py, tests/atualizar.test.py
- possui: EnvDaEspera
- le: -
- contexto: o texto D no env. Em instalador/borda/settings.py, env_devido(proj) devolve os pares (chave, valor) CLAUDE_CODE_RETRY_WATCHDOG* do env do settings do kit que faltam no do projeto, lidos do arquivo do kit e não de lista fixa (o teste de caracterização usa um kit sem env), e ligar_env(proj, devidos, aplicar) segue o molde de ligar_hooks e detectar_hooks: só regrava o arquivo canônico, e senão devolve a pendência com o trecho a colar; env ausente nasce, env que não é objeto vira pendência. O atualizar.py chama os dois logo depois de acertar_allows, e a docstring ganha uma frase. No tests/atualizar.test.py, a conferência "o settings.json ganha so o attribution vazio, os hooks e os allows do kit" passa a esperar também as três chaves, e nada mais nela muda. Os testes de ponta a ponta do instalador recusam o kit com mudança por commitar: rodam no portão, depois do commit
- prova: antes de mexer, o espera.py sai 1, porque faltam as chaves; depois, sai 0 nos seis casos. A chave do projeto com "0" não muda na atualização
- verifica: grep -qF -e 'env_devido: as três chaves que faltam entram' tests/settings.test.py && grep -qF -e 'env_devido: a chave do projeto fica com o valor dele' tests/settings.test.py && grep -qF -e 'env_devido: formato próprio vira trecho a colar' tests/settings.test.py && sh testar.sh tests/settings.test.py tests/atualizar.test.py tests/atualizar-caracterizacao.test.py && python3 docs/plans/010127-do-sim-a-entrega/provas/espera.py
- executor: mecanico

### T-4001 — Remover o prumo tira a espera [concluida]
- refs: AC-4001
- depende: T-4000
- escreve: instalador/acoes.py, tests/remocao.test.py
- possui: -
- le: EnvDaEspera
- contexto: em instalador/acoes.py, uma constante ENV_DO_KIT ao lado de PROTECOES_DO_KIT, com os três pares do texto D; o settings_sem_kit tira do env cada chave cujo valor é o do kit, e tira o env que esse corte deixou vazio. BASH_MAX_OUTPUT_LENGTH e a de compactação ficam, como hoje. O teste prova também que a constante é igual ao que está no pecas/claude/settings.json
- prova: com "0" posto pela pessoa, a chave fica; com o valor do kit, sai
- verifica: grep -qF -e 'env: a remoção tira as do kit e deixa a mudada' tests/remocao.test.py && grep -qF -e 'env: a lista da remoção é a do settings do kit' tests/remocao.test.py && sh testar.sh tests/remocao.test.py tests/remover.test.py tests/remocao-sobras.test.py
- executor: mecanico

### T-4002 — A espera no repositório do kit [concluida]
- refs: AC-4002
- depende: T-4000
- escreve: manutencao/ligar-no-kit.py, tests/ligar-no-kit.test.py
- possui: -
- le: EnvDaEspera
- contexto: o configuracao() de manutencao/ligar-no-kit.py devolve também as chaves CLAUDE_CODE_RETRY_WATCHDOG* do env da fonte, e só elas: a de compactação mudaria esta sessão. O arquivos() junta essas chaves ao env que o settings local já tem, em vez de trocar o env inteiro no atual.update. O --conferir passa a acusar a falta delas
- prova: settings local com env próprio sai com o dele mais as três
- verifica: grep -qF -e 'env: as três chaves da espera entram' tests/ligar-no-kit.test.py && grep -qF -e 'env: só as da espera, e o que já estava fica' tests/ligar-no-kit.test.py && sh testar.sh tests/ligar-no-kit.test.py
- executor: mecanico

### T-4003 — O medidor conta as mensagens da pessoa [concluida]
- refs: AC-4003
- depende: -
- escreve: pecas/claude/medir-consumo.py, pecas/claude/medir-consumo.test.py
- possui: -
- le: -
- contexto: três contagens novas no novo(), preenchidas no medir_claude e no medir_opencode, levadas pelo ResumoDoMedidor e impressas pelo texto I. Claude Code, só no transcript principal: conta a entrada type user sem tool_result, sem isMeta, isSidechain nem isCompactSummary, com entrypoint que não começa por sdk-, e com origin.kind igual a human; sem origin, vale a que não começa por < nem por [Request interrupted. Vem logo depois de limite ou erro quando a última resposta antes dela tem isApiErrorMessage. Pergunta é o tool_use AskUserQuestion. OpenCode: mensagem role user de sessão sem parent_id, com agent diferente de etapa e condutor e com parte text sem synthetic; o erro é o campo error da resposta anterior, menos MessageAbortedError; a pergunta é a ferramenta question. Confira se o ler() não descarta as entradas que interessam. Nada entra na linha de base nem no DELTA
- prova: no histórico deste repositório, a linha fica perto de 591 mensagens e 96 depois de limite ou erro, contadas em 01/01/2027
- verifica: grep -qF -e 'pessoa: mensagens, retomadas e perguntas' pecas/claude/medir-consumo.test.py && grep -qF -e 'pessoa: o que não é gente não conta' pecas/claude/medir-consumo.test.py && grep -qF -e 'pessoa: a mesma conta no opencode' pecas/claude/medir-consumo.test.py && sh testar.sh pecas/claude/medir-consumo.test.py tests/medir-skill.test.py tests/painel-consumo.test.py tests/precos.test.py
- executor: mecanico

### T-4004 — A linha entrega no plano [concluida]
- refs: AC-4004
- depende: -
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh, pecas/scripts/fixtures/plano/passa-entrega-producao.md, pecas/scripts/fixtures/plano/reprova-entrega-valor.md, pecas/scripts/fixtures/plano/reprova-entrega-repetida.md, pecas/scripts/fixtures/plano/reprova-entrega-dois-devs.md, pecas/spec/templates/feature.md
- possui: CampoEntrega
- le: -
- contexto: git apply no trecho A, o texto E no feature.md, e quatro planos de exemplo pelo molde de reprova-devs-invalido.md e reprova-dev-fora-do-intervalo.md, com as conferências deles no verificar.test.sh
- prova: as três recusas dizem o motivo, e o plano sem a linha sai igual ao de hoje
- verifica: grep -qF -e 'passa-entrega-producao' pecas/scripts/verificar.test.sh && grep -qF -e 'reprova-entrega-valor' pecas/scripts/verificar.test.sh && grep -qF -e 'reprova-entrega-repetida' pecas/scripts/verificar.test.sh && grep -qF -e 'reprova-entrega-dois-devs' pecas/scripts/verificar.test.sh && grep -qF 'entrega: producao' pecas/spec/templates/feature.md && sh testar.sh pecas/scripts/verificar.test.sh
- executor: mecanico

### T-4005 — O plano da fila não segura a versão [concluida]
- refs: AC-4006
- depende: -
- escreve: pecas/scripts/frentes/pode-sair.sh, pecas/scripts/frentes/frentes.test.sh
- possui: -
- le: -
- contexto: git apply no trecho B, que traz a mudança e os quatro casos de teste: só proposto, só pronta, aprovado que cita o status de outro, e proposto com tarefa começada
- prova: ensaiado em 01/01/2027: sem a mudança, o caso pode-sair-so-proposto reprova; com ela, a suíte fecha verde
- verifica: grep -qF -e 'confere pode-sair-so-proposto 0' pecas/scripts/frentes/frentes.test.sh && grep -qF -e 'confere pode-sair-proposto-comecado 1' pecas/scripts/frentes/frentes.test.sh && sh testar.sh pecas/scripts/frentes/frentes.test.sh
- executor: mecanico

### T-4006 — A condução vai até a produção [concluida]
- refs: AC-4005
- depende: T-4004, T-4005
- escreve: pecas/spec/SKILL.md, tests/skill-spec.test.py
- possui: -
- le: CampoEntrega
- contexto: git apply no trecho C. No tests/skill-spec.test.py, três conferências do item 11, cada uma com a mutação que a reprova, pelo molde de condutor_para_so_nas_paradas. A frase das paradas do item 7 fica, e ganha "salvo o item 11"
- prova: tirar do item 11 a tela não vista, ou a permissão negada, reprova
- verifica: grep -qF -e 'entrega: com a linha, vai até a produção' tests/skill-spec.test.py && grep -qF -e 'entrega: tela não vista espera a pessoa' tests/skill-spec.test.py && grep -qF -e 'entrega: a permissão vence a linha' tests/skill-spec.test.py && test "$(wc -c < pecas/spec/SKILL.md)" -le 40255 && sh testar.sh tests/skill-spec.test.py tests/etapa.test.py tests/juiz-regra.test.py tests/agentes.test.py
- executor: mecanico
- motivo_depende: o item 11 chama o pode-sair, que sem a T-4005 recusaria por causa da fila

### T-4007 — A tela conferida em cada tamanho [concluida]
- refs: AC-4007
- depende: T-4004
- escreve: manutencao/agentes/navegador.md, pecas/claude/agents/navegador.md, pecas/opencode/agents/navegador.md, pecas/spec/templates/qa.md, pecas/spec/templates/feature.md, tests/agentes.test.py
- possui: -
- le: -
- contexto: os textos F, G e H. O navegador se edita na fonte, manutencao/agentes/navegador.md, e as duas cópias saem do manutencao/gerar-agentes.py
- prova: as três conferências leem o qa.md e as duas cópias do navegador
- verifica: python3 manutencao/gerar-agentes.py --verificar && grep -qF -e 'um resultado por tamanho' tests/agentes.test.py && grep -qF -e 'passa da tela é FAIL' tests/agentes.test.py && grep -qF -e 'a aba volta ao tamanho dela' tests/agentes.test.py && sh testar.sh tests/agentes.test.py
- executor: mecanico
- motivo_depende: as duas escrevem o feature.md

### T-4008 — A documentação diz o que mudou [concluida]
- refs: AC-4008
- depende: T-4001, T-4002, T-4003, T-4006, T-4007
- escreve: docs/DOCUMENTACAO.md, ATUALIZAR.md, pecas/spec/templates/ambiente-ia.md, CHANGELOG.md
- possui: -
- le: -
- contexto: em linguagem de quem chega. No DOCUMENTACAO: a espera, como desligar e os Limites aceitos dela; a linha entrega, perto de "A ordem entre planos"; o pode-sair com plano só proposto, em "Fechar a versão"; a linha PESSOA, na lista de linhas do medidor. No ATUALIZAR: as três chaves na linha do settings.json da tabela do Passo 4, e os textos G e H para portar. No ambiente-ia.md, as três na frase dos limites mecânicos. No CHANGELOG, em "Não lançado", uma entrada por assunto. O README não muda
- prova: quem lê sabe desligar a espera e sabe o que a linha entrega não autoriza
- verifica: grep -qF 'CLAUDE_CODE_RETRY_WATCHDOG' docs/DOCUMENTACAO.md && grep -qF 'CLAUDE_CODE_RETRY_WATCHDOG' ATUALIZAR.md && grep -qF 'CLAUDE_CODE_RETRY_WATCHDOG' pecas/spec/templates/ambiente-ia.md && grep -qF 'entrega: producao' docs/DOCUMENTACAO.md && grep -qF 'Tamanhos de tela' ATUALIZAR.md && sh testar.sh tests/doc-ambiente.test.py tests/doc-comandos.test.py tests/doc-hooks.test.py tests/doc-telas.test.py
- executor: mecanico
- motivo_depende: a documentação descreve o que as outras deixaram pronto
```

## Execução

Aprovado pelo dono em 01/01/2027, à frente do 281226-3 e do 311226-3.

Etapa 1 concluída em 01/01/2027: T-4000, T-4003, T-4004 e T-4005, todas pelo `mecanico`, sem subida. O primeiro portão reprovou em quatro testes: o `atualizar.py` passou de 600 linhas (T-4000), e os quatro planos de exemplo mudaram a contagem de arquivos da documentação e do site (T-4004). Cada um corrigido numa volta; o segundo fechou com 204 verdes. O `espera.py` deu os seis casos, e a linha `PESSOA` deste repositório, 593 mensagens e 96 depois de limite ou erro.

Etapa 2 concluída em 01/01/2027: T-4001, T-4002, T-4006 e T-4007, todas pelo `mecanico`, sem subida. A `SKILL.md` ficou com 40.249 bytes. O primeiro portão sobre os commits deu 203 verdes e 1 vermelho, o caso "dois comandos ao mesmo tempo" do `tests/ambiente-uma-vez.test.py`; o segundo, sem mudança de código, fechou com 204 verdes. O caso não usa nada que a etapa mudou. Repetido 60 vezes sob carga no 9f56e42 e 60 no eac5940, não falhou em nenhuma: a causa não foi achada.

Achados menores da etapa 2, fora do escopo dela: o `testar.sh` mostra só as 15 últimas linhas do teste que falha, e o detalhe desse vermelho se perdeu; o `manutencao/ligar-no-kit.py` regrava o settings local que não é JSON válido, em vez de o deixar intacto.

Etapa 3 concluída em 01/01/2027: T-4008, pelo `mecanico`, sem subida. O portão fechou com 204 verdes. O `ATUALIZAR.md` também manda portar a linha `entrega` e o critério com tamanhos do `feature.md`, que é instância no projeto e não vem sozinho.

Juízo do plano, antes da aprovação: 1 juiz, lente de coerência e execução, em 01/01/2027. Não fechou: 1 BLOQUEIA (a T-4000 quebrava o `tests/atualizar.test.py`, fora do `escreve`), 3 CORRIGE (o item 11 valia no fim da fase, e não do plano; o passo que punha `pode sair: sim` não servia para nada; o plano `pronta` ainda barrava a versão) e 1 NOTA (o item 7 sem a exceção). Os cinco corrigidos no texto e nos trechos, e os trechos provados de novo. A lente de trava corre sobre o diff da T-4000 e da T-4004.

Fechamento em 01/01/2027. Revisão por cláusula por 2 `pleno`: nenhuma cláusula sem prova, fora o que os "Limites aceitos" já declaram. Corrigido:

- o medidor não contava a mensagem digitada em fila e contava de novo a copiada por sessão retomada. Neste repositório, a linha `PESSOA` passa de 593 e 96 (16%) para 621 e 88 (14%): é a base da D7 daqui em diante;
- bordas sem teste: o `pode-sair` no item 11, o plano proposto com tarefa concluída, o ponteiro do `navegador` para os tamanhos de tela e as três chaves uma a uma;
- o teto da espera é por tempo, e não por tipo de limite: um limite da semana que libera antes de 5h30 também é esperado. A documentação diz isso; o texto do AC-4000 ("o limite da semana para na hora") ficou como o dono aprovou.

Ficou, menor: o script dos tamanhos de tela é conferido por texto, e foi provado no Chrome em 01/01/2027; as frases da documentação não são conferidas uma a uma; no OpenCode, pela leitura do filtro e sem medida, `opencode run` conta como mensagem da pessoa; a conferência nos tamanhos de tela não foi exercitada no OpenCode, e a nota do `qa.md` ("lá só `take_snapshot`") pode ser lida como sem `emulate`.

Fora deste plano, visto na correção: as chamadas e o custo do medidor repetem o que uma sessão retomada copia, cerca de 11% a mais neste repositório (4.048 contagens a mais em 35.891 respostas). Pede tarefa própria.

Roteamento: leve 9, pleno 0; subidas: nenhuma; custo por executor nesta fase: etapa US$ 5,01, pleno US$ 1,59 (a revisão e a correção do medidor), juiz-forte US$ 0,63, mecanico US$ 0,47, a sessão principal e o resto US$ 1,63, no total US$ 9,33.

Depois do fechamento, a pedido do dono em 01/01/2027, dois pontos desta fase foram tratados, com a decisão delegada à sessão:

- o medidor conta uma vez a chamada que a sessão retomada copia. Neste repositório, 40.005 chamadas e US$ 2.669 passam a 36.012 e US$ 2.383. A linha de base antiga pede para ser regravada, no medidor e no aviso de consumo;
- a espera do CI vai até 2 horas. No Claude Code ela roda em segundo plano (`ci --fechar --longo`, teto de 6.600 s, abaixo do corte da ferramenta); no subagente síncrono e no OpenCode, em blocos de 9 minutos.

A rodada de CI do d223ca5, com as 9 tarefas e a revisão, caiu só no macOS, em `tests/guarda-mutacao.test.py`, na prova de tempo do prazo. O arquivo não muda desde 28/12/2026 e passou no mesmo job nos dois commits anteriores.

Depois dos dois ajustes, o CI do 66e48ff caiu só no passo do shellcheck, numa linha de teste do `--longo`, corrigida no 211f1cd.

ci: verde (211f1cd), nos três sistemas, com o `tests/guarda-mutacao.test.py` passando no macOS.

## Conferência

Painel: 2 juízes · coerência e execução (T-4000, T-4004) · trava e segurança (T-4000, T-4004)
coerência e execução · antes da aprovação, em `## Execução` · 1 BLOQUEIA, 3 CORRIGE, 1 NOTA
trava e segurança · opus · 0 BLOQUEIA, 1 CORRIGE, 1 NOTA
Aceitos: o limite do robô de CI mandava pôr `"0"` no ambiente, que não desliga; corrigido em "Limites aceitos". A NOTA é a pasta temporária do juiz, sem efeito no código.
Rebatidos: nenhum.
coerência e execução, sobre as duas correções · opus · 0 BLOQUEIA, 4 CORRIGE, 2 NOTA: aceitos os 4 e a nota do projeto instalado; `frentes.sh` fora do `allow` é anterior, e permissão é do dono.
Ao dono: nenhum.

## Comunicados

- **C-010127-1426-010127-do-sim-a-entrega → todas:** @61e22c5 MONTAGEM peca-contradiz-ac: o limite do robô de CI, em "Limites aceitos" do plano 010127, mandava desligar a espera pela variável de ambiente, que não desliga; a T-4008 publicaria a instrução, contra o AC-4008
- **fechado: C-010127-1426-010127-do-sim-a-entrega · 01/01/2027:** @61e22c5 corrigido no texto do plano, em Limites aceitos
