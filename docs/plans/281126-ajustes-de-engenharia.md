# Ajustes de engenharia: o que um sênior faria no kit, em ordem

> 28/11/2026 · kit `prumo` · status: pendente em 04/12/2026, o B3 (agentes de uma fonte, `manutencao/agentes` e `manutencao/gerar-agentes.py`) está feito; o C2 (`testar.sh --rapido`) não existe e o E1 é a T-610
> Relacionado: [organização do repositório](281126-organizacao-do-repositorio.md) (concluído, com desvios). Este plano parte do que a execução dela mostrou. Não repete o [Plano 2](191126-2-kit-generico-e-independente.md) nem o [Plano 3](191126-3-doc-para-qualquer-dev.md): aponta onde cada ajuste se encaixa.
> Pronto quando: cada ajuste tem a prova dele, e os indicadores da seção 6 estão no alvo.

## 1. O que a execução mostrou

Quatro problemas de engenharia, com evidência:

1. **A suíte não enxerga a árvore de trabalho.** Pelo menos quatro harnesses montam um clone do HEAD: `empacotamento`, `portas`, `instalacao` e a parte "camada" do `atualizar`. Na F4, eles só passaram depois do commit. Antes disso, quebravam por causa da cópia de trabalho, e não do código. Ou seja, uma mudança só é validada depois de commitada.
2. **Artefato gerado pode mentir.** O `historico/` (fora do git) ficou defasado depois de mudar as origens. O `testar.sh` não o regenera, e três harnesses falharam sem nenhum defeito no código.
3. **Uma checagem de `files` é mais fraca do que parece.** O `bin/prumo.test.mjs` pula toda origem com `/` (`if (peca.origem.includes("/")) continue`). A cobertura das pastas depende de uma lista `pastas` escrita à mão no próprio teste. Uma pasta nova de origem fica de fora, a menos que alguém a acrescente nessa lista.
4. **Caminho e profundidade estão acoplados à mão.** 22 arquivos citam `scripts/projeto` ou `scripts/kit`. Os verificadores acham a raiz por `dirname/../..`, então o mesmo código aponta para lugares diferentes conforme a pasta onde está: no projeto, `spec/_fontes/`; no kit, `scripts/projeto/`. Nenhum teste cobre essa diferença de significado.

Outros achados, que não são bug mas custam:

- **Duas fontes para o mesmo conteúdo:** os agentes de `claude/agents/` e `opencode/agents/` (diferem de 48 a 72 linhas), e a lista `files` do `package.json`, mantida à mão ao lado do `maquina.json`.
- **Suíte de cerca de 10 minutos, serial.** Cada mudança espera o ciclo inteiro.
- **Índice de planos:** 8 linhas "proposto" sem decisão, de 19 a 27/11. A grafia de "concluído" também está mista (`concluido` e `concluído`).
- **Decisões pendentes do dono** bloqueiam itens de limpeza (seção 2).

## 2. Decisões do dono (bloqueiam itens da seção 4)

| # | Pergunta | Recomendação de sênior |
|---|---|---|
| D1 | `claude/settings.local.json`: os três servidores são padrão do kit | Manter (opção A do relatório da organização). Registrar a premissa no `DOCUMENTACAO.md`. Separar "padrão do kit" de "perfil de máquina" fica para B4 |
| D2 | `backup.sh` vai ao pacote | Confirmar se alguém usa. Se não, sai do `files`, do `maquina.json` e da raiz |
| D3 | `LEIA-ME.md` na raiz, fora do pacote | Mover para `docs/`: é documento de mantenedor. Parte da história pessoal sai junto com o Plano 2 |
| D4 | Agentes duplicados | Uma fonte em `agents/`, com geração para cada runtime e teste de sincronia. Se a diferença for deliberada, documentar a regra e aceitar as duas cópias |
| D5 | Nome `hooks/` (vai ao projeto) ao lado de `.githooks/` (do kit) | Manter por enquanto. Renomear só num plano próprio, por causa das 80 referências |
| D6 | `docs/estudos/` fora do git | Escolher um lugar com cópia de segurança. Hoje o material existe só no disco |

