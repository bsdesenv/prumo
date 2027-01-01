# Nenhuma frente solta

> 31/12/2026 · kit `prumo` · arquivo vivo · status: concluído · devs: 1 ·
> Fecha as brechas do trabalho de frentes cobradas pelo dono em 31/12/2026, com a regra dele: a frente é indivisível, e quem fica assume a de quem saiu, inteira, depois de terminar a sua.
> Lema: um erro no plano não solta o arquivo de ninguém, e ninguém fica sem saber com quem está a frente.
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado.

pode sair: sim — é a 1.13.0, com o 311226-2, preparada em 01/01/2027 com o sim do dono; o envio e a publicação são dele.

## Contexto

Dois ou mais devs dividem um plano em frentes, e o kit impede que um mexa no arquivo do outro. Medido em 31/12/2026, no e676fb7, com sondas em repositórios descartáveis, nos dois modos (plano no projeto e plano no ambiente à parte):

- **Um erro qualquer no plano solta todos os arquivos.** O `verificar-plano.sh --donos` tira da lista o plano que reprova, e quem lê a lista vazia entende "arquivo livre". Uma dependência que não existe (`depende: T-999`) levou 6 donos a zero, e a trava e o commit deixaram o Beto editar o arquivo da Ana. O assistente barrado que soma o arquivo ao `escreve:` da própria tarefa consegue o mesmo.
- **O `aprovado` gravado por script passa.** A `trava-aprovacao` só vê a edição por ferramenta de arquivo. Commit, `ambiente salvar` e `ambiente enviar` saem 0 com o plano reprovado, e o erro chega à cópia dos outros.
- **Quem perdeu a frente trabalha nela sem saber.** O registro de ex-dono vale como "sem frente", e com uma frente aberta só ninguém é barrado. É o caso provável de quem volta de férias: a frente que sobrou é a dela, agora com outra pessoa, e as duas editam, commitam e enviam a mesma frente em silêncio.
- **O mapa de tarefas é de um computador só.** O aviso do `post-commit` e o painel leem o mapa local; o que viaja com o ambiente à parte só o medidor de consumo lê.

O que já funciona e não muda: quem termina a sua frente roda `assumir <frente> --de <nome>` na mesma pasta e segue até o fim; a fundação de quem saiu continua com qualquer pessoa, por `frentes.sh frente <plano> 0`.

## Fora de escopo

- Pausar uma frente, repartir uma frente ou qualquer comando novo para quem sai: decisão do dono.
- O painel de todas as frentes (`frentes.sh estado`) e o plano das chaves (281226-3), que têm fila própria.
- Enviar e receber o ambiente à parte sozinho, junto do `push` e do `pull`.

## Decisões

- **D1 — O erro não tira o dono.** O plano repartido (`devs` 2 ou mais) que é o único em execução na pasta continua dono dos arquivos mesmo reprovado. Revê a AC-930 do 051226-2 só para ele. Fora disso, tudo como hoje: um dev só não vê diferença (AC-912), e um plano velho esquecido em execução não prende o plano novo de quem trabalha só. Fica fora também o plano com ciclo entre as tarefas, que os comandos de frente não leem.
- **D2 — Arquivo em duas frentes do mesmo plano não é de ninguém.** Barra para as duas até o plano ser acertado. Entre planos diferentes vale a regra de hoje: quem é dono em um deles edita.
- **D3 — Um portão, três portas.** Plano em execução não sai do computador com erro novo: no commit, no envio do código (`faixa`) e no envio do ambiente à parte. A regra mora num módulo só, `frentes/planos.sh`, e as portas só o chamam.
- **D4 — Só o erro novo barra.** O erro que a árvore de antes já tinha não prende ninguém, e o conserto parcial passa. Sem essa conta, quem atualiza o kit com um plano velho e reprovado não commitaria mais.
- **D5 — O `ambiente salvar` não barra.** Ele é local, e barrar ali perderia trabalho.
- **D6 — Quem perdeu a frente lê com quem ela está.** O registro diz a frente perdida e o nome; a trava, o commit e o `faixa` barram os arquivos dela, também quando é a única aberta.
- **D7 — A regra continua escrita nos dois lados,** em Python (trava) e em sh (commit), como o item 7 dos Contratos do 051226-2 pede, porque os dois podem estar em repositórios e versões diferentes. O que decide quem é dono fica na fonte, o validador; as frases são iguais letra por letra e têm os mesmos casos de teste.
- **D8 — A safety-net não muda uma linha:** `pecas/claude/hooks/safety-net.sh`, `pecas/claude/hooks/guarda/`, `pecas/opencode/plugins/safety-net.js` e o teste dele, `tests/guarda/` e `tests/guarda-*.test.py`. Nenhum gancho do git novo, nenhuma linha no `maquina.json` e nenhum passo para quem atualiza.

## Limites aceitos

- O portão do commit depende dos ganchos do git do kit ligados no projeto. Sem eles, valem o `faixa` e o envio do ambiente à parte.
- O commit de merge não é conferido, porque traz o trabalho dos outros, e nenhum gancho chama o `faixa`: quem roda é o assistente, pelos prompts da frente. Um merge seguido de `git push` à mão passa por fora do portão, e um `git push` à mão no repositório do ambiente à parte também.
- Quem edita o plano pode mudar o dono de um arquivo num plano que continua válido, e pode apagar ou renomear o plano: são atos explícitos, e aparecem no diff.
- O primeiro commit e o primeiro envio não têm árvore de antes, e não são conferidos.
- O portão só confere o plano que tem, ou tinha, o bloco `plano`, a mesma regra da `trava-aprovacao`. O plano datado que nunca teve o bloco conta o porquê, com o grafo na feature ou dispensado pela tarefa, e se aprova e se commita como sempre. Quem perde o bloco continua recusado.
- A falha que o validador só mostra depois que a anterior sai conta como nova: é o segundo arquivo em choque entre as mesmas duas tarefas.
- Renomear um plano em execução que já tinha erro pede o conserto, ou a volta do status para `proposto`: o nome novo não tem árvore de antes.
- Plano com quebra de linha no nome do arquivo barra o commit que toca plano.
- O commit que não toca plano não muda de tempo. O que toca leva cerca de 0,1 s a mais com 1 plano na pasta e 1,2 s a mais com 80.
- O plano com ciclo entre as tarefas, com o `devs:` ilegível ou que perdeu o bloco sai dos donos no computador de quem o quebrou, até o conserto, e a linha `escreve:` que não se lê deixa só aquele arquivo sem dono. O portão não deixa nenhum deles chegar aos outros.
- Quem perdeu a frente só fica sabendo depois de um `git fetch` ou de um `ambiente receber`; o `faixa` busca sozinho antes do envio.
- Dois planos em execução na mesma pasta já reprovam hoje (um plano ativo por vez); nesse estado o erro continua tirando o dono, e trocar o status de um deles conta como erro novo.
- Com dois planos em execução só neste computador, passar o ambiente à parte para dentro do projeto deixa o primeiro commit recusado até fechar um: um plano ativo por vez. A saída é concluir, arquivar ou voltar para `proposto` um dos dois.
- Uma cerca perdida no meio do bloco, logo depois das tarefas concluídas e antes das abertas, faz o plano parecer fechado, e o portão o deixa passar. Aparece na hora: toda sessão daquele plano passa a ler `sem frente gravada`.

## Para quem executa

Vale para todas as tarefas, e o `contexto` de cada uma aponta para cá.

- Leia antes: esta seção, as Decisões, os Contratos citados e os AC dos `refs` com a `Verificação:` deles.
- O nome de cada caso de teste é o texto do `grep -qF -e` do AC, letra por letra. A tarefa escreve os casos que os AC dos `refs` põem no arquivo de teste do `escreve` dela. Caso em arquivo de outra tarefa não é seu.
- Escreva o caso antes do código e veja-o falhar. Depois de passar, desfaça a linha nova do código por um instante e confira que o caso volta a falhar: caso que passa sem o conserto não prova nada.
- Os caminhos da D8 não se tocam, nem para um teste passar: se um deles reprova, pare e reporte.
- A trava desta sessão roda o próprio `regra.py` e o `verificar-plano.sh` deste repositório. Cada edição deixa o arquivo inteiro e válido, nunca pela metade.
- Shell: POSIX sh e awk do macOS (sem `sed -i`, sem `readlink -f`, sem `mktemp` sem molde, sem `grep -P`; `grep -f` de arquivo vazio não é portável). O validador fala sem acento, como já fala; os outros arquivos, com acento.
- Python 3.8, só a biblioteca padrão.
- Todo teste e toda sonda isolam `HOME` e `GIT_CONFIG_GLOBAL`, e criam pasta nova em vez de apagar por fora. A safety-net barra `rm -rf` no terminal: a limpeza fica no `trap` ou no `tempfile` do próprio teste.
- Toda troca tira o que substitui: comentário, frase, função ou teste que descrevia o comportamento antigo sai junto.

