# O comando dentro do projeto

> 31/12/2026 · kit `prumo` · plano · status: proposto · devs: 1 ·
> Pedido do dono em 31/12/2026: uma ajuda por seção, com as frentes, e um jeito de chamar o prumo no projeto sem o `npx`, sem gambiarra. Ele deu o sim no mesmo dia (ver Aprovação); o status muda quando o [311226](311226-nenhuma-frente-solta.md) fechar, porque só há um plano ativo por vez.
> Lema: a pessoa digita `./prumo` e acha tudo o que pode fazer dali.

pode sair: não — vai na mesma versão do 311226, com o aval do dono.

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
- a safety-net deixa o `./prumo` passar como está. A trava das frentes barra o subagente no `sh spec/_fontes/frentes.sh assumir` e não o barra no `./prumo frentes assumir`: é o furo da D8.

## Fora de escopo

- Instalar o prumo na máquina, criar alias no terminal da pessoa ou somar dependência ao `package.json` do projeto.
- Trocar o que os ganchos e os prompts dizem ao assistente: eles seguem com `npx @bsdesenv/prumo ...` e `sh spec/_fontes/frentes.sh`, porque a permissão do assistente no `settings.json` é por esse texto.
- Windows fora do WSL2, que o kit não suporta.

## Decisões

- **D1 — Um arquivo do kit na raiz do projeto, `./prumo`.** Entra no `instalar`, se atualiza no `atualizar`, sai no `remover`, como toda peça. Fica no grupo de atualização das frentes, porque usa um arquivo delas: os dois trocam juntos.
- **D2 — O nome da pessoa vale mais.** Se a raiz já tem um arquivo, uma pasta ou um link chamado `prumo` que não é o do kit, nada é criado, nada é tocado e nada entra no exclude. O `instalar` e o `atualizar` dizem isso numa linha, e a ajuda mostra o caminho pelo `npx`.
- **D3 — Ele não viaja no ambiente à parte.** Cada computador ganha o seu do pacote que está rodando: no `instalar`, no `atualizar`, no `ambiente clonar` e no `ambiente receber`. Assim quem está numa versão anterior não vê nada de novo no servidor.
- **D4 — Ele acompanha o `spec/_fontes`.** Onde o git do código ignora essa pasta, ignora também o atalho, com as linhas `/prumo` e `!/prumo/` no `.git/info/exclude`: a segunda deixa a pasta de mesmo nome à vista. Onde o `spec/_fontes` vai no commit do projeto, o atalho vai junto.
- **D5 — As frentes rodam do projeto, sem rede; o resto é o pacote, na versão do projeto.** Só o `atualizar` busca a mais nova, e por isso conserta também a instalação em que faltam arquivos.
- **D6 — Uma ajuda só, que olha a pasta.** Num projeto com o prumo, mostra o dia a dia por seção; fora dele, como começar. `--help`, `-h`, `-help`, `help` e `ajuda` valem o mesmo, e `ajuda <comando>` vale `<comando> --help`.
- **D7 — A tela responde com o que a pessoa digitou.** Chamado pelo atalho, o que o prumo manda rodar ali começa por `./prumo`. O que vai a outra pessoa, a um arquivo ou ao assistente segue com o `npx`, porque lá o atalho pode não existir. Depois do `remover` ele já não existe, e a tela volta ao `npx` sozinha.
- **D8 — O atalho não é um desvio da trava.** O subagente que não pode rodar `frentes.sh assumir` nem gravar uma frente também não pode pelo `./prumo frentes`.
- **D9 — A safety-net não muda uma linha,** com a lista da D8 do 311226.

## Limites aceitos

- É `./prumo`, com ponto e barra: o terminal não procura programas na pasta atual, por segurança.
- O atalho precisa do Node, como o `npx` de hoje; as frentes, não.
- Quem está no ambiente à parte e só recebe ganha o atalho no primeiro `ambiente receber` feito com a versão nova do pacote.
- Quem editou o `./prumo` segura a atualização do grupo das frentes, como em toda peça editada, até dizer qual das duas vale.

## Para quem executa

Vale a seção de mesmo nome do [311226](311226-nenhuma-frente-solta.md), e mais:

- O remendo do ensaio está em `311226-2-o-comando-no-projeto/ensaio.patch`, ao lado deste plano. O `pecas/scripts/prumo` e a `versao_do_pacote` dele estão provados e atendem C1. O resto é ponto de partida: os nomes que valem são os de C2, e ele difere daqui no critério do exclude (a D4 olha se o git ignora o `spec/_fontes`, e não o destino gravado, que falta nas instalações antigas) e no `ambiente receber`, que ele não atende.
- `atualizar.py` e `instalador/ambiente/clonar.py` estão no teto de 600 linhas do teste de arquitetura.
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

Verificação:
1. `grep -qF -e 'versao-do-projeto' pecas/scripts/prumo.test.sh && grep -qF -e 'argumento-com-espaco-inteiro' pecas/scripts/prumo.test.sh && grep -qF -e 'codigo-de-saida' pecas/scripts/prumo.test.sh && sh testar.sh pecas/scripts/prumo.test.sh`
2. `grep -qF -e 'atualizar-busca-a-mais-nova' pecas/scripts/prumo.test.sh && grep -qF -e 'atualizar-conserta-o-que-falta' pecas/scripts/prumo.test.sh && sh testar.sh pecas/scripts/prumo.test.sh`
3. `grep -qF -e 'frentes-sem-rede-e-sem-node' pecas/scripts/prumo.test.sh && sh testar.sh pecas/scripts/prumo.test.sh`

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

Verificação:
1. `grep -qF -e 'no projeto, a ajuda sai por seção, com as frentes' bin/prumo.test.mjs && sh testar.sh bin/prumo.test.mjs`
2. `grep -qF -e 'fora do projeto, a ajuda diz como começar' bin/prumo.test.mjs && sh testar.sh bin/prumo.test.mjs`
3. `grep -qF -e 'as seis formas de pedir ajuda dão a mesma tela' bin/prumo.test.mjs && sh testar.sh bin/prumo.test.mjs`
4. `grep -qF -e 'ajuda de um comando' bin/prumo.test.mjs && sh testar.sh bin/prumo.test.mjs`

#### AC-3805 — A ajuda das frentes

- **Dado** um projeto com o prumo
- **Quando** a pessoa roda `./prumo frentes --help` ou `./prumo ajuda frentes`
- **Então** saem duas seções, a de quem trabalha numa frente e a do que o assistente e os ganchos chamam, com a saída 0
- **E** sem subcomando, ou com um que não existe, a tela segue no stderr, com a saída 2

Verificação:
1. `grep -qF -e 'ajuda-das-frentes-em-duas-secoes' pecas/scripts/frentes/frentes.test.sh && grep -qF -e 'ajuda-frentes-pelo-atalho' pecas/scripts/prumo.test.sh && sh testar.sh pecas/scripts/frentes/frentes.test.sh pecas/scripts/prumo.test.sh`
2. `grep -qF -e 'subcomando-desconhecido-sai-2' pecas/scripts/frentes/frentes.test.sh && sh testar.sh pecas/scripts/frentes/frentes.test.sh`

#### AC-3806 — A tela responde com o que a pessoa digitou

- **Dado** um comando chamado pelo `./prumo`
- **Quando** a tela manda rodar outro comando do prumo
- **Então** ela diz `./prumo ...`, no pacote e nas frentes
- **E** chamado pelo `npx` ou pelo `frentes.sh`, o texto é o de hoje
- **E** depois do `remover`, a tela manda instalar pelo `npx`
- **E** a mensagem para mandar à equipe e o README do painel seguem com o `npx`

Verificação:
1. `grep -qF -e 'chamado pelo atalho, a tela diz ./prumo' tests/atalho-telas.test.py && grep -qF -e 'frentes-dizem-o-atalho' pecas/scripts/frentes/frentes.test.sh && sh testar.sh tests/atalho-telas.test.py pecas/scripts/frentes/frentes.test.sh`
2. `grep -qF -e 'chamado pelo npx, o texto é o de sempre' tests/atalho-telas.test.py && sh testar.sh tests/atalho-telas.test.py`
3. `grep -qF -e 'depois do remover, a tela manda instalar pelo npx' tests/atalho-telas.test.py && sh testar.sh tests/atalho-telas.test.py`
4. `grep -qF -e 'o que vai à equipe ou a um arquivo segue com o npx' tests/atalho-telas.test.py && sh testar.sh tests/atalho-telas.test.py`

