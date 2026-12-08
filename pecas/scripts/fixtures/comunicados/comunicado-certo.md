# Feature: Comunicados de fixture comunicado-certo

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

- **C-051226-1432-comunicado-certo.1 → comunicado-certo.2:** @1a2b3c4 achado da frente 1, em `src/a.ts:3`.

### Frente 2

- **C-051226-1510-comunicado-certo.2 → comunicado-certo.1:** @1a2b3c4 achado da frente 2.
- **mesmo caso: C-051226-1432-comunicado-certo.1 · 06/12/2026:** @1a2b3c4 o mesmo achado também aparece em `src/b.ts`.
- **fechado: C-051226-1432-comunicado-certo.1 · 06/12/2026:** @1a2b3c4 corrigido.
