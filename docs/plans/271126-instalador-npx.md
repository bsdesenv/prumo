# Instalador por linha de comando: npx com a mesma qualidade da instalação por agente

> 27/11/2026 · kit `prumo` · status: concluído em 04/12/2026, todas as tarefas da seção 7 estão `[concluida]`, e o instalador está no kit (`instalador/`, `bin/`), na v1.0.0 · branch `feat/instalador-npx`

**Resumo**

- Dá para instalar o kit por `npx` sem perder a qualidade da instalação por agente. A condição é dividir o trabalho:
  - a linha de comando faz o determinístico: copiar, dar permissão, gravar respostas, configurar o git com consentimento;
  - o agente faz o que pede julgamento: ler o projeto, escrever a `spec/`, preencher lacunas, decidir os opcionais que dependem do projeto.
- O motor continua em Python: o `instalar.py` e o pacote `instalador/`, com um módulo por etapa. O pacote npm `prumo` só repassa para os motores e não tem dependências.
- Toda escolha da instalação tem catálogo no `maquina.json` e flag equivalente. No terminal, cada escolha vira uma pergunta com texto, ordem e padrão definidos. O `kit.json` só grava resposta explícita.
- O `atualizar.py` deixa de depender do git do kit. O pacote leva o histórico de todos os blobs das peças, medido em 0,89 MB comprimidos.
- O fim do `instalar` lista o que falta, deduzido do estado do projeto, e imprime a frase para o agente continuar.
- A publicação sai por tag da `main`, por OIDC, sem token e em stage. A versão só fica pública depois que o mantenedor aprova com 2FA.
- O trabalho vive na branch `feat/instalador-npx`: 23 tarefas em 5 ondas, até o critério de saída da seção 4.16.
- Licença: MIT, confirmada pelo usuário em 27/11/2026. Falta o titular do copyright, que trava só a T-022.

## 1. O problema

1. **P1 — Instalar custa turnos do agente.**
   - O agente executa os blocos bash do Passo 6 (`COMO-REPLICAR.md:254-318`): pastas, cópias, lacunas, chmod, `atualizar.py --aplicar`.
   - Cada bloco custa ao menos um turno, com o contexto inteiro em cada um. É trabalho determinístico pago como julgamento.
2. **P2 — A parte mecânica não tem motor.**
   - As cópias vivem em prosa. Idempotência e "nunca sobrescrever" dependem de o agente seguir o texto.
   - `instalacao.test.sh:56-57` — o teste pega os dois primeiros blocos bash entre `## Passo 6` e `## Passo 7`. Mudar a ordem do texto quebra o teste.
3. **P3 — O motor de atualização depende do git do kit.**
   - `atualizar.py:81` — o KIT é a pasta do próprio arquivo.
   - `atualizar.py:92-101` — histórico por `git log --follow`.
   - `atualizar.py:185-196` — kit sujo por `git status`.
   - `atualizar.py:349-363` — base do merge por `git cat-file`.
   - `atualizar.py:441` — versão por `git describe`.
   - Sem checkout git, nada vira `defasada`, todo merge conflita e a versão sai vazia.
   - Nada confere se o KIT é a raiz do próprio repositório. Dentro do `node_modules` de um projeto, ou num home versionado, o `git -C KIT` lê o repositório errado.
4. **P4 — Só se instala por clone, sem versão fixada.**
   - `README.md:57-61` manda clonar. Quem clona pega o `main` do dia.
   - Nada prova de onde os arquivos vieram.
5. **P5 — Não há licença.**
   - O repositório não tem `LICENSE`. Sem licença, ninguém tem permissão formal de usar, e o `package.json` não tem o que declarar.
6. **P6 — Não há como retomar.**
   - Se a sessão cai no meio da instalação, nada diz o que falta. O agente recomeça ou adivinha.
7. **P7 — As escolhas da instalação vivem em prosa.**
   - Os opcionais `custo` e `release` estão no Passo 4 (`COMO-REPLICAR.md:221`). Verificadores e navegador estão em comentários do Passo 6 e na tabela de condicionais. Nada lista as chaves, o padrão de cada uma, nem quem decide.
   - O vínculo de cada cópia com o runtime também está no texto: o Passo 6 copia tudo e manda apagar o que o projeto não usa (`COMO-REPLICAR.md:320`).
8. **P8 — Uma peça não chega ao projeto.**
   - `claude/medir-mcp.py` não está no `maquina.json` nem nos blocos do Passo 6.
   - Mesmo assim, o `claude/settings.json` libera `python3 .claude/medir-mcp.py`, e o Passo 6, o template do `AMBIENTE-IA.md` e a skill `consumo` mandam rodá-lo.

## 2. O que a pesquisa diz

| Fonte | O que faz | O que tiramos |
|---|---|---|
| GitHub Spec Kit | `specify init` por `uvx` ou PyPI, com versão fixada na doc; `--here`, `--force`, `--non-interactive`; o upgrade usa manifesto com SHA-256 e para ao achar edição local; depois do init, o agente roda `/speckit-*` | linha de comando para o mecânico, agente para o resto; versão fixada na doc |
| BMAD | `npx bmad-method install`, interativo; na v7, `npx skills add` e depois `/bmad setup` dentro do agente; customização em `_bmad/custom/` fica fora da atualização | a passagem da linha de comando para o agente; evitar instalador só interativo |
| shadcn | `init` e `add`; `--yes`, `--defaults`, `--dry-run`, `--diff`; `--overwrite` desligado por padrão; `components.json` guarda as escolhas no projeto | nunca sobrescrever por padrão; simulação; respostas gravadas no projeto, no nosso `kit.json` |
| Copier | atualiza refazendo a versão antiga do template e reaplicando a diferença; exige template em git com tags; quer árvore limpa; conflito inline ou `.rej` | o kit já faz merge de três vias; avisar de árvore suja |
| npm e npx | `pkg@x.y.z` fixa a versão; pergunta antes de baixar, salvo `--yes`; sem TTY assume sim; pacote com um só `bin` roda esse bin, qualquer que seja o nome; `files` é lista branca; `engines` só avisa; `preinstall`, `install` e `postinstall` rodam na máquina de quem instala; `prepack` só no empacotamento | zero dependências; nenhum script de instalação; histórico gerado no `prepack` |
| npm, trusted publishing | publicação por OIDC do GitHub Actions, sem token; npm 11.5.1+ e Node 22.14.0+; `repository.url` tem de bater; a configuração expira sem publicação em 2 dias; proveniência automática para repositório e pacote públicos | publicar sem segredo no repositório |
| npm, staged publishing | `npm stage publish` (npm 11.15.0+) deixa a versão em espera; um mantenedor aprova com 2FA, por `npm stage approve` ou pela aba Staged Packages; `stage list`, `view`, `approve` e `reject` não aceitam OIDC; pacote novo ganha o marcador público `0.0.0-stage` | portão humano com 2FA antes de cada versão pública |
| Plano do GitHub para o npm | trusted publishing no lugar de token; 2FA; WebAuthn no lugar de código de app | 2FA por chave de segurança |
| Plugins do Claude Code | empacotam skills, agentes, hooks e MCP, mas não `statusLine`, permissões, `env` nem `settings.json`; nomes ganham prefixo; cada colaborador instala | não cobre o `settings.json`, que é peça central: fica fora |
| opencode | plugins npm declarados na config, com versão fixada, instalam sozinhos na partida; `.opencode/` guarda agentes e plugins; não há comando de init | o `instalar` cobre o OpenCode também |
| clig.dev | ajuda com exemplos; resultado no stdout, mensagens no stderr; cor só em TTY; pergunta só em TTY, sempre com flag equivalente e opção de nunca perguntar; `--dry-run`; idempotente; erro diz o que fazer; precedência flag, ambiente, projeto, usuário, sistema | o contrato das seções 4.4 e 4.5 |
| Agenda do Node | v22 em manutenção até 30/04/2027; v24 em manutenção até 30/04/2028; v26 é a LTS ativa desde 28/10/2026 | `engines` em `>=22`; subir depois de 30/04/2027 |
| GitHub Actions, uso seguro | fixar actions de terceiros pelo SHA completo, porque tag move; `GITHUB_TOKEN` com o mínimo, elevado por job; evitar `pull_request_target` | o `publicar.yml` nasce fixado por SHA e com permissão mínima |

## 3. A proposta

| Peça | O que é | Onde mora |
|---|---|---|
| `instalar.py` e `instalador/` | o motor da parte mecânica dos Passos 2, 6 e 7: linha de comando, respostas, perguntas, ações, cópias, git e pendências | raiz do kit |
| `atualizar.py` | continua o motor da atualização; ganha o modo pacote e grava a porta | raiz do kit |
| `maquina.json` | ganha `instancias`, `opcionais`, `ignorar` e `pastas`; o `medir-mcp.py` entra como peça | raiz do kit |
| `gerar-historico.py` e `historico/` | histórico de blobs que viaja no pacote | raiz; `historico/` fora do git |
| `package.json` e `bin/prumo.mjs` | a porta npm: sem dependências, só repassa ao Python | raiz e `bin/` |
| `publicar.yml` e `verificar-versao.sh` | publicação por tag da `main`, em stage, com conferência de versão | `.github/workflows/` e raiz |
| `aviso-kit.py` | o aviso de versão nova passa a enxergar a porta npm | `claude/hooks/` |
| `LICENSE` | a licença que o usuário escolher | raiz |
| COMO-REPLICAR, README, ATUALIZAR, DOCUMENTACAO e skill `ambiente-ia` | os Passos 2, 6 e 7 chamam o `instalar`; seção Retomar; as três portas; a skill acha o kit pelo npx | onde já estão |

## 4. As escolhas

### 4.1 Duas portas, um motor

- O motor é o Python que já existe, já testado em 3.8 e 3.12.
- Duas portas chegam nele:
  - clone: `python3 "$K/instalar.py"` e `python3 "$K/atualizar.py"`;
  - npm: `npx prumo@X.Y.Z instalar` e `atualizar`, que só repassam.
- A instalação pelo agente continua e passa a chamar o `instalar` nos Passos 2, 6 e 7.
- O shim chama `python3 -E -s`, e não `-I`:
  - o `-I` tira a pasta do script do `sys.path`, e o `instalar.py` importa o pacote `instalador/` e o `atualizar.py`, que moram ao lado;
  - o `-E` e o `-s` mantêm o que o `-I` protege: ignoram as variáveis `PYTHON*` e o site-packages do usuário.
- Descartadas:
  - reescrever em Node: dois motores para manter;
  - PyPI com `uvx`: o pedido é `npx`, e `uv` não é requisito do kit hoje.

### 4.2 A regra do que vai para o instalar

- Vai para o `instalar` o que é determinístico, ou o que o usuário consentiu de forma explícita:
  - criar pastas, copiar, dar permissão;
  - gravar respostas no `kit.json`;
  - escrever ignorados e `core.hooksPath`, só com resposta explícita.
- Fica com o agente:
  - ler o projeto;
  - escrever prosa;
  - preencher lacunas;
  - decidir os opcionais que dependem do projeto (seção 4.3);
  - instalar dependência do projeto;
  - instanciar a memória do runtime e escrever o `MEMORY.md`.
