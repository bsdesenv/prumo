# Segunda revisão da `desenv` antes do merge: achados julgados e plano de correção

> 30/11/2026 · kit `prumo` · status: concluído, na `main` em 30/11/2026; a onda 2 em 01/12/2026, na v1.0.0 (CHANGELOG.md, v1.0.0) · branch `desenv` (82 commits à frente da `main`, base `792e428`)
> Relacionado: [revisão para o merge](291126-revisao-para-merge.md) (R1–R16, executada), [instalador por npx](271126-instalador-npx.md), [escolha de modelos por harness](281126-escolha-de-modelos-por-harness.md) e [ajustes de engenharia](281126-ajustes-de-engenharia.md).
> Pronto quando: a onda 0 estiver fechada, a onda 1 corrigida ou adiada com registro neste plano, as decisões D1–D6 respondidas, `sh testar.sh` verde em Python 3.12 e 3.8 e o CI verde na `desenv`.

**Objetivo:** dizer se a `desenv` pode ir para a `main` e, se não puder, o que corrigir antes, em ordem e com a prova de cada correção. Esta revisão vem depois da [primeira](291126-revisao-para-merge.md) e não refaz o que ela fechou. Ela olha a branch inteira de novo, inclusive os 8 commits posteriores à primeira revisão: seletor de modelos, roteiros de problemas, ajuda sob o título e mapa de devs.

---

## 1. Veredito

**Não levar à `main` ainda.** A base é boa: o desenho planejar/executar é limpo, a suíte é grande e a revisão anterior foi aplicada. Mas três pontos bloqueiam:

- **S1:** o primeiro `npm publish` levaria ao registro público versões antigas de peças com termos da lista proibida.
- **S2:** a trava de genérico, que deveria barrar esse vazamento, deixa passar qualquer linha que também tenha o endereço do kit.
- **S3:** as superfícies públicas do pacote apontam para um repositório privado, e a história desse repositório não pode ser aberta como está.

Fora isso, 16 correções baratas (onda 1) resolvem quatro tipos de problema:

- perda de escolha gravada;
- falha no meio da execução sem relato;
- perguntas que não saem;
- uma apresentação que quebra no terminal.

---

## 2. Método

**Lido por inteiro:**

- as entradas `bin/prumo.mjs`, `instalar.py`, `remover.py` e `problemas.py`;
- os 11 módulos de `instalador/` e o diff do `atualizar.py`;
- os hooks `pre-commit` e `aviso-kit`, o diff do `verificar-plano.sh`, o `gerar-historico.py`, o `gerar-agentes.py` e o `verificar-versao.sh`;
- os dois workflows, o `maquina.json`, o `package.json`, os templates de feature e de roteamento e a `spec/SKILL.md`.

**Rodado:**

- a suíte inteira em Python 3.12 e 3.8;
- uma instalação não interativa e uma interativa, num pseudo-terminal de 100×40;
- uma segunda instalação sobre a primeira e uma remoção, simulada e real;
- `npm pack --dry-run`;
- a trava de genérico sobre o histórico empacotado e sobre a história do git;
- cenários de falha: permissão negada, `NO_COLOR`, worktree, sequências de tecla e locale.

**Julgado:** cada achado passou por um agente juiz independente, que recebeu só a alegação e os caminhos, sem a conclusão. Foram 5 juízes por área (segurança e dados, fluxo, UX/UI, arquitetura, processo SDD) e 1 juiz cruzado para os achados novos que os juízes trouxeram.

- **47 alegações julgadas:** 38 da revisão e 9 achados novos trazidos pelos juízes de área, que foram ao juiz cruzado. Resultado: 45 confirmadas, 1 plausível (S27) e 1 refutada como bug (seção 10).
- **3 achados novos do juiz de segurança**, conferidos à parte: S2 com uma lista de termos falsa num repositório de teste, S25 pela leitura do código e a história de S3 pelo próprio `docs/LEIA-ME.md`, que já diz que ela "guarda marcas e nomes".

**O que os juízes corrigiram nas alegações:**

- Em J4-F, trocar `docs/` por `docs/plans/` não resolve, porque o kit também grava `docs/sql`, `docs/testes` e `docs/mortos`. A correção de S14 é outra.
- O prompt do `atualizar` vai ao stderr, não ao stdout.
- O `desconfig` aparece como `git config --unset …`, não cru.
- Três números de linha estavam errados; os deste plano saíram de `grep -n` em cada arquivo.

**Cobertura e limites:**

- Os harnesses (cerca de 6 mil linhas) foram rodados, não lidos linha a linha.
- `DOCUMENTACAO.md`, `COMO-REPLICAR.md`, `ATUALIZAR.md` e `CHANGELOG.md` foram conferidos por amostra, nos trechos que o código toca.
- Os planos e as fixtures não foram revisados como produto.
- Os testes manuais rodaram com `HOME` temporário, porque o `instalar` escreve em `~/.claude/projects` e o `remover` em `~/backups-ia`.

---

## 3. Estado medido

| Item | Resultado |
|---|---|
| Commits à frente da `main` | 82. A `main` não andou desde a base: o merge não tem conflito |
| Diff | 227 arquivos, +19.052 / −561 |
| Suíte | 47/47 harnesses verdes em Python 3.12 e em 3.8, cerca de 7 min cada |
| CI na `desenv` | verde nos 4 últimos pushes |
| Tarball (`npm pack --dry-run`) | 475 arquivos, 1,38 MB (4,56 MB aberto), dos quais 287 são objetos de histórico (305 num clone limpo) |
| Publicação | nada publicado: a última tag é `v1.5.1`, e o `publicar.yml` ainda não está na `main` |
| Repositório no GitHub | privado; o pacote declara `access: public` (`package.json:20`) |

---

## 4. O que está bom (não mexer)

- **Planejar puro, executar separado.** Os módulos devolvem ações, o `acoes.executar` aplica, e o `--simular` usa o mesmo texto. Rodar de novo não reescreve o que já está certo.
- **A suíte é grande e entra sozinha pelo nome.** O validador de plano tem fixture nos dois sentidos para cada regra nova de frentes, e a suíte roda nas duas versões de Python do CI. As provas de regressão da revisão anterior seguem verdes.
- **Agentes com fonte única.** `agentes/` mais o frontmatter por runtime, com o `--verificar` no `tests/agentes.test.py`: a cópia não deriva da fonte.
- **Remover conservador.** Reconhece o que é do kit pelo blob, deixa o que é do usuário como pendência e grava o backup antes de apagar.
- **Publicação sem segredo guardado.** OIDC, actions pinadas por SHA, tag conferida contra a `main` e portão de versão.

---

## 5. Decisões do dono

