# O atrito da execução: a negação que se evita, a busca que passa, a descida do pleno medida, a parada que vai ao dono e a remoção que não quebra o plugin

> **Conferência adiada para a vez deste plano: na frente da fila, 1 juiz de direção antes da aprovação (regra de 06/12/2026).**
>
> 07/12/2026 · kit `prumo` · arquivo vivo · status: arquivado em 08/12/2026, a T-1703 (o medidor conta a descida do pleno ao mecanico) é candidata a um plano próprio depois do 081226 · devs: 1 ·
> depois: 081226-nenhum-termo-chega-ao-github (formal no campo `depois:` do bloco `plano`. Ordem do dono em 08/12/2026: o 081226
> entra na frente; este plano segue o 071226 e roda antes do 051226-4 e do 051226-6) ·
> Nasce dos pontos (a) a (f) ao dono do [051226-5](051226-5-o-custo-da-etapa.md), validados em 07/12/2026 sobre eeb38f3.
> Ganha em 07/12/2026 a D8, pedido do dono depois da parada da T-1604 do 071226, e a D9, ponto da execução do 071226,
> com prova.

pode sair: sim — proposto, nada executado

## Contexto

O 051226-5 mediu 16 negações em 11 etapas. A trava-escrita barrou 6 delas (par A): a etapa marcou `[concluida]` com
`sed -i`, e dentro de subagente o Bash não escreve arquivo do projeto. O safety-net barrou 4 buscas recursivas (par C)
que alcançavam arquivo protegido. A negação 9 foi um `shutil.rmtree(` no corpo de um heredoc, e a negação 1 veio do
modo automático do runtime, contra uma resposta de 3 chamadas. O mesmo estudo achou zero descidas do pleno ao mecanico
em 20 subagentes pleno, e a causa do lote ficou `mistas` (51226-5:200-202).

Validação de 07/12/2026, sobre eeb38f3, rodando os hooks:
- (b) segue: `sed -i` da etapa no plano sai 2 na trava-escrita; o mesmo arquivo pelo `Edit` passa.
- (c) o safety-net acerta: a fixture `BLOQUEIA grep -rln X --include=* {ARVORE}` passa no harness (324 de 324), então
  `--include=*` não estreita; o que falta é a instrução dizer como buscar.
- (d) não se reproduz: `cat >> tests/atualizar-caracterizacao.test.py <<'E'`, com `shutil.rmtree(` no corpo, sai 0; o
  heredoc do `python3 -` com a mesma chamada sai 2.
- (e) nenhum hook do kit emite a negação do modo automático; o item Lote de `operacao-barata.md` não tem exceção.
- (f) o `medir-consumo.py` não conta a descida do pleno, e o validador não avisa sobre ela.
- Nenhum commit desde 06/12/2026 trata desses pontos (`git log --since=2026-12-06` nos hooks, no medidor e nas peças).

## Fora de escopo

- O (d): não se reproduz (validação acima). Volta se aparecer numa medida.
- A trava-frente que barra menção e escrita no mesmo Bash (051226-2:1854): não está entre as 16 negações medidas; fica
  como está até aparecer numa medida.
- A etapa devolver a sobra repetitiva ao mecanico (opção 3 do ponto (f)): a divisão é do plano (D6), não da execução.
- O `tarefas_da_sessao` que não acha a tarefa num `git commit -F` (menor do ponto (e)).
- Mudar o aviso de lote para a etapa e o condutor (ramo 1 do 051226-5): a causa é `mistas` (D1).
- O limite de tempo do Bash no OpenCode, que cortaria a etapa longa da cadeia pelo `opencode run` (ponto da execução do
  071226, sem medida): entra num plano se o fechamento do 071226 trouxer a medida; sem ela, fica dispensado.

## Decisões

- **D1. A causa mista não muda o lote.** Metade das respostas de uma ferramenta na etapa era independente (79 de 164 na
  leitura à mão): calar o aviso para a etapa perderia o acerto dessa metade. Os ramos do 051226-5 ficam como estão, e o
  ponto (a) fecha aqui; o desperdício certo, as negações, se ataca nas D2 a D5.
