# A trava que não passa calada: várias linhas, o psql, a regra que falha e a conf lida como dado

> 10/12/2026 · kit `prumo` · arquivo vivo · status: concluído em 11/12/2026; CI verde nas três pernas; a 1.6.1 (versão, tag e publicação) é do dono · devs: 1 ·
> Nasce do pedido do dono em 10/12/2026: "plano para a safety-net.conf ser lida sem executar". Reescrito no mesmo dia, depois que dois juízes reprovaram o primeiro desenho e acharam um furo maior (`## Conferência`). O dono aprovou o desenho novo e a execução até os testes ficarem verdes, sem publicar.
> Provas em `101226-2-a-conf-lida-sem-executar/provas/`. `conf.sh`, `encadeado.py` e `stacks.py` rodam da raiz do kit; os `.txt` são as saídas em ad24219.

## Contexto

A trava de comandos (`pecas/claude/hooks/safety-net.sh`) deixa passar comando perigoso em quatro situações, e em nenhuma delas alguém fica sabendo:

- **O comando em várias linhas.** A lista de seguros (`:1259-1303`) libera pelo começo do comando. O que impede `cd x && rm -rf /` de sair por ela é o `is_chained` (`:1243-1245`), que só conhece `&&`, `||`, `;`, `|`, crase e `$(`. A quebra de linha e o `&` solto não contam: `cd x` numa linha e o `rm -rf /` na outra passa, e `ls & rm -rf /` também (`provas/encadeado.txt`). Dos 267 casos BLOQUEIA das fixtures que barram sozinhos, 164 passam assim. O furo está na 1.5.1, que o npm entrega, e na 1.6.0, que tem tag e o dono segurou no npm.
- **O `psql`.** A lista de seguros tem `"ps"*` (`:1273`), sem espaço, e `psql -c "DROP DATABASE x"` sai por ela, embora a regra do DROP exista (`:1509`).
- **A regra que falha.** O `check` (`:1305-1307`) lê a falha do `grep` (saída 2, como a de uma regex que o `grep` da máquina recusa) como "não achou", e o comando passa. Outros cinco `grep` que decidem têm o mesmo defeito: o do `is_chained` (`:1244`), o do push com força (`:1340`), o do interpretador (`:1442-1447`), o do `sudo` (`:1464`) e o do `tinker` (`:1528-1529`).
- **A conf executada.** A `safety-net.conf` é shell carregado com `.` (`:101`). `BLOCKED_EXIT_CODE=0` nela desliga a trava inteira, e qualquer comando nela roda duas vezes por chamada (`provas/conf.txt`, parte 1).

## Fora de escopo

- As regras por stack, que vão à 1.7.0 num plano próprio, depois do 091226-qualidade-estrutural (`## Herança para o plano das stacks`).
- A proteção da conf e do hook contra a escrita do agente: candidato próprio no índice (D9).
- Inverter a ordem entre a lista de seguros e as regras, e trocar o motor por Python: os dois juízes viram o preço (D2).
- As brechas de regra que os juízes acharam (`TRUNCATE` com nome entre aspas, `DROP ROLE`, `dropdb`, `awk` com `system`): entram na herança.
- O push, a tag e a publicação, que são do dono (D8).

## Decisões

