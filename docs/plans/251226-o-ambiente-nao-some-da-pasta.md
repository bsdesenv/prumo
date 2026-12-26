# O arquivo do ambiente à parte não some com o git comum

> 25/12/2026 · kit `prumo` · arquivo vivo · status: concluído em 26/12/2026 (aprovado em 25/12/2026) · devs: 1 ·
> Lema: o que sumiu da pasta volta; apagar é um pedido.
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado.

pode sair: sim — é a 1.9.1, sozinha, e nada nela depende das versões seguintes. Vem antes da guarda, com o sim do dono em 25/12/2026, porque hoje se perde arquivo sem aviso.

## Contexto

Com o ambiente num repositório à parte, os planos, a spec e as regras do assistente ficam na pasta do projeto, e o git do código os ignora. O git do código troca e apaga arquivo ignorado sem perguntar, e os comandos do ambiente tomam essa falta por um pedido da pessoa.

Medido na 1.9.0, em 25/12/2026, com servidores locais e um computador de mentira por pessoa ([provas/medir.py](251226-o-ambiente-nao-some-da-pasta/provas/medir.py)):

| O que a Ana faz | O que acontece |
|---|---|
| Vai a um branch que ainda guarda a cópia antiga e volta | some da pasta tudo o que é do ambiente, inclusive o `CLAUDE.md`, as travas e o `kit.json`. O `receber` diz "nada a receber", e o `salvar` manda escolher o destino no instalador |
| O mesmo, só com os planos na cópia antiga | **o `salvar` e o `enviar` apagam o plano no servidor**, com saída 0 e sem aviso |
| Roda `salvar` e `enviar` dentro do branch antigo | **a versão velha entra por cima da nova no servidor**, com saída 0 e sem aviso |
| Troca o nome de um plano, salva, e depois roda `salvar` e `enviar` no branch antigo | o plano volta ao servidor com o nome e o texto antigos, ao lado do novo |
| Roda o `instalar` na pasta esvaziada, como a mensagem do `salvar` manda | **o `CLAUDE.md` e os planos da equipe saem do servidor, e o `kit.json` vira outro** no `salvar` e no `enviar` seguintes |
| Limpa a pasta com `git clean -fdx` | some tudo. Se a limpeza foi só em `docs/`, os planos são apagados no servidor, sem aviso |
| Roda `salvar` e `enviar` numa `git worktree`, onde os agentes trabalham | **todos os planos são apagados no servidor**, com saída 0 |
| Roda `iniciar` numa `git worktree` | a pasta original perde a ligação com o ambiente dela |
| Edita um plano, não salva, e vai ao branch antigo | a edição se perde. O git a troca sem guardar cópia |

Cada apagado desses chega à pasta do Beto no `receber` seguinte dele. O que foi salvo um dia continua no histórico do ambiente, e volta por lá.

A primeira situação é a de todo projeto que tinha o ambiente junto do código e o tirou: os branches antigos guardam a cópia, e cada ida e volta esvazia a pasta.

## Alternativas medidas e deixadas

- **Só trazer de volta o que o git do código já teve.** Era o desenho da fila. Não pega o `git clean -fdx` nem a worktree num projeto que nasceu com o ambiente à parte: ali o código nunca teve os arquivos, e a exclusão iria ao servidor.
- **O `sparse-checkout` do git, para o código não tocar nesses caminhos.** Testado no git 2.43: protege a ida ao branch antigo, e na volta o git apaga os arquivos do mesmo jeito.
- **Uma configuração do git que recuse a troca.** Não existe: o `--no-overwrite-ignore` é só opção de comando, e o git não tem gancho que rode antes de trocar de branch.
- **Avisar e não trazer.** A pessoa ficaria com a pasta vazia e um comando a mais para rodar. O que o prumo pode fazer sozinho não vira instrução.
- **Comparar a cópia do código, o salvo e a pasta com o `git merge-file`.** Foi a primeira versão da D5. O juiz provou que ela segura a segunda edição na mesma linha (`[em-andamento]` para `[concluida]`) de quem ainda não tirou a cópia do código.
- **O gancho devolver tudo o que falta na pasta.** Também foi a primeira versão. O juiz provou que, a cada `git checkout -b`, ela traria de volta o plano que a pessoa acabou de renomear e ainda não salvou.
- **Barrar o envio que apaga muitos arquivos.** Pede um número que ninguém sabe escolher, e um plano só já é perda.
- **Levar os ganchos do git para fora da pasta do projeto.** Eles somem junto quando o branch antigo também os guarda. Muda o `core.hooksPath` de quem já instalou, e cabe na F2 da guarda, que protege os arquivos da própria trava.

## Fora de escopo

- A edição que não foi salva e que o git trocou: nenhum comando a alcança. A documentação diz como evitar.
- O `ambiente enviar --so`, que as frentes usam: ele não olha a pasta.
- Trazer do histórico por comando próprio: a receita de dois comandos do git entra na documentação, com teste.
- Mudar a trava para vigiar `git checkout`.

## Decisões

