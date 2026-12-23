# Changelog

Uma seção por versão, e cada versão é uma tag. O `atualizar.py` grava a versão no projeto
(`spec/_fontes/kit.json`) quando todas as cópias diretas ficam em dia, e o `aviso-kit.py` avisa o
usuário, na abertura da sessão, quando sai tag mais nova.

## Não lançado

- **O `.env` não sai pelo Bash: a guarda de segredo barra o que a trava deixava passar.** Antes, a trava conferia a leitura do segredo por uma lista de programas que leem arquivo, e o relatório de uma instalação da 1.6.2 achou 8 dos 13 casos furados, nos dois runtimes. Agora a trava chama a guarda (`.claude/hooks/guarda/`) antes de qualquer outra checagem do Bash, e a guarda barra a leitura, a escrita e o envio de arquivo de segredo (`.env`, `*.env`, `.envrc` e `.env.` com qualquer sufixo). Os modelos (`.env.example`, `.env.sample`, `.exemplo`, `.dist`, `.template`, `.tpl`) ficam livres para ler. (plano 161226-2-guarda-f1-segredo)

- **Sem a pasta da guarda, a trava barra todo Bash.** Quem perde a pasta `.claude/hooks/guarda/` fica sem Bash até restaurá-la, inclusive para o `atualizar`. O reparo é no terminal, fora do agente: `npx @bsdesenv/prumo atualizar --aplicar` traz a pasta que falta, ou `npx @bsdesenv/prumo instalar` reinstala.

- **A busca recursiva que chega ao segredo barra, e diz como excluí-lo.** `grep -r`, `rg --hidden`, `ag -u` e `git grep --no-index` barram quando há um `.env` na pasta que percorrem, e passam quando o comando o exclui (`--exclude='*.env*'` no `grep`, `-g '!*.env*'` no `rg`). O que a guarda não confere em 5 segundos barra.

- **A busca recursiva anda a pasta do `cd`.** Depois de um `cd` ou `pushd`, a busca anda a pasta de origem e a do `cd`, porque a guarda não sabe se o `cd` rodou. `cd <pasta com .env>; grep -r x .` barra numa origem limpa, e `cd sub; grep -rn x leiame.md` passa numa origem com `.env`, porque o arquivo não é pasta em nenhuma das pastas possíveis. O `cd` que passa por um link (`cd -P link/..`) vale as duas leituras, a do texto e a do disco, e o lançador (`sudo`, `timeout`, `docker exec`) anda as mesmas pastas. O `cd` que a guarda não resolve (`cd -`, `popd`, `cd "$X"`) faz a busca recursiva sem caminho escrito barrar, pedindo o caminho da pasta. O `CDPATH` fica entre os limites declarados.

- **Dá para perguntar à guarda antes de rodar.** `guarda.py --explicar "<comando>"` diz se o comando barra, com o motivo, sem rodá-lo. `guarda.py --casos <arquivo>` julga um arquivo de casos e mostra só os que divergem.

- **Limites escritos, sem remendo.** Onde só se fecha imitando um programa (uma substituição `$(...)`, o link que a busca segue, um link lido por `sudo`), a guarda declara o limite na documentação (seção 10.1B) e não tenta adivinhar.

## v1.7.0 (23/12/2026)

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

## v1.6.2 (13/12/2026)

- **O plano só fecha com tudo conferido.** O que a entrega ainda não provou vai na seção `NÃO CONFERIDO` do plano,
  numa tabela `Item | Destino | Prova que fecha`; o item conferido sai da tabela para a linha `Conferido`, com a
  prova. **Mudança de comportamento: com todas as tarefas concluídas, o `verificar-plano.sh` reprova o plano que
  ainda tem item na tabela, dizendo o item e o destino.** A regra vale para o plano que fechar depois dela; nenhum
  plano já fechado tem a seção, e nenhum muda de resultado. O modelo `feature.md` traz a seção, e a skill passa a
  descrever o `depois:` como o validador faz: o plano em execução espera enquanto nenhuma tarefa dele começou, e é
  recusado só depois. (plano 091226-qualidade-estrutural)

- **Tabela de preços com defeito.** Um `precos.json` com número grande demais ou JSON fundo demais vira tabela
  vazia no aviso de contexto e no medidor de consumo, como já era na linha de status. **Mudança de comportamento:
  antes, o aviso e o medidor caíam com traceback; agora seguem sem preço, e o medidor avisa no stderr.** (plano
  091226-qualidade-estrutural)

- **Uma leitura só da tabela de preços.** O aviso de contexto, o medidor de consumo e a linha de status leem o
  `precos.json` por uma peça só, `.claude/tabela_precos.py`, que a instalação e o atualizar trazem com o opcional
  `custo` ou o `rodape` ligado, e que fica de fora quando os dois estão desligados. (plano
  091226-qualidade-estrutural)

