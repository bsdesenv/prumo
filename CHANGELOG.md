# Changelog

Uma seção por versão, e cada versão é uma tag. O `atualizar.py` grava a versão no projeto
(`spec/_fontes/kit.json`) quando todas as cópias diretas ficam em dia, e o `aviso-kit.py` avisa o
usuário, na abertura da sessão, quando sai tag mais nova.

## Não lançado

- **A chave escrita num arquivo do ambiente para no commit, antes de entrar na história.** O `pre-commit` mostra o arquivo, a linha e a chave mascarada (só os 4 primeiros caracteres), e diz o que pôr no lugar: o nome de uma variável. Com `SEGREDO_OK="<motivo>"` na frente do `git commit`, a pessoa solta o achado, com motivo de 10 letras ou mais que não repita a chave. Só as linhas que o commit escreve são cobradas, e o merge que traz o trabalho do colega não prende. (plano 281226-3-o-segredo-nao-sobe)

- **O que é de cada pessoa para no commit pelo nome.** `settings.local.json`, `.credentials.json` e `auth.json`, dentro de `.claude/` ou `.opencode/`, param em qualquer pasta, também quando já estavam no git. Não há escape: a tela dá o `git rm --cached -f <arquivo>`, que tira do git e deixa no disco. (plano 281226-3-o-segredo-nao-sobe)

- **A procura no envio do ambiente à parte acha mais formas.** Acha os começos de Anthropic, `sk-` e npm, a chave em cabeçalho (`Authorization`, `x-api-key`, `api-key`), em opção de comando (`--api-key`, `--token` e parecidas) e em endereço (`?token=`). Deixa de recusar a referência `{env:VAR}`. (plano 281226-3-o-segredo-nao-sobe)

- **Onde ela não olha.** Código do projeto, arquivos de instrução fora da raiz, commit sem a trava ou com `--no-verify`, cherry-pick, revert, rebase e merge sem conflito, e arquivo binário ou em UTF-16. A lista completa está na seção "Onde a chave para, e onde não" da `docs/DOCUMENTACAO.md`. (plano 281226-3-o-segredo-nao-sobe)

- **Para quem já usa.** O `./prumo atualizar --aplicar` traz a conferência ao projeto e ao ambiente à parte. No commit, ela só vale no clone com a trava de commit ligada. (plano 281226-3-o-segredo-nao-sobe)

## v1.14.0 (01/01/2027)

- **Quando o limite de uso chega no meio do trabalho, a sessão espera e volta sozinha.** No Claude Code, a sessão espera a hora em que o limite de 5 horas libera e retoma o que estava fazendo, sem você escrever "continue". Para desligar, ponha `"CLAUDE_CODE_RETRY_WATCHDOG": "0"` no `env` do `.claude/settings.json`, ou no do `settings.local.json`, se for só para você. O que só libera depois de 5h30 a sessão para na hora, em geral o limite da semana; um limite que libera antes, de qualquer tipo, por exemplo o da semana que libera em 2 horas, a sessão espera. O teto de 5h30 pede o Claude Code 2.1.301 ou mais novo; da 2.1.186 à 2.1.300, o limite da semana prende a sessão até você mandar parar. Um robô de CI que usa o `.claude/` do projeto também passa a esperar até 5h30 (quem tem um põe `"0"` no `.claude/settings.local.json` dele ou passa por `--settings`; a variável de ambiente do processo não desliga), e numa queda de servidor ou de rede a sessão insiste mais, em vez de parar com erro. No OpenCode nada muda. (plano 010127-do-sim-a-entrega)

- **Um sim pode valer até a produção.** Antes de executar, a sessão diz se a entrega para na branch de integração ou vai à produção. Com a linha `entrega: producao` no bloco `plano` do plano, o sim da aprovação vale até a branch de deploy. Quando todas as tarefas estão concluídas, o CI está verde e o `pode-sair` passa, a sessão segue o "Commit e release" do projeto sem perguntar de novo. Sem a linha, nada muda. A linha não dispensa olhar a tela que mudou, não passa por cima de permissão negada e não resolve senha ou código seu: nesses casos a sessão para e dá o comando pronto. Só vale com um dev. (plano 010127-do-sim-a-entrega)

- **A espera do CI cabe numa fase longa.** A sessão esperava o CI por 20 minutos. Num projeto em que ele leva quase uma hora, como o do próprio kit, a fase fechava como "CI pendente". Agora a sessão espera cerca de 2 horas. No Claude Code é uma chamada só, em segundo plano, que não gasta resposta do modelo enquanto espera. No OpenCode, e quando o Claude Code não deixa a chamada em segundo plano (um assistente auxiliar que roda enquanto a sessão espera por ele), são chamadas de 9 minutos, somadas até 2 horas. O `ci --esperar` e o `ci --fechar` das frentes ganham o `--longo`; sem ele, o `ci` segue como era. (plano 010127-do-sim-a-entrega)

- **Plano só proposto não segura a versão.** O `pode-sair` ignora o plano que você ainda não aprovou e que não tem tarefa começada, porque ele não tem código nenhum. Um `pode sair: não` dele não barra mais a versão. (plano 010127-do-sim-a-entrega)

- **A tela é conferida em cada tamanho.** O critério do item diz os tamanhos, como 390x844 e 1440x900. O `navegador` dá um resultado por tamanho, e a página mais larga que a tela reprova naquele tamanho. (plano 010127-do-sim-a-entrega)

- **O medidor conta a resposta copiada uma vez.** Uma sessão retomada copia as respostas antigas, e o medidor as contava duas vezes: no próprio kit, o custo que ele mostrava saía cerca de 11% maior. Agora conta uma vez, e onde houve sessão retomada o custo mostrado cai. A linha de base gravada antes ainda traz a contagem dupla, e o medidor deixa de comparar o Claude Code com ela. Para gravar de novo: `python3 .claude/medir-consumo.py --dias 14 --gravar-baseline`. No Claude Code, a abertura da sessão lembra disso uma vez por dia. (plano 010127-do-sim-a-entrega)

- **O medidor conta quantas vezes você precisou escrever.** O `medir-consumo.py` ganha a linha `PESSOA`: quantas mensagens você escreveu, quantas vieram logo depois de limite ou erro, e quantas perguntas o assistente fez. Mensagem de subagente, de gancho e de `claude -p` não entra. É por ela que se vê se a espera do limite acabou com os "continue". (plano 010127-do-sim-a-entrega)

- **Para quem já usa:** o `atualizar --aplicar` põe as três chaves da espera que faltam, e o que você já pôs fica. Se o `settings.json` tiver formato próprio, ele dá o trecho para colar à mão. O que é do seu projeto, ele não troca: a espera de 2 horas na `etapa` e no `condutor`, os tamanhos de tela (na skill de QA, no `navegador` e no modelo de plano) e a linha `entrega` no modelo de plano se portam à mão, no Passo 4 do `ATUALIZAR.md`. Se a `etapa` ou o `condutor` ainda esperam 20 minutos, o `atualizar` avisa. O `remover` tira as três chaves que ainda têm o valor do kit; a que você mudou fica. (plano 010127-do-sim-a-entrega)

## v1.13.0 (01/01/2027)

- **O prumo agora tem um comando dentro do projeto.** Na raiz, `./prumo painel`, `./prumo atualizar` e os outros rodam na versão que o projeto usa. Só o `atualizar` busca a mais nova. As frentes (`./prumo frentes`) rodam dos arquivos do projeto, e só chamam o pacote quando o ambiente fica num repositório à parte, para falar com o servidor. O que a ajuda, o `instalar` e o `atualizar` mandam rodar começa por `./prumo`. O painel, as frentes, o `remover` e a mensagem para a equipe ficam como estavam. (plano 311226-2-o-comando-no-projeto)

