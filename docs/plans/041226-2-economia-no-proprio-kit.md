# A economia do prumo no próprio kit

> 04/12/2026 · kit `prumo` · análise · status: absorvido pelo [041226-4-otimizacao-pela-f0](041226-4-otimizacao-pela-f0.md), aprovado em 04/12/2026: a otimização executa as decisões desta análise · branch `desenv`
> O pedido do dono: as tarefas no kit saem caras perto das de um projeto com o prumo, e a delegação a
> subagente aqui não é efetiva. É preciso analisar antes de executar os planos
> [031226](031226-o-kit-dono-do-codigo.md) e [041226](041226-juizes-e-arquitetura.md).
> Sem juiz: aqui ele custaria mais que a mudança. A prova é o medidor e o teste do script (seção 5).

## Resumo

- **A delegação daqui não economiza, porque não há degrau barato.** Todo subagente herda o modelo da
  sessão, e 96% das chamadas vão ao modelo mais caro. Num projeto com o prumo, o trabalho fechado vai a
  um executor mais barato.
- **A causa é uma só: o kit não é projeto** (`.gitignore:10-11`). Por isso nenhuma peça de economia roda
  aqui:
  - não há executores, avisos nem rodapé;
  - o medidor não tem preço.
- **A proposta:** ligar as peças de economia no próprio kit, chamando as fontes no lugar, sem instalar e
  sem cópia. Depois, executar os dois planos fase a fase, cada fase numa sessão nova, pelo grafo e com
  o executor de cada tarefa.

## 1. O que o medidor mostra

`python3 pecas/claude/medir-consumo.py`, com todo o histórico deste repositório: 7 sessões, 2203
chamadas.

| Medida | Aqui | O que o prumo faz num projeto |
|---|---|---|
| Chamadas no modelo mais caro | 96% (2125) | O trabalho fechado vai a um degrau mais barato |
| Chamadas de subagente no modelo mais caro | ao menos 92% (868 de 946) | O executor tem o modelo do degrau |
| Contexto por chamada | média de 252k, mediana de 205k; 51% acima de 200k | Aviso de contexto e uma sessão por fase |
| Contexto da sessão principal | média de 318k, p90 de 733k | A sessão principal orquestra e não lê o que o executor lê |
| O que mais ocupa o contexto relido | resultado de Bash, 51% | Aviso de leitura grande |
| Respostas com uma ferramenta só | 92%; a meta do medidor é ficar abaixo de 60% | Aviso de lote |
| Chamadas em subagente | 43%; a meta é 50% | A tarefa fechada vai ao executor |

Esta sessão, sozinha, responde por 32% do contexto e 84% das chamadas de subagente. São os juízes dos
dois planos e a pesquisa. Os juízes 7 e 8 custaram 312 mil e 275 mil tokens: acharam bloqueios reais,
mas rodaram no degrau mais caro.

## 2. Por que a delegação daqui não economiza

1. **Não há degrau barato.** Sem `.claude/agents/`, todo subagente herda o modelo da sessão. Delegar
   troca uma chamada cara por outra igualmente cara e ainda paga o preâmbulo.
2. **O subagente começa frio.** O preâmbulo mediano é de 26k, e o contexto médio do subagente, de 175k.
   Sem tarefa fechada e sem `contexto` mínimo, ele relê o que a sessão já tinha lido. Num projeto, a
   tarefa do grafo diz os arquivos (`contexto`) e quando está pronta.
3. **O trabalho mecânico ficou na sessão mais cara.** Cada grep, leitura e edição relê um contexto de
   300k, e o resultado de Bash é metade do que se relê.
4. **Nada corrige o rumo.** Os avisos de leitura grande, de lote e de contexto não rodam aqui. Num
   projeto, eles aparecem no fim da resposta.

## 3. O que se liga

Nada se instala no kit, nada se copia e nada vai ao pacote.
- **Um `.claude/` local, fora do git, que chama as fontes de `pecas/` no lugar:**
  - os executores `mecanico`, `levantamento` e `pleno`, gerados com os modelos do recomendado
    (`respostas.py:50`: o pleno no Sonnet, e o leve no Haiku);
  - os avisos de leitura, lote, contexto e consumo;
  - as travas `safety-net`, `trava-escrita` e `trava-pleno`;
  - o rodapé.

  Como ele chama a fonte, editar a fonte já muda o que roda aqui, e não há cópia para ficar velha.
- **Um script em `manutencao/`, o `ligar-no-kit.py`, que monta e confere esse `.claude/`.**
  - Rodar de novo não muda nada.
  - Cada hook recebe a entrada de exemplo do próprio harness e precisa responder.
  - O script tem teste.
- **Um `CLAUDE.md` curto, versionado na raiz.** Aponta para o `operacao-barata.md` e o `roteamento.md`
  das fontes e diz o que vai a quem. Entra na lista do `tests/raiz.test.py`, com o motivo.
- **Os preços do medidor** (`pecas/claude/precos.json`), fora do git e do pacote, para a conta sair em
  dinheiro.

## 4. Como os dois planos se executam

- **A ordem:** isto, a F0 (1.4.1), a versão do juiz (1.5.0), a F1 e as fases seguintes.
- **Cada fase numa sessão nova,** que lê o arquivo vivo da fase, de cerca de 10 KB, e não os planos
  inteiros (99 KB e 22 KB).
- **A sessão principal orquestra.** Ela monta o grafo, manda cada tarefa ao executor dela com o
  `contexto` mínimo e faz a triagem do review. O que um executor pode ler e editar, ela não lê nem edita.
- **O degrau de cada tarefa:**
  - a maior parte da F0 e da F1 é mecânica ou levantamento e vai ao executor barato: a troca de nomes,
    os testes de caracterização e as fixtures;
  - o que tem `Decidir:` vai ao `pleno`;
  - o desenho fica com o principal.
- **O juiz:**
  - só onde a regra pede: desenho novo ou trava, como na F0;
  - com escopo e teto de turnos;
  - a lente que só confere fato vai ao degrau médio, e o modelo caro fica com a de desenho;
  - o medidor diz se a troca de degrau vale.
- **Saídas curtas e chamadas independentes na mesma resposta.** Os avisos cobram as duas.

## 5. A prova

- A linha de base são os números da seção 1.
- No fim de cada fase, o medidor roda de novo, já com o preço.
- As metas são as do medidor:
  - lote abaixo de 60%;
  - delegação acima de 50%, agora no degrau barato;
  - o contexto da sessão principal caindo; hoje a mediana é de 205k.
- Se a F0 não melhorar os números, para-se e reavalia-se antes da F1.

## 6. Decisão do dono

**Ligar isto agora, antes da F0, numa sessão nova?** Recomendado: sim. Não muda o pacote nem nenhum
projeto, e todas as fases seguintes ganham com isso.

**Delegadas, pela recomendação:**
- o `CLAUDE.md` versionado na raiz;
- o juiz de fato no degrau médio, como experimento medido na F0;
- o nome do script, `ligar-no-kit.py`.

## Nota da 1.5.0 (04/12/2026)

A troca de D2 está no [041226-4-otimizacao-pela-f0](041226-4-otimizacao-pela-f0.md), linha 14. A fase
aprovada passa a rodar até o fim sem `/clear`: a sessão conduz, e cada etapa vai a uma peça `etapa` em
contexto novo. Isso troca o "cada fase numa sessão nova" desta análise (linhas 19 e 76). O resto das
decisões daqui segue como está.
