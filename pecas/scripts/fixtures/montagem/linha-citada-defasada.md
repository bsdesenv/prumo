# Feature: fixture linha-citada-defasada

> status: aprovado

<!-- T-001 cita linha de arquivo que muda depois do plano; T-002 esta concluida; T-003 cita arquivo parado. -->

## Histórias

#### AC-001 — Critério

- **Então** o resultado aparece

Verificação:
1. `sh teste.sh`

## Grafo de execução

```plano
limite: 8
devs: 1
justificativa: fixture
parada: parar

### T-001 — Tarefa 1 [pendente]
- refs: AC-001
- depende: -
- escreve: src/x.ts
- possui: -
- le: -
- contexto: o laco em src/a.sh:3, de novo src/a.sh:3, e ./src/a.sh:1-2
- prova: ok
- verifica: sh teste.sh
- executor: mecanico
- decidir: -

### T-002 — Tarefa 2 [concluida]
- refs: AC-001
- depende: -
- escreve: src/y.ts
- possui: -
- le: -
- contexto: src/a.sh:2
- prova: ok
- verifica: sh teste.sh
- executor: mecanico
- decidir: -

### T-003 — Tarefa 3 [pendente]
- refs: AC-001
- depende: -
- escreve: src/z.ts
- possui: -
- le: -
- contexto: src/b.sh:2, a reuniao das 10:30 e src/nao-existe.sh:4
- prova: ok
- verifica: sh teste.sh
- executor: mecanico
- decidir: -
```
