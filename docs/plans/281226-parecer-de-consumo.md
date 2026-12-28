# Parecer de consumo de 28/12/2026

> 28/12/2026 · kit `prumo` · parecer · status: proposto; as melhorias esperam a decisão do dono, pelo número · devs: 1 ·
> Janela de 17 dias (11/12 a 28/12/2026), pela skill `consumo`; o git vai até `524190f`. Parecer anterior: [111226-parecer-de-consumo](111226-parecer-de-consumo.md). Nada foi aplicado. Nenhum transcript foi lido à mão.

## Números

Commit repetido é o que tem a mesma data de autor e o mesmo assunto, com SHA diferente. "Sem os repetidos" conta só a primeira cópia, a de data de commit mais antiga.

- **CUSTO POR ENTREGA US$ 4.28** (US$ 1492.07 / 349 commits); sem os repetidos, **US$ 5.92** (252). A partida era 6.54, e isso não prova economia: cada `fix` conta como entrega. Por `feat` ou `refactor`, sobe de US$ 11,14 (935.90 / 84) para ~US$ 13,7 (1492.07 / 109).
- 22411 chamadas, US$ 0.067 cada, 72% em subagente; contexto médio 127k, 21% acima de 200k. Cache: principal 97,0%, subagentes 92,2%. Sem linha `DELTA` (não há linha de base).
- **RETRABALHO 59,0% (206/349); sem os repetidos, 55,6% (140/252); partida 39,2%.** Negação do usuário 12 (antes 5); falha real 324, ou 1,4% das chamadas (antes 1,7%); negação do ambiente 758, ou 3,4% (antes 2,6%).
- Por período, sem os repetidos: de 11 a 14/12, 22,9%; de 15 a 21/12, 35,4% (23/65); de 22 a 28/12, 71,7% (109/152; no git são 249 commits).
- Tabela de preço: conferida em 22/12, sem `PRECOS` nem `SEM PRECO`; nada a mudar. O OpenCode não teve chamada na janela.

## O alerta de qualidade

O retrabalho subiu de 39,2% para 55,6% sem os repetidos, e **o gatilho do experimento 1 (acima de 45%) disparou**. A causa não está provada:

- De 15 a 21/12, já com o experimento, ficou em 35,4%. O salto é de 22 a 28/12.
- De 22 a 28/12, 47 dos 111 `fix` são o segundo (ou mais) da mesma tarefa de plano; de 27/11 a 10/12 era 1 em 59. É retrabalho: a tarefa precisou voltar.
- Na mesma semana entraram os modelos 5.6 e o `max` foi a 93% da principal (últimos 6 dias). É coincidência de datas.

## O ciclo anterior

| Correção ou experimento | Chegou | Efeito | Conclusão |
|---|---|---|---|
| 1. Negar os embutidos no kit (`057c000`) | sim, em 14/12: as 4 regras estão no `.claude/settings.json` local | desde 14/12, `general-purpose` sem chamada; negação por `Agent` no máximo 7 (limite 10); retrabalho acima de 45% | **manter**: a causa que o experimento mexe ficou constante. Não houve `general-purpose` nem na semana de 35% nem na de 72%, então ele não explica o salto. Pede gatilho novo (abaixo) |
| 2. Aviso do `max` (`10df64b`) | sim: os ganchos locais chamam a fonte | o aviso saiu 417 vezes e o `max` seguiu subindo: 66% das chamadas da principal na janela, 93% nos últimos 6 dias | **reverter** (melhoria 2) |
| 3. Linha `Bash por tamanho` (`46171ff`) | sim | principal 1% acima de 15000 caracteres, `pleno` 6%, `juiz-forte` 15% | **manter** |

A contagem de 417 é do juiz deste parecer; não foi refeita, porque a skill não deixa ler transcript.

As cópias locais dos agentes estão atrasadas: `python3 manutencao/ligar-no-kit.py --conferir` dá 5 `FALHA` em `.claude/agents/`. Rodar `python3 manutencao/ligar-no-kit.py` resolve; é passo do dono nesta máquina.

## Experimento em curso

O experimento 1 fica, por decisão do dono em 28/12/2026. O gatilho de 45% já disparou e foi substituído pelo gatilho novo, a conferir em 11/01/2027:

- **Janela:** 14 dias, de 29/12/2026 a 11/01/2027, com 100 chamadas ou mais.
- **Reverter se:** `RETRABALHO` sem os repetidos acima de 55% (o desta janela), ou negação por `Agent` acima de 10.
- **Limite:** o retrabalho não isola o experimento; um número alto pede olhar a causa antes de reverter.

## Melhorias propostas

### 1. Medidor: tirar os commits repetidos e mostrar o `fix` repetido na mesma tarefa

