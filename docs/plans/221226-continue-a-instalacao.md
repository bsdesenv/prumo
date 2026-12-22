# Continue a instalação: o fim do instalador abre o assistente, e a frase vira três palavras

> 22/12/2026 · kit `prumo` · arquivo vivo · status: aprovado em 22/12/2026 · devs: 1 ·
> Nasce do pedido do dono em 22/12/2026, ao ler o fim da instalação: a palavra "caminho", no fim da frase que se cola no assistente, confunde. Nas palavras dele, "o usuário tem que fazer o mínimo possível, pensar o mínimo possível". Entra na 1.7.0, junto com o 201226 e o 211226.
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado.

pode sair: não — aprovado em 22/12/2026; sai na 1.7.0, depois dos commits do 201226 e do 211226.

## Contexto

Hoje o instalador termina com uma lista do que falta e com uma frase para colar no assistente: `Continue a instalação do ambiente de IA. O kit: npx @bsdesenv/prumo@1.6.2 caminho`. A pessoa precisa abrir o assistente, copiar uma linha com um comando que ela não entende, colar e voltar à lista. Três coisas tiram esse trabalho dela: a frase cabe em três palavras, o instalador abre o assistente com um Enter, e o que era passo dela o assistente passa a oferecer.

O que foi medido em 22/12/2026, em projetos de teste com o kit 1.6.2 e um protótipo da skill:

- **A frase curta basta quando existe uma skill `prumo` no projeto.** Com "continue a instalação" e mais nada, o assistente usou a skill, rodou o `caminho` e leu o `COMO-REPLICAR.md` no Claude Code do terminal (2.1.322), no binário da extensão do VS Code (2.1.354), no OpenCode do terminal (1.19.5) e no servidor que o OpenCode usa no navegador. A mesma pasta, `.claude/skills/`, serve aos dois.
- **Os dois abrem já com o pedido enviado:** `claude "<frase>"` responde em 6 s, e `opencode --prompt "<frase>"`, em 14 a 22 s. O Claude Code pergunta antes se a pessoa confia na pasta, e a resposta vem marcada em "No, exit": um Enter ali fecha sem fazer nada.
- **A lacuna de modelo do OpenCode quebra o começo.** O instalador deixa `<MODELO_PRINCIPAL>` no `opencode.json` e nos agentes. Com ela, o `opencode run` e o servidor respondem erro 500 (`Model not found: <MODELO_PRINCIPAL>/.`), e todo subagente falha (`Model not found: <MODELO_LEVE>/.`). Sem as linhas, tudo funciona com o modelo que a pessoa já usa.
- **O `npm install` do OpenCode é dispensável.** O OpenCode cria sozinho o `.opencode/node_modules` ao abrir, e a trava do kit só usa módulos do próprio Node.
- **O link que abre a extensão do VS Code não serve.** `vscode://anthropic.claude-code/open?prompt=` abriu uma janela nova, sem a pasta do projeto.
- **O roteiro tropeça em quem veio pelo npm.** O segundo bloco do "Antes de tudo", no `COMO-REPLICAR.md`, só procura o kit clonado e sai com erro sem ele.

## Fora de escopo

- **Abrir o assistente no fim do `atualizar`:** a frase curta já vale lá. Abrir com um Enter fica para depois de o uso no `instalar` mostrar que ajuda.
- **Abrir a extensão do editor por link:** medido e descartado. Quem usa a extensão abre uma conversa pelo ícone.
- **Copiar a frase para a área de transferência:** não funciona igual em contêiner e em acesso remoto, e são três palavras.
- **Instalar o ambiente para outros assistentes (Codex e outros):** o kit não tem peça para eles. Quem usa um deles recebe a frase completa, como hoje.
- **OpenCode 2.x:** o kit não carrega nele. O instalador não oferece abrir e diz o motivo.
- **A versão, a tag e a publicação:** do dono.

## Decisões

