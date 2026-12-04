# Instalador com experiência de produto: seletor por seta, cabeçalho e remover moderno

> 27/11/2026 · kit `prumo` · status: concluído em 04/12/2026, as 10 tarefas estão `[concluida]`, e o [281126-trio-cli-experiencia](281126-trio-cli-experiencia.md) (linha 145) diz que a experiência atual as implementa · branch `feat/instalador-npx`

**Resumo**

- O `instalador` ganha a cara dos CLIs modernos: caixa de abertura com o que é, versão, autor,
  repositório e licença; perguntas com `◇`, trilho `│`, ponteiro `❯`, checkbox `◉/○`, dica de
  teclas e rodapé; execução em tarefas com `◆`, spinner e barra `████░░`; caixa de conclusão.
- Seleção por seta de verdade: `↑/↓` move, espaço marca, `a` alterna todos, Enter confirma,
  Esc/Ctrl-C cancela com 130. Raw mode com `termios`/`tty` da stdlib; sem TTY cai no modo linha
  atual, e `--sem-perguntas` continua igual.
- Tema truecolor com queda para 256, 16 cores e sem cor (`NO_COLOR`, `TERM=dumb`, pipe). Zero
  dependência: tudo em ANSI escrito à mão.
- `rodapé` vira opcional separado do `custo`: statusline com custo/contexto/cache; o `precos.json`
  é compartilhado por `custo` e `rodapé` via `requer` no manifesto. O `custo` antigo do `kit.json`
  é migrado para não quebrar projeto existente.
- O `remover` usa a mesma caixa, a mesma confirmação por seta (padrão **não**) e o mesmo resumo.
- 9 tarefas em 5 ondas, na mesma branch e na 1.6.0.

## 1. O problema

1. **P1 — Falta apresentação.** O `instalar` abre direto no cabeçalho técnico, sem dizer o que o
   kit é, quem mantém, onde está o repositório ou a licença. Um instalador de produto se apresenta.
2. **P2 — Pergunta digitada.** O terminal pede que a pessoa digite `claude,opencode`, `maquina`,
   `sim`; os instaladores modernos (clack, Charm/Huh, create-next-app) selecionam com seta e
   espaço.
3. **P3 — Granularidade.** O módulo `custo` é um bloco de 17 peças; não dá para instalar só o
   rodapé (`statusline`) sem medidor, avisos e skill.
4. **P4 — Execução sem tarefas.** A saída é uma lista de linhas; falta a tarefa com spinner e a
   barra de progresso que dizem “está andando” e “quanto falta”.
5. **P5 — Remover sem a mesma experiência.** A remoção tem confirmação digitada e não tem caixa
   de abertura/conclusão.

## 2. O que a pesquisa diz

| Fonte | O que entra |
|---|---|
| clack (`@clack/prompts`) | `intro`/`outro`, trilho `│`, marcador `◇`, `select`/`multiselect` com dica por opção, rodapé de teclas, `spinner`, `progress`, `tasks`, `note`/`box` |
| Charm (Lip Gloss/Huh) | bordas arredondadas, padding, truecolor, temas, formulários e barra de progresso |
| create-t3-app / create-next-app | escolhas modulares com “recomendados” e flags de CI |
| opencode | remoção com `--dry-run`, confirmação e `--force` |
| clig.dev | cor e animação só em TTY; stdin TTY para perguntar; 130 no Ctrl-C |

## 3. A proposta

| Peça | O que é | Onde mora |
|---|---|---|
| `instalador/ui.py` | tema (truecolor/256/16/sem cor), caixas arredondadas, barra, marcas e tarefas | já existe, cresce |
| `instalador/terminal.py` | leitura de teclas e os seletores: único, múltiplo, confirmação | novo |
| `instalador/perguntas.py` | usa o seletor quando há TTY; modo linha fora dele | já existe, troca o motor |
| `instalador/respostas.py` | pergunta única de módulos (`custo`, `rodapé`, `release`) e migração do `custo` antigo | já existe, estende |
| `maquina.json` | `rodapé` no catálogo; statusline nele; `precos.json` com `requer` | já existe, muda |
| `instalador/copias.py` / `pendencias.py` / `atualizar.py` | honram `requer` e o legado | já existem, ajustam |
| `instalar.py` / `remover.py` | abertura, resumo, tarefas, conclusão | já existem, trocam a saída |