- **O portão não reprova mais o agente do próprio kit.** O corpo do `etapa.md` (9,5 e 9,7 KB) passava do orçamento
  padrão do `verificar-preambulo.sh` (5120 bytes), e o projeto com o `verificar-entrega` ligado saía vermelho pelo
  agente do kit. O orçamento do corpo de agente sobe para 10240 bytes (custo de cache a mais, estimado: US$ 0,09 por
  etapa no Opus 5 e US$ 0,02 no Sonnet 5.5). **Mudança de comportamento: o `verificar-preambulo.sh`, que é peça,
  chega pelo atualizar a todos e passa a aceitar o `etapa.md` que o projeto já tem** (medido num projeto instalado
  pela 1.5.1 e atualizado: de 2 falhas, 8725 e 8865 bytes, para 0). O `etapa.md` antigo, que é instância, fica como
  está e não ganha as regras novas; só instalar de novo, ou trocar o arquivo à mão, traz o atual. (plano
  091226-qualidade-estrutural)

- **O atualizar traz de volta toda instância que falta.** Até aqui só a do `settings.json` e a da lista de casos
  da trava eram acusadas; o projeto instalado por uma versão antiga ficava sem arquivos que a instalação nova traz
  (agentes, `juiz.md`, `revisao-fechamento.md`, hooks de frente) com o diagnóstico em 0. **Mudança de
  comportamento: o diagnóstico acusa toda instância que a instalação traria para as escolhas do projeto (o agente
  que ele usa, o opcional ligado e, a do `settings.json`, com a trava instalada) e que falta, e sai 1; o
  `--aplicar` a traz igual à origem, com o bit de execução, e a saída diz o que voltou e por quê (`voltou`),
  inclusive o `backup.sh`, o `settings.local.json`, o `.mcp.json` e o `opencode.json` apagados de propósito.** A
  instância que existe não é trocada, e a que tem lacunas volta e entra na lista para a IA preencher. O opcional
  desligado ou sem resposta não volta nem é cobrado. O código de saída do `--aplicar` não muda. **Mudança de
  comportamento: a linha `escolhas` passa a citar os opcionais desligados, com o comando que liga um e o que liga de
  volta o recomendado (custo, rodapé e, com o sinal dele, release), num comando só, sem tocar modelos nem git.** O
  release que a instalação desligou por falta do sinal dele (sem `commitlint` nem tag) não entra na linha. Sem
  terminal nada pergunta; com terminal, o `--escolhas` segue como era. O `ATUALIZAR.md` manda o agente mostrar a
  linha e perguntar no chat. (plano 091226-qualidade-estrutural)

- **O remover leva o `settings.json` só do kit e o `__pycache__`.** Num projeto instalado por uma versão antiga e
  atualizado, o remover deixava o `.claude/settings.json` com texto do kit e mandava apagar à mão; e sobravam as
  pastas `__pycache__` que os hooks gravam. **Mudança de comportamento: o remover apaga o `settings.json` cujo resto,
  tirado o que é do kit, é o de uma versão que o kit entregou, e o `__pycache__` só de `.pyc` das pastas do kit; o
  `settings.json` com edição do projeto fica, como antes.** A `trava-escrita` e a `trava-frente` deixam de gravar
  bytecode; nenhuma regra delas muda. (plano 091226-qualidade-estrutural)

- **O remover leva o `.gitignore` vazio e a `docs/` vazia que o kit deixou.** No perfil recomendado, o instalar
  cria o `.gitignore` só com a linha `docs/` e a pasta `docs/plans`; depois do remover sobravam um `.gitignore` de 0
  bytes e a `docs/` vazia. **Mudança de comportamento: o remover apaga o `.gitignore` que, tiradas as linhas do kit,
  fica vazio e que o git não rastreia, e apaga a pasta pai (a `docs/`) que a pasta do kit esvaziou.** O `.gitignore`
  rastreado, o que tem texto do projeto, o vazio em que o kit não escreveu e o de projeto sem repositório ficam,
  como antes; a pasta com arquivo do projeto, e a vazia que já existia sem pasta do kit dentro, também. (plano
  091226-qualidade-estrutural)

- **O roteiro do atualizar lê a saída do atualizar.** O `ATUALIZAR.md` deixa a lista à mão das instâncias que
  podiam faltar (cobria 16 das 34) e manda ler as linhas `falta` e `voltou`. A conferência `PROMETIDO E INEXISTENTE`
  passa a conferir cada runtime do projeto e não acusa mais o `explore`, que é nativo; antes, o padrão dela não
  casava com nada e ela nunca acusava. O reconfigurar aparece na forma que a linha `escolhas` imprime. (plano
  091226-qualidade-estrutural)

