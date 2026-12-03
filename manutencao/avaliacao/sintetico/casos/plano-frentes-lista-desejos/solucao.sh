#!/bin/sh
cat > spec/features/lista-de-desejos.md <<'MD'
# Feature: Lista de desejos

> status: rascunho

## Histórias

### US-001 — Guardar produtos para depois

#### AC-001 — Adicionar, remover e listar

- **Dado** um cliente com a lista vazia
- **Quando** ele adiciona dois produtos e remove um
- **Então** a lista mostra o que ficou

### US-002 — Aviso de promoção

#### AC-002 — Aviso quando entra em promoção

- **Dado** um produto na lista
- **Quando** ele entra em promoção
- **Então** o cliente recebe o aviso

## Grafo de execução

```plano
limite: 2
devs: 2
justificativa: duas frentes depois do contrato, uma por dev
parada: etapa vermelha para a fila; contrato muda e replaneja; 2 tentativas por tarefa
motivo_serial: a fundação congela o contrato antes das frentes

### T-001 — Congelar contrato da lista [pendente]
- refs: AC-001, AC-002
- depende: -
- escreve: loja/desejos_contrato.py
- possui: ListaDesejos
- le: -
- contexto: loja/desejos_contrato.py
- prova: o contrato importa sem erro
- verifica: python3 -m unittest
- executor: mecanico
- frente: 0

### T-002 — Adicionar, remover e listar [pendente]
- refs: AC-001
- depende: T-001
- escreve: loja/desejos.py, tests/test_desejos.py
- possui: -
- le: ListaDesejos
- contexto: loja/desejos_contrato.py
- prova: a lista mostra o que ficou depois de adicionar e remover
- verifica: python3 -m unittest tests.test_desejos
- executor: mecanico
- frente: 1

### T-003 — Aviso de promoção [pendente]
- refs: AC-002
- depende: T-001
- escreve: loja/aviso_promocao.py, tests/test_aviso_promocao.py
- possui: -
- le: ListaDesejos
- contexto: loja/desejos_contrato.py
- prova: produto da lista em promoção gera aviso
- verifica: python3 -m unittest tests.test_aviso_promocao
- executor: pleno
- decidir: onde o aviso é disparado
- frente: 2
```
MD
