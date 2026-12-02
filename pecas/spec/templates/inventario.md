---
name: <nome-do-projeto>
description: "Inventário do <projeto>: onde fica cada <endpoint, model, componente, rota, o que o stack tiver>. Usar para achar o nome exato de algo. Regra e domínio não estão aqui, estão em spec/."
---

<!--
TEMPLATE da skill de inventário. Gera TRÊS arquivos, não um:

  .claude/skills/<projeto>/SKILL.md                 <- a PARTE 1 abaixo
  .claude/skills/<projeto>/references/backend.md    <- a PARTE 2
  .claude/skills/<projeto>/references/frontend.md   <- a PARTE 3

POR QUE TRÊS. Inventário em arquivo único cobra a lista inteira para responder uma pergunta de uma
camada só. Num projeto real eram 16KB, dos quais 2/3 eram endpoint de backend, cobrados também de
quem só queria o nome de um componente. Dividido, tarefa de backend não paga a lista do front, e
pergunta que um grep responde não paga nada. A redução medida no SKILL.md foi de 76%.

O frontmatter vem PRIMEIRO, na linha 1, e este comentário depois. Não inverta: skill cujo arquivo
não começa com --- não registra, e não dá erro nenhum. Ela simplesmente não existe, e você
descobre semanas depois. As referências não levam frontmatter: são arquivos comuns.

DUAS REGRAS QUE NÃO SE NEGOCIAM, porque a checagem 3 do spec-analyze e o
spec/_fontes/verificar-inventario.sh dependem delas:

1. NOME LITERAL, UM POR LINHA, ENTRE ASPAS OU CRASE.
   Nada de comprimir família em `foo_index/cadastrar/editar` nem em `foo_*`.
   A auditoria casa nome exato contra o código. Notação comprimida faz dezenas de itens darem
   falso positivo de uma vez, e auditoria com falso positivo é auditoria ignorada.

2. ZERO AFIRMAÇÃO SOBRE DOMÍNIO, REGRA OU COMPORTAMENTO.
   Este arquivo responde "onde fica", nunca "o que é" nem "o que pode".
   Se você está escrevendo o que um controller faz, pare: isso é produto.md.

Apagar as seções que não se aplicam ao stack. Apagar este comentário.
-->

# PARTE 1 — `SKILL.md`

# <Projeto> — Inventário

> **Isto é um índice de nomes, não uma descrição do sistema.** Responde "onde fica", nunca "o que é" nem "o que pode".
>
> | Pergunta | Onde |
> |---|---|
> | O que o sistema é, quais módulos, quais entidades, qual stack | `spec/produto.md` |
> | O que é proibido, como funciona a autorização | `spec/regras.md` |
> | Como se escreve código aqui | `spec/convencoes.md` |

## Carga sob demanda

Este arquivo tem o que **não** se descobre por comando: o mapa de classe para módulo e o agrupamento por área do domínio. O resto mora em referência e só se lê quando a pergunta for daquela camada.

| Preciso de | Leia |
|---|---|
| `<middleware, validação, endpoint de API>` | `references/backend.md` |
| `<componente, estado, rota do front>` | `references/frontend.md` |

**Antes de ler a referência, considere derivar do código.** É mais barato e nunca está velho:

| Pergunta | Comando |
|---|---|
| Que rotas existem | `<comando de listagem de rotas do framework>` |
| Que classes existem | `<ls dos diretórios de classe>` |
| Que componentes existem | `<find do diretório do front>` |
| Que colunas uma tabela tem | `<MCP de schema, se houver>` |

**Envelhece a cada commit.** Em qualquer divergência **o código manda**. Para medir o quanto envelheceu, rodar `sh spec/_fontes/verificar-inventario.sh`, que confronta cada nome citado aqui e nas referências com o disco. A skill `spec-analyze` o chama na checagem 3.

---

## 1. Controllers (`<caminho>`)

Índice `controller → módulo`. O que cada módulo faz está na tabela de Módulos de `spec/produto.md`, não aqui.

| Controller | Módulo em `produto.md` |
|---|---|
| `<Classe>` | `<nome exato da linha em produto.md>` |

## 2. Models (`<caminho>`)

Índice de arquivo, **não** enumeração de entidades. A enumeração é a tabela de Entidades de `spec/produto.md`, e é ela que manda.

**Model de entidade** (a linha correspondente está em `produto.md`, com tabela e prefixo de coluna):
`<lista>`

**Model de apoio** (registra o que aconteceu, não governa comportamento, e por isso fica fora de `produto.md`):
`<lista, cada um com sua tabela>`

O teste para classificar: apague a tabela mentalmente e pergunte se o sistema se comporta diferente. Se sim, é entidade.

---

# PARTE 2 — `references/backend.md`

# Backend: <middleware, validação e rotas de API>

> Referência da skill `<projeto>`. Ler só quando a pergunta for de backend, e só depois de tentar
> derivar do código, que é mais barato e nunca está velho.
> Em divergência **o código manda**: `<arquivo de rotas do backend>`.

---

## 3. Middleware e validação (`<caminho>`)

O que já estiver descrito em `spec/regras.md` vira uma linha apontando para lá. Só o que a spec não cobre entra em tabela.

## 4. Rotas de API (`<arquivo>`)

Agrupar por domínio. Nome de endpoint literal.

---

# PARTE 3 — `references/frontend.md`

# Frontend: <estado, componentes e rotas>

> Referência da skill `<projeto>`. Ler só quando a pergunta for de front, e só depois de tentar
> derivar do código.
> Em divergência **o código manda**: `<arquivo de rotas do front>`.

---

## 5. Estado do front (`<caminho de store, se houver>`)

## 6. Bootstrap e serviços (`<caminho>`)

## 7. Componentes ou views (`<caminho>`)

## 8. Rotas do front (`<arquivo>`)

> **Nome de rota entre aspas simples e por extenso, um por linha.** Ver a regra 1 no topo do template.

Se o roteador tiver **rota comentada**, listar em seção própria ao final, com "não existem" no título. A checagem 2 do `spec-analyze` ignora linha comentada, o `verificar-inventario.sh` recorta a seção inteira ao comparar, e ela evita que alguém reintroduza a rota achando que faltava.

---

**Sem seção que só aponta para outro arquivo.** A versão anterior deste template tinha duas (uma para diretórios não citados, outra para prefixo de tabela) que existiam só para dizer "isso está em `produto.md`". Isso é uma linha no cabeçalho, não uma seção. **Sem contagem de arquivo** também: número envelhece em silêncio.
