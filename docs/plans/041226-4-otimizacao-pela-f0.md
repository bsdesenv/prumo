# A otimização pela F0: medidor, laço, regras e revisão

> 04/12/2026 · kit `prumo` · arquivo vivo · status: concluído em 04/12/2026, conferido pelo juiz de nível 2 · frente A · branch `frente/otimizacao`
> Os números vêm da [F0](041226-3-f0-os-defeitos-que-travam.md), medidos na transcrição dela. O código
> segue a seção 2 do [plano do kit](031226-o-kit-dono-do-codigo.md).

## Decisões

- **D1. Medidor.** Mostrava US$ 0,00 porque falta o `pecas/claude/precos.json`. O aviso `SEM PRECO`
  existe (`medir-consumo.py:957-959`), mas o total sai em US$ como se fosse medido. Agora, com modelo sem
  preço, a linha do custo diz `sem preço` e o modelo, e o código de saída avisa; `--sessao` mede uma
  sessão e seus subagentes; `ligar-no-kit.py --conferir` cobra a tabela, que segue do projeto
  (`ATUALIZAR.md:295`) e, no kit, se escreve pela seção 0 da skill `consumo`, fora do git.
- **D2. Laço.** A sessão principal chegou a 284 mil de contexto e releu 12 milhões de tokens. A fase
  aprovada passa a rodar até o fim sem `/clear`: a sessão conduz e manda cada etapa à peça nova `etapa`,
  num contexto novo, que delega as tarefas, faz a triagem, roda o portão e os commits. Entre etapas, o
  condutor confere por script e segue. Com a sessão já pesada (o `aviso-contexto` mede), a condução vai
  a um subagente condutor, também novo, e a sessão recebe um retorno por fase. Para só em bloqueio,
  portão vermelho após nova tentativa, decisão do dono (merge, tag, publicação, cota, direção) ou limite
  de uso. O aninhamento foi provado no Claude Code 2.1.334, em 04/12/2026: um subagente chamou o
  `levantamento`, e o retorno chegou como mensagem à parte, então a `etapa` espera os retornos antes de
  fechar. No OpenCode ele não é documentado: a T-606 testa, e sem ele cada etapa roda numa sessão
  `opencode run --agent etapa`. Troca o "cada fase numa sessão nova" do 041226-2 e do `CLAUDE.md`, por
  decisão do dono neste plano.
- **D3. Retorno.** Até 15 linhas: `STATUS`, `FEITO`, `PROVA`, `DESVIOS`, `RESTA` (`ACHADOS` no
  `levantamento`), nos executores gerados de `manutencao/agentes/` (mecanico, levantamento, navegador e
  pleno), nos dois runtimes. No Claude Code, o `aviso-leitura` acusa o retorno maior. Os 19 relatórios da F0
  somaram uns 17 mil tokens: ganho pequeno, mas barato. A T-603 mexe no `settings.json` da trava: o diff
  dela passa pelos dois juízes do nível 3.
- **D4. Regras.** Das 7 voltas da F0, 3 vieram do prompt da sessão, 2 de cláusula sem verificação, 1 de
  escopo e 1 de `decidir` não cumprido. No executor, nos dois runtimes: nada fora do critério (o que
  faltar vai a `RESTA`); cada restrição do `decidir` vira teste antes do código; teste existente muda o
  ambiente, nunca o que prova. Na skill: o prompt da sessão cita a fonte por arquivo:linha, sem colar
  texto, e confere com `grep` o nome citado. A mensagem da trava fica fora do `pleno.md`: é do kit, e um
  teste já a prova.
- **D5. Verificação por cláusula.** 4 dos 10 critérios da F0 tinham cláusula sem verificação. No
  formato novo, cada `Então` e `E` (com ou sem negrito, como no `feature.md:27-31`) ganha um item em
  `Verificação:`, teste ou comando; o validador reprova o AC aberto sem `Então` ou com item a menos, e o
  concluído passa. O plano no formato antigo segue passando, com aviso: hoje o validador nem lê o AC, e
  reprovar quebraria todo plano aberto de projeto.
