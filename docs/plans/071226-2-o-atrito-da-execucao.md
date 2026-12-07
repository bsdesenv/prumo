# O atrito da execução: a negação que se evita, a busca que passa e a descida do pleno medida

> **Conferência adiada para a vez deste plano: na frente da fila, 1 juiz de direção antes da aprovação (regra de 06/12/2026).**
>
> 07/12/2026 · kit `prumo` · arquivo vivo · status: proposto · devs: 1 ·
> depois: 071226-cada-sinal-ensina-o-plano (formal no campo `depois:` do bloco `plano`. Ordem do dono em 07/12/2026: este
> plano roda logo depois do 071226, antes do 051226-4 e do 051226-6) ·
> Nasce dos pontos (a) a (f) ao dono do [051226-5](051226-5-o-custo-da-etapa.md), validados em 07/12/2026 sobre eeb38f3.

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

**C. O catálogo** (`pecas/spec/templates/erros-de-montagem.md`), classe nova no formato das outras:
`pleno-com-repeticao`: a tarefa do pleno escreve 4 caminhos ou mais e junta a decisão e a repetição no degrau caro.
Checagem: o caso `pleno-com-repeticao-avisa`; Caso: `pecas/scripts/verificar.test.sh` (aviso). Exemplo: o ponto (f) do
051226-5, zero descidas em 20 subagentes pleno.

**X. A documentação** (`docs/DOCUMENTACAO.md`): no parágrafo do `medir-consumo.py`, "O relatório traz `descidas do
pleno: N em M subagente(s) pleno`: quantas vezes o pleno passou a repetição ao mecanico ou ao levantamento."; e na
seção do erro de montagem, "O pleno que escreve 4 caminhos ou mais avisa (`pleno-com-repeticao`): a decisão fica no pleno
e a repetição vai ao mecanico, em outra tarefa."

**L2. O CHANGELOG**, em `## Não lançado`: "- **O atrito da execução.** A etapa marca a tarefa com o Edit, os executores
buscam numa pasta ou com pathspec, e o lote aceita a chamada que o runtime pede sozinha; o medidor conta as descidas do
pleno, e o validador avisa o pleno que escreve 4 caminhos ou mais (`pleno-com-repeticao`). (plano 071226-2)"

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

Verificação:
1. `grep -q pleno-com-repeticao-avisa pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh`
2. `grep -q pleno-com-repeticao pecas/spec/templates/erros-de-montagem.md && python3 tests/montagem.test.py`
3. `sh pecas/scripts/verificar-plano.sh docs/plans/071226-2-o-atrito-da-execucao.md`

#### AC-1705 — A documentação e o CHANGELOG
- Então o `docs/DOCUMENTACAO.md` traz o texto X, e o `CHANGELOG.md` uma entrada só, o texto L2, em `## Não lançado`

Verificação:
1. `grep -qF 'descidas do' docs/DOCUMENTACAO.md && grep -qF pleno-com-repeticao docs/DOCUMENTACAO.md`
2. `awk '/^## Não lançado/{p=1;next} /^## v/{p=0} p' CHANGELOG.md | grep -qF pleno-com-repeticao`

## Grafo de execução

```plano
limite: 3
devs: 1
depois: 071226-cada-sinal-ensina-o-plano
justificativa: 6 tarefas; abrem juntas as que escrevem arquivos disjuntos (a etapa e a skill, o lote, o medidor, o validador); os executores esperam a etapa porque o gerar-agentes.py refaz todas as peças geradas; a documentação vem por último porque descreve o que as outras deixam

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
- contexto: D6 e o texto C; o aviso sai por tarefa pendente com `executor: pleno` e 4 caminhos ou mais no `escreve` (pasta conta como um), com o texto do AC-1704, perto do aviso "pleno em N de M tarefas abertas" do `verificar-plano.sh`; o caso `pleno-com-repeticao-avisa` no `verificar.test.sh`, com uma tarefa de 4 caminhos que avisa e uma de 3 que não avisa
- prova: os itens do AC-1704; os planos abertos passam sem FALHA nova
- verifica: for a in AC-1704; do awk -v a="$a" '$0 ~ "^#### " a " " {p=1; next} /^#### / || /^## / {p=0} p && /^[0-9]+\. `/ {sub(/^[0-9]+\. `/, ""); sub(/`$/, ""); print}' docs/plans/071226-2-o-atrito-da-execucao.md | while IFS= read -r c; do sh -c "$c" < /dev/null > /dev/null 2>&1 || { echo "FALHOU: $c"; exit 1; }; done || exit 1; done && sh pecas/scripts/verificar-plano.sh docs/plans/071226-2-o-atrito-da-execucao.md
- executor: mecanico
- decidir: -

### T-1705 — A documentação e o CHANGELOG [pendente]
- refs: AC-1705
- depende: T-1700, T-1701, T-1702, T-1703, T-1704
- motivo_depende: o texto X descreve o medidor e o aviso como as outras tarefas os deixam; escrito antes, descreveria o que ainda não existe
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
