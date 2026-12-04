# Plano 1: travas que barram em qualquer falha

> 19/11/2026 · kit `prumo` · status: concluído em 19/11/2026, o plano registra "Plano concluído" (seção 9) e o `safety-net.sh` barra sem `python3` (`pecas/claude/hooks/safety-net.sh:58`)
> Plano 1 de 5 do [programa](191126-programa-kit-compartilhavel.md). Pronto quando: nenhuma falha de
> trava deixa o comando passar, nos dois runtimes; a trava desligada é avisada ao usuário; e um
> projeto instalado e um atualizado provam isso. Versão: v1.4.0, minor porque leva junto o que já está
> em "Não lançado" desde a v1.3.0 (o medidor que reparte o Read por agente).

## 1. Onde está hoje

Trava que falha calada parece cobertura: a regra é do próprio kit. Hoje ela é violada por estes
caminhos:

| # | Falha | O que acontece | Onde |
|---|---|---|---|
| 1 | Falta `python3` | O `safety-net.sh` não lê o comando, que sai vazio, e libera | `claude/hooks/safety-net.sh:638-647` |
| 2 | Entrada que não é JSON | O parser engole a exceção, e o caso 1 se repete | `safety-net.sh:31-37` e `:638-647` |
| 3 | Script que sai com código diferente de 0 e 2 (bash ausente, sem permissão de execução, erro interno) | O Claude Code só barra no 2, como o próprio hook registra, e executa o comando | `safety-net.sh:16`; comando do `PreToolUse` no `claude/settings.json` |
| 4 | `trava-pleno` sem `python3` ou com exceção | O `Agent` roda sem a trava | `claude/settings.json`, comando `python3 .../trava-pleno.py` |
| 5 | O plugin do OpenCode não consegue rodar o script | Registra o erro e libera | `opencode/plugins/safety-net.js:49-51` |
| 6 | O plugin recebe código diferente de 2 | Libera | `safety-net.js:86` |
| 7 | `trava-pleno` no plugin sem `python3` | Cai no caso 5 | `safety-net.js:76` |
| 8 | Trava de commit desligada: `core.hooksPath` fora de `spec/_fontes/hooks`, ou hook sem permissão de execução | O git não roda o hook, ou o ignora com uma dica, e o commit passa | `git config` do clone |
| 9 | Projeto instalado com o comando antigo no `settings.json` | O `atualizar.py` dá como ligado "o mesmo evento chamando a peça, em qualquer formato de comando", e a forma antiga fica | `atualizar.py`, `hooks_sem_fiacao` |
| 10 | Timeout do hook | A conferir na fonte | Doc do Claude Code |
| 11 | opencode na 2.x | O plugin não carrega, e a trava some sem erro | O `atualizar.py` já acusa |

E uma trava que barra o que não deve: no macOS, o `stat -c` do `spec-acompanha` devolve 0 e, com a
spec fora do git, o commit é barrado mesmo com a spec atualizada (`hooks/spec-acompanha:106`).

## 2. Decisões

1. **Código diferente de 0 é bloqueio, em todo caminho de trava.** No Claude Code, o hook do
   `safety-net` e o da `trava-pleno` ganham `"onFailure": "block"`, que barra quando o hook não
   inicia, sai com código diferente de 0 e 2, estoura o tempo ou devolve JSON inválido. Era
   `|| exit 2` no comando; a fonte (entrega 1) trouxe o campo, que cobre também o tempo e o JSON, e o
   `|| exit 2` saiu antes de entrar. Requer o Claude Code 2.1.295 ou mais novo. No plugin, erro ao
   rodar o script, código diferente de 0 e JSON quebrado lançam erro, que é como o OpenCode barra a
   ferramenta.
2. **O `safety-net.sh` barra sem `python3` e com entrada inválida**, com uma mensagem que diz o que
   fazer. Ferramenta sem comando (Read, Edit e as outras que o plugin entrega) segue pela regra de
   arquivo intocável, que já barra quando não há lista legível.
