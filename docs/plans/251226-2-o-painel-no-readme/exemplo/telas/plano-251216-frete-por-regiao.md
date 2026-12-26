<p>
<a href="../README.md"><img src="../img/menu-agora.b6433b86.svg" width="64" alt="Agora"></a>
<a href="planos.md"><img src="../img/menu-planos-atual.48f20c20.svg" width="68" alt="Planos (tela atual)"></a>
<a href="frentes.md"><img src="../img/menu-frentes.ab37f2aa.svg" width="74" alt="Frentes"></a>
<a href="mensagens.md"><img src="../img/menu-mensagens.79a7c029.svg" width="96" alt="Mensagens"></a>
<a href="linha-do-tempo.md"><img src="../img/menu-linha-do-tempo.5ec45d60.svg" width="122" alt="Linha do tempo"></a>
<a href="produto.md"><img src="../img/menu-produto.38326f41.svg" width="77" alt="Produto"></a>
<a href="ambiente.md"><img src="../img/menu-ambiente.47dcbc3f.svg" width="86" alt="Ambiente"></a>
</p>

# Frete por região no carrinho

**em execução** · 4 de 11 tarefas feitas

Quem compra digita o CEP no carrinho e vê o valor e o prazo do frete antes de fechar o pedido.

<p>
<img src="../img/grafo.daec181e.svg" width="716" alt="Grafo de Frete por região no carrinho: 11 tarefas em 5 etapas; 4 feitas, 2 andando, 1 parada, 4 pendentes.">
</p>

<details>
<summary>No celular: o grafo em pé</summary>

<p>
<img src="../img/grafo-estreito.476a74a5.svg" width="356" alt="Grafo de Frete por região no carrinho: 11 tarefas em 5 etapas; 4 feitas, 2 andando, 1 parada, 4 pendentes.">
</p>

</details>

## Tarefas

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

## Critérios

<details>
<summary>US-1 · Saber o frete antes de fechar o pedido (2 de 3 provados)</summary>

**<code>AC-101</code> O CEP mostra a cidade** (provado)

- **Dado** um carrinho com pelo menos um produto
- **Quando** a pessoa digita um CEP que existe
- **Então** a tela mostra a cidade e o estado; o cursor continua no carrinho

**<code>AC-102</code> O valor sai pela faixa e pelo peso** (provado)

- **Dado** um carrinho de 3 kg
- **Quando** o CEP é de uma cidade do Sul
- **Então** o frete é de R<span>&#36;</span> 23,40; o valor é calculado em centavos, sem erro de arredondamento

**<code>AC-103</code> As opções aparecem com o prazo** (em aberto)

- **Dado** um CEP atendido pela transportadora
- **Quando** a cidade aparece na tela
- **Então** até três opções são listadas, da mais barata à mais cara; cada uma mostra o prazo em dias úteis

</details>

<details>
<summary>US-2 · Ganhar frete grátis em compra grande (0 de 2 provados)</summary>

**<code>AC-104</code> Acima de R<span>&#36;</span> 250 o frete é grátis** (em aberto)

- **Dado** um carrinho de R<span>&#36;</span> 260
- **Quando** o CEP é do Sul ou do Sudeste
- **Então** a opção mais barata custa R<span>&#36;</span> 0,00; as opções rápidas continuam cobradas

**<code>AC-105</code> Perto do valor, a loja avisa** (em aberto)

- **Dado** um carrinho de R<span>&#36;</span> 231
- **Quando** a pessoa vê as opções de frete
- **Então** a tela diz que faltam R<span>&#36;</span> 19,00 para o frete grátis

</details>

<details>
<summary>US-3 · O pedido guarda o frete escolhido (0 de 2 provados)</summary>

**<code>AC-106</code> O total muda com a opção** (em aberto)

- **Dado** três opções na tela
- **Quando** a pessoa escolhe outra opção
- **Então** o total do pedido muda na hora

**<code>AC-107</code> O combinado fica no pedido** (em aberto)

- **Dado** uma opção escolhida
- **Quando** o pedido é fechado
- **Então** o pedido guarda a opção, o valor e o prazo; mudar o preço da tabela depois não muda o pedido

</details>

<details>
<summary>Decisões (5)</summary>

### D-1 O frete sai de uma tabela nossa, não de consulta ao vivo

A consulta à transportadora demora e às vezes cai. A tabela é atualizada quando o contrato muda.

### D-2 A rota devolve centavos e dias úteis

Número inteiro não perde centavo, e a tela decide como escrever. Vale para as duas frentes.

### D-3 Frete grátis só na opção mais barata

As opções rápidas continuam cobradas, senão a margem some em pedido pequeno de cidade distante.

### D-4 CEP sem entrega devolve lista vazia

Não é erro do sistema: a tela mostra que a loja ainda não entrega ali e oferece retirada.

### D-5 O peso vem do cadastro do produto

Produto sem peso conta como 500 g, e aparece na lista de cadastro a completar.

</details>

<details>
<summary>Perguntas do plano (2)</summary>

- <code>Q-1</code> Pedido acima de R<span>&#36;</span> 250 para o Norte também tem frete grátis? (responde: Ana)
- <code>Q-2</code> A retirada na loja aparece junto das opções de frete? (responde: Beto)
</details>

<details>
<summary>Texto completo (3)</summary>

### O pedido

Hoje quem compra só descobre o frete <strong>depois</strong> de fechar o pedido, por mensagem. Muita gente desiste ali.

Queremos o valor e o prazo no próprio carrinho.

### O que fica de fora

- Entrega no mesmo dia
- Mais de uma transportadora
- Cupom de frete

### Como as frentes se encontram

A rota de T-104 responde assim, e a tela pode ser feita antes com este exemplo:

```
{"opcoes": [{"nome": "Econômica", "centavos": 2340, "dias_uteis": 7}]}
```

Ver a decisão D-2 e a regra R-002.

</details>

---

<sub>Gerado pelo prumo a partir dos arquivos do projeto, com o que havia até 18 dez, 15:02. Não edite à mão: a próxima geração sobrescreve.</sub>
