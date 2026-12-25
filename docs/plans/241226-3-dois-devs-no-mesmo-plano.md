# Duas pessoas dividem o mesmo plano, com o ambiente à parte

> 24/12/2026 · kit `prumo` · arquivo vivo · status: concluído em 25/12/2026 (aprovado em 25/12/2026) · devs: 1 ·
> Lema: os mesmos comandos, onde quer que o plano more; o que é dos dois se lê e se escreve no servidor, na hora.
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado.
> O conteúdo das seis tarefas está pronto e provado no ramo local `ensaio/241226-3c`, um commit por tarefa, sobre o desenv `9c6d65b`. Cada tarefa traz o seu commit, na ordem.

pode sair: sim — é a 1.9.0, e nada nela depende das versões seguintes. Sai depois da 1.8.1.

## Contexto

Desde a 1.7.0, a Ana e o Beto guardam o ambiente num repositório à parte, e o código segue no dele. Cada um no seu plano, funciona. No mesmo plano, não.

O que o ensaio mostrou, em 24/12/2026, com dois servidores locais e um computador de mentira por pessoa:

| O que os dois fazem | Na 1.8.1 |
|---|---|
| A Ana envia o plano, e o Beto o recebe | funciona |
| Os dois marcam tarefa e escrevem na execução, cada um na sua parte | junta sozinho, sem marca de conflito e sem rastro no repositório do código |
| Os dois terminam tarefas no mesmo período | **o segundo envio para, com saída 3.** O `docs/plans/mapa-tarefas.tsv`, que só o kit escreve, ganhou linha dos dois lados. Está na versão publicada desde a 1.7.0, e acontece também com cada um no seu plano |
| Cada um pega a sua parte (`frentes.sh prompts` e `assumir`) | **recusa:** procura o plano no repositório do código |
| O assistente segue o texto de partida da parte dele | **para no commit:** o texto pede o `T-NNN` na mensagem, e o `commit-msg` o recusa quando os planos não vão com o projeto |
| A Ana escreve um recado às 10h e o envia às 10h30; o Beto olha às 10h15 e às 10h35 | **o recado nunca aparece.** Vale também com tudo junto do projeto |
| O projeto mora numa pasta com espaço no nome | **o recado não é gravado nem lido.** Vale também com tudo junto do projeto |

As recusas têm uma causa só: as peças que dividem o plano nasceram quando ele só podia morar no repositório do código.

## Alternativas medidas e deixadas

