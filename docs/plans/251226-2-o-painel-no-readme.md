# O painel do ambiente, no README

> 25/12/2026, revisto em 28/12/2026 · kit `prumo` · desenho · status: proposto · devs: 1 ·
> O pedido do dono: que uma pessoa consiga ler, de relance, tudo o que os agentes fazem no projeto. Frentes, planos, fases, tarefas, grafo, mensagens, commits, linha do tempo e a spec, em menus, com leitura simples e a cara da página do prumo.
> Este arquivo é o desenho. Cada fase aprovada ganha o plano dela, com tarefas e provas. O exemplo está em [exemplo/README.md](251226-2-o-painel-no-readme/exemplo/README.md).
> Em 26/12/2026 o dono deu o sim para começar, num branch próprio, sem esperar o lugar que o painel tinha na fila.
> Em 28/12/2026 ele pediu o painel entregue, funcional e para todos os cenários, e disse o que ele é: a visão completa do ambiente de IA, com as configurações, e, o principal, o fluxo de desenvolvimento (estado, planos, tarefas, frentes, mensagens). E fixou a regra dos devs: quem dita quantos são é o plano, e o painel não tem limite, só entende se é um ou se são mais. No mesmo dia ele fixou que a trava safety-net, entregue na 1.11.0, não muda por causa do painel: nem o desenho, nem o fluxo (P18).

## Em uma história

A Ana conduz a frente do cálculo do frete, e o Beto, a da tela. Cada um tem agentes trabalhando na máquina dele, e hoje, para saber em que ponto o outro está, um pergunta ao outro.

Com o painel, a Ana abre a página do repositório e o README já mostra: o Beto está na tarefa "Listar as opções de frete", duas de cinco estão prontas, e há uma pergunta dele que espera por ela desde as 11h40. Ela clica, lê, volta ao editor e diz ao assistente: "responda a mensagem M-2 do Beto". No editor, o mesmo painel fica aberto ao lado do código e se redesenha a cada tarefa que termina.

Quem não quer nada disso no repositório digita um comando e lê o mesmo estado no terminal.

## Os cenários

O painel serve a quem trabalha sozinho hoje e recebe outro dev amanhã, sem ligar nem desligar nada.

| Situação | O que o painel faz |
|---|---|
| Um dev só | mostra a pessoa e as tarefas dela, sem falar em frente |
| Dois devs ou mais | uma faixa por frente, quantas o plano tiver. O que o outro já enviou aparece; o que ele está fazendo agora só se vê no computador dele, até a entrega 2 |
| O plano passa de um dev para dois, ou há um plano de cada jeito | lê cada plano por si, a cada leitura; o que já foi registrado continua, porque o registro é por plano e tarefa |
| O ambiente vai com o projeto | a hora, o autor e o commit de cada tarefa saem da história do git |
| O ambiente fica só na máquina, que é o Recomendado do instalador | saem dos commits ligados à tarefa e do registro desta máquina; levar o painel ao servidor nem é oferecido |
| O ambiente num repositório à parte | saem da história dele, e o servidor é o remoto dele, que se chama `ambiente` |
| Uma parte em cada lugar | cada tela segue o lugar do que ela mostra |
| Outra pasta de trabalho do mesmo projeto (worktree) | se os planos não vieram com ela, lê os da pasta principal, e diz isso |
| Sem servidor, ou sem rede | mostra o que há na máquina, com a hora da última busca |
| Sem git, sem o prumo, ou ainda sem plano | diz o que falta e o primeiro passo |
| Plano antigo, fora do formato de hoje | aparece como texto, com o link; nunca some |
| Claude Code, OpenCode, ou os dois | a tela Ambiente mostra o que cada um tem |

## Por que um README

A primeira ideia era uma página publicada. A conferência derrubou:

- no GitHub, página que só a equipe vê pede organização com o plano Enterprise Cloud. Nos outros planos, a página é pública, mesmo com o repositório privado;
- no GitLab, a página com controle de acesso existe em todos os planos, mas num servidor próprio é o administrador quem liga as duas coisas.

README todo repositório tem. Quem o vê é quem já enxerga o repositório, sem plano pago, sem administrador e sem publicar nada em outro lugar.

