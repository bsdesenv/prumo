# Medição honesta: sem preço não vira melhora

> 01/12/2026 · `prumo` · status: concluído em 02/12/2026, na v1.1.0 (commit 6dcb810; CHANGELOG.md, v1.1.0)
> Relacionado: [F1 Custo, seção 8](131126-f1-custo.md); [Cache de contexto](261126-cache-de-contexto.md), de onde vem o `precos.json` do projeto. Destrava a volta do custo à vitrine ([plano 3](011226-3-vitrine-e-tabela-dos-runtimes.md), seção 5).
> Pronto quando: os dois defeitos têm fixture que falha antes e passa depois; cada régua cai quando é desligada de propósito; e um projeto da v1.8.0 com linha de base e sem `precos.json`, depois de atualizado, recebe a pendência e vê "custo não comparável" em vez de uma queda.

## 1. Os defeitos

Medidos em 01/12/2026, em três projetos que usam o kit, numa janela de 30 dias.

**D1. Sem preço, o DELTA de custo vira melhora.** O medidor da v1.8.0 foi rodado num projeto cuja linha de base foi gravada com preços e cujo `.claude/precos.json` não existe. Resultado: `custo por entrega US$ 73.01 -> US$ 0.00 (-100%)`. O modelo sem preço entra com custo zero (`medir-consumo.py`, função `contar`, ramo `sem_preco`). A função `delta` não olha os modelos sem preço, e o `custo_entrega`, que é a única métrica de custo do `DELTA`, compara assim mesmo. Um juiz independente reproduziu o defeito numa cópia, com `PRUMO_PRECOS` apontando para um arquivo inexistente. Isso tem uma consequência maior: o `aviso-consumo` procura piora contra a linha de base e não acha piora de custo. Ou seja, o vigia fica cego justamente quando a medida quebrou. Basta faltar o preço de um modelo para a conta sair por baixo.

**D2. O projeto fica sem `precos.json`, e ninguém cobra.** O `precos.json` é do projeto: a IA o escreve depois da instalação, pela receita do `COMO-REPLICAR.md` (linha do `statusline.py` e dos medidores) e do `ATUALIZAR.md` (linha do `.claude/precos.json`). Em um dos três projetos, o arquivo não existe. Lá, o custo do Claude Code sai US$ 0,00 em todas as linhas, e o rodapé mostra `US$ ?`. Os outros dois ainda usam o medidor antigo, com preço embutido no script, e têm linha de base: ao atualizar, caem no D1.

**Conferido e descartado: cópia sem consumo não conta como chamada.** Ferramentas que sincronizam sessões entre os runtimes gravam a sessão de um no formato do outro com consumo zero. O medidor já as descarta: `if cr + cc + inp:` antes de `contar`, em `medir_claude` e em `medir_opencode`. Sobra um resíduo pequeno. A lista de ids da leitura do Claude Code (`inicio`) inclui as respostas zeradas, e essa lista alimenta a estimativa de chamadas restantes. Ele entra como R5.

## 2. Decisões (recomendação de sênior)

| # | Decisão | Recomendação | Por quê |
|---|---|---|---|
| R1 | O DELTA com modelo sem preço | Se alguma das duas janelas tem modelo sem preço, as métricas de custo saem como `custo não comparável (N modelos sem preço)`, no lugar da variação. As que não dependem de preço (contexto, retrabalho, erros, delegação) continuam | Uma comparação que não vale não pode virar número |
| R2 | Linha de base antiga, sem o campo de modelos sem preço | A linha de base passa a gravar os modelos sem preço. Uma base antiga com custo zero e chamadas acima de zero conta como "sem preço" | Também evita o caso inverso: os preços chegam depois, e o medidor mostra uma piora infinita, e falsa |
| R3 | O `aviso-consumo` diante de "não comparável" | Não conta como "sem piora". Registra que o custo ficou fora da comparação, e o parecer dos 7 dias recebe a linha `SEM PRECO`, cuja primeira proposta é escrever o `precos.json` | O vigia tem de ver que ficou cego |
| R4 | Quem cobra o `precos.json` | Uma pendência nova em `instalador/pendencias.py`, na categoria "opcional ligado sem o trabalho do agente": `custo` ligado e nada em `.claude/precos.json`. Ela aparece no fim de `instalar` e de `atualizar` | O mecanismo já existe (`release` sem `pre-push`, `navegador` sem a skill de QA), e a atualização leva a cobrança aos projetos que já estão instalados |
| R5 | A estimativa de chamadas restantes | Ela passa a usar só os ids que a contagem principal aceitou (`cr + cc + inp` acima de zero) | A contagem e a estimativa ficam com a mesma regra |

Fica de fora, de propósito: um aviso novo ao usuário. A pendência e a linha do medidor bastam, e um aviso a mais é ruído em toda sessão.

## 3. Execução

**Onda 0 (serial): as fixtures que reproduzem, vermelhas.**

