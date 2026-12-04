# Plano 2: kit genérico e independente

> 19/11/2026 · kit `prumo` · status: pendente em 04/12/2026, a entrega 9 está "Em parte" (seção 9, última linha): a prova de instalar só com o pedido rodou no OpenCode e falta a do Claude Code; a trava de genérico já está no kit (`manutencao/verificar-generico.sh`, `tests/verificar-generico.test.sh`)
> Plano 2 de 5 do [programa](191126-programa-kit-compartilhavel.md). Pronto quando: nenhum nome de
> outro projeto nem dado pessoal na árvore, com uma trava que impede a volta; o kit não depende de
> nenhum outro projeto; quem clona o kit na raiz da pasta dos projetos instala e atualiza qualquer
> projeto só com o pedido "Instale o ambiente de IA a partir do projeto prumo", sem passo de
> máquina; e a parte mecânica da instalação tem prova no CI. Versão: v1.5.0.

## 1. Onde está hoje

- **Nomes e dados pessoais na árvore:**
  - o nome de um projeto de cliente num parecer (`docs/plans/131126-f1-custo.md:96`);
  - o primeiro nome do autor num teste (`claude/medir-consumo.test.py:941`);
  - a narrativa pessoal do repositório e do backup (`LEIA-ME.md:9`);
  - o caminho desta máquina em 8 arquivos: `ATUALIZAR.md`, `COMO-REPLICAR.md`, `DOCUMENTACAO.md`,
    `LEIA-ME.md`, `skills/ambiente-ia/SKILL.md`, `spec/consumo/SKILL.md`,
    `memory/spec-e-a-fonte-de-verdade.md` e um plano;
  - o container de desenvolvimento citado em 8 arquivos fora dos planos, e o módulo de vídeo em
    outros 8, mais 3 planos inteiros sobre ele.
- **A regra "nada com nome de projeto" é um grep manual,** e falhou de novo em 17/11, num parecer.
- **Acoplamento com outros projetos:**
  - o kit se acha pelo caminho padrão desta máquina, e o `atualizar.py` grava esse caminho no
    `kit.json` do projeto, que o `aviso-kit.py:28` lê, mesmo quando o `kit.json` vai ao git;
  - o Passo 8 do `COMO-REPLICAR` (linhas 449 a 455) põe no arquivo de instrução do projeto a linha da
    lista de ferramentas do container;
  - o `pre-commit` carrega a regra do cenário do módulo de vídeo (`hooks/pre-commit:97-124`), com os
    casos no `versionamento.test.sh`;
  - o comentário do `mcp/mcp.json` explica a porta do navegador pelo container.
- **A porta de instalação não tem prova automática.** O CI prova a atualização nos quatro cenários da
  F2, mas nada roda a parte mecânica da instalação: um `cp` que some do Passo 6 só aparece na próxima
  instalação real.
- **O usuário faz à mão o que o agente poderia fazer** (achado de 19/11): clonar o kit, que o README
  nem diz onde; copiar a skill gatilho para a máquina; rodar o teste da porta, que a skill já roda;
  trazer o kit em dia com `git pull`, que só o `start.sh` do container faz; e rodar os comandos do git
  que o agente só imprime (`COMO-REPLICAR.md`, Passo 7). E o `COMO-REPLICAR.md` não conferia a porta:
  o agente que o abrisse direto instalava por cima. Isso foi corrigido em 19/11, fora deste plano.

## 2. Decisões

