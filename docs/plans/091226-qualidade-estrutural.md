# Qualidade estrutural: a instância que o atualizar não traz, a sobra do remover e uma fonte só por regra

> 09/12/2026 · kit `prumo` · arquivo vivo · status: proposto · devs: 1 ·
> Nasce da auditoria estrutural pedida pelo dono em 09/12/2026, pela lista de revisão dele (8 dimensões, regras de ouro e restrições). Os achados passaram por 3 juízes; as propostas rodaram em clones, pelo pacote do npm (instalar, atualizar a partir da 1.4.1 e da 1.5.1 publicadas, remover), com o portão inteiro e mutação (ver `## Prova prática`). Falta a aprovação do dono.
> Linha de base: `sh testar.sh` em 5999cbd, 88 harnesses: 86 verdes, o `codificacao` vermelho pelas provas do 091226 (achado C1, a corrigir fora deste plano, antes do push) e o `frentes-cenario` intermitente sob carga (achado C2).

pode sair: não — plano proposto; espera o fim do 091226 e a aprovação do dono.

## Contexto

Quem atualiza a partir de uma versão publicada não recebe os arquivos que o kit ganhou depois da instalação: de 1.4.1, faltam nove, entre eles quatro agentes e três catálogos que as peças atualizadas citam, e o diagnóstico seguinte diz que está tudo em dia. O remover deixa o `.claude/settings.json` de quem atualizou e o `__pycache__` dos hooks. Regras e leituras estão copiadas em três a cinco lugares, e as funções da lista do dono (o `main` do atualizar e do instalar, o resumo do medidor e o padrão `aplicar`) misturam responsabilidades.

O resto está saudável: nenhum código morto, nenhum problema de portabilidade, os agentes saem de uma fonte só com teste, e as camadas do instalador têm teste de arquitetura.

Método: levantamentos (modelo leve), medição ANTES pelo pacote (18 cenários), 3 juízes (modelo médio, o autor no forte) que receberam só as alegações e as fontes, 7 protótipos em clones (DEPOIS pelo pacote, portão inteiro e mutação) e o shellcheck 0.11.0 numa pasta temporária, liberado pelo dono, fora do kit.

Este plano reúne os achados julgados, as decisões e as tarefas. Nada dele foi feito na árvore do kit; os protótipos estão nas provas.

## Fora de escopo

- O que o 091226 cobre (doc e índice, regras sem caso, faixas, orçamento dos executores, gravador atômico, duplicatas do instalar e do remover, fable, linha SKILLS, travas do safety-net e avisos) não se repete aqui. As tarefas que escrevem arquivos que o 091226 muda dizem isso no contexto (D3).
- Código de saída: só documentado (QF-004 do 091226). O `trailer.sh` vai à QF-005, para a versão maior.
- O `safety-net.sh` não muda neste plano: a extração do Python embutido e o leitor único de linha de shell vão à QF-006.
- Funções longas fora da lista do dono (`respostas.resolver` 274 linhas, `remocao.planejar` 269, `trava-escrita.destinos_python` 199, `medir_claude` 181, `regra.varrer` 133, `git._ignorar` 101): dívida registrada (B1), sem tarefa.
- A saída do `verificar-plano.sh` que repete os avisos já triados (C5): medida, sem desenho provado; mudar essa saída mexe com quem a lê (frentes, aviso-plano, trava-aprovacao).
- O `\>` dentro de `[` em `pecas/scripts/verificar-documentacao.sh:246` e `:267` (SC3012): fora do POSIX, aceito por dash, bash, ash e o sh do macOS; nota, sem tarefa.
- A causa da intermitência do `frentes-cenario` (C2): a T-1904 dá o diagnóstico; a causa fica para quando ele aparecer.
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

---

## Achados julgados

Cada achado: o id do juiz que o julgou (A, B e C; ver `provas/juizes.txt`), severidade, dimensão da lista do dono, arquivo:linha, o que é, a prova e a tarefa que o cobre.

Contagem: Alta 1, Média 7, Baixa 10; 1 refutado; nenhum Crítico. Por dimensão: 1 arquitetura 2 (B5, B6); 2 responsabilidade única 2 (B1, B8); 3 DRY 3 (B2, B3, B4); 4 clean code 1 (C3); 5 código morto 0; 6 consistência 5 (A1, A2, A4, A5, A6); 7 testes 3 (A3, C1, C2); 8 tokens 2 (C4, C5).

### Crítica

Nenhum.

### Alta