- **Sem uma peça do prumo, o portão e o commit dizem o que falta.** **Mudança de comportamento: sem o
  `verificar-inventario.sh` ou o `verificar-preambulo.sh`, que toda instalação traz, o `verificar-entrega.sh` sai
  vermelho (`FALHA`), com o arquivo que falta e o comando que o traz de volta (`npx @bsdesenv/prumo atualizar
  --aplicar`); antes, a etapa era pulada e o portão saía verde.** Sem o `verificar-documentacao.sh` (o opcional
  desligado), a etapa segue pulada, agora numa linha `PULADO` própria, que aparece também com a entrega vermelha. O
  verificador de comando vazio segue pulado. Sem o `spec-acompanha`, o `commit-msg` para dizendo o arquivo que
  falta e o mesmo comando, no lugar do "not found" do shell. O `verificar-entrega.sh` é instância: o projeto que já
  o tem preenchido fica com o dele até copiar o do kit e repor as variáveis do topo, e até lá os casos novos do
  `verificar-entrega.test.sh`, que o `--aplicar` troca, falham. (plano 091226-qualidade-estrutural)

## v1.6.1 (11/12/2026)

- **A conf lida como dado.** A `safety-net.conf` deixa de ser carregada como shell: o hook a lê sem executar, e
  fecha o limite que a 1.6.0 registrou. Ela vale inteira ou não vale: toda linha vazia, comentário com `#`,
  `BANCO_NASCE_DE_MIGRATION=0` ou `=1`. **Mudança de comportamento: a conf que não vale não barra mais todo
  comando. Ela não libera nada e avisa**, na mensagem de bloqueio do `migrate` e do `db:seed` e no `aviso-travas`
  do Claude Code, com a linha e a correção. **Mudança de comportamento: a variável de ambiente
  `BANCO_NASCE_DE_MIGRATION` não libera mais; só a conf libera.** Para conferir sem rodar nada:
  `safety-net.sh --conf`. (plano 101226-2)

- **Conf que não é arquivo comum.** Diretório, FIFO ou link para dispositivo no lugar da `safety-net.conf` não vale:
  não libera nada e não trava o hook nem o `--conf`. O `aviso-travas` avisa dela, com a correção. (plano 101226-2)

- **Comando de várias linhas.** Quebra de linha, `&`, `<(` e `>(` contam como encadeado, e um comando assim não
  sai mais pela lista de seguros. **Mudança de comportamento: um texto de várias linhas que só cita um comando
  perigoso pode ser barrado.** A mensagem diz a saída: gravar o texto com o `Write` (no commit,
  `git commit -F <arquivo>`). (plano 101226-2)

- **Lista de seguros pelo começo da palavra.** Um prefixo da lista de seguros agora termina em espaço ou no fim do
  comando, então uma palavra que só começa igual a um comando seguro não passa mais por ele. (plano 101226-2)

- **Regra que não roda barra.** Se uma regra da trava não consegue rodar (o `grep` dela falha), a chamada é
  barrada com a mensagem dizendo que a regra falhou, em vez de passar calada. (plano 101226-2)

## v1.6.0 (10/12/2026)

- **Auditoria arquitetural.** As travas barram mais: `rm -rf`, `rimraf`, `shred` e `curl | sh` atrás de `env`,
  `sudo`, `xargs` e `timeout`, e `git push -d`/`--delete` e a força em grupo curto. **Mudança de comportamento:
  uma `safety-net.conf` com erro agora barra todo comando**, com a mensagem que cita o arquivo, nos dois runtimes,
  e a trava que falha sai com 2 e barra, nunca com 1, também no bash 3.2 do macOS. O executor para a 90% do teto
  de turnos e entrega o que tem; o instalar, o atualizar e o remover gravam por um gravador atômico só; a doc
  traz a tabela dos códigos de saída e o porquê do pino do OpenCode, com testes que barram a divergência; o aviso
  de lote não conta ToolSearch, ReadNotifications nem SendMessage. (plano 091226)

- **Cada sinal ensina o plano.** O erro de montagem leva a classe e se conta (`verificar-plano.sh --montagem`);
  toda classe do catálogo tem checagem, e o catálogo vai aos projetos com o caminho de volta. A aprovação com
  FALHA não se grava (`trava-aprovacao`), o checkout do kit liga os hooks dele, e o `--donos` diz no stderr o
  plano que reprova sozinho. (plano 071226)

- Limite conhecido: a `safety-net.conf` ainda é carregada como shell; uma conf escrita para enganar a trava pode
  desligá-la (já era assim na 1.5.1). A leitura sem executar vem num plano próprio.

## v1.5.1 (08/12/2026)

