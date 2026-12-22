# O instalador sem dúvida: um fim só, o Recomendado num Enter e tudo em português

> 20/12/2026 · kit `prumo` · arquivo vivo · status: concluído em 22/12/2026 (o CI das três células verde no 4cfdcaa) · devs: 1 ·
> Nasce do pedido do dono em 20/12/2026: "o instalador é um facilitador, um layout onde ninguém precisa ter dúvida nenhuma; todos os passos o dev deve conseguir entender através do instalador sem precisar ir na documentação. Estude instaladores de NPX e faça com a melhor UX e UI." Entra na 1.7.0, que é a versão do ambiente de IA, por decisão do dono: o ambiente sai como 1.7.0 e a guarda como 1.8.0, para isolar o risco. O estudo de 15 padrões e 5 antipadrões (create-vite, create-next-app, create-astro, clack, shadcn e o clig.dev) e a auditoria das telas de hoje estão em `docs/plans/201226-instalador-sem-duvida/provas/` (a sessão os copia ao commitar o plano); as referências `A1` a `C` das decisões são dessa auditoria, no formato `<cenário>:<linha>` da saída limpa. O código auditado é o do 86a1eac e o do HEAD 0231ad3 (`git diff --stat 86a1eac HEAD -- instalador bin instalar.py atualizar.py remover.py ambiente.py problemas.py` sai vazio).
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado; a contagem de harnesses vai na seção Execução.

pode sair: sim — as 24 tarefas estão concluídas e as provas estão em `### Conferido`. Só sai junto com o 221226, que muda o fim da instalação e leva a leitura das telas pelo dono. Quando fechar, sai na 1.7.0 pelo cherry-pick dos commits dele no ramo `lancamento/1.7.0`, e o commit de versão é o último e é do dono.

## Contexto

O instalador pede o Enter e entrega, no fim, um resumo que nem sempre diz o que o dev precisa fazer. A auditoria de 20/12/2026 rodou oito sessões e três saídas auxiliares pela porta npm do pacote do 86a1eac, com um driver pty. O que ela achou, e o que a conferência desta sessão corrigiu:

- **O Recomendado não é "pronto num Enter".** A tela diz "Recomendado   pronto num Enter" (A1:35), e o fluxo tem 6 perguntas: os assistentes, "Como você quer instalar?", três telas de modelo do OpenCode e "Instalar agora?" (A1:13, :33, :65, :103, :139, :199). O Personalizar tem 10 (A2 a A4). O OpenCode não tem modelo recomendado, e as três telas respondem "decidir depois" por Enter (`instalador/perguntas.py:489`, a sequência que mantém os passos do OpenCode no Recomendado).
- **O fim não diz tudo o que é do dev.** No terminal, o fim já é um só para a tela e para as flags (`fechamento_tela`, `instalador/tela/instalacao.py:494`): a conferência desta sessão repetiu o `--recomendado` e dois `--sem-perguntas` por pty e o fim saiu com o mesmo desenho. A auditoria viu as "26 a 38 pendências" porque rodou as flags em pipe (B1:65 com 36, B2 com 26 e B3 com 38): em pipe o código é outro (`imprimir_resumo`, `instalacao.py:285`), uma caixa com a lista inteira do agente misturada com a do dev. São dois lugares que imprimem o fim. Em nenhum deles o "Falta você" traz o que de fato é do dev: só o commit do `.gitignore` e uma linha vaga, "decidir o que ficou para depois" (A1:303; `instalacao.py:518-524`). O `npm install` do plugin do OpenCode e os modelos do OpenCode caem no balde "cuida do resto do roteiro" (A1:299, "4 tarefas"), que é do agente. O ambiente à parte (A3, A4) não diz como ligar o servidor.
- **A trava não tem o mesmo padrão nos dois modos.** O interativo marca "sim" (A4:289) e as flags `--recomendado` também (`respostas.py:54`, `:404`); o `--sem-perguntas` deixa a trava pendente (B2:128). Isso é a regra da documentação (`docs/DOCUMENTACAO.md`, 16B.4: "as perguntas de consentimento não têm padrão: Enter deixa pendente; no terminal, o recomendado e a tela do git trazem os valores recomendados marcados e à vista"), mas nada na tela a explica.
- **Termos internos sem explicação.** A varredura provisória das 11 saídas por pty conta 36 linhas com um termo da lista fora de parênteses e de comando copiável: `kit.json` 11 (A1:263, A4:293), `hooksPath` 5 (A1:281, B1:62), `GRUPO` 6 e `etapa` 2 e `harness` 3 no `instalar --help` (C/help-instalar-limpa:2, :3, :8, :18, :23), `opcional` 4, `sobreposto` 2 (C/ambiente-enviar-limpa:1, C/help-geral-limpa:10), o placeholder `=ID` 2 (B1:132). A T-2500 refaz a conta com a ferramenta do plano e grava o ANTES definitivo. E não é só o termo: a opção do ambiente à parte diz "sem remoto; enviar é saída de dado" (`instalador/item_destinos.py:34`), uma frase que quem chega não entende; a regra do dono é que a frase inteira seja simples (D8).
- **A ajuda do `instalar` está meio em inglês.** 3 das 72 linhas (C/help-instalar-limpa:1, :15, :16: `usage:`, `options:` e `show this help message and exit`), e o erro de flag fora da lista sai em inglês, sem o conserto (`prumo instalar: error: argument --trava: invalid choice: 'talvez'`, conferido em 20/12/2026). As frases do argparse também mudam entre o Python 3.8 (`optional arguments`) e o 3.12 (`options`), e o CI roda os dois.
- **O `ambiente` fala a língua do kit.** `ambiente estado` sai com 9 linhas e um ALERTA que não explica o que são os termos (C/ambiente-estado-limpa:8); `ambiente enviar` sem servidor diz "o sobreposto não tem remoto" (C/ambiente-enviar-limpa:1). São 14 mensagens com "sobreposto" em `local.py`, `troca.py`, `clonar.py` e `sobreposto.py` (conferidas por `grep -n sobreposto`).
- **O que já está certo, e o plano só trava por teste.** Cancelar sai limpo: Esc e Ctrl-C nas telas dos assistentes, de "Como você quer instalar?", do modelo do OpenCode e de "Instalar agora?" saem 130 com "instalação cancelada: nada foi escrito" e "Para recomeçar: <comando>" (6 casos por pty, 20/12/2026; `instalar.py:328`, e `tests/instalar.test.py:884`, `:905`, `:940`, `:971` e `:1034` já os cobrem). Seis dos oito erros de uso conferidos já trazem o conserto (a flag que não vale, a pasta que não existe, o ambiente à parte fora do git, o modelo com erro de digitação, as flags que não se juntam e o comando desconhecido); os dois do argparse (`--etapa foo` e `--trava talvez`) saem em inglês e sem ele.
- **O kit grava o Laravel em toda instalação.** O `.mcp.json` e o `opencode.json` levam o servidor `laravel-boost` e a lacuna `<CAMINHO_ABSOLUTO_ARTISAN>`, o `pleno` instalado lista `mcp__laravel-boost` e o `settings.local.json` o habilita, seja qual for o projeto: 13 linhas em `pecas/`, `maquina.json`, `COMO-REPLICAR.md` e `manutencao/` (`git grep -n 'laravel-boost\|ARTISAN' -- pecas maquina.json COMO-REPLICAR.md manutencao | wc -l`); o código do instalador não cita stack nenhuma (`git grep -ni 'laravel\|artisan' -- instalador instalar.py` dá 0). A D16 diz o que se faz com isso.
- **A ajuda dos outros comandos também está em inglês.** `atualizar --help`, `remover --help` e `problemas --help` saem com `usage:`, `options:` e `show this help message and exit` (`python3 <comando>.py --help`, 20/12/2026), e o `ambiente --help` é uma linha só (`ambiente.py:24`). São quatro parsers do argparse, e o do `instalar` é um deles (`git grep -n ArgumentParser -- instalar.py atualizar.py remover.py problemas.py`).
- **O que a tela mostra também envelhece.** O site mostra o `instalar --simular --recomendado` num bloco escrito à mão (`docs/site/index.html:453-486`), que o `gerar-demonstracoes.py` não cobre: os cenários dele são trava, commit, entrega, plano e consumo (`:172`). A documentação cita o fim que vai mudar (`docs/DOCUMENTACAO.md:1860`: "decidir o que ficou para depois"). Nada confere esses textos com a saída real; a D17 muda isso.

## Fora de escopo

- **O `atualizar` e o `remover`, salvo o `--help` deles (T-2513).** Os ajustes de linguagem das outras mensagens pedem outro plano. O rótulo `roteiro:` e o texto do catálogo de problemas são compartilhados com os dois (`instalador/problemas.py:568`, `atualizar.py:235`, `remover.py:135`) e o `tests/atualizar-caracterizacao/` congela a saída do `atualizar`. O relatório do remover sobre o "sobreposto" (`instalador/remocao.py`) fica como está.
- **A lista do agente, no formato.** O `--simular` e as pendências em texto de agente (`instalador/pendencias.py`, com o `--modelo ...=ID`) seguem como são: é o que o agente lê (`COMO-REPLICAR.md:20-23`). Só o fim do `instalar` deixa de listá-las. O texto do COMO-REPLICAR do segundo passo entra (T-2512).
- **Oferecer a URL do servidor dentro do instalador, e uma flag `--remoto`.** Decisão D4: o `ambiente remoto` é o único lugar do consentimento.
- **O `--sem-perguntas` assumir padrões.** Decisão D7: quem quer os padrões usa `--recomendado`.
- **Escolher o modelo do OpenCode pelo dev.** Não há modelo recomendado; o passo do fim pergunta.
- **O que o instalador escreve nos projetos:** peças, instâncias, ordem das ações e seus nomes de arquivo. Só mudam as telas, os textos, a ajuda e os passos, e os quatro modelos que perdem o servidor de uma stack (D16).
- **A guarda (1.8.0).** Nenhum arquivo dela (lista em D12), nem a trava de comando destrutivo que só conhece o `artisan` (`pecas/claude/hooks/safety-net.fixtures.txt:87-97`), que é parte dela.
- **A lista de guarda do ambiente:** é da guarda (F2), pela decisão do dono de 20/12/2026 (D20). Este plano não toca a trava.
- **O texto do README.** Ele só traz a imagem do instalador (`README.md:119`), e o texto alternativo dela, "o projeto conferido, o resumo das escolhas, o que seria gravado e a frase para colar no agente", segue verdadeiro. O que o README, a documentação e o site mostram da tela entra no escopo pela D17 (T-2511).
- **A versão, a tag, a publicação e o `CHANGELOG.md` real:** do dono. A T-2510 só escreve o rascunho.
- **Cores, ícones, o spinner, a barra de progresso e o nome das fases de cópia no pipe** (a lista de arquivos copiados que o agente lê).

## Decisões

- **Do dono, em 20/12/2026:** o instalador é um facilitador; todos os passos se entendem pela tela, sem a documentação; estudar instaladores de NPX e fazer a melhor UX e UI. Entra na 1.7.0; o ambiente sai como 1.7.0 e a guarda como 1.8.0.
- **Do dono, em 20/12/2026 (a stack):** "isso, não está mais vinculado em nada a nenhuma stack. o prumo é totalmente genérico a stack. Particularidades de stacks, como mcps etc o segundo passo da instalação feita pelo agente ele deve propor." Ela substitui o desenho anterior da D16, que punha o servidor de uma stack no instalador.
- **Do dono, em 20/12/2026 (a guarda):** "Não vejo problema sem guarda até o segundo passo, pq antes do prumo não havia guarda pra quem instala e o prumo se dá por instalado após o segundo passo. O segundo passo só precisa ter instruções certeiras de como ele deve criar a lista de guarda daquele ambiente que se está." Ela substitui a decisão da sessão de manter na trava do kit os comandos que apagam banco de uma stack (D20).

Tomadas pela sessão em 20/12/2026 (delegadas, de baixo risco), com o estudo como fonte e a auditoria como prova:

- **D1. O fim é um só, e sai de um lugar só.** Um módulo, `instalador/tela/fim.py`, imprime o fim da instalação no terminal e em pipe, e os dois caminhos do `instalar.py` o chamam (`_executar_tela`, `:740`, e `_executar`, `:772`). Três blocos, nesta ordem: **uma linha do que foi feito**; **"Falta você"**, com só os passos do dev; **a frase para colar no agente**. O que muda de um modo para o outro é só a cor, o fio e o tempo. O fim fecha com o rodapé de hoje, numa linha cinza só e igual nos dois modos, no fim do bloco: a página do pacote, "MIT" e o titular lido do `LICENSE` (`ui.autor`, `instalador/ui.py:329`), como a caixa de hoje o põe (`instalacao.py:311`); o nome vem do `LICENSE` de propósito, e trocá-lo é fora de escopo. O `fechamento_tela`, o `imprimir_resumo` e o `agrupar_pendencias` que sobram saem (sem código morto), e com a caixa do pipe só o desenho dela sai: o rodapé fica. O `frase` e o `texto_frase` não saem: vão para o `fim.py`, e o `--simular` (`instalar.py:648`, e com ele o bloco do site) as chama de lá. Fonte: padrão 11 do estudo (VITE:779-786, NEXT create-app.ts:306-309, ASTRO messages.ts:105-136: o fim é uma lista curta de comandos copiáveis, em ordem) e antipadrão 1 (CLIG: "dumps pages and pages"; o que importa fica no fim). Prova: A1:285-313 (um "Falta você" com 1 item), A3:446 e A4:405 (nenhum), B1:63-166 (36 pendências).
- **D2. De quem é cada coisa.** O dev faz o que depende dele: o commit do `.gitignore`, onde fica o ambiente quando ficou sem resposta (o "Sem resposta sobre versionar" e sobre o ignore, `instalador/git.py:211` e `:224`, e o arquivo versionado sem resposta, `:205`), a trava de commit, os modelos que ficaram sem resposta (o OpenCode não tem modelo recomendado), o `npm install` do plugin do OpenCode (rede, e quem a usa é o dev) e o ambiente à parte (D4). O agente faz o que lê o projeto: documentos, arquivos a preencher, os módulos que dependem do código, a memória e os preços, o resto. Os módulos são do agente porque a documentação (16B.4, "não viram pergunta os opcionais que o agente decide") e o `fechamento_tela` já os põem lá; a auditoria os contou como do dev (RELATORIO, "Separação"), e o plano segue o código. A tabela mora em `instalador/passos.py`, que decide pela categoria da pendência (`git`, `trava`, `modelo`, `opencode` são do dev). As tarefas do agente chegam a ele pelo `caminho` e pelo `--simular`: o fim só as conta por tipo e diz onde está a lista inteira. Fonte: padrão 14 e a nota "Dev x agente" do estudo (nenhum instalador mistura a tarefa do agente na lista do dev).
- **D3. O "Falta você".** Cada passo é um número, uma frase em linguagem simples (o que fazer e por quê, em uma linha) e o comando copiável em linha própria, com a versão do pacote (`NPX`, `instalador/problemas.py:26`). Passo com mais de um comando leva letras. Placeholder (`<URL>`) traz o exemplo na mesma tela. Sem passo do dev, o bloco diz "Não falta nada para você: o resto é do agente." Fonte: padrões 10 e 11 do estudo (SHAD:368-380: a ferramenta para, diz o comando exato e a ordem).
- **D4. O ambiente à parte: o "Falta você" ensina a criar o repositório e a ligar o servidor, e o instalador não pede a URL.** O item é "Levar o ambiente a um servidor (opcional: sem isto ele fica só neste computador, com histórico)", com quatro letras: (a) **criar o repositório, passo a passo** (o texto abaixo); (b) `npx @bsdesenv/prumo@V ambiente remoto <URL>`, que mostra o que vai sair e pede o "sim"; (c) `npx @bsdesenv/prumo@V ambiente enviar`; (d) noutro computador, na raiz do mesmo projeto, `npx @bsdesenv/prumo@V ambiente clonar <URL>`. A letra a diz, para qualquer servidor git: crie um repositório novo, **privado** e **vazio** (sem README, sem .gitignore e sem licença) e copie o endereço dele, que termina em `.git`, como `https://servidor/equipe/ambiente.git`. E traz o caminho de dois servidores: **GitHub**, botão "+" no alto da página, "New repository", um nome, "Private", o README desmarcado, "Create repository", e copiar o endereço HTTPS da página que abre; **GitLab**, botão "+" no alto, "New project/repository", "Create blank project", um nome, "Private", "Initialize repository with a README" desmarcado, "Create project", botão "Code", e copiar o "Clone with HTTPS". Os nomes dos botões são os dos próprios sites, em inglês, e podem mudar; o texto diz isso numa linha (conferidos nas páginas de ajuda dos dois em 20/12/2026; o ponto exato do endereço é o NÃO CONFERIDO). O mesmo texto sai do `ambiente enviar` quando o ambiente ainda não tem servidor, de uma função só (`como_criar_o_repositorio`, em `instalador/passos_ambiente.py`), e o `ambiente estado` manda para ele. Uma frase diz, em linguagem simples, que enviar leva o ambiente para fora deste computador e que o passo b pede o "sim" do dev. Aparece com qualquer grupo em `aparte`, na tela e nas flags. Com o servidor já ligado (o host confirmado em `prumo/remoto-confirmado`, que quem roda o `instalar` de novo, ou depois do `ambiente clonar`, já tem), o item não manda criar o repositório nem escolher o servidor: traz só as letras c e d, com o endereço do servidor dito. Quem lê o host é o chamador (o `instalar.py`), e o `passos_do_ambiente` o recebe como parâmetro. **O instalador não oferece colar a URL, e não ganha `--remoto`.** Motivos: (1) o repositório vazio tem de existir antes, e quem acabou de instalar não o criou: a pergunta o prenderia no meio da instalação ou seria pulada; (2) o consentimento da saída de dado já mora num lugar só, o `ambiente remoto` (151226, "O remoto é escolha do dev"), e chamá-lo de dentro do `instalar` abriria um segundo caminho para ele, num `instalar.py` de 799 linhas que só pode encolher (`tests/arquitetura.test.py:33-48`); (3) o estudo não tem molde para pedir URL de servidor (nenhum dos quatro instaladores o faz; a nota "Próximo passo manual" só sustenta parar e dizer o comando exato, SHAD:368-380); (4) uma flag com a URL, que pode levar credencial, a deixaria nos argumentos do processo (CLIG: "Do not read secrets directly from flags"). **Pergunta aberta ao juiz de direção:** se o interativo devesse oferecer a URL, o custo é uma pergunta depois da instalação que chama a mesma função do `remoto`, com o mesmo aviso e a mesma confirmação (saída de dado, sem caminho novo), e sem a flag.
- **D5. O Recomendado é pronto num Enter, e diz a verdade.** O Recomendado responde pelos padrões e não pergunta o modelo do OpenCode: são 3 telas (os assistentes, "Como você quer instalar?" e "Instalar agora?"). Os três papéis do OpenCode ficam sem resposta, e o fim traz o passo "Escolher os modelos que ficaram sem resposta" com `npx @bsdesenv/prumo@V instalar`, que pergunta só o que está em aberto. O texto da opção deixa de dizer "pronto num Enter" e diz "usa os padrões, sem mais perguntas". O Personalizar não muda. Fonte: padrões 4 e 5 (NEXT index.ts:360-396: a pergunta-mãe, e quem aceita pula as outras). Prova: A1:13 a :199.
- **D6. Mostrar o que foi assumido e como trocar.** O "Resumo" do Recomendado ganha uma linha final: na tela, "Quer trocar algo? Volte com ← e escolha Personalizar."; nas flags, "Quer trocar algo? Rode de novo com a flag da linha: --opcional, --modelo, --ambiente ou --trava (instalar --help explica cada uma)." A linha do OpenCode diz em português que o modelo fica para o passo do fim, no lugar de "sessão: decidir depois · pleno: decidir depois · leve: decidir depois" (A1:183). Fonte: padrão 15 (NEXT index.ts:725-784, "Using defaults for unprovided options").
- **D7. O padrão da trava é um só, e vale quando o dev o aceita.** O "sim" vale nos três caminhos em que o dev responde: Enter na tela, `--recomendado` e `--trava sim`. O `--sem-perguntas` não assume nada: o que ficou sem resposta, a trava inclusive, vira passo do dev com o comando que o responde (`npx @bsdesenv/prumo@V instalar --trava sim`), e o fim diz, numa linha, que `--recomendado` responde tudo com o padrão. A regra é a que a documentação já dá (consentimento só vale quando o dev o dá; a tela do Recomendado o mostra marcado) e a que o estudo apoia: o antipadrão 4 (agir sem avisar sobre estado do dev, CLIG, Help) pesa mais que o `--yes` do Next, que também só aceita os padrões depois de mostrá-los (padrão 15). O `--sem-perguntas` é o modo do agente e do CI, e o roteiro de COMO-REPLICAR conta com ele sem padrões (`:195`, `:422`). A linha do fim vem do estado ("há passo por falta de resposta"), não do modo, e por isso o mesmo conjunto de respostas dá o mesmo fim nos dois modos.
- **D8. Linguagem de quem chega: a frase inteira é simples, não só o termo.** Vale para as perguntas, as opções, o fim, o `--help` de todos os comandos, o `ambiente` e as mensagens de erro. Cinco regras: (1) frase curta, de até 25 palavras, com a palavra do dia a dia; (2) cada passo diz o que fazer e por quê, sem supor que o dev conhece o kit; (3) o nome simples vem primeiro, e o nome interno só entra depois, **entre parênteses**, quando o dev vai procurá-lo (um arquivo, um comando); (4) nada de expressão de oficina sem explicar; (5) o comando copiável não depende de termo solto no texto em volta. A máquina confere a lista e o tamanho da frase; se a frase é mesmo simples, quem lê as telas julga (NÃO CONFERIDO). A lista mora em `tests/instalar-auditoria/termos.txt` e começa com a da auditoria: sobreposto, kit.json, etapa, opcional, harness, hooksPath, `_fontes`, `_IAdoc`, ponte, mescla, docblock, precos.json, os ids do roteiro (`modelo-pendente`, `opcional-pendente`, `precos-ausente`, `opencode-npm`, `hooks-path`), os placeholders `ID`, `GRUPO` e `HARNESS`, e as expressões "saída de dado", "consentimento", "varredura", "instância" e "roteiro". Trocas: sobreposto vira "o repositório do ambiente"; etapa, "parte da instalação"; opcional, "extra"; harness, "assistente (Claude Code ou OpenCode)"; hooksPath, "as travas de commit deste clone"; `kit.json`, "o registro das suas escolhas"; "cuida do resto do roteiro", "cuida do restante"; "sem remoto; enviar é saída de dado" (`item_destinos.py:34`), "fica só neste computador, sem servidor"; "Mandar a outro servidor é saída de dado: decisão da equipe" (`item_destinos.py:30`), "Enviar para um servidor leva o ambiente para fora deste computador, e a equipe decide isso". Os nomes de pasta (`spec/_fontes`) só aparecem onde o dev vai abri-la, com o que ela guarda. Fonte: a regra "linguagem de quem chega" da memória do dono, a regra do dono de 20/12/2026 ("sem texto difícil nem jargão, tudo em linguagem direta e simples") e o padrão 3 (rótulo curto, padrão e dica em cada pergunta).
- **D9. A ajuda do `instalar` em português, com os exemplos primeiro.** `instalar --help` começa por "Uso", depois os exemplos, depois as opções agrupadas por assunto (o que instalar, o que fica no git, modelos, como rodar), cada uma com uma frase. O texto é montado pelo kit (`instalador/ajuda.py`), não pelo formatador do argparse, para não depender do Python (`optional arguments` no 3.8 e `options` no 3.12). O erro de flag fora da lista sai em português, diz os valores aceitos, dá um exemplo e sai 2. `--etapa` passa a dizer "roda só uma parte da instalação". A mesma montagem serve os outros comandos: `atualizar`, `remover` e `problemas` ganham `--help` em português pelo mesmo parser (T-2513), e o `prumo --help` e o `ambiente --help` dizem o que cada comando e subcomando faz (T-2507); nenhum `--help` imprime `usage:`, `options:` nem `show this help message and exit`. Fonte: padrão 1 (CLIG, Help: "Lead with examples"; VITE:48-62) e padrão 9 (CLIG, Errors; NEXT index.ts:196-201).
- **D10. O `ambiente` diz o próximo passo.** O `estado` termina com uma linha "Próximo passo:" (sem servidor, "crie o repositório, que o `ambiente enviar` explica como, e rode `ambiente remoto <URL>`"; com mudança não salva, `ambiente salvar`; com commit não enviado, `ambiente enviar`; em dia, "nada a fazer"), e cada linha diz o que significa. O ALERTA dos termos vira: "ALERTA: antes de enviar, o prumo procura segredos e os nomes desta lista: clientes, sistemas ou pessoas que não podem sair do projeto." (23 palavras, dentro das 25 do AC-2506) e, logo depois, "A lista está vazia: ponha um termo por linha em <arquivo>." O `enviar` sem servidor traz o passo a passo de criar o repositório (a mesma função da D4) e depois `ambiente remoto <URL>`, `ambiente enviar` e, noutro computador, `ambiente clonar <URL>`, no lugar de "o sobreposto não tem remoto". Os códigos de saída não mudam (0 a 4). Fonte: padrões 6 e 9, e o antipadrão 5.
- **D11. Cancelar e errar.** O comportamento de hoje está certo e vira teste nos 6 pontos conferidos; o erro de uso passa a trazer o conserto em português (D9); nenhuma saída despeja a pilha. Fonte: padrões 8 e 9.
- **D12. A linha da 1.7.0.** As tarefas commitam no desenv. No lançamento, os commits de código deste plano vão por cherry-pick ao ramo `lancamento/1.7.0`, que sai do 86a1eac, e o CHANGELOG da 1.7.0 se escreve nesse ramo (no 86a1eac ele não tem entrada nenhuma: `git log --oneline v1.6.2..86a1eac -- CHANGELOG.md` dá 0 commits, e são 67 commits desde a v1.6.2). Por isso nenhuma tarefa toca arquivo que a guarda tocou depois do 86a1eac: são 47 arquivos fora de `docs/plans/` (`git diff --name-only 86a1eac HEAD | grep -v '^docs/plans/'`): `CHANGELOG.md`, `README.md`, `docs/site/index.html`, `maquina.json`, `testar.sh`, `pecas/claude/hooks/guarda/` inteira, `pecas/claude/hooks/safety-net.sh`, `.fixtures.txt` e `.test.sh`, `pecas/opencode/plugins/safety-net.js` e `.test.mjs`, `tests/arquitetura.test.py`, `tests/atualizacao-pacote.test.sh`, `tests/doc-comandos.test.py`, `tests/empacotamento.test.sh`, `tests/instalacao.test.sh`, `tests/manifesto.test.py`, `tests/testar-saida.test.sh` e os `tests/guarda*`. As exceções: o `docs/DOCUMENTACAO.md`, só nas seções do instalador (16B.2 a 16B.4), do `ambiente` (o título "O repositório à parte") do que ele diz da stack (linhas 49-53 e 2250-2251) e das três coisas que a T-2515 trouxe e o texto não diz (a chave `lacunas_aposentadas`, no manifesto, em :1608-1650; a categoria `servidor` das pendências, em :2106-2110; e o rótulo `servidor` do relatório do `atualizar`, na mesma passagem), fora dos trechos que a guarda mexeu (`git diff -U0 86a1eac HEAD -- docs/DOCUMENTACAO.md | grep '^@@'` dá quatro: o parágrafo "Ligar o servidor", nas linhas 435-436, e as linhas 964, 987 e 997-1053); o `docs/site/index.html`, só o bloco do instalador e a legenda dele (linhas 453-486, que a guarda não mexeu) e as duas frases sobre a stack (linhas 449 e 536); o `README.md`, só nas linhas 78 e 229-234 (a guarda mexeu em 212-214 e 217-218: `git diff -U0 86a1eac HEAD -- README.md | grep '^@@'` dá dois); o `maquina.json`, só nas duas linhas de lacuna do `.mcp.json` e do `opencode.json` (628 e 635), na chave nova das lacunas aposentadas (T-2515), no fim do arquivo, e na descrição do opcional `verificar-comentarios` (a linha 689, T-2523), longe do único trecho da guarda (`git diff -U0 86a1eac HEAD -- maquina.json | grep '^@@'` dá um só, `+210,7`); e o `tests/instalacao.test.sh`, só em volta da linha 101, onde o `sed` da lacuna passa a conferir que nenhum servidor de stack se instala, e na linha 54, o laço que copia o `pecas/mcp` ao clone da prova, que a T-2514 teve de tocar para o clone não depender de um arquivo de stack (a guarda mexeu em 120-125 e 129-162, longe das duas: `git diff -U0 86a1eac HEAD -- tests/instalacao.test.sh | grep '^@@'` dá dois; a prova da linha 54 é a da rodada 4: o `git am` dos oito commits de código aplica no 86a1eac sem `-C1`, e lá o `tests/instalacao.test.sh` dá 93 ok e o `tests/modelos.test.py` dá 0 falhas). As três linhas do site ficam a mais de três linhas dos trechos da guarda (435 e 533), menos a 536, que fica a três da 533: conferido em 20/12/2026, o patch dela com o contexto de 3 linhas não aplica no 86a1eac (`git apply --check` dá `patch failed: index.html:533`), e com `-C1` aplica (`Context reduced to (2/2)`). Por isso o commit que toca a 536 sobe com `git am -C1`. Só os commits de código sobem: o cherry-pick de commit que toca `docs/plans/` falha no 86a1eac (`git apply --check` dá "patch failed: docs/plans/README.md:71"), e o plano, o índice, as marcas `[concluida]` e o rascunho do CHANGELOG ficam no desenv. Cada commit sobe sem a pasta `docs/plans/` (`git format-patch --stdout -1 <commit> -- . ':!docs/plans' | git am`). O commit de versão é o último e é do dono. A tarefa de documentação só começa com o `docs/DOCUMENTACAO.md` sem diff pendente de outra sessão, para o commit não misturar os trechos.
- **D13. Os dois runtimes sempre.** O instalador serve o Claude Code e o OpenCode, e cada AC vale nos dois: os cenários rodam com `--runtimes claude`, `--runtimes opencode` e os dois, com binários falsos (`PRUMO_CLAUDE` e `PRUMO_OPENCODE`, `instalador/acoes.py:71-76`; o `opencode models` falso, `instalador/modelos.py:62-64`). Só o fim do OpenCode traz o passo dos modelos e o do `npm install`; só o do Claude Code não tem passo de modelo (os três papéis dele têm padrão).
- **D14. A prova do DEPOIS repete a auditoria.** A T-2500 põe o driver pty e a medição em `tests/instalar-auditoria/`, e o portão (T-2508) as roda contra a árvore do kit. No fecho, as mesmas rodam pela porta npm (`--prumo "npx --yes --package=<tgz> prumo"`), contra o pacote do 86a1eac (ANTES) e o do HEAD (DEPOIS), nos mesmos 11 cenários. A medição conta: as telas do Recomendado, os termos sem explicação (meta 0), o "Falta você" com o passo certo em cada cenário, o mesmo fim nos dois modos e o `--help` em português.
- **D15. Os tetos de linhas.** O `instalar.py` (799 linhas) está na lista de `tests/arquitetura.test.py:39`, que reprova o arquivo da lista com 600 linhas ou menos, e esse teste a guarda tocou: o `instalar.py` fica entre 601 e 799. O `tela/instalacao.py` (564) só encolhe, porque o fim sai para o `fim.py`. O `perguntas.py` (577) não passa de 600. Docstring nova não cita plano, AC nem tarefa (`tests/arquitetura.test.py`, `CITA_PLANO`).

- **D16. O prumo não conhece stack.** Decisão do dono de 20/12/2026 (acima), e da sessão, no mesmo dia, de baixo risco. Hoje toda instalação grava o servidor MCP de uma stack: o `pecas/mcp/mcp.json` (`:4-7`) e o `pecas/mcp/opencode.json` (`:15-20`) trazem o `laravel-boost` e a lacuna `<CAMINHO_ABSOLUTO_ARTISAN>`, o `pleno` lista `mcp__laravel-boost` (`manutencao/agentes/frontmatter/claude/pleno.yml:7`, que gera `pecas/claude/agents/pleno.md`), o `pecas/claude/settings.local.json:11` o habilita, o `maquina.json` declara a lacuna (`:628` e `:635`) e o `COMO-REPLICAR.md:332-333` manda preenchê-la. A decisão tem cinco partes. (1) **O instalador não detecta, não pergunta e não grava nada de stack,** e não ganha flag para isso. (2) **O kit não traz servidor MCP, caminho, comando, lacuna nem exemplo de uma stack só.** Quando um exemplo ajuda, ele é uma lista de vários ecossistemas, nunca um. Os modelos ficam com o que vale para qualquer projeto: o `chrome-devtools-mcp` e o `context7` no `.mcp.json`, e nenhum servidor no `opencode.json`. (3) **O que a stack pede é do segundo passo da instalação:** servidores MCP, caminhos, comandos de teste e de lint e convenções. O agente, guiado pelo COMO-REPLICAR (T-2512), descobre a stack pelo que o projeto tem, propõe cada item ao dev, dizendo o que ele faz e o que ele roda na máquina, e só grava com o sim. O servidor MCP roda código na máquina do dev: o do `laravel-boost` roda `php artisan boost:mcp`, código do projeto, e o `pecas/claude/settings.json:3` tem `enableAllProjectMcpServers: true`, de modo que um servidor plantado no `.mcp.json` roda a cada sessão, fora da vista da trava de comando. Por isso o consentimento é item a item, e o sim de um servidor não vale para outro. (4) **Troca sem regressão.** O projeto instalado até a 1.6.x guarda o que o agente configurou nele: o `.mcp.json`, o `opencode.json`, o `pleno.md` e o `settings.local.json` são instâncias (`maquina.json:401` em diante), que o kit nunca troca. O `atualizar` não tira servidor que o projeto usa: o projeto Laravel que usa o `laravel-boost` segue com ele, e o `pleno` segue com acesso a ele, nos dois runtimes (T-2514 prova). O projeto que ficou com a lacuna `<CAMINHO_ABSOLUTO_ARTISAN>` sem preencher recebe, em frase simples, o que apagar (T-2515). O nome da entrada aposentada só aparece onde o `atualizar` precisa reconhecer o que uma versão velha instalou: a chave nova do `maquina.json` (T-2515). (5) **A etapa da stack é separada,** e cada tarefa dela commita no seu commit (T-2512, T-2514, T-2515, T-2516, T-2517 e T-2518), para se reverter sozinha. A T-2512 vem antes da T-2514: o roteiro que propõe o servidor existe antes de o kit deixar de instalá-lo. A lista de guarda da stack tem decisão própria (D20).
- **D17. Nada fica divergente: o que o prumo mostra é gerado, e o que a documentação cita é conferido.** Três regras, as três no portão (`sh testar.sh`): (1) o bloco do instalador no site sai do `manutencao/gerar-demonstracoes.py`, como os outros cinco, e o `--conferir` o confere (`tests/site.test.sh:9`); a imagem sai do mesmo bloco (`manutencao/gerar-instalador-png.py`); (2) todo trecho de tela citado no `README.md`, no `docs/DOCUMENTACAO.md`, no `docs/LEIA-ME.md`, no `COMO-REPLICAR.md` e no `ATUALIZAR.md` fica num bloco cercado com a etiqueta `tela`, e o `tests/doc-telas.test.py` confere que cada linha dele sai na saída real de um cenário da auditoria; (3) as frases que o prumo deixou de dizer (`tests/fixtures/frases-aposentadas.txt`: "pronto num Enter", "decidir o que ficou para depois", "o sobreposto não tem remoto", "26 pendências" e as que a T-2511 achar) não aparecem em nenhum desses arquivos nem no site. A saída real traz o que muda de máquina para máquina e de versão para versão: a versão do pacote (`@1.7.0`), a versão do Python (`instalar.py:213`, "Python %d.%d", e as células do CI rodam 3.8 e 3.12, `.github/workflows/testar.yml:21,23`) e a do Node, a duração, a pasta do projeto e o titular do `LICENSE`. Por isso há **uma lista fechada de trocas**, num lugar só, usada pelo gerador do site e pelo `doc-telas`: a versão do pacote vira `@V`; a do Python e a do Node viram `Python X.Y` e `Node X`; a duração vira `N s`; a pasta do projeto vira `<projeto>`; o titular vira `<titular>`. Cada troca tem a sua mutação nos testes (a saída com o valor de verdade sem trocar é reprovada, e a com o valor trocado passa). Quando uma versão muda uma tela, o portão fica vermelho até a documentação e o site a seguirem. Alternativa descartada: conferir só o site; o README e a documentação, que citam a tela em prosa, envelheceriam sem aviso.
- **D18. O `pleno` alcança o servidor que o agente gravou pela linha `tools:` do próprio `pleno.md`, e a aprovação é a do dev, item a item.** O que existe hoje: só dois agentes do Claude Code nomeiam servidor MCP, o `navegador` (`chrome-devtools-mcp`, `pecas/claude/agents/navegador.md:6`) e o `pleno` (`pleno.yml:7`); nenhum do OpenCode nomeia (`git grep -n -i mcp -- manutencao/agentes pecas/opencode pecas/claude/agents`, conferido em 20/12/2026), e o `pleno` do OpenCode só limita a ferramenta `task` (`manutencao/agentes/frontmatter/opencode/pleno.yml`). **Fontes.** Claude Code, `code.claude.com/docs/en/sub-agents` (conferida em 20/12/2026): o campo `tools` "inherits every tool available to subagents if omitted", a lista é resolvida contra o que o subagente herda, e a entrada de um servidor inteiro é `mcp__<servidor>__*` ("Give the subagent every tool from one server"); a página também diz que a lista sem nenhuma entrada que resolva faz o subagente falhar ao abrir, e não diz o que uma entrada solta faz ao lado de entradas válidas. OpenCode 1.19.5, os `.mdx` da tag `v1.19.5` (`packages/web/src/content/docs/mcp-servers.mdx` e `agents.mdx`; a página de hoje do site é a da 2.x, que o kit não carrega): "Once added, MCP tools are automatically available to the LLM alongside built-in tools"; o `tools` por agente está obsoleto e a permissão por agente aceita `"mymcp_*": "deny"`; o servidor local é `mcp.<nome>` com `type: "local"` e `command`. **A escolha: o agente acrescenta `mcp__<servidor>`, na forma das outras entradas, à linha `tools:` do `.claude/agents/pleno.md` do projeto, depois do sim do dev, e no OpenCode grava, no `opencode.json`, o `mcp.<nome>` e a permissão que deixa só o `pleno` alcançá-lo (parágrafo seguinte).** O `pleno.md` é instância (`maquina.json:524`, depois de `:401`): o kit nunca a troca, e o `COMO-REPLICAR.md:338` já manda a lista `mcp__*` acompanhar o `.mcp.json`. Descartadas: (a) uma lacuna na linha `tools:`, que o agente preenche: sem servidor ela deixaria um nome que não existe na linha (e a página não diz o que o runtime faz com ele), e toda instalação ganharia uma pendência à toa; (b) tirar o `tools:`: o `pleno` herdaria tudo, inclusive o `chrome-devtools-mcp`, que o kit dá só ao `navegador`; (c) o `disallowedTools`, que só tira e não dá. **Os dois runtimes ficam iguais: só o `pleno` alcança o servidor da stack.** No Claude Code é assim por construção: só o `pleno` lista a ferramenta. No OpenCode a ferramenta MCP chega a todos os agentes, os juízes de só leitura e o `mecanico` inclusive (`manutencao/agentes/frontmatter/opencode/juiz-forte.yml` só nega `edit`, `write`, `task` e `webfetch`). A forma escolhida, no `opencode.json` do projeto: no nível de cima, `"permission": {"<nome>*": "deny"}`, e em `"agent": {"pleno": {"permission": {"<nome>*": "allow"}}}`. Fontes, os `.mdx` da tag `v1.19.5`: `agents.mdx` ("`tools` is deprecated", recomenda a `permission`, e `"mymcp_*": "deny"` "denies every tool from an MCP server"), `permissions.mdx` ("Agent permissions are merged with the global config, and agent rules take precedence"; "the last matching rule winning") e `mcp-servers.mdx` ("MCP server tools are registered with server name as prefix"; o glob `my-mcp*`; ligar o servidor só ao agente que o precisa: desligar no global e ligar no agente). Escolhida porque mora no `opencode.json`, que é instância e o `atualizar` nunca troca. Descartada a outra forma, `"<nome>*": "deny"` na `permission` de cada um dos outros agentes: ela mora nos `.opencode/agents/*.md`, que são peças do kit, e o `atualizar` as troca e perderia a negação. O passo 6B grava as duas permissões com o servidor, e a proposta ao dev diz quais agentes o recebem: a sessão e o `pleno`. O `agent.pleno` do `opencode.json` soma ao `pleno.md` do kit (`.opencode/agents/`, que só traz `permission.task`): isso e o "allow" do agente vencer o "deny" global só se provam no runtime (NÃO CONFERIDO).
**A aprovação: o agente não grava em `enabledMcpjsonServers`.** A página `code.claude.com/docs/en/mcp` diz que o Claude Code "prompts for approval in interactive sessions before using project-scoped servers"; o `pecas/claude/settings.json:3` tem `enableAllProjectMcpServers: true`, que só vale com a confiança do workspace gravada (031226, tabela de fontes), então numa pasta de confiança o servidor liga sem outra pergunta, e o consentimento é o sim do dev no segundo passo. O `enabledMcpjsonServers` do `settings.local.json` é o que aprova antes da confiança: o agente não o alarga, e o kit o deixa só com o `chrome-devtools-mcp` e o `context7`. O NÃO CONFERIDO fica na seção própria: se `mcp__<servidor>` sem `__*` vale na linha `tools:`, e se, no OpenCode, o `pleno` alcança o servidor e os outros agentes não.
- **D19. Um nome de stack só não entra no que o kit instala nem ensina, e o portão confere.** O teste `tests/sem-stack.test.py` (T-2517) lê o escopo e reprova a linha que cita um termo da lista. **O escopo** é o que o kit instala ou ensina: as origens que o `maquina.json` copia (`pecas` e `instancias`) e o próprio `maquina.json`; o `COMO-REPLICAR.md`, o `ATUALIZAR.md` e o `PROBLEMAS.md`; o que dá as telas e o `--help` (`instalar.py`, `atualizar.py`, `remover.py`, `problemas.py`, `ambiente.py`, `bin/prumo.mjs` e `instalador/`); e a documentação de quem chega (`README.md`, `docs/DOCUMENTACAO.md`, `docs/LEIA-ME.md` e `docs/site/index.html`). **A lista fechada de termos,** sem diferença de caixa: `laravel`, `artisan`, `quasar`, `eloquent`, `blade`, `phpunit`, `boost:mcp`, `routes/api.php`, `routes/web.php`, `config/database.php`, `app/Models`, `app/Policies`, `app/Http` e `$fillable`. Ficam fora da lista a linguagem (`php`, `.php`) e os manifestos de pacote (`composer.json`, `package.json`): aparecem na trava, nos dados de teste e em listas de vários ecossistemas, e não dizem qual é a stack. **As exclusões,** cada uma com o motivo: (1) a trava (`pecas/claude/hooks/`, `pecas/opencode/plugins/` e `tests/guarda/`): é proteção, não configuração, e o que ela conhece de uma stack sai na F2 da guarda (D20); este plano não a toca (D12); (2) os dados de teste: `pecas/scripts/fixtures/comentarios/*.php` e os `*.test.*`, que usam arquivo PHP como amostra; (3) `pecas/claude/medir-consumo.py`: a tabela de cabeças de comando (`:173`) é uma lista de vários ecossistemas, e a docstring (`:415`) a explica; (4) os exemplos de vários ecossistemas, pelo trecho exato: `maquina.json:659` e `pecas/scripts/verificar-template.sh:35` (`ex.: *.vue, *.svelte, *.blade.php`); (5) a frase do limite da trava (D20), pelo trecho exato, nos quatro documentos que a dizem; só o trecho sai da linha, e o resto da linha passa de novo pela busca; (6) a manutenção do kit (`manutencao/`), fora do escopo; (7) a chave `lacunas_aposentadas` do `maquina.json`, pela chave: ela guarda o nome da entrada e do marcador que uma versão velha instalou, para o `atualizar` os reconhecer (T-2515), e o mesmo termo fora da chave reprova. Sem exclusão, porque não citam termo da lista: `docs/LEIA-ME.md:35` e `:46` (`composer.json` e `package.json`) e `docs/DOCUMENTACAO.md:1044` (`rg -t php`, da guarda). Os dois exemplos de comentário de `pecas/scripts/verificar-entrega.sh` (`:73` e `:77`) citam só PHP: a T-2514 os troca por uma lista de vários ecossistemas (`php`, `py`, `rb`), porque a regra do dono é que o exemplo seja uma lista. **A mutação:** pôr o `laravel-boost` de volta em `pecas/mcp/mcp.json` reprova; o mesmo termo num arquivo da exclusão passa; a frase do limite passa, e a mesma linha com um termo a mais reprova. O teste também instala o kit num projeto com `artisan` e `composer.json`, nos dois runtimes, e confere os quatro lugares. **Nada divergente:** o teste mora no portão como os outros (`testar.sh:62` acha todo `*.test.py`).
- **D20. A lista de guarda da stack é do ambiente, e a mudança é da guarda.** Decisão do dono de 20/12/2026: "Não vejo problema sem guarda até o segundo passo, pq antes do prumo não havia guarda pra quem instala e o prumo se dá por instalado após o segundo passo. O segundo passo só precisa ter instruções certeiras de como ele deve criar a lista de guarda daquele ambiente que se está." A decisão da sessão, a partir dela: o que a trava conhece de uma stack sai do kit. Hoje são duas coisas: os comandos que apagam banco do `artisan`, escritos no código da trava antiga (`pecas/claude/hooks/safety-net.sh:1720-1739`, com o ajuste `BANCO_NASCE_DE_MIGRATION` de `:30-33`), e o lançador `sail exec` da guarda nova (`pecas/claude/hooks/guarda/dados/programas.json:396`). Eles vão para uma lista em JSON do ambiente, que o agente cria no segundo passo com as instruções do kit; o kit fica com as regras que valem para qualquer projeto, o formato da lista e as instruções. A mudança é da guarda, na F2 (`docs/plans/161226-guarda-de-comandos.md`, a fase dos comandos destrutivos): antes dela, a trava tem de passar a ler a lista do ambiente, e a atualização copia as regras de hoje para a lista dos projetos que já existem, para ninguém perder proteção. **Este plano não toca a trava (D12).** Até lá, a documentação de quem chega diz o limite numa frase só, sem prometer versão: "A trava de comandos ainda traz os que apagam o banco no Laravel, e não os de outras stacks." (19 palavras; T-2509 e T-2516). O segundo passo deste plano (T-2512) não fala da lista de guarda: quem escreve as instruções dela é o plano da F2. Fonte: o parecer da guarda e o `docs/DOCUMENTACAO.md:51-53` de hoje.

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
- **Então** nada foi assumido: a trava, e o que mais ficou sem resposta (onde fica o ambiente, os modelos), aparece como passo do dev com o comando que o responde (`npx @bsdesenv/prumo@V instalar --trava sim`; `npx @bsdesenv/prumo@V instalar`, que pergunta só isso)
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
- **Então** nenhum commit do plano toca um dos 47 arquivos que a guarda tocou, salvo o `docs/DOCUMENTACAO.md` fora dos trechos dela, o `README.md` nas linhas 78 e 229-234, o `docs/site/index.html` no bloco do instalador e nas linhas 449 e 536, o `maquina.json` nas duas linhas de lacuna, na chave nova e na descrição da linha 689, e o `tests/instalacao.test.sh` em volta da linha 101 e na linha 54
- **E** os commits de código sobem, em ordem e sem a pasta `docs/plans/`, sem conflito; o plano, o índice e o rascunho do CHANGELOG ficam no desenv
- **E** o rascunho do CHANGELOG traz as entradas do ambiente (141226-2 e 151226) e as deste plano, e o `CHANGELOG.md` real não foi tocado

