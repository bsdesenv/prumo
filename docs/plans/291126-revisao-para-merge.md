# Revisão sênior para o merge da `desenv` na `main`: correções, provas e portão de saída

> 29/11/2026 · kit `prumo` · status: concluído em 30/11/2026, na `main` (prova: o status do [301126-revisao-2-para-merge](301126-revisao-2-para-merge.md)) · branch `desenv` (74 commits à frente da `main`, base `792e428`)
> Relacionado: [ajustes de engenharia](281126-ajustes-de-engenharia.md), [escolha de modelos por harness](281126-escolha-de-modelos-por-harness.md) e [organização do repositório](281126-organizacao-do-repositorio.md).
> Pronto quando: os bloqueadores R1 a R4 estiverem corrigidos, a documentação estiver sincronizada com o código, as provas de regressão cobrirem cada achado e `sh testar.sh` sair verde nas duas versões de Python do CI.

**Objetivo:** transformar a revisão da branch `desenv` num plano executável, com um commit por correção, sem fazer merge antes da decisão do dono. O merge só acontece quando o portão da seção 10 estiver inteiro.

**Arquitetura da revisão:** o código principal já está em produção na branch: `instalar.py`, `instalador/*.py`, `atualizar.py`, `remover.py`, `bin/prumo.mjs`, hooks e verificadores. A revisão não propõe reescrever o desenho; propõe fechar lacunas de segurança, de reconfiguração e de apresentação que a suíte atual não cobre.

---

## 1. Estado medido

| Item | Resultado |
|---|---|
| Commits à frente da `main` | 74 |
| Arquivos alterados | 193 (+15.039 / −391) |
| Árvore de trabalho | limpa; `origin/desenv` atualizado |
| Conflito com a `main` | nenhum (`git merge-tree` sem conflitos) |
| Suíte completa | 46/46 harnesses verdes em Python 3.12 |
| Suíte completa em Python 3.8 | 46/46 verdes |
| Pacote npm | `npm pack` gera o `historico/`, exclui `__pycache__` e fica abaixo de 2 MB |
| Migração | projeto instalado pela v1.5.1 atualiza pelo pacote do HEAD, com merge de adaptação e harnesses verdes |

**Conclusão:** a base está funcional e a cobertura é boa, mas há três achados de perda de dados/comportamento prometido e um de pergunta não feita que eu não levaria para a `main` sem correção ou decisão explícita do dono.

---

## 2. Princípios

1. **Não sobrescrever o que é do projeto.** Arquivo existente que o instalador não criou nesta rodada é protegido; só resposta explícita (`--modelo` ou terminal) pode trocar o `model:`.
2. **Falhar antes de escrever.** `kit.json` inválido, kit sujo ou manifesto incompleto param o comando com mensagem clara, sem deixar instalação parcial.
3. **Escolha gravada tem efeito.** Se o usuário muda `versionar` ou `ignorar`, o ignore precisa refletir a escolha ou a pendência precisa dizer exatamente o que falta.
4. **A saída humana é parte do contrato.** Plano, execução e pendências devem caber na tela sem truncar caminhos, e a saída de máquina não pode receber ANSI.
5. **Uma correção, um commit, `sh testar.sh` verde antes de cada commit.** Sem linha de coautoria nos commits.
6. **Documentação é produto.** `DOCUMENTACAO.md`, `ATUALIZAR.md`, `COMO-REPLICAR.md`, `README.md`, `spec/consumo` e `CHANGELOG` fazem parte do pacote e precisam descrever o comportamento que o código tem.

---

## 3. Decisões do dono

Estas decisões mudam o escopo de R1, R3, R13 e R14. Sem elas, a correção segura é a coluna “Recomendação”.