- **D1. A frase curta.** Para o Claude Code e o OpenCode, a frase é "continue a instalação"; no fim do `atualizar`, "continue a atualização". Em pipe sai sempre a curta, para o texto não mudar de uma máquina para outra. A frase completa só sai no terminal, quando nenhum dos assistentes escolhidos foi achado: "Continue a instalação do ambiente de IA deste projeto. Para achar o kit, rode: npx @bsdesenv/prumo@<versão> caminho", e a mesma forma para a atualização. Pelo clone, a frase segue com a pasta do kit, porque o caminho é de cada máquina e não fica gravado no projeto.
- **D2. A skill `prumo`.** Uma peça só, `pecas/spec/prumo/SKILL.md`, com destino `.claude/skills/prumo/SKILL.md` e sinal `runtime`: entra com qualquer um dos dois assistentes. Ela continua a instalação e a atualização, atualiza para a versão nova e diz o que falta. A versão não vai escrita nela: a skill lê o `spec/_fontes/kit.json`, e assim o arquivo tem os mesmos bytes em todo projeto. A skill não dispensa confirmação nenhuma, por segurança: o curinga na versão do `npx` aprovaria outro pacote, e a permissão de pasta do OpenCode vale também para editar. Ela avisa antes que o assistente vai pedir.
- **D3. O fim no terminal mostra uma coisa só.** Com pessoa no terminal e assistente achado, a lista "Falta você" dá lugar à pergunta: "Falta o assistente ler o seu projeto e terminar a instalação. Abrir agora?". Cada assistente escolhido e achado é uma opção, a primeira já marcada, e a última é "Eu abro depois". O texto avisa: se o Claude Code perguntar se você confia na pasta, escolha "Yes". Antes de perguntar, o instalador testa cada assistente achado com `--version`, com limite de 10 s: o que não responde não é oferecido, e o fim diz isso e mostra a frase.
- **D4. Ninguém fica sem a mensagem.** Abrir não conta como terminar. A frase vai para a tela antes de o assistente abrir, com a saída: "Se ele não aparecer, aperte Ctrl+C, abra-o nesta pasta e escreva: continue a instalação". Quando ele fecha, o instalador confere de novo os arquivos do projeto. Se a parte do assistente acabou, diz "Pronto: a instalação terminou." e mostra o que sobrou para o dev, se sobrou. Em todo outro caso (não abriu, saiu com erro, travou e voltou com o Ctrl+C, ou fechou antes do fim), diz em uma linha o que houve e mostra a frase. O código de saída segue 0, porque a instalação dos arquivos deu certo.
- **D5. Onde a pessoa está trabalhando.** No terminal do editor (`TERM_PROGRAM=vscode`, que vale também para o Cursor) e com a extensão do Claude Code instalada (`~/.*/extensions/anthropic.claude-code-*`), não há pergunta: o fim manda abrir uma conversa nova pelo ícone do Claude Code e escrever a frase. A extensão também passa a contar como "Claude Code nesta máquina" na primeira tela.
- **D6. Nenhum assistente achado.** O fim diz "Não achei o Claude Code nem o OpenCode nesta máquina" (só o que foi escolhido entra na frase), mostra a frase completa para copiar e a lista, como hoje.
- **D7. No OpenCode, o recomendado é o modelo que a pessoa já usa.** Sem modelo escolhido, o `opencode.json` e os agentes do projeto ficam sem a linha do modelo, e nada fica pendente. Quando alguém escolhe um, a linha entra. As peças do kit seguem com a lacuna, que diz o papel de cada agente: quem a tira ou a preenche é a instalação. No Claude Code nada muda, porque lá existe recomendado para cada papel.
- **D8. O `npm install` do OpenCode sai** do "Falta você", do `problemas` e dos dois roteiros. O `npm install` da conferência de mensagem de commit fica: é outra dependência, e sem ela o commit é recusado.
- **D9. O que era passo do dev o assistente oferece,** um de cada vez, em linguagem simples e com o sim dele. O que só o dev pode fazer, como criar o repositório privado e confirmar o endereço, o assistente explica na hora.
- **D10. Sem pessoa no terminal, nada pergunta e nada abre:** saída em pipe, `--recomendado`, `--sem-perguntas`, `--simular` e a chamada feita pelo `atualizar` seguem com a lista de hoje e com a frase da D1.

## Histórias

### US-2700 — A frase curta basta

Como `dev que acabou de instalar`, quero dizer só "continue a instalação" ao assistente, para não copiar um comando que não entendo.

#### AC-2700 — A skill `prumo` está no projeto e acha o kit

- **Dado** um projeto instalado com o Claude Code, com o OpenCode ou com os dois
- **Quando** o assistente recebe "continue a instalação" numa conversa nova
- **Então** existe `.claude/skills/prumo/SKILL.md`, igual byte a byte à peça do kit e sem número de versão, e o comando que ela manda montar com o `versao` do `kit.json` imprime a pasta do kit
- **E** o `atualizar --aplicar` leva a skill a um projeto da 1.6.2, e um projeto só com OpenCode não passa a ser lido como projeto com Claude Code por causa dela

Verificação:
1. `python3 tests/skill-prumo.test.py`
2. `python3 tests/atualizar.test.py && python3 tests/instalar.test.py`

#### AC-2701 — A frase é a mesma em toda superfície

- **Dado** o fim do `instalar`, o fim do `atualizar`, o README, o site, a documentação e o `COMO-REPLICAR.md`
- **Quando** alguém procura o que dizer ao assistente
- **Então** lê "continue a instalação" ou "continue a atualização", em pipe sempre assim, e o comando com `caminho` só aparece no terminal de quem não tem nenhum dos assistentes escolhidos
- **E** pelo clone a frase traz a pasta do kit

Verificação:
1. `python3 tests/instalar-fim.test.py && python3 tests/instalar-saida.test.py && python3 tests/atualizar.test.py`
2. `git grep -n -e 'O kit: npx' -e '"O kit: "' -- README.md COMO-REPLICAR.md docs/DOCUMENTACAO.md docs/site instalador; test $? -eq 1`

### US-2701 — O Enter que termina a instalação

Como `dev que acabou de instalar`, quero que o instalador abra o assistente para mim, para não ter de saber o próximo passo.

#### AC-2702 — O Enter abre o assistente achado, já com o pedido

- **Dado** uma instalação no terminal, com perguntas, e o Claude Code ou o OpenCode no PATH
- **Quando** a pessoa aperta Enter na pergunta do fim
- **Então** o assistente abre no mesmo terminal, na pasta do projeto, com a frase já enviada (`claude "<frase>"` ou `opencode --prompt "<frase>"`), sem as variáveis `npm_*` e `INIT_CWD` que o npx pôs no ambiente
- **E** com os dois escolhidos e achados há uma opção para cada um, e "Eu abro depois" mostra a frase e não abre nada

Verificação:
1. `grep -qF 'um assistente: argumento, pasta e ambiente' tests/instalar-abrir.test.py && python3 tests/instalar-abrir.test.py`
2. `grep -qF 'dois assistentes: três opções' tests/instalar-abrir.test.py && python3 tests/instalar-abrir.test.py`

#### AC-2703 — Ninguém fica sem a mensagem

