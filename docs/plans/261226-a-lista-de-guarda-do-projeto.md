# A lista de guarda de cada projeto, e as regras da trava em dado

> 26/12/2026 · kit `prumo` · arquivo vivo · status: proposto · devs: 1 ·
> Executa a F2 do parecer [161226-guarda-de-comandos](161226-guarda-de-comandos.md), que o dono aprovou em 16/12/2026. O porquê, o estudo e as decisões dele estão lá.
> Lema: a trava aprende as ferramentas do projeto, e só a pessoa a afrouxa.
> Linha de base: `sh testar.sh` verde no commit em que o plano for aprovado.

pode sair: sim — é a 1.10.0, sozinha. A F3, que aposenta a trava antiga, vem depois, numa versão própria.

## Contexto

A trava de comandos é um arquivo de shell de 1.736 linhas. Ela já vem conhecendo os comandos que apagam dado no Docker, no kubectl e num framework PHP, e não conhece os de nenhuma outra ferramenta. Comando novo pede código novo no kit. Quem precisa liberar a migration cria à mão um arquivo à parte, o `safety-net.conf`.

O dono decidiu em 20/12/2026 que o prumo é genérico: o que é de uma ferramenta sai do kit e vai para uma lista do projeto, que o assistente monta no segundo passo da instalação.

Medido em 26/12/2026 com a trava da 1.9.1 e com o protótipo. Os comandos entram como texto, e nenhum é executado:

| O que | Na 1.9.1 | Com o protótipo |
|---|---|---|
| 10 comandos que apagam dado (`docker compose down -v`, `terraform destroy`, `prisma migrate reset`, `redis-cli flushall`, `aws s3 rm --recursive`, `sail artisan migrate:fresh` e outros) | passam os 10 | barram os 10, com a regra na lista do projeto |
| 120 jeitos de mudar ou apagar uma peça da trava pelo terminal (`sed -i`, `cp`, `rm`, `>`, `python3 -c`) | passam 111 | passa nenhum |
| 1.540 casos: os comandos que saem da trava antiga, cada um em 20 formas de escrever | barra 1.408 | barra os mesmos, e mais 132 |
| 64 jeitos de um SQL ou um script chegar a um programa (a opção colada, o laço ligado por `\|`, o arquivo gravado e usado na mesma linha) | barra 63 | barra os 64 |
| 54 textos que só citam um comando (mensagem de commit, arquivo gravado, busca) | barra 40 | barra nenhum |
| 1.283 comandos do dia a dia | barra nenhum | barra nenhum |
| Tempo de uma chamada da guarda, em 240 pares | 38 ms | 9 ms a mais |

O protótipo, as 91 regras e os casos estão em [provas/](261226-a-lista-de-guarda-do-projeto/provas), e o [montar.sh](261226-a-lista-de-guarda-do-projeto/provas/montar.sh) monta a pasta em que cada medida se repete. Nos 1.540 casos, 80 citam o `.env`: quem os barra é o juiz do segredo, que fica como está.

## Alternativas medidas e deixadas

- **O kit trazer uma lista pronta por ferramenta.** São as 47 regras do protótipo que não ficam no kit. O dono decidiu que o kit não conhece ferramenta, e uma lista pronta envelhece no kit enquanto o projeto muda.
- **O instalador descobrir as ferramentas pelos arquivos do projeto.** Um arquivo que ele não conhece vira falta de proteção sem aviso. Quem lê o projeto é o assistente, e a tela diz o que ficou sem resposta.
- **O assistente editar a lista, com a pessoa aprovando a edição.** Quem aprova uma edição de JSON não vê que uma regra saiu. Somar por um comando que confere cada exemplo não deixa tirar nada.
- **A lista quebrada valer como lista vazia.** O projeto perderia a proteção sem ninguém notar até o fim da resposta. A trava que falha não libera.
- **Proteger, pelo terminal, tudo o que o `deny` proíbe editar.** Barraria `docker compose -f docker-compose.prod.yml up`, porque o arquivo do Docker está no `deny`. Fica para a F3, com o juiz dos arquivos intocáveis.
- **Procurar o SQL na linha inteira, como hoje.** É simples e barra à toa: 40 dos 54 textos que só citam um comando.
- **Uma tabela com o destino de cada programa que copia, extrai ou baixa.** Acertava 11 formas raras a mais, com 120 linhas e as opções de 13 programas. A pasta inteira valer como peça diz o mesmo numa frase.
- **Reler sem os shells a linha inteira que o leitor não lê.** Foi a primeira versão do protótipo. A comparação achou o furo: um pedaço ilegível fazia o resto da linha escapar.

## Fora de escopo

- As outras partes da trava antiga (git, arquivos, código, cano para o shell, arquivo intocável e cópia do kit) seguem atrás da guarda até a F3.
- Mudar o que a trava barra hoje: `git branch -d` e `git restore --staged .claude/x` seguem barrados.
- Copiar, empacotar ou enviar a pasta inteira, que leva o `.env` junto, e o `dotenv -- tail -f .env`: entram antes de a trava antiga sair, na F3.
- Uma tabela de programas por projeto (D12).

## Decisões