O que se perde: um README não tem filtro, não tem busca própria e não muda sozinho na tela. No servidor, é preciso recarregar. No editor, ele muda sozinho.

## Onde se lê

| Onde | Para quem | Como anda |
|---|---|---|
| Terminal: `npx @bsdesenv/prumo painel` | todos, sempre | busca no servidor, sem mexer na pasta, e mostra; sem rede, mostra o que tem e diz a hora |
| No computador: `.git/prumo/painel/README.md`, aberto na prévia do editor | quem conduz | redesenha a cada commit, troca de branch, merge, tarefa entregue e fim de resposta, sem ir à rede; a hora da última busca fica à vista |
| No servidor: o README do projeto e o branch `prumo-painel` | a equipe | a cada envio; basta recarregar |

Os três saem da mesma leitura. Sem o servidor, os outros dois continuam; sem os dois, o terminal continua. O estado nunca depende do painel: ele mora nos planos e na spec, como hoje.

## As telas

| Tela | A pergunta que ela responde |
|---|---|
| **Agora** | O que está acontecendo, e quem espera por quem? |
| **Planos** | O que já foi feito, o que está em andamento, o que vem depois? |
| **Um plano** | Em que fase está, o que falta, o que depende do quê, e que prova cada tarefa tem? |
| **Frentes** | Quem conduz o quê, com qual agente, em qual tarefa? |
| **Mensagens** | O que uma frente disse à outra, e o que está sem resposta? |
| **Linha do tempo** | O que aconteceu, e quando: tarefas, mensagens, entregas e commits? |
| **Produto** | O que o projeto faz, em que estado está e que perguntas estão em aberto? Um resumo por funcionalidade e o `spec/estado.md`, com o link para a spec, que já é legível |
| **Ambiente** | Como o ambiente de IA está montado, e está tudo em ordem? Onde ele mora, os assistentes, os modelos, os agentes, as travas e os avisos, as permissões, os servidores MCP, as skills, os extras, os ganchos do git, as instruções e o último consumo medido |

O menu é o mesmo em todos os cenários e se repete no topo de cada tela. Cada tela abre com a resposta em uma frase; o detalhe vem abaixo, e o que é longo fica recolhido.

## Decisões

