# Como montar a estrutura num projeto novo

> Procedimento para rodar **no Claude, dentro do projeto novo**. Não é documentação para ler, é roteiro para executar.
>
> **Uso:** com o kit clonado na raiz da pasta dos projetos, abrir o agente na raiz do projeto e dizer:
> *"Instale o ambiente de IA a partir do projeto prumo."*
>
> O kit não é copiado para dentro do projeto. Ele é lido daqui, e o que fica no projeto é só o resultado.

---

## Retomar

Para continuar uma instalação que ficou no meio, o `instalar` deduz o que falta do estado do projeto: não há arquivo de progresso. Na raiz do projeto:

```bash
K=${PRUMO:-$(d=$PWD; while [ "$d" != / ]; do d=$(dirname "$d"); for n in prumo .prumo; do [ -f "$d/$n/COMO-REPLICAR.md" ] && echo "$d/$n" && exit; done; done)}
if [ -z "$K" ] && command -v npx >/dev/null 2>&1; then K=$(npx --yes @bsdesenv/prumo@1.9.1 caminho 2>/dev/null) || K=; fi
[ -n "$K" ] || { echo "kit não achado: clone o prumo na raiz da pasta dos projetos (ou export PRUMO=<caminho do kit>), ou instale o Node para usar o npx"; exit 1; }
python3 "$K/instalar.py" --projeto . --simular
```

Leia as **pendências** e a última linha, que é a frase de passagem, e siga os passos deste roteiro que elas apontam. Elas saem em dois grupos: as "para o agente" são suas; as "para o dev", repasse a quem pediu a instalação. A frase de quem retoma é **"continue a instalação do prumo"**: no Claude Code e no OpenCode, a skill `prumo` (`.claude/skills/prumo/SKILL.md`, já no projeto) acha o kit, e pelo clone a frase traz a pasta do kit. Sem nenhum dos dois assistentes na máquina, o instalador mostra no terminal a frase completa, que aponta essa skill: "Continue a instalação do prumo: leia .claude/skills/prumo/SKILL.md e siga.". Sem a skill no projeto, no lugar da frase sai o pedido para rodar o `instalar`; pelo clone, a frase leva a pasta do kit e sai sempre. O `--simular` não escreve e não pergunta; para aplicar, siga para as chamadas por etapa dos Passos 2, 6 e 7, com as respostas que faltam.

Se o `spec/_fontes/kit.json` ainda não tem `runtimes` (a interrupção foi antes do Passo 6), acrescente `--runtimes` à chamada com os runtimes do projeto: sem TTY, o `--simular` precisa deles para simular a etapa `maquina`.

Esta seção vale para retomar uma instalação que ficou no meio **neste roteiro**. Se o projeto já tinha o ambiente antes de começar, pare e siga o [`ATUALIZAR.md`](ATUALIZAR.md): o teste do "Antes de tudo" decide, e rodar este roteiro num projeto com ambiente apaga trabalho.

---

## Antes de tudo

```bash
[ -f spec/produto.md ] && echo "JA TEM AMBIENTE -> PARE: o roteiro e o ATUALIZAR.md" || echo "NAO TEM -> siga este roteiro"
```

**Se o projeto já tem o ambiente, pare aqui e siga o [`ATUALIZAR.md`](ATUALIZAR.md), qualquer que seja a palavra do pedido.** "Instalar", "refazer" e "padronizar" não querem dizer instalação nova. Este roteiro escreve a `spec/` do zero e copia por cima o que foi calibrado para o projeto: o `spec-analyze` com os caminhos dele, as fixtures com os nomes reais de tabela e de branch, e a `spec/` que descreve aquele produto. Nada disso está no git, então não há como recuperar.

**Depois, traga o kit em dia e confira a máquina**, antes de ler o resto. Trazer o kit em dia só vale pelo clone: com o clone, o bloco faz o pull; sem clone, ele usa o pacote do npx, e a versão é a do pacote.

```bash
K=${PRUMO:-$(d=$PWD; while [ "$d" != / ]; do d=$(dirname "$d"); for n in prumo .prumo; do [ -f "$d/$n/COMO-REPLICAR.md" ] && echo "$d/$n" && exit; done; done)}
if [ -z "$K" ] && command -v npx >/dev/null 2>&1; then K=$(npx --yes @bsdesenv/prumo@1.9.1 caminho 2>/dev/null) || K=; fi
[ -n "$K" ] || { echo "kit não achado: clone o prumo na raiz da pasta dos projetos (ou export PRUMO=<caminho do kit>), ou instale o Node para usar o npx"; exit 1; }
if [ -d "$K/.git" ]; then
  if [ -z "$(git -C "$K" status --porcelain --untracked-files=no)" ]; then GIT_TERMINAL_PROMPT=0 git -C "$K" pull --ff-only --quiet || echo "kit: o pull não avançou; segue com o kit como está"; else echo "kit: há mudança local no kit; segue sem pull"; fi
else
  echo "kit: pacote npm, sem pull; a versão é a do pacote"
fi
sh "$K/conferir-maquina.sh"
```

Se o pull trouxe commit, releia este arquivo do começo: o roteiro pode ter mudado. Se a conferência sair com `FALTA`, pare e diga ao usuário o que instalar.

---

## O que se gera

| Destino | Origem | Natureza |
|---|---|---|
| `spec/produto.md` `regras.md` `convencoes.md` `convencoes-processo.md` `roteamento.md` `glossario.md` `estado.md` | `pecas/spec/templates/` | Instância, escrita nos passos 3 a 5 |
| `spec/_fontes/feature.md` | `pecas/spec/templates/feature.md` | Cópia, instanciada com o vocabulário do projeto |
| `spec/_fontes/review.md` mais os dois frontmatters | `pecas/spec/templates/review.md` | Instância |
| `spec/_fontes/instalar-review.sh` | `instalar-review.sh` | Cópia direta |
| `spec/README.md` | Passo 5, item 7 | Instância. Índice da pasta mais a tabela Rosetta |
| `.claude/skills/spec/SKILL.md` | `pecas/spec/SKILL.md` | Cópia direta, com qualquer um dos dois assistentes |
| `.claude/skills/spec-analyze/SKILL.md` | `pecas/spec/analyze/SKILL.md` | Instância, checagens 1 a 4 com os comandos do projeto, com qualquer um dos dois assistentes |
| `.claude/skills/consumo/SKILL.md` | `pecas/spec/consumo/SKILL.md` | Cópia direta, com qualquer um dos dois assistentes |
| `.claude/skills/prumo/SKILL.md` | `pecas/spec/prumo/SKILL.md` | Cópia direta, com qualquer um dos dois assistentes |
| `.claude/skills/<projeto>/SKILL.md` mais `references/backend.md` e `references/frontend.md` | `pecas/spec/templates/inventario.md` | Instância, **três arquivos**. Quase sempre |
| `.claude/skills/<projeto>-qa/SKILL.md` | `pecas/spec/templates/qa.md` | Instância. Só com MCP de navegador |
| `~/.claude/projects/<slug>/memory/` | `pecas/memory/` | Duas cópias diretas, duas instâncias |
| `.claude/settings.json` `settings.local.json` `hooks/safety-net.sh` | `pecas/claude/` | Cópia, com o marcador de build do front resolvido |
| `.claude/hooks/safety-net.test.sh` e `safety-net.fixtures.txt` | `pecas/claude/hooks/` | Cópia. As fixtures ganham os nomes reais de tabela e de branch do projeto, menos o bloco `{REPO}` (o `git grep`), que se copia como veio |
| `.claude/guarda.json` | `pecas/claude/guarda.json` | Instância: a lista de guarda, com o que apaga dado nas ferramentas do projeto. Nasce sem regra; quem a preenche é o passo 6, pelo `--conferir` e pelo `--somar` |
| `.opencode/plugins/safety-net.js` e `safety-net.test.mjs` | `pecas/opencode/plugins/` | Cópia direta |
| `.opencode/plugins/aviso-cache.js` e `aviso-cache.test.mjs` | `pecas/opencode/plugins/` | Cópia direta |
| `spec/_fontes/hooks/pre-commit` | `pecas/hooks/pre-commit` | Cópia direta, salvo se o projeto versiona material de IA (então `NAO_VERSIONAR` vira instância, e `VERSIONAR_APESAR`, a lista de exceção a ele, que vem vazia no kit, abre caminho exato que o prefixo barraria) |
| `spec/_fontes/hooks/commit-msg` e `spec-acompanha` | `pecas/hooks/` | Cópia; o `spec-acompanha` com o mapa de gatilhos preenchido |
| `spec/_fontes/hooks/versionamento.test.sh` | `pecas/hooks/versionamento.test.sh` | Cópia direta. Testa o mecanismo e o `pre-commit` com gatilhos e listas de fixture, então roda igual em qualquer projeto |
| `spec/_fontes/backup.sh` | `backup.sh` | Instância só no bloco `CAMADA` (vazio onde a camada de IA é versionada) |
| `spec/_fontes/verificar-inventario.sh` | `verificar-inventario.sh` | Instância, caminhos do stack preenchidos. Vai junto com o inventário |
| `spec/_fontes/verificar-documentacao.sh` | `verificar-documentacao.sh` | Instância. **Só se houver documentação fora da `spec/`** |
| `spec/_fontes/verificar-comentarios.sh` | `verificar-comentarios.sh` | Instância. Só nas linguagens com `/** */` e `//` |
| `spec/_fontes/verificar-template.sh` | `verificar-template.sh` | Instância. **Só se o front tiver template declarativo** |
| `spec/_fontes/verificar-plano.sh` e `fixtures/plano/` | `verificar-plano.sh`, `fixtures/plano/` | Cópia direta, sempre: valida o grafo de execucao das features e nao leva nome de projeto |
| `spec/_fontes/verificar.test.sh` e `fixtures/` | `verificar.test.sh`, `fixtures/` | Cópia direta, sempre: o bloco `fixtures/plano` roda mesmo sem verificador estatico instalado |
| `spec/_fontes/verificar-entrega.sh` | `verificar-entrega.sh` | Instância: o bloco de variáveis do topo, com o lint do front e o formatador do back do projeto. É o portão do fim da tarefa, que encadeia o lint, o formatador, o inventário e a documentação. Quase sempre |
| `spec/_fontes/verificar-entrega.test.sh` | `verificar-entrega.test.sh` | Cópia direta, junto do portão. Sobrepõe a instância toda por `ENTREGA_*`, então roda igual em qualquer projeto |
| `.claude/agents/review.md` e `.opencode/agents/review.md` | Gerados pelo `instalar-review.sh` | Cópia |
| `.opencode/agents/juiz-forte.md` `juiz-medio.md` | `pecas/opencode/agents/` | Instância, lacunas preenchidas: `<NOME DO PROJETO>`. O modelo de cada juiz (`<MODELO_PLENO>` no forte, `<MODELO_PRINCIPAL>` no médio) o `instalar` grava no passo de modelos; sem escolha, a linha do modelo não entra e o OpenCode usa o que a pessoa já usa |
| `.opencode/agents/mecanico.md` `etapa.md` `navegador.md` `pleno.md` | `pecas/opencode/agents/` | Instância, lacunas preenchidas. A `etapa` é o condutor da fase: lacunas `<NOME DO PROJETO>` e `<MODELO_PRINCIPAL>`, e o `model` o `instalar` grava no passo de modelos; sem escolha, a linha do `model` não entra e o OpenCode usa o que a pessoa já usa. O `navegador.md` é **condicional**: só com MCP de navegador e a skill `<projeto>-qa` instalada |
| `.claude/agents/navegador.md` | `pecas/claude/agents/` | Instância, **condicional**: só com MCP de navegador e a skill `<projeto>-qa` instalada |
| `.claude/agents/levantamento.md` | `pecas/claude/agents/` | Instância, lacunas preenchidas |
| `.claude/agents/juiz-forte.md` `juiz-medio.md` | `pecas/claude/agents/` | Instância, lacunas preenchidas: `<NOME DO PROJETO>` e o modelo de cada juiz (`<MODELO_PRINCIPAL>` no forte, `<MODELO_PLENO>` no médio), que o `instalar` grava no passo de modelos |
| `.claude/agents/mecanico.md` `etapa.md` `pleno.md` | `pecas/claude/agents/` | Instância, lacunas preenchidas. A `etapa` é o condutor da fase: lacunas `<NOME DO PROJETO>` e `<MODELO_PRINCIPAL>`, e o `model` o `instalar` grava no passo de modelos. **Sem eles a tabela de `roteamento.md` promete executor que não existe** |
| `.opencode/package.json` | `pecas/opencode/package.json` | Cópia direta |
| `.mcp.json` e `opencode.json` | `pecas/mcp/` | Instância, caminhos resolvidos |
| `CLAUDE.md` mais o symlink `AGENTS.md` | Passo 8 | Instância |
| `docs/plans/README.md` | Passo 6 | Índice vazio, com o cabeçalho de status |
| `spec/_IAdoc/AMBIENTE-IA.md` | `pecas/spec/templates/ambiente-ia.md` | Instância, escrita por último e sem passar do tamanho do modelo |

