# O guia de quem executa: o plano em linguagem de gente, com desenhos, e a ação humana no grafo

> **Conferência adiada para a vez deste plano: contraditório proporcional ao risco e perto da execução, por decisão do dono em 06/12/2026.**
>
> 05/12/2026 · kit `prumo` · arquivo vivo · status: arquivado, fora do crítico, pelo dono em 08/12/2026 · devs: 1 ·
> depois: 051226-4-o-contrato-depois-da-aprovacao (ordem do dono em 06/12/2026: 051226-2, 051226-7, 051226-4 e este;
> formal no campo `depois:` do bloco `plano` desde 07/12/2026. Este plano usa o
> `--dados`, o gerador de prompts (`prompts.sh`) e a pasta do plano que o 051226-2 cria, e escreve arquivos que tarefas
> abertas dele escrevem: `verificar-plano.sh`, `verificar.test.sh`, `prompts.sh`, `prompts.test.sh`, `SKILL.md`,
> `feature.md`, `convencoes.md`, as peças da `etapa` e do `condutor`, `DOCUMENTACAO.md` e `CHANGELOG.md`) ·
> também com o [051226-4](051226-4-o-contrato-depois-da-aprovacao.md) (T-1100 a T-1103) e com o 051226-7 (os juízes do prumo, em escrita
> em 05/12/2026, ainda sem arquivo na árvore), que escrevem parte dos mesmos arquivos: a ordem é a do `depois:`, fixada pelo dono em
> 06/12/2026 · Antes de aprovar, este plano precisa de emenda: o 051226-2 já gera o README do plano por `readme.sh`
> (`051226-2:369-370`) e mudou o caminho do prompt para `frente-<n>/prompt.md` (`051226-2:34`) ·
> Pedido do dono em 05/12/2026: o dev humano que assume uma frente precisa de um plano para ele, e não só do prompt. Em
> linguagem simples, com desenhos, dizendo o que vai mexer no código, no banco e nos serviços (um SMTP, por exemplo), e o
> que depende de ação humana (criar uma coluna no banco de produção, por exemplo). O dono aprovou o formato numa página de
> exemplo, privada: https://claude.ai/artifact/W1fCVKWTQeNgjyxJw1YVD4 (referência do formato; este plano não a abre).

pode sair: sim — proposto, nada executado

## Contexto

**O problema.** O prompt da frente (D14 do 051226-2) é do agente: diz o que escrever, em que ordem, com que regras. O
dev que assume a frente não lê o prompt nem o plano inteiro, e fica sem resposta para o que importa a ele: o que isto
muda na tela, no banco e nos serviços de fora, o que ele mesmo tem de fazer (e o agente nunca fará), como conferir à mão
e como voltar atrás. Hoje não há onde isso morar: o grafo só conhece tarefa de agente (`pecas/scripts/verificar-plano.sh:83-89`
recusa `executor` fora de `sessao|principal|pleno|mecanico`, e `:74` exige `escreve` e `:79` exige `verifica`), então uma
ação como "criar a coluna no banco de produção" fica em prosa, e o condutor passa por cima dela.

**A solução em duas camadas (D1).** O plano é a fonte, para o agente. O **guia** é para o humano, gerado do plano:

```mermaid
flowchart LR
  P["plano (fonte)"] -->|"fatos: script"| G["guia da frente"]
  P -->|"julgamento: ## Para quem executa"| G
  G --> D["dev humano"]
  P --> R["prompt da frente (agente)"]
  H["tarefa executor: humano"] -.->|"espera humano"| D
  D -.->|"diz que fez"| S["sessão roda o confere e marca concluída"]
```

**O que muda no grafo.** A ação humana vira tarefa do grafo (`executor: humano`), e cinco campos opcionais dizem o efeito de
cada tarefa fora do código: `banco:`, `servicos:`, `config:`, `pacotes:` e `permissoes:`.

**Fatos que este plano conferiu com `grep -n` em 05/12/2026 (árvore `frente/otimizacao`).** As linhas de
`verificar-plano.sh` vão mudar com as T-907, T-910 e T-911 do 051226-2 e com a T-1100 do 051226-4: quem executa acha pelo
texto citado, não pelo número.

- Os campos da tarefa que o validador aceita: `verificar-plano.sh:259` (`campo !~ /^(refs|depende|escreve|...`); a atribuição, `:269-275`.
- Os campos obrigatórios e o `executor` inválido: `flush()`, `:72-89`. A regra do `decidir`: `:102-110`.
- A etapa de cada tarefa e a largura que o `limite` e o `motivo_serial` leem: `:470-479` (`largura[etapa[i]]++`).
- A saída: `plano ok:` em `:572`; a linha `executores (abertas/total)` em `:576-578`; as linhas `etapa N:` em `:581-592`; a `retomar` em `:605-621`.
- O `limite` só quebra a linha `etapa N:` e a `retomar` (`:585`, `:619`) e dispara o aviso de mais de 8 (`:291`): não há agente a escalonar na tarefa humana.
- O molde de fixture e o harness: `pecas/scripts/verificar.test.sh:62-96` (`conferir`, `espera` em `<!-- espera: ... -->`), a pasta `pecas/scripts/fixtures/plano/`.
- A etapa devolve `STATUS: concluído | bloqueado | limite` (`pecas/claude/agents/etapa.md:52`, fonte `manutencao/agentes/etapa.md:46`); `tests/etapa.test.py:51` e `:199` fixam essa linha, e o `:222` a muta.
- O aviso no fim da resposta (o Stop) mora em `pecas/claude/hooks/aviso-contexto.py`: `partir()` (`:115`) dá a resposta que acabou, `situacoes()` (`:366`) e `main()` (`:393`) escolhem o que mostrar.
- O hook `aviso-plano.py` roda o validador a cada gravação de `spec/features/*.md` (`pecas/claude/hooks/aviso-plano.py:32-34`): o guia não depende dele.
- A skill: `pecas/spec/SKILL.md:74` (TASKS), `:120` (Executar uma etapa), `:140` (Conduzir a fase).
- Do 051226-2, ainda por escrever: o `prompts.sh` (T-904, frente 0), o `--dados` (T-907) e a pasta do plano. O texto dele ainda diz `prompts/<plano>/<frente>.md` (item 13 de `## Contratos`) e não cita `README.md`; o pedido do dono diz que a pasta do plano passa a ser `<plano>/`, ao lado de `<plano>.md`. **Este plano não fixa o caminho:** o `guias.sh` recebe a pasta do `prompts.sh` (D2), e a T-1402 lê o `prompts.sh` pronto.

