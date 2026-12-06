# O custo da etapa: medir a causa das respostas de uma ferramenta só e das negações, e só depois corrigir

> **Conferência adiada para a vez deste plano: contraditório proporcional ao risco e perto da execução, por decisão do dono em 06/12/2026.**
>
> 05/12/2026 · kit `prumo` · arquivo vivo · status: aprovado em 06/12/2026 · devs: 1 ·
> Frente B da otimização. O estudo da T-1200 roda na máquina onde está a transcrição f8f6f29c, que é a da
> fase do [041226-5](041226-5-componentes-do-atualizar.md); a T-1201 roda em qualquer máquina.
> Objetivo: a etapa é o executor mais caro, e o sinal de lote não muda o comportamento dela. Este plano mede e
> prova a causa. Ele não corrige: a correção é a seção `## Se a causa se prova`, que só vira tarefa com o ok do
> dono, como a `## Se desce` do [051226-3](051226-3-a-etapa-no-degrau-pleno.md).

## Contexto

**As provas que já existem.**

- **A fase do 041226-5** (`docs/plans/041226-5-componentes-do-atualizar.md:676-684`, "Medição final", de
  05/12/2026, medida **da sessão inteira**): a etapa foi o executor mais caro, com US$ 7,75 em 212 chamadas
  (`:679-680`); em 91,4% das respostas da etapa a resposta usou uma ferramenta só, contra 79,8% do `pleno` e
  75,1% do `mecanico` (`:682-683`); dos 28 erros da sessão, 16 foram negação do ambiente (`:683`): a linha
  ERROS não separa por agente (`pecas/claude/medir-consumo.py:1049`), então não se sabe quantos dos 16 são da
  etapa; o LOTE ficou em 79,5%, com meta de no máximo 60% (`:682`, `META_LOTE` em
  `pecas/claude/medir-consumo.py:133`).
- **A medida local de 05/12/2026**, fixada aqui porque a transcrição só existe na máquina que a mediu: a etapa
  da T-803 (sessão b9ca77db, transcrição `<pasta de transcrições do Claude Code do projeto>/b9ca77db-*/subagents/agent-abdf15fd54b4377a1.jsonl`)
  teve 18 respostas com ferramenta e 17 com uma só, contadas por `message.id`, como o medidor agrupa
  (`medir-consumo.py:622` e `:667`); `python3 pecas/claude/medir-consumo.py --sessao b9ca77db | grep ^LOTE` dá
  `etapa 94.4% (n=18)`. Foram 4 avisos de lote entregues
  (`grep 'respostas seguidas' <arquivo> | grep -c '"hook_additional_context"'`). A retomada
  a31a3a0c/agent-a55703d650210c095 teve 4 de 4. O aviso chega à etapa e não muda o comportamento. O hook é
  `pecas/claude/hooks/aviso-lote.py`, que separa a contagem por `agent_id` (`:34`) e está registrado no
  `PostToolBatch` (`pecas/claude/settings.json:190`). Ele manda o agente agrupar chamadas independentes, mas
  não sabe de que tipo é o agente: o evento traz `agent_type` (`pecas/claude/hooks/trava-escrita.py:150` o
  lê), e o `aviso-lote.py` não.
- **O retrabalho não separa nada.** `historico()` lê o `git log --no-merges` inteiro, filtrado só pela data
  (`pecas/claude/medir-consumo.py:716-743`), e `retrabalho()` conta os `fix` que tocam arquivo de um `feat` ou
  `refactor` dos 14 dias anteriores (`:751-757`), de todos os planos e frentes juntos (o 041226-5 diz
  "do histórico inteiro e não da frente B", `:683-684`). Com `--sessao`, o medidor nem o calcula
  (`:1208-1209`: `commits = None if sessao` e `qualidade = None if sessao`).

**O que não se sabe.** (a) Se as respostas de uma ferramenta só da etapa são dependentes (a chamada seguinte
usa o resultado da anterior: não há o que agrupar) ou independentes (podiam ter ido na mesma resposta). Se são
dependentes, o aviso de lote cobra da etapa o que ela não pode cumprir; se são independentes, a regra da etapa
está fraca. (b) De onde vêm as negações do ambiente da sessão, e quantas são da etapa: que comando, que trava,
que instrução levou a ele. Nenhuma correção é sensata antes disso.

## Fora de escopo

