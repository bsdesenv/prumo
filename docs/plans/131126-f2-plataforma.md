# F2 Plataforma: a atualização mecânica, a versão e as respostas da instalação

> 13/11/2026 · kit `prumo` · status: concluído em 04/12/2026: os runtimes no kit.json estão em atualizar.py:168-169; o vídeo ficou fora do kit; as perguntas de repositório, rastreador, fluxo e CI foram para "Herdado dos planos antigos" no 031226; a sincronização entre runtimes depende de arquivo fora do repositório
> Fase F2 do [programa revisado](121126-programa-revisado.md). Pronto quando: instala e atualiza nos
> quatro cenários a partir da versão anterior, no CI.

## 1. Onde está hoje

A instalação (`COMO-REPLICAR.md`, 572 linhas) e a atualização (`ATUALIZAR.md`, 386 linhas) são
roteiros que o modelo executa. Só na atualização, o modelo compara e copia 34 cópias diretas, uma a
uma, e porta 68 itens de instância. Isso traz três problemas:

- **Não há versão gravada no projeto.** Ninguém sabe de que kit o projeto veio, e a sessão não avisa
  quando ele ficou para trás.
- **A lista de peças existe em dois lugares**, no Passo 2 do `ATUALIZAR` e no Passo 6 do
  `COMO-REPLICAR`, e eles se desencontram.
- **A cópia direta editada no projeto se perde.** O roteiro manda trocar sem pensar o que está
  `DEFASADO`, e não separa a cópia antiga da cópia que alguém mudou de propósito.

## 2. Entregas

| # | Entrega | Prova |
|---|---|---|
| 1 | `maquina.json`: a lista única das cópias diretas, com origem, destino, executável e sinal (runtime, versionamento pelo commit). O `ATUALIZAR` e o `COMO-REPLICAR` passam a apontar para ele | Harness: toda origem existe; toda cópia direta citada nos dois roteiros está no manifesto, e o inverso |
| 2 | `atualizar.py`: a parte mecânica do `ATUALIZAR` (backup, diagnóstico e cópias diretas), sem o modelo. Sem `--aplicar` só diagnostica | Harness com projeto de fixture em cada estado, e mutação de cada regra |
| 3 | Versão: `CHANGELOG.md`, tag por versão e `.claude/kit.json` com a versão gravada pelo `atualizar.py`. A sessão avisa quando o kit está à frente | Harness do aviso nos dois sentidos |
| 4 | Respostas da instalação no `kit.json` (as da seção 4.1 do programa e a atribuição no commit, achado da F0). Os scripts leem dele | Harness de cada resposta que muda arquivo gerado |
| 5 | Experimento de atualização no CI: projeto instalado na tag anterior e atualizado pela atual, nos quatro cenários (camada dentro e fora do git, um e dois runtimes) | Verde no CI; mutação: sobrescrever conteúdo calibrado deixa vermelho |
| 6 | Migração dos projetos existentes: `kit.json` inferido e as cópias diretas pelo `atualizar.py` | Depois da medição de 20/11 da F1: troca peça de máquina, e misturaria o efeito do esforço |
| 7 | O vídeo e a sincronização entre runtimes saem do kit | Portão: o destino de cada um é decidido com o usuário |

## 3. Decisões

1. **Python 3 da biblioteca padrão.** Os hooks e o medidor já o exigem, e a comparação por hash e o
   JSON ficam simples.
2. **A cópia intacta se reconhece pelo histórico do kit, não pela versão gravada.** Se o arquivo do
   projeto é igual a alguma versão passada da origem, ele é uma cópia sem edição e pode ser trocado.
   Se é diferente de todas, alguém o editou: o `atualizar.py` não toca e lista o conflito. Assim, um
   projeto sem versão gravada também atualiza, e a edição local nunca se perde. Estados possíveis:

   | Estado | O que é | O que o `--aplicar` faz |
   |---|---|---|
   | `ok` | Igual à origem atual | Nada |
   | `defasada` | Igual a uma versão antiga da origem | Copia a atual |
   | `falta` | Não existe, e o sinal da peça vale aqui | Copia a atual |
   | `fora` | Não existe, e o sinal não vale (outro runtime, sem versionamento pelo commit) | Nada |
   | `editada` | Diferente de toda versão da origem | Nada, e lista o conflito para o modelo resolver |

3. **Peças que andam juntas atualizam juntas.** O medidor e o teste dele, o validador de plano, as
   fixtures e o harness: o manifesto agrupa as peças, e o grupo só se aplica inteiro. Um grupo com
   peça `editada` fica parado.
4. **A instância segue portada pelo modelo nesta fase,** menos o que virar resposta do `kit.json`
   (entrega 4). O que sobrar de passo manual no `ATUALIZAR` mede se vale gerar mais.
5. **Ordem:** 1, 2 e 3 primeiro, porque são as 34 comparações e cópias que o modelo faz a cada
   atualização. A 4 vem depois, e a 6 só depois de 20/11.

## 4. Fora desta fase

Níveis de processo, dieta e grafo por código (F3); frentes e equipe (F4).

## 5. Andamento

