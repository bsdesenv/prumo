# Organização do repositório: raiz limpa, o que é do projeto separado do que é do kit

> 28/11/2026 · kit `prumo` · status: concluído em 28/11/2026, com desvios (seção 9); o `tests/raiz.test.py` guarda a raiz
> Relacionado: [Plano 2, kit genérico e independente](191126-2-kit-generico-e-independente.md) (nomes e caminhos pessoais, em execução) e [Plano 3, doc para qualquer dev](191126-3-doc-para-qualquer-dev.md) (doc em duas camadas, proposto). Este plano não refaz o que eles fazem: cuida de onde cada coisa mora.
> Pronto quando: a raiz tem só o que é contrato público e configuração; cada pasta responde "o que é" e "quem consome"; a instalação em projeto limpo não muda sem decisão; e uma trava impede a raiz de voltar a crescer.

## 1. Diagnóstico

Medido no repositório em 28/11/2026.

| Onde | Hoje | Problema |
|---|---|---|
| Raiz | 56 arquivos | 27 são testes (48%), 18 são scripts, 7 são docs e licença, 3 são configuração e 1 é dado; nada separa o que o projeto recebe do que é ferramenta do kit |
| Entregue ao projeto | 11 scripts e testes da raiz, listados no `maquina.json` | ficam ao lado de scripts só do kit (`gerar-historico.py`, `testar.sh`, `avaliacao/`) |
| Testes | 43 harnesses; 27 na raiz | os testes do instalador moram na raiz, longe de `instalador/`, que não tem nenhum teste dentro |
| Documentação | `README.md` (246 linhas), `LEIA-ME.md` (95), `DOCUMENTACAO.md` (1.734), `COMO-REPLICAR.md` (542), `ATUALIZAR.md` (399) | cinco docs na raiz; o `LEIA-ME.md` é narrativa pessoal, que o Plano 2 já aponta |
| Nomes ambíguos | três pastas com "hooks" | `hooks/` (git hooks que vão ao projeto), `claude/hooks/` (hooks do Claude Code) e `.githooks/` (hooks do próprio kit) |
| Nome que não diz o conteúdo | `fixtures/` (70 arquivos) | é entregue ao projeto (`maquina.json`), mas o nome sugere dado de teste |
| Duplicação | agentes em `claude/agents/` e `opencode/agents/` | três pares (`mecanico`, `pleno`, `navegador`) que diferem em 48 a 72 linhas: é intencional ou uma cópia? |
| Fora do lugar | `docs/estudos/` sem commit; `__pycache__/` na raiz e em `instalador/` | o estudo de anonimização (antes em `reports/` e `research_notes/` na raiz) não está versionado; o cache tem arquivos de Python 3.8 e 3.12 misturados |
| Versionado por engano? | `claude/settings.local.json` | vai ao projeto com MCPs locais (`laravel-boost`, `chrome-devtools-mcp`, `context7`) |

Pontos de acoplamento que definem o risco de cada movimento:

- `bin/prumo.mjs:104` chama `${KIT}/${comando}.py`: mover `instalar.py`, `atualizar.py` ou `remover.py` quebra o CLI do npm.
- Os testes localizam os módulos por `dirname(__file__)` (`AQUI`); 11 testes `.py` fazem `sys.path` ou `importlib` para importar a raiz, e 13 testes `.sh` resolvem caminhos por `dirname`, `$0` ou `../` (contagem por padrão de texto).
- O `package.json` lista a raiz à mão (campo `files`): arquivo fora da lista some do pacote publicado.
- O histórico do kit acha cada arquivo de origem pelo blob do git, com renomeações (`atualizar.py:134`), e as pendências comparam as cópias pelo destino (`instalador/pendencias.py:105`). Mover a origem é coberto por esse histórico, desde que destino e conteúdo fiquem iguais. Essa cobertura não está provada: a prova é atualizar um projeto a partir de uma versão anterior à mudança.
- O `testar.sh` acha os harnesses por glob (`*.test.py`, `*.test.sh`, `*.test.mjs`). Mover teste não exige lista nova.