- As peças de memória do manifesto entram pelo `atualizar.py --aplicar`, como em toda atualização.
  - A regra de consentimento do kit (`COMO-REPLICAR.md:182`) cobre `.git/` e `.gitignore`.
  - Gravar em `$MEM` já é o que o `atualizar.py` faz hoje.

| Passo | O que faz | Quem |
|---|---|---|
| 1 e 1B | ler a stack e o ambiente que já existe | agente |
| 2 | ignorar os caminhos do ambiente | `instalar --etapa ignorar`, com `--ignorar` ou resposta no TTY; sem resposta, só imprime |
| 3, 4 e 5 | produto, entrevista, `spec/` | agente |
| 6 | pastas, cópias de instâncias, chmod, `kit.json`, `atualizar.py --aplicar` (peças, memória inclusive) | `instalar --etapa maquina` |
| 6 | lacunas, opcionais do agente, review, inventário, QA | agente; o `instalar` lista |
| 6 | instância da memória e `MEMORY.md` | agente |
| 7 | `core.hooksPath` | `instalar --etapa trava`, com `--trava` ou resposta no TTY |
| 7 | versionamento: commitlint, `pre-push`, `push.followTags` | agente, porque instala dependência do projeto |
| 8 e 9 | `CLAUDE.md`, `AGENTS.md` e docs | agente |

### 4.3 O manifesto ganha instâncias e o catálogo das escolhas

- Hoje o `maquina.json` só tem `pecas`: o que o `atualizar.py` mantém em dia.
- Ganha quatro chaves de topo. O `atualizar.py` continua lendo só `pecas`.
- `instancias`: o que se copia uma vez e nunca se atualiza. Cada entrada:

  ```json
  {"origem": "claude/agents/navegador.md", "destino": ".claude/agents/navegador.md",
   "sinal": "claude", "executavel": false, "opcional": "navegador",
   "lacunas": ["<NOME DO PROJETO>", "<MODELO_LEVE>", "<projeto>"]}
  ```

  - `sinal` é `claude`, `opencode` ou `spec`. Com um runtime só, nada do outro é criado. `spec` entra sempre.
  - `lacunas` são os marcadores que o agente troca, tirados da tabela de lacunas do Passo 6 (`COMO-REPLICAR.md:324-348`).
- `opcionais` é o catálogo. Cada chave tem `padrao` (`true`, `"sinal"` ou `null`, que é pendente), `decide` (`usuario` ou `agente`) e `descricao`:

| Chave | Liga | Padrão | Quem decide |
|---|---|---|---|
| `custo` | as 17 peças do medidor, do rodapé, dos avisos de consumo e da skill `consumo` | ligado | usuário |
| `release` | commitlint, `pre-push` e check de release no CI, que o agente instala no Passo 7 | pelo sinal: config do commitlint ou tag `v*` no projeto | usuário |
| `verificar-comentarios` | `spec/_fontes/verificar-comentarios.sh` | pendente | agente |
| `verificar-documentacao` | `spec/_fontes/verificar-documentacao.sh` | pendente | agente |
| `verificar-template` | `spec/_fontes/verificar-template.sh` | pendente | agente |
| `verificar-entrega` | `spec/_fontes/verificar-entrega.sh` | pendente | agente |
| `navegador` | o agente `navegador` dos dois runtimes | pendente | agente |

- Quem decide é o agente quando a peça tem lacuna que só quem leu o projeto preenche, ou quando depende de MCP e de skill que o agente escreve. Essas chaves não viram pergunta no terminal.
- `ignorar` guarda os caminhos do Passo 2: `{"time": ["docs/"], "escolha": ["spec/", ".claude", ".opencode", "CLAUDE.md", "AGENTS.md", ".mcp.json", "opencode.json"]}`. O `COMO-REPLICAR.md` aponta para cá, sem lista própria.
- `pastas` guarda as pastas vazias do Passo 6: `spec/features` e `docs/plans`, com `sinal`.
- `claude/medir-mcp.py` entra em `pecas`, com o opcional `custo` e o sinal `claude` (P8).
- O `_comentario` deixa de citar `guarda`, que voltou ao núcleo em 13/11.
- Descartada: lista dentro do `instalar.py`. Seriam duas fontes do que o kit põe no projeto.

### 4.4 O contrato da linha de comando

```
prumo instalar [--projeto DIR] [--etapa ignorar|maquina|trava]...
                  [--runtimes claude,opencode] [--opcional CHAVE=sim|nao]...
                  [--ignorar maquina|time|nao] [--trava sim|nao] [--anterior resolvido]
                  [--simular] [--sem-perguntas]
prumo atualizar [--aplicar] [--projeto DIR] [--portada CAMINHO] [--trocar CAMINHO]
prumo caminho
prumo --help | --version
```

- `--projeto`: o padrão é a pasta atual, que tem de existir. Igual ao kit, ou dentro dele: saída 1.
- `--etapa` é repetível. Sem ela, rodam as três, na ordem `ignorar`, `maquina`, `trava`. As pendências saem sempre do projeto inteiro.
- Precedência, chave a chave: flag, depois resposta gravada no `kit.json`, depois pergunta no TTY, depois o padrão.
- Só resposta explícita vai para o `kit.json`: flag, TTY, ou ambiente anterior detectado.
  - Padrão aplicado não se grava, e a pergunta continua aberta para a próxima rodada no terminal.
  - O `atualizar.py` segue o mesmo padrão: `custo` sem resposta entra.
- TTY é stdin e stderr num terminal. Sem TTY, ou com `--sem-perguntas`, nunca pergunta.
- Sem TTY, `--runtimes` é obrigatório quando a etapa `maquina` roda e o `kit.json` não tem `runtimes`. Sem ele, saída 2, e a mensagem nomeia a flag. As etapas `ignorar` e `trava` não pedem runtimes.
- `--opcional` com chave fora do catálogo sai 2, listando as válidas. Valor fora de `sim|nao`, runtime ou etapa desconhecidos também saem 2.
- `--simular` não escreve e nunca pergunta. Mostra as ações, as pendências e a frase de passagem.
- Nunca sobrescreve. Arquivo que já existe fica e entra na lista do que foi pulado.
- Nunca desfaz. Resposta nova que desliga um opcional, um runtime ou a trava não apaga nada: o que sobrou vira pendência, com o comando para desfazer.
- Rodar de novo, sem resposta nova, não escreve nada.
- Árvore do projeto suja: avisa e segue.
- Saídas: 0 deu certo, com ou sem pendência; 1 falhou; 2 uso errado; 130 interrompido nas perguntas, sem nada escrito.
- Resultado no stdout; perguntas e avisos no stderr; sem cor, em português.
- `atualizar` repassa as flags de hoje sem mudar o comportamento. A saída 1 com pendência continua como está.
- `caminho` imprime a pasta do kit. `--help` traz exemplos e as chaves de `--opcional`, lidas do catálogo.

O `kit.json` depois da instalação:

| Chave | Quem grava | Valor |
|---|---|---|
| `runtimes` | `instalar`, resposta explícita | lista com `claude`, `opencode` ou os dois |
| `opcionais` | `instalar`, resposta explícita | `{"chave": true}` ou `false`, só as respondidas |
| `git` | `instalar`, resposta explícita | `{"ignorar": "maquina", "time" ou "nao", "trava": true ou false}` |
| `anterior` | `instalar` | a lista dos caminhos do ambiente anterior, achada na primeira rodada; `"resolvido"` pela flag |
| `porta` | `atualizar.py --aplicar` | `clone` ou `npm`, pelo modo em que rodou |
| `versao`, `atualizado_em`, `adaptadas` | `atualizar.py` | como hoje |

- O `atualizar.py` regrava o `kit.json` inteiro e preserva a chave que não conhece (`atualizar.py:524-529`).

### 4.5 As perguntas do terminal

- Todas as perguntas vêm antes de qualquer escrita. O terminal só pergunta o que flag e `kit.json` não responderam.

| # | Chave | Pergunta, no stderr | Padrão mostrado | Quando aparece |
|---|---|---|---|---|
| 1 | `runtimes` | Quais agentes este projeto usa? `claude`, `opencode` ou os dois, separados por vírgula | os detectados: `.claude/` dá `claude`; `.opencode/` ou `opencode.json` dá `opencode`. Sem detecção, não há padrão, e Enter repete | etapa `maquina` |
| 2 | `custo` | Ligar o módulo custo: medidor, rodapé, avisos de consumo e skill `consumo`? | sim | etapa `maquina`, com `claude` |
| 3 | `release` | Ligar o módulo release: commitlint, `pre-push` e check de release no CI, que o agente instala no Passo 7? | sim com sinal; não sem sinal | etapa `maquina` |
| 4 | `ignorar` | Como ignorar o material de IA no git? `maquina`: `.git/info/exclude`, só nesta máquina; `time`: `.gitignore`, vale para o time e pede commit seu; `nao`. Em `maquina` e em `time`, o `docs/` vai no `.gitignore`, que vale para o time todo | nenhum: Enter deixa pendente | etapa `ignorar`, com git na raiz do projeto |
| 5 | `trava` | Ativar a trava do commit? Grava `core.hooksPath = spec/_fontes/hooks` no `.git/config` deste clone | nenhum: Enter deixa pendente | etapa `trava`, com git na raiz e sem hook próprio |

- Enter aceita o padrão mostrado, e isso conta como resposta.
- As perguntas 4 e 5 são de consentimento. Não têm padrão: Enter deixa pendente, sem gravar.
- Aceita `s`, `sim`, `n`, `nao` e `não`, sem diferença de caixa. Resposta inválida repete a pergunta com as opções válidas.
- Depois das perguntas, vem o resumo do que vai ser feito, com o mesmo texto do `--simular`, e "Seguir? [S/n]". `n` sai 0 sem escrever.
- Ctrl-C ou fim da entrada durante as perguntas: saída 130, sem nada escrito.
- Não viram pergunta os opcionais que o agente decide e o ambiente anterior. Saem como pendência.

### 4.6 Consentimento

- A regra de `COMO-REPLICAR.md:182` continua: nada escreve em `.git/` ou `.gitignore` por conta própria.
  - Flag ou resposta no TTY contam como ordem explícita.
  - Sem resposta, o `instalar` imprime o que escreveria e lista como pendência.
- Ignorar:
  - `maquina`: os caminhos de `ignorar.escolha` no `.git/info/exclude`, e o `docs/` no `.gitignore`;
  - `time`: todos no `.gitignore`;
  - `nao`: nada é escrito. A resposta fica gravada, mas o `docs/` fora do `.gitignore` continua pendente, porque a cobertura de time do `docs/` não é escolha (`COMO-REPLICAR.md:173`);
  - linha que já cobre o caminho não se repete, inclusive quando o `exclude` casa antes do `.gitignore` (a armadilha 3 do Passo 2);
  - caminho ignorado que o git ainda rastreia vira aviso, com o `git rm --cached` e o alcance dele;
  - `.gitignore` mudado vira pendência: só vale para o time com commit do usuário.
