---
name: <projeto>-qa
description: "Execução de suíte de teste exploratório no <projeto> pelo navegador: pré-condição, navegação, verificação e relatório"
---

<!--
TEMPLATE da skill de QA. Gravar em .claude/skills/<projeto>-qa/SKILL.md.

O frontmatter vem PRIMEIRO, na linha 1, e este comentário depois. Não inverta:
skill cujo arquivo não começa com --- não registra, e não dá erro nenhum.

CONDICIONAL: só instalar se o projeto tiver um MCP de navegador configurado.
Sem isso, esta skill descreve um procedimento impossível. Não instalar é a
resposta certa, não instalar vazia.

Apagar este comentário.
-->

# <Projeto> — QA: execução de teste exploratório

> Setup e sessão: `<onde o arquivo de instrução do runtime descreve o MCP de navegador>`. Nomes de rota e endpoint: skill `<nome-do-projeto>`. Códigos de erro da autorização: `regras.md`.
>
> `<Se algum runtime for cego (modelo sem visão), dizer aqui que ele usa snapshot no lugar de screenshot. Se todos enxergam, apagar esta linha.>`
>
> No OpenCode o Chrome pode vir da config global (`~/.config/opencode/opencode.json`), e lá só `take_snapshot`. Quem executa roteiro de tela é o `navegador` nos dois runtimes; a sessão principal não dirige o navegador.

## Protocolo de execução

Para cada caso da suíte solicitada (`<onde as suítes ficam e em que formato>`):

1. **Ler o caso**: identificador, título, pré-condição, passos, resultado esperado, perfil, risco.
2. **Conferir a pré-condição antes de executar.** O papel da sessão atende o que o caso exige? Se não, `BLOCKED` e siga. Executar mesmo assim produz um `FAIL` que não é falha do sistema, e um relatório com esse erro dentro não serve para decidir nada.
3. **Executar os passos**: navegar, preencher, clicar, e sincronizar antes de ler o resultado. Ler tela antes de a requisição voltar é a segunda fonte de falso `FAIL`.
4. **Verificar**, nesta ordem:
   - **Console primeiro, sempre, antes de assumir PASS.** Erro silencioso de framework é o gerador clássico de falso PASS: a tela parece certa e a aplicação quebrou.
   - Requisições de rede, para confirmar que a chamada certa saiu com os parâmetros certos.
   - Estado da aplicação e elementos visíveis.
5. **Classificar**: `PASS`, `FAIL` (com console e rede como evidência) ou `BLOCKED`.

## Tamanhos de tela

`<celular 390x844x3,mobile,touch e computador 1440x900x1, ou os do projeto>`. Para cada tamanho que o item cita: `emulate` com esse `viewport`, recarregar, conferir o item e rodar o script abaixo. `passa da tela` é `FAIL` naquele tamanho. No fim, `emulate` sem `viewport`.

```js
() => { const d = document.documentElement, L = d.clientWidth; if (d.scrollWidth <= L + 1) return L + 'px: cabe'; const f = [...document.querySelectorAll('body *')].filter(e => e.getBoundingClientRect().right > L + 1).slice(0, 3).map(e => e.tagName.toLowerCase() + (e.id && '#' + e.id)); return L + 'px: passa da tela (' + d.scrollWidth + 'px): ' + f.join(', ') }
```

## Formato do relatório

```
## Relatório: <suíte> | <data>

| Caso | Título | Status | Evidência |
|---|---|---|---|

### Erros encontrados
- <caso>: <o que houve>

Resumo: N PASS | N FAIL | N BLOCKED
```

Evidência é o que se pode conferir depois: código de status, mensagem literal do console, nome do endpoint. "Não funcionou" não é evidência.

## Como classificar o que a API devolveu

O que cada código significa está em `regras.md`. Aqui só o que fazer com ele:

| Recebeu | Classificar |
|---|---|
| `<código de acesso negado por perfil>` | `BLOCKED` se o caso exige perfil que a sessão não tem. Só é `FAIL` se o caso esperava passar |
| `<código de negação por escopo ou validação>` | `FAIL` ou `PASS` conforme o esperado do caso. A mensagem vem da API: transcrever literal |
| 500 | Sempre `FAIL`, mesmo que o caso esperasse erro. 500 nunca é resultado esperado |

`<Outras verificações específicas do projeto: paginação, ordenação server-side, o que costuma quebrar.>`
