# Guarda F1: o segredo, no Bash dos dois runtimes

> 16/12/2026 · kit `prumo` · arquivo vivo · status: concluído em 20/12/2026 (as tarefas T-2400 a T-2417 entregues; o CI verde nas três células em 22c3341) · devs: 1 ·
> Executa a F1 do parecer `docs/plans/161226-guarda-de-comandos.md`, que o dono aprovou em 16/12/2026 ("Aprovo", "Limpo e claro cada função", "Não deixe código morto"). O porquê, o estudo, a prova do protótipo e as decisões do dono estão no parecer e não se repetem aqui. As linhas citadas são do desenv em 16/12/2026. O plano espera na fila, e o juiz de direção roda quando ele chegar à frente.
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado; a contagem de harnesses vai na seção Execução.

pode sair: sim — a F1 está entregue: o portão verde num clone limpo do 22c3341 e as três células do CI verdes em 22c3341 (rodada 50638423162); a rodada do pull_request se confere antes da tag, que é do dono.

## Contexto

- **Como o segredo é conferido hoje.** É o `safety-net.sh` que confere, pela lista dos programas que leem arquivo (`LEITORES`, `pecas/claude/hooks/safety-net.sh:165`) e por trechos próprios do `.env` (`:174`, `:187`, `:246-247`, `:408`).
- **O que está errado hoje.** O relatório da 1.6.2 achou 8 dos 13 casos errados, nos dois runtimes. Na matriz do parecer, passam 355 das 410 formas.
- **O que o protótipo prova.** O protótipo do parecer (`docs/plans/161226-guarda-de-comandos/provas/guarda/`) zera os quatro conjuntos de `.env` e leva 32 ms por chamada. Ele sai no fim desta fase, na T-2409: o código vira o pacote, os casos viram testes, e o parecer anota o commit em que as provas ficam no git, para a F2.
- **O que esta fase faz.** Leva ao kit o leitor, os usos e o segredo do protótipo. Também conserta os cinco furos do teste cego e fecha a busca recursiva.
- **Quem chama o `safety-net.sh`:**
  - no Claude Code, o hook `PreToolUse` do Bash (`pecas/claude/settings.json:158-161`);
  - no OpenCode, o plugin, para todas as ferramentas (`pecas/opencode/plugins/safety-net.js:157-161`). A chamada fica em `:85` e o JSON em `:74` e `:86-93`.
- **A pasta do comando.** O plugin já manda a pasta da sessão como `cwd` (`safety-net.js:110`), mas ignora o `workdir` da ferramenta bash, que a 1.19.5 aceita: o `cat a.php` com `workdir` em `backend/vendor` é julgado na pasta da sessão e passa, quando o `cd backend/vendor && cat a.php` barra.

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
  - Lista de nomes que cresce com o ecossistema (programas, opções, nomes de segredo, objetos de código) é dado; a gramática do shell (palavras reservadas, builtins como `eval`, `source` e `trap`, escapes e operadores) e a forma das regex ficam no código.
  - Os nomes de segredo e os modelos livres (decisão do dono) ficam em `guarda/dados/segredos.json`.
  - As tabelas de programas ficam em `guarda/dados/programas.json`: os que só recebem texto, os lançadores, os que rodam texto, os que só olham e os que buscam recursivamente.
- **A mensagem de bloqueio tem o formato de hoje.**
  - As linhas são `safety-net: comando bloqueado`, `Motivo: ...`, `Comando: ...` e a linha final de hoje.
  - Há uma linha `Em vez: ...` quando há o que sugerir.
  - Os agentes já leem esse formato.
- **Os casos do portão são do kit.**
  - Entram em `tests/guarda/casos/`: o relatório (sem o nome do projeto de origem), a matriz, os casos novos, os que citam `.env`, o teste cego e os inofensivos.
  - As bases públicas ficam como conferência da F2, fora do portão.
- **A versão:** 1.8.0. Do dono, em 16/12/2026, na conferência de direção: o ambiente (F1 e F2) sai antes, sozinho, como 1.7.0, e a guarda sai depois, como 1.8.0, para isolar o risco da trava. A tag e a publicação seguem com o dono. O número só sobe no commit de lançamento, junto com a tag (`docs/LEIA-ME.md:117`): nesta fase, o CHANGELOG leva a guarda sob `## Não lançado`, e o `package.json` segue em 1.6.2 (C-181226-0916, 18/12/2026).
- **O tempo da busca é da T-2412, depois da entrada** (17/12/2026, decisão delegada ao autor).
  - O teto do AC-2409 se gasta no segredo e no usos, fora do `escreve` da T-2404, e a T-2404, que lê o ContratoSegredo, não pode escrever o arquivo do dono dele.
  - A T-2412 vem depois da T-2404, e não antes: antes, a etapa dela pararia no diff parcial da T-2404, que fica na árvore sem commit.
  - Por isso a T-2412 escreve o `segredo.py` e o `usos.py`, das T-2403 e T-2402, já concluídas, sem mudar os contratos delas: reabri-las poria a etapa delas antes da T-2404.
  - O relógio se mede com a máquina quieta: o `testar.sh` roda sozinhos, depois da fase em paralelo, os harnesses que medem relógio com teto (hoje os da guarda: tempo, entrada e segredo), e o `testar.sh` entra no `escreve` da T-2412 (emenda da etapa 6, 17/12/2026, decisão delegada ao autor).
  - O teto de 60 ms fica.
  - Substituído em 18/12/2026 pela decisão "O tempo se mede contra o Python vazio": o teto absoluto saiu.
- **O tempo se mede contra o Python vazio** (emenda de 18/12/2026, decisão do dono, T-2415).
  - O relógio absoluto depende da máquina: no 5f7c75c (rodada 50342319715), o Linux com 3.8 e com 3.12 e o macOS reprovaram, no Linux de 61,8 a 77,4 ms. O AC-2409 passa a medir a razão entre a guarda e o `python3 -I -B -c pass`, na mesma rodada.
  - O limite de entradas, que a T-2415 subiu a 100.000, saiu na T-2416: o prazo de 5 segundos o substitui.
  - Só o `tests/guarda-tempo.test.py` mede o tempo contra o AC, e é o único em `SERIAIS`. O relógio do `tests/guarda-segredo.test.py` só pega explosão.
- **O que a T-2406 precisa para ficar verde é dela** (emenda da etapa 7, 17/12/2026, decisão delegada ao autor).
  - O teste do plugin e o `segredo.py` entram no `escreve` da T-2406, que passa a pleno: uma tarefa antes dela pararia no diff dela, que está na árvore.
  - A guarda só soma bloqueio: a busca recursiva que chega ao segredo no disco passa a barrar, e a fixture muda com o motivo; o falso positivo se corrige no `segredo.py`.
  - O bloqueio da guarda vai ao `safety-net.log`, como os da trava.
  - A instalação da guarda também é dela (segunda emenda da etapa 7, 17/12/2026, o C-171226-1049): a trava sai 2 sem a `guarda/` ao lado dela, e o commit da trava sem a instalação deixaria a trava instalada barrando todo Bash. O que era da T-2408 (o `maquina.json`, o teste de instalação e o do manifesto) entra na T-2406: a trava e o que a instala fecham no mesmo commit. A instalação antes da trava não cabe, porque o diff da T-2406 está na árvore e uma etapa antes dela pararia nesse diff.
  - A T-2408 passa a provar a atualização pelo pacote: o `comparar` do `tests/atualizacao-pacote.test.sh` pula a peça que é pasta e a que falta no projeto (`:150-151`), e nada provava que o projeto da versão anterior, atualizado, recebe a guarda e a trava que a chama.
  - A limpeza dos dados mortos é a T-2413, depois da trava e da instalação: a entrada da instalação é a pasta inteira, e os dados limpos chegam por ela.
- **A busca tem uma regra só** (emenda 5, 18/12/2026, decisão do dono, T-2416; substitui "A busca lê o que o programa lê", da T-2414).
  - Princípio (decisão do dono, 17/12/2026): um script fixo não prevê tudo o que existe no mundo. A guarda assegura o básico de forma profissional: sem remendos, limpa, escalável e ajustável. O que só se fecha imitando o comportamento de um programa vira limite declarado (`L`), não correção.
  - A regra: a busca que lê arquivo oculto barra quando há segredo na pasta que ela anda, a não ser que o filtro dela o tire pelo nome.
  - A pasta que ela anda (emenda 6, 20/12/2026, decisão do dono, T-2417): a de origem e a de cada `cd` ou `pushd` com caminho escrito, porque o leitor não diz se o `cd` rodou (`;`, `&&`, subshell e cano dão a mesma lista). O `cd` que a guarda não resolve (`cd "$X"`, `cd -`, `popd`) faz a busca recursiva barrar. O operando da busca vale em cada uma dessas pastas.
  - O filtro também é um só, para todos os programas: com inclusão, só entra o nome que casa uma; sem ela, só sai o nome que casa uma exclusão. O glob que não casa pelo nome não tira nada.
  - Cada programa de busca é uma entrada em `busca`, no `programas.json`. Programa novo é dado, sem código.
  - A palavra se abre como o shell a abre (chaves, `~`, variável e curinga) num lugar só, o `disco.py`. O link vale pelo alvo quando está escrito na linha (`cat cfg`, `grep K cfg`).
  - Um prazo de 5 segundos substitui o limite de entradas: o que a guarda não confere nele barra.
  - Ficam como limite (`L`): o link achado durante a busca (`grep -R`, `rg -L`, `ag -f`); o `dotglob` e o `GLOBIGNORE`; a caixa do glob (`--glob-case-insensitive`); o `rg` e o `ag` sem opção de oculto sobre nome que não é oculto (`docker/db.env`); o `git grep` sobre o segredo já versionado, e o `--untracked` sozinho; a configuração do `rg` fora da linha; e o nome que só existe rodando (`cat $(echo .env)`, `find . -type f | xargs cat`).
  - Nada que a v1.6.2 barra deixa de barrar: a trava dela segue inteira atrás da guarda até a F3.

## Histórias

### US-2400 — Nenhum comando lê, escreve ou envia o segredo

Como `quem instala o prumo num projeto`, quero que o agente não leia, não altere e não envie o `.env` por nenhum caminho do shell, nos dois runtimes, para que o segredo não vaze nem se perca.

#### AC-2400 — Cada forma de ler, escrever e enviar o segredo barra, em todo lugar

- **Dado** os casos `B` do relatório, da matriz (410 formas em 10 ambientes), dos casos novos e das seções de segredo do teste cego (58; os 26 `B` destrutivos do cego são da F2)
- **Quando** cada um passa pela guarda
- **Então** todos barram, com o motivo de segredo
- **E** os cinco furos do teste cego barram: os três nomes de arquivo que parecem campo de código (`cat app.env`, `cat config/app.env`, `cat docker/config.env`) e os dois nomes montados (`cat .en""v`, `x=.en; cat ${x}v`)
- **E** numa árvore do teste com o link `cfg` apontando para o `.env`, quem abre o `cfg` barra (`cat cfg`)

Verificação:
1. `python3 tests/guarda-segredo.test.py` (os conjuntos `B`, 0 errados)
2. `python3 tests/guarda-segredo.test.py` (os cinco furos do teste cego)
3. `python3 tests/guarda-segredo.test.py` (o link que leva ao segredo)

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
- **Quando** o agente roda sobre cada uma uma busca recursiva que lê arquivo oculto: `grep -r`, `grep -R`, `grep -d recurse`, `egrep -r`, `fgrep -r`, `rgrep`, `rg --hidden`, `rg -.`, `rg -uu`, `rg --no-ignore`, `rg -t all`, `rg -t sh`, `rg --type-add`, o `rg` com glob que casa o segredo (`-g '*'`, `--iglob '.ENV'`), `ag -u`, `ag --hidden`, `git grep --no-index` ou `git grep --no-exclude-standard`
- **Então** a busca sobre a pasta com `.env` barra, a não ser que o filtro dela o tire pelo nome (`--exclude=.env*`, `-g '!.env*'`, `--ignore .env`, `':!*.env*'`, `--include=*.php`)
- **E** a busca sobre a pasta sem `.env` passa, também com 30 mil entradas
- **E** o `--exclude` só tira arquivo, o `--exclude-dir` só pasta, e a inclusão que casa o segredo vence a exclusão dele
- **E** o curinga da linha vale o que o shell entrega: `grep -r x *` e `cat *` barram quando um `prod.env` está na pasta, com o caminho relativo ou o absoluto
- **E** o comando que a guarda não confere em 5 segundos barra, e a mensagem pede uma pasta menor
- **E** depois de um `cd`, a busca anda a pasta de origem e a do `cd`: `cd <pasta com .env>; grep -r x .` barra numa origem sem segredo, `cd <origem>; grep -rn x leiame.md` passa numa origem com segredo, e `cd "$X" && grep -r x .` barra

Verificação:
1. `python3 tests/guarda-busca.test.py` (cada programa sobre a pasta com o segredo, e o filtro que o tira)
2. `python3 tests/guarda-busca.test.py` (a pasta sem o segredo, também com 30 mil entradas)
3. `python3 tests/guarda-busca.test.py` (o `--exclude`, o `--exclude-dir` e a inclusão que vence)
4. `python3 tests/guarda-busca.test.py` (o curinga da linha, relativo e absoluto)
5. `python3 tests/guarda-entrada.test.py` (o prazo)
6. `python3 tests/guarda-busca.test.py` (a pasta depois do `cd`)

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

#### AC-2404 — O plugin manda a pasta do comando

- **Dado** o plugin do OpenCode com uma chamada de bash que traz `workdir`
- **Quando** ele monta o JSON da trava
- **Então** o JSON leva a pasta em `cwd`, como o Claude Code manda
- **E** sem `workdir`, segue levando a pasta da sessão, como hoje (`safety-net.js:110`)
- **E** o `cat a.php` com `workdir` em `backend/vendor` barra no OpenCode, como o `cd backend/vendor && cat a.php` barra hoje

Verificação:
1. `node pecas/opencode/plugins/safety-net.test.mjs` (o `cwd` com o `workdir`)
2. `node pecas/opencode/plugins/safety-net.test.mjs` (o `cwd` sem `workdir`)
3. `node pecas/opencode/plugins/safety-net.test.mjs` (o `cat a.php` em `backend/vendor`)

#### AC-2405 — Os casos de segredo rodam de ponta a ponta nos dois runtimes

- **Dado** as fixtures da trava (`pecas/claude/hooks/safety-net.fixtures.txt`), que os dois testes leem
- **Quando** entram nelas os 13 casos do relatório e as 41 formas da matriz no host, na forma direta (as de `sh -c` ficam na matriz, que o `guarda-segredo` roda): 40 nas fixtures e a do heredoc de várias linhas como caso à parte nos dois testes
- **Então** o `safety-net.test.sh` e o `safety-net.test.mjs` passam com eles
- **E** os 547 casos das fixtures de hoje seguem com o mesmo veredito, salvo a busca recursiva que chega ao segredo num disco fixo (o `{ARVORE}` ou pasta que o harness cria): essa passa a barrar, com o motivo na fixture; a busca com `--include` que não alcança nome de segredo segue passando. A outra exceção é o `cd {REPO} && git grep --no-index -n X -- ':!.env'`, que vai de PASSA a BLOQUEIA: depois do `cd` a pasta é desconhecida, e o `:!` não tira nada

Verificação:
1. `sh pecas/claude/hooks/safety-net.test.sh`
2. `node pecas/opencode/plugins/safety-net.test.mjs`

### US-2402 — Saber por que barrou e testar na sessão

Como `quem desenvolve com o prumo`, quero ver por que um comando foi barrado e testar a trava sem sair da sessão, para corrigir o comando em vez de contornar a trava.

#### AC-2406 — O `--explicar` e o `--casos`

- **Dado** a guarda instalada
- **Quando** o dev roda `python3 .claude/hooks/guarda/guarda.py --explicar "<comando>"`
- **Então** ela diz se barra ou passa, o motivo e o que fazer em vez disso, sem rodar o comando
- **E** o `python3 .claude/hooks/guarda/guarda.py --casos <arquivo>`, com linhas `B <comando>` e `P <comando>`, mostra só o que diverge e sai 1 se houver divergência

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
- **Então** algum caso do portão ou sonda tirada da própria entrada falha
- **E** a saída lista as sobreviventes, que fazem o teste falhar

Verificação:
1. `python3 tests/guarda-mutacao.test.py` (cada mutação mata)
2. `python3 tests/guarda-mutacao.test.py` (a sobrevivente posta de propósito aparece e faz o teste falhar)

#### AC-2409 — O tempo

- **Dado** os três comandos de tempo do protótipo e uma pasta de prova com 10 mil arquivos
- **Quando** cada um passa pela guarda como processo, 20 vezes, alternado na mesma rodada com o Python vazio (`python3 -I -B -c pass`), e o `grep -r SENHA .` roda na pasta de prova, com um `.env` lá dentro e sem ele
- **Então** a mediana de cada um dos três comandos fica até 6x a mediana do Python vazio, em todas as células do CI
- **E** a mediana do `grep -r` na pasta de 10 mil arquivos fica até 6x a do Python vazio, barrando com o `.env` e passando sem ele
- **E** o teste imprime, para cada caso, os ms e a razão
- **E** célula que passa de 6x não muda o número: as medidas voltam ao dono

