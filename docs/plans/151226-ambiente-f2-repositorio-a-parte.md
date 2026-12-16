# Ambiente F2: o repositório à parte, o comando `ambiente` e a ponte

> 15/12/2026 · kit `prumo` · arquivo vivo · status: concluído em 16/12/2026 · devs: 1 ·
> Executa a F2 do parecer `docs/plans/101226-ambiente-fora-do-repositorio.md` (o cenário 4), que o dono aprovou em 14/12/2026 ("vamos implementar"). O porquê, os cenários e as rodadas de juízes do desenho estão no parecer e não se repetem aqui. As linhas citadas foram reancoradas em 15/12/2026, no HEAD 380d1a7, depois da F1 (141226-2) e do 091226.
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado; a contagem de harnesses vai na seção Execução.

pode sair: sim — a fase fechou em 16/12/2026 (86a1eac), e o ambiente sai como 1.7.0, pelo dono.

## Contexto

A F1 deixou o destino "repositório à parte" reservado. O `instalador/destinos.py:26` o cita num comentário, os valores são só `projeto` e `maquina` (`:14-15`), e o `_validar` (`:71-76`) recusa o resto. Um `kit.json` com `aparte` hoje é ignorado em silêncio (`instalador/acoes.py:221-230`, `instalador/respostas.py:307-310`, `instalador/git.py:132-134`, `instalador/tela/escolhas.py:24-25`); só a flag recusa (`instalar.py:540-541`). O comando `prumo ambiente` não existe (`bin/prumo.mjs:114` lista `instalar`, `atualizar`, `remover`, `problemas` e `caminho`), e o kit não tem varredor de segredo: a lista de termos vive só em `manutencao/`. Com o plano fora do git do código, a linha citada sai "não conferida" (`pecas/scripts/verificar-plano.sh:558-581` e `:602-605`), e o medidor só lê o mapa local (`pecas/claude/medir-consumo.py:809-848`). Com o plano noutro repositório, as duas medidas ficam sem ponto de partida.

A F2 entrega o cenário 4 para um dev, numa ou mais máquinas. São cinco peças: o repositório sobreposto fora do projeto, o comando que o opera, as barreiras que só deixam o ambiente entrar, a varredura antes de cada envio e a ponte que liga cada commit do ambiente ao commit do código. Quem não escolhe o atalho 4 não sente nada.

## Fora de escopo

- **As frentes no cenário 4:** os dois canais e a função única do `comum.sh`, o `receber` automático no `assumir` e no começo da etapa, o refaz em worktree no `enviar`, o `--force-with-lease`, a prova do squash, os comunicados por frente, a troca do mapa no squash e o adaptador de forja. São da F4. Até lá o `assumir` continua recusando o plano fora do git do projeto (`pecas/scripts/frentes/assumir.sh:246` e `:521`), e o cenário 4 serve a um dev.
- **O kit usando o cenário 4** (a migração das duas máquinas, os testes que leem `docs/plans`, os commits neutros): F3.
- **A trava do safety-net para o push ao remoto do ambiente fora do `enviar`**, e as do `gh` e do `glab`: F4, numa tarefa de trava só, sobre a guarda de comandos (161226), que substituiu o leitor do 141226-3; o parecer da guarda ainda não diz em que fase essa regra entra. O parecer não apoia a barreira no safety-net, que só barra acidente; na F2 a barreira é o comando, e os ganchos do sobreposto são a segunda camada. Hoje o push de projeto nem passa pela trava (`pecas/claude/hooks/safety-net.sh:1214`).
- **O aviso no fim da resposta** ("N commits do ambiente não enviados", a ligação quebrada): F4, onde o envio passa a ser automático. Na F2, quem mostra é o `estado`.
- **O `pode-sair` com o plano no sobreposto** (o intervalo pela tag do código, o passo 7 do parecer): F4. Até lá ele segue dizendo "mudança desde a tag não conferida: o plano não está no git" (`pecas/scripts/frentes/pode-sair.sh:117`), o que continua verdade.
- **A cópia do comando dentro do projeto**, para os scripts das frentes chamarem o `receber`: F4. Na F2 o comando roda do pacote (`prumo ambiente ...` ou `npx @bsdesenv/prumo ambiente ...`).
- **O reencontro da tarefa pelo patch-id** no medidor e no `pode-sair`, quando o mapa falta (o buraco 7 do parecer): F4. Na F2, a tarefa sem entrada no mapa continua dita como não medida.
- **O endereço do branch e do MR no aviso de envio:** F4, com o adaptador de forja. Na F2, o aviso leva o que a ponte grava (o host, o grupo e o projeto do código, e a integração).
- **O worktree ligado do projeto:** o sobreposto tem um `core.worktree` só, e um worktree novo não traz o ambiente (buraco 8 do parecer). A documentação avisa.
- **O CHANGELOG, a versão, a tag e a publicação:** são do dono. A F1 também não escreveu o CHANGELOG.
- **Commit deste plano:** o dono decide quando.

## Decisões

- **Do dono, em 15/12/2026:** a F1 e a F2 saem na mesma versão. A F1 ainda não foi publicada (o topo do CHANGELOG é a v1.6.2), e a versão, a tag e a publicação continuam com o dono. Do dono, em 16/12/2026: o ambiente sai sozinho como 1.7.0, antes da guarda (1.8.0).

Tomadas pela sessão em 15/12/2026 (delegadas, de baixo risco), com o desenho do parecer como fonte:

- **Onde mora o sobreposto e como o projeto o acha.** Em `$HOME/.prumo/ambientes/<nome>.git`. O `<nome>` é o nome da pasta do projeto, um hífen e 8 hexadecimais do sha1 do caminho real. Duas cópias do mesmo projeto na mesma máquina têm ambientes diferentes, porque o `core.worktree` é um só. A ligação mora nos dois lados, fora de qualquer árvore:
  - no projeto, `prumo.ambiente=<git-dir>` no `.git/config` local;
  - no sobreposto, `core.worktree=<projeto>`, `core.bare=false`, `status.showUntrackedFiles=no` e `prumo.projeto=<projeto>`.

  Nenhum `.git` novo entra na pasta do projeto. Fora de um repositório git o atalho 4 recusa e diz por quê: a ligação precisa do `.git/config` do projeto. O `iniciar` é idempotente: com a ligação feita, confere e conserta o `core.worktree` (o projeto que mudou de pasta).
- **O comando tem sete subcomandos:** `iniciar`, `clonar`, `estado`, `salvar`, `enviar`, `receber` e `remoto`. O `remoto` não estava no parecer. Ele entra porque escolher o servidor é o ponto de consentimento da saída de dado e precisa de um lugar só. O `enviar --aceitar` (ver "A varredura") também é novo em relação ao parecer. Todo git do sobreposto passa `--git-dir` e `--work-tree` e tira `GIT_DIR`, `GIT_WORK_TREE` e `GIT_INDEX_FILE` do ambiente do processo, para não cruzar com o git do projeto quando roda dentro de um hook. O código mora em `instalador/ambiente/`. A entrada é `ambiente.py` na raiz, como a dos outros comandos (`bin/prumo.mjs:200`).
- **Os códigos de saída:**
  - 0: feito, ou nada a fazer;
  - 1: recusado, com o motivo (a varredura achou, o ambiente é de outro projeto, o `clonar` pisaria arquivo, o remoto sem terminal, o projeto sem grupo à parte);
  - 2: uso inválido;
  - 3: não mexeu, porque o outro lado andou (o `receber` com divergência ou árvore suja, o `enviar` rejeitado por não ser avanço);
  - 4: o servidor não respondeu.

  O `estado` sai sempre 0: divergência é alerta.
- **O remoto é escolha do dev, no terminal, e o envio só vai ao host confirmado.** O padrão é sem remoto (QF-003 do parecer).
  - O `remoto <url>` é o único caminho para escolher o servidor. Ele mostra o aviso de saída de dado e pede confirmação num terminal; sem terminal, recusa (saída 1) e diz que quem escolhe é o dev.
  - A confirmação grava o host normalizado da URL de envio em `<git-dir>/prumo/remoto-confirmado`. O `clonar` grava ali o host de onde clonou.
  - O `enviar` e o `pre-push` comparam esse host com o da URL de envio efetiva (`remote get-url --push ambiente`, que segue o `pushurl`) e recusam (1) quando diferem ou quando não há confirmação. Um `remote add` pelo git cru não basta para enviar.
  - Uma URL nova pelo `remoto` apaga os refs de rastreio `refs/remotes/ambiente/*` e pede a confirmação de novo.
  - No sobreposto, o remoto se chama `ambiente` e o ramo é `main`. A URL com credencial embutida é aceita, porque o git precisa dela, mas nunca é impressa, e o aviso sugere o gerenciador de credenciais.
  - O limite fica dito na documentação: o git cru com os ganchos desligados contorna o comando e os ganchos, e a trava de acidente para ele é da F4.
- **A barreira é o comando; os ganchos do sobreposto são a segunda camada.** O `salvar` e o `enviar` forçam `-c core.hooksPath=<git-dir>/hooks`, que vence um `core.hooksPath` global do dev. O `enviar` confere os caminhos e varre **antes** do push, no próprio processo. O `pre-commit` e o `pre-push` do git-dir repetem a conferência para quem usa o git cru. O que pode entrar está em `<git-dir>/prumo/caminhos`, que o kit grava a partir dos grupos `aparte`: primeiro as entradas permitidas, depois as negadas (`!.claude/settings.local.json`, `!.claude/hooks/safety-net.log` e os artefatos de execução), e os ganchos e o `enviar` conferem as duas. O `salvar` não usa um `add -A` solto: lista os arquivos novos pelo `ls-files -z -o -X <git-dir>/info/exclude` com o pathspec permitido e as negadas excluídas, e os põe no índice com `--literal-pathspecs add -f --pathspec-from-file=<lista> --pathspec-file-nul` (o `.gitignore` do projeto vale para o git do código, não para o ambiente: um `.gitignore` que ignora `docs/plans/` não pode esconder o plano). O `-z` é obrigatório: sem ele o git aspa o nome com acento ou quebra de linha e o `add` falha. Os arquivos já rastreados e mudados ou apagados entram pela lista do `ls-files -z -m -d` com o mesmo pathspec, passada ao `add -u --pathspec-from-file --pathspec-file-nul`; o `add -u` direto com o pathspec inteiro não serve, porque uma entrada de `prumo/caminhos` que não existe no projeto (`.opencode`, `.mcp.json`) derruba o comando todo. Um `.gitignore` do projeto em lista branca (`*`, `!*.py`) vence o `/*` do `info/exclude` do sobreposto, e o juiz de trava provou que o `add -A` levava o código.
- **O `info/exclude` do sobreposto** tem três partes, nesta ordem:
  - `/*`;
  - a negação de cada caminho dos grupos `aparte`, com as pastas-pai (para `docs/plans/`: `!/docs/`, `/docs/*` e `!/docs/plans/`);
  - o que é desta máquina e nunca vai: `.claude/settings.local.json` (de cada dev, `instalador/borda/settings.py:52`), `.claude/hooks/safety-net.log` (`pecas/claude/hooks/safety-net.sh:24`) e os artefatos de execução que a cópia já descarta (`instalador/respostas.py:185-191`).

  Um grupo `projeto` nunca entra nas negações, para não ficar versionado nos dois repositórios. O arquivo novo do ambiente se conta pelo `ls-files -o -X <git-dir>/info/exclude` com o pathspec permitido (o `--exclude-standard` leria o `.gitignore` do projeto, que em lista branca esconde o plano: provado na T-2306), nunca pelo `status`, que o `status.showUntrackedFiles=no` deixa calado.
