# Feature: <título legível>

> status: rascunho | pronta | em-implementacao | implementada
> Valor exato, um dos quatro, sem grafia variante, data nem ressalva no campo: a régua e o índice
> leem o primeiro token. Ressalva vai numa linha `> Nota:` logo abaixo, ou no corpo da feature.
> Um arquivo por feature, em `spec/features/<nome-em-kebab>.md`.
> `US-`, `AC-`, `ASM-` e `T-` são globais e únicos no projeto inteiro, não por arquivo.
> Pergunta é a exceção: `Q-` mora em `spec/estado.md` e a feature só a **cita**; pergunta que
> só existe dentro desta entrega é `QF-`, numerada de `QF-001` neste arquivo.
>
> pode sair: sim|não — motivo. O arquivo vivo diz se a fase pode sair na integração; o `frentes.sh pode-sair` lê esta linha.
> derivados: <plano>/. A pasta irmã, ao lado de `<plano>.md`, com o que sai do plano (README e prompts das frentes). Só com `devs` 2 ou mais.

## Contexto

<Por que esta feature existe. O problema, não a solução.>

## Fora de escopo

<O que explicitamente NÃO entra. Esta seção é o antídoto contra scope creep e não pode ficar vazia: se não houver nada, escrever por quê.>

---

## Histórias

### US-001 — <Título curto>

Como `<perfil>`, quero `<ação>`, para que `<benefício>`.

#### AC-001 — <Título do critério>

- **Dado** <estado inicial verificável>
- **Quando** <ação do usuário>
- **Então** <resultado que o usuário vê>
- **E** <resultado adicional, se houver>

Verificação:
1. `<teste ou comando que prova o Então>`
2. `<teste ou comando que prova o E>`

#### AC-002 — <Título>

- **Dado** ...
- **Quando** ...
- **Então** ...

Verificação:
1. `<teste ou comando que prova o Então>`

---

## Regras de escrita dos critérios

Apagar esta seção ao preencher a feature.

- **Observável.** "O sistema deve ser rápido" não serve. "A resposta chega em menos de 300ms" serve.
- **Do ponto de vista de quem usa.** Preferir "a tela mostra acesso negado" a "o endpoint devolve 403". A regra técnica entra em `## Notas técnicas`, não no critério.
- **Dado, Quando e Então, os três.** Critério sem os três está incompleto e não dá para verificar.
- **Um critério, um comportamento.** Se precisar de "e também", provavelmente são dois critérios.
- **Uma verificação por cláusula.** Cada `Então` e cada `E` ganha um item numerado em `Verificação:`, com o
  teste ou o comando entre crases. O validador do grafo reprova o AC aberto sem `Então` ou com item a
  menos; o AC concluído passa. O AC sem `Verificação:` é do formato antigo: passa, com aviso.
- **Tela com desenho novo diz os tamanhos.** O item começa por `navegador:` e cita os da skill de QA: `navegador: em 390x844 e 1440x900, o botão Salvar aparece inteiro`.

---

## Notas técnicas

<Arquivos que serão tocados, endpoints, decisão de arquitetura. Só se a feature exigir a fase PLAN.>

---

## Suposições

| ID | Suposição | Status | Resolução |
|---|---|---|---|
| ASM-001 | | aberta | |

Feature não pode ser marcada `implementada` com suposição aberta. Se realmente não houver nenhuma, escrever "nenhuma" e desconfiar: quase toda feature tem pelo menos uma.

## Perguntas em aberto

| ID | Pergunta | Status | Resposta |
|---|---|---|---|
| QF-001 | | aberta | |

---

## Grafo de execução

Só se a feature exigir a fase TASKS. O grafo é a fonte executável das tarefas; o plano não repete
a lista. Uma tarefa continua sendo um entregável, com um commit.

Ao preencher a feature, fica só o título da seção e o bloco `plano`: as regras, o exemplo, as
tabelas e o resto desta seção são do template e saem.

Regras que o grafo precisa cumprir:

- **Contrato primeiro.** Se duas tarefas compartilham uma interface, o tipo, o schema ou o
  endpoint nasce numa tarefa da etapa 1. O consumidor depende dela e só lê o contrato.
