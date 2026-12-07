# Feature: fixture escreve-sem-o-teste-estreito-primeiro

> status: aprovado

<!-- T-001 tem tres testes de inventario, que citam os tres src, e um teste estreito que cita so src/a.sh; o estreito vem depois no alfabeto e primeiro na conta. -->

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
```