- **D1. O arquivo salvo que não está na pasta volta.** O `salvar`, o `receber` e o `iniciar` começam por aí, antes de ler o `kit.json`, que também pode ter sumido. Nada é escrito por cima do que existe. A tela diz quantos voltaram, quais, e o comando para apagar de vez. Vale também com uma junção por terminar: o arquivo marcado que falta volta com as marcas, e a falta nunca a resolve.
- **D2. Apagar é um pedido: `ambiente salvar --apagar <arquivo ou pasta>`.** Tira da pasta e do ambiente num salvar só. Recusa, sem mexer em nada, o que não está no ambiente e o que tem mudança por salvar: salvar antes deixa a cópia no histórico. Com uma junção por terminar, só sai o arquivo que ela marcou, que fica resolvido como apagado; sem outro por resolver, a junção termina ali. O marcado que veio do git do código, pela D5, não sai.
- **D3. Trocar o nome não é apagar.** O arquivo que falta e tem o mesmo conteúdo num arquivo novo mudou de nome quando o git do código não guarda aquele caminho, no índice nem em branch nenhum (a conta da D5, item 1): o antigo sai com um `salvar` comum. Se o código o guarda, o sumiço pode ser dele: o arquivo volta, e a tela diz que há um novo com o mesmo conteúdo e dá o `ambiente salvar --apagar <nome antigo>`, para quem trocou o nome. Arquivo vazio não conta como troca de nome.
- **D4. O que o próprio prumo apaga não volta.** A `atualizar`, quando tira uma peça, e o `frentes.sh prompts`, quando tira o prompt de uma frente que não existe mais, dizem isso ao ambiente. Aqui vale só o que está no ambiente, mesmo editado: a peça tirada já foi para o backup. As mensagens do kit que mandam apagar um arquivo do ambiente passam a dizer o `--apagar`.
- **D5. O que veio do git do código fica de fora.** Vale para o arquivo em que a pasta difere do salvo, e para o que o ambiente não tem. Nas comparações, o salvo entra como o git do código o gravaria naquele caminho: com o fim de linha dele, sem os filtros. São duas perguntas, nesta ordem:
  1. **É cópia do código?** É, quando o conteúdo da pasta é igual a uma versão que o git do código guarda desse mesmo caminho, em qualquer branch, esteja ele rastreado ou não. Fica de fora. A exceção é o branch que foi além: na história do branch de agora, a versão salva aparece antes da que está na pasta. É o caso de quem commita o plano no código e só depois salva, e esse entra. A versão da pasta e a salva entram na conta como o git do código as gravaria; se ele não tem essa e tem a dos bytes como estão (o arquivo guardado com fim de linha do Windows), vale a dos bytes.
  2. **É edição num arquivo que o código ainda rastreia?** Entra, quantas vezes for editado, quando a cópia do código tem o conteúdo salvo (editar um é editar o outro), ou quando é a anotada. O ambiente anota, onde a pasta está igual ao salvo, ao fim de cada `iniciar`, `salvar`, `receber` e `enviar`, duas coisas: o blob do índice do código e a hora em que o git do código viu o arquivo na pasta (o `mtime` da entrada, do `git ls-files --debug`). Quando o git escreve a cópia de novo (troca de branch, `reset --hard`, `checkout` do arquivo), a hora muda; quando a pessoa edita, não muda. Com outra cópia, outra hora, sem anotação ou sem a hora lida, a edição fica de fora. A hora zerada, que o `git reset` depois de um `add` e o autostash deixam, é hora que não se lê: não há anotação. A tela dá então, na ordem de quem decide, o `--da-pasta` (ou apagar o arquivo e rodar o `receber`) e depois o `git rm -f --cached` pronto, que, no branch da pessoa e com um commit, evita a repetição; o `-f` é porque o git recusa sem ele o que tem no índice uma versão diferente. O que o ambiente não tem também fica.
  **O recusado continua de fora até a pessoa decidir.** A edição que o `salvar` deixa de fora por uma dessas duas perguntas leva uma marca na mesma anotação, no lugar do blob e da hora. A marca continua depois de a cópia sair do git do código, e cai quando a pasta volta a ser igual ao salvo ou com o `--da-pasta`. O que a troca de branch tirou da pasta o `post-checkout` anota em `prumo/saiu`: o arquivo que volta não herda a marca.
  Todo o resto é salvo como sempre. O que falta na pasta, e o código rastreia, não volta nem é gravado como apagado; o que mudou de nome (D3) sai.
  Entrar no ambiente não passa por aqui: o primeiro `iniciar` salva tudo, e o grupo de arquivos que passa a ir à parte é posto no índice do ambiente na hora em que a escolha muda. O mesmo com o `kit.json` quando o instalar muda o destino de um grupo. Terminar uma junção passa pelas duas perguntas: o arquivo marcado igual a uma versão que o git do código guarda, em qualquer branch, ou mexido em cima de outra cópia, não termina a junção nem sai pelo `--apagar`, e a tela manda voltar ao branch da pessoa. O marcado igual à versão daqui ou à do servidor é um dos lados escolhido, e entra, a não ser que seja igual à cópia que o git do código tem ali.
  A pessoa decide por último: `ambiente salvar --da-pasta <arquivo ou pasta>` diz que a versão certa é a da pasta. Do arquivo que o ambiente não tem, a tela diz isso e oferece só o `--da-pasta`. Todo comando pronto só leva os nomes que a tela mostra como são; com outro, sai a forma `<arquivo ou pasta>`.
  **Entre o `kit.json` do código e o do ambiente, vale o mais novo.** Ele diz o que vai à parte, e todo comando que pergunta isso (`salvar`, `receber`, `iniciar`, `instalar`, `atualizar` e a lista de caminhos do ambiente) decide assim: (1) sem `kit.json` na pasta, vale o salvo, esteja ou não na lista; (2) se o da pasta não é cópia do código, pelos itens 1 e 2 (a exceção do branch que foi além vale para ele), vale o da pasta; (3) se é cópia, vale o da pasta quando a lista desta máquina já não tem o caminho dele, ou quando ele diz que a spec é do projeto e a história do branch mostra que é mais novo que o salvo, porque o código tinha deixado de guardar o `kit.json` e voltou a guardar. Nos outros casos vale o salvo. O `kit.json` que devolve a spec ao projeto a tira da lista desta cópia. O `--da-pasta` e o `--apagar` de um `kit.json` de fora que tiraria a spec do ambiente recusam, e a tela manda voltar ao branch da pessoa ou, se a equipe mudou o que vai à parte, rodar o `instalar --destino <grupo>=<destino>`. Quando o da pasta veio do código, a escolha feita no `instalar` parte do salvo e troca só os destinos e o resumo.
  **O que chega de um grupo que saiu da lista** por aqui não ser mais à parte é recusado com a saída: os quatro comandos que o recebem (`instalar --destino <grupo>=aparte`, `ambiente receber`, `ambiente enviar` e `instalar` de volta ao destino daqui), resolvendo antes de seguir o que o `receber` marcar. O `enviar` leva o que foi salvo do grupo enquanto ele ainda está na lista. Com qualquer outra recusa no meio, fica a de sempre.
  **Sem `kit.json` na pasta, porque o código deixou de guardá-lo,** a lista se completa pelo salvo no ambiente, e o que falta volta à pasta; num branch sem passo nenhum dele na história, ela não muda.
  **O `kit.json` recusado que deixa a spec no ambiente** tem o `--da-pasta` dito na tela; o que a tira, não.
- **D6. O ambiente obedece a uma pasta só.** Numa worktree ou numa cópia feita com `cp -R`, o `salvar`, o `receber`, o `enviar` e o `iniciar` da worktree recusam, dizem qual é a pasta e como se faz uma segunda cópia (`git clone` e `ambiente clonar`). O `estado`, o `enviar --so` e o `receber --so-busca` seguem. A pasta que mudou de lugar segue como hoje.
- **D7. Um gancho devolve na hora o que aquele comando tirou, e mais nada.** O `post-checkout` e o `post-merge` do kit, no git do código, trazem de volta, no mesmo comando que os tirou, os arquivos que o commit de antes rastreava e o de agora não (`git diff --name-only --no-renames --diff-filter=D`), com o `checkout-index`, que só cria o que falta. Não há conta de troca de nome: o que o git do código tira é caminho que ele guarda (D3). Só com git e `sh`, sem rede e sem Python; o git do ambiente roda sem o monitor de arquivos (`core.fsmonitor`) e sem as variáveis do git do projeto, na lista do `git rev-parse --local-env-vars`. Nunca escrevem por cima nem fazem o comando da pessoa falhar; quando algum dos tirados, que o ambiente tem, não volta, uma linha diz quantos e manda rodar o `ambiente receber`. Valem para quem ligou a trava do git; os outros têm a D1.
- **D8. O que sai do servidor aparece primeiro.** O `enviar` abre com a lista do que vai ser apagado lá, inteira, com a pasta no lugar dos arquivos quando ela sai toda. O `receber` diz o que o outro apagou.
- **D9. O `instalar` e o `atualizar --aplicar` devolvem antes de escrever.** Num projeto ligado a um ambiente, o que falta na pasta volta antes de qualquer pergunta ou arquivo novo. O `atualizar` sem `--aplicar` e o `instalar --simular`, que prometem não mudar nada, dizem o que falta e mandam rodar o `receber`. Na worktree, os dois recusam antes de escrever, como na D6.

## Histórias

### US-3200 — O que o git tirou da pasta volta sozinho

Como quem troca de branch várias vezes por dia, quero os planos e as regras no lugar, para o assistente não ficar sem eles.

#### AC-3200 — A ida a um branch antigo e a volta