## 2. Princípios

1. **Separar o que o projeto recebe do que é ferramenta do kit.** A pasta deve dizer a resposta sem precisar abrir o arquivo.
2. **Contrato público não se move por estética.** `instalar.py`, `atualizar.py`, `remover.py`, `conferir-maquina.sh`, `bin/prumo.mjs` e os nomes dos comandos ficam onde estão. Se um dia mudarem, é uma decisão com versão própria.
3. **Mover não pode mudar o que o projeto recebe.** A prova de cada fase é a árvore instalada antes e depois, idênticas.
4. **Trava em vez de lembrete.** O repositório já usa lista de permitidos (`verificar-generico.permitidos`). A raiz ganha a mesma regra, com teste.
5. **Uma fase, um commit, `sh testar.sh` verde antes de cada commit.** Sem linha de coautoria nos commits e no PR (regra do dono).

## 3. Estrutura alvo

```
prumo/
├── README.md              porta de entrada curta (Plano 3)
├── CHANGELOG.md
├── LICENSE
├── package.json           lista do pacote publicado
├── maquina.json           o que vai ao projeto e de onde
├── .gitignore
├── instalar.py            entradas públicas: não se movem
├── atualizar.py
├── remover.py
├── conferir-maquina.sh
├── testar.sh              roda todos os harnesses
├── bin/                   CLI do npm (prumo.mjs)
├── instalador/            pacote Python do instalador
├── tests/                 os 27 harnesses que estão hoje na raiz
├── scripts/
│   ├── verificacao/       verificar-*.sh, verificar-links.py, verificar-generico.permitidos e casos (entregues ao projeto)
│   └── kit/               backup.sh, instalar-review.sh, gerar-historico.py (ferramentas do kit)
├── docs/
│   ├── DOCUMENTACAO.md    referência técnica completa
│   ├── ATUALIZAR.md
│   ├── COMO-REPLICAR.md
│   ├── plans/             histórico datado (já existe)
│   └── estudos/           estudos e pareceres (já existe)
├── avaliacao/             medição de qualidade do kit (só do kit)
├── spec/ claude/ opencode/ mcp/ skills/ memory/ hooks/ ci/   peças entregues ao projeto (ficam como estão, salvo decisão da F0)
└── .github/ .githooks/    CI do kit e hooks do kit
```

Efeito na raiz planejado: de 56 arquivos para 11. Executado: 17, pelos motivos da seção 9, item 1.

## 4. Fases

### F0. Decisões do dono (sem código)

Recomendações, para o dono confirmar ou trocar:

| # | Pergunta | Recomendação |
|---|---|---|
| 1 | `docs/estudos/` (anonimização) está sem commit: versionar? | Versionar. Antes, checar nomes de projeto e de cliente, pela regra do Plano 2 |
| 2 | Duas pastas de git hook (`hooks/` e `.githooks/`) | Confirmar o que cada uma faz. Se as duas são necessárias, renomear para deixar claro quem usa: `git-hooks/` (vai ao projeto) e `.githooks/` (kit) |
| 3 | `fixtures/` é dado de teste ou material entregue? | Entregue (`maquina.json`). Vai junto com os verificadores, em `scripts/verificacao/casos/` |
| 4 | `claude/settings.local.json` versionado, com MCPs desta máquina | Se é padrão do kit, manter só o que vale para qualquer projeto. As entradas desta máquina saem |
| 5 | Agentes duplicados entre `claude/agents/` e `opencode/agents/` | Se a diferença é do formato de cada ferramenta, documentar a regra no `DOCUMENTACAO.md`. Se é cópia, gerar um a partir do outro. Não mexer antes de decidir |
| 6 | `LEIA-ME.md` (não vai ao projeto) e `backup.sh` (vai) | `LEIA-ME.md`: fundir no README e apagar, depois do Plano 2. `backup.sh`: confirmar se o projeto precisa dele; se não, sai do pacote |