- **A correção.** É a seção `## Se a causa se prova`. Nenhuma linha dela entra na árvore sem o ok do dono.
- **O experimento da etapa no `sonnet`** é do [051226-3](051226-3-a-etapa-no-degrau-pleno.md). A ordem entre
  os dois é a D5.
- **O retrabalho por janela.** Sem `--sessao`, o bloco QUALIDADE (`medir-consumo.py:1210-1222`) fica como está;
  o que a T-1201 muda é o `:1208-1209`, que hoje o desliga com `--sessao`.
- **Os outros executores.** O estudo mede a etapa, e o `pleno` e o `mecanico` só entram como comparação.
- **A transcrição local da etapa da T-803.** Fica fixada no Contexto, com os números; a T-1200 estuda só a
  f8f6f29c, na máquina da frente B.

## Decisões

- **D1. Medir e provar antes de corrigir.** A T-1200 e a T-1201 não mudam nenhum comportamento do kit: uma
  escreve o estudo neste arquivo, a outra só ensina o medidor a separar o retrabalho.
- **D2. A regra da causa, fixada antes de medir (05/12/2026).** Resposta de uma ferramenta só é
  **dependente** se o `input` da chamada da resposta seguinte da mesma conversa contém um trecho de pelo menos
  8 caracteres (caminho, id, hash, nome) que está no resultado da chamada anterior e não estava na conversa
  antes dela; senão é **independente**. A regra se confere à mão numa amostra de min(20, todas) respostas por
  transcrição, com uma linha `Amostra` por transcrição e `acertos n/m`. A causa de lote, medida nas etapas da
  f8f6f29c, é:
  1. `dependentes` se os independentes são menos de 30% das respostas de uma ferramenta só;
  2. `independentes` se são 30% ou mais;
  3. `mistas` se a taxa de acerto da amostra, em alguma transcrição, é menor que 80%: a regra não decide, e a
     decisão é do dono.
- **D3. As negações, uma por uma.** O medidor classifica a negação do ambiente por `classe_erro`
  (`medir-consumo.py:170` e `:473-480`) e a conta da **sessão inteira**: o N é o que
  `python3 pecas/claude/medir-consumo.py --sessao f8f6f29c | grep ^ERROS` der no dia (o 041226-5 disse 16).
  Cada uma das N ganha uma linha: o agente que a recebeu, o comando, a trava que o negou (o hook e a mensagem,
  com arquivo:linha) e a instrução que levou a ele (o arquivo:linha da peça, da skill ou do prompt que mandou
  fazer assim). Um par trava e instrução que se repete em 2 ou mais das N é candidato a correção, e o par que é
  da etapa pesa mais.
- **D4. O retrabalho pela sessão.** Com `--sessao <id>`, o medidor imprime o retrabalho só dos commits das
  tarefas que a sessão fez. A T-1201 decide como se acha esse conjunto (pelo `T-NNN` dos commits que a sessão
  fez, ou pelo plano e frente do registro do 051226-2) e muda o `:1208-1209`. Sem `--sessao`, a saída é a de
  hoje, byte a byte.
- **D5. A ordem com o 051226-3 é do dono.** O estudo deveria vir **antes** do experimento do 051226-3 (a T-1000
  dele): se a correção sair, o experimento mede a etapa já corrigida, e não uma etapa que paga lote e negação à
  toa. O 051226-3 diz que o experimento espera o ok do dono para gastar a cota (`:3`); a ordem entre os dois
  planos é pergunta ao dono, e este plano não a decide. A T-1201 move linhas do `medir-consumo.py` que a T-1000
  do 051226-3 cita (`:212-222` e `:997-1001`): se o 051226-3 rodar depois, a T-1000 lê por nome (`--sessao`,
  `AGENTE`), não pelo número da linha.

## Critérios de aceite

#### AC-1200 — O estudo separa as respostas de uma ferramenta só e acha a causa das negações
- Então o `## Estudo` traz, para as transcrições de etapa da f8f6f29c, as respostas com ferramenta, as de uma só, e destas quantas são dependentes e quantas independentes, com o comando que contou e a saída dele
- E traz uma linha para cada negação do ambiente da sessão (o N que o `ERROS` do medidor dá), com o agente, o comando, a trava que negou e a instrução que levou a ele
- E a conta fecha: dependentes mais independentes dão as respostas de uma ferramenta só, e cada transcrição tem a sua linha de amostra de min(20, todas) com `acertos n/m`
- E o estudo escreve a causa do lote pela regra da D2 e os pares trava e instrução que se repetem