- **Dado** o ambiente todo à parte, a trava do git ligada, e um branch do código que ainda guarda a cópia antiga
- **Quando** a Ana roda `git checkout` para ele e depois para o branch dela
- **Então** ao fim do segundo comando os arquivos estão na pasta, com o conteúdo salvo e a permissão de execução
- **E** uma linha diz quantos voltaram
- **E** vale o mesmo no `git switch` e no `git pull` que tira a cópia do código
- **E** o plano que a Ana renomeou e ainda não salvou não volta com o nome antigo num `git checkout -b`; na ida ao branch antigo e na volta, o nome antigo volta, e o `salvar` seguinte diz o `--apagar`
- **E** o arquivo que não dá para devolver não impede os outros, e uma linha diz quantos faltaram e manda rodar o `receber`
- **E** num projeto sem ambiente à parte, ou numa worktree, os dois ganchos não escrevem, não imprimem e saem 0

#### AC-3201 — Sem o gancho, o receber e o salvar trazem de volta

- **Dado** a pasta esvaziada por `git clean -fdx`, por `git reset --hard` ou por uma troca de branch sem a trava ligada, com o `kit.json` também fora
- **Quando** a Ana roda `receber` ou `salvar`
- **Então** tudo volta, o comando sai 0, nada é gravado como apagado, e a tela diz quantos voltaram e como apagar de vez
- **E** o arquivo que ela editou e não salvou fica como está
- **E** onde há outra coisa no caminho (uma pasta com o nome do arquivo, um link para fora), nada é escrito ali: a tela diz qual, e os outros voltam

#### AC-3202 — O estado diz o que sumiu

- **Dado** arquivos salvos que não estão na pasta
- **Quando** a Ana roda `estado`
- **Então** ele diz quantos faltam, sem contá-los como mudança por salvar, e o próximo passo é o `receber`

### US-3201 — Apagar é um pedido

Como quem organiza os planos, quero apagar um arquivo de vez com um comando, para a falta por acidente nunca virar exclusão.

#### AC-3203 — Apagar de vez

- **Dado** um arquivo salvo, na pasta ou já fora dela
- **Quando** a Ana roda `ambiente salvar --apagar docs/plans/x.md`
- **Então** ele sai da pasta e do ambiente num commit só, e o `enviar` o tira do servidor
- **E** uma pasta vale por tudo o que há nela
- **E** o caminho que não está no ambiente, ou que tem mudança por salvar, recusa com saída 1 e nada muda
- **E** com uma junção por terminar, o `salvar --apagar` de um arquivo marcado o tira e, sem outro por resolver, a fecha sem ele; o de um arquivo que ela não marcou recusa
- **E** o arquivo marcado que só sumiu da pasta volta com as marcas, e a junção continua por terminar

#### AC-3204 — Trocar o nome continua sendo um salvar

- **Dado** um arquivo salvo, que o git do código nunca guardou, e que mudou de nome ou de pasta com o mesmo conteúdo
- **Quando** a Ana roda `salvar`
- **Então** o nome antigo sai, o novo entra, e nada volta
- **E** quando o código guarda o nome antigo, ele volta, e a tela diz que há um arquivo novo com o mesmo conteúdo e dá o `salvar --apagar`: o plano copiado de modelo, sem mudar nada, não tira o original do servidor

#### AC-3205 — A peça que a atualização tirou não volta

- **Dado** um projeto com o ambiente à parte e uma peça que a versão nova do kit não tem mais
- **Quando** a Ana roda `atualizar --aplicar` e depois `ambiente salvar`
- **Então** a peça continua fora, e o commit do ambiente registra a saída dela

### US-3202 — A versão velha do código não entra no ambiente

Como quem trabalha com duas pessoas no mesmo plano, quero que o branch antigo de um não desfaça o trabalho do outro.

#### AC-3206 — Salvar dentro do branch antigo

- **Dado** um branch do código que guarda a cópia antiga, e o ambiente com versão mais nova
- **Quando** a Ana roda `salvar` e `enviar` nele, tendo mexido ou não na cópia
- **Então** o servidor continua com a versão nova, o `salvar` diz quais arquivos ficaram de fora e por quê, e o `enviar` não os conta como mudança por salvar
- **E** o plano que mudou de nome no ambiente não volta com o nome antigo
- **E** se ela tira a cópia do git do código dentro desse branch, a versão velha continua de fora
- **E** a cópia velha editada fica de fora também quando a cópia já saiu do código, e não termina uma junção
- **E** o `kit.json` desse branch não muda quais grupos vão à parte, em nenhum comando
- **E** o que o `salvar` recusou continua de fora depois de a cópia sair do git do código, até o `--da-pasta` ou a pasta voltar a ser igual ao salvo
- **E** o arquivo que esse branch não guarda é salvo como sempre

#### AC-3207 — Receber dentro do branch antigo

- **Dado** o mesmo branch, e uma mudança do Beto num desses arquivos
- **Quando** a Ana roda `receber`
- **Então** nada muda na pasta, a saída é 3, e a mensagem diz que o branch guarda uma cópia do código e o que fazer: voltar ao branch dela, ou o `salvar --da-pasta` se a versão certa é a da pasta
- **E** se a versão velha ficou na pasta depois que o código deixou de guardá-la, a mensagem manda apagar o arquivo e rodar o `receber`; do arquivo que o ambiente não tem, ela diz isso e oferece só o `--da-pasta`

#### AC-3208 — Quem ainda não tirou a cópia do código continua salvando

- **Dado** um projeto que acabou de escolher o ambiente à parte, com a cópia ainda no git do código
- **Quando** a Ana edita a mesma linha e salva três vezes seguidas
- **Então** as três vão ao ambiente
- **E** trocar de branch onde a cópia é a mesma, e editar, entra; a cópia igual ao salvo, regravada pelo git e depois editada, entra; depois de um `git reset --hard`, a edição em cima da cópia fica de fora
- **E** resolver as marcas de uma junção no branch dela termina a junção
- **E** com fim de linha do Windows (`core.autocrlf` ou `* text=auto`), editar, commitar no código e salvar entra, só o modo mudado entra, e o que é igual ao salvo não aparece como mudança
- **E** o grupo de arquivos que passa a ir à parte pelo `atualizar --escolhas` entra no `salvar` seguinte, com a cópia ainda no código
- **E** o plano que ela commitou no código antes de salvar também entra; se o ambiente já tinha uma versão que o código não tem, ele fica de fora com o motivo na tela, e o `salvar --da-pasta` o leva

### US-3203 — O ambiente obedece a uma pasta só

Como quem usa agentes em pastas separadas, quero que um deles não apague os planos de todos.

#### AC-3209 — Na worktree e na cópia, o ambiente recusa

- **Dado** uma `git worktree` do projeto, ou uma cópia dele com `cp -R`
- **Quando** alguém roda ali `salvar`, `receber` ou `enviar`, ou `iniciar` na worktree
- **Então** a saída é 1, nada muda no ambiente, na pasta nem na ligação da pasta original, e a mensagem diz qual é a pasta do ambiente e como se faz uma segunda cópia
- **E** o `estado` diz a mesma coisa num alerta, e o `enviar --so` e o `receber --so-busca` seguem funcionando

### US-3206 — Instalar e atualizar não passam por cima da equipe

Como quem reinstala para consertar uma pasta vazia, quero que o prumo devolva o que é da equipe, e não que comece do zero.

#### AC-3212 — O instalar e o atualizar numa pasta esvaziada

- **Dado** um projeto ligado ao ambiente da equipe, com a pasta esvaziada pela troca de branch, e o `kit.json` também fora
- **Quando** a Ana roda `instalar` ou `atualizar --aplicar`, e depois `salvar` e `enviar`
- **Então** o que faltava volta antes da primeira pergunta, e no servidor o `CLAUDE.md`, os planos e o `kit.json` continuam os da equipe
- **E** o `atualizar` sem `--aplicar` não escreve nada e manda rodar o `receber`