- **A ajuda sai por seção.** `./prumo --help` mostra Frentes, Equipe e Projeto. Fora de um projeto, o `npx` mostra como começar. `-h`, `-help`, `help` e `ajuda` valem o mesmo, e `ajuda <comando>` vale `<comando> --help`. A ajuda das frentes (`./prumo frentes --help`) separa o que você usa do que o assistente e os ganchos chamam. (plano 311226-2-o-comando-no-projeto)

- **O nome que já é seu vale mais.** Se o projeto já tem uma pasta, um arquivo ou um link chamado `prumo`, nada é criado nem tocado. O `instalar` e o `atualizar` dizem isso, e você segue com o `npx`. (plano 311226-2-o-comando-no-projeto)

- **No Claude Code, o assistente auxiliar não assume frente pelo comando novo.** A trava das frentes barra o `./prumo frentes assumir` de um subagente, como já barrava o do `frentes.sh`. No OpenCode ela só olha a escrita de arquivo, como antes. (plano 311226-2-o-comando-no-projeto)

- **Um erro no plano de dois devs não solta o arquivo do outro.** Antes, uma linha errada no plano deixava um dev editar o arquivo do outro. Um acento gravado em outra codificação fazia o mesmo, sem aviso. O plano de dois devs ou mais, quando é o único em andamento, segue dono mesmo com erro. Três erros ainda soltam os arquivos até o conserto: uma tarefa que espera por ela mesma, a linha `devs:` que não se lê e o plano que perdeu a lista de tarefas. O plano com um deles não passa no commit nem no envio. O arquivo que o plano dá a duas frentes fica recusado para as duas até o acerto. (plano 311226-nenhuma-frente-solta)

- **Plano em andamento com erro novo é barrado no commit e no envio.** O commit, a conferência antes do envio (`faixa`) e o `ambiente enviar` recusam e mostram o erro. Se você acabou de aprovar o plano, a tela dá duas saídas: consertar, ou voltar o status para `proposto`. Só o erro novo barra: o que o plano já tinha passa. Vale também com um dev só. O commit só é conferido com os ganchos do git do prumo ligados, e o de merge não é. O plano em andamento também não perde o status nem a lista de tarefas por engano. O plano que nunca teve a lista de tarefas (o bloco `plano`) se aprova e se commita como sempre. (plano 311226-nenhuma-frente-solta)

- **Quem fica sabe como assumir a frente de quem saiu.** A frente é inteira de uma pessoa: você termina a sua e assume a outra. Ao assumir, a tela avisa que no seu computador só está o que a pessoa enviou, e mostra como ver o que ficou pelo meio. O passo a passo está na documentação, em "Quando alguém sai no meio do plano". Quem termina a frente e marca a última tarefa antes de enviar não é mais barrado nos próprios arquivos. (plano 311226-nenhuma-frente-solta)

- **Quem volta lê com quem a frente está.** Antes, quem tinha perdido a frente podia trabalhar nela sem saber. Depois que o computador dela recebe a troca, a edição, o commit e a `faixa` recusam os arquivos da frente e dizem o nome de quem ficou. A `faixa` busca a troca sozinha. (plano 311226-nenhuma-frente-solta)

- **O que o outro concluiu conta no seu computador.** Com os planos no ambiente à parte, o aviso do commit deixa de pedir a tarefa que o outro já fez, e o painel mostra os commits dele. Uma falha no meio da publicação não corta o mapa de tarefas. (plano 311226-nenhuma-frente-solta)

- **Para quem já usa:** o `atualizar --aplicar`, ainda pelo `npx`, traz tudo, sem gancho novo. Se você editou uma peça das frentes ou da conferência do plano, todas elas esperam juntas até você escolher, e a tela diz o comando. Se o `spec/_fontes` vai no commit do projeto, o arquivo `prumo` vai também; onde o git o ignora, o `.git/info/exclude` ganha as duas linhas do `./prumo`. O plano que já estava em andamento com erro segue passando no commit, e o de dois devs ou mais passa a guardar os arquivos de cada frente. Com o ambiente à parte, o `./prumo` não vai ao servidor: cada computador ganha o seu, também no `ambiente receber` e no `ambiente clonar`. (planos 311226-2-o-comando-no-projeto e 311226-nenhuma-frente-solta)

## v1.12.0 (30/12/2026)

- **Veja o que está acontecendo no projeto.** Rode `npx @bsdesenv/prumo painel` na pasta do projeto. Ele mostra o que está pronto, o que anda, o que falta e quem espera por quem, no terminal e num README só seu, dentro da pasta do git: nada vai para o projeto. Ele só busca no servidor quando você o roda. (plano 281226-2-o-painel-no-computador)

- **É opcional.** Ele só liga quando você roda o comando, e o mesmo comando com `--remover` desliga. (plano 281226-2-o-painel-no-computador)

- **Para quem já usa:** depois do `atualizar --aplicar`, três ganchos do git, um gancho do Claude Code e um plugin do OpenCode passam a chamar o painel. Com o painel desligado, eles não fazem nada. Se você editou um desses três ganchos do git, ele fica como está, e o `atualizar` diz qual. (plano 281226-2-o-painel-no-computador)

## v1.11.0 (28/12/2026)

- **Uma trava só.** Antes, cada comando passava por duas travas. A antiga saiu inteira, e a nova faz o que as duas faziam. (plano 271226-uma-trava-so)

- **Cada comando espera bem menos.** Nas medidas do kit, a espera num `ls` caiu para um terço, e num `git status`, para um quinto. (plano 271226-uma-trava-so)

- **Menos bloqueio à toa.** Em 12.000 comandos que o assistente já rodou de verdade, a trava antiga barrava 793, e a nova barra 506. Os que mais barravam à toa agora passam: ler um registro de fora do projeto com a pasta numa variável, e um texto que só cita um comando perigoso. Passam também: `git branch -d`, `git clean -d`, `git clean -nd`, `git restore .github/ci.yml`, `sudo cp -rf`, apagar a pasta temporária que o próprio comando criou e `foreman start -e .env`. (plano 271226-uma-trava-so)

- **Alguns comandos passam a ser barrados.** Gravar no `.env` por um grupo de comandos, um laço ou um `>` sozinho. Apagar com `sudo -n rm` ou `doas rm`. `git checkout HEAD .` e `git checkout main .`, que descartam tudo. `dotenv -- tail -f .env` e `dotenv -f .env get`, que mostram o arquivo. Ler um arquivo protegido com o nome numa variável (`F=composer.lock; cat $F`). E, sem precisar: `diff --exclude vendor`, e o `rm` de outro programa depois de uma opção do `sudo`, como `sudo -n docker rm` (`sudo docker rm` passa). (plano 271226-uma-trava-so)

- **O assistente deixa de ler e editar qualquer arquivo `*.env`**, como o `producao.env`. As duas regras novas entram no `settings.json` de quem ainda tem as do `.env`. Se você tirou essas, nada muda para você. (plano 271226-uma-trava-so)

- **Os subagentes também não gravam mais no projeto por um grupo de comandos, um laço, um `>` para um caminho guardado numa variável ou um `sh -c` dentro do contêiner.** No do contêiner, um caminho relativo barra mesmo que o contêiner não use a pasta do projeto. (plano 271226-uma-trava-so)