## Fora de escopo

- **O guia deste plano e dos planos que já existem.** O `## Para quem executa` é opcional: plano sem ele não gera guia, e
  a saída do validador e do `prompts` fica byte a byte a de antes (AC-1404). Nenhum plano aberto é reescrito aqui.
- **O prompt da frente.** O molde do item 13 do 051226-2 não muda; o guia é outro arquivo, na mesma pasta do plano.
- **Executar a ação humana por agente.** Nunca: nem o `mecanico`, nem o `pleno`, nem a etapa a executam (D4).
- **Os servidores e os ambientes.** O guia diz como subir e voltar atrás, mas o kit não sobe nada, não conecta em banco nem lê segredo.
- **Desenhar o diagrama por modelo.** Os diagramas do grafo saem por script; o do fluxo do usuário é texto do plano, e o validador só confere a forma (D7).
- **Mudar o `--dados`.** É do 051226-2 e do prompt; este plano acrescenta o modo `--guia` (D3).
- **O OpenCode no hook.** O Stop é do Claude Code; no OpenCode a espera aparece no retorno da etapa e na resposta da sessão, sem o aviso (a skill já mede o que cada runtime aninha).

## Decisões

- **D1. Duas camadas.** O plano é a fonte. O guia é gerado e mora na pasta do plano, ao lado de `<plano>.md`:
  `<plano>/frente-<n>/guia.md` para cada frente de 0 a `devs` (a frente 0 também tem dev), ou `<plano>/guia.md` com
  `devs: 1`. O `<plano>/README.md` traz a visão humana do plano inteiro: todas as ações humanas em ordem e o impacto
  resumido. A primeira linha de cada arquivo traz o id, como no prompt: `# Guia da frente <frente>` (a frente é `<plano>` com
  `devs: 1` e `<plano>.<n>` com 2 ou mais, item 2 de `## Contratos` do 051226-2) e `# Visão do plano <plano>`. A segunda
  linha, em citação, é `Gerado por <frentes> prompts <plano>. Não edite: mude o plano e gere de novo.`
- **D2. Quem gera.** Um módulo novo, `pecas/scripts/frentes/guias.sh` (POSIX sh e awk, na pasta que o `maquina.json` já leva
  inteira, item 8 do 051226-2), chamado pelo mesmo `frentes.sh prompts <plano>`: o `prompts.sh` o chama com a pasta que ele já
  calculou para os prompts, e o `guias.sh` não conhece caminho de pasta do plano. Com `devs: 1`, o `prompts <plano>` segue
  dizendo `um dev só: sem prompt` e, havendo `## Para quem executa`, grava também o guia e o README. Entrada do gerador, e só ela
  (a mesma entrada dá o mesmo byte): a saída `--guia` do validador (D3), a seção `## Para quem executa`, e do `convencoes.md` as
  linhas `area`, `banco:` e `integracao:`. Status e nome de dev não entram, como no prompt (D14 do 051226-2).
- **D3. O fato sai por script, o julgamento fica no plano.**
  - **Por script:** o diagrama do caminho das tarefas, as tarefas, os arquivos por área, os efeitos dos campos novos, as ações
    humanas e a ordem. O validador ganha o modo `verificar-plano.sh --guia <plano>`, que só imprime, separado por tabulação e
    sem conferir prompt: `devs <n>`; `limite <n>`; `integracao <branch>`; `bancomodo migracoes|manual|-`; `area <nome> <pastas
    separadas por vírgula>` (do `convencoes.md`, uma linha por área, na ordem do arquivo); e, por tarefa, na ordem do bloco,
    `tarefa <T-NNN> <título sem o status> <status> <etapa> <frente, ou -> <executor> <refs> <depende> <escreve>`; depois, para
    cada campo opcional presente e diferente de `-`, uma linha `campo <T-NNN> <nome> <valor>`, com `nome` em `banco`,
    `servicos`, `config`, `pacotes`, `permissoes`, `faz`, `por_que` e `confere`. Sai 0; sem bloco `plano` ou com ciclo, sai 1.
  - **Campos opcionais novos por tarefa** (o validador confere a forma quando existem; `-` vale como "nenhum"; os itens se
    separam por `;`):
    - `banco:` item = `<operacao> <alvo>` ou `<operacao> <alvo>: <efeito>`; `operacao` é `cria`, `altera`, `remove` ou `dados`;
      `alvo` é `tabela` ou `tabela.coluna`, em `[A-Za-z0-9_.]`. Ex.: `banco: cria usuarios.cpf: guarda o CPF; altera pedidos.status: novo valor pago`.
    - `servicos:` item = `<nome>` ou `<nome>: <para que>`; `nome` em `[a-z0-9_-]`. Ex.: `servicos: smtp: envia o aviso de cobrança`.
    - `config:` item = `<CHAVE>` ou `<CHAVE>: <para que>`, e `<CHAVE> (segredo)` marca o que é segredo; `CHAVE` em
      `[A-Z][A-Z0-9_]*`. **Só a chave, nunca o valor:** item com `=` reprova. Ex.: `config: SMTP_HOST: servidor de e-mail; SMTP_SENHA (segredo): senha do envio`.
    - `pacotes:` item = `<gerenciador> <nome>` ou `<gerenciador> <nome>@<versão>`; sem espaço dentro de `nome`. Ex.: `pacotes: composer symfony/mailer; npm zod@3`.
    - `permissoes:` item = `<permissao>` ou `<permissao> para <perfil>`; `permissao` em `[A-Za-z0-9_.-]`. Ex.: `permissoes: relatorios.ver para gerente`.
    Item vazio, com `<` ou `>`, ou com `TODO` reprova, como os outros campos.
  - **O julgamento** fica na seção `## Para quem executa` do plano, uma subseção por frente (D8).
