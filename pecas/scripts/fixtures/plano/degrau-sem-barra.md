# Feature: diretorio no escreve sem barra no fim
<!-- espera: T-001: pleno com diretorio no escreve (pasta) -->
<!-- espera: T-003: pleno com diretorio no escreve (d'agua) -->
<!-- espera: plano vermelho: 2 falha(s) em degrau-sem-barra.md -->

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
justificativa: tarefas em arquivos disjuntos, a revisão absorve a etapa
parada: parar
motivo_serial: nao se aplica

### T-001 — T1 [pendente]
- refs: AC-001
- depende: -
- escreve: pasta
- possui: -
- le: -
- contexto: -
- prova: funciona
- verifica: npm test -- t1
- executor: pleno
- decidir: pergunta: A | B

### T-002 — T2 [pendente]
- refs: AC-001
- depende: -
- escreve: arquivo.ts, ainda-nao-existe, nova/b.ts,
- possui: -
- le: -
- contexto: -
- prova: funciona
- verifica: npm test -- t2
- executor: pleno
- decidir: pergunta: A | B

### T-003 — T3 [pendente]
- refs: AC-001
- depende: -
- escreve: d'agua
- possui: -
- le: -
- contexto: -
- prova: funciona
- verifica: npm test -- t3
- executor: pleno
- decidir: pergunta: A | B
```
