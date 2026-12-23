# Continue a instalação: o fim do instalador abre o assistente, e a frase vira três palavras

> 22/12/2026 · kit `prumo` · arquivo vivo · status: concluído em 23/12/2026 (aprovado em 22/12/2026, publicado na 1.7.0) · devs: 1 ·
> Nasce do pedido do dono em 22/12/2026, ao ler o fim da instalação: a palavra "caminho", no fim da frase que se cola no assistente, confunde. Nas palavras dele, "o usuário tem que fazer o mínimo possível, pensar o mínimo possível". Entra na 1.7.0, junto com o 201226 e o 211226.
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado.

pode sair: sim — saiu na 1.7.0, em 23/12/2026, junto com o 201226 e o 211226.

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

- **D1. A frase curta.** Para o Claude Code e o OpenCode, a frase é "continue a instalação do prumo"; no fim do `atualizar`, "continue a atualização do prumo" (texto da E17). Em pipe sai sempre a curta, para o texto não mudar de uma máquina para outra. A frase completa só sai no terminal, quando nenhum dos assistentes escolhidos foi achado: "Continue a instalação do prumo: leia .claude/skills/prumo/SKILL.md e siga.", e a mesma forma para a atualização. Pelo clone, a frase segue com a pasta do kit, porque o caminho é de cada máquina e não fica gravado no projeto.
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
- **Então** lê "continue a instalação do prumo" ou "continue a atualização do prumo", em pipe sempre assim, e a frase completa, com o arquivo da skill, só aparece no terminal de quem não tem nenhum dos assistentes escolhidos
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

## Emenda 2

> 22/12/2026 · decisões da sessão, que não mudam AC nem decisão do plano, menos a E17, que o dono pediu e aprovou e que muda a D1 e o AC-2701 · a primeira rodada nasce de duas provas: a instalação até o fim com o Claude Code real e a atualização de quem usa a 1.6.2 publicada. O dono pediu "deixar tudo pronto, com certeza de funcionamento". Os juízes estão em `## Conferência da emenda 2`.

- **E5. "Pronto" sai quando a instalação de fato terminou** (0126825, 525e0c3 e d49aba0). A lista de lacunas procurava o marcador em qualquer linha, e o comentário do `settings.json` e um texto do `spec-analyze` o citavam: quem seguia o roteiro à letra nunca zerava a conta. A lacuna passa a ser o marcador com as aspas do lugar de preencher, o que vale também para a cópia de quem já instalou, que o `atualizar` não troca.
- **E6. O roteiro confere o que o instalador confere** (4a4685b e c6ba25c). Três linhas do `COMO-REPLICAR.md` mandavam deixar tudo fora do git, contra o Recomendado, e procuravam só um dos marcadores. A conferência passa a ser o `--simular`, a mesma conta que decide o "Pronto".
- **E7. O aviso de conversa grande espera a instalação e só cita plano que existe** (5dc6ac5, a3c8ca7 e e29e03d). A regra "a instalação está pela metade" mora numa peça só, `.claude/estado_projeto.py`, usada pelos dois avisos de custo; no OpenCode, o `aviso-cache` tem a mesma regra.
- **E8. A tabela de preço sai da instalação e da atualização** (641d3c0). Ela depende de uma página da internet, e a conta do assistente nunca zeraria numa rede que não a alcança. O `aviso-consumo` já a escreve na primeira conversa depois da instalação.
- **E9. O `--simular` separa o que é do agente do que é do dev** (1ab4ac2), pela mesma regra que conta o fim.
- **E10. A atualização tira do OpenCode a lacuna de modelo da 1.6.2** (ece6ab4, 1b137fa, aab3ae7 e 84ed4e1). Com o marcador, o OpenCode responde erro 500. Muda só a linha do modelo, grava de forma atômica e nunca toca no modelo que a pessoa escreveu.
- **E11. As frases do fim dizem o que aconteceu** (e9c6204, 96d706d, 27dd0a2 e c05f049): sem "nada pendente" abaixo de aviso, sem "traz de volta" para peça nova, e o resumo de um projeto já instalado conta só o que falta.
- **E12. Os 29 avisos da abertura do Claude Code saem** (b4aa54d). O Claude Code ignora a regra `Write(...)` do `deny` e avisa uma a uma; a `Edit(...)` ao lado já protege. Quem já instalou lê o que apagar.
- **E13. A conversa da instalação fica sem aviso de custo até o fim** (09fd642 e 05ef185), porque a `spec/produto.md` nasce no meio dela. Só a frase inteira do instalador cala os avisos.
- **E14. O passo final guarda no git também a `spec/`** (4d80acc, 2d00529 e bd966da), quando a escolha foi essa. O comando leva só o que a tela mostrou: nem o que a pessoa já tinha separado para o commit, nem segredo, log ou backup, nem repositório dentro da pasta.
- **E15. A tela diz como escolher "Yes"** (c84b050) na pergunta de confiança do Claude Code, que abre com o cursor em "No, exit".
- **E16. A conferência da trava leva segundos e é feita na própria conversa** (4ba36f1, 013baef e 41de1a2). O roteiro mandava rodar todos os harnesses, e a pessoa esperava mais de sete minutos. Agora o assistente tenta um comando que a trava tem de barrar: se ela estiver desligada, o comando passa, e isso aparece. A bateria inteira já roda no CI do kit a cada versão.
- **E17. A frase diz "do prumo", e a completa aponta um arquivo do projeto** (3b3d314 e 08b349e). O dono leu "continue a instalação" e perguntou se o agente não ficaria perdido; e, na completa, `caminho` parecia um campo que o dev tem de preencher. A curta vira "continue a instalação do prumo". A completa vira "Continue a instalação do prumo: leia .claude/skills/prumo/SKILL.md e siga.", que cabe numa linha. O comando `caminho` sai das tabelas do README e do site, porque quem o usa é o assistente; o nome dele fica, porque a skill chama a versão do kit gravada no projeto, e a 1.6.2 só conhece esse. As duas só saem com a skill no projeto; sem ela (o `--simular` num projeto novo, por exemplo), a tela manda rodar o `instalar`. E a skill continua a atualização pelo kit mais novo, porque o `kit.json` diz a versão antiga enquanto há peça pendente.
- **E18. O assistente abre com o `PWD` do projeto** (f3f1459). Com `--projeto` apontando para outra pasta, o OpenCode abria a pasta em que o comando foi rodado, e a lista de modelos vinha dela. O ambiente do assistente só perde o que o npx pôs: o `NPM_TOKEN` da pessoa fica. Achado na prova com o OpenCode real.