| # | Pergunta | Recomendação |
|---|---|---|
| D1 | Quando o `instalar` deve trocar o `model:` de um agente que já existia? | **Só com resposta explícita** (`--modelo` ou pergunta respondida) ou quando o valor atual ainda for placeholder do kit. O padrão aplicado não deve tocar arquivo existente do projeto |
| D2 | Mudar `versionar`/`ignorar` deve remover as linhas antigas do ignore automaticamente? | **Sim, só as linhas exatas que o kit escreveu**, usando `linha-fora` como o remover. O que o projeto tiver acrescentado fora da lista do kit fica |
| D3 | Projeto antigo com `<MODELO_MEDIO>` deve ganhar pendência de migração? | **Sim.** O marcador antigo não pode ficar mudo: mapear por runtime e listar o comando de correção |
| D4 | `spec/_fontes/feature.md` e `spec/roteamento.md` antigos recebem `devs`/`frente`? | **Instrução de porte no `ATUALIZAR.md`** e, se possível, pendência detectando template antigo. Instância não se atualiza sozinha; o dono decide se isso vira B5 |
| D5 | O B5 (propagar corpo de agente para projeto já instalado) entra neste merge? | **Não.** Continua em aberto no plano de ajustes; registrar o limite no CHANGELOG, como já está |
| D6 | `settings.local.json` com MCP local (D1 antigo) e nome `hooks/` (D5 antigo) entram agora? | **Não.** São decisões de produto separadas; este plano não mexe nelas |

---

## 4. Bloqueadores

### R1 — `instalar` não pode trocar o modelo de agente existente sem resposta explícita

**Problema**

`instalador/modelos.py:171-196` grava o `model:` em todo agente que existir, inclusive arquivo que veio do projeto. `instalador/respostas.py:396-399` aplica `haiku`/`sonnet` como padrão mesmo sem o usuário responder. O `copias.py` pula a cópia porque o arquivo existe, mas a ação `modelos` o reescreve.

**Evidência**

```bash
# num projeto com .claude/agents/mecanico.md contendo "model: meu-modelo-custom"
python3 instalar.py --projeto . --runtimes claude --sem-perguntas
# depois: model: haiku
```

Contradiz `DOCUMENTACAO.md:1295`, `DOCUMENTACAO.md:1333` e `CHANGELOG.md:74` (“Nunca sobrescreve”).

**Correção proposta**

- Levar a origem do valor (`flag`, `tty`, `kit.json`, `padrao`) até a ação `modelos`.
- Se a origem for `padrao`, trocar somente quando o valor atual for um placeholder conhecido (`<MODELO_LEVE>`, `<MODELO_PLENO>`, `<MODELO_PRINCIPAL>`, `<MODELO_MEDIO>` legado).
- Se a origem for `flag` ou `tty`, manter a sobrescrita explícita.
- Arquivo existente com modelo customizado fica intocado e entra como pendência informativa (ou é omitido do resumo, conforme D1).

**Arquivos:** `instalador/modelos.py`, `instalador/respostas.py`, `instalar.py`, `tests/modelos.test.py`, `tests/instalar.test.py`, `tests/remocao.test.py` (garantir que o remover continua reconhecendo a gravação do kit).

**Provas obrigatórias**

1. Agente existente com modelo customizado + instalação sem resposta → conteúdo e modelo iguais.
2. Agente existente com placeholder + instalação sem resposta → recebe o padrão.
3. `--modelo` explícito em agente existente → sobrescreve.
4. Segunda execução não escreve nada.
5. Remover continua apagando a instância que difere do template só pelo modelo do kit.

**Aceite:** nenhum arquivo do usuário com `model:` próprio é alterado sem flag/resposta; teste de regressão falha se a proteção for removida.

---

### R2 — `atualizar` não pode aceitar `kit.json` inválido

**Problema**

`atualizar.py:800-806` transforma JSON inválido em `{}` e segue; `atualizar.py:378` assume que o valor é dict; `atualizar.py:931-934` regrava o arquivo. Resultado: `{quebrado` é substituído por um `kit.json` novo, e `[]` gera traceback.

**Evidência**

```bash
# kit.json = "{quebrado"
python3 atualizar.py --projeto . --aplicar
# sai 0 e substitui o arquivo por {"porta": "...", "versao": "..."}

# kit.json = "[]"
python3 atualizar.py --projeto . --aplicar
# AttributeError: 'list' object has no attribute 'get'
```

O `instalar.py:435-437` já protege a instalação; o `atualizar` — porta pública e chamada pelo próprio `instalar` — não.

**Correção proposta**

- Validar `spec/_fontes/kit.json` no início de `main`, antes de `carregar()` e de qualquer ação.
- Arquivo ausente continua válido (projeto novo).
- JSON inválido, vazio ilegível ou não-objeto: saída 1 com o caminho e “corrija ou apague”; não escrever nada.
- Reutilizar a mesma mensagem/validação do `instalar.kit_json_ilegivel` sempre que possível.

