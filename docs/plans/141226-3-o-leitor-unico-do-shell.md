# O leitor único do shell: a trava confere o que o shell rodaria, e não o texto que foi escrito

> 14/12/2026 · kit `prumo` · arquivo vivo · status: substituído em 16/12/2026 pelo parecer 161226-guarda-de-comandos, cuja F1 reaproveita o leitor deste plano · devs: 1 ·
> As provas deste plano saíram com a substituição e ficam no git no commit d2fe927. A lista de inofensivos, que a prova do parecer lê, foi para `161226-guarda-de-comandos/provas/casos/`, pasta que também saiu do repositório: a lista fica no git, no commit 7a118c6 (`git show 7a118c6:docs/plans/161226-guarda-de-comandos/provas/casos/inofensivos.py`).
> Nasce do pedido do dono em 14/12/2026: avaliar o furo do `rm` depois de aspa escapada e criar a correção, porque "esse arquivo já foi mexido diversas vezes prometendo correções e sempre temos que voltar".
> Nota (15/12/2026): a `provas/matriz.py`, rodada de novo contra o `safety-net.sh` do desenv 380d1a7, dá 0 de 2.140 pares passando (o registro de 14/12 é 267; no commit anterior à T-2106 da F1, 434959f, a mesma matriz dá 267, então foi ela que o fechou). O furo de "O que passa hoje" já não passa no desenv, e o plano precisa ser revisto antes da aprovação. Pela decisão do dono de 15/12/2026, ele espera a F2 (`depois:`).
> Provas em `141226-3-o-leitor-unico-do-shell/provas/`: o protótipo do leitor, os medidores e as saídas. Nada do kit foi alterado para medir.

pode sair: não. Nenhuma tarefa começou.

## Contexto

### O que passa hoje

A trava deixa passar comando destrutivo quando ele é escrito de um jeito que ela não sabe ler. O furo anotado na pendência (`VAR="x\" y" rm -rf pasta`) é um entre muitos. Cruzando 20 comandos que a trava barra com 107 formas de escrevê-los, **267 de 2.140 combinações passam** (`provas/matriz-hoje.txt`). Quem diz que a combinação é válida é o bash, rodando com programas falsos. As mais graves são formas comuns, que um agente escreve sem querer:

| O que passa na v1.6.2 | Por que importa |
|---|---|
| `rm \` e `-rf pasta` na linha de baixo; o mesmo com `git reset --hard`, `git push --force`, `git clean -fd`, `docker volume rm` e `migrate:fresh` | quebrar comando longo com `\` é hábito de agente |
| `cat \` e o `.env` na linha de baixo | lê o segredo que a lista protege |
| `git commit -m x \` e `--no-verify` na linha de baixo, numa cópia do kit | pula a trava que segura termo no GitHub |
| `ALTER TABLE u` e `DROP COLUMN x` em duas linhas; `DELETE` e `FROM u` em duas linhas | é como se formata SQL |
| `docker compose exec app rm -rf pasta`, `ssh host rm -rf pasta` | nenhum truque de escrita: falta o nome na lista de envoltórios |
| `git push --force-with-lease origin a && git push --force origin main` | o primeiro push libera o segundo |

A `trava-escrita` tem o mesmo defeito: 6 das 7 formas testadas passam (`sed \` e `-i` na linha de baixo).

### Por que sempre voltamos

O arquivo teve 19 commits em 10 dias, e pelo menos cinco foram a mesma correção com outra forma: `5cf9632` (o `rm` em qualquer posição), `4582452` (o `rimraf` e o `git push`), `a12b389` (o prefixo que escondia o `git`), `090babe` (o `curl` sem cano) e `63e166d` (várias linhas). Cada uma fechou o que prometeu. Voltamos por quatro motivos:

1. **O kit tem sete leitores de shell, e cada correção mexeu em um.** No `safety-net.sh` são cinco: a regex de posição (`POSICAO_PY`), as regras por `grep`, o desembrulho do `sh -c` (`UNWRAP`) e os `shlex` dos dois juízes. Os outros estão na `trava-escrita.py` e no `prumo_frente/regra.py`.
2. **O que o leitor não entende passa.** Uma regex que se perde numa aspa responde "não achei", igual a "não há perigo". Toda forma nova nasce como furo.
3. **O teste só tem exemplos.** Cada linha das fixtures é um comando, então um comando em duas linhas nem cabe no arquivo. E cada correção testou a forma que foi relatada, não a classe.
4. **A causa foi vista e adiada.** O achado B5 do 091226-qualidade-estrutural já pedia "um leitor de linha de shell só" (QF-006, em 09/12/2026).

Mais uma alternativa na regex fecharia o furo anotado e nos traria de volta na forma seguinte.

## Fora de escopo

- Apagar os leitores antigos. Eles ficam como rede; a retirada é da extração já prevista no índice, que ganha aqui o diferencial que esperava (a matriz e o sorteio).
- O falso positivo de hoje, como `grep -E "safety|rm -rf" x | head`. Corrigi-lo é deixar de barrar, e este plano só soma.
- O leitor da `trava-frente` (`regra.py`): não foi medido aqui. Vira candidato no índice.
- Comando sem regra (`dropdb`, `TRUNCATE` com aspas): é do plano das stacks.
- O que nenhum leitor de texto vê: comando dentro de variável (`$CMD`), de arquivo (`bash x.sh`, `psql -f`), de outra linguagem (`python3 -c`) o `cat .env` de dentro de um contêiner, o programa de `awk` entregue a um shell, e o que um programa imprime e o `eval` ou o `source` executam (`eval "$(ssh-agent)"`, `source <(kubectl completion bash)`), de que se confere só a parte conhecida. A trava barra acidente, não intenção; a segurança é sandbox e permissão de banco (D10 do 101226-2).
- A versão, a tag e a publicação, que são do dono.

## Decisões

- **D1. Um leitor só, em `pecas/claude/hooks/leitor_shell.py`.** Ele anda pelo comando caractere a caractere, como o shell, e devolve os comandos que rodariam, já sem aspas, continuação, atribuição, redireção e comentário, e com o `sh -c`, o `eval`, o heredoc e o cano para um shell abertos. Ele mora ao lado do hook e entra no `maquina.json` no **grupo `safety-net`**, com o sinal `runtime` e sem a marca `trava`, que vale só para hook com `onFailure: block`. O grupo é o motivo: o atualizador para o grupo inteiro quando uma peça dele foi editada no projeto (`instalador/borda/diagnostico.py:79`, `instalador/nucleo/estado.py:22`); na `prumo_frente/`, do grupo `trava-frente`, o hook novo chegaria sem o leitor a quem editou a `trava-frente`, e barraria todo Bash. No grupo da trava, os dois chegam juntos ou ficam juntos na versão antiga. A `trava-escrita` sem o leitor ao lado segue com o exame de hoje. O teste do leitor fica só no kit (`tests/leitor-shell.test.py`).
- **D2. Só soma.** As regras de hoje seguem sobre o texto escrito, e passam a conferir também as linhas do leitor. Como uma regra barra quando acha, texto a mais só pode barrar mais. A lista de seguros continua olhando só o texto escrito.
- **D3. O que o leitor não lê não passa.** A mensagem diz o motivo e a saída. É a regra que o arquivo já tem para a regra que falha (D3 do 101226-2). O custo medido é zero: dos 1.239 comandos conferidos, o leitor recusou 30, e o bash não aceitaria nenhum deles (são modelos com `<caminho>`). O shell que roda o que outro programa imprime, quando o leitor não sabe o que é (`sed ... | sh`, `bash <(curl ...)`, `(sh)`), entra aqui; o `printf`, o `echo` e o `cat` de heredoc o leitor reproduz, com os escapes. Sem o `leitor_shell.py`, o Bash fica barrado com a instrução de reinstalar; o Read e o Edit seguem.
- **D4. A exceção é listada, e não o perigo.** Para os programas que apagam (`rm`, `rimraf`, `shred`), o que vem antes deles é envoltório, conhecido ou não. Para o texto entregue a um programa, a lista é de quem só recebe texto (`echo`, `grep`, `git`...); quem não está nela é conferido. Assim `docker exec`, `ssh` e o próximo programa já nascem cobertos.
- **D5. O `--force-with-lease` libera só o push em que está, e o `+ref` e o `:ref` barram sempre.** O primeiro força sem a opção, e o segundo apaga o branch remoto; hoje os dois passam onde o push passa, até depois de um `--force-with-lease` no mesmo texto.
- **D6. O teste cobre a classe, não o exemplo.** São dois: a **matriz**, em que uma forma nova é uma linha e se cruza com todos os comandos; e o **sorteio**, que gera programas de shell ao acaso e exige que o leitor veja tudo o que o bash executou. O sorteio já achou um furo no protótipo com a matriz em zero. O **sorteio das formas** cobre a camada que o primeiro não cobria, a do texto que vira comando: encaixa, em até três camadas, shell com opções ao acaso, cano, heredoc, `eval`, `source`, `trap`, `printf` com escapes, envoltório e `[[ ]]`. O juiz de trava achou ali furos que a matriz e o primeiro sorteio não viam (`bash -euo pipefail -c`, `sed ... | sh`); contra o protótipo de antes dele, o sorteio das formas acha 1.338 em 3.000, e contra o final, 0 em 80 mil, em quatro sementes.
- **D7. Catraca contra o oitavo leitor.** Um teste do kit recusa `shlex.shlex(` novo em `pecas/` fora dos três pontos de hoje. A regra vai no cabeçalho do hook: forma que passou se corrige no leitor e entra na matriz; comando que faltava é uma regra e uma linha na matriz; a `POSICAO_PY` não recebe forma nova.
- **D8. Uma leitura por chamada.** O protótipo lê três vezes e custa 96 ms a mais. O hook lê uma vez e entrega o resultado aos dois juízes. O teto é 60 ms a mais na mediana.

## Histórias

### US-2200 — A forma de escrever não esconde o comando

Como `dono de um projeto com o prumo`, quero que o comando perigoso seja barrado de qualquer jeito que o agente o escreva, para não voltar a este arquivo a cada forma nova.

#### AC-2200 — O leitor vê tudo o que o bash executa

- **Dado** programas de shell sorteados, com aspas, continuação, heredoc, substituição, comentário e estrutura de controle misturados
- **Quando** o bash os roda com programas falsos e o leitor lê o mesmo texto
- **Então** todo comando executado está no que o leitor viu, palavra por palavra
- **E** o que o `bash -n` aceita o leitor lê, menos o shell que roda texto que só rodando se sabe (D3); num bash anterior ao 5, o sorteio se pula com aviso e os casos fixos rodam

Verificação:
1. `python3 tests/leitor-shell.test.py`
2. `python3 tests/leitor-shell.test.py`

#### AC-2201 — Nenhuma forma da matriz passa

- **Dado** os 20 comandos e as 107 formas de `provas/matriz.py`
- **Quando** a trava recebe cada combinação que o bash aceita
- **Então** todas saem 2; no portão roda uma amostra com toda forma e três comandos, e no fecho roda a matriz inteira
- **E** um `shlex.shlex(` a mais em `pecas/`, fora dos três pontos de hoje, deixa o teste vermelho, e o próprio teste prova isso numa cópia

Verificação:
1. `python3 tests/trava-matriz.test.py --tudo`
2. `python3 tests/trava-matriz.test.py`

#### AC-2202 — Os outros exames da trava leem pelo mesmo leitor

- **Dado** a leitura de arquivo intocável, o `--no-verify` na cópia do kit, o SQL em várias linhas e o `force` depois de um `force-with-lease`, nas formas de `provas/outros-leitores.py`
- **Quando** a trava os recebe
- **Então** saem 2, menos a leitura dentro de contêiner, que é limite declarado
- **E** `git push --force-with-lease origin x` sozinho continua saindo 0

Verificação:
1. `bash pecas/claude/hooks/safety-net.test.sh`
2. `bash pecas/claude/hooks/safety-net.test.sh`

#### AC-2203 — Nada regride, e o inofensivo continua passando

- **Dado** os casos de hoje da trava e os 98 comandos do dia a dia de `provas/inofensivos.py`
- **Quando** rodam na trava nova
- **Então** todo caso de hoje tem o mesmo resultado
- **E** os 98 dão o resultado gravado no teste: 94 passam e 4 já barram hoje, por citar o comando num texto

Verificação:
1. `bash pecas/claude/hooks/safety-net.test.sh`
2. `python3 tests/trava-matriz.test.py`

#### AC-2204 — O que a trava não lê não passa, e diz o que fazer

- **Dado** um comando com aspa sem fim, e um projeto sem o `leitor_shell.py`
- **Quando** o hook recebe cada um
- **Então** o primeiro sai 2, com o motivo e a saída na mensagem
- **E** sem o `leitor_shell.py` o Bash sai 2 com a instrução de reinstalar, e o Read de um arquivo comum sai 0

Verificação:
1. `bash pecas/claude/hooks/safety-net.test.sh`
2. `bash pecas/claude/hooks/safety-net.test.sh`

#### AC-2205 — O subagente não grava arquivo por uma forma que a `trava-escrita` não lia

- **Dado** as formas de `provas/escrita.py`, num subagente
- **Quando** a `trava-escrita` as recebe
- **Então** todas saem 2, menos o `ls src`, que sai 0; e os 188 casos de hoje seguem iguais

Verificação:
1. `python3 pecas/claude/hooks/trava-escrita.test.py`

#### AC-2206 — A correção chega a quem já instalou

- **Dado** um projeto instalado pelo pacote da v1.6.2
- **Quando** o `atualizar --aplicar` do pacote novo roda
- **Então** o `.claude/hooks/leitor_shell.py` existe no projeto, e o hook instalado barra o `git reset --hard` quebrado em duas linhas e deixa passar o `ls`, nos dois runtimes
- **E** num projeto com a `trava-frente.py` editada, cujo grupo o atualizador para, o hook novo chega com o leitor ao lado e o `ls` passa
- **E** a mediana de tempo da trava sobe no máximo 60 ms sobre a da v1.6.2, na mesma máquina, em `ls`, `npm test` e `git status && git log`, que passa pelos dois juízes

Verificação:
1. `sh docs/plans/141226-3-o-leitor-unico-do-shell/provas/pacote.sh`
2. `sh docs/plans/141226-3-o-leitor-unico-do-shell/provas/pacote.sh`, com o projeto de `trava-frente.py` editada
3. `sh docs/plans/141226-3-o-leitor-unico-do-shell/provas/pacote.sh`, que tira o hook velho do tarball da v1.6.2 e roda o `provas/tempo.py` com os dois: ele sai 1 acima do teto

#### AC-2207 — A doc diz o que a trava lê e o que ela não vê

- **Dado** a seção 10.1 da `docs/DOCUMENTACAO.md` e o `CHANGELOG.md`
- **Quando** são lidos
- **Então** a seção 10.1 traz a frase `o que a trava não consegue ler, ela barra` e o título `O que a trava não vê`, com os limites do Fora de escopo; o CHANGELOG traz a mesma frase como mudança de comportamento, e as formas que passavam
- **E** os links das duas seguem válidos

Verificação:
1. `grep -q 'O que a trava não vê' docs/DOCUMENTACAO.md && grep -q 'o que a trava não consegue ler, ela barra' docs/DOCUMENTACAO.md && grep -q 'o que a trava não consegue ler, ela barra' CHANGELOG.md`
2. `python3 manutencao/verificar-links.py docs/DOCUMENTACAO.md CHANGELOG.md`

## Notas técnicas

- **O protótipo é a referência.** `provas/leitor.py` é o leitor medido e entra por `cp`; `provas/ligar.py` aplica num clone tudo o que as tarefas mudam (a trava, a `trava-escrita`, o manifesto e os testes que copiam o hook), e foi assim que as provas rodaram. As tarefas fazem deles peça: a leitura única (D8), os testes e o Python 3.8.
- **Onde o leitor entra.** Logo depois de extrair o `CMD`; nos juízes `JUIZ_INTOCAVEL` e `JUIZ_KIT`, como um segundo passe; e antes da seção 2 (BLACKLIST), somado ao `ANALISADO_LOWER`. Os nomes valem mais que as linhas: a T-2106 do 141226-2 mexe no mesmo arquivo.
- **Juntar a linha que termina em `\` não basta.** Num comentário, o `\` não continua a linha, e o comando de baixo roda. O leitor sabe a diferença; um `replace` não.
- **Quem copia o hook sozinho.** Quatro pontos do `safety-net.test.sh`, e os testes da T-2201, passam a levar o `leitor_shell.py`. Sem isso, 180 dos 868 casos caem.
- **O manifesto e os testes que listam peças.** A entrada nova vai logo depois da do `safety-net.sh`; o `tests/manifesto.test.py` passa de dez para onze entradas `runtime`, e o `tests/instalacao.test.sh` confere o arquivo instalado. O `maquina.json` é mexido também pelo 141226-2, que roda antes: a T-2200 parte do que ele deixou.
- **Defeito do bash 5.2.** Depois de um heredoc dentro de `$( )`, ele engole o `;` e junta dois comandos. O leitor vê os dois; o sorteio não gera esse caso.
- **Custo no portão.** Cada chamada do hook leva perto de 0,4 s de CPU. A amostra da matriz roda com 4 processos, e a inteira só no fecho. Os sorteios chamam o leitor direto, sem o hook, com um processo: cada caso abre um `bash`, e com quatro processos junto de outra suíte a máquina do dono travou. No portão, 3.000 casos de cada.

## Suposições

| ID | Suposição | Status | Resolução |
|---|---|---|---|
| ASM-2200 | No macOS o comando do agente pode rodar em zsh; o que só existe no zsh e o leitor não lê é barrado, com a saída na mensagem | aberta | o CI do macOS e o uso; o qualificador `*(.)` já é lido |
| ASM-2201 | Os 98 comandos do dia a dia e os 1.141 das docs representam o uso real | aberta | a medida sobre as transcrições do dono, se ele autorizar (QF-2201) |

## Perguntas em aberto

| ID | Pergunta | Status | Resposta |
|---|---|---|---|
| QF-2200 | A ordem: antes da T-2106 do 141226-2, ou depois dele? Recomendado: antes. O furo está na v1.6.2 publicada, e a T-2106 gastou três rodadas de juiz nas formas de escrever que este leitor resolve. Se for antes, o 141226-2 pausa no fim da etapa em curso, e o `depois:` sai daqui e vai para lá | aberta | |
| QF-2201 | O falso positivo pode ser medido nos comandos que já rodaram nesta máquina? As transcrições são de todos os projetos, e a leitura foi negada pelo modo automático. Só contagem; nada iria ao kit | aberta | |

## Grafo de execução

```plano
limite: 2
devs: 1
depois: 151226-ambiente-f2-repositorio-a-parte
justificativa: cinco tarefas; o leitor é o contrato e abre a fase junto da preparação dos testes; as duas travas mudam em arquivos disjuntos; 2 por etapa é o que a revisão de trava aguenta

### T-2200 — O leitor e o sorteio contra o bash [pendente]
- refs: AC-2200
- depende: -
- escreve: pecas/claude/hooks/leitor_shell.py, tests/leitor-shell.test.py, maquina.json, tests/manifesto.test.py, tests/instalacao.test.sh
- possui: LeitorDeShell
- le: -
- contexto: docs/plans/141226-3-o-leitor-unico-do-shell/provas/leitor.py (entra por cp; eventos, linhas e limpo são o contrato), provas/sorteio.py e provas/sorteio-formas.py (viram o teste, com semente fixa e 3.000 casos cada), provas/ligar.py (a entrada do manifesto) e D1, D3 e D8 deste plano. O main passa a imprimir, numa leitura só, os eventos em JSON na primeira linha e as linhas depois; sai 0, ou 3 com o motivo
- prova: ANTES, a pasta não tem leitor; DEPOIS, os dois sorteios de 3.000 casos não acham comando que o leitor não viu, o manifesto traz o leitor no grupo safety-net, os casos fixos (continuação, comentário terminado em barra no for, heredoc em outro descritor, conta que não era conta) passam, e com a correção do comentário no for desfeita o teste fica vermelho
- verifica: python3 tests/leitor-shell.test.py && python3 tests/manifesto.test.py
- executor: pleno
- decidir: portabilidade: o que do sorteio roda no bash 3.2 do macOS e no Python 3.8, e como o teste avisa o que pulou

### T-2201 — Os testes que copiam o hook levam o leitor [pendente]
- refs: AC-2203
- depende: -
- escreve: pecas/claude/hooks/aviso-travas.test.py, pecas/opencode/plugins/safety-net.test.mjs, tests/safety-net-sobras.test.sh
- possui: -
- le: -
- contexto: pecas/claude/hooks/aviso-travas.test.py:44 (as cópias de :155 e :166 caem na mesma pasta); pecas/opencode/plugins/safety-net.test.mjs:361, :369 e :379; tests/safety-net-sobras.test.sh, o laço que copia os três arquivos do hook
- prova: cada cópia do safety-net.sh para pasta temporária leva o leitor_shell.py ao lado, e os três testes seguem verdes com o hook de hoje
- verifica: python3 pecas/claude/hooks/aviso-travas.test.py && node pecas/opencode/plugins/safety-net.test.mjs && sh tests/safety-net-sobras.test.sh
- executor: mecanico

### T-2202 — A trava confere o que o leitor viu, e a matriz prova a classe [pendente]
- refs: AC-2201, AC-2202, AC-2203, AC-2204
- depende: T-2200, T-2201
- motivo_depende: a T-2201 põe o leitor nos testes que copiam o hook, e sem ela o hook novo barra tudo neles
- escreve: pecas/claude/hooks/safety-net.sh, pecas/claude/hooks/safety-net.test.sh, tests/trava-matriz.test.py
- possui: -
- le: LeitorDeShell
- contexto: docs/plans/141226-3-o-leitor-unico-do-shell/provas/ligar.py (os pontos de entrada), provas/matriz.py e provas/inofensivos.py (viram o tests/trava-matriz.test.py), provas/outros-leitores.py (vira casos do safety-net.test.sh), D2 a D8 e as Notas técnicas. Nenhuma linha que decide hoje sai do hook
- prova: ANTES, a matriz com o hook de hoje mostra 267 combinações passando; DEPOIS, zero; os casos de hoje do safety-net.test.sh seguem verdes; os 98 inofensivos dão o resultado gravado no teste (94 passam, 4 barram); o git push com +ref e com :ref barra; um shlex.shlex( somado a uma cópia de pecas/ deixa a catraca vermelha; o cabeçalho do hook traz a regra da D7; e o hook chama o leitor uma vez por comando
- verifica: bash pecas/claude/hooks/safety-net.test.sh && python3 tests/trava-matriz.test.py
- executor: pleno
- decidir: trava: como os dois juízes recebem os eventos numa leitura só sem perder o exame de hoje, e onde o force por comando entra sem mexer na lista de seguros

### T-2203 — A trava-escrita repete o exame sobre a forma simples [pendente]
- refs: AC-2205
- depende: T-2200
- escreve: pecas/claude/hooks/trava-escrita.py, pecas/claude/hooks/trava-escrita.test.py
- possui: -
- le: LeitorDeShell
- contexto: pecas/claude/hooks/trava-escrita.py, o import do descascar e o main; docs/plans/141226-3-o-leitor-unico-do-shell/provas/escrita.py (as formas). O exame de hoje roda primeiro, e só quando ele não acha nada roda de novo sobre limpo(comando); o import do leitor_shell fica nesse ramo, e sem ele vale o exame de hoje (D1)
- prova: ANTES, seis formas de sed -i e de echo passam num subagente; DEPOIS, saem 2, e os 188 casos de hoje seguem verdes
- verifica: python3 pecas/claude/hooks/trava-escrita.test.py
- executor: pleno
- decidir: trava: o que a trava-escrita faz com o comando que o leitor não lê, sabendo que o safety-net o barra na mesma chamada

### T-2204 — A prova pelo pacote e a documentação [pendente]
- refs: AC-2206, AC-2207
- depende: T-2202, T-2203
- motivo_depende: a prova empacota as travas prontas, e a doc descreve o comportamento final delas
- escreve: docs/plans/141226-3-o-leitor-unico-do-shell/provas/pacote.sh, docs/DOCUMENTACAO.md, CHANGELOG.md
- possui: -
- le: -
- contexto: docs/plans/141226-3-o-leitor-unico-do-shell/provas/tempo.py (o teto), docs/plans/101226-2-a-conf-lida-sem-executar/provas/pacote.sh (o modelo: instala pelo tarball anterior, atualiza pelo novo e confere o hook instalado), docs/DOCUMENTACAO.md seção 10.1 e a linha da trava-escrita na tabela da seção 10, e o Fora de escopo deste plano (os limites)
- prova: o projeto instalado pela v1.6.2 e atualizado pelo tarball novo tem o leitor_shell.py e barra o git reset --hard em duas linhas nos dois runtimes, também com a trava-frente.py editada; o pacote.sh roda o tempo.py com o hook do tarball velho e o novo, e sai 1 acima de 60 ms; a doc e o CHANGELOG dizem o que mudou e o que a trava não vê
- verifica: sh docs/plans/141226-3-o-leitor-unico-do-shell/provas/pacote.sh && grep -q 'O que a trava não vê' docs/DOCUMENTACAO.md && grep -q 'o que a trava não consegue ler, ela barra' CHANGELOG.md && python3 manutencao/verificar-links.py docs/DOCUMENTACAO.md CHANGELOG.md
- executor: mecanico
```

## Fecho

1. `python3 tests/trava-matriz.test.py --tudo` com zero passando, e os dois sorteios com 100 mil casos cada e semente nova.
2. `sh testar.sh` verde.
3. O juiz de trava, sobre o diff das T-2202 e T-2203, com uma tarefa concreta: achar uma forma que o bash execute e a trava deixe passar, fora dos limites declarados. Achou, entra na matriz e se corrige no leitor.
4. O CI verde nas três pernas, depois do push do dono.
5. No índice: sai a pendência do `embrulho`; a da extração passa a citar a matriz e o sorteio como diferencial; entra a do leitor da `trava-frente`.

### NÃO CONFERIDO

| Item | Destino | Prova que fecha |
|---|---|---|
| O leitor no bash 3.2 e no Python 3.8 | T-2200 e Fecho, item 4 | o CI verde nas três pernas |
| A leitura única dentro do teto de 60 ms | T-2204 | o `provas/tempo.py` saindo 0 dentro do `pacote.sh` |
| A chegada pelo pacote nos dois runtimes | T-2204 | a saída do `provas/pacote.sh` |

## Comunicados

## Execução

## Conferência
