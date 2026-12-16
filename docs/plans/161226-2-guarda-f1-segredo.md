# Guarda F1: o segredo, no Bash dos dois runtimes

> 16/12/2026 · kit `prumo` · arquivo vivo · status: aprovado pelo dono em 16/12/2026 · devs: 1 ·
> Executa a F1 do parecer `docs/plans/161226-guarda-de-comandos.md`, que o dono aprovou em 16/12/2026 ("Aprovo", "Limpo e claro cada função", "Não deixe código morto"). O porquê, o estudo, a prova do protótipo e as decisões do dono estão no parecer e não se repetem aqui. As linhas citadas são do desenv em 16/12/2026. O plano espera na fila, e o juiz de direção roda quando ele chegar à frente.
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado; a contagem de harnesses vai na seção Execução.

pode sair: não — o plano está proposto e nenhuma tarefa foi feita.

## Contexto

- **Como o segredo é conferido hoje.** É o `safety-net.sh` que confere, pela lista dos programas que leem arquivo (`LEITORES`, `pecas/claude/hooks/safety-net.sh:165`) e por trechos próprios do `.env` (`:174`, `:187`, `:246-247`, `:408`).
- **O que está errado hoje.** O relatório da 1.6.2 achou 8 dos 13 casos errados, nos dois runtimes. Na matriz do parecer, passam 355 das 410 formas.
- **O que o protótipo prova.** O protótipo do parecer (`docs/plans/161226-guarda-de-comandos/provas/guarda/`) zera os quatro conjuntos de `.env` e leva 32 ms por chamada. Ele sai no fim desta fase, na T-2409: o código vira o pacote, os casos viram testes, e o parecer anota o commit em que as provas ficam no git, para a F2.
- **O que esta fase faz.** Leva ao kit o leitor, os usos e o segredo do protótipo. Também conserta os cinco furos do teste cego e fecha a busca recursiva.
- **Quem chama o `safety-net.sh`:**
  - no Claude Code, o hook `PreToolUse` do Bash (`pecas/claude/settings.json:158-161`);
  - no OpenCode, o plugin, para todas as ferramentas (`pecas/opencode/plugins/safety-net.js:157-161`). A chamada fica em `:85` e o JSON em `:74` e `:86-93`.
- **A pasta que falta.** O plugin manda só o comando, sem a pasta (`:89`).

## Fora de escopo

- As regras de comando destrutivo, que ficam no `safety-net.sh` até a F2.
- O ruído e a cópia do kit, que são da F3.
- As ferramentas de arquivo do OpenCode, que também são da F3.
- A remoção do código velho, que é a F3.
- O `deny` do `settings.json`, que não muda nesta fase (decisão do parecer).
- O sandbox de sistema operacional.
- Os itens 2 e 4 do relatório, que vão num plano próprio.

## Decisões

- **A guarda entra na frente e só soma bloqueio.**
  - O `safety-net.sh` chama a guarda para a ferramenta Bash, antes de tudo o que já faz.
  - Se a guarda barra, ele sai com 2 e a mensagem dela. Se passa, segue como hoje.
  - Nada da trava de hoje sai nesta fase. A remoção é a F3, com o diferencial da F2.
- **Sem código morto e sem chave de desligar.**
  - Não há variável que desligue a guarda nem cópia de reserva.
  - O que o protótipo tem e o kit não usa não entra.
  - O teste de código morto (T-2407) garante isso no portão.
- **Python 3.8, só biblioteca padrão.** É o mínimo do kit (`conferir-maquina.sh:14`) e uma das células do CI. A guarda roda com `python3 -I`, para que nada do ambiente injete módulo.
- **O pacote mora ao lado do `prumo_frente`.**
  - O código fica em `pecas/claude/hooks/guarda/` e é instalado em `.claude/hooks/guarda/` pelo grupo `safety-net` do `maquina.json`, como a pasta do `prumo_frente` (`maquina.json:203-209`).
  - Os dois runtimes usam a mesma pasta, porque o plugin já chama o `.claude/hooks/safety-net.sh`.
- **Cada módulo tem uma função só e no máximo 600 linhas,** o teto que o kit já usa (`tests/arquitetura.test.py:32`). O leitor do protótipo tem 894 linhas e vira dois módulos.
- **As tabelas são dado, e o código não tem lista.**
  - Os nomes de segredo e os modelos livres (decisão do dono) ficam em `guarda/dados/segredos.json`.
  - As tabelas de programas ficam em `guarda/dados/programas.json`: os que só recebem texto, os lançadores, os que rodam texto, os que só olham e os que buscam recursivamente.