## 3. Princípios

- Testar o que vai ser commitado, antes do commit.
- Artefato gerado é refeito pelo caminho que o consumidor usa, e não lido do que sobrou.
- Checagem que pula em silêncio é defeito. Toda guarda tem de conseguir falhar, e a prova é fazê-la falhar de propósito.
- Um caminho muda em um lugar só. Se mudar um caminho exige editar 20 arquivos, ele está no lugar errado.
- Antes de otimizar, medir.

## 4. Ajustes

Ordenados por valor e risco. Tamanho: S (até meio dia), M (um a dois dias), L (mais). São estimativas.

### P1. A suíte é confiável antes do commit

**A1. Testes sobre a árvore de trabalho, não sobre o HEAD.** (M)
- O que: uma função comum copia para um diretório temporário o que `git ls-files --cached --others --exclude-standard` lista. Os harnesses que clonam o HEAD passam a usar essa cópia.
- Por quê: problema 1.
- Pronto quando: (a) com uma mudança não commitada, a suíte exercita essa mudança; (b) um teste prova que mudar um arquivo sem commitar altera o resultado de um harness que depende dele.

**A2. `testar.sh` refaz o histórico antes de rodar.** (S)
- O que: o `testar.sh` roda `gerar-historico.py` no início, ou os harnesses que precisam dele geram o histórico em temporário.
- Por quê: problema 2.
- Pronto quando: alterar uma origem e rodar `sh testar.sh` passa sem gerar nada à mão.

**A3. A checagem de `files` compara a pasta de cada origem.** (S)
- O que: o teste de `bin/prumo.test.mjs` compara o primeiro componente de cada origem com `files`, com ou sem barra final, em vez de pular as origens com `/`. A lista `pastas` deixa de ser escrita à mão.
- Por quê: problema 3.
- Pronto quando: criar uma pasta nova com origem no `maquina.json` e não listá-la em `files` faz o teste falhar. A prova é fazer isso de verdade, não só com um caso sintético.

### P2. Uma fonte para cada coisa

**B1. A lista `files` sai do `maquina.json`.** (M, depende de A3)
- O que: `files` é gerado a partir das origens do `maquina.json`, mais uma lista curta de extras (`bin/`, `historico/`, `README.md`, `LICENSE`, `package.json`). Um gerador roda no `prepack` ou no `testar.sh`, com teste de igualdade.
- Por quê: problema "duas fontes". Na F4, quase todo o trabalho com `files` foi manual.
- Pronto quando: mudar uma origem no `maquina.json` atualiza `files` sem editar o `package.json`, e um teste pega qualquer divergência.

**B2. Verificadores recebem a raiz, não a deduzem da profundidade.** (M)
- O que: cada `verificar-*.sh` aceita a raiz por variável ou argumento, com padrão explícito. No projeto, o padrão continua valendo, e a instalação não muda. No kit, o `testar.sh` passa a raiz do kit de forma explícita.
- Por quê: problema 4. Hoje a raiz de um verificador muda com a pasta onde ele está, sem aviso.
- Pronto quando: um teste roda o verificador no layout do projeto (`spec/_fontes/`) e no do kit (`scripts/projeto/`), e prova que a raiz usada é a que foi passada.

**B3. Agentes de uma fonte só.** (M, se D4 for "uma fonte")
- O que: `agents/` vira a origem, com geração para `claude/agents/` e `opencode/agents/`, e um teste de sincronia no `testar.sh`.
- Pronto quando: editar a descrição de um agente num lugar só, e a suíte falha se alguma cópia gerada ficar velha.

**B4. Perfil de máquina fora do padrão do kit.** (M, se D1 for B)
- O que: servidores de MCP que dependem de uma máquina ou de um projeto (navegador na porta 9222, Laravel) entram por escolha na instalação, pela pergunta que o instalador já faz, e não no padrão.
- Pronto quando: um projeto novo não recebe servidor que não usa, e o padrão do kit não tem perfil de máquina.

