---
name: spec
description: "Pipeline adaptativo SPECIFY, PLAN, TASKS, IMPLEMENT. Usar ao iniciar qualquer tarefa de desenvolvimento, para decidir a profundidade do processo e o executor, e para manter a pasta spec/ verdadeira quando algo mudar."
---

# Pipeline adaptativo

Conduz uma tarefa de desenvolvimento do pedido até o commit, com a profundidade que a tarefa merece e nem uma fase a mais.

A pasta `spec/` na raiz do projeto é a fonte de contexto. Ela só vale enquanto for verdade: manter isso é parte do trabalho, não um extra.

---

## Antes de qualquer coisa

Leitura proporcional à tarefa, decidida **depois** de classificar na tabela de `spec/roteamento.md`. O custo de leitura entra na conta: abrir a `spec/` inteira para mover um botão já gastou mais que a correção.

1. **Trivial** (1 arquivo, menos de 30 linhas, template existe): ler só a seção da camada tocada em `spec/convencoes.md`, mais a regra específica que a mudança encosta (banco, autorização, remoção de dado). Não ler `produto.md`, `estado.md` nem `glossario.md`: a SPECIFY de três linhas não os consulta.
2. **Duas fases ou mais:** `spec/regras.md` inteira e `spec/convencoes.md` inteira. `produto.md` só quando o escopo toca domínio, perfil, entidade ou módulo.
3. **Termo de domínio incerto:** `grep` no `spec/glossario.md` pelo termo, não leitura integral.
4. **Algo em aberto:** `grep` no `spec/estado.md` pela sigla (`Q-`, `ASM-`) ou pelo tema, não leitura integral.

Uma leitura nunca escala para baixo: **`spec/regras.md` sempre que a tarefa toca o que aquele arquivo protege.** Não pule por achar que já sabe, mas não abra 30KB para trocar um rótulo.

Isto vale principalmente quando a `spec/` é grande. Um projeto chegou a `produto.md` com 49KB e `estado.md` com 58KB, lidos por reflexo em toda tarefa: a leitura proporcional é a diferença entre uma spec rica e uma spec cara.

---

## Decidir a profundidade

**A tabela mora em `spec/roteamento.md`, que é a dona, e não se repete aqui.** Ler a "Tabela de decisão" e classificar a tarefa **antes** de começar: a mesma classificação define quantas fases rodar, quanto da `spec/` abrir e **qual subagente executa**.

Dizer ao usuário, em uma linha, qual profundidade escolheu e por quê. Se ele discordar, ele corrige antes de você gastar.

---

## SPECIFY (sempre)

Nunca é pulado. Em tarefa trivial são três linhas.

Produzir:

- **O que muda**, em comportamento observável, não em arquivo.
- **O que fica fora de escopo.** Esta linha não pode ficar vazia. É o antídoto contra scope creep.
- **Como se prova que funcionou.** O que dá pra ver ou medir.
- **O que muda na `spec/`**: arquivo e seção, ou "nada". Aprovar o plano aprova essa edição. É aqui, e não no fim da sessão, que se faz a pergunta do ciclo da spec (ver "O ciclo"): pergunta deixada para o fim some no `/clear`.

**Onde grava.** São dois artefatos, e a fronteira entre eles é definida em `spec/convencoes-processo.md`, que é a dona do critério. Em resumo:

- **Sempre**, e antes de perguntar se pode executar: o plano datado em `docs/plans/<data>-<nome>.md` — o formato da data é o que `spec/convencoes-processo.md` fixa (`DDMMAA` por padrão) —, mais a linha no índice `docs/plans/README.md`. Vale para parecer, análise e diagnóstico também, que nunca viram feature. A linha do índice tem até ~150 caracteres, com o detalhe no plano, e entra no fim da tabela com `printf >>`, sem ler o índice; mudar o status depois é substituição por script, também sem ler. A ordem até o dono: antes de pedir a aprovação, o validador, e 1 juiz de direção se o plano esperou na fila (ver **Os juízes**, em "O passo de revisão").
- **Em tarefa de 3 ou 4 fases**, adicionalmente: `spec/features/<nome-em-kebab>.md`, a partir de `spec/_fontes/feature.md`, com US, AC em Dado/Quando/Então, suposições, perguntas em aberto e o grafo de execução quando houver TASKS. IDs (`US-`, `AC-`, `ASM-`, `Q-`, `T-`) são globais e únicos no projeto.

Os dois se apontam: o plano cita a feature no cabeçalho, a feature cita o plano que a originou. O plano é histórico e não se reescreve; a feature é estado vivo e se atualiza até virar `implementada`. Em execução, o arquivo vivo é o plano em execução (`aprovado`, ou a feature `em-implementacao`): a fase só mexe no status, no grafo, nos comunicados e no `## Execução` dele, ver "Executar uma etapa".

**Suposição e pergunta em aberto são obrigatórias de declarar.** Se você preencheu uma lacuna com um palpite razoável, isso é `ASM-xxx` e precisa aparecer. Se falta informação que só o usuário tem, isso é `Q-xxx` e você **pergunta**, não adivinha.

Ao final do SPECIFY, confirmar com o usuário antes de seguir, exceto em tarefa trivial.

---

## PLAN (opcional)

Só quando a tabela mandar. Produzir, na seção `Notas técnicas` do arquivo da feature:

