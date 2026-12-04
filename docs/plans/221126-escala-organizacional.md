# Escala organizacional: o que é do kit, o que é da plataforma e onde entra o GraphRAG

> 22/11/2026 · kit `prumo` · status: proposto em 04/12/2026, a etapa 0 vem depois da etapa A do contexto de time, que segue proposta, e a `DOCUMENTACAO` não cita GraphRAG
> Estudo de engenharia de IA e plano de arquitetura de referência. Para quem trabalha sozinho, não
> muda nada: toda peça de organização entra por sinal. A etapa 0 (doc e medida) vem depois da etapa A
> do [plano de contexto de time](221126-contexto-de-time.md); as etapas 1 e 2 só com alvo, pelos
> gatilhos da seção 7. Pronto quando: a DOCUMENTACAO diz, com as fontes, o que é do kit e o que é da
> plataforma numa organização com muitos serviços, e qual técnica serve a cada parte do problema; e o
> kit mede, num projeto real, como o agente acha o contexto, para que toda ferramenta nova de
> recuperação (índice, grafo, GraphRAG) entre pelo número, não pela promessa. Versão: a etapa 0 entra
> na próxima minor; as etapas 1 e 2 ganham versão própria quando o alvo aparecer.

## 1. A pergunta e a resposta curta

**A pergunta.** O kit atende o dev solo. Numa organização com muitos microsserviços e padrões
compartilhados, outras técnicas seriam melhores: GraphRAG, grafo de código, índice semântico,
catálogo de serviços? Vale particionar?

**A resposta.** Vale particionar, mas por **camada de responsabilidade**, sem trocar o kit. O que se
chama de "contexto" são sete problemas diferentes, e cada um tem uma técnica com evidência melhor. O
kit é a melhor resposta para a camada do repositório e continua sendo. Numa organização grande,
aparecem camadas que não são dele (catálogo, contratos, política de CI, busca entre repositórios e
conhecimento não estruturado), e o kit se **liga** a elas, nunca as reimplementa. O GraphRAG tem lugar
em uma só: perguntas globais sobre um corpus grande e não estruturado. Não serve para código, nem para
regra, nem como memória de decisão.

## 2. Sete problemas, sete técnicas

| Problema | Técnica com melhor evidência | Evidência (ver Fontes) | Dono |
|---|---|---|---|
| O que **não** pode ser feito | Checagem executável: trava, verificador, política no CI, teste de contrato | Instrução em texto é violada; a checagem derivada dela chega a 88,3% de conformidade, contra 67,0% do texto (ContextCov). Regra escrita não mudou o comportamento, e a checagem barrou a falha em toda rodada (Lessons Outlive) | Repositório (kit) e CI da organização |
| O que o agente não adivinha | Instrução curta e curada, com escopo por caminho | Arquivo de contexto serve para prática fora do padrão, e visão geral não ajuda (Evaluating AGENTS.md); menos de 200 linhas por arquivo (Claude Code) | Repositório (kit); o padrão da organização chega por pacote ou template |
| Por que e para quê: intenção, critério, decisão, estado | Doc versionada no repositório a que se aplica | ADR fica no repositório do código a que se aplica (Fowler) | Repositório (kit) |
| Navegar no código de um repositório | Busca agêntica (grep, glob, leitura), mais LSP | Sem índice para manter (Anthropic); estrutura sofisticada dá ganho marginal (ContextBench); o ganho de ferramenta estruturada cai com o tamanho do modelo (estudo pré-registrado) | Agente: nada a construir |
| Quem é dono de quê, quem consome qual API | Catálogo declarado e contratos versionados, lidos pelo agente por MCP | Catálogo consultável por Claude, Cursor e Copilot via MCP (Backstage); plataforma interna de qualidade se correlaciona com o valor da IA (DORA 2025); quebra de contrato barrada no servidor (buf) | Plataforma |
| Código de outros repositórios | Busca de código da plataforma, por MCP, somente leitura | Busca entre projetos sem clone local (GitHub); o ganho da busca entre repositórios é "limited and uneven" (BeyondSWE) | Plataforma: comprar, não construir |
| Perguntas globais sobre muito texto não estruturado (incidentes, postmortems, discussões de RFC) | RAG; GraphRAG só se medir melhor com o mesmo orçamento | O GraphRAG ganha em sensemaking global, perde em fato simples e custa de 44 a 377 vezes mais tokens por pergunta (seção 3) | Plataforma ou time de conhecimento, opcional |

A memória pessoal fica pessoal, e o caminho dela até o time é o do plano de contexto de time.