- **A1** · 6 · `instalador/copias.py:3` ("as instancias (copiadas uma vez e nunca atualizadas)") e `instalador/borda/settings.py:114-126` (`instancias_runtime` só traz a instância de sinal `runtime`) · quem atualiza não recebe a instância que o kit ganhou depois da instalação, e o diagnóstico seguinte sai 0. Prova (pacote e juiz A): de 1.4.1, faltam `.claude/agents/{condutor,etapa,juiz-forte,juiz-medio}.md`, `spec/_fontes/{erros-de-montagem,juiz,revisao-fechamento}.md` e `spec/_fontes/hooks/{frente-commit,frente-trailer}` (com OpenCode, também os quatro de `.opencode/agents/`); de 1.5.1, `spec/_fontes/erros-de-montagem.md`. Peças que o atualizar troca citam esses arquivos. O Passo 4 do `ATUALIZAR.md`, que a IA roda, lista três das nove (etapa, juiz-forte e juiz-medio); as outras seis não chegam por nenhum caminho. Cobre: T-1914.

### Média

- **A2** · 6 · `ATUALIZAR.md:90-160` · a lista à mão das instâncias que podem faltar cobre 18 das 34; das 16 de fora, as seis de A1 que não chegam e o `.opencode/agents/condutor.md`; e a linha 90 diz que as cópias que faltam "o `atualizar.py` já mostrou", o que não vale para instância. A lista é guardada por teste (`tests/etapa.test.py:366-380` e `tests/juiz-regra.test.py:254-272` exigem nela os agentes etapa e juiz). Prova: contagem do juiz A. Cobre: T-1915.
- **A3** · 7 · `tests/atualizacao-pacote.test.sh:137-155` · o teste do pacote compara só a lista `pecas` do manifesto e pula o arquivo que falta: A1 passa sem ser pego. Prova: juiz A (`git grep instancia` no teste não acha nada). Cobre: T-1914.
- **A4** · 6 · `instalador/remocao.py:94-362` (`planejar`) · o remover deixa o `.claude/settings.json` de projeto instalado pela 1.4.1 ou pela 1.5.1 e atualizado ("editado ... apague à mão o resto"), sem edição do projeto; instalado direto, o arquivo sai inteiro. Prova: pacote, 12 cenários (juiz A). Cobre: T-1916.
- **B1** · 2 · `atualizar.py:182-453` (`main`, 272 linhas), `pecas/claude/medir-consumo.py:910-1115` (`resumir`, 206: calcula e imprime) e `instalar.py:932-1058` (`main`, 127; das 50 funções do arquivo, 29 montam ou imprimem texto) · funções com mais de uma razão para mudar, as da lista do dono. Prova: AST (juiz B) e levantamento do `instalar.py`. Cobre: T-1905, T-1909, T-1911 e T-1912; as outras seis acima de 100 linhas ficam como dívida (`## Fora de escopo`).
- **B5** · 1 e 3 · `pecas/claude/hooks/safety-net.sh:84-682` e `:704-1077` · dois programas Python (perto de 970 linhas) em variáveis de shell, rodados por `python3 -c` (688 e 1082), sem teste de unidade nem análise de Python; e três leitores de linha de shell no kit (o `shlex` dos dois programas, em 234 e 797, e o tokenizador de `pecas/claude/hooks/prumo_frente/regra.py:310`). Prova: juiz B. Cobre: QF-006, sem tarefa (D8).
- **C1** · 7 · `docs/plans/091226-auditoria-arquitetural/provas/` (`agentes-medicao.py:64` e `:83`, `instalador.py:55` e `:353`, `travas.py:151` e `:167`) · seis `open()` de texto sem encoding deixam o `tests/codificacao.test.py` vermelho em 5999cbd; os commits ainda não estão no origin (Alta se subirem assim: o CI barra). Prova: juiz C. Cobre: fora deste plano, antes do push.
- **C2** · 7 · `testar.sh:45-47` · a falha do harness mostra as linhas com FALHA, falhou ou Traceback e as 15 últimas linhas, mas não o código de saída: o `frentes-cenario` falhou na rodada inteira com a saída vazia, e passa sozinho (133 ok em 11 s); o bloco não diz se o harness saiu com erro ou morreu por sinal. Prova: juiz C. Cobre: T-1904 (o diagnóstico; a causa fica em aberto).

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
- **Então** os três consumidores leem pela peça; instalar, atualizar a partir da 1.4.1 e da 1.5.1 e remover dão os códigos e a sobra de hoje, com a peça nova a mais; e a peça sai quando os dois opcionais estão desligados

Verificação:
1. `python3 tests/precos.test.py`
2. `python3 tests/manifesto.test.py`

### US-008 — Quem atualiza recebe o que a instalação nova traz

Como `quem usa o kit`, quero que o atualizar me entregue os arquivos que o kit ganhou desde a minha versão, para que as peças novas não citem agente ou catálogo que não existe no meu projeto.

#### AC-1914 — O atualizar traz a instância que o kit ganhou

- **Dado** que um projeto instalado pela 1.4.1 e atualizado fica sem nove arquivos que a instalação nova traz, com o diagnóstico em 0, e que o teste do pacote não confere instância
- **Quando** o atualizar diagnostica e aplica, no desenho que a QF-002 escolher
- **Então** o diagnóstico diz cada instância que o desenho manda trazer e falta; nos desenhos (a) e (b), o `--aplicar` copia a sem lacuna, e no (c) só a lista; a com lacuna é listada para a IA copiar e preencher; e o teste do pacote compara as instâncias da instalação nova com as do projeto atualizado, pelo desenho escolhido

