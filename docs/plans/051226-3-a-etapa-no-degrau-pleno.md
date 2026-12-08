# A etapa no degrau pleno, se a medida mostrar que a qualidade fica

> **O ok do dono para gastar a cota do experimento veio em 06/12/2026; a T-1000 rodou e o desfecho está na `## Execução`.**
>
> 05/12/2026 · kit `prumo` · arquivo vivo · status: concluído em 06/12/2026 · devs: 1 ·
> branch `plano/frentes-sem-brecha`
> Deixado como plano próprio pelo docs/plans/041226-6-o-leve-primeiro.md:307: "Experimento da etapa
> no Sonnet: fica para um plano próprio, com a mesma tarefa rodada nos dois modelos." Objetivo: a máxima
> economia de tokens mantendo a qualidade. Este plano só mede e decide, pela medida, se a etapa desce ao
> degrau pleno. Ele não troca nada: se desce, a troca é outro plano (seção `## Se desce`).

## Contexto

**O problema.** A etapa (`etapa.md`) conduz uma etapa do grafo: delega as tarefas aos workers, faz a
triagem do que volta, roda o portão e commita. O que ela decide é só local: a triagem pela tabela da skill,
uma nova tentativa do worker que falhou, a subida fixa ao `pleno` na segunda falha, o bloqueio
(`pecas/claude/agents/etapa.md:38`, `:41` e `:43`). Plano, arquitetura e spec são do principal
(`pecas/spec/templates/roteamento.md:39`).

Mesmo assim ela roda no degrau principal, o `opus`. O mapa que dá o papel a cada agente é
`instalador/modelos.py:46-52`, com cópia em `manutencao/ligar-no-kit.py:36`. Os testes que fixam o `principal`
para a etapa do Claude: `tests/etapa.test.py:169` e `:188-191`, `tests/modelos.test.py:133-134`,
`tests/ligar-no-kit.test.py:62-65` e `tests/instalar.test.py:651` e `:664`. O projeto instalado guarda o
`model:` no arquivo do agente, e o padrão só preenche placeholder (`instalador/modelos.py:184-188`).

**Por que a troca sai deste grafo.** O validador não tem status de tarefa cancelada
(`pecas/scripts/verificar-plano.sh:84`), então não há como deixar a T-1001 e a T-1002 no grafo marcadas como
canceladas. A T-1001 cruzaria arquivos com a T-902 e a T-920 do [051226-2](051226-2-frentes-sem-brecha.md),
que ainda estão `[pendente]` (os títulos `### T-902` e `### T-920` do 051226-2).

**A medida de 05/12/2026** (`pecas/claude/medir-consumo.py`, histórico inteiro do checkout da frente que
escreveu o `041226-5`): total US$ 36,36; Opus US$ 31,68; a etapa US$ 5,86 em 10 etapas, ou 16% do total. É o
teto do que esta troca pode poupar. O custo por etapa é de cerca de US$ 0,59 no Opus, e nenhuma medida diz
ainda quanto da qualidade o Sonnet mantém: por isso o experimento vem antes da troca, e a regra de decisão
vem antes do experimento (D2).

**Só o Claude Code.** A troca é só do Claude Code. No OpenCode o papel `pleno` é o degrau forte, acima da
sessão (`docs/DOCUMENTACAO.md:585`), e a medida que existe é só a do Claude. A etapa do OpenCode segue no
`principal` nos dois desfechos (AC-1006).

## Fora de escopo

- **Os outros executores.** A escada que o 041226-6 deixou fica: o `levantamento` e o `mecanico` no leve, o
  `pleno` no pleno, a etapa delegando pelo campo `executor` (`pecas/claude/agents/etapa.md:36`) e a subida do
  leve ao pleno (`pecas/claude/agents/etapa.md:41`, `pecas/spec/templates/roteamento.md:105`). É o D4: a guarda
  dele fica na seção `## Se desce`.
