# Consumo: as três melhorias aprovadas no parecer de 11/12/2026

> 14/12/2026 · kit `prumo` · arquivo vivo · status: aprovado · devs: 1 ·
> Executa as melhorias 1, 2 e 3 do `docs/plans/111226-parecer-de-consumo.md`, aprovadas pelo dono em 14/12/2026. Os critérios e os indicadores de reversão são os do parecer, copiados aqui; a conferência do juiz está na seção "Conferência" do parecer.
> Linha de base: não se grava neste plano. Ela se grava depois que a melhoria 1 chega ao projeto pela atualização, com 100 chamadas ou mais na janela (`pecas/spec/consumo/SKILL.md`, seção 5).

pode sair: não — as três tarefas estão pendentes e o portão ainda não rodou.

## Contexto

O parecer de 11/12/2026 mediu a janela de 27/11 a 11/12/2026: custo por entrega US$ 6.54 e `RETRABALHO` em 39,2%. Três números pedem ação sem piorar a qualidade:

- o `general-purpose` gastou US$ 193.74 (20,7% do custo) em 2370 chamadas, a US$ 0.082 por chamada, contra US$ 0.030 do `pleno`;
- o `max` esteve em 2597 de 3920 chamadas da principal (66%), US$ 147.76, a 56,9 mUS$ por chamada contra 19,1 do `xhigh`, contra a regra de `pecas/spec/templates/roteamento.md:86`;
- o `resultado:Bash` ocupou 50,2% do contexto. O teto de 15000 do template não valeu na janela, porque o `env` do template não chega ao `.claude/settings.json` local.

Economia estimada: melhoria 1, ~US$ 31 por semana; melhoria 2, ~US$ 12 por semana; melhoria 3 não tem economia ainda, é instrumento.

## Fora de escopo

- As recusadas e em espera do parecer: `CLAUDE_CODE_AUTO_COMPACT_WINDOW`, `max` como padrão em `xhigh`, `aviso-lote`, TTL, negação do ambiente, regravação `desconhecida` e a linha `RETRABALHO por executor`. Nenhuma entra aqui.
- Trocar o esforço ou o modelo: o aviso da melhoria 2 só avisa.
- Gravar a linha de base agora.
- Commit: este plano não commita; o dono decide quando.

## Decisões

- Aprovadas pelo dono em 14/12/2026: as melhorias 1, 2 e 3 do parecer. Nenhuma recusada, nenhuma em espera.
- As três tarefas são independentes (arquivos disjuntos, sem contrato comum): rodam juntas na etapa 1.
- As decisões que sobram para o executor estão em `decidir:` de T-1923 e T-1924, no `pleno`.

## Histórias

### US-2001 — Negar os agentes embutidos no ambiente local do kit

Como `mantenedor do kit`, quero que o ambiente local negue os agentes embutidos do harness, para que o trabalho amplo vá ao `pleno` ou aos juízes, com custo menor por chamada.

#### AC-1922 — O deny chega ao settings local sem apagar o `permissions` do dev

- **Dado** um `.claude/settings.json` local com `permissions.allow`, `permissions.ask` e `permissions.deny` com outra regra
- **Quando** o `manutencao/ligar-no-kit.py` monta o arquivo
- **Então** o `permissions.deny` traz `Agent(Explore)`, `Agent(Plan)`, `Agent(general-purpose)` e `Agent(claude)`, sem repetir nenhuma
- **E** a regra de deny que já existia, o `allow` e o `ask` ficam como estavam
- **E** as outras chaves de `permissions` (`defaultMode`, `additionalDirectories` e quaisquer outras) ficam como estavam
- **E** se `permissions` não é dict ou `deny` não é lista, o arquivo local fica intacto, a montagem avisa na saída e o `--conferir` acusa `difere`; nunca sobrescreve

Verificação:
1. `python3 tests/ligar-no-kit.test.py` (o caso de fusão com `permissions` preexistente: as quatro regras sem repetir, e o allow, o ask e a regra antiga do deny intactos)
2. `python3 tests/ligar-no-kit.test.py` (o caso de `--conferir` sem uma das quatro regras, que falha)
3. `python3 tests/ligar-no-kit.test.py` (o caso de `defaultMode` e `additionalDirectories` preexistentes, que ficam como estavam)
4. `python3 tests/ligar-no-kit.test.py` (o caso de `permissions` ou `deny` de tipo inválido: arquivo intacto, aviso na saída, `--conferir` acusa `difere`)

Indicador de reversão (do parecer, na janela seguinte, com 100 chamadas ou mais): `RETRABALHO` acima de 45% (partida 39,2%), ou `CUSTO POR ENTREGA` acima de US$ 6.54 apesar do custo menor, ou `negacao do ambiente` por `Agent` acima de 10. Qualquer um manda reverter.

