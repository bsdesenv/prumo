# Uma trava só, que erra menos e demora menos

> 27/12/2026 · kit `prumo` · arquivo vivo · status: concluído · devs: 1 ·
> Executa a F3 do parecer [161226-guarda-de-comandos](161226-guarda-de-comandos.md), que o dono aprovou em 16/12/2026. O porquê, o estudo e as decisões dele estão lá.
> Lema: a trava antiga sai inteira, e ninguém perde proteção.
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado.

pode sair: sim — é a 1.11.0, sozinha.

## Contexto

Hoje cada comando passa por duas travas. A antiga é um arquivo de shell de 1.619 linhas, com dois programas Python dentro. A nova, a guarda, entrou na frente dela em duas fases: a do segredo, na 1.8.0, e a das regras, na 1.10.0. Falta o que só a antiga faz: os arquivos intocáveis do `deny`, a cópia do próprio kit e a mensagem de commit neutra.

As duas leem o comando cada uma do seu jeito, e as travas dos subagentes têm outros dois leitores. São seis ao todo. O que um deles acerta não corrige o que o outro erra, e o assistente é barrado por texto que só cita um comando.

A régua, do dono, em 26/12/2026: a trava impede a catástrofe, que é o que um assistente faria sem querer, num dia comum, e não teria volta. O que só acontece de propósito, ou de um jeito raro, vira limite escrito, e não código.

Medido em 27/12/2026 com a 1.10.0 e com o protótipo. Os comandos entram como texto, e nenhum é executado:

| O que | Na 1.10.0 | Com o protótipo |
|---|---|---|
| 12.000 comandos que o assistente já rodou de verdade no kit | barra 764 | barra 485: 286 a menos e 7 a mais |
| Gravar no `.env` por um grupo de comandos, um laço, um `if` ou sem comando nenhum, em 6 jeitos | passam os 6 | barra os 6 |
| Testar a trava | 952 casos em 1m34, num teste que vai ao projeto | 918 casos em 2 s, em quatro testes do kit |
| Tempo de uma chamada: `ls`, `git status`, `git commit`, `Edit` | 240, 453, 460 e 127 ms | 77, 77, 83 e 80 ms |
| Linhas de código das travas | 5.504 | 4.306 |
| Leitores de comando | 6 | 1 |

- **Os 286 a menos** foram olhados: uns 200 leem um registro ou um arquivo de fora do projeto, uns 80 só citam o comando (texto gravado em arquivo, padrão do `grep`, mensagem), e 4 apagam a pasta temporária que o próprio comando criou. Nenhum perde dado.
- **Os 7 a mais**: 5 estão certos, e 2 são testes da própria trava.
- **A gravação por grupo** nunca foi barrada. Desde a 1.8.0 a trava pega o `echo A=1 > .env`, e `{ echo A=1; echo B=2; } > .env` passa. O `.env` não está no git: a gravação por cima não tem volta.
- **O teste antigo inteiro**, de 952 casos, rodou contra o protótipo, e 930 dão igual. Só três dos outros são de comando: o `grep -nE 'curl|wget' backup.sh` passa, como o dono aceitou em 16/12/2026; o texto que cita o `git reset --hard`, gravado num arquivo, passa; e o `sudo -E rm x` barra, como o `sudo rm x` já barrava. Os 19 que sobram testam o miolo da trava antiga, com uma peça dela trocada por outra quebrada, ou o texto de uma mensagem: a trava nova tem a prova dela no `guarda-entrada.test.py`.
- **Cada regra da antiga virou comando**, para achar o que não tinha caso em teste nenhum: 308 comandos, saídos das 50 expressões dela. A nova só solta o que a D6 libera e uma palavra inventada antes do `sh`. Foi assim que o `sudo rm`, que tinha ficado de fora, voltou.
- **As travas dos subagentes** leram os mesmos 12.000 comandos, como se cada um viesse de um deles. A `trava-escrita` vê 34 gravações que perdia, com o caminho do arquivo numa variável, e deixa de barrar 8 que gravavam numa pasta temporária. A `trava-frente` dá o mesmo veredito em todos.

O protótipo é uma série de cinco remendos, um por tarefa, aplicados na ordem do plano numa cópia limpa, com a suíte inteira rodada em cada estado. Da T-3404, o remendo traz só o código da trava: os passos que tiram o teste e a tabela do kit ficam para a execução. Os remendos, com os dois scripts que repetem as medidas, saíram no fecho e estão no histórico do git (`git show 5208060:docs/plans/271226-uma-trava-so/provas/dia_a_dia.py`).

## Alternativas medidas e deixadas

- **Manter a trava antiga atrás da guarda.** Ela gasta mais de 80% do tempo de uma chamada com `git`, e é ela que barra o texto que só cita um comando.
- **O juiz do segredo dividir a leitura com os outros.** Nele, o que não se lê barra; nos outros, não. Uma leitura a mais custa menos de 1 ms, e juntar as duas esconderia essa diferença.
- **Guardar a guarda já compilada, para economizar uns 25 ms.** A pasta do projeto ganharia arquivo gerado, e uma pasta comum deixaria outro usuário da máquina trocar o código da trava.
- **Fundir a `trava-escrita` e a `trava-frente` na guarda.** Elas só valem para subagente e têm mensagem e regra próprias. Dividir o leitor já tira o que estava repetido.
- **Levar ao projeto um teste menor da trava.** O projeto não muda a trava, e o kit a testa antes de cada versão. O que o projeto precisa é saber se ela está ligada, e o `--explicar` responde na hora.
- **Gerar as linhas de segredo do `deny` a partir da lista da guarda.** Faltam duas linhas. Um teste que cobra cada nome vale o mesmo, sem um gerador para manter.
- **Uma chave para voltar à trava antiga.** É código parado e uma porta para desligar a proteção. Quem precisar volta à 1.10.0.

## Fora de escopo

