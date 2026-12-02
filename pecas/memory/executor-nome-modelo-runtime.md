---
name: executor-nome-modelo-runtime
description: "Na linha final de executor do plano, nomear o subagente real do runtime que vai rodar, e conferir que ele existe em disco"
metadata: 
  node_type: memory
  type: feedback
---

Ao emitir a linha final de executor de um plano, nomear o **subagente que existe no runtime** onde o plano vai de fato rodar, não um modelo solto e não o vocabulário do outro runtime. A tabela de decisão de `spec/roteamento.md` traz uma coluna por runtime, lado a lado, mais a tabela que diz onde cada nome é declarado.

Saída correta: `Executor: subagente <nome>`, ou `Executor: principal, motivo: <o que torna a tarefa cara>`.

A linha `Executor:` decide o **tier pelo critério de custo** do roteamento, não só nomeia o agente: executa o **tier mais barato** compatível com a complexidade. Escalar para tier mais caro vem com justificativa na própria linha (`motivo:`), nunca como padrão.

**Why:** dois erros, e o segundo é o caro. O primeiro é o vocabulário de um runtime vazar para o plano do outro, e o usuário ler o nome de um agente que não existe onde ele vai executar. O segundo é a tabela nomear um tier barato sem que exista agente para recebê-lo: aí toda tarefa daquele tier roda no modelo principal, com a pré-leitura inteira carregada, sem erro nenhum e sem ninguém perceber.

**How to apply:** aplicar o critério de custo do roteamento (tier mais barato compatível com a complexidade), traduzir para o nome do subagente do runtime, e **conferir que o arquivo dele existe** em `.claude/agents/` ou `.opencode/agents/` antes de escrever a linha. Escalar de tier só com justificativa na linha. Ver [[spec-e-a-fonte-de-verdade]] e [[planos-em-docs-plans]].
