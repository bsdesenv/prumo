<!--
TEMPLATE. Gerar em spec/_IAdoc/AMBIENTE-IA.md, no ULTIMO passo do COMO-REPLICAR.

Por ultimo de proposito: este documento descreve o que foi realmente instalado.
So da pra escrever depois que tudo existe.

Tres regras ao preencher:

1. DESCREVA O QUE EXISTE, nao o template. Se o projeto nao tem um segundo runtime,
   apague as colunas e secoes dele. Doc que descreve peca inexistente e pior que
   nenhuma doc: ensina errado e ninguem confia no resto.
2. A SECAO 5 (exemplo do comeco ao fim) NAO e lacuna de preencher, e trabalho de
   escrita. Pegue uma tarefa plausivel deste sistema, com nomes de arquivo reais
   deste repositorio, e percorra as etapas. Exemplo generico nao ensina nada.
3. NAO PASSE DO TAMANHO DESTE MODELO. O que nao couber vira link para o arquivo
   que ja diz aquilo (a spec/, o script, o harness), nunca copia. Quem delegar a
   escrita a um agente da o teto no prompt: sem teto, uma instancia saiu com 52 KB
   contra os 36 deste modelo, e custou 236 chamadas de agente.

Apagar este bloco de comentario ao gerar.
-->

# O ambiente de IA do <NOME DO PROJETO>

> Documento único. Se você chegou agora e vai usar IA para programar neste projeto, leia daqui até o fim uma vez. Depois volte só nas tabelas.
>
> Última revisão: <DD/MM/AAAA>.

---

## 1. O que você precisa entender antes de tudo

Três ideias sustentam o resto. Se você entender só isso, já consegue trabalhar.

**Primeira: a IA não sabe nada do projeto sozinha.** Todo modelo começa cada conversa em branco. O que ele "sabe" é o que alguém colocou na frente dele, em arquivo de texto. Não existe mágica: existe um conjunto de arquivos `.md` que são lidos e viram contexto.

**Segunda: cada informação tem um dono só.** A mesma regra escrita em dois lugares vira duas versões, e a desatualizada é sempre a que alguém vai ler. Por isso cada coisa aqui mora num lugar e os outros apontam para ele.

**Terceira: nada disso é versionado.** Todo o material de IA está fora do controle de versão. Ele vive só na máquina de quem programa. <!-- Dizer POR QUE, e ser honesto: decisao propria, ou restricao vinda de fora (a instituicao nao autorizou uso de IA, o cliente proibiu, a politica do time). A razao muda o que se pode fazer a respeito.
   Este e o caso padrao do kit. Se o projeto versiona a camada de IA, trocar esta ideia pela verdade
   dele e apagar o paragrafo seguinte, o backup da secao 9 e a regra 4 da secao 7. -->

Isso tem um preço que convém encarar de frente: sem versionamento não há histórico, não há diff, não há revisão e não há recuperação. Perder a máquina é perder a `spec/`, as skills, os agentes, os hooks e a memória de uma vez. O único antídoto disponível é backup, e por isso ele não é opcional: `spec/_fontes/backup.sh`, cobrado pela checagem 7B do `spec-analyze`.

---

## 2. O mapa em 30 segundos

<!-- Ajustar o diagrama ao que existe. Apagar caixa de peca que o projeto nao tem. -->

```
                     ┌──────────────────────────────┐
   você pede  ─────► │        CLAUDE.md             │  carregado SEMPRE
                     │  (~150 linhas, só ponteiros) │
                     └──────────────┬───────────────┘
                                    │ aponta para
              ┌─────────────────────┼─────────────────────┐
              ▼                     ▼                     ▼
      ┌───────────────┐   ┌──────────────────┐   ┌────────────────┐
      │    spec/      │   │      skills      │   │   MCPs         │
      │ o QUE o       │   │  procedimentos   │   │  olhos e mãos  │
      │ produto é     │   │  sob demanda     │   │  no sistema    │
      └───────────────┘   └──────────────────┘   └────────────────┘

              executa quem?
              ┌──────────────────────┬──────────────────────┐
              ▼                      ▼                      ▼
          <runtime A>            <runtime B>           <subagentes>

              e as travas mecânicas, que não dependem do modelo lembrar:
              ┌──────────────────────────────────────────────────┐
              │  <hook 1>    <o que barra>                        │
              │  commit-msg  barra código sem a spec junto        │
              └──────────────────────────────────────────────────┘
```

---

## 3. As peças, uma a uma

### 3.1 Os runtimes

<!-- Uma coluna por runtime instalado. Se so houver um, vira lista. -->

| | `<runtime A>` | `<runtime B>` |
|---|---|---|
| Modelos | `<modelos e quando usar cada um>` | `<idem>` |
| Lê o `CLAUDE.md`? | | |
| Tem skills? | | |
| Tem memória? | | |
| Tem MCPs? | | |
| Vê imagem? | | |

A escada tem três degraus: **leve** (tela, leitura e edição fechada), **médio** (sessão, revisão e trabalho padrão) e **pleno** (decisão, arquitetura e debug difícil). No OpenCode a sessão é o médio e o `small_model` é o leve; no Claude Code a sessão é o forte da máquina. **O nome do modelo não é o degrau:** o "pro" do provedor pode ser mais caro e mais fraco que o "flash" da geração seguinte; benchmark, preço e inclusão mensal decidem.

**Por que mais de um?** `<o motivo real: custo, disponibilidade, preferencia. Se so houver um runtime, apagar esta secao inteira.>`

### 3.2 `CLAUDE.md`, a porta única

Único arquivo carregado **em todo turno**. Por isso é curto e quase só ponteiro. Cada linha ali custa token em toda mensagem, para sempre.

**Um conteúdo, dois nomes.** `AGENTS.md` é symlink para o `CLAUDE.md`: o Claude Code procura um nome, o OpenCode e os outros runtimes procuram o outro, e cada um carrega o mesmo texto uma vez. Não repetir o arquivo na linha `instructions` do `opencode.json`: o OpenCode já o lê sozinho, e com a linha ele entra duas vezes em todo turno.

Contém: onde achar cada coisa, a seção **Operação barata** com as sete regras de economia, stack e comandos, checklist com uma linha por regra, skills, agentes e MCPs, as travas que mudam decisão com os harnesses, estilo de output. A medição que sustenta a economia está na 3.10, e cada trava, na 3.7.