- **A spec à parte exige os planos à parte.** O `spec` em `aparte` com os planos em outro destino é recusado, com a mensagem, como a F1 recusa a spec na máquina com os planos no projeto. Com os planos no projeto, o `spec/` iria ao `fora` e o `spec/estado.md` ao `liberar`; com os planos na máquina, a negação `!/spec/` levaria o `spec/estado.md` ao sobreposto. O caso contrário (spec no projeto, planos à parte) vale: o `spec/estado.md` sai do git do código e entra no sobreposto pelas pastas-pai.
- **A varredura** é um módulo novo, só com a biblioteca padrão, porque vai copiado ao `<git-dir>/hooks/`:
  - **segredo:** os formatos conhecidos (cabeçalho de chave privada PEM, chave da AWS `AKIA`, tokens do GitHub `ghp_`, `gho_`, `ghu_`, `ghs_`, `ghr_` e `github_pat_`, do GitLab `glpat-`, do Slack `xox`, do Google `AIza`), a URL com usuário e senha, e o valor atribuído a uma chave cujo nome termina em `password`, `passwd`, `senha` ou `pwd` (8 caracteres ou mais) ou em `token`, `secret`, `api_key`, `apikey` ou `chave` (16 ou mais), sem distinguir maiúsculas: `GITHUB_TOKEN` e `db_password` contam;
  - **termo:** a lista do projeto, em `<git-dir>/prumo/termos`, um termo por linha, sem distinguir maiúsculas, nunca versionada. A lista do mantenedor do kit (`prumo.termos`, de `manutencao/`) não serve aqui: ela acusaria o nome da instituição no ambiente da própria instituição;
  - **o que se olha:** cada commit que vai sair, porque o histórico vai junto. No `enviar`, a faixa se mede depois de buscar o `main` do remoto, porque o rastreio local pode estar velho (o juiz de trava provou: com a URL trocada, a faixa saía vazia e o servidor novo recebia tudo sem varredura); sem o ramo no servidor, vai o histórico inteiro. No `pre-push`, cada faixa da entrada padrão do gancho, de qualquer ramo, e o histórico inteiro do sha local quando o sha remoto é zero ou não existe aqui. Cada commit se lê com a mensagem, os trailers e as linhas somadas do diff contra cada pai (`git log -p -m --root`), para o commit raiz e o de merge não saírem vazios;
  - **o binário** é achado, e recusa como os outros, salvo `--aceitar`: PDF, docx e UTF-16 levam texto que a varredura não lê;
  - **o achado** recusa o envio e diz o commit, o `arquivo:linha`, o tipo e o valor mascarado (só os 4 primeiros caracteres). O `enviar --aceitar` só vale num terminal. Ele grava a impressão de cada achado (commit, caminho, linha e tipo) em `<git-dir>/prumo/aceitos` e o motivo em `<git-dir>/prumo/escapes`, e o `pre-push` respeita os aceitos. Sem terminal, recusa. Os arquivos `termos`, `aceitos` e `escapes` são texto simples, do dev: por isso o aviso de cada envio e o `estado` listam os aceitos em vigor, o `estado` alerta quando a lista de termos está vazia, e a documentação diz de quem eles são;
  - **as fixtures** montam o segredo falso em tempo de execução, por concatenação. Assim o repositório público do kit nunca guarda um literal que a proteção de push do GitHub barraria.
- **O aviso de cada envio** diz o host normalizado da URL de envio efetiva (`get-url --push`), quantos commits vão, os aceitos em vigor, os arquivos (até 20, depois "mais N") e os metadados da ponte que vão junto: o host, o grupo e o projeto do código, e a integração. É aviso, não pergunta. O consentimento é a escolha do remoto, e o envio automático da F4 não pode parar esperando resposta.
- **A ponte** vai em três trailers em cada commit do `salvar`: `Codigo-HEAD`, `Codigo-Origem` e `Codigo-Integracao`.
  - Vazios, eles querem dizer "sem código ainda", e o `salvar` não falha por isso. Cada trailer vale pelo que tem: o `Codigo-HEAD` vem do commit e fica vazio só no projeto sem commit; o `Codigo-Origem` fica vazio sem `origin`; a `Codigo-Integracao` fica vazia sem `origin` ou sem a linha `integracao:`. Projeto com commit e sem `origin` grava o `Codigo-HEAD` e deixa os outros dois vazios, e a linha citada da T-2304 já se mede por ele.
  - O `origin` se normaliza para `host/caminho`, sem usuário, senha, porta, consulta nem `.git`. A URL `https` com usuário e senha embutidos, porta e consulta, a `ssh://` com usuário e porta, e a forma `git@h:g/p.git` viram todas `h/g/p`. Um caminho local fica como o caminho real.
  - A integração é a linha `integracao:` do `spec/convencoes.md`, a mesma que o `pecas/scripts/frentes/comum.sh:15-18` lê.
- **A linha citada pela ponte.** Vale para o plano fora do git do código e rastreado no sobreposto ligado. A base é o `Codigo-HEAD` do último commit do sobreposto que tocou o plano, e a comparação é `git diff <base>..HEAD -- <arquivo>` no código, como hoje. Sem `Codigo-HEAD`, sai "linha citada não conferida: o plano foi salvo antes de existir código". Com o commit ausente no código, sai "linha citada não conferida: o commit <sha curto> do código não existe aqui". A classe e a regra de um aviso por plano não mudam. O `Codigo-HEAD` chega de qualquer escritor do servidor do ambiente: só vale se casa `^[0-9a-f]{7,40}$`, e entra entre aspas no comando. O que não casa sai como "linha citada não conferida: a ponte do plano não é um sha". O juiz de trava provou a injeção pelo comando que o awk monta hoje sem aspas (`pecas/scripts/verificar-plano.sh:569`). O `clonar` e o `estado` validam o sha do mesmo jeito.
- **O mapa segue o fato.** O `salvar` leva ao `docs/plans/mapa-tarefas.tsv`, no formato do mapa local (`T-NNN<TAB>sha`), só as linhas do mapa local cujo sha está em algum `refs/remotes/` do código. O resto fica pendente no mapa local. Nenhum sha vence: a tarefa com dois shas publicados (um commit de correção depois do primeiro) leva as duas linhas, porque o mapa local já guarda as duas e o medidor soma por sha, não por tarefa. Só a linha igual (mesma tarefa e mesmo sha) não se repete. Isso só vale com o grupo `planos` em `aparte`. O medidor lê a união do mapa local com esse arquivo, e a tarefa sem entrada nos dois continua dita como não medida.
- **O remover desliga e não apaga o sobreposto** (a decisão que o pedido deste plano deixou aberta). O sobreposto é o histórico do dev, talvez com commits que ainda não saíram, e apagá-lo não se desfaz.
  - O remover tira a ligação do projeto (`git config --unset prumo.ambiente`) pela ação `desconfig` que já existe (`instalador/remocao.py:370-372`) e deixa o `<git-dir>` intacto.
  - O relatório diz onde o sobreposto está, quantos commits não foram enviados (ou "sem remoto") e o comando para apagá-lo à mão. Nenhuma flag apaga.
  - Um `instalar` depois, na mesma pasta, religa o mesmo sobreposto (o nome é o mesmo) e não salva nada sozinho. Se a árvore difere do último commit, ele mostra a diferença e deixa ao dev.
- **A troca pelo `atualizar --escolhas`.**
  - Para o 4: cria ou religa o sobreposto e faz o primeiro `salvar`. O que vinha do projeto sai do índice dele pela pendência `git rm --cached` da F1, e a prévia diz isso.
  - Do 4 para outro atalho: o sobreposto fica, desligado se nenhum grupo continua `aparte`, como no remover.
  - Um grupo que passa de `aparte` a `projeto` sai do índice do sobreposto (`git rm --cached` no próximo `salvar`).
  - O `atualizar` regrava os ganchos, a varredura e o `info/exclude` do sobreposto ligado, como regrava os hooks do projeto.
- **O `clonar`** roda na raiz do projeto do segundo dev ou da segunda máquina.
  - Clona sem árvore para o `<git-dir>` e lê a ponte do último commit.
  - Recusa (1) quando o `Codigo-Origem` gravado e o `origin` do projeto existem e diferem; quando um dos dois falta, só avisa.
  - Recusa (1) quando algum arquivo do ambiente já existe no projeto com conteúdo diferente, e lista esses arquivos; arquivo igual passa.
  - Em toda recusa, apaga o `<git-dir>` que criou: nada fica pela metade.
  - Depois põe a árvore (`read-tree` e `checkout-index` sem `-f`), liga os dois lados e aplica no projeto o exclude e a trava a partir do `kit.json` recebido.
  - Sem `kit.json` com grupo `aparte`, recusa, porque não é ambiente do prumo. Com um sobreposto já ligado, recusa e manda ao `estado`.
- **O `receber`** busca o remoto `ambiente` e só faz `merge --ff-only`. Com divergência, ou com arquivo do ambiente sujo que o avanço tocaria, não mexe em nada, mostra os commits de cada lado pelo assunto e sai 3. Nunca envia. Sem remoto, avisa e sai 0.
- **O `enviar`** confere o host confirmado, busca o `main` do remoto, manda só o que está salvo e avisa quantos arquivos ficaram sem salvar. Rejeitado por não ser avanço, sai 3 e manda ao `receber`; o refaz automático é da F4. A rejeição se reconhece pelo `[rejected]` ou `non-fast-forward` na saída do git com `LC_ALL=C`. Qualquer outra falha do push conta como servidor fora (4).
- **O `estado`** não busca nada e mostra:
  - a ligação (ok, ou quebrada e por quê);
  - o remoto (o host normalizado, ou "sem remoto");
  - à frente e atrás pela última busca, com a data dela;
  - os arquivos do ambiente mudados ou novos: os novos pelo `ls-files -o -X <git-dir>/info/exclude`, os mudados e apagados pelo `ls-files -m -d`, os dois com o pathspec permitido (o `-o` só lista os não rastreados);
  - o `core.hooksPath` global, em alerta;
  - a ponte do último commit, em alerta se o sha do código não existe aqui;
  - as linhas do mapa do ambiente cujo sha não existe no código, em alerta;
  - os termos: quantos são e o caminho do arquivo, em alerta quando a lista está vazia;
  - os aceitos em vigor, um por linha.
- **O resumo no `kit.json`** (pedido do dono em 15/12/2026). O bloco `git` ganha `resumo`: uma frase em linguagem simples, para quem abre o arquivo saber de relance onde mora cada parte do ambiente e se o repositório à parte envia, e para onde. Os exemplos são "Só nesta máquina", "Num repositório à parte, enviado a github.com/org/ambiente" e "Personalizado: a spec junto com o código; os planos num repositório à parte, sem remoto; o agente e as instruções só nesta máquina".
  - Ele parte do `rotulo()` da F1 e soma a parte do remoto quando algum grupo é `aparte`: "sem remoto", ou o host normalizado de `prumo/remoto-confirmado`.
  - Nunca leva o caminho local (`$HOME/.prumo/...` muda por máquina e mostra o usuário) nem credencial.
  - O host só entra quando o próprio `kit.json` mora no repositório à parte, isto é, com o grupo `spec` em `aparte`. Com a spec junto com o código, o `kit.json` vai ao repositório da instituição, e o servidor do ambiente ali seria vazamento de onde mora o processo: o resumo diz "com remoto (veja `prumo ambiente estado`)".
  - Só o `kit.json` com `git.destinos` ganha o resumo: o legado não muda, e o gabarito da F1 também não.
  - Nenhum hook nem leitor decide por ele. Quem muda o estado o regrava no mesmo passo: o instalar e o `atualizar --escolhas` (pelo `git_dos_destinos`, `instalador/acoes.py:251-257`), o `remoto` e o `clonar`. O remover apaga o `kit.json` (`instalador/remocao.py:308`). O `estado` alerta quando o resumo não bate com o real.
