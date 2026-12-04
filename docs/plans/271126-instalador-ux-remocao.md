# Instalador com cara de produto: apresentação de terminal e remover

> 27/11/2026 · kit `prumo` · status: concluído em 04/12/2026, as 12 tarefas estão `[concluida]`, e o [281126-trio-cli-experiencia](281126-trio-cli-experiencia.md) (linha 145) diz que a experiência atual as implementa · branch `feat/instalador-npx`

**Resumo**

- O `instalar` deixa de ser parede de texto: cabeçalho com versão e projeto, perguntas numeradas
  `(1/5)`, etapas com `✓`, contagem `X de Y`, spinner na etapa demorada, resumo final e pendências
  numeradas. A frase de passagem para o agente fecha em destaque.
- Pergunta enxuta: título curto, a explicação vira linhas de ajuda embaixo, envoltas na largura do
  terminal. Nunca mais uma linha de 220 caracteres.
- `remover` nasce: apaga só o que é do kit, nunca o que o projeto editou; `spec/` e a memória só
  com flag; backup em tar antes de apagar; `--simular` como no instalar.
- Cor e símbolo só em TTY, com `NO_COLOR` e `TERM=dumb` respeitados. Fora de TTY a mesma árvore,
  sem ANSI — os greps dos harnesses que leem a saída continuam verdes sem edição.
- Zero dependência mantida: formatação em ANSI puro, num módulo `instalador/ui.py`. Rich e Ink
  ficam de fora porque abrir dependência é decisão de segurança, não de estética.
- O `atualizar` ganha cor em TTY e nada muda fora dele; o `remover` entra nas duas portas, no
  pacote e na documentação.
- 12 tarefas em 5 ondas, caminho crítico 5. Continua na mesma branch e na versão 1.6.0: tudo
  entra no mesmo "Não lançado", porque nada foi publicado.

## 1. O problema

1. **P1 — A saída é parede de texto.** O `instalar` lista 39 destinos de peça, pendências numa
   linha só, sem cor, sem símbolo e com linhas maiores que o terminal. Visto ao instalar num
   projeto local de teste em 27/11/2026: funciona, mas não parece produto.
2. **P2 — Pergunta é linha gigante.** A do `ignorar` em `instalador/respostas.py` passa de 200
   caracteres numa linha só, com as opções embutidas no meio da frase.
3. **P3 — Não há remover.** A seção "Como desfazer" do plano 271126 é um roteiro manual. Instalador
   profissional instala, atualiza e remove.
4. **P4 — O `atualizar` não tem moldura.** O diagnóstico dele é bom, mas entra sem cor e sem
   cabeçalho, igual ao resto.
5. **P5 — Enfeitar tem risco.** `migracao.test.sh` e `instalacao.test.sh` leem a saída do
   `atualizar` por grep; cor ANSI nessas linhas os quebraria. A regra precisa vir antes do código.

## 2. O que a pesquisa diz

Instaladores de `npx` bem avaliados — create-next-app, shadcn — e guias de UX de CLI convergem:

| Fonte | O que tira daqui |
|---|---|
| clig.dev | Cor só em TTY, desligada por `NO_COLOR`, `TERM=dumb` e `--no-color`; spinner quando algo demora; saída de máquina continua legível |
| Atlassian, "10 design principles for delightful CLIs" | Progresso visível, reação para toda ação, relatório final e próximo passo sugerido |
| Evil Martians, "3 patterns for improving progress displays" | Spinner para o que não tem tamanho, `X de Y` para o que tem; a animação some ao terminar; log limpo fica |
| create-next-app | Pergunta curta com a ajuda em linha separada; `--yes` pula tudo; primeira pergunta pode oferecer os padrões recomendados |
| shadcn CLI | `--dry-run` antes de escrever, `--silent`, e a mesma cara em `init`, `add` e `apply` |
| Lucas F. Costa, "UX patterns for CLI tools" | Cores semânticas (verde/amarelo/vermelho), validação na hora, erro que diz o que fazer |
| Usertour, onboarding de dev tools | Fim com checkmarks `✓` e o próximo passo explícito; o CLI entrega o onboarding, não a doc |

O kit já acerta a metade mecânica: flags para tudo, `--simular`, `--sem-perguntas`, respostas
gravadas, frase de passagem. O que falta é apresentação — e remoção.