- Trava:
  - hook em `.git/hooks/` que não é `.sample`, ou `core.hooksPath` já definido com outro valor: não mexe e lista;
  - fora disso, com `sim`, roda `git config core.hooksPath spec/_fontes/hooks`;
  - `nao` com o `core.hooksPath` do kit já definido vira sobra, com o `git config --unset core.hooksPath`.
- Projeto sem git, ou `--projeto` fora da raiz do repositório: as etapas `ignorar` e `trava` viram pendência.
- `--ignorar nao` e `--trava nao` ficam gravados, para não voltarem como pendência.

### 4.7 Pendências deduzidas do estado

- O `instalar` não guarda progresso. Ele olha o projeto e deduz o que falta. Cada pendência diz o passo, o lugar e o que fazer.

| Pendência | Quando | Passo | Módulo |
|---|---|---|---|
| Ambiente anterior | `anterior` é lista no `kit.json` | 1B | `pendencias` |
| Ignorar sem resposta | git na raiz, sem resposta | 2 | `git` |
| `docs/` fora do `.gitignore` | `docs/` sem cobertura de time | 2 | `git` |
| Ignorado e rastreado | caminho da lista que o `git ls-files` ainda traz | 2 | `git` |
| `.gitignore` sem commit | linha do kit no `.gitignore` ainda não commitada | 2 | `git` |
| Sem git na raiz | sem `.git`, ou `--projeto` fora da raiz | 2 e 7 | `git` |
| Passo de julgamento sem arquivo | `spec/produto.md` (3 a 5); `spec/_fontes/review.md` (6); `CLAUDE.md` (8); `AGENTS.md`, com `opencode` (8); `spec/_IAdoc/AMBIENTE-IA.md` (9); `spec-e-a-fonte-de-verdade.md` e `MEMORY.md` em `$MEM`, com `claude` (6) | 3 a 9 | `pendencias` |
| Lacuna aberta | marcador declarado no manifesto e presente na instância, como `arquivo:linha`; no `--simular`, a cópia por fazer mostra a linha da origem | 6 | `pendencias` |
| Opcional sem decisão | chave do catálogo sem resposta e com padrão pendente | 6 | `pendencias` |
| Opcional ligado sem o trabalho do agente | `release` sem `spec/_fontes/hooks/pre-push`; `navegador`, com `claude`, sem `.claude/skills/*-qa/SKILL.md` | 6 e 7 | `pendencias` |
| Dependência do plugin do OpenCode | `opencode` nos runtimes e sem `.opencode/node_modules/` | 6 | `pendencias` |
| Sobra de resposta que desligou | arquivo de opcional ou de runtime desligado ainda no projeto | 6 | `pendencias` |
| Trava sem resposta | git na raiz, sem resposta | 7 | `git` |
| Trava não aplicada, ou sobra | hook próprio, `core.hooksPath` com outro valor, ou `nao` com o do kit | 7 | `git` |
| Pendência do atualizar | o `atualizar.py --aplicar` saiu 1: as linhas de estado dele | 6 | `instalar.py` |

- Descartado: arquivo de progresso. Fica velho e mente quando alguém mexe à mão.

### 4.8 Retomada e ambiente anterior

- O fim do `instalar`, e do `--simular`, imprime as pendências e uma frase pronta para colar no agente: "Continue a instalação do ambiente de IA. O kit está em", seguida do caminho absoluto do kit.
- O `COMO-REPLICAR.md` ganha a seção "Retomar": rodar `instalar --simular`, ler as pendências e seguir os passos que elas apontam.
- A frase basta sozinha. O agente não precisa da skill instalada.
- Ambiente anterior:
  - na rodada sem `kit.json`, se o projeto tem `CLAUDE.md`, `AGENTS.md`, `.claude/`, `.opencode/`, `opencode.json` ou `.mcp.json`, o `instalar` grava a lista em `anterior`;
  - a pendência do Passo 1B fica até o agente redistribuir e rodar com `--anterior resolvido`;
  - sem esse registro, a segunda rodada já teria `kit.json`, e o Passo 1B sumiria da lista;
  - no roteiro do agente, o Passo 1B vem antes do Passo 2, e a primeira chamada já leva `--anterior resolvido`.
- A skill `ambiente-ia` ganha um recurso: quando não acha o kit (`skills/ambiente-ia/SKILL.md:10-21`), roda `npx --yes prumo@X.Y.Z caminho`, com a versão fixada.

### 4.9 Histórico dentro do pacote

- `gerar-historico.py` grava:
  - `historico/pecas.json`: `{"formato": 1, "pecas": {"origem": {"atual": "blob", "historico": ["blob"]}}}`, com cada origem aberta em arquivos e com chaves e listas ordenadas;
  - `historico/objetos/`: o conteúdo de cada blob, num arquivo com o nome do hash.
- Leva todos os blobs, e não só os das tags. Medido em 27/11/2026:
  - os 236 blobs das 94 origens somam 2,97 MB crus e 0,89 MB em tar.gz;
  - os 120 das tags somam 0,30 MB em tar.gz;
  - o resto do pacote dá 0,27 MB, e o tarball fica perto de 1,2 MB, abaixo dos 2 MB do orçamento;
  - com todos, a base de merge de quem portou adaptação num clone fora de tag continua no pacote.
- Roda no `prepack`, o único script do `package.json`. Falha em clone raso. A pasta fica fora do git.
- O `atualizar.py` usa o git do kit só quando `git -C KIT rev-parse --show-toplevel` é o próprio KIT. Fora disso, entra no modo pacote:
  - histórico de `historico/pecas.json`;
  - base de merge de `historico/objetos/`;
  - versão `v` mais o `version` do `package.json`;
  - no lugar do kit sujo, confere se cada arquivo do pacote bate com o `atual` registrado; se não bate, recusa `--aplicar`.
- O `git merge-file` continua. O git segue requisito da máquina; só o repositório do kit deixa de ser.
- Descartadas:
  - exigir clone: mata a porta npm;
  - baixar histórico na hora: rede em tempo de execução;
  - pacote sem histórico: perde `defasada` e o merge;
  - só os blobs das tags: economiza 0,6 MB e perde a base de quem adaptou a partir de um clone fora de tag.

### 4.10 Versão e porta

- No pacote, a fonte é o `version` do `package.json`. No clone, segue o `git describe`.
- Ao lançar, tudo bate:
  - a tag é `v` mais o `version`;
  - o CHANGELOG tem o título dessa versão;
  - cada `prumo@X.Y.Z` das docs é essa versão.
- O `verificar-versao.sh` confere e barra a publicação.
- O plano usa 1.6.0, a próxima depois da v1.5.1. Se outro lançamento vier antes, o commit de versão troca tudo junto, e o verificador pega o que faltar.
- O `atualizar.py --aplicar` grava em `porta` o modo em que rodou, `clone` ou `npm`. É dela que o aviso de versão nova tira onde procurar (seção 4.15).

### 4.11 O pacote npm

- `package.json`:
  - `name` `prumo`, `version` `1.6.0`, `bin` `{"prumo": "bin/prumo.mjs"}`, `engines.node` `>=22`;
  - `repository.url` `git+https://github.com/bsdesenv/prumo.git` e `publishConfig.access` `public`;
  - `scripts` só com `prepack`, que roda `python3 gerar-historico.py`;
  - `license` entra com a T-022.
- `files` é lista branca explícita:
  - as pastas `bin/`, `claude/`, `opencode/`, `hooks/`, `mcp/`, `memory/`, `skills/`, `spec/`, `ci/`, `fixtures/`, `instalador/` e `historico/`;
  - na raiz, os motores (`instalar.py`, `atualizar.py`, `maquina.json`, `conferir-maquina.sh`), as origens de peça e de instância que moram ali, e os roteiros que o agente lê (`COMO-REPLICAR.md`, `ATUALIZAR.md`, `DOCUMENTACAO.md`, `CHANGELOG.md`).
- O pacote leva os testes e as fixtures que são peça. O projeto recebe o `safety-net.test.sh`, os `*.test.py` dos hooks, o `verificar.test.sh` e as `fixtures/`.
- Fica fora o que é só do kit: os testes da raiz que não são origem de peça, `docs/`, `avaliacao/` e `.github/`.
- O `empacotamento.test.sh` calcula o esperado a partir do manifesto, e não de uma lista à mão: peça nova fora do `files` deixa o teste vermelho.
- O `files` termina com `!**/__pycache__/`. O `.gitignore` da raiz não vale dentro das pastas do `files`, e o `testar.sh` do `publicar.yml` gera bytecode antes do publish: sem a exclusão, o `.pyc` iria para o pacote. Conferido num `npm pack` em 27/11/2026.
- O `historico/` entra mesmo ignorado pelo git, porque o `files` vence o `.gitignore` da raiz. O `npm pack --dry-run` não roda o `prepack` e mostra o pacote sem histórico: a prova usa o `npm pack` de verdade.
- O shim `bin/prumo.mjs`:
  - resolve sozinho `caminho`, `--version` e `--help`;
  - repassa `instalar` e `atualizar` a `python3 -E -s` com o motor de mesmo nome, sem shell, por lista de argumentos, e devolve o código de saída;
  - antes, uma função exportada confere a plataforma (`win32` sem WSL sai 1 apontando o WSL2), o Node (abaixo de 22 sai 1) e o `python3` (ausente, ou abaixo de 3.8, sai 1 dizendo o que instalar);
  - usa sintaxe sem `?.`, `??` nem `await` de topo, para o Node antigo chegar à mensagem.
- O `testar.yml` já faz checkout com `fetch-depth: 0` e já tem o Node 22. Não muda.

### 4.12 Publicação

- `publicar.yml` roda no push de tag `v*`, num runner hospedado pelo GitHub.
- Permissões: `{}` no topo; no job, `contents: read` e `id-token: write`.
- Actions fixadas pelo SHA completo, com a tag em comentário.
- Checkout com `fetch-depth: 0` e `persist-credentials: false`.
- Passos:
  1. Conferir que o commit da tag está na `origin/main`. Fora dela, saída 1: tag feita na branch não publica.
  2. Python 3.12 e Node 24, LTS com suporte até 30/04/2028, com `registry-url`.
  3. Conferir o npm: abaixo de 11.15.0, instalar `npm@11.15.0` exato. O npm que vem com o Node pode ser anterior.
  4. `sh testar.sh`.
  5. `sh verificar-versao.sh "$GITHUB_REF_NAME"`.
  6. `npm stage publish`.
- Nenhum segredo. O mantenedor aprova cada versão com 2FA, pela aba Staged Packages do npmjs.com ou por `npm stage approve`.
- Descartadas:
  - token `NPM_TOKEN`: vaza, e o próprio GitHub recomenda abandonar;
  - publicação direta por OIDC: sem portão humano;
  - publicar da máquina do mantenedor: sem proveniência.

### 4.13 Segurança e plataformas

