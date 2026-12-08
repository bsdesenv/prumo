# Cada sinal ensina o plano: o erro de montagem contado, coberto, levado aos projetos e trazido de volta ao kit

> **Conferência de direção em 07/12/2026, na vez deste plano: ver `## Conferência`.**
> **Emenda 1 em 07/12/2026, MONTAGEM da T-1604: o critério da `verifica-impossivel-no-kit` (D3 e AC-1605); ver `## Conferência`.**
> **Emenda 2 em 07/12/2026, parada na T-1608: o teste do juiz no `escreve` dela, o apply_patch na trava da aprovação (T-1611)
> e o aviso `escreve-sem-o-teste` mais estreito (T-1612); ver `## Conferência`.**
> **Emenda 3 em 07/12/2026, parada com T-1608, T-1611 e T-1612 prontas: o limite do pacote (T-1613, primeiro), a linha do
> cabeçalho no apply_patch (T-1611) e a tarefa em andamento no aviso (T-1612); ver `## Conferência`.**
> **Emenda 4 em 07/12/2026, parada na T-1609: o lugar do texto X, o `## Não lançado` depois da v1.5.0, o orçamento do
> pacote (texto M) e o apply_patch que monta o arquivo e decide como o edit (T-1614); ver `## Conferência`.**
> **Emenda 5 em 08/12/2026, parada na T-1614: o teste do plugin no `escreve` dela, a exigência do espelho que não
> reprova, o que ela decidiu sem o plano e o aviso `escreve-sem-o-teste` que conta só o `escreve` aberto (T-1615); ver
> `## Conferência`.**
> **Emenda 5b em 08/12/2026, o segundo juiz da emenda 5: a base do `Move to` de fora das pastas e um caso para cada
> regra da T-1614; ver `## Conferência`.**
> **Emenda 6 em 08/12/2026, o juiz de trava da T-1614: a trava deixa de reproduzir a busca frouxa da ferramenta, monta só
> pela busca exata o que toca o status, e a origem conta como plano só nas pastas e em `.md` (T-1616); ver `## Conferência`.**
>
> 07/12/2026 · kit `prumo` · arquivo vivo · status: concluído em 08/12/2026 · devs: 1 ·
> depois: 051226-7-os-juizes-do-prumo (formal no campo `depois:` do bloco `plano`. Decisões do dono em 07/12/2026: este plano
> roda logo depois do 051226-7, antes do 051226-4 e do 051226-6; e a v1.5.0 sai no fechamento do 051226-7) ·
> Nasce do ponto (g) do [051226-5](051226-5-o-custo-da-etapa.md) e do "Ao dono" do fechamento do
> [051226-2](051226-2-frentes-sem-brecha.md). Pedido do dono em 07/12/2026: cada sinal de problema num plano, venha de uma
> frente, do kit ou de um projeto com o prumo, ensina o dono, e os planos ficam cada vez mais concisos e prontos para rodar
> em várias frentes, sem erro nem parte que bloqueie.

pode sair: não — em execução, 14 das 17 tarefas feitas

## Contexto

**O que já existe (07/12/2026, `desenv` em 82fbd0c).**

- O sinal: o executor devolve `MONTAGEM: <o que> · <arquivo:linha> · <plano e tarefa>` (seção "Erro de montagem",
  `pecas/spec/SKILL.md:162`), e a etapa registra o caso em `## Comunicados` pelo `frentes.sh comunicar`, sem classe.
- O catálogo `pecas/spec/templates/erros-de-montagem.md` tem 9 classes: 3 com checagem no validador
  (`escreve-sem-depois`, `depois-so-na-prosa` e `ciclo-de-depois`, casos em `pecas/scripts/verificar.test.sh:297`, `:403` e
  `:455`) e 6 sem. O ponto (g) do 051226-5 diz 4 e 5 porque a `dependencia-artificial` entrou depois. O catálogo "é do kit e
  não vai aos projetos" (`erros-de-montagem.md:3`).
- O validador tem FALHA, que reprova, e AVISO, que não reprova (`verificar-plano.sh:716` e `:722`; a saída conta só FALHA,
  `:1041`).

**O que falta, medido.**

- Ninguém conta o sinal: `MONTAGEM` não aparece em `pecas/claude/medir-consumo.py`, `pecas/scripts/verificar-plano.sh` nem
  `pecas/scripts/frentes/*.sh`. Sem o número, não se sabe se o erro diminui.
- O validador não lê citação `arquivo:linha`: só confere se o próprio plano existe (`verificar-plano.sh:1082-1083`).
- O catálogo não está no `maquina.json` (os modelos de `pecas/spec/templates/` entram como o `feature.md`,
  `maquina.json:354-355`), e nenhum caminho leva um caso do projeto ao kit.
- A aprovação só tem a regra (`pecas/spec/SKILL.md:169`, presa por `tests/montagem.test.py:151-153`). Nenhum hook olha
  `status: aprovado` antes de gravar, e o `aviso-plano.py:34` roda o validador depois, só para avisar.
- O checkout do kit pode rodar sem os hooks dele: o `ligar-no-kit.py` não liga o `core.hooksPath`, e os commits do
  fechamento do 051226-2 saíram sem o rodapé `Plano:` ("Ao dono" do 051226-2). Sem o hook também não roda a trava de
  genérico, que o CI não tem como rodar: a lista dela é local.
- Os sinais de 07/12/2026. O 051226-4 e o 051226-6 reprovavam por ordem só na prosa (corrigido em 9f77af9). A verificação 5
  do AC-1100 do 051226-4 casava com a própria linha e passava sempre (ancorada em 9f77af9). A skill diz que no OpenCode
  "não há peça `condutor`" (`pecas/spec/SKILL.md:156`), mas a peça existe, com o `task` negado e o laço pelo `Bash`
  (`pecas/opencode/agents/condutor.md:1-9`), como pede o AC-911 do 051226-2. E o `DESCE` do `trava-pleno`
  (`pecas/claude/hooks/trava-pleno.py:29`) não confere quem o `condutor` chama, que pela D14 do 051226-7 são a etapa e os
  juízes.

**A base da contagem.** O fechamento do 051226-2 registra 5 erros de montagem, contados à mão.

## Fora de escopo

- O histórico do pacote, que cresce a cada commit (emenda 3): plano próprio, depois do 051226-6, medido antes e depois,
  sem perder a base de quem adaptou fora de tag.
- Contar pelos transcritos (`medir-consumo.py`): eles ficam na máquina e expiram; o plano versionado os dois devs veem (D2).
- A escrita do plano pelo `Bash` na trava da aprovação: é domínio da `trava-escrita`.
- Checagem mecânica das classes de sentido (`contrato-diverge-do-ac`, `dependencia-artificial`, `peca-contradiz-ac`): vão
  ao juiz (D3).
- Prefixo retroativo nos comunicados antigos: a contagem começa neste plano, sobre a base acima.
- Os outros itens "Ao dono" do 051226-2 e os pontos (a) a (f) do 051226-5: seguem pendentes ao dono.
- A ordem da fila, que é do dono: em 07/12/2026, -7, este, -4 e -6.
- A concisão do plano: a `verifica:` que repete o laço dos AC em cada tarefa (umas 600 colunas) e o tamanho do grafo.
  Mudar o formato da tarefa mexe no validador, na etapa e no modelo, e pede plano próprio; o `--montagem` deste plano dá a
  base para medir o ganho. Decisão do dono em 07/12/2026: plano próprio, no fim da fila, depois do 051226-6.

## Decisões

- **D1. O sinal se grava uma vez, no comunicado, com a classe.** O caso que a etapa já registra em `## Comunicados` passa
  a começar por `MONTAGEM <classe>:`, com a classe do catálogo ou `nova`. O destino segue a regra do `comunicar` (frente
  aberta ou `todas`). Comunicado sem o prefixo não muda. O canal fica um só, e o formato já é conferido pelo validador.
- **D2. A contagem é do validador.** `verificar-plano.sh --montagem` lê os planos de `docs/plans` e `spec/features` e
  imprime uma linha por plano com caso, `montagem <plano> <total> <classe>=<n>...`, na ordem cronológica da data do nome (o formato do `spec/convencoes-processo.md`, `DDMMAA` por padrão: `301026` vem antes de `051226`); uma linha por
  classe, `classe <classe> <n>`; e o bloco `para o kit:` com os casos `nova` ainda sem `--fechado`. Sai 0; argumento
  desconhecido sai 2.
- **D3. Toda classe tem checagem.** Caso no validador, com FALHA quando a regra é certa e AVISO quando é heurística; teste
  da suíte, quando o erro só aparece com o tempo; ou `juiz`, quando a classe é de sentido:
  - as três de hoje ficam como estão;
  - `verifica-impossivel-no-kit`: FALHA quando a verificação executa um modelo de projeto: arquivo sob `pecas/`, com
    uma linha que começa com `# TEMPLATE` nas cinco primeiras e nome fora de `*.test.*` (emenda 1; no projeto instalado
    não há `pecas/`, e a checagem não dispara). Executar é o arquivo em posição de comando, depois de `sh`, `bash`,
    `python3` ou `node`, ou como `./arquivo`; ler com `grep`, `cat` ou `sed` não conta;
  - `verificacao-casa-consigo` (nova no catálogo; a checagem é a da D17 do 051226-7, somada pela D11): FALHA quando a
    verificação procura no próprio plano um trecho que a linha dela mesma contém;
  - `linha-citada-defasada`: AVISO quando tarefa pendente cita `arquivo:N` de arquivo cujo último commit é mais novo que o
    último commit do plano, pedindo citar o texto; fora do git, não sai;
  - `escreve-sem-o-teste`: AVISO quando um teste versionado (`*.test.*` ou sob `tests/`) traz o caminho exato de um arquivo
    do `escreve` de uma tarefa não concluída e não está em nenhum `escreve` do plano; uma linha por tarefa, com até 3 testes, os
    que citam menos arquivos do repositório primeiro, e o total (emenda 2: o teste de inventário, que cita quase todo
    arquivo, ia na frente e escondia o estreito; emenda 3: a tarefa em andamento também avisa);
  - `aposentadoria-faltando`: teste da suíte, em que todo destino do `maquina.json` da última tag que saiu está em
    `aposentadas`; sem tag no clone, o teste diz que pulou;
  - `contrato-diverge-do-ac`, `dependencia-artificial` e `peca-contradiz-ac` (nova): juiz; o corpo do juiz lê o catálogo e
    procura as classes `Checagem: juiz`.
- **D4. O catálogo vai aos projetos, e classe nova nasce só no kit.** Cópia direta para `spec/_fontes/erros-de-montagem.md`,
  como o `feature.md`. O validador acha o catálogo ao lado dele (projeto) ou em `pecas/spec/templates/` (kit); sem catálogo,
  a classe não se confere e sai AVISO.
- **D5. O caminho de volta é o bloco `para o kit:`.** Caso `nova` leva descrição genérica, sem nome de projeto, caminho,
  dado ou chave, porque vai a um repositório público. Quem o leva ao kit (issue no repositório do prumo, ou sessão no kit)
  fecha o caso com `comunicar --fechado <id> "levado ao kit"`. No kit, o dono decide: classe nova, com checagem e teste, ou
  classe que já existe. A decisão segue humana, porque o volume é baixo e a classe precisa de nome e de exemplo.
- **D6. A aprovação com FALHA não se grava.** A `trava-aprovacao` olha a escrita em plano de `docs/plans` ou
  `spec/features` que passa o cabeçalho a `status: aprovado`: PreToolUse no Claude Code, para Edit, Write e MultiEdit; o
  plugin `safety-net.js` no OpenCode, para edit, write e apply_patch. Monta o conteúdo novo, roda o validador com a
  conferência conjunta e nega com as linhas FALHA (até 5) e o pedido de levá-las ao dono como `MONTAGEM:`. AVISO não
  nega, e escrita que não muda o status não chama o validador. Todo nome de escrita do plugin passa pela trava (emenda
  2). No apply_patch, a base é o texto da origem no disco, e o status de antes é o dela só quando ela é plano (nas
  pastas e terminada em `.md`); de outro modo, o arquivo conta como plano novo. A escrita se monta só pela busca exata,
  que toda ferramenta tenta primeiro. No Edit, no MultiEdit e no Write, monta sempre, e num plano que não está aprovado
  o trecho que não está exato nega: o trecho é parte de linha e pode cortar o `status:`. No apply_patch, que troca
  linhas inteiras, o patch que não toca linha com `status:` nem cerca de bloco, não traz linha fora de trecho e não traz
  para as pastas um arquivo aprovado não muda o status e passa sem ser montado; o que toca se monta, e o trecho que não
  casa exato, o trecho sem linha velha e a linha fora de trecho negam, porque a ferramenta pode casá-los noutro lugar e
  gravar outro status (emenda 6, no lugar das passadas das emendas 4 e 5b, revista pelo juiz da emenda). Vale no projeto
  (pelo `maquina.json`) e no kit (o `ligar-no-kit.py` lê o `pecas/claude/settings.json`).
- **D7. O checkout do kit roda com os hooks dele.** O `ligar-no-kit.py` grava `core.hooksPath=.githooks` quando a chave está
  vazia; com outro valor, não troca. O `--conferir` sai 1 quando ela não é `.githooks`, dizendo que a trava de genérico e o
  rodapé não rodam.
- **D8. O condutor do OpenCode fica, e a skill se corrige depois da medida.** A peça já é o que o runtime pede: `task`
  negado e cada etapa numa sessão nova por `opencode run --agent etapa` no `Bash`, o que não esbarra no limite de
  aninhamento. Falta medir essa cadeia (a medida de 06/12/2026 foi a do `task` aninhado), e a frase da skill está errada.
  Com `aninha pelo Bash: sim`, a skill passa a dizer a peça (texto K); com `não`, diz que a cadeia não fecha e que a
  sessão pesada conduz pelo laço dela (texto K2), a peça fica, e a retirada dela vai ao dono, porque muda o AC-911 já
  entregue. Nos dois ramos a T-1607 roda inteira, e a T-1608 não espera parada.
- **D9. O condutor só chama a etapa e os juízes.** O `DESCE` ganha `"condutor": ("etapa", "juiz-forte", "juiz-medio")`:
  a D14 do 051226-7 vira trava, e o condutor nunca chama executor direto. No OpenCode o `task` dele já é negado.
- **D10. Quem decidiu.** A sessão do dono, em 07/12/2026, a partir do retorno do executor do 051226-2 e do ponto (g) do
  051226-5. O juiz de direção roda quando o plano chegar à frente da fila (regra de 06/12/2026). A D11, a D12 e as
  emendas do texto J respondem aos pontos (1), (2), (3) e (5) e às notas do condutor no fechamento do 051226-7, decididos
  na sessão do dono em 07/12/2026; o ponto (4) é histórico, e o (6) se resolveu em 9f77af9.
- **D11. A verificação que casa consigo é a checagem da D17 do 051226-7, somada.** A regra da D17 fica (`grep` sem `!`
  que lê o próprio plano com padrão sem `^` e sem `[` é erro), e somam-se dois casos do fechamento do 051226-7: o padrão
  que, aplicado à própria linha do item com as flags dele, casa com ela (o `.*` antes do `[` faz casar); e o plano lido
  por `cat <plano> |` ou `< <plano>`, que conta como lido pelo `grep`. Nada que a D17 reprova passa a passar, e a
  mensagem de hoje ganha a classe no fim, `(verificacao-casa-consigo)`.
