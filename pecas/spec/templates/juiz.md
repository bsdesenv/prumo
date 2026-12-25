# Juiz — prompts do painel, do cruzado e a triagem

> Modelo dos prompts do juiz da skill `spec`. Lido pela sessão só quando o painel roda, nunca antes. Preencher só o que
> está entre `<...>` e enviar ao agente `juiz-forte` ou `juiz-medio` (quem, abaixo). O corpo do juiz já diz como julgar:
> isenção, ceticismo, orçamento e formato de retorno estão lá, então o prompt não os repete.

## Quando o painel roda

- **Plano na fila:** só o validador. Na frente da fila, antes da aprovação, 1 juiz de `direção`, sem conferir linha de
  código: até lá o plano da frente muda o código citado. Plano que não esperou na fila não tem juiz de direção; o dono o
  aprova na hora.
- **Plano que vai rodar:** o `painel:` que o validador imprime (`sh spec/_fontes/verificar-plano.sh <plano> | grep painel:`).
  A coerência sobre o plano, antes da primeira etapa; a trava sobre o diff das tarefas de trava, depois da última etapa
  que as tem e antes da seguinte, um juiz sobre o diff de todas elas.
- **Emenda que soma critérios:** o painel das tarefas que ela soma ou muda (o validador diz as tarefas de cada lente).
- **Mecânica e texto:** nenhum juiz.

Acima do painel, só com o motivo no registro; `direção` quando o dono pedir; acima de 3 juízes numa rodada, só com o ok
do dono, dito o custo.

## Quem julga

Autor no degrau médio ou abaixo, `juiz-forte`; autor no forte, `juiz-medio`; sem `model` por disparo. Modelos iguais:
`modelo: igual ao do autor` no registro e o ponto ao dono; a lente continua diferente. Painel em paralelo, na mesma resposta.

## Prompt do painel e do fechamento

Julgue `<o plano em docs/plans/... ou o diff git diff ...>` pela lente `<lente>`. Fonte: `<os trechos que o plano cita, pelo nome ou arquivo:linha>`. Orçamento: `<12, ou 6 no fechamento>` respostas. Retorno: a seção `## Retorno` do corpo do juiz (`.claude/agents/juiz.md`).

## Prompt do cruzado

Reproduza o achado abaixo pela prova dele e marque `CONFIRMADO` ou `REFUTADO`. Você recebe só o achado: não sabe quem o trouxe nem o que a sessão acha dele. Refutar exige a prova da refutação (comando e saída, ou `arquivo:linha`).

Achado: `<id · prova · problema>`. Orçamento: 6 respostas. Retorno no formato do cruzado.

## Triagem e registro

A triagem é da sessão. Ela aceita o achado ou o rebate com prova. O cruzado só entra no achado contestado: rebate que depende de juízo, e não de prova, vai a um juiz novo com o prompt do cruzado; reproduzir a prova (rodar o comando, ler a linha) é checagem mecânica e vai ao `levantamento`.

- **Severidade:** a da tabela "Triagem do que voltar", em "O passo de revisão" da `SKILL.md`. `BLOQUEIA` e `CORRIGE` se corrigem antes de seguir; `NOTA` vira uma linha em `spec/estado.md`, ou, com `devs` 2 ou mais, na `### Frente <n>` da `## Execução` do plano (à parte, no fim da etapa). O errado se rebate com prova; a decisão do dono vira pergunta ao dono.
- **Corrija antes de seguir** vale para o achado no código da tarefa, dentro do escopo dela; achado no plano vai ao dono, com a linha `MONTAGEM: <o que> · <arquivo:linha> · <plano e tarefa envolvidos>` e a correção proposta.
- **LIMITE:** o juiz que volta com `LIMITE:` tem duas saídas, sem terceira: 1 rodada só do que ficou sem conferir, com orçamento de 6, ou o ponto ao dono. O `LIMITE` entra no registro.
- **Fechamento:** é um, e só com `BLOQUEIA`. Se o painel trouxe `BLOQUEIA`, depois das correções roda 1 juiz de fechamento, só sobre a correção e os `BLOQUEIA`, com orçamento de 6; se não fecha, vai ao dono, sem segunda rodada.
- **Registro:** cada rodada grava no plano `## Conferência` (ou `## Conferência da emenda N`): a linha `Painel:` com a saída do validador e, se subiu, `Acima do painel: <lente>, <motivo>`; uma linha por juiz, `<lente> · <modelo> · <n> BLOQUEIA, <n> CORRIGE, <n> NOTA`; as linhas `Aceitos:`, `Rebatidos:` e `Ao dono:`; e, se houve, `Fechamento: <modelo> · fecha|não fecha`.