## 3. A proposta

| Peça | O que é | Onde mora |
|---|---|---|
| `instalador/ui.py` | a apresentação: cor, símbolo, largura, passo `(n/total)`, spinner, resumo | novo, no pacote `instalador/` |
| `instalador/respostas.py` + `perguntas.py` | pergunta enxuta: `titulo` + `ajuda`, sem linha gigante | já existem, ganham formato |
| `instalador/remocao.py` | o plano de remoção, puro: o que pode sair, o que é do usuário | novo |
| `instalador/acoes.py` | três formas novas de ação: `apaga`, `desconfig`, `linha-fora`, `pasta-fora` | já existe, estende |
| `remover.py` | a porta de linha de comando do remover, com backup e confirmação | novo, na raiz |
| `instalar.py` | a moldura: cabeçalho, etapas, contagem, resumo, pendências numeradas | já existe, troca a saída |
| `atualizar.py` | cor por estado em TTY; fora de TTY, byte a byte como hoje | já existe, enfeita só o TTY |
| `bin/prumo.mjs` | repassa `remover`; o `--help` lista os três verbos | já existe, estende |
| README, DOCUMENTACAO, CHANGELOG | os três verbos e o capítulo do remover | já existem |

## 4. As escolhas

### 4.1 Zero dependência, ANSI puro

- Nada de Rich, Ink ou clack: o `package.json` segue sem dependência, porque a decisão do 271126 é
  de segurança da cadeia, não de estética. Codificar com uma lib de UI é abrir a porta que o plano
  fechou.
- `instalador/ui.py` é stdlib: `shutil.get_terminal_size`, `textwrap` e códigos SGR escritos à mão
  (verde 32, amarelo 33, vermelho 31, ciano 36, negrito 1, fraco 2).
- Pergunta continua por `readline`, sem seta nem seleção: TUI completa é outro orçamento (seção 11).

### 4.2 Quando enfeita

- Decora só quando **stdout ou stderr é um TTY**, sem `NO_COLOR` definido e com `TERM` diferente de
  `dumb`.
- Fora de TTY imprime **a mesma árvore** sem ANSI, sem spinner e sem animação. É a regra que
  mantém os greps do `migracao.test.sh` e do `instalacao.test.sh` verdes sem mexer neles: eles
  capturam por pipe, e pipe não é TTY.
- Símbolos: `✓` (ok), `!` (pendência), `✗` (erro) e os frames `⠋⠙⠹…` do spinner são glifos de
  texto, não emoji. Sem TTY, o spinner não roda e o símbolo continua: `✓` vale em log.
- Largura: `shutil.get_terminal_size().columns`, com piso 60 e teto 100; fora de TTY, 80. Nenhuma
  linha impressa passa da largura: `textwrap` em todo texto longo, perguntas e pendências inclusive.

### 4.3 A moldura do instalar

```
prumo 1.6.0 — instalação do ambiente de IA
  projeto   /caminho/do/projeto
  runtime   claude, opencode (detectado)

(1/5) Quais agentes este projeto usa?
      Enter aceita: claude,opencode
(4/5) Como ignorar o material de IA no git?
      maquina   só nesta máquina (.git/info/exclude)
      time      vale para o time (.gitignore, pede commit seu)
      nao       não ignora

Instalando
  ✓ respostas gravadas         spec/_fontes/kit.json
  ✓ ignore configurado         maquina
  ⠋ copiando instâncias…       14/17
  ⠸ peças do kit…              (atualizar.py --aplicar)
  ✓ trava de commit            core.hooksPath

Resumo
  ✓ 56 arquivos no lugar, 2 já existiam (nada sobrescrito)
  ! 4 pendências para o agente:
      1. escreva spec/produto.md
      2. preencha <...> em .claude/settings.json:12

Próximo passo — cole no agente:
  Continue a instalação do ambiente de IA. O kit está em /tmp/...
```

- Cabeçalho: versão do kit (`package.json` quando há, senão `git describe`), projeto e runtimes
  detectados. O `--simular` troca "instalação" por "simulação — nada é escrito" e mostra o plano
  com contagens em vez de `✓`.
