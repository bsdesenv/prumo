# Cache de contexto: o que a instalação do kit organiza, mede e avisa

> 26/11/2026 · kit `prumo` · status: concluído em 04/12/2026, as 7 tarefas têm peça no kit: preço único no `precos.json` (lido pelo medidor, pelo statusline e pelos avisos), TTL real no `aviso-contexto.py`, número nativo no `statusline.py`, taxa de acerto no `medir-consumo.py`, aviso de `PROMPT_CACHING` no `aviso-consumo.py`, o `verificar-preambulo.sh` e a seção do cache na `DOCUMENTACAO`

**Resumo**

- O kit não implementa cache. O Claude Code e os provedores do OpenCode cacheiam sozinhos, por prefixo.
- O papel do kit tem três partes:
  - não quebrar o prefixo;
  - medir certo;
  - avisar quando algo desliga o cache.
- A instalação de hoje está limpa:
  - nenhuma skill troca de modelo;
  - nada desliga o cache;
  - nenhum MCP entra no meio da sessão.
- Os medidores, porém, erram:
  - o preço está em três cópias, que já divergem;
  - o statusline cobra a gravação de 1 h a 1,25×;
  - o aviso de pausa usa um TTL fixo de 60 min.
- A proposta organiza a instalação em quatro camadas por estabilidade. Ela traz:
  - uma fonte única de preço;
  - o número nativo do Claude Code onde ele existe;
  - um portão para o preâmbulo;
  - um aviso de configuração no início da sessão;
  - a taxa de acerto por balde no medidor;
  - um capítulo único na documentação.
- São 7 tarefas em 3 ondas: 4 do `mecanico` e 3 do `pleno`. A spec do produto não muda.

## 1. O problema

### P1. Preço em três cópias, já divergentes

- `claude/statusline.py:22-24` — só tem `claude-opus-5`, `claude-sonnet-5` e `claude-haiku-4-5`.
- `claude/statusline.py:73` — modelo fora da tabela cai em US$ 5/25.
- `claude/medir-consumo.py:60-68` — tem a própria tabela de oito modelos, separada das outras duas.
- `claude/hooks/aviso-contexto.py:25-33` — só tem o preço de entrada.
- Nenhuma das três cópias diz de onde veio o número nem quando ele foi conferido.

### P2. O statusline calcula o que o Claude Code já entrega, e calcula errado

- `claude/statusline.py:74` — leitura a 0,1× e gravação a 1,25×, fixas.
- Na assinatura, a conversa principal grava com TTL de 1 h, a 2×. O statusline subestima essa gravação em 37,5%.
- No Opus 5.5 e no Sonnet 5.5 a leitura custa 0,05×. Nesses modelos o statusline superestima a leitura, que é o maior volume da sessão.
- O Claude Code já manda ao statusline dois campos:
  - `cost.total_cost_usd`, calculado no cliente a preço de tabela;
  - `prompt_cache`, com o vencimento do cache.

### P3. O aviso de pausa erra o TTL

- `claude/hooks/aviso-contexto.py:35` — o texto diz sempre "60 min". Com API key, ou acima do limite do plano, a conversa principal grava com TTL de 5 min.
- `claude/hooks/aviso-contexto.py:63` — uma única gravação de 1 h no transcrito faz o aviso assumir 1 h para sempre. A sessão que caiu para 5 min continua estimada a 2× e "60 min".
- `claude/medir-consumo.py:456-457` — já faz certo: o TTL vem da última gravação.

### P4. O conhecimento de cache está espalhado

- `DOCUMENTACAO.md:798-933` — capítulo 13.
- `COMO-REPLICAR.md:467` — o `CLAUDE.md` entra em toda chamada.
- `spec/templates/operacao-barata.md:68-118` — de onde saem os números.
- `CHANGELOG.md:97-102` — retirada do aviso de cache vencido.
- Nenhum deles organiza o tema por camada da instalação.
- Nenhum diz o TTL de cada balde nem lista o que quebra o cache.

### P5. Nada na instalação confere o que quebra ou desliga o cache

- Hoje está limpo:
  - nenhuma skill tem `model:`;
  - nenhum settings tem `DISABLE_PROMPT_CACHING`, `opusplan` ou `ENABLE_TOOL_SEARCH`.
