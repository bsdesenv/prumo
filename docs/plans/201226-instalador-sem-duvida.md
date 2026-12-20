# O instalador sem dúvida: um fim só, o Recomendado num Enter e tudo em português

> 20/12/2026 · kit `prumo` · arquivo vivo · status: proposto · devs: 1 ·
> Nasce do pedido do dono em 20/12/2026: "o instalador é um facilitador, um layout onde ninguém precisa ter dúvida nenhuma; todos os passos o dev deve conseguir entender através do instalador sem precisar ir na documentação. Estude instaladores de NPX e faça com a melhor UX e UI." Entra na 1.7.0, que é a versão do ambiente de IA, por decisão do dono: o ambiente sai como 1.7.0 e a guarda como 1.8.0, para isolar o risco. O estudo de 15 padrões e 5 antipadrões (create-vite, create-next-app, create-astro, clack, shadcn e o clig.dev) e a auditoria das telas de hoje estão em `docs/plans/201226-instalador-sem-duvida/provas/` (a sessão os copia ao commitar o plano); as referências `A1` a `C` das decisões são dessa auditoria, no formato `<cenário>:<linha>` da saída limpa. O código auditado é o do 86a1eac e o do HEAD 0231ad3 (`git diff --stat 86a1eac HEAD -- instalador bin instalar.py atualizar.py remover.py ambiente.py problemas.py` sai vazio).
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado; a contagem de harnesses vai na seção Execução.

pode sair: não — proposto; nenhuma tarefa começou. Quando fechar, sai na 1.7.0 pelo cherry-pick dos commits dele no ramo `lancamento/1.7.0`, e o commit de versão é o último e é do dono.

## Contexto

O instalador pede o Enter e entrega, no fim, um resumo que nem sempre diz o que o dev precisa fazer. A auditoria de 20/12/2026 rodou oito sessões e três saídas auxiliares pela porta npm do pacote do 86a1eac, com um driver pty. O que ela achou, e o que a conferência desta sessão corrigiu:

- **O Recomendado não é "pronto num Enter".** A tela diz "Recomendado   pronto num Enter" (A1:35), e o fluxo tem 6 perguntas: os assistentes, "Como você quer instalar?", três telas de modelo do OpenCode e "Instalar agora?" (A1:13, :33, :65, :103, :139, :199). O Personalizar tem 10 (A2 a A4). O OpenCode não tem modelo recomendado, e as três telas respondem "decidir depois" por Enter (`instalador/perguntas.py:489`, a sequência que mantém os passos do OpenCode no Recomendado).
- **O fim não diz tudo o que é do dev.** No terminal, o fim já é um só para a tela e para as flags (`fechamento_tela`, `instalador/tela/instalacao.py:494`): a conferência desta sessão repetiu o `--recomendado` e dois `--sem-perguntas` por pty e o fim saiu com o mesmo desenho. A auditoria viu as "26 a 38 pendências" porque rodou as flags em pipe (B1:65 com 36, B2 com 26 e B3 com 38): em pipe o código é outro (`imprimir_resumo`, `instalacao.py:285`), uma caixa com a lista inteira do agente misturada com a do dev. São dois lugares que imprimem o fim. Em nenhum deles o "Falta você" traz o que de fato é do dev: só o commit do `.gitignore` e uma linha vaga, "decidir o que ficou para depois" (A1:303; `instalacao.py:518-524`). O `npm install` do plugin do OpenCode e os modelos do OpenCode caem no balde "cuida do resto do roteiro" (A1:299, "4 tarefas"), que é do agente. O ambiente à parte (A3, A4) não diz como ligar o servidor.
- **A trava não tem o mesmo padrão nos dois modos.** O interativo marca "sim" (A4:289) e as flags `--recomendado` também (`respostas.py:54`, `:404`); o `--sem-perguntas` deixa a trava pendente (B2:128). Isso é a regra da documentação (`docs/DOCUMENTACAO.md`, 16B.4: "as perguntas de consentimento não têm padrão: Enter deixa pendente; no terminal, o recomendado e a tela do git trazem os valores recomendados marcados e à vista"), mas nada na tela a explica.
- **Termos internos sem explicação.** A varredura provisória das 11 saídas por pty conta 36 linhas com um termo da lista fora de parênteses e de comando copiável: `kit.json` 11 (A1:263, A4:293), `hooksPath` 5 (A1:281, B1:62), `GRUPO` 6 e `etapa` 2 e `harness` 3 no `instalar --help` (C/help-instalar-limpa:2, :3, :8, :18, :23), `opcional` 4, `sobreposto` 2 (C/ambiente-enviar-limpa:1, C/help-geral-limpa:10), o placeholder `=ID` 2 (B1:132). A T-2500 refaz a conta com a ferramenta do plano e grava o ANTES definitivo. E não é só o termo: a opção do ambiente à parte diz "sem remoto; enviar é saída de dado" (`instalador/item_destinos.py:34`), uma frase que quem chega não entende; a regra do dono é que a frase inteira seja simples (D8).
- **A ajuda do `instalar` está meio em inglês.** 3 das 72 linhas (C/help-instalar-limpa:1, :15, :16: `usage:`, `options:` e `show this help message and exit`), e o erro de flag fora da lista sai em inglês, sem o conserto (`prumo instalar: error: argument --trava: invalid choice: 'talvez'`, conferido em 20/12/2026). As frases do argparse também mudam entre o Python 3.8 (`optional arguments`) e o 3.12 (`options`), e o CI roda os dois.
- **O `ambiente` fala a língua do kit.** `ambiente estado` sai com 9 linhas e um ALERTA que não explica o que são os termos (C/ambiente-estado-limpa:8); `ambiente enviar` sem servidor diz "o sobreposto não tem remoto" (C/ambiente-enviar-limpa:1). São 14 mensagens com "sobreposto" em `local.py`, `troca.py`, `clonar.py` e `sobreposto.py` (conferidas por `grep -n sobreposto`).
- **O que já está certo, e o plano só trava por teste.** Cancelar sai limpo: Esc e Ctrl-C nas telas dos assistentes, de "Como você quer instalar?", do modelo do OpenCode e de "Instalar agora?" saem 130 com "instalação cancelada: nada foi escrito" e "Para recomeçar: <comando>" (6 casos por pty, 20/12/2026; `instalar.py:328`, e `tests/instalar.test.py:884`, `:905`, `:940`, `:971` e `:1034` já os cobrem). Seis dos oito erros de uso conferidos já trazem o conserto (a flag que não vale, a pasta que não existe, o ambiente à parte fora do git, o modelo com erro de digitação, as flags que não se juntam e o comando desconhecido); os dois do argparse (`--etapa foo` e `--trava talvez`) saem em inglês e sem ele.
- **O kit grava o Laravel em toda instalação.** O `.mcp.json` e o `opencode.json` levam o servidor `laravel-boost` e a lacuna `<CAMINHO_ABSOLUTO_ARTISAN>`, o `pleno` instalado lista `mcp__laravel-boost` e o `settings.local.json` o habilita, seja qual for o projeto: 13 linhas em `pecas/`, `maquina.json`, `COMO-REPLICAR.md` e `manutencao/` (`git grep -n 'laravel-boost\|ARTISAN' -- pecas maquina.json COMO-REPLICAR.md manutencao | wc -l`); o código do instalador não cita pilha nenhuma (`git grep -ni 'laravel\|artisan' -- instalador instalar.py` dá 0). A D16 diz como isso vira dado.
- **A ajuda dos outros comandos também está em inglês.** `atualizar --help`, `remover --help` e `problemas --help` saem com `usage:`, `options:` e `show this help message and exit` (`python3 <comando>.py --help`, 20/12/2026), e o `ambiente --help` é uma linha só (`ambiente.py:24`). São quatro parsers do argparse, e o do `instalar` é um deles (`git grep -n ArgumentParser -- instalar.py atualizar.py remover.py problemas.py`).
- **O que a tela mostra também envelhece.** O site mostra o `instalar --simular --recomendado` num bloco escrito à mão (`docs/site/index.html:453-486`), que o `gerar-demonstracoes.py` não cobre: os cenários dele são trava, commit, entrega, plano e consumo (`:172`). A documentação cita o fim que vai mudar (`docs/DOCUMENTACAO.md:1860`: "decidir o que ficou para depois"). Nada confere esses textos com a saída real; a D17 muda isso.

## Fora de escopo

- **O `atualizar` e o `remover`, salvo o `--help` deles (T-2513).** Os ajustes de linguagem das outras mensagens pedem outro plano. O rótulo `roteiro:` e o texto do catálogo de problemas são compartilhados com os dois (`instalador/problemas.py:568`, `atualizar.py:235`, `remover.py:135`) e o `tests/atualizar-caracterizacao/` congela a saída do `atualizar`. O relatório do remover sobre o "sobreposto" (`instalador/remocao.py`) fica como está.
- **A lista do agente.** O `--simular` e as pendências em texto de agente (`instalador/pendencias.py`, com o `--modelo ...=ID`) seguem como são: é o que o agente lê (`COMO-REPLICAR.md:20-23`). Só o fim do `instalar` deixa de listá-las.
- **Oferecer a URL do servidor dentro do instalador, e uma flag `--remoto`.** Decisão D4: o `ambiente remoto` é o único lugar do consentimento.
- **O `--sem-perguntas` assumir padrões.** Decisão D7: quem quer os padrões usa `--recomendado`.
- **Escolher o modelo do OpenCode pelo dev.** Não há modelo recomendado; o passo do fim pergunta.
- **O que o instalador escreve nos projetos:** peças, instâncias, ordem das ações e seus nomes de arquivo. Só mudam as telas, os textos, a ajuda e os passos, e o servidor de uma pilha, que só entra com o "sim" do dev (D16).
- **A guarda (1.8.0).** Nenhum arquivo dela (lista em D12), nem a trava de comando destrutivo que só conhece o `artisan` (`pecas/claude/hooks/safety-net.fixtures.txt:87-97`), que é parte dela.
- **Outras pilhas além da do Laravel.** O catálogo da D16 nasce com a entrada que o kit já tinha; pilha nova é uma entrada de dado, e é de outro plano.
- **O texto do README.** Ele só traz a imagem do instalador (`README.md:119`), e o texto alternativo dela, "o projeto conferido, o resumo das escolhas, o que seria gravado e a frase para colar no agente", segue verdadeiro. O que o README, a documentação e o site mostram da tela entra no escopo pela D17 (T-2511).
- **A versão, a tag, a publicação e o `CHANGELOG.md` real:** do dono. A T-2510 só escreve o rascunho.
- **Cores, ícones, o spinner, a barra de progresso e o nome das fases de cópia no pipe** (a lista de arquivos copiados que o agente lê).
- **Commit deste plano:** o dono decide quando.

## Decisões

- **Do dono, em 20/12/2026:** o instalador é um facilitador; todos os passos se entendem pela tela, sem a documentação; estudar instaladores de NPX e fazer a melhor UX e UI. Entra na 1.7.0; o ambiente sai como 1.7.0 e a guarda como 1.8.0.

Tomadas pela sessão em 20/12/2026 (delegadas, de baixo risco), com o estudo como fonte e a auditoria como prova:

- **D1. O fim é um só, e sai de um lugar só.** Um módulo, `instalador/tela/fim.py`, imprime o fim da instalação no terminal e em pipe, e os dois caminhos do `instalar.py` o chamam (`_executar_tela`, `:740`, e `_executar`, `:772`). Três blocos, nesta ordem: **uma linha do que foi feito** (e, quando o instalador achou a pilha do projeto, a linha do que ligou: "Achei o artisan: liguei o servidor do Laravel (laravel-boost).", D16); **"Falta você"**, com só os passos do dev; **a frase para colar no agente**. O que muda de um modo para o outro é só a cor, o fio e o tempo. O fim fecha com o rodapé de hoje, numa linha cinza só e igual nos dois modos, no fim do bloco: a página do pacote, "MIT" e o titular lido do `LICENSE` (`ui.autor`, `instalador/ui.py:329`), como a caixa de hoje o põe (`instalacao.py:311`); o nome vem do `LICENSE` de propósito, e trocá-lo é fora de escopo. O `fechamento_tela`, o `imprimir_resumo` e o `agrupar_pendencias` que sobram saem (sem código morto), e com a caixa do pipe só o desenho dela sai: o rodapé fica. O `frase` e o `texto_frase` não saem: vão para o `fim.py`, e o `--simular` (`instalar.py:648`, e com ele o bloco do site) as chama de lá. Fonte: padrão 11 do estudo (VITE:779-786, NEXT create-app.ts:306-309, ASTRO messages.ts:105-136: o fim é uma lista curta de comandos copiáveis, em ordem) e antipadrão 1 (CLIG: "dumps pages and pages"; o que importa fica no fim). Prova: A1:285-313 (um "Falta você" com 1 item), A3:446 e A4:405 (nenhum), B1:63-166 (36 pendências).
- **D2. De quem é cada coisa.** O dev faz o que depende dele: o commit do `.gitignore`, onde fica o ambiente quando ficou sem resposta (o "Sem resposta sobre versionar" e sobre o ignore, `instalador/git.py:211` e `:224`, e o arquivo versionado sem resposta, `:205`), a trava de commit, os modelos que ficaram sem resposta (o OpenCode não tem modelo recomendado), o `npm install` do plugin do OpenCode (rede, e quem a usa é o dev) e o ambiente à parte (D4). O agente faz o que lê o projeto: documentos, arquivos a preencher, os módulos que dependem do código, a memória e os preços, o resto. Os módulos são do agente porque a documentação (16B.4, "não viram pergunta os opcionais que o agente decide") e o `fechamento_tela` já os põem lá; a auditoria os contou como do dev (RELATORIO, "Separação"), e o plano segue o código. A tabela mora em `instalador/passos.py`, que decide pela categoria da pendência (`git`, `trava`, `modelo`, `opencode` são do dev). As tarefas do agente chegam a ele pelo `caminho` e pelo `--simular`: o fim só as conta por tipo e diz onde está a lista inteira. Fonte: padrão 14 e a nota "Dev x agente" do estudo (nenhum instalador mistura a tarefa do agente na lista do dev).
- **D3. O "Falta você".** Cada passo é um número, uma frase em linguagem simples (o que fazer e por quê, em uma linha) e o comando copiável em linha própria, com a versão do pacote (`NPX`, `instalador/problemas.py:26`). Passo com mais de um comando leva letras. Placeholder (`<URL>`) traz o exemplo na mesma tela. Sem passo do dev, o bloco diz "Não falta nada para você: o resto é do agente." Fonte: padrões 10 e 11 do estudo (SHAD:368-380: a ferramenta para, diz o comando exato e a ordem).
- **D4. O ambiente à parte: o "Falta você" ensina a criar o repositório e a ligar o servidor, e o instalador não pede a URL.** O item é "Levar o ambiente a um servidor (opcional: sem isto ele fica só neste computador, com histórico)", com quatro letras: (a) **criar o repositório, passo a passo** (o texto abaixo); (b) `npx @bsdesenv/prumo@V ambiente remoto <URL>`, que mostra o que vai sair e pede o "sim"; (c) `npx @bsdesenv/prumo@V ambiente enviar`; (d) noutro computador, na raiz do mesmo projeto, `npx @bsdesenv/prumo@V ambiente clonar <URL>`. A letra a diz, para qualquer servidor git: crie um repositório novo, **privado** e **vazio** (sem README, sem .gitignore e sem licença) e copie o endereço dele, que termina em `.git`, como `https://servidor/equipe/ambiente.git`. E traz o caminho de dois servidores: **GitHub**, botão "+" no alto da página, "New repository", um nome, "Private", o README desmarcado, "Create repository", e copiar o endereço HTTPS da página que abre; **GitLab**, botão "+" no alto, "New project/repository", "Create blank project", um nome, "Private", "Initialize repository with a README" desmarcado, "Create project", botão "Code", e copiar o "Clone with HTTPS". Os nomes dos botões são os dos próprios sites, em inglês, e podem mudar; o texto diz isso numa linha (conferidos nas páginas de ajuda dos dois em 20/12/2026; o ponto exato do endereço é o NÃO CONFERIDO). O mesmo texto sai do `ambiente enviar` quando o ambiente ainda não tem servidor, de uma função só (`como_criar_o_repositorio`, em `instalador/passos_ambiente.py`), e o `ambiente estado` manda para ele. Uma frase diz, em linguagem simples, que enviar leva o ambiente para fora deste computador e que o passo b pede o "sim" do dev. Aparece com qualquer grupo em `aparte`, na tela e nas flags. Com o servidor já ligado (o host confirmado em `prumo/remoto-confirmado`, que quem roda o `instalar` de novo, ou depois do `ambiente clonar`, já tem), o item não manda criar o repositório nem escolher o servidor: traz só as letras c e d, com o endereço do servidor dito. Quem lê o host é o chamador (o `instalar.py`), e o `passos_do_ambiente` o recebe como parâmetro. **O instalador não oferece colar a URL, e não ganha `--remoto`.** Motivos: (1) o repositório vazio tem de existir antes, e quem acabou de instalar não o criou: a pergunta o prenderia no meio da instalação ou seria pulada; (2) o consentimento da saída de dado já mora num lugar só, o `ambiente remoto` (151226, "O remoto é escolha do dev"), e chamá-lo de dentro do `instalar` abriria um segundo caminho para ele, num `instalar.py` de 799 linhas que só pode encolher (`tests/arquitetura.test.py:33-48`); (3) o estudo não tem molde para pedir URL de servidor (nenhum dos quatro instaladores o faz; a nota "Próximo passo manual" só sustenta parar e dizer o comando exato, SHAD:368-380); (4) uma flag com a URL, que pode levar credencial, a deixaria nos argumentos do processo (CLIG: "Do not read secrets directly from flags"). **Pergunta aberta ao juiz de direção:** se o interativo devesse oferecer a URL, o custo é uma pergunta depois da instalação que chama a mesma função do `remoto`, com o mesmo aviso e a mesma confirmação (saída de dado, sem caminho novo), e sem a flag.
- **D5. O Recomendado é pronto num Enter, e diz a verdade.** O Recomendado responde pelos padrões e não pergunta o modelo do OpenCode: são 3 telas (os assistentes, "Como você quer instalar?" e "Instalar agora?"). Os três papéis do OpenCode ficam sem resposta, e o fim traz o passo "Escolher os modelos que ficaram sem resposta" com `npx @bsdesenv/prumo@V instalar`, que pergunta só o que está em aberto. O texto da opção deixa de dizer "pronto num Enter" e diz "usa os padrões, sem mais perguntas". O Personalizar não muda. Fonte: padrões 4 e 5 (NEXT index.ts:360-396: a pergunta-mãe, e quem aceita pula as outras). Prova: A1:13 a :199.
- **D6. Mostrar o que foi assumido e como trocar.** O "Resumo" do Recomendado ganha uma linha final: na tela, "Quer trocar algo? Volte com ← e escolha Personalizar."; nas flags, "Quer trocar algo? Rode de novo com a flag da linha: --opcional, --modelo, --ambiente ou --trava (instalar --help explica cada uma)." A linha do OpenCode diz em português que o modelo fica para o passo do fim, no lugar de "sessão: decidir depois · pleno: decidir depois · leve: decidir depois" (A1:183). Fonte: padrão 15 (NEXT index.ts:725-784, "Using defaults for unprovided options").
- **D7. O padrão da trava é um só, e vale quando o dev o aceita.** O "sim" vale nos três caminhos em que o dev responde: Enter na tela, `--recomendado` e `--trava sim`. O `--sem-perguntas` não assume nada: o que ficou sem resposta, a trava inclusive, vira passo do dev com o comando que o responde (`npx @bsdesenv/prumo@V instalar --trava sim`), e o fim diz, numa linha, que `--recomendado` responde tudo com o padrão. A regra é a que a documentação já dá (consentimento só vale quando o dev o dá; a tela do Recomendado o mostra marcado) e a que o estudo apoia: o antipadrão 4 (agir sem avisar sobre estado do dev, CLIG, Help) pesa mais que o `--yes` do Next, que também só aceita os padrões depois de mostrá-los (padrão 15). O `--sem-perguntas` é o modo do agente e do CI, e o roteiro de COMO-REPLICAR conta com ele sem padrões (`:195`, `:422`). O mesmo vale para ligar o servidor de uma pilha (D16): sem resposta, não liga. A linha do fim vem do estado ("há passo por falta de resposta"), não do modo, e por isso o mesmo conjunto de respostas dá o mesmo fim nos dois modos.
- **D8. Linguagem de quem chega: a frase inteira é simples, não só o termo.** Vale para as perguntas, as opções, o fim, o `--help` de todos os comandos, o `ambiente` e as mensagens de erro. Cinco regras: (1) frase curta, de até 25 palavras, com a palavra do dia a dia; (2) cada passo diz o que fazer e por quê, sem supor que o dev conhece o kit; (3) o nome simples vem primeiro, e o nome interno só entra depois, **entre parênteses**, quando o dev vai procurá-lo (um arquivo, um comando); (4) nada de expressão de oficina sem explicar; (5) o comando copiável não depende de termo solto no texto em volta. A máquina confere a lista e o tamanho da frase; se a frase é mesmo simples, quem lê as telas julga (NÃO CONFERIDO). A lista mora em `tests/instalar-auditoria/termos.txt` e começa com a da auditoria: sobreposto, kit.json, etapa, opcional, harness, hooksPath, `_fontes`, `_IAdoc`, ponte, mescla, docblock, precos.json, os ids do roteiro (`modelo-pendente`, `opcional-pendente`, `precos-ausente`, `opencode-npm`, `hooks-path`), os placeholders `ID`, `GRUPO` e `HARNESS`, e as expressões "saída de dado", "consentimento", "varredura", "instância" e "roteiro". Trocas: sobreposto vira "o repositório do ambiente"; etapa, "parte da instalação"; opcional, "extra"; harness, "assistente (Claude Code ou OpenCode)"; hooksPath, "as travas de commit deste clone"; `kit.json`, "o registro das suas escolhas"; "cuida do resto do roteiro", "cuida do restante"; "sem remoto; enviar é saída de dado" (`item_destinos.py:34`), "fica só neste computador, sem servidor"; "Mandar a outro servidor é saída de dado: decisão da equipe" (`item_destinos.py:30`), "Enviar para um servidor leva o ambiente para fora deste computador, e a equipe decide isso". Os nomes de pasta (`spec/_fontes`) só aparecem onde o dev vai abri-la, com o que ela guarda. Fonte: a regra "linguagem de quem chega" da memória do dono, a regra do dono de 20/12/2026 ("sem texto difícil nem jargão, tudo em linguagem direta e simples") e o padrão 3 (rótulo curto, padrão e dica em cada pergunta).
- **D9. A ajuda do `instalar` em português, com os exemplos primeiro.** `instalar --help` começa por "Uso", depois os exemplos, depois as opções agrupadas por assunto (o que instalar, o que fica no git, modelos, como rodar), cada uma com uma frase. O texto é montado pelo kit (`instalador/ajuda.py`), não pelo formatador do argparse, para não depender do Python (`optional arguments` no 3.8 e `options` no 3.12). O erro de flag fora da lista sai em português, diz os valores aceitos, dá um exemplo e sai 2. `--etapa` passa a dizer "roda só uma parte da instalação". A mesma montagem serve os outros comandos: `atualizar`, `remover` e `problemas` ganham `--help` em português pelo mesmo parser (T-2513), e o `prumo --help` e o `ambiente --help` dizem o que cada comando e subcomando faz (T-2507); nenhum `--help` imprime `usage:`, `options:` nem `show this help message and exit`. Fonte: padrão 1 (CLIG, Help: "Lead with examples"; VITE:48-62) e padrão 9 (CLIG, Errors; NEXT index.ts:196-201).
- **D10. O `ambiente` diz o próximo passo.** O `estado` termina com uma linha "Próximo passo:" (sem servidor, "crie o repositório, que o `ambiente enviar` explica como, e rode `ambiente remoto <URL>`"; com mudança não salva, `ambiente salvar`; com commit não enviado, `ambiente enviar`; em dia, "nada a fazer"), e cada linha diz o que significa. O ALERTA dos termos vira: "Antes de enviar, o prumo procura segredos e também os termos desta lista (nomes de clientes, sistemas ou pessoas que não podem sair do projeto). A lista está vazia: ponha um termo por linha em <arquivo>." O `enviar` sem servidor traz o passo a passo de criar o repositório (a mesma função da D4) e depois `ambiente remoto <URL>`, `ambiente enviar` e, noutro computador, `ambiente clonar <URL>`, no lugar de "o sobreposto não tem remoto". Os códigos de saída não mudam (0 a 4). Fonte: padrões 6 e 9, e o antipadrão 5.
- **D11. Cancelar e errar.** O comportamento de hoje está certo e vira teste nos 6 pontos conferidos; o erro de uso passa a trazer o conserto em português (D9); nenhuma saída despeja a pilha. Fonte: padrões 8 e 9.
- **D12. A linha da 1.7.0.** As tarefas commitam no desenv. No lançamento, os commits de código deste plano vão por cherry-pick ao ramo `lancamento/1.7.0`, que sai do 86a1eac, e o CHANGELOG da 1.7.0 se escreve nesse ramo (no 86a1eac ele não tem entrada nenhuma: `git log --oneline v1.6.2..86a1eac -- CHANGELOG.md` dá 0 commits, e são 67 commits desde a v1.6.2). Por isso nenhuma tarefa toca arquivo que a guarda tocou depois do 86a1eac: são 47 arquivos fora de `docs/plans/` (`git diff --name-only 86a1eac HEAD | grep -v '^docs/plans/'`): `CHANGELOG.md`, `README.md`, `docs/site/index.html`, `maquina.json`, `testar.sh`, `pecas/claude/hooks/guarda/` inteira, `pecas/claude/hooks/safety-net.sh`, `.fixtures.txt` e `.test.sh`, `pecas/opencode/plugins/safety-net.js` e `.test.mjs`, `tests/arquitetura.test.py`, `tests/atualizacao-pacote.test.sh`, `tests/doc-comandos.test.py`, `tests/empacotamento.test.sh`, `tests/instalacao.test.sh`, `tests/manifesto.test.py`, `tests/testar-saida.test.sh` e os `tests/guarda*`. As exceções: o `docs/DOCUMENTACAO.md`, só nas seções do instalador (16B.2 a 16B.4), do `ambiente` (o título "O repositório à parte") e da frase das peças que só conhecem o Laravel (linhas 49-53), fora dos trechos que a guarda mexeu (`git diff -U0 86a1eac HEAD -- docs/DOCUMENTACAO.md | grep '^@@'` dá quatro: o parágrafo "Ligar o servidor", nas linhas 435-436, e as linhas 964, 987 e 997-1053); e o `docs/site/index.html`, só o bloco do instalador e a legenda dele (linhas 453-486), que a guarda não mexeu (ela tocou as linhas 435 e 533: `git diff -U0 86a1eac HEAD -- docs/site/index.html | grep '^@@'`); e o `maquina.json`, só nas duas linhas de lacuna do `.mcp.json` e do `opencode.json` (628 e 635), longe do único trecho da guarda (`git diff -U0 86a1eac HEAD -- maquina.json | grep '^@@'` dá um só, `+210,7`). O `tests/instalacao.test.sh`, que é da guarda, preenche a lacuna por `sed` (`:101`) e não se toca: com o modelo sem a lacuna, o `sed` não troca nada, e o teste segue. Só os commits de código sobem: o cherry-pick de commit que toca `docs/plans/` falha no 86a1eac (`git apply --check` dá "patch failed: docs/plans/README.md:71"), e o plano, o índice, as marcas `[concluida]` e o rascunho do CHANGELOG ficam no desenv. Cada commit sobe sem a pasta `docs/plans/` (`git format-patch --stdout -1 <commit> -- . ':!docs/plans' | git am`). O commit de versão é o último e é do dono. A tarefa de documentação só começa com o `docs/DOCUMENTACAO.md` sem diff pendente de outra sessão, para o commit não misturar os trechos.
- **D13. Os dois runtimes sempre.** O instalador serve o Claude Code e o OpenCode, e cada AC vale nos dois: os cenários rodam com `--runtimes claude`, `--runtimes opencode` e os dois, com binários falsos (`PRUMO_CLAUDE` e `PRUMO_OPENCODE`, `instalador/acoes.py:71-76`; o `opencode models` falso, `instalador/modelos.py:62-64`). Só o fim do OpenCode traz o passo dos modelos e o do `npm install`; só o do Claude Code não tem passo de modelo (os três papéis dele têm padrão).
- **D14. A prova do DEPOIS repete a auditoria.** A T-2500 põe o driver pty e a medição em `tests/instalar-auditoria/`, e o portão (T-2508) as roda contra a árvore do kit. No fecho, as mesmas rodam pela porta npm (`--prumo "npx --yes --package=<tgz> prumo"`), contra o pacote do 86a1eac (ANTES) e o do HEAD (DEPOIS), nos mesmos 11 cenários. A medição conta: as telas do Recomendado, os termos sem explicação (meta 0), o "Falta você" com o passo certo em cada cenário, o mesmo fim nos dois modos e o `--help` em português.
- **D15. Os tetos de linhas.** O `instalar.py` (799 linhas) está na lista de `tests/arquitetura.test.py:39`, que reprova o arquivo da lista com 600 linhas ou menos, e esse teste a guarda tocou: o `instalar.py` fica entre 601 e 799. O `tela/instalacao.py` (564) só encolhe, porque o fim sai para o `fim.py`. O `perguntas.py` (577) não passa de 600. Docstring nova não cita plano, AC nem tarefa (`tests/arquitetura.test.py`, `CITA_PLANO`).