- **O teste da trava e a tabela de casos dele saíram do seu projeto.** O kit testa a trava antes de cada versão. Para saber, no seu terminal, o que ela diz de um comando, sem rodá-lo: `python3 .claude/hooks/guarda/guarda.py --explicar "<comando>"`. (plano 271226-uma-trava-so)

- **Ao atualizar, veja se sobrou a tabela antiga.** O `atualizar --aplicar` apaga os dois arquivos que estão como o kit os entregou. A tabela que você editou, ou que o assistente adaptou na instalação, fica e aparece como `sobra`. O resto é atualizado, mas a versão do projeto só muda depois da sua escolha. Antes de apagar, leve os seus casos para o `.claude/guarda.json`, como exemplos das regras. O `--aceitar` apaga a sobra e guarda uma cópia em `~/backups-ia`. (plano 271226-uma-trava-so)

- **Se você somou regra sua no `safety-net.sh`, anote-a antes de trocar o arquivo.** O `atualizar` o dá por editado, e as travas de comando, dos subagentes e das frentes ficam como estavam até você escolher, porque só funcionam juntas. Vale o mesmo para qualquer arquivo delas que você tenha editado. Com mais de um editado, troque-os juntos: trocar só um não troca nenhum, e a tela diz quais citar. O arquivo novo não tem regra dentro: depois da troca, some a sua ao `.claude/guarda.json`. O `--aceitar` também troca esse arquivo, com cópia em `~/backups-ia`. (plano 271226-uma-trava-so)

- **Depois de atualizar, peça ao assistente que tire das instruções o teste antigo.** O `CLAUDE.md` e a `spec/` são seus, e o kit não os troca. O Passo 4 do `ATUALIZAR.md` diz o que procurar. A permissão de rodar o teste fica no `settings.json`, sem efeito, até o `remover`. (plano 271226-uma-trava-so)

- **O `remover` leva também o que o kit aposentou**, mesmo de quem não atualizou antes. O que você editou fica, e a tela mostra. (plano 271226-uma-trava-so)

## v1.10.0 (27/12/2026)

- **A trava passa a conhecer as ferramentas do seu projeto.** Até aqui, ela barrava os mesmos comandos em todo projeto e, além do SQL, das ferramentas de banco só conhecia as do Laravel. Agora cada projeto tem a sua lista, em `.claude/guarda.json`. O assistente olha o que o projeto usa em cinco assuntos (banco, contêiner, nuvem, publicação e atalhos) e soma as regras que faltam, cada uma com exemplos do que barra e do que passa. A regra com exemplo errado não entra. (plano 261226-a-lista-de-guarda-do-projeto)

- **Ao atualizar, o que era barrado no uso comum continua barrado.** As regras de Docker, Kubernetes, Laravel e Eloquent saíram do kit e foram para a lista do seu projeto. O `atualizar` cria essa lista sozinho. Se ela já existe, fica como está. No Laravel, o `migrate` e os outros passam a ser barrados também pelo `sail artisan` e pelo `./artisan`. (plano 261226-a-lista-de-guarda-do-projeto)

- **Depois de atualizar, peça ao assistente que complete a lista.** Ele roda `python3 .claude/hooks/guarda/guarda.py --conferir`, que diz o que falta, o que procurar no projeto e como somar. Confira o resultado. Se a sua pasta `.claude/` vai para o git, no projeto ou no repositório à parte, a lista vai junto e vale para a equipe. Se não vai, a lista vale só nesta máquina. (plano 261226-a-lista-de-guarda-do-projeto)

- **O `safety-net.conf` acabou.** Se você o usava para liberar `migrate` e `db:seed`, eles seguem liberados: a lista nasce sem essas duas regras. O arquivo sai do projeto, a cópia fica em `~/backups-ia`, e a tela mostra o caminho. (plano 261226-a-lista-de-guarda-do-projeto)

- **O assistente soma regra, mas não tira nem muda.** Tirar ou mudar uma regra é com você, no editor. No Claude Code, com a lista no git, a regra que sumiu aparece como aviso no fim da resposta até a mudança ir ao commit. (plano 261226-a-lista-de-guarda-do-projeto)

- **O assistente não mexe mais na própria trava sem querer.** Um comando que apaga, move ou reescreve a lista, a trava ou os arquivos dela é barrado, também quando o alvo é a pasta `.claude` inteira. Pelo terminal, ele também não grava mais nos dois `settings`, nos arquivos de servidor (`.mcp.json` e `opencode.json`) nem em um gancho seu dentro de `.claude/hooks`. Para editar o `settings.json` e o `settings.local.json`, o assistente passa a pedir o seu sim. (plano 261226-a-lista-de-guarda-do-projeto)

- **Mais formas de apagar são barradas em todo projeto.** Entre elas, apagar uma tag, desligar ou esvaziar o histórico de segurança do git, forçar o envio com `+branch` e apagar arquivos por dentro de um código em PHP ou Ruby (em Python e Node, já eram). (plano 261226-a-lista-de-guarda-do-projeto)

- **A mensagem de bloqueio diz a regra e a lista e, quando a regra traz, o que fazer no lugar.** Assim dá para saber se a regra é do kit ou do seu projeto. (plano 261226-a-lista-de-guarda-do-projeto)

- **Se a lista ficar com erro de escrita, todo comando do terminal é barrado até o conserto.** A mensagem diz o arquivo, a linha e o que fazer. Acontece, por exemplo, com as marcas que o git deixa quando duas pessoas mudam o mesmo trecho. Conserte no seu editor. (plano 261226-a-lista-de-guarda-do-projeto)

- **Para quem usa o Laravel Sail:** dentro do `sail exec`, um comando que cita um arquivo de segredo agora é barrado mesmo quando só mostra o nome dele. (plano 261226-a-lista-de-guarda-do-projeto)

## v1.9.1 (26/12/2026)

- **Trocar de branch não apaga mais os seus planos.** Vale para quem guarda o ambiente num repositório à parte. Ao trocar de branch, ou num merge ou pull, o git do projeto podia tirar da pasta os planos e as regras. O `salvar` e o `enviar` tomavam isso por um pedido seu e apagavam os mesmos arquivos no servidor da equipe. Agora o que está salvo volta: na hora, se a trava do git do prumo estiver ligada, ou no próximo `salvar`, `receber` ou `iniciar`. Nada é escrito por cima de um arquivo que está na pasta. O que você editou e ainda não salvou não volta: rode `prumo ambiente salvar` antes de trocar de branch. (plano 251226-o-ambiente-nao-some-da-pasta)

- **O texto velho não passa por cima do novo.** Um branch antigo pode pôr na pasta a versão velha de um plano. O `salvar` agora a deixa de fora e diz por quê. Se a versão certa for mesmo a da pasta, rode `prumo ambiente salvar --da-pasta <arquivo ou pasta>`. (plano 251226-o-ambiente-nao-some-da-pasta)

- **Se os seus planos ainda estão também no git do projeto, tire-os de lá.** Com as duas cópias, o prumo nem sempre consegue saber em cima de qual delas você escreveu, e pode pedir a confirmação do `--da-pasta` mais de uma vez. A tela mostra os dois passos: primeiro diga qual versão vale, com o `--da-pasta` ou apagando o arquivo da pasta e rodando o `receber`; depois tire a cópia do git do projeto com o `git rm -f --cached` que ela dá, e faça um commit. O arquivo não sai do disco. O que ficou de fora continua de fora até você escolher. (plano 251226-o-ambiente-nao-some-da-pasta)

