# A lista de guarda de cada projeto, e as regras da trava em dado

> 26/12/2026 · kit `prumo` · arquivo vivo · status: concluído em 27/12/2026 · devs: 1 ·
> Executa a F2 do parecer [161226-guarda-de-comandos](161226-guarda-de-comandos.md), que o dono aprovou em 16/12/2026. O porquê, o estudo e as decisões dele estão lá.
> Lema: a trava aprende as ferramentas do projeto, e só a pessoa a afrouxa.
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado.

pode sair: sim — é a 1.10.0, sozinha. A F3, que aposenta a trava antiga, vem depois, numa versão própria.

## Contexto

A trava de comandos é um arquivo de shell de 1.736 linhas. Ela já vem conhecendo os comandos que apagam dado no Docker, no kubectl e num framework PHP, e não conhece os de nenhuma outra ferramenta. Comando novo pede código novo no kit. Quem precisa liberar a migration cria à mão um arquivo à parte, o `safety-net.conf`.

O dono decidiu em 20/12/2026 que o prumo é genérico: o que é de uma ferramenta sai do kit e vai para uma lista do projeto, que o assistente monta no segundo passo da instalação.

A régua, do dono, em 26/12/2026: a trava impede a catástrofe, que é o que um assistente faria sem querer, num dia comum, e não teria volta. O que só acontece de propósito, ou de um jeito raro, vira limite escrito, e não código.

Medido em 26/12/2026 com a trava da 1.9.1 e com o protótipo. Os comandos entram como texto, e nenhum é executado:

| O que | Na 1.9.1 | Com o protótipo |
|---|---|---|
| 10 comandos que apagam dado (`docker compose down -v`, `terraform destroy`, `prisma migrate reset`, `redis-cli flushall`, `aws s3 rm --recursive`, `sail artisan migrate:fresh` e outros) | passam os 10 | barram os 10, com a regra na lista do projeto |
| 60 jeitos comuns de mudar ou apagar uma peça da trava pelo terminal (`sed -i`, `cp`, `rm`, `>`, `python3 -c`) | passam 54 | passa nenhum |
| 1.540 casos: os comandos que saem da trava antiga e os de SQL, cada um em 20 formas de escrever | barra 1.408 | barra os mesmos, e mais 132 |
| 1.283 comandos do dia a dia, e 68 que leem, copiam ou rodam as peças | barra 1 | nenhum a mais |
| Tempo de uma chamada da guarda, em 240 pares | 54 ms | 9 ms a mais |

O protótipo, as 91 regras e os casos saíram no fecho e ficam no git, no commit 221da65, em `docs/plans/261226-a-lista-de-guarda-do-projeto/provas`; o `montar.sh` monta a pasta em que cada medida se repete. Nos 1.540 casos, 80 citam o `.env`: quem os barra é o juiz do segredo, que fica como está.

## Alternativas medidas e deixadas

- **O kit trazer uma lista pronta por ferramenta.** São as 47 regras do protótipo que não ficam no kit. O dono decidiu que o kit não conhece ferramenta, e uma lista pronta envelhece no kit enquanto o projeto muda.
- **O instalador descobrir as ferramentas pelos arquivos do projeto.** Um arquivo que ele não conhece vira falta de proteção sem aviso. Quem lê o projeto é o assistente, e a tela diz o que ficou sem resposta.
- **O assistente editar a lista, com a pessoa aprovando a edição.** Quem aprova uma edição de JSON não vê que uma regra saiu. Somar por um comando que confere cada exemplo não deixa tirar nada.
- **A lista quebrada valer como lista vazia.** O projeto perderia a proteção sem ninguém notar até o fim da resposta. A trava que falha não libera.
- **Proteger, pelo terminal, tudo o que o `deny` proíbe editar.** Barraria `docker compose -f docker-compose.prod.yml up`, porque o arquivo do Docker está no `deny`. Fica para a F3, com o juiz dos arquivos intocáveis.
- **Seguir o texto por dentro da linha.** É o SQL que chega pelo cano de um laço, ou por um arquivo gravado e usado ali mesmo. Pedia um módulo novo no motor, para formas que a trava antiga já barra, e ela segue ligada. Cortado em 26/12/2026.
- **Um juiz das peças que segue toda forma de escrever.** Cobria os jeitos raros que os juízes acharam, com mais que o dobro do código. Ficou o simples, de 84 linhas, e o raro é limite escrito.
- **O `--somar` juntar os dois lados de um conflito do git na lista.** Duas pessoas somarem regra ao mesmo tempo é raro, e a pessoa resolve no editor, como em qualquer arquivo.
- **Reler sem os shells a linha inteira que o leitor não lê.** Foi a primeira versão do protótipo. A comparação achou o furo: um pedaço ilegível fazia o resto da linha escapar.

## Fora de escopo

- As outras partes da trava antiga (git, arquivos, SQL, código, cano para o shell, arquivo intocável e cópia do kit) seguem atrás da guarda até a F3.
- Mudar o que a trava barra hoje: `git branch -d` e `git restore --staged .claude/x` seguem barrados.
- Copiar, empacotar ou enviar a pasta inteira, que leva o `.env` junto, e o `dotenv -- tail -f .env`: entram antes de a trava antiga sair, na F3.
- Uma tabela de programas por projeto (D12).
- Os agentes de `.claude/agents` como peça da trava: o segundo passo os preenche. Vai com a instalação mais leve.
- Barrar o assistente de juntar um pedido de merge, combinado em 24/12/2026: pela régua, tem volta.

## Decisões

- **D1. Duas listas, um formato.** O kit traz o que é igual em todo projeto: apagar arquivo, git, código que apaga, baixar e rodar, e SQL. São 44 regras. O que é de uma ferramenta vai para a lista do projeto, `.claude/guarda.json`. O SQL fica no kit porque é a mesma linguagem em todo banco (Q-3300, confirmado pelo dono em 26/12/2026).
- **D2. A regra é dado, com exemplo.** Ela barra quando todos os campos que tem casam, e em cada campo basta um dos valores:
  - `programa`: o nome do programa, com `*`. Sozinho, só vale quando o programa é o próprio comando;
  - `subcomando`: palavras nesta ordem depois do programa, pulando opção (`volume rm`);
  - `opcoes`: uma de cada grupo. `-r` vale dentro de `-rf`, e o `*` cobre a abreviação (`--r*`);
  - `argumentos`: uma palavra em qualquer lugar depois do programa, com `*`;
  - `texto`: regex sobre o que se entrega ao programa, só para SQL e código;
  - `para_o_shell`: a saída do programa vai a um shell;
  - `exceto`: a regra não vale quando todos os operandos casam com este padrão.

  Toda regra tem `id`, `motivo`, pelo menos um exemplo que `barra` e um que `passa`; o `em_vez` é opcional. O exemplo que passa usa o mesmo programa: é ele que mostra que a regra não barra demais. O mesmo código lê as duas listas.
