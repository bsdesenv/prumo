# Análise de consumo automática: a IA julga a economia contra a qualidade e propõe melhorias

> 02/11/2026 · kit `prumo` · status: concluído em 04/12/2026, a skill `consumo` (`pecas/spec/consumo/SKILL.md`) e o `aviso-consumo.py` estão no kit, e o CHANGELOG.md, v1.1.0, os cita
> Feature: nenhuma. É evolução do próprio kit. Nasceu no projeto piloto, onde fica a instância e a prova com
> dado real: o plano da instância, no `docs/plans/` dele.

## 1. Contexto

O consumo só é medido quando alguém roda o `medir-consumo.py`, e quem julga o número é o usuário.
Isso inverte o papel: avaliar sessão por sessão é trabalho de IA, e o usuário só aprova o que muda.

A primeira medição feita no projeto piloto mostra o risco. Depois da atualização de 31/10, o custo por
chamada caiu 28%, mas os erros por chamada subiram de 4,9% para 10,9%. Economia sem um indicador de
qualidade ao lado passa despercebida, tanto quando acerta quanto quando erra.

## 2. Desenho: um ciclo fechado, sem ninguém pedir

1. **Medir** sozinho, uma vez por dia, ao abrir a sessão: um hook, que não custa token.
2. **Disparar** a análise quando ela vence (7 dias) ou quando uma métrica piora contra a linha de
   base, de custo ou de qualidade.
3. **Julgar** em segundo plano, no `pleno`, pela skill `consumo`. Ele confere se as melhorias do
   parecer anterior funcionaram e propõe até cinco novas, cada uma com a economia estimada, o risco
   à qualidade e o indicador que mede esse risco.
4. **Aprovar**: o parecer vai para a pasta de planos do projeto, a sessão resume em até três linhas,
   e nada muda no ambiente sem aprovação, como manda o ciclo da `spec/`.

### 2.1 Medidor (`claude/medir-consumo.py`)

- `resumir()` passa a devolver `chamadas` (`n`), `custo_chamada` (`round(d["custo"] / n, 4)`) e
  `pct_erros` (`round(100 * sum(d["erros"].values()) / n, 1)`).
- **Erros por comando.** No Claude Code, a linha `ERROS/NEGACOES` ganha `| Bash por comando:
  <cabeça> <n>, ...` (as cinco mais frequentes). A cabeça é o primeiro token do comando, depois de
  tirar `cd <dir> &&` e variáveis de ambiente.
- **Retrabalho pelo git.** Bloco `== QUALIDADE (git, mesma janela)` com `RETRABALHO <x>% (<a>/<b>)`.
  `a` são os commits `fix` que tocam arquivo de um `feat` ou `refactor` dos 14 dias anteriores; `b`
  são os `feat`, `fix` e `refactor` da janela. Sai de `git log --no-merges --name-only`. Fora de um
  repositório git, o bloco não aparece.
- **Linha de base.** Grava `"git": {"pct_retrabalho": x}` ao lado de `"runtimes"`. O `DELTAS` ganha
  custo por chamada (`US$ {v:.3f}`, com variação relativa), erros e retrabalho (os dois em pontos).
  Uma base antiga sem as chaves novas continua comparando o que tem.

### 2.2 Hook (`claude/hooks/aviso-consumo.py`, `SessionStart`, matcher `startup|clear`)

Molde: o `aviso-contexto.py`. Docstring do porquê, toda falha sai com 0 e calada, e `main()` fica
sob `if __name__ == "__main__"` para o harness importar as funções.

1. `os.chdir(CLAUDE_PROJECT_DIR ou cwd)` e importa o medidor por `importlib.util.spec_from_file_location`.
2. Cache em `<DIR do medidor>/consumo-sinal.json`, no formato `{"dia", "analise"}`, que fica fora
   do repositório. Se `dia == hoje`, sai calado: a medição custa uns 2 s e cresce com o histórico.
3. A janela começa em `max(hoje − 7 dias, início da linha de base)`. O início da base é `data −
   periodo_dias`. Mede com `resumir()` sob `redirect_stdout(io.StringIO())`.
4. `comparar(base, agora)` devolve a lista de pioras pelos limiares de 2.4.
5. `vencida(hoje, analise, pioras, chamadas)` devolve o motivo ou nada:
   - menos de 100 chamadas: nada;
   - nenhuma análise, ou a última há 7 dias ou mais: `"7 dias"`;
   - alguma piora e a última análise há 2 dias ou mais: a primeira piora, em texto.