- Zero dependências. Nenhum script roda na máquina de quem instala.
- O `instalar` não usa rede. A única rede é o download que o próprio `npx` faz.
- O `instalar` escreve dentro de `--projeto`. Fora dele, só as peças de memória do manifesto em `$MEM`, pelo `atualizar.py --aplicar`, como em toda atualização, e só com o runtime `claude`. O `--simular` lista essas escritas.
- Nunca sobrescreve. Sem telemetria.
- O shim chama o Python sem shell, com lista de argumentos, e repassa o código de saída.
- `win32` sem WSL: mensagem apontando o WSL2 e saída 1.
- `engines` em `>=22`. O shim confere a versão do Node e do `python3` (3.8 ou maior) e diz o que instalar.
- As docs mostram sempre a versão fixada, nunca `@latest`.

### 4.14 A arquitetura do motor

- Um módulo por etapa, para as tarefas rodarem em paralelo, cada uma no seu arquivo.
- Os módulos planejam e não escrevem: devolvem ações. Um executor só aplica as ações, e o `--simular` só as descreve. Assim, o que se simula é o que se faz.

| Arquivo | Função | Devolve |
|---|---|---|
| `instalar.py` | `main(argv)`: argumentos, respostas, perguntas, etapas, resumo, execução, pendências, saída | código de saída |
| `instalador/respostas.py` | `resolver(kit, proj, manifesto, args, perguntar=None)` e `gravaveis(respostas)` | `Respostas`, e o que vai para o `kit.json` |
| `instalador/perguntas.py` | `perguntar(itens, entrada, saida)` | `{chave: valor}`; no fim da entrada, levanta `KeyboardInterrupt` |
| `instalador/acoes.py` | `executar(acoes, proj)` e `descrever(acoes)` | relatório, e as linhas do resumo |
| `instalador/copias.py` | `planejar(ctx)` | as ações da etapa `maquina` |
| `instalador/git.py` | `planejar(ctx, etapa)` | as ações e as pendências das etapas `ignorar` e `trava` |
| `instalador/pendencias.py` | `deduzir(ctx, acoes)` | as pendências fora do git |

- Formas:
  - `Respostas`: `{"valor": {chave: valor}, "origem": {chave: origem}}`. As chaves são `runtimes`, `opcionais.CHAVE`, `ignorar`, `trava` e `anterior`. A origem é `flag`, `kit.json`, `tty`, `padrao`, `sinal`, `deteccao` ou `pendente`;
  - `ctx`: `{"kit", "proj", "manifesto", "respostas", "git", "mem"}`. `git` é a raiz do repositório, ou `None`. `mem` é `~/.claude/projects/` mais o caminho real do projeto, com todo caractere fora de `[A-Za-z0-9]` trocado por `-`, mais `/memory`, como no `atualizar.py`;
  - pendência: `{"passo", "onde", "texto"}`.
- Ações, cada uma com `tipo`:
  - `pasta`: `destino`;
  - `copia`: `origem`, `destino`, `executavel`;
  - `linha`: `arquivo`, `texto`, acrescentada só se falta;
  - `git-config`: `chave`, `valor`;
  - `kitjson`: `dados`, mesclados por chave de topo e, em `opcionais` e `git`, por subchave, no formato do `atualizar.py` (indent 1, acento sem escape, quebra de linha no fim);
  - `atualizar`: `previstas`, os destinos de peça que o manifesto daria a este projeto, para o `--simular`. Executada, chama `atualizar.main()` no mesmo processo, com `sys.argv` montado e o stdout capturado, e devolve os dois como estavam.
- A ordem das ações é: ignorar; `kitjson` com as respostas explícitas; pastas e cópias; `atualizar`; trava. O `kitjson` vem antes do `atualizar`, que lê `runtimes` e `opcionais` dele.
- Retorno 1 do `atualizar.main()` vira "Pendência do atualizar". Exceção vira falha, com saída 1.
- `instalador/__init__.py` só tem a docstring do pacote, sem import.

### 4.15 Aviso de versão nova pela porta npm

- Hoje o `aviso-kit.py` acha o kit clonado e busca as tags dele uma vez por dia. Projeto instalado pelo npx não tem kit clonado, e o aviso ficaria mudo.
- Com `porta: npm` no `kit.json` e sem kit achado:
  - uma vez por dia, `npm view prumo version`, com tempo curto, sem pedir nada;
  - a marca da busca e a versão achada ficam no git do projeto (`git rev-parse --git-path prumo-busca`), gravadas antes da busca, como hoje no kit;
  - versão do registro maior que a do `kit.json` dá a mesma linha de aviso de hoje.
- Sem `npm`, sem git ou com falha: sai 0 em silêncio. A porta clone segue como hoje.
- Com o stage, o registro só mostra a versão aprovada.

### 4.16 A branch

- O trabalho vive em `feat/instalador-npx`, criada da `main` em 27/11/2026, no `792e428`.
- Workers não commitam. Fechada a onda, o gate roda `sh testar.sh`, `sh verificar-generico.sh` e `sh verificar-plano.sh docs/plans/271126-instalador-npx.md`. Depois, um commit por tarefa, com a tarefa marcada `[concluida]` no bloco.
- Teste que monta kit a partir do HEAD põe por cima os arquivos que exercita, como o `instalacao.test.sh` faz hoje. Ficam de fora:
  - a peça, porque peça sobreposta suja o clone e o `--aplicar` recusa;
  - o arquivo que outra tarefa da mesma onda escreve, porque chegaria pela metade.
- Teste que roda o `atualizar.py` ou o `instalar` põe `HOME` e `GIT_CONFIG_GLOBAL` numa pasta temporária, como o `instalacao.test.sh`.
- A `main` entra na branch por merge a cada lançamento dela.
- Push da branch só com autorização. O `testar.yml` roda em todo push, nas duas rodadas.
- Critério de saída para a `main`:
  - todos os AC verdes, nas duas rodadas do CI;
  - uma instalação de referência pelo agente, medida com o `medir-consumo.py`, antes e depois;
  - a aprovação do usuário.
- Tag e publicação só da `main`: o `publicar.yml` recusa tag cujo commit não está nela.

## 5. O dia a dia

Instalar pelo terminal, com perguntas:

```sh
cd meu-projeto
npx prumo@1.6.0 instalar
```

Instalar sem perguntas, por CI:

```sh
npx --yes prumo@1.6.0 instalar --runtimes claude,opencode \
  --opcional custo=sim --opcional release=nao --ignorar maquina --trava sim --sem-perguntas
```

Instalar pelo clone:

```sh
git clone https://github.com/bsdesenv/prumo.git
python3 prumo/instalar.py --projeto meu-projeto
```

Instalar pelo agente, como hoje: "Instale o ambiente de IA a partir do projeto prumo". O agente chama o `instalar` por etapa, com as respostas do usuário e as decisões dele:

```sh
python3 "$K/instalar.py" --etapa ignorar --ignorar maquina                      # Passo 2
python3 "$K/instalar.py" --etapa maquina --runtimes claude,opencode \
  --opcional verificar-entrega=sim --opcional navegador=nao                     # Passo 6
python3 "$K/instalar.py" --etapa trava --trava sim                              # Passo 7
```

Ver o que falta, a qualquer hora:

```sh
npx prumo@1.6.0 instalar --simular
```

Atualizar:

```sh
npm view prumo version                # existe versão nova?
npx prumo@1.6.1 atualizar             # diagnóstico, não escreve
npx prumo@1.6.1 atualizar --aplicar
```

Lançar uma versão (mantenedor), da `main`:

1. Commit de versão: "Não lançado" vira `## v1.6.0 (DD/MM/AAAA)`; sobem o `version` do `package.json` e as versões nas docs.
2. `git tag v1.6.0` e push da tag.
3. O `publicar.yml` confere a `main`, testa, confere a versão e deixa a versão em stage.
4. Aprovar com 2FA na aba Staged Packages, ou com `npm stage approve` e o id da versão.
5. Conferir com `npm view prumo@1.6.0` e com `npm audit signatures` num projeto de teste.

## 6. O que depende do usuário

1. **Licença: MIT**, confirmada em 27/11/2026: curta, permissiva e comum em ferramenta de desenvolvimento. **Falta o titular do copyright**, que trava a T-022. O resto do plano anda sem ele; a publicação, não.
2. **Conta npm** com 2FA por chave de segurança ou passkey (WebAuthn), não por código de app.
3. **Org do escopo de `prumo` no npmjs.com**, grátis para pacote público, com a conta como dona. Se o nome não estiver livre, a publicação para e volta ao usuário.
4. **Repositório público.** A proveniência automática só vale para repositório e pacote públicos.
5. **Trusted publisher** no npmjs.com:
   - repositório `bsdesenv/prumo`, workflow `publicar.yml`, sem environment;
   - ação permitida: só stage;
   - configurar só com a tag pronta, porque expira em 2 dias sem publicação;
   - se a página exigir o pacote existente, publicar à mão um `0.0.0` de reserva, com 2FA, e configurar depois.
6. **Aprovar cada versão** com 2FA.
7. **Autorizar push e merge.** O push da branch `feat/instalador-npx`, que roda o CI; e, no fim, o merge na `main`, a tag e a aprovação no npm.

## 7. Execução

### Critérios de aceite

#### AC-001 — Manifesto da instalação (P2, P7, P8)

- O `maquina.json` ganha as chaves de topo `instancias`, `opcionais`, `ignorar` e `pastas`, no formato da seção 4.3.
- Cada instância diz origem, destino, sinal, se é executável, o opcional que a liga e os marcadores de lacuna que carrega.
- Toda cópia que os blocos do Passo 6 fazem hoje está em `pecas` ou em `instancias`. Nenhuma fica só no texto.
- O catálogo `opcionais` tem cada chave com padrão e quem decide. Todo opcional citado por peça ou instância está nele.
- `claude/medir-mcp.py` entra como peça do opcional `custo`. Todo `.claude/` que o `claude/settings.json` chama por `python3` tem destino no manifesto.
- O `atualizar.py` continua lendo só `pecas`.

#### AC-002 — Instalação determinística (P1, P2)

- Num projeto vazio, `instalar --runtimes claude,opencode --sem-perguntas`, com os opcionais do agente em `sim`, cria a árvore que os blocos do Passo 6 criavam, mais o `.claude/medir-mcp.py`.
- Com um runtime só, nada do outro é criado.
- A segunda execução não escreve nada.
- Arquivo que já existe fica intacto e aparece na lista do que foi pulado.
- Sem TTY e sem `runtimes`, com a etapa `maquina`: saída 2, com a flag nomeada. `--etapa ignorar` e `--etapa trava` não pedem `runtimes`.
- `--opcional` com chave fora do catálogo: saída 2, com as chaves válidas.
- `--simular` não escreve e não pergunta.
- O `kit.json` só recebe resposta explícita: flag, TTY ou ambiente anterior detectado.
- `.gitignore`, `.git/info/exclude` e `core.hooksPath` só mudam com resposta explícita, na semântica da seção 4.6. Hook existente ou `core.hooksPath` definido: não mexe e lista.
- Resposta nova que desliga algo não apaga nada: o que sobrou vira pendência.
- Fora de `--projeto`, só as peças de memória do manifesto, pelo `atualizar.py`, com o runtime `claude`. `--projeto` igual ao kit sai 1.
- Não acessa a rede.

#### AC-003 — Atualização sem o git do kit (P3)

