# Parecer de consumo de 11/12/2026

> 11/12/2026 · kit `prumo` · parecer · status: decidido em 14/12/2026: melhorias 1, 2 e 3 aprovadas; nenhuma recusada nem em espera; a execução espera o plano · devs: 1 ·
> Janela de 14 dias (27/11 a 11/12/2026), pela skill `consumo`. Primeiro parecer: sem parecer anterior, sem linha de base gravada, sem ciclo a fechar. Nada foi aplicado; as melhorias esperam a decisão do dono, pelo número.

## Números

- **CUSTO POR ENTREGA US$ 6.54** (US$ 935.90 / 143 commits feat, fix ou refactor); por chamada US$ 0.071.
- Janela de 14 dias, 13249 chamadas no Claude Code (70,4% em subagente, meta 50%), contexto médio 124k, 19% das chamadas acima de 200k, pico 963k.
- Custo por componente: gravação de cache 36,6%, saída 35,8%, leitura de cache 27,6%.
- Por modelo: opus-5-5 US$ 800.27, sonnet-5-5 US$ 123.47, haiku-5-5 US$ 12.16.
- Por agente: general-purpose US$ 193.74 (20,7% do custo, 2370 chamadas, 77 transcripts), pleno US$ 89.02, etapa US$ 32.81, mecanico US$ 7.86, levantamento US$ 4.22.
- Raciocínio da principal US$ 167.69 (17,9%): `max` em 2597 de 3920 chamadas da principal (66%), US$ 147.76, a 56,9 mUS$ por chamada contra 19,1 do `xhigh`.
- Qualidade: **RETRABALHO 39,2% (56/143)**; negação do usuário 5; falha real (`saida diferente de zero`) 226; negação do ambiente 349 (grep 56, rm 47, sed 44, ? 37, python3 34).
- Sem `DELTA` (sem linha de base), sem `RETRABALHO antes do kit` (sem `.claude/consumo-kit`) e sem `RETRABALHO por executor`: só 98 dos 143 commits citam `T-NNN` (68,5%, abaixo dos 80%). **Esta janela é a partida dos experimentos abaixo.**
- Tabela de preço: conferida em 04/12/2026 (7 dias), sem `PRECOS` nem `SEM PRECO` na saída; nada a mudar.
- Taxa de acerto do cache: principal 97,0%, subagentes 93,5%. TTL de 1 h em 99,9% dos tokens da principal e 0% nos subagentes, que é o que a conta recomenda (principal 1 h, subagentes 5 min).

## O ciclo anterior

Sem parecer anterior: nada a fechar.

## Achado de base

O ambiente local do kit, montado por `manutencao/ligar-no-kit.py`, leva só o `statusLine` e os hooks (`manutencao/ligar-no-kit.py:82`, `return {"statusLine": status, "hooks": hooks}`). Fica de fora o que o `pecas/claude/settings.json` entrega a todo projeto: o `deny` dos embutidos (`:101-104`), o `effortLevel` (`:5`) e o bloco `env` (`:337-339`). A medida acima é, portanto, a de um ambiente sem os limites do kit, e o `general-purpose`, que a regra de `pecas/spec/templates/roteamento.md:52` nega, é o maior gasto dos subagentes.

## Experimento em curso

Nenhum aprovado. Os experimentos 1 e 2 abaixo partem dos valores desta janela.

## Melhorias propostas

### 1. Negar os embutidos no ambiente local do kit (experimento)

