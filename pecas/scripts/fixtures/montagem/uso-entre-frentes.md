# Feature: fixture uso-entre-frentes

> status: aprovado

<!-- A frente 1 escreve criar.ts e lista/index.ts, a frente 2 escreve relatorio.ts e o teste, a frente 0 escreve types.ts. O que os arquivos importam muda de um caso para outro. -->

## Histórias

#### AC-001 — Critério

- **Então** o resultado aparece

Verificação:
1. `sh teste.sh`

## Grafo de execução

```plano
limite: 3
devs: 2
justificativa: fixture do uso entre frentes
motivo_serial: a fundação congela o contrato antes das frentes

### T-001 — Fundação [pendente]
- refs: AC-001
- depende: -
- escreve: src/types.ts
- possui: -
- le: -
- contexto: -
- prova: ok
- verifica: sh teste.sh
- executor: mecanico
- frente: 0

### T-002 — Frente 1 [pendente]
- refs: AC-001
- depende: T-001
- escreve: src/pedidos/criar.ts, src/lista/index.ts
- possui: -
- le: -
- contexto: -
- prova: ok
- verifica: sh teste.sh
- executor: mecanico
- frente: 1
- motivo_depende: a fundação vem antes

### T-003 — Frente 2 [pendente]
- refs: AC-001
- depende: T-001
- escreve: src/relatorio/relatorio.ts, tests/relatorio.test.ts
- possui: -
- le: -
- contexto: -
- prova: ok
- verifica: sh teste.sh
- executor: mecanico
- frente: 2
- motivo_depende: a fundação vem antes
```