| # | Pergunta | Recomendação |
|---|---|---|
| D1 | O repositório fica privado ou abre? Hoje banner, resumo, README do pacote, `repository` e `DOCUMENTACAO.md` apontam para ele (S3) | **Fica privado na v1.6.0.** Tirar o endereço das superfícies públicas e apontar para a página do pacote. Abrir só num repositório novo com história limpa, como projeto próprio. Sem esta decisão não há tag |
| D2 | O `docs/` inteiro continua no `.gitignore` do time? | **Agora, S14:** não planejar `docs/` quando o projeto já versiona arquivo lá. **Depois:** contrato por subpasta (`docs/plans`, `docs/sql`, `docs/testes`, `docs/mortos`) em vez de `docs/` |
| D3 | O `instalar` sai 0 quando o `atualizar` interno deixa pendência? | **Manter 0**, que é o contrato documentado (`docs/DOCUMENTACAO.md:1319`) e testado. Ação que **falhou** sai diferente de 0 (S6). `--estrito` fica opcional (S39) |
| D4 | A avaliação de comportamento roda antes do merge? | **Sim**, com o custo aprovado: US$ 10,14 a suíte inteira, ou US$ 3,29 só o caso de plano, mais um caso novo com `devs: 2` (S17). Se não rodar, registrar a dispensa e o motivo neste plano |
| D5 | Quem trabalha sozinho responde "quantos devs" em toda feature? | **Não.** Padrão de projeto em `convencoes-processo.md`: com padrão 1, grava `devs: 1` sem perguntar e cita na apresentação. O validador continua estrito (S36) |
| D6 | O painel de abertura de 16 linhas sai em todo comando? | **Só no `instalar` em TTY.** Nos outros casos, uma linha com nome, versão e operação (S20) |

**Respostas do dono (30/11/2026):**

- **D1:** fica privado na v1.6.0 (caminho a). Abrir é projeto próprio.
- **D4:** roda só o caso de plano, mais o caso novo com `devs: 2`.
- **D2, D3, D5 e D6:** o dono delegou ("faça o que um sênior faria"). Valem as recomendações da tabela.

---

## 6. Onda 0 — bloqueadores

### S1 — O pacote público leva versões antigas das peças com termos proibidos

**Problema.** O `gerar-historico.py` roda no `prepack` e grava em `historico/objetos/` todo blob que cada peça do manifesto já teve no git (`gerar-historico.py:37`, `:82`). O `package.json` publica `historico/` (`:34`) como pacote público (`:20`). Nenhuma etapa confere esse histórico:

- a trava de genérico só olha o índice (`scripts/kit/verificar-generico.sh:83`);
- o CI roda só a camada de padrões, porque não tem a lista;
- o `publicar.yml` vai do `testar.sh` ao `npm stage publish` (`:45`) sem trava.

Com o repositório privado, o histórico das peças sairia por um canal público, e o que sai não se recolhe.

**Evidência.** A trava do próprio kit rodou sobre cada par (origem, blob), com o blob no caminho de origem e com o `verificar-generico.permitidos`. Ela acha 20 ocorrências de termo da lista local, em 19 blobs de 4 peças:

| Peça | Ocorrências |
|---|---|
| `spec/consumo/SKILL.md` | 9 |
| `claude/medir-consumo.test.py` | 6 |
| `hooks/versionamento.test.sh` | 3 |
| `hooks/pre-commit` | 2 |

A camada de padrões (e-mail e pasta pessoal) não acha nada. A versão atual de cada peça está limpa: os 19 blobs só existem na história, que já está na `main`.

**Correção.**

1. O `gerar-historico.py` passa cada blob pela trava, nas duas camadas e no caminho de origem. Blob histórico com achado não entra no pacote e sai listado; blob atual com achado derruba o `prepack`. A consequência é aceitável: o projeto com aquela cópia antiga vê `editada` em vez de `defasada`, e o roteiro `editada` resolve.
2. Como o CI não tem a lista, o portão roda na máquina de quem lança, antes da tag: um modo `--historico` na trava, no checklist de "Lançar uma versão" do `docs/LEIA-ME.md`. Opcional: guardar a lista como segredo do Actions, gravada num arquivo temporário do job, para a trava rodar também antes do `npm stage publish`.
3. No `tests/empacotamento.test.sh`, um blob histórico com e-mail real plantado não entra no tarball. É a camada de padrões, que roda no CI.

**Arquivos.** `gerar-historico.py`, `scripts/kit/verificar-generico.sh`, `.github/workflows/publicar.yml`, `docs/LEIA-ME.md`, `tests/empacotamento.test.sh`, `tests/gerar-historico.test.py`.

**Aceite.** A trava sobre o `historico/` gerado sai 0 com a lista local, e o tarball não tem nenhum dos 19 blobs.

### S2 — A exceção da trava isenta a linha inteira

**Problema.** O `permitido()` (`scripts/kit/verificar-generico.sh:112-122`) aceita a linha inteira se a ERE da exceção casar em qualquer ponto dela. A regra `*:` do endereço do kit libera toda linha que contenha o endereço, junto com o que mais estiver nela.

**Evidência.** Num repositório de teste, com uma lista falsa, a linha `linha com <termo> sozinho` dá 1 achado. A mesma linha com `github.com/bsdesenv/prumo` no fim dá 0.

**Correção.** Na exceção, apagar da linha só o trecho que a ERE casou e buscar os termos de novo no resto. Fixture nos dois sentidos em `tests/verificar-generico.test.sh`.

**Por que bloqueia.** A correção de S1 depende de uma trava que não deixa passar o que estiver ao lado do endereço.

### S3 — Repositório privado e pacote público (decisão D1)

**Problema.** Várias superfícies públicas apontam para o repositório privado, o que dá 404 a quem instala pelo npm:

- o painel (`instalador/ui.py:304`);
- o resumo (`instalar.py:395`, `remover.py:177`);
- o README (`:76` e `:81`, mais os 14 links relativos, que o npmjs.com resolve pelo `repository`);
- o `repository` do `package.json:17`;
- a `docs/DOCUMENTACAO.md:197`, que vai no pacote.

O README também cita, na linha 81, um repositório irmão que é privado.

O [plano do npx](271126-instalador-npx.md) pede o repositório público antes do publish (linha 477), mas a história não pode ser aberta como está:

| Na história | Achados |
|---|---|
| Arquivos | 1.397 ocorrências de termo em 39 caminhos; 114 linhas distintas com termo que não é o nome público, em 34 caminhos |
| Nomes de caminho | 4 casam com a lista |
| Mensagens de commit | 9 achados de termo em 8 commits (todos na `main`) e 77 marcas de ferramenta de IA |

**Caminhos.**

- **(a)** Manter privado e tirar o endereço das superfícies públicas: painel, resumo, README do pacote, `repository` e `DOCUMENTACAO.md`.
- **(b)** Abrir num repositório novo, com história limpa (ou depois de um `git filter-repo`), e passar a trava de novo antes.

**Recomendação.** (a) para a v1.6.0. (b) é projeto próprio, com plano próprio.

---

## 7. Onda 1 — antes do merge

### S4 — O `kit.json` perde os modelos gravados quando um só papel muda

**Problema.** O `_kitjson` (`instalador/acoes.py:129`) mescla `opcionais`, `git` e `modelos` só no primeiro nível (`:137`). Mas `modelos` tem dois níveis (`{runtime: {papel: id}}`), e o `gravaveis` (`instalador/respostas.py:442`) só grava o que veio de flag ou do terminal.

**Evidência.**

- **Antes:** o projeto tem `principal=opus`, `leve=haiku` e `pleno=sonnet` gravados.
- **Rodando:** `instalar --etapa modelos --modelo claude:leve=sonnet --sem-perguntas`.
- **Depois:** o `kit.json` fica só com `{"claude": {"leve": "sonnet"}}`. Na rodada seguinte, o resumo mostra "principal pendente", e um pleno que era `opus` volta calado ao padrão no resumo e no plano.

O arquivo do agente fica intacto, porque `_pode_gravar` preserva o valor do projeto.

