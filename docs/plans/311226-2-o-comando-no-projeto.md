# O comando dentro do projeto

> 31/12/2026 · kit `prumo` · arquivo vivo · status: concluído · devs: 1 ·
> Pedido do dono em 31/12/2026: uma ajuda por seção, com as frentes, e um jeito de chamar o prumo no projeto sem o `npx`, sem gambiarra. Ele deu o sim no mesmo dia (ver Aprovação), e o plano começou quando o [311226](311226-nenhuma-frente-solta.md) fechou.
> Lema: a pessoa digita `./prumo` e acha tudo o que pode fazer dali.

pode sair: sim — é a 1.13.0, com o 311226, preparada em 01/01/2027 com o sim do dono; o envio e a publicação são dele.

## Contexto

Conferido em 31/12/2026, no e676fb7:

- `npx @bsdesenv/prumo --help` mostra oito comandos numa lista corrida, igual em qualquer pasta. `-help`, `help` e `ajuda` respondem `comando desconhecido`.
- Os comandos das frentes não aparecem ali. A ajuda deles só sai com `sh spec/_fontes/frentes.sh` sem argumento, no stderr e com a saída 2, e mistura o que a pessoa usa com o que só os ganchos chamam.
- O prumo entra no projeto como arquivos, sem comando na máquina. Todo comando é `npx @bsdesenv/prumo ...`.

O modelo é o do Gradle (`./gradlew`) e o do Maven (`./mvnw`): um arquivo pequeno na raiz do projeto, que chama a ferramenta na versão que o projeto usa.

O ensaio, com o instalador de verdade em projetos descartáveis, mostrou:

- com o arquivo no ambiente à parte, quem ainda está na 1.12.0 trava no `receber` e no `enviar` (`o servidor traz arquivo que o ambiente não pode ter`);
- a pasta `prumo/` de código na raiz do projeto derruba o `instalar` e o `atualizar` com `Is a directory`, e um `/prumo` sozinho no exclude esconderia código da pessoa;
- com a peça fora dos grupos do ambiente, e pulada quando o nome já é da pessoa, os casos passam: instalar, atualizar da 1.12.0, clonar, remover, dois devs em versões diferentes, e o nome ocupado por arquivo ou pasta;
- a safety-net deixa o `./prumo` passar como está. No Claude Code, a trava das frentes barra o subagente no `sh spec/_fontes/frentes.sh assumir` e não o barra no `./prumo frentes assumir`: é o furo da D8;
- chamado pelo atalho, cada comando do pacote muda na tela só o começo do que manda rodar: 85 comandos em par, nos três modos de ambiente, e nenhum dos arquivos gravados difere;
- com um arquivo das frentes editado pela pessoa, o atalho chega do mesmo jeito na atualização da 1.12.0, porque o grupo é só dele.

## Fora de escopo

- Instalar o prumo na máquina, criar alias no terminal da pessoa ou somar dependência ao `package.json` do projeto.
- Trocar o que os ganchos e os prompts dizem ao assistente: eles seguem com `npx @bsdesenv/prumo ...` e `sh spec/_fontes/frentes.sh`, porque a permissão do assistente no `settings.json` é por esse texto.
- Windows fora do WSL2, que o kit não suporta.

## Decisões

- **D1 — Um arquivo do kit na raiz do projeto, `./prumo`.** Entra no `instalar`, se atualiza no `atualizar`, sai no `remover`, como toda peça. Fica num grupo de atualização só dele: um arquivo das frentes que a pessoa editou não o segura, e ele não segura nada.
- **D2 — O nome da pessoa vale mais.** Se a raiz já tem um arquivo, uma pasta ou um link chamado `prumo` que não é o do kit, nada é criado, nada é tocado e nada entra no exclude. O `instalar` e o `atualizar` dizem isso numa linha, e a ajuda mostra o caminho pelo `npx`.
- **D3 — Ele não viaja no ambiente à parte.** Cada computador ganha o seu do pacote que está rodando: no `instalar`, no `atualizar`, no `ambiente clonar` e no `ambiente receber`. Assim quem está numa versão anterior não vê nada de novo no servidor.
- **D4 — Ele acompanha o `spec/_fontes`.** Onde o git do código ignora essa pasta, ignora também o atalho, com as linhas `/prumo` e `!/prumo/` no `.git/info/exclude`: a segunda deixa a pasta de mesmo nome à vista. Onde o `spec/_fontes` vai no commit do projeto, o atalho vai junto.
- **D5 — As frentes rodam do projeto, sem rede; o resto é o pacote, na versão do projeto.** Só o `atualizar` busca a mais nova, e por isso conserta também a instalação em que faltam arquivos.
- **D6 — Uma ajuda só, que olha a pasta.** Num projeto com o prumo, mostra o dia a dia por seção; fora dele, como começar. `--help`, `-h`, `-help`, `help` e `ajuda` valem o mesmo, e `ajuda <comando>` vale `<comando> --help`.
- **D7 — A tela do pacote responde com o que a pessoa digitou.** Chamado pelo atalho, o que ela manda rodar começa por `./prumo`. É um valor só, decidido num lugar só (C5). O que vai a outra pessoa ou a um arquivo segue com o `npx`, porque lá o atalho pode não existir. As telas do `remover` também, porque o atalho sai com ele.
- **D8 — O atalho não é um desvio da trava.** O subagente que não pode rodar `frentes.sh assumir` nem gravar uma frente também não pode pelo `./prumo frentes`. Vale onde a trava lê o terminal, que é o Claude Code.
- **D9 — A safety-net não muda uma linha,** com a lista da D8 do 311226.

## Limites aceitos

- É `./prumo`, com ponto e barra: o terminal não procura programas na pasta atual, por segurança.
- O atalho precisa do Node, como o `npx` de hoje; as frentes, não.
- Quem está no ambiente à parte e só recebe ganha o atalho no primeiro `ambiente receber` feito com a versão nova do pacote.
- As mensagens das frentes seguem dizendo `frentes.sh`, e as do painel, o `npx`: o painel diz a mesma frase no terminal e no README, que é um arquivo.
- As telas dizem `./prumo` também a quem chamou de uma subpasta: o comando vale na raiz.
- No OpenCode a trava das frentes só olha a escrita de arquivo, hoje como antes: ela não barra o `assumir` de um subagente por nenhum dos dois caminhos. Quem a chama lá é o plugin da safety-net, que não muda.
- Quem recebe um ambiente ainda na 1.12.0 roda o pacote nessa versão, e ali `./prumo frentes --help` sai 2, com a ajuda antiga.