- O git do kit só entra quando `git -C KIT rev-parse --show-toplevel` é o próprio KIT.
- Fora disso, histórico, base de merge e versão vêm do pacote.
- Os cenários do `atualizar.test.py` (ok, defasada, editada, adaptada, merge) dão o mesmo estado nos dois modos.
- Arquivo do pacote diferente do registrado: recusa `--aplicar`, como hoje recusa kit sujo.
- Falta a base do merge: não inventa conteúdo e diz o que fazer.
- `gerar-historico.py` leva todos os blobs das peças, falha em clone raso e dá os mesmos bytes a cada execução.
- `--aplicar` grava `porta` no `kit.json`: `clone` ou `npm`.

#### AC-004 — Pendências e retomada (P6)

- O fim do `instalar` e do `--simular` lista o que falta, deduzido do projeto, uma linha por pendência da seção 4.7, com o passo de cada uma.
- Sem pendência, diz "nada pendente".
- Imprime a frase de passagem com o caminho absoluto do kit.
- Resolver uma pendência e rodar de novo tira ela da lista.
- O ambiente anterior continua na lista até `--anterior resolvido`.

#### AC-005 — Pacote npm e porta (P4, P5)

- `npx prumo@X.Y.Z` com `instalar`, `atualizar`, `caminho`, `--help` e `--version` funciona com Node 22+ e `python3` 3.8+.
- Sem `python3`, com Python antigo, com Node antigo ou em `win32`: saída 1, dizendo o que fazer.
- Zero dependências. Nenhum `preinstall`, `install`, `postinstall` ou `prepare`.
- O tarball leva toda origem de peça e de instância, testes e fixtures das peças inclusive. Não leva teste do próprio kit, `docs/`, `avaliacao/` nem `.github/`. São 2 MB no máximo, conferidos pelo `tar -tzf` do tarball real.
- `repository.url`, `publishConfig.access` e `LICENSE` presentes e certos.
- Argumentos e código de saída passam intactos entre o shim e o Python.

#### AC-006 — Duas portas, um resultado (P4)

- O mesmo pedido pelo clone e pelo tarball gera projetos iguais byte a byte, fora `versao`, `atualizado_em` e `porta` do `kit.json`.
- O teste roda sem rede.

#### AC-007 — Publicação com portão humano (P4)

- Tag `v*` dispara a conferência da `main`, os testes, a conferência de versão e o `npm stage publish` por OIDC.
- Tag cujo commit não está na `main` não publica.
- Nenhum segredo no repositório, nenhum token npm.
- Permissão vazia no topo; `contents: read` e `id-token: write` só no job.
- Toda action fixada por SHA de 40 caracteres.
- Tag, `package.json`, CHANGELOG ou versões nas docs divergentes barram antes do publish.
- A versão só fica pública depois da aprovação do mantenedor com 2FA.

#### AC-008 — Documentação acompanha (P1 a P8)

- O COMO-REPLICAR chama o `instalar` por etapa nos Passos 2, 6 e 7, mantém escrita a regra de consentimento e ganha "Retomar".
- O item 11 do Passo 4 aponta para o catálogo do manifesto, sem lista própria de opcionais.
- Toda chamada do `instalar` no roteiro passa pelo argparse real.
- README e ATUALIZAR mostram as três portas com versão fixada. O README fica no que quem chega precisa.
- A DOCUMENTACAO ganha o capítulo do instalador e deixa de citar `guarda` como opcional.
- A skill `ambiente-ia` tenta o `npx` com versão fixada antes de dizer que não achou o kit.
- O CHANGELOG ganha as entradas em "Não lançado".
- Links e `testar.sh` verdes.

#### AC-009 — Perguntas no terminal (P7)

- O TTY pergunta só o que flag e `kit.json` não responderam, na ordem e com o texto da tabela da seção 4.5.
- Enter aceita o padrão mostrado. Nas perguntas de consentimento não há padrão, e Enter deixa pendente.
- Resposta inválida repete a pergunta com as opções.
- Todas as perguntas vêm antes de qualquer escrita. Depois delas, o resumo e "Seguir? [S/n]".
- `n` sai 0 sem escrever. Ctrl-C ou fim da entrada sai 130 sem escrever.
- Opcional que o agente decide não vira pergunta.
- O teste roda num pseudo-terminal, sem dependência nova.

#### AC-010 — Projeto da v1.5.1 atualiza pelo pacote (P3, P4)

- Um projeto instalado pela v1.5.1, com uma peça adaptada, atualiza pelo tarball do HEAD, sem o git do kit.
- Toda peça termina `ok` ou `adaptada`. A adaptada recebe a mudança do kit por merge, com a base tirada do pacote.
- O `kit.json` fica com a versão do pacote e com `porta` `npm`.
- Os harnesses instalados saem verdes.

#### AC-011 — Aviso de versão nova pela porta npm (P4)

- Projeto com `porta` `npm` e sem kit clonado recebe o aviso de versão nova, como o do clone.
- A busca roda uma vez por dia, com tempo curto, e a marca fica no git do projeto.
- Sem `npm`, sem git ou com falha: sai 0 em silêncio.
- A porta clone segue como hoje.

### Ondas e pesos

O peso é o degrau do executor. Ele sai do que resta decidir, e não do tamanho (`spec/templates/roteamento.md`). Tarefa que o plano já desenhou vai ao `mecanico`, e o `pleno` fica com a que nomeia uma decisão em `decidir`.

| Onda | Tarefa | Peso | Por que esse peso |
|---|---|---|---|
| 1 | T-001 Manifesto da instalação | mecanico | formato e lista decididos na 4.3 |
| 1 | T-002 Contrato da linha de comando e respostas | mecanico | contrato inteiro nas 4.4, 4.5 e 4.14 |
| 1 | T-003 Executor de ações | mecanico | tipos de ação fechados na 4.14 |
| 1 | T-004 Histórico do pacote | mecanico | formato e escopo medidos e decididos na 4.9 |
| 1 | T-005 Publicação por tag | mecanico | passos e SHAs decididos na 4.12 |
| 2 | T-006 Perguntas no terminal | mecanico | a tabela da 4.5 |
| 2 | T-007 Cópias da máquina | mecanico | filtro por sinal e opcional decidido na 4.3 |
| 2 | T-008 Git com consentimento | pleno | resta conferir a cobertura sem a armadilha 3 |
| 2 | T-009 Pendências | pleno | resta deduzir cada uma só do estado |
| 2 | T-010 Atualizar sem o git do kit | pleno | resta testar os dois modos sem duplicar e a falta de base |
| 2 | T-011 Pacote e shim | mecanico | `package.json` e checagens decididos na 4.11 |
| 2 | T-012 Aviso pela porta npm | mecanico | desenho na 4.15 |
| 3 | T-013 O instalar inteiro | pleno | resta o formato da saída |
| 3 | T-014 O tarball certo | mecanico | o esperado sai do manifesto |
| 3 | T-015 Projeto da v1.5.1 pelo pacote | pleno | resta a peça e a linha do merge |
| 3 | T-021 Skill pelo npx | mecanico | uma regra, na 4.8 |
| 4 | T-016 O instalacao.test.sh prova o motor | mecanico | troca a extração do roteiro pela chamada |
| 4 | T-017 Duas portas, um resultado | mecanico | passos fechados |
| 4 | T-018 COMO-REPLICAR chama o motor | pleno | resta o que sai do texto |
| 4 | T-019 README e ATUALIZAR | mecanico | o conteúdo da seção 5 |
| 4 | T-020 Capítulo na DOCUMENTACAO | pleno | resta onde o capítulo entra |
| 4 | T-022 Licença | mecanico | espera a escolha do usuário |
| 5 | T-023 CHANGELOG | mecanico | resume o que entrou |

- São 16 tarefas no `mecanico` e 7 no `pleno`. O caminho crítico passa por T-002, pelos módulos da onda 2, por T-013 e pelos testes e docs da onda 4.
- O `limite` é 4: as ondas 1, 2 e 4 rodam em duas levas. Pela regra de 1 strike, tarefa do `mecanico` que falha duas vezes sobe ao `pleno`, e a onda espera.