**Arquivos:** `atualizar.py`, `tests/atualizar.test.py`, `tests/atualizar-ajustes.test.py`.

**Provas obrigatórias**

1. `{quebrado`, `[]`, `null`, arquivo vazio e arquivo ausente.
2. Diagnóstico e `--aplicar` nos dois modos.
3. O arquivo inválido permanece byte a byte depois do erro.
4. `instalar` que chama `atualizar` recebe a falha e não deixa o projeto parcial.

**Aceite:** `atualizar` nunca regrava um `kit.json` que não conseguiu ler; falha com 1 e mensagem clara.

---

### R3 — `versionar` e mudança de `ignorar` precisam ter efeito no ignore existente

**Problema**

`instalador/git.py:87-125` filtra o que não será adicionado, mas nunca emite `linha-fora` para o que já está no `.gitignore` ou no `.git/info/exclude`. O `CHANGELOG.md:25-28` promete que a escolha “sai do `.gitignore` e do `.git/info/exclude`”.

**Evidência**

```bash
# 1) instala com --ignorar time --versionar nenhum
# 2) reconfigura com --versionar ambos
grep -n 'spec/\|docs/' .gitignore     # as linhas continuam lá
git check-ignore -v spec/x docs/x     # o git continua ignorando
```

O `git.py` só acrescenta pendência textual; o `pre-commit` passa a permitir, mas o `git add` continua bloqueado.

O mesmo ocorre ao trocar `--ignorar time` por `--ignorar maquina`: as linhas antigas de `escolha` ficam no `.gitignore` e a escolha não reduz o ignore do time.

**Correção proposta**

- Ler o estado anterior do `kit.json` (`git.versionar` e `git.ignorar`).
- Para caminhos que passaram a ser versionados, emitir `linha-fora` nas linhas exatas do manifesto nos dois arquivos onde existirem.
- Para mudança de `ignorar`, remover as linhas do local antigo que o kit havia escrito e gravar no local novo.
- Se não houver registro anterior (primeira execução), não remover linhas de terceiros; nesse caso, manter a pendência manual como hoje.
- Atualizar o texto do `CHANGELOG`/`DOCUMENTACAO` para o comportamento final, seja automático ou manual.

**Arquivos:** `instalador/git.py`, `tests/instalar-git.test.py`, `tests/instalar.test.py`, `CHANGELOG.md`, `docs/DOCUMENTACAO.md`.

**Provas obrigatórias**

1. `nenhum` → `ambos`: `spec/` e `docs/` saem do `.gitignore`/exclude e `git check-ignore` deixa de casar.
2. `ambos` → `nenhum`: as linhas voltam.
3. `time` → `maquina`: o que era time sai do `.gitignore` e entra no exclude.
4. Linha alheia (`backend/.env`) não é tocada.
5. Segunda execução não escreve nada.

**Aceite:** a escolha gravada corresponde ao estado real do ignore; a pendência manual só aparece quando o projeto tem edição que o kit não reconhece.

---

### R4 — Projeto novo que escolhe Claude precisa ser perguntado sobre `custo` e `rodapé`

**Problema**

`instalador/respostas.py:303` calcula `com_claude` antes da pergunta de runtimes (`:345`). Em projeto vazio, o usuário escolhe `claude`, mas `mods` (`:304-309`) só inclui `release`; `custo` e `rodapé` entram por padrão (`padrao`), sem pergunta.

**Evidência**

```text
modulos opcoes= ['release'] padrao= []
custo True padrao
rodape True padrao
```

O inverso também acontece: projeto com `.claude` que escolhe só `opencode` ainda vê a pergunta de custo/rodapé.

**Correção proposta**

- Mover o cálculo de `com_claude` para depois de `ouve` da pergunta de runtimes.
- Recalcular `mods`, `padrao_mods` e `previstas` de módulos com a lista final.
- Manter a ordem “runtimes primeiro, depois módulos, modelos, versionar, ignorar e trava”.
- Se o usuário escolher `opencode` sem `claude`, não perguntar `custo`/`rodapé`.

**Arquivos:** `instalador/respostas.py`, `tests/instalar-cli.test.py`, `tests/instalar.test.py`.

**Provas obrigatórias**