- Nada garante que continue limpo. Um projeto que ganha uma skill com `model:`, ou que desliga o tool search com MCP ativo, perde o cache sem aviso.
- Ninguém mede o preâmbulo antes de ele custar:
  - `verificar-documentacao.sh:157` lê o `CLAUDE.md` só para conferir os números declarados;
  - nenhum verificador mede bytes.

### P6. A taxa de acerto não é medida

- `claude/medir-consumo.py:327-333` — já atribui causa à regravação, por heurística.
- O medidor não dá a taxa de acerto por balde (conversa principal e subagentes), não alerta quando ela cai e não recomenda TTL.
- O OpenCode não é medido: o medidor lê só transcritos do Claude Code.

### P7. As regras de sessão que decidem o cache não estão no kit

- Estas ações regravam o contexto inteiro, e nenhuma tem regra escrita:
  - trocar de modelo no meio da sessão;
  - rodar `/compact` fora de pausa;
  - atualizar o kit ou o MCP no meio da sessão;
  - retomar um subagente frio;
  - lançar N agentes iguais juntos.
- No `CLAUDE.md`, só existe a regra "uma tarefa, uma sessão".

## 2. O que a pesquisa diz

### Mecanismo (API da Anthropic)

- O cache é por prefixo exato, na ordem ferramentas → system → mensagens. Um byte diferente invalida tudo dali para frente.
- O preço de leitura e de gravação:
  - leitura: cerca de 0,1× da entrada — 0,05× no Opus 5.5 e no Sonnet 5.5;
  - gravação: 1,25× com TTL de 5 min, 2× com TTL de 1 h.
- A gravação se paga em 2 chamadas no TTL de 5 min e em 3 chamadas no de 1 h. Cada leitura renova o TTL.
- Limites do mecanismo:
  - no máximo 4 marcadores de cache;
  - a busca para trás olha 20 blocos;
  - o prefixo mínimo cacheável é de 512 tokens nos modelos 5.x.
- Pedidos simultâneos não compartilham cache: a entrada só fica legível quando a primeira resposta começa a sair.

### Claude Code

- **Três camadas:**
  - system prompt e ferramentas;
  - contexto do projeto: `CLAUDE.md`, memória automática e regras sem `paths`;
  - conversa.
- **TTL por balde:**
  - conversa principal: 1 h na assinatura dentro do limite do plano; senão, 5 min;
  - subagente, fork, compactação e workflow: 5 min.
- **Como mudar o TTL (v2.1.242+):**
  - conversa principal: `promptCacheTtl` ou `CLAUDE_CODE_PROMPT_CACHE_TTL`;
  - o resto: `subagentPromptCacheTtl` ou `CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL`.
- **Invalida o cache:**
  - trocar de modelo, o que inclui o `opusplan`, o fallback e o campo `model` de skill;
  - trocar o esforço, exceto no Opus 5.5, no Sonnet 5.5 e no Haiku 5.5;
  - ligar ou desligar o modo rápido;
  - mudar MCP ou ferramentas sem tool search;
  - negar ferramenta pelo nome sem tool search;
  - rodar `/compact`;
  - cortar imagens;
  - atualizar o Claude Code.
- **Não invalida:**
  - editar arquivos;
  - editar o `CLAUDE.md` no meio da sessão, porque ele só é lido no início;
  - trocar o modo de permissão ou o estilo de saída;
  - usar skills e comandos, porque eles são anexados;
  - rodar `/recap` e `/rewind`;
  - abrir subagente.
- **Tool search:** por padrão, as ferramentas MCP são adiadas (`ENABLE_TOOL_SEARCH`). O valor `false` carrega tudo no início.
- **Pausa longa:** no TTL de 1 h, o Claude Code pode compactar sozinho uma conversa parada (`idleCompaction`, v2.1.290+).
- **Como medir:**
  - o `/usage` traz a linha "Prompt cache (main)";
  - o statusline recebe `prompt_cache` (v2.1.251+, com `expires_at`), `current_usage` e `cost.total_cost_usd`.

### Prática de quem faz agente em produção

- **Time do Claude Code (Thariq Shihipar, 30/04/2026):**
  - a ordem é "static content first, dynamic content last";
  - uma atualização vai em `<system-reminder>` na mensagem seguinte, e o system prompt não é editado;
  - nenhuma ferramenta entra ou sai no meio da sessão: o plan mode é uma ferramenta, e o tool search manda stubs fixos;
  - a compactação reusa o prefixo exato;
  - trocar de modelo no meio custa mais do que deixar o modelo caro responder; para mudar de modelo, usa-se um subagente com mensagem de passagem;
  - "Monitor your cache hit rate like you monitor uptime".