Verificação:
1. `python3 tests/atualizar-instancias.test.py`
2. `sh tests/atualizacao-pacote.test.sh`

#### AC-1915 — O ATUALIZAR.md manda ler a saída do atualizar

- **Dado** que `ATUALIZAR.md:90-160` lista à mão 18 das 34 instâncias e diz que o `atualizar.py` "já mostrou" as cópias que faltam
- **Quando** o Passo 4 deixa de depender de uma lista incompleta, no desenho que a tarefa escolher (a lista sai e o roteiro manda ler a saída do atualizar da T-1914, ou fica completa e conferida contra o `maquina.json`)
- **Então** nenhuma instância do manifesto fica sem quem a traga, a frase "já mostrou" diz a verdade, e os testes que guardavam a lista conferem o desenho novo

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

#### AC-1913 — O diagnóstico detecta sem gravar, e o --aplicar grava

- **Dado** que seis funções (`settings.py:63`, `:129`, `:146` e `:217`, `projeto.py:40`, `migracao.py:78`) detectam e gravam conforme o booleano `aplicar`
- **Quando** cada uma vira a detecção (devolve o que mudaria) e a aplicação (grava)
- **Então** o diagnóstico não muda nenhum byte do projeto (teste novo, verde antes e depois), o `--aplicar` dá a mesma árvore e a mesma saída, e o pacote dá os 18 cenários iguais

Verificação:
1. `python3 tests/atualizar-sem-escrita.test.py`
2. `python3 tests/atualizar.test.py`

---

## Notas técnicas

- **Ids.** `sh pecas/scripts/verificar-plano.sh --ids docs/plans` diz que o plano novo começa em T-1900 (maior em uso: T-1823). Cada AC leva o número da sua tarefa. As histórias seguem de US-006 e as suposições de ASM-1900 (o 091226 vai até US-005 e ASM-1803). As QF são deste arquivo, de QF-001.
- **Ordem.** Os 8 níveis do grafo seguem a D1: nível 1 e 2, o portão, o CI, o validador e o `main` do atualizar; 3 e 4, as fontes únicas de frentes e de preços; 5 e 6, as correções provadas que mudam o que o usuário recebe, uma por nível; 7 e 8, as refatorações a provar e a correção a provar. A ordem entra no grafo como dependência, com `motivo_depende` onde não há arquivo em comum.
- **Executor.** `mecanico` onde a prova já fixou o desenho (o patch está nas provas); `pleno` onde resta decisão local (T-1909, T-1911, T-1912, T-1913, T-1914, T-1915 e T-1917), com a linha `decidir`.
- **Mudanças de comportamento (CHANGELOG).** T-1907 e T-1908 (a tabela de preços com defeito vira tabela vazia); T-1914 (o atualizar traz instância e sai 1 enquanto falta a de lacuna); T-1916 e T-1917 (o remover apaga o que só o kit deixou). T-1903 e T-1904 mudam só a saída do portão do kit.
- **Instância não se troca.** A correção do `backup.sh` (T-1901) chega a quem instala depois; quem já tem o `spec/_fontes/backup.sh` fica com o dele, porque a instância é do projeto. A T-1914 traz só a que falta.
- **Custo de prova.** O `provas/pacote.py` leva 142 a 143 s sem as suítes instaladas e 607 a 683 s com elas (`--fixtures`); o shellcheck, 13 a 14 s, só no CI.
- **Nomes novos.** `manutencao/verificar-shellcheck.py`, `manutencao/shellcheck.base`, `pecas/claude/tabela_precos.py`, `pecas/scripts/frentes/comum.sh`, `instalador/tela/instalacao.py` e os testes novos (`tests/verificar-shellcheck.test.py`, `tests/backup.test.sh`, `tests/testar-saida.test.sh`, `tests/precos.test.py`, `pecas/scripts/frentes/comum.test.sh`, `tests/atualizar-instancias.test.py`, `tests/remocao-sobras.test.py`, `tests/atualizar-sem-escrita.test.py`) são propostas (ASM-1901).
- **Mutação.** Cada teste novo fica vermelho no código de antes ou num mutante; o de caracterização passa antes e depois, e fica vermelho num mutante.
- **Avisos escreve-sem-o-teste (razão por grupo, no lugar de uma linha por tarefa).** O validador aponta, em 13 tarefas, testes que citam um arquivo do escreve sem estar nele. Com protótipo e portão inteiro no clone (T-1905, T-1908, T-1914 e T-1916), esses testes ficaram verdes com o escreve da tarefa. As refatorações (T-1902, T-1911, T-1912 e T-1913) não mudam comportamento (D2), e a T-1913 mantém as funções de hoje com a mesma assinatura. T-1903 e T-1904: os testes citados chamam o `testar.sh` pelo nome ou pelo código de saída (`pecas/claude/hooks/safety-net.test.sh:514-516`, `tests/publicacao.test.sh:140-141`), e só o CI o roda, pelo código de saída; ninguém lê as linhas `ok`. T-1900 e T-1901 (diretiva de comentário, aspas e checagem do `cd`): os testes citados chamam o arquivo pelo nome. T-1915: os testes que guardam a lista entram no escreve; os outros que citam o `ATUALIZAR.md` conferem trechos que ficam. Em todas, o portão inteiro no fim da etapa confere.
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
| QF-001 | Aprovar este plano, com as etapas e a ordem da D1 | aberta | |
| QF-002 | Instâncias no atualizar (T-1914): (a) trazer toda instância que falta, como o protótipo (a apagada de propósito volta, e a de lacuna que o projeto não quer, como `.mcp.json`, `opencode.json` ou `settings.local.json`, segura a saída 1); (b) trazer só a que o kit ganhou depois da versão gravada no kit.json do projeto, com o campo `desde` na instância (não conferido); (c) só listar, sem copiar. Recomendado: (b) | aberta | |
| QF-003 | O remover passa a apagar o que só o kit deixou: o `settings.json` antigo sem edição do projeto e o `__pycache__` das pastas do kit (T-1916), e o `.gitignore` vazio que o git não rastreia e a pasta vazia que o kit criou (T-1917)? Mudança de comportamento. Recomendado: sim | aberta | |
| QF-004 | A versão do shellcheck no CI (T-1900): a do runner ubuntu-24.04, que muda com a imagem, ou a 0.11.0 fixada (binário da release com sha256 conferido no workflow)? A linha de base foi gravada com a 0.11.0, e outra versão dá aviso diferente sem mudança de código. Recomendado: fixar | aberta | |
| QF-005 | `pecas/scripts/frentes/trailer.sh:44` sai 1 na guarda de subcomando; os outros oito scripts de frentes saem 2. Alinhar em 2 na próxima versão maior? Recomendado: sim, só na versão maior | aberta | |
| QF-006 | Extrair os dois programas Python do `safety-net.sh` (perto de 970 linhas) para arquivos `.py`, com um leitor de linha de shell só (B5)? Recomendado: não neste plano; num plano próprio, depois que o 091226 fechar as T-1816 a T-1821 e o diferencial virar teste do kit, com o diferencial igual e juiz | aberta | |