Se em algum momento você precisar **editar o kit** para caber neste projeto, pare: a fronteira está errada e isso se resolve no kit, não se contorna aqui. O inverso também vale, e mais forte: **editar no projeto uma cópia direta `core`** (travas, validadores, receitas — marcadas no `maquina.json`) é fork, não calibração. Mecanismo ou política nova se muda **no prumo** e desce a todos pela atualização, senão cada projeto, montado pelo mesmo kit, anda com uma receita diferente; a peculiaridade do projeto entra pela instância que o core lê (fixtures, listas, conf) e, se não tem onde morar, isso é lacuna do kit — abre-se o ponto de calibração lá.

---

## Passo 1 — Detectar o stack e confirmar

Investigar, **não perguntar antes de olhar**. A estrutura sai de busca no projeto aberto, e nunca
da lembrança de outro projeto da mesma pasta:

```bash
find . -maxdepth 3 \( -name package.json -o -name composer.json -o -name pyproject.toml \
  -o -name go.mod -o -name Cargo.toml -o -name Gemfile -o -name pom.xml \) -not -path '*/vendor/*' -not -path '*/node_modules/*'
```

| O que descobrir | Onde olhar |
|---|---|
| Framework de frontend | O arquivo de configuração do front onde a busca achar, na raiz ou em subpasta, e o manifesto ao lado dele (o `package.json`, por exemplo). Se o template for do servidor, os arquivos de template. A pasta desse arquivo é a raiz do front |
| Diretórios de build do front | O que o framework gera e nunca deve ser lido: entra no marcador `__FRONT_BUILD_DIRS__` do `settings.json` |
| Banco | O arquivo de configuração do banco onde a busca achar, com a conexão padrão e a conexão correspondente |
| Versão do banco | Perguntar. O arquivo de config raramente diz, e a versão define o que é sintaxe proibida |
| Versão do framework backend | O manifesto do backend, o que a busca achou: `composer.json`, `pyproject.toml`, `go.mod`, `Gemfile`, `pom.xml` ou `Cargo.toml` |
| Raiz do backend | A pasta do manifesto do backend, onde a busca achar, na raiz ou em subpasta de qualquer nome. Os diretórios de código, de rota e de configuração saem dela |
| Runner de teste e de lint | O runner que o manifesto declara (os scripts do `package.json`, o `composer.json`, o `pyproject.toml`, o `Makefile`) e o arquivo de configuração dele |
| Rotas | Os arquivos de rota, onde a busca achar |
| Já existe instrução de agente? | `CLAUDE.md`, `AGENTS.md`, `.claude/`, `.opencode/` |
| Documentação fora da `spec/` | `docs/`, `documentation/`, wiki no repositório, ou ajuda dentro do próprio produto. Decide se o `verificar-documentacao.sh` entra |
| Template declarativo no front | Componente de arquivo único, `*.twig`, JSX ou template do servidor. Decide se o `verificar-template.sh` entra, e quais globais o framework injeta |
| Estilo de comentário das linguagens do projeto | `/** */` e `//`, ou `#`. Decide o `verificar-comentarios.sh`, que hoje só lê o primeiro par |
| Convenção de nome e de pasta **deste** projeto | Como o projeto já organiza o que tem. `app/` ou `application/`, `src/` ou `assets/js/`, módulo por feature ou por camada |

Apresentar o que encontrou numa tabela e **confirmar**. Nunca assumir. Nenhuma estrutura vale como
padrão por ser a de outro projeto ou a mais comum da pasta: o kit reconhece o projeto onde recebeu a
ordem, segue o padrão dele e instala o que é pertinente à arquitetura encontrada.

**A estrutura do projeto manda; o kit se acomoda a ela.** Nenhum caminho deste kit é obrigatório fora da `spec/`, do `.claude/` e do `docs/plans/`, que são o contrato do próprio ambiente. Projeto que guarda controller em `application/controllers/`, front em `assets/js/` ou doc em `documentation/` não muda nada disso: muda o preenchimento das lacunas. Se em algum ponto parecer que o projeto é que deveria se mexer para caber no kit, a leitura está invertida — o kit é o hóspede.

**Peça sem alvo real não se instala.** Verificador que não tem o que verificar, skill que descreve procedimento impossível, checagem de auditoria sobre pasta inexistente: os três não reprovam nada e dão a sensação de cobertura, que é pior que a ausência declarada. A regra vale nos dois roteiros e é o critério de todo bloco condicional daqui. Um projeto que herda do projeto anterior a restrição de sintaxe de um banco que ele nem usa fica pior do que se não tivesse regra nenhuma: a regra vira ruído e todo mundo aprende a ignorar o arquivo.

## Passo 1B — Se o projeto já tem ambiente de IA

A última linha do passo 1 quase sempre dá positivo. Projeto em que já se trabalha com agente costuma ter um arquivo de instrução grande, crescido por acréscimo, com regra numerada, seções de convenção e conhecimento de domínio misturados. **Isso não é obstáculo, é a melhor fonte que existe.**

Ler o código para levantar domínio tendo dezenas de KB de regra já escrita ao lado é jogar fora anos de decisão acumulada. O código diz o que o sistema faz; só o arquivo de instrução diz **por que** uma regra existe e o que já deu errado.

**Inventariar antes de escrever qualquer coisa:**

```bash
wc -l CLAUDE.md AGENTS.md 2>/dev/null
find .claude .opencode -type f -not -path "*/node_modules/*" 2>/dev/null
ls ~/.claude/projects/$(pwd | sed 's/[^A-Za-z0-9]/-/g')/memory/ 2>/dev/null
```

O último é a memória do runtime, que fica fora do repositório e é a camada que todo mundo esquece de auditar.

**Ordem de prioridade das fontes**, ao escrever a `spec/` nos passos 3 a 5:

| Prioridade | Fonte | Para quê |
|---|---|---|
| 1 | Arquivo de instrução existente | Regra, o porquê de cada uma, convenção, armadilha conhecida |
| 2 | Skills e agentes existentes | Inventário, procedimento, calibração de revisão |
| 3 | Memória do runtime | Preferência de trabalho do usuário, correção que ele já pediu |
| 4 | Código | Confirmar o que as três primeiras afirmam, e achar o que elas omitem |

A fonte 4 não é a última por ser menos importante: é a que **audita** as outras. Regra escrita em 2024 pode descrever um sistema que mudou.

**Ao redistribuir, para cada bloco do arquivo antigo pergunte "isto é o quê":**

| O bloco é | Vai para |
|---|---|
| Proibição com consequência concreta | `regras.md` |
| Preferência de estilo, padrão de código | `convencoes.md` |
| Domínio, perfil, entidade, módulo | `produto.md` |
| Termo que se confunde com outro | `glossario.md` |
| Passo a passo que se executa | Skill |
| Nome de arquivo, endpoint, componente | Skill de inventário |
| Decisão em aberto, direção atual | `estado.md` |
| Nada disso | Provavelmente é resíduo. Confirmar com o usuário e **descartar** |