- **Manus:**
  - a taxa de acerto do KV-cache é "the single most important metric";
  - o prefixo não leva timestamp, e o contexto só cresce no fim;
  - a serialização é determinística;
  - ferramenta se mascara, em vez de ser removida.
- **arXiv 2601.06007:**
  - cachear só o system prompt é a estratégia mais consistente;
  - conteúdo dinâmico e resultado de ferramenta ficam fora do prefixo;
  - o conjunto de ferramentas fica estável;
  - o tamanho do prompt pesa mais que o número de ferramentas;
  - a medida vale na carga do próprio projeto.

### Provedores do OpenCode

- **DeepSeek:**
  - cache automático por prefixo, de melhor esforço;
  - campos `prompt_cache_hit_tokens` e `prompt_cache_miss_tokens`.
- **Z.ai (GLM):**
  - cache automático, com o token em cache mais barato;
  - campo `prompt_tokens_details.cached_tokens`;
  - a doc avisa: "minor formatting differences may affect cache".
- **opencode (branch `dev`, conferida em 26/11/2026):**
  - `packages/ai/src/cache-policy.ts:28-35` — marca ferramentas, system e a última mensagem, com teto de 4 marcadores;
  - `packages/ai/src/cache-policy.ts:118-127` — no system, marca a primeira e a última parte;
  - `packages/core/src/session/cwd-instructions.ts:32,113` — lê o `AGENTS.md` primeiro e usa o `CLAUDE.md` só como substituto.

## 3. A proposta numa tabela

| Camada | Entra | O que o kit instala | Regra | Quem garante |
|---|---|---|---|---|
| 0. Runtime | em toda chamada; fixa ao abrir a sessão | `settings.json`, `.mcp.json`, `opencode.json` | nada muda no meio; MCP mínimo, com tool search; nada desliga o cache | aviso no início da sessão (T-005) |
| 1. Preâmbulo | em toda chamada; lido no início | `CLAUDE.md`/`AGENTS.md`, agentes, descrições de skill, índice da memória | só o que muda decisão em toda chamada; orçamento de bytes; skill sem `model:` | portão (T-006) e `PREAMBULO` do medidor |
| 2. Sob demanda | quando é lido; anexado ao fim | `spec/*.md`, corpo das skills, `docs/`, `references/` | ponteiro na camada 1, conteúdo aqui; lido uma vez | regra "um blob por vez", que já existe |
| 3. Volátil | anexado como mensagem | saída de hook, medição, data, estado | só anexa; curto; vai ao humano por `systemMessage` quando o modelo não precisa | hooks atuais, que já só anexam |

Onde mora cada regra nova:

1. Regra que vale no momento de uma decisão vira aviso de hook naquele momento (camada 3).
2. Regra que o humano executa vai para a documentação.
3. A camada 1 só cresce com o que muda decisão em toda chamada.

## 4. As escolhas, com as alternativas

### 4.1 Cache fica no ambiente de IA, fora da spec do produto

- **Escolha:**
  - `spec/produto.md`, `regras.md` e `convencoes.md` não falam de cache;
  - o kit trata do assunto na documentação, nos hooks, no portão e no medidor.
- **Por quê:** o cache muda quando o runtime muda. O produto não muda com o runtime.
- **Descartada:** regra de cache em `spec/regras.md`. Ela mistura ferramenta com domínio e envelhece a cada versão do Claude Code.

### 4.2 Quatro camadas por estabilidade

- **Escolha:** a tabela da §3.
- **Por quê:**
  - é a ordem do próprio Claude Code: "static content first, dynamic content last";
  - é o mesmo ponto de corte do estudo arXiv 2601.06007.
- **Descartada:** escrever as regras de sessão no `CLAUDE.md`.
  - o preâmbulo de todo agente cresceria;
  - o modelo nem executa essas regras, porque quem troca de modelo é o humano.

### 4.3 Uma fonte de preço, e número nativo onde ele existe

