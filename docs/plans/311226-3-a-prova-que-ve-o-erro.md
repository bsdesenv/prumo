# A prova que vê o erro

> 31/12/2026 · kit `prumo` · plano · status: proposto · devs: 1 ·
> Pedido do dono em 31/12/2026, depois de ler o fluxo do pstack, do tstack e das skills do Matt Pocock: reforçar a qualidade do que os projetos com o prumo entregam, com o mínimo de tokens. Entra na fila depois do [281226-3](281226-3-o-segredo-nao-sobe.md).
> Lema: teste verde só vale se ele sabe ficar vermelho.

pode sair: não — não começou; vai numa versão depois da 1.12.0, com o aval do dono.

## Contexto

O prumo garante que a prova existe e passou. Não garante que ela pegaria o erro. Conferido em 31/12/2026, no c0c1fb1:

| O que falta | Onde se vê |
|---|---|
| Nada manda ver o defeito acontecer antes de corrigir | nenhuma regra fala em reproduzir nem em ver o teste falhar |
| O roteiro de tela é prometido e ninguém o chama | `roteamento.md:167` promete; o portão, na regra 7 da `etapa`, não cita o `navegador` |
| O projeto não registra como subir o sistema | `qa.md:21` deixa "Setup e sessão" em branco |
| O teste não pode ser afrouxado, o portão e o lint podem | a frase das peças só fala do teste |
| Ninguém diz o que é teste que não prova | a seção de teste do `convencoes.md` só diz quando testar |
| A lista do que é crítico no projeto não é pedida a ninguém | o validador lê `spec/trava.txt`; o `COMO-REPLICAR.md:298` só a cita, sem passo que a crie |
| A revisão por cláusula existe e nenhum passo a chama | `SKILL.md:189`, fora de "Conduzir a fase" |

Sem a lista do penúltimo item, o juiz de trava só vigia os arquivos do próprio kit: permissão, pagamento e migração do projeto passam sem ele.

## Fora de escopo

- Agente, fase ou relatório novo.
- Vários modelos revisando até concordar, revisão de código em toda tarefa, retrospectiva em toda tarefa e merge automático.
- Instalar ou exigir ferramenta de mutação. O projeto que já tem uma pode pô-la no `verifica` da tarefa crítica, só no arquivo dela.
- Guardar print ou vídeo no repositório.
- Perguntar ao juiz do plano que cenário ninguém previu: fica para um experimento à parte.

## Decisões

- **D1. Uma regra só, dois casos.** Em defeito e em tarefa crítica, o teste vem antes: falha, o código entra, passa. É o próprio executor que faz, sem agente novo.
- **D2. Crítico é o caminho, e não o tamanho.** Tarefa crítica é a que escreve num caminho de `spec/trava.txt`, com o que quebra produção, vaza dado ou some com dado. Tarefa grande se divide; não ganha revisão a mais por ser grande.
- **D3. Quem decide é a lista, e não o agente.** O dono preenche a lista na montagem, e o validador lê. O agente que se acha em caso crítico não muda nada sozinho.
- **D4. O que a tarefa crítica ganha.** A prova vista falhar (D1) e o juiz de trava, que já existe, sobre o diff. Se ele bloqueia, corrige-se e há um fechamento só; sem acordo, vai ao dono. Não há laço.
- **D5. A retrospectiva tem outro gatilho.** Defeito que escapou de plano concluído vira `MONTAGEM:`, que já pede checagem. Entrega que deu certo não tem retrospectiva.
- **D6. A revisão por cláusula muda de lugar.** O juiz de trava faz a pergunta dela, no diff que ele já lê, e a peça solta sai do kit. No projeto instalado, ela entra nas `aposentadas` do `maquina.json`: a cópia igual à do kit sai, e a que alguém mudou fica.
- **D7. O que entra é pago pelo que sai.** A `SKILL.md`, relida em toda sessão, não termina maior do que começou.
- **D8. A tela é conferida só quando o critério pede,** pelo item de `Verificação:` que começa por `navegador:`. Um roteiro por vez. A `etapa` lê só a seção da receita na skill de QA, sem a sessão repeti-la no prompt.
- **D9. O que o projeto preencheu não se troca.** A regra que precisa chegar a todos vai na `SKILL.md`, que a atualização troca. O resto chega pelo Passo 4 do `ATUALIZAR.md` ou como arquivo que falta.
- **D10. A safety-net não muda.** Nenhuma tarefa toca nos arquivos dela.

