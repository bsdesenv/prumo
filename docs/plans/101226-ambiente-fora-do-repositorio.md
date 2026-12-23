# Onde mora o ambiente de IA: quatro cenários por projeto

> 10/12/2026 · kit `prumo` · parecer · status: decidido em 14/12/2026: aprovado pelo dono ("vamos implementar"); a F1 é o plano 141226-2-ambiente-f1-escolha-por-grupo · devs: 1 ·
> Nasce dos pedidos do dono em 10/12/2026: os planos do kit não devem ficar no repositório público; quem instala o prumo num projeto da instituição (GitLab, GitHub, Bitbucket, Gitea, servidor próprio: qualquer forja) pode não querer nada do ambiente lá e versioná-lo num repositório privado à parte, inclusive com dois devs em frentes; e a escolha é por projeto, flexível, numa tela de linguagem clara. O dono pediu análise de engenheiro de framework de SDD e juízes Opus em tudo que for proposto.
> depois: 091226-qualidade-estrutural (pedido do dono em 10/12/2026: ele mexe no instalador, no atualizar e no remover, que a F1 também toca; os planos das fases se escrevem e conferem as linhas citadas depois que ele fechar; o 091226 fechou em 13/12/2026, e a espera está cumprida) ·
> Parecer, sem grafo. Cada fase vira um plano próprio depois da aprovação do dono.

## Decisões do dono

- **Não reescrever o histórico público do kit** (10/12/2026). O `gitHead` e a proveniência do npm e as runs do Actions continuam apontando para os commits antigos; quem instalou pelo clone ficaria preso no `git pull --ff-only` (ATUALIZAR.md:38); o histórico foi varrido em 08/12. A separação vale daqui para frente.
- **A 1.6.0 não espera este trabalho** (`ad24219`, sai pelo processo dela).
- **A escolha é por projeto, na instalação, e muda depois pela atualização.** Nenhum cenário é o certo para todos: o kit é público, e cada projeto tem a sua política.
- **O caso guia é o de dois devs numa instituição:** o código na forja da instituição (GitLab é só o exemplo; vale qualquer outra, ou só um servidor git), o ambiente num repositório privado compartilhado em outro servidor (GitHub, por exemplo), e o trabalho em frentes lendo o mesmo estado.
- **Correções do dono em 14/12/2026 (a segunda rodada de leitura):**
  - **Tudo o que o prumo gera na raiz do projeto é do ambiente e, se o usuário escolher, não anda com o código:** `spec/`, `docs/plans/`, `.claude/`, `.opencode/`, `CLAUDE.md`, `AGENTS.md`, `.mcp.json`, `opencode.json` e o que a instalação passar a criar. A lista vem do instalador (`kit.json`), não de uma lista fixa deste plano. Para cada grupo o usuário escolhe o destino: **vai com o projeto, fica só na máquina, ou vai a um repositório à parte**. Os quatro cenários são **atalhos** dessa escolha, e a pergunta única da tela é o atalho; as opções por grupo ficam por baixo, para quem ajusta.
  - **O código não é só do GitLab:** o desenho não pressupõe forja nem `gh`/`glab`. O núcleo usa só git; o adaptador de forja é opcional, e sem ele o CI sai "indisponível".
  - **A premissa "o ambiente só se grava depois do código" estava errada.** Na concepção do plano os devs compartilham plano, spec e grafo antes de existir uma linha de código; o ambiente sobe primeiro, e é dele que as frentes partem. Só o que **aponta para o código** (estado `enviada`, sha, MR, mapa `T-NNN → sha`) espera o fato.
  - **Nenhuma ligação forte entre o código e a frente, nenhum portão que possa travar o dev:** a divergência entre os dois vira alerta, nunca bloqueio. A retenção do push proposta numa rodada anterior (um portão novo e o `--seguir`) saiu do desenho; o `frentes.sh dono` de hoje (a consulta de dono de arquivo, `dono.sh`) fica como está.
- **Decisões de 14/12/2026:**
  - **Os quatro atalhos** dos pontos abertos (item 1) valem: o cenário 1 junto com o código; o 2, a spec junto e o resto só nesta máquina; o 3, nada junto, só nesta máquina; o 4, nada junto, num repositório à parte. Os nomes da QF-001 valem.
  - **A ordem é F1 → F2 → F3 → F4** (QF-002), e o remoto do repositório à parte nasce vazio, com aviso ao escolher e a cada envio (QF-003).
  - **Os pontos abertos seguem pelo caminho completo:** as propostas entram no desenho e uma nova rodada de juízes (Opus) as confere antes da aprovação. Sem pressa; o profissional vem antes do rápido.
  - **A integração entre dois repositórios é o ponto mais crítico** (ponto 3): o código num repositório e servidor, o ambiente noutro, que pode estar em outro servidor ou em nenhum. O desenho precisa ser pensado e eficaz, e é desenhado a fundo antes da rodada de juízes (seção "A integração entre os dois repositórios").

## Os quatro cenários

| Cenário | Onde mora o ambiente | Para quem |
|---|---|---|
| **1. Junto com o código** | No repositório do projeto, versionado | Projeto pessoal ou público em que o ambiente faz parte do projeto; é comum e normal |
| **2. A spec junto, o resto só nesta máquina** | A spec no repositório; planos, estado e `.claude/` na pasta do projeto, fora do git (é o recomendado de hoje) | Projeto em que a spec é parte do código e o processo não deve aparecer |
| **3. Só nesta máquina** | Na pasta do projeto, fora do git, sem histórico | Experimentar; quem não quer nada no repositório e não precisa de histórico |
| **4. Num repositório à parte** | Na pasta do projeto, invisível ao git dele, versionado num repositório separado (privado, só seu ou da equipe) | A instituição que tem o seu servidor de código, seja qual for; o projeto público que não expõe o processo (o próprio prumo) |

**A tela.** As duas perguntas técnicas de hoje (`ignorar`: maquina, time, nao; `versionar`: nenhum, spec, docs, ambos) dão lugar a uma pergunta só: "Onde fica o ambiente de IA deste projeto?". Embaixo de cada resposta, em linguagem simples: o que entra nos commits, o que a equipe vê, se serve para frentes com outro dev e, no cenário 4, o aviso de política (abaixo). As opções técnicas continuam por baixo, para quem ajusta à mão: para cada grupo do que o prumo gera (a spec, os planos, a configuração do agente, os arquivos de instrução), o destino é um de três: com o projeto, só nesta máquina, ou no repositório à parte.