- **Escolha:**
  - `claude/precos.json` no kit vira `.claude/precos.json` no projeto, com os campos `fonte` (URL) e `conferido_em`;
  - por modelo, a tabela traz entrada, saída e leitura, em US$/MTok;
  - no topo, os multiplicadores de gravação: 1,25 para 5 min e 2,0 para 1 h;
  - o modelo é buscado pelo ID exato, sem o sufixo de data (`-AAAAMMDD`) nem o de contexto (`[1m]`);
  - modelo fora da tabela tem custo desconhecido, mostrado como `?`; ele nunca recebe um preço chutado, nem o de um modelo vizinho;
  - o `medir-consumo.py` e o `aviso-contexto.py` usam a tabela;
  - o statusline usa `cost.total_cost_usd` e `prompt_cache`, que o Claude Code já manda, e deixa de ter tabela.
- **Os valores**, em US$/MTok, conferidos em 26/11/2026 na skill `claude-api` (`shared/models.md`):

| Modelo | Entrada | Saída | Leitura de cache |
|---|---|---|---|
| `claude-opus-5-5` | 4 | 20 | 0,20 |
| `claude-opus-5` | 5 | 25 | 0,50 |
| `claude-sonnet-5-5` | 2 | 10 | 0,10 |
| `claude-sonnet-5` | 2 | 10 | 0,20 |
| `claude-haiku-5-5`, prompt de até 100k tokens | 0,10 | 0,50 | 0,01 |
| `claude-haiku-5-5`, prompt acima de 100k tokens | 0,50 | 2,50 | 0,05 |
| `claude-haiku-4-5` | 1 | 5 | 0,10 |

- **Sobre a tabela:**
  - a gravação custa 1,25× a entrada no TTL de 5 min e 2× no de 1 h, em todos os modelos;
  - no Haiku 5.5, a faixa sai do prompt da chamada (entrada + leitura + gravação de cache); hoje o medidor cita a segunda faixa só em comentário (`claude/medir-consumo.py:56-58`), e a T-001 passa a aplicá-la;
  - toda linha traz a leitura explícita; sai a regra de hoje que dá 0,1× da entrada à leitura vazia (`claude/medir-consumo.py:127`).
- **Por quê:**
  - o Claude Code já sabe o preço da própria versão;
  - os dois scripts que precisam de tabela passam a ler uma só;
  - JSON se lê de qualquer linguagem.
- **Descartadas:**
  - um `precos.py` importado pelos três: os scripts moram em pastas diferentes, e o hook teria de mexer no `sys.path`;
  - manter as três tabelas e conferir com teste: continuariam sendo três lugares para atualizar.

### 4.4 TTL: o kit não muda o padrão; ele mede e recomenda

- **Escolha:**
  - a instalação não grava `promptCacheTtl` nem `subagentPromptCacheTtl`;
  - o medidor conta as regravações por pausa em cada balde;
  - o parecer `consumo` recomenda trocar o TTL só quando a conta fecha.
- **A conta.** Variáveis:
  - C = tokens do contexto;
  - n = tokens novos gravados por turno;
  - r = multiplicador de leitura, de 0,025 a 0,1.
- **A conta.** Passos:
  1. Com 1 h, cada turno paga 0,75 × n a mais, porque 2 − 1,25 = 0,75.
  2. Cada pausa entre 5 e 60 min que o TTL de 1 h cobre deixa de regravar o contexto. Ela economiza (1,25 − r) × C ≈ 1,2 × C.
  3. Portanto, 1 h compensa quando há pelo menos uma pausa dessas a cada K ≈ 1,6 × C ÷ n turnos.
  4. Exemplo: com C = 100k e n = 3k, K ≈ 53. Uma pausa de café a cada 50 turnos já paga o TTL de 1 h.
- **Por quê:**
  - a conta mostra que o padrão do Claude Code acerta o caso comum;
  - a conversa principal tem pausa humana, e por isso usa 1 h;
  - o subagente roda sem pausa, e por isso usa 5 min;
  - a troca só se justifica com medida, por exemplo numa sessão com API key e muitas pausas entre 5 e 60 min.
- **Descartadas:**
  - 1 h em tudo: o subagente pagaria 2× em toda gravação, e quase nunca é retomado;
  - 5 min na conversa principal: ela perderia o contexto inteiro em toda pausa.

### 4.5 Portão do preâmbulo

- **Escolha:** o `verificar-preambulo.sh` vira uma nova etapa do `verificar-entrega.sh`. Ele falha quando:
  - o `CLAUDE.md`, somado aos arquivos que ele importa por `@`, passa de 6 KB (hoje tem 4,5 KB);
  - uma descrição de skill ou de agente passa de 600 B (a maior hoje tem 454 B);
  - o corpo de um agente passa de 5 KB (o maior hoje tem 3,9 KB);
  - uma skill ou um comando tem `model:`.