- Arquitetura e como se encaixa no que já existe.
- **Análise de reuso:** o que já existe no projeto que resolve parte disso. Consultar a seção de reuso de `spec/convencoes.md` antes de propor qualquer utilitário novo.
- Componentes e interfaces afetados.
- Modelo de dados, se mudar.

Se o design encostar em `spec/regras.md`, dizer explicitamente qual regra e como a solução a respeita.

---

## TASKS (opcional)

Só quando a tabela mandar. O resultado é um **grafo de execução** na seção `## Grafo de execução` de `spec/features/<nome>.md`, dentro do bloco `plano`. O plano datado conta o porquê; o grafo é a fonte executável e não se repete no plano.

**Quantos devs trabalham nesta frente.** Antes de quebrar, pergunte, salvo se a pessoa já disse no pedido ou se a feature já traz `devs:` preenchido. Use a ferramenta de perguntas, com 1 (sozinho), 2 e 3 como opções; a pessoa pode digitar outro número. Com `devs: 1`, o grafo segue sem frentes e as tarefas não levam `frente:`. Com 2 ou mais, cada tarefa leva `frente:`: a 0 é a fundação, que entra antes, e de 1 a N é o dev de cada frente. Quem divide é você; o validador confere a divisão (ver "Grafo de execução" em `spec/_fontes/feature.md`).

**O mapa dos devs.** O nome de cada dev vem do `git config user.name` da máquina dele, o mesmo dos commits, qualquer que seja o remoto (GitHub, GitLab ou outro): o dev só diz a frente. Depois de apresentar a quebra, pergunte a quem planeja qual frente pega, com o nome na própria pergunta ("Fulano, qual frente você pega?"), para ele corrigir ali se estiver errado; ele pode responder que não pega nenhuma. Grave `dev_<n>: <nome>` no cabeçalho, junto de `devs:`. Os outros dizem a frente, e a sessão deles roda `assumir` para gravá-la (ver "A frente do dev"). O mapa é por feature e mora no arquivo dela: com a spec versionada, ele chega aos outros pelo `git pull`. Com o `user.name` vazio ou genérico (`root`, `ubuntu`), não invente: pergunte o nome também.

Começar pelo **mapa de arquivos**: listar todo arquivo a criar ou alterar, cada um com sua responsabilidade única em uma linha. Arquivo que não couber numa responsabilidade só está sinalizando que a quebra está errada.

Depois, quebrar em tarefas onde:

- **1 tarefa = 1 entregável = 1 commit.** Do tamanho de 2 a 5 minutos de execução.
- O formato, os campos e as regras são os da seção "Grafo de execução" de `spec/_fontes/feature.md`, que é a dona: contrato primeiro, um dono por arquivo e por contrato, `depende` só de dado ou de contrato, `contexto` mínimo, `prova` observável e `verifica` só no que a tarefa escreve.
- `executor` é o degrau da tabela de `spec/roteamento.md`, não o modelo solto. O padrão é `mecanico`, pela pergunta do degrau: o leve faz isso com tranquilidade, mantendo a qualidade? Se sim, é ele, em quantos arquivos a tarefa tiver. Acima dele, `decidir:` prova a pergunta, no formato do `feature.md`, e a repetição sai numa tarefa do `mecanico`.

**Etapas.** O validador calcula a etapa de cada tarefa a partir de `depende`: a etapa 1 é toda tarefa sem dependência. O grafo começa com o maior número de tarefas independentes que caibam no `limite`; dependência inventada para "organizar" a fila serializa o que rodaria junto.

Antes de apresentar, o grafo tem de estar verde. No Claude Code, o hook `aviso-plano` roda o validador a cada gravação da feature e põe no contexto as etapas ou as falhas; no OpenCode, ou sem o hook, rodar à mão. Ele não executa nada:

```sh
sh spec/_fontes/verificar-plano.sh spec/features/<nome>.md
```

**Sem placeholder.** Cada passo tem caminho real, referência real (template em `arquivo:linha`, assinatura, ou o trecho que é a própria decisão, como uma query ou uma regex) e comando real, com o resultado esperado. Código completo no plano é saída do modelo mais caro para o executor copiar: ele o escreve no barato. São proibidos: "TODO", "adicionar validação", "tratar erros", "similar à tarefa 3", "ajustar conforme necessário". Se você não consegue escrever o passo concreto, a fase PLAN ficou faltando, ou existe uma pergunta em aberto que precisa virar `Q-xxx` e ser perguntada.

**Auto-revisão antes de apresentar**, só o que o validador não enxerga (cobertura de AC, dono e ordem do contrato ele já prova):

1. Cada `verifica` existe no projeto e roda só no que a tarefa escreve.
2. Cada `prova` descreve o resultado observável, e nenhum passo tem placeholder.
3. Nenhuma `depende` existe só para ordenar a fila.

Apresentar a quebra **como etapas**, não como lista solta: o que começa junto, o que espera, e por quê. Com frentes, apresentar também por dev: o que cada um pega, e o que depende da fundação. Quem pega cada frente a assume depois, com `assumir` (ver "A frente do dev"). Paralelizar é escolha do usuário, inclusive quais tarefas; o grafo é a recomendação, e o `limite` é o teto que a revisão aguenta. Perguntar antes de executar.

**Ids.** Os `T-NNN` são únicos no repositório, não só no plano: `sh spec/_fontes/verificar-plano.sh --ids` diz o maior em uso e a centena em que começa o plano novo. Colisão com outro plano aberto reprova o validador.