## Histórias

### US-3700 — O erro no plano não solta o arquivo dos outros

Como dev de uma frente, quero que os meus arquivos continuem meus enquanto o plano tem um erro, para que o erro de um não vire conflito de todos.

#### AC-3700 — O plano repartido com erro continua dono

- **Dado** um plano com `devs: 2`, único em execução na pasta, com uma dependência que não existe
- **Quando** o Beto, na frente 2, edita ou commita um arquivo da frente 1
- **Então** a trava e o commit barram, com a frase de sempre
- **E** a causa do erro sai no stderr do `--donos`
- **E** com outro plano em execução na pasta, com ciclo entre as tarefas ou com `devs: 1`, o plano com erro fica fora, como hoje
- **E** a tarefa sem frente não aparece na lista

Verificação:
1. `grep -qF -e 'repartido-com-erro-barra' pecas/claude/hooks/prumo_frente/trava-frente.test.py && sh testar.sh pecas/claude/hooks/prumo_frente/trava-frente.test.py`
2. `grep -qF -e 'repartido-com-erro-barra' pecas/scripts/frentes/indice.test.sh && sh testar.sh pecas/scripts/frentes/indice.test.sh`
3. `grep -qF -e 'repartido-com-erro-segue-dono' pecas/scripts/verificar.test.sh && sh testar.sh pecas/scripts/verificar.test.sh`
4. `grep -qF -e 'repartido-com-outro-em-execucao-fora' pecas/scripts/verificar.test.sh && grep -qF -e 'repartido-com-ciclo-fora' pecas/scripts/verificar.test.sh && grep -qF -e 'plano-invalido-donos' pecas/scripts/verificar.test.sh && sh testar.sh pecas/scripts/verificar.test.sh`
5. `grep -qF -e 'repartido-tarefa-sem-frente' pecas/scripts/verificar.test.sh && sh testar.sh pecas/scripts/verificar.test.sh`

#### AC-3701 — O arquivo em duas frentes do plano

- **Dado** um plano repartido em que a mesma pasta ou o mesmo arquivo está no `escreve:` das frentes 1 e 2
- **Quando** qualquer uma das duas edita ou commita esse arquivo
- **Então** a trava e o commit barram, dizem as duas frentes e as duas tarefas, e mandam acertar o plano
- **E** um arquivo que está em dois planos de pastas diferentes continua livre para quem é dono em um deles

Verificação:
1. `grep -qF -e 'duas-frentes-do-plano-barra' pecas/claude/hooks/prumo_frente/trava-frente.test.py && grep -qF -e 'dois-planos-mesmo-arquivo-passa' pecas/claude/hooks/prumo_frente/trava-frente.test.py && sh testar.sh pecas/claude/hooks/prumo_frente/trava-frente.test.py`
2. `grep -qF -e 'duas-frentes-do-plano-barra' pecas/scripts/frentes/indice.test.sh && grep -qF -e 'dois-planos-mesmo-arquivo-passa' pecas/scripts/frentes/indice.test.sh && sh testar.sh pecas/scripts/frentes/indice.test.sh`

#### AC-3702 — Quem trabalha só não vê diferença

- **Dado** um dev só, com um plano de `devs: 1` em execução e com erro antigo
- **Quando** ele edita, commita ou roda o `faixa`
- **Então** nada barra e nada novo aparece na tela

Verificação:
1. `grep -qF -e 'plano-invalido-nao-barra' pecas/claude/hooks/prumo_frente/trava-frente.test.py && sh testar.sh pecas/claude/hooks/prumo_frente/trava-frente.test.py`
2. `grep -qF -e 'um-dev-com-erro-antigo-em-silencio' pecas/scripts/frentes/indice.test.sh && sh testar.sh pecas/scripts/frentes/indice.test.sh`

### US-3701 — Plano com erro não sai do computador

Como dev, quero receber dos outros só plano que se sustenta, para não descobrir o erro deles no meio da minha tarefa.

#### AC-3703 — O `aprovado` gravado por script

- **Dado** um plano `proposto` que o validador reprova, no projeto
- **Quando** um script troca o status para `aprovado` e a pessoa commita
- **Então** o commit sai 1, com as FALHA do validador e a linha que manda consertar ou voltar o status para `proposto`, também se o plano não tem mais o bloco ou as tarefas
- **E** o mesmo plano sem erro passa
- **E** o plano que nunca teve o bloco `plano`, o que só conta o porquê, se aprova e se commita como sempre

Verificação:
1. `grep -qF -e 'aprovado-por-script-recusa' pecas/scripts/frentes/planos.test.sh && grep -qF -e 'aprovado-sem-bloco-recusa' pecas/scripts/frentes/planos.test.sh && grep -qF -e 'entrando-diz-a-saida' pecas/scripts/frentes/planos.test.sh && sh testar.sh pecas/scripts/frentes/planos.test.sh`
2. `grep -qF -e 'aprovado-por-script-nao-commita' pecas/scripts/frentes/indice.test.sh && sh testar.sh pecas/scripts/frentes/indice.test.sh`
3. `grep -qF -e 'sem-bloco-passa' pecas/scripts/frentes/planos.test.sh && grep -qF -e 'sem-bloco-na-feature-confere' pecas/scripts/frentes/planos.test.sh && sh testar.sh pecas/scripts/frentes/planos.test.sh`

#### AC-3704 — Só o erro novo barra

- **Dado** um plano em execução
- **Quando** o commit muda o plano
- **Então** o erro que a árvore de antes não tinha barra, também se o status volta para `proposto` no mesmo commit
- **E** o erro que já existia passa, o conserto parcial passa, voltar para `proposto` um plano sem erro passa e fechar a última tarefa com `NÃO CONFERIDO` aberto passa
- **E** o commit que não toca plano nem chama o validador

Verificação:
1. `grep -qF -e 'erro-novo-recusa' pecas/scripts/frentes/planos.test.sh && grep -qF -e 'demover-com-erro-recusa' pecas/scripts/frentes/planos.test.sh && sh testar.sh pecas/scripts/frentes/planos.test.sh`
2. `grep -qF -e 'erro-antigo-passa' pecas/scripts/frentes/planos.test.sh && grep -qF -e 'conserto-parcial-passa' pecas/scripts/frentes/planos.test.sh && grep -qF -e 'contagem-da-falha-nao-e-nova' pecas/scripts/frentes/planos.test.sh && grep -qF -e 'demover-valido-passa' pecas/scripts/frentes/planos.test.sh && grep -qF -e 'fechar-com-nao-conferido-passa' pecas/scripts/frentes/planos.test.sh && sh testar.sh pecas/scripts/frentes/planos.test.sh`
3. `grep -qF -e 'sem-plano-mudado-nem-valida' pecas/scripts/frentes/planos.test.sh && sh testar.sh pecas/scripts/frentes/planos.test.sh`

#### AC-3705 — O envio do código

- **Dado** dois planos aprovados ao mesmo tempo, em cópias diferentes, com o mesmo arquivo
- **Quando** o segundo dev puxa o primeiro e roda o `faixa`
- **Então** o `faixa` sai 1 e diz o conflito
- **E** quem está atrás do servidor, sem ter tocado em plano, não é barrado pelo que os outros mudaram
- **E** sem base comum com o servidor o portão não confere nada
- **E** quem marcou a última tarefa da frente antes de enviar não é barrado nos próprios arquivos, e o arquivo de outra frente continua barrado

Verificação:
1. `grep -qF -e 'faixa-aprovacoes-cruzadas-recusa' pecas/scripts/frentes/indice.test.sh && sh testar.sh pecas/scripts/frentes/indice.test.sh`
2. `grep -qF -e 'faixa-atras-do-servidor-passa' pecas/scripts/frentes/indice.test.sh && sh testar.sh pecas/scripts/frentes/indice.test.sh`
3. `grep -qF -e 'faixa-sem-base-comum-passa' pecas/scripts/frentes/indice.test.sh && sh testar.sh pecas/scripts/frentes/indice.test.sh`
4. `grep -qF -e 'frente-terminada-diz-qual' pecas/scripts/frentes/registro.test.sh && grep -qF -e 'frente terminada antes do envio não barra os próprios arquivos' tests/frentes-saida.test.py && sh testar.sh pecas/scripts/frentes/registro.test.sh tests/frentes-saida.test.py`

