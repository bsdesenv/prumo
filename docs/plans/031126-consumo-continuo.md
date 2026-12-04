# Consumo contínuo: o projeto mede, o kit corrige, a atualização leva a todos

> 03/11/2026 · kit `prumo` · status: concluído em 04/12/2026, o CHANGELOG.md, v1.1.0, traz o aviso de consumo, a tabela de preço do agente e o retrabalho por executor, e a atualização leva as peças aos projetos
> Nasceu no projeto piloto, no primeiro parecer de consumo depois do
> [021126](021126-analise-de-consumo.md). A medição é de lá.

## 1. Objetivo e método

O ciclo do 021126 existe para que o ambiente de IA de cada projeto acompanhe o próprio gasto e
proponha correção. A correção é do kit, a fonte única do ambiente: feita aqui, a atualização a leva a
todos os projetos. A régua é a da skill `consumo`: economia que piora a entrega não é economia.

- Janela: 30/10 a 03/11, US$ 30,28 no Claude Code, esta análise incluída.
- Fonte: o `medir-consumo.py` e uma decomposição avulsa pelos campos `usage`, `timestamp`,
  `effort`, `isCompactSummary` e `toolDenialKind` do transcript, sem conteúdo de sessão.

## 2. Onde está o dinheiro

| Item | US$ em 5 dias | % | O medidor mostra hoje |
|---|---|---|---|
| Gravação incremental da principal: o que entra no contexto | 6,70 | 22,1 | só como ocupação, sem US$ |
| Leitura de cache da principal: 19 mUS$ por rodada | 6,57 | 21,7 | agregado |
| Raciocínio da principal: 75% da saída dela | 6,26 | 20,7 | não, some dentro de `SAIDA` |
| Subagentes: 17 disparos | 5,63 | 18,6 | sim |
| Saída visível da principal | 2,10 | 6,9 | junto com o raciocínio |
| Regravação de cache da principal | 2,02 | 6,7 | não |
| Início de sessão: 6 sessões, 24k lidos do cache e 21k gravados em cada | 1,00 | 3,3 | `PREAMBULO`, sem US$ |

- Regravação na janela toda: 4 compactações, US$ 1,43; 2 pausas acima de 1 h, US$ 0,86.
- Esforço da principal: `xhigh` em 97% das chamadas, a 16,9 mUS$ de raciocínio por chamada; `max`
  em 8 (esta análise), a 94,1; nenhuma em `high`.
- Erros e negações: 25 eventos. 17 são `permission-rule` (10 em `git`), 2 `automode-blocked` e só
  5 são saída diferente de zero.

A principal é 81% da conta, e 79% dela é raciocínio, conteúdo gravado e conteúdo relido. O parecer
viu o conteúdo pelo `resultado:Bash` e não viu o raciocínio.

## 3. O parecer do projeto piloto contra o objetivo

- **Números:** batem com o medidor.
- **Melhoria 1** (lote e saída por agente, erro de Bash por causa): direção certa, alvo pequeno. Não
  abre os itens que o medidor esconde, e a causa do erro não precisa ser deduzida da primeira
  linha: o `toolDenialKind` já separa. O `git 9` do parecer é a trava barrando, não comando falhando.
  E mira a cópia, `.claude/medir-consumo.py`, porque a skill manda (lacuna 1).
- **Melhoria 2** (teto do Bash em 20000): caiu na revisão, porque o teto já é 15000 desde 04/10. A
  falha é da skill: nada manda ler o valor atual antes de propor mudá-lo.
- **Recusadas:** as quatro do `pleno` estão certas.
- **O que faltou:** o esforço da principal, a maior alavanca isolada, e a fragilidade dos
  indicadores de qualidade, que tira a força da regra "economia que piora a qualidade não entra".

## 4. O ciclo do kit contra o objetivo

Funciona: medir sem token no `SessionStart`, disparar por prazo ou piora, julgar no `pleno` só com o
agregado, aprovar antes de aplicar, fechar o ciclo anterior.

Lacunas, a de estrutura primeiro e as outras da mais cara para a mais barata:

1. **A correção mira a cópia, não a fonte.** A skill pede no `Mudança:` "o arquivo do ambiente"
   (`spec/consumo/SKILL.md:58`) e confere a aplicação pelo `git log` dele (`:31`). Aplicada na
   cópia, a correção some na próxima atualização e não chega aos outros projetos; onde a camada de
   IA não é versionada, nem dá para conferir; e a correção nascida no parecer de outro projeto nunca
   é julgada.