## 3. GraphRAG, a fundo

**Como funciona.** Um LLM lê o corpus em trechos e extrai entidades e relações. Um algoritmo agrupa o
grafo em comunidades, e o LLM resume cada uma. Na pergunta, a busca local parte das entidades, e a
global junta os resumos das comunidades. As variantes cortam custo por lados diferentes: o LightRAG
junta grafo e vetores e atualiza aos poucos; o HippoRAG 2 usa o grafo como memória associativa, com
consulta barata; o LazyGraphRAG adia o trabalho do LLM para a hora da pergunta (os números dele são só
do fornecedor, e a página não abriu para conferência).

**Onde ganha.**

- Sensemaking global sobre corpus na faixa de 1 milhão de tokens: respostas mais abrangentes e mais
  diversas que as do RAG convencional (o artigo original).
- Raciocínio complexo e sumarização: acurácia de 50,9 e 64,4 do GraphRAG contra 42,9 e 51,3 do RAG. O
  HippoRAG 2 chega a 53,4 e 64,1 (GraphRAG-Bench).

**Onde perde ou empata.**

- Fato simples: RAG 60,9 e GraphRAG 49,3 (GraphRAG-Bench). Os métodos com grafo caem "considerably
  below standard RAG" em memória factual básica (HippoRAG 2).
- Com o mesmo orçamento de tokens, o ganho em várias etapas some: RAG 71,01 contra GraphRAG 71,17 no
  MultiHop-RAG. A versão por comunidades recupera 9.770 tokens por pergunta, contra 3.631 do RAG (RAG
  vs. GraphRAG).

**Quanto custa.**

- Por pergunta, em média: RAG 879 tokens; GraphRAG local 38.707; global 331.375; HippoRAG 2 1.008
  (GraphRAG-Bench).
- Indexação: 281 minutos para o corpus de podcast do artigo original; 35 minutos e 4.000 chamadas de
  LLM por livro didático (estudo em sala de aula). O repositório oficial avisa que indexar "can be an
  expensive operation" e que o projeto é uma "demonstration", sem suporte oficial da Microsoft.
- Em código: o grafo extraído por LLM pulou 377 de 1.210 arquivos de um repositório. Em outro
  trabalho, custou $6,80, contra $0,317 do grafo derivado da árvore sintática e $0,149 sem grafo (AST
  contra LLM).

**Modos de falha.** Extração incompleta e silenciosa (arquivo pulado, aresta errada); normalização de
entidades, que é a maior parte do trabalho; reindexação cara a cada mudança da fonte; e contexto velho,
que puxa o modelo para um estado do repositório que não existe mais (estudo de contexto velho).

**Veredito.**

1. **Não serve para código.** Grafo de código bom é derivado da árvore sintática, de forma
   determinística. Mesmo ele perde para a exploração de arquivos em qualidade (83% contra 92%), embora
   gaste dez vezes menos tokens (Codebase-Memory).
2. **Não serve para regra.** Regra que importa é checagem (seção 2).
3. **Não serve como memória de decisão de arquitetura.** Nenhum estudo o avaliou nisso. A decisão mora
   em doc versionada, e os IDs da spec já são arestas determinísticas.
4. **Pode servir para perguntas globais sobre um corpus grande e não estruturado da organização,** se
   medir melhor que o RAG com o mesmo orçamento, nas perguntas reais do time. É o teste que o próprio
   fornecedor de banco de grafos recomenda: "If GraphRAG doesn't move those numbers, the added
   complexity of modeling and maintaining a graph isn't worth it" (Neo4j).

## 4. A arquitetura em camadas

| Camada | Responde | Fonte da verdade | Como o agente chega | Papel do kit |
|---|---|---|---|---|
| 1. Repositório | Regras, convenções, intenção, estado e planos deste serviço | `spec/`, `docs/plans/`, `AGENTS.md`, travas e verificadores | Arquivo de instrução e leitura proporcional | **Dono** |
| 2. Padrões da organização | Regras e convenções que valem para todo serviço | Repositório da organização, versionado e com dono | Pacote copiado para cada repositório e reconciliado na atualização; política no CI | Consome e reconcilia; nunca edita localmente |
| 3. Catálogo | Dono, sistema, APIs providas e consumidas, dependências | Catálogo declarado (por exemplo, o `catalog-info.yaml` do Backstage) | MCP de leitura | Aponta, sem duplicar |
| 4. Contratos | A forma de cada API e de cada evento | OpenAPI, protobuf, AsyncAPI e testes de contrato | Arquivo no repositório e checagem de quebra no CI | Aponta e roda a checagem por sinal |
| 5. Busca entre repositórios | Onde está o código de outro serviço | Índice da plataforma, derivado do código | MCP de leitura | Configura por sinal |
| 6. Conhecimento não estruturado | O que a organização já aprendeu (incidentes, RFCs) | Os documentos originais | MCP de leitura sobre RAG ou GraphRAG | Nada além de medir |
| 7. Memória pessoal | O que um dev aprendeu | A memória da máquina | Automática | Promoção por PR |

