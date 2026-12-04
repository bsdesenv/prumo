# Feature: AC aberto, item sem comando, sem negrito
<!-- espera: AC-001: Verificação com 1 item(ns) para 2 cláusula(s) -->

> status: rascunho

## Histórias

### US-001 — Historia

#### AC-001 — Criterio

- Então o primeiro resultado
- E, no segundo, o resultado extra

Verificação:
1. `npm test -- a`
2. conferir na tela que o segundo aparece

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
