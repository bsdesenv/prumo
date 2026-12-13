# Qualidade estrutural: a instância que o atualizar não traz, a sobra do remover e uma fonte só por regra

> 09/12/2026 · kit `prumo` · arquivo vivo · status: aprovado em 11/12/2026 · devs: 1 ·
> Nasce da auditoria estrutural pedida pelo dono em 09/12/2026, pela lista de revisão dele (8 dimensões, regras de ouro e restrições). Os achados passaram por 3 juízes; as propostas rodaram em clones, pelo pacote do npm (instalar, atualizar a partir da 1.4.1 e da 1.5.1 publicadas, remover), com o portão inteiro e mutação (ver `## Prova prática`).
> Linha de base: `sh testar.sh` em 5999cbd, 88 harnesses: 86 verdes, o `codificacao` vermelho pelas provas do 091226 (achado C1, a corrigir fora deste plano, antes do push) e o `frentes-cenario` intermitente sob carga (achado C2).

pode sair: não — as tarefas fecharam e o CI do push está verde; faltam a rodada do pull request e os dois itens da tabela NÃO CONFERIDO que dependem dela.

## Contexto

Quem atualiza a partir de uma versão publicada não recebe os arquivos que o kit ganhou depois da instalação: de 1.4.1, faltam nove, entre eles quatro agentes e três catálogos que as peças atualizadas citam, e o diagnóstico seguinte diz que está tudo em dia. O remover deixa o `.claude/settings.json` de quem atualizou e o `__pycache__` dos hooks. Regras e leituras estão copiadas em três a cinco lugares, e as funções da lista do dono (o `main` do atualizar e do instalar, o resumo do medidor e o padrão `aplicar`) misturam responsabilidades.

O resto está saudável: nenhum código morto, nenhum problema de portabilidade, os agentes saem de uma fonte só com teste, e as camadas do instalador têm teste de arquitetura.

Método: levantamentos (modelo leve), medição ANTES pelo pacote (18 cenários), 3 juízes (modelo médio, o autor no forte) que receberam só as alegações e as fontes, 7 protótipos em clones (DEPOIS pelo pacote, portão inteiro e mutação) e o shellcheck 0.11.0 numa pasta temporária, liberado pelo dono, fora do kit.

Este plano reúne os achados julgados, as decisões e as tarefas. Nada dele foi feito na árvore do kit; os protótipos estão nas provas.

## Fora de escopo

- O que o 091226 cobre (doc e índice, regras sem caso, faixas, orçamento dos executores, gravador atômico, duplicatas do instalar e do remover, fable, linha SKILLS, travas do safety-net e avisos) não se repete aqui. As tarefas que escrevem arquivos que o 091226 muda dizem isso no contexto (D3).
- Código de saída: só documentado (QF-004 do 091226). O `trailer.sh` sai 2 só na próxima versão maior (QF-005, respondida); a linha de candidato está no índice (`docs/plans/README.md`).
- O `safety-net.sh` não muda neste plano: a extração do Python embutido e o leitor único de linha de shell ficam para um plano próprio (QF-006, respondida), com as condições na linha de candidato do índice.
- Funções longas fora da lista do dono (`respostas.resolver` 274 linhas, `remocao.planejar` 269, `trava-escrita.destinos_python` 199, `medir_claude` 181, `regra.varrer` 133, `git._ignorar` 101): dívida registrada (B1), sem tarefa.
- A saída do `verificar-plano.sh` que repete os avisos já triados (C5): medida, sem desenho provado; mudar essa saída mexe com quem a lê (frentes, aviso-plano, trava-aprovacao).
- O `\>` dentro de `[` em `pecas/scripts/verificar-documentacao.sh:246` e `:267` (SC3012): fora do POSIX, aceito por dash, bash, ash e o sh do macOS; nota, sem tarefa.
- O achado C1 (o portão vermelho pelas provas do 091226): é do 091226; a sessão principal corrige antes do push.

---

## Decisões

- **D1. Ordem do menor risco ao maior.** Primeiro o portão e o CI, depois as refatorações provadas, as correções provadas com mudança de comportamento, as refatorações a provar e, por último, a correção a provar. Refatoração nunca no mesmo diff que lógica. Mudança de comportamento entra marcada no `CHANGELOG.md`. Tarefa que muda arquivo que o `spec-acompanha` cobre leva a doc ou `Spec-OK:` no commit.
- **D2. Comportamento congelado antes de refatorar.** Cada refatoração tem caracterização (teste que passa antes e depois) e termina com o `provas/pacote.py` sem diferença nos 18 cenários (códigos, árvore, saída, hook e sobra do remover). Um byte diferente para a tarefa.
- **D3. Depois do 091226, reancorado.** Os patches das provas são de 5999cbd e provam o desenho; não se aplicam às cegas. A tarefa que escreve arquivo que o 091226 muda (atualizar.py, instalar.py, instalador/acoes.py, instalador/remocao.py, instalador/borda/settings.py, projeto.py, migracao.py, maquina.json, aviso-contexto.py, medir-consumo.py, testar.sh, tests/instalar-cli.test.py) reancora as linhas no código de então.
- **D4. O shellcheck é ferramenta de CI, não dependência do kit.** O passo roda só no ubuntu-24.04 do CI, como a trava de genérico. O teste do mecanismo usa um shellcheck falso, então o `sh testar.sh` segue sem ele. Só aviso novo barra; a linha de base guarda a versão no cabeçalho.
- **D5. Portão curto.** Verde numa linha; `-v` mostra tudo, como hoje. A falha diz o código de saída, e que a saída veio vazia quando veio; as linhas de falha e as 15 últimas seguem como hoje. É a saída do portão do kit, não do projeto de quem usa.
- **D6. A biblioteca de frentes só define funções.** Sem o `comum.sh`, o `sh` para (fecha) e cita o arquivo; nenhuma guarda a mais em cada script.
- **D7. Uma leitura da tabela de preços.** A tabela com defeito vira tabela vazia nos três consumidores (hoje, só a statusline segue; o aviso-contexto e o medidor caem com traceback). A leitura vira a peça `pecas/claude/tabela_precos.py`, com `requer: ["custo", "rodape"]`, a primeira do manifesto a usar o `requer` em lista, que o instalador já lê.
- **D8. O safety-net fica como está neste plano.** As travas mudam pelo 091226 (T-1816 a T-1821). A extração do Python embutido espera o diferencial do 091226 virar teste do kit (QF-006).
- **D9. Toda instância que falta volta (QF-002 e QF-008, respondidas em 09/12/2026).** O dono: "o core do prumo deve ser mantido para que funcione perfeitamente"; e, na QF-008, (b): as quatro que não são trava, validador nem receita também são core. As 34 voltam pela regra da instalação, então não há campo `core` nas instâncias (seria `true` em todas). A regra: a instância que a instalação traria ao projeto, pelo sinal (o runtime escolhido) e, nas seis de opcional, com o opcional ligado, e a de sinal runtime com a trava instalada, é acusada no diagnóstico quando falta (hoje 2 das 34, E1) e volta no `--aplicar`, com o aviso do que voltou e por quê; a de lacuna volta listada para a IA preencher. O conteúdo é do projeto e a existência é do kit. A prova da pergunta do dono, instância por instância, está em `provas/instancias-apagadas.txt` (25 quebram, 8 degradam, 1 não muda nada).
- **D12. O que as respostas às QF-007 e QF-008 querem dizer no código.** Core segue relativo às escolhas da instalação: as quatro (`backup.sh`, `settings.local.json`, `.mcp.json`, `opencode.json`) não têm chave de opcional e a instalação as copia só pelo sinal (`instalador/copias.py:12-18` e `:48-55`): o `backup.sh` sempre, as duas do Claude com o Claude, o `opencode.json` com o OpenCode; nenhuma escolha além do runtime as tira. As seis de opcional (o agente navegador nos dois runtimes e os quatro `verificar-*`) só contam com o opcional ligado, e o desligado ou pendente não é instalado nem restaurado; o kit.json grava o opcional que veio de opção, terminal ou detecção (`true` ou `false`; o do padrão do catálogo e o pendente não gravam) e nada de instância (`instalador/respostas.py:40` e `:550-576`); o atualizar lê o `true` do kit.json, o que equivale à instalação enquanto nenhum opcional com instância tiver padrão não nulo (NÃO CONFERIDO, T-1914). Logo a QF-008 (b) não obriga a instalar o desligado. Sem instância opcional, a QF-007 (b) passa a valer para o opcional do catálogo desligado na instalação, de que a pessoa se arrepende: a linha `escolhas` do atualizar cita os desligados e o comando que liga um; com terminal, o `--escolhas` de hoje abre o reconfigurar com as telas marcadas pelo kit.json; sem terminal, o ATUALIZAR.md manda o agente mostrar a linha e perguntar no chat (o recomendado ou um a um), e o opcional que o agente decide segue a condição do projeto, como na instalação. Saem do protótipo da rodada 2 os mecanismos que ficariam sem caso: os campos `core` e `desde`, a opção `--trazer` e a tela nova dos arquivos opcionais. O que o "recomendado" liga é a QF-009.
- **D10. Entregue só com tudo confirmado.** O dono, sobre o NÃO CONFERIDO: "em algum momento deve ser conferido e só se considera entregue com tudo confirmado." Cada item da seção NÃO CONFERIDO tem destino (tarefa ou AC) e prova nomeada, e este plano não fecha com item aberto. Hoje nenhuma peça do kit garante isso em plano nenhum (E7); a T-1918 faz do validador o guarda, para todo plano.
- **D11. No `depois:`, o texto segue o código.** O `pecas/spec/SKILL.md:110` diz que o validador recusa o plano aprovado enquanto o plano citado está aberto; o código (`verificar-plano.sh:1389-1396` e `:1427-1430`), o modelo (`feature.md:187`) e o teste (`pecas/scripts/verificar.test.sh:613-625`) dizem que ele espera enquanto nada começou e recusa só depois (juiz: CONFIRMADO). O comportamento testado e prometido pelo modelo fica; muda a frase do SKILL.md, e com ela o `tests/skill-spec.test.py:830-831`, que guarda a frase de hoje (T-1918).

---

## Achados julgados

Cada achado: o id do juiz que o julgou (A, B e C; E, os dois juízes cruzados da rodada 2; ver `provas/juizes.txt`), severidade, dimensão da lista do dono, arquivo:linha, o que é, a prova e a tarefa que o cobre.

Contagem: Alta 1, Média 11, Baixa 13; 1 refutado; nenhum Crítico. Por dimensão: 1 arquitetura 5 (B5, B6, E2, E3, E7); 2 responsabilidade única 2 (B1, B8); 3 DRY 3 (B2, B3, B4); 4 clean code 1 (C3); 5 código morto 0; 6 consistência 8 (A1, A2, A4, A5, A6, E4, E6, E8); 7 testes 3 (A3, C1, C2); 8 tokens 3 (C4, C5, E5). O E1 soma-se ao A1.

### Crítica

Nenhum.

### Alta

- **A1** · 6 · `instalador/copias.py:3` ("as instancias (copiadas uma vez e nunca atualizadas)") e `instalador/borda/settings.py:114-126` (`instancias_runtime` só traz a instância de sinal `runtime`) · quem atualiza não recebe a instância que o kit ganhou depois da instalação, e o diagnóstico seguinte sai 0. Prova (pacote e juiz A): de 1.4.1, faltam `.claude/agents/{condutor,etapa,juiz-forte,juiz-medio}.md`, `spec/_fontes/{erros-de-montagem,juiz,revisao-fechamento}.md` e `spec/_fontes/hooks/{frente-commit,frente-trailer}` (com OpenCode, também os quatro de `.opencode/agents/`); de 1.5.1, `spec/_fontes/erros-de-montagem.md`. Peças que o atualizar troca citam esses arquivos. O Passo 4 do `ATUALIZAR.md`, que a IA roda, lista três das nove (etapa, juiz-forte e juiz-medio); as outras seis não chegam por nenhum caminho. E1 (rodada 2, `provas/instancias-apagadas.txt`): a instância apagada também passa calada; das 34, o diagnóstico só acusa a falta das 2 de sinal `runtime`, e só com a trava instalada (`atualizar.py:372-377`). Cobre: T-1914.

### Média

- **A2** · 6 · `ATUALIZAR.md:90-160` · a lista à mão das instâncias que podem faltar cobre 18 das 34; das 16 de fora, as seis de A1 que não chegam e o `.opencode/agents/condutor.md`; e a linha 90 diz que as cópias que faltam "o `atualizar.py` já mostrou", o que não vale para instância. A lista é guardada por teste (`tests/etapa.test.py:366-380` e `tests/juiz-regra.test.py:254-272` exigem nela os agentes etapa e juiz). Prova: contagem do juiz A. Cobre: T-1915.
- **A3** · 7 · `tests/atualizacao-pacote.test.sh:137-155` · o teste do pacote compara só a lista `pecas` do manifesto e pula o arquivo que falta: A1 passa sem ser pego. Prova: juiz A (`git grep instancia` no teste não acha nada). Cobre: T-1914.
- **A4** · 6 · `instalador/remocao.py:94-362` (`planejar`) · o remover deixa o `.claude/settings.json` de projeto instalado pela 1.4.1 ou pela 1.5.1 e atualizado ("editado ... apague à mão o resto"), sem edição do projeto; instalado direto, o arquivo sai inteiro. Prova: pacote, 12 cenários (juiz A). Cobre: T-1916.
- **B1** · 2 · `atualizar.py:182-453` (`main`, 272 linhas), `pecas/claude/medir-consumo.py:910-1115` (`resumir`, 206: calcula e imprime) e `instalar.py:932-1058` (`main`, 127; das 50 funções do arquivo, 29 montam ou imprimem texto) · funções com mais de uma razão para mudar, as da lista do dono. Prova: AST (juiz B) e levantamento do `instalar.py`. Cobre: T-1905, T-1909, T-1911 e T-1912; as outras seis acima de 100 linhas ficam como dívida (`## Fora de escopo`).
- **B5** · 1 e 3 · `pecas/claude/hooks/safety-net.sh:84-682` e `:704-1077` · dois programas Python (perto de 970 linhas) em variáveis de shell, rodados por `python3 -c` (688 e 1082), sem teste de unidade nem análise de Python; e três leitores de linha de shell no kit (o `shlex` dos dois programas, em 234 e 797, e o tokenizador de `pecas/claude/hooks/prumo_frente/regra.py:310`). Prova: juiz B. Cobre: QF-006, sem tarefa (D8).
- **C1** · 7 · `docs/plans/091226-auditoria-arquitetural/provas/` (`agentes-medicao.py:64` e `:83`, `instalador.py:55` e `:353`, `travas.py:151` e `:167`) · seis `open()` de texto sem encoding deixam o `tests/codificacao.test.py` vermelho em 5999cbd; os commits ainda não estão no origin (Alta se subirem assim: o CI barra). Prova: juiz C. Cobre: fora deste plano, antes do push.
- **C2** · 7 · `testar.sh:45-47` · a falha do harness mostra as linhas com FALHA, falhou ou Traceback e as 15 últimas linhas, mas não o código de saída: o `frentes-cenario` falhou na rodada inteira com a saída vazia, e passa sozinho (133 ok em 11 s); o bloco não diz se o harness saiu com erro ou morreu por sinal. Prova: juiz C. Na rodada 2, 24 rodadas com 3 clones ao mesmo tempo ficaram verdes (`provas/rodada2.txt`): a falha não se repetiu. Cobre: T-1904 (o diagnóstico) e T-1919 (a causa).
- **E2** · 1 · `pecas/scripts/verificar-entrega.sh:192-208` · o verificador cujo arquivo falta é pulado e a função volta 0: sem o `spec/_fontes/verificar-inventario.sh` (ou o `-documentacao`), o portão de entrega sai verde onde saía vermelho ("inventario pulado (sem ...)"). O pulo é de propósito para o opcional (`:188-191`), e vale também para o inventário. Prova: `provas/instancias-apagadas.txt` (S5, 1→0) e juiz E. Cobre: T-1920.
- **E3** · 1 · `pecas/hooks/commit-msg:32` · chama o `spec-acompanha` sem conferir se existe (o `frente-trailer`, em `:27-29`, é conferido); sem ele, todo commit do projeto sai 1, e a pessoa vê só "spec/_fontes/hooks/commit-msg: 32: spec/_fontes/hooks/spec-acompanha: not found". Prova: `provas/instancias-apagadas.txt` (S3, 0→1) e juiz E. Cobre: T-1920.
- **E5** · 8 · `pecas/claude/agents/etapa.md` e `pecas/opencode/agents/etapa.md` · o `etapa.md` (10057 e 10124 bytes, `wc -c`; a T-1809, ec56e67, somou a regra de orçamento) passa do orçamento padrão do `pecas/scripts/verificar-preambulo.sh` (5120, `:27`), que o `verificar-entrega` chama (`:83` e `:270`): com o opcional verificar-entrega ligado, o portão do projeto sai vermelho pelo agente do próprio kit. Prova: o verificar-preambulo sobre os agentes de `pecas/` dá as duas FALHA hoje (corpo de 9535 e 9675 bytes, sem o frontmatter; a prova de antes em `provas/instancias-apagadas.txt`) e juiz E. Cobre: T-1921.
- **E7** · 1 · nenhuma peça · nenhuma peça do kit lê a lista NÃO CONFERIDO de um plano nem barra o fechamento com prova pendente: o `pode-sair.sh` olha o CI, os arquivos de outra frente e o CHANGELOG; o `verificar-plano.sh` calcula "concluido" pelo status (`:1225`); o `trava-aprovacao.py` só age no status aprovado (`:156`). A regra do dono (D10) fica sem guarda. Prova: `provas/rodada2.txt` e juiz E. Cobre: T-1918.