2. **A qualidade não tem sinal confiável, e a recusa não tem onde morder.** `ERROS/NEGACOES` é 76%
   negação do ambiente: mede atrito com a trava, não defeito de entrega. `RETRABALHO` conta `fix`
   que é ajuste pedido (a convenção manda ajuste para patch), e aqui teve 5 commits na amostra.
3. **A eficiência é por chamada, não por entrega.** Em outro projeto instalado o custo por chamada caiu 28% e os
   erros mais que dobraram. Rodada menor baixa o custo por chamada sem baixar o da entrega.
4. **O medidor não abre os itens que decidem.** Sem raciocínio, regravação por causa e conteúdo em
   US$, o `pleno` estima a "fração atingida" por suposição, como na melhoria 2.
5. **Regra e máquina divergem, e ninguém vê.** O `spec/templates/roteamento.md:82` diz que a
   principal roda em `high`; o `modelSettings` da máquina põe o Opus em `xhigh`.
6. **O rodapé avisa tarde.** O `claude/statusline.py:56` pinta vermelho acima de 300k, mas com
   `CLAUDE_CODE_AUTO_COMPACT_WINDOW=200000` o pico da janela foi 166k e houve 4 compactações. O
   vermelho nunca aparece, e a compactação chega antes, com regravação e perda de detalhe.

## 5. Proposta

Toda melhoria é de peça do kit; o projeto a recebe pela atualização.

### M1. O medidor abre o custo pelo que decide (`claude/medir-consumo.py` e o teste)

Linhas novas, em US$ e em % do custo:

- `RACIOCINIO` da principal por esforço (`effort` da linha do assistant): chamadas e mUS$ por
  chamada. Raciocínio é o `output_tokens` menos o escrito, só na principal, onde ele é final.
- `GRAVACAO`: início, incremento e regravação, e a regravação por causa: compactação
  (`isCompactSummary`), pausa acima do TTL, retomada de sessão anterior à janela.
- `ERROS` por classe: negação do ambiente, negação do usuário (as duas pelo `toolDenialKind`) e
  saída diferente de zero. A cabeça leva o subcomando (`git grep`, não `git`), para dizer qual
  regra barra qual caminho. Qualidade é a negação do usuário e a falha real; o resto é atrito.
- `LOTE` e `SAIDA` por agente, a melhoria 1 do parecer.
- `CUSTO POR ENTREGA`: US$ por commit `feat`, `fix` ou `refactor` da janela, ao lado do custo por
  chamada e na linha de base.
- Campo ausente numa versão do Claude Code cai na heurística (gravação além do crescimento do
  contexto, intervalo entre chamadas), nunca em erro.

Economia: nenhuma direta; torna as outras estimáveis. Risco: nenhum, o medidor só lê. Indicador:
`python3 claude/medir-consumo.test.py` verde, com fixture para cada linha. Protótipo das três
primeiras: ~100 linhas, rodado nesta análise.

### M2. A skill julga pelo valor atual e pela entrega (`spec/consumo/SKILL.md`)

- `Mudança:` traz o valor atual, com `arquivo:linha`. Sem ele, a melhoria não entra.
- A tabela de alavancas ganha: `RACIOCINIO` alto → esforço da principal contra a regra do
  `roteamento.md`; regravação por pausa → aviso e `/clear`; compactação → `/clear` no fim da
  tarefa; negação concentrada num subcomando → o comando certo na convenção ou a regra que barra;
  disparo à toa do aviso, ou piora que não disparou → limiar novo (`claude/hooks/aviso-consumo.py:23`,
  sem calibração desde o 021126).
- `CUSTO POR ENTREGA` abre a seção "Números".
- Alavanca de juízo (esforço, modelo, degrau) só entra como experimento: uma janela de 100
  chamadas, o indicador de qualidade da M1 e a reversão decidida no parecer seguinte.

### M3. A correção vai ao kit e a atualização a leva a todos (`spec/consumo/SKILL.md`)

- O destino fica escrito na skill: o parecer mede o projeto e propõe correção ao kit. Aprovada, vira
  plano no `docs/plans/` do kit, nunca edição da cópia instalada.
- `Mudança:` (`:58`) nomeia a peça do kit e o que muda nela; o valor atual sai da cópia do projeto,
  que a atualização mantém igual à peça.
