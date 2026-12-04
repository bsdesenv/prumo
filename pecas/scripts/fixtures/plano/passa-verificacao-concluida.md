# Feature: AC concluído passa sem Então e com item a menos
<!-- espera: plano ok: passa-verificacao-concluida.md -->

> status: rascunho

## Histórias

### US-001 — Historia

#### AC-001 — Criterio

- **Dado** um estado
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

### T-001 — A [concluida]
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
