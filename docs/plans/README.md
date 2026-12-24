# Planos

Todo plano abre com a linha de status, como `status: concluído`, e a data. O vocabulário é concluído, absorvido (a decisão vive em outro plano), arquivado (o dono encerrou sem concluir), pendente, proposto ou aprovado. O que ainda falta se lista com `grep -lE 'status: (pendente|proposto|aprovado)' docs/plans/*.md`.

| Data | Plano | Status |
|---|---|---|
| 30/10/2026 | [Paralelismo seguro no plano](301026-paralelismo-seguro.md) | concluído |
| 30/10/2026 | [Loop engineering: estudo conferido, revisão e travas](301026-loop-engineering.md) | concluído |
| 02/11/2026 | [Análise de consumo automática: a IA julga a economia contra a qualidade](021126-analise-de-consumo.md) | concluído |
| 03/11/2026 | [Consumo contínuo: o projeto mede, o kit corrige, a atualização leva a todos](031126-consumo-continuo.md) | concluído |
| 12/11/2026 | [Avaliação macro: padrão de mercado, responsabilidades e loop engineering](121126-avaliacao-macro.md) | absorvido pelo programa revisado |
| 12/11/2026 | [Programa kit profissional: versão, módulos, processo enxuto e loop](121126-kit-profissional.md) | absorvido pelo programa revisado |
| 12/11/2026 | [Frentes: dividir um plano entre devs sem um atrapalhar o outro](121126-frentes-entre-devs.md) | absorvido em parte pela D10 do 041226-4; a trava `.claude/frente` fica para depois |
| 12/11/2026 | [Programa do kit, revisado: síntese da sessão e revisão de engenharia de IA](121126-programa-revisado.md) | concluído em 04/12/2026, substituído pelo 031226 |
| 12/11/2026 | [F0 Medida: CI do kit, linha de base por sessão e avaliação v0](121126-f0-medida.md) | concluído |
| 13/11/2026 | [F1 Custo: as alavancas, medidas em produção](131126-f1-custo.md) | concluído em 04/12/2026; a alavanca 5 foi para Herdado dos planos antigos |
| 13/11/2026 | [F2 Plataforma: a atualização mecânica, a versão e as respostas da instalação](131126-f2-plataforma.md) | concluído em 04/12/2026; o vídeo ficou fora do kit |
| 19/11/2026 | [Programa: kit pronto para compartilhar](191126-programa-kit-compartilhavel.md) | arquivado: plano 1 entregue na v1.4.0; planos 2 e 3 em parte; 4 e 5 arquivados |
| 19/11/2026 | [Plano 1: travas que barram em qualquer falha](191126-1-travas-que-barram.md) | concluído |
| 19/11/2026 | [Plano 2: kit genérico e independente](191126-2-kit-generico-e-independente.md) | concluído em 04/12/2026; a entrega 9 foi para Herdado dos planos antigos |
| 19/11/2026 | [Plano 3: doc para qualquer dev](191126-3-doc-para-qualquer-dev.md) | concluído em 04/12/2026; a entrega 5 foi para o 191126-4 e a 7 para Herdado dos planos antigos |
| 19/11/2026 | [Plano 4: AGENTS.md como arquivo de instrução](191126-4-agents-md.md) | arquivado, fora do crítico, pelo dono em 08/12/2026 |
| 19/11/2026 | [Plano 5: spec no git, a porta de entrada e o segundo dev](191126-5-spec-no-git-e-segundo-dev.md) | arquivado, fora do crítico, pelo dono em 08/12/2026 |
| 22/11/2026 | [Contexto de time: enxuto, curado e verificado](221126-contexto-de-time.md) | arquivado, fora do crítico, pelo dono em 08/12/2026 |
| 22/11/2026 | [Escala organizacional: o que é do kit, o que é da plataforma e onde entra o GraphRAG](221126-escala-organizacional.md) | arquivado, fora do crítico, pelo dono em 08/12/2026 |
| 23/11/2026 | [Arquitetura de contexto da equipe: papéis, escolhas e caminho de escala](231126-arquitetura-de-contexto-da-equipe.md) | arquivado, fora do crítico, pelo dono em 08/12/2026 |
| 26/11/2026 | [Cache de contexto: o que a instalação do kit organiza, mede e avisa](261126-cache-de-contexto.md) | concluído |
| 27/11/2026 | [Instalador por linha de comando: npx com a mesma qualidade da instalação por agente](271126-instalador-npx.md) | concluído |
| 27/11/2026 | [Instalador com cara de produto: apresentação de terminal e remover](271126-instalador-ux-remocao.md) | concluído |
| 27/11/2026 | [Instalador com experiência de produto: seletor por seta, cabeçalho e remover moderno](271126-2-instalador-experiencia.md) | concluído |
| 28/11/2026 | [Uma experiência profissional e coerente para instalar, atualizar e remover](281126-trio-cli-experiencia.md) | concluído |
| 28/11/2026 | [Cabeçalho de produto para instalar, atualizar e remover](281126-cabecalho-cli.md) | concluído |
| 28/11/2026 | [Organização do repositório: raiz limpa, o que é do projeto separado do que é do kit](281126-organizacao-do-repositorio.md) | concluído, com desvios |
| 28/11/2026 | [Ajustes de engenharia: o que um sênior faria no kit, em ordem](281126-ajustes-de-engenharia.md) | arquivado: o B3 foi feito em 797d34c |
| 28/11/2026 | [Escolha de modelos por harness: o instalador pergunta, e cada runtime aceita o que sabe](281126-escolha-de-modelos-por-harness.md) | concluído |
| 29/11/2026 | [Revisão sênior para o merge da desenv na main: correções, provas e portão de saída](291126-revisao-para-merge.md) | concluído |
| 30/11/2026 | [Segunda revisão da desenv antes do merge: achados julgados e plano de correção](301126-revisao-2-para-merge.md) | concluído |
| 30/11/2026 | [O kit é soberano, as perguntas voltam, e o roteiro funciona antes da publicação](301126-2-kit-soberano-e-voltar.md) | concluído |
| 01/12/2026 | [Abertura pública: repositório limpo, README de entrada e site](011226-abertura-publica.md) | concluído |
| 01/12/2026 | [Organização do kit: a raiz por papel, sem quebrar quem já instalou](011226-2-organizacao-do-kit.md) | concluído |
| 01/12/2026 | [A vitrine mostra o caminho, não a economia, e a tabela dos runtimes diz o que o código faz](011226-3-vitrine-e-tabela-dos-runtimes.md) | concluído |
| 01/12/2026 | [Medição honesta: sem preço não vira melhora](011226-4-medicao-honesta.md) | concluído, na v1.1.0 |
| 01/12/2026 | [O escalonamento na prática: por que o médio leva quase todo o trabalho delegado](011226-5-escalonamento-na-pratica.md) | concluído |
| 02/12/2026 | [A medida do escalonamento: retrabalho por executor, escrita pelo Edit e roteamento por tarefa](021226-medida-do-escalonamento.md) | concluído, na v1.1.0 |
| 02/12/2026 | [O instalador no prumo: o fio como trilho, uma pergunta de entrada e o fim que mostra o que é seu](021226-2-instalador-no-prumo.md) | concluído, na v1.3.0 |
| 03/12/2026 | [O kit dono do código, o projeto dono dos dados: o fim das instâncias mistas](031226-o-kit-dono-do-codigo.md) | arquivado: F0 entregue na v1.4.1; F1 em parte pelo 041226-5; F2 a F7 arquivadas pelo dono |
| 04/12/2026 | [O juiz independente no prumo: o portão antes do código](041226-juizes-e-arquitetura.md) | concluído em 08/12/2026: entregue pelo 051226-7; o lembrete no aviso-plano não entrou |
| 04/12/2026 | [A economia do prumo no próprio kit](041226-2-economia-no-proprio-kit.md) | absorvido pelo 041226-4 |
| 04/12/2026 | [F0 — v1.4.1: os defeitos que travam hoje (arquivo vivo da fase)](041226-3-f0-os-defeitos-que-travam.md) | concluído, na v1.4.1 |
| 04/12/2026 | [A otimização pela F0: medidor, laço, regras e revisão](041226-4-otimizacao-pela-f0.md) | concluído em 04/12/2026, conferido pelo juiz de nível 2 |
| 04/12/2026 | [Frente B: o atualizar.py em módulos](041226-5-componentes-do-atualizar.md) | concluído em 05/12/2026 (aprovado em 04/12/2026) |
| 04/12/2026 | [O degrau pela avaliação: o leve primeiro](041226-6-o-leve-primeiro.md) | concluído em 05/12/2026 (aprovado em 04/12/2026), conferido pelo juiz de nível 2 |
| 05/12/2026 | [A sessão orienta o uso, na língua de quem usa](051226-1-orientar-o-uso.md) | concluído em 05/12/2026 (D9 e D10 aceitas) |
| 05/12/2026 | [Frentes sem brecha: N devs, N frentes, um ou vários planos](051226-2-frentes-sem-brecha.md) | concluído em 07/12/2026 |
| 05/12/2026 | [A etapa no degrau pleno, se a medida mostrar que a qualidade fica](051226-3-a-etapa-no-degrau-pleno.md) | concluído em 06/12/2026 |
| 05/12/2026 | [O contrato depois da aprovação: quem muda um AC ou um D, e com que registro](051226-4-o-contrato-depois-da-aprovacao.md) | arquivado: a regra já vale pela skill |
| 05/12/2026 | [O custo da etapa: medir a causa das respostas de uma ferramenta só e das negações, e só depois corrigir](051226-5-o-custo-da-etapa.md) | concluído em 06/12/2026; os pontos (a) a (f) ao dono seguem no 071226-2 (a criar) |
| 05/12/2026 | [O guia de quem executa: o plano em linguagem de gente, com desenhos, e a ação humana no grafo](051226-6-o-guia-de-quem-executa.md) | arquivado, fora do crítico, pelo dono em 08/12/2026 |
| 05/12/2026 | [Os juízes do prumo: a regra que só existia na sessão do dono vira peça, levada a quem instala](051226-7-os-juizes-do-prumo.md) | concluído em 07/12/2026 |
| 07/12/2026 | [Cada sinal ensina o plano: o erro de montagem contado, coberto, levado aos projetos e trazido de volta ao kit](071226-cada-sinal-ensina-o-plano.md) | concluído em 08/12/2026 |
| 07/12/2026 | [O atrito da execução: a negação que se evita, a busca que passa, a descida do pleno medida, a parada que vai ao dono e a remoção que não quebra o plugin](071226-2-o-atrito-da-execucao.md) | arquivado: a T-1703 é candidata a um plano próprio |
| 08/12/2026 | [Nenhum termo chega ao GitHub](081226-nenhum-termo-chega-ao-github.md) | concluído em 09/12/2026 |
| 09/12/2026 | [Auditoria arquitetural: as travas que deixam passar, o executor que morre no teto e a doc que diverge](091226-auditoria-arquitetural.md) | concluído em 10/12/2026 |
| 09/12/2026 | [Qualidade estrutural: a instância que o atualizar não traz, a sobra do remover e uma fonte só por regra](091226-qualidade-estrutural.md) | concluído em 13/12/2026 |
| 10/12/2026 | [Onde mora o ambiente de IA: três cenários por projeto](101226-ambiente-fora-do-repositorio.md) | decidido em 14/12/2026: aprovado; a F1 (141226-2) concluída em 15/12/2026; a F2 (151226) proposta; seguem F3 e F4 |
| 10/12/2026 | [A trava que não passa calada: várias linhas, o psql, a regra que falha e a conf lida como dado](101226-2-a-conf-lida-sem-executar.md) | concluído em 11/12/2026; CI verde nas três pernas; a 1.6.1 (versão, tag e publicação) é do dono |
| 11/12/2026 | [Parecer de consumo de 11/12/2026](111226-parecer-de-consumo.md) | decidido em 14/12/2026: melhorias 1, 2 e 3 aprovadas |
| 14/12/2026 | [Consumo: as três melhorias aprovadas no parecer de 11/12/2026](141226-consumo-tres-melhorias.md) | arquivado em 14/12/2026: as três tarefas concluídas; os quatro itens abertos vão ao próximo parecer de consumo |
| 14/12/2026 | [Ambiente F1: a escolha por grupo, o cenário "só nesta máquina" e a mensagem neutra](141226-2-ambiente-f1-escolha-por-grupo.md) | concluído em 15/12/2026 |
| 14/12/2026 | [O leitor único do shell: a trava confere o que o shell rodaria, e não o texto que foi escrito](141226-3-o-leitor-unico-do-shell.md) | substituído em 16/12/2026 pelo [161226-guarda-de-comandos](161226-guarda-de-comandos.md): a F1 reaproveita o leitor dele |
| 15/12/2026 | [Ambiente F2: o repositório à parte, o comando `ambiente` e a ponte](151226-ambiente-f2-repositorio-a-parte.md) | concluído em 16/12/2026; saiu na 1.7.0 |
| 16/12/2026 | [A guarda de comandos: um motor que entende o comando, com regras em dado](161226-guarda-de-comandos.md) | decidido em 16/12/2026: aprovado pelo dono; a F1 é o 161226-2 |
| 16/12/2026 | [Guarda F1: o segredo, no Bash dos dois runtimes](161226-2-guarda-f1-segredo.md) | concluído em 20/12/2026; sai como 1.8.0 |
| 20/12/2026 | [O instalador sem dúvida: um fim só, o Recomendado num Enter e tudo em português](201226-instalador-sem-duvida.md) | concluído em 22/12/2026; saiu na 1.7.0, junto com o 221226, que leva a leitura das telas pelo dono |
| 21/12/2026 | [A execução livre dentro da frente e a montagem que barra o uso entre frentes](211226-montagem-de-plano.md) | concluído em 22/12/2026; saiu na 1.7.0, junto com o 201226 |
| 22/12/2026 | [Continue a instalação: o fim do instalador abre o assistente, e a frase vira três palavras](221226-continue-a-instalacao.md) | concluído em 23/12/2026; saiu na 1.7.0; o resto do teste do dono no VS Code, se ele quiser, está na lista abaixo |
| 22/12/2026 | [A espera mais curta: o teste da trava em partes, os de uma tarefa juntos e o prazo do cache por agente](221226-2-a-espera-sem-regravar.md) | concluído em 23/12/2026; sai na versão seguinte à 1.7.0 |
| 24/12/2026 | [O pacote leva só o texto antigo que alguém lê](241226-o-pacote-so-com-o-que-se-le.md) | aprovado em 24/12/2026 |