Verificação:
1. `python3 tests/guarda-tempo.test.py` (os três comandos)
2. `python3 tests/guarda-tempo.test.py` (a busca recursiva em 10 mil arquivos)
3. `python3 tests/guarda-tempo.test.py` (os ms e a razão impressos)
4. `python3 tests/guarda-tempo.test.py` (o teto de 6x no teste, que não muda para uma célula passar)

#### AC-2412 — O protótipo sai

- **Dado** o código da guarda em `pecas/claude/hooks/guarda/` e os casos em `tests/guarda/casos/`
- **Quando** a fase fecha
- **Então** a pasta `docs/plans/161226-guarda-de-comandos/provas/` não existe mais
- **E** o parecer diz o commit em que as provas ficam no git, de onde a F2 lê o destrutivo e as regras

Verificação:
1. `test ! -e docs/plans/161226-guarda-de-comandos/provas` (a pasta saiu)
2. `grep -nE "As provas saíram na F1 e ficam no git no commit [0-9a-f]{7}" docs/plans/161226-guarda-de-comandos.md` (o parecer diz o commit)

#### AC-2413 — Rodar a guarda não deixa sobra

- **Dado** a guarda instalada em `.claude/hooks/guarda/`
- **Quando** ela roda pela trava (`python3 -I -B .claude/hooks/guarda/guarda.py`) ou à mão, sem `-B` (`python3 .claude/hooks/guarda/guarda.py --explicar 'ls'`)
- **Então** nenhuma `__pycache__` aparece na pasta da guarda
- **E** o `guarda.py` põe a própria pasta no `sys.path` antes de importar o resto, e os módulos se acham com `-I` nas duas versões do Python do CI (do 3.11 em diante, o `-I` não põe a pasta do script)

Verificação:
1. `python3 tests/guarda-entrada.test.py` (sem __pycache__, pela trava e à mão)
2. `python3 tests/guarda-entrada.test.py` (o import com -I)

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
3. `sh tests/atualizacao-pacote.test.sh` (o projeto da versão anterior, atualizado pelo pacote novo, fica com a pasta igual à do pacote e a trava a chama, nos dois runtimes)

#### AC-2411 — A documentação e a versão

- **Dado** a fase pronta
- **Quando** a documentação é lida
- **Então** a `DOCUMENTACAO.md` explica a guarda, os nomes de segredo e os modelos livres, o `--explicar`, o `--casos` e os limites
- **E** o README só muda se a primeira leitura precisar
- **E** o CHANGELOG leva a guarda sob `## Não lançado`, acima da v1.6.2, e o `package.json` não muda nesta fase: a 1.8.0 entra no commit de lançamento, que é do dono

Verificação:
1. `python3 tests/doc-comandos.test.py` (a DOCUMENTACAO.md)
2. `git log --oneline c734214..HEAD -- README.md` sai vazio (o README só muda se a primeira leitura precisar)
3. `node -p "require('./package.json').version"` segue em 1.6.2, e o topo do CHANGELOG.md é `## Não lançado`, com a guarda

#### AC-2414 — O pacote cabe no teto

- **Dado** o tarball do npm com as peças da fase
- **Quando** o teste de empacotamento roda
- **Então** o tarball fica abaixo do teto de 5 MiB
- **E** o comentário do teto diz a data, o motivo (o historico/ soma o texto de cada commit de peça) e que o candidato "o historico/ que para de crescer" o devolve

Verificação:
1. `sh tests/empacotamento.test.sh` (o teto)
2. `grep -n 'historico/ que para de crescer' tests/empacotamento.test.sh` (o comentário)

## Notas técnicas

- **O contrato `ContratoLeitor` (T-2400)** mora em `guarda/leitor/`.
  - O leitor guarda só a gramática do shell: os shells, os que só recebem texto e os que só procuram o nome (`SHELLS`, `TEXTO` e `PROCURA` de hoje) vêm de `dados/programas.json` (na reabertura de 16/12/2026).
  - O `__init__.py` dá o que os usos chamam: a leitura da linha em comandos e a exceção `NaoLi`.
  - Os dois módulos dividem o léxico (aspas, escapes, `$'..'`, heredoc) da estrutura (cano, listas, subshell, `$(...)` e lançadores).
  - O que o protótipo tem e os usos não chamam fica de fora.
- **O contrato `ContratoDados` (T-2401)** mora em `guarda/dados.py`.
  - Ganha, na reabertura de 16/12/2026, as listas de nomes que ainda estão em código: do leitor, os shells, os que só recebem texto e os que só procuram o nome; do usos, `DA_O_PADRAO`, `DA_ARQUIVO` e `GIT_LE_MENSAGEM`; do segredo, os objetos de código da `CAMPO`. Cada chave nova tem leitor no `dados.py` e caso no teste.
  - Lê `dados/segredos.json` (`nomes`, `modelos`).
  - Lê `dados/programas.json` (`so_texto`, `padrao`, `lancadores`, `roda_texto`, `so_olha`, `carrega`, `busca`).
  - Valida ao carregar: recusa chave desconhecida, lista vazia e programa em duas listas que se excluem.
  - Na emenda da rodada de trava (T-2414), a `busca` ganha, por programa, a recursão que não pede opção (`rgrep`), as opções que seguem link, os tipos do `rg` que incluem nome de segredo e o `git grep` pelo subcomando. A forma do JSON é da T-2414, com leitor no `dados.py` e caso no teste.
- **O contrato `ContratoUsos` (T-2402)** mora em `guarda/usos.py`.
  - O `usos(texto, pasta)` devolve um `Uso` por programa.
  - As palavras chegam como o shell as vê: aspas juntadas, `$'..'` decodificado, variável conhecida expandida, até dentro de uma palavra (`${x}v`).
  - Cada `Uso` diz o que lê, o que escreve, o que recebe pelo cano e onde começa.
  - Quando o leitor não lê, levanta `NaoLi`.
- **O contrato `ContratoSegredo` (T-2403)** mora em `guarda/segredo.py`.
  - O `julga(texto, pasta)` devolve o motivo ou `None`.
  - Toda citação de nome de segredo tem de ser explicada por um uso inofensivo.
  - A busca recursiva olha o disco pelo que o programa lê: o oculto, a inclusão e o link (emenda da rodada de trava, T-2414). O link vale pelo alvo também para quem abre o arquivo.
- **O contrato `ContratoEntrada` (T-2404)** mora em `guarda/guarda.py` e `guarda/adaptador.py`.
  - Recebe na entrada padrão o JSON do hook (`tool_name`, `tool_input.command`, `cwd`).
  - Sai 0 quando passa. Sai 2 quando barra, com a mensagem no formato de hoje na saída de erro, e quando falha no julgamento (JSON inválido ou erro inesperado), com a linha `a guarda falhou (<tipo>)`, como a `falha_da_trava` do `safety-net.sh:11-15`. A falha que a guarda não pega (um módulo que não importa) sai com outro código, e quem a barra é a trava (T-2406).
  - Ferramenta que não é Bash passa direto. As de arquivo seguem com a trava de hoje.
  - Tem dois modos, `--explicar "<comando>"` e `--casos <arquivo>`, os dois com `[--pasta P]`, que, sem ela, é a pasta atual.
- **O contrato `CasosDoPortao` (T-2410)** mora em `tests/guarda/casos/` (os casos) e em `guarda/casos.py` (o leitor: `ler(caminho)` devolve a lista de `(sentido, comando, linha)`).
  - Cada caso começa numa linha com `B <comando>` (barra), `P <comando>` (passa) ou `L <comando>` (limite conhecido, só informa).
  - Um comando de várias linhas continua nas linhas seguintes, cada uma com dois espaços na frente; o resto da linha entra como está, depois de uma quebra de linha.
  - Não há escape: a barra invertida, o `\n` escrito e a continuação `\` de fim de linha ficam como estão.
  - Linha que começa com `#` é comentário, e linha vazia é ignorada. Qualquer outra linha é erro de formato: o leitor para com o caminho e o número da linha.
  - O `--casos` da guarda e os testes leem os casos pelo mesmo `ler`.
- **O contrato `JsonComPasta` (T-2405)** é o JSON que o plugin do OpenCode manda à trava. Já leva `cwd` com a pasta da sessão (`safety-net.js:110`); passa a levar o `workdir` da chamada quando ele vem, resolvido a partir da pasta da sessão se for relativo.

- **Como a guarda roda.** A guarda entra por um arquivo, `guarda.py`, e não pela pasta: script rodado como arquivo não gera `.pyc`, e o `__main__.py` de uma pasta é compilado pelo `runpy` antes de rodar. A trava chama `python3 -I -B .claude/hooks/guarda/guarda.py`. O `guarda.py` liga `sys.dont_write_bytecode` e põe a própria pasta no `sys.path` antes de importar o resto, porque do 3.11 em diante o `-I` não põe a pasta do script. Os módulos se importam pelo nome absoluto (`import usos`, `from leitor import ...`), e só dentro do pacote `leitor/` vale o import relativo. Conferido no 3.12: nenhuma `__pycache__` com e sem `-B`, com e sem `-I`; sem o `sys.path`, o `-I` não acha os módulos.

## Suposições

| ID | Suposição | Status | Resolução |
|---|---|---|---|
| S-2400 | O leitor do protótipo roda no Python 3.8 (a máquina de prova só tem o 3.12) | aberta | o CI na célula 3.8 (Fecho, item 2) |
| S-2401 | Olhar o disco na busca recursiva cabe nos 60 ms numa pasta grande | substituída | em 18/12/2026 o teto absoluto saiu do AC-2409, que mede a razão contra o Python vazio (T-2415) |

## Perguntas em aberto

- nenhuma

## Grafo de execução

