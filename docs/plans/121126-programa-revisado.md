# Programa do kit, revisado: síntese da sessão e revisão de engenharia de IA

> 12/11/2026 · kit `prumo` · status: concluído em 04/12/2026, substituído pelo 031226: a F1 e a F2 viraram o 131126-f1 e o 131126-f2; a etapa B da F4 foi para o 221126; o essencial da F5 (Loops) entrou com o laço do 041226-4; a F3 (Processo) e o resto da F4 foram para "Herdado dos planos antigos" no 031226
> Plano fechado em 12/11/2026. Substitui os três planos anteriores do mesmo dia
> (`avaliacao-macro`, `kit-profissional` e `frentes-entre-devs`), que ficam como histórico.
> É o roteiro: cada fase abre com plano próprio.
> Ajuste de 13/11/2026, depois da primeira rodada paga: o custo se mede em produção, pelo medidor, e
> a avaliação fica para a mudança com risco de qualidade (princípio 1 e linhas F0 e F1).

## 1. Onde a sessão chegou

### 1.1 Diagnóstico

O núcleo do kit está no padrão de mercado: o pipeline `specify → plan → tasks → implement →
analyze`, a spec que acompanha o sistema, as travas com fixture nos dois sentidos e o custo
medido. O que está fora do padrão é o entorno:

- instalação e atualização por texto (108 KB que o agente executa), sem versão gravada no projeto;
- configuração escrita dentro dos scripts, o que obriga a portar à mão a cada atualização;
- instruções em excesso (cerca de 340 KB de markdown);
- processo pesado para tarefa média;
- seis produtos num release só, entre eles o vídeo e a sincronização entre runtimes;
- nenhum teste do comportamento do agente, e o kit sem CI.

### 1.2 Decisões do usuário

| Tema | Decisão |
|---|---|
| Camada de IA no git | Pergunta na instalação. Há projeto que versiona a camada e projeto que não pode |
| opencode | Runtime de primeira classe |
| Nome | Continua `prumo` |
| Advisor | Usar. A revisão o mantém como alavanca testada (R3 e R4) |
| Critério geral | Seguir o padrão de mercado; desvio só com motivo escrito |
| Flexibilidade | O kit se molda a qualquer estrutura, do projeto cheio de restrições ao projeto pessoal simples |
| Responsabilidades | Vídeo e sincronização entre runtimes saem do kit; custo e release viram opcionais. A guarda (`safety-net`) ficou no núcleo, por decisão do usuário em 13/11 |
| Equipe | Todos os devs usam o kit, e podem ser vários |
| Cenário com restrições | CI intocável; tarefas criadas por outra pessoa num rastreador externo; branches de ambiente; só os planos vão para o repositório |
| Kit genérico | O kit não cita projeto, instituição, pessoa nem convenção de um lugar, nem nos planos |

### 1.3 O que depende de terceiros

Nada disto bloqueia o programa:

- a spec no repositório, onde hoje não é autorizada, fica como possibilidade futura (4.6);
- trocar o branch por pessoa pelo branch por tarefa é acordo entre os devs, e só pesa na F4.

## 2. Revisão de engenharia de IA

São dez correções ao plano anterior. As três primeiras mudam a ordem do trabalho.

**R1. A avaliação do agente vem primeiro, não na quarta fase.**

- Roteamento, advisor, níveis de processo e dieta mudam o comportamento do agente, e hoje nada mede
  esse comportamento. Os 14 harnesses provam hooks e scripts.
- A Anthropic recomenda começar cedo ("Evals get harder to build the longer you wait"), com 20 a 50
  tarefas tiradas de falhas reais, juiz determinístico sempre que der, nota pelo resultado e não
  pelo caminho, várias repetições e ambiente limpo a cada rodada.
- **Muda:** a F0 entrega um conjunto de avaliação, isto é, tarefas reais já resolvidas que se pode
  repetir.

**R2. A linha de base não sustenta a conclusão sobre o roteamento.**

- No projeto de origem, uma única sessão responde por 54% do contexto lido no mês (187M de 344M)
  e por 1.848 das cerca de 2.900 chamadas de subagente.
- "O `pleno` virou o executor" descreve essa sessão, não um hábito. As 16 entregas do mês também
  são poucas.
- **Muda:** a linha de base mostra a distribuição por sessão, e nenhuma regra de roteamento sai
  dela.

**R3. O teste do advisor estava mal desenhado.**

- Comparar 15 entregas reais de cada lado mistura tarefas diferentes e leva semanas. A Anthropic
  descreve o teste A/B como lento e pouco explicativo.
