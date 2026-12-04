# Feature: AC aberto sem Então
<!-- espera: AC-001: sem Então -->

> status: rascunho

## Histórias

### US-001 — Historia

#### AC-001 — Criterio

- **Dado** um estado
- **Quando** a acao
- **E** um resultado sem o Então

Verificação:
1. `npm test -- a`

## Grafo de execução

```plano
limite: 2
devs: 1
justificativa: uma tarefa cobre o criterio
parada: parar
motivo_serial: so existe uma tarefa

### T-001 — A [pendente]
- refs: AC-001
- depende: -
- escreve: src/a.ts
- possui: -
- le: -
- contexto: -
- prova: A funciona
- verifica: npm test -- a
- executor: mecanico
```
