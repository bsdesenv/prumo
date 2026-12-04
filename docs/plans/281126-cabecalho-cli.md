# Cabeçalho de produto para instalar, atualizar e remover

> 28/11/2026 · kit `prumo` · status: concluído em 28/11/2026, as tarefas da seção Execução estão `[concluida]` e o painel foi trocado pelo fio de prumo na v1.3.0 (CHANGELOG.md) · branch `feat/instalador-npx`

**Objetivo:** transformar a abertura simples dos três comandos num painel de produto moderno, mais informativo e reconhecível, mantendo uma versão legível sem cor e o fluxo atual de cada comando.

**Arquitetura:** redesenhar `ui.abertura()` em `instalador/ui.py`, já compartilhado pelo instalar, atualizar e remover. A caixa ganha divisórias entre seções, um bloco de marca/versão, uma descrição curta, o fluxo em execução, capacidades do kit, agentes suportados, repositório, licença e mantenedor; cores semânticas reforçam a hierarquia somente em TTY.

## Proposta visual

```text
╭─ ◆ PRUMO · v1.6.0 ─────────────────────────────────────────╮
│ AMBIENTE DE IA PARA AGENTES DE CÓDIGO                         │
│ Regras, contexto e proteção adaptados ao seu projeto.         │
├───────────────────────────────────────────────────────────────┤
│ OPERAÇÃO                                                      │
│ Instalação do ambiente de IA                                  │
│                                                               │
│ O QUE O KIT ENTREGA                                           │
│ spec/ como fonte de verdade · skills e subagentes             │
│ travas de commit · custo e memória · statusline               │
│ Atualização preserva adaptações; remoção gera backup           │
├───────────────────────────────────────────────────────────────┤
│ AGENTES SUPORTADOS                                            │
│ Claude Code + opencode                                       │
│                                                               │
│ github.com/bsdesenv/prumo                                  │
│ MIT · titular do LICENSE                                      │
╰───────────────────────────────────────────────────────────────╯
```

O texto da operação muda conforme o verbo. O painel é compartilhado, então as três aberturas ganham a mesma identidade e o mesmo nível de detalhe. O caminho e a versão instalada do projeto continuam nos cartões de contexto próprios de cada comando, sem duplicação.

## Decisões de UX

- **Marca e versão primeiro:** `◆ PRUMO` e a versão formam o elemento de reconhecimento visual.
- **Hierarquia por seções:** promessa do produto, operação atual, capacidades, agentes e procedência/licença.
- **Informação útil:** explica o que o kit organiza e quais agentes cobre, sem despejar detalhes técnicos ou repetir o caminho do projeto.
- **Cor com propósito:** borda e marca em azul, títulos de seção em acento; sem cor, a hierarquia continua por texto, divisórias e espaçamento.
- **Adapta-se ao terminal:** o conteúdo envolve na largura disponível; `NO_COLOR`, `TERM=dumb` e pipe continuam sem ANSI.
- **Sem mudança funcional:** nenhum fluxo, confirmação, gravação ou código de saída é alterado; nenhuma dependência nova.

## Arquivos

| Arquivo | Responsabilidade |
|---|---|
| `instalador/ui.py` | Permitir divisórias internas na caixa e montar/colorir a abertura estruturada |
| `ui.test.py` | Provar conteúdo, separadores, modo ASCII/TTY e largura do painel |
| `CHANGELOG.md` | Registrar o refinamento da abertura em “Não lançado” |
| `docs/plans/README.md` | Indexar este plano e seu estado |

## Critérios de aceite

### AC-401 — O painel apresenta o produto

- Mostra marca/versão, descrição, operação atual, capacidades do kit, agentes suportados, repositório, licença e mantenedor.
- O titular continua vindo do `LICENSE`; se não houver, usa `prumo`.
- A abertura compartilhada aparece em instalar, atualizar e remover, variando somente o rótulo da operação.

### AC-402 — A apresentação é legível e responsiva

- Seções são separadas visualmente e a cor reforça sem substituir texto.
- O layout colorido usa bordas e acentos Unicode; com `NO_COLOR`/`TERM=dumb` usa bordas ASCII.
- Nenhuma linha do painel ultrapassa a largura de layout definida por `ui.caixa()`.
- A saída capturada mantém as informações necessárias aos testes existentes do instalar e atualizar.

### AC-403 — Sem regressões

- `python3 ui.test.py`, `python3 instalar.test.py`, `python3 atualizar.test.py`, `python3 remover.test.py` e `sh testar.sh` passam.
- `python3 verificar-links.py docs/plans/281126-cabecalho-cli.md` e `git diff --check` passam.
- As alterações locais preexistentes permanecem intactas.

## Execução

### T-401 — Caixa com divisórias e abertura estruturada [concluída]

**Arquivos:** `instalador/ui.py`, `ui.test.py`

- [x] Permitir `None` como linha divisória em `ui.caixa()`, com `├─┤` em TTY e `+---+` em ASCII.
- [x] Reorganizar `ui.abertura()` nas seções do mockup, mantendo as frases que os testes legados já leem.
- [x] Dar acento à marca/bordas e aos títulos de seção sem alterar a largura visível.
- [x] Testar conteúdo completo, verbo variável, divisórias, quebra de linha e fallback sem ANSI.

**Verificar:** `python3 ui.test.py` — conteúdo e estrutura em TTY e ASCII, sem linha visível acima de 80 colunas no cenário capturado.

### T-402 — Registro e verificação [concluída]

**Arquivos:** `CHANGELOG.md`, `docs/plans/README.md`

- [x] Registrar o cabeçalho renovado no CHANGELOG.
- [x] Marcar o plano e o índice como concluídos após o gate.

**Verificar:** `python3 verificar-links.py docs/plans/281126-cabecalho-cli.md` — nenhum link local quebrado.

### T-403 — Gate integrado [concluído]

**Arquivos:** todos os arquivos acima

- [x] Rodar `python3 ui.test.py`, `python3 instalar.test.py`, `python3 atualizar.test.py`, `python3 remover.test.py` e `sh testar.sh`.
- [x] Revisar o diff, executar `git diff --check` e confirmar que alterações preexistentes foram preservadas.

**Verificar:** os testes e verificações terminam com código 0; nenhuma operação foi publicada ou enviada.