- **D3. A lista que não se lê barra.** Com JSON quebrado, regra fora do formato ou marcas de junção, todo comando do terminal é barrado, e a mensagem diz o arquivo, a linha e o que fazer. Só passa o `--conferir` da guarda, e quem conserta é a pessoa, no editor. A lista que não existe não é falha: valem as regras do kit, e o aviso do fim da resposta diz isso. O dono aceitou em 20/12/2026 o projeto sem a lista até o segundo passo.
- **D4. O assistente soma, e só soma.** Ele escreve as regras e as respostas em `.claude/guarda.novas.json` e roda `python3 .claude/hooks/guarda/guarda.py --somar`. Entra tudo ou nada, e os erros saem todos de uma vez. O comando recusa:
  - o exemplo que devia barrar e não barra por esta regra;
  - o exemplo que devia passar e é barrado, desta regra ou de outra que já estava;
  - a regra sem exemplo, com campo que não existe, ou com o `id` de uma do kit;
  - o `id` que já está na lista com outro conteúdo: quem muda regra é a pessoa.

  O que entra é gravado de uma vez, em ordem de `id`, sem seguir link, e o rascunho sai.
- **D5. As peças da trava só mudam pela mão da pessoa.** São a lista, a pasta `guarda/`, o `safety-net.sh`, os `trava-*.py`, a pasta `prumo_frente/` e o plugin do OpenCode.
  - Nas ferramentas de arquivo, uma linha `Edit(...)` no `deny` para cada uma. Ela vale nos dois assistentes, e a atualização a acrescenta a quem já tem o `settings.json`.
  - No terminal, o comando que cita uma peça só passa se o programa só lê, se é a própria peça que roda, ou se é o prumo. De quem copia, só o destino conta. Código que cita a peça (`python3 -c`, heredoc) passa quando não tem nada que escreva.
  - No terminal, as pastas `.claude/hooks` e `.opencode/plugins` valem inteiras, e a pasta que guarda uma peça vale como ela: apagar, trocar ou copiar para `.claude` é mexer na trava. Outro arquivo entra ali pela edição, ou com o nome no destino: `cp a.md .claude/a.md`.
  - O `settings.json` e o `settings.local.json` desligam a trava inteira. No terminal, valem como peça. Na edição, os dois assistentes passam a pedir o sim da pessoa em todo modo, como já fazem com o arquivo de servidor. Hoje o OpenCode grava sem perguntar, e no Claude Code depende do modo.
  - O arquivo de servidor (`.mcp.json`, `opencode.json` e `opencode.jsonc`) também vale como peça no terminal, para a pergunta da 1.8.1 não ser pulada por ali.
  - Valem as peças vivas, as da pasta do projeto desta guarda. A cópia noutra pasta não é peça, e neste repositório, onde a guarda roda de `pecas/`, nada disto se aplica.
- **D6. O que o leitor não lê inteiro não some.** Hoje ele ignora, sem avisar, o texto de dentro que não consegue ler. A guarda passa a reler só o pedaço que falhou, e o que nem assim se lê é conferido palavra por palavra. O juiz do segredo não muda.
- **D7. Quem já usa não perde regra.** Onde a trava já estava e a lista não, o `atualizar` e o `instalar` por cima criam a lista com as 12 regras que saíram do kit, inclusive as de ferramenta que o projeto não usa: elas não disparam, e escolher traria risco. Com a `BANCO_NASCE_DE_MIGRATION=1` valendo na conf, a lista nasce sem as duas que ela liberava. A conf sai, com cópia no backup, e a tela diz as duas coisas. No ambiente à parte, a saída da conf é avisada ao ambiente, para não voltar. A lista que já existe não é tocada.
- **D8. O segundo passo pergunta por assunto, e não por produto.** São cinco: `banco` (o banco, a fila, o cache, a busca, e os comandos do framework que mexem nos dados), `conteiner`, `nuvem`, `publicacao` e `atalhos` (os scripts do próprio projeto que fazem algum dos outros, como um `db:reset`). Cada um recebe o que o projeto usa, ou "não usa". A instrução mora no `--conferir`, ao lado do código que confere, e o `COMO-REPLICAR.md` só manda rodá-lo. O exemplo da tela usa uma ferramenta que não existe, para não virar resposta copiada.
- **D9. O que sai da trava antiga.** Só o que é de uma ferramenta: as seções do Docker, do kubectl, do ORM e do framework, a conf, o modo `--conf` e a chave dela. Do `programas.json`, sai o `sail`. O SQL, e tudo o que é igual em todo projeto, segue nela até a F3.
- **D10. O aviso no fim da resposta.** Uma linha para cada problema: a lista não existe, a lista não se lê, ou perdeu regra em relação ao último commit, dizendo qual. Com tudo certo, nada. Quem tira regra é a pessoa, e o aviso conta à equipe.
- **D11. A mensagem de bloqueio ensina.** Diz o motivo, a regra, de qual lista ela veio e o que fazer em vez disso.
- **D12. A lista do projeto só tem regra que barra.** O parecer previa também as tabelas de programas nas duas listas, e o dono aprovou a mudança em 26/12/2026. Um programa declarado por engano como leitor ou lançador afrouxaria o juiz do segredo, e assim a lista não afrouxa nada. O efeito, que vai às novidades: `sail exec app ls .env` passa a barrar.

## Histórias

### US-3300 — O projeto novo monta a própria lista

Como quem acaba de instalar o prumo, quero que a trava conheça as ferramentas do meu projeto sem eu escrever regra.

#### AC-3300 — A instalação pede a lista e diz como responder

- **Dado** um projeto recém-instalado, com os cinco assuntos sem resposta
- **Quando** o assistente roda `guarda.py --conferir`
- **Então** a tela diz o que falta em cada assunto, o que procurar, o formato da resposta e o comando que a soma
- **E** a pendência que o instalador mostra cita esse comando, e some quando os cinco têm resposta

Verificação:
1. `[ "$(python3 tests/guarda-lista.test.py | grep -cxF -e 'ok     conferir diz o que falta, o formato e o comando que soma')" -eq 1 ]`
2. `[ "$(python3 tests/instalar-pendencias.test.py | grep -cxF -e 'ok     a pendencia da lista cita o conferir e some com os cinco respondidos')" -eq 1 ]`

#### AC-3301 — O assistente soma, e só soma

- **Dado** regras e respostas em `.claude/guarda.novas.json`
- **Quando** ele roda `guarda.py --somar`
- **Então** tudo entra de uma vez na lista, e o rascunho sai
- **E** nada entra, com todos os erros na tela, em cada uma das recusas da D4

Verificação:
1. `[ "$(python3 tests/guarda-lista.test.py | grep -cxF -e 'ok     somar põe tudo de uma vez e tira o rascunho')" -eq 1 ]`
2. `[ "$(python3 tests/guarda-lista.test.py | grep -cxF -e 'ok     a lista recusada fica byte a byte igual')" -eq 1 ]`