- **O orçamento:**
  - é 1,3 × o maior caso de hoje no projeto de referência;
  - mora no topo do script;
  - o `verificar-entrega.sh` do projeto pode passar outro número por argumento;
  - o teste monta os casos num diretório temporário.
- **Por quê:**
  - o medidor já mede o `PREAMBULO`, mas só em tempo de execução, depois que ele já custou;
  - o portão pega a regressão antes;
  - o caso de 18 KB citado em `COMO-REPLICAR.md:467` não passaria.
- **Descartada:** lint de conteúdo volátil, como data e versão, no `CLAUDE.md`.
  - o arquivo é lido uma vez por sessão, então uma data nele só custa a reutilização do cache entre sessões, que é de poucos KB;
  - o motivo real para tirar a data é que ela envelhece, e isso já é regra: "o que não muda decisão mora na spec/".

### 4.6 Aviso de configuração no início da sessão

- **Escolha:** o `aviso-consumo.py` (SessionStart) ganha uma linha de `systemMessage` para cada item abaixo:
  - `DISABLE_PROMPT_CACHING` e as variantes `_HAIKU`, `_SONNET` e `_OPUS`;
  - `ENABLE_TOOL_SEARCH=false`: os conectores do claude.ai vêm ligados por padrão, então quase toda sessão tem MCP, e o aviso não tenta detectá-lo;
  - `model` igual a `opusplan`.
- **Como funciona:**
  - lê o ambiente e os campos `env` e `model` dos settings de usuário, de projeto e local;
  - com a configuração limpa, não diz nada.
- **Por quê:**
  - esses itens desligam ou quebram o cache em silêncio;
  - `systemMessage` chega ao humano, que é quem corrige, e não custa token ao modelo.
- **Descartadas:**
  - pôr o aviso no `aviso-travas.py`: ele cuida de segurança, e misturar os dois assuntos confunde o aviso;
  - bloquear a sessão: a escolha pode ser consciente.

### 4.7 Taxa de acerto como sinal de saúde

- **Escolha:** o `medir-consumo.py` passa a dar três coisas:
  - a taxa de acerto por balde (conversa principal e subagentes), calculada como leitura ÷ (leitura + gravação + entrada sem cache);
  - a causa de cada regravação inteira: pausa acima do TTL, troca de modelo, troca de versão do Claude Code, compactação ou desconhecida;
  - a recomendação de TTL, pela conta da §4.4.
- **O alerta:**
  - o parecer `consumo` alerta quando a taxa da conversa principal cai abaixo de um piso;
  - o `pleno` decide o piso com as sessões já medidas.
- **Por quê:** o time do Claude Code e o Manus tratam essa taxa como a métrica principal.
- **Descartada:** confiar só no `/usage`. Ele mostra só a conversa principal, e só a sessão corrente.

### 4.8 opencode: estabilidade sem configuração

- **Escolha:**
  - o kit não põe opção de cache no `opencode.json`;
  - o kit garante o mesmo que na camada 1: `AGENTS.md` (symlink do `CLAUDE.md`) pequeno e estável, agentes sem conteúdo volátil e MCP mínimo.
- **Por quê:**
  - o DeepSeek e o GLM cacheiam sozinhos, por prefixo;
  - o OpenCode já marca ferramentas, system e a última mensagem nos provedores que pedem marcador.
- **Descartada:** medir o OpenCode agora. O formato interno de sessão dele muda entre versões. A medição fica para outro plano (§11).

## 5. O dia a dia

| Momento | O que acontece |
|---|---|
| Instalar ou atualizar o kit | o `precos.json` chega junto; o portão mede a camada 1 |
| Abrir a sessão | se algo desliga o cache, sai uma linha para o humano; com a configuração limpa, nada |
| Durante a sessão | o statusline mostra o custo calculado pelo Claude Code e o vencimento do cache; o aviso de pausa usa o TTL real, 5 ou 60 min |
| Parecer de consumo | taxa de acerto da conversa principal e dos subagentes; regravações com causa; recomendação de TTL só quando a conta fecha |

## 6. Regras de sessão (vão para a documentação, não para o preâmbulo)

