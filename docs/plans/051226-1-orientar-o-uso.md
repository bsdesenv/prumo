# A sessão orienta o uso, na língua de quem usa

> 05/12/2026 · kit `prumo` · arquivo vivo · status: concluído em 05/12/2026 (D9 e D10 aceitas) · frente A · branch `frente/otimizacao`
> Pedido do dono: "o ideal é a sessão orientar tudo isso, não eu ter que ir adivinhando", "prático,
> simples e direto para um usuário entender", "guiando o melhor uso e ultra economia mantendo a qualidade".
> Ampliado pelo dono no mesmo dia: toda mensagem do kit ao usuário diz a situação, o custo e o que fazer,
> sem jargão. Duas partes: a orientação (T-801 a T-805) e os outros avisos (T-806 e T-807).

## O problema, medido

- **O aviso não se entende.** Hoje sai "Contexto em 313k (vermelho). Tarefa nova? /clear e retome pelo
  plano em docs/plans/. Pausa acima de 60 min regrava ~313k (US$ 2.51)." (`pecas/claude/hooks/aviso-contexto.py:118-120`).
  O dono não entende "vermelho" nem "regrava", e acha que nenhum usuário entende.
- **Repete a cada resposta.** Acima do limite, todo `Stop` imprime a mesma linha (`aviso-contexto.py:114-121`),
  sem memória do que já disse. Sem tabela de preços, mostra `US$ ?` (`:116-117`).
- **Só fala de uma coisa.** O aviso não sabe de plano aprovado, de plano novo, de pausa já paga nem de
  troca de modelo. Quem decide o modelo e o `/clear` é o dono, à mão, adivinhando.
- **Onde está o gasto**, nos 11 transcripts do kit nesta máquina, em 05/12/2026 (chamada da conversa
  principal; regravação é a chamada que grava no cache metade ou mais do contexto, a 1,25× a entrada):
  - 2842 de 3874 chamadas (73%) correram com o contexto acima de 150 mil tokens, e elas leram 92% do custo
    de leitura do cache (US$ 207,90 de 226,33);
  - 8 pausas maiores que o tempo do cache, com o contexto acima de 150 mil, regravaram US$ 11,60 (de 172 mil
    a 835 mil tokens, de US$ 0,77 a 4,08 cada);
  - 2 trocas de modelo regravaram US$ 2,07: Opus para Sonnet com 189 mil (US$ 0,47) e de volta ao Opus com
    339 mil (US$ 1,60).
