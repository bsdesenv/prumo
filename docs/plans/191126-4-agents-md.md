# Plano 4: AGENTS.md como arquivo de instrução

> 19/11/2026 · kit `prumo` · status: proposto em 04/12/2026, o kit segue com o `AGENTS.md` como link do `CLAUDE.md` (`pecas/spec/templates/ambiente-ia.md:102`)
> Plano 4 de 5 do [programa](191126-programa-kit-compartilhavel.md). Pronto quando: projeto novo nasce
> com o conteúdo no `AGENTS.md` e o `CLAUDE.md` com o import e só o que é do Claude Code; projeto
> atualizado é convertido sem perder nada; e a avaliação não mostra regressão. Versão: v1.6.0.

## 1. Onde está hoje

- O `CLAUDE.md` tem o conteúdo, e o `AGENTS.md` é um link para ele (`COMO-REPLICAR.md:461-473`).
- O kit cita o `CLAUDE.md` como arquivo de instrução em 26 arquivos, 116 vezes: roteiros, templates,
  os agentes dos dois runtimes, as skills `spec-analyze` e `consumo`, o `backup.sh`, o
  `verificar-documentacao.sh:157`, a mensagem do `aviso-lote.py`, o `pre-commit` e o projeto da
  avaliação (`avaliacao/sintetico/montar.sh:70` cria o link).
- A Operação barata vai inteira para o `CLAUDE.md`, inclusive o que só vale no Claude Code: o rodapé,
  o `/clear` pela conta do cache e os quatro agentes embutidos negados
  (`spec/templates/operacao-barata.md:24` e `:40`, entre outros).
- Fatos conferidos na fonte em 19/11/2026:
  - o Claude Code lê o `AGENTS.md` desde a v2.1.277, mas só como reserva: não lê quando há
    `CLAUDE.md`, `.claude/CLAUDE.md` ou `CLAUDE.local.md` na pasta ou acima;
  - o import `@AGENTS.md` num `CLAUDE.md` não depende dessa reserva e é o que a Anthropic recomenda
    no Windows; o Edit e o Write do Claude não gravam através de link;
  - o OpenCode lê o `AGENTS.md` e só usa o `CLAUDE.md` na pasta sem `AGENTS.md`; o Codex lê o
    `AGENTS.md`.

## 2. Decisões

1. **O `AGENTS.md` tem o conteúdo comum:** ponteiros para a `spec/`, a parte da Operação barata que
   vale em qualquer runtime, stack e comandos, checklist, skills, agentes e MCPs, as travas que mudam
   decisão e o estilo de saída.
2. **O `CLAUDE.md` começa com `@AGENTS.md` e, depois, traz só o que depende de recurso, nome ou preço
   do Claude Code.** O critério fica escrito no template, para a regra nova saber onde ir, e decide
   frase a frase: "uma tarefa, uma sessão" é comum; o `/clear`, as faixas do rodapé e o custo da pausa
   no cache são do Claude.
3. **A soma dos dois não passa do tamanho do `CLAUDE.md` de hoje,** porque o arquivo de instrução
   entra em toda chamada.
4. **O `atualizar.py` converte, com backup antes:**

   | Estado do projeto | O que faz |
   |---|---|
   | `AGENTS.md` é link para o `CLAUDE.md` | O conteúdo vai para o `AGENTS.md`, e o `CLAUDE.md` nasce com `@AGENTS.md` |
   | Só o `CLAUDE.md` existe | O mesmo |
   | `CLAUDE.md` é link para o `AGENTS.md` | O link vira arquivo com `@AGENTS.md` |
   | `CLAUDE.md` começa com `@AGENTS.md` | Nada: já está no formato novo |
   | Os dois são arquivos, diferentes, sem o import | Não toca; lista o conflito, sem segurar a versão |
   | Nenhum dos dois | Nada |

   A separação do que é do Claude, nos projetos existentes, é edição de instância: o `ATUALIZAR` manda
   mover, com o critério do template. Projeto que versiona esses arquivos vê a conversão no
   `git status`, e o `atualizar.py` diz que há commit a fazer.
5. **Avaliação antes e depois** (decisão 9 do programa). A rodada "antes" acontece na versão vigente,
   antes de qualquer mudança deste plano.

## 3. Entregas

