# Feature: fixture escreve-sem-o-teste

> status: aprovado

<!-- T-001 tem o arquivo citado por um teste fora do plano; T-002 tem o teste no proprio escreve; T-003 tem quatro testes fora; T-004 e pasta, e o teste cita so um arquivo dentro dela. -->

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
- escreve: src/b.sh, tests/b.test.sh
- possui: -
- le: -
- contexto: o script do teste
- prova: ok
- verifica: sh teste.sh
- executor: mecanico
- decidir: -

### T-003 — Tarefa 3 [pendente]
- refs: AC-001
- depende: -
- escreve: src/c.sh
- possui: -
- le: -
- contexto: o script do teste
- prova: ok
- verifica: sh teste.sh
- executor: mecanico
- decidir: -

### T-004 — Tarefa 4 [pendente]
- refs: AC-001
- depende: -
- escreve: src/dir/
- possui: -
- le: -
- contexto: o script do teste
- prova: ok
- verifica: sh teste.sh
- executor: mecanico
- decidir: -
```