## 4. As escolhas

### 4.1 Tema e quando enfeita

- Paleta fixa, com queda por perfil de cor:
  - truecolor (`COLORTERM=truecolor|24bit`): `#7AA2F7` acento, `#BB9AF7` destaque, `#9ECE6A` ok,
    `#E0AF68` aviso, `#F7768E` erro, `#565F89` fraco, `#C0CAF5` texto;
  - 256 cores: 111, 141, 114, 179, 203, 60, 189;
  - 16 cores: 36, 35, 32, 33, 31, 2, 0.
- Sem cor quando não há TTY, `NO_COLOR` com valor, `TERM=dumb` ou perfil nenhum.
- Caixas com `╭ ╮ ╰ ╯ ─ │`; sem TTY, `+ - |`. Conteúdo envolto na largura, piso 60 e teto 100.
- Nada de emoji; `◆ ◇ ❯ ◉ ○ ✓ ! ✗ █ ░ ⠋` são glifos de texto.

### 4.2 O seletor do terminal

- `instalador/terminal.py`, stdlib: `termios`, `tty`, `select`, `os`.
- `selecionar(titulo, opcoes, indice)`, `multiselecionar(titulo, opcoes, marcados, minimo)` e
  `confirmar(titulo, padrao)`, com opções `{valor, rotulo, dica, desabilitado}`.
- Teclas: `↑/↓` e `k/j` movem; espaço alterna no múltiplo; `a` alterna todos; Enter confirma;
  `1..9` pulam para a opção; Esc e Ctrl-C cancelam com `KeyboardInterrupt` (o chamador sai 130).
- Renderização em bloco, redesenhado no lugar: título `◇`, linhas com `│  `, ponteiro `❯`,
  checkbox `◉/○`, dica por opção em `fraco`, rodapé `↑/↓ mover · espaço marcar · enter confirmar`.
  No fim, a pergunta vira `◆ Título  resposta` (o resultado fica no histórico).
- Sem TTY ou sem `termios`: `disponivel()` é falso e `perguntas.py` usa o modo linha de hoje.
- Ctrl-C restaura termios, mostra o cursor e relança.

### 4.3 A abertura, o resumo e a conclusão

```
╭──────────────────────────────────────────────────────────────╮
│  ◆ prumo 1.6.0                                           │
│  O ambiente de IA padrão para o seu projeto.                 │
│                                                              │
│  spec/ como fonte de verdade · skills e subagentes ·         │
│  travas de commit · custo e memória                          │
│                                                              │
│  Claude Code + opencode · github.com/bsdesenv/prumo       │
│  MIT · Bruno Santos                                          │
╰──────────────────────────────────────────────────────────────╯
```

- A abertura sai sempre (no não-TTY, sem bordas e em linhas simples) e o `--simular` acrescenta a
  marca de simulação.
- Antes de escrever, uma caixa `Resumo` com agentes, módulos, ignore e trava; depois o plano e
  `Seguir?` (seletor Sim/Não, Enter aceita Sim).
- Na execução, cada tarefa vira uma linha `◆` com spinner enquanto roda e mensagem no fim:
  pastas/cópias com `████░░ 14/17`, peças do kit sob spinner, trava, ignore. O dump do
  `atualizar.py` continua fora; a pendência dele traz a primeira linha.
- No fim, caixa `Instalação concluída` com contagem, pendências numeradas, a frase de passagem e
  autor/repositório/licença. No `remover`, `Remoção concluída` com o caminho do backup.

### 4.4 Os módulos e o rodapé

- `rodapé` entra no catálogo: padrão ligado, decisão do usuário, descrição “statusline com custo,
  contexto e cache”.