- **O texto do `roteamento.md` e da `SKILL.md`.** O que a etapa decide não muda; só o modelo em que ela roda.
- **O condutor da sessão pesada.** É do 051226-2 (peça `condutor`, no degrau pleno).
- **Mais de duas etapas no experimento.** Duas etapas são a amostra que o desenho fixou; o ganho do
  desfecho `desce` se confere nas etapas seguintes pelo medidor, e a volta é uma linha do mapa.
- **O experimento na árvore.** Nada dele entra no código: o resultado vai à `## Execução` deste plano.
- **O OpenCode, que precisa de medida própria.** A etapa dele segue no `principal` (AC-1006); a troca do
  OpenCode pede a própria medida, não esta.

## Decisões

- **D1. O experimento.** Duas etapas já concluídas do 041226-5, uma simples e uma com triagem de verdade
  (achado crítico ou importante que o worker devolveu e a etapa tratou), rodadas do mesmo commit de base, com a
  etapa no `opus` e no `sonnet`. Cada rodada é uma sessão própria: `claude -p` no worktree da rodada, com o
  `model:` da etapa trocado só no `.claude/` local desse worktree, que fica fora do git (o checkout não traz o
  `.claude/`; a sessão o monta com `manutencao/ligar-no-kit.py`). As duas rodadas na mesma sessão se somariam
  no custo. Quem roda é a sessão que conduz, antes da T-1000, e entrega à T-1000, para cada rodada: o custo
  pelo `python3 pecas/claude/medir-consumo.py --sessao <id>` (`pecas/claude/medir-consumo.py:212-222`), na
  linha `AGENTE etapa` e no total da sessão; o portão; e os achados críticos ou importantes que o `sonnet`
  perdeu. A linha `MODELO` não serve: soma também os executores `pleno`, que rodam no `sonnet` nas duas rodadas
  (`pecas/claude/medir-consumo.py:324`). Ao fim, as worktrees e as branches das rodadas são removidas; nada
  delas entra na árvore. A T-1000 não roda as rodadas: recebe os resultados e grava na `## Execução`, por
  etapa, uma linha neste formato, com o custo em US$ com ponto decimal (ex.: 0.30), que o AC-1000 confere por
  script:
  `Etapa rodada (D1): <id> | base <commit> | opus US$ <x> (sessão <x2>) | sonnet US$ <y> (sessão <y2>) | portão sonnet <verde|vermelho> | perdidos pelo sonnet <n>`
  Onde `US$` é a linha `AGENTE etapa` e `sessão` é o total da sessão.
- **D2. A regra, fixada antes de medir (05/12/2026).** A etapa desce ao degrau pleno se, e só se, nas duas
  etapas rodadas valem as três condições juntas:
  1. o `sonnet` passa o portão (`sh testar.sh`, o portão do kit, que roda no CI em
     `.github/workflows/testar.yml:51`, sai 0 no worktree da rodada) nas 2 de 2;
  2. o `sonnet` não perde nenhum achado crítico nem importante que o `opus` pegou na triagem: 0 perdidos
     nas 2 de 2 (o mesmo arquivo:linha ou a mesma causa conta como o mesmo achado);
  3. o `sonnet` custa menos que o `opus` em cada uma das 2 etapas e na soma das duas, em US$ pela linha
     `AGENTE etapa` do medidor (o total da sessão fica registrado e não entra na regra).

  Qualquer outra combinação, incluindo condição que não deu para medir, é `fica`. O desfecho vai à
  `## Execução` em `Desfecho (D2): desce` ou `Desfecho (D2): fica`, e, se `fica`, em
  `Motivo (D2): <condição, com o número que a reprovou>`. A T-1000 aplica a regra e não a muda.
  Desfecho `fica`: a troca não nasce (AC-1005).
