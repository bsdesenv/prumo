# Feature: Entrega com outro valor
<!-- espera: entrega so aceita producao, e veio: ci -->

> status: rascunho

## Histórias

#### AC-001 — A

## Grafo de execução

```plano
limite: 1
devs: 1
entrega: ci
justificativa: uma tarefa só, com outro valor de entrega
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
