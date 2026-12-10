# Auditoria arquitetural: as travas que deixam passar, o executor que morre no teto e a doc que diverge

> 09/12/2026 · kit `prumo` · arquivo vivo · status: concluído · devs: 1 ·
> Nasce da auditoria arquitetural pedida pelo dono em 09/12/2026: 11 dimensões e o princípio "máxima economia de tokens mantendo a qualidade". As provas práticas já rodaram (ver `## Prova prática`); a revisão, a rodada combinada, os juízes e o diferencial final do safety-net terminaram; falta a aprovação do dono.
> Linha de base: `sh testar.sh`, 88 harnesses verdes.

pode sair: sim — fase fechada em 10/12/2026, ci: verde (e334542) nas três pernas (ubuntu-24.04, ubuntu-22.04 com Python 3.8, macos-15).

## Contexto

O kit tem achados que deixam passar o que devia barrar (o `rm -rf` em posição de comando, a conf que faz o hook sair 1 e libera tudo), um executor que morre no teto de turnos sem entregar relatório, uma gravação do `.claude/settings.json` que não é atômica, e uma doc que cita comando inexistente e contagens que não batem com o código.

Método: 15 levantamentos (modelo leve), 6 juízes independentes que receberam só a alegação, e reproduções do hook pela sessão. Os achados abaixo são os julgados; os refutados e a preferência ficam registrados, fora do plano.

Este plano reúne os achados julgados, as decisões do dono e as tarefas. Nada dele foi feito. Antes de ser dado como certo, passa pela prova prática e pela revisão.

## Fora de escopo

- `rm -r` sem `-f` fica fora (D11; confirmado pelo dono em 09/12/2026, QF-003).
- Mudar código de saída: só documentar (D8; confirmado pelo dono em 09/12/2026, QF-004). Os códigos são contrato público.
- O degrau do fable: decidido pelo dono em 09/12/2026 (D13; QF-005 respondida); a T-1814 o implementa.
- Pipe para shell estreito (D10): o dono manteve o desenho principal em 09/12/2026 (QF-002); a T-1821 soma só os casos de substituição.
- Responsabilidades misturadas (`medir-consumo.py` resumindo, `atualizar.py` com `main` de 271 linhas, `instalar.py` com 50 funções) e o padrão `aplicar=False`: dívida das F2 a F7 do 031226, arquivada pelo dono. Não entra aqui.
- Próxima rodada, a provar: um mecanismo estrutural para o achado 15, um hook que conta as chamadas do subagente e manda entregar a 90% do teto. A regra em texto reduz o problema, mas não basta, porque o agente não conta as próprias respostas; o hook entra só depois de provado.
- Achados sem tarefa neste plano, por decisão de escopo ou por nota: 10 (nota, melhor esforço), 20 (`analyze/SKILL.md` sem checagem determinística), 25 (`status:` lido por três regras, só com entrada que nenhum plano real tem) e 27 (tempo do safety-net, não token). O achado 21 (divisão da IMPLEMENT do `pecas/spec/SKILL.md`) está refutado (ver `### Refutados`); não há divisão neste plano.

---

## Decisões

- **D1. Na trava só se soma.** Nenhum bloqueio de hoje se perde. A suíte de fixtures fica igual, e cada caso novo fica vermelho no código antigo (mutação). Duas rodadas de juízes sobre o diff das tarefas de trava (T-1816 a T-1821), com o procedimento de `pecas/spec/templates/juiz.md`.
- **D2. O rm reaproveita o localizador do shred.** O localizador de início de comando da regra do shred (`safety-net.sh:1318-1330`) vira o da regra do rm, e soma `busybox`. Os dois PREFIXOS (`:110` e `:742`) viram um superconjunto.
- **D3. Conf com erro barra (fecha).** Conf que não carrega barra o comando, com mensagem que cita o arquivo. Igual nos dois runtimes (hook e plugin do OpenCode). O conf só define variáveis, e é lido duas vezes (num subshell para conferir, e de verdade); isso fica escrito na tarefa. Mudança de comportamento: conf com erro passa a barrar todo comando no Claude Code; confirmada pelo dono em 09/12/2026 (QF-006).
- **D4. Executor com regra de orçamento.** O executor ganha a regra no corpo: perto do teto (90%), para e entrega o que tem: o executor com `STATUS: bloqueado` e `orçamento` em RESTA, a etapa e o condutor com `STATUS: limite` (ajustado ao patch de prova por decisão do dono em 10/12/2026). O modelo de prompt ganha a linha `Orçamento`. O `roteamento.md:125` passa a dizer o que o runtime faz (o teto encerra sem relatório).
- **D5. A busca que passa se ensina.** A busca que passa se ensina (`git grep`, ou `grep -rn --exclude-dir=.claude`). A trava e o log não mudam.
- **D6. Um gravador atômico único** no `instalador/borda` para o `settings.json` e os JSON do projeto. O do remover passa a usá-lo.
- **D7. Modelos por degrau com teste de coerência.** Os hooks não importam `instalador/`, então o teste lê as listas. Para o fable, vale a decisão D13: ele ganha degrau (T-1814), com a queda para o opus, e `tests/modelos-coerencia.test.py` amarra as listas.
- **D8. Códigos de saída só documentados.** Contrato público: a documentação diz o que cada código quer dizer, sem mudar nenhum.
- **D9. SKILL.md: medir antes.** O medidor passa a mostrar a linha SKILLS, que conta cargas pela ferramenta Skill (T-1815). Os prompts e a divisão da skill não são tarefa deste plano (achado 21 refutado).
- **D10. Pipe para shell estreito é decisão do dono.** Vai contra o só somar. A prova roda os dois desenhos (T-1821). O dono manteve o principal (0 perdas) em 09/12/2026 (QF-002).
- **D13. Fable: degrau com queda para o opus (QF-005, respondida pelo dono em 09/12/2026).** O Prumo é público, e o fable vale para quem tem; nunca é padrão; quando chamado e indisponível, cai para o opus, em último caso; a queda parte da escolha feita no instalador. O desenho e as provas estão na T-1814.
- **D11. `rm -r` sem `-f` fica fora.** Confirmado pelo dono em 09/12/2026 (QF-003).
- **D12. Ordem do menor risco ao maior.** Reformatação nunca no mesmo diff de lógica. Mudança que toca `spec/` leva a doc ou `Spec-OK:` no commit.

---

## Achados julgados

Cada achado: número, severidade, arquivo:linha, o que é, a prova e a tarefa que o cobre.

### Crítica

- **1** · `pecas/claude/hooks/safety-net.sh:1251` · o `rm -rf` só é achado depois de `^ ; | & \` $(` e de `xargs -exec`. Passam `for …; do rm -rf`, `if …; then rm -rf`, `(rm -rf x)`, `{ rm -rf x; }`, `\rm`, `command rm`, `env rm`, `time rm`, `nice rm`, `timeout 5 rm`, `/bin/rm`, `busybox rm`, e rimraf/del-cli chamados direto (npx, pnpm dlx, bunx, yarn). O localizador do shred (`:1318-1330`) pega tudo menos busybox, sem falso positivo em `echo "rm -rf x"`, `grep -n 'rm -rf'`, `git log --grep=rm`; os dois PREFIXOS (`:110` e `:742`) divergem. Prova: hook rodado. Cobre: T-1816, T-1817.

### Alta

- **2** · `safety-net.sh` · seis regras barram sem caso de teste que espere o bloqueio: `stash drop`, `reflog expire`, `chmod a+rwx`, `history -c`, `kubectl --all`, `migrate:reset`. Prova: grep nos fixtures e o grupo D do harness (seis de sete barravam; `git push origin --delete` passava, exit 0, e vai à T-1817). Cobre: T-1807 e T-1817.
- **3** · `instalador/problemas.py:620` (a fonte, em `markdown()`), `PROBLEMAS.md:7` (gerado por `problemas.py --markdown`) e `bin/prumo.mjs:105` (manual) · mandam rodar `problemas editada-core`, que sai 1; o nome é `editada`. Prova: comando rodado (doc.txt, A). Cobre: T-1800.
- **13** · `safety-net.sh:63-66` · `. "$CONF"` depois de `set -u`: conf com variável indefinida ou `exit 1` faz o hook sair 1, e o Claude Code deixa passar todo comando; conf com erro de sintaxe sai 0 e passa nos dois runtimes. O plugin do OpenCode (`pecas/opencode/plugins/safety-net.js:115`) já trata qualquer saída fora de 0 e 2 como bloqueio, então o furo era só do Claude Code. Prova: 4 variantes de conf quebrado (travas.txt, 2 e 3). Cobre: T-1818.
- **14** · `safety-net.sh:1370` · `schema::(drop|dropifexists|dropcolumn)\b` deixa passar `Schema::dropColumns` e `Schema::dropAllTables`; `regras.md:52/59` promete `Schema::drop*` sem escape. Prova: hook rodado. Cobre: T-1819.
- **15** · `pecas/spec/templates/roteamento.md:125` · diz que o worker no teto devolve trabalho parcial, mas o `maxTurns` encerra sem relatório; só `juiz-forte` e `juiz-medio` têm regra de orçamento; `pecas/spec/SKILL.md:140` não pede a linha. Fonte: observação desta auditoria, 09/12/2026, sem .txt nas provas: 3 de 11 executores bateram o teto sem relatório; um tinha orçamento acima do teto; dois tinham orçamento certo e mesmo assim chegaram a 60, e um achava ter gasto menos de 50; cerca de 8 respostas foram de espera de suíte. Evidência da revisão de 09/12/2026: o autor da prova do fable passou do corte de 45 (pela própria conta, cerca de 55), e o do incremento bateu 60. A regra em texto reduz o problema, mas não basta: o agente não conta as próprias respostas (ver `## Fora de escopo`). Cobre: T-1809, T-1810.
- **16** · `instalador/borda/settings.py:88,187,257` e `instalador/borda/projeto.py:61` · o `.claude/settings.json` é gravado com `open('w')` direto no instalar e no atualizar; só o remover é atômico (`instalador/acoes.py:297-306`); sem teste de interrupção. Cobre: T-1812.

### Média