**Correção.** Mesclar `modelos` por runtime: `{rt: {**atual.get(rt, {}), **v} for rt, v in valor.items()}` sobre o atual.

**Prova.**

- `tests/instalar-acoes.test.py`: a mescla funciona em dois níveis.
- `tests/instalar.test.py`: uma flag parcial preserva os outros papéis, e o `remover` continua reconhecendo o agente gravado pelo kit.

### S5 — A caixa final e as pendências quebram no terminal

**Problema.** O `ui.pendencias` (`instalador/ui.py:329`) usa `recuo=len(frente)`, e a frente leva o `onde`. No Claude, o `onde` é o caminho absoluto da memória (`instalador/pendencias.py:127`). Com isso, as continuações viram uma coluna de cerca de 10 caracteres. Em seguida, o `ui.caixa` envolve de novo o que já veio envolto e cresce até a palavra mais longa (`:207`).

**Evidência.**

| Onde | Largura da caixa "Instalação concluída" |
|---|---|
| Pipe de 80 colunas | 168 a 173 colunas |
| Terminal de 100 colunas | 258 colunas, e o terminal quebra a caixa |
| Pipe de 80, com o caminho de um projeto comum | 91 colunas |

**Correção.**

- Recuo fixo (`N. `) e `onde` numa linha própria.
- `~` no lugar do HOME, e caminho quebrado em `/` quando não cabe.
- `caixa` sem reenvolver linha que já vem na largura.

**Prova.**

- `tests/ui.test.py`: com `onde` longo, nenhuma linha passa da largura.
- `tests/instalar.test.py`: numa instalação Claude em pipe, a largura máxima fica em até 80.

### S6 — Falha no meio da execução: mensagem errada, estado parcial sem relato, backup escondido

**Problema.** No `instalar` (`instalar.py:574-580`):

- qualquer exceção vira "o atualizar.py --aplicar falhou", com o roteiro `atualizar-falhou`, que diz "a instalação terminou";
- o `JSONDecodeError` vira "kit.json ilegível", venha de onde vier;
- o `acoes.executar` (`instalador/acoes.py:221`) não trata erro por ação: o que já foi escrito fica e não é listado;
- Ctrl-C durante a execução sai em traceback.

No `remover` (`remover.py:311`), o mesmo tipo de erro termina em traceback no meio da remoção. O caminho do backup nunca aparece, porque só sai na conclusão.

**Evidência.**

- **`instalar`, `.claude` em modo 555:** sai "o atualizar.py --aplicar falhou: PermissionError …", com código 1. A essa altura, `kit.json`, `spec/features` e `docs/plans` já foram escritos.
- **`remover`, `.claude/agents` em modo 555:** traceback em `_apaga`, com 121 de 126 arquivos já apagados e sem o caminho do `.tgz`.

**Correção.**

- O `executar` captura `OSError` e `CalledProcessError` por ação e devolve `falhou: [(ação, motivo)]`.
- O `instalar` e o `remover` imprimem `✗ ação  motivo`, param e fecham com o resumo do que foi aplicado e do que falhou. O roteiro sai do tipo da ação.
- O `remover` imprime o caminho do backup **antes** de apagar.
- `Spinner.stop()` vai para um `finally`, e Ctrl-C na execução sai 130 com "interrompido: N ações aplicadas".
- Junto, corrigir o `ui.etapas` (`instalador/ui.py:249`). Nele, o parâmetro `erro` sombreia a função `erro`, e o tipo "erro", que é documentado, levanta TypeError. É esse tipo que o `✗` vai usar.

**Prova.**

- `tests/instalar.test.py` e `tests/remover.test.py`, com permissão negada no meio.
- `tests/ui.test.py`, com o tipo "erro".

### S7 — O `remover` decide se há terminal pela preferência de cor

**Problema.** O `remover.py:284` decide se há terminal para confirmar com `ui.em_tty(sys.stderr)`, que é falso com `NO_COLOR` ou `TERM=dumb` (`instalador/ui.py:68`). O roteiro `remover-sem-terminal` então empurra para `--sem-perguntas`, que remove sem confirmar.

**Evidência.** Num terminal real com `NO_COLOR=1`, sai "sem terminal para confirmar", com código 2. Com `TERM=dumb`, o mesmo.

**Correção.**

- Decidir por isatty de stdin e de stderr (`ui.em_terminal`); o `em_tty` fica só para a cor.
- Com `TERM=dumb`, usar o `confirmar()` de linha (`remover.py:138`), que hoje nunca é alcançado.

**Prova.** `tests/remover.test.py` num pty, com `NO_COLOR=1` e com `TERM=dumb`.

### S8 — `--reconfigurar --etapa modelos` não pergunta nenhum modelo

**Problema.** Três coisas se somam:

- com `--reconfigurar`, os runtimes do `kit.json` não são fixados (`instalador/respostas.py:275`);
- sem a etapa `maquina`, a pergunta de runtimes não sai (`:352`);
- os modelos só se perguntam quando há `valor["runtimes"]` (`:376`).

Além disso, a contagem de passos usa `detectados(proj)` (`:360`), e a montagem das perguntas usa `valor`.

**Evidência.**

- O `resolver` com `etapas=[modelos]` e `reconfigurar` não faz nenhuma pergunta.
- No terminal, `--reconfigurar --etapa modelos` vai direto ao "Seguir".
- Com `etapas=[modelos, ignorar]`, a primeira pergunta sai "(4/5)".

**Correção.**

- Com `reconfigurar` e sem `maquina`, usar `anteriores["runtimes"]` para os modelos.
- Contar e montar as perguntas a partir da mesma lista.

**Prova.** `tests/instalar-cli.test.py`: as três perguntas saem, e a numeração começa em 1 sem saltar.

### S9 — O instalador recusa modelos válidos do Claude Code

**Problema.** O `modelos.aceita` (`instalador/modelos.py:71`) só aceita `haiku`, `sonnet` e `opus` (`:24`) ou um id `claude-…`.

**Evidência.**

- `--modelo claude:pleno=inherit` e `--modelo claude:leve=fable` saem com código 2.
- A documentação atual do Claude Code aceita no `model` de um subagente: `sonnet`, `opus`, `haiku`, `fable`, o id completo ou `inherit`.
- No `/model`, também `opusplan`, as variantes `[1m]`, `best` e nomes de provedor.

**Correção.**

| Papel | Valores aceitos |
|---|---|
| leve e pleno | os aliases (com `fable`), `inherit` e os ids |
| principal | os mesmos, mais `opusplan`, `[1m]` e `best` |

- Id de provedor (Bedrock, Vertex) entra com aviso; valor desconhecido vira aviso, não bloqueio.
- O seletor oferece `fable`.
- Sem degrau conhecido, não há aviso de degrau.

**Prova.** `tests/modelos.test.py`.

### S10 — Sequências de tecla cancelam a instalação ou marcam tudo

**Problema.** O `_ler_tecla` (`instalador/terminal.py:57`) trata `ESC O` como Esc e lê só um byte depois de `ESC [` (`:65-67`).

**Evidência.**

| Sequência | De onde vem | Leitura atual | Efeito |
|---|---|---|---|
| `\x1bOA` | seta em modo de aplicação; também F1 e Home | "cancela" | sai com código 130 |
| `\x1b[1;2A` | Shift+↑ | 'outra', 'outra', 'numero:2', 'todos' | marca todas as opções da seleção múltipla |

**Correção.**