- Copiar, empacotar ou enviar a pasta inteira, que leva o `.env` junto. Vai num plano próprio, como a T-2414 recomendou.
- A `trava-aprovacao` pelo terminal, os ganchos do git fora da pasta do projeto e os agentes de `.claude/agents`: seguem no índice.
- Os outros testes que o kit instala no projeto: são da instalação mais leve, o plano seguinte.
- Mudar regra de `rm`, inclusive a do `node_modules`.

## Decisões

- **D1. A guarda julga toda chamada.** O `safety-net.sh` fica com 18 linhas e uma tarefa: entregar a chamada à guarda e garantir que a saída seja 0 ou 2. Sem o `python3`, sem a pasta `guarda/` ou com a guarda quebrada, ele barra e diz o que fazer.
- **D2. Um leitor e uma leitura.** Os juízes das regras, das peças, dos intocáveis, do kit e da mensagem recebem o mesmo comando já lido. O do segredo lê à parte, porque nele o que não se lê barra.
- **D3. A pasta é a do dia comum.** Para os três juízes que chegam, o comando roda onde o `cd` dele leva, se o `cd` der certo. Com a pasta desconhecida, eles não julgam. O do segredo segue andando todas as pastas possíveis.
- **D4. O arquivo intocável vale, no terminal, para quem lê**, como hoje. Gravar num arquivo do `deny` com `>` ou `cp` é limite escrito.
- **D5. Carregar não é mostrar.** A opção que só carrega o `.env` vale para o programa em que está escrita, antes do comando que ele roda: `foreman start -e .env` passa e `dotenv -- tail -f .env` barra. O subcomando que lê ou muda o arquivo (`get`, `list`, `set`, `unset`) barra. Tudo em dado, no `programas.json`.
- **D6. O que muda no que a trava barra**, além da D5 e da gravação por grupo, e vai às novidades. Passam: o `git branch -d`, que só apaga ramo já juntado; o `git clean -d` e o `git clean -nd`, que sem a força o git recusa ou só mostra; o `git restore` de um arquivo de nome começado por ponto (`.github/ci.yml`), que barrava como se fosse a pasta inteira, enquanto o de um arquivo comum passa; e o `sudo` com `-rf` num programa que não apaga, como `sudo cp -rf`. Barram: apagar com `sudo -n rm` ou `doas rm`, como o `sudo rm` já barrava, e o `git checkout HEAD .` ou `git checkout main .`, que descarta tudo como o `git checkout .`. O `branch -D` e o `clean -f` seguem barrados. A lista foi conferida nos 12.000 comandos e em 2.149 casos dos testes, julgados pelas duas. Fora dela, passam o texto que só cita um comando, a leitura de arquivo de fora do projeto e a limpeza da pasta temporária que o próprio comando criou; e barra o que a antiga não soube ler.
- **D7. As travas dos subagentes usam o leitor da guarda.** Seguem ganchos próprios e só carregam o leitor quando há comando de subagente a conferir: 16 e 19 ms a mais ali, e nada na sessão principal. A guarda relê como comando o texto entregue a um programa que ela não conhece, porque prefere barrar a mais. A `trava-escrita` não relê: nela, a seta de `php -r 'echo $a->b;'` viraria gravação de arquivo.
- **D8. O teste e a tabela antigos saem do projeto.** A tabela vira teste do kit, com os 585 casos. Sai pelo mecanismo que já existe: o arquivo como o kit o entregou é apagado na atualização, e o que a pessoa editou fica e aparece na tela como sobra. Quem remove o prumo sem ter atualizado também fica sem eles: o `remover` passa a levar o que o kit já aposentou. No projeto, a prova de que a trava está de pé é `python3 .claude/hooks/guarda/guarda.py --explicar "<comando>"`.
- **D9. O `deny` ganha a leitura e a edição de `*.env`** (`producao.env`), que a guarda já barra no terminal. Quem já usa recebe as duas linhas se ainda tem as do `.env`: quem as tirou decidiu. Elas entram no fim da lista do projeto, e o `remover` passa a comparar o `settings.json` sem olhar a ordem.
- **D10. O teto de tempo da guarda passa de 6 para 7 vezes o Python vazio num comando comum, e para 10 na busca em 10 mil arquivos.** Ela deixou de ser uma parte da trava e virou a trava inteira, que antes ficava entre 16 e 33 vezes. Medido dentro de um projeto, onde a lista do `deny` pesa: 5 vezes no comum e de 7 a 8 na busca, em que dois juízes andam pelas pastas. A folga é para a máquina do CI.

## Histórias

### US-3400 — O segredo não se apaga por um grupo de comandos

Como quem guarda senha num `.env`, quero que nenhum jeito comum de gravar passe por cima dele.

#### AC-3400 — A gravação por grupo barra

- **Dado** um projeto com `.env`
- **Quando** o assistente grava nele por um grupo de comandos, um laço, um `if` ou sem comando nenhum
- **Então** a trava barra e diz o arquivo
- **E** o mesmo grupo passa quando grava no `.env.example` ou num arquivo comum

Verificação:
1. `[ "$(python3 tests/guarda-entrada.test.py | grep -cxF -e 'ok     a gravação no .env por grupo, laço, if ou sem comando barra, e diz o arquivo')" -eq 1 ]`
2. `[ "$(python3 tests/guarda-entrada.test.py | grep -cxF -e 'ok     o mesmo grupo passa quando grava no modelo ou num arquivo comum')" -eq 1 ]`

### US-3401 — Uma trava só, com a mesma proteção

Como quem trabalha com o assistente, quero ser barrado só pelo que apaga, muda ou mostra o que não devia.

#### AC-3401 — O veredito de antes continua

- **Dado** os casos que a trava já errou um dia, cada um com o veredito escrito
- **Quando** a guarda julga cada um
- **Então** os 585 da tabela histórica dão o veredito escrito nela
- **E** os 329 de arquivo intocável, cópia do kit e mensagem neutra também

Verificação:
1. `[ "$(python3 tests/guarda-tabela.test.py | grep -cxF -e 'guarda-tabela: 382 que barram e 203 que passam, 0 falha(s)')" -eq 1 ]`
2. `sh testar.sh tests/guarda-intocavel.test.py tests/guarda-kit.test.py tests/guarda-neutra.test.py`

