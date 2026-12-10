# Convenções: como se escreve código aqui

> COMO codar. O que é proibido está em `regras.md`; o que o sistema é está em `produto.md`.
> Ao criar arquivo novo, procurar o equivalente que já existe e usar como template.

---

## Reuso antes de criar

<Existe uma camada de utilitários compartilhados? Listar os métodos disponíveis, front e back, para que ninguém reescreva.>

**Nunca duplicar:** <criptografia, paginação, validação, mensagem, formatação de data, checagem de permissão, busca de usuário, ou o que valer aqui.>

**Templates de referência:** <um arquivo exemplar por camada: tabela, controller, model, store, página.>

---

## Frontend

<Escolher a seção que corresponde ao stack e apagar as outras.>

### Se for SPA com framework de componentes

Linter e formatação, estilo de API do framework (o que é obrigatório e o que é proibido), gerência de estado, tratamento de erro, convenção de nome de componente, onde ficam os estilos.

**Regra do framework primeiro:** resolver com prop, componente ou helper nativo antes de escrever CSS ou JS custom. Antes de escrever custom, confirmar na doc oficial que não existe recurso nativo, e comentar no código o porquê.

### Se for template server-side mais JS progressivo

Onde ficam as views, como o JS é carregado, o que pode e o que não pode ser inline, convenção de nome de arquivo e de bloco, e como componentes são reaproveitados.

---

## Backend

Estrutura de controller, validação de formato contra validação de negócio, formato de resposta, autenticação, configuração explícita de model, e o que **não** usar.

Formatação: <aspas, indentação, posição de chave, idioma dos nomes de método, caixa das variáveis.>

---

## Comentários

Idioma, tamanho e o que merece comentário: a regra de negócio e a decisão não óbvia, nunca o óbvio.

Um comentário descreve o estado do código quando foi escrito, não é garantia atual. Antes de usar uma premissa vinda de comentário para decidir um gate, conferir no código.

**Sete critérios, verificados por `sh spec/_fontes/verificar-comentarios.sh`.** Nasceram de uma auditoria que achou uma classe com 238 linhas de docblock em 657, uma delas num bloco de 54 com títulos `##` e tabela markdown:

| Sai | Fica |
|---|---|
| Docblock de classe acima de **8 linhas de prosa** (anotação de tipo não conta) | O porquê da classe existir, e o ponteiro para o capítulo de `docs/dev/` |
| Título `##`, tabela markdown, lista de seções | Prosa corrida, curta |
| Histórico: *"até tal data era assim"*, *"o de antes era 25×"* | O porquê do código de **agora**. A jornada é do `git log` |
| Id de tarefa ou de lacuna no comentário | Nada — o id sobrevive ao arquivo, o plano se acha por busca |
| Comentário vazio como separador | Nada |
| Comentário de linha acima de 3 linhas | A frase que explica a linha abaixo |
| Docblock que repete a assinatura | Nada — o tipo já está lá |

**O texto longo não se apaga: move.** Vai para o capítulo de `docs/dev/` que declara `cobre:` daquele arquivo, onde `verificar-documentacao.sh` sabe dizer quando envelheceu — coisa que um comentário nunca faz.

A regra é **transversal**: arquivo que uma tarefa abre sai higienizado, e nenhum arquivo é aberto só para isso.

**Régua nova nasce com fixture nos dois sentidos.** É a regra da trava com teste aplicada aos verificadores estáticos, e o motivo está medido: os dois primeiros nasceram sem fixture e precisaram de **quatro** correções no mesmo dia, todas achadas rodando contra código de produção. Nenhuma chegou a produção, e as quatro custaram uma rodada de investigação cada. `sh spec/_fontes/verificar.test.sh` roda as fixtures de `spec/_fontes/fixtures/`, nomeadas `reprova-*` e `passa-*`.

Os dois sentidos importam igualmente: régua que só testa o que pega vira alarme falso e é desligada; régua que só testa o que ignora deixa de pegar e vira decoração.