### Baixa

- **A5** · 6 · `instalador/remocao.py:86` e `remover.py:76` pulam o `__pycache__` · sobram `.claude/hooks/prumo_frente/__pycache__/*.pyc` e `.claude/__pycache__/medir-consumo.*.pyc` depois que os hooks rodam; quem grava é o import de `prumo_frente.descascar` (`regra.py:41`, `trava-escrita.py:55`) e o carregamento do medidor. Prova: juiz A. Cobre: T-1916.
- **A6** · 6 · remover, perfil `--recomendado` · sobram um `.gitignore` de 0 bytes e uma pasta `docs/` vazia num projeto que não tinha nenhum dos dois. Prova: juiz A. Cobre: T-1917.
- **B2** · 3 · `pecas/claude/hooks/aviso-contexto.py:43-56`, `pecas/claude/medir-consumo.py:67-80` e `pecas/claude/statusline.py:37-47` · três cópias de `carregar_precos` que divergem: a tabela patológica derruba o aviso-contexto e o medidor com traceback, e a statusline segue. Prova: juiz B (gravação de 400 dígitos e JSON aninhado fundo). Cobre: T-1907 e T-1908.
- **B3** · 3 · `pecas/scripts/frentes/assumir.sh:128-132`, `comunicados.sh:104-108`, `prompts.sh:109-113`, `registro.sh:87-91` e `indice.sh:57-63`; `rel()` em `prompts.sh:99-104` e `readme.sh:51-56` · a regra da branch de integração copiada cinco vezes e o `rel` duas. Prova: juiz B. Cobre: T-1906.
- **B4** · 3 · `pecas/scripts/verificar-plano.sh:75-79` e `:622-631`, iguais a `:1351-1355` e `:1356-1365` · `trim` e `overlap` copiados nos dois programas awk. Prova: juiz B. Cobre: T-1902.
- **B6** · 1 · `pecas/claude/hooks/aviso-consumo.py:50-63` e `:238-243` · o hook carrega o medidor por importlib e usa `BASELINE`, `medir_claude`, `resumir` (com a saída desviada) e `retrabalho`, sem contrato escrito nem teste da importação. Prova: juiz B. Cobre: T-1910.
- **B8** · 2 · `instalador/borda/settings.py:63`, `:129`, `:146` e `:217`; `instalador/borda/projeto.py:40`; `instalador/borda/migracao.py:78` · seis funções detectam e gravam conforme o booleano `aplicar`. Prova: juiz B. Cobre: T-1913.
- **C3** · 4 e 7 · shellcheck 0.11.0 em 92 arquivos: 0 error, 100 warning, 180 info, 2 style. Reais: `backup.sh:64` (SC2046: `$HOME` sem aspas nos argumentos do tar; quebra com espaço no HOME), `pecas/scripts/verificar-entrega.sh:105` (SC2164: `cd` sem checagem) e `pecas/scripts/frentes/comunicados.sh:175-176` (a diretiva desliga SC2086, e o aviso é SC2046); mais os dois SC3012 de `## Fora de escopo`; os outros 95 são intencionais, de teste ou falso positivo. Sem mecanismo, o aviso novo entra sem ninguém ver. Prova: `provas/shellcheck.txt` e juiz C. Cobre: T-1900 e T-1901.
- **C4** · 8 · `testar.sh:40` · uma linha `ok` por harness verde: 86 linhas e 6184 bytes por rodada verde, no contexto de quem roda o portão; o resumo final já diz quantos passaram. Prova: juiz C. Cobre: T-1903.
- **C5** · 8 · `pecas/scripts/verificar-plano.sh` · repete a cada rodada os avisos que o plano já triou: no 091226, 35 linhas e 5821 bytes, 17 dos 18 avisos cobertos pela nota de triagem. Prova: juiz C. Cobre: sem tarefa (`## Fora de escopo`).
- **E4** · 6 · `ATUALIZAR.md:141` · a conferência "PROMETIDO E INEXISTENTE" aceita o agente em qualquer dos dois runtimes (num projeto com Claude e OpenCode, a falta em um deles não aparece) e acusa o `explore`, que é nativo, quando falta o `opencode.json`. Prova: `provas/instancias-apagadas.txt` (S2 e S10) e juiz E. Cobre: T-1915.
- **E6** · 6 · `ATUALIZAR.md:193` · dá o reconfigurar como `python3 <kit>/instalar.py --projeto . --reconfigurar`, e a linha `escolhas` do atualizar imprime a forma npx (`instalador/tela/escolhas.py:79-80`; `problemas.py:25-40` só reescreve para o clone); o efeito é o mesmo. Prova: `provas/rodada2.txt` e juiz E. Cobre: T-1915.
- **E8** · 6 · `pecas/spec/SKILL.md:110` · diz que o validador recusa o plano aprovado com `depois:` enquanto o citado está aberto; o código, o modelo e o teste do validador dizem que ele espera até uma tarefa começar (D11), e o `tests/skill-spec.test.py:830-831` guarda a frase errada. Prova: `provas/rodada2.txt` e juiz E. Cobre: T-1918.

### Refutados (não entram)

- **B7**: `tests/atualizar-caracterizacao/base.py:852-868` é igual a `instalador/borda/diagnostico.py:97-112`, mas o `base.py` é o `atualizar.py` de 9c3af29 guardado como oráculo congelado da caracterização (docstring do teste, linhas 4-9): a cópia é a referência, por desenho.

### O que está bem

Nenhum código morto: as 85 entradas do manifesto têm arquivo, nenhuma peça fica fora dele, nenhuma flag do argparse fica sem leitura e o `package.json` não tem dependência (C6). Nenhum bash 4, flag só do GNU ou API acima do Python 3.8 (C7). Os agentes dos dois runtimes saem de uma fonte só (`manutencao/gerar-agentes.py`, com `--verificar` e teste): a suspeita de lógica duplicada entre os modelos do Claude Code e do OpenCode não se confirma. O contexto permanente dos agentes não tem repetição fora do par de juízes. Das 159 saídas com falha, 73 dizem a ação e o resto diz a causa ou é guarda interna. O caminho do pacote já tem teste (`tests/atualizacao-pacote.test.sh`), e o instalador tem teste de camadas (`tests/arquitetura.test.py`).

---

## Histórias

### US-006 — O portão e o CI pegam o aviso novo e dizem por que falharam

Como `mantenedor do kit`, quero que o CI barre o aviso novo do shellcheck e que o portão mostre a causa de cada falha numa saída curta, para que a regressão de shell não entre calada e o portão não gaste contexto com o que passou.

#### AC-1900 — O shellcheck no CI barra só o aviso novo

- **Dado** que o kit tem 92 arquivos de shell e 100 warnings hoje, sem shellcheck no portão nem no CI
- **Quando** o `manutencao/verificar-shellcheck.py` roda com a linha de base `manutencao/shellcheck.base`
- **Então** sai 0 com a base de hoje, sai 1 com um aviso novo (arquivo:linha, código e o que fazer), sai 0 quando a linha só anda ou o aviso some, e sai 2 sem o shellcheck; o dialeto vem do arquivo (shebang ou `# shellcheck shell=`), e o kit não passa a depender do shellcheck

Verificação:
1. `python3 tests/verificar-shellcheck.test.py`

#### AC-1901 — Os três avisos reais do shellcheck corrigidos

- **Dado** que `backup.sh:64` quebra os argumentos do tar quando o HOME tem espaço, `pecas/scripts/verificar-entrega.sh:105` faz `cd` sem checagem e `pecas/scripts/frentes/comunicados.sh:175` desliga o código errado
- **Quando** os três são corrigidos e a linha de base é regravada
- **Então** o backup com HOME com espaço leva a pasta de memória, a entrega sai 1 se o `cd` falhar, a diretiva cita o SC2046, e a base perde as três entradas sem ganhar nenhuma (conferido no CI, D4)

Verificação:
1. `sh tests/backup.test.sh`
2. `sh pecas/scripts/verificar-entrega.test.sh`

#### AC-1903 — O portão verde numa linha

- **Dado** que `testar.sh:40` imprime uma linha por harness verde (86 linhas e 6184 bytes por rodada)
- **Quando** o portão roda sem `-v`
- **Então** a rodada verde imprime só o resumo, a falha aparece como hoje, e com `-v` a saída é a de hoje, byte a byte

Verificação:
1. `sh tests/testar-saida.test.sh`

#### AC-1904 — A falha do portão diz o código de saída

- **Dado** que o bloco de falha (`testar.sh:45-47`) mostra as linhas de falha e as 15 últimas linhas, sem o código de saída, e o `frentes-cenario` falhou com a saída vazia
- **Quando** um harness falha sem saída, ou morre por sinal
- **Então** o portão diz o código de saída de cada falha, e que a saída veio vazia quando veio

Verificação:
1. `sh tests/testar-saida.test.sh`

#### AC-1919 — O frentes-cenario morto por sinal diz qual foi

- **Dado** que o `frentes-cenario` falhou numa rodada inteira do portão com a saída vazia e passa sozinho, e que 24 rodadas com 3 clones ao mesmo tempo não repetiram a falha (`provas/rodada2.txt`)
- **Quando** 102 rodadas com 3 ao mesmo tempo e 60 sob carga também não a repetem, e o teste é morto por HUP, INT ou TERM
- **Então** ele imprime uma linha de progresso no início, diz o sinal que o matou e sai diferente de 0, sem deixar a pasta temporária; e 20 rodadas, com 3 ao mesmo tempo, ficam verdes. Decisão do dono em 11/12/2026, opção (b): o diagnóstico mínimo, no lugar da causa, que segue na tabela NÃO CONFERIDO

Verificação:
1. `sh tests/frentes-cenario.test.sh`

### US-007 — Uma fonte só por regra, com o comportamento igual

Como `mantenedor do kit`, quero cada regra e cada leitura num lugar só, para que a correção de uma não deixe as cópias para trás.

#### AC-1902 — trim e overlap uma vez só no verificar-plano

- **Dado** que `pecas/scripts/verificar-plano.sh:75-79` e `:622-631` são cópias de `:1351-1355` e `:1356-1365`
- **Quando** as duas funções vão para uma fonte só, somada aos dois programas awk
- **Então** a saída do validador sobre os planos de `docs/plans` (padrão, `--dados` e `--ids`) fica igual byte a byte, e as suítes que o usam seguem verdes

Verificação:
1. `sh pecas/scripts/verificar.test.sh`

#### AC-1905 — O main do atualizar em funções por fase

- **Dado** que `atualizar.py:182-453` (`main`, 272 linhas) valida, pergunta, decide, aplica, formata e grava, e o `--escolhas` não tem caso
- **Quando** o `main` vira uma sequência de funções, uma por fase
- **Então** o caso do `--escolhas` passa antes e depois, as suítes do atualizar seguem verdes, e o pacote dá os 18 cenários iguais byte a byte

Verificação:
1. `python3 tests/atualizar-caracterizacao.test.py`
2. `python3 tests/atualizar.test.py`
3. `python3 tests/atualizar-ajustes.test.py`

#### AC-1906 — A branch de integração e o rel numa biblioteca só

- **Dado** que a regra do `integracao:` está em `assumir.sh:128-132`, `comunicados.sh:104-108`, `prompts.sh:109-113`, `registro.sh:87-91` e `indice.sh:57-63`, e o `rel()` em `prompts.sh:99-104` e `readme.sh:51-56`
- **Quando** os seis scripts leem o `pecas/scripts/frentes/comum.sh`, que só define funções
- **Então** cada script dá a saída de hoje, as cópias somem, e sem o `comum.sh` o script para e cita o arquivo

Verificação:
1. `sh pecas/scripts/frentes/comum.test.sh`
2. `sh pecas/scripts/frentes/frentes.test.sh`

#### AC-1907 — A tabela de preços com defeito não derruba nenhum consumidor

- **Dado** que a tabela patológica derruba o aviso-contexto (`aviso-contexto.py:43-56`) e o medidor (`medir-consumo.py:67-80`) com traceback, e a statusline (`statusline.py:37-47`) segue
- **Quando** os dois leem a tabela como a statusline lê
- **Então** os três tratam a tabela patológica como tabela vazia, o medidor segue avisando no stderr, e a tabela boa dá os preços de hoje

Verificação:
1. `python3 tests/precos.test.py`

#### AC-1908 — Uma leitura só do precos.json

- **Dado** que as três leituras são cópias, iguais no comportamento depois da T-1907
- **Quando** a `pecas/claude/tabela_precos.py` vira a fonte, com uma peça no manifesto que requer `custo` ou `rodape`
- **Então** os três consumidores leem pela peça; instalar, atualizar a partir da 1.4.1, da 1.5.1 e da 1.6.0 e remover dão os códigos e a sobra de hoje, com a peça nova a mais; e a peça sai quando os dois opcionais estão desligados

Verificação:
1. `python3 tests/precos.test.py`
2. `python3 tests/manifesto.test.py`

### US-008 — Quem atualiza recebe o que a instalação nova traz

Como `quem usa o kit`, quero que o atualizar me entregue os arquivos que o kit ganhou desde a minha versão, para que as peças novas não citem agente ou catálogo que não existe no meu projeto.

#### AC-1914 — O atualizar traz de volta toda instância que falta, e a linha das escolhas mostra o opcional desligado