- **D4. A ação humana é tarefa do grafo.**
  - Forma: `executor: humano`, com `faz:` (a ação, em uma frase), `por_que:` (por que o agente não a faz) e `confere:` (um
    comando que o agente roda depois, ou exatamente `o dev confirma`), sem `escreve` e sem `verifica`. **O nome do campo é
    `por_que`, e não `por que`:** o validador só lê campo `[a-z_][a-z0-9_]*` (`verificar-plano.sh:225`), e um campo com espaço
    cairia em `linha fora do formato no bloco`. `refs` e `depende` valem como nas outras. `possui`, `le`, `contexto` e `prova` são
    opcionais (`-` por padrão). `decidir`, `justificativa_pleno`, `escreve` e `verifica` reprovam. `frente:` vale como nas outras
    (a ação é de uma frente). `faz`, `por_que` e `confere` com placeholder reprovam.
  - **Como o validador a conta.** Entra no cálculo das etapas, pela `depende`: a tarefa que depende de uma humana fica na
    etapa seguinte à dela. **Não ocupa vaga do `limite`:** a largura da etapa (a que o `limite` quebra e o `motivo_serial`
    confere) conta só tarefa de agente; a humana aparece na linha `etapa N:` como `T-NNN(humano)`, fora da contagem do `limite`.
    Conta em `N tarefas`, e a linha `executores (abertas/total)` ganha `humano a/t`. Não entra na regra de "pleno em mais da
    metade das abertas". A dependência de ou para uma tarefa humana dispensa `motivo_depende` (a humana não tem arquivo nem contrato).
  - **A linha `retomar`.** A etapa mais baixa com tarefa aberta de qualquer tipo é de onde se retoma; as de agente aparecem como hoje, e a
    humana aberta aparece no fim, `espera humano: T-NNN — <faz>` (as demais, uma por vez, na ordem do bloco). Etapa só com
    tarefa humana aberta: `retomar na etapa N: espera humano: T-NNN — <faz>`.
  - **O agente nunca a executa.** Quando a próxima tarefa a rodar depende de uma humana aberta, a etapa não a delega e devolve
    `STATUS: espera humano: T-NNN — <faz>`; rodam antes as tarefas da etapa que não dependem dela. A sessão diz isso ao dev no
    fim da resposta, no hook do Stop (D6), onde o usuário age. O dev diz que fez; a sessão roda o `confere:` (ou, sendo `o dev
    confirma`, aceita a palavra dele), marca `[concluida]` e commita só a mudança de status, com o `T-NNN` na mensagem. Se o
    `confere:` falha, diz o que falhou e não marca. O prompt da frente lista essas tarefas em "o que é com o dev" (T-1402).
- **D5. O kit continua genérico; o projeto liga pasta a camada.** O `convencoes.md` do projeto ganha, numa seção nova ("Áreas do
  código e o banco, para o guia"), linhas `area <nome>: <pasta/>, <pasta/>` (ex.: `area banco: database/migrations/`; `nome` em
  `[a-z0-9-]`) e a linha `banco: migracoes|manual`, que diz como o projeto muda o banco. Linha com `<` é ignorada (é a do
  template). O validador lê `<raiz do plano>/spec/convencoes.md`, ou o arquivo de `PRUMO_CONVENCOES` quando a variável existe
  (é como o teste injeta o arquivo); sem o arquivo, não há área e nada avisa. **Aviso, não reprova:** a tarefa que escreve numa
  pasta de uma área cujo nome é `banco`, `servicos`, `config`, `pacotes` ou `permissoes`, sem o campo dessa camada, gera
  `AVISO  <plano>: T-NNN escreve em <pasta> (area <nome>) sem o campo <nome>:`. Com `banco: manual`, a tarefa com `banco:` sem
  nenhuma tarefa humana entre as suas dependências também avisa (alguém precisa aplicar a mudança). Os arquivos que o guia
  agrupa por área vêm dessas mesmas linhas; arquivo fora de toda área vai em "código".
- **D6. O hook do Stop diz a espera.** No `aviso-contexto.py` (já registrado no Stop, sem arquivo novo no `maquina.json`, no
  `settings.json` nem nos testes de manifesto): uma situação nova, **antes** das de contexto, que acha na resposta que acabou
  (`partir()`, texto do assistente e resultado de ferramenta) uma linha que começa por `STATUS: espera humano: T-NNN — ` e
  imprime, em `systemMessage`: `Falta uma ação sua antes de seguir (tarefa T-NNN): <faz>. Quando fizer, diga "feito" aqui.`
  Sem memória de "já mostrado": repete enquanto a resposta traz a linha, porque é o que bloqueia o trabalho. Avisa, nunca
  bloqueia, e toda falha sai com 0 e em silêncio, como o resto do arquivo.
- **D7. Os diagramas são Mermaid.** O validador só confere a forma: o bloco de código `mermaid` existe e a primeira linha de
  conteúdo começa por `flowchart`, `graph` ou `sequenceDiagram`. A documentação diz que o GitHub e o GitLab desenham Mermaid
  sozinhos e que, no VS Code, é preciso a extensão "Markdown Preview Mermaid Support" (`bierner.markdown-mermaid`).
