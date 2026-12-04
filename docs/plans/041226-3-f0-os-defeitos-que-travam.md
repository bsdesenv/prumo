# F0 — v1.4.1: os defeitos que travam hoje

> 04/12/2026 · kit `prumo` · arquivo vivo da F0 · status: concluída em 04/12/2026, v1.4.1 (tag v1.4.1; CHANGELOG.md) · branch `desenv`
> O desenho está no [plano do kit dono do código](031226-o-kit-dono-do-codigo.md), seção 4 (linhas
> 413–557), que não se reescreve. A sessão da fase lê só este arquivo, e o `contexto` de cada tarefa diz
> o trecho do plano que o executor lê. Para retomar: `sh pecas/scripts/verificar-plano.sh <este arquivo>`.
> Depois desta fase vêm a versão do juiz (1.5.0) e a F1.

- **Profundidade:** 4 fases. São mais de 3 arquivos, e a fase mexe em trava.
- **Nível 3 do contraditório** ([parecer de 04/12/2026](041226-juizes-e-arquitetura.md), seção 9),
  porque mexe em trava: o comando dos hooks, o `safety-net.sh`, o plugin e o harness. Entram o
  validador, a suíte e a `prova:` de cada tarefa; o review critério por critério; o juiz cético antes de
  apresentar a quebra, com a lente de segurança; e um mutante morto por correção.
- **Desenho novo:** não. A F0 não cria módulo (parecer, seção 7).
- **Fora:** o V4, que fica para a F2; na 1.4.1 ele entra só como problema conhecido.
- **Decidido na triagem:** no projeto só com OpenCode, o `settings.json` leva o hook da
  `trava-escrita.py`, que é do Claude Code e não se instala ali. A trava fica fechada: quem abrir o Claude
  Code nesse projeto é barrado, com a mensagem que pede o runtime dele. A alternativa, dar o sinal
  `runtime` à `trava-escrita.py`, muda o desenho do V2 e fica com o dono.

## Critérios de aceite

#### AC-501 — Hook cuja peça falta não barra o Claude Code (V6)
Com a peça presente, cada comando devolve o código dela. Com a peça ausente, o aviso sai com 0, e a trava
sai com 2 dizendo o que instalar. A instalação nova com um opcional desligado fica com o `settings.json`
igual ao modelo e termina sem "saiu 1".

#### AC-502 — O atualizar acusa só o comando que barra (V6)
O comando antigo que cita peça `fora` troca para o novo, no formato canônico, e o resto do arquivo não
muda; em formato próprio, a saída dá as linhas e sai com 1. Arquivo que falta no disco não conta, os
allows das peças ausentes ficam, e a fiação do projeto da 1.4.0 continua reconhecida.

#### AC-503 — Nenhuma combinação deixa trava apontando para peça fora (V6)
Nas 512 combinações com o Claude Code entre os runtimes, nenhum comando de trava aponta para peça que não
se instala; nas 256 só com OpenCode, a trava sem peça é só a do Claude Code. O fluxo real (instalar,
atualizar e remover) passa com cada opcional sozinho, todos e nenhum.

#### AC-504 — O remover não deixa o Claude Code barrado (V1)
O `settings.json` preenchido fica sem comando para arquivo ausente, sem o `statusLine`, os allows e as
quatro negações `Agent(...)` do kit, e sem regra vazia. A reescrita vem antes de qualquer `apaga`, com o
original no backup, e a falha de um `apaga` depois dela manda rodar o remover de novo. O plugin core
editado que fica segura o `safety-net.sh`, o `trava-pleno.py` e o `settings.json` com o deny; com o
arquivo ilegível, a peça citada por hook fica, e o remover diz por quê.

#### AC-505 — O projeto só com OpenCode não fica barrado (V2)
Instala e atualiza com saída 0. Com a trava instalada, o atualizar copia o `settings.json` e o
`safety-net.fixtures.txt` que faltam, sem sobrescrever; sem o script ou a lista, as mensagens dizem o
comando. O projeto que já usa o Claude Code continua detectado na instalação nova.