- **Dado** que o diagnóstico só acusa 2 das 34 instâncias que faltam (E1), que um projeto instalado pela 1.4.1 e atualizado fica sem nove arquivos que a instalação nova traz, com o diagnóstico em 0, que o teste do pacote não confere instância, e que o opcional desligado na instalação não aparece na saída do atualizar (o dono: "se a pessoa apagou e não gostou do resultado, se arrependeu... não consegue trazer novamente")
- **Quando** o atualizar diagnostica e aplica, pela D9 e pela D12 (QF-007 (b) e QF-008 (b))
- **Então** a instância que a instalação traria e falta é acusada no diagnóstico, que sai 1, e volta no `--aplicar`, sem escolha, igual à origem, com a saída dizendo o que voltou e por quê (a de lacuna volta listada para a IA preencher); a do opcional desligado ou pendente não volta nem é cobrada; a linha `escolhas` cita os opcionais desligados e o comando que liga um, e, pela QF-009 (a), o que liga de volta o recomendado, num comando só, sem tocar modelos nem git; sem terminal nada pergunta nem trava; com terminal, o `--escolhas` abre o reconfigurar de hoje; o kit.json só muda pelo comando que a pessoa escolhe; e o teste do pacote compara as instâncias da instalação nova com as do projeto atualizado, com instâncias apagadas

Verificação:
1. `python3 tests/atualizar-instancias.test.py`
2. `sh tests/atualizacao-pacote.test.sh`

#### AC-1915 — O ATUALIZAR.md manda ler a saída do atualizar

- **Dado** que `ATUALIZAR.md:90-160` lista à mão 18 das 34 instâncias e diz que o `atualizar.py` "já mostrou" as cópias que faltam
- **Quando** o Passo 4 deixa de depender de uma lista incompleta, no desenho que a tarefa escolher (a lista sai e o roteiro manda ler a saída do atualizar da T-1914, ou fica completa e conferida contra o `maquina.json`)
- **Então** nenhuma instância do manifesto fica sem quem a traga, a frase "já mostrou" diz a verdade, e os testes que guardavam a lista conferem o desenho novo; a conferência "PROMETIDO E INEXISTENTE" confere cada runtime do projeto e não acusa o `explore` nativo (E4); o reconfigurar aparece na forma que a linha `escolhas` imprime (E6); e, quando a linha `escolhas` do atualizar cita opcional desligado, o roteiro manda a IA mostrar a linha à pessoa e perguntar no chat, com as opções da D12 e da QF-009, sem nada que trave sem terminal

Verificação:
1. `python3 tests/atualizar-instancias.test.py`

### US-009 — O remover não deixa sobra do kit

Como `quem usa o kit`, quero que o remover leve tudo o que o kit deixou, para que o projeto volte ao que era sem eu apagar nada à mão.

#### AC-1916 — O settings.json só do kit e o __pycache__ saem

- **Dado** que, depois de atualizar, o remover deixa o `.claude/settings.json` com texto do kit e manda apagar à mão, e que `instalador/remocao.py:86` e `remover.py:76` pulam o `__pycache__` que os hooks gravam
- **Quando** o remover roda num projeto instalado pela 1.4.1 ou pela 1.5.1 e atualizado
- **Então** o `settings.json` que só tem texto do kit sai, o que tem edição do projeto fica como hoje, nenhum `__pycache__` do kit sobra, e os hooks deixam de gravar bytecode

Verificação:
1. `python3 tests/remocao-sobras.test.py`
2. `python3 tests/remocao.test.py`

#### AC-1917 — O remover não deixa .gitignore vazio nem docs/ vazia

- **Dado** que, no perfil `--recomendado`, sobram um `.gitignore` de 0 bytes e uma pasta `docs/` vazia num projeto que não tinha nenhum dos dois
- **Quando** o remover roda
- **Então** o `.gitignore` vazio que o git não rastreia sai, o rastreado fica, a pasta vazia que o kit criou sai, e nada do projeto se perde

Verificação:
1. `python3 tests/remocao-sobras.test.py`

### US-010 — Uma responsabilidade por função no medidor e no instalador

Como `mantenedor do kit`, quero o cálculo separado da impressão e a detecção separada da gravação, para que mudar um formato não mexa na conta, e o diagnóstico nunca grave.

#### AC-1909 — O medidor calcula numa função e imprime noutra

- **Dado** que `medir-consumo.py:910-1115` (`resumir`, 206 linhas) calcula e imprime, e o caso de `meta_delegacao` falso não tem teste
- **Quando** o cálculo vira uma função que devolve os dados, e a impressão outra
- **Então** a saída do medidor sobre a mesma transcrição fica igual byte a byte, com `meta_delegacao` verdadeiro e falso, e o `resumir` segue com a mesma assinatura e o mesmo retorno

Verificação:
1. `python3 pecas/claude/medir-consumo.test.py`

#### AC-1910 — O aviso-consumo usa o medidor por um contrato escrito

- **Dado** que `aviso-consumo.py:50-63` carrega o medidor por importlib e `:238-243` chama o `resumir` com a saída desviada
- **Quando** o hook passa a chamar a função de cálculo da T-1909
- **Então** o hook dá o aviso de hoje sem desviar a saída, e um teste confere que o medidor expõe os nomes que o hook usa

Verificação:
1. `python3 pecas/claude/hooks/aviso-consumo.test.py`

#### AC-1911 — O main do instalar em funções por fase

- **Dado** que `instalar.py:932-1058` (`main`, 127 linhas) lê argumentos, confere, pergunta, planeja e executa
- **Quando** o `main` vira uma sequência de funções por fase, como o do atualizar (T-1905)
- **Então** cada flag do `main` tem caso, as suítes do instalar seguem verdes, e o pacote dá os 18 cenários iguais byte a byte

Verificação:
1. `python3 tests/instalar.test.py`
2. `python3 tests/instalar-cli.test.py`

#### AC-1912 — O texto da tela do instalar mora no instalador/tela

- **Dado** que 29 das 50 funções do `instalar.py` montam ou imprimem texto, e que `instalador/tela/__init__.py:1-3` diz que o que aparece no terminal mora na tela
- **Quando** as funções só de texto vão para `instalador/tela/instalacao.py`
- **Então** a saída fica igual byte a byte, a regra de camadas segue verde, e os testes que chamam `imprimir_execucao` e `dica_pendencias` seguem verdes

Verificação:
1. `python3 tests/arquitetura.test.py`
2. `python3 tests/instalar-pendencias.test.py`
3. `python3 tests/instalar-saida.test.py`

#### AC-1913 — O diagnóstico detecta sem gravar, e o --aplicar grava

- **Dado** que seis funções (`settings.py:63`, `:129`, `:146` e `:217`, `projeto.py:40`, `migracao.py:78`) detectam e gravam conforme o booleano `aplicar`
- **Quando** cada uma vira a detecção (devolve o que mudaria) e a aplicação (grava)
- **Então** o diagnóstico não muda nenhum byte do projeto (teste novo, verde antes e depois), o `--aplicar` dá a mesma árvore e a mesma saída, e o pacote dá os 18 cenários iguais

Verificação:
1. `python3 tests/atualizar-sem-escrita.test.py`
2. `python3 tests/atualizar.test.py`

### US-011 — O plano só fecha com tudo confirmado, e a skill diz o que o validador faz

Como `dono de um projeto com o kit`, quero que um plano não feche com prova pendente e que a skill descreva o validador como ele é, para que "entregue" queira dizer conferido.

#### AC-1918 — O validador barra o fechamento com item NÃO CONFERIDO aberto

- **Dado** que nenhuma peça lê a lista NÃO CONFERIDO de um plano (E7) e que o `pecas/spec/SKILL.md:110` descreve o `depois:` ao contrário do código (E8)
- **Quando** o validador confere um plano com todas as tarefas concluídas
- **Então** um item aberto na seção NÃO CONFERIDO faz o validador falhar, com o item e o destino na mensagem; o item fechado diz a prova que o fechou; o modelo `feature.md` traz a seção nesse formato; o SKILL.md diz a regra e descreve o `depois:` como o código (espera até uma tarefa começar); a mudança de comportamento entra no CHANGELOG

Verificação:
1. `sh pecas/scripts/verificar.test.sh`
2. `python3 tests/skill-spec.test.py`

### US-012 — O portão do projeto diz a verdade

Como `quem usa o kit`, quero que o portão de entrega e os hooks do git não passem calados nem fiquem vermelhos por causa do próprio kit, para que verde e vermelho queiram dizer o que dizem.

#### AC-1920 — Sem uma peça do prumo, o portão e o commit dizem o que falta

- **Dado** que o `verificar-entrega` pula o verificador cujo arquivo falta e sai verde (E2) e que o `commit-msg` trava todo commit com "not found" quando falta o `spec-acompanha` (E3)
- **Quando** falta o arquivo do verificador do inventário ou do preâmbulo, que toda instalação traz, o do verificador da documentação, ou o `spec-acompanha`
- **Então** sem o inventário ou o preâmbulo o portão sai vermelho dizendo o arquivo e o comando que o traz de volta (o `atualizar --aplicar`, pela T-1914); a documentação cujo arquivo falta (o opcional desligado chega com o comando padrão e sem o arquivo) é pulada, e o pulo sai numa linha visível, nunca calado; o verificador de comando vazio segue pulado; o commit diz o que falta e como trazer, no desenho que a tarefa escolher. Decisão do dono em 11/12/2026: opção (a), vermelho só para o inventário e o preâmbulo

Verificação:
1. `sh pecas/scripts/verificar-entrega.test.sh`
2. `sh pecas/hooks/versionamento.test.sh`

#### AC-1921 — Os agentes do kit cabem no orçamento do preâmbulo

- **Dado** que o corpo do `etapa.md` do kit (10057 e 10124 bytes no arquivo; o verificador mede 9535 e 9675 sem o frontmatter) passa do orçamento padrão do `verificar-preambulo` (5120), que o `verificar-entrega` chama (E5)
- **Quando** o verificador roda sobre os agentes que o kit instala
- **Então** sai 0 numa instalação nova, com um caso no teste do preâmbulo que roda sobre os agentes de `pecas/` e fica vermelho com o `etapa.md` de hoje; e o que acontece com quem já tem o `etapa.md` antigo (instância, que o atualizar não troca) fica escrito na tarefa e no CHANGELOG

Verificação:
1. `sh tests/verificar-preambulo.test.sh`

---

## Notas técnicas

- **Ids.** `sh pecas/scripts/verificar-plano.sh --ids docs/plans` diz que o plano novo começa em T-1900 (maior em uso: T-1823). Cada AC leva o número da sua tarefa. As histórias seguem de US-006 e as suposições de ASM-1900 (o 091226 vai até US-005 e ASM-1803). As QF são deste arquivo, de QF-001.
- **Ordem.** Os 8 níveis do grafo seguem a D1: nível 1 e 2, o portão, o CI, o validador e o `main` do atualizar; 3 e 4, as fontes únicas de frentes e de preços; 5 e 6, as correções provadas que mudam o que o usuário recebe, uma por nível; 7 e 8, as refatorações a provar e a correção a provar. A ordem entra no grafo como dependência, com `motivo_depende` onde não há arquivo em comum.
- **Executor.** `mecanico` onde a prova já fixou o desenho (o patch está nas provas); `pleno` onde resta decisão local (T-1909, T-1911, T-1912, T-1913, T-1914, T-1915, T-1917 e as quatro da rodada 2, T-1918 a T-1921), com a linha `decidir`.
- **Mudanças de comportamento (CHANGELOG).** T-1907 e T-1908 (a tabela de preços com defeito vira tabela vazia); T-1914 (o diagnóstico acusa toda instância que a instalação traria e falta, e sai 1; o `--aplicar` a traz de volta, com aviso, inclusive o `backup.sh`, o `settings.local.json`, o `.mcp.json` e o `opencode.json` apagados de propósito; a linha `escolhas` passa a citar os opcionais desligados, com o comando que liga um e o do recomendado, e, conforme a decisão da tarefa, o release que a instalação desligou por falta de sinal; o código de saída do `--aplicar` não muda); T-1916 e T-1917 (o remover apaga o que só o kit deixou); T-1918 (o validador barra o fechamento com item NÃO CONFERIDO aberto); T-1920 (sem o arquivo do inventário ou do preâmbulo, o portão sai vermelho; sem o da documentação, pula numa linha visível; o commit diz o que falta); T-1921 (o etapa.md encolhe ou o orçamento do agente sobe, conforme a decisão). T-1903 e T-1904 mudam só a saída do portão do kit.
- **Instância não se troca.** A correção do `backup.sh` (T-1901) chega a quem instala depois; quem já tem o `spec/_fontes/backup.sh` fica com o dele, porque a instância é do projeto. A T-1914 traz só a que falta.
- **Custo de prova.** O `provas/pacote.py` leva 142 a 143 s sem as suítes instaladas e 607 a 683 s com elas (`--fixtures`); o shellcheck, 13 a 14 s, só no CI.
- **Nomes novos.** `manutencao/verificar-shellcheck.py`, `manutencao/shellcheck.base`, `pecas/claude/tabela_precos.py`, `pecas/scripts/frentes/comum.sh`, `instalador/tela/instalacao.py`, `instalador/borda/instancias.py` e os testes novos (`tests/verificar-shellcheck.test.py`, `tests/backup.test.sh`, `tests/testar-saida.test.sh`, `tests/precos.test.py`, `pecas/scripts/frentes/comum.test.sh`, `tests/atualizar-instancias.test.py`, `tests/remocao-sobras.test.py`, `tests/atualizar-sem-escrita.test.py`, `tests/instalar-saida.test.py`) são propostas (ASM-1901).
- **Mutação.** Cada teste novo fica vermelho no código de antes ou num mutante; o de caracterização passa antes e depois, e fica vermelho num mutante.
- **Avisos escreve-sem-o-teste (razão por grupo, no lugar de uma linha por tarefa).** O validador aponta, em 16 tarefas, testes que citam um arquivo do escreve sem estar nele. Com protótipo e portão inteiro no clone (T-1905, T-1908, T-1914 e T-1916), esses testes ficaram verdes com o escreve da tarefa. As refatorações (T-1902, T-1911, T-1912 e T-1913) não mudam comportamento (D2), e a T-1913 mantém as funções de hoje com a mesma assinatura. T-1903 e T-1904: os testes citados chamam o `testar.sh` pelo nome ou pelo código de saída (`pecas/claude/hooks/safety-net.test.sh:514-516`, `tests/publicacao.test.sh:140-141`), e só o CI o roda, pelo código de saída; ninguém lê as linhas `ok`. T-1900 e T-1901 (diretiva de comentário, aspas e checagem do `cd`): os testes citados chamam o arquivo pelo nome. T-1915: os testes que guardam a lista entram no escreve; os outros que citam o `ATUALIZAR.md` conferem trechos que ficam. T-1918, T-1920 e T-1921: os testes citados (manifesto, lacunas, instalar, montagem e empacotamento) chamam o arquivo pelo nome ou conferem trechos que ficam; o `tests/skill-spec.test.py`, que guarda a frase do SKILL.md que muda, entrou no escreve da T-1918. Em todas, o portão inteiro no fim da etapa confere.
- **Juízes.** Os três juízes dos achados (A, B e C) rodaram no modelo médio, com o autor no forte (`provas/juizes.txt`).

## Suposições