- **D16. A pilha é dado, não código.** O kit não é de uma pilha só, e uma instalação genérica não leva nada de uma (`docs/DOCUMENTACAO.md:49-53`: o núcleo não depende de uma pilha). Hoje toda instalação grava o servidor MCP do Laravel: o `pecas/mcp/mcp.json` e o `pecas/mcp/opencode.json` (`:16-18`) trazem o `laravel-boost` e a lacuna `<CAMINHO_ABSOLUTO_ARTISAN>`, o `pleno` lista `mcp__laravel-boost` (`manutencao/agentes/frontmatter/claude/pleno.yml:7`, que gera `pecas/claude/agents/pleno.md`), o `pecas/claude/settings.local.json:11` o habilita, o `maquina.json` declara a lacuna (`:628` e `:635`) e o `COMO-REPLICAR.md:332-333` manda preenchê-la. A decisão: os dois modelos de MCP ficam só com o que vale para qualquer projeto (`chrome-devtools-mcp` e `context7`), e o servidor de cada pilha vira uma entrada de dado em `pecas/mcp/pilhas.json`: o nome da pilha, o arquivo que prova que o projeto a tem (`artisan`), o servidor no formato do Claude Code e no do OpenCode, com o marcador `{ARQUIVO}` no lugar do caminho absoluto, e a ferramenta que o `pleno` ganha. Um código só (`instalador/pilhas.py`), que não cita nome de pilha, procura cada arquivo-sinal na raiz do projeto e, onde acha, junta o servidor nos quatro lugares; o fim diz o que achou. **Ligar o servidor é consentimento do dev, como a trava (D7).** O servidor roda `php <projeto>/artisan boost:mcp` toda vez que o assistente abre (o `pecas/claude/settings.json:3` tem `enableAllProjectMcpServers: true`), e isso é código do projeto, fora da vista da trava de comando: um `artisan` plantado bastaria. Por isso o Resumo, antes do "Instalar agora?", diz numa frase simples o que vai ligar e que roda: "Achei o artisan: vou ligar o servidor do Laravel (laravel-boost). Ele roda `php artisan boost:mcp` no seu projeto toda vez que você abre o assistente." A frase sai dos dados da entrada (pilha, arquivo, servidor, comando), sem texto por pilha no código. O dev aceita com o Enter (o "sim" do Recomendado e do Personalizar) ou com `--pilha sim`, e recusa com `--pilha nao` ou recusando o "Instalar agora?"; o `--sem-perguntas` sem `--pilha` não liga, e a pilha vira passo do dev com `npx @bsdesenv/prumo@V instalar --pilha sim`. A resposta fica no registro das escolhas, como a da trava, e o `instalar` seguinte pergunta só o que ficou em aberto. **O `juntar` só escreve nas cópias que o instalador criou nesta rodada.** Os quatro lugares são instâncias do projeto (`maquina.json:401` em diante), que o kit nunca troca: se a instância já existia (inclusive no `atualizar --reconfigurar --pelo-atualizar`, `instalador/tela/escolhas.py:62`), o `juntar` não a toca, e o "Falta você" traz o passo de acrescentar a entrada à mão (o modelo está no `pilhas.json` da pasta que o `npx @bsdesenv/prumo@V caminho` mostra). Assim nenhuma rodada religa o servidor que o dev tirou. **O `remover`** reconhece o `.mcp.json`, o `opencode.json` e o `pleno` como do kit quando só diferem do modelo pela entrada que veio do `pilhas.json` (`instalador/remocao.py:203-238`). **Projeto antigo sem Laravel** guarda o `laravel-boost` com a lacuna, um servidor quebrado; sem a pendência de hoje (`instalador/pendencias.py:151`), o kit avisa como passo do dev: "o servidor do Laravel no seu .mcp.json não tem o caminho, e este projeto não tem artisan: tire-o". A instância é do dev, e o kit só avisa. Pilha nova é uma entrada nova no JSON, sem linha de código. O caminho absoluto vem do que o instalador achou, e a lacuna `<CAMINHO_ABSOLUTO_ARTISAN>` some do `maquina.json` e do roteiro. O catálogo nasce com uma entrada, a do Laravel, que o kit já tinha: nenhum projeto Laravel perde o servidor (troca sem regressão). Duas tarefas: o código e o catálogo (T-2512), depois os modelos e as peças sem a pilha (T-2514), nessa ordem, para o servidor não sumir num commit e voltar noutro. Fonte: o princípio do kit e a regra do dono de 20/12/2026: o que é de uma pilha entra só quando o projeto tem a pilha, e a tela diz o que achou.
- **D17. Nada fica divergente: o que o prumo mostra é gerado, e o que a documentação cita é conferido.** Três regras, as três no portão (`sh testar.sh`): (1) o bloco do instalador no site sai do `manutencao/gerar-demonstracoes.py`, como os outros cinco, e o `--conferir` o confere (`tests/site.test.sh:9`); a imagem sai do mesmo bloco (`manutencao/gerar-instalador-png.py`); (2) todo trecho de tela citado no `README.md`, no `docs/DOCUMENTACAO.md`, no `docs/LEIA-ME.md`, no `COMO-REPLICAR.md` e no `ATUALIZAR.md` fica num bloco cercado com a etiqueta `tela`, e o `tests/doc-telas.test.py` confere que cada linha dele sai na saída real de um cenário da auditoria; (3) as frases que o prumo deixou de dizer (`tests/fixtures/frases-aposentadas.txt`: "pronto num Enter", "decidir o que ficou para depois", "o sobreposto não tem remoto", "26 pendências" e as que a T-2511 achar) não aparecem em nenhum desses arquivos nem no site. A saída real traz o que muda de máquina para máquina e de versão para versão: a versão do pacote (`@1.7.0`), a versão do Python (`instalar.py:213`, "Python %d.%d", e as células do CI rodam 3.8 e 3.12, `.github/workflows/testar.yml:21,23`) e a do Node, a duração, a pasta do projeto e o titular do `LICENSE`. Por isso há **uma lista fechada de trocas**, num lugar só, usada pelo gerador do site e pelo `doc-telas`: a versão do pacote vira `@V`; a do Python e a do Node viram `Python X.Y` e `Node X`; a duração vira `N s`; a pasta do projeto vira `<projeto>`; o titular vira `<titular>`. Cada troca tem a sua mutação nos testes (a saída com o valor de verdade sem trocar é reprovada, e a com o valor trocado passa). Quando uma versão muda uma tela, o portão fica vermelho até a documentação e o site a seguirem. Alternativa descartada: conferir só o site; o README e a documentação, que citam a tela em prosa, envelheceriam sem aviso.

## Histórias

### US-2500 — Terminar a instalação sabendo o que fazer

Como `dev que acabou de instalar o prumo`, quero um fim que diga o que foi feito e o que falta para mim, com o comando de cada passo, para não precisar abrir a documentação.

#### AC-2500 — O fim é um só, no terminal e nas flags

- **Dado** o mesmo projeto e as mesmas respostas, dadas uma vez pela tela e outra pelas flags (`--recomendado`)
- **Quando** a instalação termina
- **Então** o fim tem três blocos, nesta ordem: uma linha do que foi feito, o "Falta você" e a frase para colar no agente
- **E** o texto do fim, sem cor e sem o tempo, é igual na tela e nas flags, e igual em pipe, onde só o fio e a cor somem
- **E** nenhuma pendência do agente aparece numerada: o fim traz a contagem por tipo e uma linha dizendo onde está a lista inteira
- **E** o código que imprime o fim é um só: o fechamento do terminal e o resumo em caixa deixam de existir lado a lado
- **E** o fim fecha com o rodapé de hoje (a página do pacote, "MIT" e o titular do `LICENSE`), numa linha só, igual nos dois modos

Verificação:
1. `python3 tests/instalar-fim.test.py` (os três blocos e a ordem, no terminal e em pipe)
2. `python3 tests/instalar-linguagem.test.py` (o par tela × flags: o mesmo fim)
3. `python3 tests/instalar-saida.test.py` (o pipe sem lista numerada e com a linha da lista inteira)
4. `! git grep -nE 'def (fechamento_tela|imprimir_resumo|agrupar_pendencias)' -- instalar.py instalador`
5. `python3 tests/instalar-saida.test.py` (o rodapé numa linha só, no terminal e em pipe)

#### AC-2501 — O "Falta você" só traz o que é do dev

- **Dado** uma instalação com pendências dos dois donos: do agente (documentos, arquivos a preencher, módulos, memória) e do dev (o commit do `.gitignore`, a trava, os modelos do OpenCode, o `npm install` do plugin)
- **Quando** o fim sai
- **Então** o "Falta você" lista só os passos do dev, numerados, cada um com o que fazer em linguagem simples e o comando copiável em linha própria
- **E** sem passo do dev, o bloco diz "Não falta nada para você: o resto é do agente."
- **E** o `--simular` continua listando a lista inteira do agente, a mesma de antes

Verificação:
1. `python3 tests/instalar-passos.test.py` (a separação por categoria e o texto de cada passo, inclusive o de onde fica o ambiente)
2. `python3 tests/instalar-fim.test.py` (o bloco sem passo)
3. `python3 tests/instalar-saida.test.py` (o `--simular` com a lista inteira, igual à do ANTES)

#### AC-2502 — O ambiente à parte diz como ligar o servidor

- **Dado** um projeto com algum grupo do ambiente em `aparte` (`--ambiente aparte`, ou o Personalizado)
- **Quando** o fim sai, na tela ou pelas flags
- **Então** o "Falta você" traz o item "Levar o ambiente a um servidor (opcional)" com quatro letras: criar o repositório, passo a passo; `ambiente remoto <URL>`; `ambiente enviar`; noutro computador, `ambiente clonar <URL>`
- **E** a letra a vale para qualquer servidor git (repositório novo, privado, vazio, com o endereço copiado) e traz, para o GitHub e para o GitLab, onde clicar e o que marcar, uma linha por clique, mais a linha que diz que os nomes dos botões são os dos sites e podem mudar
- **E** o item diz, numa frase simples, que enviar leva o ambiente para fora deste computador e que o passo `remoto` pede o "sim" do dev, e dá um exemplo de endereço
- **E** com o servidor já ligado, o item não manda criar o repositório nem escolher o servidor: traz só enviar e clonar, com o endereço do servidor dito
- **E** sem grupo à parte o item não aparece, e o instalador não pergunta o endereço nem aceita uma flag para ele

Verificação:
1. `python3 tests/instalar-passos-ambiente.test.py` (as quatro letras, a ordem e os comandos)
2. `python3 tests/instalar-passos-ambiente.test.py` (a letra a: o texto geral, as linhas do GitHub e do GitLab e a dos nomes que mudam)
3. `python3 tests/instalar-fim.test.py` (a frase do "sim" e o exemplo de endereço, no fim)
4. `python3 tests/instalar-passos-ambiente.test.py` (o servidor já ligado: só as letras c e d)
5. `python3 tests/instalar-cli.test.py` (sem aparte, sem o item; a flag `--remoto` não existe e sai 2)

#### AC-2503 — O `--sem-perguntas` não assume, e o que falta vira passo

- **Dado** `--sem-perguntas --runtimes claude --ambiente junto`, sem `--trava`
- **Quando** a instalação termina
- **Então** nada foi assumido: a trava, e o que mais ficou sem resposta (onde fica o ambiente, o servidor da pilha, os modelos), aparece como passo do dev com o comando que o responde (`npx @bsdesenv/prumo@V instalar --trava sim`; `npx @bsdesenv/prumo@V instalar`, que pergunta só isso)
- **E** com `--trava sim`, o fim é o mesmo do interativo que respondeu "sim", texto por texto
- **E** o fim diz numa linha, sempre que há passo por falta de resposta, que `--recomendado` responde tudo com o padrão
- **E** a tela da trava e o `--recomendado` usam o mesmo padrão, o de `RECOMENDADO_GIT` (`instalador/respostas.py:54`)

Verificação:
1. `python3 tests/instalar-cli.test.py` (a trava e o "onde fica o ambiente" como passos, no `--sem-perguntas`)
2. `python3 tests/instalar-linguagem.test.py` (o par interativo × `--trava sim`)
3. `python3 tests/instalar-fim.test.py` (a linha do `--recomendado`, pelo estado e não pelo modo)
4. `python3 tests/instalar-perguntas.test.py` (o "sim" marcado na tela é o `RECOMENDADO_GIT`)

### US-2501 — O Recomendado é pronto num Enter

Como `dev que quer instalar sem decidir nada`, quero que o Recomendado use os padrões e me mostre o que usou, para instalar com Enters e saber como trocar depois.

#### AC-2504 — O Recomendado não faz perguntas de modelo do OpenCode

- **Dado** o Claude Code e o OpenCode encontrados nesta máquina
- **Quando** o dev escolhe o Recomendado e aperta Enter em cada tela
- **Então** são 3 telas de pergunta (os assistentes, "Como você quer instalar?" e "Instalar agora?"), e nenhuma é de modelo do OpenCode (ANTES: 6)
- **E** os papéis do OpenCode ficam sem resposta, e o fim traz o passo "Escolher os modelos que ficaram sem resposta" com `npx @bsdesenv/prumo@V instalar`
- **E** esse `instalar`, rodado depois, pergunta só o que ficou em aberto e grava a resposta
- **E** o Personalizar segue com as telas de modelo do OpenCode (10 telas, como hoje)

Verificação:
1. `python3 tests/instalar-perguntas.test.py` (a contagem de 3 telas por pty, com os dois assistentes)
2. `python3 tests/instalar-perguntas.test.py` (os três papéis sem resposta) e `python3 tests/instalar-passos.test.py` (o passo dos modelos)
3. `python3 tests/instalar-linguagem.test.py` (a continuação: o `instalar` seguinte pergunta e grava)
4. `python3 tests/instalar-perguntas.test.py` (o Personalizar com 10 telas)

#### AC-2505 — O Recomendado diz o que assumiu e como trocar

- **Dado** o Recomendado escolhido, na tela ou por `--recomendado`
- **Quando** o "Resumo" aparece, antes de "Instalar agora?" ou antes de escrever
- **Então** ele fecha com a linha de como trocar: na tela, voltar com ← e escolher o Personalizar; nas flags, a flag de cada linha
- **E** a opção "Recomendado" diz "usa os padrões, sem mais perguntas", e não "pronto num Enter"
- **E** a linha do OpenCode diz em português que o modelo fica para o passo do fim

Verificação:
1. `python3 tests/instalar-saida.test.py` (a linha de como trocar, na tela e nas flags)
2. `python3 tests/instalar-perguntas.test.py` (o texto da opção e a prévia)
3. `python3 tests/instalar-saida.test.py` (a linha do OpenCode)

### US-2502 — Tudo o que o prumo diz, em português simples

Como `dev que chega ao prumo agora`, quero ler tudo o que o instalador e o `ambiente` dizem sem conhecer o vocabulário do kit, em frases curtas e em português, para entender cada passo pela tela e pela ajuda.

#### AC-2506 — A frase inteira é simples, e o termo interno só aparece explicado

- **Dado** as 11 saídas da auditoria (os quatro caminhos interativos, as três instalações por flags, `ambiente estado`, `ambiente enviar`, `--help` e `instalar --help`) e os quatro `--help` a mais (C5 a C8: `atualizar`, `remover`, `problemas` e `ambiente`), com `--runtimes claude`, `--runtimes opencode` e os dois
- **Quando** se contam as linhas que citam um termo de `tests/instalar-auditoria/termos.txt` fora de parênteses e fora de comando copiável, e as frases de mais de 25 palavras
- **Então** a contagem de termos é 0 (ANTES: 36, provisório)
- **E** fora do `--help`, nenhuma frase das perguntas, das opções, do fim e das mensagens do `ambiente` passa de 25 palavras (o ANTES é o número que a T-2500 grava)
- **E** as duas frases que o dono apontou como difíceis saem: "sem remoto; enviar é saída de dado" (`item_destinos.py:34`) e "o sobreposto não tem remoto" (`troca.py:239`)
- **E** o nome interno que sobra aparece só entre parênteses, depois do nome simples
- **E** nenhum placeholder aparece sem exemplo na mesma tela (`ID`, `<URL>`, `GRUPO=`)