#### AC-3402 — O texto que só cita um comando passa

- **Dado** um dia comum de trabalho
- **Quando** o assistente grava, fora do projeto, um texto que cita um comando, procura esse texto com o `grep`, cita-o numa mensagem de commit ou lê um registro em `/tmp`
- **Então** a trava deixa passar
- **E** `git branch -d` passa, e `git branch -D` barra

Verificação:
1. `[ "$(python3 tests/guarda-entrada.test.py | grep -cxF -e 'ok     o texto que só cita o comando passa: arquivo de fora, padrão do grep e mensagem de commit')" -eq 1 ]`
2. `[ "$(python3 tests/guarda-entrada.test.py | grep -c -e '^ok     git branch -d passa, e o ')" -eq 1 ]`

#### AC-3403 — Carregar o `.env` passa, e mostrar barra

- **Dado** um projeto que roda com o `.env`
- **Quando** o assistente roda um programa que o carrega
- **Então** o programa que só carrega passa
- **E** o comando de dentro que mostra o arquivo, ou o subcomando que o lê ou muda, barra

Verificação:
1. `[ "$(python3 tests/guarda-entrada.test.py | grep -cxF -e 'ok     quem só carrega o .env passa')" -eq 1 ]`
2. `[ "$(python3 tests/guarda-entrada.test.py | grep -cxF -e 'ok     quem mostra ou muda o .env barra, mesmo dentro de quem o carrega')" -eq 1 ]`

#### AC-3404 — A trava inteira cabe no teto de tempo

- **Dado** a guarda no lugar das duas travas
- **Quando** ela julga, dentro de um projeto, um comando comum, um que barra e uma busca em 10 mil arquivos
- **Então** o comando comum fica em até 7 vezes o tempo de um Python vazio, na mesma máquina, e a busca em até 10

Verificação:
1. `[ "$(python3 tests/guarda-tempo.test.py | grep -cxF -e 'guarda-tempo: 8 caso(s), 0 falha(s)')" -eq 1 ]`

#### AC-3405 — A trava que falha não libera

- **Dado** uma máquina sem o `python3`, um projeto sem a pasta `guarda/` ou uma guarda que quebra
- **Quando** o assistente chama uma ferramenta
- **Então** a chamada é barrada, e a mensagem diz o que falta ou o que fazer

Verificação:
1. `[ "$(python3 tests/guarda-entrada.test.py | grep -cE '^ok     (sem o python3, barra|sem a pasta guarda/, barra|a guarda que (sai 1|não compila|morre por sinal) barra)')" -eq 5 ]`

### US-3402 — As travas dos subagentes entendem o mesmo que a trava

Como quem delega tarefa, quero que o subagente não grave no projeto por um jeito que a trava dele não vê.

#### AC-3406 — O subagente não grava por um grupo

- **Dado** um subagente com uma tarefa
- **Quando** ele grava texto por um grupo de comandos ou um laço
- **Então** a `trava-escrita` barra se o arquivo é do projeto, e passa se é de fora
- **E** a `trava-frente` barra se o arquivo é o registro da frente
- **E** a seta num código entregue a outro programa (`php -r 'echo $a->b;'`) não é tomada por gravação

Verificação:
1. `grep -qF 'a redireção de um grupo entre chaves' pecas/claude/hooks/trava-escrita.test.py && grep -qF 'grupo que grava fora do projeto' pecas/claude/hooks/trava-escrita.test.py && python3 pecas/claude/hooks/trava-escrita.test.py`
2. `grep -qF 'registro-por-subagente-barra-no-grupo' pecas/claude/hooks/prumo_frente/trava-frente.test.py && python3 pecas/claude/hooks/prumo_frente/trava-frente.test.py`
3. `grep -qF 'a seta do php num código na linha' pecas/claude/hooks/trava-escrita.test.py && python3 pecas/claude/hooks/trava-escrita.test.py`

### US-3403 — O projeto fica mais leve, sem nada do velho

Como quem instala ou atualiza o prumo, quero só o que a trava usa, sem perder o que escrevi.

#### AC-3407 — A instalação nova não leva o teste nem a tabela

- **Dado** um projeto novo
- **Quando** a pessoa instala o prumo
- **Então** nenhum dos dois arquivos vai ao projeto
- **E** a trava instalada responde ao `--explicar`

Verificação:
1. `[ "$(sh tests/instalacao.test.sh | grep -cxF -e 'ok     a instalação não leva o teste nem a tabela da trava')" -eq 1 ]`
2. `[ "$(sh tests/instalacao.test.sh | grep -cxF -e 'ok     a trava instalada responde ao --explicar')" -eq 1 ]`

#### AC-3408 — Quem já usa fica sem a sobra, e sem perder o que escreveu

- **Dado** um projeto da 1.10.0, com os dois arquivos e a permissão de rodar o teste
- **Quando** a pessoa atualiza, e um dia remove o prumo
- **Então** os dois arquivos saem na atualização, se estão como o kit os entregou
- **E** a tabela que a pessoa editou fica, e a tela a mostra como sobra
- **E** o `remover` tira do `settings.json` a permissão do teste que saiu
- **E** quem remove direto da 1.10.0 também fica sem os dois, e vê na tela o que editou

Verificação:
1. `[ "$(python3 tests/aposentadoria.test.py | grep -cxF -e 'ok     o teste e a tabela da trava saem de quem os tem como o kit entregou')" -eq 1 ]`
2. `[ "$(python3 tests/aposentadoria.test.py | grep -cxF -e 'ok     a tabela da trava editada fica, como sobra')" -eq 1 ]`
3. `[ "$(python3 tests/remocao.test.py | grep -cxF -e 'ok     a permissão da peça aposentada sai do settings.json')" -eq 1 ]`
4. `[ "$(python3 tests/remocao.test.py | grep -cxF -e 'ok     a aposentada como o kit entregou sai, e a editada fica como pendência')" -eq 1 ]`

