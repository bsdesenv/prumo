---
name: spec-analyze
description: "Auditoria de consistência da pasta spec/ contra o código real e contra ela mesma. Usar antes de fechar uma feature, ao voltar a um projeto parado, ou quando desconfiar que a spec envelheceu. Não usar em tarefa comum: é auditoria, não etapa do pipeline."
---

# Auditoria de consistência

O `/analyze` do spec-driven development. Confere se a `spec/` continua verdadeira contra duas coisas: **o código que existe** e **ela mesma**.

O `commit-msg` confere se o doc certo da `spec/` acompanhou o commit e pega esquecimento grosseiro. Isto compara conteúdo e pega o que passa por baixo dele: uma tabela que lista 8 do que o disco tem 14, um link para arquivo que mudou de nome, uma pergunta em aberto que já foi respondida há três meses.

**Só reporta. Nunca corrige.** Divergência achada entra no ciclo de sempre: detectar, perguntar, obter aprovação, atualizar. Uma auditoria que edita sozinha destrói a única garantia que a `spec/` oferece, que é ter passado por aprovação humana.

---

## Antes de rodar

Rodar da raiz do projeto. As checagens são comandos de shell: executar de verdade e ler a saída, **nunca responder de memória**. Auditoria feita de cabeça é a mesma cabeça que deixou a spec envelhecer.

---

## As checagens

Cada uma tem um comando e um critério. Umas confrontam a spec com a realidade externa (o código, o git); outras confrontam a spec consigo mesma. As que não têm comando pronto estão marcadas, e são justamente as que mais pegam.

### 1. Entidades declaradas contra o que existe no código

```bash
for f in <CAMINHO_DOS_MODELS>; do
  grep -qE '<DECLARACAO_SEM_TABELA>' "$f" && continue
  m=$(basename "$f" <EXTENSAO>)
  t=$(<COMO_EXTRAIR_O_NOME_DA_TABELA_DO_ARQUIVO>)
  [ -z "$t" ] && t=<FALLBACK_QUANDO_O_NOME_E_IMPLICITO>
  grep -q "$t" spec/produto.md || echo "ausente em produto.md: $m (tabela $t)"
done
```

**Procurar pelo nome da tabela, nunca pelo da classe.** A spec é escrita em nome de tabela e no idioma do domínio, então buscar `MinhaClasseTemp` acusa ausente o que está lá como `minha_classe_temp`. Esse erro derrubou a primeira versão desta checagem: seis models corretos foram reprovados, e uma auditoria que erra na primeira rodada nunca mais é usada.

**Pular o que mora entre os models e não tem tabela.** Interface, trait, enum e classe abstrata costumam ficar na mesma pasta, e sem o pulo o fallback inventa uma tabela a partir do nome e a acusa ausente: a interface `DonoDoDisc` virou `dono_do_discs`. O `grep -qE` do bloco acima leva a expressão que acha, na linguagem do projeto, a declaração de interface, trait, enum ou classe abstrata: o agente a escreve e a confere com `grep -E` num arquivo do projeto. Pular pela declaração, nunca por lista de nomes, que envelhece na próxima interface.

**Passa quando `produto.md` tem uma opinião sobre toda tabela**, e não só quando lista todas. Tabela deliberadamente fora do domínio (log, auditoria) passa se estiver excluída **com justificativa** em algum lugar do arquivo. Tabela sem menção nenhuma reprova.

Ao classificar uma nova: apague a tabela mentalmente e pergunte se o sistema se comporta diferente. Se sim, é entidade e entra. Se só se perde o rastro do que aconteceu, é apoio.

### 2. Módulos e telas declarados contra o roteador

```bash
grep -vE "<PADRAO_DE_LINHA_COMENTADA>" <ARQUIVO_DE_ROTAS> \
  | grep -ohE "<PADRAO_DE_NOME_DE_ROTA>" | <LIMPEZA> | sort -u \
  | while read r; do grep -q "'$r'" <REFERENCIA_DE_FRONT_DO_INVENTARIO> || echo "não listada: $r"; done
```

