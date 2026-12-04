# Frentes: dividir um plano entre devs sem um atrapalhar o outro

> **Substituído em 12/11/2026 por [121126-programa-revisado.md](121126-programa-revisado.md).** O que segue é histórico da sessão.
>
> 12/11/2026 · kit `prumo` · status: absorvido em parte em 04/12/2026 pela D10 do [041226-4-otimizacao-pela-f0](041226-4-otimizacao-pela-f0.md), que aprovou dele o branch por frente, o commit por tarefa verde, o rebase na `origin/desenv` e o `merge --ff-only` ao fim da etapa, o CHANGELOG por frente, o worktree por frente e o conflito em arquivo alheio que para a etapa; a trava `.claude/frente` (linha 152) fica para depois
> Faz parte do [programa kit profissional](121126-kit-profissional.md): os hubs entram na F1, a
> trava nos dois runtimes na F2, o validador e o trailer na F3.
> **A amostra vem de uma cópia local desatualizada de um projeto com dois devs.** Ela dá uma noção, não a medida, e
> é preciso validar na máquina onde os projetos da empresa rodam.

## 1. O problema

Dois devs trabalham num plano gerado pela IA, e os sintomas aparecem em quatro momentos:

- **No início**, ninguém sabe onde começam as tarefas de cada um.
- **Durante o trabalho**, um mexe no que o outro está mexendo.
- **No merge**, o que passou no branch quebra no main.
- **No fim**, não se sabe quando o plano acabou nem quem o fecha.

## 2. O que o histórico mostra

A fonte é a cópia local de um projeto com dois devs, últimos 180 dias.

- Dois devs ativos juntos em 4 de 6 semanas, cada um no seu branch pessoal, que desce para o de integração.
- 14 arquivos foram tocados pelos dois. Os conflitos de merge caíram em dois lugares:
  - o **modelo de domínio**;
  - um **componente compartilhado**.
- Os dois também mexeram no `routes/api.php`, que é o registro central de rotas, e numa migration
  antiga.

A colisão não é aleatória. Ela cai em três lugares previsíveis:

- **contrato compartilhado:** modelo, migration, tipos;
- **arquivo-hub:** rotas, menu, permissões, lang, dependências;
- **componente comum.**

## 3. O que o mercado faz

As fontes foram conferidas.

- **Spec Kit:**
  - as tarefas se agrupam por história, cada uma testável sozinha;
  - o time faz junto as fases "Setup" e "Foundational";
  - depois, "Developer A: User Story 1, Developer B: User Story 2", e "Stories complete and
    integrate independently".
- **DORA (trunk-based development):** no máximo 3 branches ativos, branch que vive horas, merge no
  tronco ao menos uma vez por dia e teste antes do merge.
- **Fowler:**
  - o que dói num merge grande é a incerteza;
  - o conflito semântico compila e quebra em execução;
  - o trabalho incompleto se esconde ligando a *keystone interface* por último, ou atrás de uma
    feature flag;
  - um mainline saudável exige uma suíte de testes rápida.
- **CooperBench** (já no estudo do kit): entre agentes, a falha é de expectativa e compromisso, não
  de merge. O remédio é contrato explícito e checagem de integração, e vale igual para pessoas.

## 4. A spec corrige isso?

Em boa parte, sim. Para agentes, o kit já tem quase tudo:

- um dono por arquivo e um dono por contrato;
- contrato primeiro;
- dependência só por dado ou por contrato;
- um validador que cobra essas regras.

Falta levar essas regras do mundo dos agentes (uma árvore só, minutos) para o mundo das pessoas
(branches separados, dias).

Uma parte do problema, porém, não é de spec, e sim de fluxo de git: **o branch por pessoa, de vida
longa, causa boa parte da dor**, e nenhuma spec corrige isso sozinha (5.5).

## 5. O desenho: a frente

Uma **frente** é a parte do plano que cabe a um dev. Ela reúne:

- histórias inteiras, em fatia vertical (tela, API e teste);
- os arquivos que só ela escreve;
- os contratos que ela apenas lê;
- um branch curto;
- um critério de pronto.

A frente é para pessoas. A onda continua sendo para agentes, dentro de cada frente.

### 5.1 No plano

O cabeçalho ganha `devs: 2`, e cada tarefa ganha `frente: 0 | 1 | 2`.

- **Frente 0, a fundação.** Reúne todo `possui` (modelo, migration, tipos, contrato de API), todo
  arquivo-hub e toda dependência nova. É pequena de propósito: um dev a faz, ou dois em par, e ela
  entra no main antes de as outras frentes começarem. **É o início do plano.**
- **Frentes 1 a N.** Cada uma reúne histórias inteiras, e nenhuma começa antes de a frente 0 estar
  no main.
- **Fechamento.** É uma tarefa com dono nomeado, que depende de todas as frentes. Ela:
  - liga a keystone (rota no menu ou flag);
  - roda o roteiro de tela no main;
  - atualiza o `produto.md`;
  - arquiva a feature.

  **É o fim do plano.**

### 5.2 O que o validador cobra

O `verificar-plano.sh` cobra estas regras, cada uma com fixture nos dois sentidos:

| Regra | Por quê |
|---|---|
| Com `devs` > 1, toda tarefa tem `frente` | Sem isso, volta a pergunta "de quem é?" |
| `possui` e arquivo-hub só aparecem na frente 0 | Foi onde a amostra colidiu |
| Uma tarefa da frente i depende só da frente 0 ou da própria frente i | Dependência cruzada é contrato disfarçado: ela sobe para a frente 0 |
| O `escreve` de frentes diferentes não se cruza | Um dono por arquivo, agora também entre pessoas |
| Uma história fica inteira numa frente só (aviso) | Fatia horizontal faz um dev esperar o outro |
| As frentes ficam equilibradas (aviso quando uma passa de 1,5× a outra) | Senão um termina e fica parado |
| Existe `fechamento` com dono, dependendo de todas as frentes | O fim deixa de ser difuso |
| Plano sem largura para dividir declara `motivo_frente_unica` | Nem todo plano divide, e forçar a divisão custa mais do que rende |

A opção `--frentes` imprime o **cartão** de cada dev:

- as tarefas da frente;
- os arquivos que ele escreve e os contratos que ele lê;
- os arquivos proibidos para ele;
- o branch sugerido (`frente/<feature>-<n>`);
- a condição de início e a de pronto.

O cartão é o prompt do agente daquele dev.

A lista de arquivos-hub fica no `kit.json` do projeto (instância, F1). Ela tem duas origens:

- **Proposta na instalação, pelo stack.**
  - Laravel: `routes/*.php`, `config/`, o seeder principal, `lang/` e `composer.json`.
  - Quasar: `src/router/`, `src/boot/`, `src/i18n/` e `package.json`.
- **Sugerida pelo git:** arquivo tocado por dois ou mais autores no mesmo período, a mesma conta
  que expôs a amostra.

### 5.3 Estado pelo git, não por arquivo editado

Cada commit leva o trailer `Tarefa: T-xxx`, no mesmo molde do `Spec-OK:`. O validador lê o
`git log`:

- se o trailer está no main, a tarefa está concluída e integrada;
- se está só no branch da frente, a tarefa está feita, mas não integrada.

Isso dá três ganhos:

1. Ninguém edita status à mão, então o arquivo do plano não conflita.
2. Funciona na empresa: a `spec/` não vai para o repositório, mas a mensagem de commit vai.
3. O fim fica objetivo: todos os trailers estão no main e o fechamento foi feito.

O `commit-msg` cobra o trailer nos branches `frente/*`, com fixture.

### 5.4 Trava de frente

