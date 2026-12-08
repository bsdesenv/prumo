# Feature: fixture verifica-impossivel-no-kit-teste-passa

> status: aprovado

<!-- Executar um teste passa: o que tem o cabecalho `# TEMPLATE` (nome `*.test.*`) e o que traz o marcador do
     nome como dado. O harness cria os arquivos. -->

## Histórias

#### AC-001 — Critério

- **Então** o resultado aparece

Verificação:
1. `sh pecas/scripts/verificar.test.sh`
2. `./pecas/hooks/versionamento.test.sh`
3. `python3 tests/etapa.test.py`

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
- verifica: bash pecas/scripts/verificar.test.sh
- executor: mecanico
- decidir: -
```