**Ordem entre planos.** O bloco `plano` aceita `depois: <plano>`. O plano em execução (`aprovado`) com ele espera: passa enquanto o plano citado estiver aberto e nenhuma tarefa dele começou, e o validador o recusa só depois que uma começa (`em-andamento` ou `concluida`), porque ele só começa depois que o citado concluir. O plano ainda proposto passa sempre.

**O plano só fecha com tudo conferido.** O que a entrega ainda não provou vai na seção `NÃO CONFERIDO` do arquivo vivo, numa tabela `Item | Destino | Prova que fecha`: cada item diz a tarefa ou o AC que o fecha e a prova que conta, e nenhum fica sem destino. Com todas as tarefas concluídas, o validador recusa o plano que ainda tem item aberto nessa tabela, dizendo o item e o destino. O item conferido sai da tabela para a linha `Conferido`, com a prova. O formato está no `feature.md`.

**Um plano ativo por vez.** Numa pasta de planos, só um está ativo, e ativo é `status: aprovado` ou `em-implementacao`: o validador recusa o segundo, nomeando o primeiro, e o atual se fecha (`concluido`) ou se arquiva (`arquivado`) antes de aprovar outro, porque a execução que pula de um plano ativo para outro não fecha nenhum.

**Pasta do plano e prompts.** Com 2 ou mais devs, a pasta irmã do plano (`<plano>/`, ao lado de `<plano>.md`) traz o `README.md` (as frentes, o grafo e qual arquivo é de quem) e um `frente-<n>/prompt.md` por frente de 1 a `devs`. A primeira linha de cada um é a linha do id: a frente, no prompt, e o plano, no README. A frente 0 gera os dois com `sh spec/_fontes/frentes.sh prompts <plano>`, por script, do grafo e da `## Orientação por frente`: o modelo não redige o prompt. Antes do push que encerra a frente 0, um leitor em contexto novo recebe só o prompt e o que ele manda ler, e devolve o que ficou ambíguo; cada dúvida corrige no plano ou se dispensa com o motivo. Então a frente 0 termina com os prompts gerados, conferidos, commitados e enviados, sem hash e sem linha de conferência: a leitura não barra ninguém, porque o `assumir` não confere o prompt salvo, gera o prompt na hora, do plano em `origin/desenv` (no ambiente à parte, do plano no servidor do ambiente), e entrega o gerado. Plano mudado depois disso, ou o molde trocado pela atualização do kit, não trava nenhuma frente; gerar e conferir de novo (`prompts <plano>`) só mantém a cópia salva e o README em dia. O rodapé `Plano:` e `Frente:` do commit é o que o hook grava: o agente nunca os digita. Os commits de uma frente saem com `git log --grep '^Frente: <id>$'`. Com o plano no ambiente à parte, a frente 0 termina com o `git push` do código e, depois dele, `npx @bsdesenv/prumo ambiente salvar` e `npx @bsdesenv/prumo ambiente enviar`, que levam o plano e os prompts; e ali o commit não tem rodapé para procurar.

---

## IMPLEMENT (sempre)

1. Implementar, seguindo `spec/convencoes.md`.
2. **Testar, quando a tarefa se encaixar no critério** da seção "Quando a tarefa exige teste" de `spec/convencoes.md`: lógica que decide a partir dos argumentos, ou SQL nova. Teste tem o mesmo peso do lint, não é extra. Se a tarefa não se encaixa, dizer isso em uma linha em vez de pular calado.
3. **Verificar.** O worker roda o `verifica:` da tarefa; o orquestrador roda a verificação da camada tocada, conforme `spec/convencoes.md`, e a combinada da etapa **uma vez**, no fechamento. Não inventar comando nem pular porque "a mudança é pequena", e não rodar a suíte inteira por um diff de front.
4. **Revisar**, quando a tarefa pagar (ver abaixo).
5. **Atualizar a `spec/` antes do commit**, percorrendo as duas listas de "Manter a `spec/` verdadeira": aplicar o que o plano aprovou; o que a implementação descobriu fora dele é perguntado agora, no mesmo turno. O commit leva a spec junto. Se o `commit-msg` barrar e a spec já estiver certa, a saída é a linha `Spec-OK: <motivo>` na mensagem, com o motivo de verdade: ela fica no `git log`. Com a mensagem neutra, a linha não entra: a saída é `SPEC_OK="<motivo>"` pelo ambiente, e o motivo fica gravado em `prumo/escapes`.
6. **Um commit atômico por tarefa.** Nada de commit que mistura duas tarefas.
7. **Zero scope creep.** Encontrou outra coisa para arrumar, registre em `spec/estado.md` e siga. Não arrume de carona. Com `devs` 2 ou mais, o registro vai à sua `### Frente <n>` da `## Execução` do plano (à parte, no fim da etapa): num arquivo só para os dois, as linhas dão conflito.

### Executar uma etapa

Com grafo validado, a etapa roda assim. Retomando, depois de compactar ou noutra sessão, a linha `retomar` do validador diz a etapa e as tarefas de onde seguir; a `em-andamento` se confere antes de relançar. Os comandos desta skill usam `spec/_fontes`, onde moram, no projeto, o validador, o portão e o `frentes.sh`. Só no repositório do kit eles moram em `pecas/scripts` (`sh pecas/scripts/verificar-plano.sh <plano>`), e o portão de lá é `sh testar.sh`.