- As duas peças do `statusline` passam de `opcional: custo` para `opcional: rodape`.
- `precos.json` deixa de ser opcional e ganha `requer: ["custo", "rodape"]`: entra quando qualquer
  um dos dois está ligado, e sai quando os dois estão desligados.
- A pergunta de módulos vira uma só, multiseleção, com `custo`, `rodapé` e `release`; só aparecem
  as chaves ainda sem resposta de flag/`kit.json`. `custo` e `rodapé` só aparecem com `claude`.
- O `custo` antigo de um `kit.json` existente é migrado: se `custo` está gravado e `rodape` não,
  `rodape` herda o valor de `custo`. `--opcional custo=sim|nao` continua funcionando e, sem
  `--opcional rodape`, vale para os dois.
- `copias.py`, `pendencias.py` e `atualizar.py` honram `requer` e o legado; `manifesto.test.py`
  valida que toda chave de `requer` existe no catálogo e que ninguém tem `opcional` e `requer`
  juntos.

### 4.5 O remover

- Mesma abertura e mesma caixa de conclusão.
- A confirmação passa a ser um seletor `❯ não / sim` com padrão **não**; Enter não remove.
  `--sem-perguntas` continua obrigatório sem TTY.

## 5. O dia a dia

```sh
npx prumo@1.6.0 instalar
npx prumo@1.6.0 instalar --simular
npx prumo@1.6.0 remover
npx prumo@1.6.0 remover --simular
```

## 6. O que depende do usuário

Nada novo. O corte `custo + rodapé` foi aprovado em 27/11/2026; o merge na `main` segue esperando
o teste do usuário.

## 7. Execução

### Critérios de aceite

#### AC-201 — Cara de produto

- Abertura com nome, versão, o que o kit é, o que instala, repositório, licença e autor.
- Resumo antes de escrever; execução em tarefas com `◆`, spinner e barra; conclusão em caixa.
- Nenhuma linha passa da largura; cor só em TTY, com queda truecolor/256/16/sem cor.
- Fora de TTY: caixas ASCII, sem ANSI, sem animação.

#### AC-202 — Seleção por seta

- `↑/↓`, espaço, `a`, Enter e Esc/Ctrl-C funcionam como descritos; mínimo de uma escolha nos
  agentes; Enter aceita o padrão nos sim/não.
- Sem TTY ou sem `termios`, o modo linha de hoje continua idêntico; 130 no Ctrl-C.

#### AC-203 — Rodapé e `requer`

- `rodapé` no catálogo; statusline sob ele; `precos.json` com `requer` e sem `opcional`.
- `copias`, `pendencias` e `atualizar` honram `requer`; o `kit.json` antigo com `custo` migra
  `rodape`; `--opcional custo` continua valendo.

#### AC-204 — Módulos e legado

- Uma pergunta de módulos, com `custo`, `rodapé` e `release`, só com as chaves sem resposta.
- Respostas gravadas só quando explícitas; precedência flag → kit.json → terminal → padrão.

#### AC-205 — Remover com a mesma experiência

- Abertura, confirmação por seta com padrão não, conclusão em caixa e backup apontado.

#### AC-206 — Documentação

- README, DOCUMENTACAO e CHANGELOG com a abertura, os módulos e o rodapé.

### Ondas e pesos

| Onda | Tarefa | Peso | Por quê |
|---|---|---|---|
| 1 | T-201 Tema, caixa e barra | mecanico | contrato na 4.1 e na 4.3 |
| 1 | T-203 Manifesto: rodapé e requer | mecanico | formato fechado na 4.4 |
| 2 | T-202 Seletor de terminal | pleno | teclas, termios e bordas pedem julgamento |
| 2 | T-206 Cópias e pendências: requer | mecanico | regra única da 4.4 |
| 2 | T-207 Atualizar: requer e legado | pleno | dois modos e migração |
| 3 | T-204 Perguntas com setas | pleno | integra o seletor no contrato existente |
| 3 | T-209 Remover moderno | pleno | confirmação destrutiva |
| 4 | T-205 Respostas: módulos e legado | pleno | pergunta composta e precedência |
| 5 | T-208 Instalar com abertura, tarefas e conclusão | pleno | encaixa tudo |
| 6 | T-210 Documentação e CHANGELOG | mecanico | resume o que entrou |