#### AC-3213 — O que o próprio prumo apaga não volta

- **Dado** um plano no ambiente à parte que perdeu uma frente
- **Quando** a Ana roda `frentes.sh prompts` e depois `salvar`
- **Então** o prompt da frente que saiu continua fora, e o `prompts --conferir` passa

### US-3204 — Quem envia e quem recebe veem o que sai

#### AC-3210 — O que sai do servidor aparece primeiro

- **Dado** um salvar que apagou arquivos
- **Quando** a Ana roda `enviar`, e o Beto, `receber`
- **Então** a saída do `enviar` começa pela lista do que sai do servidor, inteira, e só depois vem o resto
- **E** a saída do `receber` do Beto diz o que foi apagado por quem enviou

### US-3205 — Quem já perdeu acha o caminho de volta

#### AC-3211 — A receita da documentação funciona

- **Dado** um plano apagado no servidor por uma versão anterior
- **Quando** a Ana segue a receita de "Problemas conhecidos"
- **Então** o arquivo volta à pasta e, com `salvar` e `enviar`, ao servidor
- **E** o texto diz como não perder a edição por salvar: `salvar` antes de trocar de branch

## Suposições

- Apagar arquivo do ambiente é raro: plano se arquiva pelo status, e não se apaga. O passo a mais do `--apagar` custa pouco perto da perda que evita.
- Quem usa a 1.9.0 ao lado de quem usa a 1.9.1 ainda pode mandar uma exclusão ao servidor. O `receber` da 1.9.1 mostra, e a receita traz de volta.

## Limites declarados

- Com a spec no projeto, o `kit.json` não é do ambiente, e vale o do branch.
- A edição por salvar que o git troca ao ir a um branch antigo se perde. `salvar` antes, ou `git checkout --no-overwrite-ignore`, evita.
- No branch antigo, a pasta fica com as regras e os planos antigos: são arquivos do código naquele branch, e o prumo não mexe neles.
- Se o branch antigo também guarda estes dois ganchos, eles somem com o resto, e quem devolve é o `receber` ou o `salvar`.
- Entre a pasta esvaziada e a volta dos arquivos, as travas não estão lá.
- Com a cópia ainda no código, depois de um `stash pop`, de um `pull` com autostash, de um `git add` desfeito ou de uma ferramenta que esconde e devolve as mudanças antes do commit, cada edição pede o `--da-pasta`. Tirar a cópia do código evita a repetição, e o que já foi recusado continua de fora até a pessoa decidir.
- `git restore --source=<commit> <arquivo>`, `git checkout-index -f` e ferramenta que fixa a hora dos arquivos põem a cópia do código na pasta sem o prumo perceber; editada depois, ela entra.
- Com `ident`, `working-tree-encoding` ou filtro (LFS) nos arquivos do ambiente, a edição commitada no código antes do `salvar` pede o `--da-pasta`.
- Editar em cima da cópia do código (num branch antigo, ou depois de um `reset --hard`) e tirá-la do git do código antes de qualquer `salvar` leva a edição feita sobre a versão velha. O mesmo pelo `git stash`: depois de um `stash pop` com conflito, a cópia velha editada entra quando a pessoa a tira do git do código e o stash deixa de existir, sem um `salvar` no meio. O `enviar` lista o que vai, e a versão anterior está no histórico do ambiente.
- Com a spec de volta ao projeto, o servidor do ambiente ainda guarda a antiga, e quem chega não consegue o `ambiente clonar` enquanto ela estiver lá. Nesse caso, não siga o `git rm` que a tela do `ambiente clonar` dá: ele tiraria a spec do projeto.
- Quando a equipe devolve a spec ao projeto, a mudança de spec salva só no ambiente fica no histórico dele, e a não salva é trocada pela do código no `git pull`: receba e salve antes.
- Sem o gancho, o arquivo recusado que some e é recriado à mão pede o `--da-pasta` uma vez.
- Se você devolver a spec ao projeto com a junção por terminar, rode `ambiente receber --desistir` e refaça os quatro comandos que a tela deu.
- Com a spec devolvida ao projeto, não rode o `ambiente iniciar` num branch de antes do ambiente. Se rodou e o git não deixa voltar ao seu branch, tire a pasta `spec/` dali.
- Trocar o nome de um arquivo que o git do código já guardou, em qualquer branch, não vale num `salvar` comum: o antigo volta, e quem trocou o nome roda o `salvar --apagar` que a tela dá.
- Se a pasta dona mudou de nome, uma cópia antiga dela feita com `cp -R` pode assumir o lugar e enviar a versão velha.
- O arquivo que volta a ser, inteiro, igual a uma versão que o código guarda pede o `--da-pasta`: pela pasta, não dá para saber se foi a pessoa ou o git que o deixou assim. Pede também, uma vez, quem ainda tem a cópia no código, salva no ambiente, edita, commita no código e só depois salva.
- A cópia de um branch que já foi apagado só é reconhecida enquanto o git do código se lembra dela (o reflog).
- Depois de um `git stash -a`, trazer os arquivos de volta faz o `git stash pop` recusar os que já existem.
- Arquivo que mudou de nome e de conteúdo ao mesmo tempo volta com o nome antigo; a tela diz o `--apagar`.

## Perguntas em aberto

- Nenhuma.

## Grafo de execução