### F1. Limpeza sem risco (S)

- Apagar os caches locais: `__pycache__/` na raiz e `instalador/__pycache__/` (são ignorados pelo git; nada muda no pacote).
- Versionar `docs/estudos/` conforme a decisão 1, depois de checar nomes.
- Apagar `LEIA-ME.md` conforme a decisão 6, junto com o Plano 2.

**Prova:** `sh testar.sh` com os 43 harnesses verdes; `git status` limpo.

### F2. Documentação em camadas (M)

- `ATUALIZAR.md`, `COMO-REPLICAR.md` e `DOCUMENTACAO.md` vão para `docs/`. O `README.md` fica na raiz e segue o Plano 3.
- Atualizar o campo `files` do `package.json` e as referências internas. Os docs citam caminhos da raiz em muitos lugares; o `verificar-links.py` pega o que quebrar.

**Prova:** `verificar-links.test.py` e `verificar-documentacao.sh` verdes; `empacotamento.test.sh` com a lista do pacote igual, salvo os três caminhos novos.

### F3. Testes em `tests/` (M)

- Mover os 27 harnesses da raiz para `tests/`.
- Trocar `AQUI = dirname(__file__)` pelo caminho da raiz onde for preciso. Os 11 `.py` com `sys.path` ou `importlib` são o trabalho principal; os 13 `.sh` com caminho relativo entram na mesma revisão.
- Dois testes entregues ao projeto (`verificar.test.sh` e `verificar-entrega.test.sh`) mudam a origem no `maquina.json`. O destino não muda.

**Prova:** `sh testar.sh` com os mesmos 43 harnesses verdes (o glob os encontra sem mudança no `testar.sh`).

### F4. Scripts em `scripts/` (M a L)

- `verificar-*.sh`, `verificar-links.py`, `verificar-generico.permitidos` e os casos de `fixtures/` vão para `scripts/verificacao/`.
- `backup.sh`, `instalar-review.sh` e `gerar-historico.py` vão para `scripts/kit/`. O `prepack` do `package.json` aponta para o novo caminho.
- Atualizar a origem no `maquina.json` (11 entradas da raiz mais as de `fixtures/`) e o `files` do `package.json`.
- **Não mover** `instalar.py`, `atualizar.py`, `remover.py` e `conferir-maquina.sh` nesta fase.

**Prova, a mais forte do plano:**
1. Instalar o kit num projeto temporário, com o commit de antes e com o de depois. As árvores instaladas têm de ser idênticas. Pela busca feita (`diff -r`, `filecmp`, `dircmp`), nenhum teste compara a árvore instalada inteira; o `portas.test.sh` usa comparação de diretório, e vale checar se serve de base.
2. Atualizar um projeto instalado com a versão anterior até a nova: sem conflito e sem arquivo sobrando.
3. Remover o mesmo projeto: o `remover.py` lê a origem para saber o que apagar (`instalador/remocao.py:104`), então a remoção entra na prova.

### F5. Nomes e duplicações (S)

- Aplicar as renomeações decididas na F0 (`hooks/`, `.githooks/`).
- Resolver a duplicação de agentes conforme a decisão 5.
- Mudança só de nome: um commit por renomeação, para o `git log --follow` seguir o arquivo.

**Prova:** a mesma da F4 (árvore instalada idêntica) e `sh testar.sh` verde.

### F6. Trava da raiz (S)

- Criar um teste que falha se aparecer item na raiz fora da lista permitida: os 11 arquivos da seção 3 e as pastas `bin/`, `instalador/`, `tests/`, `scripts/`, `docs/`, `avaliacao/` e as peças entregues.
- A lista mora em um arquivo como `verificar-generico.permitidos`, para quem adicionar uma pasta nova precisar justificar a mudança.