#### AC-3409 — O `deny` cobre todo nome de segredo

- **Dado** a lista de nomes de segredo da guarda
- **Quando** o projeto é instalado ou atualizado
- **Então** cada nome tem a regra de leitura e a de edição no `deny` do kit
- **E** quem já usa recebe as duas linhas novas se ainda tem as do `.env`, e não recebe se as tirou
- **E** com elas no fim da lista, o `remover` ainda reconhece o `settings.json` como do kit

Verificação:
1. `[ "$(python3 tests/deny-da-peca.test.py | grep -cxF -e 'ok     cada nome de segredo da guarda tem a leitura e a edição no deny do kit')" -eq 1 ]`
2. `[ "$(python3 tests/settings.test.py | grep -cxF -e 'ok     o deny do *.env chega a quem manteve o do .env, e só a ele')" -eq 1 ]`
3. `[ "$(python3 tests/remocao.test.py | grep -cxF -e 'ok     a regra do deny que o atualizar somou no fim não faz do settings.json um arquivo da pessoa')" -eq 1 ]`

#### AC-3410 — A documentação conta uma trava só

- **Dado** quem lê a documentação ou segue os roteiros de instalar e atualizar
- **Quando** procura como a trava funciona, como se testa e onde ela falha
- **Então** encontra uma seção só, sem menção à trava antiga, ao teste e à tabela que saíram
- **E** encontra os limites deste plano, na mesma seção dos outros

Verificação:
1. `[ -z "$(grep -rlE 'trava antiga|safety-net\.(test\.sh|fixtures)' docs/DOCUMENTACAO.md ATUALIZAR.md COMO-REPLICAR.md README.md pecas/spec/templates)" ] && grep -qxF '### 10.1. A trava de comandos' docs/DOCUMENTACAO.md && ! grep -q '10\.1B' docs/DOCUMENTACAO.md`
2. `grep -qF 'git restore --staged .' docs/DOCUMENTACAO.md && grep -qF 'sudo -n docker rm' docs/DOCUMENTACAO.md`

## Notas técnicas

- **A pasta da execução.** Nesta máquina a trava viva é a de `pecas/`, na pasta principal: um erro no meio da edição barraria a própria sessão. As tarefas correm numa `git worktree` do branch `desenv`, e cada commit volta à pasta principal com a suíte dela verde.
- **Os remendos** se aplicam com `git apply docs/plans/271226-uma-trava-so/provas/<tarefa>.patch`, na raiz da worktree. Se um não aplicar limpo, a tarefa para: o `desenv` mudou, e quem resolve é a sessão.
- **O número de arquivos instalados** aparece na documentação e no site: 243 hoje, 246 depois da T-3402, 245 depois da T-3403 e 243 no fim. Os remendos já trazem os dois do meio.
- **Quem é dono de quê, no pacote `guarda/`:** `intocavel.py`, os arquivos do `deny`; `kit.py`, a cópia do próprio kit; `neutra.py`, a mensagem de commit; `disco.git()`, o único jeito de perguntar ao git; `busca.andada()`, a busca recursiva, que o segredo e os intocáveis dividem.
- **As provas novas** são a tabela histórica (585 casos) e três testes do kit (114, 120 e 99), as três formas que faltavam no das regras (`ls & X`, `X` na linha de baixo e `cat <(X)`), 26 casos da entrada e 21 trocas no teste de mutação. Nenhuma linha dos três juízes novos fica sem teste, fora 8 de defesa.

## Suposições

- Quem editou a tabela antiga quer guardar os casos dela. Eles servem de exemplo nas regras do `.claude/guarda.json`, e o `ATUALIZAR.md` diz isso.
- Projeto nenhum chama o `safety-net.test.sh` no próprio CI: o kit nunca mandou fazer isso.

## Limites declarados

- A trava não segura quem quer burlar. Ela impede o acidente.
- Passam: o texto gravado num arquivo e rodado depois; gravar num arquivo do `deny` com `>` ou `cp`; `cd $X && cat composer.lock`, com a pasta que só o shell resolve; a pilha do `pushd` e do `popd`; o arquivo de padrões do `grep -f`; `git --icase-pathspecs grep`; o `cd` dentro de um cano (`cd /tmp | cat; echo x > a`); e apagar um arquivo por `sudo sh -c`.
- Passam na conferência da cópia do kit, atrás de lançadores com opção de valor que o dado não conhece: `sudo --chroot X`, `nice --adjustment 5` e `ionice --class 2` antes de um envio com `--no-verify`.
- Barra a mais do que hoje, numa pasta com arquivo do `deny`: `rg --no-ignore x pasta`, `rg -t sh x pasta` e `rgrep x pasta`. A guarda não conhece os tipos do `rg`.
- Barram à toa: `git restore --staged .`, que só tira os arquivos do próximo commit, e já barrava (`git reset -q` faz o mesmo e passa); `sudo -n docker rm c1` e `sudo -E npm rm x`, em que a opção antes do programa faz a regra tomar o `rm` dele pelo do sistema; `diff -r --exclude vendor`; um texto com espaço entregue a um programa que a trava não conhece (`notify 'git push --no-verify'`); e um `a.env` de exemplo dentro de um código em Python.
- Na `trava-escrita`, passam a edição por um script que o subagente gravou em `/tmp` e depois rodou, e a que vai num texto entregue a outro programa (`find . -exec sh -c 'echo x > f' \;`), como hoje. Barra à toa o `docker exec db sh -c 'echo x > f'` num container que não monta o projeto.
- A permissão de rodar o teste que saiu fica no `settings.json` de quem atualiza, sem efeito, até o `remover`.

## Perguntas em aberto

Nenhuma. O dono aprova com o plano as duas decisões que mudam o combinado: o `git branch -d` liberado (D6) e o teto de tempo (D10).

## Grafo de execução