## Textos

O executor copia daqui, e só ajusta o que o teste pedir.

- **A, na `SKILL.md`, item "Como se prova que funcionou":** "**Em defeito e em tarefa crítica (caminho de `spec/trava.txt`), a prova se vê falhar:** o `prova` pede a saída vermelha antes e a verde depois. Sem teste barato, vale reproduzir pela tela ou pelo comando; quem não reproduz diz `não reproduzi`, e vai ao dono. Defeito que escapou de plano concluído sai também como `MONTAGEM:`."
- **B, no `convencoes.md`, seção "Quando a tarefa exige teste":** "**Teste que não prova não conta:** o que calcula o esperado com a mesma conta do código, o que simula resposta que o sistema real não dá, e o que quebra quando só o código por dentro mudou. O esperado vem do critério ou de um exemplo conhecido."
- **C, na frase que já existe:** "No teste, no portão, no CI e no lint, muda só o que o AC mudou: nada se apaga, pula nem afrouxa."
- **D, na regra 7 da `etapa`:** "Item de `Verificação:` que começa por `navegador:` roda depois da integração, um por vez: suba o sistema pela receita da skill de QA, se não estiver no ar, mande o roteiro ao `navegador` e derrube só o que subiu. `FAIL` é portão vermelho. `BLOCKED`, ou projeto sem `navegador`, vira linha em `## NÃO CONFERIDO`, com destino ao dono."
- **E, no `juiz.md`, "Prompt do painel":** "Na lente `trava e segurança`, some: `Para cada Então das tarefas, o teste que o prova, com arquivo:linha, e o erro que ele deixaria passar. Sem prova, ou sem a saída vermelha, CORRIGE.` O prompt leva a saída vermelha e a verde de cada tarefa."

## Limites aceitos

- Defeito que só aparece às vezes pode não se reproduzir: a tarefa diz isso e o dono decide.
- Caminho crítico fora da lista não ganha o juiz.
- Projeto sem navegador tem a tela conferida pelo dono.
- Projeto já instalado só ganha os textos B, C e D quando alguém roda a atualização e faz o Passo 4.

## Histórias

### US-3900 — A entrega do meu projeto foi provada de verdade

Como quem usa o prumo num projeto, quero que a prova de cada entrega pegue o erro que ela diz evitar, para não descobrir em produção.

#### AC-3900 — O defeito é visto antes de ser corrigido

- **Dado** um pedido de correção de defeito
- **Quando** o assistente especifica a tarefa
- **Então** o `prova` pede a falha vista antes e o acerto depois
- **E** sem conseguir reproduzir, ele diz `não reproduzi` e pergunta ao dono

Verificação:
1. `grep -qF -e 'defeito: a prova se vê falhar' tests/skill-spec.test.py && sh testar.sh tests/skill-spec.test.py`
2. `grep -qF -e 'defeito: sem reproduzir, vai ao dono' tests/skill-spec.test.py && sh testar.sh tests/skill-spec.test.py`

#### AC-3901 — O crítico é o que o projeto disse que é

- **Dado** um projeto com a permissão de acesso na lista `spec/trava.txt`
- **Quando** o plano tem uma tarefa que escreve ali
- **Então** o `painel:` do validador traz o juiz de trava para ela, com qualquer tamanho
- **E** a mesma regra da prova vista falhar vale para ela

Verificação:
1. `grep -qF -e 'trava.txt do projeto: tarefa de um arquivo entra no painel' pecas/scripts/verificar.test.sh && sh testar.sh pecas/scripts/verificar.test.sh`
2. `grep -qF -e 'crítica: a prova se vê falhar' tests/skill-spec.test.py && sh testar.sh tests/skill-spec.test.py`

#### AC-3902 — O teste que não prova tem nome

- **Dado** uma tarefa que exige teste
- **Quando** o executor lê a seção de teste do `convencoes.md`
- **Então** ela diz os três testes que não contam e de onde vem o valor esperado

Verificação:
1. `grep -qF -e 'convenções: teste que não prova' tests/skill-spec.test.py && sh testar.sh tests/skill-spec.test.py`

#### AC-3903 — Ninguém afrouxa a própria checagem

- **Dado** uma tarefa que só passaria mexendo no portão, no CI ou no lint
- **Quando** o executor ou a `etapa` lê a sua regra
- **Então** a regra proíbe, nos dois runtimes, com o mesmo texto