- **D6. Revisão.** Revisar só o que está sem teste perderia o AC-506, cujo teste tinha brecha. Fica por
  cláusula, com prompt pronto: o teste que a prova e a borda que ele não exercita, com arquivo:linha.
  Pleno, com teto e formato fixo. A skill não tem segunda opinião (a da F0 bateu no teto sem relatório):
  o contraditório é dos juízes.
- **D7. Componentização.** Está no plano do kit (F1 e, na 1.8.0, F3), e a F0 mediu o custo de esperar:
  9 arquivos passam de 600 linhas, e o `atualizar.py` tem 1.389. Decisão do dono: vira a frente B, do
  dev 2, no [041226-5](041226-5-componentes-do-atualizar.md), em paralelo com esta. Ela divide o
  `atualizar.py` e o teste dele em módulos pelas camadas da seção 2, ainda dentro de `instalador/`, e traz
  o teste de arquitetura com o teto de 600 linhas; ele escreve como hoje até a F3 (`031226:296-301`). A
  troca de nomes da F1 mexe em tudo e fica para depois das duas frentes. Juízes de nível 3, porque esse
  código instala a trava.
- **D8. Limite sem adivinhar.** A etapa se retoma pela linha `retomar`, porque cada tarefa é um commit;
  no limite, para entre tarefas, devolve `STATUS: limite`, e o condutor retoma quando o runtime voltar.
  O paralelismo é o `limite:` do grafo, igual nos dois runtimes.
- **D9. Juízes por complexidade (1.5.0).** Direção do dono em 04/12/2026: substitui a escada aprovada
  no [parecer](041226-juizes-e-arquitetura.md), seção 9, onde o nível 3 tinha um juiz só. Na calibração
  da F0, o defeito mais grave, a forma de comando que abriria a trava, só o juiz do outro modelo viu.

| Nível | Quando | Juízes |
|---|---|---|
| 0, 1 | mecânica ou padrão conhecido | nenhum |
| 2 | desenho novo | 1, em modelo diferente do autor |
| 3 | trava, segurança, `regras.md` | 2 em paralelo, em modelos diferentes: o adversário, que só vê o diff, e o caçador de regressão, que roda a suíte num clone |
| 4 | direção do produto | 3: mais o cético da especificação, e a réplica |

  Sem bajulação: alegação e caminhos, nunca a conclusão; sem cota; achado só com prova; "nada achado"
  lista o que conferiu. Base: as lentes do BMAD e a calibração da F0 (10 e 9 de 13 sozinhos, 13 juntos).
- **D10. O combinado entre dois devs.** Cada frente trabalha no seu branch, `frente/<nome>`, saído da
  `desenv`, e faz um commit por tarefa verde. Ao fim de cada etapa: `git fetch`, rebase na
  `origin/desenv`, suíte verde, `merge --ff-only` na `desenv` e push. A frente 0, quando houver, entra
  antes das outras. Cada frente escreve a sua entrada do CHANGELOG no merge. No mesmo computador, cada
  frente tem o seu worktree. Conflito em arquivo da outra frente para a etapa e vai ao dono: o recorte
  errou. O resto do `121126` (a trava `.claude/frente`) fica para depois. A T-609 põe isto na skill; a
  T-610 limpa o status dos planos antigos.

## Critérios de aceite

#### AC-601 — O medidor não mostra custo que não mediu
- Então com modelo sem preço a linha do custo diz `sem preço`, e o código de saída diz isso
- E `--sessao` mede só a sessão e seus subagentes
- E `ligar-no-kit.py --conferir` reprova sem tabela
- E, nesta máquina, a sessão da F0 tem custo em US$

Verificação:
1. `python3 pecas/claude/medir-consumo.test.py` (caso sem preço)
2. `python3 pecas/claude/medir-consumo.test.py` (caso `--sessao`)
3. `python3 tests/ligar-no-kit.test.py` (caso sem tabela)
4. local: `python3 pecas/claude/medir-consumo.py --sessao 1101fdbd`

