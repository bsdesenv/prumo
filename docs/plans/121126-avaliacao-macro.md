# Avaliação macro do kit: padrão de mercado, responsabilidades e loop engineering

> **Substituído em 12/11/2026 por [121126-programa-revisado.md](121126-programa-revisado.md).** O que segue é histórico da sessão.
>
> 12/11/2026 · kit `prumo` · status: absorvido em 12/11/2026 pelo [121126-programa-revisado](121126-programa-revisado.md), que o substitui (aviso acima e linha 4 do programa)
> Parecer. Nada foi alterado no kit; as mudanças da seção 6 esperam decisão.

## 1. Veredito

O **núcleo** está no padrão de mercado e, em dois pontos, acima dele. Ele segue o pipeline
`specify → plan → tasks → implement → analyze`, separa a *constitution* em regra e convenção,
mantém uma spec persistente (o "spec-anchored" de Böckeler), usa `AGENTS.md`, skills, subagentes e MCP, e
põe trava mecânica com fixture nos dois sentidos. Um grafo com dono de arquivo e de contrato
garante mais que o `[P]` do Spec Kit. O kit também mede o custo, coisa que nenhuma ferramenta de
SDD faz.

O que **não** está no padrão é o **entorno**: a spec fica fora do git, o kit se distribui por
prosa executada por LLM, as instruções incham e há seis produtos num release só. O kit também
aplica mal o próprio princípio dele, "mecanismo testado vale mais que instrução": ele o cobra dos
projetos, mas não o usa para se instalar nem para se atualizar.

## 2. Achados contra o mercado

| # | Achado | Evidência no kit | Referência |
|---|---|---|---|
| A1 | **A spec fica fora do git por padrão.** Por isso não há histórico, diff nem revisão por par. O `backup.sh` remedeia, e "não há como recuperar" virou aviso do README | `hooks/pre-commit`: `NAO_VERSIONAR` inclui `spec/`, `docs/`, `CLAUDE.md` e `AGENTS.md`. O `spec-acompanha` cai no modo mtime, onde basta tocar o arquivo | Spec-anchored pressupõe spec viva junto do código (Böckeler). No OpenSpec, a spec é a fonte de verdade versionada |
| A2 | **A instalação e a atualização são feitas por prosa.** Não há versão do kit no projeto, nem manifesto, nem changelog | O agente executa 57 KB (`COMO-REPLICAR`) e 51 KB (`ATUALIZAR`), e acha a defasagem por diff de cerca de 40 pares. O `grep` por versão do kit dá vazio | Spec Kit e OpenSpec distribuem por CLI. No Claude Code, o plugin tem manifesto versionado e marketplace num repositório git |
| A3 | **A configuração está embutida no código.** Por isso a máquina vira "instância" e exige porte à mão | Há valores a preencher dentro dos scripts: `GATILHOS` no `spec-acompanha`, `BRANCH_*` no `pre-push`, o bloco de variáveis do `verificar-entrega` e as lacunas do `verificar-inventario` | É a raiz de A2: script parametrizado por arquivo de config é cópia direta |
| A4 | **As instruções incham** | São cerca de 340 KB de markdown e quatro portas de entrada que se sobrepõem (README, LEIA-ME, DOCUMENTACAO e AMBIENTE-IA). A classificação de toda tarefa lê o `roteamento.md`, de 20 KB. Nos textos, o histórico ("já mordeu em dois projetos") se mistura com a instrução | Thoughtworks Radar, *agent instruction bloat*, **Caution** (abr. e nov./2026): converter em hook, retestar a cada modelo e apagar, divulgar aos poucos |
| A5 | **O degrau do meio leva processo demais.** Uma tarefa de 1 a 3 arquivos já exige feature com US, AC e grafo validado, e todo trabalho, até o trivial, gera plano datado e linha no índice | Tabela "Quantas fases" e `convencoes-processo.md` ("sempre") | Böckeler: "sledgehammer to crack a nut"; "I'd rather review code than all these markdown files" |
| A6 | **A feature não é arquivada.** A pasta `spec/features/` só cresce, e quem incorpora a feature ao `produto.md` é a lista de gatilhos | Não existe passo "archive" | OpenSpec (Trial, nov./2026): proposta, aplicação e arquivo, por delta. Arquivar contém o espalhamento |
| A7 | **Nada testa o comportamento do agente.** Os harnesses provam o que é determinístico, mas nenhum caso prova que o agente segue a skill. A "Calibração" nasce e fica vazia | `roteamento.md`: "é a que fica vazia" | Radar: *progression testing* a cada modelo. Claude Code: evals de plugin |
| A8 | **O próprio kit não tem CI** | Não há `.github/` no repositório do kit; os harnesses rodam à mão | Prática básica |
| A9 | **Duas imprecisões** | O LEIA-ME diz "portável entre projetos Laravel", o que contradiz a regra de não citar framework. O plano `301026-paralelismo-seguro` atribui a Osmani os rótulos "gatilho, objetivo, contexto, verificação, parada e estado", e o artigo não os usa (são uma síntese) | Fonte conferida |