#### AC-506 — O inventário falha fechado (V3)
Sem `$skill/SKILL.md`, ou com o achador falhando, o verificador sai com erro. Todo `<...>` fora de
comentário nos modelos de shell está declarado, toda lacuna declarada aparece fora de comentário, e a
cópia instalada mostra a lacuna nova como pendência.

#### AC-507 — Nenhum comando que só o GNU tem (V5)
O teste reprova `find -printf`, `readlink -f`, `sed -r`, `grep -P`, `stat -c` e `date -d` sem alternativa
em peça, modelo e roteiro, e o kit passa. O `ATUALIZAR.md` ganha a entrada no Passo 4.

#### AC-508 — O harness da trava não depende do Laravel
Os dois casos `por_raiz` passam num projeto que tirou a negação de `bootstrap/cache`.

#### AC-509 — O remover reconhece a cópia de qualquer versão
A cópia não preenchida da v1.4.0 do inventário, da análise e do `settings.json` é reconhecida depois
que o modelo muda, e o pacote leva os modelos.

#### AC-510 — A 1.4.1 diz o que corrigiu e o que ainda falta
A seção "Próxima versão" do CHANGELOG vira a v1.4.1, com uma linha por correção e o V4 como problema
conhecido: o caminho manual e as 9 fixtures a trocar. A DOCUMENTACAO traz o campo `trava` e o sinal
`runtime`.

## Grafo de execução