### P3. Velocidade do ciclo

**C1. Medir antes de paralelizar.** (S)
- O que: registrar o tempo de cada harness no `testar.sh`. A estimativa de 10 minutos vem das esperas desta sessão, não de cronômetro.
- Pronto quando: existe a tabela de tempos por harness, com os cinco mais lentos.

**C2. Suíte rápida e suíte completa.** (M)
- O que: `sh testar.sh --rapido` roda os harnesses de unidade. A suíte completa (instalação, atualização, empacotamento, portas) roda no CI e antes de tag. Os independentes rodam em paralelo (`xargs -P`), depois de confirmar que não escrevem em lugar fixo, como `$HOME` ou `~/.claude`.
- Pronto quando: a rápida leva menos de dois minutos, e a completa dá o mesmo resultado de hoje: 44 harnesses verdes nas duas versões de Python.

### P4. Índice e documentação

**E1. Curar o índice de planos.** (S)
- O que: cada "proposto" de 19 a 27/11 recebe uma decisão em uma linha (aceito, adiado ou recusado), com o motivo. Padronizar a grafia de "concluído". Plano sem decisão há uma semana volta para discussão.
- Pronto quando: nenhuma linha do índice está como "proposto" sem data de decisão.

**E2. README curto, com a referência em `docs/DOCUMENTACAO.md`.** (M, depende do Plano 3)
- O que: o README vira porta de entrada: o que é, instalar, atualizar, remover e onde ler mais. O conteúdo longo fica na referência técnica.
- Hoje: README com 246 linhas; `DOCUMENTACAO.md` com 1.734.
- Pronto quando: o README tem até 100 linhas, e os links dele resolvem (`verificar-links.py`).

**E3. CHANGELOG para quem usa.** (S)
- O que: a seção "Não lançado" mistura entrada de mantenedor com entrada de usuário. Separar, e reduzir a entrada de organização a uma linha, porque quem instala não sente essa mudança.
- Pronto quando: cada entrada diz o que muda para o usuário, ou está marcada como "só mantenedor".

### P5. Riscos sem dono

**F1. Privacidade: a trava cobre caminhos e nomes desta máquina?** (S)
- O que: confirmar se o `verificar-generico.sh` pega caminho absoluto e nome de pessoa num arquivo novo. O Plano 2 registra que a checagem manual já falhou uma vez.
- Pronto quando: um caminho desta máquina colocado num arquivo novo faz o `testar.sh` falhar.

**F2. Estudos com cópia de segurança.** (S, depende de D6)
- Pronto quando: o material de `docs/estudos/` tem um segundo lugar, e a decisão D6 está anotada no índice.

## 5. O que um sênior não faria agora

- **Renomear `hooks/`** (D5). São 80 referências, e o nome é o convencional. Só num plano próprio.
- **Mover `ATUALIZAR.md` e `COMO-REPLICAR.md`.** O agente lê pelo caminho da raiz, e o `COMO-REPLICAR.md` é o marcador que o `aviso-kit.py` instalado nos projetos procura. Antes, o marcador precisaria virar uma verificação que não dependa do nome, com migração.
- **Atualizar a skill `spec-analyze` nos projetos já instalados.** Ela é instância: copiada uma vez, por desenho. Mudar isso é decisão de produto, não de limpeza.
- **Espelhar `tests/` por módulo.** Custo sem ganho visível hoje.
- **Construir GraphRAG ou índice de escala organizacional.** O [plano de escala](221126-escala-organizacional.md) já diz que só entra com alvo.

## 6. Indicadores

| Indicador | Hoje | Alvo |
|---|---|---|
| Arquivos a mudar para mover um caminho do kit | cerca de 20 | até 2 (A3, B1, B2) |
| Linhas do índice de planos sem decisão | 8 "proposto" | 0 |
| Tempo da suíte completa | cerca de 10 min (estimativa) | medido em C1; alvo definido em C2 |
| Tempo da suíte rápida | não existe | menos de 2 min |
| Mudança não commitada validada pela suíte | não | sim (A1) |
| Pasta nova de origem fora de `files` | passa sem falhar | falha (A3) |