#### AC-602 — O executor devolve o formato fixo e fica no critério
- Então os executores de D3 pedem o retorno e trazem as regras de D4
- Dispensada, sem verificação: a cláusula do aviso do retorno maior no Claude Code. Motivo: CANCELADA em 04/12/2026: no Claude Code o resultado da ferramenta Agent é só a nota de lançamento e o relatório chega como mensagem à parte (observado em 04/12/2026), então o hook não veria o relatório; os retornos pesaram uns 17 mil tokens na F0. Caminho futuro, se a medição voltar a mostrar retorno longo: hook SubagentStop, que vê a última mensagem do subagente.

Verificação:
1. `python3 tests/agentes.test.py` (casos do formato e das regras)

#### AC-603 — Cada cláusula tem verificação
- Então, no formato novo, o validador reprova o AC aberto sem `Então` ou com item a menos
- E o AC concluído e o plano no formato antigo passam, este com aviso
- E o `feature.md` mostra o formato novo

Verificação:
1. `sh pecas/scripts/verificar.test.sh` (fixtures `reprova-` novas)
2. `sh pecas/scripts/verificar.test.sh` (fixtures `passa-` do concluído e do formato antigo)
3. `grep -n 'Verificação:' pecas/spec/templates/feature.md`

#### AC-604 — A skill revisa por cláusula e cita a fonte
- Então a skill aponta o prompt pronto de D6, para o pleno, com teto
- E a skill manda o prompt da sessão citar arquivo:linha e conferir o nome com `grep`

Verificação:
1. `python3 tests/skill-spec.test.py` (caso da revisão)
2. `python3 tests/skill-spec.test.py` (caso da fonte)

#### AC-605 — A fase aprovada roda até o fim sem `/clear`
- Então a peça `etapa` existe nos dois runtimes, e o roteiro do ATUALIZAR.md traz a etapa nos dois runtimes, como o mecanico e o pleno (o atualizar.py não copia agente de nenhum tipo)
- E a skill conduz etapa por etapa, com o portão por script e as paradas de D2 e D8

Verificação:
1. `python3 tests/etapa.test.py && python3 tests/manifesto.test.py` (a etapa no manifesto e nos dois runtimes)
2. `python3 tests/skill-spec.test.py` (caso do condutor)
3. `grep -n 'etapa' ATUALIZAR.md` (o roteiro traz a etapa; executado pela T-607)

#### AC-606 — A rodada chega a quem instala
- Então o CHANGELOG, o ATUALIZAR, o COMO-REPLICAR e a DOCUMENTACAO dizem o que mudou
- E instalar e atualizar da 1.4.1, pelo pacote, deixam as peças novas, com a suíte verde
- E o medidor põe o custo da rodada ao lado do da F0
- E a seção 9 do parecer dos juízes traz a escada de D9, e o 041226-2 anota a troca de D2

Verificação:
1. `grep -n 'etapa' CHANGELOG.md ATUALIZAR.md COMO-REPLICAR.md docs/DOCUMENTACAO.md`
2. `sh testar.sh && sh tests/empacotamento.test.sh && sh tests/fluxo-opcionais.test.sh`
3. local: `python3 pecas/claude/medir-consumo.py --sessao 93504a60`
4. `grep -n 'caçador de regressão' docs/plans/041226-juizes-e-arquitetura.md && grep -n '041226-4' docs/plans/041226-2-economia-no-proprio-kit.md`

#### AC-608 — Dois devs trabalham sem se atropelar
- Então a skill traz o combinado de D10
- E o `roteamento.md` diz o worktree de cada frente
- E Comunicados para a outra frente. Cada frente escreve só no próprio arquivo vivo, na seção `## Comunicados para a outra frente`, entradas datadas sobre o que bloqueia ou muda contrato para a outra frente, sempre com prova (arquivo:linha, ou comando e saída). Ao fim de cada etapa, depois do rebase, a frente lê essa seção no arquivo vivo da outra e trata o que a afeta antes de seguir. Ninguém escreve no arquivo vivo da outra frente. O arquivo é público como o repositório: não leva dado pessoal, nome de pessoa, instituição ou outro projeto, caminho local (pasta pessoal, pasta do servidor), chave, token, senha nem dado crítico de infraestrutura. Se o projeto tem checagem de segredo ou de dado pessoal, ela roda antes do commit. Mensagem direta entre sessões é só aviso extra, quando houver.

