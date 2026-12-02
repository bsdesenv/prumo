---
name: spec-e-a-fonte-de-verdade
description: "Produto, regras, convenções e roteamento deste projeto vivem em spec/ no repo, não em memória nem espalhados no arquivo de instrução"
metadata: 
  node_type: memory
  type: project
---

<!--
TEMPLATE. Preencher as lacunas com a instalação real deste projeto, gravar em
~/.claude/projects/<slug-do-projeto>/memory/ e apagar este comentário.

O slug é o caminho absoluto do projeto com as barras viradas em hífen.
Exemplo: /srv/projetos/meu-projeto  ->  -srv-projetos-meu-projeto
-->

Desde `<DATA>` este projeto tem uma pasta `spec/` na raiz, não versionada (ignorada via `.git/info/exclude`), que é a fonte única de contexto: `produto.md`, `regras.md`, `convencoes.md`, `roteamento.md`, `glossario.md`, `estado.md` e `features/<nome>.md`. O índice e a tabela que traduz o vocabulário daqui para o do spec-driven development de mercado estão em `spec/README.md`.

**Why:** `<o que havia antes: arquivo de instrução inchado, regra repetida em N lugares, contexto em memória. Se o projeto nasceu já com spec/, dizer isso em uma linha e seguir.>`

**How to apply:** não recriar em memória o que pertence à `spec/`. Memória fica com preferência de trabalho do usuário e ponteiros como este. Antes de tarefa não trivial, ler `spec/produto.md` e `spec/regras.md`. Se a tarefa mudar ou acrescentar algo que a pasta descreve, parar, perguntar e atualizar depois de aprovado.

Duas coisas que se esquecem: a auditoria de consistência é a skill `spec-analyze`, e o starter kit que replica tudo isso mora **fora do repositório**, em `<CAMINHO_DO_KIT>`. Ver [[planos-em-docs-plans]] e [[executor-nome-modelo-runtime]].