- Republica a 1.5.0 sem a versão antiga de um arquivo de teste que não devia ir no pacote. Nada muda no uso: quem tem a 1.5.0 atualiza para a 1.5.1.

## v1.5.0 (07/12/2026)

- **Os juízes do prumo.** Dois agentes de leitura, `juiz-forte` e `juiz-medio`, com orçamento de turnos; o painel
  que o validador calcula pelo risco do plano (nenhum juiz na mecânica e no texto, e o projeto aponta os caminhos de
  risco dele em `spec/trava.txt`); a trava julgada no diff, depois da etapa; o cruzado só no achado contestado; o
  fechamento só com bloqueio; e o registro `## Conferência`. O validador também barra `escreve` em arquivo gerado e
  verificação que lê o próprio plano. Projeto já instalado: o `atualizar` copia os agentes e o modelo `juiz.md`, e o
  modelo de cada juiz se grava com `prumo instalar --etapa modelos`. (plano 051226-7)
- **Frentes sem brecha.** Vários planos em execução e um dev com várias frentes deixam de se pisar. O
  `frentes.sh` diz o dono de cada arquivo; o `pre-commit` chama a peça `frente-commit`, que recusa o commit
  que toca arquivo de outra frente; a faixa não enviada e o `pode-sair` conferem o que ainda não subiu. O
  achado que toca outra frente vira comunicado por comando, com o commit da base. Os `T-` são únicos no
  repositório, o plano declara `depois:` quando espera outro, e o prompt de cada frente sai do plano, com
  `assumir` para o dev pegar a frente. O CI entra no começo de cada etapa e no fechamento da fase, e o
  hook do commit grava os rodapés `Plano:` e `Frente:`. (plano 051226-2)
- **O `pode-sair` só confere título de versão acima da maior tag.** O título do CHANGELOG igual ou abaixo da
  maior tag `v*` é história e não se confere (o v1.1.0, sem tag e abaixo da v1.4.1, deixa de recusar); a ordem
  é de versão, campo a campo (v1.10.0 acima de v1.4.1). Sem tag `v*`, confere todos. Conta como plano só o arquivo com o bloco `plano` fora de outra cerca, como o validador, e a linha `pode sair:` vale com ou sem o `> ` do cabeçalho.
- **O atualizar em módulos (frente B).** O `atualizar.py` virou entrada fina: o kit e o git, a
  classificação do projeto, a migração, o diagnóstico, as perguntas, o relatório, os allows e o
  settings.json moram em `instalador/nucleo/`, `instalador/borda/` e `instalador/tela/`, com a
  mesma saída e o mesmo código de saída, que o teste de caracterização compara com a versão de
  antes. Entra o `tests/arquitetura.test.py`: o núcleo não toca o disco nem a tela, e nenhum
  módulo passa de 600 linhas, salvo os da lista datada, que só encolhe. (T-700 a T-712,
  AC-700 a AC-707)
- **A pergunta do degrau põe o leve primeiro.** Cada tarefa do plano começa por uma pergunta: o modelo
  leve faz isso com tranquilidade, mantendo a qualidade? Se sim, é ele. O leve não basta só numa lista
  fechada, no `roteamento.md`: escolha entre alternativas que o plano não fixou, depuração de causa
  desconhecida, portabilidade de shell entre GNU e BSD/macOS, código que ninguém leu e trava. O
  `decidir` do `pleno` prova a pergunta, como `pergunta: A | B` ou com um dos prefixos `depuração:`,
  `portabilidade:`, `código não lido:` e `trava:`. (T-703, AC-703)
- **O validador cobra o degrau.** No plano com `Verificação:`, ele recusa a tarefa aberta do `pleno` cujo
  `decidir` não tem pergunta nem prefixo ou cita decisão do plano, o `mecanico` com `decidir` cheio e o
  `pleno` com mais de 5 caminhos ou com diretório no `escreve`, salvo com `justificativa_pleno:`. Nos
  planos antigos, isso sai como aviso. O `ok` imprime a contagem de tarefas por executor e avisa quando
  o `pleno` passa da metade das abertas. (T-701, T-702, AC-701, AC-702)
- **A subida é da etapa, e o pleno desce a repetição, nos dois runtimes.** O executor que falha com
  defeito provado e local ganha uma volta no mesmo degrau; na segunda falha, ou no teto de turnos, a
  etapa chama o `pleno`, e o `pleno` que falha leva a `STATUS: bloqueado`. O retorno da etapa ganha a
  linha `SUBIDAS:`. No Claude Code, o `pleno` passa a repetição ao `mecanico`; no OpenCode, onde
  subagente não chama subagente, ele a devolve em `RESTA`, com o molde, e a etapa a manda ao leve.
  (T-704, AC-704)