### US-3802 — Nada do que protege se perde

Como quem usa o prumo com vários assistentes, quero que o atalho obedeça às mesmas travas.

#### AC-3807 — O subagente não assume frente pelo atalho

- **Dado** um subagente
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
- `raiz` é a pasta do próprio arquivo. `PRUMO_ATALHO`, com o caminho dele, vai exportada nos dois caminhos.
- `./prumo frentes [...]`: `exec sh "$raiz/spec/_fontes/frentes.sh" "$@"`, na pasta de quem chamou. `./prumo ajuda frentes` e `./prumo help frentes` valem `./prumo frentes --help`.
- O resto: `exec npx --yes "@bsdesenv/prumo@<versão>" "$@"`, na raiz, com o teclado de quem chamou. A versão é a de `versao_do_pacote`; é `latest` no `atualizar` e quando o `kit.json` não diz a sua.
- `versao_do_pacote`, nova no `comum.sh`: imprime a versão X.Y.Z gravada no `spec/_fontes/kit.json`, ou nada. É a leitura que hoje mora dentro do `amb`, que passa a chamá-la e segue com a mínima dele.
- Falta o arquivo do `spec/_fontes` que o comando usa: `prumo: faltam arquivos do prumo neste projeto (spec/_fontes). Rode: ./prumo atualizar --aplicar`, saída 2. O `atualizar` não usa nenhum. Falta o `npx`: `prumo: falta o npx, que vem com o Node 22 ou mais novo (https://nodejs.org).`, saída 1.

### C2 — O nome ocupado (`instalador/atalho.py`)

- `ATALHO = "prumo"`; `ocupado(proj)`: verdadeiro quando a raiz tem uma pasta, um link ou um arquivo sem a marca de C1. É a única conta: quem copia, compara ou remove pergunta a ela.
- A peça entra no `maquina.json` com `"grupo": "frentes"` e `"executavel": true`, fora da chave `grupos` do ambiente, e é pulada quando o nome está ocupado.
- A linha da tela: `prumo: já existe aqui algo chamado prumo, que é seu; o atalho não foi criado. Use npx @bsdesenv/prumo.`

### C3 — As telas da ajuda (`bin/prumo.mjs`)

A pasta tem o prumo quando existe `spec/_fontes/kit.json`. O comando da tela é `./prumo` quando o atalho do kit está na raiz. Senão, é `npx @bsdesenv/prumo@<versão>`, com a versão lida do `package.json`, e a seção Frentes traz uma linha só: `sh spec/_fontes/frentes.sh --help    os comandos das frentes`.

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
    Rode o instalar e escolha "Usar o ambiente da equipe".

  Antes de instalar
    problemas                  o que costuma dar errado e como resolver
    caminho                    mostra onde está a pasta do kit
    --version                  mostra a versão do pacote

  Detalhe de um comando: npx @bsdesenv/prumo@1.12.0 <comando> --help
```

### C4 — A ajuda das frentes (`pecas/scripts/frentes/uso.sh`)

`--help`, `-h`, `-help`, `help` e `ajuda` saem no stdout com 0. Sem subcomando, ou com um que não existe, a mesma tela sai no stderr com 2, como hoje. O comando do topo é `./prumo frentes`, ou `sh spec/_fontes/frentes.sh` fora do atalho.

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

### C5 — O que a tela manda rodar

- `pelo_atalho(texto)`, no `instalador/atalho.py`: troca cada `npx @bsdesenv/prumo[@<versão>] <comando>` do texto por `./prumo <comando>` quando `PRUMO_ATALHO` aponta um arquivo que ainda existe; senão, devolve o texto como veio.
- `problemas.comando`, que já escreve o comando na forma que roda no clone do kit, chama a `pelo_atalho` antes. Quem já passa por ela não muda.
- Passam a usar a `pelo_atalho` a ajuda dos cinco comandos (`instalar`, `atualizar`, `remover`, `problemas` e `ambiente`), a pendência do modelo sem resposta e as telas do painel. O pacote do painel roda copiado, longe do `instalador/`, e não a importa: o `painel.py` da raiz a entrega ao `comando.principal`, que a aplica ao que escreve na tela.
- Não passam por ela, e seguem com o `npx`: a mensagem para a equipe (`instalador/ambiente/troca.py`), o README do painel, o que os ganchos do git dizem e as permissões do `settings.json`.
- Nas frentes, a casca exporta `PRUMO_FRENTES`, com `./prumo frentes` ou `frentes.sh`, e as mensagens usam essa variável no lugar do nome escrito à mão.

## Grafo de execução

```plano
limite: 3
devs: 1
depois: 311226-nenhuma-frente-solta
justificativa: o atalho, a ajuda do pacote e a trava começam juntos; o instalador e os textos esperam o atalho pronto
parada: etapa vermelha para a fila; mudança num contrato (C1 a C5) volta à sessão