Verificação:
1. `grep -qF -e 'portão, CI e lint não se afrouxam' tests/agentes.test.py && sh testar.sh tests/agentes.test.py tests/juiz-regra.test.py`

#### AC-3904 — A tela que o critério pede é aberta

- **Dado** um critério com item de `Verificação:` que começa por `navegador:`
- **Quando** a etapa fecha
- **Então** o `navegador` recebe o roteiro, nos dois runtimes, e `FAIL` deixa o portão vermelho
- **E** sem navegador, o item vai a `## NÃO CONFERIDO`, com destino ao dono

Verificação:
1. `grep -qF -e 'portão: item navegador vai ao agente' tests/etapa.test.py && sh testar.sh tests/etapa.test.py tests/agentes.test.py`
2. `grep -qF -e 'portão: sem navegador, NÃO CONFERIDO' tests/etapa.test.py && sh testar.sh tests/etapa.test.py`

#### AC-3905 — O projeto diz como subir o sistema

- **Dado** um projeto com tela e navegador ligado
- **Quando** o assistente escreve a skill de QA
- **Então** ela traz como subir, o sinal de pronto, o perfil e os dados de teste, como derrubar e o caminho das 3 a 5 telas principais
- **E** nenhuma senha fica escrita nela
- **E** a montagem só a dá por pronta depois de segui-la uma vez, do começo ao fim

Verificação:
1. `grep -qF -e 'qa: a receita tem os cinco campos' tests/qa-receita.test.py && sh testar.sh tests/qa-receita.test.py`
2. `grep -qF -e 'qa: a senha fica fora' tests/qa-receita.test.py && sh testar.sh tests/qa-receita.test.py`
3. `grep -qF -e 'qa: o roteiro manda seguir a receita uma vez' tests/qa-receita.test.py && sh testar.sh tests/qa-receita.test.py`

#### AC-3906 — A lista do que é crítico chega a todo projeto

- **Dado** um projeto novo, ou um já instalado sem `spec/trava.txt`
- **Quando** a instalação ou a atualização roda
- **Então** o arquivo aparece, e a tela diz que falta preencher os caminhos críticos
- **E** a lista que o projeto já escreveu não muda

Verificação:
1. `grep -qF -e 'trava.txt que falta volta e é cobrado' tests/atualizar-instancias.test.py && sh testar.sh tests/atualizar-instancias.test.py tests/manifesto.test.py`
2. `grep -qF -e 'trava.txt do projeto não muda' tests/atualizar-instancias.test.py && sh testar.sh tests/atualizar-instancias.test.py`

#### AC-3907 — O juiz de trava confere a prova

- **Dado** uma tarefa crítica terminada
- **Quando** o juiz de trava lê o diff
- **Então** o prompt pede, para cada `Então`, o teste que o prova e o erro que ele deixaria passar
- **E** a revisão por cláusula solta não aparece mais em nenhuma peça

Verificação:
1. `grep -qF -e 'juiz de trava: cobra a prova de cada Então' tests/juiz-regra.test.py && sh testar.sh tests/juiz-regra.test.py`
2. `! git grep -q 'revisao-fechamento' -- pecas manutencao && sh testar.sh tests/skill-spec.test.py tests/etapa.test.py tests/manifesto.test.py`

#### AC-3908 — A regra muda o que o assistente faz, e o custo é conhecido

- **Dado** um projeto de exemplo com um defeito, uma tarefa crítica e uma tela
- **Quando** o assistente faz cada uma, com o prumo de antes e com o de depois
- **Então** o registro mostra, nos seis casos, se a falha foi vista antes e se a tela foi aberta
- **E** mostra os tokens e o custo de cada caso

Verificação:
1. `grep -qF -e '| tela | depois |' docs/plans/311226-3-a-prova-que-ve-o-erro/provas/bancada.md`
2. `grep -qF -e '| Custo |' docs/plans/311226-3-a-prova-que-ve-o-erro/provas/bancada.md`

## Suposições

| ID | Suposição | Status | Resolução |
|---|---|---|---|
| ASM-3900 | O validador aceita item de `Verificação:` que começa por `navegador:` | resolvida | conferido em 31/12/2026: uma cópia deste plano com o item passa no validador |
| ASM-3901 | No OpenCode, a `etapa` em sessão própria alcança o `navegador`, como já alcança os workers | aberta | a T-3902 confere |