- **4** · `docs/DOCUMENTACAO.md:167` e `:809` · dizem 11 em :167 (3 travas e 8 avisos, sem trava-frente e trava-aprovacao) e "onze hooks" em :809; são 13 scripts (5 travas e 8 avisos); a árvore `.claude/` omitia `trava-frente.py` e `trava-aprovacao.py` (doc.txt, B). Cobre: T-1801.
- **5** · `README.md:195-200` · a lista de rede omite `git fetch`/`push` e `gh` dos scripts de frentes (`pecas/scripts/frentes.sh`); atribui ao kit a conferência da tabela de preços, que é do agente (o medidor só compara datas, `pecas/claude/medir-consumo.py:89-116`). Cobre: T-1802.
- **6** · `docs/plans/README.md:14,16,17,20,21,50,51` · status diferente do topo de cada arquivo; faltam as linhas do `041226-6` e do `051226-1`: são 9 divergências, não 7 (doc.txt, D). Cobre: T-1803.
- **7** · `instalar.py:34,106,117` = `remover.py:31,41,52`; `instalador/git.py:25` = `instalador/remocao.py:72`; fórmula da memória também em `instalador/borda/projeto.py:94`; docstring velha em `remover.py:53`. Cobre: T-1813.
- **8** · `pecas/claude/hooks/aviso-contexto.py:62` = `pecas/claude/statusline.py:68` (as faixas), sem teste que trave a igualdade. Cobre: T-1808.
- **17** · `pecas/claude/settings.json:82` · `Read(**/*.log)` com o log em `.claude/hooks/safety-net.log` barra `grep -rn X .` na raiz de todo projeto instalado; a mensagem ensina a saída, e nenhum agente a aprende antes. Prova: parte B do `provas/agentes-medicao.txt`: 0 de 9 corpos com a busca que passa; `grep -rn x .` barrado (rc 2), `git grep -n x` e `grep -rn --exclude-dir=.claude x .` passam (rc 0). Cobre: T-1811 (a busca que passa, D5); a trava e o log não mudam.
- **18** · `safety-net.sh:1395` · `grep -nE 'curl|wget' backup.sh` barrado como pipe para shell (falso positivo); o pipe real segue barrado. Prova: hook rodado. Cobre: T-1821 (condicional, D10).
- **19** · `instalador/modelos.py:31,36,46`; `instalador/respostas.py:46,50,52,261,270`; `problemas.py:243`; `instalar.py:28,70,964`; `pecas/claude/hooks/aviso-contexto.py:205,286,433-438` · modelos por degrau em listas literais sem teste de coerência; `fable` está em `ALIAS_CLAUDE` e fora de `DEGRAU` e da família do aviso-contexto. Cobre: T-1814.
- **20** · `pecas/spec/analyze/SKILL.md` (25 KB) · não pega comando inexistente na doc, contagem errada nem índice de planos; as checagens 6, 6B, 7, 7B e 7D são determinísticas. Sem tarefa neste plano (RESTA).
- **21** · refutado: ver `### Refutados`.

- 🟡 **28** · `pecas/claude/hooks/safety-net.test.sh` · cria as árvores de teste `.safety-net-arvore.*` e `.safety-net-repo.*` (esta com `.env` de fixture) no diretório atual; uma rodada interrompida em 04/12/2026 deixou as duas na raiz do kit, ignoradas pelo git. Fonte: observação desta revisão, sem .txt. Proposta: criá-las sob o TMPDIR; apagar a sobra é pergunta ao dono (QF-009). Cobre: nenhuma tarefa neste plano ainda; a proposta vai à revisão.

### Baixa

- **9** · `safety-net.sh:46` · `date -Iseconds`: o erro do `date` vaza ao stderr do hook; macOS não provado. Cobre: T-1820.
- **10** · `prumo_frente/regra.py:107-124` · sem o `verificar-plano.sh` a trava de frente passa calada (melhor esforço; nota). Sem tarefa.
- **11** · `bin/prumo.mjs:90,101-107` · literais da versão conferidos só no publicar (`manutencao/verificar-versao.sh`; `.github/workflows/publicar.yml:51`). Cobre: T-1806.
- **12** · `pecas/opencode/package.json` · dependência fixada sem import; a doc não diz que é o pino da 1.x (`131126-f2:86-91`). Cobre: T-1804.
- **22** · `pecas/claude/hooks/aviso-contexto.py:481-493` · injeta também nos turnos que são só notificação de tarefa (a repetição por prompt é decisão do dono, `051226-1`; a função que reconhece a notificação existe, `:101-114`). Cobre: T-1822.
- **23** · `pecas/claude/hooks/aviso-lote.py:41` · conta `ToolSearch`, `ReadNotifications`, `SendMessage` e o par `Write→Bash`; o teste só usa Bash. Cobre: T-1823; o par `Write→Bash` não muda neste plano (RESTA).
- **24** · códigos de saída: `atualizar.py:451` sai 1 para pendência e para erro; `instalar.py:1135-1140` mostra o erro como aviso; `problemas <inexistente>` sai 1 e o CLI sai 2; `medir-mcp.py` sai 0 com arquivo inexistente. Cobre: T-1804 (só documentar, D8).
- **25** · `status:` de plano lido por três regras (`verificar-plano.sh:1577` sem cerca e `:759` com; `assumir.sh:208`; `trava-aprovacao.py:62`); só divergem com entrada que nenhum plano real tem. Sem tarefa neste plano.
- **26** · `pecas/spec/templates/convencoes.md:204-206` · falta dizer que o `--no-verify` é o escape humano e que o safety-net o recusa ao agente numa cópia do kit. Cobre: T-1805.
- **27** · `safety-net.sh` · 5 `python3` por chamada Bash, ~215 ms (mediana de 7); tempo, não token. Sem tarefa neste plano.

### Refutados (não entram)

Achado 21 (`pecas/spec/SKILL.md`), refutado pela recontagem do juiz de coerência: 11 leituras da spec (10 por subagentes), 2 do `consumo/SKILL.md` e 1 do `ambiente-ia`; 12 das 14 já eram parciais (offset e limit), só 2 inteiras; o custo por carga inteira não são 14 leituras. A linha SKILLS do medidor fica (T-1815) e conta cargas pela ferramenta Skill, não Read. A trava-aprovacao decide pelo código de saída; "falta devs" coberto por `tests/atualizar-ajustes.test.py:145-160`; `--trocar` validado (`escolhas.py:116-130`); o `--no-verify` tem escopos diferentes; `dono.sh` sai 3, documentado; código morto: nenhum (347 arquivos, 563 funções Python, 433 funções de shell, 64 flags).

### Preferência (fora do plano)

Responsabilidades misturadas em `medir-consumo.py` (resumir), `atualizar.py` (`main`, 271 linhas), `instalar.py` (50 funções) e o padrão `aplicar=False`: dívida das F2 a F7 do 031226, arquivadas pelo dono.

### O que está bem

Camadas sem ciclo; `pecas/` não depende de `instalador/` nem de `manutencao/`; rede só no aviso-kit (uma vez por dia); nenhum hook chama LLM; instalar é idempotente e testado; contexto permanente de ~6,9 KB; portabilidade sem Bash 4, sem GNU e sem Python acima de 3.8, com o CI no macOS (Bash 3.2) e no Python 3.8.

---

## Histórias

### US-001 — Portão e doc que batem com o código

Como `mantenedor do kit`, quero que a doc e os portões digam o que o código faz, para que quem usa o kit não rode comando inexistente nem confie em número errado.

#### AC-1800 — A doc manda rodar o comando que existe

- **Dado** que `bin/prumo.mjs:105` e `PROBLEMAS.md:7` mandam rodar `problemas editada-core`, que sai 1, e que o nome do catálogo é `editada`
- **Quando** o teste confere os `problemas <nome>` citados nos textos do kit
- **Então** cada nome citado existe no catálogo, e `editada-core` não aparece em nenhum texto do kit

Verificação:
1. `python3 tests/doc-comandos.test.py`

#### AC-1801 — A doc conta os hooks que o settings liga

- **Dado** que `docs/DOCUMENTACAO.md:809` diz "onze hooks" e `:167` diz 11, e que `pecas/claude/settings.json` liga 13 scripts (5 travas e 8 avisos), e a árvore `.claude/` omitia `trava-frente.py` e `trava-aprovacao.py`
- **Quando** o teste conta os hooks pelo `settings.json`
- **Então** a doc diz o número que o `settings.json` liga, e o teste falha se os dois divergirem

Verificação:
1. `python3 tests/doc-hooks.test.py`

#### AC-1802 — A lista de rede do README bate com os scripts

- **Dado** que `README.md:195-200` omite `git fetch`, `git push` e `gh`, usados pelos scripts de frentes, e atribui ao kit a conferência da tabela de preços
- **Quando** o teste compara a lista com os comandos de rede dos scripts
- **Então** a lista traz `git fetch`, `git push` e `gh`, e o README não atribui ao kit a conferência da tabela de preços

Verificação:
1. `python3 tests/doc-rede.test.py`

#### AC-1803 — O índice de planos bate com o topo de cada plano

- **Dado** que `docs/plans/README.md` tem status diferente do topo de arquivos (linhas 14, 16, 17, 20, 21, 50 e 51) e não tem as linhas do `041226-6` e do `051226-1`
- **Quando** o teste compara a tabela com o cabeçalho de cada plano de `docs/plans`
- **Então** todo plano da pasta tem linha na tabela, com o mesmo status do topo

Verificação:
1. `python3 tests/indice-planos.test.py`

#### AC-1804 — A doc explica o pino do OpenCode e os códigos de saída

- **Dado** que `pecas/opencode/package.json` traz dependência fixada sem import, e a doc não diz que é o pino da 1.x (`131126-f2:86-91`); e que os códigos de saída divergem (`atualizar.py:451`, `instalar.py:1135-1140`, `problemas`, `medir-mcp.py`)
- **Quando** leio a `docs/DOCUMENTACAO.md`
- **Então** o pino tem o porquê escrito, e há uma tabela dos códigos de saída que diz o que cada um quer dizer, sem mudar nenhum código (D8)

Verificação:
1. `git grep -q 'pino' -- docs/DOCUMENTACAO.md && git grep -q 'códigos de saída' -- docs/DOCUMENTACAO.md`

#### AC-1805 — A convenção diz quem é o escape humano

- **Dado** que `pecas/spec/templates/convencoes.md:204-206` não diz que o `--no-verify` é o escape humano, nem que o safety-net o recusa ao agente numa cópia do kit
- **Quando** leio o trecho
- **Então** o texto diz as duas coisas

Verificação:
1. `git grep -q 'escape humano' -- pecas/spec/templates/convencoes.md`

#### AC-1806 — O portão de versão entra no testar.sh só sem vermelho falso

- **Dado** que `manutencao/verificar-versao.sh` confere os literais da versão só no publicar (`bin/prumo.mjs:90,101-107`; `.github/workflows/publicar.yml:51`)
- **Quando** a prova roda o `verificar-versao.sh` entre dois lançamentos
- **Então** o `testar.sh` roda o `verificar-versao.sh` com `v` mais a versão do `package.json`, não com a tag; a prova deu rc 0 com v1.5.1 e rc 1 com tag errada

Verificação:
1. `sh testar.sh`

### US-002 — Executor que entrega mesmo ao morrer no teto

Como `mantenedor do kit`, quero que o executor pare perto do teto e entregue o que tem, para que uma tarefa que não converge não some sem relatório.

#### AC-1809 — O executor para no teto e entrega o relatório parcial

- **Dado** que `pecas/spec/templates/roteamento.md:125` diz que o worker no teto devolve trabalho parcial, mas o `maxTurns` encerra sem relatório, e que só `juiz-forte` e `juiz-medio` têm regra de orçamento
- **Quando** o gerador produz as fontes e o teste confere
- **Então** os cinco agentes do Claude e os quatro do OpenCode têm a regra de orçamento no corpo, com o limiar de 90% do teto (levantamento 36 voltas, mecanico 27, pleno 54, etapa 108, condutor 54) e o formato de STATUS no teto (o executor devolve `bloqueado` com `orçamento` em RESTA; a etapa e o condutor devolvem `limite`), e a regra 12 (busca que passa) nos mesmos nove corpos; `python3 manutencao/gerar-agentes.py --verificar` sai 0

Verificação:
1. `python3 manutencao/gerar-agentes.py --verificar && python3 tests/agentes.test.py`

#### AC-1810 — A linha Orçamento entra no modelo de prompt e no roteamento

- **Dado** que `pecas/spec/SKILL.md:140` não pede a linha de orçamento, e que `roteamento.md:125` não diz o que o runtime faz no teto
- **Quando** leio o modelo de prompt e o roteamento
- **Então** o modelo de prompt tem a linha `Orçamento:` com o limiar de 90% do teto de cada agente, e o `roteamento.md:125` diz o que o runtime faz no teto (encerramento sem relatório, não trabalho parcial); a mudança leva `Spec-OK:` ou doc (D12)