A **Operação barata** é a que decide a conta do mês, e é contraintuitiva: o caro é o número de vezes que o agente fala com o servidor, não o texto que ele escreve. Cada ida relê o contexto inteiro, e o contexto só cresce dentro da sessão. Daí as duas regras que valem mais que todas as outras somadas: **chamadas independentes vão na mesma resposta**, e **terminou a tarefa, `/clear`**. Com as sessões curtas, sobe o peso do que sobra: o preâmbulo, pago em toda chamada, e a saída, quase toda raciocínio (3.10).

**Não contém**, de propósito: regra de negócio detalhada, convenção de código completa, inventário. Isso está na `spec/`.

### 3.3 `spec/`, o contexto do produto

O coração. É o que faz uma sessão nova saber onde está.

| Arquivo | Responde |
|---|---|
| `produto.md` | O que o sistema é: domínio, perfis, módulos, entidades, ambiente |
| `regras.md` | O que é **inviolável** |
| `convencoes.md` | Como codar aqui |
| `convencoes-processo.md` | Estilo de plano e parecer, os dois artefatos, onde vai cada arquivo novo. Lido na fase de plano, não na de código |
| `roteamento.md` | Quanto processo, qual executor, e o registro das descalibrações |
| `glossario.md` | Termos do domínio, principalmente os que se parecem e não são a mesma coisa |
| `estado.md` | Direção atual e lacunas conhecidas |
| `features/<nome>.md` | Spec de uma feature específica |

E a máquina:

| Pasta | O que é |
|---|---|
| `_IAdoc/` | Este documento |
| `_fontes/` | Fontes deste projeto cujo destino é fora da `spec/`: corpo do agente de review, os frontmatters dele (um por runtime, com o modelo de cada um), script de instalação, template de feature, os hooks de git e o harness deles, `backup.sh`, os verificadores estáticos (`verificar-*.sh`) e as `fixtures/` do harness deles |

Fora da `spec/`, `docs/plans/` guarda o outro artefato: todo plano, parecer e análise, um arquivo `<DDMMAA>-<nome>.md` cada, indexado em `docs/plans/README.md`. O critério que separa `docs/plans/` de `spec/features/` mora em `convencoes-processo.md`.

**A regra de ouro:** a pasta só vale enquanto for verdade. Mudou algo que ela afirma, ou criou algo que ela não menciona, o agente **para, pergunta e atualiza depois de aprovado**.

### 3.4 Skills: procedimentos sob demanda

Skill é um procedimento carregado **só quando precisa**. Diferente do `CLAUDE.md`, não custa token o tempo todo.

<!-- Uma linha por skill realmente instalada. -->

| Skill | Para quê |
|---|---|
| `spec` | O pipeline de trabalho. É a mais importante, ver a seção 4 |
| `spec-analyze` | Auditoria: o que a `spec/` afirma ainda bate com o código? |
| `consumo` | O parecer de consumo: mantém a tabela de preço pela página do provedor, julga a economia contra a qualidade e propõe até cinco melhorias. Lançada pelo `aviso-consumo` no `pleno`, sem pedido |
| | |

Invocar com `/<nome>`, ou deixar o modelo escolher pela descrição.

**A skill de inventário, se houver, é carga sob demanda:** o `SKILL.md` guarda só o que não se descobre por comando, e as `references/` são lidas quando a pergunta é daquela camada. Antes de abrir qualquer uma, considerar derivar do código, que é mais barato e nunca está velho.

**Skill é procedimento.** Regra e domínio moram na `spec/`, que tem quem a mantenha verdadeira: o hook de commit, o ciclo de aprovação e a leitura no início de toda tarefa. Regra dentro de skill é regra sem manutenção, e envelhece calada. Skill de conselho genérico, vinda pronta de fora, é pior ainda: o `description` dela se convida para tarefas que não são dela e o conselho costuma contradizer as convenções daqui.

### 3.5 Subagentes: quem executa

Subagente é uma IA separada, com contexto próprio e limpo, que recebe uma tarefa fechada e devolve o resultado. Serve para paralelizar e para economizar.

<!-- Uma linha por agente realmente instalado. -->

<!-- Um executor leve, um pleno e um revisor POR RUNTIME. Se algum tier da tabela de
     roteamento.md não tiver agente aqui, ele roda no modelo principal: conferir antes de gravar. -->

| Agente | Runtime | Modelo | Papel |
|---|---|---|---|
| `mecanico` | | | Mecânico com spec fechada. **Nunca decide arquitetura**, para e reporta |
| `pleno` | | | 1 a 3 arquivos com padrão conhecido. Julgamento técnico local, não de arquitetura |
| `navegador` | Claude Code | haiku | Executor de tela: roteiro fechado no navegador, com a skill de QA pré-carregada e sem o arquivo de instrução do projeto. Devolve PASS/FAIL. Só se o projeto tem MCP de navegador |
| `levantamento` | Claude Code | haiku | Só leitura: busca, contagem e extração de fatos, devolve `arquivo:linha`. Faz o papel dos embutidos negados |
| `review` | | | **Somente leitura.** Audita o diff, em leitura proporcional ao diff. Reporta, nunca corrige |
| `navegador` | opencode | `<modelo leve>` | Roteiro de tela fechado, sem edição, shell ou subagente. Devolve PASS/FAIL. Só se o projeto tem MCP de navegador |
| `mecanico` | opencode | `<modelo leve>` | Executor mecânico: edição pontual, rename, lint fix |
| `pleno` | opencode | `<modelo pleno>` | Executor pleno: 3 ou mais arquivos, lógica sutil, debug em aberto |
| `explore` | opencode | `<modelo médio>` | Busca pontual no código; declarado no `opencode.json` |

Os executores terminam obrigatoriamente com a linha **"o que a spec precisa absorver"**, listando entidade, rota, regra ou termo que a tarefa criou ou mudou. Eles reportam; quem pergunta a você e atualiza a `spec/` é o agente principal.

**O `review` só roda em tarefa de 3 ou 4 fases, ou antes de fechar feature.** Gatilho largo ("qualquer tarefa de subagente") mais modelo herdado do principal faz revisar sair mais caro que a tarefa revisada. Por isso o modelo do degrau de revisão de cada runtime é gravado no frontmatter dele, em `spec/_fontes/review-frontmatter-<runtime>.txt`, e nunca `inherit`: o nome do modelo muda de um runtime para o outro (leve no Claude Code, médio no OpenCode).

