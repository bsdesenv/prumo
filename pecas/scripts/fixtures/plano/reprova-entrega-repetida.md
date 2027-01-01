# Feature: Entrega repetida
<!-- espera: campo duplicado no cabecalho: entrega -->

> status: rascunho

## Histórias

#### AC-001 — A

## Grafo de execução

```plano
limite: 1
devs: 1
entrega: producao
entrega: producao
justificativa: uma tarefa só, com a linha de entrega repetida
parada: parar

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