- **D1. Duas listas, um formato.** O kit traz o que é igual em todo projeto: apagar arquivo, git, código que apaga, baixar e rodar, e SQL. São 44 regras. O que é de uma ferramenta vai para a lista do projeto, `.claude/guarda.json`. O SQL fica no kit porque é a mesma linguagem em todo banco; quem confirma é o dono (Q-3300).
- **D2. A regra é dado, com exemplo.** Ela barra quando todos os campos que tem casam, e em cada campo basta um dos valores:
  - `programa`: o nome do programa, com `*`. Sozinho, só vale quando o programa é o próprio comando;
  - `subcomando`: palavras nesta ordem depois do programa, pulando opção (`volume rm`);
  - `opcoes`: uma de cada grupo. `-r` vale dentro de `-rf`, e o `*` cobre a abreviação (`--r*`);
  - `argumentos`: uma palavra em qualquer lugar depois do programa, com `*`;
  - `texto`: regex sobre o que se entrega ao programa, só para SQL e código;
  - `para_o_shell`: a saída do programa vai a um shell;
  - `exceto`: a regra não vale quando todos os operandos casam com este padrão.

  Toda regra tem `id`, `motivo`, pelo menos um exemplo que `barra` e um que `passa`; o `em_vez` é opcional. O exemplo que passa usa o mesmo programa: é ele que mostra que a regra não barra demais. O mesmo código lê as duas listas.
- **D3. A lista que não se lê barra.** Com JSON quebrado, regra fora do formato ou marcas de junção, todo comando do terminal é barrado, e a mensagem diz o arquivo, a linha e o que fazer. Só passam o `--conferir` e o `--somar` da guarda. A lista que não existe não é falha: valem as regras do kit, e o aviso do fim da resposta diz isso. O dono aceitou em 20/12/2026 o projeto sem a lista até o segundo passo.
- **D4. O assistente soma, e só soma.** Ele escreve as regras e as respostas em `.claude/guarda.novas.json` e roda `python3 .claude/hooks/guarda/guarda.py --somar`. Entra tudo ou nada, e os erros saem todos de uma vez. O comando recusa:
  - o exemplo que devia barrar e não barra por esta regra;
  - o exemplo que devia passar e é barrado, desta regra ou de outra que já estava;
  - a regra sem exemplo, com campo que não existe, ou com o `id` de uma do kit;
  - o `id` que já está na lista com outro conteúdo: quem muda regra é a pessoa.

  O que entra é gravado de uma vez, em ordem de `id`, sem seguir link, e o rascunho sai. Com marcas de junção na lista, o mesmo comando junta os dois lados, porque os dois só somaram; a mesma regra com dois conteúdos fica para a pessoa.
- **D5. As peças da trava só mudam pela mão da pessoa.** São a lista, a pasta `guarda/`, o `safety-net.sh`, os `trava-*.py`, a pasta `prumo_frente/` e o plugin do OpenCode.
  - Nas ferramentas de arquivo, uma linha `Edit(...)` no `deny` para cada uma. Ela vale nos dois assistentes, e a atualização a acrescenta a quem já tem o `settings.json`.
  - No terminal, o comando que cita uma peça só passa se o programa só lê, se é a própria peça que roda, ou se é um comando do git que não troca o arquivo da pasta. Código que cita a peça passa quando não tem nada que escreva. De quem copia, só o destino conta.
  - A pasta em que uma peça mora vale como peça para quem tira, copia, extrai ou baixa. Para pôr outro arquivo ali, o destino diz o nome dele: `cp a.md .claude/a.md`.
  - O `settings.json` e o `settings.local.json` desligam a trava inteira. No terminal, valem como peça. Na edição, os dois assistentes passam a pedir o sim da pessoa em todo modo, como já fazem com o arquivo de servidor. Hoje o OpenCode grava sem perguntar, e no Claude Code depende do modo.
  - Valem as peças vivas, as da pasta do projeto desta guarda. A cópia noutra pasta não é peça, e neste repositório, onde a guarda roda de `pecas/`, nada disto se aplica.
- **D6. O que o leitor não lê inteiro não some.** Hoje ele ignora, sem avisar, o texto de dentro que não consegue ler. A guarda passa a reler só o pedaço que falhou, e o que nem assim se lê é conferido palavra por palavra. O juiz do segredo não muda.
- **D7. Quem já usa não perde regra.** Onde a trava já estava e a lista não, o `atualizar` e o `instalar` por cima criam a lista com as 12 regras que saíram do kit, inclusive as de ferramenta que o projeto não usa: elas não disparam, e escolher traria risco. Com a `BANCO_NASCE_DE_MIGRATION=1` valendo na conf, a lista nasce sem as duas que ela liberava. A conf sai, com cópia no backup, e a tela diz as duas coisas. No ambiente à parte, a saída da conf é avisada ao ambiente, para não voltar. A lista que já existe não é tocada.
- **D8. O segundo passo pergunta por assunto, e não por produto.** São cinco: `banco` (o banco, a fila, o cache, a busca, e os comandos do framework que mexem nos dados), `conteiner`, `nuvem`, `publicacao` e `atalhos` (os scripts do próprio projeto que fazem algum dos outros, como um `db:reset`). Cada um recebe o que o projeto usa, ou "não usa". A instrução mora no `--conferir`, ao lado do código que confere, e o `COMO-REPLICAR.md` só manda rodá-lo. O exemplo da tela usa uma ferramenta que não existe, para não virar resposta copiada.
- **D9. O que sai da trava antiga.** As seções do Docker, do kubectl, do SQL, do ORM e do framework, a conf, o modo `--conf` e a chave dela. Do `programas.json`, sai o `sail`.
- **D10. O aviso no fim da resposta.** Uma linha para cada problema: a lista não existe, a lista não se lê, ou perdeu regra em relação ao último commit, dizendo qual. Com tudo certo, nada. Quem tira regra é a pessoa, e o aviso conta à equipe.
- **D11. A mensagem de bloqueio ensina.** Diz o motivo, a regra, de qual lista ela veio e o que fazer em vez disso.
- **D12. A lista do projeto só tem regra que barra.** O parecer previa também as tabelas de programas nas duas listas. Um programa declarado por engano como leitor ou lançador afrouxaria o juiz do segredo, e assim a lista não afrouxa nada. O efeito, que vai às novidades: `sail exec app ls .env` passa a barrar.
- **D13. O texto é conferido onde ele chega.** A trava antiga procura o SQL na linha inteira, e por isso barra até a mensagem de commit. A guarda confere o texto que a linha entrega a um programa, venha da opção colada (`-e"…"`), do grupo ou laço ligado por `|`, da substituição (`$(…)`) ou do arquivo que a própria linha gravou e em seguida usa. O arquivo gravado e rodado por um shell se lê como comando. O texto que só se mostra, se grava ou se confere (`php -l`, `bash -n`) passa.

