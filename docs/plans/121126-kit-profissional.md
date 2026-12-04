# Programa kit profissional: versão, módulos, processo enxuto e loop

> **Substituído em 12/11/2026 por [121126-programa-revisado.md](121126-programa-revisado.md).** O que segue é histórico da sessão.
>
> 12/11/2026 · kit `prumo` · status: absorvido em 12/11/2026 pelo [121126-programa-revisado](121126-programa-revisado.md), que o substitui (aviso acima e linha 4 do programa)
> Substitui as recomendações de [121126-avaliacao-macro.md](121126-avaliacao-macro.md). Este
> documento incorpora as colocações do usuário, a medição de 30 dias do projeto de origem e as
> fontes da seção 11.

## 1. As colocações do usuário, avaliadas

| Colocação | Veredito | Ajuste |
|---|---|---|
| Versionar a camada de IA vira uma pergunta na instalação | **Certo** | Três modos em vez de dois, e a resposta vira configuração que as travas leem (3.4). Com o plugin, a parte da camada que mora no projeto encolhe |
| Plugin versionado, com aviso de atualização | **Certo**: é o padrão atual | O plugin resolve a máquina. A instância (spec, settings, hooks de git) precisa de **migrações versionadas**, senão o `ATUALIZAR` de 51 KB continua existindo (3.3) |
| Enxugar ao máximo | **Certo**, e as fontes confirmam | Enxugar com régua mecânica e eval, senão o texto volta a crescer. A prova de que texto sozinho não muda comportamento: a regra "Lote" é a número 1 do `CLAUDE.md`, e mesmo assim 80% das respostas violam o lote (seção 2) |
| O grafo distribui a tarefa entre modelos para economizar | **A premissa está certa**: planejar no forte e executar no barato é o que fazem o *advisor strategy* da Anthropic e o `opusplan` | A medição mostra que **isso não acontece**: o Haiku quase não escreve código, e o Sonnet (`pleno`) virou o executor, com 38% do custo (seção 2). O grafo também acopla três funções que podem se separar (4.1) |
| Responsabilidades | De acordo | Ganha empacotamento nativo: plugin com `dependencies` (3.1) |
| Loop engineering | De acordo | Vira a fase F5, medida pelo retrabalho |

## 2. O que a medição mostra

A fonte é o projeto de origem, nos últimos 30 dias, medido pelo `medir-consumo.py`.

| Medida | Valor |
|---|---|
| Custo e entregas | US$ 126,12 em 3.964 chamadas e 16 entregas: **US$ 7,88 por entrega** |
| Sessão principal (Opus 5.5) | 1.055 chamadas, US$ 77,03 (61%) |
| `pleno` (Sonnet 5.5) | **2.095 chamadas, US$ 47,47 (38%)**, em 39 sessões. A sessão média tem **53,7 chamadas**, o contexto médio é 91k e 86,6% das respostas usam uma ferramenta só |
| `mecanico` (Haiku 5.5) | **109 chamadas** em 12 sessões. Somando todo o Haiku (tela, leitura e revisão): 814 chamadas, US$ 1,62 (1,3%) |
| Retrabalho | **56%** (9 de 16 correções voltam a um arquivo de feature dos 14 dias anteriores) |
| Preâmbulo da 1ª chamada | 45,3k na sessão principal, 27,3k no `pleno`, 16k no `mecanico` |

O que esses números dizem:

1. O **executor de fato é o `pleno`**, não o `mecanico`.
2. O `pleno` repete o problema que o kit resolveu na sessão principal: sessões longas, com o
   contexto relido a cada chamada.
3. A economia está no salto até o Haiku, e o degrau do meio quase não economiza:
   - Opus 5.5 custa US$ 4/20 por milhão de tokens (entrada/saída), e o Sonnet 5.5, US$ 2/10, só
     a metade;
   - o Haiku 5.5 custa US$ 0,10/0,50, um vigésimo do Sonnet.
4. A amostra é um projeto, 30 dias e 16 entregas: basta para formular hipótese, não para fixar
   regra.

## 3. Arquitetura alvo