**Arquivo vivo** é o arquivo do plano que a fase lê e atualiza: status, grafo, comunicados e `## Execução`. A sessão de cada fase lê só ele, não os planos inteiros. O arquivo vivo é o plano em execução, e nenhum outro. Ao fechar, o `## Execução` traz a linha `Roteamento: leve N, pleno M; subidas: ...; custo por executor: ...`, descrita no `feature.md`.

**A frente do dev.** Com 2 ou mais devs, o dev diz a frente, e a sessão dele roda `sh spec/_fontes/frentes.sh assumir <frente>` antes de executar. O `assumir` confere o dono em `origin/desenv`, não na cópia local; grava `dev_<n>: <nome>` com o nome do `git config user.name` (ou o `--nome`), gera o README, commita e envia; depois troca para o branch `frente/<id>` e grava o registro da frente. Recusado, ele diz o motivo: nome vazio ou genérico (`root`, `ubuntu`), frente com outro dono (`--de` só depois de a pessoa confirmar a troca), árvore suja, frente 0 aberta, plano fora de execução, ou plano sem a orientação de uma das frentes. Pare e diga o motivo à pessoa. A frente é inteira de uma pessoa: a de quem saiu se assume toda, só depois de terminar a sua, e com a confirmação da pessoa. Só então execute as tarefas com `frente: <n>` dessa frente; a frente 0 entra antes e precisa estar na `desenv`. **Sem certeza da frente, não execute nada.** Nunca escolha uma frente por eliminação, por "a que sobrou" ou pelo tamanho. Quem grava a frente é a sessão do dev, nunca um subagente: no Claude Code, a trava barra o `frente` e o `assumir` vindos de subagente; no OpenCode não há como distinguir, e vale só a regra. Com `devs: 1`, não há `assumir`: a frente é o plano, a sessão a grava com `sh spec/_fontes/frentes.sh frente <plano>` e executa o grafo inteiro.

**O git da frente.** Cada frente trabalha no seu branch, `frente/<id>`, saído da `desenv`, com um commit por tarefa verde. O `<id>` é a frente completa (`<plano>.<n>`, ou o `<plano>` com `devs: 1`). Ao fim de cada etapa: `git fetch`, `git rebase --autostash` na `origin/desenv`, suíte verde e `git push origin HEAD:desenv`, sem trocar de branch. Antes de cada push, `sh spec/_fontes/frentes.sh faixa` confere os commits ainda não enviados contra os donos das outras frentes: ele sai 1 com uma linha por arquivo, e nada se envia antes de resolver. A frente 0, quando houver, entra antes das outras. Cada frente escreve a sua entrada do CHANGELOG nesse push. No mesmo computador, cada frente tem o seu worktree (com o plano no ambiente à parte, a sua cópia do projeto). Conflito no rebase: quem integra junta as duas mudanças e roda a suíte; se elas se contradizem, ou o arquivo é da outra frente, registra em `## Comunicados` e segue com outra tarefa.

**Comunicados entre frentes.** Cada frente escreve só no próprio arquivo vivo, na seção `## Comunicados`, na subseção `### Frente <n>` dela (num plano de um dev só, sem subseção): entradas datadas, sempre com prova (arquivo:linha, ou comando e saída). Ninguém escreve no arquivo vivo da outra frente. Todo achado que toca arquivo, contrato ou regra de outra frente, bloqueie ou não, vira comunicado; o dono do arquivo sai de `sh spec/_fontes/frentes.sh dono <arquivo>`. A entrada é gravada com `sh spec/_fontes/frentes.sh comunicar <frente|todas> "<texto>"`, que põe o id e a hora: o modelo não digita o id. Cada texto começa por `@<sha curto da base>`, a base sendo `git merge-base HEAD origin/desenv` depois de `git fetch`: todo `arquivo:linha` do texto vale nesse commit (`git show <sha>:<arquivo>`), e citar a seção pelo nome também vale. A mudança própria ainda não enviada cita a seção pelo nome. Se o caso já foi comunicado por outra frente, a entrada é `mesmo caso:` (`comunicar --mesmo <id> "<texto>"`), e não abre caso novo; quem recebe fecha no próprio arquivo vivo com `fechado:` (`comunicar --fechado <id> "<commit ou motivo>"`). Ao fim de cada etapa, depois do rebase, a frente roda `sh spec/_fontes/frentes.sh comunicados`, que mostra o que é novo para ela, e trata o que a afeta antes de seguir. O arquivo é público como o repositório: não leva dado pessoal, nome de pessoa, instituição, outro projeto, caminho local (pasta pessoal ou do servidor), chave, token, senha nem dado crítico de infraestrutura; se o projeto tem checagem de segredo ou de dado pessoal, ela roda antes do commit. Mensagem direta entre sessões é só complemento, quando houver.

**A frente com o plano no ambiente à parte.** O `assumir` confere e grava o dono no servidor do ambiente, e o branch `frente/<id>` continua saindo da `desenv` do código. Ao fim de cada etapa, primeiro o `git push` do código; só depois a marca `[concluida]` no plano, `npx @bsdesenv/prumo ambiente salvar` e `npx @bsdesenv/prumo ambiente enviar`: o outro dev não pode ver a tarefa pronta antes do código dela. Todo recado vai antes da marca: com todas as tarefas da frente marcadas, o `comunicar` recusa. O commit vai com `PRUMO_TAREFA=T-NNN` e só com o assunto do código, porque o `commit-msg` recusa ali a marca do kit. O `comunicar` envia só o recado, na hora, tenha você o que tiver por salvar; se ele disser que não foi, o recado vai no envio do fim da etapa. Os recados, o dono de cada frente e o `pode-sair` saem do que o servidor tem, e não do arquivo daqui. Para tocar duas frentes ao mesmo tempo, quem está com uma aberta usa outra cópia do projeto, e não um worktree, que não traz o ambiente. O que muda no plano fora do fim da etapa (a emenda que o dono aprovou, o `status: concluído` do fechamento) começa com `npx @bsdesenv/prumo ambiente receber` e termina com `ambiente salvar` e `ambiente enviar`: senão, só esta pasta fica sabendo. O prompt da frente sai com tudo isso.