- **O fechamento mede o roteamento.** O `## Execução` ganha a linha `Roteamento:`, com leve, pleno,
  subidas e custo por executor, e a revisão de fechamento acusa a tarefa do `pleno` que o leve faria. O
  medidor dá o custo por agente também no OpenCode. (T-705, AC-705)

- **O executor devolve um formato fixo e fica no critério.** Os executores dos dois runtimes
  respondem em até 15 linhas, em `STATUS`, `FEITO`, `PROVA`, `DESVIOS` e `RESTA` (`ACHADOS` no
  `levantamento`). O que parecer faltar vai a `RESTA`, e nada sai do critério. A cláusula do retorno
  maior foi dispensada: o hook não vê o relatório do subagente, que chega como mensagem à parte.
  (T-602, AC-602)
- **O validador do plano pede uma verificação por cláusula.** No formato novo, cada `Então` e `E` do
  critério de aceite ganha um item em `Verificação:`. Ele reprova o AC aberto sem `Então` ou com item a
  menos. O critério concluído e o plano no formato antigo passam, este marcado como formato antigo. O
  `feature.md` traz o formato novo. (T-604, AC-603)
- **A revisão do fechamento é por cláusula, com prompt pronto.** Cada `Então` e `E` do AC ganha uma
  revisão, com arquivo:linha: o teste que a prova e a borda que ele não exercita. O prompt pronto
  (`revisao-fechamento.md`) vai ao `pleno`, com teto de 20 turnos e retorno de até 15 linhas. O prompt
  da sessão cita a fonte por arquivo:linha, sem colar o texto, e confere com `grep` o nome citado.
  (T-605, AC-604)
- **A `etapa` conduz a fase aprovada até o fim, sem `/clear`.** Peça nova nos dois runtimes. A sessão
  manda cada etapa a um condutor em contexto novo, que delega as tarefas, faz a triagem, roda o portão e
  commita. Para só em bloqueio, em portão vermelho depois de nova tentativa, em decisão do dono ou no
  limite de uso, e retoma pela linha `retomar`. (T-606, AC-605)
- **O medidor não põe custo que não mediu.** Com modelo sem preço, a linha do custo diz `sem preço` e o
  modelo, o relatório sai inteiro e o código de saída é 3. `--sessao ID` mede só a sessão cujo id
  começa por ID e os subagentes dela. `ligar-no-kit.py --conferir` reprova sem a tabela de preço.
  (T-601, AC-601)
- **O combinado entre dois devs está na skill e no roteamento.** Cada frente trabalha no branch
  `frente/<nome>`, saído da `desenv`, com um commit por tarefa verde. Ao fim de cada etapa: rebase na
  `origin/desenv`, suíte verde e `git push origin HEAD:desenv`. Cada frente tem o seu worktree no mesmo
  computador. Os comunicados entre frentes ficam só no arquivo vivo de cada uma, na seção
  `## Comunicados para a outra frente`, sem dado pessoal nem caminho local. (T-609, AC-608)
- **Status dos planos com data e motivo.** Cada plano em `docs/plans` diz `status:` (concluído,
  absorvido, pendente, proposto ou aprovado), com a data e o motivo. (T-610, AC-609)

## v1.4.1 (04/12/2026)

- **A atualização acerta o `allow` do `settings.json`.** O `settings.json` é copiado uma vez na
  instalação, e o `allow` dos scripts do kit que faltava no projeto nunca era cobrado: cada chamada
  ao medidor de consumo pedia permissão, e o diagnóstico não dizia nada. O `atualizar.py` passa a
  pôr a regra do kit que falta para a peça que o projeto tem, salvo se uma regra do projeto já
  alcançar o script, até por curinga, ou se o projeto o puser no `ask` ou no `deny`. Nenhuma regra sai, e o settings.json de formato próprio recebe o trecho exato
  a colar.
- **O parecer de consumo lê o `settings.json` pelo diagnóstico.** A skill `consumo` deixa de
  comparar o arquivo com o do kit a olho, o que fez um parecer acusar um hook que estava ligado e
  não ver o `allow` que faltava.
- **O hook de peça que falta não barra mais o Claude Code.** O comando confere a peça antes de
  rodar. Se ela falta, o aviso sai com 0 e a trava sai com 2, dizendo o que instalar. A trava ganhou
  o campo `trava` no manifesto.
- **O `atualizar` troca o comando antigo que cita peça fora.** O comando do modelo entra no lugar,
  sem mudar o resto do arquivo, e o `atualizar` só acusa o comando que barra de verdade. Quando
  acusa, diz a linha, em formato próprio, e sai com 1.