- **Os testes isolam o `HOME`.** Cada teste que cria sobreposto usa um `HOME` temporário próprio. O `testar.sh` roda em paralelo (`testar.sh:84`), e dois testes no mesmo `~/.prumo` se cruzariam.
- **O teto de linhas.** O teto é 600 (`tests/arquitetura.test.py:32`). O `instalar.py`, com 772 linhas, está na lista de exceções (`:39`), que só encolhe. Por isso o código novo vai a `instalador/ambiente/`, e o `instalar.py` e o `atualizar.py` (547 linhas) ganham só a chamada. O `instalador/tela/instalacao.py` já tem 553 linhas.
- **A ordem com o 141226-3: esta F2 primeiro** (o dono, em 15/12/2026, pela recomendação). Os dois planos escrevem o `docs/DOCUMENTACAO.md` (a T-2204 de lá e a T-2314 daqui), e o validador reprova dois planos abertos com o mesmo dono de arquivo sem `depois:`; o 141226-3 declara `depois: 151226-ambiente-f2-repositorio-a-parte`. Esta F2 não escreve o `maquina.json` nem o `tests/instalacao.test.sh`: o sobreposto não é peça instalada no projeto, e os ganchos dele saem de `instalador/ambiente/ganchos/`. O juiz de direção tinha recomendado o 141226-3 primeiro pelo furo da trava que ele mede (267 de 2.140 pares). A matriz dele, rodada de novo no desenv 380d1a7, dá 0 de 2.140: o furo já não passa no desenv, e o argumento caiu. Quem o fechou foi a T-2106 da F1 (434959f): a mesma matriz no commit anterior a ela dá 267. Ele chega à `main` com a F1.

## Histórias

### US-2300 — Escolher o repositório à parte

Como `quem instala o prumo num projeto da instituição`, quero que o ambiente fique num repositório à parte, fora do git do projeto, para que o processo não ande com o código e mesmo assim tenha histórico.

#### AC-2300 — O destino à parte sai da mesma fonte dos outros

- **Dado** os grupos do manifesto (`maquina.json:709-714`) e o `instalador/destinos.py` da F1
- **Quando** um grupo recebe o destino `aparte`
- **Então** o grupo vai ao `info/exclude` do projeto e ao `fora` da trava, como o `maquina`, e a mensagem é `neutra` quando "planos e estado" não é `projeto`
- **E** as negações do sobreposto são exatamente os caminhos dos grupos `aparte`, com as pastas-pai, seguidas do que é desta máquina; um grupo `projeto` nunca aparece nelas
- **E** um `kit.json` com `aparte` deixa de ser ignorado em silêncio pelos leitores do instalador

- **E** o `spec` em `aparte` com os planos fora do `aparte` é recusado, com a mensagem

Verificação:
1. `python3 tests/destinos.test.py` (o caso do aparte no exclude, no fora e na mensagem)
2. `python3 tests/destinos.test.py` (o caso das negações, com `docs/plans/` e com um grupo projeto)
3. `python3 tests/destinos.test.py` (o caso do kit.json com aparte lido pelo `destinos_validos`)
4. `python3 tests/destinos.test.py` (o caso da spec à parte sem os planos à parte)

#### AC-2301 — Quem não escolhe o atalho 4 não sente nada

- **Dado** as 24 combinações legadas e os três atalhos da F1, com o gabarito gravado na F1 (`tests/fixtures/igualdade/`)
- **Quando** se reinstala e se roda o `atualizar` com o código da F2
- **Então** o exclude, o `.gitignore`, o `core.hooksPath`, os caminhos recusados e o `kit.json` saem idênticos ao gabarito, que não é regravado
- **E** nenhum `$HOME/.prumo` é criado, e o `.git/config` do projeto não ganha `prumo.ambiente`

Verificação:
1. `python3 tests/igualdade-escolhas.test.py` (sem `--gravar`)
2. `python3 tests/igualdade-escolhas.test.py` (o caso novo: o HOME temporário sem `.prumo` e o projeto sem `prumo.ambiente`)

#### AC-2302 — A tela e as flags oferecem o atalho 4, com o aviso

- **Dado** um projeto git sem o prumo
- **Quando** o `instalar` pergunta onde fica o ambiente
- **Então** a tela mostra os quatro atalhos e o Personalizado, e o texto do 4 diz que o plano e a spec vão a um repositório à parte, sem remoto até o dev escolher, e que mandá-los a outro servidor é saída de dado, decisão da equipe
- **E** o Personalizado oferece os três destinos para cada grupo
- **E** `--ambiente aparte` e `--destino planos=aparte` valem sem tela, e fora de um repositório git o atalho 4 recusa com o motivo

Verificação:
1. `python3 tests/instalar-perguntas.test.py` (o caso da tela com os quatro atalhos e o aviso)
2. `python3 tests/instalar-perguntas.test.py` (o caso do Personalizado com o aparte)
3. `python3 tests/instalar-cli.test.py` (os casos das flags e da pasta sem git)

#### AC-2303 — O instalar cria o sobreposto fora do projeto

- **Dado** um projeto git, com ou sem commit e com ou sem `origin`
- **Quando** se instala com o atalho 4
- **Então** o sobreposto nasce em `$HOME/.prumo/ambientes/<nome>.git`, sem remoto e com o primeiro commit do ambiente, e nenhum `.git` novo aparece dentro do projeto
- **E** o `git status --short --untracked-files=all` do projeto sai vazio, e o sobreposto rastreia só os caminhos do ambiente, sem o `.claude/settings.local.json`
- **E** reinstalar na mesma pasta religa o mesmo sobreposto, sem commit novo

Verificação:
1. `python3 tests/instalar-cli.test.py` (o caso aparte: o git-dir, sem remoto, um commit, nenhum `.git` novo)
2. `python3 tests/instalar-cli.test.py` (o caso aparte: o status vazio e o `ls-files` do sobreposto)
3. `python3 tests/instalar-cli.test.py` (o caso da reinstalação)

#### AC-2304 — Trocar de e para o atalho 4 mostra antes e não perde nada

- **Dado** um projeto no atalho 3, e outro no atalho 4
- **Quando** o dev roda `prumo atualizar --escolhas` e troca o primeiro para o 4, e o segundo para o 3
- **Então** a prévia diz, antes do sim, o que acontece: o sobreposto que nasce ou fica, o que sai do índice do projeto e o commit que isso deixa no histórico
- **E** do 4 para o 3, o sobreposto fica intacto e desligado; um grupo que vai de `aparte` a `projeto` sai do índice do sobreposto
- **E** o `atualizar` de quem continua no 4 regrava os ganchos e o `info/exclude` do sobreposto

Verificação:
1. `python3 tests/escolhas.test.py` (os casos da prévia, para o 4 e do 4)
2. `python3 tests/escolhas.test.py` (os casos do sobreposto desligado e do grupo que volta ao projeto)
3. `python3 tests/atualizar-ambiente.test.py` (o caso dos ganchos e do exclude regravados)

#### AC-2305 — O remover desliga e não apaga o histórico

- **Dado** um projeto no atalho 4, com um commit do ambiente que não foi enviado
- **Quando** se roda o `remover`
- **Então** o `.git/config` do projeto perde o `prumo.ambiente`, e o sobreposto continua lá, com o commit
- **E** o relatório diz o caminho do sobreposto, "1 commit não enviado" (ou "sem remoto") e o comando para apagá-lo à mão

Verificação:
1. `python3 tests/remover.test.py` (o caso aparte: a ligação sai, o git-dir fica)
2. `python3 tests/remover.test.py` (o caso aparte: o relatório)

### US-2301 — Versionar o ambiente com um comando

Como `dev no cenário 4`, quero salvar, enviar, receber e clonar o ambiente com um comando que não mexe no git do código, para ter histórico e levá-lo a outra máquina ou a outro dev.

#### AC-2306 — O comando passa sempre pelo sobreposto

- **Dado** um projeto no atalho 4
- **Quando** o dev roda `prumo ambiente salvar`
- **Então** o commit vai ao sobreposto com os trailers da ponte, e o git do projeto não muda: nem o índice, nem o HEAD, nem a config além da ligação
- **E** no projeto sem commit e sem `origin`, o `salvar` grava os trailers vazios e sai 0
- **E** o subcomando desconhecido sai 2, e o projeto sem grupo à parte sai 1 com a instrução de escolher o atalho 4

Verificação:
1. `python3 tests/ambiente-local.test.py` (o caso do salvar: os trailers e o git do projeto intacto)
2. `python3 tests/ambiente-local.test.py` (o caso do projeto sem commit e sem origin)
3. `python3 tests/ambiente-comando.test.py` (os casos da saída 2 e da saída 1)

#### AC-2307 — O remoto é escolha do dev, no terminal

- **Dado** um sobreposto sem remoto
- **Quando** se roda `prumo ambiente remoto <url>` num terminal e se confirma
- **Então** o aviso de saída de dado aparece antes da confirmação, e o remoto `ambiente` passa a existir, sem a credencial da URL em nenhuma saída
- **E** sem terminal, a mesma chamada sai 1, diz que quem escolhe é o dev, e o sobreposto continua sem remoto
- **E** uma URL nova pelo `remoto` apaga os refs de rastreio e pede a confirmação de novo
- **E** o `enviar` para um host que não é o confirmado (a URL trocada pelo git cru, ou um `pushurl`) recusa (1) antes do push

Verificação:
1. `python3 tests/ambiente-local.test.py` (o caso do remoto pelo pty)
2. `python3 tests/ambiente-local.test.py` (o caso do remoto sem terminal)
3. `python3 tests/ambiente-local.test.py` (o caso da URL nova)
4. `python3 tests/ambiente-troca.test.py` (os casos do host não confirmado e do pushurl)

#### AC-2308 — O receber só avança

- **Dado** um sobreposto com remoto, e o remoto à frente
- **Quando** se roda `prumo ambiente receber`
- **Então** o local avança por avanço rápido, e o remoto não recebe nada
- **E** com divergência, ou com o arquivo que o avanço tocaria sujo, o local fica intacto, os commits de cada lado aparecem, e a saída é 3
- **E** sem remoto, avisa e sai 0; com o servidor fora, sai 4

Verificação:
1. `python3 tests/ambiente-troca.test.py` (o caso do avanço, com as refs do remoto iguais antes e depois)
2. `python3 tests/ambiente-troca.test.py` (os casos da divergência e da árvore suja)
3. `python3 tests/ambiente-troca.test.py` (os casos sem remoto e do servidor fora)

#### AC-2309 — O clonar traz o ambiente sem pisar em nada

- **Dado** um servidor com o ambiente de um projeto, e o mesmo projeto clonado da forja noutra pasta
- **Quando** se roda `prumo ambiente clonar <url>` na raiz dele
- **Então** os arquivos do ambiente aparecem no projeto, o sobreposto fica ligado, e o exclude e a trava do projeto saem como os do `kit.json` recebido
- **E** com o `origin` do projeto diferente do gravado na ponte, recusa (1); com um dos dois vazio, avisa e segue
- **E** com um arquivo do ambiente já no projeto e diferente, recusa (1), lista o arquivo e não deixa o git-dir criado

