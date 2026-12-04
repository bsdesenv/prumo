# Feature: AC concluído no formato antigo, com aviso
<!-- espera: AVISO  passa-formato-antigo-concluido.md: formato antigo: AC-001 sem Verificação: -->

> status: rascunho

## Histórias

### US-001 — Historia

#### AC-001 — Criterio

- **Dado** um estado
- **Então** o resultado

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