**Prova:** o teste passa na raiz nova e falha se um arquivo novo for criado na raiz.

## 5. Ordem e risco

| Fase | Tamanho | Risco | Pode parar depois dela? |
|---|---|---|---|
| F0 | — | nenhum | sim, é só decisão |
| F1 | S | nenhum (ignorado pelo git) | sim |
| F2 | M | links quebrados, lista do pacote | sim |
| F3 | M | imports e caminhos relativos em 24 testes (11 `.py`, 13 `.sh`) | sim |
| F4 | M a L | origem errada no `maquina.json` some do pacote | sim, se a prova da árvore falhar: reverte o commit |
| F5 | S | nenhum além do que a F4 cobre | sim |
| F6 | S | nenhum | sim |

Cada fase fecha com as provas da própria fase. Nenhuma fase muda o que o projeto recebe sem uma decisão explícita na F0.

## 6. Riscos

- **Links quebrados** entre os docs que citam caminhos da raiz. Pega pelo `verificar-links.py`.
- **Lista do pacote feita à mão** (`package.json` `files`). Arquivo esquecido some do pacote publicado. Pega pelo `empacotamento.test.sh`.
- **Testes que resolvem caminho relativo** (11 `.py`, 13 `.sh`). Pegam pelo `testar.sh`, desde que a conta de harnesses verdes não caia.
- **Estudo com nome de projeto ou de cliente** antes de versionar. Regra do Plano 2: checar antes do commit.
- **Mudança de nome que parece refator** mas altera o que vai ao projeto. A prova de árvore igual separa as duas coisas.

## 7. Fora deste plano

- Nomes pessoais e caminhos desta máquina: [Plano 2](191126-2-kit-generico-e-independente.md).
- Conteúdo do README e da doc para qualquer dev: [Plano 3](191126-3-doc-para-qualquer-dev.md).
- Mudança de comportamento de instalação ou atualização: é outro plano, com versão própria.

## 8. O que não foi verificado

Antes de executar cada item, confirmar:

- Se `hooks/` e `.githooks/` fazem coisas diferentes. Os arquivos não foram abertos; a leitura foi pelos nomes.
- Se o `ci/` (modelo de workflow entregue ao projeto) é confundido com `.github/workflows/` (CI do kit). É hipótese de nome, não medida.
- Se o `portas.test.sh` serve de base para comparar árvore instalada. Só foi visto que usa comparação de diretório.
- As contagens de referência da seção 1 são de arquivos que citam o nome do arquivo, não de ocorrências. Servem para dimensionar o risco, não para contar linhas a editar.

## 9. Execução: o que foi feito e o que mudou do plano

Executado em 28/11/2026 sobre o commit `90cf110`, com as decisões da F0. Sem `push`, sem linha de coautoria.

### Commits

| Commit | Fase | O que muda |
|---|---|---|
| `def71f8` | — | este plano e o índice |
| `495886b` | F1 | `docs/estudos/` fora do git; caches locais apagados |
| `3bc6ed6` | F2 | `DOCUMENTACAO.md` vai para `docs/`, com os links reescritos |
| `1da1207` | F2 | invariante do empacotamento: exclui planos e estudos, não `docs/` inteiro |
| `7d54ceb` | F3 | 25 harnesses do kit vão para `tests/`; guarda contra laço vazio |
| `2a8887d` | F4 | verificadores entregues e `fixtures/` em `scripts/projeto/`; ferramentas do kit em `scripts/kit/` |
| `1fabed4` | F6 | trava da raiz, `tests/raiz.test.py` |
| `9cfc872` | — | entrada em "Não lançado" no `CHANGELOG.md` |

### Provas