- **D1. Encadeado é também a quebra de linha, o `&`, o `<(` e o `>(`.** Encadeado não é barrado: só deixa de sair pela lista de seguros, e as regras decidem. A conferência é sobre o `$ANALISADO`, num `case` do próprio bash, sem `grep`: ele não falha calado e enxerga a quebra de linha. Antes dela saem do texto os redirecionamentos `>&` e `&>`, então `ls 2>&1` e `ls &> x` não contam como encadeados; todo outro `&` conta. O preço é barrar o texto de várias linhas que só cita um comando perigoso, num `git commit -m` ou num `cat > arquivo <<EOF`. Por isso o bloqueio de um comando de várias linhas traz a saída na mensagem: `Se o texto so cita o comando, grave-o com o Write (no commit, git commit -F <arquivo>).`
- **D2. Na lista de seguros, o prefixo termina em espaço ou no fim do comando.** Vale para toda entrada sem espaço (`"ps"*`, `"top"*`, `"htop"*`, `"df"*`, `"du"*`, `"free"*`, `"uname"*`, `"git status"*` e as outras). A ordem fica: pôr as regras antes da lista barraria `grep "drop table" x` e `git log --grep`, que hoje passam.
- **D3. Regra que não roda barra.** Um ajudante só (`acha <regex>`) responde achou, não achou, ou barra quando o `grep` sai com mais de 1, dizendo que a regra da trava falhou. O `check` e os outros quatro pontos do Contexto passam a usá-lo, sempre no shell principal, porque dentro de `$( )` o `exit` do bloqueio não sai do hook. É a regra do cabeçalho do hook: a trava que falha barra.
- **D4. A conf é dado, e vale inteira ou não vale.** Ela vale quando toda linha é vazia, comentário (`#` no começo, com ou sem branco antes), `BANCO_NASCE_DE_MIGRATION=0` ou `BANCO_NASCE_DE_MIGRATION=1`, com branco ou `\r` sobrando no fim ou branco no começo. Não vale quando tem qualquer outra linha, quando traz o 0 e o 1 ao mesmo tempo, ou quando existe e não abre. `export`, aspas e comentário depois do valor não se aceitam: o aviso diz a forma certa. Motivo de ser o arquivo inteiro: num `if` de shell ou num conflito do git, a linha boa isolada liberaria a migration sem o dono querer.
- **D5. A conf que não vale não libera nada, não para o trabalho, e avisa.** Ela só serve para liberar, então a política estrita já é a segura. Substitui o D3 do 091226 (conf com erro barra todo comando), que fazia sentido com a conf executada; o dono aprovou a troca em 10/12/2026. O aviso traz a linha e a correção, em dois lugares: na mensagem de bloqueio do `migrate` e do `db:seed`, nos dois runtimes; e no `aviso-travas`, no Claude Code, no começo da sessão e no fim de cada resposta, até ser corrigida.
- **D6. Um leitor só (o contrato `modo-conf` do grafo).** Quem lê a conf é o hook. `safety-net.sh --conf` só a confere, antes de ler a entrada: sai 0, calado, quando ela vale ou não existe; sai 2, com uma linha na saída padrão, quando não vale. O `aviso-travas` chama esse modo e não relê o arquivo. A saída não pode ser 1, porque o `trap` do começo do hook (`:17`) troca o 1 por 2. O texto da linha sai só com caracteres imprimíveis, cortado em 80:
  - linha errada: `safety-net.conf, linha <n>: <texto>. Por isso ela não libera nada. Correção: apague a linha, ou deixe só BANCO_NASCE_DE_MIGRATION=1 (libera migrate e db:seed) ou BANCO_NASCE_DE_MIGRATION=0.`
  - 0 e 1 juntos: o mesmo, com `a chave aparece com 0 e com 1` no lugar do texto;
  - não abre: `safety-net.conf não abre para leitura. Por isso ela não libera nada. Correção: chmod u+r <caminho>.`
- **D7. Só a conf libera.** O hook põe `BANCO_NASCE_DE_MIGRATION=0` antes de lê-la: a variável vinda do ambiente deixa de valer. A checagem por subshell (`:70-103`) sai inteira, com o `trap` rearmado de `:102`.
- **D8. Sai na 1.6.1, e o plano para antes do push.** O dono segurou a 1.6.0 no npm. O push abre o furo a quem lê o repositório antes de haver correção no npm, então a hora dele, da tag e da publicação é do dono. O CI nas três pernas depende do push, e se confere depois dele.
- **D9. A `trava-escrita` não impede um agente de escrever na conf, e isso fica fora.** Ela barra a escrita pelo Bash só em subagente (`pecas/claude/hooks/trava-escrita.py:597-600`); o Edit e o Write passam em qualquer sessão. Com a conf lida como dado, quem a escreve só libera ou deixa de liberar o `migrate` e o `db:seed`. O candidato próprio está no índice.
- **D10. A doc promete proteção contra acidente, não segurança.** A trava barra os comandos destrutivos conhecidos, na forma comum. Segurança é sandbox, usuário de banco sem permissão de apagar e branch protegida.

## Histórias

### US-2000 — A trava barra o perigo conhecido, ou diz por que não vale

Como `dono de um projeto com o prumo`, quero que o comando perigoso seja barrado em qualquer forma comum de escrevê-lo, e que a trava avise quando algo nela não funciona, para não descobrir depois do estrago.

#### AC-2000 — O comando em várias linhas é barrado

- **Dado** cada um de `rm -rf /`, `git reset --hard`, `git push --force origin main`, `php artisan migrate:fresh` e `psql -c "DROP DATABASE x"`, precedido de cada um de `cd x`, `echo oi`, `git status`, `ls` e `cat x`
- **Quando** os dois se juntam por quebra de linha ou por ` & `, e o destrutivo vem também dentro de `cat <(...)`
- **Então** o hook sai 2, e o de várias linhas traz a saída do D1 na mensagem; um `cat > doc.md <<EOF` cujo texto cite `git reset --hard` também sai 2, que é o preço do D1; e `cd x` com `ls` na outra linha, `ls 2>&1`, `ls &> x`, `grep "drop table" x 2>&1` e `npm test & wait` saem 0