- **D2. A marca e a edição do plano dentro do subagente vão pelo `Edit`.** A etapa e a skill dizem o meio onde mandam
  marcar `[concluida]` (textos E e S). A trava-escrita fica como está: ela acerta, e a mensagem dela já diz Edit ou Write.
- **D3. Os executores dizem como buscar.** Busca recursiva vai numa pasta do código ou com pathspec (texto B). O
  safety-net fica, e uma fixture prende que `--include=*` não estreita.
- **D4. O (d) fecha sem mudança:** a validação de 07/12/2026 mostra o heredoc de `cat` passando e o de interpretador
  barrado, como o comentário do hook manda.
- **D5. O lote tem a exceção da chamada que o runtime pede sozinha** (texto L): a negação do modo automático não é desvio
  do lote, e a regra não manda reenviar no mesmo lote.
- **D6. A descida do pleno se mede, e o plano a prevê.** O medidor conta as chamadas do pleno ao mecanico e ao
  levantamento, por fase: `descidas do pleno: N em M subagente(s) pleno`. O validador avisa a tarefa pendente do pleno
  que escreve 4 caminhos ou mais (pasta conta como um): `pleno escreve N arquivos: a decisão no pleno e a repetição no
  mecanico, em duas tarefas`. A classe `pleno-com-repeticao` entra no catálogo. A comparação da T-910 inteira e dividida
  fica dispensada: a divisão passa a nascer no plano.
- **D7. Quem decidiu.** A sessão do dono, em 07/12/2026, com a decisão delegada pelo dono ("vc é o dono"); a ordem da
  fila também.
