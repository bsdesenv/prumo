# O kit é soberano, as perguntas voltam, e o roteiro funciona antes da publicação

> 30/11/2026 · kit `prumo` · status: concluído em 01/12/2026, na v1.0.0 (tag v1.0.0; CHANGELOG.md) · branch `desenv`
> Relacionado: [segunda revisão para o merge](301126-revisao-2-para-merge.md) (executada, na `main`).
> Pronto quando: as frentes estiverem feitas, com prova que falha sem a correção; `sh testar.sh` verde em Python 3.12 e 3.8; a atualização provada a partir da v1.5.1 e no caso real do dono; o CI verde na `desenv`.

**Origem:** o dono atualizou um projeto real e não conseguiu terminar. A saída trazia `fork`, "levar o diff para lá", `--trocar`, um grupo parado e um roteiro `npx prumo@1.6.0 problemas`, que dá 404 porque a versão ainda não foi publicada. As decisões abaixo são dele.

---

## 1. O kit é soberano no `atualizar`

**Regra.** O kit não propõe trabalho ao projeto. A atualização avisa o que vai trocar, e a pessoa aceita ou fica de fora. Sai tudo o que hoje manda portar à mão ou levar o diff ao prumo.

| Situação | Antes | Agora |
|---|---|---|
| Peça do kit igual a uma versão antiga | `defasada`, troca sozinha | igual |
| Peça do kit editada no projeto, core ou não | `editada`, `adaptada`, `merge`, `fork` e conflito; porta-se à mão, `--portada` registra, e o merge de três vias acompanha | `editada`. No terminal, a pergunta sai **por peça**: trocar pela do kit ou manter a minha. Sem terminal, mantém e avisa. `--aceitar` troca todas, e `--trocar CAMINHO` troca uma |
| Arquivo numa pasta do kit que o kit não tem mais | `sobra`, sai à mão | `sobra`, com a mesma pergunta: apagar ou manter |
| `pre-commit` com listas do projeto | só migra se o resto for igual a uma versão do kit | as listas vão sempre ao `kit.json` antes de a cópia trocar, também com o resto editado; o aviso diz o que vai |
| Peça mantida | o grupo inteiro fica parado | igual, e o aviso diz que o grupo espera junto |

**Antes de trocar**, o `tgz` com as cópias que saem vai a `~/backups-ia`, e o caminho dele sai na tela antes de escrever.

**Saem do kit:** os estados `adaptada`, `merge` e `fork`, o merge de três vias, o `--portada` e o registro `adaptadas` do `kit.json`. O registro antigo é ignorado e sai no `--aplicar`. O `remover` continua lendo o registro antigo, só para reconhecer o que o kit gravou.

**Roteiros:** `editada` diz "aceite ou mantenha". Saem `editada-core`, `fork`, `merge`, `conflito`, `sem-base` e `portada-trocar`.

**Provas** (`tests/atualizar.test.py`, `tests/migracao.test.sh`):

- a pergunta por peça, num pty;
- sem terminal, mantém e avisa;
- `--aceitar` e `--trocar` trocam;
- o backup sai antes de trocar;
- as listas do `pre-commit` editado vão ao `kit.json`;
- o registro antigo de `adaptadas` não muda nada.

---

## 2. As perguntas voltam

**Regra.** Errar uma resposta não obriga a cancelar.

- **No seletor:** `←` ou Backspace volta à pergunta anterior, com a resposta já dada como padrão. Esc e Ctrl-C continuam cancelando. O rodapé mostra `← voltar` quando há para onde voltar.
- **Entre os lotes:** a volta passa da primeira pergunta do segundo lote para a de agentes.
- **Na confirmação final:** "Seguir com a instalação?" ganha uma terceira saída, "voltar e corrigir". Ela refaz as perguntas com as respostas dadas como padrão, e o que veio por flag continua fixo.

**Provas** (`tests/terminal.test.py`, `tests/instalar-perguntas.test.py`, `tests/instalar.test.py`, num pty):

