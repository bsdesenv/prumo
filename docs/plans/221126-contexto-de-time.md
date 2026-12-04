# Contexto de time: enxuto, curado e verificado

> 22/11/2026 · kit `prumo` · status: proposto em 04/12/2026, começa depois do plano 5 de 19/11, que segue proposto
> Começa depois do [plano 5](191126-5-spec-no-git-e-segundo-dev.md) lançado. A etapa A tem versão
> própria; a etapa B é conteúdo da F4 Equipe do [programa revisado](121126-programa-revisado.md) e se
> prova no piloto com vários devs que a F4 já prevê. Pronto quando: o que o time mantém e entra em toda
> chamada tem teto que barra; a doc descreve a leitura da spec como a skill a faz; o que um dev aprende
> só chega ao time como uma regra com porquê, escopo e origem, por PR; regra que não muda o resultado
> no modelo atual tem caminho medido para sair; o portão roda no servidor onde há CI; e critério de
> aceite sem teste e ID repetido não passam calados. Versão: v1.8.0 na etapa A; a etapa B sai na
> versão da F4.

## 1. Por que

Pesquisa de 22/11/2026, feita por dois subagentes e conferida na fonte: no resumo do arXiv ou no texto
da página. O que não se conferiu ficou de fora. As fontes estão no fim.

- **Arquivo de contexto não melhora o resultado só por existir.** Em geral, não sobe a taxa de acerto
  e encarece a inferência em mais de 20%, tanto o gerado por LLM quanto o escrito por dev. O agente
  segue bem as instruções; a visão geral do repositório não ajuda; o arquivo serve para a prática fora
  do padrão. Outro estudo mede o ganho do outro lado: com `AGENTS.md`, tempo mediano 28,6% menor e
  tokens de saída 16,6% menores, com conclusão comparável.
- **Arquivo longo perde aderência.** O Claude Code recomenda menos de 200 linhas por `CLAUDE.md`,
  porque arquivo longo "reduce adherence", e avisa que import não reduz o custo.
- **Regra se acumula, e texto não muda comportamento.** Num estudo de caso exploratório, as regras
  entraram mais rápido do que saíram. Em três de quatro tarefas repetidas, a falha não voltou nem sem a
  regra que a corrigiu. Uma regra escrita não mudou o comportamento; a checagem mecânica barrou a falha
  em toda rodada.
- **Doc envelhece sem checagem.** 23% dos repositórios com arquivo de contexto citam código que não
  existe mais, e 63,2% dos PRs de IA mudam código sem mudar doc.
- **Memória generaliza demais, e reescrita apaga detalhe.** Memória de interação benigna leva a
  comportamento inseguro depois: uma nota sobre consertar teste levou o agente a enfraquecer teste
  correto. Reescrever o contexto inteiro corrói o detalhe; acréscimo pequeno e curado o preserva.
- **Curado e focado vence.** Skills curadas levam a taxa de acerto de 33,9% para 50,5%, e as focadas
  vencem os pacotes exaustivos. O Thoughtworks Radar põe "curated shared instructions" em Adopt e chama
  o prompt individual de cada dev de anti-padrão.

Com vários devs, cada problema se multiplica: cada um acrescenta "só uma linha", cada memória
automática é uma verdade diferente, e o preâmbulo é pago em toda chamada de todos.

## 2. Onde está hoje

**O que o kit já acerta:**

- O Passo 8 do `COMO-REPLICAR` mira cerca de 150 linhas no arquivo de instrução, com ponteiros para a
  spec e skill sob demanda, e o que a configuração já impõe vira ponteiro de uma linha.
- A leitura da spec é proporcional (`spec/SKILL.md:18-19`): tarefa trivial não lê o `produto.md`, e
  tarefa maior o lê só quando o escopo toca domínio. O `mecanico` nunca o lê.
