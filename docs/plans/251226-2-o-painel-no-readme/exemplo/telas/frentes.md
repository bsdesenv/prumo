<p>
<a href="../README.md"><img src="../img/menu-agora.b6433b86.svg" width="64" alt="Agora"></a>
<a href="planos.md"><img src="../img/menu-planos.3246a32a.svg" width="68" alt="Planos"></a>
<a href="frentes.md"><img src="../img/menu-frentes-atual.c6a0a3ad.svg" width="74" alt="Frentes (tela atual)"></a>
<a href="mensagens.md"><img src="../img/menu-mensagens.79a7c029.svg" width="96" alt="Mensagens"></a>
<a href="linha-do-tempo.md"><img src="../img/menu-linha-do-tempo.5ec45d60.svg" width="122" alt="Linha do tempo"></a>
<a href="produto.md"><img src="../img/menu-produto.38326f41.svg" width="77" alt="Produto"></a>
<a href="ambiente.md"><img src="../img/menu-ambiente.47dcbc3f.svg" width="86" alt="Ambiente"></a>
</p>

# Frentes

Cada frente é um agente com uma pessoa conduzindo.

<p>
<a href="plano-251216-frete-por-regiao.md"><img src="../img/frente-1.2c5f4b7c.svg" width="356" alt="Ana, frente 1: 2 de 6 tarefas prontas; agora em T-104, Rota que devolve o frete do carrinho."></a>
<a href="plano-251216-frete-por-regiao.md"><img src="../img/frente-2.c44d5d3c.svg" width="356" alt="Beto, frente 2: 2 de 5 tarefas prontas; agora em T-203, Listar as opções de frete com o prazo."></a>
</p>

## Frente 1 · Ana

Tudo o que calcula valor e prazo. A tela só consome a rota, pelo formato combinado em D-2.

| Tarefa | O que é | Estado | Quem | Critérios | Como se confere |
|---|---|---|---|---|---|
| <code>T-101</code> | <strong>Criar a tabela de faixas de CEP</strong><br>27 faixas gravadas, nenhuma sobreposta. | feita | Ana |   | <code>pytest testes/frete/test&#95;faixas.py</code> |
| <code>T-102</code> | <strong>Calcular o frete pela faixa de CEP e pelo peso</strong><br>14 casos passam, com o arredondamento em centavos. | feita | Ana | <code>AC-102</code> | <code>pytest testes/frete/test&#95;calculo.py</code> |
| <code>T-103</code> | <strong>Importar os preços da transportadora</strong><br>A planilha da transportadora veio sem a coluna de peso máximo. | ! parada | Ana |   | <code>pytest testes/frete/test&#95;importar.py</code> |
| <code>T-104</code> | <strong>Rota que devolve o frete do carrinho</strong><br>A rota devolve até três opções, com valor em centavos e prazo em dias úteis. | agora | Ana | <code>AC-103</code> | <code>pytest testes/api/test&#95;frete.py</code> |
| <code>T-105</code> | <strong>Frete grátis acima de R<span>&#36;</span> 250</strong><br>Um carrinho de R<span>&#36;</span> 260 para o Sudeste mostra frete R<span>&#36;</span> 0,00. | pendente | Ana | <code>AC-104</code> <code>AC-105</code> | <code>pytest testes/frete/test&#95;gratis.py</code> |
| <code>T-106</code> | <strong>Guardar o frete escolhido no pedido</strong><br>O pedido salvo mostra a opção, o valor e o prazo combinados. | pendente | Ana | <code>AC-107</code> | <code>pytest testes/pedidos</code> |

### Espera da outra frente

- <code>T-106</code> só começa depois de <code>T-204</code>, Somar o frete no total do pedido

<details>
<summary>Arquivos desta frente (10)</summary>

- <code>banco/migracoes/007&#95;faixas&#95;cep.sql</code>
- <code>loja/frete/faixas.py</code>
- <code>loja/frete/calculo.py</code>
- <code>testes/frete/test&#95;calculo.py</code>
- <code>loja/frete/importar.py</code>
- <code>dados/precos&#95;frete.csv</code>
- <code>loja/api/frete.py</code>
- <code>testes/api/test&#95;frete.py</code>
- <code>loja/pedidos/modelo.py</code>
- <code>banco/migracoes/008&#95;frete&#95;no&#95;pedido.sql</code>
</details>

<details>
<summary>Commits (4)</summary>

| Commit | Quem | Mensagem | Quando |
|---|---|---|---|
| 19fd0c6 | Ana | feat(api): rota de frete, ainda sem os prazos | 18 dez, 14:20 |
| 7d02b4a | Ana | test(frete): arredondamento em centavos | 16 dez, 17:30 |
| c51f9e8 | Ana | feat(frete): cálculo por faixa e peso | 16 dez, 16:05 |
| 4be1a07 | Ana | feat(frete): tabela de faixas de CEP | 16 dez, 10:50 |

</details>

## Frente 2 · Beto

O que a pessoa vê no carrinho. Usa o exemplo de resposta até a rota de T-104 ficar pronta.

| Tarefa | O que é | Estado | Quem | Critérios | Como se confere |
|---|---|---|---|---|---|
| <code>T-201</code> | <strong>Campo de CEP no carrinho</strong><br>Campo com máscara e aviso de CEP incompleto. | feita | Beto |   | <code>npm test -- cep</code> |
| <code>T-202</code> | <strong>Buscar o CEP e mostrar a cidade</strong><br>Mostra cidade e estado; CEP que não existe avisa na tela. | feita | Beto | <code>AC-101</code> | <code>npm test -- endereco</code> |
| <code>T-203</code> | <strong>Listar as opções de frete com o prazo</strong><br>As opções aparecem da mais barata para a mais cara, cada uma com o prazo. | agora | Beto | <code>AC-103</code> | <code>npm test -- opcoes</code> |
| <code>T-204</code> | <strong>Somar o frete no total do pedido</strong><br>Trocar a opção muda o total na hora. | pendente | Beto | <code>AC-106</code> | <code>npm test -- resumo</code> |
| <code>T-205</code> | <strong>Conferir o carrinho no celular</strong><br>A tela de 360 px mostra CEP, opções e total sem cortar. | pendente | Beto |   | <code>npm test -- celular</code> |

### Espera da outra frente

- <code>T-204</code> só começa depois de <code>T-104</code>, Rota que devolve o frete do carrinho

<details>
<summary>Arquivos desta frente (7)</summary>

- <code>loja/carrinho/tela/cep.html</code>
- <code>loja/carrinho/tela/cep.js</code>
- <code>loja/carrinho/enderecos.py</code>
- <code>loja/carrinho/tela/opcoes.html</code>
- <code>loja/carrinho/tela/opcoes.js</code>
- <code>loja/carrinho/tela/resumo.js</code>
- <code>testes/tela/test&#95;carrinho&#95;celular.js</code>
</details>

<details>
<summary>Commits (2)</summary>

| Commit | Quem | Mensagem | Quando |
|---|---|---|---|
| e3a7710 | Beto | feat(carrinho): cidade e estado pelo CEP | 17 dez, 16:00 |
| a09c3d2 | Beto | feat(carrinho): campo de CEP com máscara | 16 dez, 14:35 |

</details>

---

<sub>Gerado pelo prumo a partir dos arquivos do projeto, com o que havia até 18 dez, 15:02. Não edite à mão: a próxima geração sobrescreve.</sub>
