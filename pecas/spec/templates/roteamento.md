# Roteamento: profundidade, executor e custo

> Como decidir, ao receber uma tarefa, quanto processo ela merece e qual modelo executa.
> Uma decisão só: a profundidade do pipeline e o peso do executor saem do mesmo sinal.

---

## Princípio

**O que o modelo leve pode fazer, ele faz; o que o médio pode fazer, vai para o médio.** O texto e o porquê estão em `regras.md` (a regra de delegação); aqui fica o degrau de cada trabalho, em "Quem executa".

Usar sempre o menor modelo que resolva e o menor número de fases que evite retrabalho. O critério é **raciocínio residual**: quanto ainda precisa ser decidido durante a execução, não o tamanho aparente da tarefa.

---

## Tabela de decisão

Duas decisões, tomadas juntas: **quantas fases** (pelo sinal da tarefa) e **quem executa cada parte** (pelo tipo de trabalho). Uma tarefa de quatro fases continua delegando: a sessão principal faz o PLAN e distribui o IMPLEMENT.

### Quantas fases

| Sinal objetivo | Fases |
|---|---|
| 1 arquivo conhecido, menos de 30 linhas, já existe similar, não altera contrato | SPECIFY + IMPLEMENT |
| 1 a 3 arquivos conhecidos, padrão conhecido com template, contrato inalterado | SPECIFY + TASKS + IMPLEMENT |
| Mais de 3 arquivos, ou toca `regras.md`, ou muda contrato, ou query não trivial, ou debug sem stack trace | SPECIFY + PLAN + TASKS + IMPLEMENT |
| Muda direção do produto, ou invalida algo que a `spec/` afirma | Tudo, mais atualização da `spec/` com aprovação |

### Quem executa

**Nomear o subagente, não o modelo solto.** Quem executa é um agente declarado em disco. Descer a escada até o primeiro degrau que resolve. Apagar a linha de tela se o projeto não tem MCP de navegador:

| Trabalho | Runtime A | Runtime B |
|---|---|---|
| Roteiro de tela fechado: navegar, preencher, conferir texto e estado, console, rede | subagente `navegador` (<modelo leve>) | subagente `navegador`, só `take_snapshot` (o Chrome pode vir da config global do runtime) |
| Levantamento: onde se usa X, listar, contar, ler arquivos para extrair fatos, conferir inventário | subagente `levantamento` (<modelo leve>) | `explore` (<modelo médio>) |
| Já desenhado: o prompt diz o que escrever (caminhos, template de referência, assinatura ou passos) e o comando de verificação, em qualquer número de arquivos | subagente `mecanico` (<modelo leve>) | subagente `mecanico` (<modelo leve>) |
| Resta decisão local, nomeada em `Decidir:`: desenhar query, escolher entre abordagens, adaptar padrão a caso novo, debug de uma camada com stack trace | subagente `pleno` (<modelo médio>) | na sessão (<modelo médio>) |
| Conduzir a fase pesada: o laço de etapas, uma `etapa` nova por etapa, sem decidir nada | subagente `condutor` (<modelo médio>) | sem peça: o laço da sessão roda `opencode run --agent etapa` pelo `Bash`, uma sessão nova por etapa |
| Decidir: plano, parecer, arquitetura, query não trivial, autorização, `regras.md`, o que testar, editar a `spec/`, conversar com o usuário | principal (forte) | subagente `pleno` (<modelo pleno>) |

A sessão do OpenCode é o degrau médio: executa o trabalho padrão, desce ao `mecanico` no que é fechado
e sobe ao `pleno` no que exige julgamento. No Claude Code a sessão é o degrau forte e delega para
baixo.