- **Um dono por arquivo.** `escreve:` lista caminhos exatos, ou uma pasta com `/` no fim. Dois
  donos só convivem se um depender do outro. Não use glob para "reservar" uma área. O `escreve` é
  previsão: na execução, quem executa muda também o arquivo de fora dele que o AC ou o teste pedir,
  e o diz no retorno. Entre frentes, o arquivo de uma que importa o arquivo da outra reprova o plano:
  o que as duas usam vai para a frente 0, ou as tarefas ficam na mesma frente.
- **Um dono por contrato.** `possui:` é de uma tarefa só; `le:` é de quem consome. Contrato que já
  existe fora do plano entra como `@Nome` e não tem dono aqui.
- **Paralelismo é o default da etapa 1.** O grafo começa com o maior número de tarefas
  independentes que caibam no `limite` e na revisão. Se a etapa 1 tiver uma tarefa só num grafo
  de várias, escreva `motivo_serial:` dizendo por quê.
- **Dependência é de dado ou de contrato, não de arquivo.** "Vai ficar mais fácil depois" não é
  dependência; é preferência, e serializa o que podia rodar junto. Dependência de dado que não
  deixa rastro em arquivo nem em contrato declara `motivo_depende:`; sem isso o validador reprova.
- **Contexto é orçamento.** `contexto:` lista só o que o executor precisa ler para começar. O
  resto ele busca por `grep`/`sed`, não relê o repositório. Arquivo que outra tarefa da mesma etapa
  escreve não entra: chegaria pela metade, ou velho.
- **Prova é observável.** `prova:` é o resultado que se vê; `verifica:` é o comando que sai 0.
  "Funciona" não é prova. "O 101º pedido recebe 429" é. `verifica` roda só no que a tarefa
  escreve (o teste filtrado, o lint dos arquivos dela): na etapa, o vizinho está com arquivo pela
  metade, e o que varre o projeto inteiro fica para o gate.
- **Tamanho.** 2 a 5 minutos por tarefa. Tarefa que não cabe vira duas; tarefa que só faz sentido
  junto com a vizinha não vira tarefa.
- **Frentes, com `devs` 2 ou mais.** A frente 0 é a fundação: os contratos (`possui`), os arquivos
  de `hubs` e as dependências novas. Cada dev de 1 a N recebe histórias inteiras, com arquivos que
  só ele escreve. Uma frente depende só da frente 0 ou de si mesma. Nenhum arquivo está em duas
  frentes, e cada dev tem ao menos uma tarefa. O validador mostra a divisão de cada dev. O mapa
  `dev_<n>: <nome>` é opcional e se preenche quando o dev diz a frente, com o nome do
  `git config user.name` dele; sem ele, a skill não executa tarefa de frente: pergunta a frente,
  grava e segue.

O exemplo abaixo é só formato: o `limite: <n>` e o texto entre `<...>` são de propósito, para o
validador recusar o bloco copiado sem preencher. Troque o exemplo inteiro pela feature real.

````markdown
```plano
limite: <n>
devs: <n>
dev_0: <nome de quem faz a fundação>
dev_1: <nome do dev da frente 1>
dev_2: <nome do dev da frente 2>
justificativa: <por que esse limite, com o número de tarefas e o gargalo>

### T-001 — Congelar o contrato [pendente]
- refs: AC-001
- depende: -
- escreve: src/types/pedido.ts
- possui: ContratoPedido
- le: -
- contexto: -
- prova: o tipo exporta os campos que a tela e a API usam
- verifica: npx tsc --noEmit src/types/pedido.ts
- executor: mecanico
- frente: 0

### T-002 — Implementar o limite [pendente]
- refs: AC-001, AC-002
- depende: T-001
- escreve: src/pedidos/limite.ts, src/pedidos/limite.test.ts
- possui: -
- le: ContratoPedido
- contexto: src/types/pedido.ts
- prova: o 101º pedido da janela recebe 429
- verifica: npm test -- limite
- executor: pleno
- decidir: pergunta: janela fixa | janela deslizante, para o limite por conta
- frente: 1

### T-003 — Aviso na tela [pendente]
- refs: AC-002
- depende: -
- escreve: src/ui/aviso.ts
- possui: -
- le: @ContratoTela
- contexto: -
- prova: a tela mostra o aviso quando o limite é atingido
- verifica: npm test -- aviso
- executor: mecanico
- frente: 2
```
````