**Não apagar nada até o final.** Copie o material antigo para uma pasta de backup fora do repositório, avise onde ficou, e só descarte depois que a verificação do fim deste documento passar. Instrução de agente não é versionada, então **não há histórico para recuperar**.

**A armadilha que morde:** ao encolher o arquivo de instrução, toda referência a "Regra #N" que sobreviver em skill, agente, hook ou memória vira ponteiro para o nada. Varrer com `grep -rn "Regra #" . .claude .opencode ~/.claude/projects/$(pwd | sed 's/[^A-Za-z0-9]/-/g')/memory/` e corrigir cada uma. Isso já escapou uma vez, em arquivo `.sh` e em memória, porque a varredura só olhou `.md`.

## Passo 2 — Resolver o ignore

A pasta `spec/` não é versionada. Rodar:

```bash
git check-ignore -v spec 2>/dev/null || echo "NAO IGNORADO"
```

Se não estiver coberta, perguntar ao usuário qual dos dois mecanismos da tabela abaixo ele quer. **A escolha é dele, não sua.** Com a resposta, o trabalho mecânico é do `instalar`:

```bash
K=${PRUMO:-$(d=$PWD; while [ "$d" != / ]; do d=$(dirname "$d"); for n in prumo .prumo; do [ -f "$d/$n/COMO-REPLICAR.md" ] && echo "$d/$n" && exit; done; done)}
if [ -z "$K" ] && command -v npx >/dev/null 2>&1; then K=$(npx --yes @bsdesenv/prumo@1.9.1 caminho 2>/dev/null) || K=; fi
[ -n "$K" ] || { echo "kit não achado: clone o prumo na raiz da pasta dos projetos (ou export PRUMO=<caminho do kit>), ou instale o Node para usar o npx"; exit 1; }
python3 "$K/instalar.py" --projeto . --etapa ignorar --ignorar maquina
```

Troque `maquina` por `time` ou `nao`, conforme a resposta. Sem resposta, rode a mesma chamada sem `--ignorar`: o `instalar` imprime o que escreveria e lista a pendência. Não escreva no `.git/info/exclude` nem no `.gitignore` por conta própria.

Junte `--versionar nenhum|spec|docs|ambos` para dizer o que vai ao repositório: `spec/`, `docs/`, os dois ou nenhum. Sem a flag, a pendência pede a escolha, e os dois ficam fora do git até lá.

O `instalar` cobre também `.claude`, `.opencode`, `CLAUDE.md`, `AGENTS.md`, `.mcp.json`, `opencode.json` e **`docs/`**, que guarda plano, análise, script de schema e suíte de teste: material de processo, não de produto.

**`docs/` vai no `.gitignore` do time**, salvo quando `--versionar docs` ou `--versionar ambos` o
leva ao repositório. Fora isso, não é escolha. O motivo é o alcance do estrago: `docs/` guarda plano, script de schema e suíte de teste, é a pasta que mais recebe arquivo no dia a dia, e é a que um `git add .` distraído commita inteira. Cobertura local não protege o colega, e é justamente o colega que vai clonar e commitar sem saber.

Para o **resto** (`spec/`, `.claude`, `.opencode`, `CLAUDE.md`, `AGENTS.md`, `.mcp.json`, `opencode.json`), há dois mecanismos e a escolha é do usuário, não sua:

| | Alcance | Quando |
|---|---|---|
| `.git/info/exclude` | Só esta máquina. Some no clone de outra pessoa | Não é commitado, então não mexe no repositório de ninguém |
| `.gitignore` | Time inteiro | Quando o usuário quiser que o colega também não commite. É arquivo rastreado, então **exige commit dele** |

**Nunca escrever em `.git/` nem no `.gitignore` por conta própria.** Imprimir o comando e esperar. A exceção é o usuário mandar escrever, o que acontece com frequência: aí escreva, e avise que o `.gitignore` precisa de commit dele para valer para o time.

**Três armadilhas, as três já morderam:**

1. **Ignorar não destrava o que já está rastreado.** Conferir com `git ls-files docs/ | head`. Se voltar arquivo, avisar: tirar do índice é `git rm --cached` mais commit, e isso remove o arquivo para todo mundo. O `instalar` não põe no ignore o `spec/` ou o `docs/` que o projeto já versiona enquanto a escolha de versionar está sem resposta: pergunte ao usuário e responda com `--versionar`.
2. **Padrão de conteúdo não é padrão de diretório.** `**/docs/*` cobre tudo dentro de `docs/` sem casar com o diretório em si. Ler o `.gitignore` de olho e concluir que falta cobertura é erro fácil.
3. **`git check-ignore` esconde a cobertura de time quando existe entrada local.** Se o `exclude` casa no diretório, o git para ali e nunca reporta o `.gitignore`. Conferir com a checagem 6B do `spec-analyze`, que trata os dois casos, em vez de olhar a saída crua.

Conferir no fim com `git status --porcelain`: do material de IA, só aparece o que a escolha de versionar pôs no git.

## Passo 3 — Rascunhar `produto.md` a partir do código

Este é o passo que torna a adoção viável num projeto que já existe. Levantar sozinho, sem perguntar:

| Seção | Como derivar |
|---|---|
| Módulos | Agrupar as rotas do projeto por prefixo e por controller. Cada grupo coeso é um módulo candidato |
| Entidades e prefixos | Ler as rotas e os models ou o schema do projeto: nome da tabela, chave primária e colunas. O prefixo de coluna aparece sozinho |
| Perfis | Procurar middleware de autorização, enum de perfil, tabela de papéis, constantes |
| Ambiente | Os manifestos de pacote e o arquivo de configuração do banco |
| Autenticação | Middleware das rotas, config de guard, boot do frontend |
| Glossário candidato | Nomes de model, de rota e de tabela que não são autoexplicativos |

Preencher a partir de `pecas/spec/templates/produto.md` e **apresentar como rascunho**, marcando o que foi inferido e o que ficou em branco. Lacuna declarada vale mais que preenchimento inventado.

## Passo 4 — Entrevistar as lacunas

Só o que o código **não** responde. Perguntar em blocos pequenos, uma decisão de cada vez, e gravar cada resposta na hora.

1. **Domínio em uma frase.** Para quem serve e que problema resolve. O código nunca diz isso.
2. **Perfis.** Quais existem, qual a hierarquia, e se algum é institucional sem ser papel gravado no banco. Esta última pergunta pega a armadilha mais comum de sistema com autorização em duas camadas.
3. **Regras invioláveis.** A pergunta que funciona: *"o que, se alguém fizer aqui, quebra produção, vaza dado ou some com dado?"* Só entra em `regras.md` o que tem consequência grave. Preferência de estilo vai para `convencoes.md`.
4. **Versão e limitações do banco.** Que sintaxe derruba a query em produção. Se o banco for legado, esta é a regra mais valiosa do conjunto.
5. **Schema e migration.** Quem pode alterar estrutura, e por qual caminho. Se as tabelas existem em produção e não são gerenciadas por migration, isso é regra inviolável **e** precisa bater com o bloqueio do `safety-net.sh`.
6. **Comandos de verificação.** O lint e o teste exatos. Vários arquivos vão referenciá-los.
7. **Direção atual.** No que está trabalhando, o que acabou de entregar, o que está pela metade.
8. **Lacunas conhecidas.** O que está errado ou faltando e ele já sabe. Cada uma vira `Q-xxx` em `estado.md`.
9. **Restrições de processo.** Arquivos de outro setor que não se toca, política de versionamento, quem faz backup.
10. **Modelos disponíveis** em cada runtime, para a tabela de `roteamento.md` e para os agents do OpenCode.
11. **Runtimes e opcionais.** Quais runtimes o projeto usa. A marca do Claude Code no commit e no PR (`Co-Authored-By`) não é pergunta: nenhum projeto a leva, e o `settings.json` do kit já vem com o `attribution` vazio. Os **opcionais** e o padrão de cada um estão no catálogo do manifesto (`maquina.json`) e em `python3 "$K/instalar.py" --help`; não há lista para decorar aqui. A trava de comando destrutivo (`safety-net`, nos dois runtimes) não é opcional: barra comando genérico, de dano irreversível, e não gasta token enquanto não bloqueia. As respostas vão para `spec/_fontes/kit.json`, gravadas pelo `instalar` (os runtimes e os opcionais respondidos), e o `atualizar.py` aplica as que são dele.

## Passo 5 — Escrever a `spec/`

Na ordem, cada um a partir do template correspondente:

1. `produto.md`, com o rascunho do passo 3 mais os itens 1 e 2.
2. `regras.md`, com os itens 3, 4 e 5. Cada regra com título imperativo, o porquê (a consequência concreta) e o caminho correto. **Regra sem o porquê é contornada.**
3. `convencoes.md`, mantendo só a seção de stack que se aplica e apagando as outras. Incluir o item 6.
4. `roteamento.md`, com os nomes de modelo do item 10.
5. `glossario.md`, com os termos do passo 3 mais o que apareceu na entrevista. Priorizar **os pares que se parecem e não são a mesma coisa**.
6. `estado.md`, com os itens 7, 8 e 9.
7. `README.md` da própria pasta: uma tabela dizendo o que cada arquivo responde, a regra de ouro (a pasta só vale enquanto for verdade), como ativar a trava do commit, e a **tabela Rosetta** abaixo.

Se já houver bloqueio executável para alguma regra (por exemplo, uma lista de arquivos proibidos em `settings.json`), **apontar para ele em vez de reescrever em prosa**. Duplicata deriva.

### A tabela Rosetta

Vai no `README.md` do item 7, quase literal. Serve para duas coisas: quem já conhece spec-driven development reconhece o pipeline em dez segundos, e fica registrado **onde divergimos de propósito**, para ninguém "corrigir" depois achando que é desleixo.

