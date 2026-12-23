## v1.7.0

Rascunho para o dono aprovar no lançamento. O número, a data e o `CHANGELOG.md` saem no lançamento.

- **Basta dizer "continue a instalação do prumo".** O projeto ganha a skill `prumo` (`.claude/skills/prumo/SKILL.md`), com o Claude Code, com o OpenCode ou com os dois. Ela lê a versão no `spec/_fontes/kit.json`, acha a pasta do kit pelo `npx` e segue o roteiro; também continua a atualização ("continue a atualização do prumo"), atualiza para a versão nova e diz o que falta. Só roda o `npx` quando a versão são três números separados por ponto; em qualquer outra forma, pergunta. Ela não dispensa nenhuma confirmação do assistente. O `atualizar --aplicar` leva a skill ao projeto já instalado, e o projeto só com OpenCode deixa de ser lido como projeto com Claude Code por causa das pastas da trava. **Mudança de comportamento: antes, a frase do fim era "Continue a instalação do ambiente de IA. O kit: ...", com o comando ou o caminho do kit para copiar; agora é a curta. Pelo clone ela ainda traz a pasta do kit, e no terminal de quem não tem nenhum dos assistentes escolhidos sai uma frase completa, que aponta o arquivo da skill.** (plano 221226-continue-a-instalacao)

- **O fim do instalador oferece abrir o assistente.** Com uma pessoa no terminal e o Claude Code ou o OpenCode achado, no lugar da lista vem a pergunta "Abrir agora?", e o Enter abre o assistente na pasta do projeto, já com "continue a instalação do prumo". A frase vai para a tela antes. Quando o assistente fecha, o instalador lê o projeto de novo: só diz "Pronto: a instalação terminou." se nada falta a ele; senão diz em uma linha o que houve e mostra a frase. O código de saída continua `0`. O assistente que não responde ao `--version` em 10 segundos não é oferecido, e o fim diz isso. O Ctrl+C no `npx` espera o instalador escrever a mensagem antes de o terminal voltar. **Mudança de comportamento: antes, o fim só mostrava a lista e a frase. Sem pessoa no terminal (pipe, `--recomendado`, `--sem-perguntas`, `--simular` e o `instalar` chamado pelo `atualizar`), nada pergunta e nada abre.** (plano 221226-continue-a-instalacao)

- **Quem trabalha pelo editor abre a conversa pelo ícone.** No terminal do VS Code ou do Cursor, com a extensão do Claude Code instalada, não há pergunta: o fim manda abrir uma conversa nova pelo ícone e escrever "continue a instalação do prumo". **Mudança de comportamento: a extensão passa a contar como Claude Code nesta máquina; antes, só o `claude` do PATH contava.** (plano 221226-continue-a-instalacao)

- **O OpenCode funciona sem escolher modelo.** Sem escolha, o `opencode.json` e os agentes ficam sem a linha do modelo, o OpenCode usa o modelo que a pessoa já usa e nada fica pendente. Quem escolher depois ganha a linha. O `instalar --etapa modelos` tira o marcador que sobrou de uma instalação antiga, e o `remover` reconhece as duas formas como do kit. No Claude Code nada muda. **Mudança de comportamento: antes, o modelo do OpenCode ficava na lista do que faltava, e o marcador no arquivo impedia o OpenCode de começar.** (plano 221226-continue-a-instalacao)

- **O `npm install` do OpenCode sai.** O OpenCode cria sozinho o que precisa ao abrir. O passo sai do fim, da simulação, do `problemas` e dos roteiros. O `npm install` da conferência de mensagem de commit continua: sem ele o commit é recusado. **Mudança de comportamento: o problema `opencode-npm` deixa de existir no catálogo.** (plano 221226-continue-a-instalacao)

- **Os roteiros funcionam sem o clone e oferecem o que ficou com o dev.** Cada bloco do `COMO-REPLICAR.md` acha o kit pelo `npx` quando não há clone; trazer o kit em dia só vale pelo clone. No fim, um passo novo: o assistente oferece ao dev, um de cada vez, o que é decisão dele, e só faz com o sim. (plano 221226-continue-a-instalacao)