Verificação:
1. `git grep -q 'Orçamento:' -- pecas/spec/SKILL.md`

#### AC-1811 — A busca que passa entra no operacao-barata, se couber

- **Dado** que a busca que passa (`git grep`, ou `grep -rn --exclude-dir=.claude`) não está no bloco de `pecas/spec/templates/operacao-barata.md`, e que o achado 17 mostra a busca no hook (agentes-medicao.txt, B)
- **Quando** meço os bytes do bloco antes e depois da inclusão
- **Então** a busca entra no bloco, e o bloco fica em até 8212 bytes

Verificação:
1. `test "$(wc -c < pecas/spec/templates/operacao-barata.md)" -le 8212`

### US-003 — Instalação que não corrompe o projeto

Como `mantenedor do kit`, quero que a instalação grave o `.claude/settings.json` de forma atômica e com uma só fonte para cada valor, para que uma interrupção não deixe o projeto quebrado.

#### AC-1812 — Um gravador atômico único escreve o settings e os JSON do projeto

- **Dado** que `instalador/borda/settings.py:88,187,257` e `instalador/borda/projeto.py:61` gravam com `open('w')` direto no instalar e no atualizar, e que só o remover é atômico (`instalador/acoes.py:297-306`)
- **Quando** um teste interrompe a gravação no meio
- **Então** o arquivo antigo fica íntegro, o remover usa o mesmo gravador, e nenhum caminho de gravação do `settings.json` abre o arquivo com `open('w')`; a saída é byte a byte igual à de hoje, e o teste tem um mutante que volta a gravar com `open('w')` e falha

Verificação:
1. `python3 tests/gravacao.test.py`

#### AC-1813 — As duplicadas do instalador viram uma só fonte, com a árvore igual

- **Dado** que a fórmula da memória e o literal de git estão repetidos (`instalar.py:34,106,117` = `remover.py:31,41,52`; `instalador/git.py:25` = `instalador/remocao.py:72`; `instalador/borda/projeto.py:94`; docstring velha em `remover.py:53`)
- **Quando** o instalar roda numa árvore de prova antes e depois da mudança
- **Então** a árvore instalada sai igual nos dois casos, e cada duplicada tem uma só fonte

Verificação:
1. `python3 tests/instalar.test.py && sh tests/instalacao.test.sh`

#### AC-1814 — Os modelos por degrau têm teste de coerência, sem o fable

- **Dado** que as listas de modelos por degrau são literais em `instalador/modelos.py`, `instalador/respostas.py`, `problemas.py`, `instalar.py` e `pecas/claude/hooks/aviso-contexto.py`, e que o fable está em `ALIAS_CLAUDE` e fora de `DEGRAU`; `tests/modelos.test.py:78` fixa hoje que o fable não tem degrau
- **Quando** o teste lê as listas
- **Então** as listas batem entre si, com o fable no degrau do opus (D13); o aviso-fable cai para o opus só para quem escolheu o fable; e o teste reprova uma lista que diverge das outras

Verificação:
1. `python3 tests/modelos-coerencia.test.py`
2. `python3 pecas/claude/hooks/aviso-fable.test.py`

### US-004 — Medição e avisos que dizem a verdade

Como `mantenedor do kit`, quero que a medição conte o que a spec chama e que os avisos não disparem sobre o que não é trabalho, para que a decisão de economia se apoie em número certo.

#### AC-1808 — As faixas do aviso de contexto têm teste de igualdade

- **Dado** que `pecas/claude/hooks/aviso-contexto.py:62` e `pecas/claude/statusline.py:68` têm as mesmas faixas em duplicata, sem teste que as compare
- **Quando** o teste compara as faixas dos dois arquivos, e depois muda uma delas sozinha numa cópia de prova
- **Então** o teste passa com as faixas iguais e reprova quando uma muda sozinha

Verificação:
1. `python3 tests/faixas.test.py`

#### AC-1815 — O medidor mostra as cargas de skill pela ferramenta Skill

- **Dado** que `pecas/claude/medir-consumo.py` não tem a linha SKILLS, e que a spec teve 0 cargas pela ferramenta Skill (as cargas são de outras skills)
- **Quando** o medidor roda sobre o histórico das transcrições
- **Então** a linha SKILLS traz as cargas por skill pela ferramenta Skill; o teste prova a contagem com um caso de `Skill`

Verificação:
1. `python3 tests/medir-skill.test.py`

#### AC-1822 — O aviso de contexto ignora a notificação de tarefa

- **Dado** que `pecas/claude/hooks/aviso-contexto.py:481-493` injeta também nos turnos que são só notificação de tarefa, e que a função que reconhece a notificação já existe (`:101-114`)
- **Quando** chega um turno que é só notificação de tarefa
- **Então** o aviso não injeta nesse turno, e o teste prova o caso. Medido: as injeções em notificação de tarefa vão de 5 para 0; os pedidos reais seguem com 2 de 2 (agentes-medicao.txt, D); a repetição por prompt é decisão do 051226-1 (QF-007)

Verificação:
1. `python3 pecas/claude/hooks/aviso-contexto.test.py`

#### AC-1823 — O aviso de lote não conta ToolSearch, ReadNotifications nem SendMessage

- **Dado** que `pecas/claude/hooks/aviso-lote.py:41` conta `ToolSearch`, `ReadNotifications`, `SendMessage` e o par `Write→Bash`, e que o teste só usa Bash
- **Quando** o teste roda com cada uma das três ferramentas em sequência
- **Então** nenhuma delas conta para o lote; o par `Write→Bash` não muda neste plano (RESTA). Medido: a sessão principal vai de 10 disparos para 8, e os subagentes seguem com 93. Write e Edit não saem da conta: a réplica sem eles tira 3 disparos da principal e 2 dos subagentes, e a prova não diz que eram falsos

Verificação:
1. `python3 pecas/claude/hooks/aviso-lote.test.py`

#### AC-1824 — O teste dos agentes barra a regressão das regras de orçamento e de busca

- **Dado** que a T-1809 pôs a regra de orçamento e a regra 12 (busca que passa) nos corpos dos agentes, e que os testes do patch de prova (`provas/agentes-medicao.patch`, parte de `tests/agentes.test.py`) ficaram fora do `escreve` dela
- **Quando** `tests/agentes.test.py` roda
- **Então** ele confere, nos cinco agentes do Claude e nos quatro do OpenCode, a regra de orçamento com o limiar de 90% do teto (levantamento 36, mecanico 27, pleno 54, etapa 108, condutor 54) e a regra 12; tirar a regra de um corpo gerado faz o teste reprovar

Verificação:
1. `python3 tests/agentes.test.py`

### US-005 — Travas que barram o que devem, sem barrar o que não devem

Como `mantenedor do kit`, quero que cada regra de bloqueio tenha caso que a prove e que as buscas comuns passem, para que o hook proteja sem atrapalhar o trabalho.

#### AC-1807 — As seis regras sem caso ganham o caso de bloqueio

- **Dado** que o `safety-net.sh` barra `stash drop`, `reflog expire`, `chmod a+rwx`, `history -c`, `kubectl --all` e `migrate:reset` (o `git push origin --delete` não barrava: vai à T-1817), e que nenhum caso de `pecas/claude/hooks/safety-net.fixtures.txt` espera esse bloqueio
- **Quando** o harness roda
- **Então** cada uma das seis tem caso que espera o bloqueio, e o harness segue verde

Verificação:
1. `sh pecas/claude/hooks/safety-net.test.sh`

#### AC-1816 — O rm é barrado em qualquer posição de comando

- **Dado** que `safety-net.sh:1251` só acha `rm -rf` depois de `^ ; | & \` $(` e de `xargs -exec`, e que os dois PREFIXOS (`:110` e `:742`) divergem
- **Quando** o hook roda com as formas do achado 1
- **Então** `for …; do rm -rf`, `if …; then rm -rf`, `(rm -rf x)`, `{ rm -rf x; }`, `\rm`, `command rm`, `env rm`, `time rm`, `nice rm`, `timeout 5 rm`, `/bin/rm` e `busybox rm` são barrados; e passam `echo "rm -rf x"`, `grep -n 'rm -rf' a.sh`, `git log --grep=rm`, `rm arquivo.txt` e `rm -f arquivo.txt`
- **E** o envoltório com argumento não lê o `.env`: `timeout 5 cat .env`, `nice -n 5 cat .env`, `ionice`, `stdbuf`, `setsid`, `doas`, `busybox` e `env -u X cat .env` são barrados, e também a atribuição antes do comando (`FOO=1 rm -rf x`), `sudo -u x cat .env` e a flag depois do operando (`rm x -rf`) (achado novo, crítico: o hook antigo deixava passar, exit 0)

Verificação:
1. `sh pecas/claude/hooks/safety-net.test.sh`
2. `sh pecas/claude/hooks/safety-net.test.sh` (os casos do envoltório)

#### AC-1817 — rimraf, del-cli e o git push de remoção são barrados em posição de comando

- **Dado** que `npx`, `pnpm dlx`, `bunx` e `yarn` chamam rimraf ou del-cli direto e passam pelo hook
- **Quando** o hook roda com `npx rimraf pasta`, `pnpm dlx rimraf pasta`, `bunx del-cli pasta` e `yarn rimraf pasta`
- **Então** os quatro são barrados, e `git push origin --delete x`, `git push origin -d x` e `--delete=x` também, com as opções globais de git (`git -C . push --force`) e a força em qualquer posição e em grupo curto (`git push -fd origin x`); passam `npm i -D rimraf` e `grep rimraf package.json`. `git push origin :ref` é limite registrado (juiz de travas, rodada 2), não tratado; o hook lido por `sh` não quebra (guarda de portabilidade: `sh -n` e quatro execuções)

Verificação:
1. `sh pecas/claude/hooks/safety-net.test.sh`

#### AC-1818 — A conf com erro barra, nos dois runtimes

- **Dado** que `safety-net.sh:63-66` faz `. "$CONF"` sob `set -u`: conf com variável indefinida ou com `exit 1` faz o hook sair 1, e o Claude Code deixa passar todo comando; o plugin do OpenCode trata 1 como bloqueio
- **Quando** a conf é carregada com erro, e depois sem erro
- **Então** com erro o hook barra com mensagem que cita o arquivo, igual nos dois runtimes (D3), também para `exit 0`, `set -e`, `trap` de EXIT, ERR e DEBUG, `exec` e `set -n` (marca de fim no fd 3 e `trap -p`); sem erro, o comportamento não muda, e `BANCO_NASCE_DE_MIGRATION=1` libera o `migrate`; conf que redefine `exit` ou `block` como função é limite registrado

Verificação:
1. `sh pecas/claude/hooks/safety-net.test.sh && node pecas/opencode/plugins/safety-net.test.mjs`

#### AC-1819 — Schema::drop cobre todos os métodos, e hasColumn passa

- **Dado** que `safety-net.sh:1370` (`schema::(drop|dropifexists|dropcolumn)\b`) deixa passar `Schema::dropColumns` e `Schema::dropAllTables`, e que `regras.md:52/59` promete `Schema::drop*` sem escape
- **Quando** o hook roda com `Schema::dropColumns`, `Schema::dropAllTables` e `Schema::hasColumn`
- **Então** os dois primeiros são barrados, e `Schema::hasColumn` passa

Verificação:
1. `sh pecas/claude/hooks/safety-net.test.sh`

#### AC-1820 — O log tem data portável, e os leitores do log seguem lendo

