# Frentes sem brecha: N devs, N frentes, um ou vários planos

> **Antes da T-900: um juiz Opus só sobre a emenda 3 (`git diff e084a47 -- docs/plans/051226-2-frentes-sem-brecha.md`), com as lentes de trava e coerência, teto de 12 turnos e até 6 achados. A triagem é da sessão, e as correções vão a um pleno. Sem cruzado e sem fechamento, salvo bloqueio. É o contraditório proporcional, decisão do dono em 06/12/2026; os 13 juízes da rodada de 05/12 caíram no limite sem veredito.**
>
> 05/12/2026 · kit `prumo` · arquivo vivo · status: concluído em 07/12/2026 · devs: 2 · frentes 0, 1 e 2 ·
> depois: 051226-1-orientar-o-uso (D12) ·
> derivados: 051226-2-frentes-sem-brecha/ (D19) ·
> pode sair: sim — concluído em 07/12/2026 ·
> Pedido do dono: dividir o trabalho entre N devs e N frentes, em um ou vários planos ao mesmo tempo,
> sem brecha, por mecanismo do kit testado, valendo para todo projeto que instala o prumo. Nasce das
> provas da fase do [041226-5](041226-5-componentes-do-atualizar.md), em que duas frentes rodaram em
> planos separados e cada brecha apareceu na prática.

## O pedido

Projeto com mais de um dev, ou com mais de um plano aberto, divide o trabalho sem que ninguém precise
lembrar de nada: o validador confere os planos abertos juntos, a frente da sessão fica gravada, o commit
recusa o arquivo de outra frente por qualquer ferramenta que o tenha escrito, o achado de fora chega
sozinho à frente dona, o CI vermelho de uma frente para as outras, e a versão só sai com todos os planos
abertos dizendo que podem. A peça vale para todo projeto que instala o prumo, e o projeto de um dev só,
com um plano aberto, **não vê diferença**, com quatro diferenças, de propósito: três do CI (o CI vermelho para e vira correção, o fechamento da fase espera o CI, e `sem gh` substitui `sem CI` e o `pode-sair` o recusa) e o rodapé `Plano:` que o commit com `T-NNN` de plano aberto ganha (a guarda de regressão, AC-912; AC-929, AC-942 e AC-950).

**Emenda 1, pedido do dono em 05/12/2026.** Quem executa a frente 0 termina deixando no git um prompt
pronto, separado e organizado, para cada frente, amarrado por plano, frente e tarefa, por id. O dev diz de
que frente é, o agente dele grava o nome no plano, assume o prompt e executa só aquilo; planos e frentes não
se misturam. O prompt é parte do plano: bem construído, avaliado e documentado. Entra como D14 e D15, os
AC-935 a AC-941 e as T-904 a T-907. Na conferência da emenda o dono decidiu também que um dev pode
ter várias frentes (D15, e `## Conferência da emenda 1`).

**Emenda 2, pedida pelo dono em 05/12/2026.** Os ajustes K2 a K5 do fechamento do plano 041226-5 (frente B) entram aqui:
o CI de todos os runs e o `ci --fechar` (D16), quando se comunica (D17), a citação com o commit (D5) e o `--help` que não grava
(D18, T-908). O K1 vai para `docs/plans/051226-4-o-contrato-depois-da-aprovacao.md` e o K6 para `docs/plans/051226-5-o-custo-da-etapa.md`, os dois propostos.

**Emenda 3, pedida pelo dono em 05/12/2026.** Tudo amarrado por id e organizado por pasta: a pasta irmã do plano (`<plano>/`, com o `README.md` e o `frente-<n>/prompt.md`, no lugar de `prompts/<plano>/<frente>.md`) e a linha do id no topo de todo arquivo gerado (D19), o README com a tabela das frentes, o diagrama, quem é dono de cada arquivo e o comando dos commits da frente (D20), o rodapé `Plano:` e `Frente:` que o hook do commit-msg grava (D21), a outra falha do `gh run list` (D22) e o `comunicar` sem a ref da integração (D23). Entra como D19 a D23, os AC-946 a AC-953 e as T-909 e T-926; a T-903 ganha a casca do rodapé, e o D14, os itens 13 e 14, os AC-935 a AC-939 e o AC-943 passam ao caminho novo. O `.githooks/commit-msg` do kit já existe (termina em `exec`): a chamada entra antes dele, e não há arquivo novo.

## Fora de escopo

- O experimento da etapa no degrau pleno: é o plano `051226-3-a-etapa-no-degrau-pleno`, que só mexe no mapa de modelos depois da
  T-902 deste (ver D10) e não escreve arquivo de tarefa deste plano (D12).
- Merge na `main`, tag e publicação continuam do dono (`pecas/claude/agents/etapa.md:43`, regra 11).
- Trocar o `devs`, as frentes 0 a N e o mapa `dev_<n>` do bloco `plano`: o formato fica, e o plano só
  soma campos. A única regra que sai é a recusa do mesmo nome em duas frentes (D15, AC-941).
- Mensagem direta entre sessões: segue só como complemento, e nada depende dela.
- A escrita por `cp`, `mv`, `dd`, `awk` e `python3 script.py` na `trava-escrita`: a garantia das frentes é o
  commit (D6a), e a `trava-escrita` só soma o que o achador já lê (D8). Ler o texto do comando nunca pega
  toda escrita por Bash; o índice do git pega.
- O Bash na `trava-frente` cedo: só as ferramentas de arquivo dão o caminho exato (D6a). O Bash fica com o
  commit. A leitura de Bash da `trava-frente` é só a da regra de quem grava a frente (D4), a do registro pelo subagente (AC-931) e a das brechas do commit pelo subagente (AC-924), que não olham arquivo.
- A barreira no subagente contra as brechas do commit (`--no-verify` e as abreviações que o git aceita, como `--no-veri`, também no valor de `-c alias.*`; `-c core.hooksPath=`, `-qnm`, `commit-tree`, `update-ref`, `GIT_CONFIG_*` e `git config ... hookspath`, AC-924) é melhor esforço: a garantia é a faixa antes do push (D13), que confere o que a barreira deixar passar.
- O `git commit --no-verify` e o projeto sem `core.hooksPath`: o instalador pergunta e guarda a resposta
  (`instalador/git.py:224-247`), e o escape é decisão explícita do dev. Sem o hook do git, sobram a camada cedo (ferramentas de arquivo) e a faixa não enviada, na condução e no `pode-sair` (D13).
- As barreiras no subagente valem só no Claude Code: a regra de quem grava a frente (D4), o `git commit
  --no-verify`, o `-c core.hooksPath=`, o `commit-tree`, o `update-ref` e a gravação do registro da frente
  (pelo caminho de `git rev-parse --git-path prumo-frente` ou pelo `registro.sh`). No OpenCode o plugin não
  recebe `agent_type`, então não há como distinguir a sessão do subagente. Nos dois runtimes valem a
  conferência no commit (D6a) e a faixa antes do push e no `pode-sair` (D13).
- O medidor, que lê o id só como `T-NNN` (E3): o retrabalho não depende do id, só o grafo do medidor. Os
  ids repetidos entre planos concluídos seguem somando lá, e nada neste plano muda isso.
- O K1, o contrato depois da aprovação (quem muda `## Contratos`, um `AC-` ou uma decisão `D` já aprovados, e
  como): é o plano `051226-4-o-contrato-depois-da-aprovacao`, proposto. Aqui só a regra do molde (item 13)
  passa a dizer "no que `## Contratos`, um `AC-` ou uma decisão `D` fixam".
- O K6, o custo da etapa: é o plano `051226-5-o-custo-da-etapa`, proposto, e nada dele entra neste.
- O guia humano de cada frente, `frente-<n>/guia.md`: vem do plano 051226-6-o-guia-de-quem-executa (proposto). Aqui só o README o linka (D20), e o `prompts` não apaga nem gera esse arquivo.

## As provas (levantamento de 05/12/2026, na `desenv`)

Cada linha foi conferida com `grep -n` nesta árvore.

- **E1. O validador só vê um plano por vez.** `pecas/scripts/verificar-plano.sh:300` confere id repetido e
  `:405` arquivo em duas frentes, dentro de um plano; o laço de `:644` valida cada plano sozinho.
- **E2. As frentes rodaram como planos separados, cada um com `devs: 1`:** 041226-5 (T-700 a T-712, frente
  B), 041226-6 (T-701 a T-706, frente A) e 051226-1-orientar-o-uso (T-801 a T-807, frente A). Nenhuma proteção do
  validador valeu entre eles, e os ids T-701 a T-706 se repetem. A regra existe (`pecas/spec/templates/feature.md:7` e `pecas/spec/SKILL.md:51`: ids `T-` globais e únicos no projeto), e ninguém confere: o molde começa sempre em `T-001` e todo projeto repete ids entre features concluídas. Reprovar colisão com plano concluído quebraria a guarda do AC-912, então ela é aviso (D2).
- **E3. O medidor lê o id só como `T-NNN`** (`pecas/claude/medir-consumo.py:143`), e o mapa de executores
  junta as tarefas de todas as features (`:785-800`): ids repetidos entre planos somam retrabalho que não é
  da mesma tarefa.
- **E4. Os comunicados são escritos para "a outra frente", no singular** (`pecas/spec/SKILL.md:130`,
  `pecas/spec/templates/roteamento.md:149`). Nada leva o achado à frente dona sem alguém lembrar; o dono
  precisou pedir.
- **E5. A skill manda o push ao fim da etapa sem conferir o CI** (`pecas/spec/SKILL.md:128`). O macOS ficou
  vermelho de um commit até a correção, e as duas frentes empurraram por cima.
- **E6. O título de versão nasceu sem tag.** `CHANGELOG.md:37` tem `## v1.5.0 (04/12/2026)` sem a tag, e a
  entrada da frente B ficou em `## Não lançado` (`CHANGELOG.md:7`). A 1.5.0 foi combinada por recado ("a
  1.5.0 espera a frente B", `docs/plans/041226-6-o-leve-primeiro.md:336`). A seção "Commit e release" de
  `pecas/spec/templates/convencoes.md:170-205` não fala do título pendente nem de quando nasce o título
  da versão.
- **E7. O condutor da sessão pesada é do tipo `etapa`, e a `etapa` não chama outra.**
  `pecas/spec/SKILL.md:149` (a sessão pesada) manda a condução a um subagente `etapa`; a regra 13 da peça proíbe
  (`pecas/claude/agents/etapa.md:45`, `manutencao/agentes/etapa.md:39`, `pecas/opencode/agents/etapa.md:51`).
  Na fase, o condutor rodou a etapa 11 ele mesmo. E o `pecas/spec/SKILL.md:148` já diz que o OpenCode tem
  profundidade 1 (medido no opencode 1.19.5).
- **E8. A skill diz duas coisas do arquivo do plano.** `pecas/spec/SKILL.md:53`: o plano é histórico e a
  feature é o estado vivo; `:124`: o arquivo vivo é o plano que a fase lê e atualiza.
- **E9. A frente só existe como `dev_<n>: <nome>` no bloco plano** (`pecas/spec/templates/feature.md:120` e
  `:181`; `pecas/spec/SKILL.md:80` usa o `git config user.name`). Dois checkouts do mesmo usuário não se
  distinguem, e nenhum hook sabe a frente. E o validador recusa o mesmo nome em duas frentes de 1 a N
  (`pecas/scripts/verificar-plano.sh:356-363`), o que impede um dev com várias frentes: a D15 tira a recusa.
- **E10. A trava de escrita só vê alguns jeitos de escrever.** `pecas/claude/hooks/trava-escrita.py:122-145`
  só acha `cat`, `echo`, `printf`, heredoc, `sed -i`, `perl -i` e `tee`; passam `python3 -c
  "open(...).write(...)"` e, pelo `if autoria:` de `:137`, `qualquer-comando > arquivo`. A sonda do juiz de
  travas (05/12/2026) mostrou que também passam `bash -c`, `sh -c`, `eval`, `cp`, `mv`, `dd of=`, `awk`,
  `{ ...; } > f`, `python3 script.py`, `python3 <<EOF` e `| tee`: nenhuma leitura do texto do comando fecha
  a porta, e a garantia tem de ficar onde toda escrita passa, o índice do git. A trava só roda dentro de
  subagente (`:150`). O OpenCode não tem equivalente: `pecas/opencode/plugins/safety-net.js:62-63` chama
  só o `safety-net.sh` e o `trava-pleno.py`, e a tabela de ferramentas de arquivo está em `:39`
  (`apply_patch` entra como `Edit`).
- **E11. O mapa de degraus tem duas cópias:** `instalador/modelos.py:46-51` e `manutencao/ligar-no-kit.py:36`.
- **E12. O kit já instala hooks do git, e a trava de commit cabe num deles.** O `pre-commit` é peça `core`
  do manifesto (`maquina.json:290`) e tem ponto de extensão para o projeto (`pecas/hooks/pre-commit:145-167`,
  a pasta `pre-commit.d/`); o `commit-msg` chama uma peça irmã, o `spec-acompanha`
  (`pecas/hooks/commit-msg:27`); o kit tem hook próprio em `.githooks/pre-commit:4`. O hook usa o `STAGED`
  de `pecas/hooks/pre-commit:99`, que filtra `ACMR` e não vê o arquivo apagado: a peça nova olha o índice
  inteiro, apagados e renomeados também.
- **E13. Num worktree, o pre-commit barra o commit por causa do checkout principal.** Medido no worktree
  `plano/frentes-sem-brecha` (05/12/2026): `sh manutencao/verificar-generico.sh` sai 1 com
  `(vizinhos): projeto vizinho fora da lista local: prumo`. O kit se exclui pelo caminho do toplevel:
  `manutencao/verificar-generico.sh:42` (`raiz`), `:123` (`kit`) e `:127` (`os.path.realpath(p) == kit`). O
  checkout principal fica na pasta dos vizinhos (`git config prumo.vizinhos`, lido em `:117`) e tem outro
  caminho: entra como vizinho de nome `prumo` (`:125-129`) e barra em `:158`. Toda frente que trabalha em worktree tropeça nisso.

## Os limites das frentes

Cada frente escreve só os arquivos das próprias tarefas (o `escreve` do grafo); o validador recusa arquivo
em duas frentes. A divisão:

- **Frente 0, a fundação (primeiro):** o registro da frente, o gerador de prompts, o README da pasta do plano, o `assumir` e os prompts
  deste plano (T-904 a T-906 e T-926), o validador com o teste e as fixtures dele (T-907, T-910 e T-911, e o
  `feature.md` que a T-907 acerta), a correção do worktree na trava de genérico (T-925), o `--help` que não grava, dos três scripts de manutenção (T-908), os contratos (T-900), a prova de profundidade do condutor (T-901),
  todo registro (T-902) e as cascas do commit, a do índice e a do rodapé (T-903): `maquina.json`, `pecas/claude/settings.json`,
  `instalador/modelos.py`, `manutencao/ligar-no-kit.py`, os testes de manifesto e de modelos, o condutor
  inteiro (fontes e geradas), as cascas fixas dos mecanismos (item 8 de ## Contratos) e a
  chamada nos dois `pre-commit` e nos dois `commit-msg`. Depois da T-903, nenhuma outra tarefa deste plano toca esses arquivos, com uma exceção: a T-908, que depende da T-902 e só mexe no tratamento de argumento do `manutencao/ligar-no-kit.py` e no teste dele. A T-927 (a aposentadoria de arquivo que o kit já entregou: a lista `aposentadas` do `maquina.json`, o `atualizar.py`, o `instalador/` e o `tests/atualizar.test.py`) é da frente 0 e vem antes da T-902, que depende dela. O
  validador é da fundação porque o `prompts.sh` lê o plano por ele (T-907), e a T-910 e a T-911 escrevem os
  mesmos arquivos: um arquivo não fica em duas frentes.
- **Frente 1, os mecanismos:** o resto do miolo do `frentes.sh`
  (`pecas/scripts/frentes/`, com o `indice.sh` e o `trailer.sh` do commit), a `trava-escrita`, o miolo da `trava-frente`
  (`pecas/claude/hooks/prumo_frente/`), o lado do plugin do OpenCode e os testes de cenário e de
  instalação.
- **Frente 2, a condução e o texto:** a `etapa` (fonte e geradas), a skill `spec`, o `roteamento.md`, o
  `convencoes.md`, a `DOCUMENTACAO.md`, o `README.md`, o `ATUALIZAR.md` e o `CHANGELOG.md`.
- **Uma casca fixa e um miolo novo, por causa do validador.** O desenho previa esqueletos da frente 0
  preenchidos depois pelas frentes 1 e 2, mas o validador recusa arquivo em duas frentes
  (`pecas/scripts/verificar-plano.sh:405`, "nenhum arquivo em duas frentes"), e uma frente só depende da
  frente 0 ou de si mesma. Então cada mecanismo tem na frente 0 uma casca que já nasce na forma final e que
  nenhuma tarefa reabre (o `frentes.sh` que repassa ao subcomando, o `trava-frente.py` que chama o módulo,
  o `frente-commit` que chama o `indice.sh`, o `frente-trailer` que chama o `trailer.sh`, o registro), e o miolo mora em arquivos novos da frente dona,
  dentro de pastas que a frente 0 já registrou como pasta. O condutor, que não tem miolo de frente, é todo
  da frente 0.
- **Compartilhados: nenhum neste plano.** O `CHANGELOG.md` e a `docs/DOCUMENTACAO.md` são só da frente 2
  (T-924), porque o `051226-3-a-etapa-no-degrau-pleno` virou só o experimento e não escreve arquivo deste plano (D12). O campo
  `compartilhados:` é uma peça que este plano entrega e prova por fixture e pelo cenário (AC-903,
  AC-913), não um campo do bloco `plano` deste.
- **O fechamento não é tarefa do grafo.** Pelo mesmo motivo (uma frente só depende da frente 0 ou de si
  mesma), o fechamento, que precisa das duas, fica com a sessão, no fim: revisão por cláusula pelo `pleno`
  (teto de 20 turnos), o `depois: 051226-1-orientar-o-uso` no bloco `plano` (o campo só existe depois da T-910; D12), o
  `## Execução` e a medição com `python3 pecas/claude/medir-consumo.py`.

## Decisões

- **D1. A obra.** Plano aberto vai de `aprovado` a `concluído` (nas features de projeto, de `pronta` a
  `implementada`). Para o conjunto do validador (ids e donos), **aberto** é o plano com bloco `plano`, linha
  de status `proposto` ou `aprovado` (nas features, `pronta` ou `em-implementacao`) e ao menos uma tarefa não
  concluída: o proposto entra, porque o conflito de id e de dono se acha na proposta, não depois da
  aprovação. **Conflito com plano proposto:** um conflito de dono ou de id entre um plano proposto e um plano
  em execução reprova só o proposto, e a mensagem manda o proposto declarar `depois: <plano>` ou mudar. O plano
  em execução nunca reprova por causa de proposta nova, e o proposto que declara `depois: <plano em execução>`
  não reprova pelo conflito com esse plano (D12). **Conflito de dono ou de id entre dois planos em execução é
  erro de montagem: reprova os dois, como `FALHA` (nunca `AVISO`), e a mensagem de cada lado manda declarar
  `depois: <o outro plano>` ou mudar o arquivo ou o id.** Os dois só convivem se um declara `depois:` o outro
  (D12): então o citado sai verde e o que declara também. O `--donos`, o commit e a trava continuam olhando só os
  planos **em execução** (`aprovado`; nas features, só `em-implementacao`, porque `pronta` é proposto, AC-927); o plano inválido não entra, e inválido é também o plano que a conferência conjunta reprova (conflito sem ordem, ciclo de `depois:`, começou antes da hora): o `--donos` o deixa de fora e diz a causa no stderr, com os dois planos e o arquivo em conflito (AC-930), sem mudar o formato do stdout. O plano que **espera** (D12) também não entra:
  plano só proposto não bloqueia a escrita de ninguém. O validador confere cada plano sozinho, como hoje, e
  depois todos os abertos juntos. A pasta de planos é a de hoje nos projetos (`spec/features/` e
  `docs/plans/`); no kit, `docs/plans/`. Plano sem linha de status, ou sem bloco `plano`, não entra no
  conjunto (formato antigo: passa, como o AC sem `Verificação:`).
- **D2. Id único no repositório.** A regra já existe: `pecas/spec/templates/feature.md:7` e `pecas/spec/SKILL.md:51` dizem que os ids `T-` são globais e únicos no projeto, e este plano a faz valer no validador. O plano novo começa na centena seguinte à maior em uso, entre todos os
  planos com bloco `plano`, abertos e concluídos, e `verificar-plano.sh --ids` diz qual é. **Colisão entre
  dois planos abertos reprova** e diz os dois, salvo o caso do D1: entre um proposto e um em
  execução, reprova só o proposto. **Colisão com plano concluído é aviso**, e só sai na
  conferência conjunta (com dois ou mais planos abertos): o molde das features começa em `T-001`, e com um
  plano aberto só a saída do validador é a de hoje, byte a byte (AC-912). Colisão entre dois concluídos
  passa (é história: 041226-5 e 041226-6 ficam assim).
- **D3. Um dono por arquivo entre as tarefas não concluídas de todos os planos abertos.** Dono é a tarefa
  `pendente` ou `em-andamento`, não só a pendente; a tarefa `concluida` solta o arquivo. Dono é plano e
  frente. O arquivo do próprio plano nunca tem dono: cada frente escreve nele a sua parte (o status das
  tarefas, a sua subseção, D5). Exceção: arquivo listado em `compartilhados:` no bloco `plano` dos dois
  lados, em que cada frente escreve só a própria entrada (o `CHANGELOG.md` é o caso típico). A recusa diz o
  dono: plano, tarefa e frente. Entre um proposto e um em execução, reprova só o proposto (D1).
- **D4. A frente da sessão fica gravada por checkout e por worktree,** fora da árvore e fora do git, no
  caminho de `git rev-parse --git-path prumo-frente`, por `frentes.sh frente <plano> [<n>]`, quando o dev
  diz a frente (`pecas/spec/SKILL.md:80`; com `devs` 2 ou mais, quem grava é o `assumir`, D15). Serve ao mesmo usuário do git em vários checkouts. **A frente é
  `<plano>` quando o plano tem `devs: 1` e `<plano>.<n>` quando tem 2 ou mais**, com `<plano>` o nome do arquivo
  sem `.md` (`051226-2-frentes-sem-brecha` para `051226-2-frentes-sem-brecha.md`). Registro que cita plano que já não está
  em execução vale como sem frente gravada. **Registro de ex-dono também:** o registro guarda o nome numa
  quarta chave, `dev:`, e quando ele difere do `dev_<n>` preenchido em `origin/<integracao>` (a ref local já
  buscada) vale como sem frente gravada; com `dev_<n>` vazio ou sem origin, vale o registro (na trava só se
  soma). O `frentes.sh frente <plano> <n>` recusa a frente cujo `dev_<n>` de origin tem outro nome; ele aceita
  `--nome <nome>`, como o `assumir`, para quem entrou com um nome que não é o `git config user.name`. Vale para
  a trava, o `indice` e a `faixa` (item 3 de ## Contratos). **Quem grava é a sessão do dev:** no Claude Code, o
  `frentes.sh frente <plano>` vindo de subagente (com `agent_type`; a leitura, sem argumento, passa) é barrado pela `trava-frente`, assim como a escrita do registro pelo caminho de `git rev-parse --git-path prumo-frente` e a chamada direta do `registro.sh` (AC-931); no OpenCode não há
  como distinguir (Fora de escopo).
- **D5. Comunicados endereçados e com id, gravados por comando.** A seção é `## Comunicados` no arquivo
  vivo; com `devs` 2 ou mais num plano só, ela ganha uma subseção `### Frente <n>` por frente (de 0 a `devs`),
  e cada frente escreve só na sua. Cada entrada começa com `- **C-<ddmmaa>-<hhmm>-<frente> → <frente ou
  todas>:**` (por exemplo, `C-051226-1432-051226-2-frentes-sem-brecha.1`; num plano de `devs: 1`, `C-051226-1432-051226-3-a-etapa-no-degrau-pleno`): data
  e hora, decisão do dono em 05/12/2026. Quem grava é `frentes.sh comunicar <destino> <texto>`, com o relógio
  da máquina: o modelo não sabe a hora e não digita o id. A frente no fim mantém o id único com dois devs no
  mesmo minuto; a mesma frente, no mesmo minuto, ganha o sufixo `b` (e `c`, e assim por diante). Mesmo caso já
  comunicado por outra frente: a entrada nova é `- **mesmo caso: C-... · dd/mm/aaaa:**` com o que acrescenta,
  e não abre caso novo. Quem recebe fecha no próprio arquivo vivo: `- **fechado: C-... · dd/mm/aaaa:**
  <commit ou motivo>`. Ninguém escreve no arquivo vivo de outra frente (`pecas/spec/SKILL.md:130` fica). O
  validador confere o formato, o id único, que o destino existe entre as frentes abertas, que a entrada de
  uma subseção tem o id da frente dela e que todo `mesmo caso` e todo `fechado` citam id existente. O
  formato antigo (`## Comunicados para a outra frente`, `docs/plans/041226-5-componentes-do-atualizar.md:529`
  e `docs/plans/041226-6-o-leve-primeiro.md:329`) passa sem conferência. `frentes.sh comunicados` agrupa cada
  caso com as suas referências e mostra só os abertos. A `trava-frente` (D6a), ao barrar, cita o caso aberto
  que já fala daquele arquivo, para a frente somar a ele em vez de abrir outro. O arquivo vivo é o plano em
  execução, e a skill passa a dizer isso nos dois lugares (E8). **A citação leva o commit** (decisão do dono
  em 05/12/2026, AC-944): as três formas do `comunicar` (a entrada, `mesmo caso:` e `fechado:`) gravam
  `@<sha curto da base>` como primeira palavra do texto, logo depois do `:**` (por exemplo, `- **C-...:** @1a2b3c4 <achado>`).
  A base é o `git merge-base HEAD origin/<integracao>`, depois de `git fetch origin <integracao>` (a branch do
  item 11): o commit citado já está na integração e qualquer frente o resolve, o que o HEAD local não garante,
  porque some no rebase. Todo `arquivo:linha` do texto vale nesse commit (`git show <sha>:<arquivo>`); citar a
  seção pelo nome também vale, e a mudança própria ainda não enviada cita a seção pelo nome. O validador reprova a entrada do formato novo (`## Comunicados`) sem
  `@[0-9a-f]{7,40}` logo depois do `:**`; o formato antigo passa, como antes.
- **D6. O achado de fora chega sozinho, por três caminhos, e a garantia é o commit.**
  - **a. A trava-frente, em duas camadas.**
    - **O commit, a garantia.** O `pre-commit` que o kit já instala (E12) chama uma peça irmã nova, o
      `frente-commit`, como o `commit-msg` chama o `spec-acompanha`. A chamada fica antes do filtro ACMR de `pecas/hooks/pre-commit:99`, para o commit que só apaga arquivo de outra frente (AC-925). A peça roda `frentes.sh indice`, que
      recusa o commit cujo índice tenha arquivo dono de outra frente aberta (dono por `verificar-plano.sh
      --donos`; arquivo compartilhado e sem dono passam). Pega toda escrita, venha de que ferramenta vier:
      `bash -c`, `sh -c`, `eval`, `cp`, `mv`, `dd of=`, `awk`, `{ ...; } > f`, `python3 script.py`,
      `python3 <<EOF` e `| tee` (E10). Mensagem: a do item 7 de ## Contratos, uma por arquivo, com a lista.
      Sem frente gravada e com duas ou mais frentes abertas, recusa o arquivo que tem dono e manda gravar a
      frente. Peça nova chamada pelo `pre-commit`, e não corpo novo do `pre-commit`, hook novo do git nem
      arquivo em `pre-commit.d/`: o `core.hooksPath` aponta para uma pasta só, com um `pre-commit` só; a
      `pre-commit.d/` é a extensão do projeto, não do kit; e o corpo do `pre-commit` é a regra de
      versionamento, que não é desta peça. O `.githooks/pre-commit` do kit chama a mesma peça, porque o kit
      também divide o trabalho em frentes. Não confere durante merge, rebase ou cherry-pick: o índice carrega o que a outra frente já commitou. Merge com `--squash` não cai nessa exceção (AC-926): não há `MERGE_HEAD`, e o `indice` confere o índice do squash; arquivo de outra frente sai 1 com a mensagem de integrar com `git merge`.
    - **Cedo, antes da escrita,** só para as ferramentas de arquivo, que dão o caminho exato: no Claude Code
      `Edit`, `Write`, `MultiEdit` e `NotebookEdit`; no OpenCode `edit`, `write` e `apply_patch`. Vale com e
      sem `agent_type`: a sessão principal também. A mesma mensagem, saída 2. O matcher exato está no item 9
      de ## Contratos. Bash não entra aqui.
    - Arquivo compartilhado e arquivo sem dono passam nas duas. Enquanto o `regra.py` não existe, o lançador
      cala só dentro do kit; num projeto instalado, sai 2 com o comando que reinstala (item 8).
  - **b. A `etapa`** devolve todo achado que toca arquivo, contrato ou regra de outra frente, bloqueie ou
    não (D17), num campo fixo `OUTRA FRENTE:` e os grava pelo `frentes.sh comunicar`, no commit da tarefa (o `@` do texto é o da base na integração, D5).
  - **c. `frentes.sh comunicados`,** no começo de cada etapa, depois do rebase, mostra o que chegou para a
    frente da sessão ou para todas desde a última leitura (a marca fica junto do registro da frente).
- **D7. CI.** `frentes.sh ci`, no começo de cada etapa, antes do push e antes de "pode sair", diz o resultado
  do CI do último commit que esta frente empurrou: pelo comando da linha `ci: <comando>` do `convencoes.md`
  quando houver (outro CI), senão pelo `gh` quando o projeto usa GitHub Actions, e "sem CI" quando não houver
  nenhum (item 11). **CI vermelho no começo da etapa vira primeiro uma tarefa de correção, entregue a um executor; o push que leva a correção passa com o portão local verde, mesmo com o CI anterior vermelho.** Vale em qualquer projeto, também com um dev só (é uma das diferenças da guarda AC-912, de propósito, AC-929; as outras duas, também de propósito e pedidas pelo dono em 05/12/2026 (K2, AC-942): o fechamento da fase espera o CI, e `sem gh` substitui `sem CI` e o `pode-sair` o recusa). Com duas ou mais frentes abertas, pendente espera: `frentes.sh ci --esperar` consulta a cada 60 segundos, sem imprimir leitura intermediária, e cada chamada dura no máximo 9 minutos (o Bash do Claude Code corta em 10); a etapa repete a chamada até somar 20 minutos (a maior rodada medida do CI do kit foi de 15,6 minutos), e só então sai com STATUS bloqueado e o motivo `CI pendente`. Com uma frente, pendente não espera: `ci --esperar` sai 0 com `ci: pendente (sem espera)`, e a condução segue e confere de novo no começo da etapa seguinte. Nada de `gh run watch` despejando log no contexto. "Pode sair" chama o
  `ci` e exige verde (ou sem CI; `sem gh`, `sem run` e `sem conferência` não passam, D16 e D22). O que o `ci` lê, o `sem gh` e o
  fechamento da fase são da D16.
- **D8. Escrita por Bash: a `trava-escrita` fica estreita e só soma.** Conta como escrita (a) interpretador com
  código na linha (`python3 -c`, `node -e`, `perl -e`, `ruby -e`) que abre arquivo do projeto para escrita,
  (b) a saída desse interpretador redirecionada para arquivo do projeto e (c) `bash -c`, `sh -c` e `eval`, em
  que o achador roda de novo na string de dentro. **Some a regra "redireção para arquivo rastreado":**
  quebrava `pip freeze > requirements.txt`, `git show HEAD:f > f` e `jq . a.json > f`. `cp`, `mv`, `dd`,
  `awk` e `python3 script.py` ficam fora (Fora de escopo): a garantia é o commit. O achador não é mais
  compartilhado com a `trava-frente` (o Bash saiu dela, D6a) e fica dentro do `trava-escrita.py`. Na trava só
  se soma: nenhum caso que passa hoje passa a barrar sem estar nesta lista, e o teste existente não muda,
  com caso de mutação para cada regra nova. Todo `git` dos mecanismos novos (o `indice`, a `trava-frente`)
  roda com `git -C <raiz>`, nunca com o cwd; o caso `cd $VAR && make > out` passa. Um `cd` com `$` que não se resolve (`cd $VAR_VAZIA`) deixa o cwd desconhecido e não barra (AC-932): hoje `pecas/claude/hooks/trava-escrita.py:128-129` expande só o que existe e põe o `$` literal no cwd.
- **D9. Versão.** O `convencoes.md` define o título pendente (padrão `## Não lançado`) e que o título da
  versão só nasce no lançamento. Cada arquivo vivo tem a linha `pode sair: sim|não — motivo`. `frentes.sh
  pode-sair` lista os planos abertos com commit desde a última tag e a linha de cada um, chama o `ci` (D7);
  sai com erro se algum diz não, se falta a linha, se o CI não está verde (`sem CI` passa; `sem gh`, `sem run` e `sem conferência` recusam, D16 e D22), se o `CHANGELOG.md` tem título de
  versão sem a tag ou se um plano com `devs` 2 ou mais e a frente 0 concluída tem prompt faltando, velho ou
  órfão (D14; plano fora do git não conta). O lançamento roda isso antes; tag e publicação continuam do dono
  (`pecas/claude/agents/etapa.md:43`).
- **D10. O condutor da sessão pesada deixa de ser do tipo `etapa`:** peça nova `condutor`, no degrau pleno,
  que só conduz o laço (retomar do validador, uma `etapa` nova por etapa, retorno curto, as paradas de
  sempre). **Antes, a T-901 mede de fato** se sessão → condutor → etapa → executor funciona, nos dois runtimes,
  com agentes descartáveis (o `pecas/spec/SKILL.md:148` já diz que o OpenCode tem profundidade 1; a T-901 mede
  mesmo assim, e escreve uma linha de medida por runtime). A T-902, que escreve o condutor, depende da T-901.
  Runtime que não permite fica com a saída que a medida mostrar, escrita na skill. O mapa de degraus passa a
  ter uma fonte só: o `ligar-no-kit.py` importa o de `instalador/modelos.py` (E11).
- **D11. Prova ponta a ponta:** um teste de cenário com dois worktrees e dois planos abertos. A frente A
  tenta editar arquivo da B e é barrada; escreve por seis jeitos de Bash e o commit é recusado nos seis;
  grava o comunicado; o `frentes.sh comunicados` da B o mostra; id repetido reprova o validador; o
  `CHANGELOG.md` compartilhado passa; o `pode-sair` recusa enquanto um diz não; duas frentes de um plano só
  escrevem cada uma na sua subseção e o rebase de uma sobre a outra não dá conflito. E um projeto de um dev
  só, com um plano aberto, sai igual ao de hoje.
- **D12. A ordem entre planos: `depois: <plano>`.** Campo opcional do bloco `plano`; a prosa `> ... · depois: <plano> (...)` da linha de cabeçalho do arquivo vivo não conta. **Esperar:** o plano em execução (`aprovado`; nas features, `em-implementacao`, AC-927) que declara `depois: X` com X aberto **espera**. Enquanto nenhuma tarefa dele começou (todas `pendente`), é verde, não entra no `--donos` (não é dono de nada enquanto espera) e não conflita com X, nem com quem X espera, em dono ou em id (a ordem vale pela cadeia de `depois:`). Com X aberto e uma tarefa dele `em-andamento` ou `concluida`, reprova dizendo o plano citado (começou antes da hora): é o caso `depois-reprova`. O citado concluído passa (`depois-concluido-passa`), e o plano só proposto passa. **Ciclo:** o `depois:` que volta a si por planos abertos reprova os planos do ciclo, dizendo o ciclo (`a -> b -> a`). **Sem ordem:** dois planos em execução que escrevem o mesmo arquivo, ou repetem um id, reprovam os dois (D1). A condução já para no validador (a skill manda rodá-lo antes de cada etapa), e a skill
  diz a regra. **Este plano declara `depois: 051226-1-orientar-o-uso`:** o 051226-1-orientar-o-uso está aberto e escreve `pecas/spec/SKILL.md`,
  `tests/skill-spec.test.py` e `docs/DOCUMENTACAO.md`, como a T-921, a T-922 e a T-924. Como este plano cria o
  campo, a ordem com o 051226-1-orientar-o-uso vale por este texto até a T-910, e a T-900 não começa com o 051226-1-orientar-o-uso aberto.
  O `051226-3-a-etapa-no-degrau-pleno` virou só o experimento e não escreve arquivo deste plano.

- **D13. A faixa não enviada e o pre-push.** Os commits que ainda não subiram (`HEAD --not origin/<integracao>`, depois de um `git fetch` da branch de integração, a linha `integracao:` do `convencoes.md`, item 11; nunca `@{u}` nem a branch local) são conferidos contra o `--donos` por `frentes.sh faixa` (item 4 de ## Contratos), na condução antes de cada push e no `pode-sair`. **Pre-push do git: não entra.** O kit não instala `pre-push`: o `maquina.json` não o cita, e nenhuma cópia de `instalador/` o leva aos projetos; a opção `release` só gera a pendência `instale o pre-push` (`instalador/pendencias.py:176-177`). No Claude Code, com duas ou mais frentes abertas, o subagente é barrado pela `trava-frente` em `--no-verify`, `-c core.hooksPath=`, `commit-tree` e `update-ref` (item 9 de ## Contratos). A barreira é melhor esforço: a garantia é a faixa, e a faixa pega o que a barreira deixar passar. Com uma frente, nada disso muda. No OpenCode essa barreira não existe (Fora de escopo): a conferência no commit e a faixa valem nos dois.

- **D14. Um prompt por frente, no git, gerado do plano.** Três ids que já existem amarram tudo: o plano (o
  nome do arquivo sem `.md`), a frente (`<plano>.<n>`, item 2 de ## Contratos) e a tarefa (`T-NNN`, único no
  repositório, D2). Cada frente de 1 a `devs` tem o arquivo `<plano>/frente-<n>/prompt.md`, na pasta do plano (D19).
  Quem gera é `frentes.sh prompts <plano>`, por script, a partir do grafo e da seção `## Orientação por
  frente`: o modelo não redige o prompt, então ele não diverge do plano. O que é julgamento (o objetivo, o que
  a fundação entregou, o cuidado) mora no plano, nessa seção, escrito por quem fez a frente 0. O prompt não
  traz status nem nome de dev: o andamento é do validador, o dono é do `dev_<n>`. O formato é o item 13.
  Sem prompt de cada frente, igual ao plano e conferido (D15), a frente 0 não está terminada. **Quem acusa
  prompt faltando, velho ou órfão é `frentes.sh prompts --conferir`; quem recusa é o `assumir` e o
  `pode-sair`.** O validador não confere prompt: o `prompts.sh` já chama o validador (seria recursão), e a
  recusa ali bloquearia a linha `retomar` e mexeria no `--donos`. **Pré-requisito: a pasta do plano é
  versionada.** O prompt chega aos outros devs pelo git; com o plano ignorado, o `prompts` e o `assumir`
  recusam, o `prompts --conferir` sai 0 dizendo que o plano está fora do git e não há conferência, e o
  `pode-sair` não recusa por isso.
- **D15. O dev assume a frente por comando, e o git decide quem chegou primeiro.** O dev diz a frente e a
  sessão dele roda `frentes.sh assumir <frente>` (item 14): confere no que já está em `origin/<integracao>`
  (nunca só na cópia local), grava `dev_<n>: <nome>`, gera o README de novo (D20), commita com os hooks do checkout principal, envia sem
  `--force`, troca para o branch `frente/<frente>`, grava o registro (D4) e imprime o prompt. Repetir é
  seguro: quem já é o dono, na pasta já registrada, só confere (também o hash da avaliação) e recebe o prompt. Frente com outro nome não se
  sobrescreve, e o mesmo nome com outro e-mail é outra pessoa; a troca de dono (`--de`) deixa um comunicado
  para a frente. Dois ao mesmo tempo: o primeiro push vence, o segundo relê e é recusado. Integração `main`
  ou `master` não recebe push do `assumir`: o nome entra por PR. **Um dev pode ter várias frentes** (decisão
  do dono em 05/12/2026), um worktree por frente: o validador deixa de recusar o mesmo nome em duas frentes
  (T-907). **Os prompts são avaliados antes de valer:** antes do push que encerra a frente 0, um leitor em
  contexto novo recebe só o prompt e o que ele manda ler, e devolve o que ficou ambíguo; cada dúvida se
  corrige no plano ou se dispensa com o motivo, e `### Frente 0` de `## Execução` ganha a linha
  `Prompts conferidos: <dd/mm/aaaa> · <hash> · <resultado>`, com o hash que `frentes.sh prompts --hash
  <plano>` imprime. Sem ela, ou com o hash de outro conteúdo, o `assumir` recusa.

- **D16. O CI lê todos os runs, o `sem gh` não passa por verde e a fase fecha com o CI conferido** (pedido do
  dono em 05/12/2026, K2 do fechamento da frente B). Soma três pontos à D7, que segue valendo:
  - **a. Todos os runs do commit.** Em todas as células, sem a linha `ci:` do `convencoes.md`, o `frentes.sh ci` lê
    todos os runs do commit, de todos os workflows (`gh run list --commit "$(git rev-parse HEAD)" --json status,conclusion`, com os 40 hexadecimais: com o sha curto o `gh` devolve `[]`), e não
    só o de um workflow. É verde só se todos terminaram com sucesso (`success`, `skipped` e `neutral` contam
    como sucesso); vermelho se algum falhou (qualquer outra conclusão), mesmo com outro run ainda rodando; pendente
    se algum não terminou e nenhum falhou. Commit sem nenhum run dá `ci: sem run (<sha>)`, saída 0.
  - **b. O `gh` ausente.** Com `.github/workflows/` e o `gh` ausente ou sem login, sai `ci: sem gh (pulado)`,
    saída 0, diferente de `sem CI` (que é a ausência de CI). O login não se confere por `gh auth status`, que sai 1 se qualquer host tiver problema: vale a falha do próprio `gh run list`, com saída diferente de 0 e mensagem de login. A etapa põe a linha `ci:` no PROVA, e o
    fechamento a grava na `## Execução`. O `pode-sair` recusa `sem gh` e `sem run`, como recusa pendente: sem
    leitura não há verde.
  - **c. A fase fecha com o CI conferido.** `frentes.sh ci --fechar` espera como o `--esperar` (o intervalo, o
    teto por chamada e os 20 minutos no total), com uma frente ou com várias, e os dois leem o `git rev-parse
    HEAD`. Depois de `git fetch origin <integracao>`, se o HEAD não está na `origin/<integracao>`, imprime
    `ci: não enviado (<sha curto>)` e sai 1: a condução envia como a skill manda (`pecas/spec/SKILL.md:128`) e
    repete, e sem permissão de push é STATUS bloqueado. Se está e o commit não tem run, espera até 3 ciclos do
    intervalo e então imprime `ci: sem run (<sha>)`, sai 0 e a linha vai à `## Execução`. Verde ou `sem CI`
    fecha. Vermelho é portão vermelho: uma correção, entregue a um executor, e, vermelho de novo, STATUS
    bloqueado. Pendente no teto é STATUS bloqueado `CI pendente`. O `pode-sair` recusa `sem run`, `sem gh` e
    pendente. O AC-929 (a etapa com uma frente não espera) fica como está: só o fechamento espera com uma
    frente, e o `--esperar` de uma frente segue sem esperar e sem conferir o envio. A T-913 implementa, a T-922
    diz isso em "Conduzir a fase", a T-920 põe a linha no PROVA da etapa, e o condutor (T-902) chama o que a
    skill manda no fechamento; se o subcomando sair com o uso, registra `ci: sem conferência (ci.sh ausente)`.
- **D17. Quando se comunica** (pedido do dono em 05/12/2026, K3). O critério "o que bloqueia ou muda
  contrato" sai da `pecas/spec/SKILL.md:130`, do `pecas/spec/templates/roteamento.md:149` e do `docs/DOCUMENTACAO.md:512`. Todo achado que
  toca arquivo de outra frente (o dono vem do `frentes.sh dono`), um contrato ou uma regra dela vira
  comunicado, bloqueie ou não. O `OUTRA FRENTE:` do item 6 lista todo achado assim, não só os que bloqueiam, e
  a regra do molde (item 13) passa a "Achou algo que toca arquivo, contrato ou regra de outra frente,
  bloqueie ou não: comunicar". A T-921 troca a `SKILL.md:130`, a T-923 troca o `roteamento.md:149`, a T-924 troca a
  `DOCUMENTACAO.md:512` e a T-920 trata o `OUTRA FRENTE:` (AC-943).
- **D18. O `--help` e o argumento desconhecido não gravam** (pedido do dono em 05/12/2026, K5). Hoje o
  `--help` do `manutencao/ligar-no-kit.py` cai no `montar` e grava o `.claude/`, e o `--raiz` sem valor dá
  `IndexError` (`:163-181`); o do `manutencao/gerar-agentes.py` regera todas as peças (`:108-120`); o do
  `manutencao/gerar-demonstracoes.py` regrava o site (`:186-187` e `:207-209`). A regra, nos três: `--help` e `-h`
  imprimem o uso e saem 0 sem gravar; argumento desconhecido e opção sem valor saem 2 sem gravar; as opções que
  existem (`--raiz`, `--conferir`, `--verificar`) não mudam. A API do módulo `gerar-agentes` fica, porque o
  `tests/etapa.test.py:22` o importa, e o `--conferir` do `gerar-demonstracoes` fica, porque o
  `tests/site.test.sh:9` o roda. É a T-908, frente 0, que depende da T-902: o `ligar-no-kit.py` e o teste dele
  estão no `escreve` dela (AC-945).
- **D19. A pasta do plano e a linha do id** (pedido do dono em 05/12/2026, emenda 3). Tudo o que sai do plano mora numa
  pasta irmã, com o mesmo nome do arquivo sem `.md`: `<pasta dos planos>/<plano>/`, ao lado de `<plano>.md` (nos projetos,
  `spec/features/<nome>/` ao lado de `<nome>.md`). Com `devs` 2 ou mais ela tem `README.md` (D20) e `frente-<n>/prompt.md`,
  para n de 1 a `devs`; o guia humano, `frente-<n>/guia.md`, vem do plano 051226-6 e não é gerado aqui. A pasta substitui
  `prompts/<plano>/<frente>.md` em todo este plano: o D14, os itens 13 e 14, as mensagens do `prompts --conferir` e o
  órfão, que agora se procura dentro da pasta do plano. **A pasta não é plano:** o validador só lê o `*.md` do primeiro
  nível da pasta dos planos, e o cabeçalho do plano ganha `derivados: <plano>/`. **Todo arquivo gerado começa pela linha
  do id:** `> id <frente> · plano [<plano>.md](<link relativo>) · tarefas T-…, T-… · gerado por <comando>: não edite`, e o
  README começa com o id do plano. O formato exato é o do item 15.
- **D20. O README da pasta do plano** (emenda 3). Gerado por `frentes.sh prompts <plano>` e conferido por `prompts
  --conferir`, traz a tabela das frentes (frente, id, quem pegou, tarefas, links do prompt e do guia), um diagrama Mermaid
  do plano (a fundação e cada frente como subgrafo, as tarefas e as setas de dependência), "qual arquivo é de quem" (os
  arquivos do `escreve` agrupados por pasta, cada um com a frente e a tarefa donas) e o comando que lista os commits de uma
  frente, `git log --grep '^Frente: <id>$'`. Como traz o `dev_<n>`, o `assumir` gera o README de novo e o põe no mesmo
  commit da linha `dev_<n>`. O hash da conferência (`prompts --hash`, D15) cobre só os prompts, então o `assumir` não
  invalida a conferência; e o `assumir` e o `pode-sair` conferem só os prompts (`--so-prompts`): README velho acusa o
  `--conferir`, mas não bloqueia frente nem versão. O rodapé `Frente:` só nasce com a T-909, que corre junto das primeiras
  tarefas das frentes 1 e 2: os commits feitos antes de ela chegar à `origin` ficam sem `Frente:`, e o `git log --grep` do README
  sai incompleto até lá; vale como lista completa depois da T-909, e nenhum commit antigo se reescreve.
- **D21. O rodapé do commit** (emenda 3). Todo commit cujo assunto tem um `T-NNN` de plano aberto (D1) ganha os trailers
  `Plano: <plano>` e, com `devs` 2 ou mais, `Frente: <frente>` (item 2). Quem grava é o hook do commit-msg, por `git
  interpret-trailers --in-place`; o agente nunca os digita. A fonte é o `verificar-plano.sh --dados` pelo `T-NNN`, e não o
  registro da sessão, que só serve de conferência: com frente gravada (o registro que vale, item 3) e o `T-NNN` de outra
  frente, o hook recusa com saída 1 e `T-NNN é da frente X; esta pasta está na frente Y`. Assunto sem `T-NNN`, ou com um
  `T-NNN` que nenhum plano aberto tem: nada muda. O `T-NNN` do assunto se acha com fronteira à esquerda (item 16), e a chave de ticket de outro sistema, como `CHAT-905`, não conta: o commit passa sem mudar. Mais de um `T-NNN` de frentes diferentes no mesmo assunto: recusa (um
  commit por tarefa). O commit do `assumir` leva o `Frente:` e o `Plano:`, gravados por ele (D15). O merge por squash já é
  recusado (AC-926), então os trailers sobrevivem. A casca (`pecas/hooks/frente-trailer`, T-903) fica na frente 0 e o
  miolo (`frentes/trailer.sh`, T-909) na frente 1. **Com um dev só e um plano aberto o commit com `T-NNN` ganha só o
  `Plano:`: é a quarta diferença da guarda AC-912, de propósito.**
- **D22. Outra falha do `gh run list`** (emenda 3). A falha que não é de login (D16 b: rede, limite da API, repositório
  sem acesso, saída diferente de 0 sem mensagem de login) dá `ci: sem conferência (<primeira linha do erro>)`, e não `sem
  gh`. No `ci` simples sai 0 e imprime a linha (a etapa a põe no PROVA e o fechamento, na `## Execução`). No `ci
  --esperar` (duas ou mais frentes) e no `ci --fechar` conta como pendente e tenta de novo no ciclo seguinte (a falha de rede e de limite costuma passar); no
  teto da chamada sai 0 com a linha `ci: sem conferência (<erro>)`, como o `sem gh`, e não 4: o `sem conferência` não é
  pendente de run, e a falha persistente (403 de token sem `actions:read`, 404) não rende os 20 minutos de espera, só um
  teto. Quem recusa é o `pode-sair`, como recusa pendente; o 4 fica para o `pendente` de run. O `ci --esperar` com uma
  frente age como o `ci` simples. A T-913
  implementa, com um caso de teste por comando.
- **D23. O `comunicar` sem a ref da integração** (emenda 3). As três formas (`comunicar`, `--mesmo` e `--fechado`) leem a
  base por `git merge-base HEAD origin/<integracao>` (D5). Sem a ref depois do `git fetch`, saem 1 com `escreva
  integracao: no convencoes.md`, como a `faixa`, sem gravar nada e sem inventar o `@`. A T-912 prova (caso
  `comunicar-sem-ref`).

## Contratos

Congelado pela T-900. O conteúdo é o que as decisões acima fixam, mais o que as tarefas seguintes leem sem reabrir; mudar o que esta seção fixa é do dono (K1):

1. **O bloco `plano` e o arquivo vivo.** Os campos opcionais `compartilhados:` (caminhos exatos, sem glob) e
   `depois: <plano>` (o id do plano, D12); a seção `## Comunicados` e a seção `## Execução`, que com `devs`
   2 ou mais num plano só ganham uma subseção `### Frente <n>` por frente (n de 0 a `devs`), cada frente
   escrevendo só na sua; e a linha `pode sair: sim|não — motivo` no cabeçalho do arquivo vivo. O `feature.md`
   ganha os cinco, a seção `## Orientação por frente` (item 13) e o texto `- **mesmo caso:` e `- **fechado:` do D5, as três formas com o `@<sha curto da base>` logo depois do `:**`. O heading `## Comunicados` exato é o
   formato novo; `## Comunicados para a outra frente` é o antigo e não é conferido.
2. **A identidade da frente e o id do comunicado.** `<plano>` é o nome do arquivo do plano sem
   `.md` (ex.: `051226-2-frentes-sem-brecha`), e não o prefixo `<ddmmaa>-<n>`: dois planos do mesmo dia sem
   `-<n>` colidiriam, e já existe `041226-juizes-e-arquitetura.md`. A frente é `<plano>` com `devs: 1` e `<plano>.<n>` com
   2 ou mais. O id do comunicado é `C-<ddmmaa>-<hhmm>-<frente>`, com a frente em `[a-z0-9-]+` (vale para nome de feature sem data, `pecas/spec/SKILL.md:51`; AC-928) (por exemplo, `C-051226-1432-051226-2-frentes-sem-brecha.1`),
   com sufixo `b`, `c`, ... para a mesma frente no mesmo minuto; o destino é a frente completa ou `todas`;
   `mesmo caso:` e `fechado:` citam o id do caso. O script gera o id, ninguém digita. Depois do `:**`, o texto das três formas (a entrada, `mesmo caso:` e `fechado:`) começa por `@<sha curto da base>` (de 7 a 40 hexadecimais), a base sendo o `git merge-base HEAD origin/<integracao>` depois de `git fetch origin <integracao>` (a branch do item 11; o commit citado já está na integração, e o HEAD local some no rebase): todo `arquivo:linha` do texto vale nesse commit (`git show <sha>:<arquivo>`), e citar a seção pelo nome também vale, e a mudança própria ainda não enviada cita a seção pelo nome. O formato antigo (`## Comunicados para a outra frente`) não leva o `@`.
3. **O registro da frente (D4).** Arquivo `prumo-frente` no caminho de `git rev-parse --git-path
   prumo-frente`, com quatro chaves, uma por linha: `plano: <caminho do plano>`, `frente: <frente>` (o id
   completo do item 2), `lido: <ddmmaa-hhmm>` (a marca de leitura do `comunicados`) e `dev: <nome>` (o `git
   config user.name`, ou o `--nome` dado ao `frente` ou ao `assumir`, que o passa ao `registro.sh`). Registro que cita plano
   que já não está em execução, ou frente que já não tem tarefa aberta, vale como sem frente gravada. Vale
   também como sem frente gravada o registro cujo `dev:` difere do `dev_<n>` preenchido no plano em
   `origin/<integracao>` (a ref local já buscada, sem `fetch`; a branch é a do item 11); `dev_<n>` vazio, sem
   origin ou sem o plano lá, vale o registro. Quem precisa da frente da sessão (a `trava-frente`, o `indice`,
   a `faixa`, o `comunicar` e o `comunicados`) a lê por `frentes.sh frente`, sem argumento, e não pelo arquivo
   direto: assim a regra vale para todos.
4. **A interface do `frentes.sh`** (`pecas/scripts/frentes.sh`, POSIX sh, copiado para
   `spec/_fontes/frentes.sh`). Cada subcomando, a saída e o código de saída:
   - `frente <plano> [<n>] [--nome <nome>]`: o nome é o `--nome`, como no `assumir`, ou o `git config user.name`; grava e imprime `frente <frente> (plano <plano>)`, saída 0. Com `devs: 1`, sem
     `<n>`; com 2 ou mais, `<n>` obrigatório, de 0 a `devs`. `<n>` com `devs: 1`, `<n>` fora do intervalo ou
     ausente com `devs` 2 ou mais, saída 2. Com o `dev_<n>` de `origin/<integracao>` preenchido com outro nome,
     não grava: `frente <frente> está com <nome>`, saída 1. Sem argumento nenhum (`frente`), mostra o registro
     que vale (item 3), saída 0, ou `sem frente gravada` e saída 1.
   - `comunicar <destino> <texto>`: grava a entrada do D5, com o texto começando por `@<sha curto da base>` (`git -C <raiz> rev-parse --short "$(git -C <raiz> merge-base HEAD origin/<integracao>)"`, depois de `git fetch origin <integracao>`; sem a ref, sai 1 com `escreva integracao: no convencoes.md`, como a `faixa`, nas três formas e sem gravar nada, D23), sob `## Comunicados` do arquivo vivo da frente
     da sessão (sob a `### Frente <n>` dela, com `devs` 2 ou mais), imprime o id e sai 0; sem frente gravada,
     saída 1; destino que não é frente aberta nem `todas`, saída 2. `comunicar --mesmo <id> <texto>` e
     `comunicar --fechado <id> <texto>` gravam as entradas `mesmo caso:` e `fechado:` com a data do dia e o mesmo `@<sha>`; id
     que não existe, saída 2.
   - `comunicados`: imprime, por caso aberto endereçado à frente da sessão ou a `todas` e mais novo que a
     marca `lido`, uma linha `<id> → <destino>: <texto>` seguida das referências `mesmo caso`; atualiza a
     marca. Sem novidade, `sem comunicados novos`. Saída 0; sem frente gravada, saída 1.
   - `ci`: imprime uma linha `ci: verde|vermelho|pendente|sem CI|sem run (<sha curto>)`, `ci: sem gh (pulado)` (D16) ou `ci: sem conferência (<primeira linha do erro>)` (D22). Saída 0 em `verde`,
     `sem CI`, `sem run`, `sem gh` e `sem conferência`, 1 em `vermelho` e 0 em `pendente` sem espera, com `ci: pendente (sem espera)`. A fonte é o item 11. `ci --esperar`: com duas ou mais frentes abertas, consulta a cada 60 segundos até o teto da chamada, sem imprimir leitura intermediária, e imprime só a linha final: `ci: verde|vermelho|pendente (<sha>)`; sai 4 no teto da chamada (`PRUMO_CI_TETO`, padrão 540 segundos, 9 minutos, abaixo dos 10 do Bash do Claude Code), e a etapa repete a chamada até somar 20 minutos, e só então sai com STATUS bloqueado e o motivo `CI pendente`. Com uma frente, `ci --esperar` não espera: imprime `ci: pendente (sem espera)` e sai 0 de imediato (AC-929). O intervalo e o teto da chamada vêm de `PRUMO_CI_INTERVALO` e `PRUMO_CI_TETO` (padrão 60 e 540 segundos), e o teste os troca. `ci --fechar` (D16): espera como o `--esperar`, com o mesmo `PRUMO_CI_INTERVALO` e o mesmo teto da chamada (`PRUMO_CI_TETO`, saída 4), **também com uma frente**; a condução repete a chamada até somar 20 minutos. Lê `git rev-parse HEAD` (o `--esperar` com duas ou mais frentes também; com uma frente ele segue como está, sem esperar, AC-929): depois de `git fetch origin <integracao>`, o HEAD fora da `origin/<integracao>` imprime `ci: não enviado (<sha curto>)` e sai 1 (a condução envia como a skill manda, `pecas/spec/SKILL.md:128`, e repete; sem permissão de push, STATUS bloqueado); o HEAD enviado e sem run espera até 3 ciclos do intervalo e então imprime `ci: sem run (<sha>)`, saída 0. Imprime só a linha final e sai 0 em `verde`, `sem CI`, `sem run` e `sem gh` (o fechamento grava a linha tal qual na `## Execução`, e o `pode-sair` é quem recusa `sem run`, `sem gh` e pendente), 1 em `vermelho` e `não enviado`, e 4 em `pendente` no teto. Com `sem conferência` (D22), o `--esperar` (duas ou mais frentes) e o `--fechar` contam a leitura como pendente e tentam de novo no ciclo seguinte, e no teto da chamada imprimem `ci: sem conferência (<erro>)` e saem 0, como o `sem gh` (não 4: a condução não repete a chamada por 20 minutos uma falha persistente, e o `pode-sair` é quem recusa); o 4 fica para o `pendente` de run; o `--esperar` de uma frente age como o `ci` simples.
   - `faixa`: faz `git fetch` da branch de integração e confere os commits de `HEAD --not origin/<integracao>` (a branch da linha `integracao:` do `convencoes.md`, ou `desenv` quando a linha falta; nunca `@{u}` nem a branch local) contra o `--donos`, com a regra e a mensagem do `indice` (item 7). Saída 0 em silêncio quando nenhum arquivo é de outra frente aberta; 1 com uma linha por arquivo. Sem frente gravada e com duas ou mais em execução, se a ref `origin/<integracao>` não existe depois do fetch, sai 1 com `escreva integracao: no convencoes.md`, com duas ou mais frentes em execução. Sem frente gravada e com duas ou mais em execução, vale a regra do `indice`; com um dev só, 0 em silêncio (AC-924).
   - `pode-sair`: uma linha `<plano>: sim|não — <motivo>` por plano aberto com commit desde a última tag,
     `<plano>: falta a linha pode sair` quando falta, `CHANGELOG.md: título <versão> sem tag` quando for o
     caso, e `ci: <resultado>` quando o `ci` não é verde nem `sem CI` (`vermelho`, `pendente`, `sem gh`, `sem run` e `sem conferência` recusam, D16 e D22). Saída 0 se todos dizem sim e o CI está
     verde ou sem CI; 1 em qualquer outro caso. Uma faixa com arquivo de outra frente acrescenta a linha `faixa: <arquivo>` e sai 1 (AC-924). Para cada plano aberto com `devs` 2 ou mais e a frente 0 toda concluída, roda `prompts --conferir --so-prompts`: a linha dele sai junto e o `pode-sair` sai 1 (AC-936). Plano ignorado pelo git não faz o `pode-sair` recusar: o `--conferir` sai 0 (item 13).
   - `prompts <plano>`, `prompts --conferir [--so-prompts] <plano>`, `prompts --hash <plano>` e `prompt <alvo>`: itens 13 e 15.
   - `assumir <alvo> [--nome <nome>] [--de <nome atual>]`: item 14.
   - `dono <arquivo>`: imprime `<plano> <T-NNN> <frente>` e sai 0; `compartilhado` e sai 3; `sem dono` e
     sai 1. Lê `verificar-plano.sh --donos`.
   - `indice`: confere o índice do git (`git -C <raiz> diff --cached --name-only --no-renames
     --diff-filter=ACMRD`, renomeado conta como apagado e criado) contra a frente gravada. Sai 0, em
     silêncio, quando todo arquivo é da frente gravada, compartilhado, sem dono, ou arquivo do próprio plano;
     sai 1 com a mensagem do item 7, uma por arquivo, quando algum é dono de outra frente aberta, ou quando
     não há frente gravada, há duas ou mais frentes em execução e algum arquivo tem dono. Sai 0 sem conferir durante merge, rebase ou cherry-pick (com `MERGE_HEAD`), e quando nenhum plano em execução tem tarefa aberta. Com `merge --squash` (`git rev-parse --git-path SQUASH_MSG`, sem `MERGE_HEAD`) confere como commit, e arquivo de outra frente sai 1 com a mensagem do item 7 de integrar com `git merge` (AC-926).
   - `trailer <arquivo da mensagem>`: o miolo do rodapé do commit (D21, item 16). Acha o `T-NNN` do assunto pelo `verificar-plano.sh --dados` dos planos abertos e grava `Plano:` e, com `devs` 2 ou mais, `Frente:` no arquivo, por `git interpret-trailers --in-place`. Saída 0 em silêncio quando grava ou quando nada muda; 1 com `T-NNN é da frente X; esta pasta está na frente Y`. Só o `pecas/hooks/frente-trailer` o chama.
5. **A interface do validador.** `verificar-plano.sh <plano>` valida o plano sozinho, como hoje, e depois
   contra os outros planos abertos da pasta dele (`spec/features/` ou `docs/plans/`; aberto é o do D1, com o
   proposto); com um só plano aberto, a saída é a de hoje, byte a byte. `--donos` imprime, por arquivo de
   tarefa não concluída (`pendente` ou `em-andamento`) de plano em execução, `<arquivo>\t<plano>\t<T-NNN>\t<frente>`
   (e `compartilhado` no lugar do plano quando o arquivo está em `compartilhados:` dos dois lados); o arquivo
   do próprio plano não aparece. Plano inválido não aparece (AC-930), e inválido inclui o que a conferência conjunta reprova (conflito sem ordem, ciclo, começou antes da hora): a causa vai ao stderr, com os dois planos e o arquivo, e o stdout não muda; o plano que espera o citado em `depois:` (D12) também não aparece. Os planos em execução são `aprovado` e, nas features, `em-implementacao` (AC-927). `--ids` imprime `maior id em uso: T-NNN; o plano novo começa em T-<centena>`,
   sobre todos os planos com bloco `plano`. Colisão de id: entre abertos, `FALHA` com os dois planos; com
   concluído, `AVISO`, só na conferência conjunta. Entre um proposto e um em execução (dono ou id), `FALHA` só no
   proposto, com a mensagem `depois: <plano>` ou mudar; o em execução sai como antes. Entre dois em execução, `FALHA` nos dois, e cada mensagem manda declarar `depois: <o outro>` (neste plano, ou no outro) ou mudar; com `depois:` entre eles, os dois passam. `depois: <plano>` com o plano citado aberto e este em
   execução: espera (verde, fora do `--donos`, sem conflito com o citado) enquanto nenhuma tarefa dele começou; com tarefa `em-andamento` ou `concluida`, `FALHA` dizendo o plano citado. Ciclo de `depois:` entre planos abertos: `FALHA` nos planos do ciclo, dizendo o ciclo. A subseção `### Frente <n>` de `## Comunicados` com entrada de
   outra frente: `FALHA`. O mesmo nome no `dev_<n>` de duas ou mais frentes passa, e o campo `compartilhados:` é
   aceito no bloco `plano` (T-907). `verificar-plano.sh --dados <plano>` só imprime, separado por tabulação:
   `devs <n>`; `aberto sim|nao` (o aberto do D1: bloco `plano`, status `proposto` ou `aprovado` e ao menos uma tarefa não concluída); `compartilhados <caminhos separados por vírgula, ou ->`; `dev <n> <nome, ou ->`, uma linha por frente de 1 a `devs`; e, por tarefa, na ordem do bloco,
   `tarefa <T-NNN> <título sem o status> <etapa> <frente, ou -> <refs> <depende> <escreve>`. Sai 0; sem bloco
   `plano`, ou com ciclo (não há etapa), sai 1. O validador não confere prompt em modo nenhum (D14).
6. **O campo `OUTRA FRENTE:`** no retorno da `etapa`, entre `SUBIDAS:` e `RESTA:`: `OUTRA FRENTE: id do
   comunicado, destino e arquivo:linha, um por linha, ou nenhuma`. Lista todo achado que toca arquivo, contrato ou regra de outra frente, bloqueie ou não (D17).
7. **As mensagens.** Da `trava-frente` (cedo, saída 2) e do `indice` (commit, saída 1, uma linha por arquivo),
   a mesma, exata: `<arquivo> é da frente X (plano P, T-NNN). Não edite: registre em ## Comunicados → X, no
   seu arquivo vivo.`, com o caso aberto que já fala do arquivo (`mesmo caso: <id>`) quando houver. Sem frente
   gravada e com duas ou mais frentes em execução: `<arquivo> tem dono (frente X, plano P, T-NNN) e não há
   frente gravada. Grave a sua: frentes.sh frente <plano> [<n>].` Com `merge --squash` e arquivo de outra frente (AC-926), a mensagem é `<arquivo> é da frente X (plano P, T-NNN). Integre com git merge, não com merge --squash.`
8. **O desenho dos arquivos (a casca e o miolo).** `pecas/scripts/frentes.sh` (destino
   `spec/_fontes/frentes.sh`) repassa o subcomando a `frentes/<módulo>.sh` da mesma pasta: `frente`
   a `registro.sh`, `dono` a `dono.sh`, `prompts` e `prompt` a `prompts.sh` (que chama o `readme.sh`, da mesma pasta, e não é subcomando), `trailer` a `trailer.sh`, `assumir` a `assumir.sh`, `comunicar` e `comunicados` a `comunicados.sh`, `ci` a `ci.sh`, `pode-sair` a
   `pode-sair.sh`, `indice` a `indice.sh`, `faixa` a `faixa.sh`, e o resto a `uso.sh`, que imprime o uso e sai 2.
   Subcomando cujo módulo ainda não existe também cai no `uso.sh`.
   `pecas/claude/hooks/trava-frente.py` é um lançador que roda `prumo_frente/regra.py` da pasta dele; o que ele repassa é só 0 ou 2, e qualquer outra saída vira 2 (AC-930). Sem o
   `regra.py`, o lançador cala **só quando roda de dentro do kit** (a pasta dele termina em
   `pecas/claude/hooks`): sai 0, sem nada no stdout nem no stderr (aviso de hook ao usuário só sai no Stop);
   **num projeto instalado** (`.claude/hooks`), sai 2, com `prumo: o miolo da trava-frente não está instalado
   em .claude/hooks/prumo_frente/regra.py. Para usar a trava neste projeto, rode npx @bsdesenv/prumo
   instalar.` no stderr. A T-902 prova os dois ramos com `prumo_frente/lancador.test.py`; a T-916 prova que o
   lançador barra com o `regra.py` no lugar. `pecas/hooks/frente-commit` (destino
   `spec/_fontes/hooks/frente-commit`, sinal `spec`, executável, como o `spec-acompanha`) é chamado pelo
   `pecas/hooks/pre-commit` quando está ao lado dele, antes do filtro ACMR de `pecas/hooks/pre-commit:99` (AC-925); o `.githooks/pre-commit` do kit, que não tem peça ao lado, o chama por `pecas/hooks/frente-commit`, a partir da raiz, **antes** do `exec` (`sh "<raiz>/pecas/hooks/frente-commit" || exit $?`; linha depois do `exec` nunca roda). A peça roda
   `frentes.sh indice` do `spec/_fontes/` do projeto ou do `pecas/scripts/` do kit; se o `frentes/indice.sh`
   não existe, sai 0 em silêncio. As duas pastas, `pecas/scripts/frentes/` e
   `pecas/claude/hooks/prumo_frente/`, entram no `maquina.json` como pasta (a de `prumo_frente` inteira, com
   `regra.py` e `__init__.py`, para que um projeto instalado nunca fique sem o miolo: AC-917), e os testes
   moram dentro delas (`frentes/frentes.test.sh`, `frentes/indice.test.sh`, `prumo_frente/lancador.test.py` e
   `prumo_frente/trava-frente.test.py`), porque o `testar.sh` acha `*.test.*` em qualquer pasta. O sinal
   `runtime` marca `trava-frente.py` e a pasta `prumo_frente`, porque o plugin do OpenCode as usa: o conjunto
   de `tests/manifesto.test.py:93-95` passa de 6 a 8. `frente-commit`, `frentes.sh` e `frentes/` são `spec`. **A casca do rodapé (D21):** `pecas/hooks/frente-trailer` (destino `spec/_fontes/hooks/frente-trailer`, sinal `spec`, executável) roda `frentes.sh trailer "$1"`, do `spec/_fontes/` do projeto ou do `pecas/scripts/` do kit, e repassa o código do miolo, 0 ou 1; se o `frentes/trailer.sh` não existe, sai 0 em silêncio. O `pecas/hooks/commit-msg` a chama (`"$(dirname "$0")/frente-trailer" "$1" || exit $?`) depois do teste da marca de IA e antes do `spec-acompanha` (`pecas/hooks/commit-msg:27`), só quando ela está ao lado, sem mudar nada do que o hook já faz; o `.githooks/commit-msg` do kit, que já existe e termina em `exec`, a chama por `pecas/hooks/frente-trailer`, a partir da raiz, **antes** do `exec` (`sh "<raiz>/pecas/hooks/frente-trailer" "$1" || exit $?`). O miolo `frentes/trailer.sh` é da frente 1 (T-909).
9. **O que a `trava-frente` lê.** Claude Code: `PreToolUse` com o matcher `Edit|Write|MultiEdit|NotebookEdit|Bash`
   e `onFailure: block`; o arquivo vem de `tool_input.file_path` (`NotebookEdit`: `notebook_path`); o `Bash`
   entra só para a regra do D4, que, quando há `agent_type`, barra a **execução** (em posição de comando, também por `sh -c`) de `frentes.sh frente <plano>`, de `frentes.sh assumir`, de `assumir.sh` e de `registro.sh`, não o texto citado: a leitura, `frentes.sh frente` sem argumento, passa (caso `frente-leitura-por-subagente-passa`), e um `grep` desses textos passa (caso `grep-do-texto-passa`); também barra o subagente que escreve o registro pelo caminho de `git rev-parse --git-path prumo-frente` ou pelo `registro.sh` (AC-931), e, com duas ou mais frentes abertas, o que roda `--no-verify`, `-c core.hooksPath=`, `commit-tree` ou `update-ref` (AC-924). A barreira casa `-n` dentro de flags curtas juntas (`-qnm`, em `git commit`), a chave `core.hooksPath` sem caixa, as variáveis `GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_*` e `GIT_CONFIG_VALUE_*`, e `git config ... hookspath`, com os casos `subagente-qnm-barra`, `subagente-hookspath-sem-caixa-barra`, `subagente-git-config-env-barra` e `subagente-git-config-hookspath-barra`; é melhor esforço, e a garantia é a faixa (D13). Essas barreiras do subagente são só do Claude Code (Fora de escopo). A trava sai só 0 ou 2 (AC-930), e nunca
   para achar arquivo. OpenCode: as ferramentas `edit`, `write` e `apply_patch`; o plugin repassa o
   `tool_input` cru, `filePath`, e `patchText` com as linhas `*** Add File:`, `*** Update File:`,
   `*** Delete File:` e `*** Move to:` (o molde do parser é `pecas/claude/hooks/safety-net.sh:626`; a tabela de
   ferramentas é `pecas/opencode/plugins/safety-net.js:39`). Vale com e sem `agent_type`. Caminho relativo
   resolve contra a raiz do projeto (`CLAUDE_PROJECT_DIR`, ou o `cwd` do evento), com `git -C <raiz>`.
10. **A regra estreita da `trava-escrita` (D8).** Barra: (a) `python3 -c`, `node -e`, `perl -e` e `ruby -e`
    cujo código abre arquivo do projeto para escrita; (b) a saída desses interpretadores redirecionada para
    arquivo do projeto; (c) `bash -c`, `sh -c` e `eval`, com o achador rodando de novo na string de dentro.
    Passam, sem mudar o teste de hoje: todos os casos `passa` que já existem, e mais `pip freeze >
    requirements.txt`, `git show HEAD:f > f`, `jq . a.json > f` e `cd $VAR && make > out`. Um `cd` com `$` que não se resolve, com heredoc e `python3 -c` depois dele, passa (AC-932). Fora: `cp`, `mv`,
    `dd`, `awk` e `python3 script.py`.
11. **As linhas `ci:` e `integracao:` no `convencoes.md`.** Na seção "Commit e release" do `convencoes.md`, uma
    linha que começa por `ci: ` e traz o comando, ou `ci: -` quando o projeto não tem CI. O comando sai 0 em
    verde, 3 em pendente (o `frentes.sh ci` traduz esse 3 em `pendente` e não o repassa, item 4) e qualquer outro código em vermelho. O `frentes.sh ci` lê a linha em
    `spec/convencoes.md`; sem a linha e sem a pasta `.github/workflows/`, `sem CI`; sem a linha e com a pasta, lê todos os runs do commit, de todos os workflows (`gh run list --commit "$(git rev-parse HEAD)" --json status,conclusion`, com os 40 hexadecimais: com o sha curto o `gh` devolve `[]`): verde se todos terminaram com `success`, `skipped` ou `neutral`, vermelho se algum falhou, pendente se algum não terminou, e `ci: sem run (<sha>)`, saída 0, se o commit não tem run algum; com a pasta e o `gh` ausente, ou com o próprio `gh run list` saindo com código diferente de 0 e mensagem de login (não se confere por `gh auth status`, que sai 1 se qualquer host tiver problema), `ci: sem gh (pulado)`, saída 0, e não `sem CI` (D16); qualquer outra falha do `gh run list` (rede, limite, repositório sem acesso) dá `ci: sem conferência (<primeira linha do erro>)` (D22, item 4). Junto, a linha `integracao: <branch>`, que é a branch de integração do `frentes.sh faixa`
    compara com `HEAD --not origin/<integracao>` (item 4); sem a linha, `desenv`, a branch do push da skill (`pecas/spec/SKILL.md:128`); ref que não existe sai 1 na faixa. A
    T-923 escreve as duas linhas no template, a T-913 lê a `ci:` e a T-919 lê a `integracao:`, pelo formato daqui.
12. **A medida da cadeia (T-901 para T-922).** Sob `### Frente 0` de `## Execução`, duas linhas que começam
    por `Medida da cadeia (claude):` e `Medida da cadeia (opencode):`, cada uma com a versão do binário, o
    comando, a saída curta, o código de saída e `aninha: sim|não`; e, se algum runtime não aninha, a linha
    `Saída para o runtime que não aninha:` com o que a skill passa a mandar.

13. **O prompt da frente (D14).** Só com `devs` 2 ou mais, para as frentes 1 a `devs`. Caminho:
    `<pasta dos planos>/<plano>/frente-<n>/prompt.md` (D19; a pasta do plano é irmã de `<plano>.md`). A pasta do plano não é plano: o validador só lê o `*.md` do primeiro nível da pasta dos planos, e nenhum outro verificador a lê
    como tal. **Entradas, e só elas:** o bloco `plano` (`devs`, `compartilhados:` e, de cada tarefa, id, título
    sem o status, `refs`, `depende`, `escreve`, `frente`), a etapa que o validador calcula, a seção
    `## Orientação por frente`, subseção `### Frente <n>`, com as linhas `objetivo:`, `da fundação:` e
    `cuidado:` (as duas primeiras com texto; `cuidado: -` vale), e a `integracao:` do `convencoes.md` (padrão
    `desenv`). Status, `dev_<n>`, `## Comunicados`, `## Execução` e o relógio não entram: a mesma entrada dá o
    mesmo byte. `{frentes}` e `{validador}` são os caminhos dos dois scripts a partir da raiz do repositório.
    Comandos: `prompts <plano>` grava os prompts e o README (item 15), apaga o prompt órfão e imprime os caminhos (o órfão é `frente-<n>/prompt.md` com `<n>` fora de 1 a `devs`, procurado dentro da pasta do plano; o `guia.md` e o resto da pasta ficam, e a pasta `frente-<n>` que ficou vazia sai); falta de
    orientação sai 1 com a frente e o campo; com `devs: 1`, `um dev só: sem prompt`, saída 0.
    `prompts --conferir [--so-prompts] <plano>` não grava: 0 quando os prompts e o README são iguais ao gerado, 1 com uma linha por falha,
    `prompt falta|velho|órfão: <caminho>. Rode: {frentes} prompts <plano>` ou `README falta|velho: <caminho>. Rode: {frentes} prompts <plano>`; `--so-prompts` não olha o README (é o que o `assumir` e o `pode-sair` usam, D20). `prompts --hash <plano>` imprime o
    `git hash-object --stdin` dos arquivos salvos, concatenados na ordem das frentes 1 a `devs`; com prompt
    faltando, saída 1. Com o plano ignorado pelo git, `prompts <plano>` e `prompts --hash` saem 1 dizendo
    que a pasta do plano precisa ser versionada, e `prompts --conferir` sai 0 com `plano fora do git: sem
    conferência de prompt`. `prompt <alvo>` imprime o arquivo salvo; o alvo é `<plano>.<n>`, `T-NNN` (o prompt da frente dona) ou `<n>`; `<n>` em mais de um plano aberto
    lista os ids e sai 2; tarefa da frente 0, frente ou plano que não existe, saída 2. **Integração `main` ou
    `master`:** o gerador troca duas linhas do molde, e só elas (a `integracao:` é entrada, e a mesma entrada
    segue dando o mesmo byte). A do envio vira "No fim de cada etapa e logo depois de cada comunicado: `git
    fetch`, rebase na `origin/{integracao}` e portão do projeto verde. Não envie para `{integracao}`: envie o
    seu branch e abra um PR; o merge é do dono. Conflito em arquivo que não é seu: pare e pergunte.", e, em
    "Pronto quando", o trecho "o trabalho está em `origin/{integracao}`" vira "o trabalho está num PR para
    `{integracao}`". O molde:

    ```text
    # Prompt da frente {frente}

    > id {frente} · plano [{plano}.md](../../{plano}.md) · tarefas {T-AAA, T-BBB} · gerado por `{frentes} prompts {plano}`: não edite

    Você executa só a frente {n} de {devs} do plano `{caminho}`. O plano é a fonte; isto é o recorte dele.

    ## Objetivo
    {objetivo}

    ## O que a fundação entregou
    {da fundação}

    ## Cuidado
    {cuidado}

    ## Antes da primeira edição
    1. Rode sempre `sh {frentes} assumir {frente}` (pode repetir: ele confere o dono em origin). Recusado, pare e diga ao dev o motivo.
    2. Trabalhe no branch `frente/{frente}`.
    3. Do plano, leia só `## Contratos`, os blocos das suas tarefas com o `contexto` de cada uma, os `#### AC-` listados nos `refs` delas e as decisões `D` que o `contexto` citar. Nunca o plano inteiro.
    4. Depois do `git fetch`, a próxima é a primeira de "Suas tarefas" que não está `[concluida]` e cujas dependências estão concluídas na `origin/{integracao}` ou no seu branch.

    ## Suas tarefas, na ordem
    ### {T-NNN} · etapa {e} · {título}
    - critérios: {refs}
    - depende de: {cada dependência com a frente dela: "T-AAA (fundação)", "T-BBB (sua)"; "-" sem dependência}
    - escreve: {escreve}

    ## Regras
    - Escreva só no que suas tarefas listam em `escreve`, nos compartilhados ({compartilhados ou "-"}) na sua própria entrada, e, no plano, no status das suas tarefas e na sua subseção `### Frente {n}`. O commit recusa arquivo de outra frente.
    - Um commit por tarefa, com o `T-NNN` na mensagem, só com a `prova` e o `verifica` dela verdes. O rodapé `Plano:` e `Frente:` o hook do commit-msg grava: não o digite.
    - Achou algo que toca arquivo, contrato ou regra de outra frente, bloqueie ou não: comunicar, com `sh {frentes} comunicar <frente|todas> "<achado com arquivo:linha, ou comando e saída>"` (o comando grava o `@<commit-base>` antes do texto, e o `arquivo:linha` vale nesse commit). Se o subcomando sair com o uso (ainda não existe), grave à mão no formato que o `Cuidado` traz, com o `@` da base, `git rev-parse --short "$(git merge-base HEAD origin/{integracao})"` depois de `git fetch origin {integracao}`. Não conserte o arquivo dela.
    - No começo de cada etapa: `git fetch`, rebase na `origin/{integracao}` e `sh {frentes} comunicados`. Se o subcomando sair com o uso (ainda não existe), leia só a seção `## Comunicados` do plano, como está em `origin/{integracao}`.
    - No fim de cada etapa e logo depois de cada comunicado: `git fetch`, rebase na `origin/{integracao}`, portão do projeto verde e `git push origin HEAD:{integracao}`, nunca `--force`. Conflito em arquivo que não é seu: pare e pergunte.
    - Dependência da fundação que ainda não está em `origin/{integracao}`: não faça a tarefa, siga nas que não dependem dela e diga ao dev o que espera.
    - Merge na `main`, tag, publicação e mudança no que `## Contratos`, um `AC-` ou uma decisão `D` fixam são do dono: pare e pergunte.
    - Dúvida que o plano não responde: pergunte ao dev, não escolha por conta própria.

    ## Pronto quando
    Suas tarefas estão `[concluida]`, `sh {validador} {caminho}` sai 0, o portão do projeto está verde, o trabalho está em `origin/{integracao}` e a sua subseção de `## Execução` diz o que foi feito e o que ficou.
    ```
14. **O `assumir` (D15).** `assumir <alvo> [--nome <nome>] [--de <nome atual>]`; o alvo é `<plano>.<n>` ou `<n>`
    (ambiguidade como no item 13), com n de 1 a `devs`; `<i>` é a branch de integração (item 11). Nesta ordem,
    e qualquer recusa sai sem gravar nada:
    (1) nome: `--nome` ou `git config user.name`; vazio, `root` ou `ubuntu`, saída 2 pedindo `--nome`;
    (2) `git worktree prune`; sem remoto `origin`, saída 1; `git fetch origin
    +refs/heads/<i>:refs/remotes/origin/<i>`, e o plano e os prompts são lidos **de lá**;
    (3) quem já é o dono: com `dev_<n>` seu (nome e e-mail, como no passo 6) e esta pasta já registrada nesta
    frente, só confere plano em execução, prompts iguais e o hash da linha `Prompts conferidos:` igual ao de
    `prompts --hash` (divergiu ou falta a linha, saída 1) e imprime o prompt, saída 0, **sem exigir árvore
    limpa**;
    (4) a pasta de trabalho: árvore suja, saída 1; registro com outra frente que ainda tem tarefa aberta,
    saída 1 com o comando `git worktree add` para a nova;
    (5) o plano: ignorado pelo git ou ausente em `origin/<i>`, saída 1 dizendo que a pasta do plano precisa ser
    versionada; plano em execução, frente 0 toda concluída, linha `Prompts conferidos:` com o hash igual ao de
    `prompts --hash` e `prompts --conferir --so-prompts` verde, senão saída 1 com o motivo;
    (6) o dono: `dev_<n>` com outro nome, sem `--de` igual a ele, saída 1 com `frente <frente> está com <nome>`.
    Com o mesmo nome, o autor do commit `docs(plans): <nome> assume a frente <frente>` em `origin/<i>` com
    e-mail diferente do seu `git config user.email` é outra pessoa, recusada do mesmo jeito; sem esse commit
    (nome gravado por PR, por exemplo), vale o nome. O formato `dev_<n>: <nome>` não muda;
    (7) antes de gravar no remoto: `refs/heads/frente` livre (um branch chamado `frente` impede
    `frente/<frente>`) e `frente/<frente>` fora de outro worktree, senão saída 1. Dono que já é você pula para
    (9). Havendo o que gravar e `<i>` igual a `main` ou `master`, saída 1 mandando gravar `dev_<n>` por PR;
    (8) num worktree temporário em `origin/<i>`: grava a linha `dev_<n>: <nome>` no bloco `plano`, gera o README de novo (`prompts <plano>`: os prompts já estão iguais, só o `quem pegou` do README muda e o `prompts --hash` não muda) e, com `--de`,
    no mesmo commit, um comunicado para a frente na subseção `### Frente <n>` de `## Comunicados` dizendo a
    troca de dono (id do item 2, da própria frente); roda o validador no plano alterado (reprovou: saída 1,
    nada enviado); commita (`docs(plans): <nome> assume a frente <frente>`, com os trailers `Plano: <plano>` e `Frente: <frente>` gravados por `git interpret-trailers`, porque o assunto não tem `T-NNN` e o hook não os poria) com os hooks do checkout principal,
    por `git -c core.hooksPath=<caminho absoluto resolvido no checkout principal, de forma portátil no macOS>`;
    envia com `git push --porcelain origin HEAD:<i>`. Todo `[rejected]` volta ao (2), até três vezes; outra
    falha de push ou hook, saída 1 com a mensagem do git (branch protegido: o dev grava `dev_<n>` por PR e
    depois roda `frente`, com o mesmo `--nome` se usou). O worktree temporário sai por `trap` de `EXIT`, mais `trap 'exit 1' HUP INT TERM`;
    (9) troca para `frente/<frente>` (criado de `origin/<i>`; se já existe, só troca, sem reset), grava o
    registro por `registro.sh` e imprime o prompt, saída 0. Nunca `--force`, `--no-verify`, `reset` ou `stash`.
    `--de` só depois de a pessoa confirmar a troca de dono.

15. **A linha do id e o README (D19, D20).** Só com `devs` 2 ou mais; com `devs: 1`, `prompts` não grava pasta nenhuma.
    **A linha do id** é a primeira de todo arquivo gerado (o prompt, o README e, no plano 051226-6, o guia), uma linha só:
    `> id <frente> · plano [<plano>.md](<link>) · tarefas T-AAA, T-BBB · gerado por `<comando>`: não edite`. No prompt o
    id é a frente completa do item 2 (`<plano>.<n>`) e as tarefas são as da frente; no README o id é o do plano (`<plano>`)
    e as tarefas são todas as do plano. O link é relativo ao arquivo: `../../<plano>.md` no `frente-<n>/prompt.md` e
    `../<plano>.md` no README (nos projetos, a pasta dos planos é `spec/features/`). As tarefas seguem a ordem do grafo
    (etapa, depois id), separadas por vírgula e espaço; o `<comando>` é `{frentes} prompts <plano>`. A linha não leva
    status nem nome de dev e é parte do arquivo: o `--conferir` acusa `velho` quando alguém a edita.
    **O README** (`<pasta do plano>/README.md`) sai do `verificar-plano.sh --dados` (item 5: `devs`, `compartilhados`, `dev
    <n>` e as tarefas com frente, `depende` e `escreve`), por `frentes/readme.sh`, que o `prompts.sh` chama; nada mais entra
    (status, comunicados e relógio ficam de fora, e a mesma entrada dá o mesmo byte). Depois da linha do id, nesta ordem:
    (a) `## As frentes`, tabela `frente | id | quem pegou | tarefas | prompt | guia`, uma linha por frente de 0 a `devs`;
    `quem pegou` é o `dev_<n>` (`-` sem nome, e sempre na frente 0); `prompt` e `guia` são links relativos
    (`frente-<n>/prompt.md`, `frente-<n>/guia.md`; `-` na frente 0), e o do guia sai mesmo antes de o 051226-6 gerar o
    arquivo; (b) `## O grafo`, um bloco `mermaid` (`flowchart TD`) com um `subgraph` para a fundação e um por frente, as
    tarefas como nós (`T-NNN` e o título) e uma seta de cada dependência para a tarefa que depende dela, as de fora da
    frente incluídas; (c) `## Qual arquivo é de quem`, os arquivos do `escreve` agrupados por pasta (ordem alfabética), cada
    um com a frente e as tarefas donas, `compartilhado` nos do campo `compartilhados:`, e sem o arquivo do próprio plano;
    (d) `## Commits de uma frente`, o `git log --grep '^Frente: <id>$'` de cada frente de 1 a `devs` (o rodapé é o item 16).
16. **O rodapé do commit (D21).** A cadeia é `pecas/hooks/commit-msg` e `.githooks/commit-msg` → `pecas/hooks/frente-trailer
    "$1"` (casca, frente 0) → `frentes.sh trailer "$1"` → `frentes/trailer.sh` (miolo, frente 1). O miolo: (1) lê o assunto
    (a primeira linha) e acha os `T-NNN` com fronteira à esquerda, `grep -oE '(^|[^[:alnum:]_-])T-[0-9]+' | grep -oE 'T-[0-9]+'` (`CHAT-905`, chave de ticket, não é `T-905`; a fronteira só olha para trás, porque uma à direita consumiria o separador e perderia o `T-906` de `T-905 T-906`); sem nenhum, sai 0 sem mexer; (2) para cada um, roda `verificar-plano.sh --dados`
    nos planos da pasta dos planos com `aberto sim` e acha o plano, o `devs` e a frente (`<plano>` com `devs: 1`,
    `<plano>.<n>` com 2 ou mais, item 2); `T-NNN` sem plano aberto, sai 0 sem mexer; `T-NNN` em mais de um plano aberto, ou
    de frentes diferentes no mesmo assunto, sai 1 e diz quais; (3) com frente gravada que vale (`frentes.sh frente`, item 3)
    diferente da frente do `T-NNN`, sai 1 com `T-NNN é da frente X; esta pasta está na frente Y`, e sem frente gravada não
    recusa (a recusa de arquivo é do `indice`); (4) grava `Plano: <plano>` e, com `devs` 2 ou mais, `Frente: <frente>` por
    `git interpret-trailers --in-place --if-exists replace --if-missing add --trailer ...` (a mensagem refeita, com
    `--amend`, não duplica, e a mensagem do editor, com comentários, passa), cada trailer sozinho na linha, para que `git log
    --grep '^Frente: <id>$'` o ache; (5) sai 0. O miolo sai só 0 ou 1.

## Critérios de aceite

#### AC-900 — Os contratos estão congelados antes de qualquer mecanismo
- Então o `feature.md` traz os campos `compartilhados:` e `depois:`, as seções `## Comunicados` e `## Execução` com a subseção por frente e a linha `pode sair:`
- E este plano tem a seção `## Contratos` com a interface do `frentes.sh`, o registro da frente, o campo `OUTRA FRENTE:`, as mensagens, o matcher da `trava-frente`, a regra estreita da `trava-escrita` e as linhas `ci:` e `integracao:`
- E a seção `## Contratos` traz o que a D16 e a D5 fixam: o `ci --fechar`, o `ci: sem gh (pulado)`, o `ci: sem run` e o `@<sha curto da base>` das três formas do `comunicar`

Verificação:
1. `test -z "$(for t in 'compartilhados:' 'depois:' 'mesmo caso:' 'fechado:' 'pode sair:' '### Frente'; do grep -qF -- "$t" pecas/spec/templates/feature.md || echo "$t"; done)"` (sem saída e código 0; antes da T-900 imprime os seis termos que faltam e sai 1)
2. `awk '/^## /{f=($0 ~ /^## Contratos/)} f' docs/plans/051226-2-frentes-sem-brecha.md | grep -c "frentes.sh comunicar\|frentes.sh indice\|OUTRA FRENTE:\|prumo-frente\|apply_patch"` (5 ou mais; só a seção conta, e antes da T-900 a seção não existe e o número é 0)
3. `test -z "$(for t in 'ci --fechar' 'sem gh (pulado)' 'sem run' '@<sha curto da base>' 'sem conferência (<primeira linha do erro>)' 'frente-trailer' 'frente-<n>/prompt.md' 'git log --grep'; do awk '/^## /{f=($0 ~ /^## Contratos/)} f' docs/plans/051226-2-frentes-sem-brecha.md | grep -qF -- "$t" || echo "$t"; done)"` (sem saída e código 0; antes da T-900 a seção não existe e imprime os oito termos)

#### AC-901 — A obra: o validador confere os planos abertos juntos (D1)
- Dado dois planos abertos na mesma pasta, com tarefas que não se conflitam
- Quando se roda `sh pecas/scripts/verificar-plano.sh` sobre um deles
- Então o validador confere o plano sozinho e depois contra o outro, e sai 0
- E plano concluído, ou sem linha de status, não entra no conjunto, e o plano só proposto entra
- E um proposto com conflito de dono ou de id com um plano em execução reprova só ele, com `depois: <plano>` ou mudar na mensagem, e o plano em execução sai igual a antes

Verificação:
1. `grep -q 'abertos-passa' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (a linha final traz `0 falha(s).`; o caso `abertos-passa` sai 0 com os dois planos)
2. `grep -q 'concluido-fora' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (casos `concluido-fora`, `sem-status-fora` e `proposto-entra`: o arquivo em duas tarefas só reprova entre abertos, e o proposto que colide com o aprovado reprova sozinho)

3. `grep -q 'proposto-conflito-reprova' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (caso `proposto-conflito-reprova`, com dono e com id: saída 1 com `FALHA` só no proposto e a mensagem `depois:`; o plano em execução sai 0 com o mesmo conflito)

#### AC-902 — O id é único entre os planos abertos (D2)
- Dado dois planos abertos que usam o mesmo `T-NNN`
- Quando o validador roda
- Então ele reprova e diz os dois planos
- E o id repetido com plano concluído é aviso e sai 0, e dois planos concluídos com o mesmo id passam
- E `sh pecas/scripts/verificar-plano.sh --ids` diz a centena em que o plano novo começa
- E com um proposto e um em execução que usam o mesmo `T-NNN`, reprova só o proposto (D1)

Verificação:
1. `grep -q 'id-repetido-reprova' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (casos `id-repetido-reprova` e `id-repetido-proposto-reprova`: saída 1 e a linha `FALHA` cita os dois planos)
2. `grep -q 'id-repetido-concluido-aviso' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (casos `id-repetido-concluido-aviso`: saída 0 e uma linha `AVISO` com o concluído, só com dois abertos; e `id-repetido-concluidos-passa`: saída 0)
3. `sh pecas/scripts/verificar-plano.sh --ids docs/plans/051226-2-frentes-sem-brecha.md | grep -c "^maior id em uso: T-[0-9]*; o plano novo começa em T-[0-9]*00$"` (1)
4. `grep -q 'proposto-conflito-reprova' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (o caso do AC-901, com id repetido: a `FALHA` sai só para o proposto)

#### AC-903 — Um dono por arquivo, com os compartilhados (D3)
- Dado dois planos abertos cujas tarefas não concluídas escrevem o mesmo arquivo
- Quando o validador roda
- Então ele reprova e diz o dono: plano, tarefa e frente
- E a tarefa `em-andamento` também é dono, a `concluida` solta o arquivo, e o arquivo do próprio plano nunca tem dono
- E o mesmo arquivo em `compartilhados:` dos dois lados passa
- E com um proposto e um em execução que escrevem o mesmo arquivo, reprova só o proposto (D1)

Verificação:
1. `grep -q 'dono-reprova' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (caso `dono-reprova`: a saída traz plano, `T-NNN` e `frente`)
2. `grep -q 'dono-em-andamento' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (casos `dono-em-andamento-reprova`, `dono-concluida-passa` e `dono-arquivo-vivo-livre`)
3. `grep -q 'compartilhado-passa' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (caso `compartilhado-passa`: saída 0; e `compartilhado` só de um lado reprova)
4. `grep -q 'proposto-conflito-reprova' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (o caso do AC-901, com dono: a linha `FALHA` do proposto diz plano, tarefa e frente do em execução)

#### AC-904 — A frente da sessão fica gravada por checkout (D4)
- Dado dois worktrees do mesmo repositório e do mesmo usuário do git
- Quando cada um grava uma frente diferente com `frentes.sh frente <plano> <n>`
- Então cada worktree lê a própria frente, e nenhum arquivo novo aparece no `git status`
- E sem frente gravada o comando sai 1 com `sem frente gravada`
- E o registro cujo `dev:` difere do `dev_<n>` preenchido em `origin/<integracao>` vale como sem frente gravada, no `frente`, na trava, no `indice` e na `faixa`, e `frente <plano> <n>` recusa; com `dev_<n>` vazio ou sem origin, vale o registro
- E `frente <plano> <n> --nome <nome>` grava e compara por esse nome, e não pelo `git config user.name`

Verificação:
1. `sh pecas/scripts/frentes/registro.test.sh` (caso `frente-por-worktree`: as duas frentes lidas em separado)
2. `sh pecas/scripts/frentes/registro.test.sh` (caso `frente-sem-status`: `git status --short` vazio depois de gravar e sem frente: saída 1)
3. `grep -q 'registro-de-ex-dono' pecas/scripts/frentes/registro.test.sh && sh pecas/scripts/frentes/registro.test.sh` (caso `registro-de-ex-dono`: `frente` sai 1 e `frente <plano> <n>` recusa; com `dev_<n>` vazio e sem origin, o registro vale)
4. `grep -q 'indice-ex-dono-barra' pecas/scripts/frentes/indice.test.sh && sh pecas/scripts/frentes/indice.test.sh` (caso `indice-ex-dono-barra`: o `indice` e a `faixa` recusam o arquivo com dono)
5. `grep -q 'ex-dono-barra' pecas/claude/hooks/prumo_frente/trava-frente.test.py && python3 pecas/claude/hooks/prumo_frente/trava-frente.test.py` (caso `ex-dono-barra`: a escrita no arquivo com dono sai 2)
6. `grep -q 'frente-com-nome' pecas/scripts/frentes/registro.test.sh && sh pecas/scripts/frentes/registro.test.sh` (caso `frente-com-nome`: com `dev_<n>` igual ao `--nome` e diferente do `user.name`, grava e a leitura vale)

#### AC-905 — O comunicado tem id de data e hora e chega à frente dona (D5)
- Dado a frente 1 do plano `051226-2-frentes-sem-brecha` com a frente gravada e a frente 2 como dona de um arquivo
- Quando a frente 1 roda `frentes.sh comunicar 051226-2-frentes-sem-brecha.2 "<achado>"`
- Então a entrada nasce em `## Comunicados` do arquivo vivo da frente 1, com o id `C-<ddmmaa>-<hhmm>-051226-2-frentes-sem-brecha.1`
- E dois comunicados da mesma frente no mesmo minuto ganham ids diferentes, o segundo com sufixo `b`
- E o `frentes.sh comunicados` da frente 2 mostra o caso e uma segunda leitura diz `sem comunicados novos`
- E o validador reprova entrada fora do formato, id repetido, destino que não é frente aberta, e `mesmo caso` ou `fechado` que citam id inexistente

Verificação:
1. `sh pecas/scripts/frentes/frentes.test.sh` (caso `comunicar`: a linha gravada casa com `^- \*\*C-[0-9]{6}-[0-9]{4}-[a-z0-9-]+\.1 → [a-z0-9-]+\.2:\*\*`)
2. `sh pecas/scripts/frentes/frentes.test.sh` (caso `mesmo-minuto`: o segundo id termina em `.1b`)
3. `sh pecas/scripts/frentes/frentes.test.sh` (caso `comunicados`: o caso aparece uma vez e some na segunda leitura)
4. `grep -q 'comunicado-formato' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (casos `comunicado-*`: quatro reprovas, uma por regra, e o formato certo passa)

#### AC-906 — A trava-frente barra a escrita em arquivo de outra frente, antes da escrita (D6a)
- Dado dois planos abertos e a frente 1 gravada, com um arquivo que é só da frente 2
- Quando a frente 1 tenta escrever esse arquivo pelas ferramentas de arquivo: `Edit`, `Write`, `MultiEdit` e `NotebookEdit` (`file_path` e `notebook_path`) no Claude Code, `edit`, `write` e `apply_patch` (`filePath` e `patchText` com Add, Update, Delete e Move) no OpenCode, com ou sem `agent_type`
- Então a trava sai 2 com a mensagem do contrato, e cita o caso aberto que já fala do arquivo
- E arquivo compartilhado e arquivo sem dono passam, e o Bash não é olhado por esta camada para achar arquivo (é do commit, AC-918; a regra de quem grava e as brechas do subagente são de AC-922, AC-924 e AC-931)
- E sem frente gravada e com duas frentes abertas, o arquivo que tem dono é barrado com a ordem de gravar a frente
- E o plugin do OpenCode obedece à mesma trava

Verificação:
1. `python3 pecas/claude/hooks/prumo_frente/trava-frente.test.py` (casos das sete ferramentas, com a mensagem exata, e `sessao-principal-barra`, sem `agent_type`)
2. `python3 pecas/claude/hooks/prumo_frente/trava-frente.test.py` (casos `compartilhado-passa`, `sem-dono-passa` e `bash-passa`: `cp` para arquivo de outra frente sai 0 aqui)
3. `python3 pecas/claude/hooks/prumo_frente/trava-frente.test.py` (casos `sem-frente-com-duas-abertas`, `cita-o-caso-aberto`, com `mesmo caso:` na saída, e `registro-velho-passa`)
4. `grep -c 'trava-frente' pecas/opencode/plugins/safety-net.test.mjs && node pecas/opencode/plugins/safety-net.test.mjs` (o `grep` dá 1 ou mais, e a linha final traz `0 falharam`; casos de `edit`, `write` e `apply_patch`, nos dois sentidos)

#### AC-907 — A etapa leva o achado de fora e lê o que chegou (D6b e D6c)
- Então a peça `etapa` devolve o campo `OUTRA FRENTE:` entre `SUBIDAS:` e `RESTA:`
- E a `etapa` grava o achado de fora pelo `frentes.sh comunicar`, no commit da tarefa, e lê `frentes.sh comunicados` no começo, depois do rebase

Verificação:
1. `python3 tests/etapa.test.py | grep -c "OUTRA FRENTE no retorno"` (1 ou mais, na ordem, com mutante que a tira e mutante que a muda de lugar)
2. `python3 tests/etapa.test.py | grep -c "comunicar\|comunicados"` (2 ou mais, nas duas gerações da peça) e `python3 manutencao/gerar-agentes.py --verificar` (sai 0)

#### AC-908 — O CI do último commit da frente decide o portão (D7)
- Dado um projeto com `gh` e o CI vermelho no último commit empurrado pela frente
- Quando se roda `frentes.sh ci`
- Então a saída é `ci: vermelho (<sha>)` e o código de saída é 1
- E verde sai 0, pendente sai 0 com `ci: pendente (sem espera)` (o espera é só do `--esperar`, AC-929) e projeto sem CI diz `sem CI` e sai 0
- E a linha `ci: <comando>` do `convencoes.md` decide quando o projeto não usa GitHub: o comando sai 0 em verde, 3 em pendente e outro código em vermelho, e vale antes do `gh`
- E o texto da skill e da `etapa` manda rodar o `ci` no começo da etapa e antes do push, com CI vermelho virando tarefa de correção em qualquer projeto, e o push que a leva com o portão local verde (pendente espera só com duas ou mais frentes, por `frentes.sh ci --esperar`, até somar 20 minutos, e segue com uma), e antes de "pode sair"

Verificação:
1. `grep -q 'ci-vermelho' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (caso `ci-vermelho`, com `gh` falso no `PATH`: `ci: vermelho` e saída 1)
2. `sh pecas/scripts/frentes/frentes.test.sh` (casos `ci-verde`, `ci-pendente` e `ci-sem-ci`: saídas 0, 0 e 0; `ci-pendente-uma-frente-nao-espera`: com uma frente, `ci --esperar` sai 0 com a linha `ci: pendente (sem espera)`, sem esperar)
3. `sh pecas/scripts/frentes/frentes.test.sh` (casos `ci-comando-verde`, `ci-comando-pendente`, `ci-comando-vermelho` e `ci-comando-antes-do-gh`)
4. `grep -c "frentes.sh ci" pecas/spec/SKILL.md pecas/claude/agents/etapa.md` (cada arquivo com 1 ou mais) e `python3 tests/skill-spec.test.py` (o caso do CI no começo da etapa, antes do push e em "pode sair")

#### AC-909 — A escrita por interpretador é vista, e a trava só soma (D8)
- Dado o achador da `trava-escrita`
- Quando um subagente escreve arquivo do projeto por `python3 -c`, `node -e`, `perl -e` ou `ruby -e`, pela saída de um deles redirecionada para arquivo, ou por `bash -c`, `sh -c` e `eval` com um desses dentro
- Então a `trava-escrita` barra, e o achador roda de novo na string de dentro
- E todo caso que passa hoje segue passando, e passam também `pip freeze > requirements.txt`, `git show HEAD:f > f`, `jq . a.json > f` e `cd $VAR && make > out`
- E cada regra nova tem um mutante que reprova

Verificação:
1. `grep -q 'ruby -e' pecas/claude/hooks/trava-escrita.test.py && python3 pecas/claude/hooks/trava-escrita.test.py` (casos `barra` das quatro linguagens, da saída redirecionada e do `bash -c`, `sh -c` e `eval`; a saída é `0 falharam` com mais de 32 passaram, que é o número de hoje)
2. `grep -q 'pip freeze' pecas/claude/hooks/trava-escrita.test.py && python3 pecas/claude/hooks/trava-escrita.test.py` (os casos `passa` de hoje, sem troca de resultado, e os quatro guardas novos)
3. `python3 pecas/claude/hooks/trava-escrita.test.py` (o mutante de cada regra nova reprova quando a regra sai: `0 falharam`)

#### AC-910 — O pode-sair recusa enquanto um plano diz não, falta a linha, o CI não está verde ou o título não tem tag (D9)
- Dado dois planos abertos com commit desde a última tag
- Quando um deles diz `pode sair: não — motivo`, ou falta a linha, ou o CI não está verde, ou o `CHANGELOG.md` tem título de versão sem a tag
- Então `frentes.sh pode-sair` lista cada plano com a linha e sai 1
- E com todos dizendo `sim`, o CI verde e o título pendente `## Não lançado`, sai 0
- E o `convencoes.md` define o título pendente, diz que o título da versão só nasce no lançamento e traz as linhas `ci:` e `integracao:`

Verificação:
1. `grep -q 'pode-sair-nao' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (casos `pode-sair-nao`, `pode-sair-sem-linha`, `pode-sair-titulo-sem-tag`, `pode-sair-ci-vermelho` e `pode-sair-ci-pendente`: saída 1)
2. `sh pecas/scripts/frentes/frentes.test.sh` (casos `pode-sair-sim` e `pode-sair-sem-ci`: saída 0)
3. `grep -n "Não lançado" pecas/spec/templates/convencoes.md` e `grep -c "^ci: " pecas/spec/templates/convencoes.md` (a primeira acha a linha, a segunda dá 1) e `grep -c "^integracao: " pecas/spec/templates/convencoes.md` (dá 1)

#### AC-911 — O condutor tem peça própria, e a cadeia foi medida (D10)
- Então existe a peça `condutor` no degrau pleno, gerada para os dois runtimes, que só conduz o laço e manda cada etapa a uma `etapa` nova
- E o `## Execução` traz as duas linhas de medida da cadeia sessão → condutor → etapa → executor, uma por runtime, e a skill diz a saída para o runtime que não a permite
- E o mapa de degraus tem uma fonte só: o `ligar-no-kit.py` importa o de `instalador/modelos.py` (o `AGENTES_POR_PAPEL`), monta o do Claude sem o `navegador.md`, que depende do MCP do Chrome e só existe com o opcional, e o conjunto montado passa de quatro agentes a cinco, com o condutor, no degrau pleno

Verificação:
1. `test -f pecas/claude/agents/condutor.md && test -f pecas/opencode/agents/condutor.md && python3 manutencao/gerar-agentes.py --verificar && python3 tests/agentes.test.py && python3 tests/modelos.test.py` (código 0; os dois `test -f` só passam depois da T-902)
2. `grep -c '^Medida da cadeia (' docs/plans/051226-2-frentes-sem-brecha.md` (2, escritas só pela T-901) e `grep -c 'subagent_type: condutor' pecas/spec/SKILL.md` (1 ou mais, depois da T-922) e `python3 tests/skill-spec.test.py` (o condutor no lugar do subagente `etapa`, com a saída do runtime que não aninha)
3. `python3 tests/ligar-no-kit.test.py && grep -q AGENTES_POR_PAPEL manutencao/ligar-no-kit.py && ! grep -qE '"(mecanico|levantamento|etapa)": *"(leve|principal)"' manutencao/ligar-no-kit.py` (a segunda parte pega a cópia do mapa em qualquer forma, `AGENTES = dict(...)` inclusive; o caso do `ligar-no-kit.test.py` confere os cinco agentes, sem o navegador)

#### AC-912 — Guarda de regressão: um dev só, um plano aberto, não vê diferença (D11)
- Dado um projeto com `devs: 1` e um só plano aberto
- Quando se roda o validador, o `frentes.sh`, a trava de frente, o commit e a `trava-escrita`
- Então a saída do validador é igual, byte a byte, à de antes deste plano, e o aviso de id repetido com plano concluído não sai
- E `frentes.sh comunicados`, `ci`, `pode-sair` e `indice` não pedem frente nem comunicado, e a `trava-frente` e o commit não barram nada nem escrevem na tela, mesmo com registro de frente de plano que já fechou
- E a `trava-escrita` não barra nenhum caso que passava hoje
- E, com um dev só e duas features (uma `em-implementacao` e outra `pronta`), nada reprova e nada barra (AC-927)
- E o CI vermelho para também com um dev só, uma das diferenças da guarda, de propósito (AC-929): vira tarefa de correção, entregue a um executor, e o push que a leva passa com o portão local verde, mesmo com o CI anterior vermelho
- E, de propósito, com um dev só (pedido do dono em 05/12/2026, K2, AC-942), o fechamento da fase espera o CI (`ci --fechar`) e, no projeto com `.github/workflows/`, `sem gh` substitui `sem CI` e o `pode-sair` o recusa, como recusa `sem run`
- E, de propósito, com um dev só, o commit com `T-NNN` de plano aberto ganha o rodapé `Plano: <plano>` e nenhum `Frente:` (D21, AC-950)
- E um plano inválido não barra Edit, Write nem Bash (AC-930)

Verificação:
1. `grep -q 'um-plano-igual' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (todos os casos que já existiam, sem troca de resultado, e o caso `um-plano-igual`, que compara com a saída gravada de hoje; a linha final traz `0 falha(s).`)
2. `sh tests/frentes-cenario.test.sh` (a parte `um-dev-so`: `frentes.sh` e `indice` sem exigência e sem saída, trava e commit sem barrar, registro velho ignorado)
3. `python3 pecas/claude/hooks/trava-escrita.test.py` (os casos `passa` de hoje e os quatro guardas do AC-909: `0 falharam`)
4. `grep -q 'pronta-nao-barra' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (caso `pronta-nao-barra`: saída 0 e a linha final `0 falha(s).`)
5. `grep -q 'ci-vermelho-um-dev' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (caso `ci-vermelho-um-dev`: `0 falharam`)
6. `grep -q 'plano-invalido-nao-barra' pecas/claude/hooks/prumo_frente/trava-frente.test.py && python3 pecas/claude/hooks/prumo_frente/trava-frente.test.py` (caso `plano-invalido-nao-barra`: `0 falharam`)
7. `grep -q 'ci-vermelho-correcao-passa' tests/etapa.test.py && python3 tests/etapa.test.py` (caso `ci-vermelho-correcao-passa`: a correção vai ao executor antes do push, e o push que a leva passa com o CI anterior vermelho, também com um dev só; `0 falharam`)
8. `grep -q 'ci-fechar-uma-frente-espera' pecas/scripts/frentes/frentes.test.sh && grep -q 'pode-sair-sem-gh' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (casos `ci-fechar-uma-frente-espera` e `pode-sair-sem-gh`: as duas diferenças do AC-942 valem com um dev só; `0 falharam`)
9. `grep -q 'trailer-um-dev-so-plano' pecas/scripts/frentes/trailer.test.sh && sh pecas/scripts/frentes/trailer.test.sh` (caso `trailer-um-dev-so-plano`: o commit ganha só `Plano:`; `0 falharam`)

#### AC-913 — O cenário de dois worktrees e dois planos funciona de ponta a ponta (D11)
- Dado dois worktrees e dois planos abertos
- Quando a frente A tenta editar arquivo da B, tenta commitá-lo por Bash, grava o comunicado e a B o lê
- Então a edição é barrada, o commit é recusado, o comunicado nasce com id e a B o vê em `comunicados`
- E id repetido reprova o validador, o `CHANGELOG.md` compartilhado passa e o `pode-sair` recusa enquanto um plano diz não
- E duas frentes de um plano só escrevem cada uma na sua subseção, e o rebase de uma sobre a outra não dá conflito

Verificação:
1. `sh tests/frentes-cenario.test.sh` (parte `barrada-e-comunicada`: saída 2 da trava, saída 1 do commit e o id na saída do `comunicar`)
2. `sh tests/frentes-cenario.test.sh` (parte `b-recebe`: o `comunicados` da B mostra o caso)
3. `sh tests/frentes-cenario.test.sh` (partes `id-repetido`, `changelog-compartilhado` e `pode-sair-recusa`)
4. `sh tests/frentes-cenario.test.sh` (parte `um-plano-duas-frentes-rebase`: `git rebase` sai 0 e cada subseção mantém só as entradas da própria frente)

#### AC-914 — A skill, o roteamento e a documentação dizem o que o kit passou a fazer (E4, E5, E7, E8, E9)
- Então a skill diz que o arquivo vivo é o plano em execução nos dois lugares, o registro da frente, os comunicados endereçados, o CI, o `pode sair`, a regra dos ids, o `depois:` e a subseção por frente
- E o `roteamento.md` fala de N frentes, o `convencoes.md` traz a linha `ci:`, a `DOCUMENTACAO.md` tem a seção de várias frentes e o `README.md` uma linha
- E o `CHANGELOG.md` tem a entrada deste plano em `## Não lançado`

Verificação:
1. `grep -c 'frentes.sh frente' pecas/spec/SKILL.md` (1 ou mais; hoje 0) e `python3 tests/skill-spec.test.py` (casos do arquivo vivo, do registro, dos comunicados, do CI, do `pode sair`, dos ids e do `depois:`)
2. `grep -c "frentes.sh" pecas/spec/templates/roteamento.md docs/DOCUMENTACAO.md README.md` (cada arquivo com 1 ou mais) e `python3 manutencao/verificar-links.py && test -z "$(for c in $(grep -ohE '(pecas|manutencao|tests|instalador)/[A-Za-z0-9_./-]+\.(sh|py|md|json|yml|mjs)' docs/DOCUMENTACAO.md README.md CHANGELOG.md ATUALIZAR.md | sort -u); do [ -e "$c" ] || echo "$c"; done)"` e `sh pecas/scripts/verificar.test.sh` (no kit os dois `verificar-*.sh` de `pecas/scripts/` são modelo de projeto e saem 1; o que o kit prova é o link e a citação de caminho da doc e a régua do modelo nas fixtures, Emenda 5)
3. `grep -n "Frentes sem brecha" CHANGELOG.md`

#### AC-915 — A trava de escrita só soma casos: o teste não perde nenhum (D8)
- Dado o `trava-escrita.test.py` como está hoje no kit
- Quando a T-915 o altera
- Então o `git diff` do arquivo contra a `desenv` não tira nenhuma linha e soma ao menos uma: os casos que já existem seguem como estão, e só entram casos novos
- E cada regra nova do D8 (o interpretador com código na linha, a saída dele redirecionada e o `bash -c`, `sh -c` e `eval`) tem um caso `barra` e um mutante que reprova quando a regra sai

Verificação:
1. `b=$(git merge-base HEAD origin/desenv) && test "$(git diff -U0 "$b" -- pecas/claude/hooks/trava-escrita.test.py | grep -c '^-[^-]')" = 0 && test "$(git diff -U0 "$b" -- pecas/claude/hooks/trava-escrita.test.py | grep -c '^+[^+]')" -ge 1` (nenhuma linha tirada e ao menos uma somada; sem a T-915 o segundo teste falha)
2. `python3 pecas/claude/hooks/trava-escrita.test.py` (os casos `passa` de `npm run build > build.log 2>&1` e de `npm test | tee teste.log` seguem com o mesmo resultado, e o mutante de cada regra nova reprova: `0 falharam`)

#### AC-916 — Sem o regra.py, o lançador cala no kit e barra no projeto (D6a)
- Dado a casca `trava-frente.py` e a pasta `prumo_frente/` sem `regra.py`
- Quando o hook recebe uma escrita em qualquer arquivo, rodando de dentro do kit (`pecas/claude/hooks/`)
- Então ele sai 0, com o stdout e o stderr vazios: não há aviso, porque aviso de hook ao usuário só sai no Stop
- E rodando de um projeto instalado (`.claude/hooks/`), sai 2 e o stderr diz o comando que reinstala, `npx @bsdesenv/prumo instalar`
- E com o `regra.py` no lugar, o lançador barra, como prova a T-916 (AC-906)

Verificação:
1. `python3 pecas/claude/hooks/prumo_frente/lancador.test.py` (caso `sem-miolo-no-kit-passa-em-silencio`: saída 0, stdout e stderr vazios)
2. `python3 pecas/claude/hooks/prumo_frente/lancador.test.py` (caso `sem-miolo-no-projeto-barra`: saída 2 e `npx @bsdesenv/prumo instalar` no stderr)
3. `python3 pecas/claude/hooks/prumo_frente/trava-frente.test.py` (caso do lançador com o `regra.py` no lugar, da T-916: barra com a mensagem exata)

#### AC-917 — O maquina.json leva a pasta prumo_frente inteira e o projeto recebe o miolo (D6a)
- Dado o `maquina.json` depois da T-902 e da T-903
- Quando o instalador copia as travas para um projeto temporário
- Então a entrada é a pasta `pecas/claude/hooks/prumo_frente`, e o projeto recebe `regra.py`, `__init__.py` e o lançador, e o `frente-commit` e o `indice.sh`
- E o sinal `runtime` marca as oito entradas do plugin: as seis de hoje, o `trava-frente.py` e a pasta `prumo_frente`

Verificação:
1. `grep -c '"origem": "pecas/claude/hooks/prumo_frente"' maquina.json` (1, uma entrada de pasta; na T-902)
2. `python3 tests/manifesto.test.py | grep -c "marca as oito entradas do plugin"` (1; hoje a linha diz seis e o número é 0)
3. `grep -c 'prumo_frente/regra.py' tests/instalacao.test.sh && sh tests/instalacao.test.sh` (o `grep` dá 1 ou mais; a linha final traz `0 falha(s)`, e a instalação num projeto temporário tem `.claude/hooks/prumo_frente/regra.py`, `spec/_fontes/frentes/indice.sh` e `spec/_fontes/hooks/frente-commit`; depois da T-916 e da T-918)

#### AC-918 — O commit recusa arquivo de outra frente, por qualquer ferramenta (D6a)
- Dado dois planos abertos e a frente 1 gravada, com um arquivo que é só da frente 2
- Quando o arquivo entra no índice por `cp`, `mv`, `dd of=`, `awk`, `{ ...; } > f`, `python3 script.py`, `python3 <<EOF`, `| tee`, `bash -c`, `sh -c` ou `eval`, e a frente 1 roda `git commit`
- Então o commit é recusado (saída 1), com a mensagem do contrato, uma por arquivo, e cita o caso aberto que já fala do arquivo
- E arquivo compartilhado, arquivo sem dono e o arquivo do próprio plano passam, e sem frente gravada e com duas ou mais frentes em execução o arquivo que tem dono é recusado com a ordem de gravar a frente
- E com um dev só e um plano aberto, durante merge ou rebase, e com registro de plano que já fechou, o commit passa sem saída
- E o `git` roda com `-C <raiz>`: o `indice` rodado de uma subpasta confere igual

Verificação:
1. `sh tests/frentes-cenario.test.sh` (parte `commit-barrado`: cada um dos onze jeitos de escrever sai 1 com a mensagem do contrato)
2. `grep -q 'indice-cita-o-caso-aberto' pecas/scripts/frentes/indice.test.sh && sh pecas/scripts/frentes/indice.test.sh` (casos `indice-barra`, `indice-cita-o-caso-aberto`, `indice-compartilhado-passa`, `indice-sem-dono-passa`, `indice-arquivo-vivo-passa` e `indice-sem-frente-com-duas-abertas`)
3. `sh pecas/scripts/frentes/indice.test.sh` (casos `indice-um-dev-so`, `indice-merge-passa`, `indice-rebase-passa` e `indice-registro-velho-passa`: saída 0 e nada na tela)
4. `sh pecas/scripts/frentes/indice.test.sh` (caso `indice-de-subpasta`) e `grep -c 'chama a frente-commit' pecas/hooks/versionamento.test.sh && sh pecas/hooks/versionamento.test.sh` (o `grep` dá 1 ou mais, e a linha final traz `0 falharam`)

#### AC-919 — A frente tem identidade por plano, com ou sem devs (D4, D5)
- Dado um plano com `devs: 1` e outro com `devs: 2`
- Quando se roda `frentes.sh frente 051226-3-a-etapa-no-degrau-pleno` e `frentes.sh frente 051226-2-frentes-sem-brecha 1`
- Então a frente do primeiro é `051226-3-a-etapa-no-degrau-pleno` e a do segundo é `051226-2-frentes-sem-brecha.1`; `frente 051226-3-a-etapa-no-degrau-pleno 1` sai 2, e `frente 051226-2-frentes-sem-brecha` sem número sai 2
- E o id do comunicado leva a frente completa, `C-<ddmmaa>-<hhmm>-051226-2-frentes-sem-brecha.1`, e o destino só aceita frente aberta completa ou `todas`

Verificação:
1. `grep -q 'frente-um-dev' pecas/scripts/frentes/registro.test.sh && sh pecas/scripts/frentes/registro.test.sh` (caso `frente-um-dev`: grava `frente 051226-3-a-etapa-no-degrau-pleno`; e `frente-n-devs`: grava `frente 051226-2-frentes-sem-brecha.1`; os dois pedidos errados saem 2)
2. `sh pecas/scripts/frentes/frentes.test.sh` (casos `comunicar-id-frente-completa` e `comunicar-destino-invalido`: o id termina em `-051226-2-frentes-sem-brecha.1` e o destino `2` sozinho sai 2)

#### AC-920 — A ordem entre planos: o depois (D12)
- Dado um plano em execução com `depois: <plano>` e o plano citado ainda aberto
- Quando o validador roda
- Então o plano que já começou (tarefa `em-andamento` ou `concluida`) reprova e diz o plano citado; o que ainda não começou espera e passa, o plano só proposto com `depois:` passa, e o citado concluído passa; o ciclo de `depois:` reprova
- E a skill diz a regra do `depois:`, e este plano declara `depois: 051226-1-orientar-o-uso` no bloco `plano`, a partir da T-910

Verificação:
1. `grep -q 'depois-reprova' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (casos `depois-reprova`: saída 1 com o plano citado na linha `FALHA`; `depois-proposto-passa` e `depois-concluido-passa`: saída 0)
2. `grep -cF 'depois: <plano>' pecas/spec/SKILL.md` (1 ou mais; hoje 0) e `grep -c 'depois: 051226-1-orientar-o-uso' docs/plans/051226-2-frentes-sem-brecha.md` (1 ou mais)

#### AC-921 — Num plano só com dois devs, cada frente escreve na sua subseção (D5)
- Dado um plano com `devs: 2` e o arquivo vivo com `### Frente <n>` em `## Comunicados` e em `## Execução`
- Quando a frente 1 roda `frentes.sh comunicar` e o validador confere o plano
- Então a entrada nasce sob `### Frente 1`, e entrada com id da frente 1 sob `### Frente 2` reprova
- E o formato antigo, `## Comunicados para a outra frente`, passa sem conferência

Verificação:
1. `grep -q 'comunicar-na-subsecao' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (caso `comunicar-na-subsecao`: a linha sai sob `### Frente 1`)
2. `grep -q 'comunicado-subsecao-errada' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (caso `comunicado-subsecao-errada-reprova`: saída 1)
3. `grep -q 'formato-antigo' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (caso `formato-antigo-passa`, sobre uma cópia da seção de `docs/plans/041226-5-componentes-do-atualizar.md:529`: saída 0)

#### AC-922 — Quem grava a frente é a sessão do dev (D4)
- Dado o Claude Code e um subagente (evento com `agent_type`)
- Quando o subagente roda `frentes.sh frente 051226-2-frentes-sem-brecha 1`, também por `sh -c`
- Então a `trava-frente` sai 2 e diz que a frente é da sessão do dev, e a sessão principal passa
- E o `frentes.sh comunicar` e a leitura `frentes.sh frente`, sem argumento, do subagente passam, e a skill diz a regra e o limite do OpenCode

Verificação:
1. `grep -q 'frente-por-subagente-barra' pecas/claude/hooks/prumo_frente/trava-frente.test.py && python3 pecas/claude/hooks/prumo_frente/trava-frente.test.py` (casos `frente-por-subagente-barra` e `frente-pela-sessao-passa`)
2. `python3 pecas/claude/hooks/prumo_frente/trava-frente.test.py` (casos `comunicar-por-subagente-passa` e `frente-leitura-por-subagente-passa`) e `grep -c 'sessão do dev' pecas/spec/SKILL.md` (1 ou mais; hoje 0)

#### AC-923 — A ordem do grafo: a T-901 decide antes, e a T-910 espera a fundação (C12 e C15 do desenho)
- Então a T-902 depende da T-901, e a T-910 depende da T-901 e da T-902
- E a T-902 e a T-922 não dependem da opção "só pelo comportamento documentado": a T-901 não a oferece

Verificação:
1. `awk '/^### T-902 /{f=1;next} /^### T-/{f=0} f && /^- depende:/' docs/plans/051226-2-frentes-sem-brecha.md | grep -c "T-901"` (1) e `awk '/^### T-910 /{f=1;next} /^### T-/{f=0} f && /^- depende:/' docs/plans/051226-2-frentes-sem-brecha.md | grep -c "T-901.*T-902"` (1)
2. `awk '/^### T-901 /{f=1;next} /^### T-/{f=0} f && /^- decidir:/' docs/plans/051226-2-frentes-sem-brecha.md | grep -c "comportamento documentado"` (0)

#### AC-924 — A faixa não enviada é conferida antes do push e no pode-sair, e o subagente não contorna o commit
- Dado dois planos abertos, a frente 1 gravada e um commit ainda não enviado que traz arquivo só da frente 2
- Quando se roda `sh pecas/scripts/frentes.sh faixa` e depois `sh pecas/scripts/frentes.sh pode-sair`
- Então a faixa sai 1 com a mensagem do item 7, uma linha por arquivo, e o `pode-sair` sai 1 com a linha `faixa:`
- E com duas ou mais frentes abertas, no Claude Code, o subagente que roda `git commit --no-verify` (ou a abreviação que o git aceita, `git commit --no-veri`, ou `git -c alias.ci="commit --no-verify" ci`), `git -c core.hooksPath= commit`, `git commit-tree` ou `git update-ref` é barrado com saída 2, e também `git commit -qnm`, a chave `core.hooksPath` sem caixa, as variáveis `GIT_CONFIG_*` e `git config ... hookspath` (melhor esforço: a garantia é a faixa); com uma frente, passa
- A faixa confere `HEAD --not origin/<integracao>`, depois de um `git fetch`, nunca `@{u}` nem a branch local: com a branch sem upstream e a `desenv` local atrasada, commit já integrado não é pego (caso `faixa-desenv-atrasada`); a branch é a da linha `integracao:` do `convencoes.md`, e sem a linha, `desenv`; se a ref não existe, sai 1 com `escreva integracao: no convencoes.md` (caso `faixa-sem-ref`)
- E no OpenCode, onde não há a barreira do subagente, um commit com `--no-verify` que traz arquivo de outra frente passa no commit, e a `faixa` antes do push sai 1 com a linha `faixa: <arquivo>`

Verificação:
1. `grep -q 'faixa-barra' pecas/scripts/frentes/indice.test.sh && sh pecas/scripts/frentes/indice.test.sh` (casos `faixa-barra` e `faixa-um-dev-passa`; a linha final traz `0 falharam`)
2. `grep -q 'pode-sair-faixa-barra' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (caso `pode-sair-faixa-barra`: saída 1 com a linha `faixa:`; `0 falharam`)
3. `python3 pecas/claude/hooks/prumo_frente/trava-frente.test.py` (casos `subagente-no-verify-barra`, `subagente-no-verify-abreviado-barra`, `subagente-no-verify-por-alias-barra`, `subagente-commit-tree-barra`, `subagente-qnm-barra`, `subagente-hookspath-sem-caixa-barra`, `subagente-git-config-env-barra`, `subagente-git-config-hookspath-barra` e `uma-frente-no-verify-passa`: `0 falharam`)
4. `test "$(grep -c 'pre-push' maquina.json)" = 0 && grep -c 'frentes.sh faixa' pecas/spec/SKILL.md pecas/claude/agents/etapa.md` (o teste dá 0 menções a `pre-push` no manifesto; o `grep -c` dá 1 ou mais em cada arquivo)
5. `grep -q 'faixa-integracao' pecas/scripts/frentes/indice.test.sh && sh pecas/scripts/frentes/indice.test.sh` (casos `faixa-integracao-linha`, com `integracao: <branch>` na fixture, `faixa-integracao-padrao`, sem a linha, com `desenv`, `faixa-desenv-atrasada` e `faixa-sem-ref`: `0 falharam`)
6. `grep -q 'faixa-no-verify-pega' pecas/scripts/frentes/indice.test.sh && sh pecas/scripts/frentes/indice.test.sh` (caso `faixa-no-verify-pega`: commit com `--no-verify` que traz arquivo da frente 2 passa no commit e a `faixa` sai 1; `0 falharam`)
7. `grep -q 'opencode-no-verify-passa' pecas/opencode/plugins/safety-net.test.mjs && node pecas/opencode/plugins/safety-net.test.mjs` (caso `opencode-no-verify-passa`: `git commit --no-verify` com duas frentes abertas passa pelo plugin do OpenCode, saída 0; a linha final traz `0 falharam`)

#### AC-925 — O commit recusa o que só apaga arquivo de outra frente
- Então o `frente-commit` roda antes do filtro ACMR de `pecas/hooks/pre-commit:99`, e um commit que só apaga arquivo da frente 2 sai 1 com a mensagem do item 7

Verificação:
1. `test "$(grep -n 'frente-commit' pecas/hooks/pre-commit | head -1 | cut -d: -f1)" -lt "$(grep -n 'ACMR' pecas/hooks/pre-commit | head -1 | cut -d: -f1)"` (sai 0 depois da T-903; antes dela não há a linha e o teste sai diferente de 0)
2. `grep -q 'commit-so-apaga' tests/frentes-cenario.test.sh && sh tests/frentes-cenario.test.sh` (parte `commit-so-apaga`: saída 1 do commit, com a mensagem do item 7)

#### AC-926 — O merge --squash não passa arquivo de outra frente
- Então o `indice`, com `merge --squash` (sem `MERGE_HEAD`), sai 1 com a mensagem de integrar com `git merge` quando há arquivo de outra frente, e sai 0 quando não há

Verificação:
1. `grep -q 'indice-squash-barra' pecas/scripts/frentes/indice.test.sh && sh pecas/scripts/frentes/indice.test.sh` (caso `indice-squash-barra`: saída 1 com `merge --squash` na mensagem; `0 falharam`)
2. `grep -q 'indice-squash-passa' pecas/scripts/frentes/indice.test.sh && sh pecas/scripts/frentes/indice.test.sh` (caso `indice-squash-passa`: saída 0 sem arquivo de outra frente)

#### AC-927 — Feature pronta é proposto, e só a em-implementacao está em execução
- Então, com um dev só e duas features (uma `em-implementacao` e outra `pronta`), nada reprova, o `--donos` não lista a `pronta` e nada barra a escrita por causa dela

Verificação:
1. `grep -q 'pronta-nao-barra' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (caso `pronta-nao-barra`: saída 0 e a linha final `0 falha(s).`)

#### AC-928 — A frente pode ser o nome de feature sem data
- Então o comunicado de uma frente de feature sem data (`spec/features/nome-sem-data.md`, `pecas/spec/SKILL.md:51`) sai com o id `C-<ddmmaa>-<hhmm>-nome-sem-data.1` e casa com `C-[0-9]{6}-[0-9]{4}-[a-z0-9-]+\.1 → [a-z0-9-]+\.2`

Verificação:
1. `grep -q 'comunicar-feature-sem-data' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (caso `comunicar-feature-sem-data`: a linha gravada casa com a regex; `0 falharam`)

#### AC-929 — O CI vermelho para também com um dev só, e a espera é curta
- Então, com um dev só e o CI vermelho no último commit da frente, `frentes.sh ci` sai 1 com uma linha `ci: vermelho`, e a condução para e vira tarefa de correção, entregue a um executor; o push que a leva passa com o portão local verde, mesmo com o CI anterior vermelho
- E com duas ou mais frentes e `pendente`, `frentes.sh ci --esperar` consulta a cada 60 segundos até o teto da chamada (`PRUMO_CI_TETO`, padrão 540 segundos, 9 minutos) e sai 4 com uma linha no fim; a etapa repete a chamada até somar 20 minutos, e só então sai com STATUS bloqueado e o motivo `CI pendente`; com o CI verde antes do teto da chamada, sai 0
- E com uma frente e `pendente`, `frentes.sh ci --esperar` não espera: sai 0 com a linha `ci: pendente (sem espera)`, e a condução segue e confere de novo no começo da etapa seguinte
- E nada disso despeja log no contexto: sem `gh run watch`

Verificação:
1. `grep -q 'ci-vermelho-um-dev' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (caso `ci-vermelho-um-dev`: saída 1 com uma linha; `0 falharam`)
2. `test "$(cat pecas/spec/SKILL.md pecas/claude/agents/etapa.md | grep -c 'gh run watch')" = 0` (saída 0: nem a skill nem a etapa mandam `gh run watch`)
3. `grep -q 'ci-esperar-teto' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (casos `ci-esperar-teto`, com `gh` falso sempre pendente e `PRUMO_CI_INTERVALO` e `PRUMO_CI_TETO` pequenos: sai 4, uma linha só, com o número de leituras igual ao teto dividido pelo intervalo; `ci-esperar-verde-cedo`: verde na terceira leitura sai 0; e `ci-esperar-uma-frente`: sai 0 de imediato com `ci: pendente (sem espera)`; `0 falharam`)
4. `grep -c "CI pendente" manutencao/agentes/etapa.md pecas/spec/SKILL.md` (cada arquivo com 1 ou mais)
5. `grep -q 'ci-vermelho-correcao-passa' tests/etapa.test.py && python3 tests/etapa.test.py` (caso `ci-vermelho-correcao-passa`: a correção vai ao executor antes do push, e o push que a leva passa com o CI anterior vermelho; `0 falharam`)

#### AC-930 — O plano inválido não entra no --donos, e a trava sai só com 0 ou 2
- Então o `--donos` não lista plano que o validador reprova, inclusive o que a conferência conjunta reprova (caso `conflito-sem-depois-reprova`: os dois planos fora, a causa no stderr com os dois planos e o arquivo), nem o que espera o citado em `depois:`; e a `trava-frente` não barra Edit, Write nem Bash por causa dele
- E a `trava-frente` sai só com 0 ou 2, mesmo quando falha por dentro

Verificação:
1. `grep -q 'plano-invalido-donos' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (caso `plano-invalido-donos`: o `--donos` não lista o plano; `0 falha(s).`)
2. `grep -q 'plano-invalido-nao-barra' pecas/claude/hooks/prumo_frente/trava-frente.test.py && python3 pecas/claude/hooks/prumo_frente/trava-frente.test.py` (caso `plano-invalido-nao-barra`: Edit, Write e Bash saem 0; `0 falharam`)
3. `grep -q 'saida-so-0-ou-2' pecas/claude/hooks/prumo_frente/trava-frente.test.py && python3 pecas/claude/hooks/prumo_frente/trava-frente.test.py` (caso `saida-so-0-ou-2`: a falha forçada sai 2, nunca outro código; `0 falharam`)

#### AC-931 — O subagente não grava o registro da frente por caminho nem por registro.sh
- Então, com um subagente (evento com `agent_type`) e a frente 1 gravada, a trava sai 2 quando ele escreve o registro pelo caminho de `git rev-parse --git-path prumo-frente`, roda `registro.sh`, `assumir.sh` ou `frentes.sh assumir`, e a sessão principal passa
- E o subagente que só cita o texto, como num `grep` de `frentes.sh assumir`, de `frentes.sh frente` ou de `registro.sh`, passa

Verificação:
1. `grep -q 'registro-por-subagente-barra' pecas/claude/hooks/prumo_frente/trava-frente.test.py && python3 pecas/claude/hooks/prumo_frente/trava-frente.test.py` (casos `registro-por-subagente-barra`, `registro-sh-por-subagente-barra` e `assumir-por-subagente-barra`: saída 2; `0 falharam`)
2. `grep -q 'grep-do-texto-passa' pecas/claude/hooks/prumo_frente/trava-frente.test.py && python3 pecas/claude/hooks/prumo_frente/trava-frente.test.py` (caso `grep-do-texto-passa`, com os três textos: saída 0)

#### AC-932 — O cd com $ que não se resolve não barra
- Então `cd $VAR_VAZIA` seguido de heredoc ou de `python3 -c` que escreve arquivo não barra (saída 0): o cwd fica desconhecido e nenhum caminho falso dentro do projeto é usado

Verificação:
1. `grep -q 'cd-var-vazia' pecas/claude/hooks/trava-escrita.test.py && python3 pecas/claude/hooks/trava-escrita.test.py` (casos `cd-var-vazia-heredoc-passa` e `cd-var-vazia-python-passa`; `0 falharam`)

#### AC-933 — A regra dos ids existe, e o plano a usa
- Então a E2 deste plano não diz que falta regra, e o D2 cita a regra de `pecas/spec/templates/feature.md:7` e a faz valer no validador

Verificação:
1. `! grep -q 'Não há regra de numeraçã[o]' docs/plans/051226-2-frentes-sem-brecha.md && grep -c 'pecas/spec/templates/feature.md:7' docs/plans/051226-2-frentes-sem-brecha.md` (o `!` sai 0 e o `grep -c` dá 1 ou mais)

#### AC-934 — Um worktree do próprio repositório não é vizinho, e a pasta vizinha que não é worktree continua barrada (E13)
- Então a lista de vizinhos deixa de fora toda pasta que `git worktree list --porcelain` dá como worktree do mesmo repositório, comparada por realpath: o worktree passa, e a pasta que não é worktree reprova como hoje
- E a trava só soma: cada caso de `tests/verificar-generico.test.sh` que passa ou reprova hoje mantém o mesmo resultado

Verificação:
1. `sh tests/verificar-generico.test.sh` (saída `verificar-generico: N ok, 0 falha(s)` e código 0; N passa do número de casos de hoje pelos casos novos, e nenhum caso de hoje falha)
2. `grep -c 'vizinhos: worktree do mesmo repositório passa\|vizinhos: pasta que não é worktree continua barrada' tests/verificar-generico.test.sh` (dá 2)
3. Mutação, feita pela tarefa e revertida: trocar a checagem de worktree por `os.path.exists(os.path.join(p, ".git"))` (a mutação deixa de fora toda pasta com `.git`) faz `sh tests/verificar-generico.test.sh` sair 1, com o caso `vizinhos: pasta que não é worktree continua barrada` falhando

#### AC-935 — Cada frente tem um prompt gerado do plano, completo e sempre igual (D14)
- Dado um plano com `devs: 2` e a `## Orientação por frente` preenchida
- Quando se roda `frentes.sh prompts <plano>` duas vezes, com o status de uma tarefa e um `dev_<n>` mudados entre elas
- Então nascem `<plano>/frente-1/prompt.md` e `<plano>/frente-2/prompt.md`, na pasta do plano (D19), iguais nas duas rodadas, no molde do item 13
- E cada tarefa das frentes 1 e 2 aparece em um só prompt, com etapa, `refs`, `depende` com a frente de cada uma e `escreve`
- E sem `objetivo:` ou `da fundação:` o comando sai 1 dizendo a frente e o campo, e com `devs: 1` não grava nada
- E `prompt <plano>.1`, `prompt T-NNN` e `prompt 1` imprimem o arquivo certo, e `prompt 1` com dois planos abertos lista os dois ids e sai 2
- E `prompts --hash <plano>` imprime o `git hash-object --stdin` dos prompts concatenados na ordem das frentes
- E com o plano ignorado pelo git, `prompts` sai 1 dizendo que a pasta do plano precisa ser versionada
- E com a `integracao:` em `main` ou `master`, o prompt manda não enviar para ela e abrir um PR, sem `git push origin HEAD:` na regra

Verificação:
1. `sh pecas/scripts/frentes/prompts.test.sh` (caso `gera-igual`: os dois arquivos iguais nas duas rodadas; `0 falharam`)
2. `sh pecas/scripts/frentes/prompts.test.sh` (caso `tarefa-em-um-so`: cada `T-` das frentes 1 e 2 em um prompt só, com os quatro campos)
3. `sh pecas/scripts/frentes/prompts.test.sh` (casos `sem-orientacao`: saída 1 com a frente e o campo; `um-dev`: nada gravado)
4. `sh pecas/scripts/frentes/prompts.test.sh` (casos `prompt-por-id`, `prompt-por-tarefa` e `prompt-ambiguo`: saída 2 com os dois ids)
5. `sh pecas/scripts/frentes/prompts.test.sh` (caso `hash-dos-prompts`: igual ao `git hash-object --stdin` dos arquivos concatenados, e muda quando um prompt muda)
6. `sh pecas/scripts/frentes/prompts.test.sh` (caso `plano-ignorado`: `prompts` sai 1 e nada grava)
7. `grep -q 'molde-integracao-main' pecas/scripts/frentes/prompts.test.sh && sh pecas/scripts/frentes/prompts.test.sh` (caso `molde-integracao-main`, com `main` e com `master`: o prompt traz `abra um PR` e não traz `git push origin HEAD:`)

#### AC-936 — Prompt faltando, velho ou órfão é acusado pelo conferir, e o assumir e o pode-sair recusam (D14)
- Dado um plano em execução com `devs: 2`, a frente 0 toda concluída e os prompts gerados
- Quando falta um prompt, uma tarefa muda depois de gerado ou sobra um `frente-<n>/prompt.md` de frente que não existe, dentro da pasta do plano
- Então `frentes.sh prompts --conferir <plano>` sai 1 com a linha do item 13 e o comando que gera
- E o `assumir` e o `pode-sair` recusam com o prompt velho
- E o validador não confere prompt: a saída dele, o `--donos` e a linha `retomar` são os mesmos com o prompt velho
- E com o plano ignorado pelo git, o `prompts --conferir` sai 0 dizendo que o plano está fora do git e não há conferência, e o `pode-sair` não recusa por isso

Verificação:
1. `sh pecas/scripts/frentes/prompts.test.sh` (casos `conferir-falta`, `conferir-velho` e `conferir-orfao`: saída 1 com a linha; `0 falharam`)
2. `grep -q 'prompt-velho' pecas/scripts/frentes/assumir.test.sh && sh pecas/scripts/frentes/assumir.test.sh && grep -q 'prompt-velho-nao-sai' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (casos `prompt-velho` e `prompt-velho-nao-sai`: saída 1)
3. `sh pecas/scripts/frentes/prompts.test.sh` (caso `validador-ignora-prompt-velho`: o validador e o `--donos` dão a mesma saída antes e depois de o prompt envelhecer)
4. `grep -q 'conferir-plano-ignorado' pecas/scripts/frentes/prompts.test.sh && sh pecas/scripts/frentes/prompts.test.sh && grep -q 'pode-sair-plano-ignorado' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (casos `conferir-plano-ignorado`: saída 0 com `plano fora do git`; e `pode-sair-plano-ignorado`: saída 0)

#### AC-937 — O dev diz a frente, e o comando grava o nome, envia e entrega o prompt (D15)
- Dado um remoto de teste com o plano, os prompts e a linha `Prompts conferidos:`, e um clone com `user.name` Ana
- Quando roda `frentes.sh assumir <plano>.1`
- Então `origin/<integracao>` ganha um commit que soma `dev_1: Ana` no bloco `plano` e regera o README (só o `quem pegou`), nada mais
- E o clone fica no branch `frente/<plano>.1`, com o registro gravado, e o prompt sai na tela
- E rodar de novo na mesma pasta não cria commit e imprime o prompt, mesmo com a árvore suja
- E rodar de novo com o hash da linha `Prompts conferidos:` diferente do dos prompts é recusado

Verificação:
1. `sh pecas/scripts/frentes/assumir.test.sh` (caso `assume`: o commit novo no bare soma só a linha `dev_1: Ana` no plano e o README regerado, que é o único outro arquivo)
2. `sh pecas/scripts/frentes/assumir.test.sh` (caso `assume`: branch, registro e saída do prompt)
3. `sh pecas/scripts/frentes/assumir.test.sh` (casos `assume-de-novo` e `assume-de-novo-arvore-suja`: o mesmo sha no bare e o prompt na tela; `0 falharam`)
4. `grep -q 'assume-de-novo-conferencia-velha' pecas/scripts/frentes/assumir.test.sh && sh pecas/scripts/frentes/assumir.test.sh` (caso `assume-de-novo-conferencia-velha`: prompt regerado sem nova avaliação, saída 1)

#### AC-938 — Duas pessoas nunca ficam com a mesma frente, e recusa não deixa rastro (D15)
- Então Bia, ao assumir a frente 1 da Ana, sai 1 com o nome da Ana; com `--de Ana` assume, e o mesmo commit grava o comunicado da troca na subseção da frente
- E com o push da Ana entrando entre a leitura e o push da Bia, só um nome fica no remoto, e a saída da Bia diz `está com Ana`
- E o mesmo nome com outro e-mail é recusado como outra pessoa
- E nome vazio ou genérico, árvore suja, outra frente aberta registrada, frente 0 aberta, plano ignorado, prompt velho, sem a linha `Prompts conferidos:` ou com hash de outro conteúdo, sem remoto, hook que recusa e branch `frente` ocupado: saída diferente de 0, sem commit no remoto, sem registro, sem worktree temporário
- E com a integração `main` ou `master` o comando não envia nada e manda gravar o nome por PR
- E os hooks de uma pasta ignorada pelo git rodam no commit do `assumir`
- E um `SIGTERM` no meio não deixa worktree temporário
- E a mesma pessoa assume as frentes 1 e 2 em dois worktrees, cada um com o seu registro, e o plano com o nome repetido passa no validador

Verificação:
1. `sh pecas/scripts/frentes/assumir.test.sh` (casos `frente-ocupada` e `troca-com-de`: o commit da troca soma o `dev_1` e o comunicado)
2. `sh pecas/scripts/frentes/assumir.test.sh` (caso `corrida`: um só `dev_1` no bare e `está com Ana` na saída; a mutação do push com `--force`, feita pela T-905 e revertida, o faz falhar)
3. `sh pecas/scripts/frentes/assumir.test.sh` (caso `mesmo-nome-outro-email`: saída 1)
4. `sh pecas/scripts/frentes/assumir.test.sh` (casos `nome-generico`, `arvore-suja`, `outra-frente`, `fundacao-aberta`, `plano-ignorado`, `prompt-velho`, `sem-conferencia`, `conferencia-velha`, `sem-remoto`, `hook-recusa` e `branch-frente-ocupado` (o branch `frente` e o `frente/<frente>` noutro worktree); cada um confere remoto, registro e `git worktree list`)
5. `sh pecas/scripts/frentes/assumir.test.sh` (caso `integracao-main`: saída 1, `PR` na mensagem e o mesmo sha no bare)
6. `sh pecas/scripts/frentes/assumir.test.sh` (caso `hook-em-pasta-ignorada`: o hook deixa a marca dele)
7. `sh pecas/scripts/frentes/assumir.test.sh` (caso `sigterm-sem-worktree`: `git worktree list` igual ao de antes)
8. `sh pecas/scripts/frentes/assumir.test.sh` (casos `duas-frentes`, com dois registros diferentes, e `duas-frentes-passa-no-validador`; `0 falharam`)

#### AC-939 — Os prompts deste plano são avaliados por quem não tem o contexto (D15)
- Então o README e os prompts das frentes 1 e 2 estão no git, na pasta `docs/plans/051226-2-frentes-sem-brecha/`, `prompts --conferir` sai 0 e a `## Execução`, em `### Frente 0`, traz `Prompts conferidos: <dd/mm/aaaa> · <hash> · <resultado>`, com o hash de `prompts --hash` e cada dúvida corrigida ou dispensada com o motivo
- E o `Cuidado` de cada prompt traz o formato literal da entrada manual de comunicado, com o `@<sha>` da base (`git merge-base HEAD origin/<integracao>`, depois de `git fetch origin <integracao>`), e o portão deste kit, `sh testar.sh`, e diz que a recusa no commit só existe depois da T-912 e da T-919
- E o `CLAUDE.md` do kit diz o que a sessão faz quando o dev diz a frente

Verificação:
1. `h=$(sh pecas/scripts/frentes.sh prompts --hash docs/plans/051226-2-frentes-sem-brecha.md) && sh pecas/scripts/frentes.sh prompts --conferir docs/plans/051226-2-frentes-sem-brecha.md && grep -q "^Prompts conferidos: [0-9/]* · $h · " docs/plans/051226-2-frentes-sem-brecha.md && test -f docs/plans/051226-2-frentes-sem-brecha/README.md`
2. `for f in docs/plans/051226-2-frentes-sem-brecha/frente-[12]/prompt.md; do grep -qF 'C-<ddmmaa>-<hhmm>-' "$f" && grep -qF 'sh testar.sh' "$f" && grep -qF 'git merge-base HEAD origin/' "$f" && grep -qF 'T-919' "$f" && grep -qF 'T-909' "$f" || exit 1; done`
3. `grep -q 'frentes.sh assumir' CLAUDE.md`

#### AC-940 — A skill, o roteamento e a documentação dizem o ciclo inteiro (D14, D15)
- Então a skill diz que a frente 0 termina com os prompts gerados, conferidos, commitados e enviados, que o dev diz a frente e a sessão dele roda `assumir`, e que plano mudado pede gerar e conferir de novo
- E o `roteamento.md`, que toda sessão do projeto lê, tem a regra de uma linha: o dev disse a frente, rode `assumir`
- E a `DOCUMENTACAO.md` tem os ids, o caminho dos prompts, os três comandos e as recusas
- E a `DOCUMENTACAO.md` e o `ATUALIZAR.md` deixam de dizer que o validador recusa o mesmo nome em duas frentes

Verificação:
1. `grep -q 'frentes.sh assumir' pecas/spec/SKILL.md && grep -q 'frentes.sh prompts' pecas/spec/SKILL.md && python3 tests/skill-spec.test.py`
2. `grep -q 'frentes.sh assumir' pecas/spec/templates/roteamento.md`
3. `grep -q 'frentes.sh assumir' docs/DOCUMENTACAO.md && python3 manutencao/verificar-links.py && test -z "$(for c in $(grep -ohE '(pecas|manutencao|tests|instalador)/[A-Za-z0-9_./-]+\.(sh|py|md|json|yml|mjs)' docs/DOCUMENTACAO.md README.md CHANGELOG.md ATUALIZAR.md | sort -u); do [ -e "$c" ] || echo "$c"; done)"`
4. `! grep -qF 'frente repetida e o mesmo nome em duas frentes' docs/DOCUMENTACAO.md && ! grep -qF 'campo repetido e o mesmo nome em duas frentes' ATUALIZAR.md`

#### AC-941 — Um dev pode ter várias frentes, e o validador entrega os dados do plano (D15)
- Então o mesmo nome no `dev_<n>` de duas ou mais frentes passa no validador, e `dev_<n>` repetido para a mesma frente segue reprovando
- E o validador aceita o campo `compartilhados:` no bloco `plano`
- E `verificar-plano.sh --dados <plano>` só imprime, por tarefa, id, título, etapa, frente, `refs`, `depende` e `escreve`, mais `devs`, `aberto`, `compartilhados` e o `dev_<n>` de cada frente, sem conferir prompt nenhum
- E o `feature.md` deixa de dizer que o validador recusa o mesmo nome em duas frentes

Verificação:
1. `test -f pecas/scripts/fixtures/plano/passa-dev-em-duas-frentes.md && test -f pecas/scripts/fixtures/plano/reprova-dev-repetido.md && sh pecas/scripts/verificar.test.sh` (a fixture nova sai 0 e a do `dev_1` repetido sai 1; `0 falha(s).`)
2. `grep -q 'compartilhados-aceito' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (caso `compartilhados-aceito`: saída 0)
3. `grep -q 'dados-do-plano' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (caso `dados-do-plano`: as linhas do item 5 byte a byte, num plano de dois devs sem prompt nenhum)
4. `! grep -qF 'frente repetida e o mesmo nome em duas frentes' pecas/spec/templates/feature.md`

#### AC-942 — O CI lê todos os runs do commit, o sem gh não passa por verde e a fase fecha com o CI conferido (D16)
- Dado um projeto com `.github/workflows/`, sem a linha `ci:` do `convencoes.md`, e um commit com runs de mais de um workflow
- Quando se roda `frentes.sh ci`
- Então ele lê todos os runs do commit (`gh run list --commit "$(git rev-parse HEAD)" --json status,conclusion`, com os 40 hexadecimais): verde (saída 0) só se todos terminaram com `success`, `skipped` ou `neutral`; vermelho (saída 1) se algum falhou; pendente se algum não terminou e nenhum falhou
- E o commit sem nenhum run dá `ci: sem run (<sha>)` e sai 0
- E com `.github/workflows/` e o `gh` ausente, ou com o próprio `gh run list` falhando com saída diferente de 0 e mensagem de login (sem `gh auth status`), sai `ci: sem gh (pulado)` e 0, diferente de `sem CI`, que segue valendo sem a pasta de workflows
- E a etapa põe a linha `ci:` no PROVA, e o fechamento a grava na `## Execução`
- E o `pode-sair` recusa `sem run`, `sem gh` e pendente
- E `frentes.sh ci --fechar` e `ci --esperar` (com duas ou mais frentes) leem `git rev-parse HEAD`: depois do `git fetch`, o HEAD fora da `origin/<integracao>` dá `ci: não enviado (<sha curto>)` e saída 1 (a condução envia como a skill manda e repete; sem permissão de push, STATUS bloqueado), e o HEAD enviado e sem run espera até 3 ciclos do intervalo e dá `ci: sem run (<sha>)`, saída 0, com a linha na `## Execução`
- E `frentes.sh ci --fechar` espera como o `--esperar` (intervalo, teto por chamada, 20 minutos no total), com uma frente ou com várias: verde ou `sem CI` fecha, vermelho é portão vermelho (uma correção e, vermelho de novo, STATUS bloqueado) e pendente no teto é STATUS bloqueado `CI pendente`
- E a skill diz isso em "Conduzir a fase", o condutor registra `ci: sem conferência (ci.sh ausente)` quando o subcomando sai com o uso, e o AC-929 (a etapa com uma frente não espera) fica como está

Verificação:
1. `grep -q 'ci-todos-os-runs' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (casos `ci-todos-os-runs-verde`, com `success`, `skipped` e `neutral` de dois workflows, `ci-run-falho-vermelho`, com um run pendente junto, e `ci-run-pendente`, com o `gh` falso que só responde a `--commit` com o sha de 40 hexadecimais e falha com o curto; `0 falharam`)
2. `grep -q 'ci-sem-run' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (caso `ci-sem-run`: a linha `ci: sem run (<sha>)` e saída 0)
3. `grep -q 'ci-sem-gh' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (casos `ci-sem-gh`, com o `gh` fora do `PATH`, e `ci-gh-sem-login`, com o `gh run list` falso saindo com código diferente de 0 e mensagem de login: `ci: sem gh (pulado)` e saída 0; e `ci-sem-workflows-sem-ci`: sem a pasta, `sem CI`)
4. `grep -q 'pode-sair-sem-gh' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (casos `pode-sair-sem-gh` e `pode-sair-sem-run`: saída 1 com a linha `ci:`)
5. `grep -q 'ci-no-prova' tests/etapa.test.py && python3 tests/etapa.test.py` (caso `ci-no-prova`, na fonte e nas duas gerações: a etapa põe a linha `ci:` no PROVA; `0 falharam`) e `grep -q 'ci-no-prova' tests/skill-spec.test.py && python3 tests/skill-spec.test.py` (o mesmo caso na skill: o fechamento grava a linha na `## Execução`)
6. `grep -q 'ci-fechar-teto' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (casos `ci-fechar-verde`, `ci-fechar-sem-ci`, `ci-fechar-vermelho`: saída 1, `ci-fechar-teto`, com `gh` falso sempre pendente: saída 4 e uma linha, e `ci-fechar-uma-frente-espera`: com uma frente espera, ao contrário do `--esperar`; `0 falharam`)
7. `grep -c 'frentes.sh ci --fechar' pecas/spec/SKILL.md` (1 ou mais) e `grep -q 'fechar-confere-o-ci' tests/skill-spec.test.py && python3 tests/skill-spec.test.py` (caso `fechar-confere-o-ci`: verde ou sem CI fecha, vermelho é uma correção e depois bloqueio, pendente no teto é `CI pendente`)
8. `test -z "$(for f in manutencao/agentes/condutor.md pecas/claude/agents/condutor.md pecas/opencode/agents/condutor.md; do grep -qF -- 'ci: sem conferência (ci.sh ausente)' "$f" || echo "$f"; done)" && python3 manutencao/gerar-agentes.py --verificar` (sem saída e código 0; os arquivos do condutor só existem depois da T-902)
9. `grep -q 'ci-fechar-nao-enviado' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (casos `ci-fechar-nao-enviado`: HEAD fora da `origin/<integracao>`, `ci: não enviado (<sha curto>)` e saída 1; `ci-fechar-sem-run`: HEAD enviado sem run, espera 3 ciclos do intervalo e dá `ci: sem run (<sha>)`, saída 0; `ci-fechar-sem-gh`: `ci: sem gh (pulado)` e saída 0; e `ci-esperar-sem-run`, com duas frentes; `0 falharam`)

#### AC-943 — Todo achado que toca outra frente vira comunicado, bloqueie ou não (D17)
- Então o critério "o que bloqueia ou muda contrato" não está na skill, no roteamento nem na documentação, e a regra é: todo achado que toca arquivo de outra frente (o dono vem do `frentes.sh dono`), um contrato ou uma regra dela vira comunicado, bloqueie ou não
- E o `OUTRA FRENTE:` da `etapa` lista todo achado assim, não só os que bloqueiam
- E a regra do molde de prompt diz "Achou algo que toca arquivo, contrato ou regra de outra frente, bloqueie ou não: comunicar"

Verificação:
1. `! grep -q 'bloqueia ou muda contrato' pecas/spec/SKILL.md && ! grep -q 'bloqueia ou muda contrato' pecas/spec/templates/roteamento.md && ! grep -q 'bloqueia ou muda contrato' docs/DOCUMENTACAO.md` (sai 0 depois da T-921, da T-923 e da T-924; antes delas o `grep` acha o texto e sai diferente de 0)
2. `grep -q 'comunica-bloqueie-ou-nao' tests/skill-spec.test.py && python3 tests/skill-spec.test.py` (caso `comunica-bloqueie-ou-nao`: a skill manda comunicar o achado que toca arquivo, contrato ou regra de outra frente, bloqueie ou não, e o critério antigo não está lá)
3. `grep -q 'outra-frente-todo-achado' tests/etapa.test.py && python3 tests/etapa.test.py` (caso `outra-frente-todo-achado`, na fonte e nas duas gerações da `etapa`, com mutante que volta ao "só o que bloqueia"; `0 falharam`)
4. `for f in docs/plans/051226-2-frentes-sem-brecha/frente-[12]/prompt.md; do grep -qF 'Achou algo que toca arquivo, contrato ou regra de outra frente, bloqueie ou não: comunicar' "$f" || exit 1; done` (sai 0 depois da T-906, nos prompts gerados das frentes 1 e 2, pelo caminho do item 13; antes dela a glob não casa e o `grep` falha)

#### AC-944 — A citação do comunicado leva o commit (D5)
- Dado a frente 1 gravada, com a `origin/<integracao>` buscada e o HEAD à frente dela por um commit ainda não enviado
- Quando ela roda `frentes.sh comunicar`, `comunicar --mesmo <id>` e `comunicar --fechado <id>`
- Então as três entradas gravam `@<sha curto da base>` como primeira palavra do texto, logo depois do `:**`, com a base `git merge-base HEAD origin/<integracao>` depois do `git fetch origin <integracao>` e não o HEAD local, que some no rebase
- E o validador reprova a entrada do formato novo sem `@[0-9a-f]{7,40}` logo depois do `:**`, nas três formas, e o formato antigo (`## Comunicados para a outra frente`) passa
- E a regex da verificação do AC-905 continua casando
- E o formato manual do `Cuidado` (T-906) traz o `@` da base, com `git merge-base HEAD origin/<integracao>`, e a skill diz que todo `arquivo:linha` vale nesse commit (`git show <sha>:<arquivo>`), que citar a seção pelo nome também vale e que a mudança própria ainda não enviada cita a seção pelo nome

Verificação:
1. `grep -q 'comunicar-com-commit' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (caso `comunicar-com-commit`: as três formas gravam `@<sha>` igual ao curto do `git merge-base HEAD origin/<integracao>`, e diferente do HEAD quando há commit não enviado, depois do `:**`; depois de um rebase o `git show <sha>:<arquivo>` ainda resolve; `0 falharam`)
2. `grep -q 'comunicado-sem-commit-reprova' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (caso `comunicado-sem-commit-reprova`: a entrada, o `mesmo caso:` e o `fechado:` sem `@` saem 1; `formato-antigo-passa` e o formato certo com `@` saem 0; `0 falha(s).`)
3. `sh pecas/scripts/frentes/frentes.test.sh` (o caso `comunicar` do AC-905, com a mesma regex, segue passando com o `@<sha>` depois do `:**`)
4. `grep -qF 'git show <sha>:<arquivo>' pecas/spec/SKILL.md && grep -q 'comunicado-leva-o-commit' tests/skill-spec.test.py && python3 tests/skill-spec.test.py` (caso `comunicado-leva-o-commit`) e o item 2 do AC-939 (o `Cuidado` traz `git merge-base HEAD origin/`)

#### AC-945 — O --help e o argumento desconhecido não gravam nos três scripts de manutenção (D18)
- Dado o `manutencao/ligar-no-kit.py`, o `manutencao/gerar-agentes.py` e o `manutencao/gerar-demonstracoes.py`, com a saída desatualizada
- Quando se roda cada um com `--help` ou `-h`
- Então ele imprime o uso e sai 0, sem gravar nada
- E argumento desconhecido e opção sem valor (o `--raiz` sem a pasta, que hoje dá `IndexError`) saem 2, sem gravar
- E as opções que existem (`--raiz`, `--conferir`, `--verificar`) e a API do módulo `gerar-agentes` não mudam
- E cada script tem dois mutantes que derrubam o teste dele: aceitar argumento desconhecido e tirar o ramo do `--help`, e o teste roda com a saída desatualizada numa cópia, confere o texto do uso e que nada foi gravado

Verificação:
1. `grep -q 'help-nao-grava' tests/ligar-no-kit.test.py && grep -q 'help-nao-grava' tests/agentes.test.py && grep -q 'help-nao-grava' tests/gerar-demonstracoes.test.py && python3 tests/ligar-no-kit.test.py && python3 tests/agentes.test.py && python3 tests/gerar-demonstracoes.test.py` (caso `help-nao-grava` em cada teste: `--help` e `-h` saem 0 com o uso e nada gravado; `0 falharam`)
2. `grep -c 'argumento-desconhecido-sai-2\|opcao-sem-valor-sai-2' tests/ligar-no-kit.test.py tests/agentes.test.py tests/gerar-demonstracoes.test.py` (2 ou mais em cada arquivo: argumento desconhecido e, no `ligar-no-kit.py`, o `--raiz` sem valor, saem 2 sem gravar e sem `IndexError`)
3. `python3 tests/etapa.test.py && sh tests/site.test.sh && python3 manutencao/gerar-agentes.py --verificar` (a API do `gerar-agentes` segue importável pelo `tests/etapa.test.py:22`, e o `--conferir` do `gerar-demonstracoes` segue valendo no `tests/site.test.sh:9`; código 0)
4. Mutação, feita pela tarefa e revertida: fazer cada um dos três scripts aceitar argumento desconhecido faz o teste dele sair 1, com o caso `argumento-desconhecido-sai-2` falhando; e tirar o ramo do `--help` de cada um faz o caso `help-nao-grava` falhar (o teste roda com a saída desatualizada numa cópia, confere o texto do uso e que nada foi gravado)

#### AC-946 — Tudo o que sai do plano mora na pasta irmã, e a pasta não é plano (D19)
- Dado um plano com `devs: 2` e a `## Orientação por frente` preenchida
- Quando se roda `frentes.sh prompts <plano>`
- Então nascem `<plano>/README.md`, `<plano>/frente-1/prompt.md` e `<plano>/frente-2/prompt.md`, ao lado de `<plano>.md`, e nada em `prompts/`
- E o `prompts --conferir` acusa `prompt falta|velho|órfão` com o caminho dentro da pasta do plano, e o órfão (`frente-3/prompt.md` com `devs: 2`) se procura nela: `prompts` o apaga e deixa o `guia.md` e o resto da pasta
- E o validador só lê o `*.md` do primeiro nível: a pasta do plano, com um README e um arquivo que parece plano dentro, não vira plano nem muda a saída dele
- E o cabeçalho do plano traz `derivados: <plano>/`, e o `feature.md` e este plano também

Verificação:
1. `grep -q 'prompt-na-pasta-do-plano' pecas/scripts/frentes/prompts.test.sh && sh pecas/scripts/frentes/prompts.test.sh` (caso `prompt-na-pasta-do-plano`: os dois prompts, `frente-1/prompt.md` e `frente-2/prompt.md`, nos caminhos novos e nada em `prompts/`; o README, que o `readme.sh` da T-926 gera, é conferido nos casos `linha-do-id-readme` e `readme-gera-igual` dela; `0 falharam`)
2. `grep -q 'conferir-orfao-na-pasta' pecas/scripts/frentes/prompts.test.sh && grep -q 'orfao-apagado-guia-fica' pecas/scripts/frentes/prompts.test.sh && sh pecas/scripts/frentes/prompts.test.sh` (casos `conferir-falta`, `conferir-velho` e `conferir-orfao-na-pasta`: a linha traz o caminho novo; `orfao-apagado-guia-fica`: `prompts` apaga `frente-3/prompt.md` e o `guia.md` continua)
3. `grep -q 'pasta-do-plano-nao-e-plano' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh` (caso `pasta-do-plano-nao-e-plano`: a saída do validador é a mesma com e sem a pasta; `0 falha(s).`)
4. `grep -q '^> derivados: 051226-2-frentes-sem-brecha/' docs/plans/051226-2-frentes-sem-brecha.md && grep -qF 'derivados:' pecas/spec/templates/feature.md`

#### AC-947 — Todo arquivo gerado começa pela linha do id (D19)
- Então o `prompt.md` começa por `> id <plano>.<n> · plano [<plano>.md](../../<plano>.md) · tarefas T-… · gerado por <comando>: não edite`, e o README pela mesma linha com o id do plano e o link `../<plano>.md`
- E o link relativo resolve a partir do arquivo
- E as tarefas da linha são as da frente (todas as do plano, no README), na ordem do grafo, e a linha não muda com o status nem com o `dev_<n>`
- E a linha editada à mão faz o `--conferir` acusar `velho`

Verificação:
1. `grep -q 'linha-do-id-prompt' pecas/scripts/frentes/prompts.test.sh && grep -q 'linha-do-id-readme' pecas/scripts/frentes/readme.test.sh && sh pecas/scripts/frentes/prompts.test.sh && sh pecas/scripts/frentes/readme.test.sh` (casos `linha-do-id-prompt` e `linha-do-id-readme`: `head -1` igual à linha esperada)
2. `grep -q 'linha-do-id-link-resolve' pecas/scripts/frentes/prompts.test.sh && grep -q 'linha-do-id-link-readme' pecas/scripts/frentes/readme.test.sh && sh pecas/scripts/frentes/prompts.test.sh && sh pecas/scripts/frentes/readme.test.sh` (o link, aplicado à pasta do arquivo, dá um arquivo que existe)
3. `grep -q 'linha-do-id-tarefas' pecas/scripts/frentes/prompts.test.sh && sh pecas/scripts/frentes/prompts.test.sh` (caso `linha-do-id-tarefas`: a lista na ordem do grafo, igual depois de mudar o status de uma tarefa e um `dev_<n>`)
4. `grep -q 'linha-do-id-editada-velha' pecas/scripts/frentes/prompts.test.sh && grep -q 'linha-do-id-readme-editada-velha' pecas/scripts/frentes/prompts.test.sh && sh pecas/scripts/frentes/prompts.test.sh` (casos `linha-do-id-editada-velha` e `linha-do-id-readme-editada-velha`: o `--conferir` sai 1 com `velho`)

#### AC-948 — O README traz a tabela, o diagrama, quem é dono de cada arquivo e o comando dos commits (D20)
- Então o README tem a tabela `frente | id | quem pegou | tarefas | prompt | guia`, uma linha por frente de 0 a `devs`, com o `dev_<n>` em `quem pegou` e os links do prompt e do guia
- E tem um diagrama Mermaid com um subgrafo para a fundação e um por frente, cada tarefa uma vez e uma seta por dependência
- E tem "qual arquivo é de quem": os arquivos do `escreve` agrupados por pasta, cada um com a frente e a tarefa donas, os compartilhados marcados e sem o arquivo do plano
- E tem o `git log --grep '^Frente: <id>$'` de cada frente
- E o README sai igual em duas rodadas e muda só no `quem pegou` quando o `dev_<n>` muda, sem mexer no `prompts --hash`
- E o `prompts --conferir` acusa `README falta|velho`, e com `--so-prompts` não olha o README

Verificação:
1. `grep -q 'readme-tabela' pecas/scripts/frentes/readme.test.sh && sh pecas/scripts/frentes/readme.test.sh` (caso `readme-tabela`: as linhas das frentes 0 a 2, com o nome do dev e os links)
2. `grep -q 'readme-mermaid' pecas/scripts/frentes/readme.test.sh && sh pecas/scripts/frentes/readme.test.sh` (caso `readme-mermaid`: um `subgraph` por frente, cada `T-NNN` uma vez e uma seta por `depende`)
3. `grep -q 'readme-arquivos' pecas/scripts/frentes/readme.test.sh && sh pecas/scripts/frentes/readme.test.sh` (caso `readme-arquivos`: agrupado por pasta, com frente e tarefa, `compartilhado` marcado e o plano fora)
4. `grep -q 'readme-git-log' pecas/scripts/frentes/readme.test.sh && sh pecas/scripts/frentes/readme.test.sh` (caso `readme-git-log`: um `git log --grep '^Frente: <id>$'` por frente de 1 a `devs`)
5. `grep -q 'readme-so-quem-pegou-muda' pecas/scripts/frentes/readme.test.sh && grep -q 'hash-nao-muda-com-dev' pecas/scripts/frentes/prompts.test.sh && sh pecas/scripts/frentes/readme.test.sh && sh pecas/scripts/frentes/prompts.test.sh` (casos `readme-gera-igual`, `readme-so-quem-pegou-muda` e `hash-nao-muda-com-dev`)
6. `grep -q 'conferir-readme-velho' pecas/scripts/frentes/prompts.test.sh && grep -q 'conferir-so-prompts' pecas/scripts/frentes/prompts.test.sh && sh pecas/scripts/frentes/prompts.test.sh` (casos `conferir-readme-falta` e `conferir-readme-velho`: saída 1 com a linha; `conferir-so-prompts`: saída 0 com o README velho)

#### AC-949 — O assumir gera o README de novo no mesmo commit e não invalida a conferência (D20)
- Dado um remoto com o plano, os prompts, o README e a linha `Prompts conferidos:`
- Quando roda `frentes.sh assumir <plano>.1`
- Então o commit que soma `dev_1: Ana` traz o README regerado, no mesmo commit, e nenhum outro arquivo
- E o `prompts --hash` é o mesmo antes e depois, e a conferência segue valendo (assumir de novo não é recusado)
- E o README velho (o `dev_<n>` gravado por PR) não impede o `assumir` nem o `pode-sair`, porque os dois conferem só os prompts

Verificação:
1. `grep -q 'assume-gera-readme' pecas/scripts/frentes/assumir.test.sh && sh pecas/scripts/frentes/assumir.test.sh` (caso `assume-gera-readme`: `git show --name-only` do commit no bare lista o plano e o README)
2. `grep -q 'assume-hash-igual' pecas/scripts/frentes/assumir.test.sh && sh pecas/scripts/frentes/assumir.test.sh` (caso `assume-hash-igual`: `prompts --hash` igual e o `assume-de-novo` passa)
3. `grep -q 'assume-readme-velho-passa' pecas/scripts/frentes/assumir.test.sh && grep -q 'pode-sair-readme-velho-passa' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/assumir.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (casos `assume-readme-velho-passa` e `pode-sair-readme-velho-passa`: saída 0)

#### AC-950 — O commit ganha o rodapé Plano e Frente, gravado pelo hook (D21)
- Dado dois planos abertos, um com `devs: 2`, e o hook do commit-msg do projeto
- Quando se commita com um `T-NNN` no assunto
- Então o commit ganha `Plano: <plano>` e `Frente: <frente>`, gravados por `git interpret-trailers --in-place`, e com `devs: 1` só o `Plano:`
- E a frente vem do `--dados` pelo `T-NNN`, e não do registro: sem frente gravada o rodapé sai igual
- E com frente gravada e o `T-NNN` de outra frente o commit é recusado, saída 1, com `T-NNN é da frente X; esta pasta está na frente Y`
- E assunto sem `T-NNN`, ou com `T-NNN` de plano que não está aberto, não muda, e `--amend` não duplica o rodapé
- E a chave de ticket de outro sistema no assunto (`fix: CHAT-905 corrige o login`) não é `T-NNN`: o commit passa sem mudar, sem recusa e sem `Plano:` nem `Frente:`, e `T-905 T-906` no mesmo assunto acham os dois
- E o commit do `assumir` leva o `Frente:` e o `Plano:`
- E a casca `frente-trailer` sai 0 em silêncio sem o miolo, é chamada pelo `commit-msg` do projeto e pelo `.githooks/commit-msg` do kit sem mudar o que eles já faziam, e está no `maquina.json`
- E o projeto instalado recebe a casca e o miolo e grava o rodapé
- E o merge por squash segue recusado (AC-926)
- E o agente nunca digita o rodapé: o molde do prompt diz que o hook o grava

Verificação:
1. `grep -q 'trailer-plano-e-frente' pecas/scripts/frentes/trailer.test.sh && grep -q 'interpret-trailers' pecas/scripts/frentes/trailer.sh && sh pecas/scripts/frentes/trailer.test.sh` (caso `trailer-plano-e-frente`: um commit real com o hook ganha as duas linhas; `trailer-um-dev-so-plano`: só `Plano:`)
2. `grep -q 'trailer-sem-registro-grava' pecas/scripts/frentes/trailer.test.sh && sh pecas/scripts/frentes/trailer.test.sh` (caso `trailer-sem-registro-grava`: o mesmo rodapé sem frente gravada)
3. `grep -q 'trailer-frente-errada-recusa' pecas/scripts/frentes/trailer.test.sh && sh pecas/scripts/frentes/trailer.test.sh` (casos `trailer-frente-errada-recusa`, com a mensagem exata, saída 1 e nenhum commit novo, e `trailer-duas-frentes-recusa`)
4. `grep -q 'trailer-sem-tarefa-nada-muda' pecas/scripts/frentes/trailer.test.sh && grep -q 'trailer-amend-nao-duplica' pecas/scripts/frentes/trailer.test.sh && sh pecas/scripts/frentes/trailer.test.sh` (casos `trailer-sem-tarefa-nada-muda`, `trailer-plano-fechado-nada-muda`, `trailer-mensagem-do-editor` e `trailer-amend-nao-duplica`, este com mutante sem `--if-exists replace` que o derruba)
5. `grep -q 'assume-trailers' pecas/scripts/frentes/assumir.test.sh && sh pecas/scripts/frentes/assumir.test.sh` (caso `assume-trailers`: `git log -1 --format=%B` no bare traz `Plano:` e `Frente:`)
6. `grep -q 'frente-trailer-sem-miolo-passa' pecas/hooks/versionamento.test.sh && grep -q 'commit-msg-segue-chamando-spec-acompanha' pecas/hooks/versionamento.test.sh && sh pecas/hooks/versionamento.test.sh && grep -q '"origem": "pecas/hooks/frente-trailer"' maquina.json` (casos `chama a frente-trailer`, `frente-trailer-sem-miolo-passa` e `commit-msg-segue-chamando-spec-acompanha`)
7. `grep -q 'instalado-grava-rodape' tests/instalacao.test.sh && sh tests/instalacao.test.sh` (caso `instalado-grava-rodape`: o projeto instalado grava o rodapé e recusa a frente errada)
8. `grep -q 'indice-squash-barra' pecas/scripts/frentes/indice.test.sh && sh pecas/scripts/frentes/indice.test.sh` (o caso `indice-squash-barra` do AC-926 segue passando)
9. `grep -q 'molde-rodape' pecas/scripts/frentes/prompts.test.sh && sh pecas/scripts/frentes/prompts.test.sh` (caso `molde-rodape`: o prompt traz `o hook do commit-msg grava` e não manda digitar `Plano:` nem `Frente:`)
10. `grep -q 'trailer-chave-de-ticket-nada-muda' pecas/scripts/frentes/trailer.test.sh && sh pecas/scripts/frentes/trailer.test.sh` (caso `trailer-chave-de-ticket-nada-muda`: `fix: CHAT-905 corrige o login` sai 0 e a mensagem fica igual, sem `Plano:` nem `Frente:`, e `T-905 T-906` no assunto acham os dois)

#### AC-951 — Outra falha do gh run list é sem conferência (D22)
- Dado `.github/workflows/`, sem a linha `ci:`, e um `gh run list` que falha por outro motivo que não o login
- Então `frentes.sh ci` imprime `ci: sem conferência (<primeira linha do erro>)` e sai 0
- E `ci --esperar` (duas ou mais frentes) e `ci --fechar` contam como pendente e tentam de novo no ciclo seguinte, e no teto da chamada saem 0 com a linha (não 4: o `pode-sair` é quem recusa); o `--esperar` de uma frente age como o `ci` simples
- E o `pode-sair` recusa, e a falha de login segue dando `sem gh (pulado)`
- E a skill põe a linha tal qual na `## Execução`

Verificação:
1. `grep -q 'ci-gh-erro-sem-conferencia' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (caso `ci-gh-erro-sem-conferencia`: o `gh` falso sai 1 com uma mensagem de rede de duas linhas; a saída é `ci: sem conferência (` com a primeira linha só, código 0)
2. `grep -q 'ci-esperar-gh-erro' pecas/scripts/frentes/frentes.test.sh && grep -q 'ci-fechar-gh-erro' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (casos `ci-esperar-gh-erro` e `ci-fechar-gh-erro`: falha duas vezes e depois verde sai 0; sempre falhando sai 0 com a linha `ci: sem conferência (` no teto, e não 4; `ci-esperar-uma-frente-gh-erro`: sai 0 de imediato)
3. `grep -q 'pode-sair-sem-conferencia' pecas/scripts/frentes/frentes.test.sh && grep -q 'ci-gh-sem-login' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (caso `pode-sair-sem-conferencia`: saída 1 com a linha `ci:`; `ci-gh-sem-login` segue dando `sem gh (pulado)`)
4. `grep -q 'ci-sem-conferencia-na-skill' tests/skill-spec.test.py && python3 tests/skill-spec.test.py` (caso `ci-sem-conferencia-na-skill`: a linha vai tal qual à `## Execução`, e no `--fechar` conta como pendente)

#### AC-952 — O comunicar sem a ref da integração sai 1 (D23)
- Dado um clone sem a ref `origin/<integracao>` depois do `git fetch`
- Quando se roda `frentes.sh comunicar`, `comunicar --mesmo <id>` ou `comunicar --fechado <id>`
- Então cada um sai 1 com `escreva integracao: no convencoes.md` e não grava nada no plano
- E com a ref no lugar as três gravam como no AC-944

Verificação:
1. `grep -q 'comunicar-sem-ref' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (caso `comunicar-sem-ref`: as três formas saem 1 com a mensagem e `git diff` do plano vazio)
2. `grep -q 'comunicar-com-commit' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh` (o caso `comunicar-com-commit` do AC-944 segue passando)

#### AC-953 — A skill e a documentação dizem a pasta, a linha do id, o README e o rodapé (D19, D20, D21)
- Então a skill diz a pasta do plano (`README.md` e `frente-<n>/prompt.md`), a linha do id, o README e que o rodapé `Plano:` e `Frente:` o hook grava e o agente nunca digita, com o `git log --grep`
- E a `DOCUMENTACAO.md` diz o mesmo, com o `frente-trailer`, a recusa `T-NNN é da frente X; esta pasta está na frente Y`, o `sem conferência` do CI e a recusa do `comunicar` sem a ref
- E nem a skill nem a documentação mandam procurar o prompt em `prompts/<plano>`

Verificação:
1. `grep -qF 'frente-<n>/prompt.md' pecas/spec/SKILL.md && grep -qF 'git log --grep' pecas/spec/SKILL.md && grep -q 'o hook grava' pecas/spec/SKILL.md && grep -q 'pasta-do-plano-na-skill' tests/skill-spec.test.py && grep -q 'rodape-do-hook-na-skill' tests/skill-spec.test.py && python3 tests/skill-spec.test.py` (casos `pasta-do-plano-na-skill` e `rodape-do-hook-na-skill`)
2. `grep -qF 'frente-<n>/prompt.md' docs/DOCUMENTACAO.md && grep -qF 'git log --grep' docs/DOCUMENTACAO.md && grep -q 'frente-trailer' docs/DOCUMENTACAO.md && grep -q 'sem conferência' docs/DOCUMENTACAO.md && python3 manutencao/verificar-links.py && test -z "$(for c in $(grep -ohE '(pecas|manutencao|tests|instalador)/[A-Za-z0-9_./-]+\.(sh|py|md|json|yml|mjs)' docs/DOCUMENTACAO.md README.md CHANGELOG.md ATUALIZAR.md | sort -u); do [ -e "$c" ] || echo "$c"; done)"`
3. `! grep -q 'prompts/<plano>' pecas/spec/SKILL.md docs/DOCUMENTACAO.md`

#### AC-954 — O kit aposenta o arquivo que já entregou: a atualização o apaga se está como o kit o entregou, e nunca apaga o que a pessoa editou (decisão do dono, 06/12/2026)
- Dado o `maquina.json` com a lista `aposentadas` (`destino`, `entregues`, que são os blobs do git de todo conteúdo que o kit deu àquele caminho, e `motivo`) e um projeto que ainda tem um arquivo aposentado
- Quando se roda `atualizar.py --aplicar` (a atualização, num clone e num pacote do npm)
- Então o arquivo cujo blob é um dos `entregues` é apagado sem pergunta e sem backup, o relatório o nomeia como `retirada`, e a versão do kit é gravada, porque o arquivo não fica como sobra
- E o arquivo que a pessoa editou, com blob fora dos `entregues`, fica como estava e entra no relatório como `sobra` que o kit aposentou, a versão não avança enquanto ela não decidir, e o `--trocar` o apaga, com backup
- E a segunda atualização não muda nada, com ou sem arquivo editado pendente
- E o que não é do kit nunca é apagado: caminho que uma peça de hoje entrega (a declaração enganada), link com o conteúdo do kit, no último componente do caminho ou em qualquer pasta dele quando o caminho real sai do projeto (o link que fica dentro do projeto não impede a retirada), e entrada malformada da lista
- E o manifesto real declara só a fixture `reprova-dev-nome-repetido.md`, com blobs que o git do kit conhece e nenhum caminho de peça de hoje, e o experimento da tag anterior de `tests/atualizar.test.py` volta a 0 falhas, sem mudar a lógica dos quatro casos dele
- E o teste tem quatro mutantes que reprovam (mecanismo desligado, apagar a editada, apagar peça viva e apagar o link), e o núcleo (`instalador/nucleo/aposentadas.py`) só decide sobre dado, como confere `tests/arquitetura.test.py`

Verificação:
1. `grep -q 'aposentadas: o --aplicar apaga o que esta como o kit entregou' tests/atualizar.test.py && grep -q 'aposentadas: sem arquivo aposentado pendente' tests/atualizar.test.py && python3 tests/atualizar.test.py` (casos de apagar, de relatar como `retirada` e de gravar a versão, no clone e no modo pacote: `0 falha(s)`)
2. `grep -q 'aposentadas: o relatorio nomeia a editada como sobra' tests/atualizar.test.py && grep -q 'aposentadas: o --trocar apaga a editada' tests/atualizar.test.py && python3 tests/atualizar.test.py` (a editada fica, com o que a pessoa escreveu, a versão não avança e o `--trocar` a apaga)
3. `grep -q 'aposentadas: a segunda atualizacao nao muda nada' tests/atualizar.test.py && grep -q 'aposentadas: repetir com a editada pendente nao muda nada' tests/atualizar.test.py && python3 tests/atualizar.test.py` (nada muda na segunda rodada)
4. `grep -q 'aposentadas: a peca viva que a declaracao cita por engano nao e apagada' tests/atualizar.test.py && grep -q 'aposentadas: o link com o conteudo do kit' tests/atualizar.test.py && grep -q 'malformada nunca apaga nada' tests/atualizar.test.py && python3 tests/atualizar.test.py`
5. `python3 -c "import json; a=json.load(open('maquina.json'))['aposentadas']; assert [e['destino'] for e in a]==['spec/_fontes/fixtures/plano/reprova-dev-nome-repetido.md']" && python3 tests/atualizar.test.py` (só a fixture está declarada, os blobs são do git do kit e nenhum caminho é de peça de hoje: casos `manifesto: todo blob entregue de aposentada` e `manifesto: nenhuma aposentada`; o experimento da tag anterior sai com `0 falha(s)`)
6. `python3 tests/atualizar.test.py | grep -c 'aposentadas, mutante'` (8: os quatro mutantes, no clone e no modo pacote, todos `ok`) e `python3 tests/arquitetura.test.py` (`0 falha(s)`)

#### AC-955 — O erro de montagem é peça do kit: a regra nos executores, o catálogo e a conferência na aprovação (decisão do dono, 06/12/2026, Emenda 6)
- Dado um executor (`etapa`, `pleno`, `mecanico` ou `levantamento`) que acha erro ou conflito na montagem de um plano, frente, grafo ou tarefa
- Quando devolve o retorno da tarefa
- Então devolve a linha `MONTAGEM:` com o que, onde (`arquivo:linha`) e os planos e tarefas envolvidos; a `etapa` para a tarefa afetada, não contorna, registra o caso em `## Comunicados` e o devolve em `RESTA`
- E a regra está na skill e no `roteamento.md` (seção "Erro de montagem"), nas quatro peças-fonte e nas cópias dos dois runtimes (o `levantamento` só no Claude), e as peças que o manifesto entrega ao projeto a trazem
- E o catálogo `pecas/spec/templates/erros-de-montagem.md` tem as oito classes desta fase, e cada uma nomeia uma checagem que existe no validador ou diz `sem checagem: pendência ao dono`; a regra do laço (todo `MONTAGEM:` vira checagem e teste antes de o plano seguir, ou pendência ao dono) está no catálogo e na skill
- E a skill manda rodar a conferência conjunta do validador antes de gravar `status: aprovado`, e a conferência conjunta que já existe (T-910) reprova o que o catálogo diz que ela pega
- E o modelo do juiz e a peça `juiz` do 051226-7, quando existirem, também citam `MONTAGEM:`

Verificação:
1. `grep -qF 'MONTAGEM:' pecas/spec/SKILL.md && grep -qF 'MONTAGEM:' pecas/spec/templates/roteamento.md && grep -q 'montagem-na-skill-e-no-roteamento' tests/montagem.test.py && python3 tests/montagem.test.py` (casos `montagem-na-skill-e-no-roteamento` e `montagem-aprovacao-na-skill`: a seção "Erro de montagem" nos dois, e a frase "antes de gravar `status: aprovado`" com o `verificar-plano.sh`)
2. `for f in manutencao/agentes/etapa.md manutencao/agentes/pleno.md manutencao/agentes/mecanico.md manutencao/agentes/levantamento.md pecas/claude/agents/etapa.md pecas/claude/agents/pleno.md pecas/claude/agents/mecanico.md pecas/claude/agents/levantamento.md pecas/opencode/agents/etapa.md pecas/opencode/agents/pleno.md pecas/opencode/agents/mecanico.md; do grep -qF 'MONTAGEM:' "$f" || exit 1; done && python3 manutencao/gerar-agentes.py --verificar && python3 tests/agentes.test.py && python3 tests/montagem.test.py` (casos `montagem-nas-pecas-dos-executores` e `montagem-na-fonte`; o `--verificar` sai 0, sem cópia defasada)
3. `python3 tests/montagem.test.py` (caso `montagem-no-manifesto`: toda peça de executor do `maquina.json` traz a linha; caso `montagem-no-juiz`: o `manutencao/agentes/juiz.md` e o `pecas/spec/templates/juiz.md`, se existem, a trazem; hoje não existem e o caso diz `juiz ainda não existe`)
4. `grep -q 'catalogo-oito-classes' tests/montagem.test.py && grep -q 'catalogo-checagem-existe' tests/montagem.test.py && test -f pecas/spec/templates/erros-de-montagem.md && python3 tests/montagem.test.py` (as oito classes pelo nome: `escreve-sem-depois`, `depois-so-na-prosa`, `ciclo-de-depois`, `verifica-impossivel-no-kit`, `contrato-diverge-do-ac`, `escreve-sem-o-teste`, `aposentadoria-faltando` e `linha-citada-defasada`; cada checagem nomeada existe em `pecas/scripts/verificar-plano.sh` ou `pecas/scripts/verificar.test.sh`)
5. `python3 tests/montagem.test.py | grep -c 'montagem, mutante'` (4 ou mais, todos `ok`: peça sem a linha, catálogo com checagem inventada, classe sem checagem nem pendência e skill sem a frase da aprovação, cada um reprova algum caso)
6. `sh pecas/scripts/verificar.test.sh | tail -1` (`0 falha(s)`, com os casos `proposto-conflito-reprova`, `depois-no-cabecalho-nao-conta` e `depois-ciclo-reprova` que o catálogo cita) e `sh testar.sh | tail -1` (`harnesses verdes`)

## Grafo de execução

```plano
limite: 4
devs: 2
depois: 051226-1-orientar-o-uso
justificativa: 30 tarefas em três frentes (a T-927, concluída, escreve o maquina.json antes da T-902; a T-928 e a T-929, da Emenda 6, da frente 2, entram depois da T-906 e das tarefas da skill e do roteamento e fecham o plano nas etapas 9 e 10, sem reabrir etapa concluída nem tocar arquivo das tarefas abertas); a T-900 abre sozinha; a fundação serializa o validador (T-907, T-910 e T-911 escrevem o verificar-plano.sh e o teste dele), a frente 1 serializa o frentes.test.sh (T-912 a T-914), e a frente 2 serializa a skill; a T-908 espera a T-902, que escreve o mesmo ligar-no-kit.py; o gargalo é a revisão de cinco mecanismos ao mesmo tempo
motivo_serial: a T-900 congela o contrato que todas as outras tarefas leem, e escreve o arquivo que a T-901 também escreve

### T-900 — Os contratos: o formato, a interface do frentes.sh, o registro, os comunicados e as regras estreitas [concluida]
- refs: AC-900, AC-933, AC-935, AC-946, AC-947, AC-948, AC-950
- depende: -
- escreve: pecas/spec/templates/feature.md, docs/plans/051226-2-frentes-sem-brecha.md
- possui: contrato-frentes
- le: -
- contexto: as decisões D3 a D9, D12, D13 e D19 a D23, a seção ## Contratos deste plano (itens 1 a 16), e pecas/spec/templates/feature.md:120 e :181
- prova: o feature.md traz compartilhados:, depois:, ## Comunicados e ## Execução com a subseção por frente, pode sair:, mesmo caso: e fechado:; este plano tem a seção ## Contratos com o que está em "O que a T-900 congela", item por item, com o `ci --fechar`, o `sem gh`, o `sem run` e o `@<sha curto da base>` dos itens 2, 4 e 11, o `ci: sem conferência (<primeira linha do erro>)` do D22 e os itens 15 e 16 (a pasta do plano, a linha do id, o README e o rodapé do commit); o feature.md traz também `derivados:`
- verifica: test -z "$(for t in 'compartilhados:' 'depois:' 'mesmo caso:' 'fechado:' 'pode sair:' '### Frente' '## Orientação por frente' 'derivados:'; do grep -qF -- "$t" pecas/spec/templates/feature.md || echo "$t"; done)" && test "$(awk '/^## /{f=($0 ~ /^## Contratos/)} f' docs/plans/051226-2-frentes-sem-brecha.md | grep -c 'frentes.sh comunicar\|frentes.sh indice\|OUTRA FRENTE:\|prumo-frente\|apply_patch')" -ge 5 && test -z "$(for t in 'ci --fechar' 'sem gh (pulado)' 'sem run' '@<sha curto da base>' 'sem conferência (<primeira linha do erro>)' 'frente-trailer' 'frente-<n>/prompt.md' 'git log --grep'; do awk '/^## /{f=($0 ~ /^## Contratos/)} f' docs/plans/051226-2-frentes-sem-brecha.md | grep -qF -- "$t" || echo "$t"; done)" && sh pecas/scripts/verificar-plano.sh docs/plans/051226-2-frentes-sem-brecha.md
- executor: mecanico
- frente: 0

### T-901 — A prova de profundidade: sessão, condutor, etapa, executor, nos dois runtimes [concluida]
- refs: AC-911
- depende: T-900
- escreve: docs/plans/051226-2-frentes-sem-brecha.md
- possui: -
- le: -
- contexto: D10 e o item 12 de ## Contratos, pecas/spec/SKILL.md:144-152 (o :148 já diz que o OpenCode tem profundidade 1; a medida vale mesmo assim), pecas/claude/agents/etapa.md:45 e pecas/opencode/agents/etapa.md:51; escreve só sob ### Frente 0 da seção ## Execução
- prova: a ## Execução, sob ### Frente 0, tem a linha Medida da cadeia (claude): e a linha Medida da cadeia (opencode): com o comando e a saída curta de cada runtime, e a linha Saída para o runtime que não aninha: quando algum não aninhar; a medida vem de agentes descartáveis numa pasta temporária, não da documentação
- verifica: grep -q '^Medida da cadeia (claude):' docs/plans/051226-2-frentes-sem-brecha.md && grep -q '^Medida da cadeia (opencode):' docs/plans/051226-2-frentes-sem-brecha.md && sh pecas/scripts/verificar-plano.sh docs/plans/051226-2-frentes-sem-brecha.md
- executor: pleno
- decidir: portabilidade: montar os agentes descartáveis numa pasta temporária e medir a cadeia nos dois runtimes (claude -p e opencode run), com o que cada binário aceita na máquina, sem apoio na documentação
- frente: 0

### T-902 — O registro, as cascas fixas e o condutor [concluida]
- refs: AC-906, AC-911, AC-916, AC-917, AC-923, AC-942
- depende: T-900, T-901, T-927
- motivo_depende: o condutor que esta tarefa escreve só entra com a medida que a T-901 fez nos dois runtimes; e a T-927, concluída, já escreveu o maquina.json (a lista `aposentadas`), que esta tarefa também escreve: as entradas de peça entram no `pecas`, e a lista fica como está
- escreve: pecas/scripts/frentes.sh, pecas/scripts/frentes/uso.sh, pecas/claude/hooks/trava-frente.py, pecas/claude/hooks/prumo_frente/__init__.py, pecas/claude/hooks/prumo_frente/lancador.test.py, manutencao/agentes/condutor.md, manutencao/agentes/frontmatter/claude/condutor.yml, manutencao/agentes/frontmatter/opencode/condutor.yml, pecas/claude/agents/condutor.md, pecas/opencode/agents/condutor.md, maquina.json, pecas/claude/settings.json, instalador/modelos.py, manutencao/ligar-no-kit.py, tests/manifesto.test.py, tests/modelos.test.py, tests/ligar-no-kit.test.py, tests/combinacoes.test.py
- possui: -
- le: contrato-frentes
- contexto: os itens 8, 9 e 12 de ## Contratos e a D10 (o condutor só conduz o laço de pecas/spec/SKILL.md:144-152, com as paradas do item 5 dele (:150), e a saída que a T-901 mediu); o lançador do item 8, com os dois ramos (sem o regra.py, cala dentro do kit e sai 2 com o comando que reinstala num projeto), provado em prumo_frente/lancador.test.py, que esta tarefa cria (o trava-frente.test.py é da T-916, outra frente); o repasse do frentes.sh inclui o indice, o faixa (AC-924) e o trailer (D21), e o lançador repassa só 0 ou 2 (AC-930); os moldes pecas/claude/hooks/trava-pleno.py, as entradas de trava-pleno em maquina.json e em pecas/claude/settings.json (o matcher da trava-frente é o do item 9) e o agente pleno em manutencao/agentes/pleno.md; instalador/modelos.py:46-51, manutencao/ligar-no-kit.py:36 e tests/manifesto.test.py:90-100 (o conjunto RUNTIME de :93-95 passa de seis a oito entradas, e a mensagem do teste de seis para oito); a entrada da pasta pecas/scripts/fixtures em maquina.json, como molde de entrada de pasta; no fechamento da fase o condutor chama o que a skill manda (`frentes.sh ci --fechar`, D16) e, se o subcomando sair com o uso, registra `ci: sem conferência (ci.sh ausente)`
- prova: as cascas existem na forma final (frentes.sh repassando, com o indice, o faixa, o trailer, o dono, o prompts, o prompt e o assumir, uso.sh, que também responde pelo subcomando cujo módulo ainda não existe, trava-frente.py com os dois ramos provados pelos casos sem-miolo-no-kit-passa-em-silencio e sem-miolo-no-projeto-barra de lancador.test.py), o condutor está nas fontes e nas duas gerações e só conduz o laço, e o registro está em dia (as duas pastas como pasta no maquina.json, o hook novo no settings.json com o matcher do item 9, o sinal runtime em trava-frente.py e em prumo_frente com o conjunto do teste em oito, o condutor no degrau pleno do `AGENTES_POR_PAPEL` de modelos.py, nos dois runtimes, com o caso novo em tests/modelos.test.py que confere `".claude/agents/condutor.md"` e `".opencode/agents/condutor.md"` como `pleno`: sem a entrada, o `model: <MODELO_PLENO>` do frontmatter do condutor ficaria como pendência no `instalar` e o agente do `.claude/` local sem modelo; e o ligar-no-kit.py importando o mapa do Claude, sem o `navegador.md` (o `ligar-no-kit.py` fixa hoje os quatro agentes sem o navegador, que depende do MCP do Chrome; ao importar o mapa, que traz o navegador, o filtro o mantém fora), com o caso de tests/ligar-no-kit.test.py:57-60 passando de quatro a cinco agentes (mecanico, levantamento, pleno, etapa e condutor) e o condutor no sonnet do recomendado); o condutor, nas fontes e nas duas gerações, diz que registra `ci: sem conferência (ci.sh ausente)` quando o subcomando do CI sai com o uso (AC-942)
- verifica: python3 manutencao/gerar-agentes.py --verificar && python3 tests/manifesto.test.py && python3 tests/modelos.test.py && python3 tests/ligar-no-kit.test.py && python3 tests/combinacoes.test.py && python3 pecas/claude/hooks/prumo_frente/lancador.test.py && grep -q '"origem": "pecas/claude/hooks/prumo_frente"' maquina.json && python3 tests/manifesto.test.py | grep -q 'marca as oito entradas do plugin' && python3 -c 'from instalador.modelos import AGENTES_POR_PAPEL as A; assert A["claude"][".claude/agents/condutor.md"]=="pleno" and A["opencode"][".opencode/agents/condutor.md"]=="pleno"' && grep -q AGENTES_POR_PAPEL manutencao/ligar-no-kit.py && ! grep -qE '"(mecanico|levantamento|etapa)": *"(leve|principal)"' manutencao/ligar-no-kit.py && test -f pecas/claude/agents/condutor.md && test -f pecas/opencode/agents/condutor.md && grep -q 'faixa.sh' pecas/scripts/frentes.sh && grep -q 'assumir.sh' pecas/scripts/frentes.sh && grep -q 'prompts.sh' pecas/scripts/frentes.sh && grep -q 'trailer.sh' pecas/scripts/frentes.sh && test -z "$(for f in manutencao/agentes/condutor.md pecas/claude/agents/condutor.md pecas/opencode/agents/condutor.md; do grep -qF -- 'ci: sem conferência (ci.sh ausente)' "$f" || echo "$f"; done)"
- executor: mecanico
- frente: 0

### T-903 — A casca do commit: o frente-commit, o frente-trailer e a chamada nos hooks [concluida]
- refs: AC-917, AC-918, AC-925, AC-950
- depende: T-902
- motivo_depende: escreve o maquina.json que a T-902 também escreve, e registra as peças ao lado dos registros dela
- escreve: pecas/hooks/frente-commit, pecas/hooks/frente-trailer, pecas/hooks/pre-commit, pecas/hooks/commit-msg, .githooks/pre-commit, .githooks/commit-msg, pecas/hooks/versionamento.test.sh, maquina.json
- possui: -
- le: contrato-frentes
- contexto: D6a, D21 e os itens 7, 8 e 16 de ## Contratos; o molde de peça chamada por hook do git: o spec-acompanha chamado pelo commit-msg (pecas/hooks/commit-msg:27) e a entrada dele em maquina.json:361; a chamada do frente-commit entra em pecas/hooks/pre-commit antes do filtro ACMR de :99-100 (AC-925), só quando ele está ao lado, e em .githooks/pre-commit:4, que hoje só roda o verificar-generico; o caso novo de pecas/hooks/versionamento.test.sh (o pre-commit chama a frente-commit quando ela está ao lado, e segue como era quando não está); no kit, .githooks/pre-commit chama pecas/hooks/frente-commit pela raiz, antes do exec (item 8). O frente-trailer é a casca do rodapé: roda `frentes.sh trailer "$1"`, repassa o código do miolo e sai 0 em silêncio sem o frentes/trailer.sh; o pecas/hooks/commit-msg a chama depois do teste da marca de IA (:18-22) e antes do spec-acompanha (:27), só quando ela está ao lado, sem mudar o que o hook já faz; o .githooks/commit-msg do kit já existe e termina em `exec sh .../verificar-generico.sh --mensagem "$1"`, e a chamada de pecas/hooks/frente-trailer entra antes desse exec; a entrada do frente-trailer no maquina.json é a do frente-commit (peça spec, executável)
- prova: o frente-commit existe na forma final (sai 0 em silêncio quando o frentes/indice.sh não existe, e roda o frentes.sh indice quando existe), o pre-commit e o .githooks/pre-commit o chamam sem mudar o que já barravam, o maquina.json o registra como peça spec executável, e o versionamento.test.sh prova a chamada nos dois sentidos, e a chamada fica antes do filtro ACMR (AC-925); o frente-trailer existe na forma final (sai 0 em silêncio sem o frentes/trailer.sh e repassa o código do miolo quando existe), o pecas/hooks/commit-msg e o .githooks/commit-msg o chamam antes do que já faziam e sem mudá-lo, o maquina.json o registra, e o versionamento.test.sh prova a chamada nos dois sentidos e que o commit-msg segue chamando o spec-acompanha (casos `chama a frente-trailer`, `frente-trailer-sem-miolo-passa` e `commit-msg-segue-chamando-spec-acompanha`)
- verifica: grep -q 'chama a frente-commit' pecas/hooks/versionamento.test.sh && grep -q 'chama a frente-trailer' pecas/hooks/versionamento.test.sh && grep -q 'frente-trailer-sem-miolo-passa' pecas/hooks/versionamento.test.sh && grep -q 'commit-msg-segue-chamando-spec-acompanha' pecas/hooks/versionamento.test.sh && sh pecas/hooks/versionamento.test.sh && python3 tests/manifesto.test.py && python3 tests/combinacoes.test.py && python3 tests/instalar-copias.test.py && grep -q 'frente-commit' pecas/hooks/pre-commit && grep -q 'frente-commit' .githooks/pre-commit && grep -q '"origem": "pecas/hooks/frente-commit"' maquina.json && grep -q '"origem": "pecas/hooks/frente-trailer"' maquina.json && test "$(grep -n 'frente-commit' pecas/hooks/pre-commit | head -1 | cut -d: -f1)" -lt "$(grep -n 'ACMR' pecas/hooks/pre-commit | head -1 | cut -d: -f1)" && test "$(grep -n 'frente-commit' .githooks/pre-commit | head -1 | cut -d: -f1)" -lt "$(grep -n '^exec ' .githooks/pre-commit | cut -d: -f1)" && test "$(grep -n 'frente-trailer" "\$1"' pecas/hooks/commit-msg | head -1 | cut -d: -f1)" -lt "$(grep -n 'spec-acompanha" "\$1"' pecas/hooks/commit-msg | head -1 | cut -d: -f1)" && test "$(grep -n 'frente-trailer" "\$1"' .githooks/commit-msg | head -1 | cut -d: -f1)" -lt "$(grep -n '^exec ' .githooks/commit-msg | cut -d: -f1)" && sh -x .githooks/pre-commit 2>&1 | grep -q 'pecas/hooks/frente-commit' && m=$(mktemp) && echo 'chore: x' > "$m" && { sh -x .githooks/commit-msg "$m" 2>&1 | grep -q 'pecas/hooks/frente-trailer'; r=$?; rm -f "$m"; test $r -eq 0; }
- executor: mecanico
- frente: 0

### T-904 — O registro da frente e o gerador de prompts [concluida]
- refs: AC-904, AC-919, AC-935, AC-936, AC-946, AC-947, AC-950
- depende: T-902, T-907
- motivo_depende: a casca da T-902 repassa os subcomandos e registra a pasta dos módulos, e o prompts.sh lê o plano pelo --dados que a T-907 escreve
- escreve: pecas/scripts/frentes/registro.sh, pecas/scripts/frentes/registro.test.sh, pecas/scripts/frentes/prompts.sh, pecas/scripts/frentes/prompts.test.sh
- possui: -
- le: contrato-frentes
- contexto: D4, D14, D19 e os itens 2, 3, 4, 5, 11, 13 e 15 (só a linha do id) de ## Contratos; o bloco plano e as etapas saem de `verificar-plano.sh --dados` (o validador não se edita nem se copia aqui); o molde de harness: pecas/scripts/verificar.test.sh:25-40
- prova: o frente grava (com a chave `dev:`) e mostra o registro por worktree; o registro de ex-dono vale como sem frente gravada e o `frente <plano> <n>` de frente ocupada em origin recusa (caso `registro-de-ex-dono`); o prompts, o prompts --conferir, o prompts --hash e o prompt fazem o item 13 byte a byte, na pasta do plano (caso `prompt-na-pasta-do-plano`) e com a linha do id do item 15 (casos `linha-do-id-prompt`, `linha-do-id-link-resolve`, `linha-do-id-tarefas` e `linha-do-id-editada-velha`), com os casos do AC-935 e os do AC-936 que são do conferir, e o validador segue igual com prompt velho (caso `validador-ignora-prompt-velho`); o `frente` aceita `--nome` (caso `frente-com-nome`); com integração `main` ou `master` o prompt manda abrir PR (caso `molde-integracao-main`); com o plano ignorado o `prompts` sai 1 e o `--conferir` sai 0 (casos `plano-ignorado` e `conferir-plano-ignorado`); o órfão se procura dentro da pasta do plano e o `guia.md` fica (casos `conferir-orfao-na-pasta` e `orfao-apagado-guia-fica`); o molde diz que o hook grava o rodapé do commit e não manda digitá-lo (caso `molde-rodape`); o README é da T-926
- verifica: test -z "$(for c in frente-por-worktree frente-sem-status frente-um-dev frente-n-devs registro-de-ex-dono frente-com-nome; do grep -qF -- $c pecas/scripts/frentes/registro.test.sh || echo $c; done)" && test -z "$(for c in gera-igual tarefa-em-um-so sem-orientacao um-dev prompt-por-id prompt-por-tarefa prompt-ambiguo hash-dos-prompts plano-ignorado conferir-falta conferir-velho conferir-orfao validador-ignora-prompt-velho molde-integracao-main conferir-plano-ignorado prompt-na-pasta-do-plano linha-do-id-prompt linha-do-id-link-resolve linha-do-id-tarefas linha-do-id-editada-velha conferir-orfao-na-pasta orfao-apagado-guia-fica molde-rodape; do grep -qF -- $c pecas/scripts/frentes/prompts.test.sh || echo $c; done)" && sh pecas/scripts/frentes/registro.test.sh && sh pecas/scripts/frentes/prompts.test.sh
- executor: pleno
- decidir: portabilidade: gerar o mesmo byte e o mesmo hash a partir do --dados e da orientação, e ler o nome do dono da frente em origin sem rede, em POSIX sh que rode no Linux e no macOS
- frente: 0

### T-905 — O assumir: o nome no plano, o push, o branch, o registro e o prompt [concluida]
- refs: AC-936, AC-937, AC-938, AC-949, AC-950
- depende: T-904, T-926
- motivo_depende: grava o registro pelo registro.sh e imprime o prompt e gera o README pelo prompts.sh, que a T-926 completa
- escreve: pecas/scripts/frentes/assumir.sh, pecas/scripts/frentes/assumir.test.sh
- possui: -
- le: contrato-frentes
- contexto: D14, D15, D20, D21 e os itens 2, 3, 5, 11, 13, 14 e 16 de ## Contratos; os testes usam um repositório bare como origin e dois clones numa pasta temporária
- prova: os casos dos AC-937 e AC-938 e o `prompt-velho` do AC-936 passam, e a mutação do push com --force derruba o caso corrida; o commit soma a linha `dev_<n>` e o README regerado, no mesmo commit, com o `prompts --hash` igual (casos `assume-gera-readme` e `assume-hash-igual`), o README velho não impede (caso `assume-readme-velho-passa`) e o commit leva `Plano:` e `Frente:` (caso `assume-trailers`)
- verifica: test -z "$(for c in assume assume-de-novo assume-de-novo-arvore-suja assume-de-novo-conferencia-velha frente-ocupada troca-com-de corrida mesmo-nome-outro-email nome-generico arvore-suja outra-frente fundacao-aberta plano-ignorado prompt-velho sem-conferencia conferencia-velha sem-remoto hook-recusa branch-frente-ocupado integracao-main hook-em-pasta-ignorada sigterm-sem-worktree duas-frentes duas-frentes-passa-no-validador assume-gera-readme assume-hash-igual assume-readme-velho-passa assume-trailers; do grep -qF -- $c pecas/scripts/frentes/assumir.test.sh || echo $c; done)" && sh pecas/scripts/frentes/assumir.test.sh
- executor: pleno
- decidir: trava: o push que arbitra a frente, a corrida e o SIGTERM provocados de forma determinística no teste, os hooks do checkout principal valendo no worktree temporário e a limpeza dele em toda saída
- frente: 0

### T-906 — Os prompts deste plano e a regra no contexto do kit [concluida]
- refs: AC-939, AC-943
- depende: T-903, T-905, T-911, T-925
- motivo_depende: o commit passa pelo pre-commit da T-903, o assumir da T-905 é o que a regra manda rodar, os prompts fecham a fundação, que vai até o validador da T-911, e sem a T-925 o commit de um worktree é barrado
- escreve: docs/plans/051226-2-frentes-sem-brecha.md, docs/plans/051226-2-frentes-sem-brecha/README.md, docs/plans/051226-2-frentes-sem-brecha/frente-1/prompt.md, docs/plans/051226-2-frentes-sem-brecha/frente-2/prompt.md, CLAUDE.md
- possui: -
- le: -
- contexto: D14, D15, D19, D20, os itens 13 e 15 de ## Contratos e as tarefas das frentes 1 e 2; a seção ## Orientação por frente se escreve a partir do que as T-900 a T-905, a T-907, a T-910 e a T-911 entregaram, com arquivo:linha ou comando; no `cuidado` de cada frente vão: o formato literal da entrada manual de comunicado, `- **C-<ddmmaa>-<hhmm>-<frente> → <frente ou todas>:** @<sha> <texto>`, com o `@<sha>` do `git rev-parse --short "$(git merge-base HEAD origin/<integracao>)"`, depois de `git fetch origin <integracao>` (D5), sob a `### Frente <n>` de quem escreve (o comunicar e o comunicados só existem depois da T-912, e a trava-frente depois da T-916); o portão deste kit, `sh testar.sh`; e que a recusa no commit só existe depois da T-912 e da T-919 e o rodapé do hook, depois da T-909; no CLAUDE.md, até quatro linhas
- prova: a orientação das frentes 1 e 2 está preenchida, com o formato manual (com o `@<sha>` da base, D5), o `sh testar.sh` e o aviso da recusa no commit no `cuidado`, o README e os dois prompts gerados na pasta do plano, o --conferir verde e o CLAUDE.md diz o que fazer quando o dev diz a frente; o molde dos prompts traz a regra "Achou algo que toca arquivo, contrato ou regra de outra frente, bloqueie ou não: comunicar" (AC-943); a linha Prompts conferidos, com o hash do `prompts --hash`, é da sessão, depois do leitor em contexto novo (D15)
- verifica: sh pecas/scripts/frentes.sh prompts --conferir docs/plans/051226-2-frentes-sem-brecha.md && grep -q '^> id 051226-2-frentes-sem-brecha · plano ' docs/plans/051226-2-frentes-sem-brecha/README.md && for f in docs/plans/051226-2-frentes-sem-brecha/frente-[12]/prompt.md; do grep -qF 'C-<ddmmaa>-<hhmm>-' "$f" && grep -qF 'sh testar.sh' "$f" && grep -qF 'git merge-base HEAD origin/' "$f" && grep -qF 'bloqueie ou não: comunicar' "$f" && grep -qF 'T-919' "$f" && grep -qF 'T-909' "$f" || exit 1; done && grep -q 'frentes.sh assumir' CLAUDE.md
- executor: pleno
- decidir: código não lido: o que a fundação (T-900 a T-905, T-907, T-910 e T-911) entregou e o dev de cada frente precisa saber para não ter dúvida sem esta conversa
- frente: 0

### T-907 — O validador aceita um dev em várias frentes e entrega os dados do plano [concluida]
- refs: AC-941, AC-946
- depende: T-900
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh, pecas/scripts/fixtures/plano/reprova-dev-nome-repetido.md, pecas/scripts/fixtures/plano/passa-dev-em-duas-frentes.md, pecas/spec/templates/feature.md
- possui: -
- le: -
- contexto: D15, D19, D20 e D21 e o item 5 de ## Contratos (o `--dados` ganha `aberto` e `dev <n>`); em pecas/scripts/verificar-plano.sh, a recusa que sai (:356-363, com o comentário de :341-343) e o cabeçalho que recusa campo desconhecido (:245-257); a fixture pecas/scripts/fixtures/plano/reprova-dev-nome-repetido.md passa a ser passa-dev-em-duas-frentes.md, com o `<!-- espera: -->` do resumo; o laço das fixtures em pecas/scripts/verificar.test.sh:98-112; e a frase de pecas/spec/templates/feature.md:181
- prova: o mesmo nome em duas frentes sai 0 (fixture passa-dev-em-duas-frentes.md) e o `dev_<n>` repetido para a mesma frente segue saindo 1; `compartilhados:` no bloco plano é aceito (caso `compartilhados-aceito`); `--dados <plano>` imprime as linhas do item 5, com `aberto` e `dev <n>`, e nada confere de prompt (caso `dados-do-plano`); a pasta do plano ao lado do plano, com um README e um arquivo que parece plano dentro, não vira plano e não muda a saída (caso `pasta-do-plano-nao-e-plano`, D19); o feature.md não diz mais que o mesmo nome é recusado; a saída de um plano sem esses campos é a de hoje
- verifica: grep -q 'compartilhados-aceito' pecas/scripts/verificar.test.sh && grep -q 'dados-do-plano' pecas/scripts/verificar.test.sh && grep -q 'pasta-do-plano-nao-e-plano' pecas/scripts/verificar.test.sh && test -f pecas/scripts/fixtures/plano/passa-dev-em-duas-frentes.md && ! test -e pecas/scripts/fixtures/plano/reprova-dev-nome-repetido.md && sh pecas/scripts/verificar.test.sh && ! grep -qF 'frente repetida e o mesmo nome em duas frentes' pecas/spec/templates/feature.md
- executor: mecanico
- frente: 0

### T-908 — O --help e o argumento desconhecido não gravam nos três scripts de manutenção [concluida]
- refs: AC-945
- depende: T-902
- motivo_depende: o manutencao/ligar-no-kit.py e o tests/ligar-no-kit.test.py estão no escreve da T-902, e dois escritores do mesmo arquivo não correm juntos
- escreve: manutencao/ligar-no-kit.py, tests/ligar-no-kit.test.py, manutencao/gerar-agentes.py, tests/agentes.test.py, manutencao/gerar-demonstracoes.py, tests/gerar-demonstracoes.test.py
- possui: -
- le: -
- contexto: D18; manutencao/ligar-no-kit.py:163-181 (o main: o `--help` cai no `montar` e grava, e o `--raiz` sem valor dá IndexError em `argv[argv.index("--raiz") + 1]`), manutencao/gerar-agentes.py:108-120 (o `--help` regera todas as peças geradas), manutencao/gerar-demonstracoes.py:186-187 e :207-209 (lê `--conferir` de sys.argv e, sem ele, grava o site); o tests/etapa.test.py:22 importa o gerar-agentes por spec_from_file_location, então a API do módulo fica; o tests/site.test.sh:9 roda `gerar-demonstracoes.py --conferir`; o tests/gerar-demonstracoes.test.py é arquivo novo, e o testar.sh acha todo `*.test.py`; as opções que existem (`--raiz`, `--conferir`, `--verificar`) não mudam; o teste de cada script roda com a saída desatualizada numa cópia, confere o texto do uso e que nada foi gravado
- prova: `--help` e `-h` imprimem o uso e saem 0 sem gravar, nos três scripts (caso `help-nao-grava` em cada teste); argumento desconhecido e opção sem valor, o `--raiz` sem a pasta no ligar-no-kit.py, saem 2 sem gravar e sem IndexError (casos `argumento-desconhecido-sai-2` e `opcao-sem-valor-sai-2`); as opções de hoje e a API do gerar-agentes seguem como eram; cada script tem dois mutantes que derrubam o teste dele, feitos pela tarefa e revertidos antes de fechar: aceitar argumento desconhecido e tirar o ramo do `--help`; o teste confere o texto do uso e que nada foi gravado, com a saída desatualizada numa cópia
- verifica: grep -q 'help-nao-grava' tests/ligar-no-kit.test.py && grep -q 'help-nao-grava' tests/agentes.test.py && grep -q 'help-nao-grava' tests/gerar-demonstracoes.test.py && grep -q 'argumento-desconhecido-sai-2' tests/ligar-no-kit.test.py && grep -q 'argumento-desconhecido-sai-2' tests/agentes.test.py && grep -q 'argumento-desconhecido-sai-2' tests/gerar-demonstracoes.test.py && grep -q 'opcao-sem-valor-sai-2' tests/ligar-no-kit.test.py && python3 tests/ligar-no-kit.test.py && python3 tests/agentes.test.py && python3 tests/gerar-demonstracoes.test.py && python3 tests/etapa.test.py && sh tests/site.test.sh && python3 manutencao/gerar-agentes.py --verificar
- executor: pleno
- decidir: pergunta: provar o "não grava" por subprocesso numa cópia temporária com a saída desatualizada | pela chamada do main com a escrita trocada por uma que falha
- justificativa_pleno: são três scripts, cada um com o seu teste (seis arquivos), e a decisão de como provar o "não grava" vale para os três do mesmo jeito; a repetição entre eles é a mesma regra de argumento aplicada a três `main`, sem molde que o mecanico possa seguir antes de a primeira prova existir
- frente: 0

### T-909 — O miolo do rodapé: o frentes.sh trailer grava Plano e Frente no commit [concluida]
- refs: AC-912, AC-950
- depende: T-903, T-904, T-907
- motivo_depende: lê a frente da sessão pelo registro.sh da T-904 e os planos abertos pelo --dados da T-907 (com `aberto` e `dev <n>`), e a casca da T-903 é quem o chama
- escreve: pecas/scripts/frentes/trailer.sh, pecas/scripts/frentes/trailer.test.sh
- possui: -
- le: contrato-frentes
- contexto: D21 e os itens 2, 3, 4, 5, 8 e 16 de ## Contratos; a casca pecas/hooks/frente-trailer e a chamada em pecas/hooks/commit-msg que a T-903 deixou, e o repasse `trailer` do frentes.sh que a T-902 deixou; a frente é `<plano>` com devs 1 e `<plano>.<n>` com 2 ou mais; a frente da sessão se lê por `frentes.sh frente` (item 3), e o registro de ex-dono vale como sem frente gravada; o molde de harness é o de pecas/scripts/frentes/registro.test.sh que a T-904 escreveu; o teste faz commits de verdade, com o commit-msg do kit num core.hooksPath de teste
- prova: o commit com `T-NNN` de plano aberto ganha `Plano:` e, com devs 2 ou mais, `Frente:` (casos `trailer-plano-e-frente` e `trailer-um-dev-so-plano`), pelo --dados e sem frente gravada (caso `trailer-sem-registro-grava`); frente gravada diferente da do `T-NNN` sai 1 com `T-NNN é da frente X; esta pasta está na frente Y` e nenhum commit novo (caso `trailer-frente-errada-recusa`), e dois `T-NNN` de frentes diferentes no assunto saem 1 (caso `trailer-duas-frentes-recusa`); assunto sem `T-NNN` e `T-NNN` de plano fechado ou sem plano não mudam a mensagem (casos `trailer-sem-tarefa-nada-muda` e `trailer-plano-fechado-nada-muda`); a chave de ticket `CHAT-905` no assunto não é `T-905` e o commit passa sem mudar, enquanto `T-905 T-906` acham os dois (caso `trailer-chave-de-ticket-nada-muda`); a mensagem do editor, com comentários, passa (caso `trailer-mensagem-do-editor`); `--amend` não duplica (caso `trailer-amend-nao-duplica`), e o mutante sem `--if-exists replace` o derruba, feito pela tarefa e revertido; o miolo sai só 0 ou 1
- verifica: test -z "$(for c in trailer-plano-e-frente trailer-um-dev-so-plano trailer-sem-registro-grava trailer-frente-errada-recusa trailer-duas-frentes-recusa trailer-sem-tarefa-nada-muda trailer-plano-fechado-nada-muda trailer-chave-de-ticket-nada-muda trailer-mensagem-do-editor trailer-amend-nao-duplica; do grep -qF -- $c pecas/scripts/frentes/trailer.test.sh || echo $c; done)" && grep -q 'interpret-trailers' pecas/scripts/frentes/trailer.sh && sh pecas/scripts/frentes/trailer.test.sh
- executor: pleno
- decidir: portabilidade: gravar os trailers por `git interpret-trailers --in-place` num arquivo de mensagem do editor (com comentários e sem rodapé) e achar o plano do `T-NNN` pelos --dados dos planos da pasta, em sh POSIX, no Linux e no macOS
- frente: 1

### T-910 — O validador confere os planos abertos juntos: obra, id único, dono por arquivo e o depois [concluida]
- refs: AC-901, AC-902, AC-903, AC-912, AC-920, AC-923, AC-927, AC-930
- depende: T-901, T-902, T-907
- motivo_depende: entra depois do texto que a T-901 fecha e das cascas e do registro que a T-902 deixa; escreve o verificar-plano.sh e o teste depois da T-907
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh, pecas/scripts/fixtures/abertos/
- possui: -
- le: contrato-frentes
- contexto: D1, D2, D3 e D12 e o item 5 de ## Contratos; pecas/scripts/verificar-plano.sh:300, :405 e :644 e o cabeçalho que hoje recusa campo desconhecido (:257); os casos de pecas/scripts/verificar.test.sh que rodam fixtures/plano; o conjunto conta o plano proposto (nas features, `pronta` é proposto e só `em-implementacao` está em execução, AC-927), o plano inválido não entra no `--donos` (AC-930), o dono é a tarefa pendente ou em-andamento e o arquivo do próprio plano não tem dono; o aviso de id com plano concluído só sai com dois ou mais abertos; o `compartilhados:` já é aceito e o `--dados` já existe (T-907), e o formato dele não muda
- prova: dois planos abertos, o conjunto conferido (o proposto entra), id repetido entre abertos e arquivo em dois donos reprovam dizendo plano, tarefa e frente, o proposto que colide com um em execução reprova só ele (com `depois:` na mensagem) e o em execução sai igual, em-andamento é dono e concluida solta o arquivo, compartilhado dos dois lados passa, id repetido com concluído é aviso só na conferência conjunta, depois: reprova plano em execução com o citado aberto, --donos e --ids imprimem o contrato, e com um plano só a saída é a de hoje; `pronta` não entra no `--donos` (caso `pronta-nao-barra`) e o plano inválido não entra (caso `plano-invalido-donos`)
- verifica: grep -q 'abertos-passa' pecas/scripts/verificar.test.sh && grep -q 'proposto-conflito-reprova' pecas/scripts/verificar.test.sh && grep -q 'depois-reprova' pecas/scripts/verificar.test.sh && grep -q 'pronta-nao-barra' pecas/scripts/verificar.test.sh && grep -q 'plano-invalido-donos' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh
- executor: pleno
- decidir: pergunta: um awk que lê os planos todos da pasta de uma vez | um segundo passo em sh sobre o que o awk de cada plano já imprime com --donos
- justificativa_pleno: as fixtures de pecas/scripts/fixtures/abertos/ são casos de decisão (cada pasta prova uma regra do D1 ao D3 e do D12 e escolhe o plano que a quebra), não repetição de um molde
- frente: 0

### T-911 — O validador confere o formato dos comunicados [concluida]
- refs: AC-905, AC-921, AC-944
- depende: T-910
- escreve: pecas/scripts/verificar-plano.sh, pecas/scripts/verificar.test.sh, pecas/scripts/fixtures/comunicados/
- possui: -
- le: contrato-frentes
- contexto: D5 e os itens 1, 2 e 5 de ## Contratos; o molde: a conferência de campos que a T-910 acrescentou a pecas/scripts/verificar-plano.sh e os casos de pecas/scripts/verificar.test.sh que ela escreveu; a fixture do formato antigo copia a forma da seção de docs/plans/041226-5-componentes-do-atualizar.md:529; o formato novo leva `@<sha curto>` logo depois do `:**` nas três formas, e o validador reprova a entrada do formato novo sem `@[0-9a-f]{7,40}` (D5): as fixtures do formato certo já trazem o `@`
- prova: formato fora do padrão, id repetido, destino que não é frente aberta, mesmo caso ou fechado com id inexistente e entrada de uma frente sob a subseção de outra reprovam, uma regra por fixture; o formato certo, a subseção certa e o formato antigo (## Comunicados para a outra frente) passam; a entrada, o mesmo caso e o fechado sem `@<sha>` depois do `:**` reprovam (caso `comunicado-sem-commit-reprova`)
- verifica: grep -q 'comunicado-formato' pecas/scripts/verificar.test.sh && grep -q 'formato-antigo' pecas/scripts/verificar.test.sh && grep -q 'comunicado-sem-commit-reprova' pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar.test.sh
- executor: mecanico
- frente: 0

### T-912 — O frentes.sh comunica, lê os comunicados e acha o dono [concluida]
- refs: AC-905, AC-912, AC-919, AC-921, AC-928, AC-944, AC-952
- depende: T-904, T-910
- motivo_depende: o subcomando dono lê o verificar-plano.sh --donos que a T-910 escreve, e o comunicar lê a frente da sessão pelo registro.sh da T-904
- escreve: pecas/scripts/frentes/dono.sh, pecas/scripts/frentes/comunicados.sh, pecas/scripts/frentes/frentes.test.sh
- possui: -
- le: contrato-frentes
- contexto: D4, D5, D6c e os itens 2 a 5 e 8 de ## Contratos; a casca pecas/scripts/frentes.sh que a T-902 deixou; a frente é o plano com devs 1 e plano.n com 2 ou mais, e com devs 2 ou mais o comunicar escreve sob a subseção ### Frente n da sessão; o id leva a frente em `[a-z0-9-]+`, com nome de feature sem data (AC-928); as três formas gravam `@<sha curto da base>` depois do `:**` (D5, item 2), com a base `git -C <raiz> merge-base HEAD origin/<integracao>` depois de `git fetch origin <integracao>` (a `integracao:` do item 11; sem a ref, sai 1 como a `faixa`), e não o HEAD, que some no rebase
- prova: o registro é o da T-904 (registro.sh, lido e não editado); comunicar grava a entrada com o id de data, hora e frente completa (caso `comunicar-feature-sem-data`, com nome sem data), o sufixo b no mesmo minuto, sob a subseção da frente, mesmo caso e fechado; comunicados mostra o caso uma vez; dono imprime plano, tarefa e frente; registro de plano fechado vale como sem frente gravada; um dev só não é exigido; as três formas (a entrada, `--mesmo` e `--fechado`) gravam `@<sha>` igual ao curto do `git merge-base HEAD origin/<integracao>` (e não ao do HEAD, com commit ainda não enviado) logo depois do `:**`, e a regex do AC-905 segue casando (caso `comunicar-com-commit`); sem a ref `origin/<integracao>`, as três formas saem 1 com `escreva integracao: no convencoes.md` e não gravam nada (caso `comunicar-sem-ref`, D23)
- verifica: grep -q 'comunicar-na-subsecao' pecas/scripts/frentes/frentes.test.sh && grep -q 'comunicar-sem-ref' pecas/scripts/frentes/frentes.test.sh && grep -q 'comunicar-feature-sem-data' pecas/scripts/frentes/frentes.test.sh && grep -q 'comunicar-com-commit' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh
- executor: pleno
- decidir: portabilidade: gravar sob a seção ## Comunicados (e sob a subseção da frente) e o id pelo relógio em sh POSIX, no Linux e no macOS (date, sed e mktemp do BSD)
- frente: 1

### T-913 — O frentes.sh diz o resultado do CI do último commit da frente [concluida]
- refs: AC-908, AC-929, AC-942, AC-951
- depende: T-912
- escreve: pecas/scripts/frentes/ci.sh, pecas/scripts/frentes/frentes.test.sh
- possui: -
- le: contrato-frentes
- contexto: D7 e os itens 4 e 11 de ## Contratos; a linha ci: do convencoes.md no formato do item 11 (a T-923, de outra frente, a escreve no template; aqui o teste usa uma cópia de fixture), o gh run list e a pasta .github/workflows; o molde: os módulos que a T-912 escreveu em pecas/scripts/frentes/; D16 (todas as células: sem a linha `ci:`, lê todos os runs do commit por `gh run list --commit "$(git rev-parse HEAD)" --json status,conclusion`, com `success`, `skipped` e `neutral` como sucesso, vermelho antes de pendente, `sem run` e `sem gh (pulado)` com saída 0, e o `--fechar`); o JSON do `gh` se lê em POSIX sh, sem `jq`, e o `gh` falso do teste responde só a essa chamada com o sha de 40 hexadecimais (e falha com o curto) e simula a falha de login no próprio `gh run list`, saída diferente de 0 com mensagem de login (sem `gh auth status`); o `--fechar` e o `--esperar` leem `git rev-parse HEAD`, depois de `git fetch origin <integracao>`: HEAD fora da `origin/<integracao>` é `ci: não enviado (<sha curto>)` com saída 1, e HEAD enviado sem run espera até 3 ciclos do intervalo e dá `ci: sem run (<sha>)`, saída 0; D22: outra falha do `gh run list`, que não seja de login, dá `ci: sem conferência (<primeira linha do erro>)`, e o `gh` falso também falha sem mensagem de login, com erro de duas linhas
- prova: com gh falso, verde sai 0, vermelho sai 1, pendente sai 0 com `ci: pendente (sem espera)` e projeto sem CI diz sem CI e sai 0; a linha ci: com comando decide antes do gh (0 verde, 3 pendente do comando, outro código vermelho) e ci: - diz sem CI; com um dev só, vermelho sai 1 e a saída é uma linha (caso `ci-vermelho-um-dev`); com duas ou mais frentes, `ci --esperar` consulta a cada `PRUMO_CI_INTERVALO` até o teto da chamada `PRUMO_CI_TETO` (padrão 60 e 540 s, 9 min) e sai 4 com uma linha no teto, e a etapa repete até somar 20 minutos; com uma frente sai 0 de imediato com `ci: pendente (sem espera)` (casos `ci-esperar-teto`, `ci-esperar-verde-cedo` e `ci-esperar-uma-frente`); sem a linha `ci:`, lê todos os runs do commit (casos `ci-todos-os-runs-verde`, `ci-run-falho-vermelho` e `ci-run-pendente`), `ci: sem run (<sha>)` com saída 0 (caso `ci-sem-run`), `ci: sem gh (pulado)` com saída 0 quando há `.github/workflows/` e o `gh` falta, ou o `gh run list` sai com código diferente de 0 e mensagem de login (casos `ci-sem-gh` e `ci-gh-sem-login`) e `sem CI` sem a pasta (caso `ci-sem-workflows-sem-ci`); `ci --fechar` espera como o `--esperar`, também com uma frente, e sai 0 em verde e `sem CI`, 1 em vermelho e 4 no teto (casos `ci-fechar-verde`, `ci-fechar-sem-ci`, `ci-fechar-vermelho`, `ci-fechar-teto` e `ci-fechar-uma-frente-espera`); com o HEAD fora da `origin/<integracao>`, `ci: não enviado (<sha curto>)` e saída 1 (caso `ci-fechar-nao-enviado`); com o HEAD enviado e sem run, espera até 3 ciclos do intervalo e dá `ci: sem run (<sha>)`, saída 0 (casos `ci-fechar-sem-run` e `ci-esperar-sem-run`, este com duas frentes); `ci: sem gh (pulado)` e saída 0 (caso `ci-fechar-sem-gh`); outra falha do `gh run list` dá `ci: sem conferência (<primeira linha do erro>)` e saída 0 no `ci` (caso `ci-gh-erro-sem-conferencia`), conta como pendente no `--esperar` e no `--fechar` e sai 0 com a linha no teto, e não 4 (casos `ci-esperar-gh-erro` e `ci-fechar-gh-erro`), e o `--esperar` de uma frente sai 0 de imediato (caso `ci-esperar-uma-frente-gh-erro`)
- verifica: grep -q 'ci-vermelho' pecas/scripts/frentes/frentes.test.sh && grep -q 'ci-comando-antes-do-gh' pecas/scripts/frentes/frentes.test.sh && grep -q 'ci-vermelho-um-dev' pecas/scripts/frentes/frentes.test.sh && grep -q 'ci-esperar-teto' pecas/scripts/frentes/frentes.test.sh && grep -q 'ci-todos-os-runs' pecas/scripts/frentes/frentes.test.sh && grep -q 'ci-sem-run' pecas/scripts/frentes/frentes.test.sh && grep -q 'ci-sem-gh' pecas/scripts/frentes/frentes.test.sh && grep -q 'ci-fechar-teto' pecas/scripts/frentes/frentes.test.sh && grep -q 'ci-fechar-nao-enviado' pecas/scripts/frentes/frentes.test.sh && grep -q 'ci-fechar-sem-run' pecas/scripts/frentes/frentes.test.sh && grep -q 'ci-fechar-sem-gh' pecas/scripts/frentes/frentes.test.sh && grep -q 'ci-esperar-sem-run' pecas/scripts/frentes/frentes.test.sh && grep -q 'ci-gh-erro-sem-conferencia' pecas/scripts/frentes/frentes.test.sh && grep -q 'ci-esperar-gh-erro' pecas/scripts/frentes/frentes.test.sh && grep -q 'ci-fechar-gh-erro' pecas/scripts/frentes/frentes.test.sh && grep -q 'ci-esperar-uma-frente-gh-erro' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh
- executor: pleno
- decidir: portabilidade: ler o JSON do `gh run list` em sh POSIX, sem `jq`, no Linux e no macOS, e provar a espera do `--esperar` e do `--fechar` (intervalo, teto e os 3 ciclos do sem run) de forma determinística no teste; o commit lido já está fixado em ## Contratos (itens 4 e 11) e no AC-942, o `git rev-parse HEAD` depois do `git fetch`, e não se decide aqui
- frente: 1

### T-914 — O frentes.sh diz se a versão pode sair [concluida]
- refs: AC-910, AC-924, AC-936, AC-942, AC-949, AC-951
- depende: T-913, T-919, T-926
- motivo_depende: o pode-sair chama o faixa.sh que a T-919 escreve e o `prompts --conferir --so-prompts` que a T-926 escreve
- escreve: pecas/scripts/frentes/pode-sair.sh, pecas/scripts/frentes/frentes.test.sh
- possui: -
- le: contrato-frentes
- contexto: D9, D13 e o item 4 de ## Contratos (o pode-sair chama a faixa e o prompts --conferir); o molde: os módulos que a T-912 e a T-913 escreveram em pecas/scripts/frentes/, e o ci.sh que o pode-sair chama
- prova: um plano que diz não, a linha ausente, o título de versão sem tag e o CI vermelho ou pendente fazem pode-sair sair 1 e listar cada plano; todos sim com ## Não lançado e CI verde ou sem CI saem 0; uma faixa com arquivo de outra frente faz sair 1 com a linha `faixa:` (caso `pode-sair-faixa-barra`); plano com devs 2 ou mais, frente 0 concluída e prompt velho faz sair 1 com a linha do conferir (caso `prompt-velho-nao-sai`); plano ignorado pelo git não o faz recusar (caso `pode-sair-plano-ignorado`); `ci: sem gh (pulado)` e `ci: sem run` fazem sair 1 com a linha `ci:`, como o pendente (casos `pode-sair-sem-gh` e `pode-sair-sem-run`, D16); `ci: sem conferência (...)` faz sair 1 com a linha `ci:` (caso `pode-sair-sem-conferencia`, D22); o README velho não o faz recusar, porque confere `--so-prompts` (caso `pode-sair-readme-velho-passa`, D20)
- verifica: grep -q 'pode-sair-ci-vermelho' pecas/scripts/frentes/frentes.test.sh && grep -q 'pode-sair-faixa-barra' pecas/scripts/frentes/frentes.test.sh && grep -q 'prompt-velho-nao-sai' pecas/scripts/frentes/frentes.test.sh && grep -q 'pode-sair-plano-ignorado' pecas/scripts/frentes/frentes.test.sh && grep -q 'pode-sair-sem-gh' pecas/scripts/frentes/frentes.test.sh && grep -q 'pode-sair-sem-run' pecas/scripts/frentes/frentes.test.sh && grep -q 'pode-sair-sem-conferencia' pecas/scripts/frentes/frentes.test.sh && grep -q 'pode-sair-readme-velho-passa' pecas/scripts/frentes/frentes.test.sh && sh pecas/scripts/frentes/frentes.test.sh
- executor: mecanico
- frente: 1

### T-915 — A trava-escrita vê o interpretador com código na linha, a saída dele e o bash -c [concluida]
- refs: AC-909, AC-912, AC-915, AC-932
- depende: T-900
- escreve: pecas/claude/hooks/trava-escrita.py, pecas/claude/hooks/trava-escrita.test.py
- possui: -
- le: contrato-frentes
- contexto: D8 e o item 10 de ## Contratos; pecas/claude/hooks/trava-escrita.py:122-145 (a função escrita e o if autoria de :137) e os casos passa de pecas/claude/hooks/trava-escrita.test.py:73-82, que seguem passando sem mudar: :76 (`npm run build > build.log 2>&1`) e :79 (`npm test | tee teste.log`, tee de saída de programa, que a regra do tee não pega); o achador fica dentro do trava-escrita.py, porque a trava-frente só lê Bash para as brechas do subagente (AC-924 e AC-931), que não são escrita de arquivo; o cd com `$` que não se resolve não barra (AC-932, `pecas/claude/hooks/trava-escrita.py:128-129`); os casos novos passa (pip freeze, git show, jq e cd com variável) já passam hoje e guardam a regressão
- prova: python3 -c, node -e, perl -e e ruby -e que abrem arquivo do projeto para escrita, a saída deles redirecionada para arquivo do projeto, e bash -c, sh -c e eval com um desses dentro, são barrados; um caso de barra e um mutante por regra nova reprovam; nenhum caso que passa hoje muda de resultado, passam também pip freeze > requirements.txt, git show HEAD:f > f, jq . a.json > f e cd $VAR && make > out, e o git diff do teste contra a desenv só soma linhas (AC-915), e um `cd $VAR_VAZIA` seguido de heredoc e de `python3 -c` passa (casos `cd-var-vazia-heredoc-passa` e `cd-var-vazia-python-passa`, AC-932)
- verifica: grep -q 'ruby -e' pecas/claude/hooks/trava-escrita.test.py && python3 pecas/claude/hooks/trava-escrita.test.py && grep -q 'cd-var-vazia' pecas/claude/hooks/trava-escrita.test.py && b=$(git merge-base HEAD origin/desenv) && test "$(git diff -U0 "$b" -- pecas/claude/hooks/trava-escrita.test.py | grep -c '^-[^-]')" = 0 && test "$(git diff -U0 "$b" -- pecas/claude/hooks/trava-escrita.test.py | grep -c '^+[^+]')" -ge 1
- executor: pleno
- decidir: pergunta: achar o arquivo aberto para escrita no código da linha por expressão regular sobre o texto | pelo ast no python3 -c e por expressão regular nas outras linguagens
- frente: 1

### T-916 — A trava-frente barra a escrita em arquivo de outra frente e a gravação da frente por subagente [concluida]
- refs: AC-904, AC-906, AC-912, AC-916, AC-922, AC-924, AC-930, AC-931
- depende: T-912
- motivo_depende: a regra chama o frentes.sh dono que a T-912 escreve
- escreve: pecas/claude/hooks/prumo_frente/regra.py, pecas/claude/hooks/prumo_frente/trava-frente.test.py
- possui: -
- le: contrato-frentes
- contexto: D4, D6a, D8 e D13 e os itens 3, 4, 5, 7, 8 e 9 de ## Contratos (o Bash do subagente, AC-924 e AC-931, e a saída 0 ou 2, AC-930); o molde: pecas/claude/hooks/trava-pleno.py (entrada, motivo no stderr, saída 2) e o lançador pecas/claude/hooks/trava-frente.py da T-902; o parser de apply_patch tem molde em pecas/claude/hooks/safety-net.sh:626; todo git roda com git -C raiz
- prova: as sete ferramentas (Edit, Write, MultiEdit, NotebookEdit, edit, write e apply_patch com Add, Update, Delete e Move) são barradas com a mensagem exata e o caso aberto citado, com e sem agent_type; compartilhado, sem dono e Bash passam; sem frente gravada e com duas frentes abertas barra o que tem dono; registro de plano fechado passa; com um dev só não barra nada; frentes.sh frente com plano vindo de subagente é barrado e vindo da sessão passa, e a leitura sem argumento passa no subagente (caso `frente-leitura-por-subagente-passa`), e comunicar de subagente passa; o registro pelo caminho de `prumo-frente` ou pelo `registro.sh` é barrado por subagente, e `--no-verify`, `-c core.hooksPath=`, `commit-tree` e `update-ref` também, com duas ou mais frentes (uma frente passa); os casos `subagente-qnm-barra` (`git commit -qnm`, com `-n` em flag curta junta), `subagente-hookspath-sem-caixa-barra` (chave `core.hooksPath` sem caixa), `subagente-git-config-env-barra` (`GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_*` e `GIT_CONFIG_VALUE_*`) e `subagente-git-config-hookspath-barra` (`git config ... hookspath`) barram o subagente com saída 2, com duas ou mais frentes (melhor esforço, AC-924); isso só no Claude Code (Fora de escopo para o OpenCode); a trava sai só 0 ou 2, e plano inválido não barra Edit, Write nem Bash; trava que falha barra; o lançador, com o regra.py no lugar, barra um caso conhecido; a execução do assumir e do assumir.sh por subagente sai 2, e o `grep` que só cita o texto (`frentes.sh assumir`, `frentes.sh frente` ou `registro.sh`) passa (caso `grep-do-texto-passa`); o registro de ex-dono vale como sem frente gravada (caso `ex-dono-barra`)
- verifica: grep -q 'frente-por-subagente-barra' pecas/claude/hooks/prumo_frente/trava-frente.test.py && grep -q 'assumir-por-subagente-barra' pecas/claude/hooks/prumo_frente/trava-frente.test.py && grep -q 'registro-por-subagente-barra' pecas/claude/hooks/prumo_frente/trava-frente.test.py && grep -q 'subagente-no-verify-barra' pecas/claude/hooks/prumo_frente/trava-frente.test.py && grep -q 'subagente-qnm-barra' pecas/claude/hooks/prumo_frente/trava-frente.test.py && grep -q 'subagente-hookspath-sem-caixa-barra' pecas/claude/hooks/prumo_frente/trava-frente.test.py && grep -q 'subagente-git-config-env-barra' pecas/claude/hooks/prumo_frente/trava-frente.test.py && grep -q 'subagente-git-config-hookspath-barra' pecas/claude/hooks/prumo_frente/trava-frente.test.py && grep -q 'saida-so-0-ou-2' pecas/claude/hooks/prumo_frente/trava-frente.test.py && grep -q 'grep-do-texto-passa' pecas/claude/hooks/prumo_frente/trava-frente.test.py && grep -q 'frente-leitura-por-subagente-passa' pecas/claude/hooks/prumo_frente/trava-frente.test.py && grep -q 'ex-dono-barra' pecas/claude/hooks/prumo_frente/trava-frente.test.py && python3 pecas/claude/hooks/prumo_frente/trava-frente.test.py
- executor: pleno
- decidir: pergunta: chamar o frentes.sh dono por subprocesso a cada escrita | ler os planos abertos no próprio hook, em Python
- frente: 1

### T-917 — O plugin do OpenCode chama a trava-frente [concluida]
- refs: AC-906
- depende: T-902
- motivo_depende: o lançador que o plugin chama é a casca que a T-902 instala e registra
- escreve: pecas/opencode/plugins/safety-net.js, pecas/opencode/plugins/safety-net.test.mjs
- possui: -
- le: contrato-frentes
- contexto: D6a e os itens 7, 8 e 9 de ## Contratos; o molde: a ponte do task até o trava-pleno em pecas/opencode/plugins/safety-net.js:62-100, a tabela de ferramentas de arquivo em :39 e a do pecas/opencode/plugins/safety-net.test.mjs; só edit, write e apply_patch seguem para a trava-frente, que recebe o tool_input cru
- prova: edit, write e apply_patch passam também pelo trava-frente.py instalado, com filePath e patchText; bash não passa por ele, e `git commit --no-verify` com duas frentes abertas passa também (caso `opencode-no-verify-passa`: a barreira do subagente é só do Claude Code); a saída 2 vira o erro com a mensagem dela; trava ausente ou que falha barra, como as outras
- verifica: grep -q 'trava-frente' pecas/opencode/plugins/safety-net.test.mjs && grep -q 'opencode-no-verify-passa' pecas/opencode/plugins/safety-net.test.mjs && node pecas/opencode/plugins/safety-net.test.mjs
- executor: mecanico
- frente: 1

### T-918 — O teste de cenário e a instalação: dois worktrees, dois planos abertos e o miolo no projeto [concluida]
- refs: AC-912, AC-913, AC-917, AC-918, AC-925, AC-950
- depende: T-903, T-909, T-911, T-914, T-916, T-919
- motivo_depende: o cenário roda o validador com o formato dos comunicados, o frentes.sh inteiro, o commit pelo pre-commit com o frente-commit e a trava-frente de verdade
- escreve: tests/frentes-cenario.test.sh, tests/instalacao.test.sh
- possui: -
- le: contrato-frentes
- contexto: D6a, D11 e a seção ## Contratos; o molde de harness: pecas/scripts/verificar.test.sh:25-40; a parte commit-barrado usa o pre-commit e o frente-commit do kit num core.hooksPath de teste e escreve o arquivo da frente 2 por onze jeitos (cp, mv, dd of=, awk, bloco com redireção, python3 script.py, python3 com heredoc, tee, bash -c, sh -c e eval); a parte commit-so-apaga, um commit que só apaga arquivo da frente 2 (AC-925); a parte um-plano-duas-frentes-rebase usa um plano com devs 2 e o rebase de uma frente sobre a outra; tests/instalacao.test.sh:92-98 é a lista das instâncias, que ganha trava-frente.py, prumo_frente/regra.py e __init__.py, frentes.sh, frentes/indice.sh, frentes/trailer.sh, frentes/readme.sh, hooks/frente-commit e hooks/frente-trailer
- prova: a frente A é barrada ao editar arquivo da B, o commit por Bash também, grava o comunicado e a B o lê; id repetido reprova; o CHANGELOG compartilhado passa; o pode-sair recusa enquanto um diz não; duas frentes de um plano só escrevem cada uma na sua subseção e o rebase passa; um commit que só apaga arquivo de outra frente sai 1 (caso `commit-so-apaga`); o projeto de um dev só sai igual ao de hoje; e o projeto instalado num diretório temporário tem o miolo da trava-frente; o projeto instalado recebe prompts.sh e assumir.sh e roda frentes.sh prompts num plano de dois devs; o projeto instalado recebe o frente-trailer e o trailer.sh, e o commit com `T-NNN` num plano de dois devs sai com `Plano:` e `Frente:` e o de outra frente é recusado (caso `instalado-grava-rodape`)
- verifica: grep -q 'commit-barrado' tests/frentes-cenario.test.sh && grep -q 'commit-so-apaga' tests/frentes-cenario.test.sh && grep -q 'prumo_frente/regra.py' tests/instalacao.test.sh && grep -q 'prompts.sh' tests/instalacao.test.sh && grep -q 'assumir.sh' tests/instalacao.test.sh && grep -q 'frente-trailer' tests/instalacao.test.sh && grep -q 'instalado-grava-rodape' tests/instalacao.test.sh && sh tests/frentes-cenario.test.sh && sh tests/instalacao.test.sh
- executor: pleno
- decidir: pergunta: montar o cenário sobre um clone do kit com as peças copiadas pelo instalador | montar à mão só os arquivos que os scripts leem
- frente: 1

### T-919 — O frentes.sh confere o índice do commit e a faixa não enviada contra a frente da sessão [concluida]
- refs: AC-904, AC-912, AC-918, AC-924, AC-926

- depende: T-912
- motivo_depende: o indice usa o registro da frente e a leitura de --donos que a T-912 já provou
- escreve: pecas/scripts/frentes/indice.sh, pecas/scripts/frentes/faixa.sh, pecas/scripts/frentes/indice.test.sh
- possui: -
- le: contrato-frentes
- contexto: D6a, D13 e os itens 3, 4, 5, 7, 8 e 11 de ## Contratos (o `faixa.sh` é módulo novo, com a regra do indice; o squash usa `git rev-parse --git-path SQUASH_MSG`); o molde: os módulos que a T-912 escreveu em pecas/scripts/frentes/ e o STAGED de pecas/hooks/pre-commit:99, que filtra ACMR e aqui precisa de ACMRD com --no-renames; um só --donos por commit, e todo git com git -C raiz
- prova: arquivo de outra frente no índice sai 1 com a mensagem exata, uma por arquivo, e o caso aberto citado; compartilhado, sem dono e arquivo do próprio plano passam; sem frente gravada e com duas frentes em execução barra o que tem dono; um dev só, merge, rebase, cherry-pick e registro de plano fechado saem 0 sem nada na tela; rodado de uma subpasta confere igual; `faixa` sai 1 por arquivo de outra frente e sai 0 em silêncio com um dev só (casos `faixa-barra` e `faixa-um-dev-passa`); `merge --squash` com arquivo de outra frente sai 1 com a mensagem de integrar com `git merge` (caso `indice-squash-barra`), e sem arquivo de outra frente passa (caso `indice-squash-passa`); a `faixa` faz `git fetch` e confere `HEAD --not origin/<integracao>`, com a branch da linha `integracao:` (ou `desenv`, sem a linha), nunca `@{u}` nem a branch local (casos `faixa-integracao-linha` e `faixa-integracao-padrao`); branch sem upstream com a `desenv` local atrasada não pega commit já integrado (caso `faixa-desenv-atrasada`); ref que não existe depois do fetch sai 1 com `escreva integracao: no convencoes.md` (caso `faixa-sem-ref`); commit com `--no-verify` que traz arquivo da frente 2 passa no commit, e a `faixa` sai 1 (caso `faixa-no-verify-pega`); a frente da sessão se lê por `frentes.sh frente` (item 3), e o registro de ex-dono vale como sem frente gravada no `indice` e na `faixa` (caso `indice-ex-dono-barra`)
- verifica: grep -q 'indice-cita-o-caso-aberto' pecas/scripts/frentes/indice.test.sh && grep -q 'indice-squash-barra' pecas/scripts/frentes/indice.test.sh && grep -q 'faixa-barra' pecas/scripts/frentes/indice.test.sh && grep -q 'faixa-integracao' pecas/scripts/frentes/indice.test.sh && grep -q 'faixa-desenv-atrasada' pecas/scripts/frentes/indice.test.sh && grep -q 'faixa-sem-ref' pecas/scripts/frentes/indice.test.sh && grep -q 'faixa-no-verify-pega' pecas/scripts/frentes/indice.test.sh && grep -q 'indice-ex-dono-barra' pecas/scripts/frentes/indice.test.sh && sh pecas/scripts/frentes/indice.test.sh
- executor: pleno
- decidir: portabilidade: ler o índice com renomeação como apagar e criar, o registro por worktree e as marcas de merge, rebase e cherry-pick em sh POSIX, no Linux e no macOS (git diff, mktemp e sed do BSD)
- frente: 1

### T-920 — A etapa devolve OUTRA FRENTE, grava pelo comunicar, lê o que chegou e confere o CI [concluida]
- refs: AC-907, AC-908, AC-924, AC-929, AC-942, AC-943

- depende: T-900
- escreve: manutencao/agentes/etapa.md, pecas/claude/agents/etapa.md, pecas/opencode/agents/etapa.md, tests/etapa.test.py
- possui: -
- le: contrato-frentes
- contexto: D6b, D6c, D7, D13 e os itens 2, 4 e 6 de ## Contratos; manutencao/agentes/etapa.md:39 (a regra 13) e o formato de Retorno do mesmo arquivo; a geração é python3 manutencao/gerar-agentes.py; o destino do comunicar é a frente completa do item 2; D16 e D17: o `OUTRA FRENTE:` lista todo achado que toca arquivo (o dono vem do `frentes.sh dono`), contrato ou regra de outra frente, bloqueie ou não, e a linha `ci:` que o `frentes.sh ci` imprime entra no PROVA da etapa, inclusive `sem gh (pulado)`, `sem run` e `sem conferência (<erro>)`
- prova: a fonte e as duas gerações trazem o campo OUTRA FRENTE: entre SUBIDAS: e RESTA:, o comunicar no commit da tarefa, o comunicados e o ci no começo da etapa, e o ci no começo da etapa, com o vermelho virando primeiro uma tarefa de correção entregue a um executor, e o push que a leva passando com o portão local verde, mesmo com o CI anterior vermelho, em qualquer projeto (caso `ci-vermelho-correcao-passa` em tests/etapa.test.py); com duas ou mais frentes, pendente espera por `frentes.sh ci --esperar`, que sai 4 no teto de 9 minutos, e a etapa repete a chamada até somar 20 minutos e só então sai bloqueada com `CI pendente`; com uma frente, pendente sai 0 com `ci: pendente (sem espera)` e confere de novo no começo da etapa seguinte; a faixa (`frentes.sh faixa`) antes de cada push (AC-924); a regra 13 segue proibindo chamar outra etapa; o retorno tem até 15 linhas; o `OUTRA FRENTE:` lista todo achado que toca arquivo, contrato ou regra de outra frente, bloqueie ou não, e não só o que bloqueia (caso `outra-frente-todo-achado`, com mutante que volta ao "só o que bloqueia"); a linha `ci:` vai no PROVA (caso `ci-no-prova`)
- verifica: python3 manutencao/gerar-agentes.py && python3 manutencao/gerar-agentes.py --verificar && python3 tests/etapa.test.py && python3 tests/etapa.test.py | grep -q 'OUTRA FRENTE no retorno' && grep -q 'frentes.sh faixa' manutencao/agentes/etapa.md && grep -q 'CI pendente' manutencao/agentes/etapa.md && grep -q 'ci-vermelho-correcao-passa' tests/etapa.test.py && grep -q 'outra-frente-todo-achado' tests/etapa.test.py && grep -q 'ci-no-prova' tests/etapa.test.py && python3 tests/agentes.test.py
- executor: mecanico
- frente: 2

### T-921 — A skill: o arquivo vivo, o registro da frente, os comunicados endereçados, os ids e o depois [concluida]
- refs: AC-914, AC-920, AC-922, AC-940, AC-943, AC-944, AC-953
- depende: T-900
- escreve: pecas/spec/SKILL.md, tests/skill-spec.test.py
- possui: -
- le: contrato-frentes
- contexto: D2, D4, D5 e D12 e os itens 1 a 5 de ## Contratos; pecas/spec/SKILL.md:53 e :124 (E8), :80 e :126 (a frente do dev), :130 (os comunicados) e :221; D14, D15 e os itens 13 e 14; pecas/spec/SKILL.md:80, :106 e :126 passam a usar assumir, e o :128 (o git da frente, hoje `frente/<nome>`) passa ao branch `frente/<id>`; D17 e D5: a :130 troca "o que bloqueia ou muda contrato" por todo achado que toca arquivo (o dono vem do `frentes.sh dono`), contrato ou regra de outra frente, bloqueie ou não, e diz que o comunicado leva `@<sha>` e que todo `arquivo:linha` vale nesse commit (`git show <sha>:<arquivo>`); D19 a D21 e os itens 15 e 16: a pasta do plano com o README e o `frente-<n>/prompt.md` (a skill deixa de citar `prompts/<plano>`), a linha do id, o README e o rodapé `Plano:` e `Frente:` que o hook do commit-msg grava e o agente nunca digita
- prova: a skill diz o arquivo vivo como o plano em execução nos dois lugares, manda gravar a frente com frentes.sh frente (a sessão do dev, nunca o subagente; no OpenCode o limite), troca "para a outra frente" pelos comunicados endereçados com comunicar, mesmo caso e fechado e a subseção por frente, fixa a regra dos ids (verificar-plano.sh --ids no TASKS) e diz o depois: do bloco plano; os casos novos do tests/skill-spec.test.py passam; e o ciclo dos prompts do AC-940: a frente 0 gera, confere com leitor em contexto novo, commita e envia; o dev diz a frente e a sessão roda assumir; plano mudado pede gerar e conferir de novo; a linha Prompts conferidos leva o hash do `prompts --hash`; e o branch da frente é `frente/<id>`; a skill manda comunicar todo achado que toca arquivo, contrato ou regra de outra frente, bloqueie ou não, e não traz mais o critério antigo (caso `comunica-bloqueie-ou-nao`); diz que o comunicado leva o commit, com `git show <sha>:<arquivo>` e a seção pelo nome (caso `comunicado-leva-o-commit`); diz a pasta do plano (`README.md` e `frente-<n>/prompt.md`), a linha do id, o README e o `git log --grep '^Frente: <id>$'` (caso `pasta-do-plano-na-skill`), e que o rodapé `Plano:` e `Frente:` o hook grava e o agente nunca digita (caso `rodape-do-hook-na-skill`)
- verifica: grep -q 'frentes.sh frente' pecas/spec/SKILL.md && grep -qF 'depois: <plano>' pecas/spec/SKILL.md && grep -q 'sessão do dev' pecas/spec/SKILL.md && grep -q 'frentes.sh assumir' pecas/spec/SKILL.md && grep -q 'frentes.sh prompts' pecas/spec/SKILL.md && grep -qF 'frente/<id>' pecas/spec/SKILL.md && ! grep -q 'bloqueia ou muda contrato' pecas/spec/SKILL.md && grep -qF 'git show <sha>:<arquivo>' pecas/spec/SKILL.md && grep -q 'comunica-bloqueie-ou-nao' tests/skill-spec.test.py && grep -q 'comunicado-leva-o-commit' tests/skill-spec.test.py && grep -qF 'frente-<n>/prompt.md' pecas/spec/SKILL.md && grep -qF 'git log --grep' pecas/spec/SKILL.md && grep -q 'o hook grava' pecas/spec/SKILL.md && grep -q 'pasta-do-plano-na-skill' tests/skill-spec.test.py && grep -q 'rodape-do-hook-na-skill' tests/skill-spec.test.py && python3 tests/skill-spec.test.py
- executor: mecanico
- frente: 2

### T-922 — A skill: o condutor no lugar da etapa, o CI e o pode sair em "Conduzir a fase" [concluida]
- refs: AC-908, AC-910, AC-911, AC-914, AC-924, AC-929, AC-942, AC-951
- depende: T-921, T-901
- motivo_depende: a skill escreve a saída que a T-901 mediu para o runtime que não aninha, que fica na ## Execução deste plano
- escreve: pecas/spec/SKILL.md, tests/skill-spec.test.py
- possui: -
- le: contrato-frentes
- contexto: D7, D9, D10, D13 e o item 12 de ## Contratos, a ## Execução deste plano (as linhas Medida da cadeia que a T-901 escreveu) e o condutor que a T-902 escreveu; pecas/spec/SKILL.md:144-152 (o laço, o item da sessão pesada em :149 e o do OpenCode em :148) e tests/skill-spec.test.py:174, o caso condutor_e_subagente_etapa, que prova o que o D10 troca e passa a provar o condutor; D16 (o fechamento da fase e a linha `ci:` na `## Execução`)
- prova: a skill chama o condutor no lugar do subagente etapa (SKILL.md:149), manda rodar o ci no começo da etapa, com o CI vermelho virando tarefa de correção (o push que a leva passa com o portão local verde), o pode-sair no lançamento, e escreve a saída que a T-901 mediu para o runtime que não aninha; manda rodar `frentes.sh faixa` antes de cada push (AC-924) e roda `frentes.sh ci --esperar` só com duas ou mais frentes, repetindo a chamada de 9 minutos até somar 20, sem `gh run watch` (AC-929); em "Conduzir a fase", manda rodar `frentes.sh ci --fechar` no fechamento, repetindo a chamada de 9 minutos até somar 20, também com uma frente: verde ou `sem CI` fecha e a linha `ci:` vai à `## Execução`, vermelho é portão vermelho (uma correção entregue a um executor e, vermelho de novo, STATUS bloqueado), pendente no teto é STATUS bloqueado `CI pendente`, `ci: não enviado (<sha curto>)` faz a condução enviar como a SKILL.md:128 manda e repetir, e sem permissão de push é STATUS bloqueado; `ci: sem run` e `ci: sem gh (pulado)` vão tal qual à `## Execução`; e subcomando que sai com o uso fica registrado como `ci: sem conferência (ci.sh ausente)` (casos `fechar-confere-o-ci` e `ci-no-prova`); `ci: sem conferência (<erro>)` (D22) vai tal qual à `## Execução` e, no `--fechar`, conta como pendente: tenta de novo e, no teto, é STATUS bloqueado `CI pendente` (caso `ci-sem-conferencia-na-skill`); o AC-929 fica como está (a etapa com uma frente não espera)
- verifica: grep -q 'subagent_type: condutor' pecas/spec/SKILL.md && grep -q 'frentes.sh ci' pecas/spec/SKILL.md && grep -q 'frentes.sh faixa' pecas/spec/SKILL.md && grep -q 'tarefa de correção' pecas/spec/SKILL.md && grep -q 'frentes.sh ci --fechar' pecas/spec/SKILL.md && grep -q 'fechar-confere-o-ci' tests/skill-spec.test.py && grep -q 'ci-no-prova' tests/skill-spec.test.py && grep -q 'ci-sem-conferencia-na-skill' tests/skill-spec.test.py && python3 tests/skill-spec.test.py && python3 manutencao/gerar-agentes.py --verificar
- executor: pleno
- decidir: pergunta: no runtime em que a medida mostrar que a cadeia não roda, o condutor é o laço de execuções pelo Bash (opencode run) | a sessão principal conduz sem condutor, com o aviso de contexto
- frente: 2

### T-923 — O roteamento para N frentes e o convencoes com o título pendente e a linha ci [concluida]
- refs: AC-910, AC-914, AC-940, AC-943
- depende: T-900, T-901
- motivo_depende: o roteamento põe o condutor no degrau pleno, pelo que a T-901 mediu
- escreve: pecas/spec/templates/roteamento.md, pecas/spec/templates/convencoes.md
- possui: -
- le: contrato-frentes
- contexto: D5, D7, D9 e D10 e o item 11 de ## Contratos; pecas/spec/templates/roteamento.md:145-149 (frentes entre devs, worktree e comunicados) e a tabela de degraus do mesmo arquivo; pecas/spec/templates/convencoes.md:170-205 (Commit e release); D17: o :149 do roteamento troca "o que bloqueia ou muda contrato" por todo achado que toca arquivo (o dono vem do `frentes.sh dono`), contrato ou regra de outra frente, bloqueie ou não
- prova: o roteamento fala de N frentes e dos comunicados endereçados, e põe o condutor no degrau pleno; o convencoes define o título pendente ## Não lançado, diz que o título da versão só nasce no lançamento e traz, na seção Commit e release, as linhas ci: e integracao: no formato do item 11; o roteamento tem a regra de uma linha: o dev disse a frente, rode frentes.sh assumir; o roteamento manda comunicar o achado que toca arquivo, contrato ou regra de outra frente, bloqueie ou não, e não traz mais "bloqueia ou muda contrato"
- verifica: grep -q 'Não lançado' pecas/spec/templates/convencoes.md && grep -q '^ci: ' pecas/spec/templates/convencoes.md && grep -q '^integracao: ' pecas/spec/templates/convencoes.md && grep -q 'frentes.sh' pecas/spec/templates/roteamento.md && sh pecas/scripts/verificar.test.sh && grep -q 'frentes.sh assumir' pecas/spec/templates/roteamento.md && grep -q 'bloqueie ou não' pecas/spec/templates/roteamento.md && ! grep -q 'bloqueia ou muda contrato' pecas/spec/templates/roteamento.md
- executor: mecanico
- frente: 2

### T-924 — A documentação, o README e o CHANGELOG [concluida]
- refs: AC-914, AC-940, AC-943, AC-953
- depende: T-922, T-923
- motivo_depende: a documentação descreve o que a skill, o condutor e o roteamento passaram a dizer, e entra depois da última mudança de texto
- escreve: docs/DOCUMENTACAO.md, README.md, CHANGELOG.md, ATUALIZAR.md
- possui: -
- le: contrato-frentes
- contexto: D1 a D15 e a seção ## Contratos; docs/DOCUMENTACAO.md:458 (Frentes: uma feature, um ou mais devs), docs/DOCUMENTACAO.md:483 (a recusa do mesmo nome em duas frentes, que saiu na T-907), ATUALIZAR.md:283 (a nota de porte que diz o mesmo), as linhas de docs/DOCUMENTACAO.md:167 e :709 que falam do pre-commit e a seção "Times em paralelo, sem pisar no pé" do README.md; o CHANGELOG.md:7 (## Não lançado), onde a entrada nasce; D17: o docs/DOCUMENTACAO.md:512 (os comunicados) diz "o que bloqueia ou muda contrato" e passa a dizer todo achado que toca arquivo, contrato ou regra de outra frente, bloqueie ou não; D19 a D23 e os itens 15 e 16: a pasta do plano, a linha do id, o README, o rodapé do commit e o `frente-trailer`, o `sem conferência` do CI e a recusa do `comunicar` sem a ref
- prova: a DOCUMENTACAO tem a seção de várias frentes e planos, com o frentes.sh, os comunicados, o commit que recusa arquivo de outra frente, o depois: e o pode-sair, e a faixa não enviada (sem pre-push, que o kit não instala); o README ganha uma linha em linguagem simples; o CHANGELOG tem a entrada "Frentes sem brecha" sob ## Não lançado, sem título de versão novo; a DOCUMENTACAO diz os ids, o caminho dos prompts, prompts, prompt, assumir e as recusas, e deixa de dizer que o mesmo nome em duas frentes é recusado (um dev pode ter várias), e o ATUALIZAR.md:283 também deixa de dizer; a DOCUMENTACAO não traz mais "bloqueia ou muda contrato" (AC-943); e diz a pasta do plano (`README.md` e `frente-<n>/prompt.md`, sem `prompts/<plano>`), a linha do id, o README, o rodapé `Plano:` e `Frente:` do hook, o `git log --grep`, o `sem conferência` do CI e a recusa do `comunicar` sem a ref (AC-953)
- verifica: grep -q 'Frentes sem brecha' CHANGELOG.md && grep -q 'frentes.sh' docs/DOCUMENTACAO.md && grep -q 'frente-commit' docs/DOCUMENTACAO.md && grep -q 'frentes.sh assumir' docs/DOCUMENTACAO.md && ! grep -qF 'frente repetida e o mesmo nome em duas frentes' docs/DOCUMENTACAO.md && ! grep -qF 'campo repetido e o mesmo nome em duas frentes' ATUALIZAR.md && ! grep -q 'bloqueia ou muda contrato' docs/DOCUMENTACAO.md && grep -qF 'frente-<n>/prompt.md' docs/DOCUMENTACAO.md && grep -qF 'git log --grep' docs/DOCUMENTACAO.md && grep -q 'frente-trailer' docs/DOCUMENTACAO.md && grep -q 'sem conferência' docs/DOCUMENTACAO.md && ! grep -q 'prompts/<plano>' docs/DOCUMENTACAO.md && python3 tests/atualizar-ajustes.test.py && python3 manutencao/verificar-links.py && test -z "$(for c in $(grep -ohE '(pecas|manutencao|tests|instalador)/[A-Za-z0-9_./-]+\.(sh|py|md|json|yml|mjs)' docs/DOCUMENTACAO.md README.md CHANGELOG.md ATUALIZAR.md | sort -u); do [ -e "$c" ] || echo "$c"; done)"
- executor: mecanico
- frente: 2

### T-925 — A trava de genérico tira do vizinho o worktree do próprio repositório [concluida]
- refs: AC-934
- depende: T-900
- motivo_depende: a T-900 é a fundação da frente 0 e congela o contrato de planos abertos; a trava de genérico não lê arquivo dela, a espera é só de ordem
- escreve: manutencao/verificar-generico.sh, tests/verificar-generico.test.sh
- possui: -
- le: -
- contexto: E13 deste plano. O pre-commit barra o checkout principal num worktree porque `manutencao/verificar-generico.sh:42` (`raiz`), `:123` (`kit`) e `:127` (`os.path.realpath(p) == kit`) excluem só o toplevel; `prumo.vizinhos` é lido em `:117`, o laço de pastas está em `:125-129` e a acusação sai em `:158`. A regra: na lista de vizinhos sai também toda pasta que `git worktree list --porcelain` dá como worktree do mesmo repositório, comparada por realpath. O molde do teste é o bloco `# --- vizinhos` de tests/verificar-generico.test.sh:185-215. Casos novos, nesse bloco: `vizinhos: worktree do mesmo repositório passa` e `vizinhos: pasta que não é worktree continua barrada` (a pasta vizinha é outro repositório git, que não é worktree do kit). Na trava só se soma: nenhum caso de hoje muda.
- prova: `sh tests/verificar-generico.test.sh` sai 0 com `0 falha(s)`; os dois casos novos existem; a mutação do AC-934 (item 3) faz o caso `vizinhos: pasta que não é worktree continua barrada` falhar, e a tarefa a reverte antes de fechar
- verifica: `grep -c 'vizinhos: worktree do mesmo repositório passa\|vizinhos: pasta que não é worktree continua barrada' tests/verificar-generico.test.sh` dá 2 && `sh tests/verificar-generico.test.sh` sai 0 && `sh pecas/scripts/verificar-plano.sh docs/plans/051226-2-frentes-sem-brecha.md` sai 0
- executor: mecanico
- frente: 0

### T-926 — O README da pasta do plano, gerado junto dos prompts [concluida]
- refs: AC-946, AC-947, AC-948
- depende: T-904
- motivo_depende: o readme.sh é chamado pelo prompts.sh que a T-904 escreve, e esta tarefa acrescenta a ele a chamada, a conferência do README e o --so-prompts
- escreve: pecas/scripts/frentes/readme.sh, pecas/scripts/frentes/readme.test.sh, pecas/scripts/frentes/prompts.sh, pecas/scripts/frentes/prompts.test.sh
- possui: -
- le: contrato-frentes
- contexto: D19, D20 e os itens 5, 13 e 15 de ## Contratos; o README sai só do `verificar-plano.sh --dados` (devs, compartilhados, `dev <n>`, tarefas com frente, depende e escreve); o prompts.sh da T-904 chama o readme.sh depois de gravar os prompts, e o `prompts --conferir` confere o README junto, com `--so-prompts` para não conferi-lo; o `prompts --hash` cobre só os prompts; o molde de harness é o prompts.test.sh que a T-904 escreveu
- prova: o README sai igual nas duas rodadas e muda só no `quem pegou` quando o `dev_<n>` muda (casos `readme-gera-igual` e `readme-so-quem-pegou-muda`); começa pela linha do id do plano, com o link que resolve (casos `linha-do-id-readme` e `linha-do-id-link-readme`); traz a tabela das frentes de 0 a `devs` com os links (caso `readme-tabela`), o diagrama Mermaid com um subgrafo por frente, cada tarefa uma vez e uma seta por dependência (caso `readme-mermaid`), "qual arquivo é de quem" agrupado por pasta, com frente e tarefa e os compartilhados marcados (caso `readme-arquivos`) e o `git log --grep '^Frente: <id>$'` de cada frente (caso `readme-git-log`); com `devs: 1` não grava nada (caso `readme-um-dev-nada`); o `prompts --conferir` acusa `README falta|velho` e a linha do id editada (casos `conferir-readme-falta`, `conferir-readme-velho` e `linha-do-id-readme-editada-velha`), `--so-prompts` não olha o README (caso `conferir-so-prompts`) e o `prompts --hash` não muda com o `dev_<n>` (caso `hash-nao-muda-com-dev`)
- verifica: test -z "$(for c in readme-gera-igual readme-so-quem-pegou-muda linha-do-id-readme linha-do-id-link-readme readme-tabela readme-mermaid readme-arquivos readme-git-log readme-um-dev-nada; do grep -qF -- $c pecas/scripts/frentes/readme.test.sh || echo $c; done)" && test -z "$(for c in conferir-readme-falta conferir-readme-velho linha-do-id-readme-editada-velha conferir-so-prompts hash-nao-muda-com-dev; do grep -qF -- $c pecas/scripts/frentes/prompts.test.sh || echo $c; done)" && sh pecas/scripts/frentes/readme.test.sh && sh pecas/scripts/frentes/prompts.test.sh
- executor: pleno
- decidir: portabilidade: montar a tabela, o diagrama Mermaid e o agrupamento por pasta em sh e awk POSIX, com o mesmo byte no Linux e no macOS (sort, awk e sed do BSD) e com nome de dev que tenha `|` ou aspas
- frente: 0

### T-927 — O kit aposenta o arquivo que já entregou, e a atualização o apaga se está como o kit o entregou [concluida]
- refs: AC-954
- depende: T-907
- motivo_depende: o vermelho nasceu do renome que a T-907 fez da fixture reprova-dev-nome-repetido.md para passa-dev-em-duas-frentes.md: o `tests/atualizar.test.py` atualiza um projeto na tag anterior, o arquivo antigo vira sobra e a versão não é gravada
- escreve: maquina.json, atualizar.py, instalador/nucleo/aposentadas.py, instalador/borda/projeto.py, instalador/borda/diagnostico.py, instalador/nucleo/estado.py, instalador/tela/relatorio.py, instalador/problemas.py, PROBLEMAS.md, tests/atualizar.test.py
- possui: -
- le: -
- contexto: a lista `aposentadas` do `maquina.json` (destino, entregues e motivo), lida por `instalador/nucleo/aposentadas.py` (declaradas e estado_de, só sobre dado) e aplicada em `instalador/borda/diagnostico.py` (aposentadas_no_projeto, antes do laço das pastas, que antes a tratava como sobra); a lista mora no `maquina.json` porque é o manifesto que o `atualizar.py` já lê (peças, sinais, opcionais, pastas) e que o pacote do npm leva, e porque o hash declarado vale no clone e no pacote sem depender do `historico/` (que só tem os caminhos de hoje); o estado novo `aposentada` entra no `ORDEM` do `atualizar.py`, no relatório e no `problema_de`, e a retirada vira o estado `retirada`; o molde de harness é o kit falso de `tests/atualizar.test.py`, que roda no clone e no pacote
- prova: com o arquivo aposentado como o kit o entregou, o `--aplicar` o apaga, o relatório diz `retirada` e a versão é gravada; editado, fica, aparece como `sobra` que o kit aposentou e a versão não avança, e o `--trocar` o apaga com backup; a segunda rodada não muda nada; peça viva citada por engano, link com o conteúdo do kit e entrada malformada nunca são apagados; o manifesto real declara só a fixture renomeada pela T-907, com blobs que o git do kit conhece; o experimento da tag anterior sai com 0 falhas, sem editar a lógica dele; quatro mutantes (mecanismo desligado, apagar a editada, apagar peça viva, apagar o link) reprovam algum caso
- verifica: grep -q 'aposentadas: o --aplicar apaga o que esta como o kit entregou' tests/atualizar.test.py && grep -q 'aposentadas: a peca viva que a declaracao cita por engano nao e apagada' tests/atualizar.test.py && python3 tests/atualizar.test.py && python3 tests/arquitetura.test.py && python3 tests/problemas.test.py && python3 problemas.py --verificar && sh pecas/scripts/verificar-plano.sh docs/plans/051226-2-frentes-sem-brecha.md
- executor: pleno
- decidir: onde o kit declara o arquivo aposentado e o que prova que o conteúdo é o do kit: o `maquina.json`, com os blobs de todo conteúdo entregue | um arquivo ao lado dele | o blob lido do histórico do git ou do `historico/` do pacote, sem declarar hash
- justificativa_pleno: é decisão de mecanismo de atualização que apaga arquivo em projeto, com três lugares possíveis para a declaração e uma prova de conteúdo que tem de valer no clone e no pacote; não há molde que o mecanico possa seguir
- frente: 0

### T-928 — O erro de montagem vira regra: a seção na skill e no roteamento e a linha MONTAGEM: nas peças dos executores [concluida]
- refs: AC-955
- depende: T-906, T-920, T-921, T-922, T-923
- motivo_depende: a T-920 escreve a fonte da `etapa`, a T-921 e a T-922 a skill e a T-923 o roteamento, que esta tarefa também escreve; a T-906 fecha a fundação (a frente 0, que a regra de entrada das frentes põe antes da 2) e gera os prompts e o README a partir do plano, que já traz esta tarefa; a regra manda registrar em `## Comunicados` no formato que a T-911, dentro da fundação, confere
- escreve: pecas/spec/SKILL.md, pecas/spec/templates/roteamento.md, manutencao/agentes/etapa.md, manutencao/agentes/pleno.md, manutencao/agentes/mecanico.md, manutencao/agentes/levantamento.md, pecas/claude/agents/etapa.md, pecas/claude/agents/pleno.md, pecas/claude/agents/mecanico.md, pecas/claude/agents/levantamento.md, pecas/opencode/agents/etapa.md, pecas/opencode/agents/pleno.md, pecas/opencode/agents/mecanico.md
- possui: -
- le: -
- contexto: a Emenda 6 (pontos 1 e 3) e o AC-955; as saídas de `pecas/claude/agents/` e `pecas/opencode/agents/` saem do `manutencao/gerar-agentes.py` a partir das fontes de `manutencao/agentes/`, nunca à mão (o `levantamento` só existe no Claude, e o `juiz` é do 051226-7); a seção entra na skill como `###`, depois de "Conduzir a fase" e antes de "O passo de revisão", sem editar as linhas de "Conduzir a fase" (a `pecas/spec/SKILL.md:156` é da Emenda 5 e está com o dono, e a peça `condutor` fica como está); o parágrafo "A aprovação vira status" pode ganhar uma frase que aponta a seção; a frase da aprovação é, literal, "antes de gravar `status: aprovado`, rode `sh spec/_fontes/verificar-plano.sh <plano>`: sai 0 e a conferência conjunta com os planos abertos não traz FALHA; com FALHA a aprovação não se grava e a falha vai ao dono como `MONTAGEM:`"; o formato da linha é `MONTAGEM: <o que> · <arquivo:linha> · <plano e tarefa envolvidos>`, e entra nos retornos das quatro peças logo depois de `RESTA`, junto da linha do item 7; o caso da `etapa` é o do item 17 dela, novo (parar a tarefa, não contornar, comunicar, devolver em `RESTA`); a regra do laço é a da Emenda 6 (2): todo `MONTAGEM:` vira entrada do catálogo (T-929) com checagem e teste, ou pendência ao dono; o modelo de roteamento ganha a mesma seção em poucas linhas, com ponteiro para a skill; `tests/portabilidade.test.sh` varre `pecas/` atrás de caminho local, e as peças não podem ter um
- prova: a skill e o `roteamento.md` têm a seção "Erro de montagem" com a linha `MONTAGEM:`, o laço do catálogo e a regra de rodar a conferência conjunta antes de gravar `status: aprovado`; as quatro peças-fonte trazem a linha no retorno e a `etapa` traz o procedimento (parar, não contornar, `## Comunicados`, `RESTA`); as onze cópias de runtime batem com a fonte (o `--verificar` sai 0) e nenhuma foi editada à mão; a skill, o roteamento e os testes de agentes, de manifesto e de skill-spec seguem verdes, sem editar o que eles provam
- verifica: for f in manutencao/agentes/etapa.md manutencao/agentes/pleno.md manutencao/agentes/mecanico.md manutencao/agentes/levantamento.md pecas/claude/agents/etapa.md pecas/claude/agents/pleno.md pecas/claude/agents/mecanico.md pecas/claude/agents/levantamento.md pecas/opencode/agents/etapa.md pecas/opencode/agents/pleno.md pecas/opencode/agents/mecanico.md; do grep -qF 'MONTAGEM:' "$f" || exit 1; done && grep -qF 'MONTAGEM:' pecas/spec/SKILL.md && grep -qF 'MONTAGEM:' pecas/spec/templates/roteamento.md && grep -q 'antes de gravar .status: aprovado.' pecas/spec/SKILL.md && grep -c 'Erro de montagem' pecas/spec/SKILL.md pecas/spec/templates/roteamento.md && python3 manutencao/gerar-agentes.py --verificar && python3 tests/agentes.test.py && python3 tests/skill-spec.test.py && python3 tests/manifesto.test.py && sh tests/portabilidade.test.sh && sh pecas/scripts/verificar-plano.sh docs/plans/051226-2-frentes-sem-brecha.md
- executor: pleno
- decidir: pergunta: o texto da regra, a seção da skill como fonte e cada peça só com a linha e o ponteiro | a regra inteira repetida em cada peça
- justificativa_pleno: é redação de regra que vale para cinco peças em dois runtimes e para a skill, com a linha de retorno que o teste da T-929 prende; a repetição por peça (a linha e o ponteiro nas três cópias de cada uma) o pleno desce ao mecanico depois de escrever a fonte da `etapa`
- frente: 2

### T-929 — O catálogo de erros de montagem e o teste que prende a regra, as peças e a conferência [concluida]
- refs: AC-955
- depende: T-928
- motivo_depende: o teste confere as peças e a seção que a T-928 escreve, e o catálogo cita a regra do laço que ela define
- escreve: pecas/spec/templates/erros-de-montagem.md, tests/montagem.test.py
- possui: -
- le: -
- contexto: a Emenda 6 (pontos 2 e 4) e o AC-955; as oito classes e a checagem de cada uma estão no texto da emenda, com o nome (`escreve-sem-depois`, `depois-so-na-prosa`, `ciclo-de-depois`, `verifica-impossivel-no-kit`, `contrato-diverge-do-ac`, `escreve-sem-o-teste`, `aposentadoria-faltando`, `linha-citada-defasada`); as três com checagem apontam para casos de `pecas/scripts/verificar.test.sh` (`proposto-conflito-reprova`, `depois-no-cabecalho-nao-conta`, `depois-ciclo-reprova`, modelo em `pecas/scripts/fixtures/abertos/modelo.md`) e as cinco sem checagem trazem `sem checagem: pendência ao dono`; cada classe do catálogo tem o campo do que é, da checagem e do caso, e um exemplo com plano e tarefa; o catálogo é do kit e não entra no `maquina.json` (a decisão de levá-lo aos projetos é do dono); o desenho do teste está decidido: a checagem de cada classe é prendida ao validador pelo nome do caso ou da mensagem, que tem de existir como texto em `pecas/scripts/verificar-plano.sh` ou `pecas/scripts/verificar.test.sh`, e o catálogo traz um campo `Checagem:` por classe, que o teste lê; o molde de harness é `tests/agentes.test.py` (função `conferir`, falhas no fim, saída `ok` e `FALHA`) e o dos mutantes é o de `tests/atualizar.test.py`; o caso `montagem-no-juiz` só olha `manutencao/agentes/juiz.md` e `pecas/spec/templates/juiz.md` se existirem (051226-7) e diz `juiz ainda não existe` quando não; `tests/portabilidade.test.sh` varre os modelos de `pecas/spec/templates`, e o catálogo não pode ter caminho local nem nome de pessoa
- prova: o catálogo tem as oito classes, e cada uma nomeia uma checagem que existe em `pecas/scripts/verificar-plano.sh` ou `pecas/scripts/verificar.test.sh` ou diz `sem checagem: pendência ao dono`; o teste acusa peça de executor sem `MONTAGEM:` (fonte, cópia dos dois runtimes e manifesto), seção ausente na skill e no roteamento, a frase da aprovação ausente, classe sem checagem nem pendência e checagem que não existe; quatro mutantes (peça sem a linha, catálogo com checagem inventada, classe sem checagem nem pendência, skill sem a frase da aprovação) reprovam algum caso; o validador segue com 0 falhas
- verifica: grep -q 'montagem-nas-pecas-dos-executores' tests/montagem.test.py && grep -q 'montagem-na-fonte' tests/montagem.test.py && grep -q 'montagem-no-manifesto' tests/montagem.test.py && grep -q 'montagem-no-juiz' tests/montagem.test.py && grep -q 'montagem-na-skill-e-no-roteamento' tests/montagem.test.py && grep -q 'montagem-aprovacao-na-skill' tests/montagem.test.py && grep -q 'catalogo-oito-classes' tests/montagem.test.py && grep -q 'catalogo-checagem-existe' tests/montagem.test.py && python3 tests/montagem.test.py && test "$(python3 tests/montagem.test.py | grep -c 'montagem, mutante')" -ge 4 && sh pecas/scripts/verificar.test.sh && sh pecas/scripts/verificar-plano.sh docs/plans/051226-2-frentes-sem-brecha.md
- executor: mecanico
- frente: 2
```

## Conferência da emenda 1

Dois juízes julgaram a emenda em 05/12/2026: coerência e clareza (Sonnet: 6 BLOQUEIA, 5 CORRIGE, 1 NOTA) e
trava e concorrência (Opus: 2 BLOQUEIA, 6 CORRIGE, 2 NOTA). Todos os achados foram aceitos. Por grupo de
correção:

- **Prompt fora do validador:** o `prompts --conferir` acusa, o `assumir` e o `pode-sair` recusam (D14, AC-936).
- **Molde do prompt:** `assumir` sempre, recorte de leitura, próxima tarefa pelas dependências, envio ao fim da etapa e do comunicado, formato manual (item 13, T-906).
- **`assumir` e concorrência:** repetição segura, e-mail, hooks do checkout principal, limpeza em sinal, `[rejected]`, `main` por PR e comunicado na troca (D15, item 14, AC-937, AC-938).
- **Registro de ex-dono:** vale como sem frente gravada, na trava, no `indice` e na `faixa` (D4, item 3, AC-904).
- **Avaliação presa ao conteúdo:** a linha `Prompts conferidos:` leva o hash (D15, AC-939).
- **Barreira do subagente:** barra a execução do `assumir`, não o texto citado (item 9, AC-931).
- **Verificações e referências:** o `verifica` cobra o nome de cada caso, a instalação cobra os módulos novos e a skill muda o branch (T-904, T-905, T-912, T-918, T-921).

**Achados da aplicação:** aceitos o PR com integração `main` ou `master`, o hash no atalho do dono, a barreira só da execução, o `frente --nome`, o `ATUALIZAR.md` na T-924 e o plano fora do git sem conferência (item 13, AC-904, AC-922, AC-931, AC-935 a AC-937, AC-940); dispensado serializar quem roda o validador na etapa em que outra tarefa o reescreve, porque a etapa roda a verificação combinada no fim e um vermelho passageiro se repete.

**Decisão do dono (05/12/2026):** um dev pode ter várias frentes. A recusa do mesmo nome sai (D15, AC-941,
T-907), e o validador, o teste e as fixtures passam à frente 0 (T-907, T-910, T-911).
- Juiz de fechamento (Sonnet, 05/12/2026): 1 BLOQUEIA e 2 CORRIGE, aceitos: o `grep` do AC-933 casava com o próprio texto; o molde não dizia como ler comunicado antes da T-912; o `.githooks/pre-commit` do kit termina em `exec` e não tem peça ao lado.

## Conferência da emenda 2

Juiz Opus em 05/12/2026: 1 BLOQUEIA e 7 CORRIGE, todos aceitos (o `@` da citação passa à base na integração, o `gh run list` com os 40 hexadecimais, o login pela falha do próprio `gh`, o `--fechar` e o `--esperar` lendo o HEAD com `não enviado` e `sem run` esperado, as três diferenças de propósito para um dev só, a `DOCUMENTACAO.md` no D17 e o segundo mutante do `--help`).

## Conferência da emenda 3

Painel: 1 juiz Opus sobre a emenda 3 (lentes trava e coerência, teto de 12) e 1 juiz Opus sobre o que o primeiro não alcançou (modelos.py, ligar-no-kit.py, Conduzir a fase; orçamento 6), 06/12/2026

- trava e coerência · opus · 0 BLOQUEIA, 3 CORRIGE, 2 NOTA
- trava e coerência, resto · opus · 0 BLOQUEIA, 5 CORRIGE, 1 NOTA

Aceitos: 1 a 10. O 1 com um ajuste: a fronteira só olha para trás, `grep -oE '(^|[^[:alnum:]_-])T-[0-9]+' | grep -oE 'T-[0-9]+'`, porque a da direita (`([^0-9]|$)`) consome o separador e perde o `T-906` de `T-905 T-906` (item 16, D21, AC-950, T-909). O 2 pela primeira saída: `sem conferência` no teto sai 0 com a linha, como o `sem gh`, e o `pode-sair` recusa (D22, item 4, AC-951, T-913). O 6 e o 7 também acertaram o E7 (:147 virou :149) e a faixa da T-902 e da T-922 (:144-152). O 9 e o 10 entram na prova e no `verifica` da T-902.

Rebatidos: nenhum.

Ao dono: o 11, na decisão abaixo.

Notas: 11. O `DESCE` da `pecas/claude/hooks/trava-pleno.py:29` só tem `pleno`, `mecanico`, `levantamento` e `navegador`, e o `escreve` da T-902 não inclui a trava: o `condutor` não está em `DESCE`, então nada o impede de chamar o executor ele mesmo (o E7 já registra o condutor fazendo a etapa). O "só conduz o laço" do D10 fica no texto da peça, sem trava. Acrescentar o `condutor` ao `DESCE`, com `("etapa",)`, é decisão do dono; o plano não o faz.

**Emenda 4, decisão do dono em 06/12/2026 ("sem remendo, o profissional").** A T-927 (AC-954) nasceu do vermelho da T-907: ao renomear a fixture `reprova-dev-nome-repetido.md` para `passa-dev-em-duas-frentes.md`, o `tests/atualizar.test.py` (projeto na tag anterior) passou a tratar o arquivo antigo como sobra e a não gravar a versão. Em vez de ajustar o teste, o kit ganhou um mecanismo declarativo: a lista `aposentadas` do `maquina.json` (destino e blobs entregues), que a atualização apaga só se o conteúdo é o que o kit entregou; o editado fica e é relatado. A T-927 está concluída. Como ela escreve o `maquina.json` antes da T-902, o validador pôs a T-902 depois dela: o grafo passou a 9 etapas, e o juiz de trava e segurança roda depois da etapa 7 (era a 6) e inclui o diff da T-927, porque ela apaga arquivo em projeto.

**Emenda 5, decisão do dono em 06/12/2026 (condução da fase, sem remendo e sem enfraquecer a prova).** Quatro pontos. (1) e (2) O `sh pecas/scripts/verificar-documentacao.sh` e o `sh pecas/scripts/verificar-template.sh` são modelos de projeto, com placeholders por preencher, e saem 1 no kit já antes de qualquer edição (medido no commit a8f6853, numa worktree descartável). Saem das cláusulas da T-923 (verifica), da T-924 (verifica) e do AC-914 (2), AC-940 (3) e AC-953 (2). No lugar, o que o kit prova da mesma coisa: da documentação, `python3 manutencao/verificar-links.py` (o link interno resolve) e a citação de caminho (todo `pecas/`, `manutencao/`, `tests/` e `instalador/` citado na DOCUMENTACAO, no README, no CHANGELOG e no ATUALIZAR existe), um `test -z` com o laço de `[ -e ]`; da régua do modelo, `sh pecas/scripts/verificar.test.sh`, que roda as duas réguas contra as fixtures `reprova-*` e `passa-*`. Não há no kit equivalente da doc vencida (`cobre:` e `atualizado:`), dos números declarados e do menu com rota: o kit não tem `docs/dev/`, `docs/uso/` nem front, e a checagem sem alvo não reprova nada. A T-924, que o commit 09ab40b já cumpria, passou a `[concluida]`. (3) A peça `condutor` do OpenCode: o plano se contradiz e a decisão ficou com o dono (o `AC-911` e a T-902 pedem a peça gerada para os dois runtimes; a medida da T-901 e a `pecas/spec/SKILL.md:156` dizem que não há peça no OpenCode), então a skill, o teste e a peça não mudaram. (4) A tabela de papéis de `pecas/spec/templates/roteamento.md` ganha a linha do `condutor` (degrau pleno, só conduz o laço), com a célula do OpenCode como a do `roteamento.md:39`, e a seção "O worktree da frente" passa de `frente/<nome>` a `frente/<id>`, como a skill e a D15. O `tests/skill-spec.test.py:489`, que ainda exige `frente/<nome>` no roteamento, e o `docs/DOCUMENTACAO.md:505`, que ainda diz `frente/<nome>`, ficam para a sessão: são arquivos fora do escopo desta emenda.

**Emenda 6, decisão do dono em 06/12/2026 (o erro de montagem é peça do Prumo).** Esta fase achou, na prática, oito classes de erro na montagem de planos, frentes, grafos e tarefas, e cada uma foi sinalizada e corrigida à mão, uma vez, por quem esbarrou (o caso mais recente é o `decidir` da T-913, que reabria o commit que o CI lê, corrigido na origem em 3cca3aa e registrado no Comunicado `C-061226-1903-051226-2-frentes-sem-brecha.1`). A regra "erro de montagem se sinaliza e se corrige na origem, nunca se contorna nem se aceita como está" só existia na sessão. A decisão: ela é peça do Prumo, e o Prumo se refina até não haver mais erro na construção de planos, frentes, grafos e tarefas. Escopo, em quatro pontos:

(1) **A regra na spec e nos executores.** Seção "Erro de montagem" em `pecas/spec/SKILL.md` (como `###`, depois de "Conduzir a fase" e antes de "O passo de revisão"; as linhas de "Conduzir a fase" ficam como estão, em especial a que a Emenda 5 deixou com o dono) e em `pecas/spec/templates/roteamento.md`. Todo executor (`etapa`, `pleno`, `mecanico`, `levantamento` e o juiz) que achar erro ou conflito na montagem devolve a linha `MONTAGEM:` com o que, onde (`arquivo:linha`) e os planos e tarefas envolvidos. A `etapa` para a tarefa afetada, não contorna, registra o caso em `## Comunicados` (pelo `frentes.sh comunicar`, no formato que o validador da T-911 confere) e o devolve em `RESTA` como caso de correção; quem corrige a origem é a sessão, e a tarefa só segue depois disso. A linha entra na fonte `manutencao/agentes/` das quatro peças (as saídas `pecas/claude/agents/*.md` e `pecas/opencode/agents/*.md` saem do `manutencao/gerar-agentes.py`, nunca à mão), e chega ao projeto pelo manifesto, que já lista essas peças. O juiz (051226-7, ainda não escrito: `manutencao/agentes/juiz.md` e `pecas/spec/templates/juiz.md`) herda a linha: o teste a exige dele assim que o arquivo existir, e quem a escreve são a T-1501 e a T-1503 daquele plano.

(2) **O catálogo e o laço de refinamento.** `pecas/spec/templates/erros-de-montagem.md` guarda cada classe já vista com três campos: o que é, a checagem do validador que a pega (ou `sem checagem: pendência ao dono`) e o caso de teste. A regra do laço: todo `MONTAGEM:` achado na execução vira, antes de o plano seguir, uma entrada do catálogo com checagem no validador e teste de regressão, ou fica como pendência explícita ao dono, nunca como "já sei, contornei". As oito classes desta fase, com a checagem esperada: (a) conflito de `escreve` entre dois planos aprovados sem `depois:` formal (T-910, plano 051226-7): conferência conjunta do validador, caso `proposto-conflito-reprova` de `pecas/scripts/verificar.test.sh`, com o modelo em `pecas/scripts/fixtures/abertos/`; (b) ordem só em prosa no cabeçalho, sem o campo no bloco `plano` (051226-7 e, ainda propostos, 051226-4 e 051226-6, que reprovam com 23 e 29 FALHA): caso `depois-no-cabecalho-nao-conta`; (c) ciclo de `depois:`: caso `depois-ciclo-reprova`; (d) `verifica` que não tem como passar no kit, o script-modelo de projeto com placeholders (`verificar-template.sh` e `verificar-documentacao.sh`, Emenda 5) e o runner que não imprime linhas `ok` contáveis: sem checagem, pendência ao dono; (e) contrato que diverge do AC (o item 4 de ## Contratos contra o AC-912 sobre `comunicados` sem frente gravada, e o `decidir` que reabria o commit que o CI lê, corrigido em 3cca3aa nos itens 4 e 11 e no AC-942): sem checagem, pendência ao dono; (f) tarefa cujo `escreve` não inclui o teste que a mudança dela quebra ou que ela mesma vira (a T-902 mexeu em `tests/agentes.test.py` da T-908 e em `tests/atualizar.test.py` da T-927, e o caso provisório da T-922 foi virado pela T-923): sem checagem, pendência ao dono; (g) arquivo já entregue aos projetos que é renomeado sem rota de aposentadoria (a fixture da T-907, que derrubou `tests/atualizar.test.py`; corrigido pela T-927, que aposenta pelo `maquina.json`, mas nada exige a declaração no renome seguinte): sem checagem, pendência ao dono; (h) linha citada do plano que defasou (o plano cita `pecas/spec/SKILL.md:128`, `:130`, `:144-152`, `:148` e `:149`, que viraram outras): entra, porque a citação por linha de arquivo vivo é a classe que mais se repete, e fica sem checagem, pendência ao dono (o validador não resolve linha; a saída do desenho é citar o texto e não o número).

(3) **A conferência conjunta na aprovação.** O kit não tem ponto de aprovação por script: aprovar é a primeira edição da sessão, `status: aprovado` ("A aprovação vira status" da skill), e o `aviso-contexto` só avisa a troca de modelo, sem conferir nada. O validador já faz o que se pede (T-910: o plano proposto entra no conjunto, conflito de `escreve` e de id reprova, `depois:` só vale no bloco `plano`, ciclo reprova, o reprovado conjunto sai do `--donos`): o que faltava é mandar rodá-lo antes de gravar. O encaixe, sem invenção: regra na skill, "antes de gravar `status: aprovado`, `sh spec/_fontes/verificar-plano.sh <plano>` sai 0, e a conferência conjunta com todos os planos abertos não traz FALHA; com FALHA a aprovação não se grava e a falha vai ao dono como `MONTAGEM:`", com o teste que prende a frase. A trava mecânica (um PreToolUse que barra a edição que grava `status: aprovado` enquanto o conjunto reprova) fica proposta ao dono e não entra aqui: toca hook e settings, e o `aviso-contexto` é de outros planos.

(4) **O teste.** `tests/montagem.test.py` (novo, fora de `tests/agentes.test.py` e `tests/skill-spec.test.py` para não disputar o arquivo com as tarefas do 051226-7) confere que as peças dos executores, a seção da skill e a do roteamento citam `MONTAGEM:`, que o catálogo tem as oito classes e que cada uma ou nomeia uma checagem que existe em `pecas/scripts/verificar-plano.sh` ou `pecas/scripts/verificar.test.sh`, ou declara `sem checagem: pendência ao dono`; com mutantes (peça sem a linha, checagem inventada) que reprovam.

A emenda entra como T-928 (a regra nas peças) e T-929 (o catálogo e o teste), na frente 2, nas etapas 9 e 10 (a T-928 depende da T-906, a única tarefa aberta da frente 0, porque só a frente 0 pode ser dependência e a etapa 8 já é a retomada; o grafo passa de 9 a 10 etapas), sem reabrir etapa concluída, e como AC-955. Decisões que ficam com o dono: o catálogo ir ou não aos projetos (hoje só no kit; para ir, entra no `maquina.json` e no passo de cópia do `COMO-REPLICAR.md`), a trava mecânica da aprovação, e a linha `MONTAGEM:` do juiz, que só o 051226-7 pode escrever.

Painel: `trava e segurança`, depois da etapa 7 (HEAD 87a399d), 1 juiz no Opus com orçamento 12, e uma rodada do LIMITE com orçamento 6, sobre o diff de T-902, T-903, T-907, T-910, T-911, T-915, T-916, T-917, T-925 e T-927.

- trava e segurança · opus · 0 BLOQUEIA, 2 CORRIGE, 4 NOTA (VEREDITO: não fecha, por LIMITE)
- trava e segurança, o que ficou sem conferir · opus · 0 BLOQUEIA, 0 CORRIGE, 2 NOTA (VEREDITO: fecha: o frente-commit sai 1 no commit que só apaga; `compartilhados:` de um lado só reprova nos dois planos; o teste de node do plugin passa com 309 casos)

Aceitos:

- CORRIGE 1, o envoltório (`env`, `timeout`, `nice`, `nohup`, `command`, `exec`, `stdbuf`) escapava do achador de interpretador da trava-escrita: corrigido no 858f872, com o descascador num módulo comum (`pecas/claude/hooks/prumo_frente/descascar.py`) que a trava-escrita e a trava-frente importam; a mesma brecha existia na trava-frente com `nice -n 5`.
- CORRIGE 2, `git commit --no-veri` (abreviação que o git aceita) e `-c alias.*="commit --no-verify"` escapavam do AC-924: corrigido no 858f872; o item de Contratos e o AC-924 passam a citar as abreviações.
- NOTA do `atualizar` que apagava arquivo fora do projeto quando a pasta-mãe é link (provado: `retirada` com o arquivo de fora apagado): promovida a correção por tocar o que apaga, no 5cee6a6 (`dentro_do_projeto` no diagnóstico e no `aplicar`; AC-954 cita o caminho todo).
- NOTA `python3 -c "open(file=..., mode='w')"` e `node --eval=`/`--print=`: corrigidas no 5cee6a6.
- NOTA do caso `commit-so-apaga` do AC-925: já é da T-918 (tests/frentes-cenario.test.sh), nada a fazer agora.

Rebatidos:

- DISPENSADO: `multiedit`/`patch` do OpenCode escapariam da trava-frente: sem prova de que o runtime tenha essas ferramentas; a tabela do plugin (pecas/opencode/plugins/safety-net.js:41) traz só edit, write e apply_patch.
- NOTA `echo p | xargs sh spec/_fontes/frentes.sh frente` (o plano chega por stdin): fica dentro do melhor esforço do contrato; a faixa antes do push (D13) é a garantia.
- NOTA `git config alias.ci "commit --no-verify"` seguido de `git ci` (o alias nasce em outro comando): mesmo limite do melhor esforço, coberto pela faixa (D13).

Ao dono:

- A trava-frente barra sem dever em `grep -rn prumo-frente pecas/ > /tmp/out.txt` e em `cat .git/prumo-frente; touch novo.txt` (menção e escrita somadas na linha inteira, regra.py:635-682; redireção para /tmp conta como escrita). Decidir se vale amarrar menção e escrita ao mesmo comando simples (mais código, menos falso positivo) ou manter assim (barra a mais, nunca a menos).
- Com dois planos em conflito, nenhum arquivo deles tem dono (`--donos` sai vazio, AC-930): a trava fica cega enquanto o conflito durar. É o contrato, e a conferência conjunta agora reprova o conflito na aprovação (Emenda 6); registrado para o desenho saber.
- Este kit não tem spec/estado.md; as NOTAs ficaram nesta Conferência.

Portão depois das correções: `sh testar.sh` com 76 harnesses verdes (858f872 e 5cee6a6).

## Orientação por frente

Escrita pela T-906, no fim da frente 0; é a parte de julgamento dos prompts (D14).

### Frente 1

objetivo: Fechar a brecha por onde uma frente escreve no que é de outra, com os mecanismos: o miolo do `frentes.sh` (`pecas/scripts/frentes/`: `indice`, `trailer`, `comunicar`, `ci`, `faixa` e o `pode-sair`), a regra estreita da `trava-escrita`, o miolo da `trava-frente`, o lado do plugin do OpenCode e os testes de cenário e de instalação. Em 06/12/2026 a T-909, T-912, T-913, T-915, T-916, T-917 e T-919 estão `[concluida]` em `desenv`; abertas, a T-914 (o `pode-sair`) e a T-918 (o cenário e a instalação, que depende da T-914). O status que vale é o do plano em `origin/desenv`.

da fundação: O que a frente 0 deixou pronto, para você usar sem reler o código:
- A casca: `sh pecas/scripts/frentes.sh <subcomando>` repassa a `pecas/scripts/frentes/<módulo>.sh`, com o subcomando como `$1` (`pecas/scripts/frentes.sh:10-22`). O `pode-sair` já está na tabela e cai em `uso.sh`, saída 2, enquanto `frentes/pode-sair.sh` não existe (`frentes.sh:24`). A casca é da frente 0: não a edite.
- O registro da frente: `sh pecas/scripts/frentes.sh frente` mostra as quatro chaves do arquivo `prumo-frente` (o de `git rev-parse --git-path prumo-frente`: por checkout e por worktree, fora do git) ou `sem frente gravada` e saída 1. Quem grava é a sessão do dev, pelo `assumir`; a `trava-frente` barra a gravação por subagente.
- O dono do arquivo: `sh pecas/scripts/frentes.sh dono <arquivo>` imprime `<plano> <T-NNN> <frente>` (saída 0), `compartilhado` (3) ou `sem dono` (1). A fonte é `verificar-plano.sh --donos`, que deixa de fora o plano que reprova na conferência conjunta e o que espera por `depois:`.
- O commit: `pecas/hooks/pre-commit:101-103` chama `pecas/hooks/frente-commit`, que roda `frentes.sh indice` (índice do git contra a frente gravada; uma linha por arquivo de outra frente, saída 1; o commit que só apaga arquivo passa por aqui, AC-925); no kit, `.githooks/pre-commit` chama o mesmo. O rodapé: `pecas/hooks/commit-msg:26-29` chama `frente-trailer`, que roda `frentes.sh trailer`, grava `Plano:` e `Frente:` e recusa o `T-NNN` de outra frente (`trailer.sh:1-27`).
- A faixa: `sh pecas/scripts/frentes.sh faixa` faz `git fetch` e confere os arquivos de `HEAD --not origin/<integracao>` com a regra do `indice` (o `faixa.sh` carrega o `indice.sh`); sai 0 em silêncio, ou 1 com uma linha por arquivo no stderr; com um dev só sai 0 antes do fetch (`faixa.sh:1-18`). É ela que pega o commit feito com `--no-verify`.
- O CI: `sh pecas/scripts/frentes.sh ci [--esperar | --fechar]` imprime uma linha `ci: verde|vermelho|pendente|sem run|sem CI|sem gh (pulado)|sem conferência (...)|não enviado` e o código de saída da tabela de `ci.sh:18-23` (0, 1 vermelho e não enviado, 4 pendente no teto).
- Os comunicados: `comunicar <frente|todas> "<texto>"`, `comunicar --mesmo <id> "<texto>"`, `comunicar --fechado <id> "<texto>"` e `comunicados` (`comunicados.sh:1-27`); o texto sai com o `@<sha curto da base>` do `git merge-base HEAD origin/<integracao>`, e sem a ref o comando sai 1 com `escreva integracao: no convencoes.md`.
- Os prompts: `frentes.sh prompts --conferir [--so-prompts] <plano>` (o que o `pode-sair` vai chamar: `prompts.sh:7-11`; 0 igual ao gerado, 1 com uma linha `prompt falta|velho|órfão: <caminho>`), `prompts --hash` e `assumir` (`assumir.sh:1-35`).
- O validador: `sh pecas/scripts/verificar-plano.sh --dados <plano>` imprime por tabulação `devs`, `aberto`, `compartilhados`, `dev <n>` e `tarefa` (id, título, etapa, frente, refs, depende, escreve; `verificar-plano.sh:670-684`), sem conferir prompt; a conferência conjunta com os outros planos abertos e o formato dos comunicados (`verificar-plano.sh:73-110` e `:993-1021`) saem no `sh pecas/scripts/verificar-plano.sh <plano>`.
- A `trava-frente`: o lançador `pecas/claude/hooks/trava-frente.py` chama o miolo `prumo_frente/regra.py` e só repassa 0 ou 2; o miolo lê o JSON do PreToolUse no stdin e sai 2 com o motivo no stderr (`regra.py:682-704`). Nas ferramentas de arquivo barra o arquivo de outra frente; no Bash só lê quando há `agent_type` (subagente), e então barra a gravação da frente e o contorno do commit.
- O lado do OpenCode: `pecas/opencode/plugins/safety-net.js` chama a mesma `trava-frente` (T-917).

cuidado: O que não está no código e pesa em cada tarefa que resta:
- T-914: escreva só `pecas/scripts/frentes/pode-sair.sh` e acrescente os casos em `pecas/scripts/frentes/frentes.test.sh`, que já existe com os casos do `comunicar`, do `dono` e do `ci`: não o recrie. O `pode-sair` chama o `ci`, a `faixa` e o `prompts --conferir --so-prompts` como subcomandos da casca, sem refazer a regra; a `faixa` já diz uma linha por arquivo, e a prova pede que o `pode-sair` a repita com o prefixo `faixa:`.
- T-918, a `trava-frente` de verdade: o cenário a roda por `python3 <instalado>/hooks/trava-frente.py` com o JSON do evento no stdin (`tool_name`, `tool_input.file_path` e `cwd`; a raiz é `CLAUDE_PROJECT_DIR` ou o `cwd`, `regra.py:77`), e confere saída 0 ou 2. O Bash por si não acha arquivo: o arquivo que um dos onze jeitos escreve é barrado pelo commit (`frente-commit` → `indice`) e pela `faixa`, não pela trava; a trava, no Bash de subagente, barra o contorno (`--no-verify`, `-c core.hooksPath=`, `commit-tree`, `update-ref`).
- T-918, o que mudou no HEAD desde a etapa 7 (858f872 e 5cee6a6): o módulo comum `pecas/claude/hooks/prumo_frente/descascar.py` descasca os envoltórios (`ENVOLTORIOS`: `env`, `timeout`, `nice`, `nohup`, `command`, `exec`, `stdbuf` e outros) e é importado pela `trava-escrita` (`pecas/claude/hooks/trava-escrita.py:33-39`) e pela `trava-frente` (`regra.py:36-45`); sem ele as duas saem 2 no import. Copie a pasta `prumo_frente/` inteira para o projeto de teste, e a lista de instâncias de `tests/instalacao.test.sh:92-98` precisa trazer `.claude/hooks/prumo_frente/descascar.py` junto de `regra.py` e `__init__.py`. A `trava-escrita` passou a pegar `open(file=..., mode='w')` e `node --eval=`/`--print=`; a `trava-frente` passou a barrar `git commit --no-veri` e `-c alias.*="commit --no-verify"`, e `env`, `timeout` e `nice` na frente do comando contam como o comando de dentro. O `atualizar.py` e o `instalador/borda/diagnostico.py` só apagam a aposentada dentro do projeto (`dentro_do_projeto`): instale sempre num diretório temporário.
- A entrada manual de comunicado, para quando o `comunicar` recusar ou o seu branch for anterior à T-912 (o `comunicar` e o `comunicados` existem desde a T-912, e a `trava-frente` desde a T-916): `- **C-<ddmmaa>-<hhmm>-<frente> → <frente ou todas>:** @<sha> <texto>`, sob a `### Frente 1` de `## Comunicados` do arquivo vivo, e só nela. O `<ddmmaa>-<hhmm>` é `date +%d%m%y-%H%M` (o modelo não sabe a hora), a `<frente>` é a sua completa, `051226-2-frentes-sem-brecha.1`, e o destino é uma frente aberta completa ou `todas`; a mesma frente no mesmo minuto ganha o sufixo `b`. O `@<sha>` é `git rev-parse --short "$(git merge-base HEAD origin/desenv)"`, depois de `git fetch origin desenv` (D5): a base, e nunca o HEAD, que some no rebase. O validador reprova a entrada sem o `@<sha>`, o id repetido e o destino que não é frente aberta.
- O portão deste kit é `sh testar.sh` (roda todo `*.test.py`, `*.test.sh` e `*.test.mjs` versionado ou novo, e sai 1 se algum falhar); além do `verifica` da tarefa, ele tem de estar verde antes do push de cada etapa.
- A recusa no commit só existe depois da T-912 (o `dono` que o `indice` lê) e da T-919 (o índice contra a frente da sessão e a faixa), e o rodapé `Plano:` e `Frente:` do hook do commit-msg só depois da T-909. As três já estão em `desenv`; um branch que não rebaseou na `origin/desenv` desde então não tem a recusa nem o rodapé, e o commit dele passa sem eles. Rebaseie antes da primeira edição: a T-909 não reescreve commit antigo, então o `git log --grep '^Frente: <id>$'` do README é incompleto para o que veio antes dela.

### Frente 2

objetivo: A condução e o texto: a `etapa` (fonte e geradas), a skill `spec`, o `roteamento.md`, o `convencoes.md`, a `DOCUMENTACAO.md`, o `README.md`, o `ATUALIZAR.md` e o `CHANGELOG.md`. Em 06/12/2026 a T-920 a T-924 estão `[concluida]` em `desenv`; abertas, a T-928 (a regra do erro de montagem na skill, no roteamento e nas quatro peças dos executores) e a T-929 (o catálogo das oito classes e o teste que prende a regra, que depende da T-928). O status que vale é o do plano em `origin/desenv`.

da fundação: O que a frente 0 e a frente 1 deixaram pronto, para você usar sem reler o código:
- O `comunicar`: `sh pecas/scripts/frentes.sh comunicar <frente|todas> "<texto>"` grava a entrada sob a `### Frente <n>` de `## Comunicados`, com o id `C-<ddmmaa>-<hhmm>-<frente>` e o `@<sha curto da base>` antes do texto; `--mesmo <id>` e `--fechado <id>` fecham o caso; `comunicados` mostra os casos novos endereçados a esta frente (`pecas/scripts/frentes/comunicados.sh:1-24`). É por ele que a `MONTAGEM:` da T-928 se registra.
- O formato conferido: `sh pecas/scripts/verificar-plano.sh <plano>` reprova a entrada fora do formato, sem `@<sha>`, com id repetido, com destino que não é frente aberta e o `mesmo caso` ou `fechado` que cita id inexistente (`verificar-plano.sh:73-110` e `comunicados_conjunto`, `:993-1021`).
- A conferência conjunta (T-910): com dois ou mais planos abertos, `verificar-plano.sh <plano>` confere id repetido, arquivo em dois donos e `depois:` (`conjunto`, `verificar-plano.sh:796-799`); o plano reprovado fica fora do `--donos`. Os casos que o catálogo da T-929 cita existem em `pecas/scripts/verificar.test.sh`: `proposto-conflito-reprova` (`:297-306`), `depois-no-cabecalho-nao-conta` (`:403-409`) e `depois-ciclo-reprova` (`:455-461`), com o modelo em `pecas/scripts/fixtures/abertos/modelo.md`.
- A skill já traz a condução por etapa e por frente: `pecas/spec/SKILL.md:146-161` ("Conduzir a fase": o condutor, o CI, a faixa, o `ci --fechar` e o `pode-sair`); a `etapa` devolve `OUTRA FRENTE:` e lê o `comunicados` (`manutencao/agentes/etapa.md:39-42` e `:54`).
- As peças dos executores saem da fonte: `manutencao/agentes/<nome>.md` e `manutencao/agentes/frontmatter/<runtime>/<nome>.yml`, por `python3 manutencao/gerar-agentes.py` (`--verificar` sai 1 com cópia defasada ou sobrando); `pecas/claude/agents/` e `pecas/opencode/agents/` não se editam, e o `levantamento` só existe no Claude.
- O dono do arquivo e o CI: `sh pecas/scripts/frentes.sh dono <arquivo>` (plano, tarefa e frente) e `sh pecas/scripts/frentes.sh ci` (uma linha `ci:`, `frentes/ci.sh:1-45`); a trava de arquivo no commit é `pecas/hooks/frente-commit` e a do rodapé, `pecas/hooks/frente-trailer`.

cuidado: O que não está no código e pesa em cada tarefa que resta:
- T-928 e T-929 escrevem arquivos que a frente 1 não toca, mas o `comunicar` e a `trava-frente` valem para você: arquivo de outra frente você não edita, e o achado sobre ele vai ao comunicado. A `pecas/spec/SKILL.md:156` é da Emenda 5 e está com o dono: não a edite, nem as linhas de "Conduzir a fase"; a seção "Erro de montagem" entra como `###` depois dela e antes de "O passo de revisão". A peça `condutor` fica como está. Os textos de `pecas/` e do catálogo não levam caminho local nem nome de pessoa (`sh tests/portabilidade.test.sh`).
- A entrada manual de comunicado, para quando o `comunicar` recusar ou o seu branch for anterior à T-912 (o `comunicar` e o `comunicados` existem desde a T-912, e a `trava-frente` desde a T-916): `- **C-<ddmmaa>-<hhmm>-<frente> → <frente ou todas>:** @<sha> <texto>`, sob a `### Frente 2` de `## Comunicados` do arquivo vivo, e só nela. O `<ddmmaa>-<hhmm>` é `date +%d%m%y-%H%M` (o modelo não sabe a hora), a `<frente>` é a sua completa, `051226-2-frentes-sem-brecha.2`, e o destino é uma frente aberta completa ou `todas`; a mesma frente no mesmo minuto ganha o sufixo `b`. O `@<sha>` é `git rev-parse --short "$(git merge-base HEAD origin/desenv)"`, depois de `git fetch origin desenv` (D5): a base, e nunca o HEAD, que some no rebase. O validador reprova a entrada sem o `@<sha>`, o id repetido e o destino que não é frente aberta.
- O portão deste kit é `sh testar.sh` (roda todo `*.test.py`, `*.test.sh` e `*.test.mjs` versionado ou novo, e sai 1 se algum falhar); além do `verifica` da tarefa, ele tem de estar verde antes do push de cada etapa. A T-929 só fecha com o validador seguindo em 0 falha e `sh pecas/scripts/verificar.test.sh` verde.
- A recusa no commit só existe depois da T-912 (o `dono` que o `indice` lê) e da T-919 (o índice contra a frente da sessão e a faixa), e o rodapé `Plano:` e `Frente:` do hook do commit-msg só depois da T-909. As três já estão em `desenv`; um branch que não rebaseou na `origin/desenv` desde então não tem a recusa nem o rodapé, e o commit dele passa sem eles. Rebaseie antes da primeira edição.

## Comunicados

### Frente 0

### Frente 1

- **C-061226-1903-051226-2-frentes-sem-brecha.1 → todas:** @a029e61 erro de montagem na T-913 (bloco `plano`, linha `decidir`): a pergunta "o último commit que esta frente empurrou | o último do branch que o git log mostra como empurrado" reabria o que a D16a, os itens 4 e 11 de ## Contratos e o AC-942 já fixam, o `git rev-parse HEAD` depois do `git fetch`; com o último empurrado, o caso `ci-fechar-nao-enviado` da prova fica inalcançável (o empurrado é sempre ancestral de `origin/<integracao>`). O worker parou sem escrever. Corrigido na origem: a linha `decidir` passa a nomear só a decisão local (ler o JSON sem `jq` e a espera determinística no teste). A D7 e o AC-908 ("último commit empurrado") seguem como estão: a D16 soma à D7, e depois do push o HEAD é o commit empurrado. Plano 051226-2, T-913; nenhuma outra tarefa toca o `ci.sh`.

### Frente 2

- **C-061226-2113-051226-2-frentes-sem-brecha.2 → todas:** @a029e61 a Emenda 6 entrou: o erro de montagem é peça do kit. Quem achar erro ou conflito na montagem (plano, frente, grafo ou tarefa) devolve a linha `MONTAGEM:` com o que, onde (`arquivo:linha`) e os planos e tarefas envolvidos, para a tarefa afetada e registra em `## Comunicados`; ninguém contorna. Tarefas novas na frente 2: T-928 (a regra nas peças e na skill, etapa 9) e T-929 (o catálogo e o teste, etapa 10). Plano 051226-2, AC-955.
- **C-061226-2303-051226-2-frentes-sem-brecha.2 → todas:** @a029e61 erro de montagem na T-928 (bloco `plano`, linha `contexto`): "o caso da `etapa` é o do item 13 dela" não bate com a fonte, porque o item 13 de `manutencao/agentes/etapa.md:39` é "Nada fora do critério". O procedimento entrou como item 17, novo, da peça `etapa`, sem mexer no 13. Corrigido na origem: o `contexto` da T-928 passa a dizer item 17. Classe `linha-citada-defasada` (Emenda 6, h), que a T-929 cataloga. Plano 051226-2, T-928.

## Painel de rodar

Painel de rodar (regra do 051226-7, D5, 06/12/2026): a coerência foi julgada nas conferências acima e não se repete.
`trava e segurança`: 1 juiz, depois da etapa 7, a última com tarefa de trava, sobre o diff da T-902, T-903, T-907,
T-910, T-911, T-915, T-916, T-917, T-925 e T-927 (que apaga arquivo em projeto), no Opus (os autores do código são o `pleno` e o `mecanico`), com orçamento
de 12 respostas. Com um dev só, as etapas 1 a 9 rodam em ordem; as frentes só dividem o trabalho entre devs.

## Execução

### Frente 0

Medida da cadeia (claude): 06/12/2026, Claude Code 2.1.322, agentes descartáveis (`condutor`, `etapa`, `executor`, todos haiku) numa pasta temporária; o executor lê com `Read` um nonce aleatório (`N-5152d0f0`) e o devolve. Comando: `claude -p --model haiku --max-budget-usd 1 --setting-sources "" --agents "$(cat agents.json)" --allowedTools Agent Read --permission-mode dontAsk "Chame o subagente condutor ..."`. Saída: `CONDUTOR<-ETAPA<-EXECUTOR: N-5152d0f0`; código de saída 0. O nonce atravessou os três níveis abaixo da sessão (sessão → condutor → etapa → executor), logo não foi inventado. aninha: sim

Medida da cadeia (opencode): 06/12/2026, opencode 1.19.5, os mesmos quatro papéis (`sessao` como `mode: all`, `condutor`, `etapa` e `executor` como `subagent`, `task` liberado), numa pasta temporária. A máquina não tem credencial de modelo (`opencode run -m <modelo>` sai 1 com "requires an API key"), então o modelo foi um provedor local de mentira (servidor OpenAI-compatível que só emite a chamada `task` seguinte da cadeia); a barreira de profundidade é do runtime, não do modelo. Comando: `opencode run --agent sessao -m mock/m "siga"`. Saída: `CONDUTOR<-Subagent depth limit reached (1). Increase "subagent_depth" to allow nested subagents.`; código de saída 0 (a recusa volta como resultado da ferramenta, não como erro do processo). A etapa nem chegou a ser chamada. Com `"subagent_depth": 3` na configuração do projeto a mesma cadeia fecha e o nonce volta da ponta (`EXECUTOR: N-5152d0f0`, código 0); o kit não liga essa chave. aninha: não

Saída para o runtime que não aninha: no OpenCode o condutor não é subagente: é o laço da sessão, que roda `opencode run --agent etapa "<prompt>"` pelo `Bash`, uma sessão nova por etapa (o `mode: all` da `etapa`), e a etapa delega aos executores num nível só; o que `pecas/spec/SKILL.md:148` já manda. Na sessão pesada o condutor-laço é o próprio script de `Bash`, sem peça `condutor` no OpenCode. No Claude Code a peça `condutor` (T-902) é subagente e a cadeia de três níveis funciona.

Prompts conferidos: 07/12/2026 · 73c8d5350fab56cc4cafde1c434a77db1cb9f758 · conferidos por leitor em contexto novo: executáveis sem o plano e sem contradição entre as frentes; status das tarefas e fallback do pode-sair desatualizados nos dois prompts, dispensados porque o prompt manda valer o status de origin/desenv

- **Fechamento em 07/12/2026:** 30 tarefas em 10 etapas, todas `[concluida]` (a Emenda 6 acrescentou a etapa 10), HEAD 7c1b673, `sh testar.sh` com 78 harnesses verdes, os dois planos aprovados (051226-2 e 051226-7) dando `plano ok`.
- **Juízes:** a coerência foi julgada nas conferências das emendas 3 a 5. `trava e segurança`: 1 juiz Opus depois da etapa 7 (orçamento 12): 0 BLOQUEIA, 2 CORRIGE, 4 NOTA; corrigidos em 858f872 (envoltório na trava-escrita, abreviação do --no-verify) e 5cee6a6 (o apagar da aposentada fica dentro do projeto, formas file= e --eval=); uma rodada do LIMITE (orçamento 6) fechou; registro em c42a095.
- **SUBIDAS:** T-917 do mecanico ao pleno na segunda falha; T-916 voltou uma vez ao pleno. As demais, nenhuma.
- **Erros de montagem achados e corrigidos na origem:** o 051226-7 aprovado sem `depois:` formal (regra D12, T-910); o `decidir` da T-913 reabria o commit que o CI lê; o item 4 de Contratos contra o AC-912 (comunicados sem frente); a T-928 citava o item 13 da peça `etapa`, que é o 17; a dependência artificial T-928 → T-906 (só a frente 0 pode ser dependência), registrada no catálogo como classe `dependencia-artificial`, sem checagem.
- **Medida da fase (`python3 pecas/claude/medir-consumo.py`, saída em /tmp/claude-1000/s/700596672569/scratchpad/medida-051226-2.txt; é o histórico inteiro da sessão, inclui as rodadas do experimento do 051226-3):** 2056 chamadas de API, contexto lido 152M, custo equivalente US$ 83.18; por agente: etapa US$ 40.93, pleno US$ 27.77, general-purpose US$ 4.79, mecanico US$ 1.50, levantamento US$ 0.06; por modelo: opus US$ 45.93, sonnet US$ 35.69, haiku US$ 1.56; delegação 90.3% das chamadas (meta 50%); lote 77.6% das respostas com uma ferramenta (meta abaixo de 60% violada); 122 erros, cerca de 9M de contexto desperdiçado; a sessão principal responde por 98% do custo.
- **Ao dono (o que fica aberto):** a peça `condutor` do OpenCode e a SKILL.md:156 (Emenda 5); levar o catálogo de erros de montagem aos projetos (maquina.json); a trava mecânica da aprovação (um PreToolUse; hoje só a regra na skill e o teste); checagem do validador para as classes sem checagem do catálogo; o 051226-4 e o 051226-6 reprovam no validador conjunto (23 e 29 FALHA) porque a ordem deles só existe em prosa: pedem a linha `depois:` formal, como o 051226-7; a tag do CHANGELOG v1.5.0 (o `pode-sair` recusa por `CHANGELOG.md:44`); o `.claude/` local defasado (`python3 manutencao/ligar-no-kit.py`) e o `core.hooksPath` não ligado (os commits saíram sem os rodapés `Plano:` e `Frente:`); o CI das três células só se confere depois de um push, que não houve; o ATUALIZAR.md e instalador/remocao.py não conhecem `aposentadas`; a trava-frente barra a mais em `grep -rn prumo-frente ... > /tmp/out.txt` (decisão registrada na Conferência); os prompts das frentes ainda dizem T-914, T-918, T-928 e T-929 abertas e o pode-sair inexistente, e mudar o texto muda o hash.

### Frente 1

### Frente 2