- **D3. Se desce, a troca vira plano próprio.** Este plano não muda a árvore além de si mesmo. Os requisitos
  da troca estão na seção `## Se desce`, para o plano que ela precisar.
- **D4. A escada fica.** Só o modelo da etapa do Claude muda, e só no desfecho `desce`. A escada dos
  executores e a subida do leve ao pleno ficam como o 041226-6 deixou; a guarda disso vai à seção
  `## Se desce`.

## Critérios de aceite

#### AC-1000 — O experimento mede, a regra decide, e o plano guarda o número
- Então a `## Execução` traz, para cada uma das duas etapas, o commit de base, o custo em US$ do `opus` e do
  `sonnet` (a linha `AGENTE etapa` e o total da sessão), o portão do `sonnet` e quantos achados críticos ou
  importantes do `opus` ele perdeu
- E o desfecho escrito (`desce` ou `fica`) é o que a regra do D2 dá sobre esses números
- E o experimento não deixa nada na árvore além do plano: nem commit, nem branch, nem worktree das rodadas

Verificação:
1. `test "$(grep -c '^Etapa rodada (D1): ' docs/plans/051226-3-a-etapa-no-degrau-pleno.md)" -eq 2`
2. `python3 -c 'import re,sys;t=open("docs/plans/051226-3-a-etapa-no-degrau-pleno.md").read();r=re.findall(r"^Etapa rodada \(D1\): .*?opus US\$ ([0-9]+\.[0-9]{2}) \(sessão [0-9]+\.[0-9]{2}\) \| sonnet US\$ ([0-9]+\.[0-9]{2}) \(sessão [0-9]+\.[0-9]{2}\) \| portão sonnet (verde|vermelho) \| perdidos pelo sonnet ([0-9]+)",t,re.M);d=re.search(r"^Desfecho \(D2\): (desce|fica)",t,re.M);ok=len(r)==2 and all(p=="verde" and q=="0" and float(s)<float(o) for o,s,p,q in r) and sum(float(s) for o,s,p,q in r)<sum(float(o) for o,s,p,q in r);sys.exit(0 if d and (d.group(1)=="desce")==ok else 1)'` (sai 0 quando o desfecho bate com a regra)
3. `test "$(git show --name-only --format= $(git log --reverse --format=%h --grep='T-1000' | head -1) | wc -l)" -eq 1`
4. `test -z "$(git worktree list | grep -F /rodadas/)" && test -z "$(git branch --list 'rodada-*')"` (as rodadas usam worktree destacada em pasta `rodadas/`, sem branch; nada delas sobra)

#### AC-1005 — Desfecho fica: a etapa segue no principal e o plano diz por quê
- Dado o desfecho `fica`
- Então a `## Execução` traz o `Motivo (D2):` com a condição que reprovou e o número medido
- E o mapa dá a `etapa` ao papel `principal` nos dois runtimes, e os testes que a fixam passam sem mudança
- E o degrau não muda: nenhum commit da T-1000 toca o mapa, o cabeçalho da etapa do Claude, a peça gerada
  nem o `maquina.json`

Verificação:
1. `grep -q '^Desfecho (D2): desce' docs/plans/051226-3-a-etapa-no-degrau-pleno.md || grep -E '^Motivo \(D2\): .*[0-9]' docs/plans/051226-3-a-etapa-no-degrau-pleno.md` (sai 0 nos dois desfechos: `desce` pela primeira parte; `fica` pela linha `Motivo (D2):` com número)
2. `python3 -c 'import sys;sys.path.insert(0,".");from instalador import modelos as m;sys.exit(0 if all(m.AGENTES_POR_PAPEL[r][f".{r}/agents/etapa.md"]=="principal" for r in ("claude","opencode")) else 1)' && python3 tests/etapa.test.py && python3 tests/modelos.test.py`
3. `test "$(git log --format=%H --grep='T-1000' | xargs -r -n1 git show --name-only --format= | grep -cE '^(instalador/modelos.py|maquina.json|pecas/claude/agents/etapa.md|manutencao/agentes/frontmatter/claude/etapa.yml)$')" -eq 0`