- Etapas: uma linha por coisa feita, `✓` na esquerda, rótulo e alinhamento no resto; cópias e
  peças mostram contagem `X de Y`; a ação `atualizar` roda sob spinner e vira
  `✓ peças do kit (39 previstas)` — o dump integral do `atualizar.py` sai da saída do instalar.
- O `atualizar` que sai 1 vira uma pendência com a primeira linha da saída dele, não o dump.
- Segunda execução sem resposta nova: `nada a fazer` com o mesmo formato.
- Aperguntas e avisos seguem no stderr; o resultado, no stdout. Sem mudança de contrato: saídas
  0/1/2/130, flags e precedência do 271126 intactos.
- O resumo do TTY antes do "Seguir?" e o `--simular` usam a mesma renderização: o que se simula é
  o que se faz.

### 4.4 Perguntas legíveis

- `TEXTOS` de `respostas.py` vira `{"titulo": ..., "ajuda": [linhas]}`; o `item()` ganha os dois
  campos e não perde nenhum dos atuais.
- A pergunta imprime: passo `(n/5)`, título, ajuda indentada e envolta na largura, e a linha de
  resposta com a dica. As opções da `escolha` viram linhas de ajuda, uma por linha, e não mais uma
  frase de 200 caracteres.
- Consentimento (`ignorar`, `trava`) sem padrão: `Enter deixa pendente`. Com padrão:
  `Enter aceita: sim`. Inválida repete com as opções. Fim da entrada: 130, como hoje.
- Valor, origem, `gravaveis`, precedência e 130 não mudam: as provas do T-002 e do T-006 do 271126
  seguem valendo, adaptando só o texto impresso.

### 4.5 As ações de remoção

- O executor ganha três formas novas, idempotentes como as outras:
  - `apaga {"destino"}` — apaga o arquivo; inexistente vai a `pulado`. `destino` relativo ao
    projeto, ou absoluto para a memória;
  - `desconfig {"chave", "valor"}` — `git config --unset` só se o valor atual é o dado; valor
    alheio não é tocado e a ação vai a `pulado`;
  - `linha-fora {"arquivo", "texto"}` — remove a linha exata, se presente; o resto do arquivo sai
    byte a byte igual;
  - `pasta-fora {"destino"}` — `rmdir` de pasta vazia; com conteúdo, `pulado`.
- A checagem de segurança **não mora no executor**: o `remocao.py` só planeja `apaga` para o que é
  do kit. O executor é burro de propósito, como já é para `copia`.

### 4.6 As regras de segurança do remover

| O que | Entra em `apaga` quando | Senão |
|---|---|---|
| Peça do manifesto | blob do destino bate com alguma versão da origem, ou está registrado em `adaptadas` no `kit.json` | pendência "editado por você; apague à mão" |
| Instância | blob do destino é o do template (ninguém preencheu) | pendência: preenchida é do projeto |
| `spec/_fontes/kit.json` | sempre | — |
| `core.hooksPath` | `desconfig` só se o valor é o do kit | valor alheio: pendência com o comando |
| Linhas de ignore | só as exatas da lista do manifesto (`ignorar`), via `linha-fora` | linha alheia intocada |
| Pastas do Passo 6 | `pasta-fora` quando ficaram vazias | com conteúdo, ficam |
| Memória (`$MEM`) | só com `--memoria`, mesma regra de blob | sem a flag, listada como pendência |
| `spec/` inteira | só com `--spec`, depois da confirmação | sem a flag, só sai o que é do kit |

- **Backup antes de tudo**: tar com tudo que vai sair (incluindo `spec/` quando `--spec`) em
  `~/backups-ia/prumo-remocao-<AAAAMMDD-HHMMSS>.tgz`, gravado **antes** de apagar qualquer
  coisa. Tar que falha é saída 1 e nada é apagado. `--simular` não grava backup nem apaga.
- **Confirmação**: no TTY, resumo do que sai e `Remover N arquivos e M pastas? [s/N]` — **Enter é
  não**. Destrutivo não tem default sim. Sem TTY, exige `--sem-perguntas` (saída 2 sem ela).
- Saídas como no instalar: 0 com ou sem pendência, 1 falha, 2 uso errado, 130 interrompido.
- Segunda execução: `nada a fazer`.
- O kit em si nunca é tocado: `--projeto` igual ao kit ou dentro dele sai 1, como no instalar.