**A pergunta do degrau: o modelo leve faz isso com tranquilidade, mantendo a qualidade? Se sim, é ele.** A primeira avaliação é do plano, tarefa por tarefa, e quem prova é o degrau de cima. Tarefa que a sessão já desenhou é do `mecanico`, em um arquivo ou em cinco: o julgamento foi pago no plano, e pagá-lo de novo no `pleno` é o desperdício mais comum desta tabela (na avaliação do kit, o `mecanico` acertou toda tarefa fechada que o `pleno` acertou, a 1/15 do custo). Subir exige nomear a decisão que fica com o executor: o campo `decidir:` da tarefa do grafo, que o validador cobra, e a linha `Decidir:` no prompt do `pleno` (a decisão na mesma linha, ou em itens de lista logo abaixo de um `Decidir:` vazio). Sem ela, o `trava-pleno` desvia a chamada para o `mecanico`, nos dois runtimes, com uma nota para devolver BLOQUEIO se faltar decisão: desvia em vez de barrar porque a recusa custava um turno da sessão principal, com o contexto inteiro relido, e a reescrita do prompt.

**Onde o leve não basta**, lista fechada, que muda só com subida medida no fechamento: escolha entre alternativas que o plano não fixou; depuração de causa desconhecida; portabilidade de shell entre GNU e BSD/macOS; código que ninguém leu; trava. Fora disso, é o leve.

**O `pleno` também desce.** Decidido o desenho, a sobra que vira repetição vai ao `mecanico`, com o arquivo que o `pleno` escreveu como template, e a leitura grande ao `levantamento` (no OpenCode, `explore`). Só compensa quando a sobra passa de uma ou duas edições: o subagente novo relê o que precisa, e o prompt tem custo. De dentro de executor nunca se sobe nem se chama outro `pleno`: no Claude Code o `trava-pleno` recusa, no OpenCode o `permission.task` de cada agente só lista quem está abaixo, e o bloqueio volta a quem chamou o executor, que sobe pela regra de 1 strike. Quando o plano já vê decisão e repetição na mesma tarefa, melhor são duas no grafo: o `pleno` decide e escreve o primeiro, o `mecanico` replica a partir dele.

**Nunca os embutidos `Explore`, `Plan`, `general-purpose` e `claude`:** herdam o modelo da sessão e estão negados no `settings.json`. O `levantamento` faz o papel deles em modelo leve.

**Fica na sessão principal só o que nenhum degrau abaixo resolve**, mais um caso: quando escrever o prompt custa mais que fazer, como edição de uma ou duas linhas já localizada, ou informação crucial que já está no contexto e não cabe no prompt. Análise que precisa ler muito código não é exceção: o `levantamento` lê e devolve os fatos, e a sessão principal raciocina sobre eles.

**O parecer de consumo é do `pleno`, pela skill `consumo`**, embora seja parecer: a entrada é a saída agregada do `medir-consumo.py` (uns 3 KB), o juízo fica restrito ao ambiente de IA e o `aviso-consumo` o lança em segundo plano. A sessão principal resume o resultado ao usuário em até três linhas e leva as melhorias à aprovação.

Nomes reais, e onde cada um é declarado. Preencher com os modelos deste projeto:

| Papel | Runtime A (`.claude/agents/`) | Runtime B (`.opencode/agents/`) |
|---|---|---|
| Executor de tela | `navegador`, em `<modelo leve>` | `navegador`, em `<modelo leve>` |
| Levantamento | `levantamento`, em `<modelo leve>` | `explore`, em `<modelo médio>`, declarado no `opencode.json` |
| Executor mecânico | `mecanico`, em `<modelo leve>` | `mecanico`, em `<modelo leve>` |
| Executor pleno | `pleno`, em `<modelo médio>` | `pleno`, em `<modelo pleno>` |
| Condutor da fase pesada (só conduz o laço, no degrau pleno) | `condutor`, em `<modelo médio>` | sem peça: o laço da sessão roda `opencode run --agent etapa` pelo `Bash` |
| Revisor | `review`, em `<modelo médio>` | `review`, em `<modelo médio>` |
| Sessão | principal (forte) | `opencode.json`, em `<modelo médio>` |

**O `explore` do OpenCode não tem arquivo em `.opencode/agents/`: conferir com `grep explore opencode.json`.** O `small_model` do mesmo arquivo também é do degrau leve.