Verificação (o item 5 confere a causa pela regra da D2 sobre as linhas, não a escrita; o 6 confere o N com o que o medidor dá hoje, rodado na raiz do worktree da frente B):
1. `python3 -c 'import re,sys;t=open("docs/plans/051226-5-o-custo-da-etapa.md").read();r=re.findall(r"^Respostas \(estudo\): (\S+) \| com ferramenta ([0-9]+) \| de uma só ([0-9]+) \| dependentes ([0-9]+) \| independentes ([0-9]+) \| comando: .+$",t,re.M);sys.exit(0 if r and all(x[0].startswith("f8f6f29c") for x in r) else 1)'`
2. `python3 -c 'import re,sys;t=open("docs/plans/051226-5-o-custo-da-etapa.md").read();e=re.search(r"^Erros \(estudo\): da sessão f8f6f29c \| erros ([0-9]+) \| negações do ambiente ([0-9]+) \| comando: .+$",t,re.M);n=len(re.findall(r"^Negação \(estudo\): [0-9]+/[0-9]+ \| agente: .+ \| comando: .+ \| trava: .+ \| instrução: .+$",t,re.M));sys.exit(0 if e and n==int(e.group(2)) and n>0 else 1)'`
3. `python3 -c 'import re,sys;t=open("docs/plans/051226-5-o-custo-da-etapa.md").read();r=re.findall(r"^Respostas \(estudo\): (\S+) \| com ferramenta [0-9]+ \| de uma só ([0-9]+) \| dependentes ([0-9]+) \| independentes ([0-9]+)",t,re.M);a=dict((i,(int(x),int(y))) for i,x,y in re.findall(r"^Amostra \(estudo\): (\S+) \| acertos ([0-9]+)/([0-9]+) ",t,re.M));ok=r and all(int(u)==int(d)+int(i) and k in a and a[k][1]==min(20,int(u)) for k,u,d,i in r);sys.exit(0 if ok else 1)'`
4. `grep -qE '^Causa \(estudo\): (dependentes|independentes|mistas)$' docs/plans/051226-5-o-custo-da-etapa.md && grep -q '^Pares repetidos (estudo): ' docs/plans/051226-5-o-custo-da-etapa.md`
5. `python3 -c 'import re,sys;t=open("docs/plans/051226-5-o-custo-da-etapa.md").read();r=re.findall(r"^Respostas \(estudo\): \S+ \| com ferramenta [0-9]+ \| de uma só ([0-9]+) \| dependentes [0-9]+ \| independentes ([0-9]+)",t,re.M);a=[int(x)/int(y) for x,y in re.findall(r"^Amostra \(estudo\): \S+ \| acertos ([0-9]+)/([0-9]+) ",t,re.M)];c=re.search(r"^Causa \(estudo\): (\w+)$",t,re.M);u=sum(int(x) for x,_ in r);i=sum(int(y) for _,y in r);d="mistas" if a and min(a)<0.8 else ("independentes" if u and i/u>=0.3 else "dependentes");sys.exit(0 if r and a and c and u>0 and c.group(1)==d else 1)'`
6. `r=$(git worktree list --porcelain | awk '/^worktree /{print $2}' | grep -F componentes | head -1); n=$(cd "$r" && python3 "$OLDPWD/pecas/claude/medir-consumo.py" --sessao f8f6f29c | sed -n 's/^ERROS .*negacao do ambiente \([0-9]*\) .*/\1/p'); test -n "$n" && grep -qE "^Erros \(estudo\): da sessão f8f6f29c \| erros [0-9]+ \| negações do ambiente $n \|" docs/plans/051226-5-o-custo-da-etapa.md`

#### AC-1201 — O medidor separa o retrabalho pelas tarefas da sessão medida
- Dado `--sessao <id>` de uma sessão cujos commits citam tarefas `T-NNN`, num repositório git de teste
- Então o medidor imprime o retrabalho só dos commits dessas tarefas, e o fix de outra tarefa do mesmo git log não entra na conta
- E `--sessao` imprime uma linha `RETRABALHO` que conta só as tarefas da sessão
- E sem `--sessao`, a saída e o código de saída são os de hoje
- E o teste falha se o medidor voltar a contar o git log inteiro
- E o runner do teste, com `-v`, imprime `ok     <nome>` ou `falhou <nome>` por caso; sem `-v` imprime só a linha-resumo de hoje