- **Apagar um arquivo do ambiente é um pedido.** Apagar da pasta já não apaga do ambiente: o arquivo volta. Para apagar de vez, rode `prumo ambiente salvar --apagar <arquivo ou pasta>`. Se você trocou o nome de um arquivo e o nome antigo voltou, a tela dá o comando. (plano 251226-o-ambiente-nao-some-da-pasta)

- **Com duas versões por juntar, vale o mesmo.** Quando você e outra pessoa mudam o mesmo trecho, o `receber` marca o arquivo para você resolver. Se ele sumir da pasta antes disso, volta com as marcas. Para ficar sem ele, use o `salvar --apagar`. (plano 251226-o-ambiente-nao-some-da-pasta)

- **O ambiente obedece a uma pasta só.** Numa worktree, ou numa cópia da pasta feita com `cp -R`, o `salvar`, o `receber` e o `enviar` recusam e dizem qual é a pasta certa. Para ter uma segunda cópia com ambiente, use `git clone` e `prumo ambiente clonar`. (plano 251226-o-ambiente-nao-some-da-pasta)

- **O instalar e o atualizar devolvem antes de escrever.** Num projeto ligado a um repositório à parte, os dois trazem de volta o que falta na pasta antes de qualquer pergunta. O `atualizar` sem `--aplicar` e o `instalar --simular` só dizem o que falta. (plano 251226-o-ambiente-nao-some-da-pasta)

- **O que vai sair do servidor aparece primeiro.** O `enviar` abre com a lista do que vai apagar no servidor, e o `receber` diz o que a outra pessoa apagou. (plano 251226-o-ambiente-nao-some-da-pasta)

- **Já perdeu um plano numa versão anterior?** `prumo problemas sumiu` mostra, passo a passo, como trazê-lo de volta pelo histórico do ambiente. (plano 251226-o-ambiente-nao-some-da-pasta)

- **Duas pessoas no mesmo ambiente: atualizem as duas.** Quem fica na 1.9.0 ainda pode apagar, sem querer, um arquivo no servidor. Quem já está na 1.9.1 vê a lista ao receber. Os comandos que dividem um plano entre pessoas (`frentes.sh`) passam a pedir a 1.9.1. (plano 251226-o-ambiente-nao-some-da-pasta)

- **O `frentes.sh prompts` não passa por cima do que você escreveu.** Se um dos textos que ele gera tem mudança sua que não foi salva, ou se o `README.md` da pasta do plano é seu, ele não grava nenhum e diz qual é e o que fazer. O texto de uma frente que saiu do plano só é apagado quando está salvo; com uma pessoa só no plano, saem todos, com o README gerado. Nada é gravado nem apagado através de um link. (plano 251226-o-ambiente-nao-some-da-pasta)

## v1.9.0 (25/12/2026)

- **Duas pessoas dividem o mesmo plano com o ambiente num repositório à parte.** Antes, isso só dava com tudo junto do projeto. Agora os comandos das frentes (`frentes.sh prompts`, `assumir`, `frente`, `comunicar`, `comunicados`, `faixa` e `pode-sair`) funcionam também com o plano no repositório à parte, ligado a um servidor. O código vai pelo git do projeto; o plano e os recados vão pelo ambiente. (plano 241226-3-dois-devs-no-mesmo-plano)

- **Duas pessoas no ambiente à parte: o segundo envio não para mais.** O arquivo que liga cada tarefa ao commit dela (`docs/plans/mapa-tarefas.tsv`) fazia o envio da segunda pessoa parar, porque as duas tinham escrito nele. Agora as linhas das duas ficam. O problema vinha da 1.7.0, e nada se perdia. (plano 241226-3-dois-devs-no-mesmo-plano)

- **O recado enviado com atraso agora aparece.** O recado escrito antes da sua última leitura, e enviado só depois dela, nunca era mostrado. Agora é. Vale também com tudo junto do projeto. (plano 241226-3-dois-devs-no-mesmo-plano)

- **Em pasta com espaço no nome, o recado volta a funcionar.** Ali ele não era gravado nem lido. (plano 241226-3-dois-devs-no-mesmo-plano)

- **Quem escreveu o recado vê a resposta e o fechamento.** Antes, eles não apareciam para quem abriu o assunto. (plano 241226-3-dois-devs-no-mesmo-plano)

- **Quem atualizar no meio de um plano vê os recados abertos mais uma vez.** É só dessa vez, e não há nada a fazer. (plano 241226-3-dois-devs-no-mesmo-plano)

- **`prumo ambiente enviar --so` e `receber --so-busca`, para as peças do kit.** O primeiro envia só os arquivos indicados, com o conteúdo que está na pasta dita em `--de`, em cima do que o servidor do ambiente tem. O que você tem por salvar, ou salvo e ainda não enviado, não vai junto. A pasta do projeto só muda depois de o servidor aceitar. O segundo só atualiza a cópia do servidor que este computador guarda, sem mexer na pasta. Quem usa os dois é o próprio kit: você não precisa rodar. (plano 241226-3-dois-devs-no-mesmo-plano)

- **Ctrl+C num comando `prumo ambiente` sai com uma frase.** Antes, a tela enchia de mensagem de erro do programa. (plano 241226-3-dois-devs-no-mesmo-plano)

- **Quem fica com cada parte se decide no servidor do ambiente.** Se as duas pessoas pedem a mesma parte, vale quem chegou primeiro ao servidor. Fora o que chega do servidor, a sua pasta só muda depois de ele aceitar o envio: sem conseguir enviar, nada fica gravado. Se você mexeu no plano e não salvou, ou salvou e não enviou, o comando para e diz o que rodar antes. (plano 241226-3-dois-devs-no-mesmo-plano)

- **O recado vai na hora, e sozinho.** Com o plano no repositório à parte, o `comunicar` envia só o recado, tenha você o que tiver pela metade. Se ele não puder ir (o servidor não responde ou recusa, o plano ainda não está lá, ou há recado ou anotação sua nos comunicados que ainda não foi), fica gravado na sua cópia, e a mensagem diz o motivo e como enviar. (plano 241226-3-dois-devs-no-mesmo-plano)

- **O que é dos dois se lê no servidor, e não na sua pasta.** Os recados, quem está em cada parte e o `pode sair` do plano vêm do servidor do ambiente, mesmo com mudança sua por salvar. Se a outra pessoa assumiu a sua parte, ou se o plano que está lá ficou quebrado, a conferência antes do envio do código (`frentes.sh faixa`) para e diz, e o texto que o assistente recebe manda rodá-la. O `pode-sair` também para quando há mudança sua no plano que ainda não foi enviada. Se o servidor não responde, o comando diz que não conferiu, em vez de dizer que não há nada novo; a `faixa` avisa e deixa o envio seguir. (plano 241226-3-dois-devs-no-mesmo-plano)

- **Pegar uma parte não apaga arquivo do ambiente.** Se o git do código ainda guarda uma cópia velha de um arquivo do ambiente, no servidor ou no seu branch, o comando para antes de gravar, deixa o seu arquivo como estava e diz como tirar a cópia. O `git pull` e o `git checkout` comuns ainda não têm essa proteção: salve o ambiente antes de ir a um branch antigo. (plano 241226-3-dois-devs-no-mesmo-plano)

- **Aviso quando a fundação (a parte comum) está marcada como pronta e o código não chegou.** Ao pegar a sua parte, o assistente avisa se não acha no servidor do projeto o commit de uma tarefa que vem antes das duas. É um aviso, e não uma recusa. (plano 241226-3-dois-devs-no-mesmo-plano)