**O nome do modelo não é o degrau.** O "pro" do provedor pode ser mais caro e mais fraco que o
"flash" da geração seguinte; a escada se decide por benchmark, preço e inclusão mensal, e se
reavalia quando o catálogo do provedor muda.

**Nomear modelo sem instanciar o agente não economiza nada.** Esta é a armadilha mais cara deste arquivo, e já mordeu em dois projetos: a tabela dizia "leve" e "médio" sem que existisse um só agente em `.claude/agents/`, então toda tarefa trivial rodava no principal, com a pré-leitura inteira carregada, por semanas, sem ninguém perceber. Ao preencher estas tabelas, **conferir que o arquivo do agente existe** nos dois runtimes.

**Falsa segurança:** tarefa sobre código que ninguém leu ainda sobe um nível. Se a sessão leu o trecho e o prompt já traz a mudança, o risco ficou no plano, e a tarefa continua do `mecanico`.

**Sinais específicos deste projeto que sobem para o tier pleno**, mesmo parecendo pequenos. Preencher com o que este domínio erra caro:

- `<o que decide quem enxerga o quê: gate, filtro de listagem, permissão>`;
- `<o que só falha em produção: dialeto de banco, endpoint público, migration em tabela povoada>`;
- tarefa que dependa de lacuna ainda aberta em `spec/estado.md`: decidir sem a resposta é palpite caro, e o palpite errado só aparece depois de implementado.

**Esforço de raciocínio.** A sessão principal roda em `high`, pelo `effortLevel` e pelo `modelSettings` do `~/.claude/settings.json`, configurados uma vez por máquina. Plano, arquitetura e debug não óbvio pedem `xhigh`: `/effort xhigh` no começo da sessão e `/effort high` depois. Trocar o esforço no meio regrava o cache só em modelo que não está na lista do capítulo "O cache de contexto" da `DOCUMENTACAO.md` do kit; trocar de modelo regrava sempre. Quando a tarefa é dessas, a sessão principal sugere o `/effort xhigh` em uma linha antes de começar. Retrabalho que o esforço explicaria (correção do usuário, achado do `review`, regra de 1 strike) devolve o `xhigh` como padrão. O teto do dia a dia é `xhigh`. `max` só quando o usuário escolhe, para uma sessão inteira de decisão de rumo, com `/effort high` ao fim dela: no projeto de origem, 205 chamadas em `max` foram um terço do gasto de 14 dias, a quase 10 vezes o raciocínio do `xhigh` por chamada (medição de 07/11/2026). O rodapé mostra o esforço da sessão, com o `max` em vermelho, porque quem o liga é o usuário e o modelo não vê o próprio esforço.

**O esforço do executor é fixo, no `effort:` do frontmatter**, porque sem ele o subagente herda o da sessão, e o `xhigh` do plano vaza para quem só executa. `mecanico` e `pleno` em `high`: o modelo leve segue instrução estrita melhor nele, e a falha do `mecanico` sobe ao `pleno`, que no par Haiku 5.5 e Sonnet 5.5 custa cerca de 20 vezes mais por token; o `pleno` decide o local, sem o `xhigh` da arquitetura. `levantamento` e `navegador` em `medium`, o padrão recomendado do modelo leve para busca e roteiro curto. A ferramenta `Agent` aceita `effort` e `model` por disparo, e eles vencem o frontmatter: não usar, porque o degrau já decide, e o desvio do `trava-pleno` os descarta.

O `model` por disparo segue proibido também no juiz: a sessão escolhe o agente, `juiz-forte` ou `juiz-medio`, pelo degrau do autor, e o modelo é o do agente (`spec/_fontes/juiz.md`).

---

## As quatro fases