```plano
limite: 4
justificativa: 23 tarefas em 5 ondas; as ondas 1, 2 e 4 passam de 4 e rodam em duas levas; o gargalo é a revisão de cada leva, não o número de agentes.
parada: teste vermelho para a fila; a T-022 não começa sem o titular do copyright escolhido; workers não commitam, e cada tarefa vira um commit na branch feat/instalador-npx depois do gate da onda; push, merge na main, tag e publicação só com autorização explícita.

### T-001 — Manifesto da instalação [concluida]
- refs: AC-001
- depende: -
- escreve: maquina.json, manifesto.test.py
- possui: ManifestoInstalacao
- le: -
- contexto: seção 4.3 deste plano (formato de instancias, opcionais, ignorar e pastas, e o catálogo), COMO-REPLICAR.md:254-299 (os blocos do Passo 6: cada cp vira instância, com o sinal pelo runtime do destino), COMO-REPLICAR.md:324-348 (a tabela de lacunas: os marcadores de cada instância), COMO-REPLICAR.md:157-186 (os caminhos do Passo 2), claude/settings.json (as chamadas python3 .claude), o _comentario do maquina.json ainda cita guarda
- prova: manifesto.test.py lê o maquina.json real e prova que toda cópia dos blocos do Passo 6 de hoje (a lista fica no teste, não no roteiro) tem entrada em pecas ou em instancias; que toda origem existe; que todo sinal de instância é claude, opencode ou spec; que todo opcional de peça ou instância está no catálogo, e todo item do catálogo tem padrao e decide válidos; que todo marcador de lacunas aparece na origem; que o claude/medir-mcp.py é peça do opcional custo; que todo .claude que o claude/settings.json chama por python3 tem destino no manifesto; e que ignorar.time é docs/ e ignorar.escolha tem os sete caminhos do Passo 2; mutação: tirar o medir-mcp.py do manifesto deixa o teste vermelho
- verifica: python3 manifesto.test.py && python3 atualizar.test.py
- executor: mecanico

### T-002 — Contrato da linha de comando e respostas [concluida]
- refs: AC-002, AC-009
- depende: -
- escreve: instalar.py, instalador/__init__.py, instalador/respostas.py, instalar-cli.test.py
- possui: ContratoCli, Respostas, KitJson
- le: -
- contexto: seções 4.3, 4.4, 4.5, 4.8 e 4.14 deste plano (catálogo, contrato, precedência, gravação só de resposta explícita, os itens que o perguntar recebe, ambiente anterior e a forma de Respostas), atualizar.py:115-123 (detecção de runtimes pelas pastas), atualizar.py:442-447 (leitura do kit.json), o teste monta um kit falso com maquina.json próprio porque a T-001 escreve o real na mesma onda, nesta tarefa o main para depois de resolver as respostas e imprime cada chave com valor e origem e a T-013 liga as etapas, o __init__.py só tem docstring
- prova: instalar-cli.test.py prova, sobre kit falso: --help lista as chaves de --opcional do catálogo e traz exemplos; chave fora do catálogo sai 2 listando as válidas; valor fora de sim ou nao, runtime desconhecido e etapa desconhecida saem 2; sem TTY e sem runtimes, com a etapa maquina, sai 2 nomeando --runtimes, e --etapa ignorar não pede runtimes; --projeto igual ao kit ou dentro dele sai 1; a precedência flag, kit.json, TTY e padrão vale chave a chave, com um perguntar falso; release segue o sinal (config do commitlint ou tag v*) e sem sinal fica pendente; custo sem resposta fica ligado com origem padrao; só origem flag, tty ou deteccao entra em gravaveis; ambiente anterior sem kit.json vira anterior com a lista, e --anterior resolvido grava resolvido; mutação: gravar o padrão deixa o teste vermelho
- verifica: python3 instalar-cli.test.py
- executor: mecanico

### T-003 — Executor de ações [concluida]
- refs: AC-002
- depende: -
- escreve: instalador/acoes.py, instalar-acoes.test.py
- possui: Acoes
- le: -
- contexto: seção 4.14 deste plano (tipos de ação, ordem e relatório), atualizar.py:431-531 (o main: argumentos, saída, retorno e o formato do kit.json gravado), a ação atualizar chama atualizar.main() no mesmo processo com sys.argv montado e o stdout capturado e devolve os dois como estavam
- prova: instalar-acoes.test.py prova, em projeto temporário: copia cria a pasta, nunca sobrescreve e põe o arquivo existente em pulado; executavel liga o bit pelo valor da ação, não pelo modo da origem; linha só acrescenta o que falta e cria o arquivo se preciso; git-config grava pelo git do projeto; kitjson mescla sem apagar chave que já existe (adaptadas, versao) e grava no formato do atualizar.py; atualizar devolve o código e a saída do atualizar.main() sobre um kit git falso com uma peça, restaura sys.argv e stdout, e exceção dentro dele vira falha; descrever lista as mesmas ações sem escrever nada; mutação: copia que sobrescreve deixa o teste vermelho
- verifica: python3 instalar-acoes.test.py
- executor: mecanico

### T-004 — Histórico do pacote [concluida]
- refs: AC-003
- depende: -
- escreve: gerar-historico.py, gerar-historico.test.py
- possui: HistoricoPacote
- le: -
- contexto: seção 4.9 deste plano (formato e a decisão de levar todos os blobs), atualizar.py:85-101 (blob e historico por git log --follow, renomeação incluída), atualizar.py:166-183 (como a peça que é pasta se abre em arquivos)
- prova: gerar-historico.test.py prova, sobre kit git falso com renomeação: historico/pecas.json tem cada origem aberta em arquivos, com atual igual ao blob da árvore e historico igual ao do git log --follow; historico/objetos tem o conteúdo de cada blob do historico; duas execuções dão bytes iguais; clone raso sai 1 dizendo por quê; mutação: sem o --follow, o teste fica vermelho
- verifica: python3 gerar-historico.test.py
- executor: mecanico

### T-005 — Publicação por tag com portão humano [concluida]
- refs: AC-007
- depende: -
- escreve: .github/workflows/publicar.yml, verificar-versao.sh, publicacao.test.sh
- possui: FluxoPublicacao
- le: @RegistroNpm, @GitHubActions
- contexto: publicar.yml roda em push de tags v*; permissions: {} no topo e, no job, contents: read e id-token: write; runs-on ubuntu-24.04; passos: actions/checkout com fetch-depth: 0 e persist-credentials: false; um passo que sai 1 se o commit da tag não está na origin/main, por git merge-base --is-ancestor; actions/setup-python com 3.12; actions/setup-node com node-version 24 e registry-url https://registry.npmjs.org; um passo que compara npm --version com 11.15.0 e roda npm install -g npm@11.15.0 se for menor; sh testar.sh; sh verificar-versao.sh "$GITHUB_REF_NAME"; npm stage publish; nenhum secrets.; cada uses: fixado pelo SHA de 40 caracteres da maior tag da mesma major que o testar.yml usa, achado com git ls-remote --tags (em tag anotada, o SHA da linha ^{}), com a tag em comentário; verificar-versao.sh TAG [RAIZ], com RAIZ padrão na pasta do script: sai 2 sem TAG; sai 1 se TAG diferir de v mais o version do package.json (lido por python3 com json), se o CHANGELOG.md não tiver linha começando por "## TAG (", ou se algum prumo@X.Y.Z em README.md, COMO-REPLICAR.md, ATUALIZAR.md, DOCUMENTACAO.md ou skills/ambiente-ia/SKILL.md trouxer outra versão, nomeando arquivo e linha; sai 0 se tudo bate
- prova: publicacao.test.sh monta raízes falsas em mktemp -d e prova tag certa com saída 0, tag diferente do package.json com 1, CHANGELOG sem o título com 1, versão velha numa doc com 1 e arquivo:linha na mensagem, sem TAG com 2; e lê o publicar.yml para provar que todo uses: tem SHA de 40 caracteres, que não há secrets., que o permissions do topo é {}, que o job tem id-token: write, que a conferência da origin/main vem antes do testar.sh e que o último passo é npm stage publish
- verifica: sh publicacao.test.sh
- executor: mecanico

### T-006 — Perguntas no terminal [concluida]
- refs: AC-009
- depende: T-002
- escreve: instalador/perguntas.py, instalar-perguntas.test.py
- possui: Perguntas
- le: Respostas
- contexto: seção 4.5 deste plano (ordem, texto, opções, padrão, Enter, resposta inválida e fim da entrada), seção 4.14 (a assinatura de perguntar), instalador/respostas.py (o formato dos itens que ele passa ao perguntar)
- prova: instalar-perguntas.test.py prova, com entrada e saída em memória: as perguntas saem na saída de mensagens, na ordem da tabela, e só as que faltam; Enter aceita o padrão mostrado; nas de consentimento, Enter deixa pendente; s, sim, n, nao e não valem sem diferença de caixa; resposta inválida repete a pergunta com as opções; runtimes sem detecção não aceita Enter; fim da entrada levanta KeyboardInterrupt; mutação: padrão em ignorar deixa o teste vermelho
- verifica: python3 instalar-perguntas.test.py
- executor: mecanico

### T-007 — Cópias da máquina [concluida]
- refs: AC-001, AC-002
- depende: T-001, T-002, T-003
- escreve: instalador/copias.py, instalar-copias.test.py
- possui: CopiasMaquina
- le: ManifestoInstalacao, Respostas, Acoes
- contexto: seções 4.3 e 4.14 deste plano (sinal e opcional de cada instância, pastas, a ação atualizar com previstas e o mem do ctx), maquina.json (pecas, instancias, pastas e opcionais), instalador/acoes.py (os tipos de ação), instalador/respostas.py (a forma de Respostas)
- prova: instalar-copias.test.py prova, com o manifesto real e projeto temporário: com claude só, nenhuma ação toca .opencode nem opencode.json, e com opencode só, nenhuma toca .claude; opcional desligado ou pendente não copia a instância dele; as pastas do manifesto entram; executavel vem do manifesto; a ação atualizar vem por último, e previstas bate com o filtro de pecas por sinal, runtime e opcional, com $MEM resolvido pelo ctx; com os dois runtimes e os opcionais do agente em sim, as ações incluem todos os destinos da lista do instalacao.test.sh de hoje; mutação: ignorar o sinal da instância deixa o teste vermelho
- verifica: python3 instalar-copias.test.py
- executor: mecanico

### T-008 — Git com consentimento [concluida]
- refs: AC-002
- depende: T-001, T-002, T-003
- escreve: instalador/git.py, instalar-git.test.py
- possui: GitConsentido
- le: ManifestoInstalacao, Respostas, Acoes
- contexto: seções 4.6 e 4.7 deste plano (maquina, time e nao, o docs/, a trava, nunca desfazer, e as pendências de git), COMO-REPLICAR.md:157-191 (Passo 2 e as três armadilhas), COMO-REPLICAR.md:405-417 (hooks existentes e core.hooksPath), spec/analyze/SKILL.md:123 (checagem 6B: cobertura de ignore nos dois casos), instalador/acoes.py (os tipos de ação)
- prova: instalar-git.test.py prova, em repositórios temporários: maquina põe os sete caminhos no .git/info/exclude e o docs/ no .gitignore; time põe os oito no .gitignore; nao não escreve nada e deixa o docs/ como pendência; linha que já cobre não se repete, inclusive quando o exclude casa antes do .gitignore; caminho já rastreado vira aviso com o git rm --cached; .gitignore mudado pede commit; trava sim grava core.hooksPath; hook próprio em .git/hooks ou core.hooksPath já definido não muda nada e vira pendência; trava nao com o core.hooksPath do kit vira sobra com o git config --unset; projeto sem git, ou fora da raiz do repositório, devolve pendência nas duas etapas; sem resposta, só pendência e nenhuma ação; mutação: escrever sem resposta deixa o teste vermelho
- verifica: python3 instalar-git.test.py
- executor: pleno
- decidir: como conferir a cobertura que já existe sem cair na armadilha 3, quando o exclude casa antes do .gitignore, e como tratar como um só as formas de um mesmo caminho (docs, docs/ e /docs/)

### T-009 — Pendências deduzidas do projeto [concluida]
- refs: AC-004
- depende: T-001, T-002, T-003
- escreve: instalador/pendencias.py, instalar-pendencias.test.py
- possui: Pendencias
- le: ManifestoInstalacao, Respostas, Acoes
- contexto: seção 4.7 deste plano (a tabela de pendências e o módulo de cada uma), seção 4.8 (ambiente anterior), maquina.json (lacunas por instância e catálogo), COMO-REPLICAR.md:33-78 (o que se gera, com os arquivos dos passos de julgamento)
- prova: instalar-pendencias.test.py prova cada linha da seção 4.7 cujo módulo é pendencias, uma por cenário, e que resolver a causa tira a linha; lacuna sai como arquivo:linha na instância e, para cópia ainda por fazer, na linha da origem; sem nada pendente, a lista é vazia; mutação: procurar lacuna fora das instâncias declaradas deixa o teste vermelho
- verifica: python3 instalar-pendencias.test.py
- executor: pleno
- decidir: como achar cada pendência só pelo estado do projeto, sem arquivo de progresso, em especial a sobra de resposta que desligou e o opcional ligado sem o trabalho do agente

### T-010 — Atualizar sem o git do kit [concluida]
- refs: AC-003
- depende: T-002, T-004
- escreve: atualizar.py, atualizar.test.py
- possui: AtualizarPacote
- le: HistoricoPacote, KitJson
- contexto: seções 4.9 e 4.10 deste plano, atualizar.py:81 (KIT), atualizar.py:85-101 (blob e historico), atualizar.py:185-196 (sujas), atualizar.py:349-363 (mesclar), atualizar.py:441 (versão), atualizar.py:452-457 (recusa do kit sujo), atualizar.py:524-529 (gravação do kit.json), gerar-historico.py (formato de historico/pecas.json e de historico/objetos), atualizar.test.py:116 e :329 (rodar e rodar2, onde o kit falso é chamado)
- prova: atualizar.test.py roda os mesmos cenários (ok, defasada, editada, adaptada, merge e conflito) no modo git e no modo pacote, este com o kit copiado sem .git e com o historico gerado, e compara estado e saída; kit dentro de outro repositório git cai no modo pacote; arquivo do pacote diferente do atual registrado recusa --aplicar; base de merge ausente não inventa conteúdo e diz o que fazer; a versão no modo pacote é v mais o version do package.json; --aplicar grava porta clone ou npm no kit.json; mutação: aceitar o git de outro repositório deixa o teste vermelho
- verifica: python3 atualizar.test.py
- executor: pleno
- decidir: como o atualizar.test.py roda os mesmos cenários nos dois modos sem duplicar o kit falso, e a mensagem quando falta a base do merge

### T-011 — Porta npm: package.json e o shim [concluida]
- refs: AC-005
- depende: T-002
- escreve: package.json, bin/prumo.mjs, bin/prumo.test.mjs, .gitignore
- possui: PacoteNpm
- le: ContratoCli
- contexto: seções 4.1, 4.4, 4.11 e 4.13 deste plano (subcomandos, python3 -E -s, package.json, files e as checagens do shim), instalar.py (o uso errado sai 2, para o teste de repasse), o .gitignore ganha /historico/ e *.tgz, o OpenCode/package.json continua sendo só peça
- prova: bin/prumo.test.mjs prova --help, --version (o version do package.json), caminho (a pasta do pacote), o repasse de argumentos e do código de saída ao instalar.py (uso errado sai 2) e ao atualizar.py (--help sai 0), e, pela função de checagem exportada, falta de python3, python3 abaixo de 3.8, Node abaixo de 22 e win32, cada um com saída 1 e o que instalar; o shim chama o Python sem shell; o package.json não tem preinstall, install, postinstall nem prepare, e o files cobre as pastas e os arquivos da seção 4.11
- verifica: node bin/prumo.test.mjs
- executor: mecanico

### T-012 — Aviso de versão nova pela porta npm [concluida]
- refs: AC-011
- depende: T-002
- escreve: claude/hooks/aviso-kit.py, claude/hooks/aviso-kit.test.py
- possui: AvisoNpm
- le: KitJson
- contexto: seção 4.15 deste plano, claude/hooks/aviso-kit.py (achar_kit, a marca antes da busca e a comparação de versões), claude/hooks/aviso-kit.test.py (os cenários de hoje)
- prova: aviso-kit.test.py prova, com um npm falso no PATH: kit.json com porta npm e sem kit achado busca a versão uma vez por dia, com tempo curto, guarda a marca e a versão no git do projeto e avisa quando a do registro é maior; sem npm, sem git ou com falha, sai 0 em silêncio; porta clone segue como hoje; os cenários de hoje continuam verdes; mutação: buscar a cada sessão deixa o teste vermelho
- verifica: python3 claude/hooks/aviso-kit.test.py
- executor: mecanico

### T-013 — O instalar inteiro [concluida]
- refs: AC-002, AC-004, AC-009
- depende: T-006, T-007, T-008, T-009
- escreve: instalar.py, instalar.test.py, instalar-cli.test.py
- possui: InstaladorIntegrado
- le: Perguntas, CopiasMaquina, GitConsentido, Pendencias
- contexto: seções 4.4 a 4.8 e 4.14 deste plano (a ordem das etapas e das ações, o kitjson antes do atualizar, o resumo antes de escrever, as saídas e a frase), instalar.py (o main de hoje para depois das respostas), instalador/acoes.py (executar e descrever), o kit do teste é o clone do HEAD com instalar.py e a pasta instalador por cima, como no instalacao.test.sh, o --simular também nunca pergunta (como o --sem-perguntas), kit.json ilegível faz a ação kitjson levantar ValueError e o instalar sair 1 dizendo para corrigir ou apagar o arquivo; o instalar-cli.test.py antigo passa a montar o kit falso com o motor completo e um atualizar vazio, porque o fallback de kit sem motor não existe mais
- prova: instalar.test.py prova, pela linha de comando: projeto vazio com --runtimes claude,opencode e os opcionais do agente em sim cria a árvore e sai 0; a segunda execução não escreve nada; --simular não escreve e lista as mesmas ações e pendências; --etapa ignorar roda sem runtimes; o kit.json tem as respostas explícitas antes do atualizar rodar; atualizar que sai 1 vira pendência, e exceção vira saída 1; o stdout traz o resultado e a frase com o caminho absoluto do kit, e o stderr os avisos; fora do projeto, só as peças de memória em $MEM; num pseudo-terminal (pty, da biblioteca padrão), as perguntas saem, o resumo pede Seguir, n sai 0 sem escrever, e Ctrl-C sai 130 sem escrever; o instalar-cli.test.py continua provando a precedência e as saídas 2 do contrato, agora sobre o motor completo; mutação: pular o resumo no TTY deixa o teste vermelho
- verifica: python3 instalar.test.py
- executor: pleno
- decidir: o formato da saída, a ordem das seções no stdout e como o resumo do TTY reaproveita o descrever do --simular

### T-014 — O tarball certo [concluida]
- refs: AC-005
- depende: T-001, T-004, T-011
- escreve: empacotamento.test.sh
- possui: TarballConferido
- le: ManifestoInstalacao, HistoricoPacote, PacoteNpm
- contexto: seção 4.11 deste plano (o que entra e o que fica fora), instalacao.test.sh (o clone do HEAD com os arquivos sob teste por cima), por cima do clone só o package.json e a pasta bin, npm pack de verdade e não --dry-run (o dry-run não roda o prepack e deixa o historico de fora), um __pycache__ com .pyc plantado no clone antes do pack, que não pode ir ao tarball
- prova: empacotamento.test.sh monta o clone do HEAD com o package.json e o bin por cima, roda npm pack com cache próprio, lista o tarball com tar -tzf e compara com o esperado, calculado do manifesto: toda origem de peça e de instância (testes e fixtures das peças inclusive), instalar.py, a pasta instalador, atualizar.py, maquina.json, conferir-maquina.sh, historico, bin, os roteiros da seção 4.11, README e package.json; nenhum teste do próprio kit, docs/, avaliacao/ ou .github/; 2 MB no máximo; --version pelo npm exec do tarball; mutação: tirar uma pasta do files deixa o teste vermelho
- verifica: sh empacotamento.test.sh
- executor: mecanico

### T-015 — Projeto da v1.5.1 atualiza pelo pacote [concluida]
- refs: AC-010
- depende: T-010, T-011
- escreve: migracao.test.sh, verificar-entrega.test.sh
- possui: MigracaoProvada
- le: AtualizarPacote, PacoteNpm
- contexto: seção 4.9 deste plano, instalacao.test.sh de hoje (projeto de fixture, HOME e git isolados, os blocos do Passo 6 extraídos do roteiro e as lacunas preenchidas: o mesmo, num clone na tag v1.5.1), o risco R8 deste plano (npm exec do tarball sem rede), as peças não core que mudaram entre a v1.5.1 e o HEAD são claude/precos.json, claude/statusline.py e claude/medir-consumo.py, por cima do clone do HEAD só o atualizar.py, o gerar-historico.py, o package.json e o verificar-entrega.test.sh; o portão é instância e não é atualizado, então o harness do portão passa a detectar a etapa preambulo no portão ao lado e a seguir as etapas que ele tiver
- prova: migracao.test.sh instala um projeto de fixture pela v1.5.1 (os blocos do Passo 6 da tag, num clone na tag), adapta uma peça não core e a registra com --portada, empacota o HEAD e roda atualizar --aplicar pelo tarball: toda peça termina ok ou adaptada, a adaptada recebe a mudança do kit por merge com a base tirada de historico/objetos, o .claude/medir-mcp.py entra, o kit.json fica com a versão do pacote e porta npm, e os harnesses instalados saem verdes, inclusive o do portão num portão antigo sem a etapa preambulo; mutação: pacote sem historico/objetos deixa a adaptada em conflito e o teste vermelho
- verifica: sh migracao.test.sh
- executor: pleno
- decidir: qual peça não core adaptar e em que linha, para o merge com a mudança entre a v1.5.1 e o HEAD sair limpo, e o que conferir na saída do atualizar

### T-016 — O instalacao.test.sh prova o motor [concluida]
- refs: AC-002
- depende: T-013
- escreve: instalacao.test.sh
- possui: -
- le: InstaladorIntegrado
- contexto: instalacao.test.sh (os blocos do Passo 6 deixam de ser extraídos do roteiro e viram chamadas do instalar.py), seções 4.4 e 4.16 deste plano (flags, e o que vai por cima do clone), por cima do clone: instalar.py, a pasta instalador, atualizar.py, maquina.json e claude/settings.json
- prova: instalacao.test.sh não lê mais blocos do COMO-REPLICAR; chama o instalar.py com --etapa ignorar --ignorar maquina e depois com --etapa maquina, as respostas da fixture e os opcionais do agente em sim, sem perguntas; as três cobranças de hoje continuam (as instâncias da lista do próprio harness, o diagnóstico sem cópia fora de dia e os harnesses instalados verdes), e a lista ganha o .claude/medir-mcp.py
- verifica: sh instalacao.test.sh
- executor: mecanico

### T-017 — Duas portas, um resultado [concluida]
- refs: AC-006
- depende: T-011, T-013
- escreve: portas.test.sh
- possui: -
- le: InstaladorIntegrado, PacoteNpm
- contexto: passos do teste, nesta ordem: 1) TMP por mktemp -d, com trap que apaga no fim, e HOME e GIT_CONFIG_GLOBAL dentro dele; 2) git clone do kit (HEAD) para $TMP/kit, com instalar.py, a pasta instalador, atualizar.py, maquina.json, gerar-historico.py e a pasta bin por cima; 3) dentro de $TMP/kit, npm pack --pack-destination $TMP com npm_config_cache=$TMP/cache; TARBALL é o único *.tgz em $TMP; 4) dois projetos, $TMP/a e $TMP/b, cada um com git init; 5) porta clone: python3 $TMP/kit/instalar.py --projeto $TMP/a --runtimes claude,opencode, os opcionais do agente em sim, --ignorar nao --trava nao --sem-perguntas; 6) porta pacote: npm exec --offline --yes --package=$TARBALL -- prumo instalar com os mesmos argumentos e --projeto $TMP/b, também com npm_config_cache=$TMP/cache; 7) diff -r --exclude=.git --exclude=kit.json entre $TMP/a e $TMP/b tem de sair vazio; 8) os dois kit.json comparados por python3 sem as chaves versao, atualizado_em e porta; 9) os dois códigos de saída iguais; mensagens no padrão do instalacao.test.sh; se o npm exec offline pedir rede, o R8 deste plano diz o caminho
- prova: o teste passa no HEAD; numa execução de prova à mão, apagar um arquivo de $TMP/b antes do diff faz o teste falhar
- verifica: sh portas.test.sh
- executor: mecanico

### T-018 — COMO-REPLICAR chama o motor [concluida]
- refs: AC-008
- depende: T-013
- escreve: COMO-REPLICAR.md, roteiro.test.sh
- possui: RoteiroAgente
- le: InstaladorIntegrado
- contexto: COMO-REPLICAR.md (Passos 2, 4 no item 11, 6 e 7, e a regra de consentimento em :182), seções 4.2 e 4.4 a 4.8 deste plano, o roteiro ganha a seção Retomar, a tabela de lacunas e o que pede julgamento ficam no texto
- prova: roteiro.test.sh prova que o Passo 6 não tem mais cp do kit; que cada chamada do instalar nos Passos 2, 6 e 7 e no Retomar, rodada com --simular num projeto temporário, não sai 2; que a regra de nunca escrever em .git/ nem no .gitignore por conta própria continua escrita; e que o item 11 do Passo 4 aponta para o catálogo do manifesto, sem lista própria de opcionais; mutação: uma flag inventada no roteiro deixa o teste vermelho
- verifica: sh roteiro.test.sh && python3 verificar-links.py COMO-REPLICAR.md
- executor: pleno
- decidir: o que sai do texto dos Passos 2, 6 e 7 para o instalar sem perder a regra de consentimento, e onde entra a seção Retomar

### T-019 — README e ATUALIZAR com as três portas [concluida]
- refs: AC-008
- depende: T-011, T-013
- escreve: README.md, ATUALIZAR.md
- possui: -
- le: InstaladorIntegrado, PacoteNpm
- contexto: README.md:45-70 (requisitos, clone e a frase para o agente), ATUALIZAR.md (como se atualiza hoje), seção 5 deste plano (o dia a dia), toda menção prumo@ usa 1.6.0, a versão do package.json, o README fica no que quem chega precisa e o detalhe mora na DOCUMENTACAO
- prova: o README mostra as três portas (npx, clone e agente) com versão fixada e o node no requisito do npx; o ATUALIZAR mostra a atualização pelo npx e pelo clone; links verdes
- verifica: python3 verificar-links.py README.md ATUALIZAR.md
- executor: mecanico

### T-020 — Capítulo do instalador na DOCUMENTACAO [concluida]
- refs: AC-008
- depende: T-001, T-005, T-010, T-011, T-012, T-013
- escreve: DOCUMENTACAO.md
- possui: -
- le: ManifestoInstalacao, FluxoPublicacao, AtualizarPacote, PacoteNpm, AvisoNpm, InstaladorIntegrado
- contexto: DOCUMENTACAO.md (o índice, os capítulos vizinhos e a linha 1147, que ainda cita guarda como opcional), seção 4 deste plano
- prova: a DOCUMENTACAO ganha o capítulo do instalador (portas, etapas, perguntas, catálogo de opcionais, chaves do kit.json, modo pacote do atualizar, aviso pela porta npm, publicação e aprovação), o índice aponta para ele, a linha 1147 deixa de citar guarda, e os links ficam verdes
- verifica: python3 verificar-links.py DOCUMENTACAO.md
- executor: pleno
- decidir: onde o capítulo entra no índice, e o que dele já mora em outro capítulo e vira ponteiro

### T-021 — A skill acha o kit pelo npx [concluida]
- refs: AC-008
- depende: T-011
- escreve: skills/ambiente-ia/SKILL.md
- possui: -
- le: PacoteNpm
- contexto: skills/ambiente-ia/SKILL.md:10-21 (como acha o kit), seção 4.8 deste plano
- prova: quando a linha de busca não acha o kit, a skill roda npx --yes prumo@1.6.0 caminho e usa o resultado como K; sem npx, para e avisa como hoje, agora com as duas saídas (clonar o kit, ou instalar o node para o npx)
- verifica: python3 verificar-links.py skills/ambiente-ia/SKILL.md
- executor: mecanico

### T-022 — Licença [concluida]
- refs: AC-005
- depende: T-011, T-014
- escreve: LICENSE, package.json, empacotamento.test.sh
- possui: -
- le: -
- contexto: seção 6 deste plano (licença MIT, confirmada pelo usuário), o titular e o ano do LICENSE vêm do usuário
- prova: LICENSE na raiz com o texto da licença escolhida; o license do package.json com o identificador SPDX dela; o empacotamento.test.sh passa a exigir o LICENSE no tarball e o license igual ao SPDX
- verifica: sh empacotamento.test.sh
- executor: mecanico

### T-023 — CHANGELOG [concluida]
- refs: AC-008
- depende: T-012, T-015, T-016, T-017, T-018, T-019, T-020, T-021, T-022
- escreve: CHANGELOG.md
- possui: -
- le: -
- motivo_depende: as entradas descrevem o que as tarefas entregaram, e só se escrevem com tudo integrado
- contexto: CHANGELOG.md:7 (Não lançado e o formato das entradas), seções 4 e 5 deste plano
- prova: Não lançado ganha as entradas do instalador, das perguntas, da porta npm, do modo pacote do atualizar, do aviso pela porta npm, do medir-mcp.py que passa a ser instalado e da publicação, com a linha do que quem atualiza faz: o atualizar acusa o .claude/medir-mcp.py feito à mão como editada, e o --trocar resolve
- verifica: python3 verificar-links.py CHANGELOG.md
- executor: mecanico
```