- **"Pronto" sai quando a instalação terminou de verdade.** A conta do que falta não se confunde mais com um comentário do `settings.json` nem com um texto do `spec-analyze` que citavam o marcador, e isso vale também para o projeto que já tinha a cópia antiga. A tabela de preço deixa de ser pendência da instalação e da atualização: o `aviso-consumo` cuida dela na primeira conversa depois da instalação. **Mudança de comportamento: o problema `precos-ausente` deixa de existir no catálogo.** (plano 221226-continue-a-instalacao)

- **A instalação não segura a pessoa.** O Claude Code abre sem os 29 avisos sobre regras `Write(...)`, que saíram do `deny`, porque a `Edit(...)` igual já protege o mesmo arquivo. A conferência da trava, no roteiro da instalação e no da atualização, leva segundos em vez de vários minutos, e mostra quando a trava está desligada. A conversa da instalação fica sem o aviso de conversa grande e sem a linha do cache, nos dois assistentes. E a tela diz como chegar ao "Yes" na pergunta de confiança do Claude Code. (plano 221226-continue-a-instalacao)

- **O passo final guarda no git também a `spec/`.** Terminada a instalação, se o que a pessoa escolheu pôr no git do projeto ainda não está lá, o comando do fim leva a `spec/` junto do `.gitignore`. Ele leva só o que a tela mostrou: nem o que a pessoa já tinha separado para o commit, nem segredo, log ou backup. **Mudança de comportamento: antes, só o `.gitignore` era pedido, e a `spec/` ficava fora do git sem ninguém dizer.** (plano 221226-continue-a-instalacao)

- **O `--simular` separa o que é do assistente do que é seu.** As pendências saem em dois grupos, pela mesma regra que conta o fim. (plano 221226-continue-a-instalacao)

- **O aviso de conversa grande só cita plano quando há um aberto.** Sem plano em `docs/plans/` ou em `spec/features/`, ele diz só quando dar `/clear`. (plano 221226-continue-a-instalacao)

- **A atualização diz o que aconteceu, e o Ctrl+C cancela.** O `atualizar --aplicar` tira o marcador de modelo do OpenCode, ou grava o modelo já escolhido, mudando só a linha dele e sem tocar no modelo que a pessoa escreveu. Com aviso na tela, o fim não diz mais "nada pendente", e a peça nova não é mais dita "de volta". **Mudança de comportamento: antes, o Ctrl+C na primeira pergunta valia "não" e a atualização seguia; agora ela para, com a saída 130, e rodar de novo faz só o que falta.** (plano 221226-continue-a-instalacao)

- **As perguntas dizem o que cada opção faz.** As telas de modelo vão do forte ao leve, nos dois assistentes, com o degrau no título, e o aviso de modelo repetido fala em linguagem simples. Os extras, o Recomendado, o ambiente de IA e a trava de commit explicam o que muda com cada resposta. (plano 221226-continue-a-instalacao)

- **Quem já tem o prumo vê a versão, quantos arquivos mudam e a pergunta certa.** A tela mostra a versão instalada, a nova e quantos arquivos do kit mudam. Depois pergunta "Atualizar agora?", e "Ver os arquivos" mostra a lista, por pasta. Sem nada a mudar, diz que o prumo já está em dia. (plano 221226-continue-a-instalacao)

- **Cada opção de onde fica o ambiente diz de que commits fala.** Nenhuma explicação sai cortada numa janela de 60 colunas para cima. Para dois devs dividirem um mesmo plano, a opção continua sendo "Tudo junto com o projeto". (plano 221226-continue-a-instalacao)

- **Dá para ligar o ambiente à parte a um servidor seu.** Serve para ter cópia e abrir o ambiente em outra máquina, no GitHub, no GitLab ou em outro servidor git. Os passos: crie um repositório privado e vazio; num terminal, na pasta do projeto, rode `ambiente remoto <endereço>` e confirme; depois rode `ambiente enviar`. O `--simular` lembra disso numa linha "opcional", o assistente pergunta se você quer e o README traz os comandos. (plano 221226-continue-a-instalacao)