| ID | Suposição | Status | Resolução |
|---|---|---|---|
| ASM-1900 | O limite do grafo é 3, o mesmo do 091226 | aberta | O dono confirma na aprovação |
| ASM-1901 | Os nomes dos arquivos e testes novos são propostas | aberta | O dono confirma na aprovação |
| ASM-1902 | O 091226 termina antes, e a reancoragem das linhas cabe no executor da tarefa (D3) | aberta | Confere-se no começo de cada etapa |

## Perguntas em aberto

| ID | Pergunta | Status | Resposta |
|---|---|---|---|
| QF-001 | Aprovar este plano, com as etapas e a ordem da D1 | respondida | Sim, com as etapas e a ordem da D1 (09/12/2026: "faça como recomendado"). O status segue `proposto`: um plano ativo por vez (`verificar-plano.sh:1591`), e a aprovação formal é na frente da fila, depois que o 091226 fechar, com 1 juiz de direção (`pecas/spec/templates/juiz.md:9-11`) e o validador; o índice diz o mesmo |
| QF-002 | Instâncias no atualizar (T-1914): (a) trazer toda instância que falta, como o protótipo (a apagada de propósito volta, e a de lacuna que o projeto não quer, como `.mcp.json`, `opencode.json` ou `settings.local.json`, segura a saída 1); (b) trazer só a que o kit ganhou depois da versão gravada no kit.json do projeto, com o campo `desde` na instância (não conferido); (c) só listar, sem copiar. Recomendado: (b) | respondida | O dono (09/12/2026): "isso aqui depende muito, o arquivo apagado de propósito causa mal funcionamento do prumo? o core do prumo deve ser mantido para que funcione perfeitamente." A resposta com prova, instância por instância, está em `provas/instancias-apagadas.txt` (sem 25 delas, um fluxo do prumo quebra; sem 8, piora; sem 1, nada muda). Decisão: D9, a core volta sempre; a volta da opcional é a QF-007 e a classe das quatro que não são trava, validador nem receita, a QF-008 (as duas respondidas depois: D12) |
| QF-003 | O remover passa a apagar o que só o kit deixou: o `settings.json` antigo sem edição do projeto e o `__pycache__` das pastas do kit (T-1916), e o `.gitignore` vazio que o git não rastreia e a pasta vazia que o kit criou (T-1917)? Mudança de comportamento. Recomendado: sim | respondida | Sim, com a mudança de comportamento marcada no CHANGELOG ("faça como recomendado") |
| QF-004 | A versão do shellcheck no CI (T-1900): a do runner ubuntu-24.04, que muda com a imagem, ou a 0.11.0 fixada (binário da release com sha256 conferido no workflow)? A linha de base foi gravada com a 0.11.0, e outra versão dá aviso diferente sem mudança de código. Recomendado: fixar | respondida | Fixar a 0.11.0, com o sha256 do binário conferido no workflow ("faça como recomendado"); só no ubuntu-24.04 (D4) |
| QF-005 | `pecas/scripts/frentes/trailer.sh:44` sai 1 na guarda de subcomando; os outros oito scripts de frentes saem 2. Alinhar em 2 na próxima versão maior? Recomendado: sim, só na versão maior | respondida | Sim, só na próxima versão maior ("faça como recomendado"); a linha de candidato fica no índice (`docs/plans/README.md`), para não se perder |
| QF-006 | Extrair os dois programas Python do `safety-net.sh` (perto de 970 linhas) para arquivos `.py`, com um leitor de linha de shell só (B5)? Recomendado: não neste plano; num plano próprio, depois que o 091226 fechar as T-1816 a T-1821 e o diferencial virar teste do kit, com o diferencial igual e juiz | respondida | Não neste plano ("faça como recomendado"); a linha de candidato no índice leva as condições: plano próprio, depois das T-1816 a T-1821 do 091226, com o diferencial virado teste do kit, igual antes e depois, e juiz |
| QF-007 | A volta da opcional apagada (T-1914). O dono: "o ruim disso é que se a pessoa apagou e não gostou do resultado, se arrependeu... não consegue trazer novamente; o ideal é dar sinalizar, dar opção de seleção, escolhas, ou que acha?" e "lembrando que o instalador tem a opção recomendado, nesse caso o kit instala o que deve". Hoje o `--escolhas` do atualizar serve em parte: só roda com terminal (`atualizar.py:245`) e, por "Mudar alguma escolha anterior", chama o `instalar --reconfigurar`, que já recopia tudo o que falta, sem dizer o quê e sem item a item; sem terminal, nada (`provas/rodada2.txt`, item 6). O kit.json grava cada opcional ligado ou desligado, mas não se a instalação foi pelo recomendado. Opções: (a) só sinalizar: a saída lista a opcional que falta, com o comando que traz tudo (o `instalar --reconfigurar` de hoje); (b) sinalizar e escolher, pelo recomendado do instalador: a saída lista cada opcional que falta, nunca calada e sem mudar o código de saída, com o comando de cada uma (`atualizar --aplicar --trazer <caminho>`) e o do recomendado (`--trazer recomendado`), que rodam a qualquer hora; com terminal, o `--aplicar` mostra a tela do instalar, com os mesmos rótulos e da mesma fonte ("Recomendado": o kit traz o que instala para as escolhas do projeto; "Personalizar": item a item); sem terminal, nada pergunta nem trava, e o ATUALIZAR.md manda a IA mostrar a lista e perguntar no chat, com as mesmas duas opções; o recomendado nunca liga o que a pessoa desligou na instalação; (c) o (b) mais a recusa gravada no kit.json: quem diz não no Personalizar deixa de ser perguntado, e o `--reconfigurar` respeita a recusa; custa um campo novo no kit.json (a lista das recusadas), escrito pela tela e lido pelo diagnóstico e pelo `--reconfigurar`, com o `--trazer` tirando da lista: uns três arquivos e um caso por ramo, e o risco de a falta ficar escondida depois que a pessoa esquece que recusou. Gravar se a instalação foi pelo recomendado custaria um campo no `respostas.py` e não mudaria nada: o valor de cada opcional, que o kit.json já grava, é a escolha, e é ele que o recomendado do atualizar respeita. Recomendado: (b), provado no protótipo (`provas/instancias2.txt`: sem terminal nada trava, com terminal aparece a tela do instalar, a opcional apagada volta pelo comando e pelo recomendado e o fluxo dela funciona, e o projeto instalado com escolhas não ganha o que desligou); o (c) só se a lista repetida incomodar | respondida | (b), sinalizar e escolher, pelo recomendado do instalador (o dono, 09/12/2026). Com a QF-008 (b), nenhuma instância fica opcional: a (b) passa a valer para o opcional do catálogo desligado na instalação (D12) |
| QF-008 | A classe das quatro instâncias que não são trava, validador nem receita (D9): `spec/_fontes/backup.sh` (sem ela, nada muda), `.claude/settings.local.json` (a permissão do navegador pedida a cada vez), `.mcp.json` (os servidores MCP fora; o próprio modelo do arquivo manda tirar o servidor que o projeto não usa) e `opencode.json` (o modelo principal, o leve e os servidores do OpenCode; a quebra medida vem da conferência do ATUALIZAR.md, E4, não do arquivo). Opções: (a) as quatro são opcionais: o projeto pode tirar, e a falta segue a QF-007; (b) as quatro são core, como as outras 30, e voltam sempre; (c) só o `opencode.json` é core, porque leva os modelos do OpenCode. Recomendado: (a); a prova de cada uma está em `provas/instancias-apagadas.txt`, e o protótipo usa (a): o `backup.sh` e o `.mcp.json` apagados voltam iguais à origem pelas duas vias, e o `backup.sh` volta a rodar (`provas/instancias2.txt`, P5) | respondida | (b), as quatro são core, como as outras 30, e voltam sempre (o dono, 09/12/2026); o que isso quer dizer no código está na D12 |
| QF-009 | O "recomendado" que a linha `escolhas` do atualizar oferece para o opcional desligado (D12): (a) ligar de volta, num comando só com `--opcional X=sim`, só os desligados que o kit liga por padrão (custo e rodapé, `padrao: true` no catálogo; o release quando o sinal dele vale no projeto), sem tocar modelos, git nem os opcionais que o agente decide (navegador e `verificar-*`, que ficam um a um); (b) o `instalar --reconfigurar --recomendado` de hoje, que liga os mesmos e também refaz modelos e git (provado: o modelo do pleno escolhido volta ao padrão, e a trava desligada volta a ligar); (c) sem recomendado, só um a um. Recomendado: (a), provado no protótipo (`provas/instancias3.txt`) | respondida | (a), ligar de volta só os desligados que o kit liga por padrão, sem tocar modelos, git nem os opcionais que o agente decide (o dono, 09/12/2026: "como recomendado") |

---

## Grafo de execução