### 4.7 A moldura do atualizar

- Em TTY: a primeira linha ganha a forma `prumo <versão> — atualização / kit …, projeto …` e as
  palavras de estado ganham cor — `ok` verde, `editada`/`merge` amarelo, `conflito` vermelho.
- Fora de TTY: **byte a byte como hoje**. A prova é `migracao.test.sh` e `instalacao.test.sh`
  verdes sem nenhuma edição.
- O `instalar` captura a saída do `atualizar` por `StringIO`, que não é TTY: dentro do instalar o
  diagnóstico segue limpo, e a etapa vira contagem (4.3).

### 4.8 O shim e o --help

- `prumo remover` repassa a `remover.py` como `instalar` e `atualizar` repassam: sem shell, por
  lista, com o código de saída.
- O `--help` lista os três verbos.

### 4.9 Branch e versão

- Mesma `feat/instalador-npx`, mesma 1.6.0: nada foi publicado, tudo entra no mesmo "Não lançado"
  do CHANGELOG. Merge na `main` segue esperando o teste do usuário, como combinado.

## 5. O dia a dia

```sh
npx prumo@1.6.0 instalar          # pergunta, resume e pede Seguir
npx prumo@1.6.0 instalar --simular
npx prumo@1.6.0 atualizar          # diagnóstico
npx prumo@1.6.0 atualizar --aplicar
npx prumo@1.6.0 remover --simular  # lista o que sairia e o que é seu
npx prumo@1.6.0 remover            # resumo, backup e [s/N]
npx prumo@1.6.0 remover --spec --memoria --sem-perguntas
```

## 6. O que depende do usuário

Nada novo. As três decisões foram aprovadas em 27/11/2026: zero dependência mantida; `spec/` fora
do remover por padrão; cor e símbolo com fallback. A merge na `main` continua esperando o teste
do usuário no projeto dele.

## 7. Execução

### Critérios de aceite

#### AC-101 — Apresentação de produto (P1)

- Em TTY: cabeçalho com versão e projeto, etapas com `✓`, contagem `X de Y` nas cópias, spinner na
  etapa do `atualizar`, resumo final e pendências numeradas, frase de passagem em destaque.
- Nenhuma linha impressa passa da largura do terminal, perguntas e pendências inclusive.
- Fora de TTY: a mesma árvore, sem ANSI e sem spinner; `NO_COLOR` e `TERM=dumb` desligam a cor
  mesmo em TTY.
- `--simular` mostra o plano com contagens e a marca de simulação, e não escreve.
- O dump integral do `atualizar.py` não aparece na saída do instalar; saída 1 dele vira pendência.

#### AC-102 — Perguntas legíveis (P2)

- Título curto, ajuda em linhas separadas e envoltas, opções uma por linha; nenhuma linha gigante.
- Default visível (`Enter aceita: …`); consentimento mostra `Enter deixa pendente`.
- Valor, origem, precedência, gravação só de resposta explícita e saída 130 seguem como no 271126.

#### AC-103 — Remover seguro (P3)

- Apaga só o que é do kit; editado pelo usuário fica e sai listado; instância preenchida idem.
- `core.hooksPath` só se é o do kit; linhas de ignore só as exatas; `spec/` e memória só com flag.
- Backup em tar antes de apagar, com o conteúdo conferível por `tar -tzf`; falha no backup aborta.
- Confirmação TTY com default **não**; sem TTY, `--sem-perguntas` obrigatória.
- `--simular` idêntico sem escrita; segunda execução `nada a fazer`; saídas 0/1/2/130.

#### AC-104 — Duas portas, também ao remover

- `portas.test.sh` instala pelas duas portas, confere igual, remove pelas duas portas e confere
  igual de novo (projetos voltam ao estado de antes do kit).

#### AC-105 — O atualizar enfeita sem quebrar (P4, P5)

- Em TTY: cabeçalho e cor por estado. Fora de TTY: saída byte a byte igual à de hoje.
- `migracao.test.sh` e `instalacao.test.sh` verdes sem nenhuma edição: é a prova da regra.

#### AC-106 — Documentação acompanha