3. **Trava desligada vira aviso ao usuário.** Um hook novo, `aviso-travas.py`, confere na abertura da
   sessão (`SessionStart`) e no fim de cada resposta (`Stop`), que é onde o usuário age, se a trava de
   commit está ligada e se os hooks dela são executáveis. Na abertura, confere também o CLI do
   opencode, quando o projeto usa o OpenCode. Repete em toda parada até resolver. Não tem como barrar:
   trava que não está ligada não roda.
4. **O `atualizar.py` cobra a forma que barra.** Comando de trava sem ela vira pendência e é regravado
   quando a regravação preserva o resto do `settings.json` byte a byte, a mesma regra do
   `attribution`. Formato próprio fica para a mão, e a pendência não segura a versão. A fiação do `aviso-travas`
   entra pela mesma regra.
5. **Fonte antes de mexer.** A semântica dos códigos de saída e do timeout nos hooks do Claude Code, e
   o efeito de lançar erro no plugin do OpenCode 1.x, se confirmam na doc oficial e ficam citados
   neste plano. Se o timeout deixar passar, o risco fica declarado, com o pior tempo do
   `safety-net.sh` medido no harness, bem abaixo do limite.
6. **Avisos e rodapé seguem calados em falha.** Não são trava, e barrar por eles pararia o trabalho
   por causa de um número na tela.

## 3. Entregas

| # | Entrega | Prova |
|---|---|---|
| 1 | Conferência na fonte (decisão 5) | As citações, com link, na seção Fontes deste plano |
| 2 | `safety-net.sh` barra sem `python3` e com entrada inválida | Casos novos no `safety-net.test.sh`: `PATH` sem `python3` sai 2 com a mensagem; entrada inválida sai 2; Read, Edit e Bash válidos seguem como hoje |
| 3 | Hooks do `safety-net` e da `trava-pleno` no `claude/settings.json` com `"onFailure": "block"` | O `safety-net.test.sh` e o `trava-pleno.test.py` conferem o campo no `settings.json` vizinho (`claude/` no kit, `.claude/` no projeto). O efeito é do Claude Code (Fontes), e a sessão real da entrega 10 o mostra |
| 4 | Plugin: erro ao rodar o script e código diferente de 0 barram, no `safety-net` e na `trava-pleno` | Casos no `safety-net.test.mjs`: script inexistente, código 1 e `python3` ausente na `trava-pleno` lançam erro |
| 5 | `aviso-travas.py` e o harness dele, com fiação no `claude/settings.json`, linha no `maquina.json` como `core` e linha na tabela do passo 2 do `ATUALIZAR` | `aviso-travas.test.py`: `core.hooksPath` ausente, apontando para outra pasta, hook sem permissão de execução e OpenCode 2.x num projeto com opencode geram, cada um, o aviso; tudo certo, silêncio; fora de repositório git, silêncio |
| 6 | `atualizar.py` cobra a forma que barra e liga a fiação do `aviso-travas` | Casos no `atualizar.test.py`: comando antigo e fiação ausente viram pendência; os dois são regravados quando o resto fica byte a byte; formato próprio fica para a mão, com o trecho exato a colar; a pendência não segura a versão |
| 7 | `spec-acompanha` lê a data do arquivo também pelo `stat` do macOS | Caso no `versionamento.test.sh` com um `stat` falso, no estilo BSD, no `PATH` |
| 8 | Doc do que mudou, sem esperar o plano 3: o quadro de requisitos (DOCUMENTACAO, seção 5.1, e LEIA-ME, "Levar para outra máquina") diz que sem `python3` as travas barram; a tabela de travas ganha o `aviso-travas`; o item 7 de "Como saber se deu certo" no `COMO-REPLICAR` ganha o harness novo | Leitura e `grep` |
| 9 | Versão v1.4.0 | `sh testar.sh` e CI verdes |
| 10 | Prova de instalação e de atualização | Instalação numa cópia descartável de um projeto Laravel + Quasar: harnesses do passo 7 verdes. Atualização de um projeto existente fora da medição da F1: `ATUALIZAR`, portão do passo 6 verde e, com `python3` fora do `PATH`, um `rm -rf` barrado numa sessão real do Claude Code e, pelo `safety-net.test.mjs`, no plugin instalado |

### Como cada mudança chega ao projeto