1. Modelo e esforço se escolhem ao abrir a sessão.
   - Trocar de modelo no meio regrava o contexto inteiro no modelo novo.
   - Trocar o esforço não regrava no Opus 5.5, no Sonnet 5.5 nem no Haiku 5.5.
2. Para usar um modelo mais barato numa parte do trabalho, abra um subagente novo, e não use `/model`.
   - Use fork só quando a tarefa precisa do contexto do pai.
   - O fork lê o cache do pai, mas roda no modelo do pai.
3. Use `/clear` entre tarefas.
   - Use `/compact` só em pausa natural, porque ele regrava também o contexto do projeto.
   - `/rewind` não regrava.
4. Atualize kit, MCP, plugin e Claude Code entre sessões.
   - Editar o `CLAUDE.md` no meio da sessão não quebra o cache.
   - A edição só vale na sessão seguinte.
5. Um subagente parado há mais de 5 min está frio.
   - Retomá-lo regrava o contexto dele.
   - Um agente novo com prompt curto costuma sair mais barato.
6. N agentes iguais lançados juntos gravam N vezes o mesmo prefixo.
   - Isso só pesa no `pleno` ou no Opus, com prompt grande.
   - No Haiku 5.5, a diferença é de centavos.
7. No TTL de 1 h, o Claude Code pode compactar sozinho uma conversa longa que ficou parada (`idleCompaction`).
   - O aviso de pausa mostra quanto custa voltar.

## 7. Execução

### Critérios de aceite

#### AC-001 — Preço numa fonte só (P1)

- O medidor e o aviso de pausa leem o mesmo `.claude/precos.json`, que traz `fonte` e `conferido_em`.
- O statusline não tem tabela de preço própria.
- Modelo fora da tabela aparece como `?`, sem preço chutado.

#### AC-002 — Statusline com o custo do Claude Code (P2)

- O custo exibido é o `cost.total_cost_usd` que o Claude Code manda.
- Entrada sem o campo mostra `?` e não quebra a linha.

#### AC-003 — Aviso de pausa com o TTL real (P3)

- O TTL e o multiplicador de regravação vêm da última gravação do transcrito: 5 min e 1,25×, ou 60 min e 2×.

#### AC-004 — Aviso do que desliga o cache (P5)

- No início da sessão, cada item da §4.6 gera uma linha de `systemMessage`.
- Com a configuração limpa, não sai nada.

#### AC-005 — Portão do preâmbulo (P5)

- O `verificar-entrega.sh` reprova o preâmbulo acima do orçamento da §4.5 e a skill com `model:`, citando o arquivo.

#### AC-006 — Taxa de acerto e causa da regravação (P6)

- O medidor dá a taxa de acerto por balde, a causa de cada regravação inteira e a recomendação de TTL da §4.4.

#### AC-007 — Um capítulo de cache (P4, P7)

- A documentação do kit tem um capítulo com as quatro camadas, o TTL por balde, o que quebra o cache e as regras da §6.
- Os outros documentos apontam para ele, sem repetir número.

### Ondas

1. Onda 1: T-001 e T-005.
2. Onda 2: T-002, T-003, T-004 e T-006.
3. Onda 3: T-007.

Cada tarefa vira um commit no kit. O CHANGELOG entra na T-007.

### Grafo de execução

