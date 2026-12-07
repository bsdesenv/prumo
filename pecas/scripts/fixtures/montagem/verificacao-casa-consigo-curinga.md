# Feature: fixture verificacao-casa-consigo-curinga

> status: aprovado

<!-- O padrao tem ancora, mas aplicado a propria linha, com as flags do item, casa com ela. -->

## Histórias

#### AC-001 — Critério

- **Então** o resultado aparece

Verificação:
1. `grep -q 'Verificação.*[:]' docs/plans/verificacao-casa-consigo-curinga.md`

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
- verifica: grep -e 'FEITO.*[D]OCS' -i docs/plans/verificacao-casa-consigo-curinga.md
- executor: mecanico
- decidir: -
```
