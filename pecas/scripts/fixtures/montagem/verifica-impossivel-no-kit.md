# Feature: fixture verifica-impossivel-no-kit

> status: aprovado

<!-- Cada forma de executar um modelo de projeto de pecas/ reprova. O harness cria os modelos. -->

## Histórias

#### AC-001 — Critério

- **Então** o resultado aparece

Verificação:
1. `bash pecas/modelos/porta.sh`

## Grafo de execução

```plano
limite: 8
devs: 1
justificativa: fixture
parada: parar

### T-001 — Tarefa 1 [pendente]
- refs: AC-001
- depende: -
- escreve: src/a.ts
- possui: -
- le: -
- contexto: -
- prova: ok
- verifica: sh pecas/modelos/porta.sh --tudo
- executor: mecanico
- decidir: -

### T-002 — Tarefa 2 [pendente]
- refs: AC-001
- depende: -
- escreve: src/b.ts
- possui: -
- le: -
- contexto: -
- prova: ok
- verifica: ./pecas/modelos/porta.sh
- executor: mecanico
- decidir: -

### T-003 — Tarefa 3 [pendente]
- refs: AC-001
- depende: -
- escreve: src/c.ts
- possui: -
- le: -
- contexto: -
- prova: ok
- verifica: test -f src/c.ts && python3 -u pecas/modelos/porta.py
- executor: mecanico
- decidir: -

### T-004 — Tarefa 4 [pendente]
- refs: AC-001
- depende: -
- escreve: src/d.ts
- possui: -
- le: -
- contexto: -
- prova: ok
- verifica: M=pecas/modelos/porta.js; test "$(node $M)" = ok
- executor: mecanico
- decidir: -
```
