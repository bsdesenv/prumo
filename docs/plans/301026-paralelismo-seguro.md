# Paralelismo seguro no plano: DAG, contratos e ondas

> 30/10/2026 · kit `prumo` · status: concluído em 04/12/2026, o `verificar-plano.sh` barra ciclo e arquivo em duas frentes (fixtures `reprova-ciclo.md` e `reprova-arquivo-em-duas-frentes.md`)
> Feature: nenhuma. É evolução do próprio kit, não de um produto instalado.

## 1. Contexto

O kit já manda declarar `Arquivos:` por tarefa e diz que arquivos disjuntos podem ir em
paralelo. Isso é necessário e não é suficiente: não impede ciclo, não impede dois donos do mesmo
contrato, não impede consumidor começar antes do contrato congelado, não impede tarefa da mesma
onda escrever o mesmo arquivo por glob, e não torna o início da onda 1 uma decisão explícita.

O pedido é que a spec organize **sempre** as tarefas paralelizáveis ao criar um plano e otimize o
início do máximo de agentes em paralelo, com **qualidade** e **economia de tokens** como
premissas. A resposta correta não é "o maior número de agentes". É **o maior número de agentes
que o grafo permite sem conflito, dentro do limite de revisão e de orçamento**.

## 2. O que a pesquisa sustenta

- Loop engineering projeta gatilho, objetivo, contexto, verificação, parada e estado durável; o
  prompt é a menor parte. O grafo e os contratos são estrutura, não prosa.
- Paralelismo rende em leitura e exploração; escrita concorrente é frágil. Multi-agente típico
  custa de 3 a 10 vezes mais tokens; a pesquisa multi-agente da Anthropic ficou perto de 15 vezes.
- CooperBench: cerca de 30% menos sucesso com features interdependentes; em 77,3% das tarefas os
  agentes produziram soluções conflitantes. Worktree isola arquivos, não intenções.
- O que evita conflito semântico é **contrato congelado + um único dono por contrato +
  consumidor que depende do dono**, não o merge textual limpo.
- O limite prático do paralelismo é a **capacidade de revisão humana**, não o número de agentes.
- Verificação precisa ser evidência executada (comando, saída, exit code), por alguém com
  contexto limpo; "os testes passaram" é alegação.
- Todo loop precisa de freio: sucesso mensurável, limite de turnos, tempo, tokens, ausência de
  progresso e erro irrecuperável.

Consequência para o kit: a fase TASKS passa a produzir um **grafo executável**, validado por
script, com contratos, donos e ondas derivadas das dependências. A onda 1 é, por construção,
**todo** tarefa sem dependência — o início máximo. O `limite` é o único freio, e precisa de
justificativa. Nada de dependência artificial para "organizar" a fila.

## 3. Desenho

### 3.1 Contrato primeiro

Antes das tarefas, listar os contratos compartilhados: tipo, interface, schema, OpenAPI, evento,
configuração. Cada contrato tem **um dono** e uma tarefa que o congela. Quem consome declara o
contrato em `le:` e **depende** do dono. Consumidor que precisa de campo inexistente para e
reporta; não inventa o campo.

Contrato é a exceção que serializa o início e paga por si: sem ele, dois agentes "negociam" o
mesmo símbolo em runtime e o merge fica limpo com o design quebrado.

### 3.2 DAG e ondas

Cada tarefa declara `depende:` com IDs reais. O validador:

1. rejeita ciclo e dependência inexistente;
2. calcula a onda de cada tarefa (1 + maior onda das dependências);
3. prova que a onda 1 é o conjunto completo de tarefas sem dependência;
4. exige `motivo_serial:` quando a onda 1 tem uma tarefa só;
5. imprime as ondas e os lotes quando a largura passa do `limite`.

Dentro da onda, a ordem do bloco é a prioridade: o orquestrador começa os primeiros `limite`
agentes imediatamente e enfileira o resto. Não se cria dependência falsa para representar fila.

### 3.3 Dono de arquivo e dono de contrato

- `escreve:` lista caminhos **exatos** (arquivo ou pasta com `/` no fim). Glob é recusado: glob
  esconde sobreposição.
- Dois tarefas que escrevem o mesmo caminho só podem coexistir se uma for ancestral da outra no
  DAG. Compartilhar arquivo é serializar, e serializar é declarar dependência.
- `possui:` é o contrato semântico. Um contrato tem um dono; dono de contrato precisa escrever
  pelo menos um arquivo.
- `le:` é contrato consumido. Contrato local sem dono no plano é erro; contrato externo se declara
  com `@Nome`. Consumidor tem de ser descendente do dono. Consumidor não escreve arquivo do dono.

### 3.4 Execução, integração e commit