- 3 no `mecanico`, 7 no `pleno`. O `limite` é 4; todas as ondas cabem. Pela regra de 1 strike,
  tarefa do `mecanico` que falha duas vezes sobe ao `pleno`.

```plano
limite: 4
justificativa: 10 tarefas em 6 ondas (2, 3, 2, 1, 1 e 1), caminho critico 6; nenhuma passa do limite
parada: teste vermelho para a fila; workers não commitam, e cada tarefa vira um commit na branch feat/instalador-npx depois do gate da onda; push só com autorização; merge na main, tag e publicação só depois do teste do usuário.

### T-201 — Tema, caixa e barra [concluida]
- refs: AC-201
- depende: -
- escreve: instalador/ui.py, ui.test.py
- possui: Tema
- le: -
- contexto: seção 4.1 e o mockup da 4.3 deste plano (paleta truecolor/256/16, caixas arredondadas com queda ASCII, barra, largura, quando enfeita), os helpers atuais de instalador/ui.py (cor, símbolo, envolver, etapas, pendencias, Spinner)
- prova: ui.test.py prova: perfil truecolor/256/16/sem cor com COLORTERM, TERM e NO_COLOR, e nenhuma cor fora de TTY; caixa com borda, padding e conteúdo envolto dentro da largura, ASCII fora de TTY; barra cheia/vazia e contagem X/Y; as provas antigas de símbolo, passo, etapas e pendências continuam; mutação: cor fora de TTY deixa o teste vermelho
- verifica: python3 ui.test.py
- executor: mecanico

### T-202 — Seletor de terminal [concluida]
- refs: AC-202
- depende: T-201
- escreve: instalador/terminal.py, terminal.test.py
- possui: Seletor
- le: Tema
- contexto: seção 4.2 deste plano (teclas, desenho do bloco, mínimo, cancelamento, disponibilidade), sem dependência além da stdlib; o teste usa pty da biblioteca padrão e um script filho que chama o seletor
- prova: terminal.test.py prova em pty: seta para baixo move o ponteiro, espaço alterna, a alterna todos, Enter devolve a escolha, Esc e Ctrl-C levantam KeyboardInterrupt e restauram o terminal, mínimo de um no múltiplo, 1..9 pulam; fora de TTY disponivel() é falso e nada é escrito; mutação: remover o restauro de termios deixa o teste vermelho
- verifica: python3 terminal.test.py
- executor: pleno
- decidir: o desenho exato do bloco e a leitura de teclas multiplataforma (setas, k/j, 1..9)

### T-203 — Manifesto: rodapé e requer [concluida]
- refs: AC-203
- depende: -
- escreve: maquina.json, manifesto.test.py
- possui: ManifestoRodape
- le: @ManifestoInstalacao
- contexto: seção 4.4 deste plano (rodapé no catálogo, statusline sob rodape, precos com requer, migração fica para a T-205 e a T-207), o formato do maquina.json e as provas atuais do manifesto
- prova: manifesto.test.py prova que rodape está no catálogo com padrão e decisão, que as duas peças do statusline têm opcional rodape, que precos.json não tem opcional e tem requer com custo e rodape, que toda chave de requer existe no catálogo, e que nenhuma peça tem opcional e requer juntos; as provas antigas seguem; mutação: tirar precos do requer deixa o teste vermelho
- verifica: python3 manifesto.test.py
- executor: mecanico

### T-204 — Perguntas com setas [concluida]
- refs: AC-202, AC-204
- depende: T-201, T-202
- escreve: instalador/perguntas.py, instalar-perguntas.test.py
- possui: PerguntasSetas
- le: Tema, Seletor
- contexto: seções 4.2 e 4.4 deste plano; quando disponivel() é verdadeiro, runtimes vira multiselect, escolha vira select, simnao vira select Sim/Não com padrão, módulos vira multiselect com rótulo e dica por chave; fora de TTY o modo linha de hoje continua, e o item módulos aceita lista separada por vírgula no modo linha; o contrato de valores, precedência e 130 não muda
- prova: instalar-perguntas.test.py prova em pty as setas de cada tipo e no modo linha as respostas de hoje; nenhuma linha passa da largura; inválida repete; fim da entrada levanta KeyboardInterrupt; mutação: força o modo linha em TTY e o teste fica vermelho
- verifica: python3 instalar-perguntas.test.py && python3 instalar-cli.test.py
- executor: pleno
- decidir: o formato do item módulos e o fallback de linha dele

### T-205 — Respostas: módulos e legado [concluida]
- refs: AC-204, AC-203
- depende: T-203, T-204
- escreve: instalador/respostas.py, instalar-cli.test.py
- possui: ModulosRespostas
- le: ManifestoRodape, PerguntasSetas
- contexto: seção 4.4 deste plano; a pergunta de módulos reúne custo, rodapé e release, só com as chaves sem resposta, e grava cada uma como explícita; custo e rodapé só com claude; o kit.json antigo com custo sem rodape migra rodape; --opcional custo sem rodape vale para os dois; a ordem das perguntas e o passo (n/total) mudam para runtimes, módulos, ignorar e trava
- prova: instalar-cli.test.py prova: a pergunta de módulos só traz as chaves sem resposta; marcar/desmarcar grava cada chave com origem tty; legado custo=false sem rodape vira rodape=false; --opcional custo=nao sem rodape desliga os dois; precedência e graváveis seguem; mutação: não migrar o legado deixa o teste vermelho
- verifica: python3 instalar-cli.test.py
- executor: pleno
- decidir: como montar o item composto sem quebrar o contrato do item()
- motivo_depende: consome o item de módulos definido na T-204 e o manifesto da T-203

### T-206 — Cópias e pendências: requer [concluida]
- refs: AC-203
- depende: T-203
- escreve: instalador/copias.py, instalar-copias.test.py, instalador/pendencias.py, instalar-pendencias.test.py
- possui: RequerCopias
- le: ManifestoRodape
- contexto: seção 4.4 deste plano; peça com requer entra quando qualquer chave exigida não é false, e só fica de fora quando todas são false; a regra vale em copias.planejar e no _vale de pendencias; a listagem de destinos esperados do teste acompanha
- prova: instalar-copias.test.py e instalar-pendencias.test.py provam: precos entra com custo ligado, com rodape ligado e com os dois; fica fora com os dois desligados; as provas antigas seguem; mutação: ignorar requer deixa o teste vermelho
- verifica: python3 instalar-copias.test.py && python3 instalar-pendencias.test.py
- executor: mecanico

### T-207 — Atualizar: requer e legado [concluida]
- refs: AC-203
- depende: T-203
- escreve: atualizar.py, atualizar.test.py
- possui: AtualizarRequer
- le: ManifestoRodape
- contexto: seção 4.4 deste plano; diagnosticar honra requer como o copias; o kit.json antigo com custo sem rodape migra antes do diagnóstico; o resto do comportamento não muda
- prova: atualizar.test.py prova: peça com requer entra/sai conforme as chaves; legado custo=false ganha rodape=false e a peça do statusline fica fora; as provas dos dois modos seguem; mutação: não migrar o legado deixa o teste vermelho
- verifica: python3 atualizar.test.py
- executor: pleno
- decidir: onde aplicar a migração sem tocar no que o projeto gravou

### T-208 — Instalar com abertura, tarefas e conclusão [concluida]
- refs: AC-201, AC-202
- depende: T-201, T-204, T-205, T-206, T-207
- escreve: instalar.py, instalar.test.py
- possui: InstaladorExperiencia
- le: Tema, PerguntasSetas, ModulosRespostas, RequerCopias, AtualizarRequer
- contexto: seção 4.3 deste plano (abertura, resumo, tarefas com spinner e barra, conclusão, autoria), o fluxo atual do instalar.py e as provas atuais de pty e de não-TTY
- prova: instalar.test.py prova: abertura com versão, o que é, autor, repositório e licença; resumo antes de escrever; tarefas com barra e spinner; conclusão em caixa; fora de TTY ASCII e sem ANSI; --simular com a marca; Ctrl-C 130; segunda execução sem escrita; mutação: pular a abertura deixa o teste vermelho
- verifica: python3 instalar.test.py
- executor: pleno
- decidir: a composição das tarefas e o texto do resumo

### T-209 — Remover moderno [concluida]
- refs: AC-205
- depende: T-201, T-202
- escreve: remover.py, remover.test.py
- possui: RemovedorExperiencia
- le: Tema, Seletor
- contexto: seção 4.5 deste plano; abertura e conclusão em caixa; confirmação por seletor com padrão não; --sem-perguntas e não-TTY como hoje; o backup e o resto do contrato não mudam
- prova: remover.test.py prova a confirmação com seta (Enter não remove, seta para sim remove), as caixas, o backup apontado e os casos atuais; mutação: voltar a confirmação digitada deixa o teste vermelho
- verifica: python3 remover.test.py
- executor: pleno
- decidir: o texto da abertura e da conclusão

### T-210 — Documentação e CHANGELOG [concluida]
- refs: AC-206
- depende: T-208, T-209
- escreve: README.md, DOCUMENTACAO.md, CHANGELOG.md
- possui: -
- le: -
- motivo_depende: as entradas e a doc descrevem o que as tarefas entregaram, e só se escrevem com tudo integrado
- contexto: seções 4.3, 4.4 e 4.5 deste plano; o README mostra a experiência nova e os módulos, a DOCUMENTACAO ganha a seção da abertura e do rodapé na 16B, o CHANGELOG entra em Não lançado
- prova: README e DOCUMENTACAO com a abertura e os módulos; links verdes; CHANGELOG com a entrada da experiência e do rodapé
- verifica: python3 verificar-links.py README.md DOCUMENTACAO.md CHANGELOG.md
- executor: mecanico
```