- **P1. O painel só lê.** Nada nele muda plano, spec ou código. Apagar o painel inteiro não perde nada.
- **P2. Uma leitura, três saídas.** Um leitor junta planos, spec, frentes, mensagens e commits num objeto de formato fechado, e o terminal, o README e o que vier depois saem dele. O dono da conta das tarefas continua sendo o `verificar-plano.sh`: a saída `--dados` dele passa a dizer também o estado de cada tarefa, que hoje não diz.
- **P3. O README do projeto mostra o painel, e o texto dele não muda.** O bloco é fixo, entre duas marcas: o menu, o cabeçalho, os números, as frentes, o grafo e a linha do tempo, cada um uma imagem de nome fixo que mora no branch `prumo-painel`, com link para a tela dela. O desenho muda, o README não: não há conflito entre frentes nem commit a mais no código. A pessoa escolhe o bloco inteiro, só o cabeçalho ou nada. O kit só o escreve com o sim dela, e depois do primeiro envio aceito; e sabe tirá-lo.
- **P4. Um branch só do painel, com o retrato de agora.** O envio não toca na pasta, no índice nem no branch de ninguém: a árvore é montada à parte. Cada envio é um commit sem pai que troca o anterior, com `--force-with-lease=<branch>:<commit lido>`: se alguém enviou no meio, o servidor recusa, e a máquina relê tudo, redesenha e tenta de novo. O nome do branch é fixo, e o retrato leva uma marca: o kit só troca um branch que não existe ou que tem a marca, nunca o de outra pessoa. Onde o servidor não aceita a troca, vai um commit comum por cima, com menos envios e um aviso. As imagens do retrato anterior ficam mais uma vez, para quem está com a página aberta. A história do projeto está nos planos e nos commits, e não no painel.
- **P5. Cada máquina conta só os fatos dela.** Um arquivo por plano e frente no branch `prumo-painel` (com um dev só, a frente é o próprio plano, como já é no resto do kit): que tarefas terminou, em qual está, desde quando e com qual agente. O novo retrato parte do que acabou de ser lido, e os arquivos das outras frentes passam sem mudar um byte. O desenho sai da união deles com o que está no servidor, e vale o fato mais novo de cada tarefa. Assim o envio do Beto, com a pasta atrasada, não faz a tarefa da Ana voltar a pendente. Cada frente mostra a hora dela, e depois de um tempo diz "sem notícia desde as 14h".
- **P6. Só vai ao servidor o que já está nele.** Título de tarefa, mensagem, commit e plano saem do que já foi enviado. O que ainda está só na máquina entra como fato curto (o número da tarefa, a hora, o agente), nunca como texto. O painel vai ao repositório onde os planos moram, e a nenhum outro: com o ambiente num repositório à parte, é nele que o painel fica, e o do código não ganha nem o bloco. Em repositório público, a pergunta é outra e avisa. O consumo de tokens é de cada um, e só aparece no computador.
- **P7. O "agora" fica fora do plano.** Hoje nada no kit diz em que tarefa um agente está: o estado `[em-andamento]` existe, e ninguém o escreve. Gravá-lo no plano sujaria a árvore a cada tarefa. A anotação vai a `.git/prumo/fatos`, sem comando nenhum. O pedido feito ao agente abre com a linha `Tarefa: T-NNN`, que o roteiro do kit manda pôr, e o gancho que vê a entrega, no Claude Code e no OpenCode, anota o número, o agente e a hora: nada do texto do pedido, e nenhum palpite quando a linha falta. Quem trabalha na própria conversa, sem agente, não passa por esse gancho. Aí o painel olha que arquivos mudaram e, se há uma única tarefa pronta para começar que os tem na lista dela, diz qual é, com a marca "pelos arquivos". Sem nenhum dos dois sinais, ele mostra a próxima tarefa, e não inventa.
- **P8. Ele anda com o que já acontece, e diz quando não anda.** Três gatilhos: os ganchos do git (o commit, a troca de branch e o merge), a tarefa entregue a um agente e o fim da resposta do assistente, no Claude Code e no OpenCode. O fim da resposta cobre os comandos do kit, que é o assistente quem roda. Quem não ligou a trava do git, ou usa ganchos próprios, fica com os outros dois, e a tela Ambiente diz isso. Roda por fora, com limite de tempo, sem `npx` e sem ir à rede, que é só do comando: nunca atrasa nem faz falhar o que a pessoa está fazendo. O código que os gatilhos chamam é uma cópia que o `prumo painel` deixa em `.git/prumo/painel/codigo`, como o ambiente à parte já faz com a varredura dele. Quem não ligou o painel não tem a cópia, e o gatilho sai na primeira linha. A cópia sabe de que versão é: se o kit do projeto fica mais novo que ela, como num `git pull`, o painel para de se redesenhar e diz isso no topo, com o comando que o traz de volta.
- **P9. Desenho próprio, em SVG, com a tabela ao lado.** Os cartões, o grafo, a linha do tempo e o fio de prumo são imagens feitas pelo kit, iguais no GitHub, no GitLab e no editor, no claro e no escuro, sem serviço de fora. Todo dado que está num desenho também está em texto: quem usa leitor de tela, ou quer copiar, não perde nada.
- **P10. Quem lê é a equipe.** No servidor, o painel diz por quem cada coisa espera ("espera por Ana"). "Precisa de você" só no computador, onde se sabe quem está lendo.
- **P11. Texto dos outros não vira código, e segredo não sai.** Título, mensagem e nome passam por escape no Markdown e no SVG, que não tem script nem recurso de fora. A varredura de segredo que hoje protege o repositório do ambiente passa a rodar também neste envio. Ela olha o texto do desenho e pula a letra embutida, conferida à parte: a letra é texto embaralhado, e um termo curto cai nela por acaso (aconteceu em 2 dos 53 desenhos do exemplo).
- **P12. O primeiro `prumo painel` liga o painel nesta máquina.** Ele imprime no terminal, desenha o README local e passa a se redesenhar. O servidor é outra pergunta, feita uma vez e só a quem tem os planos num repositório com servidor. `painel --remover` tira tudo o que ele criou e deixa só os fatos, dizendo onde estão; com o bloco no README do projeto, tira o bloco e diz o comando que apaga o branch.
- **P13. O plano dita, o painel lê.** Não há modo de um dev nem de equipe, nem chave para isso. A cada leitura, o `devs:` de cada plano diz se há frentes e quantas. Um dev é uma faixa sem número, com o nome da pessoa; sete frentes são sete faixas. Nenhuma tela corta frente, plano nem tarefa: o que passa do tamanho de um desenho vai para a tabela, que tem tudo.
- **P14. A hora, o autor e o commit têm três fontes, nesta ordem.** A história do git dos planos, no projeto ou à parte; o commit ligado à tarefa, pela mensagem ou pelo mapa que o kit já grava em `.git/prumo/mapa`; e o registro desta máquina, quando o painel viu a tarefa mudar. O número da tarefa é único entre os planos abertos, e é por ele que o commit acha o plano; na dúvida, o commit fica sem ligação, e nada se adivinha. O que veio do registro leva a marca "anotado nesta máquina".
- **P15. Cada tela vai aonde o assunto dela mora.** O fluxo segue os planos, a tela Produto segue a spec, e a Ambiente segue a configuração do agente. No servidor só entra a tela cujo assunto mora no repositório que o painel usa. Os dados desta máquina (o que está ligado aqui, o consumo) nunca entram.
- **P16. A tela Ambiente mostra o que está ligado, nunca o valor.** Do servidor MCP saem o nome, o programa ou o endereço sem o resto, e se está ligado: nada de `env`, de cabeçalho nem de argumento. Cada trava e cada aviso do kit têm uma frase em linguagem simples num catálogo, e um teste cobra a frase de toda peça nova. A trava que não é do kit aparece com o nome do arquivo e "deste projeto". As permissões saem contadas, as da máquina também, porque uma linha delas pode trazer uma chave. Só entra a configuração deste projeto: a pasta pessoal do assistente não é lida, e a tela diz isso. O consumo se mede a pedido, com `prumo painel consumo`, porque lê todas as conversas da pessoa; a tela mostra o último medido, com o dia.
- **P17. O que não deu para ler aparece, com o motivo.** Um plano que o validador recusa, um arquivo quebrado, o servidor que não respondeu: o painel desenha o resto e diz o que faltou. Ele nunca mostra zero no lugar de "não sei".
- **P18. A trava fica como está.** O painel se encaixa ao redor da safety-net: não muda uma linha dela, não entra na lista do que ela protege e não pede exceção. Quem alterar de propósito a cópia em `.git/prumo/painel/codigo` faz o painel rodar outra coisa, e a trava não vigia essa pasta, como já não vigia a `.git/hooks`: fica escrito como limite.