**Apagar arquivo do ambiente à parte.** Apagar é `npx @bsdesenv/prumo ambiente salvar --apagar <arquivo>`, e não `rm`. Trocar o nome de um arquivo que o git do código já guardou pede o mesmo comando para o nome antigo, e a tela o dá. O que a tela diz que ficou de fora só entra com `npx @bsdesenv/prumo ambiente salvar --da-pasta <arquivo>`, e quem decide é a pessoa, como no `git rm -f --cached` que a tela oferece.

1. **Começar a etapa inteira no mesmo turno**, até o `limite`, um worker por tarefa. O prompt **abre com a linha `Tarefa: T-NNN`**, o número da tarefa: é por ela que o painel sabe o que está andando. Depois, leva `contexto`, `escreve`, `possui`/`le`, `prova`, `verifica`, a linha `Orçamento:` (respostas até parar e entregar o parcial; o teto encerra o agente sem relatório) e o ponteiro para `regras.md`/`convencoes.md`; o do `pleno` leva também a linha `Decidir:`, com o `decidir` da tarefa. O `escreve` é previsão. Quem executa muda também o arquivo de fora dele que o AC ou o teste pedir, e o diz no retorno. Não toca no arquivo de outra frente, no de tarefa que roda ao mesmo tempo, nem no de trava. AC, contrato e decisão do plano não mudam na execução. No teste, muda só a afirmação que o AC mudou: nada se apaga, pula nem afrouxa. Fora do contrato, o worker para e reporta. O prompt leva também os arquivos das vizinhas da mesma etapa: se o worker precisa de um deles, entrega o que deu, e a tarefa volta depois que a vizinha fechar. O prompt da sessão cita a fonte por arquivo:linha, sem colar o texto, e confere com `grep` o nome citado (função, classe, rota, arquivo) antes de enviar.
2. **Worker não commita.** Ele devolve o diff e a evidência: comando, saída e exit code. "Testes passaram" sem saída é alegação.
3. **Esperar a etapa fechar, integrar e verificar uma vez.** A verificação combinada da etapa é uma só; suíte completa só no gate da etapa e no fim da feature.
4. **Commitar tarefa por tarefa**, um commit atômico por tarefa, com a spec junto e a tarefa marcada `[concluida]` no bloco: é desse status que a retomada lê. Numa frente com o plano no ambiente à parte (`devs` 2 ou mais), a marca vem depois do `git push` e do último recado; até lá, a tarefa do `.git/prumo/mapa` com sha no HEAD está feita e não se refaz. O commit vai com `PRUMO_TAREFA=T-NNN git commit ...`: é por ele que o medidor abre o retrabalho por executor. O `T-NNN` e o `Spec-OK:` só entram na mensagem quando ela não é neutra (`git.mensagem` no `spec/_fontes/kit.json`); com a neutra, o `Spec-OK` vai pelo ambiente, `SPEC_OK="<motivo>"`. O título e a descrição da MR e o nome do branch não levam marca do kit.
5. **Falha:** o worker que falha com defeito provado e local ganha uma volta no mesmo degrau, com o defeito. Na segunda falha, ou no teto de turnos, a etapa sobe a tarefa pela regra de 1 strike e a registra em `SUBIDAS:`. O pedido ao `pleno` leva a linha `Decidir:` com o defeito; o `pleno` que falha leva a `STATUS: bloqueado`, e as outras não mexem no arquivo dela. Não adiantar a etapa seguinte porque a dependência "parece pronta": ela só existe depois de integrada, verificada e commitada.

Ao terminar, reportar enxuto: arquivos alterados, resultado da verificação, pendências. Sem explicar o código.

### Conduzir a fase

**A aprovação vira status.** Com o sim do dono, a primeira edição é o cabeçalho do plano: `status: aprovado`. Com `devs` 2 ou mais e os planos no ambiente à parte, a aprovação termina com `npx @bsdesenv/prumo ambiente salvar` e `npx @bsdesenv/prumo ambiente enviar`: sem isso, o outro dev não recebe o plano nem os textos de partida. No modelo forte, a resposta termina aí, sem executar: no Claude Code, o `aviso-contexto`, no fim da resposta, diz ao usuário a troca de modelo e o comando (`/model sonnet`, ou `/clear` antes, com a conversa grande), e a linha do cache, que termina toda resposta, diz até que horas ele vale. A execução começa no pedido seguinte, `execute o plano <caminho>`. No modelo médio, segue. Antes de gravar o status, vale a regra de "Erro de montagem".

A fase aprovada roda até o fim **sem `/clear`**: a sessão conduz e manda **cada etapa** à peça `etapa`, num contexto novo, que delega as tarefas, faz a triagem, roda o portão e commita. O prompt da etapa leva só o caminho da feature, o número da etapa e a linha `retomar`, sem colar o diff das anteriores. O ritual de "Executar uma etapa" é o da `etapa`; a sessão não o repete.