- **D8. O `## Para quem executa`.** Seção do plano, depois de `## Grafo de execução`, com uma subseção por frente: `### Frente <n>`
  para n de 0 a `devs`, ou `### Plano` com `devs: 1`. Cada subseção traz, nesta ordem, cinco rótulos em negrito, cada um na
  própria linha: `**Em uma frase.**`, `**Fluxo do usuário.**` (com um bloco `mermaid`), `**Como conferir à mão.**` (lista
  numerada), `**Subir e voltar atrás.**` (um item por ambiente, no formato `- <ambiente>: subir: <como>; voltar: <como>`) e
  `**Riscos.**` (quatro itens, `- dados pessoais e LGPD:`, `- limites:`, `- custo:` e `- efeito em outras frentes:`, cada um com
  texto: "nenhum" sem dizer por quê não vale). O validador confere a presença, a ordem, o texto não vazio, a forma do Mermaid e o
  `subir:`/`voltar:` de cada ambiente; subseção que sobra ou falta para o `devs` reprova. **Seção ausente passa**, salvo se
  alguma tarefa tem campo novo ou é humana: então reprova (o guia sairia sem julgamento).
- **D9. O guia, na ordem da página de exemplo.** Dez seções, em linguagem de quem chega (nome interno só entre parênteses):
  1. `## Em uma frase` (do plano);
  2. `## O caminho das tarefas` (diagrama do grafo, por script: as tarefas da frente e, tracejadas, as da fundação de que dependem; a humana em forma própria);
  3. `## O fluxo de quem usa` (do plano);
  4. `## O que muda`, por camada, por script: telas e rotas, código por área (D5), banco, serviços de fora, configuração (segredo só marcado), pacotes e permissões;
  5. `## O que é com você`: ação · por que o agente não faz · antes de qual tarefa · como conferir (das tarefas humanas da frente);
  6. `## Antes de começar`, por script: o `assumir`, o branch `frente/<frente>`, as tarefas da fundação de que a frente depende, e o validador;
  7. `## Como conferir que funciona` (do plano, à mão);
  8. `## Subir e voltar atrás` (do plano, por ambiente);
  9. `## Riscos` (do plano);
  10. `## Combinados`, por script: um commit por tarefa, comunicar o que toca outra frente, a espera humana e o "diga feito".
  O `README.md` da pasta traz: a frase do plano (o título), todas as ações humanas em ordem de etapa (frente, ação, por que,
  antes de qual tarefa, como conferir), o impacto resumido por camada (a união dos campos, com a frente) e os links dos guias.
- **D10. A conferência é a do 051226-2 (D15), e cobre os guias.** Um leitor em contexto novo lê só o guia, como um dev novo, e
  lista o que ficou ambíguo; cada dúvida se corrige no plano ou se dispensa com o motivo. O `prompts --conferir` acusa guia
  faltando, velho ou órfão (como o prompt); o `prompts --hash` passa a concatenar, depois dos prompts, os guias das frentes 0 a
  `devs` e o README; sem `## Para quem executa`, o hash é o de antes, byte a byte. Com `devs` 2 ou mais, a linha `Prompts
  conferidos:` carrega esse hash, e o `assumir` a recusa se o hash divergir (nenhuma peça nova). Com `devs: 1`, a linha é `Guia
  conferido: <dd/mm/aaaa> · <hash> · <resultado>` em `## Execução`, e nada a recusa por script.

## Critérios de aceite

#### AC-1400 — A ação humana é tarefa do grafo, e o validador a conta sem ocupar vaga
- Dado um plano com uma tarefa `executor: humano`, com `faz`, `por_que` e `confere`, e sem `escreve` nem `verifica`
- Então o validador sai 0, conta a tarefa em `N tarefas` e na etapa dela (uma depois da dependência), e a linha `etapa N:` a mostra como `T-NNN(humano)` sem consumir vaga do `limite`
- E a tarefa de agente que depende dela vai para a etapa seguinte, e a dependência de ou para a humana passa sem `motivo_depende`
- E a humana com `escreve`, com `verifica`, com `decidir`, sem `faz`, sem `por_que` ou sem `confere`, ou com placeholder, reprova com uma linha por motivo
- E a linha `retomar` mostra `espera humano: T-NNN — <faz>` com a humana aberta, e só ela quando a etapa só tem tarefa humana

Verificação:
1. `sh pecas/scripts/verificar-plano.sh pecas/scripts/fixtures/humano/passa-humano.md | grep -F 'T-1002(humano)'`
2. `sh pecas/scripts/verificar-plano.sh pecas/scripts/fixtures/humano/passa-humano.md | grep -E 'etapa 3: T-1003'`
3. `sh pecas/scripts/verificar-plano.sh pecas/scripts/fixtures/humano/passa-humano-dependencia.md` (a dependência de e para a humana, sem `motivo_depende`, sai 0)
4. `for f in humano-com-escreve humano-com-verifica humano-com-decidir humano-sem-faz humano-sem-por-que humano-sem-confere humano-placeholder; do sh pecas/scripts/verificar-plano.sh pecas/scripts/fixtures/humano/reprova-$f.md >/dev/null && echo "passou: $f"; done | wc -l | grep -qx 0`
5. `sh pecas/scripts/verificar-plano.sh pecas/scripts/fixtures/humano/passa-humano-retomada.md | grep -F 'espera humano: T-1002 — '`

#### AC-1401 — Os campos de camada têm forma fechada, e o segredo nunca entra
- Dado uma tarefa com `banco:`, `servicos:`, `config:`, `pacotes:` ou `permissoes:` na forma do D3
- Então o validador a aceita, e `-` vale como nenhum
- E item de forma inválida (operação fora da lista, alvo com espaço, chave minúscula, pacote sem gerenciador) reprova, com o campo e o item na mensagem
- E `config:` com `=` reprova com a mensagem `só o nome da chave`, e o valor nunca aparece na saída do validador nem do `--guia`

Verificação:
1. `sh pecas/scripts/verificar-plano.sh pecas/scripts/fixtures/humano/passa-campos.md`
2. `for f in banco-operacao banco-alvo servicos-nome config-chave pacotes-sem-gerenciador permissoes-vazia; do sh pecas/scripts/verificar-plano.sh pecas/scripts/fixtures/humano/reprova-campo-$f.md >/dev/null && echo "passou: $f"; done | wc -l | grep -qx 0`
3. `sh pecas/scripts/verificar-plano.sh pecas/scripts/fixtures/humano/reprova-config-com-valor.md | grep -F 'só o nome da chave'; test "$(sh pecas/scripts/verificar-plano.sh --guia pecas/scripts/fixtures/humano/passa-campos.md | grep -c 'hunter2')" -eq 0`