| Mudança | Instalação (projeto sem spec) | Atualização |
|---|---|---|
| `safety-net.sh`, `safety-net.js`, `trava-pleno.py` e `aviso-travas.py` | Cópias diretas: o `atualizar.py --aplicar` do Passo 6 as traz | O `atualizar.py` troca a cópia que está como o kit a deixou; a editada fica listada, como sempre |
| O `onFailure` das travas e a fiação do `aviso-travas` no `settings.json` | O Passo 6 copia o `claude/settings.json` do kit, que já vem assim | O `atualizar.py` regrava quando preserva o resto byte a byte; senão, a pendência traz o trecho exato a colar |
| `spec-acompanha` com o `stat` do macOS | O Passo 6 copia o script do kit, e o agente preenche os `GATILHOS` | O `spec-acompanha` é instância, porque os `GATILHOS` do projeto moram nele: o `ATUALIZAR` porta a função nova sem tocar nos `GATILHOS` |
| Doc (entrega 8) | Não muda o projeto | Não muda o projeto |

A porta de entrada não existe ainda: é o plano 5.

## 4. Ordem

A entrega 1 vem primeiro, porque a fonte pode mudar o desenho. Depois 2, 3 e 4, que não dependem uma
da outra. Em seguida 5, 6 e 7, a doc (8), a versão (9) e a prova (10).

## 5. Fora do escopo

- O plugin na API 2.x do OpenCode: o aviso da entrega 5 acusa, mas portar é outro plano.
- Hook desligado de propósito (`disableAllHooks`, ou a fiação apagada à mão): é decisão do usuário.
- Separar os `GATILHOS` do `spec-acompanha` num arquivo de instância, para o mecanismo dele descer
  como cópia direta: melhora a porta de atualização, e fica para um plano próprio.

## 6. Riscos

- **Claude Code anterior à 2.1.295 não conhece o `onFailure`.** Ali, o hook que falha sem decidir
  (script que não roda, tempo estourado) volta a liberar; o que o script decide, inclusive a falta
  de `python3`, segue barrando. O requisito está no quadro da DOCUMENTACAO, seção 5.1.
- **Máquina sem `python3` fica sem Bash no agente até instalar.** É o que se quer, e a mensagem diz o
  que fazer. No Windows fora do WSL, onde o executável costuma ter outro nome, o efeito é o mesmo; a
  doc diz Linux ou WSL2.
- **Um bug novo numa trava agora para o trabalho**, em vez de deixar passar. Os harnesses cobrem os
  caminhos (hoje, 282 casos no de shell e 280 no do plugin), e o log do `safety-net` mostra o motivo.
- **O `Stop` roda em toda resposta.** No `Stop`, o `aviso-travas.py` só lê o `git config` e as
  permissões; o `opencode --version`, que é lento, fica na abertura.
- **Janela da F1.** Aplicar num projeto em medição antes de 20/11 mistura efeitos: a prova de
  atualização usa outro projeto.

## 7. Rollback

- Kit: `git revert` dos commits.
- Projetos: o `atualizar.py` faz backup antes de aplicar, e o `settings.json` anterior volta dele.

## 8. Remoção definitiva

Não cria código morto: os ramos que liberavam em falha saem no lugar.

## 9. Execução

19/11/2026, v1.4.0:

- Entregas 1 a 9 feitas. A 1 mudou o desenho (decisão 1). Cada regra nova foi provada por mutação:
  desligada, deixa o harness dela vermelho.
- CI verde no GitHub com a tag `v1.4.0` (run 26, 2m15s). O único aviso é o Node.js 20 das actions
  do `testar.yml` do próprio kit; o template `ci/release-github.yml`, que vai aos projetos, já usa a
  `checkout@v7`, em Node 24.
- Entrega 10, porta de instalação, em cópia descartável de um projeto Laravel + Quasar sem spec: o bloco
  mecânico do Passo 6 do `COMO-REPLICAR` trouxe 92 peças sem pendência, e os 12 harnesses do item 7
  ficaram verdes.
- Entrega 10, porta de atualização, em cópia descartável da camada de IA de um projeto instalado (v1.3.0): o
  `atualizar.py` acusou as quatro pendências do `settings.json` e o `--aplicar` as regravou, com o
  resto igual. O porte do `mtime` não tocou nos `GATILHOS`. O portão do Passo 6 ficou verde, menos
  dois casos de fixture calibrada que pedem arquivos reais do projeto; a v1.3.0 falha os mesmos dois
  na mesma cópia.
