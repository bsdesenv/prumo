<p>
<a href="telas/plano-251216-frete-por-regiao.md"><img src="img/cabecalho.fb8cfa69.svg" width="716" alt="Loja da Vila. Duas frentes em andamento. Ana está em “Rota que devolve o frete do carrinho”, e Beto está em “Listar as opções de frete com o prazo”. Quatro coisas esperam resposta."></a>
</p>

<p>
<a href="README.md"><img src="img/menu-agora-atual.597890e6.svg" width="64" alt="Agora (tela atual)"></a>
<a href="telas/planos.md"><img src="img/menu-planos.3246a32a.svg" width="68" alt="Planos"></a>
<a href="telas/frentes.md"><img src="img/menu-frentes.ab37f2aa.svg" width="74" alt="Frentes"></a>
<a href="telas/mensagens.md"><img src="img/menu-mensagens.79a7c029.svg" width="96" alt="Mensagens"></a>
<a href="telas/linha-do-tempo.md"><img src="img/menu-linha-do-tempo.5ec45d60.svg" width="122" alt="Linha do tempo"></a>
<a href="telas/produto.md"><img src="img/menu-produto.38326f41.svg" width="77" alt="Produto"></a>
<a href="telas/ambiente.md"><img src="img/menu-ambiente.47dcbc3f.svg" width="86" alt="Ambiente"></a>
</p>

<p>
<a href="telas/planos.md"><img src="img/num-planos.defb2194.svg" width="176" alt="planos: 6. 1 em execução"></a>
<a href="telas/plano-251216-frete-por-regiao.md"><img src="img/num-tarefas.ef22c1f0.svg" width="176" alt="tarefas prontas: 4/11. no plano atual"></a>
<a href="telas/frentes.md"><img src="img/num-frentes.30103ea3.svg" width="176" alt="frentes: 2. 2 andando agora"></a>
<a href="README.md#quem-espera-por-quem"><img src="img/num-espera.3dd45853.svg" width="176" alt="esperam resposta: 4. veja abaixo"></a>
</p>

## Quem espera por quem

<p>
<a href="telas/mensagens.md"><img src="img/precisa-1.29082874.svg" width="356" alt="responder: Beto espera uma resposta sobre cidade sem entrega. Espera por Ana. É a M-2, e a tela do aviso depende dela. Diga ao assistente: responda a mensagem M-2 do Beto"></a>
<a href="telas/plano-251218-cupom-primeira-compra.md"><img src="img/precisa-2.ef6cd0a5.svg" width="356" alt="aprovar um plano: Cupom de desconto na primeira compra. Espera por quem aprova. São 4 tarefas, e nada começa sem o sim. Diga ao assistente: quero ver e aprovar o plano do cupom"></a>
<a href="telas/plano-251216-frete-por-regiao.md"><img src="img/precisa-3.4148d9d6.svg" width="356" alt="tarefa parada: Importar os preços da transportadora. Espera por Ana. A T-103 parou: a planilha veio sem a coluna de peso máximo. Diga ao assistente: a planilha nova chegou, retome a T-103"></a>
<a href="telas/produto.md#perguntas-em-aberto"><img src="img/precisa-4.d5fcca04.svg" width="356" alt="responder: O Norte também tem frete grátis acima de R$ 250?. Espera por quem aprova. A Q-1 muda a regra do frete grátis, da T-105. Diga ao assistente: quero responder a Q-1"></a>
</p>

<details>
<summary>As frases para copiar e dizer ao assistente</summary>

**Beto espera uma resposta sobre cidade sem entrega** Espera por Ana. É a M-2, e a tela do aviso depende dela.

```text
responda a mensagem M-2 do Beto
```

**Cupom de desconto na primeira compra** Espera por quem aprova. São 4 tarefas, e nada começa sem o sim.

```text
quero ver e aprovar o plano do cupom
```

**Importar os preços da transportadora** Espera por Ana. A T-103 parou: a planilha veio sem a coluna de peso máximo.

```text
a planilha nova chegou, retome a T-103
```

**O Norte também tem frete grátis acima de R<span>&#36;</span> 250?** Espera por quem aprova. A Q-1 muda a regra do frete grátis, da T-105.

```text
quero responder a Q-1
```

</details>

## As frentes agora

<p>
<a href="telas/frentes.md"><img src="img/frente-1.2c5f4b7c.svg" width="356" alt="Ana, frente 1: 2 de 6 tarefas prontas; agora em T-104, Rota que devolve o frete do carrinho."></a>
<a href="telas/frentes.md"><img src="img/frente-2.c44d5d3c.svg" width="356" alt="Beto, frente 2: 2 de 5 tarefas prontas; agora em T-203, Listar as opções de frete com o prazo."></a>
</p>

