# O kit dono do código, o projeto dono dos dados

> 03/12/2026 · kit `prumo` · status: arquivado em 08/12/2026, F0 entregue na v1.4.1; F1 em parte pelo 041226-5; F2 a F7 arquivadas pelo dono · branch `desenv`
> Conferido no código, com experimentos, por sete juízes independentes:
> - três na v1: desenho e situações; migração e regressão; completude e números;
> - dois cruzados na v2: F0 a F2; F3 a F7 e rastreabilidade;
> - um cruzado na v3: F0, F3, F4 e as decisões;
> - um na v5: a estrutura e os nomes do código.
>
> A seção 15 diz o que cada um mudou.
> Relacionado: o commit `1c91c81` (o allow do kit que faltava), que serve de ponte até a F3.
> Pronto quando:
> - as 21 instâncias viraram peça, gerado ou extensão do projeto;
> - o porte à mão do `ATUALIZAR.md` cabe em cinco linhas;
> - a atualização está provada a partir de cada tag lançada (as quatro de hoje, a do juiz e a de cada fase), pelo
>   clone e pelo pacote, no Linux (Python 3.8 e 3.12) e no macOS;
> - cada fase tem uma prova que falha sem ela.

## Resumo

**O problema.** 21 arquivos do kit, as instâncias, são código ou configuração com dado do projeto
escrito dentro. O instalador os copia uma vez e nunca mais os atualiza, então nenhuma correção do kit
chega a eles. O kit compensa com porte à mão e com remendos:
- 74 linhas no Passo 4 do `ATUALIZAR.md` e 22 conferências no Passo 2;
- 212 linhas no `atualizar.py` só para o `settings.json`, 93 delas da ponte de hoje.

Esse desenho também produziu quatro dos seis defeitos da v1.4.0 que a conferência achou (seção 1). Um
deles barra todo prompt de quem instala com o medidor de custo desligado.

**A decisão.** O kit é dono do código. O projeto é dono só do que é dele, guardado em lugares que o kit
nunca reescreve:
- os valores, no `spec/_fontes/kit.json`;
- as checagens e os casos próprios, em `spec/_fontes/projeto/`.

O kit gera a partir desses dois lugares o que o runtime lê: o `settings.json`, o `.mcp.json`, o
`opencode.json` e os agentes. Cada arquivo gerado leva a própria base: o que o kit gerou da última
vez, entrada por entrada, inclusive a que alguém tirou do arquivo. Com ela, a atualização separa o que
o kit mudou do que alguém mudou à mão. O que é de cada máquina fica fora do git.

**O caminho.** Primeiro, corrigir o que trava hoje. Depois, a base. Depois, uma família de arquivos por
versão, da que custa mais a cada atualização para a que custa menos:

| Fase | Versão sugerida | O quê | Por que nesta ordem |
|---|---|---|---|
| F0 | 1.4.1 | Cinco dos seis defeitos: hook para peça ausente na instalação, o remover, o projeto só com OpenCode, a lacuna do inventário, os comandos que só o GNU tem | Barram projeto em uso |
| Juiz | 1.5.0 | O portão com juiz antes do código, opcional, recomendado e medido, com a escada do contraditório ([parecer de 04/12/2026](041226-juizes-e-arquitetura.md)) | Peça sem lacuna; da F1, traz só o "entra só com sim" |
| F1 | 1.6.0 | A base e o código no lugar (estrutura e nomes), sem mudar comportamento | Todas as fases seguintes usam |
| F2 | 1.7.0 | Predefinições por stack e fixtures em camadas (V4) | O deny genérico barra código fora do Laravel |
| F3 | 1.8.0 | Configuração gerada, com a base no arquivo | É o maior custo contínuo: cada entrada nova do kit pede um remendo |
| F4 | 1.9.0 | Os sete scripts viram peça | Nenhum mudou desde a v1.0.0: o ganho vem no próximo conserto |
| F5 | 1.10.0 | Agentes gerados | |
| F6 | 1.11.0 | Textos mistos e o texto do kit no `CLAUDE.md` | |
| F7 | — | Limpeza e prova final | |

**Como cada fase se executa.** Ao começar, a fase ganha um arquivo vivo em `docs/plans/`, com os
títulos `AC-` e o bloco `plano`, que o `verificar-plano.sh <arquivo>` valida; os `refs` apontam para
esses títulos. Este plano não se reescreve: fica como histórico, lido por seção. Cada fase roda numa
sessão nova, com a economia do prumo ligada no próprio kit
([análise de 04/12/2026](041226-2-economia-no-proprio-kit.md)).

**O que é automático.** Das 21 instâncias:
- 3 migram sozinhas, provadas por ida e volta: o bloco do `verificar-entrega.sh`, o `spec-acompanha` e
  o `backup.sh`.
- As 4 de configuração migram por entrada. Na primeira vez, o kit não tem base: a entrada igual à de
  alguma versão do modelo conta como do kit, a que falta no arquivo volta, e nada se infere como
  remoção.
- Os 7 agentes migram pela posição dos marcadores.
- Os 4 verificadores com edição estrutural trocam sozinhos quando a ida e volta fecha. Senão, vão a
  `portar`: a IA completa o dado, e a troca pede confirmação, com a diferença na tela.
- As 3 de texto migram por linha (fixtures) ou pela posição das lacunas. A IA porta o que sobra,
  inclusive os perfis do `feature.md`.

## 1. O problema, medido

### As 21 instâncias, por família

| Família | Arquivos | O que é do projeto dentro |
|---|---|---|
| A. Script com dado dentro (7) | `verificar-entrega.sh` (6 lacunas), `verificar-documentacao.sh` (12), `verificar-comentarios.sh` (3), `verificar-template.sh` (3, uma delas só num comentário), `verificar-inventario.sh` (7 declaradas, mais a `skill=` sem declaração), `spec-acompanha` (nenhuma declarada), `backup.sh` (nenhuma declarada) | Variáveis no topo e partes do meio do código: a lista do `-name` do `find`, a regex do `awk`, as chamadas `conferir` e `conferir_numero`. No `spec-acompanha`, o bloco `GATILHOS`; no `backup.sh`, o `CAMADA` |
| B. Configuração do runtime (4) | `.claude/settings.json` (2 marcadores), `.claude/settings.local.json`, `.mcp.json` (1), `opencode.json` (3) | As pastas de build, os comandos de verificação, o caminho do `artisan`, os modelos e o que o time soma |
| C. Agentes (7) | `mecanico`, `pleno`, `levantamento` e `navegador` no Claude; `mecanico`, `pleno` e `navegador` no OpenCode | O nome do projeto, as skills dele (`<projeto>`, `<projeto>-qa`) e o modelo |
| D. Texto misto (3) | `.claude/skills/spec-analyze/SKILL.md` (15), `spec/_fontes/feature.md`, `.claude/hooks/safety-net.fixtures.txt` | Os comandos das checagens, os perfis reais no lugar do exemplo, os nomes reais e os casos destrutivos do stack |

Fora do manifesto também há mistura:
- O conhecimento do projeto (`spec/*.md`, `CLAUDE.md` e `AGENTS.md`) nasce dos modelos com texto do
  kit dentro.
- Há dado do projeto guardado em `.claude/`: o `safety-net.conf` e o `precos.json`. Ele se perde na
  segunda máquina quando o `.claude/` fica fora do git.

### De onde veio o custo

- **Os casos que motivaram o plano vieram de cópias anteriores ao prumo.** São dois: o conserto do
  `mtime` que não chegava ao projeto e o portão sem a 5ª etapa. As duas correções já estão na v1.0.0.
  Dentro do prumo, os sete scripts da família A têm um commit só (`b8087bd`) e o mesmo conteúdo nas
  quatro tags. Nenhuma correção neles saiu ainda, e a primeira que sair cai no porte à mão.
- **O `settings.json` pede um remendo por entrada nova.** Hoje são 212 linhas. O último remendo é o
  allow de hoje (`1c91c81`).
- **A trava é testada com fixtures velhas.** O harness é peça e atualiza; as fixtures são instância e
  ficam paradas. Uma regra nova da trava chega ao projeto sem o caso que a prova.
- **A segunda máquina preenche tudo de novo.** Com a camada de IA fora do git, o `.claude/` nasce dos
  modelos, com as lacunas por preencher.
- **O modelo genérico traz o padrão de um stack.** É o defeito V4, abaixo.

### Os seis defeitos da v1.4.0

**V6, instalar com um opcional desligado deixa o Claude Code barrado.**
- **O defeito.** O instalador copia o `settings.json` igual ao modelo, com o hook de toda peça. Com o
  opcional `custo` desligado, seis hooks e o `statusLine` apontam para peça que não foi instalada.
  Entre eles está o `aviso-contexto.py` no UserPromptSubmit: todo prompt fica barrado, já no "Próximo
  passo". O `hooks_orfaos` só avisa, e a versão se grava assim mesmo.
- **A prova.** `instalar.py --projeto <p> --recomendado --runtimes claude --opcional custo=nao
  --sem-perguntas` imprime "o atualizar.py --aplicar saiu 1; a instalação segue com a pendência". O
  `settings.json` sai com 7 comandos para arquivo ausente, e o hook órfão só gera aviso
  (`atualizar.py:305-314`). O juiz 4 reproduziu, e esta revisão reproduziu de novo.
- **Vem do desenho de instância?** Sim: a instância é cópia do modelo, sem as escolhas do projeto.

**V1, o remover deixa o Claude Code barrado.**
- **O defeito.** O `prumo remover` mantém o `settings.json` preenchido, com os hooks apontando para
  as peças que ele mesmo apaga. 12 dos 13 hooks do modelo rodam `python3 <arquivo>`, e o `python3` com
  o arquivo ausente sai com código 2. O Claude Code lê o 2 como bloqueio:
  - o UserPromptSubmit barra todo prompt;
  - o PreToolUse barra o Bash, o Agent e as ferramentas do Chrome;
  - o Stop impede a resposta de terminar.

  O deny dos agentes embutidos também fica, sem os agentes do kit para onde ele roteava.
- **A prova.** `instalador/remocao.py:186`: a instância preenchida fica, com o aviso "apague à mão". O
  juiz 4 reproduziu: o `settings.json` ficou com 13 hooks para arquivo ausente.
- **Vem do desenho de instância?** Sim: o kit não reconhece nem acerta uma instância preenchida.

**V2, o projeto só com OpenCode fica todo barrado.**
- **O defeito.** O plugin chama `.claude/hooks/safety-net.sh`, mas o script só se instala com o Claude
  (sinal `claude`). O bash sai com 127, e o plugin barra toda chamada de bash, leitura, escrita e
  task. Mesmo com o script presente, o juiz barraria a leitura sem o `.claude/settings.json`, com a
  mensagem "lista ilegível".
- **A prova.** `pecas/opencode/plugins/safety-net.js:61` e `:89-91`; `safety-net.sh:83` e `:642`.
- **Vem do desenho de instância?** Não: é o sinal no manifesto.

**V3, o verificador de inventário passa sem ler nada.**
- **O defeito.** A lacuna `skill=` não está no manifesto. A pendência não aparece; o
  `cat ... 2>/dev/null` falha calado; e a falha dentro de pipe não dispara o `set -e`. O verificador
  passa sem ter lido nada.
- **A prova.** `pecas/scripts/verificar-inventario.sh:37` e `:40`. O juiz 4 reproduziu: "Inventário
  sem citação morta", saída 0.
- **Vem do desenho de instância?** Sim: a lacuna é declarada à mão.

**V4, o deny genérico barra código fora do Laravel.**
- **O defeito.** O deny genérico nega cinco padrões do Laravel: `**/storage/**`, `**/bootstrap/cache/**`,
  `**/database/seeders/**`, `**/database/factories/**` e `**/composer.lock`. Num projeto Go,
  `cat internal/storage/db.go` sai com 2.
- **O custo de tirar à mão.** Ficam vermelhos 9 fixtures e 2 casos escritos no harness de shell, e 9
  casos no harness do plugin. Os 22 que a v2 citava contavam também o `**/vendor/**`, que fica no
  genérico.
- **A prova.** O `pecas/claude/settings.json` e as medições dos juízes 1, 2 e 4.
- **Vem do desenho de instância?** Sim: há dado de stack no modelo genérico.

**V5, comandos que só o GNU tem.**
- **O defeito.** Os exemplos do inventário e da análise usam `find -printf`, e no macOS a checagem
  reprova tudo. A checagem 7B usa `stat -c %Y`, que no macOS passa calada.
- **A prova.** `verificar-inventario.sh:61`, `:63` e `:68`; `pecas/spec/analyze/SKILL.md:79` e `:198`.
- **Vem do desenho de instância?** Não: é portabilidade.

## 2. A regra

### Seis lugares, cada um com um dono

| Tipo | Onde | Dono | Na atualização | Se alguém edita |
|---|---|---|---|---|
| **Peça** | Travas, verificadores, hooks, skills, modelos de texto | Kit | Troca, reconhecida pelo histórico, como hoje | Vira `editada`; peça `core` não aceita fork |
| **Dado do time** | `spec/_fontes/kit.json` | Projeto | Valida pelo catálogo e nunca reescreve um valor do projeto | É o lugar de editar |
| **Extensão do projeto** | `spec/_fontes/projeto/`: checagens próprias, a etapa a mais do portão, casos próprios do safety-net, comandos da análise, medição da operação e `precos.json` | Projeto | Nunca toca | É o lugar de editar |
| **Gerado: configuração** | `.claude/settings.json`, `.mcp.json` e `opencode.json` | Kit, a partir do dado. O arquivo leva a base | Reconcilia em três vias: base, arquivo e alvo (F3) | Fica no arquivo. No `settings.json`, sobe ao time com confirmação. A entrada da trava volta |
| **Gerado: agente** | Os sete agentes | Kit, a partir do dado | Regera quando o arquivo bate com o gerado de qualquer versão, com qualquer dado | Vira `editada`; o `--etapa modelos` só troca a linha `model:` |
| **Estado da máquina** | `$(git rev-parse --git-path prumo.json)`, uma entrada por projeto: fica fora do git e é separado por worktree | Cada máquina | Grava | — |