- **D12. O plano que reprova sozinho sai do `--donos` dizendo a causa.** O AC-930 do 051226-2 fica: o `--donos` não lista
  plano que o validador reprova, e a causa vai ao stderr. Hoje só a conferência conjunta a escreve, e o plano em execução
  que reprova sozinho some em silêncio; a T-1610 escreve a linha dele, no molde da conjunta, sem mudar o stdout. Mantê-lo
  como dono (fail-closed) foi descartado na conferência de 07/12/2026: reverteria o AC-930, e o plano inválido, fora da
  conferência conjunta, barraria a frente de um plano válido que escreve o mesmo arquivo (o caso `plano-invalido-donos`).

## Texto decidido

**C. O catálogo** (`pecas/spec/templates/erros-de-montagem.md`).

- No parágrafo de abertura, "Este catálogo é do kit e não vai aos projetos: a decisão de levá-lo é do dono." vira "O
  catálogo vai aos projetos (`spec/_fontes/erros-de-montagem.md`), e classe nova nasce só no kit: o projeto leva o caso
  `nova` pelo bloco `para o kit:` do `verificar-plano.sh --montagem`, e o dono decide se ele vira classe." E "com checagem
  no validador e teste de regressão" vira "com checagem (caso no validador, teste da suíte ou `juiz`, quando a classe é de
  sentido)".
- As linhas `Checagem:` e `Caso:` das seis classes sem checagem: `verifica-impossivel-no-kit`, `escreve-sem-o-teste`
  (aviso) e `linha-citada-defasada` (aviso) com o caso de mesmo nome em `pecas/scripts/verificar.test.sh`;
  `aposentadoria-faltando` com `aposentadoria-faltando-reprova` em `tests/aposentadoria.test.py`;
  `contrato-diverge-do-ac` e `dependencia-artificial` com `Checagem: juiz` e `Caso:` o corpo do juiz
  (`manutencao/agentes/juiz.md`).
- Duas classes novas, no formato das outras:
  - `verificacao-casa-consigo`: a verificação procura no próprio plano um trecho que a linha dela mesma contém, e passa
    sempre. Checagem: os casos `verificacao-casa-consigo-curinga` e `verificacao-casa-consigo-cat`, somados aos da
    D17 do 051226-7 ("lê o próprio plano"); Caso: `pecas/scripts/verificar.test.sh`. Exemplo: a verificação 5 do AC-1100
    do 051226-4 (`grep -q` sem âncora), ancorada em 9f77af9.
  - `peca-contradiz-ac`: o texto que uma tarefa grava numa peça diz o contrário de um AC entregue, do mesmo plano ou de
    outro. Checagem: juiz. Exemplo: o item "Sessão pesada" da `pecas/spec/SKILL.md` ("não há peça `condutor`" no OpenCode)
    contra o AC-911 do 051226-2; corrigido pela T-1607 do 071226-cada-sinal-ensina-o-plano.

**S. A skill, seção "Erro de montagem"** (`pecas/spec/SKILL.md`).

- No item "A etapa", depois de "pelo `sh spec/_fontes/frentes.sh comunicar`": ", com o texto começando por
  `MONTAGEM <classe>:` (a classe do catálogo, ou `nova`)".
- No item "O laço", "com checagem no validador e teste de regressão" vira "com checagem (caso no validador, teste da suíte
  ou `juiz`) e teste".
- No fim do item "A aprovação": "A `trava-aprovacao` nega a escrita de `status: aprovado` quando há FALHA."
- Dois itens novos, depois de "O laço":
  - "**A contagem.** `sh spec/_fontes/verificar-plano.sh --montagem` conta os casos por plano e por classe: é o número que
    diz se o erro diminui. Classe que se repete ganha checagem antes do próximo plano."
  - "**De volta ao kit.** Caso `nova` é o que o catálogo não tem, e a descrição vai genérica: sem nome de projeto, caminho,
    dado ou chave. O bloco `para o kit:` do `--montagem` lista os abertos; quem leva o caso ao kit (issue no repositório do
    prumo, ou sessão no kit) o fecha com `comunicar --fechado <id> \"levado ao kit\"`. No kit, o dono decide se vira
    classe."

**K. A skill, item "Sessão pesada", com `aninha pelo Bash: sim`** (`pecas/spec/SKILL.md`, seção "Conduzir a fase"). Do trecho "**No runtime que não
aninha**" ao fim do item, o texto passa a: "**No OpenCode**, que não aninha (medida de 06/12/2026, opencode 1.19.5:
`Subagent depth limit reached (1)`; o kit não liga o `subagent_depth`), a peça `condutor` existe e não aninha: a sessão
pesada a chama pelo `task`, um nível só, e ela, com o `task` negado, roda cada etapa numa sessão nova por
`opencode run --agent etapa \"<prompt>\"` no `Bash`. A etapa delega aos executores num nível só. A cadeia pelo `Bash` foi
medida na T-1602 do 071226-cada-sinal-ensina-o-plano."

**K2. A skill, item "Sessão pesada", com `aninha pelo Bash: não`** (o mesmo trecho do K). O texto passa a: "**No
OpenCode**, que não aninha (medida de 06/12/2026, opencode 1.19.5: `Subagent depth limit reached (1)`; o kit não liga o
`subagent_depth`), a peça `condutor` existe, mas a cadeia dela pelo `Bash` não fecha (medida na T-1602 do
071226-cada-sinal-ensina-o-plano): a sessão pesada não a chama, e o condutor é o laço da própria sessão, que roda
`opencode run --agent etapa \"<prompt>\"` pelo `Bash`, uma sessão nova por etapa. A etapa delega aos executores num nível
só, e a sessão pesada, ali, é o próprio laço de `Bash`, que devolve um retorno por fase."

**E. A peça etapa** (`manutencao/agentes/etapa.md`, no passo do erro de montagem): "o texto do comunicado começa por
`MONTAGEM <classe>:`, com a classe do catálogo `spec/_fontes/erros-de-montagem.md`, ou `nova`".

**J. O corpo do juiz** (`manutencao/agentes/juiz.md`).

- Parágrafo novo, antes de `## Retorno`: "Leia o catálogo de erros de montagem (`spec/_fontes/erros-de-montagem.md`; no
  kit, `pecas/spec/templates/erros-de-montagem.md`) e procure no plano as classes com `Checagem: juiz`. Achado sai como
  CORRIGE, com o nome da classe."
- Em `## Retorno`, "até 19 linhas" passa a "até 22 linhas": o formato cheio soma de 20 a 22 (fechamento do 051226-7).
- Depois da linha "`fecha` só sem `BLOQUEIA` e sem `CORRIGE`.": "Na triagem da skill, BLOQUEIA é Crítico, CORRIGE é
  Importante e NOTA é Menor."
- O parágrafo `MONTAGEM:` que o condutor do 051226-7 pôs em `## Retorno` fica como está e passa a texto decidido:
  "Achou erro ou conflito na montagem de plano, frente, grafo ou tarefa: soma, depois do `VEREDITO`, a linha
  `MONTAGEM: <o que> · <arquivo:linha> · <plano e tarefa envolvidos>`, sem contornar (seção "Erro de montagem" da
  skill)." O `tests/montagem.test.py` já o exige.