- **O texto que cada pessoa recebe para começar segue o lugar do plano.** Com o plano no repositório à parte, o assistente faz o commit só com o código, sem nada do plano na mensagem. Confere se a parte ainda é sua, envia o código, depois marca a tarefa como pronta e envia o ambiente. Onde a entrega é por pedido de revisão, o nome do branch enviado não leva o nome do plano. Com o plano junto do projeto, o texto não muda. (plano 241226-3-dois-devs-no-mesmo-plano)

- **Ao aprovar o plano, ele já vai para a outra pessoa.** Com duas pessoas e o plano no repositório à parte, o assistente recebe o ambiente antes de conferir o plano, e o envia na aprovação e de novo quando a parte comum termina. (plano 241226-3-dois-devs-no-mesmo-plano)

- **A anotação pequena vai para a parte de cada um.** Com duas pessoas ou mais, o que aparece para arrumar depois vai para a parte de quem achou, dentro do plano, e não mais para o `spec/estado.md`: com as duas escrevendo nele, as linhas davam conflito. Vale com o plano junto do projeto e à parte. (plano 241226-3-dois-devs-no-mesmo-plano)

- **O instalador e a documentação dizem que o repositório à parte também serve para duas pessoas no mesmo plano.** Mudam a tela "Onde fica o ambiente de IA deste projeto?", o README e a documentação, que explica o que é diferente nesse caso. (plano 241226-3-dois-devs-no-mesmo-plano)

## v1.8.1 (24/12/2026)

- **O Claude Code pergunta antes de gravar um servidor MCP.** Antes, o `settings.json` do kit aprovava todo servidor, e em alguns modos de permissão o assistente gravava o `.mcp.json`, o `opencode.json` ou o `opencode.jsonc` sem perguntar. Agora ele pede o seu sim antes de editar qualquer um dos três, em todo modo, na extensão do VS Code e no terminal. (plano 241226-2-servidor-e-registro)

- **O que a pergunta não alcança.** Ela vale para a edição de arquivo. Gravar o servidor por comando de terminal ainda passa sem pergunta no OpenCode e no modo sem permissões do Claude Code. A lista inteira está na seção 10.1C da documentação. (plano 241226-2-servidor-e-registro)

- **A linha que aprovava todo servidor saiu.** Os dois servidores do kit (`chrome-devtools-mcp` e `context7`) são aprovados pelo nome no `.claude/settings.json`, e não mais no `settings.local.json`, que é de cada pessoa. No terminal, um servidor novo espera o seu sim. (plano 241226-2-servidor-e-registro)

- **Quem já instalou recebe a pergunta no `atualizar --aplicar`.** O `settings.json` ganha as três regras de pergunta, e o resto dele fica igual. Se a linha que aprova todo servidor ainda estiver lá, o `atualizar` avisa, com os dois nomes para pôr no lugar, um por linha, até ela sair. O `remover` tira as três regras do kit, e a que a pessoa pôs fica. (plano 241226-2-servidor-e-registro)

- **O OpenCode também pergunta antes de gravar um servidor MCP.** O `.mcp.json`, o `opencode.json` e o `opencode.jsonc` pedem o seu sim em qualquer pasta, como no Claude Code. A sua regra que nega, e a que libera um caminho, continuam valendo, e o `plan` e o `explore` seguem sem gravar nada. Chega com o plugin, na atualização. (plano 241226-2-servidor-e-registro)

- **No OpenCode, mover um arquivo por cima de um desses três, ou escrever o nome com outra maiúscula, é barrado.** Esses dois caminhos passavam sem a pergunta. A trava diz o motivo e o jeito certo: gravar com o `edit` ou o `write`, no nome certo, onde a pergunta aparece. (plano 241226-2-servidor-e-registro)

- **A trava para de gravar os comandos que barra ou não reconhece.** Eles podiam trazer senha, e o `.claude/hooks/safety-net.log` guardava cada um inteiro. O motivo do bloqueio continua na tela, para o assistente e para você, e nenhuma proteção mudou: sai só o arquivo que ninguém lê. (plano 241226-2-servidor-e-registro)

- **O registro antigo da trava: apague o arquivo.** Quem instalou antes encontra o `.claude/hooks/safety-net.log`, e o `atualizar` avisa, com o caminho e o que fazer, enquanto ele existir. A sobra dele, o `safety-net.log.tmp`, tem o mesmo aviso. É só apagá-lo; troque as senhas só se ele já foi ao git. (plano 241226-2-servidor-e-registro)

- **O que é só da pessoa não vai mais no commit da equipe.** Com o ambiente no git do projeto, o `.claude/.gitignore` do kit vai junto e deixa de fora o `settings.local.json` e o registro antigo da trava, também para quem só clona. Nos outros destinos, a pasta `.claude/` de quem instala já ficava fora do git do projeto. O `.gitignore` da raiz não muda. Quem já instalou recebe o `.claude/.gitignore` no `atualizar --aplicar`, e quem tem um próprio fica com o dele. (plano 241226-2-servidor-e-registro)

- **O `atualizar` avisa do que está no git por engano.** Quando o `.claude/settings.local.json` já está no git, ele diz o `git rm --cached` para tirá-lo; quando o `.claude/.gitignore` próprio não o cobre, diz a linha para pôr nele. O aviso some quando fica resolvido. (plano 241226-2-servidor-e-registro)

## v1.8.0 (24/12/2026)

- **A guarda de segredo barra, no `.env`, o que a trava deixava passar.** Antes, a trava conferia a leitura do segredo por uma lista de programas que leem arquivo, e o relatório de uma instalação da 1.6.2 achou 8 dos 13 casos furados, nos dois runtimes. Agora a trava chama a guarda (`.claude/hooks/guarda/`) antes de qualquer outra checagem do Bash, e a guarda barra o comando que lê, cria, reescreve, apaga ou envia, pelo nome, um arquivo de segredo (`.env`, `*.env`, `.envrc` e `.env.` com qualquer sufixo). Ver se ele existe, mudar a permissão e tirá-lo do git passam (`ls`, `[ -f .env ]`, `chmod`, `git rm --cached`). Os modelos (`.env.example`, `.env.sample`, `.exemplo`, `.dist`, `.template`, `.tpl`) a guarda deixa ler, mas a regra `Read(**/.env*)` do `settings.json` continua barrando a leitura deles, como na 1.7.0. (plano 161226-2-guarda-f1-segredo)

- **O que muda no dia a dia com a guarda.** Criar, copiar, apagar ou versionar o `.env` por comando vira passo da pessoa, no terminal dela: `cp .env.example .env`, `touch .env`, `rm .env` e `git add .env`, que passavam, barram. Para rodar o projeto com o arquivo, passam a opção `--env-file .env`, no programa que a tem, `dotenv -e .env -- <comando>` e `dotenvx run -f .env -- <comando>`, e passa o programa que lê o `.env` sozinho (`foreman start`, `docker compose up`). Barram, por exemplo, `foreman start -e .env`, `godotenv -f .env`, `env-cmd -f .env` e `make dev ENV_FILE=.env`. O nome dentro de um texto entre aspas também barra, quando o programa não é dos que só recebem texto: `npx jest -t 'lê o .env'` barra, e o `echo` e a mensagem do `git commit` passam. Cada comando do assistente leva perto de 0,1 s a mais, porque a guarda roda antes da trava. (plano 161226-2-guarda-f1-segredo)

- **Sem a pasta da guarda, a trava barra todo Bash.** Quem perde a pasta `.claude/hooks/guarda/` fica sem Bash até restaurá-la, inclusive para o `atualizar`. O reparo é no terminal, fora do agente: `npx @bsdesenv/prumo atualizar --aplicar` traz a pasta que falta, ou `npx @bsdesenv/prumo instalar` reinstala.