Verificação:
1. `git diff --name-only 86a1eac HEAD | grep -v '^docs/plans/' > guarda.txt` antes da primeira tarefa, e depois de cada commit `git diff --name-only <commit anterior> <commit> | grep -Fxf guarda.txt` (só `docs/DOCUMENTACAO.md`, `README.md`, `docs/site/index.html`, `maquina.json` e `tests/instalacao.test.sh` podem sair, e `git diff -U0` do commit não toca as linhas da guarda)
2. `git format-patch --stdout -1 <commit> -- . ':!docs/plans' | git am -C1` de cada commit de código (o `-C1` vale para o commit da linha 536 do site e não faz mal aos outros), num worktree do ramo `lancamento/1.7.0`, sem conflito (Fecho, item 5)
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

Como `dev de qualquer stack`, quero que o prumo não traga nada de uma stack que não é a minha, e que o agente me proponha, no segundo passo, o que a minha stack pede, para o ambiente nascer sem peça de outra stack e eu aceitar cada item.

#### AC-2514 — O kit não instala servidor de stack

- **Dado** o `instalar` num projeto qualquer, inclusive um com `artisan` e `composer.json` na raiz, com `--runtimes claude`, `--runtimes opencode` e os dois
- **Quando** a instalação termina
- **Então** o `.mcp.json` traz só o `chrome-devtools-mcp` e o `context7`; o `opencode.json` não traz o bloco `mcp`; o `pleno` do Claude Code lista só as ferramentas gerais e o `mcp__context7`; o `settings.local.json` habilita só o `chrome-devtools-mcp` e o `context7`; e nenhuma lacuna `<CAMINHO_ABSOLUTO_ARTISAN>` fica (ANTES: os quatro traziam o servidor de uma stack em toda instalação, e o `git grep -n 'laravel-boost\|ARTISAN' -- pecas maquina.json COMO-REPLICAR.md manutencao | wc -l` dá 13)
- **E** o instalador não detecta, não pergunta e não grava nada de stack: nenhum arquivo dele cita o nome de uma, e o `instalar --help` não traz flag de stack
- **E** a skill de análise, o `ATUALIZAR.md`, o exemplo do `spec-acompanha` e os comentários do `verificar-entrega.sh` não trazem exemplo de uma stack só

Verificação:
1. `sh tests/instalacao.test.sh` (os dois projetos da fixture têm `artisan`, `:63` e `:134`, e nenhum servidor de stack se instala) e `python3 tests/instalar-pendencias.test.py` (a lacuna saiu das pendências)
2. `python3 tests/modelos.test.py` (o `opencode.json` sem o bloco `mcp`, com os modelos gravados) e `python3 manutencao/gerar-agentes.py --verificar && python3 tests/agentes.test.py` (o `pleno` sem a ferramenta da stack)
3. `python3 tests/manifesto.test.py` (o `maquina.json` sem a lacuna)
4. `! git grep -niE 'laravel|artisan|boost' -- pecas/mcp pecas/claude/agents pecas/claude/settings.local.json manutencao/agentes pecas/spec pecas/hooks COMO-REPLICAR.md ATUALIZAR.md`
5. `! git grep -niE 'laravel|artisan|quasar' -- instalador instalar.py atualizar.py remover.py problemas.py ambiente.py bin`

#### AC-2515 — O segundo passo propõe o que a stack pede, item a item

- **Dado** o `COMO-REPLICAR.md`, que o agente segue depois do `instalar`
- **Quando** o agente chega ao passo que descobre a stack e ao passo novo que propõe o servidor MCP
- **Então** a descoberta procura o manifesto de vários ecossistemas e diz onde olhar sem citar uma stack só (o `find` e a tabela do passo 1, e os passos 3 e 6)
- **E** o passo novo manda propor cada servidor ao dev, um de cada vez, dizendo o que ele faz, o que ele roda na máquina e de onde vem
- **E** o agente só grava com o sim do dev: no `.mcp.json` (Claude Code) e na linha `tools:` do `.claude/agents/pleno.md`; no `opencode.json` (OpenCode), o `mcp.<nome>` e as permissões que deixam só o `pleno` alcançar o servidor
- **E** a proposta ao dev diz quais agentes recebem o servidor: a sessão e o `pleno`, nos dois runtimes
- **E** sem o sim, ou sem resposta, o agente não grava nada e anota no `AMBIENTE-IA.md`; e ele não grava em `enabledMcpjsonServers`

Verificação:
1. `sh tests/roteiro.test.sh` (o passo novo, a regra do consentimento e as duas permissões do OpenCode escritos, e as chamadas do `instalar` que o teste extrai) e `sh tests/portabilidade.test.sh` (o código cercado do roteiro)
2. `ROTEIRO_DOC=<o roteiro sem a frase "só grava com o sim"> sh tests/roteiro.test.sh` sai vermelho (a mutação)
3. `python3 tests/doc-comandos.test.py`
4. `! git grep -nE 'artisan|[Ll]aravel|[Qq]uasar|phpunit|[Bb]lade|routes/api\.php|config/database\.php|app/Models|fillable' -- COMO-REPLICAR.md` (o marcador em maiúsculas das linhas 332-333 é da T-2514 e não casa)
5. `sh tests/roteiro.test.sh` (o passo 6B diz ao dev quais agentes recebem o servidor: a sessão e o `pleno`)

#### AC-2516 — O projeto que ficou com a lacuna sem preencher recebe o aviso

- **Dado** um projeto instalado pela 1.6.x, com o `.mcp.json` ou o `opencode.json` que ainda traz `<CAMINHO_ABSOLUTO_ARTISAN>` sem preencher
- **Quando** o dev roda o `atualizar` ou o `instalar` de novo
- **Então** o "Falta você" traz um passo com a frase "O `.mcp.json` ainda tem o servidor `laravel-boost` com o marcador `<CAMINHO_ABSOLUTO_ARTISAN>`, que nunca foi preenchido: apague a entrada ou ponha o caminho certo."
- **E** o arquivo do projeto fica igual antes e depois
- **E** o projeto com o servidor já preenchido e o projeto novo não recebem o aviso
- **E** o nome da entrada e do marcador só aparece na chave nova do `maquina.json`, onde o `atualizar` reconhece o que uma versão velha instalou: nenhum arquivo do instalador o cita

Verificação:
1. `python3 tests/instalar-pendencias.test.py` (o marcador sem preencher gera o passo; o preenchido e o projeto novo, não)
2. `python3 tests/instalar-pendencias.test.py` (o passo na lista do dev, em frase de até 25 palavras) e `python3 tests/instalar-passos.test.py` (o passo já escrito segue no "Falta você")
3. `python3 tests/atualizar.test.py` (o relatório do `atualizar` e o arquivo igual antes e depois)
4. `python3 tests/instalar-pendencias.test.py` (a forma da chave nova e, fora dela, o `maquina.json` não cita o nome), `python3 tests/manifesto.test.py` (segue verde, sem conferir a chave) e `! git grep -niE 'laravel|artisan' -- instalador instalar.py atualizar.py`

#### AC-2517 — O projeto da 1.6.x segue com o que o agente configurou

- **Dado** um projeto instalado pela 1.6.x, com o `laravel-boost` ligado nos quatro lugares (`.mcp.json`, `opencode.json`, `pleno.md` e `settings.local.json`)
- **Quando** o dev roda o `atualizar` com o kit novo
- **Então** os quatro arquivos ficam iguais, byte por byte, e o `pleno` segue com a ferramenta do servidor, nos dois runtimes
- **E** o mesmo vale para o servidor que o agente ligar pelo segundo passo, seja qual for o nome dele: os quatro arquivos são instâncias do `maquina.json` (e não peças), e o `atualizar` não troca instância

Verificação:
1. `python3 tests/atualizar-stack-herdada.test.py` (os quatro arquivos iguais antes e depois, com `--runtimes claude`, `--runtimes opencode` e os dois)
2. `python3 tests/atualizar-stack-herdada.test.py` (a mutação: um byte a mais num dos quatro, e o teste enxerga a troca)
3. `python3 -c "import json; m=json.load(open('maquina.json')); d=lambda l: {x['destino'] for x in l}; q={'.mcp.json','opencode.json','.claude/agents/pleno.md','.claude/settings.local.json'}; assert q <= d(m['instancias']) and not q & d(m['pecas'])"` (os quatro lugares são instância e não peça, e por isso valem para qualquer nome de servidor dentro deles; o item 1 prova o byte a byte com o `laravel-boost`)

#### AC-2518 — A documentação de quem chega serve a qualquer stack

- **Dado** o README, a documentação técnica, o LEIA-ME e o site
- **Quando** o dev lê onde eles dizem para que stack o prumo serve
- **Então** eles dizem que serve a qualquer stack, que o agente propõe o que a stack pede no segundo passo e que só grava o que o dev aceitar; nenhum diz que o kit nasceu, foi calibrado ou foi provado numa stack só
- **E** a frase do limite da trava (D20) aparece, numa linha só, nos quatro: "A trava de comandos ainda traz os que apagam o banco no Laravel, e não os de outras stacks."
- **E** a pergunta do README e do site sobre outra stack não cita uma stack

Verificação:
1. `! git grep -niE 'Laravel \+ Quasar|calibrado para laravel|nasceu em (projetos )?laravel|nasceu e foi testado|kit nasceu neles' -- README.md docs/LEIA-ME.md docs/DOCUMENTACAO.md docs/site/index.html`
2. `test "$(git grep -l 'ainda traz os que apagam o banco no Laravel, e não os de outras stacks' -- README.md docs/LEIA-ME.md docs/DOCUMENTACAO.md docs/site/index.html | wc -l)" -eq 4`
3. `python3 tests/doc-ambiente.test.py && python3 tests/doc-comandos.test.py && sh tests/site.test.sh`, e, no `verifica` da T-2516 e da T-2509, um `git grep -F` de cada uma das cinco frases das Notas técnicas, no arquivo onde ela entra (cada frase tem até 25 palavras: 16, 19, 21, 19 e 19, contadas na fonte)

#### AC-2519 — Nenhum nome de uma stack só no que o kit instala ou ensina

- **Dado** a lista fechada de termos e as exclusões da D19
- **Quando** o portão roda o `tests/sem-stack.test.py`
- **Então** nenhuma linha do escopo cita um termo da lista fora das exclusões (ANTES: 41 linhas, em 13 arquivos; contagem provisória de 20/12/2026, que a T-2517 grava de novo)
- **E** o teste instala o kit num projeto com `artisan` e `composer.json`, nos dois runtimes, e nenhum servidor fora do `chrome-devtools-mcp` e do `context7` fica nos quatro lugares
- **E** a mutação reprova: o `laravel-boost` de volta em `pecas/mcp/mcp.json`; o mesmo termo numa linha de um documento; o termo no `maquina.json` fora da chave `lacunas_aposentadas`; e a frase do limite com um termo a mais; e passa: o termo num arquivo da exclusão, o termo dentro da chave `lacunas_aposentadas` e a frase do limite como está

Verificação:
1. `python3 tests/sem-stack.test.py` (o escopo limpo)
2. `python3 tests/sem-stack.test.py` (cada mutação, no teste de si mesmo)
3. `sh testar.sh` (o `testar.sh:62` o acha sozinho)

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
  │    A lista inteira, sem escrever nada:
  │      npx @bsdesenv/prumo@V instalar --simular
  │
  │  Falta você
  │  1. Guardar no git a mudança do .gitignore:
  │       git add .gitignore && git commit -m "chore: ignora material de IA"
  │  2. Escolher os modelos que ficaram sem resposta (OpenCode):
  │       npx @bsdesenv/prumo@V instalar
  │  3. Instalar a dependência do plugin do OpenCode:
  │       cd .opencode && npm install
  │  4. Levar o ambiente a um servidor (opcional: sem isto ele fica só neste computador, com histórico).
  │     Enviar leva o ambiente para fora deste computador: o passo b pede o seu "sim".
  │       a) Crie um repositório novo, privado e vazio (sem README, sem .gitignore, sem licença)
  │          e copie o endereço dele, que termina em .git. Em qualquer servidor git é assim.
  │          No GitHub: botão "+" no alto da página, "New repository", dê um nome, marque "Private",
  │          deixe o README desmarcado, "Create repository", e copie o endereço HTTPS.
  │          No GitLab: botão "+" no alto, "New project/repository", "Create blank project",
  │          dê um nome, marque "Private", desmarque "Initialize repository with a README", "Create project",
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
  - `ContratoLacunaAposentada` (T-2515): a chave `lacunas_aposentadas` do `maquina.json` guarda, por marcador que uma versão velha instalou, os arquivos onde procurá-lo, o nome da entrada e a frase (com `{destino}`); `pendencias.py` devolve, para cada arquivo do projeto que ainda traz o marcador, uma pendência da categoria `servidor`, e o `passos.py` a põe no "Falta você". A forma exata do dado é do executor, e o `tests/instalar-pendencias.test.py` confere a forma da chave (o `tests/manifesto.test.py` é da guarda e só lê `lacunas`).
  - `ContratoPassos` (T-2503): `separar(pendencias, destinos, runtimes, npx, remoto)` devolve a contagem do agente por tipo (documentos, arquivos, módulos, memória, resto) e a lista de passos do dev, na ordem: commit, onde fica o ambiente (o que ficou sem resposta sobre ignorar, versionar e destinos), trava, modelos, `npm install`, ambiente. É pura: não lê disco nem imprime.
  - `ContratoFim` (T-2505): `imprimir_fim(resultado, pendencias, kit, runtimes, segundos, destinos, remoto, tela, com_frase)` imprime os três blocos e o rodapé de uma linha. `com_frase` é falso quando o `atualizar` chama o instalar (`--pelo-atualizar`).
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
- **Os textos da documentação sem stack** (T-2509 e T-2516; cada frase de até 25 palavras e numa linha só do arquivo, para o `git grep -F` do `verifica` achá-la; o mecânico troca só a oração que cita a stack):
  1. "O prumo serve a qualquer stack: ele não depende de uma linguagem nem de um framework." (16 palavras)
  2. "No segundo passo da instalação, o agente lê o seu projeto e propõe o que a sua stack pede." (19)
  3. "Ele propõe os caminhos, os comandos de teste e de lint, as convenções e os servidores MCP, um de cada vez." (21)
  4. "Servidor MCP roda um programa na sua máquina, e por isso o agente só grava o que você aceitar." (19)
  5. O limite da trava (D20), numa linha só: "A trava de comandos ainda traz os que apagam o banco no Laravel, e não os de outras stacks." (19)

  Onde entram: `README.md:78` (a linha "Projeto") e `:229-234` (a pergunta vira "O prumo serve para a minha stack?", com as cinco frases); `docs/site/index.html:536` (a mesma pergunta e as cinco) e `:449` (a oração "O prumo nasceu em Laravel + Quasar, mas se ajusta a outros" vira a frase 1); `docs/LEIA-ME.md:10-11` (as frases 1 e 5); `docs/DOCUMENTACAO.md:49-53` (as cinco, no tom técnico de lá) e `:2250-2251` (sai a frase que diz que Laravel e Quasar aparecem porque o kit nasceu neles).