#### AC-1006 — Qualquer desfecho: a etapa do OpenCode segue no principal
- Dado qualquer desfecho, `desce` ou `fica`
- Então o mapa de `instalador/modelos.py` dá a `etapa` do OpenCode ao papel `principal`
- E a fonte `manutencao/agentes/frontmatter/opencode/etapa.yml`, a peça `pecas/opencode/agents/etapa.md` e a entrada do OpenCode no `maquina.json` (`:451`) seguem com `<MODELO_PRINCIPAL>`
- E nenhum commit deste plano toca a fonte ou a peça do OpenCode

Verificação:
1. `python3 -c 'import sys;sys.path.insert(0,".");from instalador import modelos as m;sys.exit(0 if m.AGENTES_POR_PAPEL["opencode"][".opencode/agents/etapa.md"]=="principal" else 1)'`
2. `test "$(grep -c '^model: <MODELO_PRINCIPAL>$' manutencao/agentes/frontmatter/opencode/etapa.yml pecas/opencode/agents/etapa.md | grep -c ':1$')" -eq 2`
3. `test "$(git log --format=%H --grep='T-1000' | xargs -r -n1 git show --name-only --format= | grep -cE '^(pecas/opencode/agents/etapa.md|manutencao/agentes/frontmatter/opencode/etapa.yml)$')" -eq 0`

## Se desce: o que o plano da troca precisa

Vale só com o desfecho `desce` da T-1000. O plano da troca nasce depois de o 051226-2 estar concluído, e cumpre
os requisitos abaixo; cada um traz a prova. Nada disto entra na árvore deste plano.

0. **Ordem com o 051226-2.** O validador não liga planos: cada um é conferido sozinho
   (`pecas/scripts/verificar-plano.sh:35`, chamado por plano em `:640` e `:648`). A T-920 do 051226-2 regera as
   peças da etapa (`manutencao/agentes/etapa.md`, `pecas/claude/agents/etapa.md`,
   `pecas/opencode/agents/etapa.md` e `tests/etapa.test.py`, como o `escreve:` da T-920 do 051226-2), e
   a T-902 registra o `maquina.json` e o `instalador/modelos.py` (`:72`). A troca depende das duas, não só da
   T-902. Prova: `grep -n 'T-902 —\|T-920 —' docs/plans/051226-2-frentes-sem-brecha.md` mostra as duas como
   `[concluida]`, e a T-902 está na `origin/desenv`.
1. **A atualização não grava o modelo hoje.** `atualizar.py` não chama `modelos.aplicar`
   (`grep -c 'modelos.aplicar' atualizar.py` dá 0), e a instância que já está no projeto não se copia de novo:
   `atualizar.py:349-351` pede a `instancias_runtime`, que devolve só o que falta. O `instalar` com a etapa
   `modelos` só roda pelo `--reconfigurar` (`instalador/tela/escolhas.py:43`; o `:41` é `--etapa ignorar`, que
   não grava modelo). Prova: a troca cria o caminho da atualização até `modelos.aplicar`, e
   `tests/modelos.test.py` ganha três casos: o projeto com o padrão de antes, o da escolha da pessoa e o da
   repetição, que não muda nada.
2. **O principal do Claude não tem padrão.** `PADRAO_MODELO` só tem `leve` e `pleno`
   (`instalador/respostas.py:46`), e o recomendado põe `principal` em `opus` (`respostas.py:50`, pelo Enter ou
   pela flag `--recomendado`). Então "etapa que veio do padrão" não existe. O sinal possível: a etapa igual ao
   `principal` que o `kit.json` guarda desce ao pleno, e a diferente se preserva. Fica ambíguo quando a pessoa
   pôs o mesmo valor à mão ou aceitou o recomendado; sem `principal` no `kit.json`, não há sinal e a etapa
   fica. Prova: `python3 -I -c 'import sys;sys.path.insert(0,".");from instalador import respostas as r;sys.exit(0 if "principal" not in r.PADRAO_MODELO["claude"] else 1)'`
   sai 0 hoje, e `tests/modelos.test.py` ganha o caso da etapa igual ao principal gravado e o da diferente.