Confrontar também com a tabela de módulos de `produto.md`: rota de tela que não pertence a módulo nenhum declarado é omissão.

**Excluir linha comentada não é detalhe.** Roteador acumula rota comentada, às vezes marcada como código morto no próprio comentário. Reportar rota que não existe é pior que não reportar: destrói a confiança na lista inteira, e a auditoria passa a ser ignorada.

**Casar o nome entre aspas, exato.** Isso exige que o inventário liste cada rota por extenso, uma por linha. Inventário que comprime famílias em `foo_index/cadastrar/editar` ou `foo_*` faz dezenas de rotas darem falso positivo de uma vez. Se o projeto tiver inventário, escrever essa exigência dentro dele, junto da tabela, senão alguém "arruma" comprimindo.

**Esta checagem e a 3 olham direções opostas e as duas são necessárias:** aqui é disco para inventário (omissão, o que existe e não está listado); lá é inventário para disco (citação morta, o que está listado e não existe). Nenhuma das duas pega o que a outra pega.

### 3. Inventário contra o código

**Isto é mecânico e não se faz de memória:**

```bash
sh spec/_fontes/verificar-inventario.sh
```

Ele confronta cada nome **citado** no inventário e nas suas referências com o que existe no disco, e sai 1 na primeira categoria com citação sem lastro. Tudo `ok` é `OK`; qualquer `FALHA` é `DIVERGE`, e o próprio comando já imprime os nomes.

**Por que existe.** O arquivo cuja única função é dar o nome exato é o que envelhece mais rápido, porque muda a cada commit e ninguém relê. Nos dois projetos onde a checagem foi rodada pela primeira vez ela achou nome morto de cara: em um, 13 nomes herdados de um rename que chegou ao código e não à skill; no outro, 8, entre store comentada, arquivo movido para a pasta de código morto e componentes que nunca existiram. Nos dois casos o agente que perguntasse "o nome exato" receberia o errado e gastaria o turno atrás de um arquivo inexistente.

**Se o projeto ainda não tem o script**, copiar `pecas/scripts/verificar-inventario.sh` do kit para `spec/_fontes/` e preencher as lacunas. Enquanto não tiver, conferir seção por seção contra a fonte correspondente, à mão.

**O script não cobre omissão** (o que existe no disco e não está citado). Para isso, rodando com `bash`, não com `sh`:

```bash
comm -23 <(find <caminho do front> -name '*.<ext>' | sed 's#.*/##' | sort -u) \
         <(cat <SKILL.md do inventário> <referências do inventário> \
           | grep -oE '[A-Za-z][A-Za-z0-9_]*\.<ext>' | sort -u)
```

A saída lista o que o disco tem e o inventário não menciona. Arquivo raiz do framework e item citado sem a extensão aparecem aqui como falso positivo: conferir antes de reportar.

**Uma seção, uma checagem.** A omissão de rota do front já é a checagem 2: não repetir aqui. Duas checagens sobre o mesmo alvo acabam com rigor diferente, e a mais frouxa passa dando falsa segurança. Isso já aconteceu: a cópia daqui não filtrava linha comentada e casava por substring, enquanto a original casava nome exato.

### 4. Perfis e permissões

```bash
grep -ohE "<PADRAO_DE_PERFIL_NA_ROTA>" <ARQUIVO_DE_ROTAS> | sort -u
```

**Checagem de mão única.** Perfil que aparece no código e **não** está na spec é omissão e reprova. O contrário não: perfil declarado na spec que não aparece no roteador pode ser legítimo, se a autorização dele acontece em outra camada. Não reportar como erro sem entender qual camada.

### 5. Glossário

Duas direções, ambas reais:

- Termo definido no `glossario.md` que não aparece em lugar nenhum do código nem da `spec/`: definição morta, candidata a sair.
- Termo de domínio recorrente em nome de classe, rota ou texto de tela que não está no `glossario.md`: omissão.

Não há comando limpo para a segunda. Ler os nomes próprios que aparecem no roteador e nos models e conferir um a um.

