# O painel do ambiente, no README

> 25/12/2026 · kit `prumo` · desenho · status: proposto · devs: 1 ·
> O pedido do dono: que uma pessoa consiga ler, de relance, tudo o que os agentes fazem no projeto. Frentes, planos, fases, tarefas, grafo, mensagens, commits, linha do tempo e a spec, em menus, com leitura simples e a cara da página do prumo.
> Este arquivo é o desenho. Cada fase aprovada ganha o plano dela, com tarefas e provas. O exemplo está em [exemplo/README.md](251226-2-o-painel-no-readme/exemplo/README.md).

## Em uma história

A Ana conduz a frente do cálculo do frete, e o Beto, a da tela. Cada um tem agentes trabalhando na máquina dele, e hoje, para saber em que ponto o outro está, um pergunta ao outro.

Com o painel, a Ana abre a página do repositório e o README já mostra: o Beto está na tarefa "Listar as opções de frete", duas de cinco estão prontas, e há uma pergunta dele que espera por ela desde as 11h40. Ela clica, lê, volta ao editor e diz ao assistente: "responda a mensagem M-2 do Beto". No editor, o mesmo painel fica aberto ao lado do código e se redesenha a cada tarefa que termina.

Quem não quer nada disso no repositório digita um comando e lê o mesmo estado no terminal.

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
| No computador: o painel aberto na prévia do editor | quem conduz | redesenha a cada tarefa, mensagem e troca de branch |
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
| **Produto** | O que o projeto faz e que perguntas estão em aberto? Um resumo por funcionalidade, com o link para a spec, que já é legível |
| **Ambiente** | Que agentes, travas e ganchos estão ligados, e está tudo em ordem? |

O menu se repete no topo de cada tela. Cada tela abre com a resposta em uma frase; o detalhe vem abaixo, e o que é longo fica recolhido.

## Decisões