#### AC-3302 — A regra somada vale

- **Dado** uma regra somada à lista
- **Quando** o assistente tenta o comando dela, no Claude Code ou no OpenCode, direto, com `sudo`, dentro de `sh -c`, de `docker exec` ou de `ssh`
- **Então** ele é barrado, e a mensagem diz o motivo, a regra, a lista e o que fazer em vez disso

Verificação:
1. `[ "$(python3 tests/guarda-lista.test.py | grep -cxF -e 'ok     a regra somada barra nos dois assistentes e a mensagem ensina')" -eq 1 ]`

### US-3301 — Quem já usa não perde proteção

#### AC-3303 — A lista nasce com o que saiu do kit

- **Dado** um projeto da 1.9.1, em quatro casos: sem a conf, com a conf ligada, com a conf desligada e com uma conf que não vale
- **Quando** ele roda o `atualizar --aplicar`, ou o `instalar` por cima
- **Então** a lista nasce com as 12 regras, ou com 10 se a conf ligada valia, a conf sai com cópia no backup, e a tela diz as duas coisas
- **E** os casos de ferramenta que estavam na tabela da trava dão o mesmo resultado de antes
- **E** a lista que já existe fica como está

Verificação:
1. `[ "$(python3 tests/atualizar-guarda.test.py | grep -cxF -e 'ok     com a conf ligada, a lista nasce com 10 regras')" -eq 1 ]`
2. `[ "$(python3 tests/guarda-herdadas.test.py | grep -cxF -e 'ok     com a lista da herança, o resultado é o da 1.9.1')" -eq 1 ]`
3. `[ "$(python3 tests/atualizar-guarda.test.py | grep -cxF -e 'ok     a lista que já existe fica como está')" -eq 1 ]`

#### AC-3304 — A mudança chega ao colega

- **Dado** duas pessoas com o ambiente à parte, e a primeira já atualizada
- **Quando** a primeira envia e a segunda recebe
- **Então** a segunda tem a lista e não tem mais a conf

Verificação:
1. `[ "$(python3 tests/atualizar-guarda.test.py | grep -cxF -e 'ok     o colega recebe a lista e perde a conf')" -eq 1 ]`

### US-3302 — A trava não se afrouxa sem a pessoa

#### AC-3305 — O assistente não muda a lista nem as peças

- **Dado** um projeto com a trava instalada
- **Quando** o assistente tenta mudar, mover ou apagar uma peça da trava, pela edição ou por um dos jeitos comuns do terminal, nos dois assistentes
- **Então** é barrado, e no terminal a mensagem diz que quem muda é a pessoa, e que regra nova se soma pelo `--somar`
- **E** ler, copiar para fora, comparar, commitar e rodar as peças passa, e os comandos do próprio prumo também
- **E** editar o `settings.json` ou o `settings.local.json` pede o sim da pessoa, nos dois assistentes, em todo modo

Verificação:
1. `[ "$(python3 tests/guarda-pecas.test.py | grep -cxF -e 'ok     cada jeito comum de mudar uma peça barra e a mensagem ensina')" -eq 1 ]`
2. `[ "$(python3 tests/guarda-pecas.test.py | grep -cxF -e 'ok     ler, copiar para fora e os comandos do prumo passam')" -eq 1 ]`
3. `[ "$(python3 tests/deny-da-peca.test.py | grep -cxF -e 'ok     o settings.json do kit pergunta antes de gravar os dois settings')" -eq 1 ]`

#### AC-3306 — A lista quebrada barra e diz a linha

- **Dado** a lista com JSON quebrado, com uma regra fora do formato ou com marcas de junção
- **Quando** o assistente roda qualquer comando no terminal
- **Então** é barrado, com o arquivo, a linha e o que fazer, e só o `--conferir` passa

Verificação:
1. `[ "$(python3 tests/guarda-lista.test.py | grep -cxF -e 'ok     a lista quebrada barra e diz a linha')" -eq 1 ]`

#### AC-3307 — O aviso no fim da resposta

- **Dado** a lista ausente, quebrada, ou sem uma regra que o último commit tinha
- **Quando** a resposta do assistente termina, no Claude Code
- **Então** a pessoa lê uma linha por problema, e nada quando está tudo certo

Verificação:
1. `[ "$(python3 pecas/claude/hooks/aviso-travas.test.py | grep -cxF -e 'ok     a lista com problema avisa uma linha por problema, e a certa nada')" -eq 1 ]`

### US-3303 — As regras barram o que apaga e soltam o resto

#### AC-3308 — As regras valem em toda forma de escrever

- **Dado** os exemplos que barram, das 44 regras do kit e das 12 que saíram dele
- **Quando** cada um é julgado nas 20 formas da comparação (direto, com `sudo`, dentro de `sh -c`, de `ssh`, de um bloco entregue ao shell e as outras)
- **Então** todos barram
- **E** barram também ao lado de um pedaço que o leitor não lê (`ssh h '...; foo | sh'`)

Verificação:
1. `[ "$(python3 tests/guarda-destrutivo.test.py | grep -cxF -e 'ok     cada exemplo barra nas 20 formas')" -eq 1 ]`
2. `[ "$(python3 tests/guarda-destrutivo.test.py | grep -cxF -e 'ok     ao lado de um pedaço ilegível também barra')" -eq 1 ]`

#### AC-3309 — O dia a dia passa

- **Dado** os 1.283 comandos inofensivos da suíte
- **Quando** a guarda os julga
- **Então** nenhum é barrado

Verificação:
1. `[ "$(python3 tests/guarda-destrutivo.test.py | grep -cxF -e 'ok     nenhum inofensivo é barrado')" -eq 1 ]`

#### AC-3310 — A ferramenta saiu do kit

- **Dado** o kit desta versão
- **Quando** a suíte procura nome de ferramenta no que se instala
- **Então** a trava não é mais exceção, e não restam a conf, a chave dela nem o modo `--conf`

Verificação:
1. `[ "$(python3 tests/sem-stack.test.py | grep -cxF -e 'ok     a trava nao cita stack, e a conf nao existe mais')" -eq 1 ]`

## Notas técnicas

- **A pasta da execução.** Nesta máquina a trava viva é a de `pecas/`, na pasta principal: um erro no meio da edição barraria a própria sessão. As tarefas correm numa `git worktree` do branch `desenv`, e cada commit volta à pasta principal com a suíte dela verde.
- **Quem é dono de quê, no pacote `guarda/`:** `regras.py`, o formato de uma regra; `destrutivo.py`, aplicar as regras; `lista.py`, a lista do projeto (onde mora, ler, conferir, somar, avisar); `pecas.py`, quem muda as peças. O `usos.py` ganha o `visiveis()`, que os dois juízes novos usam, e o `guarda.py` só encadeia.
- **Onde a guarda acha a lista:** ao lado da pasta `hooks` em que ela está, e nunca por variável de ambiente.
- **As 12 que saem do kit:** `container-prune`, `container-rm-forca`, `container-apaga-imagem`, `container-volume-rede`, `kubectl-apaga`, `kubectl-em-massa`, `orm-remove`, `orm-schema`, `tinker-factory`, `artisan-migrate`, `artisan-semeia` e `artisan-zera`. A conf liberava a `artisan-migrate` e a `artisan-semeia`.

