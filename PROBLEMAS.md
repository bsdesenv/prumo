# Problemas comuns: instalar, atualizar e remover

Lista gerada de `instalador/problemas.py`. No terminal, o mesmo conteúdo sai por:

```sh
npx @bsdesenv/prumo@1.10.0 problemas
npx @bsdesenv/prumo@1.10.0 problemas editada
```

| Etapa | Problema | O que aparece |
|---|---|---|
| instalar | `windows-nativo` | O comando recusa rodar no Windows nativo. |
| instalar | `node-antigo` | O prumo pede Node 22 ou mais, e a máquina tem uma versão menor. |
| instalar | `python-ausente` | O shim não encontra python3, ou a versão é menor que 3.8. |
| instalar | `sem-terminal` | A instalação parou porque não há terminal para perguntar os runtimes, ou porque o `--simular` não pergunta. |
| instalar | `uso-invalido` | Uma flag, chave de `--opcional`, modelo ou runtime foi recusado (saída 2). |
| instalar, remover | `projeto-invalido` | O `--projeto` não existe, ou aponta para o kit ou para uma pasta dentro dele. |
| instalar, atualizar | `kit-json-invalido` | O `spec/_fontes/kit.json` existe, mas não é um objeto JSON legível. |
| instalar, atualizar | `kit-sujo` | O kit tem mudança não commitada em peça do manifesto, o arquivo do pacote difere do histórico, ou não deu para conferir o git do kit. |
| instalar, atualizar, remover | `kit-incompleto` | Falta o `maquina.json` legível, o motor das etapas ou o histórico do pacote. |
| instalar, atualizar | `sumiu` | Os planos ou as regras sumiram da pasta, ou voltaram a uma versão antiga. |
| instalar | `opencode-modelos` | O `--modelo opencode` foi recusado porque `opencode models` não listou nada. |
| instalar | `atualizar-falhou` | A instalação parou no motor de atualização, com o motivo ao lado do ✗. |
| instalar, remover | `acao-falhou` | Uma ação falhou no meio da execução, com o motivo ao lado do ✗, e o comando parou. |
| instalar | `arvore-suja` | Aviso: a árvore do projeto tem mudanças não commitadas. |
| instalar | `modelo-pendente` | Ficou um marcador `<MODELO_...>` num agente ou no `opencode.json`. |
| instalar | `opcional-pendente` | Um módulo do catálogo ficou sem decisão. |
| instalar, atualizar | `sobra` | Arquivo numa pasta do kit que o kit não tem mais, ou de módulo e runtime desligados. |
| instalar | `anterior` | O `kit.json` acusa material de IA anterior ao kit. |
| instalar | `git-init` | O projeto não é a raiz de um repositório git. |
| instalar, remover | `hooks-path` | O `pre-commit` e o `commit-msg` não bloqueiam nada, ou o remover deixou um `core.hooksPath` alheio. |
| atualizar | `atualizar-aplicar` | Estados `defasada`, `falta`, `modo` e `aposentada`: cópia sem edição, atrás do kit, sem o bit de execução ou de arquivo que o kit tirou. |
| atualizar | `editada` | Uma peça do kit foi editada no projeto, e a atualização a manteve como está. |
| atualizar | `migrar` | As listas do `pre-commit` do projeto vão para o `kit.json`. |
| atualizar | `grupo-parado` | Peça pronta para atualizar espera o grupo inteiro. |
| atualizar | `fora` | Peça fora do escopo dos agentes detectados, com o sinal ausente. |
| atualizar | `versao-suja` | A versão do kit termina em `-dirty`. |
| atualizar | `pacote-incompleto` | Falta `historico/pecas.json` ou o `version` do `package.json`. |
| atualizar | `escolhas` | Falta responder se `spec/` e `docs/` vão ao git. |
| remover | `remover-sem-terminal` | O remover não confirma sem terminal. |
| remover | `remover-backup` | O backup não pôde ser gravado em `~/backups-ia`; nada foi apagado. |
| remover | `remover-editado` | Arquivo editado por você ficou e saiu como pendência. |
| remover | `remover-memoria` | A memória do runtime ficou. |
| remover | `remover-spec` | A pasta `spec/` ficou. |
| remover | `remover-confirmacao` | A resposta não foi `s`, então nada foi removido. |

## Instalar

### windows-nativo

O comando recusa rodar no Windows nativo.