Campos do cabeçalho:

| Campo | O que é |
|---|---|
| `limite` | Quantos agentes podem rodar ao mesmo tempo na etapa. Não é meta: é o que a revisão absorve. Acima de 8 o validador avisa |
| `devs` | Quantos devs trabalham nesta frente de trabalho. Obrigatório, e perguntado no TASKS quando a pessoa não disse. `1` quer dizer sem frentes: as tarefas não levam `frente` |
| `dev_<n>` | Opcional. Nome do dev da frente `n` (`dev_0` é quem faz a fundação). Gravado quando o dev diz a frente, com o nome do `git config user.name` dele, e lido nas próximas sessões; o validador confere o índice (0 a `devs`), nome vazio, lacuna e frente repetida (a fundação pode repetir). Um dev pode ter várias frentes: o mesmo nome em duas ou mais frentes passa |
| `hubs` | Opcional. Arquivos centrais (rotas, menu, permissões, dependências) que só a frente 0 edita. Caminho exato ou pasta com `/` no fim, sem glob |
| `compartilhados` | Opcional. Linha `compartilhados: <caminho>, <caminho>`: arquivos que mais de um plano escreve; dentro do plano, nenhum arquivo fica em duas frentes. Caminhos exatos, sem glob |
| `depois` | Opcional. Linha `depois: <plano>`: o id do plano (o nome do arquivo sem `.md`) que este plano espera |
| `entrega` | Opcional, só com `devs: 1`. `entrega: producao`: o sim da aprovação vale até a branch de deploy, pelo passo de "Commit e release" do `convencoes.md`. Sem a linha, a entrega para na branch de integração |
| `justificativa` | Por que esse limite, e não outro. Uma linha, com o número de tarefas e o gargalo |
| `parada` | Opcional. Só quando a feature para por algo além da regra geral, que já está na skill `spec` (etapa vermelha, segunda falha, contrato alterado) e no teto de turnos do agente |
| `motivo_serial` | Obrigatório só quando a etapa 1 tem uma tarefa e o grafo tem mais de uma. Diz o que impede as outras de começarem juntas |

Campos da tarefa:

| Campo | O que é |
|---|---|
| `refs` | `US-`/`AC-` que a tarefa entrega. Todo AC do corpo precisa aparecer em alguma tarefa |
| `depende` | IDs de tarefas que precisam terminar antes. `-` quando não há |
| `escreve` | Arquivos, ou pasta com `/` no fim, que só esta tarefa edita. Pasta que já existe, mesmo sem `/`, também conta como diretório. Nada de glob |
| `possui` | Contrato que esta tarefa define e ninguém mais edita. `-` quando não há |
| `le` | Contrato consumido, ou `@Nome` para contrato externo ao plano. `-` quando não há |
| `contexto` | O mínimo que o executor lê para começar. `-` quando a tarefa é autoexplicativa |
| `prova` | Evidência observável de que o AC foi cumprido |
| `verifica` | Comando que sai 0 e prova a tarefa |
| `decidir` | Obrigatório quando o `executor` não é `mecanico` e a tarefa não está concluída. Prova a pergunta do degrau (`spec/roteamento.md`) numa linha, de uma de duas formas: `pergunta: A \| B`, com as alternativas que o plano não fixou, ou um texto que começa por `depuração:`, `portabilidade:`, `código não lido:` ou `trava:`. Não cita decisão do plano: essa vai em `contexto`, e a tarefa que só a aplica é do `mecanico`. Vai no prompt do `pleno` como `Decidir:`. No `mecanico`, fica `-`. |
| `justificativa_pleno` | Só no `pleno` com mais de 5 caminhos no `escreve`, ou com diretório: por que a repetição não sai numa tarefa do `mecanico`. O juiz do plano confere. |
| `motivo_depende` | Só quando a dependência é de dado ou de ordem, sem contrato nem arquivo em comum. Uma linha com o motivo |
| `frente` | Com `devs` 2 ou mais, é obrigatório: `0` é a fundação, que entra antes; `1` a `devs` é o dev de cada frente. Com `devs: 1`, não se usa |
| `executor` | O degrau que escreve: `mecanico` por padrão, `pleno` ou `sessao` (ou `sessão`, `principal`) quando a pergunta do degrau diz que o leve não basta. `navegador`, `levantamento` e `explore` só leem e são recusados: roteiro de tela é do gate da etapa, levantamento é do PLAN |