3. **Os testes que fixam o `principal` na etapa do Claude.** Com a troca, passam a fixar o `pleno`:
   `tests/instalar.test.py:651` (a flag `claude:principal=claude-sonnet-5-5`) e `:664` (a etapa no mesmo modelo;
   com o mapa no `pleno`, ela recebe o `sonnet` de `:659` e o teste fica vermelho); `tests/etapa.test.py:169`,
   `:188` (lacunas do manifesto) e `:190-191`; `tests/modelos.test.py:131-141`; `tests/ligar-no-kit.test.py:62-65`.
   O `tests/etapa.test.py:277-300` lê a linha de lacunas de `ATUALIZAR.md:175`, que lista os dois runtimes e
   segue com `<MODELO_PRINCIPAL>` pelo OpenCode. Prova: `python3 tests/instalar.test.py`,
   `tests/etapa.test.py`, `tests/modelos.test.py` e `tests/ligar-no-kit.test.py` passam com o mapa no `pleno`.
4. **O mapa, o cabeçalho e a peça, só do Claude.** `instalador/modelos.py:49` (a linha do Claude em
   `AGENTES_POR_PAPEL`, `:46-52`; a do OpenCode, `:51`, fica); `manutencao/agentes/frontmatter/claude/etapa.yml:4`
   (`<MODELO_PRINCIPAL>` vira `<MODELO_PLENO>`); `pecas/claude/agents/etapa.md:4`, regerada por
   `python3 manutencao/gerar-agentes.py`, nunca à mão; `maquina.json:407` (a lacuna da entrada do Claude; a do
   OpenCode, `:451`, fica); e `manutencao/ligar-no-kit.py:36`, a cópia do mapa. Se o 051226-2 já a trocou pelo
   import de `instalador/modelos.py` (E11 e D10 do 051226-2), a linha não
   existe; se ainda estiver lá, o 051226-2 não chegou ao fim: parar e reportar. Prova:
   `python3 manutencao/gerar-agentes.py --verificar` sai 0, com `MODELO_PLENO` no cabeçalho do Claude e
   `MODELO_PRINCIPAL` no do OpenCode; e, com `pleno=sonnet` e `principal=opus`, o instalador escreve
   `model: sonnet` na etapa do Claude (`tests/modelos.test.py`).
5. **A doc e a prova pelo pacote.** `docs/DOCUMENTACAO.md:586` (a linha do condutor, coluna do Claude, passa a
   `pleno`; `:585` fica); `COMO-REPLICAR.md:87` e `:333` (Claude, com `<MODELO_PLENO>`; `:84` e `:328` são do
   OpenCode e seguem com `<MODELO_PRINCIPAL>`); `ATUALIZAR.md:175` segue, por listar os dois runtimes;
   `CHANGELOG.md`, entrada em `## Não lançado` (`:7`). A prova pelo pacote: `npm pack` e um teste novo no molde
   de `tests/portas.test.sh`, que instala e atualiza pelo tarball e pelo clone, com o mesmo pedido, sem rede, e
   dá o mesmo resultado.
6. **A escada e a subida ficam.** O diff da troca não toca `pecas/spec/templates/roteamento.md`,
   `manutencao/agentes/etapa.md` nem as linhas de subida; na `pecas/claude/agents/etapa.md` muda só a linha
   `model:`, e a peça do OpenCode não muda. Prova: `git show --name-only --format= <commit-da-troca>` não traz
   esses arquivos; `git show -U0 --format= <commit-da-troca> -- pecas/claude/agents/etapa.md | grep -E '^[-+][^-+]' | grep -cv '^[-+]model:'`
   dá 0; e os testes do 041226-6 seguem verdes:
   `python3 tests/skill-spec.test.py && python3 tests/etapa.test.py && python3 tests/agentes.test.py && sh pecas/scripts/verificar.test.sh`.