- **Dado** que `safety-net.sh:46` usa `date -Iseconds`: o erro do `date` vaza ao stderr do hook, e o macOS não foi provado
- **Quando** o hook grava no log num sistema sem a opção GNU
- **Então** o log grava a data sem erro no stderr; não há leitor do log no repositório (conferido), e o formato novo é ISO 8601 com fuso, conferido linha a linha

Verificação:
1. `sh pecas/claude/hooks/safety-net.test.sh`

#### AC-1821 — O curl entregue a um shell é barrado em qualquer desenho; o pipe estreito é decisão do dono

- **Dado** que `safety-net.sh:1395` barra `grep -nE 'curl|wget' backup.sh` como pipe para shell (falso positivo), e que o pipe real segue barrado
- **Quando** o hook roda o desenho principal e o estreito (D10), e os casos de substituição do item 5 do incremento
- **Então** `bash <(curl …)`, `sh -c "$(curl …)"` e `eval "$(curl …)"` barram nos dois desenhos; no principal, o falso positivo segue barrado e o pipe real também; no estreito, o falso positivo passa e 15 bloqueios reais se perdem. O dono decidiu pelo principal em 09/12/2026 (QF-002)

Verificação:
1. `sh pecas/claude/hooks/safety-net.test.sh`

---

## Notas técnicas

- **Ids.** `verificar-plano.sh --ids` diz que o plano novo começa em T-1800 (maior em uso: T-1714). Por isso as tarefas vão de T-1800 a T-1823, e cada AC leva o número da sua tarefa, de AC-1800 a AC-1823, como no 081226. Os ids de US e de ASM foram conferidos: não há nenhum em `docs/`.
- **Ordem.** Os 14 níveis do grafo seguem a ordem do menor risco ao maior (D12). A ordem entra no grafo como dependência de ordem, com `motivo_depende`. As dependências de arquivo estão nos campos `depende` das tarefas que compartilham arquivo (por exemplo, a T-1804 com a T-1801 em `docs/DOCUMENTACAO.md`, e as travas T-1816 a T-1821 em `safety-net.sh`).
- **Executor.** O texto não fixa o executor de cada tarefa. Usei o padrão do template (`mecanico`) e o `pleno` onde a tarefa tem uma pergunta de degrau que o plano não respondeu (ASM-1801).
- **Spec.** Toda tarefa que muda `pecas/spec` (T-1805, T-1810, T-1811, T-1814 e T-1815) diz no contexto se atualiza a doc ou se leva `Spec-OK:` no commit (D12).
- **Economia.** Cada número de economia do plano é medido (com a fonte no `.txt`) ou rotulado como estimativa. Estimativas: (a) a regra de orçamento soma de +632 a +680 bytes no corpo de cada executor, carregados a cada chamada (estimativa de 160 a 200 tokens); o pleno fica a 51 bytes do limite de 5120 do PREAMBULO_AGENTE (`pecas/scripts/verificar-preambulo.sh:27`), risco registrado. (b) O SKILL.md tem 34427 bytes no kit (34534 no clone, depois da mudança); a economia do SKILL.md não é estimada, porque 12 das 14 leituras já eram parciais.
- **Latência.** O custo de tempo das travas está medido em `## Prova prática`; não é token.
- **Fato de arquitetura (updatedInput).** Medido pelo juiz no Claude Code real: quando dois hooks PreToolUse devolvem `updatedInput` para a mesma chamada, vence o último que termina, sem fusão. Regra: um único dono da reescrita do Agent, ou composição explícita, como faz o `aviso-fable` com a `trava-pleno` (T-1814). Qualquer outro hook que reescreva o Agent pode desfazer a trava-pleno.
- **Avisos escreve-sem-o-teste (razão por grupo, no lugar de uma linha por tarefa).** T-1800 a T-1806 (doc e texto do instalador/problemas): os testes citados são guardas do arquivo e seguem verdes com o texto novo (doc.txt). T-1807 e T-1816 a T-1821 (só somam fixtures e regra no `safety-net.sh`): `manifesto`, `atualizar-caracterizacao` e `empacotamento` só listam o arquivo, sem hash nem conteúdo. T-1810 e T-1815 (SKILL.md e medidor): `skill-spec` e `montagem` rc 0 no clone. T-1809: `agentes.test.py` e `gerar-agentes --verificar` rc 0. T-1812 a T-1814: arquitetura, instalar-acoes, instalar-git, instalar-cli, remocao, remover e modelos rodaram (instalador.txt); `instalar.test.py`, `projeto`, `fonte` e `settings` ainda não rodaram no clone (RESTA). T-1822 e T-1823: os testes de aviso são os da própria tarefa.
- **Frente e branch.** Com `devs: 1`, frente e branch não entram no cabeçalho; se dão na aprovação.
- **Nomes novos.** Os testes novos (`tests/doc-comandos.test.py`, `tests/doc-hooks.test.py`, `tests/doc-rede.test.py`, `tests/indice-planos.test.py`, `tests/faixas.test.py`, `tests/modelos-coerencia.test.py`, `tests/medir-skill.test.py`, `tests/gravacao.test.py`) e o módulo `instalador/borda/gravacao.py` são propostas deste plano (ASM-1802). O hook `pecas/claude/hooks/aviso-fable.py` e o teste ao lado são da T-1814.
- **Mutação (D1).** Cada caso novo de trava entra antes do código e fica vermelho no código antigo; a suíte de fixtures que já existe não muda de resultado.
- **Juízes.** Duas rodadas de juízes sobre o diff das tarefas de trava (T-1816 a T-1821), com o procedimento de `pecas/spec/templates/juiz.md`.
- **Método do diferencial.** Três artefatos de montagem (`settings.json` ausente, `core.hooksPath` ausente e log desviado) mudaram o resultado; o harness entra no kit como teste, montando a árvore como projeto instalado.

## Suposições

| ID | Suposição | Status | Resolução |
|---|---|---|---|
| ASM-1800 | O limite do grafo é 3, o mesmo do 081226; a revisão absorve esse número de agentes | aberta | O dono confirma na aprovação |
| ASM-1801 | O executor de cada tarefa é o padrão `mecanico`, salvo onde a tarefa leva `decidir` | aberta | O dono confirma na aprovação |
| ASM-1802 | Os nomes dos testes novos e o módulo `instalador/borda/gravacao.py` são propostas | aberta | O dono confirma na aprovação |

## Perguntas em aberto

| ID | Pergunta | Status | Resposta |
|---|---|---|---|
| QF-001 | Aprovar este plano, com as etapas e a ordem do D12 | respondida | sim, em 09/12/2026: aprovado, com as etapas e a ordem do D12 |
| QF-002 | A T-1821 (pipe para shell estreito, D10) entra? Seis classes, quinze perdas; recomendado manter o principal (0 perdas; o falso positivo fica barrado, com desvio por `git grep`) | respondida | não entra: fica o desenho principal (0 perdas); a T-1821 soma só os casos de substituição |
| QF-003 | `rm -r` sem `-f` fica fora (D11)? | respondida | sim, fica fora (D11) |
| QF-004 | Códigos de saída só documentados, sem mudar (D8)? | respondida | sim, só documentar (D8) |
| QF-006 | A conf com erro passa a barrar todo comando no Claude Code (T-1818; hoje passa, e o OpenCode já barra)? Mudança de comportamento do dia a dia | respondida | sim: barra nos dois runtimes (D3); o CHANGELOG a marca como mudança de comportamento |
| QF-007 | O aviso-contexto deixa de injetar em turno de notificação de tarefa (T-1822)? A repetição por prompt é decisão do 051226-1 | respondida | sim: deixa de injetar (T-1822) |
| QF-008 | Os três juízes desta rodada (travas, coerência e fable) rodaram no mesmo modelo do autor: aceitar, ou repetir com outro modelo? | respondida | aceitos: as lentes diferem e as provas rodaram; o juízo de trava da execução segue o painel (D1) |
| QF-009 | Apagar as pastas `.safety-net-arvore.*` e `.safety-net-repo.*` deixadas na raiz do kit em 04/12/2026 (sobra de rodada interrompida, ignorada pelo git)? O achado 28 propõe criá-las sob o TMPDIR | respondida | sim: apagadas em 09/12/2026; criá-las sob o TMPDIR (achado 28) fica sem tarefa neste plano |

---

## Grafo de execução