- **A busca recursiva que chega ao segredo barra, e diz como excluí-lo.** `grep -r`, `rg --hidden`, `ag -u` e `git grep --no-index` barram quando há um `.env` na pasta que percorrem, e passam quando o comando o exclui (`--exclude='*.env*'` no `grep`, `-g '!*.env*'` no `rg`). O que a guarda não confere em 5 segundos barra.

- **A busca recursiva anda a pasta do `cd`.** Depois de um `cd` ou `pushd`, a busca anda a pasta de origem e a do `cd`, porque a guarda não sabe se o `cd` rodou. `cd <pasta com .env>; grep -r x .` barra numa origem limpa, e `cd sub; grep -rn x leiame.md` passa numa origem com `.env`, porque o arquivo não é pasta em nenhuma das pastas possíveis. O `cd` que passa por um link (`cd -P link/..`) vale as duas leituras, a do texto e a do disco, e o lançador (`sudo`, `timeout`, `docker exec`) anda as mesmas pastas. O `cd` que a guarda não resolve (`cd -`, `popd`, `cd "$X"`) faz a busca recursiva sem caminho escrito barrar, pedindo o caminho da pasta. O `CDPATH` fica entre os limites declarados.

- **No OpenCode, a trava confere a pasta em que o comando roda.** O comando que vem com uma pasta de trabalho própria (`workdir`) era julgado como se rodasse na pasta da sessão, e lia um arquivo protegido sem barrar. Agora a trava recebe a pasta do comando. (plano 161226-2-guarda-f1-segredo)

- **Dá para perguntar à guarda antes de rodar.** `guarda.py --explicar "<comando>"` diz se o comando barra, com o motivo, sem rodá-lo. `guarda.py --casos <arquivo>` julga um arquivo de casos e mostra só os que divergem. Rode no seu terminal: pelo assistente, a guarda barra até a pergunta, porque a linha nomeia o arquivo.

- **Limites escritos, sem remendo.** Onde só se fecha imitando um programa (uma substituição `$(...)`, o link que a busca segue, um link lido por `sudo`), a guarda declara o limite na documentação (seção 10.1B) e não tenta adivinhar. Dois limites pesam mais: copiar ou enviar a pasta inteira (`scp -r .`, `rsync -a .`, `zip -r a.zip .`) leva o `.env` junto, e o programa que carrega o arquivo pode mostrá-lo (`docker compose config`). Os dois já passavam na 1.7.0.

- **Os dois testes da trava rodam em partes, ao mesmo tempo.** O `safety-net.test.sh` e o `safety-net.test.mjs` julgam os mesmos casos e, numa máquina de vários núcleos, levam menos tempo. Parte que morre ou caso que fica sem julgamento reprova. Quem roda a bateria no próprio projeto espera menos. (plano 221226-2-a-espera-sem-regravar)

- **Um caso do teste da trava mudou de lado, e o `atualizar` diz qual linha trocar.** A guarda barra `cd <pasta> && git grep --no-index` com `':!.env'`, porque não sabe se o `cd` rodou, e ensina a forma que passa, `':!*.env*'`. A tabela de casos (`.claude/hooks/safety-net.fixtures.txt`) é do projeto, e o kit não a troca: sem o ajuste de uma palavra, o teste da trava acusa 1 caso, com a proteção em dia. (plano 161226-2-guarda-f1-segredo)

- **O medidor recomenda o prazo do cache por tipo de agente.** Antes, uma linha só somava todos os subagentes e escondia quem passa a fase esperando. Agora sai uma linha por tipo com 100 turnos ou mais, e ela diz quanto da gravação já está em 1 hora. (plano 221226-2-a-espera-sem-regravar)

- **O pacote ficou bem menor: de 5,2 MB para 1,4 MB.** Ele levava o texto de toda versão antiga de toda peça, e nove
  décimos desse texto ninguém lia. Agora leva só o dos modelos que o `remover` compara e o do `pre-commit`, que a
  atualização usa para guardar as listas do projeto. Das outras peças vai a impressão digital de cada versão, e a cópia
  antiga continua reconhecida. (plano 241226-o-pacote-so-com-o-que-se-le)

## v1.7.0 (23/12/2026)

### Instalar e atualizar

- **Basta dizer "continue a instalação do prumo".** O projeto ganha a skill `prumo` (`.claude/skills/prumo/SKILL.md`), nos dois assistentes. Ela acha o kit pelo `npx`, segue o roteiro, continua ou faz a atualização e diz o que falta. Só roda o `npx` se a versão do `kit.json` são três números com ponto; em outra forma, pergunta, e nenhuma confirmação do assistente é dispensada. Os blocos do `COMO-REPLICAR.md` também acham o kit sem o clone, e no fim o assistente oferece, um de cada vez, o que é decisão sua. **Mudança de comportamento: antes, a frase do fim era longa e trazia o comando ou o caminho do kit para copiar. Agora é a curta; pelo clone ela ainda traz a pasta, e sem nenhum dos assistentes no computador sai uma frase completa, que aponta a skill.** (plano 221226-continue-a-instalacao)

- **O fim oferece abrir o assistente.** Se falta algo a ele, num terminal com o Claude Code ou o OpenCode vem "Abrir agora?": o Enter abre o assistente no projeto, já com a frase, que aparece na tela antes. Quando ele fecha, o instalador só diz "Pronto" se nada falta ao assistente. Sem essa pergunta, o fim mostra o que foi feito, a lista "Falta você" (só os seus passos, numerados, com o comando para copiar) e a frase. **Mudança de comportamento: antes, o fim só mostrava a lista e a frase. Sem terminal, ou com `--recomendado`, `--sem-perguntas` ou `--simular`, nada pergunta e nada abre.** (planos 201226-instalador-sem-duvida e 221226-continue-a-instalacao)

- **Quem trabalha pelo editor abre a conversa pelo ícone.** No terminal do VS Code ou do Cursor, com a extensão do Claude Code, o fim manda abrir uma conversa nova pelo ícone e escrever a frase. A extensão passa a contar como Claude Code neste computador. (plano 221226-continue-a-instalacao)

- **Com o Recomendado, são três perguntas até instalar.** Os assistentes, "Como você quer instalar?" e "Instalar agora?". O resumo diz o que foi assumido e como trocar. **Mudança de comportamento: antes, com o OpenCode, o Recomendado ainda perguntava os três modelos dele.** (plano 201226-instalador-sem-duvida)

- **O OpenCode funciona sem escolher modelo nem rodar `npm install`.** Sem escolha, ele usa o modelo que você já usa, e nada fica pendente. O OpenCode cria sozinho o que precisa ao abrir; o `npm install` da conferência da mensagem de commit continua. **Mudança de comportamento: antes, o modelo ficava na lista do que faltava, e o marcador no arquivo impedia o OpenCode de começar. O problema `opencode-npm` saiu do `problemas`.** (plano 221226-continue-a-instalacao)

- **A instalação não traz mais servidor MCP de uma stack só.** O `.mcp.json` traz o `chrome-devtools-mcp` e o `context7`, e o `opencode.json` não traz mais o bloco `mcp`. Depois, o assistente propõe o servidor que a sua stack pede, um de cada vez, dizendo o que ele faz, o que roda na máquina e de onde vem, e só grava com o seu sim. **Mudança de comportamento: antes, o projeto recebia um servidor de PHP com o caminho por preencher. O que você já configurou fica como está.** (plano 201226-instalador-sem-duvida)