- **O `remover` reescreve o `settings.json` antes de apagar qualquer arquivo.** Tira o comando de
  arquivo ausente, o `statusLine`, os allows e as negações do kit, e guarda o original no backup. O
  plugin core editado que fica no projeto mantém seguras as peças que ele usa.
- **O projeto só com OpenCode instala e atualiza sem barrar.** A trava usa o sinal novo `runtime`, e
  o `atualizar` copia o `settings.json` e o `safety-net.fixtures.txt` que faltam, sem sobrescrever.
- **A detecção do Claude Code olha o que é do Claude.** Na instalação nova, o `CLAUDE.md` e os
  arquivos de `.claude/` que não são cópia da trava dizem que o projeto usa o Claude Code. Uma
  `.claude/` só com a trava, ou só com o `settings.json`, não conta mais como Claude Code. A
  pergunta dos runtimes continua deixando escolher o Claude Code.
- **Sem o script ou a lista da trava, as mensagens dizem o comando.** Elas mandam rodar
  `npx @bsdesenv/prumo instalar`, em vez de só apontar o que falta.
- **O verificador do inventário falha fechado.** Sem o `SKILL.md` da skill, ou com o achador
  falhando, ele sai com erro, em vez de passar calado. O achador em pipeline (`find | sed`), que o
  sh POSIX não deixa reprovar pelo status, reprova quando escreve em stderr, e a mensagem aparece.
  A lacuna da skill entra no manifesto.
- **Nenhum comando que só o GNU tem fica sem a versão do macOS.** `find -printf`, `readlink -f`,
  `sed -r`, `grep -P`, `stat -c` e `date -d` saem das peças, dos modelos e dos roteiros, cada um com
  a alternativa que roda no Mac. O `ATUALIZAR.md` ganha a conferência no Passo 4.
- **O teste da trava não depende mais da negação de `bootstrap/cache` do Laravel.**
- **O `remover` reconhece a cópia não preenchida de qualquer versão.** Vale para o inventário, a
  análise e o `settings.json`, porque o histórico do pacote leva o texto dos modelos.
- **Testes novos.** As 768 combinações de runtime e opcionais, e o fluxo real com cada opcional
  sozinho, todos e nenhum.
- **Problema conhecido: o deny genérico barra código fora do Laravel (V4).** Num projeto Go,
  `cat internal/storage/db.go` sai com 2. O caminho manual e as 9 fixtures a trocar estão em
  `docs/plans/031226-o-kit-dono-do-codigo.md`, linhas 544-552.
- **Problema conhecido: o `settings.json` do projeto só com OpenCode** chega com as lacunas
  `__FRONT_BUILD_DIRS__` e `__COMANDOS_DE_VERIFICACAO__`, e a cópia do `atualizar` ainda não as mostra
  como pendência.

## v1.4.0 (03/12/2026)

- **O README abre como o site.** O mesmo topo nos dois: "Sua IA no prumo.", o título "A IA já sabe
  programar. Falta trabalhar do jeito do seu projeto." e a frase das regras da casa, do processo do
  tamanho de cada tarefa e das travas. O topo do site volta a essa frase, que diz as travas; a da
  v1.3.0 repetia o cartão ao lado.
- **Correção de segurança: o safety-net cobre o projeto aberto por um link.** Na v1.3.0, com o
  projeto aberto por um link (`~/projetos` apontando para outro disco, ou o `/var` do macOS), o
  `.env` guardado fora do repositório e ligado ao projeto por link passava pelo `cat` e pelo `Read`,
  e o `git grep` e a busca recursiva que partiam do caminho do link liam o `.env` sem ser barrados.
  O safety-net passa a conferir também o caminho resolvido e o caminho como fica dentro do projeto,
  só somando à conferência de sempre: aberto por link, barra o mesmo que aberto direto. Quem está na
  v1.3.0 deve atualizar.
- **O prumo roda no macOS.** O CI ganha uma rodada no macOS, com o bash 3.2 e as ferramentas BSD que
  vêm no Mac, e a checagem da máquina deixa de avisar lá. O `aviso-travas` deixa de sugerir o
  `core.hooksPath` com `../` quando o projeto é aberto por link. Os testes e a ferramenta de
  avaliação que dependiam do GNU (`touch -d`, `sed -i`, `flock`, `cp -al`, o `stat` falso) passam a
  valer nos dois sistemas, e o `testar.sh` mostra o caso que falhou.

## v1.3.0 (03/12/2026)

- **O instalador corre no fio de prumo.** No terminal, o painel de 17 linhas dá lugar a uma linha, e o
  fio da marca liga a verificação do projeto, as perguntas, o resumo e a instalação até o "o" amarelo,
  o peso, com a frase para colar no agente como última linha. O `atualizar` e o `remover` correm no
  mesmo fio: o projeto conferido, o diagnóstico contado por estado ou o plano do que sai e do que fica,
  as perguntas no seletor (as de reabrir escolhas deixam de ser `[S/n]` digitado) e o fim no peso, com
  o veredito, o backup e a frase quando há trabalho do agente. Em pipe e no `--simular` sem terminal, a
  saída segue completa, como o roteiro do agente lê.