```plano
limite: 4
justificativa: a onda 2 tem quatro tarefas em arquivos disjuntos, e quatro é o que a sessão revisa de uma vez
parada: teste vermelho para a fila; mudança no formato do precos.json replaneja; 2 tentativas por tarefa

### T-001 — Tabela única de preços [pendente]
- refs: AC-001
- depende: -
- escreve: claude/precos.json, claude/medir-consumo.py, claude/medir-consumo.test.py, maquina.json
- possui: TabelaPrecos
- le: -
- contexto: docs/plans/261126-cache-de-contexto.md, claude/medir-consumo.py
- prova: o precos.json traz os valores da seção 4.3, fonte e conferido_em; o medir-consumo.py usa só ele; Sonnet 5.5 sai a 2/10 com leitura 0,10; modelo fora da tabela sai como custo desconhecido, sem cair no preço de um vizinho; Haiku 5.5 com prompt acima de 100k sai a 0,50/2,50/0,05; o teste cobre os quatro casos
- verifica: python3 claude/medir-consumo.test.py
- executor: mecanico

### T-005 — Aviso do que desliga o cache [pendente]
- refs: AC-004
- depende: -
- escreve: claude/hooks/aviso-consumo.py, claude/hooks/aviso-consumo.test.py
- possui: AvisoConfiguracao
- le: @SettingsClaudeCode
- contexto: docs/plans/261126-cache-de-contexto.md, claude/hooks/aviso-consumo.py
- prova: DISABLE_PROMPT_CACHING e variantes, ENABLE_TOOL_SEARCH=false e model opusplan geram uma linha de systemMessage cada; configuração limpa não gera nada; nada vai para additionalContext
- verifica: python3 claude/hooks/aviso-consumo.test.py
- executor: mecanico

### T-002 — Aviso de pausa com o TTL real [pendente]
- refs: AC-001, AC-003
- depende: T-001
- escreve: claude/hooks/aviso-contexto.py, claude/hooks/aviso-contexto.test.py
- possui: AvisoPausa
- le: TabelaPrecos, @TranscritoClaudeCode
- contexto: docs/plans/261126-cache-de-contexto.md, claude/hooks/aviso-contexto.py
- prova: o TTL vem da última gravação; 5 min dá mensagem com 5 min e 1,25x; 1 h dá 60 min e 2x; sessão que caiu de 1 h para 5 min volta a 5 min; o teste cobre os três casos
- verifica: python3 claude/hooks/aviso-contexto.test.py
- executor: mecanico

### T-003 — Statusline com o número nativo [pendente]
- refs: AC-001, AC-002
- depende: T-001
- escreve: claude/statusline.py, claude/statusline.test.py
- possui: LinhaStatusline
- le: TabelaPrecos, @EntradaStatusline
- contexto: docs/plans/261126-cache-de-contexto.md, claude/statusline.py
- decidir: quais números do statusline atual têm campo nativo (cost.total_cost_usd, prompt_cache, context_window) e o que fica sem ele; se o vencimento do cache cabe na linha
- prova: o custo exibido é o cost.total_cost_usd da entrada; statusline.py sem tabela de preço própria; entrada sem o campo mostra ? em vez de quebrar
- verifica: python3 claude/statusline.test.py
- executor: pleno

### T-004 — Taxa de acerto e causa da regravação [pendente]
- refs: AC-006
- depende: T-001
- escreve: claude/medir-consumo.py, claude/medir-consumo.test.py, spec/consumo/SKILL.md
- possui: SaidaMedidor
- le: @TranscritoClaudeCode
- contexto: docs/plans/261126-cache-de-contexto.md, claude/medir-consumo.py
- decidir: como a heurística de causa (medir-consumo.py:327-333) passa a separar pausa, troca de modelo, troca de versão e compactação com os campos do transcrito; o piso e a janela do alerta de taxa de acerto da conversa principal
- prova: a saída traz a taxa de acerto da conversa principal e dos subagentes, cada regravação inteira com causa e a recomendação de TTL da seção 4.4; transcritos sintéticos cobrem as cinco causas
- verifica: python3 claude/medir-consumo.test.py
- executor: pleno

### T-006 — Portão do preâmbulo [pendente]
- refs: AC-005
- depende: T-001
- escreve: verificar-preambulo.sh, verificar-preambulo.test.sh, verificar-entrega.sh, verificar-entrega.test.sh, maquina.json
- possui: OrcamentoPreambulo
- le: -
- contexto: docs/plans/261126-cache-de-contexto.md, verificar-entrega.sh
- prova: o projeto de referência passa; CLAUDE.md acima de 6 KB somando os imports, descrição acima de 600 B, corpo de agente acima de 5 KB e skill com model: falham citando o arquivo; o verificar-entrega.sh chama a etapa
- verifica: sh verificar-preambulo.test.sh
- executor: mecanico

### T-007 — Capítulo único de cache na documentação [pendente]
- refs: AC-007
- depende: T-002, T-003, T-004, T-005, T-006
- escreve: DOCUMENTACAO.md, COMO-REPLICAR.md, ATUALIZAR.md, CHANGELOG.md, spec/templates/operacao-barata.md, spec/templates/ambiente-ia.md, spec/templates/roteamento.md, spec/analyze/SKILL.md
- possui: CapituloCache
- le: TabelaPrecos, AvisoPausa, LinhaStatusline, SaidaMedidor, AvisoConfiguracao, OrcamentoPreambulo
- contexto: docs/plans/261126-cache-de-contexto.md, DOCUMENTACAO.md
- decidir: onde cada trecho atual sobre cache passa a morar sem repetir número; o que sai do operacao-barata.md para ele não crescer
- prova: um capítulo explica as quatro camadas, o TTL por balde, o que quebra o cache e as regras da seção 6; COMO-REPLICAR.md e operacao-barata.md apontam para ele; operacao-barata.md não cresce em bytes; toda doc do kit que cita statusline, avisos, medidor, preço ou preâmbulo bate com o comportamento novo; todos os harnesses do kit passam
- verifica: sh testar.sh
- executor: pleno
```