- **"Pronto" sai quando a instalação terminou de verdade.** Um comentário do `settings.json` e um texto do `spec-analyze` não contam mais como pendência, e a tabela de preço sai da instalação e da atualização: o `aviso-consumo` cuida dela na primeira conversa depois. **Mudança de comportamento: o problema `precos-ausente` saiu do `problemas`.** (plano 221226-continue-a-instalacao)

- **A instalação não segura a pessoa.** O Claude Code abre sem os 29 avisos de regras `Write(...)`, que saíram do `deny` porque a `Edit(...)` igual já protege. A conferência da trava nos roteiros leva segundos, não minutos, e mostra quando ela está desligada. A conversa da instalação fica sem os avisos de custo, nos dois assistentes, e a tela diz como chegar ao "Yes" na pergunta de confiança do Claude Code. (plano 221226-continue-a-instalacao)

- **O passo final guarda no git também a `spec/`.** Se o que você escolheu pôr no git ainda não está lá, o comando do fim leva a `spec/` junto do `.gitignore`, e só o que a tela mostrou. **Mudança de comportamento: antes, só o `.gitignore` era pedido.** (plano 221226-continue-a-instalacao)

- **Quem já tem o prumo vê o que vai mudar.** A tela mostra a versão instalada, a nova e quantos arquivos do kit mudam, depois pergunta "Atualizar agora?", com a opção de ver a lista. Sem nada a mudar, diz que o prumo está em dia. (plano 221226-continue-a-instalacao)

- **A atualização diz o que aconteceu, e o Ctrl+C cancela.** Com aviso na tela, o fim não diz mais "nada pendente". O `--aplicar` acerta a linha de modelo do OpenCode, sem tocar no modelo que você escreveu. **Mudança de comportamento: antes, o Ctrl+C na primeira pergunta valia "não" e a atualização seguia; agora ela para, com a saída 130.** (plano 221226-continue-a-instalacao)

- **Tudo em português simples.** As perguntas dizem o que cada opção faz, os modelos vão do forte ao leve, e o ← apaga a resposta antiga da tela. A ajuda do `instalar`, do `atualizar`, do `remover` e do `problemas` traz exemplos logo no começo, e uma opção que não existe sai com o conserto e saída 2. O `--simular` separa o que é do assistente do que é seu. **Mudança de comportamento: antes, a ajuda misturava inglês ("usage:", "options:").** (planos 201226-instalador-sem-duvida e 221226-continue-a-instalacao)

- **Quem usa só o OpenCode recebe o processo e o medidor de gasto.** Entram as skills `spec`, `spec-analyze` e `consumo` e o medidor, que ali fala só do OpenCode. (plano 221226-continue-a-instalacao)

- **Correções do instalador.** Avisa quem tem o OpenCode 2.x, onde a trava e os plugins do kit não carregam (antes, só o `atualizar` avisava). Num terminal simples (`TERM=dumb`), pergunta antes de gravar; num que informa tamanho zero, não corta as linhas. Com `--projeto` apontando para outra pasta, os modelos do OpenCode vêm da pasta do projeto. (planos 201226-instalador-sem-duvida e 221226-continue-a-instalacao)

- **Página e README novos.** A página ficou com um terço do texto: o problema, a prova e seis ganhos. As perguntas que saíram dela estão no README. (plano 221226-continue-a-instalacao)

### O ambiente de IA: no projeto, só na máquina ou num repositório à parte

- **Uma pergunta só para o ambiente de IA.** No Personalizar e no `--reconfigurar`, "Onde fica o ambiente de IA deste projeto?" tem quatro atalhos, o Personalizado (parte por parte) e decidir depois, e cada um diz o que entra nos commits e o que a equipe vê. Quem escolhe aqui, ou com `--ambiente` e `--destino`, tem as linhas no `.git/info/exclude`, que vale só nesta máquina. O `.gitignore` não ganha linha, e as que o prumo tinha posto nele saem. Para dois devs dividirem um mesmo plano, a opção é "Tudo junto com o projeto". **Mudança de comportamento: antes, a tela perguntava em separado o que ignorar e o que versionar. `--ignorar`, `--versionar` e o Recomendado seguem como eram.** (planos 141226-2-ambiente-f1-escolha-por-grupo e 221226-continue-a-instalacao)

- **Num repositório à parte: o ambiente ganha um git próprio.** Ele mora numa pasta sua, fora do projeto, sem servidor até você escolher, e o `git status` do projeto não o mostra. Só vale na raiz de um repositório git. (plano 151226-ambiente-f2-repositorio-a-parte)

- **Trocar mostra antes, e nada se perde.** No `atualizar` de quem já fez a escolha nova, uma prévia diz o que sai do git do projeto, e o commit que isso deixa no histórico, e só o seu sim aplica. Sair do repositório à parte o deixa intacto, só desligado. O `remover` também não o apaga: tira as linhas que o kit escreveu no `info/exclude`, diz o que não foi enviado e dá o comando para apagar à mão. (planos 141226-2-ambiente-f1-escolha-por-grupo e 151226-ambiente-f2-repositorio-a-parte)

- **O comando `prumo ambiente`.** `iniciar`, `clonar`, `estado`, `salvar`, `remoto`, `enviar` e `receber`, chamados por `npx @bsdesenv/prumo ambiente <ação>`, sem mexer no git do código. O `estado` mostra o que falta salvar ou enviar, os alertas e o "Próximo passo". (planos 151226-ambiente-f2-repositorio-a-parte e 201226-instalador-sem-duvida)

- **O servidor é escolha sua.** Para ter cópia ou abrir o ambiente em outra máquina, crie um repositório privado e vazio (no GitHub, no GitLab ou em outro servidor git) e rode, na pasta do projeto, `ambiente remoto <endereço>` e depois `ambiente enviar`. O `remoto` pede a sua confirmação num terminal, e o envio a um servidor não confirmado é recusado. A tela e o assistente lembram disso como passo opcional. (planos 151226-ambiente-f2-repositorio-a-parte, 201226-instalador-sem-duvida e 221226-continue-a-instalacao)

- **O envio procura segredos antes de sair.** O `enviar` procura segredos, termos da sua lista e arquivos binários no que o servidor ainda não tem. Se achar, recusa e mostra onde, com o valor escondido: tire do arquivo, rode `ambiente salvar` e envie de novo. Os commits que ainda não saíram viram um só, sem o segredo. Só num terminal, o `--aceitar` deixa passar um alarme falso, com o motivo. (planos 151226-ambiente-f2-repositorio-a-parte e 221226-continue-a-instalacao)

- **A equipe inteira usa o mesmo ambiente.** Quem começa envia; o prumo dá a mensagem pronta para os outros, e o `ambiente estado` a repete. Cada um roda `instalar`, escolhe "Usar o ambiente da equipe" e cola o endereço (quem já tem o prumo no projeto roda `remover` antes). Arquivo seu que seja diferente, ou que só você tenha, vai para uma pasta fora do projeto depois do seu sim. Se o código é de outro `origin`, ou um arquivo do ambiente está no git do código, o prumo para antes de mexer. (planos 151226-ambiente-f2-repositorio-a-parte e 221226-continue-a-instalacao)

- **Dois devs mudam o ambiente ao mesmo tempo, e o prumo junta.** `ambiente enviar` busca, junta e envia; `ambiente receber` busca e junta. No mesmo trecho de um documento (`.md` ou `.txt`), ficam marcadas "a sua versão" e "a versão do servidor": deixe o que vale e rode `ambiente salvar`, ou volte com `ambiente receber --desistir`. Nos agentes, comandos e skills, nos scripts e nas configurações, fica a sua, a do servidor é guardada fora do projeto e a tela diz onde. Arquivo mudado e não salvo não é trocado. (plano 221226-continue-a-instalacao)