- **Muda:** as mesmas tarefas do conjunto de avaliação rodam nos dois braços, com comparação par a
  par. Repetição só no caso cujo veredito oscilar (ajuste de 13/11/2026).
- Dois custos que eu não tinha apontado:
  - com `advisorModel: sonnet`, o `pleno` (Sonnet) também aceita o advisor, pela tabela de pares.
    A F1 confere se dá para desligar por agente;
  - cada consulta relê a conversa inteira, sem cache.

**R4. Há alavancas mais baratas que o advisor, e elas vêm antes.**

| Alavanca | Evidência na medição | Mudança |
|---|---|---|
| Esforço da sessão | 1.003 das 1.059 chamadas da principal rodaram em `xhigh` e 52 em `max`: US$ 20,71 de raciocínio (16%) | Padrão mais baixo, `xhigh` só no plano |
| Cache dos subagentes | Gravação de cache em subagente: US$ 16,25 (13%). Corrigido em 13/11: o subagente já grava a 5 min, e a premissa de 1 hora era falsa | Nenhuma: rejeitada na F1, ver o [plano dela](131126-f1-custo.md) |
| Sessão do `pleno` | 54 chamadas por sessão, 87% delas com uma ferramenta só. Corrigido em 13/11: as 54 somam retomadas, nenhuma execução chega ao teto, e o aviso de lote já cobre o subagente | Nenhuma: rejeitada na F1 |
| Executor padrão | O Sonnet custa metade do Opus; o Haiku, um vigésimo do Sonnet. Medido em 13/11: o `trava-pleno` já faz do `mecanico` o padrão, e a avaliação confirma a regra | Nenhuma: já em vigor |
| Advisor | Sem medição ainda | Por último, sobre o que sobrar |

**R5. Executar um grafo aprovado é trabalho de código, não de modelo.**

- Hoje a sessão principal, que é o modelo mais caro, conduz a onda seguindo texto: dispara os
  executores, espera, integra e verifica. Ela foi 61% do custo do mês.
- A Anthropic separa *workflow* ("orchestrated through predefined code paths") de agente, e
  recomenda "the simplest solution possible".
- O Claude Code tem *workflows*: um script que "moves the plan into code", roda até 16 agentes ao
  mesmo tempo e funciona com `claude -p`. O script não acessa shell nem arquivos; quem acessa são os
  agentes.
- **Muda:** um experimento com dois candidatos, o workflow do Claude Code e um executor neutro por
  linha de comando, que também serve ao OpenCode.

**R6. A distribuição mudou duas vezes na sessão e ainda não foi testada.**

- Propus plugin e depois Copier. Conferi no código do Copier: o `copier update` recusa destino fora
  do git ("Updating is only supported in git-tracked subprojects") e com alteração pendente. Com a
  camada fora do git, ele não roda como está.
- O que não depende da ferramenta é a configuração lida em execução (`kit.json`). Com ela, quase
  todo arquivo fica igual em todos os projetos.
- **Muda:** a ferramenta sai de um experimento com critério de aceite (4.5). A aposta é o manifesto
  por hash, que o container de desenvolvimento já usa (`.template-instalado`) e que é a regra do `dpkg` para
  arquivo de configuração.

**R7. Sincronizar a spec reaplicando deltas é frágil.**

- A ideia exigia que todas as máquinas partissem da mesma spec e nunca a editassem por fora. As
  specs foram geradas em separado, então os deltas não encaixariam.
- O que os devs compartilham de verdade é o código. A parte descritiva da spec (produto,
  inventário) converge a partir dele, mas não sozinha: precisa de um disparo. O disparo é o que
  chega pelo merge (4.6), e o `analyze` fica como auditoria.
- Só a parte normativa (regras e convenções) precisa de acordo. Ela é pequena e muda pouco: vai
  como texto no plano, para os dois lerem e aplicarem.

**R8. A dieta melhora qualidade e manutenção, e quase não mexe na fatura.**

- O `CLAUDE.md` (cerca de 3,5k tokens) entra em toda chamada, mas como leitura de cache: são poucos
  dólares no mês.
- O custo de uma instrução está no trabalho que ela provoca. O estudo do ICLR mediu mais de 20% de
  custo a mais por causa dos passos extras, não do tamanho do arquivo.
- **Muda:** a dieta mira a instrução que gera passo desnecessário (plano em arquivo para tarefa
  trivial, por exemplo) e é julgada pelo conjunto de avaliação.

**R9. O escopo estava grande demais.**