## Para quem executa

Vale a seção de mesmo nome do [311226](311226-nenhuma-frente-solta.md), e mais:

- O remendo do ensaio cumpriu o papel e saiu do repositório no fecho; fica no histórico do git. Do que ele trazia, o `case` do `frentes` no atalho não vale: juntava os dois primeiros argumentos e aceitava `./prumo "frentes x" assumir`, que a trava não vê. Vale C1, com o primeiro argumento comparado inteiro.
- `atualizar.py`, `instalador/ambiente/clonar.py` e `instalador/ambiente/troca.py` estão no teto de 600 linhas do teste de arquitetura.
- O CI confere os scripts com o `shellcheck` 0.11.0, e o `testar.sh` não o roda: script novo ou mudado passa antes por `python3 manutencao/verificar-shellcheck.py --shellcheck <binário>`.
- O `instalar` recusa um kit com mudança por commitar. Para provar com a árvore de trabalho, monte o pacote com a `kit_do_npm` de `manutencao/gerar-demonstracoes.py`.

## Histórias

### US-3800 — Chamar o prumo de dentro do projeto

Como dev, quero digitar `./prumo` na pasta do projeto, para não decorar o endereço do pacote nem errar a versão.

#### AC-3800 — O atalho

- **Dado** um projeto com o prumo instalado
- **Quando** a pessoa roda `./prumo painel` na raiz, ou `../prumo painel` numa subpasta
- **Então** roda o pacote na versão do projeto, na raiz dele, com os argumentos inteiros, o teclado ligado e o código de saída dele
- **E** `./prumo atualizar` roda a versão mais nova do pacote, mesmo onde faltam arquivos do prumo
- **E** `./prumo frentes` roda do projeto, sem rede e sem Node
- **E** do `spec/_fontes` ele só usa o `kit.json` e o `frentes.sh`, que a 1.12.0 já tem

Verificação:
1. `grep -qF -e 'versao-do-projeto' pecas/scripts/prumo.test.sh && grep -qF -e 'argumento-com-espaco-inteiro' pecas/scripts/prumo.test.sh && grep -qF -e 'codigo-de-saida' pecas/scripts/prumo.test.sh && sh testar.sh pecas/scripts/prumo.test.sh`
2. `grep -qF -e 'atualizar-busca-a-mais-nova' pecas/scripts/prumo.test.sh && grep -qF -e 'atualizar-conserta-o-que-falta' pecas/scripts/prumo.test.sh && sh testar.sh pecas/scripts/prumo.test.sh`
3. `grep -qF -e 'frentes-sem-rede-e-sem-node' pecas/scripts/prumo.test.sh && sh testar.sh pecas/scripts/prumo.test.sh`
4. `grep -qF -e 'so-o-kit-json-e-o-frentes' pecas/scripts/prumo.test.sh && sh testar.sh pecas/scripts/prumo.test.sh`

#### AC-3801 — O nome que já é da pessoa

- **Dado** um projeto com um arquivo, uma pasta de código ou um link chamado `prumo` na raiz
- **Quando** a pessoa instala, atualiza ou remove o prumo
- **Então** nada dela é tocado, e os três terminam bem
- **E** o `instalar` e o `atualizar` dizem que o atalho não foi criado, e por quê
- **E** um arquivo novo dentro da pasta dela continua no `git status`

Verificação:
1. `grep -qF -e 'o que já se chama prumo na raiz não é tocado' tests/atalho.test.py && sh testar.sh tests/atalho.test.py`
2. `grep -qF -e 'a tela diz que o atalho não foi criado' tests/atalho.test.py && sh testar.sh tests/atalho.test.py`
3. `grep -qF -e 'arquivo novo na pasta prumo da pessoa segue à vista do git' tests/atalho.test.py && sh testar.sh tests/atalho.test.py`

#### AC-3802 — O ambiente à parte

- **Dado** o ambiente de IA à parte, ou só nesta máquina
- **Quando** a pessoa instala, atualiza da 1.12.0, clona ou recebe o ambiente
- **Então** o `./prumo` aparece na raiz, pronto para rodar
- **E** o `git status` do código não o mostra
- **E** quem ainda está na 1.12.0 continua a receber e a enviar

Verificação:
1. `grep -qF -e 'quem instala, atualiza, clona ou recebe ganha o atalho' tests/atalho.test.py && sh testar.sh tests/atalho.test.py`
2. `grep -qF -e 'o git do código não mostra o atalho' tests/atalho.test.py && sh testar.sh tests/atalho.test.py`
3. `grep -qF -e 'o dev na 1.12.0 recebe e envia' tests/atalho.test.py && sh testar.sh tests/atalho.test.py`

#### AC-3803 — Remover

- **Dado** um projeto com o atalho
- **Quando** a pessoa remove o prumo
- **Então** o `./prumo` sai, e as linhas dele no exclude também
- **E** o atalho que a pessoa editou fica, e a tela diz que ficou

Verificação:
1. `grep -qF -e 'o remover tira o atalho e as linhas do exclude' tests/atalho.test.py && sh testar.sh tests/atalho.test.py`
2. `grep -qF -e 'o atalho editado fica, e a tela diz' tests/atalho.test.py && sh testar.sh tests/atalho.test.py`

### US-3801 — Achar o comando sem decorar

Como dev, quero uma ajuda por assunto, para achar o comando de que preciso, com os das frentes à vista.

#### AC-3804 — A ajuda por seção

- **Dado** uma pasta com o prumo e outra sem
- **Quando** a pessoa pede a ajuda por `--help`, `-h`, `-help`, `help`, `ajuda` ou sem comando nenhum
- **Então** no projeto saem as seções Frentes, Equipe e Projeto, com os comandos de C3
- **E** fora dele sai como começar
- **E** as seis formas dão a mesma tela, com a saída 0
- **E** `ajuda <comando>` mostra a ajuda daquele comando
- **E** `frentes`, digitado pelo `npx`, diz o caminho que existe ali