A frente ativa fica gravada em `.claude/frente`, um arquivo local, fora do git. A trava é um hook
`PreToolUse` de Edit e Write no Claude Code, com o equivalente no plugin do OpenCode. Ela barra
duas escritas:

- em arquivo de outra frente;
- em arquivo-hub fora da frente 0.

A recusa explica o motivo: "arquivo da frente 2; mudança de contrato vira tarefa da frente 0". Há
um escape explícito, com motivo, e o uso fica registrado. **É o que impede o agente de um dev de
"ajudar" no arquivo do outro.**

### 5.5 Fluxo de git

Isto é recomendação, não trava:

- **Branch por frente, não por pessoa.** O branch vive pouco e volta ao main a cada tarefa, ou ao
  menos uma vez por dia (DORA).
- **O incompleto entra escondido.** A keystone só é ligada no fechamento (Fowler), então o merge
  frequente não expõe tela pela metade.
- **O portão roda no MR.** O CI do projeto roda o `verificar-entrega.sh`, e é isso que garante que
  nada quebra entre commits.
- **Contrato que precisa mudar no meio** faz o trabalho parar: a mudança vira tarefa da frente 0, e
  os dois fazem rebase.

### 5.6 Onde o plano mora para os dois

| Modo da camada | Onde o outro dev lê o plano |
|---|---|
| `repo` | A feature entra no MR da frente 0, e o plano chega junto com os contratos |
| `paralelo` | No repositório da camada, num remoto privado que os dois acessam |
| `nenhum` | O cartão de cada frente vai numa issue do GitLab, e o MR fecha a issue |

## 6. O dia a dia, em um exemplo

1. Você planeja com `devs: 2`. O validador fica verde e imprime a frente 0 e dois cartões.
2. Um dos dois faz a frente 0 (contratos, migration, rotas com stub) e abre o MR. O outro revisa na
   hora.
3. Com a frente 0 no main, cada um cria a sua frente a partir dele (`frente/<feature>-1` e
   `frente/<feature>-2`), grava a frente ativa e entrega o cartão ao próprio agente.
4. Cada tarefa vira um commit com `Tarefa:`. O branch volta ao main ao menos uma vez por dia, com o
   portão verde no MR.
5. O dono do fechamento liga a tela, roda o roteiro e arquiva a feature. O validador lê o git e
   responde "0 pendentes".

## 7. Entrega e prova

- **Fixtures do validador:**
  - `passa-duas-frentes`;
  - `reprova-hub-fora-da-fundacao`;
  - `reprova-dependencia-cruzada`;
  - `reprova-arquivo-em-duas-frentes`;
  - `reprova-sem-fechamento`;
  - `passa-frente-unica-com-motivo`.
- **Trava de frente**, com fixture nos dois runtimes.
- **`commit-msg`** cobrando o trailer, com fixture.
- **Prova real:** um plano de 2 devs num projeto da empresa, na máquina certa. A medida é
  quantos arquivos os dois tocam e quantos conflitos de merge acontecem, antes (pelo histórico) e
  depois.

## 8. Decisões do usuário

- **DU-1.** Na empresa, o plano compartilhado vai para um repositório privado da camada (modo
  `paralelo`, com remoto) ou para uma issue do GitLab?
- **DU-2.** O outro dev usa o kit? Se não usa, o cartão da frente dele precisa se explicar sozinho,
  para quem não tem a `spec/`.
- **DU-3.** Trocar o branch por pessoa pelo branch por frente. Isso é acordo de
  equipe, não código.

## 9. Fontes

- Spec Kit, modelo de tarefas: https://github.com/github/spec-kit/blob/main/templates/tasks-template.md
- DORA, trunk-based development: https://dora.dev/capabilities/trunk-based-development/
- Fowler, *Patterns for Managing Source Code Branches*: https://martinfowler.com/articles/branching-patterns.html
- CooperBench, arXiv 2601.13295: https://arxiv.org/abs/2601.13295