| No mercado | Aqui | Por quê |
|---|---|---|
| `constitution.md` | `regras.md` mais `convencoes.md` | Regra inviolável e preferência de estilo têm peso diferente |
| `/specify` → `spec.md` | SPECIFY → `features/<nome>.md` | Igual |
| `/clarify` | Suposição e pergunta em aberto obrigatórias no SPECIFY | Perguntar é parte de especificar |
| `/plan`, `/tasks`, `/implement` | PLAN, TASKS, IMPLEMENT | Igual |
| `/analyze` | skill `spec-analyze` | Igual, mais as checagens contra o código vivo |
| Profundidade fixa | `roteamento.md` | O padrão roda as quatro fases sempre. Aqui a tarefa escolhe |
| Sem doc persistente do sistema | `produto.md`, `glossario.md`, `estado.md` | O Spec Kit é por feature e esquece o todo |
| `AGENTS.md` | `CLAUDE.md`, com `AGENTS.md` como symlink | Um conteúdo, dois nomes. Cada runtime acha o nome que procura e nada é duplicado |

## Passo 6 — Instalar a máquina

```bash
K=${PRUMO:-$(d=$PWD; while [ "$d" != / ]; do d=$(dirname "$d"); for n in prumo .prumo; do [ -f "$d/$n/COMO-REPLICAR.md" ] && echo "$d/$n" && exit; done; done)}
if [ -z "$K" ] && command -v npx >/dev/null 2>&1; then K=$(npx --yes @bsdesenv/prumo@1.9.1 caminho 2>/dev/null) || K=; fi
[ -n "$K" ] || { echo "kit não achado: clone o prumo na raiz da pasta dos projetos (ou export PRUMO=<caminho do kit>), ou instale o Node para usar o npx"; exit 1; }

MEM=~/.claude/projects/$(pwd | sed 's/[^A-Za-z0-9]/-/g')/memory
python3 "$K/instalar.py" --projeto . --etapa maquina --etapa modelos --runtimes claude,opencode --opcional custo=sim --opcional release=nao --opcional verificar-entrega=sim --opcional navegador=nao
```

**Os juízes** são `juiz-forte` e `juiz-medio`, nos dois runtimes, e são o painel do validador: o `painel:` que o `verificar-plano.sh` imprime, pelos caminhos de risco do projeto em `spec/trava.txt`, diz quando rodam. Têm orçamento de turnos, o cruzado só entra no achado contestado e o registro é `## Conferência` no plano (ver `docs/DOCUMENTACAO.md`). Sem o juiz instalado, o painel não tem quem julgue.

**O `instalar` também pergunta o modelo de cada papel em cada runtime** — a sessão principal, o leve (`mecanico`, `navegador` e a leitura) e o pleno. O modelo é resposta do usuário, não decisão do agente: ele sabe o que tem assinado e configurado. No terminal a pergunta é um seletor com os aliases do Claude (haiku, sonnet, opus, fable) ou a lista de `opencode models`. O fable depende do plano e nunca é padrão: quem o escolhe sem tê-lo cai para o opus em tempo de uso (o hook `aviso-fable`, só no Claude Code; no OpenCode não há queda, e o seletor oferece o que a máquina lista); no pipe/CI, passe `--modelo HARNESS:PAPEL=ID` por resposta. Sem resposta, o padrão do Claude entra (`haiku` no leve, `sonnet` no pleno) e o resto fica pendente, listado no fim com o comando. No OpenCode não há padrão: sem resposta, a linha do modelo não entra e o OpenCode usa o que a pessoa já usa, sem nada pendente. No Claude Code o `model` da sessão não se impõe (quem escolhe é o dev no `/model`): o kit só registra. No OpenCode, o id tem de constar em `opencode models` desta máquina — id fora da lista o `instalar` recusa, porque fora da lista não é API configurada — e é gravado no `model` e no `small_model` do `opencode.json`, com o `explore` seguindo o principal. As respostas vão para o bloco `modelos` do `spec/_fontes/kit.json`, e quem grava nos arquivos é o `instalar`, nunca a IA.

O `instalar` cria as pastas vazias, copia as instâncias, dá permissão de execução, grava as respostas no `spec/_fontes/kit.json` e chama o `atualizar.py --aplicar` para as peças do manifesto, a memória do runtime inclusive. **Não chame o `atualizar.py` à mão.** O que já existe não é sobrescrito; entra na lista do que foi pulado. A memória do projeto é `$MEM`; a tabela abaixo instancia nela só o que é do projeto.

**Os opcionais que dependem do projeto são decisão do agente.** O catálogo, com o padrão e o que cada chave liga, está em `maquina.json` (a seção `opcionais`) e em `python3 "$K/instalar.py" --help`. Passe um `--opcional CHAVE=sim|nao` para cada decisão; a linha acima é exemplo, com os runtimes e os opcionais já respondidos — os do usuário no Passo 4 e os seus. Sem a resposta de um opcional do agente, o `instalar` lista a pendência e não copia a peça.

**Os verificadores estáticos entram por escolha, não em bloco.** São os opcionais `verificar-comentarios`, `verificar-documentacao`, `verificar-template` e `verificar-entrega`: cada um só vale onde tem alvo real; verificador sem alvo não reprova nada e dá falsa sensação de cobertura. O validador de plano, o verificador de preâmbulo, o `verificar.test.sh`, as fixtures e a régua do portão vêm pelo `atualizar.py`, que o `instalar` chama.

**O portão de entrega entra por último, porque encadeia os que existirem:** o lint do front e o formatador do back, nos arquivos alterados e novos, mais o inventário, a documentação e o preâmbulo (cinco etapas). Roda todas as etapas, imprime só a que falha e fecha com `entrega verde` ou `entrega vermelha`. Etapa sem ferramenta se desliga com valor vazio, escrito de propósito, e a linha final diz que foi pulada; lacuna `<...>` esquecida no bloco de variáveis do topo faz o script sair 1 antes de rodar qualquer coisa, porque esquecer de preencher não pode virar etapa pulada.

Depois de preencher as lacunas de cada um, `sh spec/_fontes/verificar.test.sh` tem de sair com zero falhas — é a mesma regra do `safety-net`: régua sem fixture nos dois sentidos não é régua. O harness pula com aviso o bloco cujo verificador não foi instalado; não é preciso apagar bloco nem fixture. O mesmo vale para `sh spec/_fontes/verificar-entrega.test.sh`, a régua do portão, que não tem nada a apagar: ela troca cada etapa por `ENTREGA_*` num repositório temporário.

Com o `opencode` nos runtimes, o `instalar` cria `.opencode/plugins` ao copiar o plugin. O OpenCode cria sozinho o `.opencode/node_modules` ao abrir, então não há `npm install` a rodar. O kit fica na 1.x do OpenCode, porque o `safety-net.js` é da API de plugin da 1.x, e na 2.x a trava some sem erro; o `atualizar.py` acusa o CLI na 2.x.