- O `verificar-inventario` e o `verificar-documentacao` atacam o que os estudos de apodrecimento
  medem, e a lacuna fechada sai do `estado.md` inteira, sem resumo (`spec/templates/estado.md`).
- A avaliação (`avaliacao/avaliar.py`) mede mudança de instrução pelo resultado, e a decisão 9 do
  [programa](191126-programa-kit-compartilhavel.md) a exige.
- A atualização reconcilia pelo histórico as peças copiadas para cada projeto: é o custo que a
  Microsoft aponta em copiar arquivos para cada repositório.

**O que falta:**

1. O alvo de 150 linhas é texto. A checagem 9 do `spec-analyze` mede o custo do preâmbulo, mas nada
   barra o crescimento. O plano 4 põe o conteúdo no `AGENTS.md`, com o import no `CLAUDE.md`, e o que
   pesa é a soma.
2. A doc contradiz a skill: `spec/templates/ambiente-ia.md:306` diz que o agente lê o `produto.md` e
   o `regras.md` "antes de qualquer coisa", em toda tarefa.
3. A regra (`spec/templates/regras.md`) tem o porquê e o caminho certo, mas não diz onde vale nem de
   onde veio. Sem escopo, ela generaliza; sem origem, não há como retestá-la nem aposentá-la.
4. Não há caminho da memória de um dev para o time. A memória automática é por máquina, e o que se
   repete morre nela.
5. As travas de commit rodam só no clone que ligou o `core.hooksPath`, e o `--no-verify` as pula. No
   servidor, só existe o check de release (`COMO-REPLICAR.md:369`).
6. Os IDs são globais (`spec/templates/feature.md:7`), mas nada acusa dois `AC-` ou dois `Q-` iguais
   vindos de duas branches. A checagem 8 do `spec-analyze` liga critério a tarefa; nada liga critério a
   teste.

## 3. Decisões

1. **Teto do que entra em toda chamada, barrado no portão.** Vale para o que o time mantém: o
   `AGENTS.md`, o `CLAUDE.md`, os imports e as regras sem escopo de caminho, somados como cada runtime
   os carrega. A memória automática é da pessoa e fica de fora: os medidores que já existem a mostram.
   O teto mora no `kit.json`. O ponto de partida é 200 linhas, a referência do Claude Code, e a entrega
   A1 o confere com a medida dos projetos. Acima do teto, o portão barra e mostra a soma, os maiores
   blocos e para onde cada um vai, pela tabela do Passo 8.
2. **A doc segue a skill.** O Passo 0 do `ambiente-ia.md` passa a descrever a leitura proporcional. O
   experimento de tirar a leitura obrigatória do `produto.md`, cogitado em 22/11, não se faz: a skill
   já é proporcional, e só a doc estava errada.
3. **Regra com escopo e origem.** O formato ganha **Onde vale** (pasta, camada ou tipo de tarefa) e
   **Origem** (a data e o commit ou o erro que a criou). Regra anterior ganha "Origem: anterior ao
   formato", sem mudar mais nada.
4. **Memória vira regra do time só por recorrência, como acréscimo, por PR.** A memória automática
   continua pessoal, e nada a sincroniza. O gatilho é a segunda ocorrência da mesma correção. A
   promoção acrescenta **uma** regra no arquivo dono (`regras.md`, `convencoes.md` ou a skill), no
   formato da decisão 3, sem reescrever o resto, e recusa duplicata. Se dá para checar por máquina, a
   promoção é um verificador ou um caso de fixture, não texto. No Claude Code, uma foto da pasta de
   memória no início da sessão, comparada no Stop, acha a memória de correção que já existia e mudou,
   e o aviso sai no fim da resposta. Nos dois runtimes, a skill `promover` faz o mesmo à mão.
