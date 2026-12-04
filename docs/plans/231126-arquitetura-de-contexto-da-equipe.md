# Arquitetura de contexto da equipe: papéis, escolhas e caminho de escala

> 23/11/2026 · kit `prumo` · status: proposto em 04/12/2026, sobre a etapa 1 do plano de escala, que segue proposto · revisado em 23/11/2026 com o modelo de várias stacks
> Proposta para uma equipe de 10 devs em 4 aplicações, com 3, 2, 1 e 4 devs. Os apps usam Laravel com
> Quasar ou Spring Boot com Angular, e outras stacks podem vir. Os microsserviços compartilhados são
> Spring Boot, rodam no ambiente de teste, e os devs os chamam sem cloná-los. Cada app tem regras de
> negócio, termos e rotas próprios. Concretiza, para esse cenário, a etapa 1 do
> [plano de escala organizacional](221126-escala-organizacional.md) e usa as peças do
> [plano de contexto de time](221126-contexto-de-time.md), sem alterar nenhum dos dois. Pronto quando:
> - cada informação compartilhada tem um lugar, um dono, uma versão e uma checagem;
> - cada projeto declara a sua stack e recebe o pacote dela, e pacote só existe com dono e com prova;
> - o agente de qualquer dev, nos dois runtimes, acha o contrato atual de qualquer microsserviço sem
>   clonar o serviço e sem carregar todos os contratos;
> - quebra de contrato é barrada antes do deploy;
> - o piloto mediu custo e acerto antes de estender aos outros apps.
>
> Versão: a fase 0 é configuração da equipe, sem versão do kit. A fase 1 tem versão própria e muda a
> decisão 4 do [programa](191126-programa-kit-compartilhavel.md) (seção 4.1).

## 1. O problema

A equipe lida com sete tipos de informação, cada um com escopo, dono e ritmo de mudança próprios:

| Informação | Vale para | Muda quando | Exemplo |
|---|---|---|---|
| Processo, travas e verificadores | Todo projeto de qualquer equipe e de qualquer stack | Sai versão do kit | SPECIFY, portão de entrega |
| Convenções de cada stack | Os projetos daquela stack | A stack muda, ou a equipe decide | Como se organiza um controller no Spring Boot ou no Laravel |
| Padrão comum da equipe | Todos os apps e serviços | A equipe decide | Desenho de API, formato de erro, segurança, versionamento de contrato |
| Contrato de cada microsserviço | Quem o consome | A cada merge do serviço | Endpoints, payloads, erros |
| Mapa dos serviços | Todos | Nasce ou morre um serviço | Nome, dono, URL de teste, quem consome |
| Regras de negócio, termos e rotas | Um app | A cada feature | O glossário do app |
| Preferência pessoal | Um dev | O dev quer | Idioma das respostas |

**A regra que organiza tudo:** cada informação mora onde o dono dela trabalha, muda no ritmo dela e
chega ao agente sob demanda. O erro comum é o contrário: juntar tudo num arquivo ou num banco central,
que envelhece no ritmo do mais lento e custa em toda chamada.

## 2. A proposta numa tabela

| Camada | O que guarda | Mora em | Dono | Chega ao agente por | Garantido por |
|---|---|---|---|---|---|
| Kit: núcleo | Processo, spec, planos, mecanismo das travas e dos verificadores, medidores, avaliação e atualização | Repositório `prumo`, clonado uma vez por máquina | Mantenedor do kit | Instalação e atualização em cada projeto | Testes e CI do kit |
| Kit: pacotes de stack | O que muda por tecnologia: comandos do portão, como achar rotas e entidades, comandos perigosos, checagens da auditoria e convenções iniciais | O mesmo repositório, um pacote por stack (hoje: Laravel com Quasar, provado; Spring Boot com Angular, a construir) | Dono de cada pacote | A instalação escolhe o pacote pela stack que o projeto declara no `kit.json` | Fixtures e avaliação por pacote |
| Padrões da equipe | Regras comuns e por stack (com porquê, onde vale e origem), skills compartilhadas, verificadores da equipe, modelos de CI e o índice de serviços | Repositório `padroes` da equipe, com tags | Dono dos padrões; `CODEOWNERS` por área e por stack | Cópia reconciliada em cada projeto, fixada numa versão (na fase 0, à mão) | CI do `padroes` e CI de cada projeto |
| Lint e formatação | O que do padrão dá para checar no código | Pacotes versionados no gerenciador de dependências de cada stack | Dono dos padrões e dono do pacote de stack | O erro do lint no portão | Portão e CI |
| Contrato de cada microsserviço | Endpoints, payloads e erros | Gerado do código: springdoc-openapi no Spring Boot (servido em `/v3/api-docs` e exportado no build pelo plugin do Maven) ou Scramble no Laravel; o arquivo exportado é versionado no repositório do serviço | Dono do serviço | A skill `microsservicos`, que lê só o trecho necessário | oasdiff no CI do serviço; tipos gerados no CI do front: openapi-typescript no Quasar, gerador `typescript-angular` no Angular |
| Índice de serviços | Nome, para que serve, dono, URL de teste, rota do contrato, quem consome e eventos | Um arquivo no `padroes` | O dono de cada serviço mantém a sua linha; o dono dos padrões aprova | A skill `microsservicos` | Checagem diária no CI do `padroes`: cada URL responde com um OpenAPI válido |
| Spec do app | Regras de negócio, termos, rotas, features e estado | `spec/` do app, no modo de git que o [plano 5](191126-5-spec-no-git-e-segundo-dev.md) define | Dono do app | Leitura proporcional do kit | Verificadores do kit e PR |
| Pessoal | Preferências e memória automática | A máquina do dev | O dev | Carregamento automático | Promoção por PR, quando vira regra do time |