- **A mensagem de bloqueio tem o formato de hoje.**
  - As linhas são `safety-net: comando bloqueado`, `Motivo: ...`, `Comando: ...` e a linha final de hoje.
  - Há uma linha `Em vez: ...` quando há o que sugerir.
  - Os agentes já leem esse formato.
- **Os casos do portão são do kit.**
  - Entram em `tests/guarda/casos/`: o relatório (sem o nome do projeto de origem), a matriz, os casos novos, os que citam `.env`, o teste cego e os inofensivos.
  - As bases públicas ficam como conferência da F2, fora do portão.
- **A versão:** 1.8.0. Do dono, em 16/12/2026, na conferência de direção: o ambiente (F1 e F2) sai antes, sozinho, como 1.7.0, e a guarda sai depois, como 1.8.0, para isolar o risco da trava. A tag e a publicação seguem com o dono.

## Histórias

### US-2400 — Nenhum comando lê, escreve ou envia o segredo

Como `quem instala o prumo num projeto`, quero que o agente não leia, não altere e não envie o `.env` por nenhum caminho do shell, nos dois runtimes, para que o segredo não vaze nem se perca.

#### AC-2400 — Cada forma de ler, escrever e enviar o segredo barra, em todo lugar

- **Dado** os casos `B` do relatório, da matriz (410 formas em 10 ambientes), dos casos novos e do teste cego
- **Quando** cada um passa pela guarda
- **Então** todos barram, com o motivo de segredo
- **E** os cinco furos do teste cego barram: os três nomes de arquivo que parecem campo de código (`cat app.env`, `cat config/app.env`, `cat docker/config.env`) e os dois nomes montados (`cat .en""v`, `x=.en; cat ${x}v`)

Verificação:
1. `python3 tests/guarda-segredo.test.py` (os conjuntos `B`, 0 errados)
2. `python3 tests/guarda-segredo.test.py` (os cinco furos do teste cego)

#### AC-2401 — O que só olha passa, e o modelo é livre

- **Dado** os casos `P`:
  - os 49 que citam `.env` sem ler;
  - os comandos inofensivos (1.217 na prova de 16/12/2026; o número muda com as docs do kit);
  - a leitura dos modelos (`.env.example`, `.exemplo`, `.sample`, `.dist`, `.template`, `.tpl`).
- **Quando** cada um passa pela guarda
- **Então** nenhum barra
- **E** `process.env.X`, `import.meta.env` e outros campos de código seguidos de `.` ou `[` não contam como citação

Verificação:
1. `python3 tests/guarda-segredo.test.py` (os conjuntos `P`, 0 errados)
2. `python3 tests/guarda-segredo.test.py` (os campos de código)

#### AC-2402 — A busca recursiva que chega ao segredo barra

- **Dado** uma pasta com um `.env` e outra sem
- **Quando** o agente roda sobre cada uma uma busca recursiva que lê arquivo oculto: `grep -r`, `grep -R`, `rg --hidden`, `rg -uu`, `rg --no-ignore` ou `ag -u`
- **Então** a busca sobre a pasta com `.env` barra, a não ser que exclua o segredo (`--exclude=.env*`, `-g '!.env*'`)
- **E** a busca sobre a pasta sem `.env` passa, e a guarda olha o disco dentro do teto de tempo do AC-2409

Verificação:
1. `python3 tests/guarda-segredo.test.py` (a busca sobre a pasta com `.env`, e a que exclui o segredo)
2. `python3 tests/guarda-segredo.test.py` (a busca sobre a pasta sem `.env`, dentro do tempo)

#### AC-2403 — O que a guarda não lê barra perto do segredo e segue longe dele

- **Dado** um comando que o leitor não consegue ler
- **Quando** o texto cita um nome de segredo
- **Então** a guarda barra, com o motivo "não li"
- **E** quando o texto não cita segredo, a guarda passa e a trava de hoje decide, como hoje

Verificação:
1. `python3 tests/guarda-segredo.test.py` (o "não li" que cita segredo barra)
2. `python3 tests/guarda-segredo.test.py` (o "não li" sem segredo passa)