## Grafo de execução

```plano
limite: 2
devs: 1
depois: 281226-3-o-segredo-nao-sobe
justificativa: oito tarefas; o gargalo é a SKILL.md, que quatro delas mudam, uma depois da outra

### T-3900 — A prova se vê falhar, e o teste que não prova [pendente]
- refs: AC-3900, AC-3901, AC-3902
- depende: -
- escreve: pecas/spec/SKILL.md, pecas/spec/templates/convencoes.md, tests/skill-spec.test.py, pecas/scripts/verificar.test.sh
- possui: -
- le: -
- contexto: D1, D2, D5 e os textos A e B. O validador já lê o `spec/trava.txt` (verificar-plano.sh, função `trava_de`): aqui só entra o caso do teste
- prova: ANTES, os casos novos falham no texto de hoje; DEPOIS, passam, e cada um reprova o texto sem a frase
- verifica: sh testar.sh tests/skill-spec.test.py pecas/scripts/verificar.test.sh
- executor: mecanico

### T-3901 — A checagem também não se afrouxa [pendente]
- refs: AC-3903
- depende: T-3900
- escreve: manutencao/agentes/etapa.md, manutencao/agentes/mecanico.md, manutencao/agentes/pleno.md, pecas/claude/agents/, pecas/opencode/agents/, pecas/spec/SKILL.md, pecas/spec/templates/roteamento.md, ATUALIZAR.md, tests/agentes.test.py, tests/juiz-regra.test.py
- possui: -
- le: -
- contexto: o texto C troca a frase que `git grep 'nada se apaga, pula nem afrouxa'` acha, fora de docs/plans. As pastas agents/ são geradas por `python3 manutencao/gerar-agentes.py`: edita-se a fonte
- prova: ANTES, a frase só fala do teste; DEPOIS, fala do portão, do CI e do lint em todas as cópias, e o gerador com `--verificar` sai 0
- verifica: python3 manutencao/gerar-agentes.py --verificar && sh testar.sh tests/agentes.test.py tests/juiz-regra.test.py
- executor: mecanico

### T-3902 — A tela no portão da etapa [pendente]
- refs: AC-3904
- depende: T-3901, T-3903
- escreve: manutencao/agentes/etapa.md, manutencao/agentes/frontmatter/opencode/etapa.yml, pecas/claude/agents/, pecas/opencode/agents/, pecas/spec/SKILL.md, pecas/spec/templates/feature.md, tests/etapa.test.py, tests/agentes.test.py
- possui: -
- le: ReceitaQA
- contexto: D8, o texto D e a ASM-3901. No cabeçalho do OpenCode, o `task` da `etapa` só deixa `mecanico`, `pleno` e `explore`: entra `navegador: allow`. O feature.md ganha uma linha com o formato do item, `navegador: <tela>, <perfil>, <o que conferir>`
- prova: ANTES, a `etapa` do OpenCode tem o `navegador` negado e a regra 7 não o cita; DEPOIS, os dois runtimes o chamam, e um plano com o item passa no validador
- verifica: python3 manutencao/gerar-agentes.py --verificar && sh testar.sh tests/etapa.test.py tests/agentes.test.py tests/skill-spec.test.py
- executor: mecanico

### T-3903 — A receita de subir e usar o sistema [pendente]
- refs: AC-3905
- depende: -
- escreve: pecas/spec/templates/qa.md, COMO-REPLICAR.md, tests/qa-receita.test.py
- possui: ReceitaQA
- le: -
- contexto: D9. No qa.md, a linha "Setup e sessão" vira a seção `## Subir e entrar`, com os cinco campos do AC-3905. Quem sobe e derruba é a `etapa`, porque o `navegador` não tem terminal nem digita senha. No COMO-REPLICAR, o passo da skill de QA manda seguir a receita uma vez e perguntar ao dono o que não achar
- prova: ANTES, a linha é um espaço em branco; DEPOIS, os cinco campos existem, a senha é apontada fora do repositório, e o roteiro manda seguir a receita uma vez
- verifica: sh testar.sh tests/qa-receita.test.py
- executor: mecanico