```plano
limite: 3
devs: 1
depois: 091226-auditoria-arquitetural
justificativa: 22 tarefas em 8 níveis, do menor risco ao maior (D1); fora o nível 5 (a T-1914, sozinha), todos têm 3 tarefas, o limite; o gargalo é a prova do pacote ao fim de cada nível que muda o que o usuário recebe, não o número de agentes
parada: a tarefa que muda o que o usuário recebe termina com o provas/pacote.py sem diferença fora da esperada; o fecho só com a seção NÃO CONFERIDO sem item aberto (D10) e, com a tag, depois do CI nas duas rodadas (push e pull request), cada uma com os três jobs, conferido pelo gh

### T-1900 — O shellcheck no CI barra só o aviso novo [concluida]
- refs: AC-1900
- depende: -
- escreve: pecas/hooks/pre-commit, pecas/hooks/spec-acompanha, manutencao/avaliacao/sintetico/comum.sh, manutencao/verificar-shellcheck.py, manutencao/shellcheck.base, tests/verificar-shellcheck.test.py, .github/workflows/testar.yml
- possui: -
- le: -
- contexto: provas/shellcheck.txt (dialetos, linha de base, mutantes e tempo); o protótipo é provas/verificar-shellcheck.py, provas/shellcheck.base e provas/shellcheck-diretivas.patch; os dois hooks abrem com sh e fazem `exec bash` na linha 9, e o comum.sh não tem shebang; o passo do CI fica só no ubuntu-24.04, como a trava de genérico (.github/workflows/testar.yml:63-64); a versão é a 0.11.0 fixada (QF-004, respondida); o macos-15 não roda o passo (D4); o teste usa um shellcheck falso que imprime json1 (D4)
- prova: no teste, o aviso novo sai 1 com arquivo:linha e código, a linha que só anda e o aviso que some saem 0, e sem shellcheck sai 2; no CI, o binário 0.11.0 fixado, com o sha256 conferido no workflow (QF-004), e a base de hoje sai 0; o `gh` mostra as duas rodadas do CI (push e pull request) verdes com o passo
- verifica: python3 tests/verificar-shellcheck.test.py && sh pecas/hooks/versionamento.test.sh
- executor: mecanico
- decidir: -

### T-1901 — Os três avisos reais do shellcheck corrigidos [concluida]
- refs: AC-1901
- depende: T-1900
- escreve: backup.sh, pecas/scripts/verificar-entrega.sh, pecas/scripts/frentes/comunicados.sh, manutencao/shellcheck.base, tests/backup.test.sh
- possui: -
- le: -
- contexto: backup.sh:64 (o `-C <pasta> memory` é dividido de propósito; a divisão quebra com espaço no HOME); pecas/scripts/verificar-entrega.sh:104-105 (o script sai 1 nas falhas, em :102 e :277); pecas/scripts/frentes/comunicados.sh:175-176 (a divisão é de propósito: só a diretiva muda, para SC2046); o backup.sh é instância (spec/_fontes/backup.sh): a correção chega a quem instala depois
- prova: o teste do backup fica vermelho antes (HOME com espaço) e verde depois; o verificar-shellcheck com a base regravada sai 0, com três entradas a menos
- verifica: sh tests/backup.test.sh && sh pecas/scripts/verificar-entrega.test.sh
- executor: mecanico
- decidir: -

### T-1902 — trim e overlap uma vez só no verificar-plano [concluida]
- refs: AC-1902
- depende: -
- escreve: pecas/scripts/verificar-plano.sh
- possui: -
- le: -
- contexto: pecas/scripts/verificar-plano.sh:75-79 e :622-631 (validar), :1351-1355 e :1356-1365 (conjunto); provas/awk-comum.patch (a variável AWK_COMUM, somada ao início dos dois programas); provas/vp_diff.sh compara o validador de antes e o de depois sobre todos os planos; o overlap vai até a linha 631 (a faixa 622-630 quebrou todas as saídas na prova)
- prova: provas/vp_diff.sh sem diferença nos planos de docs/plans, no modo padrão, no --dados e no --ids; um mutante do overlap deixa o verificar.test.sh vermelho
- verifica: sh pecas/scripts/verificar.test.sh
- executor: mecanico
- decidir: -

### T-1903 — O portão verde numa linha [concluida]
- refs: AC-1903
- depende: -
- escreve: testar.sh, tests/testar-saida.test.sh
- possui: -
- le: -
- contexto: testar.sh:40 (a linha ok por harness); provas/testar-compacto.patch; o 091226 muda o testar.sh na T-1806 (o portão de versão): reancorar (D3)
- prova: o teste novo roda uma cópia do testar.sh num repositório temporário com harnesses falsos, um verde e um vermelho: sem -v, a rodada verde imprime só o resumo e a vermelha mostra a falha como hoje; com -v, a saída é a de hoje; ANTES, o caso da rodada verde fica vermelho no testar.sh de hoje (uma linha `ok` por harness) e, DEPOIS, verde; mutante: a linha `ok` de volta sem -v deixa o caso vermelho
- verifica: sh tests/testar-saida.test.sh
- executor: mecanico
- decidir: -

### T-1904 — A falha do portão diz o código de saída [concluida]
- refs: AC-1904
- depende: T-1903
- escreve: testar.sh, tests/testar-saida.test.sh
- possui: -
- le: -
- contexto: testar.sh:37-47 (o código de saída do harness, que só decide verde ou vermelho, e o bloco de falha); o frentes-cenario falhou com a saída vazia (provas/juizes.txt, C2); o 091226 muda o testar.sh na T-1806: reancorar (D3)
- prova: um harness falso que sai 1 sem saída, e outro que morre por sinal, aparecem com o código de saída e a marca de saída vazia; os dois casos ficam vermelhos no testar.sh de antes
- verifica: sh tests/testar-saida.test.sh
- executor: mecanico
- decidir: -

### T-1905 — O main do atualizar em funções por fase [concluida]
- refs: AC-1905
- depende: T-1902, T-1903
- motivo_depende: ordem D1: a refatoração do caminho do usuário depois das do validador e do portão (nível 2)
- escreve: atualizar.py, tests/atualizar-caracterizacao.test.py
- possui: -
- le: -
- contexto: atualizar.py:183-453; provas/srp-atualizar.patch (dez funções por fase e o caso do --escolhas); provas/pacote.py (os 18 cenários; `comparar` entre ANTES e DEPOIS); o 091226 muda o atualizar.py na T-1812 (a gravação do kit.json dentro do main): reancorar (D3)
- prova: o caso do --escolhas passa no código de antes e no de depois e fica vermelho num mutante; provas/pacote.py dá os 18 cenários iguais
- verifica: python3 tests/atualizar-caracterizacao.test.py && python3 tests/atualizar.test.py && python3 tests/atualizar-ajustes.test.py
- executor: mecanico
- decidir: -

### T-1906 — A branch de integração e o rel numa biblioteca só [concluida]
- refs: AC-1906
- depende: T-1901
- escreve: pecas/scripts/frentes/comum.sh, pecas/scripts/frentes/comum.test.sh, pecas/scripts/frentes/assumir.sh, pecas/scripts/frentes/assumir.test.sh, pecas/scripts/frentes/comunicados.sh, pecas/scripts/frentes/frentes.test.sh, pecas/scripts/frentes/indice.sh, pecas/scripts/frentes/indice.test.sh, pecas/scripts/frentes/prompts.sh, pecas/scripts/frentes/prompts.test.sh, pecas/scripts/frentes/readme.sh, pecas/scripts/frentes/registro.sh, pecas/scripts/frentes/registro.test.sh
- possui: -
- le: -
- contexto: provas/dry-frentes.patch; o indice.sh roda código no topo (variáveis e trap) e por isso não serve de biblioteca aos outros; o comum.sh só define funções, e sem ele o sh para e cita o arquivo (D6)
- prova: os casos novos de cada script passam antes e depois; os mutantes do comum.sh ficam vermelhos; provas/pacote.py muda só os arquivos de spec/_fontes/frentes/ e as contagens
- verifica: sh pecas/scripts/frentes/comum.test.sh && sh pecas/scripts/frentes/frentes.test.sh
- executor: mecanico
- decidir: -

### T-1907 — A tabela de preços com defeito não derruba nenhum consumidor [concluida]
- refs: AC-1907
- depende: T-1905
- motivo_depende: ordem D1: a primeira mudança de comportamento depois das refatorações provadas (nível 3); vem antes da T-1908 para a fonte única nascer com as três leituras já iguais, sem lógica no diff da refatoração
- escreve: pecas/claude/hooks/aviso-contexto.py, pecas/claude/medir-consumo.py, tests/precos.test.py
- possui: -
- le: -
- contexto: pecas/claude/hooks/aviso-contexto.py:43-56 e pecas/claude/medir-consumo.py:68-81 pegam uma tupla de exceções; pecas/claude/statusline.py:37-47 pega Exception; o medidor avisa no stderr (medir-consumo.py:79-81); o 091226 muda o aviso-contexto.py (T-1814, T-1822) e o medir-consumo.py (T-1815): reancorar (D3)
- prova: com a gravação de 400 dígitos e com o JSON aninhado fundo, os três leem tabela vazia (vermelho antes no aviso-contexto e no medidor); com a tabela boa, os preços são os de hoje
- verifica: python3 tests/precos.test.py && python3 pecas/claude/medir-consumo.test.py
- executor: mecanico
- decidir: -

### T-1918 — O plano só fecha com tudo confirmado, e o SKILL.md descreve o depois: como o validador [concluida]
- refs: AC-1918
- depende: T-1902, T-1904
- motivo_depende: o verificar-plano.sh é da T-1902; ordem D1: a regra nova do validador depois do portão que diz o código de saída (nível 3)
- escreve: pecas/scripts/verificar-plano.sh, pecas/spec/SKILL.md, pecas/spec/templates/feature.md, pecas/scripts/verificar.test.sh, tests/skill-spec.test.py
- possui: -
- le: -
- contexto: relê `pecas/spec/SKILL.md:110` antes de editar: o texto de hoje já diz que um plano ainda proposto passa e que a recusa só vem quando ele é aprovado; a tarefa concilia isso com o D11, e se o D11 já estiver cumprido no texto, a prova diz isso em vez de mexer. D10 e D11; provas/rodada2.txt (itens 4 e 5); pecas/spec/SKILL.md:110, cuja frase o tests/skill-spec.test.py:798 e :830-831 guarda como está (muda junto); pecas/scripts/verificar-plano.sh:1225, :1389-1396 e :1427-1430; pecas/spec/templates/feature.md:187; pecas/scripts/verificar.test.sh:613-625 (depois-espera-passa); a seção NÃO CONFERIDO deste plano é o primeiro caso real, e o formato é o dela: o item aberto fica na tabela (item, destino, prova que fecha), e o conferido sai da tabela para a linha "Conferido", com a prova; o plano que fechou antes da regra fica como a tarefa escolher, escrito no CHANGELOG; o 091226 muda o SKILL.md: reancorar (D3)
- prova: o caso novo (plano com todas as tarefas concluídas e um item aberto no NÃO CONFERIDO) fica vermelho no validador de antes e verde depois; mutante: sem a checagem nova, o caso fica vermelho; o depois-espera-passa segue verde, e o SKILL.md diz o que ele guarda; provas/vp_diff.sh sem diferença nos planos de docs/plans fora dos que a regra nova alcança, listados; mudança de comportamento marcada no CHANGELOG
- verifica: sh pecas/scripts/verificar.test.sh && python3 tests/skill-spec.test.py
- executor: pleno
- decidir: pergunta: a regra vale só para o plano que fechar depois dela | os planos já fechados ganham destino nos itens abertos

### T-1908 — Uma leitura só do precos.json, a tabela_precos.py [concluida]
- refs: AC-1908
- depende: T-1907
- escreve: pecas/claude/tabela_precos.py, pecas/claude/statusline.py, pecas/claude/statusline.test.py, pecas/claude/medir-consumo.py, pecas/claude/hooks/aviso-contexto.py, maquina.json, manutencao/avaliacao/sintetico/montar.sh, tests/precos.test.py
- possui: -
- le: -
- contexto: provas/dry-precos.patch; o requer em lista já é lido por instalador/copias.py:21, instalador/nucleo/estado.py:15 e instalador/pendencias.py:84, e esta é a primeira peça do maquina.json a usá-lo (D7); quem carrega a peça liga sys.dont_write_bytecode, para não deixar __pycache__ em .claude/; o 091226 muda o maquina.json e o aviso-contexto.py (T-1814, T-1822) e o medir-consumo.py (T-1815): reancorar (D3)
- prova: provas/pacote.py dá códigos, hook e sobra iguais nos 18 cenários, e a árvore muda só na peça nova, nos três consumidores e no teste da statusline; a peça sai com custo e rodape desligados
- verifica: python3 tests/precos.test.py && python3 pecas/claude/statusline.test.py && python3 tests/manifesto.test.py
- executor: mecanico
- decidir: -

### T-1919 — O frentes-cenario morto por sinal diz qual foi, e diz que começou [concluida]
- refs: AC-1919
- depende: T-1904, T-1906
- motivo_depende: com a T-1904, a falha do portão diz o código de saída, que o teste agora faz dizer o sinal; a T-1906 mudou o assumir.sh, que era a pista
- escreve: tests/frentes-cenario.test.sh
- possui: -
- le: -
- contexto: decisão do dono em 11/12/2026, opção (b): o diagnóstico mínimo. C2 (a falha da rodada inteira com a saída vazia); a causa não se repetiu em 24 rodadas (provas/rodada2.txt, item 3), nem em 102 com 3 ao mesmo tempo e 60 sob carga; a pista do relógio do assumir.sh não vale, porque o teste não chama o assumir.sh; o trap do teste (tests/frentes-cenario.test.sh:28) saía 1 calado
- prova: ANTES, os casos que matam o teste por HUP, INT e TERM ficam vermelhos (sem o sinal e sem a linha de progresso); DEPOIS, verdes; mutantes: o trap antigo de volta e a linha de progresso tirada, os dois vermelhos; 20 rodadas do teste, com 3 ao mesmo tempo, verdes
- verifica: sh tests/frentes-cenario.test.sh
- executor: pleno
- decidir: o código de saída do trap (1 ou 128 mais o sinal) e como o caso mata o teste sem corrida nem recursão

### T-1921 — Os agentes do kit cabem no orçamento do preâmbulo [concluida]
- refs: AC-1921
- depende: T-1906
- motivo_depende: ordem D1: a correção que muda o que o usuário recebe vem depois das fontes únicas (nível 4)
- escreve: manutencao/agentes/etapa.md, pecas/claude/agents/etapa.md, pecas/opencode/agents/etapa.md, pecas/scripts/verificar-preambulo.sh, tests/verificar-preambulo.test.sh, tests/etapa.test.py
- possui: -
- le: -
- contexto: E5 e provas/instancias-apagadas.txt (o verificar-preambulo sobre os agentes de pecas/: as duas FALHA do etapa.md; os outros 12 passam); pecas/scripts/verificar-preambulo.sh:14 e :27 (o orçamento por variável de ambiente); pecas/scripts/verificar-entrega.sh:83 e :270; os agentes saem de uma fonte só (manutencao/agentes/), com teste; o etapa.md é instância: a mudança no agente chega a quem instala depois, e a do orçamento, que é peça, chega a todos; o 091226 muda os agentes: reancorar (D3)
- prova: ANTES, o caso novo do teste do preâmbulo (o verificador sobre os agentes de pecas/) fica vermelho; DEPOIS, verde; mutante: o etapa.md ou o orçamento de hoje deixa o caso vermelho; um projeto da 1.5.1 atualizado, com o verificar-entrega ligado, dá o resultado que a tarefa escreve no CHANGELOG
- verifica: sh tests/verificar-preambulo.test.sh && python3 tests/etapa.test.py
- executor: pleno
- decidir: pergunta: o etapa.md encolhe, e o que é consulta vai a um arquivo que ele lê quando precisa | o orçamento do agente sobe, com a medida do custo de cache, e chega também a quem já tem o etapa.md
- justificativa_pleno: as duas saídas da decisão escrevem arquivos diferentes (os três etapa.md, ou o verificador), e o teste do preâmbulo e o do etapa conferem as duas

### T-1914 — O atualizar traz de volta toda instância que falta, e a linha das escolhas mostra o opcional desligado [concluida]
- refs: AC-1914
- depende: T-1905, T-1908
- escreve: atualizar.py, ATUALIZAR.md, maquina.json, instalador/borda/instancias.py, instalador/borda/settings.py, instalador/copias.py, instalador/tela/escolhas.py, tests/atualizar-instancias.test.py, tests/atualizar.test.py, tests/atualizar-caracterizacao.test.py, tests/atualizar-ajustes.test.py, tests/atualizacao-pacote.test.sh
- possui: -
- le: -
- contexto: D9 e D12 (QF-007 (b), QF-008 (b), QF-009 (a)); provas/instancias3.patch e provas/instancias3.txt (o protótipo final, o teste com os mutantes, as provas Q1 a Q4 e o portão); provas/instancias-apagadas.txt (o efeito de cada instância que falta); provas/instancias2.txt é o desenho anterior, que as respostas trocaram; um filtro só para instalar e atualizar (instalador/copias.py: o sinal, o opcional ligado no kit.json e a de sinal runtime com a trava); o maquina.json muda só o `_comentario` das instâncias; o comando do recomendado é o `instalar --reconfigurar` com `--opcional X=sim` dos desligados de `padrao: true` e do release com o sinal dele, e nunca o `--recomendado`, que refaz modelos e git; o `--escolhas` de hoje fica como está; tests/atualizacao-pacote.test.sh:137-155 (a comparação só das peças); o 091226 muda o atualizar.py e o settings.py (T-1812) e o maquina.json (T-1814): reancorar (D3)
- prova: o teste novo fica vermelho no código de antes (no protótipo, 22 falhas) e em cada mutante de ramo (o sinal, o pendente, o desligado, a trava, o que já existe, o diagnóstico, o bit de execução, a lacuna, a linha do que voltou, o kit.json com opcionais fora de forma, a linha dos desligados, o comando de ligar um, a linha sem desligado, o recomendado sem o filtro de padrão, o release sem sinal, o recomendado sem desligado de padrão, as flags juntas e o opcional desconhecido); o teste do pacote passa a comparar as instâncias e a apagar cada uma das quatro que não são trava, validador nem receita; sem terminal, com a entrada num pipe que não fecha, nada trava (timeout); com terminal simulado (pty), o `--escolhas` abre o reconfigurar com o desligado desmarcado, e ligar ali funciona; uma rodada à mão num terminal de verdade, no relato da etapa; o comando do recomendado muda só os opcionais no kit.json; provas/pacote.py --fixtures: os 6 cenários de instalação nova iguais byte a byte, e nos 12 atualizados só as instâncias que faltavam e a linha escolhas
- verifica: python3 tests/atualizar-instancias.test.py && python3 tests/atualizar.test.py && python3 tests/atualizar-ajustes.test.py && sh tests/atualizacao-pacote.test.sh
- executor: pleno
- decidir: pergunta: a linha escolhas omite o release desligado quando o sinal dele não vale no projeto (a instalação o desligou, não a pessoa) | mostra todo desligado, como o kit.json grava
- justificativa_pleno: o teste novo, o teste do pacote e as fixtures do atualizar mudam com a mesma saída nova; separados, o vermelho de um teste não teria o código que o deixa verde

### T-1915 — O ATUALIZAR.md manda ler a saída do atualizar [concluida]
- refs: AC-1915
- depende: T-1914, T-1921
- escreve: ATUALIZAR.md, tests/atualizar-instancias.test.py, tests/etapa.test.py, tests/juiz-regra.test.py
- possui: -
- le: -
- contexto: ATUALIZAR.md:90 (a frase "já mostrou") e a lista de 90 a 160; as conferências de conteúdo do roteiro (o bloco de escrita das fixtures, o -printf, o stat) ficam; tests/etapa.test.py:366-380 e tests/juiz-regra.test.py:254-272 exigem os agentes etapa e juiz na lista; a lista custa contexto a cada atualização, e a saída do atualizar a cobre depois da T-1914; ATUALIZAR.md:141 (a conferência "PROMETIDO E INEXISTENTE" aceita o agente em qualquer runtime e acusa o `explore` nativo, E4; nenhum teste a guarda) e :193 (o reconfigurar como `python3 <kit>/instalar.py`, e a linha escolhas imprime a forma npx, E6); o parágrafo da pergunta no chat (QF-007) entra com a T-1914 e fica
- prova: o caso novo falha se uma instância do manifesto ficar sem quem a traga (nem a saída do atualizar, nem o roteiro); um caso novo roda a conferência do :141 num projeto com os dois runtimes: o agente que falta num deles aparece, e o `explore` nativo não; outro confere que o reconfigurar do roteiro é a forma que a linha escolhas imprime; os testes de etapa e de juiz conferem o desenho escolhido
- verifica: python3 tests/atualizar-instancias.test.py && python3 tests/etapa.test.py && python3 tests/juiz-regra.test.py
- executor: pleno
- decidir: pergunta: a lista à mão sai e o roteiro manda ler a saída do atualizar | a lista fica completa, conferida contra o maquina.json

### T-1916 — O remover leva o settings.json só do kit e o __pycache__ [concluida]
- refs: AC-1916
- depende: T-1914
- motivo_depende: ordem D1: uma mudança de comportamento do usuário por nível, cada uma com a sua prova do pacote (nível 6)
- escreve: instalador/remocao.py, instalador/acoes.py, pecas/claude/hooks/trava-escrita.py, pecas/claude/hooks/trava-frente.py, tests/remocao-sobras.test.py
- possui: -
- le: -
- contexto: provas/remover-sobras.patch e provas/correcoes.txt (o settings.json é só do kit quando o resto, tirado o que é do kit, é o que a versão do kit no histórico deixa); instalador/remocao.py:78 e remover.py:49 (o __pycache__ pulado); a trava-escrita e a trava-frente só deixam de gravar bytecode: nenhuma regra de bloqueio muda; segue a QF-003; o 091226 muda o remocao.py (T-1813) e o acoes.py (T-1812): reancorar (D3)
- prova: o teste novo fica vermelho no código de antes, com os dois mutantes no próprio teste; provas/pacote.py, com --fixtures: a sobra de settings.json some nos 12 cenários atualizados, nenhum __pycache__ sobra e a suíte instalada do plugin do OpenCode passa; as suítes da trava-escrita e da trava-frente dão o resultado de antes
- verifica: python3 tests/remocao-sobras.test.py && python3 tests/remocao.test.py && python3 pecas/claude/hooks/trava-escrita.test.py && python3 pecas/claude/hooks/prumo_frente/trava-frente.test.py
- executor: mecanico
- decidir: -

### T-1920 — Sem uma peça do prumo, o portão e o commit dizem o que falta [concluida]
- refs: AC-1920
- depende: T-1901, T-1914, T-1915
- motivo_depende: a mensagem aponta o atualizar --aplicar, que traz de volta toda instância que falta a partir da T-1914; o verificar-entrega.sh também é da T-1901; o ATUALIZAR.md também é da T-1915, e as duas o escrevem
- escreve: pecas/scripts/verificar-entrega.sh, pecas/scripts/verificar-entrega.test.sh, pecas/hooks/commit-msg, pecas/hooks/versionamento.test.sh, ATUALIZAR.md
- possui: -
- le: -
- contexto: E2 e E3; provas/instancias-apagadas.txt (S5: sem o verificar-inventario.sh o portão sai verde; S3: sem o spec-acompanha todo commit sai 1 com "not found"); pecas/scripts/verificar-entrega.sh:188-208 (o pulo é de propósito para o verificador desligado, de comando vazio) e :83; pecas/hooks/commit-msg:27-32 (o frente-trailer é conferido, o spec-acompanha não); a T-1901 também muda o verificar-entrega.sh; o 091226 pode mudar os hooks: reancorar (D3)
- prova: ANTES, os casos novos ficam vermelhos (o portão verde sem o arquivo do inventário ou do preâmbulo; o commit com "not found"); DEPOIS, o portão sai 1 com o arquivo e o comando que o traz, a documentação sem o arquivo segue pulada numa linha visível, o verificador de comando vazio segue pulado, e o commit diz o que falta e como trazer; um mutante por caso
- verifica: sh pecas/scripts/verificar-entrega.test.sh && sh pecas/hooks/versionamento.test.sh
- executor: pleno
- decidir: pergunta: o commit sem o spec-acompanha para, com a mensagem e o comando | passa com aviso, e o atualizar o traz de volta

### T-1909 — O medidor calcula numa função e imprime noutra [concluida]
- refs: AC-1909
- depende: T-1908, T-1916
- motivo_depende: ordem D1: as refatorações a provar depois das correções provadas (nível 7)
- escreve: pecas/claude/medir-consumo.py, pecas/claude/medir-consumo.test.py
- possui: ResumoDoMedidor
- le: -
- contexto: pecas/claude/medir-consumo.py:940-1147 (resumir); os chamadores são o main do medidor e o pecas/claude/hooks/aviso-consumo.py:242, que pede meta_delegacao verdadeiro; o caso falso não tem teste; o 091226 muda o medidor na T-1815 (a linha SKILLS): reancorar (D3)
- prova: a caracterização entra antes (a saída do medidor sobre uma transcrição fixa, com meta_delegacao verdadeiro e falso) e passa antes e depois, byte a byte; o resumir segue com a mesma assinatura e o mesmo retorno; mutante: um campo trocado no cálculo deixa a caracterização vermelha
- verifica: python3 pecas/claude/medir-consumo.test.py
- executor: pleno
- decidir: código não lido: onde o cálculo e a impressão do resumir se separam sem mudar a ordem do que se imprime

### T-1911 — O main do instalar em funções por fase [concluida]
- refs: AC-1911
- depende: T-1916
- motivo_depende: ordem D1: as refatorações a provar depois das correções provadas (nível 7)
- escreve: instalar.py, tests/instalar-cli.test.py
- possui: -
- le: -
- contexto: instalar.py:907-1033 (main: argumentos, conferência, perguntas, plano e execução; flags reconfigurar, simular, sem_perguntas, recomendado e pelo_atualizar); o padrão é o da T-1905; provas/pacote.py; o 091226 muda o instalar.py (T-1813) e o tests/instalar-cli.test.py (T-1814): reancorar (D3)
- prova: cada flag do main tem caso antes da mudança, verde antes e depois; mutante: uma flag ignorada no main deixa o caso dela vermelho; provas/pacote.py dá os 18 cenários iguais
- verifica: python3 tests/instalar.test.py && python3 tests/instalar-cli.test.py && sh tests/instalacao.test.sh
- executor: pleno
- decidir: código não lido: as fronteiras das fases do main do instalar, que mistura conferência, perguntas e execução com o modo simular

### T-1913 — O diagnóstico detecta sem gravar, e o --aplicar grava [concluida]
- refs: AC-1913
- depende: T-1914, T-1916
- motivo_depende: ordem D1: as refatorações a provar depois das correções provadas (nível 7)
- escreve: instalador/borda/settings.py, instalador/borda/projeto.py, instalador/borda/migracao.py, tests/atualizar-sem-escrita.test.py
- possui: -
- le: -
- contexto: instalador/borda/settings.py:64 (acertar_allows), :129 (copiar_instancias), :146 (trocar_orfaos) e :216 (ligar_hooks); instalador/borda/projeto.py:42 (atribuicao); instalador/borda/migracao.py:79 (migrar_features); cada uma ramifica no aplicar; a função de hoje fica, com a mesma assinatura, como a composição da detecção e da aplicação, então os chamadores, o tests/settings.test.py e o tests/projeto.test.py não mudam; a T-1914 muda o copiar_instancias; o 091226 muda os três arquivos (T-1812, T-1813): reancorar (D3)
- prova: o teste novo (o diagnóstico não muda nenhum byte de projetos da 1.4.1, da 1.5.1, da 1.6.0 e novos) entra antes e passa antes e depois; mutante: uma gravação no diagnóstico deixa o teste novo vermelho; provas/pacote.py dá os 18 cenários iguais
- verifica: python3 tests/atualizar-sem-escrita.test.py && python3 tests/atualizar.test.py && python3 tests/atualizar-ajustes.test.py
- executor: pleno
- decidir: código não lido: o que cada uma das seis funções grava, para a detecção devolver a lista de mudanças sem gravar nada

### T-1910 — O aviso-consumo usa o medidor por um contrato escrito [concluida]
- refs: AC-1910
- depende: T-1909
- escreve: pecas/claude/hooks/aviso-consumo.py, pecas/claude/hooks/aviso-consumo.test.py
- possui: -
- le: ResumoDoMedidor
- contexto: pecas/claude/hooks/aviso-consumo.py:50-63 (o medidor por importlib) e :238-243 (BASELINE, medir_claude, resumir com a saída desviada, retrabalho); a função de cálculo vem da T-1909
- prova: o hook dá o mesmo aviso sobre a mesma transcrição, gravado ANTES da mudança e conferido DEPOIS; o teste do contrato fica vermelho num medidor sem um dos nomes que o hook usa
- verifica: python3 pecas/claude/hooks/aviso-consumo.test.py
- executor: mecanico
- decidir: -

### T-1912 — O texto da tela do instalar mora no instalador/tela [concluida]
- refs: AC-1912
- depende: T-1911
- escreve: instalar.py, instalador/tela/instalacao.py, tests/instalar-saida.test.py
- possui: -
- le: -
- contexto: das 50 funções do instalar.py, 29 montam ou imprimem texto; só duas são chamadas de fora, por teste (imprimir_execucao em tests/instalar-acoes.test.py e dica_pendencias em tests/instalar-pendencias.test.py); instalador/tela/__init__.py:1-3 (o que aparece no terminal mora na tela); as funções que também executam ficam no instalar.py, que importa as que saem; a regra de camadas é a do tests/arquitetura.test.py; o 091226 muda o instalar.py na T-1813: reancorar (D3)
- prova: a caracterização entra antes (`tests/instalar-saida.test.py`: a saída do instalar numa instalação nova, nos perfis mínimo e recomendado, com e sem terminal simulado) e passa ANTES e DEPOIS, byte a byte; mutante: um texto trocado numa função movida deixa a caracterização vermelha; provas/pacote.py dá os 18 cenários iguais; a regra de camadas e as suítes do instalar seguem verdes
- verifica: python3 tests/arquitetura.test.py && python3 tests/instalar-acoes.test.py && python3 tests/instalar-pendencias.test.py && python3 tests/instalar.test.py && python3 tests/instalar-saida.test.py
- executor: pleno
- decidir: código não lido: quais funções de texto dependem do estado do instalar.py, e como saem sem import circular

### T-1917 — O remover não deixa .gitignore vazio nem docs/ vazia [concluida]
- refs: AC-1917
- depende: T-1916, T-1913
- motivo_depende: ordem D1: a correção a provar por último (nível 8)
- escreve: instalador/remocao.py, tests/remocao-sobras.test.py
- possui: -
- le: -
- contexto: provas/pacote.txt (A6: o .gitignore de 0 bytes e a docs/ vazia no perfil recomendado); instalador/remocao.py (planejar: as pastas vazias e as linhas do ignore); segue a QF-003; o 091226 muda o remocao.py na T-1813: reancorar (D3)
- prova: os casos novos ficam vermelhos antes: o .gitignore que o kit criou e o git não rastreia sai; o rastreado e o com texto do projeto ficam; a pasta vazia que o kit criou sai; mutante: apagar o .gitignore rastreado deixa o caso dele vermelho; provas/pacote.py, com --fixtures: a sobra some no perfil recomendado e a suíte instalada do plugin do OpenCode passa
- verifica: python3 tests/remocao-sobras.test.py && python3 tests/remocao.test.py
- executor: pleno
- decidir: depuração: por que a pasta docs/ vazia fica depois do remover, e como saber que o .gitignore vazio é do kit sem apagar o do projeto
```