1. **Entre as etapas, por script.** Antes de mandar a etapa e depois do retorno, o condutor roda `sh spec/_fontes/verificar-plano.sh <feature>` (a linha `retomar` diz a etapa e as tarefas) e `git status --short`. Segue se o retorno é `STATUS: concluído`, as tarefas da etapa estão `[concluida]`, a árvore está limpa, salvo o nomeado em `RESTA`, e o portão `sh spec/_fontes/verificar-entrega.sh` fecha em `entrega verde`. Não relê o diff.
2. **O CI e a faixa, na etapa.** No começo de cada etapa, a etapa roda `sh spec/_fontes/frentes.sh ci` e põe a linha `ci:` no PROVA. **CI vermelho vira primeiro uma tarefa de correção**, entregue a um executor: o push que a leva passa com o portão local verde, mesmo com o CI anterior vermelho. Vale também com um dev só. Pendente espera só com duas ou mais frentes abertas: `sh spec/_fontes/frentes.sh ci --esperar` consulta sem imprimir leitura intermediária, cada chamada dura no máximo 9 minutos (o `Bash` do Claude Code corta em 10), e a etapa a repete até somar 20 minutos; só então sai com `STATUS: bloqueado` e o motivo `CI pendente`. Com uma frente a etapa não espera: `ci: pendente (sem espera)`, a condução segue e confere de novo no começo da etapa seguinte. Nunca `gh run watch`, que despeja log no contexto. `ci: sem run`, `ci: sem gh (pulado)` e `ci: sem conferência (<erro>)` vão tal qual ao PROVA e, no fechamento, à `## Execução`. Antes de cada push da frente, `sh spec/_fontes/frentes.sh faixa` (ver "O git da frente"). No lançamento, antes de tag ou publicação, `sh spec/_fontes/frentes.sh pode-sair`: sai 1 se um plano diz não ou não tem a linha `pode sair:`, se o CI não está verde (`sem CI` passa; `sem gh`, `sem run`, `sem conferência` e pendente recusam) ou se a faixa traz arquivo de outra frente; tag e publicação seguem do dono.
3. **Claude Code.** `Agent` com `subagent_type: etapa`. O aninhamento está provado (Claude Code 2.1.334, 04/12/2026): o retorno de cada worker chega como mensagem à parte, então a etapa espera os retornos antes de fechar.
4. **OpenCode.** O aninhamento vem desligado: o `subagent_depth` padrão é 1 e o `task` de dentro de um subagente volta com "Subagent depth limit reached (1)" (medido no opencode 1.19.5, em 04/12/2026), e o kit não o liga. Cada etapa roda numa sessão própria: `opencode run --agent etapa "<prompt>"`. A peça é `mode: all`, porque `--agent` com um agente `subagent` cai no agente padrão. Dentro dela, delegar a worker é um nível só e funciona.
5. **Sessão pesada.** Com o contexto da sessão já grande (no Claude Code, o `aviso-contexto` mede, e a linha do cache de cada resposta diz quantos mil tokens seriam relidos), a condução vai a um subagente condutor, a peça `condutor` (`Agent` com `subagent_type: condutor`, nunca o agente genérico, que os projetos negam), também novo e no degrau `pleno`. Ele só conduz este laço (retomar do validador, uma `etapa` nova por etapa, as paradas de sempre) e devolve um retorno por fase. No Claude Code ele manda cada etapa num subagente `etapa` novo, e são três níveis abaixo da sessão principal (principal, condutor, etapa, executores): a medida de 06/12/2026 (Claude Code 2.1.322) fechou a cadeia, com `aninha: sim`. **No OpenCode**, que não aninha (medida de 06/12/2026, opencode 1.19.5: `Subagent depth limit reached (1)`; o kit não liga o `subagent_depth`), a peça `condutor` existe e não aninha: a sessão pesada a chama pelo `task`, um nível só, e ela, com o `task` negado, roda cada etapa numa sessão nova por `opencode run --agent etapa "<prompt>"` no `Bash`. A etapa delega aos executores num nível só. A cadeia pelo `Bash` foi medida na T-1602 do 071226-cada-sinal-ensina-o-plano.
6. **Fechar a fase com o CI conferido.** No fechamento, com uma frente ou com várias, a condução roda `sh spec/_fontes/frentes.sh ci --fechar`, que espera como o `--esperar` e se repete até somar 20 minutos, em chamadas de no máximo 9 minutos. Verde ou `sem CI` fecha a fase, e a linha `ci:` vai à `## Execução`. Vermelho é portão vermelho: uma correção, entregue a um executor e, vermelho de novo, `STATUS: bloqueado`. Pendente no teto é `STATUS: bloqueado` com o motivo `CI pendente`. `ci: não enviado (<sha curto>)` faz a condução enviar como "O git da frente" manda e repetir; sem permissão de push é `STATUS: bloqueado`. `ci: sem run` e `ci: sem gh (pulado)` vão tal qual à `## Execução`. `ci: sem conferência (<erro>)` também vai tal qual e, no `--fechar`, conta como pendente: tenta de novo e, no teto, é `STATUS: bloqueado` com o motivo `CI pendente`. Subcomando que sai com o uso fica registrado como `ci: sem conferência (ci.sh ausente)`.
7. **Para só em** bloqueio, portão vermelho após nova tentativa, decisão do dono (merge, tag, publicação, cota, direção) ou limite de uso. Fora disso segue até fechar a fase, e o que a spec precisa absorver, somado das etapas, se pergunta uma vez, no fim da fase.
8. **Limite sem adivinhar.** No limite a etapa para entre tarefas e devolve `STATUS: limite`. Como cada tarefa é um commit, a retomada é a linha `retomar`: o condutor a relê e manda de novo a mesma etapa quando o runtime voltar. O paralelismo é o `limite:` do grafo, igual nos dois runtimes.
9. **Retomar com a árvore suja.** O que a árvore tem de sujo na retomada é de uma tarefa cortada antes do commit, ou de outra sessão. Arquivo dentro do `escreve` de tarefa aberta da etapa: o diff parcial fica, e o worker o completa em vez de refazer. Arquivo fora de todo `escreve` da etapa não bloqueia: a tarefa cortada volta com o diff, e o que o worker não reconhecer como dela fica intocado e vai nomeado em `RESTA`. Nunca `git checkout`, `git restore`, `git stash` nem `git reset` para limpar a árvore.
10. **O juiz de trava.** O `painel:` do validador diz as tarefas de cada lente: depois da última etapa com tarefa na lente `trava e segurança` do `painel:`, o juiz de trava sobre o diff dessas tarefas, antes da próxima. O procedimento é o de `spec/_fontes/juiz.md`.