- README com os três verbos e versão fixa; DOCUMENTACAO com a seção do remover (regras de
  segurança, backup, flags) e a moldura na seção do instalador; CHANGELOG em "Não lançado".

### Ondas e pesos

| Onda | Tarefa | Peso | Por quê |
|---|---|---|---|
| 1 | T-101 O módulo ui | mecanico | o contrato está na 4.2 e na 4.3 |
| 1 | T-103 O plano de remoção | pleno | as bordas de segurança da 4.6 pedem julgamento |
| 1 | T-104 Executor: apaga e desconfig | mecanico | formas fechadas na 4.5 |
| 2 | T-102 Perguntas legíveis | mecanico | o formato da 4.4, sobre o ui da T-101 |
| 2 | T-106 O remover | pleno | CLI, backup e confirmação; as bordas da 4.6 |
| 2 | T-107 O atualizar enfeita | mecanico | regra única: TTY sim, não-TTY byte a byte |
| 3 | T-105 O instalar com cara de produto | pleno | encaixa ui e perguntas; atualiza dois harnesses |
| 3 | T-108 O shim repassa o remover | mecanico | três verbos no repasse e no --help |
| 3 | T-110 O pacote leva o remover | mecanico | files e esperado do empacotamento |
| 4 | T-109 As duas portas removem igual | mecanico | passos fechados |
| 4 | T-111 Os três verbos na doc | mecanico | conteúdo das seções 4.6 e 5 |
| 5 | T-112 CHANGELOG | mecanico | resume o que entrou |

- 9 no `mecanico`, 3 no `pleno`. Nenhuma onda passa do `limite` 4; o caminho crítico é 5, pela
  cadeia ui → perguntas → instalar → portas → CHANGELOG. Pelaregra de 1
  strike, tarefa do `mecanico` que falha duas vezes sobe ao `pleno`, e a onda espera.