- Ler a sequência CSI ou SS3 até o byte final (0x40–0x7E).
- Mapear A e B para cima e baixo, e ignorar o resto.
- Esc só cancela quando vem sozinho.

**Prova.** `tests/terminal.test.py`, alimentando a leitura por um pipe.

### S11 — O plano parece feito, e o projeto em dia parece com problema

**Problema.**

- **Plano:** o plano (`instalar.py:299`) passa `feito=True` e sai com `✓` e a barra enchendo antes de qualquer escrita.
- **Segunda execução:** o que já estava no lugar sai com `!`, que é o glifo de pendência (`instalar.py:328`, `:287`).
- **Contador:** aparece duas vezes por linha ("copia 1/12 … 1/12").
- **Unidades:** o plano conta entradas ("38 previstas") e o resumo conta arquivos ("115 aplicadas").

**Evidência.** Numa segunda execução, num projeto em dia, saem 16 linhas com `!` e um "✓ 0 ação(ões) aplicadas".

**Correção.**

| Glifo | Quando |
|---|---|
| `✓` | escrito agora |
| `·`, esmaecido | já estava |
| `!` | só pendência real |

- O plano usa um glifo de futuro, sem barra.
- O contador aparece uma vez, e a unidade é a mesma no plano e no resumo.
- Um projeto em dia vira uma linha só.

**Prova.** `tests/instalar.test.py`: a segunda execução sai sem `!`, e o plano sai sem `✓`.

### S12 — O seletor perde o alinhamento

**Problema.** O `_linhas` (`instalador/terminal.py:120`) passa cada linha de opção por `ui.envolver`, que colapsa espaços.

**Evidência.**

- `ui.envolver("│    ○ OpenCode", largura=80)` devolve `['│ ○ OpenCode']`.
- No terminal, a opção sem cursor perde a coluna do ponteiro, e a lista pula ao mover.
- Rótulo e dica ficam colados ("custo medidor…").

**Correção.**

- Não envolver as linhas de opção: cortar com "…" o que passa da largura.
- Pôr dois espaços antes da dica.

**Prova.** `tests/terminal.test.py`: todas as opções com o rótulo na mesma coluna.

### S13 — O `instalar` lê o `atualizar` pelo texto, e a pendência mostra o cabeçalho

**Problema.** O `instalar` chama `atualizar.main()` no mesmo processo, com `sys.argv` forjado e `sys.stdout` trocado (`instalador/acoes.py:195`). Depois disso:

- conta as peças por regex no texto (`instalar.py:380`);
- faz da primeira linha não vazia da saída a causa da pendência (`instalar.py:589`), e essa linha é sempre o cabeçalho.

**Evidência.** Com uma peça do kit editada no projeto, a pendência diz "Pendência do atualizar: atualizar: kit v1.5.1-…, projeto … em …". A peça editada não aparece.

**Correção pequena, agora.**

- `main(argv=None)` e um `resultado` estruturado, preenchido pelo `main`: aplicadas, pendentes por estado e caminho, e código.
- O `instalar` lista as peças pendentes.

A biblioteca de peças fica para S31.

**Prova.**

- `tests/instalar.test.py` com peça editada: a pendência cita o caminho.
- O teste que fixa o regex (`tests/instalar-acoes.test.py:298-301`) passa a conferir o `resultado`.

### S14 — `docs/` no `.gitignore` do time, com `docs/` já versionado (decisão D2)

**Problema.** O `maquina.json` põe `docs/` em `ignorar.time`, e isso vai ao `.gitignore` do time mesmo com `--ignorar maquina`. Com `docs/` já versionado, o `instalador/git.py:176-185` sugere `git rm --cached -r docs/`, e a frase "Continue a instalação" entrega isso ao agente.

Isso conflita com duas coisas:

- o `verificar-documentacao`, que lê `docs/dev` e `docs/uso`;
- a regra "o kit é o hóspede" (`COMO-REPLICAR.md:109`).

Trocar por `docs/plans/` não resolve: o kit também grava `docs/sql`, `docs/testes` e `docs/mortos` (`spec/templates/convencoes-processo.md:53-55`).

**Evidência.** Num projeto com `docs/uso` rastreado, rodando `--ignorar maquina` sem `--versionar`, o plano traz `.gitignore: docs/`, e as pendências trazem o `git rm --cached -r docs/`.

**Correção, agora.** Com arquivo rastreado em `docs/` e `versionar` sem resposta, não planejar `docs/` e trocar a sugestão do `git rm` por "responda `--versionar docs` ou `ambos`". O resto fica para D2.

**Prova.** `tests/instalar-git.test.py`.

### S15 — Worktree: duas regras para o mesmo fato

**Problema.** Três lugares checam o git de jeitos diferentes:

- o `respostas.trava_livre` (`instalador/respostas.py:118`) lê `.git/hooks`;
- o `git._trava` usa `--git-common-dir`;
- o `atualizar.py:544` testa `isdir(.git)`.

**Evidência.** Num worktree:

- o `trava_livre` dá verdadeiro e a pergunta da trava sai, mas o `_trava` responde "Já há hook em uso";
- o `atualizar` pula a escolha nova de versionar.

**Correção.** Uma função só, por `git rev-parse --git-common-dir` e `--show-toplevel`.

**Prova.** `tests/instalar-git.test.py` e `tests/atualizar.test.py`, num worktree.

### S16 — O aviso de versão nova manda quem usa npx ler um arquivo que não tem

**Problema.** O `avisar` (`claude/hooks/aviso-kit.py:103-110`) diz "Para atualizar: ATUALIZAR.md do kit" também na porta npm, onde não há kit clonado.

**Evidência.** Num projeto com `porta: npm` e um `npm` falso respondendo uma versão nova, a mensagem cita o `ATUALIZAR.md`.

**Correção.**

- Na porta npm, dar o comando `npx prumo@<versão> atualizar --aplicar`.
- O "o que mudou" aponta para onde o usuário consegue ler, o que depende de D1.

**Prova.** `claude/hooks/aviso-kit.test.py`.

### S17 — A mudança de comportamento do agente não passou pela avaliação (decisão D4)

**Problema.** O `docs/LEIA-ME.md:77-80` exige avaliação para mudança de comportamento do agente. A branch muda:

- a `spec/SKILL.md`, com as frentes e o mapa `dev_<n>`;
- o `roteamento.md`;
- os agentes regenerados (commit `797d34c`): o navegador do OpenCode, `BLOQUEIO` virando `BLOCKED` e a verificação do `mecanico`.

Nada disso foi avaliado:

- a última rodada é de 13/11/2026;
- o [plano de modelos](281126-escolha-de-modelos-por-harness.md) registra, na linha 101, que a avaliação não rodou;
- o commit `0d66fd5` ajustou o caso `plano-lista-desejos` para o prompt já dizer `devs: 1`.

**Correção.** Com o custo aprovado:

1. Rodar `estimar`. Pelo `estimar --anterior`, custa US$ 10,14 a suíte inteira, ou US$ 3,29 só o caso de plano.
2. Rodar `rodar` e `comparar` contra a rodada de 13/11.
3. Criar um caso novo com `devs: 2`.
4. Registrar o resultado neste plano.

### S18 — `--simular` no terminal simula uma instalação que não existe

**Problema e evidência.**