Verificação:
1. `python3 tests/instalar-linguagem.test.py` (a contagem 0 nos três jogos de runtimes)
2. `python3 tests/instalar-linguagem.test.py` (a frase de até 25 palavras) e `python3 tests/instalar-auditoria.test.py` (o contador, por mutação: a frase de 26 palavras é contada, a de 25 não)
3. `python3 tests/instalar-linguagem.test.py` (as duas frases ausentes) e `python3 tests/instalar-perguntas.test.py` (o texto novo da opção)
4. `python3 tests/instalar-auditoria.test.py` (a regra da explicação, por mutação: o termo solto é contado, o entre parênteses e o do comando não)
5. `python3 tests/instalar-linguagem.test.py` (os placeholders com exemplo)

#### AC-2507 — A ajuda do `instalar` é toda em português e começa pelos exemplos

- **Dado** `prumo instalar --help`, no Python 3.8 e no 3.12
- **Quando** o dev o roda
- **Então** nenhuma linha sai em inglês (ANTES: 3 de 72), o texto começa pelo uso e pelos exemplos, e as opções vêm agrupadas por assunto, cada uma com uma frase
- **E** o texto é igual no 3.8 e no 3.12
- **E** uma flag com valor fora da lista sai em português, com os valores aceitos e um exemplo, e a saída é 2
- **E** `--etapa` e `--runtimes` dizem para que servem, sem usar o nome interno sozinho

Verificação:
1. `python3 tests/instalar-ajuda.test.py` (nenhuma linha em inglês, a ordem dos blocos)
2. `python3 tests/instalar-ajuda.test.py` (o texto contra `tests/fixtures/instalar-ajuda.txt`, que o CI roda nas três células)
3. `python3 tests/instalar-cli.test.py` (o erro em português, com os valores e o exemplo, saída 2)
4. `python3 tests/instalar-ajuda.test.py` (o texto de `--etapa` e `--runtimes`)

#### AC-2508 — O `ambiente` diz o próximo passo, em linguagem simples

- **Dado** um ambiente à parte sem servidor e com a lista de termos vazia
- **Quando** o dev roda `ambiente estado`, `ambiente enviar` e `prumo --help`
- **Então** o `estado` diz o que cada linha significa e termina com "Próximo passo:" (sem servidor: criar o repositório, que o `ambiente enviar` explica como, e rodar `ambiente remoto <URL>`)
- **E** o alerta dos termos explica o que são os termos e onde pô-los
- **E** o `enviar` sem servidor traz o passo a passo de criar o repositório, com o GitHub e o GitLab, e depois `ambiente remoto <URL>`, `ambiente enviar` e, noutro computador, `ambiente clonar <URL>`: o mesmo texto da letra a do fim
- **E** nenhuma das 14 mensagens do comando usa "sobreposto" sem explicação, e a ajuda geral descreve o `ambiente` em linguagem simples
- **E** os códigos de saída não mudam: 0, 1, 2, 3 e 4

Verificação:
1. `python3 tests/ambiente-local.test.py` (o `estado` com o próximo passo, em cada situação)
2. `python3 tests/ambiente-local.test.py` (o alerta dos termos)
3. `python3 tests/ambiente-troca.test.py` (o `enviar` sem servidor: o texto é o de `como_criar_o_repositorio`, com as linhas do GitHub e do GitLab)
4. `python3 tests/ambiente-clonar.test.py && python3 tests/ambiente-sobreposto.test.py && node bin/prumo.test.mjs` (as mensagens e a ajuda geral)
5. `python3 tests/ambiente-comando.test.py` (os códigos de saída)

#### AC-2513 — A ajuda de todos os comandos é em português

- **Dado** `prumo --help` e o `--help` de `instalar`, `atualizar`, `remover`, `problemas` e `ambiente`, no Python 3.8 e no 3.12
- **Quando** o dev os roda
- **Então** nenhuma linha sai em inglês (ANTES: `usage:`, `options:` e `show this help message and exit` nos quatro que usam o argparse), e cada um diz para que serve, o uso e as opções
- **E** o `prumo --help` e o `ambiente --help` descrevem cada comando e cada subcomando em linguagem simples, com um exemplo
- **E** o erro de flag desconhecida ou de valor fora da lista, nos quatro, sai em português, com o conserto e saída 2
- **E** o texto é igual no 3.8 e no 3.12

Verificação:
1. `python3 tests/instalar-linguagem.test.py` (nenhuma linha em inglês nas ajudas dos seis comandos)
2. `python3 tests/ambiente-comando.test.py && node bin/prumo.test.mjs` (a ajuda do `ambiente` e a geral)
3. `python3 tests/atualizar.test.py && python3 tests/atualizar-caracterizacao.test.py && python3 tests/remover.test.py && python3 tests/problemas.test.py` (o erro e a ajuda em português nos três)
4. `python3 tests/instalar-ajuda.test.py` (o parser compartilhado: o mesmo texto, sem depender das frases do argparse de cada Python, que o CI roda nas três células)

### US-2503 — Sair limpo e errar com o conserto

Como `dev`, quero cancelar a qualquer pergunta sem sujeira e, quando errar uma flag, ver o que digitar no lugar.

#### AC-2509 — Cancelar sai limpo, e o erro traz o conserto

- **Dado** o `instalar` numa pergunta qualquer (os assistentes, "Como você quer instalar?", o modelo do OpenCode, "Instalar agora?")
- **Quando** o dev aperta Esc ou Ctrl-C
- **Então** sai 130 com uma linha ("instalação cancelada: nada foi escrito") e o comando para recomeçar, e nada foi escrito
- **E** o Ctrl-C durante a escrita diz quantas ações foram aplicadas e que rodar de novo refaz só o que falta
- **E** o erro de uso diz o valor aceito e um exemplo, em português, e nenhuma saída de erro despeja a pilha

Verificação:
1. `python3 tests/instalar-linguagem.test.py` (os 6 cancelamentos por pty: saída 130, a linha e a pasta intacta)
2. `python3 tests/instalar.test.py` (a interrupção durante a escrita)
3. `python3 tests/instalar-cli.test.py` (o erro de uso em português, sem pilha)

### US-2504 — A prova e a linha da 1.7.0

Como `dono do kit`, quero provar o antes e o depois pela mesma porta e lançar a 1.7.0 sem arrastar a guarda, para aprovar com número.

#### AC-2510 — A auditoria se repete pela mesma porta e mede

- **Dado** `tests/instalar-auditoria/medir.py` e o driver pty
- **Quando** roda com `--prumo "<comando>"` contra a árvore do kit ou contra o pacote npm
- **Então** imprime, por cenário, as telas de pergunta, o fim, os termos sem explicação, o "Falta você" e as linhas em inglês da ajuda
- **E** contra o pacote do 86a1eac reproduz o ANTES (6 telas no Recomendado, 3 linhas em inglês, as pendências do fim em pipe)
- **E** compara o fim da tela com o das flags e diz "igual" ou mostra a diferença

Verificação:
1. `python3 tests/instalar-auditoria.test.py` (os contadores, com telas gravadas)
2. `python3 tests/instalar-linguagem.test.py` (os cenários contra a árvore do kit)
3. `python3 tests/instalar-auditoria/medir.py --prumo "npx --yes --package=<pacote do 86a1eac> prumo"` (o ANTES, no Fecho)

#### AC-2511 — A 1.7.0 sai sem a guarda

- **Dado** os commits de código deste plano no desenv, depois do 86a1eac
- **Quando** se prepara o ramo `lancamento/1.7.0`
- **Então** nenhum commit do plano toca um dos 47 arquivos que a guarda tocou, salvo o `docs/DOCUMENTACAO.md` fora dos trechos dela, o bloco do instalador do `docs/site/index.html` e as duas linhas de lacuna do `maquina.json`
- **E** os commits de código sobem, em ordem e sem a pasta `docs/plans/`, sem conflito; o plano, o índice e o rascunho do CHANGELOG ficam no desenv
- **E** o rascunho do CHANGELOG traz as entradas do ambiente (141226-2 e 151226) e as deste plano, e o `CHANGELOG.md` real não foi tocado

Verificação:
1. `git diff --name-only 86a1eac HEAD | grep -v '^docs/plans/' > guarda.txt` antes da primeira tarefa, e depois de cada commit `git diff --name-only <commit anterior> <commit> | grep -Fxf guarda.txt` (só `docs/DOCUMENTACAO.md`, `docs/site/index.html` e `maquina.json` podem sair, e `git diff -U0` do commit não toca as linhas da guarda)
2. `git format-patch --stdout -1 <commit> -- . ':!docs/plans' | git am` de cada commit de código, num worktree do ramo `lancamento/1.7.0`, sem conflito (Fecho, item 5)
3. `grep -q '^## v1.7.0' docs/plans/201226-instalador-sem-duvida/changelog-1.7.0.md && git diff --quiet HEAD -- CHANGELOG.md`

#### AC-2512 — O site, o README e a documentação mostram o que o prumo faz hoje

- **Dado** o bloco do instalador no site (`docs/site/index.html:453-486`), hoje escrito à mão, e o texto da documentação que cita o fim (`docs/DOCUMENTACAO.md:1860`)
- **Quando** uma versão muda uma tela, como esta fase muda o Resumo e o fim
- **Então** o bloco do site é gravado pelo `manutencao/gerar-demonstracoes.py` a partir da saída real do `instalar --simular --recomendado`, num projeto descartável, e o `--conferir` sai 1 quando o site diverge; o portão (`tests/site.test.sh`) o roda
- **E** a imagem `docs/site/img/instalador.png` sai do mesmo bloco (`manutencao/gerar-instalador-png.py`), e a legenda não leva número escrito à mão (ANTES: "26 pendências")
- **E** todo trecho de tela citado no README, na documentação, no `COMO-REPLICAR.md` e no `ATUALIZAR.md` fica num bloco com a etiqueta `tela`, e o `tests/doc-telas.test.py` confere que cada linha dele sai na saída real de um cenário da auditoria
- **E** nenhuma frase que o prumo deixou de dizer (`tests/fixtures/frases-aposentadas.txt`) aparece nesses arquivos nem no site (ANTES: 3 linhas)

Verificação:
1. `python3 manutencao/gerar-demonstracoes.py --conferir && python3 tests/gerar-demonstracoes.test.py` (o bloco gerado bate com a saída; o site que diverge sai 1, por mutação)
2. `python3 tests/gerar-demonstracoes.test.py` (a legenda sem número à mão e cada troca da lista fechada, por mutação) e `sh manutencao/verificar-versao.sh v<versão>` (a imagem da mesma versão; o `testar.sh:136` o roda, e o `tests/site.test.sh` só roda o `--conferir`, sem conferir a imagem)
3. `python3 tests/doc-telas.test.py` (cada linha de bloco `tela` sai na saída real, depois das mesmas trocas; o bloco com uma linha trocada é reprovado, por mutação)
4. `python3 tests/doc-telas.test.py` (as frases aposentadas ausentes; o arquivo com uma delas é reprovado, por mutação)

### US-2505 — Cada projeto recebe só o que é dele

Como `dev de qualquer pilha`, quero que a instalação não grave nada de uma pilha que o meu projeto não usa, e que me diga o que ligou, para o ambiente não nascer com peça de outro stack.

#### AC-2514 — O servidor de uma pilha só entra quando o projeto tem a pilha

- **Dado** o `instalar` num projeto sem nenhum arquivo-sinal do catálogo (sem `artisan`), com `--runtimes claude`, `--runtimes opencode` e os dois
- **Quando** a instalação termina
- **Então** nem o `.mcp.json`, nem o `opencode.json`, nem o `pleno`, nem o `settings.local.json` trazem `laravel-boost`, e nenhuma lacuna `<CAMINHO_ABSOLUTO_ARTISAN>` fica (ANTES: os quatro trazem, em toda instalação: `git grep` das 13 linhas nas peças)
- **E** num projeto com `artisan` na raiz, o Resumo diz, antes do "Instalar agora?" e em frase simples, que vai ligar o servidor do Laravel e que ele roda `php artisan boost:mcp` no projeto toda vez que o assistente abre; com o "sim" do dev (Enter, `--recomendado` ou `--pilha sim`), o servidor entra nos quatro lugares com o caminho absoluto do `artisan`, e o fim diz "Achei o artisan: liguei o servidor do Laravel (laravel-boost)."
- **E** o `--sem-perguntas` sem `--pilha` não liga o servidor e traz o passo do dev com `npx @bsdesenv/prumo@V instalar --pilha sim`, e `--pilha nao` não liga e não traz passo
- **E** o `juntar` só grava na cópia que o instalador criou nesta rodada: a instância que já existia (inclusive no `atualizar --reconfigurar --pelo-atualizar`) fica intacta, e o "Falta você" traz o passo de acrescentar a entrada à mão
- **E** a pilha é dado em `pecas/mcp/pilhas.json`: pilha nova é uma entrada nova, e nenhum arquivo do instalador cita nome de pilha (`git grep -ni 'laravel\|artisan' -- instalador instalar.py` dá 0)
- **E** o `remover` apaga como do kit o `.mcp.json`, o `opencode.json` e o `pleno` que só diferem do modelo pela entrada que veio do `pilhas.json`, e o servidor não fica ligado
- **E** o projeto antigo que guarda o `laravel-boost` com a lacuna e não tem `artisan` recebe o aviso como passo do dev, e o arquivo dele não é tocado

Verificação:
1. `python3 tests/instalar-pilhas.test.py` (o projeto sem o arquivo-sinal, nos dois runtimes, nos quatro lugares: é esta a prova do "sem pilha") e `sh tests/instalacao.test.sh` (a instalação inteira com `artisan`: os dois projetos da fixture o têm, `:63` e `:134`)
2. `python3 tests/instalar-pilhas.test.py` (o projeto com `artisan`: os quatro lugares e a linha do fim) e `python3 tests/instalar-saida.test.py` (a frase do Resumo antes do "Instalar agora?")
3. `python3 tests/instalar-pilhas.test.py` e `python3 tests/instalar-cli.test.py` (o `--sem-perguntas` sem resposta, com `--pilha nao` e com `--pilha sim`)
4. `python3 tests/instalar-pilhas.test.py` (a instância existente intacta numa segunda rodada e pelo `atualizar --reconfigurar --pelo-atualizar`, com o passo no "Falta você")
5. `python3 tests/instalar-pilhas.test.py` (uma entrada de teste de outra pilha liga o servidor dela sem tocar o código) e `! git grep -niE 'laravel|artisan' -- instalador instalar.py`
6. `python3 tests/remover.test.py` e `python3 tests/instalar-pilhas.test.py` (o que passou pelo `juntar` sai pelo `remover`)
7. `python3 tests/instalar-pilhas.test.py` (o aviso do projeto antigo sem `artisan`, e o arquivo dele igual antes e depois)

## Notas técnicas

