# Feature: pleno com decidir sem alternativa nem prefixo
<!-- espera: FALHA  degrau-sem-alternativa.md: T-001: decidir do pleno sem pergunta nem prefixo -->
<!-- espera: plano vermelho: 1 falha(s) em degrau-sem-alternativa.md -->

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
- executor: pleno
- decidir: escolher a melhor forma de fazer A
```
