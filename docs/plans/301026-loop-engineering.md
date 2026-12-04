# Loop engineering no kit: estudo conferido, revisão e travas

> 30/10/2026 · kit `prumo` · status: concluído em 04/12/2026, o `aviso-plano.py` e o `verificar-plano.sh` estão no kit, com teste (`pecas/claude/hooks/aviso-plano.test.py`)
> Continua [301026-paralelismo-seguro.md](301026-paralelismo-seguro.md). Feature: nenhuma.

## 1. Contexto

O plano anterior trouxe o grafo de execução em ondas e um estudo de loop engineering. A revisão
pedida foi das duas coisas, com o olhar de quem mantém um kit que se instala e se atualiza em
projetos diferentes: o que muda aqui tem de chegar igual pelo `COMO-REPLICAR.md` e pelo
`ATUALIZAR.md`, sem esmagar instância, nos dois runtimes.

## 2. O estudo, conferido nas fontes

| Afirmação | Fonte primária | Veredito |
|---|---|---|
| Multiagente custa "de 3 a 10 vezes" mais tokens | [Anthropic, multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system) | **Errada.** A fonte diz cerca de 4× os tokens de um chat num agente e 15× em multiagente. A faixa não tem fonte |
| CooperBench: "em 77,3% das tarefas os agentes produziram soluções conflitantes" | [CooperBench, arXiv 2601.13295](https://arxiv.org/abs/2601.13295) | **Errada.** 77,3% é a fração de tarefas do benchmark cujas soluções de referência se sobrepõem. A falha medida é outra (linha abaixo) |
| CooperBench: cerca de 30% menos sucesso em dupla | idem | Certa. Nos modelos de ponta, cerca de 50% abaixo do solo |
| Worktree isola arquivo, não intenção | idem | Certa. "Arquitetura divergente" responde por 29,7% das falhas, mesmo com merge limpo; as causas são expectativa (42%), compromisso (32%) e comunicação (26%), e o canal de conversa entre agentes não melhora o sucesso |
| Contrato congelado com um dono evita o conflito | idem | Sustentada: a recomendação do artigo é "explicit insertion-point contracts, and integration checks" |
| A revisão humana é o limite do paralelismo | [Osmani, loop engineering](https://addyosmani.com/blog/loop-engineering/) | Certa: "your review capacity, not the tool" |
| Evidência executada, por quem não escreveu | Osmani; [Anthropic, harness design](https://www.anthropic.com/engineering/harness-design-long-running-apps) | Certa. Avaliador separado é mais fácil de tornar cético que autocrítica do gerador |
| Todo loop precisa de freio | Osmani e a prática da área | Certa, mas o kit só tinha o freio em texto |

O que o estudo não trouxe e muda o desenho:

- **Código é menos paralelizável que pesquisa.** A própria Anthropic registra isso. O paralelo
  que mais rende é o de leitura; o de escrita só com contrato e dono.
- **Loop engineering** (Osmani, 7/6/2026) é projetar o sistema que dá o prompt ao agente:
  automação, worktree, skill, conector, subagente que faz e outro que confere, e **estado em
  disco**: "the agent forgets, the repo doesn't". Ele avisa que loop sem supervisão erra sem
  supervisão.
- **Fatos do runtime** ([hooks](https://code.claude.com/docs/en/hooks),
  [subagentes](https://code.claude.com/docs/en/sub-agents),
  [agentes do OpenCode](https://opencode.ai/docs/agents/)): `maxTurns` no Claude Code e `steps`
  no OpenCode (o `maxSteps` está obsoleto) são o teto de iteração; o `isolation: worktree` do
  Claude Code nasce do branch padrão, não do `HEAD` da sessão; subagente sobe em segundo plano
  por padrão, com até 20 simultâneos; `PostToolUse` devolve texto ao modelo por
  `additionalContext`; `Stop` pode impedir o fim do turno.

## 3. Revisão do código

| Achado | Falha concreta | Correção |
|---|---|---|
| `fixtures/plano` só era copiada quando faltava | Na próxima mudança do validador, o projeto recebe validador e harness novos com fixtures velhas: harness vermelho, ou regra nova sem teste | Entra na comparação de cópia direta do `ATUALIZAR`; `cp` da pasta inteira e `diff -rq` para achar sobra. Sem `rm -r`, que o `safety-net` dos projetos barra |
| Validar o grafo dependia de o modelo lembrar | Grafo vermelho apresentado ou executado | Hook `aviso-plano` (`PostToolUse` de Write, Edit e MultiEdit): roda o validador a cada gravação da feature e põe as ondas, a linha `retomar` ou as falhas no contexto. Poupa também a ida ao servidor só para rodar o validador |
| Executor sem teto de turnos | Worker que não converge queima token até alguém interromper | `maxTurns` (Claude Code) e `steps` (opencode): `mecanico` 30, `pleno` 60, `levantamento` e `navegador` 40. Bater no teto conta como a falha da regra de 1 strike |
| Tarefa lia no `contexto` o arquivo que a vizinha da mesma onda escreve | Leitura pela metade, ou do arquivo velho: o conflito semântico que o CooperBench mede | Nova regra do validador, com fixture |
| `parada:` obrigatória em todo grafo | O mesmo texto copiado em toda feature: token sem informação | Opcional; a regra geral está na skill e no teto de turnos |
| `allow` faltando para `verificar-entrega.sh` e o harness dele | O portão do fim de toda tarefa pedia permissão a cada rodada | Acrescentado no `settings.json`, com a linha no `ATUALIZAR` |
| Variável `conflito` local no `flush` do validador | Código morto, que parecia deduplicar mensagem e não deduplicava | Removido; as duas falhas continuam reportadas, que é o desejável |

## 4. O que não entrou, e por quê

- **Hook de `Stop` rodando o portão.** Dispara a cada fim de turno, inclusive com a onda em
  segundo plano escrevendo: veria a árvore pela metade e prenderia o orquestrador, com o contexto
  cheio, uma vez por estado novo da árvore. O portão continua no passo de fechamento da onda.
- **Worker em `isolation: worktree`.** Nasce do branch padrão: a onda 2 não veria o commit da
  onda 1. Árvore compartilhada, dono de arquivo e `verifica` restrito fazem o papel.
- **Lint a cada edição.** O lint é da instância, e o portão não expõe o lint de um arquivo só.
  Exige mexer no portão e no harness dele: próximo passo, com medição antes.
- **Retomada injetada no `SessionStart` ou `PostCompact`.** O `aviso-plano` já devolve a linha
  `retomar` a cada gravação; injetar em toda sessão custa contexto sem medição que o justifique.
- **Orçamento de tokens por onda.** Nenhum runtime expõe teto de tokens por subagente; o freio
  mecânico disponível é o de turnos, e a conta se confere depois com o `medir-consumo.py`.
- **Configuração V2 do OpenCode.** A documentação nova trata `permission` e `tools` como legado;
  o `navegador` do kit ainda usa `permission`. Vigiar quando os projetos migrarem.

## 5. Propagação

| Peça | Instalação (`COMO-REPLICAR`) | Atualização (`ATUALIZAR`) |
|---|---|---|
| `claude/hooks/aviso-plano.py` e o teste | `cp`, `chmod` e item 7 do checklist | Cópia direta no passo 2, `chmod` no 3, teste no fim |
| Registro do hook e `allow` | Vêm no `claude/settings.json` do kit | Linha do `settings.json` na tabela do passo 4 |
| Teto de turnos | Vem nos agentes do kit | Linha nova no passo 4: acrescentar no frontmatter, sem copiar o arquivo, que é instância |
| `fixtures/plano/` | `cp -r "$K/fixtures"` | Cópia direta comparada por pasta, com `diff -rq` |
| Regras novas do validador | Cópia direta | Cópia direta, junto das fixtures |

## 6. Verificação

- `sh verificar.test.sh`: 70 casos, zero falhas; `python3 claude/hooks/aviso-plano.test.py`: 18
  casos, zero falhas.
- Mutação: cada regra nova desligada deixa o harness vermelho.
- Cópia mínima em layout de projeto (`spec/_fontes/`, `.claude/hooks/`): harness e teste do hook
  verdes.
- Atualização simulada: projeto com as fixtures da versão anterior sai `DEFASADO` na comparação,
  fica igual ao kit depois da cópia, e uma fixture que sobrou aparece no `diff -rq`.

## 7. Rollback

Tudo é texto versionado no kit. Projeto que já recebeu a peça a remove apagando o hook e o teste,
a entrada `Write|Edit|MultiEdit` do `PostToolUse` e as linhas de teto dos agentes; o validador
volta pela cópia direta da versão anterior, junto das fixtures dela.