| Fase | Obrigatória? | Entrega |
|---|---|---|
| **SPECIFY** | Sempre | O que muda, o que fica fora de escopo, qual comportamento observável prova que funcionou |
| **PLAN** | Opcional | Arquitetura, análise de reuso, componentes e interfaces, modelo de dados |
| **TASKS** | Opcional | Grafo em `spec/features/<nome>.md`: tarefas com 1 entregável, dono de arquivo e de contrato, etapas e o que roda junto |
| **IMPLEMENT** | Sempre | Implementar, verificar, **revisar** quando a tarefa é de 3 ou 4 fases, 1 commit atômico por tarefa, zero scope creep |

SPECIFY nunca é pulado, mas em tarefa trivial são três linhas.

---

## Regra de 1 strike

Se o modelo leve exigir mais de uma correção ou mais de um re-prompt, abortar e subir de tier. O custo do tempo do usuário é maior que o custo de tokens. Nunca trocar de modelo no meio da execução, exceto em loop de erro óbvio (mais de 2 retries idênticos).

---

## Delegação a subagente

Decisão por custo; a fonte é o campo `executor:` da tarefa no grafo (formato na memória `executor-nome-modelo-runtime`), não o julgamento da hora. Sem grafo, vale a linha final `Executor:` do plano. A escada é a dos executores, sessão principal > `pleno` > `mecanico` no Claude Code e, no OpenCode, sessão (média) > `pleno` para cima e > `mecanico` para baixo: executa o **tier mais barato** compatível com a complexidade. O modelo de cada um mora no frontmatter do agente, não aqui.

**Em tarefa sem plano, a escolha aparece antes do gasto.** A sessão abre a execução com uma linha `Executor: <degrau>, motivo: <o que decide o degrau>` — no Claude Code `principal`, `pleno` ou `mecanico`; no OpenCode `sessão`, `pleno` ou `mecanico`. Se o trabalho mudar de natureza no meio, a linha é reescrita e o degrau sobe. A regra de 1 strike corrige a escolha quando ela erra.

**Delegar é o padrão** (a regra de delegação, em `regras.md`). A tabela "Quem executa" decide o degrau, e a exceção de ficar na sessão principal está escrita logo abaixo dela; fora dela, não há "não delegar". O prompt traz o arquivo de referência que serve de template, o comando de verificação e o que está **fora** de escopo.

**Paralelo quando não se esperam, com ou sem grafo:** levantamentos independentes saem no mesmo turno, um por pergunta, e edições sem arquivo em comum, um subagente por arquivo ou por camada. Leitura é onde o paralelo mais rende, porque não escreve e não conflita. Com grafo, a ordem é a das etapas; o `navegador` é a exceção nos dois casos (ver "Paralelismo seguro").

**A regra do `escreve`.** O `escreve` é previsão. Quem executa muda também o arquivo de fora dele que o AC ou o teste pedir, e o diz no retorno. Não toca no arquivo de outra frente, no de tarefa que roda ao mesmo tempo, nem no de trava. AC, contrato e decisão do plano não mudam na execução. No teste, muda só a afirmação que o AC mudou: nada se apaga, pula nem afrouxa. O prompt do worker leva os arquivos das vizinhas da mesma etapa.

**Subir de degrau é a regra de 1 strike, conduzida por quem chamou o executor (a etapa, ou a sessão sem etapa):** o executor que falha com defeito provado e local (o `verifica` aponta o caso, ou o arquivo e a linha, dentro do `escreve`) ganha uma volta no mesmo degrau, com o defeito; na segunda falha, ou no teto de turnos, sobe. Do leve sobe ao `pleno`, com a linha `Decidir:` nomeando o defeito, nos dois runtimes; o `pleno` que falha leva a `STATUS: bloqueado`, e a sessão decide com o usuário. Anotar em "Calibração".

**Todo executor tem teto de turnos**, no frontmatter do agente: `maxTurns` no Claude Code, `steps` no OpenCode. O teto encerra o agente sem relatório: o que ele fez some do retorno, e o runtime não o faz devolver trabalho parcial. Por isso o corpo de cada executor manda parar a 90% do teto e entregar o que tem (`STATUS: bloqueado` e `orçamento` em `RESTA`), e o prompt pode dar um orçamento menor na linha `Orçamento:`. Worker que para pelo orçamento ou bate no teto conta como a falha da regra de 1 strike. É o freio do loop: sem ele, quem não converge queima token até alguém interromper. Teto que bate sempre está baixo para o degrau; ajustar e registrar em "Calibração".