```plano
limite: 4
devs: 1
justificativa: 12 tarefas em 5 etapas; as etapas 1 e 2 têm 4 independentes cada, e o gargalo é o atualizar.py, que o V6 e depois o V2 escrevem

### T-501 — O comando do modelo confere a peça, e a trava entra no manifesto (V6) [concluida]
- refs: AC-501
- depende: -
- escreve: pecas/claude/settings.json, maquina.json, tests/manifesto.test.py, tests/peca-ausente.test.py, manutencao/ligar-no-kit.py, tests/ligar-no-kit.test.py
- possui: ComandoConfere
- le: -
- contexto: docs/plans/031226-o-kit-dono-do-codigo.md:415-427
- prova: com a peça presente, cada comando do modelo devolve o código dela (a trava passa o 2 e o 1); com a peça ausente, o aviso e o statusLine saem com 0, e a trava com 2 e a mensagem; o campo trava bate com o onFailure: block; os mutantes que tiram a conferência ou a trocam por && e || exit 0 fazem o teste falhar
- verifica: python3 tests/peca-ausente.test.py && python3 tests/manifesto.test.py && python3 tests/ligar-no-kit.test.py
- executor: pleno
- decidir: a forma portável da conferência, que termina citando a peça entre aspas sob $CLAUDE_PROJECT_DIR (o que o hooks_orfaos, o hooks_devidos e o ligar-no-kit procuram), e a mensagem da trava, que cobre a peça ausente e o runtime do Claude Code fora

### T-502 — O remover reescreve o settings.json antes de apagar (V1) [concluida]
- refs: AC-504
- depende: -
- escreve: remover.py, instalador/remocao.py, instalador/acoes.py, problemas.py, instalador/problemas.py, PROBLEMAS.md, tests/remover.test.py, tests/remocao.test.py, tests/instalar-acoes.test.py
- possui: -
- le: -
- contexto: docs/plans/031226-o-kit-dono-do-codigo.md:449-474
- prova: remover um projeto com o settings.json preenchido o deixa sem comando para arquivo ausente, sem o que o kit pôs e sem regra vazia, com o original no backup; com o plugin core editado, as três peças que ele usa ficam, com a pendência; com o arquivo ilegível, a peça citada por hook fica e a saída diz por quê; o PROBLEMAS.md sai da fonte; o mutante que tira a ação reescreve faz o teste falhar
- verifica: python3 tests/remover.test.py && python3 tests/remocao.test.py && python3 tests/instalar-acoes.test.py && python3 problemas.py --verificar
- executor: pleno
- decidir: o que a reescrita reconhece como do kit num settings.json preenchido, como ela entra antes de qualquer apaga, e a mensagem quando um apaga falha depois dela

### T-503 — Nenhum comando que só o GNU tem (V5) [concluida]
- refs: AC-507
- depende: -
- escreve: pecas/scripts/verificar-inventario.sh, pecas/spec/analyze/SKILL.md, ATUALIZAR.md, tests/portabilidade.test.sh
- possui: -
- le: -
- contexto: docs/plans/031226-o-kit-dono-do-codigo.md:517-528
- prova: o teste reprova cada um dos seis comandos sem alternativa declarada em peça, modelo e roteiro, e passa no kit corrigido; o mutante que devolve um find -printf ao inventário faz o teste falhar
- verifica: sh tests/portabilidade.test.sh
- executor: pleno
- decidir: como o teste reconhece a alternativa declarada e ignora comentário, prosa e o próprio teste, e a alternativa do date -d

### T-504 — Os casos do harness sem a negação do Laravel [concluida]
- refs: AC-508
- depende: -
- escreve: pecas/claude/hooks/safety-net.test.sh
- possui: -
- le: -
- contexto: docs/plans/031226-o-kit-dono-do-codigo.md:530-534
- prova: os dois casos por_raiz, perto da :301, passam sem a negação de bootstrap/cache; o mutante que tira a negação da pasta genérica faz um dos dois falhar
- verifica: sh pecas/claude/hooks/safety-net.test.sh
- executor: pleno
- decidir: a pasta genérica dos dois casos e de onde vem a negação dela

### T-505 — O inventário falha fechado, e a lacuna entra no manifesto (V3) [concluida]
- refs: AC-506
- depende: T-501, T-503
- escreve: maquina.json, pecas/scripts/verificar-inventario.sh, tests/lacunas.test.py, tests/instalar-pendencias.test.py
- possui: -
- le: -
- contexto: docs/plans/031226-o-kit-dono-do-codigo.md:504-515, docs/plans/031226-o-kit-dono-do-codigo.md:525-526
- prova: sem $skill/SKILL.md, ou com o achador falhando, o inventário sai com erro; os dois testes de classe passam, a lacuna do comentário do verificar-template.sh (:60) saiu do manifesto, e a cópia instalada mostra a lacuna nova como pendência; o mutante em que o inventário passa com o achador falhando faz o teste falhar
- verifica: python3 tests/lacunas.test.py && python3 tests/instalar-pendencias.test.py && sh tests/portabilidade.test.sh
- executor: pleno
- decidir: a lista explícita do que não é lacuna, para os 4 achados da regex estrita

### T-506 — O histórico leva o texto dos modelos das instâncias [concluida]
- refs: AC-509
- depende: T-502
- escreve: manutencao/gerar-historico.py, instalador/remocao.py, tests/gerar-historico.test.py, tests/remocao.test.py, tests/empacotamento.test.sh
- possui: -
- le: -
- contexto: docs/plans/031226-o-kit-dono-do-codigo.md:536-542
- prova: com um modelo atual diferente, montado no teste, a cópia não preenchida da v1.4.0 do inventário, da análise e do settings.json é reconhecida; o tarball leva os modelos, e o teste de empacotamento o confere pela porta npm; o mutante que compara só com o modelo atual faz o teste falhar
- verifica: python3 tests/gerar-historico.test.py && python3 tests/remocao.test.py && sh tests/empacotamento.test.sh
- executor: pleno
- decidir: como o histórico guarda o texto dos modelos e como o remover compara com cada versão, preenchendo antes

### T-507 — O atualizar acusa só o comando que barra (V6) [concluida]
- refs: AC-502
- depende: T-501
- escreve: atualizar.py, tests/atualizar.test.py
- possui: -
- le: ComandoConfere
- contexto: docs/plans/031226-o-kit-dono-do-codigo.md:415-447, pecas/claude/settings.json
- prova: o comando antigo que cita peça fora troca para o novo e o resto do arquivo não muda; em formato próprio, a saída dá as linhas e sai com 1; arquivo que falta no disco e comando novo não acusam; os allows das peças ausentes ficam; os 8 casos do experimento da versão anterior (tests/atualizar.test.py:743-835), que o formato novo quebra, voltam a passar; os mutantes que contam o arquivo ausente no disco ou tiram os allows fazem o teste falhar
- verifica: python3 tests/atualizar.test.py
- executor: pleno
- decidir: como reconhecer o formato antigo e trocar só o comando, no formato canônico; e, no experimento da versão anterior, se a peça presente também migra ou se a fiação se compara por evento e peça

### T-508 — As mensagens da trava dizem o comando (V2) [concluida]
- refs: AC-505
- depende: T-501, T-504
- escreve: pecas/claude/hooks/safety-net.sh, pecas/opencode/plugins/safety-net.js, pecas/claude/hooks/safety-net.test.sh, pecas/opencode/plugins/safety-net.test.mjs
- possui: -
- le: ComandoConfere
- contexto: docs/plans/031226-o-kit-dono-do-codigo.md:493-498, pecas/claude/settings.json
- prova: sem o script ou a lista, a mensagem do plugin e a do "lista ilegível" (safety-net.sh:640-642) dizem o comando da mensagem da trava, com um caso em cada harness, e o código de saída não muda; o mutante que tira o comando de uma mensagem faz o caso falhar
- verifica: sh pecas/claude/hooks/safety-net.test.sh && node pecas/opencode/plugins/safety-net.test.mjs
- executor: pleno
- decidir: como cada harness simula o script ou a lista ausente

### T-509 — O projeto só com OpenCode (V2) [concluida]
- refs: AC-505
- depende: T-501, T-505, T-507
- escreve: maquina.json, atualizar.py, instalador/copias.py, instalador/respostas.py, tests/manifesto.test.py, tests/instalar-copias.test.py, tests/atualizar.test.py, tests/instalar-cli.test.py, tests/instalar-perguntas.test.py
- possui: RegraRuntime
- le: -
- contexto: docs/plans/031226-o-kit-dono-do-codigo.md:476-502
- prova: o projeto só com OpenCode instala e atualiza com saída 0, sem hook órfão; o projeto que já usa o Claude Code continua detectado; com a trava instalada, o atualizar copia o settings.json e o safety-net.fixtures.txt que faltam, sem sobrescrever; os mutantes que tiram o runtime do _vale ou sobrescrevem a cópia fazem o teste falhar
- verifica: python3 tests/manifesto.test.py && python3 tests/instalar-copias.test.py && python3 tests/atualizar.test.py && python3 tests/instalar-cli.test.py && python3 tests/instalar-perguntas.test.py
- executor: pleno
- decidir: o critério do _vale, do detectados e do sinais para o sinal runtime, que não conta as instâncias de sinal runtime como Claude e não perde o projeto que já usa o Claude Code

### T-510 — As 768 combinações, numa função pura (V6) [concluida]
- refs: AC-503
- depende: T-501, T-509
- escreve: tests/combinacoes.test.py
- possui: -
- le: ComandoConfere, RegraRuntime
- contexto: docs/plans/031226-o-kit-dono-do-codigo.md:438-443
- prova: nas 512 combinações com o Claude Code, nenhum comando de trava aponta para peça que não se instala; nas 256 só com OpenCode, a trava sem peça é só a do Claude Code; o mutante que aponta um hook de trava para peça de opcional faz o teste falhar
- verifica: python3 tests/combinacoes.test.py
- executor: pleno
- decidir: de onde a função tira as peças instaladas de cada combinação, pela regra do instalador e sem copiá-la

### T-511 — O fluxo real com cada opcional sozinho, todos e nenhum (V6) [concluida]
- refs: AC-501, AC-503
- depende: T-501, T-506, T-507, T-509
- escreve: tests/fluxo-opcionais.test.sh
- possui: -
- le: ComandoConfere, RegraRuntime
- contexto: docs/plans/031226-o-kit-dono-do-codigo.md:426-443
- prova: em cada volta, o instalar termina sem "saiu 1", o settings.json fica igual ao modelo, o atualizar sai com 0 e o remover reconhece e remove; o mutante que devolve o formato antigo a um comando do modelo faz uma volta falhar
- verifica: sh tests/fluxo-opcionais.test.sh
- executor: pleno
- motivo_depende: o fluxo real só passa com o atualizar, o remover e o histórico já corrigidos
- decidir: como listar os opcionais do manifesto e o que conferir em cada volta

### T-512 — A 1.4.1 no CHANGELOG e na DOCUMENTACAO [concluida]
- refs: AC-510
- depende: T-505, T-508, T-510, T-511
- escreve: CHANGELOG.md, docs/DOCUMENTACAO.md
- possui: -
- le: -
- contexto: CHANGELOG.md, docs/plans/031226-o-kit-dono-do-codigo.md:544-552, docs/DOCUMENTACAO.md:1219-1224
- prova: a "Próxima versão" vira a v1.4.1, com uma linha por correção no formato da v1.4.0 e o V4 como problema conhecido (o caminho manual e as 9 fixtures); a DOCUMENTACAO lista o sinal runtime e o campo trava
- verifica: awk '/^## /{s=/1\.4\.1/} s && /^- /{n++} END{exit (n<8)}' CHANGELOG.md && ! grep -q '^## Próxima versão' CHANGELOG.md
- executor: mecanico
- motivo_depende: a entrada descreve o que o grafo entregou
```