#### AC-1402 — O aviso por área avisa e não reprova
- Dado um `convencoes.md` com `area banco: database/migrations/` e uma tarefa que escreve em `database/migrations/`
- Quando a tarefa não traz `banco:`
- Então o validador sai 0 com `AVISO` dizendo a tarefa, a pasta e o campo
- E com `banco:` na tarefa, ou sem o `convencoes.md`, ou com a linha do template (que traz `<`), não avisa
- E com `banco: manual` e `banco:` na tarefa sem tarefa humana entre as dependências, avisa que alguém precisa aplicar a mudança

Verificação:
1. `PRUMO_CONVENCOES=pecas/scripts/fixtures/humano/convencoes-areas.md sh pecas/scripts/verificar-plano.sh pecas/scripts/fixtures/humano/passa-area-sem-campo.md | grep -F 'AVISO' | grep -F 'database/migrations/'`
2. `PRUMO_CONVENCOES=pecas/scripts/fixtures/humano/convencoes-areas.md sh pecas/scripts/verificar-plano.sh pecas/scripts/fixtures/humano/passa-area-com-campo.md | grep -c AVISO | grep -qx 0`
3. `sh pecas/scripts/verificar-plano.sh pecas/scripts/fixtures/humano/passa-area-sem-campo.md | grep -c AVISO | grep -qx 0` (sem `convencoes.md`)
4. `PRUMO_CONVENCOES=pecas/scripts/fixtures/humano/convencoes-manual.md sh pecas/scripts/verificar-plano.sh pecas/scripts/fixtures/humano/passa-banco-manual-sem-humana.md | grep -F 'alguém precisa aplicar'`

#### AC-1403 — A seção Para quem executa tem forma conferida, e o Mermaid só na forma
- Dado um plano com `## Para quem executa`, uma subseção por frente, com os cinco rótulos do D8
- Então o validador o aceita, e o bloco `mermaid` do fluxo começa por `flowchart`, `graph` ou `sequenceDiagram`
- E reprova subseção que falta ou sobra para o `devs`, rótulo ausente ou fora de ordem, texto vazio, bloco `mermaid` ausente ou de outra forma, ambiente sem `subir:` ou `voltar:`, e risco sem texto
- E o plano com campo novo ou tarefa humana e sem a seção reprova; o plano sem nenhum dos dois e sem a seção passa

Verificação:
1. `sh pecas/scripts/verificar-plano.sh pecas/scripts/fixtures/humano/passa-guia-completo.md`
2. `for f in subsecao-falta subsecao-sobra rotulo-ausente rotulo-fora-de-ordem texto-vazio sem-mermaid mermaid-outra-forma ambiente-sem-voltar risco-sem-texto; do sh pecas/scripts/verificar-plano.sh pecas/scripts/fixtures/humano/reprova-secao-$f.md >/dev/null && echo "passou: $f"; done | wc -l | grep -qx 0`
3. `sh pecas/scripts/verificar-plano.sh pecas/scripts/fixtures/humano/reprova-campo-sem-secao.md | grep -F 'Para quem executa'`
4. `sh pecas/scripts/verificar-plano.sh pecas/scripts/fixtures/humano/passa-sem-secao-sem-campo.md`

#### AC-1404 — Guarda de regressão: plano sem nada novo não muda nem um byte
- Dado todo plano que não usa o executor humano, os campos novos nem a seção
- Então a saída do validador e a do `--dados` são iguais, byte a byte, à de antes desta mudança
- E o `prompts <plano>` e o `prompts --hash <plano>` também, e nenhum guia nem README é gravado
- E a suíte de fixtures de plano que já existia passa sem mudança

Verificação:
1. `sh pecas/scripts/verificar.test.sh` (as fixtures de `pecas/scripts/fixtures/plano/` passam sem edição)
2. `sh pecas/scripts/verificar.test.sh` (caso `regressao-saida`, que compara a saída de `passa-frentes.md` e `passa-paralelo.md` com o texto fixado antes desta mudança, linha a linha, incluindo o `--dados`)
3. `sh pecas/scripts/frentes/guias.test.sh` (caso `sem-secao-nada-muda`: sem a seção, `prompts` e `--hash` iguais aos de antes e nenhum arquivo novo na pasta)

#### AC-1405 — O guia sai por script, completo e sempre igual
- Dado um plano com a seção `## Para quem executa` e devs: 2
- Quando `frentes.sh prompts <plano>` roda
- Então nascem `<plano>/frente-0/guia.md`, `frente-1/guia.md` e `frente-2/guia.md`, com `# Guia da frente <frente>` na primeira linha e as dez seções do D9, na ordem
- E as seções 2, 4, 5, 6 e 10 saem do `--guia` (diagrama Mermaid do grafo, arquivos por área, campos de camada, ações humanas, comandos), e as 1, 3, 7, 8 e 9 saem do texto do plano, sem mudar
- E rodar de novo dá o mesmo byte, e mudar só o status de uma tarefa não muda o guia
- E com `devs: 1` nasce `<plano>/guia.md` (frente `<plano>`), sem pasta de frente

Verificação:
1. `sh pecas/scripts/frentes/guias.test.sh` (casos `guias-duas-frentes`, `guias-um-dev`, `mesmo-byte`, `status-nao-entra`)
2. `test "$(for c in guias-duas-frentes guias-um-dev mesmo-byte status-nao-entra diagrama-mermaid humano-na-secao-5 segredo-so-marcado; do grep -qF -- $c pecas/scripts/frentes/guias.test.sh || echo $c; done)" = ""`
3. `sh pecas/scripts/verificar-plano.sh --guia pecas/scripts/fixtures/humano/passa-guia-completo.md | cut -f1 | sort -u | tr '\n' ' ' | grep -F 'area bancomodo campo devs integracao limite tarefa'`
4. `sh pecas/scripts/frentes/guias.test.sh` (caso `guia-um-dev-sem-pasta-de-frente`: com `devs: 1` nasce `guia.md` e não existe `frente-0/`)