- **Fora do TTY:** `--simular` sem `--runtimes` sai com código 2 (`instalar.py:541-544`).
- **No TTY:** o comando segue, porque o `--simular` nunca pergunta, e simula uma instalação sem runtime nenhum. A checagem usa `terminal` em vez de `interativo`.
- **Resumo:** o `resumo_escolhas` (`instalar.py:228`) mostra "custo sim · rodapé sim" mesmo sem Claude nos runtimes.

**Correção.**

- Usar `not interativo` na checagem.
- No resumo, custo e rodapé saem como "—" sem Claude, e "pendente" sem runtimes.

**Prova.** `tests/instalar-cli.test.py`.

### S19 — Reabrir escolhas pelo `atualizar` roda a instalação inteira

**Problema.** O `--escolhas` promete "sem aplicar as copias" (`atualizar.py:844`). Mas o `escolhas_na_atualizacao` (`:538`) chama `instalar.py --reconfigurar`, e esse instalar:

- roda as quatro etapas, inclusive a ação `atualizar` (`instalador/copias.py:53`);
- mostra um segundo painel;
- imprime a frase "cole no agente" no meio da atualização.

**Correção.**

- **Agora:** corrigir o texto do help, e o `instalar` não imprime a frase final quando quem chama é o `atualizar`.
- **Depois (S31):** perguntas no mesmo processo, com `terminal.confirmar`.

**Prova.** `tests/atualizar.test.py`.

---

## 8. Onda 2 — antes da primeira publicação

Esforço: P até 1 h, M meio dia, G mais que isso.

| ID | Achado | Correção | Esforço |
|---|---|---|---|
| S20 | O painel de 16 linhas sai em toda execução do `instalar` e do `remover`, também em pipe (em ASCII), e no `atualizar` em TTY, duas vezes quando ele reabre as escolhas. No `remover`, "O QUE O KIT ENTREGA" aparece antes de apagar | Painel só no `instalar` em TTY (D6). Nos outros casos, uma linha `prumo v1.6.0 · remoção` | P |
| S21 | Jargão na tela. O plano do `remover` lista cerca de 177 ações cruas (`apaga`, `pasta-fora`, `linha-fora`) antes do "Remover?". As pendências do `remover` saem como "passo kit", "passo memoria" e "passo spec", com `$MEM/…`. As do `instalar` citam "passo N do COMO-REPLICAR.md", que quem usa npx não conhece. O catálogo do `maquina.json` não tem acento ("rodape", "so", "codigo", "portao"). A ajuda da pergunta de módulos repete a dica de cada opção e o rodapé de teclas | Verbos legíveis, agrupados por pasta e com contagem. Categoria no lugar de "passo". `~` no lugar do HOME. Acentuar o catálogo. Ajuda enxuta. Depende de S32 para a categoria | M |
| S22 | O seletor de modelos do OpenCode lista 53 opções sem filtro por digitação. O `opencode models` roda antes da primeira pergunta, mesmo para quem vai escolher só Claude, e a numeração sai "(1/11)" e depois "(2/8)" | Filtro por digitação, agrupado por provedor. Listar os modelos só depois de escolher o OpenCode. Primeira pergunta sem total | M |
| S23 | Cancelar não dá retorno: "não" no "Seguir" sai com código 0, calado, e Esc sai com 130 e uma linha em branco. O `remover` diz "nada removido" | Imprimir "instalação cancelada: nada foi escrito" | P |
| S24 | `prumo atualizar --help` mostra "usage: atualizar.py" e texto sem acento (`atualizar.py:836`). No clone, o painel do `instalar` diz v1.6.0 e o `atualizar` grava `v1.5.1-96-g…` no `kit.json` | `prog="prumo atualizar"` e texto acentuado. Uma regra só para a versão, igual nos três comandos | P |
| S25 | Backup do `remover`. A pasta e o temporário são criados fora do `try` (`remover.py:102`, `:110`): HOME sem escrita dá traceback, e o docstring promete None. A `pasta-fora` entra recursiva no tar: 803 entradas para 172 nomes. Com `--memoria`, a memória, que é 0700 na origem, vai para um tgz 0644 numa pasta 0755 | Tudo dentro do `try`. `recursive=False` na pasta. Pasta 0700 e tgz 0600 | P |
| S26 | O `kit_modificado` (`instalar.py:107`) e o `atualizar.sujas()` leem o `--porcelain` sem `-z`, e nome com espaço ou acento escapa. Também ignoram o código de saída do git e devolvem `[]` em erro (`instalar.py:126`): falham abertos | `--porcelain -z`, conferir o código de saída e falhar fechado | P |
| S27 | Há 12 `open()` de texto sem `encoding=` no `atualizar.py` (por exemplo `:868` e `:1036`). Num locale latin-1, o `kit.json` gravado vira ilegível para o `instalar`. Plausível, com gatilho raro | `encoding="utf-8"` em todos | P |
| S28 | O `testar.yml` usa actions por tag (`:22`), sem `permissions:` e sem `persist-credentials: false` | Igual ao `publicar.yml` | P |
| S29 | Código morto e texto velho. Em `instalar.py:523`, `terminal` sombreia o módulo. O `cabecalho` recebe `runtimes` sempre `None`. O `resolver(kit, …)` não usa `kit`. `TEXTOS["opcionais.release"]` não é usado. O docstring do topo de `ui.py` e o de `respostas.py:16-17` estão velhos. `instalador/remocao.py:199` tem 17 espaços no meio da expressão. O README diz `Seguir? [S/n]` (`:66`) e `Remover? [s/N]` (`:97`), mas no TTY são seletores, e manda para um "passo 1 de Instalar" que não existe (`:160`). Os comentários de `bin/prumo.mjs:2-3` e `:99` dizem que só instalar e atualizar vão ao Python | Limpar e alinhar o texto ao comportamento | P |
| S30 | `docs/plans/271127-instalador-ux-remocao.md` e `271127-2-instalador-experiencia.md` codificam 27/11/2027. O índice diz 2026 | `git mv` para `271126-…` e atualizar as 5 referências (índice, `281126-trio-cli-experiencia.md` e `verificar-generico.permitidos`). Rodar `verificar-links.py docs/plans/*.md`, porque sem argumento ele não confere `docs/plans` | P |

---

## 9. Onda 3 — depois do merge

Refatoração com teste de caracterização antes. Nenhum destes itens muda o comportamento.

