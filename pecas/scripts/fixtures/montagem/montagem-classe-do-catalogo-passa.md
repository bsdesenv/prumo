# Feature: fixture montagem-classe-do-catalogo-passa

> status: aprovado

## Histórias

### US-001 — Contrato

#### AC-001 — Contrato existe

- **Dado** a fundação
- **Quando** o contrato é congelado
- **Então** ele vale

Verificação:
1. `sh teste.sh`

## Grafo de execução

```plano
limite: 1
devs: 1
justificativa: fixture do comunicado de montagem (T-1600)
parada: etapa vermelha para a fila
motivo_serial: uma tarefa só

### T-001 — Tarefa T-001 [pendente]
- refs: AC-001
- depende: -
- escreve: src/a.ts
- possui: -
- le: -
- contexto: -
- prova: a tarefa entrega o que o AC pede
- verifica: sh teste.sh
- executor: mecanico
```

## Comunicados

- **C-071226-0900-montagem-classe-do-catalogo-passa → todas:** @1a2b3c4 MONTAGEM escreve-sem-depois: T-001 e T-101 escrevem `src/a.ts`.
- **C-071226-0905-montagem-classe-do-catalogo-passa → todas:** @1a2b3c4 MONTAGEM escreve-sem-o-teste: a classe aposentada segue no catálogo, e o comunicado antigo que a cita passa.
- **C-071226-0901-montagem-classe-do-catalogo-passa → todas:** @1a2b3c4 MONTAGEM nova: classe que o catálogo ainda não tem.
- **C-071226-0902-montagem-classe-do-catalogo-passa → todas:** @1a2b3c4 achado comum, sem o prefixo.
- **C-071226-0903-montagem-classe-do-catalogo-passa → todas:** @1a2b3c4 MONTAGEM: a linha do executor, sem classe, não é o prefixo.
- **C-071226-0904-montagem-classe-do-catalogo-passa → todas:** @1a2b3c4 o texto cita MONTAGEM inventada: no meio, e não no começo.