Verificação:
1. `sh pecas/claude/hooks/safety-net.test.sh`

#### AC-2001 — A palavra que só começa como um comando seguro não sai pela lista

- **Dado** `psql -c "DROP DATABASE x"`, `psql -c 'DELETE FROM x'` e `git difftool` seguido de um texto que uma regra barra
- **Quando** o hook os recebe
- **Então** sai 2; e `ps aux`, `ps`, `df -h`, `du -sh .`, `free -m`, `uname -a` e `git status` saem 0

Verificação:
1. `sh pecas/claude/hooks/safety-net.test.sh`

#### AC-2002 — A regra que falha barra

- **Dado** um `grep` no PATH que sai 2
- **Quando** o hook recebe `git reset --hard`, `cd x && git reset --hard` e `npm test`
- **Então** sai 2, dizendo que a regra da trava falhou; e com o `grep` normal, um comando inofensivo de 200 KB sai 0

Verificação:
1. `sh pecas/claude/hooks/safety-net.test.sh`

#### AC-2003 — A conf é dado, e a que não vale não libera nada

- **Dado** cada um dos 14 confs de `safety-net.test.sh:181`, os três de `:195-204`, os dos laços de `:208` (desvio de fd) e `:230` (trap), e confs com `BLOCKED_EXIT_CODE=0`, com `touch <marca>`, com `BANCO_NASCE_DE_MIGRATION=$(touch <marca>)`, com a chave digitada errada, com `export`, com aspas, com 0 e 1, com a linha boa dentro de um `if` e de um conflito do git, e sem permissão de leitura
- **Quando** o hook recebe `ls`, `php artisan migrate` e `git reset --hard`
- **Então** o `ls` sai 0, os outros dois saem 2, a mensagem do `migrate` traz a correção do D6, e a marca não existe; o caso sem permissão se pula quando quem roda é o root

Verificação:
1. `sh pecas/claude/hooks/safety-net.test.sh`

#### AC-2004 — A conf válida libera como antes

- **Dado** `BANCO_NASCE_DE_MIGRATION=1` sozinho, com comentário e linha vazia antes, com branco no começo e no fim, com CRLF, sem `\n` no fim, e sob o `trap '' PIPE QUIT` herdado de `safety-net.test.sh:225-229`
- **Quando** o hook recebe `php artisan migrate`, `php artisan db:seed`, `php artisan migrate:fresh` e `ls`
- **Então** os dois primeiros e o `ls` saem 0, e o `migrate:fresh` sai 2; com `=0`, sem conf, ou só com a variável no ambiente, o `migrate` sai 2

Verificação:
1. `sh pecas/claude/hooks/safety-net.test.sh`

#### AC-2005 — O usuário é avisado da conf que não vale

- **Dado** uma conf que não vale ao lado do hook
- **Quando** o `aviso-travas` roda no SessionStart e no Stop
- **Então** mostra a linha e a correção do D6, e para de mostrar quando a conf é corrigida ou apagada; sem conf, ou com a conf válida, nada muda no que ele mostra hoje

Verificação:
1. `python3 pecas/claude/hooks/aviso-travas.test.py`

#### AC-2006 — O OpenCode barra igual

- **Dado** o plugin do OpenCode, com uma conf que não vale
- **Quando** recebe `ls`, `php artisan migrate` e `cd x` com um comando destrutivo na outra linha
- **Então** o `ls` passa, e os outros dois barram, o `migrate` com a correção na mensagem

Verificação:
1. `node pecas/opencode/plugins/safety-net.test.mjs`

#### AC-2007 — A doc diz o que a trava faz e o que não promete

- **Dado** que `COMO-REPLICAR.md:69` e a seção 10.1 de `docs/DOCUMENTACAO.md` (`:860`) não dizem o formato da conf, e que o `CHANGELOG.md:22` registra o limite dela
- **Quando** a doc é lida
- **Então** ela diz o formato (D4), o que acontece quando a conf não vale (D5), que a variável de ambiente não vale mais (D7) e o que a trava promete (D10); o CHANGELOG traz a 1.6.1 com os quatro consertos e as mudanças de comportamento (D1, D5 e D7)

