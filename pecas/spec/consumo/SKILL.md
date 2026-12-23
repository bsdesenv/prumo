---
name: consumo
description: "Parecer de consumo do ambiente de IA: mantém a tabela de preço pela página do provedor, mede pelo medir-consumo.py, julga a economia contra a qualidade e propõe até cinco correções ao kit, para aprovar. Usar quando o aviso-consumo lançar a análise ou a conferência de preço, ou quando o usuário pedir análise de consumo, de custo ou de tokens. Fora a tabela, não aplica nada."
---

# Parecer de consumo

A regra é esta: **economia que piora a qualidade não é economia.** Erro e retrabalho são chamadas
pagas duas vezes, e o custo deles não aparece na métrica que caiu. Quem roda esta skill é o
`pleno`, lançado pelo `aviso-consumo` ou a pedido. O que sai daqui é proposta, e nada muda no
ambiente sem aprovação. A exceção é a tabela de preço (seção 0): ela é dado do projeto, e mantê-la
é trabalho do agente, nunca do usuário.

**O parecer mede o projeto; a correção é do kit.** Toda peça do ambiente vem do prumo, que
instala e atualiza o ambiente de cada projeto, então gasto achado aqui é defeito de peça do kit.
Aprovada, a correção vira plano no `docs/plans/` do kit, e a atualização pela skill `ambiente-ia`
a leva a todos os projetos. Corrigir a cópia instalada não serve: a próxima atualização a apaga, e
os outros projetos nunca a recebem.

Os indicadores de qualidade, os únicos que vetam economia, são a negação do usuário e a falha real
(`saida diferente de zero`) da linha `ERROS`, o `RETRABALHO` e o `CUSTO POR ENTREGA`. A negação do
ambiente é atrito com a trava, não defeito de entrega.

## 0. A tabela de preço

Só com o Claude Code no projeto. O OpenCode grava o próprio custo: num projeto só com ele, pule para a seção 1. O `.claude/precos.json` dá o preço que o medidor e o rodapé usam. Ele envelhece: o provedor muda
preço e lança modelo. Este passo vem antes de medir, e é o único que o `aviso-consumo` lança
sozinho, quando a tabela falta, passou de 30 dias do `conferido_em` ou não tem um modelo em uso. Na
saída do medidor, os sinais são as linhas `PRECOS` e `SEM PRECO` e o `custo nao comparavel`.

1. Os modelos: os da linha `SEM PRECO`, os que já estão na tabela e os do bloco `modelos` do
   `spec/_fontes/kit.json`. Um alias (`sonnet`, `opus`) vale pelo ID que o transcript grava, o
   mesmo da linha `MODELO` do medidor.
2. O preço de cada um, na página de preços do provedor (o campo `fonte`; sem ele, a página oficial),
   lida com `WebFetch`. Em US$ por milhão de tokens, pelo ID sem a data e sem o `[1m]`:
   `{"fonte": "<url>", "conferido_em": "<hoje>", "gravacao": {"5m": 1.25, "1h": 2.0}, "modelos":
   {"<id>": {"entrada": 0, "saida": 0, "leitura": 0}}}`. Quando a página tem faixa por tamanho de
   prompt, use `"acima_de": <tokens>` e um bloco `"acima"` com o mesmo formato. Os multiplicadores de
   `gravacao` vêm da mesma página.
3. Grave com o `conferido_em` de hoje, mesmo que nada tenha mudado: a data diz que a tabela foi
   conferida. Modelo que a página não traz fica de fora, e a resposta diz qual é.
4. Confira com `python3 .claude/medir-consumo.py --dias 1`: sem `PRECOS` e sem `SEM PRECO`, salvo o
   modelo do item 3.
5. Resposta: uma linha com o que mudou (modelo novo, preço que mudou, ou "em dia").

## 1. Entrada: só o agregado