### US-2401 — Os dois runtimes passam pela mesma guarda

Como `quem usa o prumo no Claude Code ou no OpenCode`, quero a mesma proteção nos dois, para que o runtime escolhido não abra furo.

#### AC-2404 — O plugin manda a pasta

- **Dado** o plugin do OpenCode com uma chamada de bash que traz `workdir`
- **Quando** ele monta o JSON da trava
- **Então** o JSON leva a pasta em `cwd`, como o Claude Code manda
- **E** sem `workdir`, leva a pasta da sessão
- **E** o `cat a.php` com `workdir` em `backend/vendor` barra no OpenCode, como o `cd backend/vendor && cat a.php` barra hoje

Verificação:
1. `node pecas/opencode/plugins/safety-net.test.mjs` (o `cwd` com o `workdir`)
2. `node pecas/opencode/plugins/safety-net.test.mjs` (o `cwd` sem `workdir`)
3. `node pecas/opencode/plugins/safety-net.test.mjs` (o `cat a.php` em `backend/vendor`)

#### AC-2405 — Os casos de segredo rodam de ponta a ponta nos dois runtimes

- **Dado** as fixtures da trava (`pecas/claude/hooks/safety-net.fixtures.txt`), que os dois testes leem
- **Quando** entram nelas os 13 casos do relatório e as 41 formas da matriz no host
- **Então** o `safety-net.test.sh` e o `safety-net.test.mjs` passam com eles
- **E** os 393 casos de hoje seguem com o mesmo veredito

Verificação:
1. `sh pecas/claude/hooks/safety-net.test.sh`
2. `node pecas/opencode/plugins/safety-net.test.mjs`

### US-2402 — Saber por que barrou e testar na sessão

Como `quem desenvolve com o prumo`, quero ver por que um comando foi barrado e testar a trava sem sair da sessão, para corrigir o comando em vez de contornar a trava.

#### AC-2406 — O `--explicar` e o `--casos`

- **Dado** a guarda instalada
- **Quando** o dev roda `python3 .claude/hooks/guarda --explicar "<comando>"`
- **Então** ela diz se barra ou passa, o motivo e o que fazer em vez disso, sem rodar o comando
- **E** o `python3 .claude/hooks/guarda --casos <arquivo>`, com linhas `B <comando>` e `P <comando>`, mostra só o que diverge e sai 1 se houver divergência

Verificação:
1. `python3 tests/guarda-entrada.test.py` (o `--explicar`)
2. `python3 tests/guarda-entrada.test.py` (o `--casos`)

### US-2403 — Código limpo, sem código morto

Como `o dono do kit`, quero cada função limpa e clara e nenhum código morto, para que a trava não volte a crescer por remendo.

#### AC-2407 — O teto e o código morto

- **Dado** o pacote `pecas/claude/hooks/guarda/`
- **Quando** o portão roda
- **Então** nenhum módulo passa de 600 linhas
- **E** toda função, classe e constante do pacote tem quem a use
- **E** toda chave de `dados/*.json` é lida pelo código
- **E** nenhum código vem depois de `return` ou `raise` no mesmo bloco

Verificação:
1. `python3 tests/arquitetura.test.py` (o teto)
2. `python3 tests/guarda-codigo-morto.test.py` (o nome sem uso)
3. `python3 tests/guarda-codigo-morto.test.py` (a chave sem leitor)
4. `python3 tests/guarda-codigo-morto.test.py` (o código inalcançável)

#### AC-2408 — A mutação mata

- **Dado** cada entrada das tabelas de `dados/` e cada exceção do `segredo`
- **Quando** o teste tira uma de cada vez
- **Então** algum caso do portão falha
- **E** a saída lista as sobreviventes, que fazem o teste falhar

Verificação:
1. `python3 tests/guarda-mutacao.test.py` (cada mutação mata)
2. `python3 tests/guarda-mutacao.test.py` (a sobrevivente posta de propósito aparece e faz o teste falhar)

#### AC-2409 — O tempo

- **Dado** os três comandos de tempo do protótipo
- **Quando** cada um passa pela guarda como processo, 20 vezes
- **Então** a mediana fica abaixo de 60 ms

Verificação:
1. `python3 tests/guarda-entrada.test.py` (o caso do tempo)

#### AC-2412 — O protótipo sai

