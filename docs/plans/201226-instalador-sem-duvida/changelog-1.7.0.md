## v1.7.0

Rascunho para o dono aprovar no lançamento. O número, a data e o `CHANGELOG.md` saem no lançamento.

- **Uma pergunta para o ambiente de IA.** A tela pergunta "Onde fica o ambiente de IA deste projeto?", com três atalhos e o Personalizado. Embaixo de cada um, em linguagem simples: o que entra nos commits, o que a equipe vê e se serve para frentes com outro dev. **Mudança de comportamento: antes, a tela mostrava "ignorar" e "versionar"; agora, a pergunta é esta. Quem já instalou não sente nada, o `kit.json` antigo não é regravado, e as flags `--ignorar` e `--versionar` seguem valendo. A flag nova é `--ambiente`.** (plano 141226-2-ambiente-f1-escolha-por-grupo)

- **Destino por grupo, sem tocar no `.gitignore`.** As linhas do ambiente vão ao `info/exclude` do projeto, e o `.gitignore` não ganha linha. **Mudança de comportamento: as linhas que o kit escreveu pela escolha anterior saem; um arquivo já rastreado que passa a ficar fora pede o `git rm --cached`, como antes.** (plano 141226-2-ambiente-f1-escolha-por-grupo)

- **Trocar depois mostra antes; o remover desfaz.** Trocar o ambiente no `atualizar` mostra, antes do sim, que os arquivos saem do índice e que o commit aparece no histórico. O `remover` tira do `info/exclude` as linhas que o kit escreveu. **Mudança de comportamento: a troca só aplica depois da prévia e do sim.** (plano 141226-2-ambiente-f1-escolha-por-grupo)

- **Commit sem marca do kit.** Com a mensagem neutra, o `commit-msg` recusa as marcas do kit (`Plano:`, `Frente:`, `Spec-OK:`, `Doc-OK:` e o `T-NNN`) e diz o motivo. A tarefa vai pela variável `PRUMO_TAREFA=T-NNN`, que não entra na mensagem. O escape `SPEC_OK="<motivo>"` (10 caracteres ou mais) fica registrado no ambiente. O safety-net barra o acidente no commit do agente. **Mudança de comportamento: com a mensagem neutra, o commit não leva marca do kit. Com a mensagem `kit`, ou sem ela, tudo segue como hoje.** (plano 141226-2-ambiente-f1-escolha-por-grupo)

- **Aviso quando o hook do kit não está ligado.** O `aviso-travas` diz que, nesse caso, a guarda da mensagem só vale pelo safety-net, e como religar. **Mudança de comportamento: antes, esse aviso não existia; agora ele sai.** (plano 141226-2-ambiente-f1-escolha-por-grupo)

- **Mapa local do commit.** O `post-commit` grava `T-NNN` e o sha num mapa local, e o `post-rewrite` troca o sha depois de rebase ou de `commit --amend`. **Mudança de comportamento: sem `PRUMO_TAREFA`, o commit sai com aviso de que ficou sem tarefa, e nada é gravado.** (plano 141226-2-ambiente-f1-escolha-por-grupo)

- **O medidor diz quando não mede.** O retrabalho da sessão conta os commits pelo mapa. **Mudança de comportamento: antes, com a mensagem neutra, o retrabalho saía sem os commits. Agora, sem mapa ou sem entrada, a linha diz "não medido" com o motivo, em vez de zerar.** (plano 141226-2-ambiente-f1-escolha-por-grupo)

- **A linha citada diz quando o plano está fora do git.** **Mudança de comportamento: antes, um plano fora do git não dava aviso e o `pode-sair` o pulava calado. Agora sai o aviso "linha citada não conferida: o plano não está no git".** (plano 141226-2-ambiente-f1-escolha-por-grupo)

- **A trava de commit soma o que fica fora.** Com os planos fora do projeto, a lista fixa da trava ganha o que o grupo põe fora, e o `docs/` vira `docs/plans/`. **Mudança de comportamento: um arquivo em `docs/` que não é de planos passa a ser aceito pela trava.** (plano 141226-2-ambiente-f1-escolha-por-grupo)

- **Atalho 4: o ambiente num repositório à parte.** A tela e as flags (`--ambiente aparte`, `--destino planos=aparte`) oferecem o quarto atalho, com o aviso de que o plano e a spec vão a um repositório à parte, sem servidor até o dev escolher. O ambiente fica numa pasta do próprio usuário, fora do projeto. **Mudança de comportamento: o projeto não ganha `.git` novo, e o `git status` do projeto sai vazio. Fora de um repositório git, o atalho recusa com o motivo.** (plano 151226-ambiente-f2-repositorio-a-parte)