### Segunda rodada: o teste do dono

O dono instalou o pacote de teste 1.6.98 num projeto novo, no VS Code (Personalizar, com o ambiente num repositório à parte), e pediu a ordem forte, médio e leve, o caminho para ligar o ambiente a um servidor, a documentação inteira em dia e que "nenhuma pergunta" deixe dúvida.

- **E19. As telas de modelo vão do forte ao leve** (2edf430), nos dois assistentes, com o degrau no título. O aviso de modelo repetido fala em linguagem simples.
- **E20. A instalação oferece ligar o ambiente à parte a um servidor** (1ec444f), porque alguém precisa ensinar o caminho, e não só o do GitHub. O `--simular` mostra a linha "opcional" com o comando dos passos, o Passo 10 do `COMO-REPLICAR.md` pergunta "Quer ligar este repositório a um servidor seu (GitHub, GitLab ou outro)?", e o README traz os dois comandos.
- **E21. Voltar com ← tira da tela a resposta antiga** (9d8c9bf). A prova é o `tests/terminal-volta.test.py`.
- **E22. As perguntas dizem o que cada opção faz** (bc3b27a): os extras, o cartão do Recomendado, o ambiente e a trava ("Ligar a trava de commit?"). Os textos foram para o `instalador/textos_perguntas.py`, pelo teto de 600 linhas.
- **E23. Num terminal simples (`TERM=dumb`), o `instalar` pergunta em linha antes de gravar** (78f3098). O fim da entrada sai 130, sem gravar.
- **E24. O primeiro `ambiente enviar` chega ao servidor** (93abe65 e 7e228ef). A varredura do próprio kit o recusava: uma variável chamada `chave`, no `guarda/disco.py`, era lida como segredo. O juiz trouxe mais oito acertos: a linha opcional só com o ambiente ligado, "fica como está" no `--reconfigurar`, a volta que reabre no "decidir depois", a prévia que quebra em 60 colunas, a frase única "Volte com ←", a prova da vigia, "a trava de commit" na documentação e a frase da escada de modelos. O `tests/ambiente-aparte-inteiro.test.py` prova o caminho inteiro: instalar, `remoto`, `enviar` e `clonar`.
- **E25. As mensagens das travas saem com acento** (8b3e1b4, f6e9743 e 4189fcc), sem mudar regra: tirando os acentos, as peças antigas e as novas são iguais. A trava de comandos fixa `PYTHONUTF8=1`, porque o acento dentro do `python3 -c` barrava tudo com `LC_ALL=C` e `PYTHONUTF8=0`.
- **E26. Quem instala só para o OpenCode recebe o processo e o medidor** (ca17efc, 056d109 e db24c74): as skills `spec`, `spec-analyze` e `consumo` e o medidor, que a seção 17.1 da DOCUMENTACAO já prometia. No `maquina.json`, o sinal das seis peças passa de `claude` a `runtime`. Arquivos instalados: só Claude Code, 229 antes e depois; só OpenCode, de 202 para 208; os dois, 241 antes e depois. Sem o Claude Code, o medidor fala só do OpenCode, e o extra de custo tem frase própria (chave nova `descricao_sem_claude`).
- **E27. O primeiro envio leva tudo** (9e5ab20): o `ambiente remoto` salva sozinho o `kit.json`. As frases de `remoto`, `enviar` e `clonar` perdem os termos internos, e o modelo em "decidir depois" reabre nele ao voltar.