**Quem já instalou.** Nada muda sozinho: o `kit.json` de hoje se lê como o cenário equivalente. Trocar depois é um comando que mostra antes o que vai acontecer. Por exemplo, do 1 para o 3 os arquivos saem do índice, e esse commit aparece no histórico do projeto.

## O caso guia: dois devs, o código numa forja e o ambiente noutra

| | Código | Ambiente (spec, planos, estado, `.claude/`) |
|---|---|---|
| Onde mora | A forja da instituição (GitLab, GitHub, Bitbucket, outra) | Um repositório privado da equipe, em qualquer servidor git |
| O que o git vê | Só o código; o ambiente fica no `.git/info/exclude` | Só o ambiente, pelo repositório sobreposto |
| Fluxo | Branch, MR e merge, como a instituição já trabalha | `prumo ambiente receber` e `enviar`; o plano, as frentes e o registro circulam aqui |

Um segundo dev clona o projeto da forja, roda `prumo ambiente clonar <url>` dentro dele, diz qual frente assume ("sou a frente N") e o `assumir` lê e grava o plano no repositório do ambiente. A frente não é fixa do dev: ele a escolhe na hora, plano a plano (hoje a 2, amanhã a 1, a 3 ou a 7), e o `assumir` só recusa a que outro dev já tomou naquele plano. Nada no ambiente guarda "este dev é a frente N".

## O que o kit já faz (levantamento e juízes de 10/12/2026)

- `ignorar=maquina` grava `spec/`, `.claude`, `.opencode`, `CLAUDE.md`, `AGENTS.md`, `.mcp.json` e `opencode.json` no `.git/info/exclude`, que é local (`instalador/git.py:69-79`).
- A trava liga `core.hooksPath=spec/_fontes/hooks` no `.git/config` local, e o `pre-commit` barra no stage o que está em `NAO_VERSIONAR` (`pecas/hooks/pre-commit:30-38`). O instalador não desliga hook da empresa: com hook em `.git/hooks` ou outro `core.hooksPath`, ele recusa e manda mover (`instalador/git.py:224-234`).
- O `atualizar.py` não usa o git do projeto, só o `spec/_fontes/kit.json` (`atualizar.py:208-211`). A memória e os backups ficam fora do projeto.
- O repositório sobreposto foi provado em teste pelo juiz de coerência: com o git-dir fora e `core.worktree` no projeto, a raiz do projeto, o validador, a trava de aprovação, a statusline e o `verificar-entrega` ficam iguais.

## Os buracos (todos conferidos pelos juízes)

1. **`docs/` inteira vai ao `.gitignore`**, que a pessoa commita, mesmo no modo `maquina` (`git.py:79`; DOCUMENTACAO.md:374-376 e :1731). **E a trava barra `docs/` inteira** (`pre-commit:38`): ela recusa o commit da documentação real da empresa e empurra o dev para o `--no-verify`.
2. **A mensagem de commit leva o processo:** os trailers `Plano:` e `Frente:` (o `T-NNN` no assunto, `trailer.sh:55` e `:112`), o `Spec-OK: <motivo>` que o `spec-acompanha` pede quando a spec não está no git (`spec-acompanha:195-200`), o `Doc-OK:`, e o `T-NNN` no cabeçalho ou no corpo (convencoes.md:136 e :204; SKILL.md:143). Também ficam expostos o título e a descrição da MR, que o agente redige.
3. **O `assumir` envia o plano com o `dev_<n>` à `INTEG` do remoto do projeto** (`assumir.sh:622`), e a etapa envia o branch da frente (`prompts.sh:176-177`); o branch nasce só local (`assumir.sh:654`).
4. **As frentes exigem o plano no repositório do projeto** (`assumir.sh:517-521`, `registro.sh:142`, `prompts.sh:310-312`, `pode-sair.sh:90`).
5. **Não há como versionar o ambiente fora do projeto.**
6. **Com o plano fora do git do projeto, duas medidas zeram em silêncio:**
   - a checagem de linha citada que mudou depois do plano: `verificar-plano.sh:516-528` usa o hash do plano no git do código; com o plano noutro repositório, dá `Invalid revision range`, e o erro vai ao `/dev/null`;
   - o retrabalho por executor do medidor, que acha as tarefas pelo `T-NNN` no `git log` do projeto (`medir-consumo.py:793`, `:827`, `:869`).
7. **A guarda depende do `core.hooksPath`, que some em silêncio.** Num worktree ligado não existe `spec/`, e o hook não roda. Depois de o `npm install` da empresa rodar o `prepare` do husky, o `hooksPath` passa a ser `.husky/_`. Os dois casos foram provados em teste: o commit passou.
8. **Um worktree novo não traz o ambiente ignorado.** Já é assim hoje no `maquina` e no `time`; o sobreposto, com um `core.worktree` só, também não o cobre.

## O que o mercado e as ferramentas dizem (pesquisa de 10/12/2026)