## Histórias

### US-3300 — O projeto novo monta a própria lista

Como quem acaba de instalar o prumo, quero que a trava conheça as ferramentas do meu projeto sem eu escrever regra.

#### AC-3300 — A instalação pede a lista e diz como responder

- **Dado** um projeto recém-instalado, com os cinco assuntos sem resposta
- **Quando** o assistente roda `guarda.py --conferir`
- **Então** a tela diz o que falta em cada assunto, o que procurar, o formato da resposta e o comando que a soma
- **E** a pendência que o instalador mostra cita esse comando, e some quando os cinco têm resposta

#### AC-3301 — O assistente soma, e só soma

- **Dado** regras e respostas em `.claude/guarda.novas.json`
- **Quando** ele roda `guarda.py --somar`
- **Então** tudo entra de uma vez na lista, e o rascunho sai
- **E** nada entra, com todos os erros na tela, em cada uma das recusas da D4

#### AC-3302 — A regra somada vale

- **Dado** uma regra somada à lista
- **Quando** o assistente tenta o comando dela, no Claude Code ou no OpenCode, direto, com `sudo`, dentro de `sh -c`, de `docker exec` ou de `ssh`
- **Então** ele é barrado, e a mensagem diz o motivo, a regra, a lista e o que fazer em vez disso

### US-3301 — Quem já usa não perde proteção

#### AC-3303 — A lista nasce com o que saiu do kit

- **Dado** um projeto da 1.9.1, em quatro casos: sem a conf, com a conf ligada, com a conf desligada e com uma conf que não vale
- **Quando** ele roda o `atualizar --aplicar`, ou o `instalar` por cima
- **Então** a lista nasce com as 12 regras, ou com 10 se a conf ligada valia, a conf sai com cópia no backup, e a tela diz as duas coisas
- **E** os casos de ferramenta que estavam na tabela da trava dão o mesmo resultado de antes
- **E** a lista que já existe fica como está

#### AC-3304 — A mudança chega ao colega

- **Dado** duas pessoas com o ambiente à parte, e a primeira já atualizada
- **Quando** a primeira envia e a segunda recebe
- **Então** a segunda tem a lista e não tem mais a conf

### US-3302 — A trava não se afrouxa sem a pessoa

#### AC-3305 — O assistente não muda a lista nem as peças

- **Dado** um projeto com a trava instalada
- **Quando** o assistente tenta mudar, mover ou apagar uma peça da trava, pela edição ou pelo terminal, nos dois assistentes
- **Então** é barrado, e no terminal a mensagem diz que quem muda é a pessoa, e que regra nova se soma pelo `--somar`
- **E** ler, copiar para fora, comparar, commitar e rodar as peças passa, e pôr outro arquivo na pasta delas também, com o nome no destino
- **E** editar o `settings.json` ou o `settings.local.json` pede o sim da pessoa, nos dois assistentes, em todo modo

#### AC-3306 — A lista quebrada barra e diz a linha

- **Dado** a lista com JSON quebrado, com uma regra fora do formato ou com marcas de junção
- **Quando** o assistente roda qualquer comando no terminal
- **Então** é barrado, com o arquivo, a linha e o que fazer, e só o `--conferir` e o `--somar` passam
- **E** com marcas de junção o `--somar` junta os dois lados, e deixa para a pessoa a regra que os dois mudaram de jeitos diferentes

#### AC-3307 — O aviso no fim da resposta

- **Dado** a lista ausente, quebrada, ou sem uma regra que o último commit tinha
- **Quando** a resposta do assistente termina, no Claude Code
- **Então** a pessoa lê uma linha por problema, e nada quando está tudo certo

### US-3303 — As regras barram o que apaga e soltam o resto

#### AC-3308 — As regras valem em toda forma de escrever

- **Dado** os exemplos que barram, das 44 regras do kit e das 12 que saíram dele
- **Quando** cada um é julgado nas 20 formas da comparação (direto, com `sudo`, dentro de `sh -c`, de `ssh`, de um bloco entregue ao shell e as outras)
- **Então** todos barram
- **E** barram também ao lado de um pedaço que o leitor não lê (`ssh h '...; foo | sh'`)
- **E** barra o texto que chega ao programa pelos outros caminhos da D13, nas 64 formas medidas

#### AC-3309 — O dia a dia passa

- **Dado** os 1.283 comandos inofensivos da suíte
- **Quando** a guarda os julga
- **Então** nenhum é barrado
- **E** passa o texto que só cita um comando ou um SQL: a mensagem de commit, o arquivo gravado, a busca e a conferência, nos 54 casos medidos

#### AC-3310 — A ferramenta saiu do kit

- **Dado** o kit desta versão
- **Quando** a suíte procura nome de ferramenta no que se instala
- **Então** a trava não é mais exceção, e não restam a conf, a chave dela nem o modo `--conf`