**O prompt do subagente é autossuficiente:** caminhos completos, template de referência, o comando de verificação, o `Orçamento:` (respostas até parar e entregar o parcial) e o que está **fora** de escopo. E o ponteiro para `spec/regras.md` e `spec/convencoes.md`. Nunca copiar regra para dentro do prompt: duplicata deriva.

**O prompt decide sem escrever o código:** aponta o template (`arquivo:linha`), a assinatura e os passos, e o executor gera o código no modelo barato. Código pronto no prompt é saída do modelo mais caro, paga para o executor só copiar; quando o prompt já teria o código inteiro, a sessão aplica direto, que é a exceção de "Quem executa". Vale para o `pleno` quando ele desce ao `mecanico`.

**O retorno é curto e conferível:** tabela PASS/FAIL ou lista `arquivo:linha`, nunca saída bruta nem dado sensível. A sessão principal confere o retorno, não refaz o trabalho.

O coordenador é a sessão principal: delegação para baixo quando a sessão é o modelo forte, e para cima e para baixo quando o default é o médio; as duas formas são válidas.

**Revisão pós-subagente:** o agente `review` roda **só** em tarefa de 3 ou 4 fases, ou antes de fechar uma feature. Tarefa de 1 a 3 arquivos não paga review de subagente: a conferência é inline, feita pelo agente principal no IMPLEMENT, e apenas sobre o diff.

O gatilho largo ("revisar qualquer tarefa de subagente") é caro duas vezes: o revisor relê a `spec/` inteira a cada chamada, e a relê num modelo do tamanho do principal. Foi assim em dois projetos, e nos dois o review saiu mais caro que a tarefa revisada.

---

## Erro de montagem

Erro ou conflito na montagem de plano, frente, grafo ou tarefa se sinaliza e se corrige na origem, nunca se contorna. O executor que achar um devolve, depois de `RESTA`, a linha `MONTAGEM: <o que> · <arquivo:linha> · <plano e tarefa envolvidos>`. A `etapa` para a tarefa afetada, registra em `## Comunicados` e devolve em `RESTA`; a sessão corrige o plano por emenda, registra e segue; o dono só decide o que muda AC, contrato, decisão ou entrega. Achado no **plano**, de juiz, `etapa` ou sessão, se sinaliza, não se corrige na execução: a linha `MONTAGEM:` e a correção proposta, em texto, vão à sessão, que emenda o plano; quem executa não edita o plano durante a execução, salvo o status, os registros e a emenda da sessão. Se o achado muda AC, contrato, decisão ou entrega, a tarefa afetada para e o dono é avisado; em projeto instalado, o bloqueante vai também à spec (`## Comunicados` do arquivo vivo e `spec/estado.md`). "Corrija antes de seguir" vale para o achado no **código** da tarefa, dentro do escopo dela. Registrar `## Conferência` e `## Execução` é escrita de registro e segue permitida. Todo `MONTAGEM:` vira entrada do catálogo com checagem e teste, ou pendência ao dono. Antes de gravar `status: aprovado`, o validador conjunto (`verificar-plano.sh`) sai 0 e sem FALHA. A regra inteira está na seção "Erro de montagem" da skill de spec.

---

## Paralelismo seguro

O grafo da feature é a fonte, e `sh spec/_fontes/verificar-plano.sh` prova antes de gastar token: sem ciclo, sem arquivo com dois donos, sem consumidor antes do contrato, sem AC órfão. O validador calcula as etapas; a sessão não improvisa a ordem.

