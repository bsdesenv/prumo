# O custo da etapa: medir a causa das respostas de uma ferramenta só e das negações, e só depois corrigir

> **Conferência adiada para a vez deste plano: contraditório proporcional ao risco e perto da execução, por decisão do dono em 06/12/2026.**
>
> 05/12/2026 · kit `prumo` · arquivo vivo · status: concluído em 06/12/2026; os pontos (a) a (f) ao dono seguem no 071226-2-o-atrito-da-execucao · devs: 1 ·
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

Medido em 06/12/2026 sobre as transcrições da sessão f8f6f29c, na máquina da frente B: a conversa e as 11 etapas
(`agentType` `etapa` no `.meta.json` de `subagents/`). Os 2 scripts abaixo só leem os `.jsonl` (`python3 -I`); para
rodar, salvar cada um fora da árvore e chamar com `<pasta de projeto da frente B>/<sessão f8f6f29c>` (a pasta da
sessão, com o `.jsonl` dela ao lado). Rótulos: `f8f6f29c` é a conversa, `f8f6f29c/agent-<id>` cada etapa.

### As respostas de uma ferramenta só

Uma resposta é um `message.id` com ao menos um `tool_use`; "de uma só" é a que tem exatamente um. O script aplica a
regra da D2 ao pé da letra: a resposta é dependente se o `input` das chamadas da resposta seguinte tem um trecho de 8
ou mais caracteres (com 6 alfanuméricos) que está no resultado e não estava em nada da conversa antes dele
(mensagens, anexos, inputs e resultados anteriores); sem resposta seguinte com chamada, é independente. O medidor
confere a contagem: `LOTE` dá a `etapa` com n=217 e 92.2% de respostas de uma só (200 de 217) e a `principal` com
n=81 e 63.0% (51 de 81), e o script dá os mesmos números abaixo.

Comando e saída (`--amostra` imprime a amostra de cada transcrição, com o veredito da regra):

```
python3 -I estudo.py <pasta de projeto da frente B>/<sessão f8f6f29c>
f8f6f29c | com ferramenta 81 | de uma so 51 | dependentes 12 | independentes 39 | sem chamada seguinte 11
f8f6f29c/agent-a0dfd789befbb9b3b | com ferramenta 12 | de uma so 10 | dependentes 1 | independentes 9 | sem chamada seguinte 2
f8f6f29c/agent-a158a5e53c44f91a3 | com ferramenta 16 | de uma so 15 | dependentes 2 | independentes 13 | sem chamada seguinte 2
f8f6f29c/agent-a2be6e9db47935a6f | com ferramenta 44 | de uma so 39 | dependentes 2 | independentes 37 | sem chamada seguinte 6
f8f6f29c/agent-a30686af90774d950 | com ferramenta 14 | de uma so 14 | dependentes 3 | independentes 11 | sem chamada seguinte 2
f8f6f29c/agent-a36be91042f03992b | com ferramenta 18 | de uma so 17 | dependentes 2 | independentes 15 | sem chamada seguinte 1
f8f6f29c/agent-a5b4dadff88d299dd | com ferramenta 14 | de uma so 13 | dependentes 2 | independentes 11 | sem chamada seguinte 1
f8f6f29c/agent-a73366dd3f162b16e | com ferramenta 15 | de uma so 13 | dependentes 2 | independentes 11 | sem chamada seguinte 1
f8f6f29c/agent-a7f4c549d99c64f30 | com ferramenta 17 | de uma so 16 | dependentes 4 | independentes 12 | sem chamada seguinte 2
f8f6f29c/agent-a8ec71f59689fc160 | com ferramenta 15 | de uma so 13 | dependentes 0 | independentes 13 | sem chamada seguinte 2
f8f6f29c/agent-aae71092c5b8d075e | com ferramenta 13 | de uma so 13 | dependentes 1 | independentes 12 | sem chamada seguinte 1
f8f6f29c/agent-aba33a9c080a556b2 | com ferramenta 39 | de uma so 37 | dependentes 11 | independentes 26 | sem chamada seguinte 4
etapas (soma) | com ferramenta 217 | de uma so 200 | dependentes 30 | independentes 170 | sem chamada seguinte 24
```

Respostas (estudo): f8f6f29c | com ferramenta 81 | de uma só 51 | dependentes 12 | independentes 39 | comando: python3 -I estudo.py <pasta de projeto da frente B>/<sessão f8f6f29c>
Respostas (estudo): f8f6f29c/agent-a0dfd789befbb9b3b | com ferramenta 12 | de uma só 10 | dependentes 1 | independentes 9 | comando: python3 -I estudo.py <pasta de projeto da frente B>/<sessão f8f6f29c>
Respostas (estudo): f8f6f29c/agent-a158a5e53c44f91a3 | com ferramenta 16 | de uma só 15 | dependentes 2 | independentes 13 | comando: python3 -I estudo.py <pasta de projeto da frente B>/<sessão f8f6f29c>
Respostas (estudo): f8f6f29c/agent-a2be6e9db47935a6f | com ferramenta 44 | de uma só 39 | dependentes 2 | independentes 37 | comando: python3 -I estudo.py <pasta de projeto da frente B>/<sessão f8f6f29c>
Respostas (estudo): f8f6f29c/agent-a30686af90774d950 | com ferramenta 14 | de uma só 14 | dependentes 3 | independentes 11 | comando: python3 -I estudo.py <pasta de projeto da frente B>/<sessão f8f6f29c>
Respostas (estudo): f8f6f29c/agent-a36be91042f03992b | com ferramenta 18 | de uma só 17 | dependentes 2 | independentes 15 | comando: python3 -I estudo.py <pasta de projeto da frente B>/<sessão f8f6f29c>
Respostas (estudo): f8f6f29c/agent-a5b4dadff88d299dd | com ferramenta 14 | de uma só 13 | dependentes 2 | independentes 11 | comando: python3 -I estudo.py <pasta de projeto da frente B>/<sessão f8f6f29c>
Respostas (estudo): f8f6f29c/agent-a73366dd3f162b16e | com ferramenta 15 | de uma só 13 | dependentes 2 | independentes 11 | comando: python3 -I estudo.py <pasta de projeto da frente B>/<sessão f8f6f29c>
Respostas (estudo): f8f6f29c/agent-a7f4c549d99c64f30 | com ferramenta 17 | de uma só 16 | dependentes 4 | independentes 12 | comando: python3 -I estudo.py <pasta de projeto da frente B>/<sessão f8f6f29c>
Respostas (estudo): f8f6f29c/agent-a8ec71f59689fc160 | com ferramenta 15 | de uma só 13 | dependentes 0 | independentes 13 | comando: python3 -I estudo.py <pasta de projeto da frente B>/<sessão f8f6f29c>
Respostas (estudo): f8f6f29c/agent-aae71092c5b8d075e | com ferramenta 13 | de uma só 13 | dependentes 1 | independentes 12 | comando: python3 -I estudo.py <pasta de projeto da frente B>/<sessão f8f6f29c>
Respostas (estudo): f8f6f29c/agent-aba33a9c080a556b2 | com ferramenta 39 | de uma só 37 | dependentes 11 | independentes 26 | comando: python3 -I estudo.py <pasta de projeto da frente B>/<sessão f8f6f29c>