## Conferência

O portão rodou em 04/12/2026, antes de apresentar a quebra, e foi a calibração da seção 9 do parecer,
uma vez. O juiz A, como hoje, no modelo da sessão, e o B, no Sonnet, receberam o mesmo prompt e o mesmo
escopo (este arquivo, o plano das linhas 413–557 e o código citado), com `effort: high` e as cinco
lentes, a de segurança inclusive. O critério foi fixado antes: o B passa se pegar todo BLOQUEIA aceito,
deixar de fora no máximo um CORRIGE aceito e não trouxer mais achados dispensados que o A.

- **Contagens:** A, 7 CORRIGE e 5 NOTAs; B, 7 CORRIGE e 5 NOTAs; nenhum BLOQUEIA. A triagem aceitou
  todos, sem dispensa: 13 defeitos distintos, já no grafo acima. Das 10 NOTAs, 6 entraram no grafo, 3
  repetem um CORRIGE do outro juiz e 1 fica registrada: o harness segue lendo o deny do `settings.json`
  do projeto (`safety-net.sh:83`).

| CORRIGE | Onde ficou | A | B |
|---|---|---|---|
| Só com OpenCode, a trava do Claude Code fica sem peça | Decidido na triagem; AC-503, T-510 | sim | sim |
| O formato novo quebra 8 casos do experimento da versão anterior | T-507 | sim | não |
| O tarball muda, e o empacotamento exige o esperado | T-506 | sim | não |
| O plugin editado que fica segura o que usa | AC-504, T-502 | sim | sim |
| Arquivo ilegível: a peça citada por hook fica | AC-504, T-502 | sim | não |
| O verifica da T-502 não rodava dois testes do escreve | T-502 | sim | NOTA |
| O V4 como problema conhecido na nota da versão | AC-510, T-512 | sim | sim |
| A "Próxima versão" vira v1.4.1, e o verifica era fraco | T-512 | sim | sim |
| O AC-501 só se prova depois da T-507 | T-511 | sim | não |
| Com a peça presente, a trava devolve o código dela | AC-501, T-501 | não | sim |
| O ligar-no-kit depende do fim do comando | T-501 | NOTA | sim |
| A detecção do Claude não perde o projeto que já o usa | AC-505, T-509 | não | sim |
| O contexto da T-501 e da T-508 cortava o item | T-501, T-508 | não | sim |