## 8. Controle

| O que mede | Como | Quando |
|---|---|---|
| Tema e caixas | `ui.test.py` com os perfis de cor | todo push |
| Seleção por seta | `terminal.test.py` em pty | todo push |
| Perguntas em pty e em linha | `instalar-perguntas.test.py` | todo push |
| Módulos e legado | `instalar-cli.test.py` e `atualizar.test.py` | todo push |
| `requer` | `instalar-copias.test.py` e `instalar-pendencias.test.py` | todo push |
| A experiência inteira | `instalar.test.py` e `remover.test.py` | todo push |

## 9. Riscos

| # | Risco | Sinal | Resposta |
|---|---|---|---|
| R1 | Terminal sem `termios` (Windows fora do WSL) | erro na importação | `disponivel()` falso e modo linha |
| R2 | pty oscila no CI | vermelho sem mudança | prazo e leitura por `select`, nunca espera fixa |
| R3 | Cor vaza para pipe | ANSI em saída capturada | a regra da 4.1 é provada no `ui.test.py` |
| R4 | Migração do `custo` sobrescreve escolha nova | rodapé voltando ligado | migrar só quando `rodape` não está gravado |
| R5 | `requer` some em algum caminho | peça fora com módulo ligado | a mesma regra em cópias, pendências e atualizar, com prova nos três |

## 10. Como desfazer

- Branch não está na `main`: reverter é `git revert` dos commits da onda.
- Projeto instalado: `remover --simular` mostra; a confirmação com Enter não remove.

## 11. Fora do escopo

- TUI em tela cheia e navegação por mouse.
- Temas configuráveis pelo usuário; a paleta é a do kit.
- Dependências de UI (clack, Rich, Ink, Bubble Tea).
- i18n.

## Fontes

Lidas em 27/11/2026.

- clack prompts: https://bomb.sh/docs/clack/packages/prompts
- Charm Lip Gloss: https://github.com/charmbracelet/lipgloss
- Charm Huh: https://github.com/charmbracelet/huh
- create-t3-app: https://create.t3.gg/
- opencode CLI (uninstall): https://opencode.ai/docs/cli
- clig.dev: https://clig.dev/