- voltar uma pergunta e trocar a resposta;
- voltar do segundo lote para o de agentes;
- voltar da confirmação e seguir com a resposta corrigida.

---

## 3. O roteiro funciona antes da publicação

**Problema.** Toda dica de roteiro é `npx prumo@<versão> problemas <id>`, também quando o kit roda de um clone. Antes de a versão ir ao npm, isso dá 404.

**Regra.** Rodando de um clone, a dica é `python3 <kit>/problemas.py <id>`. O `PROBLEMAS.md` e os roteiros do pacote continuam com o `npx`.

**Prova** (`tests/problemas.test.py`): a dica no clone e no pacote.

---

## 4. As perguntas falam a língua de quem não conhece o kit (pedido do dono na execução)

**Regra.** As perguntas são diretas, simples e entendíveis por quem nunca ouviu falar da spec. Elas dizem o efeito da escolha, não o nome interno.

| Antes | Agora |
|---|---|
| Quais agentes este projeto usa? | Quais assistentes de IA você usa neste projeto? |
| Quais módulos opcionais ligar? | Quais extras ligar? |
| Qual modelo é o leve no Claude Code? | Modelo para tarefas simples no Claude Code? |
| Versionar spec/ e docs/ no git? | Guardar a spec/ e a docs/ no git do projeto? |
| Como ignorar o material de IA no git? | Deixar a configuração da IA fora do git? |
| Ativar a trava do commit? | Barrar commit de arquivo que não deve ir ao git? |

Cada opção de escolha mostra o efeito ao lado, também no modo linha, e "deixar pendente" virou "decidir depois".

## 5. A frase do agente quando a troca deixa lacuna (pedido do dono na execução)

**Regra.** Se o `atualizar` escreve uma peça que tem lacuna para a IA preencher, o fim mostra a frase para colar no agente.

Hoje nenhuma peça do manifesto tem lacuna: lacuna só existe nas instâncias, que o `atualizar` não toca. Por isso o mecanismo vale pelo campo `lacunas` do manifesto, com prova numa peça falsa. Ele entra em ação no dia em que uma peça com lacuna passar pelo `atualizar`, como no B5 do plano de ajustes, que propaga o corpo dos agentes.

---

## 6. Histórico de execução

| Data | O que mudou | Prova |
|---|---|---|
| 30/11/2026 | Plano criado com as decisões do dono: kit soberano, escolha por peça, sem terminal mantém e avisa, e voltar nas perguntas | — |
| 30/11/2026 | Frente 3: no clone, o roteiro manda rodar o `python3` do kit | `c8afe24`; a dica no clone e no pacote |
| 30/11/2026 | Frente 2: voltar nas perguntas e "voltar e corrigir" na confirmação | `a097fba`; `←`, Backspace e `<` no modo linha; num pty, `←` dos módulos volta aos agentes, e a confirmação recomeça as perguntas sem escrever |
| 30/11/2026 | Seção 4: as perguntas em linguagem de quem chega | `ae5a273` |
| 30/11/2026 | Frente 1: o kit soberano no `atualizar`, com a frase da lacuna (seção 5) | `689607e` e `989f416`; os cenários novos no `atualizar.test.py` e a migração da v1.5.1 pelo tarball |
| 30/11/2026 | Achado no caso real do dono: a cópia do `pre-commit` dele liberava uma pasta inteira (uma skill do projeto dentro de `.claude/`) com exceção terminada em `/`, e o hook do kit só aceitava caminho exato. A melhoria foi para o kit, e trocar a cópia deixou de barrar a skill | `80b8e93`; numa cópia do projeto, num pty, a troca aceita leva as listas ao `kit.json`, a skill liberada passa e o caminho que o projeto barrava continua barrado |
| 30/11/2026 | Fora do terminal, as linhas do `atualizar` saem sem quebra, como o contrato da função dizia | `689607e` |
| 01/12/2026 | Plano fechado: as cinco frentes feitas, a suíte com 47 de 47 em Python 3.12 e 3.8, e o CI verde na `desenv` | `48987c5`; CI nas duas rodadas |