## 8. Controle

| O que mede | Como | Quando |
|---|---|---|
| As escolhas do terminal | `instalar.test.py`, num pseudo-terminal | todo push |
| As duas portas dão o mesmo projeto | `portas.test.sh`, dentro do `testar.sh` | todo push |
| Projeto antigo atualiza pelo pacote | `migracao.test.sh` | todo push |
| Tarball enxuto e completo | `empacotamento.test.sh`: esperado tirado do manifesto, 2 MB no máximo | todo push |
| Atualização igual com e sem git | `atualizar.test.py` nos dois modos | todo push |
| O roteiro só mostra flag que existe | `roteiro.test.sh` | todo push |
| O grafo do plano | `verificar-plano.sh` | a cada gate de onda |
| Versão coerente | `verificar-versao.sh` | toda tag |
| Assinatura e proveniência | `npm audit signatures` num projeto de teste | primeira versão aprovada |
| Custo da instalação | `claude/medir-consumo.py` numa instalação de referência pelo agente, antes e depois | antes do merge na `main` |

## 9. Riscos

| # | Risco | Sinal | Resposta |
|---|---|---|---|
| R1 | A página do trusted publisher pode exigir o pacote já existente; a doc não diz | a página não aceita o nome | publicar à mão um `0.0.0` de reserva, com 2FA, e configurar depois |
| R2 | A configuração expira em 2 dias sem publicação | o publish falha no OIDC | configurar só com a tag pronta; se expirar, refazer |
| R3 | A doc do stage não diz se a versão aprovada leva proveniência | `npm audit signatures` sem atestado | registrar na DOCUMENTACAO e decidir: ficar sem proveniência, ou trocar o stage por environment com revisor no GitHub e publicação direta |
| R4 | O npm do runner abaixo de 11.15.0 | `npm stage` desconhecido | o passo de conferência instala `npm@11.15.0` exato |
| R5 | O histórico cresce e o tarball passa de 2 MB | `empacotamento.test.sh` vermelho | cortar para os blobs de tags, e avisar que adaptação feita fora de tag perde a base |
| R6 | O npm limpa o cache do `npx` no meio da instalação pelo agente | o caminho do kit some | rodar `caminho` de novo; as pendências vêm do projeto, não do cache |
| R7 | `engines` só avisa, e Node antigo roda o shim | erro de sintaxe em vez de mensagem | sintaxe simples no shim e conferência da versão no começo |
| R8 | `npm exec --offline` com tarball local pede rede | `portas.test.sh` ou `migracao.test.sh` falha sem rede | trocar por `npm install --offline` do tarball numa pasta temporária e chamar o bin dali |
| R9 | O `instalar` diverge do COMO-REPLICAR | o texto descreve cópia que o motor não faz | o roteiro deixa de ter blocos de cópia, e o `roteiro.test.sh` roda cada chamada dele pelo argparse real |
| R10 | O pseudo-terminal oscila no runner | `instalar.test.py` vermelho só no CI, sem mudança | leitura com prazo, por `select`, nunca espera fixa; reproduzir com o git e o Python do runner |
| R11 | Tarefa de contrato no `mecanico` erra a forma de `Respostas` ou da ação | a onda 2 vermelha pela forma, não pela lógica | regra de 1 strike: a tarefa sobe ao `pleno`, e a onda 2 espera |
| R12 | A `main` anda enquanto a branch vive | conflito no merge da `main`, ou versão divergente nas docs | merge da `main` na branch a cada lançamento; o `verificar-versao.sh` pega versão velha |
| R13 | O `atualizar.main()` no mesmo processo deixa estado | segunda chamada no mesmo processo dá outro resultado | a ação restaura `sys.argv` e o stdout, e o `instalar` chama o atualizar uma vez por execução |
| R14 | Projeto que copiou o `medir-mcp.py` à mão | o atualizar acusa `.claude/medir-mcp.py` editada | `--trocar`, dito no CHANGELOG |