### 6. Links entre arquivos da spec

```bash
find spec -name "*.md" -not -path 'spec/_backup-*' | while read f; do
  d=$(dirname "$f")
  grep -ohE "\]\([A-Za-z0-9_./-]+\.md[^)]*\)" "$f" 2>/dev/null \
    | sed 's|^](||; s|)$||; s|#.*||' \
    | while read l; do
        case "$l" in /*) t="$l";; *) t="$d/$l";; esac
        [ -f "$t" ] || echo "quebrado em $f -> $l"
      done
done
```

O `case` importa: link relativo se resolve a partir do **arquivo que o contém**, não da raiz. Resolver errado produz uma enxurrada de falso positivo e a auditoria perde a credibilidade na primeira rodada.

**`spec/_backup-*` fica de fora.** É cópia literal do que existia antes da instalação, com os links relativos à raiz de onde veio: a cópia não se corrige, e varrê-la dá falso positivo a cada rodada.

### 6B. O que a spec afirma sobre o git contra o que o git responde

A lista do que não se versiona vive no bloco `NAO_VERSIONAR` do `pre-commit`, que é a fonte executável. Para cada entrada, perguntar ao git quem cobre:

```bash
sed -n '/^NAO_VERSIONAR=/,/^)/p' <caminho do pre-commit> \
  | grep -oE '"[^"]+"' | tr -d '"' | while read p; do
      case "$p" in */) alvo="${p}sonda-check-ignore" ;; *) alvo="$p" ;; esac
      base=$(echo "$p" | tr -d '/')
      origem=$(git check-ignore -v "$alvo" 2>/dev/null | cut -d: -f1)
      tem=$(grep -qE "(^|/)\**${base}(/|\*|$)" .gitignore 2>/dev/null && echo sim || echo nao)
      case "$origem" in
        .gitignore)    printf "  %-16s time\n" "$p" ;;
        *info/exclude) [ "$tem" = sim ] \
                         && printf "  %-16s time (exclude tem precedencia, .gitignore tambem cobre)\n" "$p" \
                         || printf "  %-16s LOCAL, some no clone\n" "$p" ;;
        "")            printf "  %-16s NAO IGNORADO\n" "$p" ;;
      esac
    done
```

Reprova quando aparece `NAO IGNORADO`, ou quando a spec promete cobertura de time e a saída diz `LOCAL`.

**Ignorado não quer dizer fora do repositório.** O `.gitignore` só age sobre arquivo não rastreado: o que entrou no índice antes continua lá, versionado, para sempre, e nenhuma das checagens acima percebe. Segunda metade obrigatória:

```bash
sed -n '/^NAO_VERSIONAR=/,/^)/p' <caminho do pre-commit> \
  | grep -oE '"[^"]+"' | tr -d '"' | while read p; do
      n=$(git ls-files "$p" 2>/dev/null | wc -l | tr -d ' ')
      [ "$n" -gt 0 ] && { echo "rastreado apesar de ignorado: $p ($n)"; git ls-files "$p"; }
    done
```

Qualquer saída reprova. Sair do índice é `git rm --cached` mais commit, o que **apaga o arquivo para todo mundo** que usa o repositório: reportar e perguntar, nunca rodar por conta própria.

**Time contra local não é detalhe.** `.gitignore` é rastreado e vale para quem clonar; `.git/info/exclude` fica na máquina e some no clone seguinte. Spec que promete cobertura de time onde só há cobertura local faz o colega commitar o que não devia.

**Três armadilhas, as três já morderam.**

1. **Ler o `.gitignore` de olho.** Um padrão como `**/pasta/*` cobre o conteúdo sem cobrir o diretório, o que parece ausência e não é.
2. **Confiar no `check-ignore` puro.** Quando o `exclude` casa no diretório, o git para ali e nunca reporta o `.gitignore`, mesmo havendo cobertura de time. É para isso que serve a coluna `tem`.
3. **Perguntar pelo diretório em vez de por um arquivo dentro dele.** `git check-ignore pasta/` é **instável**: depende do que o índice tem e de como o git percorre a árvore, e a mesma pergunta chega a dar respostas diferentes na mesma sessão. `git check-ignore pasta/qualquer-coisa` é estável. Daí a sonda de arquivo para entradas terminadas em `/`.