### T-3904 — A lista do que é crítico [pendente]
- refs: AC-3906
- depende: T-3903
- escreve: pecas/spec/templates/trava.txt, maquina.json, COMO-REPLICAR.md, tests/atualizar-instancias.test.py, tests/manifesto.test.py
- possui: -
- le: -
- contexto: D2, D3 e D9. O arquivo entra em `instancias` do maquina.json, com destino `spec/trava.txt` e uma lacuna: a instância que falta volta sozinha na atualização, a lacuna é cobrada, e a que existe não se troca. A lacuna mora numa linha de comentário (`#`), que o validador ignora. No COMO-REPLICAR, a pergunta das regras invioláveis passa a gerar também esses caminhos
- prova: ANTES, a instalação termina sem o arquivo e sem aviso; DEPOIS, ele aparece com a pendência, e o que o projeto já tinha fica igual, byte a byte
- verifica: sh testar.sh tests/atualizar-instancias.test.py tests/manifesto.test.py tests/instalar-pendencias.test.py
- executor: mecanico

### T-3905 — O juiz de trava cobra a prova, e a revisão solta sai [pendente]
- refs: AC-3907
- depende: T-3902, T-3904
- escreve: pecas/spec/templates/juiz.md, pecas/spec/templates/revisao-fechamento.md, pecas/spec/SKILL.md, manutencao/agentes/etapa.md, pecas/claude/agents/, pecas/opencode/agents/, maquina.json, tests/juiz-regra.test.py, tests/skill-spec.test.py, tests/etapa.test.py, tests/manifesto.test.py, tests/guarda/casos/inofensivos.txt
- possui: -
- le: -
- contexto: D4, D6, D7 e o texto E. O revisao-fechamento.md é apagado, com o parágrafo "Por cláusula" da SKILL.md e a frase da `etapa` que o cita. O juiz só lê: quem mostra a falha é o executor
- prova: ANTES, a lente vai ao juiz só pelo nome; DEPOIS, vai com a cobrança, nada cita a peça que saiu, e `wc -c pecas/spec/SKILL.md` não passa do valor do commit em que o plano começou
- verifica: python3 manutencao/gerar-agentes.py --verificar && sh testar.sh tests/juiz-regra.test.py tests/skill-spec.test.py tests/etapa.test.py tests/manifesto.test.py
- executor: mecanico

### T-3906 — A bancada com assistente real [pendente]
- refs: AC-3908
- depende: T-3905
- escreve: docs/plans/311226-3-a-prova-que-ve-o-erro/provas/bancada.md
- possui: -
- le: -
- contexto: projeto pequeno e inventado, em pasta comum, com o git isolado. Três casos (defeito, crítica, tela), com o kit de antes e o de depois. Teto de US$ 5; ao chegar nele, registra o que tem. Uma rodada por caso mostra o comportamento, não prova estatística, e o registro diz isso
- prova: a tabela tem os seis casos, com a falha vista antes, a tela aberta, os tokens e o custo; o caso em que a regra não mudou nada também entra
- verifica: test "$(grep -cE '^\| (defeito|crítica|tela) \| (antes|depois) \|' docs/plans/311226-3-a-prova-que-ve-o-erro/provas/bancada.md)" -eq 6
- executor: pleno
- decidir: pergunta: rodar no Claude Code e repetir só a tela no OpenCode | rodar os três casos nos dois, se couber no teto
- motivo_depende: a bancada mede o kit com todas as regras já no lugar

### T-3907 — A documentação diz o que mudou [pendente]
- refs: AC-3905, AC-3906
- depende: T-3906
- escreve: docs/DOCUMENTACAO.md, CHANGELOG.md, ATUALIZAR.md
- possui: -
- le: -
- contexto: a tabela "Limites aceitos" em linguagem de quem chega, a lista crítica com um exemplo, e o Passo 4 do ATUALIZAR com o que portar no convencoes.md, nos agentes e na skill de QA. O README não muda
- prova: quem lê sabe o que é tarefa crítica, como preencher a lista e o que portar num projeto já instalado
- verifica: sh testar.sh tests/doc-ambiente.test.py tests/doc-comandos.test.py tests/doc-telas.test.py
- executor: mecanico
- motivo_depende: a documentação cita o que a bancada mediu
```

## Conferência

Os sete pontos de partida passaram por um juiz isento em 31/12/2026, antes do plano. Aceitos: a etapa sobe o sistema, e não o `navegador`; a prova do defeito mora no SPECIFY; a frase das checagens amplia a que existe. Este plano espera na fila: na vez dele, passa pelo juiz de direção, antes da aprovação, como manda o `juiz.md`.

## Aprovação

Pendente.