### T-3800 — O atalho [pendente]
- refs: AC-3800, AC-3805
- depende: -
- escreve: pecas/scripts/prumo, pecas/scripts/prumo.test.sh, pecas/scripts/frentes/comum.sh, pecas/scripts/frentes/comum.test.sh
- possui: ContratoAtalho
- le: -
- contexto: leia antes "Para quem executa", D5 e C1. O script e a função saem do `ensaio.patch`. A leitura da versão mora no `amb`, no fim do `comum.sh`: sai para a `versao_do_pacote`, e o `amb` a chama sem mudar o que faz. O teste usa um `npx` de mentira no PATH, que imprime a pasta, os argumentos um por linha e se o teclado é um terminal, e sai com um código escolhido
- prova: com o `kit.json` em `v1.12.0-3-gabc`, roda a 1.12.0; com o PATH sem `npx` nem `node`, o `frentes` funciona e o `painel` diz o que falta; sem o `comum.sh`, o `painel` sai 2 com a linha de C1 e o `atualizar` roda
- verifica: sh testar.sh pecas/scripts/prumo.test.sh pecas/scripts/frentes/comum.test.sh
- executor: mecanico

### T-3801 — A ajuda por seção, no pacote [pendente]
- refs: AC-3804
- depende: -
- escreve: bin/prumo.mjs, bin/prumo.test.mjs, tests/doc-comandos.test.py
- possui: -
- le: -
- contexto: leia antes "Para quem executa", D6 e C3. A tela mora em `uso()`, e quem decide o que é ajuda é o começo do `principal()`. A pasta e o atalho se olham só com leitura de arquivo, sem chamar programa. A linha com o nome e a versão, as cores e o rodapé ficam como estão. O comando desconhecido segue com a saída 2 e a tela no stderr; `frentes` digitado pelo `npx` responde `As frentes rodam do projeto: ./prumo frentes`, com a saída 2. Os casos de hoje do teste que olham a lista corrida passam a olhar as seções, e o `tests/doc-comandos.test.py` deixa de pedir o exemplo `problemas editada` ao `bin/prumo.mjs`
- prova: as duas telas saem letra por letra como em C3, com a versão do `package.json`, e nenhuma linha passa de 80 colunas
- verifica: sh testar.sh bin/prumo.test.mjs tests/doc-comandos.test.py
- executor: mecanico

### T-3802 — A trava vê o atalho [pendente]
- refs: AC-3807
- depende: -
- escreve: pecas/claude/hooks/prumo_frente/regra.py, pecas/claude/hooks/prumo_frente/trava-frente.test.py
- possui: -
- le: -
- contexto: leia antes "Para quem executa" e D8. O trecho que compara o nome do programa com `SCRIPTS_DA_FRENTE` ganha o atalho: programa de nome `prumo` com o primeiro argumento `frentes` vale como `frentes.sh` com o resto, também dentro de `sh ./prumo ...` e com caminho antes do nome. O `prumo` com outro primeiro argumento passa
- prova: num subagente, `./prumo frentes assumir x.1`, `sh ./prumo frentes frente x 1` e `cd sub && ../prumo frentes assumir x.1` barram; `./prumo frentes comunicados` e `./prumo painel` passam; os três primeiros passavam no `regra.py` de antes
- verifica: sh testar.sh pecas/claude/hooks/prumo_frente/trava-frente.test.py
- executor: mecanico