#### AC-3706 — O envio do ambiente à parte

- **Dado** os planos no ambiente à parte
- **Quando** a pessoa roda `ambiente enviar` com um plano em execução que ganhou um erro
- **Então** nada é enviado, a saída é 1 e a tela traz a FALHA
- **E** o erro que o servidor já tinha não prende o envio
- **E** o projeto com peças antigas, sem o portão, envia como antes

Verificação:
1. `grep -qF -e 'plano em execução com erro novo não é enviado' tests/ambiente-troca.test.py && sh testar.sh tests/ambiente-troca.test.py`
2. `grep -qF -e 'o erro que o servidor já tinha não prende o envio' tests/ambiente-troca.test.py && sh testar.sh tests/ambiente-troca.test.py`
3. `grep -qF -e 'projeto sem o portão envia como antes' tests/ambiente-troca.test.py && sh testar.sh tests/ambiente-troca.test.py`

#### AC-3707 — O plano em execução não some calado

- **Dado** um plano em execução
- **Quando** uma edição estraga a linha do status ou a palavra dele, some com o bloco `plano`, deixa uma cerca perdida que esvazia o bloco ou troca o arquivo por um link
- **Então** o portão recusa e diz o que falta
- **E** apagar o plano passa

Verificação:
1. `grep -qF -e 'status-perdido-recusa' pecas/scripts/frentes/planos.test.sh && grep -qF -e 'status-desconhecido-recusa' pecas/scripts/frentes/planos.test.sh && grep -qF -e 'bloco-perdido-recusa' pecas/scripts/frentes/planos.test.sh && grep -qF -e 'bloco-sem-tarefa-recusa' pecas/scripts/frentes/planos.test.sh && grep -qF -e 'plano-virou-link-recusa' pecas/scripts/frentes/planos.test.sh && sh testar.sh pecas/scripts/frentes/planos.test.sh`
2. `grep -qF -e 'apagar-plano-passa' pecas/scripts/frentes/planos.test.sh && sh testar.sh pecas/scripts/frentes/planos.test.sh`

### US-3702 — Uma pessoa sai e o trabalho segue

Como dev de um time, quero pegar a frente inteira de quem saiu depois de terminar a minha, para o plano não parar.

#### AC-3708 — Três pessoas, uma sai

- **Dado** a Ana na frente 1, o Beto na 2 e o Sandro na 3, e a Ana sai com a frente 1 pelo meio
- **Quando** o Beto termina e envia a 2 e roda `assumir <plano>.1 --de Ana` na mesma pasta
- **Então** ele edita, commita, confere a faixa e fecha a frente 1 sem ser barrado
- **E** os arquivos da frente 3 continuam barrados para ele
- **E** a fundação aberta de quem saiu segue com outra pessoa por `frentes.sh frente <plano> 0`
- **E** vale com o plano no projeto e com o plano no ambiente à parte

Verificação:
1. `grep -qF -e 'quem fica assume a frente inteira e vai até o fim, com o plano no projeto' tests/frentes-saida.test.py && sh testar.sh tests/frentes-saida.test.py`
2. `grep -qF -e 'a frente de quem não saiu continua barrada' tests/frentes-saida.test.py && sh testar.sh tests/frentes-saida.test.py`
3. `grep -qF -e 'a fundação de quem saiu segue com outra pessoa' tests/frentes-saida.test.py && sh testar.sh tests/frentes-saida.test.py`
4. `grep -qF -e 'quem fica assume a frente inteira e vai até o fim, com o plano no ambiente à parte' tests/frentes-saida.test.py && sh testar.sh tests/frentes-saida.test.py`

#### AC-3709 — Quem volta lê com quem a frente está

- **Dado** a Ana, que volta com a frente 1 já com o Beto, e a frente 1 é a única aberta
- **Quando** ela recebe o que há de novo e edita, commita, roda o `faixa`, o `frentes.sh frente` ou os `comunicados`
- **Então** a trava, o commit e o `faixa` barram o arquivo da frente e dizem que ela está com o Beto
- **E** o `frente` e os `comunicados` dizem o mesmo
- **E** o `faixa` barra também quem não buscou nada antes de rodá-lo
- **E** o arquivo sem dono passa

Verificação:
1. `grep -qF -e 'ex-dono-diz-com-quem' pecas/scripts/frentes/registro.test.sh && sh testar.sh pecas/scripts/frentes/registro.test.sh`
2. `grep -qF -e 'frente-perdida-barra-sozinha' pecas/claude/hooks/prumo_frente/trava-frente.test.py && sh testar.sh pecas/claude/hooks/prumo_frente/trava-frente.test.py`
3. `grep -qF -e 'frente-perdida-nao-commita' pecas/scripts/frentes/indice.test.sh && grep -qF -e 'faixa-frente-perdida-recusa' pecas/scripts/frentes/indice.test.sh && grep -qF -e 'faixa-busca-antes-de-ler-a-frente' pecas/scripts/frentes/indice.test.sh && sh testar.sh pecas/scripts/frentes/indice.test.sh`
4. `grep -qF -e 'quem volta lê com quem a frente está' tests/frentes-saida.test.py && sh testar.sh tests/frentes-saida.test.py`

#### AC-3710 — O `assumir` diz como seguir

- **Dado** uma frente que está com a Ana
- **Quando** o Beto roda o `assumir` sem `--de`, com `--de Ana`, ou numa pasta que tem outra frente aberta
- **Então** a recusa sem `--de` diz o comando com o nome da Ana
- **E** a troca diz, antes do prompt, que a frente veio da Ana, que só está ali o que ela enviou, e como olhar o branch dela no servidor
- **E** a recusa da pasta ocupada manda terminar a frente aberta, nos dois modos

Verificação:
1. `grep -qF -e 'recusa-diz-como-assumir' pecas/scripts/frentes/assumir.test.sh && sh testar.sh pecas/scripts/frentes/assumir.test.sh`
2. `grep -qF -e 'troca-diz-o-que-nao-veio' pecas/scripts/frentes/assumir.test.sh && sh testar.sh pecas/scripts/frentes/assumir.test.sh`
3. `grep -qF -e 'pasta-ocupada-manda-terminar' pecas/scripts/frentes/assumir.test.sh && sh testar.sh pecas/scripts/frentes/assumir.test.sh`

### US-3703 — O mapa de tarefas é de todos

Como dev de um time com os planos no ambiente à parte, quero que o que o outro concluiu conte aqui também, para não receber aviso falso nem ver o painel pela metade.

#### AC-3711 — O mapa que viaja conta igual ao do computador

- **Dado** a tarefa que a Ana concluiu e publicou no `docs/plans/mapa-tarefas.tsv`
- **Quando** o Beto faz um commit comum, ou abre o painel
- **Então** o `post-commit` não pede a tarefa
- **E** o painel liga os commits da Ana às tarefas dela

Verificação:
1. `grep -qF -e 'o mapa que viaja cala o aviso' pecas/hooks/mapa.test.sh && sh testar.sh pecas/hooks/mapa.test.sh`
2. `grep -qF -e 'os commits do outro dev entram pelo mapa que viaja' tests/painel-historia.test.py && sh testar.sh tests/painel-historia.test.py`

#### AC-3712 — O mapa não fica cortado

- **Dado** o `mapa-tarefas.tsv` com linhas de outros devs
- **Quando** a publicação falha no meio da gravação
- **Então** o arquivo de antes continua inteiro, e não sobra arquivo temporário

Verificação:
1. `grep -qF -e 'a publicação interrompida não corta o mapa' tests/ambiente-ponte.test.py && sh testar.sh tests/ambiente-ponte.test.py`

### US-3704 — Chega a quem já usa, e se acha escrito

Como quem já usa o prumo, quero receber isto na atualização, sem passo meu e sem perder nada do que funciona.

#### AC-3713 — Quem vem da 1.12.0

- **Dado** um projeto na 1.12.0, com os ganchos dela
- **Quando** a pessoa atualiza
- **Então** o commit com plano reprovado passa a ser barrado, sem gancho novo e sem passo para ela
- **E** um plano que já estava em execução com erro continua commitando

