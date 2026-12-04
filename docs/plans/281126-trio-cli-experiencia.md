# Uma experiência profissional e coerente para instalar, atualizar e remover

> 28/11/2026 · kit `prumo` · status: concluído em 28/11/2026, as tarefas da seção 4 estão `[concluida]` e o `atualizar` corre no fio de prumo desde a v1.3.0 (CHANGELOG.md) · branch `feat/instalador-npx`

**Objetivo:** fechar a diferença visual entre os três verbos, levando o `atualizar` à mesma clareza do `instalar` e do `remover`, sem mudar o que cada comando escreve nem como se automatiza.

**Arquitetura:** `instalador/ui.py` continua sendo o sistema visual compartilhado: identidade do kit, paleta semântica, caixas, largura adaptável e fallback ASCII. O `instalar` já apresenta escolhas, resumo, execução e próximo passo; o `remover` já apresenta simulação, confirmação segura e backup. O `atualizar` passará a usar os mesmos elementos somente quando a saída for um terminal; em pipe/CI, a saída atual permanece intacta.

## 1. O que a pesquisa mostrou

| Referência | Padrão observado | Aplicação no prumo |
|---|---|---|
| [`@clack/prompts`](https://bomb.sh/docs/clack/packages/prompts/) e [captura visual de um fluxo Clack](https://cdn.hashnode.com/res/hashnode/image/upload/v1684180223342/6a189abb-802a-478a-852b-c1f6269cab61.png) | Trilho vertical, escolhas com setas, estado concluído resumido, instruções de teclado e mensagens de abertura/fechamento | Manter os seletores, a caixa de abertura e os estados já adotados no instalar/remover |
| [`create-next-app`](https://nextjs.org/docs/app/api-reference/cli/create-next-app) | Defaults recomendados claros, comando reproduzível por flags e exemplos de uso interativo e não interativo | Deixar explícita a próxima ação do atualizar e preservar as flags como porta de automação |
| [Command Line Interface Guidelines](https://clig.dev/) | Informação humana concisa, progresso e resultado explícitos, cor semântica, `NO_COLOR`, TTY e confirmação antes de operações destrutivas | Resumo final por estado; cores nunca são o único sinal; nenhuma mudança de arquivo no diagnóstico; confirmação destrutiva continua concentrada no remover |
| Planos [`271126-instalador-ux-remocao.md`](271126-instalador-ux-remocao.md) e [`271126-2-instalador-experiencia.md`](271126-2-instalador-experiencia.md) | Caixa com a identidade, perguntas por setas, simulação, barra e confirmação de remoção | Reutilizar o que já existe em vez de introduzir outra biblioteca ou duplicar o design |

### Direção visual proposta

- **Uma identidade:** `prumo` e versão no topo; projeto e versão instalada visíveis; mesma paleta azul/mauve/verde/âmbar/vermelho do restante do kit.
- **Hierarquia de leitura:** primeiro o estado geral, depois as contagens por categoria, depois os detalhes por arquivo e por fim o próximo passo.
- **Sem ruído:** conservar o diagnóstico por arquivo (incluindo as instruções de `--portada` e `--trocar`), mas enquadrá-lo com um resumo curto para a pessoa saber se está em dia ou se precisa agir.
- **Semântica preservada:** `atualizar` continua sendo diagnóstico por padrão e só escreve com `--aplicar`; não se acrescenta confirmação redundante. `remover` continua mostrando a simulação e exigindo confirmação com padrão não. `instalar` continua resumindo as escolhas antes de escrever.
- **Acessível e previsível:** cor desligável, caixas ASCII sem cor, linhas envoltas à largura do terminal e saída sem decoração em pipe/CI. Nenhuma dependência nova.

### Modelo de saída do atualizar em TTY

```text
╭─ prumo v1.6.0 ─────────────────────────────────────────────╮
│ Diagnóstico e atualização do ambiente de IA                  │
│ spec/ como fonte de verdade · skills e subagentes             │
│ travas de commit · custo e memória                            │
│ Claude Code + opencode · github.com/bsdesenv/prumo         │
│ MIT · titular do LICENSE                                      │
╰───────────────────────────────────────────────────────────────╯

╭─ Projeto ─────────────────────────────────────────────────────╮
│ /caminho/do/projeto                                           │
│ instalado: v1.5.1 · disponível: v1.6.0                        │
╰───────────────────────────────────────────────────────────────╯

Resumo
  ✓ 42 peças em dia · 3 atualizações seguras · 2 fora do escopo
  ! 1 arquivo editado precisa de revisão

Detalhes
  ✓ ok        spec/_fontes/regras.md
  ! defasada  .claude/agents/review.md
  ! editada   .claude/settings.json  (portar à mão; nada será sobrescrito)

╭─ Próximo passo ───────────────────────────────────────────────╮
│ Rode `prumo atualizar --aplicar` para trazer as mudanças   │
│ seguras. O arquivo editado continua preservado.               │
╰───────────────────────────────────────────────────────────────╯
```

Os nomes e números acima ilustram a hierarquia, não são dados fixos. A versão, os caminhos e as contagens vêm do diagnóstico real.

## 2. Escopo e arquivos

| Arquivo | Responsabilidade |
|---|---|
| `instalador/ui.py` | Separar presença de terminal da decisão de colorir, para manter largura real e apresentação ASCII quando `NO_COLOR` ou `TERM=dumb` estiverem ativos |
| `ui.test.py` | Provar detecção de terminal e largura sem cor |
| `atualizar.py` | Apresentar abertura, contexto do projeto e resumo final em TTY, sem mudar o diagnóstico ou a aplicação |
| `atualizar.test.py` | Provar o fluxo visual em PTY e a ausência de alterações na saída sem TTY |
| `migracao.test.sh` | Sobrepor a versão nova de `instalador/ui.py` ao clone temporário que empacota o atualizar, mantendo o teste ponta a ponta alinhado ao contrato visual |
| `README.md` | Descrever a leitura resumida do atualizar sem alterar comandos ou requisitos |
| `CHANGELOG.md` | Registrar a consistência visual dos três verbos em “Não lançado” |
| `docs/plans/README.md` | Indexar este plano e seu estado |

## 3. Critérios de aceite

### AC-301 — Os três verbos compartilham a identidade visual

- `instalar` e `remover` conservam a abertura e conclusão atuais, com a paleta e as caixas de `instalador/ui.py`.
- `atualizar` em terminal mostra identidade/versão, projeto e versão instalada, resumo por categoria, detalhes por peça e próxima ação coerente com os estados.
- Diagnóstico sem pendências termina com indicação clara de que não há pendências para os agentes detectados.
- Aplicação mantém a semântica atual: apenas `--aplicar` escreve; arquivos editados e forks não são sobrescritos.

### AC-302 — Saída confiável em qualquer terminal

- Saída sem TTY permanece sem ANSI e sem caixas; o cabeçalho, os estados e o código de saída atuais continuam iguais.
- `NO_COLOR` e `TERM=dumb` removem cor; num TTY ainda há layout ASCII legível e a largura usa o tamanho real do terminal.
- Estados continuam identificados por texto e símbolo, não só por cor.
- O conteúdo da caixa e os caminhos longos respeitam a largura disponível.

### AC-303 — Sem regressão funcional

- `python3 atualizar.test.py`, `python3 ui.test.py` e `sh testar.sh` passam.
- `python3 verificar-links.py docs/plans/281126-trio-cli-experiencia.md README.md CHANGELOG.md` passa.
- `git diff --check` passa; as alterações locais já existentes em `instalador/terminal.py`, `instalar.test.py` e `terminal.test.py` permanecem preservadas.

## 4. Execução

### T-301 — Terminal e cor como capacidades independentes [concluída]

**Arquivos:** `instalador/ui.py`, `ui.test.py`

- [x] Adicionar `em_terminal(saida)` baseado em `isatty`, sem considerar `NO_COLOR` ou `TERM=dumb`.
- [x] Fazer `largura()` consultar a presença do terminal, mantendo as regras atuais de cor e bordas ASCII.
- [x] Cobrir terminal sem cor e dimensões reais nos testes existentes.

**Verificar:** `python3 ui.test.py` — a detecção de cor segue igual; a largura respeita o TTY mesmo com `NO_COLOR` ou `TERM=dumb`.

### T-302 — Atualização com a mesma hierarquia do instalador [concluída]

**Arquivos:** `atualizar.py`, `atualizar.test.py`, `migracao.test.sh`

- [x] Em TTY, trocar a linha de título isolada pela abertura `ui.abertura()` e enquadrar projeto, versão instalada e versão disponível.
- [x] Agrupar as contagens em “em dia”, “mudanças disponíveis”, “revisão manual” e “fora do escopo”, sem remover o detalhe atual por arquivo.
- [x] Fechar com “Diagnóstico concluído”, “Revisão necessária” ou “Atualização concluída”, recomendando `--aplicar` somente quando houver mudanças disponíveis e explicando que editadas ficam intactas.
- [x] Executar a apresentação sem alterar a ordem de aplicação, as escritas no `kit.json`, o merge, as mensagens de revisão ou os códigos de saída.
- [x] Acrescentar provas PTY para título, contexto, resumo, próxima ação e estados; manter prova de saída sem TTY e provar a versão ASCII com `NO_COLOR`.
- [x] Atualizar o clone temporário do teste de migração para incluir `instalador/ui.py` junto ao `atualizar.py`.

**Verificar:** `python3 atualizar.test.py` — TTY mostra a nova hierarquia; pipe mantém o cabeçalho e o diagnóstico atuais sem ANSI.

### T-303 — Documentação da experiência [concluída]

**Arquivos:** `README.md`, `CHANGELOG.md`, `docs/plans/README.md`

- [x] Atualizar a entrada do `atualizar` no README para explicar diagnóstico, resumo e aplicação explícita.
- [x] Registrar no CHANGELOG a identidade consistente e a saída amigável em TTY, preservando o contrato sem TTY.
- [x] Indexar este plano com a data de 28/11/2026 e estado concluído após o gate final.

**Verificar:** `python3 verificar-links.py docs/plans/281126-trio-cli-experiencia.md README.md CHANGELOG.md` — links locais resolvidos e exemplos continuam com versão fixa.

### T-304 — Gate integrado e revisão [concluída]

**Arquivos:** todos os arquivos acima

- [x] Executar `python3 ui.test.py`, `python3 atualizar.test.py` e `sh testar.sh`.
- [x] Executar `git diff --check` e revisar o diff para confirmar que os três arquivos locais previamente modificados não foram sobrescritos.
- [x] Marcar as tarefas concluídas e o plano como concluído; não publicar, fazer push ou merge.

**Verificar:** todos os comandos terminam com código 0; `git status --short` contém apenas as alterações intencionais deste plano e as alterações locais preexistentes.

## Fontes consultadas

- `@clack/prompts`, documentação e padrões visuais: https://bomb.sh/docs/clack/packages/prompts/
- Captura de exemplo de fluxo Clack (referência visual): https://cdn.hashnode.com/res/hashnode/image/upload/v1684180223342/6a189abb-802a-478a-852b-c1f6269cab61.png
- `create-next-app`, exemplos e interface interativa: https://nextjs.org/docs/app/api-reference/cli/create-next-app
- Command Line Interface Guidelines: https://clig.dev/
- A experiência atual do prumo, implementada pelos planos de 27/11/2026: `271126-instalador-ux-remocao.md` e `271126-2-instalador-experiencia.md`.