Verificação:
1. `python3 manutencao/verificar-links.py COMO-REPLICAR.md docs/DOCUMENTACAO.md CHANGELOG.md`
2. `grep -c 'safety-net.conf' COMO-REPLICAR.md docs/DOCUMENTACAO.md CHANGELOG.md` acha a conf nos três

#### AC-2008 — A atualização pelo pacote leva a trava nova e deixa a conf

- **Dado** um projeto instalado pelo tarball da versão anterior, com uma conf de comentário e `BANCO_NASCE_DE_MIGRATION=1`
- **Quando** o `atualizar --aplicar` do tarball novo roda
- **Então** a conf fica igual byte a byte; o hook instalado deixa passar `php artisan migrate` e barra `cd x` com `git reset --hard` na outra linha; e com a conf trocada por `BLOCKED_EXIT_CODE=0`, o `ls` sai 0 e o `git reset --hard` sai 2, em cada runtime do harness

Verificação:
1. `sh docs/plans/101226-2-a-conf-lida-sem-executar/provas/pacote.sh`, com a saída em `provas/pacote.txt`

## Notas técnicas

- **Ids.** `verificar-plano.sh --ids docs/plans` diz que o plano novo começa em T-2000 (maior em uso: T-1921).
- **Onde moram os casos.** No `safety-net.test.sh`, que é peça do kit e vai na atualização. O `safety-net.fixtures.txt` é do projeto, nunca se atualiza, e guarda um comando por linha, o que não serve ao comando de várias linhas.
- **O laço de mutação de `safety-net.test.sh:248-261`** ancora na linha do `trap` rearmado (`safety-net.sh:102`), que sai: ele passa a ancorar na chamada do leitor da conf. Os casos de `:208-247`, que armavam trap e desviavam fd, passam a esperar o que o AC-2003 diz.
- **Troca sem regressão.** O que deixa de barrar é só o comando inofensivo com a conf errada (D5). Nenhum destrutivo que barra hoje passa a passar.
- **A fila.** Conferida em 10/12/2026 com o validador: nenhum arquivo em comum com o 091226-qualidade-estrutural. A T-1914 dele é dona do `ATUALIZAR.md` e do `tests/atualizacao-pacote.test.sh`, e este plano não os escreve. A linha do `ATUALIZAR.md:270` segue certa, e o teste permanente da conf na atualização entra depois da T-1914.
- **Os avisos `escreve-sem-o-teste`.** Apontam testes que citam pelo nome os arquivos das tarefas. O portão `sh testar.sh` do fecho confere que eles seguem valendo.

## Herança para o plano das stacks

O dono aprovou em 10/12/2026 este desenho para a 1.7.0, julgado por dois juízes:

- **Regras do kit, sempre ligadas, sem detectar a stack.** De 15 a 25 comandos, por ferramenta e subcomando (`rails db:drop`, `prisma migrate reset`). Palavra solta (`reset`, `flush`, `clean`) barrou 17 de 20 comandos legítimos. Hoje passam 31 dos 36 destrutivos de `provas/stacks.txt`.
- **Regras do projeto na própria `safety-net.conf`**, em linhas de bloqueio com texto literal, nunca regex. A segunda fase da instalação lê os scripts do projeto, propõe, e o dono aprova. O `COMO-REPLICAR.md:349` já manda testar o destrutivo da stack, e o hook não tem onde receber a regra.
- **Critério de entrada de uma regra:** perda sem volta, comando único, um caso que barra, um que passa, e o que fazer no lugar.
- **`BANCO_NASCE_DE_MIGRATION` passa a valer para qualquer stack:** libera a migration comum, nunca o que zera o banco.
- **Fora:** pedir confirmação (o plugin do OpenCode só conhece 0 e 2), arquivo novo de regras, ligar só a stack detectada.
- **Brechas a cobrir:** `TRUNCATE` com nome entre aspas, `DROP ROLE` e `DROP TYPE`, `dropdb`, `psql -f`, `terraform destroy`, `docker compose down -v`.
- Revê a decisão de 19/11/2026 de só prometer Laravel e Quasar.

## Suposições

| ID | Suposição | Status | Resolução |
|---|---|---|---|
| ASM-2000 | As confs dos projetos usam só a forma que a doc mostra (`BANCO_NASCE_DE_MIGRATION=1`) | aberta | Conf fora dela deixa de liberar e o aviso traz a correção |

## Perguntas em aberto

