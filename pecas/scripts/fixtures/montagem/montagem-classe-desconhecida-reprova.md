# Feature: fixture montagem-classe-desconhecida-reprova

> status: aprovado

## Histórias

### US-001 — Contrato

#### AC-001 — Contrato existe

- **Dado** a fundação
- **Quando** o contrato é congelado
- **Então** ele vale

Verificação:
1. `sh teste.sh`

## Grafo de execução

```plano
limite: 1
devs: 1
justificativa: fixture do comunicado de montagem (T-1600)
parada: etapa vermelha para a fila
motivo_serial: uma tarefa só

### T-001 — Tarefa T-001 [pendente]
- refs: AC-001
- depende: -
- escreve: src/a.ts
- possui: -
- le: -
- contexto: -
- prova: a tarefa entrega o que o AC pede
- verifica: sh teste.sh
- executor: mecanico
```

## Comunicados

- **C-071226-0900-montagem-classe-desconhecida-reprova → todas:** @1a2b3c4 MONTAGEM classe-inventada: não está no catálogo.