**Código morto:** nunca apagar direto, e só comentar mediante autorização explícita. Autorizado, comentar o bloco inteiro com um marcador padronizado, e aplicar em toda a cadeia (método, rota e call site juntos), nunca só um lado.

---

## Antes de adicionar checagem defensiva

Antes de gatear um método ou desabilitar um controle, confirmar que o caminho tem consumidor real e que a checagem pode de fato falhar dado o modelo de dados. Sem consumidor e sem caminho de dado que dispare a negação, documentar a garantia em vez de duplicá-la.

---

## Reescrever algo que já está em produção

Construir o novo em paralelo, sem tocar no atual. Só quando estiver bom, repontar o caminho de entrada e aposentar o antigo numa fase de limpeza. Rollback é não repontar.

---

## Verificação depois de mexer

**Rodar só a camada que o diff tocou.** Diff de front roda o lint do front e para aí; diff de backend roda o do backend, mais a suíte quando o critério abaixo se aplicar. Disparar a suíte inteira por uma mudança de front é custo que não compra nada: nenhum teste do backend muda de resultado por causa de um template.

Esta linha não é otimização de estilo. Num projeto real ela custou dois terços do gasto de um commit de 18 linhas, porque a suíte completa entrava como verificação obrigatória em diff só de front.

| Camada | Comando obrigatório |
|---|---|
| Frontend | |
| Backend | |
| Fim de toda tarefa | `sh spec/_fontes/verificar-entrega.sh`: num comando, o lint do front nos arquivos alterados e novos, o formatador do back, o inventário e a documentação, imprimindo só o que falhar. Não roda a suíte de teste nem os verificadores de comentário e de template |

Ao debugar bug reportado, checar o console do navegador **primeiro**, antes de assumir causa.

---

## Documentação: o que muda junto com o código

Apagar esta seção se o projeto não tiver documentação fora da `spec/`. Tendo, ela é a dona do critério.

Além da `spec/`, o projeto costuma ter duas documentações, e nenhuma é opcional:

| Pasta | Para quem | Onde aparece |
|---|---|---|
| `docs/dev/` | quem desenvolve, chegando agora | só no repositório |
| `docs/uso/` | quem usa o sistema | **em tela**, na ajuda do produto |

A `spec/` diz o que o sistema é e o que é proibido; a `docs/dev/` **explica** o que a spec determina; a `docs/uso/` ensina a fazer. Em divergência, o código e a spec vencem as duas.

### O gatilho: que mudança obriga qual doc

| Mudou no diff | Obriga, no mesmo commit |
|---|---|
| Tela nova, ou rótulo de botão, campo ou aba | a página de `docs/uso/` que ensina aquela tarefa |
| Item de menu com rota | pelo menos uma página de ajuda que cubra o item |
| Entidade, serviço, middleware ou regra de autorização nova | o capítulo de `docs/dev/` que ensina aquele padrão |
| Tabela ou model criado ou removido | os números que a doc de dev declara |
| Feature marcada `status: implementada` em `spec/features/` | as duas docs, antes de marcar |

### `cobre:` — como a doc sabe que envelheceu

Cada arquivo de documentação declara os caminhos de código que documenta. Na ajuda, é campo do frontmatter; no capítulo de dev, é comentário HTML na primeira linha, que não renderiza:

```text
cobre: <caminho>/**, <caminho>/<arquivo>
<!-- cobre: <caminho>/**, <caminho>/<arquivo> -->
```

`spec/_fontes/verificar-documentacao.sh` compara a data do último commit em `cobre:` com a data da doc — `atualizado:` na ajuda, data do último commit do arquivo em `docs/dev/`. Código mais novo que a doc que o cobre é falha, e a checagem 10 do `spec-analyze` a reporta.