- **As outras mensagens ao usuário também falam por dentro.** Levantadas por `grep -rn systemMessage` em
  `pecas/claude/hooks` (fora os testes) e `pecas/opencode`, em 05/12/2026:
  - `aviso-consumo.py:117-119` (cache desligado), `:121-123` (`ENABLE_TOOL_SEARCH`), `:126-128`
    ("model=opusplan ... regrava o cache inteiro"), `:262` ("Preços: ..."), `:275` ("Consumo: análise
    lançada ... ({motivo})", com motivos como "lote 40.0% (meta 60%)", `:182-194`);
  - `aviso-kit.py:107-115` (versão nova);
  - `aviso-travas.py:45`, `:48-49` (trava de commit, "core.hooksPath ausente") e `:80`, juntadas em `:82`
    sob "Trava desligada:";
  - `aviso-contexto.py:118-120`, acima;
  - o OpenCode não mostra mensagem ao usuário: o `safety-net.js` só barra, e trava fica fora.
  Os testes já congelam parte desses textos (`aviso-consumo.test.py:201-205`, `aviso-kit.test.py:59`).
- **O que já existe e fica:** a causa de cada regravação (pausa, troca de modelo) já é deduzida pelo
  medidor (`pecas/claude/medir-consumo.py:428-456`); o hook segue a mesma ordem. O aviso ao modelo, no
  `UserPromptSubmit` (`aviso-contexto.py:123-129`), continua igual.

## Decisões

- **D1. Uma linha, uma vez por situação, só no `Stop`.** O hook mostra ao usuário no máximo uma linha
  por resposta, só quando há algo a fazer, e nunca a mesma situação duas vezes na mesma conversa. A
  memória é um JSON por conversa em `tempfile.gettempdir()/claude-aviso-contexto/<session_id>.json`, com
  a lista das chaves já mostradas (o molde é o `aviso-lote.py:26,35`). O `/clear` abre outra conversa,
  e a memória recomeça. Falha de leitura ou gravação da memória sai calada, e o hook segue sem ela.
- **D2. As situações e a ordem.** Na mesma resposta vale a primeira da lista que ainda não saiu; só ela
  entra na memória:
  1. troca de modelo que acabou de regravar a conversa (G);
  2. pausa que acabou de regravar a conversa (F);
  3. plano aprovado nesta resposta, com a sessão no Opus (B ou C);
  4. plano novo escrito nesta resposta, com a sessão no Sonnet (D);
  5. plano concluído nesta resposta, com a conversa grande (E);
  6. conversa grande, uma vez ao passar do primeiro limite e outra ao passar do segundo (A).
  Os limites são os de `faixas()` (`aviso-contexto.py:47-55`), sem mudança: "grande" acima do primeiro,
  "muito grande" acima do segundo. Abaixo do primeiro, nenhuma situação fala, menos a B e a D.
- **D3. A resposta que acabou.** É tudo o que vem no transcript depois do último pedido real do usuário:
  a linha com `"type": "user"`, sem `isSidechain` nem `isMeta`, cujo `message.content` é texto ou uma
  lista sem item `tool_result`, e cujo texto não começa com `<task-notification>` (o retorno de
  subagente em segundo plano chega assim). Dela saem:
  - as chamadas da conversa principal com `usage` (contexto, gravação, `timestamp`, `message.model`);
  - os planos escritos: item `tool_use` de `Write`, `Edit` ou `MultiEdit` cujo `input.file_path`,
    relativo ao `cwd` do evento, casa com `docs/plans/<nome>.md`, menos `README.md`, e existe no disco.
    O status do plano é a primeira palavra depois de `status:` nas 6 primeiras linhas dele, em
    minúsculas. O texto escrito é o `content` do `Write`, o `new_string` do `Edit` ou os `new_string`
    de `edits` do `MultiEdit`.
  O `timestamp` se lê com `datetime.fromisoformat(ts.replace("Z", "+00:00"))`, como o medidor
  (`medir-consumo.py:415`).
- **D4. Plano aprovado, novo e concluído.** Aprovado é o status `aprovado` com `status: aprovado` no
  texto escrito nesta resposta: retocar outra seção de um plano já aprovado não fala. Concluído é o
  status que começa com `concluíd`, com `status: concluíd` no texto escrito. Novo é o `Write` com
  status `proposto` ou `rascunho`. A família do modelo sai do id:
  tem `opus`, é o Opus; tem `sonnet`, é o Sonnet; tem `haiku`, é o Haiku; outro id não pede troca.
  O plano aparece na linha pelo caminho relativo ao `cwd` do evento.
- **D5. Pausa e troca, medidas.** Compara a primeira chamada principal da resposta com a última antes do
  pedido, como o medidor: regravado = gravação − max(0, contexto − contexto anterior). Só fala com o
  contexto acima do primeiro limite e o regravado de pelo menos metade do contexto anterior. Intervalo
  maior que o tempo do cache da chamada anterior é pausa (F); senão, modelo diferente é troca (G). Sem
  chamada anterior, sem `timestamp` ou sem modelo numa das pontas, cala. O tempo do cache da chamada
  anterior é o da regra do `ler()` (`aviso-contexto.py:58-80`: a última gravação, 1 hora quando a
  metade ou mais dela é de 1 hora), contado até ela. O custo é o regravado × a entrada do modelo novo
  × a gravação desse tempo. `{m}` = segundos do intervalo // 60; `{r}` = regravado // 1000. O "contexto" (limite, a conta da D6 e a faixa de preço) é o da primeira chamada da resposta; troca para um modelo de família desconhecida não mostra aviso (D4).
- **D6. Quando a troca compensa.** Para um modelo de leitura estritamente mais barata, a linha diz em quantas
  respostas a economia paga a troca: respostas = arredondar para cima (custo da troca ÷ (contexto ÷ 1
  milhão × (leitura do modelo anterior − leitura do novo))), pelo campo `leitura` do `precos.json`, lido
  pela mesma busca de `preco_entrada` (`aviso-contexto.py:84-93`), com a faixa `acima_de` pelo contexto.
  Leitura igual ou maior, ou sem `leitura` na tabela, cai na outra forma do G, sem conta.
- **D7. O custo da troca para o Sonnet (B).** O id do Sonnet sai do id do modelo atual, sem o `[...]` e
  sem a data, trocando `opus` por `sonnet` (`claude-opus-5-5` dá `claude-sonnet-5-5`). Custo = contexto
  × entrada desse id × gravação do tempo do cache atual. Id fora da tabela: a linha sai sem custo.
- **D8. Sem tabela, sem dinheiro.** Sem preço para o modelo, a linha não tem `US$` nem `?`: usa a forma
  sem custo do Texto decidido. Valor com vírgula e duas casas (`2,76`). Tempo do cache em palavra:
  `5m` é "5 minutos", `1h` é "1 hora".
- **D9. A aprovação vira status e para a resposta.** O kit já usa `proposto`, `aprovado` e `concluído`
  nos planos (`docs/plans/README.md:3`), mas a skill não manda gravar a aprovação. Com o sim do dono, a
  sessão grava `status: aprovado` no cabeçalho; no Opus, a resposta termina ali, para o aviso dizer a
  troca antes de a execução começar. É a única parada nova do laço, e é do dono: o modelo é escolha
  dele, à mão. No Sonnet, segue sem parar.
- **D10. OpenCode fica para um plano próprio.** O SDK instalado (OpenCode 1.19.5) tem as peças: o evento
  `session.idle` (`~/.config/opencode/node_modules/@opencode-ai/sdk/dist/gen/types.gen.d.ts:413-418`), o
  `tui.showToast` (`sdk.gen.d.ts:364`) e o modelo e os tokens de cache na mensagem (`types.gen.d.ts:108`,
  `:121`). Mas o aviso só aparece no terminal interativo, que nenhum portão confere sozinho, e o plugin é
  peça nova, com lógica repetida em JavaScript. O plano dele vem depois deste, com os textos já em uso, e
  começa por um teste do aviso no terminal feito pelo dono.
- **D11. Toda mensagem ao usuário, a mesma régua.** Os textos de `aviso-consumo`, `aviso-kit` e
  `aviso-travas` são reescritos (textos L, M e N): a situação, o custo quando há, e o comando exato. O
  motivo técnico da análise de consumo sai da mensagem ao usuário e fica só no aviso ao modelo, que já o
  leva (`aviso-consumo.py:279`) e resume ao usuário. A trava desligada continua avisando a cada resposta
  até ser ligada: é risco que continua, não repetição. O teste de cada hook compara o texto inteiro e
  recusa "vermelho", "amarelo", "regrava" e "TTL" em toda mensagem ao usuário. Mensagem ao modelo
  (`additionalContext`) e de trava que barra ficam como estão.
- **D12. A regra escrita onde o kit fala dos avisos.** Na seção 3.7 do `ambiente-ia.md` (a que vai aos
  projetos) e na seção 10 da `DOCUMENTACAO.md`, o mesmo parágrafo (texto K), para o próximo aviso nascer
  assim.

## Texto decidido

O leve transcreve. `{n}` é o contexto em mil tokens (`contexto // 1000`), `{r}` o regravado em mil,
`{v}` o valor (D8), `{tempo}` o tempo do cache (D8), `{m}` os minutos da pausa, `{k}` as respostas da D6,
`{plano}` o caminho do plano (D4) e `{Novo}` a família do modelo novo (D4). Cada situação tem a forma com
custo e, entre colchetes, a parte que some sem preço.

- **A. Conversa grande** (chave `faixa:grande` ou `faixa:muito-grande`; `{tamanho}` é "grande" ou "muito
  grande"):
  - com preço: `Conversa {tamanho} ({n} mil tokens). Tarefa nova? /clear e retome pelo plano em docs/plans/. Vai parar mais de {tempo}? A volta custa ~US$ {v} (a conversa inteira é relida a preço cheio). Para não pagar: /clear antes de sair e, ao voltar, retome pelo plano.`
  - sem preço: a frase "A volta custa ~US$ {v} (a conversa inteira é relida a preço cheio)." vira "A volta relê a conversa inteira a preço cheio."
- **B. Plano aprovado, no Opus, conversa até o primeiro limite** (chave `aprovado:{plano}`):
  `Plano aprovado. Troque para o Sonnet agora[ (custa ~US$ {v}, uma vez)]: /model sonnet e diga "execute o plano {plano}".`
- **C. Plano aprovado, no Opus, conversa grande** (chave `aprovado:{plano}`):
  `Plano aprovado, com a conversa grande ({n} mil tokens). Para executar mais barato: /clear, /model sonnet e diga "execute o plano {plano}".`
- **D. Plano novo, no Sonnet** (chave `novo:{plano}`):
  `Plano novo feito no Sonnet. Para desenhar, use o Opus, de preferência após /clear: /clear, /model opus e diga "revise o plano {plano}".`
- **E. Plano concluído, conversa grande** (chave `concluido:{plano}`):
  `Plano concluído, com a conversa grande ({n} mil tokens). Antes da próxima tarefa, /clear: o plano guarda o que importa.`
- **F. Pausa que regravou** (chave `pausa:{timestamp da chamada}`):
  `A pausa de {m} min fez esta resposta reler {r} mil tokens a preço cheio[ (~US$ {v})]. Vai parar mais de {tempo} de novo? /clear antes de sair e, ao voltar, retome pelo plano.`
- **G. Troca que regravou** (chave `troca:{timestamp da chamada}`):
  - modelo de leitura mais barata, com preço: `A troca para o {Novo} releu {r} mil tokens a preço cheio (~US$ {v}). Compensa se a conversa seguir por mais ~{k} respostas; se não, troque depois de um /clear.`
  - os outros casos: `A troca para o {Novo} releu {r} mil tokens a preço cheio[ (~US$ {v})]. Com a conversa grande, troque depois de um /clear e retome pelo plano.`
- **H. `pecas/spec/SKILL.md`.** Antes do parágrafo que começa "A fase aprovada roda até o fim", um parágrafo
  novo: "**A aprovação vira status.** Com o sim do dono, a primeira edição é o cabeçalho do plano:
  `status: aprovado`. No modelo forte, a resposta termina aí, sem executar: o aviso do fim da resposta
  diz ao usuário a troca de modelo e o comando (`/model sonnet`, ou `/clear` antes, com a conversa
  grande). A execução começa no pedido seguinte, `execute o plano <caminho>`. No modelo médio, segue."
- **I. `pecas/spec/templates/ambiente-ia.md`**, linha do `aviso-contexto.py`, a terceira coluna vira:
  "**Não barra.** No fim da resposta (`Stop`), diz ao usuário, em uma linha e uma vez por situação, o
  que fazer e quanto custa: plano aprovado (trocar para o Sonnet), plano novo no Sonnet (desenhar no
  Opus), plano concluído ou conversa grande (`/clear`), pausa ou troca de modelo que releu a conversa
  inteira. Os limites são os do `statusline.py`; o custo vem do `.claude/precos.json` e some sem ele. No
  pedido (`UserPromptSubmit`), só manda o modelo delegar a leitura."
- **J. `docs/DOCUMENTACAO.md`.** Na tabela dos avisos, a linha "Ao fim de cada resposta | `aviso-contexto`"
  tem a última coluna trocada por "Uma linha, uma vez por situação: plano aprovado, plano novo, plano
  concluído, conversa grande, pausa ou troca de modelo que releu a conversa (seção 13)". Na linha do
  `aviso-contexto` (`Stop`) da tabela do cache, a última coluna vira "Diz quanto custa voltar de uma
  pausa maior que o tempo do cache (5 minutos ou 1 hora, pela última chamada que gravou cache), pelo
  `precos.json`; sem preço, diz só o que fazer". Na linha do `.claude/precos.json` da mesma tabela,
  "`US$ ?` no rodapé e no aviso de pausa" vira "`US$ ?` no rodapé; o aviso de fim de resposta sai sem
  valor". No parágrafo que começa "Três outros avisos completam o controle de contexto", o trecho de
  "dispara quando a sessão passa" até "quanto uma pausa regrava (o TTL e a conta estão em [O cache de
  contexto](#o-cache-de-contexto))" vira "fala com o usuário no `Stop`, ao fim da resposta, em uma linha
  e uma vez por situação: plano aprovado, plano novo, plano concluído, conversa grande, pausa ou troca de
  modelo que releu a conversa (a conta está em [O cache de contexto](#o-cache-de-contexto))". O resto do
  parágrafo fica.

- **K. A regra.** Em `pecas/spec/templates/ambiente-ia.md`, logo depois da frase "Aqui está a diferença
  entre instrução e garantia. Instrução depende do modelo lembrar. Trava não.", e em `docs/DOCUMENTACAO.md`,
  logo depois do parágrafo que começa "Documento não impede nada.", o parágrafo: "**Aviso ao usuário fala
  a língua de quem usa.** Toda linha que um hook mostra ao usuário (`systemMessage`) diz, em frase
  simples, a situação, o custo quando há, e o comando exato do que fazer. Só aparece quando há algo a
  fazer, e não repete o que o usuário já viu, salvo trava desligada, que avisa até ser ligada. Cor de
  faixa, `regrava`, TTL e nome de peça só entram entre parênteses, como explicação. O teste do hook
  congela o texto inteiro."
- **L. `pecas/claude/hooks/aviso-consumo.py`** (o teste troca as constantes de `aviso-consumo.test.py:201-205`
  pelos textos novos):
  - cache desligado: `O cache está desligado pela variável {variavel}: cada resposta paga a conversa inteira a preço cheio. Para ligar: tire {variavel} do .claude/settings.json ou do ambiente.`
  - ferramentas: `A variável ENABLE_TOOL_SEARCH=false carrega todas as ferramentas MCP no início, e ligar ou desligar um MCP no meio da conversa faz a resposta seguinte reler tudo a preço cheio. Para evitar: tire a variável do .claude/settings.json ou do ambiente.`
  - opusplan: `O modelo está no modo que troca sozinho entre Opus e Sonnet (opusplan), e cada troca faz a resposta seguinte reler a conversa inteira a preço cheio. Para evitar: /model opus para desenhar e, depois de um /clear, /model sonnet para executar.`
  - preços: `A tabela de preços está sendo conferida em segundo plano ({preco}). Nada a fazer: o que mudar aparece na conversa.`
  - análise, com o motivo "7 dias": `Faz uma semana da última análise de consumo, e uma nova começou em segundo plano. Nada a fazer: o resumo aparece na conversa.`
  - análise, com outro motivo: `O consumo piorou desde a última análise, e uma nova começou em segundo plano para achar a causa. Nada a fazer: o resumo aparece na conversa.`
- **M. `pecas/claude/hooks/aviso-kit.py`**, a linha de `:114-115` com o `como` de `:107-112`
  (`{instalada}` é a versão gravada, ou "versão desconhecida"):
  - pelo npm: `Há versão nova do prumo: {ultima} (este projeto está em {instalada}). Para ver o que muda: {fixa} atualizar. Para aplicar: {fixa} atualizar --aplicar.`
  - pelo clone: `Há versão nova do prumo: {ultima} (este projeto está em {instalada}). O que mudou está no CHANGELOG.md do kit, e o passo a passo para atualizar, no ATUALIZAR.md do kit.`
- **N. `pecas/claude/hooks/aviso-travas.py`.** Cada problema é uma frase inteira, e `:82` junta com quebra
  de linha, sem o prefixo "Trava desligada:" e sem ponto no fim:
  - `:45`: `A trava de commit está desligada: o git não usa a pasta {rel}, e o commit passa sem as conferências do kit. Para ligar: git config core.hooksPath {rel}`
  - `:48-49`: `A trava de commit está desligada: o git ignora {lista}, sem permissão de execução. Para ligar: chmod +x {caminhos}`
  - `:80`: `A trava de comandos perigosos não funciona no OpenCode {v2}: o plugin dela é da versão 1. Para voltar a ter a trava: volte o OpenCode para a 1.19.5.`

## Critérios de aceite

#### AC-801 — A conversa grande fala uma vez, em linguagem simples
- Então a conversa acima do primeiro limite mostra o texto A uma vez, e a resposta seguinte na mesma faixa sai calada
- E acima do segundo limite o texto A sai de novo, com "muito grande"
- E sem preço a linha não tem "US$" nem "?"
- E nenhuma linha tem "amarelo", "vermelho" nem "regrava"
- E o `UserPromptSubmit` devolve o mesmo texto de hoje

Verificação:
1. `python3 pecas/claude/hooks/aviso-contexto.test.py` (caso da faixa grande, duas respostas)
2. `python3 pecas/claude/hooks/aviso-contexto.test.py` (caso da faixa muito grande)
3. `python3 pecas/claude/hooks/aviso-contexto.test.py` (caso sem preço)
4. `python3 pecas/claude/hooks/aviso-contexto.test.py` (caso das palavras proibidas, em todas as linhas dos casos)
5. `python3 pecas/claude/hooks/aviso-contexto.test.py` (caso do UserPromptSubmit)

#### AC-802 — O plano diz o modelo e o comando
- Então o plano com `status: aprovado` escrito na resposta, no Opus, mostra o texto B com o custo do Sonnet, ou o C com a conversa grande
- E o plano aprovado no Sonnet não mostra B nem C
- E o plano novo escrito no Sonnet mostra o texto D, e no Opus não
- E o plano concluído com a conversa grande mostra o texto E
- E o mesmo plano não fala duas vezes na mesma conversa

Verificação:
1. `python3 pecas/claude/hooks/aviso-contexto.test.py` (casos B e C)
2. `python3 pecas/claude/hooks/aviso-contexto.test.py` (caso aprovado no Sonnet)
3. `python3 pecas/claude/hooks/aviso-contexto.test.py` (casos D no Sonnet e no Opus)
4. `python3 pecas/claude/hooks/aviso-contexto.test.py` (caso E)
5. `python3 pecas/claude/hooks/aviso-contexto.test.py` (caso da segunda resposta com o mesmo plano)

#### AC-803 — A pausa e a troca dizem o que custaram, e só uma linha sai
- Então a pausa maior que o tempo do cache, que regravou a conversa grande, mostra o texto F com os minutos e o regravado
- E a troca para o Sonnet que regravou mostra o texto G com as respostas da D6, e a volta ao Opus mostra a outra forma do G
- E com troca e plano aprovado na mesma resposta sai só a linha G
- E a pausa curta, ou sem regravação, sai calada

Verificação:
1. `python3 pecas/claude/hooks/aviso-contexto.test.py` (caso F)
2. `python3 pecas/claude/hooks/aviso-contexto.test.py` (casos G para o Sonnet e para o Opus)
3. `python3 pecas/claude/hooks/aviso-contexto.test.py` (caso da ordem)
4. `python3 pecas/claude/hooks/aviso-contexto.test.py` (casos da pausa curta e sem regravação)

#### AC-804 — A skill manda gravar a aprovação
- Então a skill diz que o sim do dono vira `status: aprovado` e que, no modelo forte, a resposta termina aí
- E o teste falha sem esse parágrafo

Verificação:
1. `python3 tests/skill-spec.test.py` (caso da aprovação)
2. `python3 tests/skill-spec.test.py` (mutação que tira `status: aprovado`)

#### AC-805 — A doc diz o aviso novo
- Então a tabela do `ambiente-ia.md` lista as situações do aviso
- E a `DOCUMENTACAO.md` não diz mais que o aviso fala a cada resposta nem que mostra `US$ ?`
- E a regra do texto K está nos dois arquivos

Verificação:
1. `grep -c 'uma vez por situação' pecas/spec/templates/ambiente-ia.md` dá 1
2. `grep -c 'Pausa acima de 5 min\|no aviso de pausa' docs/DOCUMENTACAO.md` dá 0, e `grep -c 'uma vez por situação' docs/DOCUMENTACAO.md` dá 2 ou mais
3. `grep -c 'Aviso ao usuário fala a língua de quem usa' pecas/spec/templates/ambiente-ia.md docs/DOCUMENTACAO.md` dá 1 em cada

#### AC-806 — Os outros avisos falam a língua do usuário
- Então cada mensagem do `aviso-consumo` é a do texto L, letra por letra
- E cada mensagem do `aviso-kit` é a do texto M
- E cada mensagem do `aviso-travas` é a do texto N
- E nenhuma mensagem ao usuário desses três hooks tem "vermelho", "amarelo", "regrava" ou "TTL"

Verificação:
1. `python3 pecas/claude/hooks/aviso-consumo.test.py` (um caso por texto L)
2. `python3 pecas/claude/hooks/aviso-kit.test.py` (casos npm e clone)
3. `python3 pecas/claude/hooks/aviso-travas.test.py` (um caso por texto N)
4. `python3 pecas/claude/hooks/aviso-consumo.test.py && python3 pecas/claude/hooks/aviso-kit.test.py && python3 pecas/claude/hooks/aviso-travas.test.py` (caso das palavras proibidas em cada um)

## Grafo de execução

```plano
limite: 3
devs: 1
justificativa: frente A; o dev 2 está na frente B. O aviso de contexto vai em três passos no mesmo par de arquivos; a skill, a doc e os outros avisos abrem juntos, em arquivos disjuntos

### T-801 — A memória, a resposta que acabou e a conversa grande [concluida]
- refs: AC-801
- depende: -
- escreve: pecas/claude/hooks/aviso-contexto.py, pecas/claude/hooks/aviso-contexto.test.py
- possui: formato-orientacao
- le: -
- contexto: D1, D2 (item 6), D3, D8 e o texto A; aviso-contexto.py:18-135 inteiro é o ponto de partida; o molde da memória é aviso-lote.py:26,34; o helper `transcript()` do teste ganha linhas de pedido do usuário e de `tool_use`; `chamada()` (aviso-contexto.test.py:60) ganha `session_id` próprio por caso e `TMPDIR` num diretório temporário do teste, porque o hook usa `tempfile.gettempdir()`; os casos que congelam o texto antigo mudam para o texto A: docstring :6-7, :94-100 (o "avisa em toda parada" vira "uma vez"), :106-145 (tempo do cache e preço) e :167-170 (faixas)
- prova: os cinco casos do AC-801; a docstring do hook diz as situações e a memória; mutante: sem a memória, o caso das duas respostas falha
- verifica: python3 pecas/claude/hooks/aviso-contexto.test.py
- executor: mecanico
- decidir: -

### T-802 — O plano aprovado, novo e concluído [concluida]
- refs: AC-802
- depende: T-801
- motivo_depende: usa a memória e a leitura da resposta da T-801, nos mesmos dois arquivos
- escreve: pecas/claude/hooks/aviso-contexto.py, pecas/claude/hooks/aviso-contexto.test.py
- possui: -
- le: -
- contexto: D2 (itens 3 a 5), D4, D7, D8 e os textos B, C, D e E
- prova: os cinco casos do AC-802, com `docs/plans/x.md` escrito no diretório temporário e o `cwd` do evento nele
- verifica: python3 pecas/claude/hooks/aviso-contexto.test.py
- executor: mecanico
- decidir: -

### T-803 — A pausa e a troca medidas [concluida]
- refs: AC-803
- depende: T-802
- motivo_depende: a ordem da D2 junta as situações da T-802 com estas, nos mesmos dois arquivos
- escreve: pecas/claude/hooks/aviso-contexto.py, pecas/claude/hooks/aviso-contexto.test.py
- possui: -
- le: -
- contexto: D2 (itens 1 e 2, e a ordem), D5, D6, D8 e os textos F e G; a regra da causa é a de medir-consumo.py:440-456
- prova: os quatro casos do AC-803; o valor de `{k}` no caso G confere com a conta da D6 feita no teste
- verifica: python3 pecas/claude/hooks/aviso-contexto.test.py
- executor: mecanico
- decidir: -

### T-804 — A skill grava a aprovação [concluida]
- refs: AC-804
- depende: -
- escreve: pecas/spec/SKILL.md, tests/skill-spec.test.py
- possui: -
- le: -
- contexto: D9 e o texto H; o molde do caso e da mutação é `condutor_com_sessao_pesada` (tests/skill-spec.test.py:168-171, :514-515)
- prova: o caso passa com o parágrafo e a mutação que troca `status: aprovado` falha
- verifica: python3 tests/skill-spec.test.py
- executor: mecanico
- decidir: -

### T-805 — A doc do aviso novo [concluida]
- refs: AC-805
- depende: -
- escreve: pecas/spec/templates/ambiente-ia.md, docs/DOCUMENTACAO.md
- possui: -
- le: -
- contexto: os textos I, J e K, e a D12; ache cada trecho pela frase citada, não pela linha
- prova: os três greps do AC-805
- verifica: test "$(grep -c 'uma vez por situação' pecas/spec/templates/ambiente-ia.md)" -eq 1 && test "$(grep -c 'Pausa acima de 5 min\|no aviso de pausa' docs/DOCUMENTACAO.md)" -eq 0 && grep -q 'Aviso ao usuário fala a língua de quem usa' docs/DOCUMENTACAO.md
- executor: mecanico
- decidir: -

### T-806 — O aviso de consumo na língua do usuário [concluida]
- refs: AC-806
- depende: -
- escreve: pecas/claude/hooks/aviso-consumo.py, pecas/claude/hooks/aviso-consumo.test.py
- possui: -
- le: -
- contexto: D11 e o texto L; as mensagens estão em aviso-consumo.py:116-127, :262 e :275; o motivo continua no additionalContext de :279; o molde do caso é aviso-consumo.test.py:201-205 e :240; mudam também :151 (o motivo "custo não comparável" sai do systemMessage e fica no additionalContext) e :188 ("Preços:")
- prova: um caso por texto L, que compara a mensagem inteira; um caso que recusa as quatro palavras em toda mensagem dos casos
- verifica: python3 pecas/claude/hooks/aviso-consumo.test.py
- executor: mecanico
- decidir: -

### T-807 — Os avisos do kit e das travas na língua do usuário [concluida]
- refs: AC-806
- depende: -
- escreve: pecas/claude/hooks/aviso-kit.py, pecas/claude/hooks/aviso-kit.test.py, pecas/claude/hooks/aviso-travas.py, pecas/claude/hooks/aviso-travas.test.py
- possui: -
- le: -
- contexto: D11 e os textos M e N; as mensagens estão em aviso-kit.py:107-115 e aviso-travas.py:45, :48-49, :80, :82; os casos que procuram "disponível" (aviso-kit.test.py:59 e seguintes) passam a procurar o texto novo; aviso-kit.test.py:150-152 (o `caminho` sai da mensagem npm) e aviso-travas.test.py:56-58, :64, :69 e :77 mudam para o texto N
- prova: os casos npm e clone com a mensagem inteira; um caso por texto N; um caso que recusa as quatro palavras
- verifica: python3 pecas/claude/hooks/aviso-kit.test.py && python3 pecas/claude/hooks/aviso-travas.test.py
- executor: mecanico
- decidir: -
```

## Fora do plano

- **OpenCode:** pela D10, num plano próprio, depois deste.
- **O aviso ao modelo:** o `UserPromptSubmit` manda delegar toda leitura. Que a pergunta trivial delegada
  sai mais cara que respondida direto é fato de custo, mas não foi medido aqui; muda só com medição.
- **Limites:** `faixas()` e o `statusline.py` não mudam.
- **O rodapé** (`statusline.py`) mostra números e cores, não frases: fica fora da régua do texto K.
- **`pecas/claude/settings.json`:** não muda; o hook já está no `Stop` e no `UserPromptSubmit`
  (`settings.json:205`, `:215`). O `aviso-contexto` é aviso, não trava: juiz de nível 2 basta.
- **A cópia local:** depois da T-803, `python3 manutencao/ligar-no-kit.py` leva o hook ao `.claude/` do kit.

## Conferência

Juiz de nível 2 (Sonnet), em 05/12/2026, só leitura: 1 BLOQUEIA, 6 CORRIGE e 6 NOTA. As citações, o
inventário, o formato do transcript, a conta da D6 e a frente B conferem.
- BLOQUEIA, aceito: o `US$ ?` da `DOCUMENTACAO.md` está também na linha do `precos.json`. O J agora a
  muda, e o AC-805 e a T-805 contam as frases do aviso antigo, não o `US$ ?`, que o rodapé ainda mostra.
- CORRIGE, aceitos:
  - a D6 divide por zero com leitura igual: só a leitura estritamente menor tem conta;
  - a D6 lê a `leitura` pela busca de `preco_entrada`, com a faixa `acima_de`;
  - os testes que congelam o texto antigo estão no `contexto` da T-801, da T-806 e da T-807, com a
    memória isolada por caso;
  - a D3 e a D5 fixam o arredondamento, o `timestamp`, o tempo do cache anterior, o silêncio sem a
    chamada anterior e o caminho relativo ao `cwd`;
  - o aprovado e o concluído pedem o `status:` no texto escrito nesta resposta, não só no disco.
- NOTA, aceitas: a D3 ignora o `<task-notification>`; as linhas citadas foram acertadas; o J traz a
  frase literal.
- NOTA, dispensadas:
  - o texto ao modelo no `UserPromptSubmit` fica, por pedido do dono;
  - a troca e o plano aprovado na mesma resposta dizem só a troca: é a ordem da D2, e a troca é o
    custo já pago;
  - o aviso de versão nova pelo npm perde o ponteiro do CHANGELOG: o `atualizar` já mostra o que muda.

## Execução

- T-803 no commit 83e1ad6.
- Revisão por cláusula pelo `pleno`: 2 críticos, 8 importantes e 1 menor, todos falta de prova e nenhum defeito de código; fechados pelo commit 5f67311 (18 de 18 mutações morrem).
- `sh testar.sh`: 66 harnesses verdes, saída 0, em 05/12/2026.