## Suposições

- Regra nova na lista é rara depois do segundo passo: quem soma é uma pessoa por vez.
- O assistente que instala consegue ler o projeto e dizer o que ele usa. A prova com o assistente de verdade, no fecho, confere isso.

## Limites declarados

- A trava não segura quem quer burlar. Ela impede o acidente, e a mudança numa peça aparece no git.
- O programa que mexe na peça da trava, ou apaga dado, sem citar isso no comando: a trava lê o comando, e não o que o programa faz por dentro. O assunto `atalhos` cobre os scripts do projeto que o assistente conhece.
- O código que cita uma peça e tem uma palavra de escrita é barrado, mesmo que só a leia, ou que escreva noutro arquivo: `cat`, `jq` ou o `--conferir` leem, e a ferramenta de edição escreve o outro.
- Entre a instalação e o segundo passo, os comandos das ferramentas do projeto passam.
- O texto que chega a um programa por dentro da linha (pelo cano de um laço, ou por um arquivo gravado e usado ali mesmo) não é seguido pela guarda. Para o SQL, a trava antiga segue barrando, e segue barrando à toa a mensagem de commit que cita um `DROP TABLE`, até a F3.
- Jeitos raros de trocar uma peça passam, e os 10 conhecidos estão nos casos com a letra L: por uma lista de arquivos (`xargs`), com o caminho montado em pedaços (`os.path.join`), com uma opção de valor depois do destino (`rsync … --exclude y`), com `cp -t`, ou de dentro de um contêiner.
- Sem o `.claude/` no git, não há com o que comparar, e o aviso não diz a regra que sumiu.
- O OpenCode não tem aviso no fim da resposta, para nenhum problema da trava. Quem usa só ele sabe que a lista falta pela tela do `instalar` e do `atualizar` e pelo `--conferir`. A lista quebrada barra nos dois.
- O nome trocado do programa (um link, um alias) escapa da regra.
- Achados no fecho, e deixados pela régua. Passam: o comando montado dentro de um código (`python3 -c`, `node -e`, `php -r`), guardado numa variável e rodado depois, ou posto no `crontab`; o `docker rm -fv=false`; o asterisco sozinho na pasta das peças; `git restore -WS .`; uma chave repetida no JSON da lista, que vale pela última.
- Barram à toa: `pytest`, `ruff`, `bat` e `tac` com um arquivo de `.claude/hooks` na linha; `git restore --staged .claude/settings.json`; o texto de `gcloud compute ssh vm --command='cat > x' <<EOF`.
- O `--conferir` mostra uma regra malformada por vez. Com o `safety-net.sh` editado e a pessoa mandando trocar, ele é copiado antes da `guarda/`. Com a trava editada, o ensaio do `atualizar` ainda anuncia a herança.

## Perguntas em aberto

Nenhuma. A Q-3300, respondida pelo dono em 26/12/2026: a regra de não apagar tabela, em SQL, vem pronta no prumo para todo projeto, como hoje.

## Grafo de execução