## 3. Papéis das pessoas

| Papel | Quem, neste cenário | Decide | Não decide |
|---|---|---|---|
| Mantenedor do kit | Quem mantém o prumo | O núcleo e a interface entre o núcleo e os pacotes | Conteúdo da equipe e o conteúdo de um pacote que ele não usa |
| Dono do pacote de stack | Um dev de cada stack em uso: hoje, um de Laravel com Quasar e um de Spring Boot com Angular | Comandos, nomes, travas, checagens e convenções iniciais da stack, com fixtures e avaliação | O núcleo |
| Dono dos padrões | Um titular e um suplente | Aprova mudança no `padroes`, lança tag e cuida do índice | Regra de negócio de app |
| Dono de área | Um por back, front e segurança, e um por stack, pelo `CODEOWNERS` do `padroes` | Revisa a mudança da sua área | O que está fora da área |
| Dono do serviço | O time que mantém o microsserviço | Contrato, linha no índice e aviso de mudança aos consumidores | Padrão da equipe |
| Dono do app | Quem lidera cada um dos 4 times | A spec do app e o `AGENTS.md` dele | Padrão da equipe e contrato de outro serviço |
| Campeão de IA | Um ou dois devs, de preferência de stacks diferentes | Propõe: junta o erro repetido, abre o PR de promoção, roda a medição e acompanha o custo | Não aprova a própria proposta |
| Dev | Todos | Usa, e propõe por PR | Nada sozinho no que é compartilhado |

**Quem propõe não aprova, e a rotina é aprovada pelo CI, não por pessoa.** Numa equipe de 10, uma
pessoa acumula papéis, e a separação mínima é que o autor não aprova a própria mudança. O CI cobre o
resto: "Without automated gates, you either bottleneck through a central team or you accept quality
drift" (AutoScout24).

| Ação | Quem faz | Quem aprova | Quem é consultado | Quem é avisado | O que o CI confere |
|---|---|---|---|---|---|
| Mudar padrão comum | Dev ou campeão | Dono dos padrões | Donos de área | Todos | Formato, testes do `padroes` |
| Mudar padrão de uma stack | Dev da stack | Dono dos padrões | Dono do pacote da stack | Devs da stack | O mesmo |
| Mudar contrato de serviço | Dev do serviço | Dono do serviço | — | Donos dos apps que consomem | Quebra sem versão nova |
| Mudar regra de negócio | Dev, com o PO | Dono do app | PO | Time do app | Portão do kit |
| Promover erro repetido | Campeão | Dono dos padrões ou do app | Quem corrigiu o erro | Todos | Formato da regra |
| Lançar versão do kit | Mantenedor do kit | Mantenedor do kit | Donos de pacote | Todos | Testes e CI do kit |
| Criar pacote de stack | Dono do pacote | Mantenedor do kit | Dono dos padrões | Todos | Fixtures e avaliação do pacote |
| Subir um degrau de escala | Dono dos padrões | Gestão | Campeão e mantenedor do kit | Todos | A medição que justifica |

## 4. As escolhas, com as alternativas

### 4.1 Uma stack ou várias