- **P1. O painel só lê.** Nada nele muda plano, spec ou código. Apagar o painel inteiro não perde nada.
- **P2. Uma leitura, três saídas.** Um leitor junta planos, spec, frentes, mensagens e commits num objeto de formato fechado, e o terminal, o README e o que vier depois saem dele. O dono da conta das tarefas continua sendo o `verificar-plano.sh`: a saída `--dados` dele passa a dizer também o estado de cada tarefa, que hoje não diz.
- **P3. O README do projeto mostra o painel, e o texto dele não muda.** O bloco é fixo, entre duas marcas: o menu, o cabeçalho, os números, as frentes, o grafo e a linha do tempo, cada um uma imagem de nome fixo que mora no branch `prumo-painel`, com link para a tela dela. O desenho muda, o README não: não há conflito entre frentes nem commit a mais no código. A pessoa escolhe o bloco inteiro, só o cabeçalho ou nada. O kit só o escreve com o sim dela, e depois do primeiro envio aceito; e sabe tirá-lo.
- **P4. Um branch só do painel, com o retrato de agora.** O envio não toca na pasta, no índice nem no branch de ninguém: a árvore é montada à parte. Cada envio é um commit sem pai que troca o anterior, com `--force-with-lease=<branch>:<commit lido>`: se alguém enviou no meio, o servidor recusa, e a máquina relê tudo, redesenha e tenta de novo. O nome do branch é fixo, e o retrato leva uma marca: o kit só troca um branch que não existe ou que tem a marca, nunca o de outra pessoa. Onde o servidor não aceita a troca, vai um commit comum por cima, com menos envios e um aviso. As imagens do retrato anterior ficam mais uma vez, para quem está com a página aberta. A história do projeto está nos planos e nos commits, e não no painel.
- **P5. Cada máquina conta só os fatos da frente dela.** Um arquivo por frente no branch `prumo-painel`: que tarefas terminou, em qual está, desde quando e com qual agente. O novo retrato parte do que acabou de ser lido, e os arquivos das outras frentes passam sem mudar um byte. O desenho sai da união deles com o que está no servidor, e vale o fato mais novo de cada tarefa. Assim o envio do Beto, com a pasta atrasada, não faz a tarefa da Ana voltar a pendente. Cada frente mostra a hora dela, e depois de um tempo diz "sem notícia desde as 14h".
- **P6. Só vai ao servidor o que já está nele.** Título de tarefa, mensagem, commit e plano saem do que já foi enviado. O que ainda está só na máquina entra como fato curto (o número da tarefa, a hora, o agente), nunca como texto. O painel vai ao repositório onde os planos moram, e a nenhum outro: com o ambiente num repositório à parte, é nele que o painel fica, e o do código não ganha nem o bloco. Em repositório público, a pergunta é outra e avisa. O consumo de tokens é de cada um, e só aparece no computador.
- **P7. O "agora" fica fora do plano.** Hoje nada no kit diz em que tarefa um agente está: o estado `[em-andamento]` existe, e ninguém o escreve. Gravá-lo no plano sujaria a árvore a cada tarefa. A anotação vai a `.git/prumo/`, e de preferência sem comando nenhum: o gancho que já vê a tarefa ser entregue ao agente anota qual é.
- **P8. Ele anda com o que já acontece, e diz quando não anda.** Três gatilhos, e cada um basta: os ganchos do git (o commit, a troca de branch e o merge), os comandos do kit que já rodam (assumir, comunicar, enviar) e o fim da resposta do assistente, no Claude Code e no OpenCode. Quem não ligou a trava do git, ou usa ganchos próprios, fica com os outros dois, e a instalação diz isso. Roda por fora, com limite de tempo e sem `npx`: nunca atrasa nem faz falhar o comando da pessoa.
- **P9. Desenho próprio, em SVG, com a tabela ao lado.** Os cartões, o grafo, a linha do tempo e o fio de prumo são imagens feitas pelo kit, iguais no GitHub, no GitLab e no editor, no claro e no escuro, sem serviço de fora. Todo dado que está num desenho também está em texto: quem usa leitor de tela, ou quer copiar, não perde nada.
- **P10. Quem lê é a equipe.** No servidor, o painel diz por quem cada coisa espera ("espera por Ana"). "Precisa de você" só no computador, onde se sabe quem está lendo.
- **P11. Texto dos outros não vira código, e segredo não sai.** Título, mensagem e nome passam por escape no Markdown e no SVG, que não tem script nem recurso de fora. A varredura de segredo que hoje protege o repositório do ambiente passa a rodar também neste envio. Ela olha o texto do desenho e pula a letra embutida, conferida à parte: a letra é texto embaralhado, e um termo curto cai nela por acaso (aconteceu em 2 dos 53 desenhos do exemplo).
- **P12. A instalação pergunta uma vez.** Sem resposta, o painel fica só no computador e no terminal. `painel --remover` tira o bloco e os arquivos, e diz o comando que apaga o branch.

## Fases

Cada fase entrega algo que já serve sozinho, e a seguinte só começa com o sim do dono.

| Fase | O que a pessoa ganha | O que entra |
|---|---|---|
| **1. No terminal** | "Quem está em quê", num comando | o leitor, e a prova dele contra o `verificar-plano.sh`; a anotação do "agora"; a saída no terminal. Fecha dois itens da fila: o estado de todas as frentes e o aviso "estou nesta tarefa" |
| **2. No README, no computador** | O painel ao lado do código, redesenhado a cada tarefa | o desenho das telas Agora, Planos, Um plano, Frentes, Mensagens e Linha do tempo; os gatilhos |
| **3. No servidor** | A equipe vê o painel no README do projeto | o branch `prumo-painel` e os fatos de cada frente; o bloco no README; a pergunta na instalação; o ambiente à parte; a varredura |
| **4. A spec e o ambiente** | O que o projeto faz e o que está ligado, na mesma leitura | as telas Produto e Ambiente |

Condição para abrir a fase 3: provar, num repositório privado de verdade do GitHub e num do GitLab, que o README mostra a imagem que mora em outro branch, que a troca do retrato é aceita, que um branch alheio com o mesmo nome fica como está, e que dois clones, um deles atrasado, publicam sem que nada volte atrás. A troca ainda não foi ensaiada: é a parte do desenho que falta provar.

## O lugar na fila

A ordem aprovada em 25/12/2026 se mantém, com o painel no fim e partido em entregas:

1. **O arquivo do ambiente que some.** Hoje se perde trabalho. Também cria os ganchos de troca de branch e de merge que o painel usa.
2. **A guarda, primeira metade (F2).** Hoje o agente consegue gravar por cima da própria trava.
3. **A guarda, segunda metade (F3).** Logo depois, antes de as duas travas se afastarem uma da outra; é também a que deixa cada comando mais rápido.
4. **A instalação mais leve.** Mais de 23 minutos sem terminar trava quem chega, e o painel acrescentaria uma pergunta e um texto a ela.
5. **O painel**, da fase 1 à 4.

A segunda melhor: a fase 1 do painel, que é pequena, logo depois do item 1. Mostra valor antes, e perde porque deixa a trava gravável por mais uma versão.

## Riscos

| Risco | Como se evita |
|---|---|
| O painel dizer uma coisa, e o plano outra | uma leitura só; prova que compara com o `verificar-plano.sh` em todos os planos; a hora de cada frente à vista |
| Plano antigo, fora do formato de hoje | aparece como texto, com o link para o arquivo; nunca some |
| Um branch a mais incomodar alguém | só com o sim; o commit leva `[skip ci]`; se o servidor recusa o branch, o painel segue no computador e diz por quê |
| Imagem velha guardada pelo GitHub | no branch `prumo-painel`, o nome da imagem leva um resumo do conteúdo, e o endereço muda com ela. No README do projeto o nome é fixo, e o atraso é de até 5 minutos |
| Um dado que não era para sair | P6 e P11 |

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
| Celular no GitHub | sobram 324 px de largura, e os quatro números empilham: vão em dois desenhos de dois | a mesma captura; fica para a fase 2 |
| Peso do README com as 26 imagens | 253 KB, 134 KB comprimido | protótipo do desenho |
| A letra do prumo dentro do desenho | 9 KB por imagem com só as letras usadas; 48 KB com a fonte inteira; com a fonte do sistema, a cara muda em cada computador | protótipo do desenho |
| 200 envios guardados em história | 6,1 MB no repositório, e por isso o branch guarda só o retrato de agora (P4) | protótipo do desenho |
| Ler os 75 planos deste repositório | 0,5 s do zero; 33 ms com um arquivo mudado | protótipo do leitor |
| As tarefas e os estados lidos | iguais aos do validador em 75 de 75 planos, numa cópia dele com o registro aberto; o `--dados` de hoje responde em 34, porque 41 são antigos, sem o bloco `plano` | protótipo do leitor |
| O que não dá para saber hoje | a hora em que a tarefa começou, e quem viu a mensagem: nada grava | protótipo do leitor |

## Conferência

- 25/12/2026, 1 juiz de `direção`, em duas passadas: segue com ajustes. Os 4 BLOQUEIA valem para a fase do servidor e viraram decisão: quem envia com a pasta atrasada não faz o estado voltar (P5); nada que ainda não foi enviado sai como texto (P6); quem fica sem os ganchos do git sabe disso (P8); o branch alheio com o mesmo nome (P4). Os CORRIGE também entraram: o README do projeto mostrava só o cabeçalho (P3); "precisa de você" num painel da equipe (P10); a varredura de segredo (P11); o "agora" fora do plano (P7); a primeira fase partida em duas; o que a prova do leitor de fato provou. Ficou de fora, por ser o que o dono pediu: tirar a linha do tempo, a lista de commits e as telas da spec. A ordem da fila é a que ele recomendou; ele leu a fila, onde a ordem aprovada já estava escrita.

## Deixado de lado, e por quê

- **Página publicada com acesso só da equipe.** Depende de plano pago num servidor e do administrador no outro.
- **Página pública, com senha ou pedindo um token.** Põe o estado do projeto na internet, ou pede que a pessoa cole uma chave numa página.
- **Página no computador, com busca e filtro.** O protótipo ficou bom, mas é uma segunda tela para manter. Volta se o README não bastar.
- **Desenhar com o Mermaid.** Os dois servidores o mostram, mas com a cara deles, sem o fio de prumo.
- **O painel escrito dentro do README do projeto, a cada tarefa.** Suja o histórico do código e dá conflito entre as frentes. O bloco fixo da P3 mostra o mesmo sem isso.
- **Um robô no CI que redesenha.** Nem todo servidor tem CI ligado, e gasta minutos de quem paga por eles.
- **Os quadros do GitHub e do GitLab.** Guardam o estado num segundo lugar, pedem token, e quem trocasse de servidor começaria de novo.