**A etapa 1 começa inteira, no mesmo turno, até o `limite`.** O limite é a capacidade de revisão e integração, não uma meta de agentes. Etapa 1 com uma tarefa só é permitida, mas exige `motivo_serial:`; sem motivo, o validador reprova. A fila acima do limite é impressa em lotes: o segundo lote só começa quando o primeiro foi integrado e verificado.

**Dependência sem rastro é suspeita.** Se duas tarefas não compartilham arquivo nem contrato, o validador exige `motivo_depende` antes de aceitar a aresta. É o que impede uma cadeia artificial de transformar em série o que começaria junto.

**Frentes entre devs.** Quando mais de um dev trabalha na feature, a divisão é por frente, e não por etapa: a frente 0 é a fundação (contratos, arquivos de `hubs` e dependências novas) e entra antes; cada dev de 1 a N fica com histórias inteiras. As etapas continuam dentro de cada frente, para os agentes do dev. A quantidade de devs é perguntada no TASKS, salvo se a pessoa já disse, e o validador recusa a divisão que deixa arquivo ou contrato com dois donos entre frentes. O cabeçalho pode guardar quem é cada frente (`dev_2: Fulano`), com o nome do `git config user.name` de cada dev; quando o dev diz a frente, a regra é uma linha: `sh spec/_fontes/frentes.sh assumir <frente>`. Ele grava o nome no mapa, confere no `origin` quem chegou primeiro e imprime o prompt da frente. Vale para N frentes e para um dev com mais de uma.

**O worktree da frente.** Cada frente trabalha no branch `frente/<id>` e, no mesmo computador, cada frente tem o seu worktree (com o plano no ambiente à parte, a sua cópia do projeto). Esse worktree fica em outro nível, diferente do da regra `Worktree não é pré-requisito`, abaixo, que trata dos workers de uma etapa dentro de uma frente. O fluxo de git do fim da etapa é o da skill `spec`, seção "Executar uma etapa".

**Comunicados entre frentes.** Cada frente escreve só no próprio arquivo vivo, na seção `## Comunicados` (com mais de um dev, na subseção `### Frente <n>` da própria frente): entradas datadas, sempre com prova (arquivo:linha, ou comando e saída). Para N frentes, cada comunicado é endereçado a uma frente ou a `todas`, e grava-se por comando: `sh spec/_fontes/frentes.sh comunicar <frente|todas> "<texto>"`, que põe o id e a hora da máquina. Comunicar todo achado que toca arquivo, contrato ou regra de outra frente, bloqueie ou não. O dono do arquivo vem de `sh spec/_fontes/frentes.sh dono <arquivo>`. Ninguém escreve no arquivo vivo da outra frente. Ao fim de cada etapa, depois do rebase, a frente roda `sh spec/_fontes/frentes.sh comunicados`, que mostra o que é novo para ela, e trata o que a afeta antes de seguir. O arquivo é público como o repositório: não leva dado pessoal, nome de pessoa, instituição, outro projeto, caminho local (pasta pessoal ou do servidor), chave, token, senha nem dado crítico de infraestrutura; se o projeto tem checagem de segredo ou de dado pessoal, ela roda antes do commit. Mensagem direta entre sessões é só complemento, quando houver.

**A execução da etapa é a da skill `spec`, seção "Executar uma etapa":** uma tarefa por worker, sem commit, integração e verificação combinada uma vez, commit por tarefa, falha que para a etapa. Aqui fica o porquê. Rodar a suíte inteira em cada worker multiplica o custo sem achar mais nada. Contrato que precisa mudar no meio da etapa vira tarefa do dono e revalida o grafo antes de os consumidores voltarem. E a dependência só existe quando a tarefa anterior está integrada, verificada e commitada: começar antes porque ela "parece pronta" é como o conflito semântico nasce.