Verificação:
1. `python3 tests/skill-spec.test.py` (caso do combinado)
2. `grep -n 'worktree' pecas/spec/templates/roteamento.md`
3. `python3 tests/skill-spec.test.py` confere, na SKILL.md e no templates/roteamento.md, o nome da seção, as regras de escrever só no próprio arquivo e de ler depois do rebase, e a lista do que não pode entrar, com um mutante (tirar a lista faz o teste falhar)

#### AC-609 — O status dos planos diz o que falta
- Então todo plano tem `status:` com concluído, absorvido, pendente, proposto ou aprovado, e a data
- E um comando lista o que falta

Verificação:
1. `for f in docs/plans/*.md; do grep -qiE 'status: (concluíd|absorvido|pendente|proposto|aprovado)' "$f" || echo "$f"; done`
2. `grep -lE 'status: (pendente|proposto|aprovado)' docs/plans/*.md`

## Grafo de execução

```plano
limite: 3
devs: 1
justificativa: 9 tarefas; medidor, executores e validador abrem juntos; a skill é o gargalo

### T-601 — O medidor não mostra custo que não mediu [concluida]
- refs: AC-601
- depende: -
- escreve: pecas/claude/medir-consumo.py, pecas/claude/medir-consumo.test.py, manutencao/ligar-no-kit.py, tests/ligar-no-kit.test.py, pecas/claude/precos.json
- possui: -
- le: -
- contexto: D1; pecas/spec/consumo/SKILL.md:26
- prova: sem tabela, `sem preço` e código próprio; `--sessao` isola; `--conferir` reprova; a F0 em US$
- verifica: python3 pecas/claude/medir-consumo.test.py && python3 tests/ligar-no-kit.test.py
- executor: pleno
- decidir: o código de saída sem preço e como `--sessao` acha o subagente aninhado

### T-602 — Os executores devolvem o formato fixo e ficam no critério [concluida]
- refs: AC-602
- depende: -
- escreve: manutencao/agentes/mecanico.md, manutencao/agentes/levantamento.md, manutencao/agentes/navegador.md, manutencao/agentes/pleno.md, pecas/claude/agents/mecanico.md, pecas/claude/agents/levantamento.md, pecas/claude/agents/navegador.md, pecas/claude/agents/pleno.md, pecas/opencode/agents/mecanico.md, pecas/opencode/agents/navegador.md, pecas/opencode/agents/pleno.md, tests/agentes.test.py
- possui: formato-retorno
- le: -
- contexto: D3 e D4
- prova: a fonte em `manutencao/agentes/` e as cópias regeradas; um caso pelo formato e um por regra, que falha sem o texto
- verifica: python3 tests/agentes.test.py
- executor: mecanico

### T-603 — O aviso do retorno maior: CANCELADA em 04/12/2026 [concluida]
- refs: AC-602
- depende: T-602
- escreve: pecas/claude/hooks/aviso-leitura.py, pecas/claude/hooks/aviso-leitura.test.py, pecas/claude/settings.json, tests/atualizar-ajustes.test.py
- possui: -
- le: formato-retorno
- contexto: D3; pecas/claude/settings.json:224-230
- prova: CANCELADA em 04/12/2026: no Claude Code o resultado da ferramenta Agent é só a nota de lançamento e o relatório chega como mensagem à parte (observado em 04/12/2026), então o hook não veria o relatório; os retornos pesaram uns 17 mil tokens na F0. Caminho futuro, se a medição voltar a mostrar retorno longo: hook SubagentStop, que vê a última mensagem do subagente.
- verifica: python3 pecas/claude/hooks/aviso-leitura.test.py
- executor: pleno
- decidir: o teto, e se o Agent entra no matcher de hoje ou num gancho próprio, sem mexer no `atualizar.py` (se ele não levar o gancho ao projeto, volta como bloqueio)

### T-604 — Cada cláusula do critério tem verificação [concluida]
- refs: AC-603
- depende: -
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh, pecas/scripts/fixtures/plano, pecas/spec/templates/feature.md
- possui: formato-verificacao
- le: -
- contexto: D5; pecas/scripts/verificar-plano.sh:455-456
- prova: fixtures do AC sem `Então`, com item a menos, concluído e no formato antigo, este com aviso; a F0 e este arquivo passam
- verifica: sh pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar-plano.sh docs/plans/041226-4-otimizacao-pela-f0.md
- executor: pleno
- decidir: o sinal do formato novo (campo no bloco ou a presença de `Verificação:`), e como reconhecer a cláusula, com ou sem negrito, e o item executável

### T-605 — A revisão por cláusula e o prompt da sessão [concluida]
- refs: AC-604
- depende: -
- escreve: pecas/spec/SKILL.md, pecas/spec/templates/revisao-fechamento.md, tests/skill-spec.test.py
- possui: -
- le: -
- contexto: D4 e D6; pecas/spec/SKILL.md:134-146
- prova: um caso por exigência, que falha sem o texto
- verifica: python3 tests/skill-spec.test.py
- executor: pleno
- decidir: qual agente revisa e o teto de turnos

### T-606 — A fase aprovada roda até o fim sem /clear [concluida]
- refs: AC-605
- depende: T-601, T-602, T-605
- escreve: manutencao/agentes/etapa.md, manutencao/agentes/frontmatter, manutencao/gerar-agentes.py, pecas/claude/agents/etapa.md, pecas/opencode/agents/etapa.md, maquina.json, instalador/modelos.py, manutencao/ligar-no-kit.py, pecas/spec/SKILL.md, CLAUDE.md, tests/etapa.test.py, tests/modelos.test.py, tests/manifesto.test.py, tests/instalacao.test.sh, tests/instalar-copias.test.py, tests/instalar-acoes.test.py, tests/instalar-pendencias.test.py, tests/ligar-no-kit.test.py, tests/skill-spec.test.py, tests/instalar.test.py
- possui: -
- le: formato-retorno
- contexto: D2 e D8; maquina.json:382-397; instalador/modelos.py:30-50
- prova: a etapa no manifesto e instalada nos dois runtimes, no papel principal; a skill com o condutor, as paradas e a retomada
- verifica: python3 tests/etapa.test.py && python3 tests/manifesto.test.py && python3 tests/modelos.test.py && python3 tests/skill-spec.test.py && python3 tests/instalar.test.py
- executor: pleno
- decidir: o aninhamento no OpenCode, testado com `opencode run`, e a retomada com árvore suja

### T-607 — A rodada chega a quem instala [concluida]
- refs: AC-605, AC-606
- depende: T-601, T-604, T-606, T-609, T-610
- motivo_depende: documenta e empacota o que elas entregam
- escreve: CHANGELOG.md, ATUALIZAR.md, COMO-REPLICAR.md, docs/DOCUMENTACAO.md, docs/plans/041226-juizes-e-arquitetura.md, docs/plans/041226-2-economia-no-proprio-kit.md
- possui: -
- le: -
- contexto: este arquivo, D1 a D9
- prova: as docs dizem o que mudou; instalar e atualizar da 1.4.1 pelo pacote; a seção 9 com D9; o 041226-2 anota D2
- verifica: sh testar.sh && sh tests/empacotamento.test.sh && sh tests/fluxo-opcionais.test.sh
- executor: pleno
- decidir: a entrada de cada peça no ATUALIZAR e no COMO-REPLICAR

### T-609 — O combinado entre dois devs [concluida]
- refs: AC-608
- depende: T-606
- escreve: pecas/spec/SKILL.md, pecas/spec/templates/roteamento.md, tests/skill-spec.test.py
- possui: -
- le: -
- contexto: D10; pecas/spec/SKILL.md:124; pecas/spec/templates/roteamento.md:147; docs/plans/121126-frentes-entre-devs.md:88-170
- prova: um caso por regra de D10 na skill, que falha sem o texto; o roteamento diz o worktree
- verifica: python3 tests/skill-spec.test.py
- executor: pleno
- decidir: onde o combinado entra na seção "A frente do dev" e como a skill diz o conflito no rebase. O texto vai aos projetos: não citar `manutencao/verificar-generico.sh` (só existe no kit); a palavra "aviso" fica só para os hooks; o combinado de D10 integra com `git push origin HEAD:desenv` depois do rebase, sem trocar de branch

### T-610 — O status dos planos diz o que falta [concluida]
- refs: AC-609
- depende: -
- escreve: docs/plans
- possui: -
- le: -
- contexto: D10; todos os planos, fora o 031226, o 041226-4, o 041226-5 e o parecer dos juízes
- prova: cada plano com status do vocabulário, data e motivo; o 121126 diz o que o D10 aprovou dele
- verifica: grep -lE 'status: (pendente|proposto|aprovado)' docs/plans/*.md
- executor: pleno
- decidir: se cada plano foi executado, absorvido pelo 031226 ou segue pendente, com a prova
```