```plano
limite: 2
devs: 1
justificativa: o gargalo é o guarda.py, que as tarefas da guarda escrevem em fila; correm ao lado o deny, que é do settings.json, e a documentação, ao lado da atualização

### T-3300 — O que o leitor não lê inteiro deixa de sumir [concluida]
- refs: AC-3308
- depende: -
- escreve: pecas/claude/hooks/guarda/usos.py, tests/guarda-usos.test.py, tests/guarda-mutacao.test.py
- possui: -
- le: -
- contexto: D6. No `_ler` do usos.py, o `except NaoLi: continue` do texto dentro de outro perde o que havia ali. Nasce `visiveis(texto, pasta, programas)`, que devolve os Uso e nunca levanta NaoLi: lê como o `usos()`; se o leitor recusa a linha (`x | sh`), relê com a lista de shells vazia e abre à parte o que se entrega a cada shell; todo pedaço que não se leu passa pela mesma função, até FUNDO, e só o que nem assim se lê vira um Uso palavra por palavra, com o texto em `recebe` e `lido` falso. O `usos()` continua levantando NaoLi, porque o segredo barra o que não lê e cita o `.env`. O protótipo é o provas/guarda/usos.py; o `_ler` ganha a lista dos não lidos
- prova: ANTES, `ssh h '<comando que apaga>; foo | sh'` não mostra o comando de dentro; DEPOIS, mostra. Reprovam a versão que engole o pedaço, a que relê a linha inteira sem os shells (o bloco entregue ao `sh` ao lado de um pedaço ilegível deixa de abrir) e a que recorre sem fundo
- verifica: grep -qF 'o bloco entregue ao shell abre mesmo ao lado de um pedaço ilegível' tests/guarda-usos.test.py && grep -qF 'o texto de dentro que não se lê vira palavras' tests/guarda-usos.test.py && sh testar.sh tests/guarda-usos.test.py tests/guarda-leitor.test.py tests/guarda-segredo.test.py tests/guarda-busca.test.py tests/guarda-mutacao.test.py tests/guarda-codigo-morto.test.py
- executor: pleno
- decidir: pergunta: uma lista de não lidos que o `_ler` recebe | um Uso marcado como não lido, para o `usos()` seguir igual ao de hoje

### T-3301 — As peças da trava só mudam pela mão da pessoa, na edição de arquivo [concluida]
- refs: AC-3305
- depende: -
- escreve: pecas/claude/settings.json, pecas/opencode/plugins/safety-net.js, instalador/borda/settings.py, instalador/acoes.py, tests/settings.test.py, tests/atualizar.test.py, tests/remocao.test.py, tests/deny-da-peca.test.py, pecas/opencode/plugins/safety-net.test.mjs
- possui: -
- le: -
- contexto: D5, primeiro e terceiro itens. No `deny` do kit entram, no formato dos outros, `Edit(**/.claude/guarda.json)`, `Edit(**/.claude/hooks/guarda/**)`, `Edit(**/.claude/hooks/safety-net.sh)`, `Edit(**/.claude/hooks/trava-*.py)`, `Edit(**/.claude/hooks/prumo_frente/**)` e `Edit(**/.opencode/plugins/safety-net.js)`. No `ask`, `Edit(**/.claude/settings.json)` e `Edit(**/.claude/settings.local.json)`. O `allows_devidos` (instalador/borda/settings.py:53) já leva `allow` e `ask` a quem tem o arquivo; passa a levar também a regra do `deny` do kit cujo caminho tem `/.claude/` ou `/.opencode/`, quando nenhuma regra do `deny` do projeto a alcança (`cobre`). Vai como a do `ask`, com "deny" no lugar da lista e um rótulo no ROTULOS. Os outros 29 pares do `deny` são do projeto e não se cobram: nenhum cita essas pastas. O `remover` tira as oito, com o PERGUNTAS_DO_KIT (instalador/acoes.py:75). No OpenCode, o plugin já manda o Edit e o Write ao safety-net.sh, que lê o `deny`; os dois settings entram na lista de quem pergunta (`DE_SERVIDOR`, que muda de nome), comparados pelo fim do caminho (`.claude/settings.json`), e a mensagem do "Move to" deixa de falar só de servidor
- prova: ANTES, o `atualizar --aplicar` num projeto da 1.9.1 deixa o `deny` sem as peças, e o edit do OpenCode grava o `.claude/guarda.json` e o `.claude/settings.json` sem perguntar; DEPOIS, as seis linhas entram, o edit da lista é barrado e o do settings pergunta. Reprovam a versão que leva os 29 pares que o projeto tirou, a que repõe a linha que o `deny` dele já cobre, a que pergunta em todo `settings.json` de outra pasta e a que deixa regra do kit depois do `remover`
- verifica: grep -qF 'o deny das peças chega a quem já tem o settings.json' tests/settings.test.py && grep -qF 'o deny que o projeto tirou não volta' tests/settings.test.py && grep -qF '.claude/settings.json' pecas/opencode/plugins/safety-net.test.mjs && grep -qF 'guarda.json' pecas/opencode/plugins/safety-net.test.mjs && sh testar.sh tests/settings.test.py tests/deny-da-peca.test.py tests/atualizar.test.py tests/atualizar-sem-escrita.test.py tests/atualizar-caracterizacao.test.py tests/remocao.test.py tests/remocao-sobras.test.py pecas/opencode/plugins/safety-net.test.mjs
- executor: mecanico

### T-3302 — As regras do kit em dado, e o juiz que as aplica [concluida]
- refs: AC-3308, AC-3309
- depende: T-3300
- escreve: pecas/claude/hooks/guarda/regras.py, pecas/claude/hooks/guarda/destrutivo.py, pecas/claude/hooks/guarda/guarda.py, pecas/claude/hooks/guarda/adaptador.py, pecas/claude/hooks/guarda/dados/programas.json, pecas/claude/hooks/guarda/dados/regras/arquivos.json, pecas/claude/hooks/guarda/dados/regras/codigo.json, pecas/claude/hooks/guarda/dados/regras/git.json, pecas/claude/hooks/guarda/dados/regras/rede.json, pecas/claude/hooks/guarda/dados/regras/sql.json, pecas/claude/hooks/safety-net.test.sh, tests/guarda/casos/matriz.txt, tests/guarda-destrutivo.test.py, tests/guarda-entrada.test.py, tests/guarda-casos.test.py, tests/guarda-dados.test.py, tests/guarda-mutacao.test.py, tests/guarda-tempo.test.py
- possui: -
- le: -
- contexto: D1, D2 e D11. As 44 regras são as do provas/guarda/regras/kit, e o juiz, o provas/guarda/destrutivo.py dividido em dois: `regras.py` lê e valida um arquivo de regras e diz o arquivo, a regra e o campo do erro; `destrutivo.py` julga os Uso do `visiveis`. Regra com campo que não existe, valor de tipo errado, regex que não compila, ou sem exemplo dos dois lados não carrega. O guarda.py passa a ter dois juízes na mesma chamada, o segredo e o destrutivo, com o PRAZO de hoje; a mensagem do prazo deixa de falar só do segredo. O adaptador põe na mensagem a linha "Em vez disso", quando a regra a tem, e a regra e a lista no motivo. O `--casos` e o `--explicar` julgam pelos dois. No programas.json, `-S` e `-G` entram no `so_texto.opcoes.git`, com um caso P de cada na matriz (`git log -S.env` é busca de texto; decisão do dono de 16/12/2026). O teste gera, dos exemplos, as 20 formas do provas/diferencial.py. A trava antiga segue inteira atrás, e 22 dos 1.069 casos do safety-net.test.sh, que cobram a mensagem dela, passam a cobrar a da guarda, que responde antes (rodar com `bash`)
- prova: ANTES, `git push origin +main` passa pela guarda; DEPOIS, barra e diz a regra. Reprovam a versão que aplica a regra ao texto que só se mostra (`echo`, mensagem de commit, texto gravado em arquivo), a que casa opção depois do `--`, a que aceita regra sem exemplo e a que cala o motivo
- verifica: grep -qF 'cada exemplo barra nas 20 formas' tests/guarda-destrutivo.test.py && grep -qF 'nenhum inofensivo é barrado' tests/guarda-destrutivo.test.py && grep -qF 'regra sem exemplo não carrega' tests/guarda-destrutivo.test.py && sh testar.sh tests/guarda-destrutivo.test.py tests/guarda-entrada.test.py tests/guarda-casos.test.py tests/guarda-dados.test.py tests/guarda-mutacao.test.py tests/guarda-codigo-morto.test.py tests/guarda-tempo.test.py tests/arquitetura.test.py pecas/claude/hooks/safety-net.test.sh
- executor: pleno
- decidir: pergunta: o segredo e o destrutivo lerem a linha cada um | uma leitura só, passada aos dois, sem mudar o que o segredo barra no que não lê
- justificativa_pleno: as regras em JSON vêm prontas das provas; o trabalho é o juiz, a mensagem e os testes, que mudam juntos

### T-3303 — No terminal, quem cita uma peça da trava só lê [concluida]
- refs: AC-3305
- depende: T-3301, T-3302
- motivo_depende: o teste das peças cobra a linha de cada uma no `deny`, que a T-3301 põe
- escreve: pecas/claude/hooks/guarda/pecas.py, pecas/claude/hooks/guarda/dados/pecas.json, pecas/claude/hooks/guarda/guarda.py, tests/guarda/casos/pecas.txt, tests/guarda-pecas.test.py, tests/guarda-codigo-morto.test.py, tests/guarda-mutacao.test.py
- possui: -
- le: -
- contexto: D5, do segundo item em diante. O protótipo é o provas/guarda/pecas.py, com a tabela em provas/guarda/dados/pecas.json e os 138 casos em provas/pecas-casos.txt, que vão para tests/guarda/casos/pecas.txt (B barra, P passa, L passa e é limite declarado). A raiz é a pasta do projeto desta guarda; se ela não está numa `.claude/hooks/guarda`, o juiz não roda. O `$(pwd)/x` e o `$(git rev-parse --show-toplevel)/x` são a pasta do projeto, e a de um `mktemp` não é. O texto que o motor não leu como comando (o `lido` falso da T-3300) é código ou prosa, e não conta. A tabela diz as peças, quem só lê, a opção que faz o leitor escrever (`sed -i`, `tar -x`), quem copia, quem roda código, os comandos do git que trocam o arquivo e os programas do prumo. A mensagem diz que quem muda é a pessoa, que regra nova se soma pelo `--somar`, e que o resto se muda pela edição, que pergunta. Um teste cobra que cada linha do `deny` da T-3301 cai numa peça da tabela, e que os dois settings estão no `ask`. As chaves da tabela que são nome de programa entram no MAPAS do guarda-codigo-morto.test.py. Forma rara que aparecer na execução vira uma linha L nos casos, e não código
- prova: ANTES, 54 dos 60 casos que barram passam na trava da 1.9.1; DEPOIS, nenhum, e os 68 que têm de passar passam. Reprovam a versão que olha só o nome escrito (`cd .claude && rm guarda.json`), a que solta a cópia para a pasta (`cp guarda.json .claude/`), a que barra a cópia para fora, a que barra a peça de outra pasta, a que barra o heredoc que só lê e a que barra o `atualizar --trocar` do prumo
- verifica: grep -qF 'a peça citada depois de um cd' tests/guarda-pecas.test.py && grep -qF 'a cópia noutra pasta não é peça' tests/guarda-pecas.test.py && grep -qF 'a cópia para a pasta das peças barra' tests/guarda-pecas.test.py && grep -qF 'os comandos do prumo passam' tests/guarda-pecas.test.py && sh testar.sh tests/guarda-pecas.test.py tests/guarda-destrutivo.test.py tests/guarda-entrada.test.py tests/guarda-mutacao.test.py tests/guarda-codigo-morto.test.py tests/guarda-tempo.test.py tests/arquitetura.test.py
- executor: pleno
- decidir: pergunta: a lista de quem só lê nesta tabela | a que a guarda já tem (`so_olha`, `padrao`), com o que falta somado, para não manter duas
- justificativa_pleno: o juiz, a tabela e os casos se provam no mesmo teste; a tabela e os casos vêm prontos das provas

### T-3304 — A lista do projeto: conferir, somar e avisar [concluida]
- refs: AC-3300, AC-3301, AC-3302, AC-3306
- depende: T-3303
- escreve: pecas/claude/hooks/guarda/lista.py, pecas/claude/hooks/guarda/guarda.py, pecas/claude/guarda.json, pecas/claude/settings.json, pecas/claude/.gitignore, maquina.json, instalador/pendencias.py, tests/guarda-lista.test.py, tests/guarda-entrada.test.py, tests/guarda-mutacao.test.py, tests/instalar-pendencias.test.py, tests/instalacao.test.sh, pecas/opencode/plugins/safety-net.test.mjs
- possui: -
- le: -
- contexto: D3, D4, D8 e D10. O modelo `pecas/claude/guarda.json` vira a instância `.claude/guarda.json`, com `leia` (uma linha: quem muda é a pessoa, no editor; o assistente soma pelo `--somar`), `assuntos` com o marcador `__O_QUE_O_PROJETO_USA__` nos cinco, e `regras` vazia; o marcador é a lacuna dela no maquina.json. O `lista.py` acha a lista ao lado da pasta `hooks`, soma as regras dela às do kit no julgamento, e barra tudo quando ela não se lê, menos o `--conferir` sozinho na linha. `--conferir`: um assunto por linha, os problemas, os exemplos rodados e, se falta resposta, o que procurar em cada assunto, o formato com uma ferramenta inventada e os dois passos; sai 1 enquanto faltar algo. `--somar`: a D4. `--aviso`: só as linhas da D10, e sai 0. O allow do kit ganha os três comandos. O rascunho entra no .gitignore da pasta. A pendência do instalador deixa de dizer "preencha" nesta instância e diz o comando. A instância vale para os dois assistentes, e o tests/instalacao.test.sh (:155), que compara a lista exata do `.claude` só com o OpenCode, ganha o nome dela
- prova: ANTES, não há lista; DEPOIS, a regra somada barra nos dois assistentes. Cada recusa da D4 tem um caso, e a lista fica byte a byte igual em todos. Reprovam a versão que grava antes de conferir, a que para no primeiro erro, a que troca regra existente, a que segue link ao gravar e a que trata a lista quebrada como vazia
- verifica: grep -qF 'a lista recusada fica byte a byte igual' tests/guarda-lista.test.py && grep -qF 'os erros saem todos de uma vez' tests/guarda-lista.test.py && grep -qF 'a lista quebrada barra e diz a linha' tests/guarda-lista.test.py && grep -qF 'a lista ausente vale as do kit' tests/guarda-lista.test.py && sh testar.sh tests/guarda-lista.test.py tests/guarda-entrada.test.py tests/guarda-pecas.test.py tests/guarda-mutacao.test.py tests/guarda-codigo-morto.test.py tests/guarda-tempo.test.py tests/instalar-pendencias.test.py tests/instalar-passos.test.py tests/instalacao.test.sh tests/manifesto.test.py tests/settings.test.py tests/atualizar.test.py tests/atualizar-caracterizacao.test.py tests/empacotamento.test.sh tests/arquitetura.test.py pecas/opencode/plugins/safety-net.test.mjs
- executor: pleno
- decidir: pergunta: a linha do erro de uma regra fora do formato achada pelo texto do `id` | pela posição que o json devolve, para a pessoa ir direto ao lugar
- justificativa_pleno: a lista, os três modos e a instância nascem do mesmo formato e se provam juntos; só o modelo e o .gitignore são mecânicos

### T-3305 — A atualização cria a lista com o que saiu do kit [concluida]
- refs: AC-3303, AC-3304
- depende: T-3304
- motivo_depende: a herança escreve no formato da lista e parte do modelo dela, que nascem na T-3304
- escreve: instalador/borda/heranca.py, instalador/guarda-herdada.json, atualizar.py, instalar.py, instalador/previsao.py, tests/atualizar-guarda.test.py, tests/instalar-ja-instalado.test.py
- possui: -
- le: -
- contexto: D7. As 12 regras estão em provas/guarda/regras/projeto, com os ids das Notas técnicas, e vão para o `guarda-herdada.json`, que é dado do instalador e não se instala. `heranca.py`: `deve(proj)`, verdade quando a trava já estava no projeto e a lista não; `herdar(proj, ...)`, chamada depois que a instância nasce do modelo (atualizar.py:156 e a cópia do instalar.py), que põe as regras, lê a conf com a regra de hoje (vale inteira ou não vale), tira a conf com cópia no backup e devolve as linhas da tela. A detecção roda antes de qualquer escrita: depois dela, a trava já está lá em todo projeto. No ambiente à parte, a saída da conf vai pelo mesmo caminho da peça aposentada. Os cinco assuntos ficam sem resposta, e a tela os conta entre as lacunas
- prova: ANTES, o projeto com a conf ligada roda o migrate, e o da conf desligada não; DEPOIS, o mesmo. Reprovam a versão que cria a lista vazia no `instalar` por cima, a que ignora a conf, a que toma por ligada a conf que não vale, a que mexe na lista que já existe e a que deixa a conf voltar pelo ambiente
- verifica: grep -qF 'com a conf ligada, a lista nasce com 10 regras' tests/atualizar-guarda.test.py && grep -qF 'a conf que não vale não libera' tests/atualizar-guarda.test.py && grep -qF 'instalar por cima da 1.9.1 também herda' tests/atualizar-guarda.test.py && grep -qF 'a lista que já existe fica como está' tests/atualizar-guarda.test.py && grep -qF 'o colega recebe a lista e perde a conf' tests/atualizar-guarda.test.py && sh testar.sh tests/atualizar-guarda.test.py tests/atualizar.test.py tests/atualizar-sem-escrita.test.py tests/atualizar-caracterizacao.test.py tests/instalar-ja-instalado.test.py tests/ambiente-some-da-pasta.test.py tests/empacotamento.test.sh tests/arquitetura.test.py
- executor: pleno
- decidir: pergunta: a herança como mais uma ação do plano de cópias | como passo próprio depois das cópias, para a previsão do instalar também a contar
- justificativa_pleno: os dois caminhos (instalar e atualizar) chamam a mesma função e se provam no mesmo teste; o JSON das regras é cópia das provas

### T-3306 — O segundo passo e a documentação [concluida]
- refs: AC-3300
- depende: T-3304
- motivo_depende: a documentação descreve os três modos, e o teste dela os roda
- escreve: COMO-REPLICAR.md, ATUALIZAR.md, docs/DOCUMENTACAO.md, pecas/spec/templates/ambiente-ia.md, tests/doc-comandos.test.py
- possui: -
- le: -
- contexto: D3, D4, D5, D8 e os Limites. No COMO-REPLICAR.md, a linha da conf (:75) sai, e a tabela de lacunas do Passo 6 (:319-343) ganha a da lista: rodar o `--conferir` e seguir o que ele pede. No ATUALIZAR.md (:266), a linha da conf passa a dizer que ela saiu, onde está a cópia e que a lista nasceu sozinha. Na DOCUMENTACAO, a 10.1 perde o texto da conf (:1143) e a 10.1B passa a explicar as duas listas, os campos de uma regra com um exemplo, os modos `--conferir`, `--somar` e `--aviso`, o que a lista quebrada faz, quem muda o quê, os limites e a régua do Contexto: o que a trava promete e o que não promete. A 10.1C ganha os dois settings entre os arquivos que perguntam antes de gravar. No ambiente-ia.md (:215, :253, :284), a conf vira a lista, e entra a regra de somar quando o projeto passa a usar ferramenta nova. O doc-comandos.test.py cobra os três modos e os nomes dos campos na 10.1B. Texto para quem chega: frases curtas, sem nome interno sem explicação
- prova: quem segue o COMO-REPLICAR.md num projeto novo chega ao `--conferir` e termina com os cinco assuntos respondidos. Reprovam a documentação que cita campo ou modo que não existe e a que ainda manda criar a conf
- verifica: ! grep -rqF 'safety-net.conf' COMO-REPLICAR.md docs/DOCUMENTACAO.md pecas/spec/templates/ambiente-ia.md && grep -qF 'guarda.json' ATUALIZAR.md && grep -qF -- '--conferir' COMO-REPLICAR.md && grep -qF -- '--somar' docs/DOCUMENTACAO.md && sh testar.sh tests/doc-comandos.test.py tests/doc-ambiente.test.py tests/sem-stack.test.py tests/instalacao.test.sh
- executor: pleno
- decidir: pergunta: um exemplo de regra na DOCUMENTACAO com ferramenta inventada, igual ao da tela | com o git, que todo leitor conhece

### T-3307 — A ferramenta e a conf saem da trava antiga [concluida]
- refs: AC-3303, AC-3307, AC-3310
- depende: T-3305, T-3306
- motivo_depende: as seções só saem depois que a atualização leva as regras ao projeto, e a frase dos documentos sai junto da exceção no teste
- escreve: pecas/claude/hooks/safety-net.sh, pecas/claude/hooks/safety-net.test.sh, pecas/claude/hooks/safety-net.fixtures.txt, pecas/claude/hooks/aviso-travas.py, pecas/claude/hooks/aviso-travas.test.py, pecas/claude/hooks/guarda/segredo.py, pecas/claude/hooks/guarda/dados/programas.json, pecas/opencode/plugins/safety-net.test.mjs, tests/guarda/casos/herdadas.txt, tests/guarda/casos/matriz.txt, tests/guarda-herdadas.test.py, tests/sem-stack.test.py, tests/doc-ambiente.test.py, tests/instalacao.test.sh, tests/atualizacao-pacote.test.sh, README.md, docs/LEIA-ME.md, docs/DOCUMENTACAO.md
- possui: -
- le: -
- contexto: D9 e D10. Do safety-net.sh saem a conf inteira (:27-92, com o `--conf`), as liberações do framework (:1441 e :1444-1448), a seção do Docker e a do kubectl (:1648-1662), e a do ORM e a do framework (:1680-1705). O SQL (:1664-1678) e o resto não mudam. Os casos dessas seções saem da tabela de fábrica e vão para tests/guarda/casos/herdadas.txt, com os do teste em função; o guarda-herdadas.test.py os roda pela trava inteira com a lista da herança, com e sem as duas da conf, e o resultado é o da 1.9.1. O aviso-travas.py troca a chamada do `--conf` pela do `guarda.py --aviso`. O `sail` sai dos lançadores, e a matriz ganha o caso da D12 (`sail exec app ls .env` barra). No sem-stack.test.py saem as exclusões da trava e a frase dos três documentos, que sai deles e do doc-ambiente.test.py (:253) também; o exemplo da docstring do segredo.py (:13) deixa de citar framework; entra a do guarda-herdada.json, com o motivo
- prova: ANTES, a trava de fábrica barra o Docker num projeto sem lista; DEPOIS, não barra, e com a lista da herança o resultado dos casos é o mesmo da 1.9.1. Reprovam a versão que tira uma seção a mais (a do SQL, a do cano para o shell) e a que deixa a leitura da conf para trás
- verifica: ! grep -rqE 'BANCO_NASCE_DE_MIGRATION|safety-net\.conf|--conf\b' pecas/claude/hooks/safety-net.sh pecas/claude/hooks/aviso-travas.py && ! grep -qiE 'artisan|kubectl' pecas/claude/hooks/safety-net.sh && grep -qF 'com a lista da herança, o resultado é o da 1.9.1' tests/guarda-herdadas.test.py && sh testar.sh tests/guarda-herdadas.test.py tests/sem-stack.test.py tests/guarda-segredo.test.py tests/guarda-tempo.test.py pecas/claude/hooks/safety-net.test.sh pecas/claude/hooks/aviso-travas.test.py pecas/opencode/plugins/safety-net.test.mjs tests/instalacao.test.sh tests/atualizacao-pacote.test.sh tests/doc-comandos.test.py tests/doc-ambiente.test.py
- executor: pleno
- decidir: pergunta: os casos em função que citam ferramenta migrarem para a tabela herdadas.txt | ficarem em função no teste novo, quando dependem da pasta em que rodam
- justificativa_pleno: a remoção, os casos e as exceções mudam no mesmo commit, para a suíte não ficar vermelha no meio; não há repetição para o mecânico
```