Verificação:
1. `python3 tests/ambiente-clonar.test.py` (o caso de sucesso: os arquivos, a ligação, o exclude e o hooksPath)
2. `python3 tests/ambiente-clonar.test.py` (os casos do origin diferente e do origin vazio)
3. `python3 tests/ambiente-clonar.test.py` (o caso do arquivo diferente)

#### AC-2310 — O estado mostra a divergência em alerta

- **Dado** um sobreposto com o `core.hooksPath` global ligado, um commit cuja ponte aponta para um sha que sumiu do código, e o projeto movido de pasta
- **Quando** se roda `prumo ambiente estado`
- **Então** cada um aparece como alerta, com o que fazer, e a saída é 0
- **E** sem nenhum desses, o estado mostra a ligação, o remoto (ou "sem remoto"), o que não foi salvo (o arquivo novo também) e o que não foi enviado
- **E** a lista de termos vazia aparece em alerta, e os aceitos em vigor aparecem um por linha

Verificação:
1. `python3 tests/ambiente-local.test.py` (o caso dos três alertas)
2. `python3 tests/ambiente-local.test.py` (o caso limpo, com um arquivo novo do ambiente)
3. `python3 tests/ambiente-local.test.py` (os casos dos termos vazios e dos aceitos)

### US-2302 — Só o ambiente sai, e só depois da varredura

Como `responsável pelo projeto na instituição`, quero que só o ambiente entre no repositório à parte e que nenhum segredo nem termo da lista saia nele, para que a saída de dado fique nomeada e conferida.

#### AC-2311 — Só o ambiente entra no sobreposto

- **Dado** um sobreposto com os grupos `planos` e `agente` em `aparte`, e os outros grupos em outro destino
- **Quando** se tenta salvar um arquivo de código, um da `spec/` ou o `.claude/settings.local.json`, pelo comando ou pelo git cru com `--git-dir`
- **Então** o `ls-files -o -X <git-dir>/info/exclude` do sobreposto não os lista, e o `pre-commit` dele recusa o que for forçado com `add -f`, dizendo o caminho, também o `.claude/settings.local.json` e o `.claude/hooks/safety-net.log`
- **E** com um `.gitignore` do projeto em lista branca (`*`, `!*.py`), o `salvar` não leva o `.py` ao sobreposto
- **E** com o commit feito pelo git cru com `-c core.hooksPath=/dev/null`, o `enviar` seguinte recusa o caminho fora da lista antes do push

Verificação:
1. `python3 tests/ambiente-sobreposto.test.py` (os casos do `ls-files` e do `add -f`)
2. `python3 tests/ambiente-local.test.py` (o caso do `.gitignore` em lista branca)
3. `python3 tests/ambiente-troca.test.py` (o caso do commit com o hooksPath desligado e o caminho fora)

#### AC-2312 — O enviar varre antes do push

- **Dado** um sobreposto com remoto e um commit não enviado
- **Quando** o commit tem um segredo num arquivo, na mensagem ou num trailer, ou um termo da lista do projeto, e se roda `prumo ambiente enviar`
- **Então** o envio é recusado (1), o servidor não recebe nada, e a saída diz o commit, o `arquivo:linha` e o tipo, com o valor mascarado
- **E** com um `core.hooksPath` global do dev apontando para uma pasta vazia, a recusa é a mesma
- **E** o `enviar --aceitar` sem terminal recusa; num terminal, grava o aceito e o motivo, e o push passa, também pelo `pre-push`
- **E** o segredo somado num commit e apagado no seguinte é achado no primeiro; o commit raiz, o de merge e o arquivo binário também são varridos (o binário recusa, salvo `--aceitar`); `db_password` de 8 caracteres e `GITHUB_TOKEN` são achados
- **E** com o rastreio local velho (a URL do servidor trocada pelo git cru e confirmada de novo), a varredura cobre tudo o que o servidor não tem, e o `pre-push` varre a faixa de um ramo que não é o `main`

Verificação:
1. `python3 tests/ambiente-troca.test.py` (os casos do segredo no arquivo, na mensagem e no trailer, e do termo; o servidor sem a ref)
2. `python3 tests/ambiente-troca.test.py` (o caso do hooksPath global)
3. `python3 tests/ambiente-troca.test.py` (os casos do aceitar, sem e com terminal)
4. `python3 tests/ambiente-varredura.test.py` (os casos do segredo somado e apagado, do commit raiz, do merge, do binário e das chaves por sufixo)
5. `python3 tests/ambiente-troca.test.py` (os casos do rastreio velho e do outro ramo)

#### AC-2313 — Cada envio diz o host e o que vai

- **Dado** um envio que passa pela varredura, com o remoto numa URL com usuário e senha
- **Quando** o `enviar` roda
- **Então** antes do push a saída diz o host normalizado da URL de envio efetiva, quantos commits, os aceitos em vigor, os arquivos (até 20, depois "mais N") e os metadados da ponte que vão junto, sem o usuário nem a senha

Verificação:
1. `python3 tests/ambiente-troca.test.py` (o caso do aviso de envio)

### US-2303 — A ponte liga o ambiente ao código

Como `dev que mede e confere o plano`, quero que cada commit do ambiente diga em que commit do código foi feito, para que a linha citada e o retrabalho continuem medidos com o plano fora do git do código.

#### AC-2314 — Cada commit do ambiente grava a ponte, sem credencial

- **Dado** um projeto cujo `origin` é uma URL `https` com usuário e token embutidos, na porta 8443, para `host/grupo/proj`, e com `integracao: desenv` no `spec/convencoes.md`
- **Quando** o `salvar` commita no sobreposto
- **Então** o commit leva `Codigo-HEAD: <sha do HEAD do código>`, `Codigo-Origem: host/grupo/proj` e `Codigo-Integracao: desenv`
- **E** as formas `git@host:grupo/proj.git` e `ssh://git@host:22/grupo/proj` dão o mesmo `host/grupo/proj`, e nenhuma saída nem trailer leva o usuário ou o token

Verificação:
1. `python3 tests/ambiente-ponte.test.py` (o caso dos três trailers)
2. `python3 tests/ambiente-ponte.test.py` (o caso das formas da URL e da credencial)

#### AC-2315 — A linha citada mede pela ponte, e diz quando não mede

- **Dado** um plano rastreado só no sobreposto, que cita `arquivo:linha` do código
- **Quando** o arquivo citado muda no código depois do `Codigo-HEAD` do último commit do plano, e se roda o `verificar-plano.sh`
- **Então** sai o AVISO de linha citada defasada, como sai hoje com o plano no git do código
- **E** sem `Codigo-HEAD`, sai "linha citada não conferida: o plano foi salvo antes de existir código"; com o sha ausente no código, sai "linha citada não conferida: o commit <sha curto> do código não existe aqui"
- **E** o mesmo plano, com a ligação desfeita, volta a "o plano não está no git": a medida vem da ponte, e não de outro caminho
- **E** um `Codigo-HEAD` que não é sha (com `;`, espaço ou `#`) não roda nada e sai "linha citada não conferida: a ponte do plano não é um sha"

Verificação:
1. `sh pecas/scripts/verificar.test.sh` (o caso da linha citada pela ponte)
2. `sh pecas/scripts/verificar.test.sh` (os dois casos não conferidos)
3. `sh pecas/scripts/verificar.test.sh` (o caso da ligação desfeita)
4. `sh pecas/scripts/verificar.test.sh` (o caso do trailer hostil, sem o arquivo que ele tentaria criar)

#### AC-2316 — O mapa segue o fato, e o medidor o lê do lado do ambiente

- **Dado** um projeto no atalho 4, com remoto do código e duas tarefas no mapa local, uma com o commit já no `origin` e outra só local
- **Quando** se roda `prumo ambiente salvar`
- **Então** só a tarefa enviada vai ao `docs/plans/mapa-tarefas.tsv`, e a outra fica pendente no mapa local
- **E** noutra máquina, sem o mapa local, o medidor acha o retrabalho da tarefa pelo arquivo do ambiente, e a tarefa sem entrada em nenhum dos dois sai como não medida, nunca como zero

Verificação:
1. `python3 tests/ambiente-ponte.test.py` (o caso do mapa publicado e do pendente)
2. `python3 pecas/claude/medir-consumo.test.py` (os casos do mapa do ambiente e da tarefa sem entrada)

#### AC-2317 — A documentação diz o que o repositório à parte faz e o que não cobre

- **Dado** a seção do ambiente (`docs/DOCUMENTACAO.md:380-391`) e o resumo do `README.md:96-100`, que hoje falam em três atalhos
- **Quando** a F2 entra
- **Então** os dois falam em quatro atalhos, e a documentação traz os sete subcomandos com os códigos de saída, o aviso de saída de dado, a varredura e onde mora a lista de termos, o que o remover faz com o sobreposto, de quem são os arquivos `termos`, `aceitos` e `escapes`, e os limites: o worktree ligado, o `git clean -x` e o `git stash -a`, e o git cru com os ganchos desligados
- **E** o README diz o atalho 4 em linguagem simples, com o nome técnico só entre parênteses

Verificação:
1. `python3 tests/doc-ambiente.test.py` (os casos dos quatro atalhos, dos subcomandos e dos limites)
2. `python3 tests/doc-ambiente.test.py` (o caso do README)

### US-2304 — Saber de relance onde mora o ambiente

Como `quem abre o kit.json de um projeto`, quero ler numa linha onde mora cada parte do ambiente e para onde ela é enviada, para não precisar rodar nada para entender o cenário.

#### AC-2318 — O kit.json diz onde mora o ambiente

- **Dado** um projeto em cada atalho e num Personalizado com um grupo à parte
- **Quando** o instalar, o `atualizar --escolhas`, o `remoto` ou o `clonar` gravam
- **Então** o `git.resumo` do `kit.json` diz, em linguagem simples, onde mora cada parte e, para o repositório à parte, "sem remoto" ou o host normalizado do remoto confirmado
- **E** o resumo nunca leva o caminho local nem credencial, e com a spec fora do repositório à parte leva "com remoto (veja `prumo ambiente estado`)" no lugar do host
- **E** o `kit.json` sem `git.destinos` não ganha o resumo, e o gabarito da F1 não muda
- **E** o `estado` alerta quando o resumo não bate com o real

Verificação:
1. `python3 tests/destinos.test.py` (os casos do resumo de cada atalho, do Personalizado e do host)
2. `python3 tests/destinos.test.py` (os casos sem caminho local, sem credencial e com a spec fora do repositório à parte)
3. `python3 tests/igualdade-escolhas.test.py` (o legado sem resumo)
4. `python3 tests/ambiente-local.test.py` (o caso do resumo velho em alerta)

## Notas técnicas