- **Instalação limpa** (F2 e F4): kit atual contra a referência, clone de `90cf110` com `historico/` gerado, 16 opções ligadas. Árvore igual, salvo dois arquivos que mudaram de propósito: `.claude/hooks/aviso-plano.test.py` (fallback de caminho) e `.claude/skills/spec-analyze/SKILL.md` (instrução de cópia).
- **Atualização** (F2 e F4): a referência atualizada pelo kit atual dá a mesma árvore da instalação limpa, salvo o `spec-analyze/SKILL.md`. Ele é **instância**, copiada uma vez e nunca atualizada por desenho. Os verificadores movidos, as `fixtures/` e o `aviso-plano.test.py` (peça) chegam iguais: a história do git segue as renomeações.
- **Remoção** (F4): a referência e a instalação atual, cada uma com o `remover.py` do seu commit, terminam sem nenhum arquivo do kit, com o mesmo resultado.
- **Suíte** (F3 e F4): 43 harnesses verdes, depois 44 com a trava. Em cada harness, o número de verificações é o mesmo, com `empacotamento` subindo de 62 para 66 por checagens novas.
- **Trava** (F6): com um arquivo extra na raiz, falha com um único problema, o próprio arquivo.

### Desvios do plano

1. **A raiz terminou com 17 arquivos, não 11.** Ficam na raiz, cada um por motivo: `LEIA-ME.md` e `backup.sh` (decisão 6); `ATUALIZAR.md` e `COMO-REPLICAR.md` (receitas que o agente lê pelo caminho da raiz, e o `COMO-REPLICAR.md` é a marca de identidade do kit que o `aviso-kit.py` instalado nos projetos procura); `gerar-historico.py` (usa a própria pasta como raiz do kit); `verificar-generico.permitidos` (lido na raiz do repositório); as entradas públicas `instalar.py`, `atualizar.py`, `remover.py`, `conferir-maquina.sh` e `testar.sh`; e os arquivos de configuração e de pacote.
2. **Só o `DOCUMENTACAO.md` foi para `docs/`.** Os outros dois documentos ficam pelo item 1.
3. **Os verificadores entregues foram para `scripts/projeto/`, não para `scripts/verificacao/`.** Eles viajam com as `fixtures/` e com os próprios testes: o `verificar.test.sh` lê `fixtures/` ao lado dele, e os `.sh` acham a raiz por `dirname`. A profundidade de `scripts/projeto/` é a mesma de `spec/_fontes/`, então os caminhos relativos continuam válidos. Foram junto o `instalar-review.sh` e os dois testes entregues.
4. **Renomeação de `hooks/` não foi feita.** São 80 referências, entre elas a constante `HOOK_ORIGEM` do `atualizar.py`. O nome `hooks` é o convencional, e a diferença para `.githooks/` (hooks do kit, ligados por `core.hooksPath` em cada clone) está explicada no mapa da seção 20. Por isso a F5 não tem renomeação.
5. **Invariante do empacotamento mudou de forma**, não de intenção: antes, "sem `docs/`"; agora, "sem `docs/plans/` nem `docs/estudos/`, e com `docs/DOCUMENTACAO.md`".
6. **Decisão 4 (`claude/settings.local.json`) não foi aplicada.** A premissa estava errada: os três servidores listados são o padrão do próprio kit (ver seção 1 e o `mcp/mcp.json`), e os agentes `pleno` e `navegador` dependem deles. Tirá-los mudaria o comportamento dos agentes nos projetos que recebem o arquivo. Fica pendente de confirmação.
7. **Decisão 5 (agentes duplicados) mantida**, como o dono pediu.

### Limitações que ficam

- `historico/` é artefato gerado, fora do git. Ele fica defasado quando as origens mudam, e o `testar.sh` não o regenera. Antes de rodar a suíte depois de mexer em origem, rode `python3 gerar-historico.py`. Vale considerar pôr isso no próprio `testar.sh`.
- Os testes que montam um clone do HEAD só enxergam mudança depois do commit. Por isso a F4 foi commitada antes de a suíte completa ser rodada.
- A instrução da `spec-analyze` só vale para instalações novas, como dito no item 1 das provas.