## Rollback

A 1.9.1 não conhece a lista e a ignora. Quem voltar a ela tem de novo as regras de ferramenta na trava, e a conf, que está no backup, volta à mão se fizer falta: sem ela, a 1.9.1 barra a migration.

## Fecho

- `sh testar.sh` inteiro verde num clone limpo, e o CI verde nas três máquinas.
- A comparação das 1.540 formas e as bases públicas do parecer de novo, com o código final: nenhum comando das seções que saíram passa a mais, e os furos nas bases não passam dos 18 do protótipo.
- 2 juízes de trava e segurança no diff, com casos rodados: um tenta passar um comando que apaga e afrouxar a lista; o outro tenta trabalhar um dia comum e ser barrado à toa. Os dois recebem a régua do Contexto: forma rara é limite escrito, e não outra rodada.
- Pela porta do `npx`: da 1.9.1 para o pacote montado, com a conf ligada e desligada, nos dois assistentes; e uma instalação nova.
- O segundo passo com o assistente de verdade, em dois projetos de exemplo com ferramentas diferentes: as listas saem completas, as regras barram o que apaga nas ferramentas deles, e o dia a dia passa. O gasto, de até US$ 3, foi aprovado pelo dono em 26/12/2026.
- As provas deste plano saem no fim: o protótipo vira código, e os casos viram testes.