#### AC-1406 — O README traz a visão humana do plano, e a conferência cobre os guias
- Dado o mesmo plano
- Então `<plano>/README.md` traz, em ordem de etapa, todas as ações humanas (frente, ação, por que, antes de qual tarefa, como conferir), o impacto resumido por camada e os links dos guias
- E `prompts --conferir` acusa guia faltando, velho ou órfão como acusa o prompt, e sai 0 quando todos são iguais ao gerado
- E `prompts --hash` muda quando muda o texto de um guia, e sem `## Para quem executa` é o hash de antes
- E o guia não é mudado à mão sem que o `--conferir` acuse

Verificação:
1. `sh pecas/scripts/frentes/guias.test.sh` (casos `readme-acoes-em-ordem`, `readme-impacto`)
2. `sh pecas/scripts/frentes/prompts.test.sh` (casos `guia-falta`, `guia-velho`, `guia-orfao`, `hash-cobre-guia`, `hash-sem-secao-igual`)
3. `test "$(for c in guia-falta guia-velho guia-orfao hash-cobre-guia hash-sem-secao-igual; do grep -qF -- $c pecas/scripts/frentes/prompts.test.sh || echo $c; done)" = ""`
4. `sh pecas/scripts/frentes/guias.test.sh` (caso `guia-editado-a-mao`: o guia mudado à mão faz o `--conferir` sair 1 com `velho`)

#### AC-1407 — A etapa e o condutor esperam o humano, nas fontes e nas geradas
- Dado a próxima tarefa de uma etapa que depende de uma tarefa humana aberta
- Então a etapa não a delega e devolve `STATUS: espera humano: T-NNN — <faz>`, depois de rodar as tarefas da etapa que não dependem dela
- E o condutor, ao receber essa linha, para o laço e a repete ao fim da resposta, sem mandar a etapa seguinte
- E a etapa e o condutor nunca executam a tarefa humana: o texto diz que quem marca `[concluida]` é a sessão, depois do `confere:` ou da palavra do dev
- E as peças geradas estão iguais à fonte nos dois runtimes

Verificação:
1. `python3 manutencao/gerar-agentes.py --verificar`
2. `python3 tests/etapa.test.py` (casos novos: o retorno traz `espera humano`, a etapa não delega a humana, a mutação sem a linha reprova)
3. `python3 tests/etapa.test.py` (caso `condutor-nao-executa-humana`: a etapa e o condutor dizem que quem marca concluída é a sessão)
4. `grep -c 'espera humano' manutencao/agentes/etapa.md manutencao/agentes/condutor.md pecas/claude/agents/etapa.md pecas/opencode/agents/etapa.md pecas/claude/agents/condutor.md pecas/opencode/agents/condutor.md | grep -v ':0'  | wc -l | grep -qx 6`

#### AC-1408 — O Stop diz ao dev a ação que falta, no fim da resposta
- Dado uma resposta que traz a linha `STATUS: espera humano: T-NNN — <faz>`
- Então o aviso ao usuário (`systemMessage`) diz, em linguagem simples, a ação, a tarefa e "diga feito"
- E a mesma resposta sem a linha não gera esse aviso, e o aviso de contexto continua como era
- E hook com transcript ilegível sai 0 em silêncio

Verificação:
1. `python3 pecas/claude/hooks/aviso-contexto.test.py` (casos `espera-humano`, `espera-humano-repete`, `sem-linha-sem-aviso`, `transcript-ilegivel`)
2. `test "$(for c in espera-humano espera-humano-repete sem-linha-sem-aviso transcript-ilegivel; do grep -qF -- $c pecas/claude/hooks/aviso-contexto.test.py || echo $c; done)" = ""`
3. `python3 pecas/claude/hooks/aviso-contexto.test.py` (o caso de palavra proibida de jargão cobre também o texto novo)

#### AC-1409 — A skill e os templates fazem o plano novo nascer com tudo
- Dado a skill `spec` e os templates `feature.md` e `convencoes.md`
- Então a skill manda o plano nascer com os campos de camada, as tarefas humanas e o `## Para quem executa`, e a conferência do guia junto com a dos prompts
- E a skill diz o que a sessão faz na `espera humano`: dizer ao dev, esperar, rodar o `confere:`, marcar e commitar o status
- E o `feature.md` traz o executor `humano`, os cinco campos e a seção, e o `convencoes.md` traz as linhas `area` e `banco: migracoes|manual`

Verificação:
1. `python3 tests/skill-spec.test.py`
2. `grep -q 'executor: humano' pecas/spec/templates/feature.md && grep -q '## Para quem executa' pecas/spec/templates/feature.md && grep -q 'banco: migracoes|manual' pecas/spec/templates/convencoes.md && grep -q '^area banco:' pecas/spec/templates/convencoes.md`
3. `grep -q 'espera humano' pecas/spec/SKILL.md && grep -q 'Para quem executa' pecas/spec/SKILL.md`

#### AC-1410 — A documentação e o CHANGELOG dizem o guia, a ação humana e o Mermaid
- Dado `docs/DOCUMENTACAO.md` e `CHANGELOG.md`
- Então a documentação explica o guia em duas camadas, a tarefa humana, os cinco campos, as linhas de `convencoes.md` e a espera no Stop
- E diz que o GitHub e o GitLab desenham Mermaid sozinhos e que, no VS Code, é preciso a extensão "Markdown Preview Mermaid Support" (`bierner.markdown-mermaid`)
- E o `CHANGELOG.md` tem a entrada sob `## Não lançado`