## Em andamento

- o [241226](241226-o-pacote-so-com-o-que-se-le.md), o pacote menor: aprovado em 24/12/2026, em execução.

A ordem do dono em 24/12/2026: o pacote menor (241226), a 1.8.0 (a guarda do 161226-2, a espera mais curta do 221226-2 e o pacote menor) e, depois, os dois devs no mesmo plano, que vão à 1.9.0.

Candidato, sem plano aberto:

- a T-1703 do [071226-2](071226-2-o-atrito-da-execucao.md), o medidor que conta a descida do pleno ao mecânico, como plano próprio.
- o corpo da peça `etapa` passa do limite do `verificar-preambulo.sh` (9,5 KB para 5 KB; já passava antes do 091226, que somou a regra de orçamento): decidir o que sai do corpo, como plano próprio.
- na próxima versão maior: o `pecas/scripts/frentes/trailer.sh` sai 2 na guarda de subcomando, como os outros oito scripts de frentes (hoje sai 1, `:44`); QF-005 do [091226-qualidade-estrutural](091226-qualidade-estrutural.md), respondida pelo dono em 09/12/2026.
- as peças da trava protegidas contra a escrita do agente: a `safety-net.conf`, o `safety-net.sh` e o `settings.json` fora do `deny`, a escrita pelo Bash em caminho do `deny`, que o safety-net não confere (vale para o `.env`; em subagente, o `cp` passa pela `trava-escrita`), e a entrega aos projetos que já instalaram, como plano próprio (D9 do [101226-2](101226-2-a-conf-lida-sem-executar.md)). A parte do `.env` (a escrita pelo Bash em caminho do `deny`) entra na F1 do [161226-guarda-de-comandos](161226-guarda-de-comandos.md).
- o próximo parecer de consumo confere os quatro itens abertos do [141226-consumo-tres-melhorias](141226-consumo-tres-melhorias.md) (a linha de base depois da chegada da melhoria 1, o efeito das melhorias 1 e 2 e a linha `Bash por tamanho` com o número real), numa janela com 100 chamadas ou mais.
- o `atualizar` que não troca nem avisa a peça personalizada (item 2 do relatório de instalação da 1.6.2), num plano próprio e pequeno (o item 4, o detector que acusava o comentário do `settings.json`, fechou no 221226, E5): o desenho está na seção "Os outros itens do relatório" do [161226-guarda-de-comandos](161226-guarda-de-comandos.md). Vale também para os agentes, mesmo sem mudança do projeto (provado em 23/12/2026, no [221226-2](221226-2-a-espera-sem-regravar.md)): quando o agente muda no kit, o `atualizar --aplicar` não troca o arquivo, não diz nada e grava a versão nova; hoje quem o porta é o assistente, pelo Passo 4 do `ATUALIZAR.md`. **Dois juízes recusaram a troca automática do modelo em 24/12/2026:** ela não alcança o que o assistente já preencheu; tiraria, sem avisar, um servidor configurado (o `settings.local.json` da 1.6.2 para a 1.7.0); e poria arquivo novo junto de trava antiga mantida pela pessoa. O pacote também guarda os hashes sem a versão, e por isso não sabe dizer o que mudou desde a instalada. O que já serve é o aviso por texto antigo (`lacunas_aposentadas`, no `maquina.json`), usado na 1.8.0 para a tabela de casos da trava. Falta o aviso para os outros modelos que mudam.
- pendência da guarda, para a F2 do [161226-guarda-de-comandos](161226-guarda-de-comandos.md): `-S` e `-G` em `so_texto.opcoes.git` do `programas.json`, com um caso `P` para cada (`git log -S.env`, `git log -G.env`). O valor é texto de busca, como o `--grep`, e esses comandos passam na trava de hoje; com o valor de opção colado conferido, a guarda da F1 os barra (falso positivo, achado na T-2402, decisão do dono em 16/12/2026)
- pendência da guarda, para a F2 ou um plano próprio: **copiar, empacotar ou enviar a pasta inteira** leva o `.env` junto e passa (`scp -r .`, `rsync -a .`, `zip -r a.zip .`, `tar czf a.tgz .`, `cp -r .`), na 1.7.0 e hoje. A T-2414 do [161226-2](161226-2-guarda-f1-segredo.md) recomendou um plano próprio logo depois da F1, e a recomendação não tinha chegado a este índice; o juiz das promessas da 1.8.0 achou de novo em 24/12/2026. Na 1.8.0 sai como limite escrito, na seção 10.1B da `docs/DOCUMENTACAO.md`.
- pendência da guarda, para a F2, e **antes de a trava antiga se aposentar**: a opção que só carrega o arquivo vale em qualquer posição (`_carregadas`, no `segredo.py`). `dotenv -- tail -f .env` passa hoje, e `cat -- --env-file .env` só barra pela trava antiga: a guarda sozinha o deixa passar. A regra que fecha: a opção vale antes do `--` e do comando que o programa roda, e o `list`, o `get` e o `-p` do dotenv não contam como carregar. Só depois dela entram `foreman -e`, `honcho -e`, `godotenv -f`, `env-cmd -f` e o `--env-file-if-exists` do Node, que passavam na 1.7.0 e barram na 1.8.0. Dois juízes recusaram entrar com os nomes antes da regra, em 24/12/2026.
- pendência da trava, do [201226](201226-instalador-sem-duvida.md): avaliar um aviso no Stop quando o `.mcp.json` ou o `opencode.json` ganha servidor: com `enableAllProjectMcpServers: true`, o servidor gravado sem o sim liga na próxima sessão (NOTA da rodada 3 do plano 201226)
- pendência da trava, do [211226](211226-montagem-de-plano.md): ela barra `git restore` com `--staged` em todo caminho que começa por ponto (`.claude/x`, `.github/x`), e esse comando só tira do stage. O pre-commit já não o ensina; avaliar se a regra separa o `.` sozinho do caminho que começa por ponto
- pendência do pre-commit, do [211226](211226-montagem-de-plano.md): num projeto que libera a pasta `.claude/` inteira na `versionar_apesar`, o `safety-net.log` passa no commit (medido em 22/12/2026). Avaliar deixar o log e o `settings.local.json` sempre fora, como já é no ambiente à parte
- **na 1.9.0, 1º** (decisão do dono em 23/12/2026, com a versão acertada em 24/12): dois devs dividindo um mesmo plano com o ambiente à parte, a F4 do [101226](101226-ambiente-fora-do-repositorio.md). É o que falta para a equipe.
- **na 1.9.0, 2º** (decisão do dono em 22/12/2026): enviar e receber sozinhos junto do `push` e do `pull` do código, se ainda fizer falta. Na 1.7.0, quem faz isso é o assistente.
- **recomendada, à espera do lugar na fila, a instalação leve** (achado do [221226](221226-continue-a-instalacao.md), nas provas com o Claude Code real em 22/12/2026): num projeto de 4 arquivos, a instalação inteira levou mais de 23 minutos, 163 mil tokens de contexto e US$ 2,87, sem terminar; só o `COMO-REPLICAR.md` pesa uns 27 mil tokens, relidos em toda chamada. Já era assim na 1.6.2. Desenho a avaliar: preencher por script o que é mecânico, partir o roteiro por passo e pedir ao assistente só o que depende de ler o projeto
- o `instalador/ambiente/ponte.py` regrava o mapa de tarefas do projeto sem gravação atômica: disco cheio ou interrupção podem deixar o arquivo cortado (achado do 221226, E10, em 22/12/2026)
- pendência da trava, do [221226](221226-continue-a-instalacao.md): a `trava-aprovacao` só olha a edição por `Edit` e `Write`. O `status: aprovado` gravado por um script no `Bash` passa mesmo com FALHA no validador (aconteceu em 22/12/2026, com outro plano ainda ativo). Avaliar a mesma conferência no commit, que pega qualquer caminho de escrita.
- pendência da trava, do lançamento da 1.7.0 (23/12/2026): ela barra também o `git branch -d`, que só apaga ramo já juntado, e a mensagem fala do `-D`. A regra não olha a maiúscula (`pecas/claude/hooks/safety-net.sh`), e os casos de teste só têm o `-D`. Avaliar: deixar passar o `-d`, com caso nos dois sentidos.
- pendência do dono, do [221226](221226-continue-a-instalacao.md), se ele quiser: o resto do teste no VS Code (a extensão, o terminal do editor e as telas do 201226) e o OpenCode aberto no navegador, de que só o servidor foi testado
- pendência do medidor, do [221226-2](221226-2-a-espera-sem-regravar.md): na primeira fase rodada depois de 23/12/2026, `medir-consumo.py --dias N`, só com os dias de depois. Se a linha da `etapa` ainda disser 1 h (de 14 a 23/12 ela esperou uma vez a cada 14 ou 15 turnos), o `cacheTtl` no cabeçalho da `etapa` deste repositório vai ao dono como proposta; o mesmo vale para o `condutor`, que esperou uma vez a cada 5
- pendência do `remover`, do [221226](221226-continue-a-instalacao.md): ele não diz o que deixa. Ficam o `.claude/precos.json`, o `consumo-baseline.json` e o `consumo-kit`, gravados pelo uso, e, depois de o OpenCode rodar, o `.opencode/node_modules`, o `package-lock.json` e o `.gitignore`, criados por ele (achado dos juízes, em 22/12/2026)
- pendência do texto sem acento, do [221226](221226-continue-a-instalacao.md): o medidor de consumo, os `verificar-*.sh`, o `aviso-travas.py`, o `post-commit` e os `release-*.yml` ainda falam sem acento; as travas já foram acertadas (E25)
- pendência do `ambiente clonar`, do [221226](221226-continue-a-instalacao.md): sem resposta gravada sobre a trava, o comando mostra `--trava sim|nao` sem o comando inteiro; pelo `instalar`, em "Usar o ambiente da equipe", a pergunta aparece
- pendência do ambiente à parte, do [221226](221226-continue-a-instalacao.md): um `push` parado na rede segura os outros comandos do ambiente (dá para cancelar com Ctrl+C)
- pendência do `ambiente clonar`, do [221226](221226-continue-a-instalacao.md): com o servidor cujo histórico foi refeito, não há comando próprio; vale o passo a passo da documentação
- pendência da saída sem terminal, do [221226](221226-continue-a-instalacao.md): a frase `atualizar.py --aplicar saiu N` ainda aparece ali, onde só o assistente lê
- pendência do fim da instalação, do [221226](221226-continue-a-instalacao.md): quem só usa o OpenCode e vem da 1.6.2 lê em "Falta você" o pedido de apagar as regras `Write(...)`, que só incomodam no Claude Code
- pendência do ambiente à parte, do [221226](221226-continue-a-instalacao.md): com o servidor numa pasta do computador, as mensagens dizem "Enviado: 5 commits a local" e "Ambiente trazido de local"; falta um nome que se leia
- pendência do mapa de tarefas, para a F4 do [101226](101226-ambiente-fora-do-repositorio.md): com dois devs no ambiente à parte, o `post-commit` lê só o mapa do computador; se a Ana concluiu as tarefas e o plano segue aprovado, o commit comum do Beto recebe o aviso até o plano fechar
- **o pedido da máquina do macOS que se refaz sozinho**, depois da 1.8.0: quando falta máquina arm64 (`macos-15`), o GitHub cancela em 15 min e o pedido se refaz à mão (`gh run rerun <rodada> --failed`); em 22 e 23/12/2026 houve commit com nove pedidos. O `macos-15-intel` foi usado em 24/12/2026 (7e5d9a7) e saiu no mesmo dia (1142a37): acha máquina na hora, mas levou 60 e 49 min e reprovou cinco e três testes, só por tempo. A escolha dos juízes: um workflow que refaz o pedido, só com a anotação "not acquired by Runner" e com limite de vezes, num job que espera em laço. Ele só vale na `main`, com `actions: write` e `checks: read`, e o envio lá é do dono.
- ideias da guarda deixadas para depois na emenda de 17/12/2026 do [161226-2](161226-2-guarda-f1-segredo.md), sem fase: perguntar ao próprio `rg` o que ele lê (`rg --files` com os mesmos filtros; uma sonda bateu em 22 de 22 casos no `rg` 15.0 e no 15.2), o que fecharia o `L` da ordem dos globs se a guarda achar o mesmo `rg` que o comando usa; e o `sh x.sh "texto que cita .env"`, que segue como antes.
- as duas classes novas do catálogo de montagem (`pecas/spec/templates/erros-de-montagem.md`) achadas no [161226-2](161226-2-guarda-f1-segredo.md), cada uma como checagem do `verificar-plano.sh` com fixture e teste, num plano próprio e pequeno: o `escreve` que cita caminho que não existe e que a tarefa não cria (C-181226-0853: o `DOCUMENTACAO.md` na raiz, com a documentação em `docs/`); e a prova que mede um teto gasto em código fora do `escreve` da tarefa (C-171226-0758). Fica para desenhar com juízes como o validador sabe que a tarefa cria o caminho. Decisão delegada pelo dono em 18/12/2026.
- pendências da guarda, do [161226-2](161226-2-guarda-f1-segredo.md): o `usos.py` toma o valor de `-A 3` e de `-m 1` como o padrão do grep (o `busca.py` compensa com o `_dados_ao_grep`, e o `grep -A 3 .env src` barra a mais); chaves com mais de 256 combinações em `{.,}env{a,b}…` passam; com nullglob, `grep -r x *.md` sem .md busca a pasta atual e passa; o teste de código morto casa uso por nome e chave por texto, sem caso de else/finally.
- o portão local igual ao CI, por decisão do dono em 20/12/2026, depois da F3 e da F4 do ambiente: o `testar.sh` roda também no Python 3.8 (pelo `uv`) e o shellcheck 0.11 pinado, e uma checagem pega as armadilhas de portabilidade do macOS. Desde 10/12/2026, 14 de 42 rodadas do CI falharam, quase todas por ambiente (3.8, macOS ou shellcheck), e não pela lógica.