**Conferir a trava antes de seguir**, porque trava que ninguém testou não é trava: rodar os comandos do item 7 de [Como saber se deu certo](#como-saber-se-deu-certo), que dizem também quando rodar a bateria inteira. Se o projeto não usa opencode, apagar o plugin e o teste dele em vez de deixá-los quebrados.

A bateria inteira pede `git` instalado e a raiz do projeto gravável: as fixtures do `git grep` rodam num repositório descartável que o harness cria dentro da raiz e apaga ao sair, e sem `git` ou sem permissão de escrita ele aborta com `nao consegui montar o repositorio descartavel`. Os dois harnesses vão sempre junto com as fixtures, porque só eles entendem o marcador `{REPO}`.

Depois resolver as lacunas, todas do passo 1:

| Arquivo | Lacuna |
|---|---|
| `.claude/settings.json` | Trocar `"__FRONT_BUILD_DIRS__"` pelas entradas `Read/Edit` dos diretórios de build do front. Se não houver, remover a linha |
| `.claude/settings.json` | Trocar `"__COMANDOS_DE_VERIFICACAO__"` pelos comandos de verificação obrigatória deste stack (linter, formatador, suíte), no formato `"Bash(<comando>:*)"`. **Só o que não escreve fora do próprio artefato de build.** Sem isso, cada lint pedido pelo checklist gasta um turno de permissão, e turno negado paga o contexto inteiro sem produzir nada |
| `.claude/statusline.py`, `.claude/medir-consumo.py` e `.claude/medir-mcp.py` | Rodar `python3 .claude/medir-mcp.py` depois de resolver o `.mcp.json` e anotar o total no `AMBIENTE-IA.md`: é o custo fixo que cada server cobra em toda chamada, e sem o número alguém desliga o server errado. Fora isso, nada a preencher: os três descobrem o projeto sozinhos. A tabela de preço (`.claude/precos.json`, opcional `custo`) o `aviso-consumo` escreve na primeira conversa depois da instalação, pela seção 0 da skill `consumo`: durante a instalação não se mexe nela. Conferir que o rodapé aparece, com `echo '{"model":{"display_name":"x"},"transcript_path":""}' \| python3 .claude/statusline.py` |
| `.claude/guarda.json` | Rodar `python3 .claude/hooks/guarda/guarda.py --conferir` e seguir o que ele pede. São cinco assuntos (banco, contêiner, nuvem, publicação e atalhos), e cada um recebe o que o projeto usa, ou "não usa". As respostas e as regras vão em `.claude/guarda.novas.json`, e entram pelo mesmo comando com `--somar`. Terminou quando o `--conferir` não pede mais nada. Não editar o `guarda.json`: quem muda uma regra é a pessoa |
| `.mcp.json` | Remover servidor que o projeto não usa. O `browserUrl` vem preenchido com `127.0.0.1:9222`, a porta de depuração de costume: apontar para um navegador aberto com `--remote-debugging-port=9222`, ou trocar a porta |
| `opencode.json` | O `model` da sessão, o `small_model` e o `model` do `agent.explore` o `instalar` gravou com as respostas do passo de modelos (sem resposta, a linha não entra e o OpenCode usa o modelo que a pessoa já usa, sem nada pendente): a sessão é a que você escolheu, e o kit recomenda o degrau forte; o `mecanico`/`navegador` são o leve e o `pleno` é o topo. O bloco `compaction` (`auto`, `prune` e `reserved: 10000`: compacta sozinho, poda resultado antigo de ferramenta e reserva espaço para a compactação) vem pronto e é ajustável |
| `.opencode/agents/juiz-forte.md` e `juiz-medio.md` | `<NOME DO PROJETO>` e o modelo de cada juiz, que o `instalar` grava com as respostas do passo de modelos; sem resposta, a linha sai e o OpenCode usa o que a pessoa já usa |
| `.opencode/agents/mecanico.md`, `etapa.md`, `navegador.md` e `pleno.md` | `<NOME DO PROJETO>` (a `etapa` também tem `<MODELO_PRINCIPAL>`, lacuna de papel principal do `maquina.json`) e, no navegador, `<projeto>` da skill de QA. O `model` de cada agente o `instalar` gravou com as respostas do passo de modelos; sem resposta, a linha sai e o OpenCode usa o que a pessoa já usa |
| `.claude/agents/juiz-forte.md` e `juiz-medio.md` | `<NOME DO PROJETO>` e o modelo de cada juiz, que o `instalar` grava com as respostas do passo de modelos |
| `.claude/agents/navegador.md` e `levantamento.md` | `<NOME DO PROJETO>` e `<projeto>` da skill de QA; o `model` o `instalar` gravou. O `navegador` só entra com MCP de navegador |
| `.claude/agents/pleno.md` | A lista `mcp__*` do `tools:` acompanha os servers que ficaram no `.mcp.json`. O que a stack pede entra pelo passo 6B, com o sim do dev |
| `.claude/settings.json` | Os valores do `env` (auto-compact em 200000 e saída do Bash em 15000) e o `deny` dos quatro agentes embutidos (`Explore`, `Plan`, `general-purpose` e `claude`) vêm prontos e são ajustáveis. Não acrescentar ferramenta comum nem `Skill(...)` ao `deny` para encurtar o preâmbulo: em 07/10/2026 só o `Agent(...)` saiu da lista que o modelo recebe |
| `~/.claude/settings.json`, que é da máquina e não do projeto | `effortLevel` em `high`, uma vez por máquina: é o esforço padrão da sessão principal que o `roteamento.md` descreve, com `xhigh` só para plano, arquitetura e debug não óbvio. O roteiro não escreve nas configurações do usuário: conferir com `grep effortLevel ~/.claude/settings.json` e, se faltar, dizer ao usuário o que pôr |
| `.claude/agents/mecanico.md`, `etapa.md` e `pleno.md` | `<NOME DO PROJETO>` (a `etapa` também tem `<MODELO_PRINCIPAL>`; o `model` de cada agente o `instalar` gravou com as respostas do passo de modelos). **Conferir que os arquivos existem antes de escrever a tabela de `roteamento.md`:** nomear tier sem instanciar agente faz toda tarefa trivial rodar no principal, e o sintoma não aparece, só a fatura |
| `spec/_fontes/verificar-inventario.sh` | O diretório da skill de inventário e um `conferir()` por categoria de nome que o inventário cita, com o comando que lista o que existe no disco. **Rodar antes de gravar**, e corrigir o inventário até sair limpo: a primeira rodada quase sempre acha nome morto |
| `spec/_fontes/feature.md` | Trocar o exemplo genérico de perfil pelos perfis reais |
| `spec/_fontes/verificar-comentarios.sh` | Os caminhos de código e as extensões deste stack. O teto de 8 linhas de prosa só se mexe com motivo escrito |
| `spec/_fontes/verificar-documentacao.sh` | As duas pastas de doc, o padrão de caminho do stack, um `conferir_numero` por contagem que a doc declara, a fonte da lista de seções da ajuda, o arquivo de menu e o de rotas. **Apagar bloco cujo alvo não existir** |
| `spec/_fontes/verificar-template.sh` | O caminho e a extensão do front, as marcas do bloco de template e a lista de globais que o framework injeta. Não havendo template declarativo, apagar o arquivo e as fixtures; o harness pula o bloco com aviso |
| `spec/_fontes/verificar-entrega.sh` | As seis variáveis do bloco do topo que vêm com `<...>`: `LINT` (o comando do lint do front, que recebe os arquivos no fim da linha), `LINT_PASTAS` e `LINT_EXTENSOES` (onde e o quê ele recebe; nunca `spec/_fontes/fixtures/`: as `reprova-*` existem para reprovar os verificadores, e a pasta fica fora do lint porque não é código do projeto e pode reprovar nele), `FORMATADOR` (o do back, que corrige no lugar), `FORMATADOR_PASTAS` e `FORMATADOR_EXTENSOES` (onde e o quê ele recebe; só as pastas do back, nunca `spec/_fontes/fixtures/`: ele corrige no lugar e reescreveria as fixtures, que são a entrada dos verificadores). Vazio pula a etapa, exceto em `FORMATADOR_PASTAS`, onde vazio tira o filtro e vale para todas as pastas; `<...>` esquecido sai vermelho. Preencher só com o que o projeto já roda, e **rodar o portão antes de gravar**: a régua prova o mecanismo, não que as pastas e os comandos preenchidos são os do projeto |
| `spec/_fontes/hooks/spec-acompanha` | Preencher `GATILHOS` com os caminhos reais do passo 1: onde vivem models, migrations, controllers, policies, middleware, rotas do backend, telas e roteador do front. Cada linha é `"caminho\|docs aceitos\|o que conferir\|modo"`: os docs aceitos separados por espaço (pasta vale como prefixo, ex. `spec/features/`), e o modo `A` para o que só conta quando nasce (model, controller, tela) ou `*` para o que muda o que a spec afirma mesmo editado (rotas, policy, middleware, dependência). Gatilho largo vira escape em série; na dúvida, `A` |
| `.claude/hooks/safety-net.fixtures.txt` | Trocar os nomes genéricos (`minha_tabela`, `meu_container`, `minha-branch`, `src/pages/exemplo.vue`) pelos reais, e acrescentar o que for destrutivo **neste** stack. Fixture com nome que não existe testa menos do que parece. **A exceção é o bloco `{REPO}`** (a seção do `git grep`): o harness cria o repositório com os nomes da fixture, que por isso não são do projeto e se copiam como vieram. Ele supõe que o `permissions.deny` mantém `Read(**/package-lock.json)`, `Read(**/composer.lock)`, `Read(**/pnpm-lock.yaml)` e `Read(**/.env*)`: projeto que enxugar a lista mantém essas quatro, que não custam nada onde o arquivo não existe, e sem elas o harness falha. O bloco de escrita (`edit:`, `write:`, `apply_patch:`) supõe seeders e factories no `deny` da base: projeto que os liberou troca essas linhas para `PASSA` |
| `.claude/skills/spec-analyze/SKILL.md` | Nas checagens 1 a 4, trocar os `<...>` por comandos que **rodam neste projeto**. Executar cada um antes de gravar: comando de auditoria que erra na primeira rodada nunca mais é usado |
| Memória do runtime | Instanciar `$K/pecas/memory/spec-e-a-fonte-de-verdade.md` com a data e o caminho reais, gravar em `$MEM/`, e escrever o `$MEM/MEMORY.md` a partir de `$K/pecas/memory/MEMORY.md` com uma linha por memória instalada |

### Que peça entra, e por qual sinal

Tudo o que é condicional, num lugar só. O sinal vem do passo 1; na dúvida, perguntar em vez de instalar por hábito.

| Peça | Entra quando | Se não entrar |
|---|---|---|
| Inventário (`.claude/skills/<projeto>/`) e `verificar-inventario.sh` | O projeto tem classe, rota ou componente cujo nome exato se procura. Quase sempre | A checagem 3 do `spec-analyze` fica `N/A` |
| Skill de QA | Há MCP de navegador configurado | Não instalar. Procedimento de QA sem navegador é ficção |
| Agente `navegador` | Há MCP de navegador e a skill `<projeto>-qa` está instalada | Não instalar, e apagar a linha de tela de `roteamento.md` |
| `verificar-documentacao.sh` | Há documentação fora da `spec/` | Checagem 10 `N/A`, e o item 8 do review sai da checklist |
| `verificar-comentarios.sh` | As linguagens do projeto usam `/** */` e `//` | Os sete critérios de comentário viram convenção sem régua, e a seção continua valendo |
| `verificar-template.sh` | O front tem template declarativo com expressão embutida | Apagar arquivo e fixtures; o harness pula o bloco com aviso |
| `verificar.test.sh` e `fixtures/` | Sempre: o validador do grafo entra em todo projeto | Não se aplica |
| `verificar-entrega.sh` e `verificar-entrega.test.sh` | Há ao menos uma etapa com alvo: lint do front, formatador do back, inventário ou documentação. Quase sempre | Não instalar, e apagar a linha "Fim de toda tarefa" de `convencoes.md` e a do portão na checklist do `CLAUDE.md`. O fim da tarefa volta a ser um comando por verificação |
| Plugin do OpenCode | O projeto usa o segundo runtime | Apagar plugin e teste, em vez de deixá-los quebrados |
| Suíte, na seção de teste de `convencoes.md` | O projeto tem runner de teste | Apagar a seção, e dizer isso em uma linha |
| Regra de dialeto de banco | O banco tem versão ou sintaxe restrita | Não escrever regra de um banco que o projeto não usa |
| `pecas/hooks/pre-push`, e a config do commitlint que liga a segunda parte do `commit-msg` | O projeto versiona pelo commit — tem config do commitlint ou tag `v*` — ou decide adotar agora | Não instalar o `pre-push`. O `commit-msg` entra assim mesmo, porque carrega a spec; sem config do commitlint, a parte do versionamento sai da frente. A checagem 7D do `spec-analyze` fica `PENDENTE`, e a pendência fica à vista em toda auditoria |
| Seção "Commit e release" de `convencoes.md` | Os hooks de versionamento entraram | Apagar a seção |
| Check de release no CI: `pecas/ci/release-github.yml` ou `pecas/ci/release-gitlab.yml` | Os hooks de versionamento entraram **e** o deploy entra por PR ou MR. O host sai de `git remote get-url origin`; GitLab próprio pode não ter "gitlab" no domínio, então na dúvida perguntar | Outro host, ou deploy por push direto: o `pre-push` cobre sozinho |
| Módulo de vídeo tutorial: saiu do kit em 13/11/2026 e mora em repositório próprio, que traz a instalação e a atualização no README dele | O projeto pede vídeo tutorial | Não instalar daqui: o módulo tem instalação própria |

### As duas skills condicionais

Nenhuma das duas é cópia: as duas são instância, e só entram se o projeto pedir.

| Skill | Instalar quando | A partir de |
|---|---|---|
| Inventário, `.claude/skills/<projeto>/` (três arquivos) | **Quase sempre.** A checagem 3 do `spec-analyze` audita este arquivo, e sem ele a checagem fica sem alvo | `pecas/spec/templates/inventario.md` |
| QA, `.claude/skills/<projeto>-qa/SKILL.md` | Só se houver MCP de navegador configurado | `pecas/spec/templates/qa.md` |
| Agente `.claude/agents/navegador.md` | Só com MCP de navegador e a skill de QA instalada | `pecas/claude/agents/navegador.md` |

O template de inventário abre com duas regras que a auditoria depende: nome literal um por linha, e zero afirmação sobre domínio. Ler antes de preencher.

**O inventário nasce dividido em três arquivos**, não um: `SKILL.md` com o que não se descobre por comando (o mapa de classe para módulo, os agrupamentos) mais a tabela "considere derivar do código", e `references/backend.md` e `references/frontend.md` lidas só quando a pergunta é daquela camada. Arquivo único cobra a lista inteira para responder uma pergunta de uma camada só: num projeto real eram 16KB cobrados de quem só queria o nome de um componente, e a divisão tirou 76% do `SKILL.md`.

**Junto com o inventário entra o `spec/_fontes/verificar-inventario.sh`**, e ele não é opcional. É o que confronta cada nome citado com o disco. Nos dois projetos onde rodou pela primeira vez achou nome morto de cara, 13 num e 8 no outro: um inventário que dá o nome errado é pior que nenhum, porque o agente confia nele e gasta o turno atrás de um arquivo que não existe. Rodar até sair limpo antes de declarar o passo pronto.

Skill de QA num projeto sem navegador descreve um procedimento impossível. **Não instalar é a resposta certa**, não instalar vazia.

E instanciar o review a partir de `pecas/spec/templates/review.md`: preencher as lacunas `<...>` com o vocabulário real (camadas de autorização e seus códigos de erro, padrões de front, camada de reuso, comandos de verificação), gravar em `spec/_fontes/review.md`, criar os dois frontmatters ao lado, cada um com o `model:` do degrau de revisão daquele runtime — leve no Claude Code, médio no OpenCode — (nunca `inherit`, que roda o review no tamanho do principal), e rodar `./spec/_fontes/instalar-review.sh`.

### Que skill entra, e qual não entra

Só três nascem aqui: `spec` (o pipeline), `spec-analyze` (a auditoria) e, se você escrever, uma de inventário do projeto (que são três arquivos, mas uma skill só). O critério, ao ser tentado a acrescentar uma quarta:

- **Skill é procedimento**, um passo a passo que se executa. Regra, domínio e convenção **não** entram: o lugar delas é a `spec/`, que tem quem a mantenha verdadeira (o `pre-commit`, o ciclo de aprovação, a leitura no início de toda tarefa). Regra dentro de skill é regra sem manutenção.
- **Skill de conselho genérico não entra.** Já custou caro uma vez: uma skill de design vinda pronta de outro lugar tinha `description` que disparava em toda tarefa de frontend, e o conselho dela contradizia a regra de "use o design system, CSS custom é dívida" da `convencoes.md`. Peso morto que fica quieto é caro; peso morto que se convida e argumenta contra a regra é pior.

## Passo 6B — Propor o que a stack pede

O kit não traz servidor MCP, caminho nem comando de uma stack só. Isso o agente descobre aqui, depois do passo 6, e o dev decide.

1. **Descobrir.** Procure o servidor MCP que a stack oferece. Olhe as dependências de desenvolvimento, a documentação da stack e o `.mcp.json` que já existir. O nome do servidor sai do projeto, nunca da lembrança.
2. **Propor, um de cada vez.** Uma frase de até 25 palavras por servidor. Ela diz o que ele faz, o que roda na máquina (o comando do `.mcp.json`) e de onde vem (o pacote e o publicador). Diga também quais agentes o recebem: no Claude Code, a sessão e o `pleno`; no OpenCode, só o `pleno`. O sim de um servidor não vale para outro.
3. **O agente só grava com o sim do dev.** Servidor MCP roda código na máquina, e o `.mcp.json` o liga a cada sessão. Por isso o consentimento é item a item, dado na conversa. Quando o agente grava, o próprio assistente pergunta de novo, na tela: essa pergunta vem depois do sim da conversa.
4. **Onde gravar, no Claude Code.** O servidor vai ao `mcpServers.<nome>` do `.mcp.json`, com `type`, `command` e `args`. Depois acrescente `mcp__<nome>` à linha `tools:` do `.claude/agents/pleno.md`: só o `pleno` lista a ferramenta.
5. **Onde gravar, no OpenCode.** O servidor vai ao `mcp.<nome>` do `opencode.json`, com `type: "local"` e `command`. Grave também as duas permissões, para que só o `pleno` o alcance. A `permission` do nível de cima nega `<nome>*`, e a `permission` do `agent.pleno` o permite. Sem elas, os juízes e o `mecanico` também o alcançariam.
6. **Não gravar em `enabledMcpjsonServers`.** Esse campo aprova o servidor antes da confiança da pasta. Ele mora no `.claude/settings.json`, que vale para a equipe, e não no `settings.local.json`, que é de cada dev. O agente não o alarga: o kit o deixa só com os servidores dos modelos.
7. **Sem o sim, ou sem resposta, não grave nada.** Anote no `AMBIENTE-IA.md` o que foi proposto e ficou de fora, para a próxima sessão retomar.

O mesmo vale para o que o passo 1 achou: caminhos, comandos de teste e de lint e convenções. O agente propõe cada item e só grava com o sim.

## Passo 7 — Ativar a trava do commit

Dois hooks mantêm a `spec/` honesta. O `pre-commit` barra material de IA entrando em commit. O `commit-msg`, pelo `spec-acompanha`, barra commit que toca código descrito pela spec sem o doc certo da `spec/` junto: no stage, se a `spec/` é versionada; mexido depois do último commit, se não é. O hook decide o modo pelo `git ls-files`.

Depois das regras dele, o pre-commit roda cada arquivo de `spec/_fontes/hooks/pre-commit.d/`, em ordem alfabética: é onde o projeto, ou um módulo dele, põe a trava própria, sem editar o hook do kit. Código diferente de 0 barra o commit; arquivo sem permissão de execução também barra, com a mensagem, porque trava que não roda não é trava. Sem a pasta, nada muda.

Antes de ativar, **conferir se já existe hook em uso**, porque `core.hooksPath` substitui `.git/hooks/` inteiro:

```bash
ls .git/hooks/ | grep -v '\.sample$'
```

Se listar algo, **perguntar antes**: o `core.hooksPath` faz esses hooks pararem de rodar, e movê-los para `spec/_fontes/hooks/` é decisão do usuário. **A escolha é dele, não sua.** Com a resposta, o trabalho mecânico é do `instalar`:

```bash
K=${PRUMO:-$(d=$PWD; while [ "$d" != / ]; do d=$(dirname "$d"); for n in prumo .prumo; do [ -f "$d/$n/COMO-REPLICAR.md" ] && echo "$d/$n" && exit; done; done)}
if [ -z "$K" ] && command -v npx >/dev/null 2>&1; then K=$(npx --yes @bsdesenv/prumo@1.9.1 caminho 2>/dev/null) || K=; fi
[ -n "$K" ] || { echo "kit não achado: clone o prumo na raiz da pasta dos projetos (ou export PRUMO=<caminho do kit>), ou instale o Node para usar o npx"; exit 1; }
python3 "$K/instalar.py" --projeto . --etapa trava --trava sim
```

Troque `sim` por `nao`, conforme a resposta. Sem resposta, rode a mesma chamada sem `--trava`: o `instalar` imprime o que faria e lista a pendência. O `--trava sim` grava `core.hooksPath = spec/_fontes/hooks` no `.git/config`, local a este clone e nunca commitado; por isso a aprovação vem antes. Se já houver hook próprio ou outro `core.hooksPath`, o `instalar` não mexe e lista o que fazer.

Testar depois de ativar, sem sujar o repositório:

1. `git add -f spec/produto.md` e tentar commitar. Tem que bloquear na regra 1. Desfazer com `git restore --staged`.
2. Criar um model qualquer, `git add`, tentar commitar. Tem que bloquear na regra 2 listando `spec/produto.md`.
3. Repetir com a linha de escape: `git commit -m "chore: teste" -m "Spec-OK: teste da trava, desfeito em seguida"`. Tem que passar. Desfazer com `git reset --soft HEAD~1`, tirar do stage e apagar o model.
4. `sh spec/_fontes/hooks/versionamento.test.sh`. Tem que sair com zero falhas.

O escape `Spec-OK: <motivo>` vale só para a regra 2, e o motivo, de 10 caracteres ou mais, fica no `git log`. A regra 1 é política e não tem escape.

**Se os hooks de versionamento entraram** (passo 6), o mesmo `core.hooksPath` já os liga. Rodar
também, com a aprovação do usuário — o `npm install` é o que falta em todo clone novo, e sem ele o
`commit-msg` recusa todo commit, dizendo por quê:

```bash
git config push.followTags true                  # todo push leva a tag anotada, inclusive o do botão do editor
npm install
echo "ajuste" | npx commitlint                   # tem que sair 1
echo "fix: ajuste" | npx commitlint              # tem que sair 0
```

O `push.followTags` existe porque o botão de sincronizar do VS Code faz pull e push da branch e só
leva tag com `git.followTagsWhenSync`, desligado por padrão: sem ele, o commit do release sobe sem a
tag e o check de release do CI fica vermelho. Configurado no git, vale para todo `git push`, de
qualquer editor ou do terminal. Como o `core.hooksPath`, grava em `.git/config`: roda com a aprovação.

Preencher `BRANCH_DEPLOY`, `COMANDO_RELEASE` e `BRANCH_RELEASE` no `pre-push`. A última é a branch de trabalho, a que abre PR para a de deploy: no push dela o hook avisa, uma vez por commit, quando o topo sobe sem release e quando os verificadores da documentação divergem. Vazia, o aviso fica desligado. Se o check de release do CI entrou,
trocar `main` pela mesma branch no arquivo instalado: `.github/workflows/release.yml` no GitHub, ou o
job acrescentado ao `.gitlab-ci.yml` no GitLab.

## Passo 8 — O `CLAUDE.md`

**Se já existir**, classificar cada bloco por natureza e propor destino:

| Natureza | Destino | Teste |
|---|---|---|
| Preciso saber antes de qualquer ação, em toda tarefa | Fica no `CLAUDE.md` | Custa token em todo turno. Vale? |
| O que o produto é | `spec/produto.md` | Muda quando o produto muda, não quando o agente muda |
| O que quebra se violado | `spec/regras.md` | Tem consequência grave e irreversível |
| Como escrever código | `spec/convencoes.md` | É preferência ou padrão, não catástrofe |
| Procedimento passo a passo, sob demanda | Uma skill | Só é lido quando alguém vai fazer aquilo |
| Já imposto por configuração | Ponteiro de uma linha | Se a máquina já bloqueia, prosa é redundância |
| A tabela completa de travas: o que cada uma faz e quando dispara | `spec/_IAdoc/AMBIENTE-IA.md`, seção 3.7 | Só muda decisão a trava em que o agente pode esbarrar, e essa fica no `CLAUDE.md` com o comando do harness |
| A medição que sustenta as regras de economia | `spec/_IAdoc/AMBIENTE-IA.md`, seção 3.10 | Ninguém decide nada com ela no meio da tarefa |

**Aprovação item a item**, não em bloco. Antes de cortar, copiar o original para `spec/_backup-<DDMMAA>/`.

**Se não existir**, escrever do zero com: tabela de ponteiros para `spec/`, a seção **Operação barata**, stack e comandos, checklist com uma linha por regra inviolável mais a do portão de entrega, skills, agentes e MCPs, só as travas que mudam decisão, com os comandos dos harnesses, e estilo de output. Alvo, cerca de 150 linhas.

**O `CLAUDE.md` entra em toda chamada de todo agente**, o subagente barato inclusive, e toda sessão nova o grava de novo no cache. Por isso nele fica só o que muda decisão: a tabela completa de travas, com o que cada uma faz e quando dispara, vai para a seção 3.7 do `AMBIENTE-IA.md`, e a medição que sustenta as regras de economia vai para a 3.10. Foi o corte que levou o arquivo do projeto de origem de 18 para 13 KB, cerca de 1,4k tokens a menos em cada chamada.

Na checklist entram, além de uma linha por regra inviolável: o portão de entrega verde (`sh spec/_fontes/verificar-entrega.sh`, que já traz o lint, o formatador, o inventário, a documentação e o preâmbulo, e vai também em "Stack e comandos"), o teste da camada tocada, onde o critério de `convencoes.md` o pedir, e — onde houver documentação fora da `spec/` — a linha de que a página de uso e o capítulo de dev mudam no **mesmo commit** que o código que eles cobrem. O harness de cada trava instalada fica na seção das travas, junto do comando que o roda. Checklist que não cobra a doc é a que deixa a doc envelhecer em silêncio.

A seção **Operação barata** não se escreve do zero: colar de `pecas/spec/templates/operacao-barata.md`, que já traz a conta (releitura, gravação e saída), as sete regras na ordem do impacto medido — a 6, "Delegar é o padrão", com os embutidos `Explore`, `Plan`, `general-purpose` e `claude` negados, e a 7, "O preâmbulo pesa" —, mais a tabela de output. **É a seção de maior retorno do arquivo inteiro**, e tem que estar no `CLAUDE.md` em vez de numa skill porque regra que decide como cada chamada é feita precisa estar carregada antes da primeira chamada. O texto aponta para a seção 3.10 do `AMBIENTE-IA.md`, que o passo 9 escreve. A conta do cache (camadas, TTL, o que o quebra, as regras de sessão do humano) está no capítulo "O cache de contexto" da `DOCUMENTACAO.md` do kit, e não se copia para o projeto. Depois da primeira medição no projeto (`python3 .claude/medir-consumo.py`), trocar os números do projeto de origem pelos daqui.

Não duplicar as regras nos arquivos de agent: cópia inline é a duplicação que mais deriva, porque ninguém a audita.

### O ambiente à parte

**Com o ambiente à parte, o `CLAUDE.md` leva esta seção**, escrito agora ou já existente, para o assistente receber e enviar o ambiente sem ninguém lembrar de comando. Sem repositório à parte, ela não entra. Cole o bloco como está. Com o kit clonado, troque em cada comando `npx @bsdesenv/prumo ambiente` por `python3 <caminho do kit>/ambiente.py`. O `--simular` do Passo 10 mostra a pendência enquanto a seção faltar.

```markdown
## Ambiente à parte

O ambiente de IA tem um repositório só dele, separado do código. Quem roda estes comandos é a sessão que fala com a pessoa, nunca subagente. Cada comando roda sozinho, escrito como está.
- Arquivo do ambiente que o git do código ignora: nunca `git add -f`. O `salvar` guarda os que vão ao repositório à parte; os outros ficam só nesta máquina.
- No começo da conversa, antes da primeira tarefa: `npx @bsdesenv/prumo ambiente receber`.
- Ao fechar a tarefa, depois do commit do código: `npx @bsdesenv/prumo ambiente salvar` e em seguida `npx @bsdesenv/prumo ambiente enviar`. Se ele mostrar a mensagem para a equipe, mostre-a inteira à pessoa. Sem servidor ligado (o `receber` avisa), só o `salvar`.
- Falhou: diga à pessoa numa frase o que aconteceu e siga com o código.
- O comando disse que os dois lados mudaram o mesmo trecho: mostre as duas versões à pessoa, deixe o que valer e rode `salvar` e `enviar` de novo.
```

### O `AGENTS.md`

Criar como **symlink** para o `CLAUDE.md`, sempre, mesmo em projeto que hoje só usa o Claude Code:

```bash
ln -s CLAUDE.md AGENTS.md
```

Um conteúdo, dois nomes. O Claude Code procura `CLAUDE.md`; o OpenCode, o Codex, o Cursor e o Gemini CLI procuram `AGENTS.md`. Cada um acha o seu e carrega o mesmo texto uma vez.

**Não usar a linha `instructions` do `opencode.json` para isso**, que é o desvio óbvio e está errado: o OpenCode já varre `AGENTS.md` e `CLAUDE.md` sozinho e **soma** o que estiver em `instructions`. Com a linha, o arquivo entra duas vezes no contexto, em todo turno. Foi o que aconteceu no projeto de origem até 11/08/2026, e ninguém percebeu porque o sintoma é só a conta no fim do mês.

Conferir que `AGENTS.md` está coberto pelo ignore junto com o resto (passo 2) e que `ls -l AGENTS.md` mostra o link.

## Passo 9 — Gerar a documentação do ambiente

**Depois de tudo, menos do Passo 10.** Este documento descreve o que foi realmente instalado, então só dá para escrever depois que tudo existe.

Gerar `spec/_IAdoc/AMBIENTE-IA.md` a partir de `pecas/spec/templates/ambiente-ia.md`. É a porta de entrada de quem chega ao projeto: um arquivo só, explicando MCPs, `spec/`, skills, agentes, travas e como tudo se amarra num fluxo. Não passa do tamanho do modelo: o que não couber vira link para o arquivo que já diz aquilo, e quem delegar a escrita dá o teto no prompt.

Quatro exigências, e nenhuma é opcional:

1. **Descrever o que existe, não o template.** Se este projeto não tem segundo runtime, apagar as colunas e seções dele. Se um MCP não foi instalado, ele não aparece. Doc que descreve peça inexistente é pior que nenhuma doc: ensina errado e a pessoa para de confiar no resto.

2. **A seção 5 é trabalho de escrita, não lacuna de preencher.** Escolher uma tarefa plausível deste sistema, de tamanho médio, e percorrer as etapas com **nomes de arquivo reais deste repositório**. Depois, num parágrafo curto, trocar por uma segunda tarefa que **cria** algo novo (entidade, tabela), para mostrar onde o comportamento muda e a `spec/` precisa ser atualizada.

   Se você não conhece o sistema o suficiente para escrever isso, os passos 3 e 4 ficaram rasos. Volte, não invente exemplo genérico.

3. **Números e caminhos conferidos, não estimados.** Quantas linhas o `CLAUDE.md` tem, quantas skills existem, quais MCPs, quais caminhos-gatilho no hook. Rodar `wc -l` e `ls`, não chutar.

4. **As duas seções que o passo 8 tirou do `CLAUDE.md` moram aqui.** A tabela completa de travas, com o que cada uma faz e quando dispara, é a 3.7; a medição que sustenta as regras de economia é a 3.10, com os números do projeto de origem, datados, até a primeira medição deste projeto. Sem as duas, o corte do `CLAUDE.md` apagou a informação em vez de mudá-la de lugar.

Ao terminar, registrar o ponteiro em dois lugares: na tabela de "onde está cada coisa" do `CLAUDE.md`, e no `spec/README.md`.

Conferir os links relativos antes de dar por pronto:

```bash
cd spec/_IAdoc && grep -o '](\.\./[^)]*)' AMBIENTE-IA.md | sed 's|^](||; s|)$||' | sort -u | while read f; do
  [ -e "$f" ] && echo "OK        $f" || echo "QUEBRADO  $f"
done
```

---

## Passo 10 — Oferecer ao dev o que ficou com ele

O `--simular` lista o que ainda falta. Quem decide é o dev, não o assistente. Rode a simulação com o kit, pelo clone ou pelo npx:

```bash
K=${PRUMO:-$(d=$PWD; while [ "$d" != / ]; do d=$(dirname "$d"); for n in prumo .prumo; do [ -f "$d/$n/COMO-REPLICAR.md" ] && echo "$d/$n" && exit; done; done)}
if [ -z "$K" ] && command -v npx >/dev/null 2>&1; then K=$(npx --yes @bsdesenv/prumo@1.9.1 caminho 2>/dev/null) || K=; fi
[ -n "$K" ] || { echo "kit não achado: clone o prumo na raiz da pasta dos projetos (ou export PRUMO=<caminho do kit>), ou instale o Node para usar o npx"; exit 1; }
python3 "$K/instalar.py" --projeto . --simular
```

Depois, para cada item que ainda aparece, um de cada vez:

1. Explique o item em linguagem simples: o que é e o que muda se o dev aceitar. Faça uma pergunta de sim ou não.
2. Só faça o que o dev aceitar, com o sim dele. Com não, ou sem resposta, não grave nada e siga para o próximo item.
3. Para gravar, use a chamada que o item pede nos Passos 2, 6 ou 7, com a resposta do dev.
4. O que só o dev pode fazer, como criar o repositório privado ou confirmar o endereço, o assistente mostra como, na hora, e espera ele terminar.

**O ambiente num repositório à parte, ainda sem servidor.** No `--simular`, ele aparece na linha "opcional", depois das pendências e fora da contagem. Ele está só neste computador. Pergunte ao dev: "Quer ligar este repositório a um servidor seu (GitHub, GitLab ou outro)?" e diga que serve para ter cópia e abrir o ambiente em outra máquina. Com o sim, pergunte qual servidor, se o dev não disse, e rode `npx @bsdesenv/prumo@1.9.1 ambiente enviar`: sem servidor, ele não envia nada e mostra os passos, que servem para qualquer servidor git e que você passa um por vez. Só quando a escolha for o GitHub e o `gh` já estiver logado nesta máquina, ofereça criar o repositório por ele, privado e vazio (`gh repo create <nome> --private`). O `ambiente remoto <URL>` quem roda é o dev, num terminal, porque pede o "sim" dele. Depois disso, o `ambiente enviar` você pode rodar. No primeiro envio que dá certo, o comando mostra uma mensagem pronta para a equipe: passe-a à pessoa, inteira, para ela mandar a quem trabalha no projeto.

No OpenCode, ofereça também um modelo mais barato para as tarefas simples: o papel `leve`, com `--modelo opencode:leve=<id>` (o id tem de constar em `opencode models` desta máquina). Diga que, sem escolha, o OpenCode segue com o modelo que a pessoa já usa.

---

## Como saber se deu certo

Rodar os quinze, e não declarar pronto sem eles:

1. **Contexto:** abrir sessão nova e pedir uma tarefa de tamanho médio. O agente tem que achar sozinho o padrão de referência, a regra de autorização e o executor certo. Se ele perguntar o básico, o passo 4 foi raso.
2. **Sem duplicata:** escolher três regras e fazer `grep -rn` por elas em `CLAUDE.md`, `spec/`, `.claude/` e `.opencode/`. Cada uma em **um** lugar normativo, o resto ponteiro.
3. **Sem lacuna esquecida:** o `--simular` do Passo 10 não mostra pendência para o agente. É a mesma conta que o instalador faz antes de dizer que terminou.
4. **Review instalado:** rodar o script e conferir com `diff` que o corpo é idêntico nos dois runtimes.
5. **No git, só o que foi escolhido:** o `git status --porcelain` só mostra `spec/`, `.claude/`, `.opencode/`, `CLAUDE.md`, `.mcp.json` ou `opencode.json` se a escolha os mandou para o git.
6. **Doc do ambiente honesta:** ler `spec/_IAdoc/AMBIENTE-IA.md` do começo ao fim procurando o que ela afirma e não existe. Todo link relativo resolve, toda contagem confere, a seção 5 usa nomes de arquivo reais deste repositório. Um marcador `<...>` esquecido reprova.
7. **Travas testadas:** quem confere se a trava está ligada é o próprio assistente, porque ela roda em toda chamada dele. Rodar estes dois comandos, um de cada vez, pela ferramenta de terminal da conversa, aberta na raiz do projeto (num terminal seu a trava não roda):

   - `cat conferencia-da-trava.log` tem de ser BARRADO pela trava, com o motivo `casa com Read(**/*.log)`. O arquivo nem existe.
   - `git status --short` tem de rodar.
   - O primeiro respondeu que o arquivo não existe, ou foi recusado por outro motivo: a trava não está ligada nesta conversa, ou a lista dela perdeu a regra. Conferir no `.claude/settings.json` se o `deny` ainda tem `Read(**/*.log)`. No Claude Code, conferir também o hook `PreToolUse` que chama o `safety-net.sh` e se há `disableAllHooks`, nele, no `settings.local.json`, no `~/.claude/settings.json` ou na configuração da empresa. No OpenCode, conferir o plugin `.opencode/plugins/safety-net.js` e o `opencode --version` começando por 1, porque na 2.x o plugin não carrega. Depois de corrigir, abrir uma conversa nova e conferir de novo.
   - O segundo foi barrado: a trava está quebrada e barra tudo.

   Depois, as outras travas instaladas, sem nenhuma linha `FALHOU`:

   ```sh
   for t in trava-pleno trava-aprovacao trava-escrita; do [ ! -f .claude/hooks/$t.test.py ] || { python3 .claude/hooks/$t.test.py >/dev/null 2>&1 && echo "$t ok" || echo "$t FALHOU"; }; done
   ```

   O kit já roda a bateria inteira antes de cada versão. Havendo dúvida sobre a trava nesta máquina, rode-a aqui, em segundo plano, porque leva vários minutos: `sh .claude/hooks/safety-net.test.sh` e, no OpenCode, `node .opencode/plugins/safety-net.test.mjs`.
8. **Backup de pé:** `./spec/_fontes/backup.sh` gera o tar, `tar -tzf` mostra a `spec/`, o arquivo de instrução e a pasta de memória, e a data entra em `estado.md`. Só se aplica onde a camada de IA não é versionada, que é o caso padrão deste kit.
9. **Executor existe de verdade:** para cada tier nomeado na tabela de `spec/roteamento.md`, conferir que o arquivo do agente está no disco (`ls .claude/agents/ .opencode/agents/`). O `explore` do OpenCode não tem arquivo: é declarado no `opencode.json`, e se confere com `grep explore opencode.json`. Tabela que promete executor barato inexistente faz toda tarefa trivial rodar no modelo principal, e isso não gera erro nenhum: só fatura. Foi o defeito mais caro e mais invisível que este kit já produziu.
10. **Inventário não mente:** `sh spec/_fontes/verificar-inventario.sh` sem nenhuma `FALHA`. Se o projeto não tem inventário, esta e a anterior sobre inventário não se aplicam, e o `spec-analyze` reporta `N/A` na checagem 3.
11. **Verificadores com fixture:** `sh spec/_fontes/verificar-plano.sh` sem nenhuma falha (sem grafo, ele diz que não há o que validar), `sh spec/_fontes/verificar.test.sh` com zero falhas, e `sh spec/_fontes/verificar-documentacao.sh` verde onde houver documentação. Rodam antes do `spec-analyze`, que é o passo mais caro.
12. **Medidor e rodapé conferidos:** `python3 .claude/medir-consumo.test.py` e `python3 .claude/statusline.test.py`, com zero falhas. Medidor errado dá número plausível, e só a fixture mostra que a conta está certa; rodapé com faixa errada manda `/clear` na hora errada.
13. **Review no degrau de revisão:** `grep -H '^model:' spec/_fontes/review-frontmatter-*.txt .claude/agents/review.md .opencode/agents/review.md` mostra cada runtime com o modelo do degrau (leve no Claude, médio no OpenCode), igual à fonte, e nenhum `inherit`.
14. **Portão de entrega:** `sh spec/_fontes/verificar-entrega.test.sh` com zero falhas e `sh spec/_fontes/verificar-entrega.sh` fechando em `entrega verde`, sem nenhuma linha `instancia incompleta`. A régua prova o mecanismo, não a instância: só rodar o portão de verdade prova que as pastas, as extensões e os comandos preenchidos são os do projeto.
15. **Embutido caro negado:** `grep -c 'Agent(claude)' .claude/settings.json` devolve 1, junto de `Agent(Explore)`, `Agent(Plan)` e `Agent(general-purpose)`. O embutido herda o modelo da sessão, e sem o `deny` a tarefa cai nele sem erro nenhum: só a fatura mostra.

---

## Erros que já custaram caro

- **Assumir o stack em vez de olhar.** Herdar a restrição de banco do projeto anterior gera regra que ninguém entende e todo mundo ignora.
- **Escrever regra sem o porquê.** Sem a consequência concreta, vira burocracia e a primeira pessoa com pressa contorna.
- **Copiar em vez de apontar.** Toda cópia inline de regra deriva do original, e a cópia é sempre a que está desatualizada quando alguém a lê.
- **Encher `regras.md` de preferência de estilo.** Se tudo é inviolável, nada é.
- **Carregar no `CLAUDE.md` o que não muda decisão.** Ele entra em toda chamada de todo agente, e com as sessões curtas o preâmbulo virou a peça maior da conta. Tabela de travas e medição moram no `AMBIENTE-IA.md`.
- **Preencher lacuna com palpite silencioso.** Palpite é `ASM-xxx` declarada, ou é `Q-xxx` perguntada. Nunca texto afirmativo sem marca.
- **Deixar conteúdo de projeto vazar para o kit.** Aconteceu de verdade: um agente de review com o vocabulário de um projeto foi parar dentro do kit, violando a verificação que o próprio kit define.