---

## Grafo de execução

```plano
limite: 3
devs: 1
depois: 091226-auditoria-arquitetural
justificativa: 18 tarefas em 8 níveis, do menor risco ao maior (D1); os níveis 1, 2, 7 e 8 têm 3 tarefas, o limite; o gargalo é a prova do pacote ao fim de cada nível que muda o que o usuário recebe, não o número de agentes
parada: a T-1900 espera a QF-004, a T-1914 a QF-002, e a T-1916 e a T-1917 a QF-003; a tarefa que muda o que o usuário recebe termina com o provas/pacote.py sem diferença fora da esperada; o fecho, com a tag, só depois do CI nas três rodadas conferido pelo gh

### T-1900 — O shellcheck no CI barra só o aviso novo [pendente]
- refs: AC-1900
- depende: -
- escreve: pecas/hooks/pre-commit, pecas/hooks/spec-acompanha, manutencao/avaliacao/sintetico/comum.sh, manutencao/verificar-shellcheck.py, manutencao/shellcheck.base, tests/verificar-shellcheck.test.py, .github/workflows/testar.yml
- possui: -
- le: -
- contexto: provas/shellcheck.txt (dialetos, linha de base, mutantes e tempo); o protótipo é provas/verificar-shellcheck.py, provas/shellcheck.base e provas/shellcheck-diretivas.patch; os dois hooks abrem com sh e fazem `exec bash` na linha 9, e o comum.sh não tem shebang; o passo do CI fica só no ubuntu-24.04, como a trava de genérico (.github/workflows/testar.yml:63-64); a versão segue a QF-004; o teste usa um shellcheck falso que imprime json1 (D4)
- prova: no teste, o aviso novo sai 1 com arquivo:linha e código, a linha que só anda e o aviso que some saem 0, e sem shellcheck sai 2; no CI, a base de hoje sai 0
- verifica: python3 tests/verificar-shellcheck.test.py && sh pecas/hooks/versionamento.test.sh
- executor: mecanico
- decidir: -

### T-1901 — Os três avisos reais do shellcheck corrigidos [pendente]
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

### T-1902 — trim e overlap uma vez só no verificar-plano [pendente]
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

### T-1903 — O portão verde numa linha [pendente]
- refs: AC-1903
- depende: -
- escreve: testar.sh, tests/testar-saida.test.sh
- possui: -
- le: -
- contexto: testar.sh:40 (a linha ok por harness); provas/testar-compacto.patch; o 091226 muda o testar.sh na T-1806 (o portão de versão): reancorar (D3)
- prova: o teste novo roda uma cópia do testar.sh num repositório temporário com harnesses falsos, um verde e um vermelho: sem -v, a rodada verde imprime só o resumo e a vermelha mostra a falha como hoje; com -v, a saída é a de hoje
- verifica: sh tests/testar-saida.test.sh
- executor: mecanico
- decidir: -

### T-1904 — A falha do portão diz o código de saída [pendente]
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

### T-1905 — O main do atualizar em funções por fase [pendente]
- refs: AC-1905
- depende: T-1902, T-1903
- motivo_depende: ordem D1: a refatoração do caminho do usuário depois das do validador e do portão (nível 2)
- escreve: atualizar.py, tests/atualizar-caracterizacao.test.py
- possui: -
- le: -
- contexto: atualizar.py:182-453; provas/srp-atualizar.patch (dez funções por fase e o caso do --escolhas); provas/pacote.py (os 18 cenários; `comparar` entre ANTES e DEPOIS); o 091226 muda o atualizar.py na T-1812 (a gravação do kit.json dentro do main): reancorar (D3)
- prova: o caso do --escolhas passa no código de antes e no de depois e fica vermelho num mutante; provas/pacote.py dá os 18 cenários iguais
- verifica: python3 tests/atualizar-caracterizacao.test.py && python3 tests/atualizar.test.py && python3 tests/atualizar-ajustes.test.py
- executor: mecanico
- decidir: -

### T-1906 — A branch de integração e o rel numa biblioteca só [pendente]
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

### T-1907 — A tabela de preços com defeito não derruba nenhum consumidor [pendente]
- refs: AC-1907
- depende: T-1905
- motivo_depende: ordem D1: a primeira mudança de comportamento depois das refatorações provadas (nível 3); vem antes da T-1908 para a fonte única nascer com as três leituras já iguais, sem lógica no diff da refatoração
- escreve: pecas/claude/hooks/aviso-contexto.py, pecas/claude/medir-consumo.py, tests/precos.test.py
- possui: -
- le: -
- contexto: pecas/claude/hooks/aviso-contexto.py:43-56 e pecas/claude/medir-consumo.py:67-80 pegam uma tupla de exceções; pecas/claude/statusline.py:37-47 pega Exception; o medidor avisa no stderr (medir-consumo.py:78-80); o 091226 muda o aviso-contexto.py (T-1814, T-1822) e o medir-consumo.py (T-1815): reancorar (D3)
- prova: com a gravação de 400 dígitos e com o JSON aninhado fundo, os três leem tabela vazia (vermelho antes no aviso-contexto e no medidor); com a tabela boa, os preços são os de hoje
- verifica: python3 tests/precos.test.py && python3 pecas/claude/medir-consumo.test.py
- executor: mecanico
- decidir: -

### T-1908 — Uma leitura só do precos.json, a tabela_precos.py [pendente]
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

### T-1914 — O atualizar traz a instância que o kit ganhou [pendente]
- refs: AC-1914
- depende: T-1905, T-1908
- escreve: atualizar.py, instalador/borda/settings.py, instalador/copias.py, maquina.json, tests/atualizar-instancias.test.py, tests/atualizar.test.py, tests/atualizar-caracterizacao.test.py, tests/atualizacao-pacote.test.sh
- possui: -
- le: -
- contexto: provas/instancias.patch e provas/correcoes.txt (o protótipo traz toda instância que falta; os dois riscos medidos); o desenho segue a QF-002; instalador/copias.py:3 e instalador/borda/settings.py:114-126; tests/atualizacao-pacote.test.sh:137-155 (a comparação só das peças); o 091226 muda o atualizar.py e o settings.py (T-1812) e o maquina.json (T-1814): reancorar (D3)
- prova: o teste novo e o teste do pacote, que passa a comparar as instâncias, ficam vermelhos no código de antes; provas/pacote.py dá, em cada cenário, o que o desenho escolhido manda (no protótipo, desenho (a): de 1.4.1, o projeto ganha as cinco sem lacuna e lista as quatro com lacuna; de 1.5.1, ganha o erros-de-montagem); os cenários de instalação nova ficam iguais
- verifica: python3 tests/atualizar-instancias.test.py && python3 tests/atualizar.test.py && sh tests/atualizacao-pacote.test.sh
- executor: pleno
- decidir: código não lido: onde o atualizar lê a versão gravada no projeto, para o desenho que a QF-002 escolher, e o que a saída diz da instância de lacuna que falta
- justificativa_pleno: o teste novo, o teste do pacote e as fixtures do atualizar mudam com a mesma saída nova; separados, o vermelho de um teste não teria o código que o deixa verde

### T-1915 — O ATUALIZAR.md manda ler a saída do atualizar [pendente]
- refs: AC-1915
- depende: T-1914
- escreve: ATUALIZAR.md, tests/atualizar-instancias.test.py, tests/etapa.test.py, tests/juiz-regra.test.py
- possui: -
- le: -
- contexto: ATUALIZAR.md:90 (a frase "já mostrou") e a lista de 90 a 160; as conferências de conteúdo do roteiro (o bloco de escrita das fixtures, o -printf, o stat) ficam; tests/etapa.test.py:366-380 e tests/juiz-regra.test.py:254-272 exigem os agentes etapa e juiz na lista; a lista custa contexto a cada atualização, e a saída do atualizar a cobre depois da T-1914
- prova: o caso novo falha se uma instância do manifesto ficar sem quem a traga (nem a saída do atualizar, nem o roteiro); os testes de etapa e de juiz conferem o desenho escolhido
- verifica: python3 tests/atualizar-instancias.test.py && python3 tests/etapa.test.py && python3 tests/juiz-regra.test.py
- executor: pleno
- decidir: pergunta: a lista à mão sai e o roteiro manda ler a saída do atualizar | a lista fica completa, conferida contra o maquina.json

### T-1916 — O remover leva o settings.json só do kit e o __pycache__ [pendente]
- refs: AC-1916
- depende: T-1914
- motivo_depende: ordem D1: uma mudança de comportamento do usuário por nível, cada uma com a sua prova do pacote (nível 6)
- escreve: instalador/remocao.py, instalador/acoes.py, pecas/claude/hooks/trava-escrita.py, pecas/claude/hooks/trava-frente.py, tests/remocao-sobras.test.py
- possui: -
- le: -
- contexto: provas/remover-sobras.patch e provas/correcoes.txt (o settings.json é só do kit quando o resto, tirado o que é do kit, é o que a versão do kit no histórico deixa); instalador/remocao.py:86 e remover.py:76 (o __pycache__ pulado); a trava-escrita e a trava-frente só deixam de gravar bytecode: nenhuma regra de bloqueio muda; segue a QF-003; o 091226 muda o remocao.py (T-1813) e o acoes.py (T-1812): reancorar (D3)
- prova: o teste novo fica vermelho no código de antes, com os dois mutantes no próprio teste; provas/pacote.py: a sobra de settings.json some nos 12 cenários atualizados e nenhum __pycache__ sobra; as suítes da trava-escrita e da trava-frente dão o resultado de antes
- verifica: python3 tests/remocao-sobras.test.py && python3 tests/remocao.test.py && python3 pecas/claude/hooks/trava-escrita.test.py && python3 pecas/claude/hooks/prumo_frente/trava-frente.test.py
- executor: mecanico
- decidir: -

### T-1909 — O medidor calcula numa função e imprime noutra [pendente]
- refs: AC-1909
- depende: T-1908, T-1916
- motivo_depende: ordem D1: as refatorações a provar depois das correções provadas (nível 7)
- escreve: pecas/claude/medir-consumo.py, pecas/claude/medir-consumo.test.py
- possui: ResumoDoMedidor
- le: -
- contexto: pecas/claude/medir-consumo.py:910-1115 (resumir); os chamadores são o main do medidor e o pecas/claude/hooks/aviso-consumo.py:242, que pede meta_delegacao verdadeiro; o caso falso não tem teste; o 091226 muda o medidor na T-1815 (a linha SKILLS): reancorar (D3)
- prova: a caracterização entra antes (a saída do medidor sobre uma transcrição fixa, com meta_delegacao verdadeiro e falso) e passa antes e depois, byte a byte; o resumir segue com a mesma assinatura e o mesmo retorno
- verifica: python3 pecas/claude/medir-consumo.test.py
- executor: pleno
- decidir: código não lido: onde o cálculo e a impressão do resumir se separam sem mudar a ordem do que se imprime

### T-1911 — O main do instalar em funções por fase [pendente]
- refs: AC-1911
- depende: T-1916
- motivo_depende: ordem D1: as refatorações a provar depois das correções provadas (nível 7)
- escreve: instalar.py, tests/instalar-cli.test.py
- possui: -
- le: -
- contexto: instalar.py:932-1058 (main: argumentos, conferência, perguntas, plano e execução; flags reconfigurar, simular, sem_perguntas, recomendado e pelo_atualizar); o padrão é o da T-1905; provas/pacote.py; o 091226 muda o instalar.py (T-1813) e o tests/instalar-cli.test.py (T-1814): reancorar (D3)
- prova: cada flag do main tem caso antes da mudança, verde antes e depois; provas/pacote.py dá os 18 cenários iguais
- verifica: python3 tests/instalar.test.py && python3 tests/instalar-cli.test.py && sh tests/instalacao.test.sh
- executor: pleno
- decidir: código não lido: as fronteiras das fases do main do instalar, que mistura conferência, perguntas e execução com o modo simular

### T-1913 — O diagnóstico detecta sem gravar, e o --aplicar grava [pendente]
- refs: AC-1913
- depende: T-1914, T-1916
- motivo_depende: ordem D1: as refatorações a provar depois das correções provadas (nível 7)
- escreve: instalador/borda/settings.py, instalador/borda/projeto.py, instalador/borda/migracao.py, tests/atualizar-sem-escrita.test.py
- possui: -
- le: -
- contexto: instalador/borda/settings.py:63 (acertar_allows), :129 (copiar_instancias), :146 (trocar_orfaos) e :217 (ligar_hooks); instalador/borda/projeto.py:40 (atribuicao); instalador/borda/migracao.py:78 (migrar_features); cada uma ramifica no aplicar; a função de hoje fica, com a mesma assinatura, como a composição da detecção e da aplicação, então os chamadores, o tests/settings.test.py e o tests/projeto.test.py não mudam; a T-1914 muda o copiar_instancias; o 091226 muda os três arquivos (T-1812, T-1813): reancorar (D3)
- prova: o teste novo (o diagnóstico não muda nenhum byte de projetos da 1.4.1, da 1.5.1 e novos) entra antes e passa antes e depois; provas/pacote.py dá os 18 cenários iguais
- verifica: python3 tests/atualizar-sem-escrita.test.py && python3 tests/atualizar.test.py && python3 tests/atualizar-ajustes.test.py
- executor: pleno
- decidir: código não lido: o que cada uma das seis funções grava, para a detecção devolver a lista de mudanças sem gravar nada

### T-1910 — O aviso-consumo usa o medidor por um contrato escrito [pendente]
- refs: AC-1910
- depende: T-1909
- escreve: pecas/claude/hooks/aviso-consumo.py, pecas/claude/hooks/aviso-consumo.test.py
- possui: -
- le: ResumoDoMedidor
- contexto: pecas/claude/hooks/aviso-consumo.py:50-63 (o medidor por importlib) e :238-243 (BASELINE, medir_claude, resumir com a saída desviada, retrabalho); a função de cálculo vem da T-1909
- prova: o hook dá o mesmo aviso de hoje sobre a mesma transcrição; o teste do contrato fica vermelho num medidor sem um dos nomes que o hook usa
- verifica: python3 pecas/claude/hooks/aviso-consumo.test.py
- executor: mecanico
- decidir: -

### T-1912 — O texto da tela do instalar mora no instalador/tela [pendente]
- refs: AC-1912
- depende: T-1911
- escreve: instalar.py, instalador/tela/instalacao.py
- possui: -
- le: -
- contexto: das 50 funções do instalar.py, 29 montam ou imprimem texto; só duas são chamadas de fora, por teste (imprimir_execucao em tests/instalar-acoes.test.py e dica_pendencias em tests/instalar-pendencias.test.py); instalador/tela/__init__.py:1-3 (o que aparece no terminal mora na tela); as funções que também executam ficam no instalar.py, que importa as que saem; a regra de camadas é a do tests/arquitetura.test.py; o 091226 muda o instalar.py na T-1813: reancorar (D3)
- prova: provas/pacote.py dá os 18 cenários iguais; a regra de camadas e as suítes do instalar seguem verdes
- verifica: python3 tests/arquitetura.test.py && python3 tests/instalar-acoes.test.py && python3 tests/instalar-pendencias.test.py && python3 tests/instalar.test.py
- executor: pleno
- decidir: código não lido: quais funções de texto dependem do estado do instalar.py, e como saem sem import circular

### T-1917 — O remover não deixa .gitignore vazio nem docs/ vazia [pendente]
- refs: AC-1917
- depende: T-1916, T-1913
- motivo_depende: ordem D1: a correção a provar por último (nível 8)
- escreve: instalador/remocao.py, tests/remocao-sobras.test.py
- possui: -
- le: -
- contexto: provas/pacote.txt (A6: o .gitignore de 0 bytes e a docs/ vazia no perfil recomendado); instalador/remocao.py (planejar: as pastas vazias e as linhas do ignore); segue a QF-003; o 091226 muda o remocao.py na T-1813: reancorar (D3)
- prova: os casos novos ficam vermelhos antes: o .gitignore que o kit criou e o git não rastreia sai; o rastreado e o com texto do projeto ficam; a pasta vazia que o kit criou sai; provas/pacote.py: a sobra some no perfil recomendado
- verifica: python3 tests/remocao-sobras.test.py && python3 tests/remocao.test.py
- executor: pleno
- decidir: depuração: por que a pasta docs/ vazia fica depois do remover, e como saber que o .gitignore vazio é do kit sem apagar o do projeto
```