## Prova prática

Os harnesses, patches e relatos estão em `docs/plans/091226-qualidade-estrutural/provas/`. Cada proposta rodou contra o kit de 5999cbd (ANTES) e contra um clone com a mudança, commitada no clone (DEPOIS), em projetos simulados. As suítes rodaram com `GITHUB_ACTIONS=true` e `core.hooksPath .githooks` no clone; nos clones, o portão ficou verde fora o `codificacao` (C1) e o `frentes-cenario` intermitente (C2). Os arquivos passam no `verificar-generico` com a pasta em stage.

### Pelo pacote (`provas/pacote.py`, `provas/pacote.txt`)

`npm pack` do clone, e para cada runtime (claude, opencode e os dois) e perfil (mínimo e recomendado): instalação nova, e projetos da 1.4.1, da 1.5.1 e da 1.6.0 publicadas, atualizados pelo pacote novo, com o hook chamado como o `settings.json` manda e o remover no fim. ANTES: 18 cenários, os quatro achados A1, A4, A5 e A6; as suítes instaladas do safety-net passaram (443 e 322 casos). DEPOIS: o `main` do atualizar em fases dá os 18 iguais byte a byte (607 s); as fontes únicas de preços e de frentes mudam só os arquivos e contagens esperados; as instâncias e o remover mudam o que se esperava, marcado como mudança de comportamento.

### Refatorações (`provas/refatoracoes.txt`)

`srp-atualizar.patch`, `dry-precos.patch` (224 casos, 3 mutantes), `dry-frentes.patch` (42 casos e mutantes), `awk-comum.patch` (`provas/vp_diff.sh`: os planos e o `--ids` iguais byte a byte; a primeira tentativa, com a faixa errada, mudou as 59 saídas, e um mutante do overlap muda 18) e `testar-compacto.patch` (verde numa linha; `-v` igual ao de hoje).

### Correções (`provas/correcoes.txt`)

`instancias.patch` (25 falhas antes, 4 mutantes; de 1.4.1, cinco instâncias trazidas e quatro de lacuna listadas) e `remover-sobras.patch` (20 casos, 2 mutantes; a sobra de `settings.json` some nos 12 cenários atualizados). Os riscos do desenho das instâncias estão na QF-002.

### Rodada 2: a instância que falta (`provas/instancias-apagadas.txt`, `provas/instancias2.txt`, `provas/instancias2.patch`)

A pergunta do dono, "o arquivo apagado de propósito causa mal funcionamento do prumo?", respondida instância por instância: cada uma das 34 apagada num projeto instalado pela 1.5.1, com as sondas dos fluxos antes e depois (quebra 25, das quais 7 com sonda, 15 por leitura estática e 3 por juízo; degrada 8; nada 1). O protótipo do desenho proposto (D9, QF-007 (b) e QF-008 (a)), num clone de b4d9d32: o teste novo com 31 casos, 24 vermelhos no código de antes e sete mutantes de ramo vermelhos, verde também em Python 3.8; as suítes do clone verdes; pelo pacote, as provas de uso P3 a P7 (sem terminal nada trava, nem com a entrada num pipe que não fecha; com pty aparece a tela do instalar; o arrependimento volta pelo comando e pelo recomendado, e o `backup.sh` roda; o projeto instalado com escolhas não ganha o que desligou, e o kit.json fica igual; sem o `spec-acompanha` o commit sai 1, e depois do `--aplicar` volta a passar); os 18 cenários com `--fixtures`: os 6 de instalação nova iguais byte a byte, e nos 12 atualizados só as instâncias core que faltavam, sem diferença em código de saída, hook, testes instalados ou remover; o mesmo nas versões 1.0.0 a 1.4.0; o portão inteiro do clone, 89 verdes.

### Rodada 3: o desenho das respostas do dono (`provas/instancias3.txt`, `provas/instancias3.patch`)

Com a QF-007 (b), a QF-008 (b) e a QF-009 (a), o protótipo foi reduzido ao que tem caso (D12): toda instância que a instalação traria volta, e a linha `escolhas` cita o opcional desligado, com o comando que liga um e o do recomendado. O teste novo: 22 falhas no código de antes, 0 depois, também em Python 3.8; 21 mutantes de ramo vermelhos. Pelo pacote: as quatro apagadas voltam iguais à origem, e o `backup.sh` roda; o opcional desligado não volta nem é cobrado, e o comando de ligar o traz; o do recomendado muda só os opcionais no kit.json (o `--reconfigurar --recomendado` de hoje refaz modelos e git, por isso não é o comando); com pty, o `--escolhas` mostra o desligado desmarcado; sem terminal nada trava; os 18 cenários com `--fixtures`: os 6 de instalação nova iguais byte a byte, e nos 12 atualizados só as instâncias que faltavam e, nos 6 do perfil recomendado, a linha `escolhas`; o mesmo nas versões 1.0.0 a 1.4.0, com os códigos de saída iguais; o portão inteiro do clone, 89 verdes.

### shellcheck (`provas/shellcheck.txt`)

Linha de base por dialeto, a conferência de cada warning, e o mecanismo: a base de hoje sai 0; um aviso novo sai 1; três linhas a mais no topo de um arquivo saem 0; um aviso corrigido sai 0 com nota; 13 a 14 s por rodada.

### Juízes, código morto e mensagens (`provas/juizes.txt`, `provas/morto.txt`)

Três juízes, 21 alegações: 20 confirmadas, 1 refutada (B7), nenhuma dispensada. Código morto, portabilidade, contexto permanente dos agentes e mensagens: sem achado fora da nota do `trailer.sh`.

### NÃO CONFERIDO

Pela D10, nenhum item fica sem destino, e o plano só fecha com todos conferidos. Cada item diz a tarefa que o fecha e a prova que conta; o item conferido sai da tabela para a linha "Conferido", com a prova.