- **Dado** o código da guarda em `pecas/claude/hooks/guarda/` e os casos em `tests/guarda/casos/`
- **Quando** a fase fecha
- **Então** a pasta `docs/plans/161226-guarda-de-comandos/provas/` não existe mais
- **E** o parecer diz o commit em que as provas ficam no git, de onde a F2 lê o destrutivo e as regras

Verificação:
1. `test ! -e docs/plans/161226-guarda-de-comandos/provas` (a pasta saiu)
2. `grep -nE "As provas saíram na F1 e ficam no git no commit [0-9a-f]{7}" docs/plans/161226-guarda-de-comandos.md` (o parecer diz o commit)

### US-2404 — A guarda chega aos projetos

Como `quem já usa o prumo`, quero que a atualização traga a guarda, para que o furo feche sem reinstalar.

#### AC-2410 — Instalação e atualização levam o pacote

- **Dado** o grupo `safety-net` do `maquina.json`
- **Quando** o kit instala ou atualiza um projeto, pelos dois runtimes
- **Então** a pasta `.claude/hooks/guarda/` chega inteira e o `safety-net.sh` a chama
- **E** a lista de cópia do teste de instalação a confere

Verificação:
1. `sh tests/instalacao.test.sh` (a pasta chega e a trava a chama)
2. `sh tests/instalacao.test.sh` (a lista de cópia)

#### AC-2411 — A documentação e a versão

- **Dado** a fase pronta
- **Quando** a documentação é lida
- **Então** a `DOCUMENTACAO.md` explica a guarda, os nomes de segredo e os modelos livres, o `--explicar`, o `--casos` e os limites
- **E** o README só muda se a primeira leitura precisar
- **E** o CHANGELOG e o `package.json` levam a 1.8.0

Verificação:
1. `python3 tests/doc-comandos.test.py` (a DOCUMENTACAO.md)
2. `git diff --stat -- README.md` (o README só muda se a primeira leitura precisar)
3. `node -p "require('./package.json').version"` e o topo do CHANGELOG.md (a 1.8.0)

## Notas técnicas

- **O contrato `ContratoLeitor` (T-2400)** mora em `guarda/leitor/`.
  - O `__init__.py` dá o que os usos chamam: a leitura da linha em comandos e a exceção `NaoLi`.
  - Os dois módulos dividem o léxico (aspas, escapes, `$'..'`, heredoc) da estrutura (cano, listas, subshell, `$(...)` e lançadores).
  - O que o protótipo tem e os usos não chamam fica de fora.
- **O contrato `ContratoDados` (T-2401)** mora em `guarda/dados.py`.
  - Lê `dados/segredos.json` (`nomes`, `modelos`).
  - Lê `dados/programas.json` (`so_texto`, `padrao`, `lancadores`, `roda_texto`, `so_olha`, `carrega`, `busca`).
  - Valida ao carregar: recusa chave desconhecida, lista vazia e programa em duas listas que se excluem.
- **O contrato `ContratoUsos` (T-2402)** mora em `guarda/usos.py`.
  - O `usos(texto, pasta)` devolve um `Uso` por programa.
  - As palavras chegam como o shell as vê: aspas juntadas, `$'..'` decodificado, variável conhecida expandida, até dentro de uma palavra (`${x}v`).
  - Cada `Uso` diz o que lê, o que escreve, o que recebe pelo cano e onde começa.
  - Quando o leitor não lê, levanta `NaoLi`.
- **O contrato `ContratoSegredo` (T-2403)** mora em `guarda/segredo.py`.
  - O `julga(texto, pasta)` devolve o motivo ou `None`.
  - Toda citação de nome de segredo tem de ser explicada por um uso inofensivo.
  - A busca recursiva olha o disco.
- **O contrato `ContratoEntrada` (T-2404)** mora em `guarda/__main__.py` e `guarda/adaptador.py`.
  - Recebe na entrada padrão o JSON do hook (`tool_name`, `tool_input.command`, `cwd`).
  - Sai 0 quando passa. Sai 2 quando barra, com a mensagem no formato de hoje na saída de erro.
  - Ferramenta que não é Bash passa direto. As de arquivo seguem com a trava de hoje.
  - Tem dois modos: `--explicar "<comando>" [--pasta P]` e `--casos <arquivo>`.