### 7. Perguntas e suposições paradas

```bash
# spec/_arquivo/ so existe onde as lacunas fechadas ja foram tiradas do estado.md
grep -n "Q-[0-9]\|ASM-[0-9]" spec/estado.md spec/_arquivo/*.md spec/features/*.md 2>/dev/null
```

`Q-xxx` aberta que o código já respondeu, e `ASM-xxx` que virou fato ou foi desmentida. Ambas travam decisão futura: a próxima sessão trata como incerto o que já está resolvido.

**E o inverso, que é o que mais escapa: lacuna fechada citada como aberta.** Extrair as fechadas e procurar cada uma sendo tratada como pendente em qualquer outro arquivo:

```bash
# So os arquivos NORMATIVOS: eles dizem o que fazer hoje. Feature e plano sao registro datado, e
# citar ali uma Q que estava aberta na epoca e historia correta, nao divergencia.
normativos="spec/regras.md spec/convencoes.md spec/roteamento.md spec/produto.md spec/glossario.md CLAUDE.md"
lacunas="spec/estado.md spec/_arquivo/*.md"
grep -hoE '^### Q-[0-9]+' $lacunas 2>/dev/null | sed 's/### //' | while read q; do
  sit=$(awk -v q="### $q " '$0 ~ "^"q {f=1} f&&/^\*\*Status/{print; exit}' $lacunas)
  case "$sit" in *aberta*) ;; *) grep -n "$q" $normativos 2>/dev/null \
     | grep -iE 'aberta|pendente|travando|enquanto' | sed "s/^/$q fechada, mas citada como aberta em /" ;; esac
done
```

No projeto de origem isso pegou a tabela de roteamento mandando subir de tier "enquanto a `Q-001` estiver aberta" — respondida havia doze dias. Sai vazio quando está limpo.

### 7B. Backup da camada de IA

Só se aplica a projeto onde a camada de IA **não** é versionada. Onde ela estiver no git, marcar `N/A` e dizer isso em três palavras.

```bash
ls -1t "${SPEC_BACKUP_DIR:-$HOME/backups-ia}"/*-ia-*.tar.gz 2>/dev/null | head -1 \
  | while read b; do
      dias=$(( ( $(date +%s) - $(stat -c %Y "$b" 2>/dev/null || stat -f %m "$b") ) / 86400 ))
      echo "$b  ($dias dias)"
      [ "$dias" -gt 14 ] && echo "REPROVA: backup com mais de 14 dias"
    done
[ -z "$(ls "${SPEC_BACKUP_DIR:-$HOME/backups-ia}"/*-ia-*.tar.gz 2>/dev/null)" ] && echo "REPROVA: nunca houve backup"
```

Reprova acima de 14 dias, ou se nunca houve backup. Conferir também que a data que `estado.md` declara bate com o arquivo mais recente: data escrita à mão envelhece calada.

**Esta e a 7D são as que auditam risco em vez de conteúdo.** Sem versionamento não há histórico, não há diff e não há recuperação: perder a máquina é perder a `spec/`, as skills, os agentes, os hooks e a memória de uma vez. Backup é o único antídoto, e promessa de backup sem medição é o mesmo padrão que o resto deste ambiente combate.

Gerar com `./spec/_fontes/backup.sh`. Reportar, nunca rodar por conta própria: escrever fora do repositório é decisão do usuário.

### 7D. Versionamento

Roda sempre. É o "tem, usa; não tem, sinaliza": projeto sem versionamento não reprova, fica `PENDENTE`.

