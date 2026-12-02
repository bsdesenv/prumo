# O escalonamento na prática: por que o médio leva quase todo o trabalho delegado

> 01/12/2026 · kit `prumo` · status: proposto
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

## 5. Fora deste plano

- Voltar a falar de economia na vitrine ([plano 3](011226-3-vitrine-e-tabela-dos-runtimes.md), seção 5).
- Corrigir projeto à mão: toda mudança vem pelo kit e chega pela atualização.