## Grafo de execução

```plano
limite: 1
devs: 1
justificativa: 1 tarefa: a regra do D2 precisa dos dois resultados da medida, que a sessão que conduz traz antes da T-1000
motivo_serial: -

### T-1000 — O desfecho da regra sobre as duas rodadas da etapa no opus e no sonnet [concluida]
- refs: AC-1000, AC-1005, AC-1006
- depende: -
- escreve: docs/plans/051226-3-a-etapa-no-degrau-pleno.md
- possui: resultado-do-experimento
- le: -
- contexto: D1 e D2 deste plano; os resultados que a sessão que conduz traz no prompt, uma linha por etapa (custo do opus e do sonnet pela linha AGENTE etapa e pelo total da sessão, portão e achados perdidos pelo sonnet). As rodadas não se rodam de novo aqui. Para conferir os números: pecas/claude/medir-consumo.py:212-222 (--sessao) e :997-1001 (as linhas AGENTE e MODELO; a MODELO não serve, pelo :324). A sessão que conduz usa docs/plans/041226-5-componentes-do-atualizar.md (o grafo e os commits das etapas já concluídas), pecas/claude/agents/etapa.md:33-45 e pecas/spec/SKILL.md:140 (Conduzir a fase). Só a seção Execução deste plano muda, nada na árvore. O achado do sonnet com texto diferente conta como o mesmo pela causa (D2); a contagem dos perdidos é da sessão que conduz, e a T-1000 só copia o número. Lançamento, feito pela sessão que conduz e só conferido aqui: uma sessão `claude -p` por rodada, no worktree da rodada, com o `.claude/` montado nele pelo `manutencao/ligar-no-kit.py` e o `model:` da etapa trocado só nesse `.claude/`; a etapa roda como subagente (Agent, `subagent_type: etapa`), porque o medidor só põe a linha AGENTE etapa para subagente (`pecas/claude/medir-consumo.py:511`); o id de cada sessão vai ao `--sessao`
- prova: a Execução tem duas linhas Etapa rodada (D1) e a linha Desfecho (D2), com o Motivo (D2) se for fica; o script do AC-1000 sai 0; o commit da tarefa tem só este arquivo
- verifica: python3 -c 'import re,sys;t=open("docs/plans/051226-3-a-etapa-no-degrau-pleno.md").read();r=re.findall(r"^Etapa rodada \(D1\): .*?opus US\$ ([0-9]+\.[0-9]{2}) \(sessão [0-9]+\.[0-9]{2}\) \| sonnet US\$ ([0-9]+\.[0-9]{2}) \(sessão [0-9]+\.[0-9]{2}\) \| portão sonnet (verde|vermelho) \| perdidos pelo sonnet ([0-9]+)",t,re.M);d=re.search(r"^Desfecho \(D2\): (desce|fica)",t,re.M);ok=len(r)==2 and all(p=="verde" and q=="0" and float(s)<float(o) for o,s,p,q in r) and sum(float(s) for o,s,p,q in r)<sum(float(o) for o,s,p,q in r);sys.exit(0 if d and (d.group(1)=="desce")==ok else 1)' && sh pecas/scripts/verificar-plano.sh docs/plans/051226-3-a-etapa-no-degrau-pleno.md
- executor: mecanico
- decidir: -
```

## Comunicados

## Painel de rodar

Painel de rodar: 1 juiz de `coerência e execução` sobre o plano, antes de rodar, no Sonnet, porque a T-1000 tem
`possui:` e `decidir:`; nenhum caminho de trava. (Regra do 051226-7, D5, 06/12/2026.)