| ID | Pergunta | Status | Resposta |
|---|---|---|---|
| QF-2000 | Aprovar o desenho novo e a execução? | respondida | sim, em 10/12/2026: reescrever, passar pelos juízes e executar até os testes ficarem verdes, sem publicar |
| QF-2001 | A proteção contra a escrita do agente fica fora (D9)? | respondida | sim, em 10/12/2026 |
| QF-2002 | A conf que não vale deixa de barrar tudo, e passa a não liberar nada, com aviso e correção (D5)? | respondida | sim, em 10/12/2026: parar o trabalho e passar calada incomodam; o perigo precisa de sinalização e de proposta de correção |
| QF-2003 | Este plano passa na frente do 091226-qualidade-estrutural e sai como 1.6.1? | respondida | sim, em 10/12/2026; o dono segurou a 1.6.0 no npm |

## Grafo de execução

```plano
limite: 2
devs: 1
justificativa: 6 tarefas em 3 etapas; a T-2000 e a T-2001 escrevem o mesmo safety-net.sh e saem em série; o aviso, o OpenCode, a doc e o pacote esperam a trava nova, porque provam ou descrevem o comportamento dela
motivo_serial: a etapa 1 é só a T-2000 porque a T-2001 escreve os mesmos dois arquivos, e tudo o mais prova ou descreve o hook que as duas deixam
parada: depois da etapa 3, o juiz de trava sobre o diff da T-2000 à T-2003, com as mutações; o fecho é o sh testar.sh verde, e o plano para antes do push, que é do dono (D8)

### T-2000 — O comando em várias linhas, o psql e a regra que falha são barrados [concluida]
- refs: AC-2000, AC-2001, AC-2002
- depende: -
- escreve: pecas/claude/hooks/safety-net.sh, pecas/claude/hooks/safety-net.test.sh
- possui: -
- le: -
- contexto: D1, D2 e D3; safety-net.sh:1211-1213 (o ANALISADO), :1241-1254 (is_chained e allow_simple), :1256-1303 (a lista de seguros, com toda entrada sem espaço antes do asterisco), :1305-1307 (o check) e os outros pontos do D3 (:1340, :1442-1447, :1464, :1528-1529); o block() para a saída do D1; safety-net.test.sh:150-176 (o conf_caso, modelo de caso fora das fixtures); provas/encadeado.py (os pares já montados)
- prova: os casos dos três AC passam, e a suíte inteira segue verde; mutação: tirar a quebra de linha do is_chained, voltar o "ps"* e fazer o acha tratar a saída 2 como não achou fazem, cada um, o seu caso falhar
- verifica: sh pecas/claude/hooks/safety-net.test.sh
- executor: pleno
- decidir: trava: como o acha lê o status do grep, e não o do printf, sem barrar por engano quando o printf morre com SIGPIPE num comando longo, no bash 3.2 do macOS e no GNU e no BSD grep

### T-2001 — A conf lida como dado, com aviso quando não vale [concluida]
- refs: AC-2003, AC-2004
- depende: T-2000
- escreve: pecas/claude/hooks/safety-net.sh, pecas/claude/hooks/safety-net.test.sh
- possui: modo-conf
- le: -
- contexto: D4 a D7 (a gramática, o que acontece, o modo --conf com os textos, e o que sai); safety-net.sh:17 (o trap que troca o 1 por 2), :30-35 (o comentário da calibração), :40 (a leitura da entrada, depois do modo --conf, que lê ${1:-} por causa do set -u e imprime e sai sem o block, ainda não definido ali), :70-103 (o que sai), e os dois usos de BANCO_NASCE_DE_MIGRATION com as mensagens do migrate e do db:seed, que ganham o aviso; safety-net.test.sh:150-261 (os casos de conf, que passam a esperar o AC-2003, e o laço de mutação das Notas técnicas)
- prova: os casos dos dois AC passam; mutação: voltar o `. "$CONF"` faz o caso da marca falhar, e aceitar qualquer linha faz o caso do conflito do git falhar
- verifica: sh pecas/claude/hooks/safety-net.test.sh
- executor: pleno
- decidir: trava: como achar a primeira linha que não vale no bash 3.2, sem expandir nada do arquivo, sem perder a última linha sem \n, com a linha só de \r valendo como vazia, e sem tomar a falha de leitura por conf válida

### T-2002 — O usuário é avisado da conf que não vale [concluida]
- refs: AC-2005
- depende: T-2001
- escreve: pecas/claude/hooks/aviso-travas.py, pecas/claude/hooks/aviso-travas.test.py
- possui: -
- le: modo-conf
- contexto: D5 e D6; aviso-travas.py:2-12 (o que cada evento confere) e a conferência da trava de commit, que é o modelo: a da conf roda nos dois eventos, chama bash no safety-net.sh da mesma pasta com --conf, com stdin=subprocess.DEVNULL e timeout=2, e mostra a linha recebida pelo mesmo canal (systemMessage); só é aviso a saída 2 com uma linha que começa por safety-net.conf na saída padrão, porque um hook antigo, sem o modo, também sai 2; hook ausente ou que estoura o tempo não vira aviso; no teste, copiar aviso-travas.py e safety-net.sh para uma pasta temporária e gravar a conf lá, nunca em pecas/
- prova: os casos do AC-2005 passam nos dois eventos; mutação: ignorar a saída 2 faz o caso falhar
- verifica: python3 pecas/claude/hooks/aviso-travas.test.py
- executor: mecanico
- decidir: -

### T-2003 — O OpenCode barra igual [concluida]
- refs: AC-2006
- depende: T-2001
- motivo_depende: o caso prova pelo plugin o comportamento do hook que a T-2000 e a T-2001 escrevem
- escreve: pecas/opencode/plugins/safety-net.test.mjs
- possui: -
- le: -
- contexto: safety-net.test.mjs:363-369 (o laço conf-exit e conf-sintaxe, que esperava bloqueio de tudo pelo D3 do 091226 e passa a esperar o AC-2006), com um caso novo do comando em duas linhas
- prova: com a conf que não vale, o ls passa e o migrate barra com a correção; o comando em duas linhas barra
- verifica: node pecas/opencode/plugins/safety-net.test.mjs
- executor: mecanico
- decidir: -

### T-2004 — A doc diz o que a trava faz e o que não promete [concluida]
- refs: AC-2007
- depende: T-2001
- motivo_depende: a doc descreve a mensagem e o comportamento que a T-2000 e a T-2001 deixam no hook
- escreve: COMO-REPLICAR.md, docs/DOCUMENTACAO.md, CHANGELOG.md
- possui: -
- le: -
- contexto: D1 (com o preço e a saída), D3, D4, D5, D7 e D10; COMO-REPLICAR.md:69 (a linha da conf); docs/DOCUMENTACAO.md:860 (a seção 10.1, que ganha um parágrafo da conf e um do que a trava promete); CHANGELOG.md:7 (a seção da 1.6.0: a 1.6.1 entra acima dela, no mesmo formato, com as mudanças de comportamento em negrito, e dizendo que fecha o limite da conf que a 1.6.0 registrou); sem o passo a passo de como furar a trava
- prova: os três arquivos dizem o que o AC-2007 pede, e os links conferem
- verifica: python3 manutencao/verificar-links.py COMO-REPLICAR.md docs/DOCUMENTACAO.md CHANGELOG.md && grep -c 'safety-net.conf' COMO-REPLICAR.md docs/DOCUMENTACAO.md CHANGELOG.md
- executor: mecanico
- decidir: -

### T-2005 — A atualização pelo pacote leva a trava nova e deixa a conf [concluida]
- refs: AC-2008
- depende: T-2001
- motivo_depende: a cópia prova pelo pacote o comportamento do hook que a T-2000 e a T-2001 escrevem
- escreve: docs/plans/101226-2-a-conf-lida-sem-executar/provas/pacote.sh, docs/plans/101226-2-a-conf-lida-sem-executar/provas/pacote.txt
- possui: -
- le: @tests/atualizacao-pacote.test.sh
- contexto: tests/atualizacao-pacote.test.sh é o modelo e não muda (é da T-1914 do 091226-qualidade-estrutural): pacote.sh é uma cópia que, por runtime, grava em $P/.claude/hooks/safety-net.conf um comentário e BANCO_NASCE_DE_MIGRATION=1 entre o instalar (:164-165) e o diagnóstico (:173), e depois do --aplicar (:190-193) soma os casos do AC-2008, com a função conferir de lá; o hook do projeto é $P/.claude/hooks/safety-net.sh nos dois runtimes e recebe o JSON pela entrada; o KIT de :21 vira a raiz do kit (git rev-parse --show-toplevel); o pacote novo sai de um clone do HEAD, então a T-2000 e a T-2001 precisam estar commitadas
- prova: pacote.txt mostra os casos do AC-2008 nos três runtimes
- verifica: sh docs/plans/101226-2-a-conf-lida-sem-executar/provas/pacote.sh
- executor: mecanico
- decidir: -
```