1. O último parecer de consumo é a linha mais recente com "Parecer de consumo" no índice
   `docs/plans/README.md`, achada com `grep`. A janela começa na data dele. Sem parecer anterior, a
   janela começa na data da linha de base (`.claude/consumo-baseline.json`, campo `data`), com no
   máximo 14 dias.
2. Medir: `python3 .claude/medir-consumo.py --dias <dias da janela>`. A saída já traz a linha
   `DELTA` contra a base. Nunca usar `--gravar-baseline`: gravar a base é decisão do usuário (seção 5).
3. **Nunca ler transcript cru** (`~/.claude/projects/**/*.jsonl`, o banco do OpenCode) nem o
   conteúdo das sessões. Ele custa contexto e pode trazer dado pessoal que as sessões leram. Quando
   falta um número para decidir, a melhoria proposta é uma métrica nova no medidor.
4. Abaixo de 100 chamadas na janela, a amostra é pequena. O parecer registra os números, não propõe
   nada e diz quando medir de novo.
5. **Custo sem preço não é número.** O modelo da linha `SEM PRECO` entra com custo zero, então
   todo custo da janela sai por baixo, e o `DELTA` troca as métricas de custo por `custo nao
   comparavel`. Com `PRECOS`, `SEM PRECO` ou `custo nao comparavel` na saída, faça a seção 0 e meça
   de novo. O modelo que a página não trouxe segue sem preço: enquanto houver `SEM PRECO`, nenhuma
   melhoria usa custo como `Evidência:` nem estima `Economia:` em US$. Com `linha de base gravada
   sem preco`, o custo fica fora do `DELTA` até a próxima regravação, no ciclo da seção 5; isso não
   gera erro e não é motivo para regravar.

## 2. Fechar o ciclo anterior

O ciclo anterior é toda correção de consumo que chegou pela atualização desde o parecer anterior,
nascida no parecer deste projeto ou no de outro, o experimento que o parecer anterior deixou em
curso, com a partida e o valor de reversão dele, e toda melhoria dele que o usuário não aprovou nem
recusou. Sem parecer anterior, não há ciclo a fechar.

1. O que o kit corrigiu: com o kit achado por

   ```bash
   K=${PRUMO:-$(d=$PWD; while [ "$d" != / ]; do d=$(dirname "$d"); for n in prumo .prumo; do [ -f "$d/$n/COMO-REPLICAR.md" ] && echo "$d/$n" && exit; done; done)}
   [ -n "$K" ] || { echo "kit não achado: clone o prumo na raiz da pasta dos projetos, ou export PRUMO=<caminho do kit>"; exit 1; }
   ```

   o `git -C "$K" log --since=<data do parecer anterior> --format='%h %ad %s' --date=short` nas peças
   de consumo (`pecas/claude/medir-consumo.py`, `pecas/claude/statusline.py`, `pecas/claude/hooks/aviso-*.py`,
   `pecas/claude/settings.json`, `pecas/claude/agents/`, `pecas/spec/consumo/`, `pecas/spec/templates/operacao-barata.md`,
   `pecas/spec/templates/roteamento.md`). Sem acesso ao kit, a lista que a atualização deixou em
   `.claude/consumo-correcoes.txt`.
2. Chegou? Na peça copiada, é a cópia do projeto igual à do kit (`cmp`); no texto de instância
   (`CLAUDE.md`, `spec/`), é o trecho novo presente nele. Não é o `git log` da cópia. Cópia
   diferente da peça é achado do parecer: edição à mão ou atualização incompleta. No
   `.claude/settings.json`, não compare com o do kit a olho: as linhas `.claude/settings.json` do
   diagnóstico (`python3 "$K/atualizar.py"`, ou `npx @bsdesenv/prumo atualizar` pela porta npm, sem `--aplicar`, que não escreve) dizem o hook sem
   fiação, a trava sem a forma que barra e o `allow` que falta. Sem linha, nada falta.