## 10. Como desfazer

- **Branch:** enquanto não entra na `main`, desfazer é apagar a branch.
- **Versão ruim publicada:** `npm deprecate prumo@1.6.0 "use a 1.6.1"` e uma versão de correção. Não usar `unpublish`.
- **Versão em stage com problema:** `npm stage reject` antes de aprovar.
- **Código na `main`:** reverter o merge da branch. Clone e agente voltam ao fluxo de hoje.
- **Projeto instalado:** o `instalar` só cria arquivos.
  - `git status` e `git clean -n` mostram o que entrou.
  - Remover o que for do kit.
  - `git config --unset core.hooksPath`, se a trava entrou.

## 11. Fora do escopo

- PyPI e `uvx`.
- Plugin do Claude Code.
- Porta `npx github:bsdesenv/prumo` documentada.
- Homebrew.
- Windows sem WSL e suporte oficial a macOS.
- Telemetria.
- Saída `--json`.
- O `instalar` e o `atualizar` consultando versão nova pela rede. O aviso fica com o `aviso-kit.py` (seção 4.15).
- Plugin do OpenCode como pacote npm.
- Fixar por SHA as actions do `testar.yml`.
- Subir o piso do Python.

## Fontes

Lidas em 26 e 27/11/2026.

- GitHub Spec Kit: https://github.github.io/spec-kit/ e https://github.com/github/spec-kit
- BMAD Method: https://github.com/bmad-code-org/BMAD-METHOD
- shadcn CLI: https://ui.shadcn.com/docs/cli
- Copier, atualização: https://copier.readthedocs.io/en/stable/updating/
- npx: https://docs.npmjs.com/cli/v11/commands/npx
- package.json: https://docs.npmjs.com/cli/v11/configuring-npm/package-json
- Scripts do npm: https://docs.npmjs.com/cli/v11/using-npm/scripts
- Trusted publishing: https://docs.npmjs.com/trusted-publishers
- Staged publishing: https://docs.npmjs.com/staged-publishing
- Proveniência: https://docs.npmjs.com/generating-provenance-statements
- Plano do GitHub para o npm: https://github.blog/security/supply-chain-security/our-plan-for-a-more-secure-npm-supply-chain/
- Plugins do Claude Code: https://code.claude.com/docs/en/plugins
- Plugins do OpenCode: https://opencode.ai/docs/plugins/
- Guia de linha de comando: https://clig.dev/
- Agenda do Node: https://github.com/nodejs/Release/blob/main/schedule.json
- GitHub Actions, uso seguro: https://docs.github.com/en/actions/reference/security/secure-use