```bash
cfg=$(ls commitlint.config.* .commitlintrc* 2>/dev/null | head -1)
ultima=$(git tag --list 'v*' --sort=-v:refname | head -1)
if [ -z "$cfg" ] && [ -z "$ultima" ]; then
  echo "PENDENTE: sem versionamento pelo commit"
else
  [ -n "$(git config core.hooksPath)" ] || echo "REPROVA: hooks desligados"
  [ "$(git config --bool push.followTags)" = true ] || echo "REPROVA: push.followTags desligado: o push pelo editor sobe o commit sem a tag"
  [ -z "$cfg" ] || [ -x node_modules/.bin/commitlint ] || echo "REPROVA: commitlint configurado e nao instalado"
  [ -n "$ultima" ] || echo "REPROVA: commitlint sem nenhuma tag v*: falta o primeiro release"
  b="origin/${BRANCH_DEPLOY:-main}"
  if git rev-parse -q --verify "$b" >/dev/null; then
    t=$(git describe --tags --abbrev=0 --match 'v*' "$b" 2>/dev/null)
    { [ -n "$t" ] && git diff --quiet "$t" "$b"; } || echo "REPROVA: $b nao tem a arvore de uma tag v*: deploy sem release"
  fi
fi
```

`BRANCH_DEPLOY` é o do `spec/_fontes/hooks/pre-push`. Rodar depois de `git fetch`, que só atualiza a referência remota: sem ele, `origin/<branch>` é a da última vez. A comparação é de **árvore**, não de commit, porque o merge de PR ou MR cria um commit sem tag com o mesmo conteúdo da tag. Commits na branch de trabalho depois da última tag são informação, não divergência.

`PENDENTE` não é `N/A`: `N/A` diz que não há o que auditar, e sistema no ar sem versão tem. Também não é `DIVERGE`: nada do que existe está errado, falta adotar. Reportar com a sugestão de abrir `Q-xxx` em `estado.md`, e nunca como a primeira a atacar se houver `DIVERGE` na tabela.

### 7C. Status de feature contra a realidade

Só onde existir `spec/features/`.

```bash
for f in spec/features/*.md; do printf '%-46s %s\n' "$(basename $f)" "$(grep -m1 '^> status:' $f)"; done
grep -ln 'mock' spec/features/*.md
```

Duas armadilhas, as duas vistas no projeto de origem:

- Feature parada em `em-implementacao` há semanas enquanto a entrega seguiu adiante. Reportar com a data do último commit que tocou os arquivos dela.
- Feature cujo texto ainda descreve **mock** num projeto que já declara não ter mais mock. Se a linha for registro histórico do recorte daquela entrega, ela pode ficar — mas o **status** precisa dizer isso, senão o leitor toma o recorte por estado atual.

### 8. Coerência entre spec, plano e tarefas

Para cada `spec/features/*.md` não arquivada:

- Todo `AC-xxx` é coberto por pelo menos uma tarefa, exceto em feature `rascunho`, que ainda não chegou ao TASKS.
- Nenhuma feature marcada como implementada tem `Q-xxx` aberta.
- Nenhuma tarefa referencia `AC-xxx` que não existe.
- Feature `pronta` ou `em-implementacao` tem bloco `plano` válido; a anterior ao grafo é `PENDENTE`, e se porta antes da próxima execução, não de memória. Feature `implementada` com o `## Tarefas` antigo fica como está: não há próxima execução que pague o porte.
- Feature com seção `## Grafo de execução` vazia, ou com uma lista de tarefas em prosa ao lado do bloco, é `DIVERGE`: o grafo é a fonte única, e duas listas divergem.

Se `spec/_fontes/verificar-plano.sh` estiver instalado, ele é a régua dessa checagem:

```bash
sh spec/_fontes/verificar-plano.sh
```

Zero falhas. O resumo de cada feature entra no relatório com tarefas, etapas, largura da etapa 1 e caminho crítico. As regras são as da seção "Grafo de execução" de `spec/_fontes/feature.md`, e cada falha sai com o motivo; o validador não julga se o `limite` é ambicioso demais, isso fica na leitura da `justificativa`.

