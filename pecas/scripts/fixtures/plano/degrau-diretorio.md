# Feature: pleno com diretorio no escreve
<!-- espera: FALHA  degrau-diretorio.md: T-001: pleno com diretorio no escreve (src/a/): liste os arquivos, ou separe a repeticao numa tarefa do mecanico que dependa desta e cite o molde por arquivo:linha, ou justifique em justificativa_pleno: -->
<!-- espera: plano vermelho: 1 falha(s) em degrau-diretorio.md -->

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
- escreve: src/a/
- possui: -
- le: -
- contexto: -
- prova: A funciona
- verifica: npm test -- a
- executor: pleno
- decidir: pergunta: A | B
```