**Executor:**

- No Claude Code, o `mecanico` roda no Claude Haiku 5.5 e o `pleno` no Claude Sonnet 5.5. A sessão principal revisa cada onda.
- No OpenCode, os mesmos papéis rodam no DeepSeek V4.1 Flash e no GLM 5.3.

## 8. Controle: o que se mede

- **Preço:**
  - o custo do statusline é igual ao `cost.total_cost_usd` da entrada (teste da T-003);
  - modelo fora do `precos.json` aparece como `?` no parecer, e isso é o sinal para atualizar a tabela.
- **Cache:** a taxa de acerto da conversa principal e dos subagentes, por dia, e as regravações inteiras por causa (T-004).
- **Preâmbulo:**
  - os bytes da camada 1 e do corpo de cada agente, no portão (T-006);
  - o `PREAMBULO` medido, no parecer.
- **Ruído:** com a configuração limpa, não sai aviso nenhum (teste da T-005).

## 9. Riscos

| Risco | Mitigação |
|---|---|
| Um campo nativo do statusline muda de nome numa versão do Claude Code | entrada sem o campo mostra `?`; o teste cobre esse caso |
| O `precos.json` envelhece | `conferido_em` na tabela; modelo desconhecido vira `?`, e não recebe preço chutado |
| O orçamento do portão trava um `CLAUDE.md` legítimo | o número mora no topo do script; o projeto passa outro por argumento |
| A heurística de causa erra | "desconhecida" é uma causa válida; o parecer mostra as linhas para o humano julgar |
| O aviso de configuração vira ruído | só `systemMessage`, só quando há problema, uma linha por item |

## 10. Rollback

- Cada tarefa é um commit no kit. Reverter o commit devolve o comportamento anterior.
- O portão sai tirando a etapa do `verificar-entrega.sh`.

## 11. Fora do escopo

- **Medir o consumo do OpenCode:** é a lacuna da P6. Fica para o próximo plano, com a decisão sobre a fonte dos dados.
- **Hook que avisa ao retomar um subagente frio:** a regra 5 da §6 fica na documentação até existir uma fonte confiável da última atividade do agente.
- **Mudar o TTL padrão na instalação:** ver §4.4.
- **Preço negociado (`modelPricing` do Claude Code):** o kit usa o preço de lista.
- **Lint de conteúdo volátil no `CLAUDE.md`:** ver §4.5.
- **Escalonar o lançamento de agentes em paralelo:** ver a regra 6 da §6.
- **Achado lateral, que não é de cache:**
  - no projeto de referência, o `settings.local.json` habilita três servidores MCP que o `.mcp.json` não declara;
  - o `CLAUDE.md` diz "nenhum";
  - hoje isso é inerte, mas vale conferir se vem do modelo do kit.

## Fontes

- [Prompt caching — Claude Code](https://code.claude.com/docs/en/prompt-caching)
- [Environment variables — Claude Code](https://code.claude.com/docs/en/env-vars)
- [Status line — Claude Code](https://code.claude.com/docs/en/statusline)
- Skill `claude-api` do Claude Code: `shared/prompt-caching.md` e `shared/models.md`
- [Lessons from building Claude Code: Prompt caching is everything](https://claude.dev/blog/lessons-from-building-claude-code-prompt-caching-is-everything/) — Thariq Shihipar, 30/04/2026
- [Context Engineering for AI Agents: Lessons from Building Manus](https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus)
- [arXiv 2601.06007](https://arxiv.org/abs/2601.06007)
- [DeepSeek — Context Caching](https://api-docs.deepseek.com/guides/kv_cache)
- [Z.ai — Context Caching](https://docs.z.ai/guides/capabilities/cache)
- [opencode — `packages/ai/src/cache-policy.ts`, branch `dev`](https://github.com/anomalyco/opencode/blob/dev/packages/ai/src/cache-policy.ts)