```plano
limite: 3
devs: 1
justificativa: 24 tarefas em 14 níveis, na ordem do menor risco ao maior (D12), porque as travas (T-1816 a T-1821) escrevem o mesmo safety-net.sh e saem em série de propósito; a etapa 1 tem 6 tarefas e roda em duas levas de 3 pelo limite; o gargalo é o juízo de duas rodadas por diff de trava (D1), não o número de agentes
parada: a etapa seguinte não começa antes da prova da anterior; a T-1821 não muda o pipe (o dono manteve o principal, QF-002) e soma os casos de substituição; o fable ganha degrau por decisão do dono (D13, T-1814), com a queda para o opus; e o fecho, com a tag, só depois do CI nas três rodadas conferido pelo gh

### T-1800 — A doc manda rodar o comando que existe [concluida]
- refs: AC-1800
- depende: -
- escreve: bin/prumo.mjs, instalador/problemas.py, PROBLEMAS.md, tests/doc-comandos.test.py
- possui: -
- le: -
- contexto: instalador/problemas.py:620 (a fonte, em `markdown()`); PROBLEMAS.md é gerado com `problemas.py --markdown`; bin/prumo.mjs:105 é manual; tests/problemas.test.py:55 já prova que `editada` existe
- prova: o texto do kit manda rodar `problemas editada`, e todo `problemas <nome>` citado existe no catálogo
- verifica: python3 tests/doc-comandos.test.py
- executor: mecanico
- decidir: -

### T-1801 — A doc conta os hooks que o settings liga [concluida]
- refs: AC-1801
- depende: -
- escreve: docs/DOCUMENTACAO.md, tests/doc-hooks.test.py
- possui: -
- le: -
- contexto: pecas/claude/settings.json; docs/DOCUMENTACAO.md:167 e :809
- prova: a doc diz o número que o settings.json liga (13), a árvore `.claude/` traz `trava-frente.py` e `trava-aprovacao.py`, e o teste reprova a divergência
- verifica: python3 tests/doc-hooks.test.py
- executor: mecanico
- decidir: -

### T-1802 — A lista de rede do README bate com os scripts [concluida]
- refs: AC-1802
- depende: -
- escreve: README.md, tests/doc-rede.test.py
- possui: -
- le: -
- contexto: README.md:195-200; pecas/scripts/frentes.sh
- prova: a lista traz git fetch, git push e gh, e o README não atribui ao kit a tabela de preços
- verifica: python3 tests/doc-rede.test.py
- executor: mecanico
- decidir: -

### T-1803 — O índice de planos bate com o topo de cada plano [concluida]
- refs: AC-1803
- depende: -
- escreve: docs/plans/README.md, tests/indice-planos.test.py
- possui: -
- le: -
- contexto: docs/plans/README.md:14,16,17,20,21,50,51; faltam as linhas de 041226-6 e 051226-1 (9 divergências)
- prova: todo plano de docs/plans tem linha no índice, com o status do topo
- verifica: python3 tests/indice-planos.test.py
- executor: mecanico
- decidir: -

### T-1804 — A doc explica o pino do OpenCode e os códigos de saída [concluida]
- refs: AC-1804
- depende: T-1801
- escreve: docs/DOCUMENTACAO.md
- possui: -
- le: -
- contexto: pecas/opencode/package.json; atualizar.py:451; instalar.py:1135-1140
- prova: a doc diz o porquê do pino e tem a tabela dos códigos de saída, sem mudar código
- verifica: git grep -q 'pino' -- docs/DOCUMENTACAO.md && git grep -q 'códigos de saída' -- docs/DOCUMENTACAO.md
- executor: mecanico
- decidir: -

### T-1805 — A convenção diz o escape humano do --no-verify [concluida]
- refs: AC-1805
- depende: -
- escreve: pecas/spec/templates/convencoes.md
- possui: -
- le: -
- contexto: pecas/spec/templates/convencoes.md:204-206; Spec-OK: no commit (D12)
- prova: o trecho diz que o --no-verify é o escape humano e que o safety-net o recusa ao agente numa cópia do kit
- verifica: git grep -q 'escape humano' -- pecas/spec/templates/convencoes.md
- executor: mecanico
- decidir: -

### T-1806 — O portão de versão entra no testar.sh só sem vermelho falso [concluida]
- refs: AC-1806
- depende: -
- escreve: testar.sh
- possui: -
- le: -
- contexto: manutencao/verificar-versao.sh; bin/prumo.mjs:90,101-107; .github/workflows/publicar.yml:51; o portão roda com `v` mais a versão do package.json, não com a tag (sem isso, vermelho falso entre lançamentos)
- prova: v1.5.1 dá rc 0 nos dois kits; com tag errada (v1.5.2) dá rc 1 com 2 divergências (doc.txt, G)
- verifica: sh -n testar.sh
- executor: mecanico
- decidir: -

### T-1807 — As seis regras sem caso ganham o caso de bloqueio [concluida]
- refs: AC-1807
- depende: T-1800, T-1801, T-1802, T-1803, T-1804, T-1805, T-1806
- motivo_depende: ordem D12: nível 3 do grafo, depois do nível 2 (T-1804) e do nível 1
- escreve: pecas/claude/hooks/safety-net.fixtures.txt, pecas/claude/hooks/safety-net.test.sh
- possui: -
- le: -
- contexto: pecas/claude/hooks/safety-net.sh (as seis regras; o `git push origin --delete`, em :1274, vai à T-1817)
- prova: cada uma das seis regras tem caso que espera o bloqueio, e o harness segue verde (48 casos nas fixtures e 6 no test.sh; travas.txt, 1)
- verifica: sh pecas/claude/hooks/safety-net.test.sh
- executor: mecanico
- decidir: -

### T-1808 — As faixas do aviso de contexto têm teste de igualdade [concluida]
- refs: AC-1808
- depende: T-1800, T-1801, T-1802, T-1803, T-1804, T-1805, T-1806
- motivo_depende: ordem D12: nível 3 do grafo, depois do nível 2 (T-1804) e do nível 1
- escreve: tests/faixas.test.py
- possui: -
- le: -
- contexto: pecas/claude/hooks/aviso-contexto.py:62; pecas/claude/statusline.py:68
- prova: o teste passa com faixas iguais e reprova quando uma muda sozinha
- verifica: python3 tests/faixas.test.py
- executor: mecanico
- decidir: -

### T-1809 — O executor para no teto e entrega o relatório parcial [concluida]
- refs: AC-1809
- depende: T-1807, T-1808
- motivo_depende: ordem D12: nível 4 do grafo, depois do nível 3 (T-1807 e T-1808)
- escreve: manutencao/agentes/levantamento.md, manutencao/agentes/mecanico.md, manutencao/agentes/pleno.md, manutencao/agentes/etapa.md, manutencao/agentes/condutor.md, pecas/claude/agents/levantamento.md, pecas/claude/agents/mecanico.md, pecas/claude/agents/pleno.md, pecas/claude/agents/etapa.md, pecas/claude/agents/condutor.md, pecas/opencode/agents/mecanico.md, pecas/opencode/agents/pleno.md, pecas/opencode/agents/etapa.md, pecas/opencode/agents/condutor.md
- possui: -
- le: -
- contexto: pecas/spec/templates/roteamento.md:125; manutencao/agentes/juiz.md (a regra de orçamento que já existe); manutencao/gerar-agentes.py; tests/agentes.test.py
- prova: os cinco agentes do Claude e os quatro do OpenCode têm a regra no corpo, com o limiar de 90% do teto e o formato de STATUS (agentes gerados com a regra: de 4 de 13 para 13 de 13; agentes-medicao.txt, A), e a regra 12 (busca que passa), de 0 de 9 para 9 de 9 (agentes-medicao.txt, B); o gerador confere
- verifica: python3 manutencao/gerar-agentes.py --verificar && python3 tests/agentes.test.py
- executor: mecanico
- decidir: -

### T-1810 — A linha Orçamento entra no modelo de prompt e no roteamento [concluida]
- refs: AC-1810
- depende: T-1807, T-1808
- motivo_depende: ordem D12: nível 4 do grafo, depois do nível 3 (T-1807 e T-1808)
- escreve: pecas/spec/SKILL.md, pecas/spec/templates/roteamento.md
- possui: -
- le: -
- contexto: pecas/spec/SKILL.md:140; pecas/spec/templates/roteamento.md:125; Spec-OK no commit (D12)
- prova: o modelo de prompt tem a linha Orçamento, e o roteamento diz o que o runtime faz no teto
- verifica: git grep -q 'Orçamento:' -- pecas/spec/SKILL.md
- executor: mecanico
- decidir: -

### T-1811 — A busca que passa entra no operacao-barata, se couber [concluida]
- refs: AC-1811
- depende: T-1807, T-1808
- motivo_depende: ordem D12: nível 4 do grafo, depois do nível 3 (T-1807 e T-1808)
- escreve: pecas/spec/templates/operacao-barata.md
- possui: -
- le: -
- contexto: pecas/claude/settings.json:82 (achado 17); o limite de bytes é o medido na prova, 8212 (ASM-1803); Spec-OK: no commit (D12)
- prova: `operacao-barata.md` de 8130 para 8212 bytes; o hook barra `grep -rn x .` e passa `git grep -n x` (agentes-medicao.txt, B); a regra 12 nos 9 corpos de agente é da T-1809
- verifica: test "$(wc -c < pecas/spec/templates/operacao-barata.md)" -le 8212 && sh pecas/scripts/verificar-preambulo.sh > /dev/null
- executor: mecanico
- decidir: -

### T-1812 — Um gravador atômico único escreve o settings e os JSON do projeto [concluida]
- refs: AC-1812
- depende: T-1809, T-1810, T-1811
- motivo_depende: ordem D12: nível 5 do grafo, depois do nível 4 (T-1809 a T-1811)
- escreve: instalador/borda/gravacao.py, instalador/borda/settings.py, instalador/borda/projeto.py, instalador/borda/migracao.py, instalador/acoes.py, atualizar.py, tests/gravacao.test.py
- possui: -
- le: -
- contexto: instalador/acoes.py:297-306 (o gravador atômico do remover); os pontos de escrita que a prova cortou: `_linha_fora` (.gitignore), `instalador/borda/migracao.py:93`, `_kitjson` e `opencode.json`, e o kit.json de `atualizar.py:434`, que fica dentro do main e está NÃO CONFERIDO
- prova: com falha injetada no meio da escrita (limite de tamanho, metade do original), o original fica íntegro nos seis pontos medidos e no `_linha_fora` (instalador.txt, A); a saída é byte a byte igual ao kit atual (settings.json: fbbd25fd24ac na instalação normal; 00e1e14ad0c9 no atualizar sobre um settings.json desalinhado)
- verifica: python3 tests/gravacao.test.py
- executor: mecanico
- decidir: -

### T-1813 — As duplicadas do instalador viram uma só fonte, com a árvore igual [concluida]
- refs: AC-1813
- depende: T-1812
- escreve: instalar.py, remover.py, instalador/git.py, instalador/remocao.py, instalador/borda/projeto.py, instalador/respostas.py, instalador/nucleo/caminhos.py, instalador/borda/fonte.py
- possui: -
- le: -
- contexto: instalar.py:34,106,117; remover.py:31,41,52,53; instalador/git.py:25; instalador/remocao.py:72; instalador/borda/projeto.py:94; o `_git` é tripla (`respostas.git` é a terceira cópia); `caminho_mem` vai para `instalador/nucleo/caminhos.py`; `ler_manifesto` vai para `instalador/borda/fonte.py`
- prova: árvores iguais antes e depois (instalar e atualizar --aplicar com 213 arquivos, remover com 6; saída igual; ÁRVORES IGUAIS: True, em instalador.txt, B), e cada duplicada tem uma só fonte
- verifica: python3 tests/instalar.test.py && sh tests/instalacao.test.sh && ! git grep -q 'def _git(' -- instalar.py remover.py instalador ':!instalador/respostas.py'
- executor: mecanico
- decidir: -

### T-1814 — A queda do fable para o opus, com teste de coerência dos modelos [concluida]
- refs: AC-1814
- depende: T-1801, T-1812, T-1813
- motivo_depende: o teste lê as listas já com a fonte única da T-1813; `instalador/modelos.py` importa o gravador da T-1812; T-1801 e esta tarefa mudam `docs/DOCUMENTACAO.md`
- escreve: pecas/claude/hooks/aviso-fable.py, pecas/claude/hooks/aviso-fable.test.py, pecas/claude/hooks/aviso-contexto.py, pecas/claude/hooks/aviso-contexto.test.py, pecas/claude/settings.json, maquina.json, instalador/modelos.py, instalador/respostas.py, tests/modelos-coerencia.test.py, tests/modelos.test.py, tests/instalar-cli.test.py, tests/instalar-perguntas.test.py, tests/atualizar-fable.test.py, docs/DOCUMENTACAO.md, COMO-REPLICAR.md, pecas/spec/templates/ambiente-ia.md
- possui: -
- le: -
- contexto: o fable tem degrau por decisão do dono (D13): escolha, nunca padrão; chamado e indisponível, cai para o opus, em último caso; a queda parte da escolha feita no instalador. Listas que o teste amarra: `instalador/modelos.py:31,36,46`; `instalador/respostas.py:46,50,52,261,270`; `problemas.py:243`; `instalar.py:28,70,964`; `pecas/claude/hooks/aviso-contexto.py:205,286,433-438`. Desenho: o fable no degrau do opus; o aviso-contexto mapeia o fable para a família do opus, com o aviso de plano aprovado igual ao do opus. O hook novo `pecas/claude/hooks/aviso-fable.py` (fail-open, família aviso-*) tem os 5 eventos: PreToolUse (Agent|Task), PostToolUse (Agent|Task), PostToolUseFailure, SubagentStop e StopFailure. Só ele lê e grava a marca, por sessão, em `tempfile.gettempdir()/claude-aviso-fable/<session_id>` (/clear tenta o fable de novo). A detecção exige "API error" no PostToolUse, SubagentStop e StopFailure; a frase sozinha só vale no PostToolUseFailure. Composição com a trava-pleno: o hook roda a trava ao lado e devolve a entrada composta (o resultado é o mesmo em qualquer ordem); se a trava barra (exit 2), o hook se cala. Seletor: o fable não é padrão; o aviso com `--modelo claude:<papel>=opus` sai na escolha por flag; o atualizar preserva a escolha. Contagem: 14 hooks, 9 avisos (`docs/DOCUMENTACAO.md`: seção 10.3, árvore e tabela de momentos; COMO-REPLICAR.md; ambiente-ia.md). Toca `pecas/spec/templates/ambiente-ia.md`: o commit leva `Spec-OK:` (D12). Limites registrados: OpenCode sem queda em tempo de uso, e o seletor oferece o que o `opencode models` lista; a statusline mostra "?" no custo do fable, porque o `precos.json` não o tem; no modo `-p` o Claude Code cobra créditos de fable sem perguntar (doc oficial), então nenhuma prova do kit usa fable em `-p`.
- prova: `aviso-fable.test.py` com 51 passam (eram 35; o teste novo sobre o hook antigo dá 40 passam e 10 falham); mutação 15 de 15 mortos, todos por asserção; 3 mutantes das listas pegos pelo `modelos-coerencia` (instalador.txt); `doc-hooks` 41 (14 hooks, nove avisos); suítes verdes: modelos, modelos-coerencia, aviso-contexto (102 com a T-1814 sozinha; 104 com a T-1822), trava-pleno (47), instalar (79), instalar-cli (72), instalar-perguntas (58), atualizar-fable (9); portão comb5 com commit descartável, `sh testar.sh` 97 verdes, rc 0. Mecanismo no Claude Code real (`claude -p --model sonnet`, settings só de teste, fora do kit): PreToolUse(Agent) troca `haiku` por `sonnet` via updatedInput, e o PostToolUse registra `resolvedModel` "claude-sonnet-5-5". Juiz: 0 BLOQUEIA, 2 CORRIGE (já corrigidos: falha da trava-pleno sai calada; frase citada em SubagentStop não grava marca), 4 NOTA. NÃO CONFERIDO: o gatilho real (o evento e o texto que o Claude Code emite com o fable de verdade), porque uma chamada ao fable pode cobrar créditos; a ordem real dos hooks.
- verifica: python3 tests/modelos-coerencia.test.py && python3 pecas/claude/hooks/aviso-fable.test.py && python3 pecas/claude/hooks/aviso-contexto.test.py
- executor: mecanico
- decidir: -

### T-1815 — O medidor mostra as cargas de skill pela ferramenta Skill [concluida]
- refs: AC-1815
- depende: T-1812, T-1813, T-1814
- motivo_depende: ordem D12: nível 8 do grafo, depois do nível 7 (T-1814)
- escreve: pecas/claude/medir-consumo.py, tests/medir-skill.test.py
- possui: -
- le: -
- contexto: pecas/claude/medir-consumo.py (as linhas LOTE e DELEGACAO já existem; a linha SKILLS é nova, e conta cargas pela ferramenta Skill, não Read); o plano não toca `pecas/spec`
- prova: a linha SKILLS mostra as cargas pela ferramenta Skill por skill (no clone, `SKILLS 2 carregadas`: claude-api e anthropic-skills:docs; agentes-medicao.txt, C); a spec tem 0 delas
- verifica: python3 tests/medir-skill.test.py
- executor: pleno
- decidir: pergunta: a linha SKILLS sai separada das LOTE e DELEGACAO | sai dentro delas, como colunas

### T-1816 — O rm é barrado em qualquer posição de comando, e o envoltório não lê o .env [concluida]
- refs: AC-1816
- depende: T-1807, T-1815
- motivo_depende: ordem D12: nível 9 do grafo, depois do nível 8 (T-1815)
- escreve: pecas/claude/hooks/safety-net.sh, pecas/claude/hooks/safety-net.fixtures.txt
- possui: -
- le: -
- contexto: pecas/claude/hooks/safety-net.sh:110, :742, :793, :1251, :1302-1340 (o localizador do shred, D2, extraído como POSICAO_PY; `sem_prefixos()` em :135); o PREFIXOS de :793 não vira o conjunto literal sem reordenar o `processa()`, senão `nice`, `time` e `env` perdem o consumo de opção: ENVOLTORIOS e env são testados antes de PREFIXOS (:881)
- prova: os casos do achado 1 barram e os casos que passam seguem passando (nenhum bloqueio atual se perde: 443 casos anteriores verdes); os casos novos entram antes do código; a mutação com o hook antigo deixa 12 casos de rm fora das âncoras vermelhos e 8 do envoltório com .env (travas.txt, 2)
- verifica: sh pecas/claude/hooks/safety-net.test.sh
- executor: mecanico
- decidir: -

### T-1817 — rimraf, del-cli e o git push de remoção são barrados em posição de comando, e a aspa do GIT_ARG volta portável [concluida]
- refs: AC-1817
- depende: T-1816
- escreve: pecas/claude/hooks/safety-net.sh, pecas/claude/hooks/safety-net.fixtures.txt, pecas/claude/hooks/safety-net.test.sh
- possui: -
- le: -
- contexto: pecas/claude/hooks/safety-net.sh (o localizador de posição de comando, D2); `GIT_ARG` em `safety-net.sh:1290`: a aspa `$'…'` com `\'` impedia o sh/dash de ler o hook, e virou aspa portável com valor igual byte a byte (sha256 05184c7c...a918d6 nos dois). Os runtimes chamam o hook por bash (`pecas/claude/settings.json:161`, `pecas/opencode/plugins/safety-net.js:85`); só `manutencao/gerar-demonstracoes.py:64` usa sh
- prova: npx, pnpm dlx, bunx e yarn com rimraf ou del-cli são barrados, e `npm i -D rimraf` passa; `git push origin --delete x` e `-d` são barrados (hoje passam, exit 0: o grupo D tinha 6 de 7 barrando); guarda de portabilidade no `safety-net.test.sh` (bloco "Guarda de portabilidade": `sh -n` do hook e 4 execuções por sh): com a linha antiga, 719 passam e 5 falham; com a nova, 724 e 0; `tests/site.test.sh` pegou o erro, e as demonstrações regeneradas dão diff vazio contra o HEAD; `git push origin :ref` e `+ref` ficam como limite registrado (juiz de travas, rodada 2), não tratados
- verifica: sh pecas/claude/hooks/safety-net.test.sh && sh tests/site.test.sh
- executor: mecanico
- decidir: -