- Os opcionais viram respostas da instalação, não cinco plugins com dependências.
- A trava de frente e o registro de eventos só entram se a medição mostrar que fazem falta.
- O plugin do Claude Code fica como empacotamento opcional, para depois.

**R10. Duas medidas pedem cuidado.**

- O retrabalho (56%, 9 de 16) é um sinal ruidoso: conta toda correção em arquivo de feature
  recente, inclusive continuação legítima. Serve como tendência, não como meta.
- Esforço, tetos de turno e limites de contexto foram calibrados para modelos específicos. A cada
  troca de modelo, o conjunto de avaliação roda de novo e a instrução que sobrou sai.

## 3. Princípios

1. Medir antes de mudar. O custo se mede em produção, pelo medidor, antes e depois da mudança, sem
   gasto a mais. Mudança que pode piorar a qualidade (roteamento, advisor, dieta, executor padrão)
   passa também pelo conjunto de avaliação, contra um braço de controle. A rodada paga gasta a cota
   da assinatura: roda no começo de uma janela, com uma repetição, e só os casos que a mudança toca.
2. Código onde é determinístico, modelo onde há julgamento.
3. Configuração lida em execução: o que varia por projeto é resposta, não script editado.
4. Padrão de mercado por omissão; desvio registrado na tabela Rosetta.
5. Uma alavanca por vez, da mais barata para a mais cara.
6. Os dois runtimes passam nas mesmas provas.
7. O kit é genérico: nome de projeto, instituição, pessoa ou convenção de um lugar não entra nele,
   nem nos planos. O que é de um lugar é resposta da instalação e mora no projeto.

## 4. Desenho alvo

### 4.1 Configuração: perguntas independentes

| Pergunta | Opções |
|---|---|
| Camada de IA | No repositório, ou fora dele com backup |
| O que vai ao repositório | Tudo, documentação e planos, só os planos ou nada |
| Rastreador | Redmine, GitLab, GitHub ou nenhum |
| Tarefa no rastreador | Modelo de título e campos, e a referência usada no commit |
| Fluxo de git | Branches de ambiente ou principal com tag |
| CI | Editável, ou intocável (o portão roda no `pre-push`) |
| Runtimes | Claude Code, opencode ou os dois |
| Opcionais | Custo, release (a guarda é núcleo) |
| Caminhos e arquivos centrais | Detectados no projeto e confirmados |

As respostas ficam no `kit.json`, dentro do projeto, e os scripts o leem. O kit não traz perfil com
nome de lugar: cada projeto é uma combinação de respostas.

### 4.2 Processo em três níveis

| Nível | Quando | Artefato |
|---|---|---|
| N0 | Tarefa trivial | Nenhum arquivo: a linha `Executor:` e o commit |
| N1 | Tarefas em série | Plano com lista de tarefas (executor, arquivos, prova, verificação) |
| N2 | Paralelismo ou vários devs | O grafo completo, com donos, contratos e ondas |

- Feature com histórias e critérios só quando muda comportamento que o usuário observa.
- Feature implementada vira resumo no `produto.md` e é arquivada.
- O nome do plano usa data ISO (`AAAA-MM-DD-nome.md`).

### 4.3 Execução e loops

- O grafo aprovado é executado por código (R5).
- Os critérios aprovados ficam congelados por hash. Só o status muda.
- A checagem roda no arquivo logo depois da edição.
- Cada onda fecha com `/goal` e roda numa sessão nova.
- O `analyze` roda agendado.

### 4.4 Equipe: frentes

- **Frente 0, a fundação:** contratos, migrations, arquivos centrais (rotas, menu) e dependências.
  Entra no branch de integração antes das outras. É o início do plano.
- **Frentes 1 a N:** histórias inteiras (tela, API e teste), com arquivos exclusivos.
- **Fechamento:** tarefa com dono, que liga a tela, roda o roteiro e arquiva. É o fim do plano.
- **O validador cobra:**
  - toda tarefa tem frente;
  - contrato e arquivo central só na frente 0;
  - nenhuma frente depende de outra, só da frente 0;
  - nenhum arquivo em duas frentes;
  - existe fechamento com dono;
  - plano que não divide declara o motivo.
- **Cartão por dev:** tarefas, arquivos, o que é proibido e a condição de pronto. É o prompt do
  agente dele.
- **O que é compartilhado e o que é local:**
  - o plano, em `docs/plans/`, vai ao repositório e leva histórias, critérios, frentes, arquivos de
    cada frente e mudanças de regra;
  - a feature local de cada dev leva o grafo de execução da frente dele.