### 3.1 Distribuição: marketplace com plugins

O repositório do kit vira um marketplace (`.claude-plugin/marketplace.json`):

| Plugin | Conteúdo | Depende de |
|---|---|---|
| núcleo | As skills `spec`, `analyze`, `instalar` e `atualizar`; os agentes; os hooks do processo (`aviso-plano`, `trava-pleno`, verificação de defasagem); os verificadores em `bin/` (ficam no PATH); as migrações; os templates | nada |
| custo | `medir-consumo`, `medir-mcp`, o rodapé, os avisos de lote, leitura, contexto e consumo, e a skill `consumo` | núcleo |
| guarda | `safety-net` e o seu par para o OpenCode | nada |
| release | `commit-msg`/commitlint, `pre-push` e os YAML de CI | núcleo |
| vídeo | A skill de vídeo tutorial e os modelos dela | nada |

A sincronização entre runtimes sai para o container de desenvolvimento. Os demais pontos da distribuição:

- **Versão:** semver no `version` do manifesto, `CHANGELOG.md`, tag por release e
  `claude plugin validate --strict` no CI.
- **Aviso de atualização:**
  - num marketplace de terceiro, a atualização automática vem **desligada**, então a instância
    declara `autoUpdate: true` em `extraKnownMarketplaces`;
  - o próprio Claude Code avisa "Plugin updated · /reload-plugins".
- **opencode:** o plugin não o atende. Ver a decisão D1.

### 3.2 O que sobra no projeto

- A pasta `spec/`, um `CLAUDE.md` curto, o `AGENTS.md`, `docs/plans/` e os hooks de git.
- O `.claude/settings.json`, com permissões, `statusLine` e `enabledPlugins`. O plugin só aplica
  `agent` e `subagentStatusLine`; o resto continua na instância.
- **`spec/_fontes/kit.json`**, com a versão da instância e toda configuração que hoje mora dentro
  dos scripts: os gatilhos do `spec-acompanha`, as branches do `pre-push`, os comandos de lint e
  formatador do portão, as lacunas do inventário e o modo de versionamento. Os scripts passam a
  ler esse arquivo, então **nenhum script volta a ser "instância"**.
- As fixtures com nomes reais continuam no projeto.

### 3.3 Atualização da instância: migrações

- `migracoes/NNNN-<o-que-muda>.sh` é idempotente. Cada migração tem fixture (projeto antes e
  depois) e roda no harness.
- O `kit.json` grava a última migração aplicada. Um hook `SessionStart` do núcleo compara essa
  versão com a do plugin e, se houver defasagem, põe **uma linha** no contexto: "instância 1.4,
  plugin 1.6: rodar `/<núcleo>:atualizar`".
- A skill `atualizar` faz backup, aplica as migrações pendentes e verifica. Texto à mão fica só
  para o que pede julgamento (porte de texto calibrado). É o resíduo do `ATUALIZAR.md`.
- **A migração 0001 reconhece o estado atual** dos projetos que já usam o kit. Ninguém perde calibração.

### 3.4 Versionamento da camada: pergunta na instalação

| Modo | Para quem | Como funciona |
|---|---|---|
| `repo` | Projeto próprio | A camada vai no git do projeto, e o `spec-acompanha` roda em modo stage |
| `paralelo` | Empresa sem autorização | Um repositório só da camada (`git --git-dir=.git-ia --work-tree=.`), escondido do repositório principal por `.git/info/exclude`, que é local e nunca vai para commit. Dá histórico, diff e recuperação sem tocar no repositório da empresa; o remoto privado é opcional |
| `nenhum` | Quem recusa os dois | O `backup.sh` de hoje |

O `pre-commit`, o `spec-acompanha`, o `backup` e a checagem 7B do `analyze` leem o modo no
`kit.json`, e cada modo tem fixture própria. No modo `paralelo`, o `spec-acompanha` compara contra
o último commit do repositório da camada, e não pelo `mtime`.

## 4. Processo: o peso certo para cada tarefa

### 4.1 Separar as três funções do grafo

Hoje o grafo faz três coisas:

