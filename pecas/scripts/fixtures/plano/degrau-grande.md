# Feature: pleno com seis caminhos no escreve, sem justificativa
<!-- espera: FALHA  degrau-grande.md: T-001: pleno com 6 caminhos no escreve (limite 5): separe a repeticao numa tarefa do mecanico que dependa desta e cite o molde por arquivo:linha, ou justifique em justificativa_pleno: -->
<!-- espera: plano vermelho: 1 falha(s) em degrau-grande.md -->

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
- escreve: src/a.ts, src/b.ts, src/c.ts, src/d.ts, src/e.ts, src/f.ts
- possui: -
- le: -
- contexto: -
- prova: A funciona
- verifica: npm test -- a
- executor: pleno
- decidir: pergunta: A | B
```