- **Uma pergunta resolve a maioria.** Depois dos agentes, "Como você quer instalar?": o recomendado
  responde num Enter os extras, os modelos do Claude (opus na sessão, sonnet no pleno, haiku no leve)
  e o git, e mostra antes, linha por linha, o que faz. Personalizar abre os modelos do Claude numa tela
  e o git numa tela, com o efeito de cada valor e como desfazer. Os modelos do OpenCode seguem nas
  listas da máquina. A pergunta de agentes já vem marcada pelo que a máquina tem.
- **A verificação vem antes das perguntas.** O git na raiz, as versões, os agentes instalados, a
  árvore suja e o ambiente anterior aparecem no começo, quando ainda ajudam a decidir.
- **O fim mostra o que é seu.** As tarefas do agente aparecem contadas por tipo, e o que é do usuário
  vem com o comando pronto, como o commit do `.gitignore`. A lista inteira fica no `--simular`.
- **"trava True" virou "trava sim".** A linha de escolhas do `atualizar` mostrava o valor cru do Python.
- **A pergunta da trava diz o que ela faz.** Ela prometia barrar segredos como o `.env`, que o hook só
  barra se o projeto o listar, e não contava que liga o `commit-msg` da spec. Agora diz as duas coisas.
- **Erro que diz o que fazer.** No terminal, o erro conhecido mostra o caso do catálogo de problemas no
  próprio erro, e comando errado pergunta "Você quis dizer instalar?".
- **`--recomendado`.** Instala o recomendado sem perguntas e imprime os valores no resumo.
- **A frase de passagem pelo npm acha o kit.** Ela leva `npx @bsdesenv/prumo@X caminho` no lugar do
  caminho do cache do npm, que o npm pode limpar; o `COMO-REPLICAR.md` ganha a mesma rota que o
  roteador já tinha.
- **O site e o README falam com quem chega.** O texto troca os nomes internos (skill, subagente,
  degrau, onda, `commit-msg`, `safety-net`) pelo que cada peça faz, em frases curtas, e as imagens do
  README acompanham. Correções de fato: o FAQ dizia que as travas de commit substituem os hooks que o
  projeto já tem, e o instalador não mexe neles e avisa; o README dizia que a única ida à rede é a
  busca de versão nova, e há também o context7 e a tabela de preços; "Precisa de" mandava o agente
  conferir a máquina, e quem confere antes de perguntar é o instalador; e o README ensinava a chave
  `rodapé` no `--opcional`, que o instalador recusa: a chave é `rodape`. O `caminho` entra nas tabelas
  de comandos, e o link da tabela por agente, no FAQ do README, deixa de aparecer como texto cru.
- **"Onda" virou "etapa".** O grupo de tarefas que rodam juntas tem o nome que o site e o README usam:
  o `verificar-plano.sh` imprime "2 etapas" e "retomar na etapa 2", e a skill `spec`, os modelos da
  `spec/` e a documentação dizem etapa. O formato do plano não muda, e um plano escrito com "onda"
  segue válido. O `atualizar` traz o verificador, o `aviso-plano` e a skill `spec`; nos arquivos que o
  agente adaptou ao projeto (o modelo de feature, o `roteamento.md`, a `spec-analyze`), a troca é dele:
  cole no agente "Continue a atualização do ambiente de IA. O kit: npx @bsdesenv/prumo@1.3.0 caminho",
  e o Passo 4 do `ATUALIZAR.md` faz a troca.

## v1.2.0 (02/12/2026)

- **O selo do npm no README mostra a versão.** Ele apontava para o pacote `prumo`, sem escopo, e
  mostrava "package not found"; agora aponta para `@bsdesenv/prumo`. A seção 16B.8 da documentação
  citava o mesmo nome sem escopo no `npm view`, e o código já usava o certo.
- **O site diz por inteiro o que vai à rede.** A resposta "Meu código sai da máquina?" dizia que a
  única ida à rede era a busca de versão nova; agora lista também o context7 e a conferência da
  tabela de preço do módulo de custo. A estação do commit nomeia o hook que barra a spec esquecida
  (`commit-msg`), a linha da entrega não sugere mais uma trava que não existe, e o menu do celular
  mostra Começar no lugar de Comandos.