- **(a)** escolhe o executor de cada tarefa;
- **(b)** torna o paralelismo seguro: dono de arquivo, contrato e ondas;
- **(c)** guarda o estado em disco: status e linha `retomar`.

Só **(b)** precisa da cerimônia inteira. **(a)** e **(c)** cabem numa lista.

| Nível | Quando | Artefato | Validador |
|---|---|---|---|
| N0 | Trivial | Nenhum: a linha `Executor:` e o commit | Nenhum |
| N1 | Tarefas em série | Plano datado + bloco `tarefas` (`executor`, `escreve`, `prova`, `verifica`, status) | **Modo série**: campos, placeholder, executor válido, `retomar` |
| N2 | Paralelismo escolhido pelo usuário | O grafo completo, como hoje | Completo |

- **Feature com US/AC:** só quando muda comportamento que o usuário observa no produto. O
  critério é a natureza da mudança, não o número de arquivos.
- **Arquivamento**, no padrão do OpenSpec (propor, aplicar, arquivar): a feature implementada
  vira resumo no `produto.md` e o arquivo vai para `spec/_arquivo/`. Hoje, só no projeto de origem
  há 274 planos (3,4 MB) e 76 features (cerca de 1 MB) versionados.

### 4.2 Roteamento: experimento antes de regra

- **Braço A:** o fluxo de hoje.
- **Braço B:** o executor padrão de escrita passa a ser o `mecanico` (Haiku 5.5), e o advisor
  fica ligado. Com `advisorModel: "sonnet"`, o advisor fica **abaixo** do modelo da sessão (Opus),
  então não se anexa à sessão principal, e o subagente Haiku pode consultá-lo. Isso está na
  documentação.
- **Variante B2:** `opus` como advisor. Ele também se anexa à sessão principal, e esse custo extra
  precisa ser medido.
- **Métricas:** custo por entrega, retrabalho, falhas da regra de 1 strike e chamadas por sessão
  do executor. O medidor já dá quase tudo; **falta contar os tokens do advisor**, e isso entra
  antes do experimento.
- **Critério de decisão:** B vence se o custo por entrega cair ao menos 30% sem subir o
  retrabalho, com pelo menos 15 entregas por braço.
- **Limites conhecidos:**
  - o advisor é experimental e só funciona na API da Anthropic (não em Bedrock, Vertex nem
    Foundry);
  - não há teto configurável de consultas;
  - cada consulta relê o transcript inteiro, sem cache;
  - no BrowseComp, Haiku com advisor Opus fez 41,2%, contra 19,7% sozinho, mas ainda ficou 29%
    abaixo do Sonnet sozinho.
- **Vale qualquer que seja o resultado:** o `pleno` ganha um teto de turnos menor (o valor sai da
  medição) e passa a ser coberto pelo aviso de lote.

## 5. Dieta de instrução

**Evidência:**

- No estudo de Gloaguen et al. (ICLR 2026), os arquivos de contexto não melhoraram o sucesso das
  tarefas e subiram o custo em mais de 20%.
- O Thoughtworks Radar põe *agent instruction bloat* em **Caution**: converter regra em hook,
  retestar a cada modelo e apagar o que sobrou, divulgar aos poucos.
- A Anthropic recomenda partir de "Claude is already very smart", manter o `SKILL.md` abaixo de
  500 linhas, referenciar a um nível só e começar pelas evals.

**Método:**

1. **Inventário do caminho quente**, isto é, o que entra em toda chamada de todo agente. Os dois
   `CLAUDE.md` têm 14 KB cada, cerca de 3,5k tokens, e entram nas 3.964 chamadas do mês, inclusive
   no Haiku.
2. **Quatro perguntas para cada trecho:**
   - muda alguma decisão?
   - já existe trava que faz isso?
   - é histórico ou medição datada?
   - o modelo já sabe isso?

   Conforme a resposta, o trecho fica, vira ponteiro, vai para a doc humana ou sai.
3. **Auditoria assistida** com `/claude-api prompt-audit` sobre templates, skills e agentes. Ela
   devolve o relatório e o diff propostos.