**Precedência escrita, não deixada ao modelo.** No Claude Code, quando duas instruções conflitam,
"Claude may follow either one". Por isso, regra da organização que é "deve" vive como checagem no CI,
onde não há conflito de texto. Na orientação em texto, o repositório pode acrescentar ou apertar, nunca
afrouxar. E o `spec-analyze` acusa contradição entre as camadas 1 e 2.

## 5. Decisões

1. **O kit continua sendo a camada do repositório e não vira plataforma.** Ele não constrói catálogo,
   índice, grafo nem GraphRAG.
2. **A fonte da verdade é declarada e versionada; índice e grafo são derivados, somente leitura e
   reconstruíveis.** Nada é editado direto num índice. Grafo, se houver, sai de dado declarado
   (catálogo, contrato, IDs da spec, árvore sintática), não de extração por LLM.
3. **Regra que importa vira checagem onde ela vale.** No repositório, é verificador ou trava do kit;
   entre serviços, é workflow reutilizável, política no CI ou teste de contrato da organização. Texto
   fica para orientação.
4. **O padrão da organização chega como pacote versionado, reconciliado e revisável em diff.** O
   mecanismo é o da atualização do kit: a cópia no repositório é reconhecida pelo histórico, e a edição
   local de peça da organização vira `fork`, que o `atualizar.py` já para. Regra que existe só no painel
   de uma ferramenta, sem diff nem rollback, não serve. O template de serviço novo nasce com o kit
   instalado. No Claude Code, plugin e configuração gerenciada podem ser um canal a mais, decidido no
   piloto: o usuário não os sobrescreve, mas não há segmentação por grupo dentro de uma mesma
   configuração.
5. **Na recuperação de código, a busca agêntica é o padrão, e o resto entra pela medida.** LSP, busca
   estruturada por MCP, índice semântico e grafo de código só entram se a medida da etapa 0 mostrar
   ganho de acerto ou de custo no modelo e nos repositórios da organização. O ganho medido até hoje se
   concentra em modelo pequeno e em dependência oculta, e muitas vezes o agente nem chama a ferramenta:
   em 58% das rodadas com o grafo disponível, não houve nenhuma chamada (CodeCompass).
6. **GraphRAG só na camada 6,** com dono na plataforma, somente leitura por MCP, e só se vencer o RAG
   com o mesmo orçamento de tokens, nas perguntas reais.
7. **Tudo o que é de organização entra por sinal.** Quem trabalha sozinho não recebe nenhuma peça deste
   plano, só a doc e, se quiser, a medida.

## 6. O que muda para o dev solo

Nada. A camada 1 é o kit de hoje, com os planos já propostos. A etapa 0 só acrescenta doc e uma medida
opcional de como o agente acha o contexto, útil também para quem trabalha sozinho: num benchmark, as
trajetórias dos agentes não tocaram nenhum dos arquivos certos em 27% a 35% das amostras (Agent
Retrieval Bench).

## 7. Entregas e gatilhos

**Etapa 0, sem alvo: doc e medida**

| # | Entrega | Prova |
|---|---|---|
| 0.1 | DOCUMENTACAO, seção nova "Escala: o kit e a plataforma", com as seções 2 a 4 deste plano e as fontes; no README, uma linha que aponta para ela | `verificar-links.py` verde; leitura por alguém que não acompanhou este estudo |
| 0.2 | Suíte de recuperação no `avaliacao`: perguntas de contexto com os arquivos certos, tiradas de commits reais. Mede acerto, tokens, custo e se a ferramenta foi chamada, e registra o orçamento de tokens de cada braço | `avaliar.py conferir` aprova a referência e reprova o vazio; uma rodada de linha de base (busca agêntica) num projeto real, com o número anotado neste plano |

**Etapa 1, gatilho: uma organização com vários serviços adota o kit**