1. Projeto vazio + escolha `claude` → pergunta de módulos com `custo` e `rodapé`.
2. Projeto vazio + escolha `opencode` → pergunta só com `release`.
3. Projeto com `.claude` + escolha `opencode` → só `release`.
4. Default do módulo continua igual quando o runtime já veio de flag/kit.json.
5. Numeração de passos não salta.

**Aceite:** todo projeto com `claude` na lista é perguntado sobre `custo` e `rodapé` na mesma rodada; todo projeto só com `opencode` não é.

---

## 5. Achados médios

### R5 — O `atualizar` bem-sucedido aparece como falha (`!`) na execução

**Problema:** `acoes.executar` não coloca a ação `atualizar` em `feito` (`instalador/acoes.py:221-233`); `instalar.py:288` usa `bool(parte["feito"])` e imprime `! peças do kit` mesmo com `--aplicar` correto.

**Correção:** em `imprimir_execucao`, tratar `tipo == "atualizar"` usando `parte["atualizar"]["codigo"] == 0`; incluir a ação no resumo de aplicadas ou manter a contagem separada, mas com `✓`.

**Provas:** sucesso mostra `✓`; retorno 1 mostra `!` e a pendência; teste não depende de texto de máquina.

**Arquivos:** `instalar.py`, `tests/instalar.test.py`.

---

### R6 — Plano e resumo truncam textos longos e reembrulham pendências

**Problema 1:** `instalar.py:249` devolve só `ui.etapas([...])[0]`; linhas longas de `modelos` perdem o final.

**Problema 2:** `ui.pendencias` usa 80 fixo (`ui.py:313-324`) e o resultado é passado para `ui.caixa`, que envolve de novo e trunca em `ui.py:217`. Caminhos longos são cortados, não apenas quebrados.

**Problema 3:** `ui.caixa` remove ANSI (`ui.py:217`), então as linhas coloridas de `imprimir_resumo`/`conclusao` perdem a cor.

**Correção:**

- `linha_de_etapa` devolve lista de linhas; quem imprime percorre todas.
- `pendencias` recebe a largura real; `caixa` não deve reembrulhar linhas já quebradas.
- `caixa` preserva ANSI ou colore depois de montar, como a `abertura`.
- Para caminho longo, quebrar em separador de diretório ou mostrar relativo ao projeto quando possível.

**Provas:** ação `modelos` com Claude e opencode completos; pendência com caminho de memória; terminal de 60 e 100 colunas; saída em pipe sem ANSI e sem truncamento.

**Arquivos:** `instalador/ui.py`, `instalar.py`, `remover.py`, `tests/ui.test.py`, `tests/instalar.test.py`, `tests/remover.test.py`.

---

### R7 — Mistura de TTY contamina a saída de máquina

**Problema:** `ui.em_tty` considera TTY se uma das streams for terminal (`ui.py:68-76`), mas `ui.ok`, `aviso`, `caixa` e `Spinner` escrevem em outra. Testado: com stdout em pipe e stderr em pty, `ui.ok("x")` devolveu ANSI no pipe.

O mesmo vale para `instalar.py` (stdout), `remover.py:241` (`tem_tty = ui.em_tty()`) e `atualizar.py`.

**Correção:**

- Separar “há terminal para perguntar” de “a stream de destino aceita cor/layout”.
- Cor e Unicode decididos pela stream de saída; `Spinner` verifica a stream onde escreve.
- `terminal.disponivel` continua exigindo entrada e saída de pergunta em TTY.
- Adicionar testes com streams falsas mistas.

**Provas:** stdout pipe + stderr tty não recebe ANSI; stdout tty + stderr pipe não recebe spinner; ambos tty mantém cor; `NO_COLOR`/`TERM=dumb` continuam valendo.

**Arquivos:** `instalador/ui.py`, `instalar.py`, `remover.py`, `atualizar.py`, `tests/ui.test.py`, `tests/instalar.test.py`, `tests/remover.test.py`.

---

### R8 — `hooks_devidos` liga hook de peça que não existe

**Problema:** `atualizar.py:307` inclui no conjunto `dentro` qualquer estado diferente de `fora`, inclusive `falta`. Se o grupo está parado por uma peça `editada`, o `--aplicar` não copia a faltante, mas a fiação dela entra no `settings.json`, apontando para arquivo inexistente.