| Opção | Vantagem | Desvantagem |
|---|---|---|
| a. Kit calibrado numa só stack (como hoje) | Instruções profundas e provadas | Deixa de fora metade da equipe e os microsserviços |
| b. Kit "genérico", sem stack | Serve a qualquer projeto no papel | Instruções vagas, e o agente volta a improvisar. Ao gerar contexto para cerca de 3.900 repositórios, a Cloudflare errou mais "especially for polyglot repos or unusual build setups" |
| c. Um kit por stack, copiado | Cada stack anda sozinha | O núcleo diverge; correção feita num kit não chega ao outro; manutenção dobrada |
| **d. Núcleo independente mais pacotes de stack (escolhida)** | Um núcleo só; instruções executáveis em cada stack; cada pacote tem dono que usa a stack | Uma interface entre núcleo e pacote para manter; fixtures e avaliação por pacote |

**Por que a opção d:** o kit já é quase todo independente de stack. Numa busca pelos nomes da stack
(artisan, composer, Eloquent, Pint, Quasar, Laravel), só 14 dos 143 arquivos do kit os citam, e o
acoplamento se concentra em dois: a trava de comandos perigosos, com 11 menções, e o roteiro de
instalação, com 8. As peças que dependem de stack (portão, inventário, documentação) já são modelos com
um bloco de instância. A stack vira mais uma condição de instalação, ao lado das que o manifesto já tem
(runtime e módulos opcionais).

**O que muda por pacote:**

| Peça | Laravel com Quasar | Spring Boot com Angular |
|---|---|---|
| Contrato | Scramble | springdoc-openapi, em `/v3/api-docs`, exportado pelo plugin do Maven |
| Tipos no front | openapi-typescript | Gerador `typescript-angular`, ou openapi-typescript |
| Comandos perigosos na trava | `migrate:fresh`, `migrate:reset`, `migrate:rollback`, `db:wipe` | Os equivalentes da stack, como o `clean` do Flyway, que "drops all objects in the configured schemas", a levantar pelo dono do pacote |
| Inventário | Rotas do Laravel, modelos, router do Quasar | Controllers, entidades, router do Angular |
| Portão | Lint e formatador do PHP e do front | Lint, formatador e build da stack Java e do Angular |

**A fronteira entre as stacks é o contrato.** O OpenAPI é a única coisa que todas falam. Por isso o
oasdiff, o índice e a skill são os mesmos para qualquer serviço, e só o gerador muda.

**Decisão do programa que muda.** A decisão 4 do programa diz que a instalação continua calibrada para
Laravel com Quasar e que a doc não promete outra stack. Com esta proposta, ela passa a dizer: núcleo
independente de stack; pacote provado, Laravel com Quasar; em construção, Spring Boot com Angular; outra
stack, só com projeto real, dono e prova. A instalação numa stack sem pacote para e diz isso, em vez de
improvisar. A mudança se registra no programa quando esta proposta for aprovada.

### 4.2 Onde mora o padrão da equipe e como ele chega a cada projeto

O `padroes` tem uma parte comum (desenho de API, formato de erro, segurança, versionamento de contrato,
processo de PR) e uma parte por stack. Cada projeto recebe a comum e a da sua stack.

| Opção | Vantagem | Desvantagem |
|---|---|---|
| **a. Cópia reconciliada pelo kit (escolhida)** | Um canal para os dois runtimes e para todas as stacks; versão fixada por projeto; a mudança aparece no diff do PR; edição local vira `fork` e é barrada; funciona sem rede e no projeto cujo cliente não aceita material de IA no git (a cópia fica local) | Pede o desenvolvimento da fase 1; até lá, a cópia é à mão |
| b. Marketplace de plugins do Claude Code | Nativo, versionado, em Trial no Radar da Thoughtworks; usado pela AutoScout24 | Só Claude Code. Cada dev instala o plugin; `enabledPlugins` no repositório não instala; sem aumentar a versão, ninguém recebe a mudança; a atualização automática vem desligada; o `CLAUDE.md` da raiz do plugin não é carregado |
| c. Configuração do OpenCode por URL ou gerenciada | Aponta para um lugar só | Só opencode; instrução por URL fora do ar é pulada em silêncio |
| d. Submódulo git | Versão fixada | Atrito no dia a dia, e é fácil esquecer de atualizar |
| e. Configuração gerenciada por máquina | Ninguém sobrescreve | Vale para todo projeto da máquina, inclusive os de cliente; exige gestão de máquinas |
| f. Wiki com instruções para copiar | Fácil de começar | Deriva de versão: é o problema que levou a Thoughtworks a recomendar o marketplace |

**Por que a opção a:** é o único caminho que serve aos dois runtimes e a todas as stacks com versão por
projeto, revisão no diff e detecção de edição local, e usa um mecanismo que o kit já tem testado. A
opção b vira a recomendada se a equipe passar a usar só o Claude Code. A gestão de máquinas (opção e)
fica para política de segurança, não para texto de padrão. O lint e o formatador seguem o caminho
próprio de cada stack: pacote versionado no gerenciador de dependências.