Verificação:
1. `grep -q 'bierner.markdown-mermaid' docs/DOCUMENTACAO.md && grep -q 'executor: humano' docs/DOCUMENTACAO.md`
2. `grep -q 'duas camadas' docs/DOCUMENTACAO.md && grep -q 'cinco campos' docs/DOCUMENTACAO.md`
3. `awk '/^## Não lançado/{f=1;next} /^## /{f=0} f' CHANGELOG.md | grep -q 'guia'`

## Grafo de execução

```plano
limite: 3
devs: 1
depois: 051226-4-o-contrato-depois-da-aprovacao
justificativa: 8 tarefas; a T-1400 abre sozinha porque o formato do humano e dos campos é o contrato que as outras leem; a etapa 2 tem 3 tarefas em arquivos disjuntos; o gargalo é o validador, que a T-1400 e a T-1401 escrevem em série
motivo_serial: a T-1400 congela a forma do executor humano, dos campos de camada e da linha retomar, que todas as outras leem, e escreve o verificar-plano.sh que a T-1401 também escreve

### T-1400 — O validador: o executor humano, os campos de camada, o aviso por área e a seção Para quem executa [pendente]
- refs: AC-1400, AC-1401, AC-1402, AC-1403, AC-1404
- depende: -
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh, pecas/scripts/fixtures/humano/
- possui: FormaDoHumano, FormaDosCamposDeCamada, LinhaEsperaHumano
- le: -
- contexto: D3, D4, D5, D7 e D8 deste plano; pecas/scripts/verificar-plano.sh (achar por texto: `executor invalido`, `campo !~ /^(refs|depende`, `largura[etapa[i]]++`, `executores (abertas/total)`, `retomar na etapa`; o `--dados` que a T-907 do 051226-2 escreveu é o molde de modo que só imprime); pecas/scripts/verificar.test.sh (`conferir` e o laço de fixtures); pecas/scripts/fixtures/plano/passa-frentes.md como molde de fixture
- prova: os casos dos AC-1400 a AC-1404 passam; um plano sem nada novo sai igual, byte a byte; a mutação que apaga a regra do `=` em `config:` derruba o caso `reprova-config-com-valor`; a mutação que tira a humana da contagem do `limite` derruba o caso `passa-humano`
- verifica: sh pecas/scripts/verificar.test.sh
- executor: pleno
- decidir: trava: o executor humano sem escreve nem verifica e fora da vaga do limite, os campos de camada de forma fechada com o segredo recusado, o aviso por área que não reprova, a forma do Mermaid, a seção que sobra ou falta para o devs, e a saída de plano sem nada novo igual byte a byte
- justificativa_pleno: as fixtures nascem junto com cada regra, na pasta nova fixtures/humano/ que só este plano escreve, e a mesma regra e a mesma saída as leem; separar a repetição das fixtures numa tarefa do mecanico dobraria a leitura do validador sem ganho

### T-1401 — O validador: o modo --guia que imprime os fatos do plano [pendente]
- refs: AC-1405
- depende: T-1400
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh
- possui: SaidaGuia
- le: -
- contexto: D3 deste plano (as linhas do `--guia`, uma por tipo, separadas por tabulação); o modo `--dados` do verificar-plano.sh, escrito pela T-907 do 051226-2, como molde (achar por `--dados`); pecas/scripts/fixtures/humano/passa-guia-completo.md
- prova: `--guia` imprime `devs`, `limite`, `integracao`, `bancomodo`, `area`, `tarefa` e `campo`, na ordem e com os campos do D3, sai 0, e sai 1 sem bloco plano ou com ciclo; nunca imprime valor de config
- verifica: sh pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar-plano.sh --guia pecas/scripts/fixtures/humano/passa-guia-completo.md | cut -f1 | sort -u | tr '\n' ' ' | grep -F 'area bancomodo campo devs integracao limite tarefa'
- executor: mecanico

### T-1402 — O gerador dos guias e do README, chamado pelo prompts [pendente]
- refs: AC-1405, AC-1406
- depende: T-1401
- escreve: pecas/scripts/frentes/guias.sh, pecas/scripts/frentes/guias.test.sh, pecas/scripts/frentes/prompts.sh, pecas/scripts/frentes/prompts.test.sh
- possui: -
- le: SaidaGuia
- contexto: D1, D2, D9 e D10 deste plano; pecas/scripts/frentes/prompts.sh (como o 051226-2 o deixou: onde calcula a pasta, como o `--conferir` compara com o gerado e como o `--hash` concatena); o item 13 de ## Contratos do 051226-2; o `--guia` (T-1401); pecas/scripts/frentes/prompts.test.sh como molde dos casos e do mutante
- prova: os casos dos AC-1405 e AC-1406 passam; o guia de 2 devs tem as dez seções na ordem; o `--hash` muda com um guia mudado e fica igual sem a seção; a mutação que põe o status no guia derruba o caso `status-nao-entra`
- verifica: sh pecas/scripts/frentes/guias.test.sh && sh pecas/scripts/frentes/prompts.test.sh
- executor: pleno
- decidir: código não lido: como o prompts.sh do 051226-2 calcula a pasta do plano, compara o gerado com o salvo no --conferir e concatena o --hash, para o guias.sh entrar nos três sem mudar um byte do que já gera nem do hash do plano sem a seção

### T-1403 — A etapa e o condutor: espera humano, nas fontes e nas geradas [pendente]
- refs: AC-1407
- depende: T-1400
- escreve: manutencao/agentes/etapa.md, pecas/claude/agents/etapa.md, pecas/opencode/agents/etapa.md, manutencao/agentes/condutor.md, pecas/claude/agents/condutor.md, pecas/opencode/agents/condutor.md, tests/etapa.test.py
- possui: RetornoEsperaHumano
- le: LinhaEsperaHumano
- contexto: D4 deste plano; manutencao/agentes/etapa.md:46 (a linha `STATUS:` do retorno) e as regras 4 e 11 da etapa; o condutor que a T-902 do 051226-2 escreveu; tests/etapa.test.py:50-52 e :199-222 (a checagem do retorno e a mutação, que continuam valendo com a linha mais longa); `python3 manutencao/gerar-agentes.py` regera as peças, nunca à mão
- prova: a linha do retorno é `STATUS: concluído | bloqueado | limite | espera humano: T-NNN — <faz>`; a etapa não delega tarefa que depende de humana aberta e devolve a espera depois das que podem rodar; o condutor para e repete a linha; os casos novos do `tests/etapa.test.py` passam e a mutação que tira `espera humano` do retorno reprova
- verifica: python3 manutencao/gerar-agentes.py && python3 manutencao/gerar-agentes.py --verificar && python3 tests/etapa.test.py && python3 tests/agentes.test.py
- executor: mecanico

### T-1404 — O hook do Stop diz a espera ao dev [pendente]
- refs: AC-1408
- depende: T-1403
- escreve: pecas/claude/hooks/aviso-contexto.py, pecas/claude/hooks/aviso-contexto.test.py
- possui: -
- le: RetornoEsperaHumano
- contexto: D6 deste plano; pecas/claude/hooks/aviso-contexto.py:115-132 (`partir`), :366-391 (`situacoes`) e :393-415 (`main`, o laço que imprime o primeiro item não mostrado); pecas/claude/hooks/aviso-contexto.test.py (a função `msg_stop` e o caso das palavras proibidas)
- prova: o caso `espera-humano` imprime o `systemMessage` com a ação, a tarefa e "diga feito"; o `espera-humano-repete` mostra de novo na resposta seguinte; sem a linha, o aviso é o de antes; a mutação que tira a situação nova derruba o caso
- verifica: python3 pecas/claude/hooks/aviso-contexto.test.py
- executor: pleno
- decidir: código não lido: onde a situação nova entra no `situacoes` e no laço do `main` para ir antes das de contexto, sem gravar na memória de já mostrado, e como o `partir` entrega o texto do assistente e o resultado de ferramenta da resposta que acabou

### T-1405 — Os templates: feature.md e convencoes.md [pendente]
- refs: AC-1409
- depende: T-1400
- escreve: pecas/spec/templates/feature.md, pecas/spec/templates/convencoes.md
- possui: FormaDaSecaoParaQuemExecuta
- le: FormaDoHumano, FormaDosCamposDeCamada
- contexto: D3, D4, D5 e D8 deste plano; pecas/spec/templates/feature.md:187-203 (a tabela de campos da tarefa); pecas/spec/templates/convencoes.md:170-214 (a seção Commit e release e a de plano, onde a seção nova entra); a seção de linhas `ci:` e `integracao:` que a T-923 do 051226-2 escreve no `convencoes.md`, como molde de formato de linha
- prova: o `feature.md` traz o executor `humano` com `faz`, `por_que` e `confere`, os cinco campos com um exemplo cada, e a seção `## Para quem executa` com os cinco rótulos; o `convencoes.md` traz a seção "Áreas do código e o banco, para o guia", com `area banco: <pasta das migrações>` (linha de template, com `<`) e `banco: migracoes|manual`
- verifica: grep -q 'executor: humano' pecas/spec/templates/feature.md && grep -q '## Para quem executa' pecas/spec/templates/feature.md && grep -q 'banco: migracoes|manual' pecas/spec/templates/convencoes.md && grep -q '^area banco:' pecas/spec/templates/convencoes.md
- executor: mecanico

### T-1406 — A skill: o plano nasce com campos, ação humana e guia, e a sessão conduz a espera [pendente]
- refs: AC-1409
- depende: T-1402, T-1403, T-1405
- motivo_depende: a skill descreve o que o prompts passa a gerar (T-1402), sem arquivo nem contrato em comum com ele
- escreve: pecas/spec/SKILL.md, tests/skill-spec.test.py
- possui: -
- le: RetornoEsperaHumano, FormaDaSecaoParaQuemExecuta
- contexto: D4, D8, D9 e D10 deste plano; pecas/spec/SKILL.md:74-108 (TASKS), :140-152 (Conduzir a fase, como a T-922 do 051226-2 a deixou); tests/skill-spec.test.py (como ele fixa cada regra da skill, com o mutante)
- prova: a skill manda o plano nascer com os campos de camada, as tarefas humanas e o `## Para quem executa`, e conferir o guia com os prompts; manda a sessão dizer a espera ao dev, rodar o `confere:`, marcar `[concluida]` e commitar o status; o `skill-spec.test.py` fixa cada uma e a mutação que apaga a regra da espera reprova
- verifica: python3 tests/skill-spec.test.py
- executor: mecanico

### T-1407 — A documentação e o CHANGELOG [pendente]
- refs: AC-1410
- depende: T-1402, T-1404, T-1406
- motivo_depende: a documentação descreve o gerador, o hook e a skill prontos, sem arquivo nem contrato em comum com eles
- escreve: docs/DOCUMENTACAO.md, CHANGELOG.md
- possui: -
- le: -
- contexto: D1 a D10 deste plano; docs/DOCUMENTACAO.md (a seção de várias frentes e planos que a T-924 do 051226-2 escreveu; a regra é achar por `frentes.sh`); CHANGELOG.md:7 (`## Não lançado`); a linha de Mermaid do D7, com a extensão `bierner.markdown-mermaid` para o VS Code e a nota de que o GitHub e o GitLab desenham sozinhos; o `pecas/scripts/verificar-documentacao.sh` é modelo de projeto (`# TEMPLATE`) e sai 1 no kit, e a verificação dele saiu em 07/12/2026 (emenda 1 do 071226)
- prova: a documentação explica o guia em duas camadas, a tarefa humana, os cinco campos, as linhas de `convencoes.md`, a espera no Stop e o Mermaid, com as palavras "duas camadas" e "cinco campos"; o `CHANGELOG.md` tem a entrada sob `## Não lançado`
- verifica: grep -q 'bierner.markdown-mermaid' docs/DOCUMENTACAO.md && grep -q 'duas camadas' docs/DOCUMENTACAO.md && grep -q 'cinco campos' docs/DOCUMENTACAO.md
- executor: mecanico
```

## Comunicados

## Execução