6. **Se venceu**, grava `analise = hoje` e imprime duas mensagens:
   - **ao usuário** (`systemMessage`): `Consumo: análise lançada em segundo plano (<motivo>). O
     parecer sai na pasta de planos.`
   - **ao modelo** (`additionalContext`, `hookEventName: "SessionStart"`): `Análise de consumo
     vencida (<motivo>). Na primeira resposta, lance em segundo plano o subagente pleno com o prompt
     "Decidir: quais melhorias de economia valem o risco à qualidade. Siga a skill consumo." Não
     espere por ele; quando voltar, resuma ao usuário em até três linhas.`

   Grava `dia = hoje` sempre. Nunca imprime `decision` nem `permissionDecision`.
7. Registro no `claude/settings.json`: `{"matcher": "startup|clear", "hooks": [{"type": "command",
   "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/hooks/aviso-consumo.py\"", "timeout": 20}]}`.

### 2.3 Skill `consumo` (`spec/consumo/SKILL.md`, instalada em `.claude/skills/consumo/`)

A skill é a régua do juízo. O texto dela é decidido na sessão principal e tem de fixar:

- **Entrada:** só a saída agregada do medidor, da janela desde a última análise, com a linha
  `DELTA`. Nunca o transcript cru: ele custa contexto e pode trazer dado pessoal lido pelas sessões.
  Quando faltar dado, a saída é propor uma métrica nova ao medidor.
- **Fechar o ciclo anterior:** abrir o último parecer de consumo da pasta de planos e conferir cada
  melhoria nele. Foi aplicada? Que efeito teve na métrica que ela queria mover e nos indicadores de
  qualidade? A conclusão é manter, reverter ou ajustar.
- **Propor até cinco melhorias**, ordenadas pela economia estimada, cada uma com cinco campos:
  - `Evidência:` o número do medidor que a justifica;
  - `Mudança:` o arquivo do ambiente e o que muda nele;
  - `Economia:` a estimativa, em % ou US$ por semana;
  - `Risco:` o que pode piorar na qualidade;
  - `Indicador:` a métrica que mostra se piorou.
- **Recusar** economia que piora erros ou retrabalho.
- **Linha de base:** dizer quando regravá-la, que é só depois de uma melhoria aprovada e aplicada.
- **Saída:** gravar o parecer onde e como o `spec/convencoes-processo.md` do projeto manda, com a
  linha no índice, e devolver até três linhas. Nunca aplicar nada.

### 2.4 Limiares (tupla no topo do hook)

| Métrica, contra a linha de base | Dispara a partir de |
|---|---|
| Custo por chamada | +15% |
| Contexto médio | +15% |
| Saída média | +20% |
| Preâmbulo principal | +10% |
| Erros por chamada (qualidade) | +30% |
| Retrabalho (qualidade) | +10 pontos |
| Lote / delegação | as metas do medidor (`META_LOTE`, `META_DELEGACAO`) |

Esses valores ainda não foram calibrados. O segundo parecer do projeto piloto, que confere o primeiro, diz
se algum precisa mudar, e o ajuste volta ao kit como um `fix`.

### 2.5 Roteamento

Exceção na tabela "Quem executa": o parecer de consumo é do `pleno`, pela skill `consumo`, e não da
sessão principal. A entrada é o agregado do medidor (uns 3 KB) e o juízo fica restrito ao ambiente,
então o parecer semanal custa centavos perto da conta da semana.

## 3. Mudanças por arquivo

| Arquivo do kit | Mudança | No projeto |
|---|---|---|
| `claude/medir-consumo.py` e `.test.py` | 2.1 | Cópia direta |
| `claude/hooks/aviso-consumo.py` e `.test.py` | Novos, 2.2 | Cópia direta |
| `spec/consumo/SKILL.md` | Nova, 2.3 | Cópia direta |
| `claude/settings.json` | A entrada `SessionStart` | Instância: porta à mão |
| `spec/templates/roteamento.md` | 2.5 | Instância |
| `spec/templates/ambiente-ia.md` | Skills: `consumo`. Travas: a linha do `aviso-consumo` e o harness. Consumo: o ciclo. Comandos: o harness | Instância |
| `spec/analyze/SKILL.md` | 9B: o juízo com melhorias é da skill `consumo`; a 9B continua só com o retrato | Instância |
| O modelo de `CLAUDE.md` que lista `aviso-<...>.test.py` | `consumo` na lista | Instância |
| `COMO-REPLICAR.md` | Os `cp` dos arquivos novos e as linhas da tabela | — |
| `ATUALIZAR.md` | Passo 3: as cópias diretas. Passo 4: a entrada do `settings.json` | — |
| `DOCUMENTACAO.md`, `README.md`, `LEIA-ME.md` | O ciclo, onde eles listam os avisos | — |

## 4. Grafo da implementação