**Worktree não é pré-requisito, e não substitui o grafo.** Sem ele, o dono de arquivo e a integração serial isolam a escrita, mas não a verificação: na mesma árvore, cada worker vê o arquivo pela metade do vizinho. Por isso o `verifica` da tarefa roda só no que ela escreve, e o que varre o projeto inteiro (`tsc` sem arquivo, build, suíte) fica para o gate da etapa; senão a falha é do vizinho, e a regra de 1 strike sobe de tier à toa. E no Claude Code o `isolation: worktree` do subagente nasce do branch padrão, não do `HEAD` da sessão: o worker da etapa 2 não veria o que a etapa 1 commitou. Por isso o fluxo do grafo usa a árvore compartilhada. O que worktree não isola é a intenção: dois agentes com merge textual limpo ainda podem remover o extension point um do outro. Por isso o contrato e a etapa vêm antes da ferramenta.

**A exceção é o `navegador`:** há um Chrome e uma aba logada, então roteiros de tela rodam um depois do outro, em primeiro plano quando o passo seguinte depende do resultado. Por isso ele não é executor de tarefa do grafo, e o validador o recusa: o roteiro de tela roda no gate da etapa, depois da integração.

**Paralelizar custa contexto.** Cada worker começa um contexto próprio e relê o que precisa; N workers custam mais tokens que um agente serial, e o ganho é latência e isolamento, não economia. Medido fora daqui: multiagente gasta cerca de 15 vezes os tokens de um chat, contra 4 de um agente só, e a Anthropic registra que código tem menos tarefa de fato paralelizável que pesquisa; no CooperBench, dois agentes no mesmo repositório acertam cerca de 30% menos que um fazendo as duas partes, e a falha é de expectativa e de compromisso, não de merge. Só vale quando as tarefas são de fato independentes, o contexto de cada uma é curto e a revisão absorve a etapa. Se o grafo não tem largura real, o caminho certo é serial, e o `motivo_serial` diz isso em uma linha.

---

## Economia de contexto e de output

A tabela do que fazer e do que não fazer é do `CLAUDE.md`, que carrega sempre, e **não se repete aqui**: duas cópias divergem, e a desatualizada é sempre a que está sendo lida.

O que este arquivo acrescenta: **o custo de leitura entra na conta da profundidade.** Tarefa trivial que lê `produto.md` inteiro já gastou mais que a própria correção. Quem decide a profundidade decide junto quanto da `spec/` vai ser aberto, e a escala de leitura está na skill `spec`, seção "Antes de qualquer coisa". No grafo, o mesmo princípio vira o campo `contexto:`: o worker lê o que está ali, não o repositório.

**Etapa não é de graça.** O custo de uma etapa é a soma dos contextos dos workers mais a integração; a economia vem de contexto curto e de não reler o que já foi decidido, não do número de agentes. Medir o custo da primeira etapa antes de escalar o limite.

E o segundo custo, que é maior e não aparece aqui: **quantas idas ao servidor a tarefa vai gastar.** O contexto é relido inteiro a cada chamada, então uma tarefa resolvida em 40 chamadas num contexto de 200k custa mais que a mesma tarefa em 15. Delegar não é só usar modelo leve: é tirar as idas do contexto grande e pô-las num contexto próprio, que começa vazio. Medir com `python3 .claude/medir-consumo.py`, e registrar aqui embaixo quando a conta surpreender.

---

## Calibração

Registrar só descalibração real: o modelo leve falhou e precisou de retry no pleno, ou o caro rodou 100% mecânico. Três registros do mesmo padrão viram linha fixa na tabela acima.

Falha do plano por especificação incompleta não é subestimar o executor: o ajuste é na especificação.

Descalibração de etapa também conta: etapa que precisou de duas rodadas de integração, worker que invadiu arquivo de outro, contrato que mudou no meio. Registrar e corrigir o grafo (mais contrato, menos largura, limite menor), não o prompt.

**Esta seção é a mais valiosa do arquivo e é a que fica vazia.** Um registro datado, com o custo real e a causa, é o que faz a tabela acima melhorar sozinha, e é o que a próxima sessão lê para não repetir o erro. Registro útil traz: a data, o que custou, as causas somadas (raramente é uma só) e o que foi corrigido no mesmo dia.

### Registros

(vazio)