Verificação:
1. `grep -qF -e 'quem vem da 1.12.0 ganha o portão sem passo nenhum' tests/atualizar-frentes.test.py && sh testar.sh tests/atualizar-frentes.test.py`
2. `grep -qF -e 'o plano velho com erro continua commitando' tests/atualizar-frentes.test.py && sh testar.sh tests/atualizar-frentes.test.py`

#### AC-3714 — Está escrito para a pessoa e para o assistente

- **Dado** a documentação e a skill
- **Quando** alguém sai no meio do plano, ou o portão recusa um plano
- **Então** a `docs/DOCUMENTACAO.md` tem a seção "Quando alguém sai no meio do plano", com o que faz quem sai, quem fica e quem volta, e o portão com os limites dele
- **E** a skill `spec` diz a regra: frente inteira, só depois de terminar a sua, com a confirmação da pessoa

Verificação:
1. `grep -qF -e 'Quando alguém sai no meio do plano' docs/DOCUMENTACAO.md && grep -qF -e 'frentes.sh planos' docs/DOCUMENTACAO.md && sh testar.sh tests/doc-ambiente.test.py`
2. `grep -qF -e 'depois de terminar a sua' pecas/spec/SKILL.md && sh testar.sh tests/skill-spec.test.py`

#### AC-3715 — A safety-net é a mesma

- **Dado** a trava de comandos entregue na 1.11.0
- **Quando** este plano fecha
- **Então** nenhum arquivo dela, nem dos testes dela, mudou

Verificação:
1. `git diff --quiet e676fb7 -- pecas/claude/hooks/safety-net.sh pecas/claude/hooks/guarda pecas/opencode/plugins/safety-net.js pecas/opencode/plugins/safety-net.test.mjs tests/guarda ':(glob)tests/guarda-*.test.py'`

## Contratos

### C1 — O validador (`pecas/scripts/verificar-plano.sh`)

- **`--donos [<pasta>]`**: as quatro colunas de hoje, `<arquivo>`, `<plano>`, `<T-NNN>` e `<frente>`. O plano que fica mesmo com erro ganha uma quinta, `erro`, em todas as linhas dele: quem precisa dos donos completos sabe que ali pode faltar um. Muda quem entra na lista (D1). No modo `donos` do `conjunto()`:
  - `vivos` é o número de planos com `sit == "execucao"` que não `espera()`;
  - o plano com erro fica quando `devs >= 2`, `vivos == 1` e o 4º campo da linha `plano` não é `ciclo`;
  - a linha `plano` do registro interno passa a dizer `ciclo` no 4º campo quando há ciclo entre as tarefas (`sim`, `nao` ou `ciclo`; quem lê compara com `sim`);
  - num plano com `devs` 2 ou mais, a tarefa sem `frente` de 0 a `devs` não sai na lista;
  - o stderr do plano que fica: `com erro, e segue dono: o plano <plano> reprova sozinho; rode o verificar-plano.sh nele para ver a causa`, ou `com erro, e segue dono: o plano <plano> reprova na conferencia conjunta: <causa>`; o do que sai não muda.
- **`--situacao <plano>`**, modo novo: imprime uma palavra e sai 0. Uso errado sai 2, como nos outros modos. É a situação que o registro interno já calcula, com um acerto que vale também ali: o plano sem tarefa que se leia não está fechado, e hoje sai `concluido`.
  - `proposto`: o cabeçalho diz `proposto` ou `pronta`;
  - `execucao`: o cabeçalho diz `aprovado` ou `em-implementacao`, e há tarefa aberta ou tarefa nenhuma que se leia (sem o bloco `plano`, ou com ele esvaziado por uma cerca perdida);
  - `concluido`: o cabeçalho diz que fechou, ou todas as tarefas estão concluídas;
  - `fora`: um status que o prumo conhece e não conta (`arquivado`, `absorvido`, `substituido`, `pendente` ou `rascunho`); `sem`: nenhum status no cabeçalho, ou uma palavra que o prumo não conhece, como `aprovadp` ou `em execução`.
  As palavras moram numa função só, `familia`, no trecho comum dos dois awk do validador. O painel conhece as mesmas, e o `tests/painel-produto.test.py` confere palavra por palavra.
  A função `situacao_de` serve ao modo e ao `conferir_alvo`, que hoje extrai a situação na mão; no arquivo sem bloco, de que o registro não diz nada, ela lê o cabeçalho pela `status_do_cabecalho`, que já existe.
- **`PRUMO_RAIZ`**, variável de ambiente: preenchida, é a raiz do projeto para o `raiz_do_plano`, no lugar da busca pelas pastas de cima. Existe para conferir uma cópia do plano fora do projeto.

### C2 — O registro (`pecas/scripts/frentes/registro.sh`)

- `frentes.sh frente`, sem argumento, com o registro de ex-dono: sai 1, como hoje, e imprime três linhas:

```text
sem frente gravada
perdida: <frente>
com: <nome de quem está com ela>
```

  A frente terminada, sem tarefa aberta e que ninguém assumiu, sai 1 com a primeira linha e `concluida: <frente>`. O ex-dono se confere antes: com outra pessoa na frente valem `perdida:` e `com:`, com tarefa aberta ou sem. Nos outros motivos de não valer, só a primeira linha, como hoje.
- `frentes.sh frente <plano> <n>` numa frente ocupada: `frente <frente> está com <nome>. Se a frente inteira passou para você: frentes.sh assumir <frente> --de "<nome>".`
- `frentes.sh comunicados` do ex-dono: `sem frente gravada: a frente <frente> está com <nome>`, saída 1, antes da conta das frentes abertas (com uma aberta só, hoje ele diz `sem comunicados novos` e sai 0). O `comunicar` do ex-dono diz a mesma frase no stderr e sai 1.

### C3 — O portão (`pecas/scripts/frentes/planos.sh`)

`frentes.sh planos [--ambiente] <antes> <depois>`: dois commits ou duas árvores do git do projeto; com `--ambiente`, do git do ambiente à parte. Sai 0 sem nada a dizer, 1 com a recusa no stderr e 2 no uso errado.

1. `<antes>` ou `<depois>` que não resolve para uma árvore: sai 0.
2. Os planos que mudaram: `diff --name-only --no-renames --diff-filter=ACMT` entre as duas, só os `.md` do primeiro nível de `docs/plans` e de `spec/features`. Nenhum: sai 0, sem chamar o validador.
3. Os planos das duas árvores vão para `$TMP/antes` e `$TMP/depois`, pela função `copiar_planos` do `comum.sh` (C4).
4. Só conta o plano que tem o bloco `plano` antes ou depois, a mesma regra da `trava-aprovacao`: o que nunca teve conta o porquê, e o grafo dele mora na feature, ou a tarefa o dispensa. Para cada um que mudou, a situação (`--situacao`) antes e depois decide:

| antes | depois | o que faz |
|---|---|---|
| execução | sem | recusa: `o plano <caminho> estava em execução, e o cabeçalho não diz mais um status que o prumo conhece: aprovado, em-implementacao, proposto, concluido ou arquivado.` |
| qualquer | execução | confere; é o validador quem diz que falta o bloco ou as tarefas |
| execução | proposto | confere |
| o resto | o resto | passa |

5. Conferir é rodar o validador de sempre na cópia de depois, com `PRUMO_RAIZ` na raiz do projeto, e ficar com as linhas `FALHA`. Se antes o plano estava em execução, saem as linhas que a cópia de antes também tem, conferida do mesmo jeito; a contagem dentro da frase (`com 1 item(ns) para 3`) não faz da falha outra. Sobrou alguma: `o plano <caminho> traz erro novo, e plano em execução não sai assim:`, até cinco linhas `FALHA` e, se houver mais, `(mais <n> falha(s))`.
6. Com alguma recusa, a última linha é `Conserte o plano e repita.`, e sai 1. Quando algum dos recusados não estava em execução antes (a aprovação, o arquivo novo, o renomeado, o que chega de outro lugar), ela é `Conserte o plano, ou volte o status dele para proposto, e repita.`

As portas:

- **commit**: `principal()` do `indice.sh`, depois da saída por `em_integracao` e antes do `ler_donos`: `planos HEAD "$(git -C "$RAIZ" write-tree)"`. A recusa do plano não esconde a do arquivo: as duas saem no mesmo commit;
- **envio do código**: `faixa.sh`, logo depois do `preparar`, sem rede: `<antes>` é o `git merge-base refs/remotes/origin/<integração> HEAD`; sem ele, não confere. Recusou, sai 1.
  O `faixa` ganha mais três regras, que não são do portão: no envio, a frente que esta pasta terminou (`concluida:`, C2) continua dela, porque no plano à parte o servidor ainda a vê aberta até a marca chegar lá; quem está numa frente numerada busca a integração **antes** de ler a própria frente, porque é da ref buscada que sai quem é o dono dela, e busca uma vez só; e o `não conferi` de hoje, do plano à parte que falta ou está quebrado no servidor, continua valendo para o plano marcado `erro`;
- **envio do ambiente à parte**: `_conferir_e_enviar` do `instalador/ambiente/troca.py`, depois dos achados de segredo e antes do aviso: chama o `spec/_fontes/frentes.sh` do projeto com `--ambiente <base> <head>`; sem `base` ou sem o `spec/_fontes/frentes/planos.sh`, segue como hoje. A recusa sai com `recusado: ` na frente e o código `C.SAIDA_RECUSADO`.

### C4 — A biblioteca comum (`pecas/scripts/frentes/comum.sh`)

- `do_projeto <args>`: o git do projeto (`git -C "$RAIZ"`), par do `do_ambiente`.
- `copiar_planos <do_projeto ou do_ambiente> <árvore> <pasta de planos> <destino>`: grava em `<destino>/<pasta de planos>/` os `.md` do primeiro nível, como estão na árvore. É o miolo do `planos_servidor` de hoje, com a mesma recusa a nome com `/`; o `planos_servidor` passa a chamá-la.

### C5 — As frases da recusa, iguais na trava e no commit

- de outra frente: a de hoje.
- sem frente gravada: a de hoje.
- duas frentes: `<arquivo> está em duas frentes do plano <plano>: <minha> (<T>) e <outra> (<T>). Não edite: acerte o plano, que cada arquivo é de uma frente só.`
- frente perdida: `<arquivo> é da frente <frente> (plano <plano>, <T>), que agora está com <nome>. Não edite: confirme com quem conduz esta sessão.`

A ordem da decisão, para um arquivo que tem dono e não é `compartilhado`:

1. há frente gravada, e uma das linhas é dela: barra com "duas frentes" se outra linha é de outra frente do mesmo plano; senão, passa;
2. há frente gravada, e nenhuma linha é dela: barra com "de outra frente";
3. não há frente gravada, e uma das linhas é da frente perdida: barra com "frente perdida", com qualquer número de frentes abertas;
4. não há frente gravada, e há duas ou mais frentes abertas: barra com "sem frente gravada";
5. o resto passa.

O sufixo ` mesmo caso: <id>` continua valendo para todas, com a frente dona como destino.

### C6 — O que o `assumir` diz

- sem `--de`, ou com o nome errado: `frente <frente> está com <nome>. A frente é inteira de uma pessoa só: se ela passou para você, repita com --de "<nome>".`
- pasta com outra frente aberta, plano no projeto: `assumir: esta pasta está na frente <aberta>, que ainda tem tarefa aberta. Termine a <aberta>; para tocar as duas ao mesmo tempo, use outra pasta: git worktree add <pasta> -b frente/<frente> origin/<integração>`; com o ambiente à parte, a mesma frase até `ao mesmo tempo,` e o fim de hoje (`faça outra cópia do projeto: git clone e, nela, npx @bsdesenv/prumo, opção "Usar o ambiente da equipe".`).
- na troca de dono, duas linhas no stdout, antes do prompt:

```text
A frente <frente> passou de <nome> para você, inteira. Aqui só está o que <nome> enviou à <integração>.
Se o branch frente/<frente> está no servidor, o que ficou pelo meio se vê com: git fetch origin frente/<frente> && git log --oneline origin/<integração>..FETCH_HEAD. Para trazer: git cherry-pick <commit>.
```

## Grafo de execução