- Fechar o ciclo (`:31`): o ciclo anterior passa a ser toda correção de consumo que chegou pela
  atualização desde o parecer anterior, nascida no parecer de qualquer projeto. "Foi aplicada?" é a
  cópia igual à peça do kit, não o `git log` da cópia. O veredito (manter, reverter, ajustar) volta
  ao kit como correção nova.
- Como o parecer sabe o que chegou: o `git log` do kit nas peças de consumo desde a data do parecer
  anterior, no caminho do kit que a `ambiente-ia` instalada usa. Se o `pleno` em segundo plano não
  ler fora da raiz sem pedir permissão, a atualização deixa a lista junto da linha de base.
- O `aviso-consumo` não muda: o destino mora na skill.

### M4. Aviso de cache vencido (`claude/hooks/aviso-contexto.py`, `UserPromptSubmit`)

- Última chamada há mais de 60 min e contexto acima de 50k: uma linha, "o cache venceu: esta
  mensagem regrava ~Nk tokens (US$ X); se a tarefa mudou, `/clear` antes".
- Economia: sessão nova grava ~21k, contra ~54k regravados por pausa; até US$ 0,7 por semana.
  Risco: nenhum, só avisa. Indicador: regravação por pausa, da M1.

### M5. Rodapé pela janela de compactação (`claude/statusline.py`, com teste novo)

- Amarelo e vermelho derivados de `CLAUDE_CODE_AUTO_COMPACT_WINDOW` (60% e 80%), para o vermelho
  aparecer antes da compactação; sem a variável, as faixas de hoje.
- O texto das faixas muda junto: `spec/templates/operacao-barata.md:25`,
  `spec/templates/ambiente-ia.md:229`, `DOCUMENTACAO.md:720` e o cabeçalho do `statusline.py`.
- Economia: a compactação regravou US$ 1,43 na janela, US$ 2,0 por semana; com um quarto dela
  trocado por `/clear`, US$ 0,5. O ganho maior é a sessão que não perde detalhe. Risco: `/clear`
  no meio de tarefa longa. Indicador: compactações por semana, da M1.

## 6. Decisão do usuário: o esforço da sessão principal

- Fato: a regra do kit diz `high`, com `xhigh` por tarefa (`spec/templates/roteamento.md:82`); a
  máquina dá `xhigh` ao Opus em tudo (`~/.claude/settings.json`, `modelSettings`), fora do kit e do
  projeto. O raciocínio em `xhigh` custou US$ 5,71 na janela, US$ 8,0 por semana.
- (a) Manter `xhigh` e corrigir a regra no kit, com o porquê, se foi a volta que a própria regra
  prevê depois de retrabalho.
- (b) Opus em `high` e `xhigh` por tarefa, como a regra manda, por uma janela de 100 chamadas. A
  razão entre `high` e `xhigh` não está nesta janela; com corte de 30 a 50% em 70% das chamadas,
  US$ 1,7 a 2,8 por semana. Reverte se a falha real, a negação do usuário ou o retrabalho subirem.
- Nos dois casos, a parte do kit é a M1 e a M2: a divergência passa a aparecer no parecer de todo
  projeto. Se o kit deve fixar o esforço no `.claude/settings.json` do projeto depende de qual
  vence, o `effortLevel` do projeto ou o `modelSettings` do usuário: conferir na doc do Claude Code
  antes de propor.
- Recomendação: (b), só depois da M1. Sem ela não há como saber se o corte piorou a entrega.
- Decisão do usuário, 03/11/2026: (b). O `modelSettings` da máquina passou o Opus de `xhigh` para
  `high`; o `xhigh` volta por tarefa, com `/effort xhigh` no começo da sessão, e o `max` fica para
  sessão de diretriz, por escolha do usuário, fora do experimento. Partida, janela e valores de
  reversão estão no parecer de consumo de 03/11 do projeto piloto, que o parecer seguinte fecha.
- Revisão de 07/11/2026, pelo parecer de consumo do projeto de origem: 205 chamadas em `max` em 14
  dias, um terço do gasto, a quase 10 vezes o raciocínio do `xhigh` por chamada. A exceção do `max`
  fica, por escolha do usuário e para a sessão inteira, porque cortá-la arrisca a qualidade onde
  ela mais pesa. O que muda é o teto do dia a dia, agora escrito (`xhigh`, em
  `spec/templates/roteamento.md`), e o rodapé, que mostra o esforço com o `max` em vermelho: quem
  liga o `max` é o usuário, e regra que só o modelo lê não alcança quem decide.