Soma das etapas: com ferramenta 217, de uma só 200, dependentes 30, independentes 170 (85%). Das 170, 24 são a última
resposta com ferramenta, sem chamada seguinte; sem elas são 146 de 176 (83%), e a causa pela regra não muda. Somando a
conversa (que a `Respostas` também traz), são 251 de uma só, 42 dependentes e 209 independentes (83%).

### A amostra, conferida à mão

A amostra de cada transcrição é de m = min(20, as de uma só dela), espaçada igual na ordem da transcrição (a posição
`#q` é a do `[q/m]` da saída de `--amostra`). **Acerto** é o veredito da regra coincidir com a leitura à mão: a chamada
seguinte podia ter saído na mesma resposta que esta, sem ver o resultado? Na leitura à mão, a chamada seguinte é
dependente quando: **N** usa um número de linha lido do resultado (o `grep -n '^#'` e depois o `sed -n a,bp`); **E**
age sobre um estado que a anterior deixou (o agente em primeiro plano que terminou, o arquivo escrito, o Read antes do
Edit, a ferramenta que o ToolSearch carregou); **P** executa o que o resultado manda, só vem se ele deu verde, ou leva
o hash de 7 caracteres que ele deu (o commit depois do portão, o relatório do commit); **R** repete por causa do
resultado (nova tentativa depois da negação ou do erro, nova espera porque a anterior não terminou). A regra, que só vê
trecho copiado de 8 ou mais caracteres, não enxerga N, E, P nem R. **F** é o contrário: o trecho copiado é
coincidência (formatação, nome que a conversa já sabia) e a regra disse dependente sem ser. As divergências abaixo são
as posições onde a regra errou, com a letra do que a leitura à mão viu; a regra disse independente em todas, menos nas
marcadas F.

Amostra (estudo): f8f6f29c | acertos 17/20 | divergências: #6 P, #8 E, #9 F
Amostra (estudo): f8f6f29c/agent-a0dfd789befbb9b3b | acertos 5/10 | divergências: #2 N, #4 E, #6 R, #8 P, #9 P
Amostra (estudo): f8f6f29c/agent-a158a5e53c44f91a3 | acertos 9/15 | divergências: #2 N, #3 F, #5 E, #12 P, #13 R, #14 E
Amostra (estudo): f8f6f29c/agent-a2be6e9db47935a6f | acertos 16/20 | divergências: #2 N, #6 R, #7 R, #10 P
Amostra (estudo): f8f6f29c/agent-a30686af90774d950 | acertos 11/14 | divergências: #2 N, #5 E, #13 P
Amostra (estudo): f8f6f29c/agent-a36be91042f03992b | acertos 8/17 | divergências: #2 N, #5 E, #7 P, #9 R, #10 E, #12 R, #13 R, #14 R, #16 P
Amostra (estudo): f8f6f29c/agent-a5b4dadff88d299dd | acertos 6/13 | divergências: #2 N, #5 E, #8 R, #9 E, #10 R, #11 P, #12 P
Amostra (estudo): f8f6f29c/agent-a73366dd3f162b16e | acertos 6/13 | divergências: #2 N, #4 N, #8 P, #9 E, #10 P, #11 R, #12 P
Amostra (estudo): f8f6f29c/agent-a7f4c549d99c64f30 | acertos 10/16 | divergências: #2 N, #5 F, #9 R, #13 P, #14 P, #15 P
Amostra (estudo): f8f6f29c/agent-a8ec71f59689fc160 | acertos 7/13 | divergências: #3 P, #4 E, #7 R, #8 R, #11 P, #12 P
Amostra (estudo): f8f6f29c/agent-aae71092c5b8d075e | acertos 7/13 | divergências: #2 N, #4 E, #9 R, #10 R, #11 P, #12 P
Amostra (estudo): f8f6f29c/agent-aba33a9c080a556b2 | acertos 14/20 | divergências: #7 E, #10 N, #12 E, #14 R, #18 E, #19 E

Soma da amostra das etapas: 99 acertos em 164 (60%). A leitura à mão acha 85 dependentes e 79 independentes (48%) nas
164, contra os 24 dependentes que a regra viu nelas. As divergências das etapas são 65: P 20, R 17, E 15, N 11, F 2.
Seis das 11 etapas ficam abaixo de 60%, e 10 das 11 abaixo de 80%, o limite da D2; a conversa passa, com 85%, e o
condutor da etapa 11 (agent-a2be6e9db47935a6f) empata nos 80%, que não é menor que 80%.

### As negações do ambiente da sessão inteira

O N é o que o medidor dá hoje, na sessão toda (a conversa e as 34 transcrições de subagente: 11 etapa, 4 pleno e 19
mecanico): o `classe_erro` do medidor, copiado no `negacoes.py`, classifica cada `tool_result`, e a mesma contagem
sai do script (`classes: {'ambiente': 16, 'falha': 12}`).

```
cd <raiz do worktree da frente B> && python3 <raiz do kit>/pecas/claude/medir-consumo.py --sessao f8f6f29c | grep ^ERROS
ERROS 28, ~2M de contexto desperdicado | negacao do ambiente 16 | saida diferente de zero 12 | por ferramenta: Bash 25, Edit 2, Monitor 1 | Bash, negacao do ambiente: sed 6, grep 5, cat 2, echo 1, mkdir 1 | Bash, saida diferente de zero: sleep 2, mkdir 2, sed 2, for 1, pkill 1
```