```plano
limite: 2
devs: 1
justificativa: o gancho (T-3204) não divide arquivo com a primeira e corre ao lado dela; as outras escrevem no salvar e no receber, e vão em fila

### T-3200 — O que sumiu da pasta volta, e apagar é um pedido [concluida]
- refs: AC-3201, AC-3202, AC-3203, AC-3204
- depende: -
- escreve: ambiente.py, instalador/ambiente/clonar.py, instalador/ambiente/local.py, instalador/ambiente/pasta.py, instalador/ambiente/troca.py, tests/ambiente-chegada.test.py, tests/ambiente-comando.test.py, tests/ambiente-dois-devs.test.py, tests/ambiente-juncao-perdas.test.py, tests/ambiente-local.test.py, tests/ambiente-ponte.test.py, tests/ambiente-some-da-pasta.test.py, tests/ambiente-uma-vez.test.py
- possui: -
- le: -
- contexto: D1, D2 e D3. Nasce o `instalador/ambiente/pasta.py`, dono de "o que a pasta tem de diferente do que está salvo": `olhar(gitdir, projeto)` devolve novos, mudados, sumidos, renomeados e pastas com git próprio, e substitui o `_arquivos` do local.py (chamado também em clonar.py:420) e o `_sem_salvar` do troca.py, que saem. `repor(gitdir, projeto)` devolve à pasta os sumidos com `git checkout-index -z --stdin`, sem `-f`, e o caminho bloqueado não impede os outros; volta com a lista do que voltou e a do que não deu, marcados de uma junção pendente incluídos. `apagar(gitdir, projeto, caminhos)` tira do índice e da pasta. O `--apagar` com uma junção por terminar só leva o que ela marcou: tira do índice e da pasta e o risca dos marcados em `prumo/juncao`; fora dela, o commit leva só os caminhos pedidos (`_commit(..., *so)`, local.py:185). A junção não termina com marcado fora da pasta. Os sumidos contam no `_barrado_por_sujo`, para o `enviar`, que não repõe, não juntar com a pasta vazia; no `estado` aparecem à parte, e não contam como mudança por salvar nem no `_aviso`. Renomeado: o blob do sumido é igual ao `git hash-object` de um novo, e não é o do arquivo vazio. O `salvar`, o `iniciar` de quem já tem ambiente e o `_receber` chamam `repor` antes de ler o kit.json. Os testes que hoje apagam com `os.remove` e salvam (o `Dev.apagar` do ambiente-dois-devs, e os que o usam) passam ao `salvar --apagar`. Os cenários s2, s4, s6 e s7 do provas/medir.py viram os primeiros casos do teste novo
- prova: ANTES, no provas/medir.py com a 1.9.0, o s2 termina com o plano fora da pasta, e o s4 e o s7, fora do servidor; DEPOIS, o plano está nos dois lugares. Reprovam a versão que grava a falta, a que escreve por cima da edição por salvar e a que para no primeiro caminho bloqueado
- verifica: ! grep -rqE '_arquivos\(gitdir|def _sem_salvar' instalador/ambiente && grep -qF 'o caminho bloqueado não impede os outros de voltar' tests/ambiente-some-da-pasta.test.py && grep -qF 'a edição por salvar fica como está' tests/ambiente-some-da-pasta.test.py && grep -qF 'apagar de vez num commit só' tests/ambiente-some-da-pasta.test.py && sh testar.sh tests/ambiente-some-da-pasta.test.py tests/ambiente-local.test.py tests/ambiente-clonar.test.py tests/ambiente-troca.test.py tests/ambiente-dois-devs.test.py tests/ambiente-chegada.test.py tests/ambiente-juncao.test.py tests/ambiente-juncao-perdas.test.py tests/ambiente-uma-vez.test.py tests/ambiente-ponte.test.py tests/ambiente-comando.test.py tests/ambiente-assistente.test.py tests/instalar-equipe.test.py tests/arquitetura.test.py
- executor: pleno
- decidir: pergunta: conferir os caminhos bloqueados antes, pelo disco | tentar um a um e ler a recusa do git, para o `repor` não parar no primeiro

### T-3201 — O que veio do git do código fica de fora [concluida]
- refs: AC-3206, AC-3207, AC-3208
- depende: T-3200
- escreve: ambiente.py, instalador/ambiente/contrato.py, instalador/ambiente/local.py, instalador/ambiente/pasta.py, instalador/ambiente/sobreposto.py, instalador/ambiente/troca.py, instalador/tela/escolhas.py, tests/ambiente-some-da-pasta.test.py
- possui: -
- le: -
- contexto: D5. A conta é uma função do pasta.py que recebe os caminhos em que a pasta difere do salvo e devolve os que ficam de fora, cada um com o motivo; no `olhar`, o grupo se chama `do_codigo`. As versões que o código guarda são as do índice dele (`git ls-files -s -z -- <caminhos>`) e as do `git log --all --reflog HEAD --full-history -m --raw -z --no-abbrev --no-renames --format= -- <caminhos>`, com o blob velho e o novo de cada linha. A exceção lê a mesma saída só a partir do HEAD, e vale quando a primeira aparição da versão salva é anterior à primeira da que está na pasta. O blob da pasta sai do `git hash-object --path` do código; no link, do texto do `readlink`, porque o `hash-object` o segue. No arquivo não rastreado, o `log` só roda quando o `cat-file --batch-check` do código conhece o blob (com GIT_NO_LAZY_FETCH=1): no dia a dia, nada muda no tempo do `salvar`. A anotação é o arquivo `prumo/no-codigo` do git-dir (o nome vai ao contrato.py), com `<blob><TAB><caminho>` terminado em NUL, refeita no fim do `iniciar`, do `regravar`, do `salvar` e do `receber`, com qualquer saída (num `finally`): pasta igual ao salvo, o blob de agora; diferente, a linha que tinha; não rastreado pelo código, sem linha. O `regravar` do sobreposto.py lê o `prumo.projeto` do git-dir, sem mudar a assinatura; sem essa chave (o clonar.py o chama antes de gravá-la), ou com a pasta dela ausente, não anota nem falha. O `repor` pula o sumido que o código rastreia. Quem põe no índice do ambiente os arquivos do grupo que entra é o `criar` do sobreposto.py e o `regravar_ambiente` do escolhas.py, só quando o `prumo/caminhos` já existia e ganhou linha; no `regravar` não, porque o clonar.py:419 o chama e quebraria. Por isso o `estado` e o `por_enviar` contam o índice diferente do HEAD como por salvar. No `_concluir` do local.py, os marcados entram como estão na pasta, sem a conta: de fora, as marcas de conflito iriam ao commit. O marcado que o código rastreia neste branch, e que está igual à cópia do índice dele, não fecha a junção: o `salvar` recusa, a não ser com o `--da-pasta`, e manda voltar ao branch. O `salvar --da-pasta` usa a leitura de caminhos do `--apagar`, salva o que está na pasta e anota o blob de agora. O `salvar`, o `estado` e o aviso do `enviar` não contam o `do_codigo` como mudança por salvar e o mostram com o motivo; o `_barrado_por_sujo` ganha a mensagem própria; o `estado` não grava a anotação. A mensagem tem uma resposta por caso: o código ainda guarda o arquivo neste branch (num branch antigo está certo assim, e os do ambiente voltam quando você sair dele); o código não o guarda mais (apague o arquivo e rode o `receber`); a versão certa é a da pasta (o `--da-pasta`, pronto para copiar)
- prova: ANTES, o s3 do provas/medir.py deixa a versão velha no servidor; DEPOIS, a nova. Reprovam a versão que segura todo arquivo rastreado (as três edições na mesma linha), a que só segura a cópia pura (a cópia antiga editada), a que só olha o índice do código (a cópia tirada dentro do branch antigo) e a que esquece o que mudou de nome
- verifica: grep -qF 'a cópia antiga editada também fica de fora' tests/ambiente-some-da-pasta.test.py && grep -qF 'três edições da mesma linha, com a cópia ainda no código, vão as três' tests/ambiente-some-da-pasta.test.py && grep -qF 'o plano que mudou de nome não volta com o nome antigo' tests/ambiente-some-da-pasta.test.py && grep -qF 'o grupo que passa a ir à parte entra com a cópia ainda no código' tests/ambiente-some-da-pasta.test.py && grep -qF 'a junção resolvida com um texto que o código já teve entra inteira' tests/ambiente-some-da-pasta.test.py && grep -qF 'tirar a cópia no branch antigo não leva a versão velha' tests/ambiente-some-da-pasta.test.py && grep -qF 'o salvar --da-pasta leva o que ficou de fora' tests/ambiente-some-da-pasta.test.py && grep -qF 'o plano commitado no código antes de salvar entra' tests/ambiente-some-da-pasta.test.py && grep -qF 'o arquivo novo igual a outro do código entra' tests/ambiente-some-da-pasta.test.py && grep -qF 'a junção pendente não se fecha dentro do branch antigo' tests/ambiente-some-da-pasta.test.py && grep -qF 'o que falta e o código rastreia não volta nem sai' tests/ambiente-some-da-pasta.test.py && sh testar.sh tests/ambiente-some-da-pasta.test.py tests/ambiente-clonar.test.py tests/ambiente-juncao.test.py tests/ambiente-local.test.py tests/ambiente-troca.test.py tests/ambiente-dois-devs.test.py tests/ambiente-sobreposto.test.py tests/ambiente-contrato.test.py tests/instalar-equipe.test.py tests/atualizar-ambiente.test.py
- executor: pleno
- decidir: pergunta: dar os caminhos ao `git log` pelo `--stdin` | em blocos, para que muitos arquivos de uma vez não estourem a linha de comando

### T-3202 — O ambiente obedece a uma pasta só [concluida]
- refs: AC-3209
- depende: T-3201
- escreve: instalador/ambiente/local.py, instalador/ambiente/sobreposto.py, instalador/ambiente/troca.py, tests/ambiente-some-da-pasta.test.py, tests/ambiente-sobreposto.test.py
- possui: -
- le: -
- contexto: D6. O `_outro_dono` do sobreposto.py já responde se o ambiente é de outra pasta que ainda existe e aponta para ele: vira público e ganha o caso da worktree, em que as duas pastas leem o mesmo `.git/config`. A recusa vem antes de tudo o que escreve (o `repor`, o `J.pendente`, o `_completar_lista` e o `S.criar`), e vale também no `receber --desistir`. É uma só, em sobreposto.py, chamada pelo `salvar`, pelo `iniciar` (só na worktree: a cópia com `cp -R` segue criando o ambiente dela, como hoje) e, no troca.py, pelo receber e pelo enviar inteiros. O `estado` mostra o alerta no lugar do que manda rodar `iniciar`, que hoje serve à pasta que mudou de lugar e continua para ela
- prova: ANTES, no s9 do provas/medir.py, `salvar` e `enviar` saem 0 e o servidor fica sem nenhum plano, e o `iniciar` troca a ligação da pasta original; DEPOIS, saem 1 e nada muda. Reprova a versão que também recusa a pasta que só mudou de lugar
- verifica: grep -qF 'a pasta que mudou de lugar continua salvando' tests/ambiente-some-da-pasta.test.py && grep -qF 'na worktree o salvar recusa e nada muda' tests/ambiente-some-da-pasta.test.py && sh testar.sh tests/ambiente-some-da-pasta.test.py tests/ambiente-sobreposto.test.py tests/ambiente-local.test.py tests/ambiente-enviar-so.test.py tests/ambiente-aparte-inteiro.test.py
- executor: mecanico
- decidir: -

### T-3203 — O instalar e o atualizar devolvem antes de escrever [concluida]
- refs: AC-3205, AC-3212
- depende: T-3202
- motivo_depende: os dois comandos chamam o repor e a recusa da worktree, que a T-3202 fecha
- escreve: atualizar.py, instalador/tela/escolhas.py, instalar.py, tests/atualizar-ambiente.test.py, tests/instalar-equipe.test.py
- possui: -
- le: -
- contexto: D4 e D9. Nos dois comandos, a primeira coisa depois de achar o projeto é: com o ambiente ligado, a recusa da T-3202 na worktree e, fora dela, o `repor` do pasta.py, antes de ler o kit.json e da primeira pergunta; no `atualizar` sem `--aplicar` e no `instalar --simular` (instalar.py:740), só a mensagem. No atualizar.py, os itens que saíram com o estado `retirada` ou `apagada` vão ao `regravar_ambiente` (instalador/tela/escolhas.py:209), que passa ao `apagar` do pasta.py só os que estão no índice do ambiente, mesmo editados; sem ambiente ligado, nada muda
- prova: ANTES, `instalar --ambiente aparte --runtimes claude --recomendado` na pasta esvaziada, com `salvar` e `enviar`, tira o CLAUDE.md e o plano do servidor; DEPOIS, eles e o kit.json são os da equipe. Reprovam a versão que só devolve no fim e a que recusa a lista inteira por causa de uma peça que é do código
- verifica: grep -qF 'instalar na pasta esvaziada mantém o ambiente da equipe no servidor' tests/instalar-equipe.test.py && grep -qF 'a peça aposentada continua fora depois do salvar' tests/atualizar-ambiente.test.py && grep -qF 'o atualizar sem aplicar só avisa' tests/atualizar-ambiente.test.py && sh testar.sh tests/instalar-equipe.test.py tests/atualizar-ambiente.test.py tests/atualizar.test.py tests/instalacao.test.sh
- executor: mecanico
- decidir: -

### T-3204 — O gancho devolve na hora [concluida]
- refs: AC-3200
- depende: -
- escreve: maquina.json, pecas/claude/hooks/aviso-travas.py, pecas/claude/hooks/aviso-travas.test.py, pecas/hooks/post-checkout, pecas/hooks/post-merge, tests/gancho-devolve.test.py, tests/manifesto.test.py
- possui: -
- le: -
- contexto: D7. O `post-checkout` lê `git config --local --get prumo.ambiente`; sai 0 sem ambiente, sem o HEAD dele, com o terceiro argumento 0 (troca de arquivo, e não de branch) ou quando o `prumo.projeto` do ambiente não é a raiz desta pasta. Limpa GIT_DIR, GIT_WORK_TREE, GIT_INDEX_FILE e GIT_PREFIX, e manda `git -c core.quotePath=true diff --name-only --no-renames --diff-filter=D "$1" "$2" --`, um nome por linha, para `git --git-dir --work-tree checkout-index -q --stdin`, que não escreve por cima nem cria o que o ambiente não tem. Antes, um `grep -vxF` tira da lista o que só mudou de nome (D3): o sumido com o conteúdo de um arquivo novo. Se o `checkout-index` para no meio (a pasta `docs` virou um link), a devolução fica parcial, e o `receber` completa. A contagem é a diferença do `diff-files --diff-filter=D` antes e depois; a linha sai no stderr, e a saída é sempre 0. O `post-merge` chama o mesmo código com `ORIG_HEAD HEAD 1`. As duas peças entram no maquina.json como o `post-rewrite` (:503), e no `GANCHOS` do aviso-travas.py (:29). A bancada do experimento está em provas/repor.sh, com a versão antiga do gancho
- prova: ANTES, a volta ao branch deixa a pasta sem os arquivos; DEPOIS, eles estão lá quando o comando termina. Reprovam a versão que escreve na worktree, a que traz o plano renomeado e a que falha num clone raso ou no meio de um rebase
- verifica: sh -n pecas/hooks/post-checkout && sh -n pecas/hooks/post-merge && grep -qF 'o plano renomeado e por salvar não volta num checkout -b' tests/gancho-devolve.test.py && sh testar.sh tests/gancho-devolve.test.py tests/manifesto.test.py pecas/claude/hooks/aviso-travas.test.py pecas/hooks/mapa.test.sh tests/empacotamento.test.sh
- executor: mecanico
- decidir: -

### T-3205 — O que sai do servidor aparece primeiro, e o prumo apaga pelo caminho certo [concluida]
- refs: AC-3210, AC-3213
- depende: T-3202
- escreve: instalador/ambiente/sobreposto.py, instalador/ambiente/troca.py, instalador/pendencias.py, pecas/scripts/frentes/comum.sh, pecas/scripts/frentes/prompts.sh, tests/ambiente-some-da-pasta.test.py, tests/frentes-aparte-ataques.test.py, tests/frentes-aparte.test.py
- possui: -
- le: -
- contexto: D4 e D8. No `_aviso` do troca.py, a lista do que sai vem do `diff --name-only --no-renames --diff-filter=D` entre o que o servidor tem e o que vai, resumida pelo `G.resumir`, sem corte e antes de tudo; no receber, a mesma conta entre o que estava aqui e o que chegou. No prompts.sh (:536-541), com o plano à parte, o prompt órfão sai por `ambiente salvar --apagar`; o que não está no ambiente sai pelo `rm` de hoje, e o que tem mudança por salvar é salvo antes do `--apagar`, que o recusaria. A versão mínima do prumo no comum.sh (`_c_min`, :98) passa a 1.9.1, e o frentes-aparte-ataques.test.py (:445) a acompanha. As mensagens que mandam apagar um arquivo (o `aviso_de_link`, sobreposto.py:167, e a "sobra", pendencias.py:222-228) acrescentam o comando só quando o arquivo está no índice do ambiente. O trecho "apague o arquivo" fica, porque a dica da tela (instalador/tela/instalacao.py:273) o procura
- prova: ANTES, o `enviar` mostra o apagado como um arquivo qualquer; DEPOIS, a primeira linha diz o que sai. ANTES, com a T-3200 e sem esta, o prompt órfão volta no `salvar` e o `prompts --conferir` reprova em laço; DEPOIS, passa
- verifica: grep -qF 'o prompt da frente que saiu continua fora depois do salvar' tests/frentes-aparte.test.py && grep -qF 'o enviar abre com o que sai do servidor' tests/ambiente-some-da-pasta.test.py && grep -qF 'o receber diz o que o outro apagou' tests/ambiente-some-da-pasta.test.py && sh testar.sh tests/ambiente-some-da-pasta.test.py tests/ambiente-troca.test.py tests/ambiente-sobreposto.test.py tests/instalar-pendencias.test.py tests/frentes-aparte.test.py tests/frentes-aparte-ataques.test.py
- executor: mecanico
- decidir: -

### T-3206 — A documentação, a skill e a receita [concluida]
- refs: AC-3211
- depende: T-3203, T-3204, T-3205
- motivo_depende: a documentação descreve o instalar e o atualizar da T-3203 e os dois ganchos da T-3204
- escreve: CHANGELOG.md, PROBLEMAS.md, docs/DOCUMENTACAO.md, docs/plans/README.md, instalador/problemas.py, pecas/spec/SKILL.md, tests/ambiente-some-da-pasta.test.py, tests/doc-ambiente.test.py
- possui: -
- le: -
- contexto: Na DOCUMENTACAO.md, a tabela dos comandos do ambiente (:481) ganha o `salvar --apagar` e o `salvar --da-pasta`, a linha do `git clean -x` (:538) passa a dizer que os arquivos voltam, e a dos hooks do git (:168 e :2642) ganha os dois novos. Na skill, uma linha onde ela fala do ambiente à parte: apagar é `ambiente salvar --apagar`; o que a tela diz que ficou de fora só entra com `--da-pasta`, e quem decide é a pessoa. Em problemas.py, o caso novo `sumiu`: "Os planos ou as regras sumiram da pasta, ou voltaram a uma versão antiga", com o `ambiente receber`, a receita do histórico (`git --git-dir="$(git config prumo.ambiente)" log --diff-filter=D --name-only -- <pasta>` e o `checkout <commit>^ -- <arquivo>`) e o cuidado com a edição por salvar. O teste roda a receita como ela está escrita, lida do problemas.py. No índice dos planos saem os dois itens que este plano fecha: o do git comum e o da cópia com `cp -R`
- prova: a receita, lida do próprio texto e rodada num projeto que perdeu o plano pela 1.9.0, o traz de volta à pasta e ao servidor. Reprova a receita com um comando trocado
- verifica: grep -qF 'a receita do problemas.py, como está escrita, traz o plano de volta' tests/ambiente-some-da-pasta.test.py && grep -qF 'salvar --apagar' pecas/spec/SKILL.md && sh testar.sh tests/ambiente-some-da-pasta.test.py tests/doc-ambiente.test.py tests/problemas.test.py tests/doc-hooks.test.py
- executor: mecanico
- decidir: -
```

