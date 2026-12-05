# Feature: pleno com decidir que cita decisao do plano
<!-- espera: FALHA  degrau-cita-decisao.md: T-001: decidir cita decisao do plano (D<n>): a decisao tomada vai em contexto, e a tarefa que so a aplica e do mecanico -->
<!-- espera: T-002: decidir cita decisao do plano (D<n>) -->
<!-- espera: plano vermelho: 2 falha(s) em degrau-cita-decisao.md -->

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
limite: 4
devs: 1
justificativa: uma tarefa cobre o criterio
parada: parar
motivo_serial: nao se aplica

### T-001 — A [pendente]
- refs: AC-001
- depende: -
- escreve: src/a.ts
- possui: -
- le: -
- contexto: -
- prova: A funciona
- verifica: npm test -- a
- executor: pleno
- decidir: pergunta: aplicar D3 | aplicar D4

### T-002 — T2 [pendente]
- refs: AC-001
- depende: -
- escreve: src/b.ts
- possui: -
- le: -
- contexto: -
- prova: funciona
- verifica: npm test -- t2
- executor: pleno
- decidir: trava: segue a D4
```