**`cobre:` estreito.** Declarar a pasta inteira do módulo faz a página vencer a cada ajuste de CSS; o que se declara é a tela e os arquivos que aquela página de fato ensina.

**A saída com motivo, `Doc-OK`.** Mudança que não torna o capítulo falso (tirar um comentário, apagar função que ele não cita) venceria a doc do mesmo jeito; tocar o capítulo só para carimbar a data vira ruído. Como o `Spec-OK` do commit: antes do commit, `DOC_OK="<motivo>"` no ambiente tira o diff em curso da régua; depois, a linha `Doc-OK: <motivo>` na mensagem tira os commits que a trazem. Motivo com menos de 10 caracteres não vale, e a data do próprio capítulo nunca ignora o trailer.

### Regras de escrita

- **Em `docs/dev/`, citar caminho e símbolo, nunca linha**: `<Classe>::<metodo>()`, não `<arquivo>:66`. O estilo `caminho:linha` vale para plano e conversa, que são do dia; a doc de dev fica anos, e o número derrapa no primeiro `Edit` acima dele — num projeto real, duas de dezoito citações já apontavam para linha em branco duas semanas depois.
- **Número em prosa só existe na forma que `verificar-documentacao.sh` lê**, e só nos arquivos que ela varre — `docs/dev/`, `spec/*.md` e `CLAUDE.md`: `<N> <rótulo>` para cada `conferir_numero` (ex.: `<N> models`, `<N> endpoints`); em `spec/estado.md`, `<N> lacunas abertas` e `<N> já fechadas`; em `spec/produto.md`, a poda como `` `<tabela>` saíram em <data> ``. A forma é o contrato. Contagem parcial se escreve sem o rótulo ("quatro rotas do portal"), senão a régua a lê como total errado. Número datado é história e fica; contagem atual que nenhum comando reproduz sem ambiguidade fica de fora.
- **Página de ajuda: uma tarefa, escrita com a tela aberta**, rótulo exato em negrito — o verificador confronta cada rótulo citado como botão, campo ou aba com o código. A lista de seções válidas é a que o código da navegação declara, não uma cópia.
- **Nada disso bloqueia commit.** O `commit-msg` cobra a `spec/`; doc exigida a cada ajuste de CSS vira escape no dedo. Quem cobra é a checagem 10 do `spec-analyze`, e a dívida aparece por escrito antes de fechar a feature.

---

## Quando a tarefa exige teste

Apagar esta seção se o projeto não tiver suíte. Tendo, ela é a dona do critério, e os outros lugares apontam para cá.

Critério que funciona sem virar cerimônia, porque é objetivo e estreito:

- **(a)** a tarefa cria ou altera função que decide a partir dos argumentos, sem tocar banco, rede ou sessão; ou
- **(b)** a tarefa escreve ou altera consulta ao banco, **se** o projeto tiver restrição de dialeto ou de versão. É onde a regra é violada em silêncio: o agente escreve a sintaxe moderna que aprendeu, e ela só falha em produção.

Tarefa de tela, ou CRUD que repete template existente, não exige.

**Contra qual banco a suíte roda** é a decisão que define o valor de (b). Rodar contra um banco da mesma versão da produção transforma a regra de dialeto em verificação por máquina. Rodar contra sqlite em memória é mais rápido e independente, mas nunca pega dialeto.

Se a suíte apontar para um banco de desenvolvimento **compartilhado ou com dado real**, três regras não são negociáveis, e vêm das regras de dado sensível e de remoção em `regras.md`:

1. **Afirmar só sobre dado que o próprio teste criou** com faker. Nunca sobre linha preexistente, que é de uma pessoa real e muda quando outro dev mexe.
2. **Nunca contagem absoluta de tabela.** `count() === 234` quebra no primeiro cadastro alheio.
3. **Isolamento é transação com rollback**, nunca limpeza. Nada de `RefreshDatabase` nem equivalente que recrie schema. Vale uma guarda no `TestCase` que derrube o teste ao ver comando de remoção: instrução não é garantia.