### US-2002 — Avisar o `max` ligado há muitas respostas

Como `mantenedor do kit`, quero que a sessão avise quando o esforço `max` fica ligado por muitas respostas seguidas, para que o dono volte ao `high` quando a decisão de rumo acabou.

#### AC-1923 — O aviso aparece após 50 chamadas distintas seguidas em `max`

- **Dado** um transcript com 50 chamadas principais distintas por `message.id` seguidas com `effort` `max`
- **Quando** o `pecas/claude/hooks/aviso-contexto.py` fecha a resposta
- **Então** a saída de fim de resposta traz a frase "Esforço max há 50 respostas: /effort high se a decisão de rumo acabou.", com o N crescendo a cada chamada distinta da sequência (N é essa contagem por `message.id`, não o número de linhas do transcript)
- **E** com `xhigh`, com 49 chamadas distintas em `max` ou sem o campo `effort`, a frase não aparece e a linha segue como hoje
- **E** uma chamada partida em 2 linhas do mesmo `message.id` conta uma vez
- **E** sem cache (`linha_cache` None) a frase sai; uma exceção no cálculo da frase não derruba a linha do cache

Verificação:
1. `python3 pecas/claude/hooks/aviso-contexto.test.py` (o caso das 50 em `max`)
2. `python3 pecas/claude/hooks/aviso-contexto.test.py` (os casos de `xhigh`, de 49 em `max` e sem o campo)
3. `python3 pecas/claude/hooks/aviso-contexto.test.py` (a chamada partida em 2 linhas do mesmo id conta uma vez)
4. `python3 pecas/claude/hooks/aviso-contexto.test.py` (sem cache, a frase sai; exceção no cálculo, a linha do cache segue)

Indicador de reversão (do parecer): `RETRABALHO` acima de 45%, ou `max` seguir em mais de 60% das chamadas da principal (o aviso não muda nada: remover).

### US-2003 — Medir o tamanho do resultado do Bash

Como `mantenedor do kit`, quero uma linha no medidor com o tamanho dos resultados do Bash, para que o teto do Bash seja medido antes de ser proposto.

#### AC-1924 — A linha `Bash por tamanho` mostra o teto configurado

- **Dado** uma janela com resultados de Bash de 20000, 6000 e 1000 caracteres na principal, e um de 6000 caracteres num subagente
- **Quando** o `pecas/claude/medir-consumo.py` roda sobre a janela
- **Então** a seção `O QUE OCUPA O CONTEXTO` traz a linha `Bash por tamanho`, com a contagem e a parcela acima de 15000 e acima de 5000, por agente, só pelo tamanho, sem ler o conteúdo do resultado
- **E** a linha diz o teto configurado no dia da medição, ou o padrão do Claude Code se ausente, rotulado assim na saída, para que o 15000 não seja lido como se o teto valesse

Verificação:
1. `python3 pecas/claude/medir-consumo.test.py` (a contagem acima de 15000 e de 5000, na principal e no subagente)
2. `python3 pecas/claude/medir-consumo.test.py` (o caso do teto configurado na linha, e o do padrão rotulado quando ausente)

Indicador de reversão (do parecer): o teste do medidor cobre a linha; sem risco de qualidade a medir.

## Notas técnicas

- **US-2001, `manutencao/ligar-no-kit.py`.** `configuracao()` (`:69-82`) devolve só o `statusLine` e os `hooks`. `arquivos()` (`:85`) troca a chave de topo inteira (`atual.update(configuracao())`, `:96`), então um `permissions` devolvido ali apagaria o do dev. A fusão fica em `arquivos()`, logo depois do `:96`: as quatro regras de `pecas/claude/settings.json:101-104` entram no `deny` existente, sem repetir, e as outras chaves de `permissions` ficam como estavam. Se `permissions` não é dict ou `deny` não é lista, a montagem mantém o arquivo local intacto, avisa na saída, e o `--conferir` acusa `difere`; nunca sobrescreve. `conferir()` (`:190-192`) compara o texto que `arquivos()` devolve, e `montar()` (`:101`) só grava isso; então a regra nova vale para o `--conferir` sem mudar a comparação.
- **US-2002, `pecas/claude/hooks/aviso-contexto.py`.** `chamadas_principais()` (`:291`) não lê o `effort`. A leitura segue a do rodapé (`pecas/claude/statusline.py:97`): o campo da chamada principal, nunca o do subagente. A unidade do N são as chamadas distintas por `message.id` (as linhas de uma chamada repetem o id, `:294` e `:307`): o aviso dispara quando as últimas 50 chamadas distintas estão todas em `max`. A frase é calculada num try próprio, fora de `linha_cache()` (`:351`), e sai mesmo que `linha_cache` devolva None (sem cache); uma exceção do cálculo não derruba a linha do cache. A frase sem cache e o try próprio foram decididos pela sessão. A frase só avisa; não troca o esforço. `tests/faixas.test.py` fica no `verifica` de T-1923 e não no `escreve`, porque o hook não muda as faixas; o AVISO do validador sobre ele é esperado.
- **US-2003, `pecas/claude/medir-consumo.py`.** O bloco `O QUE OCUPA O CONTEXTO` começa em `:1268`; as sublinhas `resultado:Bash por agente` estão em `:1115`. O teto do template é `BASH_MAX_OUTPUT_LENGTH` em `pecas/claude/settings.json:339`, e não chega ao settings local.