- **A conferência dos arquivos da guarda** (AC-2511) se roda por tarefa, no commit dela, com a lista gravada antes da primeira tarefa; só passam o `docs/DOCUMENTACAO.md` (nas seções da T-2509 e fora dos trechos da guarda), o `README.md` (T-2516), o bloco do instalador do `docs/site/index.html` (T-2511) e as linhas 449 e 536 dele (T-2516), as duas linhas de lacuna, a chave nova e a descrição da linha 689 do `maquina.json` (T-2514, T-2515 e T-2523) e o `tests/instalacao.test.sh` em volta da linha 101 e na linha 54, o laço que copia o `pecas/mcp` ao clone (T-2514).
- **O pty no CI.** O Ubuntu 22.04 com Python 3.8 e o macOS 15 com Python 3.12 rodam `pty.fork`; o driver não usa `os.waitstatus_to_exitcode` (só do Python 3.9), e fecha o filho no fim de cada cenário.
- **Os avisos `escreve-sem-o-teste` do validador** (T-2504, T-2506, T-2507, T-2509, T-2511, T-2512, T-2513, T-2514, T-2515, T-2516, T-2519, T-2520 e T-2523) são de testes que citam o arquivo da tarefa sem conferir o texto que ela muda (os `tests/escolhas.test.py`, `tests/atualizar-*.test.py`, `tests/doc-comandos.test.py`, `tests/raiz.test.py`, o `tests/remocao.test.py` da T-2520, os 39 que leem o `maquina.json` (a T-2523 só troca uma descrição, e o clone do HEAD com a troca deixou vermelho só o `tests/ambiente-local.test.py`, que ela escreve) e outros); os que rodam o `instalar` ou o `ambiente` entraram no `verifica` da T-2506 e da T-2507, e o portão do fim da etapa roda o resto. Os testes da guarda que o validador cita (`tests/guarda/casos/inofensivos.txt`, `tests/guarda-busca.test.py`) só citam o arquivo, e não se tocam. O juiz de coerência confere os que restam.
- **O cuidado da etapa 4.** A T-2521 roda depois do diff da T-2506, que já está na árvore, porque o `verifica` dela pede o texto novo do fim e a ajuda no `instalador/ajuda.py`: sobre o código antigo ele sai vermelho. Por isso o `tests/instalar.test.py` não está no `verifica` da T-2506 (é da T-2521), e as duas tarefas se commitam uma depois da outra. A T-2522 vem depois da T-2521, porque o `tests/instalar-saida.test.py` pede a linha nova que o `fim.py` dela escreve, e fica na etapa 5 só porque o validador a ordena depois da T-2506, que também escreve esse teste. O portão da etapa roda com as três commitadas. O `tests/atualizar-sem-escrita.test.py` não entra na T-2521: ele só falha enquanto o diff da T-2506 não está commitado, porque o clone do HEAD leva o `instalar.py` velho com o `instalador/` novo.
- **O cuidado das etapas 6 e 7.** A T-2523 (etapa 6, porque o `maquina.json` é também da T-2514 e da T-2515, da etapa 5) roda e commita antes do commit da T-2508, que passa à etapa 7: o `tests/instalar-linguagem.test.py` dela dá `112/118 provas ok` sem os dois textos que a T-2523 troca (o ALERTA do `ambiente estado` e a descrição do `verificar-comentarios`), e `118/118` com eles. A T-2508 fica em andamento, com o teste na árvore e sem commit, até a T-2523 commitar; o portão da etapa 6 roda com o teste na árvore, e a T-2508 commita na etapa 7. Conferido em 21/12/2026: as linhas `ATUALIZAR.md:87` e `docs/DOCUMENTACAO.md:1821` e `:1862` falam da lista inteira das pendências e do `--simular` em prosa, e não mostram a linha do fim, que ficou em duas linhas; por isso nenhuma tarefa as reescreve, e o `CHANGELOG.md:301` descreve uma versão passada e não muda.
- O `testar.sh` acha sozinho todo `*.test.py` (`testar.sh:62`); os testes novos não precisam de registro. A pasta `tests/instalar-auditoria/` não tem `*.test.*` dentro, e o teste dela é `tests/instalar-auditoria.test.py`.

## Suposições

| ID | Suposição | Status | Resolução |
|---|---|---|---|
| ASM-2500 | O `npx @bsdesenv/prumo instalar` rodado num projeto já instalado pergunta só o que ficou em aberto e grava os modelos do OpenCode (a tela diz "já instalado: pergunta só o que ficou em aberto") | aberta | T-2508, o caso da continuação (AC-2504, verificação 3) |
| ASM-2501 | Nenhum passo do roteiro do agente (`COMO-REPLICAR.md`, `ATUALIZAR.md`) lê a lista de pendências do fim do `instalar` real: eles leem o `--simular` (`COMO-REPLICAR.md:20-23`), e as pendências do dev (git, trava) seguem impressas como passos | aberta | T-2506: `git grep -n 'pendência' -- COMO-REPLICAR.md ATUALIZAR.md` e `sh tests/roteiro.test.sh` |
| ASM-2502 | O driver pty e o texto da ajuda dão o mesmo resultado no Python 3.8 e no macOS | aberta | o CI nas três células (Fecho, item 2) |
| ASM-2503 | Os binários falsos (`PRUMO_CLAUDE`, `PRUMO_OPENCODE`) bastam para gerar as telas da auditoria, inclusive a lista de modelos do OpenCode | aberta | T-2500, o cenário A2 contra o pacote do 86a1eac |
| ASM-2504 | Os commits de código do plano, sem a pasta `docs/plans/`, sobem ao `lancamento/1.7.0` sem conflito, porque nenhum arquivo deles foi tocado pela guarda, salvo o `docs/DOCUMENTACAO.md`, o `README.md`, o `docs/site/index.html`, o `maquina.json` e o `tests/instalacao.test.sh` fora dos trechos dela | aberta | Fecho, item 5 |
| ASM-2506 | A saída do `instalar --simular --recomendado` num projeto descartável é a mesma a cada corrida e em cada célula do CI, depois da lista fechada de trocas da D17 (versão do pacote, Python, Node, duração, pasta e titular) | aberta | T-2511, `--conferir` rodado duas vezes seguidas e o CI nas três células |
| ASM-2507 | O `atualizar` deixa intactos o `.mcp.json`, o `opencode.json`, o `pleno.md` e o `settings.local.json` de um projeto da 1.6.x, porque o kit os trata como instância (`maquina.json:401` em diante) | aberta | T-2518, o `tests/atualizar-stack-herdada.test.py` |
| ASM-2508 | O `COMO-REPLICAR.md` basta para o agente descobrir a stack e propor o servidor MCP, sem o kit nomear nenhum | aberta | T-2512 (o roteiro e a regra do consentimento) e o dono lendo o passo novo (Fecho, item 7) |

## Perguntas em aberto

- nenhuma. Respondidas pelo dono em 20/12/2026: o site entra na 1.7.0 (T-2511), e o README só muda se descreve a tela que muda (não descreve); o rodapé "MIT · titular" fica como o `LICENSE` o dá, e trocar o nome é fora de escopo.

## Grafo de execução