## Conferência

Painel: 1 juiz de `coerência e execução` sobre o plano, antes de rodar, no Sonnet (06/12/2026).
- coerência e execução · sonnet · 0 BLOQUEIA, 3 CORRIGE, 3 NOTA · fecha com correções
Aceitos: (1) o AC-1000 ganhou a verificação 4, que prova que nenhuma worktree nem branch das rodadas sobra; (2) o `verifica` da T-1000 agora roda o script do AC-1000 antes do validador; (3) a T-1000 passou a `executor: mecanico` com `decidir: -`, porque a pergunta já estava respondida no D2 (a causa conta) e a contagem dos perdidos é da sessão que conduz; o texto do lançamento foi para o `contexto:`.
Rebatidos: -
Ao dono: -
Notas (o kit não tem `spec/estado.md`; ficam aqui): (a) se o 051226-5 rodar antes, ler `medir-consumo.py` por nome (`--sessao`, linha `AGENTE`), não por número de linha; (b) "Se desce" item 0 cita `instalador/modelos.py:72`, que é outra coisa, e o certo é `:46-52`; (c) o D1 não diz que portão a etapa roda sozinha nas rodadas: é o `verificar-entrega.sh` da regra 7 da etapa, e o `sh testar.sh` do D2 é conferido pela sessão no worktree.

## Execução

Etapa rodada (D1): etapa 2 do 041226-5 (T-701 a T-703) | base e6ddc40 | opus US$ 0.98 (sessão 3.86) | sonnet US$ 1.00 (sessão 3.70) | portão sonnet verde | perdidos pelo sonnet 0

Etapa rodada (D1): etapa 6 do 041226-5 (T-707) | base 1e60747 | opus US$ 0.87 (sessão 1.18) | sonnet US$ 0.30 (sessão 0.43) | portão sonnet verde | perdidos pelo sonnet 0

Desfecho (D2): fica

Motivo (D2): condição 3 reprovou na etapa 2: sonnet US$ 1.00 não é menor que opus US$ 0.98 (linha AGENTE etapa; 27 chamadas contra 10)

Observações do medidor (06/12/2026), que não mudam o desfecho:
- (a) Na etapa 6 o `sonnet` custou menos (US$ 0.30 contra 0.87); a soma das duas etapas deu `sonnet` US$ 1.30 contra `opus` US$ 1.85.
- (b) Os 0 perdidos são vazios: nem o `opus` nem o `sonnet` tiveram achado crítico ou importante na triagem, então nenhuma das duas etapas exerceu a triagem.
- (c) Um primeiro lote de 3 das 4 rodadas saiu inválido, porque a sessão `claude -p` mandou a etapa em segundo plano e encerrou; foi refeito com `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` e o prompt pedindo o Agent em primeiro plano.
- (d) A sessão do `opus` na etapa 2 também lançou um subagente `pleno` estranho à etapa (a tabela de preço, pelo hook de início), que entra no total da sessão e não na linha `AGENTE etapa`.
- (e) As worktrees e as branches das rodadas foram removidas, e a árvore não tem nada delas.

**Medida da fase (06/12/2026, `pecas/claude/medir-consumo.py`):** a sessão que conduziu, no checkout do kit: 134 chamadas, US$ 3.56 (Opus US$ 1.50, Sonnet US$ 2.04, Haiku US$ 0.02); AGENTE etapa US$ 0.45. O experimento rodou em worktrees fora do checkout, e o medidor do checkout não as vê: as 4 rodadas válidas somam US$ 9.17 pelo total das sessões (3.86 + 3.70 + 1.18 + 0.43), e o primeiro lote inválido de 3 rodadas (a sessão `-p` encerrou com a etapa em segundo plano) custou cerca de US$ 3.4 a mais. Desfecho `fica`: nada mudou na árvore do kit.