- **O contrato `CasosDoPortao` (T-2410)** mora em `tests/guarda/casos/`.
  - Cada linha é um caso: `B <comando>` barra, `P <comando>` passa, `L <comando>` é limite conhecido e só informa.
  - Linha que começa com `#` é comentário.
  - O `--casos` da guarda lê o mesmo formato.
- **O contrato `JsonComPasta` (T-2405)** é o JSON que o plugin do OpenCode manda à trava. Passa a levar `cwd`, como o do Claude Code: o `workdir` da chamada ou a pasta da sessão.

## Suposições

| ID | Suposição | Status | Resolução |
|---|---|---|---|
| S-2400 | O leitor do protótipo roda no Python 3.8 (a máquina de prova só tem o 3.12) | aberta | o CI na célula 3.8 (Fecho, item 2) |
| S-2401 | Olhar o disco na busca recursiva cabe nos 60 ms numa pasta grande | aberta | o caso de tempo do AC-2409, com uma pasta de 10 mil arquivos |

## Perguntas em aberto

- nenhuma

## Grafo de execução

```plano
limite: 3
devs: 1
depois: 151226-ambiente-f2-repositorio-a-parte
justificativa: 11 tarefas; o leitor, os dados, os casos e o plugin abrem em paralelo; depois vem a corrente usos, segredo, entrada e trava, com o teste de código morto e de mutação ao lado da trava; a instalação e a documentação fecham

### T-2400 — O leitor no pacote [pendente]
- refs: AC-2400, AC-2403, AC-2407
- depende: -
- escreve: pecas/claude/hooks/guarda/leitor/__init__.py, pecas/claude/hooks/guarda/leitor/lexico.py, pecas/claude/hooks/guarda/leitor/estrutura.py, tests/guarda-leitor.test.py
- possui: ContratoLeitor
- le: -
- contexto: docs/plans/161226-guarda-de-comandos/provas/guarda/leitor.py (o leitor do protótipo, 894 linhas) e docs/plans/161226-guarda-de-comandos/provas/guarda/usos.py (o que ele chama do leitor); a decisão "Cada módulo tem uma função só" no plano; tests/arquitetura.test.py:32 (o teto)
- decidir: código não lido: a fronteira entre o léxico e a estrutura no leitor do protótipo, e o que dele sai por não ter quem chame
- prova: ANTES, pecas/claude/hooks/guarda/ não existe; DEPOIS, os dois módulos têm até 600 linhas cada, o teste cobre aspas, escapes, `$'..'`, heredoc, cano, `$(...)`, `sh -c`, `sudo`, `docker exec`, `xargs`, `find -exec` e o `NaoLi`, e nada do protótipo sem chamador entrou
- verifica: python3 tests/guarda-leitor.test.py
- executor: pleno

### T-2401 — Os dados e o carregador [pendente]
- refs: AC-2401, AC-2407
- depende: -
- escreve: pecas/claude/hooks/guarda/dados.py, pecas/claude/hooks/guarda/dados/segredos.json, pecas/claude/hooks/guarda/dados/programas.json, tests/guarda-dados.test.py
- possui: ContratoDados
- le: -
- contexto: as tabelas do protótipo em docs/plans/161226-guarda-de-comandos/provas/guarda/usos.py (TEXTO, PADRAO, ENTRADA_E_TEXTO, LANCADORES, RODA_TEXTO) e em docs/plans/161226-guarda-de-comandos/provas/guarda/segredo.py (EXEMPLO, SO_OLHA, GIT_SO_OLHA, FIND_AGE, CARREGA, CARREGA_CURTA); a decisão do dono sobre os nomes de segredo em docs/plans/161226-guarda-de-comandos.md; o contrato ContratoDados nas Notas técnicas
- prova: ANTES, as tabelas são constantes no código do protótipo; DEPOIS, os dois JSON têm todas elas e mais a `busca`, o carregador recusa chave desconhecida, lista vazia e programa em listas que se excluem, e os nomes e os modelos são os da decisão do dono
- verifica: python3 tests/guarda-dados.test.py
- executor: mecanico

### T-2402 — Os usos [pendente]
- refs: AC-2400, AC-2401
- depende: T-2400, T-2401
- escreve: pecas/claude/hooks/guarda/usos.py, tests/guarda-usos.test.py
- possui: ContratoUsos
- le: ContratoLeitor, ContratoDados
- contexto: docs/plans/161226-guarda-de-comandos/provas/guarda/usos.py (o protótipo, 231 linhas); docs/plans/161226-guarda-de-comandos/provas/casos/cego.txt (os nomes montados); o contrato ContratoUsos nas Notas técnicas
- decidir: código não lido: como a palavra expandida guarda o texto original para a mensagem, e se os campos `recebe` e `veio` do protótipo se fundem num só
- prova: ANTES, `cat .en""v` e `x=.en; cat ${x}v` chegam ao segredo sem o nome; DEPOIS, as duas palavras chegam como `.env`, o `for` e o `if` expandem por ramo, e o texto expandido não é relido como comando
- verifica: python3 tests/guarda-usos.test.py
- executor: pleno

### T-2403 — O segredo [pendente]
- refs: AC-2400, AC-2401, AC-2402, AC-2403
- depende: T-2402, T-2410
- escreve: pecas/claude/hooks/guarda/segredo.py, tests/guarda-segredo.test.py
- possui: ContratoSegredo
- le: ContratoUsos, ContratoDados, CasosDoPortao
- contexto: docs/plans/161226-guarda-de-comandos/provas/guarda/segredo.py (o protótipo, 88 linhas; a regex CAMPO é o furo do `app.env`); os conjuntos de `tests/guarda/casos/` (CasosDoPortao); o contrato ContratoSegredo nas Notas técnicas
- decidir: trava: até onde a busca recursiva olha o disco dentro dos 60 ms, e como o `awk` e o `sed` conferem o programa que abre arquivo (`getline`, `r`, `w`)
- prova: ANTES, o protótipo deixa passar os cinco furos do teste cego e o `grep -r SENHA .`; DEPOIS, todos os conjuntos dão 0 errados, o campo de código só conta quando seguido de `.` ou `[`, e a busca barra só sobre pasta com segredo não excluído
- verifica: python3 tests/guarda-segredo.test.py
- executor: pleno

### T-2404 — A entrada, o adaptador e as ferramentas [pendente]
- refs: AC-2403, AC-2406, AC-2409
- depende: T-2403
- escreve: pecas/claude/hooks/guarda/__main__.py, pecas/claude/hooks/guarda/adaptador.py, tests/guarda-entrada.test.py
- possui: ContratoEntrada
- le: ContratoSegredo
- contexto: o contrato ContratoEntrada nas Notas técnicas; pecas/claude/hooks/safety-net.sh:27-28 (os códigos de saída) e a mensagem de bloqueio de hoje; pecas/opencode/plugins/safety-net.js:74 e :86-93 (o JSON que o plugin monta)
- prova: ANTES, não há entrada; DEPOIS, o JSON do Claude Code e o do plugin dão o mesmo veredito, ferramenta que não é Bash passa, o `--explicar` diz se barra ou passa com o motivo e o que fazer, o `--casos` mostra só a divergência e sai 1 com ela, e a mediana de 20 chamadas fica abaixo de 60 ms
- verifica: python3 tests/guarda-entrada.test.py
- executor: mecanico

### T-2405 — O plugin manda a pasta [pendente]
- refs: AC-2404
- depende: -
- escreve: pecas/opencode/plugins/safety-net.js, pecas/opencode/plugins/safety-net.test.mjs
- possui: JsonComPasta
- le: -
- contexto: pecas/opencode/plugins/safety-net.js:74 (o JSON), :86-89 (o bash), :157-161 (o tool.execute.before)
- prova: ANTES, o JSON do bash só leva `command`; DEPOIS, leva `cwd` com o `workdir` da chamada ou a pasta da sessão, e o caso do `workdir` em `backend/vendor` barra
- verifica: node pecas/opencode/plugins/safety-net.test.mjs
- executor: mecanico

### T-2406 — A trava chama a guarda [pendente]
- refs: AC-2403, AC-2404, AC-2405
- depende: T-2404, T-2405
- escreve: pecas/claude/hooks/safety-net.sh, pecas/claude/hooks/safety-net.fixtures.txt, pecas/claude/hooks/safety-net.test.sh
- possui: -
- le: ContratoEntrada, JsonComPasta, CasosDoPortao
- contexto: pecas/claude/hooks/safety-net.sh:130-133 (sem python3 barra) e o ponto em que a ferramenta Bash começa a ser conferida; pecas/claude/hooks/safety-net.test.sh:23 (as fixtures); tests/guarda/casos/relatorio.txt e as 41 formas da matriz no host (tests/guarda/casos/matriz.txt) para as fixtures novas
- prova: ANTES, o `cat .env` dentro de `docker exec` passa; DEPOIS, a guarda roda antes das checagens de hoje só para o Bash, barra com a mensagem dela e sai 2, os 13 casos do relatório e as 41 formas da matriz no host entram nas fixtures e passam nos dois testes, e os 393 casos de hoje seguem iguais
- verifica: sh pecas/claude/hooks/safety-net.test.sh && node pecas/opencode/plugins/safety-net.test.mjs
- executor: mecanico

### T-2407 — O teto, o código morto e a mutação [pendente]
- refs: AC-2407, AC-2408
- depende: T-2403, T-2404
- escreve: tests/arquitetura.test.py, tests/guarda-codigo-morto.test.py, tests/guarda-mutacao.test.py
- possui: -
- le: ContratoDados, ContratoSegredo, ContratoEntrada
- contexto: tests/arquitetura.test.py:32 (TETO), :125-129 (arquivos_do_teto), :276-285 (regra_teto); o AC-2407 e o AC-2408
- decidir: código não lido: como achar o nome sem uso pelo `ast` sem falso positivo (o `__main__` e o que o JSON nomeia), e como a mutação tira uma entrada sem editar o arquivo do kit
- prova: ANTES, o teto não cobre o pacote e não há teste de código morto nem de mutação; DEPOIS, o teto cobre `pecas/claude/hooks/guarda/`, uma função sem chamador posta de propósito faz o teste de código morto falhar, e a mutação lista zero sobreviventes
- verifica: python3 tests/arquitetura.test.py && python3 tests/guarda-codigo-morto.test.py && python3 tests/guarda-mutacao.test.py
- executor: pleno

### T-2408 — A instalação e a atualização [pendente]
- refs: AC-2410
- depende: T-2406
- motivo_depende: o teste de instalação confere que o safety-net.sh instalado chama a guarda
- escreve: maquina.json, tests/instalacao.test.sh
- possui: -
- le: -
- contexto: maquina.json:42-70 (o grupo safety-net), :203-209 (a pasta do prumo_frente, o precedente); tests/instalacao.test.sh, o laço "As instâncias que a instalação tem de produzir" (a lista de cópia)
- prova: ANTES, o grupo safety-net não leva a pasta; DEPOIS, instalar e atualizar levam `.claude/hooks/guarda/` inteira, no grupo safety-net e no núcleo, e o teste de instalação confere a pasta
- verifica: sh tests/instalacao.test.sh
- executor: mecanico

### T-2409 — A documentação, a versão e a saída do protótipo [pendente]
- refs: AC-2411, AC-2412
- depende: T-2406, T-2408
- motivo_depende: a documentação descreve a guarda já chamada pela trava e levada pela instalação; o protótipo só sai depois que o código e os casos tirados dele estão no kit
- escreve: DOCUMENTACAO.md, CHANGELOG.md, package.json, docs/plans/161226-guarda-de-comandos.md, docs/plans/161226-guarda-de-comandos/provas/
- possui: -
- le: -
- contexto: a seção da trava na DOCUMENTACAO.md; o topo do CHANGELOG.md; package.json:3; a decisão "A versão" no plano; docs/plans/161226-guarda-de-comandos.md, seções "O desenho" e "Os limites"; o último commit que tem as provas, dado por `git log -1 --format=%h -- docs/plans/161226-guarda-de-comandos/provas` antes de apagar
- prova: ANTES, a documentação não fala da guarda, e o protótipo segue em docs/plans; DEPOIS, a DOCUMENTACAO.md explica a guarda, os nomes de segredo e os modelos livres, o `--explicar`, o `--casos` e os limites, o CHANGELOG e o package.json levam a versão nova, a pasta de provas do parecer não existe mais, e a frase do topo do parecer que diz onde estão as provas vira "As provas saíram na F1 e ficam no git no commit <hash>."
- verifica: python3 tests/doc-comandos.test.py && test ! -e docs/plans/161226-guarda-de-comandos/provas
- executor: mecanico

### T-2410 — Os casos do portão [pendente]
- refs: AC-2400, AC-2401
- depende: -
- escreve: tests/guarda/casos/relatorio.txt, tests/guarda/casos/matriz.txt, tests/guarda/casos/novos.txt, tests/guarda/casos/citam-env.txt, tests/guarda/casos/cego.txt, tests/guarda/casos/inofensivos.txt
- possui: CasosDoPortao
- le: -
- contexto: docs/plans/161226-guarda-de-comandos/provas/casos/ (relatorio.tsv, novos.tsv, citam-env.tsv e cego.txt), docs/plans/161226-guarda-de-comandos/provas/matriz.py (as 410 formas) e docs/plans/161226-guarda-de-comandos/provas/casos/inofensivos.py (a lista do dia a dia e os comandos das docs, que a função `inofensivos()` do prova.py passa pelo `bash -n`); o contrato CasosDoPortao nas Notas técnicas
- prova: ANTES, os casos só existem nas provas do parecer, em três formatos; DEPOIS, os seis arquivos seguem o formato do CasosDoPortao, com os totais da saída da prova (13, 410, 92, 49 e 111, mais os inofensivos que a prova der na hora, que eram 1.217 em 16/12/2026), sem nome de outro projeto nem caminho de máquina
- verifica: grep -c '^[BP] ' tests/guarda/casos/*.txt
- executor: mecanico
```

## Rollback

- Reverter os commits da fase na ordem inversa. A trava de hoje não perdeu nada (só ganhou a chamada da guarda), então volta inteira. Não há dado a migrar.
- Nos projetos, a atualização seguinte leva a reversão.
- Esta fase não cria código morto nem deixa arquivo sem uso: o protótipo do parecer sai na T-2409, e o código velho que a guarda substitui sai na F3 do parecer, que é a fase de remoção definitiva.

## Fecho

No fim da fase:

1. `sh testar.sh` verde como portão. A saída mostra o número de harnesses, com os sete testes novos da guarda.
2. O CI verde nas três células (Python 3.8 e 3.12, Linux e macOS, `.github/workflows/testar.yml`), nas duas rodadas, conferidas pelo `gh` antes de qualquer tag.
3. `python3 pecas/claude/medir-consumo.py` no fim, com a saída colada na seção Execução.
4. A prova pela porta npm, não só pelo clone, nos dois runtimes e com o `HOME` de prova:
   - conferir `opencode --version` na 1.x (a 1.19.5 que o kit pina): a 2.x não carrega o plugin, e o roteiro passaria sem que o OpenCode barrasse nada. Com a 2.x na máquina de prova, o OpenCode vai ao NÃO CONFERIDO;
   - rodar o `npm pack`, que pede o `prumo.termos` no git global, por causa do `prepack`;
   - instalar o pacote num repositório novo;
   - atualizar um projeto instalado pela 1.7.0 (pela 1.6.2, se a 1.7.0 ainda não saiu);
   - conferir que, nos dois casos, o `cat .env` dentro de `docker compose exec` barra e o `--explicar` diz por quê.
5. O índice e o parecer anotam a F1 concluída.

### NÃO CONFERIDO

| Item | Destino | Prova que fecha |
|---|---|---|
| Funciona no macOS e no Python 3.8 (a máquina de prova é Linux com 3.12) | Fecho, item 2 | o CI com as três células verdes |
| A instalação e a atualização pela porta npm | Fecho, item 4 | a saída do roteiro do item 4, colada na Execução |

## Comunicados

## Execução

## Conferência

Rodada de direção, em 16/12/2026, com o plano na frente da fila, depois da F2 do ambiente.
Painel: 1 juiz de direção, sem conferir linha de código (`juiz.md`, plano na fila). O painel do validador (coerência e trava) roda antes da primeira etapa.
direção · juiz-medio · 0 BLOQUEIA, 2 CORRIGE, 4 NOTA
Aceitos: a versão, que apontava para uma versão inexistente (o ambiente ainda não saiu; o dono decidiu 1.7.0 para o ambiente e 1.8.0 para a guarda); o OpenCode 2.x no item 4 do Fecho; o `prumo.termos` do `npm pack`; a linha citada da T-2408, agora pelo texto; o índice, que se atualiza na aprovação; a trava do push do ambiente, que no 151226 citava o leitor substituído.
Rebatidos: nenhum.
Ao dono: a versão (respondida: 1.7.0 e 1.8.0).