- **Dado** o assistente oferecido ou aberto pelo instalador
- **Quando** ele fecha, não abre, sai com erro ou trava sem mostrar nada
- **Então** sai "Pronto: a instalação terminou." só quando a conferência dos arquivos mostra que a parte do assistente acabou; em todo outro caso saem uma linha que diz o que houve e a frase para continuar
- **E** a frase já está na tela antes de o assistente abrir, com o aviso do Ctrl+C; o Ctrl+C num assistente travado volta ao instalador, e o terminal volta ao modo de antes
- **E** o assistente que não responde ao `--version` em 10 s não é oferecido: o fim diz isso e mostra a frase

Verificação:
1. `grep -qF 'a volta diz se terminou' tests/instalar-abrir.test.py && python3 tests/instalar-abrir.test.py`
2. `grep -qF 'o que abre e trava: a frase já estava na tela' tests/instalar-abrir.test.py && python3 tests/instalar-abrir.test.py`
3. `grep -qF 'o que não responde ao --version não é oferecido' tests/instalar-abrir.test.py && python3 tests/instalar-abrir.test.py`

#### AC-2704 — No editor com a extensão, o fim manda abrir pelo ícone

- **Dado** o instalador no terminal do editor e a extensão do Claude Code instalada
- **Quando** a instalação termina
- **Então** não há pergunta, e o fim manda abrir uma conversa nova pelo ícone do Claude Code e escrever "continue a instalação"
- **E** com a extensão e sem o comando `claude`, a primeira tela já marca o Claude Code como encontrado

Verificação:
1. `grep -qF 'no editor com a extensão não há pergunta' tests/instalar-abrir.test.py && python3 tests/instalar-abrir.test.py`
2. `python3 tests/assistentes.test.py`

#### AC-2705 — Sem nenhum dos dois, a frase completa

- **Dado** uma máquina sem o assistente escolhido, ou só com o OpenCode 2.x
- **Quando** a instalação termina no terminal
- **Então** o fim diz qual não achou (ou que o OpenCode 2.x não carrega o kit), mostra a frase completa para copiar e a lista do que falta

Verificação:
1. `python3 tests/assistentes.test.py && python3 tests/instalar-abrir.test.py`

#### AC-2706 — Sem pessoa no terminal, nada pergunta

- **Dado** a saída em pipe, o `--recomendado`, o `--sem-perguntas`, o `--simular` ou a chamada pelo `atualizar`
- **Quando** o instalador roda com o assistente na máquina
- **Então** nenhum assistente abre, nenhuma pergunta aparece, e o texto em pipe não muda de uma máquina para outra

Verificação:
1. `python3 tests/instalar-abrir.test.py && python3 tests/instalar-cli.test.py`

### US-2702 — O OpenCode pronto sem passo a mais

Como `dev que usa o OpenCode`, quero que ele funcione logo depois da instalação, para não escolher modelo nem rodar comando antes de começar.

#### AC-2707 — Sem modelo escolhido, nenhuma lacuna

- **Dado** uma instalação com o OpenCode e sem modelo escolhido para ele
- **Quando** ela termina
- **Então** o `opencode.json` e os `.opencode/agents/*.md` não têm `<MODELO_` nem linha de modelo, nada disso aparece como pendência, e a tela do Recomendado diz que o OpenCode usa o modelo que a pessoa já usa
- **E** `--modelo opencode:<papel>=<id>` escreve a linha nos arquivos daquele papel, mesmo depois; o `atualizar` e o `remover` não tratam a falta da linha como mudança do projeto; num projeto antigo com a lacuna, a etapa `modelos` a tira

Verificação:
1. `python3 tests/modelos.test.py && python3 tests/instalar-pendencias.test.py`
2. `python3 tests/remocao.test.py && python3 tests/atualizar.test.py`

#### AC-2708 — O `npm install` do OpenCode não é mais pedido

- **Dado** uma instalação com o OpenCode, sem `.opencode/node_modules`
- **Quando** o fim, o `--simular` e o `problemas` listam o que falta
- **Então** nenhum deles pede o `npm install` do OpenCode, nem o `COMO-REPLICAR.md`, nem o `ATUALIZAR.md`

Verificação:
1. `python3 tests/instalar-fim.test.py && python3 tests/instalar-passos.test.py && python3 tests/problemas.test.py`
2. `git grep -n -e 'cd .opencode && npm install' -e 'npm install em .opencode' -e 'opencode-npm' -- instalador PROBLEMAS.md COMO-REPLICAR.md ATUALIZAR.md; test $? -eq 1`

### US-2703 — O assistente leva até o fim

Como `dev sem conhecimento do kit`, quero que o assistente conduza o que falta, para só responder sim ou não.

#### AC-2709 — O roteiro funciona pelo npm e oferece o que era passo do dev

- **Dado** um projeto instalado pelo npm, numa máquina sem o kit clonado
- **Quando** o assistente segue o `COMO-REPLICAR.md`
- **Então** todo bloco que procura o kit o acha pelo npx, e o de trazer o kit em dia só vale pelo clone
- **E** o último passo manda oferecer ao dev, um de cada vez e com o sim dele, o que o `--simular` ainda lista, e o do OpenCode oferece um modelo mais barato para as tarefas simples

Verificação:
1. `grep -qF 'sem clone, todo bloco acha o kit pelo npx' tests/roteiro.test.sh && sh tests/roteiro.test.sh`
2. `grep -qF 'Oferecer ao dev o que ficou com ele' COMO-REPLICAR.md && sh tests/roteiro.test.sh`

#### AC-2710 — Quem chega lê o caminho novo

