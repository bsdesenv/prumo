# Erros de montagem: o catálogo das classes já vistas

Erro de montagem é o erro ou conflito na montagem de um plano, de uma frente, de um grafo ou de uma tarefa. Ele se sinaliza e se corrige na origem: nunca se contorna nem se aceita como está. O executor que o achar devolve, depois de `RESTA`, a linha `MONTAGEM: <o que> · <arquivo:linha> · <plano e tarefa envolvidos>`; a regra inteira está na seção "Erro de montagem" da skill de spec (`pecas/spec/SKILL.md`). Este catálogo é do kit e não vai aos projetos: a decisão de levá-lo é do dono. A regra do laço é literal: todo `MONTAGEM:` achado na execução vira, antes de o plano seguir, uma entrada deste catálogo com checagem no validador e teste de regressão, ou fica como pendência explícita ao dono, nunca como "já sei, contornei".

### escreve-sem-depois
- O que é: o `escreve` de uma tarefa colide com o `escreve` de outra tarefa de dois planos aprovados, e nenhum `depois:` formal no bloco `plano` ordena os dois.
- Checagem: `proposto-conflito-reprova`
- Caso: `proposto-conflito-reprova` em `pecas/scripts/verificar.test.sh`, com o modelo em `pecas/scripts/fixtures/abertos/modelo.md`
- Exemplo: T-910 do 051226-2 contra o plano 051226-7.

### depois-so-na-prosa
- O que é: a ordem entre dois planos está só em prosa no cabeçalho (`> ... depois: <plano>`), sem o campo `depois:` no bloco `plano`, e por isso o validador não a conta.
- Checagem: `depois-no-cabecalho-nao-conta`
- Caso: `depois-no-cabecalho-nao-conta` em `pecas/scripts/verificar.test.sh`
- Exemplo: plano 051226-7; e, ainda propostos, os planos 051226-4 e 051226-6.

### ciclo-de-depois
- O que é: os campos `depois:` de dois ou mais planos formam um ciclo, e nenhum deles pode vir antes do outro.
- Checagem: `depois-ciclo-reprova`
- Caso: `depois-ciclo-reprova` em `pecas/scripts/verificar.test.sh`
- Exemplo: não houve plano real com ciclo; o exemplo é a fixture do caso, dois planos `a` e `b` que dependem um do outro (`a depois: b` e `b depois: a`).

### verifica-impossivel-no-kit
- O que é: a cláusula `verifica` de uma tarefa não tem como passar no kit. É o caso do script-modelo de projeto com placeholders (`verificar-template.sh`, `verificar-documentacao.sh`) e do runner que não imprime linhas `ok` contáveis.
- Checagem: sem checagem: pendência ao dono
- Caso: nenhum: pendência ao dono
- Exemplo: Emenda 5 do 051226-2.

### contrato-diverge-do-ac
- O que é: um item de `## Contratos` do plano diverge do AC que deveria espelhar, e a tarefa executaria o contrato, não o AC.
- Checagem: sem checagem: pendência ao dono
- Caso: nenhum: pendência ao dono
- Exemplo: item 4 de `## Contratos` contra o AC-912 (`comunicados` sem frente gravada), e o `decidir` da T-913, que reabria o commit que o CI lê; corrigido em 3cca3aa nos itens 4 e 11 e no AC-942 (comunicado C-061226-1903-051226-2-frentes-sem-brecha.1).

### escreve-sem-o-teste
- O que é: o `escreve` de uma tarefa não inclui o teste que a mudança dela quebra, ou o teste que ela mesma vira.
- Checagem: sem checagem: pendência ao dono
- Caso: nenhum: pendência ao dono
- Exemplo: a T-902 mexeu em `tests/agentes.test.py` (da T-908) e em `tests/atualizar.test.py` (da T-927); o caso provisório da T-922 foi virado pela T-923.

### aposentadoria-faltando
- O que é: um arquivo já entregue aos projetos é renomeado sem rota de aposentadoria, e o projeto fica com a cópia velha.
- Checagem: sem checagem: pendência ao dono
- Caso: nenhum: pendência ao dono
- Exemplo: a fixture da T-907 que derrubou `tests/atualizar.test.py`; corrigido pela T-927, que aposenta pelo `maquina.json`, mas nada exige a declaração no renome seguinte.

### linha-citada-defasada
- O que é: o plano cita `arquivo:linha` de um arquivo vivo e a linha já não é a que o plano diz, porque o arquivo mudou depois. O validador não resolve linha: a saída é citar o texto, não o número.
- Checagem: sem checagem: pendência ao dono
- Caso: nenhum: pendência ao dono
- Exemplo: o plano citava `pecas/spec/SKILL.md:128`, `:130`, `:144-152`, `:148` e `:149`, que viraram outras linhas; e o `contexto` da T-928 citava o item 13 da peça `etapa`, que era o 17 (corrigido em c44d19c, comunicado C-061226-2303-051226-2-frentes-sem-brecha.2).

### dependencia-artificial
- O que é: uma tarefa declara dependência só porque a regra de entrada das frentes aceita apenas a frente 0 como dependência de outra frente, e não porque precisa do que a outra escreve.
- Checagem: sem checagem: pendência ao dono
- Caso: nenhum: pendência ao dono
- Exemplo: T-928 do 051226-2, que depende da T-906 (o motivo está em `motivo_depende` da T-928).