- **As ferramentas de SDD commitam por padrão** (Spec Kit, Kiro). Quem não quer isso recorre a `.gitignore`, a `git rm --cached` ou a um repositório de planejamento à parte. Nenhuma oferece isso como produto.
- **O Specwright tem uma proposta aberta de "stealth mode"** (issue #42, outubro de 2026, não implementada), com as mesmas dúvidas: `info/exclude` em vez de `.gitignore`, os commits de evidência e os trailers, a instrução que não pode ir num `CLAUDE.md` versionado, a guarda antes do push e o repositório de planejamento separado. Este parecer responde a todas.
- **O Claude Code exige o ambiente dentro da pasta do projeto.** O `--add-dir` não carrega hooks, e o `CLAUDE_CONFIG_DIR` só muda a pasta do usuário. Como o prumo depende de hooks, o ambiente fica fisicamente no projeto, invisível ao git dele.
- **O git já tem o mecanismo**, o repositório sobreposto (o padrão dos dotfiles e do vcsh): o git-dir fora, `core.worktree` no projeto, `status.showUntrackedFiles=no`.

### As alternativas pesadas (juiz de direção)

| Alternativa | Por que cai |
|---|---|
| Link simbólico para uma pasta fora | `pwd -P` e realpath quebram a raiz; no Windows pede modo dev |
| Worktree do git ou branch órfão | Objetos e refs ficam no `.git` da empresa; um `push --all` os envia |
| Submódulo não registrado ou repositório irmão | Põe um `.git` aninhado no projeto, o defeito que reprovou o plano anterior |
| sparse-checkout ou skip-worktree | Só servem para arquivo rastreado |
| `--add-dir` | Sem hooks |
| vcsh | É o mesmo padrão, com uma dependência externa |
| yadm | Só serve ao `$HOME` |
| chezmoi | Copia com `apply`, e a cópia se desencontra da fonte |
| Exportar o público a partir de um privado (Copybara), para o kit | Reescreve SHAs, corta o `gitHead` e a proveniência, e é pipeline demais para uma pasta |

## O desenho

### Cenário 3 (e a base do 4): nada no repositório do projeto

- **O exclude completo:** tudo do ambiente vai ao `.git/info/exclude`, com `docs/plans/` e não `docs/`. O `.gitignore` não é tocado. Ele fica no diretório git comum, então vale para todo worktree.
- **A trava barra `docs/plans/`, não `docs/`**, no `NAO_VERSIONAR` (pelo `kit.json`).
- **A mensagem neutra:** a guarda recusa todo trailer do kit (`Plano:`, `Frente:`, `Spec-OK:`, `Doc-OK:`) e o `T-NNN` em qualquer parte da mensagem. O escape do `spec-acompanha` e o vínculo da tarefa com o commit vão ao registro do lado do ambiente. Uma regra ao agente cobre o título e a descrição da MR e o nome do branch.
- **O branch de frente tem prefixo configurável** (padrão neutro, ou a convenção da instituição).
- **A guarda em duas camadas:** o hook local, e a mesma regra no safety-net, para o commit e o push que o agente faz no modo discreto. Assim ela vale com o hook trocado pelo husky ou num worktree (o padrão da cópia do kit, `safety-net.sh:1101`). Um aviso no fim da resposta diz quando o `hooksPath` não é o do kit.
- **A doc avisa** que `git clean -x` e `git stash -a` apagam ou recolhem o ambiente ignorado, e que um worktree novo não o traz.

### Cenário 4: o repositório à parte

- **O sobreposto fica fora do projeto** (ex.: `~/.prumo/ambientes/<projeto>.git`), sem nenhum `.git` dentro da pasta do projeto. A raiz que o validador e a trava acham não muda (provado).
- **O comando:** `prumo ambiente iniciar | clonar | estado | salvar | enviar | receber`. Ele sempre passa `--git-dir` e `--work-tree` e aceita qualquer remoto (GitHub, GitLab, outro) ou nenhum. O `receber` só avança quando o avanço rápido é possível e nunca envia; com divergência ou árvore suja nos arquivos do ambiente, pára e mostra os dois lados (o uso nas frentes, F4, está no passo 2 do caminho do trabalho).
- **A barreira mora no próprio sobreposto, não só no comando:**
  - o `info/exclude` dele é `/*` mais as negações da lista do ambiente (provado em teste: só o ambiente entra);
  - um `pre-commit` e um `pre-push` no git-dir dele recusam caminho fora da lista;
  - o `.claude/settings.local.json` sai da lista.
- **O `enviar` passa por uma varredura de segredo e de termo**, com um varredor novo de segredo e de termo (o `safety-net.sh:790` é o juiz do `git grep`, não varre conteúdo; ver "O envio do ambiente é a saída de dado"): `.mcp.json` e `opencode.json` costumam levar token. A cada envio, ele diz o host e o que vai.
- **A ponte entre os dois repositórios:**
  - cada commit do ambiente grava o `HEAD` do código naquele momento;
  - o validador compara a linha citada a partir desse `HEAD`, não do hash do plano;
  - o medidor lê o mapa `T-NNN → commit do código` do lado do ambiente;
  - um teste reprova o resultado calado (o `mudou=0` de hoje).
- **As frentes:**
  - `assumir`, `registro`, `prompts` e `pode-sair` perguntam a uma regra só onde o plano está versionado (no projeto ou no sobreposto);
  - buscam os dois remotos, e um remoto fora do ar não pode deixar estado pela metade;
  - `spec/estado.md` e o README do plano, que são comuns, ganham regra de conflito.

### O cuidado institucional

O plano e a spec descrevem o código da instituição: caminhos, regras de negócio, decisões. Pô-los num repositório externo é saída de dado, e a decisão é da equipe. O kit não esconde isso:

- no cenário 4, o padrão é sem remoto;
- escolher um remoto mostra o aviso em linguagem simples;
- cada `enviar` repete o host e o que vai.

### Para o próprio kit (cenário 4)

- **O que sai:** os planos saem do índice público, e o link público para plano (`DOCUMENTACAO.md:1990`) também. A árvore de `DOCUMENTACAO.md:2143` é revista.
- **Os commits:** os assuntos de commit do kit ficam neutros daqui para frente; hoje 124 dos últimos 200 citam plano ou `T-NNN`.
- **Os testes que leem `docs/plans`** (`indice-planos.test.py:53`, `doc-comandos.test.py:48-56`, `arquitetura.test.py:56`) passam a usar fixture ou a pular de forma declarada, para o CI público ficar verde.
- **A outra máquina:** o `git pull` que tira os planos do índice os apaga da árvore (provado em teste). Antes do pull, os planos vão ao sobreposto; o pull vem depois; o `git stash` não serve.
- **O que fica público** foi inventariado e fica: `manutencao/`, `tests/`, `.github/`, `.githooks/`, `docs/LEIA-ME.md`, `docs/site/` e o `CLAUDE.md` da raiz (instrução de manutenção, sem dado pessoal). O `git grep` por caminho de máquina, e-mail, ticket e usuário não acha dado real fora de `docs/plans`.

## A integração entre os dois repositórios (desenho de 14/12/2026, corrigido pela rodada de juízes do mesmo dia)

**O defeito de hoje.** Todo o mecanismo de frentes usa `origin/<INTEG>` como um canal só, para duas coisas diferentes: o código (a faixa, o CI, o push da etapa, o branch da frente) e o estado (plano, README, `dev_<n>`, comunicados). O levantamento de 14/12 achou os pontos agrupados na tabela abaixo (`assumir.sh:170-654`, `comunicados.sh:295-300`, `faixa.sh:42-46`, `ci.sh:145-147`, `registro.sh:143-144`, `prompts.sh:166-177`, `SKILL.md:136-161`, `etapa.md:48`). Com o código num servidor e o ambiente noutro, são dois canais, e o kit precisa nomeá-los.

**O princípio: dois fluxos independentes, sem trava entre eles.**
- **A concepção** (plano, spec, grafo, frentes, `dev_<n>`, comunicados, prompts) vive só no ambiente e sobe a qualquer hora, **antes de existir uma linha de código**. É dela que os devs partem para implementar. Nada do código a espera nem a condiciona, e o `prumo ambiente salvar` e `enviar` valem sem commit algum no projeto.
- **A afirmação sobre o código** (estado `enviada`, o sha, o endereço do branch e do MR, o mapa `T-NNN → sha`) só se grava depois do fato que ela afirma, porque aponta para um commit que precisa existir. Se o envio ao ambiente falha, esses campos ficam atrás do código, e o `enviar` repete.
- **Nenhum fluxo trava o outro.** A divergência entre os dois (sha que sumiu, dono que mudou, MR fechado) vira **alerta** no `estado` e no aviso do fim da resposta, nunca um portão que impeça commit, push ou etapa. As paradas que sobram são de dado, dentro do ambiente: o refaz que mostra os dois lados quando dois devs gravam o mesmo arquivo, e a varredura do `enviar`. Existem também as **paradas declaradas do dono**, que já são de hoje e não ligam os dois fluxos: o `pode-sair` no fechamento do plano (passo 7) e a etapa que depende de código ainda não integrado (abaixo). Elas param o fechamento ou aquela etapa, nunca a concepção nem o trabalho de outra frente; com o código inalcançável, o `pode-sair` diz "não conferido" e o dono decide, em vez de reprovar. A única recusa por falha de servidor é a do `assumir`, o ponto de coordenação em que dois devs não tomam a mesma frente.

**Quem serve a dois devs.** Só os cenários 1 e 4. Nos cenários 2 e 3 o plano não é versionado, e o `assumir` recusa ("a pasta do plano precisa ser versionada", `assumir.sh:517-521`): o canal do ambiente é "nenhum", e as frentes recusam com o motivo, na tela da instalação e no `assumir`. A tela diz isso na linguagem simples.

### Os dois canais, numa regra só

| | Canal do código | Canal do ambiente |
|---|---|---|
| Repositório | O do projeto, em qualquer forja | No cenário 4, o sobreposto. No cenário 1, o mesmo do código (comportamento de hoje) |
| Remoto e ramo | `origin` e `integracao:` | `ambiente` e `ambiente_integracao:` (padrão `main`) |
| O que passa | Commits, branch da frente, MR, CI, tag, CHANGELOG | Plano, README, `dev_<n>`, comunicados, `spec/estado.md`, o mapa `T-NNN → sha`, a ponte |
| Como entra | Por MR, no ritmo da instituição | Direto, sem MR, só avanço (sem force) |

A guarda que recusa gravar plano quando a `integracao:` é `main` ou `master` (`assumir.sh:567-572`) vale só ao canal do código. O ramo do ambiente é de avanço-só, e a guarda não o alcança.

Uma função só (`comum.sh`, nasce na F4) responde "onde está o plano e o estado?": devolve o git, o remoto e o ramo do canal do ambiente. A prova de que o cenário 1 fica byte a byte como hoje é a das frentes na F4 (o teste da F1 cobre hooks, `kit.json` e ignore, não as frentes).

**Cada ponto do levantamento, com o canal e o ramo que lê:**

| Ponto | No cenário 4 passa a ler |
|---|---|
| `assumir.sh:170, 183, 246, 310, 371, 606, 622` (fetch, plano, dono, prompt, gravação do `dev_<n>`) | Ambiente: o remoto e o ramo do ambiente |
| `assumir.sh:654` (base do branch da frente) | Código: `origin/<INTEG>` |
| `comunicados.sh:295, 300` | Ambiente para gravar e ler; a base `@<sha>` vem do código (`merge-base`) e é **opcional**: sem a ref `origin/<INTEG>` (código fora ou projeto ainda sem commit), o comunicado cita a seção pelo nome e grava mesmo assim |
| `registro.sh:143-144`, `prompts.sh:166, 175` (dono, próxima tarefa, comunicados) | Ambiente |
| `prompts.sh:176-177`, `SKILL.md:138-140`, `etapa.md:48` (push da etapa) | Código: o branch da frente, nunca a `INTEG` |
| `faixa.sh:42-46`, `ci.sh:143-147` ("enviado" e faixa) | Código: o branch da frente no `origin`, não a `INTEG`. Sem a ref `origin/<INTEG>`, a faixa sai **alerta** ("faixa não conferida", saída 0) em vez do `escreva integracao:` com saída 1 de hoje, que o `pode-sair` (`:167-178`) trocaria por reprovação. Hoje `ci: não enviado` acusa o `HEAD` fora de `origin/<INTEG>`, e a frente nunca vai à `INTEG` |
| `pode-sair.sh:131-147` (CHANGELOG × tag; **não usa `origin`**) | Código para a tag e o CHANGELOG; mais a conferência dos shas declarados integrados (passo 7) |

O desenho parte do modo `@pr@` que já existe (`prompts.sh:177, :184, :269`, escolhido por `INTEG` `main` ou `master`): a frente é enviada como branch próprio, e o dev abre o PR.

### O caminho do trabalho de uma frente (cenário 4)

1. **`assumir`** roda o `receber` do ambiente (onde moram o plano e o dono de cada frente) e só então grava o `dev_<n>` e o prompt no ambiente e envia (com as 3 tentativas de hoje). Se o servidor do ambiente falha, recusa sem gravar nada e diz o motivo. **Não exige o código:** com o servidor do código fora, grava a frente e avisa, e o branch local nasce na primeira etapa que achar o `origin/<INTEG>`; com o código, o branch nasce **local**, de `origin/<INTEG>`, e nada vai ao servidor do código. A checagem de árvore limpa do `assumir` (`assumir.sh:509-512`) passa a valer **só quando ele vai criar esse branch** (o checkout); para gravar a frente no ambiente não importa se o código tem mudança solta. Sem remoto do ambiente, o `assumir` do primeiro dev grava no sobreposto local; o do segundo dev recusa, com a instrução de configurar o remoto.
2. **A etapa** começa buscando o `origin` do código e **depois** rodando o `receber` do ambiente, sozinho, antes de ler o plano e os comunicados (nessa ordem, para o ambiente recebido não trazer sha que o `origin` local ainda não tem). O que o outro dev gravou aparece cedo.
   - O `receber` **só avança quando o avanço rápido é possível** e não envia nada. Com divergência (commit local não enviado e remoto à frente) ou árvore suja nos arquivos do ambiente, não mexe no local e avisa os dois lados; **a etapa segue com o que há**, e o `enviar` resolve a divergência depois, num worktree temporário (como o `assumir.sh:178-183`), para um rebase com conflito não deixar marcas na pasta do dev. Depois do push do refaz (a corrida de `assumir.sh:622-633`), o `enviar` move o ramo local para a ponta enviada, só com a árvore limpa nos arquivos do ambiente.
   - Com o servidor do ambiente fora ou sem remoto, o `receber` avisa e a etapa trabalha com o que há. **Nada é retido:** nem o commit, nem o push do branch da frente. O aviso diz que o dono da frente não foi confirmado desde a última vez (o dono é lido da ref local, `registro.sh:190-195`), e o `receber` seguinte mostra, como alerta, se alguém tomou a frente por `--de`. O que se faz com o alerta é conversa entre os devs, não portão do kit.
   - No cenário 1 o `receber` é o `git fetch` de hoje, sem `git pull` no branch da frente, e mora dentro dos scripts que já buscam (`buscar()` do `assumir.sh:169` e `comunicados.sh:295`), não no molde do prompt: os prompts gerados (`prompts.sh:175`) não mudam.
   - Depois, a etapa commita no branch da frente (mensagem neutra). O `post-commit` grava `T-NNN → sha` num mapa **local** pendente (`.git/prumo/`, sem histórico), e o `post-rewrite` o atualiza quando um rebase ou um amend troca os shas. Ao fim: `faixa` e `ci` contra o branch da frente; `git push origin <prefixo>/<frente>` ao servidor do código. **Nunca** à `INTEG`.
   - O rebase da etapa sobre a `INTEG` reescreve o que ainda não entrou, e o push seguinte seria rejeitado (provado). Vale `--force-with-lease=<branch>:<sha gravado no envio anterior>`, **só no branch da própria frente**; a regra "nunca force" (`prompts.sh:176`) fica para a `INTEG` e para o remoto do ambiente. A alternativa, um branch novo por MR, fica para quem a instituição exigir.
3. **Só depois do push do código**, a etapa grava no ambiente o que aponta para ele (o estado `enviada`, com o sha do código, o endereço do branch e o mapa pendente), e envia ao remoto do ambiente.
4. **O MR** é aberto pelo dev (o agente não abre nem funde o MR da integração: regra ao agente e trava de acidente, abaixo). O ambiente passa a `em revisão`, com o endereço do MR quando houver.
5. **A integração** é confirmada, nunca presumida. A ordem da prova, contra a ponta gravada no passo 3 (não contra a ponta atual da frente, que pode ter andado depois do merge):
   - `merge-base --is-ancestor` (merge commit e avanço rápido);
   - `git cherry` com todas as linhas `-` (rebase-merge);
   - o **patch-id** do diff acumulado da frente contra cada commit novo da `INTEG` (squash; provado que casa mesmo quando outro dev mexeu nos mesmos arquivos depois, onde a comparação por conteúdo cai em "não confirmada");
   - o sha do MR, pelo adaptador da forja, se houver;
   - só então "**não confirmada**", e o dev declara (`frentes.sh integrada <frente> <sha>`). Desconhecido nunca vira integrado.
6. **Depois do squash**, o mapa troca os commits da faixa pelo sha do merge, e o branch da frente se refaz com `rebase --onto origin/<INTEG> <última ponta integrada>`, sem duplicar o que já entrou. O que se envia depois do merge vai num MR novo.
7. **A tag e o CHANGELOG** ficam no código. A ponte leva a tag ao ambiente, e o `pode-sair` confere que cada sha declarado integrado está mesmo no `origin/<INTEG>` do código; o que não está reprova o fechamento (parada do dono, declarada acima), e o que não deu para conferir sai como "não conferido".

**Um MR por frente de cada vez, com as etapas empilhadas no mesmo branch** (o que `prompts.sh:178` já faz com a dependência ainda não integrada). A etapa que depende de código não integrado pára (parada declarada, é do dono); as de faixa disjunta seguem empilhadas. Os juízes confirmaram a recomendação, condicionada ao `--force-with-lease` do passo 2.

### A ponte, amarrada nas duas pontas

- Cada commit do ambiente grava `Codigo-HEAD`, o `origin` do código **normalizado** (sem usuário e senha, sem porta e sem consulta: uma URL com credencial embutida nunca entra) e a `INTEG`.
- Os campos da ponte são **opcionais**: projeto sem commit ou sem `origin` (concepção antes do código) grava vazio, que quer dizer "sem código ainda", e o `ambiente salvar` e `enviar` não falham por isso (`rev-parse HEAD` e `remote get-url origin` falham nesse caso, provado).
- No `clonar`, o ambiente recusa se o `origin` do projeto não for o que ele guardou **quando os dois lados existem** (o segundo dev com o ambiente errado); se um dos dois está vazio, só avisa, para a concepção salva sem `origin` não travar quem clona depois.
- O `estado` mostra a divergência: afirmação do ambiente que o código não confirma (sha que sumiu depois de force-push, MR fechado sem merge) aparece em alerta, não em silêncio. Quem lê o mapa e acha tarefa sem entrada avisa, em vez de zerar calado.
- O mapa não depende só do `hooksPath`: o `post-commit` e o `post-rewrite` somem junto com ele (buraco 7). Por isso o medidor e o `pode-sair` também reencontram a tarefa pelo patch-id, e dizem quando não acharam.

### Quando uma das pontas falha

| Falha | O que acontece |
|---|---|
| Servidor do código fora, no `assumir` | Grava a frente no ambiente e avisa; o branch local nasce na primeira etapa com o código buscado. Nada trava |
| Servidor do código fora, no push da etapa | O commit fica local e a etapa diz que o push não foi; o estado `enviada` não é gravado. O ambiente segue recebendo e enviando a concepção |
| Servidor do ambiente fora, ao gravar a etapa | O commit fica no sobreposto local, "N commits não enviados" no aviso do fim da resposta; o `enviar` repete. Só os campos que apontam para o código ficam atrás dele; o plano e o resto seguem |
| Servidor do ambiente fora, no começo da etapa | A etapa trabalha com o que há, e nada é retido: commit, push e etapa seguem. O aviso diz que o dono da frente não foi confirmado, e o `receber` seguinte mostra se alguém tomou a frente |
| Servidor do ambiente fora, no `assumir` | O `assumir` recusa e diz o motivo, sem estado pela metade: é a única recusa por falha de servidor, porque é onde dois devs não tomam a mesma frente |
| Dois devs enviam ao ambiente ao mesmo tempo | O avanço é rejeitado, o kit refaz sobre o remoto e tenta de novo (3 vezes). O refaz **pára e mostra os dois lados** quando o remoto toca arquivo da frente local (`dev_<n>`, estado, prompt) ou o `info/attributes` |
| Force-push no código (sha da ponte sumiu) | A ponte cai para `git cherry` e patch-id, e avisa |
| MR fechado sem merge | Estado `recusada`; a tarefa reabre |
| Ambiente sem remoto (padrão do QF-003) | Serve a um dev. O `assumir` do segundo dev recusa |

**O conflito no estado comum** se evita em vez de se resolver, e sem `merge=union`. O arquivo do plano é comum, e uma fusão por união juntaria `dev_2: rui` e `dev_2: ana` em silêncio (provado). Então:
- cada frente tem o seu arquivo de comunicados (`<plano>/frente-<n>/comunicados.md`), com um escritor só, e não há nada para fundir;
- o `dev_<n>` é escrito só pelo `assumir` da frente, e uma colisão no cabeçalho é conflito de verdade: o kit pára e mostra os dois lados, sem escolher;
- se algum atributo de fusão for preciso, ele vai no `info/attributes` do git-dir do sobreposto, que não é versionado, e nunca num `.gitattributes` da raiz do projeto.

O "um escritor só" é convenção do kit, não guarda do git (o remoto do ambiente recebe push direto): por isso o `pode-sair` e o `estado` conferem a afirmação contra o código, e o refaz que pára é a rede de proteção.

### A forja

Um adaptador (`gh`, `glab`, nenhum) responde a três perguntas: abrir MR, estado do MR e estado do CI. Hoje só há `gh run list` (`ci.sh:205`). Sem adaptador, o CI sai "indisponível" (dito, nunca "verde"). O `pode-sair` hoje só aceita `ci: verde (` e `ci: sem CI` (`pode-sair.sh:156-163`) e passa a aceitar `ci: indisponível`, como parada do dono ("sem prova de CI"), não como recusa cega.

**A trava só barra acidente.** O próprio `safety-net.sh:1251` declara o limite, e foi provado: na cópia do kit, `git push --no-verify` sai 2, mas um alias, um script ou um `subprocess` com o mesmo push saem 0; e em projeto a trava de push devolve nada (`safety-net.sh:1128`). Por isso:
- o desenho não apoia a barreira no safety-net. A barreira real é o `ambiente enviar` (abaixo);
- a trava ganha, no contexto de projeto, as regras que só soma: fundir e aprovar MR (`gh pr merge`, `gh pr review --approve`, `glab mr merge`, `glab mr approve`), a api de escrita do `glab` (`glab api -X POST|PUT|DELETE`) e o push ao remoto do ambiente fora do `enviar`. Hoje a proteção do `gh api` só vale na cópia do kit (`safety-net.sh:1071, :1167`). Mutação e juiz, como no resto da trava;
- "o agente não abre nem funde o MR da integração" é regra ao agente, mais a trava de acidente. O título e a descrição do MR e o nome do branch também são regra ao agente; só a mensagem do commit tem guarda real (`commit-msg`).

### O envio do ambiente é a saída de dado

- **A barreira está no comando, não só no gancho.** O gancho `pre-push` do git-dir do sobreposto sozinho cai com um `core.hooksPath` global do dev ou com `-c core.hooksPath=/nada` (provado: o commit chega ao servidor). Por isso o `enviar` e o `salvar` forçam `-c core.hooksPath=<git-dir>/hooks` e **rodam a varredura no próprio comando, antes do push**. O `estado` avisa quando há `hooksPath` global.
- **A varredura é nova.** O `safety-net.sh:790` é o juiz de arquivo intocável do `git grep`; não varre conteúdo, e a lista de termos hoje vive só em `manutencao/`. O parecer prevê um varredor de segredo e de termo para projetos, que olha os arquivos, **as mensagens e os trailers** dos commits do ambiente. A lista de termos do projeto é do dev.
- **O aviso de cada envio** diz o host, o que vai e os metadados da ponte: host interno, grupo e projeto do código, endereço do branch e do MR. A saída de dado fica nomeada, não implícita.

### Como se prova (F4)

Dois repositórios "servidor" locais (como o `trava-frente.test.py:282-291` já faz com um), um simulando a forja do código (sem `gh` nem `glab`: só git) e outro o ambiente, e um adaptador de forja de mentira. Os casos: o `receber` automático no `assumir` e no início da etapa (o dev 1 vê o que o dev 2 gravou), o `receber` fora no `assumir` recusa sem gravar, o `receber` com divergência ou com a árvore suja deixa o local intacto, o ambiente fora com dois devs, em que commit e push do código seguem e só o aviso de dono aparece, a concepção (plano, spec e grafo) gravada, enviada e recebida entre dois devs sem nenhum commit novo no código, o código fora com a concepção seguindo, o refaz do `enviar` que deixa o ramo local na ponta enviada (sem divergência eterna), e no cenário 1 os prompts salvos ficam com o mesmo hash depois da atualização, a ordem do que aponta para o código (o push do código falha: o estado `enviada` não é gravado; o do ambiente falha: o código já está lá e o `enviar` repete), um servidor de código que não é GitLab nem GitHub (só git, sem adaptador), o projeto sem commit e sem `origin` (o `salvar`, o `enviar` e o `clonar` não falham; a faixa sai alerta, o comunicado grava sem `@sha`), o `assumir` com o código sujo gravando a frente, o `pode-sair` com `ci: indisponível`, um grupo "com o projeto" e outro "à parte" no mesmo sobreposto sem versionar nos dois, merge commit, squash (com outro dev mexendo depois nos mesmos arquivos), rebase-merge, rebase da etapa com `--force-with-lease`, MR fechado, servidor do ambiente fora, servidor do código fora, rejeição por corrida de dois devs, colisão no cabeçalho do plano, force-push no código, ambiente errado no `clonar`, `hooksPath` global, e o `enviar` com segredo na mensagem. O cenário de dois devs de hoje (código e ambiente no mesmo repositório) continua com o mesmo resultado.

### O que os juízes responderam às três perguntas

- **Um MR por frente ou por etapa:** um por frente de cada vez, condicionado ao `--force-with-lease` do passo 2.
- **`merge=union` nos comunicados:** não. Um arquivo de comunicados por frente, e o `info/attributes` só se preciso.
- **A prova do squash por conteúdo:** não basta. Vale a ordem do passo 5, com o patch-id antes de "não confirmada".

## Fases (cada uma é um plano, com juízes, numa versão própria)

| Fase | Entrega | Prova de que quem já instalou não sente |
|---|---|---|
| F1 | A pergunta única e os quatro cenários (instalar, `atualizar --escolhas`, remover); o cenário 3 completo: exclude, trava em `docs/plans/`, mensagem neutra, guarda no hook e no safety-net (que só barra acidente), prefixo de branch; o mapa `T-NNN → sha` **local** (`post-commit` e `post-rewrite`, em `.git/prumo/`) | Teste de igualdade: sem o cenário 3, os hooks, o `kit.json` migrado e o ignore saem idênticos aos de hoje, nos três sistemas do CI |
| F2 | O cenário 4: o sobreposto, o comando `ambiente` (com a regra do `receber`: só avanço rápido, nunca envia), as barreiras, o `enviar` que força o `hooksPath` e varre antes do push, a ponte (validador e medidor) e o envio do mapa ao sobreposto | O mesmo teste de igualdade; a ponte reprova o resultado calado |
| F3 | O kit passa a usar o cenário 4: os testes adaptados, a migração das duas máquinas, os commits neutros | Só o repositório do prumo; o CI público verde sem `docs/plans` |
| F4 | As frentes no cenário 4: os dois canais e a função única do `comum.sh`, o `receber` automático no `assumir` e no início da etapa (dentro de `buscar()` e `comunicados.sh:295`), o aviso de dono não confirmado (alerta, nunca portão), o `enviar` com refaz em worktree que move o ramo local à ponta enviada, o `--force-with-lease` da frente, a prova do squash, um arquivo de comunicados por frente, a troca do mapa no squash e no `rebase --onto`, o adaptador de forja | O cenário de 2 devs de hoje com o mesmo resultado; um cenário novo de 2 devs com um servidor só git (sem `gh` nem `glab`) e sobreposto, nos três sistemas |

> 22/12/2026 · por decisão do dono, a F4 é a primeira da versão seguinte à 1.7.0. Para dois devs, a 1.7.0 já leva três coisas ([221226](221226-continue-a-instalacao.md), E30 a E32, em execução): o segundo dev aponta para o ambiente da equipe, o prumo junta o que os dois mudaram, e o assistente recebe no começo da conversa e envia ao fechar a tarefa. Falta os dois dividirem um mesmo plano.

**Ordem recomendada: F1 → F2 → F3 → F4.** O kit adota o cenário 4 antes das frentes. É o primeiro usuário, e acha o defeito antes de quem instala. As frentes, que são o caso guia, vêm por cima de um sobreposto já em uso.

### O cruzamento com o 091226-qualidade-estrutural (levantamento de 10/12/2026)

O 091226 roda antes e escreve 60 arquivos, muitos deles os mesmos destas fases:
- os hooks `pre-commit`, `commit-msg` e `spec-acompanha` (T-1900, T-1920);
- as frentes `assumir`, `registro`, `prompts`, `comunicados` e `comum` (T-1901, T-1902, T-1918 a T-1921);
- o `verificar-plano.sh`, o `medir-consumo.py` e a statusline;
- o `atualizar.py`, com o `main` dividido em fases, inclusive o `--escolhas` (T-1905), e as instâncias que voltam (T-1914);
- o remover (`instalador/remocao.py`, `acoes.py`, T-1916 e T-1917), a tela de escolhas e o `maquina.json`.

Ele não toca a pergunta `ignorar`/`versionar` (`instalador/git.py`), o `.git/info/exclude` nem o `core.hooksPath`. Por isso:
- a ordem é a certa: as fases se apoiam na estrutura que ele deixa (o `--escolhas` em fase própria é onde a troca de cenário entra);
- cada plano de fase se escreve depois que ele fechar, com as linhas citadas reancoradas, como o próprio 091226 faz no D3. As citações deste parecer são do código de 10/12/2026.

## Perguntas ao dono

- **QF-001 — Os nomes que aparecem na tela.** Os rótulos dos quatro cenários e o nome do comando (`prumo ambiente`). Sugestão: "Junto com o código", "Só nesta máquina" e "Num repositório à parte".
- **QF-002 — A ordem.** Recomendado: F1 → F2 → F3 → F4. Alternativa: F4 antes da F3, se dois devs reais forem usar antes.
- **QF-003 — O remoto no cenário 4.** Recomendado: sem remoto por padrão, com o aviso ao escolher e a cada envio. Alternativa: perguntar o remoto na instalação.

## Conferência da versão anterior (plano com `docs/plans` aninhado)

Painel: nenhum juiz (mecânica e texto) · Acima do painel: direção, coerência e execução, segurança — pedido do dono (Opus)
direção · opus · 0 BLOQUEIA, 3 CORRIGE, 3 NOTA
coerência e execução · opus · 0 BLOQUEIA, 6 CORRIGE, 0 NOTA
segurança · opus · 0 BLOQUEIA, 4 CORRIGE, 2 NOTA
Aceitos: todos os CORRIGE.
Rebatidos: nenhum.
Ao dono: a reescrita (decidiu não reescrever); o escopo, que virou este parecer.

## Conferência da primeira versão do parecer

Painel: acima do painel, pedido do dono (Opus): direção, coerência e execução, segurança
direção · opus · 0 BLOQUEIA, 4 CORRIGE, 2 NOTA
coerência e execução · opus · 0 BLOQUEIA, 4 CORRIGE, 2 NOTA
segurança · opus · 0 BLOQUEIA, 5 CORRIGE, 2 NOTA
Aceitos: todos os CORRIGE, incorporados acima (buracos 1, 2, 6, 7 e 8; as barreiras e a varredura do cenário 4 (numeração de hoje); a ponte; os testes e a migração do kit; o teste de igualdade na F1).
Rebatidos: nenhum. A NOTA "a F4 pode ficar sem data" caiu: o dono pôs os dois devs como caso guia.
Ao dono: QF-001 a QF-003.

## Pontos abertos do desenho (do fechamento, com a proposta da sessão)

1. **O mapa das instalações de hoje.** A recomendada (`maquina` com `spec`) não cai em nenhum dos três primeiros cenários da primeira versão deste parecer, nem `maquina` com `docs`/`ambos`, nem `time` com `spec`/`docs`/`ambos`. E a trava barra a config da IA seja qual for o `ignorar`, salvo `liberar` ou trava desligada (`pre-commit:30-38`, `:92-97`).
   - **Proposta:** os cenários são atalhos sobre quatro eixos (ignorar, versionar, trava, liberar), e são quatro: (1) tudo junto com o código; (2) a spec junto e o resto só nesta máquina, que é o recomendado de hoje; (3) nada junto, só nesta máquina; (4) nada junto, num repositório à parte.
   - Toda outra combinação aparece na tela como "Personalizado: <o que vai aonde>" e nunca é regravada.
   - **O destino é por grupo; os quatro eixos são o que o kit grava a partir dele.** Os grupos (a F1 fixa os nomes): **spec** (`spec/`, menos o estado), **planos e estado** (`docs/plans/`, `spec/estado.md`, os `README` e `dev_<n>` das frentes), **configuração do agente** (`.claude/`, `.opencode/`, `.mcp.json`, `opencode.json`) e **instruções** (`CLAUDE.md`, `AGENTS.md`). Cada um vai a um de três destinos: com o projeto, só nesta máquina, ou repositório à parte. Três regras ligam o destino ao mecanismo: (1) as negações do `info/exclude` do sobreposto (`/*` mais `!`) são exatamente os grupos "à parte", e o `pre-commit`/`pre-push` dele recusam o resto (provado: com `/*`, `!/docs/`, `/docs/*`, `!/docs/plans/` e `!/.claude/` entram só `docs/plans/` e `.claude/`); (2) o `info/exclude` do projeto e o `NAO_VERSIONAR` do `pre-commit` (hoje fixo em `pre-commit:30-39`, e pelo `kit.json` daqui para frente) são os grupos "máquina" mais "à parte"; (3) a função única do `comum.sh` responde **por grupo**: onde está "planos e estado" (o canal do ambiente, o do código se o grupo vai com o projeto, ou nenhum se fica na máquina). Um grupo "com o projeto" nunca entra nas negações do sobreposto, para não ficar versionado nos dois repositórios. O cenário 2 é "spec com o projeto; o resto, máquina", e por isso o `spec/estado.md` é do grupo "planos e estado", não da spec.
   - O valor dos quatro eixos por atalho (desenho; a F1 fixa os nomes dos valores no código):

     | Atalho | ignorar | versionar | trava | liberar | Serve a 2 devs |
     |---|---|---|---|---|---|
     | 1. Junto com o código | não | ambos | ligada | sim | sim |
     | 2. Spec junto, o resto na máquina | máquina | spec | ligada | não | não |
     | 3. Só nesta máquina | máquina (exclude completo) | nenhum | ligada | não | não |
     | 4. Repositório à parte | sobreposto (valor novo) | nenhum no projeto | ligada | não | sim |
2. **O vínculo entre tarefa e commit sem mensagem.**
   - **Proposta:** um `post-commit` local lê a tarefa ativa do registro da etapa ou da frente e grava `T-NNN → sha` num mapa **local pendente** em `.git/prumo/`, sem histórico (cenários 3 e 4), e o `post-rewrite` o atualiza quando o rebase ou o amend troca os shas. No cenário 4, o mapa só vai ao sobreposto depois do push do código (a afirmação segue o fato), e a troca no squash é da F4.
   - O medidor, o trailer, o `pode-sair` e o README da frente (`readme.sh:217`, `SKILL.md:114` e `:143`) leem o mapa quando a mensagem é neutra.
   - O mapa local e o teste que reprova o resultado calado entram já na F1, junto com a mensagem neutra. O envio ao sobreposto é da F2, e a troca no squash e no rebase é da F4.
3. **A integração por MR (caso guia).** Hoje a etapa faz `git push origin HEAD:desenv` (`SKILL.md:138`), e o `assumir`, o `registro` e os `comunicados` leem `origin/$INTEG` como um remoto só (`assumir.sh:170, :622`, `registro.sh:143-144`, `comunicados.sh:295-300`). **Desenhada em 14/12/2026:** ver a seção "A integração entre os dois repositórios".
   - **Proposta:** a F4 define a integração por MR: quem abre o MR, a etapa que conta como integrada quando ele entra, um remoto e um `INTEG` por repositório, e a ponte gravando o commit já no `origin` depois do merge.
   - Com squash, o sha do merge entra no mapa no lugar dos commits da faixa.
4. **Quem fecha a fase no cenário 4.** O `pode-sair` mede desde `git describe --tags` e confere o CHANGELOG contra a tag (`pode-sair.sh:5-7`, `:89-90`).
   - **Proposta:** a tag e o CHANGELOG ficam no código. A ponte leva a tag ao ambiente, e o plano se conclui no sobreposto, com o intervalo vindo da tag do código.
5. **A prova de igualdade vira uma matriz.** Para cada combinação de hoje (ignorar × versionar × trava × liberar): instalar, atualizar com o kit novo, e comparar byte a byte o exclude, o `.gitignore`, o `hooksPath`, o `NAO_VERSIONAR` e o `kit.json`.

## Conferência

Painel: acima do painel, pedido do dono (Opus) · fechamento da segunda versão: direção e coerência
fechamento · opus · 0 BLOQUEIA, 6 CORRIGE, 0 NOTA · não fecha
Aceitos: os 6, registrados em "Pontos abertos do desenho", com a proposta.
Rebatidos: nenhum.
Ao dono: pela regra do juiz (o fechamento é um), os pontos abertos vão ao dono, com o caminho: incorporar as propostas e rodar nova rodada (acima do painel, com o ok do dono), ou levá-los aos planos de cada fase, julgados lá.

## Conferência da integração entre os dois repositórios (14/12/2026)

Painel: acima do painel, pedido do dono (Opus): direção, coerência e execução, segurança
direção · opus · 0 BLOQUEIA, 6 CORRIGE, 2 NOTA · não fecha
coerência e execução · opus · 0 BLOQUEIA, 5 CORRIGE, 1 NOTA · não fecha
segurança · opus · 0 BLOQUEIA, 6 CORRIGE, 1 NOTA · não fecha
Aceitos: os 17 CORRIGE, todos com prova, incorporados na seção "A integração entre os dois repositórios", na tabela dos quatro atalhos e nas fases:
- numeração dos cenários (renumerada) e a tabela atalho × eixos (direção e coerência);
- o canal "nenhum" nos cenários 2 e 3, e a prova de igualdade das frentes na F4 (coerência);
- o mapa `T-NNN → sha` local pendente, com `post-rewrite`, e as fases do mapa (coerência e direção);
- a ordem do `assumir` e a linha "código fora no `assumir`" (coerência);
- o canal e o ramo de cada ponto, a guarda de `main`, o modo `@pr@` e o `ci` no branch da frente (coerência e direção);
- o `--force-with-lease` só no branch da frente, o patch-id antes de "não confirmada" e um arquivo de comunicados por frente em vez do `merge=union` (direção e segurança);
- a trava que só barra acidente, o `enviar` que força o `hooksPath` e varre antes do push, o varredor novo, a normalização da ponte e as regras de `gh` e `glab` (segurança).
NOTA aceitas: as citações reancoradas (`pode-sair.sh:131-147` não usa `origin`; `SKILL.md:138`; o buraco 3).
Rebatidos: nenhum.
Fechamento: opus · não fecha · 1 CORRIGE (numeração antiga nas linhas do aviso de política e desta conferência, corrigida; sem outro achado) e 2 NOTA (citações a reancorar no plano da fase, já previsto). Sem segunda rodada pela regra do juiz: o CORRIGE era de texto e foi aplicado.
Ao dono: nada novo. As três perguntas aos juízes foram respondidas pelos juízes (ver a seção). O parecer fica pronto para a sua aprovação das fases.