1. **Trava de genérico, em duas camadas:**
   - **Padrões que não precisam de lista**, no CI e no hook do kit: e-mail fora de domínio de
     exemplo; caminho de pasta pessoal com nome de usuário (`/home/<nome>/`, `/Users/<nome>/`,
     `C:\Users\<nome>\`); e, nas mensagens de commit, a marca de coautoria de IA. As exceções
     legítimas ficam num arquivo de permitidos, no kit: os domínios de exemplo, os nomes de usuário
     de mentira (como o `x` de `claude/medir-consumo.test.py:226`) e o e-mail que
     `hooks/versionamento.test.sh:190` usa para provar que o `commit-msg` recusa a marca.
   - **Termos de uma lista local**, fora do repositório, em `~/.config/prumo/termos-proibidos` (ou
     dentro de `$XDG_CONFIG_HOME`, se definido): nomes de projetos, de clientes e de pessoas, e-mails
     e caminhos desta máquina, uma expressão por linha. Lista dentro do kit seria o próprio
     vazamento. Termo específico, nunca palavra comum: "cenário", por exemplo, é palavra do kit
     inteiro.
2. **Onde a trava roda.** `verificar-generico.sh`, só do kit (não entra no `maquina.json`), com um
   modo para a árvore e um para a mensagem. Um `pre-commit` e um `commit-msg` do próprio kit, em
   `.githooks/`, ligados em cada clone com `git config core.hooksPath .githooks`, que o LEIA-ME manda
   rodar. No CI, a árvore inteira a cada push, e a mensagem só dos commits do push ou do PR: o
   histórico antigo guarda marcas e nomes, e fica como está.
3. **Clonar e pedir, sem passo de máquina** (decidido com o usuário em 19/11, depois deste plano). O
   usuário clona o kit na raiz da pasta dos projetos e, em qualquer projeto, no Claude Code ou no
   opencode, pede: "Instale o ambiente de IA a partir do projeto prumo". A frase é o ponteiro: o
   agente acha o kit na pasta de cima e segue. A mesma frase atualiza, porque a porta sai do
   diagnóstico. Nada se instala na máquina: a skill gatilho deixa de ser copiada para
   `~/.claude/skills/`, e o arquivo dela fica no kit como o roteador. Para isso não depender de
   improviso:
   - **Entrada do agente.** O README do kit, que é o que o agente lê ao achar a pasta, aponta o
     roteador (`skills/ambiente-ia/SKILL.md`). Ele acha o kit pela própria pasta, roda o teste da
     porta e manda ler o roteiro inteiro.
   - **Os dois roteiros conferem a porta no topo** e param se não forem o caso. Feito em 19/11.
   - **A máquina se confere dentro do roteiro.** `conferir-maquina.sh`, na raiz do kit, é o primeiro
     comando dos dois roteiros. Git, bash e `python3` abaixo da versão mínima que o código exige saem
     com erro e a mensagem do que instalar; node e o CLI do OpenCode só geram aviso, e o OpenCode na
     2.x avisa que a trava some; Windows fora do WSL e macOS recebem uma linha de informação. Não
     escreve nada. O esforço: o `settings.json` do projeto já traz `effortLevel: high`; o
     `modelSettings` da máquina se confere na execução, e o que faltar o agente diz o que pôr, sem
     escrever nas configurações do usuário, que é a regra do kit.
   - **A atualização traz o kit em dia.** Na porta de atualização, antes do diagnóstico, o roteador
     roda `git -C "$K" pull --ff-only` com o clone limpo; sujo ou divergente, avisa e segue com o kit
     como está.
   - **O agente roda os comandos do git.** `core.hooksPath`, `push.followTags` e o `npm install`
     deixam de ser impressos para o usuário: o agente confere os hooks em uso (`ls .git/hooks/`),
     pergunta se houver algum e roda, com a aprovação do usuário no aviso de permissão. Sai a regra
     "não escrever em `.git/`" do Passo 7 do `COMO-REPLICAR` e o equivalente no `ATUALIZAR`.
   - **O aviso de versão nova sem quem traga o kit.** Hoje o `aviso-kit.py` só vê tag nova porque o
     `start.sh` do container atualiza o kit a cada subida. Sem isso, ou o aviso busca as tags uma vez
     por dia, com tempo curto e calado em falha, ou a busca fica no pedido de atualizar: decidir na
     execução, com harness.
4. **Ordem de busca do kit, igual em todo lugar:** `PRUMO`, para quem clonou fora da convenção;
   depois, subir a partir do projeto até a pasta que tem `prumo/COMO-REPLICAR.md` (ou
   `.prumo/`, o nome de hoje nesta máquina); depois, só no `aviso-kit.py`, o caminho antigo do
   `kit.json`, para os projetos que ainda o têm; sem nenhum, a mensagem diz para clonar o kit na raiz
   da pasta dos projetos. Usam essa ordem o roteador, os blocos `K=` do `COMO-REPLICAR` e do
   `ATUALIZAR`, a skill `consumo` e o `aviso-kit.py`. O `atualizar.py` para de gravar o caminho no
   `kit.json`. A doc ensina a pasta `prumo`, o nome que o clone cria: pasta oculta não aparece num
   `ls` simples, e o agente que procura pela frase pode não achá-la.
5. **Instrução de máquina mora na máquina.** A linha de ferramentas sai do Passo 8. A doc do plano 3
   explica, sem citar ambiente nenhum, que instrução válida para a máquina inteira vai no arquivo de
   instrução do usuário (`~/.claude/CLAUDE.md`, que o OpenCode também lê quando não há um
   `~/.config/opencode/AGENTS.md`). Projeto que já tem a linha fica com ela: o kit não sabe dela.
6. **Ponto de extensão do `pre-commit`.** Depois das regras dele, o `pre-commit` roda cada arquivo de
   `spec/_fontes/hooks/pre-commit.d/`, em ordem alfabética. Arquivo sem permissão de execução barra
   com mensagem, porque trava com peça que não roda não é trava. Código diferente de 0 barra. Sem a
   pasta, nada muda. A regra do cenário e os casos dela saem do kit.
7. **A porta de instalação ganha prova no CI.** O CI roda a parte mecânica da instalação, o
   `conferir-maquina.sh` e o bloco do Passo 6, num projeto de fixture sem spec e com o kit na pasta de
   cima, com as lacunas que o agente preencheria já preenchidas pela fixture, e em seguida roda os
   harnesses instalados.
8. **Limpeza.** Nome vira descrição genérica. Nos planos, muda só o nome, nunca o raciocínio, porque
   plano é histórico. Os três planos do módulo de vídeo saem do kit, com as linhas deles no índice. O
   exemplo de caminho da memória passa a usar um caminho neutro. **Exceção, pedida pelo usuário em
   19/11, depois deste plano:** o README aponta o container de desenvolvimento como ambiente pronto e opcional, com o
   link e uma linha em itálico do que ele é. Citar não é depender: o kit não lê nem chama nada dele.
   A trava de genérico aceita essa citação, e o como se decide na entrega 1.
9. **O container de desenvolvimento larga o kit** (decidido com o usuário em 19/11). O `start.sh`
   deixa de clonar e atualizar o kit, e o `entrypoint.sh` deixa de instalar a skill gatilho: o kit
   chega pelo clone do usuário, como em qualquer máquina. A mudança é no repositório do container, com
   o OK do usuário, feita antes de esta máquina renomear a pasta, para o `start.sh` não clonar de novo
   a `.prumo`. O README do kit segue apontando o container como ambiente pronto e opcional
   (decisão 8), sem dizer que ele instala o kit.

## 3. Entregas

| # | Entrega | Prova |
|---|---|---|
| 1 | Trava de genérico: `verificar-generico.sh`, o arquivo de permitidos, `.githooks/pre-commit` e `.githooks/commit-msg`, o passo do CI e a seção do LEIA-ME para quem mantém o kit | `verificar-generico.test.sh`, com fixtures em `testes/generico/` (fora de `fixtures/`, que se instala nos projetos) e termos inventados. Reprova: e-mail de aparência real, pasta pessoal com nome, termo de uma lista falsa e mensagem com a marca. Passa: domínios de exemplo, nomes de mentira, mensagem limpa e árvore sem lista local. O passo do CI, rodado localmente num branch descartável com um e-mail plantado, sai vermelho; no main, verde |
| 2 | Árvore limpa (seção 1, primeiro item) | `verificar-generico.sh` verde na árvore inteira, com a lista local preenchida; `sh testar.sh` verde |
| 3 | `conferir-maquina.sh` e a entrada do agente (decisão 3) | `conferir-maquina.test.sh` com stubs no `PATH`: sem git, bash ou `python3`, ou com `python3` abaixo da mínima, sai 1 com a mensagem; sem node, só avisa; com OpenCode 2.x, avisa; não escreve nada além da saída. O CI ganha uma rodada na versão mínima do `python3`. A entrada (README, roteador, a atualização que traz o kit e os comandos do git pelo agente) se prova na entrega 9 |
| 4 | Ordem de busca do kit nos cinco lugares, o `atualizar.py` sem gravar o caminho e o aviso de versão sem quem traga o kit | `aviso-kit.test.py`: acha por `PRUMO`, subindo a partir do projeto (`prumo/` e `.prumo/`, em projeto na raiz e em subpasta) e pelo `kit.json` antigo; sem nenhum, a mensagem; e sabe de tag nova sem ninguém fazer `git pull` no kit. `atualizar.test.py`: depois do `--aplicar`, o `kit.json` não tem caminho |
| 5 | `pre-commit.d` e a saída da regra do cenário | `versionamento.test.sh`: script que falha barra; que passa libera; sem permissão de execução barra com a mensagem; sem a pasta, nada muda. Os casos do cenário saem |
| 6 | A linha de ferramentas sai do Passo 8, e o comentário do `mcp/mcp.json` fica genérico | `verificar-generico.sh` verde, com o container na lista local e a citação do README aceita (decisão 8) |
| 7 | Porta de instalação no CI (decisão 7) | O CI roda o `conferir-maquina.sh` e o bloco do Passo 6 num projeto de fixture sem spec, com o kit na pasta de cima, e, em seguida, os harnesses instalados: todos verdes. Mutação: apagar um `cp` do Passo 6 deixa o CI vermelho |
| 8 | Versão v1.5.0 | `sh testar.sh` e CI verdes |
| 9 | Prova de instalação e de atualização | Numa máquina com `HOME` novo, sem `PRUMO` e sem skill gatilho, nos dois runtimes: clone do kit na raiz da pasta dos projetos e o pedido "Instale o ambiente de IA a partir do projeto prumo" numa cópia descartável de um projeto Laravel + Quasar sem spec. A instalação fecha completa sem o usuário rodar comando: ele só responde a entrevista e aprova. A mesma frase num projeto instalado na v1.4.0 atualiza, traz o kit em dia e tira o caminho do `kit.json`, e o aviso de versão acha o kit pela convenção. Num projeto que já tem o ambiente, a frase nunca instala por cima |
| 10 | O container larga o kit e esta máquina se ajusta (decisão 9) | No repositório do container, com o OK do usuário: a subida não clona nem instala nada do kit. Depois, esta máquina renomeia `.prumo` para `prumo` e apaga a skill gatilho de `~/.claude/skills/` |

### Como cada mudança chega ao projeto

| Mudança | Instalação (projeto sem spec) | Atualização |
|---|---|---|
| A frase e o `conferir-maquina.sh` | O usuário só clona o kit e pede; o agente roda a conferência como primeiro passo do roteiro | A mesma frase; a máquina que já usa o kit só renomeia a pasta (entrega 10) |
| Ordem de busca do kit | O roteador e os roteiros já buscam assim | O `atualizar.py` tira o caminho do `kit.json`, e o `aviso-kit.py`, cópia direta, passa a buscar subindo a partir do projeto |
| `pre-commit.d` e a saída da regra do cenário | O `pre-commit` novo é cópia direta, trazida no Passo 6 | Cópia direta, pelo `atualizar.py`. O projeto com o módulo de vídeo fica sem a trava do cenário até o módulo pôr a dele |
| Linha de ferramentas fora do Passo 8 | Não entra mais | O projeto que tem a linha fica com ela |
| Exemplo neutro na memória | A instância nova já sai com ele | Nada a fazer: é só o exemplo do template |
| Trava de genérico e prova da instalação no CI | Não chegam ao projeto: são do kit | Não chegam ao projeto |

A porta de entrada não existe ainda: é o plano 5.

## 4. Ordem

A entrega 1 vem antes da 2, para a limpeza ter régua. Depois 3, 4, 5 e 6; a porta de instalação no CI
(7); a versão (8); o container e esta máquina (10); e a prova (9) por último, já com a máquina como a
de quem chega.

## 5. Fora do escopo

- **Reescrever o histórico.** Decidido em 19/11/2026: os nomes que estão nele são de projeto, não dado
  pessoal, e o que já saiu não se recolhe. A trava vale daqui para frente.
- **O que outros projetos fazem com a interface do kit.** Pôr a linha de ferramentas no arquivo de
  instrução do usuário e pôr uma trava própria no `pre-commit.d` são escolhas de cada um, no
  repositório de cada um.

## 6. Riscos

- **O agente não achar o kit pela frase.** Achar a pasta é a única parte sem roteiro, porque o roteiro
  está nela. Com o kit na raiz da pasta dos projetos, olhar a pasta de cima basta; clonado em outro
  lugar, o agente procura ou pergunta, e o `PRUMO` resolve. A prova 9 roda nos dois runtimes.
- **O agente lê fora do projeto.** Os dois runtimes pedem permissão para abrir a pasta do kit: é uma
  aprovação a mais na primeira vez.
- **O `git config` pelo agente apagar hook em uso.** O `core.hooksPath` troca a pasta inteira: o
  agente confere `.git/hooks/` antes e pergunta se houver hook.
- **O `pull` do kit mudar o kit de todos os projetos da máquina.** Só avançando e só com o clone
  limpo, como o `start.sh` do container faz hoje.
- **O projeto que usa o módulo de vídeo fica sem a trava do cenário** até o módulo pôr a dele no
  `pre-commit.d`, se quiser.
- **Falso positivo da trava.** Termo comum na lista barra texto legítimo: a lista leva só termo
  específico, e o que é permitido mora no arquivo do kit.
- **A fixture da instalação envelhecer.** Ela preenche as lacunas que o agente preencheria; lacuna
  nova no template sem preenchimento na fixture deixa o CI vermelho, que é o aviso certo.

## 7. Rollback

- Kit: `git revert` dos commits.
- Máquina: `prumo` volta a `.prumo`, e a skill gatilho volta a `~/.claude/skills/`.
- Container: `git revert` no repositório dele.
- Projetos: o backup do `atualizar.py`.

## 8. Remoção definitiva

A leitura do caminho antigo no `kit.json`, no `aviso-kit.py`, sai quando nenhum projeto ativo o
tiver, com nota no CHANGELOG da versão que a remover.

## 9. Execução

| # | Situação | Commit | Nota |
|---|---|---|---|
| 1 | Feita | `deee1f0` | O harness monta os achados em tempo de execução, em vez de fixtures em `testes/generico/`: fixture com achado de propósito seria um buraco na trava. A lista local acha-se também pelo `git config prumo.termos`, porque o container perde o `~/.config` na recriação. A mensagem de uma faixa virou o modo `--commits`, que o CI chama e o harness prova |
| 2 | Feita | `b6a1b89` | Com a lista local preenchida nesta máquina, fora do repositório |
| 3 | Feita | `c6d6270` | Mínima do `python3`: 3.8, pela sintaxe dos scripts; nada pede API mais nova. O CI roda os harnesses no 3.8, no ubuntu-22.04. A primeira rodada nele pegou o medidor de consumo, que não lia a data do git no fuso zero (`Z`): corrigido em `d980ba2`, lançado na v1.5.1 |
| 4 | Feita | `6c30268` | O aviso de versão busca as tags uma vez por dia, com a marca gravada antes da busca, e compara pela maior tag, não pela alcançável do clone |
| 5 | Feita | `56772a0` | |
| 6 | Feita | `558fcb5` | |
| 7 | Feita | `7b2b5ed` | Um harness do `testar.sh`, e não um passo próprio do CI: roda também na máquina de quem muda o kit |
| 8 | Feita | (este) | Lançada em 20/11/2026, depois da medição da F1 do mesmo dia |
| 10 | Feita | `7a48a87` (container) | No repositório do container, na branch de trabalho, sem push: a subida não clona nem atualiza o kit, e o boot deixa de instalar a skill gatilho e apaga a que o antigo deixou. Nesta máquina, a skill gatilho saiu de `~/.claude/skills/`, com cópia em `~/backups-ia/`. Em 20/11 o usuário renomeou `.prumo` para `prumo`: não sobrou referência à pasta antiga nem `PRUMO`, e os dois projetos com o kit o acham pela convenção, sem aviso de versão. O commit do container está no `origin/desenv` |
| 9 | Em parte | | Em 20/11, no OpenCode (deepseek-v4.1-flash, US$ 0,30 nas duas sessões), com `HOME` novo, sem `PRUMO` e sem skill gatilho, o kit clonado do GitHub sem credencial e uma cópia de um projeto Laravel + Quasar sem spec: a frase achou o kit na pasta de cima, o README levou ao roteador e o roteador ao `COMO-REPLICAR`; a instalação fechou com o portão verde, a trava de commit ligada e o `kit.json` sem caminho, com o usuário só respondendo a entrevista. A mesma frase, em sessão nova no projeto instalado, seguiu o `ATUALIZAR.md`: `produto.md` intacto, nada instalado por cima. Achado: logo depois da instalação, a atualização ainda portou à mão cinco trechos de instância que a instalação deixou de fora (roteamento, convenções, uma regra, o `AMBIENTE-IA.md` e o `estado.md`): o ciclo pegou, e a rodada no Claude Code mostra se é do modelo. Falta: o Claude Code e a atualização de um projeto na v1.4.0, na rodada paga |

A trava de genérico fechou verde na árvore inteira, com a lista local, no commit da entrega 3, e os
hooks do kit estão ligados neste clone.