- `Evidência:` `RETRABALHO 59.0% (206/349)` e `CUSTO POR ENTREGA US$ 4.28`; sem os repetidos, 55,6% (140/252) e US$ 5.92. De 22 a 28/12: 249 commits no git, 152 sem os repetidos.
- `Mudança:` `pecas/claude/medir-consumo.py`, `historico()` (`:880-913`), que hoje conta todo commit de `git log --no-merges`: entre os commits com a mesma data de autor (`%aI`) e o mesmo assunto, contar só o de data de commit (`%cI`) mais antiga, nas entregas, no retrabalho e na janela. Na saída da qualidade, uma linha nova: quantos `fix` da janela são o segundo ou mais da mesma tarefa citada no assunto (hoje não existe). O assunto cita a tarefa como `T-NNN` ou `E<n>` junto do plano; esse reconhecimento é novo e não altera o `TAREFA` de `medir-consumo.py:153`, que o mapa e o grafo usam. Só com `T-NNN` sairiam 23 dos 111 `fix`, e não 47. Teste em `pecas/claude/medir-consumo.test.py` e a linha do `RETRABALHO` na skill `consumo`.
- `Economia:` nenhuma direta; é instrumento. Sem ele, o próximo parecer decide reversão com número inflado.
- `Risco:` juntar dois commits diferentes com assunto e segundo iguais, o que é raro. A série de 27/11 a 10/12 não muda (39,2% com e sem).
- `Indicador:` o teste do medidor, com histórico que tem cópia e histórico que não tem.

### 2. Remover o aviso do `max`

- `Evidência:` o aviso saiu 417 vezes (contagem do juiz) e o `max` seguiu subindo; `max 4141 chamadas` de 6265 (66%), e o critério de reversão era seguir acima de 60%.
- `Mudança:` `pecas/claude/hooks/aviso-contexto.py`: `MAX_SEGUIDAS` (`:438`), `frase_max()` (`:441-462`), a chamada dela (`:589-595`) e a leitura do `effort` (`:376`, e a menção em `:361`), que só essa frase usa. Saem também os casos em `aviso-contexto.test.py` e a frase na `docs/DOCUMENTACAO.md`.
- `Economia:` nenhuma em US$; tira peça sem efeito.
- `Risco:` nenhum medido. O vermelho do rodapé (`pecas/claude/statusline.py:159`) continua.
- `Indicador:` testes do `aviso-contexto` verdes sem os casos do `max`.

## Recusadas

- **Cache de 1 h para `etapa` e `condutor`:** a D4 de [221226-2-a-espera-sem-regravar](221226-2-a-espera-sem-regravar.md) diz que nenhum agente do kit ganha 1 hora por padrão, e a mudança no cabeçalho iria a todos os projetos. O ganho daqui depende do portão, já medido lá em 279 a 352 s. A `etapa` pouparia ~US$ 32 em 17 dias; sem as pausas de até 7 min, ~US$ 15; sem as de até 10 min, zero ou prejuízo (até -4,7). O `condutor` segue em ~US$ 3,5 por semana. A faixa para os dois é de ~US$ 1 a 17 por semana.
- **Automatizar ou baixar o esforço:** esforço e modelo são escolha do dono. O número, para ele decidir à mão: `max` custa 34,5 mUS$ por chamada contra 5,1 do `high` (janela de 13 dias). Metade do `max` em `high` valeria até ~US$ 32 por semana, e o teto é generoso, porque as chamadas em `max` são as difíceis. Com o retrabalho alto, não recomendo mexer nas sessões de desenho.
- **`BASH_MAX_OUTPUT_LENGTH` = 15000 no ambiente local do kit** (o modelo já traz; o local não): quem mais passa do teto é o `juiz-forte` (15%, 21% nos últimos 6 dias). Cortar a leitura do juiz com o retrabalho em alta não vale um ganho pequeno e não medido. Volta quando o retrabalho cair.
- **`CLAUDE_CODE_AUTO_COMPACT_WINDOW` = 200000:** o motivo de 11/12 vale mais agora, com o retrabalho maior.
- **Aviso novo para `sed` e `cat` na principal** (30% do contexto pelas duas cabeças, somando todos os agentes): o `aviso-leitura` já cobre o resultado acima de 8000; sem número que mostre o ganho de mais um aviso.
- **Negação do ambiente** (758): o plano 271226, em execução, ataca o bloqueio à toa. Medir depois da 1.11.0.
- **Regravação `desconhecida`** (2,0%, antes 3,7%): abaixo de 5%, encerrada.
- **`RETRABALHO por executor`:** o kit não tem grafo em `spec/features/`, então a linha não sai aqui. A melhoria 1 cobre o que dá.
- **Lote:** 68,4% na janela e 56,8% nos últimos 6 dias, já na meta.
- **Mudar o degrau do `pleno` ou do `juiz-forte`:** são a parte do trabalho que protege a qualidade, e não há estudo de prompts.

## Linha de base

Ainda não há, e a condição da skill já vale (correção chegada e mais de 100 chamadas). Recomendo gravar **depois da melhoria 1**, para a base não guardar o custo por entrega inflado. Aqui o comando é `python3 pecas/claude/medir-consumo.py --dias <n> --gravar-baseline`; gravar é decisão do dono.

## Conferência

- 1 juiz · veredito: não fecha · 7 achados, todos aceitos e corrigidos acima (D4 no cache, custo por entrega, a comparação dos `fix` sem plano retirada, um só critério de cópia, o motivo do "manter" e o gatilho novo, o segundo `fix` como retrabalho, a prova e o alcance da remoção do aviso).
- Não refeito aqui: a contagem de 417. As pausas da `etapa` foram recontadas pelas funções do medidor e dão a mesma ordem (32,2, 16,4 e -0,3 em 17 dias).
- Juiz de fechamento rodou em 28/12/2026: os 6 achados anteriores estão resolvidos. O veredito não fechou só por esta frase, aplicada depois.