- **O site diz o que o prumo é em cinco segundos e mostra as travas agindo.** O topo diz o problema
  (a IA já sabe programar; falta trabalhar do jeito do projeto), a assinatura passa a ser "Sua IA no
  prumo." e, ao lado do comando, aparece a trava barrando um `rm -rf`. Uma seção nova mostra, em abas,
  o commit barrado pela spec, o portão de entrega vermelho, o plano com arquivo em duas frentes e o
  medidor de consumo: saída real das peças, gerada por `manutencao/gerar-demonstracoes.py` e conferida
  pelo `tests/site.test.sh`. Entram uma seção sobre o que fica local e o que vai à rede, o FAQ do Mac,
  do projeto pequeno e do peso no contexto, e o guia de comandos passa a abrir e fechar. As fontes
  passam a vir do próprio site, sem chamar terceiro, e o compartilhamento ganha um cartão de 1200×630.

## v1.1.0 (02/12/2026)

- **Sem preço, o custo não vira melhora.** Modelo fora do `.claude/precos.json` entra com custo
  zero, e a comparação com a linha de base dava `custo por entrega US$ 73.01 -> US$ 0.00 (-100%)`.
  Agora, com modelo sem preço numa das pontas, as métricas que saem do preço deixam o `DELTA` e
  entra `custo nao comparavel: N modelos sem preco` no lugar delas. A linha de base passa a gravar
  os modelos sem preço, e a base de antes, com custo zero e chamadas, conta como gravada sem preço:
  o preço que chega depois não vira piora falsa.
- **O vigia do consumo não fica cego.** O `aviso-consumo` tratava a queda falsa do custo como "sem
  piora". Agora o custo que não se compara entra como `custo não comparável`, antes das outras
  pioras, e o parecer da skill `consumo` começa pela tabela de preço.
- **A tabela de preço é do agente, e não envelhece.** Com o `custo` ligado no Claude Code, o
  `.claude/precos.json` que falta, não se lê ou não tem modelo vira pendência do agente no
  `instalar` e no fim do `atualizar`, com a frase para colar e o roteiro `precos-ausente`; o código
  de saída do `atualizar` não muda. Depois, o `aviso-consumo` confere a tabela todo dia e, quando ela
  falta, passa de 30 dias do `conferido_em` ou não tem um modelo em uso, lança o `pleno` para
  conferi-la na página do provedor (skill `consumo`, seção 0), sem esperar as 100 chamadas da
  análise. O medidor abre a saída com a linha `PRECOS` enquanto ela estiver a conferir.
  **O que fazer:** nada. A linha de base gravada sem preço deixa o custo fora da comparação, sem
  erro, até a próxima regravação do ciclo normal.
- **A cópia sem consumo não conta como chamada também na ocupação do contexto.** A resposta zerada,
  que ferramenta de sincronizar sessões grava, já ficava fora da contagem; agora fica fora também da
  estimativa de quantas chamadas carregam cada bloco.

- **O retrabalho por executor.** Onde o projeto tem grafo de feature, o medidor abre o retrabalho
  pelo degrau que executou a entrega: a linha `RETRABALHO por executor` conta, para o `mecanico`, o
  `pleno` e a sessão, quantas entregas voltaram num `fix` dos 14 dias seguintes, pela tarefa que o
  commit cita, e fecha com a fração de entregas que citam tarefa. A skill `spec` passa a pedir o
  `T-NNN` na mensagem do commit da tarefa. **O que fazer:** nada; a linha ganha precisão conforme os
  commits novos citam a tarefa.
- **Subagente edita com `Edit` e `Write`.** O hook novo `trava-escrita` barra, dentro de subagente, a
  escrita de conteúdo em arquivo do projeto pelo `Bash` (`sed -i`, `perl -i`, redireção ou `tee` de
  `cat`, `echo`, `printf` ou heredoc). Fora do projeto, como o scratchpad, o `Bash` continua
  escrevendo. A atualização copia o hook e o liga no `settings.json`. Só no Claude Code.
- **O parecer julga o roteamento por tarefa.** Na skill `consumo`, a fatia do `pleno` no gasto deixa
  de ser, sozinha, sinal de roteamento errado: o parecer lê as tarefas e as chamadas por tarefa de
  cada degrau, e a mudança de degrau só sai de estudo com amostra de prompts.

## v1.0.0 (01/12/2026)

- **O prumo.** Instala no projeto as regras da casa (a pasta `spec/`), um processo do tamanho de cada
  tarefa, subagentes por degrau e travas que barram o erro antes do commit, para o Claude Code e o
  OpenCode: `npx @bsdesenv/prumo instalar`. A atualização (`npx @bsdesenv/prumo atualizar`) traz só o que mudou e pergunta
  antes de trocar o que o projeto editou.
- **O que vale em cada runtime está numa tabela** (`docs/DOCUMENTACAO.md`, seção 17.1), conferida
  contra o código, linha a linha.