## Prova prática

Os harnesses, patches e relatos estão em `docs/plans/091226-qualidade-estrutural/provas/`. Cada proposta rodou contra o kit de 5999cbd (ANTES) e contra um clone com a mudança, commitada no clone (DEPOIS), em projetos simulados. As suítes rodaram com `GITHUB_ACTIONS=true` e `core.hooksPath .githooks` no clone; nos clones, o portão ficou verde fora o `codificacao` (C1) e o `frentes-cenario` intermitente (C2). Os arquivos passam no `verificar-generico` com a pasta em stage.

### Pelo pacote (`provas/pacote.py`, `provas/pacote.txt`)

`npm pack` do clone, e para cada runtime (claude, opencode e os dois) e perfil (mínimo e recomendado): instalação nova, e projetos da 1.4.1 e da 1.5.1 publicadas, atualizados pelo pacote novo, com o hook chamado como o `settings.json` manda e o remover no fim. ANTES: 18 cenários, os quatro achados A1, A4, A5 e A6; as suítes instaladas do safety-net passaram (443 e 322 casos). DEPOIS: o `main` do atualizar em fases dá os 18 iguais byte a byte (607 s); as fontes únicas de preços e de frentes mudam só os arquivos e contagens esperados; as instâncias e o remover mudam o que se esperava, marcado como mudança de comportamento.