## Conferência

Painel: 2 juízes · coerência e execução · trava e segurança, em 26/12/2026

- coerência e execução · juiz-medio · 0 BLOQUEIA, 3 CORRIGE, 2 NOTA
- trava e segurança · juiz-medio · 3 BLOQUEIA, 2 CORRIGE, 1 NOTA

Aceitos: todos, cada um reproduzido antes.
Rebatidos: nenhum.
Fechamento: juiz-medio · não fecha. Ele achou mais um jeito de trocar uma peça, com a opção depois do destino (`cp x .claude/guarda.json -f`). Corrigido, e está nos casos.
Ao dono: os achados, quase todos de forma rara, tinham levado o protótipo a um módulo novo e a 345 linhas de código. O dono pôs a régua do Contexto, e o plano foi cortado: saíram a tarefa e a decisão de seguir o texto por dentro da linha, a junção de conflito pelo `--somar` e o juiz das peças longo. Ficaram dos achados os comandos do próprio prumo, a cópia para a pasta das peças, a opção depois do destino, o sim da pessoa no `settings.json` e os testes que faltavam no `escreve`. O corte não passou por outra rodada: foi conferido com os casos, com a comparação das 1.540 formas e com o validador.

## Comunicados

## Execução

- As 8 tarefas saíram de 26 a 27/12/2026, do 6b87f26 ao 5ff8da4, e as correções do fecho, do a1ae7e2 ao 221da65.
- Desvio da T-3301: subiu de `mecanico` para `pleno`.
- Desvio da T-3305: a lista herdada nasce antes das cópias, porque depois delas a lista do modelo, vazia, já existe.
- MONTAGEM, T-3301: o `tests/atualizar-sem-escrita.test.py` só passa com o `settings.json` já no commit, e a tarefa não dizia.
- MONTAGEM, T-3302: o `escreve` e o `verifica` não tinham o `tests/guarda-segredo.test.py`, que a mudança alcança.
- MONTAGEM, T-3304: o `escreve` citava `pecas/claude/.gitignore`, e o arquivo é `pecas/claude/gitignore`.
- Depois do fechamento, em 27/12/2026: a regra da worktree voltou a barrar só a forma forçada, como na 1.9.1. Sem a força, o git recusa a que tem mudança, os commits ficam, e o `assumir` do próprio kit manda removê-la assim. O juiz das novidades (juiz-medio, 5 CORRIGE, todos aceitos) achou a barreira.
- A base pública de 975 casos do parecer não existe mais em disco, nem a lista dos 18 furos. No lugar da conta de furos, os textos dos testes dos dois projetos (cc-safety-net e nah) foram baixados de novo e passados pelas duas travas, à procura do que a 1.9.1 barrava e a nova solta.