- `medir-consumo.test.py`: linha de base com preço e janela sem preço deve dar "não comparável" (D1, R1). Base antiga com custo zero e preço presente agora deve dar o mesmo (R2). Resposta com `usage` zerado fica fora da estimativa de chamadas restantes (R5).
- `aviso-consumo.test.py`: medida "não comparável" não sai como "sem piora" (R3).
- `instalar-pendencias.test.py`: `custo` ligado sem `precos.json` gera a pendência; desligado, não gera (R4).

**Onda 1 (em paralelo, um dono por arquivo).**

| Tarefa | Escreve só | Prova |
|---|---|---|
| T1 R1, R2, R5 | `pecas/claude/medir-consumo.py` | `python3 pecas/claude/medir-consumo.test.py` |
| T2 R3 | `pecas/claude/hooks/aviso-consumo.py` | `python3 pecas/claude/hooks/aviso-consumo.test.py` |
| T3 R4 | `instalador/pendencias.py` | `python3 tests/instalar-pendencias.test.py` |

**Onda 2 (serial): a documentação.** `DOCUMENTACAO.md` (os medidores e o `DELTA`, seção 13), `ATUALIZAR.md` (a linha do `precos.json`: a atualização agora cobra), `pecas/spec/consumo/SKILL.md` (a leitura de "custo não comparável" e da linha `SEM PRECO`), `CHANGELOG.md`.

**Onda 3 (serial): as provas de ponta a ponta.**

1. `sh testar.sh` verde.
2. Mutação: desfazer cada régua, uma por vez (o "não comparável", a base antiga sem preço, a pendência, a estimativa), deixa o harness dela vermelho.
3. Simulação de atualização: um projeto instalado com a v1.8.0, com linha de base gravada com preço e sem `precos.json`, atualizado para esta versão. Tem de mostrar a pendência e "custo não comparável", e não pode mostrar −100%. Simulação de instalação nova: a pendência aparece e some depois que o arquivo é escrito.
4. CI: as duas rodadas verdes, conferidas pelo `gh`.
5. Versão de correção (v1.8.1) pelo portão de versão. Subir a tag é com o dono.

Os projetos recebem a correção pela atualização normal. Nenhum projeto é corrigido à mão.

## 4. Fora deste plano

- Por que o médio leva quase todo o trabalho delegado: [plano 5](011226-5-escalonamento-na-pratica.md).
- As ferramentas de sincronização de sessões não são do kit, e o medidor já ignora as cópias delas (seção 1).

## 5. Como foi executado (01/12/2026)

As recomendações R1 a R5 valeram como estão: a decisão foi delegada ("como um sênior faria").

**O que mudou, por régua**

| Régua | Onde | O que faz |
|---|---|---|
| R1 | `medir-consumo.py`: `DEPENDE_DE_PRECO`, `sem_preco_na_comparacao`, `custo_incomparavel`, `delta(..., incomparavel)` | Com modelo sem preço numa das pontas, as 14 métricas que saem do preço deixam o `DELTA`, e `custo nao comparavel: N modelos sem preco` entra uma vez no lugar da primeira. Vale nas duas linhas `DELTA`: a dos runtimes e a do bloco QUALIDADE (o custo por entrega). Só no Claude Code: o OpenCode grava o próprio custo |
| R2 | `resumir` grava `sem_preco` na linha de base, vazio quando todo modelo tem preço | A base anterior ao campo, com custo zero e chamadas, conta como gravada sem preço. O preço que chega depois não vira piora |
| R3 | `aviso-consumo.py`: `custo_cego` | O custo que não se compara entra como `custo não comparável`, antes das outras pioras, e a régua do custo por chamada não roda. A skill `consumo` começa pela tabela de preço |
| R4 | `instalador/pendencias.py`: `precos_invalido` e `precos_pendente` | Arquivo ausente, ilegível, fora do formato ou sem modelo, com `custo` ligado e Claude Code: pendência do agente, com o roteiro `precos-ausente` |
| R5 | `medir_claude` | A estimativa de chamadas restantes usa só os ids com contexto acima de zero |

**Desvios do plano, e por quê**

- **O `atualizar` não roda as pendências do `instalar`**: ele tem a própria lista de avisos. Para a
  cobrança chegar a quem já instalou, a regra mora num lugar só (`precos_pendente`) e o
  `atualizar.py` a chama (`precos_do_projeto`), onde o medidor está no projeto e o custo não foi
  desligado. A T3 escreveu, portanto, também `atualizar.py`, `instalar.py` (a dica do roteiro) e
  `instalador/problemas.py`, mais o `PROBLEMAS.md` gerado dele. O catálogo pede que todo problema
  novo entre ali antes de qualquer mensagem.
- **A cobrança não muda o código de saída do `atualizar`.** O `instalar` roda o `atualizar` por
  dentro e trata saída 1 como "o atualizar deixou pendência": com o `precos.json` sempre ausente
  numa instalação nova, toda instalação sairia com esse aviso e a pendência em dobro. Ela é
  trabalho do agente, como a lacuna da peça trocada: sai no fim, com a frase para colar, e a caixa
  final deixa de dizer "nenhuma pendência" enquanto ela existe.
