<!-- espera: devs 2: a frente 0 entra antes; cada dev pega a sua -->
<!-- espera: frente 0 (fundacao, Fulano): T-001 -->
<!-- espera: frente 1 (Fulano): T-002 -->
<!-- espera: frente 2 (Beltrano): T-003 -->
<!-- espera: plano ok: passa-frentes-dev-na-fundacao.md: 3 tarefas, 2 etapas -->
# Feature: O mesmo dev na fundação e na frente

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
devs: 2
dev_0: Fulano
dev_1: Fulano
dev_2: Beltrano
justificativa: teste de frentes
parada: etapa vermelha para a fila
motivo_serial: a fundação congela o contrato antes das frentes

### T-001 — Tarefa T-001 [pendente]
- refs: AC-001
- depende: -
- escreve: src/types/pedido.ts
- possui: ContratoPedido
- le: -
- contexto: -
- prova: a tarefa T-001 entrega o que o AC pede
- verifica: npm test -- t-001
- executor: mecanico
- frente: 0

### T-002 — Tarefa T-002 [pendente]
- refs: AC-002
- depende: T-001
- escreve: src/pedidos/criar.ts
- possui: -
- le: ContratoPedido
- contexto: -
- prova: a tarefa T-002 entrega o que o AC pede
- verifica: npm test -- t-002
- executor: mecanico
- frente: 1

### T-003 — Tarefa T-003 [pendente]
- refs: AC-003
- depende: T-001
- escreve: src/relatorio/relatorio.ts
- possui: -
- le: ContratoPedido
- contexto: -
- prova: a tarefa T-003 entrega o que o AC pede
- verifica: npm test -- t-003
- executor: mecanico
- frente: 2
```