## 7. Recusadas

- Endurecer lote ou delegação agora: a rodada da principal custa ~37 mUS$ antes do conteúdo (19 de
  leitura, 18 de raciocínio), e o lote vale, mas sem a divisão por agente não se sabe onde está a
  sequência evitável.
- Encolher o preâmbulo: o início de sessão é 3,3% do custo, e 24k dele já vêm do cache.
- Baixar a janela de compactação: a recusa do parecer está certa.
- Campo `Alcance: projeto|genérico` no parecer, com o kit colhendo só o genérico: toda peça do
  ambiente vem do kit, então todo gasto do ambiente é correção dele.

## 8. Ordem e execução

1. M1 primeiro. M2 e M3 juntas, na mesma skill, depois da M1, cujas linhas elas usam. M4 e M5 a
   qualquer momento. A decisão da seção 6 depois da M1.
2. Como no 021126, seção 7: sessão de um projeto com `/add-dir` do kit; commit no kit em
   Conventional Commits; depois, a `ambiente-ia` em modo atualizar em cada projeto, o piloto primeiro,
   com o portão de cada um.
3. O parecer de 03/11 fica no projeto piloto como medição; a melhoria 1 dele é a M1 daqui.

Critérios de aceite: testes do medidor, do `aviso-contexto` e do `statusline` verdes; nenhum
arquivo de carga do kit cita projeto; no projeto atualizado, as peças de consumo iguais às do kit e
o parecer seguinte com `CUSTO POR ENTREGA`, `RACIOCINIO` e cada melhoria nomeando a peça do kit.

Executor: subagente `pleno` na M1 (Decidir: a heurística quando faltar campo do transcript e o
subcomando que entra na cabeça sem expor argumento); sessão principal na M2 e na M3, motivo: a
skill é régua de juízo; subagente `mecanico` na M4 e na M5, com o `aviso-contexto.py` e o
`aviso-contexto.test.py` de molde. Os subagentes são os do projeto de onde a sessão roda.

## 9. Resultado

Executado em 03/11/2026, a partir da sessão do projeto piloto.

- Testes, zero falhas: `medir-consumo.test.py` 93 casos (eram 64), `aviso-consumo.test.py` 14,
  `aviso-contexto.test.py` 29, `statusline.test.py` 9 (novo), `sh verificar.test.sh` 72,
  `sh verificar-entrega.test.sh` 178. Nenhum arquivo de carga cita projeto.
- Fumaça no projeto piloto, 5 dias, sem gravar base: `CUSTO POR ENTREGA US$ 6.49` (US$ 38.92 em 6 commits);
  `RACIOCINIO` da principal US$ 10.07 (25.9%), com `xhigh` em 337 chamadas a 16.9 mUS$ cada e `max`
  em 37 a 117.9 mUS$; regravação por compactação US$ 2.06 (8 chamadas) e por pausa US$ 0.86 (2);
  `LOTE` da principal 80.1%, do `pleno` 85.3%, do `mecanico` 55.6%; `ERROS` 28, dos quais 19 são
  negação do ambiente (`git grep` 7) e 9 saída diferente de zero.
- Heurísticas da M1: sem `effort`, o rótulo é `sem esforco`; sem `isCompactSummary`, a compactação
  é deduzida pela queda abaixo de 70% do contexto anterior e sai como `compactacao (deduzida)`; TTL
  sem detalhe vale 5 min; subcomando só numa lista fixa de ferramentas e com nome simples; cabeça
  que é sintaxe de shell vira `?`.
- M3: o ciclo anterior se fecha pelo `git log` do kit nas peças de consumo, ou pela
  `.claude/consumo-correcoes.txt`, que o Passo 7 do `ATUALIZAR.md` grava, quando o `pleno` não
  alcança o kit.
- M4 e M5: a mesma fórmula de faixas no `statusline.py` e no `aviso-contexto.py`, 60% e 80% da
  janela de compactação; sem a variável, 150k e 300k.
- Em aberto: o experimento da decisão (b) da seção 6, até o próximo parecer do projeto piloto; o `?` como cabeça de Bash (4 erros na
  fumaça); a compactação deu 8 chamadas contra as 4 da seção 2, em janela diferente, e uma pode ser
  marcador deslocado.