## Notas técnicas

- **A pasta da execução.** Nesta máquina a trava viva é a de `pecas/`, na pasta principal: um erro no meio da edição barraria a própria sessão. As tarefas correm numa `git worktree` do branch `desenv`, e cada commit volta à pasta principal com a suíte dela verde.
- **Quem é dono de quê, no pacote `guarda/`:** `regras.py`, o formato de uma regra; `destrutivo.py`, aplicar as regras; `lista.py`, a lista do projeto (onde mora, ler, conferir, somar, avisar); `pecas.py`, quem muda as peças. O `usos.py` ganha o `visiveis()`, que os dois juízes novos usam, e o `guarda.py` só encadeia.
- **Onde a guarda acha a lista:** ao lado da pasta `hooks` em que ela está, e nunca por variável de ambiente.
- **As 12 que saem do kit:** `container-prune`, `container-rm-forca`, `container-apaga-imagem`, `container-volume-rede`, `kubectl-apaga`, `kubectl-em-massa`, `orm-remove`, `orm-schema`, `tinker-factory`, `artisan-migrate`, `artisan-semeia` e `artisan-zera`. A conf liberava a `artisan-migrate` e a `artisan-semeia`.

## Suposições

- Regra nova na lista é rara depois do segundo passo: quem soma é uma pessoa por vez.
- O assistente que instala consegue ler o projeto e dizer o que ele usa. A prova com o assistente de verdade, no fecho, confere isso.

## Limites declarados

- O programa que mexe na peça da trava, ou apaga dado, sem citar isso no comando: a trava lê o comando, e não o que o programa faz por dentro. O assunto `atalhos` cobre os scripts do projeto que o assistente conhece.
- O código que só lê a peça, mas tem no texto uma palavra de escrita, é barrado: `cat`, `jq` ou o `--conferir` leem.
- Entre a instalação e o segundo passo, os comandos das ferramentas do projeto passam.
- O arquivo que a linha grava e usa por outro nome (copiado, ou depois de um `cd`) não é seguido.
- Formas raras de trocar uma peça passam, e estão nos casos com a letra L: editar um link para ela, gravar por cima com `tar -c`, `zip` ou `uniq`, e achá-la pelo nome a partir da raiz (`find . -name settings.json -exec sed -i …`).
- Sem o `.claude/` no git, não há com o que comparar, e o aviso não diz a regra que sumiu.
- O OpenCode não tem aviso no fim da resposta, para nenhum problema da trava. Quem usa só ele sabe que a lista falta pela tela do `instalar` e do `atualizar` e pelo `--conferir`. A lista quebrada barra nos dois.
- O nome trocado do programa (um link, um alias) escapa da regra. Escapa também o nome solto de uma peça (`rm guarda.json`) depois de um `cd` para uma pasta que só o shell sabe.

## Perguntas em aberto

- **Q-3300 (do dono).** A regra de não apagar tabela, em SQL, já vem pronta no prumo para todo projeto, ou só entra na lista de cada um? A recomendação é vir pronta: o SQL é igual em todo banco, e ela já existe hoje. Se for para a lista, as 6 regras se juntam às 12 da D7.

## Grafo de execução