## 7. Ordem sugerida

1. **D1 a D6**, com o dono, numa conversa curta.
2. **A2 e A3**: pequenos, e tiram os dois defeitos de confiança mais baratos.
3. **A1**: a suíte passa a validar mudança não commitada.
4. **B2 e B1**, depois **C1 e C2**.
5. **E1 a E3 e F1** em paralelo ao resto.
6. **B3 e B4**, conforme D4 e D1.

## 8. O que não foi verificado

- A estimativa de 10 minutos da suíte é das esperas desta sessão, não de cronômetro.
- Os 22 arquivos que citam `scripts/projeto` ou `scripts/kit` são uma contagem, não o custo real de mover um caminho.
- A lista dos harnesses que clonam o HEAD veio de busca por `git clone` e da leitura das saídas. Não li todos os harnesses para A1.
- Não sei se o `docs/estudos/` tem conteúdo sensível além do que foi visto. F2 depende da decisão D6.

## 9. Decisões do dono e execução (28/11/2026)

| # | Decisão | Situação |
|---|---|---|
| D1 | `settings.local.json`: manter ou tirar os servidores de MCP do padrão do kit | **Em aberto.** A premissa "é da máquina" não se sustentou: o `pleno` e o `navegador` dependem desses servidores |
| D2 | `backup.sh` no pacote | **Decidido pelo dono: manter.** Ele é o primeiro passo do procedimento de atualização (`ATUALIZAR.md`, "inegociável"), e a checagem 7B do `spec-analyze` confere se foi rodado. A recomendação anterior, de tirar se ninguém usa, estava errada |
| D3 | `LEIA-ME.md` na raiz | **Feito** (`8858cbe`): foi para `docs/`, com os links reescritos |
| D4 | Agentes duplicados, "se realmente é duplicado, ajuste" | **Feito** (`797d34c`, `529aa6f`): era duplicado, e a cópia já tinha divergido em regra de segurança. Agora há uma fonte em `agentes/`, gerador e teste. **Limite:** os agentes são instâncias, então projetos já instalados não recebem a versão nova. Isso vira o item B5 |
| D5 | Nome `hooks/` | **Em aberto.** Sem decisão do dono; segue a recomendação de manter |
| D6 | `docs/estudos/` sem cópia de segurança | **Aceito pelo dono, sem cópia.** O item F2 fica encerrado |

Itens afetados:

- **B3 (agentes de uma fonte só):** feito em `797d34c`. O teste de sincronia é o `tests/agentes.test.py`.
- **B5 (novo): propagar agentes para projetos já instalados.** Hoje instância é copiada uma vez e não se atualiza. Para o agente chegar aos projetos, o atualizador precisaria re-preencher as lacunas (`<NOME DO PROJETO>`, `<MODELO_LEVE>`) sobre o corpo novo, sem apagar edição do projeto. É mudança de contrato do atualizador, e depende de decisão do dono. Enquanto isso, o CHANGELOG avisa o limite. **Exceção já coberta:** o campo `model` dos agentes e do `opencode.json` se regrava com `prumo instalar --etapa modelos --modelo HARNESS:PAPEL=ID`, porque a gravação é do instalador e não atualização de instância (plano [escolha de modelos](281126-escolha-de-modelos-por-harness.md), seção 7). **Pronto quando:** um projeto instalado com a versão antiga recebe o corpo novo do `navegador` pelo `atualizar`, e a prova da atualização bate com a instalação limpa.

Prova da execução de D4: instalação limpa e atualização contra a referência anterior. As únicas diferenças são os 7 agentes, que são instância e por isso não se atualizam; os demais arquivos batem. Suíte: 45 harnesses verdes, em Python 3.12 e os novos arquivos também em 3.8.