3. Que efeito teve? A métrica do `Indicador:` no plano do kit que a aplicou, e os indicadores de
   qualidade.
4. Conclua: **manter**, **reverter** (economizou e piorou a qualidade) ou **ajustar**. Reverter e
   ajustar voltam ao kit como correção nova, na seção 4.

5. Melhoria sem decisão (o parecer anterior ainda `proposto`) ou em espera nunca fica como
   "continua aberta": volta em "Melhorias propostas", com a medida desta janela, ou vai para
   "Recusadas", com o motivo. Vale também com amostra pequena, com a medida do parecer onde nasceu.
   Como cada parecer carrega as do anterior, basta ler o último para não perder nenhuma.

Correção que piorou a qualidade é a primeira linha do parecer novo, antes de qualquer proposta.

## 3. Onde procurar, pela métrica

| A saída mostra | Alavanca no ambiente |
|---|---|
| `PREAMBULO` alto ou crescendo | O tamanho do `CLAUDE.md`, as descrições de skill e de agente, as ferramentas de MCP (no Claude Code, `python3 .claude/medir-mcp.py`) |
| Contexto médio alto, muitas chamadas no amarelo do rodapé | A disciplina do `/clear`, a janela de autocompact no `settings.json`, as leituras grandes na sessão principal |
| `GRAVACAO`: compactação alta | O `/clear` no fim da tarefa (regra 2 da "Operação barata") e as faixas do rodapé, que avisam antes dela |
| `GRAVACAO`: regravação por pausa alta | O custo da pausa e a linha do cache (até que horas ele vale, e o que custa reler) no aviso de fim de resposta do `aviso-contexto`, e o `/clear` antes de parar |
| `TAXA DE ACERTO` da principal abaixo de 90% (o `ALERTA` da linha, só com 100 chamadas ou mais) | Ler `REGRAVACOES inteiras`, que lista cada regravação com a causa e a prova: `pausa` (intervalo acima do TTL vigente; vence a troca de modelo ou de versão que veio junto), `troca de modelo` (o cache é por modelo: `opusplan`, `/model` no meio da sessão), `troca de versao` (atualização do Claude Code no meio da sessão), `compactacao` e `desconhecida`. Só a principal tem piso: o subagente abre transcript novo e a taxa dele é informativa. Muita `desconhecida` é achado: prefixo que muda entre chamadas (MCP que entra ou sai, `CLAUDE.md` editado, ferramenta nova) |
| `TTL recomendado` (uma linha da principal e uma por tipo de subagente com 100 turnos ou mais) | A recomendação é conta, não ordem. `1 h` vale quando há uma pausa de 5 a 60 min a cada 1,6 × C ÷ n turnos (a linha traz C, n e o limite). Só vira proposta se diferir do que está em uso: na principal, o `TTL de 1 h em X% dos tokens`, com `promptCacheTtl` no `settings.json`; no tipo, o `em uso:` da própria linha, com `experimental:` e `cacheTtl` no cabeçalho daquele agente (Claude Code 2.1.248 ou mais novo; agente embutido não tem arquivo e fica de fora), nunca o `subagentPromptCacheTtl`, que vence o cabeçalho e vale para todos. Antes de propor 1 h, veja de onde vem a espera: teste ou portão acima de 5 minutos se encurta primeiro, porque sem ela 1 h só custa mais. Como experimento, com `pct_1h_*` e `acerto_*` de indicador |
| `GRAVACAO`: início alto | Sessão nova demais para pouco trabalho, preâmbulo que muda entre chamadas |
| `RACIOCINIO` alto | O esforço da sessão principal contra a regra do `spec/roteamento.md`: o `effortLevel` do projeto, o `modelSettings` da máquina e o `max` ligado à mão com `/effort max`, que o rodapé mostra em vermelho |
| `O QUE OCUPA O CONTEXTO`, pelo agente e pela cabeça do Bash | A leitura grande no agente que domina (o `aviso-leitura` e a delegação ao `levantamento` na principal), o `\| head` e o `BASH_MAX_OUTPUT_LENGTH` na cabeça que domina. As sublinhas `resultado:Bash por agente` e `resultado:Read por agente` dizem se o resultado pesa na principal ou no subagente. A linha `Bash por tamanho` conta, por agente, os resultados acima de 15000 e de 5000 caracteres e diz o teto do dia da medição, a alavanca do `BASH_MAX_OUTPUT_LENGTH`: `teto configurado no dia da medicao` (lido do ambiente ou dos settings, com a origem) ou `teto padrao do Claude Code, nenhum configurado` (30000). Os 15000 e 5000 são só os limites da contagem, não o teto; o template do kit traz 15000, e o settings local pode não ter. Proponha o teto só com a parcela medida acima dele, e confira o `BASH_MAX_OUTPUT_LENGTH` do projeto antes |
| `CONTEXTO por agente` (média, p90, transcripts e chamadas por transcript) | Agente com média ou p90 alto e muitas chamadas por transcript: tarefa longa demais para um transcript só, ou leitura grande que ficou no contexto. Transcript demais com poucas chamadas: preâmbulo pago sem trabalho. As chamadas dos agentes somam as da janela |
| `LOTE` acima da meta, pelo agente que a fura | Chamadas independentes que saem uma por resposta: o texto da "Operação barata" e o `aviso-lote` |
| Delegação abaixo da meta, ou `AGENTE <tipo>` ausente | A tabela "Quem executa" do `spec/roteamento.md`, as descrições dos agentes, o degrau que nunca aparece |
| `AGENTE pleno` com quase todo o gasto dos subagentes | Sozinho, não é roteamento errado: a tarefa de decisão é longa e cara por chamada. Leia em `CONTEXTO por agente` quantas tarefas (transcripts) cada degrau recebeu e quantas chamadas cada uma levou. Mudança de degrau só sai de um estudo com amostra de prompts do `pleno`, que separa a decisão real (a escolha que o prompt deixa aberta) do ritual (repete a tarefa, ou o prompt já fixa a resposta), como o plano 011226-5 do prumo. O parecer não lê transcript: ele propõe o estudo, não a mudança |
| `SAIDA` alta, pelo agente | Prompt que leva código pronto, resposta que explica o que fez, plano acima de ~10 KB |
| `ERROS`: negação do ambiente concentrada num subcomando | O comando certo em `spec/convencoes.md`, ou a regra de `deny` ou do `safety-net` que barra o caminho certo |
| `ERROS`: falha real (`saida diferente de zero`) concentrada numa cabeça | Comando errado documentado, ferramenta ausente no ambiente |
| `falha real por ferramenta` concentrada em `Artifact` ou `evaluate_script` | Falha que não depende do esforço de raciocínio (conflito de publicação, script de página): sai do gatilho de qualidade de experimento de esforço, e o remédio é o roteiro da ferramenta, ou a tela no `navegador` |
| `RETRABALHO` ou `CUSTO POR ENTREGA` subindo, ou `RETRABALHO antes do kit` abaixo do atual | Tarefa no degrau baixo demais (`mecanico` com decisão sobrando), `verifica:` fraco no grafo, revisão pulada em tarefa de 3 ou 4 fases. A linha `antes do kit` é o retrabalho da janela de mesmo tamanho que termina no commit de `.claude/consumo-kit` (ou de `--kit`): sem ela, o retrabalho de depois não diz se a delegação piorou a qualidade A linha `RETRABALHO por executor` diz se o degrau barato volta mais que os outros: é ela, e não o retrabalho total, que veta descer trabalho ao `mecanico`, com o n de cada executor à vista. Entregas com tarefa citada abaixo de 80% deixam a linha cega: a proposta é a regra do commit da skill `spec` (o `T-NNN` na mensagem) |
| O `aviso-consumo` disparou à toa, ou não disparou numa piora | Os `LIMIARES` de `pecas/claude/hooks/aviso-consumo.py`, sem calibração desde que nasceram |