### Erro de montagem

Erro ou conflito na montagem de plano, frente, grafo ou tarefa se sinaliza e se corrige na origem: nunca se contorna nem se aceita como está. O catálogo das classes já vistas é `pecas/spec/templates/erros-de-montagem.md`, no kit.

- **A linha.** O executor (`etapa`, `pleno`, `mecanico`, `levantamento`, e o juiz) que achar um devolve, logo depois de `RESTA`, junto da linha do "o que a spec precisa absorver": `MONTAGEM: <o que> · <arquivo:linha> · <plano e tarefa envolvidos>`. Sem erro, a linha não aparece.
- **A etapa.** Para a tarefa afetada, não contorna, registra o caso em `## Comunicados` pelo `sh spec/_fontes/frentes.sh comunicar`, com o texto começando por `MONTAGEM <classe>:` (a classe do catálogo, ou `nova`) (no formato que o validador confere) e o devolve em `RESTA` como caso de correção: a sessão corrige o plano por emenda, registra e segue; o dono só decide o que muda AC, contrato, decisão ou entrega. Arquivo da outra frente vai em comunicado à dona, que faz a mudança, e a frente segue com o resto. O procedimento está na peça `etapa`.
- **Quem corrige.** Achado no **plano**, de juiz, `etapa` ou sessão, se sinaliza, não se corrige na execução: a linha `MONTAGEM:` e a correção proposta, em texto, vão à sessão, que emenda o plano; quem executa não edita o plano durante a execução, salvo o status, os registros e a emenda da sessão. Se o achado muda AC, contrato, decisão ou entrega, a tarefa afetada para e o dono é avisado; em projeto instalado, o bloqueante vai também à spec (`## Comunicados` do arquivo vivo e `spec/estado.md`). "Corrija antes de seguir" vale para o achado no **código** da tarefa, dentro do escopo dela. Registrar `## Conferência` e `## Execução` é escrita de registro e segue permitida.
- **O laço.** Todo `MONTAGEM:` vira, antes de o plano seguir, uma entrada do catálogo com checagem (caso no validador, teste da suíte ou `juiz`) e teste, ou fica como pendência explícita ao dono. Nunca "já sei, contornei".
- **A contagem.** `sh spec/_fontes/verificar-plano.sh --montagem` conta os casos por plano e por classe: é o número que diz se o erro diminui. Classe que se repete ganha checagem antes do próximo plano.
- **De volta ao kit.** Caso `nova` é o que o catálogo não tem, e a descrição vai genérica: sem nome de projeto, caminho, dado ou chave. O bloco `para o kit:` do `--montagem` lista os abertos; quem leva o caso ao kit (issue no repositório do prumo, ou sessão no kit) o fecha com `comunicar --fechado <id> "levado ao kit"`. No kit, o dono decide se vira classe.
- **A aprovação.** A regra é: antes de gravar `status: aprovado`, rode `sh spec/_fontes/verificar-plano.sh <arquivo>` no arquivo que tem o bloco `plano`, seja o plano, seja a feature (com os planos no ambiente à parte, `npx @bsdesenv/prumo ambiente receber` antes: o outro dev pode ter aprovado um plano com o mesmo arquivo): sai 0 e a conferência conjunta com os planos abertos não traz FALHA; com FALHA a aprovação não se grava e a falha vai ao dono como `MONTAGEM:`. O plano que nunca teve o bloco sai 1 nesse comando, e por isso se aprova sem ele: a conferência é a da feature. A `trava-aprovacao` nega a escrita de `status: aprovado` quando há FALHA no plano que tem o bloco.

### O passo de revisão

**Quando:** tarefa classificada em 3 ou 4 fases, ou antes de fechar uma feature. Tarefa de 1 a 3 arquivos não paga o custo: a conferência é inline, no próprio IMPLEMENT, sobre o diff. Chamar o agente `review` fora desse gatilho custa a releitura da `spec/` inteira por um diff que o principal já tem em contexto.

**Escopo:** `git diff` contra `HEAD`, **antes** do commit. `HEAD~1..HEAD` só quando o que se revisa já foi commitado. A profundidade sai da seção de delegação de `spec/roteamento.md`.