```plano
limite: 4
justificativa: 12 tarefas em 5 ondas (3, 3, 3, 2 e 1), caminho critico 5; nenhuma passa do limite e o gargalo e a revisao, não o número de agentes.
parada: teste vermelho para a fila; workers não commitam, e cada tarefa vira um commit na branch feat/instalador-npx depois do gate da onda; push só com autorização; merge na main, tag e publicação só depois do teste do usuário.

### T-101 — O módulo de apresentação [concluida]
- refs: AC-101
- depende: -
- escreve: instalador/ui.py, ui.test.py
- possui: Apresentacao
- le: -
- contexto: seções 4.1, 4.2 e 4.3 deste plano (ANSI puro, quando enfeita, largura, símbolos, passo n/total, spinner e resumo), os achados da seção 2; Python 3.8+, stdlib só; o spinner usa thread daemon com join no fim, e não roda fora de TTY
- prova: ui.test.py prova, com saída capturada: a cor só aparece com TTY e sem NO_COLOR, e TERM=dumb desliga; os símbolos existem e a envolução respeita a largura sem quebrar palavra; o passo formata (1/5); o spinner em TTY escreve e limpa a linha, e fora de TTY não escreve nada; o resumo devolve as linhas numeradas e envoltas; mutação: devolver cor fora de TTY deixa o teste vermelho
- verifica: python3 ui.test.py
- executor: mecanico

### T-102 — Perguntas legíveis [concluida]
- refs: AC-102
- depende: T-101
- escreve: instalador/respostas.py, instalador/perguntas.py, instalar-perguntas.test.py
- possui: PerguntasLegiveis
- le: Apresentacao
- contexto: seção 4.4 deste plano; TEXTOS vira titulo com ajuda em linhas; item() ganha os campos sem tirar os atuais; a dica (Enter aceita / Enter deixa pendente) vem do padrao e do consentimento; a leitura e a validação de resposta não mudam
- prova: instalar-perguntas.test.py prova: nenhuma linha impressa passa da largura (teste com largura forçada pequena); o título é curto e a ajuda sai indentada; escolha lista as opções uma por linha; consentimento sem padrão mostra Enter deixa pendente; simnao com padrão mostra Enter aceita; inválida repete com as opções; fim da entrada levanta KeyboardInterrupt; as provas antigas de valor e ordem seguem verdes; mutação: voltar o título gigante deixa o teste vermelho
- verifica: python3 instalar-perguntas.test.py && python3 instalar-cli.test.py
- executor: mecanico

### T-103 — O plano de remoção [concluida]
- refs: AC-103
- depende: -
- escreve: instalador/remocao.py, remocao.test.py
- possui: RemocaoPlano
- le: @ManifestoInstalacao, @KitJson
- contexto: seções 4.5 e 4.6 deste plano; importa blob e histórico do atualizar.py por importlib, como acoes.py faz com o main; planejar(ctx, opcoes) é puro e devolve (acoes, pendencias, contagem de arquivos e pastas); a checagem de blob mora aqui, não no executor; opcoes: spec e memoria (bool); $MEM resolvido pelo ctx; sem git, as ações de git viram pendência
- prova: remocao.test.py prova por cenário: peça igual ao kit entra em apaga e a editada não (sai na pendência); instância preenchida fica; kit.json entra; a registrada em adaptadas entra; core.hooksPath do kit entra como desconfig e o alheio vira pendência; linha de ignore exata entra como linha-fora e a alheia não; pastas vazias entram e as com conteúdo ficam; memória só com a flag; mutação: planejar sem conferir blob deixa o teste vermelho
- verifica: python3 remocao.test.py
- executor: pleno
- decidir: o que conta como arquivo e pasta no resumo, e o texto exato da pendência de editado por você

### T-104 — Executor: apaga e desconfig [concluida]
- refs: AC-103
- depende: -
- escreve: instalador/acoes.py, instalar-acoes.test.py
- possui: Acoes
- le: -
- contexto: seção 4.5 deste plano; as formas apaga, desconfig, linha-fora e pasta-fora, idempotentes como as outras; destino relativo ao projeto ou absoluto (memória); descrever devolve as linhas das quatro formas novas
- prova: instalar-acoes.test.py prova: apaga remove e a segunda execução pula; desconfig só mexe quando o valor atual é o dado; linha-fora tira a linha exata e deixa o resto byte a byte; pasta-fora remove pasta vazia e pula a com conteúdo; descrever lista as quatro; as formas antigas seguem verdes; mutação: apaga sem checar existência deixa o teste vermelho
- verifica: python3 instalar-acoes.test.py
- executor: mecanico

### T-105 — O instalar com cara de produto [concluida]
- refs: AC-101, AC-102
- depende: T-101, T-102
- escreve: instalar.py, instalar.test.py, instalar-cli.test.py
- possui: InstaladorApresentacao
- le: Apresentacao, PerguntasLegiveis
- contexto: seções 4.2 e 4.3 deste plano; a versão do cabeçalho vem do package.json quando há, senão do git describe; a ação atualizar roda sob spinner e vira contagem, sem o dump; a pendência do atualizar traz a primeira linha da saída dele; o resumo do TTY e o --simular usam a mesma renderização; os demais contratos (flags, saídas, precedência) não mudam
- prova: instalar.test.py prova: em pty, cabeçalho, (1/5), ✓, contagem, resumo, pendências numeradas e a frase final; fora de TTY a mesma árvore sem ANSI (a saída não contém código de escape); o dump do atualizar não aparece na saída; --simular com a marca de simulação; segunda execução nada a fazer; n sai 0 e Ctrl-C sai 130 como hoje; instalar-cli.test.py atualizado para a saída nova; mutação: pular o resumo deixa o teste vermelho
- verifica: python3 instalar.test.py && python3 instalar-cli.test.py
- executor: pleno
- decidir: o alinhamento das colunas das etapas e o texto das linhas de contagem

### T-106 — O remover [concluida]
- refs: AC-103
- depende: T-101, T-103, T-104
- escreve: remover.py, remover.test.py
- possui: Removedor
- le: Apresentacao, RemocaoPlano, Acoes
- contexto: seções 4.6 e 4.3 deste plano; flags --projeto, --simular, --sem-perguntas, --spec e --memoria; backup em tar, com tudo que sai, gravado antes de apagar, em ~/backups-ia/prumo-remocao-<AAAAMMDD-HHMMSS>.tgz, e falha nele é saída 1 sem nada apagado; confirmação TTY Remover N arquivos e M pastas? [s/N] com Enter valendo não; sem TTY, --sem-perguntas obrigatória (saída 2); --simular nem grava backup; segunda execução nada a fazer; a saída usa a mesma moldura do instalar
- prova: remover.test.py prova por cenário: tudo do kit sai e o editado fica listado; --spec apaga a pasta spec e sem a flag não; --memoria idem para a memória; o tar existe, contém o apagado e é anterior a qualquer remoção; confirmação com Enter não escreve nada e sai 0; --simular não escreve nem grava; sem TTY e sem --sem-perguntas sai 2; kit.json some; mutação: pular o backup deixa o teste vermelho
- verifica: python3 remover.test.py
- executor: pleno
- decidir: o formato do resumo de confirmação e o texto da pendência de memória sem a flag

### T-107 — O atualizar enfeita [concluida]
- refs: AC-105
- depende: T-101
- escreve: atualizar.py, atualizar.test.py
- possui: -
- le: Apresentacao
- contexto: seção 4.7 deste plano; cor por estado e cabeçalho só em TTY; fora de TTY a saída é byte a byte a de hoje, e a prova é migracao.test.sh e instalacao.test.sh verdes sem edição; o instalador captura a saída por StringIO, que não é TTY
- prova: atualizar.test.py segue verde (saída por pipe, sem ANSI); ganha a prova de que em pty o cabeçalho e as cores aparecem e que nenhuma linha de estado ganha ANSI fora de TTY; mutação: colorir fora de TTY deixa o teste vermelho
- verifica: python3 atualizar.test.py && sh migracao.test.sh
- executor: mecanico

### T-108 — O shim repassa o remover [concluida]
- refs: AC-103
- depende: T-106
- escreve: bin/prumo.mjs, bin/prumo.test.mjs
- possui: -
- le: Removedor
- contexto: seção 4.8 deste plano; o comando remover entra no repasse com a mesma forma de instalar e atualizar; o --help lista os três verbos
- prova: bin/prumo.test.mjs prova o repasse de remover com argumentos e código de saída (o --help do remover.py sai 0) e o --help do shim listando os três; as provas antigas seguem verdes; mutação: repasse com shell deixa o teste vermelho
- verifica: node bin/prumo.test.mjs
- executor: mecanico

### T-109 — As duas portas removem igual [concluida]
- refs: AC-104
- depende: T-105, T-106
- escreve: portas.test.sh
- possui: -
- le: InstaladorApresentacao, Removedor
- contexto: o portas.test.sh de hoje instala pelas duas portas e confere igual; passa a remover pelas duas portas (remover --sem-perguntas, com o kit.json e o resto) e a conferir o diff vazio de novo; os dois projetos voltam ao estado de antes do kit
- prova: portas.test.sh passa no HEAD; o diff depois do remover sai vazio e o kit.json não existe mais em nenhum; mutação manual: apagar um arquivo só de um projeto antes do diff deixa o teste falhar
- verifica: sh portas.test.sh
- executor: mecanico

### T-110 — O pacote leva o remover [concluida]
- refs: AC-103
- depende: T-106
- escreve: package.json, empacotamento.test.sh
- possui: -
- le: Removedor
- contexto: o files do package.json ganha remover.py; o esperado do empacotamento inclui remover.py e a pasta instalador/ já leva remocao.py; o LICENSE segue exigido
- prova: empacotamento.test.sh inclui remover.py no esperado e no conferido; a mutação por EMPACOTAMENTO_PACKAGE_JSON sem remover.py deixa vermelho; as provas antigas seguem verdes
- verifica: sh empacotamento.test.sh
- executor: mecanico

### T-111 — Os três verbos na doc [concluida]
- refs: AC-106
- depende: T-105, T-106
- escreve: README.md, DOCUMENTACAO.md
- possui: -
- le: InstaladorApresentacao, Removedor
- contexto: seção 5 deste plano e a 4.6; o README mostra instalar, atualizar e remover com a versão fixa 1.6.0; a DOCUMENTACAO ganha a seção do remover na 16B (regras de segurança, backup, flags, o que não apaga) e a moldura na 16B.3; toda menção prumo@ usa 1.6.0
- prova: README com os três verbos; DOCUMENTACAO com a seção do remover apontada pelo índice; links verdes
- verifica: python3 verificar-links.py README.md DOCUMENTACAO.md
- executor: mecanico

### T-112 — CHANGELOG [concluida]
- refs: AC-106
- depende: T-108, T-109, T-110, T-111
- escreve: CHANGELOG.md
- possui: -
- le: -
- motivo_depende: as entradas descrevem o que as tarefas entregaram, e só se escrevem com tudo integrado
- contexto: CHANGELOG.md:7 (Não lançado e o formato das entradas), seções 4 e 5 deste plano
- prova: Não lançado ganha as entradas da apresentação de terminal, das perguntas legíveis e do remover (com o backup e o Enter valendo não)
- verifica: python3 verificar-links.py CHANGELOG.md
- executor: mecanico
```