| ID | Achado | Correção | Esforço |
|---|---|---|---|
| S31 | O `atualizar.py` tem 1.045 linhas (eram 533), e o `main` tem 207. Mistura diagnóstico e merge, `settings.json`, migração, perguntas, interface e ambiente. O pacote `instalador/` importa o script de topo por `importlib` em três lugares (`instalar.py:107`, `instalador/acoes.py:195`, `instalador/remocao.py:37`), e o `atualizar` chama o `instalar` por subprocesso: é um ciclo. A recursão só para porque, com o stdout capturado, `em_terminal()` dá falso | Biblioteca `instalador/pecas.py`, com blob, histórico, nome, sujas, diagnosticar e aplicar devolvendo dados. O `atualizar.py` vira casca de linha de comando, e as perguntas passam para o mesmo processo. Ajustar o teste de mutação de `tests/remocao.test.py:246` | G |
| S32 | A apresentação quebra o texto da ação no primeiro espaço para tirar rótulo e valor (`instalar.py:272`). O roteiro das pendências sai de substring do texto humano (`instalar.py:345`): a trava sem resposta vira `hooks-path`, e o `git rm --cached` fica sem id. No `remover`, a categoria vai no campo `passo`. O alinhamento de coluna é por linha, não pelo plano | Ação com `rotulo` e `alvo`. Pendência com `problema` (o id) e `categoria`, preenchidos onde ela nasce. Padding calculado sobre o plano inteiro | M |
| S33 | Duplicações. Quatro funções são byte a byte iguais no `instalar.py` e no `remover.py`. Há três `_git` iguais e o `HOOKS_PATH` duas vezes. O caminho da memória é calculado em três lugares. A varredura de pastas aparece em cinco lugares, e a regra de opcional e requer em três. Há cinco noções de "terminal" e três perguntas de sim ou não. A deriva já existe (S15) | `instalador/comum.py` e um `pode_perguntar()` comum ao `instalar` e ao `remover` | M |
| S34 | O `respostas.resolver` tem 226 linhas e 5 closures. As condições de versionar, ignorar e trava se repetem (`instalador/respostas.py:329` e seguintes, `:393`), com acesso a `passos[...]` por índice. O `na_raiz_git` roda 9 vezes, e há 13 subprocessos por execução | Uma lista de perguntas que serve à contagem e à montagem. `na_raiz` e `trava_livre` calculados uma vez | M |
| S35 | O `gerar-historico.py` é ferramenta do kit e está na raiz | Mover para `scripts/kit/`. Atualizar o `prepack` e o `tests/raiz.test.py` | P |
| S36 | O validador reprova grafo pendente sem `devs`, com uma mensagem que se contradiz ("falta devs … (1 e o padrao)", `scripts/projeto/verificar-plano.sh:307`). Quem trabalha sozinho responde "1" em toda feature | Padrão de projeto (D5). Mensagem do validador corrigida | P |
| S37 | Com `devs` de 2 ou mais, a linha "retomar" e as ondas olham o grafo inteiro: depois de compactar, o agente vê tarefa da outra frente. A skill filtra pela frente, então o dano é ruído | Com 2 ou mais devs, "retomar" e as ondas por frente | M |
| S38 | O mapa `dev_<n>` é gravado quando cada dev assume a frente. Dois devs em branches paralelas inserem no mesmo ponto, e o merge conflita | Preencher o mapa inteiro no TASKS, num commit na base antes das branches. Na branch, só ler | P |
| S39 | Não há saída distinta para "concluído com pendência" (D3) | `--estrito`, opcional, sem mudar o padrão | P |

---

## 10. Julgados sem ação

- **`TERM=dumb` no `instalar`.** Foi refutado como bug. O `instalar` cai no modo linha e funciona. Só o `remover` erra (S7).
- **Teclas digitadas antes de o seletor aparecer.** O `tty.setraw` usa TCSAFLUSH e descarta essas teclas. É defensável: evita responder às cegas uma pergunta que ainda não apareceu, sobretudo as confirmações. Manter e documentar.
- **Código de saída 0 com pendência do `atualizar`.** É o contrato documentado e testado (D3).

---

## 11. Matriz de testes de regressão

Cada prova tem de falhar com a correção revertida. Sem isso, a guarda não é guarda.

| ID | Prova | Harness |
|---|---|---|
| S1 | Blob histórico com e-mail real plantado fica fora do tarball; a trava sobre o `historico/` sai 0 com a lista local | `tests/empacotamento.test.sh`, `tests/gerar-historico.test.py` |
| S2 | Linha com termo e endereço do kit é acusada; linha só com o endereço passa | `tests/verificar-generico.test.sh` |
| S4 | Flag de um papel preserva os outros no `kit.json`; o `remover` ainda reconhece o agente | `tests/instalar-acoes.test.py`, `tests/instalar.test.py` |
| S5 | Nenhuma linha da saída passa da largura, em pipe e em pty de 100 colunas | `tests/ui.test.py`, `tests/instalar.test.py` |
| S6 | Permissão negada no meio: `✗` com o motivo, resumo do que foi aplicado, roteiro certo, backup impresso antes de apagar; `ui.etapas` com o tipo "erro" | `tests/instalar.test.py`, `tests/remover.test.py`, `tests/ui.test.py` |
| S7 | Pty com `NO_COLOR=1` e com `TERM=dumb` mostra a confirmação | `tests/remover.test.py` |
| S8 | `--reconfigurar --etapa modelos` faz as três perguntas; a numeração começa em 1 sem saltar | `tests/instalar-cli.test.py` |
| S9 | `fable` e `inherit` aceitos por papel; valor desconhecido vira aviso | `tests/modelos.test.py` |
| S10 | `ESC O A` move para cima; `ESC [1;2A` não marca nada | `tests/terminal.test.py` |
| S11 | A segunda execução sai sem `!`; o plano sai sem `✓` | `tests/instalar.test.py` |
| S12 | Todas as opções com o rótulo na mesma coluna | `tests/terminal.test.py` |
| S13 | Com peça editada, a pendência cita o caminho dela; sem regex no texto | `tests/instalar.test.py`, `tests/instalar-acoes.test.py` |
| S14 | Com `docs/` rastreado e versionar sem resposta, sem a linha `docs/` e sem `git rm` | `tests/instalar-git.test.py` |
| S15 | Num worktree, a pergunta da trava e o `_trava` concordam, e o `atualizar` oferece a escolha nova | `tests/instalar-git.test.py`, `tests/atualizar.test.py` |
| S16 | Porta npm: o aviso traz o comando `npx` | `claude/hooks/aviso-kit.test.py` |
| S18 | `--simular` sem runtimes sai com código 2 no TTY; o resumo mostra "—" sem Claude | `tests/instalar-cli.test.py` |
| S19 | `--escolhas` sem a frase "cole no agente"; o help diz o que acontece | `tests/atualizar.test.py` |

---

## 12. Ordem de execução

1. **S2, depois S1:** a trava certa antes de passá-la no histórico. Junto, a decisão D1 (S3).
2. **S4:** perda de escolha gravada.
3. **S6 e S7:** falha no meio e confirmação do `remover`.
4. **S5, S11 e S12:** apresentação.
5. **S8, S9, S10 e S18:** perguntas e teclado.
6. **S13, S14, S15, S16 e S19:** integração e políticas.
7. **S17:** avaliação, com o custo aprovado (D4).
8. **Onda 2 antes da tag `v1.6.0`; onda 3 depois do merge.**

Cada passo segue a mesma rotina:

- implementar;
- rodar o harness específico;
- rodar `sh testar.sh` em 3.12 e em 3.8;
- fazer um commit por correção, sem linha de coautoria.

Correção de código não vai no mesmo commit de atualização de plano.

---

## 13. Portão de merge

- [x] S1 e S2 corrigidos, com prova que falha sem a correção.
- [x] D1 respondida, e S3 aplicada conforme a resposta (o `repository` fica: ver a seção 17).
- [x] S4–S19 corrigidos, ou adiados com motivo registrado neste plano.
- [x] D2–D6 respondidas.
- [x] Avaliação rodada e comparada (S17), ou dispensa registrada.
- [x] Trava de genérico verde na árvore e no `historico/` gerado, com a lista local.
- [x] `sh testar.sh` verde em Python 3.12 e 3.8.
- [x] Instalação provada pelo tarball (`npm pack`, depois `npx ./<tarball gerado> instalar` num projeto vazio), e atualização a partir da v1.5.1 (`tests/migracao.test.sh`).
- [x] CI verde nas duas rodadas da `desenv`, conferido pelo `gh` (run 46509961171, no `913d738`).
- [x] `git diff --check` limpo e diff final revisado: sem segredo, sem caminho de máquina e sem marca de ferramenta de IA.
- [x] Decisão do dono registrada neste plano. O merge não é automático: o dono pediu o merge em 30/11/2026, depois da conferência do que ele leva e da reescrita da autoria (seção 17).