## 4. Propor até cinco melhorias

Ordene pela economia estimada, salvo uma exceção: **se um indicador de qualidade piorou, a primeira
melhoria trata dele**, mesmo que economize menos. Cada melhoria leva os cinco campos, nesta ordem:

- `Evidência:` o número do medidor que a justifica, com a linha de onde saiu.
- `Mudança:` a peça do kit e o que muda nela, concreto o bastante para virar tarefa de `mecanico`,
  com o valor atual e o `arquivo:linha` de onde ele saiu. O valor se lê na cópia do projeto, que a
  atualização mantém igual à peça: a de `.claude/<arquivo>` é `pecas/claude/<arquivo>`; a de skill ou de
  texto de instância (`CLAUDE.md`, `spec/`) é a skill ou o template de onde ele veio. Sem o valor
  atual, a melhoria não entra: propor o que já está feito é o erro mais barato de evitar.
- `Economia:` a estimativa em US$ por semana, calculada assim: custo da janela × (7 ÷ dias da janela)
  × fração do custo que a mudança atinge × redução esperada. Escreva a conta.
- `Risco:` o que pode piorar na qualidade.
- `Indicador:` a métrica do medidor que mostra se piorou, e o valor que manda reverter.

Alavanca de juízo (esforço, modelo, degrau do executor) só entra como experimento: uma janela de
100 chamadas, um indicador de qualidade no `Indicador:` e a reversão decidida no parecer seguinte.