- **a segunda metade da guarda**, a F2 e a F3 do [161226-guarda-de-comandos](161226-guarda-de-comandos.md), confirmada pelo dono em 24/12/2026: as regras de stack saem do kit para a lista do ambiente, e a trava antiga (o `safety-net.sh`, 1.776 linhas) se aposenta. Proposta da sessão, à espera do dono: vir antes dos dois devs, e a F2 proteger também os arquivos da própria trava, com a mesma regra que protege a lista do ambiente.
- o parecer do OpenCode 2 (`@opencode/cli`): o plugin da 1.x não carrega nele e a trava não roda. O `instalar`, o `atualizar` e o `conferir-maquina.sh` já avisam; falta decidir se o kit passa a atendê-lo.
- a F3 do [101226](101226-ambiente-fora-do-repositorio.md): o próprio prumo guardar os planos num repositório à parte, fora do público. Ficou sem lugar na fila quando a F4 passou à frente, em 22/12/2026.

Um plano ativo por vez: o validador recusa um segundo plano `aprovado` ou `em-implementacao` na mesma pasta (b90797b, e9bbd46). A ideia nova fica numa linha deste índice até chegar a vez dela.

## Arquivados

Encerrados pelo dono em 08/12/2026, sem concluir. O arquivo de cada um fica, com a nota no cabeçalho.