| # | Entrega | Prova |
|---|---|---|
| 1.1 | Camada de padrões da organização: o kit instala e reconcilia um pacote de regras, verificadores e workflow de CI vindo do repositório da organização, como peça `core` | `atualizar.test.py`: pacote novo entra; versão antiga é trocada; edição local vira `fork` e para o grupo |
| 1.2 | Precedência: regra do repositório que afrouxa regra da organização é acusada pelo `spec-analyze` | Fixture com uma contradição plantada |
| 1.3 | Ponteiros para o catálogo e para os contratos no `produto.md`, no lugar de copiar dono, dependências e endpoints | Leitura; o `spec-analyze` acusa spec que contradiz o catálogo |
| 1.4 | Checagem de quebra de contrato no portão, por sinal: o repositório tem OpenAPI, protobuf ou teste de contrato | Experimento do CI: contrato quebrado barra; repositório sem contrato não recebe a etapa |
| 1.5 | Modelo de configuração de MCP de leitura para o catálogo e para a busca de código, por sinal | `medir-mcp.py` antes e depois; a suíte 0.2 com e sem |
| 1.6 | Canal de distribuição no Claude Code por plugin e configuração gerenciada, ao lado da atualização | Piloto: dois repositórios da organização recebem a mesma versão pelos dois caminhos |

**Etapa 2, gatilho: a medida mostra ganho**

| # | Entrega | Gatilho e prova |
|---|---|---|
| 2.1 | LSP, busca estruturada ou índice semântico no ambiente instalado | A suíte 0.2 mostra mais acerto, ou o mesmo acerto com menos tokens, no modelo e nos repositórios da organização |
| 2.2 | GraphRAG, ou HippoRAG 2, sobre o corpus não estruturado da organização, a cargo da plataforma | Corpus grande, perguntas globais frequentes e vitória sobre o RAG com o mesmo orçamento, nas perguntas reais; custo de indexação e de reindexação orçado antes |

## 8. Regras que valem para todas as etapas

- Mudança que mexe na instrução do agente passa pela avaliação, com o custo aprovado antes (decisão 9
  do [programa](191126-programa-kit-compartilhavel.md)).
- Mecanismo testado antes de texto, nos dois runtimes; o que só um deles suporta fica dito.
- Toda régua nova é provada por mutação: desligada, ela deixa o harness vermelho.
- Toda peça passa pelo `COMO-REPLICAR` e pelo `ATUALIZAR`, e só fica pronta depois de simular uma
  instalação nova e uma atualização.
- Peça sem alvo não se instala.
- Número de fornecedor não decide nada sozinho: a decisão sai da medida no kit.

## 9. Fora do escopo

- Construir catálogo, índice vetorial, grafo de código ou GraphRAG dentro do kit.
- GraphRAG sobre código, regras ou decisões.
- Wiki gerada por LLM como fonte da verdade.
- Regra que existe só no painel de uma ferramenta.
- Repositório central com os ADRs de todos os serviços. A decisão fica no repositório a que se
  aplica, e só a transversal sobe, como regra no pacote da organização, com dono.

## 10. Riscos

- **O kit virar plataforma.** A decisão 1 e a seção 9 cortam isso: toda entrega de organização liga,
  não constrói.
- **Pacote da organização em conflito com regra do repositório.** A precedência da seção 4, com a
  checagem da entrega 1.2.
- **MCP que incha o contexto.** Cada um entra medido (`medir-mcp.py` e suíte 0.2), como o kit já faz.
- **Ficar preso a um fornecedor de busca ou de catálogo.** O kit só fala MCP de leitura e aponta
  arquivo declarado; trocar de fornecedor não muda a spec.
- **Evidência frágil.** Boa parte é preprint de 2026, com amostra pequena, e parte é número de
  fornecedor. Nenhuma decisão das etapas 1 e 2 sai sem a medida da etapa 0.

## 11. Rollback

- Kit: `git revert` dos commits.
- Projeto: cada peça de organização sai pelo sinal, e a camada 1 continua inteira sem elas.

## Fontes

Conferidas em 22/11/2026, no resumo do arXiv, no texto completo ou na página. Número que não se achou
no texto ficou de fora.

**GraphRAG**

- From Local to Global: A Graph RAG Approach to Query-Focused Summarization (arXiv, 24/04/2024, v2 de
  19/02/2025): https://arxiv.org/abs/2404.16130
- RAG vs. GraphRAG: A Systematic Evaluation and Key Insights (arXiv, 17/02/2025, v4 de 07/11/2026):
  https://arxiv.org/abs/2502.11371
- When to use Graphs in RAG, o GraphRAG-Bench (arXiv, 06/06/2025, v3 de 22/02/2026), tabela 2 e custo
  por pergunta: https://arxiv.org/abs/2506.05690