**Causa:** O kit é provado em Linux, macOS e WSL2; o Windows fora do WSL não é suportado.

**Como resolver:**

1. Instale o WSL2 com `wsl --install` e reinicie a máquina.
2. Abra o terminal do WSL, entre na pasta do projeto e rode o comando de novo.

**Comandos:**

```sh
wsl --install
npx @bsdesenv/prumo@1.10.0 instalar
```

### node-antigo

O prumo pede Node 22 ou mais, e a máquina tem uma versão menor.

**Causa:** O shim do npm roda em Node; abaixo da 22 ele nem chega ao motor Python.

**Como resolver:**

1. Instale o Node 22 LTS e confira com `node --version`.
2. Rode o comando de novo no terminal em que o Node novo está no PATH.

**Comandos:**

```sh
node --version
npx @bsdesenv/prumo@1.10.0 instalar
```

### python-ausente

O shim não encontra python3, ou a versão é menor que 3.8.

**Causa:** O motor do instalador, as travas e os verificadores são Python; sem ele nada roda.

**Como resolver:**

1. Instale Python 3.8 ou mais novo e confira com `python3 --version`.
2. Rode o comando de novo.

**Comandos:**

```sh
python3 --version
npx @bsdesenv/prumo@1.10.0 instalar
```

### sem-terminal

A instalação parou porque não há terminal para perguntar os runtimes, ou porque o `--simular` não pergunta.

**Causa:** Em pipe, CI ou cron não existe TTY, e o `--simular` não faz perguntas nem no terminal. O instalador não inventa resposta.

**Como resolver:**

1. Passe os runtimes na linha de comando e use `--sem-perguntas`.
2. O que continuar sem resposta fica listado como pendência, com o comando para resolver.

**Comandos:**

```sh
npx @bsdesenv/prumo@1.10.0 instalar --runtimes claude --sem-perguntas
npx @bsdesenv/prumo@1.10.0 instalar --runtimes claude --simular
npx @bsdesenv/prumo@1.10.0 instalar --help
```

### uso-invalido

Uma flag, chave de `--opcional`, modelo ou runtime foi recusado (saída 2).

**Causa:** O valor está fora do catálogo ou fora do formato que o comando aceita.

**Como resolver:**

1. Veja as chaves e os exemplos no `--help`.
2. Corrija só o valor recusado e rode de novo; nada foi escrito.

**Comandos:**

```sh
npx @bsdesenv/prumo@1.10.0 instalar --help
```

### opencode-modelos

O `--modelo opencode` foi recusado porque `opencode models` não listou nada.

**Causa:** O OpenCode não tem provedor configurado, ou o binário não está no PATH.

**Como resolver:**

1. Configure o provedor no OpenCode e confira com `opencode models`.
2. Se o binário está em outro caminho, aponte com `PRUMO_OPENCODE`.

**Comandos:**

```sh
opencode models
npx @bsdesenv/prumo@1.10.0 instalar
PRUMO_OPENCODE=/caminho/opencode npx @bsdesenv/prumo@1.10.0 instalar
```

### atualizar-falhou

A instalação parou no motor de atualização, com o motivo ao lado do ✗.

**Causa:** Uma peça não pôde ser copiada ou o `kit.json` não pôde ser gravado.

**Como resolver:**

1. Rode o diagnóstico, que não escreve nada, e resolva o que ele apontar.
2. Depois aplique só o que é seguro com `--aplicar`, ou rode o instalador de novo: ele refaz só o que falta.

**Comandos:**

```sh
npx @bsdesenv/prumo@1.10.0 atualizar
npx @bsdesenv/prumo@1.10.0 atualizar --aplicar
npx @bsdesenv/prumo@1.10.0 problemas
```

### arvore-suja

Aviso: a árvore do projeto tem mudanças não commitadas.

**Causa:** O instalador não mexe nelas, mas misturar instalação com trabalho local dificulta a revisão.

**Como resolver:**

1. Faça commit ou stash do trabalho atual antes de instalar.
2. Só depois rode o instalador de novo.

**Comandos:**

```sh
git status --short
git stash push -u -m antes-do-prumo
npx @bsdesenv/prumo@1.10.0 instalar
```

### modelo-pendente

Ficou um marcador `<MODELO_...>` num agente ou no `opencode.json`.