- **Dado** o README, o site e a documentação
- **Quando** alguém procura como terminar a instalação
- **Então** lê que é um Enter; pelo editor, uma conversa nova com "continue a instalação"; e, sem nenhum dos dois assistentes, a frase completa que o instalador mostra
- **E** as telas de exemplo são a saída real

Verificação:
1. `git grep -l 'continue a instalação' -- README.md docs/site/index.html docs/DOCUMENTACAO.md | wc -l | grep -qx 3`
2. `python3 tests/doc-telas.test.py && python3 tests/gerar-demonstracoes.test.py && python3 manutencao/gerar-demonstracoes.py --conferir`

## Notas técnicas

- **Abrir:** um subprocesso com a entrada, a saída e o erro do próprio terminal, na pasta do projeto. O pai guarda o estado do terminal (`termios.tcgetattr`) e o devolve na volta. O SIGINT do pai vai a uma função vazia, e não a `SIG_IGN`: o filho herdaria o `SIG_IGN`.
- **Cadeia do npx:** `npx`, `node bin/prumo.mjs`, `python3 instalar.py` e o assistente ficam no mesmo grupo de processos. O teste cobre o Ctrl+C antes de o assistente entrar em modo cru e o Ctrl+Z dentro dele: se o Ctrl+Z prender o terminal, o pai para junto (`os.waitpid` com `WUNTRACED`).
- **O que trava com o teclado preso:** um assistente que entra em modo cru e para de ler o teclado não recebe o Ctrl+C, e o instalador não tem como saber. A frase já apareceu na pergunta e na linha de antes de abrir, e rodar o `instalar` de novo a mostra outra vez.
- **Conferir na volta:** `pendencias_do_estado(ctx, acoes, motor)` de novo, e `passos.separar(...)` divide o que é do assistente e o que é do dev. "Terminou" é a parte do assistente vazia; o que sobra para o dev não impede.
- **Testes com terminal:** `PRUMO_CLAUDE` e `PRUMO_OPENCODE` apontam para binários falsos, que gravam os argumentos, a pasta e o ambiente que receberam. Com `PRUMO_SEM_DETECCAO` o fim é o da D6. A pasta da extensão é procurada a partir do `HOME` do teste.
- **Versão no `kit.json`:** vem com "v" (`v1.6.2`), e o comando a quer sem.
- **Só um arquivo por skill:** o OpenCode lê `.claude/skills/` e `.opencode/skills/`; duas cópias dariam nome repetido.
- **Linha da 1.7.0:** os commits de código deste plano entram no ramo `lancamento/1.7.0` depois dos do 211226, sem `docs/plans/` e sem a guarda.

## Suposições

- Quem instala tem o Node, porque chegou pelo npx; o clone é de quem desenvolve o kit e segue com a frase que traz a pasta.
- A pasta de extensões do editor segue o padrão `~/.<editor>/extensions` (VS Code, o servidor remoto dele, Insiders, Cursor e Windsurf). Fora dele, a pessoa cai na pergunta do terminal ou na frase, e nada quebra.

## Perguntas em aberto

Nenhuma.

## Grafo de execução

