<!-- espera: T-001: frente so com devs 2 ou mais -->
# Feature: Frente com um dev só

> status: rascunho

## Histórias

### US-001 — Contrato do pedido

#### AC-001 — Contrato existe

- **Dado** a fundação
- **Quando** o contrato é congelado
- **Então** as frentes o usam

### US-002 — Criar pedido

#### AC-002 — Pedido criado

- **Dado** um contrato
- **Quando** o pedido é enviado
- **Então** o pedido é criado

### US-003 — Relatório

#### AC-003 — Relatório lista o pedido

- **Dado** um pedido criado
- **Quando** o relatório é aberto
- **Então** o pedido aparece

## Grafo de execução

```plano
limite: 2
devs: 1
justificativa: teste de frentes
parada: etapa vermelha para a fila

### T-001 — Tarefa T-001 [pendente]
- refs: AC-001, AC-002, AC-003
- depende: -
- escreve: src/pedidos/criar.ts
- possui: -
- le: -
- contexto: -
- prova: a tarefa T-001 entrega o que o AC pede
- verifica: npm test -- t-001
- executor: mecanico
- frente: 0
```