- Subagentes no mesmo worktree só com `escreve:` disjunto, que o validador já provou.
- **Quem executa não commita.** O orquestrador recebe PASS/FAIL e a lista de arquivos, roda a
  verificação da camada **uma vez** sobre o diff combinado da onda, e só então commita tarefa por
  tarefa, com `git add` dos arquivos daquela tarefa.
- Onda vermelha para a fila: não começa a próxima onda antes da triagem.
- Suíte completa não roda por tarefa; roda no gate de integração da onda e no fim da feature.
- Review de subagente continua restrito a 3-4 fases ou fim de feature, e olha o diff combinado,
  não cada tarefa.

### 3.5 Freios

O bloco declara `limite:` (agentes simultâneos) e `parada:` (o que interrompe a fila). O padrão
operacional é 4; acima de 8 o validador avisa. A parada cobre, no mínimo: onda vermelha, mudança
de contrato, duas tentativas idênticas na mesma tarefa, estouro de orçamento.

### 3.6 O que NÃO se paraleliza

Mesmo com `escreve:` disjunto: contexto acoplado (planejar, implementar e testar a mesma
feature), contrato instável, tarefa pequena de primeira tentativa, caminho crítico profundo,
arquivo-hub/decisão global, capacidade de revisão insuficiente, sem gate de verificação, ou custo
fora do orçamento. Nesses casos o plano diz **por que** serializou, em `motivo_serial:` ou na
justificativa do limite.

## 4. Formato do bloco

Na feature, seção `## Grafo de execução`:

````markdown
```plano
limite: 4
justificativa: 4 é o que a sessão revisa antes da onda 2; 6 tarefas independentes, 2 presas ao contrato
parada: onda vermelha para a fila; contrato muda e replaneja; 2 tentativas por tarefa

### T-001 — Congelar contrato de pedido [pendente]
- refs: AC-001, AC-002
- depende: -
- escreve: src/types/pedido.ts
- possui: ContratoPedido
- le: -
- contexto: src/types/pedido.ts, spec/convencoes.md#backend
- prova: npx tsc --noEmit sai 0
- verifica: npx tsc --noEmit
- executor: mecanico

### T-002 — Implementar criação [pendente]
- refs: AC-001
- depende: T-001
- escreve: src/pedidos/criar.ts, src/pedidos/criar.test.ts
- possui: -
- le: ContratoPedido
- contexto: src/types/pedido.ts, src/pedidos/criar.ts
- prova: teste criar-pedido passa e o 101º pedido da janela recebe 429
- verifica: npm test -- criar-pedido
- executor: pleno
```
````

Campos de cabeçalho: `limite` (inteiro), `justificativa`, `parada`, `motivo_serial` (obrigatório
quando a onda 1 tem uma tarefa). Campos de tarefa: `refs`, `depende`, `escreve`, `possui`, `le`,
`contexto`, `prova`, `verifica`, `executor`, mais o status no título. O status é
`pendente`, `em-andamento` ou `concluida`.

Executores canônicos: `sessao`, `pleno`, `mecanico`, `navegador`, `levantamento`; `principal` e
`explore` são aceitos como alias de runtime. `navegador` nunca entra em paralelo com outro
`navegador`.

## 5. Mudanças por arquivo

| Arquivo | Mudança |
|---|---|
| `verificar-plano.sh` (novo) | Validador determinístico do bloco: campos, IDs, ciclo, ondas, sobreposição, contratos, ACs, limite, serial |
| `fixtures/plano/*` (novo) | Fixtures `passa-*` e `reprova-*`, uma por regra, incluindo contrato externo e fila acima do limite |
| `verificar.test.sh` | Bloco que roda `verificar-plano.sh` contra `fixtures/plano` |
| `spec/templates/feature.md` | Seção `Grafo de execução` com o bloco e o formato; tarefas legíveis derivadas dele |
| `spec/templates/roteamento.md` | Seção "Paralelismo seguro": contrato, ondas, dono, limite, integração, commit, freios, quando não paralelizar |
| `spec/SKILL.md` | Fase TASKS passa a exigir contrato, grafo, validador, onda 1 máxima e justificativa; IMPLEMENT ganha a regra de não commitar no worker |
| `spec/templates/convencoes-processo.md` | O plano datado registra a decisão de paralelismo (ondas, limite, por que serializou); a feature guarda o grafo vivo |
| `spec/analyze/SKILL.md` | Checagem 8 roda o validador em toda feature e reprova grafo ausente/inválido em 3-4 fases |
| `ATUALIZAR.md` | Cópia direta do validador, fixtures e harness; instâncias do template, SKILL, roteamento, analyze e processo |
| `COMO-REPLICAR.md` | Instalação do validador, fixtures e bloco do harness; linha na tabela "Que peça entra" |
| `DOCUMENTACAO.md` | Seção do plano paralelo, custo do paralelismo e propagação no kit |
| `README.md`, `LEIA-ME.md` | Uma linha cada: plano com grafo validado |
| `spec/templates/ambiente-ia.md` | O grafo e o validador na descrição do pipeline e dos comandos |