### 4.3 Como o agente conhece os microsserviços

| Opção | Vantagem | Desvantagem |
|---|---|---|
| a. Endpoints escritos no `AGENTS.md` | Sempre à vista | Custa em toda chamada de todos, envelhece em semanas, e contexto velho puxa o modelo para endpoint que não existe mais |
| b. Repositório de catálogo com cópias dos contratos | Funciona sem rede | Cópia envelhece, e é uma segunda fonte da verdade |
| **c. Contrato ao vivo do ambiente de teste, por skill (escolhida)** | Atual por construção, porque é servido pelo serviço que está rodando; nenhuma infraestrutura nova; os dois runtimes; carrega só o trecho que a tarefa usa | Depende do ambiente de teste no ar; o teste pode estar à frente da produção; sem identidade nem log por chamada |
| d. MCP interno de leitura | Identidade, log, credencial fora da máquina, política aplicada em tempo de execução | Um servidor para operar e proteger |
| e. Catálogo (Backstage) com MCP | Escala para milhares de serviços: é o caso da Cloudflare | Desproporcional para 10 devs |
| f. Neo4j ou GraphRAG | Perguntas globais e de vários saltos | Perde em fato simples, gasta de 44 a 377 vezes mais tokens por pergunta, e o grafo extraído por LLM pula arquivos (ver o plano de escala organizacional) |
| g. Clonar todos os serviços | Acesso total ao código | Custo de máquina e de manutenção, e não diz o que está rodando |

**Por que a opção c:** o contrato é gerado do código e servido pelo próprio serviço, então não há cópia
para envelhecer, e isso vale igual para um serviço Spring Boot (springdoc) ou Laravel (Scramble). O
agente lê três degraus: uma linha no `AGENTS.md` que aponta a skill; o índice, com uma linha por
serviço; e só o caminho do contrato que a tarefa usa (`jq '.paths["/pagamentos"]'`), nunca o arquivo
inteiro. As opções d, e e f ficam como degraus seguintes, com gatilho (seção 6).

### 4.4 Skill ou MCP

- **A regra da Anthropic:** "If you're explaining how to do something, that's a skill. If you need
  Claude to access something, that's MCP." Ler um contrato aberto na rede interna é um acesso simples,
  e uma skill com um script de `curl` o resolve. O OpenCode lê skills de `.claude/skills`, então a mesma
  skill serve aos dois runtimes.
- **Token não decide:** uma medição de praticante achou MCP e CLI com "more or less the same token
  consumption".
- **O MCP vale quando entra controle:** contrato que exige autenticação, log por pessoa, credencial que
  não pode ficar na máquina ou dev fora da rede.
- **Quando vier, poucas ferramentas e só de leitura.** Definições de ferramenta já chegaram a 134 mil
  tokens na Anthropic, e o acerto na escolha "degrades with more than 30-50 tools loaded at once". Um
  MCP gerado com uma ferramenta por rota repete o erro. Bastam três ou quatro: listar serviços, buscar
  serviço, buscar endpoint e ler o trecho do contrato.