- **IDs:** com vários devs, levam o número da tarefa do rastreador (`AC1234-02`), para não colidir
  entre máquinas.
- **Índice de planos:** gerado, fora do repositório, para não virar ponto de conflito.
- **Com rastreador externo e CI intocável:**
  - uma tarefa do rastreador por frente, no modelo de título e campos que o projeto respondeu na
    instalação. Quem gerencia o rastreador cria a tarefa, e o número volta ao plano;
  - branch `<nº>-<assunto>` a partir do branch de integração, commit com a referência que o
    rastreador reconhece e MR para o branch de integração;
  - portão no `pre-push`;
  - nenhuma marca do kit em commit ou tarefa.

### 4.5 Distribuição e versão

| Camada | O que é | Como atualiza |
|---|---|---|
| Máquina | Scripts, hooks e agentes, iguais em todo projeto | Troca direta |
| Instância | Settings, `opencode.json`, hooks de git | Gerada das respostas |
| Conteúdo | O texto da spec | Nunca é sobrescrito; mudança de estrutura vira migração |

- **Versão:** tag e `CHANGELOG`; a versão instalada fica gravada no projeto, e a sessão avisa
  quando ele ficou para trás.
- **Critério de aceite do experimento de atualização:**
  - instala e atualiza com a camada dentro e fora do git, nos dois runtimes;
  - nunca sobrescreve conteúdo calibrado, e todo conflito fica visível;
  - a parte mecânica roda sem o modelo.
- O vídeo vai para repositório próprio, e a sincronização entre runtimes, para o container de desenvolvimento.

### 4.6 Spec fora do repositório com vários devs

**Decisão (12/11/2026):** onde a spec não pode ir ao repositório, cada dev mantém a própria. Se a
autorização vier, a spec passa a ir no repositório do projeto, que é o padrão de mercado.

**Ressalva:** instalar da mesma fonte iguala a máquina (skills, hooks, agentes), não o conteúdo. O
`produto`, as `regras` e as `convenções` saem de um rascunho feito a partir do código e de uma
entrevista de dez perguntas com cada dev. Duas instalações separadas dão duas specs diferentes.

Três mecanismos mantêm as specs iguais:

| Momento | Mecanismo | Peça que já existe |
|---|---|---|
| Partida | O primeiro dev instala com a entrevista. Os seguintes recebem o pacote de conteúdo dele (`spec/`, `CLAUDE.md`, `AGENTS.md`), e a instalação só configura a máquina | O `backup.sh`, que hoje empacota conteúdo e configuração juntos |
| Chegada | O kit guarda o último commit do branch de integração que a spec local já absorveu. Ao começar uma tarefa, um script lista o que chegou depois, de outros autores: código que os gatilhos ligam a um doc da spec e planos com mudança de regra | Os `GATILHOS` do `spec-acompanha` |
| Auditoria | O `analyze` roda de tempos em tempos e pega o que escapou | O `spec-analyze` |

- **Onde os dois já instalaram em separado:** a spec mais completa vira a base, o outro dev guarda
  a dele e restaura a base, e um `analyze` aponta o que falta.
- **Trava:** o `pre-commit` passa a liberar `docs/plans/`.
- **Custo:** cresce com o número de devs, porque cada um absorve as mudanças de todos os outros.
- **Não construir:** o repositório paralelo compartilhado. É a opção mais cara de fazer e operar,
  e põe informação do projeto numa conta pessoal ou usa infraestrutura alheia sem autorização.
- **Se a autorização vier:**
  - a resposta "o que vai ao repositório" muda para "documentação e planos";
  - a spec chega junto com o merge, e os mecanismos de partida e de chegada deixam de ser
    necessários;
  - o pedido cabe em dois degraus: a documentação técnica numa pasta do repositório, e um
    `AGENTS.md` na raiz. A configuração de ferramenta (`.claude/`, `.opencode/`) fica fora.

## 5. Fases