- **Trocar para o atalho 4 mostra antes e não perde nada.** A prévia diz, antes do sim, o que nasce ou fica, o que sai do índice do projeto e o commit que isso deixa no histórico. **Mudança de comportamento: voltar do atalho 4 para o 3 deixa o repositório à parte intacto e desligado; nada é apagado.** (plano 151226-ambiente-f2-repositorio-a-parte)

- **O comando `prumo ambiente`.** Sete subcomandos: `iniciar`, `estado`, `salvar`, `remoto`, `enviar`, `receber` e `clonar`. Todos mexem só no ambiente à parte, e o git do projeto não muda. O `estado` mostra a ligação, o servidor, o que não foi salvo e o que não foi enviado, e alerta quando há divergência. **Mudança de comportamento: é comando novo. Projeto sem grupo à parte sai 1, com a instrução de escolher o atalho 4; subcomando desconhecido sai 2.** (plano 151226-ambiente-f2-repositorio-a-parte)

- **O `remover` desliga e não apaga o histórico.** **Mudança de comportamento: o ambiente à parte fica com o commit. O relatório diz o caminho dele, se há "1 commit não enviado" ou "sem remoto", e o comando para apagá-lo à mão.** (plano 151226-ambiente-f2-repositorio-a-parte)

- **O envio varre antes do push.** O `enviar` procura segredos, termos da lista e arquivos binários nos commits que o servidor ainda não tem. Recusa com o commit, o `arquivo:linha` e o tipo, com o valor mascarado. Antes do push, a saída diz o host, quantos commits, os arquivos e os metadados da ponte que vão junto. **Mudança de comportamento: um achado recusa o envio, e o servidor não recebe nada. Só num terminal, o `--aceitar` grava o motivo e deixa passar.** (plano 151226-ambiente-f2-repositorio-a-parte)

- **O servidor é escolha do dev, no terminal.** O `remoto` pede a confirmação com o aviso de saída de dado antes. Uma URL nova apaga os refs de rastreio e pede a confirmação de novo. **Mudança de comportamento: sem terminal, o `remoto` sai 1 e diz que quem escolhe é o dev. O `enviar` para um host que não é o confirmado recusa antes do push.** (plano 151226-ambiente-f2-repositorio-a-parte)

- **O `receber` só avança.** **Mudança de comportamento: com divergência, ou com arquivo que o avanço tocaria sujo, o local fica intacto e a saída é 3. Sem servidor, avisa e sai 0; com o servidor fora, sai 4.** (plano 151226-ambiente-f2-repositorio-a-parte)

- **O `clonar` traz o ambiente sem pisar em nada.** Os arquivos do ambiente aparecem no projeto e o repositório à parte fica ligado. **Mudança de comportamento: recusa (1) se o `origin` do projeto difere do gravado na ponte, ou se um arquivo do ambiente já existe no projeto e é diferente, e nada fica criado pela metade.** (plano 151226-ambiente-f2-repositorio-a-parte)

- **A ponte liga o ambiente ao código.** Cada commit do ambiente leva `Codigo-HEAD`, `Codigo-Origem` e `Codigo-Integracao`, sem usuário nem senha. A linha citada e o medidor medem pela ponte, e o mapa publicado vai a `docs/plans/mapa-tarefas.tsv`. **Mudança de comportamento: um plano no repositório à parte, com ligação, mede a linha citada; sem ligação, sai o aviso com o motivo.** (plano 151226-ambiente-f2-repositorio-a-parte)

- **O `kit.json` diz onde mora o ambiente.** O `git.resumo` diz, em linguagem simples, onde mora cada parte, e para o repositório à parte diz "sem remoto" ou o servidor confirmado, sem caminho local nem credencial. **Mudança de comportamento: o `estado` alerta quando o resumo não bate com o real.** (plano 151226-ambiente-f2-repositorio-a-parte)

- **Terminar a instalação sabendo o que fazer (US-2500).** O fim tem três blocos, nesta ordem: o que foi feito, o "Falta você" e a frase para colar no agente. O "Falta você" traz só os passos do dev, numerados e com o comando copiável; as pendências do agente aparecem como contagem, com a linha que diz onde está a lista inteira. Com um grupo à parte, o item "Levar o ambiente a um servidor (opcional)" explica como criar o repositório e ligá-lo com `ambiente remoto <URL>`. **Mudança de comportamento: o fim deixa de numerar as pendências do agente. Com `--sem-perguntas`, a trava e o que ficou sem resposta não são assumidos: viram passo do dev, com o comando que responde.** (plano 201226-instalador-sem-duvida)