## 6. Grafo da implementação

Ondas reais deste trabalho, com arquivos disjuntos:

| Onda | Tarefas | Arquivos |
|---|---|---|
| 1 | T-001 validador + fixtures + harness · T-002 template da feature + processo · T-003 roteamento | `verificar-plano.sh`, `fixtures/plano/`, `verificar.test.sh` · `spec/templates/feature.md`, `spec/templates/convencoes-processo.md` · `spec/templates/roteamento.md` |
| 2 | T-004 SKILL TASKS + IMPLEMENT (depende 002, 003) · T-005 analyze checagem 8 (depende 001) | `spec/SKILL.md` · `spec/analyze/SKILL.md` |
| 3 | T-006 atualização/instalação (depende 001-005) · T-007 documentação narrativa (depende 004, 005) | `ATUALIZAR.md`, `COMO-REPLICAR.md` · `DOCUMENTACAO.md`, `README.md`, `LEIA-ME.md`, `spec/templates/ambiente-ia.md` |
| 4 | T-008 gate final (depende 006, 007) | verificação, sem escrita |

T-001, T-002 e T-003 começam juntos: nenhum arquivo se sobrepõe. T-004 e T-005 esperam o que
consomem. T-006 e T-007 são disjuntos e podem rodar juntos. O gate final roda uma vez.

## 7. Orçamento e parada

- 4 agentes simultâneos no máximo; 3 ondas de escrita.
- Nenhum worker roda a suíte inteira; cada um roda o comando de `verifica:` da sua tarefa. A
  integração roda `verificar.test.sh` e `verificar-entrega.test.sh` uma vez por onda.
- Sem reler arquivo recém-editado; sem screenshot; sem review por tarefa.
- Para a fila se: onda vermelha, contrato mudou, duas tentativas idênticas, ou o custo medido
  passar do previsto sem progresso.
- Medição depois: `python3 .claude/medir-consumo.py --dias 7` e checagem 9B do `spec-analyze`.

## 8. Rollback

Tudo é texto versionado. Reverter os arquivos alterados e apagar os novos
(`verificar-plano.sh`, `fixtures/plano/`) devolve o kit ao estado anterior. Não há migração de
dado, dependência nova de runtime nem mudança em projeto instalado. Projetos que já copiaram a
peça ficam com ela até a próxima atualização; o validador é opcional e não bloqueia nada que já
exista.

## 9. Critérios de aceite

1. `sh verificar.test.sh` sai com zero falhas, incluindo as fixtures de plano nos dois sentidos.
2. O validador reprova: ciclo, dependência inexistente, campo faltando, placeholder, executor
   inválido, caminho com glob, sobreposição de escrita sem dependência, dois donos do mesmo
   contrato, consumidor sem dependência do dono, AC descoberto, onda 1 de uma tarefa sem
   `motivo_serial`.
3. O validador aprova: contrato externo `@`, fila acima do `limite` (imprime lotes), cadeia com
   `motivo_serial`, e plano com 3 tarefas independentes na onda 1.
4. `spec/SKILL.md` não manda mais "apresentar a quebra" sem grafo; manda validar e apresentar as
   ondas.
5. `spec/analyze/SKILL.md` reprova feature de 3-4 fases sem grafo e grafo vermelho.
6. `ATUALIZAR.md` e `COMO-REPLICAR.md` instalam a peça e o harness sem `cp` cego por cima de
   instância.
7. Nenhum arquivo novo cita projeto real; exemplos são genéricos.

## 10. Riscos e o que não fazer

| Risco | Mitigação |
|---|---|
| Cerimônia demais para tarefa pequena | Grafo só em 3-4 fases, que já têm TASKS; 1-2 fases continua sem |
| Sobre-decompor para "aumentar a largura" | Tarefa continua 2-5 min e 1 commit; largura não é métrica de sucesso |
| Falso positivo do validador | Caminho exato em vez de glob; fixtures provam os dois sentidos; mensagem diz o par |
| Agente commitar em paralelo e corromper o índice | Worker não commita; orquestrador integra e commita |
| Contrato mudar no meio da onda | `parada:` obriga replanejar; consumidor para e reporta |
| Review virar gargalo | `limite` justificado e review só do diff combinado, no fim |
| Docs do kit divergirem | Uma fonte por regra: formato na feature, doutrina no roteamento, fase na SKILL, auditoria no analyze |