| Item | Destino | Prova que fecha |
|---|---|---|
| macOS e Python 3.8 pelo caminho do pacote (a máquina de prova é Linux com Python 3.12; no protótipo da T-1914, só o `py_compile` e o teste novo rodaram em Python 3.8, verdes) | CI do push (sessão principal); os casos são da T-1914: a comparação das instâncias e os cenários de apagar (as quatro que não são trava, validador nem receita) entram no `tests/atualizacao-pacote.test.sh`, que o CI roda nos três jobs | o `gh` com os três jobs verdes nas duas rodadas, com os casos novos (Fecho) |
| O shellcheck no CI (a versão fixada; o macos-15 fica sem o passo, pela D4) | CI do push (sessão principal) | o `gh` com as duas rodadas do CI verdes, com o passo |

Conferido na rodada 2: as versões publicadas antes da 1.4.1 (`provas/rodada2.txt`, item 2). O mínimo da 1.0.0, 1.2.0, 1.3.0 e 1.4.0 e o recomendado da 1.3.0 e 1.4.0 dão, pelo pacote de hoje, os códigos de sempre (só a sobra do A4 e do A6); o recomendado da 1.0.0 e da 1.2.0 não se monta pelo harness, porque essas versões não têm a opção `--recomendado`, e foi para a linha do perfil com opcionais, na tabela acima; a 1.5.0 foi despublicada. Conferido também, com o protótipo final da T-1914: as mesmas versões atualizadas pelo pacote do clone dão os mesmos códigos, hook e sobra, e só ganham as instâncias que faltavam e a linha `escolhas` com o desligado (`provas/instancias3.txt`, item 4). Conferidas na rodada 3: as respostas às QF-007, QF-008 e QF-009, gravadas na tabela das QF, e o desenho delas, provado no `provas/instancias3.txt`. Conferidos na etapa 5 (T-1914): o perfil com opcionais da 1.0.0 e da 1.2.0, pelo pacote em cada versão com cada um dos oito opcionais ligado (16 projetos), atualizado pelo pacote de antes e pelo de depois: depois do `--aplicar` as duas árvores são iguais, nenhuma peça nova ou mudada, nenhuma instância da instalação nova faltando, e o de depois diz em `voltou` as 13 instâncias que trouxe (nessas versões sem kit.json, o atualizar de antes também já as trazia); e o opcional lido só no kit.json, pelo caso do `tests/atualizar-instancias.test.py` que percorre o `maquina.json` e falha com instância de opcional de padrão não nulo (o mutante que dá padrão a uma delas fica vermelho, 4 falhas). Conferidos na etapa 7: as tarefas T-1909, T-1911 e T-1913 e o `tests/atualizar-sem-escrita.test.py`, com ANTES, DEPOIS e o mutante de cada uma no relato da etapa 7, em `## Execução`. Conferidos na etapa 8: as tarefas T-1910, T-1912 e T-1917, com ANTES, DEPOIS e o mutante de cada uma no relato da etapa 8, em `## Execução`; e a suíte instalada do plugin do OpenCode no DEPOIS, verde no fim da T-1914, da T-1916 e da T-1917 pelo `provas/pacote.py --fixtures` (na etapa 8: 329 e 586 casos, e a trava 611 e 868, nos cenários recomendado da 1.4.1 e novo). Conferida na retomada da etapa 6: a T-1920, com ANTES, DEPOIS e o mutante de cada caso no relato da retomada, em `## Execução`.

Conferido no fechamento, em 13/12/2026, no 7f3c218 (rodada 49147658114 do CI, push, os três jobs verdes com 108 harnesses): o `tests/backup.test.sh` e o `tests/testar-saida.test.sh`, verdes nos três jobs; o `frentes-cenario`, 145 ok nos três jobs, sem voltar a falhar (a causa da falha de 09/12/2026 não foi achada; se voltar, a saída diz o sinal, pela T-1919); e o `--escolhas` num terminal de verdade, rodado pelo dono: o `custo`, o `rodape` e o `release` apareceram desmarcados, ele marcou os três, as peças vieram, o diagnóstico deu 199 em dia e nenhuma de fora, e o `settings.json` ficou igual ao de uma instalação já com o custo e o rodapé ligados.

## Fecho

- Só se considera entregue com tudo confirmado (D10): nenhuma linha aberta na tabela do NÃO CONFERIDO; o status não passa a concluído antes disso, e, depois da T-1918, o validador barra. As linhas que dependem do `gh` só fecham depois do último push; a última tarefa passa a concluída só depois delas.
- `sh testar.sh` verde ao fim de cada etapa e no fim do plano.
- `provas/pacote.py` ao fim de cada nível que muda o que o usuário recebe, contra o ANTES gravado no começo do plano (depois do 091226): só as diferenças esperadas.
- O CI nas duas rodadas (push e pull request), cada uma com os três jobs (ubuntu-24.04 com Python 3.12, ubuntu-22.04 com Python 3.8, macos-15), com o passo do shellcheck verde no ubuntu-24.04, conferido pelo `gh` antes de qualquer tag.
- `CHANGELOG.md` com a entrada em "Não lançado", e as mudanças de comportamento marcadas.
- `python3 pecas/claude/medir-consumo.py` no fim, para a linha da medição do plano.

## Conferência

Painel: plano na fila (espera o 091226): só o validador; `plano ok: 091226-qualidade-estrutural.md: 22 tarefas, 8 etapas, etapa 1 com 3 (limite 3), caminho critico 8`. Na frente da fila, antes da aprovação, 1 juiz de direção (`pecas/spec/templates/juiz.md`).
Acima do painel: coerência e execução, pedida pelo dono para fechar esta auditoria.
coerência e execução · sonnet (autor no forte) · 0 BLOQUEIA, 2 CORRIGE, 5 NOTA
Aceitos: os dois CORRIGE (quatro contextos sem a reancoragem do 091226: T-1904, T-1908, T-1912 e T-1917; o AC-1914 e a prova da T-1914 davam o desenho (a) como decidido) e as cinco NOTA (as linhas do testar.sh, que também mostraram que o bloco de falha já traz as 15 últimas linhas e mudaram a T-1904; o tempo sem as suítes, agora em `provas/pacote.txt`; o teste da statusline na prova da T-1908; a precedência da T-1907 sobre a T-1908; a base do shellcheck conferida no CI).
Rebatidos: nenhum.
Rodada 2 (as respostas do dono, a T-1914 provada e as tarefas T-1918 a T-1921), só nas partes mudadas:
coerência e execução · sonnet (autor no forte) · 0 BLOQUEIA, 10 CORRIGE, 3 NOTA
Aceitos: todos (`provas/juizes.txt`, rodada 2). Rebatidos: nenhum.
Rodada 3 (as respostas às QF-007, QF-008 e QF-009), só nas partes mudadas:
coerência e execução · sonnet (autor no forte) · 0 BLOQUEIA, 3 CORRIGE, 3 NOTA
Aceitos: todos (`provas/juizes.txt`, rodada 3). Rebatidos: nenhum.
Rodada de direção (as correções do juiz de direção, em 11/12/2026), só nas partes mudadas:
direção · juiz-medio · em 11/12/2026 · 0 BLOQUEIA, 3 CORRIGE, 3 NOTA
Aceitos: os CORRIGE dos tamanhos do `etapa.md` e do `## Não lançado` (itens 1 e 2); o CORRIGE do índice, porque só um plano fica ativo por vez e o 101226-2 é fechado no índice antes da aprovação deste; e as notas da 1.6.0 na prova do pacote e do `SKILL.md:110` (itens 3 e 4).
NOTA, sem ação: sem conflito de `escreve` com os planos 101226-ambiente-fora-do-repositorio e 111226-parecer-de-consumo.
Rebatidos: nenhum.
Ao dono: nada aberto (as QF-001 a QF-009 estão respondidas). Para ele saber: a QF-007 (b) foi entregue pelo reconfigurar de hoje (`--reconfigurar --opcional`), sem o `--trazer` e sem a tela nova do texto da opção, porque com a QF-008 (b) nenhuma instância ficou opcional (D12); o `--trazer` volta se o dono pedir.
Rodada do painel sobre o diff (11/12/2026, depois da etapa 8), sobre os commits das tarefas concluídas de cada lente; a T-1919 e a T-1920 ficam fora, pendentes:
Painel: `painel: 2 juízes · coerência e execução (T-1918, T-1919, T-1921, T-1914, T-1915, T-1920, T-1909, T-1911, T-1913, T-1912, T-1917) · trava e segurança (T-1900, T-1901, T-1902, T-1907, T-1918, T-1908, T-1921, T-1916, T-1920, T-1910)`
trava e segurança · juiz-forte (autor no médio e no barato) · 0 BLOQUEIA, 0 CORRIGE, 1 NOTA · fecha
coerência e execução · juiz-forte (autor no médio e no barato) · 0 BLOQUEIA, 0 CORRIGE, 2 NOTA · fecha
Aceitos: nenhum para corrigir. As três NOTA ficam registradas, sem ação nesta fase: a `docs/` vazia que já existia antes da instalação sai junto com a `docs/plans` do kit (`instalador/remocao.py:330-334`; o git não rastreia pasta vazia, e o limite foi aceito pela T-1917); o título da seção tem de ser exatamente `NÃO CONFERIDO` (`pecas/scripts/verificar-plano.sh:810`), e o "item fechado diz a prova" é só formato.
Rebatidos: a NOTA da trava (`instalador/remocao.py:254-285`, T-1916): reproduzida (instalar pelo recomendado, editar a `trava-escrita.py`, remover: o `settings.json` sai e a trava editada fica sem fiação), mas o remover diz da trava editada "apague à mão", e manter ligada uma trava num projeto de onde o kit saiu seria a anomalia; nada do projeto se perde. Vai à sessão como ponto de decisão.
Ao dono: a NOTA rebatida da trava (se o `settings.json` deve segurar a fiação do hook editado, como já segura a do plugin editado).
Depois da rodada do painel (13/12/2026): a T-1919 e a T-1920, que ficaram fora dela, fecharam por decisão do dono, a T-1919 pela opção (b) e a T-1920 pela opção (a). Os juízes não rodam de novo, por decisão da condução: o diff novo é teste, portão (o `verificar-entrega.sh` e o `commit-msg` da T-1920, com os oito mutantes vermelhos) e texto.
Fica para o CI do push: o macOS e o Python 3.8 pelo pacote, o passo do shellcheck (com os dois SC1007 da T-1907), o `backup.test.sh`, o `testar-saida.test.sh` e o `frentes-cenario`. Fica para o dono: a rodada à mão do `--escolhas` num terminal de verdade.

## Comunicados

## Execução

Antes da etapa 1, com a 1.6.1 já lançada, o condutor cria `## Não lançado` no topo do `CHANGELOG.md`, se ela não existir; as tarefas escrevem ali.