- **O contrato `ContratoAmbiente` (T-2301)** mora em `instalador/ambiente/contrato.py`. Ele tem `BASE` (`$HOME/.prumo/ambientes`), `nome_do_sobreposto(projeto)`, as chaves `prumo.ambiente` e `prumo.projeto`, `REMOTO = "ambiente"`, `RAMO = "main"`, os trailers `Codigo-HEAD`, `Codigo-Origem` e `Codigo-Integracao`, os códigos de saída (0 a 4), os arquivos do git-dir (`prumo/caminhos`, `prumo/termos`, `prumo/aceitos`, `prumo/escapes`), o arquivo do mapa no ambiente (`docs/plans/mapa-tarefas.tsv`) e `git_sobreposto(gitdir, projeto, *args)`, que monta o comando com `--git-dir` e `--work-tree` e o ambiente do processo limpo. As peças de `pecas/` (o validador e o medidor) e a `varredura.py` não importam o instalador: repetem os nomes que usam, e o teste de cada uma confere esses nomes contra o `contrato.py`.
- **O contrato `DestinoAparte` (T-2300)** soma ao `Destinos` da F1: `APARTE = "aparte"`, `SEMPRE_NA_MAQUINA`, `negacoes_sobreposto(destinos, grupos)` (as linhas do `info/exclude` do sobreposto) e `caminhos_aparte(destinos, grupos)` (o conteúdo de `prumo/caminhos`). O atalho `aparte` só entra no `ATALHOS` na T-2311, junto com a tela, para nenhuma etapa intermediária mostrar uma opção sem texto.
- **Os módulos de `instalador/ambiente/`:**
  - `contrato.py` (T-2301);
  - `varredura.py`, `ganchos/pre-commit` e `ganchos/pre-push` (T-2302), só com a biblioteca padrão, copiados ao `<git-dir>/hooks/`;
  - `ponte.py` (T-2303);
  - `sobreposto.py` (T-2306): criar (que também liga o projeto), `ligado()`, desligar, regravar os ganchos e o exclude;
  - `local.py` (T-2307): iniciar, estado, salvar e remoto;
  - `troca.py` (T-2308): enviar e receber;
  - `clonar.py` (T-2309).

  Cada módulo é o contrato da tarefa que o escreve (`Varredura`, `Ponte`, `Sobreposto`, `AmbienteLocal`, `AmbienteTroca`, `AmbienteClonar`): quem o chama o lê e não o edita.

  A entrada `ambiente.py` e a rota no `bin/prumo.mjs` são da T-2310. O `ambiente.py` entra no `files` do `package.json`, que lista um a um os `.py` da raiz (`:29-32`); o `instalador/` já entra inteiro (`:27`).
- **A confirmação no terminal** se testa por pty, no molde da tela da instalação (`tests/instalar-perguntas.test.py:92`, `cena_pty`).
- **Os "servidores" dos testes** são repositórios `--bare` locais. O "servidor fora" é uma URL `file://` para uma pasta que não existe.
- O `testar.sh` acha sozinho todo `*.test.py`, `*.test.sh` e `*.test.mjs` (`testar.sh:62`), e roda o `.mjs` com `node` (`:71`). Os testes novos não precisam de registro.
- **Os avisos `escreve-sem-o-teste` que o validador ainda dá** (T-2304, T-2310, T-2312, T-2314, T-2315) são de testes que leem o arquivo inteiro: a versão do `package.json`, a documentação, a execução do instalar e do atualizar. Os que conferem o que a tarefa muda já entraram no `escreve`: o `tests/remocao.test.py` (T-2313), o `tests/instalar-saida.test.py` (T-2311), o `tests/raiz.test.py` e o `tests/empacotamento.test.sh` (T-2310). O juiz de coerência confere os que restam.

## Suposições

| ID | Suposição | Status | Resolução |
|---|---|---|---|
| ASM-2300 | O `-c core.hooksPath=<pasta>` na linha de comando vence o `core.hooksPath` global do dev | aberta | T-2308, o caso do hooksPath global |
| ASM-2301 | O formato `%(trailers:key=Codigo-HEAD,valueonly)` do `git log` existe no git do Ubuntu 22.04 e do macOS do CI | aberta | T-2304, o CI nas três células |
| ASM-2302 | O `checkout-index` sem `-f` não sobrescreve arquivo que já existe, mesmo depois da conferência do `clonar` | aberta | T-2309, os casos do arquivo igual e do diferente |
| ASM-2303 | Um git-dir com `core.bare=false` e `core.worktree` no projeto faz o `status`, o `add` e o `commit` valerem na pasta do projeto, sem mudar a raiz que o git do projeto acha | confirmada no parecer (juiz de coerência, 10/12/2026) | a T-2306 repete a prova |

## Perguntas em aberto

| ID | Pergunta | Status | Resposta |
|---|---|---|---|
| QF-2300 | A ordem com o 141226-3 (o leitor único do shell). | respondida | O dono, em 15/12/2026, pela recomendação: esta F2 primeiro, e o 141226-3 com `depois:` nela. O furo que ele mede (267 de 2.140) já não passa no desenv 380d1a7 (0 de 2.140, pela matriz dele). |

## Grafo de execução

