# Feature: pleno com seis caminhos e justificativa_pleno
<!-- espera: plano ok: degrau-justificado.md -->
<!-- espera:   justificativa_pleno T-001: seis arquivos com a mesma troca de import, sem molde unico -->

> status: em-implementacao

## Histórias

### US-001 — Historia

#### AC-001 — Criterio

- **Dado** um estado
- **Quando** a acao
- **Então** o resultado

Verificação:
1. `npm test -- a`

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
- escreve: src/a.ts, src/b.ts, src/c.ts, src/d.ts, src/e.ts, src/f.ts
- possui: -
- le: -
- contexto: -
- prova: A funciona
- verifica: npm test -- a
- executor: pleno
- decidir: pergunta: A | B
- justificativa_pleno: seis arquivos com a mesma troca de import, sem molde unico
```