### T-3803 — A ajuda e as mensagens das frentes [pendente]
- refs: AC-3805, AC-3806
- depende: T-3800
- escreve: pecas/scripts/frentes.sh, pecas/scripts/frentes/uso.sh, pecas/scripts/frentes/frentes.test.sh, pecas/scripts/frentes/assumir.sh, pecas/scripts/frentes/ci.sh, pecas/scripts/frentes/comunicados.sh, pecas/scripts/frentes/dono.sh, pecas/scripts/frentes/faixa.sh, pecas/scripts/frentes/indice.sh, pecas/scripts/frentes/planos.sh, pecas/scripts/frentes/pode-sair.sh, pecas/scripts/frentes/registro.sh, pecas/scripts/frentes/trailer.sh
- possui: -
- le: ContratoAtalho
- contexto: leia antes "Para quem executa", D7, C4 e C5. As mensagens se acham com `git grep -n 'frentes\.sh' -- pecas/scripts/frentes`, sem os comentários e sem os testes. O `prompts.sh` e o `readme.sh` escrevem o texto do assistente e não mudam. O valor padrão da variável é o texto de hoje, e nenhum teste que existe muda por causa dela
- prova: a mesma recusa do `assumir`, chamada pelos dois caminhos, muda só o começo do comando; nenhuma linha da ajuda passa de 80 colunas
- verifica: sh testar.sh pecas/scripts/frentes/frentes.test.sh pecas/scripts/frentes/assumir.test.sh pecas/scripts/frentes/registro.test.sh pecas/scripts/frentes/indice.test.sh pecas/scripts/frentes/trailer.test.sh
- executor: mecanico

### T-3804 — O instalador põe, atualiza e tira [pendente]
- refs: AC-3801, AC-3802, AC-3803
- depende: T-3800
- escreve: maquina.json, instalador/atalho.py, instalador/borda/projeto.py, instalador/copias.py, instalador/remocao.py, instalador/git.py, instalador/ambiente/clonar.py, instalador/ambiente/troca.py, atualizar.py, tests/atalho.test.py, tests/instalar-fim.test.py, tests/instalar-auditoria.test.py, tests/gerar-demonstracoes.test.py, docs/site/index.html, docs/DOCUMENTACAO.md
- possui: -
- le: ContratoAtalho
- contexto: leia antes "Para quem executa", D1 a D4 e C2. O ensaio mostra os pontos do instalador que pedem mudança, e as duas diferenças estão em "Para quem executa". As duas linhas do exclude vão pela função que o `git.py` já usa para escrever nele. A conta de arquivos instalados sobe em um nos testes que a trazem, na tela do fim da instalação em `docs/DOCUMENTACAO.md` e na do site, que se regrava pelo script que a gera
- prova: os casos do ensaio passam com os nomes dos AC, mais o da instalação antiga sem o destino gravado e o de quem só recebe; tirada a segunda linha do exclude, o caso da pasta da pessoa falha
- verifica: sh testar.sh tests/atalho.test.py tests/atualizar.test.py tests/atualizar-ambiente.test.py tests/remover.test.py tests/ambiente-clonar.test.py tests/ambiente-dois-devs.test.py tests/atualizacao-pacote.test.sh tests/arquitetura.test.py tests/manifesto.test.py tests/instalar-fim.test.py tests/instalar-auditoria.test.py tests/gerar-demonstracoes.test.py tests/doc-telas.test.py
- executor: pleno
- decidir: código não lido: em que ponto do `ambiente receber` o atalho se confere sem somar escrita quando nada mudou, e como a conta do exclude se faz sem repetir o que o `git.py` já faz
- justificativa_pleno: a peça passa pelos cinco comandos do instalador, e a regra do nome ocupado tem de ser uma só para todos