## Entregas

As quatro fases do primeiro desenho viraram duas entregas. As três que ficam no computador saem juntas, a pedido do dono; a do servidor continua à parte, porque mexe no que a equipe vê.

| Entrega | O que a pessoa ganha | Onde está |
|---|---|---|
| **1. No computador** | O fluxo inteiro e o ambiente inteiro, no terminal e num README ao lado do código, que se redesenha sozinho, em todos os cenários da tabela | [281226-2](281226-2-o-painel-no-computador.md) |
| **2. No servidor** | A equipe vê o painel no README do projeto: o branch `prumo-painel` e os fatos de cada um, o bloco no README, a pergunta e a varredura | sem plano ainda; espera a prova abaixo e o sim do dono |

Condição para abrir a entrega 2: provar, num repositório privado de verdade do GitHub e num do GitLab, que o README mostra a imagem que mora em outro branch, que a troca do retrato é aceita, que um branch alheio com o mesmo nome fica como está, e que dois clones, um deles atrasado, publicam sem que nada volte atrás. A troca ainda não foi ensaiada: é a parte do desenho que falta provar.

Em 26/12/2026 não há conta num GitLab para essa prova, informa o dono. A do GitHub não depende dela. Até alguém provar no GitLab, o que o desenho diz dele fica **não conferido**, e abrir a entrega 2 sem essa prova é decisão do dono, quando ela chegar.

## O lugar na fila