**Causa:** No Claude Code, o modelo daquele papel não foi respondido, e o instalador não grava palpite. No OpenCode, sobra de instalação antiga: com o marcador ele não começa.

**Como resolver:**

1. Responda pela flag `--modelo HARNESS:PAPEL=ID`.
2. Rode só a etapa `modelos`: ela regrava os agentes que já existem, sem reinstalar.
3. No OpenCode não precisa escolher: a mesma etapa tira o marcador, e ele usa o modelo que você já usa.

**Comandos:**

```sh
npx @bsdesenv/prumo@1.10.0 instalar --etapa modelos --modelo claude:principal=opus --modelo claude:pleno=sonnet --modelo claude:leve=haiku
npx @bsdesenv/prumo@1.10.0 instalar --etapa modelos
npx @bsdesenv/prumo@1.10.0 instalar --etapa modelos --modelo opencode:pleno=<id> --modelo opencode:principal=<id> --modelo opencode:leve=<id>
```

### opcional-pendente

Um módulo do catálogo ficou sem decisão.

**Causa:** Sem resposta, o instalador não liga nem desliga o módulo.

**Como resolver:**

1. Decida com `--opcional CHAVE=sim` ou `--opcional CHAVE=nao`.
2. As chaves válidas estão no `--help`.

**Comandos:**

```sh
npx @bsdesenv/prumo@1.10.0 instalar --opcional release=nao
npx @bsdesenv/prumo@1.10.0 instalar --help
```

### anterior

O `kit.json` acusa material de IA anterior ao kit.

**Causa:** O projeto já tinha uma camada de IA; redistribuí-la é decisão humana.

**Como resolver:**

1. Redistribua o que está na chave `anterior` do `kit.json`.
2. Só então rode de novo com `--anterior resolvido`.

**Comandos:**

```sh
npx @bsdesenv/prumo@1.10.0 instalar --anterior resolvido
```

### git-init

O projeto não é a raiz de um repositório git.

**Causa:** As etapas `ignorar` e `trava` precisam do git na raiz do projeto.

**Como resolver:**

1. Rode `git init` na raiz, ou aponte `--projeto` para a raiz do repositório.
2. Rode o instalador de novo.

**Comandos:**

```sh
git init
npx @bsdesenv/prumo@1.10.0 instalar
```

## Atualizar

### atualizar-aplicar

Estados `defasada`, `falta`, `modo` e `aposentada`: cópia sem edição, atrás do kit, sem o bit de execução ou de arquivo que o kit tirou.

**Causa:** Instalação anterior, peça nova, modo perdido em zip/checkout ou arquivo que o kit aposentou; ninguém editou o conteúdo.

**Como resolver:**

1. Rode `--aplicar`: ele troca a defasada, cria a que falta, corrige o modo e apaga a aposentada, que está como o kit a entregou.
2. O git do kit guarda a versão que sai; nada do projeto se perde.

**Comandos:**

```sh
npx @bsdesenv/prumo@1.10.0 atualizar
npx @bsdesenv/prumo@1.10.0 atualizar --aplicar
```

### editada

Uma peça do kit foi editada no projeto, e a atualização a manteve como está.

**Causa:** O kit é a referência das peças dele. A atualização pergunta, peça por peça, se troca pela versão do kit; quem mantém fica com a peça desatualizada, e o grupo dela espera junto.

**Como resolver:**

1. Rode a atualização num terminal e escolha trocar pela do kit; a sua cópia vai para o backup em `~/backups-ia`.
2. Sem terminal, `--trocar <caminho>` troca uma peça, e `--aceitar` troca todas.

**Comandos:**

```sh
npx @bsdesenv/prumo@1.10.0 atualizar --aplicar
npx @bsdesenv/prumo@1.10.0 atualizar --trocar <caminho>
npx @bsdesenv/prumo@1.10.0 atualizar --aceitar
```

### migrar

As listas do `pre-commit` do projeto vão para o `kit.json`.

**Causa:** O `pre-commit` virou peça core e lê as listas do `kit.json`, não do arquivo copiado.

**Como resolver:**

1. Rode `--aplicar`: ele leva as listas para `git.naoversionar`, `git.liberar` e `git.versionar_apesar` e troca a cópia.
2. Confira o bloco `git` no `kit.json` depois.

**Comandos:**

```sh
npx @bsdesenv/prumo@1.10.0 atualizar --aplicar
```