Conferência do fecho, em 27/12/2026, no 5ff8da4, com casos rodados:

Painel: 2 juízes · passar um comando que apaga · trabalhar um dia comum

- passar um comando que apaga · juiz-forte · 1 BLOQUEIA, 1 CORRIGE, 6 NOTA
- trabalhar um dia comum · juiz-forte · 0 BLOQUEIA, 4 CORRIGE, 4 NOTA

Aceitos: o BLOQUEIA, que era o bloco entregue ao `ssh`, ao `su` e ao `sudo -i`, barrado na 1.9.1 e solto aqui; os 5 CORRIGE, entre eles o `SELECT *` barrado num projeto com `opencode.json`; e das NOTA, a ordem da cópia, a conf de quem mantém a trava editada, a sobra do Docker na trava antiga e dois textos. As outras são os limites do fecho, acima.
Rebatidos: nenhum.
Fechamento, em 27/12/2026, no 221da65, sobre as correções: juiz-forte · fecha · 0 BLOQUEIA, 0 CORRIGE, 4 NOTA. Ele comparou 2.271 comandos entre o 5ff8da4 e o 221da65, com os 1.234 inofensivos: nenhum comando comum passou a barrar. As NOTA são os limites do fecho, e mais uma forma rara que passa: `sudo -iu deploy <<EOF`.
Ao dono: nada.

Provas no 221da65:

- `sh testar.sh` inteiro verde num clone limpo, 175 harnesses, e o CI verde nas três máquinas.
- As 1.540 formas, pela trava inteira e com a lista herdada: 1.408 barradas nas duas, 132 só na nova, nenhuma solta.
- Das bases públicas, 2.400 textos numa amostra regular de 17.826: 1 solto, o `docker rm -fv=false`.
- Pela porta do `npx`, da 1.9.1 publicada para o pacote montado: 221 conferências em 11 casos, nenhuma falha.
- O segundo passo com o Claude Code de verdade (Sonnet), numa loja em Node e num sistema em Python: cinco assuntos respondidos nos dois, 8 e 15 regras. Dos comandos escolhidos antes, 22 de 22 que apagam barrados e 40 de 40 do dia a dia passando. No segundo projeto, a pessoa precisou dizer "pode somar". O gasto foi de US$ 1,70, com as rodadas em que a bancada recusava a gravação. Dali veio a frase da ajuda sobre o programa que só apaga.
