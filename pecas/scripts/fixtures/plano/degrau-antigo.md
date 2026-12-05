# Feature: AC antigo, pleno com decidir sem pergunta
<!-- espera: plano ok: degrau-antigo.md -->
<!-- espera: T-002: mecanico com decidir cheio -->
<!-- espera: T-003: pleno com 6 caminhos no escreve -->
<!-- espera: T-004: pleno com diretorio no escreve (src/d/) -->
<!-- espera: degrau em plano sem Verificação: T-001: decidir do pleno sem pergunta nem prefixo -->

> status: em-implementacao

## Histórias

### US-001 — Historia

#### AC-001 — Criterio

- **Dado** um estado
- **Quando** a acao
- **Então** o resultado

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
- decidir: escolher a forma de fazer A

### T-002 — T2 [pendente]
- refs: AC-001
- depende: -
- escreve: src/b.ts
- possui: -
- le: -
- contexto: -
- prova: funciona
- verifica: npm test -- t2
- executor: mecanico
- decidir: pergunta: A | B

### T-003 — T3 [pendente]
- refs: AC-001
- depende: -
- escreve: c/1, c/2, c/3, c/4, c/5, c/6
- possui: -
- le: -
- contexto: -
- prova: funciona
- verifica: npm test -- t3
- executor: pleno
- decidir: pergunta: A | B

### T-004 — T4 [pendente]
- refs: AC-001
- depende: -
- escreve: src/d/
- possui: -
- le: -
- contexto: -
- prova: funciona
- verifica: npm test -- t4
- executor: pleno
- decidir: pergunta: A | B
```
