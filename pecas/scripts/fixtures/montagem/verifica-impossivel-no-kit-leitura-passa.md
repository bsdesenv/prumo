# Feature: fixture verifica-impossivel-no-kit-leitura-passa

> status: aprovado

<!-- Ler o modelo, conferir a sintaxe e rodar o que nao e modelo passam: sem o cabecalho, com ele depois da quinta
     linha, ou fora de pecas/ (a copia do projeto). O harness cria os arquivos. -->

## Histórias

#### AC-001 — Critério

- **Então** o resultado aparece

Verificação:
1. `grep -q modelo pecas/modelos/porta.sh`
2. `cat pecas/modelos/porta.sh | grep -q modelo`
3. `sed -n 1p pecas/modelos/porta.sh`
4. `sh -n pecas/modelos/porta.sh`
5. `sh pecas/modelos/pronto.sh pecas/modelos/porta.sh`
6. `sh pecas/modelos/tarde.sh`
7. `sh spec/_fontes/porta.sh`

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
- verifica: grep -c . pecas/modelos/porta.sh
- executor: mecanico
- decidir: -
```
