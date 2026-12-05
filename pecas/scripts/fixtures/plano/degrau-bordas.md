# Feature: bordas do degrau que passam
<!-- espera: plano ok: degrau-bordas.md -->
<!-- espera:   executores (abertas/total): mecanico 4/4, pleno 4/4 -->
<!-- espera:   justificativa_pleno T-004: a pasta e gerada de uma vez -->
<!-- sem: mais da metade -->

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
limite: 8
devs: 1
justificativa: tarefas em arquivos disjuntos, a revisão absorve a etapa
parada: parar
motivo_serial: nao se aplica

### T-001 — T1 [pendente]
- refs: AC-001
- depende: -
- escreve: src/a.ts
- possui: -
- le: -
- contexto: -
- prova: funciona
- verifica: npm test -- t1
- executor: pleno
- decidir: portabilidade: o sed difere no macOS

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
- decidir: código não lido: o módulo de filas

### T-003 — T3 [pendente]
- refs: AC-001
- depende: -
- escreve: c/1, c/2, c/3, c/4, c/5
- possui: -
- le: -
- contexto: -
- prova: funciona
- verifica: npm test -- t3
- executor: pleno
- decidir: trava: o comando novo a barrar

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
- justificativa_pleno: a pasta e gerada de uma vez

### T-005 — T5 [pendente]
- refs: AC-001
- depende: -
- escreve: src/m5.ts
- possui: -
- le: -
- contexto: -
- prova: funciona
- verifica: npm test -- t5
- executor: mecanico
- decidir: -

### T-006 — T6 [pendente]
- refs: AC-001
- depende: -
- escreve: src/m6.ts
- possui: -
- le: -
- contexto: -
- prova: funciona
- verifica: npm test -- t6
- executor: mecanico
- decidir: -

### T-007 — T7 [pendente]
- refs: AC-001
- depende: -
- escreve: src/m7.ts
- possui: -
- le: -
- contexto: -
- prova: funciona
- verifica: npm test -- t7
- executor: mecanico
- decidir: -

### T-008 — T8 [pendente]
- refs: AC-001
- depende: -
- escreve: src/m8.ts
- possui: -
- le: -
- contexto: -
- prova: funciona
- verifica: npm test -- t8
- executor: mecanico
- decidir: -
```