### grupo-parado

Peça pronta para atualizar espera o grupo inteiro.

**Causa:** Uma peça do mesmo grupo foi mantida editada: a peça e o que a testa andam juntas.

**Como resolver:**

1. Troque a peça mantida pela do kit; o grupo anda junto.

**Comandos:**

```sh
npx @bsdesenv/prumo@1.10.0 atualizar --aplicar
npx @bsdesenv/prumo@1.10.0 atualizar --trocar <caminho>
```

### fora

Peça fora do escopo dos agentes detectados, com o sinal ausente.

**Causa:** O runtime ou módulo da peça não está instalado neste projeto.

**Como resolver:**

1. Nada a fazer: a peça não entra.
2. Se ela deveria entrar, confira os runtimes gravados no `kit.json` e na instalação.

**Comandos:**

```sh
npx @bsdesenv/prumo@1.10.0 atualizar
npx @bsdesenv/prumo@1.10.0 instalar --runtimes claude,opencode
```

### versao-suja

A versão do kit termina em `-dirty`.

**Causa:** O clone do kit tem mudança não commitada; o `-dirty` é do kit, não do projeto.

**Como resolver:**

1. Commit ou descarte a mudança no clone do kit.
2. Ou rode pelo pacote npm, que não depende do estado do clone.

**Comandos:**

```sh
git -C <caminho-do-kit> status --short
npx @bsdesenv/prumo@1.10.0 atualizar
```

### pacote-incompleto

Falta `historico/pecas.json` ou o `version` do `package.json`.

**Causa:** Pacote montado sem o prepack, ou instalação npm corrompida.

**Como resolver:**

1. Reinstale a versão fixada pelo npx, que inclui o histórico.
2. Ou rode a partir de um clone, que tem o histórico no git.

**Comandos:**

```sh
npx --yes @bsdesenv/prumo@1.10.0 atualizar
```

### escolhas

Falta responder se `spec/` e `docs/` vão ao git.

**Causa:** A escolha `versionar` não foi gravada.

**Como resolver:**

1. Em terminal, `--escolhas` reabre a pergunta e as escolhas anteriores.
2. Ou responda direto com `--versionar`.

**Comandos:**

```sh
npx @bsdesenv/prumo@1.10.0 atualizar --escolhas
npx @bsdesenv/prumo@1.10.0 instalar --versionar ambos
```

## Remover

### remover-sem-terminal

O remover não confirma sem terminal.

**Causa:** A confirmação é obrigatória; Enter e qualquer coisa diferente de sim valem não.

**Como resolver:**

1. Veja o plano com `--simular`, que não escreve nem grava backup.
2. Em CI ou pipe, use `--sem-perguntas` depois de conferir o plano.

**Comandos:**

```sh
npx @bsdesenv/prumo@1.10.0 remover --simular
npx @bsdesenv/prumo@1.10.0 remover --sem-perguntas
```

### remover-backup

O backup não pôde ser gravado em `~/backups-ia`; nada foi apagado.

**Causa:** Pasta sem permissão, disco cheio ou `HOME` inválido.

**Como resolver:**

1. Confira espaço e permissão da pasta de backup.
2. Rode de novo: sem backup, o remover não apaga nada.

**Comandos:**

```sh
ls -ld ~/backups-ia
df -h ~
npx @bsdesenv/prumo@1.10.0 remover
```

### remover-editado

Arquivo editado por você ficou e saiu como pendência.

**Causa:** O remover só apaga o que reconhece como do kit. O `.claude/settings.json` preenchido não se apaga: o remover o reescreve, tira dele o que o kit pôs (os comandos de arquivo que saiu, o `statusLine`, os allows e as quatro negações `Agent(...)`) e guarda o original no backup. Duas coisas seguram peça do kit para o projeto não ficar barrando: o plugin do OpenCode que você editou, que usa o `safety-net.sh`, o `trava-pleno.py` e o `settings.json` com o deny; e o `settings.json` que não é JSON legível, que o remover não consegue reescrever.

**Como resolver:**

1. Confira a lista com `--simular`.
2. Apague à mão o que não quiser manter; o backup já tem o que saiu.
3. Se o `settings.json` não é JSON legível, conserte o arquivo e rode o remover de novo: ele o reescreve e apaga o que ficou por causa dele.

**Comandos:**