Da ordem aprovada em 25/12/2026, os três primeiros já saíram: o arquivo do ambiente que some (1.9.1) e as duas metades da guarda (1.10.0 e 1.11.0). O painel começou antes da instalação mais leve, por decisão do dono em 26/12/2026.

## Riscos

| Risco | Como se evita |
|---|---|
| O painel dizer uma coisa, e o plano outra | uma leitura só; prova que compara com o `verificar-plano.sh` em todos os planos; a hora de cada frente à vista |
| Dizer que a tarefa terminou a uma hora que não foi | cada hora diz a fonte (P14); a do registro é a do último salvamento do plano, e leva a marca |
| Um segredo da configuração aparecer num desenho | a tela Ambiente só lê nomes (P16), e um teste planta chaves nos arquivos e procura cada uma em toda saída |
| Plano antigo, fora do formato de hoje | aparece como texto, com o link para o arquivo; nunca some |
| Um branch a mais incomodar alguém | só com o sim; o commit leva `[skip ci]`; se o servidor recusa o branch, o painel segue no computador e diz por quê |
| Imagem velha guardada pelo GitHub | no branch `prumo-painel`, o nome da imagem leva um resumo do conteúdo, e o endereço muda com ela. No README do projeto o nome é fixo, e o atraso é de até 5 minutos |
| Um dado que não era para sair | P6 e P11 |
| O README ficar parado sem ninguém notar | a hora da leitura fica no topo; a cópia velha e o erro do último redesenho aparecem ali, com o que fazer |

## Medido e conferido em 25/12/2026

| O quê | Resultado | De onde |
|---|---|---|
| README do GitHub mostra imagem de outro branch, também em repositório privado para quem o lê | sim, com `/../prumo-painel/img/topo.svg` | docs.github.com, "Basic writing and formatting syntax" |
| README do GitHub muito grande | o que passa de 500 KiB é cortado | docs.github.com, "About READMEs" |
| Imagem do repositório no GitHub | fica guardada até 5 minutos no mesmo endereço (`max-age=300`) | cabeçalho da resposta de raw.githubusercontent.com |
| HTML no Markdown do GitLab | aceita `<img>`, `<a>`, `<table>`, `<details>` e `<summary>`; `<picture>` não está na lista | docs.gitlab.com, "GitLab Flavored Markdown", e a lista do html-pipeline |
| SVG do repositório no GitLab | servido como `image/svg+xml`, que o navegador desenha em `<img>` | código do GitLab, `workhorse/internal/headers/content_headers.go` |
| Prévia do Markdown no VS Code | vigia o arquivo e cada imagem dele, e se redesenha quando mudam | código do VS Code, `markdown-language-features/src/preview/preview.ts` |
| Quem já faz algo assim | o Upptime mantém o README como painel de estado, por commits; o snk guarda o SVG num branch à parte e o mostra no README principal | os dois repositórios |
| O limpador de HTML do GitHub no exemplo | não tirou nada do que o painel usa | API de Markdown do GitHub |
| O exemplo no GitHub de verdade, sem login | 26 imagens, nenhuma quebrada, no claro, no escuro e no celular | captura da página do exemplo, no branch `desenv` |
| Claro e escuro | um desenho só, que segue o tema da página | Chrome; faltam Firefox e Safari |
| Celular no GitHub | sobram 324 px de largura, e os quatro números empilham: vão em dois desenhos de dois | a mesma captura; fica para a entrega 1 |
| Peso do README com as 26 imagens | 253 KB, 134 KB comprimido | protótipo do desenho |
| A letra do prumo dentro do desenho | 9 KB por imagem com só as letras usadas; 48 KB com a fonte inteira; com a fonte do sistema, a cara muda em cada computador | protótipo do desenho |
| 200 envios guardados em história | 6,1 MB no repositório, e por isso o branch guarda só o retrato de agora (P4) | protótipo do desenho |
| Ler os 75 planos deste repositório | 0,5 s do zero; 33 ms com um arquivo mudado | protótipo do leitor |
| As tarefas e os estados lidos | iguais aos do validador em 75 de 75 planos, numa cópia dele com o registro aberto; o `--dados` de hoje responde em 34, porque 41 são antigos, sem o bloco `plano` | protótipo do leitor |
| O que não dá para saber hoje | a hora em que a tarefa começou, e quem viu a mensagem: nada grava | protótipo do leitor |