- From RAG to Memory: Non-Parametric Continual Learning for Large Language Models, o HippoRAG 2
  (arXiv, 20/02/2025, v2 de 19/06/2025): https://arxiv.org/abs/2502.14802
- Reliable Graph-RAG for Codebases: AST-Derived Graphs vs LLM-Extracted Knowledge Graphs (arXiv,
  13/01/2026): https://arxiv.org/abs/2601.08773
- Aligning LLMs for the Classroom with Knowledge-Based Retrieval (arXiv, 09/09/2025):
  https://arxiv.org/abs/2509.07846
- Repositório do Microsoft GraphRAG: https://github.com/microsoft/graphrag
- Neo4j, Vector RAG vs GraphRAG: https://neo4j.com/blog/agentic-ai/vector-rag-vs-graphrag/

**Contexto de código**

- Anthropic, How Claude Code works in large codebases (14/05/2026):
  https://claude.com/blog/how-claude-code-works-in-large-codebases-best-practices-and-where-to-start
- Cursor, busca semântica (06/11/2025): https://cursor.com/blog/semsearch
- GitHub, Copilot com busca semântica (17/03/2026):
  https://github.blog/changelog/2026-03-17-copilot-coding-agent-works-faster-with-semantic-code-search/
- GitHub, busca entre projetos (28/10/2026):
  https://github.blog/changelog/2026-10-28-github-intelligence-puts-your-code-context-and-history-to-work
- How Much Do Structural Tools Help Small Coding Agents?, estudo pré-registrado (arXiv, 25/10/2026,
  v2 de 09/11/2026): https://arxiv.org/abs/2610.33958
- ContextBench (arXiv, 05/02/2026, v3 de 11/02/2026): https://arxiv.org/abs/2602.05892
- Agent Retrieval Bench (arXiv, 27/07/2026): https://arxiv.org/abs/2607.24882
- Embeddings vs. Grep: Rethinking the Dense Advantage in Code Search (arXiv, 16/11/2026):
  https://arxiv.org/abs/2611.20455
- CodeCompass (arXiv, 23/02/2026): https://arxiv.org/abs/2602.20048
- Codebase-Memory (arXiv, 28/03/2026): https://arxiv.org/abs/2603.27277
- When Retrieval Hurts Code Completion: A Diagnostic Study of Stale Repository Context (arXiv,
  14/05/2026): https://arxiv.org/abs/2605.14478
- BeyondSWE (arXiv, 03/03/2026, v2 de 26/05/2026): https://arxiv.org/abs/2603.03194

**Organização**

- ContextCov: Deriving and Enforcing Executable Constraints from Agent Instruction Files (arXiv,
  28/02/2026, v2 de 04/05/2026): https://arxiv.org/abs/2603.00822
- Lessons Outlive Their Failures (arXiv, 23/10/2026): https://arxiv.org/abs/2610.32578
- Evaluating AGENTS.md (arXiv, 12/02/2026, v3 de 29/09/2026): https://arxiv.org/abs/2602.11988
- Backstage, IA e catálogo: https://backstage.io/docs/ai/ e
  https://backstage.io/docs/ai/ai-in-the-catalog
- GitHub, instruções de organização do Copilot (02/04/2026):
  https://github.blog/changelog/2026-04-02-copilot-organization-custom-instructions-are-generally-available/
- Claude Code, memória (tamanho e conflito de instruções): https://code.claude.com/docs/en/memory
- Claude Code, plugins na organização: https://code.claude.com/docs/en/plugins/org
- DORA 2025 (23/09/2025):
  https://cloud.google.com/blog/products/ai-machine-learning/announcing-the-2025-dora-report e
  https://cloud.google.com/blog/products/ai-machine-learning/introducing-doras-inaugural-ai-capabilities-model
- CNCF, Platform Engineering Maturity Model:
  https://tag-app-delivery.cncf.io/whitepapers/platform-eng-maturity-model/
- Martin Fowler, Architecture Decision Record (24/03/2026):
  https://martinfowler.com/bliki/ArchitectureDecisionRecord.html
- buf, detecção de quebra de contrato: https://buf.build/docs/breaking/
- GitHub Actions, workflows reutilizáveis:
  https://docs.github.com/en/actions/concepts/workflows-and-actions/reusing-workflow-configurations
- Thoughtworks Radar, curated shared instructions for software teams (Adopt, abr/2026):
  https://www.thoughtworks.com/radar/techniques/curated-shared-instructions-for-software-teams