- **O fim por extenso.** O desenho abaixo é o do Recomendado, com os dois assistentes e o ambiente à parte. No pipe sai o mesmo texto, sem o fio e sem a cor.

  ```
  ◇  Instalado em 0,8 s  243 arquivos, nada sobrescrito
  │  Achei o artisan: liguei o servidor do Laravel (laravel-boost).
  │
  │  O agente termina lendo o seu projeto:
  │    escreve a spec/ e o CLAUDE.md      5 documentos
  │    preenche o que só o projeto sabe   18 arquivos
  │    decide os extras que dependem do código   5 módulos
  │    anota a memória e os preços        3 itens
  │    (a lista inteira, sem escrever nada: npx @bsdesenv/prumo@V instalar --simular)
  │
  │  Falta você
  │  1. Guardar no git a mudança do .gitignore:
  │       git add .gitignore && git commit -m "chore: ignora material de IA"
  │  2. Escolher os modelos que ficaram sem resposta (OpenCode):
  │       npx @bsdesenv/prumo@V instalar
  │  3. Instalar a dependência do plugin do OpenCode:
  │       cd .opencode && npm install
  │  4. Levar o ambiente a um servidor (opcional: sem isto ele fica só neste computador).
  │     Enviar leva o ambiente para fora deste computador: o passo b pede o seu "sim".
  │       a) Crie um repositório novo, privado e vazio (sem README, sem .gitignore, sem licença)
  │          e copie o endereço dele, que termina em .git. Em qualquer servidor git é assim.
  │          No GitHub: botão "+" no alto da página, "New repository", marque "Private",
  │          deixe o README desmarcado, "Create repository", e copie o endereço HTTPS.
  │          No GitLab: botão "+" no alto, "New project/repository", "Create blank project",
  │          marque "Private", desmarque "Initialize repository with a README", "Create project",
  │          botão "Code", e copie o "Clone with HTTPS".
  │          (Os nomes dos botões são os dos sites e podem mudar.)
  │       b) npx @bsdesenv/prumo@V ambiente remoto <URL>
  │       c) npx @bsdesenv/prumo@V ambiente enviar
  │       d) noutro computador, na raiz do mesmo projeto: npx @bsdesenv/prumo@V ambiente clonar <URL>
  │
  o  Abra o Claude Code ou o OpenCode nesta pasta e cole:
     Continue a instalação do ambiente de IA. O kit: npx @bsdesenv/prumo@V caminho
     npmjs.com/package/@bsdesenv/prumo · MIT · <titular do LICENSE>
  ```
  Quando ficou algo sem resposta, o "Falta você" ganha, na ordem, "Escolher onde fica o ambiente de IA" (`npx @bsdesenv/prumo@V instalar`, que pergunta só isso) depois do commit, e "Ligar as travas de commit deste clone" (`npx @bsdesenv/prumo@V instalar --trava sim`) depois dele; e uma linha avisa que `--recomendado` responde tudo com o padrão.
- **Os contratos.**
  - `ContratoMedida` (T-2500): `tests/instalar-auditoria/medir.py` com `--prumo "<comando>"`, `--runtimes claude|opencode|ambos` e `--cenario`; o driver manda tecla por nome e espera cada tela; os cenários usam binários falsos e um `HOME` e um repositório novos por corrida.
  - `ContratoPassoAmbiente` (T-2501): `passos_do_ambiente(destinos, npx, remoto)` devolve `[]` sem grupo `aparte`, ou o item da D4; `remoto` é o host confirmado (ou `None`), que o chamador lê de `prumo/remoto-confirmado` (`ARQ_REMOTO_CONFIRMADO`, `instalador/ambiente/contrato.py`), e com ele o item traz só as letras c e d. Um passo é um dicionário com `titulo`, `comando` (ou `None`) e `sub` (a lista de passos com letra). `como_criar_o_repositorio(npx)` devolve as linhas da letra a e dos comandos que a seguem, e é o que o `ambiente enviar` imprime sem servidor.
  - `ContratoPilhas` (T-2512): `achar(projeto, catalogo)` devolve a lista de pilhas achadas (`nome`, `arquivo`, `servidor`, `frase`), e `juntar(projeto, achadas, runtimes, criadas)` grava o servidor nos quatro lugares, só nas cópias que o instalador criou nesta rodada (`criadas`) e só com o "sim" do dev, e devolve o que ficou à mão por a instância já existir; a pendência do projeto antigo com a lacuna também sai daqui; o `instalar.py` passa a lista ao `imprimir_fim` (`achados`). O catálogo é `pecas/mcp/pilhas.json`.
  - `ContratoPassos` (T-2503): `separar(pendencias, destinos, runtimes, npx, remoto)` devolve a contagem do agente por tipo (documentos, arquivos, módulos, memória, resto) e a lista de passos do dev, na ordem: commit, onde fica o ambiente (o que ficou sem resposta sobre ignorar, versionar e destinos), trava, servidor da pilha (sem resposta, ou por a instância já existir), modelos, `npm install`, ambiente. É pura: não lê disco nem imprime.
  - `ContratoFim` (T-2505): `imprimir_fim(resultado, pendencias, kit, runtimes, segundos, destinos, remoto, achados, tela, com_frase)` imprime os três blocos e o rodapé de uma linha; `achados` são as frases do que a T-2512 ligou. `com_frase` é falso quando o `atualizar` chama o instalar (`--pelo-atualizar`).
  - `ContratoAjuda` (T-2502): `AnalisadorPt`, um `argparse.ArgumentParser` que monta a ajuda e o erro em português sem o formatador do argparse, e `montar(...)`, que devolve o parser do `instalar`; o `instalar.py` usa o parser dele, e o `atualizar`, o `remover` e o `problemas` usam a mesma classe (T-2513).
- **O que as telas reaproveitam.** A frase para o agente é a de hoje (`texto_frase`, `instalacao.py:240`, que se muda para o `fim.py` com o `frase`), porque o `COMO-REPLICAR.md:23` a documenta. A barra de fases, o `valor_fase` e o resumo mantêm o desenho; só os rótulos e valores trocam de palavra (`peças do kit`, `ignore do git`, `kit.json e 30 instâncias`, `core.hooksPath`, `instalar.py:387` e `instalacao.py:450-470`).
- **Os cenários da auditoria e os pares do "mesmo fim".** São 11: A1 (Recomendado), A2 (Personalizar, ambiente padrão), A3 (aparte), A4 (junto), B1 (`--recomendado`), B2 (`--ambiente aparte --runtimes claude --sem-perguntas`), B3 (`--ambiente maquina --runtimes claude,opencode --sem-perguntas`), C1 (`ambiente estado`), C2 (`ambiente enviar`), C3 (`prumo --help`) e C4 (`instalar --help`). Os `--help` a mais, de AC-2513: C5 a C8 (`atualizar`, `remover`, `problemas` e `ambiente`). Os cenários que o portão soma aos 11, para o estado do remoto e a máquina: o atalho `spec` (sem item do ambiente à parte), o à parte com o servidor já ligado (só as letras c e d), a segunda máquina depois do `ambiente clonar` (o item não manda criar o repositório) e o segundo dev no "junto", que clona o código e liga a trava no próprio clone (`docs/DOCUMENTACAO.md:1923`: o `core.hooksPath` é do clone), com o passo da trava quando o clone ainda não o tem e sem ele quando já tem. Os pares do "mesmo fim", com as mesmas respostas: Recomendado pela tela × `--recomendado`; Personalizar com o ambiente à parte × `--recomendado --ambiente aparte`; Personalizar com a trava em "decidir depois" × `--sem-perguntas` com as mesmas respostas. As flags rodam por pty, porque o dev as vê num terminal.
- **Como se contou cada número.**
  - 6 e 10 telas: `grep -oE '◆  [^│]*' <cenário>/sessao-limpa.txt | sed 's/ *$//' | awk '!v[$0]++'`, sem "Instalando".
  - 36, 26 e 38 pendências: `grep 'pendência(s)' B1..B3/saida-limpa.txt`.
  - 3 de 72 linhas em inglês: `grep -c 'show this help\|^usage:\|^options:' C/help-instalar-limpa.txt` e `wc -l`.
  - 36 linhas com termo: a varredura provisória, sem parênteses e sem comando, sobre as 11 saídas por pty; a T-2500 grava a definitiva.
  - 47 arquivos e 25 planos: `git diff --name-only 86a1eac HEAD | grep -vc '^docs/plans/'` e `| grep -c '^docs/plans/'`.
  - 67 commits e 0 no CHANGELOG: `git log --oneline v1.6.2..86a1eac | wc -l` e `... -- CHANGELOG.md | wc -l`.
  - 799, 564 e 577 linhas: `wc -l instalar.py instalador/tela/instalacao.py instalador/perguntas.py`.
  - 13 linhas do Laravel: `git grep -n 'laravel-boost\|ARTISAN' -- pecas maquina.json COMO-REPLICAR.md manutencao | wc -l`; 0 no instalador: `git grep -ni 'laravel\|artisan' -- instalador instalar.py | wc -l`.
  - 4 parsers do argparse: `git grep -n ArgumentParser -- instalar.py atualizar.py remover.py problemas.py | wc -l`.
  - 3 linhas com frase aposentada: `git grep -n 'decidir o que ficou para depois\|pronto num Enter\|26 pendências' -- README.md docs/DOCUMENTACAO.md docs/LEIA-ME.md COMO-REPLICAR.md ATUALIZAR.md docs/site/index.html` (a documentação `:1860` e o site `:480` e `:486`).
  - 14 mensagens com "sobreposto": `grep -n sobreposto instalador/ambiente/{local,troca,clonar,sobreposto}.py`, sem comentário nem docstring: `local.py:26`, `:254`, `:289`; `troca.py:239`, `:245`, `:255`, `:267`; `clonar.py:101`, `:104`, `:114`, `:115`, `:336`; `sobreposto.py:99`, `:101`.
- **Os textos do `ambiente`** (T-2507; o texto novo mantém o sentido e troca a palavra):

  | Onde | Hoje | Passa a dizer |
  |---|---|---|
  | `local.py:289` | "ligação: quebrada, o sobreposto <git-dir> não existe. Rode `prumo ambiente iniciar`" | "O ambiente deste projeto está ligado a um repositório que não existe mais (<git-dir>). Rode `prumo ambiente iniciar` para criá-lo de novo." |
  | `local.py` (o `estado`) | "remoto: sem remoto" / "pela última busca" / "não enviado" / "sem salvar" / "termos" / "aceitos em vigor" | uma frase por linha ("Servidor: nenhum, o ambiente está só neste computador", "Mudanças que ainda não foram salvas: 0", "Termos proibidos de sair do projeto: nenhum (<arquivo>)", "Envios aceitos por você apesar do alerta: nenhum") e a linha final "Próximo passo: ..." |
  | `local.py:300` | "a lista de termos está vazia ...: a varredura só acha segredo. Ponha ali os termos do projeto" | a frase da D10 |
  | `troca.py:239` | "recusado: o sobreposto não tem remoto; quem escolhe o remoto é o dev, com `prumo ambiente remoto <url>` num terminal" | "O ambiente ainda não tem servidor, e quem escolhe o servidor é você." e, em seguida, o texto de `como_criar_o_repositorio` (criar o repositório, GitHub e GitLab, `ambiente remoto <URL>`, `ambiente enviar` e `ambiente clonar <URL>` noutro computador) |
  | `troca.py:255` | "nada a enviar: o sobreposto ainda não tem commit" | "nada a enviar: o ambiente ainda não foi salvo (rode `prumo ambiente salvar`)" |
  | `clonar.py:101`, `:104` | "este projeto já tem o sobreposto ligado ..." / "já existe um sobreposto deste projeto, desligado, em ..." | a mesma frase com "o repositório do ambiente" |
  | `bin/prumo.mjs:~94` | "o sobreposto: iniciar, clonar, estado, salvar, enviar, receber, remoto" | "guarda o ambiente de IA num repositório à parte: iniciar, clonar, estado, salvar, enviar, receber, remoto" |

  Os outros textos do mesmo tipo seguem a regra da D8.
- **A conferência dos arquivos da guarda** (AC-2511) se roda por tarefa, no commit dela, com a lista gravada antes da primeira tarefa; só passam o `docs/DOCUMENTACAO.md` (nas seções da T-2509 e fora dos trechos da guarda), o bloco do instalador do `docs/site/index.html` (T-2511) e as duas linhas de lacuna do `maquina.json` (T-2514).
- **O pty no CI.** O Ubuntu 22.04 com Python 3.8 e o macOS 15 com Python 3.12 rodam `pty.fork`; o driver não usa `os.waitstatus_to_exitcode` (só do Python 3.9), e fecha o filho no fim de cada cenário.
- **Os avisos `escreve-sem-o-teste` do validador** (T-2504, T-2506, T-2507, T-2509, T-2511, T-2512, T-2513 e T-2514) são de testes que citam o arquivo da tarefa sem conferir o texto que ela muda (os `tests/escolhas.test.py`, `tests/atualizar-*.test.py`, `tests/doc-comandos.test.py`, `tests/raiz.test.py` e outros); os que rodam o `instalar` ou o `ambiente` entraram no `verifica` da T-2506 e da T-2507, e o portão do fim da etapa roda o resto. Os testes da guarda que o validador cita (`tests/guarda/casos/inofensivos.txt`, `tests/guarda-busca.test.py`) só citam o arquivo, e não se tocam. O juiz de coerência confere os que restam.
- O `testar.sh` acha sozinho todo `*.test.py` (`testar.sh:62`); os testes novos não precisam de registro. A pasta `tests/instalar-auditoria/` não tem `*.test.*` dentro, e o teste dela é `tests/instalar-auditoria.test.py`.

## Suposições

| ID | Suposição | Status | Resolução |
|---|---|---|---|
| ASM-2500 | O `npx @bsdesenv/prumo instalar` rodado num projeto já instalado pergunta só o que ficou em aberto e grava os modelos do OpenCode (a tela diz "já instalado: pergunta só o que ficou em aberto") | aberta | T-2508, o caso da continuação (AC-2504, verificação 3) |
| ASM-2501 | Nenhum passo do roteiro do agente (`COMO-REPLICAR.md`, `ATUALIZAR.md`) lê a lista de pendências do fim do `instalar` real: eles leem o `--simular` (`COMO-REPLICAR.md:20-23`), e as pendências do dev (git, trava) seguem impressas como passos | aberta | T-2506: `git grep -n 'pendência' -- COMO-REPLICAR.md ATUALIZAR.md` e `sh tests/roteiro.test.sh` |
| ASM-2502 | O driver pty e o texto da ajuda dão o mesmo resultado no Python 3.8 e no macOS | aberta | o CI nas três células (Fecho, item 2) |
| ASM-2503 | Os binários falsos (`PRUMO_CLAUDE`, `PRUMO_OPENCODE`) bastam para gerar as telas da auditoria, inclusive a lista de modelos do OpenCode | aberta | T-2500, o cenário A2 contra o pacote do 86a1eac |
| ASM-2504 | Os commits de código do plano, sem a pasta `docs/plans/`, sobem ao `lancamento/1.7.0` sem conflito, porque nenhum arquivo deles foi tocado pela guarda, salvo o `docs/DOCUMENTACAO.md`, o `docs/site/index.html` e o `maquina.json` fora dos trechos dela | aberta | Fecho, item 5 |
| ASM-2505 | O `atualizar` aceita como em dia o `pleno` que o instalador gravou com a ferramenta da pilha, sem tratá-lo como peça editada | fechada | O `pleno.md` é instância (`maquina.json:524`, dentro de "instancias" desde `:401`), e o kit nunca troca instância: o risco de peça editada não existe |
| ASM-2506 | A saída do `instalar --simular --recomendado` num projeto descartável é a mesma a cada corrida e em cada célula do CI, depois da lista fechada de trocas da D17 (versão do pacote, Python, Node, duração, pasta e titular) | aberta | T-2511, `--conferir` rodado duas vezes seguidas e o CI nas três células |

## Perguntas em aberto

- nenhuma. Respondidas pelo dono em 20/12/2026: o site entra na 1.7.0 (T-2511), e o README só muda se descreve a tela que muda (não descreve); o rodapé "MIT · titular" fica como o `LICENSE` o dá, e trocar o nome é fora de escopo.

## Grafo de execução