```plano
limite: 2
devs: 1
justificativa: o gargalo é o guarda.py, que as tarefas da guarda escrevem em fila; correm ao lado o deny, que é do settings.json, e a documentação, ao lado da atualização

### T-3300 — O que o leitor não lê inteiro deixa de sumir [pendente]
- refs: AC-3308
- depende: -
- escreve: pecas/claude/hooks/guarda/usos.py, tests/guarda-usos.test.py, tests/guarda-mutacao.test.py
- possui: -
- le: -
- contexto: D6. No `_ler` do usos.py, o `except NaoLi: continue` do texto dentro de outro perde o que havia ali. Nasce `visiveis(texto, pasta, programas)`, que devolve os Uso e nunca levanta NaoLi: lê como o `usos()`; se o leitor recusa a linha (`x | sh`), relê com a lista de shells vazia e abre à parte o que se entrega a cada shell; todo pedaço que não se leu passa pela mesma função, até FUNDO, e só o que nem assim se lê vira um Uso palavra por palavra, com o texto em `recebe`. O `usos()` continua levantando NaoLi, porque o segredo barra o que não lê e cita o `.env`. O protótipo é o provas/guarda/usos.py, sem o `_entrega` e as funções que só ele chama, que são da T-3308; o `_ler` ganha a lista dos não lidos
- prova: ANTES, `ssh h '<comando que apaga>; foo | sh'` não mostra o comando de dentro; DEPOIS, mostra. Reprovam a versão que engole o pedaço, a que relê a linha inteira sem os shells (o bloco entregue ao `sh` ao lado de um pedaço ilegível deixa de abrir) e a que recorre sem fundo
- verifica: grep -qF 'o bloco entregue ao shell abre mesmo ao lado de um pedaço ilegível' tests/guarda-usos.test.py && grep -qF 'o texto de dentro que não se lê vira palavras' tests/guarda-usos.test.py && sh testar.sh tests/guarda-usos.test.py tests/guarda-leitor.test.py tests/guarda-segredo.test.py tests/guarda-busca.test.py tests/guarda-mutacao.test.py tests/guarda-codigo-morto.test.py
- executor: pleno
- decidir: pergunta: uma lista de não lidos que o `_ler` recebe | um Uso marcado como não lido, para o `usos()` seguir igual ao de hoje

### T-3308 — O texto chega ao programa que o recebe [pendente]
- refs: AC-3308, AC-3309
- depende: T-3300
- escreve: pecas/claude/hooks/guarda/usos.py, pecas/claude/hooks/guarda/leitor/estrutura.py, pecas/claude/hooks/guarda/dados.py, pecas/claude/hooks/guarda/dados/programas.json, tests/guarda-usos.test.py, tests/guarda-leitor.test.py, tests/guarda-dados.test.py, tests/guarda-mutacao.test.py
- possui: -
- le: -
- contexto: D13. O `visiveis` soma ao `recebe` o que chega ao programa pela opção colada, pelo grupo ou laço no cano, pela substituição e pelo arquivo que a própria linha gravou, e relê como comando o que um shell roda. O protótipo são os quatro arquivos de provas/guarda com o mesmo nome dos do `escreve`: uma passada só, o `_entrega`, na ordem da linha, com o que cada comando passa adiante e o que ele grava. No leitor, o Comando ganha `grupo`, `grava`, `subst` e `roteiro`. Nos dados entram `confere` (`php -l`, `bash -n`), `so_manuseia` (`git`, `cp`, `rm`) e `roda_como_shell` (`eval`, `source`). O `usos()` não muda de resultado. O teste põe uma palavra qualquer no lugar do SQL e olha o `recebe` e os comandos; a regra só chega na T-3302
- prova: ANTES, o `visiveis` não entrega ao `mysql` o texto de `for t in a; do echo x; done | mysql`; DEPOIS, entrega. Reprovam a versão que entrega o texto a quem só mostra, grava ou confere (`php -l`), a que lê como comando o argumento do script (`bash d.sh texto`), a que muda um resultado do `usos()` nos casos do segredo e a que perde o arquivo gravado por um grupo (`{ …; } > f`)
- verifica: grep -qF 'o texto do laço chega ao programa do cano' tests/guarda-usos.test.py && grep -qF 'o arquivo gravado na linha chega a quem o usa' tests/guarda-usos.test.py && grep -qF 'quem só confere não recebe' tests/guarda-usos.test.py && sh testar.sh tests/guarda-usos.test.py tests/guarda-leitor.test.py tests/guarda-dados.test.py tests/guarda-segredo.test.py tests/guarda-busca.test.py tests/guarda-mutacao.test.py tests/guarda-codigo-morto.test.py tests/guarda-tempo.test.py
- executor: pleno
- decidir: pergunta: o que o shell roda voltar como texto a reler | como Uso já pronto, para a releitura ter um limite de fundo só
- justificativa_pleno: o motor, o leitor e a tabela mudam juntos e se provam no mesmo teste; não há repetição para o mecânico

### T-3301 — As peças da trava só mudam pela mão da pessoa, na edição de arquivo [pendente]
- refs: AC-3305
- depende: -
- escreve: pecas/claude/settings.json, pecas/opencode/plugins/safety-net.js, instalador/borda/settings.py, instalador/acoes.py, tests/settings.test.py, tests/atualizar.test.py, tests/remocao.test.py, tests/deny-da-peca.test.py, pecas/opencode/plugins/safety-net.test.mjs
- possui: -
- le: -
- contexto: D5, primeiro e terceiro itens. No `deny` do kit entram, no formato dos outros, `Edit(**/.claude/guarda.json)`, `Edit(**/.claude/hooks/guarda/**)`, `Edit(**/.claude/hooks/safety-net.sh)`, `Edit(**/.claude/hooks/trava-*.py)`, `Edit(**/.claude/hooks/prumo_frente/**)` e `Edit(**/.opencode/plugins/safety-net.js)`. No `ask`, `Edit(**/.claude/settings.json)` e `Edit(**/.claude/settings.local.json)`. O `allows_devidos` (instalador/borda/settings.py:53) já leva `allow` e `ask` a quem tem o arquivo; passa a levar também a regra do `deny` do kit cujo caminho tem `/.claude/` ou `/.opencode/`, quando nenhuma regra do `deny` do projeto a alcança (`cobre`). Vai como a do `ask`, com "deny" no lugar da lista e um rótulo no ROTULOS. Os outros 29 pares do `deny` são do projeto e não se cobram: nenhum cita essas pastas. O `remover` tira as oito, com o PERGUNTAS_DO_KIT (instalador/acoes.py:75). No OpenCode, o plugin já manda o Edit e o Write ao safety-net.sh, que lê o `deny`; os dois settings entram na lista de quem pergunta (`DE_SERVIDOR`, que muda de nome), comparados pelo fim do caminho (`.claude/settings.json`), e a mensagem do "Move to" deixa de falar só de servidor
- prova: ANTES, o `atualizar --aplicar` num projeto da 1.9.1 deixa o `deny` sem as peças, e o edit do OpenCode grava o `.claude/guarda.json` e o `.claude/settings.json` sem perguntar; DEPOIS, as seis linhas entram, o edit da lista é barrado e o do settings pergunta. Reprovam a versão que leva os 29 pares que o projeto tirou, a que repõe a linha que o `deny` dele já cobre, a que pergunta em todo `settings.json` de outra pasta e a que deixa regra do kit depois do `remover`
- verifica: grep -qF 'o deny das peças chega a quem já tem o settings.json' tests/settings.test.py && grep -qF 'o deny que o projeto tirou não volta' tests/settings.test.py && grep -qF '.claude/settings.json' pecas/opencode/plugins/safety-net.test.mjs && grep -qF 'guarda.json' pecas/opencode/plugins/safety-net.test.mjs && sh testar.sh tests/settings.test.py tests/deny-da-peca.test.py tests/atualizar.test.py tests/atualizar-sem-escrita.test.py tests/atualizar-caracterizacao.test.py tests/remocao.test.py tests/remocao-sobras.test.py pecas/opencode/plugins/safety-net.test.mjs
- executor: mecanico

### T-3302 — As regras do kit em dado, e o juiz que as aplica [pendente]
- refs: AC-3308, AC-3309
- depende: T-3308
- escreve: pecas/claude/hooks/guarda/regras.py, pecas/claude/hooks/guarda/destrutivo.py, pecas/claude/hooks/guarda/guarda.py, pecas/claude/hooks/guarda/adaptador.py, pecas/claude/hooks/guarda/dados/programas.json, pecas/claude/hooks/guarda/dados/regras/arquivos.json, pecas/claude/hooks/guarda/dados/regras/codigo.json, pecas/claude/hooks/guarda/dados/regras/git.json, pecas/claude/hooks/guarda/dados/regras/rede.json, pecas/claude/hooks/guarda/dados/regras/sql.json, tests/guarda/casos/texto.txt, tests/guarda-destrutivo.test.py, tests/guarda-entrada.test.py, tests/guarda-casos.test.py, tests/guarda-dados.test.py, tests/guarda-mutacao.test.py, tests/guarda-tempo.test.py
- possui: -
- le: -
- contexto: D1, D2 e D11. As 44 regras são as do provas/guarda/regras/kit, e o juiz, o provas/guarda/destrutivo.py dividido em dois: `regras.py` lê e valida um arquivo de regras e diz o arquivo, a regra e o campo do erro; `destrutivo.py` julga os Uso do `visiveis`. Regra com campo que não existe, valor de tipo errado, regex que não compila, ou sem exemplo dos dois lados não carrega. O guarda.py passa a ter dois juízes na mesma chamada, o segredo e o destrutivo, com o PRAZO de hoje; a mensagem do prazo deixa de falar só do segredo. O adaptador põe na mensagem a linha "Em vez disso", quando a regra a tem, e a regra e a lista no motivo. O `--casos` e o `--explicar` julgam pelos dois. No programas.json, `-S` e `-G` entram no `so_texto.opcoes.git` (`git log -S.env` é busca de texto). O teste gera, dos exemplos, as 20 formas do provas/diferencial.py, e roda os casos de provas/texto-casos.txt, que vão para tests/guarda/casos/texto.txt; os que pedem regra de ferramenta esperam a T-3307. A trava antiga segue inteira atrás
- prova: ANTES, `git push origin +main` passa pela guarda; DEPOIS, barra e diz a regra. Reprovam a versão que aplica a regra ao texto que só se mostra (`echo`, mensagem de commit, texto gravado em arquivo), a que casa opção depois do `--`, a que aceita regra sem exemplo e a que cala o motivo
- verifica: grep -qF 'cada exemplo barra nas 20 formas' tests/guarda-destrutivo.test.py && grep -qF 'nenhum inofensivo é barrado' tests/guarda-destrutivo.test.py && grep -qF 'regra sem exemplo não carrega' tests/guarda-destrutivo.test.py && grep -qF 'o texto gravado em arquivo passa' tests/guarda-destrutivo.test.py && grep -qF 'cada forma de entregar o texto' tests/guarda-destrutivo.test.py && sh testar.sh tests/guarda-destrutivo.test.py tests/guarda-entrada.test.py tests/guarda-casos.test.py tests/guarda-dados.test.py tests/guarda-mutacao.test.py tests/guarda-codigo-morto.test.py tests/guarda-tempo.test.py tests/arquitetura.test.py pecas/claude/hooks/safety-net.test.sh
- executor: pleno
- decidir: pergunta: o segredo e o destrutivo lerem a linha cada um | uma leitura só, passada aos dois, sem mudar o que o segredo barra no que não lê
- justificativa_pleno: as regras em JSON vêm prontas das provas; o trabalho é o juiz, a mensagem e os testes, que mudam juntos

### T-3303 — No terminal, quem cita uma peça da trava só lê [pendente]
- refs: AC-3305
- depende: T-3301, T-3302
- motivo_depende: o teste das peças cobra a linha de cada uma no `deny`, que a T-3301 põe
- escreve: pecas/claude/hooks/guarda/pecas.py, pecas/claude/hooks/guarda/dados/pecas.json, pecas/claude/hooks/guarda/guarda.py, tests/guarda/casos/pecas.txt, tests/guarda-pecas.test.py, tests/guarda-codigo-morto.test.py, tests/guarda-mutacao.test.py
- possui: -
- le: -
- contexto: D5, do segundo item em diante. O protótipo é o provas/guarda/pecas.py, com a tabela em provas/guarda/dados/pecas.json e os 247 casos em provas/pecas-casos.txt, que vão para tests/guarda/casos/pecas.txt (B barra, P passa, L passa e é limite declarado). A raiz é a pasta do projeto desta guarda; se ela não está numa `.claude/hooks/guarda`, o juiz não roda. O disco responde pelo comando direto (`disco.caminhos`, com o link seguido e as pastas do `cd`); atrás de `docker exec`, `ssh` e afins, ou quando só o shell sabe a pasta (`$(pwd)/x`), vale o nome do caminho. O comando do `xargs` e do `find -exec` vira o direto, com a pasta de onde saem os nomes no lugar do `{}`. A tabela diz quem só lê, a opção que faz o leitor escrever (`sed -i`, `tar -x`), como cada cópia diz o destino, quem mexe numa pasta inteira e os comandos do git que não trocam o arquivo. A mensagem diz que quem muda é a pessoa e que regra nova se soma pelo `--somar`; no settings.json, que a edição pela ferramenta pergunta à pessoa; na pasta, que outro arquivo entra com o nome no destino. Um teste cobra que toda peça da tabela tem a linha dela no `deny` do kit, e os dois settings, no `ask`. As chaves da tabela que são nome de programa entram no MAPAS do guarda-codigo-morto.test.py
- prova: ANTES, 111 dos 120 casos que barram passam na trava da 1.9.1; DEPOIS, nenhum, e os 116 que têm de passar passam. Reprovam a versão que olha só o nome escrito (`cd .claude && rm guarda.json`), a que solta o caminho com `$(pwd)`, a que solta a cópia para a pasta (`cp guarda.json .claude/`), a que barra a cópia para fora, a que barra a peça de outra pasta, a que barra o heredoc que só lê e a que solta o `xargs rm`
- verifica: grep -qF 'a peça citada depois de um cd' tests/guarda-pecas.test.py && grep -qF 'a cópia noutra pasta não é peça' tests/guarda-pecas.test.py && grep -qF 'a cópia para a pasta das peças barra' tests/guarda-pecas.test.py && grep -qF 'toda peça da tabela está no deny do kit' tests/guarda-pecas.test.py && sh testar.sh tests/guarda-pecas.test.py tests/guarda-destrutivo.test.py tests/guarda-entrada.test.py tests/guarda-mutacao.test.py tests/guarda-codigo-morto.test.py tests/guarda-tempo.test.py tests/arquitetura.test.py
- executor: pleno
- decidir: pergunta: dizer que o código escreve por uma regex de palavras | pela lista de chamadas de cada linguagem, com o mínimo que passe nos casos
- justificativa_pleno: o juiz, a tabela e os casos se provam no mesmo teste; a tabela e os casos vêm prontos das provas

### T-3304 — A lista do projeto: conferir, somar e avisar [pendente]
- refs: AC-3300, AC-3301, AC-3302, AC-3306
- depende: T-3303
- escreve: pecas/claude/hooks/guarda/lista.py, pecas/claude/hooks/guarda/guarda.py, pecas/claude/guarda.json, pecas/claude/settings.json, pecas/claude/.gitignore, maquina.json, instalador/pendencias.py, tests/guarda-lista.test.py, tests/guarda-entrada.test.py, tests/guarda-mutacao.test.py, tests/instalar-pendencias.test.py, tests/instalacao.test.sh, pecas/opencode/plugins/safety-net.test.mjs
- possui: -
- le: -
- contexto: D3, D4, D8 e D10. O modelo `pecas/claude/guarda.json` vira a instância `.claude/guarda.json`, com `leia` (uma linha: quem muda é a pessoa, no editor; o assistente soma pelo `--somar`), `assuntos` com o marcador `__O_QUE_O_PROJETO_USA__` nos cinco, e `regras` vazia; o marcador é a lacuna dela no maquina.json. O `lista.py` acha a lista ao lado da pasta `hooks`, soma as regras dela às do kit no julgamento, e barra tudo quando ela não se lê, menos os dois comandos da guarda sozinhos na linha. `--conferir`: um assunto por linha, os problemas, os exemplos rodados e, se falta resposta, o que procurar em cada assunto, o formato com uma ferramenta inventada e os dois passos; sai 1 enquanto faltar algo. `--somar`: a D4. `--aviso`: só as linhas da D10, e sai 0. O allow do kit ganha os três comandos. O rascunho entra no .gitignore da pasta. A pendência do instalador deixa de dizer "preencha" nesta instância e diz o comando. A instância vale para os dois assistentes, e o tests/instalacao.test.sh (:155), que compara a lista exata do `.claude` só com o OpenCode, ganha o nome dela
- prova: ANTES, não há lista; DEPOIS, a regra somada barra nos dois assistentes. Cada recusa da D4 tem um caso, e a lista fica byte a byte igual em todos. Reprovam a versão que grava antes de conferir, a que para no primeiro erro, a que troca regra existente, a que segue link ao gravar, a que trata a lista quebrada como vazia e a que barra o próprio `--somar` com a lista quebrada
- verifica: grep -qF 'a lista recusada fica byte a byte igual' tests/guarda-lista.test.py && grep -qF 'os erros saem todos de uma vez' tests/guarda-lista.test.py && grep -qF 'com marcas de junção, somar junta os dois lados' tests/guarda-lista.test.py && grep -qF 'a lista quebrada barra e diz a linha' tests/guarda-lista.test.py && grep -qF 'a lista ausente vale as do kit' tests/guarda-lista.test.py && sh testar.sh tests/guarda-lista.test.py tests/guarda-entrada.test.py tests/guarda-pecas.test.py tests/guarda-mutacao.test.py tests/guarda-codigo-morto.test.py tests/guarda-tempo.test.py tests/instalar-pendencias.test.py tests/instalar-passos.test.py tests/instalacao.test.sh tests/manifesto.test.py tests/settings.test.py tests/atualizar.test.py tests/atualizar-caracterizacao.test.py tests/empacotamento.test.sh tests/arquitetura.test.py pecas/opencode/plugins/safety-net.test.mjs
- executor: pleno
- decidir: pergunta: a linha do erro de uma regra fora do formato achada pelo texto do `id` | pela posição que o json devolve, para a pessoa ir direto ao lugar
- justificativa_pleno: a lista, os três modos e a instância nascem do mesmo formato e se provam juntos; só o modelo e o .gitignore são mecânicos

### T-3305 — A atualização cria a lista com o que saiu do kit [pendente]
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

### T-3306 — O segundo passo e a documentação [pendente]
- refs: AC-3300
- depende: T-3304
- motivo_depende: a documentação descreve os três modos, e o teste dela os roda
- escreve: COMO-REPLICAR.md, ATUALIZAR.md, docs/DOCUMENTACAO.md, pecas/spec/templates/ambiente-ia.md, tests/doc-comandos.test.py
- possui: -
- le: -
- contexto: D3, D4, D5, D8 e os Limites. No COMO-REPLICAR.md, a linha da conf (:75) sai, e a tabela de lacunas do Passo 6 (:319-343) ganha a da lista: rodar o `--conferir` e seguir o que ele pede. No ATUALIZAR.md (:266), a linha da conf passa a dizer que ela saiu, onde está a cópia e que a lista nasceu sozinha. Na DOCUMENTACAO, a 10.1 perde o texto da conf (:1143) e a 10.1B passa a explicar as duas listas, os campos de uma regra com um exemplo, os modos `--conferir`, `--somar` e `--aviso`, o que a lista quebrada faz, quem muda o quê e os limites. A 10.1C ganha os dois settings entre os arquivos que perguntam antes de gravar. No ambiente-ia.md (:215, :253, :284), a conf vira a lista, e entra a regra de somar quando o projeto passa a usar ferramenta nova. O doc-comandos.test.py cobra os três modos e os nomes dos campos na 10.1B. Texto para quem chega: frases curtas, sem nome interno sem explicação
- prova: quem segue o COMO-REPLICAR.md num projeto novo chega ao `--conferir` e termina com os cinco assuntos respondidos. Reprovam a documentação que cita campo ou modo que não existe e a que ainda manda criar a conf
- verifica: ! grep -rqF 'safety-net.conf' COMO-REPLICAR.md docs/DOCUMENTACAO.md pecas/spec/templates/ambiente-ia.md && grep -qF 'guarda.json' ATUALIZAR.md && grep -qF -- '--conferir' COMO-REPLICAR.md && grep -qF -- '--somar' docs/DOCUMENTACAO.md && sh testar.sh tests/doc-comandos.test.py tests/doc-ambiente.test.py tests/sem-stack.test.py tests/instalacao.test.sh
- executor: pleno
- decidir: pergunta: um exemplo de regra na DOCUMENTACAO com ferramenta inventada, igual ao da tela | com o git, que todo leitor conhece

### T-3307 — A ferramenta e a conf saem da trava antiga [pendente]
- refs: AC-3303, AC-3307, AC-3310
- depende: T-3305, T-3306
- motivo_depende: as seções só saem depois que a atualização leva as regras ao projeto, e a frase dos documentos sai junto da exceção no teste
- escreve: pecas/claude/hooks/safety-net.sh, pecas/claude/hooks/safety-net.test.sh, pecas/claude/hooks/safety-net.fixtures.txt, pecas/claude/hooks/aviso-travas.py, pecas/claude/hooks/aviso-travas.test.py, pecas/claude/hooks/guarda/segredo.py, pecas/claude/hooks/guarda/dados/programas.json, pecas/opencode/plugins/safety-net.test.mjs, tests/guarda/casos/herdadas.txt, tests/guarda/casos/matriz.txt, tests/guarda-herdadas.test.py, tests/sem-stack.test.py, tests/doc-ambiente.test.py, tests/instalacao.test.sh, tests/atualizacao-pacote.test.sh, README.md, docs/LEIA-ME.md, docs/DOCUMENTACAO.md
- possui: -
- le: -
- contexto: D9 e D10. Do safety-net.sh saem a conf inteira (:27-92, com o `--conf`), as liberações do framework (:1441 e :1444-1448) e as seções :1648 a :1706 (Docker, kubectl, SQL, ORM e framework). O resto não muda. Os casos dessas seções saem da tabela de fábrica e vão para tests/guarda/casos/herdadas.txt, com os do teste em função e os de provas/texto-casos.txt que pedem regra de ferramenta; o guarda-herdadas.test.py os roda pela trava inteira com a lista da herança, com e sem as duas da conf, e o resultado é o da 1.9.1. Os casos de SQL ficam na tabela. O aviso-travas.py troca a chamada do `--conf` pela do `guarda.py --aviso`. O `sail` sai dos lançadores, e a matriz ganha o caso da D12 (`sail exec app ls .env` barra). No sem-stack.test.py saem as exclusões da trava e a frase dos três documentos, que sai deles e do doc-ambiente.test.py (:253) também; o exemplo da docstring do segredo.py (:13) deixa de citar framework; entra a do guarda-herdada.json, com o motivo
- prova: ANTES, a trava de fábrica barra o Docker num projeto sem lista; DEPOIS, não barra, e com a lista da herança o resultado dos casos é o mesmo da 1.9.1. Reprovam a versão que tira uma seção a mais (a do cano para o shell, a do git) e a que deixa a leitura da conf para trás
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
- 2 juízes de trava e segurança no diff, com casos rodados: um tenta passar um comando que apaga e afrouxar a lista; o outro tenta trabalhar um dia comum e ser barrado à toa.
- Pela porta do `npx`: da 1.9.1 para o pacote montado, com a conf ligada e desligada, nos dois assistentes; e uma instalação nova.
- O segundo passo com o assistente de verdade, em dois projetos de exemplo com ferramentas diferentes: as listas saem completas, as regras barram o que apaga nas ferramentas deles, e o dia a dia passa. O gasto, de até US$ 3, está no pedido de aprovação.
- As provas deste plano saem no fim: o protótipo vira código, e os casos viram testes.

## Comunicados