## Conferência

> Juiz de nível 2, no sonnet, em 04/12/2026. Os 3 bloqueios e as 7 correções foram aceitos e aplicados;
> nenhum dispensado. Ele confirmou os números da sessão, a causa do US$ 0,00, os 9 arquivos e a brecha
> do AC-506.

- **Bloqueios:** os agentes são gerados de `manutencao/agentes/` (T-602 e T-606); a `etapa` precisa do
  manifesto `maquina.json` e do papel `principal` (T-606); o D5 reprovaria todo plano aberto de projeto,
  e agora só vale no formato novo.
- **Correções:** D2, D7 e D9 trocam decisões aprovadas e agora dizem que são do dono neste plano; o
  aninhamento, que o juiz contestou, foi provado (D2); as verificações locais estão marcadas; D1 diz o
  que falta de fato; o navegador entra; cada cláusula tem caso nomeado.
- **Fora do juiz:** a suíte e o aninhamento no OpenCode, que a T-606 testa.
- **Depois do juiz:** o dono aprovou com duas frentes. A T-608 e o AC-607 foram para a frente B, e
  entraram a T-609 e a T-610 (D10). São texto da skill e status de plano, e passam pela revisão por
  cláusula.

## Execução

- **Etapa 1** (T-601, T-602, T-604, T-605, T-610): commits 6cb887d=T-602, c5ab6d0=T-604, 2063366=T-605,
  dc691bc e d1c226f=T-610, e7746a3=T-601, 23a05c3=fix do avaliar (T-601, a saída 3 do medidor). Esses
  commits não citam o id: a reescrita foi dispensada porque a trava barrou; o mapa fica aqui.