5. **Regra se retesta na troca de modelo e sai por decisão de gente.** A origem da decisão 3 vira um
   caso de avaliação (`avaliacao/commit/commit.sh`, a partir do pai do commit que corrigiu). Quando o
   roteamento troca de modelo, a avaliação roda um braço sem as regras marcadas, e a que não muda o
   resultado vira candidata a sair, num PR, nunca apagada sozinha. O custo é estimado e aprovado antes.
   O `spec-analyze` ganha as duas checagens do `/doctor prompt-audit` que o kit não tem: instrução
   escrita para modelo antigo e contradição entre os arquivos de instrução e a spec. Elas complementam,
   não barram: auditoria por LLM acha cerca de metade do que está velho.
6. **Portão no servidor onde há CI e spec no git.** Peça para GitHub e GitLab, com a mesma condição do
   check de release, mais o modo `spec` ou `ambiente` do plano 5: no modo `nada`, o CI não vê a spec.
   Roda o que é do kit e só pede `sh` e `python3` (inventário, documentação e spec junto com o código),
   contra a faixa do PR. Lint e formatador ficam com o CI do projeto.
7. **Dono das regras, impresso e não escrito.** O roteiro imprime o bloco de `CODEOWNERS` para
   `spec/regras.md`, `spec/roteamento.md` e `AGENTS.md`, e o projeto preenche os donos, como já faz com
   o ignore (decisão 9 do plano 5). A doc diz onde ligar a aprovação obrigatória do dono.
8. **Critério ligado a teste e ID único.** Um verificador novo, no portão: todo `AC-` de feature
   `implementada` aparece em pelo menos um arquivo de teste, nas pastas que a instância declara.
   Critério sem teste leva, na própria feature, "Teste: não se aplica" com o motivo. O mesmo
   verificador acusa ID repetido (`R-`, `Q-`, `US-`, `AC-`, `ASM-` e `T-`), e quem chega por último
   renumera. A evidência é indireta: no harness de agentes longos da Anthropic, o agente só muda o
   status `passes` de cada feature.

## 4. Entregas

**Etapa A, v1.8.0**

| # | Entrega | Prova |
|---|---|---|
| A1 | Conferência na fonte do que cada runtime carrega em toda chamada, e medida do arquivo de instrução nos projetos que usam o kit | Tabela neste plano com citação e link; o teto padrão fixado pela medida |
| A2 | Verificador do teto no portão de entrega, com o teto no `kit.json` e a mensagem que diz para onde mover cada bloco | Harness com fixture: abaixo passa; acima barra; import e regra sem escopo contam; regra com escopo não conta. Mutação: verificador desligado deixa o harness vermelho |
| A3 | Passo 0 do `ambiente-ia.md`, e todo outro lugar que repita a leitura em toda tarefa, alinhados à skill | `grep` sem achado; leitura dos trechos |
| A4 | DOCUMENTACAO com o teto e o porquê, com as fontes; README só o necessário | `verificar-links.py` verde; leitura |
| A5 | Versão v1.8.0 | `sh testar.sh` e as duas rodadas do CI verdes, conferidas pelo `gh` |

**Etapa B, na F4**

| # | Entrega | Prova |
|---|---|---|
| B1 | Formato da regra com **Onde vale** e **Origem** no template, e o verificador que acusa regra nova sem os dois | Harness: regra sem escopo falha; regra antiga marcada passa. Mutação |
| B2 | Skill `promover` nos dois runtimes e, no Claude Code, a foto da memória e o aviso no Stop | Fixture: memória de correção que já existia e mudou dá aviso; memória nova não dá. A skill sai com um diff só de acréscimo e recusa duplicata |
| B3 | Caso de avaliação a partir da origem, o braço sem as regras marcadas no `avaliar.py`, o lembrete no `ATUALIZAR` quando a versão troca modelo, e as duas checagens no `spec-analyze` | Rodada de exemplo: regra plantada que o modelo atual não precisa aparece como candidata; regra necessária não aparece |
| B4 | Portão no servidor para GitHub e GitLab | Experimento do CI: PR de fixture com código sem spec barra, e com spec passa; projeto de outro host ou no modo `nada` não recebe a peça |
| B5 | Bloco de `CODEOWNERS` impresso pelo roteiro | Leitura do roteiro; o `spec-analyze` avisa a falta do bloco nos modos com git |
| B6 | Verificador de critério com teste e de ID único, no portão | Harness: critério citado passa; sem citação falha; com "não se aplica" passa; ID repetido falha. Mutação |
| B7 | DOCUMENTACAO, "Vários devs no mesmo projeto", com o como; e o piloto da F4 | Nota datada neste plano: conflitos antes e depois, tamanho do preâmbulo no fim, regras promovidas e retestadas, e o que travou |