- **O assistente recebe e envia por você.** Ele recebe no começo da conversa e, ao fechar a tarefa, salva e envia. A regra fica no `CLAUDE.md` (ou no `AGENTS.md`) só de quem usa o ambiente à parte; num projeto já instalado que passar a usá-lo, diga "continue a instalação do prumo", e o assistente a escreve. Se falhar, ele avisa e segue com o código. (plano 221226-continue-a-instalacao)

### Commits e travas

- **Commit sem marca do kit, quando os planos ficam fora do projeto.** A mensagem passa a ser neutra: o commit recusa `Plano:`, `Frente:`, `Spec-OK:`, `Doc-OK:` e `T-NNN`, inclusive o do agente. A tarefa vai por `PRUMO_TAREFA=T-NNN git commit ...`, e os escapes por `SPEC_OK="<motivo>"` ou `MENSAGEM_OK=` (10 caracteres ou mais). O `MENSAGEM_OK` só vale no commit que você faz: o do agente com a marca é barrado. Se o git não usa os hooks do kit, o aviso de travas diz no Claude Code que a guarda só vale pela trava de comandos, e como religar. Com os planos no projeto, ou com a escolha antiga, nada muda. (plano 141226-2-ambiente-f1-escolha-por-grupo)

- **A tarefa de cada commit fica num mapa local.** Na mensagem neutra, os ganchos `post-commit` e `post-rewrite` guardam qual commit é de qual tarefa, também depois de rebase e `--amend`, e o medidor conta o retrabalho por ali (sem o mapa, diz "não medido" e o motivo). Faltou o `PRUMO_TAREFA` num plano em execução? O commit sai, com um aviso. (plano 141226-2-ambiente-f1-escolha-por-grupo)

- **A trava de commit acompanha a sua escolha.** O que você deixou fora do projeto ela também barra. Com os planos fora, ela barra `docs/plans/`, e o resto de `docs/` passa a ser aceito. (plano 141226-2-ambiente-f1-escolha-por-grupo)

- **A recusa do commit ensina um comando que passa.** Antes, ela mandava usar um `git restore` que a própria trava barrava em `.claude/`, `.opencode/` e `.mcp.json`. Agora ensina `git reset -q -- <arquivo>`. (plano 211226-montagem-de-plano)

- **As mensagens das travas saem com acento.** Nenhuma regra mudou por isso. (plano 221226-continue-a-instalacao)

### Plano com dois devs

- **A execução é livre dentro da frente.** O `escreve` de uma tarefa passa a ser uma previsão: quem executa muda também o arquivo de fora dele que o critério de aceite ou o teste pedir, e diz no retorno. Não toca no arquivo de outra frente, de tarefa que roda ao mesmo tempo, nem de trava. Critério, contrato e decisão não mudam, e nenhum teste se apaga, pula ou afrouxa. **Mudança de comportamento: antes, a fase parava com `STATUS: bloqueado` quando a tarefa precisava de outro arquivo, ou ao retomar com um arquivo sujo fora do `escreve`; agora ela segue.** (plano 211226-montagem-de-plano)

- **O validador barra o uso entre frentes.** Com 2 ou mais devs, reprova o plano em que um arquivo de uma frente importa o que outra escreve, e diz a linha e a saída: levar o que as duas usam para a frente 0, ou juntar as tarefas. Alguns imports ele não reconhece (Go e Rust, por exemplo; a lista está no `erros-de-montagem.md`). O aviso `escreve-sem-o-teste` sai. **Mudança de comportamento: um plano que passava calado agora pode reprovar antes de começar; o já começado não reprova.** (plano 211226-montagem-de-plano)

- **O `assumir` gera o prompt na hora.** Ele usa o plano do servidor, grava só o plano e o README, tenta de novo quando o outro dev envia no mesmo instante e não falha mais por causa da manutenção automática do git. **Mudança de comportamento: antes, o `assumir` e o `pode-sair` recusavam prompt salvo diferente do plano, e uma emenda travava as duas frentes. Saem `prompts --hash` e `--so-prompts`.** (plano 211226-montagem-de-plano)

- **Erro na divisão do plano não para mais o dono.** A sessão que conduz corrige o plano, registra e segue; o dono só decide o que muda critério, contrato, decisão ou entrega. Arquivo da outra frente é pedido à dona por comunicado. (plano 211226-montagem-de-plano)

- **O `comunicar` serve ao dev que trabalha só.** Com um dev e um único plano aberto, ele grava o comunicado sem frente registrada. **Mudança de comportamento: antes, saía 1 com "sem frente gravada".** (plano 211226-montagem-de-plano)

### Medidor e avisos

- **Aviso de esforço no máximo.** No Claude Code, depois de 50 respostas seguidas em `max`, o aviso sugere `/effort high`. (plano 141226-consumo-tres-melhorias)

- **Linha nova no medidor: Bash por tamanho.** Conta os resultados grandes de comando, por agente, e diz o teto em vigor. (plano 141226-consumo-tres-melhorias)

- **O aviso de conversa grande só cita plano quando há um aberto.** Sem plano, diz só quando dar `/clear`. (plano 221226-continue-a-instalacao)

- **Plano fora do git do projeto não passa mais calado.** O validador avisa "linha citada não conferida", e o `pode-sair` o lê do disco, com aviso. No repositório à parte, a linha citada é conferida pelo commit do código que o ambiente anotou. **Mudança de comportamento: antes, não havia aviso, e o `pode-sair` pulava o plano.** (planos 141226-2-ambiente-f1-escolha-por-grupo e 151226-ambiente-f2-repositorio-a-parte)

### O que muda para quem já instalou

- **Rode `atualizar --aplicar`.** Ele traz a skill `prumo`, sem a qual a frase curta não diz onde está o kit, e os ganchos `post-commit` e `post-rewrite`. Só com OpenCode, traz também o processo e o medidor. No OpenCode, tira a linha do marcador de modelo.
- **Onde fica o ambiente não muda sozinho.** Para escolher de novo, rode `instalar --reconfigurar`. Se na nova escolha os planos ficam fora do projeto, mesmo que já estivessem, copie também o `spec-acompanha` novo do kit, repondo o seu bloco `GATILHOS`: o antigo pede o `Spec-OK:`, que o commit passa a recusar. O `atualizar` avisa na tela. Se algo que está no git passar a ficar fora, o fim mostra o `git rm --cached` de cada pasta ou arquivo, para você rodar e fazer o commit. As linhas que o prumo tinha posto no `.gitignore` saem: confira com `git diff .gitignore` antes do commit, porque, para a equipe, esses arquivos deixam de ser ignorados.
- **Regras `Write(...)` no `deny` do `.claude/settings.json`.** O `atualizar` avisa. Apague essas linhas: as `Edit(...)` iguais já protegem.
- **Servidor MCP com o caminho nunca preenchido.** O `atualizar` avisa: apague a entrada ou ponha o caminho certo.
- **Troque as peças antigas.** O `atualizar` não sobrescreve `etapa`, `condutor`, `pleno`, `mecanico`, `feature.md` e `erros-de-montagem.md`; ele só avisa da `etapa` e do `condutor`. O Passo 4 do `ATUALIZAR.md` diz o que trocar. As duas frentes de um plano trocam juntas.
- **Plano de 2 devs em andamento.** Nada reprova de repente e ninguém regera prompt. Num conflito de rebase, quem integra junta as duas mudanças e roda a suíte; se elas se contradizem, ou o arquivo é da outra frente, registra um comunicado e segue.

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