### Refatorações (`provas/refatoracoes.txt`)

`srp-atualizar.patch`, `dry-precos.patch` (224 casos, 3 mutantes), `dry-frentes.patch` (42 casos e mutantes), `awk-comum.patch` (`provas/vp_diff.sh`: os planos e o `--ids` iguais byte a byte; a primeira tentativa, com a faixa errada, mudou as 59 saídas, e um mutante do overlap muda 18) e `testar-compacto.patch` (verde numa linha; `-v` igual ao de hoje).

### Correções (`provas/correcoes.txt`)

`instancias.patch` (25 falhas antes, 4 mutantes; de 1.4.1, cinco instâncias trazidas e quatro de lacuna listadas) e `remover-sobras.patch` (20 casos, 2 mutantes; a sobra de `settings.json` some nos 12 cenários atualizados). Os riscos do desenho das instâncias estão na QF-002.

### shellcheck (`provas/shellcheck.txt`)

Linha de base por dialeto, a conferência de cada warning, e o mecanismo: a base de hoje sai 0; um aviso novo sai 1; três linhas a mais no topo de um arquivo saem 0; um aviso corrigido sai 0 com nota; 13 a 14 s por rodada.

### Juízes, código morto e mensagens (`provas/juizes.txt`, `provas/morto.txt`)

