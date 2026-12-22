# Erros de montagem: o catálogo das classes já vistas

Erro de montagem é o erro ou conflito na montagem de um plano, de uma frente, de um grafo ou de uma tarefa. Ele se sinaliza e se corrige na origem: nunca se contorna nem se aceita como está. O executor que o achar devolve, depois de `RESTA`, a linha `MONTAGEM: <o que> · <arquivo:linha> · <plano e tarefa envolvidos>`; a regra inteira está na seção "Erro de montagem" da skill de spec (`pecas/spec/SKILL.md`). O catálogo vai aos projetos (`spec/_fontes/erros-de-montagem.md`), e classe nova nasce só no kit: o projeto leva o caso `nova` pelo bloco `para o kit:` do `verificar-plano.sh --montagem`, e o dono decide se ele vira classe. A regra do laço é literal: todo `MONTAGEM:` achado na execução vira, antes de o plano seguir, uma entrada deste catálogo com checagem (caso no validador, teste da suíte ou `juiz`, quando a classe é de sentido), ou fica como pendência explícita ao dono, nunca como "já sei, contornei".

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
- Checagem: `verifica-impossivel-no-kit`
- Caso: `verifica-impossivel-no-kit` em `pecas/scripts/verificar.test.sh`
- Exemplo: Emenda 5 do 051226-2.

### contrato-diverge-do-ac
- O que é: um item de `## Contratos` do plano diverge do AC que deveria espelhar, e a tarefa executaria o contrato, não o AC.
- Checagem: juiz
- Caso: o corpo do juiz (`manutencao/agentes/juiz.md`)
- Exemplo: item 4 de `## Contratos` contra o AC-912 (`comunicados` sem frente gravada), e o `decidir` da T-913, que reabria o commit que o CI lê; corrigido em 3cca3aa nos itens 4 e 11 e no AC-942 (comunicado C-061226-1903-051226-2-frentes-sem-brecha.1).

### escreve-sem-o-teste
- O que é: o `escreve` de uma tarefa não inclui o teste que a mudança dela quebra, ou o teste que ela mesma vira. Aposentada na 1.7.0: o `escreve` é previsão, e quem executa muda o teste que o AC pediu. A classe fica no catálogo porque comunicados antigos a citam, e o histórico não reprova.
- Checagem: `montagem-classe-do-catalogo-passa`
- Caso: `montagem-classe-do-catalogo-passa` em `pecas/scripts/verificar.test.sh`
- Exemplo: a T-902 mexeu em `tests/agentes.test.py` (da T-908) e em `tests/atualizar.test.py` (da T-927); o caso provisório da T-922 foi virado pela T-923.

### uso-entre-frentes
- O que é: o arquivo do `escreve` de uma frente importa o arquivo que outra frente escreve, e as duas mudam no mesmo tempo. A saída é levar o que as duas usam para a frente 0, ou juntar as tarefas na mesma frente.
- Limite: a checagem lê a linha de import, sem o comentário: o caminho entre aspas, o nome do módulo e o `from ..x` do Python. O caminho que não é relativo parte de uma pasta que contém os dois arquivos; o atalho (`@/`, `~/`) parte do `src` de quem importa; e o teste fora do `src` usa o `src` ao lado. O resto passa calado, e quem monta o plano confere à mão: o `/` para a raiz, o namespace que troca o nome da pasta (o `App\` do PHP em `src/`), o `src/main` visto do `src/test`, Go, Rust, `import pacote` da raiz, `use X\{A, B}`, o nome ou o caminho na linha de baixo (`from pacote import (`), o caminho montado com variável e a pasta no `escreve`.
- Checagem: `uso-entre-frentes`
- Caso: `uso-entre-frentes` em `pecas/scripts/verificar.test.sh`
- Exemplo: `src/relatorio/relatorio.ts` da frente 2 importa `src/pedidos/criar.ts` da frente 1.

### aposentadoria-faltando
- O que é: um arquivo já entregue aos projetos é renomeado sem rota de aposentadoria, e o projeto fica com a cópia velha.
- Checagem: `aposentadoria-faltando-reprova`
- Caso: `aposentadoria-faltando-reprova` em `tests/aposentadoria.test.py`
- Exemplo: a fixture da T-907 que derrubou `tests/atualizar.test.py`; corrigido pela T-927, que aposenta pelo `maquina.json`, mas nada exige a declaração no renome seguinte.

### linha-citada-defasada
- O que é: o plano cita `arquivo:linha` de um arquivo vivo e a linha já não é a que o plano diz, porque o arquivo mudou depois. O validador não resolve linha: a saída é citar o texto, não o número.
- Checagem: `linha-citada-defasada` (aviso)
- Caso: `linha-citada-defasada` em `pecas/scripts/verificar.test.sh`
- Exemplo: o plano citava `pecas/spec/SKILL.md:128`, `:130`, `:144-152`, `:148` e `:149`, que viraram outras linhas; e o `contexto` da T-928 citava o item 13 da peça `etapa`, que era o 17 (corrigido em c44d19c, comunicado C-061226-2303-051226-2-frentes-sem-brecha.2).

### dependencia-artificial
- O que é: uma tarefa declara dependência só porque a regra de entrada das frentes aceita apenas a frente 0 como dependência de outra frente, e não porque precisa do que a outra escreve.
- Checagem: juiz
- Caso: o corpo do juiz (`manutencao/agentes/juiz.md`)
- Exemplo: T-928 do 051226-2, que depende da T-906 (o motivo está em `motivo_depende` da T-928).

### verificacao-casa-consigo
- O que é: a verificação procura no próprio plano um trecho que a linha dela mesma contém, e passa sempre.
- Checagem: `verificacao-casa-consigo-curinga` e `verificacao-casa-consigo-cat`, somados aos da D17 do 051226-7 ("lê o próprio plano")
- Caso: `pecas/scripts/verificar.test.sh`
- Exemplo: a verificação 5 do AC-1100 do 051226-4 (`grep -q` sem âncora), ancorada em 9f77af9.

### peca-contradiz-ac
- O que é: o texto que uma tarefa grava numa peça diz o contrário de um AC entregue, do mesmo plano ou de outro.
- Checagem: juiz
- Caso: o corpo do juiz (`manutencao/agentes/juiz.md`)
- Exemplo: o item "Sessão pesada" da `pecas/spec/SKILL.md` ("não há peça `condutor`" no OpenCode) contra o AC-911 do 051226-2; corrigido pela T-1607 do 071226-cada-sinal-ensina-o-plano.