## 3. Responsabilidades

São seis produtos num trem de release só. Cada mudança, inclusive no vídeo, passa pelo
`COMO-REPLICAR` e pelo `ATUALIZAR`, e cada projeto herda o peso inteiro.

| Responsabilidade | Peças | Veredito |
|---|---|---|
| SDD: pipeline, templates, auditoria e réguas da spec | `spec/SKILL.md`, `analyze`, `verificar-plano`, `verificar-documentacao`, `verificar-inventario` e `spec-acompanha` | **Núcleo** |
| Roteamento de modelo e executores | agentes, `trava-pleno` e `roteamento.md` | Adjacente, fica: é o que viabiliza a economia |
| FinOps: medição de consumo | `medir-consumo.py` (879 linhas, e 923 de teste), o rodapé, cinco avisos, a skill `consumo` e a linha de base | Módulo opcional |
| Guarda de comandos | `safety-net.sh` (906 linhas) e o plugin do OpenCode | Módulo. Lista de bloqueio por regex é defesa em profundidade; a primeira camada é sandbox e permissão |
| Release engineering | `commit-msg`/commitlint, `pre-push`, `ci/` e `versionamento.test.sh` (501 linhas) | Módulo opcional |
| Sincronização entre runtimes | o script de sincronização (469 linhas) | **Sai**: é do container de desenvolvimento |
| Vídeo tutorial com TTS, ffmpeg e envio ao YouTube | cerca de 1.000 linhas de JS, 21 modelos e 6 referências; são os 6 últimos commits | **Sai**: produto próprio (repositório ou plugin) |
| Backup | `backup.sh` | Consequência de A1 |

## 4. Loop engineering

**O conceito** (Osmani, 07/06/2026): "You shouldn't be prompting coding agents anymore. You should
be designing loops that prompt your agents." As peças são automação, worktree, skill, conector, um
subagente que faz e outro que confere, e estado em disco ("the agent forgets, the repo doesn't").
Ele deixa três avisos: "done" é "a claim and not a proof"; "YOU are still the ceiling"; e a dívida
de compreensão. A Anthropic (26/11/2025) mostra o mesmo desenho num harness longo:

- uma lista de features em JSON, em que o agente só muda `passes` ("unacceptable to remove or edit
  tests");
- uma feature por sessão;
- arquivo de progresso, git e teste ponta a ponta;
- rotina de início que testa o que já existe antes de começar o novo.

O Ralph (Huntley, 14/07/2025) leva isso ao mínimo: um laço de shell, contexto novo a cada volta e o
estado em arquivo.

**O kit já tem metade disso.** O grafo é o estado em disco, com status e a linha `retomar`. O
`aviso-plano` é verificação mecânica, o `maxTurns` e a regra de 1 strike são o freio, e o `review`
separa quem faz de quem confere. O que falta, por laço:

| Laço | Hoje | Proposta |
|---|---|---|
| **Interno** (edição e checagem, segundos) | Lint por arquivo adiado em 30/10 | `verificar-entrega.sh --arquivo <p>` num `PostToolUse` de Edit e Write. O erro volta no mesmo turno, sem ida extra ao servidor, que é o custo que o kit mais mediu |
| **Tarefa** (até ficar pronto, minutos) | O portão depende de o modelo lembrar. O `Stop` foi recusado em 30/10 porque "veria a árvore pela metade" com a onda em segundo plano | **Fato novo:** o `/goal` do Claude Code "skips the evaluation" enquanto subagente ou shell em segundo plano roda. O avaliador é o modelo pequeno (custo desprezível) e julga só o que está na conversa. Proposta: o `verificar-plano` imprime a linha `/goal` da onda ("`verificar-entrega.sh` sai 0 e o grafo não tem tarefa pendente da onda N, ou parar após X turnos"). Colar a linha é a aprovação humana |
| **Sessão** (feature inteira, horas) | Retomar é manual | Uma onda por sessão, com contexto novo: `claude -p "/goal …"` por onda. A conta do kit é quadrática no número de chamadas por sessão, e contexto novo a cada onda troca n² por várias n pequenas. O laço para em contrato alterado, na segunda falha, no teto de turnos ou com o grafo concluído |
| **Integridade do estado** | O agente pode reescrever `prova`, `verifica` e `refs` de uma tarefa aprovada | O validador guarda o hash dos campos aprovados e reprova quem mudar critério. Só o status muda, como o `passes` da Anthropic |
| **Aprendizado** (semanas) | "Calibração" vazia, sem reteste por modelo | Os hooks que já veem o evento (o desvio do `trava-pleno`, o teto de turnos, a 1 strike) gravam uma linha num `.claude/ledger.jsonl`. O `aviso-consumo`, que já roda uma vez por dia, propõe a linha de calibração e a instrução candidata a sair. Mais um conjunto pequeno de evals (de 5 a 10 tarefas canônicas num repositório de fixture, sem interface) que roda quando a skill, o roteamento ou o modelo mudam |
| **Deriva da spec** | O `spec-analyze` só roda sob pedido | `/loop` ou cron semanal com o relatório do `analyze`. Com a spec versionada (A1), também pode virar rotina na nuvem |

Os limites ficam valendo, e o próprio Osmani os coloca. O laço só executa grafo aprovado, a
largura continua sendo a capacidade de revisão e nada é publicado sem humano.

## 5. O que não muda

Isto fica: SPECIFY sempre; "fora de escopo" nunca vazio; ASM e Q declaradas; contrato primeiro;
fixture nos dois sentidos; delegação por degrau; medição por `usage` real. O mercado ainda não tem
nada disso tão bem resolvido.

## 6. Roteiro proposto, em ordem

1. **Decidir A1.** Se a política do repositório do produto proíbe material de IA, a saída é um
   repositório irmão versionado para a camada de IA. Senão, usar o modo stage, que o
   `spec-acompanha` já suporta. Isso destrava os passos 2 e 4 e tira o `backup.sh` do caminho.
2. **Separar a configuração do código (A3)** num `spec/_fontes/kit.conf`, gravar
   `.prumo-versao` no projeto e escrever um `kit-sync.sh` com manifesto, como mecanismo testado.
   O `ATUALIZAR` encolhe para o que é texto de instância. Isso também prepara o plugin do Claude
   Code.
3. **Tirar do kit o vídeo e a sincronização entre runtimes**, e transformar FinOps, guarda e release em módulos
   opcionais, cada um com manifesto e harness.
4. **Fechar o laço da tarefa:** a linha `/goal` gerada pelo validador e a checagem por arquivo.
5. **Congelar os critérios aprovados no grafo**, e rodar a rotina de início antes de cada onda.
6. **Ledger de calibração, evals e CI do kit.**
7. **Dieta de instrução:**
   - o *hot path* do `roteamento.md` (tabela e degrau, cerca de 2 KB) fica separado do porquê;
   - o histórico sai dos textos que o agente lê e vai para o LEIA-ME e os planos;
   - as tarefas de 1 a 3 arquivos ficam sem grafo e o trabalho trivial fica sem arquivo de plano;
   - a feature implementada é arquivada no `produto.md`.

## 7. Fontes

- Osmani, *Loop engineering*, 07/06/2026: https://addyosmani.com/blog/loop-engineering/
- Böckeler, *Understanding Spec-Driven-Development: Kiro, prumo, and Tessl*, 15/10/2025:
  https://www.martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html
- Thoughtworks Radar, *GitHub Spec Kit*: https://www.thoughtworks.com/radar/languages-and-frameworks/github-spec-kit
- Thoughtworks Radar, *OpenSpec*: https://www.thoughtworks.com/radar/tools/openspec
- Thoughtworks Radar, *Agent instruction bloat*: https://www.thoughtworks.com/radar/techniques/agent-instruction-bloat
- Anthropic, *Effective harnesses for long-running agents*, 26/11/2025:
  https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
- Claude Code, `/goal`: https://code.claude.com/docs/en/goal
- Claude Code, plugins: https://code.claude.com/docs/en/plugins
- Huntley, técnica Ralph (resumo secundário; o post original é de 14/07/2025): https://howaiworks.ai/blog/geoffrey-huntley-ralph-agentic-coding-loop
