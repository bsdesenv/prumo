# A vitrine mostra o caminho, não a economia, e a tabela dos runtimes diz o que o código faz

> 01/12/2026 · kit `prumo` · status: concluído em 01/12/2026, o `1/15` não consta do README.md, do `docs/site/index.html` nem da `docs/DOCUMENTACAO.md` (`git grep '1/15'` vazio) e o CHANGELOG.md, v1.0.0, traz a tabela dos runtimes
> Relacionado: [F1 Custo](131126-f1-custo.md), de onde vem o "1/15"; [Medição honesta](011226-4-medicao-honesta.md), que é o que permite voltar a falar de custo; [O escalonamento na prática](011226-5-escalonamento-na-pratica.md).
> Pronto quando: o README e o site não prometem economia com número, o escalonamento aparece como direção, a tabela dos runtimes da seção 17.1 bate com o código linha a linha e as frases que a contradiziam saíram.

## 1. Por quê

- **O único número público de economia é estreito demais para ser vitrine.** O "1/15 do custo" vem de uma rodada só da suíte sintética ([F1, seção 6](131126-f1-custo.md)). A conta se sustenta nessa medição: nas seis tarefas fechadas, US$ 0,543 contra US$ 0,0376, ou 14,4 vezes, pelos resultados por tarefa em `manutencao/avaliacao/sintetico/resultados/`. Mas os valores em dólar que a F1 cita são o total das nove tarefas, e a frase leva ao leitor uma economia geral que uma rodada sintética não prova.
- **A medição em produção ainda não é confiável** ([plano 4](011226-4-medicao-honesta.md)), e o trabalho delegado quase não desce ao leve ([plano 5](011226-5-escalonamento-na-pratica.md)). Até os dois fecharem, um número de economia é uma promessa que o kit não sabe sustentar.
- **O escalonamento é um mecanismo verificável.** O leve recebe o que já está desenhado. O médio só sobe com uma decisão nomeada, e a `trava-pleno` cobra isso nos dois runtimes. A vitrine pode contar isso sem número nenhum.
- **A tabela da seção 17.1 nega duas coisas que o código faz.** O medidor lê o banco do OpenCode, e o plugin do OpenCode chama a mesma `trava-pleno`. A mesma negação se repete em três frases da doc, do README e do site.

## 2. Parte A: a vitrine (`README.md`, `docs/site/index.html`)

Regra: toda frase nova aponta para a peça que a cumpre (coluna "Quem cumpre"). Se nenhuma peça cumpre a frase, ela não entra. Os textos da coluna "Passa a" são propostas, e o texto final sai na execução, conferido contra a peça.

| Onde | Hoje | Passa a | Quem cumpre |
|---|---|---|---|
| `README.md:46`, "A tarefa grande vira um grafo" | "o leve acertou o mesmo que o médio [...] a **1/15 do custo**" | A frase sai. A anterior já descreve o degrau, e ganha: "subir de degrau exige dizer qual decisão fica com o executor" | `roteamento.md`, `trava-pleno` |
| `README.md:65`, seção "O custo à vista" | O rodapé e os medidores como argumento | A seção sai da vitrine. Os comandos ficam na tabela de comandos (`/consumo` e `medir-consumo`) | — |
| `index.html:186`, faixa de números | "1/15 do custo no subagente leve [...]" | "3 degraus de modelo, e subir exige nomear a decisão". A grade continua com 4 itens | `roteamento.md`, `trava-pleno` |
| `index.html:202`, "O caminho de cada tarefa", Execução | "Cada parte vai ao modelo mais barato que a resolve." | "Cada parte vai ao modelo do tamanho dela." | `roteamento.md` |
| `index.html:217`, "Três coisas dão errado", 3º cartão | "A conta cresce sem sintoma" | Uma dor de direção, que também não aparece como erro. Proposta: "Parece pronto e não está": a IA entrega tudo de uma vez, sem prova de que terminou, e o erro aparece depois, em outra tela | o grafo (o campo de prova de cada tarefa), `verificar-plano.sh`, o portão de entrega |
| `index.html:225`, comparativo | "Tudo roda no modelo mais caro → Cada parte desce ao subagente mais barato que a resolve" | "Um modelo só faz do trivial ao difícil → Cada parte vai ao degrau do tamanho dela, e subir exige nomear a decisão" | `roteamento.md`, `trava-pleno` |
| `index.html:227`, comparativo | "O custo só aparece no fim do mês → O rodapé mostra [...]" | "'Pronto' sem prova → cada parte declara o comando que prova que ficou pronta". Conferir na seção 11 da doc em que momento o portão roda antes de escrever | o grafo, o portão de entrega |
| `index.html:345` a `350`, seção do grafo | O título "Cada parte desce ao degrau mais barato", as barras "pleno 15× / mecanico 1×" e a nota do 1/15 | O título vira "Cada parte vai ao degrau do tamanho dela". As barras saem, junto com o CSS que só elas usam. A nota passa a dizer a regra: sem a decisão nomeada, a trava devolve a tarefa ao leve | `trava-pleno` |
| `README.md:221` e `index.html:394`, "Funciona com GPT ou Gemini?" | "Os avisos, o rodapé de custo e os medidores são do Claude Code" | Segue a tabela da Parte B. O README aponta para a seção 17.1 | Parte B |

