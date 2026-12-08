# O contrato depois da aprovação: quem muda um AC ou um D, e com que registro

> **Conferência adiada para a vez deste plano: contraditório proporcional ao risco e perto da execução, por decisão do dono em 06/12/2026.**
>
> 05/12/2026 · kit `prumo` · arquivo vivo · status: arquivado em 08/12/2026, a regra de quem muda o plano já vale pela skill, na seção "Erro de montagem", item "Quem corrige" · devs: 1 ·
> depois: 071226-2-o-atrito-da-execucao (ordem do dono em 06/12/2026: 051226-2, 051226-7, este e o 051226-6; em 07/12/2026
> o 071226 entrou logo depois do 051226-7, e o 071226-2 logo depois do 071226; formal no campo `depois:` do bloco `plano`) ·
> Nasce do fechamento do [041226-5](041226-5-componentes-do-atualizar.md): a revisão por cláusula achou o
> AC-703 falso e mudou o AC, não o código (commit 75e7457). A intenção ficou, mas nenhuma peça do kit diz
> quem pode mudar um AC ou um D já aprovado, nem se isso é parada.

pode sair: sim — proposto, nada executado

## Contexto

**O problema, medido em 05/12/2026.**

- **O caso.** O commit 75e7457 (2 inserções, 2 remoções, só em
  `docs/plans/041226-5-componentes-do-atualizar.md`) trocou, no AC-703 (`:262`), "o arquivo dela não muda
  depois da T-701" por "a saída presa dela não muda depois da T-701: o teste só muda por commit da T-701", e
  trocou o comando do item 4 da Verificação. A troca é razoável e está documentada no commit. Mas a garantia
  ficou mais estreita (de "o arquivo não muda" para "só muda por commit da T-701"), e nada no plano diz que
  houve mudança: quem lê o AC hoje não sabe que ele foi reescrito depois do sim do dono.