**`spec/features/` vazia não é `N/A`, é `DIVERGE`.** Se o projeto tem histórico de trabalho (planos em `docs/plans/`, commits de feature) e nenhum arquivo aqui, o pipeline está gravando SPECIFY só no chat, ou os dois destinos estão competindo sem critério. A correção é a seção "Onde grava" de `convencoes-processo.md`, não escrever features retroativas de memória.

Este é o `/analyze` no sentido estrito do spec-driven development: conferir os artefatos do pipeline entre si.

### 9. Higiene de contexto

Só onde `.claude/medir-consumo.py` estiver instalado. Não audita conteúdo: audita quanto custou produzir o conteúdo.

```bash
python3 .claude/medir-consumo.py --dias 14
```

Três números decidem, e os três estão nas primeiras linhas da saída:

| Sinal | Reprova quando | O que corrigir |
|---|---|---|
| Respostas com **uma só** ferramenta | acima de 60% | A regra do lote não pegou. É a linha 1 de "Operação barata" no `CLAUDE.md` |
| Contexto médio por chamada | acima de 200k | Sessão que não termina. `/clear` entre tarefas, e, no Claude Code, conferir que o `statusLine` está no `.claude/settings.json` |
| `O QUE OCUPA O CONTEXTO` | screenshot ou snapshot no topo | O orçamento de tela não está sendo respeitado |

O custo de uma sessão é a soma do contexto de cada chamada, e o contexto só cresce: dobrar o número de idas ao servidor mais que dobra a conta. Por isso o primeiro sinal vale mais que os outros dois somados.

As linhas `COMPOSICAO DO CUSTO`, `SAIDA`, `PREAMBULO`, `RACIOCINIO`, `GRAVACAO` e `CUSTO POR ENTREGA` não reprovam sozinhas: entram no relatório com o número, para comparar com a linha de base o efeito do esforço de raciocínio e do `CLAUDE.md` curto. As do cache (`TAXA DE ACERTO do cache`, `REGRAVACOES inteiras`, `TTL recomendado`) também entram com o número, e o `ALERTA` da taxa, quando sair, vai no relatório com a causa que o script der; o que elas significam está no capítulo "O cache de contexto" da `DOCUMENTACAO.md` do kit.

**Reportar o número, nunca só o veredito.** "92,5% das respostas com uma ferramenta" muda comportamento; "está caro" não.

Aqui também entra a trava dos verificadores estáticos, se o projeto tiver algum:

```bash
sh spec/_fontes/verificar.test.sh
```

Régua nova nasce com fixture nos dois sentidos (`reprova-*` e `passa-*`). Verificador sem fixture não é verificador: é uma opinião que reprova código alheio. Zero falha, ou `DIVERGE`.

### 9B. Economia contra a linha de base

Só onde `.claude/medir-consumo.py` estiver instalado, e na mesma saída da 9: não roda de novo. A 9 tira o retrato; a 9B pega a deriva contra `.claude/consumo-baseline.json`, que o script compara sozinho quando o arquivo existe, na linha `DELTA`.

Reportar ao usuário, sempre com o número e nunca só o veredito:

- os **três maiores ofensores** de `O QUE OCUPA O CONTEXTO`;
- cada meta que o script marca **VIOLADA**: lote e, no Claude Code, delegação a subagente (≥ 50% das chamadas);
- no bloco do Claude Code, as linhas `AGENTE <tipo>`: a divisão por tipo e o degrau que nunca aparece (ex.: tela pesada no contexto e nenhum `AGENTE navegador`);
- a linha `DELTA`, quando houver linha de base, e qualquer modelo em `SEM PRECO`; linha de base sem `acerto_principal` é anterior à taxa de acerto e pede regravação.

A linha de base só muda com `--gravar-baseline`, depois de uma mudança deliberada; onde a camada de IA é versionada, ela vai no commit. Sem os arquivos de sessão que o script lê, `N/A`.

A 9B é o retrato com número. O juízo, com as melhorias pesadas contra o risco à qualidade, é da skill `consumo`, que no Claude Code o `aviso-consumo` lança sozinho; onde ela estiver instalada, o relatório aponta o último parecer de consumo em vez de propor melhorias aqui.

