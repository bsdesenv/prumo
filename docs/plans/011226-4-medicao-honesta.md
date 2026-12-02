# Medição honesta: sem preço não vira melhora

> 01/12/2026 · kit `prumo` · status: proposto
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