```plano
limite: 5
devs: 1
justificativa: 24 tarefas; a medida, os passos do ambiente à parte, a ajuda, o Recomendado e o segundo passo da stack abrem em paralelo (cinco áreas sem arquivo em comum); o gargalo é a corrente passos do ambiente, passos do dev, fim, fio do instalar e portão (uma tarefa por etapa, porque cada uma lê o contrato da anterior); as mensagens do ambiente esperam os passos do ambiente (usam o mesmo texto), o kit sem stack espera o segundo passo que a propõe, o aviso do projeto antigo espera o kit sem stack e os passos do dev, e as outras ajudas esperam a classe da ajuda; as frases que sobraram (a varredura do ambiente e o título dos modelos, e depois as outras oito com "sobreposto") esperam o fim único e as mensagens do ambiente, e fecham antes do aviso do projeto antigo, que escreve o mesmo `passos.py`, e do portão da experiência, que mede o título; a documentação e o rascunho do CHANGELOG fecham depois do portão, o teste contra o nome de uma stack só depois de tudo o que ele lê, e o site e a conferência das telas na documentação por último, porque leem o que a documentação passou a citar

### T-2500 — A auditoria repetível [concluida]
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

### T-2501 — Os passos do ambiente à parte [concluida]
- refs: AC-2502
- depende: -
- escreve: instalador/passos_ambiente.py, tests/instalar-passos-ambiente.test.py
- possui: ContratoPassoAmbiente
- le: -
- contexto: a decisão D4 (o texto da letra a, com o GitHub e o GitLab, é o dela) e o desenho do fim nas Notas técnicas; ambiente.py:23-24 (o USO dos subcomandos); instalador/ambiente/local.py:26-30 (o AVISO de envio); instalador/ambiente/contrato.py (ARQ_REMOTO_CONFIRMADO, o arquivo do host confirmado); instalador/problemas.py:26 (NPX); instalador/destinos.py (o APARTE e os grupos); as regras da D8
- prova: ANTES, o ambiente à parte não traz passo no fim; DEPOIS, passos_do_ambiente(destinos, npx, remoto) devolve [] sem grupo aparte; com grupo aparte e sem servidor devolve o item "Levar o ambiente a um servidor (opcional)" com as letras a, b, c e d na ordem da D4, os três comandos com o NPX da versão, a frase de que enviar leva o ambiente para fora deste computador e o exemplo de endereço; a letra a traz o texto geral (privado, vazio, endereço que termina em .git), as linhas do GitHub e do GitLab e a dos nomes de botão que mudam; com o host em remoto devolve só as letras c e d, com o host dito; como_criar_o_repositorio(npx) devolve as linhas da letra a e dos três comandos seguintes, para o ambiente enviar usar; nenhum termo da lista fora de parênteses e nenhuma frase de mais de 25 palavras
- verifica: python3 tests/instalar-passos-ambiente.test.py
- executor: mecanico

### T-2502 — A ajuda em português [concluida]
- refs: AC-2507, AC-2513
- depende: -
- escreve: instalador/ajuda.py, tests/instalar-ajuda.test.py, tests/fixtures/instalar-ajuda.txt
- possui: ContratoAjuda
- le: -
- contexto: instalar.py:31-80 (EXEMPLOS e montar_parser: as opções e as frases de hoje); as decisões D8 e D9; instalar --help de hoje (72 linhas, 3 em inglês); tests/instalar-cli.test.py:259-262 e :837 (o que o teste já confere da ajuda); instalador/problemas.py:26 (NPX); tests/fixtures/igualdade (o molde de uma fixture); a classe AnalisadorPt é o que o atualizar, o remover e o problemas passam a usar na T-2513
- prova: ANTES, o instalar --help tem usage:, options: e show this help message and exit, e o erro de flag sai em inglês; DEPOIS, a classe AnalisadorPt (um ArgumentParser que monta a ajuda e o erro sem o formatador do argparse) devolve a ajuda com o uso, os exemplos, as opções por assunto e uma frase por opção, sem linha em inglês, em frases simples; o texto é igual ao da fixture (com a versão trocada), no 3.8 e no 3.12 porque o kit monta o texto sem o formatador do argparse; o valor fora da lista dá o erro em português com os valores aceitos e um exemplo e sai 2; --etapa e --runtimes dizem para que servem; um parser pequeno de teste, feito com a classe, mostra a ajuda e o erro no mesmo desenho (a prova de que os outros comandos podem usá-la)
- verifica: python3 tests/instalar-ajuda.test.py
- executor: pleno
- decidir: portabilidade: o texto da ajuda e a mensagem de erro do parser sem depender das frases do argparse, que mudam entre o Python 3.8 (optional arguments) e o 3.12 (options)

### T-2503 — Os passos do dev [concluida]
- refs: AC-2501, AC-2503
- depende: T-2501
- escreve: instalador/passos.py, tests/instalar-passos.test.py
- possui: ContratoPassos
- le: ContratoPassoAmbiente
- contexto: instalador/tela/instalacao.py:472-491 (agrupar_pendencias: a contagem do agente por tipo, que passa para cá) e :494-543 (o texto do "Falta você" de hoje; o "Sem resposta" em :516-520); instalador/git.py:205, :211 e :224 (as pendências "Sem resposta sobre versionar", sobre o ignore e do arquivo versionado, que ficam sem resposta quando o dev não diz onde fica o ambiente); instalador/pendencias.py:150-176 (as de modelo, opencode e módulo); instalador/passos_ambiente.py; as decisões D2, D3, D5, D7 e D8 e as Notas técnicas
- prova: ANTES, só as categorias git e trava chegam ao "Falta você", e os modelos e o npm install do OpenCode caem em "cuida do resto do roteiro"; DEPOIS, separar(pendencias, destinos, runtimes, npx, remoto) devolve a contagem do agente (documentos, arquivos, módulos, memória, resto) e os passos do dev na ordem commit, onde fica o ambiente, trava, modelos, npm install, ambiente: o do commit com o comando extraído da pendência, o de onde fica o ambiente (quando ficou sem resposta sobre versionar ou ignorar) com instalar, que pergunta só isso, o da trava sem resposta com instalar --trava sim, o dos modelos com instalar, o do npm com cd .opencode && npm install, e o do ambiente pelo passos_do_ambiente com o remoto recebido; o módulo e a memória são do agente; sem passo, a lista vem vazia; a função não lê disco nem imprime; os textos seguem a D8
- verifica: python3 tests/instalar-passos.test.py
- executor: pleno
- decidir: código não lido: as pendências que o git.py e o pendencias.py geram (categoria, texto e onde), para ligar cada uma ao passo certo sem pôr o texto de agente na tela do dev

### T-2504 — O Recomendado num Enter [concluida]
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

### T-2505 — O fim único [concluida]
- refs: AC-2500, AC-2501, AC-2502
- depende: T-2503
- escreve: instalador/tela/fim.py, tests/instalar-fim.test.py
- possui: ContratoFim
- le: ContratoPassos
- contexto: instalador/tela/instalacao.py:494-543 (fechamento_tela: o fio, o peso e a frase no terminal) e :285-318 (imprimir_resumo: o pipe); instalador/ui.py (trilho, passo_feito, peso, acento, envolver, plural, em_terminal, autor); instalador/passos.py; as decisões D1, D3, D7 e D8 e o desenho do fim nas Notas técnicas; o texto da frase para o agente, que não muda (instalacao.py:240-252: o `texto_frase` e o `frase` se mudam para o fim.py, e o --simular, instalar.py:648, passa a chamá-los de lá); o rodapé de hoje (instalacao.py:311) e o que o tests/instalar-saida.test.py confere dele (:256, :328, :398, :487, :582)
- prova: ANTES, o fim sai por dois códigos (o fio no terminal e a caixa em pipe); DEPOIS, imprimir_fim() imprime a linha do que foi feito, a contagem do agente por tipo com a linha da lista inteira (instalar --simular), o "Falta você" numerado com o comando em linha própria e a frase para o agente, e o rodapé de uma linha (a página do pacote, MIT e o titular do LICENSE), no terminal e em pipe, com o mesmo texto fora da cor e do fio; sem passo do dev diz "Não falta nada para você: o resto é do agente."; com passo por falta de resposta traz a linha de --recomendado; com --pelo-atualizar não traz a frase; o frase e o texto_frase moram no fim.py, e a frase sai igual ao texto de hoje; nenhuma frase de mais de 25 palavras
- verifica: python3 tests/instalar-fim.test.py && python3 tests/arquitetura.test.py
- executor: pleno
- decidir: pergunta: o pipe imprime o mesmo desenho do fio, sem o ◇ e o │ | imprime só as linhas do texto, com o número e a letra do passo como único recuo

### T-2506 — O fio do instalar usa o fim e fala português [concluida]
- refs: AC-2500, AC-2502, AC-2503, AC-2505, AC-2506, AC-2507, AC-2509
- depende: T-2502, T-2504, T-2505
- motivo_depende: a linha do OpenCode do Resumo repete a que a prévia do Recomendado (T-2504) escreve, e os dois jogos de texto têm de bater
- escreve: instalar.py, instalador/tela/instalacao.py, instalador/respostas.py, tests/instalar-saida.test.py, tests/instalar-cli.test.py
- possui: -
- le: ContratoFim, ContratoAjuda
- contexto: instalar.py:41-80 (o parser, que passa a vir do ajuda.py), :387-393 (FASES e os rótulos), :584-591 (_abrir_a_saida), :740-799 (_executar_tela e _executar: as duas chamadas do fim); instalador/tela/instalacao.py:285-318 e :494-543 (saem), :398-448 (resumo_tela e o resumo da linha de como trocar), :450-470 (valor_fase); instalador/tela/fim.py (a função imprimir_fim); instalador/ambiente/contrato.py (ARQ_REMOTO_CONFIRMADO: o instalar.py lê o host de <git-dir>/prumo/remoto-confirmado e o passa ao fim); tests/instalar-saida.test.py:236-300, :460-536 e :561-720 (as saídas congeladas do fim); tests/instalar-cli.test.py:259-262, :536-538 e :837; COMO-REPLICAR.md:20-25 (a leitura do --simular); instalador/respostas.py:76-77 (a ajuda da pergunta da trava, que diz `kit.json` solto: passa a "o registro das suas escolhas (kit.json)", pela D8); as decisões D1, D6, D7, D8, D9 e D15
- prova: ANTES, o instalar.py chama dois fins (fechamento_tela e imprimir_resumo) e o parser do argparse; DEPOIS, os dois caminhos chamam imprimir_fim, o parser vem do ajuda.py, o "Resumo" do Recomendado fecha com a linha de como trocar (na tela e nas flags) e traz a linha do OpenCode em português, as fases e os valores trocam de palavra (peças do kit, ignore do git, kit.json e N instâncias, core.hooksPath ganham o nome simples), o --simular lista a lista inteira como antes, fechamento_tela, imprimir_resumo e agrupar_pendencias saem, o frase e o texto_frase vão para o fim.py e o --simular (instalar.py:648) os chama de lá, o instalar.py fica entre 601 e 799 linhas e o instalacao.py com 600 ou menos, e o erro de flag sai em português com saída 2; a pergunta da trava diz "o registro das suas escolhas (kit.json)" e não `kit.json` solto (a meta do AC-2506 é 0 termo sem explicação, e o portão da T-2508 a mede); o instalar.py lê o host confirmado do ambiente (remoto) e o passa ao imprimir_fim, nos dois caminhos, de modo que quem roda o instalar de novo com o servidor ligado só vê as letras c e d
- verifica: python3 tests/instalar-saida.test.py && python3 tests/instalar-cli.test.py && python3 tests/instalar-fim.test.py && python3 tests/escolhas.test.py && python3 tests/atualizar-sem-escrita.test.py && python3 tests/arquitetura.test.py && sh tests/roteiro.test.sh && ! git grep -nF 'listar no kit.json' -- instalador/respostas.py
- executor: pleno
- decidir: pergunta: o Resumo sabe que o Recomendado foi usado pelo args["recomendado"] e pela marca que o _tela deixa nas respostas | pela comparação dos valores com RECOMENDADO_MODELO e RECOMENDADO_GIT

### T-2507 — O ambiente em linguagem simples [concluida]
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

### T-2508 — O portão da experiência [concluida]
- refs: AC-2500, AC-2501, AC-2502, AC-2503, AC-2504, AC-2506, AC-2509, AC-2510, AC-2513
- depende: T-2500, T-2504, T-2506, T-2507, T-2513, T-2519, T-2523
- motivo_depende: o portão mede o que as sete tarefas entregam (as telas do Recomendado, o fim, as mensagens do ambiente, as ajudas, o título do passo dos modelos, o alerta dos termos e a descrição dos opcionais) e sai vermelho se uma faltar
- escreve: tests/instalar-linguagem.test.py
- possui: -
- le: ContratoMedida, ContratoFim
- contexto: tests/instalar-auditoria/medir.py e driver.py (os cenários e os contadores); as Notas técnicas (os 11 cenários e os C5 a C8, os pares do mesmo fim, os cenários do estado do remoto e da máquina, e os jogos de runtimes); as decisões D4, D5, D7, D8, D11 e D13; a medida é a do AC-2506 (termos 0, frase de até 25 palavras) e a do AC-2504 (3 telas); instalador/git.py:205-224 e docs/DOCUMENTACAO.md:1923-1924 (onde o segundo dev liga a trava)
- prova: ANTES, nada confere a experiência de ponta a ponta; DEPOIS, o teste roda os cenários contra a árvore do kit, com --runtimes claude, opencode e os dois, e confere: o Recomendado com 3 telas, 0 termos sem explicação, nenhuma frase de mais de 25 palavras fora do --help, o "Falta você" com o passo certo em cada cenário (os quatro passos do ambiente no A3 e no B2, a trava no B2, os modelos e o npm install com o OpenCode), o mesmo fim nos três pares, a ajuda dos seis comandos sem linha em inglês, os 6 cancelamentos por pty (saída 130 e a pasta intacta) e a continuação do Recomendado (o instalar seguinte pergunta e grava os modelos); e os cenários do estado do remoto e da máquina: o atalho spec sem o item do ambiente, o à parte com o servidor já ligado (só as letras c e d, com o host), a segunda máquina depois do ambiente clonar (sem o passo de criar o repositório) e o segundo dev no junto, que liga a trava no próprio clone (com o passo da trava quando o clone ainda não a tem e sem ele quando já tem); leva menos de 90 s
- verifica: python3 tests/instalar-linguagem.test.py
- executor: pleno
- decidir: código não lido: o driver pty e a medida de tests/instalar-auditoria (a T-2500) e o estado do remoto que o instalar.py lê, para armar cada cenário do estado do remoto e da máquina sem ligar servidor de verdade

### T-2509 — A documentação do instalador e do ambiente [concluida]
- refs: AC-2512
- depende: T-2508, T-2514
- motivo_depende: a documentação descreve o texto que o portão da experiência já conferiu (T-2508) e o que o kit instala sem servidor de stack (T-2514), e não o que ainda pode mudar
- escreve: docs/DOCUMENTACAO.md, tests/doc-ambiente.test.py
- possui: -
- le: -
- contexto: docs/DOCUMENTACAO.md:49-53 e :2250-2251 (o que o texto diz da stack: as frases da seção "Os textos da documentação sem stack" das Notas técnicas), :1713-1760 (16B.2, o contrato da linha de comando), :1805-1911 (16B.3, a abertura, as perguntas e o fim; o fim citado em :1860) e :1912-1937 (16B.4, as perguntas do terminal), o manifesto (:1608-1650: a chave nova `lacunas_aposentadas`, que guarda o marcador, os arquivos onde procurá-lo, o nome da entrada e a frase do aviso), as categorias das pendências (:2106-2110: ganha `servidor`, o marcador de servidor que nunca foi preenchido) e o relatório do `atualizar` (o rótulo `servidor`, ao lado do `ajuste`, onde o kit só avisa e não mexe no arquivo do dev), e o quadro dos atalhos do ambiente (:393-398, com a linha do `aparte`: ela tem de bater com o item "Levar o ambiente a um servidor" da D4, e só muda se divergir; a guarda não a tocou), o título "O repositório à parte" e o `prumo ambiente` (a partir da linha 431): só estas seções e fora das linhas 435-436 (o parágrafo "Ligar o servidor"), 964, 987 e 997-1053, que são da guarda (git diff -U0 86a1eac HEAD -- docs/DOCUMENTACAO.md | grep '^@@'); tests/doc-ambiente.test.py (o molde dos casos); as decisões D1 a D11, D16, D17 e D20 e as Notas técnicas; começa só com o docs/DOCUMENTACAO.md sem diff pendente de outra sessão (git diff --quiet -- docs/DOCUMENTACAO.md)
- prova: ANTES, a documentação diz que o fim lista só o commit do .gitignore e a decisão para depois, que o Recomendado tem 6 telas e que o kit nasceu e foi provado em Laravel + Quasar, com duas peças só do Laravel (linhas 49-53 e 2250-2251); DEPOIS, as seções dizem o fim em três blocos, o que é do dev e o que é do agente, os passos do ambiente à parte, o Recomendado em 3 telas com os modelos do OpenCode no fim, o --sem-perguntas sem padrões, a ajuda de todos os comandos em português, o kit que serve a qualquer stack (o agente propõe o que ela pede no segundo passo e só grava o que o dev aceitar) e a frase do limite da trava (D20); o fim e o enviar sem servidor aparecem em blocos cercados com a etiqueta tela, com o texto real que a T-2508 conferiu; o tests/doc-ambiente.test.py ganha os casos dessas frases e dos blocos; a chave `lacunas_aposentadas`, a categoria `servidor` e o rótulo `servidor` do relatório do `atualizar` estão ditos; o quadro dos atalhos (:393) segue inteiro e diz do `aparte` o mesmo que a D4; nenhuma linha fora das seções muda
- verifica: python3 tests/doc-ambiente.test.py && python3 tests/doc-comandos.test.py && python3 tests/doc-rede.test.py && for s in 'O prumo serve a qualquer stack: ele não depende de uma linguagem nem de um framework.' 'No segundo passo da instalação, o agente lê o seu projeto e propõe o que a sua stack pede.' 'Ele propõe os caminhos, os comandos de teste e de lint, as convenções e os servidores MCP, um de cada vez.' 'Servidor MCP roda um programa na sua máquina, e por isso o agente só grava o que você aceitar.' 'A trava de comandos ainda traz os que apagam o banco no Laravel, e não os de outras stacks.'; do git grep -qF "$s" -- docs/DOCUMENTACAO.md || exit 1; done && ! (git grep -nE 'Laravel|Quasar|artisan|laravel-boost' -- docs/DOCUMENTACAO.md | grep -v 'A trava de comandos ainda traz') && git grep -qF '| Atalho | Destinos | Entra nos commits | A equipe vê | Frentes com outro dev |' -- docs/DOCUMENTACAO.md && python3 -c 'import re; t = re.sub(r"\s+", " ", open("docs/DOCUMENTACAO.md", encoding="utf-8").read()); assert "\x60lacunas_aposentadas\x60" in t and "\x60atualização\x60, \x60servidor\x60" in t and "o rótulo \x60servidor\x60" in t'
- executor: mecanico

### T-2510 — O rascunho do CHANGELOG da 1.7.0 [concluida]
- refs: AC-2511
- depende: T-2508, T-2514, T-2515
- motivo_depende: o rascunho conta o que o dev vê, e isso só está fechado depois do portão da experiência e da troca da stack (T-2514 e T-2515)
- escreve: docs/plans/201226-instalador-sem-duvida/changelog-1.7.0.md
- possui: -
- le: -
- contexto: git log v1.6.2..86a1eac (67 commits) e os planos docs/plans/141226-2-ambiente-f1-escolha-por-grupo.md e docs/plans/151226-ambiente-f2-repositorio-a-parte.md (uma entrada por mudança que as histórias de cada plano listam, com a "Mudança de comportamento" que elas dizem); este plano (as histórias AC-2500 a AC-2519, uma entrada por história que o dev vê); o formato das entradas é o do CHANGELOG.md na v1.6.2 (git show 86a1eac:CHANGELOG.md, linhas 1-40): negrito no título, o que muda, "Mudança de comportamento" quando houver, e o plano entre parênteses; o CHANGELOG.md real não se toca
- prova: ANTES, a 1.7.0 não tem entrada nenhuma no CHANGELOG, e o ## Não lançado do desenv só traz a guarda; DEPOIS, o rascunho abre com "## v1.7.0" e traz uma entrada por mudança que o dev vê, das duas fases do ambiente (141226-2 e 151226) e deste plano, cada uma com a mudança de comportamento dita e o plano entre parênteses, e a linha da troca da stack: o prumo não instala servidor de stack, o agente propõe o que a stack pede no segundo passo, e quem já tinha segue com o seu, para o dono aprovar
- verifica: grep -q '^## v1.7.0' docs/plans/201226-instalador-sem-duvida/changelog-1.7.0.md && grep -q '141226-2' docs/plans/201226-instalador-sem-duvida/changelog-1.7.0.md && grep -q '151226' docs/plans/201226-instalador-sem-duvida/changelog-1.7.0.md && grep -q '201226' docs/plans/201226-instalador-sem-duvida/changelog-1.7.0.md && grep -qi 'segundo passo' docs/plans/201226-instalador-sem-duvida/changelog-1.7.0.md
- executor: mecanico

### T-2511 — O site e a documentação mostram a saída real [concluida]
- refs: AC-2512
- depende: T-2500, T-2506, T-2509, T-2516
- motivo_depende: o bloco do site e o doc-telas leem a saída final do instalador (T-2506) e os blocos tela que a documentação ganha (T-2509); sem eles o doc-telas sairia vermelho com a frase velha que a T-2509 tira; o site é escrito também pela T-2516 (as linhas 449 e 536), e a T-2511 vem depois
- escreve: manutencao/gerar-demonstracoes.py, tests/gerar-demonstracoes.test.py, docs/site/index.html, docs/site/img/instalador.png, tests/doc-telas.test.py, tests/fixtures/frases-aposentadas.txt
- possui: -
- le: ContratoMedida
- contexto: a decisão D17; manutencao/gerar-demonstracoes.py:32-60 (rodar e projeto), :172 (CENARIOS) e :188-222 (main e o --conferir); docs/site/index.html:453-486 (o bloco à mão e a legenda: só estas linhas, porque a guarda tocou as 435 e 533); manutencao/gerar-instalador-png.py (a imagem sai do bloco do site; precisa de Chrome, que há em /usr/bin/google-chrome); tests/gerar-demonstracoes.test.py (o molde dos casos); tests/site.test.sh; tests/instalar-auditoria/medir.py (os cenários de que o doc-telas confere as linhas); o PRUMO_CLAUDE falso (instalador/acoes.py:71-76)
- prova: ANTES, o bloco do instalador do site é texto à mão com "26 pendências" na legenda, e nada confere o README nem a documentação; DEPOIS, CENARIOS ganha instalador (roda instalar.py --simular --recomendado num projeto descartável com o PRUMO_CLAUDE falso; a saída passa pela lista fechada de trocas da D17, num lugar só: versão do pacote vira @V, Python e Node viram Python X.Y e Node X, a duração vira N s, a pasta vira <projeto> e o titular vira <titular>), o pre vira data-demo="instalador" e mantém o data-term, a legenda não leva número escrito à mão, e a imagem é regerada com gerar-instalador-png.py; o --conferir sai 1 quando o bloco diverge (mutação) e dá a mesma saída em duas corridas seguidas; tests/doc-telas.test.py confere que cada linha dos blocos tela do README, da DOCUMENTACAO, do LEIA-ME, do COMO-REPLICAR e do ATUALIZAR sai na saída real de um cenário depois das mesmas trocas, e que nenhuma frase de frases-aposentadas.txt (pronto num Enter, decidir o que ficou para depois, o sobreposto não tem remoto, 26 pendências e as que esta tarefa achar) aparece nesses arquivos nem no site; a mutação de cada um é reprovada, e cada uma das cinco trocas tem a sua (o valor de verdade sem trocar reprova, o trocado passa); o --conferir dá o mesmo resultado no Python 3.8 e no 3.12
- verifica: python3 manutencao/gerar-demonstracoes.py --conferir && python3 tests/gerar-demonstracoes.test.py && sh tests/site.test.sh && python3 tests/doc-telas.test.py
- executor: pleno
- decidir: pergunta: a lista de trocas mora em manutencao/gerar-demonstracoes.py e o doc-telas a importa | mora num módulo próprio em manutencao/, que os dois importam
- justificativa_pleno: o gerador, o doc-telas, a lista de trocas e as mutações de cada troca formam um desenho só, e o site, a imagem e a lista de frases aposentadas são o que ele grava; separar a repetição em outra tarefa deixaria duas tarefas a mexer no mesmo contrato de normalização

### T-2512 — O segundo passo propõe o que a stack pede [concluida]
- refs: AC-2515
- depende: -
- escreve: COMO-REPLICAR.md, tests/roteiro.test.sh
- possui: -
- le: -
- contexto: as decisões D16, D18 e D20 (o passo não fala da lista de guarda: é da F2); COMO-REPLICAR.md:101-123 (o passo 1: o `find` que só procura `artisan`, `composer.json`, `package.json` e `quasar.conf*`, e a tabela "O que descobrir | Onde olhar" com `config/database.php`, `routes/api.php`, `phpunit.xml` e `*.blade.php`), :227-230 (o passo 3: `routes/api.php`, `app/Models/*.php` com `$table` e `$fillable`, `config/database.php`), :281-352 (o passo 6) e :338 (a linha do `pleno`, que passa a remeter ao passo novo); as linhas 332-333 não se tocam aqui: são da T-2514, no mesmo commit do `maquina.json` e dos modelos, para reverter uma tarefa não deixar o roteiro e o modelo discordando; tests/roteiro.test.sh (o que extrai do roteiro, a regra do consentimento e a mutação por `ROTEIRO_DOC`); o formato do servidor no `opencode.json` (`mcp.<nome>` com `type: "local"` e `command`, e as duas permissões, D18) e no `.mcp.json` (`mcpServers.<nome>` com `type`, `command` e `args`, `pecas/mcp/mcp.json`)
- prova: ANTES, o `find` do passo 1 só procura `artisan`, `composer.json`, `package.json` e `quasar.conf*`, a tabela e o passo 3 citam `config/database.php`, `routes/api.php`, `phpunit.xml`, `*.blade.php` e `app/Models/*.php`, e nenhum passo propõe servidor MCP ao dev; DEPOIS, o `find` procura o manifesto de vários ecossistemas (cada linha do comando com pelo menos dois: `package.json`, `composer.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`, `Gemfile`, `pom.xml`) e a tabela diz onde olhar sem nome de stack ("o arquivo de configuração do banco onde a busca achar", "os arquivos de rota", "o runner que o manifesto declara"); o passo 3 diz "as rotas e os models ou o schema do projeto" sem arquivo de uma stack só; entra o passo 6B, "Propor o que a stack pede", que manda: (a) descobrir pelo que o projeto tem (as dependências de desenvolvimento, a documentação da stack e o `.mcp.json` que já existir) que servidor MCP a stack oferece; (b) propor cada um ao dev, um de cada vez, em frase de até 25 palavras: o que faz, o que roda na máquina (o comando que vai ao `.mcp.json`) e de onde vem (o pacote e quem o publica); (c) gravar só com o sim, no `.mcp.json` (Claude Code) e, no Claude Code, acrescentando `mcp__<servidor>` à linha `tools:` do `.claude/agents/pleno.md`; no `opencode.json` (OpenCode), o `mcp.<nome>` e as duas permissões (`permission` no nível de cima negando `<nome>*`, e `agent.pleno.permission` permitindo), para que só o `pleno` alcance o servidor nos dois runtimes (D18); a proposta ao dev diz quais agentes o recebem; (d) não gravar em `enabledMcpjsonServers` (D18); (e) sem o sim, ou sem resposta, não gravar e anotar no `AMBIENTE-IA.md`; o passo diz também que o mesmo vale para o que o passo 1 achou de caminhos, comandos de teste e de lint e convenções (propor e gravar com o sim); a linha :338 remete ao passo 6B; nenhuma frase de mais de 25 palavras; o `tests/roteiro.test.sh` ganha o caso do passo novo e da frase "só grava com o sim", e o caso de que o passo 6B cita o `mcp.<nome>`, a `permission` e o `agent.pleno` do OpenCode, e a mutação (a frase tirada) fica vermelha
- verifica: sh tests/roteiro.test.sh && sh tests/portabilidade.test.sh && python3 tests/doc-comandos.test.py && ! git grep -nE 'artisan|[Ll]aravel|[Qq]uasar|phpunit|[Bb]lade|routes/api\.php|config/database\.php|app/Models|fillable' -- COMO-REPLICAR.md
- executor: pleno
- decidir: código não lido: o tests/roteiro.test.sh (o que ele extrai do COMO-REPLICAR.md e a regra do consentimento) e os passos 1, 3 e 6, para reescrever a descoberta sem nome de stack e pôr o passo 6B sem quebrar as chamadas do `instalar` que o teste extrai

### T-2513 — A ajuda dos outros comandos em português [concluida]
- refs: AC-2513
- depende: T-2502, T-2507
- motivo_depende: usa a classe AnalisadorPt da T-2502 e muda o bin/prumo.test.mjs depois da T-2507, que também o escreve
- escreve: atualizar.py, remover.py, problemas.py, tests/atualizar.test.py, tests/atualizar-caracterizacao.test.py, tests/remover.test.py, tests/problemas.test.py, tests/versao.test.py, bin/prumo.test.mjs
- possui: -
- le: ContratoAjuda
- contexto: instalador/ajuda.py (a classe AnalisadorPt); atualizar.py:198-213 (ler_argumentos), remover.py:311-322 (main) e problemas.py:21-31 (main): cada um troca o argparse.ArgumentParser pela AnalisadorPt e deixa as opções e as frases como estão, salvo a regra da D8; bin/prumo.test.mjs:135 e :141 (usage: prumo atualizar e usage: prumo remover, que passam a uso:); tests/atualizar-caracterizacao.test.py:801 (a linha "a ajuda e a flag invalida", que congela usage:) e tests/atualizar.test.py:1360 (o help do atualizar); tests/versao.test.py:84-86 (confere que o `atualizar --help` começa por `usage: prumo atualizar` e traz a palavra "peça": a ajuda em português troca as duas, e o teste passa a conferir o `uso:` e a palavra nova); a decisão D9; só a ajuda e o erro de uso mudam, e nenhuma outra saída do atualizar e do remover
- prova: ANTES, atualizar --help, remover --help e problemas --help saem com usage:, options: e show this help message and exit; DEPOIS, os três saem em português, pelo mesmo desenho do instalar --help, com o uso, as opções e uma frase por opção, e a flag desconhecida dá o erro em português com o conserto e sai 2; o resto da saída do atualizar e do remover é a de antes (a caracterização congelada passa, salvo a linha da ajuda, que muda de usage: para uso:); o texto é igual no 3.8 e no 3.12
- verifica: python3 tests/atualizar.test.py && python3 tests/atualizar-caracterizacao.test.py && python3 tests/remover.test.py && python3 tests/problemas.test.py && python3 tests/versao.test.py && node bin/prumo.test.mjs && python3 tests/instalar-ajuda.test.py
- executor: mecanico

### T-2514 — O kit sem stack [concluida]
- refs: AC-2514
- depende: T-2512
- escreve: pecas/mcp/mcp.json, pecas/mcp/opencode.json, manutencao/agentes/frontmatter/claude/pleno.yml, manutencao/agentes/pleno.md, pecas/claude/agents/pleno.md, pecas/claude/settings.local.json, maquina.json, COMO-REPLICAR.md, ATUALIZAR.md, pecas/spec/analyze/SKILL.md, pecas/hooks/spec-acompanha, pecas/scripts/verificar-entrega.sh, tests/instalacao.test.sh, tests/instalar-pendencias.test.py, tests/modelos.test.py
- possui: -
- le: -
- contexto: as decisões D16 (parte 2), D18 e D19; as 13 linhas de hoje (git grep -n 'laravel-boost\|ARTISAN' -- pecas maquina.json COMO-REPLICAR.md manutencao); pecas/mcp/mcp.json:2-7 (o `_comentario`, que perde a frase da lacuna, e o servidor) e pecas/mcp/opencode.json:15-20 (o bloco `mcp` inteiro sai); pecas/claude/settings.local.json:11; manutencao/agentes/frontmatter/claude/pleno.yml:7 (a linha fica `Read, Edit, Write, Grep, Glob, Bash, Agent, Skill, WebFetch, mcp__context7`) e manutencao/agentes/pleno.md:24 (a frase "Os MCPs da lista `tools:` são os do template..." passa a dizer que a lista traz o `context7` e os servidores que o dev aceitou no segundo passo; o `pecas/claude/agents/pleno.md` sai do `gerar-agentes.py`, e o `pleno` do OpenCode não tem a frase nem a linha); maquina.json:628 e :635 (as duas lacunas, só estas duas linhas, porque a guarda tocou a 210: o `.mcp.json` fica com `lacunas: []` e o `opencode.json` com os dois marcadores de modelo); COMO-REPLICAR.md:332-333 (sai só a lacuna das duas linhas); pecas/spec/analyze/SKILL.md:40 (sai "num projeto Laravel", e o "Em PHP, `<DECLARACAO_SEM_TABELA>` é ..." vira a regra sem exemplo: a expressão que acha, na linguagem do projeto, a declaração de interface, trait, enum ou classe abstrata, que o agente escreve e confere com `grep -E` num arquivo do projeto) e :336 ("laravel-boost `database-schema`, `tinker`, cliente SQL" vira "o cliente SQL, o console do framework ou o servidor MCP da stack, se o dev o aceitou"); ATUALIZAR.md:64 ("pode ser Quasar ou Blade" vira "pode ser um framework de front ou outro") e :318 (o "Em PHP: `grep -qE '^(abstract class|interface|trait|enum) '...`" vira o mesmo `grep -qE '<DECLARACAO_SEM_TABELA>'`, com a expressão que o projeto já usa na checagem 1); pecas/hooks/spec-acompanha:44-51 (as oito linhas de exemplo são de uma stack só e viram a forma com marcadores, como `"<pasta dos models>/|spec/produto.md|entidades|A"`); pecas/scripts/verificar-entrega.sh:73 e :77 (D19: `php`, `py`, `rb`); tests/instalacao.test.sh:99-103 (só em volta da :101, onde o `sed` da lacuna vira a conferência da D19: os dois projetos têm `artisan`, e nenhum servidor de stack entra); tests/instalar-pendencias.test.py:55 e tests/modelos.test.py:132 e :200 (as fixtures com a lacuna e o `laravel-boost` passam a usar um marcador e um servidor de exemplo sem nome de stack; o `modelos.test.py` ganha o caso do `opencode.json` novo sem o bloco `mcp`)
- prova: ANTES, o mcp.json, o opencode.json, o pleno e o settings.local.json trazem laravel-boost, o maquina.json e o COMO-REPLICAR.md mandam preencher <CAMINHO_ABSOLUTO_ARTISAN>, e a skill de análise, o ATUALIZAR.md, o spec-acompanha e o verificar-entrega.sh dão exemplo de uma stack só; DEPOIS, o `.mcp.json` novo tem só o `chrome-devtools-mcp` e o `context7`, o `opencode.json` novo não tem o bloco `mcp`, o `pleno` do Claude Code lista só as ferramentas gerais e o `mcp__context7`, o `settings.local.json` habilita só os dois servidores gerais, o `maquina.json` não declara lacuna de servidor, os cinco arquivos de texto citados não trazem nome de stack nem exemplo de uma só (o `git grep` do verifica dá 0); o `tests/instalacao.test.sh` confere a instalação num projeto com `artisan`, e o projeto da 1.6.x que segue com o servidor é da T-2518
- verifica: python3 manutencao/gerar-agentes.py --verificar && python3 tests/agentes.test.py && sh tests/instalacao.test.sh && python3 tests/instalar-pendencias.test.py && python3 tests/modelos.test.py && sh tests/roteiro.test.sh && python3 tests/manifesto.test.py && python3 tests/skill-spec.test.py && python3 tests/instalar-copias.test.py && ! git grep -niE 'laravel|artisan|boost' -- pecas/mcp pecas/claude/agents pecas/claude/settings.local.json manutencao/agentes pecas/spec pecas/hooks COMO-REPLICAR.md ATUALIZAR.md
- executor: mecanico

### T-2515 — O projeto antigo que guardou o marcador recebe o aviso [concluida]
- refs: AC-2516
- depende: T-2503, T-2513, T-2514, T-2519
- motivo_depende: o passo entra no `passos.py` que a T-2503 escreve e a T-2519 acerta (as duas não o escrevem ao mesmo tempo), o `atualizar.py` é também da T-2513, e o marcador só sai da lista de lacunas depois da T-2514
- escreve: maquina.json, instalador/pendencias.py, instalador/passos.py, atualizar.py, tests/instalar-pendencias.test.py
- possui: ContratoLacunaAposentada
- le: -
- contexto: a decisão D16 (parte 4); maquina.json:628 e :635 (que a T-2514 esvaziou) e o fim do arquivo, perto da chave `aposentadas` (a chave nova entra ali, longe da linha 210 que a guarda tocou); instalador/pendencias.py:96-116 (_lacuna: só vale para marcador declarado) e :150-165 (a pendência por lacuna); instalador/passos.py (a ordem dos passos do dev, que a T-2503 escreve); atualizar.py:485-505 (fechar_relatorio): conferir por onde o `atualizar` lista as pendências e pôr o aviso por lá também; tests/manifesto.test.py (só leitura: o molde de como o teste lê o `maquina.json`; a conferência de que, fora da chave nova, o `maquina.json` não cita o nome, vai no `tests/instalar-pendencias.test.py`); tests/instalar-passos.test.py (só leitura: como o passo do dev é conferido)
- prova: ANTES (depois da T-2514), um projeto da 1.6.x que ficou com `<CAMINHO_ABSOLUTO_ARTISAN>` sem preencher não recebe aviso nenhum, porque o marcador saiu das lacunas declaradas; DEPOIS, o `maquina.json` ganha a chave `lacunas_aposentadas` (o marcador, os arquivos onde procurá-lo, o nome da entrada e a frase), e o `instalar` e o `atualizar` põem no "Falta você" um passo com a frase "O `.mcp.json` ainda tem o servidor `laravel-boost` com o marcador `<CAMINHO_ABSOLUTO_ARTISAN>`, que nunca foi preenchido: apague a entrada ou ponha o caminho certo." (o arquivo no lugar do `.mcp.json`); o arquivo do projeto fica igual antes e depois; o projeto com o servidor preenchido e o projeto novo não recebem nada; fora dessa chave o `maquina.json` não cita o nome, e nenhum arquivo do instalador o cita; nenhuma frase de mais de 25 palavras
- verifica: python3 tests/instalar-pendencias.test.py && python3 tests/instalar-passos.test.py && python3 tests/atualizar.test.py && python3 tests/manifesto.test.py && python3 tests/arquitetura.test.py && ! git grep -niE 'laravel|artisan' -- instalador instalar.py atualizar.py
- executor: pleno
- decidir: código não lido: por onde o atualizar lista as pendências (atualizar.py:485-505) e como o manifesto é lido (instalador/nucleo), para a chave nova chegar ao "Falta você" do instalar e ao relatório do atualizar por um código só

### T-2516 — A porta de entrada serve a qualquer stack [concluida]
- refs: AC-2518
- depende: T-2514
- motivo_depende: a porta de entrada descreve o que o kit instala sem servidor de stack, e não o que ainda pode mudar
- escreve: README.md, docs/LEIA-ME.md, docs/site/index.html
- possui: -
- le: -
- contexto: a decisão D20 e as cinco frases da seção "Os textos da documentação sem stack" das Notas técnicas; README.md:78 e :229-234; docs/LEIA-ME.md:10-11 (as linhas 35 e 46 ficam: são da manutenção do kit); docs/site/index.html:449 e :536, só estas duas linhas (o bloco 453-486 é da T-2511, que vem depois; o commit da 536 sobe com `git am -C1`, D12); o limite da trava vai numa linha só, igual nos três arquivos
- prova: ANTES, o README, o LEIA-ME e o site dizem que o kit nasceu, foi calibrado ou foi provado em Laravel + Quasar, e a pergunta do README e do site cita a stack; DEPOIS, eles dizem que o prumo serve a qualquer stack, que o agente propõe o que a stack pede no segundo passo e que só grava o que o dev aceitar, a pergunta vira "O prumo serve para a minha stack?", e a frase do limite da trava (D20) aparece numa linha só nos três; nenhuma frase de mais de 25 palavras; o resto dos arquivos não muda
- verifica: ! git grep -niE 'Laravel \+ Quasar|calibrado para laravel|nasceu em laravel|nasceu e foi testado' -- README.md docs/LEIA-ME.md docs/site/index.html && test "$(git grep -l 'ainda traz os que apagam o banco no Laravel, e não os de outras stacks' -- README.md docs/LEIA-ME.md docs/site/index.html | wc -l)" -eq 3 && sh tests/site.test.sh && python3 tests/doc-comandos.test.py && for f in README.md docs/site/index.html; do for s in 'O prumo serve a qualquer stack: ele não depende de uma linguagem nem de um framework.' 'No segundo passo da instalação, o agente lê o seu projeto e propõe o que a sua stack pede.' 'Ele propõe os caminhos, os comandos de teste e de lint, as convenções e os servidores MCP, um de cada vez.' 'Servidor MCP roda um programa na sua máquina, e por isso o agente só grava o que você aceitar.'; do git grep -qF "$s" -- "$f" || exit 1; done; done && git grep -qF 'O prumo serve a qualquer stack: ele não depende de uma linguagem nem de um framework.' -- docs/LEIA-ME.md
- executor: mecanico

### T-2517 — O teste contra o nome de uma stack só [concluida]
- refs: AC-2519
- depende: T-2509, T-2514, T-2515, T-2516, T-2518
- motivo_depende: o teste lê o que as tarefas da stack deixam limpo, e sairia vermelho antes delas
- escreve: tests/sem-stack.test.py
- possui: -
- le: -
- contexto: a decisão D19 (o escopo, a lista fechada, as exclusões com o motivo e a mutação) e a D20 (a frase do limite da trava); maquina.json (`pecas` e `instancias`: o que o instalador copia; a chave `lacunas_aposentadas`, da T-2515, que o teste lê pela chave); tests/manifesto.test.py (o molde de um teste que lê o `maquina.json`); tests/instalacao.test.sh (como instalar o kit num projeto de fixture com `artisan`); testar.sh:62 (acha todo `*.test.py`)
- prova: ANTES, nada reprova o nome de uma stack só no que o kit instala ou ensina: a contagem provisória de 20/12/2026, com a lista da D19, dá 41 linhas em 13 arquivos; DEPOIS, o teste monta o escopo, tira as exclusões e reprova a linha que cita um termo da lista; instala o kit num projeto com `artisan` e `composer.json`, com `--runtimes claude`, `--runtimes opencode` e os dois, e confere que nenhum servidor fora do `chrome-devtools-mcp` e do `context7` fica nos quatro lugares; as mutações reprovam (o `laravel-boost` de volta em `pecas/mcp/mcp.json`; o termo numa linha do `COMO-REPLICAR.md`; o termo no `maquina.json` fora da chave `lacunas_aposentadas`; a frase do limite com um termo a mais) e as outras passam (o termo num arquivo excluído; o termo dentro da chave `lacunas_aposentadas`; a frase do limite como está); o teste leva menos de 30 s
- verifica: python3 tests/sem-stack.test.py
- executor: pleno
- decidir: código não lido: o maquina.json (a lista do que o instalador copia) e o molde de tests/manifesto.test.py, para montar o escopo sem varrer o repositório inteiro e sem pegar o que as exclusões do contexto tiram
### T-2518 — O projeto da 1.6.x segue com o que tinha [concluida]
- refs: AC-2517
- depende: T-2514
- motivo_depende: a prova é de que a troca dos modelos (T-2514) não mexe no projeto já instalado
- escreve: tests/atualizar-stack-herdada.test.py
- possui: -
- le: -
- contexto: a decisão D16 (parte 4); tests/atualizar.test.py (só leitura: como se monta um projeto instalado e se roda o `atualizar`); maquina.json:401 em diante (as instâncias) e :503 e :524 (o `settings.local.json` e o `pleno.md`); o que a 1.6.x gravava nos quatro lugares (`git show v1.6.2:pecas/mcp/mcp.json`, `:pecas/mcp/opencode.json`, `:pecas/claude/agents/pleno.md` e `:pecas/claude/settings.local.json`, com o caminho do servidor preenchido)
- prova: ANTES, nada prova que o `atualizar` deixa em paz o servidor que o agente ligou num projeto da 1.6.x; DEPOIS, o teste monta o projeto com o `laravel-boost` ligado nos quatro lugares, escritos como a 1.6.x os deixava e com o caminho preenchido, roda o `atualizar` do kit novo com `--runtimes claude`, `--runtimes opencode` e os dois, e confere que os quatro arquivos ficam iguais, byte por byte, e que o `pleno` do Claude Code segue com a ferramenta do servidor; a mutação (um byte a mais num dos quatro) é vista pelo teste
- verifica: python3 tests/atualizar-stack-herdada.test.py
- executor: pleno
- decidir: código não lido: o tests/atualizar.test.py (como ele monta um projeto instalado e roda o atualizar), para o projeto da 1.6.x ser o que a instalação antiga deixava nos quatro lugares, sem copiar o kit antigo inteiro

### T-2519 — As frases que sobraram: "sobreposto" na varredura e o título dos modelos [concluida]
- refs: AC-2506
- depende: T-2505, T-2507
- motivo_depende: a T-2507 troca "sobreposto" nas outras mensagens do ambiente, e esta fecha as três da varredura com a mesma palavra; o fim da T-2505 imprime o título do passo dos modelos, e o `tests/instalar-fim.test.py` dela cita o começo desse título
- escreve: instalador/ambiente/varredura.py, instalador/passos.py, tests/ambiente-sobreposto.test.py, tests/ambiente-varredura.test.py, tests/instalar-passos.test.py
- possui: -
- le: -
- contexto: instalador/ambiente/varredura.py:297, :306 e :323 (as três recusas que dizem "sobreposto" ao dev; a docstring e os comentários ficam); tests/ambiente-sobreposto.test.py:193 (confere "não pode entrar no sobreposto"); instalador/passos.py:37 (T_MODELOS) e :126-128 (o título sai com "(OpenCode)" só quando todo modelo sem resposta é do OpenCode, e sem ele, com os dois assistentes, o título ainda diz "o OpenCode não tem modelo recomendado"); tests/instalar-passos.test.py:181 e :187 (os dois títulos congelados); tests/instalar-fim.test.py:202-204 e :338-350 (só leitura: citam só o começo do título); a tabela dos textos do ambiente nas Notas técnicas (a troca de "sobreposto" é a da D8); as decisões D4 e D8
- prova: ANTES, `prumo ambiente` recusa com "não pode entrar no sobreposto", "neste sobreposto" e "não pode sair do sobreposto", palavra que a D8 manda trocar, e o passo dos modelos, quando faltam modelos do Claude Code e do OpenCode, sai com o título "Escolher os modelos que ficaram sem resposta: o OpenCode não tem modelo recomendado", que diz só do OpenCode; DEPOIS, as três recusas dizem "o repositório do ambiente", e o título do passo diz de qual assistente faltam os modelos (só do OpenCode, só do Claude Code ou dos dois) e só explica o OpenCode quando ele é um deles; os testes conferem cada título e cada recusa, e os outros testes do ambiente e do "Falta você" seguem verdes
- verifica: python3 tests/ambiente-sobreposto.test.py && python3 tests/ambiente-varredura.test.py && python3 tests/instalar-passos.test.py && python3 tests/instalar-fim.test.py && python3 tests/instalar-pendencias.test.py && ! git grep -nE 'print\(f?"recusado:.*sobreposto' -- instalador/ambiente/varredura.py
- executor: pleno
- decidir: pergunta: o título do passo dos modelos nomeia o assistente de cada modelo que falta e explica o OpenCode só quando ele entra | o título fica genérico, sem nomear o assistente, e a explicação do OpenCode vai numa linha de apoio do passo

### T-2520 — As outras mensagens que ainda dizem "sobreposto" [concluida]
- refs: AC-2506
- depende: T-2519
- motivo_depende: o `verifica` varre o `instalador/` inteiro atrás da palavra e só passa depois que a T-2519 tira as três recusas da varredura
- escreve: instalador/tela/escolhas.py, instalador/remocao.py, tests/escolhas.test.py, tests/atualizar-ambiente.test.py, tests/atualizar-sem-escrita.test.py
- possui: -
- le: -
- contexto: a D8 (sobreposto vira "o repositório do ambiente"); instalador/tela/escolhas.py:130, :133, :136 e :140 (a prévia da troca de lugar do ambiente), :185 ("o sobreposto não foi acertado"), :198 ("o sobreposto ... não foi regravado") e :201 ("info/exclude do sobreposto regravados"); instalador/remocao.py:119 ("sobreposto desligado, sem apagar") e :504 ("a ligação ao sobreposto; o sobreposto fica"); os testes que congelam as frases: tests/escolhas.test.py:287, :309, :321 e :346, tests/atualizar-ambiente.test.py:146 e tests/atualizar-sem-escrita.test.py:230; só o texto que o dev vê muda, e nenhum nome de função, de variável ou de arquivo (o módulo `sobreposto.py` e os comentários ficam)
- prova: ANTES, o `atualizar`, o `remover` e a prévia da troca de lugar do ambiente dizem "sobreposto" ao dev em oito frases fora da varredura; DEPOIS, as oito dizem "o repositório do ambiente", e os cinco pontos dos três testes conferem a frase nova; nenhuma outra mensagem do `atualizar` e do `remover` muda (o Fora de escopo segue como está: esta tarefa só troca o termo que a D8 renomeia, para a classe fechar inteira)
- verifica: python3 tests/escolhas.test.py && python3 tests/atualizar-ambiente.test.py && python3 tests/atualizar-sem-escrita.test.py && python3 tests/remocao.test.py && python3 tests/remocao-sobras.test.py && python3 tests/remover.test.py && ! git grep -nE '(print|return f?"|imprimir[a-z_]*\().{0,100}sobreposto' -- instalador && ! (git grep -nE '"([^"]*[^_a-z])?sobreposto([^_a-z(][^"]*)?"' -- instalador | grep -vE ':[0-9]+:\s*(#|""")')
- executor: mecanico

### T-2521 — Os testes que congelam o fim e a ajuda antigos, e a linha da lista inteira [concluida]
- refs: AC-2500, AC-2507
- depende: T-2502, T-2504, T-2505
- motivo_depende: os testes são das tarefas que os escreveram (a T-2504 o `tests/instalar.test.py`, a T-2502 o `tests/instalar-ajuda.test.py`, a T-2505 o `fim.py` e o `tests/instalar-fim.test.py`), e o fim novo que eles passam a pedir é o da T-2505; as três estão concluídas
- escreve: tests/instalar.test.py, tests/instalar-ajuda.test.py, tests/modelos-coerencia.test.py, instalador/tela/fim.py, tests/instalar-fim.test.py
- possui: -
- le: -
- contexto: tests/instalar.test.py:511-521 (a contagem "peças do kit: N arquivo(s) aplicados"), :519-521 (em pipe, nenhuma linha passa de 80 colunas), :554 (os caminhos da memória no resumo) e :653 (o "Instalação concluída" do fim antigo): o fim novo sai do instalador/tela/fim.py (a função imprimir_fim, ContratoFim), e o teste passa a pedir as frases dele; tests/instalar-ajuda.test.py:7 e :134 (chama `instalar.montar_parser`, que a T-2506 leva para o instalador/ajuda.py, ContratoAjuda: o teste passa a chamá-lo de lá); tests/modelos-coerencia.test.py:110 (procura a ajuda do `--recomendado` dentro do instalar.py: ela mora agora no instalador/ajuda.py); instalador/tela/fim.py:15 (LISTA_INTEIRA) e :69 (a linha que a usa): a linha "(a lista inteira, sem escrever nada: <comando>)" passa de 80 colunas em pipe (89 com o caminho do kit no clone), e o comando vai a uma linha à parte, como no passo do "Falta você"; tests/instalar-fim.test.py:181 e :336 (as duas conferências dessa linha); o desenho do fim nas Notas técnicas mostra as duas linhas; o que muda nos testes é o texto e o lugar que eles pedem, e o que eles provam fica como está
- prova: ANTES, com o diff da T-2506 na árvore, os testes saem vermelhos porque pedem o fim antigo, o `montar_parser` do instalar.py e a ajuda do `--recomendado` no instalar.py, e a linha da lista inteira do fim passa de 80 colunas em pipe; DEPOIS, o fim imprime "A lista inteira, sem escrever nada:" e, na linha de baixo, o comando recuado, nenhuma linha do fim passa de 80 colunas em pipe, e os testes pedem o fim e a ajuda onde eles estão, sem afrouxar nenhuma conferência (o `tests/instalar-saida.test.py` congela a linha antiga em seis pontos e é da T-2522)
- verifica: python3 tests/instalar.test.py && python3 tests/instalar-ajuda.test.py && python3 tests/modelos-coerencia.test.py && python3 tests/instalar-fim.test.py
- executor: pleno
- decidir: pergunta: a linha da lista inteira vira o rótulo "A lista inteira, sem escrever nada:" sem parênteses e, embaixo, o comando recuado, como no passo do "Falta você", e cada teste pede a frase inteira do fim novo | o rótulo fica entre parênteses como hoje e só o comando desce, e cada teste pede só o rótulo e o número

### T-2522 — A linha da lista inteira nas saídas congeladas [concluida]
- refs: AC-2500
- depende: T-2506, T-2521
- motivo_depende: o `tests/instalar-saida.test.py` é da T-2506, e a linha nova que ele passa a pedir é a que a T-2521 escreve no `fim.py`
- escreve: tests/instalar-saida.test.py
- possui: -
- le: -
- contexto: tests/instalar-saida.test.py:243, :283, :459, :506, :555 e :600 (as saídas congeladas do fim, em pipe e com cor, que trazem a linha "(a lista inteira, sem escrever nada: npx @bsdesenv/prumo@latest instalar --simular)"); a linha nova é a da T-2521 (o rótulo e, embaixo, o comando recuado, na cor que a tela dá ao comando); só essa linha muda nos seis pontos
- prova: ANTES, com o `fim.py` da T-2521 na árvore, o `tests/instalar-saida.test.py` sai vermelho nos seis pontos, que pedem a linha da lista inteira numa linha só; DEPOIS, os seis pedem o rótulo e o comando em duas linhas, e nenhuma outra linha das saídas congeladas muda
- verifica: python3 tests/instalar-saida.test.py
- executor: mecanico

### T-2523 — Os dois textos que o portão de linguagem achou [concluida]
- refs: AC-2506
- depende: T-2507, T-2514, T-2515
- motivo_depende: o `instalador/ambiente/local.py` e o `tests/ambiente-local.test.py` são da T-2507, e o `maquina.json` é da T-2514 e da T-2515; as três estão concluídas
- escreve: instalador/ambiente/local.py, maquina.json, tests/ambiente-local.test.py
- possui: -
- le: -
- contexto: instalador/ambiente/local.py:323-325 (o ALERTA da lista de termos vazia: a frase tem 26 palavras com o rótulo, e o AC-2506 fixa 25); tests/ambiente-local.test.py:294 (confere "ALERTA: Antes de enviar"); maquina.json:689 (a descrição do opcional `verificar-comentarios`, que diz "docblock" sem explicação, e o termo está na lista da D8); a frase do ALERTA é a da D10, a da descrição está na E13 da Emenda 4; só essas duas frases mudam, e a segunda frase do ALERTA ("A lista está vazia: ...") fica
- prova: ANTES, o `ambiente estado` imprime "ALERTA: Antes de enviar, o prumo procura segredos e também os termos desta lista (nomes de clientes, sistemas ou pessoas que não podem sair do projeto)." (26 palavras) e o `instalar --help` mostra "docblock" solto na descrição do `verificar-comentarios`; DEPOIS, o ALERTA diz "ALERTA: antes de enviar, o prumo procura segredos e os nomes desta lista: clientes, sistemas ou pessoas que não podem sair do projeto." (23 palavras) e a descrição diz "reprova comentário que virou artigo; só onde o código tem o comentário que documenta uma função (docblock) e //"; o `tests/ambiente-local.test.py` pede o alerta novo, e o `tests/instalar-linguagem.test.py` da T-2508 dá 118 de 118 provas
- verifica: python3 tests/ambiente-local.test.py && python3 tests/manifesto.test.py && python3 tests/instalar-ajuda.test.py && git grep -qF 'antes de enviar, o prumo procura segredos e os nomes desta lista' -- instalador/ambiente/local.py && git grep -qF 'o comentário que documenta uma função (docblock)' -- maquina.json
- executor: mecanico

```

## Rollback

- Reverter os commits da fase na ordem inversa. O instalador não escreve nada novo nos projetos (mudam as telas, os textos, a ajuda e os passos), então um projeto instalado com o fim novo não precisa de migração: o `atualizar` e o `instalar` seguintes funcionam como antes.
- A saída do `instalar` volta ao fim de dois códigos, com a caixa em pipe. O `COMO-REPLICAR.md` continua certo nos dois casos, porque lê o `--simular`.
- Esta fase não deixa código morto: o `fechamento_tela`, o `imprimir_resumo` e o resto que o `fim.py` substitui saem na T-2506.
- A stack (D16): cada tarefa dela (T-2512, T-2514, T-2515, T-2516, T-2517 e T-2518; a T-2519 e a T-2520 são de linguagem, a T-2521 e a T-2522 só movem testes e a linha da lista inteira do fim, e a T-2523 troca duas frases; as cinco também se revertem sozinhas) tem o seu commit e se reverte sozinha. Reverter a T-2514 devolve o servidor de uma stack e a lacuna aos modelos, com o `maquina.json` e as linhas 332-333 do roteiro no mesmo commit; reverter a T-2512 sozinha só devolve o roteiro antigo, e o projeto que o agente já configurou não muda. O projeto já instalado não é trocado: o `.mcp.json`, o `opencode.json`, o `pleno.md` e o `settings.local.json` dele são dele, e o `atualizar` nunca os troca (AC-2517).

## Fecho

No fim da fase:

1. `sh testar.sh` verde como portão. A saída mostra o número de harnesses, com os testes novos (a auditoria, os passos, a ajuda, o fim, o projeto da 1.6.x, o teste contra o nome de uma stack só, o portão da experiência e a conferência das telas na documentação).
2. O CI verde nas três células (Ubuntu 22.04 com Python 3.8, Ubuntu 24.04 e macOS 15 com Python 3.12, `.github/workflows/testar.yml:19-27`), nas duas rodadas, conferidas pelo `gh` antes de qualquer tag.
3. A porta npm, nos dois runtimes, com o `HOME` de prova:
   - conferir `opencode --version` na 1.x (a 2.x não carrega o plugin: com ela na máquina de prova, o OpenCode vai ao NÃO CONFERIDO);
   - rodar o `npm pack --ignore-scripts=false`, que pede o `prumo.termos` no git global por causa do `prepack`, no 86a1eac (o ANTES) e no HEAD (o DEPOIS);
   - rodar `python3 tests/instalar-auditoria/medir.py --prumo "npx --yes --package=<pacote> prumo"` nos dois pacotes, com `--runtimes claude`, `--runtimes opencode` e `--runtimes ambos`, e colar na Execução as telas do Recomendado, os termos sem explicação (meta 0), o "Falta você" com o passo certo em cada cenário, o mesmo fim nos três pares e a ajuda em português.
4. `python3 pecas/claude/medir-consumo.py` no fim, com a saída colada na seção Execução.
5. A linha da 1.7.0: o `git diff --name-only 86a1eac HEAD` das tarefas deste plano sem nenhum dos 47 arquivos da guarda (só o `docs/DOCUMENTACAO.md` nas seções permitidas, o `README.md` nas linhas 78 e 229-234, o `docs/site/index.html` no bloco do instalador e nas linhas 449 e 536, o `maquina.json` nas duas linhas de lacuna, na chave nova e na descrição da linha 689, e o `tests/instalacao.test.sh` em volta da linha 101 e na linha 54), e o cherry-pick só dos commits de código, sem a pasta `docs/plans/` (`git format-patch --stdout -1 <commit> -- . ':!docs/plans' | git am -C1`), em ordem, no worktree do ramo `lancamento/1.7.0`, sem conflito. O plano, o índice, as marcas `[concluida]` e o rascunho do CHANGELOG ficam no desenv; o rascunho vai ao dono. O commit de versão é do dono.
6. Nada diverge: `python3 manutencao/gerar-demonstracoes.py --conferir` e `python3 tests/doc-telas.test.py` verdes, e a imagem `docs/site/img/instalador.png` da versão (`sh manutencao/verificar-versao.sh v<versão>`, que o `testar.sh:136` roda e que a barra se for de outra).
7. A tela, lida por um olho de fora: o dono lê as telas coladas na Execução (o Recomendado, o fim com os passos do ambiente à parte, o `ambiente enviar` sem servidor e os cinco `--help`) e o passo novo do `COMO-REPLICAR.md` que propõe a stack e diz se a frase é simples.

### Conferido

- **O driver pty e o texto da ajuda no Python 3.8 e no macOS (AC-2507):** o CI saiu verde nas três células (Ubuntu 22.04 com o Python 3.8, Ubuntu 24.04 e macOS 15), nas rodadas 50976561689 (e4ad2d2) e 50981283103 (4cfdcaa).
- **O OpenCode pela porta npm (AC-2510):** medido em 22/12/2026 com o opencode 1.19.5 e os dois pacotes, o de antes e o de agora. O Recomendado foi de 6 para 3 telas; o inglês na ajuda, de 9 trechos para 0; os termos sem explicação, de 39 (Claude Code) e 47 (OpenCode) para 7, que são os nomes das opções `--opcional` e `--etapa`; o `ambiente --help` passou da saída 2 para a 0; e o fim é o mesmo nas três combinações de assistente.
- **`mcp__<servidor>` na forma curta, no Claude Code (AC-2515, AC-2517):** sessão real em 22/12/2026 (2.1.322, US$ 0,0034), com um servidor de prova. O agente com a forma curta e o com `__*` chamaram a ferramenta; o agente sem ela não a tinha.
- **No OpenCode, só o `pleno` alcança o servidor (AC-2515, AC-2517):** sessão real em 22/12/2026 (1.19.5), com as peças do kit. O servidor registrou só a chamada do `pleno`; o `juiz-medio`, o `mecanico` e o agente principal responderam que não têm a ferramenta.
- **Os botões do GitHub e do GitLab (AC-2502, AC-2508):** conferidos em 22/12/2026. No GitHub, na página real: a visibilidade é um menu que vem em "Public", "Add README" vem desligado, e o endereço HTTPS aparece no alto da página que abre; a frase da tela foi corrigida por isso. No GitLab, pela ajuda oficial e por uma página pública: o botão "Code" e a linha "Clone with HTTPS". A tela de criação do GitLab não foi vista, porque pede login.
- O cherry-pick dos commits de código no ramo da 1.7.0 (AC-2511) é passo do lançamento, depois que os planos da versão fecham: está na linha `pode sair`, e não prende o fecho. Ensaiado em 22/12/2026 num worktree: 40 de 40 commits sem conflito e nenhum arquivo da guarda.

### NÃO CONFERIDO

Nada em aberto aqui. A leitura das telas pelo dono (Fecho, item 7, AC-2506) passou ao Fecho do `221226-continue-a-instalacao`, item 4, porque ele muda o fim da instalação e as telas seriam lidas duas vezes. A 1.7.0 não sai sem ela.

## Comunicados

- **C-211226-0740-201226-instalador-sem-duvida → 201226-instalador-sem-duvida:** @e369b6e MONTAGEM escreve-sem-o-teste: o `tests/versao.test.py:84-86` congela `usage: prumo atualizar` e a palavra "peça" na ajuda do `atualizar`, que a T-2513 troca pela D8 e pela D9, e o teste fica fora do `escreve` dela (docs/plans/201226-instalador-sem-duvida.md, T-2513); com o diff dela `sh testar.sh` dá `137 verdes, falharam: tests/versao.test.py`; a T-2513 parou, sem commit, e a emenda 1 (E1) o põe no `escreve` e no `verifica` dela.
- **C-211226-0741-201226-instalador-sem-duvida → 201226-instalador-sem-duvida:** @e369b6e MONTAGEM nova: o `instalador/respostas.py:76-77` diz `kit.json` solto na ajuda da pergunta da trava, termo que a D8 manda trocar e que o AC-2506 mede (meta de 0), e nenhuma tarefa escreve o arquivo; a T-2506, dona das frases do fio do `instalar`, o recebe no `escreve` pela emenda 1 (E2).
- **C-211226-0742-201226-instalador-sem-duvida → 201226-instalador-sem-duvida:** @e369b6e MONTAGEM nova: o `instalador/ambiente/varredura.py:297`, `:306` e `:323` dizem "sobreposto" ao dev, palavra que a D8 manda trocar, e a T-2507 não escreve o arquivo; o `instalador/passos.py:37` (T_MODELOS) mostra o título do OpenCode quando faltam também modelos do Claude Code; nenhuma tarefa cobre os dois, e a emenda 1 (E3) cria a T-2519 com os testes que conferem cada um.
- **C-211226-0743-201226-instalador-sem-duvida → 201226-instalador-sem-duvida:** @e369b6e MONTAGEM nova: o desenho das Notas técnicas (docs/plans/201226-instalador-sem-duvida.md:409) diz "opcional: sem isto ele fica só neste computador" e não pede "dê um nome" no GitHub e no GitLab, e a D4 (:49) e o código da T-2501 (`instalador/passos_ambiente.py:11` e `:18`) dizem ", com histórico" e "dê um nome"; a emenda 1 (E4) alinha o desenho à D4.
- **C-211226-0744-201226-instalador-sem-duvida → 201226-instalador-sem-duvida:** @605c0ca MONTAGEM nova: oito frases que a D8 manda trocar ("sobreposto") não têm tarefa: `instalador/tela/escolhas.py:185` ("o sobreposto não foi acertado"), `:201` ("info/exclude do sobreposto regravados", congelada em `tests/atualizar-ambiente.test.py:146` e `tests/atualizar-sem-escrita.test.py:230`) e `instalador/remocao.py:119` ("sobreposto desligado, sem apagar"), mais `escolhas.py:130`, `:133`, `:136`, `:140` e `:198` e `remocao.py:504`, que o grep do juiz não pegou (a frase não começa por `print` nem por `return`); a emenda 1 (E8) cria a T-2520 e o fecha: fechado pela emenda 1 (E8), sem hash, porque o commit não cita o próprio.
- **C-211226-0819-201226-instalador-sem-duvida → 201226-instalador-sem-duvida:** @61ef077 MONTAGEM escreve-sem-o-teste: três testes fora do `escreve` da T-2506 quebram com a mudança dela: `tests/instalar.test.py:511-521`, `:554` e `:653` (o fim antigo: "peças do kit: N arquivo(s) aplicados", `~/.claude/projects/` e "Instalação concluída"), `tests/instalar-ajuda.test.py` (chama `instalar.montar_parser`, que foi para `instalador/ajuda.py`) e `tests/modelos-coerencia.test.py:110` (procura a ajuda do `--recomendado` no `instalar.py`); com os três o `escreve` iria a 8 caminhos, acima do limite de 5 do pleno; a emenda 2 (E9) os leva à T-2521 e fecha o caso: fechado pela emenda 2 (E9), sem hash, porque o commit não cita o próprio.
- **fechado: C-211226-0740-201226-instalador-sem-duvida · 21/12/2026:** @605c0ca
- **fechado: C-211226-0741-201226-instalador-sem-duvida · 21/12/2026:** @605c0ca
- **fechado: C-211226-0742-201226-instalador-sem-duvida · 21/12/2026:** @605c0ca
- **fechado: C-211226-0743-201226-instalador-sem-duvida · 21/12/2026:** @605c0ca
- **C-211226-0838-201226-instalador-sem-duvida → 201226-instalador-sem-duvida:** @78ca886 MONTAGEM nova: a linha `(a lista inteira, sem escrever nada: <comando>)` do `instalador/tela/fim.py:69` (o LISTA_INTEIRA de :15, da T-2505) passa de 80 colunas em pipe (89 com o caminho do kit no clone), e o `tests/instalar.test.py:519-521` ("em pipe, nenhuma linha passa de 80 colunas") a barra; o `verifica` da T-2521 não fecha sem mudar o `fim.py`, fora do `escreve` dela; o comando vai a uma linha à parte, como no "Falta você", com o `tests/instalar-fim.test.py`, que confere o fim. A emenda 3 (E10) põe o `fim.py` e o `tests/instalar-fim.test.py` na T-2521 e o fecha: fechado pela emenda 3 (E10), sem hash, porque o commit não cita o próprio.
- **C-211226-0855-201226-instalador-sem-duvida → 201226-instalador-sem-duvida:** @8b11765 MONTAGEM escreve-sem-o-teste: achado pela conferência de antemão da emenda 3 (E11): o `tests/instalar-saida.test.py:243`, `:283`, `:459`, `:506`, `:555` e `:600` congelam a linha `(a lista inteira, sem escrever nada: <comando>)` que a T-2521 troca no `fim.py`, e o teste é da T-2506, fora do `escreve` da T-2521 (que já está nos 5 caminhos do pleno); a emenda 3 (E10) cria a T-2522 e fecha o caso: fechado pela emenda 3 (E10), sem hash, porque o commit não cita o próprio.
- **C-211226-1259-201226-instalador-sem-duvida → 201226-instalador-sem-duvida:** @4afdc31 MONTAGEM nova: o portão da T-2508 (`tests/instalar-linguagem.test.py`, sem commit, na árvore) dá `112/118 provas ok; falharam: 6`, saída 1, em 16 s: dois achados fora do `escreve` dela, nos três jogos de runtimes. (1) O C1 (`ambiente estado`) imprime "ALERTA: Antes de enviar, o prumo procura segredos e também os termos desta lista (nomes de clientes, sistemas ou pessoas que não podem sair do projeto)." (26 palavras com o rótulo ALERTA), a frase que a D10 fixa ao pé da letra (`instalador/ambiente/local.py:323`, da T-2507, concluída), contra a medida do AC-2506 (até 25 palavras). (2) O C4 (`instalar --help`) mostra o termo "docblock" sem explicação (`tests/instalar-auditoria/termos.txt:20`), que vem da descrição de um opcional em `maquina.json:689` ("só onde o código tem docblock e //"), linha que nenhuma tarefa escreve. A T-2508 parou sem commit; corrigir a D10 ou a medida, e dar dono à linha do `maquina.json`, é da sessão. A emenda 4 (E12 a E14) fixa a frase da D10, reescreve a descrição e cria a T-2523, e fecha o caso: fechado pela emenda 4 (E12 a E14), sem hash, porque o commit não cita o próprio.

## Execução

- Linha de base (20/12/2026, no 5b5cf48, antes da primeira tarefa): `sh testar.sh` deu `testar: 132 harnesses verdes em 318s`, saída 0.
- Etapa 1 (20/12/2026): T-2500 (0183aa1), T-2501 (f323bc5), T-2502 (cb7c9e4), T-2504 (c96900d) e T-2512 (9492fc1). Portão antes dos commits: `sh testar.sh` deu `testar: 135 harnesses verdes em 305s`, saída 0. A medição contra o 86a1eac dá 6 telas no A1, 3 linhas em inglês no C4, 36 pendências no B1 e 39 linhas com termo sem explicação nos 11 cenários (a contagem definitiva; a provisória era 36).
- Etapa 2 (21/12/2026): T-2503 (033384d), T-2507 (9708ff3) e T-2514 (aeabf6a). Portão: `sh testar.sh` deu `testar: 136 harnesses verdes em 321s`, saída 0.
- Etapa 3 (21/12/2026): T-2505 (68896ba), T-2516 (af7e0da), T-2518 (fb40bef) e T-2513 (4d0f2f2). Portão: `sh testar.sh` deu `testar: 138 harnesses verdes em 335s`, saída 0. Uma rodada anterior, antes do commit da T-2513, deu `137 verdes, falharam: tests/versao.test.py`: o teste congelava o `usage: prumo atualizar` e estava fora do escreve dela (erro de montagem `escreve-sem-o-teste`), e a emenda 1 (E1) o pôs no escreve e no verifica da T-2513.
- Etapa 4 (21/12/2026): T-2519 (5bf079d) e T-2506 (78ca886); depois do commit da T-2506, o `tests/atualizar-sem-escrita.test.py` sai 0. A T-2521 fica em andamento, com o diff na árvore: o `tests/instalar-ajuda.test.py` e o `tests/modelos-coerencia.test.py` saem 0, e o `tests/instalar.test.py` tem 1 falha de 89, a linha da lista inteira do `fim.py:69` com mais de 80 colunas, fora do `escreve` dela (caso C-211226-0838). Uma rodada do portão com o diff da T-2521 na árvore deu `testar: 137 verdes, falharam: tests/instalar.test.py`, saída 1, em 445 s. A emenda 3 pôs o `fim.py` e o `tests/instalar-fim.test.py` na T-2521, que passou a pleno, e criou a T-2522 para o `tests/instalar-saida.test.py`. A etapa fecha com a T-2521 (fb35c77) e a T-2522 (f1f7c6f), que roda aqui, logo depois da T-2521: o validador a lista na etapa 5 só pela ordem do `depende`, e o portão da etapa 4 só fica verde com ela. Portão com as três commitadas (T-2506, T-2521 e T-2522): `sh testar.sh` deu `testar: 138 harnesses verdes em 461s`, saída 0. A etapa 5 fica com a T-2508, a T-2515 e a T-2520.
- Etapa 5 (21/12/2026): T-2520 (95c3834) e T-2515 (4afdc31, e 0de1597: o aviso do `atualizar` saía com o rótulo "falta", que o `tests/atualizacao-pacote.test.sh` lê como peça faltando, e passou ao rótulo "servidor"). A T-2508 fica em andamento, com o `tests/instalar-linguagem.test.py` na árvore, sem commit: `112/118 provas ok; falharam: 6`, saída 1, em 16 s, por dois achados fora do `escreve` dela (caso C-211226-1259). A emenda 4 pôs os dois consertos na T-2523 (etapa 6), que roda antes do commit da T-2508, e a T-2508 passou à etapa 7. Portão com a T-2520 e a T-2515 commitadas e o teste da T-2508 na árvore: `sh testar.sh` deu `testar: 138 verdes, falharam: tests/instalar-linguagem.test.py`, saída 1, em 324 s; uma rodada anterior, antes do 0de1597, deu também `tests/atualizacao-pacote.test.sh` vermelho. A etapa fecha com a T-2515, a T-2520 e a T-2522 (f1f7c6f, commitada na etapa 4): portão com o teste da T-2508 fora da árvore, porque ele é da etapa 7, `sh testar.sh` deu `testar: 138 harnesses verdes em 309s`, saída 0; o teste voltou à árvore, sem commit, para a T-2508.
- Etapa 6 (21/12/2026): T-2523 (f3b7556). O `verifica` dela saiu 0, e o `tests/instalar-linguagem.test.py` da T-2508, na árvore e sem commit, deu `118/118 provas ok` em 16 s. Portão com o teste da T-2508 na árvore: `sh testar.sh` deu `testar: 139 harnesses verdes em 336s`, saída 0 (os 138 da etapa 5 e o teste da T-2508). Achado menor, fora do `escreve`: o AVISO do `ambiente iniciar` (`instalador/ambiente/local.py:27`) diz ainda "Antes de enviar, o prumo procura segredos e os termos da lista", outra frase, que nenhum AC mede; fica como está.
- Etapa 7 (21/12/2026): T-2508 (b4bad10). O `tests/instalar-linguagem.test.py` dá `118/118 provas ok`, saída 0, em 16 s, e cobre cada item da `prova` nos três jogos de runtimes (o cancelar do modelo do OpenCode só roda com o OpenCode: 6 cancelamentos no claude e 8 no opencode e nos dois). Conferido por mutação numa cópia do HEAD, fora da árvore: "nada foi escrito" trocado por "nada foi escrita" no `instalar.py:286` deu `114/118`, o alerta do `ambiente estado` com 26 palavras deu `115/118` e o "docblock" sem os parênteses no `maquina.json` deu `115/118`, todos com saída 1. O teste não roda o `ambiente iniciar`, e o AVISO dele (`instalador/ambiente/local.py:27`) segue sem medida. Portão: `sh testar.sh` deu `testar: 139 harnesses verdes em 346s`, saída 0.
- Etapa 8 (21/12/2026): T-2509 (070172d) e T-2510 (3bd4a35). O `verifica` das duas saiu 0 (doc-ambiente com 117 provas, doc-comandos com 33, doc-rede com 8; o doc-hooks e o juiz-regra também saem 0). Os blocos `tela` vêm da saída real, sem cor, de um projeto temporário pelo caminho do npm (`npx @bsdesenv/prumo@<versão>`, o mesmo que o fim imprime pelo pacote); o do fim para antes do rodapé, porque o crédito do autor só tem exceção no `verificar-generico.permitidos` para o mockup do plano e a abertura do instalador, e o texto diz o rodapé em prosa. O rascunho do CHANGELOG traz 29 entradas (9 da 141226-2, 10 da 151226, 6 deste plano e 4 do log); dois commits do log sem tarefa em plano (dd21a2a e f385c32) ficam marcados "plano a confirmar", para o dono, e a "Mudança de comportamento" das fases do ambiente vem dos ANTES e dos Então dos AC, porque as histórias delas não trazem a frase. Conferido em 21/12/2026: `ATUALIZAR.md:87`, `docs/DOCUMENTACAO.md` (a prosa da lista inteira) e `CHANGELOG.md:301` não mudam, pela Emenda 4. Portão com as duas na árvore: `sh testar.sh` deu `testar: 139 harnesses verdes em 350s`, saída 0; depois dos dois commits, com o rodapé fora do bloco: `testar: 139 harnesses verdes em 454s`, saída 0.
- Etapa 9 (21/12/2026): T-2517 (4b331a1) e T-2511 (f54f900). O `tests/sem-stack.test.py` dá 28 provas ok, saída 0, em cerca de 3 s; a contagem do ANTES, com o mesmo escopo e a mesma lista no 86a1eac, é 41 linhas em 13 arquivos, igual à provisória; ele confere também que os quatro lugares do servidor são instâncias, e não peças, do `maquina.json` (a cláusula E do AC-2517). O `verifica` da T-2511 sai 0 nos quatro comandos: o `--conferir` passa e dá a mesma saída em duas corridas, cada uma das cinco trocas tem a sua mutação, e o `tests/doc-telas.test.py` confere os dois blocos `tela` da documentação, aceitando o trecho que para antes do rodapé; a lista de trocas mora no `manutencao/gerar-demonstracoes.py`, e o `doc-telas` a importa. O `--conferir` no Python 3.8 ficou para o CI, porque a máquina não tem o 3.8. O `manutencao/verificar-versao.sh v1.6.2` e o `manutencao/verificar-generico.sh` saem 0 com o bloco novo e a imagem regerada. Portão: `sh testar.sh` deu `testar: 141 harnesses verdes em 466s`, saída 0.
- Fim da fase (21/12/2026): as 24 tarefas concluídas, em 9 etapas. Portão: de `132 harnesses verdes em 318s` na linha de base para `141 harnesses verdes em 466s` no fim, saída 0; 9 harnesses a mais, os testes que a fase criou.
- CI vermelho no fechamento (21/12/2026, run 50861912070, no ee299e2): a célula `harnesses (3.12, ubuntu-24.04)` reprovou no passo do shellcheck fixado (0.11.0), com um aviso novo, o SC2319 em `tests/instalacao.test.sh:104` (o `$?` lia um teste `[ ]`; a linha vem da T-2514, dentro da exceção "em volta da linha 101" da D12); a macos-15 saiu cancelada. Correção em f23106c: o resultado se monta antes do teste (`r=1`, e `r=0` com os dois arquivos), prova igual; a linha de base perde os dois SC2209 que já não existiam (também ausentes no 86a1eac), gravada com o shellcheck 0.11.0 do CI. Prova: `verificar-shellcheck.py` com o 0.11.0 dá `nenhum aviso novo (102 arquivo(s), 93 na linha de base)`, saída 0; `sh tests/instalacao.test.sh` dá `99 ok, 0 falha(s)` em 310 s; `sh testar.sh` dá `testar: 141 harnesses verdes em 310s`, saída 0.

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
Aceito (trava e segurança): (CORRIGE) o servidor de uma stack roda código do projeto a cada sessão, então o Resumo diz isso antes do Enter, e sem resposta ele não liga (a flag da época); (CORRIGE) o `juntar` só grava na cópia criada na rodada, nunca em instância que já existia; (NOTA) o `remover` reconhece a entrada da stack; (NOTA) o projeto antigo com o servidor do Laravel quebrado recebe o aviso; (NOTA) a ASM da época sobre o `pleno` fecha; (NOTA) a skill `analyze` deixa de citar o Laravel.
Aceito (coerência e execução): (CORRIGE) o `frase` e o `texto_frase` vão ao `fim.py`, e o `--simular` os chama de lá; (CORRIGE) uma lista fechada de trocas para comparar a tela com a saída real, com mutação; (CORRIGE) os caminhos reais do verificador de versão e do teste do site; (CORRIGE) as linhas do site que a guarda tocou; (NOTA) o teste de instalação não prova "sem stack".
Conferido pela sessão depois das correções: cada item, no texto, e o `verificar-plano.sh` sai 0. As perguntas de direção (a D4 e a D16) foram respondidas nas duas rodadas.
Ao dono: a aprovação. O juiz.md pede rodada de fechamento só com `BLOQUEIA`.

### Rodada 3 (20/12/2026, sobre a troca)

A decisão do dono de 20/12/2026 (a stack e a guarda) substituiu a D16 e a T-2512 das rodadas 1 e 2, que ficam acima como história. A rodada 3 julga a troca.

Painel do `verificar-plano.sh`: 2 juízes.
coerência e execução · juiz-forte (Opus) · T-2500 a T-2506, T-2508, T-2511, T-2512, T-2515, T-2517 e T-2518, mais D12, D16, D18, D19 e D20 · 3 CORRIGE · não fecha
trava e segurança · juiz-forte (Opus) · T-2514, D16, D18, D20 e o parecer 161226 · 3 CORRIGE · não fecha
Total do painel: 0 BLOQUEIA, 6 CORRIGE, 4 NOTA.
Conferido pelos juízes sem achado: as linhas citadas, na fonte; o `-C1` do site no 86a1eac, reproduzido com `git apply --check`; nenhuma tarefa toca arquivo da trava; o projeto da 1.6.x não regride (`instalador/remocao.py:210-212`); o sim antes de gravar, nos dois runtimes; o `settings.local.json` mantém o `chrome-devtools-mcp` e o `context7`; a T-2515 não apaga nada.
Aceito (coerência e execução): (CORRIGE, C1) a chave `lacunas_aposentadas` do `maquina.json` entra como a exclusão 7 da D19, com a mutação do termo fora da chave (D19, linha 66; AC-2519, linhas 374-380; T-2517, linha 706); (CORRIGE, C2) quem confere a forma da chave é o `tests/instalar-pendencias.test.py`, e não o `tests/manifesto.test.py`, que é da guarda (contrato, linha 431; AC-2516, item 4, linha 348); (CORRIGE, C3) o `verifica` da T-2516 (linha 703) e da T-2509 (linha 617) confere as cinco frases com `git grep -F`, cada uma numa linha só (AC-2518, item 3, linha 372; Notas, linha 462); (NOTA, N1) o `tests/portabilidade.test.sh` entra no `verifica` da T-2512 (linha 654); (NOTA, N3) a contagem do ANTES é 41 linhas em 13 arquivos (AC-2519, linha 378, e T-2517).
Aceito (trava e segurança): (CORRIGE, C4) a cópia da F2 leva toda regra que sai do kit, levantada no código, e o projeto novo fica sem as regras do ambiente até o segundo passo (parecer 161226, linhas 116 e 178); (CORRIGE, C5) a lista do ambiente é protegida contra a escrita do agente, e as regras do kit e as copiadas são o piso, como requisito da F2 (parecer, linha 179); (CORRIGE, C6) no OpenCode só o `pleno` alcança o servidor, por `permission` no `opencode.json` (negada no nível de cima e permitida em `agent.pleno`), igual ao Claude Code (D18, linha 64; T-2512, linha 646; AC-2515, linha 318; NÃO CONFERIDO, linha 764); (NOTA, N2) a F2 troca a `safety-net.conf` pela lista do ambiente e entrega as instruções do COMO-REPLICAR (parecer, linhas 183 e 184); (NOTA, N4) o aviso no Stop para servidor gravado sem o sim vai às pendências da trava (`docs/plans/README.md`, linha 90).
Nenhum BLOQUEIA: sem rodada de fecho. A sessão confere os consertos por contagem.

### Rodada 4 (21/12/2026, sobre o commit da T-2514)

Painel do `verificar-plano.sh`: 2 juízes · coerência e execução · trava e segurança (T-2514).
trava e segurança · juiz-forte · 0 BLOQUEIA, 1 CORRIGE, 1 NOTA
Aceitos: a linha 54 do `tests/instalacao.test.sh` (o laço que copia o `pecas/mcp` ao clone), tocada fora do "em volta da linha 101", como desvio necessário da T-2514, sem outra mudança de código: o `git am` aplica sem `-C1`, e `sh tests/instalacao.test.sh` deu 93 ok.
Ao dono: registrar a linha 54 do `tests/instalacao.test.sh` como exceção na D12, no AC-2511 e na nota da linha 470.

## Emenda 1

> 21/12/2026 · decisões da sessão (nenhuma é do dono) · a etapa 3 parou na T-2513 por erro de montagem; as quatro entradas do `## Comunicados` são os casos. O plano segue aprovado, e as tarefas concluídas não mudam.

- **E1. A T-2513 recebe o `tests/versao.test.py`** no `escreve` e no `verifica`, porque as linhas 84-86 dele congelam o `usage: prumo atualizar` e a palavra "peça" que a D8 e a D9 trocam.
- **E2. A T-2506 recebe o `instalador/respostas.py`** no `escreve` (agora 5 caminhos, no limite do pleno) e o AC-2506 em `refs`. O `verifica` confere que a frase solta com `kit.json` saiu, e a meta de 0 termo é a do portão da T-2508.
- **E3. A tarefa nova T-2519** (etapa 4, pleno) troca "sobreposto" nas três recusas do `instalador/ambiente/varredura.py` (`:297`, `:306` e `:323`) e acerta o título do passo dos modelos no `instalador/passos.py:37`, com os testes que conferem cada um. Ela depende da T-2505 e da T-2507 (o fim imprime o título, e as mensagens do ambiente são a mesma troca de palavra), a T-2515 passa a depender dela, porque as duas escrevem o `passos.py`, e a T-2508 também, porque o portão mede o título.
- **E4. O desenho das Notas técnicas** segue a D4: o título do item 4 ganha ", com histórico", e as letras do GitHub e do GitLab pedem "dê um nome", como a T-2501 entregou.
- **E5. A linha 54 do `tests/instalacao.test.sh`** (o laço que copia o `pecas/mcp` ao clone da prova) entra como exceção na D12, no AC-2511 e na nota das Notas técnicas. A prova é a da rodada 4: o `git am` dos oito commits de código aplica no 86a1eac sem `-C1`, e lá o `tests/instalacao.test.sh` dá 93 ok e o `tests/modelos.test.py`, 0 falhas. Isso responde ao CORRIGE da rodada 4.
- **E6. A cláusula E do AC-2517** (outro servidor ligado no segundo passo) ganha a verificação 3, que roda: os quatro lugares são instância e não peça no `maquina.json`. A T-2509 passa a cobrir o quadro dos atalhos (`docs/DOCUMENTACAO.md:393-398`) e confere, no `verifica`, que as linhas 49-53 e 2250-2251 não trazem mais o nome de uma stack, salvo a frase do limite da trava (D20).
- **E8. A tarefa nova T-2520** (etapa 5, mecanico) tira "sobreposto" de toda mensagem que o dev vê e a T-2519 e a T-2507 não cobrem: as três frases que o juiz achou (`escolhas.py:185` e `:201`, `remocao.py:119`) e as outras cinco que o grep dele não pegou (`escolhas.py:130`, `:133`, `:136`, `:140` e `:198`, e `remocao.py:504`), com os três testes que congelam duas delas e o `tests/escolhas.test.py`, que congela as da prévia. Ela depende da T-2519, porque o `verifica` varre o `instalador/` inteiro. Isto não abre o "Fora de escopo" das outras mensagens do `atualizar` e do `remover`: só troca o termo que a D8 renomeia, para a classe fechar inteira.
- **E7. O `## Comunicados`** registra os quatro casos de montagem à mão, porque o `comunicar` recusou com "sem frente gravada" num plano com `devs: 1`. A pendência de fazê-lo aceitar o plano de um dev só está no `docs/plans/README.md`.

## Conferência da emenda 1

### Rodada 1 (21/12/2026, sobre a emenda 1, commit 605c0ca)

Painel do `verificar-plano.sh`: 1 juiz · coerência e execução.
coerência e execução · juiz-forte · 0 BLOQUEIA, 1 CORRIGE, 1 NOTA
Conferido sem achado: o `verificar-plano.sh` com saída 0; a etapa 4 (T-2506 e T-2519) sem caminho em comum; o `python3 -c` da AC-2517 com saída 0; as duas verificações negadas (a da T-2506, sobre `listar no kit.json`, e a da T-2519, sobre `sobreposto` na varredura) vermelhas hoje, como devem estar; o `verifica` da T-2509 com saída 1, o esperado antes da tarefa; o `tests/versao.test.py` vermelho, coberto pela E1; fora do `escreve` da T-2513, só o `medir.py` cita `usage:`, e só para medir.
Dispensado: refazer o `git am` da E5 no 86a1eac, porque a rodada 4 já o fez.
Aceitos: o CORRIGE (frases da D8 com "sobreposto" sem tarefa), como E8 e T-2520, e a NOTA (a T-2519 e a T-2520 entram na nota dos avisos `escreve-sem-o-teste`).
Fecho: nenhum BLOQUEIA, sem rodada de fecho. A sessão confere os consertos por contagem.

## Emenda 2

> 21/12/2026 · decisão da sessão (não é do dono) · o condutor parou na T-2506, na etapa 4, por erro de montagem; o caso 6 do `## Comunicados` é o registro. Sem juiz: a emenda só move três testes a uma tarefa nova, e o portão do condutor já mostrou que as falhas são exatamente essas.

- **E9. A tarefa nova T-2521** (etapa 4, mecanico, sem `depende`) recebe os três testes que congelam o fim e a ajuda antigos: `tests/instalar.test.py`, `tests/instalar-ajuda.test.py` e `tests/modelos-coerencia.test.py`. A T-2506 fica com os 5 caminhos do `escreve`, sem subir o limite do pleno (com os três iria a 8), e o `tests/instalar.test.py` sai do `verifica` dela. A nota "O cuidado da etapa 4" (Notas técnicas) diz que a T-2521 roda depois do diff da T-2506 e que o portão da etapa roda com as duas commitadas. O `tests/atualizar-sem-escrita.test.py` não entra: só falha enquanto o diff não está commitado.
- A sessão conferiu a emenda: a prova é o portão da etapa 4 (`sh testar.sh` com a T-2506 e a T-2521 commitadas) e o `verificar-plano.sh` com saída 0.

## Emenda 3

> 21/12/2026 · decisões da sessão (não são do dono) · o condutor parou na T-2521, na etapa 4, por erro de montagem (caso C-211226-0838). A emenda conserta o caso e confere de antemão as tarefas abertas das etapas 5 a 7. Conferida pela sessão, sem juiz: a prova é o portão de cada etapa.

- **E10. A T-2521 também escreve o `instalador/tela/fim.py` e o `tests/instalar-fim.test.py`**, e sobe de mecanico para pleno (o que cada prova passa a pedir era decisão). O problema: a linha `(a lista inteira, sem escrever nada: <comando>)` do fim passa de 80 colunas em pipe (89 com o caminho do kit no clone) e quebra o `tests/instalar.test.py:519-521`; o código é do `fim.py:15` e `:69`, da T-2505, fora do `escreve` da T-2521. O conserto: o comando vai a uma linha à parte, como no passo do "Falta você", e o desenho das Notas técnicas mostra as duas linhas. Com os dois arquivos a T-2521 tem 5 caminhos, o limite do pleno, e o `verifica` dela inclui o `tests/instalar-fim.test.py`. O caso C-211226-0838 fica fechado.
- **E11. A conferência de antemão das tarefas abertas.** As três paradas da fase foram da mesma classe: um teste fora do `escreve` congelava o texto ou importava o que a tarefa muda. Para cada tarefa aberta se procurou, fora do `escreve` dela, (a) o teste que importa ou chama um módulo do `escreve` e (b) o teste que cita um trecho de texto que ela muda. A busca foi `git grep` em `tests/`, `pecas/` e `bin/`, e, onde dava para simular a mudança, a mudança foi aplicada num clone do HEAD e os testes rodaram. Resultado:
  - **T-2508** (só um teste novo, `tests/instalar-linguagem.test.py`): nenhum teste existente cita o que ela cria. Nenhum achado.
  - **T-2515** (`maquina.json`, `pendencias.py`, `passos.py`, `atualizar.py`): a chave nova `lacunas_aposentadas` entrou num clone do HEAD e rodaram 31 testes em Python (os que leem o `maquina.json`, mais o `tests/arquitetura.test.py` e o `tests/atualizar-stack-herdada.test.py`): 29 saíram 0, e só o `tests/instalar.test.py` e o `tests/instalar-ajuda.test.py` saíram 1, os dois da T-2521. O marcador `<CAMINHO_ABSOLUTO_ARTISAN>` só aparece no `tests/atualizar-stack-herdada.test.py`, que o troca pelo caminho antes de rodar, e o aviso só sai com o marcador (lido no código, não rodado). Nenhum achado.
  - **T-2520** (as oito frases com "sobreposto"): as oito frases foram trocadas num clone do HEAD e rodaram os 17 testes em Python que citam a palavra: saíram 1 o `tests/escolhas.test.py`, o `tests/atualizar-ambiente.test.py` e o `tests/atualizar-sem-escrita.test.py`, os três já no `escreve` dela, e o `tests/instalar-ajuda.test.py`, da T-2521; os outros 13 (`remocao`, `remover`, `instalar-cli`, `ambiente-*` e outros) saíram 0. O `bin/prumo.test.mjs:262` só confere que a palavra não aparece na ajuda. Nenhum achado.
  - **T-2509** (`docs/DOCUMENTACAO.md`: as linhas 49-53, 393-398 e 2250-2251, e as seções 16B.2 a 16B.4 e do `ambiente`): os testes que leem o arquivo são o `tests/doc-ambiente.test.py` (no `escreve`), o `tests/doc-comandos.test.py` e o `tests/doc-rede.test.py` (no `verifica`) e quatro que só leem outras partes e ficam fora: o `tests/doc-hooks.test.py` (a seção 10 e a contagem de hooks), o `tests/juiz-regra.test.py` (os termos da regra do painel), o `tests/empacotamento.test.sh` e o `tests/publicacao.test.sh` (só a lista de arquivos), e o `bin/prumo.test.mjs:243` (idem). Nenhum teste cita as linhas que ela muda. Nenhum achado.
  - **T-2510** (um arquivo novo na subpasta do plano, como o `provas/`): nenhum teste o cita. Nenhum achado.
  - **T-2511** (o site, a imagem, o gerador, o `doc-telas` e as frases aposentadas): os testes que citam o site, a imagem ou o gerador são o `tests/site.test.sh` (no `verifica`), o `tests/gerar-demonstracoes.test.py` e o `tests/doc-telas.test.py` (no `escreve`) e o `tests/publicacao.test.sh` e o `manutencao/verificar-versao.sh`, que só leem o número da versão do site e da imagem, em árvores de fixture. Nenhum achado.
  - **T-2517** (só um teste novo, `tests/sem-stack.test.py`): nenhum teste lista os outros testes por nome, porque o `testar.sh:62` os acha todos. Nenhum achado.
  - **Achado fora das tarefas abertas, pela mesma conferência:** o `tests/instalar-saida.test.py`, da T-2506, congela a linha da lista inteira em seis pontos (`:243`, `:283`, `:459`, `:506`, `:555` e `:600`) e quebra com o conserto da E10. A simulação do `fim.py` novo num clone do HEAD, com os 60 testes do instalar e do fim, deu só cinco vermelhos: os três antigos e o `tests/instalar-fim.test.py`, todos da T-2521, e o `tests/instalar-saida.test.py`. Como a T-2521 já está nos 5 caminhos, o teste vai à tarefa nova T-2522 (mecanico, depois da T-2521, na etapa 5: o validador a ordena depois da T-2506, que também escreve o teste). O caso é o segundo novo dos Comunicados e fica fechado por esta emenda.

## Emenda 4

> 21/12/2026 · decisões da sessão (não são do dono) · o condutor parou na T-2508, na etapa 5: o portão de linguagem dela (`tests/instalar-linguagem.test.py`) deu `112/118 provas ok`, por dois achados fora do `escreve` dela (caso C-211226-1259). Conferida pela sessão, sem juiz: a prova é o portão das etapas 6 e 7.

- **E12. A frase nova da D10.** A frase do ALERTA tinha 26 palavras com o rótulo, e o AC-2506 pede até 25. A D10 passa a fixar: "ALERTA: antes de enviar, o prumo procura segredos e os nomes desta lista: clientes, sistemas ou pessoas que não podem sair do projeto." (23 palavras). A AC-2506 fica como está.
- **E13. A descrição do opcional.** O `maquina.json:689` dizia "reprova comentário que virou artigo; só onde o código tem docblock e //", com "docblock" solto. Pela regra 3 da D8 (o nome simples primeiro, o interno depois, entre parênteses), a descrição passa a ser: "reprova comentário que virou artigo; só onde o código tem o comentário que documenta uma função (docblock) e //". O `tests/instalar-linguagem.test.py` aceita o termo entre parênteses (a medida `termos_soltos` tira o que está entre parênteses). A prova: com as duas frases num clone do HEAD, o teste dá `118/118 provas ok`.
- **E14. O dono dos consertos: a T-2523** (mecanico, etapa 6, porque o `maquina.json` é também da T-2514 e da T-2515, que fecharam na etapa 5). O `escreve` tem `instalador/ambiente/local.py`, `maquina.json` e `tests/ambiente-local.test.py`. O teste foi achado como na E11: as duas trocas num clone do HEAD e os 52 testes em Python que citam ambiente, `maquina.json`, opcional, alerta ou termos; só o `tests/ambiente-local.test.py:294` (que pede "ALERTA: Antes de enviar") saiu 1. A descrição do opcional não é citada por nenhum teste (a fixture `tests/fixtures/instalar-ajuda.txt` só traz o `release`). A T-2508 depende da T-2523, porque o portão dela mede os dois textos, e por isso passa à etapa 7: o caminho crítico vai de 7 a 9 etapas, sem tarefa nova em paralelo perdida. A ordem está na nota "O cuidado das etapas 6 e 7". O `maquina.json:689` entra nas exceções da D12 e do AC-2511.
- **O que a spec precisa absorver, na T-2509.** A T-2509 não dizia a chave `lacunas_aposentadas` do `maquina.json`, a categoria de pendência `servidor` nem o rótulo `servidor` do relatório do `atualizar`. Os três entram no contexto, na prova e no `verifica` dela, e o `docs/DOCUMENTACAO.md` ganha a exceção na D12 (as passagens são :1608-1650 e :2106-2110, longe dos trechos da guarda).
- **A linha da lista inteira do fim.** `ATUALIZAR.md:87` e `docs/DOCUMENTACAO.md:1821` e `:1862` não mostram a linha do fim, só falam em prosa da lista inteira das pendências: nada a reescrever. O fim com as duas linhas entra na T-2509 pelos blocos `tela`, com o texto real. O `CHANGELOG.md:301` descreve uma versão passada e não muda.