- **Calibração:** o A pegou 10 dos 13, e o B, 9. O B deixou de fora 4 CORRIGE aceitos, acima do máximo
  de um, e a peça `juiz` da 1.5.0 fica com `model: inherit`. Custo: A, 133 mil tokens e 50 chamadas; B,
  141 mil e 42. O teto de 30 turnos, só no prompt, não segurou nenhum dos dois: na peça, ele vai no
  frontmatter.
- **O que a rodada mostra:** cada juiz achou o que o outro não achou. O A achou as regressões rodando a
  suíte num clone; o B achou a forma de comando que abriria a trava. Só a união pegou os 13.
- **Não julgado:** o código, que ainda não existe; o CI no macOS; o tempo do fluxo da T-511.

## Fechamento

1. Cada tarefa com a `prova` vista e o mutante morto, e o validador deste arquivo verde.
2. O review critério por critério (nível 1): um `pleno` recebe este arquivo e o diff da fase e responde,
   AC por AC, atendido com teste, atendido sem teste ou não atendido, com arquivo:linha.
3. `sh testar.sh` verde aqui, e o CI no Linux e no macOS nas duas rodadas, conferido pelo `gh`.
4. O medidor: `python3 pecas/claude/medir-consumo.py`.
5. O lançamento: a troca de versão nos arquivos do `ad4347d` e a tag `v1.4.1`. A publicação é do dono.

