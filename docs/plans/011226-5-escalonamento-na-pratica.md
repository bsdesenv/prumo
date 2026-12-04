# O escalonamento na prática: por que o médio leva quase todo o trabalho delegado

> 01/12/2026 · `prumo` · status: concluído em 02/12/2026, M1, M2 e M3 aprovadas pelo dono e executadas no [plano 021226](021226-medida-do-escalonamento.md) (commit 6dcb810, v1.1.0)
> Relacionado: `pecas/spec/templates/roteamento.md` ("o degrau sai do que resta decidir, não do tamanho"); [F1 Custo, seção 6](131126-f1-custo.md); [plano 3](011226-3-vitrine-e-tabela-dos-runtimes.md), em que a vitrine passa a contar o escalonamento como direção, e por isso ele precisa ser verdade.
> Pronto quando: cada pergunta da seção 2 tem número e fonte, há um diagnóstico, e as mudanças propostas têm indicador e decisão do dono. A execução das mudanças vira um plano próprio.

## 1. O que a medição mostrou

Medido em 01/12/2026, numa janela de 30 dias, nas sessões do Claude Code de projetos que usam o kit, com o `medir-consumo`. Os projetos não são nomeados.

| | Projeto A | Projeto B |
|---|---|---|
| Chamadas da sessão que foram a subagente | 77% | 63% |
| Chamadas do `pleno` / do `mecanico` | 2018 / 91 | 1693 / 508 |
| Parte do gasto com subagente que foi ao `pleno` | 97% | 94% |
| Custo de uma chamada do `mecanico`, comparado ao `pleno` | 1/11 | 1/14 |

A regra do roteamento manda o que já está desenhado para o `mecanico`. O que a medição mostra é que quase todo o trabalho delegado fica no `pleno`.

Ressalvas:

- No projeto A, uma sessão responde por 63% do contexto e 70% das chamadas de subagente, e o medidor a marca `CONCENTRADA`. A proporção pode ser de uma tarefa, não de um hábito.
- O custo por chamada compara tarefas diferentes. Ele mostra o preço, não o acerto.

Dois sinais a mais:

- **Projeto C:** 490 chamadas ao `general-purpose` na janela, embora o `settings.json` do projeto negue hoje `Agent(general-purpose)`.
- **Retrabalho:** no único projeto com dado de antes do kit (o B), o retrabalho foi de 24,4% (outubro) para 36,4% (janela atual).

## 2. Perguntas

| # | Pergunta | Como se responde |
|---|---|---|
| P1 | O `general-purpose` passou pela negação? | Comparar as datas das 490 chamadas com a data em que a negação entrou no `settings.json` do projeto, pelo git dele. Se houver chamada depois, a negação não segura: é defeito de trava e passa à frente de tudo, com fixture e correção no kit |
| P2 | A concentração é hábito ou uma sessão? | A proporção `pleno`/`mecanico` por sessão, com a mediana, e não só o total |
| P3 | O que o `pleno` recebeu? | Para cada chamada: o prompt tem `Decidir:`? A decisão é real (uma escolha que o plano não fez) ou ritual (texto para passar pela trava)? Amostra de 30 prompts por projeto, com o critério escrito antes de classificar |
| P4 | De onde veio a chamada? | De uma tarefa do grafo com o campo `decidir:`, ou de uma chamada direta da sessão fora de feature? Contar as duas |
| P5 | O `pleno` fez trabalho de outro degrau? | Na mesma amostra: leitura e contagem (do `levantamento`), tela (do `navegador`), edição fechada (do `mecanico`) |
| P6 | O retrabalho subiu por causa do kit? | Abrir o retrabalho por área de arquivo e, se der para atribuir, pelo degrau que escreveu o arquivo que voltou. Separar a fase do projeto do efeito do kit. Se não der para separar, dizer isso |

## 3. Método

- **Script lê, modelo não.** Um script extrai de cada transcript de subagente o agente, a sessão, a data e o primeiro prompt, e grava um arquivo agregado fora do kit e dos projetos. O modelo lê o agregado e a amostra, nunca o transcript cru, que é a regra da skill `consumo`.
- **Classificação:** o `levantamento` classifica a amostra (P3, P5) pelo critério escrito, e a sessão principal confere 10% dela. Se a conferência discordar em mais de uma classificação a cada dez, o critério é reescrito e a amostra é classificada de novo.
- **P1 primeiro.** Se for defeito de trava, a investigação para até a correção.
- **No kit entram só números agregados**, sem nome de projeto e sem trecho de prompt.

## 4. Saída

Um diagnóstico com a resposta de cada pergunta, com número e fonte, e as causas. A partir dele, até três mudanças propostas, por exemplo no `roteamento.md`, na `trava-pleno`, no validador do grafo ou na tabela de degraus. Cada uma traz o indicador que mostra se funcionou, como a proporção `pleno`/`mecanico` por sessão na janela de 30 dias seguinte. A decisão é do dono, e a execução vai para um plano próprio.