**Por cláusula, não só pelo que está sem teste.** Revisar só o que está sem teste perde o teste que prova pouco. No fechamento, cada `Então` e `E` do AC ganha uma revisão: o teste que a prova e a borda que ele não exercita, com arquivo:linha. O prompt está pronto em `spec/_fontes/revisao-fechamento.md`: preencher e enviar ao `pleno`, com teto de 20 turnos e retorno de formato fixo, até 15 linhas. Quem revisa a cláusula é o `pleno`. Sem segunda opinião aqui: o contraditório é dos juízes, em **Os juízes**.

**Triagem do que voltar:**

| Achado | Ação |
|---|---|
| Crítico | Corrigir agora, antes de qualquer outra coisa |
| Importante | Corrigir antes de seguir para a próxima tarefa |
| Menor | Vira uma linha em `spec/estado.md`; com `devs` 2 ou mais, na `### Frente <n>` da `## Execução` do plano (à parte, no fim da etapa) |
| Errado | **Rebater com argumento.** Revisor engana, e acatar por educação introduz o bug que ele inventou |

**Os juízes.** O contraditório é proporcional ao risco. O validador imprime o painel (`painel:`); plano que esperou na fila tem 1 juiz de direção ao chegar à frente, antes da aprovação, sem conferir linha; mecânica e texto, nenhum juiz. Quando roda, quem julga, o prompt, a triagem e o registro estão em `spec/_fontes/juiz.md`, lido só quando o painel roda.

---

## Manter a `spec/` verdadeira

Isto é obrigatório e é o que faz a pasta valer alguma coisa.

**Omissão é tão grave quanto contradição.** Uma spec que descreve 8 entidades num sistema que tem 9 não está incompleta, está **errada**: ela afirma implicitamente que são 8. Por isso os gatilhos vêm em duas famílias, e a segunda é a que mais escapa.

### Gatilhos de contradição

A tarefa torna falso algo que a `spec/` afirma:

- Contradiz algo em `produto.md`, `regras.md` ou `convencoes.md`.
- Responde uma pergunta que está aberta em `estado.md`.
- Confirma ou invalida uma suposição registrada.
- Muda o sentido de um termo do `glossario.md`.

### Gatilhos de omissão

A tarefa cria algo que a `spec/` não descreve:

| Criou | Atualizar |
|---|---|
| Entidade, tabela ou coluna nova | `produto.md`, seção de entidades. E o inventário, se houver |
| Módulo, tela, rota ou endpoint novo | `produto.md`, seção de módulos |
| Perfil, papel ou permissão nova | `produto.md` e `regras.md` |
| Termo de domínio novo aparecendo em código ou na tela | `glossario.md` |
| Dependência ou integração externa nova | `produto.md`, seção de ambiente |
| Comando novo de build, lint ou teste | `convencoes.md`, seção de verificação |
| Lacuna nova que a próxima sessão precisaria saber | `estado.md`, como `Q-xxx` |
| Nota menor ainda aberta na `### Frente <n>` quando o plano fecha | `estado.md` |
| Decisão que sobreviva à tarefa | `estado.md` |

### O ciclo

Sempre o mesmo: **detectar, perguntar, obter aprovação, atualizar**. Nunca atualizar a `spec/` sem aprovação, e nunca deixar de atualizar depois de aprovado. A aprovação vem **com o plano**, na linha "O que muda na `spec/`" do SPECIFY; o que a implementação descobrir fora dela é perguntado antes do commit, nunca no fim da sessão.

**Antes do commit, percorrer as duas listas em voz alta**, não só a primeira. Se nada disparou, dizer isso em uma linha e encerrar. A pergunta que pega o que escapa: *"o que existe no sistema depois desta tarefa que não existia antes, e a `spec/` não menciona?"*

Se a tarefa foi delegada a subagente, o relato dele traz uma linha "o que a spec precisa absorver". Ela é insumo, não veredito: conferir contra as duas listas antes de levar ao usuário.

---

## O que não fazer

- Não pular SPECIFY porque "é rápido". Três linhas custam quase nada e evitam retrabalho.
- Não rodar PLAN e TASKS em tarefa que não pede. Processo demais é tão caro quanto processo de menos.
- Não duplicar em `spec/features/` o que já está em `produto.md` ou `convencoes.md`. Referenciar.
- Não escrever critério de aceite não observável ("deve ser rápido", "deve ser seguro").
- Não escrever tarefa com placeholder. Passo que você não sabe escrever é pergunta, não é tarefa.
- Não marcar feature como implementada com suposição em aberto.
- Não commitar sem percorrer os gatilhos de **omissão**. Contradição é fácil de ver; entidade nova que ninguém registrou é o que apodrece a spec.
- Não dividir a feature entre devs sem perguntar quantos são, nem repetir a pergunta quando a pessoa já respondeu.
- Não repetir a pergunta de qual frente o dev pega quando o mapa `dev_<n>` já responde, nem perguntar o nome que o `git config user.name` já dá.
- Não executar tarefa de frente sem saber qual é a sua, nem deduzir pelo mapa vazio ou pelo que sobrou: pergunte e grave `dev_<n>`.
- Não tratar paralelismo como meta. Etapa larga sem contrato, sem dono de arquivo e sem revisão custa mais caro que a mesma fila em série.
- Não duplicar a lista de tarefas no plano e na feature: a fonte é o grafo da feature, e o plano só aponta.