Verificação:
1. `grep -qF -e 'no projeto, a ajuda sai por seção, com as frentes' bin/prumo.test.mjs && sh testar.sh bin/prumo.test.mjs`
2. `grep -qF -e 'fora do projeto, a ajuda diz como começar' bin/prumo.test.mjs && sh testar.sh bin/prumo.test.mjs`
3. `grep -qF -e 'as seis formas de pedir ajuda dão a mesma tela' bin/prumo.test.mjs && sh testar.sh bin/prumo.test.mjs`
4. `grep -qF -e 'ajuda de um comando' bin/prumo.test.mjs && sh testar.sh bin/prumo.test.mjs`
5. `grep -qF -e 'frentes pelo npx diz o caminho que existe ali' bin/prumo.test.mjs && sh testar.sh bin/prumo.test.mjs`

#### AC-3805 — A ajuda das frentes

- **Dado** um projeto com o prumo
- **Quando** a pessoa roda `./prumo frentes --help` ou `./prumo ajuda frentes`
- **Então** saem duas seções, a de quem trabalha numa frente e a do que o assistente e os ganchos chamam, com a saída 0
- **E** sem subcomando, ou com um que não existe, a tela segue no stderr, com a saída 2

Verificação:
1. `grep -qF -e 'ajuda-das-frentes-em-duas-secoes' pecas/scripts/frentes/frentes.test.sh && grep -qF -e 'ajuda-frentes-pelo-atalho' pecas/scripts/prumo.test.sh && sh testar.sh pecas/scripts/frentes/frentes.test.sh pecas/scripts/prumo.test.sh`
2. `grep -qF -e 'subcomando-desconhecido-sai-2' pecas/scripts/frentes/frentes.test.sh && sh testar.sh pecas/scripts/frentes/frentes.test.sh`

#### AC-3806 — A tela responde com o que a pessoa digitou

- **Dado** um comando do pacote chamado pelo `./prumo`
- **Quando** a tela manda rodar outro comando do prumo
- **Então** ela diz `./prumo ...`
- **E** chamado pelo `npx`, o texto é o de hoje, menos na ajuda e na linha do fim da instalação, que ensinam o atalho onde ele existe
- **E** as telas do `remover`, e o `instalar` que vem depois dele, seguem com o `npx`
- **E** nenhum arquivo gravado muda por causa do atalho, e a mensagem para a equipe segue com o `npx`
- **E** o assistente aberto no fim da instalação não herda a variável do atalho

Verificação:
1. `grep -qF -e 'chamado pelo atalho, a tela diz ./prumo' tests/atalho-telas.test.py && sh testar.sh tests/atalho-telas.test.py`
2. `grep -qF -e 'chamado pelo npx, o texto é o de sempre' tests/atalho-telas.test.py && sh testar.sh tests/atalho-telas.test.py`
3. `grep -qF -e 'no remover e depois dele, a tela diz o npx' tests/atalho-telas.test.py && grep -qF -e 'a recusa do clonar manda instalar pelo npx' tests/atalho.test.py && sh testar.sh tests/atalho-telas.test.py tests/atalho.test.py`
4. `grep -qF -e 'nenhum arquivo muda, e a equipe recebe o npx' tests/atalho-telas.test.py && sh testar.sh tests/atalho-telas.test.py`
5. `grep -qF -e 'o assistente aberto não herda a variável do atalho' tests/atalho-telas.test.py && sh testar.sh tests/atalho-telas.test.py`

### US-3802 — Nada do que protege se perde

Como quem usa o prumo com vários assistentes, quero que o atalho obedeça às mesmas travas.

#### AC-3807 — O subagente não assume frente pelo atalho

- **Dado** um subagente do Claude Code
- **Quando** ele roda `./prumo frentes assumir <frente>` ou `./prumo frentes frente <plano> <n>`
- **Então** a trava barra, com a mensagem do `frentes.sh`
- **E** `./prumo frentes frente`, sem argumento, e os outros comandos passam

Verificação:
1. `grep -qF -e 'atalho-nao-assume' pecas/claude/hooks/prumo_frente/trava-frente.test.py && sh testar.sh pecas/claude/hooks/prumo_frente/trava-frente.test.py`
2. `grep -qF -e 'atalho-le-a-frente' pecas/claude/hooks/prumo_frente/trava-frente.test.py && sh testar.sh pecas/claude/hooks/prumo_frente/trava-frente.test.py`

#### AC-3808 — Está escrito, e a safety-net é a mesma

- **Dado** o README, a documentação e a tela do fim da instalação
- **Quando** alguém procura como rodar um comando
- **Então** os três mostram o `./prumo`, com as seções da ajuda no README
- **E** nenhum arquivo da safety-net mudou

Verificação:
1. `grep -qF -e './prumo frentes assumir' README.md && grep -qF -e './prumo' docs/DOCUMENTACAO.md && grep -qF -e './prumo --help' instalador/tela/fim.py && sh testar.sh tests/instalar-fim.test.py`
2. `git diff --quiet e676fb7 -- pecas/claude/hooks/safety-net.sh pecas/claude/hooks/guarda pecas/opencode/plugins/safety-net.js pecas/opencode/plugins/safety-net.test.mjs tests/guarda ':(glob)tests/guarda-*.test.py'`

## Contratos

### C1 — O atalho (`pecas/scripts/prumo`, modo 755, destino `prumo` na raiz)

- A segunda linha é `# prumo:atalho-do-kit`: é a marca que separa o arquivo do kit do arquivo da pessoa.
- `raiz` é a pasta do próprio arquivo. Do `spec/_fontes` ele só usa o `kit.json` e o `frentes.sh`, e não carrega nenhum módulo.
- `PRUMO_ATALHO=1` vai exportada em todo comando, menos no `remover`: este arquivo sai com ele, e a tela não pode mandar rodar o que não existe mais.
- `./prumo frentes [...]`, com o primeiro argumento comparado inteiro, como a trava faz: `exec sh "$raiz/spec/_fontes/frentes.sh" "$@"`, na pasta de quem chamou. `./prumo ajuda frentes` e `./prumo help frentes` valem `./prumo frentes --help`.
- O resto: `exec npx --yes "@bsdesenv/prumo@<versão>" "$@"`, na raiz, com o teclado de quem chamou. A versão é o começo `X.Y.Z` do campo `versao` do `spec/_fontes/kit.json`; é `latest` no `atualizar` e quando o `kit.json` falta ou não diz a sua.
- Falta o `frentes.sh`: `prumo: faltam arquivos do prumo neste projeto (spec/_fontes). Rode: ./prumo atualizar --aplicar`, saída 2. Falta o `npx`: `prumo: falta o npx, que vem com o Node 22 ou mais novo (https://nodejs.org).`, saída 1.

