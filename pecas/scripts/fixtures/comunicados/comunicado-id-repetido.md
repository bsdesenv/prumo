# Feature: Comunicados de fixture comunicado-id-repetido

> status: aprovado

## Histórias

### US-001 — Contrato

#### AC-001 — Contrato existe

- **Dado** a fundação
- **Quando** o contrato é congelado
- **Então** as frentes o usam

Verificação:
1. `sh teste.sh`

## Grafo de execução

```plano
limite: 2
devs: 2
justificativa: fixture de comunicados (T-911)
parada: etapa vermelha para a fila
motivo_serial: a fundação congela o contrato antes das frentes

### T-001 — Tarefa T-001 [pendente]
- refs: AC-001
- depende: -
- escreve: src/a.ts
- possui: ContratoA
- le: -
- contexto: -
- prova: a tarefa T-001 entrega o que o AC pede
- verifica: sh teste.sh
- executor: mecanico
- frente: 0

### T-002 — Tarefa T-002 [pendente]
- refs: AC-001
- depende: T-001
- escreve: src/b.ts
- possui: -
- le: ContratoA
- contexto: -
- prova: a tarefa T-002 entrega o que o AC pede
- verifica: sh teste.sh
- executor: mecanico
- frente: 1

### T-003 — Tarefa T-003 [pendente]
- refs: AC-001
- depende: T-001
- escreve: src/c.ts
- possui: -
- le: ContratoA
- contexto: -
- prova: a tarefa T-003 entrega o que o AC pede
- verifica: sh teste.sh
- executor: mecanico
- frente: 2
```

## Comunicados

### Frente 1

- **C-051226-1432-comunicado-id-repetido.1 → comunicado-id-repetido.2:** @1a2b3c4 primeiro achado.
- **C-051226-1432-comunicado-id-repetido.1 → comunicado-id-repetido.2:** @1a2b3c4 segundo, com o mesmo id.