Uma candidata que economiza e piora a qualidade não entra entre as propostas. Ela vai para a seção
"Recusadas", com o motivo em uma linha. Melhoria sem número no campo `Evidência:` também não entra.

A tabela de preço não é melhoria nem proposta: o parecer a atualiza (seção 0) e diz numa linha
dos Números o que mudou nela.

## 5. Linha de base

Diga se é hora de regravar a base (`python3 .claude/medir-consumo.py --dias <n> --gravar-baseline`).
A resposta é sim só quando uma correção aprovada chegou pela atualização e a janela depois dela tem
100 chamadas ou mais. Fora disso, a base fica onde está: regravar a base a cada parecer apaga a
deriva que ela existe para mostrar.

## 6. Saída

1. Grave o parecer onde e como as convenções do projeto mandam para parecer, no
   `spec/convencoes-processo.md` ou, onde ele não existe, no `spec/convencoes.md`: nome
   `<data>-parecer-de-consumo.md` e a linha no índice, cujo título começa com "Parecer de consumo".
   O parecer é medição do projeto e fica nele. Estrutura:
   - **Números:** o `CUSTO POR ENTREGA` primeiro, depois a janela, as chamadas, o custo, a linha
     `DELTA`, os indicadores de qualidade e o que mudou na tabela de preço, em até 10 linhas;
   - **O ciclo anterior:** tabela com correção ou experimento, chegou, efeito e conclusão;
   - **Experimento em curso**, se um foi aprovado: o que mudou e desde quando, a janela, a partida e
     o valor que manda reverter;
   - **Melhorias propostas:** cada uma com os cinco campos, endereçada à peça do kit;
   - **Recusadas**;
   - **Linha de base**.
2. Não edite nenhum arquivo do ambiente e não commite. Aplicar é outro passo, depois da aprovação:
   plano no `docs/plans/` do kit, executado de uma sessão de projeto com o kit acrescentado por
   `/add-dir`, e a atualização em cada projeto. Quem recebe a decisão do usuário a grava no parecer
   e na linha dele no índice: status `decidido`, com cada melhoria aprovada, recusada (com o motivo)
   ou em espera.
3. Devolva até três linhas: a melhoria mais valiosa com a economia, o alerta de qualidade se houver,
   e o caminho do parecer com a pergunta de quais melhorias aprovar, pelo número.