## Suposições

| ID | Suposição | Status | Resolução |
|---|---|---|---|
| ASM-2001 | A chamada principal grava o campo `effort` no transcript | confirmada | `pecas/claude/statusline.py:97` já o lê da chamada principal |

## Perguntas em aberto

Nenhuma pergunta para o dono. As duas decisões que sobram para o executor estão em `decidir:` de T-1923 e T-1924.

## Grafo de execução

```plano
limite: 3
devs: 1
justificativa: três tarefas independentes, cada uma com a peça dela e o teste dela; sem contrato comum, o gargalo é a prova da etapa, não o número de agentes

### T-1922 — Negar os embutidos no ambiente local do kit [concluida]
- refs: AC-1922
- depende: -
- escreve: manutencao/ligar-no-kit.py, tests/ligar-no-kit.test.py
- possui: -
- le: -
- contexto: manutencao/ligar-no-kit.py:69-82 (configuracao), fusão em arquivos(), logo depois do :96, :190-192 (conferir); pecas/claude/settings.json:101-104 (as quatro regras); desenho na seção Notas técnicas
- prova: ANTES, o caso de fusão e o de --conferir falham; DEPOIS, passam, com as quatro regras sem repetição, o allow, o ask e a regra antiga do deny intactos, as outras chaves de permissions (defaultMode, additionalDirectories e quaisquer outras) como estavam, e permissions ou deny de tipo inválido com o arquivo local intacto, o aviso na saída e o --conferir acusando difere
- verifica: python3 tests/ligar-no-kit.test.py
- executor: mecanico

### T-1923 — O aviso do max após 50 respostas seguidas [concluida]
- refs: AC-1923
- depende: -
- escreve: pecas/claude/hooks/aviso-contexto.py, pecas/claude/hooks/aviso-contexto.test.py, docs/DOCUMENTACAO.md
- possui: -
- le: -
- contexto: pecas/claude/hooks/aviso-contexto.py:291 (chamadas_principais, sem o effort; o message.id está em :294 e :307), :351 (linha_cache), e a frase num try próprio, chamado onde a linha de fim de resposta é montada, fora de linha_cache(); pecas/claude/statusline.py:97 (a leitura do rodapé, a seguir); pecas/spec/templates/roteamento.md:86 (a regra do max); docs/DOCUMENTACAO.md:1308 (uma linha: a descrição de `aviso-contexto` (`Stop`) ganha a frase do max na linha final)
- prova: ANTES, o caso das 50 em max falha, sem a frase; DEPOIS, as 50 chamadas distintas em max trazem a frase com o N, e xhigh, 49 em max e o transcript sem o campo não a trazem; a chamada partida em 2 linhas do mesmo message.id conta uma vez; sem cache a frase sai; exceção no cálculo da frase não derruba a linha do cache; o hook não escreve nada além da linha; o tests/faixas.test.py, que cita o hook e não é editado aqui, segue verde (as faixas não mudam)
- verifica: python3 pecas/claude/hooks/aviso-contexto.test.py && python3 tests/faixas.test.py
- executor: pleno
- decidir: pergunta: chamada principal sem o campo effort no meio da sequência herda o último conhecido, como o rodapé | a sequência recomeça do zero

### T-1924 — A linha Bash por tamanho no medidor [concluida]
- refs: AC-1924
- depende: -
- escreve: pecas/claude/medir-consumo.py, pecas/claude/medir-consumo.test.py, pecas/spec/consumo/SKILL.md
- possui: -
- le: -
- contexto: pecas/claude/medir-consumo.py:1268 (bloco O QUE OCUPA O CONTEXTO), :1115 (sublinhas resultado:Bash por agente); pecas/claude/settings.json:339 (o teto do template, que não chega ao local); pecas/spec/consumo/SKILL.md:116 (uma linha: a `Bash por tamanho` na linha `O QUE OCUPA O CONTEXTO`, ligada à alavanca dela, o BASH_MAX_OUTPUT_LENGTH)
- prova: ANTES, o caso novo falha, sem a linha; DEPOIS, a linha mostra a contagem e a parcela acima de 15000 e de 5000 por agente, só pelo tamanho, com o teto configurado (ou o padrão do Claude Code, rotulado); o teste do medidor segue verde
- verifica: python3 pecas/claude/medir-consumo.test.py
- executor: pleno
- decidir: pergunta: o teto configurado vem do BASH_MAX_OUTPUT_LENGTH lido no dia da medição, no `env` do processo, no settings do projeto e no do usuário, e o padrão do Claude Code quando não há configuração | o maior resultado Bash da janela, que é só um piso (o teto é pelo menos esse valor)
```