---

## 14. Fora de escopo

- Propagar o corpo de agente a projeto já instalado (o B5 do plano de ajustes).
- Abrir o repositório (D1, caminho b): tem plano próprio.
- Reescrever o instalador. As ondas 0 a 2 corrigem sem trocar o desenho, e a onda 3 reorganiza sem mudar o comportamento.
- Publicar a versão. A publicação continua sendo tag na `main`, stage e 2FA, depois do portão.

---

## 15. Anexo: como reproduzir

Rode tudo com `HOME` temporário: o `instalar` escreve em `~/.claude/projects`, e o `remover` em `~/backups-ia`.

```bash
K=$PWD                                   # raiz do kit
export HOME=$(mktemp -d)
P=$(mktemp -d) && git -C "$P" init -q && git -C "$P" -c user.name=t -c user.email=t@exemplo.invalid commit -q --allow-empty -m i

# S4: o kit.json perde os modelos
python3 "$K/instalar.py" --projeto "$P" --runtimes claude --sem-perguntas \
  --modelo claude:principal=opus --modelo claude:leve=haiku --modelo claude:pleno=sonnet
python3 "$K/instalar.py" --projeto "$P" --etapa modelos --modelo claude:leve=sonnet --sem-perguntas
python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['modelos'])" "$P/spec/_fontes/kit.json"
# {'claude': {'leve': 'sonnet'}}

# S5 e S11: a largura da caixa e os glifos da segunda execução
python3 "$K/instalar.py" --projeto "$P" --runtimes claude --sem-perguntas --ignorar maquina --versionar nenhum > saida.txt 2>&1
awk '{ if (length($0) > m) m = length($0) } END { print m }' saida.txt    # bem acima de 80
grep -c '^  ! ' saida.txt                                                  # linhas "já no lugar" marcadas com !

# S7: o remover num terminal real, com NO_COLOR
NO_COLOR=1 script -qec "python3 $K/remover.py --projeto $P" /dev/null      # "sem terminal para confirmar", código 2

# S10: sequências de tecla
K="$K" python3 - <<'PY'
import os, sys; sys.path.insert(0, os.environ["K"])
from instalador import terminal
for seq, n in ((b"\x1bOA", 1), (b"\x1b[1;2A", 4)):
    r, w = os.pipe(); os.write(w, seq); os.close(w)
    print(seq, [terminal._ler_tecla(r) for _ in range(n)])
PY
# b'\x1bOA' ['cancela']   e   b'\x1b[1;2A' ['outra', 'outra', 'numero:2', 'todos']

# S2: a exceção isenta a linha inteira (lista falsa, num repositório de teste)
R=$(mktemp -d) && git -C "$R" init -q && echo termoproibidoxyz > "$R/lista" && git -C "$R" config prumo.termos "$R/lista"
cp "$K/verificar-generico.permitidos" "$R/"
echo 'linha com termoproibidoxyz' > "$R/a.md"
echo 'linha com termoproibidoxyz e github.com/bsdesenv/prumo' > "$R/b.md"
git -C "$R" add -A && (cd "$R" && sh "$K/scripts/kit/verificar-generico.sh")  # acusa a.md e não acusa b.md
```

**S1.** Para cada entrada de `historico/pecas.json`, monte um repositório temporário com o blob de `historico/objetos/` no caminho de origem e com o `verificar-generico.permitidos`. Rode a trava com a lista local e conte os achados por peça, sem imprimir os trechos.

---

## 16. Histórico de execução

| Data | O que mudou | Prova |
|---|---|---|
| 30/11/2026 | Segunda revisão da `desenv`: 47 alegações julgadas por 5 juízes de área e 1 juiz cruzado, mais 3 achados novos conferidos à parte; plano criado | 47/47 harnesses em 3.12 e 3.8; reproduções no anexo e nas seções de cada achado |
| 30/11/2026 | Decisões do dono: D1 fica privado, D4 só o caso de plano mais um com `devs: 2`; D2, D3, D5 e D6 delegadas, com a recomendação | `7a4d076` |
| 30/11/2026 | Onda 0: S2 (a exceção cala só o trecho), S1 (histórico pela trava, com `scripts/kit/historico-retido`) e S3 (painel, resumos, README e DOCUMENTACAO sem o endereço) | `08610b7`, `89c3557`, `fac352f`, `ef56860`, `e5013ab`; mutação de S2 e S1 vermelha; `--historico` com a lista sai 0; o tarball sem nenhum dos 19 blobs |
| 30/11/2026 | Onda 1: S4, S6, S7, S5, S11, S12, S10, S8, S18, S9, S13, S14, S15, S16 e S19, um commit cada, na ordem da seção 12 | `91e8aaa` a `5f9fa3c`; cada prova falha com a correção revertida |
| 30/11/2026 | S17: o caso de plano e o caso novo `plano-frentes-lista-desejos` (`devs: 2`), só no Claude, uma repetição, opus e xhigh como em 13/11 | Os dois passam, a US$ 1,55 no total. O de plano mantém o veredito de 13/11 (3/3 a US$ 1,03–1,12; agora 1/1 a US$ 0,76, nos mesmos 11 turnos). O novo passa na primeira, a US$ 0,79. O OpenCode e o resto da suíte não rodaram (D4) |
| 30/11/2026 | Marcação da escolha múltipla em `[✓]` e `[ ]`, a pedido do dono | `afd164f`; o par no pty e no desenho, a cor, o contador e as dicas alinhadas |
| 30/11/2026 | Documentação sincronizada: o CHANGELOG com todas as mudanças visíveis, a DOCUMENTACAO e o README | `1fbbfd9` |
| 30/11/2026 | Conferência do que o merge leva, com a lista local: árvore, 616 blobs novos da história no caminho de cada um, nomes de caminho e mensagens | Árvore, nomes e mensagens limpos. Os 26 achados da história são 15 no `verificar-generico.permitidos`, por desenho, e 11 na linha do link do repositório irmão em versões antigas do README, que só existe na história |
| 30/11/2026 | Autoria: os 109 commits da `desenv` saíam como "Dev Teste", a identidade de teste do arquivo que o `/etc/environment` aponta em `GIT_CONFIG_GLOBAL`. Reescritos para a autoria do dono, com a identidade dele gravada no global e no `.git/config` local | `filter-branch` só de autor e committer: mesma árvore, data e mensagem em cada commit; CI verde no `f4fe336` |
| 30/11/2026 | Merge na `main` por fast-forward, a pedido do dono | CI da `main` conferido pelo `gh` |
| 30/11/2026 | Push da `desenv` e CI | As duas rodadas verdes no `913d738`: Python 3.8 no ubuntu-22.04 e 3.12 no ubuntu-24.04 |
| 30/11/2026 | Portão: suíte em 3.12 e 3.8, trava na árvore, nas mensagens de `main..HEAD` e no histórico, `diff --check`, e instalação pelo tarball num projeto vazio | 47/47 nos checkpoints `eccafdf`, `5344ec6` e `5f9fa3c`; `npx --package=<tarball> prumo instalar` sai 0, com 115 arquivos e `atualizar` em dia |
| 01/12/2026 | Autoria: o commit de 20/11 que ficara como "Dev Teste" na `main` foi reescrito para o dono, a pedido dele. Os 130 commits seguintes ganharam hash novo, e as 9 citações de hash nos planos foram trocadas pelo novo no mesmo passo. Push forçado da `main` e da `desenv`, com `--force-with-lease`, e backup do repositório antes | Árvore igual a menos das 9 citações; nenhum "Dev Teste" na `main` nem na `desenv`; as tags não contêm o commit e não mudaram |
| 01/12/2026 | Escolha única sem bolinha, a pedido do dono: só o `❯` e a opção em destaque | `a2e6062`; o desenho sem `●`/`○` e o destaque com cor, vermelhos com o código antigo |
| 01/12/2026 | Onda 2, um commit por item: S30 `52a6a76`, S28 `ed2f077`, S27 `fe288ab`, S26 `42b13a6`, S25 `bc01d58`, S24 `c54e04e`, S23 `37a4a83`, S29 `8e1fb56`, S20 `10bb293`, S22 `fcccd06`, S21 `caf4ecd` e `afe752f` | Cada prova nova falha com a correção revertida, menos as estruturais (S29, S30). Suíte em 3.12 e 3.8: 48/48 no `42b13a6`, 49/49 no `fcccd06` e no `afe752f` |

