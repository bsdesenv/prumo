# Feature: fixture escreve-sem-o-teste-concluida-cala

> status: aprovado

<!-- T-001 esta concluida e tem teste fora do plano que cita o seu escreve: nao avisa. T-002 esta pendente e tem teste assim: avisa. -->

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

### T-001 — Tarefa 1 [concluida]
- refs: AC-001
- depende: -
- escreve: src/a.sh
- possui: -
- le: -
- contexto: o script do teste
- prova: ok
- verifica: sh teste.sh
- executor: mecanico
- decidir: -

### T-002 — Tarefa 2 [pendente]
- refs: AC-001
- depende: -
- escreve: src/b.sh
- possui: -
- le: -
- contexto: o script do teste
- prova: ok
- verifica: sh teste.sh
- executor: mecanico
- decidir: -
```