| Fase | Entrega | Pronto quando |
|---|---|---|
| F0 Medida | CI do kit com os 14 harnesses; linha de base por sessão; conjunto de avaliação v0 (8 a 12 tarefas reais, nos dois runtimes) | Concluída em 13/11/2026: o CI roda os harnesses; a rodada 1 sintética é a linha de base; o custo por rodada é conhecido |
| F1 Custo | As alavancas de R4, uma por vez. Antes da do advisor, o medidor passa a contar os tokens dele | Cada alavanca foi adotada ou rejeitada, com o resultado no `roteamento`. As de custo (esforço) pelo medidor em produção; as que podem mudar a qualidade (executor padrão, advisor) também pela avaliação. O executor padrão se mede com `--agente pleno` contra `--agente mecanico`, nos mesmos casos |
| F2 Plataforma | `kit.json`, perguntas, experimento de atualização, versão, migração inicial, saída do vídeo e da sincronização entre runtimes | Instala e atualiza nos quatro cenários a partir da versão anterior, no CI |
| F3 Processo | Níveis, arquivamento, dieta com régua, grafo executado por código | O conjunto de avaliação não regride; caem as chamadas da sessão principal por entrega |
| F4 Equipe | Frentes, cartões, exportação para o rastreador, portão no `pre-push`, pacote de partida e lista do que chegou (4.6), provados num projeto com vários devs | Um plano real de dois devs foi entregue; conflitos medidos antes e depois; `regras` e `convenções` das duas máquinas conferem ao fim do ciclo |
| F5 Loops | `/goal` por onda, onda por sessão, `analyze` agendado | Custo por entrega e retrabalho comparados com a F0 |

Sobre a F0:

- O v0 começa com 8 a 12 tarefas, abaixo das 20 a 50 da referência, porque cada rodada gasta
  dinheiro real. Ele cresce a cada falha real.
- Tarefa que depende de banco ou de tela fica fora do v0.
- Os casos tirados de projeto real ficam no projeto que os gerou. O kit leva o executor da
  avaliação e casos sintéticos num projeto de fixture.
- O harness do plugin do OpenCode hoje não roda dentro do kit: ele procura `.claude/hooks/`, e o
  kit tem `claude/hooks/`. É a primeira correção do CI.

Achados menores, com destino:

- Um prefixo de tabela real aparece em três arquivos versionados (as fixtures e um comentário do
  `safety-net`, e o template de regras), contra o princípio 7. Sai na F0, com os harnesses rodando
  antes e depois.
- O `LEIA-ME` descreve o kit como portável entre projetos de um framework só, contra o mesmo
  princípio. Sai na dieta da F3.

## 6. Portões e dependências

| Quando | O quê |
|---|---|
| Fechamento do plano | A ordem das fases fica como está na seção 5 |
| Toda rodada paga | O custo estimado é apresentado e aprovado, lembrando que ele sai da cota da assinatura |
| Antes da F1 | Rodar `./start.sh` no container: o advisor e o `/goal` pedem o CLI novo |
| F4 | Acordo entre os devs sobre o branch por tarefa; a prova roda na máquina onde o projeto com vários devs está |
| Sem prazo | Pedir a autorização da seção 4.6, se e quando fizer sentido |

**Próximo passo:** abrir a F1 com plano próprio, depois do `./start.sh` no container.

## 7. Estado dos repositórios

- **Kit:** só `docs/plans/` mudou, sem commit.
- **Container:** `ARG VERSAO_CLAUDE=2.1.322` no `Dockerfile`, sem commit.

## 8. Fontes

- Anthropic, *Building effective agents*, 19/12/2024: https://www.anthropic.com/engineering/building-effective-agents
- Anthropic, *Demystifying evals for AI agents*, 09/01/2026: https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
- Anthropic, *Effective context engineering for AI agents*, 29/09/2025: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- Anthropic, *The advisor strategy*, 09/04/2026: https://claude.com/blog/the-advisor-strategy
- Claude Code: [workflows](https://code.claude.com/docs/en/workflows), [subagentes](https://code.claude.com/docs/en/sub-agents), [advisor](https://code.claude.com/docs/en/advisor), [/goal](https://code.claude.com/docs/en/goal)
- Copier, código-fonte (`copier/_main.py`): https://github.com/copier-org/copier
- Gloaguen et al., *Evaluating AGENTS.md*, arXiv 2602.11988: https://arxiv.org/abs/2602.11988
- Osmani, *Loop engineering*: https://addyosmani.com/blog/loop-engineering/
- Böckeler, *Understanding Spec-Driven-Development*: https://www.martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html
- Thoughtworks Radar: [OpenSpec](https://www.thoughtworks.com/radar/tools/openspec), [agent instruction bloat](https://www.thoughtworks.com/radar/techniques/agent-instruction-bloat)
- DORA, trunk-based development: https://dora.dev/capabilities/trunk-based-development/
- Fowler, *Patterns for Managing Source Code Branches*: https://martinfowler.com/articles/branching-patterns.html
- GitHub Spec Kit, modelo de tarefas: https://github.com/github/spec-kit/blob/main/templates/tasks-template.md