```plano
limite: 4
devs: 1
justificativa: 16 tarefas; o destino à parte e o contrato do comando abrem; a etapa 2 tem 4 tarefas disjuntas (varredura, ponte, validador, medidor) e a 4 tem outras 4 (os subcomandos e o remover); o núcleo do sobreposto é o gargalo, sozinho na etapa 3; 4 por etapa é o que a revisão aguenta com instalador, validador e medidor mexidos juntos

### T-2300 — O destino à parte no modelo [concluida]
- refs: AC-2300, AC-2318
- depende: -
- escreve: instalador/destinos.py, tests/destinos.test.py
- possui: DestinoAparte
- le: -
- contexto: instalador/destinos.py:14-15 (os valores), :26 (a reserva), :71-76 (_validar), :103-135 (linhas_exclude, fora, liberar, todas_as_linhas, mensagem); maquina.json:709-714 (os grupos); instalador/acoes.py:221-230 (destinos_validos, que passa a aceitar o aparte); instalador/respostas.py:185-191 (os artefatos de execução); o contrato DestinoAparte nas Notas técnicas e as decisões "O info/exclude do sobreposto" e "O resumo no kit.json" no plano; o rotulo() da F1 (instalador/destinos.py:145) é a base do resumo
- prova: ANTES, o destino aparte levanta ErroDestinos; DEPOIS, o aparte vai ao exclude e ao fora como o maquina, a mensagem é neutra com planos aparte, negacoes_sobreposto devolve o /*, as negações com as pastas-pai e o SEMPRE_NA_MAQUINA, nenhum grupo projeto aparece nelas, caminhos_aparte devolve os caminhos aparte seguidos das negadas (!.claude/settings.local.json, !.claude/hooks/safety-net.log e os artefatos de execução), spec aparte com planos fora do aparte é recusada, resumo(destinos, grupos, host) devolve a frase de cada atalho e do Personalizado, com "sem remoto" ou o host, e "com remoto (veja prumo ambiente estado)" quando a spec não é aparte, sem caminho local nem credencial, destinos_validos devolve o dict com o aparte, e o ATALHOS continua com três; o gabarito da F1 segue verde
- verifica: python3 tests/destinos.test.py && python3 tests/igualdade-escolhas.test.py
- executor: mecanico

### T-2301 — O contrato do comando [concluida]
- refs: AC-2306
- depende: -
- escreve: instalador/ambiente/__init__.py, instalador/ambiente/contrato.py, tests/ambiente-contrato.test.py
- possui: ContratoAmbiente
- le: -
- contexto: o contrato ContratoAmbiente nas Notas técnicas; as decisões "Onde mora o sobreposto", "O comando tem sete subcomandos" e "Os códigos de saída" no plano
- prova: ANTES, instalador/ambiente/ não existe (e, na reabertura de 16/12/2026, o contrato não tem ARQ_REMOTO_CONFIRMADO); DEPOIS, o contrato traz ARQ_REMOTO_CONFIRMADO = "prumo/remoto-confirmado" ao lado dos outros ARQ_*, e o tests/ambiente-contrato.test.py o confere e confere que o literal da varredura.py é o mesmo, porque ela não importa o contrato; nome_do_sobreposto dá o mesmo nome para o mesmo caminho real e nomes diferentes para duas pastas de mesmo nome, a BASE segue o HOME, e git_sobreposto monta --git-dir e --work-tree e tira GIT_DIR, GIT_WORK_TREE e GIT_INDEX_FILE do ambiente do processo filho
- verifica: python3 tests/ambiente-contrato.test.py
- executor: mecanico

### T-2302 — A varredura e os ganchos do sobreposto [concluida]
- refs: AC-2311, AC-2312
- depende: T-2301
- escreve: instalador/ambiente/varredura.py, instalador/ambiente/ganchos/pre-commit, instalador/ambiente/ganchos/pre-push, tests/ambiente-varredura.test.py
- possui: Varredura
- le: ContratoAmbiente
- contexto: instalador/ambiente/contrato.py (os nomes dos arquivos do git-dir e do remoto); as decisões "A varredura", "A barreira é o comando" e "O remoto é escolha do dev" no plano; o pre-push lê as faixas da entrada padrão (<ref local> <sha local> <ref remota> <sha remota>) e confere o host de prumo/remoto-confirmado contra o da URL que o git lhe passa; a varredura.py usa só a biblioteca padrão e não importa o instalador, porque vai copiada ao git-dir/hooks junto com os ganchos, que a chamam pelo caminho do próprio gancho; o teste confere os nomes repetidos contra o contrato.py
- prova: ANTES, não existe varredor; DEPOIS, num repositório de prova com remoto bare, cada forma de segredo (montada em tempo de execução) num arquivo, na mensagem e num trailer, e um termo da lista, dão achado com commit, arquivo:linha, tipo e valor mascarado; o segredo somado e apagado em dois commits é achado no primeiro; o commit raiz e o de merge são varridos; o binário é achado; db_password de 8 caracteres e GITHUB_TOKEN são achados; o aceito não volta; o pre-commit recusa o caminho fora de prumo/caminhos e o negado (settings.local.json, safety-net.log); o pre-push recusa o achado, o caminho fora e o host não confirmado, varre a faixa de um ramo que não é o main e o histórico inteiro quando o sha remoto é zero
- verifica: python3 tests/ambiente-varredura.test.py
- executor: mecanico

### T-2303 — A ponte e o mapa publicado [concluida]
- refs: AC-2314, AC-2316
- depende: T-2301
- escreve: instalador/ambiente/ponte.py, tests/ambiente-ponte.test.py
- possui: Ponte
- le: ContratoAmbiente
- contexto: instalador/ambiente/contrato.py; as decisões "A ponte" e "O mapa segue o fato" no plano; pecas/scripts/frentes/comum.sh:15-18 (a leitura do integracao:); pecas/hooks/post-commit:70-92 (o mapa local: T-NNN<TAB>sha em <git-common-dir>/prumo/mapa)
- prova: ANTES, ponte.py não existe; DEPOIS, as três formas da URL, com credencial e porta, dão host/grupo/proj sem usuário nem token; o projeto sem commit e sem origin dá os três campos vazios, sem erro; a integração vem do spec/convencoes.md; das duas tarefas do mapa local, só a do sha que está em refs/remotes vai ao arquivo do ambiente, e uma segunda chamada não duplica a linha
- verifica: python3 tests/ambiente-ponte.test.py
- executor: mecanico

### T-2304 — A linha citada pela ponte [concluida]
- refs: AC-2315
- depende: T-2301
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh
- possui: -
- le: ContratoAmbiente
- contexto: pecas/scripts/verificar-plano.sh:558-573 (mudou_depois_do_plano: o commit do plano por git log -1 e o diff <commit>..HEAD), :575-581 (plano_fora_do_git), :602-605 (o AVISO "linha citada não conferida: o plano não está no git"); pecas/scripts/verificar.test.sh:993 e :1000-1004 (os casos de hoje); a decisão "A linha citada pela ponte" no plano; :569 (o comando que o awk monta sem aspas: a base da ponte só entra depois de casar ^[0-9a-f]{7,40}$, e entre aspas); os nomes prumo.ambiente e Codigo-HEAD do instalador/ambiente/contrato.py, conferidos por um caso que se pula quando o contrato.py não existe, porque o verificar.test.sh é copiado ao projeto (maquina.json:329); o teste monta o sobreposto com git puro, num HOME temporário
- prova: ANTES, o plano rastreado só num sobreposto ligado dá "o plano não está no git"; DEPOIS, com a linha citada mudada depois do Codigo-HEAD sai o AVISO de linha defasada; sem Codigo-HEAD e com o sha ausente saem as duas mensagens novas; o trailer hostil (HEAD; echo EXECUTOU > pwn #) sai "a ponte do plano não é um sha" e não cria o arquivo; com a ligação desfeita volta "o plano não está no git"; o plano no git do código segue como hoje
- verifica: sh pecas/scripts/verificar.test.sh
- executor: pleno
- decidir: código não lido: o mudou_depois_do_plano e o plano_fora_do_git do verificar-plano.sh (1793 linhas, shell e awk), onde a base pela ponte entra sem mudar o caminho do plano rastreado no git do código

### T-2305 — O medidor lê o mapa do ambiente [concluida]
- refs: AC-2316
- depende: T-2301
- escreve: pecas/claude/medir-consumo.py, pecas/claude/medir-consumo.test.py
- possui: -
- le: ContratoAmbiente
- contexto: pecas/claude/medir-consumo.py:809-835 (caminho_mapa e ler_mapa), :838-848 (nao_medido), :760-784 (as tarefas da sessão vêm dos transcripts); pecas/claude/medir-consumo.test.py:868-874 (o caso "mensagem neutra sem mapa"); o caminho docs/plans/mapa-tarefas.tsv do contrato, lido na raiz do projeto, sem git; o teste confere o caminho contra o contrato.py num caso que se pula quando o contrato.py não existe, porque o teste é copiado ao projeto (maquina.json:301)
- prova: ANTES, sem o mapa local a tarefa sai como não medida mesmo com o arquivo do ambiente; DEPOIS, a união dos dois mapas acha o sha, sem linha duplicada, e a tarefa sem entrada nos dois continua "não medido" com o motivo, nunca zero
- verifica: python3 pecas/claude/medir-consumo.test.py
- executor: mecanico

### T-2306 — O núcleo do sobreposto [concluida]
- refs: AC-2303, AC-2311, AC-2318
- depende: T-2300, T-2301, T-2302
- escreve: instalador/ambiente/sobreposto.py, tests/ambiente-sobreposto.test.py
- possui: Sobreposto
- le: ContratoAmbiente, DestinoAparte, Varredura
- contexto: instalador/ambiente/contrato.py (com o ARQ_REMOTO_CONFIRMADO, que a T-2301 soma); instalador/destinos.py (negacoes_sobreposto e caminhos_aparte); instalador/ambiente/ganchos/ e instalador/ambiente/varredura.py (o que se copia ao git-dir/hooks, com +x); as decisões "Onde mora o sobreposto", "O info/exclude do sobreposto" e "Os testes isolam o HOME" no plano
- prova: ANTES, sobreposto.py não existe; DEPOIS, criar num projeto de prova (HOME temporário) faz o git-dir em HOME/.prumo/ambientes com core.worktree, core.bare=false, status.showUntrackedFiles=no, prumo.projeto, prumo/caminhos, o info/exclude e os ganchos executáveis, e o projeto ganha só o prumo.ambiente; o ls-files -o -X <git-dir>/info/exclude do sobreposto, com o pathspec de prumo/caminhos, lista só o ambiente, também com um .gitignore do projeto em lista branca (*, !*.py), que o --exclude-standard esconderia; o add -f de caminho fora, do settings.local.json e do safety-net.log é recusado pelo pre-commit; o git rev-parse --show-toplevel no projeto não muda; criar de novo é idempotente e conserta o core.worktree do projeto movido; desligar tira só a ligação do projeto; regravar troca os ganchos e o exclude; gravar_resumo(projeto) reescreve só a chave git.resumo do kit.json, a partir do git.destinos e de prumo/remoto-confirmado, e não toca o kit.json sem git.destinos
- verifica: python3 tests/ambiente-sobreposto.test.py
- executor: mecanico

### T-2307 — iniciar, estado, salvar e remoto [concluida]
- refs: AC-2306, AC-2307, AC-2310, AC-2314, AC-2316, AC-2318
- depende: T-2303, T-2306
- escreve: instalador/ambiente/local.py, tests/ambiente-local.test.py
- possui: AmbienteLocal
- le: ContratoAmbiente, DestinoAparte, Ponte, Sobreposto
- contexto: instalador/ambiente/contrato.py, sobreposto.py e ponte.py; tests/instalar-perguntas.test.py:92 (cena_pty, o molde do teste no terminal); as decisões "O remoto é escolha do dev", "A ponte", "O mapa segue o fato" e "O estado" no plano
- prova: ANTES, local.py não existe; DEPOIS, o iniciar cria o sobreposto e faz o primeiro commit, e de novo não cria commit; o salvar põe no índice só o pathspec permitido, pelo ls-files -o -X do info/exclude e o add -f dessa lista (o .py de um .gitignore em lista branca, fora do pathspec, fica de fora, e o plano que esse .gitignore ignora entra, também com acento no nome e com um .opencode ausente em prumo/caminhos; o arquivo rastreado e mudado entra pelo ls-files -m -d), commita com os três trailers, leva o mapa publicado e deixa o índice, o HEAD e a config do projeto como estavam; o salvar sem commit e sem origin sai 0 com os trailers vazios; o salvar com commit e sem origin grava o Codigo-HEAD e deixa a origem e a integração vazias; a tarefa com dois shas publicados leva as duas linhas ao mapa do ambiente; o remoto pelo pty mostra o aviso antes da confirmação, grava o remoto ambiente e o prumo/remoto-confirmado, e sem terminal sai 1 sem gravar; a URL nova apaga refs/remotes/ambiente/* e pede confirmação de novo; o estado mostra os três alertas (hooksPath global, sha da ponte ausente ou que não é sha, projeto movido) com saída 0, o caso limpo com o arquivo novo contado, os termos vazios em alerta e os aceitos em vigor; o remoto confirmado regrava o git.resumo com o host, e o resumo que não bate sai em alerta no estado
- verifica: python3 tests/ambiente-local.test.py
- executor: mecanico

### T-2308 — enviar e receber [concluida]
- refs: AC-2308, AC-2311, AC-2312, AC-2313
- depende: T-2302, T-2303, T-2306
- escreve: instalador/ambiente/troca.py, tests/ambiente-troca.test.py
- possui: AmbienteTroca
- le: ContratoAmbiente, Varredura, Ponte, Sobreposto
- contexto: instalador/ambiente/contrato.py, sobreposto.py, varredura.py e ponte.py; as decisões "A barreira é o comando", "A varredura", "O aviso de cada envio", "O receber" e "O enviar" no plano; os commits de prova se fazem pelo git_sobreposto do contrato, sem depender do salvar
- prova: ANTES, troca.py não existe; DEPOIS, o receber avança por avanço rápido sem mexer nas refs do remoto, e com divergência ou árvore suja deixa o local intacto, mostra os dois lados e sai 3; sem remoto sai 0 com aviso, e com o servidor fora sai 4; o enviar recusa (1) o segredo no arquivo, na mensagem e no trailer, o termo, o binário e o caminho fora da lista, com o servidor sem a ref, também com o core.hooksPath global numa pasta vazia; o host não confirmado e o pushurl para outro host recusam (1); com o rastreio local velho, o enviar busca o main do remoto e varre o que o servidor não tem; o aceitar sem terminal recusa, e pelo pty grava aceitos e escapes e passa pelo pre-push; o aviso de envio diz o host da URL de envio efetiva sem credencial, os commits, os arquivos, os aceitos e a ponte; o rejeitado por não ser avanço sai 3
- verifica: python3 tests/ambiente-troca.test.py
- executor: mecanico

### T-2309 — clonar [concluida]
- refs: AC-2309, AC-2318
- depende: T-2303, T-2306
- escreve: instalador/ambiente/clonar.py, tests/ambiente-clonar.test.py
- possui: AmbienteClonar
- le: ContratoAmbiente, DestinoAparte, Ponte, Sobreposto
- contexto: instalador/ambiente/contrato.py, sobreposto.py e ponte.py; instalador/git.py:309 (planejar(ctx, etapa): puro, devolve as ações e as pendências do exclude e da trava); instalar.py:153-170 (como o instalar monta o ctx e executa o plano do git); a decisão "O clonar" no plano
- prova: ANTES, clonar.py não existe; DEPOIS, num projeto clonado de um servidor bare, os arquivos do ambiente aparecem, o sobreposto fica ligado, e o exclude e o core.hooksPath do projeto saem como os do kit.json recebido; o origin diferente do gravado recusa (1); o origin vazio de um dos lados avisa e segue; o arquivo do ambiente já no projeto e diferente recusa (1), é listado, e o git-dir criado some; o arquivo igual passa; o kit.json sem grupo aparte recusa; o sobreposto já ligado recusa e manda ao estado; o host de onde clonou fica em prumo/remoto-confirmado, e o git.resumo do kit.json recebido é regravado; a ponte que não é sha avisa e não entra em comando
- verifica: python3 tests/ambiente-clonar.test.py
- executor: pleno
- decidir: pergunta: aplicar o exclude e a trava pelo planejar do git.py, com o ctx montado do kit.json recebido | rodar o fio do atualizar sem perguntas no projeto clonado

### T-2313 — O remover desliga o sobreposto [concluida]
- refs: AC-2305
- depende: T-2306
- escreve: instalador/remocao.py, tests/remover.test.py, tests/remocao.test.py
- possui: -
- le: ContratoAmbiente, Sobreposto
- contexto: instalador/remocao.py:99 (planejar), :370-375 (a ação desconfig do hooksPath, o molde da ligação que sai), :399-405 (o exclude); instalador/acoes.py:287-295 (o _desconfig aceita qualquer chave e só a tira se o valor local é o dado: a chave prumo.ambiente com o valor do git-dir); instalador/ambiente/sobreposto.py (o caminho do git-dir e a contagem de commits não enviados); a decisão "O remover desliga e não apaga o sobreposto" no plano
- prova: ANTES, o remover deixa o prumo.ambiente no .git/config; DEPOIS, a ligação sai, o git-dir fica com o commit, e o relatório diz o caminho, "1 commit não enviado" (ou "sem remoto") e o comando para apagar; num projeto sem o atalho 4, o relatório não muda
- verifica: python3 tests/remover.test.py && python3 tests/remocao.test.py && python3 tests/arquitetura.test.py
- executor: mecanico

### T-2310 — A entrada `prumo ambiente` [concluida]
- refs: AC-2306
- depende: T-2307, T-2308, T-2309
- escreve: ambiente.py, bin/prumo.mjs, bin/prumo.test.mjs, package.json, tests/ambiente-comando.test.py, tests/raiz.test.py, tests/empacotamento.test.sh
- possui: -
- le: ContratoAmbiente, AmbienteLocal, AmbienteTroca, AmbienteClonar
- contexto: bin/prumo.mjs:91-98 (a lista "Comandos" da ajuda), :114 (COMANDOS) e :200 (roda <comando>.py da raiz); package.json:27-32 (o instalador/ inteiro e os .py da raiz, um a um, no files); tests/raiz.test.py:30 (a lista dos arquivos da raiz, com o papel de cada um: o ambiente.py entra); tests/empacotamento.test.sh:166 e :216 (os itens explícitos do pacote: o ambiente.py entra); instalador/ambiente/local.py, troca.py e clonar.py (a função de cada subcomando); a decisão "Os códigos de saída" no plano
- prova: ANTES, prumo ambiente sai como comando desconhecido; DEPOIS, a ajuda lista o ambiente, e node bin/prumo.mjs ambiente estado roda o ambiente.py; cada um dos sete subcomandos chega à sua função, com os códigos de saída do contrato; o subcomando desconhecido sai 2; o projeto sem grupo à parte sai 1 com a instrução; o npm pack --dry-run lista o ambiente.py e o instalador/ambiente/
- verifica: python3 tests/ambiente-comando.test.py && node bin/prumo.test.mjs && python3 tests/raiz.test.py && sh tests/empacotamento.test.sh
- executor: mecanico

### T-2311 — O atalho 4 na tela [concluida]
- refs: AC-2302
- depende: T-2300
- escreve: instalador/destinos.py, instalador/item_destinos.py, instalador/tela/instalacao.py, instalador/tela/escolhas.py, tests/instalar-perguntas.test.py, tests/instalar.test.py, tests/instalar-saida.test.py, tests/escolhas.test.py, tests/destinos.test.py, tests/instalar-cli.test.py
- possui: -
- le: -
- contexto: instalador/destinos.py:27-33 (ATALHOS e ROTULOS: o aparte entra aqui, com o rótulo "Num repositório à parte"); instalador/item_destinos.py:18-30 (PREVIA e DICA, com o aviso de saída de dado da decisão "O remoto é escolha do dev") e :37 (as opções); instalador/tela/instalacao.py:88-100 (_form_personalizado: o terceiro destino por grupo), :101 (o aviso do Personalizado) e :112 (o índice 0 ou 1, que quebra com três destinos), e :115-129 (perguntar_ambiente); tests/escolhas.test.py:154 e tests/destinos.test.py (as asserções dos três atalhos, que passam a quatro); instalador/tela/escolhas.py:22-47 (a lista dos atalhos na atualização e o DICAS_AMBIENTE: aqui só a dica do 4, a troca é da T-2312); tests/instalar-perguntas.test.py:92 e :114 (cena_pty e cena_pty_passos); tests/instalar.test.py:928 (o caso "sem aparte na tela", que se inverte); tests/instalar-cli.test.py:779 (o --help confere '--ambiente {junto,spec,maquina}', e o argparse do instalar.py:58 tira as opções do ATALHOS: passa a '{junto,spec,maquina,aparte}'; só essa linha é desta tarefa, os casos de :789-797 e :879 são da T-2315); o teto de 600 linhas (tests/arquitetura.test.py:32): o tela/instalacao.py tem 553
- prova: ANTES, a tela mostra três atalhos; DEPOIS, a tela da instalação mostra quatro atalhos e o Personalizado, com o aviso de saída de dado no texto do 4; o Personalizado oferece três destinos por grupo; a tela da atualização lista o 4 com a dica; o --help do instalar lista o aparte entre as opções do --ambiente
- verifica: python3 tests/instalar-perguntas.test.py && python3 tests/instalar.test.py && python3 tests/instalar-saida.test.py && python3 tests/escolhas.test.py && python3 tests/destinos.test.py && python3 tests/instalar-cli.test.py && python3 tests/arquitetura.test.py
- executor: mecanico

### T-2315 — O instalar cria o sobreposto [concluida]
- refs: AC-2301, AC-2302, AC-2303, AC-2318
- depende: T-2307, T-2311
- motivo_depende: as flags --ambiente aparte e --destino planos=aparte saem do ATALHOS que a T-2311 abre (instalar.py:58)
- escreve: instalar.py, instalador/acoes.py, tests/instalar-cli.test.py, tests/igualdade-escolhas.test.py
- possui: -
- le: AmbienteLocal
- contexto: instalador/acoes.py:251-257 (git_dos_destinos: o resumo entra no bloco git, ao lado do destinos, do fora e do mensagem, só quando há destinos); instalar.py:58 e :62 (as flags), :528 (_ler_destinos), :540-541 (a recusa de hoje, que passa a aceitar o aparte), :153-170 (planejar); tests/instalar-cli.test.py:789-797 e :879 (os casos de destinos e do planos=aparte, que se inverte); tests/igualdade-escolhas.test.py:153 e :198 (os casos e o main; o gabarito em tests/fixtures/igualdade/ não se regrava); instalador/ambiente/local.py (o iniciar); as decisões "Onde mora o sobreposto" e "O teto de linhas" no plano
- prova: ANTES, o --ambiente aparte grava o kit.json sem criar o sobreposto, e o --destino planos=aparte é recusado; DEPOIS, as flags valem e criam o sobreposto; fora do git o atalho 4 recusa com o motivo; o sobreposto nasce com um commit, sem remoto, e o status do projeto sai vazio; a reinstalação não cria commit; o kit.json do instalar com destinos traz o git.resumo do atalho; o gabarito da F1 fica verde sem regravar, os casos legados não ganham resumo, e os casos sem aparte não criam HOME/.prumo nem prumo.ambiente
- verifica: python3 tests/instalar-cli.test.py && python3 tests/igualdade-escolhas.test.py && python3 tests/instalar.test.py && python3 tests/arquitetura.test.py
- executor: pleno
- decidir: código não lido: o ponto do fio do instalar (instalar.py, 772 linhas, na lista que só encolhe) depois de gravar os arquivos e o passo git, onde o iniciar entra com uma chamada só

### T-2312 — A troca de e para o atalho 4 pelo atualizar [concluida]
- refs: AC-2304
- depende: T-2306, T-2307, T-2311, T-2315
- motivo_depende: a troca grava o kit.json pelo git_dos_destinos, que a T-2315 faz levar o resumo
- escreve: instalador/tela/escolhas.py, atualizar.py, tests/escolhas.test.py, tests/atualizar-ambiente.test.py, tests/atualizar-sem-escrita.test.py
- possui: -
- le: DestinoAparte, ContratoAmbiente, AmbienteLocal, Sobreposto
- contexto: instalador/tela/escolhas.py:22-73 (trocar_ambiente e a chamada da prévia) e :98-109 (previa_da_troca); atualizar.py:209 (--escolhas), :248 (abrir_fio), :261-262 (a chamada das escolhas); instalador/ambiente/local.py (iniciar) e sobreposto.py (desligar, regravar); a decisão "A troca pelo atualizar --escolhas" no plano
- prova: ANTES, a troca para o 4 não cria sobreposto; DEPOIS, a prévia diz, antes do sim, o sobreposto que nasce, o que sai do índice do projeto e o commit no histórico; do 4 para o 3, o sobreposto fica intacto e desligado; o grupo que vai de aparte a projeto sai do índice do sobreposto; o atualizar de quem fica no 4 regrava os ganchos e o exclude do sobreposto; sem --aplicar, o sobreposto não muda; depois da troca, o git.resumo diz o atalho novo
- verifica: python3 tests/escolhas.test.py && python3 tests/atualizar-ambiente.test.py && python3 tests/atualizar-sem-escrita.test.py && python3 tests/atualizar-caracterizacao.test.py && python3 tests/arquitetura.test.py
- executor: pleno
- decidir: código não lido: o fio do atualizar (atualizar.py, 547 linhas, perto do teto de 600), onde o regravar do sobreposto entra a cada atualização e não só no --escolhas

### T-2314 — A documentação da F2 [concluida]
- refs: AC-2317
- depende: T-2310, T-2312, T-2313, T-2315
- motivo_depende: a documentação descreve o comando, a troca, o remover e o instalar como ficaram
- escreve: docs/DOCUMENTACAO.md, README.md, tests/doc-ambiente.test.py
- possui: -
- le: -
- contexto: docs/DOCUMENTACAO.md:380-391 (a seção do ambiente, "Os atalhos da tela são três"); README.md:96-100; tests/doc-ambiente.test.py (os casos da F1); as decisões do plano (o comando, os códigos de saída, a varredura, a lista de termos, o remover, os limites); no README, linguagem de quem chega, com o nome técnico só entre parênteses; o git.resumo do kit.json e o que ele não leva (o caminho local, a credencial, o host quando a spec não é aparte); os arquivos termos, aceitos e escapes são do dev, e o limite do git cru com os ganchos desligados fica dito; tests/doc-rede.test.py:21-29 e :97-107 (o trecho "O prumo usa a internet" do README: o enviar, o receber e o clonar usam a rede e entram nele)
- prova: ANTES, a doc fala em três atalhos e não tem o comando; DEPOIS, quatro atalhos, os sete subcomandos com os códigos de saída, o aviso de saída de dado, a lista de termos e onde ela mora, o que o remover faz com o sobreposto e os limites (o worktree ligado, o git clean -x, o git stash -a, o git cru com o hooksPath desligado); o README com o atalho 4 em linguagem simples
- verifica: python3 tests/doc-ambiente.test.py && python3 tests/doc-comandos.test.py && python3 tests/doc-rede.test.py
- executor: mecanico
```

