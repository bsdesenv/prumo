# Feature: AC aberto com item a menos
<!-- espera: AC-001: Verificação com 2 item(ns) para 3 cláusula(s) -->

> status: rascunho

## Histórias

### US-001 — Historia

#### AC-001 — Criterio

- **Dado** um estado
- **Quando** a acao
- **Então** o primeiro resultado
- **E** o segundo
- **E** o terceiro

Verificação:
1. `npm test -- a` (primeiro)
2. `npm test -- b` (segundo)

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