```sh
npx @bsdesenv/prumo@1.10.0 remover --simular
rm <caminho>
```

### remover-memoria

A memória do runtime ficou.

**Causa:** Ela só sai com `--memoria`, porque é conhecimento acumulado do projeto.

**Como resolver:**

1. Rode de novo com `--memoria`.
2. O backup leva a memória junto antes de apagar.

**Comandos:**

```sh
npx @bsdesenv/prumo@1.10.0 remover --memoria
```

### remover-spec

A pasta `spec/` ficou.

**Causa:** Ela só sai com `--spec`, e é o conteúdo mais valioso do projeto.

**Como resolver:**

1. Se quiser mesmo remover, rode com `--spec`.
2. O backup leva a pasta inteira antes de apagar.

**Comandos:**

```sh
npx @bsdesenv/prumo@1.10.0 remover --spec
```

### remover-confirmacao

A resposta não foi `s`, então nada foi removido.

**Causa:** Enter e qualquer coisa diferente de sim valem não.

**Como resolver:**

1. Rode de novo e responda `s` na confirmação.

**Comandos:**

```sh
npx @bsdesenv/prumo@1.10.0 remover
```

## Comuns

### projeto-invalido

O `--projeto` não existe, ou aponta para o kit ou para uma pasta dentro dele.

**Causa:** As duas ferramentas escrevem no projeto; o kit é só a origem.

**Como resolver:**

1. Aponte `--projeto` para a raiz do projeto, não para `prumo/`.
2. Se a pasta ainda não existe, crie-a antes de rodar.

**Comandos:**

```sh
npx @bsdesenv/prumo@1.10.0 instalar --projeto <caminho-do-projeto>
npx @bsdesenv/prumo@1.10.0 remover --projeto <caminho-do-projeto> --simular
```

### kit-json-invalido

O `spec/_fontes/kit.json` existe, mas não é um objeto JSON legível.

**Causa:** Edição manual, merge ou arquivo truncado; o kit não regrava o que não consegue ler.

**Como resolver:**

1. Confira o JSON e corrija a vírgula, a chave ou o fechamento que faltou.
2. Se não quiser recuperar, mova o arquivo para um backup: o instalador recria o que falta.
3. Rode de novo.

**Comandos:**

```sh
python3 -m json.tool spec/_fontes/kit.json
mv spec/_fontes/kit.json spec/_fontes/kit.json.bak
npx @bsdesenv/prumo@1.10.0 instalar
```

### kit-sujo

O kit tem mudança não commitada em peça do manifesto, o arquivo do pacote difere do histórico, ou não deu para conferir o git do kit.

**Causa:** Cópia suja não bate com commit nenhum e a peça viraria `editada` inexplicável no projeto. Sem conseguir conferir, o kit recusa em vez de arriscar.

**Como resolver:**

1. No clone: commite ou descarte a mudança no próprio kit e rode de novo.
2. Se o `git status` do kit dá erro, resolva o erro do git primeiro (índice corrompido, `index.lock` esquecido) e rode de novo.
3. No pacote npm: reinstale a versão fixada, que leva o histórico gerado no prepack.
4. Não aplique, porte ou troque enquanto o kit estiver sujo.

**Comandos:**

```sh
git -C <caminho-do-kit> status --porcelain
git -C <caminho-do-kit> add -A && git -C <caminho-do-kit> commit -m 'estado do kit'
npx @bsdesenv/prumo@1.10.0 atualizar
```

### kit-incompleto

Falta o `maquina.json` legível, o motor das etapas ou o histórico do pacote.

**Causa:** Clone interrompido, instalação npm corrompida ou cópia parcial do kit.

**Como resolver:**

1. Reinstale a versão fixada pelo npx, que traz o kit inteiro.
2. No clone, refaça o clone ou restaure a pasta do kit.

**Comandos:**

```sh
npx --yes @bsdesenv/prumo@1.10.0 instalar
npx @bsdesenv/prumo@1.10.0 atualizar
```

### sumiu

Os planos ou as regras sumiram da pasta, ou voltaram a uma versão antiga.

**Causa:** O git do código troca e apaga, sem perguntar, o arquivo que ele ignora, por exemplo ao ir a um branch antigo que ainda guarda a cópia. Até a 1.9.0, o salvar e o enviar levavam essa falta, ou o texto velho, ao servidor.

**Como resolver:**