- Etapa 1 em 11/12/2026, pela `etapa`, as três tarefas no `mecanico`, sem subida: T-1900 (f646462), T-1902 (09efc1c) e T-1903 (este commit). Portão `sh testar.sh` verde: 101 harnesses. `ci: sem run (23e1701)`. A linha de base do shellcheck no HEAD de hoje tem 99 avisos em 92 arquivos (o AC-1900 diz 100, medido em 5999cbd). O CI segue com `sh testar.sh` sem `-v`: a rodada verde no log do CI passa a ser só o resumo.
- Etapa 2 em 11/12/2026, pela `etapa`, as três tarefas no `mecanico`, sem subida: T-1901 (2638165), T-1904 (fa61999) e T-1905 (este commit). Portão `sh testar.sh` verde: 102 harnesses. `ci: sem run (1026b82)`. A linha de base do shellcheck tem agora 96 avisos (as três entradas saíram à mão, sem shellcheck local; a confirmação de que nada novo entrou é do CI, D4). O `main` do atualizar virou 12 funções por fase (o patch dizia dez e define 12); a única linha nova desde 5999cbd, a `gravacao.gravar_texto` da T-1812, foi levada junto; o `provas/pacote.py` deu 18 de 18 cenários iguais byte a byte.
- Etapa 3 em 11/12/2026, pela `etapa`: T-1906 (35f7276) e T-1907 (c5295fd) no `mecanico`, T-1918 (este commit) no `pleno`, sem subida. A T-1907 teve uma segunda volta no `mecanico`: o `precos_vencidos` (`medir-consumo.py:103`) tinha a mesma tupla de exceções e derrubava o medidor inteiro com a tabela patológica. A T-1918 decidiu que a regra vale para o plano que fechar depois dela: nenhum plano fechado tem a seção, e o `vp_diff` deu 60 planos sem diferença. Portão `sh testar.sh` verde: 104 harnesses. `ci: sem run (dab39d3)`. O `provas/pacote.py`, com clones que têm a história (cópia sem as tags faz o atualizar ver arquivo editado), deu códigos, hook e sobra iguais nos 18 cenários; a árvore muda só nos arquivos das três tarefas, e a saída só nas contagens.
- Etapa 4 em 11/12/2026, pela `etapa`, parcial: T-1908 (7ba977a) no `mecanico`, T-1921 (este commit) no `pleno`, sem subida; a T-1919 (`pleno`) segue pendente, levada ao dono como QF. A T-1908: o `mecanico` parou no teto de turnos sem relatório, e a etapa conferiu o diff e as provas dele; o `provas/pacote.py` deu códigos, hook e sobra iguais nos 18 cenários, a árvore muda só na peça nova e nos três consumidores com o teste da statusline, e a saída só nas contagens e nas linhas `defasada`/`falta` dessas peças; o `precos_vencidos` lê pela peça (`ler_precos`). A T-1921 decidiu subir o orçamento do corpo de agente para 10240, porque o `verificar-preambulo.sh` é peça e chega a quem já tem o `etapa.md` antigo, e encolher o `etapa.md` pedia arquivo fora do `escreve`. A T-1919: 102 rodadas com 3 ao mesmo tempo e 60 sob carga, verdes; a pista do relógio não vale, porque o teste não chama o `assumir.sh` (caso de montagem a registrar em `## Comunicados`). Portão `sh testar.sh` verde: 104 harnesses. `ci: sem run (ff7be2b)`.
- Etapa 5 em 11/12/2026, pela `etapa`: T-1914 (este commit) no `pleno`, sem subida. O `pleno` parou no teto de turnos sem relatório; a etapa conferiu o diff e refez as provas. O protótipo não aplicava mais (o `main` da T-1905 e a T-1812): reancorado à mão. O filtro das instâncias é um só (`copias.instancias_que_valem`), e o atualizar traz a que falta pela ação de cópia do instalar, numa peça nova, `instalador/borda/instancias.py`; o `instancias_runtime` e o `copiar_instancias` saíram do `settings.py`. Decidir: a linha `escolhas` omite o release desligado quando o sinal dele não vale, porque quem o desligou foi a instalação, não a pessoa, e ele volta à linha quando o sinal passa a valer (o caso e o mutante "release omitido pela decisao" no teste novo). O teste novo dá 23 falhas no código de antes, 0 depois, 0 em Python 3.8, e os 20 mutantes de ramo ficam vermelhos; o teste do pacote: 83 ok. Sem terminal (pipe que não fecha, 60 s) nada trava; com pty, o `--escolhas` abre o reconfigurar com o custo desmarcado, e ligá-lo ali grava só ele; o comando do recomendado muda só os opcionais no kit.json. O `provas/pacote.py --fixtures` partiu também da 1.6.0 e da 1.6.1 (tarballs do `npm pack` no checkout da tag, numa cópia do harness com a tupla de versões estendida, sem mudar o desenho): os 6 cenários de instalação nova iguais byte a byte (fora o nome aleatório da pasta temporária); nos atualizados, só as instâncias que faltavam (13 da 1.4.1, 1 da 1.5.1, nenhuma da 1.6.0 e da 1.6.1), as linhas `falta`/`voltou` delas e as contagens; a suíte instalada da trava e do plugin do OpenCode verde no DEPOIS. A rodada à mão num terminal de verdade fica para o dono. Portão `sh testar.sh` verde: 105 harnesses. `ci: sem run (6563269)`.
- Etapa 6 em 11/12/2026, pela `etapa`, parcial: T-1916 (0c50af0) no `mecanico`, T-1915 (este commit) no `pleno`, sem subida; a T-1920 (`pleno`) segue pendente, por erro de montagem: o contexto diz que o opcional desligado chega ao `verificar-entrega` como comando vazio, e o `verificar-documentacao` desligado chega com o comando padrão e sem o arquivo, então a regra vermelha do AC-1920 reprovaria esse projeto; o E3 (o `commit-msg` para sem o `spec-acompanha`, com o arquivo e o `atualizar --aplicar`) ficou feito na árvore, sem commit, e o E2 espera a correção da origem. A T-1916 reancorou o patch no `remocao.py`; o teste novo deu 5 falhas e exceção no código de antes, 20 ok depois, e os dois mutantes vermelhos; as suítes da trava-escrita (188) e da trava-frente (164) iguais antes e depois. A T-1915 decidiu que a lista à mão sai e o roteiro manda ler as linhas `falta`/`voltou` do atualizar; a conferência `PROMETIDO E INEXISTENTE` confere cada runtime e deixa o `explore` nativo (o padrão antigo, com a crase escapada, não casava com nada no GNU grep); o reconfigurar vem na forma npx da linha `escolhas`. O `provas/pacote.py --fixtures` (a cópia com a 1.6.0 e a 1.6.1), de 5e58f20 para as duas tarefas: códigos e hook iguais nos 30 cenários; a árvore muda só na `trava-escrita.py` e na `trava-frente.py`; a sobra de `settings.json` some nos 12 atualizados da 1.4.1 e da 1.5.1 (fica só o `.gitignore` vazio do perfil recomendado, da T-1917); `__pycache__` depois do remover: 30 projetos antes, nenhum depois (o harness não o vê na árvore, contado à parte); a suíte instalada da trava (611) e do plugin do OpenCode (329) verde no DEPOIS. Portão `sh testar.sh` verde, num clone com as duas tarefas (a árvore tinha o parcial da T-1920): 106 harnesses. `ci: sem run (5e58f20)`.
- Etapa 7 em 11/12/2026, pela `etapa`, as três tarefas no `pleno`, sem subida: T-1909 (b433ed5), T-1911 (527d050) e T-1913 (este commit). A T-1909: o `resumir` virou o `calcular_resumo`, que devolve o `ResumoDoMedidor` (um dataclass; `metricas` é o dict da linha de base, `None` quando vazio), e o `imprimir_resumo` (o `meta_delegacao` só na impressão), com o `resumir` de mesma assinatura e retorno; a caracterização (5 casos, saída e retorno, `meta_delegacao` verdadeiro e falso) verde antes e depois, também em Python 3.8; três mutantes vermelhos (um campo do cálculo, o pico, a ordem do bloco SKILLS); o da mediana sobrevive, porque a fixture tem contextos pequenos. A T-1911: o `main` do instalar virou leitura, conferência, abertura da saída, perguntas e plano, e simular ou executar, em funções por fase; 17 casos novos no `tests/instalar-cli.test.py`, verdes antes e depois, e o mutante que ignora cada uma das cinco flags do plano deixa o caso dela vermelho. A T-1913: cinco funções, não seis, porque o `copiar_instancias` saiu do `settings.py` na T-1914 (reancorado pela D3), e o `instancias.py` só detecta; cada uma virou `detectar_*` e `aplicar_*`, e a de hoje compõe as duas com a mesma assinatura; o teste novo (projetos das tags v1.4.1, v1.5.1 e v1.6.0 e um novo, mais dois provocados; sha256 da árvore com o `.git`; uns 19 s; sem a tag, falha, e o CI tem fetch-depth 0) verde antes e depois, e cinco mutantes, um por função, vermelhos; o diagnóstico e o `--aplicar` de antes e de depois deram saída, código e árvore iguais em 6 projetos. O `provas/pacote.py --fixtures` (a cópia com a 1.6.0 e a 1.6.1), de 73677f9 para as três tarefas: códigos e hook iguais nos 30 cenários; os 10 só do OpenCode iguais byte a byte; nos 20 com o Claude, a árvore muda só no `.claude/medir-consumo.py` e no `.claude/medir-consumo.test.py`, e a saída só no nome da pasta temporária, na linha `defasada` do teste do medidor e nas contagens. Portão `sh testar.sh` verde, num clone com as três tarefas (a árvore tinha o parcial da T-1920): 107 harnesses. `ci: sem run (73677f9)`.
- Etapa 8 em 11/12/2026, pela `etapa`: T-1910 (920e7a6) no `mecanico`, T-1912 (a1a1233) e T-1917 (este commit) no `pleno`, sem subida. A T-1910: o hook chama o `calcular_resumo` e lê o `ResumoDoMedidor.metricas`, sem o `redirect_stdout`; declara os nomes, os campos e as chaves que usa do medidor (`NOMES_DO_MEDIDOR`, `CAMPOS_DO_RESUMO`, `CHAVES_DA_METRICA`), e o teste do contrato confere cada um; o aviso, em quatro cenários (sem tabela, análise de 8 dias, piora de custo, calado), saiu igual antes e depois, testado numa cópia antes do hook vivo; os mutantes sem o `calcular_resumo` e sem o campo `metricas` ficam vermelhos. A T-1912 decidiu levar 23 funções e 3 constantes ao `instalador/tela/instalacao.py`, com o kit e os modelos resolvidos por parâmetro, para a tela não importar o `instalar.py`; ficam no `instalar.py` as que executam, leem disco, git ou stdin e perguntam (o `imprimir_execucao` chama o motor; o `dica_pendencias` é reexportado); o `instalar.py` passa de 1197 para 738 linhas. A caracterização nova (`tests/instalar-saida.test.py`: mínimo, recomendado, `--simular` e falha numa ação, em pipe e em pty) verde antes e depois, byte a byte; dois mutantes de texto vermelhos; o do ramo "nada foi aplicado antes da falha" sobrevive, porque nenhum caso o percorre. A T-1917: a `docs/` ficava porque o pai da pasta do manifesto nunca era candidato a pasta vazia; o `.gitignore`, porque só as linhas saíam. Agora a pai entra quando a pasta do kit existe e sai só vazia, e o `.gitignore` sai quando, tiradas as linhas do kit, fica vazio e o git não o rastreia (o rastreado, o com texto do projeto, o vazio sem linha do kit e o sem repositório ficam). Os dois casos que mudam ficaram vermelhos antes; 33 ok depois; o mutante que apaga o rastreado fica vermelho. O `provas/pacote.py --fixtures` (a cópia com a 1.6.0 e a 1.6.1), de 8cbd8e0 para as três tarefas: códigos e hook iguais nos 30 cenários; a árvore muda só no `.claude/hooks/aviso-consumo.py` e no `.claude/hooks/aviso-consumo.test.py` (os 20 com o Claude); a sobra do `.gitignore` some nos 15 do perfil recomendado; a saída muda só no nome da pasta temporária, nas linhas `defasada` das duas peças e nas contagens; a suíte instalada da trava (611 e 868) e do plugin do OpenCode (329 e 586) verde no DEPOIS. Portão `sh testar.sh` verde, num clone com as três tarefas (a árvore tinha o parcial da T-1920): 108 harnesses. `ci: sem run (8cbd8e0)`.
- Etapa 6, retomada em 13/12/2026, pela `etapa`: T-1920 (este commit) no `pleno`, sem subida, com a origem corrigida pela decisão do dono de 11/12/2026, opção (a). A execução anterior parou no limite de uso; a etapa conferiu o diff e refez as provas. Sem o arquivo do inventário ou do preâmbulo, `FALHA` com o arquivo e o comando; sem o da documentação, a linha `PULADO`, também com a entrega vermelha; o comando vazio segue pulado. Decidir: o commit sem o `spec-acompanha` para, com o arquivo e o comando, porque passar com aviso tiraria a cobrança. Os casos novos dão 14 falhas com o portão de antes e 3 com o `commit-msg` de antes; depois, 239 e 109 ok; os oito mutantes (seis do portão, dois do `commit-msg`) ficam vermelhos. O `provas/pacote.py --fixtures` (a cópia com a 1.6.0 e a 1.6.1), de a1ebe02 para a tarefa: códigos, hook e sobra iguais nos 30 cenários; a árvore muda só no `commit-msg`, no `versionamento.test.sh` e no `verificar-entrega.test.sh`, e a saída só nas linhas `defasada` deles e nas contagens; a suíte instalada da trava (611 e 868) e do plugin do OpenCode (329 e 586) verde no DEPOIS. O `verificar-entrega.sh` é instância de opcional: o projeto que já o preencheu fica com o dele, e o teste novo dá 14 falhas ali até o porte à mão; o CHANGELOG diz isso, e a linha do porte no Passo 4 do `ATUALIZAR.md`, fora do `escreve`, fica para a sessão.
- Etapa 4, retomada em 13/12/2026, pela `etapa`: T-1919 (este commit) no `pleno`, sem subida, pela decisão do dono em 11/12/2026, opção (b), o diagnóstico mínimo; a pista do relógio do `assumir.sh` não vale (o teste não chama o `assumir.sh`), e ele saiu do `escreve`. O teste imprime `frentes-cenario: começando` antes da montagem, e um trap por sinal diz `FALHA frentes-cenario: morto pelo sinal <nome>`. Decidir: sai com 128 mais o sinal, que o `testar.sh` já nomeia, e o caso roda uma cópia que manda o sinal a si mesma logo depois dos traps, sem corrida; a cópia sai 97 se o trap não a matar, e por isso não há recursão. O sinal ignorado na entrada (INT em segundo plano, HUP com `nohup`) não se captura: o caso dele fica de fora, com uma linha que diz. ANTES, 9 falhas; DEPOIS, 145 ok; o trap antigo dá 6 falhas e a linha de progresso tirada, 3; 21 rodadas com 3 ao mesmo tempo verdes (em segundo plano, sem o caso do INT).
- Etapa 6, complemento em 13/12/2026, pela `etapa`: T-1920, a linha do porte no Passo 4 do `ATUALIZAR.md` (este commit), no `mecanico`, com a prova pela `etapa`. Decisão do dono, entre 11 e 13/12/2026: a linha entra nesta fase, no escopo da T-1920. Desvio: o `ATUALIZAR.md` não ficou no `escreve` dela, porque o `verificar-plano.sh` recusa (a T-1915 também o escreve, sem dependência entre as duas), e a edição do campo foi desfeita. Prova pelo pacote do npm, com a instalação da 1.6.1 (`--recomendado`), o portão do modelo dela preenchido e o `atualizar --aplicar` do pacote novo: antes do porte, `grep -c obrigatorio` dá 0 e o `verificar-entrega.test.sh` novo, 225 ok e 14 falhas; seguida a linha, 4, e 239 ok e zero falhas, com as variáveis do projeto iguais. O portão do projeto simulado não chegou a verde, porque o inventário dele não foi preenchido. Verdes também os testes que citam o `ATUALIZAR.md`, com o `empacotamento`, o `publicacao` e o `atualizacao-pacote`.
- Retomada de 13/12/2026, parte A, pela `etapa`, sem subida. A T-1920 passou a depender da T-1915 e a ter o `ATUALIZAR.md` no `escreve` (ac07aca), por exceção autorizada à regra de não editar os dois campos: o validador aceita, e o desvio do complemento acima deixa de valer. No `mecanico`: T-1907 (05b9589), os dois SC1007 do `comum.test.sh` com `CDPATH=''`, de mesma semântica em `sh` e `bash`, 42 casos verdes antes e depois; sem o shellcheck na máquina, quem confirma é o CI. T-1912 (cd349dd), o caso `falha-sem-feito`: instala, e só na segunda rodada o atualizar para, com zero ações aplicadas; os gabaritos antigos não mudaram, e o mutante que desfaz o ramo "nada foi aplicado antes da falha", que sobrevivia ao teste antigo, fica vermelho só no caso novo. T-1909 (67bce30), doze contextos fora de ordem, com média, mediana, vizinhos, p90 e pico distintos: o mutante do vizinho de baixo, que sobrevivia ao teste antigo, fica vermelho só no caso novo; os do vizinho de cima, da média no lugar da mediana e do p90, vermelhos também. Os dois testes verdes em Python 3.8. Portão `sh testar.sh` verde na árvore real, em 67bce30: 108 harnesses. `ci: sem run (67bce30)`, sem push.
- Retomada de 13/12/2026, parte B, o fecho de documentação, pela `etapa`, sem worker e sem subida; arquivos fora do `escreve` das tarefas, por exceção autorizada. O `docs/DOCUMENTACAO.md` (a60f1df): o `depois:` como o validador o lê, a seção NÃO CONFERIDO, a `tabela_precos.py`, o `instancias.py` e o `instalacao.py`, o orçamento de 10240 do corpo de agente, e o `sh testar.sh -v` com a linha `FALHA`. O `pecas/spec/SKILL.md` (ecd70fc): "Executar uma etapa" diz que o validador mora em `spec/_fontes` no projeto e em `pecas/scripts` no kit. Neste arquivo, a linha `pode sair` e os destinos da tabela NÃO CONFERIDO, sem tirar item. A prova que faltava no relato das etapas 1 e 2, refeita num clone: o `tests/backup.test.sh` dá 3 falhas com o `backup.sh` de antes da T-1901 e 0 depois, e o mutante que tira as aspas da pasta do projeto, 3; o `tests/testar-saida.test.sh` dá 6 falhas com o `testar.sh` de antes da T-1903, 5 com o de antes da T-1904 e 0 depois, e os mutantes do verde sempre impresso, da saída vazia calada e do sinal sem o menos 128 dão 5, 2 e 1. `ci: sem run (ecd70fc)`, sem push. O portão roda depois deste commit, e o resultado vai no retorno da etapa.
- Fechamento em 13/12/2026, pela sessão principal, com o `mecanico`. O CI do push em a1ebe02 caiu pelos dois SC1007 (corrigidos em 05b9589) e porque o macOS não achou máquina; em d66e2cb, os dois Linux verdes e o macOS cortado no teto de 60 min, duas vezes. A causa estava no teste, não no instalador: o `cli_pty` do `tests/instalar-cli.test.py` (T-1911) lia o terminal simulado até dar erro, e no macOS o terminal fechado devolve leitura vazia, um laço sem fim. O mesmo `cli_pty` e o `rodar_pty` do `tests/instalar-saida.test.py` (T-1912) matavam o processo que já tinha fechado o terminal e ainda não tinha saído, e isso deixou um portão local vermelho (1 de 83 provas). Corrigidos em 7f3c218, com três casos novos; os defeitos foram reproduzidos antes, e desfazer cada correção deixa o teste vermelho ou preso. O log do job cortado não dizia onde parou, porque a T-1903 cala o verde: o `testar.yml` passou a rodar `sh testar.sh -v` (494ffd8), com caso no `tests/publicacao.test.sh`; o `publicar.yml` segue sem. Portão `sh testar.sh` verde em 7f3c218: 108 harnesses. `ci: verde (7f3c218)`, com o macOS em 40 min.