## Medido em 28/12/2026, nos cenários

O leitor do protótipo rodou em projetos novos, com o kit instalado de verdade e um dev só, um projeto por lugar do ambiente. Um juiz `refutar` repetiu as medidas com a trava de commit ligada.

| O quê | Resultado | O que muda no desenho |
|---|---|---|
| Os planos com o projeto | hora, autor e commit certos | nada |
| Os planos só na máquina | a tarefa aparece concluída, sem hora, sem autor e sem commit; a linha do tempo sai vazia | P14 |
| O ambiente à parte | há hora, e nenhum commit ligado; o leitor procura o remoto `origin`, e o do ambiente se chama `ambiente` | P14 e a tabela de cenários |
| O mapa `.git/prumo/mapa` | existe nos três lugares em que a mensagem é neutra, e o leitor não o lê; a linha não diz o plano | P14: o número da tarefa acha o plano |
| Um dev só | o cartão diz "Frente 1 · Frente 1" | P13 |
| Outra pasta de trabalho (worktree) | zero planos em todos os lugares, menos com o projeto | a tabela de cenários |
| A prévia do VS Code dentro de `.git` | a lista do que ele não vigia não inclui `.git/prumo` | o painel local mora ali; o dono confere abrindo |
| Medir o consumo de 7 dias neste projeto, que tem 1,3 GB de conversas | 13 s | só a pedido, e não no redesenho (P16) |
| O `--dados` do validador | 33 ms por plano; 39 planos em 0,4 s, com oito por vez | o painel chama o validador de verdade, sem leitor próprio de reserva |
| Um projeto de verdade por linha da tabela, com o kit instalado e, na equipe, um recado sem resposta | 16 montados em menos de 5 s | a bancada de testes do plano 281226-2 |

## Conferência

- 28/12/2026, 1 juiz `refutar`, sobre os achados dos cenários: confirmou os do ambiente só na máquina, do à parte e da outra pasta de trabalho; e derrubou dois exageros, o de que com um dev não há o que mostrar em Frentes, e o de que a regra do que vai ao servidor não existia (P6). As duas correções estão na P13 e na P15.
- 25/12/2026, 1 juiz de `direção`, em duas passadas: segue com ajustes. Os 4 BLOQUEIA valem para a fase do servidor e viraram decisão: quem envia com a pasta atrasada não faz o estado voltar (P5); nada que ainda não foi enviado sai como texto (P6); quem fica sem os ganchos do git sabe disso (P8); o branch alheio com o mesmo nome (P4). Os CORRIGE também entraram: o README do projeto mostrava só o cabeçalho (P3); "precisa de você" num painel da equipe (P10); a varredura de segredo (P11); o "agora" fora do plano (P7); a primeira fase partida em duas; o que a prova do leitor de fato provou. Ficou de fora, por ser o que o dono pediu: tirar a linha do tempo, a lista de commits e as telas da spec. A ordem da fila é a que ele recomendou; ele leu a fila, onde a ordem aprovada já estava escrita.

## Deixado de lado, e por quê

- **Página publicada com acesso só da equipe.** Depende de plano pago num servidor e do administrador no outro.
- **Página pública, com senha ou pedindo um token.** Põe o estado do projeto na internet, ou pede que a pessoa cole uma chave numa página.
- **Página no computador, com busca e filtro.** O protótipo ficou bom, mas é uma segunda tela para manter. Volta se o README não bastar.
- **Desenhar com o Mermaid.** Os dois servidores o mostram, mas com a cara deles, sem o fio de prumo.
- **O painel escrito dentro do README do projeto, a cada tarefa.** Suja o histórico do código e dá conflito entre as frentes. O bloco fixo da P3 mostra o mesmo sem isso.
- **Um robô no CI que redesenha.** Nem todo servidor tem CI ligado, e gasta minutos de quem paga por eles.
- **Os quadros do GitHub e do GitLab.** Guardam o estado num segundo lugar, pedem token, e quem trocasse de servidor começaria de novo.