```plano
limite: 2
devs: 1
justificativa: o gargalo é a guarda, que as outras tarefas usam; corre ao lado só o deny, que é do settings.json e do instalador

### T-3400 — A gravação por grupo no arquivo de segredo barra [concluida]
- refs: AC-3400
- depende: -
- escreve: pecas/claude/hooks/guarda/leitor/estrutura.py, tests/guarda-leitor.test.py, tests/guarda-usos.test.py, tests/guarda/casos/novos.txt
- possui: -
- le: @docs/plans/271226-uma-trava-so/provas/T-3400.patch
- contexto: aplicar o remendo T-3400.patch, sem mudar nada nele. O leitor só entregava o comando que tinha palavra, entrada, texto ou atribuição; o que só tem saída, que é a redireção de um grupo, sumia, e nenhum juiz a via. Agora ela sai como um comando sem palavras, depois dos de dentro. Se a 1.11.0 demorar, este commit sai sozinho, como 1.10.1
- prova: ANTES, a gravação de um grupo no arquivo de segredo passa; DEPOIS, barra. Reprovam a versão que só cobre as chaves e a que barra o grupo que grava no modelo
- verifica: grep -qF 'redireção de um grupo: sai como um comando sem palavras' tests/guarda-leitor.test.py && sh testar.sh tests/guarda-leitor.test.py tests/guarda-usos.test.py tests/guarda-casos.test.py tests/guarda-segredo.test.py tests/guarda-mutacao.test.py tests/guarda-destrutivo.test.py
- executor: mecanico

### T-3401 — O instalador leva as linhas novas do deny e, ao remover, tira o que o kit aposentou [concluida]
- refs: AC-3408, AC-3409
- depende: -
- escreve: pecas/claude/settings.json, instalador/borda/settings.py, instalador/remocao.py, tests/settings.test.py, tests/deny-da-peca.test.py, tests/remocao.test.py
- possui: -
- le: @docs/plans/271226-uma-trava-so/provas/T-3401.patch
- contexto: D8 e D9. Aplicar o remendo T-3401.patch, sem mudar nada nele. O `deny` do kit ganha `Read(**/*.env)` e `Edit(**/*.env)`, e o `allows_devidos` leva cada uma a quem ainda tem a vizinha dela, ao pé da letra. No `remover`, a comparação do settings.json deixa de olhar a ordem das listas, e o que está nas `aposentadas` do manifesto entra na conta: o intocado sai, o editado vira pendência, e a permissão que o citava sai junto. O tests/atualizar-sem-escrita.test.py só passa com o settings.json já no commit: rodar depois de commitar
- prova: ANTES, `*.env` não tem regra no `deny`, e o `remover` deixa para trás, sem dizer, a peça aposentada; DEPOIS, tem, e ele a leva. Reprovam a versão que repõe a linha a quem tirou as do `.env`, a que a repete para quem já a cobre e a que compara as listas em ordem
- verifica: grep -qF 'cada nome de segredo da guarda tem a leitura e a edição no deny do kit' tests/deny-da-peca.test.py && grep -qF 'e só a ele' tests/settings.test.py && grep -qF 'a aposentada como o kit entregou sai' tests/remocao.test.py && sh testar.sh tests/settings.test.py tests/deny-da-peca.test.py tests/remocao.test.py tests/remover.test.py tests/aposentadoria.test.py tests/atualizar.test.py tests/atualizar-caracterizacao.test.py
- executor: mecanico

### T-3402 — A guarda julga a chamada inteira, com uma leitura só [concluida]
- refs: AC-3400, AC-3401, AC-3402, AC-3403, AC-3404
- depende: T-3400
- escreve: pecas/claude/hooks/guarda/, pecas/claude/hooks/safety-net.test.sh, tests/guarda-busca.test.py, tests/guarda-codigo-morto.test.py, tests/guarda-destrutivo.test.py, tests/guarda-entrada.test.py, tests/guarda-intocavel.test.py, tests/guarda-kit.test.py, tests/guarda-mutacao.test.py, tests/guarda-neutra.test.py, tests/guarda-pecas.test.py, tests/guarda-tempo.test.py, tests/guarda-usos.test.py, tests/guarda/casos/inofensivos.txt, tests/guarda/casos/novos.txt, docs/DOCUMENTACAO.md, docs/site/index.html
- possui: -
- le: @docs/plans/271226-uma-trava-so/provas/T-3402.patch
- contexto: D1, D2, D3, D4, D5, D6 e D10. Aplicar o remendo T-3402.patch, sem mudar nada nele. Entram o intocavel.py, o kit.py e o neutra.py; o `usos.visiveis` diz a pasta, as atribuições e o texto que cada comando recebe; os juízes passam a receber os comandos já lidos; o `carrega` do programas.json ganha as chaves de quem roda outro comando. A trava antiga segue ligada atrás da guarda até a T-3404, e nada muda no safety-net.sh; no teste dela muda uma mensagem. Da documentação e do site, o remendo só troca o número de arquivos instalados
- prova: ANTES, a guarda sozinha deixa passar a leitura de um arquivo do `deny`; DEPOIS, barra, com a mensagem de hoje. Reprovam a versão que perde um dos 329 casos dos três juízes, a que barra o texto que só cita um comando e a que deixa dado ou trecho sem uso: o teste de mutação acusa
- verifica: sh testar.sh tests/guarda-busca.test.py tests/guarda-casos.test.py tests/guarda-codigo-morto.test.py tests/guarda-dados.test.py tests/guarda-destrutivo.test.py tests/guarda-entrada.test.py tests/guarda-herdadas.test.py tests/guarda-intocavel.test.py tests/guarda-kit.test.py tests/guarda-leitor.test.py tests/guarda-lista.test.py tests/guarda-mutacao.test.py tests/guarda-neutra.test.py tests/guarda-pecas.test.py tests/guarda-segredo.test.py tests/guarda-tempo.test.py tests/guarda-usos.test.py tests/arquitetura.test.py tests/doc-telas.test.py tests/instalacao.test.sh pecas/claude/hooks/safety-net.test.sh
- executor: mecanico

### T-3403 — As travas dos subagentes leem o comando pelo leitor da guarda [concluida]
- refs: AC-3406
- depende: T-3402
- escreve: pecas/claude/hooks/trava-escrita.py, pecas/claude/hooks/trava-escrita.test.py, pecas/claude/hooks/prumo_frente/, maquina.json, tests/frentes-cenario.test.sh, tests/instalacao.test.sh, docs/DOCUMENTACAO.md, docs/site/index.html
- possui: -
- le: @docs/plans/271226-uma-trava-so/provas/T-3403.patch
- contexto: D7. Aplicar o remendo T-3403.patch, sem mudar nada nele. As duas travas largam o próprio leitor e usam o `visiveis` da guarda, importado só quando há comando de subagente; a `trava-escrita` o chama com o fundo no limite, para não reler o texto entregue a outro programa. O prumo_frente/descascar.py sai do kit e entra nas `aposentadas` do maquina.json
- prova: ANTES, o subagente grava num arquivo do projeto com `{ echo x; } > src/a.php`; DEPOIS, a trava-escrita barra. Reprovam a versão que barra o mesmo grupo gravando fora do projeto, a que toma a seta do PHP por gravação e a que cobra tempo da sessão principal
- verifica: test ! -e pecas/claude/hooks/prumo_frente/descascar.py && sh testar.sh pecas/claude/hooks/trava-escrita.test.py pecas/claude/hooks/prumo_frente/trava-frente.test.py tests/aposentadoria.test.py tests/atualizar.test.py tests/atualizacao-pacote.test.sh tests/frentes-cenario.test.sh tests/instalacao.test.sh tests/manifesto.test.py tests/doc-telas.test.py
- executor: mecanico

### T-3404 — Sai a trava antiga, com o teste e a tabela dela [concluida]
- refs: AC-3401, AC-3405, AC-3407, AC-3408
- depende: T-3401, T-3403
- escreve: pecas/claude/hooks/safety-net.sh, pecas/claude/hooks/safety-net.test.sh, pecas/claude/hooks/safety-net.fixtures.txt, pecas/claude/hooks/guarda/dados/regras/arquivos.json, pecas/claude/settings.json, pecas/opencode/plugins/safety-net.js, pecas/opencode/plugins/safety-net.test.mjs, pecas/scripts/verificar.test.sh, pecas/spec/templates/ambiente-ia.md, pecas/spec/templates/regras.md, maquina.json, testar.sh, manutencao/avaliacao/sintetico/projeto/CLAUDE.md, docs/DOCUMENTACAO.md, docs/site/index.html, ATUALIZAR.md, COMO-REPLICAR.md, tests/
- possui: -
- le: @docs/plans/271226-uma-trava-so/provas/T-3404.patch, @docs/plans/271226-uma-trava-so/provas/safety-net.sh
- contexto: D1 e D8, em sete passos. (1) Aplicar o T-3404.patch e copiar o provas/safety-net.sh por cima do pecas/claude/hooks/safety-net.sh, mantendo o modo dele. O remendo traz a regra do `sudo rm`, que até aqui a trava antiga barrava. Só com este passo ficam vermelhos o safety-net.test.sh, o tests/instalacao.test.sh e o tests/atualizar-etapa-antiga.test.py, e os passos 2 e 3 os resolvem. (2) Apagar o safety-net.test.sh e o tests/safety-net-sobras.test.sh, e levar o safety-net.fixtures.txt para tests/guarda/tabela.txt, com o caminho acertado no tests/guarda-tabela.test.py. (3) No maquina.json, tirar a peça do teste, a instância da tabela e a entrada dela nas `lacunas_aposentadas`, e pôr os dois destinos nas `aposentadas`, com o blob de cada versão já entregue: `for t in $(git tag); do git rev-parse -q --verify "$t:<caminho>"; done | sort -u` dá 9 do teste e 5 da tabela. O tests/atualizar-etapa-antiga.test.py perde a parte que conferia a tabela. (4) No settings.json, tirar a permissão de rodar o teste; a de quem já a tem sai no `remover`, que a T-3401 ensinou a olhar as `aposentadas`. (5) O safety-net.test.mjs, que lia a tabela, fica com uns 25 casos próprios, um por ferramenta e por juiz, e com os da ponte; o resto dele que só servia à tabela sai. (6) Trocar cada citação dos dois arquivos: `git grep -lE 'safety-net\.(test\.sh|fixtures)|safety-net-sobras'`, fora docs/plans, CHANGELOG.md e tests/guarda/casos. Onde o roteiro mandava rodar ou adaptar, entra o `--explicar`, ou o passo sai. (7) Rodar o manutencao/gerar-demonstracoes.py e acertar o número de arquivos na docs/DOCUMENTACAO.md. O tests/instalacao.test.sh ganha os dois casos do AC-3407, e o tests/aposentadoria.test.py, os dois do AC-3408
- prova: ANTES, a instalação leva o teste e a tabela, e uma chamada com git passa de 400 ms; DEPOIS, não leva, e a mesma chamada fica perto de 80 ms. Reprovam a versão do safety-net.sh que deixa passar saída estranha da guarda, a que apaga a tabela editada e a que perde um caso da tabela no caminho
- verifica: test ! -e pecas/claude/hooks/safety-net.test.sh && test "$(wc -l < pecas/claude/hooks/safety-net.sh)" -lt 40 && sh testar.sh tests/guarda-tabela.test.py tests/guarda-destrutivo.test.py tests/guarda-dados.test.py tests/guarda-mutacao.test.py tests/guarda-entrada.test.py tests/registro-da-trava.test.py tests/aposentadoria.test.py tests/remocao.test.py tests/instalacao.test.sh tests/atualizar.test.py tests/atualizar-caracterizacao.test.py tests/atualizar-etapa-antiga.test.py tests/atualizar-sem-escrita.test.py tests/atualizacao-pacote.test.sh tests/instalar-copias.test.py tests/manifesto.test.py tests/empacotamento.test.sh tests/projeto.test.py tests/site.test.sh tests/doc-telas.test.py pecas/opencode/plugins/safety-net.test.mjs
- executor: pleno
- decidir: pergunta: a citação do teste antigo num roteiro vira a prova pelo `--explicar` | o passo sai, porque o kit já testa a trava antes de cada versão
- justificativa_pleno: os dois arquivos são citados em vinte lugares, e o portão só fica verde com todos juntos; o código vem pronto do remendo

### T-3405 — A documentação conta uma trava só [concluida]
- refs: AC-3410
- depende: T-3404
- escreve: docs/DOCUMENTACAO.md, ATUALIZAR.md, docs/plans/README.md, tests/doc-comandos.test.py
- possui: -
- le: @pecas/claude/hooks/guarda/guarda.py, @pecas/claude/hooks/safety-net.sh
- contexto: na docs/DOCUMENTACAO.md, as seções 10.1 e 10.1B viram uma, com o título `### 10.1. A trava de comandos`; o tests/doc-comandos.test.py a procura pelo título. Ela diz quem chama, os seis juízes na ordem do `do_comando`, o que cada um lê, o que acontece quando algo falha e como conferir com o `--explicar`. Entram os limites deste plano, junto dos que já estão lá, e sai o que falava da trava antiga. O ATUALIZAR.md diz a quem editou a tabela que os casos dela servem de exemplo nas regras do `.claude/guarda.json`. No índice dos planos saem as quatro pendências que esta fase fecha: a opção que só carrega, o `git branch -d`, o `git restore --staged` de caminho que começa por ponto e a leitura do comando pela `trava-escrita`; a que sobra dela, a edição por script, fica. Linguagem de quem chega: o nome interno só entre parênteses
- prova: ANTES, a documentação explica duas travas e manda rodar um teste que saiu; DEPOIS, uma, com os limites. Reprovam a versão que promete o que o código não faz e a que apaga um limite que segue valendo
- verifica: test -z "$(grep -lE 'trava antiga|safety-net\.(test\.sh|fixtures)' docs/DOCUMENTACAO.md ATUALIZAR.md COMO-REPLICAR.md README.md)" && test -z "$(git grep -l '10\.1B' -- pecas tests docs/DOCUMENTACAO.md)" && grep -qxF '### 10.1. A trava de comandos' docs/DOCUMENTACAO.md && grep -qF 'git restore --staged .' docs/DOCUMENTACAO.md && grep -qF 'sudo -n docker rm' docs/DOCUMENTACAO.md && sh testar.sh tests/doc-comandos.test.py tests/doc-telas.test.py tests/site.test.sh tests/arquitetura.test.py
- executor: pleno
- decidir: código não lido: as seções da trava na documentação somam umas cem linhas escritas em três fases, e juntar pede escolher o que ainda vale
```

## Rollback

Quem precisar volta com `npx @bsdesenv/prumo@1.10.0 atualizar --aplicar`: a trava antiga, o teste e a tabela voltam como o kit os entregava. As duas linhas novas do `deny` ficam, e a 1.10.0 as entende.

## Fecho

- `sh testar.sh` inteiro verde num clone limpo, e o CI verde nas três máquinas.
- As medidas do Contexto de novo, com o código final, pelo `provas/dia_a_dia.py` e pelo `provas/regras_da_antiga.py`: nenhum comando que apaga ou mostra segredo entre os que só a 1.10.0 barra, e os que só a nova barra explicados um a um.
- 1 juiz de trava e segurança, depois da etapa 4, no diff da T-3404 e no que mudou nos remendos depois do painel: as regras do `sudo rm` e do `git checkout HEAD .`, a passada única e a conta da raiz do `intocavel.py`, a leitura da `trava-escrita` e a T-3401. O resto do código já foi julgado antes da aprovação (Conferência) e entra sem mudança; se um remendo mudar, ele entra nesse diff.
- Pela porta do `npx`: da 1.10.0 para o pacote montado, com a tabela intocada e com ela editada, nos dois assistentes; e uma instalação nova.
- A trava chamada pelo Claude Code e pelo OpenCode de verdade, com o modelo falso local, sem gasto: um comando que passa, um que barra e um `Read` barrado em cada um.
- As provas deste plano saem no fim: os remendos viram código, e os scripts de medida ficam no git, no commit do fecho.

## Conferência

Painel: 2 juízes · coerência e execução · trava e segurança, em 27/12/2026

- coerência e execução · juiz-medio · 0 BLOQUEIA, 3 CORRIGE, 0 NOTA
- trava e segurança · juiz-medio · 0 BLOQUEIA, 1 CORRIGE, 1 NOTA
- trava e segurança, no que o primeiro não alcançou (o dia comum, o `kit.py`, o `neutra.py` e a `trava-escrita`) · juiz-medio · 0 BLOQUEIA, 1 CORRIGE, 3 NOTA

Aceitos: oito, cada um reproduzido antes. O `remover` deixava para trás o `settings.json` com as linhas novas e a peça aposentada: viraram a T-3401, com remendo provado. O `verifica` da T-3405 passava sem o trabalho feito. O `sudo rm` passava, e teste nenhum acusava: virou regra, e cada regra da trava antiga foi conferida por comando. O `git checkout HEAD .` virou caso da regra que já havia. O `sudo cp -rf` já estava na D6. O `git restore --staged .` virou limite. O código PHP entregue por um subagente (`php -r`, `tinker --execute`) barrava à toa: resolvido com um argumento na `trava-escrita`, e conferido nos 12.000 comandos.
Rebatidos: 1. A mensagem de commit escrita com `cat <<'EOF'` barraria: os casos dele traziam `\x27` no lugar da aspa. Com a aspa certa os seis passam, e quatro deles barravam na 1.10.0.
Fechamento: não houve `BLOQUEIA`.
Depois do painel, os testes acharam mais três. A regra do `sudo rm` mudava um veredito da tabela enquanto ela ainda é do projeto: passou da T-3402 para a T-3404, que aposenta a tabela. O teto único de tempo, de 8 vezes, reprovava sozinho na busca em 10 mil arquivos: virou dois (D10). E, com `.claude/hooks` num link para outra pasta, a lista de arquivos intocáveis parava de valer, o que na 1.10.0 não acontece: o conserto é de uma linha no `intocavel.py`, com o caso no teste.
Ao dono: a D6, o que muda no que a trava barra, e a D10, o teto de tempo.

Juiz de trava do diff da etapa 4, em 28/12/2026

- trava e segurança · juiz-medio · 0 BLOQUEIA, 1 CORRIGE, 5 NOTA

Aceitos: o CORRIGE, porque `git restore ./` e `git checkout ./` passavam e a 1.10.0 os barrava: a regra ganhou o `./`, com os casos nos exemplos dela, que o `guarda-destrutivo` roda nas 23 formas. E a conta mínima da tabela histórica: o teste reprova abaixo de 382 casos que barram ou 203 que passam.
Limites escritos na documentação, sem código: `sudo /bin/rm x`, `sudo LANG=C rm x`, `sudo timeout 5 rm x` e `... | sudo xargs rm` passam, como antes; `git restore :/` e `git checkout HEAD :/` passam, como antes; o texto de uma gravação no `.env` usado como padrão do `grep`, vindo de um laço, barra sem precisar; e o assistente que roda o `--explicar` sobre um comando que barraria é barrado.
Fechamento: não houve `BLOQUEIA`. O `tests/aposentadoria.test.py`, que saiu 1 numa cópia sem `.git`, se confere pelo portão inteiro.
Ao dono: nada.

## Comunicados

## Execução

Fecho em 28/12/2026, no 5208060. A suíte inteira entra nesta lista; o CI fica de fora.

- **Porta do `npx`**, da 1.10.0 publicada para o pacote montado (versão 1.11.0 só no clone de prova), no Claude Code e no OpenCode. Com a tabela intocada, o teste e a tabela saem, o `deny` ganha o `*.env` e o diagnóstico seguinte sai 0. Com a tabela editada, ela fica e aparece como `sobra`, e a versão segue em 1.10.0 até a escolha; com `--aceitar`, sai com cópia em `~/backups-ia`. A instalação nova não leva nenhum dos dois.
- **Assistentes de verdade**, com modelo falso: Claude Code 2.1.358 (extensão) e 2.1.355 (terminal) e OpenCode 1.19.5. O `ls` passa, o `git push --force` barra pela trava, e o `Read` do `.env` é barrado. No Claude Code quem barra o `Read` é o `deny` (o gancho da trava só pega o `Bash`, como na 1.10.0); no OpenCode, a trava.
- **12.000 comandos**, de uma lista parada de 30.559 (as conversas crescem enquanto se mede): a 1.10.0 barra 793, e a nova 506. Só a antiga barra 307, e só a nova, 20.
- **Os 20 só da nova:** 10 commits em cópia do kit sem os ganchos ou com configuração na linha; 3 leituras de `.github/`; 4 buscas recursivas sobre o registro da trava, a maior parte em texto entregue a um script de sonda (limite declarado); 2 leituras desse registro por variável; e 1 registro numa pasta de `$(mktemp)`, que parece barrar à toa.
- **Os 307 só da antiga:** 29 têm verbo que apaga ou nome de segredo fora de aspas simples de texto. Pelos trechos são `rm` sem `-f` ou pelo nome, limpeza de pasta do próprio `mktemp` e citações. Nenhum caso de perda foi achado; os 82 que citam apagar foram conferidos um a um (item abaixo). A sonda das formas em Python com variável foi barrada pela trava e não se fez; a regra `codigo-apaga-python` não olha o argumento.
- **Regra por regra** (50 expressões, 308 comandos): a nova solta 8, todos `git clean -d`, `git branch -d` (D6) ou `curl | x sh`.
- **Gravação por grupo**, 6 jeitos: a 1.10.0 barra nenhum, a nova os 6.
- **Travas dos subagentes**, nos 12.000: a `trava-escrita` barra 38 que passavam (contados, não olhados um a um) e solta 7 (olhados um a um, abaixo); a `trava-frente` dá o mesmo veredito.
- **Testar a trava**, em pares: 952 casos em 156 e 171 s; os quatro testes novos em 4,9 e 4,5 s.
- **Tempo de uma chamada** (20 pares, carga de 22 a 24, com a suíte ao lado): `ls` 571 e 197 ms, `git status` 969 e 186, `git commit` 487 e 96, `Edit` 223 e 147, `Read` 140 e 131.
- **Linhas das travas:** 5.504 e 4.306, na conta do plano. O número de leitores não se recontou.
- **Suíte inteira** no 5208060, em worktree limpa: 177 harnesses verdes em 501s. O CI fica para a sessão registrar.
- **Os 82 que a antiga barra e citam apagar:** conferidos um a um, 79; nenhum apaga algo que não seja temporário do próprio comando. Os outros 3 rodavam scripts que já não existem no disco.
- **Os 7 que a `trava-escrita` solta:** olhados um a um, sem perda. Em 2 não há escrita fora do temporário; em 5 a antiga barrava à toa, porque não via um `cd` escrito depois de `);`. O limite do `cd` para pasta desconhecida foi à documentação.
- **A barrada à toa que sobrou:** um `.log` em pasta de `$(mktemp)`.
- **CI** no 63bfe98: as três máquinas verdes. O macOS ficou sem máquina do GitHub em quatro envios e, no 5208060, reprovou um `sed` do teste de instalação que o BSD recusa (63bfe98).
- **Meia trava ao atualizar** (28/12, depois do fecho, achado de um juiz e reproduzido): com o `safety-net.sh` editado, a `trava-escrita` e o `prumo_frente/` vinham novos sobre a guarda velha, e o `ls` de subagente saía 2; com o `--trocar` de uma peça só, a `safety-net.sh` nova sobre a guarda velha deixava passar o que a 1.10.0 barrava. As travas que leem a guarda e a retirada do `descascar.py` ficaram no grupo `safety-net`, e o grupo de trava troca inteiro. Prova: `tests/atualizar-trava-inteira.test.py`.