### 10. Documentação contra o código

Só onde existirem `docs/dev/` e `docs/uso/` — ou os equivalentes deste projeto.

```bash
sh spec/_fontes/verificar-documentacao.sh
```

Confronta as duas documentações com o disco: citação de caminho sem lastro, número declarado que não bate, frontmatter incompleto, seção fora da lista que o código de navegação declara, link interno que não resolve, rótulo citado como botão e inexistente, item de menu com rota e sem página de ajuda, e — o principal — doc mais velha que o código que ela declara cobrir em `cobre:`.

A última é a que importa: as outras achatam erro de digitação, esta acha documentação que virou mentira. Reportar **quais** páginas venceram e o que mudou embaixo delas, nunca só a contagem — a lista é a fila de trabalho.

Rodou verde? A doc está viva. Reprovou em "vencida"? Ler o `git log` do que a página cobre antes de tocar no texto: metade das vezes a mudança foi interna e só a data precisa subir; a outra metade é tela que mudou e ninguém contou a quem usa.

**Se o projeto ainda não tem o script**, copiar `pecas/scripts/verificar-documentacao.sh` do kit para `spec/_fontes/` e preencher as lacunas. Sem ele esta checagem é `N/A`, e a doc envelhece sem nada avisar.

### 10B. Tabelas do banco contra a tabela de siglas

Confrontar as tabelas reais do schema com a tabela de siglas de `produto.md`, por qualquer acesso de **leitura** que o projeto tiver (o cliente SQL, o console do framework ou o servidor MCP da stack, se o dev o aceitou):

```sql
SELECT table_name FROM information_schema.tables WHERE table_schema = '<schema>';
```

A fronteira da comparação é a frase de contagem do próprio `produto.md` — a lista das "N do framework e de pacote". O que ela declara fica de fora; o preenchimento dessa lista mora no produto, não no kit. Toda tabela que a frase não isenta precisa ter sigla, e toda sigla precisa apontar para tabela que existe. Divergência de **tabela, prefixo ou grupo** reprova.

Sem acesso a banco, sem tabela de siglas, ou sem a frase de contagem: `N/A` em três palavras.

---

## O relatório

Uma tabela, e nada além dela. Sem preâmbulo, sem explicar o que é auditoria.

```
| # | Checagem | Status | Divergência |
|---|---|---|---|
| 1 | Entidades x código | DIVERGE | produto.md não lista <X>. Support: <Y>, <Z> |
| 2 | Módulos x rotas | OK | |
| 6 | Links da spec | DIVERGE | <arquivo>:<linha> aponta para <alvo> inexistente |
```

Quatro status, e só quatro:

| Status | Quando |
|---|---|
| `OK` | Rodou e não achou nada |
| `DIVERGE` | Rodou e achou. Cita arquivo e linha |
| `N/A` | Não se aplica a este projeto. Diz por quê em três palavras |
| `PENDENTE` | A prática que a checagem audita ainda não foi adotada. Hoje só a 7D usa |

Fechar com uma linha: quantas divergem, e **qual delas você atacaria primeiro**. Auditoria que devolve 12 itens sem prioridade não é acionável, é ansiedade.

Depois da tabela, perguntar se atualiza a `spec/`. Não atualizar sem resposta.

---

## O que não fazer

- **Não corrigir.** Nem "só o link quebrado, que é óbvio". A separação entre auditar e editar é o que torna o relatório confiável.
- **Não responder de memória.** Rodar os comandos. O modelo que auditou a spec ontem não sabe o que mudou hoje.
- **Não rodar isto em tarefa comum.** É auditoria, custa contexto, e o pipeline normal já tem os gatilhos de contradição e omissão.
- **Não reportar `N/A` para fugir de checagem difícil.** A 5 e a 8 não têm comando pronto e são justamente as que mais pegam.
- **Não inflar.** Divergência que você não consegue apontar com arquivo e linha não é divergência, é palpite.