**Todo tier nomeado na tabela de `spec/roteamento.md` precisa de agente nesta tabela.** Tier sem agente roda no principal, sem erro nenhum: o sintoma é só a fatura. No OpenCode, a sessão é o degrau médio, o `mecanico` e o `navegador` são o leve e o `pleno` é o degrau pleno.

### 3.6 MCPs: os olhos e as mãos

MCP é um plugin que dá ao modelo acesso a alguma coisa real, além de ler e escrever arquivo.

<!-- Uma linha por MCP configurado. Dizer QUANDO usar, nao so o que e. -->

| MCP | O que dá | Quando usar |
|---|---|---|
| | | |

`<Diferencas entre runtimes: qual tem quais MCPs, e limitacoes como modelo que nao enxerga imagem.>`

`<Se houver MCP de navegador: como a sessao e preparada, e o que nunca fazer.>`

**Custo fixo:** `<total de python3 .claude/medir-mcp.py>` tokens em toda chamada, medido em `<DD/MM/AAAA>`. Sem o número, alguém desliga o server errado — e desligar server é a economia que mais parece óbvia e menos costuma valer.

### 3.7 As travas

Aqui está a diferença entre instrução e garantia. Instrução depende do modelo lembrar. Trava não.

**Aviso ao usuário fala a língua de quem usa.** Toda linha que um hook mostra ao usuário (`systemMessage`) diz, em frase simples, a situação, o custo quando há, e o comando exato do que fazer. Só aparece quando há algo a fazer, e não repete o que o usuário já viu, salvo trava desligada, que avisa até ser ligada. Cor de faixa, `regrava`, TTL e nome de peça só entram entre parênteses, como explicação. O teste do hook congela o texto inteiro.