## 6. Diagnóstico (01 e 02/12/2026)

Fonte de todos os números: um script de extração sobre os transcripts do Claude Code dos três
projetos, na janela de 30 dias (01/11 a 01/12/2026), que grava fora do prumo e dos projetos o agregado
e a amostra. Chamada é a do medidor (id de resposta com contexto acima de zero). Tarefa delegada é um
transcript de subagente. A origem de cada chamada sai do `meta.json` do transcript (`toolUseId` e
`spawnDepth`), sem ler conteúdo. Os números do plano (seção 1) se reproduzem exatamente: A tem
2018 chamadas do `pleno` e 91 do `mecanico`, B tem 1693 e 508, e C tem 490 do `general-purpose`.

| # | Resposta | Número e fonte |
|---|---|---|
| P1 | **Não é defeito de trava.** As chamadas ao `general-purpose` são anteriores à instalação do prumo no projeto C | 28 execuções (490 chamadas), de 24/11 21:59Z a 25/11 16:25Z, todas pedidas pela sessão principal. O `settings.json` com a negação foi gravado às 18:14Z de 25/11 (a data do arquivo no backup da atualização, porque o arquivo não vai ao git do projeto), e a primeira chamada a um degrau do kit saiu às 19:27Z. Depois da instalação, nenhum embutido negado (`general-purpose`, `Explore`, `Plan`, `claude`) rodou em A, B ou C. A `trava-pleno` também segura: as 5 chamadas `Agent(pleno)` sem `Decidir:` válido em B rodaram no `mecanico` |
| P2 | **Em A, hábito e sessão; em B, sessões de um degrau só.** Por tarefa, B é equilibrado | A: a fração do `pleno` por sessão tem mediana 1,00 (p25 0,68), em 10 sessões. Uma delas soma 1570 das 2018 chamadas, mas sem ela o `pleno` ainda leva 85% (448 contra 76). B: mediana 0,70, com p25 0 e p75 1, em 28 sessões: 11 só com `pleno` e 9 só com `mecanico`. Sem a maior sessão (650 contra 0), o `pleno` fica com 67%. Por tarefa delegada, B tem 60 do `pleno` e 58 do `mecanico`, e A tem 35 e 11. A tarefa do `pleno` é que é longa: 58 chamadas por tarefa em A e 28 em B, contra 8 e 9 do `mecanico` |
| P3 | **A decisão é real.** O `pleno` não recebe tarefa já desenhada | Na amostra de 30 prompts por projeto, classificada pelo critério escrito antes, 59 de 60 têm decisão real e 1 é ritual: o prompt já fixava a abordagem e sobrava um valor. A linha `Decidir:` é válida em 35 de 35 tarefas de A e em 59 de 60 de B (a que falta é um prompt em blocos, que o extrator não leu como texto). Cinco casos são de fronteira; mesmo que os cinco fossem ritual, seriam 54 de 60 |
| P4 | **Tudo vem da sessão principal; do grafo, pouco em A e metade em B** | Todas as tarefas do `pleno` têm `spawnDepth` 1: a sessão principal chamou, e nenhum subagente subiu. As que citam tarefa do grafo (`T-NNN`, `spec/features/` ou "grafo"): A, 2 de 35 tarefas (3% das chamadas); B, 25 de 60 (50% das chamadas). Em A, a janela foi dominada por uma série de vídeos tutoriais conduzida por planos em `docs/plans/`, fora do grafo |
| P5 | **Quase nada de outro degrau na amostra; mas o `pleno` lê e escreve pelo `Bash`** | Na amostra, 1 de 60 era trabalho do `mecanico`, e nenhuma era só leitura nem roteiro de tela. Nas ferramentas: o `pleno` usou o `Bash` 1843 vezes em A e 1597 em B, contra 34 e 57 de `Edit` e `Write`, que ele tem. As cabeças mais comuns são `sed`, `grep` e `cat`, ou seja, leitura, e 14% (A) e 25% (B) dos comandos escrevem arquivo (`sed -i`, heredoc, redireção). O `pleno` nunca desceu ao `mecanico` em nenhum dos dois projetos |
| P6 | **O retrabalho de B subiu também no código, mas não se separa a fase do projeto do efeito do prumo** | Pela régua do medidor: 24,4% (42/172) de 01 a 31/10 e 36,4% (32/88) desde 01/11, z = 2,0. Só em arquivo de código, sem `spec/`, `docs/`, `.claude/` e `.md`: 24,0% para 35,2%, z = 1,9. Logo, não é artefato do grafo, que muda `spec/features/` a cada tarefa. Pelo executor da tarefa citada no commit (64% das entregas `feat` e `refactor` citam uma, 34 de 53), voltaram em 14 dias: `mecanico` 8 de 23 (35%), sem tarefa 7 de 19 (37%), misto 5 de 9, `pleno` 2 de 2. O degrau barato não está acima da média. A janela tem metade dos commits e uma reestruturação de domínio (o que volta concentra em modelos e serviços), e a escrita pelo `Bash` impede atribuir pelo arquivo escrito. Não dá para separar, e o número fica como sinal a acompanhar |