<details>
<summary>As tarefas das frentes em tabela</summary>

| Tarefa | O que é | Estado | Quem | Critérios | Como se confere |
|---|---|---|---|---|---|
| <code>T-101</code> | <strong>Criar a tabela de faixas de CEP</strong><br>27 faixas gravadas, nenhuma sobreposta. | feita | Ana |   | <code>pytest testes/frete/test&#95;faixas.py</code> |
| <code>T-102</code> | <strong>Calcular o frete pela faixa de CEP e pelo peso</strong><br>14 casos passam, com o arredondamento em centavos. | feita | Ana | <code>AC-102</code> | <code>pytest testes/frete/test&#95;calculo.py</code> |
| <code>T-103</code> | <strong>Importar os preços da transportadora</strong><br>A planilha da transportadora veio sem a coluna de peso máximo. | ! parada | Ana |   | <code>pytest testes/frete/test&#95;importar.py</code> |
| <code>T-104</code> | <strong>Rota que devolve o frete do carrinho</strong><br>A rota devolve até três opções, com valor em centavos e prazo em dias úteis. | agora | Ana | <code>AC-103</code> | <code>pytest testes/api/test&#95;frete.py</code> |
| <code>T-105</code> | <strong>Frete grátis acima de R<span>&#36;</span> 250</strong><br>Um carrinho de R<span>&#36;</span> 260 para o Sudeste mostra frete R<span>&#36;</span> 0,00. | pendente | Ana | <code>AC-104</code> <code>AC-105</code> | <code>pytest testes/frete/test&#95;gratis.py</code> |
| <code>T-106</code> | <strong>Guardar o frete escolhido no pedido</strong><br>O pedido salvo mostra a opção, o valor e o prazo combinados. | pendente | Ana | <code>AC-107</code> | <code>pytest testes/pedidos</code> |
| <code>T-201</code> | <strong>Campo de CEP no carrinho</strong><br>Campo com máscara e aviso de CEP incompleto. | feita | Beto |   | <code>npm test -- cep</code> |
| <code>T-202</code> | <strong>Buscar o CEP e mostrar a cidade</strong><br>Mostra cidade e estado; CEP que não existe avisa na tela. | feita | Beto | <code>AC-101</code> | <code>npm test -- endereco</code> |
| <code>T-203</code> | <strong>Listar as opções de frete com o prazo</strong><br>As opções aparecem da mais barata para a mais cara, cada uma com o prazo. | agora | Beto | <code>AC-103</code> | <code>npm test -- opcoes</code> |
| <code>T-204</code> | <strong>Somar o frete no total do pedido</strong><br>Trocar a opção muda o total na hora. | pendente | Beto | <code>AC-106</code> | <code>npm test -- resumo</code> |
| <code>T-205</code> | <strong>Conferir o carrinho no celular</strong><br>A tela de 360 px mostra CEP, opções e total sem cortar. | pendente | Beto |   | <code>npm test -- celular</code> |

</details>

## O plano em execução

**Frete por região no carrinho.** Colunas são etapas; a linha vai da tarefa à que depende dela. [Abrir o plano](telas/plano-251216-frete-por-regiao.md)

<p>
<a href="telas/plano-251216-frete-por-regiao.md"><img src="img/grafo.daec181e.svg" width="716" alt="Grafo de Frete por região no carrinho: 11 tarefas em 5 etapas; 4 feitas, 2 andando, 1 parada, 4 pendentes."></a>
</p>

<details>
<summary>No celular: o grafo em pé</summary>

<p>
<a href="telas/plano-251216-frete-por-regiao.md"><img src="img/grafo-estreito.476a74a5.svg" width="356" alt="Grafo de Frete por região no carrinho: 11 tarefas em 5 etapas; 4 feitas, 2 andando, 1 parada, 4 pendentes."></a>
</p>

</details>

## Últimos 7 dias

<p>
<a href="telas/linha-do-tempo.md"><img src="img/tempo-semana.847e90cc.svg" width="716" alt="Linha do tempo de 16 dez a 18 dez: 7 tarefas, 6 commits e 7 falas entre frentes, em 2 frentes."></a>
</p>

<details>
<summary>No celular: os últimos dias</summary>

<p>
<a href="telas/linha-do-tempo.md"><img src="img/tempo-semana-estreito.5e9304c4.svg" width="356" alt="Linha do tempo de 17 dez a 18 dez: 4 tarefas, 2 commits e 3 falas entre frentes, em 2 frentes."></a>
</p>

</details>

<sub>Barra é tarefa (cheia: feita; amarela: andando; contorno vermelho: parada), círculo é commit, seta é mensagem.</sub>

