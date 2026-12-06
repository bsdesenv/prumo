# Feature: Plano @NOME@

> status: @STATUS@

Modelo dos casos de planos abertos juntos (T-910, D1 a D3 e D12). Não é plano: o `verificar.test.sh`
troca `@NOME@`, `@STATUS@`, `@CABECALHO@` e `@TAREFAS@` e monta, em diretório temporário, a pasta
`docs/plans/` de cada caso, com os planos que ele pede. Cada caso diz no teste o que prova.

## Histórias

#### AC-001 — Critério

- **Então** o resultado aparece

Verificação:
1. `sh teste.sh`

## Grafo de execução

```plano
limite: 3
@CABECALHO@
justificativa: fixture de um caso do conjunto de planos abertos
parada: parar

@TAREFAS@
```