## 10. Respostas do usuário e o fluxo de git (12/11/2026)

### DU-1. Hoje o plano é passado por mensagem e cada um o copia para o próprio `docs/plans`

Isso deixa três cópias sem dono. O padrão de mercado é o plano morar no **rastreador de issues da
forja**, ligado ao código:

- uma issue para o plano e uma por frente, cada uma com o cartão e um responsável;
- o branch nasce da issue e o MR fecha a issue (`Closes #N`);
- o board mostra quem está em quê;
- a mensagem fica para a conversa.

O kit exporta e importa o plano por `glab` (e `gh` nos projetos do GitHub). Os dois faltam no
container de desenvolvimento e entram na F2. A cópia local passa a ser cache: o cabeçalho dela aponta a issue, que
é a fonte.

**Ponta que continua aberta:** a issue resolve o plano, não a spec viva. O `produto.md`, as regras e
as convenções divergem entre as máquinas enquanto não morarem num lugar comum. Para N devs, é
preciso um repositório só da camada de IA, compartilhado (modo `paralelo` com remoto comum).

### DU-2. Todos usam o mesmo kit, e no futuro serão N devs

O desenho já trabalha com N frentes. Muda uma coisa: os IDs passam a levar o número da issue
(`T45-03`, `AC45-02`) e ficam únicos no repositório sem depender de spec compartilhada. O cartão
continua se explicando sozinho, porque é o prompt do agente.

### DU-3. Branch por pessoa contra branch por mudança

Hoje, na amostra:

- Os branches pessoais são permanentes. Houve 38 merges de um e 9 do outro para o de integração, e um
  deles juntou 24 commits de 16 dias.
- Há três ramos de ambiente.
- O `main` não muda desde 08/2025.

São seis ramos longos, e o DORA recomenda no máximo 3 ativos.

O mercado trabalha com branch por mudança. GitHub Flow, DORA, GitLab e o próprio autor do GitFlow
(nota de 2020, para apps web) convergem nisso:

- um único ramo de integração, protegido, em que só se entra por MR com pipeline verde e revisão;
- um branch curto por mudança, criado do principal atualizado, com o número da issue no nome e
  apagado no merge;
- **ambiente é deploy, não branch:** homologação é o deploy do principal, e produção é o deploy de
  uma tag `vX.Y.Z` (o módulo de release do kit já cobra tag no deploy).

Há dois níveis de adoção:

- **Mínimo**, que cabe em qualquer regra da empresa: o branch por pessoa acaba, e entram
  branches curtos por mudança, com MR para o branch de integração. Ramo de ambiente só recebe promoção, nunca
  trabalho direto.
- **Completo:** um ramo de integração protegido, com deploy por pipeline e tag.

Mecanismos, sem depender de lembrar:

- branch protegido e "pipelines must succeed" no GitLab;
- "delete source branch" ligado por padrão;
- o `pre-push` do kit avisa push direto em ramo de ambiente e branch que não volta ao principal há
  mais de 2 dias;
- o portão do MR roda os comandos do próprio projeto no `.gitlab-ci.yml` (lint e testes). Esse
  arquivo não é material de IA.

## 11. Cenário com restrições (12/11/2026)

### As restrições

Vêm do usuário e da cópia local, que está desatualizada:

- o `.gitlab-ci.yml` é intocável, e hoje só tem o job `gerar_imagem`, sem lint nem teste;
- outra pessoa cria as tarefas no rastreador, a partir do plano entregue no padrão dele;
- o fluxo por branches de ambiente (integração, homologação, produção) é regra da casa;
- nenhum commit cita o rastreador;
- o cenário vale só para os projetos com essas restrições.

### Como cada peça se adapta