Três juízes, 21 alegações: 20 confirmadas, 1 refutada (B7), nenhuma dispensada. Código morto, portabilidade, contexto permanente dos agentes e mensagens: sem achado fora da nota do `trailer.sh`.

### NÃO CONFERIDO

- macOS e Python 3.8 pelo caminho do pacote (a máquina de prova é Linux com Python 3.12; o CI tem os dois).
- Versões publicadas anteriores à 1.4.1.
- O desenho (b) da QF-002 (o campo `desde`): o protótipo traz toda instância que falta.
- As tarefas sem protótipo: T-1909, T-1910, T-1911, T-1912, T-1913 e T-1917; e os testes novos `tests/backup.test.sh`, `tests/testar-saida.test.sh` e `tests/atualizar-sem-escrita.test.py`.
- A causa da intermitência do `frentes-cenario`.
- O shellcheck no runner macos-15 e a versão do ubuntu-24.04 (sem rede nesta rodada); pela D4, o passo roda só no ubuntu-24.04.
- A suíte instalada do plugin do OpenCode no DEPOIS (rodada só no ANTES).

## Fecho

- `sh testar.sh` verde ao fim de cada etapa e no fim do plano.
- `provas/pacote.py` ao fim de cada nível que muda o que o usuário recebe, contra o ANTES gravado no começo do plano (depois do 091226): só as diferenças esperadas.
- O CI nas três rodadas (ubuntu-24.04 com Python 3.12, ubuntu-22.04 com Python 3.8, macos-15), com o passo do shellcheck verde no ubuntu-24.04, conferido pelo `gh` antes de qualquer tag.
- `CHANGELOG.md` com a entrada em "Não lançado", e as mudanças de comportamento marcadas.
- `python3 pecas/claude/medir-consumo.py` no fim, para a linha da medição do plano.

## Conferência

Painel: plano na fila (espera o 091226): só o validador; `plano ok: 091226-qualidade-estrutural.md: 18 tarefas, 8 etapas, etapa 1 com 3 (limite 3), caminho critico 8`. Na frente da fila, antes da aprovação, 1 juiz de direção (`pecas/spec/templates/juiz.md`).
Acima do painel: coerência e execução, pedida pelo dono para fechar esta auditoria.
coerência e execução · sonnet (autor no forte) · 0 BLOQUEIA, 2 CORRIGE, 5 NOTA
Aceitos: os dois CORRIGE (quatro contextos sem a reancoragem do 091226: T-1904, T-1908, T-1912 e T-1917; o AC-1914 e a prova da T-1914 davam o desenho (a) como decidido) e as cinco NOTA (as linhas do testar.sh, que também mostraram que o bloco de falha já traz as 15 últimas linhas e mudaram a T-1904; o tempo sem as suítes, agora em `provas/pacote.txt`; o teste da statusline na prova da T-1908; a precedência da T-1907 sobre a T-1908; a base do shellcheck conferida no CI).
Rebatidos: nenhum.
Ao dono: as QF-001 a QF-006.

## Comunicados

## Execução