## Conferência

- **Primeira versão** (só a conf): juiz de coerência em 10/12/2026, 4 CORRIGE e 2 NOTA, acolhidos.
- **O desenho**, a pedido do dono, em 10/12/2026: um juiz de arquitetura (`juiz-forte`, modelo igual ao do autor) e um adversarial (`juiz-medio`), cada um sem saber a preferência da sessão. Os dois reprovaram. O de arquitetura achou o furo das várias linhas e a regra que falha calada, e a sessão reproduziu o primeiro na 1.5.1 e na 1.6.0; mandou cortar a gramática da conf, o arquivo novo de regras e a confirmação. O adversarial mostrou que ignorar só a linha errada da conf libera a migration num conflito do git (daí o D4) e mediu o preço de pôr as regras antes da lista de seguros (daí o D2).
- **O plano reescrito:** juiz de coerência (`juiz-medio`) em 10/12/2026, 7 CORRIGE e 3 NOTA. Acolhidos: os outros cinco `grep` que falham calados (D3), o preço do heredoc e a regra do `&` (D1), o teste do aviso fora de `pecas/` (T-2002), os casos sem destino (AC-2003 e AC-2004), dois números de linha e a ordem da doc (T-2004). Rejeitados, com a linha conferida na fonte: `is_chained` em `:1243-1245`, a lista de seguros em `:1256-1303` e o comentário da calibração em `:30-35` estavam certos.
- **A trava depois da etapa 3**, sobre o diff da T-2000 à T-2003, com 29 sondas numa cópia do hook: painel de trava e segurança, juiz-forte, 0 BLOQUEIA, 1 CORRIGE, 1 NOTA, 1 dispensado, 1 LIMITE. **Aceitos:** o CORRIGE. A conf que existe mas não é arquivo comum (FIFO, link para `/dev/zero`) pendurava o `--conf` e o hook; corrigido em 3ceac09, o `[ -f ]` a manda ao aviso "não é um arquivo comum". **NOTA, registrada:** uma conf com NUL antes do valor passa, porque o NUL some na leitura por `$( )`, e sai um aviso no stderr; o risco é baixo, porque só o dono escreve a conf. Fica como está. **Dispensado:** o `&>` seguido de comando, porque é redirecionamento no bash e no zsh, e o juiz não provou nenhum runtime que rode o hook em sh POSIX. **LIMITE:** o bash 3.2 e o grep BSD não existem nesta máquina; o `${t//'>&'/ }` no bash 3.2, e se algum regex das regras faz o grep BSD sair 2, só o CI do Mac prova. Fica para o dono conferir a perna do Mac depois do push. **Rebatidos:** nenhum.