```plano
limite: 3
devs: 1
justificativa: 6 tarefas em 3 etapas; a skill, o OpenCode sem passo a mais e a detecção têm arquivos que não se cruzam e abrem juntos; o fim que abre o assistente precisa da skill e da detecção, e o roteiro precisa do que o OpenCode deixou de pedir; os textos de quem chega fecham a fase, com as telas reais

### T-2700 — A skill `prumo` acha o kit com a frase curta [concluida]
- refs: AC-2700
- depende: -
- escreve: docs/DOCUMENTACAO.md, docs/site/index.html, maquina.json, pecas/mcp/opencode.json, pecas/spec/prumo/SKILL.md, tests/skill-prumo.test.py
- justificativa_pleno: resta decidir que confirmação cada assistente dispensa e provar que a dispensa não alcança nada além do kit
- possui: -
- le: -
- contexto: a D1 e a D2; maquina.json (a peça `consumo`, como molde, com `sinal: runtime`, sem `opcional` e com `core: true`); instalador/copias.py (`_vale`: o sinal `runtime`); instalador/respostas.py (`detectados`, perto da linha 190: arquivo de sinal `runtime` em `.claude/` não conta como Claude Code); pecas/mcp/opencode.json (a chave de permissão, para a leitura da pasta do pacote no cache do npx); docs/DOCUMENTACAO.md (a lista de skills e as contagens de arquivos) e docs/site/index.html (gerado por `python3 manutencao/gerar-demonstracoes.py`). O conteúdo da skill, em cinco itens: achar a pasta do kit (a do pedido, se ele a diz; senão `versao` do `spec/_fontes/kit.json`, sem o "v", em `npx --yes @bsdesenv/prumo@<versao> caminho`, cuja última linha é a pasta; se falhar, perguntar ao dev); continuar a instalação pelo `COMO-REPLICAR.md`, a partir do "Retomar"; continuar a atualização pelo `ATUALIZAR.md`; atualizar com `latest` no lugar da versão; e dizer o que falta com `instalar.py --projeto . --simular`, em linguagem simples. A descrição cita "continue a instalação" e diz que não serve para instalar biblioteca nem programa
- prova: ANTES, o projeto não tem a skill e a frase curta não acha o kit; DEPOIS, a instalação só com Claude Code, só com OpenCode e com os dois deixa a mesma skill em `.claude/skills/prumo/`, sem número de versão; a segunda rodada do instalador num projeto só com OpenCode segue só com OpenCode; o `atualizar --aplicar` leva a skill a um projeto sem ela; e nenhum arquivo instalado ganha permissão nova
- verifica: python3 tests/skill-prumo.test.py && python3 tests/instalar.test.py && python3 tests/atualizar.test.py && python3 tests/doc-telas.test.py && python3 manutencao/gerar-demonstracoes.py --conferir
- executor: pleno
- decidir: pergunta: que confirmação a skill dispensa em cada assistente: só o comando `caminho` | o comando e a leitura da pasta do kit | nenhuma, com o motivo no retorno, se a dispensa não funcionar no assistente real

### T-2701 — O OpenCode funciona sem escolher modelo e sem `npm install` [concluida]
- refs: AC-2707, AC-2708
- depende: -
- escreve: PROBLEMAS.md, instalador/modelos.py, instalador/passos.py, instalador/pendencias.py, instalador/perguntas.py, instalador/problemas.py, instalador/remocao.py, instalador/tela/instalacao.py, instalar.py, tests/instalar-fim.test.py, tests/instalar-linguagem.test.py, tests/instalar-passos.test.py, tests/instalar-pendencias.test.py, tests/modelos.test.py, tests/problemas.test.py, tests/remocao.test.py
- justificativa_pleno: a falta da linha muda o que o `atualizar`, o `remover` e as pendências comparam, e cada leitor precisa ser conferido
- possui: -
- le: -
- contexto: a D7 e a D8. As peças do kit não mudam: a lacuna diz o papel de cada agente. instalar.py (linhas 119 a 123: a ação `modelos` só nasce com escolha, e por isso a lacuna fica); instalador/modelos.py (`trocar_model`, que hoje devolve None sem a linha; `_opencode_json`, com `model`, `small_model` e o `explore`; `aplicar`, que pula o assistente sem escolha); instalador/remocao.py (linhas 214 a 233: compara o arquivo do projeto com o do kit e leria a falta da linha como edição do dev); instalador/pendencias.py (as pendências "modelo ... sem resposta", perto da 185, e a do `.opencode/node_modules`, na 212); instalador/passos.py (`T_NPM`, `COMANDO_NPM`, `T_SEM_RECOMENDADO`); instalador/problemas.py (o caso `opencode-npm`, na 282), o PROBLEMAS.md, que é gerado dele pelo comando da linha 4 e comparado byte a byte, e instalador/tela/instalacao.py (a linha 264, que o cita); instalador/perguntas.py (`_previa_recomendado` e o texto da entrada, perto das linhas 318 e 460). Só o OpenCode muda; o Claude Code sem escolha segue pendente. O `npm install` da conferência de mensagem de commit não é tocado
- prova: ANTES, a instalação com OpenCode e sem modelo deixa `<MODELO_PRINCIPAL>` no `opencode.json` e pede o modelo e o `npm install`; DEPOIS, nenhuma lacuna, nenhuma das duas pendências, a escolha posterior escreve a linha só nos arquivos do papel, o `remover` e o `atualizar` tratam o arquivo como o do kit, e o projeto antigo perde a lacuna na etapa `modelos`
- verifica: python3 tests/modelos.test.py && python3 tests/instalar-pendencias.test.py && python3 tests/instalar-passos.test.py && python3 tests/instalar-fim.test.py && python3 tests/instalar-linguagem.test.py && python3 tests/problemas.test.py && python3 tests/remocao.test.py && python3 tests/atualizar.test.py
- executor: pleno
- decidir: pergunta: onde a linha entra no cabeçalho do agente quando a escolha vem depois: logo abaixo do `mode` | no fim do cabeçalho

### T-2702 — O instalador reconhece os assistentes e onde a pessoa trabalha [concluida]
- refs: AC-2704, AC-2705
- depende: -
- escreve: instalador/acoes.py, instalador/assistentes.py, instalador/borda/projeto.py, instalador/respostas.py, tests/arquitetura.test.py, tests/assistentes.test.py
- possui: -
- le: -
- contexto: a D5 e a D6. O módulo novo fica fora da borda, ao lado do acoes.py, porque a tela o usa e não pode importar da borda (tests/arquitetura.test.py, regra 6). As funções: `binario(runtime)`, o caminho no PATH, com `PRUMO_CLAUDE` e `PRUMO_OPENCODE` trocando o nome; `extensao_do_claude()`, se existe `~/.*/extensions/anthropic.claude-code-*`; `na_maquina()`, a lista de hoje mais o Claude Code achado pela extensão; `no_editor()`, `TERM_PROGRAM=vscode` com a extensão; `versao(runtime)`, a saída de `<binário> --version` com limite de 10 s, ou None se não respondeu; `para_abrir(runtimes)`, os escolhidos que responderam, sem o OpenCode da 2.x; `nao_respondem(runtimes)`, os que têm binário e não responderam; e `nao_achados(runtimes)`. Com `PRUMO_SEM_DETECCAO`, todas respondem vazio ou falso. instalador/acoes.py (`na_maquina`, na linha 70, muda de casa, sem deixar cópia) e quem a chama (instalador/respostas.py, na 183, de onde o instalar.py e as linhas 385 e 458 a usam). O respostas.py está em 596 linhas, e o teto é 600. O `opencode_2` de instalador/borda/projeto.py (linhas 80 a 95) passa a usar a `versao`, para a conta da 2.x morar num lugar só
- prova: ANTES, uma máquina só com a extensão do Claude Code aparece sem Claude Code; DEPOIS, ela aparece com ele, o terminal do editor com a extensão é reconhecido, o do editor sem a extensão e o terminal comum com a extensão não são, o OpenCode 2.x e o binário falso que não responde ao `--version` não entram no que dá para abrir, e com `PRUMO_SEM_DETECCAO` nada é achado
- verifica: python3 tests/assistentes.test.py && python3 tests/arquitetura.test.py && python3 tests/instalar-perguntas.test.py && python3 tests/instalar-cli.test.py && python3 tests/atualizar.test.py
- executor: mecanico
- decidir: -

### T-2703 — O fim pergunta, abre o assistente e confere na volta [concluida]
- refs: AC-2701, AC-2702, AC-2703, AC-2704, AC-2705, AC-2706
- depende: T-2700, T-2701, T-2702
- motivo_depende: T-2700 a frase curta só vale com a skill no projeto; T-2701 as duas escrevem o instalar.py, o instalador/tela/instalacao.py e os testes do fim; T-2702 a pergunta usa o que o módulo de assistentes responde
- escreve: atualizar.py, docs/DOCUMENTACAO.md, docs/site/index.html, instalador/tela/abrir.py, instalador/tela/fim.py, instalador/tela/instalacao.py, instalador/tela/relatorio.py, instalar.py, tests/atualizar-caracterizacao/base.py, tests/atualizar.test.py, tests/doc-telas.test.py, tests/instalar-abrir.test.py, tests/instalar-cli.test.py, tests/instalar-fim.test.py, tests/instalar-linguagem.test.py, tests/instalar-saida.test.py
- justificativa_pleno: abrir um programa de tela cheia a partir de outro, com sinais e estado do terminal, tem mais de um jeito de dar errado
- possui: -
- le: -
- contexto: a D1, a D3, a D4, a D5, a D6 e a D10, e as Notas técnicas; instalar.py (`_executar_tela`, linhas 705 a 735, e `_executar`, até a 763; `interativo`, na 546); instalador/tela/fim.py (`texto_frase`, `frase`, `imprimir_fim`); instalador/tela/relatorio.py (`frase_de_atualizacao`, na 97) e instalador/tela/instalacao.py (`simular_tela`, na 445); instalador/terminal.py (a pergunta de uma opção, como as telas do começo a usam); tests/instalar-auditoria/driver.py (`Sessao`, o terminal de mentira). atualizar.py (`fechar_relatorio`, na 494, que imprime a frase da atualização). A lista de hoje segue no pipe, nas opções sem pergunta e quando nenhum escolhido é achado. A frase é a da D1: em pipe, sempre a curta; no terminal, a completa só sem nenhum escolhido na máquina. O que mudar de texto acompanha nos blocos `tela` da documentação e no site, que são a saída real
- prova: ANTES, o fim no terminal mostra a lista e a frase com `caminho`; DEPOIS, com um `claude` falso no PATH, o Enter o abre na pasta do projeto com um argumento só, a frase, e sem `npm_*` nem `INIT_CWD`; com os dois há três opções; o falso que completa o projeto dá "Pronto: a instalação terminou."; o que sai sem fazer nada, o que sai com erro, o que não existe e o que não responde ao `--version` mostram a linha certa e a frase; com o que abre e trava, a frase já estava na tela, o Ctrl+C volta ao instalador e o terminal volta ao modo de antes; no editor com a extensão e sem nenhum achado não há pergunta; o pipe sai igual com e sem o assistente na máquina; e o fim do `atualizar` traz "continue a atualização" em pipe e a frase completa no terminal sem assistente
- verifica: python3 tests/instalar-abrir.test.py && python3 tests/instalar-fim.test.py && python3 tests/instalar-saida.test.py && python3 tests/instalar-cli.test.py && python3 tests/instalar-linguagem.test.py && python3 tests/doc-telas.test.py && python3 tests/atualizar.test.py && python3 tests/atualizar-caracterizacao.test.py && python3 tests/arquitetura.test.py && python3 manutencao/gerar-demonstracoes.py --conferir
- executor: pleno
- decidir: pergunta: o que o instalador faz com o Ctrl+Z do assistente, medido no terminal de mentira pela cadeia do npx: para junto com ele (`WUNTRACED`) | nada, se o shell voltar sozinho

### T-2704 — O roteiro funciona pelo npm e o assistente oferece o que falta [concluida]
- refs: AC-2708, AC-2709
- depende: T-2700, T-2701
- motivo_depende: T-2700 o "Retomar" cita a skill; T-2701 o roteiro deixa de pedir o modelo do OpenCode e o `npm install`
- escreve: ATUALIZAR.md, COMO-REPLICAR.md, tests/roteiro.test.sh
- possui: -
- le: -
- contexto: a D7, a D8 e a D9; COMO-REPLICAR.md (o "Retomar", linhas 12 a 27, com a frase velha na 23; o "Antes de tudo", linhas 31 a 48, cujo segundo bloco só acha o kit clonado; as lacunas de modelo, nas linhas 85 a 90, 335 e 341; o `npm install` do OpenCode, nas linhas 308 e 311; o "Como saber se deu certo", na 538); ATUALIZAR.md (as lacunas de modelo, nas linhas 163, 164 e 307, e o `npm install` do OpenCode, nas 234 e 237). O `npm install` das linhas 448 e 453 do COMO-REPLICAR.md é da conferência de mensagem de commit e fica; tests/roteiro.test.sh (o molde dos casos que rodam os blocos do roteiro). O último passo do roteiro passa a ser "Oferecer ao dev o que ficou com ele": rodar o `--simular`, explicar cada item em linguagem simples, um de cada vez, e fazer o que ele aceitar; criar o repositório privado e confirmar o endereço são dele, e o assistente mostra como
- prova: ANTES, o segundo bloco do "Antes de tudo" sai 1 sem o kit clonado, e os roteiros pedem o modelo do OpenCode e o `npm install` dele; DEPOIS, com um `npx` falso que imprime a pasta do kit e sem clone, todo bloco que procura o kit o acha, nenhum pedido velho sobra, e o último passo existe
- verifica: sh tests/roteiro.test.sh && python3 tests/doc-comandos.test.py && python3 tests/raiz.test.py && python3 tests/sem-stack.test.py && sh tests/portabilidade.test.sh
- executor: mecanico
- decidir: -

### T-2705 — README, site, documentação e o rascunho do CHANGELOG [concluida]
- refs: AC-2701, AC-2710
- depende: T-2703, T-2704
- motivo_depende: T-2703 as telas de exemplo são a saída real do fim novo, e as duas escrevem a documentação e o site; T-2704 a documentação descreve o roteiro novo
- escreve: README.md, docs/DOCUMENTACAO.md, docs/plans/221226-continue-a-instalacao/changelog-1.7.0.md, docs/site/index.html, manutencao/gerar-demonstracoes.py, tests/gerar-demonstracoes.test.py
- justificativa_pleno: o texto de quem chega muda de "cole a frase" para "dê Enter", e a demonstração do site ganha um passo que hoje não existe
- possui: -
- le: -
- contexto: a D1, a D3, a D5 e a D6; README.md (a frase, na linha 107); docs/DOCUMENTACAO.md (o fim da instalação, perto das linhas 1863, 1914 e 1974; as lacunas de modelo, na 1777; a lista de skills); docs/site/index.html (o passo "Cole a frase do fim no agente" e as linhas 449 e 488); manutencao/gerar-demonstracoes.py (os cenários do site, e o comentário da linha 293, que cita a casa antiga do `na_maquina`); docs/plans/211226-montagem-de-plano/changelog-1.7.0.md (o formato do rascunho). Linguagem de quem chega: frase curta, sem nome interno
- prova: ANTES, o README, o site e a documentação mandam copiar a frase com `caminho`; DEPOIS, os três dizem Enter, conversa nova pelo ícone do editor ou a frase completa, conforme o caso, as telas são a saída real, e o rascunho do CHANGELOG traz as entradas desta fase
- verifica: python3 tests/doc-telas.test.py && python3 tests/gerar-demonstracoes.test.py && python3 manutencao/gerar-demonstracoes.py --conferir && python3 tests/doc-comandos.test.py && sh manutencao/verificar-generico.sh
- executor: pleno
- decidir: pergunta: até onde a demonstração do site vai, sem inventar saída que não foi capturada: termina na pergunta do fim | mostra também a linha da volta, capturada com o assistente falso dos testes
```