Verificação:
1. `python3 pecas/claude/medir-consumo.test.py -v | grep -q '^ok     retrabalho da sessão: só as tarefas dela'`
2. `python3 pecas/claude/medir-consumo.test.py -v | grep -q '^ok     --sessao imprime a linha RETRABALHO só das tarefas da sessão'`
3. `python3 pecas/claude/medir-consumo.test.py -v | grep -q '^ok     retrabalho: o fix sobre arquivo de feat ou refactor recente conta, o resto não' && python3 pecas/claude/medir-consumo.test.py -v | grep -q '^ok     bloco QUALIDADE depois dos runtimes, com o retrabalho'`
4. `python3 pecas/claude/medir-consumo.test.py -v | grep -q '^ok     mutação: o retrabalho da sessão conta o git log inteiro'`
5. `test "$(python3 pecas/claude/medir-consumo.test.py | wc -l)" -eq 1`

## Estudo

A T-1200 preenche esta seção: o comando e a saída de cada contagem, o script (`python3 -I`, só leitura dos
`.jsonl`, no próprio plano e fora da árvore), a tabela das negações e as linhas no formato do AC-1200:

`Respostas (estudo): <transcrição> | com ferramenta <n> | de uma só <n> | dependentes <n> | independentes <n> | comando: <o comando>`
`Amostra (estudo): <transcrição> | acertos <n>/<m> | divergências: <onde a regra errou>`
`Erros (estudo): da sessão f8f6f29c | erros <n> | negações do ambiente <N> | comando: <o ERROS do medidor>`
`Negação (estudo): <k>/<N> | agente: <principal|etapa|pleno|mecanico> | comando: <o comando> | trava: <hook, mensagem, arquivo:linha> | instrução: <arquivo:linha>`
`Pares repetidos (estudo): <trava e instrução, quantas vezes>, ou nenhum`
`Causa (estudo): dependentes | independentes | mistas`

## Se a causa se prova: o que a correção precisa

Vale só depois da T-1200 e do ok do dono; cada ramo vira tarefa própria, com `escreve` e prova, e nada disto
entra na árvore deste plano.

1. **Causa `dependentes`: o aviso de lote para de contar na etapa e no condutor.** O `aviso-lote.py` passa a ler
   `agent_type` do evento (como `trava-escrita.py:150`) e a calar para `etapa` e `condutor`; o medidor deixa a
   `etapa` e o `condutor` fora do LOTE que viola a meta (`medir-consumo.py:891` e `:987-990`, com
   `META_LOTE` em `:133`), e diz isso na linha. Prova: `pecas/claude/hooks/aviso-lote.test.py` ganha o caso do
   agente `etapa` calado e o do `pleno` ainda avisado; o teste do medidor ganha o caso do LOTE sem a etapa.
2. **Causa `independentes`: a regra da etapa fica mais forte.** O item 4 de `manutencao/agentes/etapa.md`
   ("Delegar a etapa inteira no mesmo turno") ganha o que o estudo mostrar que a etapa serializou (as leituras
   de abertura, o `git status` e o validador, os `Read` de contexto de cada worker). As peças saem de
   `python3 manutencao/gerar-agentes.py`, e `tests/etapa.test.py` congela a frase. Prova: o estudo repetido
   numa etapa nova mostra a fração de independentes abaixo de 30%.
3. **As negações: a instrução ou a mensagem da trava muda.** Para cada par trava e instrução repetido (D3),
   ou a peça que mandou o comando deixa de mandar, ou a mensagem da trava passa a dizer o comando certo.
   Prova: o teste da trava ganha o caso do comando que a etapa mandava, e a medida seguinte mostra as negações
   do ambiente da sessão abaixo do N do estudo.

## Grafo de execução