| Trava | Quando dispara | O que faz |
|---|---|---|
| `.claude/hooks/safety-net.sh` | Antes de todo comando de terminal, **em todos os runtimes**, e de toda leitura por ferramenta nativa do OpenCode | Barra comando destrutivo: `rm` recursivo e forçado, `DROP TABLE`, pipe de download para shell e o que apaga dado nas ferramentas do projeto, pela lista `.claude/guarda.json`. Barra também a leitura de arquivo intocável, contra os `Read(...)` do `permissions.deny`, e a mudança nas peças da própria trava |
| `.claude/hooks/aviso-lote.py` | Depois de toda resposta com ferramenta, só no Claude Code | **Não barra.** A cada três respostas seguidas com uma ferramenta só, põe uma linha no contexto lembrando que chamada independente vai na mesma resposta. Existe porque a regra lida em todo turno não pegou, e lote não deixa nada no disco para verificador conferir |
| `.claude/hooks/aviso-delegacao.py` | Antes de toda ferramenta do navegador, só no Claude Code | **Não barra.** Quando a sessão principal dirige o navegador, na 1ª chamada e depois a cada 3, lembra que tela é do `navegador`; dentro de subagente, silêncio. Existe porque a delegação ficou em zero |
| `.claude/hooks/aviso-contexto.py` | No fim de cada resposta e a cada pedido do usuário, só no Claude Code | **Não barra.** Cala enquanto a instalação do kit não termina, e até o fim na conversa que começa pela frase do instalador (`continue a instalação do prumo`). No fim da resposta (`Stop`), diz ao usuário, em uma linha e uma vez por situação, o que fazer e quanto custa: plano aprovado (trocar para o Sonnet), plano novo no Sonnet (desenhar no Opus), plano concluído ou conversa grande (`/clear`), pausa ou troca de modelo que releu a conversa inteira. Toda resposta termina com a linha do cache: até que horas ele vale (estimado pelo transcript, e pode diferir em segundos do vencimento que o rodapé mostra) e quanto custa reler o contexto depois disso. Os limites são os do `statusline.py`; o custo vem do `.claude/precos.json` e some sem ele. No pedido (`UserPromptSubmit`), só manda o modelo delegar a leitura. |
| `.claude/hooks/aviso-leitura.py` | Depois de `Bash` e `Read`, só no Claude Code | **Não barra.** Resultado acima de 8 KB na sessão principal, na 1ª vez e a cada 3: lembra que leitura desse porte é do `levantamento`. Dentro de subagente, silêncio |
| `.claude/hooks/aviso-plano.py` | Depois de `Write`, `Edit` e `MultiEdit` em `spec/features/*.md` com bloco `plano`, só no Claude Code | **Não barra.** Roda o `verificar-plano.sh` e põe no contexto as etapas e a linha `retomar`, ou as falhas do grafo. No OpenCode, o validador roda à mão |
| `.claude/hooks/aviso-consumo.py` | Ao abrir a sessão (`startup` ou `clear`), uma vez por dia, só no Claude Code | **Não barra.** Mede pelo `medir-consumo.py` e compara com a linha de base. Com 7 dias desde a última análise, ou com piora de custo ou de qualidade acima dos limiares do topo do script, lança o `pleno` em segundo plano pela skill `consumo` e avisa o usuário em uma linha. Quando a tabela de preço (`.claude/precos.json`) falta, passa de 30 dias do `conferido_em` ou não tem um modelo em uso, lança o `pleno` só para conferi-la na página do provedor (seção 0 da skill), sem esperar as 100 chamadas; a que não se resolve volta depois de 7 dias. Avisa também, só em `systemMessage`, quando algo desliga ou quebra o cache (variáveis `DISABLE_PROMPT_CACHING`, tool search desligado, modelo `opusplan`), lendo os três `settings`. Toda falha sai com 0 e calada |
| `.claude/hooks/aviso-kit.py` | Ao abrir a sessão (`startup` ou `clear`), só no Claude Code | **Não barra.** Compara a versão do kit gravada em `spec/_fontes/kit.json` com a maior tag do kit, que busca do remoto uma vez por dia; se há tag mais nova, avisa o usuário em uma linha, e o modelo não recebe nada. Sem `kit.json`, sem kit na máquina ou sem tag, fica calado |
| `.claude/hooks/aviso-fable.py` | Antes e depois de todo disparo de subagente, e nas paradas de subagente, só no Claude Code | **Não barra.** O fable é opção do instalador, nunca padrão: com o erro `Fable ... requires usage credits`, grava a marca da sessão e manda repetir a chamada; com a marca, troca o fable pelo opus no disparo (`updatedInput`) e diz o comando que fixa o opus (`--modelo claude:<papel>=opus`). Só o fable é trocado; falha do hook cala. |
| `.claude/hooks/aviso-travas.py` | Ao abrir a sessão e no fim de cada resposta, só no Claude Code | **Não barra.** Trava desligada não roda, então não barra: avisa o usuário quando a trava de commit está desligada (`core.hooksPath` fora de `spec/_fontes/hooks`, ou hook sem permissão de execução, que o git ignora); quando a lista de guarda não existe, não se lê ou perdeu regra em relação ao último commit, nos dois eventos (as linhas vêm de `guarda.py --aviso`); e, na abertura, quando o OpenCode de um projeto que o usa está na 2.x, onde o plugin não carrega |
| `.claude/hooks/trava-pleno.py` | Antes de todo disparo de subagente; no OpenCode, pelo plugin, no `task` | **Desvia** ao `mecanico` o `pleno` sem a linha `Decidir:` no prompt (tarefa já desenhada é dele, em qualquer número de arquivos) e **barra**, dentro de subagente, a chamada que não desce de degrau. No OpenCode, a descida fica com o `permission.task` de cada agente |
| `.claude/hooks/trava-escrita.py` | Antes de todo comando `Bash` de subagente, só no Claude Code | **Barra** a escrita de conteúdo em arquivo do projeto pelo `Bash` (`sed -i`, `perl -i`, redireção ou `tee` de `cat`, `echo`, `printf` ou heredoc, e o `python3 - <<` ou `python3 -c` que grava texto do agente num caminho literal do projeto, e o interpretador com código na linha, `node -e`, `perl -e`, `ruby -e` e `--eval=`, que abre arquivo do projeto para escrita, com a saída dele redirecionada, e o `bash -c`, `sh -c` e `eval`) e manda usar `Edit` ou `Write`. Fora do projeto, a saída de programa gravada em arquivo, o `cp`, o `mv` e o python de destino calculado, de conteúdo que é saída de programa, ou só de leitura passam |
| `spec/_fontes/hooks/pre-commit` | Em todo `git commit`, em qualquer runtime e na mão | Barra material de IA entrando no repositório. Sem escape. Depois, roda cada trava do projeto em `spec/_fontes/hooks/pre-commit.d/`, em ordem alfabética: código diferente de 0 ou arquivo sem permissão de execução barram. |
| `spec/_fontes/hooks/commit-msg` + `spec-acompanha` | Em todo `git commit`, em qualquer runtime e na mão | Barra commit que toca código descrito pela spec sem o doc certo da `spec/` junto; escape `Spec-OK: <motivo>` na mensagem. Se o projeto versiona, barra também cabeçalho fora de Conventional Commits, que é o que o release lê para decidir patch, minor ou major |
| `spec/_fontes/hooks/pre-push` (se o projeto versiona) | Em todo `git push` | Barra push direto para `<branch de deploy>` de commit sem tag `v*`. No push da `<branch de trabalho>`, para uma vez por commit quando ele sobe sem release ou quando os verificadores da documentação divergem |
| `<check de release do CI>` (se o deploy entra por PR ou MR) | Em todo PR ou MR para `<branch de deploy>` | Fica vermelho se o commit que chega não tem tag `v*` |
| `spec/_fontes/verificar-inventario.sh` | No portão de entrega, à mão e pela checagem 3 do `spec-analyze` | Confronta cada nome citado no inventário com o disco e sai 1 na primeira citação sem lastro |
| `spec/_fontes/verificar-documentacao.sh` | No portão de entrega, à mão e pela checagem 10 do `spec-analyze` | Confronta `docs/dev/` e `docs/uso/` com o código: citação, número, rótulo de botão, cobertura do menu e — o principal — doc mais velha que o código declarado em `cobre:` |
| `spec/_fontes/verificar-comentarios.sh` | À mão, em arquivo que a tarefa abriu | Reprova docblock acima do teto de prosa, título markdown dentro de comentário e separador vazio |
| `spec/_fontes/verificar-plano.sh` | A cada gravação da feature, pelo hook `aviso-plano` no Claude Code; à mão, antes de executar qualquer grafo; e pela checagem 8 do `spec-analyze` | Valida o bloco `plano` da feature: tarefas, dependências, etapas, arquivos e contratos com um dono só, cobertura de AC e prova real. Sai 1 em ciclo, sobreposição de escrita sem dependência, contrato com dois donos, consumidor antes do dono, campo faltando, `escreve` vazio ou placeholder no cabeçalho |
| `spec/_fontes/verificar-entrega.sh` | No fim de toda tarefa, à mão | Portão de entrega num comando: o lint do front nos arquivos alterados e novos das pastas e extensões da instância, o formatador do back (diz o que corrigiu, sem falhar), o inventário, a documentação e o orçamento do preâmbulo (`verificar-preambulo.sh`). Roda todas as etapas e imprime só a que falhar (`FALHA <etapa>`), saindo diferente de zero. Etapa sem ferramenta é pulada e dita na linha final; marcador de instância sem preencher sai vermelho. Existe porque o fim da tarefa gastava de três a cinco idas ao servidor com o contexto no maior tamanho |
| `spec/_fontes/verificar.test.sh` | Depois de mexer em qualquer verificador | Roda as fixtures `reprova-*` e `passa-*` de `spec/_fontes/fixtures/`. Régua sem fixture nos dois sentidos não é régua |
| `spec/_fontes/verificar-entrega.test.sh` | Depois de mexer no portão | Roda o portão num repositório temporário, com cada etapa trocada por `ENTREGA_*`: verde, vermelho, pulado e o que entra no lint |
| `spec/_fontes/hooks/versionamento.test.sh` | Depois de mexer no `commit-msg`, no `spec-acompanha` ou no `pre-push` | Testa os hooks nos dois sentidos, num repositório temporário e com gatilhos de fixture |
| `.claude/medir-consumo.test.py` | Depois de mexer no medidor | Roda o medidor contra transcript e banco de fixture e confere a conta. Medidor errado dá número plausível, e só a fixture mostra |
| `.claude/statusline.test.py` | Depois de mexer no rodapé | Roda o `statusline.py` contra transcript sintético e confere as faixas, com e sem a janela de compactação. |
| `<outras travas instaladas>` | | |

A trava de commit é a mais importante do ponto de vista de processo, porque o commit é o único ponto por onde todos os runtimes e você passam obrigatoriamente.