- **Controles mínimos, da especificação e da OWASP:**
  - só leitura na primeira versão, sem confiar na anotação de só leitura vinda do servidor ("clients MUST
    consider tool annotations to be untrusted unless they come from trusted servers");
  - token emitido para o servidor, de escopo mínimo, nunca repassado ("MCP servers MUST NOT accept any
    tokens that were not explicitly issued for the MCP server");
  - versão fixada e definição das ferramentas conferida a cada mudança, contra o "rug pull";
  - log de cada chamada;
  - busca só nos hosts do índice;
  - conteúdo do contrato tratado como dado, nunca como instrução.

### 4.5 Como se garante o "deve"

Há quatro níveis, do mais fraco ao mais forte:

1. **Texto no `AGENTS.md` ou na skill:** orienta, mas é violado. Uma instrução convertida em checagem
   executável chega a 88,3% de conformidade, contra 67,0% do texto (ContextCov).
2. **Trava local do kit:** barra na máquina, mas o `--no-verify` a pula. Os comandos que ela barra vêm do
   pacote da stack.
3. **CI reutilizável do `padroes`,** fixado por SHA ou tag em cada projeto: portão do kit, lint e
   verificadores da equipe. É a autoridade.
4. **Contrato:** no serviço, o oasdiff barra a quebra antes do deploy. Ele precisa de `fail-on`
   definido, porque "Empty never fails", e pode falhar só quando a quebra vem sem a versão maior no
   `info.version`. No front, os tipos gerados do contrato (openapi-typescript com `--check` no Quasar;
   `typescript-angular` no Angular) fazem a mudança de contrato quebrar o build do consumidor, em vez de
   quebrar em produção.

### 4.6 O contexto de cada app

O kit continua dono da camada do app: `spec/` com regras de negócio, termos e rotas, `AGENTS.md` curto
(o Claude Code recomenda menos de 200 linhas) e leitura proporcional. O projeto declara back e front em
separado no `kit.json`, porque as combinações variam e há projeto só de back, como os microsserviços. O
que a equipe compartilha entra por ponteiro: uma linha para os padrões e uma para a skill de serviços.
Repositório de cliente que não aceita material de IA fica no modo `nada` do plano 5, e a cópia dos
padrões fica local.

### 4.7 O aprendizado da equipe

A memória automática continua pessoal: memória que se espalha sem escopo generaliza errado (The Memory
Trap). Erro repetido vira regra por PR, no `padroes` (na parte comum ou na da stack) ou na spec do app,
com porquê, onde vale e origem. A regra é retestada na troca de modelo. É o desenho da etapa B do plano
de contexto de time.

### 4.8 Tudo o que avaliamos

| Opção | Vantagem | Desvantagem | Veredito |
|---|---|---|---|
| Kit calibrado numa só stack | Profundo e provado | Exclui metade da equipe | Rejeitar: evolui para núcleo e pacotes |
| Kit "genérico", sem stack | Serve a qualquer um no papel | Instruções vagas; o agente improvisa | Rejeitar |
| Um kit por stack, copiado | Independência | Núcleo diverge; manutenção dobrada | Rejeitar |
| Núcleo mais pacotes de stack | Núcleo único; instruções executáveis por stack | Interface e prova por pacote | **Adotar** |
| Prumo por repositório | Versionado, barato, com travas | Sozinho, não compartilha entre apps | **Adotar**, como base |
| Spec fora do git, com pacote de partida | Respeita o cliente que não autoriza | As cópias divergem | Só onde o cliente não autoriza |
| Pasta `.context/` com perfil por dev | Simples | Perfil pessoal no repositório é anti-padrão, e visão geral não ajuda o agente | Rejeitar |
| Ferramentas de contexto de terceiros | Prontas | Sem evidência conferida, e um runtime a mais | Rejeitar |
| `AGENTS.md` único com tudo | Um lugar só | Custo em toda chamada, aderência menor, envelhece | Rejeitar |
| `AGENTS.md` gerado do catálogo, revisado pelo dono | Escala para milhares de repositórios (Cloudflare) | Sem revisão, não ajuda; precisa de catálogo e de alerta de arquivo velho | Só em escala |
| Wiki com instruções para copiar | Fácil | Deriva de versão | Rejeitar |
| Cópia reconciliada pelo kit | Versão por projeto, diff, dois runtimes | Pede a fase 1 | **Adotar** |
| Marketplace de plugins do Claude Code | Nativo e versionado | Só Claude Code; instalação e atualização por dev | Alternativa, se a equipe ficar só no Claude Code |
| Configuração gerenciada por máquina | Ninguém sobrescreve | Vale para toda a máquina; exige gestão de máquinas | Só para política de segurança |
| Endpoints escritos nos arquivos | Sempre à vista | Custo e envelhecimento | Rejeitar |
| Repositório de catálogo com cópias dos contratos | Funciona sem rede | Cópia envelhece | Rejeitar |
| Contrato ao vivo, por skill | Atual e barato | Depende do ambiente de teste | **Adotar** |
| MCP interno de leitura | Controle e log | Servidor para operar | Com gatilho |
| Backstage com MCP | Escala | Desproporcional hoje | Com gatilho |
| Neo4j ou GraphRAG | Perguntas de vários saltos | Custo, extração incompleta, segunda fonte | Só com gatilho, derivado de dado declarado |
| Clonar todos os serviços | Código completo | Custo, e não mostra o que roda | Rejeitar |
| Busca agêntica com LSP | Sem índice para manter | Ruído em repositório grande | **Adotar**, é o padrão do agente |
| Índice semântico ou grafo de código | Ajuda modelo pequeno e dependência oculta | Ganho pequeno em modelo forte | Só se a medida mostrar ganho |
| Travas locais | Barram cedo | Puladas com `--no-verify` | **Adotar**, mas não bastam |
| Portão no servidor | É a autoridade | Pede CI em cada repositório | **Adotar** |
| Checagem de contrato e tipos no front | A quebra para antes do deploy | Configuração por serviço e por front | **Adotar** |
| Memória sincronizada entre devs | Todos "lembram" igual | Generaliza errado e espalha erro | Rejeitar |
| Promoção de memória por PR | Curada, com escopo | Depende de alguém propor | **Adotar** |

## 5. O dia a dia

- **Dev novo:** clona o kit e o `padroes` uma vez na máquina e pede o ambiente no app. O kit lê a stack
  declarada e instala o núcleo, o pacote da stack e os padrões na versão fixada. Nada é configurado à
  mão por pessoa.
- **Integrar com um serviço:** o agente lê a linha do `AGENTS.md`, depois o índice, e então só o trecho
  do contrato no ambiente de teste. Implementa, e o portão e o CI conferem. Vale igual para um app
  Quasar e para um app Angular.
- **Mudar um endpoint de um serviço Spring Boot:** o CI do serviço regenera o contrato pelo plugin do
  springdoc, o oasdiff barra a quebra sem versão nova, e o deploy no teste passa a servir o contrato
  novo. O índice diz quem consome, e o dono do serviço avisa. No front, os tipos gerados acusam a
  mudança no build.
- **Mudar um padrão:** PR no `padroes`, na parte comum ou na da stack, revisão pelo dono da área, CI
  verde e tag nova. Cada app sobe a versão num PR, e a atualização reconcilia.
- **Erro repetido:** o campeão abre o PR de promoção com uma regra curta; se a regra é checável, ela
  entra como verificador ou trava.
- **Versão nova do kit:** chega a cada projeto pela atualização, como hoje, sem tocar no `padroes`.
- **Uma stack nova aparece:** a instalação para e avisa; a equipe nomeia um dono; o pacote nasce com
  fixtures e avaliação, e só então instala.

## 6. O caminho de escala

Cada degrau usa a mesma fonte da verdade: o contrato gerado e o índice declarado. Subir um degrau troca
o meio de acesso, não a fonte.

| Degrau | Gatilho | O que muda | O que não muda |
|---|---|---|---|
| 1. Índice e skill | Hoje | — | — |
| 2. MCP interno de leitura | O contrato passa a exigir autenticação, ou é preciso log por pessoa, ou há dev fora da rede, ou a medição mostra a skill errando o serviço | A skill chama o MCP em vez do `curl` | Contratos, índice e padrões |
| 3. Catálogo com MCP | Vários times, dezenas de serviços e o índice virando gargalo de revisão | O índice migra para fichas de catálogo, com os mesmos conceitos (componente, API, dono, quem provê e quem consome) | Contratos, padrões e spec dos apps |
| 4. Grafo derivado | Perguntas de impacto de vários saltos frequentes, que o script do índice não responde, e a medição mostra ganho | Um grafo gerado do catálogo e dos contratos, reconstruído no CI e só de leitura | A fonte da verdade continua declarada |

O índice usa desde já os conceitos do modelo do Backstage. Se o degrau 3 vier, a migração é de formato,
não de conteúdo.

**A stack é a outra dimensão de escala.** Pacote novo só nasce quando um projeto real usa a stack, com
dono, fixtures e avaliação. O núcleo não muda quando entra um pacote.

## 7. Execução

**Fase 0: a equipe monta, sem mudar o kit, com piloto**

| # | Entrega | Dono | Prova |
|---|---|---|---|
| 0.1 | Repositório `padroes` com `CODEOWNERS`, CI e a primeira tag: regras curtas comuns e por stack, o índice de serviços, a skill `microsservicos` e a checagem diária do índice | Dono dos padrões | CI verde; a checagem acusa uma URL plantada que não responde |
| 0.2 | Em cada microsserviço Spring Boot: springdoc-openapi, exportação do contrato no build pelo plugin do Maven, contrato versionado no repositório, oasdiff com `fail-on` definido e o contrato servido no ambiente de teste | Dono de cada serviço | PR de fixture com quebra barra, e sem quebra passa |
| 0.3 | No front do app piloto (Quasar): tipos gerados pelo openapi-typescript e `--check` no CI | Dono do app piloto | Campo removido do contrato quebra a checagem |
| 0.4 | No app piloto (Laravel com Quasar, que já tem o kit completo): a skill em `.claude/skills/`, a linha no `AGENTS.md` e as regras do `padroes` | Dono do app piloto | A skill funciona no Claude Code e no OpenCode |
| 0.5 | Medição no piloto: perguntas de integração com os arquivos e os endpoints certos, com custo e acerto antes e depois | Campeão de IA | Números anotados neste plano |
| 0.6 | Apps Spring Boot com Angular: a parte que independe de stack (padrões comuns, skill e tipos gerados pelo `typescript-angular`), até o pacote deles existir na fase 1 | Donos desses apps | A skill funciona; o build do Angular quebra com campo removido do contrato |
| 0.7 | Os demais apps Laravel com Quasar, se a medição não piorar custo nem acerto | Donos dos apps | A mesma prova da 0.4 |

**Fase 1: o kit automatiza o que a fase 0 fez à mão e ganha pacotes de stack**

| # | Entrega | Prova |
|---|---|---|
| 1.1 | A stack vira condição de instalação: o `kit.json` declara back e front, e o manifesto marca a stack de cada peça | `atualizar.test.py` com um projeto de cada stack e um só de back |
| 1.2 | Pacote Laravel com Quasar extraído do que já existe, sem mudar comportamento | Instalação e atualização saem idênticas nos testes de hoje |
| 1.3 | Pacote Spring Boot com Angular, com dono: inventário, portão, comandos perigosos (como o `clean` do Flyway), checagens da auditoria e convenções iniciais | Fixtures de cada peça nos dois sentidos; avaliação com tarefas de commits reais; prova num microsserviço e num front Angular reais |
| 1.4 | Instalação numa stack sem pacote para e avisa | Teste com um projeto de stack desconhecida |
| 1.5 | Segunda fonte no `atualizar.py`: o `padroes`, com manifesto no formato do `maquina.json`, parte comum e parte por stack, versão fixada no `kit.json`, e edição local de peça da equipe vira `fork` | `atualizar.test.py`: entra, troca de versão e para no `fork`. É a forma concreta das entregas 1.1 e 1.2 do plano de escala organizacional |
| 1.6 | Aviso quando o projeto está atrás da versão dos padrões | Harness do aviso |
| 1.7 | Checagem no `spec-analyze`: a spec do app não afrouxa regra do `padroes` | Fixture com uma contradição plantada |
| 1.8 | Modelo de CI reutilizável para GitHub e GitLab, fixado por SHA ou tag, com o portão do kit | Experimento do CI |
| 1.9 | Doc: na DOCUMENTACAO, "Núcleo e pacotes de stack" (com os pacotes provados) e "Equipe com padrões compartilhados"; README só com o necessário; e o registro da mudança da decisão 4 no programa | `verificar-links.py` verde |

**Fase 2:** os degraus da seção 6, cada um só com o seu gatilho.

## 8. Controle: o que se mede

- Custo por tarefa e contexto por chamada, por dev, por app e por stack (medidores do kit).
- Acerto das perguntas de integração (entrega 0.5) a cada versão dos padrões.
- Quebras de contrato barradas no CI, contra as que chegaram ao ambiente de teste.
- Falhas do portão no servidor por semana.
- Linhas do índice que falham na checagem diária.
- Regras promovidas e aposentadas por mês, e o tamanho do `AGENTS.md` de cada app.
- Tempo até o primeiro PR de um dev novo, por stack.

## 9. Riscos

- **Ambiente de teste fora do ar.** A skill avisa e para; não chuta o contrato.
- **Teste à frente da produção.** Regra no `padroes`: o provedor vai para a produção antes do
  consumidor, e a versão do contrato acompanha a mudança.
- **Contrato inferido errado.** Os geradores inferem do código; o Scramble ainda está na versão 0.13. O
  diff do contrato aparece no PR do serviço e é revisado ali.
- **Checagem de contrato que não barra nada.** A prova da entrega 0.2 planta uma quebra.
- **Pacote de stack sem dono.** Apodrece. Pacote só existe com dono, fixtures e avaliação, e o
  mantenedor do kit não mantém pacote de stack que não usa.
- **Custo de manutenção por pacote.** Cresce com o número de stacks; por isso pacote só nasce com
  projeto real.
- **Uma pessoa acumulando papéis.** Autor não aprova a própria mudança, e o CI aprova a rotina.
- **Padrões crescendo sem poda.** O teto de tamanho e o reteste do plano de contexto de time.
- **Segurança.** A skill só busca nos hosts do índice e nenhuma credencial vai para arquivo; o MCP,
  quando vier, segue os controles da seção 4.4.
- **O kit perder o caráter genérico.** O conteúdo da equipe mora no `padroes`, nunca no kit; os pacotes
  de stack só têm o que é da tecnologia.
- **Adoção.** Na Stripe, o maior desafio foi educação: os engenheiros davam pouco contexto ao agente. O
  campeão e o piloto vêm antes de estender.

## 10. Rollback

- **Padrões:** volta-se à tag anterior no `kit.json` (fase 1) ou se reverte a cópia (fase 0).
- **Microsserviço:** a checagem de contrato é um passo do CI, e tirá-la é um commit.
- **Pacote de stack:** o projeto volta à versão anterior do kit; o núcleo não depende do pacote.
- **Kit:** `git revert`.

## 11. Fora do escopo

- Construir agora catálogo, MCP ou grafo.
- Conteúdo da equipe dentro do kit.
- Pacote para stack sem projeto real.
- Sincronizar memória entre devs.

## Fontes

Conferidas em 23/11/2026 no texto original. As fontes de GraphRAG, de busca de código e de catálogo
estão no plano de escala organizacional, e as de contexto curado, no plano de contexto de time.

**Casos**

- Cloudflare, pilha interna de engenharia com IA: `AGENTS.md` gerado para cerca de 3.900 repositórios
  e revisado pelo time dono, com mais erro "especially for polyglot repos or unusual build setups";
  catálogo Backstage com 2.055 serviços e 228 APIs com schema; portal com 13 servidores MCP; "A stale
  AGENTS.md can be worse than no file at all": https://blog.cloudflare.com/internal-ai-engineering-stack/
- AutoScout24, marketplace de skills em git com `CODEOWNERS`, semver e CI obrigatório:
  https://tech.autoscout24.com/blog/posts/designing-a-coding-agent-skills-marketplace/
- Thoughtworks Radar, Claude Code plugin marketplace (Trial, abr/2026):
  https://www.thoughtworks.com/radar/tools/claude-code-plugin-marketplace
- Stripe, Claude Code pré-instalado e pré-configurado para 1.370 engenheiros (caso do fornecedor):
  https://claude.com/customers/stripe
- Cheesecake Labs, campeões antes da escala ("maturity is not speed", 27/05/2026):
  https://cheesecakelabs.com/blog/?p=13835

**MCP e skills**

- MCP, boas práticas de segurança (revisão 2025-11-25):
  https://modelcontextprotocol.io/specification/2025-11-25/basic/security_best_practices
- MCP, ferramentas (revisão 2025-11-25):
  https://modelcontextprotocol.io/specification/2025-11-25/server/tools
- OWASP, MCP Security Cheat Sheet:
  https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html
- Invariant Labs, tool poisoning e pinning: https://invariantlabs.ai/blog/mcp-security-notification
- Anthropic, advanced tool use (134 mil tokens em definições):
  https://www.anthropic.com/engineering/advanced-tool-use
- Claude Code, tool search (acerto cai acima de 30 a 50 ferramentas):
  https://code.claude.com/docs/en/agent-sdk/tool-search
- Checkly, MCP contra CLI em tokens: https://www.checklyhq.com/blog/mcp-vs-cli-token-efficiency/
- Claude, skills e servidores MCP:
  https://claude.com/blog/extending-claude-capabilities-with-skills-mcp-servers
- Backstage, ações por MCP (sem marcação, a ação não é tratada como só leitura):
  https://backstage.io/docs/ai/mcp-actions

**Stacks e distribuição**

- springdoc-openapi, contrato do Spring Boot em `/v3/api-docs` e plugin do Maven:
  https://springdoc.org/
- Scramble, OpenAPI 3.1.0 gerado do código Laravel: https://scramble.dedoc.co/ ; exportação:
  https://scramble.dedoc.co/usage/export ; versão 0.13.55 de 16/11/2026, para Laravel 10 a 13:
  https://packagist.org/packages/dedoc/scramble
- oasdiff: https://github.com/oasdiff/oasdiff ; a action e o `fail-on`:
  https://github.com/oasdiff/oasdiff-action
- openapi-typescript, `--check`: https://openapi-ts.dev/cli
- OpenAPI Generator, gerador `typescript-angular`:
  https://openapi-generator.tech/docs/generators/typescript-angular/
- Flyway, comando `clean`: https://documentation.red-gate.com/flyway/reference/commands/clean
- Claude Code, marketplaces de plugins: https://code.claude.com/docs/en/plugin-marketplaces ,
  https://code.claude.com/docs/en/plugins/org , https://code.claude.com/docs/en/plugins/host-marketplace
  e https://code.claude.com/docs/en/plugins/components
- opencode, configuração e precedência: https://opencode.ai/docs/config/ ; skills, inclusive em
  `.claude/skills`: https://opencode.ai/docs/skills/
- GitHub Actions, workflows reutilizáveis fixados por SHA:
  https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows
- GitLab, componentes de CI: https://docs.gitlab.com/ci/components/

**Evidência geral, já conferida nos planos anteriores**

- ContextCov, instrução convertida em checagem executável: https://arxiv.org/abs/2603.00822
- Evaluating AGENTS.md: https://arxiv.org/abs/2602.11988
- The Memory Trap: https://arxiv.org/abs/2611.07554
- Claude Code, memória (menos de 200 linhas): https://code.claude.com/docs/en/memory