### T-1818 — A conf com erro barra, nos dois runtimes [concluida]
- refs: AC-1818
- depende: T-1817
- escreve: pecas/claude/hooks/safety-net.sh, pecas/claude/hooks/safety-net.fixtures.txt, pecas/opencode/plugins/safety-net.js, pecas/opencode/plugins/safety-net.test.mjs
- possui: -
- le: -
- contexto: pecas/claude/hooks/safety-net.sh:63-66; pecas/opencode/plugins/safety-net.js:115 (já trata saída fora de 0 e 2 como bloqueio); o conf só define variáveis, é lido num subshell para conferir (`set -u; . conf; exit 0`) e de verdade (D3)
- prova: conf com erro barra com a mensagem que cita o arquivo, nos dois runtimes; conf sem erro mantém o comportamento; limite registrado: conf que redefine `exit` ou `block` como função desliga a trava (já era assim); a correção barata, `declare -F exit block` depois da carga, é provada na execução com teste primeiro (juiz de travas, rodada 2, lacuna a)
- verifica: sh pecas/claude/hooks/safety-net.test.sh && node pecas/opencode/plugins/safety-net.test.mjs
- executor: mecanico
- decidir: -

### T-1819 — Schema::drop cobre todos os métodos, e hasColumn passa [concluida]
- refs: AC-1819
- depende: T-1818
- escreve: pecas/claude/hooks/safety-net.sh, pecas/claude/hooks/safety-net.fixtures.txt
- possui: -
- le: -
- contexto: pecas/claude/hooks/safety-net.sh:1370 (no clone, :1442); regras.md:52/59; limites registrados, por risco de falso positivo: `->dropColumn(` em closure de Schema::table, e `Schema::connection('x')->drop…`
- prova: Schema::dropColumns e Schema::dropAllTables são barrados, e Schema::hasColumn passa
- verifica: sh pecas/claude/hooks/safety-net.test.sh
- executor: mecanico
- decidir: -

### T-1820 — O log tem data portável, e os leitores seguem lendo [concluida]
- refs: AC-1820
- depende: T-1819
- escreve: pecas/claude/hooks/safety-net.sh, pecas/claude/hooks/safety-net.fixtures.txt
- possui: -
- le: -
- contexto: pecas/claude/hooks/safety-net.sh:46-47; leitores do log: nenhum no repositório (conferido com git grep; aviso-travas.py não lê)
- prova: o log grava a data sem erro no stderr, e os leitores seguem lendo o formato
- verifica: sh pecas/claude/hooks/safety-net.test.sh
- executor: mecanico
- decidir: -

### T-1821 — O curl entregue a um shell é barrado em qualquer desenho; o pipe estreito é decisão do dono [concluida]
- refs: AC-1821
- depende: T-1820
- escreve: pecas/claude/hooks/safety-net.sh, pecas/claude/hooks/safety-net.fixtures.txt
- possui: -
- le: -
- contexto: pecas/claude/hooks/safety-net.sh:1395; em qualquer desenho, `bash <(curl …)`, `sh -c "$(curl …)"` e `eval "$(curl …)"` barram pelo item 5 do incremento (travas-2.txt, 5); `git push origin :ref` é limite registrado (juiz de travas, rodada 2, 4b)
- prova: principal (o hook atual): o falso positivo `grep -nE 'curl|wget' backup.sh` segue barrado, e o pipe real também; estreito: o falso positivo passa, mas perde 15 bloqueios reais em seis classes (juiz-travas.txt, 8), entre eles `ssh host 'curl … | sh'`, `su -c`, `docker exec c bash -lc 'curl … | sh'` e pipe dentro de then, do e while; e soma `| zsh` e `| dash`; recomendação: o principal, com 0 perdas e o desvio por `git grep` (AC-1811)
- verifica: sh pecas/claude/hooks/safety-net.test.sh
- executor: pleno
- decidir: trava: como somar ao desenho principal os casos de substituição do item 5 do incremento (o curl por substituição de processo, por `sh -c` e por `eval`), sem mexer no pipe; o dono manteve o principal em 09/12/2026 (QF-002)

### T-1822 — O aviso de contexto ignora a notificação de tarefa [concluida]
- refs: AC-1822
- depende: T-1820
- motivo_depende: ordem D12: nível 14 do grafo, depois do nível 13 (T-1820)
- escreve: pecas/claude/hooks/aviso-contexto.py, pecas/claude/hooks/aviso-contexto.test.py
- possui: -
- le: -
- contexto: pecas/claude/hooks/aviso-contexto.py:101-114 (a função que reconhece a notificação)
- prova: um turno que é só notificação de tarefa não recebe o aviso
- verifica: python3 pecas/claude/hooks/aviso-contexto.test.py
- executor: mecanico
- decidir: -

### T-1823 — O aviso de lote não conta ToolSearch, ReadNotifications nem SendMessage [concluida]
- refs: AC-1823
- depende: T-1820
- motivo_depende: ordem D12: nível 14 do grafo, depois do nível 13 (T-1820)
- escreve: pecas/claude/hooks/aviso-lote.py, pecas/claude/hooks/aviso-lote.test.py
- possui: -
- le: -
- contexto: pecas/claude/hooks/aviso-lote.py:41
- prova: as três ferramentas não contam para o lote, e o par Write→Bash segue como está
- verifica: python3 pecas/claude/hooks/aviso-lote.test.py
- executor: mecanico
- decidir: -