### C2 — O nome ocupado (`instalador/atalho.py`)

- `ATALHO = "prumo"`; `ocupado(proj)`: verdadeiro quando a raiz tem uma pasta, um link ou um arquivo sem a marca de C1. É a única conta: quem copia, compara ou remove pergunta a ela. A marca se lê nos primeiros 512 bytes, como no `bin/prumo.mjs`.
- A peça entra no `maquina.json` com `"grupo": "pecas/scripts/prumo"`, como toda peça sozinha, e `"executavel": true`, fora da chave `grupos` do ambiente. É pulada quando o nome está ocupado.
- Quem clona ou recebe o ambiente ganha o atalho pela conta que o `atualizar` já faz com toda peça: o que falta entra, a cópia de uma versão anterior do kit é trocada, a que a pessoa editou fica.
- A linha da tela: `prumo: já existe aqui algo chamado prumo, que é seu; o atalho não foi criado. Use npx @bsdesenv/prumo.`

### C3 — As telas da ajuda (`bin/prumo.mjs`)

O projeto é a pasta atual, ou a primeira acima dela, com `spec/_fontes/kit.json`. O comando da tela é `./prumo` quando o atalho do kit está na raiz dele. Senão, é `npx @bsdesenv/prumo@<versão>`, com a versão lida do `package.json`, e a seção Frentes traz uma linha só: `sh spec/_fontes/frentes.sh --help    os comandos das frentes`. Nenhuma linha passa de 80 colunas.

`frentes` digitado pelo `npx` sai 2 e diz, no stderr, `As frentes rodam do projeto:` com o começo que vale ali pela mesma regra, `./prumo frentes` ou `sh spec/_fontes/frentes.sh`. Fora de um projeto, diz `Esta pasta ainda não tem o prumo.` e como instalar.

No projeto:

```text
  Uso       ./prumo <comando> [opções]

  Frentes: dois ou mais devs no mesmo plano
    frentes assumir <frente>   pega a sua frente e prepara o branch
    frentes frente             diz em que frente esta pasta está
    frentes dono <arquivo>     diz de quem é um arquivo
    frentes faixa              antes do push: há arquivo de outra frente?
    frentes comunicar          manda um recado a outra frente
    frentes comunicados        mostra os recados que chegaram

  Equipe: o ambiente de IA guardado à parte
    ambiente iniciar           começa a guardar à parte, uma vez por projeto
    ambiente remoto <url>      escolhe o servidor da equipe, uma vez
    ambiente receber           traz o que os outros enviaram
    ambiente salvar            guarda o que você mudou
    ambiente enviar            manda aos outros o que foi salvo
    ambiente estado            diz o que falta salvar ou enviar

  Projeto
    painel                     planos, tarefas e quem fez o quê
    problemas                  o que costuma dar errado e como resolver
    atualizar                  mostra o que há de novo; --aplicar traz
    instalar                   termina ou muda a instalação
    remover                    tira o prumo, com cópia de segurança antes

  Detalhe de um comando: ./prumo <comando> --help
```

Fora dele:

```text
  Uso       npx @bsdesenv/prumo@1.12.0 <comando> [opções]

  Esta pasta ainda não tem o prumo.

  Começar
    instalar                   instala no projeto desta pasta, com perguntas
    instalar --recomendado     o recomendado, sem perguntas
    instalar --simular         mostra o que faria, sem escrever nada

  A equipe já usa o prumo neste projeto?
    instalar                   e escolha "Usar o ambiente da equipe"
    ambiente clonar <url>      o mesmo, num comando só

  Antes de instalar
    problemas                  o que costuma dar errado e como resolver
    caminho                    mostra onde está a pasta do kit
    --version                  mostra a versão do pacote

  Detalhe de um comando: npx @bsdesenv/prumo@1.12.0 <comando> --help
```

### C4 — A ajuda das frentes (`pecas/scripts/frentes/uso.sh`)

`--help`, `-h`, `-help`, `help` e `ajuda` saem no stdout com 0. Sem subcomando, ou com um que não existe, a mesma tela sai no stderr com 2, como hoje. O comando do topo é `./prumo frentes` com a `PRUMO_ATALHO` ligada, e `sh spec/_fontes/frentes.sh` sem ela.

```text
Uso: ./prumo frentes <comando>

Quem trabalha numa frente
  assumir <frente> [--nome <nome>] [--de <nome atual>]
                                  pega a frente inteira e prepara o branch
  frente                          diz em que frente esta pasta está
  frente <plano> [<n>] [--nome <nome>]
                                  grava a frente da pasta, sem mexer no branch
  dono <arquivo>                  diz o plano, a tarefa e a frente do arquivo
  faixa                           antes do push: há arquivo de outra frente?
  comunicar <destino> <texto>     manda um recado a uma frente, ou a todas
  comunicar --mesmo <id> <texto>  diz que o caso aberto também é seu
  comunicar --fechado <id> <texto>
                                  encerra o caso
  comunicados                     mostra os recados novos para a sua frente
  prompt <frente>                 imprime o texto que o assistente segue

O assistente e os ganchos do git chamam
  prompts [--conferir] <plano>    gera os textos das frentes
  ci [--esperar | --fechar]       a linha do CI do commit
  pode-sair                       o portão do lançamento
  indice                          o commit tem arquivo de outra frente?
  planos [--ambiente] <antes> <depois>
                                  o plano que mudou pode sair daqui?
  trailer <arquivo da mensagem>   escreve Plano: e Frente: no commit
```

### C5 — O começo do comando nas telas (`instalador/problemas.py`)