**Causas.** O `pleno` leva quase todo o gasto com subagente por dois motivos que não são erro de
roteamento:

1. O trabalho da janela foi de decisão. As séries de vídeos, os planos com escolha de desenho, o
   parecer de consumo, as peças do prumo e o porte de feature para o grafo pedem julgamento, e a
   amostra confirma (59 de 60).
2. A medida em chamadas mistura quantas tarefas cada degrau recebe com o tamanho delas. A tarefa do
   `pleno` tem de 3 a 7 vezes mais chamadas que a do `mecanico`, e cada chamada custa de 11 a 14
   vezes mais (seção 1). Em B, o `mecanico` recebe metade das tarefas e mesmo assim o `pleno` leva
   94% do gasto.

Para a vitrine ([plano 3](011226-3-vitrine-e-tabela-dos-runtimes.md)), o escalonamento é verdade
como direção: a decisão sobe com nome, a trava desvia o que não a nomeia, e o barato recebe o que
está desenhado. O gasto continua no degrau médio porque o trabalho caro é o de decidir.

**Desvios do método.** A amostra foi classificada na sessão principal, sem o `levantamento`, porque
esta sessão não lança subagente sem pedido. Com isso, a conferência de 10% por um segundo
classificador não aconteceu. A conclusão resiste ao pior caso dos casos de fronteira (acima). O sinal
"sem `Edit` nem `Write`" foi descartado como medida de leitura pura, porque o `pleno` escreve pelo
`Bash`. Nada de projeto entrou no prumo: o agregado e a amostra ficaram fora dele.

## 7. Mudanças propostas (decisão do dono)

Nenhuma mexe no degrau: a amostra não sustenta mandar trabalho do `pleno` para o `mecanico`. As três
tornam a medida capaz de dizer o que este plano teve de levantar à mão, e uma fecha uma porta de
escrita sem guarda.

| # | Mudança | Evidência | Indicador | Risco |
|---|---|---|---|---|
| M1 | **O retrabalho aberto por executor, no medidor.** O bloco QUALIDADE ganha a linha `RETRABALHO por executor`: o `T-NNN` do commit, cruzado com o `executor:` da tarefa em `spec/features/`. A linha traz também a fração de entregas que citam tarefa. A convenção de commit de tarefa passa a pedir o `T-NNN` | P6: a única forma de saber se o degrau barato piora a qualidade foi cruzar à mão. Só 64% das entregas de B citam a tarefa | A fração de entregas com tarefa citada, de 64% para mais de 80% nos 30 dias seguintes, e a linha presente no parecer seguinte | Baixo: é medida. A convenção pede uma palavra a mais por commit |
| M2 | **Subagente edita com `Edit` e `Write`, não pelo `Bash`.** Um hook `PreToolUse` do `Bash`, só dentro de subagente, reconhece os padrões medidos de escrita em arquivo do projeto (`sed -i`, heredoc com redireção, `tee`, `perl -pi`) e recusa, mandando usar `Edit` ou `Write`. Fora do projeto, como o scratchpad, passa. O protocolo é o do `safety-net` | P5: 14% e 25% dos comandos `Bash` do `pleno` escrevem arquivo, sem a conferência de trecho exato do `Edit` e sem deixar o registro de quem escreveu o quê, que fez falta no P6 | A fração de comandos `Bash` de subagente que escrevem arquivo, abaixo de 5%, e o retrabalho por executor (M1) sem piora | Médio: cada recusa custa um turno do subagente, e padrão largo demais pega escrita legítima. Por isso a lista nasce só com os padrões medidos, e a mutação prova cada um |
| M3 | **A skill `consumo` lê o roteamento por tarefa e por amostra.** Na seção 3, a fatia do `pleno` no gasto, sozinha, deixa de ser sinal de roteamento errado: antes de propor mudança de degrau, o parecer confere as tarefas e as chamadas por tarefa em `CONTEXTO por agente` e uma amostra de prompts do `pleno`, pelo critério deste plano | P2 e P3: a manchete "97% do gasto ao `pleno`" sugeria roteamento errado, e por tarefa B é 60 contra 58, com 59 de 60 decisões reais | O parecer seguinte que tratar de roteamento cita a fração por tarefa e a amostra; nenhuma proposta de degrau sai só da fatia de chamadas | Nenhum para a qualidade: são três linhas de texto numa skill que só carrega quando roda |

Decisão do dono: quais das três seguem. As aprovadas vão para um plano próprio, com fixture,
mutação e a simulação de atualização, como no [plano 4](011226-4-medicao-honesta.md).

## 5. Fora deste plano

- Voltar a falar de economia na vitrine ([plano 3](011226-3-vitrine-e-tabela-dos-runtimes.md), seção 5).
- Corrigir projeto à mão: toda mudança vem pelo kit e chega pela atualização.