Ao fechar, o `## Execução` traz a linha `Roteamento: leve N, pleno M; subidas: T-NNN (de, para, motivo), ou nenhuma; custo por executor: ...`, com o custo do medidor.

O arquivo vivo tem sempre as seções `## Comunicados` e `## Execução`; com `devs` 2 ou mais, cada uma ganha uma subseção `### Frente <n>` por frente, e entra também a `## Orientação por frente`.

- `## Orientação por frente`, só com `devs` 2 ou mais: uma subseção `### Frente <n>` por frente de 1 a `devs`, com as linhas `objetivo:`, `da fundação:` e `cuidado:`. As duas primeiras levam texto; `cuidado: -` vale. O prompt da frente sai dela e do bloco `plano`.
- `## Comunicados`: o heading exato; `## Comunicados para a outra frente` é o formato antigo, que o validador não confere. Com `devs` 2 ou mais, uma subseção `### Frente <n>` por frente, de 0 a `devs`; cada frente escreve só na sua. `<frente>` é `<plano>` com `devs: 1` e `<plano>.<n>` com 2 ou mais. Cada entrada começa por `- **C-<ddmmaa>-<hhmm>-<frente> → <frente ou todas>:**`; o id é gerado por `frentes.sh comunicar`, ninguém o digita, e a mesma frente no mesmo minuto ganha o sufixo `b`, `c`, ... As três formas:
  - entrada: `- **C-... → <frente>:** @<sha curto da base> <texto>`;
  - mesmo caso, quando outra frente já comunicou o caso: `- **mesmo caso: C-... · dd/mm/aaaa:** @<sha curto da base> <o que acrescenta>`;
  - fechado, quem recebe fecha no próprio arquivo vivo: `- **fechado: C-... · dd/mm/aaaa:** @<sha curto da base> <commit ou motivo>`.

  O `@<sha curto da base>` (de 7 a 40 hexadecimais) é o `git merge-base HEAD origin/<integracao>`, depois de `git fetch origin <integracao>`: todo `arquivo:linha` do texto vale nesse commit.
- `## Execução`: com `devs` 2 ou mais, uma subseção `### Frente <n>` por frente, de 0 a `devs`, com o que a frente fez e o que ficou.
- `### NÃO CONFERIDO` (ou `##`), só quando a entrega deixa algo sem prova. Uma tabela `Item | Destino | Prova que fecha`, uma linha por item aberto: o item, a tarefa ou o AC que o fecha, e a prova que conta. Nenhum item fica sem destino. O item conferido sai da tabela para a linha `Conferido`, logo abaixo, com a prova. Com todas as tarefas concluídas, o validador reprova o plano que ainda tem item na tabela, dizendo o item e o destino: entregue é tudo conferido.

  ```markdown
  ### NÃO CONFERIDO

  | Item | Destino | Prova que fecha |
  |---|---|---|
  | Funciona no macOS (a máquina de prova é Linux) | T-004 | o CI com os três jobs verdes |

  Conferido na rodada 2: o limite de 5 itens (a saída do teste, na etapa 2).
  ```

Status possíveis: `pendente`, `em-andamento`, `concluida` (sem acento).

O validador lê o bloco e confere o grafo antes de qualquer agente começar:

```sh
sh spec/_fontes/verificar-plano.sh spec/features/<nome>.md
```

Ele reprova ciclo, dependência inexistente, arquivo ou contrato com dois donos, consumidor antes
do dono, dependência sem contrato/arquivo e sem `motivo_depende`, AC sem tarefa, campo obrigatório
faltando, `escreve` vazio, executor que só lê, executor acima do `mecanico` sem `decidir`, `contexto` que a mesma etapa escreve e placeholder
no cabeçalho. Com a feature em curso, a linha `retomar` diz a etapa e as tarefas de onde seguir.

Aprovar não é executar: a quebra continua sendo recomendação, e o usuário decide se roda em
paralelo e quais tarefas.