1. Na raiz do projeto, no seu branch, rode `npx @bsdesenv/prumo@1.10.0 ambiente receber`: ele traz de volta o que está salvo e sumiu da pasta.
2. Se o arquivo não voltou, ele foi apagado no ambiente. Ache o commit que o apagou com o comando do log que tem `--diff-filter=D`.
3. Se o arquivo está na pasta com o texto antigo, rode o comando do log que tem `-p`, trocando `<arquivo>` pelo caminho dele. Ele mostra, do commit mais novo ao mais velho, o que mudou no arquivo. Ache o commit que pôs o texto antigo: nele, o texto certo está nas linhas com `-`.
4. Nos dois casos, traga a versão anterior ao commit que você achou com o comando do checkout, trocando `<commit>` por ele e `<arquivo>` pelo caminho do arquivo. O checkout troca o arquivo da pasta: o que não foi salvo nele se perde.
5. Rode `npx @bsdesenv/prumo@1.10.0 ambiente salvar` e depois `npx @bsdesenv/prumo@1.10.0 ambiente enviar`.
6. Rode `npx @bsdesenv/prumo@1.10.0 ambiente salvar` antes de trocar de branch: a edição que não foi salva não volta, e o git do código a troca sem perguntar.

**Comandos:**

```sh
npx @bsdesenv/prumo@1.10.0 ambiente receber
git --git-dir="$(git config prumo.ambiente)" log --diff-filter=D --name-only -- <pasta>
git --git-dir="$(git config prumo.ambiente)" log -p -- <arquivo>
git --git-dir="$(git config prumo.ambiente)" checkout <commit>^ -- <arquivo>
npx @bsdesenv/prumo@1.10.0 ambiente salvar
npx @bsdesenv/prumo@1.10.0 ambiente enviar
```

### acao-falhou

Uma ação falhou no meio da execução, com o motivo ao lado do ✗, e o comando parou.

**Causa:** O sistema recusou a escrita ou a remoção daquele caminho: permissão negada, disco cheio, arquivo em uso ou o git do projeto. O que veio antes já foi aplicado e fica; o que vinha depois não rodou.

**Como resolver:**

1. Resolva o motivo que o ✗ mostra: dono e permissão da pasta (`ls -ld <pasta>`), espaço em disco (`df -h .`) ou o programa que segura o arquivo.
2. Rode o mesmo comando de novo: o instalador refaz só o que falta, e o remover apaga o que sobrou. O backup do remover é gravado antes de apagar, e o caminho dele sai na tela.
3. Se o remover avisou que o `.claude/settings.json` já foi reescrito, o original está no backup, e rodar o remover de novo termina o que sobrou: ele reescreve antes de apagar, para o arquivo nunca chamar o que já saiu.

**Comandos:**

```sh
npx @bsdesenv/prumo@1.10.0 instalar
npx @bsdesenv/prumo@1.10.0 remover --simular
npx @bsdesenv/prumo@1.10.0 problemas acao-falhou
```

### sobra

Arquivo numa pasta do kit que o kit não tem mais, ou de módulo e runtime desligados.

**Causa:** A escolha mudou, ou o kit tirou o arquivo, e a cópia antiga ficou.

**Como resolver:**

1. Na atualização, num terminal, escolha apagar; o arquivo vai para o backup. Sem terminal, `--trocar <caminho>` apaga um, e `--aceitar` apaga todos.
2. Se o módulo ou o runtime deve voltar, religue em vez de apagar.

**Comandos:**

```sh
npx @bsdesenv/prumo@1.10.0 atualizar --aplicar
npx @bsdesenv/prumo@1.10.0 atualizar --trocar <caminho>
npx @bsdesenv/prumo@1.10.0 instalar --opcional <chave>=sim
```

### hooks-path

O `pre-commit` e o `commit-msg` não bloqueiam nada, ou o remover deixou um `core.hooksPath` alheio.

**Causa:** O git só usa `spec/_fontes/hooks` quando `core.hooksPath` aponta para lá.

**Como resolver:**

1. Confira o valor atual.
2. Ligue a trava com o caminho do kit, ou desligue com `--unset` se quiser voltar aos hooks antigos.

**Comandos:**

```sh
git config --get core.hooksPath
git config core.hooksPath spec/_fontes/hooks
git config --unset core.hooksPath
npx @bsdesenv/prumo@1.10.0 instalar
```