- `Evidência:` `AGENTE general-purpose 2370 chamadas US$ 193.74` (20,7% do custo); `CONTEXTO por agente: general-purpose media 127k, 77 transcripts`. Por chamada, US$ 0.082 contra US$ 0.030 do `pleno` (89.02 / 2987).
- `Mudança:` `manutencao/ligar-no-kit.py`, função `configuracao()` (`:69-82`, hoje devolve `{"statusLine", "hooks"}`): devolver também as quatro linhas de `Agent` no `permissions.deny` (`Agent(Explore)`, `Agent(Plan)`, `Agent(general-purpose)` e `Agent(claude)`), lidas de `pecas/claude/settings.json:101-104` e fundidas no `permissions.deny` existente, sem tocar no resto do `permissions` do template. `montar()` guarda o resto só por chave de topo (`manutencao/ligar-no-kit.py:96`, `atual.update(configuracao())`): uma chave `permissions` devolvida apagaria o `permissions` local do dev (allow/ask), e o `--conferir` (`:190-192`) acusaria "difere". Hoje o `.claude/settings.json` local não tem `permissions`. O teste em `tests/ligar-no-kit.test.py` cobre a fusão com um `permissions` local preexistente, a presença das quatro linhas e que `--conferir` as exige.
- `Economia:` US$ 193.74 × (7 ÷ 14) × 1,0 (fração: todo o general-purpose) × 0,315 (redução: queda de 63% no custo por chamada, de US$ 0.082 para US$ 0.030 no `pleno`, descontada pela metade pelo trabalho que renderá mais chamadas) = **~US$ 31 por semana**, teto: parte das chamadas do `general-purpose` já era Sonnet.
- `Risco:` trabalho do `general-purpose` que pedia o modelo da sessão (julgamento amplo, skills embutidas do harness que o disparam) passa a ser negado, ou a ir ao `pleno` com menos folga. Os juízes de 09/12 rodaram em `general-purpose`, modelo sonnet (`docs/plans/091226-qualidade-estrutural/provas/juizes.txt:3`; também `docs/plans/051226-7-os-juizes-do-prumo.md:589` e `:604`); esse trabalho vai a `juiz-forte`/`juiz-medio`, já em `.claude/agents/`, e não ao `pleno` a US$ 0.030. O que mais o `general-purpose` fazia segue sem leitura de transcript.
- `Indicador:` na janela seguinte (100 chamadas ou mais): `RETRABALHO` acima de 45% (partida 39,2%), ou `CUSTO POR ENTREGA` acima de US$ 6.54 apesar do custo menor, ou `negacao do ambiente` por `Agent` acima de 10. Qualquer um manda reverter.
- `Decisão (28/12/2026):` o gatilho de 45% deste item foi substituído pelo de [281226-parecer-de-consumo](281226-parecer-de-consumo.md): o experimento 1 fica, com conferência em 11/01/2027.

### 2. Avisar o `max` ligado há muitas respostas

- `Evidência:` `RACIOCINIO ... max 2597 chamadas, 56.9 mUS$ por chamada, US$ 147.76`, 66% das 3920 chamadas da principal, contra a regra de `pecas/spec/templates/roteamento.md:86` (`max` só para uma sessão de decisão de rumo, com `/effort high` ao fim). O rodapé em vermelho (`pecas/claude/statusline.py:159`) existe e não bastou.
- `Mudança:` `pecas/claude/hooks/aviso-contexto.py`: hoje `linha_cache()` (`:351`) fecha toda resposta com a linha do cache, e `chamadas_principais()` (`:291`) não lê o campo `effort` que o transcript grava (o rodapé o lê em `pecas/claude/statusline.py:97`). Ler o `effort` por chamada principal e, com as últimas 50 chamadas principais todas em `max`, somar uma frase à linha: "Esforço max há N respostas: /effort high se a decisão de rumo acabou." Só avisa; não troca o esforço. Teste com transcript em `max`, em `xhigh` e sem o campo.
- `Economia:` US$ 147.76 × (7 ÷ 14) × 0,25 (fração das chamadas em `max` que passam a `xhigh` com o aviso) × 0,66 (queda de 1 − 19,1 ÷ 56,9) = **~US$ 12 por semana**.
- `Risco:` o dono baixar o esforço numa sessão que pedia `max` e a decisão sair pior. Ruído de aviso a cada resposta em sessão de rumo legítima (por isso o gatilho é a sequência de 50, não a primeira chamada).
- `Indicador:` `RETRABALHO` acima de 45%, ou `max` seguir em mais de 60% das chamadas da principal (o aviso não muda nada: remover).

### 3. Medir o tamanho do resultado do Bash (métrica nova no medidor)

- `Evidência:` `resultado:Bash 342M 50.2%` do contexto, `principal 157M 23.0%`; `Bash por cabeca: sed 119M 17.5% | grep 58M | python3 52M | cat 45M`. O limite do template está em `pecas/claude/settings.json:339` (`BASH_MAX_OUTPUT_LENGTH` = 15000), mas não valia na janela medida: o `env` do template não chega ao `.claude/settings.json` local (só `statusLine` e `hooks`) e `~/.claude/settings.json` não tem `env`, então o Bash rodou no limite padrão do Claude Code.
- `Mudança:` `pecas/claude/medir-consumo.py`, bloco `O QUE OCUPA O CONTEXTO`: uma linha `Bash por tamanho` com o número de resultados e a parcela de `resultado:Bash` acima de 15000 caracteres e de 5000, por agente. Sem ler conteúdo, só o tamanho. A métrica corta por 15000 e por 5000 e também diz qual teto estava ativo na janela, para que o número não seja lido como se o 15000 valesse. Hoje a linha não existe.
- `Economia:` não estimável hoje: o teto é todo o `resultado:Bash` da principal, 157M × US$ 0,156 por M (leitura de cache: US$ 258 ÷ 1650M) × (7 ÷ 14) = US$ 12 por semana, e a fração acima do limite é justamente o que a métrica mede. Entra pelo número de evidência, e a economia real vem no parecer seguinte.
- `Risco:` nenhum na qualidade: é instrumento.
- `Indicador:` o teste do medidor cobre a linha; sem risco de qualidade a medir.

