<!-- espera: AVISO  passa-desequilibrio.md: frentes desequilibradas: a maior tem 3 tarefas e a menor 1 -->
<!-- espera: devs 2: a frente 0 entra antes; cada dev pega a sua -->
# Feature: Frentes desequilibradas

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
limite: 4
devs: 2
justificativa: teste de frentes
parada: etapa vermelha para a fila
motivo_serial: a fundação congela o contrato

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
- escreve: src/pedidos/a.ts
- possui: -
- le: ContratoPedido
- contexto: -
- prova: a tarefa T-002 entrega o que o AC pede
- verifica: npm test -- t-002
- executor: mecanico
- frente: 1

### T-003 — Tarefa T-003 [pendente]
- refs: AC-002
- depende: T-001
- escreve: src/pedidos/b.ts
- possui: -
- le: ContratoPedido
- contexto: -
- prova: a tarefa T-003 entrega o que o AC pede
- verifica: npm test -- t-003
- executor: mecanico
- frente: 1

### T-004 — Tarefa T-004 [pendente]
- refs: AC-002
- depende: T-001
- escreve: src/pedidos/c.ts
- possui: -
- le: ContratoPedido
- contexto: -
- prova: a tarefa T-004 entrega o que o AC pede
- verifica: npm test -- t-004
- executor: mecanico
- frente: 1

### T-005 — Tarefa T-005 [pendente]
- refs: AC-003
- depende: T-001
- escreve: src/relatorio/r.ts
- possui: -
- le: ContratoPedido
- contexto: -
- prova: a tarefa T-005 entrega o que o AC pede
- verifica: npm test -- t-005
- executor: mecanico
- frente: 2
```