## Emenda 1

> 22/12/2026 · decisões da sessão, que não mudam AC nem decisão do plano · nasce da 1ª rodada da prova real, que passou nos seis casos e mostrou quatro pontos que atrapalham a pessoa. Conferida pela sessão, sem juiz: a prova é o portão.

- **E1. O sinal de consumo espera a instalação terminar** (9843e43). Na primeira conversa do Claude Code num projeto recém-instalado, o aviso do começo da sessão lançava um subagente para conferir a tabela de preço antes de tudo: US$ 0,20 dos US$ 0,23 da sessão. Com o `spec/_fontes/kit.json` e sem o `spec/produto.md`, ele fica calado e volta na conversa seguinte à instalação.
- **E2. A pessoa sabe de antemão que o assistente vai pedir para ler o kit** (14521c6). Os dois assistentes pedem licença para ler a pasta do kit, que fica fora do projeto. A pergunta do fim avisa que pode aceitar, e a skill manda avisar antes da primeira leitura.
- **E3. Nenhuma palavra cortada nas telas do `ambiente`** (77f22fe). A recusa do `ambiente enviar` sem servidor e o `ambiente --help` passavam de 80 colunas.
- **E4. Sem nenhum dos dois, o fim fala do assistente que a pessoa usa** (8bba255). Ele dizia que não achou o Claude Code nem o OpenCode e, na linha seguinte, mandava abrir um deles.