**Correção:** excluir `falta` e `sobra` de `dentro`; a fiação só entra para peça presente (`ok`, `adaptada`, `editada`, `fork`, `merge`, `defasada`, `modo`). Se a peça for copiada depois, a próxima execução liga.

**Provas:** grupo com `editada` + `falta` e settings com hook da faltante; `--aplicar` não escreve a fiação; depois de resolver a editada, a próxima execução liga.

**Arquivos:** `atualizar.py`, `tests/atualizar.test.py`.

---

### R9 — `instalar` copia instâncias de um kit sujo antes de o `atualizar` recusar

**Problema:** `atualizar.py:827-835` recusa peças diretas de kit sujo/alterado, mas `instalar.py:149-150` executa `copias.planejar` antes; `copias.py:30-37` copia instâncias sem a checagem. O projeto pode ficar com instância “suja” que não bate com commit nenhum.

**Correção:** rodar a checagem de kit sujo/alterado no início do `instalar`, antes de qualquer ação; ou fazer a validação no `atualizar` antes das cópias. Mensagem clara e saída 1; `--simular` continua livre.

**Provas:** kit com edição em `claude/agents/` ou em peça do manifesto → instalação para sem escrever; kit limpo → instalação normal; `--simular` não é bloqueado.

**Arquivos:** `instalar.py`, `instalador/copias.py`, `atualizar.py`, `tests/instalar.test.py`, `tests/atualizar.test.py`.

---

### R10 — `remover` deixa diretórios vazios do kit

**Problema:** `remocao.py:187-196` só planeja `pasta-fora` para as duas entradas de `maquina.json` (`spec/features` e `docs/plans`). As peças que são pastas (`spec/_fontes/fixtures`) e as instâncias (`.claude/agents`, `.claude/hooks`, `.claude/skills`, `.opencode/...`) ficam com dezenas de diretórios vazios.

**Correção:** planejar remoção de diretórios que ficariam vazios para todas as pastas de peças e instâncias do kit, de baixo para cima. Nunca remover diretório com conteúdo do usuário; preservar `.git`, `.claude` e `.opencode` se ainda tiverem arquivos.

**Provas:** árvore real da instalação limpa; remover sem `--spec`; verificar diretórios do kit vazios removidos; `spec/produto.md` e arquivos do usuário intactos; segunda execução “nada a fazer”.

**Arquivos:** `instalador/remocao.py`, `tests/remocao.test.py`, `tests/remover.test.py`.

---

### R11 — Backup do remover não cobre `core.hooksPath`

**Problema:** `remover.py:72-90` inclui `apaga`, `pasta-fora` e `linha-fora`, mas não a ação `desconfig` (`instalador/acoes.py:157-164`). O `core.hooksPath` é removido sem registro no tar, apesar de o texto prometer “um tar com tudo que sai”.

**Correção:** incluir no tar um arquivo de registro (por exemplo, `prumo-remocao-config.txt`) com o valor de `core.hooksPath` e o comando de restauração. Não copiar `.git/config` inteiro, que pode conter credenciais.

**Provas:** remover com `core.hooksPath` do kit; tar contém o registro com o valor; configuração removida; restauração manual possível.

**Arquivos:** `remover.py`, `tests/remover.test.py`.

---

### R12 — Parser do `pre-commit` assume JSON multilinha

**Problema:** `hooks/pre-commit:61-75` usa `sed` por faixa até `]`. Com `kit.json` em uma linha, ele captura também chaves/valores de outras listas. Em casos extremos, um arquivo com nome de chave (`liberar`, `versionar_apesar`) pode ser bloqueado indevidamente.

**Correção:** ler o `kit.json` com `python3` no hook, que o kit já exige; ou documentar/validar a forma de uma entrada por linha. O parser deve tratar arquivo ausente, JSON inválido e listas vazias, sem quebrar o commit.

**Provas:** JSON multilinha, JSON de uma linha, lista vazia, arquivo ausente e JSON inválido; casos de `versionar`, `naoversionar`, `liberar` e `versionar_apesar`.

**Arquivos:** `hooks/pre-commit`, `hooks/versionamento.test.sh`, `tests/verificar-generico.test.sh` se aplicável.

---

## 6. Migração de projetos já instalados

### R13 — Placeholders antigos `<MODELO_MEDIO>` não podem ficar mudos