**X. A documentação** (`docs/DOCUMENTACAO.md`, parágrafo novo na seção 9, logo depois do que começa por "O
`verificar-plano.sh` confere a forma, não o conteúdo."; emenda 4): "O ciclo do sinal: o executor devolve `MONTAGEM:`, a
etapa grava o caso no comunicado com a classe, `verificar-plano.sh --montagem` conta por plano e por classe, e toda
classe do catálogo tem checagem no validador, teste da suíte ou juiz. O catálogo vai aos projetos
(`spec/_fontes/erros-de-montagem.md`), e caso `nova` volta ao kit pelo bloco `para o kit:`. A `trava-aprovacao` nega
`status: aprovado` com FALHA, e o `ligar-no-kit.py` liga os hooks do kit." E, ao fim do parágrafo que traz o trecho "com
o plano, a tarefa e a frente donos": "A lista dos donos (`verificar-plano.sh --donos`) deixa de fora o plano que reprova
sozinho, como o que a conferência conjunta reprova, e os dois dizem a causa no stderr."

**L. O CHANGELOG**, em `## Não lançado`: "- **Cada sinal ensina o plano.** O erro de montagem leva a classe e se conta
(`verificar-plano.sh --montagem`); toda classe do catálogo tem checagem, e o catálogo vai aos projetos com o caminho de
volta. A aprovação com FALHA não se grava (`trava-aprovacao`), o checkout do kit liga os hooks dele, e o `--donos`
diz no stderr o plano que reprova sozinho. (plano 071226)"

**M. O orçamento do pacote** (`docs/DOCUMENTACAO.md`, seção 16B.7, no lugar da frase "O pacote fica perto de 1,4 MB,
abaixo do orçamento de 2 MB."; emenda 4): "O pacote cabe no orçamento de 3 MB, que o `tests/empacotamento.test.sh`
confere; ele cresce a cada versão nova de peça, porque o `historico/` guarda todas."

## Critérios de aceite

#### AC-1600 — O comunicado de montagem leva a classe, e o validador a confere
- Dado um plano com comunicado cujo texto começa por `MONTAGEM <classe>:`
- Então o validador aceita a classe do catálogo ou `nova`, e reprova com FALHA a classe fora do catálogo
- E acha o catálogo ao lado dele (projeto) ou em `pecas/spec/templates/` (kit); sem catálogo sai AVISO e a classe não se confere
- E comunicado sem o prefixo passa como antes

Verificação:
1. `sh pecas/scripts/verificar.test.sh`
2. `for c in montagem-classe-do-catalogo-passa montagem-classe-desconhecida-reprova montagem-sem-catalogo-avisa; do grep -q "$c" pecas/scripts/verificar.test.sh || exit 1; done`
3. `sh pecas/scripts/verificar-plano.sh docs/plans/051226-2-frentes-sem-brecha.md`

#### AC-1601 — A contagem por plano e por classe, e o bloco para o kit
- Dado os planos de `docs/plans` e `spec/features`
- Quando roda `verificar-plano.sh --montagem`
- Então sai uma linha por plano com caso, `montagem <plano> <total> <classe>=<n>...`, na ordem cronológica da data do nome (`301026` antes de `051226`), e uma linha por classe, `classe <classe> <n>`
- E os casos `nova` sem `--fechado` saem no bloco `para o kit:`, um por linha, com o id e o texto
- E sai 0; argumento desconhecido sai 2

Verificação:
1. `for c in montagem-conta-por-plano-e-classe montagem-ordem-cronologica montagem-nova-aberta-vai-ao-kit montagem-nova-fechada-sai; do grep -q "$c" pecas/scripts/verificar.test.sh || exit 1; done`
2. `sh pecas/scripts/verificar-plano.sh --montagem > /dev/null`
3. `sh pecas/scripts/verificar-plano.sh --montagem --nao-existe > /dev/null 2>&1; test $? -eq 2`

#### AC-1602 — O checkout do kit roda com os hooks dele
- Dado um clone do kit com `core.hooksPath` vazio
- Quando roda `python3 manutencao/ligar-no-kit.py`
- Então `git config core.hooksPath` dá `.githooks`
- E com outro valor já gravado o ligar não o troca, e o `--conferir` sai 1 dizendo que a trava de genérico e o rodapé não rodam

Verificação:
1. `python3 tests/ligar-no-kit.test.py`
2. `grep -q hooksPath manutencao/ligar-no-kit.py && grep -q hooksPath tests/ligar-no-kit.test.py`

#### AC-1603 — A cadeia do condutor no OpenCode, medida pelo Bash
- Então o `## Execução` traz a linha `Medida da cadeia pelo Bash (opencode):`, com data, versão, comando, saída e `aninha pelo Bash: sim` ou `não`
- E a cadeia é sessão → `task` condutor → `Bash` `opencode run --agent etapa` → `task` executor, com o nonce lido pelo executor voltando à sessão

Verificação:
1. `grep -q '^Medida da cadeia pelo Bash (opencode): .*aninha pelo Bash: [sn]' docs/plans/071226-cada-sinal-ensina-o-plano.md`
2. `grep -q '^Medida da cadeia pelo Bash (opencode): .*opencode run --agent etapa' docs/plans/071226-cada-sinal-ensina-o-plano.md`

#### AC-1604 — A aprovação com FALHA não se grava
- Dado um plano `proposto` que reprova no validador conjunto
- Quando a escrita passa o cabeçalho a `status: aprovado` (Edit, Write ou MultiEdit no Claude Code; edit, write ou apply_patch no OpenCode)
- Então a escrita é negada, com as linhas FALHA (até 5) e o pedido de levá-las ao dono como `MONTAGEM:`
- E o plano que passa grava normalmente, e escrita que não muda o status não chama o validador
- E a trava vale no projeto (pelo `maquina.json`) e no kit (pelo `pecas/claude/settings.json`)
- E o apply_patch decide sobre o arquivo que o patch deixa, com o status lido como o validador lê: o patch que apaga a
  linha do cabeçalho, ou a leva para baixo de uma citação do corpo com `status: aprovado`, é negado, e o que só cita o
  status no corpo passa; no `Move to`, a origem que não é plano (fora das pastas, ou sem `.md`) conta como plano novo,
  e o plano aprovado que muda de nome entre as pastas passa (emenda 4)
- E a escrita se monta só pela busca exata: no Edit e no MultiEdit, o trecho que não está exato num plano não aprovado é
  negado; no apply_patch, o patch que toca o status e não casa exato, ou que traz trecho sem linha velha ou linha fora
  de trecho, é negado, e o que não toca o status passa sem ser montado, mesmo sem casar (emenda 6)
- E todo nome do `ESCRITA` do plugin está no `APROVACAO`, e o caso reprova se faltar um

Verificação:
1. `python3 pecas/claude/hooks/trava-aprovacao.test.py`
2. `node pecas/opencode/plugins/safety-net.test.mjs`
3. `grep -q trava-aprovacao pecas/claude/settings.json && grep -q trava-aprovacao maquina.json && grep -q trava-aprovacao pecas/opencode/plugins/safety-net.js`
4. `grep -qF 'apply_patch que aprova é negado' pecas/claude/hooks/trava-aprovacao.test.py && grep -qF 'apply_patch que não muda o status passa' pecas/claude/hooks/trava-aprovacao.test.py`
5. `grep -qF 'toda ferramenta de ESCRITA passa pela trava-aprovacao' pecas/opencode/plugins/safety-net.test.mjs && node pecas/opencode/plugins/safety-net.test.mjs`
6. `grep -qF 'apply_patch que aprova com o corpo citando o status na linha - é negado' pecas/claude/hooks/trava-aprovacao.test.py && grep -qF 'apply_patch que só cita o status no corpo passa' pecas/claude/hooks/trava-aprovacao.test.py && python3 pecas/claude/hooks/trava-aprovacao.test.py`
7. `for c in 'apply_patch que aprova plano que passa grava' 'apply_patch que apaga a linha do cabeçalho e promove a citação do corpo é negado' 'apply_patch que leva a linha do cabeçalho para baixo da citação do corpo é negado' 'apply_patch que move de fora das pastas um arquivo já aprovado é negado' 'apply_patch que renomeia um plano aprovado entre as pastas passa' 'apply_patch que renomeia e aprova um plano que passa grava' 'apply_patch que não casa com o plano é negado' 'apply_patch que aprova com o travessão trocado por hífen é negado' 'apply_patch em plano sem bloco plano passa sem chamar o validador' 'apply_patch com @@ texto muda a linha depois do texto' 'apply_patch casa primeiro a linha exata' 'apply_patch com *** End of File muda a linha do fim' 'apply_patch com linha fora de trecho é negado' 'apply_patch que recria por Add um plano aprovado passa'; do grep -qF "$c" pecas/claude/hooks/trava-aprovacao.test.py || exit 1; done && python3 pecas/claude/hooks/trava-aprovacao.test.py`
8. `for c in 'apply_patch que mexe no status com espaço a mais não casa e é negado' 'apply_patch que aprova pelo @@ com espaço no começo é negado' 'apply_patch que move um .txt aprovado das pastas para .md é negado' 'apply_patch que não toca o status e não casa passa' 'apply_patch que mexe no status com trecho só de + é negado' 'edit com trecho fora do exato que toca o status é negado' 'edit exato que corta o status no meio é negado' 'trecho ausente em plano não aprovado é negado'; do grep -qF "$c" pecas/claude/hooks/trava-aprovacao.test.py || exit 1; done && python3 pecas/claude/hooks/trava-aprovacao.test.py`

#### AC-1605 — As classes de referência se checam no validador
- Dado um plano cuja verificação executa um modelo de projeto, arquivo sob `pecas/` com `# TEMPLATE` nas cinco primeiras
  linhas e nome fora de `*.test.*` (depois de `sh`, `bash`, `python3` ou `node`, ou como `./arquivo`)
- Então FALHA `verifica-impossivel-no-kit`
- Dado uma verificação que só lê esse arquivo, com `grep`, `cat` ou `sed`, ou que executa um teste com o cabeçalho
  (`pecas/scripts/verificar.test.sh`) ou um teste que traz `<NOME DO PROJETO>` como dado (`tests/etapa.test.py`)
- Então não sai FALHA `verifica-impossivel-no-kit`
- Dado uma verificação que procura no próprio plano um trecho que a linha dela mesma contém, também com `.*` antes do `[`
  ou pelo `cat <plano> |`
- Então FALHA `verificacao-casa-consigo`, e todo caso que a D17 do 051226-7 reprova segue reprovando
- Dado uma tarefa pendente que cita `arquivo:N` de arquivo que mudou depois do último commit do plano
- Então AVISO `linha-citada-defasada`, pedindo citar o texto; fora do git, não sai

Verificação:
1. `for c in verifica-impossivel-no-kit verifica-impossivel-no-kit-leitura-passa verifica-impossivel-no-kit-teste-passa verificacao-casa-consigo-curinga verificacao-casa-consigo-cat linha-citada-defasada; do grep -q -- "$c" pecas/scripts/verificar.test.sh || exit 1; done`
2. `sh pecas/scripts/verificar.test.sh`
3. `sh pecas/scripts/verificar-plano.sh docs/plans/071226-cada-sinal-ensina-o-plano.md`
4. `test "$(grep -c 'lê o próprio plano' pecas/scripts/verificar.test.sh)" -ge 15`

#### AC-1606 — O escreve sem o teste avisa
- Dado uma tarefa não concluída cujo `escreve` traz um arquivo cujo caminho exato aparece num teste versionado fora de todo
  `escreve` do plano
- Então AVISO `escreve-sem-o-teste`, uma linha por tarefa, com até 3 testes, os que citam menos arquivos do repositório
  primeiro, e o total
- E o teste estreito vem antes do de inventário, que cita quase todo arquivo; a tarefa concluída não avisa, e a em andamento
  avisa (emendas 2 e 3)
- E o teste que só uma tarefa concluída escreve não cobre a tarefa aberta, que sai avisada (emenda 5)

Verificação:
1. `grep -q escreve-sem-o-teste pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
2. `for c in escreve-sem-o-teste-estreito-primeiro escreve-sem-o-teste-concluida-cala escreve-sem-o-teste-em-andamento-avisa; do grep -q -- "$c" pecas/scripts/verificar.test.sh || exit 1; done`
3. `grep -qF 'escreve-sem-o-teste-teste-de-concluida-avisa' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`

#### AC-1607 — Destino entregue que sai do maquina.json está nas aposentadas
- Dado o `maquina.json` da última tag de versão e o de agora
- Então todo destino que estava na tag e saiu está em `aposentadas`, ou o teste falha nomeando o destino; sem tag no clone (CI raso), o teste diz que pulou e sai 0
- E o caso de mutação `aposentadoria-faltando-reprova` tira um destino numa cópia e reprova

Verificação:
1. `python3 tests/aposentadoria.test.py`
2. `grep -q aposentadoria-faltando-reprova tests/aposentadoria.test.py`

#### AC-1608 — A skill diz a peça condutor do OpenCode, e o condutor só chama a etapa e os juízes
- Dado `aninha pelo Bash: sim` na medida da T-1602
- Então o item "Sessão pesada" da `pecas/spec/SKILL.md` traz o texto K, e a frase "não há peça `condutor`" sai
- E o `DESCE` do `trava-pleno` ganha `"condutor": ("etapa", "juiz-forte", "juiz-medio")`
- E o teste barra o condutor chamando o `mecanico` e deixa o condutor chamar a `etapa`
- Dado `aninha pelo Bash: não` na medida da T-1602
- Então o item traz o texto K2 em vez do K, e o resto do critério vale igual

Verificação:
1. `! grep -q 'não há peça .condutor.' pecas/spec/SKILL.md`
2. `grep -qF '"condutor": ("etapa", "juiz-forte", "juiz-medio")' pecas/claude/hooks/trava-pleno.py`
3. `python3 pecas/claude/hooks/trava-pleno.test.py && python3 tests/skill-spec.test.py`
4. `grep -q condutor pecas/claude/hooks/trava-pleno.test.py`
5. `grep -qF 'T-1602 do 071226-cada-sinal-ensina-o-plano' pecas/spec/SKILL.md`

#### AC-1609 — O catálogo cobre toda classe, vai aos projetos e diz o caminho de volta
- Então toda classe do catálogo tem `Checagem:` com um caso de teste, ou `juiz`; nenhuma diz `sem checagem`
- E as classes `verificacao-casa-consigo` e `peca-contradiz-ac` estão no catálogo, com os exemplos do texto C
- E o `maquina.json` leva o catálogo a `spec/_fontes/erros-de-montagem.md`
- E a skill traz o texto S, a peça etapa o texto E e o corpo do juiz o texto J
- E o teste de montagem prende: nenhuma classe sem checagem, e cada caso citado em `Checagem:` existe no arquivo do `Caso:`
- E o corpo do juiz diz o teto de 22 linhas e qual nível da triagem é BLOQUEIA, CORRIGE e NOTA, e mantém a linha `MONTAGEM:`

Verificação:
1. `! grep -q 'sem checagem' pecas/spec/templates/erros-de-montagem.md`
2. `grep -q verificacao-casa-consigo pecas/spec/templates/erros-de-montagem.md && grep -q peca-contradiz-ac pecas/spec/templates/erros-de-montagem.md`
3. `grep -q erros-de-montagem.md maquina.json`
4. `grep -qF 'MONTAGEM <classe>:' pecas/spec/SKILL.md && grep -qF -- '--montagem' pecas/spec/SKILL.md && grep -qF 'MONTAGEM <classe>:' manutencao/agentes/etapa.md`
5. `grep -qF 'Checagem: juiz' manutencao/agentes/juiz.md && python3 manutencao/gerar-agentes.py --verificar`
6. `python3 tests/montagem.test.py && python3 tests/agentes.test.py && python3 tests/manifesto.test.py`
7. `grep -qF 'até 22 linhas' manutencao/agentes/juiz.md && ! grep -qF 'até 19 linhas' manutencao/agentes/juiz.md && grep -qF 'BLOQUEIA é Crítico' manutencao/agentes/juiz.md && grep -qF 'MONTAGEM:' manutencao/agentes/juiz.md`

#### AC-1610 — A documentação e o CHANGELOG
- Então o `docs/DOCUMENTACAO.md` traz o texto X, e o `CHANGELOG.md` uma entrada só, o texto L, em `## Não lançado`
- E o `## Não lançado` é o primeiro título `##` do CHANGELOG, acima do `## v1.5.0` (emenda 4)
- E a frase do orçamento do pacote no `docs/DOCUMENTACAO.md` é o texto M (emenda 4)
- E o `tests/juiz-regra.test.py`, que lê os dois arquivos reais, segue verde (emenda 5b)

Verificação:
1. `grep -qF -- '--montagem' docs/DOCUMENTACAO.md && grep -qF trava-aprovacao docs/DOCUMENTACAO.md`
2. `awk '/^## Não lançado/{p=1;next} /^## v/{p=0} p' CHANGELOG.md | grep -qF -- '--montagem'`
3. `grep -qF 'reprova sozinho' docs/DOCUMENTACAO.md`
4. `awk '/^## /{print; exit}' CHANGELOG.md | grep -qx '## Não lançado'`
5. `grep -qF 'orçamento de 3 MB' docs/DOCUMENTACAO.md && ! grep -qF 'orçamento de 2 MB' docs/DOCUMENTACAO.md`
6. `python3 tests/juiz-regra.test.py`

#### AC-1611 — O plano que reprova sozinho sai do --donos dizendo a causa
- Dado um plano em execução que reprova sozinho
- Então o `--donos` não o lista (AC-930 do 051226-2), e o stdout segue no formato de hoje
- E o stderr traz `fora do --donos: o plano <nome> reprova sozinho; rode o verificar-plano.sh nele para ver a causa`
- Dado um plano que reprova sozinho e não está em execução
- Então o stderr não traz a linha

Verificação:
1. `grep -q donos-reprova-sozinho-avisa pecas/scripts/verificar.test.sh`
2. `sh pecas/scripts/verificar.test.sh`
3. `grep -q 'reprova sozinho' pecas/scripts/verificar-plano.sh`

#### AC-1612 — O pacote cabe no limite novo, com o motivo
- Dado o tarball do `npm pack` do kit
- Então ele cabe em 3 MiB
- E o `tests/empacotamento.test.sh` diz o motivo do limite: o `historico/` guarda os blobs de todo commit, para a base de
  quem adaptou a partir de um clone fora de tag (`manutencao/gerar-historico.py`)

Verificação:
1. `sh tests/empacotamento.test.sh`
2. `grep -qF 'limite=$((3 * 1024 * 1024))' tests/empacotamento.test.sh && grep -qF gerar-historico tests/empacotamento.test.sh`

## Grafo de execução

```plano
limite: 3
devs: 1
depois: 051226-7-os-juizes-do-prumo
justificativa: 11 tarefas; abrem juntas as que escrevem arquivos disjuntos (validador, ligar-no-kit, medida, aposentadoria); as checagens do validador seguem em série porque escrevem o mesmo par de arquivos; o texto do catálogo, da skill, da etapa e do juiz vem por último porque cita os casos que as outras criam

### T-1600 — O validador confere a classe do comunicado de montagem e conta os casos [concluida]
- refs: AC-1600, AC-1601
- depende: -
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh, pecas/scripts/fixtures/montagem/
- possui: comunicado-de-montagem
- le: -
- justificativa_pleno: o prefixo, a leitura do catálogo pelo caminho do validador (kit ou projeto) e a ordem pela data do nome são o contrato que a T-1604 e a T-1608 leem
- contexto: D1, D2 e D4; o formato `- **C-id → destino:**` que o validador já confere e o id `C-<ddmmaa>-<hhmm>-<frente>` do `pecas/scripts/frentes/comunicados.sh`; as pastas `docs/plans` e `spec/features`, como o `pecas/scripts/frentes/prompts.sh` as lê; os prints `FALHA  ` e `AVISO  ` do validador
- prova: os itens do AC-1600 e do AC-1601; a saída do `--montagem` na árvore do kit
- verifica: for a in AC-1600 AC-1601; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-cada-sinal-ensina-o-plano.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/071226-cada-sinal-ensina-o-plano.md
- executor: pleno
- decidir: pergunta: o validador acha o catálogo ao lado dele e, no kit, em `../spec/templates/` | recebe o caminho por variável de ambiente, com o mesmo recuo

### T-1601 — O ligar-no-kit liga os hooks do kit, e o --conferir acusa o desligado [concluida]
- refs: AC-1602
- depende: -
- escreve: manutencao/ligar-no-kit.py, tests/ligar-no-kit.test.py
- possui: -
- le: -
- contexto: D7; o uso e o `--raiz` no docstring do `manutencao/ligar-no-kit.py` (os testes montam numa pasta temporária); os hooks do kit em `.githooks/`: o pre-commit e o commit-msg rodam o `manutencao/verificar-generico.sh`, e o commit-msg roda antes o `pecas/hooks/frente-trailer`
- prova: os itens do AC-1602; o caso do valor diferente, que não troca
- verifica: for a in AC-1602; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-cada-sinal-ensina-o-plano.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/071226-cada-sinal-ensina-o-plano.md
- executor: mecanico
- decidir: -

### T-1602 — A cadeia do condutor no OpenCode, medida pelo Bash [concluida]
- refs: AC-1603
- depende: -
- escreve: docs/plans/071226-cada-sinal-ensina-o-plano.md
- possui: medida-do-condutor-bash
- le: -
- justificativa_pleno: a medida monta um provedor local de mentira, como a de 06/12/2026, e julga se o nonce atravessou a cadeia
- contexto: D8; a medida de 06/12/2026 no `## Execução` do 051226-2 (as duas linhas da cadeia, com o comando e o provedor de mentira); a peça `pecas/opencode/agents/condutor.md` (`mode: subagent`, `task` negado); a cadeia: sessão (`opencode run --agent sessao`) → `task` condutor → `Bash` `opencode run --agent etapa` → `task` executor, que lê com `Read` um nonce aleatório
- prova: a linha da medida no `## Execução`, com data, versão do opencode, comando, saída e o resultado
- verifica: for a in AC-1603; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-cada-sinal-ensina-o-plano.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/071226-cada-sinal-ensina-o-plano.md
- executor: pleno
- decidir: pergunta: o provedor de mentira emite uma sequência fixa de chamadas (`bash` do condutor, `task` da etapa) | lê o prompt de cada nível e responde a chamada seguinte

### T-1603 — A trava da aprovação nos dois runtimes [concluida]
- refs: AC-1604
- depende: T-1601
- motivo_depende: as duas escrevem o `tests/ligar-no-kit.test.py`, que confere os hooks que o `.claude/` do kit recebe
- escreve: pecas/claude/hooks/trava-aprovacao.py, pecas/claude/hooks/trava-aprovacao.test.py, pecas/claude/settings.json, pecas/opencode/plugins/safety-net.js, pecas/opencode/plugins/safety-net.test.mjs, maquina.json, tests/ligar-no-kit.test.py, tests/manifesto.test.py, tests/settings.test.py, tests/instalacao.test.sh, tests/atualizar.test.py
- possui: -
- le: -
- justificativa_pleno: o conteúdo novo se monta de três formas (Edit, Write, MultiEdit), e a conferência conjunta lê os outros planos da pasta: onde o validador roda a cópia é decisão
- contexto: D6; o `aviso-plano.py`, que já roda o validador depois da escrita (o molde da chamada); o par trava e plugin da `trava-frente` (T-917 do 051226-2: o `safety-net.js` chama a trava em Python); as entradas de hook do `pecas/claude/settings.json` e do `maquina.json`; os testes do `escreve` enumeram hooks e entradas do manifesto
- prova: os itens do AC-1604; a negação com as linhas FALHA e o plano que passa gravando
- verifica: for a in AC-1604; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-cada-sinal-ensina-o-plano.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/071226-cada-sinal-ensina-o-plano.md
- executor: pleno
- decidir: trava: onde o validador roda o conteúdo novo (cópia temporária na pasta do plano, para a conferência conjunta, ou outro caminho que o validador aceite)

### T-1604 — O validador checa as classes de referência [concluida]
- refs: AC-1605
- depende: T-1600
- motivo_depende: o mesmo par de arquivos do validador e do teste
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh, pecas/scripts/fixtures/montagem/
- possui: -
- le: -
- justificativa_pleno: somar à checagem da D17 o padrão aplicado à própria linha e o plano lido pelo `cat` num pipe é desenho no awk do validador, e o critério de "mudou depois" pelo git (D3) precisa de caso com commit
- contexto: D3 e D11; a checagem da D17 no `verificar-plano.sh` (a `grep_le_plano` e o erro "lê o próprio plano") e os casos dela no `verificar.test.sh` (os `gp_conf` de "lê o próprio plano"), que seguem reprovando; o exemplo da verificação 5 do AC-1100 do 051226-4 antes da âncora (`git show 9f77af9 -- docs/plans/051226-4-o-contrato-depois-da-aprovacao.md`); os modelos de projeto pelo cabeçalho (`git grep -n '^# TEMPLATE' -- pecas`: os cinco `verificar-*.sh` de `pecas/scripts/`; os três `*.test.*` com o cabeçalho rodam no kit; o `pecas/hooks/commit-msg` tem o cabeçalho na linha 10) e os testes que trazem o marcador como dado (`git grep -l '<NOME DO PROJETO>' -- tests`), pela emenda 1; a leitura das linhas de verificação e do `contexto:` no awk do validador
- prova: os itens do AC-1605; os planos abertos passam sem FALHA nova; cada caso novo reprova com a checagem e passa sem ela (mutação)
- verifica: for a in AC-1605; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-cada-sinal-ensina-o-plano.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/071226-cada-sinal-ensina-o-plano.md
- executor: pleno
- decidir: pergunta: o padrão se aplica à própria linha pelo `grep` do sistema, com as flags do item | pelo `match()` do awk, com o `-F` e o `-i` convertidos

### T-1605 — O validador avisa o escreve sem o teste [concluida]
- refs: AC-1606
- depende: T-1604
- motivo_depende: o mesmo par de arquivos; repete o molde de AVISO e de fixture da T-1604
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh, pecas/scripts/fixtures/montagem/
- possui: -
- le: -
- contexto: D3, a linha `escreve-sem-o-teste`; o molde de AVISO e de fixture que a T-1604 escreveu; os testes são os do `git ls-files` com `*.test.*` ou sob `tests/`; casa o caminho exato do arquivo do `escreve`; uma linha por tarefa, com até 3 testes e o total
- prova: o item do AC-1606; a saída do validador nos planos abertos, com os avisos que saírem
- verifica: for a in AC-1606; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-cada-sinal-ensina-o-plano.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/071226-cada-sinal-ensina-o-plano.md
- executor: mecanico
- decidir: -

### T-1606 — O portão prova a aposentadoria [concluida]
- refs: AC-1607
- depende: -
- escreve: tests/aposentadoria.test.py
- possui: -
- le: -
- justificativa_pleno: achar a última tag de versão e o `maquina.json` dela num clone que pode ser raso é decisão
- contexto: D3, a linha `aposentadoria-faltando`; a chave `aposentadas` do `maquina.json` e a T-927 do 051226-2, que a criou; o `testar.sh` roda todo `*.test.py` versionado ou novo; o CI clona raso
- prova: os itens do AC-1607; o caso de mutação reprova e a árvore de hoje passa
- verifica: for a in AC-1607; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-cada-sinal-ensina-o-plano.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/071226-cada-sinal-ensina-o-plano.md
- executor: pleno
- decidir: pergunta: a última tag sai do `git describe --tags --abbrev=0 --match 'v*'` | da maior versão do `git tag -l 'v*'`, em ordem de versão

### T-1607 — A skill diz a peça condutor do OpenCode, e o condutor entra no DESCE [concluida]
- refs: AC-1608
- depende: T-1602
- motivo_depende: o texto da skill depende da medida da T-1602: o K com `aninha pelo Bash: sim`, o K2 com `não`
- escreve: pecas/spec/SKILL.md, tests/skill-spec.test.py, pecas/claude/hooks/trava-pleno.py, pecas/claude/hooks/trava-pleno.test.py
- possui: -
- le: medida-do-condutor-bash
- contexto: D8, D9 e os textos K e K2; ache o trecho pela frase "No runtime que não aninha", no item "Sessão pesada" da seção "Conduzir a fase"; o `tests/skill-spec.test.py` prende a frase de hoje; o `DESCE` do `trava-pleno.py` e as chaves `juiz-forte` e `juiz-medio` que a T-1505 do 051226-7 gravou; o caso novo no molde dos casos do juiz no `trava-pleno.test.py`. A linha `Medida da cadeia pelo Bash (opencode):` da `## Execução` diz o ramo: `sim` grava o K, `não` grava o K2; o resto da tarefa é igual nos dois
- prova: os itens do AC-1608
- verifica: for a in AC-1608; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-cada-sinal-ensina-o-plano.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/071226-cada-sinal-ensina-o-plano.md
- executor: mecanico
- decidir: -

### T-1608 — O catálogo cobre toda classe, vai aos projetos e diz o caminho de volta [concluida]
- refs: AC-1609
- depende: T-1603, T-1605, T-1606, T-1607
- motivo_depende: o catálogo cita os casos que a T-1604, a T-1605 e a T-1606 criam; o `maquina.json` passa antes pela T-1603, e a `SKILL.md` e o `tests/skill-spec.test.py` pela T-1607
- escreve: pecas/spec/templates/erros-de-montagem.md, pecas/spec/SKILL.md, tests/skill-spec.test.py, manutencao/agentes/etapa.md, pecas/claude/agents/etapa.md, pecas/opencode/agents/etapa.md, manutencao/agentes/juiz.md, pecas/claude/agents/juiz-forte.md, pecas/claude/agents/juiz-medio.md, pecas/opencode/agents/juiz-forte.md, pecas/opencode/agents/juiz-medio.md, maquina.json, tests/montagem.test.py, tests/agentes.test.py, tests/manifesto.test.py, tests/juiz.test.py
- possui: -
- le: comunicado-de-montagem
- contexto: os textos C, S, E e J de `## Texto decidido`; a entrada do `maquina.json` no molde da do `pecas/spec/templates/feature.md` (destino `spec/_fontes/feature.md`); as peças geradas saem do `python3 manutencao/gerar-agentes.py`; o `tests/montagem.test.py` passa a prender que nenhuma classe diz `sem checagem` e que cada caso citado em `Checagem:` existe no arquivo do `Caso:`; o pino `até 19 linhas` de `tests/juiz.test.py` passa a `até 22 linhas`, com o texto J (emenda 2)
- prova: os itens do AC-1609
- verifica: for a in AC-1609; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-cada-sinal-ensina-o-plano.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/071226-cada-sinal-ensina-o-plano.md
- executor: mecanico
- decidir: -

### T-1611 — O apply_patch passa pela trava da aprovação [concluida]
- refs: AC-1604
- depende: T-1603
- motivo_depende: a trava e o plugin que a T-1603 escreveu, no mesmo par de arquivos
- escreve: pecas/claude/hooks/trava-aprovacao.py, pecas/claude/hooks/trava-aprovacao.test.py, pecas/opencode/plugins/safety-net.js, pecas/opencode/plugins/safety-net.test.mjs
- possui: -
- le: -
- contexto: D6 (emenda 2) e os dois itens novos do AC-1604; o `ESCRITA` e o `APROVACAO` do `safety-net.js` e o comentário "Por ultimo, edit e write passam pela trava-aprovacao"; a leitura do `patchText` no `pecas/claude/hooks/safety-net.sh` (o trecho "O apply_patch do opencode traz no texto cada arquivo que cria, edita, apaga ou renomeia"), que dá o caminho de cada arquivo do patch; no apply_patch a trava não monta o conteúdo: lê o status atual do arquivo no disco pela `status()` da própria trava (a primeira linha `>` com `status:`, fora do bloco plano; arquivo novo conta como não aprovado) e olha só as linhas `+` de citação (`>`) com `status:`; nega quando uma delas traz `status: aprovado` e o status atual não é `aprovado`; a linha `-` e a do corpo não contam (emenda 3: a regra das linhas `-` deixava passar o patch com uma linha `-` do corpo citando o status e negava a linha `+` do corpo); o caso de `trava-aprovacao.test.py` que manda um apply_patch vazio; os casos novos se chamam "apply_patch que aprova é negado", "apply_patch que não muda o status passa", "apply_patch que aprova com o corpo citando o status na linha - é negado" e "apply_patch que só cita o status no corpo passa" e, no `safety-net.test.mjs`, "toda ferramenta de ESCRITA passa pela trava-aprovacao"
- prova: os itens do AC-1604; cada caso novo reprova sem a mudança (mutação: o apply_patch fora do `APROVACAO`)
- verifica: for a in AC-1604; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-cada-sinal-ensina-o-plano.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done
- executor: mecanico
- decidir: -

### T-1612 — O aviso escreve-sem-o-teste mostra primeiro o teste estreito [concluida]
- refs: AC-1606
- depende: T-1605, T-1610
- motivo_depende: o aviso que a T-1605 escreveu, no validador que a T-1610 também mexeu
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh, pecas/scripts/fixtures/montagem/
- possui: -
- le: -
- contexto: D3 (emenda 2), a linha `escreve-sem-o-teste`; o `aviso_classe("escreve-sem-o-teste", ...)` do `verificar-plano.sh` e a leitura dos testes do `git ls-files` que a T-1605 escreveu; a conta de cada teste é a de caminhos do `git ls-files` que ele traz, em ordem crescente; só a tarefa não concluída avisa, a em andamento também (emenda 3); o caso real: na T-1608 de antes da emenda 2, o aviso mostrava `bin/prumo.test.mjs`, `tests/atualizar-caracterizacao.test.py` e `tests/atualizar-caracterizacao/base.py` (24 no total) e escondia o `tests/juiz.test.py`, o que quebrava; os casos novos são `escreve-sem-o-teste-estreito-primeiro`, `escreve-sem-o-teste-concluida-cala` e `escreve-sem-o-teste-em-andamento-avisa`
- prova: os itens do AC-1606; cada caso novo reprova sem a mudança (mutação); o aviso sai em menos tarefas dos planos abertos que as 23 de antes
- verifica: for a in AC-1606; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-cada-sinal-ensina-o-plano.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done
- executor: mecanico
- decidir: -

### T-1613 — O limite do pacote sobe a 3 MiB, com o motivo [concluida]
- refs: AC-1612
- depende: -
- escreve: tests/empacotamento.test.sh
- possui: -
- le: -
- contexto: emenda 3; o `limite=$((2 * 1024 * 1024))` e a mensagem "tarball abaixo de 2 MB" de `tests/empacotamento.test.sh` passam a 3 MiB e "3 MB", com um comentário: o `historico/` guarda os blobs de todo commit, para a base de quem adaptou a partir de um clone fora de tag (`manutencao/gerar-historico.py`), e cresce a cada commit de peça; a mudança que o faz parar de crescer é plano próprio; vai primeiro: sem ela o portão segue vermelho e nenhuma tarefa commita
- prova: os itens do AC-1612, com o tamanho medido do tarball no PROVA
- verifica: for a in AC-1612; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-cada-sinal-ensina-o-plano.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done
- executor: mecanico
- decidir: -

### T-1609 — A documentação e o CHANGELOG [concluida]
- refs: AC-1610
- depende: T-1608, T-1610, T-1611, T-1612
- motivo_depende: o texto X descreve o catálogo, a skill e a trava como a T-1608 os deixa, e o `--donos` como a T-1610 o deixa; escrito antes, descreveria o que ainda não existe; e a trava e o aviso como a T-1611 e a T-1612 os deixam
- escreve: docs/DOCUMENTACAO.md, CHANGELOG.md
- possui: -
- le: -
- contexto: os textos X, L e M de `## Texto decidido` (emenda 4); o lugar do X é parágrafo novo logo depois do que começa por "O `verificar-plano.sh` confere a forma, não o conteúdo." (seção 9), o da frase do `--donos` pelo trecho "com o plano, a tarefa e a frente donos", e o do M é a frase "O pacote fica perto de 1,4 MB, abaixo do orçamento de 2 MB." (seção 16B.7); no CHANGELOG, a v1.5.0 já saiu (ef6cab4) e levou o `## Não lançado`: crie o título no topo, acima de `## v1.5.0 (07/12/2026)`, como manda o "Título pendente" de `pecas/spec/templates/convencoes.md`, e ponha nele a entrada L; o `tests/juiz-regra.test.py` lê o CHANGELOG e a DOCUMENTACAO reais, exige neles `juiz-forte`, `juiz-medio`, painel, orçamento e cruzado: a T-1609 só soma, sem mexer na v1.5.0 nem nesses termos
- prova: os itens do AC-1610; uma entrada só no CHANGELOG
- verifica: for a in AC-1610; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-cada-sinal-ensina-o-plano.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/071226-cada-sinal-ensina-o-plano.md
- executor: mecanico
- decidir: -
### T-1610 — O plano que reprova sozinho sai do --donos dizendo a causa [concluida]
- refs: AC-1611
- depende: T-1605
- motivo_depende: o mesmo par de arquivos do validador e do teste
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh
- possui: -
- le: -
- contexto: D12; no laço `modo == "donos"` do `conjunto()` do `verificar-plano.sh`, o plano com `sit[p] == "execucao"` e `val[p] != "sim"` imprime no stderr `fora do --donos: o plano <nome> reprova sozinho; rode o verificar-plano.sh nele para ver a causa`, no molde do `print ... > "/dev/stderr"` da conferência conjunta logo abaixo, e segue fora como hoje; o caso `plano-invalido-donos` do `verificar.test.sh` (AC-930) é o molde do caso novo `donos-reprova-sozinho-avisa`, que confere o stderr e o stdout, e traz também um plano proposto que reprova sozinho, sem linha no stderr
- prova: os itens do AC-1611; o caso `plano-invalido-donos` passa sem mudança; o caso novo falha sem a linha (mutação)
- verifica: for a in AC-1611; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-cada-sinal-ensina-o-plano.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/071226-cada-sinal-ensina-o-plano.md
- executor: mecanico
- decidir: -

### T-1614 — O apply_patch monta o arquivo e decide como o edit [concluida]
- refs: AC-1604
- depende: T-1611
- motivo_depende: o caminho do apply_patch e os casos que a T-1611 escreveu, nos mesmos arquivos
- escreve: pecas/claude/hooks/trava-aprovacao.py, pecas/claude/hooks/trava-aprovacao.test.py, pecas/opencode/plugins/safety-net.test.mjs, pecas/opencode/plugins/safety-net.js
- possui: -
- le: -
- contexto: D6 e AC-1604 (emenda 4). No `trava-aprovacao.py`, o `conferir_patch` deixa a regra das linhas `+>` e monta, para cada arquivo do patch com destino nas `PASTAS`, o texto antigo e o novo, e cai na mesma decisão que o `main` dá ao Edit: antigo `aprovado` passa; novo sem `aprovado` passa; sem bloco plano passa; senão, o validador no espelho do `espelhar`, com o destino como caminho, e a negação com as linhas FALHA. Para a decisão, o antigo é o texto do disco que conta como antes: no Update, o da origem quando ela está nas `PASTAS`, e vazio quando ela está fora, porque o plano chega como novo; no Add, o do destino, se existe. O novo é, no Add, o das linhas `+`; no Update, com ou sem `Move to`, o texto da origem no disco com cada trecho aplicado. Delete passa. Cada trecho se aplica como no apply_patch do OpenCode: `@@ texto` leva o cursor à linha seguinte à primeira que casa com o texto, pelas duas passadas abaixo; as linhas velhas (prefixo espaço ou `-`) se procuram em bloco a partir do cursor, em duas passadas (exata; e, se nenhuma posição casa exata, sem espaço nas pontas e com travessões, aspas curvas e espaços unicode trocados pelos ASCII), e dão lugar às novas (espaço ou `+`); `*** End of File` procura o bloco no fim primeiro; trecho sem linha velha soma no fim. Trecho que não casa, em arquivo das `PASTAS`, nega: "trava-aprovacao: o apply_patch não casa com <arquivo>, e a trava não calcula o status. Refaça o patch sobre o texto atual." Linha fora de trecho, em arquivo das `PASTAS`, também nega. Os casos que existem ficam com o nome e o sentido, com o patch refeito para casar com o plano do caso, e o "apply_patch que aprova é negado" passa a conferir as linhas FALHA. No `safety-net.test.mjs`, os dois casos da T-1611 (o que aprova e o que não muda o status) montam no disco o plano, com bloco plano e o texto que o patch traz de contexto: o que aprova, num plano que reprova (`plano("")` gravado antes do patch), espera BLOQUEIA com `FALHA  p.md` e `MONTAGEM:`, como os casos de edit e write, no lugar de "pelo edit ou pelo write", e o que não muda o status espera PASSA. Cada regra deste contexto tem um caso que reprova sem ela. Casos novos: "apply_patch que aprova plano que passa grava"; "apply_patch que apaga a linha do cabeçalho e promove a citação do corpo é negado" e "apply_patch que leva a linha do cabeçalho para baixo da citação do corpo é negado", os dois num plano que reprova, com a linha `> o modelo diz status: aprovado` no corpo, fora do bloco; "apply_patch que move de fora das pastas um arquivo já aprovado é negado" (de `docs/q.md` para `docs/plans/q.md`), com um patch só de linhas `+`, para chegar ao validador e não ao "não casa"; "apply_patch que renomeia um plano aprovado entre as pastas passa"; "apply_patch que renomeia e aprova um plano que passa grava"; "apply_patch que não casa com o plano é negado", com um patch que não aprova; e "apply_patch com o travessão trocado por hífen casa": um plano que passa, com travessão numa linha que o patch traz de contexto com hífen, aprovado pelo patch, grava; e mais sete, cada um num plano que reprova, menos o do Add: "apply_patch em plano sem bloco plano passa sem chamar o validador"; "apply_patch com @@ texto muda a linha depois do texto", com a linha do cabeçalho repetida no corpo, fora do bloco, depois da linha que o `@@` cita, e o patch passando a repetida a `aprovado`: passa; "apply_patch casa primeiro a linha exata", com travessão na linha do cabeçalho e a mesma linha com hífen no corpo, e o patch, com hífen, passando a do corpo a `aprovado`: passa; "apply_patch com *** End of File muda a linha do fim", com a linha do cabeçalho repetida como última linha do arquivo e o patch com `*** End of File` passando-a a `aprovado`: passa; "apply_patch com trecho só de linhas + soma no fim", com `+> status: aprovado` sozinho no trecho: passa, porque a linha do cabeçalho segue primeiro; "apply_patch com linha fora de trecho é negado"; e "apply_patch que recria por Add um plano aprovado passa", num plano aprovado no disco. A docstring do `trava-aprovacao.py` e o comentário do `safety-net.js` que dizem que a trava nega o apply_patch que aprova sem montar o conteúdo passam a dizer que ela monta o arquivo que o patch deixa e decide como no edit
- prova: os itens do AC-1604; cada caso novo, menos o da renomeação de plano aprovado e o do Add sobre plano aprovado, reprova com o `conferir_patch` da T-1611 de volta; e cada regra do contexto reprova o seu caso quando sai: o do travessão sem a segunda passada; o da linha exata com a segunda passada primeiro; o do `@@` sem o cursor; o do `*** End of File` sem a busca no fim; o do trecho só de `+` com a soma no começo; o da linha fora de trecho sem a negação; o do Add sobre plano aprovado com o antigo vazio; o do plano sem bloco com o validador chamado; e o do `Move to` de fora com o texto vazio como base
- verifica: for a in AC-1604; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-cada-sinal-ensina-o-plano.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done
- executor: mecanico
- decidir: -

### T-1615 — O aviso escreve-sem-o-teste conta só o escreve das tarefas abertas [concluida]
- refs: AC-1606
- depende: T-1612
- motivo_depende: o aviso que a T-1612 deixou, nos mesmos arquivos do validador
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh, pecas/scripts/fixtures/montagem/
- possui: -
- le: -
- contexto: emenda 5 e o item novo do AC-1606. No aviso `escreve-sem-o-teste` do `verificar-plano.sh`, o teste conta como coberto só quando está no `escreve` de uma tarefa aberta (não `[concluida]`) do plano; o teste que só uma tarefa concluída escreve deixa a tarefa aberta avisada (C-071226-2254: a T-1614 não teve aviso do `pecas/opencode/plugins/safety-net.test.mjs`, que só a T-1611, concluída, escreve). Caso novo `escreve-sem-o-teste-teste-de-concluida-avisa`. Se algum caso que existe espera silêncio com o teste no `escreve` de tarefa concluída, ele passa a esperar o aviso; o juiz da emenda 5 não achou nenhum em `verificar.test.sh` nem nos fixtures de `montagem/`, e então nenhum caso muda; diga no retorno o que achou; a mensagem do aviso, que diz teste fora de todo escreve do plano, passa a dizer fora do escreve das tarefas abertas
- prova: os itens do AC-1606; o caso novo reprova sem a mudança
- verifica: for a in AC-1606; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-cada-sinal-ensina-o-plano.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done
- executor: mecanico
- decidir: -

### T-1616 — A trava monta só pela busca exata o que toca o status [concluida]
- refs: AC-1604
- depende: T-1614
- motivo_depende: o apply_patch e os casos que a T-1614 deixou, nos mesmos arquivos
- escreve: pecas/claude/hooks/trava-aprovacao.py, pecas/claude/hooks/trava-aprovacao.test.py, pecas/opencode/plugins/safety-net.test.mjs
- possui: -
- le: -
- contexto: D6 e AC-1604 (emenda 6, revista pelo juiz da emenda). No `trava-aprovacao.py`, a origem conta como plano de antes só quando é plano, nas `PASTAS` e terminada em `.md`, o mesmo teste do destino; a base segue o texto da origem no disco (emenda 5b). No Edit, no MultiEdit e no Write, o `montar()` roda sempre, como hoje; quando ele devolve None num plano que não está aprovado, nega com a mensagem de hoje ("não está exato"), qualquer que seja o trecho, porque o trecho é parte de linha e pode cortar o `status:` (`atus: proposto`). No apply_patch, o patch toca o status quando algum trecho (as linhas de espaço, `-` e `+` e o texto do `@@`) traz `status:` ou cerca (linha que, sem espaço nas pontas, começa por ```), quando traz linha fora de trecho, ou quando o texto da origem traz `status: aprovado` e ela não conta como plano de antes; o que não toca passa sem ser montado, mesmo sem casar. O que toca se monta só pela busca exata: o texto do `@@` é o que vem depois de `@@ `, sem tirar espaço (`@@` sozinho é sem texto), e casa a linha inteira, exata; cada bloco velho casa exato a partir do cursor (com `*** End of File`, no fim primeiro); o trecho que não casa exato, o trecho sem linha velha e a linha fora de trecho negam com a mensagem da T-1614 ("o apply_patch não casa com <arquivo>, e a trava não calcula o status. Refaça o patch sobre o texto atual."). Saem a passada normalizada, o `TROCAS_ASCII`, o `PASSADAS` e a soma no fim, e a docstring passa a dizer a regra nova. Os casos que existem ficam com o nome e o sentido, menos estes: o "apply_patch que move de fora das pastas um arquivo já aprovado é negado" ganha um trecho com linha velha exata (`-#### AC-001 — A` / `+#### AC-001 — B`), para chegar ao validador; o "apply_patch que não casa com o plano é negado" passa a trazer linha de status no trecho; o caso da soma no fim sai; o "trecho ausente sem aprovação passa, e a ferramenta é que reclama" vira "trecho ausente em plano não aprovado é negado"; e o "apply_patch com o travessão trocado por hífen casa" vira "apply_patch que aprova com o travessão trocado por hífen é negado". Casos novos: "apply_patch que mexe no status com espaço a mais não casa e é negado" (num plano que reprova, `  > status: proposto` recuada antes do cabeçalho, `> o modelo diz status: aprovado` no corpo, e o patch `@@` com `-> status: proposto ` de espaço no fim); "apply_patch que aprova pelo @@ com espaço no começo é negado" (num plano que reprova, `  marcador` antes do cabeçalho e `marcador` antes de uma segunda `> status: proposto`; o patch `@@   marcador`, `-> status: proposto`, `+> status: aprovado`); "apply_patch que move um .txt aprovado das pastas para .md é negado" (com um trecho que casa exato no `.txt`, para chegar ao validador); "apply_patch que não toca o status e não casa passa"; "apply_patch que mexe no status com trecho só de + é negado"; "edit com trecho fora do exato que toca o status é negado" (o trecho é a linha do cabeçalho com um espaço a mais, e o novo é vazio); e "edit exato que corta o status no meio é negado" (`atus: proposto` → `atus: aprovado`, num plano que reprova). Se um caso do `safety-net.test.mjs` passar a falhar, ajuste o patch dele e diga qual
- prova: os itens do AC-1604; cada caso novo reprova sem a regra que guarda: o do espaço a mais e o do travessão com a passada normalizada de volta; o do `@@` com espaço com o `.strip()` de volta no texto do `@@`; o do `.txt` sem o `.md` no teste da origem; o que não toca e não casa com a negação de todo trecho que não casa; o do trecho só de + com a soma no fim; o do edit fora do exato e o do trecho ausente com a regra de hoje (`"aprovado" in novo`); e o do edit exato que corta o status com o `montar()` pulado quando o trecho não traz `status:`
- verifica: for a in AC-1604; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-cada-sinal-ensina-o-plano.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done
- executor: mecanico
- decidir: -
```

## Conferência

Painel: na frente da fila, 1 juiz de `direção`, sem conferir linha de código (regra de 06/12/2026); o `painel:` do
validador (coerência e execução, trava e segurança) roda na execução.
direção · sonnet (juiz-medio; autor opus) · 1 BLOQUEIA, 3 CORRIGE, 2 NOTA (VEREDITO: não fecha)
Aceitos: o BLOQUEIA (a D12 revertia o AC-930 sem dizer: a D12 mantém o AC-930 e só soma a causa no stderr, e a T-1610
vai ao `mecanico`); o CORRIGE do ramo `não` da T-1607 (texto K2; a T-1608 não espera parada); o CORRIGE do "chama"
(executar, com o caso de leitura que passa no AC-1605); o CORRIGE da concisão (Fora de escopo, com a proposta ao dono); a
NOTA da ordem `DDMMAA` (caso cronológico no AC-1601).
Rebatidos: a NOTA do `-ge 15`, que é a guarda da cláusula "segue reprovando" do AC-1605; os casos novos se provam nos
itens 1 e 2. Dispensado pelo juiz: "etapa 1 com 4 (limite 3)".
Ao dono: a concisão do plano, em plano próprio (decidido em 07/12/2026: depois do 051226-6); a aprovação (aprovado em
07/12/2026).
Fechamento: sonnet (juiz-medio) · fecha, com 2 NOTA aceitas (o ramo fora de execução no contexto da T-1610; a frase do
`--donos` no texto X com o antecedente dela).

Painel: execução, antes da etapa 1 (07/12/2026): `painel: 2 juízes · coerência e execução (T-1600, T-1602, T-1603,
T-1604, T-1606) · trava e segurança (T-1600, T-1603, T-1604, T-1605, T-1607, T-1610)`. O juiz rodou por
`claude -p --agent juiz-medio`: a sessão abriu antes do `ligar-no-kit.py` e o `Agent` não conhecia a peça.
coerência e execução · sonnet (juiz-medio; autor opus) · 0 BLOQUEIA, 2 CORRIGE, 3 NOTA (VEREDITO: não fecha)
Aceitos, como nota de execução, sem editar tarefa nem critério: o CORRIGE do validador nos dois layouts (a D6 já diz
as duas pastas; a trava acha o validador no kit e no projeto, e o teste cobre o kit).
Rebatidos: o CORRIGE do `@<sha>` (o "texto" da D1 é o argumento do `comunicar`, que grava `@$SHA $texto` em
`pecas/scripts/frentes/comunicados.sh`, e o validador reprova a entrada sem `@<sha>`: fixture escrita sem ele não
passa; o `mesmo caso:` não abre caso novo pela seção "Comunicados entre frentes" da skill); a NOTA da D2 (o caminho é
o do projeto instalado). Notas sem ação: as verificações do AC-1603 conferem a forma da linha; quem prova a T-1606 é o
caso de mutação.
LIMITE do juiz: não rodou o validador; a sessão o rodou antes da etapa 1 (saiu 0, `plano ok`).
Ao dono: somar ao `contexto:` da T-1600 e da T-1603 o que os dois CORRIGE dizem, se quiser o plano completo.

**Emenda 1, decisão do dono em 07/12/2026 (MONTAGEM da T-1604, comunicado C-071226-1732).** O critério da
`verifica-impossivel-no-kit` errava nos dois sentidos, e o levantamento no `acb543b` confirmou. Nenhum dos cinco modelos
(`verificar-comentarios`, `-documentacao`, `-entrega`, `-inventario` e `-template`, em `pecas/scripts/`) traz
`<NOME DO PROJETO>`: as lacunas deles são outras (`pecas/scripts/verificar-template.sh:34`). Seis testes e o
`manutencao/avaliacao/sintetico/montar.sh` trazem o marcador como dado e rodam no kit (`tests/etapa.test.py:244`, que o
051226-4, o 051226-6 e o 071226-2 executam). O critério passa a ser o cabeçalho: arquivo sob `pecas/`, com `# TEMPLATE`
nas cinco primeiras linhas e nome fora de `*.test.*`. Ele pega os cinco modelos (cabeçalho na linha 2 ou 4) e poupa os três
`*.test.*` com o cabeçalho, que rodam no kit (`pecas/scripts/verificar.test.sh:4`), o `pecas/hooks/commit-msg` (cabeçalho
na linha 10, sem lacuna) e o projeto instalado, que não tem `pecas/`. O único plano aberto que executa um modelo é o
051226-6 (`sh pecas/scripts/verificar-documentacao.sh`, que sai 1 no kit), e a verificação dele saiu na mesma emenda.
Dispensado, com o motivo: o levantamento disse que o critério novo reprovaria o `verificar-plano.sh`, mas ele não tem o
cabeçalho, e o critério exige as três condições. Sem juiz à parte: a troca é de critério, com prova nos dois sentidos, e o
juiz de trava julga o diff da T-1604 pelo painel. O executor perguntou se podia aplicar a emenda como decisão do dono:
a emenda é do dono, e a regra da parada (prova ao dono, num prompt pronto, sem proposta) vai ao 071226-2. O MONTAGEM
nova vira a classe `criterio-sem-inventario` do catálogo, de sentido (`juiz`), pelo 071226-2 (D10).

Painel: trava e segurança, depois da última tarefa de trava (07/12/2026), sobre `git show 0e61e8f d5f2e30 9151c4a
f489737 89711ca 54716f4` (T-1600, T-1603, T-1607, T-1604, T-1605, T-1610).
trava e segurança · opus (juiz-forte; autores sonnet e haiku) · 0 BLOQUEIA, 1 CORRIGE, 2 NOTA (VEREDITO: não fecha)
Ao dono: o CORRIGE do `apply_patch` no OpenCode, lacuna da D6 e não do diff (C-071226-1944). A correção que o juiz
propõe: somar o `apply_patch` (patchText) à D6 e ao AC-1604 e montar o conteúdo novo a partir do patch, como a
`trava-frente` já lê.
Notas: Write de plano sem bloco `plano` com `status: aprovado` passa pela trava (segue a definição de plano do
validador, não escrita na docstring nem na D6); o `.claude/` desta máquina só ganha a trava ao rodar de novo o
`manutencao/ligar-no-kit.py`.

**Emenda 2, decisão do dono em 07/12/2026 (parada na T-1608: comunicados C-071226-1941 e C-071226-1944).**
- **O teste do juiz (C-071226-1941, `escreve-sem-o-teste`).** O texto J e o item 7 do AC-1609 levam o teto do
  `manutencao/agentes/juiz.md` a "até 22 linhas", e o `tests/juiz.test.py:106` prende "até 19 linhas"; o `escreve` da
  T-1608 não o tinha, e o `sh testar.sh` com o diff dela deu 82 verdes e só esse vermelho. O teste entra no `escreve` da
  T-1608.
- **O aviso que devia ter pegado.** O `escreve-sem-o-teste` da T-1605 disparou na T-1608, mas mostrou 3 de 24 testes, os de
  inventário (`bin/prumo.test.mjs`, `tests/atualizar-caracterizacao.test.py` e `base.py`), e escondeu o `tests/juiz.test.py`;
  disparou também em tarefa concluída (T-1600, T-1603) e em 23 tarefas dos planos abertos. Ruído assim ensina a ignorar o
  aviso. A T-1612 o estreita: só a tarefa pendente avisa, e o teste que cita menos arquivos do repositório vem primeiro.
- **O apply_patch (C-071226-1944, juiz de trava, CORRIGE).** O `ESCRITA` do `safety-net.js:53` tem o apply_patch, e o
  `APROVACAO` da `:56`, só o edit e o write: pelo apply_patch, o plano passa a `status: aprovado` sem o validador. O erro é
  da D6, que listou as portas pela metade. Aceito, com outra correção: o juiz propôs montar o conteúdo novo a partir do
  patch; o dono escolhe negar a aprovação pelo apply_patch, com o pedido de aprovar pelo edit ou pelo write. Aprovar é ato
  raro e deliberado, o edit e o write seguem, e a trava não ganha um aplicador de patch. Um caso prende que todo nome do
  `ESCRITA` está no `APROVACAO` (T-1611). A classe nova, `trava-com-porta-aberta`, vai ao catálogo pelo 071226-2 (D10),
  com esse caso como checagem.

Painel: emenda 2, trava e segurança sobre o diff ainda não commitado da T-1611 e da T-1612 (07/12/2026).
trava e segurança · opus (juiz-forte; autores sonnet e haiku) · 1 BLOQUEIA, 1 CORRIGE, 1 NOTA (VEREDITO: não fecha)
Aceitos: o BLOQUEIA (patch com `-> status: proposto` / `+> status: aprovado` e uma linha `-` do corpo que cita
`status: aprovado` sai 0) e o CORRIGE (linha `+` do corpo que cita o status é negada). O código segue o `contexto:`
da T-1611: o erro é do plano e vai ao dono. Correção que o juiz propõe: olhar só a linha `>` do cabeçalho contra o
status atual do arquivo, com um caso de texto no corpo. Fechamento: depois da correção.
Nota: a tarefa `em-andamento` também deixa de avisar o `escreve-sem-o-teste` (a D3 e o AC-1606 dizem "pendente").

**Emenda 3, decisão do dono em 07/12/2026 (parada com T-1608, T-1611 e T-1612 prontas: C-071226-2026 e C-071226-2030).**
- **O pacote (C-071226-2026).** O `tests/empacotamento.test.sh` reprova o tarball de 2134944 bytes contra o limite de
  2 MiB, nas 3 células desde o 8242d85. O `historico/` guarda os blobs de todo commit, por desenho: quem adaptou a partir
  de um clone fora de tag precisa da base dele no pacote (`manutencao/gerar-historico.py:7-9`), e o clone é porta
  documentada (`docs/DOCUMENTACAO.md:202`). Só as tags dariam 1942451 bytes, mas cortariam essa base, e o dono não aceita
  a perda. Nenhuma decisão fixa os 2 MiB, que nasceram no teste (b8087bd). O limite sobe a 3 MiB, com o motivo no teste
  (T-1613, primeiro, porque sem ela nenhuma tarefa commita). Fazer o histórico parar de crescer a cada commit, sem perder
  base, vira plano próprio, medido antes e depois, na fila depois do 051226-6.
- **A linha do cabeçalho (C-071226-2030, juiz de trava, BLOQUEIA).** A regra das linhas `-` da emenda 2 era do dono e
  tinha furo: o patch que troca `> status: proposto` por `> status: aprovado` e apaga uma linha do corpo que cita
  `status: aprovado` saía 0; e negava a linha `+` do corpo que só cita o status. Aceito como o juiz propôs: a trava olha só
  as linhas `+` de citação com `status:`, contra o status atual do arquivo, lido pela `status()` dela. O juiz de
  fechamento confere a correção.
- **A tarefa em andamento (NOTA do juiz).** A T-1612 calou o aviso da tarefa em andamento junto da concluída. Avisa toda
  tarefa não concluída.

Painel: fechamento da emenda 3, sobre `git show 9b4350d 370554f` (07/12/2026): só a correção da trava no
apply_patch, o BLOQUEIA da emenda 2 e o item da NOTA, orçamento 6.
trava e segurança · opus (juiz-forte; autores sonnet e haiku) · 0 BLOQUEIA, 2 CORRIGE, 1 NOTA (VEREDITO: não fecha)
O que fecha: o BLOQUEIA da emenda 2 (o patch que troca a linha do cabeçalho com uma linha `-` do corpo é negado), o
CORRIGE dela (a linha `+` do corpo passa) e o item da NOTA (só a tarefa concluída cala o `escreve-sem-o-teste`, com
caso para a em andamento).
Aceitos, os dois conferidos no código (`conferir_patch` e `ja_aprovado_no_disco`, em
`pecas/claude/hooks/trava-aprovacao.py`) e sem correção, porque o fechamento que não fecha vai ao dono, sem segunda
rodada:
- CORRIGE 1, lacuna do contrato (comunicado `MONTAGEM contrato-diverge-do-ac` abaixo): o apply_patch que só apaga a
  linha do cabeçalho promove a primeira citação `>` do corpo com `status: aprovado` e sai 0. Caso latente: nenhum plano
  de `docs/plans` tem essa citação hoje. O juiz propõe negar também a linha `->` com `status:` que fica sem uma `+>` de
  outro valor, salvo disco já aprovado, com caso no `trava-aprovacao.test.py`.
- CORRIGE 2, no código da T-1611 (o `*** Move to:`, que o plano não cobre): a origem fora de `docs/plans` e de
  `spec/features` com `status: aprovado` conta como já aprovada, e o plano movido para a pasta sai 0 sem o validador. O
  juiz propõe contar a origem só quando ela está numa das PASTAS, com o caso "move de fora das pastas já aprovado é
  negado".
Rebatidos: nenhum. Nota: o `Move to` sem linha `+>` sai 0, como um `mv` no Bash, fora do alcance declarado da trava.
Fechamento: opus (juiz-forte) · não fecha
Ao dono: os dois CORRIGE.

### Emenda 4 em 07/12/2026: a parada na T-1609 (C-071226-2113) e o juiz de fechamento da trava (C-071226-2102)

1. **O lugar do texto X.** A seção que o X citava não existe: `grep -ci montagem docs/DOCUMENTACAO.md` dá 0, erro de
  redação do dono. O X vai como parágrafo novo depois do que começa por "O `verificar-plano.sh` confere a forma, não o
  conteúdo." (seção 9), onde o documento diz o que o validador não pega.
2. **O `## Não lançado`.** A v1.5.0 saiu no ef6cab4 e levou o título. O "Título pendente" de
  `pecas/spec/templates/convencoes.md` o põe no topo enquanto a versão não sai: a T-1609 o cria acima de `## v1.5.0`, e
  o AC-1610 ganha a verificação 4.
3. **O orçamento do pacote.** A T-1613 subiu o limite a 3 MiB, e a seção 16B.7 do `docs/DOCUMENTACAO.md` segue em "perto
  de 1,4 MB, abaixo do orçamento de 2 MB": a emenda 3 trocou o valor sem procurar quem o cita. Texto M e verificação 5
  do AC-1610.
4. **A trava do apply_patch.** O juiz de fechamento achou duas portas na regra das linhas `+>` da emenda 3: o patch que
  apaga a linha do cabeçalho e deixa em primeiro uma citação do corpo com `status: aprovado` (CORRIGE 1), e o `Move to`
  de origem aprovada fora das pastas, em que a linha do cabeçalho nem está no patch (CORRIGE 2). As propostas dele
  remendam a regra por linha, e uma terceira porta fica: o patch que leva a linha do cabeçalho para baixo da citação do
  corpo traz uma `+>` de outro valor e passa, porque a `status()` lê a primeira linha `>` com `status:` do arquivo e a
  condição do `conferir_patch` só vê as linhas do patch. Decisão: o apply_patch monta o arquivo que o patch deixa e
  decide como o edit, com o validador (T-1614). Sai a negação de toda aprovação pelo apply_patch, que só se justificava
  sem o arquivo montado e barrava a aprovação de um plano que passa.
5. **O `Move to` na D6 e no AC-1604** (ponto 3 da parada). A T-1611 decidiu conferir origem e destino sem o plano
  prever, e o CORRIGE 2 nasce daí. Agora o status de antes é o da origem só quando ela está numa pasta de plano.
6. **As classes.** O ponto 4 é do `criterio-sem-inventario` e do `trava-com-porta-aberta` (D10 do 071226-2). Os pontos 1
  a 3 pedem as classes `ancora-ausente` (o contexto manda achar o lugar por palavra, trecho ou título que o arquivo não
  tem na vez da tarefa) e `valor-sem-as-citacoes` (o plano troca um valor sem pôr no `escreve` quem o cita), e a frase
  "depois do lançamento, a primeira entrada recria o título no topo" no "Título pendente". Vão ao 071226-2 no fechamento
  deste plano, com os outros pontos ao dono da `## Execução`.
7. A emenda 1 contava cinco modelos; são sete, com `pecas/ci/release-github.yml` e `release-gitlab.yml` (C-071226-1831).

### Emenda 5 em 08/12/2026: a parada na T-1614 (C-071226-2254 e C-071226-2254b)

1. **O teste do plugin.** Os casos da T-1611 em `pecas/opencode/plugins/safety-net.test.mjs` esperam a negação sem
   montar o conteúdo, e a emenda 4 deixou o arquivo fora do `escreve` da T-1614: erro do dono. Com o diff da T-1614, o
   teste sai 1, com 2 falhas. O arquivo entra no `escreve` da T-1614, com os dois casos refeitos.
2. **O aviso que não saiu.** O `escreve-sem-o-teste` conta como coberto o teste que está no `escreve` de uma tarefa
   concluída, e por isso não avisou a T-1614. A T-1615 faz o aviso contar só o `escreve` das tarefas abertas.
3. **A mutação que não reprova.** A T-1614 mandava o espelho deixar de fora a origem do `Move to`, e o caso da
   renomeação que aprova passa com a origem dentro: a conferência conjunta reprova só o plano proposto (a D1 no
   `verificar-plano.sh`; prova no C-071226-2254b), e a origem aprovada já passa sem o validador. Pela medida do
   executor, os 74 casos passam com a mutação. A exigência sai do contexto e do prova. O caso fica, porque reprova com o
   `conferir_patch` da T-1611.
4. **O que a T-1614 decidiu sem o plano.** O `@@ texto` casa pelas quatro passadas, como as linhas velhas; a linha fora
   de trecho nega; e os patches de quatro casos que já existiam passam a casar com o plano do caso, com o mesmo nome e
   sentido. As três decisões ficam e entram no contexto.
5. **As classes.** O ponto 1 é do `escreve-sem-o-teste`, com a checagem corrigida pelo ponto 2. O ponto 3 pede uma
   classe nova, `mutacao-que-nao-reprova` (o prova pede uma mutação cuja regra nenhum caso exige), que vai ao 071226-2
   no fechamento, com as do ponto 6 da emenda 4.
6. **O juiz da emenda.** A emenda que mexe em trava passou por um juiz antes de ir à execução, e ele aprovou com três
   notas, todas acolhidas. O caso do plugin que aprova confere `FALHA  p.md` e `MONTAGEM:`, porque a palavra
   `trava-aprovacao` não distingue o código novo do da T-1611. A docstring do `trava-aprovacao.py` e o comentário do
   `safety-net.js`, que descrevem a negação sem montar o conteúdo, se reescrevem, e o `safety-net.js` entra no `escreve`
   da T-1614. A T-1615 admite que nenhum caso espere o silêncio. Os AVISO `escreve-sem-o-teste` da T-1609 e da T-1615
   vêm de testes que só listam o caminho do arquivo (`tests/atualizar-caracterizacao.test.py:163`, por exemplo): ruído
   do aviso, que vai ao fechamento. A regra do juiz na emenda vai ao 071226-2 no fechamento, com as classes.

### Emenda 5b em 08/12/2026: o segundo juiz da emenda 5

Dois juízes leram a emenda 5. O primeiro aprovou com três notas, acolhidas no item 6 dela. O segundo pediu duas
correções:

1. **A base do `Move to` de fora das pastas.** Os trechos se aplicavam sobre o texto vazio, e não sobre o arquivo que o
   patch move. Com `docs/q.md` aprovado e vermelho e um patch só de linhas `+` para `docs/plans/q.md`, o novo saía sem
   status e passava, e o arquivo gravado era aprovado e vermelho. A base passa a ser sempre o texto da origem no disco;
   só o status de antes fica vazio. O caso do `Move to` de fora traz um patch só de linhas `+`, para chegar ao validador.
2. **Regras sem caso** (a `mutacao-que-nao-reprova` da emenda 5). Não tinham caso que reprovasse sem elas: o `@@ texto`,
   a linha fora de trecho, as passadas, o `*** End of File`, o trecho só de `+`, o Add sobre plano aprovado e o plano sem
   bloco. Cada uma ganha o seu caso. As passadas viram duas, a exata e a normalizada: as do meio só mudavam onde o bloco
   casa, e nenhum caso as distinguia. O bloco velho que termina em linha vazia sai do contexto: sem a nova busca, ele
   não casa e é negado.

E duas notas, acolhidas: a mensagem do aviso depois da T-1615 ("fora do escreve das tarefas abertas"); e o
`tests/juiz-regra.test.py`, que lê o CHANGELOG e a DOCUMENTACAO reais, entra no AC-1610 (verificação nova).

### Juiz de trava da T-1614 em 08/12/2026

Painel: 2 juízes · coerência e execução (T-1600, T-1602, T-1603, T-1604, T-1606) · trava e segurança (T-1600, T-1603,
T-1604, T-1605, T-1607, T-1611, T-1612, T-1610, T-1614, T-1615).
trava e segurança · opus · 2 BLOQUEIA, 0 CORRIGE, 0 NOTA · diff 4676321..0bbe8d7 em pecas/ · não fecha
Aceitos: os 2 BLOQUEIA. As duas passadas deixam o patch aprovar plano vermelho (C-081226-0922-071226-cada-sinal-ensina-o-plano);
a origem não .md de dentro da pasta passa como antigo aprovado (C-081226-0922-071226-cada-sinal-ensina-o-planob). Sem
correção no código: o plano manda o comportamento.
Rebatidos: nenhum. Dispensado: dois `Update File` do mesmo plano no mesmo patch, cada um julgado sobre o disco, sem
prova de como o OpenCode aplica as seções.
LIMITE: o código do apply_patch do OpenCode não está na máquina (a ordem das passadas vem do ee6036e e da emenda 5,
:784), e o juiz não rodou a reprova de cada caso novo com o `conferir_patch` da T-1611 de volta.
Ao dono: os 2 BLOQUEIA e o LIMITE; a etapa 6 não começa antes.

### Emenda 6 em 08/12/2026: o juiz de trava da T-1614 (C-081226-0922 e C-081226-0922b)

1. **A busca frouxa.** As duas passadas da emenda 5b deixam o patch aprovar um plano vermelho (C-081226-0922). O caso:
   `  > status: proposto` recuada antes do cabeçalho e o patch `-> status: proposto `, com espaço no fim. A passada
   normalizada casa a linha recuada, a trava monta um arquivo que segue proposto e passa; a ferramenta, se comparar
   sem o espaço do fim antes de tirar o do começo, como o Codex, apaga o cabeçalho e grava o arquivo aprovado. O juiz
   propôs voltar às quatro passadas na ordem do OpenCode, mas essa ordem não se confere: o código do apply_patch não
   está na máquina, e o repositório do OpenCode mudou de lugar e de forma (`anomalyco/opencode`, sem
   `packages/opencode/src`). Decisão: a trava deixa de reproduzir a busca frouxa da ferramenta. O que não toca o
   status passa sem ser montado; o que toca se monta só pela busca exata, que toda ferramenta tenta primeiro, e nega
   quando não casa exato (T-1616). A trava fica presa só a essa premissa, e não à ordem das passadas de uma ferramenta
   que muda.
2. **A origem que não é plano** (C-081226-0922b). Um `.txt` aprovado nas pastas, movido para `.md`, passava como plano
   já aprovado. A origem conta como plano de antes só quando é plano, nas pastas e terminada em `.md`, como propôs o
   juiz.
3. **A mesma regra no edit.** No Edit e no MultiEdit, o trecho que não está exato e toca o status passa a negar. Uma
   ferramenta de busca frouxa o casaria noutro lugar; no Claude Code, que só casa exato, a negação só antecipa o erro
   da ferramenta.
4. **A emenda 5b.** O item 1 dela fica: a base do `Move to` de fora das pastas é o texto da origem. O item 2 trocou as
   quatro passadas por duas porque nenhum caso as distinguia; mas o lugar onde o bloco casa decide o status, e a
   T-1616 tira as passadas. Cada regra que fica tem o seu caso.
5. **As classes.** O ponto 1 é do `trava-com-porta-aberta`: a trava que reproduz a busca de outra ferramenta herda as
   brechas dela. Vai ao 071226-2 no fechamento, com a regra do juiz na emenda.
6. **O juiz da emenda.** Ele pediu quatro correções, todas acolhidas, com provas medidas num experimento sobre o código
   do HEAD. O texto do `@@` se casava sem espaço nas pontas (`trava-aprovacao.py:191`), e um `@@` recuado levava o
   trecho a outra linha de status. O critério de tocar o status não vale para o Edit, cujo trecho é parte de linha
   (`atus: proposto` → `atus: aprovado` muda o status sem trazer `status:`): o Edit segue montado sempre, e o trecho
   fora do exato num plano não aprovado nega. O dono foi além da proposta do juiz, que limitava a negação ao trecho que
   toca o status, porque um pedaço de linha pode cortar o `status:` em qualquer ponto. O caso do `Move to` de fora e o
   da linha fora de trecho dependiam da soma no fim e da negação de todo trecho que não casa, e mudam de patch ou de
   regra. Das notas: a mensagem da T-1614 fica, e as asserções que a usam também; o caso da soma no fim sai; o
   `TROCAS_ASCII` e o `PASSADAS` saem com a docstring nova.

### Juiz de fechamento da T-1616 em 08/12/2026

Painel: 2 juízes · coerência e execução (T-1600, T-1602, T-1603, T-1604, T-1606) · trava e segurança (T-1600, T-1603,
T-1604, T-1605, T-1607, T-1611, T-1612, T-1610, T-1614, T-1615, T-1616). Fechamento do juiz de trava da T-1614, orçamento 6.
trava e segurança · opus (juiz-forte) · 0 BLOQUEIA, 0 CORRIGE, 1 NOTA · diff d7c42ca..e60e57d em pecas/ · não fecha
O que fecha: os 2 BLOQUEIA (C-081226-0922 e o de sufixo b), cada um corrigido no código e com o seu caso
(`trava-aprovacao.test.py`: 87 passaram).
Aceitos: nenhum a corrigir. Rebatidos: nenhum. Dispensado: a NOTA (duas seções `Update File` do mesmo plano no mesmo
patch, cada uma montada sobre o disco), sem prova: o experimento do juiz travou em 500 s sem saída, e o código do
apply_patch do OpenCode não está na máquina.
LIMITE: o juiz não rodou as mutações da prova da T-1616 (o executor as rodou numa cópia, na etapa 5) nem o experimento
das duas seções.
Fechamento: opus (juiz-forte) · não fecha (pelo LIMITE; sem BLOQUEIA e sem CORRIGE)
Ao dono: o LIMITE e a hipótese das duas seções. Sem segunda rodada.

### Juiz de trava da T-1615 em 08/12/2026

Painel: 2 juízes · coerência e execução (T-1600, T-1602, T-1603, T-1604, T-1606) · trava e segurança (T-1600, T-1603,
T-1604, T-1605, T-1607, T-1611, T-1612, T-1610, T-1614, T-1615, T-1616).
trava e segurança · opus (juiz-forte) · 0 BLOQUEIA, 0 CORRIGE, 1 NOTA · diff efca834 em pecas/ · fecha
Aceitos: a NOTA (o "Dado" do AC-1606 ainda diz "fora de todo `escreve` do plano", e a emenda 5 e o código dizem das
tarefas abertas); é achado no plano.
Rebatidos: nenhum.
Ao dono: a NOTA.

## Comunicados

- **C-071226-1732-071226-cada-sinal-ensina-o-plano → 071226-cada-sinal-ensina-o-plano:** @a6c9349 MONTAGEM nova: o critério da checagem verifica-impossivel-no-kit da D3 (o arquivo executado traz o marcador do nome do projeto) não pega os modelos que o catálogo dá como exemplo, cujos placeholders são outros (pecas/scripts/verificar-template.sh:34), e alcança testes do kit que trazem o marcador como dado e rodam no kit (tests/etapa.test.py); docs/plans/071226-cada-sinal-ensina-o-plano.md:74 e o AC-1605; a T-1604 para até o dono corrigir o critério na origem.
- **fechado: C-071226-1732-071226-cada-sinal-ensina-o-plano · 07/12/2026:** @562903f 1a8fb10
- **C-071226-1831-071226-cada-sinal-ensina-o-plano → 071226-cada-sinal-ensina-o-plano:** @562903f MONTAGEM nova: o inventário da emenda 1 (## Conferência, parágrafo Emenda 1, e o contexto: da T-1604) dá os cinco verificar-*.sh como os modelos que o critério pega, mas o `git grep -n '^# TEMPLATE' -- pecas` traz também pecas/ci/release-github.yml:4 e pecas/ci/release-gitlab.yml:4, sob pecas/, fora de *.test.*, com o cabeçalho na linha 4: o critério da D3 também os pega (num plano que executa todo arquivo da lista saem 7 FALHA, não 5); a T-1604 segue o critério tal qual, e nenhum plano aberto muda de resultado.
- **C-071226-1941-071226-cada-sinal-ensina-o-plano → 071226-cada-sinal-ensina-o-plano:** @89711ca MONTAGEM escreve-sem-o-teste: o texto J (docs/plans/071226-cada-sinal-ensina-o-plano.md:188) e o item 7 do AC-1609 (:329) trocam `até 19 linhas` por `até 22 linhas` em manutencao/agentes/juiz.md, e tests/juiz.test.py:106 exige `até 19 linhas` nesse arquivo; tests/juiz.test.py fica fora do escreve da T-1608 (:468). Com o diff da T-1608, `python3 tests/juiz.test.py` sai 1 (FALHA formato: até 6 achados de 3 linhas e o VEREDITO) e o `sh testar.sh` fecha em `82 verdes, falharam: tests/juiz.test.py`; a T-1608 para, sem commit, até o dono corrigir a origem.
- **C-071226-1944-071226-cada-sinal-ensina-o-plano → todas:** @8242d85 MONTAGEM nova: a D6 e o AC-1604 cobrem edit e write no OpenCode e deixam fora o apply_patch, que o safety-net.js ja trata como escrita (pecas/opencode/plugins/safety-net.js, listas ESCRITA e APROVACAO): por ele o plano passa a status: aprovado sem o validador. Achado do juiz de trava; o diff segue a D6 ao pe da letra.
- **fechado: C-071226-1941-071226-cada-sinal-ensina-o-plano · 07/12/2026:** @cb1a313 cb1a313
- **fechado: C-071226-1944-071226-cada-sinal-ensina-o-plano · 07/12/2026:** @cb1a313 cb1a313
- **C-071226-2026-071226-cada-sinal-ensina-o-plano → 071226-cada-sinal-ensina-o-plano:** @cb1a313 MONTAGEM escreve-sem-o-teste: tests/empacotamento.test.sh:356 prende o tarball do npm abaixo de 2 MB, e o prepack (manutencao/gerar-historico.py:2) grava no pacote todas as versoes de cada peca, entao todo commit que muda peca soma ao tarball; o teste fica fora de todo escreve do plano, e o validador ja o lista no aviso escreve-sem-o-teste da T-1610, da T-1611 e da T-1612. O teste clona o HEAD (tests/empacotamento.test.sh:50) e so copia por cima package.json, LICENSE, bin, gerar-historico.py e remocao.py, todos limpos: no HEAD, sh testar.sh fecha em '82 verdes, falharam: tests/empacotamento.test.sh', com 'tarball abaixo de 2 MB (2134944 bytes)'. Na parada anterior (89711ca com o diff da T-1608) o mesmo teste passava; de 89711ca ao HEAD as pecas que mudaram sao pecas/scripts/verificar-plano.sh e pecas/scripts/verificar.test.sh (T-1610, 54716f4). A T-1608, a T-1611 e a T-1612 passam no verifica e no resto do portao e ficam sem commit ate o dono corrigir a origem.
- **C-071226-2030-071226-cada-sinal-ensina-o-plano → todas:** @870da37 MONTAGEM contrato-diverge-do-ac: a regra do apply_patch no contexto da T-1611 (nega a linha + com o status aprovado so quando nenhuma linha - do mesmo arquivo a traz) contradiz os itens novos do AC-1604: uma linha - do corpo que cita o status deixa o cabecalho virar aprovado sem o validador, e uma linha + do corpo que o cita e negada sem mudar o status. Achado BLOQUEIA do juiz de trava.
- **fechado: C-071226-2026-071226-cada-sinal-ensina-o-plano · 07/12/2026:** @609d781 06a3123
- **fechado: C-071226-2030-071226-cada-sinal-ensina-o-plano · 07/12/2026:** @609d781 06a3123
- **C-071226-2102-071226-cada-sinal-ensina-o-plano → todas:** @370554f MONTAGEM contrato-diverge-do-ac: o AC-1604 (docs/plans/071226-cada-sinal-ensina-o-plano.md, "o apply_patch no OpenCode que passa o cabeçalho de um plano a status: aprovado é negado") e o contexto da T-1611 (a trava olha só as linhas + de citação com status:) divergem no patch que não tem linha +: com `> status: proposto` no cabeçalho e uma citação `> o template diz status: aprovado` no corpo, o apply_patch que só traz `-> status: proposto` sai 0, e a status() da própria trava lê `aprovado` no resultado, sem o validador. Achado CORRIGE do juiz de fechamento; hoje nenhum plano de docs/plans tem essa segunda citação.
- **C-071226-2113-071226-cada-sinal-ensina-o-plano → 071226-cada-sinal-ensina-o-plano:** @f3958c4 MONTAGEM nova: o texto X (docs/plans/071226-cada-sinal-ensina-o-plano.md, ## Texto decidido) vai "na seção do erro de montagem" do docs/DOCUMENTACAO.md, e o contexto: da T-1609 (:557) manda achar o lugar pela palavra MONTAGEM; o docs/DOCUMENTACAO.md não tem essa seção nem a palavra (grep -ci montagem: 0; git log --all -S MONTAGEM -- docs/DOCUMENTACAO.md: vazio), e escolher onde o texto X entra é decisão fora do plano. O mesmo contexto: acha o lugar do CHANGELOG pelo ## Não lançado, que o ef6cab4 (v1.5.0) trocou por ## v1.5.0 e que hoje não existe no CHANGELOG.md. A T-1609 para, sem diff, até o dono corrigir a origem.
- **fechado: C-071226-2113-071226-cada-sinal-ensina-o-plano · 07/12/2026:** @2142e6c 2142e6c
- **fechado: C-071226-2102-071226-cada-sinal-ensina-o-plano · 07/12/2026:** @2142e6c 2142e6c
- **C-071226-2254-071226-cada-sinal-ensina-o-plano → 071226-cada-sinal-ensina-o-plano:** @dddbe86 MONTAGEM escreve-sem-o-teste: pecas/opencode/plugins/safety-net.test.mjs:414-418 prende o apply_patch da T-1611 (espera 'pelo edit ou pelo write' no 'apply_patch que aprova é negado', e o hunk '-x' que não casa com o plano no 'apply_patch que não muda o status passa'); o plugin chama a trava em Python, e o arquivo fica fora do escreve da T-1614 (docs/plans/071226-cada-sinal-ensina-o-plano.md:592). Com o diff da T-1614 na árvore, python3 pecas/claude/hooks/trava-aprovacao.test.py sai 0 (74 passaram) e node pecas/opencode/plugins/safety-net.test.mjs sai 1 (319 passaram, 2 falharam: esses dois casos); o verifica do AC-1604 para no item 2 (FALHOU: node pecas/opencode/plugins/safety-net.test.mjs). A T-1614 para, sem commit, com o diff na árvore, até o dono corrigir a origem.
- **C-071226-2254-071226-cada-sinal-ensina-o-planob → 071226-cada-sinal-ensina-o-plano:** @dddbe86 MONTAGEM nova: a prova da T-1614 (docs/plans/071226-cada-sinal-ensina-o-plano.md:596) pede que 'apply_patch que renomeia e aprova um plano que passa grava' reprove com o espelho levando a origem; com a origem proposta, a cópia da origem no espelho não reprova o destino aprovado, porque entre proposto e em execução o validador reprova só o proposto (pecas/scripts/verificar-plano.sh:1398-1402, D1). Mutação medida pelo executor (espelho sem tirar a origem): python3 pecas/claude/hooks/trava-aprovacao.test.py fecha em 74 passaram, 0 falharam. Com a origem em execução na mesma pasta, o espelho com a origem dá FALHA ('T-001 tambem e do plano p'), mas aí a origem já é aprovada e a escrita passa sem o validador. As outras mutações da prova reprovam como o plano diz.
- **fechado: C-071226-2254-071226-cada-sinal-ensina-o-plano · 08/12/2026:** @dc41beb dc41beb
- **fechado: C-071226-2254-071226-cada-sinal-ensina-o-planob · 08/12/2026:** @dc41beb dc41beb
- **C-081226-0922-071226-cada-sinal-ensina-o-plano → 071226-cada-sinal-ensina-o-plano:** @0bbe8d7 MONTAGEM contrato-diverge-do-ac: a T-1614 (docs/plans/071226-cada-sinal-ensina-o-plano.md:606) e a emenda 5b (:809) mandam duas passadas, a exata e a normalizada; o AC-1604 (:284) pede que o apply_patch decida sobre o arquivo que o patch deixa; o código segue o plano (pecas/claude/hooks/trava-aprovacao.py:210, PASSADAS). Prova do juiz de trava da T-1614: plano que reprova, com a linha `  > status: proposto` (recuada) antes do cabeçalho e `> o modelo diz status: aprovado` no corpo; patch com `@@` e `-> status: proposto ` (espaço no fim): a trava sai 0 sem chamar o validador, porque a passada normalizada casa a linha recuada; com as quatro passadas do ee6036e (exata, rstrip, strip, normalizada) o casamento cai no cabeçalho, o status fica aprovado e o validador sai 1 com `FALHA  p.md: T-001: falta prova`.
- **C-081226-0922-071226-cada-sinal-ensina-o-planob → 071226-cada-sinal-ensina-o-plano:** @0bbe8d7 MONTAGEM nova: o contexto da T-1614 (docs/plans/071226-cada-sinal-ensina-o-plano.md:606, "no Update, o da origem quando ela está nas `PASTAS`") não exige que a origem seja .md, e o AC-1604 (:286) conta como plano novo só a origem fora das pastas; o código segue o contexto (pecas/claude/hooks/trava-aprovacao.py:263 com :107-110). Classe criterio-sem-inventario, ainda fora do catálogo. Prova do juiz de trava da T-1614: o Add de `docs/plans/q.txt` aprovado e vermelho sai 0 (o destino não é .md); depois, `Update File: docs/plans/q.txt` com `Move to: docs/plans/q.md` e `+Nota.` sai 0; o q.md fica aprovado e o validador sai 1 nele (`FALHA  q.md: T-001: falta prova`).
- **C-081226-1043-071226-cada-sinal-ensina-o-plano → 071226-cada-sinal-ensina-o-plano:** @d7c42ca MONTAGEM: o comentario do pecas/opencode/plugins/safety-net.js (:26-28 e :56-58) diz que a trava-aprovacao monta o arquivo que o apply_patch deixa e decide como no edit; depois da T-1616 ela so monta o patch que toca o status, e so pela busca exata, e passa sem montar o que nao toca. O safety-net.js fica fora do escreve da T-1616 (docs/plans/071226-cada-sinal-ensina-o-plano.md:636), e o contexto dela so manda reescrever a docstring do trava-aprovacao.py; o comentario segue como a T-1614 o deixou.
- **fechado: C-081226-0922-071226-cada-sinal-ensina-o-plano · 08/12/2026:** @d7c42ca d7c42ca
- **fechado: C-081226-0922-071226-cada-sinal-ensina-o-planob · 08/12/2026:** @d7c42ca d7c42ca

## Execução
Medida da cadeia pelo Bash (opencode): 07/12/2026, opencode 1.19.5, numa pasta temporária, com as peças do kit `condutor` (`mode: subagent`, `task` negado), `etapa` (`mode: all`) e `mecanico` como executor, só o modelo trocado, mais uma `sessao` descartável, sem `subagent_depth`; o modelo foi um provedor local de mentira (servidor OpenAI-compatível que lê o prompt de cada nível, emite a chamada seguinte e só repassa o resultado da ferramenta). Cadeia: sessão → `task` condutor → `Bash` `opencode run --agent etapa "siga"` → `task` mecanico → `Read` de um nonce aleatório (`N-3594aa4c`). Comando: `opencode run --agent sessao -m mock/m "siga"`. Saída: `CONDUTOR<-ETAPA<-N-3594aa4c`; código de saída 0. O condutor não recebeu a ferramenta `task`, a etapa rodou como `etapa` (cabeçalho `> etapa · m`) e o nonce só entrou no modelo pelo resultado do `Read` do executor. aninha pelo Bash: sim
Parada em 07/12/2026: T-1608 sem commit, por montagem (C-071226-1941); a T-1609 depende dela. O diff da T-1608 (12
arquivos, todos no `escreve` dela) fica na árvore local. `sh testar.sh` com ele: 82 verdes, falha `tests/juiz.test.py`.
Pontos ao dono até aqui, além da `## Conferência`:
- o `escreve-sem-o-teste` sai em 23 tarefas dos planos abertos, e na T-1608 mostra 3 de 24 testes;
- a emenda 1 conta cinco modelos, e o critério pega também `pecas/ci/release-github.yml` e `release-gitlab.yml`
  (C-071226-1831);
- a skill manda o texto do comunicado começar por `@<sha>`, e o `comunicar` já o grava: saiu em dobro uma vez;
- `pecas/spec/templates/juiz.md` manda o retorno de `.claude/agents/juiz.md`, que não existe (as peças são
  `juiz-forte.md` e `juiz-medio.md`);
- o `bash` do OpenCode teria limite padrão de 2 minutos, e o `condutor` não passa `timeout` (lido na descrição da
  ferramenta na T-1602, não medido).
Parada em 07/12/2026, depois da emenda 2: T-1608, T-1611 e T-1612 verdes no verifica de cada uma, sem commit, por
portão vermelho no HEAD (C-071226-2026): `sh testar.sh` fecha em 82 verdes, falha `tests/empacotamento.test.sh`
(tarball de 2134944 bytes, teto de 2 MB). O diff das três (19 arquivos e 2 fixtures novas, todos no `escreve` delas)
fica na árvore local.
Medida do `sleep 130` pela cadeia do OpenCode (07/12/2026, opencode 1.19.5, provedor de mentira, XDG e HOME
isolados): o `bash` do condutor, chamado sem `timeout`, mata o `opencode run --agent etapa` aos 120000 ms (`shell tool
terminated command after exceeding timeout 120000 ms`); saída 0, 123,1 s, o nonce não voltou à sessão. O `bash` da
etapa tem o mesmo teto. Não medido: se um `timeout` maior no condutor resolve.
Parada em 07/12/2026, depois do juiz de fechamento: 13 de 14 commitadas (T-1613 8050bdc, T-1608 3a187b3, T-1611
9b4350d, T-1612 370554f); a T-1609 não rodou, por montagem (C-071226-2113). A fase não fechou. Portão local com o
código do 370554f: `testar: 83 harnesses verdes`.
ci: verde (691be93), nas 3 células; o 370554f também. O 06a3123 e o 609d781 saíram vermelhos nas 3 células, pela mesma
causa (tarball acima de 2 MB), que a T-1613 corrigiu.
Medida (`python3 pecas/claude/medir-consumo.py`, histórico inteiro, não só a fase): 3251 chamadas, 239M de contexto lido,
US$ 122.73; contexto por chamada, média 73k e p90 142k; retrabalho 30.3% (30/99).
Roteamento: leve 9 (8 feitas), pleno 5; subidas: nenhuma relatada; custo por executor: mecanico US$ 2.12, pleno US$ 38.40,
levantamento US$ 0.09, general-purpose US$ 6.45, e a peça etapa US$ 57.68 (medidor, histórico inteiro; o custo só desta
fase não foi separado).
Pontos ao dono, lista em vigor (saíram os que as emendas resolveram: o ruído do `escreve-sem-o-teste`, o apply_patch
fora da trava, a tarefa em andamento calada e o pacote):
- a T-1609 (C-071226-2113): o texto X vai a uma seção do erro de montagem que o `docs/DOCUMENTACAO.md` não tem
  (`grep -ci montagem` dá 0), e o `## Não lançado` do CHANGELOG saiu na v1.5.0 (ef6cab4);
- o `docs/DOCUMENTACAO.md:1772` ainda diz "orçamento de 2 MB", e os textos X e L não tocam nessa frase;
- trava, CORRIGE 1 do juiz de fechamento (C-071226-2102): o apply_patch que só apaga a linha do cabeçalho;
- trava, CORRIGE 2: o `Move to` de uma origem aprovada fora das pastas de plano (`## Conferência`);
- a emenda 1 conta cinco modelos, e o critério pega também `pecas/ci/release-github.yml` e `release-gitlab.yml`
  (C-071226-1831);
- a skill manda o texto do comunicado começar por `@<sha>`, e o `comunicar` já o grava;
- `pecas/spec/templates/juiz.md` manda o retorno de `.claude/agents/juiz.md`, que não existe;
- OpenCode: o `bash` do condutor e o da etapa matam o comando aos 120 s (medido); não medido se um `timeout` maior
  resolve;
- Write de plano sem bloco `plano` com `status: aprovado` passa pela trava (nota do primeiro juiz de trava);
- o `.claude/` desta máquina só ganha a trava ao rodar de novo o `manutencao/ligar-no-kit.py`;
- somar ao `contexto:` da T-1600 e da T-1603 os dois CORRIGE de coerência, se quiser o plano completo;
- a prova da T-1612 cita 23 tarefas com o aviso, e o HEAD media 24: a etapa rebateu sem comunicado (hoje são 18);
- o plano próprio para o histórico parar de crescer a cada commit (emenda 3), na fila depois do 051226-6.
Parada em 08/12/2026: etapa 4 concluída, com a T-1614 em 2 commits (ee6036e, pela emenda 5; 0bbe8d7, pela emenda 5b,
9aab9dc, que chegou no rebase); portão local `testar: 83 harnesses verdes`. O juiz de trava da T-1614 trouxe 2
BLOQUEIA (C-081226-0922-071226-cada-sinal-ensina-o-plano e C-081226-0922-071226-cada-sinal-ensina-o-planob, na
`## Conferência`). A fase parou antes da etapa 6 (T-1609, T-1615), à espera do dono.
ci: pendente (sem espera)
Fase fechada em 08/12/2026: 17 de 17 tarefas concluídas (etapa 5: T-1616 e60e57d; etapa 6: T-1615 efca834, T-1609
54edced); portão local no 54edced: `testar: 83 harnesses verdes`.
ci: verde (54edced)
Medida (`python3 pecas/claude/medir-consumo.py`, histórico inteiro, não só a fase): 3594 chamadas, 262M de contexto lido,
US$ 135.14; contexto por chamada, média 72k e p90 141k; retrabalho 29.1% (30/103).
Roteamento: leve 12 (12 feitas), pleno 5 (5 feitas); subidas: nenhuma relatada; custo por executor (histórico inteiro):
mecanico US$ 2.77, pleno US$ 38.40, general-purpose US$ 6.45, e as peças etapa US$ 63.37 e condutor US$ 2.75.
Pontos ao dono, lista em vigor no fechamento (substitui a anterior; saíram os que as emendas resolveram: o lugar do
texto X e o título do CHANGELOG, a frase dos 2 MB, as duas portas do apply_patch, os 2 BLOQUEIA do juiz da T-1614 e a
conta dos modelos):
- C-081226-1043: o comentário do `safety-net.js` (:26-28 e :56-58) descreve a trava de antes da T-1616;
- juiz de fechamento da T-1616: não fecha só pelo LIMITE; fica sem prova a hipótese de duas seções `Update File` do
  mesmo plano no mesmo patch;
- T-1616, o que o plano não define: no `@@texto`, sem espaço, o código toma o que vem depois de `@@`;
- juiz da T-1615: o "Dado" do AC-1606 ainda diz "fora de todo `escreve` do plano";
- `pecas/spec/templates/erros-de-montagem.md` (:35-38) não diz o critério novo do `escreve-sem-o-teste`;
- o `escreve-sem-o-teste` segue com ruído de teste que só lista o caminho (emenda 5, item 6);
- ao 071226-2, que não foi tocado: as classes `ancora-ausente`, `valor-sem-as-citacoes` e `mutacao-que-nao-reprova`, os
  casos de `criterio-sem-inventario` e `trava-com-porta-aberta`, a frase do "Título pendente" e a regra do juiz na
  emenda (emendas 4, 5 e 6);
- a revisão por cláusula do fechamento ("O passo de revisão" da skill) não rodou: não entrou no pedido desta condução;
- o C-071226-1831 segue sem linha `fechado`, embora a emenda 4 (item 7) o responda;
- a skill manda o texto do comunicado começar por `@<sha>`, e o `comunicar` já o grava;
- `pecas/spec/templates/juiz.md` manda o retorno de `.claude/agents/juiz.md`, que não existe;
- OpenCode: o `bash` do condutor e o da etapa matam o comando aos 120 s (medido); não medido se um `timeout` maior
  resolve;
- Write de plano sem bloco `plano` com `status: aprovado` passa pela trava (nota do primeiro juiz de trava);
- o `.claude/` desta máquina só ganha a trava ao rodar de novo o `manutencao/ligar-no-kit.py`;
- somar ao `contexto:` da T-1600 e da T-1603 os dois CORRIGE de coerência, se quiser o plano completo;
- a prova da T-1612 cita 23 tarefas com o aviso, e o HEAD media 24 à época: a etapa rebateu sem comunicado;
- o plano próprio para o histórico parar de crescer a cada commit (emenda 3), na fila depois do 051226-6.