## Rollback

- Cada tarefa tem o seu commit e se reverte sozinha, na ordem inversa. Reverter a T-2703 devolve a lista e a frase longa; a skill pode ficar, porque só age quando chamada.
- Se a skill sair depois de publicada, o destino dela entra em `aposentadas` do `maquina.json`, para o `atualizar` a recolher.

## Fecho

No fim da fase:

1. `sh testar.sh` verde como portão, e o CI das três células verde: o terminal de mentira muda no Python 3.8 e no macOS.
2. `sh pecas/scripts/verificar-plano.sh docs/plans/221226-continue-a-instalacao.md` sem FALHA.
3. A prova real, nos dois assistentes, com o kit instalado pelo pacote (`npm pack`) e um `npx` de apoio que troca a versão publicada pelo pacote: instalar com o Recomendado, dar Enter, ver o assistente abrir, achar o kit e ler o roteiro, fechar e ler a linha da volta. E a frase curta no servidor que o OpenCode usa no navegador. Teto de US$ 3.
4. O dono testa pela extensão do VS Code, no terminal do editor, e lê as telas que o 201226 deixou para cá (Fecho dele, item 7): o Recomendado, o fim, o `ambiente enviar` sem servidor, os cinco `--help` e o passo do `COMO-REPLICAR.md` que propõe a stack.
5. `python3 pecas/claude/medir-consumo.py`, colado na `## Execução`.

### NÃO CONFERIDO