| # | Entrega | Prova |
|---|---|---|
| 1 | Rodada "antes": `python3 avaliacao/avaliar.py estimar --runtime claude,opencode`, custo aprovado pelo usuário, e `rodar --rotulo antes-agents-md` | O resultado gravado, de uma rodada feita antes de qualquer mudança deste plano |
| 2 | Template: o Passo 8 do `COMO-REPLICAR` escreve os dois arquivos, com o critério; a Operação barata se divide em parte comum e parte do Claude | A soma dos dois cabe no tamanho do `CLAUDE.md` de hoje; leitura frase a frase pelo critério |
| 3 | As 116 referências: cada uma diz qual arquivo (o conteúdo é o `AGENTS.md`; no Claude, ele chega pelo import) | Nenhum `CLAUDE.md` citado como dono do conteúdo; `sh testar.sh` verde |
| 4 | Conversão no `atualizar.py` e o item do `ATUALIZAR` | `atualizar.test.py`: os seis estados, a segunda rodada sem mudança, o backup criado e o conflito listado sem tocar |
| 5 | Avaliação sintética no formato novo | O `montar.sh` cria os dois arquivos, sem link; `avaliar.test.py` verde |
| 6 | Prova de carga | Numa pasta descartável, com um marcador só no `AGENTS.md`: o Claude Code responde o marcador, também com um `CLAUDE.local.md` presente (o import não depende da reserva); o OpenCode responde o marcador |
| 7 | Rodada "depois" e comparação | `rodar --rotulo depois-agents-md` e `comparar`: nenhuma piora em acerto nem em custo além da variação entre as repetições da mesma rodada |
| 8 | Versão v1.6.0, com a conversão em destaque no CHANGELOG e os commits de doc do plano 3 | `sh testar.sh` e CI verdes |
| 9 | Prova de instalação e de atualização | Instalação numa cópia descartável de um projeto Laravel + Quasar: nasce com os dois arquivos. Atualização de um projeto existente: convertido, harnesses verdes, portão do passo 6 verde |

### Como cada mudança chega ao projeto

| Mudança | Instalação (projeto sem spec) | Atualização |
|---|---|---|
| `AGENTS.md` com o conteúdo e `CLAUDE.md` com o import | O Passo 8 escreve os dois, pelo critério do template | O `atualizar.py` converte (os seis estados da decisão 4), e o `ATUALIZAR` orienta mover para o `CLAUDE.md` o que é do Claude |
| Referências nos agentes e nas skills | Os templates novos já citam o arquivo certo | As cópias diretas (as skills `spec` e `consumo`) vêm pelo `atualizar.py`; os agentes e a `spec-analyze` são instância, e o `ATUALIZAR` porta a linha "Fonte de verdade" |
| `backup.sh` e `verificar-documentacao.sh` | Templates novos, copiados no Passo 6 | São instância: o `ATUALIZAR` porta a mudança, sem tocar no que o projeto preencheu |

A porta de entrada chega no plano 5, que já parte deste formato.

## 4. Ordem

A entrega 1 antes de tudo, na versão vigente. Depois 2 e 3; 4 e 5 juntas; a 6; a 7, que fecha a
avaliação; a versão (8) e a prova (9).

## 5. Fora do escopo

`.gemini/settings.json`, `.agents/` e as variantes `AGENTS.local.md` e `AGENTS.override.md`: o kit
não instala (decisão 7 do programa).

## 6. Riscos

- **Regra parar no arquivo errado.** O que é do Claude no `AGENTS.md` vira ruído para quem usa outro
  modelo; o que é comum no `CLAUDE.md` some no OpenCode. O critério escrito e a avaliação nos dois
  runtimes pegam isso.
- **Projeto com `AGENTS.md` editado à mão.** É o estado de conflito: não se toca, e o `ATUALIZAR`
  orienta.
- **Custo da avaliação.** Duas rodadas nos dois runtimes; o `estimar` diz quanto antes, e o usuário
  aprova.

## 7. Rollback

- Kit: `git revert` dos commits.
- Projetos: o backup do `atualizar.py`, ou trocar os dois arquivos de volta.

## 8. Remoção definitiva

A conversão do formato antigo no `atualizar.py` sai quando nenhum projeto ativo o tiver, com nota no
CHANGELOG da versão que a remover.

## Fontes

- Claude Code: https://code.claude.com/docs/en/memory e o CHANGELOG
  (https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md), versões 2.1.277 e 2.1.281.
- opencode: https://opencode.ai/docs/rules/
- Codex: https://learn.chatgpt.com/docs/agent-configuration/agents-md