```plano
limite: 2
devs: 1
justificativa: 2 tarefas em arquivos disjuntos (o estudo escreve só este plano, o medidor escreve só o medidor e o teste dele), as duas de decisão que o plano não fixou; a ordem entre elas não importa
motivo_serial: -

### T-1200 — O estudo: as respostas de uma ferramenta só e as negações da sessão [pendente]
- refs: AC-1200
- depende: -
- escreve: docs/plans/051226-5-o-custo-da-etapa.md
- possui: causa-do-lote
- le: -
- contexto: D2 e D3 e o formato da seção `## Estudo`; as transcrições são os `.jsonl` do Claude Code da sessão f8f6f29c (a conversa e a pasta `subagents/` dela, onde estão as etapas), só na máquina da frente B; o medidor lê as mesmas linhas: a classe da negação sai de `classe_erro` (pecas/claude/medir-consumo.py:473-480, com `toolDenialKind`, `CLASSES_ERRO` em `:170`), o agrupamento por `message.id` está em `:622` e `:667`, a linha ERROS em `:1049` (não separa por agente) e o LOTE por agente em `:891` e `:987-990`; o aviso de lote é pecas/claude/hooks/aviso-lote.py:25-47 (`agent_id` em `:34`); a trava que negou sai do texto do `tool_result` de cada negação (a mensagem do hook) e se acha com `grep -n` na peça `pecas/claude/hooks/`; a instrução que levou ao comando se acha com `grep -n` no comando em `manutencao/agentes/etapa.md`, `pecas/spec/SKILL.md`, `CLAUDE.md` e no prompt da etapa (o primeiro turno da transcrição); a medida local da etapa da T-803 está fixada no Contexto e serve de comparação, não de amostra. Exemplo de negação de 05/12/2026: `grep -rn` com várias pastas e sem `--include` foi negado pelo `safety-net` com a mensagem "arquivo intocavel - busca recursiva em . le claude/hooks/safety-net.log"; confirmar se a f8f6f29c tem negação do mesmo tipo O medidor lê as transcrições pelo diretório atual: o `--sessao f8f6f29c` só acha a sessão com o diretório atual na raiz do worktree da frente B (onde ela foi aberta), chamando o script do kit por caminho; o plano e o commit são deste checkout, da `desenv`, que traz o 051226-5 (o worktree da frente B não o tem). A amostra de cada transcrição é de min(20, as respostas de uma ferramenta só dela): o `m` do `acertos n/m` é esse número, como o item 3 do AC-1200 confere. O rótulo de cada transcrição na `Respostas (estudo):` é `f8f6f29c` para a conversa e `f8f6f29c/agent-<id>` para cada etapa de `subagents/`.
- prova: o `## Estudo` traz a `Respostas (estudo):` e a `Amostra (estudo):` de cada transcrição, a `Erros (estudo):`, uma `Negação (estudo):` para cada negação do ambiente, a `Pares repetidos (estudo):` e a `Causa (estudo):`, cada contagem com o comando e a saída; os seis itens do AC-1200 saem 0; o commit da tarefa tem só este arquivo
- verifica: for a in AC-1200; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/051226-5-o-custo-da-etapa.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/051226-5-o-custo-da-etapa.md
- executor: pleno
- decidir: depuração: de onde vêm as respostas de uma ferramenta só e as negações do ambiente da sessão, que o aviso de lote não mudou; a causa se acha lendo as transcrições, não se supõe