```plano
limite: 5
devs: 1
justificativa: 15 tarefas; a medida, os passos do ambiente à parte, a ajuda, o Recomendado e o código das pilhas abrem em paralelo (cinco áreas sem arquivo em comum); o gargalo é a corrente passos do ambiente, passos do dev, fim, fio do instalar e portão (uma tarefa por etapa, porque cada uma lê o contrato da anterior); as mensagens do ambiente esperam os passos do ambiente (usam o mesmo texto), os modelos sem a pilha esperam o código dela, e as outras ajudas esperam a classe da ajuda; a documentação e o rascunho do CHANGELOG fecham depois do portão, e o site e a conferência das telas na documentação por último, porque leem o que a documentação passou a citar

### T-2500 — A auditoria repetível [pendente]
- refs: AC-2506, AC-2510, AC-2513
- depende: -
- escreve: tests/instalar-auditoria/driver.py, tests/instalar-auditoria/medir.py, tests/instalar-auditoria/termos.txt, tests/instalar-auditoria.test.py
- possui: ContratoMedida
- le: -
- contexto: o drv.py e o RELATORIO da auditoria (docs/plans/201226-instalador-sem-duvida/provas/auditoria/, copiados no commit do plano); tests/instalar-perguntas.test.py:92 e :114 (cena_pty e cena_pty_passos: o molde do pty); instalador/acoes.py:71-76 e instalador/modelos.py:62-64 (os binários falsos); as decisões D8, D13 e D14 e as Notas técnicas (os 11 cenários, os pares do mesmo fim e como se contou cada número)
- prova: ANTES, a auditoria não se repete sem a sessão que a fez; DEPOIS, `medir.py --prumo "<comando>"` roda os 11 cenários e os quatro `--help` a mais (C5 a C8), cada um com um HOME e um repositório novos e binários falsos, e imprime por cenário as telas de pergunta, o fim, as linhas com termo sem explicação, as frases de mais de 25 palavras (fora do `--help`), o "Falta você", as linhas em inglês da ajuda e, para cada par, "igual" ou o diff do fim; contra a árvore do 86a1eac dá 6 telas no A1, 3 linhas em inglês no C4 e as pendências listadas no B1; o termo solto é contado, o entre parênteses e o do comando copiável não, e a frase de 26 palavras é contada e a de 25 não; o `termos.txt` traz a lista da D8, inclusive as expressões "saída de dado", "consentimento", "varredura", "instância" e "roteiro"; o driver roda no Python 3.8
- verifica: python3 tests/instalar-auditoria.test.py
- executor: pleno
- decidir: código não lido: o drv.py da auditoria e o cena_pty (tests/instalar-perguntas.test.py:92), para o driver mandar a tecla por nome (Enter, Esc, seta, Ctrl-C), esperar cada tela e valer no Python 3.8 e no macOS

### T-2501 — Os passos do ambiente à parte [pendente]
- refs: AC-2502
- depende: -
- escreve: instalador/passos_ambiente.py, tests/instalar-passos-ambiente.test.py
- possui: ContratoPassoAmbiente
- le: -
- contexto: a decisão D4 (o texto da letra a, com o GitHub e o GitLab, é o dela) e o desenho do fim nas Notas técnicas; ambiente.py:23-24 (o USO dos subcomandos); instalador/ambiente/local.py:26-30 (o AVISO de envio); instalador/ambiente/contrato.py (ARQ_REMOTO_CONFIRMADO, o arquivo do host confirmado); instalador/problemas.py:26 (NPX); instalador/destinos.py (o APARTE e os grupos); as regras da D8
- prova: ANTES, o ambiente à parte não traz passo no fim; DEPOIS, passos_do_ambiente(destinos, npx, remoto) devolve [] sem grupo aparte; com grupo aparte e sem servidor devolve o item "Levar o ambiente a um servidor (opcional)" com as letras a, b, c e d na ordem da D4, os três comandos com o NPX da versão, a frase de que enviar leva o ambiente para fora deste computador e o exemplo de endereço; a letra a traz o texto geral (privado, vazio, endereço que termina em .git), as linhas do GitHub e do GitLab e a dos nomes de botão que mudam; com o host em remoto devolve só as letras c e d, com o host dito; como_criar_o_repositorio(npx) devolve as linhas da letra a e dos três comandos seguintes, para o ambiente enviar usar; nenhum termo da lista fora de parênteses e nenhuma frase de mais de 25 palavras
- verifica: python3 tests/instalar-passos-ambiente.test.py
- executor: mecanico

### T-2502 — A ajuda em português [pendente]
- refs: AC-2507, AC-2513
- depende: -
- escreve: instalador/ajuda.py, tests/instalar-ajuda.test.py, tests/fixtures/instalar-ajuda.txt
- possui: ContratoAjuda
- le: -
- contexto: instalar.py:31-80 (EXEMPLOS e montar_parser: as opções e as frases de hoje); as decisões D8 e D9; instalar --help de hoje (72 linhas, 3 em inglês); tests/instalar-cli.test.py:259-262 e :837 (o que o teste já confere da ajuda); instalador/problemas.py:26 (NPX); tests/fixtures/igualdade (o molde de uma fixture); a classe AnalisadorPt é o que o atualizar, o remover e o problemas passam a usar na T-2513
- prova: ANTES, o instalar --help tem usage:, options: e show this help message and exit, e o erro de flag sai em inglês; DEPOIS, a classe AnalisadorPt (um ArgumentParser que monta a ajuda e o erro sem o formatador do argparse) devolve a ajuda com o uso, os exemplos, as opções por assunto e uma frase por opção, sem linha em inglês, em frases simples; o texto é igual ao da fixture (com a versão trocada), no 3.8 e no 3.12 porque o kit monta o texto sem o formatador do argparse; o valor fora da lista dá o erro em português com os valores aceitos e um exemplo e sai 2; --etapa e --runtimes dizem para que servem; a ajuda traz a flag --pilha sim|nao (ligar ou não o servidor da stack do projeto, D16) com um exemplo, junto da --trava; um parser pequeno de teste, feito com a classe, mostra a ajuda e o erro no mesmo desenho (a prova de que os outros comandos podem usá-la)
- verifica: python3 tests/instalar-ajuda.test.py
- executor: pleno
- decidir: portabilidade: o texto da ajuda e a mensagem de erro do parser sem depender das frases do argparse, que mudam entre o Python 3.8 (optional arguments) e o 3.12 (options)

### T-2503 — Os passos do dev [pendente]
- refs: AC-2501, AC-2503, AC-2514
- depende: T-2501, T-2512
- escreve: instalador/passos.py, tests/instalar-passos.test.py
- possui: ContratoPassos
- le: ContratoPassoAmbiente, ContratoPilhas
- contexto: instalador/tela/instalacao.py:472-491 (agrupar_pendencias: a contagem do agente por tipo, que passa para cá) e :494-543 (o texto do "Falta você" de hoje; o "Sem resposta" em :516-520); instalador/git.py:205, :211 e :224 (as pendências "Sem resposta sobre versionar", sobre o ignore e do arquivo versionado, que ficam sem resposta quando o dev não diz onde fica o ambiente); instalador/pendencias.py:150-176 (as de modelo, opencode e módulo); instalador/passos_ambiente.py; as decisões D2, D3, D5, D7 e D8 e as Notas técnicas
- prova: ANTES, só as categorias git e trava chegam ao "Falta você", e os modelos e o npm install do OpenCode caem em "cuida do resto do roteiro"; DEPOIS, separar(pendencias, destinos, runtimes, npx, remoto) devolve a contagem do agente (documentos, arquivos, módulos, memória, resto) e os passos do dev na ordem commit, onde fica o ambiente, trava, servidor da pilha, modelos, npm install, ambiente: o do servidor da pilha, sem resposta, com instalar --pilha sim, ou, por a instância já existir, com o que acrescentar à mão (a pendência da categoria pilha que a T-2512 gera, e a do projeto antigo sem artisan); o do commit com o comando extraído da pendência, o de onde fica o ambiente (quando ficou sem resposta sobre versionar ou ignorar) com instalar, que pergunta só isso, o da trava sem resposta com instalar --trava sim, o dos modelos com instalar, o do npm com cd .opencode && npm install, e o do ambiente pelo passos_do_ambiente com o remoto recebido; o módulo e a memória são do agente; sem passo, a lista vem vazia; a função não lê disco nem imprime; os textos seguem a D8
- verifica: python3 tests/instalar-passos.test.py
- executor: pleno
- decidir: código não lido: as pendências que o git.py e o pendencias.py geram (categoria, texto e onde), para ligar cada uma ao passo certo sem pôr o texto de agente na tela do dev

### T-2504 — O Recomendado num Enter [pendente]
- refs: AC-2504, AC-2505, AC-2506
- depende: -
- escreve: instalador/perguntas.py, instalador/item_destinos.py, tests/instalar-perguntas.test.py, tests/instalar.test.py
- possui: -
- le: -
- contexto: instalador/perguntas.py:285-340 (_recomendado e _previa_recomendado), :344-356 (_entrada: o rótulo e a dica "pronto num Enter"), :457-545 (_tela e a sequencia, que mantém os passos do OpenCode no Recomendado), :278-280 (o texto da trava com kit.json e core.hooksPath); instalador/item_destinos.py:19-34 (PREVIA e DICA, com "Frentes com outro dev", "saída de dado" em :30 e "sem remoto; enviar é saída de dado" em :34); tests/instalar-perguntas.test.py:92 e :114 (as cenas pty) e :383-413 (os casos do Recomendado); tests/instalar.test.py:933-937 (o texto de PREVIA que o teste confere); as decisões D5, D6 e D8
- prova: ANTES, o Recomendado faz 6 perguntas (3 de modelo do OpenCode) e a opção diz "pronto num Enter"; DEPOIS, com os dois assistentes o Recomendado faz 3 perguntas por pty, os três papéis do OpenCode ficam sem resposta, a prévia e a dica dizem "usa os padrões, sem mais perguntas" e que o modelo do OpenCode fica para o fim, o Personalizar segue com as 10 telas, o texto da trava e o da prévia do ambiente não trazem kit.json, core.hooksPath nem "Frentes com outro dev" sem explicação (o nome interno só entre parênteses), as frases "sem remoto; enviar é saída de dado" e "Mandar a outro servidor é saída de dado: decisão da equipe" saem, no lugar das trocas da D8, e nenhuma frase das perguntas e das opções passa de 25 palavras, e o "sim" marcado na tela da trava é o RECOMENDADO_GIT
- verifica: python3 tests/instalar-perguntas.test.py && python3 tests/instalar.test.py && python3 tests/arquitetura.test.py
- executor: pleno
- decidir: código não lido: a sequencia e o estado das respostas em _tela (perguntas.py:457-545) e as cenas pty que contam as telas do Recomendado, para tirar os passos do OpenCode sem mexer no Personalizar nem no "voltar"

### T-2505 — O fim único [pendente]
- refs: AC-2500, AC-2501, AC-2502
- depende: T-2503
- escreve: instalador/tela/fim.py, tests/instalar-fim.test.py
- possui: ContratoFim
- le: ContratoPassos
- contexto: instalador/tela/instalacao.py:494-543 (fechamento_tela: o fio, o peso e a frase no terminal) e :285-318 (imprimir_resumo: o pipe); instalador/ui.py (trilho, passo_feito, peso, acento, envolver, plural, em_terminal, autor); instalador/passos.py; as decisões D1, D3, D7 e D8 e o desenho do fim nas Notas técnicas; o texto da frase para o agente, que não muda (instalacao.py:240-252: o `texto_frase` e o `frase` se mudam para o fim.py, e o --simular, instalar.py:648, passa a chamá-los de lá); o rodapé de hoje (instalacao.py:311) e o que o tests/instalar-saida.test.py confere dele (:256, :328, :398, :487, :582)
- prova: ANTES, o fim sai por dois códigos (o fio no terminal e a caixa em pipe); DEPOIS, imprimir_fim() imprime a linha do que foi feito (com as frases dos achados da pilha, quando houver), a contagem do agente por tipo com a linha da lista inteira (instalar --simular), o "Falta você" numerado com o comando em linha própria e a frase para o agente, e o rodapé de uma linha (a página do pacote, MIT e o titular do LICENSE), no terminal e em pipe, com o mesmo texto fora da cor e do fio; sem passo do dev diz "Não falta nada para você: o resto é do agente."; com passo por falta de resposta traz a linha de --recomendado; com --pelo-atualizar não traz a frase; o frase e o texto_frase moram no fim.py, e a frase sai igual ao texto de hoje; nenhuma frase de mais de 25 palavras
- verifica: python3 tests/instalar-fim.test.py && python3 tests/arquitetura.test.py
- executor: pleno
- decidir: pergunta: o pipe imprime o mesmo desenho do fio, sem o ◇ e o │ | imprime só as linhas do texto, com o número e a letra do passo como único recuo

### T-2506 — O fio do instalar usa o fim e fala português [pendente]
- refs: AC-2500, AC-2502, AC-2503, AC-2505, AC-2507, AC-2509, AC-2514
- depende: T-2502, T-2504, T-2505, T-2512
- motivo_depende: a linha do OpenCode do Resumo repete a que a prévia do Recomendado (T-2504) escreve, e os dois jogos de texto têm de bater
- escreve: instalar.py, instalador/tela/instalacao.py, tests/instalar-saida.test.py, tests/instalar-cli.test.py
- possui: -
- le: ContratoFim, ContratoAjuda, ContratoPilhas
- contexto: instalar.py:41-80 (o parser, que passa a vir do ajuda.py), :387-393 (FASES e os rótulos), :584-591 (_abrir_a_saida), :740-799 (_executar_tela e _executar: as duas chamadas do fim); instalador/tela/instalacao.py:285-318 e :494-543 (saem), :398-448 (resumo_tela e o resumo da linha de como trocar), :450-470 (valor_fase); instalador/tela/fim.py (a função imprimir_fim); instalador/pilhas.py (achar, que o instalar.py chama depois das ações para ter os achados); instalador/ambiente/contrato.py (ARQ_REMOTO_CONFIRMADO: o instalar.py lê o host de <git-dir>/prumo/remoto-confirmado e o passa ao fim); tests/instalar-saida.test.py:236-300, :460-536 e :561-720 (as saídas congeladas do fim); tests/instalar-cli.test.py:259-262, :536-538 e :837; COMO-REPLICAR.md:20-25 (a leitura do --simular); as decisões D1, D6, D7, D8, D9 e D15
- prova: ANTES, o instalar.py chama dois fins (fechamento_tela e imprimir_resumo) e o parser do argparse; DEPOIS, os dois caminhos chamam imprimir_fim, o parser vem do ajuda.py, o "Resumo" do Recomendado fecha com a linha de como trocar (na tela e nas flags) e traz a linha do OpenCode em português, as fases e os valores trocam de palavra (peças do kit, ignore do git, kit.json e N instâncias, core.hooksPath ganham o nome simples), o --simular lista a lista inteira como antes, fechamento_tela, imprimir_resumo e agrupar_pendencias saem, o frase e o texto_frase vão para o fim.py e o --simular (instalar.py:648) os chama de lá, o Resumo traz, antes do "Instalar agora?", a frase da pilha achada (D16: o que vai ligar e que roda o php artisan do projeto ao abrir o assistente), o parser aceita --pilha sim|nao e o --sem-perguntas sem ela não liga, o instalar.py fica entre 601 e 799 linhas e o instalacao.py com 600 ou menos, e o erro de flag sai em português com saída 2; o instalar.py lê o host confirmado do ambiente (remoto) e as frases das pilhas achadas (achados) e os passa ao imprimir_fim, nos dois caminhos, de modo que quem roda o instalar de novo com o servidor ligado só vê as letras c e d
- verifica: python3 tests/instalar-saida.test.py && python3 tests/instalar-cli.test.py && python3 tests/instalar.test.py && python3 tests/instalar-fim.test.py && python3 tests/escolhas.test.py && python3 tests/atualizar-sem-escrita.test.py && python3 tests/arquitetura.test.py && sh tests/roteiro.test.sh
- executor: pleno
- decidir: pergunta: o Resumo sabe que o Recomendado foi usado pelo args["recomendado"] e pela marca que o _tela deixa nas respostas | pela comparação dos valores com RECOMENDADO_MODELO e RECOMENDADO_GIT

### T-2507 — O ambiente em linguagem simples [pendente]
- refs: AC-2506, AC-2508, AC-2513
- depende: T-2501
- motivo_depende: o enviar sem servidor imprime o texto de como criar o repositório que a T-2501 escreve, de uma função só
- escreve: instalador/ambiente/local.py, instalador/ambiente/troca.py, instalador/ambiente/clonar.py, instalador/ambiente/sobreposto.py, ambiente.py, bin/prumo.mjs, bin/prumo.test.mjs, tests/ambiente-local.test.py, tests/ambiente-troca.test.py, tests/ambiente-clonar.test.py, tests/ambiente-sobreposto.test.py, tests/ambiente-comando.test.py
- possui: -
- le: ContratoPassoAmbiente
- contexto: as decisões D4, D8 e D10 e a tabela dos textos do ambiente nas Notas técnicas (os 14 textos com "sobreposto" e o estado); instalador/passos_ambiente.py (como_criar_o_repositorio); instalador/ambiente/local.py:282-310 (o estado), :26-30 (o AVISO), :357-375 (o remoto); instalador/ambiente/troca.py:239-267 (as recusas do enviar); bin/prumo.mjs:91-98 (a lista de comandos da ajuda geral); ambiente.py:23-24 (o USO, que vira a ajuda do ambiente); bin/prumo.test.mjs:135, :141 e :258 (o teste das ajudas: os dois primeiros ficam para a T-2513, que muda o usage: do atualizar e do remover); os testes citam o texto de hoje, que passa a ser o novo
- prova: ANTES, o estado sai com 9 linhas e um ALERTA que não explica os termos, o enviar sem servidor diz "o sobreposto não tem remoto" e a ajuda geral descreve o ambiente como "o sobreposto", e o ambiente --help é uma linha só; DEPOIS, o estado diz o que cada linha significa e termina com "Próximo passo:" (sem servidor, em dia, com mudança não salva e com commit não enviado), o alerta dos termos explica o que são e onde pô-los, o enviar sem servidor traz o passo a passo de criar o repositório (GitHub e GitLab), o remoto, o enviar e o clonar, pelo mesmo texto de como_criar_o_repositorio, as 14 mensagens não usam "sobreposto" sem explicação, a ajuda geral e o ambiente --help descrevem cada comando e subcomando em linguagem simples e em português, e os códigos de saída 0 a 4 não mudam; nenhuma frase de mais de 25 palavras fora do --help
- verifica: python3 tests/ambiente-local.test.py && python3 tests/ambiente-troca.test.py && python3 tests/ambiente-clonar.test.py && python3 tests/ambiente-sobreposto.test.py && python3 tests/ambiente-comando.test.py && node bin/prumo.test.mjs && python3 tests/doc-comandos.test.py && python3 tests/raiz.test.py
- executor: mecanico

### T-2508 — O portão da experiência [pendente]
- refs: AC-2500, AC-2501, AC-2502, AC-2503, AC-2504, AC-2506, AC-2509, AC-2510, AC-2513
- depende: T-2500, T-2504, T-2506, T-2507, T-2513
- motivo_depende: o portão mede o que as cinco tarefas entregam (as telas do Recomendado, o fim, as mensagens do ambiente, as ajudas) e sai vermelho se uma faltar
- escreve: tests/instalar-linguagem.test.py
- possui: -
- le: ContratoMedida, ContratoFim
- contexto: tests/instalar-auditoria/medir.py e driver.py (os cenários e os contadores); as Notas técnicas (os 11 cenários e os C5 a C8, os pares do mesmo fim, os cenários do estado do remoto e da máquina, e os jogos de runtimes); as decisões D4, D5, D7, D8, D11 e D13; a medida é a do AC-2506 (termos 0, frase de até 25 palavras) e a do AC-2504 (3 telas); instalador/git.py:205-224 e docs/DOCUMENTACAO.md:1923-1924 (onde o segundo dev liga a trava)
- prova: ANTES, nada confere a experiência de ponta a ponta; DEPOIS, o teste roda os cenários contra a árvore do kit, com --runtimes claude, opencode e os dois, e confere: o Recomendado com 3 telas, 0 termos sem explicação, nenhuma frase de mais de 25 palavras fora do --help, o "Falta você" com o passo certo em cada cenário (os quatro passos do ambiente no A3 e no B2, a trava no B2, os modelos e o npm install com o OpenCode), o mesmo fim nos três pares, a ajuda dos seis comandos sem linha em inglês, os 6 cancelamentos por pty (saída 130 e a pasta intacta) e a continuação do Recomendado (o instalar seguinte pergunta e grava os modelos); e os cenários do estado do remoto e da máquina: o atalho spec sem o item do ambiente, o à parte com o servidor já ligado (só as letras c e d, com o host), a segunda máquina depois do ambiente clonar (sem o passo de criar o repositório) e o segundo dev no junto, que liga a trava no próprio clone (com o passo da trava quando o clone ainda não a tem e sem ele quando já tem); leva menos de 90 s
- verifica: python3 tests/instalar-linguagem.test.py
- executor: pleno
- decidir: código não lido: o driver pty e a medida de tests/instalar-auditoria (a T-2500) e o estado do remoto que o instalar.py lê, para armar cada cenário do estado do remoto e da máquina sem ligar servidor de verdade

### T-2509 — A documentação do instalador e do ambiente [pendente]
- refs: AC-2512
- depende: T-2508, T-2514
- motivo_depende: a documentação descreve o texto que o portão da experiência já conferiu (T-2508) e o que o kit instala sem a pilha (T-2514), e não o que ainda pode mudar
- escreve: docs/DOCUMENTACAO.md, tests/doc-ambiente.test.py
- possui: -
- le: -
- contexto: docs/DOCUMENTACAO.md:49-53 (as peças que só conhecem o Laravel: passa a ser só a trava), :1713-1760 (16B.2, o contrato da linha de comando), :1805-1911 (16B.3, a abertura, as perguntas e o fim; o fim citado em :1860) e :1912-1937 (16B.4, as perguntas do terminal), e o título "O repositório à parte" e o `prumo ambiente` (a partir da linha 431): só estas seções e fora das linhas 435-436 (o parágrafo "Ligar o servidor"), 964, 987 e 997-1053, que são da guarda (git diff -U0 86a1eac HEAD -- docs/DOCUMENTACAO.md | grep '^@@'); tests/doc-ambiente.test.py (o molde dos casos); as decisões D1 a D11, D16 e D17 e as Notas técnicas; começa só com o docs/DOCUMENTACAO.md sem diff pendente de outra sessão (git diff --quiet -- docs/DOCUMENTACAO.md)
- prova: ANTES, a documentação diz que o fim lista só o commit do .gitignore e a decisão para depois, que o Recomendado tem 6 telas e que o kit tem duas peças só do Laravel; DEPOIS, as seções dizem o fim em três blocos, o que é do dev e o que é do agente, os passos do ambiente à parte, o Recomendado em 3 telas com os modelos do OpenCode no fim, o --sem-perguntas sem padrões, a ajuda de todos os comandos em português e a pilha como dado (só a trava ainda conhece o Laravel); o fim e o enviar sem servidor aparecem em blocos cercados com a etiqueta tela, com o texto real que a T-2508 conferiu; o tests/doc-ambiente.test.py ganha os casos dessas frases e dos blocos; nenhuma linha fora das seções muda
- verifica: python3 tests/doc-ambiente.test.py && python3 tests/doc-comandos.test.py && python3 tests/doc-rede.test.py
- executor: mecanico

### T-2510 — O rascunho do CHANGELOG da 1.7.0 [pendente]
- refs: AC-2511
- depende: T-2508, T-2514
- motivo_depende: o rascunho conta o que o dev vê, e isso só está fechado depois do portão da experiência e da pilha como dado
- escreve: docs/plans/201226-instalador-sem-duvida/changelog-1.7.0.md
- possui: -
- le: -
- contexto: git log v1.6.2..86a1eac (67 commits) e os planos docs/plans/141226-2-ambiente-f1-escolha-por-grupo.md e docs/plans/151226-ambiente-f2-repositorio-a-parte.md (uma entrada por mudança que as histórias de cada plano listam, com a "Mudança de comportamento" que elas dizem); este plano (as histórias AC-2500 a AC-2514, uma entrada por história que o dev vê); o formato das entradas é o do CHANGELOG.md na v1.6.2 (git show 86a1eac:CHANGELOG.md, linhas 1-40): negrito no título, o que muda, "Mudança de comportamento" quando houver, e o plano entre parênteses; o CHANGELOG.md real não se toca
- prova: ANTES, a 1.7.0 não tem entrada nenhuma no CHANGELOG, e o ## Não lançado do desenv só traz a guarda; DEPOIS, o rascunho abre com "## v1.7.0" e traz uma entrada por mudança que o dev vê, das duas fases do ambiente (141226-2 e 151226) e deste plano, cada uma com a mudança de comportamento dita e o plano entre parênteses, para o dono aprovar
- verifica: grep -q '^## v1.7.0' docs/plans/201226-instalador-sem-duvida/changelog-1.7.0.md && grep -q '141226-2' docs/plans/201226-instalador-sem-duvida/changelog-1.7.0.md && grep -q '151226' docs/plans/201226-instalador-sem-duvida/changelog-1.7.0.md && grep -q '201226' docs/plans/201226-instalador-sem-duvida/changelog-1.7.0.md
- executor: mecanico

### T-2511 — O site e a documentação mostram a saída real [pendente]
- refs: AC-2512
- depende: T-2500, T-2506, T-2509
- motivo_depende: o bloco do site e o doc-telas leem a saída final do instalador (T-2506) e os blocos tela que a documentação ganha (T-2509); sem eles o doc-telas sairia vermelho com a frase velha que a T-2509 tira
- escreve: manutencao/gerar-demonstracoes.py, tests/gerar-demonstracoes.test.py, docs/site/index.html, docs/site/img/instalador.png, tests/doc-telas.test.py, tests/fixtures/frases-aposentadas.txt
- possui: -
- le: ContratoMedida
- contexto: a decisão D17; manutencao/gerar-demonstracoes.py:32-60 (rodar e projeto), :172 (CENARIOS) e :188-222 (main e o --conferir); docs/site/index.html:453-486 (o bloco à mão e a legenda: só estas linhas, porque a guarda tocou as 435 e 533); manutencao/gerar-instalador-png.py (a imagem sai do bloco do site; precisa de Chrome, que há em /usr/bin/google-chrome); tests/gerar-demonstracoes.test.py (o molde dos casos); tests/site.test.sh; tests/instalar-auditoria/medir.py (os cenários de que o doc-telas confere as linhas); o PRUMO_CLAUDE falso (instalador/acoes.py:71-76)
- prova: ANTES, o bloco do instalador do site é texto à mão com "26 pendências" na legenda, e nada confere o README nem a documentação; DEPOIS, CENARIOS ganha instalador (roda instalar.py --simular --recomendado num projeto descartável com o PRUMO_CLAUDE falso; a saída passa pela lista fechada de trocas da D17, num lugar só: versão do pacote vira @V, Python e Node viram Python X.Y e Node X, a duração vira N s, a pasta vira <projeto> e o titular vira <titular>), o pre vira data-demo="instalador" e mantém o data-term, a legenda não leva número escrito à mão, e a imagem é regerada com gerar-instalador-png.py; o --conferir sai 1 quando o bloco diverge (mutação) e dá a mesma saída em duas corridas seguidas; tests/doc-telas.test.py confere que cada linha dos blocos tela do README, da DOCUMENTACAO, do LEIA-ME, do COMO-REPLICAR e do ATUALIZAR sai na saída real de um cenário depois das mesmas trocas, e que nenhuma frase de frases-aposentadas.txt (pronto num Enter, decidir o que ficou para depois, o sobreposto não tem remoto, 26 pendências e as que esta tarefa achar) aparece nesses arquivos nem no site; a mutação de cada um é reprovada, e cada uma das cinco trocas tem a sua (o valor de verdade sem trocar reprova, o trocado passa); o --conferir dá o mesmo resultado no Python 3.8 e no 3.12
- verifica: python3 manutencao/gerar-demonstracoes.py --conferir && python3 tests/gerar-demonstracoes.test.py && sh tests/site.test.sh && python3 tests/doc-telas.test.py
- executor: pleno
- decidir: pergunta: a lista de trocas mora em manutencao/gerar-demonstracoes.py e o doc-telas a importa | mora num módulo próprio em manutencao/, que os dois importam
- justificativa_pleno: o gerador, o doc-telas, a lista de trocas e as mutações de cada troca formam um desenho só, e o site, a imagem e a lista de frases aposentadas são o que ele grava; separar a repetição em outra tarefa deixaria duas tarefas a mexer no mesmo contrato de normalização

### T-2512 — As pilhas do projeto, por dado [pendente]
- refs: AC-2514
- depende: -
- escreve: pecas/mcp/pilhas.json, instalador/pilhas.py, instalador/acoes.py, instalador/copias.py, instalador/respostas.py, instalador/remocao.py, instalador/pendencias.py, tests/instalar-pilhas.test.py
- possui: ContratoPilhas
- le: -
- contexto: a decisão D16; pecas/mcp/mcp.json e pecas/mcp/opencode.json:16-18 (o servidor laravel-boost de hoje e o formato nos dois runtimes); manutencao/agentes/frontmatter/claude/pleno.yml:7 (a ferramenta mcp__laravel-boost); pecas/claude/settings.local.json:11 (enabledMcpjsonServers); instalador/copias.py (planejar: a ordem das ações) e instalador/acoes.py (como a ação grava e como a cópia da instância deixa a lacuna); instalador/modelos.py (grava os modelos no opencode.json: a ordem entre as duas escritas); instalador/respostas.py:54 e :404 (RECOMENDADO_GIT e o registro das escolhas, onde a resposta da pilha fica como a da trava); instalador/remocao.py:203-238 (instancia_apagavel: hoje o pleno e o .mcp.json que passaram por aqui viram "preenchida pelo projeto; apague à mão"); instalador/pendencias.py:150-176 (a pendência da lacuna de hoje, que some quando a T-2514 tira a lacuna: o aviso do projeto antigo sem artisan a substitui); instalador/tela/escolhas.py:62 (o atualizar --reconfigurar --pelo-atualizar chama o instalar de novo); maquina.json:401 em diante (as instâncias, que o kit nunca troca); tests/modelos.test.py:132 e :200 (fixtures com a lacuna: só leem); tests/remover.test.py (o molde dos casos de instância); o juntar só escreve na cópia criada nesta rodada, e troca a lacuna que o modelo de hoje ainda traz até a T-2514; conferir por onde o atualizar lista as pendências (atualizar.py:485-505, fechar_relatorio) para pôr o aviso do projeto antigo por lá também
- prova: ANTES, toda instalação grava laravel-boost e a lacuna nos quatro lugares; DEPOIS, achar(projeto, catalogo) devolve as pilhas cujo arquivo-sinal existe na raiz do projeto (artisan: Laravel), com o caminho absoluto, e juntar() grava o servidor no .mcp.json (Claude Code) e no opencode.json (OpenCode), a ferramenta no pleno do Claude Code e o nome no enabledMcpjsonServers do settings.local.json, só dos runtimes escolhidos, só com o "sim" do dev (--pilha sim, --recomendado ou o Enter do Resumo) e só nas cópias que o instalador criou nesta rodada: a instância que já existia fica intacta, inclusive pelo atualizar --reconfigurar --pelo-atualizar, e vira passo do dev na pendência da categoria pilha; sem resposta (--sem-perguntas) não liga e a pendência traz instalar --pilha sim, e --pilha nao não liga nem traz passo; a frase do Resumo ("Achei o artisan: vou ligar o servidor do Laravel (laravel-boost). Ele roda php artisan boost:mcp no seu projeto toda vez que você abre o assistente.") sai dos dados da entrada, e a do fim é "Achei o artisan: liguei o servidor do Laravel (laravel-boost)."; um catálogo de teste com outra pilha liga o servidor dela sem mudar código; nenhum arquivo do instalador cita nome de pilha; o remover apaga como do kit o .mcp.json, o opencode.json e o pleno que só diferem do modelo pela entrada do pilhas.json (e o servidor não fica ligado); o projeto antigo com o laravel-boost e a lacuna e sem artisan recebe o aviso "o servidor do Laravel no seu .mcp.json não tem o caminho, e este projeto não tem artisan: tire-o", e o arquivo dele fica igual; nenhuma frase de mais de 25 palavras
- verifica: python3 tests/instalar-pilhas.test.py && python3 tests/instalar-copias.test.py && python3 tests/instalar-acoes.test.py && python3 tests/modelos.test.py && python3 tests/remover.test.py && python3 tests/atualizar.test.py && python3 tests/arquitetura.test.py && sh tests/instalacao.test.sh
- executor: pleno
- decidir: pergunta: o servidor entra como uma ação própria, depois da cópia e antes dos modelos | dentro da cópia da instância
- justificativa_pleno: o catálogo, o juntar, a resposta do dev, a remoção e o aviso do projeto antigo leem o mesmo dado e a mesma regra (só a cópia criada nesta rodada, só com o sim); separar a remoção e a pendência em outra tarefa deixaria duas tarefas a mexer no mesmo contrato, sem molde que se repita

### T-2513 — A ajuda dos outros comandos em português [pendente]
- refs: AC-2513
- depende: T-2502, T-2507
- motivo_depende: usa a classe AnalisadorPt da T-2502 e muda o bin/prumo.test.mjs depois da T-2507, que também o escreve
- escreve: atualizar.py, remover.py, problemas.py, tests/atualizar.test.py, tests/atualizar-caracterizacao.test.py, tests/remover.test.py, tests/problemas.test.py, bin/prumo.test.mjs
- possui: -
- le: ContratoAjuda
- contexto: instalador/ajuda.py (a classe AnalisadorPt); atualizar.py:198-213 (ler_argumentos), remover.py:311-322 (main) e problemas.py:21-31 (main): cada um troca o argparse.ArgumentParser pela AnalisadorPt e deixa as opções e as frases como estão, salvo a regra da D8; bin/prumo.test.mjs:135 e :141 (usage: prumo atualizar e usage: prumo remover, que passam a uso:); tests/atualizar-caracterizacao.test.py:801 (a linha "a ajuda e a flag invalida", que congela usage:) e tests/atualizar.test.py:1360 (o help do atualizar); a decisão D9; só a ajuda e o erro de uso mudam, e nenhuma outra saída do atualizar e do remover
- prova: ANTES, atualizar --help, remover --help e problemas --help saem com usage:, options: e show this help message and exit; DEPOIS, os três saem em português, pelo mesmo desenho do instalar --help, com o uso, as opções e uma frase por opção, e a flag desconhecida dá o erro em português com o conserto e sai 2; o resto da saída do atualizar e do remover é a de antes (a caracterização congelada passa, salvo a linha da ajuda, que muda de usage: para uso:); o texto é igual no 3.8 e no 3.12
- verifica: python3 tests/atualizar.test.py && python3 tests/atualizar-caracterizacao.test.py && python3 tests/remover.test.py && python3 tests/problemas.test.py && node bin/prumo.test.mjs && python3 tests/instalar-ajuda.test.py
- executor: mecanico

### T-2514 — Os modelos e as peças sem a pilha [pendente]
- refs: AC-2514
- depende: T-2512
- escreve: pecas/mcp/mcp.json, pecas/mcp/opencode.json, manutencao/agentes/frontmatter/claude/pleno.yml, pecas/claude/agents/pleno.md, pecas/claude/settings.local.json, maquina.json, COMO-REPLICAR.md, pecas/spec/analyze/SKILL.md
- possui: -
- le: ContratoPilhas
- contexto: a decisão D16; as 13 linhas do Laravel (git grep -n 'laravel-boost\|ARTISAN' -- pecas maquina.json COMO-REPLICAR.md manutencao); maquina.json:628 e :635 (as duas lacunas, só estas duas linhas, porque a guarda tocou a 210); COMO-REPLICAR.md:332-333; pecas/spec/analyze/SKILL.md:336 (cita o laravel-boost como exemplo de leitura do schema: o texto fica genérico, "pelo acesso de leitura que o projeto tiver (cliente SQL, tinker, o servidor MCP da stack)"); manutencao/gerar-agentes.py (a saída pecas/claude/agents/pleno.md é gerada: editar a fonte pleno.yml e rodar o gerador); pecas/mcp/pilhas.json (o servidor do Laravel que a T-2512 guardou); o _comentario do pecas/mcp/mcp.json, que cita o artisan; tests/instalacao.test.sh:101 (só lê: o sed da lacuna vira no-op)
- prova: ANTES, o mcp.json, o opencode.json, o pleno e o settings.local.json trazem laravel-boost, e o maquina.json e o COMO-REPLICAR.md mandam preencher <CAMINHO_ABSOLUTO_ARTISAN>; DEPOIS, nenhum dos oito arquivos cita laravel-boost nem a lacuna (git grep dá 0 neles, fora o pecas/mcp/pilhas.json, que é o dado), o pleno do Claude Code lista só as ferramentas gerais, o COMO-REPLICAR.md diz que o instalador liga o servidor da pilha pelo arquivo-sinal e que o chrome-devtools-mcp e o context7 ficam, e a instalação num projeto Laravel continua com o servidor (T-2512)
- verifica: python3 manutencao/gerar-agentes.py --verificar && python3 tests/agentes.test.py && python3 tests/instalar-pilhas.test.py && sh tests/instalacao.test.sh && sh tests/roteiro.test.sh && python3 tests/manifesto.test.py
- executor: mecanico
```