## Rollback

A 1.9.0 lê o mesmo ambiente: nenhum formato muda. Voltar a versão traz de volta os defeitos, e os dois ganchos novos continuam inofensivos. Quem quiser tirá-los apaga os dois arquivos de `spec/_fontes/hooks/`.

## Fecho

- `sh testar.sh` inteiro verde, e o CI verde nas três máquinas: o git do macOS e o do Ubuntu 22.04 são mais antigos ou mais novos que o daqui.
- 2 juízes de trava e segurança no diff, com casos rodados: tentar perder um arquivo e tentar escrever fora da pasta.
- O pacote montado do último commit, pela porta do `npx`, num projeto da 1.9.0 com o ambiente à parte e um branch antigo: a ida e a volta, o `git clean -fdx` e a worktree.
- O `instalar` com o assistente numa pasta esvaziada, pela mesma porta: a equipe não perde nada no servidor.

## Comunicados

- **C-261226-1040-251226-o-ambiente-nao-some-da-pasta → 251226-o-ambiente-nao-some-da-pasta:** @f5743b8 MONTAGEM nova: a T-3201 mandava comparar o texto com `hash-object --path`, que roda o filtro que a pessoa configurou (LFS, `ident`), e não dizia o que fazer com o arquivo em que só o modo mudou. O executor decidiu os dois.
- **C-261226-1040-251226-o-ambiente-nao-some-da-pastab → 251226-o-ambiente-nao-some-da-pasta:** @f5743b8 MONTAGEM nova: a D1 mandava gravar como apagado o arquivo marcado que some no meio de uma junção, e a D7 manda devolver o que o git tirou da pasta. As duas não valem juntas; ficou a devolução, e apagar um marcado passou ao `salvar --apagar`.
- **C-261226-1040-251226-o-ambiente-nao-some-da-pastac → 251226-o-ambiente-nao-some-da-pasta:** @f5743b8 MONTAGEM nova: a D5 abria a exceção do branch que foi além do que o código tinha sem dizer se ela vale para o `kit.json`, que diz o que vai à parte e que o código também pode guardar.
- **C-261226-1040-251226-o-ambiente-nao-some-da-pastad → 251226-o-ambiente-nao-some-da-pasta:** @f5743b8 MONTAGEM nova: a bancada do branch antigo gravava o `kit.json` velho por cima do novo, e um branch antigo não faz isso: o arquivo velho chega pelo `checkout`. A regra que nasceu dela, a cópia do código nunca decide, prendia duas pessoas quando a equipe devolvia a spec ao projeto, e foi refeita: vale o mais novo.