**Problema:** `instalador/pendencias.py:27-28` só reconhece `<MODELO_PRINCIPAL>`, `<MODELO_LEVE>` e `<MODELO_PLENO>`. A v1.5.1 usava `<MODELO_MEDIO>` no `opencode.json` (`model` e `explore`) e no `claude/agents/pleno.md`. Um projeto que não preencheu esses valores não recebe pendência de modelo; o `--etapa modelos` pode não corrigir o `opencode.json` se não houver resposta de principal.

**Correção:**

- Mapear `<MODELO_MEDIO>` por contexto:
  - `.claude/agents/pleno.md` → papel `pleno`;
  - `opencode.json` (model/explore) → papel `principal`;
  - agentes opencode, se houver o marcador antigo → papel correspondente.
- Adicionar ao `_lacuna`/`MARCADOR_MODELO` a resolução por runtime/destino, sem confundir o papel do Claude com o principal do OpenCode.
- Atualizar `ATUALIZAR.md:165` e `:307`, que ainda descrevem `<MODELO_MEDIO>`.

**Provas:** projeto no formato v1.5.1 com cada marcador antigo; pendência correta; comando `--etapa modelos` corrige; sem lista do OpenCode, a pendência permanece clara.

**Arquivos:** `instalador/pendencias.py`, `instalador/modelos.py`, `ATUALIZAR.md`, `tests/instalar-pendencias.test.py`, `tests/instalador.test.py`.

---

### R14 — `feature.md` e `roteamento.md` antigos precisam de instrução de porte

**Problema:** `spec/templates/feature.md` e `spec/templates/roteamento.md` são instâncias. Projetos antigos mantêm o template sem `devs`, `frente` e `hubs`; o `verificar-plano.sh` novo passa a exigir `devs` para qualquer feature pendente. O `atualizar` migra grafos existentes (`atualizar.py:527-548`), mas não o template; features novas criadas a partir dele ficam vermelhas.

**Correção:**

- Adicionar ao `ATUALIZAR.md` um bloco explícito de porte do `devs`/`frente`/`hubs` em `spec/_fontes/feature.md` e do parágrafo de frentes em `spec/roteamento.md`.
- Opcional: pendência detectando `spec/_fontes/feature.md` sem `devs` e `spec/roteamento.md` sem o parágrafo de frentes.
- Não atualizar instância automaticamente; respeitar a regra de que instância não se sobrescreve.

**Provas:** projeto antigo com feature pendente; após o porte, feature nova passa no validador; o `atualizar` não sobrescreve conteúdo do projeto.

**Arquivos:** `ATUALIZAR.md`, `docs/DOCUMENTACAO.md`, `tests/atualizar-ajustes.test.py`.

---

## 7. Sincronização da documentação

Atualizar antes do merge, porque a documentação é parte do pacote publicado.

| Arquivo | Linha | O que corrigir |
|---|---:|---|
| `docs/DOCUMENTACAO.md` | 1266 | contrato do `instalar`: `--modelo` e etapa `modelos` |
| `docs/DOCUMENTACAO.md` | 1280 | “rodam as três” → quatro etapas (`ignorar`, `maquina`, `modelos`, `trava`) |
| `docs/DOCUMENTACAO.md` | 1320 | `versionar` remove/ajusta o ignore existente, ou a pendência manual |
| `docs/DOCUMENTACAO.md` | 1327 | “Nada disso pede modelo” → o instalador pergunta e grava modelos |
| `docs/DOCUMENTACAO.md` | 1366 | tabela de perguntas: incluir `versionar` e as perguntas de modelo por runtime/papel |
| `docs/DOCUMENTACAO.md` | 1418 | tabela do `kit.json`: incluir `modelos` |
| `docs/DOCUMENTACAO.md` | 1509 | tabela do remover: instância com a gravação de modelos do kit também é apagável |
| `docs/DOCUMENTACAO.md` | 1130 | remover `claude/precos.json` da lista de cópia direta |
| `docs/DOCUMENTACAO.md` | 1401 | remover a afirmação de que `precos.json` é peça com `requer` |
| `docs/DOCUMENTACAO.md` | 358 | exceção do `docs/` quando `versionar docs`/`ambos` |
| `ATUALIZAR.md` | 165 | placeholders antigos de modelo |
| `ATUALIZAR.md` | 298 | `.claude/precos.json` não é mais cópia direta; é arquivo do projeto escrito pela IA |
| `ATUALIZAR.md` | 307 | `opencode.json` agora usa `<MODELO_PRINCIPAL>`/`<MODELO_LEVE>` e o instalador grava |
| `ATUALIZAR.md` | 386 | remover `claude/precos.json` da lista do `git log` de consumo |
| `ATUALIZAR.md` | 283/287 | incluir o porte de `devs`/`frente`/`hubs` do template |
| `spec/consumo/SKILL.md` | 52 | remover `claude/precos.json` da lista de peças do kit |
| `README.md` | 64-66 | incluir a entrevista de modelos no resumo das perguntas |
| `README.md` | 230 | “sessão no degrau médio” → a sessão é escolhida pelo usuário; o kit recomenda o degrau forte |
| `COMO-REPLICAR.md` | 325 | mesma correção da sessão no OpenCode |
| `COMO-REPLICAR.md` | 197 | `docs/` sempre no ignore, exceto `--versionar docs/ambos` |
| `CHANGELOG.md` | 25-28 | alinhar a promessa de remoção das linhas com o comportamento final |
| `CHANGELOG.md` | 74 / `DOCUMENTACAO.md` 1295, 1333 | “Nunca sobrescreve” precisa da exceção explícita dos modelos ou do novo comportamento protegido |
| `claude/settings.json` | 2 | `LEIA-ME.md` → `docs/LEIA-ME.md` |