## Rollback

- Reverter os commits da fase na ordem inversa. O instalador não escreve nada novo nos projetos (mudam as telas, os textos, a ajuda e o servidor da pilha, que só entra com o "sim"), então um projeto instalado com o fim novo não precisa de migração: o `atualizar` e o `instalar` seguintes funcionam como antes.
- A saída do `instalar` volta ao fim de dois códigos, com a caixa em pipe. O `COMO-REPLICAR.md` continua certo nos dois casos, porque lê o `--simular`.
- Esta fase não deixa código morto: o `fechamento_tela`, o `imprimir_resumo` e o resto que o `fim.py` substitui saem na T-2506.
- As pilhas: reverter a T-2514 devolve o servidor do Laravel aos modelos, e a T-2512 sozinha não faz mal (só escreve na cópia que cria, e só com o "sim"). O projeto já instalado não é trocado: o `.mcp.json` dele é dele, e o `atualizar` nunca o troca. O que ele ganha é o aviso, como passo do dev, quando guarda o `laravel-boost` com a lacuna e não tem `artisan` (D16); tirar a entrada é com o dev.

## Fecho

No fim da fase:

1. `sh testar.sh` verde como portão. A saída mostra o número de harnesses, com os testes novos (a auditoria, os passos, a ajuda, o fim, as pilhas, o portão da experiência e a conferência das telas na documentação).
2. O CI verde nas três células (Ubuntu 22.04 com Python 3.8, Ubuntu 24.04 e macOS 15 com Python 3.12, `.github/workflows/testar.yml:19-27`), nas duas rodadas, conferidas pelo `gh` antes de qualquer tag.
3. A porta npm, nos dois runtimes, com o `HOME` de prova:
   - conferir `opencode --version` na 1.x (a 2.x não carrega o plugin: com ela na máquina de prova, o OpenCode vai ao NÃO CONFERIDO);
   - rodar o `npm pack --ignore-scripts=false`, que pede o `prumo.termos` no git global por causa do `prepack`, no 86a1eac (o ANTES) e no HEAD (o DEPOIS);
   - rodar `python3 tests/instalar-auditoria/medir.py --prumo "npx --yes --package=<pacote> prumo"` nos dois pacotes, com `--runtimes claude`, `--runtimes opencode` e `--runtimes ambos`, e colar na Execução as telas do Recomendado, os termos sem explicação (meta 0), o "Falta você" com o passo certo em cada cenário, o mesmo fim nos três pares e a ajuda em português.