### Como cada mudança chega ao projeto

| Mudança | Instalação | Atualização | Entrada (quem chega) |
|---|---|---|---|
| Teto | Verificador no portão, teto padrão no `kit.json` | Cópia direta e teto no `kit.json`. Se o projeto já passa, o `ATUALIZAR` mostra a soma e propõe os cortes item a item; até lá, o teto do projeto fica no `kit.json` com o motivo | Pelo git nos modos com git; senão, pelo `atualizar.py` |
| Passo 0 da doc | Template novo | O `ATUALIZAR` porta o parágrafo no `AMBIENTE-IA.md` do projeto | Pelo git ou pelo pacote |
| Formato da regra | Template novo | As regras existentes ganham a origem "anterior", sem outra mudança | Pelo git ou pelo pacote |
| `promover` e o aviso | Cópia direta | `atualizar.py` | Pelo git no modo `ambiente`; senão, pelo `atualizar.py` |
| Reteste | Nada a instalar: roda do kit, com a suíte do projeto | O `ATUALIZAR` lembra quando a versão troca modelo | Não se aplica |
| Portão no servidor | Oferecido pela condição da decisão 6 | O `ATUALIZAR` oferece uma vez | Pelo git |
| `CODEOWNERS` | Bloco impresso | Bloco impresso uma vez | Pelo git |
| Critério e ID | Verificador com bloco de instância (as pastas de teste) e etapa no portão | Cópia direta; o `ATUALIZAR` porta a instância | Pelo git ou pelo `atualizar.py` |

## 5. Ordem

A A1 decide o teto, e a A2 vem depois. A A3 corre junto com a A2, porque mexe em outros arquivos. A
A4 e a A5 fecham a etapa. Na F4, a B1 vem primeiro, porque a B2, a B3 e a B6 dependem do formato;
depois a B2 e a B3; a B4 e a B5 juntas; a B6; e a B7 no piloto, antes da versão.

## 6. Regras que valem para as duas etapas

- Mudança que mexe na instrução do agente passa pela avaliação, com o custo aprovado antes (decisão 9
  do programa).
- Mecanismo testado antes de texto, nos dois runtimes; o que só um deles suporta fica dito.
- Toda régua nova é provada por mutação: desligada, ela deixa o harness vermelho.
- Toda peça passa pelo `COMO-REPLICAR` e pelo `ATUALIZAR`, e só fica pronta depois de simular uma
  instalação nova e a atualização de um projeto na versão anterior.
- Peça sem alvo não se instala: o sinal fica no `maquina.json`.
- Aviso ao usuário só no fim da resposta.
- README só com o necessário; a DOCUMENTACAO leva o como e o porquê.

## 7. Fora do escopo

- **Uma decisão por arquivo.** A decisão já mora em plano que não se reescreve, e a lacuna fechada já
  sai do `estado.md` inteira. O conflito que vários devs criam é de ID, e a B6 o pega. Volta se o
  piloto medir conflito no `estado.md`.
- **Contexto por diretório.** Existe nativo no Claude Code (regras em `.claude/rules/` com escopo de
  caminho) e no Codex (`AGENTS.md` aninhado); falta conferir o OpenCode. Entra quando o teto barrar um
  projeto cujo conteúdo é de um módulo só.
