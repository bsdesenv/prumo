<p>
<a href="../README.md"><img src="../img/menu-agora.b6433b86.svg" width="64" alt="Agora"></a>
<a href="planos.md"><img src="../img/menu-planos.3246a32a.svg" width="68" alt="Planos"></a>
<a href="frentes.md"><img src="../img/menu-frentes.ab37f2aa.svg" width="74" alt="Frentes"></a>
<a href="mensagens.md"><img src="../img/menu-mensagens.79a7c029.svg" width="96" alt="Mensagens"></a>
<a href="linha-do-tempo.md"><img src="../img/menu-linha-do-tempo.5ec45d60.svg" width="122" alt="Linha do tempo"></a>
<a href="produto.md"><img src="../img/menu-produto-atual.4c8b3c8b.svg" width="77" alt="Produto (tela atual)"></a>
<a href="ambiente.md"><img src="../img/menu-ambiente.47dcbc3f.svg" width="86" alt="Ambiente"></a>
</p>

# O produto

<code>spec/produto.md</code> · mudou em 17 dez, 16:25 · por Ana

A Loja da Vila vende mantimentos e utilidades de produtores da região, com entrega em casa ou retirada no balcão.


### Para quem


Para quem mora perto e quer comprar sem ligar, e para quem mora longe e recebe pela transportadora.


### Como uma compra acontece


1. A pessoa escolhe os produtos e abre o carrinho.
2. Digita o CEP e escolhe o frete.
3. Fecha o pedido e recebe o resumo por e-mail.


### Quem faz o quê


| Perfil | Pode |
|---|---|
| Quem compra | montar o carrinho, pedir, acompanhar |
| Quem atende | ver pedidos, marcar como enviado |
| Quem cuida do catálogo | cadastrar produto, preço, peso e foto |


### Fora do produto


A loja <strong>não</strong> guarda dados de cartão: o pagamento é feito pelo serviço de pagamento contratado.

<details>
<summary>Como se programa aqui</summary>

<code>spec/convencoes.md</code> · mudou em 16 dez, 09:00 · por Beto


### Organização


Cada assunto tem a sua pasta em <code>loja/</code>: catálogo, carrinho, frete e pedidos.


### Testes


Todo critério de um plano vira teste antes do código. Os testes ficam em <code>testes/</code>, com o mesmo nome do que conferem.


### Dinheiro


Sempre em centavos, como número inteiro. Ver a regra R-002.

</details>

## Regras

### R-001 Preço fechado não muda depois do pedido

O pedido guarda cópia do preço, do frete e do prazo.

> **Por quê:** Quem comprou combinou um valor. Mudar depois quebra a confiança e a lei do consumidor.

### R-002 Dinheiro é sempre número inteiro, em centavos



> **Por quê:** Número com vírgula erra por um centavo em soma longa, e o caixa não fecha.

### R-003 Dado de cartão nunca passa pela loja



> **Por quê:** Guardar cartão traz obrigações que a loja não tem como cumprir.

### R-004 Migração de banco só soma, nunca apaga coluna em uso

Coluna antiga sai num plano separado, depois de ninguém a ler.

> **Por quê:** A loja continua vendendo durante a atualização.

### R-005 Endereço de cliente não aparece em registro do sistema



> **Por quê:** Registro é lido por mais gente do que o cadastro, e fica guardado por meses.

### R-006 Toda tela de compra funciona em 360 px



> **Por quê:** A maior parte dos pedidos chega de celular simples.

## Perguntas em aberto

| Nº | Pergunta | Quem responde | Desde |
|---|---|---|---|
| <code>Q-1</code> | Pedido acima de R<span>&#36;</span> 250 para o Norte também tem frete grátis? | Ana | 17 dez, 16:20 |
| <code>Q-2</code> | A retirada na loja aparece junto das opções de frete? | Beto | 18 dez, 11:05 |
| <code>Q-3</code> | Por quantos dias um carrinho abandonado fica guardado? | Ana |   |

## Funcionalidades

| Funcionalidade | Estado | O que faz |
|---|---|---|
| Catálogo com fotos | pronta | Produtos por categoria, com foto, preço e estoque. |
| Busca por nome | pronta | Acha mesmo sem acento e com o nome pela metade. |
| Frete por região | em andamento | Valor e prazo no carrinho, pelo CEP. Plano em execução. |
| Aviso de pedido por e-mail | pronta | Resumo para quem compra e aviso para quem atende. |
| Cupom da primeira compra | proposta | 10% no primeiro pedido. Plano esperando aprovação. |

## Glossário

| Termo | O que quer dizer |
|---|---|
| <strong>Carrinho</strong> | A lista do que a pessoa escolheu e ainda não pediu. |
| <strong>Pedido</strong> | O carrinho depois de fechado. Não se edita, só se cancela. |
| <strong>Frete</strong> | O que se paga pela entrega, sem contar os produtos. |
| <strong>Faixa de CEP</strong> | Intervalo de CEPs que têm o mesmo preço e prazo de entrega. |
| <strong>Prazo</strong> | Dias úteis entre o envio e a chegada. |
| <strong>Retirada</strong> | A pessoa busca no balcão, sem pagar frete. |
| <strong>Peso cobrado</strong> | Soma dos pesos do cadastro, arredondada para cima em quilos. |
| <strong>Frente</strong> | Parte de um plano que uma pessoa conduz com o seu agente, sem mexer nos arquivos da outra. |
| <strong>Etapa</strong> | Grupo de tarefas que podem andar ao mesmo tempo. |
| <strong>Critério</strong> | Frase de Dado, Quando e Então que diz quando algo está pronto. |

---

<sub>Gerado pelo prumo a partir dos arquivos do projeto, com o que havia até 18 dez, 15:02. Não edite à mão: a próxima geração sobrescreve.</sub>