**O que não fazer:** paralelizar escritores no mesmo contrato; usar worktree como desculpa para
ignorar contrato; criar tarefa artificial só para ter onda larga; rodar a suíte inteira em cada
worker; commitar por worker; tratar "testes passaram" sem saída como prova; deixar o grafo ser
desenhado só pelo agente sem validação determinística.

## 11. Execução

> 30/10/2026 · concluído na mesma sessão, sem commit (o usuário não pediu).
> A execução foi sequencial, seguindo a ordem das ondas; não houve worker paralelo real
> nesta rodada, então o ganho medido aqui é de estrutura, não de latência.

- T-001 a T-007 implementadas; T-008 rodou o gate final.
- `sh verificar.test.sh`: `67 caso(s) conferido(s): 67 ok, 0 falha(s)`.
- `sh -n verificar-plano.sh`: sem erro de sintaxe.
- `./verificar-plano.sh`: `plano: nenhum grafo em spec/features` (esperado neste kit, que não
  tem features de produto).
- `./verificar-plano.sh fixtures/plano/passa-paralelo.md`: 5 tarefas, 3 ondas, onda 1 com 3
  (limite 3), caminho crítico 3.
- `fixtures/plano/`: 19 casos, `passa-*` e `reprova-*` nos dois sentidos.
- Nenhuma contagem antiga de fixtures, menção a "quatro verificadores" ou seção `## Tarefas`
  ficou nos arquivos.

**Desvios do plano:** o campo `motivo_depende` nasceu durante a execução, ao perceber que uma
aresta `depende` sem contrato nem arquivo compartilhado poderia serializar tarefas independentes
sem justificativa. As fixtures passaram de 14 para 19 para cobrir esse caso, o campo duplicado,
`escreve` vazio, placeholder no cabeçalho e AC que aparece só dentro de cerca de código.
O restante seguiu o desenho: contrato-primeiro, um dono por arquivo e por contrato, onda 1
inteira até o `limite`, worker que não commita e orquestrador que integra e verifica uma vez.

**Pós-T-008, 30/10/2026:** `verificar.test.sh` passou a pular com aviso o bloco de verificador
ausente, para o "copiar sempre" do `COMO-REPLICAR.md` não quebrar projeto que não instala
documentação, comentários ou template. Testado em cópia mínima com só `verificar-plano.sh` e
`fixtures/plano`: `19 caso(s) conferido(s): 19 ok, 0 falha(s)`, com três avisos. No kit, o
harness continua `67 caso(s) conferido(s): 67 ok, 0 falha(s)`.

**Revisão, 30/10/2026:** a conferência por mutação mostrou que o harness só olhava o código de
saída. Com o cálculo das ondas removido, o T-004 subia junto com o dono do contrato e as 19
fixtures seguiam verdes; o mesmo com os lotes e com cinco regras desligadas uma a uma. Cada
fixture de plano agora declara em `<!-- espera: -->` o que a saída traz, e os 15 mutantes da
revisão saem vermelhos. Mudou junto:

- `verifica` roda só no que a tarefa escreve: na mesma árvore, o vizinho está pela metade, e o
  `npx tsc --noEmit` do exemplo falharia por ele e subiria de tier à toa.
- `navegador`, `levantamento` e `explore` saem do grafo: não escrevem, e o `navegador` nem tem
  shell para o `verifica`. Verificação é gate da onda, não tarefa (o T-008 da seção 6 seria
  recusado).
- AC conta só pelo título, porque o ID citado em prosa pode ser de outra feature; grafo de uma
  tarefa dispensa `motivo_serial`; `executor: sessão`, como o roteamento escreve, passa.
- A linha `retomar` diz a onda e as tarefas de onde seguir com a feature em curso.
- O paralelo sem grafo (levantamento por pergunta, no mesmo turno) voltou ao roteamento; tinha
  saído junto com a linha antiga.
- A checagem 8 não manda portar feature `implementada`; o `allow` do validador entrou no
  `claude/settings.json`; a doutrina repetida entre a skill, o roteamento e o template ficou numa
  fonte por regra, e o template manda apagar as regras ao preencher a feature.

**Correção do estudo, 30/10/2026:** conferida nas fontes primárias
([301026-loop-engineering.md](301026-loop-engineering.md)), a seção 2 tem dois números errados. A
faixa "3 a 10 vezes" não tem fonte: a Anthropic mediu cerca de 4 vezes os tokens de um chat num
agente e 15 vezes em multiagente. E o 77,3% do CooperBench é a fração de tarefas do benchmark cujas
soluções de referência se sobrepõem, não de tarefas em que os agentes produziram soluções
conflitantes; a falha medida é cerca de 30% menos sucesso em dupla.