- Entrega 10, sessão real (Claude Code 2.1.322, Haiku, US$ 0,006): `rm -rf` barrado com o `python3`
  fora do `PATH` e com o `safety-net.sh` sem permissão de execução ("failed; blocking because
  onFailure is "block""), e a pasta-alvo ficou nos dois. A sessão mostrou um defeito antigo: no
  primeiro bloqueio de um projeto, sem log, o motivo começava pelo erro do arquivo que falta.
  Corrigido, com caso no harness.
- Falta a atualização de um projeto real pelo `ATUALIZAR`. Os dois projetos com o kit estão na
  medição da F1 até 20/11/2026: a prova entra depois dela, combinada com a F1, e fecha o plano.

20/11/2026, a prova que faltava, depois da medição da F1: os dois projetos com o kit foram
atualizados pelo `ATUALIZAR`, da v1.3.0 direto à v1.5.0, com backup antes. Em cada um, o
`atualizar.py --aplicar` trouxe 15 peças, pôs o `onFailure` nas duas travas e ligou o
`aviso-travas` nos dois eventos; o diagnóstico seguinte saiu todo em dia. O Passo 6 ficou verde,
com os harnesses do `safety-net` (316 e 317 casos no de shell, 314 e 315 no do plugin). Plano concluído.

## Fontes

Conferidas em 19/11/2026 (entrega 1). O desenho mudou por elas: o `|| exit 2` da decisão 1 deu
lugar ao `onFailure`.

- **Claude Code, códigos de saída** (https://code.claude.com/docs/en/hooks, "Exit code output"):
  "Non-blocking error: your hook exits with any other code, or fails in some other way, such as not
  starting or printing invalid JSON. The action goes ahead, except for hooks whose failure blocks the
  action, for example a hook with `onFailure` set to `"block"`."
- **Claude Code, tempo** (mesma página, "Timeouts"): "On `PreToolUse`, a timed-out `command`,
  `http`, or `mcp_tool` hook doesn't block the tool call, except for hooks whose failure blocks the
  action." O padrão do `timeout` é 600 s para `command`.
- **Claude Code, `onFailure`** (mesma página, "Block the action when a hook fails"): "To block the
  action instead, set `"onFailure": "block"` on a `command`, `http`, or `mcp_tool` hook. Requires
  Claude Code v2.1.295 or later." Contam como falha "Can't start", "Exit code other than 0 or 2",
  "Timeout" e "Invalid output", e "Plain-text stdout from a command hook isn't a failure". "With
  `"block"` set, a failure does what exit code 2 does on that event". Não vale no `Stop`: "The field
  has no effect on these hooks: `Stop`, `SubagentStop`, `TaskCompleted`, and `TeammateIdle`". No
  CHANGELOG (https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md), a 2.1.295: "Added
  `onFailure: "block"` for command and HTTP hooks: a hook that can't start, times out, or exits with
  an unexpected code blocks the action instead of letting it through".
- **Claude Code, aviso ao usuário** (mesma página, "JSON output"): "To surface a message to the user
  on any platform, return `systemMessage` in JSON output." É o caminho do `aviso-kit`, do
  `aviso-contexto` e do `aviso-travas`.
- **OpenCode 1.x, erro lançado barra** (código da v1.19.5, a versão que o kit fixa): o
  `Plugin.trigger` roda cada hook com `yield* Effect.promise(async () => fn(input, output))`, sem
  `catch`
  (https://github.com/sst/opencode/blob/v1.19.5/packages/opencode/src/plugin/index.ts), e o
  invólucro da ferramenta só chama o `execute` depois do `trigger("tool.execute.before", ...)`, o
  mesmo trecho que está no binário instalado. A doc da mesma versão
  (https://github.com/sst/opencode/blob/v1.19.5/packages/web/src/content/docs/plugins.mdx, ".env
  protection") barra a leitura com `throw new Error("Do not read .env files")`. O `trigger` não tem
  tempo-limite: plugin que trava segura a ferramenta, sem liberar.
