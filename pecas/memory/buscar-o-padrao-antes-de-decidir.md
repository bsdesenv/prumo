---
name: buscar-o-padrao-antes-de-decidir
description: "Nunca inventar convenção — buscar a doc oficial do framework do projeto e o que sêniores fazem, antes de escolher onde um arquivo mora ou como algo se configura"
metadata:
  type: feedback
---

Antes de decidir onde um arquivo novo mora, como uma ferramenta se configura ou qual é o "jeito
certo" de algo, **buscar a documentação oficial e o padrão de mercado**. Não deduzir de memória nem
adaptar de cabeça. Quando o projeto tem framework, a convenção **desse** framework manda; a de
outro framework do mesmo ecossistema não serve como substituta.

**Why:** num projeto real, testes de front foram parar na pasta que o ecossistema usa por analogia,
não na que o framework do projeto publica — que ainda vinha com extensão oficial trazendo config e
plugin de teste prontos. O config próprio e os stubs escritos à mão já existiam, prontos e
melhores. A frase que fechou o assunto: "a gente não precisa inventar nada, existem padrões para
tudo".

**How to apply:** buscar a doc oficial (MCP de documentação do stack, ou a doc na web) antes de
criar arquivo em lugar novo ou escrever configuração. Se a doc não publica o template, ler a fonte
oficial pública, nunca a dependência baixada dentro do projeto, que a regra de arquivos intocáveis
proíbe. Preferir sempre a extensão ou preset oficial a um config próprio equivalente. Vale também a
tabela "Onde vai cada arquivo novo" de `spec/convencoes-processo.md`: arquivo que não se encaixa em
nenhuma linha significa que **falta uma linha** — parar, perguntar e acrescentar antes de criar.
Ver [[spec-e-a-fonte-de-verdade]].