## Execução

- **T-2000** · concluída em 10/12/2026. O `pleno` escreveu a trava e os casos; o condutor parou no limite semanal do Sonnet antes do commit, e a sessão principal fez a triagem e o commit. A suíte do safety-net deu 824 passaram e 0 falharam (eram 738), e as mutações da prova deixaram cada uma a suíte vermelha: a quebra de linha fora do `is_chained`, o `"ps"*` de volta, e o `acha` que toma a falha do `grep` por "não achou". Desvio: o texto analisado vai aos dois juízes em Python pela entrada, e não pelo ambiente, para o comando de 200 KB do AC-2002 passar.
- **T-2001** · concluída em 10/12/2026, no commit f3dbd83. O `pleno` escreveu o leitor `ler_conf` (`safety-net.sh:49-83`): a conf lida pelo `cat` num `if !`, e a falha de leitura vira o aviso de "não abre", nunca conf válida. As linhas são cortadas só por expansão de parâmetro, então a última linha sem `\n` entra, e o corte do branco no começo e no fim faz a linha só de `\r` valer como vazia. O hook põe a chave em 0 antes de ler. O modo `--conf` (`:88-92`) vem antes da leitura da entrada. A checagem por subshell e o `trap` rearmado saíram. O `migrate` e o `db:seed` levam o aviso na mensagem de bloqueio. Nos testes: 40 confs que não valem (AC-2003), 8 válidas sob `trap '' PIPE QUIT` e os casos de `=0`, sem conf e só com a variável no ambiente (AC-2004), e 10 casos do `--conf`. O laço de mutação ancora no `trap falha_da_trava EXIT` e na chamada `ler_conf`. A suíte deu 862 passaram e 0 falharam (eram 824). Mutações da prova, cada uma numa cópia: com o `. "$CONF"` de volta, 43 falhas, entre elas o caso da marca ("conf que nao vale (touch <marca>): a conf rodou (a marca existe)"); aceitando qualquer linha, 44 falhas, entre elas o caso do conflito do git ("php artisan migrate saiu 0 (esperado 2)"). O `sh testar.sh` não fechou em 10 minutos. Até ali vieram duas falhas: `pecas/opencode/plugins/safety-net.test.mjs`, com 2 casos que esperam a conf que barra tudo e que são da T-2003; e o `tests/empacotamento.test.sh`, com o tarball de 3163671 bytes acima do teto de 3 MB, que o `historico/` faz crescer a cada commit de peça.
- **T-2002** · concluída em 10/12/2026, no commit 4d81b5c. O `mecanico` somou ao `aviso-travas.py` a `conf_do_safety_net()` (`:58-72`), que roda `bash safety-net.sh --conf` da mesma pasta com a entrada vazia e 2 s de teto, nos dois eventos; só vira aviso a saída 2 com uma linha que começa por `safety-net.conf`, e toda falha devolve nada. O teste passou a rodar o hook de uma cópia numa pasta temporária, com a conf gravada lá: a conf que não vale avisa nos dois eventos, e corrigida, apagada ou ausente não avisa; o hook falso que sai 2 sem a linha, o ausente e o que dorme além do teto não avisam. A suíte deu 28 ok e 0 falha. Mutação da prova, numa cópia: ignorar a saída 2 (`returncode != 2` trocado por `== 2`) deu 2 falhas, entre elas "conf que nao vale: a linha e a correcao, no Stop e na abertura".
- **T-2003** · concluída em 10/12/2026, no commit 8a77b0e. O `mecanico` trocou o laço `conf-exit` e `conf-sintaxe` do `safety-net.test.mjs` (`:363-381`): com a conf que não vale, o `ls` passa e o `php artisan migrate` barra com o arquivo, a linha e a correção; e somou o comando em duas linhas, que barra o destrutivo da segunda. A suíte deu 586 passaram e 0 falharam (eram 579 e 2 falhas). Mutação, numa cópia: o `ls` esperado como bloqueio deu as 2 falhas dos dois casos de conf.
- **T-2004** · concluída em 10/12/2026, no commit 7f33666. O `mecanico` reescreveu a linha da conf no `COMO-REPLICAR.md:69` (o formato, a conf que não vale não libera e avisa, e a variável de ambiente que não libera mais); somou à seção 10.1 de `docs/DOCUMENTACAO.md` quatro parágrafos: o que a trava promete (D10), a conf (D4 a D7), o comando de várias linhas (D1, com o preço e a saída) e a regra que não roda (D3); e pôs a 1.6.1 acima da 1.6.0 no `CHANGELOG.md`, com os quatro consertos e as três mudanças de comportamento em negrito. Os links conferem nos três arquivos, e a conf aparece em todos (1, 1 e 3). O `juiz-regra.test.py` e o `atualizar.test.py` seguem verdes. O `package.json` segue na 1.6.0: a versão é do dono (D8).
- **T-2005** · concluída em 10/12/2026, no commit c6cd82b. O `mecanico` copiou o `tests/atualizacao-pacote.test.sh` em `provas/pacote.sh`, com o kit pela raiz do git, a conf gravada antes do diagnóstico, a comparação byte a byte e os casos do AC-2008 depois do `--aplicar`, e a troca por `BLOCKED_EXIT_CODE=0` no fim de cada runtime, para não mexer no diagnóstico. O `provas/pacote.txt` deu 47 ok e 0 falha nos três runtimes. Mutação, numa cópia: esperar saída 0 do comando destrutivo com a conf trocada deu 3 falhas, uma por runtime.
- **Correção do juiz de trava** (sobre a T-2001) · 10/12/2026, no commit 3ceac09. Achado: a conf que existe e não é arquivo comum (um fifo, um link para `/dev/zero`) pendurava o `cat` do `ler_conf`, e o `--conf` e o hook com `ls` estouravam o teto, contra o D6. O `mecanico` somou o `[ -f "$CONF" ]` depois do `[ -e ]` (`safety-net.sh:56`): a conf que não é arquivo comum não é lida, não libera nada e dá o aviso de uma linha "safety-net.conf não é um arquivo comum", com a correção. O diretório no lugar da conf passou a cair nesse aviso. No teste, um caso com `mkfifo`, pelo python3 com teto de 5 s por chamada (o macOS não tem `timeout`): o `--conf` sai 2 com a linha, o `ls` sai 0 e o `migrate` barra com o aviso. A suíte deu 865 passaram e 0 falharam (eram 862); o `safety-net.test.mjs` 586 e 0, e o `aviso-travas.test.py` 0 falha. Mutação, numa cópia: sem o `[ -f ]`, 4 falhas (as três do fifo, por estouro do teto, e o aviso do diretório), sem pendurar a suíte.