## Recusadas

- **`CLAUDE_CODE_AUTO_COMPACT_WINDOW=200000` no ambiente local do kit** (`env` do template, `pecas/claude/settings.json:338`): economia bruta de ~US$ 19 por semana (leitura de cache da principal ≈ US$ 258 × 59% ≈ US$ 152 por 14 dias, cortada em ~25%), antes da regravação que a compactação paga, e perda de contexto numa fase longa (principal com 122 chamadas por transcript) com `RETRABALHO` já em 39,2% e sem base para ver piora. O remédio é o `/clear` entre tarefas e a etapa em transcript novo.
- **Baixar o `max` para `xhigh` como padrão do ambiente:** economia de ~US$ 49 por semana, mas é alavanca de juízo com `RETRABALHO` em 39,2% e sem `por executor` para separar a causa; o `roteamento.md:86` manda devolver o `xhigh` quando o retrabalho o explica, não o contrário. O aviso da proposta 2 já cobre o caso sem decidir pelo dono.
- **Apertar o `aviso-lote`** (`pecas/claude/hooks/aviso-lote.py`, `SEQUENCIA = 3`): `LOTE` 82,5% das respostas com uma ferramenta, meta violada, mas o próprio hook registra 92,5% e depois 96,3% de respostas com uma ferramenta antes de existir (`:4-5`), e hoje 82,5%; mais pressão arrisca juntar chamada dependente, e o que se economiza (uma chamada por par fundido, ~US$ 0.04) não tem número de quantos pares são independentes.
- **TTL:** nada a mudar. A principal já está em 1 h em 99,9% dos tokens (a pausa que custa, US$ 93.09, passou de 60 min: 475, 293, 194 min) e os subagentes em 5 min, como a conta recomenda.

## Em espera (volta no parecer seguinte, com a medida da janela nova)

- **Negação do ambiente** (349; grep 56, rm 47, sed 44): a correção `git grep -n` nos executores chegou em 09/12 (`a79ee04`, `ec56e67`), dentro da janela; medir de novo antes de propor. O `rm` é a `safety-net` fazendo o que deve.
- **Regravação `desconhecida`** US$ 34.44 (29 chamadas, 3,7%): abaixo do limiar de proposta; cada caso está em `REGRAVACOES inteiras`. Se passar de 5%, a proposta é uma métrica que classifique a mudança de prefixo.
- **Linha `RETRABALHO por executor` cega** (68,5% dos commits citam `T-NNN`): a regra do commit já está em `pecas/spec/SKILL.md:143`; os 45 sem o id são em sua maioria correções de trava fora de grafo. Sem ela, o experimento 1 se guia pelo `RETRABALHO` total.

## Linha de base

Não gravar agora: não há correção aprovada que tenha chegado, e a regra da skill é gravar só depois dela, com 100 chamadas ou mais na janela. Se o dono aprovar o experimento 1, gravar a base depois que ele chegar, e não antes: esta janela é a partida registrada neste parecer.

Decisão do dono (14/12/2026): aprovadas as três. A linha de base se grava depois que a melhoria 1 chegar pela atualização, com 100 chamadas ou mais na janela, nunca antes.

## Limites deste parecer

Conferido por 1 juiz de direção (juiz-forte, 11/12–14/12/2026); nenhum transcript foi lido, por regra da skill: o que o `general-purpose` fez nos 77 transcripts não se sabe, e é o maior risco da melhoria 1.

## Conferência

- Painel: acima do painel, pedido do dono (Opus ou degrau forte): direção, com conferência das citações
- direção · juiz-forte · 0 BLOQUEIA, 5 CORRIGE, 1 NOTA · não fecha antes das correções
- Aceitos: os 5 CORRIGE e a NOTA, corrigidos acima (conta da melhoria 1, citações da melhoria 2, teto ativo da melhoria 3, risco do general-purpose, fusão do `permissions`; o aviso-lote).
- Rebatidos: nenhum.
- Ao dono: os números 1, 2 e 3 a aprovar; a economia da melhoria 1 caiu de ~US$ 48 para ~US$ 31 por semana.