<details>
<summary>Os últimos acontecimentos em tabela</summary>

| Quando | Quem | O que aconteceu |
|---|---|---|
| 18 dez, 15:02 | Ana | A conferência da etapa 2 passou, sem achados. |
| 18 dez, 14:20 | Ana | feat(api): rota de frete, ainda sem os prazos |
| 18 dez, 11:40 | Beto | Perguntou a Ana o que a rota devolve sem entrega (M-2). |
| 18 dez, 11:05 | Beto | Abriu a pergunta Q-2, sobre retirada na loja. |
| 18 dez, 10:30 | Beto | Começou T-203, a lista de opções. |
| 18 dez, 09:15 | Ana | Começou T-104, a rota do frete. |
| 18 dez, 08:50 | Ana | Propôs o plano do cupom da primeira compra. |
| 17 dez, 17:00 | Beto | Respondeu M-3: exemplo atualizado. |
| 17 dez, 16:20 | Ana | Abriu a pergunta Q-1, sobre frete grátis no Norte. |
| 17 dez, 16:10 | Beto | Terminou T-202. O critério AC-101 está provado. |
| 17 dez, 16:00 | Beto | feat(carrinho): cidade e estado pelo CEP |
| 17 dez, 15:40 | Beto | A conferência de um juiz achou um aviso que faltava em CEP inexistente. |

</details>

## Últimas mensagens

<p>
<a href="telas/mensagens.md"><img src="img/mensagem.65c8f17a.svg" width="356" alt="Mensagem M-2 de Beto para Ana, sem resposta: Cidade sem entrega devolve erro ou lista vazia? Preciso saber para escrever o aviso na tela."></a>
<a href="telas/mensagens.md"><img src="img/mensagem.23c2b94a.svg" width="356" alt="Mensagem M-3 de Ana para Beto, respondida: Mudei o nome do campo de prazo para dias_uteis. Atualize o exemplo da tela."></a>
<a href="telas/mensagens.md"><img src="img/mensagem.f6e1af45.svg" width="356" alt="Mensagem M-4 de Beto para Ana, fechada: O campo de CEP está no ar no ambiente de teste, se quiser olhar."></a>
<a href="telas/mensagens.md"><img src="img/mensagem.40c7c0e6.svg" width="356" alt="Mensagem M-1 de Ana para Beto, fechada: A rota vai devolver valor em centavos e prazo em dias úteis. Serve para a tela?"></a>
</p>

<details>
<summary>As mensagens em tabela</summary>

| Nº | De | Para | Mensagem | Quando | Estado |
|---|---|---|---|---|---|
| <code>M-2</code> | Beto | Ana | Cidade sem entrega devolve erro ou lista vazia? Preciso saber para escrever o aviso na tela. | 18 dez, 11:40 | sem resposta |
| <code>M-3</code> | Ana | Beto | Mudei o nome do campo de prazo para dias&#95;uteis. Atualize o exemplo da tela. | 17 dez, 14:05 | respondida |
| ↳ | Beto | Ana | Atualizado. O teste das opções já usa o nome novo. | 17 dez, 17:00 | resposta |
| <code>M-4</code> | Beto | Ana | O campo de CEP está no ar no ambiente de teste, se quiser olhar. | 16 dez, 15:10 | fechada |
| ↳ | Ana | Beto | Olhei no celular. Ficou bom. | 16 dez, 16:30 | resposta |
| <code>M-1</code> | Ana | Beto | A rota vai devolver valor em centavos e prazo em dias úteis. Serve para a tela? | 16 dez, 11:20 | fechada |
| ↳ | Beto | Ana | Serve. Escrevo o valor em reais na tela. | 16 dez, 14:50 | resposta |

</details>

## Últimos commits

| Commit | Quem | Mensagem | Quando |
|---|---|---|---|
| 19fd0c6 | Ana | feat(api): rota de frete, ainda sem os prazos | 18 dez, 14:20 |
| e3a7710 | Beto | feat(carrinho): cidade e estado pelo CEP | 17 dez, 16:00 |
| 7d02b4a | Ana | test(frete): arredondamento em centavos | 16 dez, 17:30 |
| c51f9e8 | Ana | feat(frete): cálculo por faixa e peso | 16 dez, 16:05 |
| a09c3d2 | Beto | feat(carrinho): campo de CEP com máscara | 16 dez, 14:35 |
| 4be1a07 | Ana | feat(frete): tabela de faixas de CEP | 16 dez, 10:50 |

---

<sub>Gerado pelo prumo a partir dos arquivos do projeto, com o que havia até 18 dez, 15:02. Não edite à mão: a próxima geração sobrescreve.</sub>