## 8. Controle

| O que mede | Como | Quando |
|---|---|---|
| Cor só onde deve | `ui.test.py` com TTY, `NO_COLOR` e `TERM=dumb` | todo push |
| A moldura no terminal de verdade | `instalar.test.py`, em pty | todo push |
| Nada de ANSI em pipe | greps da saída capturada, no `instalar` e no `atualizar` | todo push |
| Remover não apaga o que é seu | `remover.test.py`, com o cenário do arquivo editado | todo push |
| O backup antes de apagar | `remover.test.py`, com `tar -tzf` | todo push |
| As duas portas removem igual | `portas.test.sh`, no `testar.sh` | todo push |
| Os greps do atualizar vivos | `migracao.test.sh` e `instalacao.test.sh` sem edição | todo push |
| O grafo do plano | `verificar-plano.sh` | a cada gate de onda |

## 9. Riscos

| # | Risco | Sinal | Resposta |
|---|---|---|---|
| R1 | Cor vaza para não-TTY e quebra harness | grep achando ANSI em saída capturada | a regra 4.2 é código e prova no `ui.test.py`; revisão confere linha por linha |
| R2 | O pty oscila no runner, como o R10 do 271126 | vermelho só no CI | leitura com prazo, nunca espera fixa |
| R3 | Spinner em Python 3.8 sem thread segura | travar a etapa | thread daemon com join; fora de TTY nem nasce |
| R4 | O remover apaga arquivo do usuário | arquivo editado sumindo | a checagem de blob mora no planejador, com mutação que a desliga; backup antes de tudo |
| R5 | Largura de terminal estranha (0 ou gigante) | linha quebrada ou 1 coluna | piso 60 e teto 100 no `ui.largura()` |
| R6 | O dump do atualizar faz falta no instalar | usuário sem diagnóstico | a pendência aponta `prumo atualizar`; a saída integral segue no comando direto |