Adicionar também ao `verificar-versao.sh` o `bin/prumo.mjs`, que tem exemplos `prumo@1.6.0` fora do portão (`scripts/kit/verificar-versao.sh:31`), e ao teste correspondente.

---

## 8. Matriz de testes de regressão

| # | Teste | Arquivo |
|---|---|---|
| 1 | Modelo customizado preservado; placeholder recebe padrão; flag explícita sobrescreve | `tests/modelos.test.py`, `tests/instalar.test.py` |
| 2 | `kit.json` inválido não é sobrescrito e derruba `atualizar` com 1 | `tests/atualizar.test.py` |
| 3 | `versionar`/`ignorar` reconfigurados mudam o ignore real | `tests/instalar-git.test.py`, `tests/instalar.test.py` |
| 4 | Projeto vazio + `claude` pergunta `custo` e `rodapé` | `tests/instalar-cli.test.py`, `tests/instalar.test.py` |
| 5 | `atualizar` bem-sucedido mostra `✓` e entra no resultado | `tests/instalar.test.py` |
| 6 | Ação longa e pendência com caminho longo não são truncadas | `tests/instalar.test.py`, `tests/ui.test.py` |
| 7 | Streams mistas não recebem ANSI/spinner | `tests/ui.test.py`, `tests/instalar.test.py` |
| 8 | `hooks_devidos` não liga peça `falta` em grupo parado | `tests/atualizar.test.py` |
| 9 | Kit sujo não copia instância | `tests/instalar.test.py` |
| 10 | Remover limpa diretórios vazios do kit | `tests/remocao.test.py`, `tests/remover.test.py` |
| 11 | Backup contém registro de `core.hooksPath` | `tests/remover.test.py` |
| 12 | `pre-commit` lê `kit.json` de uma linha | `hooks/versionamento.test.sh` |
| 13 | Marcadores `<MODELO_MEDIO>` viram pendência e são corrigidos | `tests/instalar-pendencias.test.py`, `tests/instalar.test.py` |
| 14 | Template antigo de feature/roteamento recebe instrução de porte | `tests/atualizar-ajustes.test.py` |
| 15 | `verificar-versao` barra `bin/prumo.mjs` desatualizado | `tests/publicacao.test.sh` |

Cada teste novo deve ter um caso que passa e um que falha de propósito quando a proteção é removida. Sem isso, a guarda não é guarda.

---

## 9. Ordem de execução

1. **R1** — proteção do modelo customizado; é o maior risco de perda de dados.
2. **R2** — validação do `kit.json` no `atualizar`; segundo maior risco.
3. **R3** — efeito real de `versionar`/`ignorar`.
4. **R4** — pergunta de módulos depois dos runtimes.
5. **R5–R7** — apresentação da execução, larguras, streams e `atualizar` com `✓`.
6. **R8–R12** — edget cases de atualização, instalação suja, remoção, backup e parser.
7. **R13–R14** — migração de projetos antigos.
8. **R15** — sincronização completa da documentação.
9. **R16–R17** — portão de versão e testes finais.