4. **Régua mecânica** (`verificar-orcamento.sh`, com fixture nos dois sentidos):
   - teto de bytes por arquivo do caminho quente;
   - `SKILL.md` com no máximo 500 linhas;
   - nenhuma data nem medição em arquivo de instrução;
   - referências a um nível só.

   Se a régua estourar, o CI reprova.
5. **Eval antes e depois** (seção 7): o enxugamento só conta se a qualidade não cair.

**Documentação:**

- Ficam o README (entrada), a DOCUMENTACAO (leitura humana), o CHANGELOG e `docs/decisoes/`, que
  recebe o "porquê" hoje espalhado no LEIA-ME e nos templates.
- O `COMO-REPLICAR` e o `ATUALIZAR` viram as skills `instalar` e `atualizar`, mais as migrações.

## 6. Loop engineering

| Laço | Mecanismo |
|---|---|
| Interno: edição e checagem | `verificar-entrega.sh --arquivo <p>` num `PostToolUse` de Edit e Write. O erro volta no mesmo turno |
| Tarefa | O validador imprime a linha `/goal` da onda: "portão sai 0 e o grafo não tem tarefa pendente da onda N, ou parar após X turnos". O `/goal` não avalia enquanto há subagente rodando. Colar a linha é a aprovação humana |
| Sessão | Uma onda por sessão, com contexto novo (`claude -p "/goal …"`). Troca o custo quadrático de uma sessão longa por várias sessões curtas |
| Integridade do estado | O validador guarda o hash de `prova`, `verifica` e `refs` aprovados e reprova quem mudar critério. Só o status muda, como o `passes` do harness da Anthropic |
| Aprendizado | Os hooks gravam os eventos (desvio do `trava-pleno`, teto de turnos, regra de 1 strike) em `.claude/ledger.jsonl`. O `aviso-consumo` propõe a linha de calibração e a instrução candidata a sair |
| Deriva da spec | O `analyze` roda agendado (`/loop` ou cron). O relatório vai ao usuário, não ao commit |

A métrica-alvo é o **retrabalho**, hoje em 56%. O limite humano continua: o laço só executa o que
foi aprovado.

## 7. Qualidade do próprio kit

- **CI (GitHub Actions):**
  - todos os harnesses que já existem;
  - `claude plugin validate --strict`;
  - a régua de orçamento;
  - as migrações rodando contra as fixtures.
- **Evals:**
  - de 5 a 10 casos canônicos: trivial, N1, N2, spec omissa, regra inviolável e atualização;
  - cada caso com expectativa observável;
  - o diretório `evals/` do plugin roda com `claude plugin eval`, que é experimental e precisa
    ser conferido na F2;
  - as evals rodam a cada mudança de skill ou agente e a cada modelo novo (o *progression testing*
    do Radar).
- **Release:** semver e CHANGELOG. Depreciação com uma versão de aviso antes.

## 8. Fases, cada uma com critério de pronto

| Fase | Entrega | Pronto quando |
|---|---|---|
| F0 | Linha de base de 30 dias nos dois projetos próprios; CI do kit rodando os harnesses atuais | O CI está verde no `main` e a linha de base está gravada |
| F1 | `kit.json`, configuração fora do código, pergunta de versionamento (3 modos), mecanismo de migração e a migração 0001 | Nenhum script tem bloco "a preencher"; há fixture por modo; instalação e atualização foram provadas nos dois projetos |
| F2 | Marketplace e plugins; sincronização entre runtimes no container; aviso de defasagem; hooks em `${CLAUDE_PLUGIN_ROOT}`; travas aceitando o namespace do plugin; opencode conforme D1 | Um projeto é instalado só por plugin mais `instalar`; a atualização 1.0 → 1.1 acontece por migração; um projeto da empresa roda no modo `paralelo` |
| F3 | Os níveis N0, N1 e N2, o modo série do validador e o arquivamento; o experimento do advisor corre junto com a F4 | O validador tem fixtures dos 3 níveis; a decisão do experimento está registrada no `roteamento` |
| F4 | Régua de orçamento, `prompt-audit` e evals; a meta numérica sai do inventário | A régua está no CI; as evals não regridem; o preâmbulo medido caiu |
| F5 | Checagem por arquivo, `/goal` gerado, critérios congelados, onda por sessão e o ledger | Retrabalho e custo por entrega medidos contra a F0 |