- [031226-o-kit-dono-do-codigo](031226-o-kit-dono-do-codigo.md): F0 entregue na v1.4.1; F1 em parte pelo 041226-5; F2 a F7 arquivadas.
- [191126-programa-kit-compartilhavel](191126-programa-kit-compartilhavel.md): plano 1 entregue na v1.4.0; planos 2 e 3 em parte; 4 e 5 arquivados.
- [051226-4-o-contrato-depois-da-aprovacao](051226-4-o-contrato-depois-da-aprovacao.md): a regra de quem muda o plano já vale pela skill, na seção "Erro de montagem", item "Quem corrige".
- [071226-2-o-atrito-da-execucao](071226-2-o-atrito-da-execucao.md): a T-1703 fica como candidata a plano próprio.
- [281126-ajustes-de-engenharia](281126-ajustes-de-engenharia.md): o B3 foi feito em 797d34c.
- [191126-4-agents-md](191126-4-agents-md.md), [191126-5-spec-no-git-e-segundo-dev](191126-5-spec-no-git-e-segundo-dev.md), [221126-contexto-de-time](221126-contexto-de-time.md), [221126-escala-organizacional](221126-escala-organizacional.md), [231126-arquitetura-de-contexto-da-equipe](231126-arquitetura-de-contexto-da-equipe.md) e [051226-6-o-guia-de-quem-executa](051226-6-o-guia-de-quem-executa.md): fora do crítico.