4. `python3 pecas/claude/medir-consumo.py` no fim, com a saída colada na seção Execução.
5. A linha da 1.7.0: o `git diff --name-only 86a1eac HEAD` das tarefas deste plano sem nenhum dos 47 arquivos da guarda (só o `docs/DOCUMENTACAO.md` nas seções permitidas, o bloco do instalador do `docs/site/index.html` e as duas linhas de lacuna do `maquina.json`), e o cherry-pick só dos commits de código, sem a pasta `docs/plans/` (`git format-patch --stdout -1 <commit> -- . ':!docs/plans' | git am`), em ordem, no worktree do ramo `lancamento/1.7.0`, sem conflito. O plano, o índice, as marcas `[concluida]` e o rascunho do CHANGELOG ficam no desenv; o rascunho vai ao dono. O commit de versão é do dono.
6. Nada diverge: `python3 manutencao/gerar-demonstracoes.py --conferir` e `python3 tests/doc-telas.test.py` verdes, e a imagem `docs/site/img/instalador.png` da versão (`sh manutencao/verificar-versao.sh v<versão>`, que o `testar.sh:136` roda e que a barra se for de outra).
7. A tela, lida por um olho de fora: o dono lê as telas coladas na Execução (o Recomendado, o fim com os passos do ambiente à parte, o `ambiente enviar` sem servidor e os cinco `--help`) e diz se a frase é simples.

### NÃO CONFERIDO

| Item | Destino | Prova que fecha |
|---|---|---|
| O driver pty e o texto da ajuda no Python 3.8 e no macOS | AC-2507 | o CI com as três células verdes (Fecho, item 2) |
| O OpenCode pela porta npm (a máquina de prova pode ter a 2.x) | AC-2510 | `opencode --version` na 1.x e a medição do Fecho, item 3, com `--runtimes opencode` |
| O cherry-pick dos commits de código do plano no ramo da 1.7.0 | AC-2511 | o worktree do `lancamento/1.7.0` sem conflito (Fecho, item 5) |
| Se a frase é mesmo simples: a máquina confere a lista de termos e as 25 palavras, não o entendimento | AC-2506 | o dono lê as telas coladas na Execução (Fecho, item 7) |
| O ponto exato onde o GitHub e o GitLab mostram o endereço, e os nomes dos botões de hoje (as páginas de ajuda dos dois dão os cliques, mas não dizem onde está o endereço) | AC-2502, AC-2508 | o dono cria um repositório de teste em cada um e segue o texto da tela, antes da tag |

## Comunicados

Nenhum.

## Execução

Plano proposto; nenhuma tarefa começou.

## Conferência

### Rodada 1 (20/12/2026, sobre o plano de 11 tarefas)

Painel do `verificar-plano.sh`: 1 juiz, coerência e execução.
coerência e execução · juiz-forte (Opus) · 0 BLOQUEIA, 6 CORRIGE, 1 NOTA · não fecha
Conferido pelo juiz sem achado: as premissas que o plano corrige (o fim em pipe sai pelo `imprimir_resumo` e o do terminal pelo `fechamento_tela`; "módulo" é tarefa do agente); a D4 (o instalador não pede a URL do servidor) e a D7 (o `--sem-perguntas` não assume a trava) se sustentam pela documentação; nenhum `escreve` de código cai nos arquivos que a guarda tocou depois do 86a1eac.
Aceito: (CORRIGE) o passo "onde fica o ambiente" no contrato; (CORRIGE) o fim vê o estado do remoto, e entram os cenários spec, à parte com servidor, a segunda máquina e o segundo dev; (CORRIGE) o site mostra a tela da instalação e nada a conferia, e entram os blocos de tela conferidos contra a saída real; (CORRIGE) as linhas reais do diff da guarda na documentação; (CORRIGE) só os commits de código vão ao ramo da 1.7.0; (CORRIGE) o rodapé fica, numa linha, nos dois modos; (NOTA) o degrau da T-2508 e da T-2510.
Depois da rodada, o dono somou cinco requisitos (20/12/2026): nada de uma stack numa instalação genérica; frase simples em toda tela; a ajuda em português do Brasil; criar o repositório no servidor passo a passo; e nada divergente entre a tela, o README, a documentação e o site.

### Rodada 2 (20/12/2026, sobre o plano de 15 tarefas)

Painel do `verificar-plano.sh`: 2 juízes.
coerência e execução · juiz-forte (Opus) · 0 BLOQUEIA, 4 CORRIGE, 1 NOTA · não fecha
trava e segurança · juiz-forte (Opus) · 0 BLOQUEIA, 2 CORRIGE, 4 NOTA · não fecha
Conferido pelos juízes sem achado: os achados da rodada 1 fechados no texto; cada requisito do dono com AC e verificação que roda; a D16 genérica, sem nome de stack no código e sem duplicar o que o kit já tem; nenhuma permissão nova, e o `deny`, os hooks e o `allow` sem mudança; o cherry-pick da linha da 1.7.0 limpo, inclusive no `maquina.json`; as etapas sem `escreve` em comum.
Aceito (trava e segurança): (CORRIGE) o servidor de uma stack roda código do projeto a cada sessão, então o Resumo diz isso antes do Enter, e sem resposta ele não liga (`--pilha`); (CORRIGE) o `juntar` só grava na cópia criada na rodada, nunca em instância que já existia; (NOTA) o `remover` reconhece a entrada da stack; (NOTA) o projeto antigo com o servidor do Laravel quebrado recebe o aviso; (NOTA) a ASM-2505 fecha; (NOTA) a skill `analyze` deixa de citar o Laravel.
Aceito (coerência e execução): (CORRIGE) o `frase` e o `texto_frase` vão ao `fim.py`, e o `--simular` os chama de lá; (CORRIGE) uma lista fechada de trocas para comparar a tela com a saída real, com mutação; (CORRIGE) os caminhos reais do verificador de versão e do teste do site; (CORRIGE) as linhas do site que a guarda tocou; (NOTA) o teste de instalação não prova "sem pilha".
Conferido pela sessão depois das correções: cada item, no texto, e o `verificar-plano.sh` sai 0. As perguntas de direção (a D4 e a D16) foram respondidas nas duas rodadas.
Ao dono: a aprovação. O juiz.md pede rodada de fechamento só com `BLOQUEIA`.