### Princípios

1. **Nada do projeto se perde.**
   - A troca automática só acontece com a ida e volta: o modelo daquela versão, preenchido com o dado
     extraído, reproduz a cópia. O bloco de lista se compara pelo valor avaliado; o resto, byte a
     byte. A mesma saída na árvore de hoje não prova o mesmo dado.
   - Sem ida e volta, a cópia fica, em `portar`, e a saída diz o que não foi extraído. A troca pede
     confirmação, com a diferença do dado na tela. Nunca há troca por `--aceitar` com valor não
     extraído.
   - O backup vem antes. O valor aparece no diagnóstico antes de ser gravado.
2. **A trava só soma.**
   - Deny, ask e hook de trava nunca saem por inferência. Saem só pelo `claude.liberar` do
     `kit.json`, escrito à mão ou pelo fluxo confirmado no terminal. Uma vez escrito, vale em toda
     máquina sem perguntar de novo, e a máquina que o recebe pelo pull vê um aviso.
   - Negação que o kit, a predefinição ou o dado deixam de gerar fica como dado do time
     (`claude.extras`), com aviso.
   - A calibração da trava, hoje o `safety-net.conf`, vira chave do `kit.json`, com a mesma regra. Ela
     se lê como dado e nunca se executa.
   - O hook de trava cuja peça falta barra, com a mensagem do instalar.
3. **Dado ausente não barra commit nem push.**
   - No caminho do commit e no pre-push, o ausente vale o padrão, e o `kit.json` ilegível falha aberto
     com aviso. O pre-commit já faz isso (`pecas/hooks/pre-commit:60-61`).
   - No portão de entrega, o ausente é FALHA "dado faltando: `<chave>`". O verificador só existe onde
     o projeto disse sim.
   - Dado faltando não segura a versão nem o código de saída do `atualizar`.
4. **O reconhecimento.** A peça se reconhece pelo histórico, como hoje. A configuração gerada, pela
   base que o próprio arquivo leva. Sem base, a entrada igual à de alguma versão do modelo conta como
   do kit, e nunca se infere remoção.
5. **O dado guarda só o desvio.** O padrão mora no catálogo, e o `kit.json` guarda só o que o projeto
   mudou, como `git.liberar` e `git.naoversionar` já fazem. Vale também para os servidores MCP
   (`mcp.servidores` e `mcp.liberar`) e para o backup (`backup.extra` e `backup.tirar`).
6. **Todo dado tem escopo explícito.**
   - Cada chave é do time, no `kit.json` (versionado com a `spec/`), ou da máquina, no arquivo de
     estado.
   - Segredo nunca vai a arquivo do kit. A regra é a do próprio Claude Code, mais cabeçalhos e
     credencial em URL (F3).
   - Caminho absoluto é da máquina.

### O que não muda

- O comportamento das travas.
- A soberania do kit sobre as peças.
- As duas portas: o clone e o pacote npm.
- O backup em `~/backups-ia` antes de trocar.
- O `kit.json` como lugar das respostas.

### O que fica fora, e por quê

- **Plugin do Claude Code.** Não leva permissão, e o deny é o centro da trava. Cada máquina instala e
  atualiza o plugin por conta própria, e o OpenCode não o lê.
- **Mescla sem base, como na v1 e na v2.** Sem saber o que o kit escreveu da última vez, a atualização
  confunde "o time tirou" com "o arquivo desta máquina está velho", e "o projeto tirou" com "nunca
  chegou". O juiz 5 provou com o `settings.json` real das tags: a negação de seeders voltava, 91
  negações e 13 hooks eram liberados, e o que o time apagava subia de volta.
- **Troca provada por registro, como na v3.** Rodar a cópia velha e a peça nova na árvore de hoje e
  comparar saída, código e chamadas não prova o mesmo dado. A cópia com a lista de globais e a peça sem
  ela passam iguais até o primeiro `$route` (juiz 6).
- **Parser genérico de bash.** No lugar dele, um extrator por arquivo, com prova.
- **JSONC.** O kit continua recusando JSON com comentários (`instalador/modelos.py:239-241`), e
  arquivo ilegível não se reescreve.
- **CLI `prumo dado`.** O `kit.json` se edita direto; o `atualizar` valida e regera. A CLI volta se o
  uso pedir.
- **Lista de etapas no portão (`entrega.etapas`).** Quebra a quarta decisão do cabeçalho e o vazio que
  hoje vale diferente em cada etapa. O monorepo entra depois, como chave adicional.

### O código do prumo: estrutura, qualidade e nomes

> Vem de duas fontes: a seção 6 do parecer de 04/12/2026, que o dono adotou, e o pedido do dono para
> esta atualização. O pedido: código limpo, em componentes, com estrutura e com nomes que tenham a
> identidade do prumo, onde couber. Na F1, a convenção vai para uma seção só da `DOCUMENTACAO.md`, e
> este texto passa a apontar para ela.

**O que se mede hoje.**
- O `atualizar.py` (1280 linhas, 59 funções) e o `instalar.py` (1147) ficam na raiz e misturam a entrada
  do comando com a lógica. O `problemas.py` já é só entrada: 63 linhas sobre o `instalador/problemas.py`.
- O pacote `instalador/` serve os três comandos, como dizem as docstrings do `ui.py` e do `versao.py`.
- A mesma regra mora em mais de um lugar:
  - o sinal, no `copias._vale`, no `atualizar.sinais` e numa cópia em teste;
  - o opcional, no `copias`, no `atualizar.desligada` e no `pendencias._vale`.
- Há dois jeitos de escrever. O `atualizar` escreve direto; o `instalar` e o `remover` passam pelo
  `acoes.executar`, com prévia e ordem.