```plano
limite: 4
devs: 1
justificativa: quatro começos independentes (validador, registro, mapa e assumir); depois o portão é o gargalo, porque as três portas dependem dele, e a revisão absorve quatro por vez
parada: etapa vermelha para a fila; mudança num contrato (C1 a C6) volta à sessão antes de qualquer outra tarefa

### T-3700 — O validador segura o dono, marca o erro e diz a situação [concluida]
- refs: AC-3700
- depende: -
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh, pecas/scripts/frentes/faixa.sh, tests/painel-produto.test.py
- possui: ContratoValidador
- le: -
- contexto: leia antes "Para quem executa", D1 e C1. No segundo passo em sh, a função `conjunto()` guarda os campos da linha `plano` (`nome`, `sit`, `val`, `depois`, `comp`, `propria`) e hoje ignora o 5º, o `devs`: guarde-o. O modo `donos` fica no `END` dela, e `espera()` e `aberta()` já existem. A linha `plano` sai no trecho `if (dados == 2)` do primeiro awk, onde `ciclo` já está calculado. O `conferir_alvo` extrai a situação com um awk: vira a função `situacao_de`, que o modo `--situacao` também usa; o `case` dos modos fica no fim do arquivo, e o cabeçalho lista os modos. `raiz_do_plano()` ganha a primeira linha do `PRUMO_RAIZ`. Os casos novos moram junto dos `plano-invalido-donos` e `donos-reprova-sozinho-avisa`, com o `ab_igual`; esses dois casos têm planos de um dev e continuam como estão. A quinta coluna sai no `print` do `END`, só nas linhas do plano que ficou com erro. Some os casos `situacao-diz-uma-palavra` (os cinco valores, com o plano aprovado sem bloco e o sem tarefa como `execucao`) e `prumo-raiz-vale` (o plano copiado para uma pasta fora do projeto, com `PRUMO_RAIZ`, dá a mesma saída que no lugar). No `faixa.sh`, só a condição do `não conferi`: ela passa a olhar o `$TMP/donos.bruto`, e barra quando o plano desta frente não aparece ou aparece com a quinta coluna. Sem isso, o caso `d6 com um erro de digitação` do `tests/frentes-aparte-ataques.test.py` fica vermelho; esse teste não muda. O resto do `faixa.sh` é da T-3704
- prova: ANTES, `depende: T-999` num plano de dois devs zera o `--donos`; DEPOIS, os donos são os mesmos do plano sem o erro, e a causa sai no stderr. Reprova a versão que segura também o plano de `devs: 1`. O `--donos docs/plans` deste repositório imprime o mesmo de antes
- verifica: sh testar.sh pecas/scripts/verificar.test.sh pecas/claude/hooks/prumo_frente/trava-frente.test.py pecas/scripts/frentes/indice.test.sh tests/frentes-aparte-ataques.test.py
- executor: mecanico

### T-3701 — O registro diz com quem a frente está [concluida]
- refs: AC-3709
- depende: -
- escreve: pecas/scripts/frentes/registro.sh, pecas/scripts/frentes/registro.test.sh, pecas/scripts/frentes/comunicados.sh, pecas/scripts/frentes/frentes.test.sh
- possui: ContratoRegistro
- le: -
- contexto: leia antes "Para quem executa", D6 e C2. Em `registro_vale()`, o ramo "Ex-dono" já tem o nome em `od`: guarde a frente e o nome ali, e imprima as duas linhas onde a consulta sem argumento diz `sem frente gravada`. O cabeçalho do arquivo descreve as saídas: acerte-o. No `comunicados.sh`, a `sessao_ler` lê a saída de `frentes.sh frente` e a joga fora quando o código é 1: ela passa a guardar também a frente perdida e o nome, e os dois subcomandos dizem a frase de C2 sem repetir a regra do ex-dono. Confira com `git grep -n 'está com' -- pecas/scripts/frentes` quem compara a frase antiga
- prova: a Ana, depois do fetch, lê `perdida: <plano>.1` e `com: Beto`; quem nunca gravou frente lê só `sem frente gravada`, byte a byte como antes
- verifica: sh testar.sh pecas/scripts/frentes/registro.test.sh pecas/scripts/frentes/frentes.test.sh pecas/scripts/frentes/assumir.test.sh
- executor: mecanico

### T-3702 — O portão dos planos [concluida]
- refs: AC-3703, AC-3704, AC-3707
- depende: T-3700
- escreve: pecas/scripts/frentes/planos.sh, pecas/scripts/frentes/planos.test.sh, pecas/scripts/frentes/comum.sh, pecas/scripts/frentes/comum.test.sh, pecas/scripts/frentes.sh, pecas/scripts/frentes/uso.sh
- possui: ContratoPortao
- le: ContratoValidador
- contexto: leia antes "Para quem executa", D3, D4, C3 e C4. O módulo segue a forma dos vizinhos (`dono.sh` para a entrada, `indice.sh` para a pasta temporária e os `trap`) e carrega o `comum.sh`. Tirar da lista as FALHA que já existiam se faz em awk, lendo o arquivo de antes no `BEGIN`: `grep -f` de arquivo vazio e o `NR == FNR` com o primeiro arquivo vazio erram. A casca `frentes.sh` e o `uso.sh` ganham o subcomando. Depois de verde, repasse o portão no histórico deste repositório, commit a commit, em todos os que tocam `docs/plans` (`git log --reverse`, com o pai como `<antes>`), num script do scratchpad que não entra no kit, e explique cada recusa: o plano velho aprovado antes de uma regra nascer é esperado; recusa num commit que só marca tarefa é defeito
- prova: um `sed` que troca `proposto` por `aprovado` num plano com FALHA sai 1 com a FALHA na tela; o mesmo plano, já em execução e reprovado antes, deixa marcar tarefa. Reprova a versão que compara só a quantidade de falhas. No histórico do kit até o e676fb7, os 584 commits que tocam plano dão 15 recusas, todas de aprovação ou emenda com erro: nenhum que só marca tarefa, nenhum plano que nunca teve o bloco. Sem plano mudado, menos de 0,1 s
- verifica: sh testar.sh pecas/scripts/frentes/planos.test.sh pecas/scripts/frentes/comum.test.sh pecas/scripts/frentes/frentes.test.sh
- executor: pleno
- decidir: portabilidade: a leitura das árvores e a conta das falhas novas têm de dar o mesmo no dash, no sh do macOS e no awk dele
- justificativa_pleno: o módulo, a casca, o uso e a função comum são uma peça só, e a conta do erro novo não tem template no kit

### T-3703 — A trava segue a ordem nova [concluida]
- refs: AC-3700, AC-3701, AC-3702, AC-3709
- depende: T-3700, T-3701
- escreve: pecas/claude/hooks/prumo_frente/regra.py, pecas/claude/hooks/prumo_frente/trava-frente.test.py
- possui: -
- le: ContratoValidador, ContratoRegistro
- contexto: leia antes "Para quem executa", D1, D2, D6, D7 e C5. `frente_da_sessao()` passa a devolver a frente, a perdida e com quem ela está, lendo as chaves da saída de `frentes.sh frente` com os códigos 0 e 1. Em `barrar_arquivos()`, a decisão do C5 vira uma função só, que recebe as linhas do arquivo e devolve a frase e a frente dona, ou nada; o laço fica com a leitura e o `caso_aberto`. As duas frases novas entram junto das `MSG_`. O cabeçalho do arquivo descreve as regras: acerte-o. Esta sessão roda este arquivo: some a função nova primeiro, e só depois troque o laço por ela, numa edição só
- prova: os casos novos falham no `regra.py` de antes e passam no de agora; os que já existiam passam sem mudar, menos o que descrevia o comportamento antigo, se houver
- verifica: sh testar.sh pecas/claude/hooks/prumo_frente/trava-frente.test.py
- executor: mecanico

### T-3704 — O commit e o envio do código [concluida]
- refs: AC-3700, AC-3701, AC-3702, AC-3703, AC-3705, AC-3709
- depende: T-3701, T-3702
- escreve: pecas/scripts/frentes/indice.sh, pecas/scripts/frentes/faixa.sh, pecas/scripts/frentes/indice.test.sh
- possui: -
- le: ContratoRegistro, ContratoPortao
- contexto: leia antes "Para quem executa", D1 a D4, D6, C3 (as portas) e C5. Em `indice.sh`: `frente_da_sessao()` lê também `perdida:` e `com:`; `so_a_propria()` deixa de valer com frente perdida; em `conferir()`, a saída antecipada e o awk que decide seguem a ordem do C5, com as linhas do arquivo guardadas por posição, e as frases novas entram no laço das mensagens; o `principal()` ganha a porta do commit. Em `faixa.sh`: a porta do envio logo depois do `preparar`; a busca da integração vai para uma função que só busca uma vez, chamada antes do `ler_donos` quando o registro desta pasta é de frente numerada, no mesmo `if` que hoje busca o ambiente à parte, e no lugar de hoje para os outros. A mensagem do `não conferi` manda rodar o `verificar-plano.sh` no arquivo do plano, com o caminho, porque o `--donos` sem pasta só lê `spec/features`. Os cabeçalhos dos dois arquivos descrevem as regras: acerte-os. O `ci.sh` e o `pode-sair.sh` carregam esta biblioteca e não mudam
- prova: os casos novos falham nos arquivos de antes e passam nos de agora; o `git commit` com caminho, com `-a` e com `--amend` passa pelo portão sem erro do git; o commit sem plano mudado fica no máximo 0,1 s mais lento, medido em pares
- verifica: sh testar.sh pecas/scripts/frentes/indice.test.sh pecas/scripts/frentes/frentes.test.sh tests/frentes-aparte.test.py tests/frentes-aparte-ataques.test.py tests/frentes-cenario.test.sh
- executor: mecanico

### T-3705 — O envio do ambiente à parte [concluida]
- refs: AC-3706
- depende: T-3702
- escreve: instalador/ambiente/troca.py, tests/ambiente-troca.test.py
- possui: -
- le: ContratoPortao
- contexto: leia antes "Para quem executa", D3 a D5 e C3 (a terceira porta). `_conferir_e_enviar()` é o ponto único do `enviar` e do `enviar --so`; o `_g()` do arquivo mostra como o git é chamado e com que ambiente. O portão entra depois do tratamento dos achados e antes do `_aviso()`. A chamada tem prazo, não lê o teclado, e o que o `frentes.sh` não consegue dizer (código diferente de 0 e 1) não prende o envio
- prova: com um plano em execução que ganhou FALHA, o servidor continua no commit de antes e a tela traz a FALHA; tirada a chamada ao portão, o caso falha
- verifica: sh testar.sh tests/ambiente-troca.test.py tests/ambiente-enviar-so.test.py tests/ambiente-dois-devs.test.py
- executor: pleno
- decidir: código não lido: como o `troca.py` acha a raiz do projeto e que variáveis de ambiente do git ele tira ao chamar outro programa

### T-3706 — O mapa de tarefas de todos [concluida]
- refs: AC-3711, AC-3712
- depende: -
- escreve: pecas/hooks/post-commit, pecas/hooks/mapa.test.sh, instalador/painel/historia.py, tests/painel-historia.test.py, instalador/ambiente/ponte.py, tests/ambiente-ponte.test.py
- possui: -
- le: -
- contexto: leia antes "Para quem executa". No `post-commit`, `plano_pede_tarefa()` põe o mapa local na frente dos planos e o reconhece por não estar em `docs/` nem `spec/`: o `docs/plans/mapa-tarefas.tsv` entra junto, e os dois mapas passam a se reconhecer por não terminarem em `.md`. No painel, `_mapa()` lê os dois arquivos do mesmo formato (`<T-NNN>`, tabulação, `<sha>`); a raiz de onde os planos saem está no `lugar`, e um arquivo que falta não é erro. No `ponte.py`, `publicar_mapa()` troca o `open(destino, "w")` pela gravação inteira que o `instalador/borda/gravacao.py` já tem, se ela serve sem mudar; se não serve, pelo mesmo jeito do `local.py`
- prova: com a tarefa da Ana só no `.tsv`, o commit comum do Beto não recebe aviso e o painel mostra os commits dela na tarefa; os três casos falham no código de antes
- verifica: sh testar.sh pecas/hooks/mapa.test.sh tests/painel-historia.test.py tests/ambiente-ponte.test.py
- executor: mecanico

### T-3707 — O `assumir` diz como seguir [concluida]
- refs: AC-3710
- depende: -
- escreve: pecas/scripts/frentes/assumir.sh, pecas/scripts/frentes/assumir.test.sh
- possui: -
- le: -
- contexto: leia antes "Para quem executa" e C6. As recusas estão no passo (6), "O dono", e na conferência de `registro_atual` antes do passo (5). A troca marca `troca=1`, e o prompt sai na última linha do arquivo, `cat "$TMP/prompt.md"`: as duas linhas vão logo antes dela, com o nome que estava no plano (`OD`). O caso do homônimo com outro e-mail (`dono` igual a 3) não muda
- prova: o `assumir` sem `--de` imprime um comando que, copiado, funciona; na troca, as duas linhas vêm antes do prompt, e sem troca a saída é a de antes, byte a byte
- verifica: sh testar.sh pecas/scripts/frentes/assumir.test.sh pecas/scripts/frentes/prompts.test.sh
- executor: mecanico

### T-3708 — Três pessoas, uma sai e volta [concluida]
- refs: AC-3708, AC-3709
- depende: T-3703, T-3704, T-3705, T-3707
- escreve: tests/frentes-saida.test.py, tests/frentes-aparte/apoio.py
- possui: -
- le: ContratoRegistro, ContratoPortao
- contexto: leia antes "Para quem executa" e os AC dos `refs`. O ambiente à parte tem bancada pronta em `tests/frentes-aparte/apoio.py` (`Cena`, `Pessoa`, `assumir`, `frentes`, `salvar_e_enviar`), com um plano de duas frentes: some a terceira pessoa sem mudar os testes que já a usam. O modo com o plano no projeto não tem bancada de três pessoas: um repositório comum, um clone por pessoa e os ganchos do kit ligados. A trava se chama direto, com o JSON do Edit na entrada. Some um caso em que o Beto, com o plano no ambiente à parte, aprova por script um plano com FALHA e a Ana, ao receber, não vê o erro
- prova: os três casos do AC-3708 e o do AC-3709 passam nos dois modos; com o `registro.sh` de antes, o do AC-3709 falha
- verifica: sh testar.sh tests/frentes-saida.test.py tests/frentes-aparte.test.py tests/frentes-aparte-ataques.test.py
- executor: pleno
- decidir: pergunta: a cena com o plano no projeto nasce na mesma bancada do `apoio.py` | dentro do teste novo, pequena, se nenhum outro teste a usar
- motivo_depende: a cena roda a trava, o commit, os dois envios e o `assumir` já prontos, e é ela que prova o conjunto

### T-3709 — O que a pessoa e o assistente leem [concluida]
- refs: AC-3714
- depende: T-3704, T-3705, T-3706, T-3707
- escreve: docs/DOCUMENTACAO.md, pecas/spec/SKILL.md, docs/plans/README.md, CHANGELOG.md
- possui: -
- le: ContratoPortao
- contexto: leia antes "Para quem executa", as Decisões, os Limites aceitos e C2, C3, C5 e C6. Na `docs/DOCUMENTACAO.md`, na parte das frentes: o parágrafo "Commit que recusa arquivo de outra frente", que hoje diz que a lista dos donos deixa de fora o plano que reprova; o "Faixa não enviada"; a lista das recusas do `assumir`; e a seção nova "Quando alguém sai no meio do plano" (quem sai envia o que tem, e o que ficou pelo meio no branch da frente; quem fica termina a sua e assume a inteira; quem volta lê com quem ela está e a retoma com `--de`, ou grava com `--nome` se o nome do plano é só outra grafia do seu; a fundação). Na `SKILL.md`, os itens "A frente do dev" e "A frente com o plano no ambiente à parte": o segundo manda usar outra cópia a quem vai pegar outra frente, e passa a dizer que isso é para tocar as duas ao mesmo tempo. No `docs/plans/README.md`: saem da fila as pendências que este plano fecha (quem perdeu a parte, a gravação do `ponte.py`, a `trava-aprovacao` e o mapa de tarefas com dois devs), a linha deste plano fica com a situação dele, e a 1.12.0, que o texto ainda diz à espera da publicação, saiu em 30/12/2026. No `CHANGELOG.md`, os rascunhos do que muda para quem usa, no modelo dos das versões anteriores (`git log -p -- CHANGELOG.md`), sem número de versão
- prova: quem lê só a seção nova sabe o que rodar em cada caso, e os comandos dela, copiados, funcionam na cena da T-3708; nenhum texto do kit ainda diz que o plano com erro solta os donos
- verifica: sh testar.sh tests/skill-spec.test.py tests/doc-ambiente.test.py
- executor: pleno
- decidir: pergunta: o rascunho das novidades entra numa seção sem versão no topo do CHANGELOG | espera o commit de versão, com o texto guardado neste plano, conforme as versões anteriores fizeram
- motivo_depende: o texto descreve o comportamento pronto, com as frases que saem na tela

### T-3710 — O fecho: quem atualiza recebe, e a safety-net é a mesma [concluida]
- refs: AC-3713, AC-3715
- depende: T-3708, T-3709
- escreve: tests/atualizar-frentes.test.py
- possui: -
- le: -
- contexto: leia antes "Para quem executa", D4 e D8. O projeto na versão anterior se monta como os outros testes de atualização montam (`tests/atualizar-caracterizacao/base.py`); os ganchos copiados uma vez só (`frente-commit`, `frente-trailer`, `post-merge`, `spec-acompanha`) ficam os da 1.12.0. Uma vez, à mão, prove com a tag `v1.12.0` de verdade: instale num projeto descartável, atualize com esta árvore e commite um plano reprovado; a saída vai para a `## Execução`. Se a conta de arquivos do instalador mudou, confira os testes do site e do README que a citam
- prova: o caso falha quando o `frentes/planos.sh` não é copiado; a suíte inteira passa; o `git diff` da AC-3715 é vazio
- verifica: sh testar.sh
- executor: pleno
- decidir: código não lido: como os testes de atualização montam um projeto na versão anterior sem baixar nada
- motivo_depende: é a prova do conjunto, e só vale com o código e os textos prontos