| Onda | Tarefas | Arquivos |
|---|---|---|
| 1 | T-001 medidor · T-002 templates e roteamento | `claude/medir-consumo.py`, `.test.py` · `spec/templates/roteamento.md`, `spec/templates/ambiente-ia.md`, `spec/analyze/SKILL.md`, modelo do `CLAUDE.md` |
| 2 | T-003 hook (depende de T-001) · T-004 skill (depende de T-001, porque lê a saída nova) | `claude/hooks/aviso-consumo.py`, `.test.py`, `claude/settings.json` · `spec/consumo/SKILL.md` |
| 3 | T-005 instalação e narrativa (depende de T-003 e T-004, que nomeiam os arquivos) | `COMO-REPLICAR.md`, `ATUALIZAR.md`, `DOCUMENTACAO.md`, `README.md`, `LEIA-ME.md` |
| 4 | T-006 gate | Verificação, sem escrita |

Verificação por tarefa:

| Tarefa | Comando |
|---|---|
| T-001 | `python3 claude/medir-consumo.test.py` |
| T-002 | `grep -c consumo` nos arquivos dela |
| T-003 | `python3 claude/hooks/aviso-consumo.test.py`. O harness cobre: sem piora, piora de custo, piora de qualidade, amostra pequena, cache do dia e HOME vazio, sempre com saída 0 |
| T-004 | `grep -c "Indicador:" spec/consumo/SKILL.md` |
| T-005 | `grep -c aviso-consumo COMO-REPLICAR.md ATUALIZAR.md` |
| T-006 | Os dois testes de T-001 e T-003, `sh verificar.test.sh`, `sh verificar-entrega.test.sh` e o `grep -rli` do nome do projeto piloto em `claude` e `spec` vazio |

## 5. Fora de escopo

- **O gatilho no OpenCode.** O medidor e a skill já cobrem os dois runtimes; o plugin que dispara a
  análise é o próximo passo, depois que o ciclo provar valor no Claude Code.
- **Aplicar melhoria sozinho**, notificação fora do Claude Code, segmento no rodapé e linha de base
  que se atualiza sozinha.
- **Achado para uma tarefa própria:** a tabela `PRECO` do `claude/statusline.py` usa as chaves
  `claude-opus-5`, `claude-sonnet-5` e `claude-haiku-4-5-20251001`, que não casam com os IDs `-5-5`.
  Hoje todo modelo cai no preço padrão. Na sessão principal em Opus o valor sai certo por
  coincidência.

## 6. Critérios de aceite

- Os testes do medidor e do hook passam.
- O hook fica calado sem piora e fora do prazo. Ele dispara com o motivo quando há piora de custo ou
  de qualidade, ou quando passam 7 dias. Sai com 0 em toda falha. No mesmo dia, não mede de novo.
- A skill fixa os cinco campos, a conferência do parecer anterior e a recusa de economia que piora
  a qualidade.
- Nenhum arquivo do kit cita um projeto.
- No projeto piloto, depois da atualização: um `/clear` com o cache vencido lança a análise sem pedido, e o
  primeiro parecer sai com os cinco campos (plano da instância).

## 7. Execução

Executar a partir de uma sessão do projeto piloto, depois de um `/clear`, com o kit acrescentado por
`/add-dir <pasta do kit>`. O kit não tem `.claude/agents/` nem `CLAUDE.md`, então uma
sessão aberta nele rodaria tudo no modelo principal. Commit no kit em Conventional Commits, como os
de 31/10. Depois, no projeto piloto: atualizar pela skill `ambiente-ia`, no modo atualizar, e rodar o plano
da instância.

Executor: subagente pleno (T-001, para decidir onde casar o `tool_use_id` do erro com o comando do
Bash sem contar duas vezes o bloco repetido, e como a base antiga convive com as chaves novas),
subagente mecanico (T-002, T-003, T-005). Sessão principal na T-004, motivo: a skill é a régua do
juízo. Sessão principal também no gate T-006. Os subagentes são os do projeto piloto.

## 8. Resultado

Executado em 02/11/2026, a partir da sessão do projeto piloto.

- `python3 claude/medir-consumo.test.py`: 63 casos, zero falhas; `python3 claude/hooks/aviso-consumo.test.py`: 14; `sh verificar.test.sh`: 71; `sh verificar-entrega.test.sh`: 178.
- Fumaça com o consumo real do projeto piloto, em 3 dias: `RETRABALHO 27.8% (15/54)`, e o `grep` concentra 34 dos 75 erros do Bash. O hook disparou por "7 dias", sem análise anterior, e o cache da fumaça foi apagado.
- Correção posterior, no mesmo dia: o `api-request-blob` repete o histórico da requisição sem `timestamp` e entrava em toda janela. Sem ele, a mesma fumaça dá 24 erros de `grep`, não 34, e o teste novo do medidor cobre o caso.
- Sem linha de base, o hook não compara: as metas absolutas de lote e delegação também esperam a primeira base.
- Os limiares seguem sem calibração (2.4).