- **Várias aplicações.** Nenhum estudo mede deriva entre repositórios, e hoje não há alvo. Com alvo, o
  núcleo usaria o manifesto do kit, dentro da infraestrutura autorizada. A decisão de 12/11 contra o
  repositório paralelo continua valendo.
- **Perfil por dev, ferramenta externa de contexto, contexto servido por MCP e memória
  sincronizada.** O Radar chama o prompt individual de anti-padrão, e memória que se espalha sem
  escopo é o risco que o estudo da memória mede.
- **Apagar regra automaticamente.** Ela sai sempre por decisão de gente, num PR.

## 8. Riscos

- **Projeto que já passa do teto ao atualizar.** O teto dele fica registrado no `kit.json` com o
  motivo, e o `ATUALIZAR` propõe os cortes. O portão não barra o que já estava lá até o projeto
  decidir.
- **Promoção que ninguém usa, ou que vira burocracia.** O gatilho por recorrência mantém o volume
  baixo, e o piloto mede.
- **Teste que cita o critério sem testá-lo.** O verificador prova presença, não qualidade; a qualidade
  é da revisão.
- **Reteste caro.** Roda só na troca de modelo, só nas regras marcadas, com o custo aprovado antes.
- **Evidência nova e pequena.** Vários estudos são de 2026, e um é de um repositório só. O que depende
  deles se mede na avaliação do kit antes de virar regra, e o resultado fica anotado neste plano.

## 9. Rollback

- Kit: `git revert` dos commits.
- Projeto: a etapa nova sai do bloco de instância do portão. A regra com escopo e origem continua
  legível sem o verificador.

## 10. Remoção definitiva

A origem "anterior ao formato" sai do template quando nenhum projeto ativo tiver regra sem origem, com nota
no CHANGELOG da versão que a remover.

## Fontes

Conferidas em 22/11/2026, no resumo do arXiv ou no texto da página. Número que só está no corpo do
artigo não entrou.

- Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents? (arXiv,
  12/02/2026, v3 de 29/09/2026): https://arxiv.org/abs/2602.11988
- On the Impact of AGENTS.md Files on the Efficiency of AI Coding Agents (arXiv, 28/01/2026, v2 de
  30/03/2026): https://arxiv.org/abs/2601.20404
- Context Rot in AI-Assisted Software Development (arXiv, 08/06/2026):
  https://arxiv.org/abs/2606.09090
- Documentation Drift in AI-Generated Pull Requests (arXiv, 19/10/2026):
  https://arxiv.org/abs/2610.27381
- Lessons Outlive Their Failures: A Case Study of Rules for AI Coding Agents (arXiv, 23/10/2026;
  exploratório, um repositório): https://arxiv.org/abs/2610.32578
- Agentic Context Engineering (arXiv, 06/10/2025, v3 de 29/03/2026):
  https://arxiv.org/abs/2510.04618
- The Memory Trap: Language Agents Overgeneralize from Benign Interactions (arXiv, 05/11/2026):
  https://arxiv.org/abs/2611.07554
- SkillsBench (arXiv, 13/02/2026, v4 de 14/06/2026): https://arxiv.org/abs/2602.12670
- Claude Code, memória (tamanho, imports, regras por caminho, memória por máquina e
  `/doctor prompt-audit`): https://code.claude.com/docs/en/memory
- Codex, AGENTS.md (arquivos aninhados): https://learn.chatgpt.com/docs/agent-configuration/agents-md
- Thoughtworks Radar, curated shared instructions for software teams (Adopt, abr/2026):
  https://www.thoughtworks.com/radar/techniques/curated-shared-instructions-for-software-teams
- Microsoft, Copilot plugins para várias aplicações (o custo de copiar arquivos para cada
  repositório):
  https://developer.microsoft.com/blog/enabling-consistent-ai-assisted-engineering-with-github-copilot-plugins/
- Anthropic, Effective harnesses for long-running agents (a lista de features com o status `passes`):
  https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