### A página

A página e o README foram refeitos (3d16153, 151fea1, 2b4c81e, cba7964 e dca0121). O dono pediu que a página de venda não fosse "um lugar de despejar toda informação, e sim uma visão de marketing e negocio": "Estude sobre marketing (...) não faça no achismo".

O estudo, antes do texto:

- Stack Overflow, pesquisa de 2026 (https://survey.stackoverflow.co/2026/ai/data/ai-trust, 14.304 respostas): 48,0% dizem "I trust it when I can easily verify the output", e 6,6% confiam na IA em decisão importante.
- Nielsen Norman: 74% do tempo de leitura fica nas duas primeiras telas (2018, 120 pessoas), e o texto conciso, varrível e objetivo é 124% mais usável (51 pessoas).
- Evil Martians, mais de 100 páginas de ferramentas de desenvolvimento (2025): partir do problema; a lista de funções é o bloco mais fraco.
- Nove produtos do segmento: nenhum promete impedir a IA de errar, dois mostram o produto e dois mostram resultado medido.
- Treze ferramentas que vendem bem: 11 usam de 3 a 7 blocos, e 12 terminam com uma chamada. Limite: nenhuma delas é aberta e pouco conhecida como o prumo.

Decisões do dono: aprovou a proposta, com o desenho, os fluxogramas e as imagens mantidos, e recusou a frase dos 547 comandos, que virou "Pedir no prompt é torcer para a IA obedecer. O prumo não torce: barra."

Resultado: sete seções no lugar de um texto três vezes maior, com 719 palavras visíveis ao abrir; as perguntas que saíram foram ao README. Sem rolagem lateral de 360 a 1600 px, contraste AA, e a auditoria do navegador simulando celular deu 100 em acessibilidade, boas práticas, busca e navegação por agentes (57 aprovadas, 0 falhas).

Depois da conferência frase a frase no produto, nove frases foram trocadas. Entre elas, "Só termina quando teste, lint e documentação passam" virou "Antes do “terminei”, um comando confere a entrega". A frase da página sobre o OpenCode pediu o E26, para o produto cumpri-la.

**Condição:** publicar a página só junto da 1.7.0 no npm. O pino da versão muda no commit de lançamento.

### Terceira rodada: o ambiente que a equipe usa (22 e 23/12/2026)

O dono testou o pacote 1.6.100 num projeto que já tinha o prumo e num novo. Estranhou a frase "Entra nos commits: nada. Dois devs no mesmo plano: não funciona." A regra de produto dele: dois devs usam o mesmo ambiente de IA da mesma forma que se ele tivesse sido commitado com o projeto. Um dev começa, sobe o ambiente para um repositório à parte e avisa os demais para apontar o prumo para lá.

**Decisão do dono, em 22/12/2026:** a 1.7.0 leva E28 a E32 e não espera pelo resto. O E33, o E35 e o E36 entraram depois, em 23/12/2026: são defeitos. O E33 apareceu no CI, e sem o macOS verde a versão não sai. Os outros dois apareceram na prova com os assistentes de verdade: o OpenCode ficava sem enviar, e todo commit trazia um aviso interno.

| Item | O que a pessoa vê | Como se prova | Estado |
|---|---|---|---|
| E28 | Quem já tem o prumo vê a versão instalada e a nova, quantos arquivos do kit mudam e a pergunta "Atualizar agora?". Sem nada a mudar, "em dia". | `tests/instalar-ja-instalado.test.py` | feito (fc904b2) |
| E29 | A pergunta "Onde fica o ambiente" diz, em cada opção, de que commits fala. Nenhuma explicação sai cortada numa janela de 60 colunas para cima. | `tests/instalar-perguntas.test.py` e `tests/terminal.test.py` | feito (344a533) |
| E30 | No `instalar`, o segundo dev escolhe "Usar o ambiente da equipe", informa o endereço e recebe tudo; se o projeto dele já tem o prumo, roda o `remover` antes. O primeiro dev vê a mensagem pronta para mandar aos outros, e o `ambiente estado` a repete. Quem ia criar um segundo ambiente sem perceber é avisado. | `tests/instalar-equipe.test.py` | feito (b023744, efe7cda, 681a8b9, f652b7d, bec216b e 10aa88b) |
| E31 | Os dois mudam, e o prumo junta: `enviar` busca, junta e envia; `receber` junta. No mesmo trecho de um documento, ficam marcadas "a sua versão" e "a versão do servidor", e dá para desistir. Em instrução do assistente, script e configuração, fica a sua, e a do servidor é guardada. | `tests/ambiente-dois-devs.test.py`, `tests/ambiente-juncao.test.py`, `tests/ambiente-juncao-perdas.test.py`, `tests/ambiente-chegada.test.py`, `tests/ambiente-uma-vez.test.py`, `tests/ambiente-segredo-que-saiu.test.py` e `tests/ambiente-tempo.test.py` | feito (fe7d842, ea79789, 7b25ff9, 66bf912 e f08f815) |
| E32 | O assistente recebe o ambiente no começo da conversa e o envia ao fechar a tarefa. Se falhar, avisa e segue. A regra fica no `CLAUDE.md` só de quem usa o ambiente à parte. | `tests/instalar-pendencias.test.py`, `tests/settings.test.py`, `tests/atualizar.test.py` e `tests/roteiro.test.sh` | feito (09e7b9d) |
| E33 | Nenhuma tela muda. A sessão de terminal dos testes deixa de esperar para sempre, e o portão encerra e nomeia o teste que trava. | `tests/instalar-auditoria.test.py` (a regra do macOS) e `tests/testar-saida.test.sh` | feito (c183905 e 623a3fd) |
| E34 | A página responde pela equipe, e as telas são as de agora. | Os geradores rodaram de novo, e as telas e a imagem do instalador saíram iguais byte a byte. | feito (ed781e1) |
| E35 | O que o assistente cria para si, como o `node_modules` do OpenCode, não vai ao ambiente da equipe. A regra do `CLAUDE.md` diz quem guarda o arquivo que o git do código ignora. | `tests/ambiente-assistente.test.py`, e os dois assistentes de verdade: recebem no começo e enviam no fim, sem ninguém pedir. | feito (597fa7d, e6a5267, c80e146, 4fc3346, df8322e e 40c2824) |
| E36 | O commit comum não recebe mais um aviso sobre tarefa de plano. Ele só sai com um plano aprovado e tarefa aberta, e em linguagem simples. | `pecas/hooks/mapa.test.sh` | feito (1506943 e 61922d9) |
| E37 | Quem vem da 1.6.2 fica sabendo que o gancho da spec e o `condutor` antigos precisam ser trocados: o `atualizar` avisa na tela, e o guia diz o que fazer. | `tests/atualizar-etapa-antiga.test.py` | feito (0715a60, na linha do lançamento; chega ao `desenv` com a volta) |

Fica para a versão seguinte, nesta ordem:

1. Dois devs dividindo um mesmo plano com o ambiente à parte ([101226](101226-ambiente-fora-do-repositorio.md)).
2. Enviar e receber sozinhos junto do `push` e do `pull` do código, se ainda fizer falta.

## Rollback

- Cada tarefa tem o seu commit e se reverte sozinha, na ordem inversa. Reverter a T-2703 devolve a lista e a frase longa; a skill pode ficar, porque só age quando chamada.
- Se a skill sair depois de publicada, o destino dela entra em `aposentadas` do `maquina.json`, para o `atualizar` a recolher.

## Fecho

Fechado em 23/12/2026, com a 1.7.0 publicada, para dar lugar ao 221226-2 (um plano ativo por vez). Este item não prende o plano: está na lista de pendências do índice.

1. O resto do teste do dono no VS Code, se ele quiser: a extensão, o terminal do editor e as telas que o 201226 deixou para cá (Fecho dele, item 7). O teste da equipe ele dispensou em 23/12/2026, com as provas da Ana e do Beto feitas aqui e no GitHub.

Feitos: o portão e o CI do conjunto final e do ramo do lançamento, com o macOS, e a medição de consumo, na `## Execução`. O dono viu a página e disse que ela sobe junto com a versão (23/12/2026). A versão, a tag, a `main`, o npm, o site e a volta ao `desenv` também estão feitos.

### NÃO CONFERIDO

- A extensão do Claude Code usada pela interface do VS Code: foi testado o binário dela, e não a janela (item 1 do Fecho).
- O OpenCode aberto no navegador: foi testado o servidor que ele usa, e não a página.

## Comunicados

Nenhum caso até agora.
- **C-221226-1141-221226-continue-a-instalacao → 221226-continue-a-instalacao:** @4cfdcaa MONTAGEM escreve-sem-o-teste: o escreve da T-2703 lista tests/atualizar-caracterizacao/base.py, que é congelado por blob e não muda, e não lista bin/prumo.mjs, instalador/assistentes.py, tests/atualizar-caracterizacao.test.py, tests/atualizar-instancias.test.py, tests/instalar.test.py e tests/instalar-auditoria/medir.py, que conferiam a frase antiga ou a cadeia do npx; os dois testes também faltam no verifica

## Execução

- Linha de base (22/12/2026, no 72b9848, antes da primeira tarefa): `testar: 142 harnesses verdes em 420s`, saída 0.
- As seis tarefas (22/12/2026), um commit por tarefa: T-2700 (9536de4, com a correção do juiz no 8cefa20), T-2701 (10e265d), T-2702 (08c8d67), T-2704 (edbd52b), T-2703 (04fecc8) e T-2705 (da57ad3). A fase parou duas vezes no limite de uso da conta e foi retomada pela linha `retomar`, com a árvore suja, sem refazer nada.
- CI no da57ad3 (rodada 51093940832): Ubuntu 24.04 verde; Ubuntu 22.04 vermelho só no `assumir.test.sh`; macOS cancelado por causa dele. A causa não é deste plano: desde o git 2.54, a manutenção automática que o `fetch` e o `commit` disparam apaga worktree órfão, e corria contra o worktree temporário do `assumir`. Conserto no 359004d, com caso no harness, e portão nele: `testar: 145 harnesses verdes em 523s`, saída 0.
- Prova real, 1ª rodada, no da57ad3, com o kit instalado pelo pacote, o Claude Code 2.1.322 e o OpenCode 1.19.5: seis casos de seis. Nos dois assistentes, o Enter abriu com a frase, a skill achou o kit e leu o roteiro, e a volta disse que ele fechou antes de terminar; o ambiente chegou sem `npm_*` nem `INIT_CWD`, e o terminal voltou igual. O assistente travado voltou com o Ctrl+C, com a frase já na tela. No editor não houve pergunta; sem nenhum dos dois saiu a frase completa; e o servidor que o OpenCode usa no navegador respondeu 200 sem modelo no pedido. Custo: US$ 0,27.
- Portão no 77f22fe, com o conserto do CI e a Emenda 1: `testar: 145 harnesses verdes em 626s`, saída 0, com a prova real rodando na mesma máquina.

- Prova real, 2ª rodada (instalação até o fim, Claude Code 2.1.355 com o Sonnet, no 77f22fe): **não chegou ao fim**. Parei pelo teto de gasto: uns 23 min úteis num projeto de 4 arquivos, 163 mil tokens de contexto, 7 subagentes e US$ 2,87. Ela mostrou os itens E5 a E9 da Emenda 2.
- Prova real, 3ª rodada (a mesma instalação retomada quase no fim, pelo pacote do c6ba25c): **"Pronto: a instalação terminou."** depois do `/exit`, com o commit do `.gitignore` como único passo do dev. 9 min 41 s, 18 chamadas, 122 mil tokens de contexto, US$ 0,78. Ela mostrou os itens E12 a E16.
- Prova da atualização, da 1.6.2 do npm para o pacote do c6ba25c, num projeto com HOME isolado: diagnóstico com saída 1, `--aplicar` com 0 (57 peças, 5 aposentadas), segunda rodada em dia; `src`, `README.md` e `package.json` iguais; os dois avisos rodam sem erro; o `remover` não deixa nada em `.claude/`. Ela mostrou os itens E10 e E11.
- Gasto das provas reais com o Claude: US$ 0,27, US$ 2,87 e US$ 0,78, ao todo US$ 3,92 (o dono aprovou US$ 3 e depois mais US$ 1).
- CI no 1bffa25 (rodada 51108828643): Ubuntu 22.04 e 24.04 verdes. O macOS não rodou, nas duas tentativas: "The job was not acquired by Runner", falta de máquina no GitHub.
- Prova real, 4ª rodada (só a frase nova, com o Haiku, pelo pacote do E17, parando quando o assistente abre o roteiro): **três casos de três**. O Claude Code com a curta, em 10 s; o Claude Code sem a ferramenta de skill, com a completa, em 13 s; e o OpenCode 1.19.5 com a curta, em 16 s, até pedir a leitura do roteiro, que o modo sem tela recusa sozinho. A primeira tentativa do OpenCode falhou por erro da bancada (o `PWD` de outra pasta), e mostrou a E18. Custo: US$ 0,01 no OpenCode, dito por ele, e menos de US$ 0,15 no Claude Code, estimado pelos tokens, porque a rodada para antes de ele dizer o custo (o dono aprovou US$ 0,30).
- Portão do conjunto no 08b349e: `testar: 148 harnesses verdes em 494s`, saída 0. Portão da linha da 1.7.0 (`lancamento/1.7.0`, no 7082bd0): `testar: 138 harnesses verdes em 461s`, saída 0, com o pacote em 4.957.917 bytes.
- Portão do conjunto no fbf7ced, na segunda rodada da Emenda 2: 150 verdes e 1 vermelho. O `tests/guarda-entrada.test.py` esperava a mensagem sem acento; corrigido dentro do 8b3e1b4.
- CI no 0c6840d (rodada 51187249636): Ubuntu 22.04 e 24.04 verdes. O macOS só conseguiu máquina na quarta tentativa: 147 verdes e 1 vermelho, `tests/instalar-abrir.test.py`, com nove falhas. O defeito era da prova: ela comparava o `stty -g` inteiro, e o kernel do macOS liga sozinho o bit `PENDIN` ao voltar ao modo canônico. O terminal estava certo. Corrigido no c696f82.
- Portão do conjunto final, no c696f82 (o último commit de código): 151 verdes em 341 s.
- Portão da linha da 1.7.0, no 046b0ea: 141 verdes em 408 s.
- CI no 42cb8e4: o macOS não fechou. Três tentativas ficaram sem máquina, e seis rodaram e foram cortadas aos 60 minutos, com um processo Python preso; no 0c6840d, ele terminava em 31.
- A causa (E33): no macOS, o processo que sai com saída que ninguém leu no pseudoterminal só termina quando alguém lê a saída ou fecha o terminal, e os testes esperavam sem prazo. Consertado no c183905; no 623a3fd, o portão passa a encerrar e nomear o teste que trava.
- CI no 623a3fd (rodada 51296080282): Ubuntu 22.04 e 24.04 verdes, e o macOS verde, 151 harnesses em 1792 s, depois de três pedidos sem máquina.
- Portão no 623a3fd: 151 verdes em 313 s.
- Portão no f08f815, ainda sem a entrada da equipe: 159 verdes em 310 s.
- Portão do conjunto final da terceira rodada, no 10aa88b, o último commit de código: 160 verdes em 309 s. O ed781e1 só muda a página e o README, e os testes deles passaram.
- Portão do conjunto com o E35 e o E36, no 1506943: 161 verdes em 891 s, com a máquina ocupada por outro trabalho. O 40c2824 só muda o gancho e uma frase do roteiro, e os testes deles passaram.
- Portão da linha da 1.7.0 com a terceira rodada, no 8004b82: 150 verdes em 542 s. O pacote tem 5.207.543 bytes, a 35 KB do teto da linha (5 MiB).
- Prova pela porta do npm, com o pacote do 8004b82 e o número de teste 1.6.101: a Ana e o Beto, 33 conferências, nenhuma falha; quem está na 1.6.2 publicada e atualiza, com o Claude Code, com o OpenCode e com os dois, 24 conferências, nenhuma falha. Depois do `remover`, só ficam os arquivos da pessoa.
- Prova com o GitHub de verdade, no mesmo pacote e num repositório privado de teste: a Ana envia, o Beto erra o endereço, lê o motivo, acerta e recebe tudo; os dois mudam lugares diferentes, a mesma linha e enviam no mesmo instante. 15 conferências, nenhuma falha. Cada `enviar` levou de 8 a 14 s, e cada `receber`, de 2 a 12 s.
- Portão do que será publicado, no ensaio do lançamento sobre o 065aea0 (a linha com o E35 e o E36, mais o número e as novidades): 151 verdes em 613 s, `verificar-versao.sh v1.7.0` em 0 e pacote de 5.217.660 bytes, a 25 KB do teto.
- Prova pela porta do npm repetida com o pacote do 065aea0: a equipe, 33 conferências; a atualização, 24; o Claude Code e o OpenCode de verdade, cinco de cinco cada um. Nenhuma falha.
- Consumo medido em 23/12/2026, de todas as sessões do dia: 4.626 chamadas, 741 milhões de tokens lidos e US$ 350,84 equivalentes; contexto por chamada com média de 160 mil e mediana de 149 mil; 69,1% das chamadas em subagente (a meta é 50%); retrabalho de 76,5% (65 de 85) e US$ 4,13 por entrega.
- CI no 15cb11d (rodada 51325614861): Ubuntu 22.04 e 24.04 verdes, e o macOS verde, 160 harnesses em 1988 s, depois de um pedido sem máquina.
- CI no 6f6b918 (rodada 51350408780), o conjunto com o E35 e o E36: verde nas três máquinas, com 161 harnesses em cada uma. Ubuntu 22.04 em 575 s, Ubuntu 24.04 em 1016 s e macOS em 2338 s. É a prova que faltava do gancho no `awk` do macOS.
- Prova com o assistente de verdade (o dono aprovou, com teto de US$ 1): uma tarefa comum, sem que o pedido fale do ambiente, no Haiku. O Claude Code recebeu antes de mexer em arquivo, commitou, salvou e enviou, e a Ana recebeu a mudança: cinco conferências de cinco, US$ 0,006. O OpenCode recebeu e salvou, mas o envio foi recusado (E35), US$ 0,016. Com o conserto, no 1506943: o Claude Code, três vezes seguidas, cinco de cinco em todas, com o `receber` como primeiro comando e o `enviar` como último; o OpenCode, cinco de cinco. Todas as provas do dia custaram menos de US$ 0,10.
- O que a bancada ensinou: o Claude Code ignora o `CLAUDE.md` dentro da pasta temporária dele, e lá uma das provas falhou por isso. Numa pasta comum ele o carrega. Sem tela, numa pasta em que a pessoa nunca aceitou a confiança, ele também ignora as permissões do projeto; no terminal e na extensão do VS Code, ele pergunta antes da primeira conversa.
- As novidades da 1.7.0 (23/12/2026): o ensaio do lançamento tinha levado só o rascunho deste plano, e faltavam os do 201226 e do 211226. A seção do `CHANGELOG.md` agora junta os três. Ao cruzar com o código apareceram duas peças que ficam no projeto de quem vem da 1.6.2 e que as peças novas contradizem: é o E37.
- Portão do que será publicado, no 0715a60: 151 verdes em 368 s. Depois dele só mudou texto, no 7fddbc3 (7 linhas do `CHANGELOG.md` e do `ATUALIZAR.md`), com os testes de documentação verdes e o do pacote com 164 conferências e 5.220.080 bytes.
- CI do ramo do lançamento: verde nas três máquinas no 0715a60 (rodada 51379407303) e no 7fddbc3 (rodada 51381273164), que é o que será publicado. O macOS do 7fddbc3 rodou em 34 min, no terceiro pedido de máquina.
- A volta da 1.7.0 ao `desenv`, ensaiada no ramo local `ensaio/volta-1.7.0`: no 8d73631, 161 verdes em 690 s. No 99479e0, com o E37, 158 verdes e 3 vermelhos por tempo esgotado, com a carga da máquina perto de 50; repetidos, passaram os três, o `instalar-equipe` só na segunda vez, sozinho e com a máquina calma.
- Lançamento (23/12/2026): o dono levou o 7fddbc3 à `main`, a tag `v1.7.0` foi criada nele, o `publicar.yml` (rodada 51404740434) saiu verde e o dono aprovou o pacote no npm. O `latest` é a 1.7.0, com 1.051 arquivos e proveniência, e o shasum é igual ao do pacote montado aqui a partir da tag.
- Provas com esse pacote: a equipe, 33 conferências; a atualização da 1.6.2, 24; a chegada pelo npm público, numa casa limpa, 12. Nenhuma falha. A página no ar é igual à da versão, e os links dela respondem.
- CI da `main` no 7fddbc3 (rodada 51404251404): verde nas três máquinas, com o macOS em 31 min.
- A volta ao `desenv`: 3bfe8a9, com o programa igual ao do 99479e0.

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

## Conferência da emenda 2

Cinco juízes, um por lente (22/12/2026): quatro do degrau forte (opus), sobre o que o médio escreveu, e um do médio (sonnet), sobre o que o forte escreveu. Os achados e os consertos entraram antes do portão final.

- regressão e promessa cumprida (E5 a E9) · opus · 0 BLOQUEIA, 0 CORRIGE, 4 NOTA
- Aceitos: as quatro, no e29e03d. A peça comum que falta não derruba mais o aviso, a frase do plano não cita pasta, e dois textos.
- o arquivo da pessoa e a frase verdadeira (E10 e E11) · opus · 1 BLOQUEIA, 4 CORRIGE, 3 NOTA
- Aceitos: os oito, no 1b137fa, no aab3ae7 e no 84ed4e1. O BLOQUEIA: com um escape solto no JSON, a gravação deixava o `opencode.json` da pessoa com 0 bytes; agora ela é atômica e muda só a linha do modelo.
- Fechamento: opus · fecharam o BLOQUEIA, três CORRIGE e as NOTAS do marcador; sobraram dois CORRIGE de frase que podia ser falsa ("nada sobrescrito" num projeto já instalado e "nenhuma peça do kit foi trocada" depois do `instalar`), corrigidos no 27dd0a2 com prova.
- Rebatidos: a NOTA da chave repetida no `opencode.json`, que some quando o arquivo é regravado inteiro: o OpenCode já lê só a última, e é ela que fica.
- a pessoa faz o que a tela manda, e a proteção não diminui (E12 a E16) · opus · 0 BLOQUEIA, 4 CORRIGE, 2 NOTA
- E12 e E15 sem achado: a lista da trava é a mesma antes e depois (84 chamadas, 0 diferenças).
- Aceitos: os seis, no 41de1a2, no 2d00529 e no 05ef185. O commit sugerido levava o que a pessoa já tinha separado e podia levar segredo, log e backup da pasta escolhida; a conferência rápida dava "ok" com a trava desligada; e a leitura do primeiro pedido ficava lenta num texto com muitas marcas.
- Fechamento: opus · fecharam os seis, com o comando sugerido colado em cinco projetos descartáveis; as duas frases do 27dd0a2 são verdadeiras em todos os pontos em que aparecem. 2 NOTA: a conta das peças trocadas não incluía a migrada (aceita no c05f049, com prova); e a frase com a pasta do kit seguida de outro pedido, na mesma linha, ainda cala os avisos de custo, e fica como limite, porque caminho com espaço é válido.
- a frase leva ao roteiro, e nada ficou dizendo a frase velha (E17) · opus · 0 BLOQUEIA, 4 CORRIGE, 2 NOTA
- Aceitos: os quatro CORRIGE e a NOTA da versão velha, no 08b349e. A frase saía em quatro usos em que a skill ainda não estava no projeto, e o `COMO-REPLICAR.md` citava uma frase que não existe. A NOTA da frase do clone seguida de outro pedido já era limite declarado.
- Fechamento: opus · fecharam os quatro, em 16 rodadas de 16 (com e sem assistente, no terminal e em pipe), e rodar o `instalar` resolve sem laço. 3 NOTA: a tela passa a dizer "na pasta do projeto" e a linha longa quebrou (aceitas, no 08b349e); em pipe e sem os assistentes escolhidos, o `instalar` sugerido ainda pede o `--runtimes`, e fica assim, porque ele diz o que falta.
- o assistente abre na pasta do projeto (E18 e o teto do pacote) · sonnet · 0 BLOQUEIA, 3 CORRIGE, 1 NOTA
- Aceitos: os três, no f3f1459 e no 4115edf. A lista de modelos do OpenCode saía da pasta do comando, o ambiente perdia o `NPM_TOKEN` da pessoa, e o comentário do teto contava errado.
- Fechamento: sonnet · fecharam os três; sete erros de flag dão a mesma saída e o mesmo código de antes.
- Ao dono: nenhum.

### Segunda rodada

Juízes sobre os itens E19 a E27 e a página (22/12/2026).

- E19 a E23 · forte · 1 BLOQUEIA, 2 CORRIGE, 5 NOTA · não passa, só pelo E20
- Aceitos: tudo, no E24. O BLOQUEIA é o envio recusado.
- E24 · forte · 0 BLOQUEIA, 1 CORRIGE, 2 NOTA · passa, com o envio provado em duas ordens e o `kit.json` igual ao de antes em 6 roteiros
- Aceitos: o CORRIGE (a página com a frase antiga), regerada no dca0121, e as duas NOTA, fechadas no E27.
- E25 a E27 · forte · 0 BLOQUEIA, 1 CORRIGE, 4 NOTA
- Aceitos: o CORRIGE de texto (no OpenCode, o extra de custo também traz o `aviso-cache.js`) e três NOTA, em db24c74 e 4189fcc. A quarta, o que o `remover` deixa, foi para o [índice](README.md).
- verdade do texto da página · médio · 4 BLOQUEIA, 3 CORRIGE, 3 NOTA · não fecha
- Fechamento: médio · fechou.

### Terceira rodada

Duas lentes de juiz, com três rodadas cada (22 e 23/12/2026).

- a junção (E31) · rodada 1 · 5 BLOQUEIA, 3 CORRIGE
- a junção · rodada 2 · 3 BLOQUEIA, 5 CORRIGE, com os 8 da anterior fechados
- a junção · rodada 3 · 0 BLOQUEIA, 2 CORRIGE, 4 NOTA, com os 8 da anterior fechados · passa; os 2 CORRIGE foram consertados no 66bf912 e no f08f815
- as telas · rodada 1 · 5 BLOQUEIA, 5 CORRIGE
- as telas · rodada 2 · 4 BLOQUEIA, 3 CORRIGE, 1 NOTA
- as telas · rodada 3 · 0 BLOQUEIA, 1 CORRIGE, 2 NOTA, com 10 fechados · passa; o CORRIGE, a mensagem para a equipe que sumia, foi consertado no 10aa88b
- o conserto do ambiente (E35 e E36) · rodada 1, no c80e146 · 0 BLOQUEIA, 4 CORRIGE, 3 NOTA
- o conserto · rodada 2, no 1506943 · 0 BLOQUEIA, 2 CORRIGE, 1 NOTA, com os 4 da anterior respondidos
- o conserto · rodada 3, no 40c2824 · 0 BLOQUEIA, 0 CORRIGE, 1 NOTA · passa
- as novidades e as peças antigas (E37) · rodada 1, no texto que juntou os três rascunhos · 1 BLOQUEIA, 3 CORRIGE, 1 NOTA
- as novidades e o E37 · rodada 2, no 0715a60 · 1 BLOQUEIA, 1 CORRIGE, 1 NOTA, com os 5 da anterior resolvidos e o aviso provado em seis projetos
- as novidades · rodada 3, os 44 itens contra os 75 de origem · 1 BLOQUEIA, 2 NOTA · corrigidos os três no 7fddbc3 com a redação do juiz, que passa o texto com o primeiro resolvido

O que os juízes pegaram, e como ficou:

- Os dois renomeiam o mesmo arquivo: a junção não tenta adivinhar o que foi renomeado.
- Repositório git dentro da pasta: o que chega nunca é gravado por cima dele.
- Configuração do git da pessoa: a junção não a usa.
- Dois comandos ao mesmo tempo: roda um por vez.
- Fim de linha do Windows: o ambiente guarda cada arquivo byte a byte.
- Link do `AGENTS.md` para o `CLAUDE.md`: passa; link para fora do ambiente é recusado.
- O Beto que já tinha o prumo: as telas e a mensagem dizem o caminho.
- Os planos particulares do Beto: entram na pergunta antes de ir à equipe.
- Arquivo do ambiente que está no git do código: o prumo para antes de mexer e diz os passos.
- Segredo num commit que ainda não saiu, já tirado do arquivo: os commits não enviados viram um só, sem ele.