## 9. Decisões do usuário

- **D1, opencode.** Ou ele é um runtime de primeira classe, com os artefatos `.opencode/` gerados
  por script a partir da mesma fonte, ou fica congelado como está. A medição: 582 chamadas e
  US$ 1,42 em 30 dias. É barato, mas está fora das regras do kit (33% das chamadas acima de 200k
  de contexto).
- **D2, nome do marketplace e do plugin.** "prumo" é o nome do projeto do GitHub; num
  marketplace, a colisão confunde. Plugin não pode começar por `claude-`.
- **D3, experimento do advisor.** É experimental e só funciona na API da Anthropic.

## 10. Riscos e pontas conhecidas

- **Namespace dos agentes.** Agente de plugin se chama `<plugin>:mecanico`. O `trava-pleno`, o
  `aviso-delegacao` e o validador (que confere o nome do executor) têm de aceitar o prefixo.
- **Campos do agente de plugin.** Ele suporta `model`, `effort` e `maxTurns`, mas ignora `hooks`,
  `mcpServers` e `permissionMode`. Hoje o kit não usa nenhum dos três.
- **Hooks de git.** O plugin não os instala: quem instala é a migração, e o `SessionStart` confere
  o hash.
- **Escopo do plugin nos projetos da empresa.** Escopo `user` ou `local`. O escopo `project`
  exige o `settings.json` commitado.
- **Memórias semente.** O plugin não carrega memória, então a skill `instalar` continua copiando.
- **Medidor.** O medidor precisa conhecer o advisor e os agentes com namespace.

## 11. Fontes

