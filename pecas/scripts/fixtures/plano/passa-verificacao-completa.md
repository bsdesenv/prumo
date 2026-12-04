# Feature: AC aberto, verificação completa, com e sem negrito
<!-- espera: plano ok: passa-verificacao-completa.md -->

> status: rascunho

## Histórias

### US-001 — Historia

#### AC-001 — Criterio

- **Dado** um estado
- **Quando** a acao
- **Então** o primeiro resultado
- **E** o segundo
- E, nesta máquina, o terceiro

Verificação:
1. `npm test -- a`
2. `npm test -- b`
3. local: `sh conferir.sh`

## Grafo de execução

```plano
limite: 2
devs: 1
justificativa: uma tarefa cobre o criterio
parada: parar
motivo_serial: so existe uma tarefa

### T-001 — A [pendente]
- refs: AC-001
- depende: -
- escreve: src/a.ts
- possui: -
- le: -
- contexto: -
- prova: A funciona
- verifica: npm test -- a
- executor: mecanico
```