### T-1824 — O teste dos agentes barra a regressão das regras de orçamento e de busca [concluida]
- refs: AC-1824
- depende: T-1820
- motivo_depende: ordem D12: nível 14 do grafo, depois do nível 13 (T-1820); acrescentada por decisão do dono em 10/12/2026, porque os testes do patch de prova da T-1809 ficaram fora do escreve dela
- escreve: tests/agentes.test.py
- possui: -
- le: -
- contexto: docs/plans/091226-auditoria-arquitetural/provas/agentes-medicao.patch (a parte de tests/agentes.test.py); manutencao/agentes/
- prova: o teste passa com as regras nos corpos e reprova com a regra de orçamento ou a regra 12 tirada de um agente gerado (mutação em cópia)
- verifica: python3 tests/agentes.test.py
- executor: mecanico
- decidir: -
```

## Prova prática

Os harnesses e patches estão em `docs/plans/091226-auditoria-arquitetural/provas/` (de outros agentes: citados aqui, não editados). Arquivos desta rodada, todos passando no `verificar-generico` arquivo por arquivo e no modo do pre-commit com a pasta em stage: `travas-2b.patch` e `.txt`, `fable.patch` e `.txt`, `juiz-fable.txt` e `diferencial-final.txt`. Cada área roda contra o kit atual (ANTES) e contra um clone com as mudanças (DEPOIS), em projetos simulados.

Método: o `instalar.py` recusa kit sujo, então o harness copia o kit e commita a cópia; o `testar.sh` pede `core.hooksPath .githooks` num clone e a lista de termos da máquina, e no CI `GITHUB_ACTIONS=true`. Nesta máquina de prova não há lista, então as suítes rodam com `GITHUB_ACTIONS=true`. Os juízes rodaram no mesmo modelo do autor (QF-008). As provas passam pelo `verificar-generico` antes do commit: um termo da lista local apareceu em `instalador.txt` e foi trocado por descrição genérica. Prova que cria peça nova termina com o portão inteiro, não só com as suítes relacionadas: a prova do fable passou nas suas suítes e quebrou o empacotamento; sem commit descartável, os arquivos novos fora do git fazem o manifesto, o `npm pack` e o instalar falharem. O fluxo normal, com commit antes do portão, não tem esse problema.

### Agentes, medição e avisos (`provas/agentes-medicao.txt`)

- Orçamento: agentes gerados com a regra, de 4 de 13 para 13 de 13; o modelo de prompt pede `Orçamento:`, de falso para verdadeiro; o roteamento diz trabalho parcial, de verdadeiro para falso; `gerar-agentes --verificar` e `tests/agentes.test.py` dão rc 0 nos dois.
- Busca que passa: corpos com `git grep` ou `--exclude-dir=.claude`, de 0 de 9 para 9 de 9; `operacao-barata.md` de 8130 para 8212 bytes; o hook barra `grep -rn x .` nos dois e passa `git grep -n x`.
- Medição: a linha SKILLS aparece no clone. A skill spec teve 0 cargas pelo Skill; as 2 cargas do Skill são outras skills (claude-api e anthropic-skills:docs). O SKILL.md foi lido 14 vezes por Read, 13 delas por subagentes. NÃO CONFERIDO: o clone sai 3 (falta o arquivo local de preços); o principal sai 0.
- Avisos: aviso-contexto em notificação de tarefa, de 5 injeções para 0; pedidos reais seguem 2 de 2. aviso-lote na sessão principal, de 10 disparos para 8; nos subagentes, 93 nos dois. A exclusão de Write e Edit não foi adotada: a réplica tiraria 3 disparos da principal e 2 dos subagentes, e a prova não diz que eram falsos.
- Suítes no clone: `gerar-agentes --verificar`, `agentes.test.py`, `aviso-lote.test.py`, `aviso-contexto.test.py` e `medir-consumo.test.py`, rc 0. NÃO CONFERIDO: `testar.sh` inteiro, que ainda rodava sem linha de fim.
- Mutação: não registrada no .txt. NÃO CONFERIDO.

### Travas (`provas/travas.txt`)

- Harness `provas/travas.py <raiz> [--pipe-estreito] [--so GRUPO]`, que instala o kit e roda o hook instalado (2 barra, 0 passa). ANTES: 24 casos fora do esperado, contra o kit principal. DEPOIS: 0, no clone. Desenho estreito: 0, e só o grupo F2 muda.
- Suítes: `safety-net.test.sh` no clone, 497 verdes (443 anteriores e 54 novos); no desenho estreito, 515; `safety-net.test.mjs` do OpenCode, 370; `testar.sh` no clone, 93 verdes.
- Mutação: hook antigo com as fixtures novas, 461 passam e 36 falham (rm fora das âncoras 12, rimraf e del-cli 8, Schema 2, `git push origin --delete` 2, envoltório com `.env` 8, conf quebrado 4). Nenhum bloqueio atual se perdeu.
- Latência: `ls` de 125 para 139 ms; pior caso de 244 para 280 ms (mediana de 7; nas repetições, 132 para 143 e 267 para 312).
- NÃO CONFERIDO: macOS (a data portável e o `grep -E` foram escritos para BSD, não rodados); as lacunas `->dropColumn(` em closure e `Schema::connection('x')->drop…` ficam como limite registrado; `git push origin :ref`, `bash <(curl …)` e `sh -c "$(curl …)"` foram vistos e não tratados (vão às T-1817 e T-1821); conf com efeito colateral roda duas vezes; o OpenCode foi provado só no plugin e no teste, não no runtime; leitor externo do log não procurado.

### Travas, incremento (`provas/travas-2.txt`)

- Base: `travas.patch` aplicado; o incremento (`travas-2.patch`) muda só `safety-net.sh`, `safety-net.fixtures.txt` e `safety-net.test.sh`. Contagem: 82 casos que barravam de menos passam a barrar; nenhum que barrava deixa de barrar; 131 que passavam seguem passando.
- Itens: (1) conf que fecha em falha (subshell como comando solto, com marca no fd 3, `trap -p` e teste de `set -e`): exit 0, set -e, trap de EXIT, ERR e DEBUG, exec e set -n passam a sair 2; (2) atribuição antes do comando (`FOO=1 rm -rf x`); (3) opções globais de git nas 22 regras (`git -C . push --force`); (4) sudo e doas com opção com argumento (`sudo -u x cat .env`); (5) curl/wget entregue a um shell por substituição (`bash <(curl …)`, `sh -c "$(curl …)"`, `eval "$(curl …)"`); (6) flag depois do operando (`rm x -rf`).
- Suítes: `safety-net.test.sh` de 497 para 715; `safety-net.test.mjs` de 370 para 578; mutação do hook antigo com 84 casos vermelhos; diferencial de 3.262 casos. O diferencial achou uma regressão (`git push --delete=x`), corrigida com fixture. A reexecução completa depois da correção é a rodada 2 do juiz: em andamento.
- Falsos positivos novos: `npx rimraf --help` (inevitável, rimraf em posição de comando); `timeout 5 cat .env.example` (correto, porque `.env*` já é negado pelo Read); `git push --dry-run -d origin x` (inofensivo). Seguem passando: `git rm -rf --cached x`, `docker rm -f x`, `npm i -D rimraf`, `grep rimraf package.json`, `git log --grep=rm`, `echo "rm -rf x"`.
- Latência: `ls` de 303 para 310 ms e de 299 para 315 ms (+2 a 5%); pior caso de 550 para 630 ms e de 592 para 687 ms (+14 a 16%), por um python3 a mais por chamada. Fundir rm, rimraf e shred numa chamada só é opção de otimização da T-1816.
- Limites registrados, sem tarefa: conf que redefine `exit` como função; `git push origin +ref` e `git push origin :ref`; `ssh host 'bash <(curl …)'`; `->dropColumn(` em closure e `Schema::connection('x')->drop…`.
- NÃO CONFERIDO: macOS, bash 3.2 e Python 3.8 (nenhum disponível nesta máquina). A prova é o CI da execução (macos-15 e ubuntu-22.04). OpenCode: o `.mjs` não tem caso de conf quebrado; a T-1818 soma um.

### Travas, rodada 2 (`provas/travas-2b.txt`, `provas/juiz-travas.txt`)

- Portabilidade: a aspa `$'…'` com `\'` na linha do `GIT_ARG` (`safety-net.sh:1290`) impedia o sh/dash de ler o hook. Virou aspa portável, com valor igual byte a byte. A guarda (`sh -n` e 4 execuções por sh) pegou o erro: com a linha antiga, 719 passam e 5 falham; com a nova, 724 e 0. Os runtimes chamam o hook por bash (`settings.json:161`, `safety-net.js:85`); só `gerar-demonstracoes.py:64` usa sh, e o risco era o site publicar o erro; quem pegou foi o `tests/site.test.sh`. As demonstrações regeneradas dão diff vazio contra o HEAD. NÃO CONFERIDO: macOS, e a semântica dos `$'\n'` do hook sob dash (não afeta o produto, que usa bash).
- Juiz de travas, rodada 2: suítes 719 (safety-net, antes da guarda) e 582 (node), reexecutadas depois da correção tardia do `--delete=`. Item 1 (conf com erro) aceito com ressalva; itens 2 a 6 aceitos pelas fixtures e pelo node. Lacunas: conf que redefine `exit` ou `block` como função desliga a trava (já era assim; limite na T-1818); `+ref`, `:ref` e `ssh host 'bash <(curl …)'` ficam como limites; `rm -r x # -f` passa a barrar (falso positivo raro, do lado seguro, registrado). Diferencial completo e os 116 comuns: NÃO CONFERIDOS.
- Comparação completa: feita (`provas/diferencial-final.txt`, seção "Conferência da sessão principal (09/12/2026)"). 14.922 casos por versão; 0 timeouts; 0 diferenças nas duas rodadas dos 116 comuns.
- Perdas reais: 0. As 69 linhas de perda são 41 casos de `git push` e `git commit` que passam com o `core.hooksPath` ligado (faltava no clone A).
- Falsos positivos: 2, já aceitos pelo juiz (`npx rimraf --help` e `timeout 5 cat .env.example`).
- Três artefatos de montagem mudaram o resultado: `settings.json` ausente, `core.hooksPath` ausente e log desviado. O `grep -rn rimraf .` que parecia falso positivo vinha do log desviado.

### Instalador (`provas/instalador.txt`)

- Gravação, com falha injetada no meio da escrita: ANTES, seis arquivos truncados (`settings.acertar_allows`, `settings.trocar_orfaos`, `settings.ligar_hooks`, `projeto.atribuicao`, `modelos.opencode.json`, `acoes.kit.json`) e o `_linha_fora` do .gitignore; o remover ficou íntegro. DEPOIS: todos íntegros, com JSON válido.
- Byte a byte: o `settings.json` do atualizar sobre um desalinhado dá sha `00e1e14ad0c9` nos dois; a instalação normal dá `fbbd25fd24ac` nos dois.
- Duplicadas: árvores iguais, com 213 arquivos no instalar e no atualizar, e 6 no remover; saída igual; códigos iguais (instalar 0, atualizar 1, remover 0).
- Modelos: o fable ganha degrau (D13, T-1814). `tests/modelos-coerencia.test.py`, novo, tinha 2 FALHAs antes (fable sem degrau; fable sem família); com 3 mutantes das listas pegos, e 15 outras provas verdes.
- Códigos de saída: só documentados; ANTES e DEPOIS dão os mesmos códigos.
- Suítes: `gravacao.test.py`, 9 verdes; `arquitetura`, `instalar-acoes`, `instalar-git`, `instalar-cli`, `remocao`, `remover` e `modelos`, verdes à parte. `testar.sh` no clone parou em `tests/gerar-historico` com 49 verdes e 1 FALHA, a `modelos-coerencia`, vermelha de propósito. NÃO CONFERIDO: o resultado final do `testar.sh`.
- NÃO CONFERIDO: a falha injetada em `atualizar.py:434` (dentro do main), que a prova não cobriu; `instalador/borda/migracao.py:93`, que não consta na prova; a mutação do `gravacao.test.py`, sem resultado registrado.

### Documentação (`provas/doc.txt`)

- Mudanças: `problemas editada` no `instalador/problemas.py:620`, no `bin/prumo.mjs:105` e no `PROBLEMAS.md:7` regenerado; 13 hooks, com trava-frente e trava-aprovacao na árvore; índice alinhado; README; `convencoes.md`; `testar.sh` com `verificar-versao.sh`.
- Testes: `doc-comandos`, de rc 1 com 2 FALHAs para rc 0 com 4 ok; `doc-hooks`, de 7 FALHAs para 39 ok; `indice-planos`, de 9 FALHAs para 225 ok; `faixas`, rc 0 nos dois (guarda).
- `verificar-versao.sh`: v1.5.1 dá rc 0; com tag errada (v1.5.2), rc 1 com 2 divergências.
- NÃO CONFERIDO: `testar.sh` com `GITHUB_ACTIONS=true` no clone, que parou com 26 verdes e sem FALHA, sem rc final; a mutação da guarda `faixas` (150 000 para 150 001), sem saída; o README (item C), que não tem teste próprio na prova.

### Fable (`provas/fable.txt`, `provas/juiz-fable.txt`)

- Queda do fable para o opus, com o desenho e as decisões na T-1814. Suítes verdes: `aviso-fable` 51 (eram 35), `aviso-contexto` 104, `trava-pleno` 47, `modelos` e `modelos-coerencia`, `instalar` 79, `instalar-cli` 72, `instalar-perguntas` 58, `doc-hooks` 41 (14 hooks, nove avisos), `atualizar-fable` 9. Mutação: 15 de 15 mortos, todos por asserção.
- Mecanismo no Claude Code real (`claude -p --model sonnet`, settings só de teste, fora do kit): PreToolUse(Agent) troca `haiku` por `sonnet` via updatedInput, e o PostToolUse registra `resolvedModel` "claude-sonnet-5-5"; fable não entrou em nenhuma chamada.
- Portão final, com combinado, travas-2, travas-2b e fable, num clone com commit descartável (comb5): `sh testar.sh` 97 verdes, rc 0 (antes 95, sem o fable).
- Juiz de fable: 0 BLOQUEIA, 2 CORRIGE (já corrigidos), 4 NOTA. NÃO CONFERIDO: o gatilho real (o evento e o texto que o Claude Code emite com o fable de verdade), porque uma chamada ao fable pode cobrar créditos. O OpenCode não tem queda em tempo de uso, e o seletor oferece o que o `opencode models` lista. A statusline mostra "?" no custo do fable (`precos.json` não o tem).

Rodada combinada (`provas/combinado.txt`): os quatro diffs (agentes-medicao, instalador, doc, travas) aplicados limpos, sem `--3way`; a execução foi por tarefa, não pelo `combinado.patch`, cujo trecho do README conflita com o índice já alterado no principal. Fable, opção 3: 11 cenários iguais byte a byte, mutante pego. `sh testar.sh` no clone: rc 0, 95 verdes (antes, 88). Harnesses batem com o esperado: doc 4, 39 e 229 ok; travas 63 casos; agentes-medicao; instalador A e D. O B difere só nas cópias instaladas de peças que outros diffs mudam, mais o `kit.json`; esperado, e a prova isolada vale. Mutação do faixas: pega. Portão final com o incremento: no clone comb5, 97 verdes, rc 0 (ver `### Fable`).

Juízes:
- Coerência: aceita com ressalva. T-1813 aceita; T-1811, T-1815 e T-1821 aceitam com ressalva. As ressalvas estão absorvidas nesta revisão.
- Travas, rodada 1: perda de bloqueio, falso positivo, OpenCode e mutação aceitos; conf, portabilidade e latência aceitos com ressalva; pipe estreito recusado como descrito. As ressalvas de conf e as lacunas foram fechadas pelo incremento.
- Travas, rodada 2: item 1 aceito com ressalva, itens 2 a 6 aceitos pelas fixtures e pelo node; o diferencial completo veio depois (`provas/diferencial-final.txt`): 0 perdas reais em 14.922 casos por versão, e a prova das travas está fechada. O juízo de trava sobre o diff da execução segue o painel (D1).
- Juízes desta rodada: 3 (travas, coerência e fable), todos no mesmo modelo do autor; QF-008: o dono os aceitou em 09/12/2026. A conferência dos 2 CORRIGE do fable foi feita pela prova do autor sobre os casos do juiz, não por um quarto juiz, porque o limite é 3 sem OK do dono.

## Fecho

- `sh testar.sh` verde ao fim de cada etapa e no fim do plano.
- O CI nas três rodadas (ubuntu-24.04 com Python 3.12, ubuntu-22.04 com Python 3.8, macos-15), conferido pelo `gh` antes de qualquer tag.
- `CHANGELOG.md` com a entrada em "Não lançado".
- `python3 pecas/claude/medir-consumo.py` no fim, para a linha da medição do plano.

## Conferência

Painel: `2 juízes · coerência e execução (T-1815, T-1821) · trava e segurança (T-1807, T-1814, T-1816 a T-1823)`. A coerência rodou no planejamento (`provas/juiz-coerencia.txt`); a trava, sobre o diff das tarefas de trava, depois da etapa 14.
trava e segurança · opus (juiz-forte; autores mecanico e pleno) · 2 BLOQUEIA, 1 CORRIGE, 1 NOTA (não fecha)
Aceitos: os dois BLOQUEIA (`git push -f` colado num separador, `;` `)` `&&`, deixava de barrar; o embrulho do POSICAO_PY voltava atrás exponencialmente, e `env` com 26 `A=1` levava 28 s, passando do teto do hook) e o CORRIGE (`-d` colado num separador). Corrigidos em 41948e7: âncora `\b`, alternativas disjuntas e um temporizador de 3 s que barra; 5 casos novos, vermelhos no código antigo; diferencial de 7000 comandos, 0 bloqueios perdidos.
Fechamento: opus · fecha. NOTA: grupo curto com dígito (`git push -4f`), que já passava antes (ao dono).
Acima do painel: trava e segurança, sobre as correções do CI (9389475 e e334542), porque mexem na trava. 9389475 · 0 BLOQUEIA, 1 CORRIGE (anterior ao plano: a conf com `exec 2>/dev/null` escondia o erro da checagem e o comando passava), corrigido em 02087a0. e334542 · 0 BLOQUEIA, 0 CORRIGE, LIMITE; rodada de LIMITE (orçamento 6) · fecha, 3 NOTA, nenhuma regressão no bash do sistema nem no 3.2.57.
Rebatidos: o LIMITE do fechamento (4 chamadas de 3 s cabem no teto?): o hook não tem `timeout` próprio, e o padrão do Claude Code é 60 s.
Ao dono: (1) a conf é lida com `.` e pode saber em qual carga está (`$BASH_SUBSHELL`): `if [ "$BASH_SUBSHELL" -eq 0 ]; then exit 0; fi` e `BLOCKED_EXIT_CODE=0` passam, já antes deste plano; isso contraria o "também para `exit 0`" do AC-1818. A correção de fundo é ler a conf como lista fechada de `CHAVE=valor`, sem executá-la; a mínima é `readonly` nos códigos de saída antes da carga; (2) `-4f` e `-d4` no `git push` (trocar `[a-z]*` por `[a-z0-9]*`); (3) a checagem estática de `case` dentro de `$( )` olha uma linha só.

## Comunicados

- **C-101226-0000-091226-auditoria-arquitetural → 091226-auditoria-arquitetural:** @e7521e0 MONTAGEM verifica-impossivel-no-kit: o verifica da T-1813 (`! git grep -q 'def _git'`) casava `def _git_config` (instalador/acoes.py:139), que fica, e não passava com a tarefa feita: padrão sem âncora que casa um nome mais longo. Corrigido pelo dono em 10/12/2026 para `'def _git('`. Pendente: a checagem no validador para padrão de `! git grep` sem âncora (gravado à mão: o `frentes.sh comunicar` recusa sem frente gravada, com um dev só).

## Execução

- Etapas 1 a 14 em 09 e 10/12/2026, uma `etapa` por etapa; da 3 em diante pelo `condutor`. Portão `sh testar.sh` verde ao fim de cada etapa (93 verdes na 1, 99 da 8 em diante).
- Parada na etapa 6: o verifica da T-1813 (`'def _git'`) casava `def _git_config` (MONTAGEM `verifica-impossivel-no-kit`, em `## Comunicados`). Decisões do dono em 10/12/2026 (1f824e0): o verifica ancora `'def _git('`; a AC-1809 e a D4 seguem o patch de prova (`bloqueado` com `orçamento` em RESTA; `limite` na etapa e no condutor); a T-1824 nova traz os testes dos agentes.
- Desvios registrados pelas etapas: na 4, um `git stash` desfeito na hora com `git stash pop` (nada se perdeu) e o patch de prova aplicado pela própria etapa; na 5 e na 9, o mecanico bateu no teto de 30 turnos sem relatório, e a etapa conferiu o diff e rodou o verifica; na 7, um `git checkout` sem argumento (só status); a T-1818 alterou o `safety-net.test.sh`, fora do `escreve`, por ser o harness do verifica.
- Correções depois do juiz e do CI: 41948e7 (juiz de trava); 9389475 (o `faixas.test` usava `ast.unparse`, que não existe no Python 3.8; o runner entrega o SIGPIPE ignorado e o `trap -p` cru barrava a conf válida); 02087a0 (a conf que cala o stderr); e334542 (o `$( )` do bash 3.2 do macOS não reconhece `case`, e o hook saía com 1 e não barrava; a trava que falha agora sai com 2).
- ci: verde (e334542).
- Medição (`medir-consumo.py`, 10/12/2026): Claude Code, histórico inteiro, 12331 chamadas, US$ 898.95; contexto por chamada, mediana 87k; acerto do cache, principal 96.9% e subagentes 93.7%.
- RESTA: a prova da T-1814 diz `aviso-contexto (104)`, e a tarefa sozinha dá 102 (104 com a T-1822; MONTAGEM sem bloqueio, `provas/fable.txt:75,138`); a fórmula da memória ainda se repete em `tests/atualizar-caracterizacao/base.py:231`, `manutencao/avaliacao/avaliar.py:218` e `pecas/claude/medir-consumo.py:51`; a lista do medir-consumo em `docs/DOCUMENTACAO.md:1176` não traz SKILLS, LOTE nem DELEGACAO; `instalador/problemas.py:4` cita `--markdown`, que não existe; o `doc-comandos.test` não varre `problemas.py`; o `verificar-preambulo.sh` acusa `.claude/agents/etapa.md` acima de 5120 bytes (já antes do plano); a checagem da conf ficou para o dono (`## Conferência`).
- Ajustes depois do fechamento (10/12/2026, pelo dono; a61ef33 e o commit seguinte): a prova da T-1814 diz 102 e 104; o cabeçalho do `problemas.py` cita o comando que existe; a DOCUMENTACAO lista SKILLS, LOTE e DELEGACAO do medir-consumo; o corpo da peça `etapa` vai ao índice como candidato. Do RESTA acima seguem abertos a fórmula da memória repetida, o `doc-comandos.test` que não varre o `problemas.py` e a checagem da conf (ao dono).