### T-3711 — Quem terminou a frente envia o que falta [concluida]
- refs: AC-3705, AC-3715
- depende: T-3710
- escreve: pecas/scripts/frentes/registro.sh, pecas/scripts/frentes/registro.test.sh, pecas/scripts/frentes/indice.sh, pecas/scripts/frentes/faixa.sh, tests/frentes-saida.test.py, docs/DOCUMENTACAO.md, CHANGELOG.md
- possui: -
- le: -
- contexto: leia antes "Para quem executa", C2 e C3. Com o plano à parte, quem marca a última tarefa da frente antes do `git push` é barrado nos próprios arquivos: o registro deixa de valer aqui, e o dono sai do servidor, onde a tarefa ainda está aberta. A tela manda gravar a frente, e gravar não resolve. No `registro_vale`, o ex-dono se confere antes da conta das tarefas abertas; sem tarefa aberta e com o dono igual, o `frente` diz `concluida:`. O `frente_da_sessao` do `indice.sh` a lê, e só o `faixa` a usa, no lugar da frente que não vale. O commit e a trava de edição não mudam. Na documentação, em "Quando alguém sai no meio do plano", sai a frase que manda desmarcar a tarefa; a ordem de marcar depois do envio fica, porque a marca diz aos outros que o código já está lá
- prova: com o plano à parte, a última tarefa marcada e por enviar, o `faixa` sai 0 nos arquivos da frente e 1 no arquivo de outra; tirada a linha do `faixa`, o primeiro caso falha; quem marcou tudo numa frente que outra pessoa assumiu lê `perdida:`, e não `concluida:`
- verifica: sh testar.sh
- executor: mecanico
- motivo_depende: a bancada e o fecho acharam o caso, e a suíte inteira roda de novo com ele
```

## Comunicados

## Execução

T-3710, em 31/12/2026: `sh testar.sh` inteira, com 201 harnesses verdes em 352 s, saída 0; o `git diff` da AC-3715 saiu 0.

T-3711, em 31/12/2026, pelo `mecanico`, com o diff conferido pela sessão: `sh testar.sh` inteira num clone, com 201 harnesses verdes, saída 0; o `git diff` da AC-3715 saiu 0. Sem a linha do `faixa.sh`, o caso novo falha com o plano à parte.

Fecho, em 31/12/2026:

- `ci: não enviado (c40bebb)`, de `frentes.sh ci --fechar`: o `desenv` está 25 commits à frente do `origin/desenv`, e o envio é do dono. A sessão fecha o plano assim porque o [311226-2](311226-2-o-comando-no-projeto.md) sai na mesma versão: o CI do Linux e o do macOS conferem o conjunto depois do envio e antes da tag.
- `python3 pecas/claude/medir-consumo.py`, Claude Code, histórico inteiro: 38421 chamadas, US$ 2583.46; delegação 72.9% (meta 50%); lote 71.6% de respostas com uma ferramenta (meta abaixo de 60%, violada).

Depois do fecho, em 31/12/2026:

- O CI do d67ab4f, enviado com o sim do dono, reprovou o `shellcheck` fixado: sete avisos em `planos.sh`, `planos.test.sh` e `indice.sh`, de estilo. O `testar.sh` não roda esse passo. Corrigido no 0dee1cb, com o mesmo passo do CI rodado aqui.
- O juiz da trava do 311226-2 achou um defeito anterior a este plano: com o sistema em UTF-8, um byte de outra codificação no plano fazia o `grep` do validador parar ali, e a lista de donos saía cortada, sem aviso. O validador passou a fixar `LC_ALL=C`, como os scripts vizinhos. Nos 84 planos do repositório, a saída nos três idiomas é igual byte a byte.

Nas etapas 1 e 4, a suíte falhou uma vez cada no `tests/instalar-equipe.test.py`, em casos diferentes. A causa não é do produto: um commit no kit no meio da suíte muda a versão que o `instalar` grava no projeto, e aí há mesmo o que enviar. Provado com um commit vazio entre duas rodadas do instalar; sem ele, 36 repetições verdes. Desde a etapa 4 a suíte inteira roda num clone próprio.

A prova com a tag `v1.12.0` de verdade, num projeto descartável instalado com ela e atualizado com o b139451 (`aplicado: 23 peca(s)`, saída 0, os mesmos ganchos):

- plano com o bloco e reprovado, aprovado agora: na 1.12.0 o commit sai 0; depois de atualizar, sai 1:

```text
o plano docs/plans/pedido.md traz erro novo, e plano em execução não sai assim:
FALHA  pedido.md: campo de cabecalho desconhecido: erro_a
Conserte o plano, ou volte o status dele para proposto, e repita.
```

- plano datado sem o bloco, aprovado: commitado, saída 0;
- plano em execução com erro desde a 1.12.0: marcar uma tarefa sai 0, e um erro novo nele sai 1, só com o novo na recusa.

## Conferência

Painel: 2 juízes · coerência e execução · trava e segurança, em 31/12/2026. A trava roda sobre o diff da T-3700, da T-3703 e da T-3706, depois da etapa 2.
Acima do painel: o desenho passou antes por um juiz, porque muda quem é dono de um arquivo.

- desenho · juiz-medio · segue com ajustes, oito achados
- coerência e execução · juiz-medio · 1 BLOQUEIA, 2 CORRIGE, 1 NOTA

Aceitos: do desenho, o `faixa` que compara desde a base comum, o plano velho esquecido que não prende quem trabalha só, os planos de pastas diferentes com o mesmo arquivo, a situação num modo próprio do validador, a tarefa sem frente fora dos donos, e a mensagem que mandava voltar para `proposto`, que saiu. Da coerência, os quatro: o teste `d6`, que a D1 viraria (a quinta coluna), a busca antes de ler a frente, o plano sem tarefa que virava `concluido`, e o merge seguido de `git push` à mão, que virou limite.
Rebatidos: do desenho, barrar quem apaga ou renomeia um plano em execução: é ato explícito, e aparece no diff.
Ao dono: o que o fechamento deixou, com a decisão da sessão pela regra dele de não criar artifício para caso extraordinário: o plano aprovado por script já sem o bloco passou a barrar (C1), e a cerca perdida no meio do bloco ficou como limite.
Fechamento: juiz-medio · não fecha, com 0 BLOQUEIA e 2 CORRIGE, os do item de cima.
- trava e segurança (T-3700, T-3703, T-3706) · juiz-forte, depois da T-3703 · 0 BLOQUEIA, 3 CORRIGE, 1 NOTA

Em 31 cenários da trava, velha contra nova, nenhum ficou mais frouxo; passaram a barrar o ex-dono e o arquivo em duas frentes.
Aceitos: as duas leituras novas do mapa que viaja só abrem arquivo comum, porque um link para um dispositivo prendia o commit e o painel (T-3706); e a palavra de status errada, que soltava o plano calado, com a emenda abaixo (T-3700). A nota, o nome de pessoa em outra codificação, vai com a T-3802 do 311226-2, que já grava o mesmo arquivo da trava.
Limites que ficam: as leituras antigas do mapa (`assumir`, medidor e ambiente) seguem como eram; e um plano velho ainda `aprovado` e de bloco vazio conta como em execução, e com ele o repartido com erro deixa de ser o único da D1. O portão barra o erro na porta.
- o portão e as três portas (T-3702, T-3704, T-3705) · juiz-forte, depois da etapa 3 · 0 BLOQUEIA, 4 CORRIGE, 4 NOTA

Subiu para BLOQUEIA na triagem: o portão recusava o plano aprovado que nunca teve o bloco `plano`, e esse é o fluxo que a `SKILL.md` ensina e a `trava-aprovacao` deixa passar de propósito. A regra passou a ser a dela: só conta o plano que tem, ou tinha, o bloco. O repasse do histórico não denunciou, porque aqui quase todo plano tem o bloco.
Aceitos: a recusa diz a saída a quem está entrando em execução; a contagem dentro da falha não faz outra falha; os testes que passavam por fora voltaram à porta de verdade; o plano trocado por link; a docstring do `portao.py`.
Viraram limite escrito: a falha que só aparece depois da anterior, renomear plano com erro velho e o nome com quebra de linha. O custo fica: 0,1 s a mais com 1 plano na pasta e 1,2 s com 80, só no commit que toca plano.
Fechamento: juiz-forte · não fecha, com 0 BLOQUEIA e 1 CORRIGE: a comparação ignorava todo número da falha, e `frente 3 sem tarefa` escondia `frente 2 sem tarefa`. Passou a ignorar só a contagem, com o caso no teste. Dispensado: a última linha, com um plano entrando e outro já em execução, serve só ao que entra; quem segue nos dois lê a frase certa na volta. E o exemplo de bloco dentro de outra cerca conta como bloco, como na `trava-aprovacao`.
Emenda de 31/12/2026, decidida pela sessão: a etapa 2 e o juiz acharam que uma palavra errada no status (`aprovadp`) dava `fora`, passava pelo portão e tirava o plano da proteção, contra o AC-3707. A palavra que o prumo não conhece passou a valer `sem`, no validador, e o portão não mudou de regra. O repasse dos 584 commits com a função nova deu as mesmas 16 recusas.
Emenda de 31/12/2026, decidida pela sessão: a bancada da T-3708 achou que, com o plano à parte, quem marca a última tarefa antes do `git push` é barrado nos próprios arquivos, e que a saída dita na tela não resolve. Entrou a T-3711, com o item novo do AC-3705. Sem juiz: quem escreve é o `mecanico`, e a sessão confere o diff. A outra observação da bancada fica como está: na segunda troca de mãos da mesma frente, a dica do `assumir` aponta o branch de quem saiu primeiro, e a documentação já manda usar outro nome.
Emenda de 01/01/2027, decidida pela sessão no preparo da 1.13.0: o juiz das novidades achou que quem editou uma peça de conferência (o grupo `verificadores`) recebia o portão novo com o validador velho, e todo commit de plano em andamento era recusado. As quatro peças passaram ao grupo `frentes` do `maquina.json`, e agora chegam ou esperam juntas. A D8 segue valendo no que importa: nenhuma peça nova no `maquina.json` e nenhum gancho novo. A prova é o caso do projeto editado no `tests/atualizar-frentes.test.py`.
O falso bloqueio, que os dois juízes deixaram sem sonda: um protótipo do portão, com a regra final do C1, repassou os 584 commits do histórico que tocam plano e recusou 16, todos de aprovação ou emenda com erro. Nenhum que só marca tarefa.

## Aprovação

Ordem do dono em 31/12/2026: "Vc precisa fechar as brechas desse assunto de maneira profissional, sem gambiarras, de maneria componentizada, cleancode, escalável, ajustável, de manutenção fácil e totalmente funcional. Entregue o perfeito."
Sobre quem sai no meio, no mesmo dia: "a frente é indivisível" e "assumir depois de terminar a dele, é isso né? Não vamos criar artificios mirabolantes para resolver casos extraordiários."
O dono leu as decisões resumidas na conversa, não este arquivo. Push, merge, tag e publicação continuam dele.