- **O `assumir` falar direto com o servidor do ambiente.** Foi a primeira versão deste plano, com protótipo, e dois juízes a reprovaram com prova. A busca dele apagava o sinal de que o histórico do servidor foi refeito, e um arquivo tirado de lá de propósito voltava no envio seguinte. E um script que chegava do servidor rodava antes de ser conferido.
- **O `assumir` escrever na pasta da pessoa e desfazer se o envio não saísse.** Foi a segunda versão, com protótipo e mais de 200 casos verdes. Um juiz provou que um Ctrl+C na hora errada, ou uma edição da pessoa no meio, apagava o plano dela. Preparar fora e só trazer depois do aceite não tem o que desfazer.
- **Marcar `[concluida]` na hora, só no computador da pessoa, e enviar o plano depois do código.** Parecia melhor para retomar uma etapa cortada no meio. Um juiz rodou: com a marca por salvar, e o outro já tendo enviado algo no mesmo plano, o `comunicados` e o `assumir` recusam, e a saída que eles ensinam publica a marca antes do código.
- **Ler da pasta os recados, o dono de cada parte e o `pode sair`, depois de receber.** Foi assim até a quarta versão. Com mudança por salvar no plano, o `receber` recusa e nada chega. Um juiz provou: o comando dizia "sem comunicados novos" com um recado à espera, e quem perdeu a parte seguia dono dela no próprio computador.
- **Montar o envio em cima do que a pessoa já salvou aqui.** Também foi até a quarta versão. O recado esperava o fim da etapa sempre que ela tivesse algo a enviar, e o envio podia desfazer o que entrou no meio.
- **Gravar o dono com o `salvar` e o `enviar` comuns.** `dev_1` e `dev_2` são linhas vizinhas: dois nomes gravados no mesmo período dão marca de conflito (`git merge-file`, provado).
- **Um arquivo por tarefa, com o status nele,** como o Backlog.md e o BMAD. Aqui cada pessoa já escreve em linhas separadas do plano, o ensaio juntou tudo sem conflito, e o formato novo pediria migrar todo plano existente.
- **Reservar a tarefa num banco local,** como o Beads. Entre dois computadores, os dois ganham a mesma tarefa e só descobrem depois ([gastownhall/beads 8282](https://github.com/gastownhall/beads/issues/8282)).
- **Sincronizar escondido.** O OpenSpec, com a especificação num repositório próprio, evita de propósito. Aqui o comando também é explícito, e quem o roda é o assistente.
- **O recado por hora, com folga.** Repete recado já visto e ainda perde o que demorou mais que a folga.
- **O desenho inteiro de 14/12/2026** ([101226](101226-ambiente-fora-do-repositorio.md)). Metade serve a quem acompanha pedidos de revisão, e nada disso impede os dois de dividir um plano.

## Fora de escopo

- **Acompanhar o pedido de revisão (PR ou MR):** os estados `enviada`, `em revisão` e `recusada`, a prova de squash e o adaptador de `gh` e `glab`. Voltam quando uma equipe pedir. O texto de partida continua dizendo quando abrir o pedido.
- **Enviar e receber sozinhos junto do `push` e do `pull` do código.** Segue na fila, em plano próprio.
- **O painel com todas as frentes e o aviso "estou nesta tarefa".** Seguem o mesmo princípio da D15 e ficam propostos para a versão seguinte.
- **O plano só neste computador,** sem servidor do ambiente. Não há onde decidir quem pegou a parte: a recusa diz como ligar um.
- **O `receber` de um servidor que a pessoa não confirmou.** Continua como hoje: só o envio pede a confirmação.
- **Trava nova.** Nenhuma regra de trava entra nem sai.
- **O lançamento da 1.9.0.** Tem roteiro próprio.

## Decisões

- **D1. Só o comando `ambiente` fala com o servidor do ambiente, e só ele traz para a pasta o que vem de lá.** As peças que dividem o plano pedem a ele. Assim valem, sem cópia, a varredura de segredo, o servidor confirmado, a conferência do que chega e a recusa do histórico refeito.
- **D2. Onde o plano mora é respondido num lugar só,** a função `plano_a_parte` do `comum.sh`, que lê a lista de caminhos do próprio ambiente. Em todo outro caso, o caminho é o de hoje.
- **D3. O comando ganha `ambiente enviar --so <caminho>... --de <pasta> --base <commit> --mensagem <arquivo>`.** Leva só esses caminhos, com o conteúdo que está em `<pasta>`, num commit montado em cima do que o servidor tem. O `--base` diz de que commit do servidor a cópia foi tirada: se ele andou depois, sai 3, e quem chamou refaz a cópia. Sem isso, o envio desfaria, calado, o que entrou no meio. O que a pessoa salvou e não enviou, ou tem por salvar, não vai junto. Se não enviou, nada muda aqui. Aceito, sai 0, e o trabalho do `receber` traz o commit para a pasta; se a pasta não pode receber naquela hora, uma frase diz o que falta. É das peças do kit, e não da pessoa.
- **D4. Quem pegou a parte se decide no servidor em que o plano mora.** À parte: receber, preparar tudo numa cópia temporária, como já é com o plano junto, e enviar com `--so`; se o servidor andou, recomeça, até três vezes. Fora o que o `receber` traz, a pasta da pessoa só muda depois do aceite: sem envio, não há o que desfazer. O plano com mudança por salvar é recusado, como a árvore suja é hoje. Com mudança salva e não enviada, também: a parte nasceria de um plano sem ela, e a mensagem manda enviar antes. O branch da parte continua nascendo de `origin/<integracao>`, no repositório do código.
- **D5. As peças chamam a versão do prumo que o projeto usa, e nunca menos que a 1.9.0.** A do projeto é a do `spec/_fontes/kit.json`. A atualização com cópia pendente traz as peças novas e deixa o `kit.json` na versão anterior, que não conhece o `--so`.
- **D6. Primeiro o código, depois o plano.** À parte são dois envios, e o outro pode ver `[concluida]` antes do código. O texto de partida dá a ordem, e o `assumir` avisa quando a fundação está concluída e o código dela não está em `origin/<integracao>`. É aviso, e não trava: há tarefa que não muda código, e o mapa de tarefas só existe com os ganchos ligados. À parte, com duas pessoas ou mais, a marca `[concluida]` vem depois do envio do código e do último recado, porque com todas marcadas o `comunicar` recusa; com o plano junto, ou com uma pessoa, segue como hoje. A etapa que parou antes disso se retoma pelo mapa local, que o gancho do prumo grava a cada commit: tarefa com commit no branch está feita, mesmo sem a marca.
- **D7. O texto de partida segue o lugar do plano.** Com o plano junto do projeto, sai igual ao da 1.8.1, byte a byte, para nenhum plano em andamento ficar com texto velho. À parte, o commit vai com `PRUMO_TAREFA=T-NNN` e sem marca do kit na mensagem, a marca `[concluida]` vai no ambiente, e o branch de um pedido de revisão leva nome do projeto, e não o do plano.
- **D8. O recado é visto pela linha dele, e não pela hora.** O registro da parte troca a chave `lido:` por `vistos:`. A resposta a um recado e o fechamento dele aparecem uma vez a quem já o viu, e quem escreveu já viu. Quem atualizar no meio de um plano vê de novo, uma vez, os que ainda estão abertos.
- **D9. À parte, o recado vai na hora, e sozinho.** O `comunicar` escreve numa cópia do plano que o servidor tem e envia só ela. Nada do que a pessoa tem por salvar ou por enviar vai junto: um recado não publica a marca `[concluida]` antes do código, nem o rascunho de outra coisa. Quando o recado não vai, ele fica gravado aqui, e a mensagem diz o motivo e como levar: o servidor não respondeu, o plano ainda não está lá, o envio foi recusado, ou a seção `## Comunicados` daqui já tem recado ou anotação que o servidor não tem. No último caso, tudo entraria no mesmo lugar do plano, com marca de conflito; assim vai junto. Sem servidor ligado, o recado é só desta pasta, sem aviso. O `comunicados` mostra o que o servidor tem, mesmo com mudança por salvar aqui; sem resposta do servidor, diz que não conferiu, em vez de "sem comunicados novos".
- **D10. No mapa de tarefas, a junção fica com as linhas dos dois** (`merge=union`, só nesse arquivo). Linha repetida não muda nada: quem lê usa conjunto.
- **D11. Com duas pessoas, a nota menor vai à parte de cada uma no plano,** e não ao fim do `spec/estado.md`, que é um arquivo só para as duas e daria conflito a cada etapa. Ao fechar o plano, a que ficou por fazer vai ao `spec/estado.md`.
- **D12. A recusa por integração `main` ou `master` vale só para o plano que mora no repositório do código.** O servidor do ambiente não é a `main` do projeto.
- **D13. Duas partes abertas da mesma pessoa, à parte, pedem duas cópias do projeto.** O worktree do git não traz o ambiente. A mensagem diz as duas saídas: terminar a parte aberta, ou clonar de novo e usar o ambiente da equipe.
- **D14. À parte, a troca de branch não apaga arquivo do ambiente.** O git do código ignora o ambiente inteiro, e o `git checkout` sobrescreve arquivo ignorado sem perguntar. Se o git do código ainda guarda cópia de um arquivo do ambiente que a troca apagaria, trocaria ou traria de volta, o `assumir` recusa antes de gravar qualquer coisa e diz de que lado tirar a cópia: no branch da pasta, no da frente ou em `origin`. Rodar de novo termina.
- **D15. O que é dos dois se lê e se escreve no servidor, na hora.** É a cobrança do dono, em 25/12/2026: se cada um olha só a própria pasta, os dois estão desatualizados. Vale para quem está em cada parte, para os recados e para o `pode sair`. As peças leem a cópia do servidor que o comando acabou de baixar, e não o arquivo da pasta. Com o servidor respondendo, quem perdeu a parte descobre no `frentes.sh faixa`, que o texto de partida manda rodar antes de cada `git push`: ele usa `ambiente receber --so-busca`, que pergunta ao servidor sem mexer na pasta. Se o plano de lá falta ou está quebrado, ela recusa: calar seria dizer que conferiu. O `pode-sair` recebe antes de julgar. Se não conseguiu, ou se há plano mudado aqui que o servidor não tem, recusa. A marca de tarefa pronta vai com o código, no fim da etapa (D6). A trava de arquivo, que roda a cada edição, não vai à rede.

## Histórias

### US-3100 — O envio não para

Como quem divide o ambiente com outra pessoa, quero terminar as minhas tarefas sem que o envio pare por um arquivo do kit.

#### AC-3100 — Os dois terminam tarefas no mesmo período

- **Dado** a Ana e o Beto com o ambiente à parte, cada um com uma tarefa commitada e o código enviado
- **Quando** os dois salvam e enviam o ambiente
- **Então** os dois envios saem 0
- **E** o mapa de tarefas fica igual nos dois lados, com as linhas dos dois

Verificação:
1. `[ "$(python3 tests/ambiente-dois-devs.test.py | grep -cxF -e 'ok     os dois terminam tarefa no mesmo período: os dois envios saem 0')" -eq 1 ]`
2. `[ "$(python3 tests/ambiente-dois-devs.test.py | grep -cxF -e 'ok     o mapa fica com as linhas dos dois, sem marca de conflito')" -eq 1 ]`

#### AC-3101 — A nota menor de cada um fica na parte dele

- **Dado** um plano com duas pessoas
- **Quando** uma etapa deixa uma nota menor
- **Então** a skill e a etapa mandam escrevê-la na `### Frente <n>` da `## Execução`

Verificação:
1. `[ "$(python3 tests/doc-ambiente.test.py | grep -cE '^ok .* vai à frente, com dois devs$')" -eq 7 ]`

### US-3101 — Cada um pega a sua parte

Como quem entra num plano dividido, quero dizer "sou a parte 2" e começar, more o plano onde morar.

#### AC-3102 — Assumir com o plano no ambiente à parte

- **Dado** um plano aprovado, com duas partes, no servidor do ambiente
- **Quando** a Ana assume a parte 1 e o Beto a parte 2, sem rodar mais nada
- **Então** os dois saem 0, cada um no branch da sua parte e com o texto de partida na tela
- **E** o servidor do ambiente diz quem está em cada uma, e o do código não ganha commit

Verificação:
1. `[ "$(python3 tests/frentes-aparte.test.py | grep -cxF -e 'ok     Ana assume a frente 1 (saída 0)' -e 'ok     Beto assume a frente 2 sem receber à mão, e a saída é o prompt dele')" -eq 2 ]`
2. `[ "$(python3 tests/frentes-aparte.test.py | grep -cxF -e 'ok     Beto vê os dois donos no plano' -e 'ok     o servidor do código não ganhou commit')" -eq 2 ]`

#### AC-3103 — A mesma parte tem um dono só

- **Dado** os dois assumindo no mesmo instante, a mesma parte ou partes diferentes
- **Quando** os dois envios chegam ao servidor
- **Então** na mesma parte, um fica com ela e o outro recebe o nome de quem ficou; em partes diferentes, os dois ficam
- **E** não sobra marca de conflito, mudança de quem perdeu nem cópia temporária

Verificação:
1. `[ "$(python3 tests/frentes-aparte.test.py | grep -cE '^ok     (mesma|outras)[123]: (um 0 e um 1 com|os dois saem 0|o dono no servidor é quem saiu 0)')" -eq 12 ]`
2. `[ "$(python3 tests/frentes-aparte.test.py | grep -cE '^ok     (mesma|outras)[123]: (sem marca de conflito|quem perdeu fica sem mudança|(Ana|Beto) sem sobra na pasta)')" -eq 21 ]`

#### AC-3104 — Quando não dá, a mensagem diz o comando

- **Dado** o servidor fora do ar, não confirmado, ou nenhum servidor ligado
- **Quando** a pessoa assume
- **Então** a mensagem diz o que resolve
- **E** a pasta fica como estava

Verificação:
1. `[ "$(python3 tests/frentes-aparte-ataques.test.py servidor_fora servidor_nao_confirmado | grep -cE '^ok     (e outro host|e sem confirmação|e sem servidor|g|g2): recusa')" -eq 5 ]`
2. `[ "$(python3 tests/frentes-aparte-ataques.test.py servidor_fora servidor_nao_confirmado | grep -cE '^ok     (e outro host|e sem confirmação|e sem servidor|g|g2): a pasta fica como estava$')" -eq 5 ]`

#### AC-3105 — Tarefa concluída sem o código no servidor é avisada

- **Dado** o plano à parte e a fundação marcada `[concluida]`, com o código dela fora de `origin/<integracao>`
- **Quando** alguém assume uma parte
- **Então** o `assumir` sai 0 e avisa, com o nome da tarefa

Verificação:
1. `[ "$(python3 tests/frentes-aparte.test.py | grep -cxF -e 'ok     fundação concluída sem commit no mapa: assume e avisa' -e 'ok     com o commit da fundação em origin, sem aviso')" -eq 2 ]`

#### AC-3112 — A mesma pessoa com duas partes

- **Dado** a Ana com a parte 1 aberta, e o plano à parte
- **Quando** ela pede a parte 2
- **Então** na mesma pasta, a recusa diz as duas saídas, sem sugerir worktree
- **E** numa segunda cópia do projeto, ela assume a 2

Verificação:
1. `[ "$(python3 tests/frentes-aparte-ataques.test.py segunda_frente | grep -cxF -e 'ok     s: recusa (saída 1) sem falar em worktree')" -eq 1 ]`
2. `[ "$(python3 tests/frentes-aparte-ataques.test.py segunda_frente | grep -cxF -e 'ok     s: numa segunda cópia do projeto, assume (saída 0)')" -eq 1 ]`

#### AC-3113 — Atualização pela metade

- **Dado** um projeto com cópia pendente na atualização, em que o `kit.json` ficou na versão anterior
- **Quando** uma peça chama o comando `ambiente`
- **Então** ela pede a 1.9.0, e não a versão anterior

Verificação:
1. `[ "$(python3 tests/frentes-aparte-ataques.test.py autor_e_versao | grep -cxF -e 'ok     r: o kit.json diz v1.8.1' -e 'ok     r: assume (saída 0), pedindo a 1.9.0')" -eq 2 ]`

#### AC-3118 — A mudança do plano que não foi enviada não fica de fora

- **Dado** a Ana com uma mudança no plano, salva e não enviada
- **Quando** ela assume uma parte
- **Então** o comando recusa e manda enviar antes
- **E** depois do envio ela assume, e o texto de partida tem a mudança

Verificação:
1. `[ "$(python3 tests/frentes-aparte-ataques.test.py emenda_nao_enviada | grep -cE '^ok     p2 assumir com emenda salva e não enviada: (recusa .saída 1. com .ambiente enviar antes de assumir.|a pasta fica como estava)$')" -eq 2 ]`
2. `[ "$(python3 tests/frentes-aparte-ataques.test.py emenda_nao_enviada | grep -cxF -e 'ok     p2: depois de enviar, assume, e o texto de partida tem a emenda (saída 0)')" -eq 1 ]`

### US-3102 — Nada do servidor age aqui sem conferência

Como quem guarda o ambiente num servidor, quero que dividir um plano não abra caminho para o que o comando `ambiente` já barra.

#### AC-3106 — O que foi tirado do servidor não volta

- **Dado** um arquivo tirado do servidor, com o histórico refeito por fora ou com o servidor recriado vazio
- **Quando** alguém assume uma parte, salva e envia
- **Então** o assumir e o enviar recusam, e o arquivo não volta

Verificação:
1. `[ "$(python3 tests/frentes-aparte-ataques.test.py historico_refeito servidor_vazio | grep -cE '^ok     (a (Ana|Beto): (recusa|salvar e enviar depois não levam)|o: )')" -eq 6 ]`

#### AC-3107 — Script, link e segredo param na conferência

- **Dado** um script ou um link trocado no servidor, ou um segredo escrito no plano daqui
- **Quando** alguém assume uma parte
- **Então** nada do servidor roda nem escreve fora do projeto antes de o `receber` aceitar
- **E** o segredo não sai, e nenhum commit fica para trás

Verificação:
1. `[ "$(python3 tests/frentes-aparte-ataques.test.py link_para_fora script_alterado | grep -cE '^ok     (b: nada fora muda|c: o script do servidor não rodou)$')" -eq 5 ]`
2. `[ "$(python3 tests/frentes-aparte-ataques.test.py segredo_no_plano | grep -cxF -e 'ok     d: nenhum commit ficou e o plano segue com o que o Beto escreveu, sem dev_2')" -eq 1 ]`

### US-3106 — O meu trabalho não se perde nem sai sem eu mandar

Como quem edita o plano enquanto o assistente trabalha, quero que nenhum comando apague o que escrevi nem envie o que deixei pela metade.

#### AC-3114 — A pasta só muda depois do aceite

- **Dado** a Ana com o plano aberto no editor
- **Quando** o assistente assume uma parte, e o servidor falha ou alguém interrompe
- **Então** fora o que o `receber` traz, até o servidor aceitar nenhum arquivo da pasta mudou
- **E** o que ela escreveu no meio continua lá
- **E** o que foi salvo ou chegou no meio não é desfeito

Verificação:
1. `[ "$(python3 tests/frentes-aparte-ataques.test.py antes_do_envio sinal_no_envio | grep -cxF -e 'ok     m: nada tinha mudado na pasta' -e 'ok     i: interrompido (saída 1), a pasta e o servidor ficam como estavam')" -eq 2 ]`
2. `[ "$(python3 tests/frentes-aparte-ataques.test.py depois_do_aceite pessoa_no_meio | grep -cxF -e 'ok     l: não envia (saída 1), e a pasta fica como ela deixou, sem dev_2' -e 'ok     l: assume (saída 0), o dono está no servidor e a edição dela fica' -e 'ok     q: interrompido (saída 1), rodar de novo termina (saída 0)')" -eq 3 ]`
3. `[ "$(python3 tests/frentes-aparte-ataques.test.py o_outro_no_meio rascunho_na_copia recado_no_meio | grep -cxF -e 'ok     u: o que ela salvou no meio não vai junto, e fica na pasta com o dono (saída 0)' -e 'ok     u: o trabalho da Ana fica no servidor e na pasta' -e 'ok     v: o recado vai, e o que ela salvou no meio nem vai junto nem é desfeito' -e 'ok     x: o recado vai sem o rascunho, que fica na pasta')" -eq 4 ]`

#### AC-3115 — O recado vai na hora, e sozinho

- **Dado** a Ana com uma tarefa marcada `[concluida]` antes do envio do código, e um rascunho na spec
- **Quando** ela escreve um recado
- **Então** o recado chega ao servidor na hora
- **E** nem a marca nem o rascunho vão com ele
- **E** não o seguram um conflito em outro arquivo do ambiente, nem um recado que o outro corrigiu ou tirou

Verificação:
1. `[ "$(python3 tests/frentes-aparte-ataques.test.py recado_nao_publica | grep -cxF -e 'ok     t: com a marca e um rascunho por salvar, o recado vai, e nem a marca nem o rascunho vão')" -eq 1 ]`
2. `[ "$(python3 tests/frentes-aparte-ataques.test.py recado_nao_publica | grep -cxF -e 'ok     t: e o que estava por salvar fica na pasta' -e 'ok     t: com a marca salva e não enviada, o recado vai sem ela' -e 'ok     t: e o receber seguinte junta os dois, sem marca de conflito' -e 'ok     t: com outro arquivo salvo e não enviado, o recado vai sozinho')" -eq 4 ]`
3. `[ "$(python3 tests/frentes-aparte-ataques.test.py conflito_em_outro_arquivo_nao_segura_o_recado recado_mudado_no_servidor_nao_segura_o_daqui | grep -cxF -e 'ok     t4: o recado vai ao servidor (saída 0)' -e 'ok     t7 corrigiu o dele: o recado daqui vai (saída 0)' -e 'ok     t7 tirou os resolvidos: o recado daqui vai (saída 0)')" -eq 3 ]`

#### AC-3117 — A troca de branch não apaga arquivo do ambiente

- **Dado** o git do código ainda com uma cópia velha de um arquivo do ambiente, no destino da troca ou no branch da pasta
- **Quando** a pessoa assume uma parte
- **Então** nada é gravado, e o arquivo dela continua como estava
- **E** a mensagem diz como tirar a cópia do código, e rodar de novo termina

Verificação:

1. `[ "$(python3 tests/frentes-aparte-ataques.test.py copia_velha_no_codigo | grep -cxF -e 'ok     z na integração: a nota, o rascunho e o plano da pessoa ficam, no branch em que ela estava' -e 'ok     z no branch da frente que já existe: a nota, o rascunho e o plano da pessoa ficam, no branch em que ela estava')" -eq 2 ]`
2. `[ "$(python3 tests/frentes-aparte-ataques.test.py copia_velha_no_codigo | grep -cxF -e 'ok     z na integração: sai 1 (saída 1), diz os arquivos e o que fazer' -e 'ok     z na integração: tirada a cópia, o assumir termina (saída 0), sem perder nada' -e 'ok     z no branch da frente que já existe: tirada a cópia, o assumir termina (saída 0), sem perder nada')" -eq 3 ]`

### US-3103 — O assistente sabe o que fazer naquele projeto

Como quem conduz uma parte com o assistente, quero que o texto de partida valha no meu projeto, para ele não tentar o que a trava recusa.

#### AC-3108 — O texto de partida segue o lugar do plano

- **Dado** um plano com duas partes
- **Quando** o texto de cada parte é gerado
- **Então** à parte, ele manda rodar o `faixa`, enviar o código e só depois marcar, salvar e enviar o ambiente
- **E** o commit que ele ensina passa no `commit-msg`
- **E** com o plano junto do projeto, sai igual ao da 1.8.1

Verificação:
1. `sh pecas/scripts/frentes/prompts.test.sh | grep -qE '^[0-9]+ caso\(s\): [0-9]+ passaram, 0 falharam$' && grep -qF -- '---- aparte-ordem:' pecas/scripts/frentes/prompts.test.sh`
2. `grep -qF -- '---- aparte-sem-marca:' pecas/scripts/frentes/prompts.test.sh`
3. `grep -qF -- '---- junto-sem-ambiente:' pecas/scripts/frentes/prompts.test.sh && grep -qF -- 'cmp -s "$T/esperado-1.md" "$P1"' pecas/scripts/frentes/prompts.test.sh`

#### AC-3116 — A etapa cortada não se refaz

- **Dado** a Ana com uma tarefa commitada, e a sessão cortada antes do envio do código
- **Quando** outra sessão retoma
- **Então** o mapa local diz que a tarefa está feita, também depois de um rebase
- **E** a etapa e a skill mandam olhar o mapa antes de refazer

Verificação:

1. `[ "$(python3 tests/frentes-aparte.test.py | grep -cxF -e 'ok     Ana: depois do git commit, o mapa daqui diz que a T-002 está feita' -e 'ok     Beto: depois do git pull, o mapa daqui diz que a T-003 está feita')" -eq 2 ]`
2. `[ "$(python3 tests/doc-ambiente.test.py | grep -cE '^ok .*: (o item 2 diz como retomar numa frente à parte|o passo 4: .* a retomada pelo mapa)$')" -eq 4 ]`

### US-3104 — O recado chega

Como quem divide um plano, quero ver todo recado que o outro me deixou, e a resposta aos meus.

#### AC-3109 — O recado enviado tarde aparece, uma vez

- **Dado** um recado que a Ana escreveu antes de o Beto olhar e que chegou depois
- **Quando** o Beto olha de novo
- **Então** o recado aparece
- **E** na leitura seguinte não se repete
- **E** isso vale numa pasta com espaço no nome

Verificação:
1. `sh pecas/scripts/frentes/frentes.test.sh | grep -qE '^[0-9]+ caso\(s\): [0-9]+ passaram, 0 falharam$' && grep -qF -- '---- comunicados-chega-tarde:' pecas/scripts/frentes/frentes.test.sh`
2. `[ "$(grep -c 'confere comunicados-nao-repete' pecas/scripts/frentes/frentes.test.sh)" -ge 4 ]`
3. `grep -qF -- '---- comunicados-caminho-com-espaco:' pecas/scripts/frentes/frentes.test.sh`

#### AC-3110 — A resposta volta a quem escreveu

- **Dado** um recado do Beto que a Ana responde ou dá por resolvido
- **Quando** o Beto olha
- **Então** a resposta aparece uma vez, com o recado em cima

Verificação:
1. `sh pecas/scripts/frentes/frentes.test.sh | grep -qE '^[0-9]+ caso\(s\): [0-9]+ passaram, 0 falharam$' && grep -qF -- '---- comunicados-resposta-ao-meu:' pecas/scripts/frentes/frentes.test.sh && grep -qF -- '---- comunicados-fechado-avisa-uma-vez:' pecas/scripts/frentes/frentes.test.sh`

#### AC-3119 — O recado que não pôde ir não vira conflito

- **Dado** um recado gravado aqui, com o servidor do ambiente fora do ar, ou uma anotação à mão na seção dos recados
- **Quando** o servidor responde, e a Ana escreve outro recado
- **Então** ele fica aqui com o que já estava, sem marca de conflito, e a mensagem diz por quê
- **E** o `salvar` e o `enviar` levam tudo

Verificação:
1. `[ "$(python3 tests/frentes-aparte-ataques.test.py anotacao_a_mao_segura_o_recado recado_nao_publica | grep -cxF -e 'ok     t: com recado que o servidor não tem, o novo também fica na pasta, e a mensagem diz que vão juntos' -e 'ok     t3: o recado fica aqui (saída 0), e a mensagem diz que vão juntos' -e 'ok     t3: sem marca de conflito')" -eq 3 ]`
2. `[ "$(python3 tests/frentes-aparte-ataques.test.py anotacao_a_mao_segura_o_recado recado_nao_publica | grep -cxF -e 'ok     t: salvar e enviar leva os dois, sem marca de conflito' -e 'ok     t3: salvar e enviar leva a anotação e o recado, sem marca de conflito')" -eq 2 ]`

### US-3107 — O que é dos dois vem do servidor

Como quem divide um plano, quero ver o que o outro fez agora, e não o que a minha pasta lembra.

#### AC-3120 — O recado do outro aparece com a minha pasta por salvar

- **Dado** um recado do Beto no servidor, e a Ana com mudança por salvar no plano
- **Quando** ela pede os recados
- **Então** o recado aparece
- **E** com o servidor fora do ar, o comando diz que não conferiu, e não que não há recado

Verificação:
1. `[ "$(python3 tests/frentes-aparte-ataques.test.py comunicados_do_servidor | grep -cxF -e 'ok     a2: com mudança por salvar no plano, o recado do outro aparece' -e 'ok     a2: e entra no vistos:, sem aparecer de novo')" -eq 2 ]`
2. `[ "$(python3 tests/frentes-aparte-ataques.test.py comunicados_do_servidor | grep -cxF -e 'ok     a2: com o servidor fora, não diz que não há comunicado novo')" -eq 1 ]`

#### AC-3121 — Quem perdeu a parte fica sabendo

- **Dado** o Beto, que assumiu com `--de` a parte que era da Ana
- **Quando** a Ana vai enviar o código
- **Então** a conferência antes do envio (`frentes.sh faixa`) sai 1 e lista os arquivos, e o `frentes.sh frente` dela deixa de responder
- **E** isso vale também com mudança por salvar no plano dela
- **E** a conferência não mexe na pasta dela, nem com o plano daqui em conflito com o do servidor
- **E** com o plano do servidor quebrado ou tirado de lá, a conferência sai 1 e diz que não conferiu, e plano bom ela não recusa

Verificação:
1. `[ "$(python3 tests/frentes-aparte-ataques.test.py dono_do_servidor | grep -cxF -e 'ok     d2 sem mudança por salvar: no computador de quem perdeu a frente, a faixa sai 1' -e 'ok     d2 sem mudança por salvar: e a frente deixa de responder')" -eq 2 ]`
2. `[ "$(python3 tests/frentes-aparte-ataques.test.py dono_do_servidor | grep -cxF -e 'ok     d2 com mudança por salvar no plano: no computador de quem perdeu a frente, a faixa sai 1' -e 'ok     d2 com mudança por salvar no plano: e a frente deixa de responder')" -eq 2 ]`
3. `[ "$(python3 tests/frentes-aparte-ataques.test.py faixa_le_o_servidor_sem_escrever_na_pasta | grep -cE '^ok     d4 .*: (a faixa sai 1 no arquivo do outro .saída 1.|e não mexe na pasta nem põe marca nela)$')" -eq 4 ]`
4. `[ "$(python3 tests/frentes-aparte-ataques.test.py faixa_nao_recusa_plano_bom faixa_nao_se_cala_com_o_plano_quebrado_no_servidor | grep -cxF -e 'ok     d6 com um erro de digitação: a faixa sai 1 (saída 1), e diz que não conferiu e o que fazer' -e 'ok     d6 tirado de lá: a faixa sai 1 (saída 1), e diz que não conferiu e o que fazer' -e 'ok     d7 só arquivo compartilhado: a faixa confere (saída 0)' -e 'ok     d7 um dev só: a faixa confere (saída 0)')" -eq 4 ]`

#### AC-3122 — O `pode sair` confere no servidor

- **Dado** o plano com `pode sair: não` no servidor, e `sim` na pasta de quem vai entregar, por não ter recebido ou por ter trocado sem enviar
- **Quando** a pessoa roda o `pode-sair`
- **Então** ele recusa, e diz o comando que resolve
- **E** com o servidor fora do ar, também recusa, e diz por quê

Verificação:
1. `[ "$(python3 tests/frentes-aparte-ataques.test.py pode_sair_do_servidor pode_sair_recusa_plano_que_o_servidor_nao_tem | grep -cxF -e 'ok     d3: o plano do outro diz não no servidor, e o daqui sai 1' -e 'ok     d5 por salvar: sai 1 (saída 1), diz o arquivo e manda enviar' -e 'ok     d5 salvo e não enviado: sai 1 (saída 1), diz o arquivo e manda enviar' -e 'ok     d5: depois de enviar, sai 0 (saída 0)')" -eq 4 ]`
2. `[ "$(python3 tests/frentes-aparte-ataques.test.py pode_sair_do_servidor | grep -cxF -e 'ok     d3: com o servidor fora, o pode-sair sai 1 e diz por quê')" -eq 1 ]`

### US-3105 — O dia inteiro

Como dono do projeto, quero que o caminho todo funcione junto, e não só cada peça.

#### AC-3111 — Do plano enviado ao plano igual nos dois lados

- **Dado** a Ana e o Beto, cada um no seu computador, com o ambiente à parte
- **Quando** os dois assumem, commitam, trocam recado, salvam e enviam
- **Então** o plano e o mapa ficam iguais nos dois lados, sem marca de conflito
- **E** o repositório do código não tem nome de plano, de parte, de tarefa nem arquivo do ambiente

Verificação:
1. `[ "$(python3 tests/frentes-aparte.test.py | grep -cxF -e 'ok     o dia inteiro: o plano é o mesmo nos dois lados e no servidor, sem marca de conflito' -e 'ok     o dia inteiro: o mapa é o mesmo nos dois lados, com a tarefa de cada um, sem marca de conflito')" -eq 2 ]`
2. `[ "$(python3 tests/frentes-aparte.test.py | grep -cxF -e 'ok     o dia inteiro: o repositório do código não tem nome de plano, de frente, de tarefa nem arquivo do ambiente')" -eq 1 ]`

## Suposições

- Cada pessoa trabalha na sua cópia do projeto. Com o plano junto, duas partes no mesmo computador, em worktrees, seguem como hoje.
- O nome no `git config user.name` do código é o que identifica a pessoa, como hoje.
- Os dois usam a 1.9.0. Quem estiver com a 1.8 continua parando no mapa de tarefas, sem perder nada, até atualizar.

## Limites declarados

- O recado que ficou gravado aqui (D9) só chega ao outro com o `salvar` e o `enviar`, e a mensagem diz isso.
- Nada avisa por conta própria: o que o outro fez aparece quando um comando pergunta ao servidor. A trava de arquivo e o `frente` usam a última cópia baixada. Quem perdeu a parte pode editar e commitar até o comando seguinte. O `git push` não confere: quem confere é o `frentes.sh faixa`, antes dele. Sem resposta do servidor, a `faixa` avisa e deixa enviar: vale a última cópia baixada, e quem perdeu a parte nesse intervalo pode não saber.
- Se a conexão cai depois de o servidor aceitar e antes da resposta, a mensagem diz que não foi. No `assumir`, rodar de novo termina: o nome já está lá. No `comunicar`, o recado fica nos dois lugares, e a junção seguinte pode pedir a mão.
- Quem apaga aqui o último recado, ou a seção inteira, e salva, recebe marca de conflito quando o outro escreve. Nada se perde.
- Um Ctrl+C no primeiro décimo de segundo de um comando do ambiente ainda mostra mensagem do Python, sem outro efeito.
- A segunda cópia do projeto se faz com `git clone`. Copiada com `cp -R`, ela divide com a primeira o mesmo repositório do ambiente, e uma desfaz o que a outra salvou. É assim desde a 1.7.0; a recusa vai à fila, com o conserto desenhado.
- O recado que ficou gravado aqui, com a pasta já atrás do servidor, pode pedir junção à mão no envio seguinte: ficam os dois no plano, com marca, e nada se perde.
- Um `T-NNN` repetido de um plano antigo cala o aviso da fundação. O validador já avisa do número repetido.
- Duas respostas idênticas, palavra por palavra, no mesmo dia, contam como uma. Num caso fechado, só o fechamento aparece.
- Quem mexe no plano enquanto o `assumir` trabalha fica com a parte e com a edição, e recebe o resto no `receber` seguinte, depois de salvar.
- Onde a revisão junta por squash, o commit da fundação some no servidor, e o aviso da D6 aparece com o código já lá. É aviso, e o texto de partida diz como conferir: ler no servidor o arquivo que a tarefa entrega.
- O `assumir` cuida da troca que ele faz. O `git pull` e o `git checkout` comuns ainda apagam ou trocam o arquivo do ambiente que um branch do código guarda, e o `salvar` seguinte grava a falta. O `salvar` da 1.8.1 já fazia assim. O que foi salvo fica no histórico do ambiente. Vai à versão seguinte.
- Se o branch da pasta e o destino guardam a mesma cópia, a troca não mexe nela, e o `assumir` segue. O git do código passa a ver a mudança do ambiente nesse arquivo.

## Perguntas em aberto

- Nenhuma.

## Grafo de execução

```plano
limite: 1
devs: 1
motivo_serial: as seis escrevem no CHANGELOG, e as peças das frentes mudam em três delas
justificativa: o conteúdo de cada tarefa é um commit do ramo de ensaio, em cima do anterior; em fila, cada commit fecha verde

### T-3100 — O mapa de tarefas fica com as linhas dos dois [concluida]
- refs: AC-3100
- depende: -
- escreve: CHANGELOG.md, docs/DOCUMENTACAO.md, instalador/ambiente/sobreposto.py, tests/ambiente-dois-devs.test.py
- possui: -
- le: @instalador/ambiente/junta.py, @instalador/ambiente/ponte.py
- contexto: D10. O conteúdo é o do commit 1273e47 do ramo `ensaio/241226-3c`: trazer com `git cherry-pick -n 1273e47`; quem commita é a etapa, com o assunto dele. Conflito não se resolve: a tarefa para, com a árvore como está, e volta à sessão. Quem já tem o ambiente ligado também junta: a junção roda num repositório temporário, que nasce com a regra.
- prova: ANTES, o segundo envio sai 3 com "mudou nos dois lados"; DEPOIS, sai 0. Reprova pelo motivo certo: sem a linha `merge=union`, o caso dos dois que terminam tarefa falha.
- verifica: grep -qF 'merge=union' instalador/ambiente/sobreposto.py && sh testar.sh tests/ambiente-dois-devs.test.py tests/ambiente-juncao.test.py tests/ambiente-sobreposto.test.py tests/doc-ambiente.test.py
- executor: mecanico
- decidir: -

### T-3101 — O recado aparece até ser visto [concluida]
- refs: AC-3109, AC-3110
- depende: T-3100
- escreve: CHANGELOG.md, docs/DOCUMENTACAO.md, pecas/claude/hooks/prumo_frente/trava-frente.test.py, pecas/scripts/frentes/assumir.sh, pecas/scripts/frentes/comum.sh, pecas/scripts/frentes/comunicados.sh, pecas/scripts/frentes/frentes.test.sh, pecas/scripts/frentes/registro.sh, pecas/scripts/frentes/registro.test.sh, tests/frentes-cenario.test.sh
- possui: -
- le: @pecas/scripts/frentes/assumir.sh, @pecas/claude/hooks/prumo_frente/regra.py
- contexto: D8. O conteúdo é o do commit 61896ff do ramo `ensaio/241226-3c`, trazido do mesmo jeito. A chave de uma linha são os dois números do `cksum` dela. O registro da 1.8.1, só com `lido:`, conta como nada visto. A função que lê o status das tarefas, repetida em três módulos, passa ao `comum.sh`.
- prova: ANTES, o recado das 10h enviado às 10h30 nunca aparece, e numa pasta com espaço o comando quebra; DEPOIS, aparece uma vez, nos dois. Reprovam pelo motivo certo: o filtro por hora de volta; os mostrados que não entram no `vistos:`; a lista de planos partida no espaço.
- verifica: ! git grep -q 'lido:' -- pecas/scripts/frentes ':!*.test.sh' && grep -qF -- '---- comunicados-chega-tarde:' pecas/scripts/frentes/frentes.test.sh && grep -qF -- '---- comunicados-caminho-com-espaco:' pecas/scripts/frentes/frentes.test.sh && sh testar.sh pecas/scripts/frentes/frentes.test.sh pecas/scripts/frentes/registro.test.sh pecas/scripts/frentes/comum.test.sh pecas/scripts/frentes/assumir.test.sh pecas/claude/hooks/prumo_frente/trava-frente.test.py tests/frentes-cenario.test.sh
- executor: mecanico
- decidir: -

### T-3102 — O ambiente envia só o que a peça pediu [concluida]
- refs: AC-3106, AC-3107
- depende: T-3101
- escreve: CHANGELOG.md, ambiente.py, bin/prumo.mjs, docs/DOCUMENTACAO.md, instalador/ambiente/contrato.py, instalador/ambiente/publicar.py, instalador/ambiente/troca.py, tests/ambiente-enviar-so.test.py, tests/ambiente-uma-vez.test.py, tests/frentes-aparte/apoio.py
- possui: -
- le: @instalador/ambiente/varredura.py, @instalador/ambiente/sobreposto.py
- contexto: D1, D3 e D15. O conteúdo é o do commit 005f48c do ramo `ensaio/241226-3c`, trazido do mesmo jeito. O trecho que confere e envia é um só para o `enviar` e o `enviar --so`. O `--so` monta o commit num índice temporário, em cima do commit do servidor, com o conteúdo de `<pasta>`. Só depois do aceite roda o trabalho do `receber`, que nunca muda a saída. O `receber --so-busca` baixa o que o servidor tem e para aí: a pasta não muda.
- prova: ANTES, `ambiente enviar --so` não existe; DEPOIS, leva só os caminhos dados, e com segredo, servidor não confirmado, histórico refeito, servidor recriado vazio ou servidor que andou, nada muda aqui. Reprovam pelo motivo certo: o conteúdo lido do projeto, e não da pasta dada; o `--base` que não é comparado; o commit montado em cima do que está salvo aqui; o recebimento de depois que muda a saída.
- verifica: [ -f instalador/ambiente/publicar.py ] && grep -qF -- 'nada fica salvo, no índice nem no servidor' tests/ambiente-enviar-so.test.py && grep -qF -- 'o salvo e não enviado não vai junto' tests/ambiente-enviar-so.test.py && sh testar.sh tests/ambiente-enviar-so.test.py tests/arquitetura.test.py tests/ambiente-troca.test.py tests/ambiente-comando.test.py tests/ambiente-contrato.test.py tests/ambiente-uma-vez.test.py tests/doc-ambiente.test.py
- executor: mecanico
- decidir: -

### T-3103 — Cada um pega a sua parte do plano que mora no ambiente [concluida]
- refs: AC-3102, AC-3103, AC-3104, AC-3105, AC-3106, AC-3107, AC-3112, AC-3113, AC-3114, AC-3115, AC-3117, AC-3118, AC-3119, AC-3120, AC-3121, AC-3122
- depende: T-3102
- escreve: CHANGELOG.md, pecas/scripts/frentes/assumir.sh, pecas/scripts/frentes/comum.sh, pecas/scripts/frentes/comunicados.sh, pecas/scripts/frentes/faixa.sh, pecas/scripts/frentes/indice.sh, pecas/scripts/frentes/pode-sair.sh, pecas/scripts/frentes/prompts.sh, pecas/scripts/frentes/registro.sh, tests/frentes-aparte-ataques.test.py, tests/frentes-aparte.test.py
- possui: -
- le: @instalador/ambiente/contrato.py, @pecas/scripts/verificar-plano.sh
- contexto: D1, D2, D4 a D6, D9 e D12 a D15. O conteúdo é o do commit 0e6be24 do ramo `ensaio/241226-3c`, trazido do mesmo jeito. O shell lê a lista de caminhos do ambiente e a cópia do servidor que o `receber` baixou, por um lugar só do `comum.sh`; só pela função `amb`, do mesmo arquivo, escreve no ambiente ou fala com o servidor. O `comunicar` e a `faixa` só buscam; o `assumir`, o `comunicados` e o `pode-sair` recebem. O worktree temporário leva o código de `origin/<integracao>` e, por cima, o ambiente que o servidor tem; daí em diante o caminho é um só.
- prova: ANTES, `prompts` e `assumir` saem 1; DEPOIS, saem 0, com os dois donos no servidor do ambiente e o do código sem commit novo. Reprovam pelo motivo certo: o dono escrito na pasta da pessoa antes do envio; a cópia tirada do arquivo da pasta, e não do commit; a troca de branch que sobrescreve arquivo ignorado; o recado montado na pasta, e não na cópia do servidor; os recados e o dono lidos da pasta; o `pode-sair` que não recebe; o `assumir` que aceita mudança salva e não enviada; a versão mínima tirada.
- verifica: grep -qF -- 'm: nada tinha mudado na pasta' tests/frentes-aparte-ataques.test.py && grep -qF -- 'pedindo a 1.9.0' tests/frentes-aparte-ataques.test.py && grep -qF -- 'a2: com mudança por salvar no plano, o recado do outro aparece' tests/frentes-aparte-ataques.test.py && sh testar.sh tests/frentes-aparte.test.py tests/frentes-aparte-ataques.test.py pecas/scripts/frentes/assumir.test.sh pecas/scripts/frentes/comum.test.sh pecas/scripts/frentes/frentes.test.sh pecas/scripts/frentes/registro.test.sh pecas/scripts/frentes/indice.test.sh pecas/scripts/frentes/prompts.test.sh tests/frentes-cenario.test.sh
- executor: mecanico
- decidir: -

### T-3104 — O texto de partida segue o lugar do plano [concluida]
- refs: AC-3101, AC-3108, AC-3116
- depende: T-3103
- escreve: CHANGELOG.md, docs/DOCUMENTACAO.md, manutencao/agentes/etapa.md, pecas/claude/agents/etapa.md, pecas/opencode/agents/etapa.md, pecas/scripts/frentes/prompts.sh, pecas/scripts/frentes/prompts.test.sh, pecas/scripts/frentes/readme.sh, pecas/scripts/frentes/readme.test.sh, pecas/spec/SKILL.md, pecas/spec/templates/ambiente-ia.md, pecas/spec/templates/juiz.md, pecas/spec/templates/roteamento.md, tests/doc-ambiente.test.py, tests/skill-spec.test.py
- possui: -
- le: @pecas/hooks/commit-msg
- contexto: D6, D7 e D11. O conteúdo é o do commit a25e52a do ramo `ensaio/241226-3c`, trazido do mesmo jeito. As cópias da etapa são as que o `manutencao/gerar-agentes.py` gera: rodá-lo depois não muda nada.
- prova: ANTES, o commit que o texto ensina sai 1 no `commit-msg` do ambiente à parte; DEPOIS, sai 0. Com o plano junto, o texto é igual ao da 1.8.1 no `cmp`. Reprovam pelo motivo certo: a ordem código e plano trocada; uma linha do ambiente à parte que saia no texto do plano junto.
- verifica: grep -qF -- '---- aparte-ordem:' pecas/scripts/frentes/prompts.test.sh && grep -qF -- '---- aparte-sem-marca:' pecas/scripts/frentes/prompts.test.sh && grep -qF -- '---- junto-sem-ambiente:' pecas/scripts/frentes/prompts.test.sh && sh testar.sh pecas/scripts/frentes/prompts.test.sh pecas/scripts/frentes/readme.test.sh tests/doc-ambiente.test.py tests/skill-spec.test.py tests/agentes.test.py tests/skill-prumo.test.py tests/verificar-preambulo.test.sh
- executor: mecanico
- decidir: -

### T-3105 — O dia inteiro da Ana e do Beto, e os documentos [concluida]
- refs: AC-3111
- depende: T-3104
- escreve: CHANGELOG.md, README.md, docs/DOCUMENTACAO.md, instalador/item_destinos.py, tests/frentes-aparte.test.py, tests/instalar.test.py
- possui: -
- le: -
- contexto: o conteúdo é o do commit 7eebf9c do ramo `ensaio/241226-3c`, trazido do mesmo jeito. O README, a documentação e a tela do instalador deixam de dizer que só o ambiente junto do projeto serve para dividir um plano. A linha do índice dos planos é da sessão.
- prova: ANTES, na 1.8.1, o dia para no `assumir`; DEPOIS, vai até o fim. Reprova pelo motivo certo: o mapa, o recado, o `--so` ou as frentes desfeitos, um de cada vez. O texto de partida não entra aqui: quem o prova é o `prompts.test.sh`, na T-3104.
- verifica: ! grep -qE 'não serve para dois devs dividirem' README.md && grep -qF -- 'o dia inteiro: ' tests/frentes-aparte.test.py && sh testar.sh tests/frentes-aparte.test.py tests/instalar.test.py tests/doc-ambiente.test.py tests/doc-telas.test.py
- executor: mecanico
- decidir: -
```

## Rollback

Reverter os commits do plano, do último para o primeiro. Num projeto que já gravou `vistos:`, a versão antiga não acha a linha `lido:` e repete todo recado aberto a cada leitura, sem perder nenhum; `frentes.sh frente <plano> <n>` regrava o registro e acerta. O que já foi gravado no plano (`dev_<n>`) é o mesmo texto de hoje.

## Fecho

- `sh testar.sh` inteiro verde, e o CI verde nas três máquinas. É a primeira vez que estas peças rodam no macOS e no Python 3.8 do CI.
- O pacote montado do último commit, servido por um registro npm local e instalado em dois projetos de prova, com o `npx` de verdade e dois servidores locais: os dois assumem e trocam um recado.
- Um projeto da 1.8.1 com um plano dividido em andamento, junto do projeto, atualiza, e o `prompts --conferir` não chama nenhum texto de velho.

## Comunicados

## Execução

- T-3100: quando os dois terminam tarefa no mesmo período, os dois envios saem 0 e o mapa fica com as linhas dos dois, inclusive em quem ligou o ambiente antes da regra. O conteúdo é o do ensaio, sem uma linha mudada.
- T-3101: o recado enviado depois de escrito aparece uma vez, até ser visto, e o comando não quebra em pasta com espaço no nome. O conteúdo é o do ensaio, sem uma linha mudada.
- T-3102: o `ambiente enviar --so` leva só os caminhos pedidos, em cima do que o servidor tem; se o envio é recusado, nada muda no computador da pessoa. O conteúdo é o do ensaio, sem uma linha mudada.
- T-3103: com o plano no ambiente à parte, cada pessoa assume a sua parte e manda recado, e o dono e o recado ficam no servidor do ambiente, sem commit novo no do código. O conteúdo é o do ensaio, sem uma linha mudada.
- T-3104: com o plano no ambiente à parte, o texto de partida manda enviar primeiro o código e depois o plano, e ensina um commit que o ambiente aceita; com o plano junto do projeto, o texto não muda. O conteúdo é o do ensaio, sem uma linha mudada.
- Correção do CI, na T-3103: o shellcheck fixado, que só o CI roda, reprovou uma linha do `assumir.sh`; ela passou a recusar a pasta sem nome (`${WT:?}`). É a única linha de código fora do ensaio.
- T-3105: o dia inteiro de duas pessoas, cada uma com a sua parte do plano no ambiente à parte, roda do começo ao fim num teste; o README, a documentação e a tela do instalador dizem que os dois lugares servem para dividir um plano. O conteúdo é o do ensaio, sem uma linha mudada.
- Correção do juiz, na T-3103: antes de gravar, o `assumir` recusa se o git do código ainda guarda cópia de arquivo do ambiente que a troca de branch mudaria, e diz de que lado tirar; recusa também o plano cujo nome não serve para branch. Dez proteções, cada uma com teste que reprova sem ela.
- Fecho, em 25/12/2026, no commit e8d5733: `sh testar.sh` com 165 grupos verdes; o CI verde nas três máquinas; o pacote montado desse commit, com o `npx` de verdade e servidores locais, passou nas 26 conferências do dia dos dois; um projeto da 1.8.1 com plano dividido em andamento atualizou nas 47 conferências, e o `prompts --conferir` não chamou nenhum texto de velho.

## Conferência

O dono pediu juízes isentos para toda ideia, e, em 24/12/2026, a certeza de que é o que faria um engenheiro sênior com experiência em construir frameworks SDD. Um dos juízes julga só por essa régua. Sonnet para o plano, que é o Opus que escreve; Opus para o código, que é de executor.

- 1ª rodada, em 24/12/2026, 1 juiz de `direção` sobre a proposta em texto: segue com correções. 2 BLOQUEIA (o mapa de tarefas que conflita sempre; o texto de partida que manda o que a trava recusa), 4 CORRIGE, 3 NOTA.
- 2ª rodada, em 24/12/2026, 3 juízes sobre a primeira versão do plano e o protótipo dela. Nenhum fechou. `engenheiro sênior de frameworks SDD`: 1 BLOQUEIA, 5 CORRIGE, 3 NOTA. `trava e segurança`: 2 BLOQUEIA, 4 CORRIGE. `coerência e execução`: 6 CORRIGE, 1 NOTA. Dois deles, sem saber um do outro, provaram o mesmo defeito: o arquivo tirado do servidor voltava. O plano foi refeito em cima da correção que o sênior propôs: o dono da conversa com o servidor é o comando `ambiente`.
- 3ª rodada, em 25/12/2026, 3 juízes sobre a segunda versão e o código dela. `engenheiro sênior de frameworks SDD`: não fecha, 2 BLOQUEIA, 2 CORRIGE, 3 NOTA. `trava e segurança`: não fecha, 2 BLOQUEIA, 7 CORRIGE, 2 NOTA. `coerência e execução`: não fecha, 5 CORRIGE, 2 NOTA; rodou as seis tarefas ao pé da letra, e as seis terminaram verdes. O sênior propôs preparar fora da pasta da pessoa, e o de segurança provou o porquê: a volta podia apagar o plano dela. O portão inteiro, no mesmo dia, reprovou três testes que os soltos não pegavam. A terceira versão troca o jeito de gravar.
- 4ª rodada, em 25/12/2026, sobre a terceira versão. `engenheiro sênior de frameworks SDD`: não fecha, 4 CORRIGE, 4 NOTA, nos textos que o assistente segue; do desenho, disse que aprovaria e não mexeria. `trava e segurança`: não fecha, 3 BLOQUEIA, 5 NOTA. Os ataques antigos não pegam mais, e ele achou outros: o envio desfazia o que entrou no ambiente depois da cópia, a troca de branch apagava arquivo ignorado e o recado podia levar o rascunho. Os três foram consertados como ele propôs, com teste permanente. No mesmo dia, um juiz de `direção` recusou, com prova, a ideia de marcar a tarefa na hora.
- 5ª rodada, em 25/12/2026, 1 juiz de `direção`, em duas partes, sobre a cobrança do dono: se o plano é dos dois e muda o tempo todo, por que ler e escrever na pasta? Da leitura: muda, 4 CORRIGE (o `comunicados` que dizia não haver recado sem ter olhado; quem perdeu a parte e seguia dono no próprio computador; o `pode-sair` que liberava o que o outro segurou; a aprovação sem receber). Da escrita: entra, com 2 BLOQUEIA e 2 CORRIGE (a parte assumida sem a mudança que não foi enviada; dois recados pendentes em conflito; o alvo do recado lido da pasta; o recebimento que trocava a saída do envio). O desenho mudou, e nasceu a D15.
- 6ª rodada, em 25/12/2026, 3 juízes novos sobre a versão da D15 e o código dela. `engenheiro sênior de frameworks SDD`: não fecha, 1 BLOQUEIA (o ramo que as tarefas citam ainda não estava no projeto), 4 CORRIGE (o `pode-sair` que aceitava o `sim` que só a pasta daqui tinha; três textos que mandavam ler o arquivo da outra parte; a emenda e o fechamento do plano que não subiam; a saída de conflito das tarefas, que o git não aceita), 2 NOTA. Do desenho, D1 a D15, disse que aprova, e que o painel e o "estou nesta tarefa" ficam bem de fora. `trava e segurança`: não fecha, 3 CORRIGE (a `faixa` que mexia na pasta e podia deixar o plano em conflito na hora do envio; o recebimento que falhava pela metade sem dizer; a anotação à mão na seção dos recados, que virava conflito), 4 NOTA; os três furos da 4ª rodada estão fechados. `coerência e execução`: não fecha, 4 CORRIGE, todos em texto deste plano, 2 NOTA; rodou as seis tarefas e o `Rollback` ao pé da letra, e tudo saiu como escrito. Nasceu o `ambiente receber --so-busca`.
- 7ª rodada, em 25/12/2026, sobre os consertos da 6ª. `trava e segurança`, em duas voltas: os três da 6ª fechados; 3 CORRIGE novos, com o conserto provado por ele (a `faixa` que se calava com o plano quebrado no servidor; o recado que ficava retido quando o outro corrigia ou limpava a seção; o `comunicados` que pedia parte a quem trabalha só), 3 NOTA. Na volta, 1 CORRIGE: a regra nova da `faixa` recusava plano bom que só tem arquivo compartilhado a escrever. Deu por fechado com a troca de uma linha, que ele provou. `coerência e execução`: 1 CORRIGE, no texto (com o servidor fora, a `faixa` avisa e deixa enviar, e o plano não dizia), 4 NOTA. Todos aceitos, e cada defeito de código ganhou caso de teste.
- 8ª rodada, em 25/12/2026, sobre o código que entrou no `desenv`, 1 juiz de `trava e segurança` que não tinha visto o plano: não fecha, 3 CORRIGE (a troca de branch tirava da pasta o arquivo do ambiente que o branch da pessoa ainda guardava no código, e a exclusão ia ao servidor; duas proteções sem teste que reprovasse sem elas), 1 NOTA (plano com espaço no nome). Na primeira correção, que devolvia o arquivo depois da troca, um juiz novo achou 2 CORRIGE: ela não cobria o próprio plano, e deixava voltar o arquivo já apagado do ambiente. A correção virou uma conferência só, antes de gravar. Na volta, os dois fecharam, com 1 CORRIGE na mensagem, que levava a um laço quando a cópia estava no branch da frente: aceito, e o teste passou a seguir só o que a mensagem manda.
- Em 25/12/2026, 1 juiz de `direção` sobre o que fazer com o git comum: a 1.9.0 sai antes, porque o defeito já está publicado, e o desenho da versão seguinte muda em quatro pontos, anotados na fila.

Aceitos: todos os BLOQUEIA e os CORRIGE das oito rodadas, menos um. O `T-NNN` repetido de um plano antigo, que cala o aviso da fundação, ficou nos limites declarados: o validador já avisa do número repetido. Cada ataque virou caso de teste.
