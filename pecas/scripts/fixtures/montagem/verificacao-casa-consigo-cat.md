# Feature: fixture verificacao-casa-consigo-cat

> status: aprovado

<!-- O plano que chega ao grep pelo cat num cano ou pelo < conta como lido por ele. -->

## Histórias

#### AC-001 — Critério

- **Então** o resultado aparece

Verificação:
1. `cat docs/plans/verificacao-casa-consigo-cat.md | grep -q Então`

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
- verifica: P=docs/plans/verificacao-casa-consigo-cat.md; grep -q Então <"$P"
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
- verifica: cat docs/plans/verificacao-casa-consigo-cat.md 2>&1 | grep -q 'verifica.*[:]'
- executor: mecanico
- decidir: -
```