- `PACOTE` é `npx @bsdesenv/prumo@<versão>`, sempre.
- `NPX` e `NPX_YES` valem `./prumo` quando a `PRUMO_ATALHO` veio ligada, e o texto de hoje sem ela. Só este arquivo lê a variável no pacote, e quem já escreve com os dois não muda.
- Usa `PACOTE` o `instalar` que a tela manda rodar depois de um `remover`: a dica da equipe, no `instalar.py`, e a recusa do `instalador/ambiente/clonar.py`.
- O `_ambiente` do `instalador/tela/abrir.py`, que já tira o que o npm pôs, tira também a `PRUMO_ATALHO`: a permissão do assistente é pelo texto com o `npx`.
- Seguem com o `npx` escrito: a mensagem para a equipe (`instalador/ambiente/troca.py`), o painel, o que os ganchos do git dizem e as permissões do `settings.json`.

## Grafo de execução

```plano
limite: 4
devs: 1
depois: 311226-nenhuma-frente-solta
justificativa: a ajuda do pacote, a trava e a ajuda das frentes começam juntas; o atalho com as telas espera as duas últimas, o instalador espera o atalho, e os textos esperam as telas prontas
parada: etapa vermelha para a fila; mudança num contrato (C1 a C5) volta à sessão

### T-3800 — O atalho, e a tela que responde por ele [concluida]
- refs: AC-3800, AC-3805, AC-3806
- depende: T-3802, T-3803
- escreve: pecas/scripts/prumo, pecas/scripts/prumo.test.sh, instalador/problemas.py, instalador/tela/abrir.py, instalar.py, tests/atalho-telas.test.py
- possui: ContratoAtalho
- le: -
- contexto: leia antes "Para quem executa", D5, D7, C1 e C5. O script e os trechos dos três arquivos Python saem do `ensaio.patch`, provados, menos o `case` do `frentes`. O teste do script usa um `npx` de mentira no PATH, que imprime a pasta, os argumentos um por linha, a variável e se o teclado é um terminal, e sai com um código escolhido. O teste das telas monta o pacote com a `kit_do_npm`, instala, copia o atalho do kit para a raiz e roda cada comando duas vezes, em dois projetos iguais: pelo `./prumo`, com um `npx` de mentira que chama o `bin/prumo.mjs`, e direto por ele. A hora e o caminho do projeto saem da comparação, e as linhas do painel ficam como estão
- prova: com o `kit.json` em `v1.12.0-3-gabc`, roda a 1.12.0; `./prumo "frentes x" assumir x.1` vai ao `npx`, e não ao `frentes.sh`; com um `spec/_fontes` só com o `kit.json` e o `frentes.sh`, os dois caminhos funcionam; com o PATH sem `npx` nem `node`, o `frentes` funciona e o `painel` diz o que falta; sem o `spec/_fontes`, o `frentes` sai 2 com a linha de C1 e o `atualizar` roda; com a `PRUMO_ATALHO` exportada também no `remover`, o caso dele falha
- verifica: sh testar.sh pecas/scripts/prumo.test.sh tests/atalho-telas.test.py tests/instalar-abrir.test.py tests/instalar-equipe.test.py tests/problemas.test.py
- executor: mecanico
- motivo_depende: a prova roda a ajuda das frentes pelo atalho, e os testes que instalam do kit recusam peça mudada e não commitada, que é o que as duas deixam enquanto andam

### T-3801 — A ajuda por seção, no pacote [concluida]
- refs: AC-3804
- depende: -
- escreve: bin/prumo.mjs, bin/prumo.test.mjs, tests/doc-comandos.test.py
- possui: -
- le: -
- contexto: leia antes "Para quem executa", D6 e C3. A tela mora em `uso()`, e quem decide o que é ajuda é o começo do `principal()`. A pasta e o atalho se olham só com leitura de arquivo, sem chamar programa, e a marca do atalho é a de C1. A linha com o nome e a versão, as cores e o rodapé ficam como estão. O comando desconhecido segue com a saída 2 e a tela no stderr. Os casos de hoje do teste que olham a lista corrida passam a olhar as seções, e o `tests/doc-comandos.test.py` deixa de pedir o exemplo `problemas editada` ao `bin/prumo.mjs`
- prova: as duas telas saem letra por letra como em C3, com a versão do `package.json`; numa subpasta sai a do projeto; com o nome ocupado, a tela e a resposta ao `frentes` trazem o caminho pelo `spec/_fontes`
- verifica: sh testar.sh bin/prumo.test.mjs tests/doc-comandos.test.py
- executor: mecanico

### T-3802 — A trava vê o atalho [concluida]
- refs: AC-3807
- depende: -
- escreve: pecas/claude/hooks/prumo_frente/regra.py, pecas/claude/hooks/prumo_frente/trava-frente.test.py
- possui: -
- le: -
- contexto: leia antes "Para quem executa" e D8. O trecho que compara o nome do programa com `SCRIPTS_DA_FRENTE` ganha o atalho: programa de nome `prumo` com o primeiro argumento `frentes` vale como `frentes.sh` com o resto, também dentro de `sh ./prumo ...` e com caminho antes do nome. O `prumo` com outro primeiro argumento passa. Na mesma gravação, dois restos do juiz do 311226: `rodar_sh` lê a saída com `encoding="utf-8", errors="replace"`, como a leitura dos comunicados já faz, e as duas leituras de linha da saída (`donos` e `frente_da_sessao`) separam só por `\n`, não por `splitlines()`. No comentário do topo, a frase que diz que o validador deixa de fora o plano inválido ganha a exceção que ele já descreve: o repartido com erro fica. O gancho desta pasta roda este arquivo: prove a versão inteira numa cópia do kit e grave aqui de uma vez, nunca em partes
- prova: num subagente, `./prumo frentes assumir x.1`, `sh ./prumo frentes frente x 1` e `cd sub && ../prumo frentes assumir x.1` barram; `./prumo frentes comunicados` e `./prumo painel` passam; os três primeiros passavam no `regra.py` de antes. Com `dev_1` em Latin-1, o ex-dono lê com quem a frente está, e não que a trava falhou; um nome com U+2028 seguido de `perdida:` não vira outra linha
- verifica: sh testar.sh pecas/claude/hooks/prumo_frente/trava-frente.test.py
- executor: mecanico

### T-3803 — A ajuda das frentes [concluida]
- refs: AC-3805
- depende: -
- escreve: pecas/scripts/frentes.sh, pecas/scripts/frentes/uso.sh, pecas/scripts/frentes/frentes.test.sh
- possui: -
- le: -
- contexto: leia antes "Para quem executa" e C4. As cinco formas de pedir ajuda se reconhecem na casca, que já manda o que não conhece ao `uso.sh`; a tela mora só nele. A linha que diz que o subcomando não tem módulo nesta versão fica
- prova: a tela sai letra por letra como em C4, no stdout com 0 e no stderr com 2; com a `PRUMO_ATALHO` ligada muda só o topo; nenhuma linha passa de 80 colunas
- verifica: sh testar.sh pecas/scripts/frentes/frentes.test.sh
- executor: mecanico

### T-3804 — O instalador põe, atualiza e tira [concluida]
- refs: AC-3801, AC-3802, AC-3803, AC-3806, AC-3808
- depende: T-3800
- escreve: maquina.json, instalador/atalho.py, instalador/borda/projeto.py, instalador/copias.py, instalador/remocao.py, instalador/git.py, instalador/ambiente/clonar.py, instalador/ambiente/troca.py, instalador/tela/fim.py, atualizar.py, tests/atalho.test.py, tests/instalar-fim.test.py, tests/instalar-saida.test.py, tests/instalar-auditoria.test.py, tests/gerar-demonstracoes.test.py, docs/site/index.html, docs/site/img/instalador.png, docs/DOCUMENTACAO.md
- possui: -
- le: ContratoAtalho
- contexto: leia antes "Para quem executa", D1 a D4, C2 e C5. O ensaio mostra os pontos do instalador que pedem mudança, e as duas diferenças estão em "Para quem executa". A tela do fim da instalação ganha uma linha antes da chamada ao assistente: `Os comandos do prumo aqui: ./prumo --help`, ou com o `npx` quando o nome está ocupado. A recusa do `clonar.py` passa ao `PACOTE`, com o caso dela no `tests/atalho.test.py`. As duas linhas do exclude vão pela função que o `git.py` já usa para escrever nele. A conta de arquivos instalados sobe em um nos testes que a trazem, na tela do fim da instalação em `docs/DOCUMENTACAO.md` e na do site, que se regrava pelo script que a gera. Depois dela, a imagem do README, que traz as mesmas contas: `python3 manutencao/gerar-instalador-png.py`, que pede o Chrome ou o Chromium. O gabarito da saída mora no próprio `tests/instalar-saida.test.py` e se regrava com `--gravar`, com o diff na mão
- prova: os casos do ensaio passam com os nomes dos AC, mais o da instalação antiga sem o destino gravado, o de quem só recebe e o de quem editou um arquivo das frentes; a cópia de uma versão anterior é trocada no `receber`, e a editada fica; tirada a segunda linha do exclude, o caso da pasta da pessoa falha
- verifica: sh testar.sh tests/atalho.test.py tests/atualizar.test.py tests/atualizar-ambiente.test.py tests/atualizar-sem-escrita.test.py tests/remover.test.py tests/ambiente-clonar.test.py tests/ambiente-dois-devs.test.py tests/atualizacao-pacote.test.sh tests/arquitetura.test.py tests/manifesto.test.py tests/instalar-fim.test.py tests/instalar-saida.test.py tests/instalar-auditoria.test.py tests/gerar-demonstracoes.test.py tests/doc-telas.test.py tests/site.test.sh
- executor: pleno
- decidir: código não lido: em que ponto do `ambiente receber` o atalho se confere sem somar escrita quando nada mudou, e como a conta do exclude se faz sem repetir o que o `git.py` já faz
- justificativa_pleno: a peça passa pelos cinco comandos do instalador, e a regra do nome ocupado tem de ser uma só para todos

### T-3805 — O que a pessoa lê [concluida]
- refs: AC-3808
- depende: T-3801, T-3803, T-3804
- escreve: README.md, docs/DOCUMENTACAO.md, CHANGELOG.md, docs/plans/README.md
- possui: -
- le: -
- contexto: leia antes "Para quem executa", as Decisões, os Limites aceitos e C1 a C4. No README, a seção "Comandos" passa a ter as seções da ajuda, com o `./prumo`; o que se roda antes de instalar segue com o `npx`. O trecho que lista o que usa a internet diz que o `./prumo` busca o pacote no npm, como o `npx`, e que as frentes não. Na documentação: "O comando", "O contrato da linha de comando", as seções das frentes e "Problemas comuns", com o caso do nome ocupado; onde ela fala da `trava-frente`, o que cada assistente cobre
- prova: cada comando citado no README roda num projeto recém-instalado, e nenhuma linha diz que o prumo só se chama pelo `npx`
- verifica: sh testar.sh tests/doc-ambiente.test.py tests/doc-comandos.test.py tests/doc-rede.test.py tests/doc-telas.test.py tests/indice-planos.test.py
- executor: pleno
- decidir: pergunta: a tabela de comandos do README repete as seções inteiras da ajuda | traz só os comandos do dia a dia e manda para `./prumo --help`
- motivo_depende: o texto mostra as telas prontas

### T-3806 — O fecho [concluida]
- refs: AC-3802, AC-3808
- depende: T-3802, T-3805
- escreve: docs/plans/311226-2-o-comando-no-projeto.md, docs/plans/311226-2-o-comando-no-projeto/ensaio.patch
- possui: -
- le: -
- contexto: leia antes "Para quem executa" e D9. À mão, com a tag `v1.12.0` de verdade: três projetos descartáveis (o ambiente no projeto, só na máquina e à parte com dois devs), atualizados com esta árvore. Em cada um, a ajuda, um comando de frente e um do ambiente pelo `./prumo`, no terminal, num subagente do Claude Code e no OpenCode, por meio das travas de cada um. O remendo do ensaio já cumpriu o papel dele, e a pasta sai. O `frentes.sh ci --fechar` deste plano confere também o 311226, que fechou antes do envio
- prova: a saída dos três vai para a `## Execução`; a suíte inteira passa; o `git diff` da AC-3808 é vazio
- verifica: sh testar.sh
- executor: pleno
- decidir: código não lido: como os testes chamam as travas pelos dois assistentes sem abrir um de verdade
- motivo_depende: é a prova do conjunto, e só vale com o código e os textos prontos
```

## Comunicados

## Execução

Etapa 1, em 31/12/2026: T-3801, T-3802 e T-3803, as três pelo `mecanico`, com o diff conferido pela etapa. `sh testar.sh` inteira num clone com as três juntas, com 201 harnesses verdes em 654 s, saída 0; o `git diff` da AC-3808 saiu 0. `ci: sem run (d67ab4f)`: a `desenv` ainda não foi enviada.

- T-3802: os cinco comandos do `atalho-nao-assume` e os dois casos de codificação falham com o `regra.py` de antes, e passam com o novo.
- T-3803: as cinco formas de pedir ajuda ficam só na casca, que as passa ao `uso.sh` como `--help`.
- Para a T-3800: no script do ensaio, o `case "${1:-} ${2:-}" in "frentes "*)` aceita também `./prumo "frentes x" assumir <frente>`, que chega ao `frentes.sh assumir`, e a trava, que pede o primeiro argumento igual a `frentes`, deixa passar. O script tem de comparar o primeiro argumento inteiro, com um caso no teste dele.

Etapa 2, em 31/12/2026: T-3800, pelo `mecanico`. `sh testar.sh` inteira num clone, com 203 harnesses verdes em 689 s, saída 0; o shellcheck do CI, sem aviso novo; o `git diff` da AC-3808 saiu 0. `ci: sem run (c0c1fb1)`.

- As falhas do teste das telas eram do teste, e não do atalho: a instalação de prova não ficava pronta, sem as lacunas preenchidas e sem a escolha do `release`, e a mensagem para a equipe esperava; e a hora no nome do backup do `remover` entrava na comparação quando o segundo virava. Na primeira rodada as árvores também diferiam, só porque a pasta de memória do Claude leva o nome da pasta de cada lado; com o caminho trocado por nome, saíram iguais em todas as seguintes.
- Cinco mutações, cada uma pega pelo caso dela: a `PRUMO_ATALHO` também no `remover`, o `case` do ensaio, o assistente com a variável, a mensagem para a equipe com `./prumo` e um arquivo gravado com o texto da tela.

Etapa 3, em 31/12/2026: T-3804, pelo `pleno`. `sh testar.sh` inteira num clone, com 204 harnesses verdes em 703 s, saída 0; o shellcheck do CI, sem aviso novo; o `git diff` da AC-3808 saiu 0. `ci: sem run (89f30f2)`.

- No `receber`, o atalho se confere depois que o ambiente chegou, ainda na vez dele, e só com a saída 0: em dia, nada se escreve. A conta é a do `atualizar`, tirada do `diagnostico.py` para os três usarem a mesma.
- As duas linhas do exclude se decidem no fim do `atualizar`, do `clonar` e do `receber`, pelo `git check-ignore` do `spec/_fontes`: antes disso as linhas da spec ainda não existem. Elas só saem em par, porque um `/prumo` sozinho é da pessoa.
- A primeira rodada da suíte reprovou o `tests/igualdade-escolhas.test.py`, que o plano não previa: o exclude dos nove casos em que o git ignora o `spec/_fontes` ganhou as duas linhas da D4. O gabarito foi regravado com o `--gravar`, e o diff dele são só essas linhas.
- A linha do fim da instalação diz `./prumo --help` também a quem chamou pelo `npx`, como a tarefa manda, e o AC-3806 só abria exceção para a ajuda. O caso do `tests/atalho-telas.test.py` desconta essa linha exata, e nenhuma outra.
- Quatro mutações, cada uma pega pelo caso dela: sem a linha `!/prumo/`, o nome ocupado sempre falso, o `receber` sem o atalho e a cópia editada trocada.
- Menores, sem correção: um `instalar --etapa` sem as peças mostra a linha do `./prumo` antes de ele existir; o `ambiente clonar` direto, com o nome ocupado, pula o atalho sem dizer. O terceiro, um arquivo `prumo` da pessoa que ela não pode ler, derrubava a conta do nome ocupado, e a sessão o corrigiu no fecho.

Etapa 4, em 31/12/2026: T-3805, pelo `pleno`. `sh testar.sh` inteira num clone, com 204 harnesses verdes em 706 s, saída 0; o shellcheck do CI, sem aviso novo; o `git diff` da AC-3808 saiu 0. `ci: sem run (4392dbe)`.

- Decisão: a tabela do README traz as três seções só com os doze comandos do dia a dia, e manda para `./prumo --help`. Uma cópia da ajuda inteira envelheceria sem teste que a compare.
- Os comandos do README rodaram num projeto recém-instalado, com um `npx` de mentira. O `ambiente remoto` rodou com `--help`; o `frentes assumir` e o `comunicar` saíram 1 com a recusa deles, porque ali não há servidor nem frente.
- Dois testes fora do `escreve` mudaram: o `tests/doc-ambiente.test.py` barrava no README todo `prumo ambiente`, que o AC-3808 pede com o `./`, e ganhou as seções; o `tests/doc-painel.test.py` passou a ler também o `./prumo painel`.
- Menor, sem correção: o `ambiente receber` também pula o nome ocupado sem dizer, como o `ambiente clonar`. A documentação só promete o aviso no `instalar` e no `atualizar`.

Etapa 5, em 31/12/2026: T-3806, pelo `pleno`, sem mudança de código. `sh testar.sh` inteira num clone, com 204 harnesses verdes em 701 s, saída 0; o shellcheck do CI, sem aviso novo; o `git diff` da AC-3808 saiu 0.

Três projetos instalados com a tag `v1.12.0` de verdade e atualizados com o a346c27. A versão nova não está publicada: um `npx` de mentira anota os argumentos e roda o pacote do clone. As telas saíram num pseudoterminal de 80 colunas.

| Projeto | O `./prumo` depois do `atualizar --aplicar` | O git do código |
|---|---|---|
| ambiente no projeto | modo 755 | vai no commit, e o clone de um colega já o traz |
| ambiente só na máquina | modo 755 | não o mostra |
| à parte, Ana na versão nova e Beto na 1.12.0 | Ana ganha o dela no `atualizar`; Beto, no primeiro `ambiente receber` com a versão nova | não o mostra, e o servidor nunca o teve |

- Ainda na 1.12.0, Beto recebeu, salvou e enviou, com a saída 0, e Ana recebeu o que ele mandou.
- Nos três, e nos dois devs do último: `./prumo --help` sai 0, igual a C3 linha a linha; `./prumo frentes --help` sai 0, igual a C4; `./prumo ambiente estado` sai 0; `./prumo frentes frente` sai 1 com `sem frente gravada`, como na 1.12.0, e com um plano de teste grava e lê a frente com a saída 0.
- No Claude Code, pelos ganchos que o `settings.json` de cada projeto declara: num subagente a ajuda, a leitura da frente e o `ambiente estado` passam, e o `./prumo frentes assumir x.1` e o `./prumo frentes frente x 1` são barrados, o primeiro com a mesma mensagem do `frentes.sh`. Na sessão principal todos passam.
- No OpenCode, pelo plugin de cada projeto: todos passam, também o `assumir`, como está nos Limites aceitos. O `git reset --hard`, posto de controle, é barrado nos dois assistentes.
- Sem conferir: um assistente aberto de verdade, o `npx` de verdade com a versão publicada e o macOS, que fica para o CI.
- `ci: não enviado (a346c27)`, de `frentes.sh ci --fechar`: o envio é de quem coordena, e o CI do Linux e o do macOS conferem então este plano e o 311226.

Fecho, em 31/12/2026, pela sessão:

- O arquivo `prumo` que não se deixa ler conta como da pessoa. O caso novo do `tests/atalho.test.py` instala, atualiza e remove com ele na raiz; com o código de antes, os três caem com `PermissionError`.
- O atalho rodou com o `npx` de verdade, de uma subpasta e com o `kit.json` em `v1.12.0-3-gabc`: respondeu o pacote 1.12.0 publicado.
- Emenda do AC-3806: a exceção do texto pelo `npx` vale também para a linha do fim da instalação, que o AC-3808 já pedia.
- O CI do c0c1fb1, com a etapa 1 e o 311226, saiu verde no Linux, com Python 3.8 e 3.12, e no macOS. O das etapas 2 a 5 roda com o envio deste fecho, e confere antes da tag.
- O CI do b8d2623 saiu verde no Linux, com Python 3.8 e 3.12, e vermelho no macOS, só em `tests/atalho-telas.test.py`: a pasta temporária longa do macOS faz a tela partir o caminho, e a comparação não o reconhecia. Era defeito do teste, e não do comando. Corrigido e conferido aqui com pastas de 4, 50, 68 e 120 letras; o macOS confere no próximo envio.
- `python3 pecas/claude/medir-consumo.py`, Claude Code, histórico inteiro: 39634 chamadas, US$ 2664.58; delegação 72.7% (meta 50%); lote 70.8% de respostas com uma ferramenta (meta abaixo de 60%, violada).

## Conferência

Painel, até aqui: 1 juiz · direção, em 31/12/2026, porque o plano espera na fila. O painel do validador roda na vez dele.

- direção · juiz-medio · 0 BLOQUEIA, 4 CORRIGE, 1 NOTA

Aceitos: o atalho dependia de um módulo das frentes que uma versão anterior não tem, e passou a ler a versão sozinho (C1); a resposta ao `frentes` pelo `npx` mandava rodar o `./prumo` onde esse nome é da pessoa (C3); faltavam na ajuda o comando que escolhe o servidor e o que traz o ambiente num computador novo (C3); e a nota, o grupo de atualização, que passou a ser só dele (D1).
Aceito em parte: levar o `./prumo` a toda mensagem custava mais do que valia. Ficou o valor único de C5, e saíram a troca nas mensagens das frentes, nas do painel e na ajuda de cada comando, com uma tarefa inteira.
Depois do juiz, a prova em pares do C5 achou o que ninguém tinha visto: no fim do `remover` a tela mandava rodar o arquivo que acabava de sair, e a variável chegava ao assistente aberto no fim da instalação. Os dois estão em C1 e C5.
Sem fechamento: não houve BLOQUEIA.

Painel: 2 juízes · coerência e execução · trava e segurança, em 31/12/2026. A trava roda sobre o diff da T-3802, depois da etapa 1.

- coerência e execução · juiz-medio · 0 BLOQUEIA, 4 CORRIGE, 0 NOTA

Aceitos: a T-3800 passa a esperar a T-3802 e a T-3803, porque a prova dela mostra a ajuda das frentes e instala do kit, que recusa peça mudada e não commitada; e a imagem do README, que traz a conta de arquivos e não estava em tarefa nenhuma.
Aceito em parte: a linha do `clonar.py` estava sem prova. O juiz a levava para a T-3800; ela ficou na T-3804, com um caso próprio no teste dela, porque quem lê um contrato não escreve arquivo do dono dele.
O que o juiz deixou sem conferir, que testes o desenho muda, a sessão fechou com a suíte inteira numa cópia com o ensaio aplicado: 196 verdes e 4 vermelhos, todos pela conta de arquivos e pela linha do exclude. Três já estavam na T-3804; o gabarito do `tests/instalar-saida.test.py` entrou.
Sem fechamento: não houve BLOQUEIA.

- trava e segurança (T-3802) · juiz-forte, depois da etapa 1 · 0 BLOQUEIA, 1 CORRIGE, 3 NOTA

Em cerca de 120 chamadas do gancho, a trava velha contra a nova: nenhum comando ficou mais frouxo, os inocentes passam, e o diff não pede mudança.
Aceito: a decisão sobre o `case` do ensaio morava só na `## Execução`, que a T-3800 não manda ler; foi para C1, para "Para quem executa" e para a prova dela.
A nota do caminho em Latin-1 mostrou um defeito anterior, do validador: em UTF-8, o `grep` para no byte estranho e a lista de donos sai cortada, sem aviso. Corrigido fora deste plano, com o registro no 311226.
Ficam como limite: o nome de pessoa com um retorno de carro no meio, e a variável que guarda as palavras do comando (`A="frentes assumir"; ./prumo $A x.1`), que já passava com o `frentes.sh`.
Sem fechamento: não houve BLOQUEIA.

## Aprovação

Pedido do dono em 31/12/2026, em duas mensagens: uma ajuda bem estruturada por seção, porque os comandos são muitos e os das frentes importam; e um jeito de chamar o prumo dentro da pasta do projeto sem o endereço do pacote, desde que não seja gambiarra, e nunca instalado na máquina inteira.
Ele viu a tela da ajuda e o `./prumo` na conversa e respondeu "sim" a preparar o plano, começar quando o 311226 fechar e sair na mesma versão.