## Fecho

No fim da fase:

1. `sh testar.sh` verde como portão. A saída mostra o número de harnesses.
2. O CI verde nas três células (Ubuntu 22.04 com Python 3.8, Ubuntu 24.04 e macOS 15 com Python 3.12, `.github/workflows/testar.yml:19-27`): conferir as duas rodadas pelo `gh` antes de qualquer tag.
3. `python3 pecas/claude/medir-consumo.py` no fim, com a saída colada na seção Execução.
4. A prova pela porta npm, não só pelo clone: `npm pack --ignore-scripts=false`, depois `npx --package=<tgz> prumo instalar --recomendado --ambiente aparte` num repositório novo, com o `HOME` de prova. O `git status --short --untracked-files=all` do projeto sai vazio, e o sobreposto tem um commit. Com o remoto escolhido num terminal (um `--bare` local), o `prumo ambiente enviar` passa; num segundo clone do projeto, o `prumo ambiente clonar` traz o ambiente.

### NÃO CONFERIDO

Nenhum. Os dois itens que ficaram abertos foram provados e estão na `## Execução` (CI nas três células e a porta npm).

| Item | Destino | Prova que fecha |
|---|---|---|

## Comunicados

- **C-151226-2242-151226-ambiente-f2-repositorio-a-parte → todas:** @0656c97 MONTAGEM escreve-sem-o-teste: a T-2311 põe o aparte no ATALHOS, e o --ambiente do instalar.py tira daí as opções aceitas; tests/instalar-cli.test.py:779 confere '--ambiente {junto,spec,maquina}' no --help e cai. O teste está no escreve da T-2315, não no da T-2311; o aviso do validador não o pegou porque o teste não cita o destinos.py. Plano 151226, T-2311 (teste da T-2315). RESOLVIDO (dono, 16/12/2026): o tests/instalar-cli.test.py entrou no escreve e no verifica da T-2311.
- **C-151226-2242-151226-ambiente-f2-repositorio-a-parteb → todas:** @0656c97 MONTAGEM nova: o ContratoAmbiente (instalador/ambiente/contrato.py:54-57) não tem o prumo/remoto-confirmado, que a T-2302, a T-2306, a T-2307 e a T-2309 usam; a varredura.py repete o literal sem conferir contra o contrato. Falta somar ARQ_REMOTO_CONFIRMADO antes da T-2306. Plano 151226. RESOLVIDO (dono, 16/12/2026): a T-2301, dona do contrato, foi reaberta para somar a constante e conferir o literal da varredura (o juiz provou que a T-2306 não pode editar o contrato de outra).
- **C-161226-0847-151226-ambiente-f2-repositorio-a-parte → todas:** @0656c97 @0656c97 MONTAGEM nova: a prova da T-2306 pede que o ls-files -o --exclude-standard do sobreposto, com o pathspec de prumo/caminhos, liste o ambiente também com um .gitignore do projeto em lista branca (*, !*.py), e o git não faz isso: o .gitignore da árvore vence o info/exclude do git-dir, o mesmo motivo que a decisão 'A barreira é o comando' dá para o add -A. Prova: repositório de prova com .gitignore '*' e '!*.py' e o info/exclude do plano: ls-files -o --exclude-standard -- docs/plans sai vazio; ls-files -o -X <git-dir>/info/exclude -- docs/plans sai docs/plans/a.md. Conflita a decisão 'O info/exclude do sobreposto' (a contagem pelo --exclude-standard) com a prova da T-2306, e chega à T-2307 (o salvar põe no índice por pathspec, e o add sem -f recusa o caminho que o .gitignore ignora). Falta decidir: contar com -X info/exclude sem --exclude-standard, ou manter o --exclude-standard e tirar o caso da prova. Plano 151226, T-2306 e T-2307. RESOLVIDO (dono, 16/12/2026): a contagem e o salvar passam ao `ls-files -o -X <git-dir>/info/exclude` e ao `add -f` da lista; o plano, a prova da T-2306 e a da T-2307 foram emendados.