- **A versão não foi lançada**: o `CHANGELOG` tem a seção "Não lançado", e o commit da versão (`package.json`, `npx @bsdesenv/prumo@X.Y.Z` das docs, o
  terminal do site e a imagem dele) é do dono, como a tag.
- No prumo, a versão anterior é a 1.0.0, e não a v1.8.0 da ferramenta que o precedeu. A simulação
  usa um projeto instalado com a 1.0.0. Quem vem da ferramenta anterior instala o prumo do zero, e
  a pendência sai no `instalar`.

**Provas**

1. `sh testar.sh`: 49 harnesses verdes. Provas novas: 16 no `medir-consumo.test.py`, 5 no
   `aviso-consumo.test.py` (uma de ponta a ponta, com o medidor de verdade), 9 no
   `instalar-pendencias.test.py` e 4 no `atualizar.test.py`, que rodam duas vezes, no clone e no
   pacote. As do medidor, do vigia e das pendências foram vistas vermelhas antes do código. As do
   `atualizar` e a da dica vieram junto com o código, e a mutação (item 2) prova as duas.
2. Mutação: 12 de 12 réguas deixam o harness vermelho quando desligadas. As réguas: o `DELTA` dos
   runtimes, o do git, a base antiga, o campo gravado, a estimativa, o vigia, a ordem do vigia, a
   pendência do `instalar`, a tabela sem modelo, a dica do roteiro, a cobrança do `atualizar` e o
   `custo` desligado no `atualizar`.
3. Simulação, 15 de 15: um projeto instalado com a 1.0.0 grava a base com preço, perde a tabela e
   reproduz o D1 (`-100%`). Atualizado, ele recebe a cobrança no diagnóstico e no fim do
   `--aplicar`, com a versão gravada e saída 0. O `DELTA` vira `custo nao comparavel: 1 modelo sem
   preco` nas duas linhas, e o resto continua. O vigia instalado lança a análise pelo custo cego.
   Com a tabela escrita, a cobrança some e o custo volta a se comparar com a base de antes. Numa
   instalação nova, a pendência aparece com o roteiro, o `atualizar` interno não vira falha, e ela
   some depois que o arquivo é escrito.
4. CI: depende do push, que é do dono.

## 6. Correção do dono (02/12/2026): a tabela é do agente, e não envelhece

O dono corrigiu o rumo: avaliar na web o preço dos modelos, de tempos em tempos, é função do agente.
Não pode ficar a cargo do usuário nem desatualizado. A execução da seção 5 deixava dois furos. Na
skill `consumo`, a tabela era "a primeira proposta", à espera de aprovação; e no roteiro
`precos-ausente`, "peça ao agente". E nada lia o `conferido_em`, então a tabela podia envelhecer
para sempre.

| Onde | O que mudou |
|---|---|
| `medir-consumo.py` | `PRECOS_VALIDADE = 30` e `precos_vencidos`: a tabela que falta, não tem a data ou passou de 30 dias do `conferido_em`. A saída abre com a linha `PRECOS` enquanto ela estiver a conferir |
| `aviso-consumo.py` | `tabela_de_preco` é um sinal próprio, que soma o modelo usado nos últimos 7 dias sem preço. Ele lança o `pleno` só para a conferência, sem esperar as 100 chamadas da análise, e não relança antes de 7 dias se a tentativa não resolver. Quando a análise vence no mesmo dia, sai um lançamento só: a análise, que começa pela tabela |
| skill `consumo` | A seção 0, "A tabela de preço", é passo do agente: os modelos, o preço lido com `WebFetch` na página do provedor (o campo `fonte`), o formato, o `conferido_em` de hoje, a conferência no medidor e uma linha de resposta. Deixou de ser proposta; o parecer diz nos Números o que mudou na tabela |
| pendência, roteiro e docs | O texto manda o agente à seção 0, e o roteiro diz que ninguém precisa lembrar depois da instalação |

O `pleno` faz a conferência porque é o degrau com `WebFetch`. A linha `Decidir:` nomeia a escolha
real, que é casar a linha da página com o ID quando a página traz faixa ou outro nome. Pôr o
`WebFetch` no `mecanico` mexeria em todas as tarefas dele por uma conferência mensal.

Provas: as fixtures novas (7 no medidor, 8 no vigia) vistas vermelhas antes do código; `sh testar.sh`
com 49 harnesses verdes; a mutação, agora 18 de 18 réguas, com as seis novas (a validade, a linha
`PRECOS`, o lançamento só da tabela, a cadência de 7 dias, o lançamento único com a análise e o
modelo em uso sem preço); e a simulação, agora 18 de 18. Num projeto instalado e atualizado, a
tabela velha faz o medidor abrir com `PRECOS` e o vigia instalado lançar a conferência, e a skill
instalada tem a seção 0 que ele manda seguir.