- A extensão do Claude Code usada pela interface do VS Code: foi testado o binário dela, e não a janela (item 4 do Fecho).
- O OpenCode aberto no navegador: foi testado o servidor que ele usa, e não a página.

## Comunicados

Nenhum caso até agora.
- **C-221226-1141-221226-continue-a-instalacao → 221226-continue-a-instalacao:** @4cfdcaa MONTAGEM escreve-sem-o-teste: o escreve da T-2703 lista tests/atualizar-caracterizacao/base.py, que é congelado por blob e não muda, e não lista bin/prumo.mjs, instalador/assistentes.py, tests/atualizar-caracterizacao.test.py, tests/atualizar-instancias.test.py, tests/instalar.test.py e tests/instalar-auditoria/medir.py, que conferiam a frase antiga ou a cadeia do npx; os dois testes também faltam no verifica

## Execução

- Linha de base (22/12/2026, no 72b9848, antes da primeira tarefa): `testar: 142 harnesses verdes em 420s`, saída 0.
- As seis tarefas (22/12/2026), um commit por tarefa: T-2700 (9536de4, com a correção do juiz no 8cefa20), T-2701 (10e265d), T-2702 (08c8d67), T-2704 (edbd52b), T-2703 (04fecc8) e T-2705 (da57ad3). A fase parou duas vezes no limite de uso da conta e foi retomada pela linha `retomar`, com a árvore suja, sem refazer nada.
- CI no da57ad3 (rodada 51093940832): Ubuntu 24.04 verde; Ubuntu 22.04 vermelho só no `assumir.test.sh`; macOS cancelado por causa dele. A causa não é deste plano: desde o git 2.54, a manutenção automática que o `fetch` e o `commit` disparam apaga worktree órfão, e corria contra o worktree temporário do `assumir`. Conserto no 359004d, com caso no harness, e portão nele: `testar: 145 harnesses verdes em 523s`, saída 0.
- Prova real (Fecho, item 3), 1ª rodada, no da57ad3, com o kit instalado pelo pacote, o Claude Code 2.1.322 e o OpenCode 1.19.5: seis casos de seis. Nos dois assistentes, o Enter abriu com a frase, a skill achou o kit e leu o roteiro, e a volta disse que ele fechou antes de terminar; o ambiente chegou sem `npm_*` nem `INIT_CWD`, e o terminal voltou igual. O assistente travado voltou com o Ctrl+C, com a frase já na tela. No editor não houve pergunta; sem nenhum dos dois saiu a frase completa; e o servidor que o OpenCode usa no navegador respondeu 200 sem modelo no pedido. Custo: US$ 0,27.
- Portão no 77f22fe, com o conserto do CI e a Emenda 1: `testar: 145 harnesses verdes em 626s`, saída 0, com a prova real rodando na mesma máquina.

## Conferência

Painel do plano, antes da aprovação (22/12/2026). O validador pede 2 juízes: coerência e execução, sobre o plano, e trava e segurança, sobre o diff da T-2700 depois da etapa 1.

- coerência e execução · sonnet · 2 BLOQUEIA, 3 CORRIGE, 1 NOTA
- Aceitos: os seis. O plano mandava apagar o `npm install` da conferência de mensagem de commit, que é outra dependência; a frase em pipe era uma na D1 e outra na T-2703; a T-2701 não listava `instalar.py`, `remocao.py`, `problemas.py` nem `instalacao.py`; o AC-2701 não provava a frase da atualização; e o módulo dos assistentes não pode morar na borda, porque a tela o usa.
- Rebatidos: nenhum.
- Ao dono: nenhum.
- Do dono, ao ler o resumo: o instalador podia achar que abriu e deixar a pessoa parada, sem mensagem. A D3, a D4 e o AC-2703 passaram a cobrir isso.
- Fechamento: sonnet · os seis fecharam, e ele achou 1 CORRIGE novo (o `PROBLEMAS.md`, gerado do `problemas.py`, fora do `escreve` da T-2701) e 1 NOTA (um comentário do `gerar-demonstracoes.py`). Os dois estão corrigidos, sem segunda rodada.

Juiz de trava, sobre o diff da T-2700 (9536de4), depois da etapa 1 e antes da 2 (22/12/2026).

- trava e segurança · opus · 0 BLOQUEIA, 1 CORRIGE, 2 NOTA
- Aceitos: o CORRIGE, no 8cefa20. A skill punha o `versao` do `spec/_fontes/kit.json` no `npx` sem conferir a forma: outro pacote, um endereço de git, um `.tgz` remoto ou um texto com `;` iriam direto ao comando, e no OpenCode o shell roda sem perguntar. Agora ela só roda com três números separados por ponto; em outra forma, pergunta ao dev. O caso novo do `tests/skill-prumo.test.py` falha sem a frase. Efeito aceito: a versão de clone (`v1.6.2-3-g...`) passa a perguntar direto.
- Rebatidos: a NOTA 2, porque a pasta dita no pedido vem do próprio dev, e aceitá-la como está não é achado.
- Ao dono: a NOTA 1. A D2 ainda diz que a skill dispensa a confirmação do `caminho` e da leitura da pasta do kit, e a `prova` da T-2700 cita "a permissão nova do OpenCode"; a entrega não tem nenhuma das duas. Resolvido em 22/12/2026: a sessão alinhou a D2 e a `prova` à entrega, pelo motivo de segurança, e avisou o dono.
- LIMITE: o juiz não rodou o `tests/skill-prumo.test.py`, porque o modo automático negou o comando de clone na pasta temporária. O teste roda no portão.
- Fechamento: não há, porque não houve BLOQUEIA.