## 10. Como desfazer

- **Código:** a branch não está na `main`; reverter é `git revert` dos commits da onda.
- **Projeto com o remover rodado:** o tar em `~/backups-ia/prumo-remocao-*.tgz` tem tudo que
  saiu; extrair de volta com `tar xzf` na raiz do projeto.
- **Meio caminho:** `remover --simular` mostra antes; a confirmação com Enter valendo não para.

## 11. Fora do escopo

- TUI completa: seta, seleção, painéis desenhados.
- Rich, Ink ou qualquer dependência de UI.
- Flag `--no-color`: `NO_COLOR` e `TERM=dumb` bastam.
- Desfazer automático depois de remover.
- i18n: a saída segue em português.

## Fontes

Lidas em 27/11/2026.

- Command Line Interface Guidelines: https://clig.dev/
- Atlassian, 10 design principles for delightful CLIs: https://www.atlassian.com/blog/it-teams/10-design-principles-for-delightful-clis
- Evil Martians, CLI UX best practices — progress displays: https://evilmartians.com/chronicles/cli-ux-best-practices-3-patterns-for-improving-progress-displays
- create-next-app: https://nextjs.org/docs/app/api-reference/cli/create-next-app
- shadcn CLI: https://ui.shadcn.com/docs/cli
- Lucas F. Costa, UX patterns for CLI tools: https://lucasfcosta.com/2022/06/01/ux-patterns-cli-tools.html
- Usertour, onboarding for developer tools: https://usertourkit.com/blog/onboarding-developer-tools-cli-dashboard-api
- opensource.com, awesome UX in a CLI application: https://opensource.com/article/22/7/awesome-ux-cli-application