**O que fica:** os nomes dos módulos do instalador (`custo`, `rodapé`), o guia de comandos e a tela simulada do instalador. Isso é produto, não promessa.

## 3. Parte B: a tabela (`docs/DOCUMENTACAO.md`)

A tabela da seção 17.1 passa a ser esta. A coluna "Onde se confere" é a prova de cada linha. Na execução, cada linha é conferida com `grep -n` antes de ser escrita, e a coluna sai do texto final.

| | Claude Code | OpenCode 1.x | Gemini CLI, Codex | Onde se confere |
|---|---|---|---|---|
| A `spec/`, o processo e as skills | Sim | Sim | Só como texto, se o agente ler o arquivo de instrução | 17.1 atual |
| Subagentes por degrau | `mecanico`, `pleno`, `levantamento` e `navegador` (condicional) | `mecanico`, `pleno` e `navegador` (condicional); a leitura fica com o `explore`, declarado no `opencode.json` | Não | `pecas/claude/agents/`, `pecas/opencode/agents/`, seção 9 |
| A sessão principal | O degrau forte, que delega a execução | O degrau médio, com o `small_model` no leve e a compactação pelo bloco `compaction` | — | `roteamento.md`, seção 9 |
| Trava de comando destrutivo | Hook `safety-net` | Plugin, que também barra ler e gravar arquivo intocável (`read`, `edit`, `write`, `apply_patch`) | Não | `pecas/opencode/plugins/safety-net.js` (cabeçalho) |
| `pleno` sem decisão desviado ao `mecanico` | Hook `trava-pleno` | O plugin chama a mesma `trava-pleno`; o `permission.task` barra subir de degrau | Não | `safety-net.js` (cabeçalho e o ramo `task`), `pecas/opencode/agents/pleno.md` |
| Travas de commit e de push | Sim | Sim | Sim: são do git | seção 10.2 |
| Verificadores e portão de entrega | Por comando, e o do plano também pelo hook `aviso-plano` | Por comando | Por comando | seções 10 e 11 |
| Medidor de consumo, por comando | Sim | Sim: lê o banco do OpenCode | Não | `pecas/claude/medir-consumo.py` (docstring) |
| Medição diária e parecer automático | Sim (`aviso-consumo`) | Não | Não | seção 10, "O que roda em cada momento" |
| Avisos ao modelo e ao usuário | Sim | Não. O `aviso-lote` não tem como existir lá, porque o plugin não recebe o id da resposta | Não | seção 10 |
| Rodapé de contexto e custo, memória | Sim | Não | Não | 17.1 atual |
| Proteções de cache | Sim | O OpenCode cacheia por prefixo; o kit mantém o `AGENTS.md` estável | — | seção 13, "O cache de contexto" |
| Versão | 2.1.295 ou mais nova, para a trava que falha barrar | Só a 1.x: na 2.x o plugin não carrega e nada avisa | — | seções 5.1 e 10 |

Frases que mudam junto com a tabela:

- `DOCUMENTACAO.md:171`: "os avisos, o rodapé e os medidores são só do Claude Code" passa a dizer que o medidor por comando mede os dois runtimes.
- `DOCUMENTACAO.md:651`: além do `permission.task`, o plugin chama a `trava-pleno`, como a linha 626 já diz. Hoje a doc se contradiz entre as duas linhas. Os medidores saem da lista do que é só do Claude Code, e a medição automática fica.
- `F1 Custo`, seção 6: a frase do 1/15 passa a citar a soma das seis tarefas (US$ 0,543 contra US$ 0,0376) no lugar do total das nove.

## 4. Execução

As duas partes rodam em série, numa sessão só, porque o README é tocado pelas duas. São dois commits:

1. `docs: a tabela dos runtimes diz o que o código faz` (Parte B, e a pergunta do README e do site).
2. `docs(site): a vitrine mostra o caminho, não a economia` (Parte A).

Provas:

- `grep -nE "1/15|mais barato|fim do mês" README.md docs/site/index.html` volta vazio.
- `grep -n "medidores são" README.md docs/DOCUMENTACAO.md docs/site/index.html` volta vazio, ou só com a frase nova.
- Na Parte B, cada linha da tabela tem a sua conferência anotada na mensagem do commit.
- `sh testar.sh` verde, e o verificador de documentação do kit também.
- O site é aberto no navegador, em largura de desktop e de celular: a faixa de números continua com 4 itens e a seção do grafo não deixa buraco onde estavam as barras.

## 5. Fora deste plano

- Voltar a falar de economia com número. Isso depende do plano 4 fechado e do plano 5 explicar para onde vai o trabalho delegado.
- A demonstração gravada. O site e o README recebem o resultado quando ele existir. Como ele é produzido não é assunto do kit.
- O nome do kit.