### T-1201 — O medidor separa o retrabalho pelas tarefas da sessão medida [pendente]
- refs: AC-1201
- depende: -
- escreve: pecas/claude/medir-consumo.py, pecas/claude/medir-consumo.test.py
- possui: -
- le: -
- contexto: D4; pecas/claude/medir-consumo.py:716-743 (`historico()`, que já guarda em cada commit o conjunto de `T-NNN` do assunto e do corpo, pelo `TAREFA` de `:143`), :746-757 (`entregas()` e `retrabalho()`), :760-780 (`voltas()`), :785 (`executores()`, o `T-NNN` por tarefa do grafo das features), :1208-1209 (`commits = None if sessao else historico(desde)` e `qualidade = None if sessao else retrabalho(desde, commits)`: a tarefa muda estas duas linhas, porque com `--sessao` o bloco QUALIDADE não sai hoje) e :211-222 (`sessao_pedida`); o teste: pecas/claude/medir-consumo.test.py:174 (`sessao_em`, que grava a transcrição de uma sessão num repositório de teste), :415-447 (`git`, `commitar`, `repo_git` e `retrabalho_em`, que montam um repositório com commits datados), :455-465 (`executar` e `rodar`), :735-747 (os casos do retrabalho de hoje, que seguem verdes) e :753-771 (o bloco QUALIDADE); os casos novos se chamam `retrabalho da sessão: só as tarefas dela`, `--sessao imprime a linha RETRABALHO só das tarefas da sessão` (roda o medidor com `--sessao` num repositório git de teste, com `sessao_em`, e exige uma linha `^RETRABALHO` que conta só as tarefas da sessão) e `mutação: o retrabalho da sessão conta o git log inteiro`; o repositório do caso tem um `fix` de outra tarefa sobre arquivo de um `feat` da sessão, que a conta da sessão não pode contar O runner do teste (o fim do arquivo, `falhas = [...]` e a linha-resumo) ganha a opção `-v`, que imprime `ok     <nome>` ou `falhou <nome>` por caso, antes da linha-resumo, sem mudar a linha-resumo nem a saída sem `-v`: os greps do AC-1201 leem essa saída. Os `:746-757` e `:760-780` acima são aproximados: `entregas()` está em :746, `retrabalho()` em :751 e `voltas()` em :767; ler pelo nome.
- prova: `python3 pecas/claude/medir-consumo.test.py` sai 0, com os três casos novos; os casos de hoje do retrabalho e do bloco QUALIDADE seguem verdes sem mudança; sem `--sessao`, a saída é a de antes; os cinco itens do AC-1201 saem 0
- verifica: python3 pecas/claude/medir-consumo.test.py
- executor: pleno
- decidir: pergunta: o conjunto de tarefas da sessão vem do `T-NNN` dos commits que a sessão fez | do plano e frente do registro do 051226-2
```

## Comunicados

## Conferência

Aprovado pelo dono em 06/12/2026, sem juiz de direção, porque não esperou na fila (051226-7, D5).

Painel de rodar: 1 juiz de `coerência e execução` sobre o plano, antes da primeira etapa, no Sonnet (o autor é Opus),
porque a T-1200 e a T-1201 têm `decidir:`; nenhum caminho de trava. A T-1200 precisa da transcrição f8f6f29c, que só
existe na máquina da frente B: sem ela, o plano não roda, e o ponto vai ao dono.

Painel: 1 juiz de `coerência e execução` sobre o plano, antes da primeira etapa, no Sonnet (06/12/2026).
- coerência e execução · sonnet · 1 BLOQUEIA, 2 CORRIGE, 3 NOTA · não fecha
Aceitos: (1) BLOQUEIA, provado: `python3 pecas/claude/medir-consumo.test.py | grep -c '^ok'` dá 0, o runner imprime só a linha-resumo, e os 4 itens do AC-1201 não podiam sair 0; a T-1201 passa a dar ao runner a opção `-v` (`ok     <nome>` por caso, sem mudar a linha-resumo), os greps do AC-1201 usam `-v` e o item 5 prova que sem `-v` a saída é a de hoje; (2) CORRIGE: o contexto da T-1200 diz de que diretório roda o medidor (raiz do worktree da frente B) e que o plano e o commit são da `desenv`, e fixa o rótulo `f8f6f29c` e `f8f6f29c/agent-<id>`; (3) CORRIGE: o AC-1200 ganhou o item 5 (a causa pela regra da D2 sobre as linhas `Respostas` e `Amostra`) e o 6 (o N igual ao `ERROS` do medidor); (4) NOTA: as linhas do contexto da T-1201 ficaram aproximadas, com o nome ao lado.
Rebatidos: -
Ao dono: -
Notas: a D2 não diz de quais respostas vem a amostra (as de uma só, pelo AC) e a ordem dos casos 1 a 3 deixa `mistas` com precedência, que é como o item 5 do AC-1200 a aplica.
Painel de fechamento: 1 juiz sobre a correção (diff), no Sonnet, orçamento de 6.
- fechamento · sonnet · 0 BLOQUEIA, 1 CORRIGE, 1 NOTA · fecha. Provou com um estudo sintético que os 6 itens do AC-1200 saem 0 e que a causa e o N errados saem 1, e que o `-v` dá `ok     <nome>` por caso sem mudar a linha-resumo.
Aceitos (fechamento): o `m` da amostra é min(20, de uma só), fixado no contexto da T-1200. Nota: o item 6 do AC-1200 acha o worktree da frente B por `grep -F componentes`: com o worktree renomeado, ou um segundo com esse nome, ele erra; vale enquanto o worktree for o de hoje.

## Execução