- **Etapa 2**: T-606 (a peça `etapa`, com o condutor nomeado na skill como subagente `etapa`) → 21fd21e;
  T-603 cancelada (bac0f5e).
- **Etapa 3**: T-609 → 3c82084, com os comunicados entre frentes e o `push HEAD:desenv`.
- **Etapa 4**: T-607 → b80ee6f, e a revisão por cláusula com dois reparos de prova.
- **Desvios**: duas sessões rodaram a etapa 1; o fix do avaliar veio depois dela. A T-603 foi
  cancelada: no Claude Code o resultado da ferramenta Agent é só a nota de lançamento e o relatório
  chega como mensagem à parte (04/12/2026), então o hook não o veria; caminho futuro, um hook
  `SubagentStop`. O `tests/agentes.test.py` entrou no escreve da T-606 (9 cópias, 5 do Claude e 4 do
  opencode). O AC-605 deixou de dizer que o atualizar copia a etapa: o roteiro do ATUALIZAR.md a traz
  (o `atualizar.py` não copia agente). A cláusula dos comunicados entrou no AC-608 a pedido do dono. A
  integração é por `git push origin HEAD:desenv`, sem trocar de branch. T-607 no leve, pela pergunta do
  degrau aprovada no 041226-6.
- **Roteamento:** leve 5, pleno 5, nesta sessão (a etapa 1 rodou em outra); subidas: nenhuma. Pela regra
  nova seriam do leve: T-605, T-607 e T-609, e a T-606 partida em duas. Custo medido por agente
  (sessão 93504a60, a da etapa 1): pleno US$ 2.47, mecanico US$ 0.03; (sessão 1c783256, esta): pleno
  US$ 5.20, mecanico US$ 0.18. Sessões inteiras: US$ 18.56 e US$ 32.61.