## Fecho

Fim da fase, na etapa 1:

1. `sh testar.sh` verde como portão; a saída mostra o número de harnesses.
2. `python3 pecas/claude/medir-consumo.py` no fim, com a saída colada na seção Execução.
3. Linha de base: depois que a melhoria 1 chegar ao projeto pela atualização, com 100 chamadas ou mais na janela, o dono grava a base (`python3 .claude/medir-consumo.py --dias <n> --gravar-baseline`). A skill `consumo` diz quando; a gravação é decisão do dono.

### NÃO CONFERIDO

| Item | Destino | Prova que fecha |
|---|---|---|
| Linha de base gravada depois da chegada da melhoria 1 | dono, depois da atualização | `.claude/consumo-baseline.json` com a data da chegada, e a saída do `medir-consumo.py` com `DELTA` contra ela |
| Efeito da melhoria 1 (`RETRABALHO`, custo por entrega, negação do ambiente por `Agent`) | parecer seguinte | a janela com 100 chamadas ou mais depois da chegada, nos indicadores do parecer |
| Efeito da melhoria 2 (`max` em mais de 60% das chamadas) | parecer seguinte | a linha `RACIOCINIO` na mesma janela |
| Linha `Bash por tamanho` com o número real da janela | parecer seguinte | a saída do medidor na janela com 100 chamadas ou mais |

## Comunicados

## Execução

Etapa 1 concluída em 14/12/2026: T-1922 (`057c000`), T-1923 (`10df64b`) e T-1924 (`46171ff`), no branch `desenv`, sem push.

- ci: verde (5a96158) no começo da etapa.
- Portão: `sh testar.sh` com 108 harnesses verdes.
- Juiz de trava sobre o diff da T-1923: fecha, 0 BLOQUEIA; 3 mutações do hook reprovadas pelo teste; transcripts vazio, mal formado e com `effort` esparso rodam sem traceback.
- Medição de fim de fase (`medir-consumo.py`, ainda sem a melhoria 1 chegada ao ambiente): `RETRABALHO` 38.4% (63/164), `CUSTO POR ENTREGA` US$ 5.58 (US$ 914.90 / 164 commits), por chamada US$ 0.066. A linha nova sai como `Bash por tamanho (... teto padrao do Claude Code, nenhum configurado: 30000)`: principal 7 resultados acima de 15000 (0%) e 131 acima de 5000 (7%); subagente 189 acima de 15000 (2%) e 1776 acima de 5000 (18%).
- Pendente do dono nesta máquina: `python3 manutencao/ligar-no-kit.py`, porque até rodar o `--conferir` acusa `difere` no `.claude/settings.json` local.
- Achados menores da etapa (sem `spec/estado.md` neste repositório): o `ligar-no-kit` ainda sobrescreve o settings local com JSON inválido (antigo, fora do escopo); `REGRAS_AGENTE` repete em código a lista de `pecas/claude/settings.json:101-104`; o padrão de 30000 do Claude Code não foi conferido em documentação.

## Conferência

Painel: 2 juízes, o que o validador imprime · coerência e execução (T-1923, T-1924) · trava e segurança (T-1923)
coerência e execução · juiz-forte · 0 BLOQUEIA, 4 CORRIGE, 1 NOTA
trava e segurança · juiz-forte · 0 BLOQUEIA, 3 CORRIGE, 2 NOTA
Aceitos: todos os CORRIGE e as NOTAS, emendados acima (fusão em `arquivos()`, as outras chaves de `permissions` e o tipo inválido, a unidade das 50 chamadas por message.id, o try próprio da frase, o teto configurado ou padrão rotulado, a SKILL de consumo e a DOCUMENTACAO no escreve). Dois juízes chegaram sozinhos aos dois primeiros pontos.
Rebatidos: nenhum. Dispensado pelo juiz: deny que afrouxa allow do dev (deny só soma restrição).
Ao dono: nenhum ponto; a decisão sobre `permissions` inválido (manter intacto, avisar, `--conferir` acusa) e sobre a frase sem cache foram da sessão, com o motivo acima.
Fechamento: não houve BLOQUEIA, então sem juiz de fechamento.