- **"Máquina" quer dizer três coisas:**
  - o computador da pessoa: o `conferir-maquina.sh`, a resposta `ignorar: maquina` ("só na minha
    máquina") e o estado da máquina da tabela acima;
  - o manifesto do kit: o `maquina.json`, que este plano e o `tests/manifesto.test.py` já chamam de
    manifesto;
  - a etapa que copia as peças e as instâncias: `--etapa maquina`.
- Há nomes que dizem menos que o código:
  - o `terminal.py` guarda os seletores, como diz a docstring dele;
  - o `trava-pleno.py` decide a delegação de todo executor, não só a do pleno;
  - o `aviso-kit.py` avisa de versão nova.
- Os testes têm dois estilos de nome: `instalar-acoes.test.py`, com o prefixo do pacote, e
  `remocao.test.py`, sem ele.
- Há docstring que cita seção de plano (`pendencias.py`: "tabela 4.7 do plano"). O plano é histórico; o
  código diz a própria regra.

**A estrutura de chegada.** Chega-se a ela desmontando, fase a fase; não se reescreve.

```
instalar.py atualizar.py remover.py problemas.py   entradas finas: argumentos e código de saída
prumo/                o motor (hoje instalador/)
  comandos/           um orquestrador por comando: lê, decide, mostra e executa
  nucleo/             decide sobre dado: não toca o disco nem a tela
  gerar/  migrar/     (da F3 à F6) também puros: produzem conteúdo e ações
  borda/              lê o projeto e o kit; no projeto, escreve só pelo acoes
  tela/               cor, símbolo, seletores e perguntas
```

As entradas ficam na raiz: são a porta do clone (`python3 prumo/instalar.py`) e o que o `bin/prumo.mjs`
chama (`:200`).

**As regras.**
1. **Núcleo puro, casca fina.** Quem decide é função pura sobre dado; a leitura e a escrita ficam na
   borda.
   - Cada linha das tabelas da F3 vira teste de milissegundos, e os cenários S1 a S11 e Sa a Sg viram
     casos.
   - Os módulos que leem arquivo e git (`ler-dado.py`, `historico`) têm núcleo puro, e a borda deles lê.
2. **Uma regra, um lugar, no código de produção.** O teste mantém o oráculo próprio, uma tabela de
   casos escrita à mão. Quando o teste importa a regra, a mutação não pega nada: o mutante que tira
   `hooks` do `copias._vale` passou sem falha (juiz 7).
3. **Um só escritor no projeto, a partir da F3.**
   - Quando a ponte sai, o `atualizar` se parte em planejar e executar.
   - Entram no `acoes` as ações novas: troca com backup, `chmod`, apagar a sobra e migrar o hook.
   - Antes de mudar, a saída e o código de saída ganham teste de caracterização.
   - Até a F3, ele escreve como hoje: o `acoes` não faz backup, nunca sobrescreve e para na primeira
     falha (`acoes.py:101-104` e `:252-271`).
4. **Desmontar, não reescrever.** Cada fase tira do código velho o módulo de que precisa.
   - Nenhum módulo do `prumo/` e nenhuma entrada da raiz passa de 600 linhas, salvo os de uma lista
     datada que só encolhe.
   - Hoje a lista tem o `atualizar.py` e o `instalar.py`, da raiz, e o catálogo de roteiros
     (`problemas`), que é dado.
   - Na F7, só dado fica nela, com o motivo.
5. **O dado no catálogo, a forma no manifesto, as predefinições em `pecas/predefinicoes/`,** que o
   manifesto referencia. O padrão chega ao projeto num catálogo que também é peça (F1, item 3).
6. **Só a biblioteca padrão, do Python 3.8 em diante.** As bordas novas têm tipos: `dataclass` com
   `typing.List` e `Optional`. `list[str]` e `slots=` quebram no 3.8.
7. **Os scripts de shell seguem autocontidos.** Repetir umas dez linhas de ajudante custa menos que o
   acoplamento entre `sh` e `bash`.
8. **Mutantes declarados.**
   - O executor fica fora do padrão `*.test.*`, porque o CI tem 20 minutos por rodada e a suíte leva
     430 s.
   - Roda no fechamento de cada fase e antes da tag.
   - Mutante cujo trecho não se acha conta como falha.
   - O executor nasce na F1. Na F0 e na versão do juiz, os mutantes rodam à mão e ficam anotados no
     plano da versão; na F1, as anotações viram a declaração.
9. **Refatorar prova que nada mudou.** Mover ou renomear código passa pela suíte inteira e por uma
   instalação igual à de antes: as mesmas respostas, num projeto temporário, antes e depois.
   Compara-se a árvore do projeto e a `$MEM`, com o bit de execução, que o `diff -r` não vê. Só podem
   diferir o `versao` e o `atualizado_em`.
10. **Cada módulo abre com a docstring do que guarda,** com a regra e sem citar seção de plano. O
    comentário é em português com acento, corrigido ao tocar o arquivo.

**Os nomes.**
- **Uma palavra, uma coisa.** O glossário vai para a `DOCUMENTACAO.md`: peça, instância, opcional,
  sinal, estado, catálogo, manifesto, trava, aviso, degrau, executor. "Máquina" fica só para o
  computador da pessoa.
- **A forma do nome diz o que o arquivo é.**
  - A pasta diz a camada.
  - O módulo importado diz o assunto, em `snake_case` sem acento e como substantivo: `manifesto`,
    `catalogo`, `reconciliacao`. A exceção é o `comandos/`, onde o módulo leva o nome do comando, que é
    verbo.
  - O pacote de operação diz o verbo, e cada módulo dele diz o alvo: `gerar/settings.py`,
    `migrar/textos.py`.
  - O script chamado por caminho é verbo e objeto, em `kebab-case`: `verificar-plano.sh`,
    `medir-consumo.py`, `ler-dado.py`.
  - O hook começa com `aviso-` ou `trava-`.
- **O teste tem o nome do que testa:** `<módulo>.test.py`, ou `<módulo>-<aspecto>.test.py`, sem o
  prefixo do pacote.
- **Só se renomeia o que engana, colide ou diz menos que o código.** Gosto não é motivo.

| Hoje | Depois | Por quê |
|---|---|---|
| `instalador/` | `prumo/` | O motor serve os três comandos. O pacote leva o nome do produto (`from prumo.nucleo import manifesto`) e não vai ao projeto |
| `maquina.json` | `manifesto.json` | O código e a doc do kit leem o arquivo, e duas cópias nos projetos o citam. A peça `safety-net.test.mjs:39` só o procura dentro do kit e muda no mesmo commit. O texto da instância `ambiente-ia.md:281` fica com o nome velho até a F6 |
| `--etapa maquina` | `--etapa copias` | A etapa copia as peças e as instâncias e cria as pastas (`copias.py:37-48`), e o módulo já se chama `copias`. `maquina` segue aceito como sinônimo até a próxima versão maior, porque o `COMO-REPLICAR.md:285` e a `DOCUMENTACAO.md:278` o ensinam |
| `terminal.py`, `ui.py` | `tela/seletores.py`, `tela/apresentacao.py` | É o que as docstrings dizem que eles guardam |
| A lógica dos três comandos | `prumo/comandos/`, na F3 | A raiz fica só com a entrada, como o `problemas.py` já faz. Vai na F3, com o `KIT` por parâmetro: o `acoes` carrega o `atualizar.py` pelo caminho (`acoes.py:208-211`), e mudar isso não é só trocar nome |
| `tests/instalar-<módulo>.test.py`, para `acoes`, `copias`, `git`, `pendencias` e `perguntas` | `tests/<módulo>.test.py` | O prefixo era o nome do pacote |

**Onde a identidade não cabe, e o nome de hoje fica.** Renomear arquivo que já está no projeto é
migração em todo projeto. O plano não tem outro motivo para mover arquivo instalado: a F4 e a F5 mantêm
os caminhos.
- **`trava-pleno.py` e `aviso-kit.py`.** A docstring e a doc passam a dizer o que eles fazem: quem pode
  chamar quem; versão nova. O nome espera uma migração de caminho que tenha motivo próprio.
- **`safety-net`.** Vem do `cc-safety-net` do OpenCode (`safety-net.sh:4`), e o site o apresenta como "a
  trava de comandos". Trava não se troca por gosto.
- **`kit.json`.** Mora em `spec/_fontes/`, que já é do kit. Dois hooks, o `pre-commit` e a skill de
  consumo o leem, e `prumo.json` já é o nome do estado da máquina.
- **`spec/_fontes/`.** Nove das 21 instâncias citam o caminho: scripts, o `settings.json`, templates e
  a skill de análise. O texto só migra na F6, que reavalia o nome com a migração em mãos.
- **Os agentes.** O nome é o degrau: o `roteamento.md`, que é instância, e o medidor o usam. O `review`
  fica, porque é a palavra que o time usa. O agente novo se chama `juiz`.

A identidade entra onde não custa migração: o pacote `prumo/`, a CLI e o pacote do npm (que já se
chamam prumo), a chave `_prumo` da base e todo arquivo que nasce neste plano.

**Como se garante.** O `tests/arquitetura.test.py` tem um mutante para cada regra:
- o `nucleo/` só importa o `nucleo/` e a biblioteca padrão, e o `gerar/` e o `migrar/` podem importar
  também o `nucleo/`. A regra diz o que pode, e não o que não pode: assim o núcleo não alcança a borda
  por um módulo misto da raiz do pacote. Essas pastas também não tocam o disco (`open`,
  `os.path.exists` e afins, `os.listdir`, `subprocess`) nem a tela (`print`, `input`);
- no projeto, só o `acoes` escreve, e o JSON passa pelo `jsonio`, que nasce na F1 com a escrita
  atômica.
  - A checagem liga na F3, quando saem as escritas diretas de hoje: o `atualizar`, o `modelos._gravar`
    (`modelos.py:195-197`) e o `shutil.rmtree` do remover (`remover.py:408`).
  - O backup do remover, que escreve fora do projeto, é a exceção declarada;
- o teto de 600 linhas, com a lista datada.

**Por fase.**
- **F0:** nada se renomeia e nenhum módulo nasce. Cada correção ganha um teste que falha sem ela.
- **A versão do juiz:** segue a convenção no que toca, sem renomear nada, e da F1 traz só o "entra só
  com sim" (parecer de 04/12/2026, seção 6).
- **F1, primeira tarefa:**
  - a troca de nomes da tabela, menos a dos comandos, num commit só, com a prova da regra 9;
  - ordem nova (04/12/2026, [041226-5](041226-5-componentes-do-atualizar.md)): o teste de arquitetura e o
    `atualizar.py` em módulos chegam antes, pela frente B, e a troca de nomes vem depois das frentes A e
    B;
  - os módulos de uma responsabilidade só vão para a camada deles; os mistos ficam na raiz do pacote,
    na lista de desmontar;
  - entram o teste de arquitetura, o executor de mutantes e a seção da `DOCUMENTACAO.md`; o `jsonio`
    nasce com a escrita atômica.
- **F3:** a lógica dos três comandos vai para `comandos/`, com o `KIT` por parâmetro. O `atualizar` se
  parte em planejar e executar, e a checagem do escritor liga.
- **F7:** a lista de tamanho só tem dado; a raiz do pacote só tem o `__init__.py`; o teste não tem
  exceção.

## 3. Fatos dos runtimes que o desenho usa

| Fato | Fonte | Uso no plano |
|---|---|---|
| O `CLAUDE.md` importa `@caminho` relativo ao arquivo, até quatro saltos, carregado em toda sessão; import dentro do repositório não pede aprovação | code.claude.com/docs/en/memory | F6 |
| As listas dos settings se somam entre escopos, e os hooks também; não há include entre arquivos de settings; vale deny, depois ask, depois allow | code.claude.com/docs/en/settings, `permissions` e `hooks` | F3: o kit gera o próprio arquivo, porque o runtime não oferece camada para o time |
| "Sim, e não perguntar de novo" grava em `.claude/settings.local.json` no CLI; no VS Code, o card deixa escolher o arquivo; `claude mcp add --scope project` grava o `.mcp.json`; plugin de escopo project grava `enabledPlugins` no `.claude/settings.json` | code.claude.com/docs/en/settings, `permissions`, `mcp` e `plugins` | F3 |
| Hook que sai com 2 bloqueia: no UserPromptSubmit, barra e apaga o prompt; no PreToolUse, barra a ferramenta; no Stop, impede o fim. O comando roda num shell. O `python3` com arquivo ausente sai com 2 | code.claude.com/docs/en/hooks, e conferido | V1 e V6: o comando que confere a peça |
| `disabledMcpjsonServers` recusa um servidor antes de `enabledMcpjsonServers` e de `enableAllProjectMcpServers`; o `enableAllProjectMcpServers` do projeto só vale com a confiança do workspace gravada | Claude Code 2.1.334, lido no binário pelo juiz 5 | F3 |
| As chaves `_comentario*` do modelo convivem com o Claude Code | O modelo em uso hoje | F3: a chave `_prumo` da base |
| O `model` do agente é opcional e aceita alias, ID completo ou `inherit` | code.claude.com/docs/en/sub-agents | F5 |
| O plugin leva hooks, agentes, skills e MCP, mas não leva permissão; cada máquina instala e atualiza | code.claude.com/docs/en/plugins | Fora do plano (seção 2) |
| O pre-commit do kit barra `.mcp.json` e `opencode.json`, que por isso são da máquina; o `.claude/` e o `.opencode/` estão na lista padrão do que não vai ao git | `pecas/hooks/pre-commit:30-39` | F3 |
| OpenCode 1.19.5 (conferido em HOME isolado, sem rede):<br>• `agent.<nome>.model` do `opencode.json` vale para o agente de arquivo sem `model`, e o `model:` do arquivo vence o da config;<br>• `instructions` carrega o arquivo no prompt;<br>• o `.opencode/opencode.json` se mescla por cima da raiz, campo a campo;<br>• chave desconhecida é aceita e descartada;<br>• `enabled: false` desliga um servidor MCP | Juízes 1 e 5 | F3, F5 e F6 |

## 4. F0 — v1.4.1: os defeitos que travam hoje

### V6 e a classe "comando para arquivo ausente"

- **A correção, na raiz: o comando confere a peça.** No modelo, cada comando de hook e o `statusLine`
  conferem o arquivo antes de rodar:
  - aviso cuja peça falta sai com 0;
  - trava cuja peça falta sai com 2 e diz para rodar o instalar.

  Trava é a peça com o campo novo `trava` no manifesto; um teste confere que ele bate com o
  `onFailure: block` do modelo. O comando continua citando `$CLAUDE_PROJECT_DIR/<peça>`, que é o que
  o `hooks_orfaos` e o `hooks_devidos` procuram.
- **A instalação nova** com `custo` desligado fica com o `settings.json` igual ao modelo. Os 7 comandos
  não barram, e o instalar termina sem o "saiu 1". Quando o opcional liga, a peça chega e o hook já
  está ligado. O remover reconhece o arquivo, porque ele é o modelo.
- **O `hooks_orfaos`** passa a acusar só o comando que barra: o do formato antigo que cita peça `fora`
  (opcional desligado ou runtime fora). Arquivo que falta no disco não conta: a trava volta pela cópia.
  O comando novo não acusa nada. Senão, o `atualizar` sairia com 1 para sempre, que é a terceira
  regressão registrada no `1c91c81`.
- **O projeto já instalado.** O comando do formato antigo que cita peça `fora` troca para o novo, no
  formato canônico, e o resto do arquivo não muda. Em formato próprio, a saída dá as linhas, e o aviso
  segura a saída em 1 (`atualizar.py:1204-1207`), porque esse comando barra de verdade.
- **Os allows das peças ausentes ficam.** Não barram nada, e tirá-los traria de volta as regressões que
  a mensagem do `1c91c81` registra.
- **A classe.**
  - Um teste roda cada hook do modelo com a peça ausente: o aviso sai com 0; a trava sai com 2 e a
    mensagem.
  - Uma função pura confere as 768 combinações de opcionais e runtimes: nenhum comando que barra aponta
    para peça que não se instala.
  - O fluxo real (instalar, atualizar e remover) roda cada opcional sozinho, todos e nenhum. As 768
    combinações pelo fluxo real levariam uns 25 minutos por job.
  - A mutação que tira a conferência faz o teste falhar.
- **Considerada e descartada: tirar o órfão do `settings.json`,** como na v3. Regrava toda instalação
  nova e pede uma volta própria para o `statusLine`. E desligar e religar o opcional põe o hook no fim
  do arquivo, e o remover deixa de reconhecê-lo (juiz 6).

### V1, o remover

- **O que sai do `settings.json`.**
  - Tudo o que cita peça do manifesto ausente depois da remoção, inclusive a peça que já faltava antes.
  - O `statusLine` e os allows dessas peças.
  - As quatro negações `Agent(Explore)`, `Agent(Plan)`, `Agent(general-purpose)` e `Agent(claude)`, que
    só existem para rotear aos agentes do kit.
  - A regra e o evento que ficarem vazios.
- **A reescrita.**
  - O remover reescreve qualquer JSON legível; o backup guarda o formato original.
  - Arquivo ilegível: o remover não apaga a peça citada por hook que ele não consegue tirar, e diz por
    quê.
- **A ação nova `reescreve`.**
  - Roda antes de qualquer `apaga`, porque o `acoes.executar` para na primeira falha
    (`instalador/acoes.py:246-274`).
  - Entra no backup (`remover.py`, `caminhos_que_saiem`), no `_APLICA` e no `_texto` de `acoes.py`, no
    `remocao.resumo` e no `PROBLEMAS.md`.
- **O plugin core editado que fica segura o que ele usa:** o `safety-net.sh`, o `trava-pleno.py` e o
  `settings.json` com o deny. Sem eles, o plugin barra toda chamada no OpenCode (`safety-net.js:14`,
  `:61-62` e `:74-76`; `safety-net.sh:578-587` e `:640-642`).
- **Por que reescrever, mesmo com o comando novo do V6.** O aviso órfão deixa de barrar, mas o hook de
  trava órfão barra, como deve, e depois do remover não há o que instalar.
- **O teste.**
  - Remover um projeto com o `settings.json` preenchido: nenhum comando para arquivo ausente, nenhum
    deny de agente embutido, e o backup guarda o original.
  - A mutação que tira a reescrita faz o teste falhar.

### V2, o projeto só com OpenCode

- **A correção.** Um sinal novo, `runtime`, vale com qualquer runtime. Ele marca o que o plugin usa:
  - o `safety-net.sh` e o harness dele;
  - o `trava-pleno.py` e o teste dele;
  - as instâncias `settings.json` (a fonte do deny) e `safety-net.fixtures.txt`.
- **O que muda no código.**
  - `maquina.json`, `copias._vale` e `atualizar.sinais`.
  - O `respostas.detectados` (`:180-188`). Hoje ele acha o Claude pela presença do `.claude/`, que
    passa a existir também no projeto só com OpenCode. Passa a olhar uma peça de sinal `claude` sem
    opcional, tirada do manifesto. O `atualizar.sinais` usa o mesmo critério, e um caso de teste cobre o
    projeto só com OpenCode.
  - `tests/manifesto.test.py` (`:84-85`), `tests/instalar-copias.test.py`, que replica o `_vale` em
    `:72`, e `tests/atualizar.test.py`, no caso "sinal conhecido" (`:634`).
  - As pendências e o `remocao` passam sem mudança: o juiz 4 conferiu.
- **Depende do V6.** Sem o comando que confere a peça, o projeto só com OpenCode recebe 11 hooks e o
  `statusLine` órfãos, e o `atualizar` sai com 1 para sempre.
- **O projeto já instalado.**
  - Quando a trava está instalada, o `atualizar` copia as duas instâncias de sinal `runtime` que
    faltam: o `settings.json` e o `safety-net.fixtures.txt`. Sem a lista de casos, os dois harnesses
    da trava saem com 1 (`safety-net.test.sh:27`, `safety-net.test.mjs:59`). Copiar o que falta não
    sobrescreve nada.
  - Quando falta o script ou a lista, a mensagem do plugin e a do "lista ilegível" apontam o comando.
- **Considerada e descartada:** o sinal `spec` nos seis itens, só no manifesto. O juiz 4 testou e o
  efeito é o mesmo, mas `spec` quer dizer `spec/_fontes`, e o manifesto é a fonte da verdade.
- **A limitação aceita até a F3.** O `settings.json` desse projeto traz a lacuna dos comandos de
  verificação, que lá não serve.

### V3, a lacuna do inventário

- **A correção.**
  - A lacuna entra no manifesto.
  - O modelo falha fechado quando `$skill/SKILL.md` não existe ou quando o achador falha.
  - A lacuna do `verificar-template.sh` que mora só num comentário (`:60`) sai do manifesto. A lista
    que vale está fixa na `:61`, e preencher o comentário não muda nada. A F4 a torna chave, com o
    padrão do Vue.
- **A classe, nos dois sentidos.**
  - Todo `<...>` fora de comentário nos modelos de shell está declarado. Uma lista explícita guarda o
    que não é lacuna; com a regex estrita, sobram 4 achados.
  - Toda lacuna declarada aparece fora de comentário.

### V5, os comandos que só o GNU tem

- **A correção.**
  - `| sed 's#.*/##'` no lugar do `-printf '%f\n'`, nos três exemplos do inventário e no da análise.
  - O `stat -c %Y` da checagem 7B ganha a alternativa `stat -f %m`, como o `spec-acompanha:103`.
  - O `date -d '-14 days'` do `ATUALIZAR.md:374` também ganha alternativa.
- **A classe.** Um `tests/portabilidade.test.sh` reprova `find -printf`, `readlink -f`, `sed -r`,
  `grep -P`, `stat -c` e `date -d` em peça, modelo e roteiro. O uso com alternativa declarada passa.
- **A cópia que o projeto já tem.** O inventário e a análise são instâncias e não atualizam.
  - A lacuna nova do V3 aparece como pendência na cópia que ainda a tem.
  - O `-printf` e o `stat -c` que o projeto manteve dos exemplos ganham uma entrada no Passo 4 do
    `ATUALIZAR.md`, como as de `:141` e `:145`.

### Os dois casos do harness que dependem do Laravel

Os dois casos `por_raiz` escritos no `safety-net.test.sh`, perto da `:302`, usam `**/bootstrap/cache/**`.
O harness é peça, e o projeto que tirar a negação não consegue consertá-los. Os dois passam a usar uma
pasta genérica.

### O histórico dos modelos das instâncias

O V3, o V5 e o V6 mudam o modelo de três instâncias: o inventário, a análise e o `settings.json`. O
remover compara só com o modelo atual (`remocao.py:181-182`), então deixaria de reconhecer a cópia
não preenchida da v1.4.0. O `gerar-historico.py` passa a levar os modelos das instâncias (24 blobs,
179 KB no pacote), e o remover passa a comparar com qualquer versão. O histórico leva o texto do
modelo, não só o hash, porque o remover preenche o modelo antes de comparar (`remocao.py:150-171`).

### V4 fica para a F2

Há duas saídas rápidas, e as duas falham:
- Estreitar `**/storage/**` para as subpastas do Laravel enfraquece a trava no próprio Laravel, onde
  as chaves do Passport ficam em `storage/oauth-*.key`.
- Tirar a negação obriga a trocar as 9 fixtures.

A correção certa depende do stack, e o instalador ainda não o sabe. Até a F2, a nota da versão
registra o problema conhecido, o caminho manual e as 9 fixtures a trocar.

**Pronto quando:** a suíte passa no Linux e no macOS, há mutação para cada correção, o juiz conferiu (e um segundo juiz, no Sonnet, uma vez, para
calibrar o modelo do juiz: parecer de 04/12/2026, seção 9)
e o CHANGELOG está escrito.

## 5. F1 — a base

Nenhum comportamento muda nesta fase.

1. **Catálogo de dados.** Um bloco `dados` no `manifesto.json`, nome que o item 8 dá ao `maquina.json`.
   Cada chave tem:
   - tipo: texto, lista de texto ou booleano;
   - padrão e escopo (time ou máquina);
   - descrição, exemplo e destinos;
   - quando é obrigatória.

   O catálogo é a fonte única das pendências ("dado faltando"), da referência na `DOCUMENTACAO.md` e
   da validação. Cada fase fecha as chaves dela antes de começar.
2. **O `kit.json` guarda só o que é do time.**

   | Chave de hoje | Escopo | Para onde vai |
   |---|---|---|
   | Respostas (`runtimes`, `opcionais`), `git.*` (`versionar`, `liberar`, `naoversionar`, `versionar_apesar`, `ignorar`, `trava`), `modelos.claude` | Time | Fica |
   | `modelos.opencode` | Máquina | Arquivo de estado: o id depende do provedor de cada máquina, e o `opencode.json` já é da máquina |
   | `porta`, `versao`, `atualizado_em` | Máquina | Arquivo de estado: duas máquinas que atualizam dão conflito a cada pull (o juiz 1 provou) |
   | `kit` (o caminho), `anterior` e `adaptadas` | — | Já saem hoje |

   - **O arquivo de estado** é `$(git rev-parse --git-path prumo.json)`, separado por worktree, com
     uma entrada por projeto (o caminho relativo à raiz do repositório).
     - O `git config --local` foi descartado: ele vale para todas as worktrees, e num monorepo as
       chaves de dois projetos colidem.
     - Fora do git e no CI, o estado continua no `kit.json`, como hoje.
   - **A transição.** A versão nova para de gravar as chaves de máquina no `kit.json` e só as lê de lá
     quando o arquivo de estado não as tem. Não as apaga até a F7.
   - **A escrita** fica atômica (arquivo temporário e `os.replace`), com as chaves ordenadas.
   - **Quem lê essas chaves muda junto:**
     - código: o `aviso-kit.py` e o teste dele, o `atualizar`, `instalador/respostas.py:261-284`,
       `instalar.py:194-200` e `:704`, `instalador/acoes.py:51` (`SUBCHAVES`) e o
       `remocao.escolhas_efetivas` (`:128-135`; sem essa mudança, o reconhecimento dos agentes regride);
     - testes: `tests/portas.test.sh:160-172` e os casos de `tests/atualizar.test.py`;
     - textos: `DOCUMENTACAO.md:1262`, `:1578-1579` e `:1635`, e o modelo `ambiente-ia.md:211`.

     O `aviso-travas.py` lê só `runtimes` e não muda.
   - **O remover** tira a entrada do projeto do arquivo de estado e guarda os valores no backup, como
     já faz com o `core.hooksPath` (`remocao.py:239-245`, `remover.py:98-106`).
3. **Leitor de dado, como peça.** O `spec/_fontes/ler-dado.py` roda uma vez por script.
   - **O padrão chega ao projeto** num catálogo que também é peça, `spec/_fontes/catalogo.json`,
     gerado do bloco `dados` do `manifesto.json`. O `manifesto.json` não vai ao projeto, e o leitor
     precisa do padrão. Um teste do kit confere que os dois batem (juiz 7, no parecer de 04/12/2026).
   - **A chamada:** `saida=$(python3 spec/_fontes/ler-dado.py --sh <seção>) || trata; eval "$saida"`. O
     `eval "$(…)"` direto perderia o código de saída do leitor.
   - **A saída é POSIX.**
     - Lista sai como linhas ou palavras, nunca como array: cinco dos sete scripts rodam em `sh`.
     - Só o `spec-acompanha`, que é bash, recebe array.
     - O teste roda no dash.
   - **A atribuição** é `: "${VAR=valor}"`, para a variável de ambiente que o harness passa continuar
     vencendo.
   - **A regex** entra no `awk` pelo `ENVIRON`, não pelo `-v`, que interpreta as barras.
   - **Os códigos de saída:** 0, ok; 3, falta chave obrigatória, e o leitor imprime quais; 2, o
     `kit.json` está ilegível. Quem chama decide o que fazer pelo princípio 3.
4. **"Entra só com sim".** É um campo no manifesto para a peça de opcional que hoje é instância. O
   campo e as quatro regras abaixo chegam antes, na 1.5.0, com o juiz (parecer de 04/12/2026, seção 6);
   a migração fica aqui.
   - **Onde vale.** Nas quatro regras que hoje deixam a resposta pendente entrar: `copias.py:55` (com
     o `_requer_vale`, `:14-17`), o `atualizar.desligada` (`:492-498`, usado na `:709` e nos allows e
     hooks), o `pendencias._vale` (`:77-85`) e a regra de sobra (`:189-204`).
   - **A migração.** Só preenche a resposta pendente quando a instância está presente, e então grava
     `true`. Nunca grava `false`: isso decidiria pelo usuário e calaria o "decida o opcional"
     (`pendencias.py:171-174`).
5. **O remover e o dado.** O `kit.json` que tem dado do projeto, além das respostas, fica, e a saída
   diz.
6. **Testes de comportamento antes da troca** (juiz 2):
   - fixtures de árvore para o `find` do `verificar-comentarios.sh` e do `verificar-template.sh`;
   - teste de comportamento do `backup.sh` e do `verificar-inventario.sh`, que hoje não têm nenhum;
   - a receita sintética de preenchimento nas formas que o `COMO-REPLICAR.md` produz (bloco apagado,
     um `conferir` por categoria, checagem desligada). Os valores levam espaço, aspas, `$` e curinga.
7. **Governança.** O `tests/manifesto.test.py` reprova instância nova. Remendo novo de `settings.json`
   não entra mais, salvo para corrigir defeito: espera a F3.

8. **O código no lugar, como primeira tarefa** (seção 2, "O código do prumo"). A troca de nomes da
   tabela, menos a dos comandos (F3), vai num commit só, com a prova da regra 9. Ordem nova (04/12/2026):
   a troca de nomes vem depois das frentes A e B, e o teste de arquitetura chega antes, com a frente B
   ([041226-5](041226-5-componentes-do-atualizar.md)). Os módulos de uma responsabilidade só vão para a
   camada deles, e os mistos ficam na lista de desmontar. Entram o `tests/arquitetura.test.py`, o
   executor de mutantes e a convenção na `DOCUMENTACAO.md`; o `jsonio` nasce com a escrita atômica.

**Pronto quando:** a suíte passa; há mutação nos códigos do leitor, na escrita atômica, no arquivo de
estado e no "entra só com sim"; a matriz não muda; o teste de arquitetura passa; e a instalação
de antes e a de depois da troca de nomes são iguais.

## 6. F2 — predefinições por stack e fixtures em camadas (V4)

1. **Predefinições.** O que é de um stack sai do modelo genérico e vai para
   `pecas/predefinicoes/<stack>.json`, com histórico, como as peças.
   - **Laravel.**
     - Traz as cinco negações, o servidor `laravel-boost` (com o caminho do `artisan` relativo,
       `laravel.artisan`) e os exemplos de checagem do inventário e da análise.
     - O sinal é `laravel/framework` num `composer.json` ou um `artisan`. Na dúvida, o instalador
       compõe com Laravel, porque isso só soma proteção.
     - O AdonisJS também usa `database/seeders` e `database/factories`. A predefinição dele entra
       quando houver projeto.
   - **Vue.** As marcas e as globais do template e a checagem de rota do inventário (vue-router).
     O sinal é `vue` no `package.json`, inclusive em subpasta, e o Nuxt conta.
   - **Genérica.** Só o universal. O `vendor/**` fica nela: PHP, Go e Ruby usam a pasta, e não ler
     código de terceiro vale para todos.
2. **Detecção e registro.**
   - O instalador detecta o stack, a IA confirma, e o stack vai ao `kit.json` (`stack`, escopo time).
   - Na instalação, o instalador compõe as instâncias (`settings.json`, `.mcp.json` e `opencode.json`)
     com a predefinição, numa ordem fixa.
   - Se a IA corrige o stack depois, o instalador recompõe a instância que ainda está igual à
     composição.
   - O caminho absoluto do `artisan`, no arquivo da máquina, o instalador preenche sozinho. É uma
     lacuna a menos.
3. **Projeto existente.**
   - Nada muda nos arquivos dele nesta fase.
   - O `atualizar` detecta e grava o stack, e avisa nos dois sentidos: projeto sem Laravel com as
     negações do Laravel, e `stack` Laravel sem elas. Tirar é decisão do projeto (princípio 2).
   - O remover reconhece a instância composta. Para isso, troca de volta o caminho do `artisan`, usa o
     histórico da predefinição e segue a mesma ordem de composição.
4. **Fixtures em camadas, sem sintaxe de condição.** Os juízes 1, 2 e 4 bloqueavam aqui.
   - **Os casos do kit** viram peça e rodam contra uma lista de referência fixa: uma cópia temporária
     do `settings.json` com o deny genérico mais o da predefinição Laravel. O `conf_caso` já faz o
     mesmo com o conf. Assim, nenhum caso do kit depende do deny do projeto.
     - O bloco `{REPO}` e os casos de Edit e Write, que o juiz confere juntos (`safety-net.sh:576-587`),
       passam sem regra nova.
     - Os 4 casos que dependem do conf rodam nos estados fixos do `conf_caso`.
   - **A lista do projeto se prova por casos gerados**, um por padrão do deny efetivo. Isso inclui as
     pastas de build, que hoje não têm caso nenhum.
   - **Os casos do projeto** ficam em `spec/_fontes/projeto/safety-net.casos.txt` e rodam contra o
     `settings.json` e o conf reais. A linha com o mesmo comando de um caso do kit sobrepõe esse caso,
     e o harness mostra a sobreposição.
   - **Os dois harnesses**, o de shell e o do OpenCode, leem as três fontes.
   - **No CI do kit**, o harness roda contra a referência, e uma rodada roda na instalação composta com
     a predefinição Laravel. Sem isso, os casos do Laravel nunca rodariam no CI (`testar.sh:16`).
   - **A migração:**
     - a linha da cópia igual a uma de alguma versão do kit sai, porque vem pela peça;
     - a linha que nenhuma versão teve vai para o arquivo do projeto;
     - o caso do kit que o projeto trocou de BLOQUEIA para PASSA vira sobreposição.
5. **Dado fora do lugar.**
   - **O `safety-net.conf`** sai de `.claude/hooks/` e vira chave do `kit.json`:
     `trava.banco_nasce_de_migration`, a única calibração de hoje (`safety-net.sh:784` e `:985`).
     - Ligar a chave afrouxa a trava do time, então ela segue a regra do `claude.liberar` (princípio 2
       e decisão 5).
     - A trava lê a chave como dado, numa leitura de JSON como a do deny (`safety-net.sh:687`). O
       `kit.json` ilegível vale a trava inteira.
     - O conf antigo se lê como `CHAVE=0|1`, só quando o `kit.json` não tem a chave, e nunca mais se
       executa. Hoje o `. "$CONF"` (`safety-net.sh:23-24`) executa o arquivo.
   - **O `precos.json`** vai de `.claude/` para `spec/_fontes/projeto/`.
     - A raiz se calcula pelo `CLAUDE_PROJECT_DIR`, porque o `resolve()` e o `abspath` dão raízes
       diferentes quando o `.claude/` é link.
     - Leem ou escrevem o arquivo: `statusline.py:33`, `aviso-contexto.py:29-32`, o `aviso-consumo.py`,
       o `medir-consumo.py`, `pendencias.py:34-66` e `:181-184`, `atualizar.py:208-216` e
       `:1233-1236`, `instalar.py:490` e `:847`, a skill `consumo` (`:25-41`, que escreve), o
       `PROBLEMAS.md` com o `problemas.py`, o `gerar-demonstracoes.py`, os documentos e os testes.
   - A migração leva a chave do conf ao `kit.json` e move o `precos.json`, com backup.

**O que muda no código.**
- **Os modelos:** `pecas/claude/settings.json` sem o Laravel e `pecas/mcp/*` sem o `laravel-boost`;
  `pecas/predefinicoes/` é nova.
- **O manifesto e o instalador:** `manifesto.json`; `instalar.py` e os módulos de perguntas, respostas,
  ações, pendências e remoção.
- **O `atualizar.py`:** a detecção, a migração das fixtures e a troca de lugar dos dois arquivos.
- **A trava:** o `safety-net.sh`, que passa a ler a calibração do `kit.json`, os dois harnesses, as fixtures e o
  `testar.sh`.
- **Quem lê o `precos.json`:** a lista do item 5.
- **Os testes** de instalação, de sobras do safety-net, do instalador, de remoção e do atualizar.
- **Os documentos:**
  - `COMO-REPLICAR.md`, `ATUALIZAR.md`, `DOCUMENTACAO.md` e o CHANGELOG;
  - a pergunta "Meu projeto não é Laravel" no `README.md` (`:209-216`), porque o deny passa a seguir
    o stack;
  - o `docs/LEIA-ME.md`.

**Pronto quando:**
- a instalação Laravel e a não Laravel passam com os dois harnesses verdes, sem caso pulado;
- o projeto Laravel existente atualiza sem perder negação;
- o projeto Go existente recebe o aviso, e nada some;
- há mutação: um caso de deny gerado que falta, ou o conf executado de novo, faz o teste falhar.

## 7. F3 — configuração gerada

**Arquivos.**
- O `.claude/settings.json`, gerado do dado do time.
  - Vai ao git só com o `kit.json` junto, porque o gerado acompanha a fonte. Sem isso, duas máquinas
    com dados diferentes alternam o arquivo a cada commit (juiz 6).
  - O caminho é o `git.versionar_apesar: [".claude/settings.json"]`, e o exclude deixa passar só esse
    arquivo. O `git.liberar` do `.claude/` levaria também o `settings.local.json`, que pode ter segredo.
  - No clone novo, antes do instalar, o comando que confere a peça (V6) impede que o aviso barre, e a
    trava barra com a mensagem do instalar.
- O `.mcp.json` e o `opencode.json`, que são da máquina.
- O `.claude/settings.local.json` deixa de ser do kit.

**O alvo.** O alvo é a soma do modelo do kit, da predefinição do stack e do dado do time, menos o
`liberar`. O kit preenche nele os fatos da máquina: o caminho absoluto do `artisan` e os modelos do
OpenCode. A forma de cada arquivo e de cada entrada mora no manifesto, não no código.

**A base no arquivo.** Cada arquivo gerado leva uma chave `_prumo` com duas coisas:
- a versão do kit que o gerou;
- para cada identidade do alvo daquela geração, o hash do valor do alvo, esteja a entrada no arquivo
  ou não, com esse valor ou com outro. Gravar só o que foi parar no arquivo faria o que alguém tirou
  ou mudou à mão voltar na segunda atualização (juiz 6).

O hash é do JSON canônico, com as chaves ordenadas. A `_prumo` malformada, ou com marca de conflito
de merge, vale como sem base.

O Claude Code convive com chaves que começam por `_` (o modelo já usa `_comentario*`). O OpenCode
1.19.5 aceita e descarta chave desconhecida. Os dois runtimes também escrevem nesses arquivos: o card
de permissão, o `claude mcp add` e o plugin de escopo project. **O primeiro passo da F3** confere, na
versão em uso, que essa escrita preserva a `_prumo`. O caso sem base não tira nada, mas devolve o que
o projeto tirou à mão. Por isso, se um runtime não preservar a chave, a base daquele arquivo vai para
o arquivo de estado da máquina.

**As regras, entrada por entrada.**

| Na base | No arquivo | No alvo | Resultado |
|---|---|---|---|
| Sim, e o valor do arquivo bate com o hash | Sim | Sim | Atualiza para o alvo |
| Sim, e o valor do arquivo bate com o hash | Sim | Não | Sai: o kit ou o time tirou. Deny, ask e hook de trava só saem pelo `claude.liberar`; fora dele, ficam e vão ao `claude.extras`, com aviso |
| Sim | Não | Sim | Alguém tirou à mão. A entrada comum fica fora, e a saída propõe o `liberar`. Deny, ask e hook de trava voltam, com aviso de que liberar é edição do `kit.json` |
| Sim | Não | Não | Os dois tiraram: fica fora |
| Sim, e o valor mudou | Sim | — | Alguém mudou à mão: fica o valor do arquivo. No `settings.json`, a saída propõe subir ao time. Campo forçado volta ao do kit |
| Não | Sim | Sim | Com o valor do alvo, entra na base. Com outro valor, vale a linha de cima |
| Não | Sim | Não | Estrangeira: fica. No `settings.json`, a saída propõe subir ao time |
| Não | Não | Sim | Nova: entra |

- **Sem base**, na primeira geração depois da migração ou com a chave apagada:
  - a entrada cujo valor bate com o de alguma versão do modelo conta como base e atualiza. Sem isso, o
    valor velho do kit ficaria como se fosse da mão, e a saída ainda o proporia ao time (juiz 6);
  - a entrada do alvo que falta no arquivo entra, e nada se infere como remoção. A saída lista o que
    voltou, para o projeto decidir o `liberar`.
- **Peça fora do manifesto efetivo:** a entrada que a executa (hook e `statusLine`) sai, de qualquer
  origem, inclusive o `claude.extras`. Deny e ask que a citam ficam, pelo princípio 2. A peça de trava
  que falta no disco volta pela cópia.
- **Kit mais velho que o `_prumo`:** se o arquivo foi gerado por versão mais nova, o kit só avisa e não
  reconcilia. A versão se compara pela tag; o clone fora de tag conta como a tag anterior.

**As identidades.**

| Entrada | Identidade | Valor |
|---|---|---|
| `permissions.allow`, `deny` e `ask`, e `additionalDirectories` | O item; no allow, com a cobertura do `cobre` de hoje | — |
| Hook | Evento mais peça citada; um teste de manifesto garante o par único no modelo. Com mais de uma entrada do mesmo par no arquivo, a do kit é a que bate com a base; se nenhuma bate, vale a regra do valor mudado | Matcher e comando |
| Hook de trava (campo `trava` da peça, da F0) | Igual | Piso: presente, com o `onFailure: block` e com todas as alternativas do matcher do kit no matcher do arquivo. Ampliar o matcher é soma e fica (juiz 6) |
| Servidor MCP | O nome | O objeto inteiro |
| `statusLine` | — | O objeto inteiro |
| Mapa que o runtime junta por chave: `env`, `enabledPlugins`, `extraKnownMarketplaces` | A chave interna | O valor |
| `attribution` e `_comentario*` | — | Forçado: vale o do kit |
| Outro escalar ou mapa | A chave | O valor |

**Subir ao time, só no `settings.json`.**
- **A confirmação.** No terminal, o `atualizar` pergunta antes de subir. Fora dele, a entrada fica no
  arquivo, e a saída diz como subir: editando o `kit.json`.
- **O que nunca sobe sozinho.** A remoção de deny, de ask e de hook de trava.
- **Segredo nunca sobe.** A base é a regra do Claude Code:
  `(^|_)(TOKEN|KEY|SECRET|PASSWORD|PASSWD|PASSPHRASE|CREDENTIALS?|AUTH|COOKIE|BEARER|SESSION)(_|$)` no
  nome e `://usuario:senha@` no valor. O kit soma:
  - a comparação sem caixa e com camelCase (`apiKey`, `accessToken`, `clientSecret`);
  - `*_HEADERS`, e `headers` e `args` com `--api-key` ou `--token`;
  - a varredura do texto de allow, ask e deny e do comando de hook: `Bearer`, `-p<senha>`,
    `NOME=valor` com nome de segredo e os prefixos de token conhecidos (`ghp_`, `sk-`, `xox`).

  Na dúvida, a entrada fica no arquivo.
- **O `env`** sobe só com `${VAR}`.
- **O que fica no arquivo:** caminho absoluto, `apiKeyHelper` e `additionalDirectories`.

**Nos arquivos da máquina** (`.mcp.json` e `opencode.json`):
- O valor mudado e a entrada estrangeira ficam no lugar e nunca sobem.
- O servidor do dado que alguém não quer numa máquina se desliga no escopo pessoal:
  - no Claude Code, `disabledMcpjsonServers` no `settings.local.json`;
  - no OpenCode, `enabled: false` no `.opencode/opencode.json`, que é pessoal por padrão.

**O dado do time.**

| Chave | O que é |
|---|---|
| `claude.pastas_de_build` | Gera as três negações por pasta; hoje é o marcador `__FRONT_BUILD_DIRS__` |
| `claude.comandos_de_verificacao` | Gera os allows; hoje é o `__COMANDOS_DE_VERIFICACAO__` |
| `claude.extras` | O que o time somou ou mudou |
| `claude.liberar` | O que o time tirou |
| `mcp.servidores` | Os servidores que o time soma à predefinição; guarda só o desvio |
| `mcp.liberar` | Os servidores da predefinição que o time tira |
| `laravel.artisan` | O caminho relativo do `artisan` |

**Migração, na primeira atualização.**
- **O que sobe ao `kit.json`.** O kit levanta o que preencheu os marcadores e o que o projeto somou ao
  `settings.json`, aplicando a regra de segredo. O diagnóstico mostra tudo antes de gravar.
- **Do `.mcp.json`, só o nome dos servidores do kit ou da predefinição.** A configuração nunca sobe,
  porque pode ter caminho e segredo da máquina. O servidor do kit que falta numa máquina vira
  desligamento pessoal naquela máquina, e não `mcp.liberar`.
- **A entrada do kit que falta no arquivo volta.** Sem base, nada se infere como remoção. A saída lista
  essas entradas para o projeto decidir.
- **As negações do Laravel num projeto sem Laravel** ficam como extra do time, com o aviso da F2.

**O `settings.local.json` passa a ser da pessoa.**
- O kit para de pôr permissão nele. O `atualizar` e o remover tiram os allows do Chrome que o kit
  punha, reconhecidos por qualquer versão, e apagam o arquivo se ele ficar vazio.
- Ali o kit só escreve dado da máquina, entrada por entrada: o `enabledMcpjsonServers` com os
  servidores do alvo do `.mcp.json`, e o `disabledMcpjsonServers` do servidor que a máquina desliga.
  O primeiro continua porque, sem a confiança do workspace gravada, o `enableAllProjectMcpServers` do
  projeto não vale.
- Os allows do Chrome passam ao alvo do `settings.json` quando o servidor está no alvo do `.mcp.json`.

**A trava passa a ler também o deny do `settings.local.json`.**
- É soma, numa leitura separada.
- O local ilegível dá aviso e vale só o `settings.json`, como hoje. Uma leitura única não serviria: o
  juiz zera as listas em qualquer exceção (`safety-net.sh:578-587`), e lista vazia barra toda leitura
  (`:640-642`).
- Tem mutação e juiz, como toda mudança na trava.

**Escrita.**
- O kit escreve no formato canônico, com backup.
- Arquivo ilegível ou JSONC não se reescreve: a saída dá as linhas, a versão se grava assim mesmo, e
  o código de saída não vai a 1. Como no V6, só o comando que barra segura o 1. Fica o teste de
  `tests/instalar-acoes.test.py` que protege o `opencode.json` ilegível.
- O `settings.json` versionado em formato próprio ganha um diff de reformatação uma única vez,
  anunciado na nota da versão.

**As três regressões da ponte de hoje, cada uma com um caso de teste.**
1. **O remover reconhece a instalação nova.** A instalação nova é o alvo com a base, e todo o alvo é
   do kit.
2. **O opcional decidido depois.** A mesma volta do `atualizar` que copia a peça acerta a entrada. A
   peça que volta traz as entradas dela, porque a entrada ausente da base é nova.
3. **O formato próprio.** A saída não fica presa em 1.

**Sai do código.**
- A ponte inteira, inclusive a parte do V6: `atribuicao`, `hooks_orfaos`, `hooks_devidos`, `ligar_hooks`,
  `allows_devidos`, `acertar_allows`, e os ajudantes que a reconciliação não reusar.
- A parte do `opencode.json` em `instalador/modelos.py` (`com_modelos_opencode`).
- O `instancia_apagavel` para esses arquivos.

**Remover.**
- Tira as entradas do kit e da predefinição, e as que citam peça apagada.
- Os extras do projeto ficam ("O que você editou fica", `remover.py:325`).
- Apaga o arquivo quando sobra só o `_prumo`.
- O backup leva o que ele reescreve.

**Testes.**
- cada linha da tabela de regras e cada forma da tabela de identidades;
- os cenários dos simuladores dos juízes 5 e 6 (S1 a S11 e Sa a Sg), como casos;
- o teste de duas voltas: o que se tirou ou mudou à mão continua assim na segunda atualização;
- o clone novo com o `settings.json` versionado, antes do instalar;
- a entrada que a CLI escreve;
- o segredo recusado;
- as três regressões;
- o kit mais velho que só avisa;
- a matriz a partir de cada tag;
- a equipe com versões misturadas: a versão velha preserva a chave desconhecida
  (`atualizar.py:1236-1259`, `acoes.py:147-148`).

**O que muda no código.** Os consumidores da família B no apêndice, mais o `remover.py` e o
`pecas/spec/consumo/SKILL.md`. O passo do parecer de hoje passa a ler o gerado.

**Risco.** É a fase maior, e a de maior risco. A tabela de forma é dado, cada regra tem um caso, e a
ponte de hoje só sai quando a matriz passa.

**O código** (seção 2, "O código do prumo"). A lógica dos três comandos vai para `prumo/comandos/`,
com o `KIT` por parâmetro. O `atualizar` se parte em planejar e executar, e o projeto passa a ser
escrito só pelo `acoes`. A checagem do escritor, no teste de arquitetura, liga aqui.

## 8. F4 — os sete scripts viram peça

| Script | Dado (`kit.json`) | Extensão (`spec/_fontes/projeto/`) | Extração | Prova |
|---|---|---|---|---|
| `verificar-entrega.sh` | As seis de hoje: `entrega.lint`, `entrega.lint_pastas`, `entrega.lint_extensoes`, `entrega.formatador`, `entrega.formatador_pastas` e `entrega.formatador_extensoes`. O vazio de cada uma vale como hoje: em `lint_pastas` pula o lint; em `formatador_pastas` tira o filtro | `entrega.sh`: a etapa a mais do projeto, que roda depois das do kit e reprova como elas | O bloco de atribuições, pela posição | Ida e volta; e o harness de hoje (221 casos) roda sem mudança contra a peça, com as variáveis `ENTREGA_*` |
| `spec-acompanha` | `spec.gatilhos`: lista de texto, na forma de hoje | — | O próprio bash avalia o bloco `GATILHOS` | Ida e volta pelo valor avaliado (o mesmo array) e o resto byte a byte |
| `backup.sh` | `backup.extra` e `backup.tirar`, só o desvio do padrão; a camada vem das escolhas de git | — | `CAMADA` igual ao padrão, ou vazio com a camada versionada: nada a gravar. Senão, a diferença | Ida e volta |
| `verificar-comentarios.sh` | `comentarios.caminhos`, `comentarios.extensoes` e `comentarios.teto_docblock` (padrão 8) | — | Pela posição: o `caminhos=` e a lista de `-name` do `find` | Ida e volta |
| `verificar-template.sh` | `template.caminho`, `template.extensao`, `template.globais`, `template.marcas` (o padrão vem da predefinição Vue) e `template.checagem_valor` (booleano) | — | Pela posição: as atribuições, a alternância do `awk` e as marcas. A checagem 2 apagada vira `false` | Ida e volta |
| `verificar-documentacao.sh` | `documentacao.dev`, `documentacao.uso` e os escalares de cada bloco; vazio desliga o bloco | `documentacao.sh`: as chamadas `conferir_numero` | As atribuições e as chamadas com continuação de linha; bloco apagado vira chave vazia | Ida e volta |
| `verificar-inventario.sh` | `inventario.skill` (o V3), `inventario.secao_de_rotas`, `inventario.arquivo_de_rotas` e `inventario.padrao_de_rota` (o padrão vem da predefinição Vue) | `inventario.sh`: as chamadas `conferir` | As atribuições e as chamadas `conferir` | Ida e volta |

Nenhuma chave é lista de objetos. O verificador de comentários não ganha chave de estilo de comentário:
o opcional já diz que ele só serve onde o código tem docblock e `//`.

**A prova.**
- **No CI do kit, o teste de ouro.** Para cada script, comparam-se dois lados com o mesmo dado: o modelo
  antigo preenchido pela receita da F1 e a peça nova lendo do `kit.json`. O dado inclui valores com
  espaço, aspas, `$` e curinga. Os dois têm que dar a mesma saída e o mesmo código nas árvores de
  fixture.
- **No projeto, a troca automática pede a ida e volta.** O modelo daquela versão, preenchido com o dado
  e a extensão extraídos, tem que reproduzir a cópia. Junto com o teste de ouro, isso prova que a peça
  faz o mesmo que a cópia, para qualquer entrada.
- **Rodar as duas na árvore de hoje não prova.** A cópia com a lista de globais e a peça sem ela dão a
  mesma saída, o mesmo código e as mesmas chamadas, até o primeiro `$route` (juiz 6). Por isso saiu a
  troca por registro da v3.
- **Sem ida e volta, a cópia vai ao estado novo `portar`,** com roteiro próprio no `PROBLEMAS.md`.
  - O nome `migrar` não serve: hoje ele é a cópia que se atualiza sozinha e não para o grupo
    (`atualizar.py:19`, `:730`, `:856-858`).
  - A IA completa o dado e a extensão. Nos quatro verificadores, que só leem, ela roda a cópia e a peça
    na árvore e mostra as duas saídas. A troca pede confirmação, com a diferença do dado na tela.
  - O `atualizar` nunca executa código do projeto.
  - `portar` não para o grupo, não segura a versão e não muda o código de saída. Fica fora do
    `pendente` e dos avisos, que seguram os dois (`atualizar.py:1242` e `:1273`): é trabalho do
    agente, como o preço que falta hoje. A cópia velha segue funcionando como hoje.
- Nunca há troca por `--aceitar` com valor não extraído.

**O inventário ganha opcional.**
- O opcional diz "só onde existe a skill de inventário"; o agente decide, e a peça entra só com sim.
- **A migração.**
  - A cópia preenchida vira peça, com a resposta `true`.
  - A cópia sem preencher, igual a alguma versão do modelo, é do kit e sai.
  - A resposta pendente fica pendente.
- Sem isso, o inventário, que hoje passa vazio com saída 0, ficaria vermelho para quem nunca o
  configurou: no portão e no pre-push da branch de release (`pre-push:17-21` e `:66-92`).

**Grupos.** Cada script fica num grupo próprio. Hoje, um grupo com uma peça parada para inteiro
(`atualizar.py:841`), e o grupo `verificadores` tem peças `core`. Os harnesses `core` aceitam as duas
formas durante a transição:
- o `verificar.test.sh`, que extrai funções do `verificar-documentacao.sh`;
- o `versionamento.test.sh`, que reescreve o bloco `GATILHOS`.

**Casos de cada script.**
- **Onde a peça roda.** No mesmo caminho da instância, em `spec/_fontes/`: os quatro verificadores
  tiram a raiz do próprio caminho (`verificar-template.sh:30`).
- **`backup.sh`.**
  - O `--tudo` serve ao Passo 1 do `ATUALIZAR.md`, que roda o backup do kit (juiz 2, B1). Ele ignora o
    dado e não chama o leitor, porque no Passo 1 o projeto pode ser anterior à F1.
  - Com o `kit.json` ausente ou ilegível, a camada sai cheia: no backup, errar é levar mais.
- **`spec-acompanha`.**
  - Gatilho ausente vale `[]`, e o script sai com 0.
  - Com o `kit.json` ilegível, sai com 0 e um aviso (princípio 3).
  - O `MOTIVO_MINIMO` continua uma constante do kit.
- **Comandos no dado e na extensão.** Rodam com a mesma confiança que o código da instância tem hoje,
  e a documentação diz isso.

**Docs.**
- O `ATUALIZAR.md` perde os Passos 2 e 4 desses sete.
- No `COMO-REPLICAR.md`, as lacunas viram chaves do catálogo e arquivos de extensão.
- O `PROBLEMAS.md` ganha o roteiro `portar`.
- `DOCUMENTACAO.md` e CHANGELOG.

## 9. F5 — agentes gerados

- **O gerado.** É o modelo do kit com os marcadores trocados pelo dado: `projeto.nome`,
  `projeto.skill_inventario` e `projeto.skill_qa`. O `tools:` deriva dos servidores do dado; hoje a
  lista `mcp__*` do pleno acompanha o `.mcp.json` à mão (juiz 1).
- **O modelo.**
  - No Claude, cada agente tem uma chave (`modelos.claude.<agente>`), com o papel como padrão. Assim,
    o mecanico em haiku e o levantamento em sonnet podem conviver, como hoje (juiz 2).
  - No OpenCode, o arquivo do agente sai sem a linha `model:`, porque a do arquivo vence a da config
    (juiz 5). O modelo vai para o `opencode.json` da máquina (`agent.<nome>.model`), e o agente fica
    igual em toda máquina.
- **O reconhecimento é pela posição dos marcadores.** O arquivo que bate com o modelo de alguma
  versão, com qualquer valor nos marcadores, é gerado, e o kit o regera com o dado atual. Mudar o
  `projeto.nome` não deixa os sete agentes `editada`.
- **Os estados.**
  - Gerado igual ao atual: `ok`.
  - Gerado de outro modelo ou de outro dado: `defasada`, e o kit regera.
  - Outro: `editada`. No `--etapa modelos`, o agente editado só troca a linha `model:`, como hoje faz
    o `trocar_model`.
- **Agente que a pessoa criou.** Os dois runtimes criam agentes. Esse é estrangeiro, e o kit não toca.
- **Remover.** O gerado de qualquer versão sai. O editado fica, e a saída diz.
- **Testes.**
  - o reconhecimento com o nome do projeto mudado;
  - a precedência do OpenCode;
  - o `--etapa modelos` no agente editado;
  - mutação em cada um.
- **Docs.** As linhas dos agentes no `COMO-REPLICAR.md`, a `DOCUMENTACAO.md` e o CHANGELOG.

## 10. F6 — textos mistos e o texto do kit no conhecimento do projeto

- **`spec-analyze`.**
  - Vira peça, mais um arquivo `spec/_fontes/projeto/analise.md`.
  - A base são todas as versões do modelo: a v1.0.0 e a v1.2.0 diferem da atual na troca de "onda"
    por "etapa".
  - Quando a cópia bate com alguma versão fora das lacunas, a migração é pela posição delas. Senão, a
    cópia vai a `portar`.
- **`feature.md`.**
  - A cópia que difere do modelo só no exemplo carrega os perfis reais do projeto. É o que o
    `COMO-REPLICAR.md:335` manda fazer, e o `ATUALIZAR.md:156` trata o arquivo assim.
  - Por isso ela vai a `portar`. A IA leva os perfis para `## Perfis`, no `spec/produto.md`, e a troca
    só acontece quando o bloco da cópia aparece lá.
  - Outra diferença vira `editada`.
- **O texto do kit no `CLAUDE.md`.**
  - As regras do kit vão para uma peça, `spec/_fontes/regras-kit.md`, com uma linha `@` própria no
    `CLAUDE.md`.
  - A medição da operação, que é do projeto, vai para `spec/_fontes/projeto/operacao.md`, também com
    uma linha `@` própria. Se a peça importasse a medição, seria um segundo nível de import, que o teto
    não conta.
  - A migração tira o texto do `CLAUDE.md` **antes** de pôr os `@`. O `verificar-preambulo.sh` soma o
    `CLAUDE.md` e os imports no teto de 6144 bytes; com o texto em dobro, a 5ª etapa ficaria vermelha.
  - O `verificar-preambulo.sh` ganha uma conferência: todo `@` do `CLAUDE.md` aponta para arquivo que
    existe. Hoje o import para arquivo ausente some calado da conta (`:81`). É soma.
  - O `AGENTS.md` é link para o `CLAUDE.md`, e o OpenCode não segue `@`. No OpenCode, os dois arquivos
    entram pelo `instructions` do `opencode.json` da máquina, gerado na F3.
- **"Quem executa".**
  - A tabela mora no `spec/roteamento.md`, que é arquivo do projeto (no modelo, `roteamento.md:29-31`).
  - Ela vai para um gerado próprio, feito a partir dos opcionais e citado pelo `roteamento.md`.
  - A migração tira a tabela do `roteamento.md` quando ela é igual a alguma versão do modelo. Senão, o
    arquivo vai a `portar`.
- **O resto do Passo 2.** Cada conferência que sobrar vira peça ou nota da versão.
- **Testes.**
  - o teto com dois imports;
  - o import ausente que reprova;
  - o `instructions` no OpenCode;
  - os perfis levados antes da troca;
  - mutação em cada um.
- **Docs.** `COMO-REPLICAR.md`, `ATUALIZAR.md`, `DOCUMENTACAO.md` e o CHANGELOG.

## 11. F7 — limpeza e prova final

- **O código que sai.** O que a reconciliação e o gerado substituíram. Os migradores ficam até a
  próxima versão maior, porque trabalham pelo estado do arquivo e servem a quem pula versões. As chaves
  de máquina antigas saem do `kit.json`.
- **A matriz.** Projeto em cada tag lançada (v1.0.0, v1.2.0, v1.3.0, v1.4.0, v1.4.1, v1.5.0 e a de cada fase),
  pelo clone e pelo pacote, no Linux (3.8 e 3.12) e no macOS.
- **O ensaio.** Numa cópia de um projeto real do dono, fora do kit. Nada do projeto entra no kit.
- **Os indicadores** da seção 14, medidos.
- **O código.** A lista de tamanho só tem dado, a raiz do pacote só tem o `__init__.py`, e o teste de
  arquitetura não tem exceção.

## 12. Riscos e a guarda

- **Em cada fase:** mutação, juiz de regressão antes do commit e a matriz.
- **Nada se perde:** é o princípio 1.
- **Projeto que pula versões:** os migradores trabalham pelo estado do arquivo, não pelo número da
  versão.
- **Equipe com versões misturadas.**
  - A versão velha preserva a chave desconhecida do `kit.json`.
  - A máquina anterior à F1 continua gravando as chaves de máquina no `kit.json` até atualizar. A nota
    da F1 pede para atualizar todas, e a F7 só apaga essas chaves quando a versão mínima suportada já
    não as grava.
  - O kit mais velho que o arquivo gerado só avisa.
- **Lógica própria numa instância, além do dado.** A cópia vai a `portar`, com a diferença na saída. O
  caminho é uma chave nova no catálogo, uma extensão do projeto ou uma mudança no kit, nunca fork de
  peça `core`.
- **Runtime que reescreve o arquivo gerado sem a `_prumo`:** o primeiro passo da F3 confere. Se
  acontecer, a base daquele arquivo vai para o arquivo de estado.
- **OpenCode 1.x:** nenhum fato da documentação da V2 entra no código sem conferência na 1.19.5.
- **Worktree:** o estado da máquina é separado por worktree. Com o `.claude/` fora do git, a worktree
  nova nasce sem ele, e o `atualizar --aplicar` gera tudo do `kit.json`.

## 13. Decisões

**Do dono, aprovadas em 04/12/2026, todas pela recomendação:**
1. **Soltar a F0 já, como v1.4.1.** Recomendado: o V6 e o V2 barram projeto em uso hoje, e o V1 barra
   o projeto depois do remover.
2. **A cadência.** Uma versão menor por fase (recomendado), ou da F1 à F7 numa v2.0.0.
3. **As predefinições da F2.** Recomendado: a genérica, a Laravel e a Vue, porque a Vue sustenta o
   template e a rota do inventário na F4. Ou outras.
4. **O que a pessoa e a CLI escrevem no `settings.json` é da pessoa ou do time?** Recomendado: da
   pessoa, até alguém subir com confirmação. Com o `.claude/` fora do git, o card "project" de um dev
   hoje já vale só para ele.
5. **Quem pode afrouxar a trava para o time pelo git?** Afrouxar é tirar deny, ask ou hook de trava
   (`claude.liberar`) ou ligar uma calibração da trava (hoje o `safety-net.conf`). Recomendado:
   - as duas viram chaves do `kit.json`, escritas só à mão ou pelo fluxo confirmado no terminal, nunca
     por inferência;
   - uma vez escritas, valem em toda máquina sem perguntar de novo;
   - a máquina que as recebe pelo pull vê um aviso.

   A alternativa é deixar a calibração só na máquina, fora do git.
6. **Push, merge e tag** de cada fase: ficam com o dono, fase a fase.

Com a ordem do parecer de 04/12/2026, a versão do juiz é a 1.5.0, e cada fase seguinte sobe uma versão
menor (tabela do resumo).

**Delegadas, pela recomendação, e registradas aqui:**
- **Onde mora o que é do projeto.** Um `kit.json` para os valores e uma pasta `spec/_fontes/projeto/`
  para o que é texto ou código do projeto. Nada do projeto em `.claude/`.
- **A base no próprio arquivo gerado** (`_prumo`). Ela guarda o alvo inteiro da última geração e
  reconcilia em três vias. O primeiro passo da F3 confere que os runtimes preservam a chave; se não
  preservarem, a base vai para o arquivo de estado.
- **O comando de hook que confere a peça** (V6): o aviso sai com 0, e a trava barra.
- **O `settings.json` vai ao git só com o `kit.json`**, pelo `git.versionar_apesar`.
- **O leitor.** Em `python3`, chamado uma vez por script, com saída POSIX. Os scripts não se reescrevem
  em Python.
- **O portão** fica com as seis chaves de hoje; o monorepo entra depois, como chave adicional.
- **O estado da máquina** num arquivo em `--git-path`, com uma entrada por projeto.
- **O estado novo `portar`**, separado do `migrar`.
- **A troca automática só com ida e volta.** Sem ela, `portar`, com confirmação.
- **O inventário com opcional**, que preserva o comportamento de hoje.
- **O sinal `runtime`** para o que o plugin usa.
- **Fora do plano:** plugin do Claude Code, JSONC, CLI `prumo dado` e parser genérico de bash.
- **A ponte de hoje.** O commit `1c91c81` fica como ponte e sai na F3.
- **O código e os nomes** (seção 2): o pacote `prumo/`, o `manifesto.json`, a `--etapa copias` com
  sinônimo, o leitor `ler-dado.py`, o teto de 600 linhas e o teste de arquitetura. Os nomes instalados ficam.

## 14. Indicadores

| Medida | Hoje | Alvo |
|---|---|---|
| Instâncias no manifesto | 21 | 0 |
| Lacunas em código | 69 declaradas, mais a `skill=` sem declaração | 0: viram chaves do catálogo ou extensão |
| Linhas de porte à mão no Passo 4 do `ATUALIZAR.md` | 74 | 5 ou menos |
| Conferências à mão no Passo 2: 10 arquivos que podem faltar, 9 trechos de texto, a promessa de executor e 2 blocos de fixtures | 22 | 0 |
| Linhas de remendo do `settings.json` no `atualizar.py` (13 funções pelo `ast`, com `ler_settings`) | 212, 93 delas da ponte de hoje | 0: uma reconciliação e a tabela de forma |
| Comandos de hook que barram por arquivo ausente, numa instalação nova com `custo` desligado | 7 | 0 |
| Lacunas a preencher na segunda máquina, com a `spec/` versionada | as do `.claude/` | 0 |
| Chaves de máquina ou de execução no `kit.json` | 3 (`porta`, `versao`, `atualizado_em`), mais os modelos do OpenCode | 0 |
| Padrões de stack no deny da instalação nova fora do Laravel | 5 | 0 |

## 15. O que a conferência corrigiu

Os pesos são os de cada juiz: BLOQUEIA, CORRIGE ou NOTA.

**Juiz 1, desenho e situações (v1)**

| Achado | Peso | Onde ficou |
|---|---|---|
| A regra 3 recria hook órfão e devolve a proteção que o projeto tirou | BLOQUEIA | F3: a base e as regras de três vias |
| As fixtures dependem do deny do stack | BLOQUEIA | F2, item 4: lista de referência fixa |
| V1, V2, V3 e V5 | defeito | F0 |
| V4 | defeito | F2, com o porquê de não ser remendo (seção 4) |
| Dado do projeto fora de `spec/_fontes/`: o conf e o `precos.json` | CORRIGE | Seção 2; F2, item 5 |
| Escopos e segredo | CORRIGE | Princípio 6; F1, item 2; F3, com a regra de segredo do Claude Code |
| O deny é da trava, e o plugin depende do `.claude/hooks` | CORRIGE | F0 (V2); F3, que lê também o `settings.local.json` |
| Agentes: `tools:` pelos servidores; os dois runtimes criam agente | CORRIGE | F5 |
| Texto do kit que o time edita, e o `feature.md` | CORRIGE | F6 |
| Migrador posicional, e edição estrutural vai à IA | CORRIGE | F4: o fluxo e a tabela por arquivo |
| Lógica de stack no template e no inventário | CORRIGE | F2 (predefinição Vue) e F4 |
| Recusa: `claude.liberar` e `mcp.liberar` | CORRIGE | F3: os dois |
| Identidade do hook | CORRIGE | F3, tabela de identidades, com o par único |
| O valor decide antes da presença; servidor e `statusLine` são inteiros | CORRIGE | F3 |
| Escalar de domínio pequeno, e a base guardada | CORRIGE | F3: a base no arquivo. O juiz 5 mostrou que o invariante da v2 não bastava |
| `enabledMcpjsonServers` | CORRIGE | F3: fica, por causa da confiança do workspace |
| JSONC | CORRIGE | F3, que não reescreve, e seção 2 |
| Campo de trava no manifesto para o `onFailure` | CORRIGE | F0 (V6) e F3, tabela de identidades |
| Situações: só OpenCode, monorepo, worktree, indicador | CORRIGE | F0 (V2); seção 2 (monorepo depois); seção 12; seção 14 |
| `kit.json` com chave de execução, escrita não atômica, e o remover apaga o arquivo | CORRIGE | F1, itens 2 e 5 |
| Alternativas mais simples | — | Adotadas: a camada pessoal (o que a pessoa escreve fica dela até subir), a base guardada, agente do OpenCode sem `model`, migrador posicional, uma chamada por script, camada derivada no backup, stack antes da configuração |

**Juiz 2, migração e regressão (v1)**

| Achado | Peso | Onde ficou |
|---|---|---|
| A1: o migrador de bloco serve só a 3 dos 7 scripts, e a troca perde dado | BLOQUEIA | F4: só a ida e volta troca sozinha; sem ela, o estado `portar` |
| B1: o backup do Passo 1 depende do `CAMADA` cheio | BLOQUEIA | F4 (`--tudo`, sem leitor) |
| C1: o opcional vira peça e entra com a resposta pendente | BLOQUEIA | F1, item 4 |
| C2: "ausente sai 1" barra todo commit | BLOQUEIA | Princípio 3; F4 |
| D1: a remoção que o projeto fez volta | BLOQUEIA | F3: a base e o `claude.liberar`; no MCP, o `mcp.liberar` e o desligamento pessoal |
| D2: fixtures que dependem do deny e do conf | BLOQUEIA | F2, item 4 |
| A2: o parser de lista erra bash válido | CORRIGE | F4: o bash avalia o bloco |
| A3: o padrão do kit vira dado congelado | CORRIGE | Princípio 5; F4 |
| A4: na v1, as fases 3 e 4 não usam o migrador genérico | NOTA | Resumo, F5 e F6 |
| B2: o modelo era comparado no singular | CORRIGE | F6: todas as versões |
| B3: pacote sem histórico de instância, versão retida só com hash, formato aditivo | NOTA | F0 (histórico); F1, item 2; seção 12 |
| B4: a motivação vinha de cópias anteriores ao prumo | NOTA | Seção 1 |
| C3: o remover apagaria o dado | CORRIGE | F1, item 5; F3 |
| C4: grupos e harness | CORRIGE | F4 |
| C5: a segunda máquina não nasce completa | CORRIGE | F3: o dado sobe, com confirmação, e a migração o levanta |
| C6: agentes e `--etapa modelos` | CORRIGE | F5 |
| C7: a ordem do `laravel-boost` | CORRIGE | Predefinições (F2) antes da configuração gerada (F3) |
| D3: hooks antigos | CORRIGE | F3: peça fora do manifesto, de qualquer origem |
| D4: o modelo do `opencode.json` | CORRIGE | F3 (dado no alvo) e F5 |
| D5: o `settings.local.json` | NOTA | F3: o arquivo passa a ser da pessoa, e os allows seguem o alvo do `.mcp.json` |
| E1: o teste de ouro | CORRIGE | F1, item 6; F4 |
| As três regressões da ponte | — | F3, cada uma com um caso de teste; e o V6 na F0, que tira só hook e `statusLine` órfãos e mantém os allows |
| O `AGENTS.md` é link, e o teto conta em dobro | NOTA | F6 |
| O `safety-net.conf` | NOTA | F2, item 5 |
| Dado faltando segurando a versão | NOTA | Princípio 3 |
| Lista de objetos no leitor | NOTA | Nenhuma chave é lista de objetos (F4) |

**Juiz 3, completude e números (v1)**

| Achado | Onde ficou |
|---|---|
| Pelo critério dele, 20 conferências (as linhas com crase) e 204 linhas (213 com `ler_settings`) | Pelo critério do plano, 22 conferências (10 arquivos, 9 trechos, a promessa e 2 blocos) e 212 linhas (13 funções pelo `ast`, já com a ponte de hoje). Os juízes 4 e 5 conferiram |
| Consumidores fora da lista | Apêndice; cada fase confere os seus antes de mudar |

**Juiz 4, F0 a F2 (v2)**

| Achado | Peso | Onde ficou |
|---|---|---|
| V6: instalar com `custo` desligado barra o Claude Code | BLOQUEIA | Seção 1; F0 |
| V1: o texto contra a classe; formato próprio barrado; a ordem das ações; o deny dos agentes embutidos | CORRIGE | F0, V1 |
| V2: o efeito que depende do V6; testes fora da lista; o projeto que só roda o `atualizar` | CORRIGE | F0, V2 |
| V3: passa calado; lacuna só em comentário | CORRIGE | F0, V3 |
| V5: `stat -c` | CORRIGE | F0, V5 |
| V4: o "22" errado; o caminho manual deixa o harness vermelho | CORRIGE | Seção 1; F0 (os dois casos do harness) |
| Leitores do `kit.json` incompletos | CORRIGE | F1, item 2 |
| `git config --local` vale para todas as worktrees | CORRIGE | F1, item 2: arquivo em `--git-path`, por projeto |
| O remover não cuida do estado da máquina | CORRIGE | F1, item 2 |
| "Entra só com sim" nomeava só o `copias` | CORRIGE | F1, item 4 |
| A migração gravava `false` | CORRIGE | F1, item 4 |
| O leitor não rodava como descrito | CORRIGE | F1, item 3 |
| A condição de fixture não cobria Edit com Write nem os casos do harness | CORRIGE | F2, item 4: referência fixa, sem condição |
| O CI do kit nunca rodaria os casos do Laravel | CORRIGE | F2, item 4 |
| O bloco `{REPO}` | CORRIGE | F2, item 4 |
| O reconhecimento pelo remover na F2 | CORRIGE | F2, item 3 |
| A detecção: regressão da trava no Laravel fundo; a correção da IA não chegava | CORRIGE | F2, itens 1 e 2 |
| O conf executado como shell em pasta versionada | CORRIGE | Princípio 2; F2, item 5 |
| Os leitores do `precos.json` | CORRIGE | F2, item 5 |
| O Stop e o Chrome no V1; o código que muda junto; o plugin core editado; o sinal `spec`; os falsos positivos; o `sed`; o `date -d`; o reconhecimento com o modelo novo; a contradição "para de ler"; `git.ignorar`, `anterior` e `adaptadas`; o histórico das predefinições; a detecção do Vue em subpasta, do Nuxt e do AdonisJS | NOTA | Seção 1; F0; F1; F2 |

**Juiz 5, F3 a F7 e rastreabilidade (v2)**

| Achado | Peso | Onde ficou |
|---|---|---|
| Sem base, a atualização desfaz o que o time edita | BLOQUEIA | F3: a base no arquivo; seção 2 |
| "Ausente = o projeto tirou" enfraquece a trava | BLOQUEIA | F3: sem base, nada se infere; a trava nunca vai a liberar sozinha |
| Segredo e caminho da máquina iriam ao git | BLOQUEIA | F3: a regra do Claude Code; do `.mcp.json`, só o nome |
| "Versão anterior" contra "alguma versão" | CORRIGE | F3: uma base só |
| A identidade evento mais peça colide no mesmo evento | CORRIGE | F3: o par único |
| O hook órfão voltando pelo `claude.extras` | CORRIGE | F3: a classe vale para toda origem |
| Versões misturadas com o `.claude/` versionado | CORRIGE | F3: o kit mais velho só avisa |
| O que a CLI escreve subindo ao time | CORRIGE | F3, com confirmação; decisão 4 do dono |
| A regra 1, o `liberar` e o exemplo de seeders | CORRIGE | F3: o alvo menos o `liberar` |
| O valor mudado nos arquivos da máquina | NOTA | F3: fica no lugar |
| `mcp.servidores` inteiro, sem `mcp.liberar` | CORRIGE | F3 |
| O remover apagaria os extras | CORRIGE | F3, remover |
| A trava lendo o `settings.local.json` | CORRIGE | F3: leitura separada |
| `disabledMcpjsonServers` confere | NOTA | Seção 3 |
| `migrar` mudaria de sentido | CORRIGE | F4: estado `portar` |
| Equivalência inviável em três scripts e fraca em dois | CORRIGE | F4: ida e volta, ou `portar` com confirmação. O registro da v3 saiu pelo juiz 6 |
| A ida e volta | CORRIGE | Princípio 1; F4 |
| `entrega.etapas` contra as quatro decisões | CORRIGE | F4: as seis chaves; seção 2 |
| Array em script `sh` | CORRIGE | F1, item 3 |
| O inventário vermelho onde ninguém escolheu | CORRIGE | F4: opcional novo; princípio 3 com o pre-push |
| O backup | NOTA | F4 |
| O `model:` do arquivo vence no OpenCode | CORRIGE | Seção 3; F5 |
| Os estados dos agentes com o dado atual | CORRIGE | F5: pela posição dos marcadores |
| O `feature.md` apagaria os perfis | CORRIGE | F6 (`portar`) |
| "Quem executa" | CORRIGE | F6: gerado próprio |
| O import e o teto | NOTA | F6: dois `@` e a conferência do import ausente |
| Contradições entre princípios e fases | CORRIGE | Seção 2 |
| A matriz sem as tags das fases | CORRIGE | Cabeçalho; F7 |
| "A versão nova só soma chaves" | NOTA | Seção 12 |
| Decisões delegadas sem risco baixo; faltavam decisões do dono | CORRIGE | Seção 13 |
| Rastreabilidade | CORRIGE | Esta seção, e testes e documentos em F5 e F6 |

**Juiz 6, F0, F3, F4 e decisões (v3)**

| Achado | Peso | Onde ficou |
|---|---|---|
| B1: a base que guarda só o que foi parar no arquivo devolve, na segunda atualização, o que alguém tirou ou mudou à mão | BLOQUEIA | F3: a base guarda o alvo inteiro; teste de duas voltas |
| B2: a regra 2 tirava deny, ask e hook de trava que saíam do alvo | BLOQUEIA | Princípio 2; F3, regra 2 |
| B3: o registro não vê o dado que mora no `awk`, no `sed` e no `[ -f ]`, e troca pela peça mais frouxa | BLOQUEIA | Princípio 1; seção 2; F4: só a ida e volta troca sozinha |
| C1, C2 e N3: desligar e religar reordena os hooks, e o remover deixa de reconhecer o arquivo; a volta do `statusLine`; o que é "ausente" | CORRIGE | F0, V6: o comando confere a peça, e nada sai do arquivo |
| C3: o plugin que fica usa também o `trava-pleno.py` e o deny | CORRIGE | F0, V1 |
| C4: faltava copiar o `safety-net.fixtures.txt` | CORRIGE | F0, V2 |
| C5: a cópia da v1.4.0 segue com `-printf` | CORRIGE | F0, V5. O juiz dava a análise como peça, mas ela é instância (`maquina.json`), e a entrada do Passo 4 vale para as duas |
| C6: a citação `copias.py:45` | CORRIGE | F1, item 4 |
| C7: a confirmação do `liberar` não ficava gravada, e o arquivo alternava entre máquinas | CORRIGE | Princípio 2; F3, arquivos; decisão 5 |
| C8: "forçado por inteiro" desfazia a ampliação da trava; duas entradas do mesmo par | CORRIGE | F3, identidades: o piso |
| C9: sem base, o valor velho do kit ficava como se fosse da mão | CORRIGE | Princípio 4; F3 |
| C10: segredo no texto das regras e do comando, e em camelCase | CORRIGE | F3, subir ao time |
| C11: o `git.liberar` do `.claude/` levaria o `settings.local.json`, e o clone nasce barrado | CORRIGE | F0, V6; F3, arquivos |
| C12: os allows do Chrome nunca entrariam | CORRIGE | F3 |
| C13: o registrador não anotava o argumento | — | Saiu com o registro (B3) |
| C14: `portar` sem regra de versão e de saída | CORRIGE | F4 |
| C15: o conf versionado afrouxaria a trava por commit | CORRIGE | Princípio 2; F2, item 5; decisão 5 |
| C16: o caso sem base devolve o que se tirou | CORRIGE | F3: o primeiro passo e a base no arquivo de estado |
| C17: três delegadas sem risco baixo | CORRIGE | Seção 13: o registro saiu, e a calibração foi para a decisão 5. A base fica delegada: o risco estava nas regras, que B1 e B2 corrigem, e o primeiro passo da F3 decide onde ela mora |
| N1, N2, N4 e N12 | NOTA | F0 |
| N5, N6, N7, N8 e N13 | NOTA | F3 |
| N9, N10 e N11 | NOTA | F4 |

### Juiz 8, na v5: a estrutura e os nomes

Julgou a seção "O código do prumo", as linhas novas das fases e das decisões, e as seções 6 e 7 do
parecer de 04/12/2026. Fez experimento numa cópia e custou 275 mil tokens. Achou 1 BLOQUEIA, 5 CORRIGE e 5 NOTA, e todos foram
aceitos.

| Achado | Peso | Onde ficou |
|---|---|---|
| O opcional `juiz` entraria em todo projeto: a peça de opcional só fica fora com `false` gravado (`copias.py:50-56`, `atualizar.py:492-498`), e o padrão não se grava | BLOQUEIA | O "entra só com sim" da F1 vem para a 1.5.0 (parecer, seção 6) |
| Levar a lógica dos comandos para `comandos/` não é troca de nome: o `acoes` carrega o `atualizar.py` pelo caminho (`acoes.py:208-211`) | CORRIGE | Vai na F3, com o `KIT` por parâmetro |
| O `maquina.json` também é citado por uma peça e por uma instância nos projetos | CORRIGE | Seção 2, tabela de nomes. A peça só o procura dentro do kit, então não precisa aceitar os dois nomes |
| O `jsonio` não nascia em fase nenhuma, e há escritas diretas fora do `acoes` | CORRIGE | Seção 2: o `jsonio` nasce na F1, e as escritas saem na F3 |
| O `dado.py` e o `comandos/` contrariavam a convenção | CORRIGE | `ler-dado.py`, e uma exceção declarada para o `comandos/` |
| O executor de mutantes não nascia em fase nenhuma | CORRIGE | Nasce na F1; antes, os mutantes rodam à mão, anotados |
| A etapa se chama `--etapa copias`; a prova compara a `$MEM` e o bit de execução; no OpenCode, o juiz tem `permission.task: deny` e os agentes passam a 9 cópias; a pureza vira lista do que pode importar; a v1.5.0 entra na matriz | NOTA | Seção 2, F1, F7 e parecer, seções 5 e 6 |

**Não julgado:** as correções acima.

## Apêndice: quem cita cada família

Gerado por busca no repositório, fora de `docs/plans/`, `historico/`, `CHANGELOG.md` e do próprio
modelo. Citar não é depender: cada fase confere os seus antes de mudar. Também mudam, por fase: o
`docs/LEIA-ME.md` e a pergunta "Meu projeto não é Laravel" do `README.md` (F2), e o `PROBLEMAS.md` e o
`problemas.py`, com os códigos novos (F0 a F4).

### Família A

- **pecas:** `pecas/claude/settings.json`, `pecas/hooks/commit-msg`, `pecas/hooks/pre-commit`, `pecas/hooks/pre-push`, `pecas/scripts/verificar-entrega.sh`, `pecas/spec/analyze/SKILL.md`, `pecas/spec/templates/ambiente-ia.md`, `pecas/spec/templates/convencoes.md`, `pecas/spec/templates/inventario.md`, `pecas/spec/templates/review.md`
- **testes:** `pecas/hooks/versionamento.test.sh`, `pecas/scripts/verificar-entrega.test.sh`, `pecas/scripts/verificar.test.sh`, `tests/atualizar.test.py`, `tests/instalacao.test.sh`, `tests/instalar-copias.test.py`, `tests/manifesto.test.py`
- **manutencao:** `manutencao/gerar-demonstracoes.py`
- **docs e vitrine:** `ATUALIZAR.md`, `COMO-REPLICAR.md`, `README.md`, `docs/DOCUMENTACAO.md`, `docs/site/index.html`

### Família B

- **instalador/atualizar/remover:** `atualizar.py`, `instalador/acoes.py`, `instalador/modelos.py`, `instalador/perguntas.py`, `instalador/problemas.py`, `instalador/remocao.py`, `instalador/respostas.py`
- **pecas:** `pecas/claude/agents/levantamento.md`, `pecas/claude/hooks/aviso-consumo.py`, `pecas/claude/hooks/aviso-travas.py`, `pecas/claude/hooks/safety-net.sh`, `pecas/claude/medir-mcp.py`, `pecas/hooks/pre-commit`, `pecas/spec/analyze/SKILL.md`, `pecas/spec/consumo/SKILL.md`, `pecas/spec/templates/ambiente-ia.md`, `pecas/spec/templates/qa.md`, `pecas/spec/templates/roteamento.md`
- **testes:** `manutencao/avaliacao/avaliar.test.py`, `pecas/claude/hooks/aviso-consumo.test.py`, `tests/atualizar.test.py`, `tests/instalacao.test.sh`, `tests/instalar-acoes.test.py`, `tests/instalar-cli.test.py`, `tests/instalar-copias.test.py`, `tests/instalar-pendencias.test.py`, `tests/instalar.test.py`, `tests/manifesto.test.py`, `tests/modelos.test.py`, `tests/remocao.test.py`, `tests/ui.test.py`
- **manutencao:** `manutencao/agentes/levantamento.md`, `manutencao/avaliacao/avaliar.py`, `manutencao/avaliacao/commit/commit.sh`, `manutencao/avaliacao/sintetico/montar.sh`, `manutencao/avaliacao/sintetico/projeto/gitignore`
- **docs e vitrine:** `ATUALIZAR.md`, `COMO-REPLICAR.md`, `PROBLEMAS.md`, `README.md`, `backup.sh`, `docs/DOCUMENTACAO.md`, `docs/site/index.html`

### Família C

- **instalador/atualizar/remover:** `instalador/modelos.py`
- **testes:** `manutencao/avaliacao/avaliar.test.py`, `tests/agentes.test.py`, `tests/instalacao.test.sh`, `tests/instalar-acoes.test.py`, `tests/instalar-copias.test.py`, `tests/instalar-pendencias.test.py`, `tests/instalar.test.py`, `tests/manifesto.test.py`, `tests/modelos.test.py`, `tests/remocao.test.py`
- **docs e vitrine:** `ATUALIZAR.md`, `COMO-REPLICAR.md`, `docs/DOCUMENTACAO.md`

### Família D

- **pecas:** `pecas/hooks/commit-msg`, `pecas/hooks/pre-push`, `pecas/memory/spec-e-a-fonte-de-verdade.md`, `pecas/scripts/verificar-documentacao.sh`, `pecas/scripts/verificar-inventario.sh`, `pecas/scripts/verificar-plano.sh`, `pecas/spec/SKILL.md`, `pecas/spec/analyze/SKILL.md`, `pecas/spec/templates/ambiente-ia.md`, `pecas/spec/templates/convencoes-processo.md`, `pecas/spec/templates/convencoes.md`, `pecas/spec/templates/estado.md`, `pecas/spec/templates/inventario.md`, `pecas/spec/templates/regras.md`
- **testes:** `pecas/claude/hooks/safety-net.test.sh`, `pecas/opencode/plugins/safety-net.test.mjs`, `tests/atualizar-ajustes.test.py`, `tests/instalacao.test.sh`, `tests/instalar-copias.test.py`, `tests/manifesto.test.py`, `tests/safety-net-sobras.test.sh`
- **manutencao:** `manutencao/avaliacao/sintetico/montar.sh`
- **docs e vitrine:** `ATUALIZAR.md`, `COMO-REPLICAR.md`, `README.md`, `backup.sh`, `docs/DOCUMENTACAO.md`, `docs/site/index.html`, `skills/ambiente-ia/SKILL.md`

## 16. Histórico

- 03/12/2026: proposto (v1).
- 03/12/2026: v2, com os juízes 1 a 3. Mudou:
  - a F0 é nova;
  - as predefinições vêm antes da configuração;
  - a migração só troca com prova;
  - o `kit.json` ganhou escopos.
- 03/12/2026: v3, com os juízes cruzados 4 e 5. Mudou:
  - o V6 entrou na F0;
  - a configuração gerada leva a própria base e reconcilia em três vias;
  - a subida ao time pede confirmação e recusa segredo;
  - as fixtures rodam contra uma lista de referência;
  - a prova da F4 é por ida e volta ou por registro, com o estado `portar`;
  - o portão fica com as seis chaves;
  - o estado da máquina vai para um arquivo por worktree;
  - o conf se lê como dado.
- 04/12/2026: v4, com o juiz cruzado 6. Mudou:
  - o V6 se corrige na raiz: o comando de hook confere a peça, e nada sai do arquivo;
  - a base guarda o alvo inteiro da última geração;
  - deny, ask e hook de trava só saem pelo `claude.liberar`, que vale em toda máquina;
  - a troca automática da F4 só acontece com ida e volta, e a troca por registro saiu;
  - a calibração da trava vira chave do `kit.json`;
  - o `settings.json` vai ao git só junto com o `kit.json`.
- 04/12/2026: v5, aprovada pelo dono, com o juiz 8. Mudou:
  - as decisões do dono ficam registradas, todas pela recomendação;
  - a seção 2 ganha "O código do prumo": a estrutura, as regras, os nomes e a checagem de arquitetura;
  - a versão do juiz entra como 1.5.0, traz da F1 o "entra só com sim", e cada fase sobe uma versão;
  - cada fase se executa num arquivo vivo;
  - o leitor passa a se chamar `ler-dado.py`, e o `maquina.json` vira `manifesto.json` na F1.

## Herdado dos planos antigos

Os planos antigos foram concluídos em 04/12/2026 e deixaram aqui o que ainda vale. Cada item entra numa fase deste plano ou num plano próprio:
- A F3 (Processo), do 121126-programa-revisado (121126:282), que nunca ganhou plano.
- As perguntas de repositório, rastreador, fluxo de git e CI da instalação, do 121126-programa-revisado (121126:166-170, a seção 4.1), que a F4 cobre (121126:283; 131126-f2:68 diz que são da F4).
- A alavanca 5 (advisor), do 131126-f1 (131126-f1:29): a sessão roda num modelo mais barato, e o modelo forte só é chamado para desenho e julgamento. Vale só com medição.
- A prova paga no Claude Code (191126-2:205, 191126-3:147): uma rodada depois da 1.5.0, aprovada pelo dono em 04/12/2026, que cobre também a regra do leve primeiro (041226-6).