- Osmani, *Loop engineering*, 07/06/2026: https://addyosmani.com/blog/loop-engineering/
- Böckeler, *Understanding SDD*, 15/10/2025: https://www.martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html
- Thoughtworks Radar: [Spec Kit](https://www.thoughtworks.com/radar/languages-and-frameworks/github-spec-kit), [OpenSpec](https://www.thoughtworks.com/radar/tools/openspec), [agent instruction bloat](https://www.thoughtworks.com/radar/techniques/agent-instruction-bloat)
- Gloaguen et al., *Evaluating AGENTS.md*, arXiv 2602.11988 (ICLR 2026): https://arxiv.org/abs/2602.11988
- Anthropic, *Effective harnesses for long-running agents*: https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
- Anthropic, *The advisor strategy*, 09/04/2026: https://claude.com/blog/the-advisor-strategy
- Anthropic, *Skill authoring best practices*: https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices
- Claude Code: [advisor](https://code.claude.com/docs/en/advisor), [/goal](https://code.claude.com/docs/en/goal), [plugins](https://code.claude.com/docs/en/plugins), [manifesto](https://code.claude.com/docs/en/plugins/manifest-reference.md), [componentes](https://code.claude.com/docs/en/plugins/components.md), [versões e atualização](https://code.claude.com/docs/en/plugins/loading.md), [modelos](https://code.claude.com/docs/en/model-config)

## 12. Decisões tomadas

- **D1 (12/11/2026): o OpenCode é de primeira classe.** Os artefatos dele (agentes, plugin
  `safety-net` e `opencode.json`) saem da mesma fonte do plugin do Claude Code, por um script de
  sincronização com harness. A F0 mede o OpenCode também, e a F2 só fecha com o OpenCode
  funcionando no projeto instalado. O advisor não existe no OpenCode: lá a escada continua sendo
  sessão média, `mecanico` e `pleno`.
- **D2 (12/11/2026): o nome continua `prumo`.** É um marketplace pessoal
  (`bsdesenv/prumo`), não publicado no diretório da Anthropic, e o nome não é reservado.
- **Ponta encontrada:** o `claude` do terminal está na versão 2.1.226. O advisor com Haiku 5.5
  exige a 2.1.293 ou maior, e as retomadas do `/goal` exigem a 2.1.234 ou maior. A extensão do
  VS Code já traz a versão nova. Atualizar o CLI no container antes da F3.
- **D3 (12/11/2026): o advisor entra.** Antes de ligá-lo, o medidor precisa contar os tokens do
  advisor; sem isso, o braço B sai barato demais na medição. O braço A são os 30 dias já medidos.
- **CLI:** o pino do container foi para `ARG VERSAO_CLAUDE=2.1.322`, a mesma versão da extensão.
  Vale depois de `./start.sh`.
- **Equipe:** a divisão de um plano entre devs está em
  [121126-frentes-entre-devs.md](121126-frentes-entre-devs.md). Ela acrescenta os hubs no
  `kit.json` (F1), a trava de frente nos dois runtimes (F2) e o validador e o trailer (F3).
- **Critério de mercado (12/11/2026, pedido do usuário):** onde houver padrão de mercado, o kit o
  segue. Desvio só com motivo registrado na tabela Rosetta. Desvios já encontrados e o que os
  substitui:

  | Hoje | Substituto | Fase |
  |---|---|---|
  | Branch por pessoa | Branch por mudança (DU-3 das frentes) | — |
  | Plano por mensagem, copiado à mão | Issue ligada ao MR | F2 |
  | Status do plano marcado à mão | Status derivado do git | F3 |
  | Plano nomeado `DDMMAA-nome.md`, que não ordena | `AAAA-MM-DD-nome.md` (ISO 8601) | F4 |
  | Instalação por prosa | Plugin e migrações | F2 |

  Os termos próprios ficam, mas com tradução na Rosetta: frente 0 é a fase *Foundational* do Spec
  Kit, frente é a fase por história, onda é o grupo `[P]`.
- **Perfis (12/11/2026).** O `kit.json` grava o perfil escolhido na instalação:
  - **camada:** o modo de versionamento e o que pode ser versionado;
  - **rastreador:** `redmine`, `gitlab`, `github` ou `nenhum`, com a referência usada no commit;
  - **git:** fluxo `ambientes` ou `tronco`, e o branch de integração;
  - **ci:** se é editável, o portão roda no MR; se não, no `pre-push`;
  - **hubs:** os arquivos centrais do projeto;
  - **marcas do kit:** se podem ou não aparecer em artefato compartilhado.

  Há dois perfis iniciais:
  - **pessoal:** GitHub, tronco, CI editável e camada no repositório;
  - **com restrições:** rastreador externo, ambientes, CI intocável, camada fora do repositório e sem marcas.

  O detalhe está na seção 11 de [121126-frentes-entre-devs.md](121126-frentes-entre-devs.md).
- **Mecanismo de instalação e atualização (12/11/2026, revisa a F2).** O usuário descreveu este
  problema: um kit genérico tem de atualizar cada projeto só com o que cabe no perfil dele. O
  mercado já tem ferramenta para isso, o template com atualização (Copier):
  - as respostas da instalação ficam gravadas no projeto, em `.copier-answers.yml`, que gera o
    `kit.json`;
  - perguntas e arquivos dependem do perfil;
  - o `copier update` regenera a versão antiga com as mesmas respostas, reaplica as mudanças locais
    e marca os conflitos no arquivo;
  - as migrações rodam por versão, e a versão do kit é uma tag git.

  O Copier cobre os dois runtimes com um mecanismo só, então o plugin do Claude Code fica
  opcional. Ficam três camadas:
  - **máquina:** idêntica em todo projeto, com o comportamento decidido pelo `kit.json` na
    execução;
  - **instância:** renderizada por perfil, pelo Copier;
  - **conteúdo da spec:** nunca é sobrescrito (`_skip_if_exists`). Mudança de estrutura vira
    migração ou sugestão para aprovar.

  **Prova:** o CI do kit roda em matriz, perfil × runtime, instalando e atualizando a partir da tag
  anterior.

  **Risco para um spike antes:** o `copier update` espera o destino versionado em git, e no perfil com restrições a camada fica fora do repositório.
