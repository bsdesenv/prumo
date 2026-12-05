# Feature: mecanico com decidir cheio
<!-- espera: FALHA  degrau-mecanico-decide.md: T-001: mecanico com decidir cheio: se ha decisao, o degrau esta errado; use pleno com a pergunta do degrau, ou deixe decidir - -->
<!-- espera: plano vermelho: 1 falha(s) em degrau-mecanico-decide.md -->

> status: em-implementacao

## Histórias

### US-001 — Historia

#### AC-001 — Criterio

- **Dado** um estado
- **Quando** a acao
- **Então** o resultado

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
- decidir: pergunta: A | B
```