- **A equipe inteira usa o mesmo ambiente à parte.** Quem começa envia o ambiente; o prumo dá a mensagem pronta para mandar aos outros no primeiro envio a um servidor vazio, e o `ambiente estado` a mostra sempre que houver servidor confirmado e a instalação estiver pronta. Cada um roda `instalar`, escolhe "Usar o ambiente da equipe" e cola o endereço; se o projeto dele já tem o prumo, roda `remover` antes. Arquivo seu, diferente ou que só você tem, vai para uma pasta fora do projeto depois do seu sim, e a tela diz qual; se um arquivo do ambiente está no git do código, o prumo para antes de mexer e diz como tirar. O pedido de usuário e senha aparece na tela, e um endereço errado é explicado e volta à pergunta. (plano 221226-continue-a-instalacao)

- **Dois devs mudam o ambiente ao mesmo tempo, e o prumo junta.** `ambiente enviar` busca, junta e envia, e `ambiente receber` busca e junta. No mesmo trecho de um documento (`.md` ou `.txt`), ficam marcadas "a sua versão" e "a versão do servidor": deixe o que vale e rode `ambiente salvar`, ou volte atrás com `ambiente receber --desistir`. Nas instruções do assistente (agentes, comandos e skills), nos scripts e nas configurações, fica a sua inteira, a do servidor é guardada fora do projeto e a tela diz onde. Nada se perde: arquivo que você mudou e ainda não salvou não é trocado, e só um comando do ambiente roda por vez. (plano 221226-continue-a-instalacao)

- **O assistente recebe e envia por você.** No ambiente à parte, ele recebe no começo da conversa e, ao fechar a tarefa, salva e envia. A regra fica no `CLAUDE.md` (ou no `AGENTS.md`) só de quem usa o ambiente à parte. Se falhar, ele avisa e segue com o código. (plano 221226-continue-a-instalacao)

- **Um segredo que você já tirou do arquivo não trava mais o envio.** Tire o segredo, rode `ambiente salvar` e envie de novo. Os commits que ainda não saíram viram um só, sem ele. O que continua no arquivo é barrado como antes. (plano 221226-continue-a-instalacao)

- **Voltar limpa a tela.** Com ←, a resposta antiga sai da tela. O que ficou em "decidir depois" reabre nessa opção. (plano 221226-continue-a-instalacao)

- **As mensagens das travas saem com acento.** Nenhuma regra mudou. (plano 221226-continue-a-instalacao)

- **Quem usa só o OpenCode recebe o processo e o medidor de gasto.** Entram as skills `spec`, `spec-analyze` e `consumo` e o medidor, que num projeto assim fala só do OpenCode. (plano 221226-continue-a-instalacao)

- **Página e README novos.** A página ficou com um terço do texto: o problema, a prova e seis ganhos. As perguntas que saíram dela estão no README. (plano 221226-continue-a-instalacao)

### O que muda para quem já instalou

- **Só com OpenCode.** O `atualizar --aplicar` leva o processo e o medidor ao projeto.
- **Traga a skill.** Rode `atualizar --aplicar`. Sem a skill, "continue a instalação do prumo" não diz ao assistente onde está o kit.
- **OpenCode com marcador de modelo no projeto.** O `atualizar --aplicar` tira a linha do marcador, sem perguntar nada.
- **Regras `Write(...)` no `deny` do `.claude/settings.json`.** O `atualizar` avisa quando elas estão lá. Apague essas linhas: o Claude Code as ignora e avisa uma a uma ao abrir, e as `Edit(...)` iguais já protegem.
- **Já usa o ambiente à parte?** O `CLAUDE.md` precisa da seção nova, "Ambiente à parte". O `instalar --simular` mostra a pendência, e basta dizer "continue a instalação do prumo". O `atualizar --aplicar` libera `ambiente receber`, `salvar`, `enviar` e `estado` no `.claude/settings.json`, para o Claude Code não pedir licença.
- **Equipe.** Todos precisam da 1.7.0 antes de dois devs enviarem ao mesmo tempo.