| Peça | Neste cenário |
|---|---|
| Plano compartilhado | Cada frente vira uma tarefa no padrão rastreador, exportada pelo validador (`--rastreador`) e criada por quem gerencia o rastreador. O número dela volta para o plano |
| Granularidade | Uma tarefa do rastreador é uma frente (ou uma história). As tarefas do grafo, de 2 a 5 minutos, ficam locais |
| Ligação com o código | O branch `<nº da tarefa>-<slug>` sai do branch de integração, o commit leva `refs #<nº>` (a palavra-chave nativa do rastreador) e o MR vai para o branch de integração com "delete source branch" marcado |
| Status | O da frente vem do `refs #<nº>` no branch de integração. O das tarefas fica no plano local do dono da frente, que é o único a editá-lo e por isso não há conflito |
| Portão | Sem CI, o `pre-push` roda o `verificar-entrega.sh` no branch de trabalho antes de subir |
| Fluxo | GitLab Flow com branches de ambiente, que é regra da casa e estratégia reconhecida. Só o branch por pessoa sai |
| Artefato compartilhado | Só leva o vocabulário da equipe (`refs #`). Os IDs `T-` e os trailers do kit ficam locais, e o escape do `spec-acompanha` também passa a ser local |
| Release por tag | Desligado, porque o deploy é pelo `main` |

### A spec compartilhada: separar por natureza

| O quê | Natureza | Onde pode morar |
|---|---|---|
| `produto`, `regras`, `convenções`, `glossário` | Documentação técnica do sistema | No repositório, como documentação (docs-as-code), apresentada pelo que é: documentação |
| Histórias e critérios de aceite | Requisito da equipe | Na tarefa do rastreador |
| Plano, grafo, frentes, `estado`, `roteamento` | Estado de trabalho do dev | Na camada privada, compartilhada ou local |
| `CLAUDE.md`, `.claude/`, agentes, hooks | Ferramenta do dev | No plugin do kit (F2) e na configuração local |

Se a documentação técnica não puder entrar no repositório, ela vai para uma camada compartilhada,
que pode ficar em dois lugares:

- **GitLab da empresa:** a informação fica sob custódia da empresa e sobrevive a troca de
  equipe.
- **GitHub pessoal:** põe informação da empresa numa conta pessoal. É um risco de governança,
  independente da questão da IA.

### Pendências

- Um exemplo de tarefa no padrão rastreador que vocês usam, para servir de modelo ao exportador.
- A decisão do usuário sobre a documentação no repositório e sobre onde fica a camada.

## 12. Planos no repositório, delta da spec e o padrão rastreador (12/11/2026)

### O que vai para o repositório

**Decisão do usuário:** neste cenário, só `docs/plans/` vai para o repositório. A spec fica fora.

O plano passa a carregar o que hoje fica na feature local:

- histórias e critérios;
- o grafo com as frentes;
- o **delta da spec**: o "O que muda na spec" do SPECIFY, em formato aplicável (ADICIONAR,
  ALTERAR, REMOVER, por arquivo e seção). É o modelo de deltas do OpenSpec.

### Como a spec de cada dev converge

Cada dev aplica na sua spec local os deltas dos planos que entraram no branch de integração. Quem aplica é um
script, coberto por fixture, e o kit registra quais deltas já foram aplicados. Os mesmos deltas na
mesma ordem dão a mesma spec em toda máquina. Um dev novo recebe a spec base uma vez, por canal
privado, e aplica os deltas daí em diante.

O índice `docs/plans/README.md` vira ponto de conflito quando compartilhado. Por isso ele passa a
ser gerado, e não versionado. Com o nome do plano em data ISO, o `ls` já ordena.

### O padrão do rastreador

O formato da tarefa (título, campos e estimativa) é o do rastreador do projeto. Ele é resposta da
instalação e fica no projeto, não no kit.

O exportador gera uma linha por frente nesse formato, com a tarefa-mãe e a estimativa em horas
confirmada pelo dev. O número que for criado volta para o plano e dá nome a duas coisas:

- o branch, `<nº>-<slug>`;
- a referência nos commits, `refs #<nº>`.