E uma peça que não trava nada: `.claude/statusline.py` mostra, no rodapé de cada turno, o tamanho do contexto, o custo da sessão, até quando o cache vale e o esforço da última resposta, com o `max` em vermelho — verde até 150k, amarelo até 300k, vermelho acima (com a janela de compactação definida em `CLAUDE_CODE_AUTO_COMPACT_WINDOW`, 60% e 80% dela), para o vermelho chegar antes da compactação. Vermelho quer dizer `/clear` antes da próxima tarefa. Está junto das travas porque cumpre o mesmo papel: sem número na tela, a sessão engorda por horas e o sintoma só aparece na fatura. Quem quiser a conta detalhada roda `python3 .claude/medir-consumo.py --dias 14`, que lê os transcripts e diz quanto contexto foi relido, quantas idas ao servidor custaram isso e o que estava ocupando o contexto, por ferramenta, por agente e pela cabeça do comando Bash; as linhas `COMPOSICAO DO CUSTO`, `SAIDA` e `PREAMBULO` separam a conta em releitura, gravação e saída, a saída por agente, e o preâmbulo da primeira chamada. `RACIOCINIO`, `GRAVACAO`, `ERROS` e `CUSTO POR ENTREGA` abrem o raciocínio da sessão principal por esforço, a regravação de cache por causa, o erro por classe (negação do ambiente, do usuário e falha real, esta aberta por ferramenta e por agente) e o custo por commit de entrega. Meta furada sai marcada `VIOLADA`, com a correção na mesma linha: lote em toda sessão, e delegação a subagente só no Claude Code, onde a sessão é o modelo forte. Com `--gravar-baseline`, depois de uma mudança deliberada, ele grava `.claude/consumo-baseline.json`, e as rodadas seguintes mostram a deriva contra ela na linha `DELTA`, que a checagem 9B do `spec-analyze` lê. As linhas `TAXA DE ACERTO do cache`, `REGRAVACOES inteiras` e `TTL recomendado` dizem se o cache está rendendo; o preço vem de `.claude/precos.json`, e tudo está explicado no capítulo "O cache de contexto" da `DOCUMENTACAO.md` do kit.

Limites mecânicos no `.claude/settings.json`: `env` com `CLAUDE_CODE_AUTO_COMPACT_WINDOW=200000` (compacta perto de 200k, em vez de deixar a janela grande crescer) e `BASH_MAX_OUTPUT_LENGTH=15000` (padrão 30000); `permissions.deny` com `Agent(Explore)`, `Agent(Plan)`, `Agent(general-purpose)` e `Agent(claude)`, que herdam o modelo da sessão. Negar ferramenta comum ou `Skill(...)` não encurta o preâmbulo: só o `Agent(...)` sai da lista que o modelo recebe (3.10). A regra de delegação, em `regras.md`, é o resumo: a sessão forte decide e confere; tela vai para o `navegador`, leitura para o `levantamento`, edição fechada para o `mecanico`, julgamento local para o `pleno`.

### A trava do comando

Uma implementação, todos os runtimes. O Claude Code chama o script por hook `PreToolUse`; o OpenCode chama **o mesmo script** pelo plugin `.opencode/plugins/safety-net.js`, que só entrega a chamada e obedece o exit code (2 bloqueia, 0 passa). O plugin não tem regra nenhuma dentro dele, de propósito: duas cópias divergem, e a desatualizada é sempre a que está rodando na hora que importa. Outro plugin, `.opencode/plugins/aviso-cache.js`, só avisa: um toast com o estado do cache no fim de cada resposta.

Trava que vale num runtime e não no outro não é trava: é sorte, dependendo de qual programa você abriu.

A mesma trava faz valer a lista de arquivo intocável onde o `permissions.deny` não chega. A ferramenta nativa do Claude Code obedece a ela sozinha; o Bash dos dois runtimes e as ferramentas `read`, `grep`, `glob` e `list` do OpenCode, não — e o `allow` costuma liberar `cat`, `grep` e `head` sem prompt. O hook lê os `Read(...)` do `settings.json` a cada chamada e confere o operando de caminho (`cat .env`), a árvore da busca recursiva (`grep -rn x backend/` lê o `.env` sem nomeá-lo), a listagem recursiva de pasta da lista (`ls -R node_modules`) e o `git grep` cujo pathspec alcança arquivo rastreado da lista (`git grep x` na raiz lê o lock file versionado), com a exclusão pronta na mensagem; `git log -S`, `git show` e `git diff` ficam fora dessa conferência. Padrão novo na lista vale sem mexer no hook. Barra acidente, não intenção: leitura por interpretador, glob que o shell só expande depois e `find -exec cat` passam, e o comentário do hook os lista.

```bash
sh .claude/hooks/safety-net.test.sh            # as regras
node .opencode/plugins/safety-net.test.mjs     # a ponte do OpenCode
```

Os dois leem o mesmo `.claude/hooks/safety-net.fixtures.txt`. **Caso novo entra lá, nunca no código de um dos dois.** Três marcadores viram coisa real na hora do teste: `{RAIZ}`, a raiz do projeto; `{ARVORE}`, uma árvore descartável com um `.env`; `{REPO}`, um repositório git descartável dentro da raiz, com lock files próprios. Por isso os dois harnesses pedem `git` instalado e raiz gravável.

Um detalhe que explica por que este harness costuma faltar: rodar as fixtures pela linha de comando faz o próprio hook barrar o teste, porque o comando de teste contém as strings que ele bloqueia. Por isso os casos moram num arquivo lido do disco, e a linha que invoca o runner não tem padrão destrutivo nenhum.

**Ferramenta nova, regra nova.** O que apaga dado numa ferramenta deste projeto está em `.claude/guarda.json`, a lista de guarda, e não no script. Quando o projeto passar a usar uma ferramenta que apaga ou desfaz sem volta, some a regra: escreva-a em `.claude/guarda.novas.json` e rode `python3 .claude/hooks/guarda/guarda.py --somar`. O formato sai no `--conferir`. O assistente só soma; mudar ou tirar regra é com a pessoa, no editor.

Suas duas regras:

| Regra | Bloqueia quando | Escape |
|---|---|---|
| 1 | Está no commit algo que não se versiona aqui. É o `pre-commit` | Nenhum. É política |
| 2 | O commit toca código que a spec descreve e o doc certo da `spec/` não acompanhou. É o `spec-acompanha`, chamado pelo `commit-msg` | Linha `Spec-OK: <motivo>` na mensagem |