---

## 17. Desvios e achados da execução

**Onde a execução saiu do plano, e por quê:**

- **S3, o `repository` fica no `package.json`.** A publicação confiável do npm exige que o `repository.url` bata exatamente com o repositório do GitHub (docs.npmjs.com/trusted-publishers). Sem ele, a publicação por OIDC quebra. Com o repositório privado, o npm não gera proveniência. A DOCUMENTACAO registra as duas coisas. Os links relativos do README continuam abrindo no repositório, e uma linha avisa que os mesmos documentos vêm no pacote. O nome do repositório irmão ficou sem endereço, com uma exceção da trava só para o nome.
- **S1, o histórico retido fica com o hash.** O plano previa a versão retida virando `editada`. Mas o hash não revela conteúdo, então ele continua no `pecas.json`: a cópia igual a uma versão retida segue `defasada` e se atualiza sozinha, e só a base do merge daquela versão sai do pacote. A regra é "falha até listar": versão antiga com achado para o gerador até o hash entrar no `historico-retido`, que é versionado. Por isso o pacote do CI, sem a lista, sai igual ao da máquina de quem lança.
- **S1, sem a lista como segredo no CI.** O `tests/publicacao.test.sh` barra `secrets.` no `publicar.yml`, e publicar sem segredo guardado é decisão de desenho. O portão fica na máquina de quem lança.
- **S2, uma trava a mais.** A trava recusa com saída 2 a exceção que casa a linha vazia ou que tem `.*` na ponta. As duas devolveriam o furo, e a do mockup do plano já tinha `.*` nas pontas.
- **S5, a pendência que cabe fica numa linha.** O `onde` vai sozinho na primeira linha só quando a pendência não cabe. O `envolver` passou a quebrar depois de `/` todo caminho que não cabe. Só o nome sem `/` faz a caixa crescer.
- **S6, o `atualizar` é um programa inteiro.** Qualquer exceção dele é falha da ação. Nas outras ações, só `OSError`, `CalledProcessError` e `ValueError` viram falha, e o resto é bug e sobe.
- **S9, conferido na documentação do Claude Code.** No agente valem `haiku`, `sonnet`, `opus`, `fable`, `inherit` e ids. Na sessão valem os mesmos, mais `best`, `opusplan`, `default` e `[1m]`. O valor do outro papel e o erro de digitação de um alias são recusados com o motivo. Nome de provedor ou gateway entra com aviso.
- **S14 vale para `spec/` e `docs/`.** Os dois dependem da mesma escolha de versionar.

**Achados novos, corrigidos na execução:**

- **A correção de S2 achou um caso real.** A linha do README com o link do repositório irmão só passava porque estava ao lado do endereço liberado.
- **Com a mescla antiga do S4, o `remover` também perdia** o reconhecimento do agente e do `opencode.json` gravados pelo kit.
- **O `npm pack` pula o `prepack` quando o `~/.npmrc` tem `ignore-scripts = true`,** como na máquina de quem lança. Ele empacota o `historico/` que estiver na pasta, e a prova do tarball pegou um pacote velho, que o `instalar` recusou como kit alterado. O portão do checklist passou a ser o próprio `python3 gerar-historico.py` (`e5013ab`).

**A autoria dos commits.** O `/etc/environment` da máquina, que o root gravou em 13/11, aponta o `GIT_CONFIG_GLOBAL` para o `~/.config/git/config`, e o git passa a ignorar o `~/.gitconfig`, onde está a identidade do dono. O arquivo apontado tinha uma identidade de teste ("Dev Teste", com e-mail de exemplo), e todo commit feito pelo agente saía com ela. Agora a identidade do dono está no arquivo global e no `.git/config` local deste clone. Recriado o container, o local protege este repositório, mas o global volta ao que a montagem gravar: a correção de raiz é na montagem do ambiente. O commit de 20/11 que ficara como "Dev Teste" na `main` foi reescrito em 01/12/2026 (seção 16).

**Onda 2, onde a execução saiu do plano:**

- **S21, a categoria sem o resto do S32.** A pendência ganhou `categoria` onde nasce, e no `remover` também o `problema`, o id do roteiro. No `instalar`, o id ainda sai do texto, como o S32 descreve: fica para a onda 3. A ajuda da pergunta de extras já estava enxuta desde a rodada das perguntas em linguagem simples.
- **S22, o filtro vale para toda escolha única com mais de 10 opções.** "decidir depois" aparece com qualquer filtro, e Backspace apaga o filtro antes de voltar à pergunta anterior.
- **S23, o "cancelar" do menu já avisava** desde a volta nas perguntas. Faltavam o Esc e o Ctrl-C, no `instalar` e no `remover`.
- **S24, no clone vale o `git describe`.** O `package.json` de um clone já traz a versão que ainda não saiu.
- **S25 também no `atualizar`.** O backup dele fazia o `chmod` depois de escrever; agora nasce `0600`. A repetição no tar vinha também do `.gitignore`, que entrava uma vez por linha tirada.
- **S26, os falsos dos testes passaram a cumprir o contrato.** Os `atualizar.py` falsos não tinham `GIT` nem `alteradas`, e o `except AttributeError` antigo engolia a falta. O experimento do `tests/atualizar.test.py` passou a copiar o `instalador/` inteiro para o clone.
- **S27 em todo o kit, não só no `atualizar.py`:** 43 `open()` em 12 arquivos. A prova lê o código, porque o Python 3.7+ força UTF-8 no locale C, e a máquina de teste nem sempre tem um locale latin-1.
- **S29, o texto de `opcionais.custo` também não era usado.** Os itens do README já tinham sido corrigidos antes.

**Pedido do dono durante a execução:** a marcação da escolha múltipla (`◉` e `○`) era difícil de ler. Ele preferiu um X ou um check e escolheu, entre três desenhos, `[✓]` e `[ ]`. O marcado sai em verde, e o desmarcado, esmaecido fora do cursor. O rodapé conta os marcados, e as dicas se alinham (`afd164f`).