| # | Situação | Prova |
|---|---|---|
| 1 | Feito: `maquina.json` com 35 peças, e os dois roteiros apontam para ele | `atualizar.test.py`: toda origem versionada, destino único, sinal conhecido, e nenhum roteiro copia à mão peça do manifesto |
| 2 | Feito: `atualizar.py`, com diagnóstico e `--aplicar` | 23 checagens com kit falso (histórico, renomeação, grupo, pasta, memória, sinal, modo). Mutações pegas: editada tratada como defasada, grupo que não para, histórico sem `--follow`, cópia sem o bit de execução |
| 3 | Feito: tags `v1.0.0` (o kit antes da F2) e `v1.1.0`, `CHANGELOG.md`, versão em `spec/_fontes/kit.json` gravada só com as cópias diretas em dia, e o `aviso-kit.py` na abertura da sessão, só para o usuário | `aviso-kit.test.py`: avisa com tag mais nova, cala na tag e depois dela, e cala sem dado; mutações da comparação (texto, igualdade) pegas. `atualizar.test.py`: com pendência não grava versão |
| 4 | Em andamento: `runtimes` no `kit.json`, aplicada pelo `atualizar.py`, com a pergunta no Passo 4 da instalação. A atribuição deixou de ser resposta (13/11, decisão do usuário: nenhum projeto leva a marca): o `settings.json` do kit vem com o `attribution` vazio, conferido no CLI 2.1.322, o `atualizar.py` o põe onde falta, e o `commit-msg` recusa a marca de ferramenta de IA. Os opcionais seguem a avaliação macro, menos a guarda: `custo` (15 peças) no `maquina.json`. A guarda (`safety-net`, 4 peças) voltou ao núcleo por decisão do usuário em 13/11: as travas são genéricas (git, `rm`, disco, docker, kubectl, SQL, pipe para shell), o dano que evitam é irreversível e o hook não gasta token enquanto não bloqueia; `release` (commitlint, `pre-push`, `ci/`) não tem cópia direta e fica com o modelo. Faltam as perguntas de repositório, rastreador, fluxo e CI, que são da F4 | `atualizar.test.py`: a resposta vence a pasta; o `attribution` vazio entra sem mexer no resto, e a resposta antiga `true` não traz a marca de volta; o formato próprio fica para a mão. Mutações pegas: sem a trava de formato, sem a resposta de runtimes. O manifesto não aceita opcional no grupo `safety-net` |
| 5 | Feito no `atualizar.test.py`, que o CI roda (agora com `fetch-depth: 0`, porque o checkout raso não traz tag nem histórico). Parte da última tag antes da HEAD | Nos quatro cenários: as peças da tag anterior viram as do kit (9 trocadas da `v1.0.0`), o conteúdo calibrado não muda, a editada fica e aparece, a versão só se grava depois de resolvida, e as respostas do `kit.json` sobrevivem. A mutação que troca a editada derruba 8 checagens |
| 6 | Feito em 20/11, depois da medição da F1: os dois projetos foram da v1.3.0 à v1.5.0 pelo `atualizar.py`, que tirou o caminho do kit do `kit.json`. O `pre-commit` adaptado veio por merge de três vias, com a lista do projeto intacta; a regra do cenário de vídeo, que saiu do kit, foi para o `pre-commit.d/` de cada projeto, com harness | Diagnóstico em dia depois do `--aplicar`, e o Passo 6 do `ATUALIZAR` verde nos dois |
| 7 | Vídeo feito, sincronização entre runtimes esperando. O vídeo virou um repositório local próprio, com os 6 commits de histórico (`git subtree split`) e um README com a instalação e a atualização que estavam nos roteiros do kit; o remoto no GitHub espera o usuário criar o repositório vazio. A sincronização fica no kit até o `Dockerfile` do container, que tem alteração do usuário sem commit, ganhar o `COPY` dele, como as outras peças de `ia/` | `testar.sh` verde sem o `spec/video`; nenhum roteiro aponta para ele |

**O diagnóstico nos dois projetos (só leitura, 13/11).** Nenhum está em dia, e o que o roteiro antigo
faria com eles mostra o defeito que a decisão 2 corrige:

- **14 peças `editada` no total, e em todas o certo é não trocar.** Umas são edição local de
  verdade: a convenção de data dos planos no `SKILL.md`, uma regra do projeto no plugin do OpenCode,
  o plugin do OpenCode em 1.18.35 contra o 1.14.46 do kit. Outras são cópias anteriores ao
  histórico do kit, como os hooks de versionamento que nasceram num projeto. O roteiro antigo as
  marcava `DEFASADO`, e mandava trocar "sem pensar".
- **4 `sobra`:** fixtures `.vue` que o kit renomeou para `.tpl` quando ficou genérico.
- **O bit de execução estava errado no próprio kit:** `safety-net.sh`, o harness dele,
  `hooks/pre-commit` e `instalar-review.sh` estavam sem `+x`, e cada roteiro remendava com `chmod`.
  Num projeto o remendo faltou. Agora o modo vem da origem, e o kit foi corrigido.

**O OpenCode na linha 1.x (13/11, pedido do usuário).** O `opencode/package.json` do kit fixava o
plugin em 1.14.46, e os roteiros rodavam `npm install @opencode-ai/plugin`, que ignora a versão
fixada e traz a mais nova. Agora o plugin fica em 1.19.5, a última da 1.x; a instalação roda
`npm install` sem nome de pacote; e o `atualizar.py` acusa o CLI na 2.x, onde o `safety-net.js`
(API da 1.x) some sem erro. O CLI quem instala é o ambiente (o container de desenvolvimento), cujo instalador recusa a
2.x e cujo autoupdate não cruza versão maior.

**Próximo na entrega 4:** o `montar.sh` da suíte sintética passa ao `atualizar.py`, com
a marca escondida, que agora entra sempre. Isso muda o ambiente da avaliação (entram harnesses,
fixtures e memória), então vale com uma rodada de linha de base nova.