```plano
limite: 3
devs: 1
depois: 151226-ambiente-f2-repositorio-a-parte
justificativa: 18 tarefas; o leitor, os dados, os casos e o plugin abrem em paralelo; depois vem a corrente usos, segredo, entrada, tempo e trava, com o teste de código morto e de mutação ao lado da trava; a trava entra junto com a instalação que leva a guarda; a limpeza dos dados, a busca que lê o que o programa lê (da rodada de trava), a prova da atualização pelo pacote e a documentação fecham; a T-2415 é a emenda do fecho (o tempo relativo e o LIMITE); a T-2416 e a T-2417 são as emendas 5 e 6 (a busca com uma regra só, e a pasta dela depois do `cd`)

### T-2400 — O leitor no pacote [concluida]
- refs: AC-2400, AC-2403, AC-2407
- depende: T-2401
- escreve: pecas/claude/hooks/guarda/leitor/__init__.py, pecas/claude/hooks/guarda/leitor/lexico.py, pecas/claude/hooks/guarda/leitor/estrutura.py, tests/guarda-leitor.test.py
- possui: ContratoLeitor
- le: ContratoDados
- contexto: docs/plans/161226-guarda-de-comandos/provas/guarda/leitor.py (o leitor do protótipo, 894 linhas) e docs/plans/161226-guarda-de-comandos/provas/guarda/usos.py (o que ele chama do leitor); a decisão "Cada módulo tem uma função só" no plano; tests/arquitetura.test.py:32 (o teto)
- decidir: código não lido: a fronteira entre o léxico e a estrutura no leitor do protótipo, e o que dele sai por não ter quem chame; e, na reabertura de 16/12/2026, como as tabelas de programa chegam ao leitor (parâmetro de `eventos`, que as passa a `codigos`, ou leitura pelo `dados.py`)
- prova: ANTES, pecas/claude/hooks/guarda/ não existe; DEPOIS, os dois módulos têm até 600 linhas cada, o teste cobre aspas, escapes, `$'..'`, heredoc, cano, `$(...)`, `sh -c`, `sudo`, `docker exec`, `xargs`, `find -exec` e o `NaoLi`, e nada do protótipo sem chamador entrou; na reabertura de 16/12/2026: ANTES, o leitor guarda em código os shells, os que só recebem texto e os que só procuram o nome (`leitor/estrutura.py:24`, `:26` e `:31`), que `so_procura`, `so_texto` e `codigos` usam (`:317`, `:323` e `:393`), e o `__init__.py` exporta `SHELLS`; DEPOIS, essas tabelas vêm de `dados/programas.json`, o leitor guarda só a gramática do shell, e os 90 casos seguem com o mesmo veredito
- verifica: python3 tests/guarda-leitor.test.py
- executor: pleno

### T-2401 — Os dados e o carregador [concluida]
- refs: AC-2401, AC-2407
- depende: -
- escreve: pecas/claude/hooks/guarda/dados.py, pecas/claude/hooks/guarda/dados/segredos.json, pecas/claude/hooks/guarda/dados/programas.json, tests/guarda-dados.test.py
- possui: ContratoDados
- le: -
- contexto: as tabelas do protótipo em docs/plans/161226-guarda-de-comandos/provas/guarda/usos.py (TEXTO, PADRAO, ENTRADA_E_TEXTO, LANCADORES, RODA_TEXTO) e em docs/plans/161226-guarda-de-comandos/provas/guarda/segredo.py (EXEMPLO, SO_OLHA, GIT_SO_OLHA, FIND_AGE, CARREGA, CARREGA_CURTA); a decisão do dono sobre os nomes de segredo em docs/plans/161226-guarda-de-comandos.md; o contrato ContratoDados nas Notas técnicas; as listas que ficaram no leitor (`pecas/claude/hooks/guarda/leitor/estrutura.py`: `SHELLS`, `TEXTO` e `PROCURA`); os Comunicados da etapa 1
- decidir: código não lido: o nome e a forma das chaves novas, para as listas de nomes que ainda estão em código: do leitor, os shells, os que só recebem texto e os que só procuram o nome (`SHELLS`, `TEXTO` e `PROCURA`, `leitor/estrutura.py:24`, `:26` e `:31`; 26 dos 68 do `TEXTO` não estão em chave nenhuma); do usos, `DA_O_PADRAO`, `DA_ARQUIVO` e `GIT_LE_MENSAGEM` (`usos.py:24`, `:25` e `:29`); do segredo, os objetos de código da regex `CAMPO` (`segredo.py:20`); e se os pares de listas que se excluem seguem o protótipo
- prova: ANTES, as tabelas são constantes no código do protótipo; DEPOIS, os dois JSON têm todas elas e mais a `busca`, o carregador recusa chave desconhecida, lista vazia e programa em listas que se excluem, e os nomes e os modelos são os da decisão do dono; na reabertura de 16/12/2026: ANTES, faltam nos JSON as listas do leitor (`SHELLS`, `TEXTO` e `PROCURA`), as do usos (`DA_O_PADRAO`, `DA_ARQUIVO` e `GIT_LE_MENSAGEM`) e os objetos de código da `CAMPO`; DEPOIS, cada uma é chave com leitor no `dados.py` e caso no teste, com os mesmos nomes do código de hoje, e os pares que se excluem conferem com o protótipo
- verifica: python3 tests/guarda-dados.test.py
- executor: pleno

### T-2402 — Os usos [concluida]
- refs: AC-2400, AC-2401
- depende: T-2400, T-2401
- escreve: pecas/claude/hooks/guarda/usos.py, tests/guarda-usos.test.py
- possui: ContratoUsos
- le: ContratoLeitor, ContratoDados
- contexto: docs/plans/161226-guarda-de-comandos/provas/guarda/usos.py (o protótipo, 231 linhas); docs/plans/161226-guarda-de-comandos/provas/casos/cego.txt (os nomes montados); o contrato ContratoUsos nas Notas técnicas; o ramo `source`/`.` do leitor, com `i < 2`, que lê o `.` de `find . -exec sh -c 'cat .env'` como builtin: o usos mantém a releitura do protótipo; os Comunicados da etapa 1
- decidir: código não lido: como a palavra expandida guarda o texto original para a mensagem, e se os campos `recebe` e `veio` do protótipo se fundem num só
- prova: ANTES, `cat .en""v` e `x=.en; cat ${x}v` chegam ao segredo sem o nome; DEPOIS, as duas palavras chegam como `.env`, o `for` e o `if` expandem por ramo, e o texto expandido não é relido como comando, e o usos tira dos dados toda lista de programa e de opção
- verifica: python3 tests/guarda-usos.test.py
- executor: pleno

### T-2403 — O segredo [concluida]
- refs: AC-2400, AC-2401, AC-2402, AC-2403
- depende: T-2402, T-2410
- escreve: pecas/claude/hooks/guarda/segredo.py, tests/guarda-segredo.test.py
- possui: ContratoSegredo
- le: ContratoUsos, ContratoDados, CasosDoPortao
- contexto: docs/plans/161226-guarda-de-comandos/provas/guarda/segredo.py (o protótipo, 88 linhas; a regex CAMPO é o furo do `app.env`); os conjuntos de `tests/guarda/casos/` (CasosDoPortao); o contrato ContratoSegredo nas Notas técnicas; a `CITA` do protótipo (`segredo.py:16`) se monta dos nomes e modelos de `dados/segredos.json`, e a `CAMPO` (`:20`), dos objetos de código que a T-2401 leva aos dados; o furo do `app.env` se fecha pelo contexto do comando, porque `app.env` também é caso `P` (`yq '.services.app.env' compose.yml` e `php artisan config:show app.env`, em `provas/casos/novos.tsv`)
- decidir: trava: até onde a busca recursiva olha o disco dentro dos 60 ms, e como o `awk` e o `sed` conferem o programa que abre arquivo (`getline`, `r`, `w`)
- prova: ANTES, o protótipo deixa passar os cinco furos do teste cego e o `grep -r SENHA .`; DEPOIS, todos os conjuntos de `tests/guarda/casos/` dão 0 errados (do teste cego, só as seções de segredo, que a T-2410 grava), o campo de código só conta quando seguido de `.` ou `[`, e a busca barra só sobre pasta com segredo não excluído
- verifica: python3 tests/guarda-segredo.test.py
- executor: pleno

### T-2404 — A entrada, o adaptador e as ferramentas [concluida]
- refs: AC-2403, AC-2406, AC-2409, AC-2413
- depende: T-2403
- escreve: pecas/claude/hooks/guarda/guarda.py, pecas/claude/hooks/guarda/adaptador.py, tests/guarda-entrada.test.py
- possui: ContratoEntrada
- le: ContratoSegredo
- contexto: o contrato ContratoEntrada nas Notas técnicas; pecas/claude/hooks/safety-net.sh:27-28 (os códigos de saída) e a mensagem de bloqueio de hoje; pecas/opencode/plugins/safety-net.js:74 e :86-93 (o JSON que o plugin monta); a nota "Como a guarda roda" nas Notas técnicas; da primeira rodada (17/12/2026): a entrada, o adaptador e o teste dela estão na árvore, sem commit, e só o caso de tempo do `grep -r` em 10 mil arquivos sem `.env` falha; esse tempo se gasta no segredo e no usos, e o caso sai deste teste para o `tests/guarda-tempo.test.py` da T-2412; o caso do `grep -r` pela entrada (o JSON do hook) numa pasta pequena é novo, porque os de 10 mil arquivos (`tests/guarda-entrada.test.py:159-167`) saem e os de pasta pequena de hoje (`:124-125`) usam o `--explicar`
- prova: ANTES, não há entrada; DEPOIS, o JSON do Claude Code e o do plugin dão o mesmo veredito, ferramenta que não é Bash passa, o `--explicar` diz se barra ou passa com o motivo e o que fazer, o `--casos` mostra só a divergência e sai 1 com ela, o JSON inválido sai 2 com a linha `a guarda falhou (<tipo>)`, a mediana de 20 chamadas de cada um dos três comandos de tempo fica abaixo de 60 ms, o `grep -r SENHA .` pela entrada, numa pasta pequena, barra com o `.env` e passa sem ele, sem medir tempo, e rodar a guarda pela trava ou à mão não grava `__pycache__`
- verifica: python3 tests/guarda-entrada.test.py
- executor: mecanico

### T-2405 — O plugin manda a pasta do comando [concluida]
- refs: AC-2404
- depende: -
- escreve: pecas/opencode/plugins/safety-net.js, pecas/opencode/plugins/safety-net.test.mjs
- possui: JsonComPasta
- le: -
- contexto: pecas/opencode/plugins/safety-net.js:74 (o JSON), :79 (o `directory` da sessão), :86-89 (o bash), :110 (o `cwd` que já vai), :157-161 (o tool.execute.before); o argumento `workdir` da ferramenta bash da 1.19.5, que, relativo, resolve a partir da pasta da sessão
- prova: ANTES, o JSON do bash leva o `command` e o `cwd` da sessão, e ignora o `workdir`; DEPOIS, o `cwd` é o `workdir` da chamada quando ele vem (o relativo resolvido a partir da pasta da sessão) e a pasta da sessão no resto, e o caso do `workdir` em `backend/vendor` barra
- verifica: node pecas/opencode/plugins/safety-net.test.mjs
- executor: mecanico

### T-2406 — A trava chama a guarda [concluida]
- refs: AC-2402, AC-2403, AC-2404, AC-2405, AC-2410
- depende: T-2404, T-2405, T-2412
- motivo_depende: os testes da trava rodam a guarda inteira, e o segredo e o usos mudam na T-2412; na mesma etapa, eles os leriam pela metade; e os casos do OpenCode passam pelo plugin da T-2405, que manda a pasta
- escreve: pecas/claude/hooks/safety-net.sh, pecas/claude/hooks/safety-net.fixtures.txt, pecas/claude/hooks/safety-net.test.sh, pecas/opencode/plugins/safety-net.test.mjs, pecas/claude/hooks/guarda/segredo.py, tests/guarda-segredo.test.py, maquina.json, tests/instalacao.test.sh, tests/manifesto.test.py
- possui: -
- le: ContratoEntrada, CasosDoPortao
- contexto: pecas/claude/hooks/safety-net.sh:130-133 (sem python3 barra) e o ponto em que a ferramenta Bash começa a ser conferida; pecas/claude/hooks/safety-net.test.sh:23 (as fixtures); tests/guarda/casos/relatorio.txt e as 41 formas da matriz no host (tests/guarda/casos/matriz.txt) para as fixtures novas, na forma direta; da emenda da etapa 7 (17/12/2026): o diff desta tarefa está na árvore, sem commit, com o `safety-net.test.sh` em 843 ok e 198 falhas e o `.mjs` em 647 ok e 12 falhas; as cópias da trava nos testes não levam a pasta da guarda (`safety-net.test.mjs:339-365`, e no `.sh` o `mk_copia`, os `conf-*`, o `semlista`, o `pelo link` e o `kit`); cinco fixtures de busca recursiva viram BLOQUEIA, e a do `grep -rn X {ARVORE} --include=*.php` só lê `.php`; o `.mjs` e o `segredo.py` entram aqui sem mudar o JsonComPasta nem o ContratoSegredo (a decisão "O que a T-2406 precisa para ficar verde é dela"); quatro das cinco fixtures usam caminho relativo (`safety-net.fixtures.txt:238`, `:426`, `:452` e `:657`); o `safety-net.test.sh` passa de 120 s, e o worker o roda com `timeout` alto; o `.claude/hooks` local é link da pasta inteira e acha a guarda; `maquina.json:42-70` (o grupo safety-net) e `:203-209` (a pasta do prumo_frente, o precedente); `tests/instalacao.test.sh`, o laço "As instâncias que a instalação tem de produzir" (a lista de cópia, `:103-116`, que confere arquivo com `[ -f ]`, não pasta) e o "harness instalado verde" (`:157`); `tests/manifesto.test.py:98-105` (o conjunto RUNTIME, as entradas com `sinal: runtime`); da segunda emenda da etapa 7 (17/12/2026): o `verifica` de antes desta emenda fecha verde com o diff na árvore (1043 ok no `.sh`, 660 ok no `.mjs`, 256 casos no `guarda-segredo`), e o `sh testar.sh` sai 1 só no `tests/instalacao.test.sh` (88 ok e 2 falhas, o "harness instalado verde" do `safety-net.test.sh` e do `.mjs`), porque a instalação ainda não leva a `guarda/`; o `tests/atualizar-instancias.test.py` só falha com a árvore suja (num worktree com a tarefa num commit temporário, 0 falhas)
- decidir: trava: como o `segredo.py` separa o glob de arquivo (`--exclude`) do de pasta (`--exclude-dir`), que hoje dividem a mesma lista (`segredo.py:109-125` e `:192-214`), e aplica a regra do `--include`: ele só tira da busca o nome de segredo que não casa com glob nenhum dele, pelo nome do arquivo achado, e quando `--include` e `--exclude` casam o mesmo nome vale o pior caso, que barra, também na forma com valor separado (`--include *.php`) e no `-g`/`--glob` do `rg`; se cada uma das outras quatro buscas que viram BLOQUEIA chega ao segredo num disco fixo (acerto da guarda: a fixture muda, com o motivo) ou é falso positivo (correção no `segredo.py`, com caso no `guarda-segredo`); e se as cópias da trava nos testes ganham a pasta da guarda ou a trava confere a configuração antes de exigir a guarda
- prova: ANTES, o `cat .env` dentro de `docker exec` passa, o `grep -rn X {ARVORE} --include=*.php` barra na guarda, que ignora o `--include`, e o grupo safety-net do `maquina.json` não leva a pasta da guarda; DEPOIS, a guarda roda antes das checagens de hoje só para o Bash, barra com a mensagem dela e sai 2, os 13 casos do relatório e 40 das 41 formas da matriz, na forma direta no host, entram nas fixtures, a do heredoc de várias linhas entra como caso à parte nos dois testes (o `.sh` e o `.mjs`), convertidos de `B`/`P` para `BLOQUEIA`/`PASSA`, e passam nos dois testes, os 547 casos de hoje seguem com o mesmo veredito, salvo cada busca recursiva que chega ao segredo num disco fixo (o `{ARVORE}` ou pasta que o harness cria, nunca o `cwd` de quem roda) e passa a BLOQUEIA com o motivo na fixture, com as que mudam listadas por nome no retorno; no `guarda-segredo`, barram `--include=*.env`, `--include=.env*`, `--include=*`, `--exclude=.env --include=.env`, `--exclude-dir=.env` com o `.env` na pasta e `--exclude=src2` com `src2/.env`, e passam `--include=*.php` e `--include *.php`; as cópias da trava nos dois testes acham a guarda; o bloqueio da guarda, a guarda que falha e a que falta vão ao `safety-net.log` no formato da `block` da trava, com o motivo, e o teste confere o log; uma chamada pela trava do `.claude/` local desta máquina acha a guarda, e a trava chama a guarda com `python3 -I -B .claude/hooks/guarda/guarda.py`, e a guarda que sai com outro código (um módulo que não importa) ou que falta faz a trava sair 2; a instalação leva `.claude/hooks/guarda/` inteira pela entrada `{"origem": "pecas/claude/hooks/guarda", "destino": ".claude/hooks/guarda", "sinal": "runtime", "grupo": "safety-net", "core": true}`, sem `opcional`, porque o plugin do OpenCode a usa pela trava; a lista de cópia do teste de instalação confere arquivos da pasta, como faz com o `prumo_frente/regra.py` (o `guarda.py`, um módulo e um arquivo de `dados/`), e os harnesses da trava instalados (o `safety-net.test.sh` e o `.mjs`) rodam verdes; o RUNTIME do `manifesto.test.py` passa de dez a onze entradas, com o texto da conferência acompanhando, e o teste confere que toda entrada do grupo safety-net leva `core: true`
- verifica: sh -n pecas/claude/hooks/safety-net.sh && sh pecas/claude/hooks/safety-net.test.sh && node pecas/opencode/plugins/safety-net.test.mjs && python3 tests/guarda-segredo.test.py && sh tests/instalacao.test.sh && python3 tests/manifesto.test.py
- executor: pleno
- justificativa_pleno: o teste do plugin, o segredo e o teste dele entram nesta tarefa porque é nela que a trava roda a guarda nos casos de hoje, e o diff dela está na árvore: numa tarefa antes dela, a etapa pararia nesse diff; ao lado, na mesma etapa, os testes da trava leriam o segredo pela metade; a instalação entra porque a trava passa a exigir a `guarda/`, e o commit dela sem a instalação deixa a trava instalada barrando todo Bash

### T-2407 — O teto, o código morto e a mutação [concluida]
- refs: AC-2407, AC-2408
- depende: T-2403, T-2404, T-2412
- motivo_depende: o código morto e a mutação se medem sobre o segredo e o usos que a T-2412 muda
- escreve: tests/arquitetura.test.py, tests/guarda-codigo-morto.test.py, tests/guarda-mutacao.test.py
- possui: -
- le: ContratoDados, ContratoSegredo, ContratoEntrada
- contexto: tests/arquitetura.test.py:32 (TETO), :125-129 (arquivos_do_teto), :276-285 (regra_teto); o AC-2407 e o AC-2408
- decidir: código não lido: como achar o nome sem uso pelo `ast` sem falso positivo (o ponto de entrada `guarda.py` e o que o JSON nomeia), e como a mutação tira uma entrada sem editar o arquivo do kit
- prova: ANTES, o teto não cobre o pacote e não há teste de código morto nem de mutação; DEPOIS, o teto cobre `pecas/claude/hooks/guarda/`, uma função sem chamador posta de propósito faz o teste de código morto falhar, e a mutação lista zero sobreviventes
- verifica: python3 tests/arquitetura.test.py && python3 tests/guarda-codigo-morto.test.py && python3 tests/guarda-mutacao.test.py
- executor: pleno

### T-2408 — A atualização pelo pacote traz a guarda [concluida]
- refs: AC-2410
- depende: T-2406, T-2414
- motivo_depende: a entrada da guarda no `maquina.json` é da T-2406; depois da T-2414, que muda por último os dados e o segredo, a prova roda sobre a guarda final da fase, e na mesma etapa a trava do projeto atualizado rodaria a guarda com os dados mudando, e o pacote dividiria a máquina com o relógio da T-2414
- escreve: tests/atualizacao-pacote.test.sh
- possui: -
- le: -
- contexto: `tests/atualizacao-pacote.test.sh:1-14` (o roteiro: o projeto nasce pelo pacote da tag anterior, hoje a v1.6.2, sem a guarda, e o pacote novo o atualiza), `:136-160` (o `comparar`, que pula a peça que não é arquivo nos dois lados, `:150-151`: a pasta da guarda e a do `prumo_frente` ficam de fora, e a peça que falta no projeto passa calada), `:245-247` (a conferência das peças, nos dois runtimes) e `:261-263` (a instalação nova `$N`, que diz o que o projeto tem de ter); a entrada da guarda no `maquina.json`, da T-2406; a entrada do hook (o JSON do Bash) como o `pecas/claude/hooks/safety-net.test.sh` a monta
- prova: ANTES, o `comparar` não confere peça de pasta nem acusa a peça que falta, e nada prova que a atualização da versão anterior traz a `.claude/hooks/guarda/`; DEPOIS, nos dois runtimes, o `comparar` confere a peça de pasta arquivo por arquivo, fora o `__pycache__`, e acusa o destino que a instalação nova (`$N`) tem e o projeto atualizado não tem; o projeto atualizado tem a `.claude/hooks/guarda/` igual à do pacote novo, e a trava dele deixa passar `ls` e barra o caso do ANTES da T-2406 (o `cat .env` dentro de `docker exec`) com a mensagem da guarda, saindo 2; o teste apaga o `guarda.py` numa cópia do projeto atualizado e confere que o `comparar` acusa a falta
- verifica: sh tests/atualizacao-pacote.test.sh
- executor: mecanico

### T-2409 — A documentação, a versão e a saída do protótipo [concluida]
- refs: AC-2411, AC-2412
- depende: T-2406, T-2408
- motivo_depende: a documentação descreve a guarda já chamada pela trava, levada pela instalação (T-2406) e pela atualização (T-2408), com os nomes de segredo dos dados já sem entrada morta (a T-2408 vem depois da T-2413); o protótipo só sai depois que o código e os casos tirados dele estão no kit
- escreve: docs/DOCUMENTACAO.md, CHANGELOG.md, package.json, docs/plans/161226-guarda-de-comandos.md, docs/plans/161226-guarda-de-comandos/provas/
- possui: -
- le: -
- contexto: a seção da trava na DOCUMENTACAO.md, que ganha os limites da decisão "A busca lê o que o programa lê"; o topo do CHANGELOG.md; package.json:3; a decisão "A versão" no plano; docs/plans/161226-guarda-de-comandos.md, seções "O desenho" e "Os limites"; o último commit que tem as provas, dado por `git log -1 --format=%h -- docs/plans/161226-guarda-de-comandos/provas` antes de apagar
- prova: ANTES, a documentação não fala da guarda, e o protótipo segue em docs/plans; DEPOIS, a DOCUMENTACAO.md explica a guarda, os nomes de segredo e os modelos livres, o `--explicar`, o `--casos` e os limites, e diz que, sem a pasta da guarda, a trava barra todo Bash, também o do atualizar, e que o reparo (atualizar ou reinstalar o kit) se faz no terminal, fora do agente; o CHANGELOG leva a guarda sob `## Não lançado` e o package.json segue em 1.6.2, a pasta de provas do parecer não existe mais, e a frase do topo do parecer que diz onde estão as provas vira "As provas saíram na F1 e ficam no git no commit <hash>."
- verifica: python3 tests/doc-comandos.test.py && test ! -e docs/plans/161226-guarda-de-comandos/provas
- executor: mecanico

### T-2410 — Os casos do portão [concluida]
- refs: AC-2400, AC-2401
- depende: -
- escreve: tests/guarda/casos/relatorio.txt, tests/guarda/casos/matriz.txt, tests/guarda/casos/novos.txt, tests/guarda/casos/citam-env.txt, tests/guarda/casos/cego.txt, tests/guarda/casos/inofensivos.txt, pecas/claude/hooks/guarda/casos.py, tests/guarda-casos.test.py
- possui: CasosDoPortao
- le: -
- contexto: docs/plans/161226-guarda-de-comandos/provas/casos/ (relatorio.tsv, novos.tsv, citam-env.tsv e cego.txt), docs/plans/161226-guarda-de-comandos/provas/matriz.py (as 410 formas) e docs/plans/161226-guarda-de-comandos/provas/casos/inofensivos.py (a lista do dia a dia e os comandos das docs, que a função `inofensivos()` do prova.py passa pelo `bash -n`); do cego.txt, só as linhas 2 a 83, menos as 9 a 11, que são os três `B` destrutivos da aspa escapada; o contrato CasosDoPortao nas Notas técnicas
- prova: ANTES, os casos só existem nas provas do parecer, em três formatos; DEPOIS, os seis arquivos seguem o formato do CasosDoPortao, com os totais 13 (relatório), 410 (matriz), 92 (novos), 49 (citam `.env`) e 70 (cego: só as seções de segredo, 58 `B` e 12 `P`, mais 3 `L`; os 26 `B` destrutivos e os `P` destrutivos de nome ficam para a F2), o inofensivos.txt com o total que a prova imprimir na hora, anotado na primeira linha como `# total: N` (1.217 de manhã e 1.233 à noite em 16/12/2026: o número cresce com as docs, e a verificação não depende das provas, que saem na T-2409), e cada caso decodificado pela regra do protótipo (o `\n` só é quebra de linha em comando com `<<`, `prova.py:53`) e gravado pelo CasosDoPortao, com linhas de continuação e sem escape (nas listas em Python a quebra já é real); o gerador confere a ida e a volta, porque o `ler` de cada arquivo devolve os comandos do protótipo, e o leitor tem teste da continuação, do comentário, da linha vazia, da barra invertida e do `\n` escritos e do erro de formato com o número da linha, sem nome de outro projeto nem caminho de máquina
- verifica: test "$(grep -c '^[BP] ' tests/guarda/casos/relatorio.txt tests/guarda/casos/matriz.txt tests/guarda/casos/novos.txt tests/guarda/casos/citam-env.txt tests/guarda/casos/cego.txt | cut -d: -f2 | paste -s -d ' ' -)" = "13 410 92 49 70" && n=$(sed -n 's/^# total: \([0-9][0-9]*\).*/\1/p' tests/guarda/casos/inofensivos.txt) && test "$(grep -c '^P ' tests/guarda/casos/inofensivos.txt)" = "$n" && test "$n" -ge 1217 && test -z "$(grep -vhE '^([BPL] |  |#|$)' tests/guarda/casos/*.txt)" && python3 tests/guarda-casos.test.py
- executor: mecanico

### T-2411 — O teto do pacote [concluida]
- refs: AC-2414
- depende: -
- escreve: tests/empacotamento.test.sh
- possui: -
- le: -
- contexto: a conferência do tamanho do tarball em tests/empacotamento.test.sh (o teto de 4 MiB, subido uma vez pelo mesmo motivo); docs/plans/README.md, o candidato "o historico/ que para de crescer"
- prova: ANTES, o tarball da etapa 1 tem 4.203.668 bytes e passa do teto de 4 MiB; DEPOIS, o teto é de 5 MiB, o comentário diz a data, o motivo e o candidato que o devolve, e o teste passa
- verifica: sh tests/empacotamento.test.sh
- executor: mecanico

### T-2412 — O tempo da busca recursiva [concluida]
- refs: AC-2402, AC-2409
- depende: T-2404
- escreve: pecas/claude/hooks/guarda/segredo.py, pecas/claude/hooks/guarda/usos.py, tests/guarda-segredo.test.py, tests/guarda-usos.test.py, tests/guarda-tempo.test.py, testar.sh, tests/testar-saida.test.sh
- possui: -
- le: ContratoEntrada, ContratoDados
- contexto: o perfil da primeira rodada da T-2404 (17/12/2026): o interpretador vazio leva cerca de 11 ms, o import do segredo de 29 a 33 ms e o percurso dos 10 mil arquivos cerca de 18 ms; no percurso, o `os.path.join` do caminho relativo (`segredo.py:197`, no `_segredo_no_disco` de `:186`) e o `Regras.achados` (`:71`), chamado para cada nome, somam cerca de 30 dos 44 ms do perfil; o `from dataclasses import` do `usos.py:18` custa cerca de 7 ms em toda chamada, 5,7 deles no `inspect`, e `tests/guarda-usos.test.py:227` confere os campos do `Uso` pelo `__dataclass_fields__`; as saídas que a rodada mediu: montar o caminho relativo só quando há glob de exclusão, filtrar o nome antes do `Regras.achados` e trocar o `dataclass` do `Uso` por classe simples; o molde do caso de tempo são os três comandos de tempo de `tests/guarda-entrada.test.py`, que chamam a guarda como processo, como a trava (a nota "Como a guarda roda"); ela escreve os arquivos dos contratos da T-2403 e da T-2402 sem mudá-los (a decisão "O tempo da busca é da T-2412, depois da entrada"); da emenda da etapa 6 (17/12/2026): o diff desta tarefa está na árvore, sem commit, com o `verifica` verde (o `grep -r` de 10 mil arquivos de 39 a 42 ms sozinho; o segredo em 228 casos, os usos em 98 e a entrada em 39), e o `sh testar.sh` saiu 1 duas vezes, porque roda até 8 harnesses em paralelo e, com essa carga, o relógio passa do teto: 65,1 ms no `git status` do `tests/guarda-entrada.test.py` e, depois, de 71 a 84 ms, com o `tests/guarda-tempo.test.py` em 107 ms; o HEAD 3b3ddfe, sem esta tarefa, fica vermelho na mesma carga (109 a 116 ms); a lista LONGOS do `testar.sh` é o precedente de lista nomeada; o `tests/guarda-segredo.test.py` também tem teto de 60 ms (`:33` e `:195-203`), e o `pecas/claude/hooks/safety-net.test.sh:900` tem teto de 2 s, com folga; o `testar.sh:89-111` lê os resultados, e sem `.cod` o portão já falha com "(não rodou)"; nome da fila que não existe é ignorado (`testar.sh:50`)
- decidir: trava: que filtro barato do nome, montado dos nomes e modelos de `dados/segredos.json` e sem lista em código, nunca recusa nome que o `Regras.achados` acha, e o que mais o percurso e o import cortam até o tempo sair da borda do teto; e, na emenda da etapa 6, código não lido: como o `testar.sh` roda sozinhos, um por vez e depois da fase em paralelo, os harnesses que medem relógio, e quais são, varrendo os harnesses por relógio com teto (`perf_counter`, `monotonic`, `time.time`)
- prova: ANTES, a mediana do `grep -r SENHA .` numa pasta de 10 mil arquivos sem `.env` fica na borda do teto, de 57,9 a 62,9 ms nas rodadas medidas em 17/12/2026, parte delas acima de 60 ms, também com os testes em paralelo, a com `.env` fica em 51,8 ms, e `tests/guarda-tempo.test.py` não existe; o `sh testar.sh` roda os harnesses de relógio junto com os outros, até 8 em paralelo, e com essa carga o relógio passa do teto (de 65,1 a 116 ms), também no HEAD sem esta tarefa; DEPOIS, a mediana de 20 chamadas desse `grep -r`, pela entrada, fica abaixo de 50 ms na máquina de prova (10 ms de folga sobre o teto de 60 ms, que o teste confere), em três rodadas seguidas do teste, barrando com o `.env` no fundo e passando sem ele; o `sh testar.sh` roda sozinhos, um por vez e depois da fase em paralelo, os harnesses que medem relógio com teto (hoje o `tests/guarda-tempo.test.py`, o `tests/guarda-entrada.test.py` e o `tests/guarda-segredo.test.py`; o `safety-net.test.sh`, com teto de 2 s e folga, fica na fase em paralelo, com o motivo no retorno), sem tirar nenhum do portão e com o teto de 60 ms intacto, e nome da lista que não existe faz o portão sair 1; o `tests/testar-saida.test.sh` ganha casos que observam a fase: o harness dela vermelho dá a linha `FALHA` e o portão sai 1, o morto por sinal dá a linha com o código, ela não se sobrepõe à fase em paralelo (um falso que dorme e outro que grava início e fim), o harness dela conta no `N harnesses verdes`, com o mesmo total de antes, o nome inexistente na lista dá erro, e o caso da sobreposição falha se a fase some; o `testar.sh:89-111` segue como piso; e o portão da etapa fica verde; o teste compara o filtro com o `Regras.achados` sobre nomes gerados dos nomes e modelos de `dados/segredos.json`, com prefixo, sufixo e variações (como `x.env.local`, `.env.bak`, `.env~` e `prod.env`), e o filtro aceita todo nome que o `achados` acha; cada nome e cada modelo, num arquivo fundo na pasta grande, segue barrando a busca; o `Uso` sem `dataclass` tem os mesmos campos na mesma ordem, e dois `Uso` não dividem a mesma lista; o ContratoSegredo e o ContratoUsos não mudam, e os 213 casos do segredo e os 97 dos usos seguem com o mesmo veredito; se o corte não chega aos 50 ms, a tarefa para com o perfil, e o teto não se afrouxa
- verifica: python3 tests/guarda-tempo.test.py && python3 tests/guarda-tempo.test.py && python3 tests/guarda-tempo.test.py && python3 tests/guarda-segredo.test.py && python3 tests/guarda-usos.test.py && python3 tests/guarda-entrada.test.py && sh tests/testar-saida.test.sh
- executor: pleno
- justificativa_pleno: o `testar.sh` e o teste dele entram nesta tarefa porque o tempo dela só se prova com os harnesses de relógio rodando sozinhos, e o diff dela já está na árvore: numa tarefa antes dela, a etapa pararia nesse diff; numa tarefa ao lado, na mesma etapa, a carga de um worker derrubaria o relógio do outro

### T-2413 — Os dados sem entrada morta [concluida]
- refs: AC-2407, AC-2408
- depende: T-2406, T-2407
- motivo_depende: os testes da trava rodam a guarda com os dados, e na mesma etapa os leriam pela metade; a lista EQUIVALENTES que esta tarefa esvazia é da mutação da T-2407
- escreve: pecas/claude/hooks/guarda/dados/programas.json, pecas/claude/hooks/guarda/dados/segredos.json, tests/guarda-mutacao.test.py, tests/guarda-dados.test.py, tests/guarda-segredo.test.py, testar.sh
- possui: -
- le: -
- contexto: as 12 entradas equivalentes da mutação da T-2407 (a lista EQUIVALENTES de `tests/guarda-mutacao.test.py`): `type`, `which` e `whereis` em `recebe_texto` e em `so_procura`; `pnpm exec` e `yarn exec` em `lancadores`; `[[` em `so_olha.programas`, que nunca chega ao usos; `carrega.curtas.tree`; e o modelo do nome do segredo com sufixo curinga; a decisão "Sem código morto e sem chave de desligar"; a tarefa escreve os dados da T-2401 sem mudar o ContratoDados; a mutação leva 11 s e vai à lista LONGOS do `testar.sh`, não à dos testes de relógio
- decidir: trava: qual entrada sai por ser coberta por outra e qual fica com sonda ou caso que a mate, sobretudo o modelo do nome do segredo, cuja saída não pode deixar nome nenhum passar (antes de tirar o `.env.*`, o `segredo.julga` com e sem ele numa bateria de nomes, `.env.local`, `.env.local.example`, `a.env`, `.env.`, `.env*` e `.env.l*`, em `cat`, `cp`, `tee` e `python -c`, dá divergência zero; o `curinga()` só olha o `sem_glob`, que não tem o `.env.*`)
- prova: ANTES, a mutação lista 12 equivalentes; DEPOIS, cada uma sai dos dados ou ganha sonda ou caso que a mate, a lista EQUIVALENTES fica vazia e sai do teste, a mutação dá 0 sobreviventes, a bateria de nomes entra no `guarda-segredo` e barra inteira, os casos do portão e as fixtures da trava seguem com o mesmo veredito, e o teste da mutação está na LONGOS do `testar.sh`
- verifica: python3 tests/guarda-mutacao.test.py && python3 tests/guarda-dados.test.py && python3 tests/guarda-segredo.test.py && python3 tests/guarda-usos.test.py && python3 tests/guarda-codigo-morto.test.py && sh tests/testar-saida.test.sh && sh pecas/claude/hooks/safety-net.test.sh
- executor: pleno
- justificativa_pleno: o teste do segredo entra porque a bateria de nomes que prova a saída do `.env.*` mora nele; o resto do `escreve` são os dados, os dois testes que os leem pela chave e a linha da LONGOS, sem repetição que vá ao `mecanico`

### T-2414 — A busca lê o que o programa lê [concluida]
- refs: AC-2400, AC-2402, AC-2409
- depende: T-2413
- motivo_depende: a T-2413 escreveu por último os dados, o `guarda-segredo` e a mutação, que esta tarefa reescreve
- escreve: pecas/claude/hooks/guarda/segredo.py, pecas/claude/hooks/guarda/dados.py, pecas/claude/hooks/guarda/dados/programas.json, pecas/claude/hooks/guarda/dados/segredos.json, tests/guarda-segredo.test.py, tests/guarda-dados.test.py, tests/guarda-mutacao.test.py, tests/guarda/casos/novos.txt, pecas/claude/hooks/safety-net.fixtures.txt
- possui: -
- le: ContratoUsos
- contexto: a decisão "A busca lê o que o programa lê"; `segredo.py:180-193` (o `_recursiva`: só a opção de oculto abre o disco), `:238-262` (o `_segredo_no_disco`, que não segue link, `:255-257`), `:264-280` (o `_busca_chega`) e o `GREP_RECURSIVO` (`:40`); a `busca` de `dados/programas.json` e a conferência exata dela em `tests/guarda-dados.test.py:185-188`. Com o `rg` 15.2.0 e o `grep` GNU de verdade, numa árvore falsa, leem o segredo e a guarda dá PASSA: `rg -g '*'`, `rg --iglob '*'`, `rg -g .env`, `rg -.`, `rg -t sh` e `rg -t all` (na 15.2.0; na 14.1.1, o tipo `sh` não tem o `.env`), `rg --type-add 'e:.env' -te`, `rg -L --hidden` sobre link de pasta, `rg -L` sobre link de arquivo, `grep -R` sobre link de pasta e de arquivo, `grep -d recurse`, `grep --directories=recurse`, `egrep -r`, `fgrep -r`, `rgrep`, `git grep --no-index`, `git grep --untracked --no-exclude-standard`, `cat cfg`, o link de arquivo na linha de comando da busca (`grep -rl K cfg`, `rg -l K cfg`) e o dialeto do glob do `rg` (`-g '{.env,x}'`, `-g '*.{php,env}'`, `--iglob '.ENV'`, `--glob-case-insensitive -g '.ENV'`, `-g '/a/.env'` e `-g '!{.env,x}' -g '*'`, conferidos pelo juiz de trava na 14.1.1). Não leem, e a guarda passa certo: `rg -g '*.php'`, `rg -g '!*.php'`, `rg -g '*' -g '!.env'`, `rg -tphp`, `rg -u`, `rg --hidden` sem `-L` sobre link, `rg -L` sem opção de oculto sobre link de pasta com `.env` dentro e `grep -r` sobre o link achado no passeio (o link de pasta na linha de comando, `grep -r K lk`, já barra). O `ag` não está na máquina de prova: o `--hidden`, o `--unrestricted` e o `-f` vêm do manual dele. A fixture que muda de veredito muda com o motivo, como na T-2406.
- decidir: trava: a forma da `busca` nos dados (a recursão sem opção; as opções que seguem link; os tipos do `rg` que incluem segredo, tirados do `rg --type-list`, nas formas curta, longa e com `=`; o `rgrep` nas tabelas em que o `grep` está, como a `padrao`, para o padrão dele não contar como citação; e o `git grep` pelo subcomando, porque o programa do uso é `git`); como o `segredo.py` casa o glob do `rg` pelas regras de uma frase do item 2 da decisão (chaves, caixa, a exclusão que casa o segredo o tira em qualquer ordem só sem opção de oculto, e com ela a inclusão vence, o que não sabe casar anda o disco) e decide, antes de andar o disco, se a inclusão alcança nome fixo de segredo, sem o sufixo livre (a T-2412 já compara filtro de nome ao `Regras.achados` sobre nomes gerados dos dados); como o passeio segue link sem laço, pelo `realpath` já visto, dentro do LIMITE; e onde o link vale pelo alvo para quem abre o arquivo, também o argumento da busca, sem olhar o disco depois de um `cd` nem fora dele (`docker exec`, `ssh`); e o pleno devolve três decisões: (1) o que fica da árvore de trabalho: o `_filtro_git` (`segredo.py:411`) e as outras funções novas ficam só se cabem numa regra de uma frase, senão saem e o caso vira `L`; (2) como a fonte do segredo entrega ao alcance os nomes fixos: a lista `variantes` sai do `programas.json` e os nomes vão para `dados/segredos.json`, e o alcance lê dali só os nomes fixos; (3) se o `segredo.py` se separa em módulos, só se a separação tirar acoplamento, sem reescrever o que funciona
- prova: ANTES, cada forma do contexto que lê o segredo dá PASSA na guarda; DEPOIS, cada uma barra no `guarda-segredo`, exceto as que a decisão põe como `L` (a ordem dos globs e a âncora `/`), sobre árvores do próprio teste (oculto, nome aberto, link de pasta, link de arquivo e laço), cada controle que não lê segue PASSA, e o laço passa dentro do tempo; os limites da decisão entram como `L` em `tests/guarda/casos/novos.txt`; a mutação dá 0 sobreviventes com as entradas novas; os casos do portão seguem com 0 errados; e a fixture que muda vai de PASSA para BLOQUEIA, com o motivo, e nenhuma vai ao contrário
- verifica: python3 tests/guarda-segredo.test.py && python3 tests/guarda-dados.test.py && python3 tests/guarda-mutacao.test.py && python3 tests/guarda-tempo.test.py && python3 tests/guarda-usos.test.py && python3 tests/guarda-codigo-morto.test.py && sh pecas/claude/hooks/safety-net.test.sh && node pecas/opencode/plugins/safety-net.test.mjs
- executor: pleno
- justificativa_pleno: resta decisão de trava (como a inclusão se decide sem andar o disco e como o link se segue sem laço), e os dados e os testes mudam junto com o código que os lê

### T-2415 — O tempo relativo e o limite de 100 mil [concluida]
- refs: AC-2402, AC-2405, AC-2409
- depende: T-2414, T-2409
- motivo_depende: muda o segredo, que a T-2414 escreveu por último, e a documentação, que é da T-2409
- escreve: pecas/claude/hooks/guarda/segredo.py, pecas/claude/hooks/guarda/dados/programas.json, tests/guarda-tempo.test.py, tests/guarda-entrada.test.py, tests/guarda-segredo.test.py, tests/guarda-mutacao.test.py, tests/guarda-dados.test.py, testar.sh, tests/testar-saida.test.sh, docs/DOCUMENTACAO.md, CHANGELOG.md
- possui: -
- le: -
- contexto: a decisão "O tempo se mede contra o Python vazio", o AC-2409 e o AC-2402; `segredo.py:37` (o LIMITE e o comentário com o teto antigo), `:439` e `:519` (onde o limite se conta) e `:494-498` (a mensagem de pasta grande, com o `--exclude=.env*`, que não resolve acima do limite); `tests/guarda-tempo.test.py:26` (o TETO_MS), `:78-95` (os casos perto do limite) e `:96-102` (os 250 curingas), que saem, porque o limite por comando já se prova no `tests/guarda-segredo.test.py:511-529` com o LIMITE baixo; `tests/guarda-entrada.test.py:29` e `:166-175` (o TETO_MS e os três comandos de tempo), que vão ao guarda-tempo; `tests/guarda-segredo.test.py:33` (o TEMPO), `:265-275` e `:316` (a conta presa aos 60 ms); `testar.sh:53-65` (o comentário e as listas SERIAIS e LONGOS) e `tests/testar-saida.test.sh:6` e `:35` (os harnesses de relógio que ele monta)
- decidir: trava: a forma do `rg` equivalente ao `--exclude-dir=node_modules` que a guarda de fato honra sem andar a pasta excluída, conferida com o `rg` de verdade, e como a mensagem escolhe a forma pelo programa; e como a mutação prova que o relógio de 1 s pega explosão, num subprocesso com timeout
- prova: ANTES, o teto é de 60 ms absolutos, o LIMITE é 20.000, só o `tests/guarda-segredo.test.py`, o `guarda-entrada` e o `guarda-tempo` juntos rodam em SERIAIS, e a mensagem de pasta grande sugere `--exclude=.env*`; DEPOIS, o `guarda-tempo` mede, em 20 chamadas alternadas com o `python3 -I -B -c pass` na mesma rodada, os três comandos e o `grep -r` em 10 mil arquivos com e sem `.env`, imprime ms e razão e falha acima de 6x; o LIMITE é 100.000; os casos perto do limite e o dos 250 curingas saíram; o `guarda-entrada` não mede tempo; só o `guarda-tempo` está em SERIAIS; o TEMPO do `guarda-segredo` é 1 s, e a mutação prova, num subprocesso com timeout, que a explosão o derruba; 30 mil entradas sem segredo com `grep -rn x . --include=*.php` passam; a mensagem de pasta grande sugere pasta menor ou `--exclude-dir=node_modules` (no `rg`, a forma conferida), e o teste roda o comando que a segue; nenhuma sobra do teto antigo em código, comentário ou documentação (`docs/DOCUMENTACAO.md`, `CHANGELOG.md` sob `## Não lançado`); os demais casos seguem com o mesmo veredito
- verifica: python3 tests/guarda-tempo.test.py && python3 tests/guarda-segredo.test.py && python3 tests/guarda-entrada.test.py && python3 tests/guarda-mutacao.test.py && python3 tests/guarda-dados.test.py && sh tests/testar-saida.test.sh && sh pecas/claude/hooks/safety-net.test.sh && python3 tests/doc-comandos.test.py
- executor: pleno
- justificativa_pleno: resta decisão de trava (a forma do `rg` e a prova por mutação), e o limite, a mensagem e os testes que os medem mudam juntos

### T-2416 — A busca com uma regra só [concluida]
- refs: AC-2400, AC-2402, AC-2405, AC-2407, AC-2408
- depende: T-2415
- motivo_depende: substitui a busca do segredo.py, que a T-2415 mudou por último
- escreve: pecas/claude/hooks/guarda/segredo.py, pecas/claude/hooks/guarda/busca.py, pecas/claude/hooks/guarda/disco.py, pecas/claude/hooks/guarda/guarda.py, pecas/claude/hooks/guarda/dados.py, pecas/claude/hooks/guarda/dados/programas.json, pecas/claude/hooks/safety-net.fixtures.txt, tests/guarda-busca.test.py, tests/guarda-segredo.test.py, tests/guarda-mutacao.test.py, tests/guarda-dados.test.py, tests/guarda-entrada.test.py, tests/guarda-tempo.test.py, tests/guarda-codigo-morto.test.py, tests/guarda/casos/novos.txt, testar.sh, docs/DOCUMENTACAO.md, CHANGELOG.md
- possui: -
- le: -
- contexto: a decisão "A busca tem uma regra só" e o AC-2402; a emenda 5, com as medidas
- decidir: trava: como dividir os testes entre o guarda-segredo e o guarda-busca, quais mutações provam a regra e como provar o prazo sem relógio frágil
- prova: ANTES, o `segredo.py` tem 597 linhas e imita quatro programas de busca; um `rg --hidden` com quatro exclusões de 250 formas leva 42 s numa árvore de 90 mil pastas, e passa; o `grep -r x <abs>/fora/*` com um `prod.env` lá passa. DEPOIS, a busca mora no `busca.py` e a palavra no `disco.py`, nenhum dos três arquivos passa de 200 linhas, os dois comandos barram, e as fixtures da v1.6.2 dão o mesmo veredito nos dois runtimes
- verifica: python3 tests/guarda-busca.test.py && python3 tests/guarda-segredo.test.py && python3 tests/guarda-dados.test.py && python3 tests/guarda-entrada.test.py && python3 tests/guarda-mutacao.test.py && python3 tests/guarda-codigo-morto.test.py && python3 tests/guarda-tempo.test.py && sh pecas/claude/hooks/safety-net.test.sh && node pecas/opencode/plugins/safety-net.test.mjs && python3 tests/doc-comandos.test.py
- executor: pleno
- justificativa_pleno: resta decisão de teste (a divisão, as mutações e a prova do prazo)

### T-2417 — A pasta da busca depois do `cd` [concluida]
- refs: AC-2402
- depende: T-2416
- motivo_depende: muda a busca que a T-2416 escreveu
- escreve: pecas/claude/hooks/guarda/segredo.py, pecas/claude/hooks/guarda/busca.py, pecas/claude/hooks/guarda/disco.py, pecas/claude/hooks/safety-net.fixtures.txt, tests/guarda-busca.test.py, tests/guarda-mutacao.test.py, tests/guarda/casos/novos.txt, docs/DOCUMENTACAO.md, CHANGELOG.md
- possui: -
- le: -
- contexto: a decisão "A busca tem uma regra só", com a pasta que ela anda, e o AC-2402; a emenda 6
- decidir: trava: como levar as pastas possíveis do `julga` à busca sem segundo conceito ao lado do `direto` (o que diz se o disco responde pela citação, que não muda), e quais mutações provam a regra
- prova: ANTES, numa sonda com árvores falsas, a busca depois de um `cd` erra 7 de 10 casos: `cd <pasta com .env>; grep -r x .` passa numa origem sem segredo, com `;`, com `&&` e sem operando; `cd "$X" && grep -r x .` e `cd - && grep -r x .` passam; `cd <origem>; grep -rn x leiame.md` e `cd sub; grep -rn x ../leiame.md` barram numa origem com segredo. DEPOIS, os 10 dão o veredito da regra, e as fixtures da v1.6.2 dão o mesmo veredito nos dois runtimes
- verifica: python3 tests/guarda-busca.test.py && python3 tests/guarda-segredo.test.py && python3 tests/guarda-mutacao.test.py && python3 tests/guarda-codigo-morto.test.py && sh pecas/claude/hooks/safety-net.test.sh && node pecas/opencode/plugins/safety-net.test.mjs && python3 tests/doc-comandos.test.py
- executor: pleno
- justificativa_pleno: resta decisão de trava (como as pastas chegam à busca) e de teste (as mutações)
```

## Rollback

- Reverter os commits da fase na ordem inversa. A trava de hoje não perdeu nada (só ganhou a chamada da guarda), então volta inteira. Não há dado a migrar.
- Nos projetos, a atualização seguinte leva a reversão.
- Esta fase não cria código morto nem deixa arquivo sem uso: o protótipo do parecer sai na T-2409, e o código velho que a guarda substitui sai na F3 do parecer, que é a fase de remoção definitiva.

## Fecho

No fim da fase:

1. `sh testar.sh` verde como portão. A saída mostra o número de harnesses, com os nove testes novos da guarda.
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

Conferido em 20/12/2026: o macOS e o Python 3.8 (Fecho, item 2), pelo CI do 45884eb, rodada 50627413878, com as três células verdes, e de novo no 22c3341, rodada 50638423162, depois da T-2417.

Conferido no fechamento (18/12/2026): a instalação e a atualização pela porta npm (Fecho, item 4), com a saída resumida na Execução: `npm pack` com saída 0 e tarball de 11 arquivos em `guarda/`; instalação nova e atualização a partir da 1.6.2 barram o `cat .env` dentro de `docker compose exec` e passam o `cat leiame.txt`; o `--explicar` diz o motivo nos quatro casos.

## Comunicados

- **C-161226-1942-161226-2-guarda-f1-segredo.1 → 161226-2-guarda-f1-segredo:** @222c782 MONTAGEM verifica-impossivel-no-kit: a última checagem do `verifica` da T-2410 (`grep -v '<<' | grep -E '(^|[^\\])\\n'` vazio) proíbe `\n` sem escape em linha sem `<<`, mas o inofensivos.txt tem 64 comandos de várias linhas sem heredoc (blocos de código das docs e o `psql`, o `sqlite3` e o `# so um comentario\nls` da lista do dia a dia), que o CasosDoPortao manda gravar com `\n`; tirá-los deixa 1.169 casos, abaixo do mínimo de 1.217 que o mesmo `verifica` exige. Os seis arquivos estão gerados na árvore, sem commit; a T-2410 para até a correção do `verifica` na origem (linha 420). Plano 161226-2, T-2410 e T-2403, que lê os casos.
- **C-161226-1942-161226-2-guarda-f1-segredo.2 → 161226-2-guarda-f1-segredo:** @222c782 MONTAGEM nova: o CasosDoPortao (Notas técnicas, linha 272) não escapa a própria barra, e a continuação do shell (`\` seguida de quebra de linha) e o texto `\n` do comando saem iguais, `\\n`; na volta, 9 casos do inofensivos.txt mudam de sentido. Falta a regra da barra (por exemplo, `\\` para a barra literal) no contrato e no `--casos` da T-2404. Plano 161226-2, T-2410, T-2403 e T-2404.
- **C-161226-1942-161226-2-guarda-f1-segredo.3 → 161226-2-guarda-f1-segredo:** @51e2189 MONTAGEM escreve-sem-o-teste: com os commits da T-2400, da T-2401 e da T-2405, o `tests/empacotamento.test.sh:360-366` fica vermelho: o tarball tem 4.203.668 bytes, 9.364 acima do teto de 4 MiB, porque o `historico/` soma os blobs de cada commit de peça. Nenhuma tarefa do plano escreve o teste, e o validador já avisava (`escreve-sem-o-teste`, T-2405 e T-2406). As tarefas seguintes somam mais peça. Subir o teto ou fazer o `historico/` parar de crescer (o candidato de `docs/plans/README.md`) é decisão do dono. Plano 161226-2, todas as tarefas que escrevem em `pecas/`.
- **C-171226-0758-161226-2-guarda-f1-segredo → 161226-2-guarda-f1-segredo:** @d2fe927 @6f7779a MONTAGEM nova: a T-2404 provava o teto de 60 ms do AC-2409, mas o tempo do grep -r em 10 mil arquivos se gasta no segredo.py e no usos.py, fora do escreve dela; a T-2403, que decidia até onde a busca olha o disco dentro dos 60 ms, não media esse tempo. Corrigido na emenda de 17/12/2026 (T-2412). Plano 161226-2, T-2403, T-2404 e T-2412.
- **C-171226-0850-161226-2-guarda-f1-segredo → 161226-2-guarda-f1-segredo:** @d2fe927 MONTAGEM nova: os casos de tempo do AC-2409 (teto de 60 ms por mediana de relógio) rodam no `sh testar.sh`, que roda 8 harnesses em paralelo, e sob essa carga a guarda leva de 1,5 a 3 vezes o tempo isolado: no HEAD 3b3ddfe, sem a T-2412, o portão sai vermelho em 17/12/2026 (guarda-entrada 109,8/115,8/113,3 ms e guarda-segredo), e com a T-2412 (isolado 32 a 42 ms, 8 ms abaixo do HEAD em A/B sob a mesma carga) segue vermelho (guarda-entrada 58,7 a 83,9 ms, guarda-tempo 107,0 ms); a prova da T-2412 pede abaixo de 50 ms dentro do testar.sh, o que código nenhum do escreve dela garante. Falta decidir onde o tempo se mede (por exemplo, o testar.sh rodar os harnesses de tempo sozinhos depois da fase paralela, com os casos de tempo do tests/guarda-entrada.test.py no tests/guarda-tempo.test.py), fora do escreve da T-2412. Plano 161226-2, T-2404, T-2403 e T-2412.
- **C-171226-0943-161226-2-guarda-f1-segredo → 161226-2-guarda-f1-segredo:** @d2fe927 MONTAGEM escreve-sem-o-teste: a T-2406 faz a trava sair 2 quando falta a pasta guarda/ ao lado do safety-net.sh, e o pecas/opencode/plugins/safety-net.test.mjs (da T-2405, fora do escreve da T-2406, mas no verifica dela) monta copias da trava sem guarda/ (conf-exit, conf-sintaxe, duas-linhas, perto da linha 339): 7 casos falham com "a guarda nao esta em". O escreve da T-2406 precisa do safety-net.test.mjs. Plano 161226-2, etapa 7, T-2406.
- **C-171226-0943-161226-2-guarda-f1-segredob → 161226-2-guarda-f1-segredo:** @d2fe927 MONTAGEM nova: com a guarda na frente (T-2406), 5 das 547 fixtures de hoje mudam de PASSA para BLOQUEIA nos dois testes (safety-net.test.sh e safety-net.test.mjs), todas de busca recursiva: safety-net.fixtures.txt:258, :426 e :452 (o --include=*.php sobre a {ARVORE}, o -rf pattern src e o FOO=1 grep -rn x src) e as duas que procuram o nome do segredo em src e em frontend/src. O AC-2405 e a prova da T-2406 pedem o mesmo veredito, e a prova da T-2403 diz que a busca barra so sobre pasta com segredo nao excluido: o filtro --include e a pasta que nao existe, rodando com a .safety-net-arvore (que tem o segredo) na raiz, barram. A correcao e no segredo.py (T-2403/T-2412, concluidas), fora do escreve da T-2406. Plano 161226-2, etapa 7, T-2406.
- **C-171226-1049-161226-2-guarda-f1-segredo → 161226-2-guarda-f1-segredo:** @d2fe927 MONTAGEM escreve-sem-o-teste: com a T-2406 completa (verifica verde: sh -n, safety-net.test.sh 1043 ok, safety-net.test.mjs 660 ok, guarda-segredo 256 ok), o portao sh testar.sh fica vermelho em tests/instalacao.test.sh: harness instalado verde de .claude/hooks/safety-net.test.sh e de .opencode/plugins/safety-net.test.mjs, porque a instalacao ainda nao leva a pasta guarda/ (T-2408, etapa 9) e a trava instalada barra todo Bash com "a guarda nao esta". Conferido num commit temporario em worktree: so o instalacao.test.sh falha (atualizar-instancias so falhava pela arvore suja). A T-2406 nao fecha o portao sem a instalacao da guarda: ou a T-2408 vem antes ou junto, ou o escreve da T-2406 leva o grupo safety-net do maquina.json. Diff da T-2406 na arvore, sem commit. Plano 161226-2, etapa 7, T-2406.
- **C-171226-1557-161226-2-guarda-f1-segredo → 161226-2-guarda-f1-segredo:** @d2fe927 @d2fe927 MONTAGEM nova: a decisão "A busca lê o que o programa lê" e o AC-2402 dão `rg -g '*.php'`, `rg -g '*.{ts,tsx}'` e `rg -t php` como inclusão que não alcança nome de segredo, e o segredo.py os passa sem olhar o disco. Mas os dados (segredos.json) fazem segredo de todo nome de segredo seguido de um sufixo que não é modelo (a trava barra escrever o de sufixo .php), e o glob e o tipo do rg leem o oculto sem --hidden (rg 14.1.1, árvore falsa: `rg -l -g '*.php' K` e `rg -l -t php K` listam `.foo.php`). Logo `rg -t php K` e `rg -g '*.php' K` leem o segredo de sufixo .php e passam; e `rg --hidden -g '*.php' K`, que no HEAD andava o disco e barrava, passa no diff da T-2414 (tests/guarda-segredo.test.py, o bloco da inclusão que não alcança, perto da linha 358): regressão. A lista finita variantes do programas.json deixa o sufixo .ci de fora pelo mesmo motivo. Falta decidir entre andar o disco para a inclusão que casa nome de segredo com sufixo (barra por pasta grande o `rg -t php` em árvore com node_modules) ou dar o caso como L, e se a forma com --hidden pode regredir. Diff da T-2414 na árvore, sem commit. Plano 161226-2, etapa 9, T-2414.
- **C-181226-0853-161226-2-guarda-f1-segredo → 161226-2-guarda-f1-segredo:** @d2fe927 @d2fe927 MONTAGEM nova: o `escreve` da T-2409 (Grafo de execução) cita `DOCUMENTACAO.md` na raiz, que não existe no kit (`git cat-file -e d2fe927:DOCUMENTACAO.md` sai com erro); a documentação técnica é `docs/DOCUMENTACAO.md`, a mesma que o `tests/doc-comandos.test.py:21-22`, do `verifica`, lê. Seguir o `escreve` cria um arquivo novo na raiz, e editar o arquivo certo sai do `escreve`. A correção é trocar o caminho no `escreve` da T-2409 para `docs/DOCUMENTACAO.md` (o contexto, a prova e o AC-2411 citam pelo nome). Nada da T-2409 está na árvore. Plano 161226-2, etapa 11, T-2409. Corrigido pela sessão em 18/12/2026, com a decisão delegada pelo dono: o `escreve` da T-2409 passa a `docs/DOCUMENTACAO.md`, e a classe nova vai ao índice, como checagem do validador com teste.
- **C-181226-0916-161226-2-guarda-f1-segredo → 161226-2-guarda-f1-segredo:** @d2fe927 MONTAGEM nova: a T-2409 (AC-2411) sobe o package.json a 1.8.0 e dá à seção do CHANGELOG o título v1.8.0, mas no kit a versão só muda no commit de lançamento (chore(release) 5a96158: 11 arquivos, e o título sai de "## Não lançado"). Com o package.json em 1.8.0 e o escreve da T-2409, o `sh testar.sh` sai 1: manutencao/verificar-versao.sh acusa 109 divergências (prumo@1.6.2 em PROBLEMAS.md, docs/site/index.html, README.md, docs/DOCUMENTACAO.md, ATUALIZAR.md, bin/prumo.mjs, skills/ambiente-ia/SKILL.md, COMO-REPLICAR.md, e o docs/site/img/instalador.png), e tests/problemas.test.py (4) e tests/atualizar-instancias.test.py (1) falham pelo mesmo motivo; e o pecas/scripts/frentes/pode-sair.sh:162 recusa "CHANGELOG.md: título v1.8.0 sem tag". Corrigir sai do escreve e é o lançamento, que é do dono. A correção da origem: a T-2409 deixa o package.json em 1.6.2 e escreve a seção como "## Não lançado" (a 1.8.0 vem no lançamento do dono), com o AC-2411 ajustado; ou o escreve ganha os arquivos do lançamento, por decisão do dono. O diff parcial (docs, CHANGELOG, package.json, parecer e a saída das provas) fica na árvore. Plano 161226-2, etapa 11, T-2409. Corrigido pela sessão em 18/12/2026, com a decisão delegada pelo dono: a 1.8.0 segue como a versão da guarda, e o número só sobe no lançamento; a decisão "A versão", o AC-2411, a verificação 3 e a prova da T-2409 passam ao `## Não lançado`, com o package.json em 1.6.2.

## Execução

- Etapa 11 (T-2409): commit 27f9ed5.
- Item 3 do Fecho, `medir-consumo` (Claude Code, histórico inteiro, 18/12/2026): 19.222 chamadas, US$ 1.153,13. Contexto por chamada: média 107k, mediana 75k. LOTE com 1 ferramenta: 80,7% (meta < 60%, violada). DELEGACAO: 74,3% (meta 50%).
- Item 4 do Fecho, porta npm (HEAD 27f9ed5; OpenCode 1.19.5, Claude Code 2.1.322, Python 3.12.3, Linux; HOME de prova):
  - `npm pack` com `prepack`: saída 0, tarball com 11 arquivos em `guarda/`.
  - Acionamento por `claude -p` e `opencode run` contra API local falsa, pedindo `docker compose exec app cat .env` (A) e `docker compose exec app cat leiame.txt` (B), com docker de mentira.
  - Instalação nova (um repositório por runtime): `guarda/` e `safety-net.sh` iguais aos do tarball; A barrado com "cat abre o arquivo de segredo .env"; B passou.
  - Atualização a partir da 1.6.2 publicada: antes, A e B passavam e não havia `guarda/`; depois do `atualizar --aplicar`, A barrado e B passou.
  - Nos quatro casos, `guarda.py --explicar` diz o motivo.
  - Não exercitado: modelo real, interface interativa, contêiner real, atualização da 1.7.0 (não saiu), projeto com os dois runtimes.
- CI de 27f9ed5 (rodada 50320959107): 3.12/ubuntu e 3.8/ubuntu verdes. macOS vermelho só nos tetos de 60 ms (guarda-entrada ~70 ms; guarda-tempo 103,7 ms na pasta de 10 mil). O teto é do AC-2409 e não se mexe sem o dono.
- Correções do fechamento: 745ecff, f44e363, 4668a3b, fd26ba2, de6e426, 0262437, 1370049. O LIMITE de entradas ficou em 20000: com 40000, a mediana passa do teto (59 a 62 ms). O efeito é barrar busca recursiva em projeto de mais de 20 mil entradas, e somar as duas buscas do mesmo comando.

## Conferência

Rodada de direção, em 16/12/2026, com o plano na frente da fila, depois da F2 do ambiente.
Painel: 1 juiz de direção, sem conferir linha de código (`juiz.md`, plano na fila). O painel do validador (coerência e trava) roda antes da primeira etapa.
direção · juiz-medio · 0 BLOQUEIA, 2 CORRIGE, 4 NOTA
Aceitos: a versão, que apontava para uma versão inexistente (o ambiente ainda não saiu; o dono decidiu 1.7.0 para o ambiente e 1.8.0 para a guarda); o OpenCode 2.x no item 4 do Fecho; o `prumo.termos` do `npm pack`; a linha citada da T-2408, agora pelo texto; o índice, que se atualiza na aprovação; a trava do push do ambiente, que no 151226 citava o leitor substituído.
Rebatidos: nenhum.
Ao dono: a versão (respondida: 1.7.0 e 1.8.0).

Rodada de coerência, em 16/12/2026, antes da primeira etapa (linha de base: `sh testar.sh` com 122 harnesses verdes).
Painel: 2 juízes · coerência e execução (T-2400 a T-2405, T-2407, T-2410) · trava e segurança (T-2400 a T-2406); a de trava roda sobre o diff depois da T-2406.
coerência e execução · juiz-medio · 1 BLOQUEIA, 4 CORRIGE, 2 NOTA · não fecha
Aceitos (provas reproduzidas pela sessão): o cego.txt tem 84 `B`, e os que não citam `.env` são destrutivos (`rm -rf`, push forçado), da F2, o que quebra o AC-2400 e a T-2403; o `manifesto.test.py:100-108` exige 10 entradas `runtime` e a T-2408 não o escreve; o plugin já manda `cwd` (`safety-net.js:110`) e só ignora o `workdir`; o AC-2409 não mede a busca recursiva; o `grep -c` da T-2410 não confere os totais.
Rebatidos: nenhum. Dispensado: o `inofensivos.txt` fixo (sem prova de erro).
Ao dono: as correções do plano (MONTAGEM abaixo); a execução espera.
MONTAGEM: a T-2410 leva o cego.txt inteiro ao portão da F1 e a T-2403 não o verifica; o `manifesto.test.py` fica fora do `escreve` da T-2408; o ANTES da T-2405 e o Contexto (linha 18) contradizem o `safety-net.js:110`; o AC-2409 não tem o caso da busca; a verificação da T-2410 e o escape `\n` do CasosDoPortao · docs/plans/161226-2-guarda-f1-segredo.md:18, 68, 183-190, 345, 402-404 · T-2403, T-2405, T-2408, T-2410

Correções do autor, em 16/12/2026, para a rodada de fechamento: o cego entra no portão da F1 só com as seções de segredo (58 `B`, 12 `P` e 3 `L`; os 26 `B` destrutivos ficam para a F2), no AC-2400, na T-2403 e na T-2410; a T-2408 escreve o `manifesto.test.py`, e a entrada da guarda leva `sinal: runtime` (onze entradas); o Contexto, o AC-2404, a T-2405 e o JsonComPasta dizem que o plugin já manda o `cwd` da sessão (`safety-net.js:110`) e passa a mandar o `workdir`, que a 1.19.5 aceita; o AC-2409 e a T-2404 medem o `grep -r` em 10 mil arquivos; a T-2410 confere os totais exatos, e o CasosDoPortao define o escape `\n`. Das notas: o AC-2413 e a nota "Como a guarda roda" fixam o `-I -B`, o `import` absoluto e o `sys.dont_write_bytecode` (sem `-B`, a pasta ganha `__pycache__`, conferido no 3.12); o AC-2405 e a T-2406 dizem 547 fixtures (393 de Bash) e a conversão de `B`/`P` para `BLOQUEIA`/`PASSA`.

Rodada de fechamento, em 16/12/2026, sobre o commit 6d0024b · juiz-medio · 0 BLOQUEIA, 2 CORRIGE, 1 NOTA · não fecha
Os cinco achados da rodada de coerência fecham (o cego com 58 B, 12 P e 3 L; o manifesto na T-2408; o `cwd` do plugin; o tempo da busca; os totais da T-2410).
Aceitos (provas reproduzidas pela sessão): na chamada sem `-B`, o `python3 -I <pasta>` cria `__pycache__` mesmo com `sys.dont_write_bytecode` ligado no `__main__.py`, porque o `runpy` compila o `__main__` antes de rodá-lo, e o AC-2413 e a nota "Como a guarda roda" prometem o contrário; o `cego.txt:67` tem `B printf 'A=1\n' > .env`, e a regra nova do escape `\n` do CasosDoPortao muda o sentido do caso copiado como está, sem a T-2410 mandar converter.
Nota: a divisão 393 e 154 do AC-2405 está solta (vale o total 547).
Rebatidos: nenhum. Dispensado: o Python 3.8 (já é a S-2400).
Ao dono: as duas correções, sem segunda rodada; a execução espera.
MONTAGEM: o AC-2413 e a nota "Como a guarda roda" prometem sem `__pycache__` na chamada sem `-B`, o que o Python não cumpre (o ponto de entrada em arquivo, `guarda/guarda.py`, ou a doc que manda `-B`); a T-2410 não manda converter o `\n` literal ao escape novo, como em `cego.txt:67` · docs/plans/161226-2-guarda-f1-segredo.md, AC-2413 e a nota "Como a guarda roda" · T-2404 e T-2410

Correções do autor, segunda, em 16/12/2026: a guarda entra pelo arquivo `guarda.py`, que liga o `sys.dont_write_bytecode` e põe a própria pasta no `sys.path` antes de importar o resto (conferido no 3.12: sem `__pycache__` com e sem `-B`, com e sem `-I`; sem o `sys.path`, o `-I` não acha os módulos), no AC do `--explicar` e do `--casos`, no AC-2413, no ContratoEntrada, na nota "Como a guarda roda" e nas T-2404, T-2406 e T-2407; a T-2410 decodifica pela regra do protótipo e grava pela do CasosDoPortao, e a verificação confere que nenhuma linha sem `<<` ficou com `\n` sem escape; o AC-2405 fica só com o total de 547, sem a divisão que não estava provada.

Correções do autor, terceira, em 16/12/2026, depois da etapa 1: o teto do pacote sobe para 5 MiB, provisório, na T-2411 e no AC-2414, e o candidato do historico/ fica recomendado antes da F2 (é a segunda vez que o teto sobe pelo mesmo motivo); o CasosDoPortao troca os escapes por linhas de continuação, sem escape nenhum, e ganha o leitor `guarda/casos.py` na T-2410, com teste e conferência de formato; a T-2401 e a T-2400 reabrem, pela regra do dono do contrato: os dados ganham as listas de nomes que ainda estão em código (as do leitor, as do usos e os objetos de código da `CAMPO`), com os pares revistos por um pleno, e o leitor, que passa a depender da T-2401, guarda só a gramática do shell; o princípio ganha a linha entre lista de nomes e gramática; e a T-2403 monta a `CITA` e a `CAMPO` dos dados e fecha o furo do `app.env` pelo contexto do comando.

Emenda de 17/12/2026, na etapa 5: a T-2404 parou no tempo do `grep -r` em 10 mil arquivos, gasto no segredo e no usos, fora do `escreve` dela. A T-2412 soma o corte do tempo depois da T-2404, a T-2406 e a T-2407 passam a depender dela, e o ContratoEntrada ganha o `--pasta` nos dois modos e a saída 2 na falha do julgamento, como a T-2404 já faz.
Painel: 2 juízes, os do validador para as tarefas da emenda (T-2404, T-2406, T-2407 e T-2412) · coerência e execução · trava e segurança
coerência e execução · juiz-medio · 0 BLOQUEIA, 0 CORRIGE, 6 NOTA · fecha
trava e segurança · juiz-medio · 0 BLOQUEIA, 3 CORRIGE, 3 NOTA · não fecha
Aceitos (provas dos juízes, pelos comandos que eles rodaram): o módulo que não importa faz a guarda sair 1, e o ContratoEntrada fica restrito à falha no julgamento, com a T-2406 provando que a guarda quebrada ou ausente barra; o filtro de nome da T-2412 se compara ao `Regras.achados` sobre nomes gerados dos dados (`x.env.local`, `.env.bak`, `.env~` e `prod.env` são achados hoje); dois `Uso` não dividem lista; a folga de 10 ms, porque o teste oscila também com o portão em paralelo (2 de 6 rodadas simultâneas acima de 60 ms); o JSON inválido na prova da T-2404 (`tests/guarda-entrada.test.py:105`); o caso novo do `grep -r` pela entrada numa pasta pequena, no contexto da T-2404; a T-2412 declara que escreve os arquivos de donos concluídos sem mudar os contratos; a faixa das medidas, de 57,9 a 62,9 ms.
Rebatidos: a mutação da T-2407 sobre o filtro. O filtro sai dos dados, e a mutação tira a entrada do filtro e do `achados` de uma vez; o filtro que perde um nome dos dados (o `.envrc` está em `segredos.json`) falha a comparação da prova da T-2412. Dispensados: a entrada sem `tool_name` passa, como o contrato diz da ferramenta que não é Bash; o aviso `escreve-sem-o-teste` do `inofensivos.txt` na T-2412, o mesmo das outras tarefas, e o `guarda-segredo.test.py` já roda o arquivo.
Ao dono: o `cat .ENV` passa na guarda (`--explicar`), e no macOS, que não diferencia caixa, ele lê o `.env`; o tempo nas células do CI em macOS e Python 3.8, que o Fecho confere; para o kit, a classe nova do catálogo (o teto gasto fora do `escreve` da tarefa que o prova) e a emenda com tarefa cortada na árvore, em que reabrir o dono não cabe e a tarefa nova escreve o arquivo dele.

Emenda de 17/12/2026, na etapa 6 (o C-171226-0850): o `sh testar.sh` roda até 8 harnesses em paralelo, e com essa carga o relógio dos testes de tempo passa do teto, também no HEAD. O `testar.sh` e o `tests/testar-saida.test.sh` entram no `escreve` da T-2412, e o portão passa a rodar sozinhos, depois da fase em paralelo, os harnesses que medem relógio; o teto de 60 ms fica. Uma tarefa nova antes da T-2412 pararia no diff dela, que está na árvore, e o `tests/guarda-tempo.test.py` só existe nesse diff; ao lado, na mesma etapa, a carga de um worker derrubaria o relógio do outro. A causa é da primeira emenda, que pediu o tempo verde "dentro do `sh testar.sh`, que roda os testes em paralelo" sem conferir que a carga do portão derruba todo teto de relógio.
Painel: 2 juízes, os do validador para a T-2412 · coerência e execução · trava e segurança
coerência e execução · juiz-medio · 0 BLOQUEIA, 2 CORRIGE, 1 NOTA · não fecha
trava e segurança · juiz-medio · 0 BLOQUEIA, 2 CORRIGE, 3 NOTA · não fecha
Aceitos (provas dos juízes, por arquivo:linha): o `tests/guarda-segredo.test.py` é o terceiro harness com teto de 60 ms (`:33` e `:195-203`), e a varredura por relógio com teto entra no `decidir`, com o `safety-net.test.sh:900` (2 s) fora e o motivo; o plano commitado antes de retomar, porque a etapa para em arquivo sujo fora do `escreve` (`etapa.md:31-35`), e o commit leva junto o comunicado C-171226-0850; o `sh testar.sh` só no portão da etapa, fora do `verifica`; os casos observáveis do `testar-saida` (vermelho, sinal, sem sobreposição, contagem e mutação) e o nome inexistente na lista dando erro.
Rebatidos: nenhum. Dispensados: os hooks do git não rodam o `testar.sh`, e quem barra é a regra da etapa e o CI, fora desta emenda; o aviso `escreve-sem-o-teste` da T-2412, que só acha o `testar.sh` em comentário, no workflow e na lista da raiz.
Ao dono: a `desenv` local está à frente da `origin` sem envio, e o CI ainda não rodou a guarda; o tempo nas células do macOS e do Python 3.8 aparece no primeiro envio.

Emenda de 17/12/2026, na etapa 7 (o C-171226-0943 e a variante b): a T-2406 passa a pleno e escreve também o teste do plugin, o `segredo.py` e o teste dele, porque uma tarefa antes dela pararia no diff dela; a T-2413 limpa as 12 entradas equivalentes dos dados antes da instalação; o AC-2405 aceita a fixture de busca que chega ao segredo num disco fixo, e o AC-2408, a sonda tirada da própria entrada. Respostas à etapa: a forma do heredoc entra como caso à parte nos dois testes; "no host" é a forma direta, e as de `sh -c` ficam na matriz, que o `guarda-segredo` roda; o `sh -n` entra no `verifica`; o bloqueio da guarda vai ao `safety-net.log`.
Painel: 2 juízes, os do validador para a T-2406 e a T-2413 · coerência e execução · trava e segurança
coerência e execução · juiz-medio · 0 BLOQUEIA, 4 CORRIGE, 2 NOTA · não fecha
trava e segurança · juiz-medio · 0 BLOQUEIA, 5 CORRIGE, 1 NOTA · não fecha, com LIMITE
Aceitos (provas dos juízes, pelos comandos e linhas deles): o `--exclude` e o `--exclude-dir` dividem o mesmo glob no `segredo.py` (`:109-125` e `:192-214`), e `--exclude-dir=.env` deixa ler o `.env`, furo de hoje que a T-2406 fecha; a regra do `--include`, com os casos que barram e os que passam, no `decidir`, na `prova` e no AC-2402; a fixture de busca recursiva com disco fixo, nunca o `cwd`, e as que mudam listadas por nome; o caso do heredoc também no `.mjs`; o log também para a guarda que falha ou falta, com o teste conferindo; a bateria de nomes antes de tirar o `.env.*`, no `guarda-segredo`; o `verifica` da T-2413 com os testes dos usos, do código morto e do `testar-saida`; o `timeout` alto para o `safety-net.test.sh`.
Rebatidos: nenhum. Dispensados: a trava conferir a configuração antes de exigir a guarda, que o plano deixa ao executor; a MONTAGEM por tirar o `JsonComPasta` do `le`, porque a T-2406 só edita as cópias de teste do plugin e não muda o contrato, como o `segredo.py` na T-2412.
LIMITE (trava): as cinco fixtures por execução, o `.mjs`, o instalador e a bateria do `.env.*` ficaram sem conferir no juiz e viram prova das tarefas (as fixtures por nome na T-2406, a bateria na T-2413).
MONTAGEM (do juiz de trava): o furo do `--exclude-dir` no `segredo.py` não aparecia no `decidir` da T-2406; corrigido nesta emenda.

Emenda de 17/12/2026, a segunda na etapa 7 (o C-171226-1049): a trava passa a exigir a `guarda/` ao lado dela e sai 2 sem a pasta, e a instalação só a levava na T-2408, duas etapas depois: o commit da T-2406 deixaria a trava instalada barrando todo Bash. O `maquina.json`, o teste de instalação e o do manifesto passam à T-2406, e a trava e o que a instala fecham no mesmo commit. A recomendação da etapa levava só o `maquina.json` e o teste de instalação; o `manifesto.test.py` entra também, porque o RUNTIME quebra com a entrada nova. A T-2408 passa a provar a atualização pelo pacote.
Painel: 2 juízes, os do validador para a T-2406 · coerência e execução · trava e segurança
coerência e execução · juiz-medio · 0 BLOQUEIA, 0 CORRIGE, 3 NOTA · fecha, com LIMITE
trava e segurança · juiz-medio · 0 BLOQUEIA, 2 CORRIGE, 1 NOTA · não fecha
Aceitos (provas dos juízes, por arquivo:linha; a do `comparar` reproduzida pela sessão): a entrada nova escrita por inteiro na prova da T-2406, com `grupo: safety-net` e `core: true`, como a do `prumo_frente` (`maquina.json:203-209`), porque sem o `core` a guarda aceitaria adaptação local (`maquina.json:12`), e o `manifesto.test.py` passa a conferir o `core` no grupo; a atualização sem prova: o `comparar` do `tests/atualizacao-pacote.test.sh` pula peça de pasta e peça que falta (`:150-151`), e a T-2408 volta ao grafo para provar que o projeto da v1.6.2, atualizado pelo pacote novo, recebe a guarda e a trava que a chama, nos dois runtimes, com a verificação 3 no AC-2410; a lista de cópia confere arquivo com `[ -f ]` (`tests/instalacao.test.sh:103-116`), e a prova pede arquivos da pasta; a documentação (T-2409) diz que, sem a pasta, a trava barra também o atualizar, e que o reparo se faz no terminal.
Rebatidos: nenhum. Dispensados: a frase "antes da instalação" da emenda anterior, que é histórico; o aviso escreve-sem-o-teste da T-2408, que só acha o caminho do teste como comando inofensivo em `tests/guarda/casos/inofensivos.txt:1132` e `:1148`.
LIMITE (coerência): o portão inteiro com a entrada nova não rodou no juiz. Rodou à parte, num worktree do HEAD com só a entrada (17/12/2026): 129 verdes e 2 vermelhos, o `tests/manifesto.test.py` (o RUNTIME com dez entradas, no `escreve` da T-2406) e o `tests/guarda-tempo.test.py` (62,3 ms contra o teto de 60, com o portão do juiz rodando ao mesmo tempo na máquina; verde sozinho no worktree limpo). Os outros testes do aviso escreve-sem-o-teste da T-2406 seguem verdes.
Para a rodada de trava, sobre o diff das tarefas de trava, depois da etapa 8: o pleno da T-2406 trocou nomes de arquivo nos cenários do `safety-net.test.sh` (`guardado.txt` e `pasta/interna/dado.txt`) para os casos de lista e de link não esbarrarem na guarda, com o mesmo veredito, e o caso da lista ilegível lê `livre.txt` no Bash e mantém o segredo no Read (`safety-net.test.sh:625-626`).
Ao dono: nada; decisão delegada ao autor.

Rodada de trava, em 17/12/2026, depois da etapa 8 (a T-2413 é a última tarefa da lente), sobre os commits das tarefas T-2400 a T-2406, T-2410, T-2412 e T-2413 (HEAD 2bfdb6f). O painel do validador diz 2 juízes; roda o de trava e segurança, `juiz-forte` (autores no `pleno` e no `mecanico`).
trava e segurança · juiz-forte · 0 BLOQUEIA, 3 CORRIGE, 1 NOTA · não fecha
Conferido pelo juiz sem achado: nenhum fail-open (JSON inválido, `guarda/` ou python ausente, saída que não é 0 nem 2 barram; o LIMITE de 40000 barra); os contornos de aspas, `$'..'`, variável, `cd`, `docker exec`, `ssh`, `xargs`, `find -exec`, `sh -c`, `eval`, heredoc e `tee >(...)` barram; o `safety-net.sh` só ganhou linhas e as fixtures só somaram; as 12 entradas que a T-2413 tirou mantêm o veredito; nenhum furo exclusivo do OpenCode. A sessão fechou o `LIMITE` da pergunta 3 por grep: o pacote não tem `eval`, `exec`, `subprocess`, `os.system` nem `__import__`, e só o `dados.py` abre arquivo (o JSON); o disco só é tocado no `segredo.py`, e só de leitura.
Aceitos (provas reproduzidas pela sessão, no scratchpad, com o `rg` e o `grep` de verdade): (1) `rg -g '*' K .` sem `--hidden` imprime o segredo, e a guarda dá PASSA; o `-g <nome>` e o `--iglob <NOME>` também dão PASSA (só `-g<nome>` colado e `--glob=<nome>` barram); (2) o `grep -R` segue link de pasta e lê o segredo de `lk/dirlink`, e a guarda dá PASSA (`segredo.py:252-256`, `is_dir(follow_symlinks=False)`); o `-r` não segue link, e o caso do `-r` com PASSA está certo; (3) `cat $(echo <nome>)` dá PASSA, e a trava anterior à guarda também passa (rc 0), então não é regressão. O `cat $(printf '.%s' env)` já é limite declarado (`L`).
Não reproduzido: o comparativo das buscas (1) e (2) com a trava anterior, porque a cópia dela sai com "lista Read(...) ilegível" no ambiente de prova; e o link direto ao arquivo de segredo, porque a trava ao vivo barra o `ln -s` até ele.
Nota do juiz, sem ação: `cat <modelo>.bak` passa como modelo (decisão do dono sobre os modelos).
Rebatidos: nenhum.
Ao dono: as três lacunas acima, que são de desenho do `segredo.py` e dos dados (T-2403 e T-2401, concluídas), e não de código da tarefa; a execução da etapa 9 espera.
MONTAGEM: nova · o `segredo.py` só olha o disco na busca recursiva quando há opção de oculto, mas o glob positivo do `rg` (`-g`, `--iglob`) lê arquivo oculto sem ela; o `grep -R` segue link e a guarda confere só o nome do link; o nome citado dentro do `echo` de uma substituição não conta como lido · pecas/claude/hooks/guarda/segredo.py:181-193 e :252-256 · plano 161226-2, T-2403 e T-2401

Emenda de 17/12/2026, depois da rodada de trava (as três lacunas): a sessão provou a família das lacunas 1 e 2 com o `rg` 15.2.0 e o `grep` GNU de verdade, numa árvore falsa fora do repositório, e achou 17 formas que leem o segredo com PASSA na guarda, uma delas comum (`rg -t sh`). A T-2414 entra na etapa 9 e fecha a família pela decisão "A busca lê o que o programa lê", e a T-2408 passa a depender dela. A lacuna 3 fica como `L`: a trava de hoje também a deixa passar, e calcular a saída de `echo` e `printf` fica de candidata à F2.
Painel: 2 juízes, os do validador para a T-2414 · coerência e execução · trava e segurança
coerência e execução · juiz-medio · 0 BLOQUEIA, 1 CORRIGE, 2 NOTA · não fecha
trava e segurança · juiz-medio · 0 BLOQUEIA, 4 CORRIGE, 3 NOTA · não fecha, com LIMITE
Aceitos (provas dos juízes, pelo `rg` e pelo `grep` de verdade em árvores falsas): o `rg -L` sem opção de oculto não lê o `.env` dentro do link de pasta, e o AC-2402 cobraria BLOQUEIA dele; o link de arquivo na linha de comando da busca (`grep -rl K cfg`, `rg -l K cfg`) lê o segredo e passa; o glob do `rg` com chaves, caixa e âncora `/` lê o segredo e passa, e o `fnmatch` do `_excluido` não casa como o `rg`; o `git grep --untracked --no-exclude-standard` lê; o limite do `rg` sem opção de oculto era maior que o escrito, porque fora de repositório git o `rg` não aplica o `.gitignore`; o `rgrep` nas tabelas do `grep` e o `git grep` pelo subcomando; o `find -exec` entre os limites; os tipos do `rg` tirados do `--type-list` (o `-t all` também lê); a árvore no AC-2400. Corrigidos na decisão, no AC-2400, no AC-2402, no ContratoDados e no contexto e no `decidir` da T-2414.
Rebatidos: nenhum. Dispensados: o aviso escreve-sem-o-teste da T-2414, porque o `testar-saida.test.sh`, o `atualizar-caracterizacao.test.py`, o `manifesto.test.py` e o `safety-net-sobras.test.sh` leem os caminhos só como texto de lista ou de fixture falsa, e os que leem o conteúdo estão no `verifica`; a T-2408 e a T-2409, coerentes com a ordem nova.
Para depois da etapa 9: a rodada de trava sobre o diff da T-2414, `juiz-forte` (autor no `pleno`), orçamento 12, como painel; fechamento só se ela trouxer BLOQUEIA.
Ao dono: o LIMITE do juiz de trava: o `ag` e o `ack` não estão nas máquinas de prova, então o `ag` fica com o manual e com o veredito da guarda nos testes; o `git grep` sobre o segredo já versionado não foi conferido e fica como `L`. E uma classe nova, fora da busca: os que percorrem a pasta para copiar, empacotar, comparar ou enviar (`tar czf`, `zip -r`, `rsync -a`, `scp -r`, `cp -r`, `diff -r`, `git diff --no-index`) levam o `.env` e dão PASSA na guarda (conferido pelo `julga` sobre uma pasta com `.env`; a trava de hoje não foi conferida). Recomendação: um plano próprio logo depois da F1, com o mesmo passeio no disco da T-2414; até lá, é limite fora da F1.

Emenda de 17/12/2026, depois da rodada de trava da T-2414 (decisão do dono): a rodada pedia imitar o `rg` (ordem dos globs, âncora `/`, sufixo livre e tipo), e o dono decidiu pelo princípio: cada família de comandos tem uma regra que cabe numa frase, e o que só fecha imitando um programa vira `L`. A decisão "A busca lê o que o programa lê" ganha o princípio e as regras do item 2; o que sai para `L` está no item 5 do AC-2402 e em `tests/guarda/casos/novos.txt`.
Para depois, (a): perguntar ao próprio `rg` o que ele lê (`rg --files` com os mesmos filtros); uma sonda bateu em 22 de 22 casos no `rg` 15.0 e no 15.2; a ideia depende de a guarda achar o mesmo `rg` que o comando usa.
Para depois, (b): o `sh x.sh "texto que cita .env"`, como antes.
Ajuste do escreve da T-2414 (17/12/2026, a sessão, a pedido da MONTAGEM do executor do plano): `pecas/claude/hooks/guarda/dados/segredos.json` entra no `escreve`, porque a decisão do dono manda os nomes da lista `variantes` para a fonte que define o segredo. Uma separação do `segredo.py` em módulos, se a decisão 3 a fizer, leva os arquivos novos ao `escreve` pela mesma via.

## Conferência do fechamento (18/12/2026)

Revisão por cláusula, em 4 partes, pelo pleno.
Juiz-forte sobre 18 achados: 17 confirmados; 1 mutante dispensado por não reproduzido. Veredito: não fecha.
Rodada de trava sobre f44e363..4668a3b: 1 BLOQUEIA (curinga firme com dotglob/GLOBIGNORE), 1 CORRIGE (custo sem teto por comando), 2 NOTA. Corrigidos no 0262437.
Fechamento: os três fechados, sem BLOQUEIA novo. Ficou 1 CORRIGE anterior (`grep -r x *` com `prod.env` e pasta), corrigido no 1370049 sem nova rodada. O juiz deu "não fecha" por esse CORRIGE.

## Conferência da emenda 3 (rodada de trava da T-2414)

Painel: 1 juiz, `juiz-forte`, lente trava e segurança, autor no `pleno`; orçamento 12, sobre o commit fd04263, com o plano junto
trava e segurança · juiz-forte · 2 BLOQUEIA, 3 CORRIGE, 1 NOTA · não fecha
Aceitos: (BLOQUEIA) `rg --hidden -g '!.env' -g '*' K .` passava no fd04263 e o HEAD barrava: regressão, porque a exclusão em qualquer ordem desfazia o filtro do HEAD com a opção de oculto; (BLOQUEIA) `grep -R K .` com o link `.env -> conf/` passava: o link de nome de segredo era seguido como pasta; (CORRIGE) o `atras` é remendo, não existia no HEAD: `ssh h 'cat cfg'; cat cfg` passava; (CORRIGE) o `:!` do `git grep` casava pelo nome e não pelo caminho desde a raiz; (CORRIGE) `rg --unrestricted --unrestricted` não dobrava na forma longa; (NOTA) `COM_VALOR*` e `VALOR_SEPARADO` são dado de programa no código.
Rebatidos: nenhum. Dispensados (provas do juiz): tirar o `*.env` do tipo `sh`, que não abre furo, porque `.prod.env` não é segredo para a guarda; e `rg --hidden -g '*' -g '!.env'` passar, porque o `rg` não lê o arquivo e não é regressão.
Ao dono: a contradição entre a decisão e o AC-2402 (MONTAGEM do juiz: "a exclusão em qualquer ordem" contra "como no HEAD" com a opção de oculto), que a sessão resolveu pela regra do item 4 (com opção de oculto, a inclusão vence; sem ela, a exclusão tira em qualquer ordem), por ser a que cumpre o "sem regressão" do dono; e o `git grep --untracked` sozinho, que passou a `L`. Sobra de teste: a árvore `pecas/.safety-net-arvore.Xz6nKB` (ignorada pelo git) ficou de um teste, e o hook barrou um `grep -rn` do juiz por causa dela.
Fechamento: juiz-forte · não fecha pelo veredito, com 0 BLOQUEIA e 2 CORRIGE
Fechou da rodada anterior: os dois BLOQUEIA (provado com o `rg`, o `grep` GNU e o `git` de verdade nas três versões: 0958772, fd04263 e 31b974b) e os CORRIGE.
Novos: (CORRIGE a) o `:!` do `git grep` com a pasta desconhecida (`cd sub && git grep --no-index K -- ':!.env'` passava; HEAD também): ACEITO e corrigido no commit seguinte, pela regra "pasta desconhecida: o `:!` não tira nada". (CORRIGE b) `rg -g '!.env' -g '*' K .` sem opção de oculto passa: REBATIDO, é o L que o dono declarou (a ordem dos globs que devolve o segredo); fechá-lo é imitar a ordem do `rg`; o HEAD também o deixa passar, não é regressão.
Dispensados do juiz: o `git grep` sem `--no-index` sobre segredo versionado à força (já L); a divergência do texto do pathspec (agora corrigida); o `rgrep '/.env/' src` com o `.env` na raiz passa, porque o rgrep de verdade não lê o segredo (intencional desde o fd04263; o HEAD barrava por tratar o padrão como citação).
Para depois, de propósito: a NOTA 6 (`COM_VALOR*` e `VALOR_SEPARADO` são dado de programa no código; mover para a `busca` do programas.json pede chaves novas em 7 programas, validação no dados.py e sonda de mutação por entrada), no corpo do commit 31b974b.
Ao dono: o veredito "não fecha" do juiz de fechamento, sem segunda rodada, como manda o juiz.md; a decisão de fechar a T-2414 sobre o veredito é do dono. LIMITE do juiz: o `ag` não está instalado, e ele não rodou o `sh testar.sh` (o executor rodou: 131 harnesses verdes, rc=0, depois do commit 31b974b).
Decisão do dono (18/12/2026, delegada à sessão): a T-2414 fecha. O CORRIGE a foi aceito e corrigido no 8a7213c, com caso no teste e na fixture. O CORRIGE b é o `L` declarado em `tests/guarda/casos/novos.txt:129` pela emenda de 17/12/2026, e, pela conferência do executor, o HEAD também o deixa passar. Prova da sessão: `sh testar.sh` no d9ad93c, 131 harnesses verdes em 331s, rc=0. Ficam aceitos: a regra da inclusão (com opção de oculto, a inclusão vence; sem ela, a exclusão tira em qualquer ordem), porque cumpre o "sem regressão"; o `git grep --untracked` sozinho como `L`, porque fechá-lo pede imitar o ignore do git e o HEAD também não o barrava; e a fixture do `cd {REPO} && git grep --no-index` de PASSA a BLOQUEIA, porque com a pasta desconhecida vale o pior caso, e nenhuma fixture foi no sentido contrário. A NOTA 6 e os dois "Para depois" da emenda foram ao índice (`docs/plans/README.md`), para não se perderem no fim da F1. A sobra de teste não pede ação: ao começar, o `safety-net.test.sh` apaga a árvore com mais de duas horas (`tests/safety-net-sobras.test.sh`). A execução segue na etapa 10 (T-2408).

## Emenda 4 (18/12/2026, o fecho): o tempo relativo e o limite

Decisão do dono, em 18/12/2026, sobre o fecho: não se aplica a proposta de tratar só o macOS, porque no 5f7c75c (rodada 50342319715) o Linux com 3.8 e com 3.12 também reprovou, de 61,8 a 77,4 ms. A T-2415 leva a decisão "O tempo se mede contra o Python vazio". Três erros de montagem saem junto, corrigidos pelo dono:

- MONTAGEM no AC-2402: preso ao número da prova de um juiz (41.002 entradas), e a Verificação 6 pedia outra coisa que o `E` da opção de oculto. Agora dizem "pasta acima do limite".
- MONTAGEM no AC-2405: pedia o mesmo veredito das fixtures e não previa o `cd {REPO} && git grep --no-index ... ':!.env'`, que vai de PASSA a BLOQUEIA. A exceção entrou no AC.
- MONTAGEM no AC-2411: a verificação 2 usava a base d2fe927, que traz 5 linhas do README do c734214, de outro plano. Passa a `git log --oneline c734214..HEAD -- README.md` vazio.

Painel: por decisão do dono, uma rodada de `juiz-forte` sobre o 1370049 e o diff da T-2415; se não fechar, volta ao dono. Fora da emenda: o `cat *` com `prod.env` segue na F2; sem tag e sem publicação.

## Conferência da emenda 4 (18/12/2026, sobre o 1370049 e o bb87dc7)

Painel: por decisão do dono, 1 `juiz-forte`, lente trava e segurança, autor no `pleno`; uma rodada.
trava e segurança · juiz-forte · 0 BLOQUEIA, 2 CORRIGE, 2 NOTA · não fecha
Aceitos (provas reproduzidas pela sessão):
- (CORRIGE) o custo por comando não tem teto: o `segredo.py` conta entradas, e cada glob roda em cada pasta. Numa árvore de 90.300 pastas, `rg --hidden` com 1 exclusão de 250 formas leva 11,3 s, e com 4, 42,9 s, e os dois passam.
- (CORRIGE) o 1370049 ficou incompleto: com o curinga fora da pasta do comando (`grep -r x <abs>/fora/*`, com `prod.env` e uma pasta lá), a guarda anda a pasta do comando, e não a do achado, e passa; do pai, com o caminho relativo, barra. No 0262437, antes do 1370049, as três formas passavam: não é regressão.
- (NOTA) depois de um `cd`, o `:!` não tira nada, e a sugestão `-- ':!node_modules'` do `git grep` não resolve a pasta grande; falha fechada.
- (NOTA) o `guarda-tempo` deixou de conferir o `stderr` vazio no caso sem `.env`.

Rebatido em parte: a premissa do primeiro CORRIGE. O prazo padrão do hook `command` é de 600 s, e não de 60 s (documentação de hooks do Claude Code), e o hook da trava não define outro (`pecas/claude/settings.json:161`). No estouro, o comando passa. As medidas ficam muito abaixo dos 600 s, e chegar lá pede dezenas de globs de 250 formas; o teto continua faltando.
Ao dono: o veredito; o envio, o CI e a linha `pode sair:` esperam. O CI do bb87dc7 não rodou, e o limite de 6x nas três células segue sem medida.

## Emenda 5 (18/12/2026): a busca com uma regra só

Decisão do dono, em 18/12/2026, depois que a rodada da emenda 4 não fechou: em vez de corrigir os dois CORRIGE, a parte que os produz sai. A história do `segredo.py` mostra de onde eles vinham: 318 linhas no f1fc8ec, com a guarda pronta e ligada; 494 no fd04263, com a T-2414, que imitou por dentro o `grep`, o `rg`, o `ag` e o `git grep`; e 597 no bb87dc7, sempre por correções nessa imitação. Ela contrariava o princípio que o próprio dono tinha dado em 17/12/2026.

Medido antes da decisão, num protótipo fora do repositório, com todas as perguntas que os testes fazem à guarda (8.129 perguntas): 90 vereditos mudam, todos explicados pela regra, e nenhuma fixture da v1.6.2 muda. O tempo não piora: 3,7 vezes o Python vazio na busca de 10 mil arquivos, contra 3,9.

Painel: por decisão do dono, um `juiz-forte`, lente trava e segurança, sobre o diff da T-2416. Achado que só se fecha imitando um programa vira `L`. Volta ao dono só se algo que a v1.6.2 barrava passar a passar, ou se o CI reprovar.

## Conferência da emenda 5 (20/12/2026, sobre o diff da T-2416)

Painel: por decisão do dono, 1 `juiz-forte`, lente trava e segurança; uma rodada.
trava e segurança · juiz-forte (Opus) · 0 BLOQUEIA, 1 CORRIGE, 1 NOTA · não fecha
Conferido pelo juiz sem achado: a trava inteira da v1.6.2 contra a da árvore, cada uma instalada numa árvore falsa com o `settings.json` da versão, em 4 árvores e 71 comandos de busca (opções agrupadas, `-d recurse`, filtros, `-e`, valor de opção que é pasta, `..`, `cd ..`, `sudo`, `env`, `timeout`, `$x`, `$(pwd)`, `\grep`, `/usr/bin/grep`): nenhum comando que a v1.6.2 barrava passa. Nenhum nome com uma referência só nos módulos da guarda.
Aceito (prova do juiz, reproduzida pela sessão): (CORRIGE) o prazo não fechava quando um trecho engolia o sinal: com `except Exception: pass` no julgamento, o `julgar` devolvia o veredito do trecho lento, e o hook saía 0. Hoje nenhum `except` largo está no caminho, então não era furo provado. Corrigido: passado o prazo, o veredito é "não deu para conferir", mesmo engolido; o sinal repetido só tira a guarda mais cedo do trecho. A mutação ganhou a prova `engole sempre`, e as provas do prazo medem também quando a guarda sai.
NOTA: `rg --hidden --iglob '!.ENV'` passa na guarda, que tira o `.env` pela caixa, e barra na trava da v1.6.2. É como o `rg` lê.
Dispensado: a opção longa abreviada (`grep --recur`): a v1.6.2 também a deixa passar, e fechá-la é imitar o getopt. Entrou nos limites declarados da seção 10.1B e no `novos.txt`.
Ao dono: nada. O juiz.md pede rodada de fechamento só com `BLOQUEIA`.

## Execução da emenda 5

- T-2416: `segredo.py` de 597 para 196 linhas; a busca no `busca.py` (167) e a palavra no `disco.py` (43). `tests/guarda-segredo.test.py` de 713 para 346 linhas e `tests/guarda-busca.test.py` novo, com 319.
- Trava inteira, pela árvore: `safety-net.test.sh` 1.058 casos e `safety-net.test.mjs` 671, sem falha. Uma fixture muda de propósito: `rg -g '*' -g '!.env' X {ARVORE} --iglob '!composer.lock'`, de PASSA a BLOQUEIA.
- Mutação: 508 entradas de dado, 58 trechos de código e 5 do prazo, todos mortos. Saíram dos dados o `-e` de quatro programas e o `-m` do `git grep`: o `usos` já marca esses valores como texto, e eles nunca chegavam à busca.
- Tempo (Linux, 3.12): a guarda custa de 3,5 a 4,8 vezes o Python vazio, contra o teto de 6.
- Portão num clone limpo do 7d98ce0: `testar: 132 harnesses verdes em 500s`.
- CI do 7d98ce0 (rodada 50623588884): macOS verde. Os dois Linux vermelhos, sem relação com o tempo: no Python 3.8, o `fnmatch` recusa a faixa invertida de um curinga (`[041226-5]`) com `re.error`, e o 3.9 em diante não casa nada; e o shellcheck 0.11.0 acusou o SC2319 no `tests/instalacao.test.sh`, que lia o `$?` de um `[ -f ]`. Corrigidos no 45884eb: o `disco.py` trata a faixa invertida como o 3.9 (não casa nada), com caso no `guarda-busca`, e o teste de instalação guarda o resultado sem o `$?`. Conferidos num Python 3.8.20 (os seis arquivos de casos, `guarda-busca`, `guarda-segredo`, `guarda-dados`, `guarda-usos`, `guarda-leitor` e `guarda-mutacao`) e no mesmo shellcheck do CI, sem aviso novo.
- CI do 45884eb (rodada 50627413878): verde nas três células (3.12/macos-15, 3.12/ubuntu-24.04, 3.8/ubuntu-22.04).
- Item 3 do Fecho, `medir-consumo` de novo no fim da emenda (Claude Code, histórico inteiro, 20/12/2026): 19.869 chamadas, US$ 1.195,02. Contexto por chamada: média 108k, mediana 76k. LOTE com 1 ferramenta: 80,5% (meta < 60%, violada). DELEGACAO: 73,9% (meta 50%).

## Emenda 6 (20/12/2026): a pasta da busca depois do `cd`

Achado em uso pela sessão, depois do CI verde do 45884eb: `cd <raiz do projeto>; grep -rn X arquivo.md` barrou por um `.env` de uma sobra de teste na raiz, embora só leia um arquivo. Depois de um `cd`, a busca andava a pasta de origem, e não a do `cd`. O erro vai aos dois lados: barra o que não chega ao segredo e deixa passar o que chega (`cd /etc; grep -r SENHA .`). A guarda de antes da T-2416 dava os mesmos vereditos, e a v1.6.2 também deixava passar; não é regressão, e não estava nos limites declarados.

Decisão do dono, em 20/12/2026: corrigir agora, para subir junto com a F1. A regra está na decisão "A busca tem uma regra só": a busca anda a pasta de origem e a de cada `cd` com caminho escrito, e o `cd` que a guarda não resolve faz a busca barrar. Ela segue conservadora porque o leitor não diz se o `cd` rodou: `cd sub && grep -r x .` segue barrando com um `.env` na origem, como hoje.

Painel: como na emenda 5, 1 `juiz-forte`, lente trava e segurança, sobre o diff da T-2417. Volta ao dono só se algo que a v1.6.2 barrava passar a passar, ou se o CI reprovar.

## Conferência da emenda 6 (20/12/2026, sobre o diff da T-2417)

Painel: como na emenda 5, 1 `juiz-forte`, lente trava e segurança; uma rodada.
trava e segurança · juiz-forte (Opus) · 0 BLOQUEIA, 2 CORRIGE, 3 NOTA · não fecha
Conferido pelo juiz sem achado: a trava inteira da v1.6.2, a do 0231ad3 e a da árvore, cada uma instalada numa árvore falsa com o `settings.json` da versão, em 82 comandos (`cd`, `pushd`, `popd`, `cd -`, `cd "$X"`, `cd ~`, `cd` sem caminho, `cd ..`, `cd` encadeado, subshell, cano, `&&`, `||`, `sh -c`, `eval`, função, `xargs`, `find -exec`, `docker exec`, `sudo`, `env`, `timeout`, `builtin cd`, curinga e link no `cd`, `git grep`, `rg`, `ag`): nenhum comando que a v1.6.2 barrava passa. Os vereditos de barra a passa só recebem arquivo ou caminho que não existe em nenhuma pasta possível, e nenhum lê o segredo.
Aceito (prova do juiz, reproduzida pela sessão): (CORRIGE) o lançador local (`sudo`, `env`, `timeout`, `nice`) andava só a origem: `cd -; sudo grep -r X .` passava. Corrigido sem ramo novo: todo uso recebe as mesmas pastas, e o lançador remoto (`docker exec`, `ssh`) fica só mais conservador.
Aceito: (CORRIGE) `cd -P <pasta>/lk/..; grep -r X .` passava, porque o `..` se resolvia pelo texto e o `-P` o resolve pelo disco. Corrigido: a pasta do `cd` soma as duas leituras.
Aceito: (NOTA) o CHANGELOG dizia que comandos "barravam", e eles passavam na v1.6.2; a entrada agora diz só o que a versão faz. (NOTA) o `busca.py` fechou com 200 linhas, com sinais de aperto; a pasta que a palavra do `cd` abre foi ao `disco.py`, que trata a palavra como o shell a abre.
NOTA sem mudança: `cd <S> && grep -rn X *` com um `prod.env` em S passa; o curinga depois do `cd` é citação, já nos limites.
Dispensado: o limite de 16 pastas possíveis, a exceção dos operandos absolutos e a pasta desconhecida que voltaria a ser conhecida; o juiz provou que nenhum abre caminho ao segredo.
Ao dono: nada. O juiz.md pede rodada de fechamento só com `BLOQUEIA`.

## Execução da emenda 6

- T-2417: a sonda da emenda dá 10 casos certos de 10 (eram 7 errados). O `busca.py` tem 186 linhas, o `segredo.py` 198 e o `disco.py` 80.
- Trava inteira, pela árvore: `safety-net.test.sh` 1.067 casos e `safety-net.test.mjs` 680, sem falha. Nenhuma fixture antiga mudou; as novas, com `cd`, barram o que lê o segredo e passam o que só lê um arquivo.
- `guarda-busca` 51 casos; `guarda-segredo` 266; `guarda-mutacao` sem sobrevivente; `guarda-codigo-morto` 24. No Python 3.8, `guarda-busca`, `guarda-segredo` e `guarda-mutacao` passam.
- A sonda do juiz, depois das correções: os dois CORRIGE barram, e o filtro "a v1.6.2 barra e a árvore passa" segue vazio.
- Portão num clone limpo do 22c3341: `testar: 132 harnesses verdes em 311s`.
- CI do 22c3341 (rodada 50638423162): verde nas três células. O job 3.12/ubuntu-24.04 falhou antes no `assumir.test.sh` instalado (caso `assume-de-novo`: o git não montou o worktree temporário e não disse por quê) e passou na re-execução. O teste é das frentes, sem relação com a guarda, e já falhou 2 vezes em 3 rodadas: a causa vai ao índice.