Cada passo: implementar, rodar o harness específico, rodar `sh testar.sh`, commit único. Não misturar correção de código com atualização de plano na mesma mudança.

---

## 10. Portão de merge

Antes de aprovar o merge da `desenv` na `main`:

- [x] R1–R4 corrigidos e com teste de regressão.
- [x] R5–R12 corrigidos; nada adiado sem registro.
- [x] R13–R14 com instrução de migração no `ATUALIZAR.md`.
- [x] Documentação da seção 7 sincronizada.
- [x] `sh testar.sh` verde em Python 3.12 e 3.8 (46/46 nas duas).
- [ ] `sh scripts/kit/verificar-versao.sh v1.6.0` verde quando a seção `## v1.6.0 (` do CHANGELOG existir (ainda não existe: a publicação é fora deste plano).
- [x] `git diff --check` limpo.
- [x] `git merge-tree` sem conflitos.
- [x] Revisão final do diff contra a `main`, commit a commit, sem segredo, sem caminho de máquina e sem marca de ferramenta de IA.
- [ ] Decisão do dono registrada neste plano; o merge não é automático.

---

## 11. Fora de escopo

- Atualizar automaticamente o corpo dos agentes em projetos já instalados (B5). Continua decisão de produto.
- Renomear `hooks/` (D5 antigo) e mexer no perfil de MCP de `settings.local.json` (D1 antigo).
- Reescrever o instalador, o `ui.py` ou os seletores de terminal.
- Publicar a versão. A publicação continua sendo tag na `main`, stage e 2FA, depois do portão acima.
- Corrigir o histórico antigo de commits (nomes/marcas antigas): a trava de genérico olha o push/PR atual.

---

## 12. Anexo: evidências da revisão

Comandos principais executados:

```bash
git status
git log --oneline --reverse main..HEAD
git diff --stat main...HEAD
sh testar.sh
PATH=/tmp/py38bin:$PATH sh testar.sh
git diff --check main...HEAD
git merge-tree "$(git merge-base main HEAD)" main HEAD
```

Reproduções que sustentam os bloqueadores:

```bash
# R1: agente customizado sobrescrito
mkdir -p .claude/agents
printf -- '---\nname: mecanico\nmodel: meu-modelo-custom\n---\n\ncorpo\n' > .claude/agents/mecanico.md
python3 instalar.py --projeto . --runtimes claude --sem-perguntas
grep '^model:' .claude/agents/mecanico.md   # haiku

# R2: kit.json inválido
printf '{quebrado\n' > spec/_fontes/kit.json
python3 atualizar.py --projeto . --aplicar  # substitui o arquivo
printf '[]\n' > spec/_fontes/kit.json
python3 atualizar.py --projeto . --aplicar  # AttributeError

# R3: versionar não remove linha antiga
python3 instalar.py --projeto . --etapa ignorar --ignorar time --versionar nenhum --sem-perguntas
python3 instalar.py --projeto . --etapa ignorar --ignorar time --versionar ambos --sem-perguntas
git check-ignore -v spec/x                 # continua casando

# R4: projeto vazio escolhendo claude
# resolver fake: opcoes de modulos = ['release']; custo/rodape origem padrao
```

Evidências da suíte:

- 46 harnesses verdes em 3.12 e 3.8.
- `npm pack` com tarball exato, sem `__pycache__`, sem `docs/plans`/`docs/estudos`, com `historico/`.
- Migração v1.5.1 → HEAD preservando adaptação e rodando os harnesses instalados.
- Remoção com backup, blobs e `adaptadas`; segunda execução sem escrita.

---

## 13. Histórico de execução

| Data | O que mudou | Prova |
|---|---|---|
| 29/11/2026 | Revisão sênior da branch `desenv`; plano criado | 46 harnesses verdes em 3.12 e 3.8; achados reproduzidos |
| 29/11/2026 | R1–R16 executados conforme as recomendações D1–D4; D5 e D6 mantidos fora. Um commit por correção, com o harness específico e a suíte inteira antes de cada um | 46/46 em Python 3.12 e 3.8; `git diff --check` limpo; `git merge-tree` sem conflito; o portão de versão fica pendente da seção `## v1.6.0` |