## Execução

> 04/12/2026, numa sessão: as 12 tarefas em 5 etapas, um commit por tarefa, e a suíte verde em cada portão.

- **Corrigido no caminho:** a mensagem da trava não manda tirar a trava nem editar o `settings.json`, e
  cita `npx @bsdesenv/prumo instalar` (T-501). A do `safety-net.sh`, que serve aos dois runtimes, ficou
  neutra (T-508). A checagem do arquivo de rotas, fora do AC, saiu (T-505). E a detecção do Claude Code
  não perde o projeto de time sem marca do kit (T-509).
- **Review critério por critério:** AC-501 a 505, 508 e 509 atendidos com teste. O AC-506 tinha a brecha
  do achador em pipeline, e o AC-507 estava sem a entrada do Passo 4: os dois foram corrigidos em
  `f5b13ad`. Fica registrado que a `.claude/` só com o `settings.json` não conta como Claude Code; a
  pergunta dos runtimes deixa escolher.
- **CI:** a `main` em `f20804b` ficou verde nas três rodadas (3.8 no ubuntu-22.04, 3.12 no ubuntu-24.04 e
  3.12 no macos-15). A tag `v1.4.1` está anotada na `main`. Na tag e na `desenv`, a rodada do macos-15
  não pegou máquina ("not acquired... capacity constraints") e foi cancelada: é a fila do GitHub, não
  falha, e o mesmo commit passou no Mac pela `main`.
- **Pacote:** o `publicar` da tag terminou verde, e o `npm stage publish` deixou o `@bsdesenv/prumo@1.4.1`
  em stage, com proveniência. Aprovado pelo dono com 2FA, o npm serve a 1.4.1 como `latest`.
- **Custo:** cerca de 1,3 milhão de tokens nos executores, somados dos avisos de cada um. O contexto da
  sessão principal chegou a ~255 mil. A revisão no `mecanico` bateu no teto de 30 turnos sem relatório, e
  a T-509 caiu uma vez pelo limite da API e foi retomada. O medidor não separa a sessão: ele soma a janela
  e registra US$ 0,00 no Claude Code.
- **Custo medido depois, na transcrição (04/12/2026):** o 1,3 milhão é a soma do tamanho final de cada
  executor, não o que se gastou. A sessão principal releu 12,0 milhões de tokens do cache em 75 chamadas;
  a revisão de fechamento, no pleno, gastou 3,49 milhões em 41 turnos; a segunda opinião, no haiku, 1,41
  milhão em 30 turnos, sem relatório. Foram 7 voltas de retrabalho. A otimização está no
  [041226-4](041226-4-otimizacao-pela-f0.md).