- **D8. A parada por erro no plano vai ao dono num prompt pronto, com a prova e sem proposta.** Pedido do dono em
  07/12/2026, depois da parada da T-1604 do 071226: o executor deixou o comunicado, mas terminou propondo a emenda ao
  humano e pedindo para aplicá-la "como decisão sua". A regra de hoje pede a proposta ("a linha `MONTAGEM:` e a correção
  proposta, em texto, vão ao dono", em `pecas/spec/SKILL.md:169` e `pecas/spec/templates/roteamento.md:143`), e a peça
  `etapa` diz "Quem corrige a origem é a sessão" (`manutencao/agentes/etapa.md:43`), o que vale quando a sessão é a do
  dono, mas não quando outro dev executa. Fica assim: quem executa manda a prova (num critério, o que ele deixa passar e o
  que pega sem dever), sem propor a correção nem pedir para aplicá-la; o juiz segue mandando a correção proposta, que é o
  papel dele (`pecas/spec/templates/juiz.md:41`); quem corrige a origem é o dono do plano; e a parada termina num prompt
  endereçado ao dono do plano, num bloco de código, pronto para colar, com a linha `MONTAGEM:`, a prova, as tarefas paradas e o commit do
  comunicado. Num projeto de uma sessão só, o dono é o humano, e o prompt é a resposta a ele. O bloco de
  código é pedido do dono em 07/12/2026: fora dele, a cópia do chat perde os números, os marcadores e as crases.
  Toda mensagem que o humano leva a outra sessão segue a mesma forma, a que o executor do 071226 usou nas paradas: a
  linha de quem lê, o resumo curto ao humano e o texto inteiro num bloco de código no fim (texto P4). Pedido do dono no
  mesmo dia: "isso deveria ser padrão do prumo, não memória de cada um".
- **D9. A remoção com o plugin do OpenCode editado guarda as travas que ele chama.** Ponto da execução do 071226, com
  prova no levantamento de 07/12/2026: o plugin chama a `trava-frente.py` e a `trava-aprovacao.py`
  (`pecas/opencode/plugins/safety-net.js:157-158`) e lança erro quando a trava falta (`:138-139`). Com o plugin editado,
  a remoção o guarda junto da lista `DO_PLUGIN` (`instalador/remocao.py:53`: `safety-net.sh`, `trava-pleno.py` e o
  `settings`), que não tem as duas travas, e o caso do plugin editado (`tests/remocao.test.py:467-480`) não as tem na
  fixture: depois de remover, o OpenCode barraria toda escrita pelo `edit`, pelo `write` e pelo `apply_patch`. Com o plugin
  igual ao do kit, tudo sai (`tests/portas.test.sh:203-206`). A correção guarda o que o plugin chama e o que isso precisa
  para rodar, e um caso tira do próprio plugin os caminhos de `.claude/hooks/` que ele chama, para a próxima trava não
  repetir a falha.
- **D10. O critério que separa arquivos cita o levantamento dos dois lados.** O MONTAGEM nova da T-1604 do 071226
  (comunicado C-071226-1732) vira a classe `criterio-sem-inventario` do catálogo, de sentido (`juiz`): o plano que define
  um critério para separar arquivos cita o que ele pega e o que ele poupa, com o comando que os lista; sem isso, o juiz de
  direção aponta. Exemplo: a D3 do 071226 marcava o modelo de projeto pelo `<NOME DO PROJETO>`, que nenhum modelo traz e
  seis testes do kit trazem como dado (emenda 1 do 071226). O MONTAGEM nova C-071226-1944, da T-1603, vira a classe
  `trava-com-porta-aberta`, com o caso da T-1611 do 071226 como checagem: a trava nova cobre toda ferramenta de escrita.

## Texto decidido

**E. A peça etapa** (`manutencao/agentes/etapa.md`, item "Commitar tarefa por tarefa"): depois de "com a tarefa marcada
`[concluida]` no bloco da feature", somar " (com o Edit: dentro de subagente o Bash não escreve arquivo do projeto, e a
`trava-escrita` barra o `sed -i`)".

**S. A skill** (`pecas/spec/SKILL.md`, item "Commitar tarefa por tarefa"): depois de "a tarefa marcada `[concluida]` no
bloco", somar " (com o Edit, nunca `sed -i`: a `trava-escrita` barra a escrita pelo Bash dentro de subagente)".

**B. Os executores** (`manutencao/agentes/mecanico.md`, `pleno.md` e `levantamento.md`, no trecho de como trabalhar):
"Busca recursiva vai numa pasta do código (`grep -rn PADRÃO pasta/`) ou com pathspec (`git grep -n PADRÃO -- pasta`): na
raiz ela alcança arquivo protegido e o safety-net barra, e `--include=*` não estreita."

**L. O lote** (`pecas/spec/templates/operacao-barata.md`, fim do item 1, "Lote"): "A exceção é a chamada que o runtime
nega e pede sozinha: ela vai sozinha, e isso não é desvio do lote."

**C. O catálogo** (`pecas/spec/templates/erros-de-montagem.md`), classes novas no formato das outras:
`pleno-com-repeticao`: a tarefa do pleno escreve 4 caminhos ou mais e junta a decisão e a repetição no degrau caro.
Checagem: o caso `pleno-com-repeticao-avisa`; Caso: `pecas/scripts/verificar.test.sh` (aviso). Exemplo: o ponto (f) do
051226-5, zero descidas em 20 subagentes pleno.

`criterio-sem-inventario`: o plano define um critério que separa arquivos (o que uma checagem pega, o que uma regra
alcança) sem o comando que lista o que ele pega e o que ele poupa, e o critério erra nos dois sentidos. Checagem: `juiz`
(de sentido: o juiz de direção confere a lista dos dois lados). Exemplo: a D3 do 071226, que marcava o modelo de projeto
pelo `<NOME DO PROJETO>`: nenhum dos cinco modelos o traz, e seis testes do kit o trazem como dado (emenda 1 do 071226).

`trava-com-porta-aberta`: a decisão de uma trava lista menos ferramentas de escrita do que as que existem, e a escrita
passa pela que ficou de fora. Checagem: o caso `toda ferramenta de ESCRITA passa pela trava-aprovacao`; Caso:
`pecas/opencode/plugins/safety-net.test.mjs`. Exemplo: a D6 do 071226 cobria o edit e o write no OpenCode, e o apply_patch
passava o plano a `status: aprovado` sem o validador (emenda 2 do 071226).

**X. A documentação** (`docs/DOCUMENTACAO.md`): no parágrafo do `medir-consumo.py`, "O relatório traz `descidas do
pleno: N em M subagente(s) pleno`: quantas vezes o pleno passou a repetição ao mecanico ou ao levantamento."; e na
seção do erro de montagem, "O pleno que escreve 4 caminhos ou mais avisa (`pleno-com-repeticao`): a decisão fica no pleno
e a repetição vai ao mecanico, em outra tarefa."

**P1. A regra de quem corrige** (`pecas/spec/SKILL.md`, item "Quem corrige" de "Erro de montagem", e a frase igual no
`pecas/spec/templates/roteamento.md`, na seção do erro de montagem): trocar "a linha `MONTAGEM:` e a correção proposta,
em texto, vão ao dono, que corrige o plano; quem executa não edita Contratos, AC, `escreve`, `depende` nem decisões do
plano. Se o achado bloqueia, a tarefa afetada para e o humano é avisado;" por "a linha `MONTAGEM:` vai ao dono do plano,
que corrige o plano: o juiz manda junto a correção proposta, em texto, e quem executa manda a prova (arquivo:linha, ou
comando e saída; num critério, o que ele deixa passar e o que pega sem dever), sem propor a correção nem pedir para
aplicá-la; quem executa não edita Contratos, AC, `escreve`, `depende` nem decisões do plano. Se o achado bloqueia, a
tarefa afetada para, e a resposta ao humano termina num prompt endereçado ao dono do plano, num bloco de código, pronto para colar, com a
linha `MONTAGEM:`, a prova, as tarefas paradas e o commit do comunicado;"

**P2. A peça etapa** (`manutencao/agentes/etapa.md`, item "Erro de montagem"): trocar "Quem corrige a origem é a sessão,
e a tarefa só segue depois disso;" por "Quem corrige a origem é o dono do plano, a quem a sessão leva o caso, com a prova
e sem proposta de correção; a tarefa só segue depois disso;"

**P3. A peça condutor** (`manutencao/agentes/condutor.md`, item "Paradas"): depois de "Fora disso, seguir até fechar a
fase.", somar " Na parada por erro no plano, a resposta termina num prompt endereçado ao dono do plano, num bloco de código, pronto para
colar, com a linha `MONTAGEM:`, a prova, as tarefas paradas e o commit do comunicado, sem propor a correção nem pedir
para aplicá-la."

**P4. A mensagem para outra sessão** (`pecas/spec/SKILL.md`, parágrafo novo depois de "Comunicados entre frentes", com o
título em negrito como os vizinhos): "**Mensagem para outra sessão.** O que o humano leva a outra sessão (o prompt da
parada ao dono, a resposta do dono a quem executa, o recado a outra frente) fecha a resposta num bloco de código, pronto
para colar. A resposta abre com a linha de quem lê (`Escrito para: o dono do plano`, por exemplo) e um resumo curto ao
humano, fora do bloco; dentro, o texto inteiro: o plano, o commit da `desenv`, os itens numerados, cada um com a prova
(arquivo:linha, ou comando e saída), e o próximo passo. Fora do bloco, a cópia do chat perde os números, os marcadores e
as crases."

**L2. O CHANGELOG**, em `## Não lançado`: "- **O atrito da execução.** A etapa marca a tarefa com o Edit, os executores
buscam numa pasta ou com pathspec, e o lote aceita a chamada que o runtime pede sozinha; o medidor conta as descidas do
pleno, e o validador avisa o pleno que escreve 4 caminhos ou mais (`pleno-com-repeticao`); o catálogo ganha `criterio-sem-inventario`, de sentido, e `trava-com-porta-aberta`; a parada por erro no plano termina num prompt
ao dono, com a prova e sem proposta de quem executa, e toda mensagem para outra sessão vai num bloco de código, com a
linha de quem lê e o resumo fora dele; e a remoção com o plugin do OpenCode editado guarda as travas que
ele chama. (plano 071226-2)"

## Critérios de aceite

#### AC-1700 — A etapa e a skill dizem o meio da marca
- Então `manutencao/agentes/etapa.md` traz o texto E, e `pecas/spec/SKILL.md` o texto S
- E as peças geradas da etapa trazem o texto E

Verificação:
1. `grep -qF 'com o Edit: dentro de subagente' manutencao/agentes/etapa.md && grep -qF 'com o Edit, nunca' pecas/spec/SKILL.md`
2. `grep -qF 'com o Edit: dentro de subagente' pecas/claude/agents/etapa.md && python3 manutencao/gerar-agentes.py --verificar`
3. `python3 tests/etapa.test.py && python3 tests/skill-spec.test.py`

#### AC-1701 — Os executores dizem como buscar, e o --include=* segue barrado
- Então as fontes do mecanico, do pleno e do levantamento trazem o texto B, e as peças geradas também
- E o safety-net barra `grep -rln X --include=* {ARVORE}`, numa fixture nova

Verificação:
1. `for a in mecanico pleno levantamento; do grep -qF 'na raiz ela alcança arquivo protegido' manutencao/agentes/$a.md || exit 1; done`
2. `python3 manutencao/gerar-agentes.py --verificar && python3 tests/agentes.test.py`
3. `grep -qF -- '--include=* {ARVORE}' pecas/claude/hooks/safety-net.fixtures.txt && sh pecas/claude/hooks/safety-net.test.sh`

#### AC-1702 — O lote tem a exceção da chamada que o runtime pede sozinha
- Então o item Lote de `pecas/spec/templates/operacao-barata.md` traz o texto L

Verificação:
1. `grep -qF 'a chamada que o runtime nega e pede sozinha' pecas/spec/templates/operacao-barata.md`

#### AC-1703 — O medidor conta as descidas do pleno
- Dado um transcrito em que um subagente pleno chama o mecanico uma vez
- Então o relatório do `medir-consumo.py` traz `descidas do pleno: 1 em 1 subagente(s) pleno`
- E sem chamada do pleno a outro executor, a linha diz 0

Verificação:
1. `grep -q descidas-do-pleno pecas/claude/medir-consumo.test.py && python3 pecas/claude/medir-consumo.test.py`
2. `grep -qF 'descidas do pleno:' pecas/claude/medir-consumo.py`

#### AC-1704 — O validador avisa o pleno que escreve muitos caminhos, e o catálogo tem a classe
- Dado uma tarefa pendente com `executor: pleno` cujo `escreve` tem 4 caminhos ou mais
- Então sai AVISO `pleno escreve N arquivos: a decisão no pleno e a repetição no mecanico, em duas tarefas`
- E o catálogo traz a classe `pleno-com-repeticao`, com a checagem e o caso do texto C
- E o catálogo traz a classe `criterio-sem-inventario`, com `Checagem: juiz` e o exemplo do texto C
- E o catálogo traz a classe `trava-com-porta-aberta`, com a checagem e o caso do texto C

Verificação:
1. `grep -q pleno-com-repeticao-avisa pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
2. `grep -q pleno-com-repeticao pecas/spec/templates/erros-de-montagem.md && python3 tests/montagem.test.py`
3. `grep -q '^### criterio-sem-inventario' pecas/spec/templates/erros-de-montagem.md`
4. `grep -q '^### trava-com-porta-aberta' pecas/spec/templates/erros-de-montagem.md && python3 tests/montagem.test.py`
5. `sh pecas/scripts/verificar-plano.sh docs/plans/071226-2-o-atrito-da-execucao.md`

#### AC-1705 — A documentação e o CHANGELOG
- Então o `docs/DOCUMENTACAO.md` traz o texto X, e o `CHANGELOG.md` uma entrada só, o texto L2, em `## Não lançado`

Verificação:
1. `grep -qF 'descidas do' docs/DOCUMENTACAO.md && grep -qF pleno-com-repeticao docs/DOCUMENTACAO.md`
2. `awk '/^## Não lançado/{p=1;next} /^## v/{p=0} p' CHANGELOG.md | grep -qF pleno-com-repeticao`

#### AC-1706 — A parada por erro no plano vai ao dono num prompt pronto, com a prova e sem proposta
- Dado a `SKILL.md`, o `roteamento.md`, a peça `etapa` e a peça `condutor`, nas fontes e nas geradas
- Então a skill e o roteamento dizem que quem executa manda a prova sem propor a correção nem pedir para aplicá-la, e
  que o juiz segue mandando a correção proposta (texto P1)
- E a peça `etapa` diz que quem corrige a origem é o dono do plano (texto P2)
- E a skill e a peça `condutor` dizem que a parada por erro no plano termina num prompt endereçado ao dono do plano,
  num bloco de código, pronto para colar (textos P1 e P3)
- E a skill diz a forma de toda mensagem para outra sessão: a linha de quem lê, o resumo fora do bloco e o texto inteiro
  num bloco de código no fim (texto P4)

Verificação:
1. `for f in pecas/spec/SKILL.md pecas/spec/templates/roteamento.md; do grep -qF 'sem propor a correção nem pedir para aplicá-la' "$f" && grep -qF 'o juiz manda junto a correção proposta' "$f" || exit 1; done && python3 tests/juiz-regra.test.py`
2. `for f in manutencao/agentes/etapa.md pecas/claude/agents/etapa.md pecas/opencode/agents/etapa.md; do grep -qF 'Quem corrige a origem é o dono do plano' "$f" || exit 1; done && python3 tests/etapa.test.py`
3. `for f in pecas/spec/SKILL.md manutencao/agentes/condutor.md pecas/claude/agents/condutor.md pecas/opencode/agents/condutor.md; do grep -qF 'prompt endereçado ao dono do plano' "$f" && grep -qF 'num bloco de código' "$f" || exit 1; done`
4. `grep -qF '**Mensagem para outra sessão.**' pecas/spec/SKILL.md && grep -qF 'Escrito para:' pecas/spec/SKILL.md && python3 tests/skill-spec.test.py`

#### AC-1707 — A remoção com o plugin do OpenCode editado guarda as travas que ele chama
- Dado um projeto com o kit no OpenCode e o `.opencode/plugins/safety-net.js` editado
- Então a remoção guarda, com o plugin, todo arquivo de `.claude/hooks/` que ele chama (hoje a `trava-frente.py` e a
  `trava-aprovacao.py`, além dos da lista `DO_PLUGIN`) e o que esses arquivos precisam para rodar
- E, depois da remoção, uma escrita comum passa por cada trava que ficou, chamada como o plugin a chama, com saída 0
- E um caso tira do próprio `safety-net.js` os caminhos de `.claude/hooks/` que ele chama e reprova se algum falta no que
  a remoção guarda

Verificação:
1. `python3 tests/remocao.test.py`
2. `for c in 'plugin editado: guarda as travas que ele chama' 'plugin editado: a escrita comum passa depois de remover' 'o plugin só chama o que a remoção guarda'; do grep -qF -- "$c" tests/remocao.test.py || exit 1; done`
3. `sh tests/portas.test.sh`

## Grafo de execução

```plano
limite: 3
devs: 1
depois: 081226-nenhum-termo-chega-ao-github
justificativa: 8 tarefas; abrem juntas as que escrevem arquivos disjuntos (a etapa e a skill, o lote, o medidor, o validador, a remoção); os executores esperam a etapa, e a regra da parada espera os executores, porque o gerar-agentes.py refaz todas as peças geradas; a documentação vem por último porque descreve o que as outras deixam

### T-1700 — A etapa e a skill dizem o meio da marca [pendente]
- refs: AC-1700
- depende: -
- escreve: manutencao/agentes/etapa.md, pecas/claude/agents/etapa.md, pecas/opencode/agents/etapa.md, pecas/spec/SKILL.md, tests/etapa.test.py, tests/skill-spec.test.py
- possui: -
- le: -
- contexto: os textos E e S de `## Texto decidido`; ache os trechos pela frase "Commitar tarefa por tarefa" nos dois arquivos e some depois da frase citada, sem trocar o que já está (os testes prendem frases de hoje); as peças geradas saem do `python3 manutencao/gerar-agentes.py`
- prova: os itens do AC-1700
- verifica: for a in AC-1700; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-2-o-atrito-da-execucao.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/071226-2-o-atrito-da-execucao.md
- executor: mecanico
- decidir: -

### T-1701 — Os executores dizem como buscar, e a fixture prende o --include=* [pendente]
- refs: AC-1701
- depende: T-1700
- motivo_depende: o `gerar-agentes.py` refaz todas as peças geradas; rodado junto com a T-1700, uma tarefa gravaria a peça da outra
- escreve: manutencao/agentes/mecanico.md, manutencao/agentes/pleno.md, manutencao/agentes/levantamento.md, pecas/claude/agents/mecanico.md, pecas/claude/agents/pleno.md, pecas/claude/agents/levantamento.md, pecas/opencode/agents/mecanico.md, pecas/opencode/agents/pleno.md, pecas/opencode/agents/levantamento.md, pecas/claude/hooks/safety-net.fixtures.txt
- possui: -
- le: -
- contexto: o texto B de `## Texto decidido`, no trecho das fontes que diz como o executor trabalha; as peças geradas saem do `python3 manutencao/gerar-agentes.py`; a fixture `BLOQUEIA grep -rln X --include=* {ARVORE}` entra no bloco das buscas recursivas do `safety-net.fixtures.txt`, junto da `PASSA grep -rn X {ARVORE} --include=*.php`, com uma linha de comentário dizendo que `--include=*` não estreita (D3)
- prova: os itens do AC-1701
- verifica: for a in AC-1701; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-2-o-atrito-da-execucao.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/071226-2-o-atrito-da-execucao.md
- executor: mecanico
- decidir: -

### T-1702 — O lote tem a exceção da chamada que o runtime pede sozinha [pendente]
- refs: AC-1702
- depende: -
- escreve: pecas/spec/templates/operacao-barata.md
- possui: -
- le: -
- contexto: o texto L de `## Texto decidido`, no fim do item 1 ("Lote") do `operacao-barata.md`
- prova: o item do AC-1702
- verifica: for a in AC-1702; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-2-o-atrito-da-execucao.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/071226-2-o-atrito-da-execucao.md
- executor: mecanico
- decidir: -

### T-1703 — O medidor conta as descidas do pleno [pendente]
- refs: AC-1703
- depende: -
- escreve: pecas/claude/medir-consumo.py, pecas/claude/medir-consumo.test.py
- possui: -
- le: -
- justificativa_pleno: o medidor lê os transcritos por subagente, e contar a chamada do pleno a outro executor pede ler como ele separa os subagentes e as chamadas de cada um
- contexto: D6; a linha do relatório é `descidas do pleno: N em M subagente(s) pleno`, ao lado da delegação que o relatório já imprime; o caso novo `descidas-do-pleno` no molde dos casos do `medir-consumo.test.py`, com um transcrito em que o pleno chama o mecanico uma vez e outro sem chamada
- prova: os itens do AC-1703; os casos de hoje do medidor passam
- verifica: for a in AC-1703; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-2-o-atrito-da-execucao.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/071226-2-o-atrito-da-execucao.md
- executor: pleno
- decidir: código não lido: onde o medidor separa os subagentes pelo tipo e conta as chamadas de cada um a outro agente

### T-1704 — O validador avisa o pleno que escreve muitos caminhos, e o catálogo tem a classe [pendente]
- refs: AC-1704
- depende: -
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh, pecas/spec/templates/erros-de-montagem.md
- possui: -
- le: -
- contexto: D6, D10 e o texto C, com as três classes; o aviso sai por tarefa pendente com `executor: pleno` e 4 caminhos ou mais no `escreve` (pasta conta como um), com o texto do AC-1704, perto do aviso "pleno em N de M tarefas abertas" do `verificar-plano.sh`; o caso `pleno-com-repeticao-avisa` no `verificar.test.sh`, com uma tarefa de 4 caminhos que avisa e uma de 3 que não avisa
- prova: os itens do AC-1704; os planos abertos passam sem FALHA nova
- verifica: for a in AC-1704; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-2-o-atrito-da-execucao.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/071226-2-o-atrito-da-execucao.md
- executor: mecanico
- decidir: -

### T-1706 — A parada por erro no plano vai ao dono num prompt pronto, e a mensagem para outra sessão tem forma [pendente]
- refs: AC-1706
- depende: T-1701
- motivo_depende: a `SKILL.md` e a peça `etapa` passam antes pela T-1700, e o `gerar-agentes.py` refaz todas as peças geradas na T-1700 e na T-1701
- escreve: pecas/spec/SKILL.md, pecas/spec/templates/roteamento.md, manutencao/agentes/etapa.md, manutencao/agentes/condutor.md, pecas/claude/agents/etapa.md, pecas/opencode/agents/etapa.md, pecas/claude/agents/condutor.md, pecas/opencode/agents/condutor.md, tests/juiz-regra.test.py, tests/etapa.test.py, tests/skill-spec.test.py
- possui: -
- le: -
- contexto: D8 e os textos P1, P2, P3 e P4 de `## Texto decidido`; a frase de P1 está no item "Quem corrige" da `SKILL.md` e na seção do erro de montagem do `roteamento.md`; a de P2, no item "Erro de montagem" da `etapa`; a de P3, no item "Paradas" do `condutor`; a `regra_sinaliza` de `tests/juiz-regra.test.py` prende a frase velha e passa a prender as novas; o `pecas/spec/templates/juiz.md` segue como está; as peças geradas saem do `python3 manutencao/gerar-agentes.py`, e o `tests/etapa.test.py` ganha o pino de P2 e de P3; o P4 vai em parágrafo novo depois de "Comunicados entre frentes" na `SKILL.md`, e o `tests/skill-spec.test.py` ganha o pino dele
- prova: os itens do AC-1706; a `regra_sinaliza` reprova a frase velha (mutação); as peças geradas batem com as fontes
- verifica: for a in AC-1706; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-2-o-atrito-da-execucao.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/071226-2-o-atrito-da-execucao.md
- executor: mecanico
- decidir: -

### T-1707 — A remoção com o plugin do OpenCode editado guarda as travas que ele chama [pendente]
- refs: AC-1707
- depende: -
- escreve: instalador/remocao.py, tests/remocao.test.py
- possui: -
- le: -
- justificativa_pleno: o que fica depende do que cada trava precisa para rodar, que ninguém leu, e o caso que tira os caminhos do próprio plugin é desenho de teste
- contexto: D9; a lista `DO_PLUGIN` de `instalador/remocao.py` (hoje `safety-net.sh`, `trava-pleno.py` e o `settings`) e o trecho que só a guarda quando o plugin fica; as chamadas `passarPelaTravaDeEscrita` do `pecas/opencode/plugins/safety-net.js` e o `existsSync` que lança erro quando a trava falta; o caso do plugin editado em `tests/remocao.test.py`, sem as travas na fixture; o `tests/portas.test.sh`, que instala e remove nos dois runtimes e prova que, com o plugin igual ao do kit, nada fica
- prova: os itens do AC-1707; cada caso novo reprova sem a correção (mutação: a `trava-aprovacao.py` fora do que a remoção guarda)
- verifica: for a in AC-1707; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-2-o-atrito-da-execucao.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/071226-2-o-atrito-da-execucao.md
- executor: pleno
- decidir: pergunta: a lista `DO_PLUGIN` ganha as duas travas e o que elas precisam, e o caso a confere contra o plugin do kit | a remoção tira do plugin editado os caminhos de `.claude/hooks/` que ele chama e guarda esses, e o caso confere contra o plugin do kit

### T-1705 — A documentação e o CHANGELOG [pendente]
- refs: AC-1705
- depende: T-1700, T-1701, T-1702, T-1703, T-1704, T-1706, T-1707
- motivo_depende: o texto X descreve o medidor e o aviso como as outras tarefas os deixam; escrito antes, descreveria o que ainda não existe; o L2 cita a parada e a remoção
- escreve: docs/DOCUMENTACAO.md, CHANGELOG.md
- possui: -
- le: -
- contexto: os textos X e L2 de `## Texto decidido`; ache o lugar pelo `medir-consumo.py` e pela seção do erro de montagem no `docs/DOCUMENTACAO.md`, e pelo `## Não lançado` do CHANGELOG (crie o título no topo, se faltar)
- prova: os itens do AC-1705; uma entrada só no CHANGELOG
- verifica: for a in AC-1705; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-2-o-atrito-da-execucao.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/071226-2-o-atrito-da-execucao.md
- executor: mecanico
- decidir: -
```

## Comunicados

## Execução