- **O Recomendado é pronto num Enter (US-2501).** O Recomendado faz 3 perguntas: os assistentes, "Como você quer instalar?" e "Instalar agora?". Os modelos do OpenCode ficam sem resposta e viram o passo "Escolher os modelos que ficaram sem resposta" no fim. O Resumo diz o que o Recomendado assumiu e como trocar: com a seta para trás, ou com a flag de cada linha. **Mudança de comportamento: antes, o Recomendado tinha 6 perguntas, com as de modelo do OpenCode; agora são 3. O Personalizado segue com as 10 telas de modelo.** (plano 201226-instalador-sem-duvida)

- **Tudo em português simples (US-2502).** As frases são curtas, e o nome interno aparece só entre parênteses, depois do nome simples. A ajuda do `instalar`, do `atualizar`, do `remover`, do `problemas` e do `ambiente` sai toda em português, e começa pelos exemplos. Um erro de flag desconhecida, ou de valor fora da lista, sai com o conserto e com saída 2. O `ambiente estado` termina com "Próximo passo:". **Mudança de comportamento: o texto de tela, de fim e de ajuda muda. Antes, a ajuda saía em inglês ("usage:", "options:"). Os códigos de saída do `ambiente` seguem 0, 1, 2, 3 e 4.** (plano 201226-instalador-sem-duvida)

- **Cancelar sai limpo (US-2503).** Esc ou Ctrl-C em qualquer pergunta sai com 130 e a linha "instalação cancelada: nada foi escrito", com o comando para recomeçar. Interrompido durante a escrita, o instalador diz quantas ações foram aplicadas, e rodar de novo refaz só o que falta. **Mudança de comportamento: o cancelamento sai 130 e não deixa nada escrito. Nenhum erro de uso despeja a pilha.** (plano 201226-instalador-sem-duvida)

- **A documentação mostra o que o prumo faz hoje (US-2504).** O bloco do instalador no site e as telas do README, da documentação, do `COMO-REPLICAR.md` e do `ATUALIZAR.md` saem da saída real do instalador, e nenhuma frase aposentada fica nesses arquivos. O README, a documentação e o site dizem que o prumo serve a qualquer stack, que o agente propõe o que a stack pede no segundo passo e que só grava o que o dev aceitar. **Mudança de comportamento: nenhuma no comando; a documentação passa a bater com a tela.** (plano 201226-instalador-sem-duvida)

- **Cada projeto recebe só o que é dele (US-2505): o prumo não instala servidor de stack.** O `.mcp.json` do Claude Code traz só o `chrome-devtools-mcp` e o `context7`, e o `opencode.json` do OpenCode não traz mais o bloco `mcp`. O instalador não detecta nem pergunta a stack. No segundo passo, o agente propõe o servidor que a stack pede, um de cada vez, dizendo o que ele faz, o que roda na máquina e de onde vem. Ele grava só com o sim do dev, e anota no `AMBIENTE-IA.md` quando não há sim. Um projeto com o marcador de caminho sem preencher recebe o passo "Falta você" que manda apagar a entrada ou pôr o caminho certo. **Mudança de comportamento: quem já tinha uma stack configurada segue com o seu. O `atualizar` não troca o que o agente ligou, e os quatro arquivos ficam iguais, byte a byte.** (plano 201226-instalador-sem-duvida)

- **Aviso do max após 50 respostas seguidas.** O aviso de contexto passa a sair quando o esforço está no max depois de 50 respostas seguidas. **Mudança de comportamento: aviso novo.** (plano 141226-consumo-tres-melhorias)

- **Linha Bash por tamanho no medidor.** O medidor de consumo mostra a linha de Bash por tamanho, com o teto configurado ou o padrão rotulado. **Mudança de comportamento: linha nova no medidor.** (plano 141226-consumo-tres-melhorias)

- **Aviso do OpenCode 2.x no instalar.** O instalar avisa quem tem o OpenCode 2.x, no terminal e fora dele: nessa versão, a trava e os plugins do kit não carregam. **Mudança de comportamento: antes, só o `atualizar` avisava; agora o instalar avisa também.** (plano a confirmar: commit dd21a2a, sem tarefa no plano)

- **Terminal sem tamanho.** Um terminal que informa 0 colunas e 0 linhas cai na tela de 80x24, e a tela do instalar não corta as linhas. **Correção.** (plano a confirmar: commit f385c32, sem tarefa no plano)
