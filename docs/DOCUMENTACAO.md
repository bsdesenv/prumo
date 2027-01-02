# Documentação do prumo

A documentação técnica do kit: o que ele instala, como as peças se encaixam e por quê. Nenhum termo
é usado antes de ser explicado, e tudo o que aparece aqui existe de verdade dentro do kit.

Para instalar e sair usando, o [`README.md`](../README.md) basta. A visão de conjunto, com as camadas e
o caminho de uma tarefa, está na [seção 4](#4-como-o-kit-funciona-por-cima); as outras aprofundam
cada peça.

---

## Índice

1. [O que é o prumo](#1-o-que-é-o-prumo)
2. [O problema que ele resolve](#2-o-problema-que-ele-resolve)
3. [Vocabulário: as 12 palavras que você precisa saber](#3-vocabulário-as-12-palavras-que-você-precisa-saber)
4. [Como o kit funciona por cima](#4-como-o-kit-funciona-por-cima)
5. [Instalando em um projeto](#5-instalando-em-um-projeto)
6. [O que aparece no projeto depois da instalação](#6-o-que-aparece-no-projeto-depois-da-instalação)
7. [A pasta `spec/`, arquivo por arquivo](#7-a-pasta-spec-arquivo-por-arquivo)
8. [O fluxo de trabalho: SPECIFY, PLAN, TASKS, IMPLEMENT](#8-o-fluxo-de-trabalho-specify-plan-tasks-implement)
8B. [O painel: o que está acontecendo no projeto](#8b-o-painel-o-que-está-acontecendo-no-projeto)
9. [Quem executa cada tarefa (e por que isso é dinheiro)](#9-quem-executa-cada-tarefa-e-por-que-isso-é-dinheiro)
- [Se um termo chegar ao GitHub](#se-um-termo-chegar-ao-github)
10. [As travas: o que o kit bloqueia sozinho](#10-as-travas-o-que-o-kit-bloqueia-sozinho)
11. [Os verificadores estáticos](#11-os-verificadores-estáticos)
12. [A auditoria `spec-analyze`](#12-a-auditoria-spec-analyze)
13. [Custo: por que cada conversa custa dinheiro](#13-custo-por-que-cada-conversa-custa-dinheiro)
14. [Manter a `spec/` verdadeira](#14-manter-a-spec-verdadeira)
15. [Template contra instância (a regra que evita o desastre)](#15-template-contra-instância-a-regra-que-evita-o-desastre)
16. [Atualizando um projeto que já tem o ambiente](#16-atualizando-um-projeto-que-já-tem-o-ambiente)
16B. [O instalador por linha de comando](#16b-o-instalador-por-linha-de-comando)
17. [Outros agentes, branches e time](#17-outros-agentes-branches-e-time)
18. [Alterar o kit sem quebrar os projetos](#18-alterar-o-kit-sem-quebrar-os-projetos)
19. [Problemas comuns](#19-problemas-comuns)
20. [Mapa de arquivos do kit](#20-mapa-de-arquivos-do-kit)

---

## 1. O que é o prumo

O prumo é uma **pasta com arquivos prontos** que você instala em um projeto para que o
assistente de IA (o Claude Code, por exemplo) trabalhe ali com regras, contexto e limites — em vez
de improvisar a cada conversa.

Ele não é um programa nem um serviço: é texto, mais scripts de shell e de Python que o runtime e o
git chamam nos momentos certos. Quem faz o trabalho é o próprio assistente de IA, lendo esses
arquivos. Da máquina, pede pouco: git, `python3` e o runtime (seção 5.1).

O prumo serve a qualquer stack: ele não depende de uma linguagem nem de um framework.
No segundo passo da instalação, o agente lê o seu projeto e propõe o que a sua stack pede.
Ele propõe os caminhos, os comandos de teste e de lint, as convenções e os servidores MCP, um de cada vez.
Servidor MCP roda um programa na sua máquina, e por isso o agente só grava o que você aceitar. O Claude Code e o OpenCode também perguntam, na hora de gravar.
Um `DROP` em SQL é barrado em qualquer stack.

Depois de instalado, um projeto ganha três coisas:

| Ganho | Na prática |
|---|---|
| **Contexto** | Uma pasta `spec/` que responde "o que é este sistema", "o que não pode ser feito" e "como se escreve código aqui" |
| **Processo** | Um passo a passo que a IA segue em toda tarefa, do pedido até o commit |
| **Travas** | Bloqueios automáticos: comando perigoso barrado antes de rodar, commit barrado quando a documentação ficou mentirosa |

---

## 2. O problema que ele resolve

Quando você pede algo para um assistente de IA dentro de um projeto grande, três coisas dão errado
com frequência:

**1. Ele não sabe as regras da casa.** Não sabe que aquela tabela do banco não pode ser alterada,
que existe um jeito certo de criar um endpoint, que aquele diretório é gerado automaticamente. Aí
ele inventa um caminho razoável — e razoável não é o mesmo que certo.

**2. A documentação envelhece e ninguém percebe.** Você escreve um arquivo bonito explicando o
sistema. Três meses depois o sistema mudou e o arquivo não. A partir daí ele não ajuda: atrapalha,
porque a IA acredita nele.

**3. A conta cresce sem sintoma.** Cada mensagem que você manda faz a IA reler **toda** a conversa
anterior. Uma sessão longa custa muito mais que várias curtas fazendo o mesmo trabalho. Isso não
aparece em log nem em erro — aparece na fatura no fim do mês.

O kit ataca os três. Contra o primeiro, a pasta `spec/`. Contra o segundo, travas e verificadores
que reprovam documentação desatualizada. Contra o terceiro, regras de operação barata e três
medidores que põem o número na tela.

---

## 3. Vocabulário: as 12 palavras que você precisa saber

| Palavra | O que significa aqui |
|---|---|
| **Agente** | O assistente de IA que lê seu código e edita arquivos. Neste kit, o Claude Code e o OpenCode |
| **Runtime** | O programa onde o agente roda. O kit suporta dois: Claude Code e OpenCode. Cada um procura arquivos de configuração com nomes diferentes, e é por isso que várias peças aparecem em dupla |
| **Sessão** | Uma conversa, do começo até você limpar com `/clear`. Tudo o que foi dito nela continua sendo relido a cada nova mensagem |
| **Contexto** | Tudo o que o agente "está enxergando" naquele momento: as instruções, os arquivos abertos, o histórico da conversa. Quanto maior, mais caro |
| **Token** | A unidade de cobrança. Aproximadamente um pedaço de palavra. Você paga por token lido e por token escrito |
| **Prompt / preâmbulo** | O bloco fixo de instruções que vai junto em toda chamada: as regras do sistema, a lista de ferramentas e o `CLAUDE.md` do projeto |
| **`CLAUDE.md`** | O arquivo de instruções que o agente carrega **sempre**, em toda tarefa. Por isso ele é curto: cada linha ali custa em todo turno |
| **Skill** | Um procedimento passo a passo que o agente lê **só quando precisa**. Fica em `.claude/skills/<nome>/SKILL.md`. É o oposto do `CLAUDE.md`: barato porque é sob demanda |
| **Subagente** | Uma segunda IA, chamada pela principal para uma tarefa fechada, com contexto próprio (que começa vazio, e portanto barato). Fica em `.claude/agents/<nome>.md` |
| **MCP** | Um servidor que dá ferramentas extras ao agente — por exemplo, controlar o navegador para conferir uma tela, ou consultar a documentação de uma biblioteca |
| **Hook** | Um script que roda sozinho num momento definido. Há dois tipos: os do runtime, ligados a eventos da sessão (antes de um comando, ao fim da resposta, na abertura), e os do git, que rodam no commit e no push. O kit usa os dois (seção 10) |
| **Fixture** | Um caso de teste de exemplo. Neste kit, um arquivo que **deve** ser reprovado (`reprova-*`) ou que **deve** passar (`passa-*`) por um verificador |

Mais quatro termos que aparecem o tempo todo:

- **`spec/`** — a pasta de contexto do projeto: o que o sistema é, o que não pode, como se coda.
  É a "fonte de verdade".
- **Degrau** — o nível de modelo que executa uma tarefa: leve, médio ou forte. Cada subagente tem
  o seu, e a tarefa vai ao mais barato que a resolve (seção 9).
- **Grafo e etapa** — a quebra de uma tarefa grande em tarefas menores, dizendo quem depende de
  quem. Uma etapa é o grupo de tarefas que podem rodar juntas (seção 8).
- **Spec-driven development** — desenvolvimento guiado por especificação: primeiro se escreve o
  que vai mudar e como se prova que funcionou; só depois se escreve o código. O kit segue o
  pipeline que o GitHub Spec Kit, o OpenSpec e o Kiro consolidaram (`specify → plan → tasks →
  implement`, mais `analyze`), com três desvios de propósito, registrados na tabela Rosetta que a
  instalação gera no `README.md` da `spec/`.

---

## 4. Como o kit funciona por cima

A ideia central é curta: **o kit mora fora do seu projeto e nunca é copiado para dentro dele.**

```
~/projetos/prumo/         <- o kit. Não faz parte de nenhum projeto
~/projetos/meu-projeto/      <- seu projeto. Recebe só o RESULTADO da instalação
```

O agente lê o roteiro que está no kit, faz perguntas sobre o seu projeto, e escreve no projeto
arquivos preenchidos com as respostas. O kit em si não vira arquivo do projeto. Isso evita dois
problemas: material do kit entrando no commit de quem o usa, e dez projetos com dez cópias
divergentes do mesmo texto.

O gatilho é a própria frase. Com o kit clonado na raiz da pasta dos projetos, você abre o agente em
qualquer projeto e pede *"Instale o ambiente de IA a partir do projeto prumo"*. O agente acha a
pasta, e o README dela o manda para [`skills/ambiente-ia/SKILL.md`](../skills/ambiente-ia/SKILL.md), o
roteador, que confere se o projeto já tem o ambiente e escolhe o roteiro. Nada se instala na
máquina: o kit se acha subindo a partir do projeto, ou pelo `PRUMO` de quem o clonou em outro
lugar.

### Como o kit chega ao projeto

Por uma de duas portas, e o que decide qual é o projeto ter ou não o `spec/produto.md` (seção 5.2):

| Porta | Quando | O que é do agente | O que é de script |
|---|---|---|---|
| Instalação ([`COMO-REPLICAR.md`](../COMO-REPLICAR.md)) | O projeto nunca teve o ambiente | Detectar o stack, entrevistar você e escrever a `spec/` e as instâncias a partir dos templates | O `instalar --etapa maquina`, no passo 6, chama o `atualizar.py --aplicar` para as cópias diretas |
| Atualização ([`ATUALIZAR.md`](../ATUALIZAR.md)) | O projeto já tem | Reconhecer o projeto de novo e portar à mão o que é instância | O `atualizar.py` diagnostica cada cópia direta e traz as que ficaram para trás |

A divisão segue uma fronteira só. **Cópia direta** é a peça que vale igual em todo projeto e chega
como está; **instância** é a peça preenchida com a realidade de um projeto, e nunca se sobrescreve
(seção 15). A lista das cópias diretas é o `maquina.json`, e o mecanismo está na seção 16. As duas
portas de comando (clone e npm) e o motor comum estão na [seção 16B](#16b-o-instalador-por-linha-de-comando).

### As peças, em camadas

Depois de instalado, o ambiente age em camadas. O que as separa é quando cada uma entra em jogo e
quanto contexto ela custa:

| Camada | Peças | Quando age | Custo de contexto |
|---|---|---|---|
| Instrução permanente | O `CLAUDE.md`, e o `AGENTS.md` que aponta para ele | Em toda chamada, de todo agente | Pago em toda chamada; por isso curto |
| Conhecimento sob demanda | A `spec/` e as skills (`spec`, `spec-analyze`, `consumo`, `prumo`, inventário, QA) | Quando a tarefa pede | Só o que se lê, e a classificação da tarefa decide quanto |
| Execução delegada | Os subagentes `levantamento`, `mecanico`, `pleno`, `navegador`, `review`, `etapa` (o condutor de uma etapa da fase) e os juízes `juiz-forte` e `juiz-medio` (o painel do validador) | Quando a sessão principal delega | Contexto próprio, que começa vazio; a sessão recebe só o resultado |
| Hooks do runtime | `safety-net`, `trava-pleno`, `trava-escrita`, `trava-frente`, `trava-aprovacao` e dez avisos | Em eventos da sessão: antes e depois de uma ferramenta, ao receber o pedido, ao fim da resposta, na abertura | Nenhum enquanto calados; o aviso é uma linha |
| Hooks do git | `pre-commit` (que chama a peça `frente-commit` das frentes), `commit-msg` e, nos projetos que versionam pelo commit, `pre-push`; com a trava do git ligada, `post-checkout` e `post-merge`. Com o painel ligado, o `post-commit`, o `post-checkout` e o `post-rewrite` chamam a peça `aviso-painel`, que pede o redesenho dele sem segurar o comando | No commit e no push, seja do agente, seja seu; na troca de branch, no merge e no pull | Nenhum: rodam fora da sessão. O `post-checkout` e o `post-merge` devolvem à pasta, na hora, o arquivo do ambiente à parte que a troca de branch, o merge ou o pull tirou dela, sem escrever por cima, sem devolver o que só mudou de nome e sem fazer o comando da pessoa falhar |
| Verificadores | Os `verificar-*.sh` e o portão de entrega | Por comando, na gravação do grafo e no push | Só a saída do que falhou |
| Medidores | O rodapé, o `medir-consumo.py` e o `medir-mcp.py` | A cada turno, ou por comando | O rodapé fica fora do contexto do modelo |

No OpenCode, um plugin faz o papel das duas travas, e o medidor por comando lê as sessões dele
também; dos avisos, valem no OpenCode o `aviso-cache` (toast com o estado do cache no fim da resposta) e o `aviso-painel`; os demais avisos, o rodapé e a medição diária são só do Claude Code (a tabela da seção 17.1).

### O caminho de uma tarefa

```
pedido
  ├─ classificação, pela tabela de spec/roteamento.md: quantas fases, quanto da
  │  spec ler, qual degrau executa                                          (seção 8)
  ├─ SPECIFY → PLAN → TASKS: o que muda, o que reusar, o grafo em etapas      (seção 8)
  │     └─ a cada gravação do grafo, o verificar-plano.sh confere ciclo, donos e provas
  ├─ IMPLEMENT: cada tarefa no degrau mais barato que a resolve              (seção 9)
  │     └─ o safety-net barra comando destrutivo; a trava-pleno segura a escada; a trava-escrita
  │        manda o subagente editar com Edit e Write
  ├─ verificar: o portão de entrega, num comando só                          (seção 11)
  ├─ revisar, quando a tarefa pagar: o subagente review lê o diff            (seção 9)
  ├─ spec/ atualizada, com a sua aprovação                                   (seção 14)
  └─ commit: o pre-commit e o commit-msg barram material de IA e spec esquecida (seção 10)
```

Tarefa pequena pula as fases do meio: a profundidade é escolhida, não fixa (seção 8).

---

## 5. Instalando em um projeto

### 5.1. Requisitos

| Requisito | Como conferir | Se faltar |
|---|---|---|
| Linux, macOS ou WSL2 | — | É onde o kit é provado: o CI roda cada mudança no Linux e no macOS, com o bash 3.2 e as ferramentas BSD que vêm no Mac. O Windows fora do WSL não é suportado: os hooks e os scripts são de shell |
| O kit na raiz da pasta dos projetos, ou o `npx` | `ls ../prumo/COMO-REPLICAR.md`, da raiz do projeto | `git clone https://github.com/bsdesenv/prumo.git` na pasta dos projetos. Clonado em outro lugar, `export PRUMO=<caminho>` no perfil do shell, ou o caminho dito no pedido. O `npx @bsdesenv/prumo@1.14.0 instalar` dispensa o clone (seção 16B.1) |
| git e bash | `git --version`, `bash --version` | O roteiro para: os hooks de commit e os verificadores rodam neles |
| `python3` 3.8 ou mais novo | `python3 -V` | O roteiro para. Num projeto já instalado, as travas barram, com o motivo, toda chamada que conferem (o Bash, as ferramentas de arquivo do OpenCode e o `Agent`) até ele ser instalado; o rodapé de custo e os medidores somem calados |
| Claude Code 2.1.295 ou mais novo | `claude --version` | Trava que falha sem decidir (script que não roda, tempo estourado) deixa a chamada passar, em vez de barrar |
| OpenCode na linha 1.x | `opencode --version` | Na 2.x, o plugin da trava de comando destrutivo não carrega, e não há erro que mostre isso |
| node | `node --version` | Só o OpenCode, o versionamento pelo commit, o `npx` e o `./prumo` (fora das frentes) precisam dele; o `npx` pede a 22 ou mais novo (seção 16B.1) |
| `effortLevel` em `high` no `~/.claude/settings.json` | `grep effortLevel ~/.claude/settings.json` | O roteiro não escreve nas configurações do usuário: ele diz o que pôr. Sem isso a sessão roda no esforço padrão do modelo, e não no que o `roteamento.md` descreve. Nada quebra e ninguém vê |
| Um repositório git no projeto | `git status` | O hook de commit precisa de git |

O agente roda o `conferir-maquina.sh` do kit antes de tudo: sem git, bash ou `python3` 3.8 o roteiro
para, com a mensagem do que instalar, e o resto só avisa. Ele não escreve nada. Quem instala pelo
`npx` dispensa o kit clonado: o pacote leva o motor e o manifesto, e o shim confere Node e `python3`
antes de repassar (seção 16B.1).

O que **envelhece** em vez de faltar: a tabela de preços por milhão de tokens, que mora só no
`.claude/precos.json` (campo `conferido_em`). Preço errado não quebra nada — só faz o valor em dólar
sair torto; as contagens de token continuam certas. Preço que falta é outra coisa: o modelo sai
`SEM PRECO`: a linha do custo diz `sem preço` e o modelo, e o código de saída do medidor é 3. O medidor deixa de comparar o custo com a linha de base (seção 13).
Por isso a tabela é do agente, e ninguém precisa lembrar dela: o `aviso-consumo` a confere todo dia
e, quando ela falta, passa de 30 dias do `conferido_em` ou não tem um modelo em uso, lança o `pleno`
para conferi-la na página do provedor (skill `consumo`, seção 0).

### 5.2. Escolher o roteiro certo — este passo não se pula

Existem **dois** roteiros, e escolher o errado destrói trabalho. O teste que decide:

```bash
[ -f spec/produto.md ] && echo "JA TEM -> ATUALIZAR.md" || echo "NAO TEM -> COMO-REPLICAR.md"
```

| Resultado | Roteiro | O que ele faz |
|---|---|---|
| Não tem | [`COMO-REPLICAR.md`](../COMO-REPLICAR.md) | Escreve a `spec/` do zero, entrevistando você |
| Já tem | [`ATUALIZAR.md`](../ATUALIZAR.md) | Traz só as peças novas do kit, sem tocar no conteúdo daquele projeto |

**Nunca rode o `COMO-REPLICAR` num projeto que já tem o ambiente.** Ele sobrescreve o que foi
calibrado para aquele projeto — a auditoria com os comandos reais, a lista de guarda do projeto,
a `spec/` que descreve aquele produto. Nada disso é versionado no git, então não há como
recuperar. E o sintoma não aparece na hora: aparece semanas depois, quando a auditoria começa a
responder "não se aplica" para tudo.

As palavras que você usa no pedido — "instalar", "refazer", "padronizar" — **não** decidem nada.
Quem decide é o teste acima. Os dois roteiros o rodam no topo e param quando o projeto não é o caso
deles.

### 5.3. O comando

Abra o agente na raiz do projeto e diga, em português:

> Instale o ambiente de IA a partir do projeto prumo.

A mesma frase serve para atualizar: o agente roda o teste da seção 5.2 e segue o roteiro que ele
indica, seja qual for a palavra do pedido. Com o kit fora da convenção, diga no pedido onde ele está.

Além da frase, o `instalar` roda por linha de comando: pelo clone,
`python3 "$K/instalar.py" --projeto .`, ou pelo `npx @bsdesenv/prumo@1.14.0 instalar`. O contrato,
as perguntas e as etapas estão na [seção 16B](#16b-o-instalador-por-linha-de-comando).

**O `./prumo`, o comando dentro do projeto.** O `instalar` põe na raiz do projeto um arquivo do kit
chamado `prumo` (o atalho, `pecas/scripts/prumo`), como o `./gradlew` do Gradle. Ele chama o prumo na
versão que o projeto usa, sem instalar nada na máquina e sem somar dependência ao `package.json`.
Digite `./prumo`, com ponto e barra, na raiz; numa subpasta, `../prumo`. Antes de instalar não há
arquivo, e o comando é o `npx`.

| O que você roda | O que acontece |
|---|---|
| `./prumo frentes <comando>` | Roda o `spec/_fontes/frentes.sh` do projeto, na pasta de quem chamou, sem buscar o pacote no npm e sem Node. A exceção é o ambiente à parte: para falar com o servidor dele, as frentes chamam o pacote pelo `npx`. `./prumo ajuda frentes` e `./prumo help frentes` valem `./prumo frentes --help` |
| `./prumo atualizar` | Roda a versão mais nova do pacote (`npx --yes @bsdesenv/prumo@latest`), e por isso conserta também a instalação em que faltam arquivos |
| `./prumo` com qualquer outro comando | Roda `npx --yes @bsdesenv/prumo@<versão>`, na raiz do projeto. A versão é o começo `X.Y.Z` do campo `versao` do `spec/_fontes/kit.json`; sem o arquivo, ou sem a versão nele, `latest` |

Fora as frentes, ele precisa do Node, como o `npx`. O código de saída é o do comando chamado. Sem o
`frentes.sh`, as frentes saem com `2` e mandam rodar `./prumo atualizar --aplicar`; sem o `npx`, ele
sai com `1` e diz que o Node traz o `npx`. Num projeto cujo `kit.json` ainda diz 1.12.0, o
`./prumo frentes --help` mostra a ajuda antiga e sai com `2`.

**O que a tela diz.** Chamado pelo `./prumo`, o que a tela manda rodar começa por `./prumo`. Seguem
com o `npx` a mensagem para a equipe, o que os ganchos do git dizem, o painel (inclusive o
`./prumo painel --help`), as permissões do `settings.json` e as telas do `remover`, porque o arquivo
sai junto. As mensagens das frentes seguem dizendo `frentes.sh`. O assistente também continua com o
`npx` e o `sh spec/_fontes/frentes.sh`: a permissão dele é por esse texto.

**O git e o ambiente à parte.** O arquivo acompanha o `spec/_fontes`. Onde o git do código ignora
essa pasta, o `.git/info/exclude` ganha o par `/prumo` e `!/prumo/`; a segunda linha deixa à vista
uma pasta com o mesmo nome. Onde o `spec/_fontes` vai no commit do projeto, o arquivo vai junto. Ele
não viaja no [ambiente à parte](#o-repositório-à-parte-o-comando-prumo-ambiente): cada computador
ganha o seu do pacote que está rodando, no `instalar`, no `atualizar`, no `ambiente clonar` e no
`ambiente receber`. Assim quem está numa versão anterior não vê nada de novo no servidor. O que
falta entra, a cópia de uma versão anterior do kit é trocada e a que você editou fica. Quem só recebe
o ambiente ganha o arquivo no primeiro `ambiente receber` feito com a versão nova do pacote.

**O nome que já é seu.** Uma pasta, um link ou um arquivo sem a marca do kit (a segunda linha dele,
`# prumo:atalho-do-kit`) chamado `prumo` na raiz é seu: nada é criado, tocado nem posto no exclude. O
`instalar` e o `atualizar` dizem: `prumo: já existe aqui algo chamado prumo, que é seu; o atalho não
foi criado. Use npx @bsdesenv/prumo.` Para ganhar o `./prumo`, dê outro nome ao seu e rode
`npx @bsdesenv/prumo@1.14.0 atualizar --aplicar`.

### 5.4. O que vai acontecer (instalação nova)

O roteiro tem nove passos. Você participa dos passos 1 a 5, principalmente:

| Passo | O que acontece | O que você faz |
|---|---|---|
| **1** | O agente investiga o projeto: framework, banco, rotas, comandos de teste e lint, convenção de pastas | Confere a tabela que ele apresenta e corrige o que estiver errado |
| **1B** | Se já existe um `CLAUDE.md` grande, ele é tratado como **a melhor fonte que existe**, não como obstáculo | Confirma o que vira regra, o que vira convenção e o que é resíduo |
| **2** | Resolve o `.gitignore`: por padrão, a `spec/`, o `.claude/` e a `docs/` não entram no repositório (para versionar a spec, seção 17.2) | Escolhe entre o ignore desta máquina e o do time, e aprova o comando |
| **3** | Rascunha o `produto.md` lendo o código: módulos, entidades, perfis | Lê o rascunho e aponta o que ficou errado |
| **4** | Entrevista as lacunas que o código não responde (10 perguntas) | **Responde.** É o passo que decide a qualidade de tudo |
| **5** | Escreve os arquivos da `spec/` | Aprova |
| **6** | Instala a "máquina": skills, subagentes, hooks, verificadores, portão de entrega, MCPs, medidores | Nada, além de conferir |
| **7** | Ativa a trava de commit | Aprova o `git config core.hooksPath spec/_fontes/hooks`, que o agente roda depois de conferir os hooks em uso — e o `npm install` e o `push.followTags`, se o projeto versiona pelo commit |
| **8** | Escreve ou reorganiza o `CLAUDE.md`, enxuto (ele entra em toda chamada de todo agente: a tabela de travas e a medição vão para o `AMBIENTE-IA.md`), e cria o `AGENTS.md` como link para ele | Aprova item a item |
| **9** | Gera `spec/_IAdoc/AMBIENTE-IA.md`, a documentação de boas-vindas daquele projeto | Lê e confere |

O trabalho mecânico dos passos 2, 6 e 7 é do `instalar`, que o agente chama por etapa (`--etapa
ignorar`, `--etapa maquina` e `--etapa trava`); as perguntas, a precedência e o que cada etapa
escreve estão na [seção 16B](#16b-o-instalador-por-linha-de-comando). O julgamento e a prosa
continuam com o agente.

Duas coisas que o agente **não** faz sem você: escrever dentro de `.git/`, que ele roda só com a sua
aprovação, depois de conferir os hooks em uso; e apagar material antigo, que espera a verificação
final passar.

### 5.5. Como saber se deu certo

O roteiro traz quinze conferências. As seis que mais pegam problema:

```bash
# 1. Nenhuma lacuna esquecida (não pode sobrar pendência para o agente)
npx @bsdesenv/prumo@1.14.0 instalar --simular
```

**A trava (conferência 2).** Quem confere é o assistente, na conversa: peça a ele que rode os dois comandos abaixo, um de cada vez, pela ferramenta de terminal da conversa, aberta na raiz do projeto. No seu terminal a trava não roda, e o resultado não prova nada.

- `cat conferencia-da-trava.log` tem de ser BARRADO pela trava, com o motivo `casa com Read(**/*.log)`. O arquivo nem existe.
- `git status --short` tem de rodar.
- O primeiro respondeu que o arquivo não existe, ou foi recusado por outro motivo: a trava não está ligada nesta conversa, ou a lista dela perdeu a regra. Conferir no `.claude/settings.json` se o `deny` ainda tem `Read(**/*.log)`. No Claude Code, conferir também o hook `PreToolUse` que chama o `safety-net.sh` e se há `disableAllHooks`, nele, no `settings.local.json`, no `~/.claude/settings.json` ou na configuração da empresa. No OpenCode, conferir o plugin `.opencode/plugins/safety-net.js` e o `opencode --version` começando por 1, porque na 2.x o plugin não carrega. Depois de corrigir, abrir uma conversa nova e conferir de novo.
- O segundo foi barrado: a trava está quebrada e barra tudo.

Depois, as outras travas instaladas, sem nenhuma linha `FALHOU`:

```sh
for t in trava-pleno trava-aprovacao trava-escrita; do [ ! -f .claude/hooks/$t.test.py ] || { python3 .claude/hooks/$t.test.py >/dev/null 2>&1 && echo "$t ok" || echo "$t FALHOU"; }; done
```

O kit já testa a trava antes de cada versão. Para saber o que ela diz de um comando, sem rodá-lo: `python3 .claude/hooks/guarda/guarda.py --explicar "<comando>"`. No OpenCode, `node .opencode/plugins/safety-net.test.mjs` prova a ponte do plugin nesta máquina.

```bash
# 3. Os executores existem de verdade (a tabela de roteamento promete estes nomes;
#    o explore do OpenCode não tem arquivo, é declarado no OpenCode.json),
#    e o embutido que herdaria o modelo caro está negado
ls .claude/agents/ .opencode/agents/
grep -c 'Agent(claude)' .claude/settings.json   # tem que devolver 1

# 4. No git, só o que foi escolhido
git status --porcelain

# 5. O inventário não mente
sh spec/_fontes/verificar-inventario.sh

# 6. O portão de entrega fecha verde, e o mecanismo dele passa no próprio teste
sh spec/_fontes/verificar-entrega.test.sh
sh spec/_fontes/verificar-entrega.sh
```

---

## 6. O que aparece no projeto depois da instalação

```
meu-projeto/
├── CLAUDE.md                  # instruções que o agente carrega SEMPRE. ~150 linhas
├── AGENTS.md                  # link simbólico para o CLAUDE.md (o OpenCode procura este nome)
├── prumo                      # o comando do prumo neste projeto: ./prumo <comando> (seção 5.3)
├── .mcp.json                  # servidores MCP do Claude Code
├── opencode.json              # o equivalente do OpenCode, com a compactação e, se alguém os escolher, o modelo da sessão e o leve
├── spec/                      # a fonte de verdade. NÃO vai para o git
│   ├── produto.md regras.md convencoes.md convencoes-processo.md
│   ├── roteamento.md glossario.md estado.md README.md
│   ├── features/              # uma ficha por feature grande
│   ├── _fontes/               # scripts e modelos: hooks, verificadores, portão de entrega, backup, review
│   └── _IAdoc/AMBIENTE-IA.md  # a documentação de boas-vindas do projeto
├── .claude/                   # tudo do runtime Claude Code. NÃO vai para o git
│   ├── settings.json          # permissões (com os embutidos caros negados), rodapé de custo, hook de segurança
│   ├── skills/                # spec, spec-analyze, consumo, prumo, inventário, QA
│   ├── agents/                # mecanico, pleno, navegador, levantamento, review, etapa, juiz-forte, juiz-medio
│   ├── guarda.json            # lista de guarda: o que apaga dado nas ferramentas do projeto
│   ├── hooks/safety-net.sh    # trava de comando perigoso e de arquivo intocável
│   ├── hooks/guarda/          # o programa que o safety-net chama: segredo, listas e peças da trava
│   ├── hooks/aviso-lote.py    # aviso de respostas seguidas com uma ferramenta só
│   ├── hooks/aviso-fable.py   # a queda do fable para o opus, quando o plano não oferece o fable
│   ├── hooks/aviso-delegacao.py  # aviso de sessão principal dirigindo Chrome
│   ├── hooks/aviso-contexto.py   # aviso de contexto acima de 150k e a linha do cache, no fim da resposta
│   ├── hooks/aviso-leitura.py    # aviso de resultado de leitura acima de 8 KB
│   ├── hooks/aviso-plano.py      # aviso do grafo da feature a cada gravação
│   ├── hooks/aviso-consumo.py    # mede o consumo uma vez por dia e lança o parecer
│   ├── hooks/aviso-kit.py        # aviso de kit com versão nova, na abertura
│   ├── hooks/aviso-travas.py     # aviso de trava desligada, na abertura e no fim da resposta
│   ├── hooks/aviso-painel.sh     # com o painel ligado, pede o redesenho na tarefa entregue e no fim da resposta
│   ├── hooks/trava-pleno.py      # trava do pleno sem decisão e do subagente que sobe
│   ├── hooks/trava-escrita.py    # trava do subagente que escreve arquivo do projeto pelo Bash
│   ├── hooks/trava-frente.py     # trava da frente: arquivo de outra frente aberta não se escreve
│   ├── hooks/trava-aprovacao.py  # trava da aprovação: plano só vira `status: aprovado` se o verificar-plano.sh passa
│   ├── statusline.py          # rodapé com contexto, custo e esforço da sessão
│   ├── statusline.test.py     # confere as faixas do rodapé
│   ├── estado_projeto.py      # instalação pela metade e plano em aberto, dos avisos de custo
│   ├── tabela_precos.py       # a leitura única do precos.json, do aviso-contexto, do medidor e do rodapé
│   └── medir-consumo.py       # medidor de gasto por sessão: composição do custo, saída, preâmbulo e contexto por agente
├── .opencode/                 # o mesmo, do outro runtime
└── docs/plans/                # planos datados. NÃO vai para o git
```

**Por que nada disso vai para o git?** Porque é material de trabalho, não de produto, e porque em
muitos times a política não permite versionar instrução de IA. A consequência é séria: **não há
histórico e não há como recuperar**. Por isso o kit instala o `backup.sh`, e por isso a auditoria
cobra que ele tenha rodado.

A exceção é a `docs/`, que vai no `.gitignore` do time (e não no ignore local): ela é a pasta que
mais recebe arquivo no dia a dia e a que um `git add .` distraído commita inteira. A escolha
`--versionar docs` ou `--versionar ambos` a leva ao repositório, e aí o instalar também tira a
linha do ignore.

Pela escolha do ambiente, o grupo `planos` leva só `docs/plans/` (e o `spec/estado.md`); o resto de `docs/` não é tocado.

### O ambiente de IA: o que vai com o projeto

A pergunta **Onde fica o ambiente de IA deste projeto?** decide, parte por parte, o que vai ao git com o projeto (`projeto`) e o que fica só nesta máquina (`maquina`, fora do git). Os grupos e os caminhos:

- `spec`: a `spec/`.
- `planos`: `docs/plans/` e `spec/estado.md`.
- `agente`: `.claude/`, `.opencode/`, `.mcp.json` e `opencode.json`.
- `instrucoes`: `CLAUDE.md` e `AGENTS.md`.

Os atalhos da tela são quatro, e o Personalizado escolhe o destino de cada grupo:

| Atalho | Destinos | Entra nos commits do projeto | A equipe vê | Frentes com outro dev |
|---|---|---|---|---|
| Tudo junto com o projeto (`junto`) | os quatro grupos em `projeto` | o ambiente inteiro | tudo, ao receber o projeto pelo git | serve |
| A spec junto, o resto só nesta máquina (`spec`) | `spec` em `projeto`; o resto em `maquina` | só a `spec/` | só a spec | não serve: os planos não chegam ao outro dev |
| Tudo só nesta máquina (`maquina`) | os quatro grupos em `maquina` | nada | nada | não serve |
| Num repositório à parte (`aparte`) | os quatro grupos em `aparte`, num repositório fora do projeto | nada do projeto: o ambiente fica fora dos commits | só quem recebe o ambiente do servidor que você escolheu | serve, com um servidor ligado: o plano e os recados vão pelo ambiente, e o código pelo git do projeto. O outro dev recebe o ambiente pelo instalar, em "Usar o ambiente da equipe" |

A combinação "spec só nesta máquina com os planos no projeto" é recusada: o `spec/` barrado barraria o `spec/estado.md`, e o pre-commit não tem exceção. Pela flag, `--ambiente junto|spec|maquina|aparte` escolhe o atalho, e `--destino GRUPO=projeto|maquina|aparte` troca o destino de um grupo sobre ele. O `--ambiente aparte` e o `--destino GRUPO=aparte` criam o sobreposto em `$HOME/.prumo/ambientes/<nome>.git` e recusam com a saída `2` fora da raiz git. Nenhuma das duas vale junto com `--ignorar` ou `--versionar`, que seguem valendo como antes e não gravam o `git.destinos`.

No `kit.json`, o bloco `git` guarda:

- `git.destinos`: `{grupo: projeto|maquina}`, com `aparte` nos grupos que vão ao repositório à parte.
- `git.resumo`: uma frase em linguagem simples que diz onde mora cada parte do ambiente e se o repositório à parte envia, e para onde. Exemplo: `Num repositório à parte, enviado a github.com/org/ambiente`. Ela nunca leva o caminho local nem credencial. O nome do servidor é o de quando ele foi ligado, e muda quando alguém o liga de novo com `remoto`: outro nome para o mesmo servidor, em outra máquina, sem `remoto`, não regrava o arquivo nem gera alerta. Com a spec fora do repositório à parte, ela diz com remoto (veja `prumo ambiente estado`) no lugar do host; o host só entra quando o próprio kit.json mora no repositório à parte. Um kit.json sem `git.destinos` não ganha resumo.
- `git.fora`: os caminhos que ficam só nesta máquina e que o pre-commit barra; a trava só soma à lista fixa com eles.
- `git.mensagem`: `kit` ou `neutra`.

Com `git.destinos`, ele manda: gravar `destinos` apaga o `ignorar` e o `versionar` legados, e gravar um deles apaga `destinos`, `fora` e `mensagem`. Sem `kit.json`, o hook assume a mensagem `kit`.

**A mensagem neutra** vale quando o grupo `planos` não vai com o projeto. O `commit-msg` então recusa, no texto do commit, a marca de plano, frente, tarefa e aprovação: `Plano:`, `Frente:`, `Spec-OK:`, `Doc-OK:` e `T-NNN`. Revert, cherry-pick e merge ficam isentos. Com `kit`, nada disso roda.

**Os vínculos e os escapes** vão pelo ambiente, e não pela mensagem:

- `PRUMO_TAREFA=T-NNN git commit ...` liga o commit à tarefa no mapa local. Sem ela, o `post-commit` não grava nada, e só avisa quando um plano em execução tem tarefa aberta, ou tarefa `[concluida]` que não está no mapa deste computador nem no que vem com o ambiente à parte (`docs/plans/mapa-tarefas.tsv`). A variável escrita errada (`T-12a`) avisa sempre.
- `SPEC_OK="<motivo>"` dispensa a spec no `commit-msg`, com um motivo de verdade.
- `MENSAGEM_OK="<motivo>"` deixa a marca passar na mensagem neutra, com motivo de 10 caracteres ou mais.
- `SEGREDO_OK="<motivo>"` solta, no `pre-commit`, os achados de chave daquele commit, com motivo de 10 letras ou mais que não repita a chave. A tela lista cada achado mascarado. Vale só no commit: no envio do ambiente à parte, o escape é o `enviar --aceitar`.

Cada escape grava a data, a chave e o motivo em `prumo/escapes`, dentro do `git-common-dir` do repositório.

**O mapa local da tarefa** fica em `$(git rev-parse --git-common-dir)/prumo/mapa`: uma linha `T-NNN<TAB>sha` por commit de tarefa, sem histórico. O `post-rewrite` troca o sha antigo pelo novo no rebase e no `commit --amend`. O arquivo é um por repositório, e os worktrees o dividem. É dele que o medidor lê o retrabalho das tarefas.

**O que se perde sem perceber:**

- `git clean -x` apaga o que está fora do git, e com ele o ambiente que ficou só nesta máquina (a `spec/`, a configuração do agente, as instruções).
- `git stash -a` recolhe esses mesmos arquivos ignorados: somem da pasta até o `git stash pop`.
- Um worktree novo não traz `spec/` nem os hooks. É preciso copiar o ambiente ou rodar o instalar nele.

**O safety-net** confere só os valores de `-m`, `--message` e `-F <arquivo>`. O heredoc e o `-F -` ficam só com o hook `commit-msg`.

### O repositório à parte: o comando `prumo ambiente`

O atalho `aparte` põe os quatro grupos num repositório git à parte, o **sobreposto**, que mora em `$HOME/.prumo/ambientes/<nome>.git`, fora da pasta do projeto. O `<nome>` é o nome da pasta do projeto, um hífen e 8 hexadecimais do caminho real: duas cópias do mesmo projeto na mesma máquina têm ambientes diferentes. A ligação mora nos dois lados, e nenhum `.git` novo entra na pasta do projeto: no `.git/config` do projeto (`prumo.ambiente`) e no sobreposto (`core.worktree`, `core.bare`, `status.showUntrackedFiles` e `prumo.projeto`).

**O que o assistente cria para si não vai ao repositório à parte.** Ficam só na máquina toda pasta `node_modules/`; o `package-lock.json`, o `bun.lock` e o `.gitignore` que o OpenCode gera em `.opencode/`; e, em qualquer `.claude/`, o que o Claude Code lista no `.git/info/exclude` (`scheduled_tasks.lock`, `scheduled_tasks.json`, `routines/.state/`, `worktrees/`, `checkpoints/`, `mailbox/`, `agent-registry.json`, `agent-memory-local`, `first-run` e `assistant-daemon-state.json`). O `.opencode/package.json` vai, porque é peça do kit. O que você mesmo põe nessas pastas (agente, comando, plugin) vai.

**Ligar o servidor.** O repositório à parte nasce sem remoto: nada sai da máquina até você escolher. Para mandá-lo a um servidor, crie lá um repositório vazio, com o nome que quiser, e rode `prumo ambiente remoto <url>` na raiz do projeto, num terminal. Na máquina, o remoto se chama sempre `ambiente` e o ramo é sempre `main`: os nomes são do kit, e o ramo `main` é o que aparece no servidor. A URL com usuário e senha embutidos é aceita. Quem chega depois, outro dev ou outra máquina, usa o instalar (abaixo); sem terminal, roda `prumo ambiente clonar <url>` na raiz do projeto.

**O caminho da equipe.** A Ana começa o projeto, guarda o ambiente no repositório à parte e o envia. O primeiro envio a um servidor vazio marca que falta chamar a equipe, e o primeiro envio com a instalação pronta termina com a mensagem, uma vez só:

```equipe
Para a equipe usar o mesmo ambiente:
1. Dê a cada pessoa acesso ao repositório, no site do servidor.
2. Mande a ela a mensagem abaixo (é só copiar):

   O ambiente de IA do projeto está num repositório
   à parte. Baixe o código do projeto e abra o
   terminal na pasta dele.
   Se este projeto já tem o prumo aí, rode antes:
     npx @bsdesenv/prumo remover
   Depois rode:
     npx @bsdesenv/prumo instalar
   Escolha "Usar o ambiente da equipe" e cole este
   endereço:
     https://github.com/equipe/projeto-ambiente.git
```

Enquanto o segundo passo da instalação não termina, o `enviar` manda o que há e, no lugar da mensagem, diz que ela aparece no próximo envio. Se algum arquivo do ambiente ainda está no git do código, a lista e o `git rm -f --cached` saem antes da mensagem: tire, faça o commit e envie o código antes de chamar a equipe. O endereço sai sem usuário, senha nem token; de um endereço ssh, fica só o usuário `git`. A mensagem não se perde: com o servidor confirmado e a instalação pronta, o `prumo ambiente estado` a traz inteira no fim, com o título "Para chamar alguém da equipe:"; antes disso, ele repete o endereço numa linha. Num projeto cuja `spec/` veio com o código e sem a pasta de nenhum assistente, o instalar diz que quem recebeu um endereço da equipe roda o `remover` antes. O Beto baixa o código do projeto, roda o instalar, escolhe os assistentes e, em "Como você quer instalar?", a terceira opção, "Usar o ambiente da equipe", que só aparece em projeto que ainda não tem o prumo:

```equipe
  ◆  Qual é o endereço do ambiente da equipe?
  │  É o endereço que quem começou o projeto mandou.
  │  Exemplo: https://github.com/equipe/projeto-ambiente.git
```

O Enter traz o ambiente, pelo mesmo caminho do `ambiente clonar`. Antes da busca sai o aviso de que o git pode pedir usuário, senha ou a confirmação do servidor, e a pergunta dele aparece no terminal. Endereço que não responde, ou que não tem um ambiente do prumo, volta à pergunta, com o Esc para cancelar. Endereço colado entre aspas ou com `git clone` na frente vale como o endereço. Acesso recusado pelo servidor ganha a explicação própria: num endereço https, a chave de acesso (token) no lugar da senha do site; na chave ssh recusada, cadastrá-la no site ou pedir o endereço https. Arquivo das pastas do ambiente que aqui é diferente do que chega, ou que só existe aqui (um plano seu, por exemplo), vira pergunta: guardar os seus em `~/.prumo/guardados/<projeto>-<data e hora>/` e usar os da equipe, ou cancelar, sem mudar nada. Nada seu vai à equipe sem você saber: para levar algum, copie-o de volta. Se não der para guardar, o prumo diz o arquivo, e os seus ficam no lugar. Arquivo do ambiente que está no git do código, e pasta do ambiente que aqui é um link, recusam antes de qualquer mudança: a tela manda atualizar o código (`git pull`) e, se o arquivo continuar no git, tirá-lo com `git rm -f --cached`, fazer o commit e rodar o instalar de novo. Quem removeu o prumo e volta não perde nada: o repositório que sobrou em `~/.prumo/ambientes/` muda de nome, e a tela diz onde ficou e quantas mudanças não tinham sido enviadas. Quem instalou o prumo sozinho antes do convite roda o `remover` e depois o instalar; o próprio instalar lembra disso, no fim, quando o projeto está em dia e sem servidor, e avisa que o `remover` guarda uma cópia. Sem seletor no terminal (`TERM=dumb`), o instalar mostra o `ambiente clonar <url>` antes da primeira pergunta. Ambiente sem resposta sobre a trava de commit faz o instalador perguntar, e um assistente que o Beto marcou e o ambiente não tem sai numa linha, com o comando que o inclui; se o ambiente não tem nenhum dos dele, o fim é esse passo, sem o "Pronto". Com tudo pronto no repositório, o fim é:

```equipe
  o  Pronto: o ambiente da equipe está neste projeto.
     Abra o Claude Code nesta pasta e peça a primeira tarefa.
```

Se quem começou ainda não terminou o segundo passo, o fim é o de sempre, com a linha que manda combinar com a equipe quem faz. A memória do assistente, que é de cada computador, não conta. Daí em diante os dois mudam o ambiente e o prumo junta; a seção "Ambiente à parte" do `CLAUDE.md` faz o assistente receber no começo da conversa e enviar ao fechar a tarefa.

O comando tem sete subcomandos, rodados na raiz do projeto. Num projeto instalado, no terminal, é
`./prumo ambiente <subcomando>`; o arquivo `./prumo` não vai para o repositório à parte
([seção 5.3](#53-o-comando)):

| Comando | O que faz | Saídas |
|---|---|---|
| `prumo ambiente iniciar` | Cria o sobreposto, ou religa o que já existe, e faz o primeiro salvar. Antes, devolve o salvo que sumiu da pasta. Idempotente. Numa worktree, recusa, também quando o repositório do ambiente sumiu; numa cópia feita com `cp -R`, cria o ambiente dela | `0` feito; `1` o projeto não tem grupo à parte, há marca de junção por resolver ou a worktree recusou; `3` junção por terminar: terminou o que tinha parado no meio, e há o que olhar antes |
| `prumo ambiente clonar <url>` | Traz o ambiente de um servidor para a raiz do projeto de outra máquina ou de outro dev. Recusa o que pisaria arquivo do projeto, o arquivo do ambiente que está no git do código e a pasta do ambiente que é um link, avisa o que só existe aqui e vai à equipe no próximo salvar, recusa o projeto que já tem um prumo próprio, guarda ao lado o repositório desligado que sobrou de antes e desfaz o que criou quando falha | `0` feito; `1` recusado, com o motivo; `4` o servidor não respondeu |
| `prumo ambiente estado` | Mostra a ligação, o remoto, o que falta salvar ou enviar, os termos, os aceitos em vigor e os alertas, com o endereço para a equipe quando há servidor. Lista o que falta na pasta: os salvos que sumiram, e os que ficaram de fora por vir do git do código. Não busca nada | `0`, sempre |
| `prumo ambiente salvar` | Commita o que está nos caminhos permitidos, com a ponte nos três trailers. Não envia. Antes, devolve o salvo que sumiu da pasta. O que veio do git do código fica de fora, e a tela diz por quê | `0` feito ou nada novo; `1` sem ligação ou sem grupo à parte, ou recusado porque a pasta não é a dona do ambiente; `3` terminou o que tinha parado no meio, e há o que olhar antes |
| `prumo ambiente salvar --apagar <arquivo ou pasta>...` | Apaga de vez: tira da pasta e do ambiente, num commit só. Recusa, sem mexer em nada, o que não está no ambiente, o que tem mudança por salvar, a junção que não terminou e o que o salvar deixou de fora. Na junção por terminar, só o arquivo que ela marcou sai, e fica resolvido como apagado; sem outro por resolver, a junção termina ali | `0` feito; `1` recusado, com o motivo; `2` sem caminho (uso inválido) |
| `prumo ambiente salvar --da-pasta <arquivo ou pasta>...` | Salva o que o salvar deixou de fora por vir do git do código, quando a versão certa é a da pasta. Só vale para o que é do ambiente, e uma pasta vale por tudo o que há nela. Recusa o `kit.json` de fora que tiraria a spec do ambiente | `0` feito; `1` recusado, com o motivo, como o caminho que não é do ambiente; `2` sem caminho (uso inválido); `3` como no `salvar` |
| `prumo ambiente enviar [--aceitar]` | Confere o host confirmado, busca o `main` do servidor, junta com o que está aqui quando os dois lados andaram, varre os commits que vão sair, abre com o que sai do servidor (`Sai do servidor: N arquivos`, com a lista), avisa e manda o que já está salvo. Quando precisa juntar antes, a linha da junção vem antes do `Sai do servidor`. Com uma junção por terminar, diz que falta terminá-la e não manda nada. No primeiro envio a um servidor vazio, mostra a mensagem pronta para a equipe. Se o servidor andar entre a busca e o envio, junta de novo, até três vezes | `0` enviado ou nada a enviar; `1` recusado, como o histórico do servidor refeito por fora; `3` não enviou: falta você terminar a junção, há arquivo sem salvar no caminho ou o servidor mudou nas três tentativas; `4` o servidor não respondeu |
| `prumo ambiente receber` | Antes, devolve o salvo que sumiu da pasta. Busca o `main` do servidor, avança, ou junta quando os dois lados andaram. Nos dois casos, quando o servidor tirou arquivos, diz `Quem enviou apagou: N arquivos`, com a lista. Nunca envia | `0` feito ou nada a receber; `1` recusado, como o arquivo que o ambiente não pode ter ou o histórico do servidor refeito por fora; `3` há arquivo sem salvar no caminho ou falta terminar a junção; `4` o servidor não respondeu |
| `prumo ambiente receber --desistir` | Volta atrás a junção não terminada, ao que você tinha salvo. O que você escreveu depois dela fica guardado fora do projeto, em `prumo/desistido`, e nada ali é gravado por cima | `0` feito ou nada a desistir; `1` há coisa sua no lugar de um arquivo que precisa voltar |
| `prumo ambiente remoto <url>` | Escolhe o servidor. Mostra o aviso de saída de dado e pede a confirmação num terminal; sem terminal, não grava. Com a spec à parte, salva no ambiente o `kit.json`, que passa a dizer o nome do servidor que você deu | `0` gravado; `1` sem terminal, não confirmado, ou a pasta não é a dona do ambiente; `2` URL inválida |

O `prumo ambiente enviar --so <caminho>... --de <pasta> --base <commit> --mensagem <arquivo>` é das peças do kit, e não de uso no dia a dia: o `frentes.sh` o usa para enviar só os caminhos pedidos, com o conteúdo que está em `<pasta>`, sem juntar. O `assumir` leva assim o plano, o README e os prompts; o `comunicar`, o recado. O `--base` diz de que commit do servidor a cópia saiu: se o servidor andou depois, o comando sai 3, e a peça refaz a cópia. O que você tem por salvar, ou salvo e ainda não enviado, não vai junto. A pasta do projeto só recebe o que foi enviado depois de o servidor aceitar. Se não enviar, nada fica salvo. O `prumo ambiente receber --so-busca`, também das peças, atualiza só a cópia do servidor que este computador guarda, sem mexer na pasta: é o que a conferência antes do `git push` usa.

Os códigos de saída: `0` feito, ou nada a fazer; `1` recusado, com o motivo; `2` uso inválido; `3` falta um passo seu, porque o outro lado andou; `4` o servidor não respondeu, e o `estado` sai sempre com `0`: o que falta é alerta.

**O arquivo que some da pasta volta.** O git do código troca de branch, faz merge e pull, e pode apagar um arquivo que ele ignora, sem perguntar. Quando o arquivo está salvo no ambiente, o `salvar`, o `receber` e o `iniciar` o devolvem antes de qualquer outra coisa, sem escrever por cima do que existe. Com a trava do git ligada, o `post-checkout` e o `post-merge` já o devolvem na hora, na troca de branch, no merge e no pull. Apagar é um pedido: `prumo ambiente salvar --apagar <arquivo ou pasta>` tira o arquivo da pasta e do ambiente num commit só, e recusa o que não está no ambiente, o que tem mudança por salvar, o que tem junção por terminar e o que o salvar deixou de fora. Com a junção por terminar, ele só apaga o arquivo que ela marcou; o marcado que apenas sumiu da pasta volta com as marcas, e a falta nunca termina a junção. Trocar o nome de um arquivo que o git do código nunca guardou segue com um `salvar` comum. Se ele guarda o nome antigo, em qualquer branch, o sumiço pode ser dele: o arquivo volta, e a tela diz que há um novo com o mesmo conteúdo e dá o `salvar --apagar` do antigo. O que a tela diz que ficou de fora, por ter vindo do git do código, só entra com `prumo ambiente salvar --da-pasta <arquivo ou pasta>`, e quem decide é você. Fica de fora a cópia que o código guarda, e a edição feita em cima de uma cópia que o git escreveu na pasta (troca de branch, `reset --hard`), mesmo com o arquivo ainda no git do código; com ele lá, a sua edição continua entrando. Depois de um `git add` desfeito, de um `stash pop` ou de um `pull` com autostash, o git não guarda a hora da cópia, e a edição fica de fora. O que o `salvar` recusou continua de fora, mesmo depois de a cópia sair do git do código, até você decidir: com o `--da-pasta`, ou apagando o arquivo da pasta e rodando o `receber`. Depois, tire a cópia do git do código com o `git rm -f --cached` que a tela dá, para não se repetir. A mesma conta vale para terminar uma junção, a não ser que o arquivo fique igual à sua versão ou à do servidor, e não à cópia que o git do código tem ali. O fim de linha do Windows, convertido pelo git do código ou guardado nele, não atrapalha essa conta. No branch antigo, o `kit.json` velho também não muda quais partes vão ao repositório à parte. A edição que não foi salva não volta: rode `prumo ambiente salvar` antes de trocar de branch. Se os planos ou as regras já sumiram, ou voltaram a uma versão antiga, veja [PROBLEMAS.md](../PROBLEMAS.md#sumiu), ou rode `prumo problemas sumiu`.

**O ambiente obedece a uma pasta só.** Cada ambiente tem uma pasta dona, a que ele guarda. Numa worktree do projeto, o `salvar`, o `receber`, o `enviar`, o `remoto` e o `iniciar` recusam, dizem qual é a pasta dona e não mudam nada. Numa cópia feita com `cp -R`, o `salvar`, o `receber`, o `enviar` e o `remoto` também recusam; o `iniciar` da cópia cria um ambiente só dela, e a pasta original segue salvando no seu. Para uma segunda cópia com ambiente, faça um `git clone` do projeto noutra pasta e rode `prumo ambiente clonar <url>` nela. O `estado` funciona nas duas e diz qual é a pasta dona. O `enviar --so` de outra pasta envia, e diz que o arquivo chega à pasta dona com um `receber` feito lá; com uma junção por terminar, ele recusa, sem retomá-la dali. O `receber --so-busca` também segue.

**O aviso de saída de dado.** O `remoto` mostra o aviso antes de pedir a confirmação: enviar o ambiente a um servidor leva a ele os commits do sobreposto, com a ponte e o que estiver salvo. Quem escolhe o servidor é você. Cada `enviar` repete o aviso com o host, a quantidade de commits, os arquivos (até 20, depois "e mais N"), os achados que você já aceitou e quantos arquivos ficaram sem salvar. É aviso, não pergunta. Se o endereço tiver senha ou token, eles não aparecem na tela; para senha, use o gerenciador de credenciais do git. O envio só vai ao host que você confirmou com `prumo ambiente remoto <url>`, e um `git remote add` pelo git cru não basta para enviar.

**De onde vem a lista do que vai à parte.** Do `spec/_fontes/kit.json`: entre o que o git do código pôs na pasta e o salvo no ambiente, vale o mais novo. Sem o arquivo na pasta, ou com a cópia velha de um branch antigo, vale o salvo: ali o `instalar` e o `atualizar` não encurtam a lista, e o `salvar` diz o que ficou de fora. O `kit.json` do projeto que devolveu a spec ao projeto, mais novo que o salvo, vale, e a spec sai do ambiente desta cópia. Se a equipe mudou o que vai à parte e o seu computador não acompanhou, rode `prumo instalar --destino <grupo>=<destino>`. A escolha de destino que você faz no `instalar` fica gravada no ambiente na hora. Com a spec no projeto, o `kit.json` não é do ambiente, e vale o do branch.

**Dois devs no mesmo ambiente.** Cada um salva e envia, como faria se o ambiente estivesse no repositório do projeto. O que só um mudou entra sozinho, e o mesmo arquivo mudado em trechos diferentes também: a junção é a do próprio git, num commit de dois pais, sem reescrever o histórico nem forçar o envio. O `docs/plans/mapa-tarefas.tsv`, em que cada um só acrescenta linha, fica com as linhas dos dois. O que um concluiu e publicou ali conta para o outro: o aviso do commit não pede a tarefa já feita, e o painel liga os commits dele às tarefas. O arquivo é gravado inteiro de uma vez, e uma falha no meio não o corta. O aviso do commit e o painel só o leem quando é arquivo comum; o `assumir`, o `ambiente estado` e o medidor de consumo o leem sem essa conferência. Quando os dois mudaram o mesmo trecho de um texto para gente (`.md` ou `.txt` que não seja agente, comando, skill, gancho nem fixture), o arquivo fica com as duas versões marcadas como "a sua versão" e "a versão do servidor". Deixe o que vale, apague as marcas (o assistente faz isso, se você pedir), rode `prumo ambiente salvar` e depois `prumo ambiente enviar`. Enquanto há marca, o `salvar` recusa e diz a linha, o `enviar` e o `receber` dizem o que falta, e o `estado` mostra o alerta. Para apagar de vez um arquivo marcado, rode `prumo ambiente salvar --apagar <arquivo>`: apagá-lo da pasta não resolve, porque ele volta. Se um apagou o arquivo e o outro mudou, fica a versão mudada, e a tela diz o `salvar --apagar` para quem queria a exclusão, com a junção terminada. Renomear conta como apagar um arquivo e criar outro: se um renomeou e o outro mudou, ficam os dois. O que um programa lê (`settings.json`, `kit.json`, `opencode.json`, ganchos, scripts, agentes, comandos, skills) e o que não é texto nunca leva marca: fica a sua versão, inteira, e a do servidor é copiada para `prumo/do-servidor` na pasta do repositório do ambiente, no caminho que a mensagem diz. A junção também espera o `salvar`: se quiser algo da versão do servidor, traga para o arquivo antes. O `estado` lista esses arquivos.

**Dois devs no mesmo plano.** O plano pode morar no ambiente: o que muda nas frentes está em [Frentes](#frentes-uma-feature-um-ou-mais-devs), em "Com o plano no ambiente à parte".

**O que a junção não faz.** Arquivo do ambiente com mudança não salva no caminho segura tudo: nada é mexido até o `salvar`. Do servidor só entra arquivo comum, ou link para um deles, dentro da lista do ambiente: código do projeto é recusado, no avanço e na junção. A lista conferida é a daqui somada à do `kit.json` que chega: quando um lado põe um grupo à parte, o `receber` do outro traz os arquivos e ajusta o exclude; se algum deles ainda está no git do código naquela cópia, a mensagem manda atualizar o código antes. A tela diz que parte passou a ser guardada, e avisa quando ela traz ganchos e configurações que o assistente roda. Parado no meio, o comando seguinte aplica a lista que faltou. Nenhum gancho do projeto nem do seu git roda nesses comandos, fora os do próprio ambiente, e a assinatura de commit do seu git não vale para o commit de junção. Parada no meio (Ctrl+C, disco cheio, processo morto), o comando seguinte termina o que faltava; se há arquivo para você olhar, ele explica e para, e quem fecha a junção é o `salvar` depois. O arquivo que você muda enquanto o que chega é gravado fica como você deixou: a versão que chegava vai para `prumo/do-servidor`, e a junção espera o `salvar`. Um comando do ambiente por vez em cada cópia: o segundo espera até 30 segundos e depois recusa, dizendo que processo está com a vez, salvo se o primeiro ainda está juntando, gravando, conferindo ou enviando, e então segue esperando e diz isso. Passo que leva mais de 3 segundos diz o que está fazendo (onde o sistema de arquivos não sabe travar, o comando avisa e segue sem a trava); o `estado` só lê e não espera. O `salvar` que esperou e encontra a junção parada mostra o que há e não a fecha: o seguinte fecha. No commit de junção, a varredura do `enviar` olha, no arquivo que resultou, as linhas que nenhum dos dois lados tinha, que é o que você escreveu ao resolver.

**Link e repositório dentro do ambiente.** Link simbólico vale quando o alvo é um caminho relativo que cai num arquivo do próprio ambiente, como o `AGENTS.md` para o `CLAUDE.md`; qualquer outro é recusado no `salvar`, no `receber` e no `clonar`. O link cujo alvo saiu (alguém o renomeou ou apagou) não trava quem recebe: ele entra, com um aviso que diz o que fazer. Uma pasta com git próprio dentro do ambiente fica de fora do `salvar`, que diz qual é.

**O que a junção não deixa acontecer.** Arquivo novo que chega nunca é gravado por cima do que já está no disco, nem o que está num repositório git dentro do projeto: nada é mexido, e a mensagem diz o caminho. O ambiente guarda cada arquivo byte a byte: fim de linha (`core.autocrlf`, `eol`), filtro e `ident`, seus ou do `.gitattributes` do projeto, não valem nele. O cálculo não usa a configuração do seu git: driver de junção, filtro e monitor de arquivos não rodam nele. Se o histórico do servidor foi refeito por fora (push forçado), o `receber` e o `enviar` recusam, para não trazer de volta o que alguém tirou: fale com quem cuida do servidor (o passo a passo está logo abaixo). Nome de arquivo que não é UTF-8 é recusado na chegada, e quem o enviou dá outro nome.

**Servidor com o histórico refeito.** O `receber` e o `enviar` recusam enquanto o servidor não tiver de volta o que tinha. Se o time combinou ficar com o que está no servidor, estes comandos guardam o que é seu numa pasta fora do projeto, `$HOME/ambiente-guardado`, e trazem o ambiente de novo. Nada é apagado. Rode na raiz do projeto, de uma vez:

```sh
npx @bsdesenv/prumo ambiente salvar &&
  antigo=$(git config --get prumo.ambiente) &&
  url=$(git --git-dir="$antigo" remote get-url ambiente) &&
  guarda="$HOME/ambiente-guardado" &&
  mkdir "$guarda" &&
  git --git-dir="$antigo" --work-tree=. ls-files -z | while IFS= read -r -d '' arquivo; do
    mkdir -p "$guarda/$(dirname "$arquivo")" && mv "$arquivo" "$guarda/$arquivo" || { cat >/dev/null; false; }
  done &&
  mv "$antigo" "$guarda/repositorio.git" &&
  git config --unset prumo.ambiente &&
  npx @bsdesenv/prumo ambiente clonar "$url" &&
  { [ ! -f "$guarda/repositorio.git/prumo/termos" ] ||
    cp "$guarda/repositorio.git/prumo/termos" "$(git config --get prumo.ambiente)/prumo/"; }
```

Depois, traga de `$HOME/ambiente-guardado` o que ainda falta no projeto, menos o que o time tirou de propósito, e rode `prumo ambiente salvar` e `prumo ambiente enviar`. O seu histórico antigo fica em `repositorio.git`, dentro dessa pasta. Se a pasta já existir, nada acontece: dê outro nome a ela nos comandos. Se o primeiro `salvar` recusar por marca de junção, rode antes `prumo ambiente receber --desistir`.

**A varredura** confere cada commit que vai sair, com a mensagem, os trailers e as linhas somadas do diff, e recusa o envio ao achar: um segredo nos formatos conhecidos (chave privada, chave da AWS, tokens do GitHub, GitLab, Slack e Google, e as chaves que começam por `sk-ant-`, `sk-` e `npm_`), uma URL com usuário e senha, um valor atribuído a chave como `password`, `token`, `secret` ou `chave`, a chave num cabeçalho (`Authorization: Bearer` ou `Basic`, `x-api-key`, `api-key`), numa opção de comando (`--api-key`, `--token`, `--secret`, `--password`, com o valor na mesma linha ou na seguinte) ou no parâmetro de um endereço (`?token=`), ou um termo da lista. A referência a uma variável (`${VAR}`, `{env:VAR}`) passa; a seção [Onde a chave para, e onde não](#onde-a-chave-para-e-onde-não), no fim de 10.2, diz quais são. O achado mostra o commit, o `arquivo:linha`, o tipo e o valor mascarado (só os 4 primeiros caracteres). Arquivo binário também recusa, salvo com `--aceitar`, porque PDF, docx e UTF-16 levam texto que a varredura não lê. O `--aceitar` só vale num terminal: ele grava a impressão do achado em `prumo/aceitos` e o motivo em `prumo/escapes`, e o `pre-push` respeita o que foi aceito. Tirar do arquivo e rodar `salvar` resolve: quando o que a varredura barra nos commits não enviados já saiu da versão de agora, o `enviar` os refaz num commit só, com o conteúdo de agora, sobre o que o servidor tem, e é ele que sai. Nada do que está no servidor é reescrito, e o que já tinha sido aceito continua aceito.

**A lista de termos** fica em `$HOME/.prumo/ambientes/<nome>.git/prumo/termos`, um termo por linha, sem distinguir maiúsculas, e nunca vai ao git. A lista do mantenedor do kit não serve aqui: ela traria os termos do kit para o projeto de quem o usa. O `estado` mostra quantos termos há e alerta quando a lista está vazia.

Os arquivos `termos`, `aceitos` e `escapes` são do dev. Ficam em texto simples dentro do `prumo/` do sobreposto (`prumo/termos`, `prumo/aceitos` e `prumo/escapes`): o `--aceitar` grava nos dois últimos, mas quem põe, lê, edita e apaga é o dev. Eles ficam no git-dir, fora dos commits, e não vão ao servidor.

**O `prumo remover` desliga o sobreposto e não o apaga.** Ele tira só a ligação do `.git/config` do projeto e deixa o sobreposto como está, com o histórico do dev, talvez com commits que ainda não saíram. O relatório diz onde ele está, quantos commits não foram enviados (ou "sem remoto") e o comando para apagá-lo à mão. Nenhuma flag apaga. Um `instalar` depois, na mesma pasta, religa o mesmo sobreposto e não salva nada sozinho: se a árvore difere do último commit, ele mostra a diferença e deixa a decisão ao dev.

**Trocar pelo `atualizar --escolhas`.** A prévia do `atualizar --escolhas` diz se o sobreposto nasce, é religado ou fica desligado, antes de o dev confirmar. Para o atalho `aparte`, ele nasce ou é religado, e o primeiro salvar leva a ele o que entra; o que o projeto versionava desses grupos sai do índice do git do projeto (`git rm --cached`), e a prévia diz isso. Do `aparte` para outro atalho, o sobreposto fica com os commits, desligado se nenhum grupo continua à parte. Um grupo que passa de à parte para `projeto` sai do índice do sobreposto no próximo salvar.

**O instalar e o atualizar devolvem antes de escrever.** Num projeto ligado a um ambiente à parte, os dois trazem de volta o que sumiu da pasta antes de qualquer pergunta ou arquivo novo. O `atualizar` sem `--aplicar` nem `--escolhas`, e o `instalar --simular`, só dizem o que falta e mandam rodar `prumo ambiente receber`. Na worktree do projeto, os dois recusam antes de escrever. A peça que a atualização tira sai também do ambiente à parte, e não volta: o que o próprio prumo apaga não é devolvido.

**Limites do repositório à parte:**

- O `git clean -x` apaga os arquivos do ambiente à parte que estão na pasta do projeto. O que foi salvo volta com o `receber` ou o `salvar`; o que não foi salvo se perde, e o `estado` lista o que falta.
- O `git stash -a` recolhe os arquivos do ambiente à parte: somem da pasta até o `git stash pop`. Se eles já voltaram pelo `receber` ou pelo `salvar`, o `git stash pop` recusa os que existem.
- O worktree novo do projeto não traz o ambiente, porque o sobreposto tem um `core.worktree` só e os arquivos dele não aparecem na pasta do worktree novo. O worktree ligado: um worktree do projeto compartilha o `.git/config`, então vê a ligação. O `salvar`, o `receber`, o `enviar` e o `iniciar` nele recusam e dizem qual é a pasta do ambiente.
- O git cru com os ganchos desligados contorna o comando e os ganchos do sobreposto (com `core.hooksPath` apontado para outro lugar, ou com `--no-verify`). Não há trava para esse caso nesta versão.
- A edição por salvar que o git troca ao ir a um branch antigo se perde. `salvar` antes, ou `git checkout --no-overwrite-ignore`, evita.
- Com o arquivo ainda no git do código, depois de um `stash pop`, de um `pull` com autostash, de um `git add` desfeito ou de uma ferramenta que esconde e devolve as mudanças antes do commit, cada edição pede o `salvar --da-pasta`. Tirar a cópia do git do código evita a repetição; o que já foi recusado continua de fora até você decidir.
- `git restore --source=<commit> <arquivo>`, `git checkout-index -f` e ferramenta que fixa a hora dos arquivos põem a cópia do código na pasta sem o prumo perceber; editada depois, ela entra.
- Com `ident`, `working-tree-encoding` ou filtro (como o LFS) nos arquivos do ambiente, a edição commitada no código antes do `salvar` pede o `salvar --da-pasta`.
- Editar em cima da cópia do código (num branch antigo, ou depois de um `reset --hard`) e tirá-la do git do código antes de qualquer `salvar` leva a edição feita sobre a versão velha. O mesmo pelo `git stash`: depois de um `stash pop` com conflito, ela entra quando você a tira do git do código e o stash deixa de existir, sem um `salvar` no meio. O `enviar` lista o que vai, e a versão anterior fica no histórico do ambiente.
- Com a spec de volta ao projeto, o servidor do ambiente ainda guarda a antiga, e quem chega não consegue o `ambiente clonar` enquanto ela estiver lá. Nesse caso, não siga o `git rm` que a tela do `ambiente clonar` dá: ele tiraria a spec do projeto.
- Quando a equipe devolve a spec ao projeto, a mudança de spec salva só no ambiente fica no histórico dele, e a não salva é trocada pela do código no `git pull`: receba e salve antes.
- Sem o gancho, o arquivo recusado que some e é recriado à mão pede o `--da-pasta` uma vez.
- Se você devolver a spec ao projeto com a junção por terminar, rode `ambiente receber --desistir` e refaça os quatro comandos que a tela deu.
- Com a spec devolvida ao projeto, não rode o `ambiente iniciar` num branch de antes do ambiente. Se rodou e o git não deixa voltar ao seu branch, tire a pasta `spec/` dali.
- Se a pasta dona mudou de nome, uma cópia antiga dela feita com `cp -R` pode assumir o lugar e enviar a versão velha.
- No branch antigo, a pasta fica com as regras e os planos antigos: são arquivos do código naquele branch, e o prumo não mexe neles.
- Se o branch antigo também guarda os ganchos `post-checkout` e `post-merge`, eles somem com o resto; quem devolve os arquivos é o `receber` ou o `salvar`.

---

## 7. A pasta `spec/`, arquivo por arquivo

Cada arquivo responde **uma** pergunta. Se você não sabe onde escrever algo, procure a pergunta.

| Arquivo | Responde | Exemplo do que entra |
|---|---|---|
| `produto.md` | O que este sistema **é** | Para quem serve, quais módulos existem, quais entidades e perfis |
| `regras.md` | O que **não** pode ser feito, nunca | "Não alterar a estrutura de tabela por migration: as tabelas existem em produção" — sempre com o porquê |
| `convencoes.md` | **Como** se escreve código aqui | Onde mora cada camada, o que reusar antes de criar, quais comandos de verificação rodar |
| `convencoes-processo.md` | Como se escreve o que **não** é código | Estilo de plano e parecer, onde arquivo novo mora. Lido só na fase de planejamento |
| `roteamento.md` | Quanto processo e qual modelo cada tarefa merece | A tabela de decisão, os nomes dos subagentes, o registro de calibração |
| `glossario.md` | O que cada termo do domínio significa | Principalmente **os pares que se parecem e não são a mesma coisa** |
| `estado.md` | Onde o projeto está agora | Direção atual, decisões tomadas, perguntas em aberto (`Q-001`, `Q-002`…) |
| `features/<nome>.md` | O que esta entrega específica faz | Histórias, critérios de aceite, suposições e o grafo de execução |
| `README.md` | Índice da pasta | Mais a tabela Rosetta, que traduz os nomes do mercado para os nomes daqui |

Duas regras que valem para a pasta inteira:

1. **Ela só vale enquanto for verdade.** Uma `spec/` desatualizada é pior que nenhuma: a IA
   acredita nela.
2. **Regra sem o porquê é contornada.** Toda regra em `regras.md` traz a consequência concreta de
   violá-la. Sem isso vira burocracia, e a primeira pessoa com pressa passa por cima.

---

## 8. O fluxo de trabalho: SPECIFY, PLAN, TASKS, IMPLEMENT

Este é o coração do kit, e mora na skill `spec` ([`pecas/spec/SKILL.md`](../pecas/spec/SKILL.md)).

### As quatro fases

| Fase | Obrigatória? | O que entrega |
|---|---|---|
| **SPECIFY** | Sempre | O que muda (em comportamento, não em arquivo), o que fica **fora** de escopo, e como se prova que funcionou |
| **PLAN** | Só em tarefa grande | Arquitetura, análise de reuso, o que já existe que resolve parte disso |
| **TASKS** | Só em tarefa grande | O grafo em etapas: 1 tarefa = 1 entregável = 1 commit, de 2 a 5 minutos, com dono de arquivo e de contrato |
| **IMPLEMENT** | Sempre | Implementar, testar, verificar, revisar quando pagar, e commitar |

### O grafo de execução

Em tarefa grande, a quebra em tarefas vira um grafo no bloco ` ```plano ` da própria feature. Cada
tarefa declara os arquivos que **só ela escreve**, o contrato que possui ou apenas lê, de que tarefa
depende, o contexto mínimo, a prova observável e o comando de verificação. As etapas saem do grafo:
a etapa 1 começa inteira no mesmo turno, até o `limite` de revisão declarado; a etapa seguinte só
começa depois de a anterior integrar e verificar.

O `verificar-plano.sh` prova o grafo antes de gastar token: ciclo, dependência inexistente, dois
donos no mesmo arquivo ou contrato, consumidor antes do dono, tarefa sem prova ou AC sem cobertura
saem em vermelho. A validação é determinística e barata; o julgamento de se o `limite` é ambicioso
continua com o usuário.

Uma tarefa do bloco, tirada das fixtures do validador:

```
### T-004 — Criar pedido [pendente]
- refs: AC-001, AC-004
- depende: T-001
- escreve: src/pedidos/criar.ts, src/pedidos/criar.test.ts
- possui: -
- le: ContratoPedido
- contexto: src/types/pedido.ts, src/pedidos/criar.ts
- prova: o pedido criado aparece no relatório
- verifica: npm test -- criar
- executor: pleno
- decidir: a validação do pedido contra o contrato novo
```

| Campo | O que declara | O que o validador reprova |
|---|---|---|
| `refs` | Os critérios de aceite (`AC-xxx`) que a tarefa cobre | AC que nenhuma tarefa cobre |
| `depende` | As tarefas que precisam fechar antes. É daqui que saem as etapas | Ciclo, tarefa inexistente, e dependência sem arquivo nem contrato em comum que não diga o porquê em `motivo_depende` |
| `escreve` | Os arquivos que só ela escreve | Dois donos no mesmo arquivo |
| `possui` e `le` | O contrato que ela define, ou que só lê | Dois donos no mesmo contrato, e quem lê antes de quem define |
| `contexto` | O mínimo que o executor precisa abrir | — |
| `prova` e `verifica` | O que se observa quando fica pronta, e o comando que confere | Tarefa sem prova |
| `frente` | Com `devs` 2 ou mais: `0` é a fundação, `1` a `N` é o dev de cada frente | Frente ausente ou fora do intervalo, dependência entre frentes, `possui` ou arquivo de `hubs` fora da frente 0, arquivo em duas frentes, frente sem tarefa |
| `executor` e `decidir` | O degrau (seção 9) e, no `pleno`, a prova da pergunta do degrau | `decidir` vazio acima do `mecanico`, sem pergunta nem prefixo ou citando decisão do plano; `mecanico` com `decidir` cheio; `pleno` com mais de 5 caminhos ou com diretório, sem `justificativa_pleno` |

No topo do bloco ficam o `limite` (quantas tarefas a etapa abre de uma vez: a capacidade de
revisão), a `justificativa` dele e a `parada` (quando a etapa para). A cada gravação da feature, o
hook `aviso-plano` roda o validador e põe no contexto as etapas, ou as falhas.

### Frentes: uma feature, um ou mais devs

No topo do bloco fica também o `devs`: quantos devs trabalham nesta frente de trabalho. A skill
`spec` o pergunta no TASKS, quando a pessoa não disse no pedido, e o validador exige o campo
enquanto a feature tem tarefa pendente. `devs: 1` quer dizer sem frentes: as tarefas não levam
`frente`. Com 2 ou mais, cada tarefa leva `frente`:

- **frente 0, a fundação:** contratos (`possui`), arquivos de `hubs` e dependências novas. Entra
  antes das outras, e é o início do plano;
- **frentes de 1 a N:** uma por dev, com arquivos que só ela escreve. Uma frente depende só da
  fundação ou de si mesma.

`hubs` é opcional: lista os arquivos centrais (rotas, menu, permissões) que só a fundação edita.
O validador reprova frente ausente ou fora do intervalo, `possui` ou arquivo de `hubs` fora da
fundação, dependência entre frentes, arquivo em duas frentes e frente sem tarefa. Avisa história
dividida entre frentes e frentes desequilibradas, e imprime a divisão de cada dev. Feature com todas
as tarefas concluídas não precisa de `devs`: é feature antiga, e não fica vermelha.

O cabeçalho pode guardar o nome de quem pega cada frente: `dev_0: Sicrano`, `dev_1: Fulano`,
`dev_2: Beltrano`. É opcional e se preenche quando cada dev diz a frente. O nome vem do
`git config user.name` do dev, o mesmo dos commits, qualquer que seja o remoto (GitHub, GitLab ou
outro); a pergunta da frente já traz o nome, para o dev corrigir ali se estiver errado. Quem planeja
diz a sua logo depois da quebra, e os outros, quando abrem a sessão para executar. Com o `user.name`
vazio ou genérico (`root`, `ubuntu`), a skill pergunta o nome também. Nas próximas sessões, ela lê o
mapa em vez de perguntar. O validador confere o índice
(0 a `devs`), nome vazio, lacuna e frente repetida (a fundação pode repetir), e não exige todos os
nomes de uma vez. Um dev pode ter mais de uma frente, cada uma no seu worktree: o mesmo nome em duas
frentes passa. **Sem o nome no mapa, a skill não executa tarefa
de frente:** pergunta a frente, grava e segue; nunca escolhe por eliminação, e não
sobrescreve o nome de uma frente ocupada sem confirmar. Com a spec versionada, o mapa chega aos
outros clones pelo `git pull`.

Na execução, a etapa inteira começa no mesmo turno, um subagente por tarefa, até o `limite`. Fora de
`escreve` o subagente não edita, e fora do contrato ele para e reporta. Ele não commita: devolve o
diff e a evidência (comando, saída e código de saída), e a sessão integra, verifica a etapa uma vez e
commita tarefa por tarefa, marcando `[concluida]` no bloco. É desse status que a retomada lê, depois
de compactar ou noutra sessão: a linha `retomar` do validador diz de onde seguir. O executor que
falha com defeito provado e local ganha uma volta no mesmo degrau; na segunda falha, a etapa sobe a
tarefa pela regra de 1 strike e a registra em `SUBIDAS:`, e as outras não mexem no arquivo dela.

**A fase sem `/clear`.** A fase aprovada roda até o fim na mesma sessão de condução, sem `/clear`. A
sessão manda cada etapa à peça `etapa`, num contexto novo, que delega as tarefas, faz a triagem, roda o
portão e commita; a sessão não carrega o diff das tarefas. Para só em bloqueio, em portão vermelho
depois de nova tentativa, em decisão do dono (merge, tag, publicação, cota ou direção) ou no limite de
uso. No limite, a etapa para entre tarefas, e o condutor retoma pela linha `retomar` quando o runtime
voltar.

**O git da frente.** Cada frente trabalha no branch `frente/<id>`, saído da `desenv`, com um commit por tarefa
verde. Ao fim de cada etapa: `git fetch`, rebase na `origin/desenv`, suíte verde e
`git push origin HEAD:desenv`, sem trocar de branch. No mesmo computador, cada frente tem o seu worktree (a
sua cópia do projeto, com o plano no ambiente à parte). Conflito no rebase em arquivo da outra frente para a
etapa: a etapa para, e o caso vai ao dono, porque o recorte errou. A skill `spec` traz o fluxo na seção
"Executar uma etapa", e o `roteamento.md` do projeto, na seção do worktree da frente.

**Comunicados entre frentes.** Cada frente escreve só no próprio arquivo vivo, na seção `## Comunicados`
(com dois devs ou mais, na subseção `### Frente <n>` dela), com entradas datadas e sempre com prova
(arquivo:linha, ou comando e saída). Ninguém escreve no arquivo vivo da outra frente. Todo achado que
toca arquivo, contrato ou regra de outra frente, bloqueie ou não, vira comunicado. Ao fim de cada etapa,
depois do rebase, a frente roda `sh spec/_fontes/frentes.sh comunicados` e trata o que a afeta antes de seguir.
O arquivo é público como o repositório: não leva dado pessoal, nome de pessoa, instituição, outro projeto,
caminho local, chave, token, senha nem dado crítico de infraestrutura. O comando, o id e o commit citado
estão na seção seguinte.

### Várias frentes e vários planos ao mesmo tempo

Um dev pode ter mais de uma frente, e o repositório pode ter mais de um plano em execução. O que impede
dois trabalhos de pisar no mesmo arquivo é o git, e os comandos ficam em `sh spec/_fontes/frentes.sh`. No
terminal, você chama o mesmo script por `./prumo frentes <comando>` ([seção 5.3](#53-o-comando)), e
`./prumo frentes --help` lista os comandos: primeiro os de quem trabalha numa frente, depois os que o
assistente e os ganchos chamam.

**Ids.** O `T-NNN` é único no repositório, nos planos abertos e concluídos. Dois planos abertos com o
mesmo id reprovam o validador. Um plano novo começa na centena seguinte à maior em uso;
`sh spec/_fontes/verificar-plano.sh --ids` diz qual. A frente se chama pelo nome do plano sem `.md`, quando
o plano tem `devs: 1` (`<plano>`), e por `<plano>.<n>` quando tem dois devs ou mais. O id de cada comunicado
segue a frente, com a data e a hora da máquina, por exemplo `C-051226-1432-minha-feature.1`, e quem grava
é o comando.

**A pasta do plano.** Com dois devs ou mais, o que sai do plano fica numa pasta ao lado de `<plano>.md`,
com o mesmo nome sem `.md`: o `README.md` da pasta, com a tabela das frentes, o grafo e quem pegou cada
uma, e o `frente-<n>/prompt.md` de cada frente, de 1 a `devs`. A pasta precisa estar no git do projeto, ou
no ambiente à parte, porque é por um deles que o prompt chega aos outros devs. Todo arquivo gerado começa pela linha do id, que diz a frente, as
tarefas e o comando que o gerou. Quem edita essa linha à mão faz o `--conferir` acusar o arquivo como velho.

**Prompts.** `sh spec/_fontes/frentes.sh prompts <plano>` gera o prompt de cada frente e o README a partir
do grafo e da seção `## Orientação por frente` do plano. O modelo não redige o prompt, então ele não diverge
do plano, e o prompt não traz status nem nome de dev. `prompts --conferir <plano>` não grava nada e acusa
prompt faltando, velho ou órfão; `prompt <alvo>` imprime o prompt salvo. Se o plano perde frentes, o
`prompts` apaga os prompts que sobraram e, com um dev só, também o README que gerou. Só sai o que o git (o do
projeto ou o do ambiente) já guarda como está e não é link; o resto fica, e a tela diz por quê. O `prompts`
também não grava por cima do que a pessoa escreveu: só troca o texto que ele mesmo gravou e ninguém editou
(o resumo de cada um fica em `prumo-textos`, no git-dir do projeto) ou o que o git já guarda, e o `README.md`
sem a linha do gerador é da pessoa e nunca é trocado. Havendo um que não pode trocar, não grava nenhum e diz
qual, por quê e o que fazer. Antes do push que encerra a frente 0,
um leitor em contexto novo confere os prompts, sem hash e sem linha no plano: a leitura não barra ninguém. O
`assumir` não confere o prompt salvo; gera o prompt na hora, do plano em `origin/<integração>`, e entrega o gerado,
então uma emenda no plano, ou o molde trocado pela atualização do kit, não trava nenhuma frente. Um plano antigo
com a linha `Prompts conferidos:` segue válido, e a linha não pesa.

**Assumir a frente.** O dev diz a frente, e a sessão dele roda `sh spec/_fontes/frentes.sh assumir <frente>`.
O comando confere o dono em `origin/<integração>`, não na cópia local; grava `dev_<n>: <nome>`, gera o README
de novo, commita com os hooks do checkout, envia sem `--force`, troca para `frente/<frente>` e grava o registro
da frente, fora da árvore e fora do git. Quem já é o dono só confere e recebe o prompt de novo. O commit leva
só o plano e o README, não os prompts regerados, para os dois devs não disputarem os mesmos arquivos. Ele recusa,
sem gravar nada, quando:

- o nome é vazio ou genérico (`root`, `ubuntu`): pede `--nome`;
- a frente já tem outro dono (`frente <frente> está com <nome>. A frente é inteira de uma pessoa só: se ela passou para você, repita com --de "<nome>".`): a troca, com `--de`, só depois de a pessoa confirmar;
- a pasta está em outra frente, que ainda tem tarefa aberta: termine essa primeiro. Para tocar as duas ao mesmo tempo, use outra pasta (`git worktree add`) ou, com o plano no ambiente à parte, outra cópia do projeto;
- a árvore está suja;
- o plano não está no git, não está em execução, ou a frente 0 ainda tem tarefa aberta;
- falta no plano a orientação de uma das frentes, e o prompt não pode ser gerado;
- a integração é `main` ou `master`: o nome entra por PR.

Na troca de dono, antes do texto de partida, a tela diz de quem a frente veio, que ali só está o que essa pessoa
enviou e como ver o que ficou no branch dela. O passo a passo está em
[Quando alguém sai no meio do plano](#quando-alguém-sai-no-meio-do-plano).

Cada frente tem o seu worktree (com o plano no ambiente à parte, a sua cópia do projeto). Quem grava a frente da
sessão é a própria sessão do dev: no Claude Code, a trava (`trava-frente`) lê o terminal e barra
`frentes.sh frente <plano>` e `assumir` vindos de subagente, também pelo `./prumo frentes`. No OpenCode ela só olha
a escrita de arquivo: não barra o `assumir` de um subagente por nenhum dos dois caminhos. `sh spec/_fontes/frentes.sh frente`, sem argumento, mostra a frente que vale. Numa frente ocupada,
`frentes.sh frente <plano> <n>` recusa, diz com quem ela está e qual `assumir` rodar.

**Com o plano no ambiente à parte.** Dois devs dividem um plano também quando os planos moram no [repositório à
parte](#o-repositório-à-parte-o-comando-prumo-ambiente), com um servidor ligado. O que muda:

- a aprovação termina com `prumo ambiente salvar` e `prumo ambiente enviar`: é assim que o plano chega ao outro dev;
- o `assumir` recebe o ambiente, confere o dono nele e prepara o plano, o README e os prompts numa cópia temporária;
  a sua pasta só muda depois de o servidor aceitar o envio. Se o servidor andou, recebe de novo, até três vezes.
  Plano com mudança por salvar no ambiente é recusado, como a árvore suja: salve antes. Com mudança salva e não
  enviada, também: envie antes, para a frente nascer do plano inteiro. As recusas do plano fora do git e da
  integração `main` ou `master` não valem;
- para tocar duas frentes ao mesmo tempo, faça uma segunda cópia do projeto (`git clone` e, nela,
  `npx @bsdesenv/prumo`, "Usar o ambiente da equipe"): o worktree não traz o ambiente. Não copie a pasta pronta: as duas
  dividiriam o mesmo repositório do ambiente, e uma desfaria o que a outra salvou;
- ele avisa, sem recusar, quando a fundação (a parte comum) consta concluída e não acha em `origin/<integração>` o
  commit de uma tarefa dela;
- o `comunicar` envia o recado na hora, e só ele, tenha você o que tiver por salvar. Sem resposta do servidor, com o
  plano ainda fora dele, ou com recado ou anotação na seção `## Comunicados` daqui que ainda não foi, ele fica gravado no
  plano daqui e vai no envio do fim da etapa, depois do `git push` do código (`prumo ambiente salvar` e `prumo ambiente enviar`). O
  envio recusado (um segredo no texto, o servidor não confirmado) também o deixa aqui, com o motivo;
- os recados, o dono de cada frente e o `pode sair` saem do que o servidor do ambiente tem, e não do arquivo da
  pasta: `comunicados`, `faixa` e `pode-sair` perguntam a ele antes de responder, mesmo com mudança por salvar aqui.
  Sem o servidor, o `comunicados` diz que não conferiu, a `faixa` avisa e deixa enviar, e o `pode-sair` recusa. Ele recusa também
  quando há plano mudado aqui que ainda não foi enviado: a versão sai pelo que os dois veem. A `faixa` recusa quando o
  plano que está no servidor falta ou está quebrado, porque aí não há como saber de quem é cada arquivo;
- a emenda do plano e o fechamento dele (`status: concluído`) também vão na hora: `prumo ambiente receber` antes, e
  `salvar` e `enviar` depois;
- o commit leva só código, com a mensagem neutra e a tarefa em `PRUMO_TAREFA`. A marca `[concluida]` e a linha da
  `## Execução` vão no plano depois do envio do código, e então `salvar` e `enviar`. Todo recado vai antes da marca
  e, retomando, a tarefa do `.git/prumo/mapa` com sha no HEAD está feita e não se refaz. Com `main` ou `master`, o
  branch enviado não leva o nome do plano nem o da frente;
- sem o rodapé `Frente:`, o README da pasta não traz a seção dos commits de uma frente.

Nos dois casos, com dois devs ou mais, o achado menor da revisão vai à `### Frente <n>` da `## Execução`, e não ao
`spec/estado.md`: num arquivo só para os dois, as linhas dão conflito. À parte, a linha entra no fim da etapa, com a
marca `[concluida]`.

**Commit que recusa arquivo de outra frente.** O `pre-commit` chama a peça `frente-commit` antes do filtro de
arquivos, e ela roda `sh spec/_fontes/frentes.sh indice`. Ele confere os planos que o commit muda (veja
[O plano com erro não sai do computador](#o-plano-com-erro-não-sai-do-computador)) e os arquivos. O commit cujo
índice tem arquivo dono de outra frente aberta sai com erro e uma linha por arquivo, com o plano, a tarefa e a
frente donos. Sem frente gravada e com duas ou mais frentes abertas, o arquivo que tem dono é recusado e a
mensagem manda gravar a frente. O arquivo escrito por duas frentes do mesmo plano é recusado para as duas, até o
plano ser acertado. Quem perdeu a frente para outra pessoa tem os arquivos dela recusados, com o nome de quem
está com ela, também quando é a única aberta. A garantia é o commit, e vale para toda escrita, venha de que
ferramenta vier. Nos runtimes, a `trava-frente` barra antes ainda as ferramentas de arquivo (`Edit`, `Write`,
`MultiEdit`, `NotebookEdit`), com as mesmas frases. Arquivo compartilhado e arquivo sem dono passam. Durante
merge, rebase ou cherry-pick não há conferência, porque o índice já traz o que a outra frente commitou; o
`merge --squash` é conferido como commit, e a recusa manda integrar com `git merge`.

**Erro no plano não solta arquivo.** O plano com dois devs ou mais que é o único em execução na pasta continua
dono dos arquivos mesmo reprovado. Na lista dos donos (`verificar-plano.sh --donos`), as linhas dele têm uma
quinta coluna, `erro`, porque ali pode faltar um dono. Saem da lista, com a causa no stderr, o plano reprovado de
um dev só, o reprovado que não é o único em execução e o que tem ciclo entre as tarefas. O plano que reprova só
pelo uso entre frentes segue na lista: essa regra lê o código, que muda enquanto a frente trabalha.

**Faixa não enviada.** Antes de cada push, `sh spec/_fontes/frentes.sh faixa` confere duas coisas. A primeira são
os planos: o envio não pode levar plano em execução com erro novo. A segunda são os commits que ainda não subiram
(`HEAD --not origin/<integração>`) contra o dono das outras frentes: ela sai 1 com uma linha por arquivo. Numa
frente numerada, ela busca a integração antes, e por isso diz com quem a frente está mesmo sem um `git fetch` seu.
O kit não instala `pre-push`: a faixa é conferida na condução e no `pode-sair`, não por um hook de push.

**Comunicados por comando.** `sh spec/_fontes/frentes.sh dono <arquivo>` diz quem é o dono de um arquivo.
`sh spec/_fontes/frentes.sh comunicar <frente|todas> "<texto>"` grava a entrada com o id e a hora, e o modelo
não digita o id. Cada texto começa por `@<sha curto>`, o commit da base (`git merge-base HEAD origin/<integração>`,
depois de `git fetch`), e todo `arquivo:linha` do texto vale nesse commit (`git show <sha>:<arquivo>`). Sem a
ref da integração, `comunicar` sai 1 e não grava nada, com a mensagem `escreva integracao: no convencoes.md`.
Caso que outra frente já comunicou: `comunicar --mesmo <id> "<texto>"`. Quem recebe fecha o próprio caso com
`comunicar --fechado <id> "<commit ou motivo>"`. `sh spec/_fontes/frentes.sh comunicados` mostra as linhas que a
frente ainda não viu: dos casos abertos, os recados para ela ou para `todas` e os `mesmo caso:`, também os
somados a um recado que ela escreveu; do caso fechado, só o `fechado:`, uma vez, a quem já viu o recado (quem
nunca o viu não vê nada). O que conta é a linha, não a hora dela: o recado escrito antes da última leitura e
recebido depois aparece. Um `mesmo caso:` ou um `fechado:` novo sai com o recado acima, como contexto. O registro da
frente (`.git/prumo-frente`) guarda no `vistos:` uma soma (`cksum`) de cada linha mostrada ou gravada por ela;
gravar outra frente no mesmo checkout começa sem nada visto. Ao barrar um arquivo, a `trava-frente` cita o caso aberto que já fala
dele, para a frente somar a ele em vez de abrir outro.

**CI.** `sh spec/_fontes/frentes.sh ci` diz o resultado do CI do último commit enviado pela frente: `verde`,
`vermelho`, `pendente`, `sem CI`, `sem run`, `sem gh (pulado)` ou `sem conferência (<erro>)`. Verde e `sem CI`
passam. `sem gh`, `sem run` e `sem conferência` não passam no `pode-sair`, porque sem leitura não há verde.
Vermelho no começo de uma etapa vira primeiro uma correção. No fechamento da fase, `ci --fechar` espera o CI
por até 2 horas: no Claude Code, com `--longo`, numa chamada só em segundo plano; no OpenCode, em chamadas de 9 minutos somadas até 2 horas. Vermelho ou pendente no teto bloqueia a fase.

**Fechar a versão.** `sh spec/_fontes/frentes.sh pode-sair` lista, por plano aberto com commit desde a última
tag, a linha `pode sair: sim|não — motivo` (com ou sem o `> ` do cabeçalho). Sai 1 se um plano diz não, se a linha falta, se o CI não está verde,
se a faixa traz arquivo de outra frente, se o `CHANGELOG.md` tem título de versão acima da maior tag, sem tag, ou se um plano com
dois devs ou mais, com a frente 0 concluída, tem prompt faltando, velho ou órfão. O plano só proposto, sem tarefa começada, não conta: ele não tem código nenhum, e o `pode sair: não` dele não segura a versão. Tag e publicação seguem do dono, salvo no plano com `entrega: producao`.

**A ordem entre planos.** O campo `depois: <plano>` no bloco `plano` diz que o plano só começa depois do
citado concluir. O plano em execução (`aprovado`) com ele espera: passa enquanto o citado estiver aberto e
nenhuma tarefa dele começou, e o validador o recusa só depois que uma começa (`em-andamento` ou `concluida`).
O plano ainda proposto passa sempre por essa regra. Um plano só proposto que colide com um em execução é o que
reprova; o plano em execução não reprova por causa de proposta nova.

**Até onde o sim vale.** A linha `entrega: producao` no bloco `plano` diz que o sim da aprovação vale até a
branch de deploy. Ela é opcional, e só vale com `devs: 1`: com dois devs ou mais, com outro valor ou repetida,
o validador recusa o plano. Sem a linha, a entrega para na branch de integração, como sempre. Com ela, quando
todas as tarefas do plano estão concluídas, o CI está verde e o `pode-sair` passa, a sessão principal segue o
"Commit e release" do `spec/convencoes.md` do projeto, sem perguntar de novo.

**O que a linha não autoriza.**

- Plano de várias fases não vai pela metade, e subagente não leva à produção.
- Tela que mudou e a pessoa ainda não viu: a sessão mostra e espera.
- A permissão vence a linha. Com recusa do `pode-sair`, envio negado, senha ou código da pessoa, ou passo que o
  "Commit e release" não diz, a sessão para e dá o comando pronto, sem tentar outro caminho.
- Só o sim da pessoa põe ou muda a linha.

**O plano só fecha com tudo conferido.** O que a entrega ainda não provou vai na seção `NÃO CONFERIDO` do
arquivo vivo, numa tabela `Item | Destino | Prova que fecha`: cada item diz quem o fecha e a prova que conta.
O item conferido sai da tabela para a linha `Conferido`, com a prova. Com todas as tarefas concluídas, o
validador recusa o plano que ainda tem item aberto nela, dizendo o item e o destino: o plano só fecha com a
tabela vazia.

**Um plano ativo por vez.** Numa pasta de planos, só um plano está ativo, e ativo é `status: aprovado` ou
`em-implementacao`, porque os dois estão em execução. Ao validar um plano ativo, o `verificar-plano.sh` lê o cabeçalho dos
outros `.md` da pasta e, se algum também estiver ativo, em qualquer combinação dos dois status, sai 1 e nomeia o outro:
feche (`concluido`) ou arquive (`arquivado`) o atual antes de aprovar o seguinte. Os planos `concluido`, `arquivado`,
`pendente` e `proposto` não contam.

**O rodapé do commit.** O `commit-msg`, pela peça `frente-trailer`, grava `Plano: <plano>` e, com dois devs
ou mais, `Frente: <frente>`, a partir do `T-NNN` do assunto. O agente não digita esses trailers. Com a frente
gravada e um `T-NNN` de outra frente, o commit sai com `T-NNN é da frente X; esta pasta está na frente Y`. Com
um dev só, o commit ganha só o `Plano:`. Para ver os commits de uma frente, use `git log --grep '^Frente: <id>$'`.
Commits feitos antes de o rodapé chegar ao remoto ficam sem `Frente:`, e nenhum commit antigo se reescreve.
Com a mensagem neutra o rodapé não é gravado.

### O plano com erro não sai do computador

Você aprova um plano que tem erro, commita ou roda a `faixa`, e a tela recusa assim:

```text
o plano docs/plans/meu-plano.md traz erro novo, e plano em execução não sai assim:
FALHA  meu-plano.md: <o erro>
Conserte o plano, ou volte o status dele para proposto, e repita.
```

Leia as linhas `FALHA` e escolha: conserte o plano, ou volte o `status:` dele para `proposto` e conserte com calma.
As duas saídas valem para o plano que está entrando em execução: o que você acabou de aprovar, o arquivo novo, o
renomeado e o que veio de outro lugar. O plano que já estava em execução só tem a primeira, e a última linha dele é
`Conserte o plano e repita.`

Para ver o erro inteiro, rode `sh spec/_fontes/verificar-plano.sh docs/plans/meu-plano.md`. Com o plano no ambiente à
parte, a recusa aparece no envio, com `recusado:` na frente, e a ordem é acertar o plano, salvar e enviar:

```sh
./prumo ambiente salvar
./prumo ambiente enviar
```

A conferência é feita no commit, na `faixa` (antes de enviar o código) e no `ambiente enviar`. O `ambiente salvar`
não recusa: ele fica só no seu computador, e recusar ali faria perder trabalho.

**Que plano é conferido.** Só o que tem a lista de tarefas (o bloco `plano`), ou que tinha e perdeu: quem perde o
bloco é recusado. O plano com data que nunca teve o bloco conta o porquê, e as tarefas dele moram na feature
(`spec/features/`) ou nem foram precisas. Esse você aprova e commita como sempre. É a mesma regra da
`trava-aprovacao`, que confere a aprovação feita pelo assistente.

Só o erro novo barra. O que o plano em execução já tinha passa, e o conserto de uma parte também. Vale também com
um dev só. São erros novos, por exemplo:

- aprovar um plano que reprova;
- deixar dois planos em execução na mesma pasta;
- anotar à mão, como item (`- ...`), em `## Comunicados`: recado se grava com `comunicar`;
- passar de dois devs para um sem tirar o `frente:` das tarefas.

**O status.** Plano em execução não perde o status. Se o cabeçalho deixa de dizer uma palavra que o prumo conhece,
a tela responde `o plano <caminho> estava em execução, e o cabeçalho não diz mais um status que o prumo conhece`.
Apagar o plano passa. As palavras são:

| Situação | Palavras no `status:` |
|---|---|
| proposto | `proposto`, `pronta` |
| em execução | `aprovado`, `em-implementacao` |
| fechado | `concluído`, `implementado` |
| fora da conta | `arquivado`, `absorvido`, `substituído`, `pendente`, `rascunho` |

Palavra escrita errada (`aprovadp`, `em execução`) vale como sem status. O plano antigo que ficou `aprovado` com
tarefa aberta, com o bloco de tarefas vazio ou sem o bloco conta como em execução para os outros da mesma pasta, que
só aceita um por vez: conclua ou arquive.

**Quanto demora.** O commit que não toca plano leva o mesmo tempo de antes. O que toca leva cerca de 0,1 s a mais com
1 plano na pasta, e 1,2 s a mais com 80.

**Para quem quer rodar à mão.** `sh spec/_fontes/frentes.sh planos <antes> <depois>` compara dois commits ou duas
árvores do git do projeto; com `--ambiente`, do repositório do ambiente. Sai 0 quando passa, 1 com a recusa e 2 no
uso errado. Por exemplo, `sh spec/_fontes/frentes.sh planos HEAD~1 HEAD`. Por dentro, ele pergunta a situação de
cada plano (`verificar-plano.sh --situacao <plano>`) e confere uma cópia dele numa pasta temporária, com
`PRUMO_RAIZ` apontando para o projeto. Quando o validador não responde, a tela diz
`planos: não consegui conferir o plano`, e nada sai. Quando é o próprio comando que não responde, o commit e a
`faixa` recusam, e o `ambiente enviar`, que espera até 60 segundos, avisa e envia:
`os planos não foram conferidos: o portão do projeto não respondeu. O envio segue.`

**Limites.**

- No commit, a conferência só existe com os ganchos do git do kit ligados. Sem eles, sobram a `faixa` e o
  `ambiente enviar`.
- O commit de merge, de rebase ou de cherry-pick não é conferido, e nenhum gancho chama a `faixa`: quem a roda é o
  assistente, pelo texto da frente. Um merge seguido de `git push` à mão passa, e um `git push` à mão no
  repositório do ambiente também.
- O primeiro commit e o primeiro envio não têm com que comparar, e não são conferidos.
- Com dois planos em execução só neste computador, passar o ambiente para dentro do projeto faz o primeiro commit
  ser recusado até você concluir, arquivar ou voltar para `proposto` um dos dois.
- Quem edita o plano pode mudar o dono de um arquivo num plano que continua válido, e pode apagar ou renomear o
  plano. Tudo aparece no diff.
- Renomear um plano em execução que já tinha erro pede o conserto, ou a volta para `proposto`: com o nome novo, ele
  conta como plano que está entrando, e o erro antigo vale como novo.
- Às vezes um erro antigo só aparece depois que você conserta outro, e conta como novo. É o caso de duas tarefas que
  escrevem os mesmos dois arquivos: o validador mostra um arquivo por vez. Conserte os dois juntos.
- Plano com quebra de linha no nome do arquivo barra todo commit que toca plano. Troque o nome do arquivo.
- O plano com ciclo entre as tarefas, com `devs:` que não se lê ou que perdeu o bloco deixa de ter donos no
  computador de quem o quebrou, até o conserto. A linha `escreve:` que não se lê deixa só aquele arquivo sem dono. A conferência
  não deixa nenhum desses erros chegar aos outros.
- Com dois planos em execução na mesma pasta, o plano com erro não segura os arquivos, e trocar o status de um
  deles conta como erro novo.
- Uma marca de bloco (três crases) perdida logo depois das tarefas concluídas faz o plano parecer fechado, e ele
  passa. Aparece na hora: as sessões daquele plano leem `sem frente gravada`.

### Quando alguém sai no meio do plano

Ana está na frente 1, Beto está na frente 2, e Ana sai com a dela pela metade. A frente é inteira de uma pessoa:
não se pausa nem se reparte. Beto termina a 2 e só depois assume a 1, toda. Quem combina a troca são as pessoas.

Rode os comandos no terminal, na raiz do projeto, um por vez. Se um recusar, pare e resolva antes do seguinte.
Sem o `./prumo` na raiz ([seção 5.3](#53-o-comando)), troque `./prumo frentes` por `sh spec/_fontes/frentes.sh` e
`./prumo ambiente` por `npx @bsdesenv/prumo ambiente`.
Antes, troque:

- `meu-plano`: o nome do arquivo do plano, sem `.md`;
- `1`: o número da frente de quem saiu;
- `Ana` e `Beto`: o nome como está no plano (`dev_1:`, `dev_2:`);
- `desenv`: o branch de integração do projeto, se for outro.

Se o projeto só recebe código por PR, abra o PR no lugar do `git push origin HEAD:desenv` e espere o merge.

**Quem sai (Ana)**, na pasta da frente dela. Olhe o `git status` e rode os testes como em todo envio.

Com o plano no projeto:

```sh
git fetch origin
git rebase --autostash origin/desenv
./prumo frentes faixa
git push origin HEAD:desenv
git add -A
git commit -m "chore: trabalho pela metade"
git push origin HEAD:refs/heads/frente/meu-plano.1
```

Com o plano no ambiente à parte:

```sh
git fetch origin
git rebase --autostash origin/desenv
./prumo frentes faixa
git push origin HEAD:desenv
./prumo ambiente salvar
./prumo ambiente receber
./prumo ambiente enviar
git add -A
git commit -m "chore: trabalho pela metade"
git push origin HEAD:refs/heads/frente/meu-plano.1
```

Os três últimos comandos guardam no servidor o que ficou pelo meio, no branch da frente. Sem nada pela metade, não
precisa deles. Se o commit for recusado por falta da spec, a tela diz como dispensar. Se o último `git push` for
recusado porque o branch já está no servidor (a frente já passou por outra pessoa), troque o fim por outro nome,
como `frente/meu-plano.1-ana`, e avise quem fica. Quem fica só recebe o que foi enviado.

**Quem fica (Beto)** termina a sua frente. Só depois de terminar a sua, envia o que falta e assume a outra.

Com o plano no projeto:

```sh
git fetch origin
git rebase --autostash origin/desenv
./prumo frentes faixa
git push origin HEAD:desenv
./prumo frentes assumir meu-plano.1 --de "Ana"
```

Com o plano no ambiente à parte:

```sh
git fetch origin
git rebase --autostash origin/desenv
./prumo frentes faixa
git push origin HEAD:desenv
```

Enviado o código, marque `[concluida]` na sua última tarefa: a marca diz aos outros que o código já está lá. Depois da
marca:

```sh
./prumo ambiente salvar
./prumo ambiente receber
./prumo ambiente enviar
./prumo frentes assumir meu-plano.1 --de "Ana"
```

O `assumir` roda na mesma pasta, troca para o branch `frente/meu-plano.1`, avisa que ali só está o que Ana enviou e
mostra o texto de partida da frente, que você entrega ao assistente. Para ver e trazer o que ficou pelo meio:

```sh
git fetch origin frente/meu-plano.1
git log --oneline origin/desenv..FETCH_HEAD
git cherry-pick origin/desenv..FETCH_HEAD
```

Se quem saiu avisou outro nome de branch, use esse nome no primeiro comando. Se ele disser que o branch não existe,
ou o `git log` não mostrar nada, pare: não há o que trazer.

**Quem volta (Ana)** pergunta com quem a frente está.

Com o plano no projeto:

```sh
git fetch origin
./prumo frentes frente
```

Com o plano no ambiente à parte:

```sh
git fetch origin
./prumo ambiente receber
./prumo frentes frente
```

Se a frente passou para Beto, a tela diz:

```text
sem frente gravada
perdida: meu-plano.1
com: Beto
```

Nessa pasta, os arquivos da frente ficam recusados na edição, no commit e na `faixa`, mesmo sendo a única aberta:
`<arquivo> é da frente meu-plano.1 (plano meu-plano, T-001), que agora está com Beto. Não edite: confirme com quem
conduz esta sessão.` Arquivo sem dono passa. `frentes.sh comunicados` e `frentes.sh comunicar` dizem
`sem frente gravada: a frente meu-plano.1 está com Beto`. A tela só sabe do que já foi buscado, por isso os
comandos acima começam buscando.

Se vocês combinarem que a frente volta para Ana, Beto envia o que tem, como em "Quem sai", e Ana retoma:

```sh
./prumo frentes assumir meu-plano.1 --de "Beto"
git rebase origin/desenv
```

O que Beto deixou pelo meio, Ana traz como em "Quem fica". Se o `assumir` disser que a árvore tem mudança, guarde-a
com `git stash` e traga depois com `git stash pop`.

Se o nome depois de `com:` é o seu, só escrito de outro jeito, não houve troca. Grave a frente com o nome do plano,
trocando `Ana` pelo que aparece depois de `com:`:

```sh
./prumo frentes frente meu-plano 1 --nome "Ana"
```

**A fundação (a frente 0)** não tem dono fixo: se quem cuidava dela saiu, qualquer pessoa continua. Quem sai dela
usa `.0` no lugar de `.1`, nos comandos de "Quem sai".

Com o plano no projeto:

```sh
git fetch origin
git switch -c frente/meu-plano.0 --no-track origin/desenv
./prumo frentes frente meu-plano 0
```

Com o plano no ambiente à parte:

```sh
git fetch origin
./prumo ambiente receber
git switch -c frente/meu-plano.0 --no-track origin/desenv
./prumo frentes frente meu-plano 0
```

Se ficou algo pela metade no branch dela:

```sh
git fetch origin frente/meu-plano.0
git log --oneline origin/desenv..FETCH_HEAD
git cherry-pick origin/desenv..FETCH_HEAD
```

### A profundidade é escolhida, não fixa

Este é o primeiro desvio do padrão de mercado. Em vez de rodar as quatro fases sempre, a tarefa é
classificada antes de começar, pela tabela de `spec/roteamento.md`:

| Sinal | Fases |
|---|---|
| 1 arquivo, menos de 30 linhas, já existe algo parecido | SPECIFY + IMPLEMENT |
| 1 a 3 arquivos, padrão conhecido, contrato inalterado | SPECIFY + TASKS + IMPLEMENT |
| Mais de 3 arquivos, ou toca uma regra inviolável, ou muda contrato, ou é debug sem pista | As quatro |
| Muda a direção do produto | As quatro, mais atualizar a `spec/` com sua aprovação |

O critério não é o tamanho aparente, é **quanto ainda precisa ser decidido durante a execução**.

E a mesma classificação decide **quanto da `spec/` vai ser lido**. Abrir a pasta inteira para mover
um botão já gastou mais que a própria correção.

### O que o SPECIFY sempre produz

Mesmo numa tarefa trivial, são três linhas. E duas coisas são obrigatórias de declarar:

- **Suposição (`ASM-xxx`)** — quando o agente preencheu uma lacuna com um palpite razoável. Ele
  não pode fingir que era certeza.
- **Pergunta em aberto (`Q-xxx`)** — quando falta informação que só você tem. Aí ele **pergunta**,
  em vez de adivinhar.

### Onde o trabalho é gravado

São dois destinos, e eles têm papéis diferentes:

| Arquivo | Quando | Natureza |
|---|---|---|
| `docs/plans/<DDMMAA>-<nome>.md` | **Sempre**, antes de perguntar se pode executar. Vale também para parecer, análise e diagnóstico | Histórico. Não se reescreve |
| `spec/features/<nome>.md` | Só em tarefa de 3 ou 4 fases | Estado vivo. Se atualiza até virar `implementada` |

Os dois se apontam: o plano cita a feature, a feature cita o plano.

### Um exemplo pequeno

> **Pedido:** "o botão Cancelar do diálogo de edição está com o texto errado, deveria ser Voltar"

Classificação: 1 arquivo, menos de 30 linhas → SPECIFY + IMPLEMENT, executado pelo subagente
barato. O SPECIFY são três linhas ("troca o rótulo do botão; não mexe no comportamento; prova:
abrir a tela e ver Voltar"). Leitura: só a seção de frontend de `convencoes.md`. Um commit.

### Um exemplo grande

> **Pedido:** "preciso de um relatório novo, com filtro por período e exportação"

Classificação: mais de 3 arquivos e contrato novo → as quatro fases. Nasce a ficha em
`spec/features/`, com histórias e critérios de aceite; o PLAN diz o que reusar; o TASKS quebra em
commits; o IMPLEMENT roda cada um, com revisão antes de fechar. E, ao terminar, a `spec/` precisa
absorver o que passou a existir — o módulo novo entra no `produto.md`.

---

## 8B. O painel: o que está acontecendo no projeto

O painel responde, num lugar só: o que está pronto, o que anda, o que falta e quem espera por quem.
Ele lê os planos, a spec e o git, mostra no terminal e grava um README só seu, dentro da pasta do git.
É opcional: nada dele liga antes de você rodar o comando.

```bash
./prumo painel
```

Sem o `./prumo`, o comando é `npx @bsdesenv/prumo@1.14.0 painel`. Rode numa pasta do projeto. Sem dizer a tela, sai a tela `agora`. Num projeto em que a Ana e o Beto
dividem um plano, ela começa assim no computador da Ana:

```
loja-ana · Agora

Nenhuma tarefa em andamento. A próxima é a T-002, “Parte 2”. 1 coisa espera por
Ana.
O que está em andamento no computador de Beto não se vê daqui; o último envio é
de 29 dez, 21:22.
```

### O que cada tela responde

O menu do README é o mesmo no topo de cada tela, e cada tela abre com a resposta em uma frase.

| Tela | Nome no comando | A pergunta que ela responde |
|---|---|---|
| Agora | `agora` | O que está acontecendo, e quem espera por quem? |
| Planos | `planos` | O que está pronto em cada plano, o que está aberto e o que já fechou? |
| Um plano | `plano` | Em que fase está, o que falta, o que depende do quê e que prova cada tarefa tem? Escolha com `--plano ID`; sem ele, sai o plano mais adiantado |
| Frentes | `frentes` | O que é de cada pessoa, e o que ela está fazendo? |
| Mensagens | `mensagens` | Que recados as frentes trocaram, e o que está sem resposta? |
| Linha do tempo | `tempo` | O que aconteceu, por dia: tarefas, recados, entregas e commits? |
| Produto | `produto` | Para onde o projeto vai, o que está em aberto, as regras e as funcionalidades |
| Ambiente | `ambiente` | O que o assistente tem ligado neste projeto, e há algo a acertar? Onde cada parte mora, modelos, agentes, travas, avisos, permissões, servidores MCP, skills, extras, ganchos do git e o último consumo medido. Só nomes e contagens, nunca o valor de uma chave ou de uma variável |
| Consumo | `consumo` | Quanto se gastou nos últimos 7 dias, por dia e nível de modelo? |

A tela `consumo` só existe no terminal. Ela lê as conversas guardadas na sua máquina, leva alguns
segundos e guarda só número, dia e nível. O resultado aparece depois na tela Ambiente, com o dia da
medida. Com o extra de custo desligado, ela diz como ligar.

### As opções do comando

| Opção | O que faz |
|---|---|
| `--plano ID` | Diz qual plano a tela `plano` mostra |
| `--sem-rede` | Não busca no servidor antes de ler |
| `--json` | Imprime os dados em JSON. Não grava o README nem liga o painel |
| `--remover` | Tira o painel deste computador. Vai sozinho, sem tela e sem outra opção |
| `--help` (ou `-h`) | Mostra a ajuda |

É uma tela por vez.

### Onde se lê

**No terminal.** A tela que você pediu. Antes de ler, o comando busca no servidor o que os outros
enviaram, sem mexer na sua pasta. Sem rede, mostra o que tem e diz a hora da última busca.

**No computador.** As mesmas telas, menos a de consumo, em `.git/prumo/painel/README.md`, com desenhos.
O explorador de arquivos do VS Code costuma esconder a pasta `.git`. Por isso o comando mostra o caminho
e o que fazer:

1. Cole no terminal do VS Code a linha que começa com `code`.
2. Aperte `Ctrl+Shift+V` (no Mac, `Cmd+Shift+V`) para ver a prévia.

O arquivo é regravado sozinho. Se a prévia aberta não mostrar a mudança, feche e abra de novo.

### O que o painel grava

Tudo fica dentro da pasta do git:

| Onde | O que é |
|---|---|
| `.git/prumo/painel/README.md`, `telas/` e `img/` | O README, as telas e os desenhos |
| `.git/prumo/painel/codigo/` | A cópia do painel que os avisos rodam. Com ela ali, o painel está ligado |
| `.git/prumo/painel/lidos.json` | O que já se leu dos planos, para a próxima vez ser mais rápida |
| `.git/prumo/painel/consumo.json` | A última medida de consumo |
| `.git/prumo/painel/erro.txt` | A falha da última atualização, se houve: o tipo do erro e o lugar no código |
| `.git/prumo/painel/trava` e `pedido` | Deixam um desenho por vez |
| `.git/prumo/fatos` | O registro de quando cada tarefa andou: plano, tarefa, estado, agente e hora. Nenhum texto de conversa. Fica depois do `--remover` |

Numa outra pasta de trabalho do mesmo projeto (worktree), o README dela fica na pasta do git dela. O
comando mostra o caminho certo.

### O que redesenha o README

Depois da primeira vez, o README se redesenha:

- no commit, na troca de branch, no merge, no pull e no commit reescrito (`amend` e `rebase`), pelos
  ganchos do git. Eles só rodam com a trava do commit do prumo ligada;
- quando o assistente passa uma tarefa a um ajudante e quando termina de responder, no Claude Code e no
  OpenCode ([o `aviso-painel`](#o-que-roda-em-cada-momento)). A tarefa entregue aparece como andando;
- quando você roda o comando.

Ele faz isso ao lado, sem segurar o commit nem a resposta, e sem ir à rede. Numa outra pasta de trabalho,
redesenha a dela e a principal, cada uma só se já tem README. Quando o projeto passa a uma versão do prumo
mais nova que a da cópia, ele para e põe no topo do README o comando que o traz de volta. O
`atualizar --aplicar` troca a cópia ([seção 16](#o-mecanismo-manifesto-histórico-e-versão)).

### Como desligar o painel

```bash
./prumo painel --remover
```

Saem o README, as telas e a cópia do código, de todas as pastas de trabalho. Fica só o registro
`.git/prumo/fatos`, que você pode apagar. Com o painel desligado, os avisos não fazem nada. O
`prumo remover` também o tira ([seção 16B.10](#16b10-o-remover)).

### O que o painel não faz

- Não vai à rede sozinho: só o comando busca no servidor, e `--sem-rede` pula a busca.
- Não manda nada para fora do seu computador.
- Não entra no commit: mora dentro da pasta do git.
- Não muda plano, spec, código nem outro arquivo do projeto.

### O painel em cada situação

| Situação | O que você vê |
|---|---|
| Um dev só | Você e as suas tarefas, sem falar em frente |
| Dois devs ou mais | Um bloco por frente, quantas o plano tiver. O que a outra pessoa já enviou aparece. O que ela está fazendo agora não se vê daqui: a tela diz isso, com a hora do último envio |
| O plano passa de um dev para dois, ou há um plano de cada jeito | Cada plano é lido por si, toda vez. O que já foi registrado continua, porque o registro é por plano e tarefa |
| O ambiente vai com o projeto | A hora, o autor e o commit de cada tarefa saem da história do git |
| O ambiente fica só na máquina, que é o Recomendado do instalador | Saem dos commits ligados à tarefa e do registro desta máquina |
| O ambiente num repositório à parte | Saem da história dele, e o servidor é o remoto dele, que se chama `ambiente` |
| Uma parte em cada lugar | Cada tela segue o lugar do que ela mostra |
| Outra pasta de trabalho do mesmo projeto (worktree) | Se os planos não vieram com ela, o painel lê os da pasta principal e diz isso |
| Sem servidor, ou sem rede | Mostra o que há na máquina. Sem servidor, diz isso; sem rede, diz a hora da última busca |
| Sem git, sem o prumo, ou ainda sem plano | Diz o que falta e o primeiro passo. Sem git ou sem o prumo, só mostra no terminal: não grava o README |
| Sem a spec, ou sem um dos arquivos dela | A tela Produto diz o que ainda não há e como ter. “Não deu para ler” fica para o que existe e não abre: sem permissão, link quebrado, arquivo que não é texto |
| Plano antigo, fora do formato de hoje | Aparece como texto, com o link para o arquivo. Nunca some |
| Claude Code, OpenCode, ou os dois | A tela Ambiente mostra o que cada um tem |

### Limites do painel

**Quando ele não se atualiza:**

- Quem trabalha à mão, sem a trava do commit ligada e sem assistente, só vê o README mudar com o comando.
  A tela diz a hora da leitura.
- O OpenCode 2 não carrega os plugins do kit: nele, só os ganchos do git e o comando atualizam o painel.

**O que pode aparecer diferente do que você espera:**

- Se outra trava recusa uma tarefa logo depois de ela ser entregue, o painel a mostra como andando. Depois
  de 2 horas sem notícia, a tela diz “sem notícia desde”.
- No Claude Code, um pedido a um agente com mais de cem mil caracteres pode não anotar a tarefa. O painel
  só se redesenha.
- O plano que só existe em outro branch não aparece. As exceções são o branch em que o trabalho se junta,
  o `main` do servidor, os das frentes (`frente/...`) e o do servidor que o seu branch acompanha.
- Num conflito de junção do plano em que você fica com um lado inteiro, a tarefa vale pelo estado mais
  adiantado.
- Ctrl+C no meio da busca no servidor pode perder a hora da última busca.
- Um projeto baixado com clone parcial mostra só o que já foi baixado.

**O que fica de fora:**

- A conversa feita em outra pasta de trabalho não entra no consumo: ele soma as da pasta principal.
- Do OpenCode, só o `opencode.json` é lido. O `opencode.jsonc` não.

**Segurança:**

- A descrição de um agente ou de uma skill aparece como está escrita. Se houver uma chave ali, ela aparece
  junto.
- Quem altera de propósito a cópia em `.git/prumo/painel/codigo` faz o painel rodar outra coisa. A trava de
  comandos não vigia essa pasta, como já não vigia a `.git/hooks`.
- O painel não grava através de um link dentro da pasta do git. Mas quem já pode escrever no seu `.git` é um
  risco antes dele.

---

## 9. Quem executa cada tarefa (e por que isso é dinheiro)

Modelos de IA têm tamanhos e preços diferentes. Um modelo leve resolve uma edição mecânica tão
bem quanto o pleno; o pleno é para decisão de arquitetura. O kit declara três degraus — leve,
médio e pleno — e cinco papéis de executor, mais o condutor da fase (`etapa`), os dois juízes e a sessão:

| Papel | Claude Code, degrau | OpenCode, degrau | Para quê |
|---|---|---|---|
| Executor de tela | `navegador`, leve | `navegador`, leve | Roteiro de tela fechado: navegar, preencher, conferir texto e estado, console e rede. Devolve PASS ou FAIL |
| Levantamento | `levantamento`, leve | `explore`, médio | Só leitura: onde se usa X, listar, contar, extrair fatos, conferir o inventário. Devolve `arquivo:linha` |
| Executor mecânico | `mecanico`, leve | `mecanico`, leve | Tarefa fechada: rename, correção de lint, CRUD a partir de template |
| Executor pleno | `pleno`, médio | `pleno`, forte | 1 a 3 arquivos, padrão conhecido, pode exercer julgamento local |
| Condutor da fase | `etapa`, principal | `etapa`, principal | Conduz a fase aprovada etapa por etapa, num contexto novo: delega as tarefas, faz a triagem, roda o portão e commita. Tarefa solta não vai a ele: vai ao `mecanico` ou ao `pleno` |
| Revisor | `review` | `review` | Confere o diff antes do commit, em tarefa grande |
| Juiz | `juiz-forte`, forte, ou `juiz-medio`, médio | `juiz-forte`, forte, ou `juiz-medio`, médio | Lê o plano ou o diff e devolve achados com prova e veredito. Não executa e não edita: o painel do `verificar-plano.sh` decide quando roda |
| Sessão | principal, forte | `opencode.json`, médio | Trabalho padrão, decisão e conversa com o usuário |

Três deles pedem ressalva. O `explore` do OpenCode não tem arquivo em `.opencode/agents/`: é
declarado no `opencode.json`. O `review` não vem da pasta `agents/` do kit: o `instalar-review.sh`
o gera nos dois runtimes, a partir de um corpo só. E o `navegador` só entra onde há MCP de
navegador, nos dois runtimes.

**Os juízes.** São dois agentes de leitura, `juiz-forte` e `juiz-medio`, nos dois runtimes, com orçamento de turnos: 12 respostas no painel e 6 no cruzado e no fechamento. Autor no médio ou abaixo chama o `juiz-forte`; autor no forte chama o `juiz-medio`; modelos iguais saem no registro como `modelo: igual ao do autor`. O painel não se escolhe na hora: o `verificar-plano.sh` imprime a linha `painel:` pelo risco do plano, e o projeto aponta os caminhos de risco dele em `spec/trava.txt`. Mecânica e texto não têm juiz. A coerência do plano roda antes da primeira etapa; a trava roda sobre o diff das tarefas de trava, depois da última etapa que as tem. Plano que esperou na fila tem 1 juiz de direção antes da aprovação. O cruzado só entra no achado contestado, o fechamento só com `BLOQUEIA`, e cada rodada grava `## Conferência` no plano, com a linha `Painel:`, uma linha por juiz e as linhas de aceitos, rebatidos e ao dono. O validador também barra `escreve` em arquivo gerado e verificação que lê o próprio plano. O procedimento está em `spec/_fontes/juiz.md`.

Cada subagente tem **contexto próprio, que começa vazio**. É por isso que delegar economiza: não é
só usar um modelo mais barato, é tirar as idas ao servidor de um contexto grande e pôr num contexto
pequeno.

Os subagentes **embutidos** do Claude Code (`Explore`, `Plan`, `general-purpose` e `claude`) herdam
o modelo da sessão, que é o caro. O kit os nega no `settings.json`, para que a tarefa não caia
neles sem erro nenhum, e o `levantamento` (leitura e contagem, em modelo leve) faz o papel deles.

O **esforço de raciocínio** também é preço. A sessão principal roda em `high`, pelo `effortLevel`
do `~/.claude/settings.json`, e sobe para `xhigh` só em plano, arquitetura e debug não óbvio. O
esforço do executor é fixo no `effort:` do frontmatter, para o `xhigh` do plano não vazar para quem
só executa: `mecanico` e `pleno` em `high`, `levantamento` e `navegador` em `medium`. No OpenCode a sessão roda no degrau médio, declarado no `model` do `opencode.json`; o `mecanico` e o
`navegador` são o leve e o `pleno` é o topo, e o `small_model` fica no leve. O bloco `compaction` do
mesmo arquivo (`auto`, `prune`, `reserved`) faz o contexto se compactar sozinho quando enche.

**A armadilha mais cara que este kit já produziu:** a tabela de `roteamento.md` nomear um executor
barato que **não existe como arquivo** em `.claude/agents/`. Nada dá erro. O que acontece é que
toda tarefa trivial roda no modelo principal, com a leitura inteira carregada — por semanas, sem
sintoma nenhum além da fatura. Isso passou despercebido em dois projetos.

Por isso, na conferência final: `ls .claude/agents/ .opencode/agents/`. Todo nome prometido na
tabela precisa estar lá, menos o `explore` do OpenCode, que não tem arquivo e se confere com
`grep explore opencode.json`.

### A pergunta do degrau: o leve primeiro

O plano avalia cada tarefa com uma pergunta: o modelo leve faz isso com tranquilidade, mantendo a
qualidade? Se sim, é ele (o `mecanico`, o `levantamento` ou o `navegador`, nos dois runtimes). Quem tem
de provar é o `pleno`.

O leve não basta só numa lista fechada, escrita no `roteamento.md`, que muda só quando o fechamento
mede uma subida: escolha entre alternativas que o plano não fixou; depuração de causa desconhecida;
portabilidade de shell entre GNU e BSD/macOS; código que ninguém leu; trava. Fora disso, é o leve.

No grafo, o `decidir:` do `pleno` prova a pergunta numa linha, de uma de duas formas: `pergunta: A |
B`, com as alternativas que o plano não fixou, ou um texto que começa por `depuração:`,
`portabilidade:`, `código não lido:` ou `trava:`. Ele não cita decisão do plano (`D` seguido de
número): a decisão tomada vai em `contexto`, e a tarefa que só a aplica é do leve. O `pleno` também é
pequeno: até 5 caminhos no `escreve` e nenhum diretório. Acima disso, a repetição sai numa tarefa do
`mecanico`, que depende da dele e cita o molde por arquivo:linha. A exceção vem com
`justificativa_pleno:`, e o juiz do plano a confere.

O `verificar-plano.sh` confere a forma, não o conteúdo. No plano com `Verificação:` (o formato novo),
ele recusa a tarefa aberta do `pleno` sem a prova, a do `mecanico` com `decidir` cheio e o `pleno`
grande sem justificativa; nos planos antigos, isso sai como aviso, e a tarefa concluída fica de fora. O
`ok` imprime quantas tarefas cada executor tem, abertas e no total, e avisa quando o `pleno` passa da
metade das abertas. O conteúdo fica com o juiz do plano e com a revisão de fechamento, que pergunta
qual alternativa cada tarefa do `pleno` escolheu e acusa a que o leve faria. O `## Execução` do plano
fecha com a linha `Roteamento: leve N, pleno M; subidas: ...; custo por executor: ...`, com o custo do
medidor, que separa o custo por agente nos dois runtimes.

O ciclo do sinal: o executor devolve `MONTAGEM:`, a etapa grava o caso no comunicado com a classe,
`verificar-plano.sh --montagem` conta por plano e por classe, e toda classe do catálogo tem checagem no
validador, teste da suíte ou juiz. O catálogo vai aos projetos (`spec/_fontes/erros-de-montagem.md`), e caso
`nova` volta ao kit pelo bloco `para o kit:`. A `trava-aprovacao` nega `status: aprovado` com FALHA, e o
`ligar-no-kit.py` liga os hooks do kit.

### A escada: quem chama quem

A sessão principal chama qualquer degrau. De dentro de um subagente só se desce: o `pleno` chama o
`mecanico`, para a sobra repetitiva do que ele decidiu, com o arquivo que escreveu como modelo, e o
`levantamento`, para a leitura grande; os outros não chamam ninguém. Subir é de quem chamou o executor
(a etapa, ou a sessão sem etapa), pela regra de 1 strike, e o bloqueio de um subagente volta para ele.
No OpenCode, onde subagente não chama subagente, o `pleno` devolve a repetição em `RESTA`, com o molde
por arquivo:linha e a lista de arquivos, e a etapa a manda ao `mecanico`.

A escada tem trava, e não aviso: `.claude/hooks/trava-pleno.py` dispara em `PreToolUse` do `Agent`
e desvia para o `mecanico` o `pleno` cujo prompt não traz a linha `Decidir:` (a decisão na mesma linha, ou em itens de lista logo abaixo de um `Decidir:` vazio, até a primeira linha vazia), porque, pela pergunta
do degrau, tarefa já desenhada é do `mecanico` em qualquer número de arquivos; o pedido que pedia
mesmo decisão volta dele como BLOQUEIO barato. Dentro de subagente, barra a chamada que não desce.
Avisar não serviria, porque o aviso chega depois de a execução no modelo maior estar paga, e barrar o
`pleno` custaria um turno da sessão principal. No OpenCode, o plugin leva o `task` ao mesmo script e
aplica o desvio nos argumentos, e a descida fica com o `permission.task` de cada agente. No grafo, o
mesmo critério é o campo `decidir:`, que o `verificar-plano.sh` cobra de toda tarefa aberta acima do
`mecanico`, na forma da pergunta do degrau.

### Subir de degrau: a regra de 1 strike

Em tarefa sem plano, a sessão abre a execução com uma linha `Executor: <degrau>, motivo: <o que
decide o degrau>`, para a escolha aparecer antes do gasto. Quem conduz a subida é quem chamou o
executor: a etapa, ou a sessão sem etapa. O executor que falha com defeito provado e local (o
`verifica` aponta o caso, ou o arquivo e a linha, dentro do `escreve`) ganha uma volta no mesmo
degrau, com o defeito; no leve, a volta custa 1/20 do `pleno`. Na segunda falha, ou no teto de
turnos, a tarefa sai dele e sobe. Na etapa, nos dois runtimes, ela chama o `pleno` com o defeito e o
diff parcial, que fica na árvore; o `pleno` que falha leva a etapa a devolver `STATUS: bloqueado`, e
o retorno dela registra cada subida na linha `SUBIDAS:`, com tarefa, de onde, para onde e motivo. Sem
etapa: no Claude Code, o leve sobe para o `pleno`, e o `pleno` volta para a sessão; no OpenCode, o
leve sobe para a sessão, a sessão para o `pleno`, e o `pleno` decide com o usuário. Fora de um laço
de erro óbvio, nunca se troca de modelo no meio de uma execução.

O freio do laço é o teto de turnos de cada executor, no frontmatter (`maxTurns` no Claude Code,
`steps` no OpenCode): quem bate no teto devolve o trabalho parcial, e isso conta como a falha da
regra.

---

## Se um termo chegar ao GitHub

Use este roteiro se um termo da lista chegar ao GitHub. Ele vem do incidente de 06-07/12/2026. A história foi reescrita em 08/12/2026, e o procedimento serve para uma repetição. Siga os oito passos na ordem.

1. parar lançamentos;
2. corrigir a ponta;
3. apagar as execuções do Actions que acusaram, porque o log guarda o achado;
4. reescrever a história com `git filter-repo` e conferir árvores e contagens antes e depois;
5. desligar o `publicar.yml` durante o push com `--force-with-lease` e religar depois;
6. sincronizar cada cópia: `git fetch origin --force --tags` (o fetch comum não troca tag que já existe, e a tag antiga segura a história velha), depois `reset`, `reflog expire`, `gc` e a conferência com `cat-file`;
7. pedir ao suporte do GitHub a purga, com os dados que o suporte pede (repositório, número de PRs afetados, primeiro commit mudado, LFS, tipo do dado);
8. lançar versão nova e despublicar a afetada dentro de 72 h. A despublicação só fica provada com `npm unpublish PACOTE@VERSÃO --loglevel=http` mostrando `PUT 200`, com `npm login` antes e `npm logout` depois: sem login, o npm responde 404, e o comando imprime sucesso mesmo assim.

---

## 10. As travas: o que o kit bloqueia sozinho

Documento não impede nada. Por isso o prumo instala quinze hooks no Claude Code (cinco travas: `safety-net`, `trava-pleno`, `trava-escrita`, `trava-frente` e `trava-aprovacao`; dez avisos: `aviso-lote`, `aviso-delegacao`, `aviso-contexto`, `aviso-leitura`, `aviso-plano`, `aviso-consumo`, `aviso-kit`, `aviso-travas`, `aviso-fable` e `aviso-painel`) — scripts que rodam automaticamente. O `statusline` é a linha de status, não um hook, e vem no mesmo `settings.json`.

**Aviso ao usuário fala a língua de quem usa.** Toda linha que um hook mostra ao usuário (`systemMessage`) diz, em frase simples, a situação, o custo quando há, e o comando exato do que fazer. Só aparece quando há algo a fazer, e não repete o que o usuário já viu, salvo trava desligada, que avisa até ser ligada, e a linha do cache do `aviso-contexto`, que termina toda resposta (seção 13). Cor de faixa, `regrava`, TTL e nome de peça só entram entre parênteses, como explicação. O teste do hook congela o texto inteiro.

Trava que falha barra: o `safety-net`, a `trava-pleno` e a `trava-escrita` sem `python3`, com script que não roda, código de saída inesperado ou tempo estourado barram a chamada com o motivo, no Claude Code pelo `"onFailure": "block"` do hook (Claude Code 2.1.295 ou mais novo) e no OpenCode pelo plugin. Aviso é o contrário: em falha, cala, porque não é trava. E trava desligada, que não roda e por isso não barra, vira aviso ao usuário: o `aviso-travas` confere, na abertura da sessão e no fim de cada resposta, se a trava de commit está ligada (`core.hooksPath` e o bit de execução dos hooks) e, na abertura, se o OpenCode do projeto segue na linha 1.x.

### O que roda em cada momento

| Momento | Peça | Tipo | O que faz |
|---|---|---|---|
| Abertura da sessão, e depois de `/clear` | `aviso-consumo` | medição | Mede o consumo uma vez por dia e, quando piora, lança o parecer em segundo plano; quando a tabela de preço falta, venceu ou não tem um modelo em uso, lança a conferência dela na página do provedor (seção 13) |
| | `aviso-kit` | aviso ao usuário | Versão nova do kit (seção 16) |
| | `aviso-travas` | aviso ao usuário | Trava de commit desligada, problema na lista de guarda, ou OpenCode fora da linha 1.x |
| Ao receber o pedido | `aviso-contexto` | aviso ao modelo | Contexto acima de 150k: delegar a leitura (seção 13) |
| Antes de um comando de terminal | `safety-net` | **trava** | Barra comando destrutivo, leitura de arquivo intocável e mudança nas peças da trava (10.1) |
| Antes de chamar um subagente | `trava-pleno` | **trava** | Desvia o `pleno` sem decisão e barra a chamada que sobe (seção 9) |
| Antes de um comando `Bash`, dentro de subagente | `trava-escrita` | **trava** | Barra a escrita de conteúdo em arquivo do projeto pelo `Bash` (`sed -i`, `perl -i`, redireção ou `tee` de `cat`, `echo`, `printf` ou heredoc, e o `python3 - <<` ou `python3 -c` que grava texto do agente, com `open(..., 'w')` ou `write_text`, num caminho do projeto dado por literais no código, e o interpretador com código na linha, `node -e`, `perl -e`, `ruby -e` e `--eval=`, que abre arquivo do projeto para escrita, com a saída dele redirecionada para o projeto, e o `bash -c`, `sh -c` e `eval`, lidos de novo por dentro) e manda usar `Edit` ou `Write`, que conferem o trecho exato e deixam o registro de quem escreveu. Fora do projeto (scratchpad, `/tmp`), a saída de programa gravada em arquivo, o `cp`, o `mv` e o python de destino calculado (`mkdtemp`, argumento), de conteúdo que é saída de programa, ou só de leitura passam. Comando que o parser não lê também passa |
| Antes de chamar um subagente, e depois dele | `aviso-fable` | aviso ao modelo | Fable indisponível: troca o fable pelo opus na chamada e diz como fixar o opus (10.3) |
| Antes de usar o Chrome | `aviso-delegacao` | aviso ao modelo | Tela é do `navegador` (seção 13) |
| Ao entregar uma tarefa a um subagente e ao fim de cada resposta | `aviso-painel` | calado | Com o painel ligado, pede que ele seja redesenhado e não espera; não fala, não barra e não muda o pedido (abaixo) |
| Depois de `Bash` ou `Read` | `aviso-leitura` | aviso ao modelo | Resultado acima de 8 KB na sessão principal: delegar ao `levantamento` (seção 13) |
| Depois de gravar um arquivo | `aviso-plano` | aviso ao modelo | Feature com grafo: roda o `verificar-plano.sh` e põe as etapas ou as falhas no contexto (seção 8) |
| Depois de cada lote de ferramentas | `aviso-lote` | aviso ao modelo | A cada três respostas seguidas com uma ferramenta só, lembra do lote (seção 13) |
| Ao fim de cada resposta | `aviso-contexto` | aviso ao usuário | Uma linha por situação, uma vez cada: plano aprovado, plano novo, plano concluído, conversa grande, pausa ou troca de modelo que releu a conversa. Depois dela, ou sozinha, a linha do cache: até que horas ele vale e o que custa reler o contexto depois (seção 13). Nada sai com a instalação pela metade, e sem plano em aberto as frases não citam plano (seção 13) |
| | `aviso-cache` (só OpenCode) | aviso ao usuário | Toast de 15 s com o estado do cache do modelo, no fim da resposta (seção 10) |
| | `aviso-travas` | aviso ao usuário | Trava de commit desligada, ou problema na lista de guarda |
| A cada turno | `statusline.py` | rodapé | Contexto, custo e esforço da sessão, fora do contexto do modelo |
| `git commit` | `pre-commit` e `commit-msg` | **trava** | Material de IA fora do commit, chave num arquivo do ambiente, arquivo de cada pessoa, a spec junto, arquivo de outra frente (com frentes em execução) e, se o projeto versiona pelo commit, Conventional Commits (10.2 e 10.2B) |
| `git push` | `pre-push` | **trava** | Se o projeto versiona pelo commit: push sem tag na branch de deploy (10.2B) |
| `git checkout`, `git merge` e `git pull` | `post-checkout` e `post-merge` | **devolve** | Devolvem à pasta, na hora, o arquivo do ambiente à parte que a troca de branch, o merge ou o pull tirou dela. Não escrevem por cima, e o comando da pessoa não falha por causa deles; quando algum não volta, uma linha diz quantos e manda rodar o `ambiente receber` (só com a trava do git ligada) |

O aviso ao modelo entra no contexto e orienta a próxima chamada. O aviso ao usuário aparece só na
tela, e chega quando ele pode agir: na abertura e no fim da resposta, nunca com a tarefa rodando.

No OpenCode, as travas existem, e há dois avisos: o `aviso-cache`, só dele, e o `aviso-painel` (abaixo). O plugin faz o papel do `safety-net`, e também nas ferramentas
de arquivo (`read`, `edit`, `write` e `apply_patch`), e chama a mesma `trava-pleno` na chamada de
subagente; o `permission.task` de cada agente barra, além disso, subir de degrau. Os demais avisos, o
rodapé e a medição diária são só do Claude Code (o medidor por comando lê os dois runtimes); o
`aviso-lote`, por exemplo, não tem como existir lá, porque o plugin não recebe o id da resposta para
agrupar as chamadas.

**O `aviso-cache` (OpenCode).** O `.opencode/plugins/aviso-cache.js` faz, no OpenCode, o papel da linha do cache do Claude Code, para qualquer modelo. Ao fim de cada resposta aparece um toast de 15 s com o estado do cache do modelo:

- o horário em que o cache vence sai só nos modelos Claude, com o prazo de 5 min que o OpenCode usa;
- nos outros provedores, sai quanto do contexto veio do cache e quanto custa a próxima mensagem se ele cair, sem horário, porque esses provedores não garantem prazo;
- quando uma pausa faz o cache cair, aparece o aviso de cache perdido, com quantos tokens a resposta releu sem desconto;
- quando nenhum pedido da conversa lê do cache, aparece o aviso "sem cache nesta conversa".

Com a instalação pela metade (há `spec/_fontes/kit.json` e ainda falta `spec/produto.md`), nenhum toast sai, como no `aviso-contexto` do Claude Code; a conversa que começa pela frase do instalador também fica sem toast até o fim.

Teste: `node .opencode/plugins/aviso-cache.test.mjs`.

**O `aviso-painel` (os dois assistentes).** O `.claude/hooks/aviso-painel.sh` e o `.opencode/plugins/aviso-painel.js` mandam à cópia do painel, sem esperar por ela, a entrega de uma tarefa a um subagente e o fim de cada resposta. Do pedido ao subagente, só se leem a primeira linha e o título. Com um único `T-NNN` na primeira linha (ou, sem ele, no título), o painel anota a tarefa, o agente pedido e a hora, e mostra a tarefa como andando. A linha `Tarefa: T-NNN`, que o roteiro do kit manda pôr, vale para qualquer agente; quem só lê (levantamento, juízes, explore, plan) conta só com ela. Sem tarefa reconhecível, só se redesenha. Nenhum outro texto do pedido é guardado. Com o painel desligado, eles saem sem fazer nada. O que o painel é, como se desliga e os limites estão na [seção 8B](#8b-o-painel-o-que-está-acontecendo-no-projeto).

### 10.1. A trava de comandos

| Onde | `.claude/hooks/safety-net.sh` e a pasta `.claude/hooks/guarda/` (no kit, `pecas/claude/hooks/`); no OpenCode, também `.opencode/plugins/safety-net.js` |
|---|---|
| O que faz | Barra, com o motivo, o comando que toca um arquivo de segredo, apaga ou reverte sem volta, muda a própria trava ou lê um arquivo intocável |
| Como se testa | `python3 .claude/hooks/guarda/guarda.py --explicar "<comando>"` diz se o comando barra ou passa, sem rodá-lo. No OpenCode, `node .opencode/plugins/safety-net.test.mjs` prova a ponte do plugin, e pede `git` instalado e a raiz gravável. No kit, os testes são `tests/guarda-*.test.py` |

**Quem chama.** No Claude Code, o gancho do terminal chama o `safety-net.sh` antes de todo comando `Bash`. As ferramentas de arquivo dele obedecem ao `deny` sozinhas. No OpenCode, o plugin chama o mesmo script antes do `bash` e também antes de `read`, `grep`, `glob`, `list`, `edit`, `write` e `apply_patch`.

O `safety-net.sh` só entrega a chamada à guarda (`guarda.py`) e garante que a resposta seja passar ou barrar. A guarda é um programa Python que usa só a biblioteca padrão. Ela lê o comando como o shell o lê (separa os comandos encadeados, os redirecionamentos e as substituições) e não o roda.

#### Os seis juízes

Um comando de terminal passa por eles nesta ordem, e o primeiro que barra encerra:

| Ordem | Juiz | O que barra | O que lê |
|---|---|---|---|
| 1 | Segredo (`segredo.py`) | Abrir, gravar ou enviar um arquivo de segredo | O comando, o disco, `dados/segredos.json` e `dados/programas.json` |
| 2 | Listas (`lista.py`) | O que uma regra descreve: apagar ou reverter sem volta | As regras do kit (`dados/regras/`) e o `.claude/guarda.json` do projeto |
| 3 | Peças (`pecas.py`) | Mudar a própria trava | `dados/pecas.json` |
| 4 | Intocáveis (`intocavel.py`) | Ler um arquivo que o projeto fechou | Os `Read(...)` do `permissions.deny` do `.claude/settings.json` |
| 5 | Cópia do kit (`kit.py`) | Numa cópia do próprio prumo, pular ou desligar a conferência de termos: `git` sem os ganchos ou com `--no-verify`, gravar a chave da lista, `gh api` que escreve conteúdo | O `git config`, o endereço do repositório e a presença do verificador de termos |
| 6 | Mensagem neutra (`neutra.py`) | Num projeto de mensagem neutra, `git commit` com marca de plano (`Plano:`, `T-NNN`) | O `git.mensagem` do `spec/_fontes/kit.json`, o `-m` e o arquivo do `-F` |

O juiz do segredo lê o comando à parte, porque nele o comando que não se lê e cita um segredo barra. Os outros cinco dividem uma leitura. No OpenCode, a ferramenta de arquivo passa pelo juiz dos intocáveis (`Read(...)` para quem lê, `Edit(...)` para quem escreve). A que escreve passa também pelo da cópia do kit.

#### Quando algo falha

Trava que falha barra:

- **Falta o `python3`, o `safety-net.sh` ou a pasta `guarda/`.** Todo comando fica barrado, inclusive o do `atualizar`, com o que fazer. O assistente não consegue se consertar pelo terminal. O reparo é seu, fora do assistente: `./prumo atualizar --aplicar` traz o que falta, e `./prumo instalar` reinstala. Sem o `./prumo`, os mesmos pelo `npx @bsdesenv/prumo`.
- **A guarda dá erro ao julgar.** A chamada fica barrada.
- **A conferência passa de 5 segundos.** O comando fica barrado, e a mensagem pede uma pasta menor.
- **O `.claude/guarda.json` não se lê.** Todo comando fica barrado (ver as duas listas, abaixo).
- **O `deny` não se lê.** Barra o que dependia dele, como um `cat`.

#### Perguntar sem rodar

Na raiz do projeto:

```
python3 -I .claude/hooks/guarda/guarda.py --explicar "cat .env"
barra: cat abre o arquivo de segredo .env
em vez disso: tire do comando o arquivo de segredo (ver se existe, listar e mudar permissão passam); se a ação é intencional, peça ao usuário para rodar manualmente
```

Quando passa, a saída é `passa`. O programa sai 0 nos dois casos, e o que importa é a primeira linha. Com `--explicar "<comando>" --pasta P`, o comando é tratado como se rodasse na pasta `P`.

Rode no seu terminal. Pelo assistente, perguntar sobre um comando que barraria também é barrado, porque o texto passa pela mesma trava.

No kit, `guarda.py --casos <arquivo>` é o portão. Ele julga um arquivo de casos e mostra só os que divergem (sai 1 se houver). Cada caso começa numa linha: `B <comando>` tem de barrar, `P <comando>` tem de passar e `L <comando>` é um limite conhecido, que só informa. Um comando de várias linhas continua nas seguintes, com dois espaços na frente. Os arquivos ficam em `tests/guarda/casos/`.

#### O segredo

O juiz não lista programa perigoso, contêiner nem linguagem. Ele lista só quem recebe texto sem executar nem abrir, como o `echo`, o padrão do `grep` e a mensagem do `commit`. Todo o resto é conferido: se o comando abre um nome de segredo, barra. Assim, programa novo já nasce coberto, e o erro comum é barrar a mais.

**Os nomes.** Contam como segredo: `.env`, qualquer `*.env` (como `prod.env`), `.envrc` e qualquer `.env.` com sufixo (`.env.foo`). Os nomes fixos ficam em `dados/segredos.json`: `.env.local`, `.env.bak`, `.env.old`, `.env.backup`, `.env.prod`, `.env.production`, `.env.dev`, `.env.development`, `.env.test`, `.env.testing`, `.env.staging` e `.env~`.

**Os modelos.** O juiz do segredo deixa ler `.env.example`, `.env.sample` e os sufixos `.exemplo`, `.dist`, `.template` e `.tpl`. O juiz dos intocáveis ainda barra a leitura deles, pela regra `Read(**/.env*)` do `deny`.

**Quem só carrega o arquivo.** Passa a opção que entrega o arquivo a um programa sem mostrá-lo: `--env-file`, `--env-file-if-exists`, `--envfile` e `--secret`, além de `dotenv -e` e `-f`, `dotenvx -f`, `foreman -e`, `honcho -e`, `godotenv -f` e `env-cmd -f`. A opção vale para o programa em que está escrita, antes do comando que ele roda: `foreman start -e .env` passa, e `env-cmd tail -f .env` barra. O subcomando que lê ou muda o arquivo (`get`, `list`, `set`, `unset`) barra. Também barram `python -m dotenv -f .env` e `make dev ENV_FILE=.env`.

**O nome dentro de um texto.** O argumento de um programa que abre arquivo é conferido como arquivo: `npx jest -t 'lê o .env'` barra. O `echo`, o padrão do `grep`, a mensagem do `git commit` e o que se procura com `-S` e `-G` no git (`git log -S '.env'`) passam.

**Campo de código.** `process.env.DB` passa, porque `process` é um objeto que a guarda conhece (a lista está em `dados/segredos.json`, junto de `this`, `self`, `config`, `app`, `meta`, `Bun` e `Deno`). Com um objeto fora dela, o mesmo formato barra à toa: `node -e "console.log(c.env.DB)"` e `ruby -e 'puts Rails.env.test?'`.

**A busca recursiva.** A busca que lê arquivo oculto barra quando há segredo na pasta que ela percorre, a não ser que o comando o exclua pelo nome. Com inclusão, só entra o arquivo que casa (`--include='*.php'` passa). Para excluir o segredo:

| Programa | Exclusão |
|---|---|
| `grep -r` | `--exclude='*.env*'` |
| `rg --hidden` | `-g '!*.env*'` |
| `ag -u` | `--ignore '*.env*'` |
| `git grep --no-index` | `-- ':!*.env*'` |

Busca sem opção de oculto (`rg SENHA`) não lê o `.env` e passa. Já o filtro do `rg` que casa um nome de segredo (`-g '*'`) lê o oculto, e barra. O curinga vale o que o shell entrega: `cat *` e `grep -r x *` barram quando há um `prod.env` na pasta.

**A pasta que a busca percorre.** A guarda não sabe se um `cd` rodou. Por isso ela olha a pasta de origem e também a de cada `cd` ou `pushd` com caminho escrito: `cd sub && grep -r x .` barra com um `.env` na origem. Quando ela não resolve a pasta (`cd -`, `popd`, `cd "$X"`) ou há pastas demais, a busca que não escreve o caminho inteiro barra, e a mensagem pede esse caminho. A citação do arquivo (`cat .env`) não muda: depois de um `cd`, ela vale só pelo nome.

#### Os arquivos intocáveis

A lista (`.env`, `vendor/`, arquivo de trava de dependências) mora no `permissions.deny` do `.claude/settings.json`. A ferramenta nativa do Claude Code obedece a ela sozinha, e o terminal não. O juiz lê a mesma lista e barra quatro coisas:

- o arquivo que um programa de leitura mostra (`cat`, `head`, `sed`, `grep`, `diff`) ou que entra por `<`. Fora desses, passa: `wc -l composer.lock` e `python3 x.py composer.lock`;
- a busca recursiva que passa por um (`grep -rn x .` lê o `composer.lock` sem citá-lo). A mensagem traz a exclusão que resolve;
- a listagem recursiva de uma pasta da lista (`ls -R node_modules`);
- o `git grep` que alcança um arquivo da lista guardado no git. A mensagem nomeia até cinco e traz a exclusão pronta, `-- ':!caminho'`. Com arquivo em subpasta, o que fecha é `':!*package-lock.json'`. `git log -S`, `git show` e `git diff` ficam fora.

O que roda atrás de `docker exec` ou `ssh` lê o arquivo de lá, e não conta.

#### O que apaga ou reverte: as duas listas

A guarda barra o comando que uma regra descreve. A regra é um dado, num arquivo JSON, e não código. São duas listas, com o mesmo formato:

| Lista | Onde | O que traz | Quem muda |
|---|---|---|---|
| Do kit | `.claude/hooks/guarda/dados/regras/` | 45 regras iguais em todo projeto: apagar arquivo, git, código que apaga, baixar e rodar, e SQL | A atualização do prumo |
| Do projeto | `.claude/guarda.json` | O que apaga dado nas ferramentas deste projeto (o banco, o contêiner, a nuvem) | O assistente soma; a pessoa muda e tira |

A lista do projeto tem três chaves: `leia` (uma frase para quem abre o arquivo), `assuntos` e `regras`.

**Os cinco assuntos.** No segundo passo da instalação, o assistente responde cinco assuntos, cada um com o que o projeto usa, ou "não usa":

- `banco`: o banco, a fila, o cache, a busca e os comandos do framework que mexem nos dados;
- `conteiner`: o que sobe, para ou apaga contêiner, imagem, volume e rede;
- `nuvem`: a linha de comando do provedor de nuvem, da orquestração e da infraestrutura;
- `publicacao`: o que publica pacote, sobe versão ou põe no ar;
- `atalhos`: os scripts do próprio projeto que fazem algum dos outros, como um `db:reset`.

**Os campos de uma regra.** A regra barra quando todos os campos que ela tem casam, e em cada campo basta um dos valores. Toda regra tem `id`, `motivo`, `barra` e `passa`, e tem `programa`, a não ser a que só olha o `texto`.

| Campo | O que quer dizer |
|---|---|
| `id` | O nome da regra, único nas duas listas |
| `motivo` | Por que barra. Sai na mensagem |
| `em_vez` | O que fazer no lugar. Sai na mensagem |
| `barra` | Exemplos que têm de barrar |
| `passa` | Exemplos que têm de passar, com o mesmo programa: mostram que a regra não barra demais |
| `programa` | O nome do programa, com `*`. Sozinho, só vale quando o programa é o próprio comando |
| `subcomando` | Palavras nesta ordem depois do programa, pulando opção (`volume rm`). Maiúscula conta: quem usa `flushall` e `FLUSHALL` lista os dois |
| `opcoes` | Grupos de opções, e precisa de uma de cada grupo. `-r` vale dentro de `-rf`, e o `*` cobre a abreviação (`--r*`) |
| `argumentos` | Uma palavra em qualquer lugar depois do programa, com `*`. No programa que só apaga, como o `dropdb`, `[!-]*` barra com um nome, e o `dropdb --help` fica de exemplo em `passa` |
| `texto` | Expressão regular sobre o que se entrega ao programa. Só para SQL e código |
| `para_o_shell` | `true`: a regra vale quando a saída do programa vai a um shell |
| `exceto` | A regra não vale quando todos os operandos casam com este padrão |

Um exemplo, com o `estoquectl`, que é uma ferramenta inventada. É o que o assistente escreve em `.claude/guarda.novas.json`:

```json
{"assuntos": {"banco": "estoquectl, o banco deste projeto"},
 "regras": [{"id": "estoquectl-zera",
             "programa": ["estoquectl"], "subcomando": ["zerar"],
             "motivo": "apaga todos os dados do banco",
             "em_vez": "estoquectl exportar, e peça à pessoa",
             "barra": ["estoquectl zerar", "sudo estoquectl zerar --tudo"],
             "passa": ["estoquectl listar"]}]}
```

Somada a regra, `estoquectl zerar` é barrado, e a mensagem diz o motivo, a regra, a lista e o que fazer:

```
safety-net: comando bloqueado
Motivo: apaga todos os dados do banco (regra estoquectl-zera, lista do projeto)
Em vez disso: estoquectl exportar, e peça à pessoa
Comando: estoquectl zerar
Se a ação é intencional, peça ao usuário para rodar manualmente.
```

**Os três modos.** Rodam na raiz do projeto, com `python3 .claude/hooks/guarda/guarda.py` antes. O `settings.json` do kit já os deixa no `allow`.

| Modo | O que faz |
|---|---|
| `--conferir` | Mostra a resposta de cada assunto, roda os exemplos e diz o que falta, o que procurar e o formato da resposta. Sai 1 enquanto faltar algo |
| `--somar` | Põe na lista o que está em `.claude/guarda.novas.json`. Entra tudo ou nada; entrando, o rascunho sai |
| `--aviso` | Uma linha por problema: a lista não existe, não se lê ou perdeu regra em relação ao último commit. Com tudo certo, nada. Sai 0 |

O `--somar` recusa, e diz todos os erros de uma vez: o exemplo que devia barrar e não barra por esta regra; o exemplo que devia passar e é barrado; a regra sem exemplo, com campo que não existe ou com o `id` de uma do kit; o `id` que já está na lista com outro conteúdo; o assunto que não existe ou que já tem outra resposta.

**Quem muda o quê.** O assistente só soma: regra nova e resposta de assunto vazio. Mudar ou tirar uma regra ou uma resposta é com a pessoa, no editor. As regras do kit vêm pela atualização.

**A lista que não se lê barra tudo.** Com JSON quebrado, regra fora do formato ou marcas de junção do git, todo comando do terminal é barrado, e a mensagem diz o arquivo, a linha e o que fazer. Só passa o `--conferir`, sozinho na linha, e a pessoa conserta o arquivo no editor. A lista que não existe não é falha: valem só as regras do kit.

**O aviso.** No Claude Code, o `aviso-travas` mostra à pessoa as linhas do `--aviso`, na abertura da sessão e no fim de cada resposta. Regra tirada da lista aparece ali até a mudança ir ao commit.

#### As peças da trava

São peças: a lista `.claude/guarda.json`, a pasta `guarda/`, o `safety-net.sh`, os `trava-*.py`, a pasta `prumo_frente/` e o plugin do OpenCode. O assistente não as muda sem querer:

- **Nas ferramentas de arquivo**, nos dois assistentes, cada uma tem sua linha `Edit(...)` no `deny`.
- **No terminal**, o comando que cita uma peça só passa se o programa só lê, se é a própria peça que roda ou se é o prumo. De quem copia, só o destino conta. O código que cita uma peça (`python3 -c`, heredoc) passa quando não tem nada que escreva. A lista dos programas está em `dados/pecas.json`.
- **As pastas** `.claude/hooks` e `.opencode/plugins` valem inteiras, e a pasta que guarda uma peça vale como ela: apagar ou trocar a `.claude` é mexer na trava. Arquivo que não é peça entra na `.claude/` pela ferramenta de edição ou com o nome no destino (`cp a.md .claude/a.md`); em `.claude/hooks` e `.opencode/plugins`, só pela ferramenta de edição.
- **Os dois `settings` e os arquivos de servidor** (seção 10.1C) também valem como peça no terminal. Na edição, eles pedem o seu sim.

Valem as peças da pasta do próprio projeto. A cópia noutra pasta não é peça.

#### O que a trava promete

A trava impede a catástrofe: o que um assistente faria sem querer, num dia comum, e não teria volta. Ela não segura quem quer burlar, nem cobre todo jeito raro de escrever um comando. É proteção contra acidente, não segurança, e a mudança numa peça aparece no git. Segurança de verdade é outra camada: sandbox, um usuário de banco sem permissão de apagar e branch protegida no repositório remoto.

#### Os limites

O que só se fecha imitando o funcionamento de um programa fica escrito aqui, e não vira código.

**Vale para a trava toda.**

- Ela lê o comando, não o que o programa faz por dentro. O programa que apaga dado ou mexe numa peça sem dizer isso passa. O assunto `atalhos` cobre os scripts do projeto que o assistente conhece.
- O texto gravado num arquivo e rodado depois passa (`echo 'git reset --hard' > x.sh && sh x.sh`). Passa também o que chega pelo cano de um laço.
- O comando montado dentro de um código (`python3 -c` que chama o Docker), guardado numa variável (`CMD='...'; $CMD`) ou posto no `crontab` não é lido.
- O nome trocado do programa (um link, um alias) escapa da regra.

**No segredo, passam.**

- **A pasta inteira.** Copiar, empacotar ou enviar a pasta leva o `.env` junto: `cp -r . destino`, `zip -r a.zip .`, `tar czf a.tgz .`, `rsync -a . servidor:app/` e `scp -r . servidor:app/`. Para deixar o segredo de fora, `--exclude='*.env*'` no `rsync` e no `tar`, e `-x '*.env*'` no `zip`. O curinga tira junto os modelos.
- **Programa que carrega e mostra.** `node --env-file=.env -e 'console.log(process.env)'` e `docker compose config`. O programa que grava o arquivo sem nomeá-lo (`vercel env pull`) também passa.
- **Nome que só existe rodando.** `cat $(echo .env)`, `x=$(echo .env); cat $x` e `find . -type f | xargs cat`.
- **Link que a guarda não segue.** O achado durante a busca (`grep -R`, `rg -L`, `ag -f`) e o lido atrás de `ssh` ou `docker exec` (`ssh h cat cfg`). O link escrito na linha barra: `cat cfg`, com `cfg` apontando para o `.env`.
- **O que muda o curinga no shell.** `shopt -s dotglob` e `GLOBIGNORE` fazem o `*` alcançar o oculto.
- **Caixa e tipo do `rg`.** `--glob-case-insensitive -g '.ENV'`, `rg -t php` e `rg -g '*.php'` leem um `.env.php`.
- **Segredo que não é oculto.** `rg` e `ag` sem `--hidden` sobre um arquivo como `docker/db.env`.
- **`git grep` de segredo já no git.** Quem o barra são as linhas de segredo do `deny`. Sem elas, passa, também com `--untracked`.
- **Configuração do `rg` fora da linha** (um `.rgignore` com `!.env`, ou o `RIPGREP_CONFIG_PATH`), o `CDPATH` e a opção longa abreviada (`grep --recur`).

**No segredo, barram à toa.**

- Um `a.env` de exemplo dentro de um código em Python.
- O texto de uma gravação no `.env` usado como padrão do `grep`, escrito na linha ou vindo de um laço.

**Nos intocáveis.**

- Gravar num arquivo do `deny` com `>` ou `cp` passa (`echo x > composer.lock`). No terminal, a lista vale para quem lê. Segredo e peça seguem barrados.
- Passam: `cd $X && cat composer.lock`, com a pasta que só o shell resolve; a pilha do `pushd` e do `popd`; o `cd` dentro de um cano (`cd /tmp | cat; cat composer.lock`); o arquivo de padrões do `grep -f`; e `git --icase-pathspecs grep x -- COMPOSER.LOCK`.
- Barram a mais, numa pasta com arquivo do `deny`: `rg --no-ignore x pasta`, `rg -t sh x pasta` e `rgrep x pasta`. A guarda não conhece os tipos do `rg`. Barra também `diff -r --exclude vendor`.

**Nas listas de regras.**

- Passam: apagar um arquivo por `sudo sh -c`, `sudo /bin/rm x`, `sudo LANG=C rm x`, `sudo timeout 5 rm x` e `... | sudo xargs rm`.
- Passam `git restore :/` e `git checkout HEAD :/`. Já `git restore ./` e `git checkout ./` barram, como o `.`.
- Barra à toa `git restore --staged .`, que só tira os arquivos do próximo commit (`git reset -q` faz o mesmo e passa).
- Barram à toa `sudo -n docker rm c1` e `sudo -E npm rm x`: a opção antes do programa faz a regra tomar o `rm` dele pelo do sistema.
- Barra à toa um texto com espaço entregue a um programa que a trava não conhece (`notify 'git reset --hard'`).
- Uma chave repetida no JSON da lista vale pela última. O `--somar` nunca escreve assim.
- Entre a instalação e o segundo passo, os comandos das ferramentas do projeto passam.

**Nas peças.**

- O código que cita uma peça e tem uma palavra de escrita é barrado, mesmo que só a leia ou que escreva noutro arquivo. Leia com `cat` ou `jq`, e escreva o outro pela ferramenta de edição.
- `pytest`, `ruff` e outros que só leem, com um arquivo de `.claude/hooks` na linha, são barrados.
- O asterisco sozinho não conta como peça: na raiz do projeto e na pasta das peças, um comando só com `*` passa. O caminho com a pasta (`.claude/*`) barra.
- Há jeitos raros de trocar uma peça que passam: por uma lista de arquivos (`xargs`), com o caminho montado em pedaços, com uma opção de valor depois do destino, com `cp -t` ou de dentro de um contêiner, pelo caminho de lá.
- Sem a `.claude/` no git, não há com o que comparar, e o aviso não diz a regra que sumiu.
- O OpenCode não tem aviso no fim da resposta. Nele, a falta da lista aparece na tela do `instalar` e do `atualizar` e no `--conferir`. A lista quebrada barra nos dois assistentes.

**Na cópia do kit.** Um envio com `--no-verify` passa atrás de um lançador com opção de valor que a guarda não conhece: `sudo --chroot X`, `nice --adjustment 5` e `ionice --class 2`.

**Na trava de escrita dos subagentes** (`trava-escrita`).

- Passam a edição por um script que o subagente gravou em `/tmp` e depois rodou; a que vai num texto entregue a outro programa (`find . -exec sh -c 'echo x > f' \;`); e a que vem depois de um `cd` dentro de um cano (`cd /tmp | cat; echo x > a`). Passa também a escrita por caminho relativo depois de um `cd` para pasta que só o shell sabe (`T=$(cat caminho); cd $T`), ainda que essa pasta seja o próprio projeto.
- Barra à toa o `docker exec db sh -c 'echo x > f'` num contêiner que não monta o projeto.

**Depois de atualizar.** Uma permissão para um programa que o kit já não instala pode sobrar no `settings.json`. Ela não faz nada, e o `remover` a tira.

### 10.1C. O servidor MCP: quem pergunta antes de gravar

Um servidor MCP é um programa que roda na sua máquina a cada sessão, e o comando dele não passa pela trava de `Bash`. Por isso a pergunta vem antes de gravar: depois, só o terminal do Claude Code espera o seu sim para ligar o servidor. Os dois `settings` do Claude Code pedem o mesmo sim, porque é neles que a trava se desliga.

São cinco os arquivos que pedem o sim, em qualquer pasta do projeto: os três que guardam servidor (`.mcp.json`, `opencode.json` e `opencode.jsonc`) e os dois `settings` (`.claude/settings.json` e `.claude/settings.local.json`). A pergunta vale para os dois assistentes.

| Quem grava pela ferramenta de arquivo | O que acontece |
|---|---|
| Claude Code nos modos padrão, que aceita edições, automático e sem permissões | Pergunta antes de gravar |
| OpenCode | Pergunta antes de gravar |
| OpenCode, `plan` e `explore` | Não gravam |

A tabela foi medida em 24/12/2026, com o Claude Code 2.1.357 e o OpenCode 1.19.5, nos arquivos de servidor; os dois `settings` usam a mesma pergunta. No Claude Code, a pergunta é o `permissions.ask` do `settings.json`. No OpenCode, o plugin do kit a põe logo depois da regra geral da pessoa.

**O que é barrado no OpenCode.** Dois caminhos escapam da pergunta do OpenCode, e a trava os barra, com o motivo e o jeito certo. O primeiro é mover um arquivo por cima de um dos cinco, com o `*** Move to:` do `apply_patch`, porque o OpenCode só confere a origem do movimento. O segundo é escrever o nome com outra maiúscula, como `.MCP.json`, que no macOS é o mesmo arquivo. O caminho é normalizado antes de comparar, e `.mcp.json/.` é o `.mcp.json`. A mensagem manda gravar com o `edit` ou o `write`, no nome certo, que é onde a pergunta aparece.

**A regra da pessoa vale.** No Claude Code, só um `ask` ou um `deny` seu nesses arquivos dispensa a pergunta do kit; um `allow` não vence a pergunta. No OpenCode, a pergunta entra depois da sua regra geral (`*`), então um `*: allow` no fim ainda pergunta. A sua regra por caminho vem depois dela e vence, esteja no `edit` ou na chave geral, e a proibição por pasta continua proibindo.

**Os limites, por inteiro.** A pergunta não cobre:

- Gravar o servidor por um comando que não cita o arquivo (`claude mcp add`), ou num arquivo de servidor de uma subpasta. No OpenCode e no modo sem permissões do Claude Code, isso passa sem pergunta. O comando que escreve no arquivo da raiz do projeto (`>`, `tee`) é barrado, porque ali ele é peça da trava.
- Gravar por um link simbólico, no OpenCode. O link se cria por comando de terminal, e a gravação nele não pergunta. O Claude Code recusa.
- Os outros arquivos que ligam programa. Um agente em `.claude/agents/` pode trazer o próprio servidor, e um arquivo novo em `.opencode/plugins/` roda na partida. Pela ferramenta de arquivo, o modo padrão do Claude Code pergunta antes de gravar em qualquer um deles. O modo que aceita edições pergunta em `.claude/` e grava em `.opencode/plugins/` sem perguntar. No automático, o assistente decide. No sem permissões e no OpenCode, a gravação passa. Pelo terminal, a pasta `.opencode/plugins/` é peça da trava.
- O servidor que chega pelo `git pull`. No terminal do Claude Code, ele espera a aprovação. Na extensão e no OpenCode, liga.

### 10.2. `pre-commit` e `commit-msg`: a spec honesta

| Onde | `spec/_fontes/hooks/pre-commit`, `spec/_fontes/hooks/commit-msg` e `spec/_fontes/hooks/spec-acompanha` |
|---|---|
| Quando roda | A cada `git commit`, em qualquer runtime — e também quando **você** commita na mão |
| O que faz | (1) o `pre-commit` barra material de IA entrando no repositório; (2) o `commit-msg`, pelo `spec-acompanha`, barra commit que toca código descrito pela spec sem o doc certo da `spec/` junto; (3) o `pre-commit` recusa o arquivo que é de cada pessoa; (4) o `pre-commit` recusa a chave escrita num arquivo do ambiente. Os detalhes de (3) e (4) estão na subseção [Onde a chave para, e onde não](#onde-a-chave-para-e-onde-não) |
| Como se ativa | `git config core.hooksPath spec/_fontes/hooks` |
| Como se desativa | `git config --unset core.hooksPath` |
| Escape | Da regra 2: a linha `Spec-OK: <motivo>` na mensagem, com 10 caracteres ou mais. Da regra 4: o `SEGREDO_OK="<motivo>"` na frente do `git commit`. As regras 1 e 3 não têm escape |

Cada gatilho do bloco `GATILHOS` do `spec-acompanha` diz o prefixo de código, os docs da `spec/`
que o satisfazem e o modo: `A` dispara só com arquivo novo (model, controller, tela), `*` com
qualquer mudança (rotas, policy, dependência). Cada gatilho é conferido contra o doc dele: migration
nova com só o `estado.md` mexido reprova.

"O doc acompanhou" depende de a `spec/` estar no git, e o hook decide sozinho pelo `git ls-files`.
Versionada, o doc tem de estar no stage do mesmo commit. Fora do git, que é o padrão do kit, o doc
tem de ter mudado (mtime) depois do último commit — ainda heurística, mas conferida doc a doc, e
não por qualquer `.md` da pasta.

O escape mora na mensagem, e por isso a regra roda no `commit-msg` e não no `pre-commit`, que roda
antes de a mensagem existir. O motivo fica no `git log`, e `git log --grep '^Spec-OK:'` mostra
cada dispensa: escape que não deixa rastro vira o caminho de sempre. As regras 1 e 3 são política e
**não** têm escape.

Depois das regras dele, o pre-commit roda cada arquivo de `spec/_fontes/hooks/pre-commit.d/`, em ordem alfabética: é onde o projeto, ou um módulo dele, põe a trava própria, sem editar o hook do kit. Código diferente de 0 barra o commit; arquivo sem permissão de execução também barra, com a mensagem, porque trava que não roda não é trava. Sem a pasta, nada muda.

A trava de commit é a mais importante do kit porque o commit é o único ponto por onde todo
mundo passa: os dois runtimes, e a pessoa também. Por isso o `commit-msg` entra em todo projeto,
versione ele pelo commit ou não: sem config do commitlint, só a parte do versionamento sai da
frente.

Antes de ativar, confira se já existe hook em uso (`ls .git/hooks/`), porque `core.hooksPath`
substitui a pasta inteira.

#### Onde a chave para, e onde não

- **Onde para**, por destino do ambiente: junto do projeto, no `git commit`, pelo `pre-commit` (o push é tarde: a chave já está na história); num repositório à parte, no `prumo ambiente enviar`, pela [varredura](#o-repositório-à-parte-o-comando-prumo-ambiente); só nesta máquina, nada sai.
- **O que o commit confere:** só os arquivos dos quatro grupos (`spec/`, `docs/plans/`, `.claude/`, `.opencode/`, `.mcp.json`, `opencode.json`, `CLAUDE.md` e `AGENTS.md`, na raiz), e só as linhas que o commit escreve; o que já estava no arquivo não é cobrado, nem o que veio do outro lado de um merge. Os formatos são os mesmos da varredura: uma lista só, `spec/_fontes/segredos.py`. A chave sai mascarada (4 primeiros caracteres).
- **O que passa por ser referência:** `${VAR}`, `$VAR`, `${input:x}`, `{env:VAR}`, `{file:caminho}`, `process.env.VAR` e `<...>`. O valor padrão de `${VAR:-valor}` é julgado como valor. O que pôr no lugar: `${VAR}` no `.mcp.json`, `{env:VAR}` no `opencode.json`, o nome da variável num texto.
- **Falso achado:** o escape é `SEGREDO_OK="<motivo>" git commit ...`, com motivo de 10 letras ou mais, sem repetir o valor. Ele fica em `prumo/escapes`. Quem decide é a pessoa, e o assistente não o usa por conta própria.
- **A chave que já subiu:** trocar no serviço que a criou. Tirar do arquivo não a tira da história.
- **O que é de cada pessoa:** `settings.local.json`, `.credentials.json` e `auth.json`, dentro de `.claude/` ou `.opencode/`, em qualquer pasta, param pelo nome, também quando já estavam no git. Sem escape: nem o `SEGREDO_OK`, nem o `liberar` e o `versionar_apesar` do `kit.json` os soltam. A tela dá o `git rm --cached -f <arquivo>`, que tira do git e deixa no disco; o `-f` é porque o git recusa quando o arquivo mudou no disco depois do `git add`. Avisar a equipe: o próximo `git pull` tira o arquivo dos outros. O commit que só o tira passa, e o merge que traz o do colega também.

**Os limites:**

1. **Arquivos fora da lista.** Código do projeto não é olhado, nem um `CLAUDE.md`, `AGENTS.md`, `.mcp.json` ou `.claude/settings.json` fora da raiz, nem o `opencode.jsonc`.
2. **Sem a trava.** Sem a trava de commit não há parada no commit: o clone em que ninguém a ligou, e o `--no-verify`. Sem `python3`, a trava avisa que não procurou a chave e o commit segue.
3. **Git sem a trava.** O git não chama a trava no cherry-pick, no revert, no rebase e no merge sem conflito.
4. **Conflito resolvido.** O conflito de um cherry-pick, de um rebase ou de um `merge --squash`, ao ser resolvido, cobra também as linhas que chegam do outro lado.
5. **Binário e UTF-16.** Arquivo binário ou em UTF-16 não é lido no commit. No envio do ambiente à parte, ele é recusado.
6. **Chave dentro de outro valor.** Ainda passa a chave dois níveis para dentro de outro valor (`command: --env=API_KEY=...`) e a escrita entre aspas escapadas.
7. **Serviço sem formato conhecido.** A chave de um serviço sem formato conhecido só é achada pelo nome que termina em `password`, `passwd`, `senha`, `pwd`, `token`, `secret`, `api_key`, `apikey` ou `chave` (`SECRET_KEY` passa). Num `.md`, o valor só de letras é tratado como prosa, e passa.
8. **Referência depois de um nome de senha.** Depois de `password`, `passwd`, `senha` ou `pwd`, as referências `os.getenv("X")`, `os.environ["X"]`, `$(openssl ...)` e `${{secrets.X}}` são recusadas como se fossem chave. O escape libera: `SEGREDO_OK="<motivo>" git commit ...`, como no falso achado acima. Depois de `token`, `secret`, `api_key` ou `chave`, só é recusado o valor de 16 caracteres ou mais, como `${{secrets.NOME_DA_VARIAVEL_LONGA}}`; `token = os.environ["X"]` passa.

### 10.2B. `commit-msg` e `pre-push`: o versionamento, se o projeto adotar

| Onde | `spec/_fontes/hooks/commit-msg`, `spec/_fontes/hooks/pre-push` |
|---|---|
| Quando entra | O projeto versiona pelo commit: config do commitlint ou tag `v*`. Sem isso o `pre-push` não se instala, a parte do commitlint no `commit-msg` sai da frente, e a checagem 7D fica `PENDENTE` |
| O que faz | O `commit-msg` recusa cabeçalho fora de Conventional Commits, que é o que a ferramenta de release lê para decidir patch, minor ou major. O `pre-push` recusa push direto para a branch de deploy de commit sem tag `v*`. No push da branch de trabalho (`BRANCH_RELEASE`) ele não recusa: se o topo sobe sem release, calcula a versão pelo `--dry-run` e para o push **uma vez por commit**, dizendo qual sairia; no terminal, pergunta se faz a release agora. No mesmo push roda `verificar-inventario.sh` e `verificar-documentacao.sh`, os que existirem, e avisa se divergem. Sincronizar de novo sobe assim mesmo |
| Como se ativa | O mesmo `core.hooksPath` do `pre-commit`, mais `npm install` e `git config push.followTags true` em todo clone novo. O segundo faz todo `git push` levar a tag anotada — inclusive o do botão de sincronizar do VS Code, que sem ele não leva |
| Escape | `--no-verify`, o do próprio git |
| Harness | `sh spec/_fontes/hooks/versionamento.test.sh` |

Quando o deploy entra por PR ou MR, o `pre-push` só pega o atalho; o caminho real é cobrado no CI,
por um check que o kit traz para as duas plataformas com a mesma lógica: `pecas/ci/release-github.yml`
(GitHub Actions, em `.github/workflows/`) e `pecas/ci/release-gitlab.yml` (job do `.gitlab-ci.yml`). A
lógica mora no arquivo do CI, e não num script da `spec/`, porque a `spec/` não é versionada e o CI
só enxerga o que é. Os dois sinalizam; bloquear o merge pede regra de branch com o check
obrigatório, que é configuração da plataforma.

---

### 10.3. `aviso-fable`: o fable que cai para o opus

O Fable é uma opção do seletor de modelo (`--modelo claude:pleno=fable`), nunca o padrão nem o `--recomendado`: o kit é
público, e quem tem o plano que o oferece o usa. Quem o escolhe sem esse plano vê o subagente parar com `Claude stopped
here because Fable ... now requires usage credits` (erro do tipo `rate_limit`), e o Claude Code não troca de modelo
sozinho. O `aviso-fable` faz a troca, e só ela: o fable vira opus; nenhuma outra escolha do instalador é reescrita.

| Evento | O que o hook faz |
|---|---|
| `PostToolUse` e `PostToolUseFailure` do `Agent`, com o erro do fable | Grava a marca "fable indisponível" desta sessão e põe no contexto: repetir a mesma chamada, que irá ao opus, e o comando que fixa o opus (`npx @bsdesenv/prumo instalar --etapa modelos --modelo claude:<papel>=opus`, com o papel lido do `kit.json`) |
| `SubagentStop` e `StopFailure`, com o erro do fable | Só gravam a marca (o agente em segundo plano falha por notificação, sem o retorno do `Agent`), e só com o texto do erro de API, `API error` incluído: o relatório do subagente que apenas cita a frase não grava |
| `PreToolUse` do `Agent`, com a marca | Se o modelo do subagente é fable, devolve `updatedInput` com `model: opus` e todos os outros campos intactos, mais um aviso de uma linha |

O modelo do subagente é o `model` da chamada, que vence, ou o `model:` do cabeçalho do agente em `.claude/agents/`: o hook
lê a escolha instalada e não conhece nome de agente. Sem a marca, a chamada vai ao fable como a pessoa escolheu: a primeira
falha é que grava a marca. A marca é um arquivo por sessão em `$TMPDIR/claude-aviso-fable/`; `/clear` abre uma sessão nova e
tenta o fable de novo; retomar a mesma sessão depois de contratar o plano mantém o opus até ela acabar. O erro é reconhecido pelo texto (`Fable ... requires usage credits`), porque o tipo `rate_limit` não
separa falta de créditos de limite de uso. O hook roda a `trava-pleno` ao lado e devolve a entrada já composta com a dela,
porque dois hooks do `Agent` rodam em paralelo e, com dois `updatedInput`, vence o que terminar por último, sem fusão. Se a `trava-pleno` barra ou falha (ausente, saída que não lê, mais de 10 s), o hook se cala e não devolve `updatedInput`: devolver a entrada sem o rebaixamento dela a desfaria.

Limites: no OpenCode não há queda em tempo de uso. O seletor oferece o que o `opencode models` lista nesta máquina, e o que
estiver ali é o que a máquina atende. E a sessão principal é do dev (`/model`): a queda cobre os subagentes, e o subagente com `model: inherit` sob uma sessão principal em fable herda o fable sem que o hook o veja. Atualizar o kit
(`atualizar`) preserva a escolha do fable no `kit.json` e nos agentes, e a queda segue valendo.

## 11. Os verificadores estáticos

Sete scripts que não bloqueiam nada. Rodam por comando, seu ou do agente, na checklist e na
auditoria, e três deles também sozinhos: o `aviso-plano` roda o do grafo a cada gravação da
feature, e o `pre-push`, nos projetos que versionam pelo commit, roda o de inventário e o de
documentação. Quatro confrontam um tipo de texto com o disco, o quinto confere o grafo da feature
por dentro, o sexto mede o preâmbulo contra um orçamento de bytes, e o sétimo, o portão de entrega,
junta três deles ao lint e ao formatador num comando só.

| Script | Pergunta que ele faz | Entra quando |
|---|---|---|
| `verificar-inventario.sh` | Os nomes que a skill de inventário cita existem mesmo? | Quase sempre |
| `verificar-documentacao.sh` | O código que esta página de doc ensina mudou depois dela? | Só se houver documentação fora da `spec/` |
| `verificar-comentarios.sh` | Este comentário virou um artigo dentro do código? | Só nas linguagens com `/** */` e `//` |
| `verificar-template.sh` | Esta expressão de template só funciona no script, e não na tela? | Só se o front tiver template declarativo |
| `verificar-plano.sh` | O grafo da feature tem ciclo, arquivo com dois donos, contrato sem dono ou AC descoberto? | Sempre que houver `spec/features/` com bloco `plano` |
| `verificar-preambulo.sh` | O que o agente carrega em toda chamada passou do orçamento de bytes? | Sempre: vem pelo `atualizar.py` e entra no portão |
| `verificar-entrega.sh` | O lint, o formatador, o inventário, a documentação e o preâmbulo estão em ordem, de uma vez? | Quase sempre |

Rodar é simples:

```bash
sh spec/_fontes/verificar-inventario.sh     # sai 1 se achar citação sem lastro
sh spec/_fontes/verificar-plano.sh          # valida o grafo de execução em spec/features/
sh spec/_fontes/verificar.test.sh           # roda as fixtures dos verificadores, incluindo as do grafo
sh spec/_fontes/verificar-entrega.sh        # o fim da tarefa num comando só
sh spec/_fontes/verificar-entrega.test.sh   # o mecanismo do portão, em repositório temporário
```

### O portão de entrega

Rodar cada verificação à mão no fim da tarefa custa de três a cinco idas ao servidor, uma por
comando, com o contexto no maior tamanho. O `verificar-entrega.sh` roda as que o projeto tem num
comando só:

| Etapa | O que roda | Quando falha |
|---|---|---|
| Lint do front | O lint do projeto, só nos arquivos alterados e novos que caem nas pastas e extensões declaradas | O lint sai com erro |
| Formatador do back | O formatador do projeto, só nos arquivos alterados e novos que caem nas pastas e extensões declaradas | Só se o próprio formatador sair com erro: reescrever o arquivo não é falha, e o portão diz quais corrigiu |
| Inventário | `verificar-inventario.sh` | O verificador sai com erro |
| Documentação | `verificar-documentacao.sh` | O verificador sai com erro |
| Preâmbulo | `verificar-preambulo.sh` | Um orçamento estourou, ou skill ou comando tem `model:`. Os orçamentos e o que entra na soma estão em [O cache de contexto](#o-cache-de-contexto) |

Ele roda **todas** as etapas, sem parar na primeira falha (parar devolveria a ida ao servidor que
ele existe para tirar), imprime só a que falhou (`FALHA  <etapa> (saiu N)`, com o que ela disse) e
fecha com `entrega verde` ou `entrega vermelha`. A suíte de testes e os verificadores de comentário
e de template ficam de fora.

O que é do projeto são seis variáveis no topo do arquivo: `LINT`, `LINT_PASTAS`, `LINT_EXTENSOES`,
`FORMATADOR`, `FORMATADOR_PASTAS` e `FORMATADOR_EXTENSOES`. Vazia, a variável desliga a etapa de
propósito, menos `FORMATADOR_PASTAS`: vazia, ela tira o filtro e o formatador recebe os arquivos de
todas as pastas, as fixtures dos verificadores incluídas, que ele reescreveria. Com o marcador
`<...>` do kit ainda dentro, o portão sai vermelho antes de rodar qualquer coisa, dizendo qual
falta, porque esquecer de preencher não pode virar etapa pulada.

### A regra que vale para toda régua nova

**Régua nova nasce com fixture nos dois sentidos.** Para os verificadores de documentação, de
comentários e de template existe uma pasta em `fixtures/` com arquivos `reprova-*` (que **devem**
ser reprovados) e `passa-*` (que **devem** passar). O `verificar.test.sh` roda todas e confere.
O portão tem harness próprio, o `verificar-entrega.test.sh`: roda num repositório temporário, com
as etapas trocadas por stubs, e prova o mecanismo (o que o portão pega e o que deixa passar), não
que as pastas e os comandos preenchidos são os do projeto. Isso só se prova rodando o portão de
verdade.

Por que os dois sentidos: uma régua que só testa o que pega vira alarme falso e acaba desligada;
uma que só testa o que ignora deixa de pegar e vira decoração. No projeto de origem, os dois
primeiros verificadores nasceram sem fixture e precisaram de quatro correções no mesmo dia.

### Por que "peça sem alvo não se instala"

Um verificador que não tem o que verificar não reprova nada e **dá sensação de cobertura**. Isso é
pior que a ausência declarada: você acha que está protegido e não está. A mesma lógica vale para
skill que descreve um procedimento impossível e para checagem de auditoria sobre pasta que não
existe. Quando a peça não se aplica, a resposta certa é "não se aplica", dito em três palavras.

---

## 12. A auditoria `spec-analyze`

É uma skill instalada em `.claude/skills/spec-analyze/`, e você a chama quando quer saber se a
`spec/` ainda é verdade:

- antes de fechar uma feature;
- ao voltar a um projeto parado;
- quando desconfiar que a documentação envelheceu.

Ela roda uma bateria de checagens de shell — de verdade, executando os comandos, nunca respondendo
de memória — comparando a `spec/` com duas coisas: **o código que existe** e **ela mesma**.

Exemplos do que ela pega:

| Checagem | O que acha |
|---|---|
| Entidades | Uma tabela no banco que o `produto.md` não menciona |
| Rotas e módulos | Uma tela que existe e não está listada em lugar nenhum |
| Inventário | Um nome listado que não existe mais no disco |
| Perguntas | Uma pergunta marcada como aberta que já foi respondida há meses |
| Backup | Se o `backup.sh` rodou recentemente |
| Documentação | Página de doc mais velha que o código que ela cobre |

**Ela só reporta. Nunca corrige.** Uma auditoria que edita sozinha destrói a única garantia que a
`spec/` oferece, que é ter passado por aprovação humana. Toda divergência vira o ciclo de sempre:
detectar, perguntar, obter aprovação, atualizar.

Diferença para o `commit-msg`: o hook confere se o **doc certo** acompanhou o commit e pega
esquecimento grosseiro; a auditoria compara **conteúdo** e pega o que passa por baixo dele.

---

## 13. Custo: por que cada conversa custa dinheiro

Esta é a parte do kit que mais se paga, e a que menos se parece com engenharia.

### O mecanismo, em três frases

1. Cada vez que o agente fala com o servidor, **todo o contexto é lido de novo** — a conversa
   inteira, os arquivos que ele abriu, as instruções.
2. O contexto **só cresce** durante a sessão.
3. Logo, a conta tem três partes: o contexto relido a cada ida, o que se grava de novo no cache e
   a saída. A releitura é o **número de idas ao servidor multiplicado pelo tamanho do contexto**, e
   cresce com o **quadrado** do número de chamadas. Quanto cada parte pesa muda com o jeito de
   trabalhar, como mostram as duas medições abaixo.

### Os números que sustentam isso

Medição real de 01/09/2026, antes das regras abaixo, sobre 64 sessões de 20 dias úteis do projeto
de origem, lendo os campos de uso de cada chamada — não estimativa:

| Medida | Valor |
|---|---|
| Contexto lido | 3,47 bilhões de tokens, em 14.248 chamadas |
| Contexto médio por chamada | 243k (pico de 766k) |
| Respostas que usaram **uma só** ferramenta | 92,5% |
| Parte da conta que é releitura | 78% |
| Custo equivalente | ≈ US$ 2.082 |

Uma única sessão de 1.034 chamadas custou 12,8% do gasto de 20 dias.

**O regime mudou em 07/10/2026.** Com as regras abaixo, os limites mecânicos (auto-compact perto de
200k, saída de `Bash` cortada em 15000 caracteres, embutidos negados) e a delegação por subagente,
a mesma conta ficou assim:

| Medida | 01/09/2026 | 07/10/2026 |
|---|---|---|
| Custo por chamada | referência | 2,7× menor |
| Contexto médio por chamada | 243k | 70k |
| Releitura de contexto | 78% da conta | 36% |
| Gravação de cache | não separada | 29% |
| Saída | 12% | 35% |

Em 07/10 a gravação está contada a 1,25×. O medidor cobra a gravação de cache de 1 hora a 2×, e com
isso a linha `COMPOSICAO DO CUSTO` mostra 22% de releitura, 40% de gravação e 38% de saída. Com a
sessão curta, a conta deixou de ser quase toda releitura. Três achados reescreveram a regra 7 e
encurtaram o resto:

- **O preâmbulo virou a peça maior.** 45,7k na primeira chamada da sessão principal (mediana, linha
  `PREAMBULO`), pagos em toda chamada e gravados de novo em toda sessão e em todo subagente. Por isso
  o `CLAUDE.md` guarda só o que muda decisão: no projeto de origem foi de 18 para 13 KB, uns 1,4k
  tokens a menos por chamada, em todo agente. A tabela de travas e a medição moram no
  `AMBIENTE-IA.md`, seções 3.7 e 3.10.
- **A saída é quase toda raciocínio.** Na sessão principal, 8,5M tokens gravados contra 2,5M
  escritos. A alavanca é o esforço da sessão, não o tamanho da resposta: `high` como padrão, `xhigh`
  para plano, arquitetura e debug não óbvio.
- **O transcript de subagente grava o `usage` parcial do streaming.** No modelo médio, 4,4k tokens
  de saída gravados contra ~69k escritos. O medidor conta a saída de cada resposta pelo maior entre
  o gravado e o escrito, a 3,6 caracteres por token, e a linha `SAIDA` separa a saída por agente.

### As sete regras, em ordem de impacto

Elas ficam na seção **Operação barata** do `CLAUDE.md` (modelo em
[`pecas/spec/templates/operacao-barata.md`](../pecas/spec/templates/operacao-barata.md)), e não numa skill, porque
regra que decide **como** cada chamada é feita precisa estar carregada antes da primeira chamada.

1. **Lote.** Comandos que não dependem um do outro vão na mesma resposta. Três `grep` e um `cat`
   que não se esperam são **uma** ida ao servidor, não quatro.
2. **Uma tarefa, uma sessão.** Terminou, `/clear`. Seis sessões curtas custam um quarto de uma
   longa fazendo o mesmo trabalho.
3. **Só o que vai ser lido.** `sed -n '120,190p'` em vez de abrir o arquivo inteiro; `--stat` antes
   do diff completo. É a maior fatia isolada do contexto. Leitura de mais de 8 KB na sessão principal é
   do `levantamento`.
4. **Um blob por vez.** O conteúdo de um arquivo entra no contexto uma vez só. Nada de reler o
   arquivo depois de editar para conferir.
5. **Orçamento de tela.** Roteiro de tela é do `navegador`. Um screenshot por verificação, e só
   quando o que se quer ver é visual. Cada um pesa ~1,4k tokens **e fica no contexto até o fim da
   sessão**.
6. **Delegar é o padrão.** A sessão principal decide e confere: tela vai para o `navegador`, leitura
   e contagem para o `levantamento`, edição fechada para o `mecanico`, julgamento local para o
   `pleno`. Os embutidos `Explore`, `Plan`, `general-purpose` e `claude` herdam o modelo caro e
   ficam negados.
7. **O preâmbulo pesa.** Toda chamada paga o preâmbulo inteiro, e toda sessão nova o grava de novo.
   O `CLAUDE.md` entra em todo agente, então guarda só o que muda decisão: o que não muda mora na
   `spec/`. As ferramentas dos MCPs entram adiadas, só pelo nome, e desligá-los quase nunca
   compensa: medir antes com `medir-mcp.py`.

### Os três medidores

| Medidor | Comando | Responde |
|---|---|---|
| Rodapé de sessão | automático, a cada turno | Quanto contexto esta sessão já tem, quanto custou e até quando o cache vale. Verde até 150k, amarelo até 300k, **vermelho acima** (com a janela de compactação definida, 60% e 80% dela) — vermelho quer dizer limpar antes da próxima tarefa. Os segmentos de custo e de cache estão em [O cache de contexto](#o-cache-de-contexto) |
| Consumo | `python3 .claude/medir-consumo.py --dias 14` | Quanto foi gasto de verdade, lendo os transcripts das sessões, comparado com a linha de base. As linhas que ele imprime estão logo abaixo |
| Preâmbulo de MCP | `python3 .claude/medir-mcp.py` | Quanto cada servidor MCP cobra em **toda** chamada, faça ele algo ou não |

O `medir-consumo.py` tem uma opção e um código de saída próprios. `--sessao ID` mede só a sessão cujo id
começa por `ID`, e os subagentes dela, o aninhado incluído; não traz o `DELTA`, o bloco `QUALIDADE` nem
`--gravar-baseline`, que são da janela. Quando algum modelo fica sem preço, o relatório sai inteiro, a
linha do custo diz `sem preço` e o modelo, e o código de saída é 3 (0 medido, 2 uso errado). O
`ligar-no-kit.py --conferir` reprova sem a tabela de preço.

O que o `medir-consumo.py` imprime, além do total:

- `COMPOSICAO DO CUSTO`: releitura, gravação e saída;
- `SAIDA`: a saída separada por agente, a principal e cada tipo de subagente;
- `PREAMBULO`: o fixo da primeira chamada de cada transcript;
- `CONTEXTO por agente`: média e p90 do contexto, transcripts e chamadas por transcript, a
  principal e cada tipo de subagente;
- `TAXA DE ACERTO do cache`, `REGRAVACOES inteiras` e `TTL recomendado`, explicadas em
  [O cache de contexto](#o-cache-de-contexto);
- `RACIOCINIO`, `GRAVACAO`, `ERROS` e `CUSTO POR ENTREGA`, que abrem a conta pelo que decide: o
  raciocínio da sessão principal por esforço, a regravação de cache por causa, o erro por classe e
  o custo por commit de entrega;
- `RETRABALHO por executor`, onde o projeto tem grafo: a entrega `feat` ou `refactor` que um `fix`
  dos 14 dias seguintes tocou conta para o executor da tarefa que o commit cita (`T-NNN`), lido no
  `executor:` de `spec/features/`. Tarefas de executores diferentes dão "misto", tarefa que o grafo
  não tem dá "fora do grafo", e commit sem tarefa dá "sem tarefa". A linha fecha com a fração de
  entregas que citam tarefa, e a linha de base guarda essa fração e a volta do `mecanico`, do
  `pleno` e da sessão. É ela que diz se o degrau barato volta mais que os outros;
- `SKILLS`: as cargas pela ferramenta Skill, com o total, a divisão entre principal e subagentes e, por skill, a mesma divisão;
- `LOTE`: a fração de respostas com uma só ferramenta, com a meta de menos de 60% (chamadas independentes vão na mesma resposta) e a distribuição por número de ferramentas;
- `DELEGACAO`: a fração das chamadas que foram para subagente, com a meta de 50% no Claude Code e sem meta nos outros runtimes, onde a sessão já roda no modelo barato;
- `PESSOA`: quantas mensagens a pessoa escreveu, quantas vieram logo depois de limite ou erro, e quantas perguntas o
  assistente fez. Mensagem de subagente, de gancho, de outra sessão e de `claude -p` não conta. No OpenCode a conta é
  a mesma. É ela que diz se a espera do limite acabou com os "continue";
- a comparação com a linha de base (`DELTA`), que guarda também a saída média e os modelos sem
  preço (`sem_preco`). Modelo fora do `.claude/precos.json` entra com custo zero, e a variação do
  custo sairia como melhora falsa, ou como piora falsa quando o preço chega depois. Por isso, com
  modelo sem preço numa das pontas, as métricas que saem do preço (custo por chamada e por
  entrega, composição, regravação, raciocínio, gravação a 1 h, compactações, maior sessão no custo)
  deixam o `DELTA`, e `custo nao comparavel: N modelos sem preco` entra no lugar delas. A base
  gravada antes do campo conta como sem preço quando tem custo zero com chamadas, e aí o texto é
  `linha de base gravada sem preco`. Ela não gera erro nem pede regravação: o custo volta a se
  comparar na próxima regravação do ciclo normal (skill `consumo`, seção 5). O resto do `DELTA`
  continua;
- com `--dias`, o `RETRABALHO antes do kit`: o retrabalho da janela de mesmo tamanho que termina no
  commit do kit, tirado de `--kit COMMIT` ou da primeira linha de `.claude/consumo-kit` (dado do
  projeto, que a atualização do kit não sobrescreve). Sem os dois, a linha não sai.

Por que a medição importa mais que a regra: **regra de economia sem número na tela envelhece em
duas semanas.** No projeto de origem, sessões chegando a 766k passaram vinte dias sem ninguém
perceber, porque o sintoma não aparece em log — aparece na fatura.

A regra do lote tem, além do número, um aviso dentro da sessão. Lida em todo turno, ela não pegou:
96,3% das respostas seguiam com uma ferramenta só. Lote não deixa nada no disco para verificador
conferir, então a única trava possível é o hook `PostToolBatch` do Claude Code, que dispara uma
vez por resposta: `.claude/hooks/aviso-lote.py` conta as respostas seguidas com uma chamada e, a
cada cinco, põe uma linha no contexto. Avisa e nunca bloqueia, porque resposta de uma chamada é
legítima quando a próxima depende do resultado. No OpenCode não existe: o plugin não recebe o id
da resposta, e agrupar chamada por tempo erraria.

Três outros avisos completam o controle de contexto: `.claude/hooks/aviso-contexto.py` fala com o usuário no `Stop`, ao fim da resposta, em uma linha e uma vez por situação: plano aprovado, plano novo, plano concluído, conversa grande, pausa ou troca de modelo que releu a conversa (a conta está em [O cache de contexto](#o-cache-de-contexto)), porque é ali que ele escolhe o próximo pedido. Logo depois, em toda resposta, vem a linha do cache: até que horas ele vale e quanto custa reler o contexto depois disso. O rodapé mostra o vencimento que o Claude Code informa; a linha do aviso o estima pelo transcript e pode diferir dele em segundos. No `UserPromptSubmit`, só manda o modelo delegar a leitura,
porque o aviso ao usuário com a tarefa já rodando chegava tarde demais para mudar algo. E
`.claude/hooks/aviso-delegacao.py` dispara em `PreToolUse` quando a sessão principal usa o Chrome
— padrão é o subagente `navegador` com roteiro fechado. O terceiro,
`.claude/hooks/aviso-leitura.py`, monitora resultado de `Bash` e `Read` acima de 8 KB na sessão
principal e sugere delegar para `levantamento`.

O consumo também se vigia sozinho. O `.claude/hooks/aviso-consumo.py` roda ao abrir a sessão, uma vez por dia, e espera a instalação terminar: mede pelo `medir-consumo.py` e compara com a linha de base. A cada 7 dias, ou antes quando custo por chamada, contexto, saída, preâmbulo, erros por chamada ou retrabalho medido pelo git pioram além dos limiares do topo do script, ele lança o `pleno` em segundo plano pela skill `consumo`. Custo que não se compara (modelo sem preço numa das pontas) não conta como "sem piora": o vigia ficaria cego justamente quando a medida quebrou. Ele entra como `custo não comparável`, antes das outras pioras e no lugar da régua do custo, e o parecer começa pela tabela de preço. A tabela tem também um sinal próprio, que não espera as 100 chamadas: se ela falta, passou de 30 dias do `conferido_em` ou não tem um modelo usado nos últimos 7 dias, o hook lança o `pleno` só para conferi-la na página do provedor, pela seção 0 da skill `consumo`. A conferência que não resolve (página fora do ar, modelo que ela não traz) só volta depois de 7 dias, e quando a análise vence no mesmo dia sai um lançamento só. O medidor abre a saída com a linha `PRECOS` enquanto a tabela estiver a conferir. O parecer confere se as melhorias anteriores funcionaram e propõe até cinco novas, cada uma com evidência, mudança, economia, risco à qualidade e o indicador que mostra se a qualidade piorou. Economia que piora erros ou retrabalho é recusada, e nada muda sem aprovação.

O degrau do executor tem trava, e não aviso: a `trava-pleno`, descrita na
[seção 9](#a-escada-quem-chama-quem) junto com a escada que ela segura.

### O cache de contexto

Este é o único capítulo sobre o assunto: os outros documentos do kit apontam para cá e não repetem
a conta. O servidor guarda o começo da conversa (o prefixo) por um tempo. Chamada que repete o
prefixo paga **leitura**, a fração mais barata do preço de entrada. Prefixo novo, ou que venceu,
paga **gravação**, mais cara que a entrada. Mexer no prefixo inteiro regrava tudo o que vem depois
do ponto mexido.

**As quatro camadas, da mais estável para a mais volátil**

| Camada | Entra | O que o kit instala | Regra |
|---|---|---|---|
| 0. Runtime | Em toda chamada; fixa ao abrir a sessão | `settings.json`, `.mcp.json`, `opencode.json` | Nada muda no meio; MCP mínimo, com tool search; nada desliga o cache |
| 1. Preâmbulo | Em toda chamada | `CLAUDE.md` e `AGENTS.md`, agentes, descrições de skill, índice da memória | Só o que muda decisão em toda chamada; orçamento de bytes; skill sem `model:` |
| 2. Sob demanda | Quando é lido, anexado ao fim | `spec/*.md`, corpo das skills, `docs/`, `references/` | Ponteiro na camada 1, conteúdo aqui; lido uma vez |
| 3. Volátil | Anexado como mensagem | Saída de hook, medição, data, estado | Só anexa; curto; vai ao humano por `systemMessage` quando o modelo não precisa |

Onde mora cada regra nova: a que vale no momento de uma decisão vira aviso de hook naquele momento
(camada 3); a que o humano executa vira texto aqui; a camada 1 só cresce com o que muda decisão em
toda chamada. Cache não entra na `spec/` do produto: ele muda com o runtime, e o produto não.

**O TTL, por balde**

O TTL é o tempo que o servidor guarda o prefixo: 5 min ou 1 h. Quem escolhe é o Claude Code, por
balde: a conversa principal tem pausa humana e costuma sair com 1 h, o subagente roda sem pausa e
costuma sair com 5 min. O kit **não** grava `promptCacheTtl` nem `subagentPromptCacheTtl`. A
gravação de 1 h custa mais que a de 5 min (os multiplicadores estão no topo do `.claude/precos.json`).
Com C tokens de contexto e n tokens novos gravados por turno, 1 h compensa quando há uma pausa de 5 a
60 min a cada 1,6 × C ÷ n turnos, ou menos. A linha `TTL recomendado` do medidor faz essa conta,
uma para a principal e uma por tipo de subagente com 100 turnos ou mais, e é conta, não ordem: mudar o
TTL é decisão sua. O da principal fica no seu `settings.json`; o de um tipo, no cabeçalho do agente
(`experimental:` com `cacheTtl: 1h`, do Claude Code 2.1.248 em diante). Se a espera é de teste ou portão acima de 5 minutos, encurte-o
primeiro: sem a espera, 1 h só custa mais. O TTL que a linha do cache do `aviso-contexto` usa é o da última gravação da conversa principal.

**O que quebra o cache**

| O que acontece | Regrava | Como evitar |
|---|---|---|
| Pausa acima do TTL | O contexto inteiro | `/clear` antes de parar, ou voltar antes de vencer; o aviso de pausa diz quanto custa |
| Trocar de modelo no meio da sessão | O contexto inteiro, no modelo novo | Escolher ao abrir a sessão |
| `/compact` | O contexto inteiro, e o contexto do projeto também | Só em pausa natural |
| Trocar de versão do Claude Code | O contexto inteiro | Atualizar entre sessões |
| `DISABLE_PROMPT_CACHING` e variantes por modelo, `ENABLE_TOOL_SEARCH=false`, modelo `opusplan` | Cache desligado ou prefixo instável | O `aviso-consumo` avisa ao abrir a sessão |
| Subagente retomado depois de 5 min | O contexto dele | Agente novo com prompt curto |

O que **não** quebra: trocar o esforço no Opus 5.5, no Sonnet 5.5 e no
Haiku 5.5, com chave de API ou assinatura Claude (em Bedrock, Google Cloud, gateway ou com
`CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS`, trocar o esforço regrava como nos outros modelos); `/rewind`; editar o `CLAUDE.md` no meio da sessão (a edição só vale na sessão seguinte).

**O que o kit instala para cada risco** (só no Claude Code; o OpenCode cacheia sozinho, por
prefixo, e o kit lá só garante o `AGENTS.md` pequeno e estável, os agentes sem conteúdo volátil e o
MCP mínimo)

| Peça | O que faz |
|---|---|
| `.claude/precos.json` (opcional `custo`) | Tabela única de preço por modelo, com `fonte` e `conferido_em`. Preço muda aqui e em mais nenhum lugar. Busca por ID exato, sem o sufixo de data nem o `[1m]`. Modelo fora da tabela fica sem preço (`SEM PRECO` no medidor, `US$ ?` no rodapé; o aviso de fim de resposta sai sem valor): nunca recebe o preço de um vizinho. O Haiku 5.5 tem uma faixa de preço acima de 100k tokens de prompt. Formato, em US$ por milhão de tokens: `{"fonte": "<url>", "conferido_em": "AAAA-MM-DD", "gravacao": {"5m": 1.25, "1h": 2.0}, "modelos": {"<id>": {"entrada": 0, "saida": 0, "leitura": 0}}}`, e a faixa é `"acima_de": <tokens>` com um bloco `"acima"` de mesmo formato. Escrever e manter a tabela é do agente (skill `consumo`, seção 0), e o `aviso-consumo` lança a conferência quando o arquivo falta, não se lê ou não tem modelo, e quando vence (30 dias) |
| `.claude/tabela_precos.py` (`requer: ["custo", "rodape"]`: entra enquanto um dos dois opcionais não estiver desligado) | Leitura única do `precos.json`, usada pelo `aviso-contexto`, pelo `medir-consumo` e pela `statusline`. Não tem preço: a tabela é do projeto. Arquivo ausente ou com defeito vira tabela vazia, sem derrubar quem a lê |
| `.claude/estado_projeto.py` (opcional `custo`) | Leitura única do estado do projeto: a instalação pela metade, que cala o `aviso-contexto` e o sinal do `aviso-consumo`, e se há plano em aberto, que o `aviso-contexto` consulta antes de citar plano (só o cabeçalho de cada um) |
| `aviso-consumo` (`SessionStart`) | Lê `~/.claude/settings.json`, `.claude/settings.json`, `.claude/settings.local.json` e o ambiente. Com cache desligado, tool search desligado ou `opusplan`, põe uma linha para o humano, só em `systemMessage`. Configuração limpa: nada |
| `aviso-contexto` (`Stop`) | Diz quanto custa voltar de uma pausa maior que o tempo do cache (5 minutos ou 1 hora, pela última chamada que gravou cache), pelo `precos.json`; sem preço, diz só o que fazer. Toda resposta termina com a linha do cache, em linguagem simples: `Cache ativo até 14:32. Depois desse horário, use /clear: outra mensagem faria o agente reler todo o contexto (150 mil tokens, ~US$ 1,48).` (sem preço, `(150 mil tokens).`). O horário é o início do último pedido ao modelo mais o tempo do cache, no fuso da máquina: conta do início, e não da gravação da resposta, porque o tempo de geração já gasta o cache. O `Stop` não traz o vencimento que o Claude Code sabe (só o rodapé o recebe, no campo `prompt_cache`), então o horário é estimado pelo transcript e pode diferir em segundos do rodapé. Sem horário no transcript ou sem nenhum cache na conversa, a linha não sai. Quando as últimas 50 chamadas principais distintas (por `message.id`) estão todas em esforço `max`, a saída termina com `Esforço max há N respostas: /effort high se a decisão de rumo acabou.` (N cresce a cada chamada distinta; chamada sem o campo `effort` herda o último conhecido, como o rodapé; sai também sem cache). A frase só avisa, não troca o esforço Com a instalação pela metade (há `spec/_fontes/kit.json` e ainda falta `spec/produto.md`), o hook não diz nada, nem no pedido nem no fim da resposta. A conversa que começa pela frase do instalador (`continue a instalação do prumo`, também sem o nome ou com a pasta do kit, a completa, ou as publicadas até a 1.6.2) fica sem aviso até o fim, mesmo depois de a `spec/produto.md` ser escrita. As frases só mandam retomar pelo plano quando há um em aberto em `docs/plans/` ou `spec/features/` (rascunho, proposto, pronta, aprovado ou em-implementacao; `README.md` não conta); sem ele, pedem o `/clear` sem citar plano. |
| `statusline` | Custo de `cost.total_cost_usd`, contexto de `context_window.current_usage` e o segmento `cache 91% até 14:32`, ou `cache frio` em amarelo quando venceu. O campo `prompt_cache` exige Claude Code 2.1.251 ou mais novo; sem ele, cai no cálculo pelo `precos.json`. Depois de `/compact`, o contexto fica zerado até a próxima chamada |
| `medir-consumo` | Taxa de acerto da principal e dos subagentes, por dia; as dez regravações mais caras com causa e prova; `TTL recomendado` da principal e por tipo de subagente (abaixo) |
| `verificar-preambulo.sh` (etapa `PREAMBULO` do portão) | Orçamento da camada 1: `CLAUDE.md` mais `@imports` (fora de crase e de bloco cercado), `AGENTS.md` quando não é link, `description` de agente, skill e comando, corpo de agente (10240 bytes cada, porque o `etapa` tem 9,7 KB); `model:` em skill ou comando reprova. Os orçamentos são variáveis de ambiente no topo do script |

Fora do Claude Code, quem faz esse papel é o `aviso-cache` do OpenCode: um toast de 15 s no fim de cada resposta, com o horário de vencimento só nos modelos Claude e, nos outros provedores, quanto do contexto veio do cache e o que custa se ele cair (seção 10).

**O que o medidor diz do cache**

- `TAXA DE ACERTO do cache` e `TAXA DE ACERTO por dia`: leitura ÷ (leitura + gravação + entrada sem
  cache). Alerta quando a principal fica abaixo de 90% com pelo menos 100 chamadas na janela do
  `--dias`; por dia, só conta dia com 20 chamadas ou mais. Para subagente a taxa é informativa.
- `REGRAVACOES inteiras`: as dez mais caras, cada uma com a causa e a prova. Causas, em ordem de
  precedência: compactação, pequena, pausa (vence a troca que veio junto), troca de modelo, troca de
  versão, sem horário, desconhecida.
- `TTL recomendado <principal ou tipo de subagente>`: a conta de cima. A do tipo termina com
  `em uso: 1 h em N% da gravação`, que diz se o ajuste pegou.
- A linha de base ganha `acerto_principal` e `acerto_subagentes`. Base gravada antes dessa versão
  não tem os campos: regravar depois de atualizar o kit.

**Regras de sessão** (são do humano; por isso moram aqui e não no preâmbulo)

1. Modelo e esforço se escolhem ao abrir a sessão.
2. Para um modelo mais barato numa parte do trabalho, abra um subagente novo, e não use `/model`.
   Fork só quando a tarefa precisa do contexto do pai: ele lê o cache do pai, mas roda no modelo do pai.
3. `/clear` entre tarefas; `/compact` só em pausa natural.
4. Kit, MCP, plugin e Claude Code se atualizam entre sessões.
5. Subagente parado há mais de 5 min está frio: um agente novo com prompt curto costuma sair mais barato.
6. N agentes iguais lançados juntos gravam N vezes o mesmo prefixo. Só pesa no `pleno` ou no Opus,
   com prompt grande.
7. No TTL de 1 h, o Claude Code pode compactar sozinho uma conversa longa parada (`idleCompaction`);
   o aviso de pausa mostra quanto custa voltar.

### A espera do limite de uso

Quando o limite de 5 horas chega no meio do trabalho, a sessão do Claude Code espera a hora de liberar e
retoma sozinha. Ninguém precisa voltar para escrever "continue". O pedido de parar funciona durante a espera.
Vale só no Claude Code: no OpenCode nada muda.

São três chaves no `env` do `.claude/settings.json`, sempre juntas:

| Chave | Valor | O que faz |
|---|---|---|
| `CLAUDE_CODE_RETRY_WATCHDOG` | `"1"` | Liga a espera |
| `CLAUDE_CODE_RETRY_WATCHDOG_MAX_USAGE_LIMIT_WAIT_MS` | `"19800000"` | O teto, de 5h30. O que só libera depois disso para a sessão na hora, em geral o limite da semana; o que libera antes, de qualquer tipo, ela espera |
| `CLAUDE_CODE_RETRY_WATCHDOG_USAGE_LIMIT_RECHECK_MS` | `"600000"` | Confere de novo a cada 10 minutos, para voltar antes se o limite cair |

**Para desligar,** ponha `"CLAUDE_CODE_RETRY_WATCHDOG": "0"` no `env` do `.claude/settings.json`, e vale para todo o
projeto, ou no do `.claude/settings.local.json`, e vale só para você. Apagar a chave não desliga, porque a
atualização a repõe. A atualização só põe a chave que falta: a que o projeto já tem, com qualquer valor, fica. O
`remover` tira as três, e deixa a que você mudou.

**O que saber antes:**

- A espera gasta a janela nova assim que ela abre, sem você por perto.
- As chaves valem também para queda de servidor e de rede: a sessão insiste mais, em vez de parar com erro.
- Um robô de CI que usa o `.claude/` do projeto também espera, até 5h30. Para ele não esperar, ponha
  `"0"` no `.claude/settings.local.json` dele, ou passe por `--settings`. A variável de ambiente do processo
  não desliga.
- O teto existe desde o Claude Code 2.1.301. Da 2.1.186 à 2.1.300, a espera não tem teto, e o limite da semana
  prende a sessão até alguém mandar parar.
- A conferência a cada 10 minutos ainda não foi vista num limite de verdade.

### O que **não** funciona (já foi tentado)

- **Enxugar o `CLAUDE.md` antes de encurtar as sessões.** Com o contexto médio em 243k, o preâmbulo
  fixo era 35k, e cortar 1 KB devolvia 0,1% da conta. Com as sessões curtas (70k), o preâmbulo
  virou a peça maior e enxugar passou a pagar. A ordem importa: primeiro a sessão curta, depois o
  arquivo curto, tirando o que não muda decisão, nunca a regra.
- **Pedir "seja conciso".** Em 01/09 a saída era 12% da conta; em 07/10, 35%, e quase toda
  raciocínio, que o texto da resposta não mostra. A alavanca é o esforço da sessão, não o tamanho
  da resposta.
- **Desligar MCP para economizar.** Parece óbvio e quase nunca vale: no projeto de origem os três
  servidores somavam 10,2k de um preâmbulo de 35k a 208k, e em 07/10/2026 as ferramentas dos MCPs
  já entravam adiadas, só pelo nome. Meça com `medir-mcp.py` **antes**.
- **Negar ferramenta embutida ou skill no `permissions.deny` para encurtar o preâmbulo.** Testado
  em 07/10/2026: ferramenta embutida e `Skill(...)` negadas continuam na lista que o modelo recebe.
  Saem dela só o `Agent(...)` e o servidor MCP negado inteiro (`mcp__<servidor>`), e este encurta
  de fato: conector sem uso leva junto ferramentas que entram com o schema inteiro.

---

## 14. Manter a `spec/` verdadeira

Uma spec desatualizada é pior que nenhuma. Por isso a skill `spec` termina toda tarefa percorrendo
duas listas de gatilhos — e a segunda é a que sempre escapa.

**Gatilhos de contradição** — a tarefa tornou falso algo que a spec afirma:

- contradiz algo em `produto.md`, `regras.md` ou `convencoes.md`;
- responde uma pergunta que estava aberta em `estado.md`;
- confirma ou invalida uma suposição registrada;
- muda o sentido de um termo do `glossario.md`.

**Gatilhos de omissão** — a tarefa criou algo que a spec não descreve:

| Criou | Atualizar |
|---|---|
| Entidade, tabela ou coluna nova | `produto.md`, e o inventário |
| Módulo, tela, rota ou endpoint novo | `produto.md` |
| Perfil ou permissão nova | `produto.md` e `regras.md` |
| Termo de domínio novo | `glossario.md` |
| Comando novo de build, lint ou teste | `convencoes.md` |
| Decisão que sobreviva à tarefa | `estado.md` |

**Omissão é tão grave quanto contradição.** Uma spec que descreve 8 entidades num sistema que tem 9
não está incompleta: está **errada**, porque afirma implicitamente que são 8.

A pergunta que pega o que escapa: *"o que existe no sistema depois desta tarefa que não existia
antes, e a `spec/` não menciona?"*

E o ciclo é sempre o mesmo: **detectar, perguntar, obter aprovação, atualizar.** O agente nunca
atualiza a `spec/` por conta própria, e nunca deixa de atualizar depois de aprovado.

---

## 15. Template contra instância (a regra que evita o desastre)

A fronteira do kit não é *genérico contra específico*. É **template contra instância**.

- **Template** é o esqueleto que mora aqui no kit, com lacunas escritas como `<ASSIM>`.
- **Instância** é o mesmo arquivo já preenchido com a realidade de um projeto.

| No kit | No projeto |
|---|---|
| `pecas/spec/templates/produto.md` | `spec/produto.md` |
| `pecas/spec/templates/review.md` | `spec/_fontes/review.md` |
| `pecas/spec/templates/convencoes-processo.md` | `spec/convencoes-processo.md` |
| `pecas/spec/templates/inventario.md` | `.claude/skills/<projeto>/SKILL.md` mais `references/backend.md` e `references/frontend.md` |
| `pecas/claude/agents/mecanico.md` `pleno.md` `levantamento.md` e `navegador.md` (condicional: só com MCP de navegador e skill de QA) | `.claude/agents/`, com o modelo do runtime preenchido |
| `pecas/claude/agents/juiz-forte.md` `juiz-medio.md` | `.claude/agents/`, com o nome do projeto e o modelo de cada juiz preenchidos (o `instalar` grava o do passo de modelos) |
| `verificar-inventario.sh` | `spec/_fontes/verificar-inventario.sh`, com os caminhos do stack |
| `verificar-documentacao.sh` `verificar-comentarios.sh` `verificar-template.sh` | `spec/_fontes/`, com os caminhos, as extensões e os arquivos de menu e de rota do stack |
| `verificar-entrega.sh` | `spec/_fontes/verificar-entrega.sh`, com o lint, as pastas e extensões do front e o formatador do back no bloco do topo |
| `pecas/spec/templates/qa.md` | `.claude/skills/<projeto>-qa/SKILL.md` |
| `pecas/spec/analyze/SKILL.md` com marcador | `.claude/skills/spec-analyze/` com os comandos do projeto |
| `pecas/memory/spec-e-a-fonte-de-verdade.md` | `~/.claude/projects/<slug>/memory/` |
| `pecas/claude/settings.json` com marcador | `.claude/settings.json` resolvido |
| `pecas/claude/guarda.json` com marcador | `.claude/guarda.json`, com os cinco assuntos respondidos pelo `--somar` |
| `pecas/mcp/mcp.json` com lacuna | `.mcp.json` com o caminho real |

Cópia direta, sem instanciação: `pecas/spec/SKILL.md`, `pecas/spec/consumo/SKILL.md`, `pecas/spec/prumo/SKILL.md` (a skill que continua a instalação e a atualização pela frase curta, nos dois assistentes), `instalar-review.sh`, `verificar-plano.sh`, `verificar-preambulo.sh`, `verificar.test.sh`, `verificar-entrega.test.sh` e quatro das cinco memórias (`planos-em-docs-plans`, `executor-nome-modelo-runtime`, `estruturar-resposta-em-passos` e `buscar-o-padrao-antes-de-decidir`), que valem iguais em todo projeto.

**Duas instalam condicionalmente.** `qa.md` só entra se houver MCP de navegador: skill de QA num projeto sem navegador descreve um procedimento impossível, e não instalar é a resposta certa. `inventario.md` entra quase sempre, porque a checagem 3 do `spec-analyze` audita exatamente esse arquivo e sem ele nasce sem alvo; junto dele entra o `verificar-inventario.sh`, que é o que impede o inventário de mentir.

**Os executores não são opcionais.** `pecas/claude/agents/mecanico.md` e `pleno.md` (mais `levantamento.md` e, condicional, `navegador.md`) são os pares do `mecanico`, do `navegador` e do `pleno` do OpenCode; no OpenCode, `navegador.md` também é condicional ao MCP de navegador. Existem porque a tabela de `roteamento.md` nomeia quem executa cada tier (leve, médio e pleno). Sem eles a tabela promete um executor que não existe, e **toda tarefa trivial roda no modelo principal com a pré-leitura inteira carregada**. Isso passou despercebido por semanas em dois projetos: é o defeito mais caro que este kit já produziu, e o mais invisível. Os juízes seguem a mesma regra: `juiz-forte` e `juiz-medio` existem nos dois runtimes, e sem eles o painel que o validador imprime não tem quem julgue.

**Instância nunca se sobrescreve.** É por isso que existem dois roteiros, e é o erro que o
`ATUALIZAR.md` existe para evitar.

### E a contrapartida: quem se acomoda é o kit

Na hora de instalar, **a estrutura do projeto manda**. Convenção de nome, organização de pastas,
jeito de fazer: são os do projeto. O kit chega como hóspede e preenche as lacunas com o que achou
lá. Fora de `spec/`, `.claude/` e `docs/plans/`, que são o contrato do próprio ambiente, nenhum
caminho do kit é obrigatório.

Se em algum momento parecer que o projeto é que deveria se mexer para caber no kit, a leitura está
invertida.

---

## 16. Atualizando um projeto que já tem o ambiente

O kit muda com o tempo, e as cópias instaladas nos projetos **não se atualizam sozinhas**. Quem
avisa que há o que trazer é o `aviso-kit`, na abertura da sessão, quando sai versão nova do kit.
Para trazer, o roteiro é o [`ATUALIZAR.md`](../ATUALIZAR.md).

Ele tem sete passos, e a ordem importa:

| Passo | O que faz |
|---|---|
| **1** | **Backup antes de qualquer coisa.** `bash "$K/backup.sh"`, o do kit e não o do projeto, que pode estar com o `CAMADA` vazio e levar só a memória. Nada aqui é versionado, então o tar é o único caminho de volta |
| **2** | Reconhece o projeto de novo e diagnostica: o `atualizar.py` diz o estado de cada cópia direta, e o roteiro lista as instâncias que entraram no kit depois da instalação |
| **3** | `atualizar.py --aplicar`: traz as cópias diretas que ficaram para trás ou que faltam, e nunca toca na que o projeto editou |
| **4** | Porta **à mão** o que é instância, conferindo antes se a seção já existe (projeto atualizado duas vezes não pode ganhar a mesma seção duplicada) |
| **5** | Confere o `AGENTS.md` |
| **6** | Roda tudo: os harness, os verificadores, o portão de entrega, a auditoria |
| **7** | Relata o que mudou e onde está o backup. **Só apague o tar depois que o passo 6 passar inteiro** |

O erro que este roteiro existe para evitar: rodar `cp` do kit por cima de uma instância. Parece
eficiente — são dez arquivos, o `cp` é uma linha, o resultado parece igual. O que se perde é a
auditoria calibrada, a lista de guarda e a `spec/` inteira daquele produto.

### O mecanismo: manifesto, histórico e versão

**O manifesto.** O `maquina.json` lista as cópias diretas: de onde cada uma sai no kit (`origem`),
para onde vai no projeto (`destino`) e cinco marcas. O `sinal` diz o que o projeto precisa ter
para a peça valer (`.claude/`, `.opencode/`, `spec/_fontes/`, e `runtime`, que vale com qualquer
runtime escolhido e marca a trava e as cópias de que ela precisa: `safety-net.sh`, `guarda/`,
`trava-pleno.py`, `settings.json` e `guarda.json`; a `trava-escrita.py` segue `claude`); o `trava` marca,
com `true`, as peças cujo hook barra, com `onFailure: block`; o `grupo` junta as peças que só
funcionam juntas, como um harness e o que ele testa, e que por isso atualizam juntas ou nenhuma; o
`opcional` liga a peça a uma chave do catálogo (`custo`, `release`, `verificar-*` e `navegador`;
seção 16B.5); e o `core` marca trava, validador ou receita, que não aceita adaptação local. O `COMO-REPLICAR` e o `ATUALIZAR` apontam para ele, sem lista própria.

A chave `lacunas_aposentadas` (uma lista) guarda o que uma versão velha do kit deixou no projeto e que o kit não apaga. Cada entrada traz o `marcador` (o texto que ficou no arquivo), os `arquivos` onde procurá-lo, o nome da entrada (`entrada`), a `frase` do aviso e, opcional, o `rotulo` com que o `atualizar` a imprime (o padrão é `servidor`; a `etapa` antiga usa `etapa`, e a `spec-acompanha` antiga usa `gancho`), em que `{destino}`, `{entrada}` e `{marcador}` ficam no lugar dos valores reais. Quando o marcador ainda está num desses arquivos, o `instalar` e o `atualizar` avisam, na categoria `servidor`; o arquivo é do dev, e o kit não o mexe.

**O estado de cada peça sai do histórico, não de uma versão gravada.** O `atualizar.py` compara a
cópia do projeto com todas as versões da origem no git do kit:

| Estado | Quer dizer | O que acontece |
|---|---|---|
| `ok` | Igual à origem atual | Nada |
| `modo` | Igual, mas sem o bit de execução | O `--aplicar` corrige |
| `defasada` | Igual a uma versão antiga da origem | O `--aplicar` troca. Nada se perde: o git do kit guarda a versão que sai |
| `falta` | Não existe, e o sinal vale neste projeto | O `--aplicar` copia |
| `editada` | Diferente de toda versão da origem: alguém a mudou no projeto | No terminal, o `--aplicar` pergunta, peça por peça, se troca pela do kit ou mantém. Sem terminal, mantém e avisa. `--trocar CAMINHO` troca uma, e `--aceitar`, todas |
| `migrar` | Cópia do `pre-commit` com listas próprias, e nada mais fora delas; ou feature com grafo pendente e sem `devs:` | O `--aplicar` leva as listas para o `kit.json` (`git.naoversionar`, `git.liberar`, `git.versionar_apesar`) e troca a cópia pela do kit; na feature, grava `devs: 1` |
| `fora` | O sinal não vale (outro runtime, sem hooks de commit) | Não entra |
| `sobra` | Arquivo numa pasta de cópia direta que a origem não tem mais | A mesma escolha da `editada`: apagar ou manter |

**O kit é soberano nas peças dele.** A cópia intacta se atualiza sozinha. A editada e a sobra só
mudam com o sim de quem atualiza, sem porte à mão, merge nem registro de adaptação. A cópia que sai vai
antes a um `tgz` em `~/backups-ia`, e o caminho sai na tela antes de escrever. No `pre-commit`
trocado, as listas do projeto passam antes ao `kit.json`, também com o resto da cópia editado. A
peça mantida fica desatualizada, a versão gravada não avança, e o grupo dela espera junto. O
`--trocar` e o `--aceitar` já aplicam. Peça com `lacunas` no manifesto que o `--aplicar` escreve e
ainda tem marcador faz o fim mandar dizer ao agente "continue a atualização do prumo". O registro `adaptadas` de versões
antigas é ignorado e sai no `--aplicar`.

**O painel acompanha a atualização.** Com o [painel](#8b-o-painel-o-que-está-acontecendo-no-projeto) ligado, o `--aplicar` troca a cópia dele, em
`.git/prumo/painel`, antes de anotar a versão nova, e pede o redesenho; a falha ao trocar não para a
atualização: sai numa linha no fim, com o comando, e a cópia antiga, que fica, avisa no próprio painel que
parou.

**O `settings.json` é instância, mas o que ele deve ao kit se confere.** Copiado uma vez na
instalação, ele não recebe o que o kit acrescenta depois. O `atualizar.py` cobra dele seis
coisas, todas pelas peças que o projeto tem: o hook do kit ligado no evento certo, o
`"onFailure": "block"` nas travas, o `attribution` vazio, o `allow` dos scripts do kit, as
perguntas do `ask` e a proteção das peças da trava no `deny`. A regra de
`allow` que falta entra, salvo se uma regra do projeto já alcançar o script, até por curinga, como
`Bash(python3:*)`, ou se o projeto o puser no `ask` ou no `deny`. A pergunta do kit que falta
(`Edit(...)` do `.mcp.json`, do `opencode.json`, do `opencode.jsonc` ou de um dos dois `settings`) entra
quando nenhuma regra de `ask` ou de `deny` do projeto a alcança: o `allow` não a dispensa. A proteção que
falta (`Edit(...)` no `deny` para a lista, a pasta `guarda/`, o `safety-net.sh`, os `trava-*.py`, a
`prumo_frente/` e o plugin do OpenCode) entra quando nenhum `deny` do projeto a alcança. Nenhuma regra sai. O `--aplicar` regrava só quando o resto do arquivo fica igual byte a byte. Com formato
próprio, a pendência traz o trecho exato a colar, e não segura a versão.

**O modelo do OpenCode que ficou sem preencher se acerta.** Com `<MODELO_PRINCIPAL>`, `<MODELO_LEVE>`
ou `<MODELO_PLENO>` no `opencode.json` ou num agente de `.opencode/agents/`, o OpenCode não começa.
O `--aplicar` faz o mesmo que a etapa `modelos` do `instalar`, pela mesma função: grava o modelo que
o `kit.json` guarda para o papel, ou tira a linha, e o OpenCode usa o que a pessoa já usa. O modelo
que a pessoa escreveu fica. Só a linha do modelo muda; o `opencode.json` é reescrito inteiro apenas
quando falta a chave de um modelo escolhido. Sem `--aplicar`, sai uma linha `modelo` por arquivo, e o
código é 1. O arquivo que não se lê, ou o `opencode.json` que não é JSON, vira aviso e não muda o
código. O que não se grava fica como estava, os outros são acertados, e o código é 1.

`Ctrl-C` ou `Esc` numa pergunta do `atualizar`, ou do `instalar` que ele chama, sai 130 sem trocar peça do
kit. Outra falha desse `instalar` vira uma linha, e a atualização segue.

Como o reconhecimento é pelo histórico, atualiza também o projeto que nunca gravou versão. Com o
kit sujo em peça do manifesto, o `--aplicar`, o `--trocar` e o `--aceitar` recusam: cópia sem commit
não bate com versão nenhuma e viraria `editada` no projeto.

**A versão.** Cada versão do kit é uma tag e uma seção do [`CHANGELOG.md`](../CHANGELOG.md). Quando
todas as cópias diretas ficam em dia, o `atualizar.py` grava a versão em `spec/_fontes/kit.json`, o
mesmo arquivo que guarda as respostas da instalação (runtimes e opcionais). Com pendência, fica gravada a anterior: o arquivo diz o que o projeto tem, não o que
tentou ter. É dessa versão que o `aviso-kit` parte para dizer que há tag mais nova.

O modo pacote do `atualizar.py` — histórico em `historico/`, versão do `package.json` e recusa
de arquivo alterado — e o aviso de versão nova pela porta npm estão na
[seção 16B](#16b-o-instalador-por-linha-de-comando).

---

## 16B. O instalador por linha de comando

As seções [5](#5-instalando-em-um-projeto) e [16](#16-atualizando-um-projeto-que-já-tem-o-ambiente)
continuam sendo as portas de entrada: a 5 diz quando instalar e o que acontece; a 16, quando
atualizar e o que cada estado de peça quer dizer. Este capítulo detalha o motor que as duas usam: o
contrato da linha de comando, as perguntas, o catálogo de opcionais, o `kit.json`, o modo pacote do
`atualizar.py`, o aviso de versão nova e a publicação.

O que já tem lugar em outro capítulo não se repete aqui. Os requisitos e a escolha do roteiro estão
nas seções [5.1](#51-requisitos) e
[5.2](#52-escolher-o-roteiro-certo--este-passo-não-se-pula); o passo a passo da instalação, na
[5.3](#53-o-comando) e no [`COMO-REPLICAR.md`](../COMO-REPLICAR.md); o procedimento de atualização, os
estados de cada peça e a versão, na
[seção 16](#16-atualizando-um-projeto-que-já-tem-o-ambiente) e no
[`ATUALIZAR.md`](../ATUALIZAR.md); a fronteira entre template e instância, na
[seção 15](#15-template-contra-instância-a-regra-que-evita-o-desastre); a trava de commit, na
[seção 10.2](#102-pre-commit-e-commit-msg-a-spec-honesta); e o custo e a delegação, nas seções
[9](#9-quem-executa-cada-tarefa-e-por-que-isso-é-dinheiro) e
[13](#13-custo-por-que-cada-conversa-custa-dinheiro).

### 16B.1. Duas portas, um motor

O motor é um só, em Python: `instalar.py`, `atualizar.py` e o pacote `instalador/`, os mesmos no
clone e no pacote npm. A porta muda como se chega nele, não o que ele faz. Aqui, `$K` é a pasta do
kit, como nos roteiros.

| Porta | Como se chama | O que muda |
|---|---|---|
| Clone | `python3 "$K/instalar.py"` e `python3 "$K/atualizar.py"` | O motor roda do kit clonado, e o git do kit guarda o histórico das peças |
| npm | `npx @bsdesenv/prumo@1.14.0 instalar` e `npx @bsdesenv/prumo@1.14.0 atualizar` | O `npx` baixa o pacote e o shim [`bin/prumo.mjs`](../bin/prumo.mjs) repassa ao Python; não há kit clonado |
| Agente | A frase da [seção 5.3](#53-o-comando) | O agente lê o roteiro e chama o `instalar` nos Passos 2, 6 e 7; o passo a passo é do [`COMO-REPLICAR.md`](../COMO-REPLICAR.md) |

A versão é sempre fixa, nunca `@latest`: a mesma do [`package.json`](../package.json), da tag e do
[`CHANGELOG.md`](../CHANGELOG.md). Na instalação, a única parte que usa rede é o download que
o próprio `npx` faz; o `instalar` não usa.

O shim resolve sozinho `caminho`, `--version`, a ajuda e o `frentes` (que roda do projeto) e, antes de repassar, confere a plataforma
(`win32` sem WSL sai 1 apontando o WSL2), o Node (abaixo de 22 sai 1) e o `python3` (ausente ou
abaixo de 3.8 sai 1, dizendo o que instalar). O repasse é por lista de argumentos, sem shell, e
devolve o código de saída. Ele chama `python3 -E -s`, e não `-I`: o `-I` tira a pasta do script do
`sys.path`, e o `instalar.py` importa o pacote `instalador/` e o `atualizar.py`, que moram ao lado;
`-E` e `-s` mantêm o que o `-I` protege — as variáveis `PYTHON*` e o site-packages do usuário.

O [`package.json`](../package.json) só tem o `prepack`; não há dependência nem script que rode na
máquina de quem instala. O kit não tem telemetria.

### 16B.2. O contrato da linha de comando

```
prumo instalar [--projeto DIR] [--etapa ignorar|maquina|modelos|trava]...
                  [--runtimes claude,opencode] [--opcional CHAVE=sim|nao]...
                  [--modelo HARNESS:PAPEL=ID]...
                  [--ambiente junto|spec|maquina | --ignorar maquina|time|nao --versionar nenhum|spec|docs|ambos] [--destino GRUPO=projeto|maquina]... [--trava sim|nao] [--reconfigurar] [--anterior resolvido]
                  [--simular] [--sem-perguntas] [--recomendado]
prumo atualizar [--aplicar] [--escolhas] [--projeto DIR] [--trocar CAMINHO] [--aceitar]
prumo remover [--projeto DIR] [--simular] [--sem-perguntas] [--spec] [--memoria]
prumo painel [tela] [--plano ID] [--sem-rede] [--json] [--remover]   # seção 8B
prumo caminho
prumo --help | --version
prumo ajuda [comando]                  # o mesmo que prumo [comando] --help
./prumo <comando> [opções]             # dentro do projeto (seção 5.3)
./prumo frentes <comando>              # sh spec/_fontes/frentes.sh <comando>
```

- A ajuda (`--help`) de todos os comandos sai em português, com os exemplos primeiro. Flag fora da lista sai com `2`, diz os valores aceitos e dá um exemplo do que digitar.
- A ajuda geral (`prumo` sem argumento, `--help`, `-h`, `-help`, `help` ou `ajuda`) olha a pasta. Num
  projeto com o prumo (`spec/_fontes/kit.json` ali ou acima), mostra os comandos por seção (Frentes,
  Equipe, Projeto), com `./prumo` quando o atalho do kit está na raiz e com o `npx` quando não está.
  Fora dele, mostra como começar. `ajuda <comando>` e `help <comando>` valem `<comando> --help`.
- `frentes` pelo `npx` sai `2` e diz por onde rodar naquela pasta. A ajuda das frentes
  (`./prumo frentes --help`, ou `sh spec/_fontes/frentes.sh --help`, também com `-h`, `-help`, `help`
  e `ajuda`) sai com `0`; sem subcomando, ou com um que não existe, a mesma tela vai ao stderr com `2`.
- `--projeto` padrão é a pasta atual, que tem de existir. Igual ao kit, ou dentro dele: saída 1.
- `--reconfigurar` reabre as escolhas já gravadas: pergunta de novo, com a resposta atual como padrão
  (o Enter mantém), e quem não responde fica com o que estava. Sem terminal, não pergunta nada. É o
  que o `atualizar` oferece no `--aplicar` e o que `--escolhas` abre. Pelo `atualizar`, o `instalar`
  roda as etapas e aplica o que a resposta muda (agentes e módulos trazem as cópias deles), mas não
  imprime a frase de passagem para o agente, que não cabe no meio da atualização. Sem a etapa
  `maquina`, a pergunta de runtimes não sai, e os modelos se perguntam para os runtimes gravados.
- `--etapa` é repetível. Sem ela, rodam as quatro, na ordem `ignorar`, `maquina`, `modelos`,
  `trava`. As pendências saem sempre do projeto inteiro.
- Precedência, chave a chave: flag, depois resposta gravada no `kit.json`, depois pergunta no TTY,
  depois o padrão.
- Só resposta explícita vai para o `kit.json`: flag, TTY ou ambiente anterior detectado. Padrão
  aplicado não se grava, e a pergunta continua aberta para a próxima rodada no terminal. O
  `atualizar.py` segue o mesmo padrão: `custo` sem resposta entra; só o `false` explícito deixa a
  peça fora.
- TTY é stdin e stderr num terminal. Sem TTY, ou com `--sem-perguntas`, nunca pergunta. Sem TTY, ou
  com `--sem-perguntas`, `--runtimes` é obrigatório quando a etapa `maquina` roda e o `kit.json`
  não tem `runtimes`; sem ele, saída 2, com a mensagem nomeando a flag. As etapas `ignorar` e
  `trava` não pedem runtimes.
- `--sem-perguntas` não assume padrão. O que ficou sem resposta (a trava, os destinos e os modelos do Claude Code) vira passo do dev no fim, com o comando que responde, como `instalar --trava sim`. Para responder tudo com o padrão, use `--recomendado`.
- `--opcional` com chave fora do catálogo sai 2, listando as válidas. Valor fora de `sim|nao`,
  runtime ou etapa desconhecidos também saem 2.
- `--modelo HARNESS:PAPEL=ID` responde o modelo de um papel (`principal`, `leve` ou `pleno`) num
  harness; é repetível. Na tela, o papel aparece pelo degrau, do forte ao leve: no Claude Code, forte é
  `principal`, médio é `pleno` e leve é `leve`; no OpenCode, forte é `pleno`, médio é `principal` e
  leve é `leve`. No Claude vale o que o Claude Code documenta para o papel. No leve e no
  pleno: `haiku`, `sonnet`, `opus`, `fable`, `inherit` ou um id `claude-...`. Na sessão principal: os
  mesmos aliases e ids, mais `best`, `opusplan`, `default` e as variantes `[1m]`. O valor do outro
  papel e o erro de digitação de um alias saem 2, com o motivo e a sugestão. O nome que o kit não
  conhece, mas pode ser o do provedor ou do gateway (ARN do Bedrock, implantação do Foundry), entra
  com aviso, porque o Claude Code também só o acusa na primeira chamada. No OpenCode, só um id que
  apareça em `opencode models` desta máquina. Flag inválida sai 2.
- `--simular` não escreve e nunca pergunta. Mostra as ações, as pendências (em dois grupos: as do agente e as do dev) e a frase de passagem.
  Com o ambiente num repositório à parte e nenhum servidor confirmado, vem depois uma linha `opcional`, fora
  das pendências: levá-lo a um servidor é escolha do dev, e o `prumo ambiente enviar` mostra os passos. Ela não
  muda o código de saída nem entra no fim da instalação, que já traz os passos no "Falta você".
  Por não perguntar, a etapa `maquina` sem `--runtimes` sai 2, também no terminal.
- `--recomendado` instala o recomendado sem perguntar: o caminho do Enter na entrada do terminal
  (seção 16B.3). Responde, como flag, o que a flag e o `kit.json` não responderam: os agentes do
  projeto ou desta máquina, os extras ligados por padrão (o rodapé só com o Claude; commits pelo
  sinal do projeto), os modelos do Claude (forte opus, médio sonnet, leve haiku) e o git
  (`--ambiente spec`, ou o legado `--ignorar maquina` com `--versionar spec`; e `--trava sim`), com as condições das perguntas: o git só
  na raiz, a trava só sem hook próprio. O OpenCode não tem recomendado: sem escolha, usa o modelo que
  a pessoa já usa, e nada fica pendente. O resumo imprime cada valor. Sem agente no projeto nem na máquina, e sem `--runtimes`, sai 2.
- Nunca sobrescreve. Arquivo que já existe fica e entra na lista do que foi pulado. A exceção é o
  campo `model:` dos agentes e as chaves de modelo do `opencode.json`: só resposta explícita (`--modelo`
  ou pergunta no TTY) troca o modelo que o projeto escreveu; o padrão aplicado só preenche
  placeholder do kit (`<MODELO_LEVE>`, `<MODELO_PLENO>` ou `<MODELO_PRINCIPAL>`). No OpenCode, sem
  escolha, a linha com o placeholder sai.
- Nunca desfaz. Resposta nova que desliga um opcional, um runtime ou a trava não apaga nada: o que
  sobrou vira pendência, com o comando para desfazer.
- Rodar de novo, sem resposta nova, não escreve nada.
- Árvore do projeto suja: avisa e segue.
- Saídas: 0 deu certo, com ou sem pendência; 1 falhou; 2 uso errado; 130 interrompido. Pendência
  não é falha. Ação que falhou no meio (permissão negada, disco cheio, o git do projeto que recusa,
  exceção do `atualizar`) sai com `✗` e o motivo, e a execução para nela. Em pipe, a caixa
  "Instalação interrompida" diz quantas ações já foram aplicadas; no terminal, a fase que parou leva
  o `✗` e o erro mostra o caso do catálogo. O roteiro sai do tipo da ação. O que foi
  aplicado fica, e rodar de novo refaz só o que falta. Ctrl-C nas perguntas sai 130 sem nada
  escrito; na execução, sai 130 dizendo quantas ações foram aplicadas.
- Na tela, cada ação leva um glifo: `✓` escrita agora, `!` só a pendência de verdade, `✗` falhou e
  `○` ainda no plano, que sai sem barra. O que já estava no lugar vira uma linha só, `· N ação(ões)
  já estavam no lugar`: o projeto em dia não parece pendente. O plano e o resumo contam as peças do
  kit na mesma unidade, arquivos. Na primeira instalação, o "vai escrever" do resumo conta só o que
  ainda não existe no projeto; sem nada a criar, diz "nada novo no projeto".
- Num projeto que já tem o prumo, o "Projeto conferido" diz a versão instalada e a do pacote, e o
  resumo diz o que muda, com os números do diagnóstico do `atualizar`: "vai atualizar N arquivos do
  kit, criar N e apagar N que saíram, da vA para a vB", o que a pessoa editou fica como está, e o que
  espera por estar no grupo de um arquivo editado. A pergunta é "Atualizar agora?" e o fim diz
  "Atualizado"; "Ver os arquivos" lista o que o resumo conta, separado em atualizar, criar, apagar e
  anotar a versão, com os mesmos números. Sem nada a gravar, a tela diz que o prumo já está em dia e não pergunta; quem reabriu
  as escolhas (`--reconfigurar` ou "Voltar e corrigir") lê "Nada mudou. Concluir?", com Concluir,
  Voltar e corrigir e Cancelar. Nesse projeto, "Voltar e
  corrigir" reabre todas as escolhas, também as gravadas.
- O `instalar` lê o resultado do `atualizar`, não o texto: o `main(argv, resultado)` devolve as
  aplicadas, as pendentes por estado e caminho, os avisos e o motivo. A pendência que o `atualizar`
  deixa sai por peça, com o caminho e o estado, que é o id do roteiro quando o catálogo o tem.
- Resultado no stdout; perguntas e avisos no stderr; sem cor, em português.
- `atualizar` repassa as flags de hoje sem mudar o comportamento. A saída 1 com pendência continua
  como está.
- `caminho` mostra a pasta do kit nesta máquina, para o assistente ler o roteiro. `--help` traz exemplos e as chaves de `--opcional`, lidas do
  catálogo.

Os códigos de saída: o que cada comando devolve ao shell e ao script que o chama.

| Comando | 0 | 1 | 2 | 130 |
|---|---|---|---|---|
| `instalar` | deu certo, com ou sem pendência no resumo | falha de ação, de kit ou de projeto | opção ou valor recusado (`uso-invalido`) e uso errado | interrompido (Ctrl-C), com o que foi aplicado |
| `atualizar` | nada pendente | o que aplicar, o que resolver à mão, ou falha | uso errado | cancelado nas perguntas |
| `remover` | deu certo, com ou sem pendência; o não na confirmação também (nada sai) | falhou | uso errado (também sem terminal e sem `--sem-perguntas`) | interrompido: na confirmação, sem nada apagado; no meio, com as mudanças feitas e o backup avisado |
| `problemas` | deu certo | id desconhecido, ou PROBLEMAS.md desatualizado | uso errado | — |
| `prumo` (a linha de comando) | ajuda, versão, caminho ou comando que deu certo | Python ou plataforma ausente, ou falha ao rodar o motor | comando desconhecido, ou `frentes` pelo `npx` | o do motor |
| `./prumo` (o atalho) | o do comando chamado | falta o `npx`, ou o do comando | faltam os arquivos das frentes, ou o do comando | o do comando |

O `medir-mcp.py` fica fora da tabela: sai 0 mesmo quando o `.mcp.json` não existe, e diz que nenhum MCP está declarado.

### 16B.3. A abertura, as perguntas e a divisão com o agente

Num terminal, o `instalar` corre num fio só, o fio de prumo da marca. Abre com uma linha
(`•  prumo vX.Y.Z · instalação do ambiente de IA`) e confere o projeto antes de perguntar: o git na
raiz, as versões do Node e do Python, os agentes instalados nesta máquina, a árvore suja e o ambiente
anterior. O que pede atenção aparece ali, quando ainda ajuda a decidir. Depois vêm as perguntas, o
resumo, a instalação com uma linha por fase e o fim: a pergunta de abrir o assistente ou, quando ela
não sai, a frase para o agente no "o" amarelo, o peso. A pergunta da vez tem `◆` no amarelo; a respondida vira `◇  Agentes  Claude
Code`, que fica no histórico. O `atualizar` e o `remover` correm no mesmo fio: o topo, o projeto
conferido (no `atualizar`, a versão instalada e a do kit), as perguntas no seletor (a escolha nova do
kit, reabrir as escolhas, trocar ou manter a peça editada, apagar ou manter a sobra e a confirmação
da remoção, em que Enter vale não), o diagnóstico contado por estado ou o plano do que sai e do que
fica, e o fim no peso: o veredito, com o que fazer embaixo e, quando há trabalho do agente, a frase
"continue a atualização do prumo"; no `remover`, o caminho do backup e como instalar de novo. Com aviso na tela que
não segura a saída, o veredito do `atualizar` conta os avisos ("com 2 avisos acima"), e não diz que nada
está pendente. Chamado pelo `atualizar`, o
`instalar` corre no mesmo fio, sem repetir a abertura, e fecha com "Escolhas aplicadas". Em pipe,
chamado pelo `atualizar`, e no `--simular` sem terminal, a saída é a de sempre: a linha
`prumo vX.Y.Z · instalação`, o projeto, o resumo em caixa, o plano, a lista inteira das pendências (as do
agente e, à parte, as do dev) e a frase. É dali que o roteiro do agente lê o que falta.

As perguntas são menus: `↑/↓` move, espaço marca (`runtimes` e módulos), Enter confirma, `←` ou
Backspace volta à pergunta anterior (com a resposta dada como padrão; no modo linha, `<`), Esc/Ctrl-C
cancela e `?` mostra a explicação, quando há. Na escolha múltipla, o marcado aparece como `[✓]`, em
verde, e o desmarcado como `[ ]`, esmaecido fora do cursor; o rodapé conta os marcados, e as dicas
começam na mesma coluna. Na escolha única não há bolinha nem caixa: só o `❯` e a opção do cursor no
amarelo. Os modelos também são menu, com os aliases do Claude ou a lista de `opencode models` da
máquina. A lista do OpenCode sai agrupada pelo provedor e, com mais de 10 opções, digitar filtra pelo
nome (Backspace apaga o filtro antes de voltar). O `opencode models` só roda depois que a pessoa
escolhe o OpenCode. Sem TTY vale o modo linha, com o passo `(n/total)` antes de cada título.

Na volta, a linha da resposta antiga sai da tela e a pergunta reabre no lugar dela; no "voltar e
corrigir", saem também as respostas, o resumo e a lista dos arquivos. Cada pergunta aparece uma vez. O
`terminal.py` conta as linhas de tela que a conversa escreveu, com a quebra pela largura, e só apaga o
que sabe contar: se outra coisa foi escrita no meio, se a largura mudou, ou sem cursor para mover (modo
linha, `TERM=dumb`, pipe), a tela fica como está. O que já rolou para fora dela fica no histórico do
terminal, e nada escrito antes das perguntas é apagado.

Numa instalação nova no terminal, depois dos agentes vem a entrada: "Como você quer instalar?". Em projeto que ainda não tem o prumo, além das duas abaixo há **Usar o ambiente da equipe**, para quem recebeu o endereço de um ambiente que outra pessoa guardou (o caminho está em [O repositório à parte](#o-repositório-à-parte-o-comando-prumo-ambiente)).
**Recomendado** usa os padrões e é pronto em três telas: os assistentes, a entrada e "Instalar agora?". Ele não pergunta mais nada: os extras ligados por padrão, os modelos do Claude (forte opus, médio sonnet, leve haiku) e o git (a configuração da IA só nesta máquina, a `spec/` no git, a `docs/` fora e a trava ligada). A tela mostra cada valor antes do Enter, e o Enter vale como resposta a cada um deles, git incluído. Os modelos do OpenCode não entram no Recomendado, porque a lista é a desta máquina: os três papéis dele ficam sem resposta, e o fim traz o passo "Escolher os modelos que ficaram sem resposta", que pergunta só isso. A prévia segue as condições das perguntas: custo e rodapé só com o Claude, commits pelo sinal do projeto, o git só na raiz e a trava só sem hook próprio.
**Personalizar** abre os extras, os modelos do Claude numa tela (forte, médio e leve, nessa
ordem, `←/→` trocando o modelo e um aviso quando dois papéis ficam com o mesmo), os do OpenCode nas
listas, também do forte ao leve, com "já é o forte" ou "já é o médio" ao lado do modelo já escolhido e o git numa tela (a configuração da IA, a `spec/`, a `docs/` e a trava, cada valor com o que
faz e como desfazer), todos com o recomendado já marcado. Na tela, `↑/↓` escolhe a linha, `←/→`
troca o valor, Enter confirma e Backspace volta. Pergunta solta, como numa reexecução que só pergunta
a trava, continua seletor simples. `--reconfigurar` e "voltar e corrigir" vão direto às escolhas, sem
a entrada, e `--recomendado` faz o caminho do Enter sem perguntar.

Os agentes desta máquina são `claude` e `opencode` no PATH e, para o Claude Code, também a extensão do
editor (`~/.<editor>/extensions/anthropic.claude-code-*`). `PRUMO_CLAUDE` e `PRUMO_OPENCODE` trocam o
binário, e `PRUMO_SEM_DETECCAO` desliga a busca. No começo, essa busca só marca a pergunta de agentes no
terminal; no fim, o que foi achado ainda precisa responder ao `--version` em 10 segundos para ser
oferecido. No modo linha, o padrão continua o das pastas do projeto: script e CI não mudam de resposta
por causa da máquina.

No terminal, o resumo diz em português o que vai acontecer, com os nomes das perguntas, e quantos
arquivos vão ser escritos no projeto e na memória do agente; "Instalar agora?" oferece instalar, ver
os arquivos agrupados por pasta, voltar e corrigir, ou cancelar. O fim tem três blocos quando o
instalador não pergunta se abre o assistente (abaixo), nesta ordem: uma linha do que foi feito; "Falta você", com só os passos do dev, cada um com uma frase e o comando que o responde; e a frase para o agente. Com tarefa do assistente por fazer (a memória não conta), o item do servidor começa por "Depois de terminar com o assistente:". Os passos do agente não entram nessa lista: o fim conta as tarefas dele por tipo (os documentos que ele escreve, os arquivos que preenche, os módulos que decide, a memória que anota) e diz, em duas linhas, onde fica a lista inteira: o rótulo e, embaixo, o comando. Os passos do ambiente à parte (criar o repositório, ligar o servidor e enviar) entram no "Falta você" com as suas letras. Sem passo do dev, o bloco diz "Não falta nada para você: o resto é do agente." O rodapé fecha o fim, numa linha cinza, igual nos dois modos. O erro conhecido mostra, no próprio
erro, o caso do catálogo de problemas (a causa e os passos, com os comandos no amarelo); em pipe, a
mensagem e a linha `roteiro:`.

A frase de passagem é "continue a instalação do prumo", e no fim do `atualizar`, "continue a atualização
do prumo": a skill `prumo` do projeto acha o kit. Pelo clone, ela segue com a pasta do kit ("O kit está em
..."). No terminal de quem não tem nenhum dos assistentes escolhidos, sai a completa, "Continue a instalação
do prumo: leia .claude/skills/prumo/SKILL.md e siga." (no `atualizar`, "Continue a atualização do prumo:
..."). Ela aponta a skill que o instalador deixou no projeto, que qualquer assistente lê, e é a skill que
manda rodar o `caminho`, o comando que mostra a pasta do kit nesta máquina. Em pipe sai sempre a curta.
As duas dependem dessa skill: sem o `.claude/skills/prumo/SKILL.md` no projeto, e fora do clone, no lugar da
frase sai o pedido para rodar o `instalar`, e a pergunta se abre o assistente não aparece.

Com a instalação terminada (há `spec/produto.md`), o "Falta você" também pede para guardar no git o
que você escolheu para o projeto e que ainda não tem nenhum arquivo versionado, como a `spec/`: um
`git add` só, que leva a mudança do `.gitignore` quando houver, e o commit `chore: ambiente de IA`.
O que é só desta máquina (`.claude/settings.local.json` e o `.DS_Store`) fica fora do comando. O
`.claude/.gitignore`, que vem do kit, deixa o `settings.local.json` e o registro antigo da trava
fora do git; para quem só clona, isso vale quando o ambiente vai no git do projeto. Quem já versiona a
`spec/` não ganha passo por arquivo modificado.

Com pessoa no terminal para responder (sem `--recomendado`, `--sem-perguntas` nem `--simular`), o fim
mostra uma coisa só:

- **Assistente achado:** no lugar da lista vem a pergunta "Falta o assistente ler o seu projeto e terminar
  a instalação. Abrir agora?", com uma opção por assistente e "Eu abro depois". O Enter abre o
  assistente no mesmo terminal, na pasta do projeto, com a frase já enviada. A frase vai para a tela
  antes, com a saída: se ele não aparecer, Ctrl+C. Quando ele fecha, o instalador lê o projeto de novo:
  diz "Pronto: a instalação terminou." só se nada falta ao assistente; senão, diz em uma linha o que
  houve e mostra a frase. O código de saída continua `0`.
- **No terminal do editor, com a extensão do Claude Code:** não há pergunta. O fim manda abrir uma
  conversa nova pelo ícone do Claude Code e escrever a frase.
- **Nada falta ao assistente:** sai "Pronto: a instalação terminou." e a lista do que é seu, se sobrou.
- **Nada para abrir** (assistente não achado, que não responde, OpenCode 2.x ou só a extensão fora do
  editor): o fim diz o motivo e mostra a frase com a lista. Sem nenhum dos assistentes escolhidos, a
  frase é a completa.
- **Terminal sem seletor:** sai a lista com a frase, como em pipe.

Um fim de instalação com passos do dev, no pipe e sem cor:

```tela
Instalado  253 arquivos, nada sobrescrito

O agente termina lendo o seu projeto:
  escreve a spec/ e o CLAUDE.md             4 documentos
  preenche o que só o projeto sabe          11 arquivos
  decide os extras que dependem do código   6 módulos
  anota a memória                           2 itens
  A lista inteira, sem escrever nada:
    npx @bsdesenv/prumo@1.14.0 instalar --simular

Falta você
1. Ligar a trava de commit, que barra arquivo da IA e código sem a
   spec/.
     npx @bsdesenv/prumo@1.14.0 instalar --trava sim
2. Escolher os modelos que ficaram sem resposta (Claude Code).
     npx @bsdesenv/prumo@1.14.0 instalar
3. Depois de terminar com o assistente: levar o ambiente a um servidor
   (opcional: sem isto ele fica só neste computador, com histórico)
     a) Crie um repositório novo, privado e vazio (sem README, sem
        .gitignore e sem licença).
        Copie o endereço dele, que termina em .git, como
        https://servidor/equipe/ambiente.git.
        Em qualquer servidor git é assim.
        No GitHub: botão "+" no alto da página, "New repository", dê um
        nome e troque "Public" por "Private".
        Deixe "Add README" desligado, clique em "Create repository" e copie
        o endereço HTTPS, no alto da página que abre.
        No GitLab: botão "+" no alto, "New project/repository", "Create
        blank project", dê um nome, marque "Private".
        Desmarque "Initialize repository with a README", clique "Create
        project", depois no botão "Code" e copie o "Clone with HTTPS".
        Os nomes dos botões são os dos sites e podem mudar.
     b) Ligar o ambiente ao servidor. O comando mostra o que vai sair e
        pede o seu "sim".
          npx @bsdesenv/prumo@1.14.0 ambiente remoto <URL>
     c) Enviar leva o ambiente para fora deste computador. O passo b
        pede o seu "sim" antes.
          npx @bsdesenv/prumo@1.14.0 ambiente enviar
     d) Noutro computador: rode o instalar na pasta do projeto, escolha
        "Usar o ambiente da equipe" e cole o endereço.
          npx @bsdesenv/prumo@1.14.0 instalar

Para responder tudo com o padrão, rode de novo com --recomendado:
     npx @bsdesenv/prumo@1.14.0 instalar --recomendado

Para ver num lugar só o que está pronto, o que anda e o que falta:
  npx @bsdesenv/prumo painel

Os comandos do prumo aqui: ./prumo --help

Abra o Claude Code nesta pasta e cole:
continue a instalação do prumo
```

Embaixo vem o rodapé, numa linha: o endereço do pacote, a licença e o autor. A linha do painel sai uma vez, no fim de quem instalou, e não sai para quem já ligou o painel, na subpasta de um repositório, no `--simular` nem no `instalar` que o `atualizar` chama. O comando está na [seção 8B](#8b-o-painel-o-que-está-acontecendo-no-projeto).

Com o servidor já ligado, o item do ambiente só aparece quando há o que enviar, com o título "Enviar ao servidor o que você mudou". Quando só a versão é anotada no `kit.json`, a primeira linha do fim diz isso e conta o arquivo, no lugar de "nada foi escrito".

Sem servidor, `ambiente enviar` não envia nada: sai com `1` e diz o passo a passo para criar o repositório:

```tela
recusado: o ambiente ainda não tem servidor, e quem escolhe o servidor é você. Para ligar um:
a) Crie um repositório novo, privado e vazio (sem README, sem .gitignore e sem licença).
Copie o endereço dele, que termina em .git, como https://servidor/equipe/ambiente.git.
Em qualquer servidor git é assim.
No GitHub: botão "+" no alto da página, "New repository", dê um nome e troque "Public" por "Private".
Deixe "Add README" desligado, clique em "Create repository" e copie o endereço HTTPS, no alto da página que abre.
No GitLab: botão "+" no alto, "New project/repository", "Create blank project", dê um nome, marque "Private".
Desmarque "Initialize repository with a README", clique "Create project", depois no botão "Code" e copie o "Clone with HTTPS".
Os nomes dos botões são os dos sites e podem mudar.
b) Ligar o ambiente ao servidor. O comando mostra o que vai sair e pede o seu "sim".
   npx @bsdesenv/prumo@1.14.0 ambiente remoto <URL>
c) Enviar leva o ambiente para fora deste computador. O passo b pede o seu "sim" antes.
   npx @bsdesenv/prumo@1.14.0 ambiente enviar
d) Noutro computador: rode o instalar na pasta do projeto, escolha "Usar o ambiente da equipe" e cole o endereço.
   npx @bsdesenv/prumo@1.14.0 instalar
```

O segundo passo é do agente: ele lê o projeto, propõe o que a stack pede e só grava o que o dev aceitar.

O `instalar` faz o que é determinístico ou o que o usuário consentiu de forma explícita. O
julgamento fica com o agente.

| Etapa | O `instalar` faz | O agente faz |
|---|---|---|
| `versionar` (passo 2) | Grava `git.versionar` no kit.json, tira do ignore o que vai ao repositório (`spec/` com `spec` ou `ambos`, `docs/` com `docs` ou `ambos`) e, ao mudar uma escolha gravada, remove do `.gitignore` e do `.git/info/exclude` as linhas exatas que o kit escreveu antes. Sem resposta, deixa pendência e o hook trata os dois como fora do git | Pergunta ao usuário, escolhe `nenhum`, `spec`, `docs` ou `ambos`, responde com `--versionar` | etapa `ignorar`, com git na raiz do projeto |
| `ignorar` (passo 2) | Escreve `.git/info/exclude` ou `.gitignore` só com resposta explícita; não repete linha; avisa o que o git ainda rastreia, menos o `spec/` e o `docs/` que o projeto já versiona sem resposta de versionar, que ficam fora do ignore e viram pendência pedindo `--versionar`; deixa pendência quando o `.gitignore` não foi commitado, não há git na raiz ou o projeto não é a raiz | Pergunta ao usuário, escolhe `maquina`, `time` ou `nao`, responde com `--ignorar` e avisa que o `.gitignore` do time precisa do commit do usuário |
| `maquina` (passo 6) | Cria `spec/features` e `docs/plans`, copia as instâncias, dá permissão, grava o `kit.json` e chama o `atualizar.py --aplicar` para as peças do manifesto e a memória. Com o kit sujo em peça do manifesto ou template de instância, para antes de copiar | Lê o projeto, escreve a prosa e a `spec/`, preenche lacunas, decide os opcionais que dependem do projeto, instala dependência, instancia a memória e escreve o `MEMORY.md`; faz review, inventário e QA |
| `modelos` (passo 6) | Depois das cópias, grava o `model:` dos agentes e as chaves `model`/`small_model`/`agent.explore` do `opencode.json` com as respostas. Só troca modelo que o projeto escreveu com `--modelo` ou pergunta respondida; placeholder recebe o padrão e, no OpenCode sem escolha, sai | Responde os modelos de cada papel por runtime no passo de modelos, ou corrige depois com `--etapa modelos --modelo HARNESS:PAPEL=ID` |
| `trava` (passo 7) | Com `sim`, roda `git config core.hooksPath spec/_fontes/hooks`; com hook próprio ou outro `core.hooksPath`, não mexe e lista; com `nao` e o valor do kit, aponta o `git config --unset core.hooksPath` | Aprova com o usuário e responde `--trava sim\|nao`; instala `npm install` e `push.followTags` se o projeto versiona pelo commit |

**O que é determinístico do `instalar`:** criar pastas, copiar, dar permissão, gravar respostas no
`kit.json`, escrever as linhas de ignore e o `core.hooksPath` (só com resposta explícita), chamar o
`atualizar.py --aplicar`, gravar os modelos escolhidos, deduzir pendências e listar.

**O que fica com o agente:** ler o projeto, escrever prosa, preencher lacunas, decidir os opcionais
que dependem do projeto, instalar dependência do projeto, instanciar a memória e escrever o
`MEMORY.md`, e manter a `spec/` verdadeira. O `instalar` lista o que falta; não julga nem inventa.

**Nunca sobrescrever.** O `instalar` não toca destino que já existe; o que já está no projeto entra
na lista do que foi pulado. O `model:` e as chaves de modelo são a exceção controlada: só flag ou
resposta no terminal trocam o que o projeto escreveu; o padrão só preenche placeholder do kit. O `atualizar.py` só troca a peça igual a uma versão conhecida do kit
(`defasada`, `modo` ou `falta`) sozinho, e a `editada` só com o sim de quem atualiza. É a regra da
[seção 15](#15-template-contra-instância-a-regra-que-evita-o-desastre), e vale para as duas portas.

A regra do [`COMO-REPLICAR.md`](../COMO-REPLICAR.md), no Passo 2, continua: nada escreve em `.git/` ou
`.gitignore` por conta própria. Flag ou resposta no TTY contam como ordem explícita; sem resposta,
o `instalar` imprime o que escreveria e lista a pendência. O `docs/` vai sempre no `.gitignore` de
time, mesmo quando a escolha é `maquina`: a cobertura de time do `docs/` não é escolha, a não ser que `versionar` mande versionar o `docs/`. `--ignorar
nao` e `--trava nao` ficam gravados, para não voltarem como pendência.

O `instalar` não guarda progresso: olha o projeto e deduz o que falta. Cada pendência diz o passo,
o lugar e o que fazer. O `--simular` as lista junto com a frase pronta para colar no agente, "continue a
instalação do prumo". A retomada, com o que cada pendência
aponta, está na seção "Retomar" do [`COMO-REPLICAR.md`](../COMO-REPLICAR.md). Na primeira rodada sem
`kit.json`, se o projeto já tem `CLAUDE.md`, `AGENTS.md`, `.claude/`, `.opencode/`, `opencode.json`
ou `.mcp.json`, o `instalar` grava a lista em `anterior`; a pendência do Passo 1B fica até o agente
redistribuir e rodar com `--anterior resolvido`.

O `instalar` escreve dentro de `--projeto`. Fora dele, só as peças de memória do manifesto em
`$MEM`, pelo `atualizar.py --aplicar`, como em toda atualização, e só com o runtime `claude`; o
`--simular` lista essas escritas.

### 16B.4. As perguntas do terminal

Todas as perguntas vêm antes de qualquer escrita. O terminal só pergunta o que flag e `kit.json`
não responderam.

| # | Chave | Pergunta, no stderr | Padrão mostrado | Quando aparece |
|---|---|---|---|---|
| 1 | `runtimes` | Quais assistentes de IA você usa neste projeto? `claude`, `opencode` ou os dois | os detectados: `CLAUDE.md` ou um arquivo de `.claude/` que não seja cópia da trava dá `claude` (uma `.claude/` só com a trava não conta); `.opencode/` ou `opencode.json` dá `opencode`; no terminal, sem pasta, os instalados nesta máquina. Sem detecção, não há padrão, e Enter repete | etapa `maquina` |
| 2 | `módulos` | Quais extras ligar? `custo`, `rodapé` e `release` (rótulo "commits") | `custo` e `rodapé` ligados; `release` pelo sinal | etapa `maquina`; `rodapé` só com `claude` na lista final de runtimes. Sem ele, o `custo` diz que a medição é a pedido, sem aviso |
| 3–8 | `modelo.HARNESS.PAPEL` | Qual é o modelo forte, o médio e o leve, nessa ordem, em cada runtime escolhido? No Claude Code são `principal`, `pleno` e `leve`; no OpenCode, `pleno`, `principal` e `leve`. É seletor com os aliases do Claude ou a lista de `opencode models`; um id `claude-...` fora dos aliases entra por `--modelo` | no Claude, `haiku` no leve e `sonnet` no pleno, e a sessão fica pendente; no OpenCode, sem escolha vale o modelo que a pessoa já usa. No terminal, o recomendado e a tela dos modelos marcam também `opus` no forte | etapa `modelos`; no OpenCode, só com a lista de `opencode models` |
| 9 | `destinos` | Onde fica o ambiente de IA deste projeto? Cada grupo (`spec`, `planos`, `agente`, `instrucoes`) vai com o projeto ou fica só nesta máquina, pelos atalhos `junto`, `spec` e `maquina`, ou pelo Personalizado | nenhum: Enter decide depois | etapa `ignorar`, com git na raiz do projeto; sem terminal, a flag `--ambiente` ou o par `--ignorar` e `--versionar` |
| 10 | `trava` | Ligar a trava de commit? (sim, recomendado; não; decidir depois) Grava `core.hooksPath = spec/_fontes/hooks` no `.git/config` deste clone: o `pre-commit` barra o material de IA (e o que o projeto listar no `naoversionar` do `kit.json`), e o `commit-msg` barra o commit de código que a `spec/` descreve sem a `spec/` junto, mais o commitlint quando o projeto o tem. Segredo como o `.env` só é barrado se o projeto o listar | nenhum: Enter decide depois | etapa `trava`, com git na raiz, sem hook próprio e sem outro `core.hooksPath` |

- Enter aceita o padrão mostrado, e isso conta como resposta.
- Com `--sem-perguntas`, nenhuma pergunta aparece e nenhum padrão vale: o que ficou sem resposta vira passo do dev no fim (seção 16B.2).
- As perguntas de consentimento (`destinos` e `trava`): no modo de texto não têm padrão, e Enter deixa
  pendente, sem gravar. Na tela com setas, o cursor já está no recomendado (na trava, `sim`) e o Enter o
  aceita. A do modelo da sessão do Claude Code fica pendente sem resposta; as do OpenCode, não.
- Aceita `s`, `sim`, `n`, `nao` e `não`, sem diferença de caixa. Resposta inválida repete a pergunta
  com as opções válidas.
- Depois das perguntas vem o resumo do que vai ser feito, com o mesmo texto do `--simular`, e
  "Seguir com a instalação?": seguir, voltar e corrigir (refaz as perguntas com as respostas dadas
  como padrão, e o que veio por flag continua fixo) ou cancelar, que sai 0 sem escrever. No modo
  linha, `Seguir? [S/n, v para voltar e corrigir]`. Num terminal simples (`TERM=dumb`), sem as
  setas, a pergunta é `Instalar agora? [S/n, v para voltar e corrigir, a para ver os arquivos]`
  (`Aplicar as escolhas?` quando quem chama é o `atualizar`), e nada é gravado antes da resposta.
- Ctrl-C ou fim da entrada durante as perguntas: saída 130, sem nada escrito.
- Não viram pergunta os opcionais que o agente decide e o ambiente anterior. Saem como pendência.

### 16B.5. O catálogo de opcionais

O catálogo é a chave `opcionais` do [`maquina.json`](../maquina.json); o `--help` o lê, e não há lista
à mão. Cada chave tem `padrao` (`true`, `"sinal"` ou `null`, que é pendente), `decide` (`usuario` ou
`agente`) e `descricao`.

| Chave | Liga | Padrão | Quem decide |
|---|---|---|---|
| `custo` | medidor do consumo, avisos de consumo e a skill `consumo` | ligado | usuário |
| `rodape` | o `statusline` com custo, contexto e cache | ligado | usuário |
| `release` | commitlint, `pre-push` e check de release no CI, que o agente instala no Passo 7 | pelo sinal: config do commitlint ou tag `v*` no projeto | usuário |
| `verificar-comentarios` | `spec/_fontes/verificar-comentarios.sh` | pendente | agente |
| `verificar-documentacao` | `spec/_fontes/verificar-documentacao.sh` | pendente | agente |
| `verificar-template` | `spec/_fontes/verificar-template.sh` | pendente | agente |
| `verificar-entrega` | `spec/_fontes/verificar-entrega.sh` | pendente | agente |
| `navegador` | o agente `navegador` dos dois runtimes | pendente | agente |

`--opcional CHAVE=sim|nao` é repetível. Chave fora do catálogo sai 2, listando as válidas; valor
fora de `sim|nao` também. Quem decide é o agente quando a peça tem lacuna que só quem leu o projeto
preenche, ou quando depende de MCP e de skill que o agente escreve; essas chaves não viram pergunta
no terminal. Sem resposta, a peça não é copiada e a pendência fica; `nao` deixa a peça fora, e o que
já está no projeto vira sobra com o comando para apagar ou religar.

O `precos.json` **não é peça do kit**: é arquivo do projeto, com os preços dos modelos
escolhidos. A instalação e a atualização não o cobram, porque ele depende da página de preços do
provedor e uma rede que não a alcança não pode segurar o fim: quem o escreve, na primeira conversa
depois da instalação, e o mantém em dia é o `aviso-consumo` (seção 13). O `custo` antigo de um `kit.json`, sem `rodape`, migra o valor para o
rodapé.

`release` ligado sem o `spec/_fontes/hooks/pre-push`, e `navegador` ligado sem a skill de QA, são
pendências do agente, não do `instalar`. A trava de comando (`safety-net`) e a trava de commit não
estão no catálogo: entram pelo manifesto e pelas etapas, não por opcional.

### 16B.6. O `kit.json`

O arquivo é `spec/_fontes/kit.json`. Ele guarda o que o projeto respondeu e o que o `atualizar.py`
aplicou; não guarda progresso.

| Chave | Quem grava | Valor |
|---|---|---|
| `runtimes` | `instalar`, resposta explícita | lista com `claude`, `opencode` ou os dois |
| `opcionais` | `instalar`, resposta explícita | `{"chave": true}` ou `false`, só as respondidas |
| `git` | `instalar`, resposta explícita | `{"destinos": {"spec": "projeto" ou "maquina", ...}, "fora": [...], "mensagem": "kit" ou "neutra", "trava": true ou false}`, ou, no legado, `{"ignorar": ..., "versionar": ...}`, que não convive com `destinos`, e o ajuste das listas do `pre-commit` quando o projeto tinha as dele: `"naoversionar"` (somado ao kit), `"liberar"` (tirado do kit) e `"versionar_apesar"` (exceções exatas). O `atualizar` grava os dois últimos ao migrar |
| `anterior` | `instalar` | a lista dos caminhos do ambiente anterior, achada na primeira rodada; `"resolvido"` pela flag |
| `porta` | `atualizar.py --aplicar` | `clone` ou `npm`, pelo modo em que rodou |
| `versao` | `atualizar.py` | a versão do kit que o projeto tem |
| `atualizado_em` | `atualizar.py` | a data da última atualização completa |
| `modelos` | `instalar`, resposta explícita | `{"claude": {"leve": "haiku", "pleno": "sonnet"}, "opencode": {"principal": "provedor/id", ...}}`, só os papéis respondidos; o padrão aplicado não se grava |

O `instalar` mescla o que grava: chave de topo substitui, e `opcionais` e `git` são mesclados por
subchave, no mesmo formato do `atualizar.py` (indent 1, acento sem escape, quebra de linha no fim).
O `atualizar.py` regrava o arquivo inteiro e preserva a chave que não conhece. `anterior` só aparece
na primeira rodada sem `kit.json`; depois de o agente redistribuir o ambiente antigo, `--anterior
resolvido` a substitui. O `adaptadas` de versões antigas sai no `--aplicar`.

### 16B.7. O modo pacote do `atualizar.py`

No clone, a versão sai do `git describe --tags --always --dirty` e o histórico de cada origem sai
do `git log`. No pacote não há git do kit, e o `atualizar.py` entra no modo pacote quando `git -C
KIT rev-parse --show-toplevel` não é o próprio KIT — seja porque não há `.git`, seja porque a pasta
do kit está dentro de outro repositório.

A versão segue uma regra só, no [`instalador/versao.py`](../instalador/versao.py), e o `instalar` e o
`remover` mostram a mesma que o `atualizar` grava no `kit.json`. No clone, o `package.json` já traz
a versão que ainda não saiu, e por isso não vale ali.

| O que o `atualizar.py` precisa | No clone | No pacote |
|---|---|---|
| Versão do kit | `git describe` | `v` mais o `version` do [`package.json`](../package.json) |
| Histórico de cada origem | `git log --follow` das peças do manifesto | `historico/pecas.json` |
| Texto antigo das instâncias e do `pre-commit` | `git cat-file` do blob | `historico/objetos/<hash>` |
| Kit alterado depois de pronto | `git status -z` das peças do manifesto; se o git falha, recusa | comparação de cada arquivo de peça com o `atual` registrado |

O [`manutencao/gerar-historico.py`](../manutencao/gerar-historico.py) roda no `prepack` e grava `historico/pecas.json`, com
o blob atual e todos os blobs que cada origem já teve, e `historico/objetos/`, com o texto antigo só
de quem tem leitor: as instâncias, que o `remover` compara depois de preencher o modelo, e o
`pre-commit`, de que a migração acha a versão da cópia. Das outras peças vai só o hash, que é o que
diz se a cópia é antiga; leitor novo de texto entra em `com_texto`, no gerador. Leva todos os blobs, e
não só os das tags: quem instalou de um clone fora de tag tem a cópia reconhecida como `defasada`.
Antes de gravar, passa pela trava de genérico, no caminho de origem, a versão atual de cada peça e
cada texto antigo que vai: o pacote é público, e a história guarda o que a árvore de hoje já não tem.
Versão atual com achado para o prepack; texto antigo com achado também para, até o hash dele entrar em
`manutencao/historico-retido`. O hash retido fica no `pecas.json`, e a cópia igual a ele continua
`defasada`; só o conteúdo daquela versão fica fora. Falha em clone raso,
e a pasta fica fora do git; ela entra no pacote porque o `files` do `package.json` vence o
`.gitignore` da raiz. O pacote cabe no orçamento de 2 MB, que o `tests/empacotamento.test.sh` confere.

No pacote, o `--aplicar`, o `--trocar` e o `--aceitar` recusam se algum arquivo de peça do
manifesto não bate com o `atual` registrado: o arquivo foi alterado depois do prepack, e a cópia não
bateria com versão nenhuma. No clone, a mesma recusa vale para peça do manifesto com mudança não
commitada.

`--aplicar` grava `porta` (`clone` ou `npm`) mesmo quando fica pendência, para o aviso de versão nova
saber onde procurar. Sem `historico/pecas.json` ou sem o `version` do `package.json`, o programa diz
que o pacote está incompleto e sai 1, mandando reinstalar a versão fixa ou usar o clone; sem o
histórico ele não teria como distinguir `defasada` de `editada`.

### 16B.8. O aviso de versão nova pela porta npm

O `aviso-kit` continua achando o kit clonado e buscando as tags dele uma vez por dia. Projeto
instalado pelo `npx` não tem kit clonado, e o aviso ficaria mudo.

Com `porta: npm` no `kit.json` e sem kit achado, o hook faz uma vez por dia `npm view
@bsdesenv/prumo version`, com tempo curto e sem pedir nada. A marca da busca fica no git do
projeto (`git rev-parse --git-path prumo-busca`) e é gravada antes da busca, como hoje no kit; a
versão achada é gravada nela depois. Versão do registro maior que a do `kit.json` dá a mesma linha
de aviso de hoje. Sem `npm`, sem git ou com falha, sai 0 em silêncio. A porta clone segue como hoje.
Com o stage, o registro só mostra a versão aprovada.

### 16B.9. A publicação por tag

O [`publicar.yml`](../.github/workflows/publicar.yml) roda no push de tag `v*`, num runner hospedado
pelo GitHub.

- Permissões: `{}` no topo; no job, `contents: read` e `id-token: write`.
- Actions fixadas pelo SHA completo, com a tag em comentário; checkout com `fetch-depth: 0` e
  `persist-credentials: false`.
- Passos: conferir que o commit da tag está na `origin/main` (fora dela, saída 1); Python 3.12 e
  Node 24 com `registry-url`; conferir o npm e instalar `npm@11.15.0` exato se for anterior; `sh
  testar.sh`; `sh manutencao/verificar-versao.sh "$GITHUB_REF_NAME"`; `npm stage publish`.
- O `package.json` exige proveniência (`publishConfig.provenance`): fora do CI, o `npm publish` para
  com `EUSAGE` antes de enviar nada, e o pacote só sai do runner.
- Nenhum segredo. O mantenedor aprova cada versão com 2FA, pela aba Staged Packages do npmjs.com ou
  por `npm stage approve`.
- Tag feita em branch não publica. O `verificar-versao.sh` barra antes do publish se a tag, o
  `package.json`, o título do CHANGELOG, uma referência `@bsdesenv/prumo@1.14.0` nas docs ou os
  exemplos do `bin/prumo.mjs` não disserem a mesma coisa.

A publicação usa OIDC (`id-token: write`), sem token guardado; o `NPM_TOKEN` não existe. Ela exige
que o `repository.url` do `package.json` bata exatamente com o repositório, que é público. Se a
versão aprovada pelo stage leva o atestado de proveniência, confere-se na primeira publicação, com
`npm audit signatures` num projeto de teste. O resumo de fim em pipe aponta para a página do pacote. Publicar da máquina do mantenedor ou direto por OIDC sem o
stage foram descartados: o primeiro sai de uma árvore local, sem o `testar.sh` e o portão de versão
do CI, e o segundo não tem portão humano.

Os comandos desta documentação citam a versão do `package.json`. O commit de versão troca tudo junto,
e o `verificar-versao.sh` barra a tag, no push e no CI, se algum texto ou a imagem do terminal ficar
para trás.

### 16B.10. O remover

`prumo remover` tira do projeto o que é do kit — e só o que é do kit. O plano vem do
`instalador/remocao.py`, que confere o conteúdo antes de listar qualquer arquivo para apagar. O painel
ligado sai junto, de todas as pastas de trabalho, antes do resto e sem backup, porque um comando o refaz:
dele fica só o registro de quando cada tarefa andou (`.git/prumo/fatos`), e uma falha ao tirá-lo vira uma
linha no fim, sem parar a remoção.

| O que | Sai quando | Senão |
|---|---|---|
| Peça do manifesto | o blob do destino está no histórico da origem, ou está registrado em `adaptadas` no `kit.json` | pendência "editado por você; apague à mão" |
| Instância | o blob é o do template — ninguém preencheu —, ou difere só pelos modelos que o instalar gravou (o que o `kit.json` registra, mais o padrão que ele aplica) | pendência: editada além do modelo é do projeto |
| `spec/_fontes/kit.json` | sempre | — |
| `core.hooksPath` | só se o valor é o do kit | valor alheio: pendência com o comando |
| Linhas de ignore | só as exatas do manifesto | linha alheia intocada |
| O `./prumo`, com o par `/prumo` e `!/prumo/` do exclude | o arquivo é o do kit, como toda peça; o par sai junto | o `./prumo` que você editou fica, com a pendência, e passa a aparecer no `git status`; o `prumo` que é seu não é tocado nem citado |
| Pastas do kit | as peças, as instâncias e as pastas do manifesto que ficariam vazias, de baixo para cima | com conteúdo do usuário, ficam |
| Memória (`$MEM`) | só com `--memoria` | sem a flag, listada como pendência |
| Pasta `spec/` inteira | só com `--spec` | sem a flag, só sai o que é do kit |

- **Backup antes de tudo**: um tar com tudo que sai é gravado em
  `~/backups-ia/prumo-remocao-<projeto>-<data>.tgz`, antes de apagar qualquer arquivo. Tar que
  não pôde ser gravado é saída 1, e nada é apagado.
- **A confirmação tem padrão não**: no terminal, o resumo do que sai e um seletor `❯ não/sim` com
  o cursor em "não" — Enter não remove. O resumo é por pasta, com verbo e contagem (`apagar
  .claude/ (52 arquivos, 8 pastas vazias)`, `tirar do .gitignore (2 linhas do kit)`); a lista
  arquivo por arquivo fica no backup. No terminal, o plano corre no fio e o fim cai no peso, com o
  caminho do backup e o comando que instala de novo, como no `instalar`; em pipe, a conclusão é uma
  caixa. Sem terminal, `--sem-perguntas` é obrigatória (saída 2 sem ela). Terminal é stdin e
  stderr num TTY: `NO_COLOR` só tira a cor, e com `TERM=dumb` a confirmação sai em linha (`[s/N]`).
- **`--simular`** lista o plano e as pendências, sem escrever nem gravar backup.
- A segunda execução não tem nada a fazer. As saídas são as do instalar: 0 com ou sem pendência,
  1 falha, 2 uso errado, 130 interrompido. O caminho do backup sai na tela antes de apagar. Ação
  que falha no meio sai com `✗` e o motivo (em pipe, na caixa "Remoção interrompida"; no terminal,
  com o caso do catálogo no próprio erro), com o roteiro `acao-falhou`, e rodar de novo apaga o que
  sobrou.
- A apresentação é a do instalador: cabeçalho, etapas com `✓` e pendências numeradas, cada uma
  com a categoria em palavra (`memória`, `editado`, `git`, `spec`; no `instalar`, `agente`,
  `modelo`, `módulo`, `sobra`, `git`, `trava`, `atualização`, `servidor`) e o caminho com `~`; cor só em
  terminal, com `NO_COLOR` e `TERM=dumb` respeitados.
- No relatório do `atualizar`, o rótulo `servidor` fica ao lado do `ajuste`: é onde o kit só avisa, sem mexer, porque o arquivo do servidor é do dev.
- As cores são as do site (`instalador/ui.py`): a tinta do próprio terminal, cinza na corda do fio
  e no secundário, a placa amarela com o `o` do logo no fim do fio, o peso, e o amarelo de segurança
  `#ffe600` como único acento (o `◆` da pergunta da vez, o ponteiro dos seletores, a barra e a frase
  do próximo passo). Verde, âmbar e vermelho ficam para o estado: feito, pendência e falha.

### 16B.11. As camadas do instalador

O `instalador/` separa o que decide do que lê o mundo e do que fala com a pessoa. Cada camada é
uma pasta com `__init__.py`, e a docstring dele diz o papel:

| Camada | Papel | Módulos |
|---|---|---|
| `nucleo/` | Decide sobre dado. Não toca o disco nem a tela. | `allows`, `caminhos`, `estado`, `features`, `hooks`, `pre_commit` |
| `borda/` | Lê o projeto e o kit, e entrega o que leu ao núcleo. O disco, o git e os processos de fora moram aqui. | `diagnostico`, `fonte`, `heranca`, `instancias`, `migracao`, `projeto`, `settings` |
| `tela/` | Cor, símbolo, seletores e perguntas à pessoa. | `escolhas`, `instalacao`, `relatorio` |

O `borda/instancias.py` acha as instâncias que a instalação traria para as escolhas do projeto e que
faltam nele, para o `atualizar.py` trazê-las de volta. O
`tela/instalacao.py` monta e imprime o texto do `instalar.py`: o resumo das escolhas, a linha de cada etapa,
as pendências e a tela do fim.

As regras de import:

- O `nucleo/` só importa o próprio `nucleo/` e a biblioteca padrão. Não importa a borda nem a tela.
- A `borda/` nunca importa a tela.
- A `tela/` importa da borda só o `instalador.borda.fonte`, porque lê `fonte.KIT` na hora da
  chamada, e não por um nome copiado no import.

Quem segura isso são dois testes. O [`tests/arquitetura.test.py`](../tests/arquitetura.test.py)
cobra as regras de import das camadas (o núcleo, e a regra 6 da borda e da tela: a borda não importa
a tela, e a tela importa da borda só o `instalador.borda.fonte`), o acesso do núcleo ao disco e à tela,
o teto de linhas e a lista datada de exceções, e confere que cada módulo de camada abre com uma
docstring. Cada regra tem mutantes que o teste precisa reprovar: é assim que se prova que ela pega. O
[`tests/atualizar-caracterizacao.test.py`](../tests/atualizar-caracterizacao.test.py) prende a
saída do `atualizar.py` de hoje, para que a divisão em módulos não mude nada que a pessoa vê.

O teto é de 600 linhas por arquivo. A lista de exceções é datada, só encolhe e mora no
`tests/arquitetura.test.py`.

---

## 17. Outros agentes, branches e time

### 17.1. Outros agentes: GPT, Gemini e Codex

O kit suporta dois runtimes, o Claude Code e o OpenCode. Quem quer usar GPT, Gemini ou outro modelo
usa pelo OpenCode, que fala com vários provedores.

O `pecas/opencode/package.json` não tem import: ele é só o pino do `@opencode-ai/plugin` na linha 1.x (hoje 1.19.5). O `safety-net.js` usa a API da 1.x, e na 2.x ele some sem erro ([plano 131126-f2](plans/131126-f2-plataforma.md)).

| | Claude Code | OpenCode 1.x | Gemini CLI, Codex |
|---|---|---|---|
| A `spec/`, o processo e as skills | Sim | Sim | Só como texto, se o agente ler o arquivo de instrução |
| Subagentes por degrau | `mecanico`, `pleno`, `levantamento`, `juiz-forte` e `juiz-medio` e, condicional, `navegador` | `mecanico`, `pleno`, `juiz-forte` e `juiz-medio` e, condicional, `navegador`; a leitura fica com o `explore`, declarado no `opencode.json` | Não |
| A sessão principal | O degrau forte, que delega a execução | O degrau médio, com o `small_model` no leve e a compactação pelo bloco `compaction` | — |
| Trava de comando destrutivo | Hook `safety-net` | Plugin, que também barra ler e gravar arquivo intocável (`read`, `edit`, `write`, `apply_patch`) | Não |
| `pleno` sem decisão desviado ao `mecanico` | Hook `trava-pleno` | O plugin chama a mesma `trava-pleno`, e o `permission.task` barra subir de degrau | Não |
| Subagente que escreve arquivo do projeto pelo `Bash` | Hook `trava-escrita` | Não: o plugin não sabe se quem chama é subagente | Não |
| Trava de commit e trava de push | Sim | Sim | Sim: são do git, não do agente |
| Verificadores e portão de entrega | Por comando, e o do plano também pelo hook `aviso-plano` | Por comando | Por comando |
| Medidor de consumo, por comando | Sim | Sim: lê as sessões do banco do OpenCode | Não |
| Medição diária e parecer automático | Sim (`aviso-consumo`) | Não | Não |
| Painel redesenhado na tarefa entregue e no fim da resposta | Sim (`aviso-painel`) | Sim (`aviso-painel`) | Não |
| Avisos ao modelo e ao usuário | Sim | Não: o `aviso-lote`, por exemplo, não tem como existir, porque o plugin não recebe o id da resposta | Não |
| Rodapé de contexto e custo, memória | Sim | Não | Não |
| Proteções de cache | Sim | O OpenCode cacheia sozinho, por prefixo; o kit mantém o `AGENTS.md` estável | — |
| Versão | 2.1.295 ou mais nova, para a trava que falha barrar | Só a 1.x: na 2.x o plugin não carrega, e nada avisa | — |

Por que o OpenCode fica na 1.x: na 2.x, o plugin do `safety-net` não carrega, e nada avisa. O
`conferir-maquina.sh` e o `aviso-travas` apontam a versão.

Gemini CLI e Codex não são suportados: o kit não instala nada para eles. O que vale lá é o que não
depende do agente. A trava de commit roda em todo `git commit`, de qualquer ferramenta. O Codex
lê o `AGENTS.md`, e com ele as regras do projeto. O Gemini CLI só o lê se ele estiver listado em
`context.fileName`, nas configurações dele; e a página oficial avisa que, para contas gratuitas e do
Google One, ele foi substituído pelo Antigravity CLI em 18/06/2026, que o kit não conferiu. Fontes,
conferidas em 19/11/2026: [Codex](https://learn.chatgpt.com/docs/agent-configuration/agents-md),
[Gemini CLI](https://geminicli.com/docs/cli/gemini-md/) e
[OpenCode](https://opencode.ai/docs/rules/).

### 17.2. A spec e as branches

**Fora do git, a spec é uma cópia só, no disco.** Ela não muda quando você troca de branch.

```
main          a spec diz: "o pedido tem três status"
feature/frete  você acrescenta um quarto status, e a spec passa a dizer quatro
git checkout main
              o código volta a ter três status; a spec continua dizendo quatro
```

A partir daí o agente trabalha na `main` acreditando num status que não existe nela, e o
`commit-msg` cobra a spec contra o que mudou desde o último commit, não contra a branch.

**No git, cada branch carrega a sua versão da spec.** Trocar de branch troca o código e a spec
juntos, e o merge leva a mudança da spec junto com a do código, com conflito visível quando os dois
lados mexeram no mesmo trecho.

Por padrão, a instalação deixa a spec fora do git (passo 2 da seção 5.4). Para versioná-la, diga ao
agente na instalação: ele deixa a `spec/` fora da lista do que o `pre-commit` barra, e o
`commit-msg` passa a cobrar a spec no próprio commit (seção 10.2). Nunca vai ao git o que é da
máquina ou da pessoa: caminhos absolutos, chaves, o `settings.local.json` e o que conflitaria entre
devs.

### 17.3. Vários devs no mesmo projeto

Com mais de um dev, versionar a spec é altamente recomendado. Fora do git, cada um tem a sua cópia,
e elas divergem sem ninguém ver: a regra que um acrescentou não chega ao outro, e o agente de cada
um trabalha com uma verdade diferente. O grafo da feature pode guardar o mapa `dev_<n>: <nome>` (a
seção "Frentes" explica): cada dev diz a sua frente uma vez, o nome vem do git e entra na spec versionada, e
o agente das próximas sessões lê o mapa em vez de perguntar. Sem o nome no mapa, ele não executa
tarefa de frente.

Quem chega a um projeto que já usa o kit começa pela spec, não pela instalação:

- **A spec veio no clone:** clonar o kit e pedir a frase. O agente vê o ambiente e só o põe em dia
  naquela máquina.
- **A spec não veio:** pedir ao colega o pacote do `spec/_fontes/backup.sh` dele, que leva a camada
  de IA do projeto e a memória do runtime, e extrair na raiz do projeto antes de pedir a frase. Pedir
  a frase antes cria uma segunda spec, escrita do zero, diferente da dele.

Nos dois casos, a trava de commit é ligada em cada clone (`git config core.hooksPath
spec/_fontes/hooks`), porque essa configuração não vai ao git. O `aviso-travas` lembra, com o
comando.

### 17.4. Instrução que vale para a máquina inteira

O que é seu, e não do projeto — o idioma das respostas, o jeito de escrever commit, uma ferramenta
que só a sua máquina tem — vai no arquivo de instrução do usuário (`~/.claude/CLAUDE.md` no Claude
Code, `~/.config/opencode/AGENTS.md` no OpenCode), não no do projeto. No do projeto, entraria em todo clone de todo colega e seria pago em toda
chamada de todos.

---

## 18. Alterar o kit sem quebrar os projetos

### A regra que sustenta tudo

**Nada de outro projeto nem dado pessoal entra no kit.** Nem nome de sistema, de cliente, de
entidade, de método ou de tabela, nem e-mail ou caminho de uma máquina. O que é específico de um
projeto vira lacuna a preencher na instalação.

Quem segura a regra é a trava de genérico, o `verificar-generico.sh`, que só existe no kit: roda no
commit e no push, pelos hooks de `.githooks/`, e no CI, a cada push, sobre a árvore de cada commit novo. Sem lista, e também no CI, ela acusa
e-mail, pasta pessoal, pasta de projeto no servidor, segredo (chave, token, chave privada, senha
dentro de URL), CPF, CNPJ, celular e domínio de órgão público. Com a lista local, que fica fora do
repositório, acusa os nomes dela, e barra o commit e o push quando um projeto ao lado do kit não está
na lista. Como ligar os hooks e
preencher a lista está no [`LEIA-ME.md`](LEIA-ME.md#a-trava-de-genérico).

### Para quem mantém o kit

Cada projeto tem cópias instaladas que não se atualizam sozinhas, e uma mudança aqui pode quebrar
todos de uma vez. O que fazer ao acrescentar uma peça, os testes que provam a mudança, a avaliação
do agente e o lançamento de uma versão estão no [`LEIA-ME.md`](LEIA-ME.md), que é escrito para quem
mexe no kit.

---

## 19. Problemas comuns

Esta seção cobre os sintomas do dia a dia do ambiente já instalado. Os problemas de **instalar,
atualizar e remover** têm lista própria, gerada de `instalador/problemas.py`, e o mesmo conteúdo sai
por `./prumo problemas` (ou `npx @bsdesenv/prumo@1.14.0 problemas`) e está em [PROBLEMAS.md](../PROBLEMAS.md).

| Sintoma | Causa provável | Como resolver |
|---|---|---|
| `prumo: já existe aqui algo chamado prumo, que é seu; o atalho não foi criado. Use npx @bsdesenv/prumo.` | Há na raiz uma pasta, um link ou um arquivo `prumo` que não é o do kit | Use o `npx`: nada seu foi tocado. Para ter o `./prumo`, dê outro nome ao seu e rode `npx @bsdesenv/prumo@1.14.0 atualizar --aplicar` |
| Não há `./prumo` na raiz | O projeto foi instalado por uma versão anterior, ou o ambiente à parte ainda não foi recebido com a versão nova | `npx @bsdesenv/prumo@1.14.0 atualizar --aplicar`; no ambiente à parte, o `ambiente receber` também o traz |
| O terminal não acha o comando `prumo` | O terminal não procura programas na pasta atual | Digite `./prumo`, na raiz do projeto |
| `prumo: faltam arquivos do prumo neste projeto (spec/_fontes)` | O `spec/_fontes/frentes.sh` sumiu da pasta | `./prumo atualizar --aplicar` |
| O colega e você têm specs diferentes do mesmo projeto | Alguém pediu a frase num clone sem a `spec/`, e a instalação escreveu outra do zero | Fique com uma só: a de quem já usava, pelo pacote do `backup.sh` dele. Para não voltar a acontecer, versione a spec (seção 17.3) |
| O agente não acha o kit pela frase | O kit não está na raiz da pasta dos projetos | Clone-o lá, ou diga no pedido onde ele está; para os blocos dos roteiros, `export PRUMO=<caminho>` |
| O rodapé de contexto e custo não aparece | Falta `python3`, ou o bloco `statusLine` não está no `settings.json` | `python3 -V`, e teste com `echo '{"model":{"display_name":"x"},"transcript_path":""}' \| python3 .claude/statusline.py` |
| O `pre-commit` ou o `commit-msg` não bloqueia nada | O hook não foi ativado | `git config core.hooksPath spec/_fontes/hooks` |
| O `commit-msg` bloqueia um commit legítimo pela spec | O gatilho não sabe se a spec já descreve o que mudou | `git commit -m "..." -m "Spec-OK: <motivo>"` — mas confira antes se a spec realmente não precisava mudar |
| O `commit-msg` reclama da spec toda vez | Gatilho largo demais | Ajuste `GATILHOS` no `spec-acompanha`, ou troque o modo de `*` para `A` |
| Outros hooks do projeto pararam de funcionar | `core.hooksPath` substitui `.git/hooks/` inteiro | Mova os hooks antigos para `spec/_fontes/hooks/` |
| Todo commit é recusado com "Rode: npm install" | Clone novo, num projeto que versiona pelo commit | `npm install` |
| O check de release fica vermelho no PR ou MR | O commit do topo não tem tag `v*`, ou a tag subiu depois dele | Rodar o release e `git push --follow-tags`; se a tag já subiu, rodar o job de novo |
| O push pelo botão do editor subiu o commit e não a tag | `push.followTags` desligado: o sincronizar do VS Code só leva tag com `git.followTagsWhenSync` | `git config push.followTags true`, e um `git push --follow-tags` para a tag que ficou |
| O `spec-analyze` reporta "não se aplica" em tudo | Alguém rodou o `COMO-REPLICAR` por cima de um ambiente existente | Restaure do backup e use o `ATUALIZAR.md` |
| O agente ignora a `spec/` e pergunta o básico | A entrevista do passo 4 ficou rasa | Volte ao `produto.md` e ao `estado.md` e preencha o que ficou vago |
| Toda tarefa pequena parece cara | Os arquivos dos subagentes não existem | `ls .claude/agents/ .opencode/agents/` e compare com a tabela de `roteamento.md` |
| Uma tarefa rodou num subagente embutido, no modelo caro | `Agent(claude)`, ou outro embutido, fora do `deny` do `settings.json` | `grep -c 'Agent(claude)' .claude/settings.json` tem que devolver 1; se não, acrescente ao `deny`, ao lado de `Explore`, `Plan` e `general-purpose` |
| O portão sai vermelho com `instancia incompleta` | O bloco de variáveis do `verificar-entrega.sh` ainda tem o marcador `<...>` do kit | Preencha a variável que a mensagem nomeia, no topo do arquivo; para desligar uma etapa, deixe a variável vazia de propósito |
| O `CLAUDE.md` aparece duas vezes no contexto do OpenCode | A linha `"instructions"` no `opencode.json` | Remova a linha: o OpenCode já lê `AGENTS.md` e `CLAUDE.md` sozinho |
| A auditoria acusa nomes que existem | O inventário comprime famílias (`foo_*`) em vez de listar um por linha | Liste cada nome por extenso, uma por linha |
| Material de IA apareceu no `git status` | O ignore não cobre, ou o arquivo já estava rastreado | Confira com `git check-ignore -v <caminho>` e `git ls-files docs/` |

---

## 20. Mapa de arquivos do kit

```
README.md                   # a porta de entrada: requisitos, instalar, atualizar e usar
COMO-REPLICAR.md            # roteiro de INSTALAÇÃO (projeto que nunca teve)
ATUALIZAR.md                # roteiro de ATUALIZAÇÃO (projeto que já tem)
CHANGELOG.md                # uma seção por versão; cada versão é uma tag
LICENSE                     # MIT
.gitignore                  # o que não vai ao git: caches, pacote, estudos e resultados de avaliação

docs/
├── DOCUMENTACAO.md         # este arquivo: a referência técnica completa
├── LEIA-ME.md              # para quem mantém o kit: como mudar sem regredir
├── plans/                  # os planos datados, um por mudança de decisão, com índice
└── estudos/                # material de trabalho (fora do git)

maquina.json                # o manifesto das cópias diretas, das instâncias e do catálogo de opcionais
package.json                # o pacote npm: versão, bin, files e o prepack
instalar.py                 # a linha de comando da instalação: respostas, perguntas e etapas
atualizar.py                # a parte mecânica das duas portas: diagnostica e traz as cópias diretas
remover.py                  # a remoção: tira o que o kit pôs, e só isso
painel.py                   # a entrada do `prumo painel`; o miolo é o instalador/painel/
conferir-maquina.sh         # o primeiro comando dos roteiros: git, bash, python3 e o runtime
testar.sh                   # todos os harnesses do kit, o mesmo que o CI roda a cada push
backup.sh                   # empacota a camada de IA fora do repositório
verificar-generico.permitidos  # as exceções da trava de genérico, lidas na raiz do repositório

bin/prumo.mjs            # o shim do npx: caminho, --version, a ajuda e o repasse ao Python
instalador/                 # as etapas do instalador: respostas, perguntas, ações, cópias, git e pendências
instalador/painel/          # o painel: a leitura do projeto, as telas e os avisos (seção 8B)
skills/ambiente-ia/SKILL.md # o roteador: acha o kit, confere se o projeto tem o ambiente e escolhe o roteiro
historico/                  # o histórico gerado para o modo pacote (fora do git)
tests/                      # os harnesses do kit, um por módulo; o testar.sh acha todos pelo nome

pecas/                      # tudo o que vai ao projeto
├── spec/                   # o pipeline e as skills de spec, mais os templates
├── claude/                 # o lado Claude Code: settings, agentes (gerados), hooks, rodapé e medidores
├── opencode/               # o lado OpenCode: agentes (gerados), plugin e package.json
├── hooks/                  # os git hooks: pre-commit, commit-msg, aviso-painel, pre-push, post-checkout, post-merge e spec-acompanha
├── scripts/                # o que vai ao spec/_fontes/: verificadores, instalar-review, fixtures e harnesses
├── mcp/                    # os dois arquivos de configuração de MCP
├── ci/                     # o modelo do check de release no PR (GitHub) ou MR (GitLab)
└── memory/                 # as memórias do runtime, mais o índice

manutencao/                 # só de quem mantém o kit; nada daqui vai ao pacote
├── verificar-generico.sh   # a trava de genérico; ao lado, os verificadores de versão, de links da doc e do shellcheck
├── agentes/                # fonte única dos agentes: corpo e cabeçalho por runtime
├── gerar-agentes.py        # escreve os agentes de pecas/claude/ e pecas/opencode/ a partir da fonte
├── gerar-historico.py      # o histórico que vai no pacote, no prepack
├── historico-retido        # versões antigas que o pacote leva sem conteúdo
└── avaliacao/              # medição de qualidade do kit

.github/workflows/          # o CI do próprio kit: testar e publicar
.githooks/                  # os hooks do próprio kit: trava de genérico e Conventional Commits
```

**O portão do kit.** `sh testar.sh` roda todos os harnesses. Verde, imprime só o resumo (`testar: N harnesses
verdes`); com `sh testar.sh -v`, cada harness verde ganha a sua linha. Com testes nos argumentos (`sh testar.sh
<testes>`), só eles rodam, ao mesmo tempo, sem exigir os ganchos nem a lista de termos: é a verificação de uma tarefa,
e a última linha diz `parcial`. O portão é sem argumentos. A falha aparece igual nos dois modos, e a
linha dela diz como o harness saiu: `FALHA  <arquivo> (código N)` ou, com código acima de 128,
`FALHA  <arquivo> (código N: morto pelo sinal N-128)`. Abaixo vêm os casos que falharam e o fim da saída, ou
`(saída vazia)` quando o harness não imprimiu nada.

### Onde continuar

| Quero | Leia |
|---|---|
| Instalar em um projeto | [`COMO-REPLICAR.md`](../COMO-REPLICAR.md) |
| Atualizar um projeto | [`ATUALIZAR.md`](../ATUALIZAR.md) |
| Entender o instalador, as perguntas e a publicação | [seção 16B](#16b-o-instalador-por-linha-de-comando) |
| Mudar o próprio kit | [`LEIA-ME.md`](LEIA-ME.md) |
| Ver o pipeline em detalhe | [`pecas/spec/SKILL.md`](../pecas/spec/SKILL.md) |
| Ver as checagens da auditoria | [`pecas/spec/analyze/SKILL.md`](../pecas/spec/analyze/SKILL.md) |
| Ver as regras de custo, com os números | [`pecas/spec/templates/operacao-barata.md`](../pecas/spec/templates/operacao-barata.md) |
| Ver como se decide a profundidade | [`pecas/spec/templates/roteamento.md`](../pecas/spec/templates/roteamento.md) |