## Execução

**Fase concluída em 16/12/2026.** As 16 tarefas `[concluida]`, o portão `sh testar.sh` verde (122 harnesses) em cada etapa, sem tag nem publicação.

- ci: verde (d2fe927), run 49859822178, na re-execução das células vermelhas: macOS 15 com Python 3.12 (24m32s), Ubuntu 22.04 com Python 3.8 (11m20s) e Ubuntu 24.04 com Python 3.12 (8m57s). Antes disso, o run do 6889c46 caiu em duas células: o macOS, por um defeito do teste (o `tempdir` do Mac é um link, e o teste do sobreposto comparava o `.git` por um caminho não resolvido; corrigido em 1634fb8, provado com `TMPDIR` num link simbólico e confirmado no Mac real), e o Ubuntu 3.12, no `assumir.test.sh` instalado, com código 1 e saída vazia. No run seguinte (d2fe927) o mesmo harness caiu de novo, agora no Ubuntu 3.8 e com a mensagem "assumir: não consegui montar o worktree temporário" (`assumir.sh:183`, o `git worktree add`), e a primeira rodada do macOS nem foi alocada pelo runner. Na re-execução, as três células passaram. Tratado como flake do runner, sem causa provada: nenhum arquivo do `assumir` mudou desde 0656c97, e o harness passou 8 de 8 em paralelo, em 4 CPUs, na máquina de prova. O diagnóstico ficou no kit (d2fe927: a saída vazia dita, o sinal dito, a pasta de trabalho mantida em falha) e o corte do log subiu de 5 para 40 linhas (43e047e, ainda sem push), para a próxima ocorrência trazer a mensagem do git inteira.
- A porta npm (Fecho, item 4), HEAD 43e047e, `HOME` de prova, nada publicado: o `npm pack --ignore-scripts=false` gerou o `.tgz` da versão 1.6.2 (928 arquivos, 4,2 MB) no ambiente real, porque o `prepack` exige o `prumo.termos` do git global; o `git status` do kit ficou vazio. Num repositório novo, `npx --package=<tgz> prumo instalar --recomendado --ambiente aparte --sem-perguntas` saiu 0, com o `git status --short --untracked-files=all` vazio, o sobreposto com 1 commit, o `prumo.ambiente` apontando para ele e o `git.resumo` "Num repositório à parte, sem remoto". O `prumo ambiente remoto <bare local>` num pty mostrou o aviso de saída de dado e pediu "Confirmar o remoto local? [s/N]"; com "s", saiu 0. O `salvar` saiu 0, e o `enviar` saiu 0 ("enviado: 2 commit(s) a local"), com os dois commits no bare. Num segundo clone, o `prumo ambiente clonar` saiu 0 ("227 arquivo(s) novo(s)", sobreposto ligado), o `estado` saiu 0 (ligação ok, 0 à frente, 0 atrás) e o `git status` do projeto saiu vazio. Avisos esperados: "ponte: origem sem origin" (o projeto de prova não tem `origin`) e "lista de termos vazia".
- A medição do fim da fase (`python3 pecas/claude/medir-consumo.py`), do histórico inteiro do Claude Code: 17.086 chamadas, contexto lido de 1,88 bilhão de tokens, custo equivalente de US$ 1.041,73; contexto por chamada de 110 mil na média e 76 mil na mediana; taxa de acerto do cache de 97,0% no principal e 92,7% nos subagentes; retrabalho de 35,4% (73 de 206 commits) e custo por entrega de US$ 5,06. A medida é do histórico, não da fase: o medidor não separa as sessões da F2 sozinho.

Resta ao dono, fora do plano: o push dos commits locais (43e047e e os dois de outra sessão, dd21a2a e 7a118c6), a tag e a publicação, quando decidir; a emenda dos menores que as etapas devolveram (a nota do `Codigo-HEAD` curto na T-2304, o `instalar.py` de 794 linhas, o `tests/remover.test.py` e o `tests/remocao.test.py` perto do teto de 600, o "a local" em `local.py:25` e o "host/caminho" do plano e de `destinos._host_valido`).

## Conferência

Painel: 2 juízes (o do `verificar-plano.sh`) · coerência e execução (T-2300, T-2301, T-2302, T-2303, T-2304, T-2306, T-2307, T-2308, T-2309, T-2311, T-2312, T-2315) · trava e segurança (T-2304) · degrau médio, porque o plano foi escrito no forte
Acima do painel: direção, porque o plano espera na fila antes da aprovação e o dono a pediu; trava e segurança também sobre a T-2302, a T-2307 e a T-2308, porque a saída de dado mora nelas e o validador as classifica pela pasta.

direção · juiz-medio · 0 BLOQUEIA, 3 CORRIGE, 2 NOTA · não fecha
trava e segurança · juiz-medio · 0 BLOQUEIA, 6 CORRIGE, 1 NOTA · não fecha
coerência e execução · juiz-medio · 0 BLOQUEIA, 7 CORRIGE, 0 NOTA · LIMITE · não fecha

Aceitos, todos com prova, aplicados no plano:
- direção: o consentimento do remoto, que só valia dentro do `remoto` (o host confirmado em `prumo/remoto-confirmado`, conferido pelo `enviar` e pelo `pre-push`; AC-2307); o `iniciar --remoto` saiu, para o consentimento ter um lugar só; a ordem com o 141226-3, que passou a recomendar o 141226-3 primeiro (QF-2300), e a troca do `depois:` dele, feita antes da resposta do dono, foi desfeita. As 2 NOTA também entraram: o patch-id e o endereço do MR no "Fora de escopo", e o `--aceitar` dito como novo em relação ao parecer.
- trava e segurança: a injeção pelo `Codigo-HEAD` no comando que o awk monta (`verificar-plano.sh:569`), provada em cópia (o sha validado e entre aspas, e o caso do trailer hostil na T-2304); o `prumo/caminhos` com as negadas, e o `add -f` do `settings.local.json` recusado (T-2300, T-2302, T-2306); o rastreio velho depois da troca de URL, que zerava a faixa (o `enviar` busca antes, o `remoto` apaga os refs, o `pre-push` varre as faixas da entrada padrão); a cobertura da varredura (o commit raiz, o merge, o binário que recusa, as chaves por sufixo e o limite de 8 para senha); o `pushurl` no aviso e o host confirmado; os aceitos e os termos à vista no aviso e no `estado`. A NOTA do `.gitignore` em lista branca, também provada, virou correção: o `salvar` põe no índice só o pathspec permitido.
- coerência e execução: as asserções de três atalhos (`tests/escolhas.test.py:154` e o `tests/destinos.test.py`) no `escreve` da T-2311; a spec à parte sem os planos à parte, recusada (decisão nova e AC-2300), com o aviso e o índice do Personalizado (`tela/instalacao.py:101` e `:112`) na T-2311; o `status` calado pelo `showUntrackedFiles=no`, trocado pelo `ls-files -o --exclude-standard`; os testes copiados ao projeto (`maquina.json:301` e `:329`), que pulam a conferência contra o `contrato.py`; a âncora do exclude no remover (`remocao.py:399-405`); a ajuda do `bin/prumo.mjs:91-98`; e o `tests/atualizar-sem-escrita.test.py` na T-2312. A prova ANTES da T-2315 foi reescrita.

LIMITE do juiz de coerência: a rodada do que ficou sem conferir foi ao `levantamento`, porque era checagem mecânica. Nenhum teste assere a ajuda nem o `COMANDOS` do `bin/prumo.mjs` (`bin/prumo.test.mjs:142-146` confere por substring); o `desconfig` aceita chave qualquer (`instalador/acoes.py:287-295`), e a T-2313 o cita; o `tests/doc-rede.test.py` exige o trecho de rede do README, e a T-2314 o soma ao `verifica`; o `tests/atualizar.test.py` não assere os atalhos, e o aviso dele na T-2311 fica.

Rebatidos: nenhum.

Dispensados pelos próprios juízes: o nome do sobreposto que orfanaria o ambiente (sem prova: a ligação mora no `.git/config` do projeto); a credencial da URL na saída de erro do `git push` (o push foi negado na cópia, sem prova).

Ao dono: a QF-2300 (a ordem com o 141226-3); as três novidades em relação ao parecer: o subcomando `remoto`, o `enviar --aceitar` só no terminal e o remover que desliga e não apaga o sobreposto.

Respostas do dono (15/12/2026): a F1 e a F2 na mesma versão; a ordem pela recomendação, esta F2 primeiro (a matriz do 141226-3 dá 0 de 2.140 no desenv 380d1a7, e o argumento do juiz de direção caiu); as novidades, como recomendadas. Pedido novo: o `git.resumo` no `kit.json` (AC-2318), somado às T-2300, T-2306, T-2307, T-2309, T-2312 e T-2315, sem juiz novo: soma um critério de texto, num arquivo que nenhum hook lê para decidir.

Sem `Fechamento:` (nenhum BLOQUEIA).

Emenda de 16/12/2026 (os quatro pontos da etapa 2): Painel: 1 juiz, coerência e execução (T-2301, T-2306, T-2307, T-2311) · juiz-forte, o autor foi no médio.
- coerência e execução · juiz-forte · 0 BLOQUEIA, 1 CORRIGE, 2 NOTA
- Aceitos: o CORRIGE (a T-2306 não pode editar o contrato da T-2301; provado pelo validador, e a T-2301 foi reaberta) e a NOTA da integração vazia sem `origin`. A NOTA do texto de ajuda do `--ambiente` é da T-2315.
- Rebatidos: nenhum.
- Ao dono: nenhum.

Emenda de 16/12/2026 (a contagem pelo `-X info/exclude`, na parada da T-2306): Painel: 1 juiz, trava e segurança e coerência (T-2306, T-2307) · juiz-forte, o autor foi no médio.
- trava e segurança e coerência · juiz-forte · 0 BLOQUEIA, 3 CORRIGE, 1 NOTA
- Aceitos: os três CORRIGE, todos provados em repositório de prova (o `add -u` com entrada ausente derruba o comando, o nome com acento exige `-z` e `--literal-pathspecs`, o `-o` não lista o rastreado mudado); a NOTA do `@0656c97` duplicado é do comunicado e fica.
- Rebatidos: nenhum.
- Ao dono: nenhum.