**As duas listas exatas moram nos scripts**: `NAO_VERSIONAR` no `pre-commit`, `GATILHOS` no `spec-acompanha`. Ler de lá, não daqui: lista repetida em prosa fica para trás em silêncio quando alguém acrescenta uma linha ao script. Cada gatilho diz o prefixo, os docs que o satisfazem e o modo: `A` dispara só com arquivo novo, `*` com qualquer mudança. Migration nova com só o `estado.md` mexido reprova: cada gatilho é conferido contra o doc dele.

"Acompanhou" depende de a `spec/` estar no git, e o hook decide sozinho, pelo `git ls-files`: `<versionada: o doc aceito tem de estar no stage do mesmo commit | fora do git: o doc aceito tem de ter mudado (mtime) depois do último commit>`.

O escape mora na mensagem porque precisa deixar rastro: o `Spec-OK:` fica no `git log`, e `git log --grep '^Spec-OK:'` mostra cada dispensa com o motivo. É por isso que a regra roda no `commit-msg`, e não no `pre-commit`, que roda antes de a mensagem existir. Gatilho sem escape vira hook que a pessoa desliga na segunda semana; escape sem rastro vira o caminho de sempre.

### 3.8 Memória

`<Se o runtime tiver memoria persistente: onde fica, o que cabe la, e uma linha por memoria instalada.>`

**Memória guarda fato sobre a pessoa e ponteiro. Nunca regra de produto**, que é papel da `spec/`.

**Esta camada envelhece igual às outras, e é a que ninguém audita.** Memória vive fora do repositório, não aparece em diff e não é lida por ninguém no dia a dia, então referência a arquivo renomeado ou a regra que deixou de existir fica lá por meses. Ao encolher ou reorganizar qualquer arquivo de instrução, varrer a memória junto.

`<Se nenhum runtime tiver memoria, apagar esta secao.>`

### 3.9 O starter kit

Em `<caminho do kit>`, fora de qualquer projeto: a fonte de tudo isto. Monta a estrutura em projeto novo (`COMO-REPLICAR.md`) e atualiza o que já a tem (`ATUALIZAR.md`): o `atualizar.py` traz as cópias diretas e grava a versão em `spec/_fontes/kit.json`, e o `aviso-kit` avisa na abertura da sessão quando sai versão nova. Nada com nome de projeto entra lá.

**Trava, validador e receita não se mudam aqui.** São as peças `core` do `maquina.json` do prumo (o `safety-net`, a `trava-pleno`, a `trava-escrita`, o `commit-msg`, o `verificar-plano.sh`, o `verificar.test.sh` com as fixtures, e as skills `spec` e `consumo`): mecanismo ou política nova se muda no kit e desce a todo projeto pela atualização, senão cada projeto anda com uma receita diferente. A edição local volta como `editada` e para o grupo dela. A peculiaridade deste projeto entra pela instância que a peça lê (fixtures, listas, `.claude/guarda.json`); sem lugar para ela, é lacuna do kit.

### 3.10 Consumo: de onde vêm as regras da "Operação barata"

A conta de cada chamada é o contexto relido do cache, o que se grava de novo e a saída. As regras estão no `CLAUDE.md`; aqui fica a medição que as justificou, para a análise não ser refeita. Até a primeira medição deste projeto, valem as do projeto de origem, datadas:

- **01/09/2026**, 64 sessões em 20 dias úteis: 78% da conta era releitura de contexto; 92,5% das respostas dispararam uma ferramenta só; resultado e comando de `Bash` somavam 77% do que ficava carregado; 92% das chamadas foram no tier caro, e o subagente foi usado 9 vezes. Daí o lote, o `/clear` entre tarefas, a leitura estreita e a delegação.
- **07/10/2026**, depois dos limites mecânicos e da delegação: custo por chamada 2,7× menor e contexto médio de 70k. A conta passou a releitura 36%, gravação 29% e saída 35%, e o preâmbulo virou a peça maior (45,7k na primeira chamada da sessão principal, mediana), com as ferramentas dos MCPs já adiadas, só pelo nome. Daí o `CLAUDE.md` curto, o esforço `high` e a regra 7. Negar ferramenta comum ou `Skill(...)` no `permissions.deny` não encurtou o preâmbulo: só o `Agent(...)` sai da lista.
- **07/10/2026**, saída de subagente: o transcript de subagente grava o `usage` parcial do streaming. O medidor conta a saída de cada resposta pelo maior entre o gravado e o escrito, e a linha `SAIDA` separa principal e subagente e diz quantas respostas ficaram no piso, que não inclui o raciocínio.
- **`<DD/MM/AAAA>`**, a primeira medição deste projeto: `<contexto médio, respostas com uma ferramenta, composição do custo, preâmbulo>`.

Medir: `python3 .claude/medir-consumo.py --dias 14`, que compara com a linha de base e imprime, além do custo, `CONTEXTO por agente` (média, p90, transcripts e chamadas por transcript) e, se `.claude/consumo-kit` guarda um commit, `RETRABALHO antes do kit`. Ninguém precisa lembrar de medir: o `aviso-consumo` mede uma vez por dia ao abrir a sessão e, a cada 7 dias ou quando uma métrica de custo ou de qualidade (erros por chamada, retrabalho pelo git) piora contra a linha de base, lança o `pleno` pela skill `consumo`. O parecer confere o anterior e propõe até cinco melhorias com Evidência, Mudança, Economia, Risco e Indicador; nada muda sem aprovação. A linha de base só se regrava depois de uma melhoria aplicada, e depois de atualizar o kit para a versão que mede a taxa de acerto, porque a base antiga não tem esses campos.

---

## 4. O fluxo do dia a dia

Aqui tudo se amarra. O pipeline tem quatro fases, e **a complexidade decide quantas rodam**.

```
  SPECIFY  ─────►  PLAN  ─────►  TASKS  ─────►  IMPLEMENT
  sempre           opcional      opcional        sempre
```

### Passo 0: o agente se situa

Antes de qualquer coisa, ele lê `produto.md` e `regras.md`. Se vai mexer em código, lê também `convencoes.md`. Você não precisa mandar.

### Passo 1: classificar a tarefa

Consulta a tabela de `roteamento.md`. A mesma classificação decide **quantas fases** e **qual executor**:

<!-- Copiar a tabela real de roteamento.md. As colunas de runtime nomeiam o executor (subagente ou
     principal), nunca o modelo: o modelo mora no frontmatter de cada agente, e nome de modelo
     repetido aqui fica velho na primeira troca. -->