### T-3805 — As telas do pacote dizem o atalho [pendente]
- refs: AC-3806, AC-3808
- depende: T-3804
- escreve: instalador/atalho.py, instalador/problemas.py, instalador/ajuda.py, instalador/pendencias.py, instalador/painel/comando.py, instalador/tela/fim.py, painel.py, ambiente.py, atualizar.py, remover.py, problemas.py, tests/atalho-telas.test.py, tests/instalar-fim.test.py, docs/site/index.html, docs/DOCUMENTACAO.md
- possui: -
- le: -
- contexto: leia antes "Para quem executa", D7 e C5. O reconhecedor de comandos que o `problemas.py` já tem muda para o `instalador/atalho.py`, e os dois o usam. No painel, o que se escreve na tela e cita o comando é a tela pedida, o aviso ao lado, a ajuda e o erro de uso. A tela do fim da instalação ganha uma linha antes da chamada ao assistente: `Os comandos do prumo aqui: ./prumo --help`, ou com o `npx` quando o nome está ocupado. A tela da documentação e a do site acompanham
- prova: num projeto instalado, `PRUMO_ATALHO` ligada muda só o começo do comando em cada tela de C5; o README do painel gravado pelos dois caminhos é o mesmo, byte a byte; a mensagem para a equipe traz o `npx` nos dois
- verifica: sh testar.sh tests/atalho-telas.test.py tests/instalar-fim.test.py tests/instalar-ajuda.test.py tests/problemas.test.py tests/painel-comando.test.py tests/remover.test.py tests/arquitetura.test.py tests/gerar-demonstracoes.test.py tests/instalar-auditoria.test.py tests/doc-telas.test.py
- executor: mecanico

### T-3806 — O que a pessoa lê [pendente]
- refs: AC-3808
- depende: T-3801, T-3803, T-3805
- escreve: README.md, docs/DOCUMENTACAO.md, CHANGELOG.md, docs/plans/README.md
- possui: -
- le: -
- contexto: leia antes "Para quem executa", as Decisões, os Limites aceitos e C1 a C4. No README, a seção "Comandos" passa a ter as seções da ajuda, com o `./prumo`; o que se roda antes de instalar segue com o `npx`. O trecho que lista o que usa a internet diz que o `./prumo` busca o pacote no npm, como o `npx`, e que as frentes não. Na documentação: "O comando", "O contrato da linha de comando", as seções das frentes e "Problemas comuns", com o caso do nome ocupado
- prova: cada comando citado no README roda num projeto recém-instalado, e nenhuma linha diz que o prumo só se chama pelo `npx`
- verifica: sh testar.sh tests/doc-ambiente.test.py tests/doc-comandos.test.py tests/doc-rede.test.py tests/doc-telas.test.py tests/indice-planos.test.py
- executor: pleno
- decidir: pergunta: a tabela de comandos do README repete as seções inteiras da ajuda | traz só os comandos do dia a dia e manda para `./prumo --help`
- motivo_depende: o texto mostra as telas prontas

### T-3807 — O fecho [pendente]
- refs: AC-3802, AC-3808
- depende: T-3802, T-3806
- escreve: docs/plans/311226-2-o-comando-no-projeto.md, docs/plans/311226-2-o-comando-no-projeto/ensaio.patch
- possui: -
- le: -
- contexto: leia antes "Para quem executa" e D9. À mão, com a tag `v1.12.0` de verdade: três projetos descartáveis (o ambiente no projeto, só na máquina e à parte com dois devs), atualizados com esta árvore. Em cada um, a ajuda, um comando de frente e um do ambiente pelo `./prumo`, no terminal e num subagente do Claude Code e do OpenCode, por meio das travas. O remendo do ensaio já cumpriu o papel dele, e a pasta sai
- prova: a saída dos três vai para a `## Execução`; a suíte inteira passa; o `git diff` da AC-3808 é vazio
- verifica: sh testar.sh
- executor: pleno
- decidir: código não lido: como os testes chamam as travas pelos dois assistentes sem abrir um de verdade
- motivo_depende: é a prova do conjunto, e só vale com o código e os textos prontos
```

## Comunicados

## Execução

## Aprovação

Pedido do dono em 31/12/2026, em duas mensagens: uma ajuda bem estruturada por seção, porque os comandos são muitos e os das frentes importam; e um jeito de chamar o prumo dentro da pasta do projeto sem o endereço do pacote, desde que não seja gambiarra, e nunca instalado na máquina inteira.
Ele viu a tela da ajuda e o `./prumo` na conversa e respondeu "sim" a preparar o plano, começar quando o 311226 fechar e sair na mesma versão.