Para validar sintaxe sem trazer dado, Oracle tem `EXPLAIN PLAN FOR`, que parseia a consulta inteira e devolve zero linha. Procurar o equivalente do banco do projeto antes de resolver lendo linha.

---

## Commit e release

Só se o projeto versiona pelo commit (passo 6 do `COMO-REPLICAR.md`). Se não versiona, apagar a
seção: a checagem 7D do `spec-analyze` é quem mantém a pendência à vista.

Todo commit segue **Conventional Commits 1.0.0**, cobrado pelo hook `commit-msg` (commitlint com
`@commitlint/config-conventional`, sem regra própria). O tipo decide a versão (SemVer), e o SemVer
exige declarar a API pública — que é o que o `!` protege:

| Bump | Cabeçalho | Quando |
|---|---|---|
| MAJOR | `feat!:` / `fix!:` ou rodapé `BREAKING CHANGE:` | <o que quebra quem está fora: contrato de API, link já enviado, fluxo removido, migração com ação manual no deploy> |
| MINOR | `feat` | Capacidade nova visível |
| PATCH | `fix`, `perf`, e os demais tipos quando forem o maior do lote | Correção, desempenho, ajuste, refactor, doc, teste |

A versão vive em `<arquivo da versão, ou só na tag>`. Todo deploy é release:

```bash
<comando de release> -- --dry-run   # a versão que o histórico pede, sem tocar em nada
<comando de release>                # sobe, escreve o changelog, commita e cria a tag vX.Y.Z
git push --follow-tags origin <branch de trabalho>
```

Com `git config push.followTags true`, feito uma vez por clone, todo `git push` leva a tag, inclusive
o do botão do editor.

**Ninguém precisa lembrar do release.** No push da `<branch de trabalho>` com o topo sem tag e
commit desde a última, o `pre-push` calcula a versão pelo `--dry-run` e para o push uma vez, dizendo
qual sairia. Quem sobe decide: `<comando de release>` e sincroniza, ou sincroniza de novo e sobe sem
release. O aviso vale uma vez por commit, com a marca em `.git/release-avisada`, fora do
versionamento. No terminal, o hook pergunta `[s/N]` e, com `s`, faz a release e pede o push de novo;
com alteração não commitada, recusa a release, para o arquivo da versão não entrar no commit dela. No
mesmo push, roda os verificadores da documentação e avisa se divergem, sem barrar.

Depois, `<PR ou MR>` para `<branch de deploy>`. O check de release do CI fica vermelho se o commit
que chega lá não tem tag `v*`; o hook `pre-push` recusa o mesmo caso no push direto. Escape dos
hooks: `--no-verify`, o do próprio git. É o escape humano dos hooks: numa cópia do kit, o safety-net
(`safety-net.sh`) recusa ao agente o `--no-verify` em commit, push, merge e pull, e o comando não roda.

**Título pendente.** Enquanto a versão não sai, o `CHANGELOG.md` tem o título `## Não lançado` no topo, com as entradas desde a última tag. O título da versão (`## X.Y.Z`) só nasce no lançamento, nunca antes.

Duas linhas deste arquivo são lidas pelo `frentes.sh`. A `ci:` traz o comando do CI, que sai 0 em verde, 3 em pendente e qualquer outro código em vermelho, ou `-` quando o projeto não tem CI. A `integracao:` traz a branch em que as frentes se integram; sem a linha, vale a branch padrão do kit (`desenv`).

ci: <comando do CI, ou - quando o projeto não tem CI>

integracao: <branch de integração, ex.: desenv>

---

## Plano, parecer e destino de arquivo novo

Estilo de plano, os dois artefatos (`docs/plans/` contra `spec/features/`) e a tabela de onde vai
cada arquivo novo: **`spec/convencoes-processo.md`**, que é a dona do critério. Lido na fase de
plano, não na de código.