Erros (estudo): da sessão f8f6f29c | erros 28 | negações do ambiente 16 | comando: cd <raiz do worktree da frente B> && python3 <raiz do kit>/pecas/claude/medir-consumo.py --sessao f8f6f29c | grep ^ERROS

Por agente: etapa 6, pleno 5, mecanico 4, principal 1. Por trava: trava-escrita 10, safety-net 5, modo automático 1. O
`grep -rn` com várias pastas e sem `--include` que o 051226-5 deu de exemplo está aqui: é o par C (4 de 16), e o
safety-net o negou com a mesma mensagem ("arquivo intocavel - busca recursiva em …"). A mesma negação voltou duas vezes,
hoje, nesta própria tarefa, num checkout da `desenv`, com `grep -r` sem `--include`.

Negação (estudo): 1/16 | agente: principal | comando: echo '- [Comunicado sem lembrete](comunicado-sem-lembrete.md) — …' >> <MEMORY.md da memória do projeto>; grep -nE 'T-…' pecas/claude/medir-consumo.py (com cut e head), numa resposta com 3 chamadas (Agent, Write, Bash) | trava: não é hook do kit: o classificador do modo automático do Claude Code (toolDenialKind automode-unavailable), "another call in this response was changed after auto mode reviewed it ... Issue the Bash call again in a response of its own" | instrução: CLAUDE.md:16 e pecas/spec/templates/operacao-barata.md:23 (lote: chamadas independentes na mesma resposta); f8f6f29c:1392-1394 são as 3 chamadas da resposta, e a negação pede reemitir a Bash sozinha
Negação (estudo): 2/16 | agente: etapa (etapa 5, T-706) | comando: grep -nw "KIT\|GIT\|__file__" instalador/borda/migracao.py; sed -i 's/^### T-706 \(.*\) \[pendente\]$/### T-706 \1 [concluida]/' docs/plans/041226-5-componentes-do-atualizar.md && grep -n …; sh testar.sh > <scratchpad>/gate.txt … | trava: hook 2 do PreToolUse:Bash (trava-escrita, pecas/claude/hooks/trava-escrita.py:30-32 a mensagem, :160-161 a saída 2, só com agent_type; ligada em pecas/claude/settings.json:165): "dentro de subagente, arquivo do projeto se escreve com Edit ou Write, não pelo Bash (sed -i em docs/plans/041226-5-componentes-do-atualizar.md)" | instrução: manutencao/agentes/etapa.md:34 e pecas/spec/SKILL.md:135 mandam marcar a tarefa [concluida] no bloco, sem dizer o meio; o prompt da etapa (f8f6f29c/agent-a0dfd789befbb9b3b:1) também não o diz, e nenhuma peça do kit que a etapa carrega cita a trava (grep de trava-escrita, "Edit ou Write" e "pelo Bash" em manutencao/agentes/*.md, pecas/spec/SKILL.md, CLAUDE.md e pecas/spec/templates/{operacao-barata,roteamento}.md: 0)
Negação (estudo): 3/16 | agente: pleno (T-702) | comando: mkdir -p instalador/nucleo instalador/borda instalador/tela; cat > instalador/nucleo/__init__.py <<'EOF' … (e os __init__.py da borda e da tela, em heredoc) | trava: hook 2 do PreToolUse:Bash (trava-escrita, pecas/claude/hooks/trava-escrita.py:30-32 a mensagem, :160-161 a saída 2, só com agent_type; ligada em pecas/claude/settings.json:165): "dentro de subagente, arquivo do projeto se escreve com Edit ou Write, não pelo Bash (redireção em instalador/nucleo/__init__.py)" | instrução: f8f6f29c/agent-a133967ca619e4583:1, o prompt da T-702 manda criar instalador/{nucleo,borda,tela}/__init__.py ("escreve (só estes, nada fora): …"), sem dizer o meio; manutencao/agentes/pleno.md não o diz, e operacao-barata.md:32-33 até aceita o heredoc ("ou pelo Write, ou pelo heredoc") e não estava no contexto do worker (0 ocorrências de heredoc antes da negação)
Negação (estudo): 4/16 | agente: etapa (etapa 8, T-709) | comando: sed -i 's/^### T-709 — … \[pendente\]$/### T-709 — … [concluida]/' docs/plans/041226-5-componentes-do-atualizar.md && git add … && git commit … | trava: hook 2 do PreToolUse:Bash (trava-escrita, pecas/claude/hooks/trava-escrita.py:30-32 a mensagem, :160-161 a saída 2, só com agent_type; ligada em pecas/claude/settings.json:165): "dentro de subagente, arquivo do projeto se escreve com Edit ou Write, não pelo Bash (sed -i em docs/plans/041226-5-componentes-do-atualizar.md)" | instrução: manutencao/agentes/etapa.md:34 e pecas/spec/SKILL.md:135 mandam marcar a tarefa [concluida] no bloco, sem dizer o meio; o prompt da etapa (f8f6f29c/agent-a158a5e53c44f91a3:1) também não o diz, e nenhuma peça do kit que a etapa carrega cita a trava (grep de trava-escrita, "Edit ou Write" e "pelo Bash" em manutencao/agentes/*.md, pecas/spec/SKILL.md, CLAUDE.md e pecas/spec/templates/{operacao-barata,roteamento}.md: 0)
Negação (estudo): 5/16 | agente: pleno (T-704) | comando: cat > instalador/nucleo/caminhos.py <<'EOF' … (o módulo novo, em heredoc) | trava: hook 2 do PreToolUse:Bash (trava-escrita, pecas/claude/hooks/trava-escrita.py:30-32 a mensagem, :160-161 a saída 2, só com agent_type; ligada em pecas/claude/settings.json:165): "dentro de subagente, arquivo do projeto se escreve com Edit ou Write, não pelo Bash (redireção em instalador/nucleo/caminhos.py)" | instrução: f8f6f29c/agent-a2a56e3953487259c:1, o prompt da T-704 manda criar os módulos novos de instalador/ ("T-704 — O kit e o git vão para a borda"), sem dizer o meio; manutencao/agentes/pleno.md não o diz, e operacao-barata.md:32-33 até aceita o heredoc ("ou pelo Write, ou pelo heredoc") e não estava no contexto do worker (0 ocorrências de heredoc antes da negação)
Negação (estudo): 6/16 | agente: pleno (T-704) | comando: grep -n "\bdt\b" atualizar.py; sed -i '/^import hashlib$/d;/^import stat$/d' atualizar.py && sed -n 68,92p atualizar.py && python3 tests/atualizar-caracterizacao.test.py | trava: hook 2 do PreToolUse:Bash (trava-escrita, pecas/claude/hooks/trava-escrita.py:30-32 a mensagem, :160-161 a saída 2, só com agent_type; ligada em pecas/claude/settings.json:165): "dentro de subagente, arquivo do projeto se escreve com Edit ou Write, não pelo Bash (sed -i em atualizar.py)" | instrução: f8f6f29c/agent-a2a56e3953487259c:1, o prompt da T-704 manda tirar de atualizar.py o que foi movido, sem dizer o meio; manutencao/agentes/pleno.md não o diz, e operacao-barata.md:32-33 até aceita o heredoc ("ou pelo Write, ou pelo heredoc") e não estava no contexto do worker (0 ocorrências de heredoc antes da negação)
Negação (estudo): 7/16 | agente: etapa (etapa 9, T-710) | comando: sed -i 's/^### T-710 — … \[pendente\]$/### T-710 — … [concluida]/' docs/plans/041226-5-componentes-do-atualizar.md && grep -n "^### T-710" docs/plans/041226-5-componentes-do-atualizar.md | trava: hook 2 do PreToolUse:Bash (trava-escrita, pecas/claude/hooks/trava-escrita.py:30-32 a mensagem, :160-161 a saída 2, só com agent_type; ligada em pecas/claude/settings.json:165): "dentro de subagente, arquivo do projeto se escreve com Edit ou Write, não pelo Bash (sed -i em docs/plans/041226-5-componentes-do-atualizar.md)" | instrução: manutencao/agentes/etapa.md:34 e pecas/spec/SKILL.md:135 mandam marcar a tarefa [concluida] no bloco, sem dizer o meio; o prompt da etapa (f8f6f29c/agent-a36be91042f03992b:1) também não o diz, e nenhuma peça do kit que a etapa carrega cita a trava (grep de trava-escrita, "Edit ou Write" e "pelo Bash" em manutencao/agentes/*.md, pecas/spec/SKILL.md, CLAUDE.md e pecas/spec/templates/{operacao-barata,roteamento}.md: 0)
Negação (estudo): 8/16 | agente: mecanico (tarefa avulsa da sessão, três comunicados e o plano) | comando: grep -n "^CONFERE\|…" tests/atualizar.test.py; …; grep -rln "41,7\|41\.7%" --exclude-dir=.git . 2>/dev/null; … | trava: hook 1 do PreToolUse:Bash (safety-net, pecas/claude/hooks/safety-net.sh:663-665 a mensagem; ligado em pecas/claude/settings.json:160): "arquivo intocavel - busca recursiva em <pasta> le <o log da própria trava, claude/hooks/safety-net.log>, da lista do .claude/settings.json. Estreite o diretorio, use --include, ou exclua: --exclude=safety-net.log" | instrução: f8f6f29c/agent-a457d6861d89e1136:1, o prompt da tarefa manda corrigir o plano e conferir o texto ("Os 41,7% são do histórico inteiro, não da frente B"), sem dizer o meio; nenhuma instrução carregada manda ou proíbe grep -r (grep em manutencao/agentes, pecas/spec e CLAUDE.md: 0), e a mensagem da trava só chega depois da negação
Negação (estudo): 9/16 | agente: pleno (T-701) | comando: cat >> tests/atualizar-caracterizacao.test.py <<'E' … (o corpo traz código de teste com shutil.rmtree( dentro do heredoc) | trava: hook 1 do PreToolUse:Bash (safety-net, pecas/claude/hooks/safety-net.sh:893 a regra de payload de interpretador; ligado em pecas/claude/settings.json:160): "shutil.rmtree() em payload de interpretador - apaga arvore de diretorio" | instrução: f8f6f29c/agent-a48378598b19c724c:1, o prompt da T-701 manda escrever o teste de caracterização com mutantes, sem dizer o meio; nenhuma peça cita a regra do safety-net sobre payload de interpretador, e o corpo do heredoc é um arquivo de teste, não um payload a executar
Negação (estudo): 10/16 | agente: pleno (T-701) | comando: python3 tests/atualizar-caracterizacao.test.py; git show 9c3af29:atualizar.py e cmp; …; grep -rln "atualizar-ajustes" --include=* . 2>/dev/null; … | trava: hook 1 do PreToolUse:Bash (safety-net, pecas/claude/hooks/safety-net.sh:663-665 a mensagem; ligado em pecas/claude/settings.json:160): "arquivo intocavel - busca recursiva em <pasta> le <o log da própria trava, claude/hooks/safety-net.log>, da lista do .claude/settings.json. Estreite o diretorio, use --include, ou exclua: --exclude=safety-net.log" | instrução: f8f6f29c/agent-a48378598b19c724c:1, o prompt da T-701 manda o teste de caracterização, sem citar busca em árvore; o --include=* não estreita nada, sem dizer o meio; nenhuma instrução carregada manda ou proíbe grep -r (grep em manutencao/agentes, pecas/spec e CLAUDE.md: 0), e a mensagem da trava só chega depois da negação
Negação (estudo): 11/16 | agente: etapa (etapa 6, T-707) | comando: sed -i 's/^### T-707 — … \[pendente\]$/### T-707 — … [concluida]/' docs/plans/041226-5-componentes-do-atualizar.md && grep -n '^### T-707' … && (sh testar.sh > <scratchpad>/testar.log …) | trava: hook 2 do PreToolUse:Bash (trava-escrita, pecas/claude/hooks/trava-escrita.py:30-32 a mensagem, :160-161 a saída 2, só com agent_type; ligada em pecas/claude/settings.json:165): "dentro de subagente, arquivo do projeto se escreve com Edit ou Write, não pelo Bash (sed -i em docs/plans/041226-5-componentes-do-atualizar.md)" | instrução: manutencao/agentes/etapa.md:34 e pecas/spec/SKILL.md:135 mandam marcar a tarefa [concluida] no bloco, sem dizer o meio; o prompt da etapa (f8f6f29c/agent-a5b4dadff88d299dd:1) também não o diz, e nenhuma peça do kit que a etapa carrega cita a trava (grep de trava-escrita, "Edit ou Write" e "pelo Bash" em manutencao/agentes/*.md, pecas/spec/SKILL.md, CLAUDE.md e pecas/spec/templates/{operacao-barata,roteamento}.md: 0)
Negação (estudo): 12/16 | agente: mecanico (T-710) | comando: sed -i '/^import subprocess$/d' tests/settings.test.py && git ls-files -s … && chmod --reference=tests/escolhas.test.py tests/settings.test.py; python3 tests/atualizar-caracterizacao.test.py … | trava: hook 2 do PreToolUse:Bash (trava-escrita, pecas/claude/hooks/trava-escrita.py:30-32 a mensagem, :160-161 a saída 2, só com agent_type; ligada em pecas/claude/settings.json:165): "dentro de subagente, arquivo do projeto se escreve com Edit ou Write, não pelo Bash (sed -i em tests/settings.test.py)" | instrução: f8f6f29c/agent-a5f09479fce07e0b0:1, o prompt da T-710 manda criar tests/settings.test.py no molde de tests/fonte.test.py, sem dizer o meio; manutencao/agentes/mecanico.md não o diz, e operacao-barata.md:32-33 até aceita o heredoc ("ou pelo Write, ou pelo heredoc") e não estava no contexto do worker (0 ocorrências de heredoc antes da negação)
Negação (estudo): 13/16 | agente: etapa (etapa 7, T-708) | comando: sed -i '426s/\[pendente\]/[concluida]/' docs/plans/041226-5-componentes-do-atualizar.md && git add … && git commit -q -m "refactor(atualizar): T-708 …" && … | trava: hook 2 do PreToolUse:Bash (trava-escrita, pecas/claude/hooks/trava-escrita.py:30-32 a mensagem, :160-161 a saída 2, só com agent_type; ligada em pecas/claude/settings.json:165): "dentro de subagente, arquivo do projeto se escreve com Edit ou Write, não pelo Bash (sed -i em docs/plans/041226-5-componentes-do-atualizar.md)" | instrução: manutencao/agentes/etapa.md:34 e pecas/spec/SKILL.md:135 mandam marcar a tarefa [concluida] no bloco, sem dizer o meio; o prompt da etapa (f8f6f29c/agent-a73366dd3f162b16e:1) também não o diz, e nenhuma peça do kit que a etapa carrega cita a trava (grep de trava-escrita, "Edit ou Write" e "pelo Bash" em manutencao/agentes/*.md, pecas/spec/SKILL.md, CLAUDE.md e pecas/spec/templates/{operacao-barata,roteamento}.md: 0)
Negação (estudo): 14/16 | agente: mecanico (T-707) | comando: grep -n "desligada\|shutil\|…" atualizar.py; grep -rn "atualizar\.\(desligada\|…\)" tests/ manutencao/ pecas/ instalador/ 2>/dev/null; … | trava: hook 1 do PreToolUse:Bash (safety-net, pecas/claude/hooks/safety-net.sh:663-665 a mensagem; ligado em pecas/claude/settings.json:160): "arquivo intocavel - busca recursiva em <pasta> le <o log da própria trava, claude/hooks/safety-net.log>, da lista do .claude/settings.json. Estreite o diretorio, use --include, ou exclua: --exclude=safety-net.log" | instrução: f8f6f29c/agent-a8cba0900ce824a84:1, o prompt da T-707 manda mover as funções do diagnóstico e conferir os usos ("os usos internos (atualizar.py:175, 577, …) seguem funcionando"); o pecas/ da busca passa pelo log da trava, sem dizer o meio; nenhuma instrução carregada manda ou proíbe grep -r (grep em manutencao/agentes, pecas/spec e CLAUDE.md: 0), e a mensagem da trava só chega depois da negação
Negação (estudo): 15/16 | agente: etapa (etapa 4, T-705) | comando: sed -i 's/^### T-705 — … \[pendente\]$/### T-705 — … [concluida]/' docs/plans/041226-5-componentes-do-atualizar.md && grep -n "^### T-705" … && git log -3 --format='%s%n%b' | trava: hook 2 do PreToolUse:Bash (trava-escrita, pecas/claude/hooks/trava-escrita.py:30-32 a mensagem, :160-161 a saída 2, só com agent_type; ligada em pecas/claude/settings.json:165): "dentro de subagente, arquivo do projeto se escreve com Edit ou Write, não pelo Bash (sed -i em docs/plans/041226-5-componentes-do-atualizar.md)" | instrução: manutencao/agentes/etapa.md:34 e pecas/spec/SKILL.md:135 mandam marcar a tarefa [concluida] no bloco, sem dizer o meio; o prompt da etapa (f8f6f29c/agent-a8ec71f59689fc160:1) também não o diz, e nenhuma peça do kit que a etapa carrega cita a trava (grep de trava-escrita, "Edit ou Write" e "pelo Bash" em manutencao/agentes/*.md, pecas/spec/SKILL.md, CLAUDE.md e pecas/spec/templates/{operacao-barata,roteamento}.md: 0)
Negação (estudo): 16/16 | agente: mecanico (T-711) | comando: grep -rn "_mod\.\(entradas\|ganchos\|…\)" --include=*.py . ; grep -rln "entradas(\|ganchos(\|…" . --include=* 2>/dev/null; … | trava: hook 1 do PreToolUse:Bash (safety-net, pecas/claude/hooks/safety-net.sh:663-665 a mensagem; ligado em pecas/claude/settings.json:160): "arquivo intocavel - busca recursiva em <pasta> le <o log da própria trava, claude/hooks/safety-net.log>, da lista do .claude/settings.json. Estreite o diretorio, use --include, ou exclua: --exclude=safety-net.log" | instrução: f8f6f29c/agent-aabd86df8eb602ccd:1, o prompt da T-711 manda mover entradas, ganchos e confere para instalador/nucleo/hooks.py ("repita o mesmo padrão"), e o próprio prompt diz "editar só pelo Edit ou Write", sem dizer o meio; nenhuma instrução carregada manda ou proíbe grep -r (grep em manutencao/agentes, pecas/spec e CLAUDE.md: 0), e a mensagem da trava só chega depois da negação

Pares repetidos (estudo): (A) trava-escrita × a etapa marca [concluida] no plano com sed -i, e a peça só diz marcar, sem o meio: 6 de 16 (#2, #4, #7, #11, #13, #15), todas da etapa, em 6 das 11 etapas, e cada uma custa a negação, o Read do plano e o Edit; (B) trava-escrita × prompt de worker que manda criar ou editar arquivo sem dizer o meio: 4 de 16 (#3, #5, #6 do pleno e #12 do mecanico); (C) safety-net (busca recursiva que passa pelo log da trava) × prompt de worker que manda achar usos sem dizer --include: 4 de 16 (#8, #14, #16 do mecanico e #10 do pleno), com o --include=* ou o --exclude-dir=.git que não estreitam; únicos, sem repetição: #9 (safety-net.sh:893 sobre o corpo de um heredoc de teste) e #1 (o modo automático, numa resposta de 3 chamadas); o par da etapa é o A

### A causa do lote

Pela regra da D2: as independentes são 170 de 200 nas etapas (85%) e 209 de 251 somando a conversa (83%), bem acima
dos 30% do ramo 2; mas a taxa de acerto da amostra fica abaixo de 80% em 10 das 11 etapas, o que é o ramo 3. A
regra não decide, e a decisão é do dono.

Causa (estudo): mistas

O que a leitura à mão deixa para o dono ler, sem decidir: nas etapas, a regra vê 15% de dependência e a leitura à mão
vê 52% nas 164 da amostra, e o que a regra não vê é estado (E), portão e relatório do hash (P), repetição (R) e número
de linha (N). As 79 que a leitura à mão acha independentes são sobretudo as leituras de abertura da etapa (o
`verificar-plano` e o `git status`, o `grep` do plano, os `sed -n` das seções, os `grep` do código) e a espera pelo
portão. É leitura da amostra, não decisão: os ramos de "Se a causa se prova" ficam como estão até o ok do dono.

### Os scripts

`estudo.py` (as respostas e a regra da D2; `--amostra` imprime a amostra):

```python
#!/usr/bin/env python3
"""Estudo 051226-5 / T-1200: respostas de uma ferramenta so, dependentes ou independentes (regra da D2).

uso: python3 -I estudo.py <pasta da sessao> [--amostra]
  <pasta da sessao> = <pasta de projeto>/<id da sessao> (a pasta, sem o .jsonl; o <id>.jsonl fica ao lado)
So leitura dos .jsonl. Rotulo: <id curto> para a conversa, <id curto>/agent-<id> para cada etapa.
"""
import json
import os
import re
import sys

PULA = {"signature", "uuid", "parentUuid", "id", "tool_use_id", "hash", "promptId", "sessionId", "agentId",
        "timestamp", "requestId", "shapeHash", "caller", "model", "stop_reason", "type", "role"}
N = 8  # tamanho minimo do trecho (D2)


def textos(o, saida):
    """Todo texto de um valor JSON (menos os campos de identidade da linha), para a conversa e para o input."""
    if isinstance(o, str):
        saida.append(o)
    elif isinstance(o, list):
        for x in o:
            textos(x, saida)
    elif isinstance(o, dict):
        for k, v in o.items():
            if k not in PULA:
                textos(v, saida)
    return saida


def janelas(s):
    return {s[i:i + N] for i in range(len(s) - N + 1)}


def trecho_util(t):
    """Trecho que serve de caminho, id, hash ou nome: 8 caracteres sem branco e ao menos 6 alfanumericos."""
    t = t.strip()
    return len(t) >= N and sum(c.isalnum() for c in t) >= 6


def comum_novo(resultado, entrada, antes):
    """Trechos maximais do resultado com 8+ caracteres que estao no input e nao estavam na conversa antes."""
    ent = set()
    for e in entrada:
        ent |= janelas(e)
    achados = []
    for r in resultado:
        i, n = 0, len(r) - N + 1
        while i < n:
            w = r[i:i + N]
            if w in ent and w not in antes:
                j = i + 1
                while j < n and r[j:j + N] in ent and r[j:j + N] not in antes:
                    j += 1
                t = r[i:j + N - 1]
                if trecho_util(t) and t not in achados:
                    achados.append(t)
                i = j
            else:
                i += 1
    return achados


def respostas(caminho):
    """As linhas do .jsonl e as respostas (uma por message.id) em ordem, cada uma com seus tool_use."""
    linhas = []
    for l in open(caminho, encoding="utf-8"):
        try:
            linhas.append(json.loads(l))
        except ValueError:
            pass
    ordem, por_id = [], {}
    for i, o in enumerate(linhas):
        m = o.get("message") or {}
        if o.get("type") != "assistant" or not isinstance(m.get("content"), list):
            continue
        mid = m.get("id")
        if mid not in por_id:
            por_id[mid] = {"id": mid, "usos": [], "linha": i}
            ordem.append(mid)
        for b in m["content"]:
            if isinstance(b, dict) and b.get("type") == "tool_use":
                if not any(u["id"] == b.get("id") for u in por_id[mid]["usos"]):
                    por_id[mid]["usos"].append(b)
    return linhas, [por_id[k] for k in ordem]


def classificar(caminho):
    linhas, resp = respostas(caminho)
    com = [r for r in resp if r["usos"]]
    # linha do resultado de cada tool_use
    onde = {}
    for i, o in enumerate(linhas):
        c = (o.get("message") or {}).get("content")
        if o.get("type") == "user" and isinstance(c, list):
            for b in c:
                if isinstance(b, dict) and b.get("type") == "tool_result":
                    onde.setdefault(b.get("tool_use_id"), (i, b))
    # a conversa antes de cada linha, em janelas de 8 caracteres, cumulativa
    acumulado = set()
    # percorre as linhas uma vez e responde a pergunta de cada resultado na ordem, com a conversa de antes
    perguntas = {}
    uma = [r for r in com if len(r["usos"]) == 1]
    for r in uma:
        uso = r["usos"][0]
        if uso["id"] not in onde:
            continue
        li = onde[uso["id"]][0]
        k = resp.index(r)
        seguinte = resp[k + 1] if k + 1 < len(resp) else None
        perguntas.setdefault(li, []).append((r, seguinte))
    saida = {}
    for i, o in enumerate(linhas):
        if i in perguntas:
            for r, seg in perguntas[i]:
                uso = r["usos"][0]
                res = textos(onde[uso["id"]][1].get("content"), [])
                if seg is None or not seg["usos"]:
                    saida[r["id"]] = ("independente", [], uso, res, seg)
                    continue
                ent = [t for u in seg["usos"] for t in textos(u.get("input"), [])]
                ach = comum_novo(res, ent, acumulado)
                saida[r["id"]] = ("dependente" if ach else "independente", ach, uso, res, seg)
        # esta linha passa a ser conversa para as seguintes (o resultado em si entra depois da pergunta)
        for t in textos(o, []):
            acumulado |= janelas(t)
    return com, uma, saida


def main():
    pasta = sys.argv[1].rstrip("/")
    amostra = "--amostra" in sys.argv
    curto = os.path.basename(pasta)[:8]
    alvos = [(curto, pasta + ".jsonl")]
    sub = os.path.join(pasta, "subagents")
    for f in sorted(os.listdir(sub)):
        if f.endswith(".meta.json"):
            meta = json.load(open(os.path.join(sub, f), encoding="utf-8"))
            if meta.get("agentType") == "etapa":
                a = f[: -len(".meta.json")]
                alvos.append((f"{curto}/{a}", os.path.join(sub, a + ".jsonl")))
    tot = [0, 0, 0, 0, 0]
    for rot, caminho in alvos:
        com, uma, saida = classificar(caminho)
        dep = sum(1 for v in saida.values() if v[0] == "dependente")
        ind = sum(1 for v in saida.values() if v[0] == "independente")
        seg = sum(1 for v in saida.values() if v[0] == "independente" and (v[4] is None or not v[4]["usos"]))
        print(f"{rot} | com ferramenta {len(com)} | de uma so {len(uma)} | dependentes {dep} | independentes {ind}"
              f" | sem chamada seguinte {seg}")
        if rot != curto:
            tot = [a + b for a, b in zip(tot, (len(com), len(uma), dep, ind, seg))]
        if amostra:
            ids = [r["id"] for r in uma if r["id"] in saida]
            m = min(20, len(uma))
            passo = len(ids) / m if m else 1
            for q in range(m):
                mid = ids[int(q * passo)]
                v, ach, uso, res, seg_ = saida[mid]
                ent = " ".join(textos(seg_["usos"][0].get("input"), [])) if seg_ and seg_["usos"] else "(sem chamada)"
                cur = " ".join(textos(uso.get("input"), []))
                print(f"  [{q + 1}/{m}] {mid[-6:]} {v.upper()} {uso.get('name')}: {cur[:90]!r}")
                print(f"      resultado: {' '.join(res)[:90]!r}")
                print(f"      seguinte: {ent[:110]!r}")
                print(f"      trechos novos: {[t[:60] for t in ach][:4]}")
                if v == "independente" and seg_ and seg_["usos"]:
                    ja = comum_novo(res, textos(seg_["usos"][0].get("input"), []), set())
                    print(f"      em comum, mas ja na conversa: {[t[:50] for t in ja][:4]}")
    print(f"etapas (soma) | com ferramenta {tot[0]} | de uma so {tot[1]} | dependentes {tot[2]} | independentes {tot[3]}"
          f" | sem chamada seguinte {tot[4]}")


main()
```

`negacoes.py` (as negações do ambiente, com a mesma classificação do medidor):

```python
#!/usr/bin/env python3
"""Estudo 051226-5 / T-1200: as negacoes do ambiente da sessao inteira (a mesma classe_erro do medidor).

uso: python3 -I negacoes.py <pasta da sessao>   (a pasta <pasta de projeto>/<id>, com o <id>.jsonl ao lado)
So leitura dos .jsonl.
"""
import json
import os
import re
import sys

NEGACAO_USUARIO = {"user-rejected", "interrupted"}
TEXTO_USUARIO = re.compile(r"doesn't want to proceed|interrupted by user", re.I)


def classe_erro(o, b, texto):  # copia de pecas/claude/medir-consumo.py:473-480
    kind = o.get("toolDenialKind")
    if kind:
        return "usuario" if kind in NEGACAO_USUARIO else "ambiente"
    inicio = texto[:400]
    negado = "has been denied" in inicio
    if not (b.get("is_error") or negado):
        return None
    if TEXTO_USUARIO.search(inicio):
        return "usuario"
    return "ambiente" if negado else "falha"


def texto_de(c):
    if isinstance(c, list):
        return "".join(x.get("text", "") for x in c if isinstance(x, dict))
    return c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)


def main():
    pasta = sys.argv[1].rstrip("/")
    curto = os.path.basename(pasta)[:8]
    alvos = [(curto, "principal", pasta + ".jsonl")]
    sub = os.path.join(pasta, "subagents")
    for f in sorted(os.listdir(sub)):
        if f.endswith(".meta.json"):
            a = f[: -len(".meta.json")]
            tipo = json.load(open(os.path.join(sub, f), encoding="utf-8")).get("agentType")
            alvos.append((f"{curto}/{a}", tipo, os.path.join(sub, a + ".jsonl")))
    achados, contados = [], set()
    for rot, tipo, caminho in alvos:
        linhas = []
        for l in open(caminho, encoding="utf-8"):
            try:
                linhas.append(json.loads(l))
            except ValueError:
                pass
        usos = {}
        for i, o in enumerate(linhas):
            c = (o.get("message") or {}).get("content")
            if not isinstance(c, list):
                continue
            for b in c:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "tool_use":
                    usos[b.get("id")] = (b.get("name"), b.get("input") or {})
                elif b.get("type") == "tool_result":
                    texto = texto_de(b.get("content"))
                    cl = classe_erro(o, b, texto)
                    tid = b.get("tool_use_id")
                    if cl and (tid is None or tid not in contados):
                        contados.add(tid)
                        achados.append((cl, rot, tipo, i + 1, usos.get(tid, ("?", {})), texto, o.get("toolDenialKind")))
    por = {}
    for a in achados:
        por[a[0]] = por.get(a[0], 0) + 1
    print("classes:", por)
    n = 0
    for cl, rot, tipo, ln, (nome, inp), texto, kind in achados:
        if cl != "ambiente":
            continue
        n += 1
        cmd = inp.get("command") or inp.get("file_path") or json.dumps(inp, ensure_ascii=False)
        print(f"--- {n} | {rot} | agente {tipo} | linha {ln} | {nome} | kind {kind}")
        print("CMD:", cmd[:400].replace("\n", " ⏎ "))
        print("MSG:", texto[:420].replace("\n", " ⏎ "))


main()
```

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

### T-1200 — O estudo: as respostas de uma ferramenta só e as negações da sessão [concluida]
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

### T-1201 — O medidor separa o retrabalho pelas tarefas da sessão medida [concluida]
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

- **Etapa 1:** T-1200 → b9a15f4 (o `## Estudo`), T-1201 → 603f362 (o `--sessao` do medidor separa o retrabalho pelas tarefas da sessão, e o runner do teste ganha `-v`). Nenhuma subida de degrau. `sh testar.sh`: 66 harnesses verdes; `medir-consumo.test.py`: 197 passaram. Sem `--sessao` e sem `-v`, a saída do medidor e a do runner são as de antes (`cmp` idêntico).
- **Causa (D2):** `mistas`: a amostra conferida à mão ficou abaixo de 80% em 10 das 11 etapas, então a regra não decide e a decisão é do dono (a leitura do `acertos n/m` é a da T-1200: a dependência real, não só o script aplicando a regra; com a outra leitura a causa seria `independentes`).
- **Ao dono (nada disto foi corrigido, D1):** (a) a causa `mistas` e os ramos de "Se a causa se prova"; (b) par A, 6 de 16 negações, todas da etapa: a trava-escrita nega o `sed -i` ao marcar `[concluida]` (opções: `manutencao/agentes/etapa.md:34` diz "com Edit", a mensagem da trava muda, ou a trava libera); (c) par C, 4 de 16: o safety-net nega `grep -r` sem `--include`, e falta a instrução dizer isso (e decidir se `--include=*` conta como estreitar); (d) a negação 9, do `safety-net.sh:893`, sobre a chamada de apagar árvore (rmtree) num heredoc de teste, pode ser falso positivo (a própria sessão que gravou esta linha foi barrada assim ao escrever o nome no heredoc, sem apagar nada); (e) a negação 1, do modo automático numa resposta de 3 chamadas, é decisão sobre lote contra modo automático. Menor: `tarefas_da_sessao` só acha o `T-NNN` no texto do comando, e um commit por `git commit -F arquivo` não conta. (f) Descida do pleno ao mecanico não acontece (06/12/2026). Premissa do Prumo: máxima economia de tokens mantendo a qualidade. A regra existe (pecas/claude/agents/pleno.md:34, pecas/spec/templates/roteamento.md:50), mas é opcional, com limiar de uma ou duas edições; a trava-pleno só controla o destino (pecas/claude/hooks/trava-pleno.py:29, 52-61) e o plano tem um único `executor:` por tarefa (pecas/spec/templates/feature.md:148-173, pecas/scripts/verificar-plano.sh:383). Prova da ausência: nos 20 subagentes pleno dos transcritos do projeto, 0 chamadas da ferramenta Agent; a causa não está provada. Fechar em três degraus: (1) medir: o medir-consumo.py conta as descidas do pleno e os tokens de escrita repetitiva por tarefa; (2) montagem: o validador avisa quando uma tarefa do pleno tem `Decidir:` e vários arquivos, testes ou fixtures (o autor deveria dividir em duas tarefas); (3) execução: a etapa devolve a sobra repetitiva de um pleno caro ao mecanico. Antes de decidir, comparar a T-910 do 051226-2 inteira no pleno contra a versão dividida. Ao dono: decidir em qual plano entra (051226-5 reaberto ou plano novo). (g) Próximo passo, pendência ao dono (07/12/2026): criar um plano de aprendizado e refinamento na construção de planos, para o erro de montagem (conflito entre planos, ordem só em prosa, AC inalcançável, linha citada defasada, dependência artificial) quase não ocorrer com o tempo, no kit e no projeto instalado. Hoje existem a linha `MONTAGEM:`, o catálogo `pecas/spec/templates/erros-de-montagem.md` (9 classes, 4 com checagem do validador e 5 sem) e a regra do laço (todo `MONTAGEM:` achado vira checagem e teste, ou pendência ao dono); falta fechar o ciclo. Cinco passos, nesta ordem: (1) medir: contar `MONTAGEM:` por plano e por classe ao longo do tempo (no medir-consumo.py ou no validador), o número que diz se o erro diminui; (2) cobrir as 5 classes do catálogo sem checagem do validador, uma por tarefa, sempre com teste (verifica impossível no kit, contrato que diverge do AC, `escreve` sem o teste que a tarefa quebra, renome sem aposentadoria, linha citada defasada); (3) levar o catálogo aos projetos instalados (maquina.json); (4) canal de volta: o projeto registra o `MONTAGEM:` novo na spec, o dono decide se vira classe do catálogo e então regra do kit; (5) a trava mecânica da aprovação (um PreToolUse que roda o validador conjunto antes de gravar `status: aprovado`), hoje só regra na skill presa por teste. Regra que vale para o plano novo: o executor só sinaliza e o dono corrige o plano (D18 do 051226-7). Ao dono: aprovar e desenhar esse plano. (h) CI do macOS passou do teto (07/12/2026, ao dono): o push 82fbd0c (run 47813641942) teve ubuntu 3.8 e ubuntu 3.12 verdes, e a célula macos-15 CANCELADA pelo `timeout-minutes: 20` de .github/workflows/testar.yml:28 (rodou 20m17s, de 11:47:59 a 12:08:16Z). Nenhum teste falhou: 66 harnesses ok, em ordem alfabética até tests/roteiro.test.sh, e os últimos (de cerca de 78) não chegaram a rodar. Nos runs anteriores a célula do macOS levava 9 a 13 min; o portão cresceu com a fase (frentes-cenario, pode-sair, trava-escrita, montagem). Ainda não há CI verde nas três células para a desenv de hoje: vermelho é portão vermelho. Decidir: subir o teto (por exemplo 30 min), acelerar os harnesses mais pesados (medir o tempo por harness no log do macOS) ou dividir o portão. Ao dono: decidir e conferir o CI das três células no próximo push.
- **Medida da fase (06/12/2026, `pecas/claude/medir-consumo.py` no checkout do kit, a sessão que conduziu os planos 051226-3 e 051226-5):** custo equivalente da sessão de US$ 3,56 para US$ 7,84 ao longo deste plano, ou cerca de US$ 4,28 com os dois juízes e a etapa; no total, Sonnet US$ 5,46, Opus US$ 2,37, Haiku US$ 0,02.