## Execução

- Sobra da trava, sem correção: `git merge --squash`, `git merge --no-commit` e o conflito fechado com `git commit` não rodam o `post-merge`, e o arquivo não volta na hora; a D1 cobre no `salvar` ou no `receber` seguinte.
- Sobra da trava, sem correção: se o main troca a pasta do ambiente por um submódulo ainda não clonado, o gancho enche essa pasta, e o `git submodule update --init` sai 1.
- Sobra da T-3205, fechada no fecho, em 26/12/2026: o plano que cai de 2 frentes para 1 deixava o prompt antigo na pasta e no ambiente, e o `prompts --conferir` passava. Agora o `prompts` tira os que sobraram e o README que gerou.
- Entrou no fecho, em 26/12/2026, fora do que a T-3205 pedia: o `frentes.sh prompts` apagava e regravava texto que a pessoa escreveu, como na 1.9.0. Agora só troca ou apaga o que ele mesmo gravou e ninguém editou (o registro `prumo-textos`, no git-dir do projeto), ou o que o git guarda igual, e nunca através de um link.
- Entraram no fecho, sem tarefa própria: o módulo `instalador/ambiente/telas.py`, com as mensagens do que fica de fora; o arquivo `prumo/saiu`, no git-dir do ambiente, em que o `post-checkout` anota o que a troca de branch tirou; e a marca do recusado na anotação `prumo/no-codigo`.
- Sobra da T-3205, sem correção: quando o `enviar` precisa juntar antes, a linha "Juntei o que o servidor tinha" vem antes da lista do que sai do servidor. A lista continua antes do que vai e do envio.
- Corrigido em 26/12/2026: com a junção por terminar, o marcado que o git tirava da pasta (sem o gancho, ou num `git clean`) era gravado como apagado, e o `enviar` o tirava do servidor. A D1 perdeu a exceção, e apagar um marcado passou ao `salvar --apagar`.