| Sinal | Fases | `<runtime A>` | `<runtime B>` |
|---|---|---|---|
| 1 arquivo, menos de 30 linhas, existe similar | SPECIFY + IMPLEMENT | | |
| 1 a 3 arquivos, padrão conhecido com template | SPECIFY + TASKS + IMPLEMENT | | |
| Mais de 3 arquivos, ou toca `regras.md`, ou muda contrato | as quatro | | |
| Muda direção do produto | as quatro, mais atualizar a `spec/` | | |

Ele diz em uma linha o que escolheu e por quê. Se estiver errado, corrija ali, antes de gastar.

### Passo 2: SPECIFY, sempre

Três coisas, nem que sejam três linhas:

1. **O que muda**, em comportamento observável.
2. **O que fica fora de escopo.** Esta linha nunca fica vazia. É o antídoto contra o agente "aproveitar e arrumar" o que ninguém pediu.
3. **Como se prova que funcionou.**

Em tarefa maior, isso vira um arquivo em `spec/features/`, com histórias (`US-xxx`), critérios de aceite (`AC-xxx`) em Dado/Quando/Então, suposições (`ASM-xxx`) e perguntas em aberto (`Q-xxx`).

**Se ele preencheu um buraco com palpite, isso é uma suposição e tem que aparecer escrita.** Se falta informação que só você tem, é pergunta, e ele pergunta em vez de adivinhar.

### Passo 3: PLAN, se for grande

Arquitetura, análise do que já existe e pode ser reusado, componentes afetados, modelo de dados.

### Passo 4: TASKS, se for grande

Mapa de arquivos com a responsabilidade de cada um, depois o grafo em etapas no bloco ` ```plano ` da feature: tarefas de 2 a 5 minutos, uma por commit, cada uma com os arquivos que **só ela escreve**, o contrato que possui ou lê, a dependência, o contexto mínimo, a prova observável e o comando de verificação. **Sem placeholder:** nada de "TODO" ou "adicionar validação", tudo com caminho e comando reais.

O `verificar-plano.sh` prova o grafo antes de gastar token: ciclo, arquivo com dois donos, contrato sem dono, consumidor antes do dono, dependência sem contrato/arquivo e sem `motivo_depende`, e AC descoberto saem em vermelho. A etapa 1 começa inteira no mesmo turno, até o `limite` de revisão; a seguinte só depois de a anterior integrar e verificar. Sem largura real, a tarefa é serial e declara `motivo_serial` — paralelismo não é meta. Com mais de um dev, o grafo se divide em frentes (`devs` e `frente`): a 0 é a fundação, e cada dev tem a sua; o validador recusa arquivo ou contrato que cruze frentes.

### Passo 5: IMPLEMENT

Implementa, verifica, commita. Verificação obrigatória:

```bash
<comandos reais de lint e teste deste projeto>
```

Um commit por tarefa. Zero scope creep: achou outra coisa para arrumar, registra em `estado.md` e segue. Com mais de um dev, o registro vai à `### Frente <n>` dele na `## Execução` do plano (à parte, no fim da etapa): num arquivo só para os dois, as linhas dão conflito.

### Passo 6: a spec continua verdadeira

No fim, ele percorre duas listas:

- **Contradição:** a tarefa tornou falso algo que a `spec/` afirma?
- **Omissão:** a tarefa criou entidade, tabela, rota, endpoint, perfil, permissão, termo ou dependência que a `spec/` não menciona?

A segunda é a que mais escapa. Uma spec que descreve 8 entidades num sistema que tem 9 **está errada**, não incompleta.

Disparou algum: a mudança na spec já veio no plano, na linha "O que muda na `spec/`", e aprovar o plano a aprovou. O que a implementação descobrir fora dele, ele **pergunta antes do commit**, não no fim da sessão, porque pergunta deixada para o fim some no `/clear`. Nunca mexe na `spec/` sem aprovação.

Se ele esquecer, o `commit-msg` barra.

---

## 5. Um exemplo do começo ao fim

<!--
NAO e lacuna de preencher, e trabalho de escrita.

Escolher uma tarefa plausivel DESTE sistema, de tamanho medio, e percorrer as etapas
com nomes de arquivo REAIS deste repositorio. Depois, num paragrafo curto, trocar por
uma segunda tarefa que CRIA algo novo (entidade, tabela), para mostrar onde o
comportamento muda e a spec precisa ser atualizada.

Exemplo generico nao ensina nada. Se voce nao conhece o sistema o suficiente para
escrever isto, o passo 3 e o passo 4 do COMO-REPLICAR ficaram rasos.
-->

> "<pedido realista, na voz de quem pede>"

| Etapa | O que acontece |
|---|---|
| Situar | |
| Classificar | |
| SPECIFY | |
| PLAN | |
| TASKS | |
| IMPLEMENT | |
| Spec | |

`<Paragrafo curto trocando para uma tarefa que cria algo novo, mostrando o gatilho de omissao disparando e o commit-msg barrando se escapar.>`

---

## 6. Onde mexer quando

| Você quer | Mexa em |
|---|---|
| Corrigir algo errado sobre o produto | `spec/produto.md` |
| Adicionar uma regra que não pode ser violada | `spec/regras.md` |
| Mudar um padrão de código | `spec/convencoes.md` |
| Mudar qual executor pega cada tarefa | `spec/roteamento.md` |
| Mudar o modelo de um executor | O frontmatter dele, em `.claude/agents/` ou `.opencode/agents/` |
| Registrar decisão ou lacuna | `spec/estado.md` |
| Mudar o processo de trabalho | `<kit>/spec/SKILL.md`, depois copiar para a pasta de skills |
| Mudar o que o revisor procura | `spec/_fontes/review.md`, depois `./spec/_fontes/instalar-review.sh` |
| Mudar o modelo do revisor | `spec/_fontes/review-frontmatter-<runtime>.txt`, nunca `inherit`, depois `./spec/_fontes/instalar-review.sh` |
| Mudar o que o hook de commit barra | `spec/_fontes/hooks/pre-commit` (o que não se versiona) ou `spec/_fontes/hooks/spec-acompanha` (gatilhos da spec), e rodar `versionamento.test.sh` |
| Mudar o que o `commit-msg` ou o `pre-push` barra no versionamento (se o projeto versiona) | `spec/_fontes/hooks/`, e rodar `versionamento.test.sh` |
| Mudar o que a trava de comando barra | `.claude/hooks/safety-net.sh`, e rodar os dois harness. Nunca o plugin do OpenCode, que não tem regra dentro |
| Acrescentar caso de teste da trava | `.claude/hooks/safety-net.fixtures.txt`, que os dois harness leem |
| Mudar o que carrega em todo turno | `CLAUDE.md`, com parcimônia |