- **Nenhuma peça diz quem pode.** A lista de paradas está em `pecas/spec/SKILL.md:150` (item 5 de "Conduzir a
  fase"): bloqueio, portão vermelho, decisão do dono, limite de uso. Mudar AC ou D não está nela, e
  `grep -c 'contrato alterado' pecas/spec/SKILL.md` dá 0, embora `pecas/spec/templates/feature.md:184` diga que
  "contrato alterado" é regra geral da skill.
- **O "contrato" que existe é outro.** `pecas/spec/templates/roteamento.md:179` registra "contrato que mudou no
  meio" como descalibração do grafo: é o contrato de tarefa (`possui:` e `le:`). O contrato do plano, os AC e
  os D que o dono aprovou, não tem regra nem registro. Este plano o chama de **contrato do plano** para não
  confundir.
- **O validador não vê o cabeçalho.** `status` em `pecas/scripts/verificar-plano.sh` é o da tarefa
  (`:84-85`); a linha de status do plano não é lida, e nada guarda o texto aprovado.

**A ordem com o 051226-2 e com o 051226-6.** Este plano escreve arquivos que tarefas abertas do 051226-2
também escrevem: `pecas/spec/SKILL.md` e `tests/skill-spec.test.py` (T-921 e T-922),
`pecas/spec/templates/feature.md` (T-907), `pecas/spec/templates/roteamento.md` (T-923),
`pecas/scripts/verificar-plano.sh` e `pecas/scripts/verificar.test.sh` (T-907, T-910 e T-911),
`manutencao/agentes/etapa.md`, as peças geradas e `tests/etapa.test.py` (T-920), o condutor
(`manutencao/agentes/condutor.md` e as peças dele, que a T-902 cria: hoje não existem) e
`docs/DOCUMENTACAO.md` e `CHANGELOG.md` (T-924). Por isso o plano só começa com o 051226-2 concluído. O
validador ainda não liga planos: a ordem vale por este texto, como a do próprio 051226-2 com o 051226-1. **Na
aprovação, o `depois:` vai ao bloco `plano`** (D12 do 051226-2), e o validador passa a cobrá-lo. O 051226-6 (o
guia de quem executa, em escrita agora) e o 051226-7 (os juízes do prumo, que escreve
`pecas/spec/templates/revisao-fechamento.md` e a skill) escrevem parte dos mesmos arquivos: o que o dono
aprovar primeiro rodaria primeiro; em 06/12/2026 o dono fixou a ordem pelo `depois:`: 051226-2, 051226-7, este e o
051226-6.

**Só o hash e a contagem, não a intenção.** O validador prova que o texto aprovado não mudou sem registro, que
a linha do hash não foi regravada e que um AC mudado por "intenção" não perdeu cláusula nem item de Verificação.
Se a mudança registrada mantém a intenção é julgamento, da triagem, do condutor, da revisão e do dono (D1).

## Fora de escopo

- **Os outros trechos do plano.** O hash cobre as decisões e os critérios de aceite. O grafo, a seção
  `## Texto decidido`, as notas técnicas e a `## Execução` mudam pela condução, com o git como registro.
- **O plano sem `contrato:`.** Os planos de hoje não regridem (D3): sem o campo, o validador não confere. A
  regra de quem pode mudar o AC vale do mesmo jeito, pela skill e pela ponte da D5.
- **Decidir, pelo script, se a mudança tira garantia.** É a pergunta que o dono, a revisão e a triagem
  respondem; o kit só obriga a pergunta a existir, o registro a ficar e a contagem a não encolher.
- **Projeto que já instalou o kit.** A atualização leva a skill, os modelos e o validador por cópia direta
  (`docs/DOCUMENTACAO.md:1234`); nada de instalador muda.

## Decisões

- **D1. Depois de `status: aprovado`, um AC ou um D só muda em dois casos, sempre com registro.** (a) Para
  manter a intenção: redação, ou caso que a prova não exercitava e que a intenção já pedia; quem faz é a
  triagem da etapa, a do condutor ou a revisão por cláusula. Sob `intenção`, a contagem de cláusulas e de itens
  de Verificação de um AC não diminui em relação ao texto aprovado. (b) Por decisão do dono. A mudança que
  tira ou afrouxa uma garantia é parada: `STATUS: bloqueado`, com a pergunta ao dono, e o texto fica como está.
  Contam como garantia a menos: cláusula a menos, número mais frouxo, "barra" que vira "avisa", caso de teste
  a menos, ou um AC que passa a aceitar o que antes reprovava. Na dúvida, é parada.
- **D2. O registro.** Fica na seção `## Mudanças de contrato`, uma entrada por mudança:
  `- **M-<n> · dd/mm/aaaa · <ids> · intenção|dono:** antes: "…" · depois: "…" · motivo: … · contrato: <hash>`.
  Na emenda pedida pelo dono, o antes e o depois podem ser `diff: <commit>`. As entradas só se acrescentam.
  Todas as referências ao texto mudado (o `verifica` da tarefa, outro AC, o `contexto`) mudam no mesmo commit.
- **D3. A impressão e a conferência.**
  - **O que o hash cobre.** `verificar-plano.sh --contrato <plano>` imprime uma linha: o hash
    (`git hash-object --stdin`, 40 ou 64 hexadecimais, pelo formato do repositório) do texto das seções cujo
    título de nível 2 é `^## ([0-9]+\. )?` seguido de `Decisões` (com prefixo: `Decisões do desenho` vale),
    `Critérios de aceite` ou `Histórias`, do título à linha antes do próximo `## `, na ordem do arquivo. A regra
    é só do título: `### Decisões` e linha de texto que começa por `Decisões` não abrem seção, e o espaço do fim
    do título não impede. `## ` dentro de bloco de código não fecha a seção. O plano do kit tem as duas
    primeiras seções; na feature de projeto, o contrato é a `## Histórias` (os AC, pelo
    `pecas/spec/templates/feature.md:21`), e o D só vale onde a seção de decisões existe. Sem a seção de
    critérios (nem `Histórias`), o `--contrato` sai 1 e não imprime hash: nunca o hash do vazio.
  - **O hash é estável.** O pipeline roda com `LC_ALL=C`; tira os espaços do fim de linha
    (`s/[[:space:]]*$//`: o BSD sed não entende `\t` dentro de colchetes); e tira o número de linha das
    citações (`sed -E 's/(\.[A-Za-z]+):[0-9]+(-[0-9]+)?/\1:N/g'`), porque o número de linha muda sem o texto
    mudar. Linha em branco conta. Repositório sha256 dá 64 hexadecimais, e o validador aceita 40 ou 64.
  - **A gravação.** Com o sim do dono, a skill grava `status: aprovado` e, em **linha própria**,
    `> contrato: <hash>` no cabeçalho (nos dois formatos: o plano do kit e a feature de projeto), na mesma
    edição. O cabeçalho é o bloco de linhas com `>` antes do primeiro `## `.
  - **A conferência.** O validador recalcula o hash em **todo plano que tem `contrato:`, concluído
    inclusive**, e o passo de revisão o roda antes de gravar `concluído`. O último registrado é o `contrato:`
    da última entrada `M-` de `## Mudanças de contrato`, ou o do cabeçalho se não há entrada. Se o recalculado
    difere dele, reprova com `contrato mudou sem registro: registre a entrada M- em ## Mudanças de contrato ou
    volte o texto`. A mensagem não ensina a regravar o hash.
  - **A linha do hash não se regrava.** Com git, o validador reprova quando uma linha `contrato: <hex>` (do
    cabeçalho ou de uma `M-`) que já entrou no arquivo some ou muda: olha o `git log -p` e o `git diff HEAD` do
    arquivo, procurando linha removida com o hash, que ainda não esteja no texto de hoje. A mensagem manda
    registrar a `M-` ou voltar o texto. Fora de repositório, ou com o arquivo ainda não rastreado, a conferência
    da história cala.
  - **A contagem não encolhe.** Se há entrada `intenção`, a contagem de cláusulas (linhas `- `) e de itens de
    Verificação (`N.`) de cada AC, no texto de hoje, não pode ser menor que a do texto aprovado no git (o
    arquivo no commit em que a primeira linha `contrato:` entrou). O AC que uma entrada `dono` lista fica
    liberado. Reprova com o AC e as duas contagens.
  - **A entrada `M-`** que não segue o começo do D2 (`- **M-<n> · dd/mm/aaaa · <ids> · intenção|dono:**`) ou não
    termina em `contrato: <hexadecimais>` reprova com `registro de contrato malformado`.
  - **O plano sem `contrato:`** não é conferido: a saída dos planos de hoje não muda. Sem `git` no PATH, só o
    plano com `contrato:` reprova, dizendo que falta o `git`. O comentário do `:15-16` ("awk POSIX, sem yq, sem
    python") passa a dizer "awk POSIX e git".
- **D4. O retorno e o fechamento.** O retorno da etapa e o do condutor ganham a linha
  `CONTRATO MUDADO: M-1, M-2 | nenhum`, que é aviso de quem devolveu. O fechamento mostra ao dono a
  `## Mudanças de contrato` **lida do arquivo**, não o que as etapas devolveram, e a revisão por cláusula revisa
  o AC como ficou e diz, com arquivo:linha, se a mudança tirou alguma garantia.
- **D5. A ponte.** Até este plano sair, vale o que o 051226-2 põe no prompt de cada frente: mudar um AC ou um
  D é do dono. Este plano e o 051226-5 nascem antes do mecanismo e não levam `contrato:`.
- **D6. As peças de texto estão decididas.** A seção `## Texto decidido` traz o texto de cada peça (letras S,
  E, C, R, F, O, X e L). A tarefa do `mecanico` o copia e o teste congela as frases que a prova cita; só o
  validador (T-1100) pede julgamento.
- **D7. O `verifica` roda a prova.** O `verifica` da T-1100, da T-1101 e da T-1102 executa os itens de
  Verificação dos AC que a tarefa cita em `refs`, extraídos deste arquivo: a tarefa não passa sem o trabalho
  feito.

## Texto decidido

O `mecanico` transcreve. Onde o texto diz "ache pela frase", a linha mudou com o 051226-2 e a frase é a âncora.

- **S. `pecas/spec/SKILL.md`.** (1) Um parágrafo `###` novo, entre o fim de "Conduzir a fase" e `### O passo
  de revisão`, com o título e o texto abaixo. (2) No item `Para só em` de "Conduzir a fase" (ache pela frase),
  depois de "ou limite de uso", somar ", ou mudança de contrato que tira garantia (seção "O contrato depois da
  aprovação")". (3) No fim do parágrafo "Por cláusula, não só pelo que está sem teste", somar: "Se algum AC ou D
  mudou depois da aprovação, a revisão o lê como ficou, e a linha `CONTRATO:` do retorno diz se a mudança tirou
  garantia. O fechamento mostra ao dono a `## Mudanças de contrato` lida do arquivo, não o retorno das etapas.
  Antes de gravar `concluído`, roda o validador: o plano com `contrato:` reprova se o texto aprovado mudou sem
  registro."

  Título: `### O contrato depois da aprovação`. Texto: "O contrato do plano é o que o dono aprovou: os `D` das
  decisões e os `AC` dos critérios. Com o sim do dono, a primeira edição grava no cabeçalho `status: aprovado` e,
  em linha própria, `> contrato: <hash>`, o que `sh spec/_fontes/verificar-plano.sh --contrato <plano>`
  imprime. Daí em diante, um AC ou um D só muda em dois casos, sempre com registro: **para manter a intenção**
  (redação, ou caso que a prova não exercitava e que a intenção já pedia), pela triagem da etapa, do condutor ou
  da revisão por cláusula, e então a contagem de cláusulas e de itens de Verificação do AC não diminui; ou **por
  decisão do dono**. **A mudança que tira ou afrouxa uma garantia é parada:** `STATUS: bloqueado`, com a
  pergunta ao dono, e o texto fica como está. Contam como garantia a menos: cláusula a menos, número mais
  frouxo, "barra" que vira "avisa", caso de teste a menos, ou um AC que passa a aceitar o que antes reprovava.
  Na dúvida, é parada. O registro é a seção `## Mudanças de contrato` do plano, uma entrada por mudança, que só
  se acrescenta, no mesmo commit que muda o texto e todas as referências a ele: `- **M-<n> · dd/mm/aaaa · <ids>
  · intenção|dono:** antes: "…" · depois: "…" · motivo: … · contrato: <hash>` (na emenda pedida pelo dono, o
  antes e o depois podem ser `diff: <commit>`). O validador recalcula o hash em todo plano que tem `contrato:`,
  concluído inclusive, e, se ele difere do último registrado, reprova com `contrato mudou sem registro`; e
  reprova a linha `contrato:` que sumiu ou mudou no git. A etapa e o condutor devolvem `CONTRATO MUDADO: M-1,
  M-2 | nenhum`. Plano sem `contrato:` (anterior a esta regra) não é conferido pelo validador, e a regra vale do
  mesmo jeito: mudar AC ou D é do dono."
- **E. `manutencao/agentes/etapa.md`** (as peças do Claude e do OpenCode saem de `gerar-agentes.py`). (1) Um
  item novo em `## Regras de execução`, o próximo número depois do último: "**Contrato do plano.** O AC e o D
  aprovados não se mudam pela etapa, salvo para manter a intenção (redação, ou caso que a prova não exercitava
  e que a intenção já pedia), e então com a entrada `M-` em `## Mudanças de contrato`, no mesmo commit, as
  referências ao texto mudado junto e sem diminuir a contagem de cláusulas nem de itens de Verificação do AC.
  Mudança que tira ou afrouxa garantia (cláusula a menos, número mais frouxo, `barra` que vira `avisa`, caso de
  teste a menos, AC que aceita o que antes reprovava), ou na dúvida: `STATUS: bloqueado`, com a pergunta ao
  dono em `RESTA`, sem mudar o texto." (2) No bloco do `## Retorno`, depois da linha `SUBIDAS:` e antes de
  `RESTA:`, a linha `CONTRATO MUDADO: M-1, M-2 | nenhum`.
- **C. O condutor** (`manutencao/agentes/condutor.md`, que a T-902 do 051226-2 cria). A mesma parada, em uma
  frase na regra de paradas dele: "Mudança de contrato que tira garantia é parada, como na skill `spec`
  (seção "O contrato depois da aprovação")." E, no retorno por fase, depois de `SUBIDAS:` e antes de `RESTA:`
  (se não há `SUBIDAS:`, antes de `RESTA:`), a linha `CONTRATO MUDADO: a soma das etapas (M-1, M-2) | nenhum`.
- **R. `pecas/spec/templates/revisao-fechamento.md`.** Depois do parágrafo `Roteamento:`, um parágrafo:
  "Contrato: se o AC ou um D mudou depois do `status: aprovado` (`## Mudanças de contrato`), revise o AC como
  ficou e diga, com arquivo:linha, se a mudança tirou alguma garantia: cláusula a menos, número mais frouxo,
  `barra` que virou `avisa`, caso de teste a menos, ou AC que passou a aceitar o que antes reprovava." No bloco
  do retorno, a linha `CONTRATO: <M-n> → manteve | tirou garantia: <arquivo:linha>, ou nenhuma` logo antes de
  `ROTEAMENTO:` (o `ROTEAMENTO:` segue colado ao `RESTA:`, como o teste de hoje exige).
- **F. `pecas/spec/templates/feature.md`.** (1) No bloco `>` do começo, depois da linha do `status`: "> O
  `contrato: <hash>` vai em linha própria, gravado pela skill com a aprovação; depois dela, AC e decisão só
  mudam como a skill `spec` manda (seção "O contrato depois da aprovação")." (2) Em "Regras de escrita dos
  critérios", um item: "**AC aprovado é contrato.** Depois do `status` aprovado, o AC só muda para manter a
  intenção ou por decisão do dono, com a entrada em `## Mudanças de contrato`."
- **O. `pecas/spec/templates/roteamento.md`.** Na linha que começa "Descalibração de etapa também conta" (ache
  pela frase; hoje é a do `:179`, na seção "Calibração"), depois de "contrato que mudou no meio", somar "(o de
  tarefa, `possui` e `le`; o contrato do plano, os AC e os D, tem a regra da skill `spec`, seção "O contrato
  depois da aprovação")".
- **X. `docs/DOCUMENTACAO.md`.** Uma subseção `### Depois da aprovação: o contrato do plano`, antes de `###
  Frentes: uma feature, um ou mais devs`, com o resumo do texto S em até 10 linhas, o comando
  `sh spec/_fontes/verificar-plano.sh --contrato <plano>` e um exemplo de entrada `M-1`. Na linha da tabela dos
  verificadores que começa por `` `verificar-plano.sh` `` (`:823`), somar "e o texto aprovado do plano não
  mudou sem registro".
- **L. `CHANGELOG.md`**, sob `## Não lançado`, uma entrada: "**O contrato do plano depois da aprovação.** A
  skill diz que um AC ou um D aprovado só muda para manter a intenção ou por decisão do dono, com a entrada
  `M-` em `## Mudanças de contrato`, e que a mudança que tira garantia é parada. O `verificar-plano.sh
  --contrato` imprime o hash do texto aprovado, a skill o grava no cabeçalho, e o validador reprova `contrato
  mudou sem registro`, a linha do hash regravada e o AC que perdeu cláusula. O retorno da etapa e o do condutor
  ganham `CONTRATO MUDADO:`. (T-1100 a T-1103, AC-1100 a AC-1106)"

## Critérios de aceite

#### AC-1100 — O hash do contrato se imprime, e só o texto aprovado o muda
- Dado um plano com `## Decisões` e `## Critérios de aceite`
- Então `verificar-plano.sh --contrato <plano>` imprime uma linha, igual ao `git hash-object --stdin` do texto das duas seções com os espaços do fim de linha e os números de linha das citações tirados
- E espaço no fim de linha não muda o hash
- E texto fora das seções (contexto, execução, cabeçalho) não muda o hash
- E uma palavra mudada num AC ou num D muda o hash
- E só o número de linha de uma citação mudar não muda o hash
- E sem a seção de critérios o `--contrato` sai 1 e não imprime hash
- E o título numerado (`## 3. Decisões`) vale
- E a regra é só do título: o espaço do fim do título não impede e `### Decisões` não abre seção
- E o hash não depende do locale: `LC_ALL=C` no pipeline
- E repositório sha256 dá 64 hexadecimais

Verificação:
1. `P=docs/plans/051226-4-o-contrato-depois-da-aprovacao.md; test "$(sh pecas/scripts/verificar-plano.sh --contrato $P)" = "$(LC_ALL=C awk '/^## ([0-9]+\. )?(Decisões|Critérios de aceite|Histórias)/{p=1;print;next} /^## /{p=0} p' $P | sed 's/[[:space:]]*$//' | sed -E 's/(\.[A-Za-z]+):[0-9]+(-[0-9]+)?/\1:N/g' | git hash-object --stdin)"`
2. `P=docs/plans/051226-4-o-contrato-depois-da-aprovacao.md; T=$(mktemp); sed 's/$/  /' $P > $T; test "$(sh pecas/scripts/verificar-plano.sh --contrato $T)" = "$(sh pecas/scripts/verificar-plano.sh --contrato $P)"; s=$?; rm -f $T; test $s -eq 0`
3. `P=docs/plans/051226-4-o-contrato-depois-da-aprovacao.md; T=$(mktemp); { cat $P; echo 'linha nova na Execução'; } > $T; test "$(sh pecas/scripts/verificar-plano.sh --contrato $T)" = "$(sh pecas/scripts/verificar-plano.sh --contrato $P)"; s=$?; rm -f $T; test $s -eq 0`
4. `P=docs/plans/051226-4-o-contrato-depois-da-aprovacao.md; T=$(mktemp); awk '/^#### AC-1100/ && !f {sub(/AC-1100/,"AC-1199"); f=1} {print}' $P > $T; test "$(sh pecas/scripts/verificar-plano.sh --contrato $T)" != "$(sh pecas/scripts/verificar-plano.sh --contrato $P)"; a=$?; awk '/^- \*\*D1\./ && !f {sub(/D1/,"D9"); f=1} {print}' $P > $T; test "$(sh pecas/scripts/verificar-plano.sh --contrato $T)" != "$(sh pecas/scripts/verificar-plano.sh --contrato $P)"; d=$?; rm -f $T; test $a -eq 0 -a $d -eq 0`
5. `P=docs/plans/051226-4-o-contrato-depois-da-aprovacao.md; grep -q '[f]eature.md:21' $P; g=$?; T=$(mktemp); sed 's/[f]eature.md:21/feature.md:22/' $P > $T; test "$(sh pecas/scripts/verificar-plano.sh --contrato $T)" = "$(sh pecas/scripts/verificar-plano.sh --contrato $P)"; s=$?; rm -f $T; test $g -eq 0 -a $s -eq 0`
6. `T=$(mktemp); printf '# x\n\n## Contexto\n\nnada\n' > $T; sh pecas/scripts/verificar-plano.sh --contrato $T > /dev/null 2>&1; r=$?; rm -f $T; test $r -eq 1`
7. `P=docs/plans/051226-4-o-contrato-depois-da-aprovacao.md; T=$(mktemp); sed 's/^## Decisões/## 3. Decisões/' $P > $T; sh pecas/scripts/verificar-plano.sh --contrato $T | grep -Eq '^[0-9a-f]{40}$'; r=$?; rm -f $T; test $r -eq 0`
8. `T=$(mktemp); printf '## Critérios de aceite  \n- a\n\n### Decisões x\n- b\n' > $T; test "$(sh pecas/scripts/verificar-plano.sh --contrato $T)" = "$(printf '## Critérios de aceite\n- a\n\n### Decisões x\n- b\n' | git hash-object --stdin)"; r=$?; rm -f $T; test $r -eq 0`
9. `P=docs/plans/051226-4-o-contrato-depois-da-aprovacao.md; test "$(LC_ALL=C sh pecas/scripts/verificar-plano.sh --contrato $P)" = "$(LC_ALL=en_US.UTF-8 sh pecas/scripts/verificar-plano.sh --contrato $P)" && sh pecas/scripts/verificar.test.sh | grep -q '^ok     contrato: o pipeline roda com LC_ALL=C'`
10. `D=$(mktemp -d); git init -q --object-format=sha256 $D; V=$(pwd)/pecas/scripts/verificar-plano.sh; cp docs/plans/051226-4-o-contrato-depois-da-aprovacao.md $D/p.md; (cd $D && sh $V --contrato p.md) | grep -Eq '^[0-9a-f]{64}$'; r=$?; rm -rf $D; test $r -eq 0`

#### AC-1101 — O validador reprova o contrato mudado sem registro, e só ele
- Dado um plano com `contrato: <hash>` no cabeçalho, em qualquer status
- Quando um AC ou um D muda sem entrada em `## Mudanças de contrato`
- Então o validador sai 1 com `contrato mudou sem registro`, manda registrar a `M-` ou voltar o texto, e não diz como regravar o hash
- E com a entrada `M-` cujo `contrato:` é o hash do texto novo, o plano passa, e vale a última entrada, não o cabeçalho
- E a entrada `M-` com hash que não é o do texto reprova do mesmo jeito
- E a entrada `M-` fora do formato da D2 reprova com `registro de contrato malformado`
- E a conferência vale em qualquer status, concluído e `pronta` inclusive
- E o plano no formato do kit (`contrato:` em linha própria) e o `## ` dentro de bloco de código funcionam
- E o plano sem `contrato:` não é conferido
- E a saída dos planos de hoje não muda

Verificação:
1. `V=pecas/scripts/verificar-plano.sh; F=pecas/scripts/fixtures/plano/reprova-contrato-sem-registro.md; s=$(sh $V $F 2>&1); test $? -eq 1 && printf '%s\n' "$s" | grep -q 'contrato mudou sem registro' && printf '%s\n' "$s" | grep -q 'registre a entrada M-' && ! printf '%s\n' "$s" | grep -q -- '--contrato'`
2. `V=pecas/scripts/verificar-plano.sh; F=pecas/scripts/fixtures/plano/passa-contrato-registrado.md; sh $V $F > /dev/null && test "$(grep -o 'contrato: [0-9a-f]\{40\}' $F | head -1 | cut -c11-)" != "$(sh $V --contrato $F)"`
3. `V=pecas/scripts/verificar-plano.sh; F=pecas/scripts/fixtures/plano/passa-contrato-registrado.md; T=$(mktemp); sed 's/contrato: [0-9a-f]\{40\}$/contrato: 0000000000000000000000000000000000000000/' $F > $T; s=$(sh $V $T 2>&1); r=$?; rm -f $T; test $r -eq 1 && printf '%s\n' "$s" | grep -q 'contrato mudou sem registro'`
4. `V=pecas/scripts/verificar-plano.sh; F=pecas/scripts/fixtures/plano/reprova-contrato-registro-malformado.md; s=$(sh $V $F 2>&1); test $? -eq 1 && printf '%s\n' "$s" | grep -q 'registro de contrato malformado'`
5. `V=pecas/scripts/verificar-plano.sh; sh $V pecas/scripts/fixtures/plano/reprova-contrato-concluido-mudado.md > /dev/null 2>&1; c=$?; T=$(mktemp); sed 's/status: em-implementacao/status: pronta/' pecas/scripts/fixtures/plano/reprova-contrato-sem-registro.md > $T; sh $V $T > /dev/null 2>&1; p=$?; rm -f $T; test $c -eq 1 -a $p -eq 1`
6. `V=pecas/scripts/verificar-plano.sh; for f in passa-contrato-kit passa-contrato-bloco-de-codigo; do sh $V pecas/scripts/fixtures/plano/$f.md > /dev/null || exit 1; done`
7. `V=pecas/scripts/verificar-plano.sh; T=$(mktemp); grep -v 'contrato: [0-9a-f]\{40\}' pecas/scripts/fixtures/plano/reprova-contrato-sem-registro.md > $T; sh $V $T > /dev/null; r=$?; rm -f $T; test $r -eq 0`
8. `B=$(mktemp); R=$(git log --format=%h --grep='T-1100' | tail -1); if [ -n "$R" ]; then R=$R^; else R=HEAD; fi; git show $R:pecas/scripts/verificar-plano.sh > $B; for p in $(grep -L 'contrato: [0-9a-f]\{40\}' docs/plans/*.md); do test "$(sh $B $p 2>&1)" = "$(sh pecas/scripts/verificar-plano.sh $p 2>&1)" || { rm -f $B; exit 1; }; done; rm -f $B`

#### AC-1106 — O contrato não se burla pela linha do hash nem pela contagem
- Dado um plano que já tinha `contrato: <hash>` no git
- Então a linha `contrato: <hex>` do cabeçalho ou de uma `M-` que some ou muda reprova, com a mensagem de registrar a `M-` ou voltar o texto
- E a `M-` acrescentada passa
- E sob `intenção`, o AC com cláusula ou item de Verificação a menos que o texto aprovado reprova, e o AC que uma `M-` `dono` lista passa
- E sem git, ou com o arquivo fora do git, a conferência da história cala
- E o teste falha sem cada um desses pontos

Verificação:
1. `sh pecas/scripts/verificar.test.sh | grep -q '^ok     contrato: remover a linha contrato: do cabeçalho reprova' && sh pecas/scripts/verificar.test.sh | grep -q '^ok     contrato: mudar a linha contrato: de uma M- reprova'`
2. `sh pecas/scripts/verificar.test.sh | grep -q '^ok     contrato: acrescentar uma M- passa'`
3. `sh pecas/scripts/verificar.test.sh | grep -q '^ok     contrato: intenção com cláusula a menos reprova' && sh pecas/scripts/verificar.test.sh | grep -q '^ok     contrato: intenção com item de Verificação a menos reprova' && sh pecas/scripts/verificar.test.sh | grep -q '^ok     contrato: dono que lista o AC libera'`
4. `sh pecas/scripts/verificar.test.sh | grep -q '^ok     contrato: sem git a história não é conferida'`
5. `test "$(sh pecas/scripts/verificar.test.sh | grep -c '^ok     mutante: contrato')" -ge 6`

#### AC-1102 — A skill diz o contrato, a parada e o registro
- Então a skill traz a seção "O contrato depois da aprovação": os dois casos de mudança, a parada, o que conta como garantia a menos e a entrada `M-`
- E a skill manda gravar `contrato: <hash>` com o `status: aprovado`, e o item `Para só em` lista a mudança de contrato que tira garantia
- E o fechamento mostra ao dono a `## Mudanças de contrato` lida do arquivo, a revisão por cláusula lê o AC como ficou, e o validador roda antes de gravar `concluído`
- E o teste falha sem cada uma dessas frases

Verificação:
1. `test "$(grep -c '^### O contrato depois da aprovação' pecas/spec/SKILL.md)" -eq 1 && grep -q 'Na dúvida, é parada' pecas/spec/SKILL.md && grep -q '## Mudanças de contrato' pecas/spec/SKILL.md && python3 tests/skill-spec.test.py | grep -q '^ok     contrato: a skill traz os dois casos'`
2. `grep -q '`> contrato: <hash>`' pecas/spec/SKILL.md && grep 'Para só em' pecas/spec/SKILL.md | grep -q 'mudança de contrato que tira garantia' && python3 tests/skill-spec.test.py | grep -q '^ok     contrato: o `Para só em`'`
3. `grep -q 'lida do arquivo' pecas/spec/SKILL.md && grep -q 'Antes de gravar `concluído`' pecas/spec/SKILL.md && python3 tests/skill-spec.test.py | grep -q '^ok     contrato: o fechamento mostra'`
4. `test "$(python3 tests/skill-spec.test.py | grep -c '^ok     mutação: .*contrato')" -ge 4`

#### AC-1103 — A etapa e o condutor devolvem o contrato mudado e bloqueiam o que tira garantia
- Então o retorno da etapa traz `CONTRATO MUDADO: M-1, M-2 | nenhum` entre `SUBIDAS:` e `RESTA:`, e as regras dela trazem o contrato do plano, nos dois runtimes
- E o retorno do condutor traz a mesma linha, somada das etapas, e a parada de mudança que tira garantia
- E as peças geradas batem com a fonte
- E o teste falha sem a linha e sem a regra

Verificação:
1. `test "$(python3 tests/etapa.test.py | grep -c '^ok     .*etapa.*CONTRATO MUDADO')" -ge 2 && grep -q '^CONTRATO MUDADO: M-1, M-2 | nenhum$' pecas/claude/agents/etapa.md pecas/opencode/agents/etapa.md`
2. `test "$(python3 tests/etapa.test.py | grep -c '^ok     .*condutor.*CONTRATO MUDADO')" -ge 2 && grep -q 'CONTRATO MUDADO' pecas/claude/agents/condutor.md pecas/opencode/agents/condutor.md`
3. `python3 manutencao/gerar-agentes.py --verificar`
4. `test "$(python3 tests/etapa.test.py | grep -c '^ok     mutação: .*contrato')" -ge 4`

#### AC-1104 — A revisão e os modelos dizem o contrato
- Então o prompt da revisão por cláusula pede a revisão do AC como ficou e a linha `CONTRATO:` no retorno
- E o `feature.md` diz onde o `contrato:` mora no cabeçalho e que o AC aprovado é contrato
- E o `roteamento.md` separa o contrato de tarefa do contrato do plano
- E o teste falha sem cada uma dessas frases

Verificação:
1. `grep -q '^CONTRATO: <M-n>' pecas/spec/templates/revisao-fechamento.md && python3 tests/skill-spec.test.py | grep -q '^ok     contrato: a revisão'`
2. `grep -q 'AC aprovado é contrato' pecas/spec/templates/feature.md && python3 tests/skill-spec.test.py | grep -q '^ok     contrato: o feature.md'`
3. `grep -q 'O contrato depois da aprovação' pecas/spec/templates/roteamento.md && python3 tests/skill-spec.test.py | grep -q '^ok     contrato: o roteamento'`
4. `test "$(python3 tests/skill-spec.test.py | grep -c '^ok     mutação: .*contrato')" -ge 7`

#### AC-1105 — A documentação e o CHANGELOG dizem a regra
- Então a `DOCUMENTACAO.md` descreve o contrato depois da aprovação, o `--contrato` e o registro `M-`
- E o `CHANGELOG.md` traz a entrada sob `## Não lançado`

Verificação:
1. `grep -q '^### Depois da aprovação: o contrato do plano' docs/DOCUMENTACAO.md && grep -q -- 'verificar-plano.sh --contrato' docs/DOCUMENTACAO.md && grep -q 'M-1' docs/DOCUMENTACAO.md`
2. `awk '/^## Não lançado/{p=1;next} /^## /{p=0} p' CHANGELOG.md | grep -q 'O contrato do plano depois da aprovação'`

## Grafo de execução

```plano
limite: 3
devs: 1
depois: 071226-2-o-atrito-da-execucao
justificativa: 4 tarefas: o validador e o teste dele vêm antes porque a skill, a etapa e a doc citam o comando e o formato dele; depois as três peças de texto abrem juntas, em arquivos disjuntos
motivo_serial: a etapa 1 é o validador, que define o hash e o registro (o contrato-do-plano) que as três tarefas de texto citam

### T-1100 — O validador imprime o hash, reprova o contrato mudado sem registro e a linha do hash regravada [pendente]
- refs: AC-1100, AC-1101, AC-1106
- depende: -
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh, pecas/scripts/fixtures/plano/passa-contrato-registrado.md, pecas/scripts/fixtures/plano/passa-contrato-kit.md, pecas/scripts/fixtures/plano/passa-contrato-bloco-de-codigo.md, pecas/scripts/fixtures/plano/reprova-contrato-sem-registro.md, pecas/scripts/fixtures/plano/reprova-contrato-registro-malformado.md, pecas/scripts/fixtures/plano/reprova-contrato-concluido-mudado.md
- possui: contrato-do-plano
- le: -
- justificativa_pleno: as seis fixtures são arquivos curtos de um caso cada, e só se escrevem depois que o validador existe, porque cada uma traz o hash que ele imprime; separá-las numa tarefa do mecânico partiria a prova ao meio
- contexto: D1, D2 e D3; pecas/scripts/verificar-plano.sh:35-36 (`validar()` e o awk), :161-166 (o BEGIN), :170-185 (a cerca de código e o `curac`), :567-568 (a saída FALHA), :628-653 (o laço dos argumentos: o `--contrato` entra aqui; o 051226-2 já pôs aí o `--ids`, o `--donos` e a leitura da linha de status do plano, que se reusa) e :1-17 (o uso e o "awk POSIX"); pecas/scripts/verificar.test.sh:28-77 (`conferir`), :99-113 (o laço das fixtures de plano, que exige `<!-- espera: ... -->` em toda fixture, as `passa-` também), :119-130 (`degrau_caso`), :146 (o `cp` para um projeto temporário) e `repo_descartavel` (ache com `grep -n`, é o que monta um repositório git temporário para os casos de história); os casos de contrato imprimem `ok     contrato: <nome>` e os mutantes `ok     mutante: contrato: <nome>`, com os nomes que o AC-1100 e o AC-1106 citam (o harness de hoje só imprime a soma, então esses casos ganham a linha `ok`); molde de fixture em pecas/scripts/fixtures/plano/passa-retomada.md (feature com `> status: em-implementacao`); a `passa-contrato-kit.md` tem o cabeçalho do plano do kit (`> … · status: aprovado …` e `> contrato: <hash>` em linha própria), a `passa-contrato-bloco-de-codigo.md` tem `## ` dentro de bloco de código numa seção do hash, a `reprova-contrato-concluido-mudado.md` tem `> status: implementada` e texto mudado, e a de feature usa `pronta` onde um teste precisa de status fora de execução; `git hash-object --stdin` roda fora de repositório (`printf 'a\nb\n' | git hash-object --stdin` dá 422c2b7ab3b3c668038da977e4e93a5fc623169c, conferido em 05/12/2026); `sed 's/[[:space:]]*$//'` e não `\t`, por causa do BSD sed
- prova: os dez itens do AC-1100, os oito do AC-1101 e os cinco do AC-1106 passam; a `passa-contrato-registrado.md` traz um `contrato:` de cabeçalho velho e uma entrada `M-1` com o hash do texto de hoje; toda fixture traz `<!-- espera: ... -->` com o trecho da mensagem; um caso e um mutante para cada ponto: sem o `LC_ALL=C`, sem o `s/[[:space:]]*$//`, sem a troca do número de linha, sem a conferência do hash (a `reprova-contrato-sem-registro` sai 0), sem o olhar no `git log -p` (a linha removida passa), sem a contagem de cláusulas e de itens (o AC encolhido passa) e com a seção de critérios ausente gravando o hash do vazio
- verifica: for a in AC-1100 AC-1101 AC-1106; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/051226-4-o-contrato-depois-da-aprovacao.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar-plano.sh docs/plans/051226-4-o-contrato-depois-da-aprovacao.md && sh pecas/scripts/verificar-plano.sh docs/plans/051226-5-o-custo-da-etapa.md
- executor: pleno
- decidir: trava: onde roda a conferência do hash, da linha regravada e da contagem (no awk do plano, ou num passo em sh depois dele, com `git hash-object` e `git log -p`) e como se acha o cabeçalho, sem mudar a saída dos planos que não têm `contrato:`

### T-1101 — A skill, a revisão e os modelos dizem o contrato [pendente]
- refs: AC-1102, AC-1104
- depende: T-1100
- escreve: pecas/spec/SKILL.md, pecas/spec/templates/feature.md, pecas/spec/templates/roteamento.md, pecas/spec/templates/revisao-fechamento.md, tests/skill-spec.test.py
- possui: -
- le: contrato-do-plano
- contexto: os textos S, R, F e O de `## Texto decidido`, e a D1 e a D4; ache cada trecho pela frase citada: o 051226-2 mexeu em `pecas/spec/SKILL.md` (a seção "Conduzir a fase" tem hoje o `Para só em` em `:150`, o `Por cláusula` em `:160`) e em `pecas/spec/templates/roteamento.md` (a linha da Calibração está em `:179`); o molde do caso e da mutação é `aprovacao_vira_status` e a mutação dela (tests/skill-spec.test.py:174-178 e :525-526), com `paragrafo` (`:68`) e o recorte `CONDUTOR` (`:64`); os casos novos se chamam `contrato: a skill traz os dois casos…`, `contrato: o `Para só em`…`, `contrato: o fechamento mostra…`, `contrato: a revisão…`, `contrato: o feature.md…` e `contrato: o roteamento…`, e as mutações começam por `mutação: sem … contrato` (uma por frase que a prova cita, 7 ao todo); o caso de hoje que exige "ROTEAMENTO … RESTA" colado (`retorno_com_roteamento`, `:675` e `:696`) segue verde porque a linha `CONTRATO:` vai antes do `ROTEAMENTO:`
- prova: `python3 tests/skill-spec.test.py` sai 0 com os seis casos e as sete mutações; `python3 tests/manifesto.test.py` segue verde (os templates mudaram de texto, não de lugar); os itens dos AC-1102 e AC-1104 saem 0
- verifica: for a in AC-1102 AC-1104; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/051226-4-o-contrato-depois-da-aprovacao.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && python3 tests/manifesto.test.py
- executor: mecanico
- decidir: -

### T-1102 — A etapa e o condutor devolvem o contrato mudado [pendente]
- refs: AC-1103
- depende: T-1100
- escreve: manutencao/agentes/etapa.md, pecas/claude/agents/etapa.md, pecas/opencode/agents/etapa.md, manutencao/agentes/condutor.md, pecas/claude/agents/condutor.md, pecas/opencode/agents/condutor.md, tests/etapa.test.py
- possui: -
- le: contrato-do-plano
- contexto: os textos E e C de `## Texto decidido`, e a D1 e a D4; a fonte é manutencao/agentes/etapa.md (o `## Retorno` está em `:41-52`, a linha `SUBIDAS:` em `:50`, o último item de regras é o 13) e as peças saem de `python3 manutencao/gerar-agentes.py`, nunca à mão; o condutor e as peças dele são da T-902 do 051226-2 (se faltarem, o 051226-2 não terminou: parar e reportar); o molde do caso e da mutação é `subidas_no_retorno` com `SUBIDAS` (tests/etapa.test.py:113 e :137-151), o laço `for rt in ("claude", "opencode")` de `:215` e a mutação de `:251-253`; `PECA` (`:153`) lê as duas peças da etapa, e o condutor entra com a mesma leitura (`ler(f"pecas/{rt}/agents/condutor.md")`); os casos novos se chamam `<runtime>: o retorno da etapa traz CONTRATO MUDADO entre SUBIDAS e RESTA`, `<runtime>: a etapa bloqueia o contrato que tira garantia`, `<runtime>: o retorno do condutor traz CONTRATO MUDADO` e `<runtime>: o condutor para na mudança de contrato que tira garantia`, e quatro mutações que começam por `mutação: sem … contrato`
- prova: `python3 tests/etapa.test.py` sai 0, com os casos nos dois runtimes e as mutações; `python3 manutencao/gerar-agentes.py --verificar` sai 0; mutante: a linha `CONTRATO MUDADO` depois de `RESTA:` reprova; os itens do AC-1103 saem 0
- verifica: python3 manutencao/gerar-agentes.py && for a in AC-1103; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/051226-4-o-contrato-depois-da-aprovacao.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && python3 tests/agentes.test.py
- executor: mecanico
- decidir: -

### T-1103 — A documentação e o CHANGELOG [pendente]
- refs: AC-1105
- depende: T-1100
- escreve: docs/DOCUMENTACAO.md, CHANGELOG.md
- possui: -
- le: contrato-do-plano
- contexto: os textos X e L de `## Texto decidido`; ache o lugar pela frase: a subseção entra antes de `### Frentes: uma feature, um ou mais devs` (hoje `:458`, em "O fluxo de trabalho"), a tabela dos verificadores está em `:823` e o `## Não lançado` do CHANGELOG em `:7`; o 051226-2 e o 051226-1 também escreveram nos dois arquivos
- prova: os dois greps do AC-1105; o CHANGELOG traz uma entrada só
- verifica: grep -q '^### Depois da aprovação: o contrato do plano' docs/DOCUMENTACAO.md && awk '/^## Não lançado/{p=1;next} /^## /{p=0} p' CHANGELOG.md | grep -q 'O contrato do plano depois da aprovação'
- executor: mecanico
- decidir: -
```

## Mudanças de contrato

## Comunicados

## Execução
