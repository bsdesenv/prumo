# Feature: degrau em ordem, com a contagem por executor e o aviso da metade
<!-- espera: plano ok: degrau-ok.md -->
<!-- espera:   executores (abertas/total): mecanico 1/1, pleno 2/3 -->
<!-- espera: AVISO  degrau-ok.md: pleno em 2 de 3 tarefas abertas -->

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

### T-001 — Aplica o padrão [pendente]
- refs: AC-001
- depende: -
- escreve: src/a.ts
- possui: -
- le: -
- contexto: -
- prova: A funciona
- verifica: npm test -- a
- executor: mecanico
- decidir: -

### T-002 — Escolhe a forma [pendente]
- refs: AC-001
- depende: -
- escreve: src/b.ts
- possui: -
- le: -
- contexto: -
- prova: B funciona
- verifica: npm test -- b
- executor: pleno
- decidir: pergunta: fila em memória | fila em disco

### T-003 — Acha a causa [pendente]
- refs: AC-001
- depende: -
- escreve: src/c.ts, src/c.test.ts
- possui: -
- le: -
- contexto: -
- prova: C funciona
- verifica: npm test -- c
- executor: pleno
- decidir: depuração: o teste c falha só no CI, sem causa conhecida

### T-004 — Já feita [concluida]
- refs: AC-001
- depende: -
- escreve: docs/
- possui: -
- le: -
- contexto: -
- prova: D funciona
- verifica: npm test -- d
- executor: pleno
- decidir: -
```