**Nunca edite a cópia instalada.** `<listar os arquivos gerados deste projeto>` são geradas. Edite a fonte e reinstale.

---

## 7. As regras que sustentam tudo

1. **Uma informação, um dono.** Se você está copiando texto de um arquivo para outro, pare. Aponte.
2. **Instrução não é garantia.** O que precisa acontecer sempre vira hook ou configuração, não parágrafo.
3. **A `spec/` só vale enquanto for verdade.** Manter isso é parte do trabalho, não extra.
4. **Nada de IA é versionado.**
5. **Omissão é tão grave quanto contradição.**
6. **Regra sem o porquê é contornada.** Toda regra em `regras.md` diz a consequência concreta de violar.
7. **Modelo barato para tarefa mecânica.** Token custa dinheiro real.

---

## 8. Erros comuns de quem chega agora

| Erro | Por que dói |
|---|---|
| Pedir tarefa sem deixar o agente ler a `spec/` | Ele reinventa padrão que já existe e você revisa duas vezes |
| Aceitar o SPECIFY sem a linha de fora de escopo | O agente "aproveita e arruma" coisas que ninguém pediu |
| Usar o modelo pleno para tarefa mecânica | Paga caro por algo que o leve faz igual |
| Usar o modelo leve para lógica sensível | Ele para e reporta, você perde a ida e volta. Pior: se não parar, sai errado |
| Editar cópia instalada em vez da fonte | Some na próxima reinstalação |
| Desligar o `commit-msg` porque reclamou da spec | Ponha a spec no commit, ou a linha `Spec-OK: <motivo>` com o motivo de verdade |
| Ignorar a linha "o que a spec precisa absorver" do subagente | É a única sinalização que sobra quando o trabalho foi delegado |
| Escrever regra de produto na memória | Memória é sobre você, não sobre o sistema |

---

## 9. Comandos

```bash
# Fim de toda tarefa: lint do front, formatador do back, inventário e documentação, num comando
sh spec/_fontes/verificar-entrega.sh

# Teste, quando a tarefa entra no critério de convencoes.md (só a camada que o diff tocou)
<comandos reais de teste>

# Os verificadores um a um, e as réguas deles
sh spec/_fontes/verificar-inventario.sh
sh spec/_fontes/verificar-plano.sh
sh spec/_fontes/verificar-documentacao.sh
sh spec/_fontes/verificar-comentarios.sh
sh spec/_fontes/verificar.test.sh
sh spec/_fontes/verificar-entrega.test.sh

# Quanto as duas últimas semanas custaram, e por quê
python3 .claude/medir-consumo.py --dias 14

# Nova linha de base, só depois de uma mudança deliberada
python3 .claude/medir-consumo.py --dias 14 --gravar-baseline

# O medidor ainda conta certo?
python3 .claude/medir-consumo.test.py

# O rodapé ainda mostra as faixas certas?
python3 .claude/statusline.test.py

# O aviso de lote ainda avisa, e nunca sai com erro?
python3 .claude/hooks/aviso-lote.test.py
python3 .claude/hooks/aviso-delegacao.test.py
python3 .claude/hooks/aviso-contexto.test.py
python3 .claude/hooks/aviso-leitura.test.py
python3 .claude/hooks/aviso-plano.test.py
python3 .claude/hooks/aviso-consumo.test.py
python3 .claude/hooks/aviso-kit.test.py
python3 .claude/hooks/aviso-fable.test.py
python3 .claude/hooks/aviso-travas.test.py
python3 .claude/hooks/trava-pleno.test.py
python3 .claude/hooks/trava-escrita.test.py

# Quanto os MCPs custam em toda chamada
python3 .claude/medir-mcp.py

# Reinstalar o que é gerado
./spec/_fontes/instalar-review.sh
cp <kit>/spec/SKILL.md <caminho da skill spec>

# Verificação, depois de mexer no safety-net (as duas, sempre)
sh .claude/hooks/safety-net.test.sh
node .opencode/plugins/safety-net.test.mjs

# Verificação, depois de mexer no commit-msg, no spec-acompanha ou no pre-push
sh spec/_fontes/hooks/versionamento.test.sh

# Backup, porque nada disto é versionado
./spec/_fontes/backup.sh

# Commit que a trava da spec barrou à toa: o motivo fica no git log
git commit -m "<tipo>: ..." -m "Spec-OK: <por que a spec já está certa>"

# Ativar o ambiente numa máquina nova (uma vez)
echo 'spec/' >> .git/info/exclude
git config core.hooksPath spec/_fontes/hooks
git config push.followTags true          # se o projeto versiona: sem ele, o push pelo botão do editor sobe o commit sem a tag

# Conferir que o ambiente está de pé
git config --get core.hooksPath
git check-ignore -v spec
git status --porcelain
ls -l AGENTS.md                          # symlink para CLAUDE.md
grep -H '^model:' .claude/agents/review.md .opencode/agents/review.md   # modelo do degrau, nenhum inherit
```

---

## 10. Se algo parecer errado

| Sintoma | Provável causa |
|---|---|
| O agente não conhece um padrão que existe | `produto.md` ou `convencoes.md` incompletos. Corrija o arquivo, não o prompt |
| Ele repete um erro já corrigido antes | A lição não virou linha em `convencoes.md` ou `estado.md` |
| A mesma regra aparece em dois lugares e divergem | Duplicação. Escolha o dono e transforme o outro em ponteiro |
| O `commit-msg` reclama da spec toda vez | Os gatilhos estão largos demais. Ajuste `GATILHOS` no `spec-acompanha`, ou troque o modo de `*` para `A` |
| O `git log --grep '^Spec-OK:'` cresce mais que os commits de spec | O escape virou rotina: o motivo é carimbo, não motivo. Rodar o `spec-analyze` |
| O agente muda coisa fora do pedido | O SPECIFY passou sem a linha de fora de escopo |
| Um runtime ignora regra que o outro respeita | Provavelmente é skill ou memória, que nem todo runtime tem. Se é regra de verdade, o lugar dela é a `spec/` |