## Conferência

- 1ª rodada, em 25/12/2026, 1 juiz de `direção`, com casos rodados: não fecha. 3 BLOQUEIA e 4 CORRIGE, todos aceitos. BLOQUEIA: a conta da D5 segurava a segunda edição na mesma linha (virou a anotação da cópia do código); o plano renomeado voltava pelo branch antigo (entrou na D5 e no AC-3206); o `instalar` na pasta esvaziada tirava do servidor o ambiente da equipe, e o plano o deixava como dúvida (viraram a D9, o AC-3212 e a T-3203). CORRIGE: o clonar.py usa a função que sai; o próprio kit apaga arquivo do ambiente em mais lugares (D4, AC-3213); o gancho trazia o plano renomeado e por salvar (D7); a lista da atualização mistura peça do código com peça do ambiente (D4). Aceita também a nota do arquivo vazio (D3). O juiz conferiu a D1 contra o desenho da fila e a D6 contra os fluxos do kit, sem achar quebra.
- 2ª rodada, em 25/12/2026, o mesmo juiz, com um protótipo da D5 e do gancho rodado em repositórios descartáveis: os 7 achados resolvidos, e não fecha. 1 BLOQUEIA: tirar a cópia no branch antigo levava a versão velha ao servidor (a marca, no AC-3206). 3 CORRIGE: quem commita o plano no código ficava preso (o `--da-pasta`); a anotação sem a linha do arquivo não dizia o que fazer (o item 4 da D5); a entrada no ambiente não tinha conta (o item 1). A ordem de quatro itens da D5 é a simplificação que ele propôs. Aceitas também as notas do commit nulo no gancho e do prompt órfão com mudança.
- 3ª rodada, em 25/12/2026, 2 juízes. O de trava, rodando a regra das marcas, achou mais 1 BLOQUEIA e 3 CORRIGE, todos por marca que ficava velha; o de coerência e execução, sem ver o outro, chegou a dois deles e trouxe mais 6 CORRIGE sobre o que o executor teria de adivinhar (a ordem da recusa, o `--apagar` com junção pendente, os testes e as mensagens fora do `escreve`, o `--simular`, os `verifica` que passavam sem o critério), todos aceitos. As marcas saíram: a cópia do código passou a ser reconhecida pelo conteúdo, na história do próprio git, sem estado guardado na máquina.
- 4ª rodada, em 25/12/2026, o juiz de trava, tentando derrubar a regra nova com um protótipo rodado em todos os casos das rodadas anteriores e em mais seis: a regra se sustenta, com cinco ajustes, todos aceitos (procurar em todos os branches; o que é "antes" na história; a junção terminada não passa pela conta; onde o grupo que entra vai ao índice; o link), e fica mais simples de escrever que a das marcas.
- 5ª rodada, em 25/12/2026, o juiz de coerência e execução, sobre o texto final: os 11 achados dele resolvidos, e 2 CORRIGE novos, aceitos com o texto que ele propôs: a junção pendente fechada dentro do branch antigo levava a versão velha, e o `regravar` chamado pelo `clonar` não tinha de onde ler o projeto. O primeiro veio da leitura do código, sem rodar; o teste da T-3201 o cobra. Não houve outra rodada depois deles.

Conferência do diff da T-3204 (5d1d652), em 26/12/2026:

Painel: trava e segurança (T-3204)

- trava e segurança · juiz-forte · 0 BLOQUEIA, 3 CORRIGE, 3 NOTA

Aceitos: os 3 CORRIGE, cada um com teste que reprova o 5d1d652: o gancho com o leitor do stderr fechado fazia o comando da pessoa falhar (D7); sem o `--` no `git diff`, um arquivo `HEAD` ou `ORIG_HEAD` na raiz deixava o merge sem devolver nada; a ida e volta desfazia a troca de nome por salvar (D3). Das 3 NOTA, o espaço perdido no aviso-travas.test.py foi corrigido, e as outras duas estão em `## Execução`.
Rebatidos: nenhum.
Ao dono: nada.

Conferência do fecho, em 26/12/2026, sobre o diff inteiro e com casos rodados. Dois juízes por rodada: um tenta perder arquivo da pessoa, o outro tenta escrever fora da pasta, quebrar o git ou a máquina e achar texto falso.

- 1ª rodada, no 1970f74: não fecha. Perder arquivo: 2 BLOQUEIA e 2 CORRIGE, sobre a junção por terminar e o `kit.json` do branch antigo. Escrever fora: 0 BLOQUEIA e 6 CORRIGE.
- 2ª rodada, no 6a7ec63: os achados da 1ª resolvidos, e não fecha. Perder arquivo: 3 BLOQUEIA e 2 CORRIGE novos, sobre a hora `0:0` do índice, o marcado que ninguém tocou e o `kit.json` salvo. Escrever fora: 1 BLOQUEIA, igual à 1.9.0, no `frentes.sh prompts`, e 1 CORRIGE.
- 3ª rodada, no a2cfed2, com dois juízes que não tinham visto as outras: não fecha. Perder arquivo: 3 BLOQUEIA e 3 CORRIGE, um deles nascido da regra do `kit.json` da rodada anterior. Frentes e textos: 1 BLOQUEIA, igual à 1.9.0, e 4 CORRIGE.
- 4ª rodada, no f5743b8: frentes e textos fecham, 0 BLOQUEIA e 0 CORRIGE no código. Perder arquivo: os 6 anteriores resolvidos, e 1 BLOQUEIA e 2 CORRIGE num caso só, a equipe que devolve a spec ao projeto.
- 5ª rodada, no 297d806, só sobre esse caso: fecha, 0 BLOQUEIA. As 2 NOTA viraram limites.

Rebatidos: o `diff.orderFile` quebrado da própria pessoa, porque o git dela já falha igual; o tempo com 800 arquivos CRLF; e trocar a hora do índice por uma conta de conteúdo ou pelo reflog, mais complexa e menos segura.
Ao dono: quem ainda guarda os planos também no git do código pode ter de confirmar com `--da-pasta` mais de uma vez, até tirar a cópia de lá. Num dia comum medido pelo juiz, 1 confirmação em 8 salvamentos com a cópia e nenhuma sem ela. Na 1.9.0 não há confirmação, mas a ida a um branch antigo apaga o plano no servidor.

Provas no 297d806: `sh testar.sh` inteiro verde num clone limpo, 170 harnesses; pela porta do `npx`, da 1.9.0 publicada para o pacote montado, 179 conferências e nenhuma falha, com o branch antigo, a pasta limpa pelo git, a worktree e o `instalar` na pasta esvaziada.

Publicação, em 26/12/2026: `main` e tag `v1.9.1` no 7ae183e, com o CI verde nas três máquinas no `desenv` e na `main`. O pacote montado da `main` do GitHub passou nas mesmas 179 conferências pela porta do `npx`, e é, pelo shasum, o que o npm serve.
